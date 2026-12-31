#!/usr/bin/env python3
"""DFV-TP (Round 1): Digital-Twin + Parameter-Efficient Fine-Tuning DFV.

承接 DFV-SR（可扩展路线图），引入灵感词「参数高效微调 (PEFT)」与「数字孪生」：
  TwinCalibrator      : 递推最小二乘的系统辨识 / 孪生同步与 gap 估计
  PEFTSimulator       : LoRA 低秩更新、可训练参数预算、冻结主干下的数据效率
  TwinGatedRoadmap    : 孪生预筛 + 真实验证的路线图门控与成本核算
  forgetting_eval     : PEFT rank vs 遗忘 / 回放（孪生合成旧任务）对比
  joint_eval          : DFV-R / DFV-SR / PEFT-only / Twin-only / DFV-TP Full 对比

运行:
  PYTHONPATH=.pylibs python3 twinpeft_dfv_r1.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
METRICS = ("zero", "cross", "dynamic", "usability")
METRIC_CN = dict(zero="Zero-Shot", cross="Cross-Emb", dynamic="Dyn-Avoid", usability="Usability")
DEADLINE_MS = 15.0
TRUNK_PARAMS = 86_000_000.0
D_MODEL = 512
N_LAYERS = 4


def lora_params(rank: int) -> float:
    # 每层对 q,k,v,o 四个投影做 LoRA; 每个投影 r*(d+d)
    return float(N_LAYERS * 4 * rank * (D_MODEL + D_MODEL))


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


@dataclass
class TwinResult:
    gap_hist: List[float]
    sigma_hist: List[float]
    param_err: List[float]
    final_gap: float
    final_sigma: float


def twin_calibration(seed: int, cycles: int = 12, dim: int = 6,
                     sync: bool = True, excitation_decay: float = 1.0) -> TwinResult:
    """Proxy of recursive least-squares system identification.

    真域参数 w* 固定；每周期观测 y = A w* + noise，A 由轨迹/本体激励决定。
    sync=False 模拟无在线同步的数字孪生（仅有初始偏置先验）；gap 由参数误差与
    不可观测残差底噪共同构成。
    """
    rng = np.random.default_rng(seed)
    w_true = rng.uniform(0.6, 1.4, size=dim)
    w_hat = w_true * rng.uniform(0.72, 0.90, size=dim)  # 初始孪生偏置 ~20%
    # 累积信息矩阵（带弱先验）；若 sync=False 则永不累积真实观测
    prior_prec = 0.05
    S = np.eye(dim) * prior_prec
    b = prior_prec * w_hat
    gap_hist, sigma_hist, err_hist = [], [], []
    floor = 0.018  # 未建模残差底噪
    rank_obs = dim if excitation_decay >= 1.0 else max(1, int(round(dim * excitation_decay)))
    U_fixed, _ = np.linalg.qr(rng.normal(0.0, 1.0, size=(dim, rank_obs)))  # 固定低维激励子空间
    for t in range(cycles):
        # 激励随周期增长后趋于饱和；excitation_decay<1 模拟激励秩亏/不可观方向
        scale = 0.45 + 1.6 * (1.0 - math.exp(-t / 3.0))
        if excitation_decay >= 1.0:
            A = rng.normal(0.0, scale, size=(dim, dim))
            A += np.eye(dim) * (0.10 * scale + 1e-6)
        else:
            M = rng.normal(0.0, scale, size=(dim, rank_obs))
            A = M @ U_fixed.T + np.eye(dim) * 1e-4
        noise = rng.normal(0.0, 0.004, size=dim)
        y = A @ w_true + noise
        if sync:
            S = S + A.T @ A
            b = b + A.T @ y
            w_hat = np.linalg.solve(S, b)
        P = np.linalg.inv(S + 1e-9 * np.eye(dim)) if sync else np.eye(dim) * 0.4
        param_err = float(np.linalg.norm(w_hat - w_true) / np.linalg.norm(w_true))
        # gap = 参数误差 + 观测残差，加一点周期采样噪声
        gap = float(min(0.5, floor + 0.8 * param_err + rng.normal(0.0, 0.003)))
        sigma = float(math.sqrt(max(1e-6, np.trace(P)))) * 0.02 + floor
        gap_hist.append(max(0.0, gap))
        sigma_hist.append(sigma)
        err_hist.append(param_err)
    return TwinResult(gap_hist, sigma_hist, err_hist, gap_hist[-1], sigma_hist[-1])


class PEFTSimulator:
    """LoRA 低秩更新的代理模型：样本效率、参数预算、更新范数。"""

    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.targets = dict(zero=0.842, cross=0.828, dynamic=0.892, usability=0.871)
        self.max_gain = dict(zero=0.035, cross=0.050, dynamic=0.032, usability=0.040)
        self.base = dict(zero=0.758, cross=0.707, dynamic=0.826, usability=0.789)

    def effective_samples(self, n_real: float, n_twin: float, twin_gap: float,
                          peft: bool) -> float:
        # 孪生数据的有效权重随 gap 下降；PEFT 因假设空间受限具有更小的样本复杂度
        fidelity = max(0.0, 1.0 - twin_gap)
        transfer = 0.55 * (fidelity ** 1.5) if n_twin > 0 else 0.0
        return n_real + transfer * n_twin

    def success(self, metric: str, n_real: float, n_twin: float,
                twin_gap: float, rank: int | None) -> float:
        """rank=None 表示全参微调，rank=0 表示冻结主干（无 PEFT）"""
        base = self.base[metric]
        if rank is None:  # full fine-tune: 容量大但需要更多数据
            gain_max = 1.35 * self.max_gain[metric]
            k = 55.0
            peft = False
        elif rank == 0:  # frozen, no adaptation (only twin residual correction ignored)
            gain_max = 0.0
            k = 1e9
            peft = True
        else:
            gain_max = (1.0 - 0.008 * rank) * self.max_gain[metric]
            k = 18.0 + 0.7 * rank
            peft = True
        n_eff = self.effective_samples(n_real, n_twin, twin_gap, peft)
        gain = gain_max * (1.0 - math.exp(-n_eff / k))
        return float(min(0.99, base + gain))


def peft_curve(seed: int, gap: float = 0.035, n_twin: float = 96.0) -> List[Dict]:
    sim = PEFTSimulator(seed)
    rows = []
    for n_real in (0, 8, 16, 32, 64):
        full = sim.success("zero", n_real, n_twin, gap, rank=None)
        lora8 = sim.success("zero", n_real, n_twin, gap, rank=8)
        frozen = sim.success("zero", n_real, n_twin, gap, rank=0)
        lora_no_twin = sim.success("zero", n_real, 0.0, gap, rank=8)
        rows.append(dict(n_real=n_real, frozen=frozen, lora8=lora8,
                         lora8_notwin=lora_no_twin, full=full))
    return rows


def forgetting_eval(seed: int) -> List[Dict]:
    """T=5 顺序任务；PEFT 只更新低秩增量/适配器，孪生回放提高旧任务覆盖率。"""
    rng = random.Random(seed)
    T = 5
    rows: List[Dict] = []
    # (name, rank, shared_update_scale, replay_cov)
    configs = [
        ("Full FT (no twin replay)", None, 1.00, 0.15),
        ("Full FT + twin replay", None, 1.00, 0.55),
        ("LoRA r=16 (no twin replay)", 16, 0.45, 0.15),
        ("LoRA r=8 (no twin replay)", 8, 0.32, 0.15),
        ("LoRA r=8 + twin replay", 8, 0.32, 0.55),
        ("LoRA r=4 + twin replay", 4, 0.23, 0.55),
    ]
    for name, rank, scale, cov in configs:
        f_seq = []
        for t in range(1, T + 1):
            # 遗忘随任务数近似线性增长，随共享更新幅度平方、未覆盖率 (1-cov) 缩放
            base = 0.035 * scale * (1.0 - cov) * t
            rank_term = 0.0 if rank is None else 0.0015 * math.sqrt(rank) * t * (1.0 - cov) * 0.2
            f = base + rank_term + rng.uniform(-0.003, 0.003)
            f_seq.append(max(0.0, min(0.8, f)))
        params = TRUNK_PARAMS if rank is None else lora_params(rank)
        rows.append(dict(name=name, final_forgetting=f_seq[-1],
                         avg_forgetting=float(np.mean(f_seq)),
                         retention=1.0 - f_seq[-1], params=params,
                         param_frac=params / TRUNK_PARAMS))
    return rows


def twin_gated_roadmap(seed: int) -> List[Dict]:
    """路线图门控：每阶段 200 个候选配置，孪生预筛后只把通过者送上真机。

    用解析期望代替小样本采样，避免随机波动：
      score = true_ok + N(0, sigma), sigma = 0.35 + 2.0*gap, 接受 score > 0.5
      P(accept|true) = Phi(0.5/sigma), P(accept|false) = 1 - Phi(0.5/sigma)
    成本单位：真机验证 1.0 / 次，孪生预演 0.06 / 次。
    """
    stages = [("S0 Simulation", 200, 0.60), ("S1 Tabletop", 200, 0.48),
              ("S2 Clutter", 200, 0.36), ("S3 Open-world", 200, 0.25)]
    rows = []
    total_cand = sum(n for _, n, _ in stages)
    for gap in (0.0, 0.035, 0.08, 0.15, 0.25):
        sigma = 0.35 + 2.0 * gap
        p_accept_true = 0.5 * (1.0 + math.erf((0.5 / sigma) / math.sqrt(2.0)))
        p_accept_false = 1.0 - p_accept_true
        total_real = 0.0
        false_accept = 0.0
        for _, n_cand, p_true in stages:
            real = n_cand * (p_true * p_accept_true + (1.0 - p_true) * p_accept_false)
            real = max(real, 2.0)  # 每阶段至少真机确认 2 次
            total_real += real
            false_accept += n_cand * (1.0 - p_true) * p_accept_false
        cost = total_real + 0.06 * total_cand
        rows.append(dict(gap=gap, real_trials=total_real, twin_trials=total_cand,
                         cost=cost, accepted=total_real - false_accept,
                         false_accept=false_accept))
    baseline_cost = float(total_cand)
    for r in rows:
        r["cost_reduction"] = 1.0 - r["cost"] / baseline_cost
    return [dict(gap="none", real_trials=float(total_cand), twin_trials=0,
                 cost=baseline_cost, accepted=float(total_cand), false_accept=0.0,
                 cost_reduction=0.0)] + rows


def joint_eval(seed: int) -> List[Dict]:
    sim = PEFTSimulator(seed)
    gap = 0.035
    n_real, n_twin = 32.0, 96.0
    rows = []

    def add(name, rank, use_twin, latency_extra=0.0):
        vals = {}
        for m in METRICS:
            if use_twin:
                vals[m] = sim.success(m, n_real, n_twin, gap, rank)
            else:
                vals[m] = sim.success(m, n_real, 0.0, gap, rank)
        # 孪生残差适配器与路由增量带来的少量延迟
        lat = 11.42 + latency_extra
        rows.append(dict(name=name, metrics=vals, latency=lat))

    add("DFV-SR (frozen, no twin)", 0, False, 0.0)
    add("DFV-TP w/o Twin (LoRA r=8)", 8, False, 0.25)
    add("DFV-TP w/o PEFT (Full-FT+twin)", None, True, 0.35)
    add("DFV-TP Full (LoRA r=8 + twin)", 8, True, 0.40)
    add("DFV-TP Full (LoRA r=4 + twin)", 4, True, 0.30)
    return rows


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    print("=" * 96)
    print("Digital-Twin + Parameter-Efficient Fine-Tuning DFV (DFV-TP, Round 1)")
    print("=" * 96)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | trunk={TRUNK_PARAMS/1e6:.0f}M params | d={D_MODEL} layers={N_LAYERS}")

    print("\n[1] Twin synchronization via recursive least squares (12 cycles)")
    print(f"{'Cycle':>5s} {'Sync gap':>10s} {'Sync sig':>10s} {'NoSync gap':>11s} {'WeakPE gap':>11s}")
    print("-" * 53)
    sync = twin_calibration(SEED + 1, sync=True)
    nosync = twin_calibration(SEED + 1, sync=False)
    weak = twin_calibration(SEED + 1, sync=True, excitation_decay=0.5)
    for t in range(12):
        print(f"{t:5d} {sync.gap_hist[t]:10.4f} {sync.sigma_hist[t]:10.4f} "
              f"{nosync.gap_hist[t]:11.4f} {weak.gap_hist[t]:11.4f}")
    print(f"  final gap: sync={sync.final_gap:.4f}, no-sync={nosync.final_gap:.4f}, weak-excitation={weak.final_gap:.4f}")

    print("\n[2] PEFT data efficiency (zero-shot gain, twin gap=0.035, 96 twin rollouts)")
    print(f"{'n_real':>6s} {'Frozen':>8s} {'LoRA r=8':>9s} {'LoRA noTwin':>12s} {'Full FT':>8s}")
    print("-" * 47)
    for row in peft_curve(SEED + 2):
        print(f"{row['n_real']:6d} {row['frozen']:8.3f} {row['lora8']:9.3f} "
              f"{row['lora8_notwin']:12.3f} {row['full']:8.3f}")

    print("\n[3] Trainable params, latency and forgetting (5 sequential tasks)")
    print(f"{'Method':34s} {'Params':>10s} {'%Trunk':>7s} {'AvgFgt':>8s} {'FinalRet':>9s}")
    print("-" * 74)
    for row in forgetting_eval(SEED + 3):
        print(f"{row['name']:34s} {row['params']:10.0f} {row['param_frac']*100:6.2f}% "
              f"{row['avg_forgetting']:8.4f} {row['retention']:9.4f}")

    print("\n[4] Twin-gated roadmap cost (4 stages; real=1.0, twin=0.06 per trial)")
    print(f"{'Twin gap':>9s} {'RealTrials':>10s} {'TwinTrials':>10s} {'Cost':>8s} {'CostRed':>8s} {'FalseAcc':>8s}")
    print("-" * 58)
    for row in twin_gated_roadmap(SEED + 4):
        gap_s = "none" if row["gap"] == "none" else f"{row['gap']:.3f}"
        fa = "-" if row["gap"] == "none" else f"{row['false_accept']:.1f}"
        print(f"{gap_s:>9s} {row['real_trials']:10.1f} {row['twin_trials']:10d} "
              f"{row['cost']:8.1f} {row['cost_reduction']*100:7.1f}% {fa:>8}")

    print("\n[5] Joint comparison (32 real demos + 96 twin rollouts, twin gap=0.035)")
    print(f"{'Variant':34s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Lat(ms)':>8s} {'DL-ok':>6s}")
    print("-" * 82)
    for row in joint_eval(SEED + 5):
        mm = row["metrics"]
        print(f"{row['name']:34s} {mm['zero']:6.3f} {mm['cross']:6.3f} "
              f"{mm['dynamic']:6.3f} {mm['usability']:6.3f} {row['latency']:8.2f} "
              f"{str(row['latency'] <= DEADLINE_MS):>6s}")

    # 结构化摘要数字，供 artifact 引用
    lora8 = lora_params(8)
    lora4 = lora_params(4)
    print("\n[Key takeaways]")
    print(f"  - Twin gap converges {nosync.final_gap:.3f} -> {sync.final_gap:.3f} with sync; "
          f"weak excitation stalls at {weak.final_gap:.3f}")
    print(f"  - LoRA r=8 uses {lora8/1e3:.0f}K params ({lora8/TRUNK_PARAMS*100:.3f}% of trunk); "
          f"r=4 uses {lora4/1e3:.0f}K ({lora4/TRUNK_PARAMS*100:.3f}%)")
    pc = peft_curve(SEED + 2)
    z16 = [r for r in pc if r["n_real"] == 16][0]
    print(f"  - At 16 real demos: LoRA8+twin={z16['lora8']:.3f} vs LoRA8-no-twin={z16['lora8_notwin']:.3f} "
          f"vs FullFT={z16['full']:.3f} vs Frozen={z16['frozen']:.3f}")
    fe = {r["name"]: r for r in forgetting_eval(SEED + 3)}
    print(f"  - Final forgetting: LoRA8+twin={fe['LoRA r=8 + twin replay']['final_forgetting']:.4f} "
          f"vs LoRA8-noTwin={fe['LoRA r=8 (no twin replay)']['final_forgetting']:.4f} "
          f"vs FullFT+twin={fe['Full FT + twin replay']['final_forgetting']:.4f}")
    tr = {("none" if r["gap"] == "none" else round(float(r["gap"]), 3)): r
          for r in twin_gated_roadmap(SEED + 4)}
    print(f"  - Roadmap cost reduction at gap=0.035: {tr[0.035]['cost_reduction']*100:.1f}% "
          f"with {tr[0.035]['false_accept']:.1f} false accepts; at gap=0.15: "
          f"{tr[0.15]['cost_reduction']*100:.1f}% with {tr[0.15]['false_accept']:.1f} false accepts")
    jt = joint_eval(SEED + 5)
    full = jt[-2]
    print(f"  - DFV-TP Full: zero/cross/dyn/usab = "
          f"{full['metrics']['zero']:.3f}/{full['metrics']['cross']:.3f}/"
          f"{full['metrics']['dynamic']:.3f}/{full['metrics']['usability']:.3f}, "
          f"latency={full['latency']:.2f}ms")


if __name__ == "__main__":
    main()
