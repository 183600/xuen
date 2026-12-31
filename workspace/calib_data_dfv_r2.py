#!/usr/bin/env python3
"""DFV-CD (Round 2): Calibration- and Data-acquisition-aware DFV-SR.

承接 DFV-SR（第 1 轮，灵感词：技术路线图 / 可扩展性），引入本轮灵感词
「数据采集」「传感器标定」，把缩放律中的“数据 D”和“误差底”还原为
可采集、可标定、会漂移的物理量：

1. SensorCalibration : 多通道传感器残差 + 漂移 + 激励/费舍尔信息更新（CRLB）
2. DataCollector     : 质量感知的有效数据量 D_eff（标定残差决定数据质量）
3. SensorAwareScaling: 带传感器误差底的缩放律拟合（对比忽略标定项的盲拟合）
4. JointVoIScheduler : 数据采集 / 传感器标定 / 模型扩容的统一价值信息调度
5. evaluate()        : 缩放律拟合、策略对比、消融、漂移鲁棒性与数据效率评测

运行:
  PYTHONPATH=.pylibs python3 calib_data_dfv_r2.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Tuple
import numpy as np

SEED = 20261231
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
METRIC_NAMES = ("zero", "cross", "dynamic", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid", usability="Usability")

TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12),
}

# 传感器通道：深度外参、IMU 偏置、力/力矩偏置
SENSORS = ("depth", "imu", "ft")
# 指标对传感器残差的敏感度 SENS_W[metric][sensor]
SENS_W = {
    "zero":      np.array([0.22, 0.06, 0.04]),
    "cross":     np.array([0.20, 0.10, 0.12]),
    "dynamic":   np.array([0.26, 0.14, 0.03]),
    "usability": np.array([0.10, 0.05, 0.10]),
}
INIT_DELTA = np.array([0.018, 0.022, 0.025])   # 出厂标定残差（各传感器）
DRIFT_RATE = np.array([0.0012, 0.0015, 0.0010])  # 每单位部署时间的残差增长
DATA_REF = 0.035       # 数据质量半衰残差尺度
C_INFO = 250.0         # 标定观测的费舍尔信息系数（1/sigma_meas^2）
DUAL_USE_INFO_SCALE = 0.05  # 任务数据自标定信息相对专用标定的比例
DATA_N = 64            # 每个采集批次的原始样本量
C_PI = 0.14            # 数据质量到感知误差的耦合（未直接用，误差底由 SENS_W 给出）

BASELINE = dict(N=128.0, D=128.0, M=12.0, E=4.0)
DEADLINE_MS = 15.0
TOP_K = 2

# (名称, 预算, 指标门槛, 标定残差门槛)
STAGES = [
    ("S0 Simulation",  55.0, dict(zero=0.780),
     0.045),
    ("S1 Tabletop",    120.0, dict(zero=0.800, cross=0.750, dynamic=0.840, usability=0.820),
     0.038),
    ("S2 Clutter",     250.0, dict(zero=0.820, cross=0.790, dynamic=0.870, usability=0.845),
     0.031),
    ("S3 Open-world",  430.0, dict(zero=0.840, cross=0.820, dynamic=0.890, usability=0.865),
     0.024),
]

ACTION_TIME = dict(collect_data=5.0, calibrate=4.0, scale_N=3.0,
                   add_experts=3.0, add_adapters=2.0)
ACTION_COST = dict(calibrate=5.5, collect_data=8.0)


# ----------------------------------------------------------------------------
# 1. 物理前向模型：带传感器误差底的缩放律
# ----------------------------------------------------------------------------
def feat(x: Dict[str, float]) -> np.ndarray:
    return np.array([
        1.0,
        x["N"] ** (-EXPONENTS["alpha"]),
        x["D"] ** (-EXPONENTS["beta"]),
        x["M"] ** (-EXPONENTS["gamma"]),
        x["E"] ** (-EXPONENTS["delta"]),
    ])


def sensor_floor(metric: str, delta: np.ndarray) -> float:
    return float(np.dot(SENS_W[metric], delta))


def true_error(metric: str, x: Dict[str, float], delta: np.ndarray) -> float:
    p = TRUE_PARAMS[metric]
    return (p["eps"] + p["a"] * x["N"] ** (-EXPONENTS["alpha"])
            + p["b"] * x["D"] ** (-EXPONENTS["beta"])
            + p["c"] * x["M"] ** (-EXPONENTS["gamma"])
            + p["d"] * x["E"] ** (-EXPONENTS["delta"])
            + sensor_floor(metric, delta))


def true_success(metric: str, x: Dict[str, float], delta: np.ndarray) -> float:
    return float(np.clip(1.0 - true_error(metric, x, delta), 0.0, 1.0))


def delta_agg(delta: np.ndarray) -> float:
    return float(np.mean(delta))


def data_quality(delta: np.ndarray) -> float:
    """标定残差决定的数据质量：残差越大，采集到的数据越“脏”。"""
    d = delta_agg(delta)
    return float(1.0 / (1.0 + (d / DATA_REF) ** 2))


@dataclass
class FittedLaw:
    metric: str
    coef: np.ndarray
    with_sensor: bool
    mae: float
    r2: float

    def error(self, x: Dict[str, float], delta: Optional[np.ndarray] = None) -> float:
        f = list(feat(x))
        if self.with_sensor:
            assert delta is not None
            f.append(sensor_floor(self.metric, delta))
        return float(np.dot(f, self.coef))

    def success(self, x: Dict[str, float], delta: Optional[np.ndarray] = None) -> float:
        return float(np.clip(1.0 - self.error(x, delta), 0.0, 1.0))


def fit_scaling_laws(seed: int, with_sensor: bool, n_samples: int = 320) -> Dict[str, FittedLaw]:
    """拟合 ε = eps + aN^-α + bD^-β + cM^-γ + dE^-δ (+ 1·floor(δ))。

    with_sensor=False 为“忽略传感器标定”的盲拟合，用于展示误差底如何污染
    ε_min 与缩放系数并降低样本外预测质量。
    """
    rng = np.random.default_rng(seed)
    laws: Dict[str, FittedLaw] = {}
    for mi, metric in enumerate(METRIC_NAMES):
        X, y = [], []
        for _ in range(n_samples):
            x = dict(
                N=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                D=float(np.exp(rng.uniform(np.log(32), np.log(1024)))),
                M=float(np.exp(rng.uniform(np.log(4), np.log(64)))),
                E=float(np.exp(rng.uniform(np.log(2), np.log(16)))),
            )
            delta = rng.uniform(0.004, 0.12, size=len(SENSORS))
            row = list(feat(x))
            if with_sensor:
                row.append(sensor_floor(metric, delta))
            X.append(row)
            noise = rng.normal(0.0, 0.004)
            y.append(float(np.clip(true_error(metric, x, delta) + noise, 0.005, 0.95)))
        X = np.array(X)
        y = np.array(y)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef[:5] = np.maximum(coef[:5], 0.0)
        if with_sensor:
            coef[5] = max(coef[5], 0.0)
        pred = X @ coef
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        laws[metric] = FittedLaw(
            metric, coef, with_sensor,
            float(np.mean(np.abs(y - pred))),
            1.0 - ss_res / max(ss_tot, 1e-12),
        )
    return laws


# ----------------------------------------------------------------------------
# 2. 延迟模型（沿用第 1 轮 MoFE 稀疏专家 + 适配器）
# ----------------------------------------------------------------------------
def latency_mofe(x: Dict[str, float], k: int = TOP_K) -> float:
    compute_params = x["N"] + k * 0.25 * x["N"]
    return 7.0 + 0.003 * compute_params + 0.35 * k + 0.10 * x["E"] + 0.01 * x["M"]


def latency_dense(x: Dict[str, float]) -> float:
    total_params = x["N"] * (1.0 + 0.25 * x["M"])
    return 7.0 + 0.003 * total_params + 0.10 * x["E"]


# ----------------------------------------------------------------------------
# 3. 状态、标定动力学与动作
# ----------------------------------------------------------------------------
@dataclass
class State:
    N: float
    D: float
    M: float
    E: float
    delta: np.ndarray
    cost: float = 0.0
    time: float = 0.0

    def copy(self) -> "State":
        return State(self.N, self.D, self.M, self.E, self.delta.copy(),
                     self.cost, self.time)

    def knobs(self) -> Dict[str, float]:
        return dict(N=self.N, D=self.D, M=self.M, E=self.E)


def initial_state() -> State:
    return State(BASELINE["N"], BASELINE["D"], BASELINE["M"], BASELINE["E"],
                 INIT_DELTA.copy())


def _drift(delta: np.ndarray, dt: float, scale: float = 1.0) -> np.ndarray:
    return np.sqrt(delta ** 2 + (DRIFT_RATE * dt * scale) ** 2)


def _calibrate_update(delta: np.ndarray, excitation: np.ndarray, n_obs: float,
                      info_coef: float = C_INFO) -> np.ndarray:
    """费舍尔信息累加：J_s <- J_s + n_obs * e_s^2 * info_coef，δ_s = 1/sqrt(J_s)。"""
    precision = 1.0 / np.maximum(delta, 1e-6) ** 2
    precision = precision + n_obs * (excitation ** 2) * info_coef
    return 1.0 / np.sqrt(precision)


def apply_action(state: State, action: Tuple[str, dict], cfg: "PolicyConfig",
                 real: bool = True) -> State:
    """执行/预测一个动作。

    real=True 始终使用真实物理（漂移、真实数据质量、真实标定增益）；
    real=False 时按策略模型 cfg 做预测（盲策略会冻结 δ 并假设 q=1）。
    """
    name, params = action
    ns = state.copy()
    dt = ACTION_TIME[name]
    ns.time += dt

    use_delta = real or cfg.sensor_floor_aware
    delta_pre = _drift(ns.delta, dt, cfg.drift_scale) if use_delta else ns.delta.copy()

    if name == "collect_data":
        novelty = params["novelty"]
        dual_use = params["dual_use"]
        q = data_quality(delta_pre) if (real or cfg.quality_weighted) else 1.0
        ns.D += DATA_N * q * novelty
        if use_delta and dual_use > 0.0:
            ns.delta = _calibrate_update(delta_pre, np.full(len(SENSORS), dual_use),
                                         DATA_N, C_INFO * DUAL_USE_INFO_SCALE)
        else:
            ns.delta = delta_pre
        ns.cost += ACTION_COST["collect_data"]

    elif name == "calibrate":
        sensor = params["sensor"]
        excitation = np.full(len(SENSORS), 0.2)
        excitation[SENSORS.index(sensor)] = 1.0
        if use_delta:
            ns.delta = _calibrate_update(delta_pre, excitation, 24.0)
        else:
            ns.delta = delta_pre
        ns.cost += ACTION_COST["calibrate"]

    elif name == "scale_N":
        ns.delta = delta_pre
        ns.N = round(ns.N * 1.4, 1) + 1.0
        ns.cost += 0.05 * ns.N

    elif name == "add_experts":
        ns.delta = delta_pre
        ns.M = ns.M + 4.0
        ns.cost += 2.0 + 0.25 * ns.M

    elif name == "add_adapters":
        ns.delta = delta_pre
        ns.E = ns.E + 2.0
        ns.cost += 2.0 + 0.5 * ns.E

    else:
        raise ValueError(name)
    return ns


# ----------------------------------------------------------------------------
# 4. 策略配置、统一价值信息调度器
# ----------------------------------------------------------------------------
@dataclass
class PolicyConfig:
    name: str
    kind: str = "voi"                  # voi / uniform / random
    sensor_floor_aware: bool = True    # 缩放律/调度器是否包含传感器误差底
    quality_weighted: bool = True      # 数据采集是否考虑当前数据质量 q(δ)
    novelty: float = 0.88              # 采集策略的有效新覆盖率
    dual_use: float = 0.35             # 任务数据自带的标定激励
    calibrate_actions: bool = True     # 是否允许标定动作
    periodic_calib: Optional[int] = None  # 固定每 k 步标定一次（校准盲周期策略）
    drift_scale: float = 1.0


def eval_true(state: State) -> Dict[str, float]:
    x = state.knobs()
    return {m: true_success(m, x, state.delta) for m in METRIC_NAMES}


def eval_pred(state: State, laws_aware: Dict[str, FittedLaw],
              laws_blind: Dict[str, FittedLaw], cfg: PolicyConfig) -> Dict[str, float]:
    if cfg.sensor_floor_aware:
        return {m: laws_aware[m].success(state.knobs(), state.delta) for m in METRIC_NAMES}
    return {m: laws_blind[m].success(state.knobs()) for m in METRIC_NAMES}


def candidate_actions(cfg: PolicyConfig) -> List[Tuple[str, dict]]:
    acts: List[Tuple[str, dict]] = [
        ("collect_data", dict(novelty=cfg.novelty, dual_use=cfg.dual_use)),
        ("scale_N", {}),
        ("add_experts", {}),
        ("add_adapters", {}),
    ]
    if cfg.calibrate_actions:
        for s in SENSORS:
            acts.append(("calibrate", dict(sensor=s)))
    return acts


def choose_action(state: State, stage_idx: int, laws_aware, laws_blind,
                  cfg: PolicyConfig, rng: random.Random,
                  cycle: Dict[str, int], step: int) -> Tuple[str, dict]:
    cands = candidate_actions(cfg)
    feasible = []
    for a in cands:
        ns = apply_action(state, a, cfg, real=False)
        if latency_mofe(ns.knobs()) <= DEADLINE_MS:
            feasible.append((a, ns))
    if not feasible:
        feasible = [(cands[0], apply_action(state, cands[0], cfg, real=False))]

    if cfg.kind == "random":
        a, _ = rng.choice(feasible)
        return a

    if cfg.kind == "uniform":
        order = ["collect_data", "calibrate", "scale_N", "add_experts", "add_adapters"]
        want = order[cycle["uniform"] % len(order)]
        cycle["uniform"] += 1
        pool = [a for a, _ in feasible if a[0] == want]
        if pool:
            a = pool[0]
            if a[0] == "calibrate":
                a = ("calibrate", dict(sensor=SENSORS[cycle["sensor"] % len(SENSORS)]))
                cycle["sensor"] += 1
            return a
        return feasible[0][0]

    # period 模式：固定周期做标定，其余时间只做扩容/采集（不使用 VoI 标定）
    if cfg.periodic_calib is not None:
        if step % cfg.periodic_calib == 0:
            pool = [(a, ns) for a, ns in feasible if a[0] == "calibrate"]
            if pool:
                i = cycle["sensor"] % len(pool)
                cycle["sensor"] += 1
                return pool[i][0]
        feasible = [(a, ns) for a, ns in feasible if a[0] != "calibrate"]
        if not feasible:
            feasible = [(cands[0], apply_action(state, cands[0], cfg, real=False))]

    sname, budget, targets, cal_gate = STAGES[stage_idx]
    metrics = eval_pred(state, laws_aware, laws_blind, cfg)
    weights = {m: max(0.0, targets.get(m, 0.0) - metrics[m]) + 0.015
               for m in METRIC_NAMES}
    d_before = delta_agg(state.delta)
    cal_gap = max(0.0, d_before - cal_gate)

    def score(item):
        a, ns = item
        newm = eval_pred(ns, laws_aware, laws_blind, cfg)
        gain = sum(weights[m] * (newm[m] - metrics[m]) for m in METRIC_NAMES)
        if cfg.sensor_floor_aware:
            d_after = delta_agg(ns.delta)
            # 标定门槛项：越接近/越过门槛，降低残差的价值越高
            gate_weight = 1.0 if cal_gap > 0 else 0.05
            gain += gate_weight * (d_before - d_after) * 0.12
        return gain / max(_action_cost(ns.cost - state.cost), 1e-6)

    a, _ = max(feasible, key=score)
    return a


def _action_cost(delta_cost: float) -> float:
    return float(delta_cost)


def run_policy(cfg: PolicyConfig, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    laws_aware = fit_scaling_laws(SEED + 1, with_sensor=True)
    laws_blind = fit_scaling_laws(SEED + 2, with_sensor=False)
    state = initial_state()
    stage_idx = 0
    reached: Dict[str, float] = {}
    history = []
    cycle = {"uniform": 0, "sensor": 0}
    n_collect = n_calib = 0
    potential_data = 0.0
    min_q = 1.0
    step = 0
    while stage_idx < len(STAGES) and step < 300:
        step += 1
        sname, budget, targets, cal_gate = STAGES[stage_idx]
        metrics = eval_true(state)
        if (all(metrics[m] >= t for m, t in targets.items())
                and delta_agg(state.delta) <= cal_gate
                and latency_mofe(state.knobs()) <= DEADLINE_MS
                and state.cost <= budget):
            reached[sname] = state.cost
            stage_idx += 1
            continue
        if state.cost > budget:
            break
        action = choose_action(state, stage_idx, laws_aware, laws_blind,
                               cfg, rng, cycle, step)
        if action[0] == "collect_data":
            n_collect += 1
            potential_data += DATA_N * action[1]["novelty"]
            q_now = data_quality(_drift(state.delta, ACTION_TIME["collect_data"],
                                        cfg.drift_scale))
            min_q = min(min_q, q_now)
        elif action[0] == "calibrate":
            n_calib += 1
        prev_cost = state.cost
        state = apply_action(state, action, cfg, real=True)
        history.append((action[0], dict(state.knobs()), delta_agg(state.delta),
                        state.cost, state.cost - prev_cost))
    final_metrics = eval_true(state)
    pred_metrics = eval_pred(state, laws_aware, laws_blind, cfg)
    return dict(
        x=state.knobs(), delta=state.delta.copy(), delta_agg=delta_agg(state.delta),
        cost=state.cost, time=state.time, reached=reached,
        stage_reached=stage_idx, metrics=final_metrics,
        pred_metrics=pred_metrics, latency=latency_mofe(state.knobs()),
        history=history, n_collect=n_collect, n_calib=n_calib,
        potential_data=potential_data, min_q=min_q,
    )


# ----------------------------------------------------------------------------
# 5. 评测主程序
# ----------------------------------------------------------------------------
def build_policies() -> List[PolicyConfig]:
    return [
        PolicyConfig("Joint calibration-aware VoI (proposed)", kind="voi",
                     sensor_floor_aware=True, quality_weighted=True,
                     novelty=0.88, dual_use=0.35, calibrate_actions=True),
        PolicyConfig("Fixed periodic calibration", kind="voi",
                     sensor_floor_aware=True, quality_weighted=True,
                     novelty=0.75, dual_use=0.15, calibrate_actions=True,
                     periodic_calib=6),
        PolicyConfig("Calibration-blind VoI (frozen delta)", kind="voi",
                     sensor_floor_aware=False, quality_weighted=False,
                     novelty=0.88, dual_use=0.0, calibrate_actions=False),
        PolicyConfig("Uniform round-robin", kind="uniform",
                     sensor_floor_aware=True, quality_weighted=True,
                     novelty=0.75, dual_use=0.20, calibrate_actions=True),
        PolicyConfig("Random feasible action", kind="random",
                     sensor_floor_aware=True, quality_weighted=True,
                     novelty=0.75, dual_use=0.20, calibrate_actions=True),
    ]


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)

    laws_aware = fit_scaling_laws(SEED + 1, with_sensor=True)
    laws_blind = fit_scaling_laws(SEED + 2, with_sensor=False)

    print("=" * 100)
    print("Calibration- & Data-acquisition-aware DFV (DFV-CD, Round 2)")
    print("=" * 100)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | data_ref={DATA_REF} | "
          f"drift_rate={DRIFT_RATE.tolist()} | init_delta={INIT_DELTA.tolist()}")

    print("\n[1] Scaling-law fit: sensor-aware vs calibration-blind (320 noisy points/metric)")
    hdr = (f"{'Metric':11s} | {'Aware eps':>9s} {'a_N':>6s} {'b_D':>6s} {'c_M':>6s} "
           f"{'d_E':>6s} {'floor':>6s} {'MAE':>7s} {'R2':>6s} || {'Blind eps':>9s} "
           f"{'MAE':>7s} {'R2':>6s}")
    print(hdr)
    print("-" * len(hdr))
    for m in METRIC_NAMES:
        la, lb = laws_aware[m], laws_blind[m]
        print(f"{METRIC_CN[m]:11s} | {la.coef[0]:9.4f} {la.coef[1]:6.4f} {la.coef[2]:6.4f} "
              f"{la.coef[3]:6.4f} {la.coef[4]:6.4f} {la.coef[5]:6.3f} "
              f"{la.mae:7.4f} {la.r2:6.4f} || {lb.coef[0]:9.4f} {lb.mae:7.4f} {lb.r2:6.4f}")

    print("\n[2] Baseline DFV-SR state & calibration")
    st0 = initial_state()
    m0 = eval_true(st0)
    print("  " + " | ".join(f"{METRIC_CN[m]}={m0[m]:.3f}" for m in METRIC_NAMES)
          + f" | delta={np.round(st0.delta, 4).tolist()} | q={data_quality(st0.delta):.3f}"
          + f" | latency={latency_mofe(st0.knobs()):.2f}ms")

    print("\n[3] Joint acquisition / calibration / scaling comparison")
    policies = build_policies()
    results = {}
    for cfg in policies:
        if cfg.kind == "random":
            runs = [run_policy(cfg, seed=s) for s in range(40)]
            results[cfg.name] = dict(
                x={k: float(np.mean([r["x"][k] for r in runs])) for k in BASELINE},
                delta_agg=float(np.mean([r["delta_agg"] for r in runs])),
                cost=float(np.mean([r["cost"] for r in runs])),
                stage_reached=float(np.mean([r["stage_reached"] for r in runs])),
                metrics={m: float(np.mean([r["metrics"][m] for r in runs])) for m in METRIC_NAMES},
                latency=float(np.mean([r["latency"] for r in runs])),
                n_collect=float(np.mean([r["n_collect"] for r in runs])),
                n_calib=float(np.mean([r["n_calib"] for r in runs])),
                min_q=float(np.mean([r["min_q"] for r in runs])),
                full_rate=float(np.mean([r["stage_reached"] == len(STAGES) for r in runs])),
                reached={},
            )
        else:
            results[cfg.name] = run_policy(cfg)

    hdr = (f"{'Policy':38s} {'Cost':>6s} {'Stg':>4s} {'Zero':>6s} {'Cross':>6s} "
           f"{'Dyn':>6s} {'Usab':>6s} {'Lat':>7s} {'dAgg':>6s} {'qMin':>5s} "
           f"{'#Col':>5s} {'#Cal':>5s} {'Gates S0/S1/S2/S3'}")
    print(hdr)
    print("-" * len(hdr))
    for cfg in policies:
        r = results[cfg.name]
        mm = r["metrics"]
        if cfg.kind == "random":
            gates = f"4/4 in {r['full_rate']*100:.0f}% runs"
        else:
            gates = "/".join("Y" if s[0] in r["reached"] else "N" for s in STAGES)
        print(f"{cfg.name:38s} {r['cost']:6.1f} {r['stage_reached']:4.1f} "
              f"{mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} "
              f"{mm['usability']:6.3f} {r['latency']:6.2f}m {r['delta_agg']:6.4f} "
              f"{r['min_q']:5.2f} {r['n_collect']:5.1f} {r['n_calib']:5.1f} {gates}")

    joint = results[policies[0].name]
    print("\n  Joint final state: " + ", ".join(f"{k}={v:.0f}" for k, v in joint["x"].items())
          + f", cost={joint['cost']:.1f}, delta={np.round(joint['delta'], 4).tolist()}")
    print("  Milestone costs: " + ", ".join(
        f"{s[0]}={joint['reached'].get(s[0], float('nan')):.1f}" for s in STAGES))

    print("\n[4] Ablations of the joint policy")
    ablations = [
        PolicyConfig("DFV-CD Full (proposed)", kind="voi", sensor_floor_aware=True,
                     quality_weighted=True, novelty=0.88, dual_use=0.35, calibrate_actions=True),
        PolicyConfig("w/o coverage-aware collection", kind="voi", sensor_floor_aware=True,
                     quality_weighted=True, novelty=0.55, dual_use=0.35, calibrate_actions=True),
        PolicyConfig("w/o dual-use excitation", kind="voi", sensor_floor_aware=True,
                     quality_weighted=True, novelty=0.88, dual_use=0.0, calibrate_actions=True),
        PolicyConfig("w/o calibration actions", kind="voi", sensor_floor_aware=True,
                     quality_weighted=True, novelty=0.88, dual_use=0.35, calibrate_actions=False),
        PolicyConfig("w/o quality-aware data (q=1)", kind="voi", sensor_floor_aware=True,
                     quality_weighted=False, novelty=0.88, dual_use=0.35, calibrate_actions=True),
        PolicyConfig("w/o sensor floor in scaling law", kind="voi", sensor_floor_aware=False,
                     quality_weighted=False, novelty=0.88, dual_use=0.0, calibrate_actions=False),
    ]
    hdr = (f"{'Variant':34s} {'Cost':>6s} {'Stg':>4s} {'Zero':>6s} {'Cross':>6s} "
           f"{'Dyn':>6s} {'Usab':>6s} {'dAgg':>6s} {'PredErr':>8s} {'Gates'}")
    print(hdr)
    print("-" * len(hdr))
    for cfg in ablations:
        r = run_policy(cfg)
        mm = r["metrics"]
        pred_err = max(abs(r["pred_metrics"][m] - mm[m]) for m in METRIC_NAMES)
        gates = "/".join("Y" if s[0] in r["reached"] else "N" for s in STAGES)
        print(f"{cfg.name:34s} {r['cost']:6.1f} {r['stage_reached']:4.0f} "
              f"{mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} "
              f"{mm['usability']:6.3f} {r['delta_agg']:6.4f} {pred_err:8.4f} {gates}")

    print("\n[5] Drift robustness: joint vs calibration-blind vs periodic")
    drift_levels = [0.0, 0.5, 1.0, 2.0, 4.0]
    base_cfgs = [
        PolicyConfig("Joint VoI", kind="voi", sensor_floor_aware=True,
                     quality_weighted=True, novelty=0.88, dual_use=0.35, calibrate_actions=True),
        PolicyConfig("Calibration-blind", kind="voi", sensor_floor_aware=False,
                     quality_weighted=False, novelty=0.88, dual_use=0.0, calibrate_actions=False),
        PolicyConfig("Periodic (every 6)", kind="voi", sensor_floor_aware=True,
                     quality_weighted=True, novelty=0.75, dual_use=0.15,
                     calibrate_actions=True, periodic_calib=6),
        PolicyConfig("Quality-unaware data", kind="voi", sensor_floor_aware=True,
                     quality_weighted=False, novelty=0.88, dual_use=0.35, calibrate_actions=True),
    ]
    print(f"{'Drift x':>8s} | {'Policy':20s} {'Stg':>4s} {'Zero':>6s} {'Cross':>6s} "
          f"{'Dyn':>6s} {'Usab':>6s} {'Cost':>6s} {'dAgg':>6s} {'Gates'}")
    print("-" * 96)
    for lv in drift_levels:
        for bc in base_cfgs:
            cfg = replace(bc, drift_scale=lv)
            r = run_policy(cfg)
            mm = r["metrics"]
            gates = "/".join("Y" if s[0] in r["reached"] else "N" for s in STAGES)
            print(f"{lv:8.1f} | {cfg.name:20s} {r['stage_reached']:4.0f} "
                  f"{mm['zero']:6.3f} {mm['cross']:6.3f} {mm['dynamic']:6.3f} "
                  f"{mm['usability']:6.3f} {r['cost']:6.1f} {r['delta_agg']:6.4f} {gates}")
        print("-" * 96)

    print("\n[6] Data collection efficiency vs calibration residual")
    print(f"{'dAgg':>6s} {'q(δ)':>6s} {'D_eff/batch':>12s} {'Waste%':>7s} "
          f"{'BlindPredZero':>14s} {'TrueZero':>9s} {'PredBias':>9s}")
    print("-" * 68)
    x_base = dict(N=256.0, D=256.0, M=20.0, E=8.0)
    for d in (0.015, 0.025, 0.040, 0.060, 0.090, 0.130):
        delta = np.full(len(SENSORS), d)
        q = data_quality(delta)
        eff = DATA_N * 0.88 * q
        waste = 1.0 - q
        true_z = true_success("zero", x_base, delta)
        blind_z = laws_blind["zero"].success(x_base)
        aware_z = laws_aware["zero"].success(x_base, delta)
        print(f"{d:6.3f} {q:6.3f} {eff:12.1f} {waste*100:6.1f}% "
              f"{blind_z:14.4f} {true_z:9.4f} {blind_z - true_z:+9.4f}")

    print("\n[Key takeaways]")
    aware_mae = max(l.mae for l in laws_aware.values())
    aware_r2 = min(l.r2 for l in laws_aware.values())
    blind_mae = max(l.mae for l in laws_blind.values())
    floor_coefs = [laws_aware[m].coef[5] for m in METRIC_NAMES]
    print(f"  - Sensor-aware law fit: MAE <= {aware_mae:.4f}, R2 >= {aware_r2:.4f}, "
          f"floor coef in [{min(floor_coefs):.2f}, {max(floor_coefs):.2f}] (true=1.0)")
    print(f"  - Blind law fit (no calibration term): MAE <= {blind_mae:.4f} (> aware)")
    jr = results[policies[0].name]
    print(f"  - Joint VoI reaches {jr['stage_reached']}/4 gates at cost {jr['cost']:.1f} "
          f"(delta={jr['delta_agg']:.4f}, collect={jr['n_collect']}, calibrate={jr['n_calib']})")
    br = results[policies[2].name]
    print(f"  - Calibration-blind reaches {br['stage_reached']}/4 at cost {br['cost']:.1f}, "
          f"delta={br['delta_agg']:.4f}, zero={br['metrics']['zero']:.3f} "
          f"(gates {[s[0] for s in STAGES if s[0] in br['reached']]})")
    print(f"  - Joint data efficiency: q_min={jr['min_q']:.2f}; blind min_q={br['min_q']:.2f}")
    ab_full = run_policy(ablations[0])
    ab_noexc = run_policy(ablations[2])
    ab_noqual = run_policy(ablations[4])
    print(f"  - Dual-use excitation ablation: Full cost={ab_full['cost']:.1f} "
          f"vs no-excitation cost={ab_noexc['cost']:.1f}, "
          f"delta={ab_full['delta_agg']:.4f} vs {ab_noexc['delta_agg']:.4f}")
    print(f"  - Quality-unaware data: nominal cost={ab_noqual['cost']:.1f} "
          f"(full {ab_full['cost']:.1f}) and both reach 4/4; quality weighting is a "
          f"drift-dependent robustness option, not a nominal-cost win")


if __name__ == "__main__":
    main()
