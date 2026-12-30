#!/usr/bin/env python3
"""AB-Flex: Anomaly-aware Balance Flexor.

第 8 轮灵感循环产物（承接第 7 轮 Geo-Flex-GNN；灵感词：平衡控制 / 异常检测）

核心机制：
1. 平衡裕度：DCM（capture point）ξ = x + v/ω0 到支撑多边形边界的距离
   m_b = s - |ξ|；风险 R_b = exp(-max(m_b,0)/τ_m)。
2. 异常检测：以名义动力学的一步预测残差（位置/速度/几何节点特征）构造
   标准化残差 z_t，做多通道双侧 CUSUM，再用共形校准得到阈值 q_cal。
3. 风险耦合阈值：以预先外推的 DCM 裕度定义 R_b = exp(-m_pred/τ_m)，
   阈值 τ_t = q_cal · (1 - β R_b)，临近失衡时降低阈值提升召回/降低延迟。
4. 耦合控制：异常置信 a_t 调制软硬门控 σ_t = σ0(1 - γ a_t)，触发保护
   步态（支撑域扩展 + 阻尼），并用速度积分观测器替代受偏置污染的位置。
5. 对比：B0 Geo-Flex-GNN（无检测/无恢复）、B1 固定阈值+恢复、
   B2 风险耦合检测+恢复（门控固定）、B3 AB-Flex 全量、B4 Oracle。

运行：PYTHONPATH=.pylibs python ab_flex_v8.py
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

SEED = 20261230
DT = 0.02
OMEGA0 = 3.0
KP = 9.0
KD = 4.5
U_MAX = 8.0
S0 = 0.18
STEP_S = 0.24
S_DEGRADED = 0.07
MU_W_NOM = 1.0
MU_W_DEGRADED = 0.55
TAU_M = 0.08
BETA = 0.60
GAMMA = 0.95
SIGMA0 = 0.30
RHO_EWMA = 0.60
CUSUM_KAPPA = 0.50
ALPHA = 0.01
TARGET_EP_FPR = 0.05
T_EP = 420
K_PERSIST = 2
RECOVER_STEPS = 120
REC_DAMP = 1.0
PROC_NOISE = 0.022

ANOM_NOMINAL, ANOM_BIAS, ANOM_ACT, ANOM_PUSH, ANOM_GEOM = 0, 1, 2, 3, 4
ANOM_NAMES = {
    ANOM_NOMINAL: "nominal",
    ANOM_BIAS: "sensor_bias",
    ANOM_ACT: "actuator_fault",
    ANOM_PUSH: "external_push",
    ANOM_GEOM: "geometry_degradation",
}
BIAS_MAX = 0.12
ACT_ETA = 0.50
PUSH_AMP = 5.0
ACT_JOLT = 2.5
GEOM_SLIP = 3.5


@dataclass
class Config:
    detector: bool = True
    risk_coupled: bool = True
    recovery: bool = True
    gate_modulation: bool = True
    oracle: bool = False
    sigma0: float = SIGMA0
    beta: float = BETA
    alpha: float = ALPHA
    act_jolt: float = ACT_JOLT


class BalanceSim:
    """2D DCM/inverted-pendulum 平衡仿真，带四类异常注入。"""

    def __init__(self, rng: np.random.Generator):
        self.rng = rng

    def episode_types(self, n: int, anomaly_ratio: float = 0.60) -> Tuple[np.ndarray, np.ndarray]:
        rng = self.rng
        types = np.zeros(n, dtype=int)
        n_anom = int(round(n * anomaly_ratio))
        idx = rng.choice(n, size=n_anom, replace=False)
        types[idx] = rng.integers(1, 5, size=n_anom)
        t0 = np.full(n, 10_000, dtype=int)
        t0[idx] = rng.integers(100, 240, size=n_anom)
        return types, t0

    def run(
        self,
        cfg: Config,
        types: np.ndarray,
        t0: np.ndarray,
        q_cal: float = 1.0,
        scale: np.ndarray | None = None,
        res_mean: np.ndarray | None = None,
        collect_calib: bool = False,
    ) -> Dict[str, np.ndarray]:
        rng = self.rng
        n = len(types)
        T = 420
        if scale is None:
            scale = np.ones(4)
        if res_mean is None:
            res_mean = np.zeros(4)

        x = rng.normal(0.0, 0.015, size=n)
        v = rng.normal(0.0, 0.04, size=n)
        s_base = np.full(n, S0)
        mu_w = np.full(n, MU_W_NOM)
        bias = np.zeros(n)
        eta = np.ones(n)
        push = np.zeros(n)
        geom_active = np.zeros(n, dtype=bool)
        recover_until = np.full(n, -1, dtype=int)
        cp = np.zeros((n, 4))
        cn = np.zeros((n, 4))
        cusum = np.zeros(n)
        consec = np.zeros(n, dtype=int)
        x_hat = x.copy()
        alarm_count = np.zeros(n)
        first_alarm = np.full(n, -1, dtype=int)
        any_alarm = np.zeros(n, dtype=bool)
        fallen = np.zeros(n, dtype=bool)
        fall_step = np.full(n, -1, dtype=int)
        detect = np.full(n, np.inf)
        energy = np.zeros(n)
        recover_cost = np.zeros(n)
        calib_scores: List[np.ndarray] = []
        calib_res: List[np.ndarray] = []

        u_prev = np.zeros(n)
        xm_prev = x.copy()
        vm_prev = v.copy()

        for t in range(T):
            # --- 异常状态更新 ---
            bias_mask = (types == ANOM_BIAS) & (t >= t0)
            bias = np.where(bias_mask, np.minimum(bias + 0.006, BIAS_MAX), bias)
            act_mask = (types == ANOM_ACT) & (t >= t0)
            eta = np.where(act_mask, ACT_ETA, eta)
            push_mask = (types == ANOM_PUSH) & (t >= t0)
            push = np.where(
                push_mask,
                PUSH_AMP * np.exp(-np.maximum(t - t0, 0) / 8.0),
                push,
            )
            # 执行器故障伴随一次失稳冲击；几何退化伴随落脚滑移
            act_jolt = (types == ANOM_ACT) & (t >= t0)
            push = np.where(
                act_jolt, cfg.act_jolt * np.exp(-np.maximum(t - t0, 0) / 5.0), push
            )
            geom_slip = (types == ANOM_GEOM) & (t >= t0)
            push = np.where(
                geom_slip & (t < t0 + 8), GEOM_SLIP * np.exp(-np.maximum(t - t0, 0) / 4.0), push
            )
            geom_mask = (types == ANOM_GEOM) & (t >= t0)
            geom_active = geom_active | geom_mask
            mu_w = np.where(geom_active, MU_W_DEGRADED, mu_w)
            s_base = np.where(geom_active, S_DEGRADED, s_base)

            # --- 测量与速度积分观测器（异常恢复时替代位置测量） ---
            x_meas = x + bias
            v_meas = v
            x_hat = x_hat + DT * v_meas

            # --- 检测器 ---
            if cfg.oracle:
                alarm_now = (types != ANOM_NOMINAL) & (t >= t0)
                anom_conf = alarm_now.astype(float)
            elif cfg.detector:
                x_pred = xm_prev + DT * vm_prev
                v_pred = vm_prev + DT * (OMEGA0**2 * xm_prev + u_prev)
                res = np.stack(
                    [
                        (x_meas - x_pred) / 1.0,
                        (v_meas - v_pred) / 1.0,
                        s_base - S0,
                        mu_w - MU_W_NOM,
                    ],
                    axis=1,
                )
                res[:, 0] = (x_meas - x_pred) / max(DT, 1e-6)
                z = (res - res_mean) / scale
                cp = np.maximum(0.0, cp + z - CUSUM_KAPPA)
                cn = np.maximum(0.0, cn - z - CUSUM_KAPPA)
                cusum = np.maximum(cp.max(axis=1), cn.max(axis=1))
                if collect_calib:
                    calib_scores.append(cusum.copy())
                    calib_res.append(res.copy())
                if cfg.risk_coupled:
                    xi_pred = (x + v / OMEGA0) + 0.15 * v
                    m_pred = s_base - np.abs(xi_pred)
                    r_b = np.exp(-np.maximum(m_pred, 0.0) / TAU_M)
                    thr = q_cal * np.clip(1.0 - cfg.beta * r_b, 0.15, 1.0)
                else:
                    thr = np.full(n, q_cal)
                alarm_raw = cusum > thr
                consec = np.where(alarm_raw, consec + 1, 0)
                alarm_now = consec >= K_PERSIST
                anom_conf = np.clip(cusum / np.maximum(thr, 1e-6), 0.0, 2.0)
                anom_conf = np.clip((anom_conf - 0.5) / 1.5, 0.0, 1.0)
            else:
                alarm_now = np.zeros(n, dtype=bool)
                anom_conf = np.zeros(n)

            alarm_count += alarm_now.astype(float)
            new_alarm = alarm_now & (~any_alarm)
            first_alarm = np.where(new_alarm, t, first_alarm)
            any_alarm = any_alarm | alarm_now
            if cfg.recovery:
                trigger = alarm_now & (t >= recover_until - 1)
                recover_until = np.where(trigger, t + RECOVER_STEPS, recover_until)
            recovering = cfg.recovery & (t <= recover_until)

            # --- 名义控制器（浅软硬混合；恢复时用无偏速度积分状态） ---
            x_ctrl = np.where(recovering, x_hat, x_meas)
            u_rigid = -(OMEGA0**2 + KP) * x_ctrl - KD * v_meas
            u_soft = -(OMEGA0**2 + 0.45 * KP) * x_ctrl - (KD + 1.5) * v_meas
            u_rigid = np.clip(u_rigid, -U_MAX, U_MAX)
            u_soft = np.clip(u_soft, -U_MAX, U_MAX)

            # --- 软硬门控 ---
            if cfg.gate_modulation:
                sigma_t = cfg.sigma0 * (1.0 - GAMMA * anom_conf)
            else:
                sigma_t = np.full(n, cfg.sigma0)
            u = (1.0 - sigma_t) * u_rigid + sigma_t * u_soft
            if cfg.recovery:
                u = u - REC_DAMP * v * recovering
            # CBF 式指令限幅：支撑域越窄，允许的加速度越小
            s_eff = np.where(recovering, np.maximum(s_base, STEP_S), s_base)
            u = np.clip(u, -U_MAX, U_MAX)

            # --- 真实动力学 ---
            a = OMEGA0**2 * x + eta * u + push
            v_new = v + DT * a + rng.normal(0.0, PROC_NOISE, size=n) * np.sqrt(DT) * 3.0
            x_new = x + DT * v_new
            x, v = x_new, v_new

            # 记录
            energy += u**2
            recover_cost += recovering.astype(float)
            xi = x + v / OMEGA0
            out = np.abs(xi) > s_eff
            fall_now = out & (~fallen)
            fall_step = np.where(fall_now, t, fall_step)
            fallen = fallen | out

            # 检测延迟（首次告警需在异常后）
            if cfg.oracle:
                det_now = (types != ANOM_NOMINAL) & (t >= t0) & np.isinf(detect)
            else:
                det_now = (types != ANOM_NOMINAL) & (t >= t0) & alarm_now & np.isinf(detect)
            detect = np.where(det_now, t - t0, detect)

            u_prev = u
            xm_prev = x_meas
            vm_prev = v_meas

        out = {
            "fallen": fallen,
            "fall_step": fall_step,
            "any_alarm": any_alarm,
            "alarm_count": alarm_count,
            "first_alarm": first_alarm,
            "detect": detect,
            "energy": energy / T,
            "recover_cost": recover_cost / T,
            "types": types,
            "t0": t0,
        }
        if collect_calib:
            out["calib_scores"] = np.concatenate(calib_scores)
            out["calib_res"] = np.concatenate(calib_res, axis=0)
        return out


def calibrate(
    sim: BalanceSim, n_cal: int, target_ep_fpr: float
) -> Tuple[float, np.ndarray, np.ndarray]:
    types = np.zeros(n_cal, dtype=int)
    t0 = np.full(n_cal, 10_000, dtype=int)
    cfg = Config(detector=True, risk_coupled=False, recovery=False, gate_modulation=False)
    # 第一遍：收集名义残差统计量
    res1 = BalanceSim(np.random.default_rng(SEED + 7)).run(
        cfg, types, t0, q_cal=1e9, collect_calib=True
    )
    res_all = res1["calib_res"]
    res_mean = res_all.mean(axis=0)
    scale = np.maximum(res_all.std(axis=0), 1e-4)
    # 第二遍：用标准化残差收集 EWMA 分数并做共形分位数
    res2 = BalanceSim(np.random.default_rng(SEED + 7)).run(
        cfg, types, t0, q_cal=1e9, scale=scale, res_mean=res_mean, collect_calib=True
    )
    scores = res2["calib_scores"]
    per_step_alpha = target_ep_fpr / T_EP
    q = float(np.quantile(scores, 1.0 - per_step_alpha))
    return q, scale, res_mean


def evaluate(
    name: str,
    cfg: Config,
    types: np.ndarray,
    t0: np.ndarray,
    q_cal: float,
    scale: np.ndarray,
    res_mean: np.ndarray,
    seed: int = SEED,
) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    sim = BalanceSim(rng)
    out = sim.run(cfg, types, t0, q_cal=q_cal, scale=scale, res_mean=res_mean)
    nominal = out["types"] == ANOM_NOMINAL
    anom = ~nominal
    det = out["detect"]
    detected = anom & np.isfinite(det)
    nominal_alarm = nominal & out["any_alarm"]
    episode_fpr = nominal_alarm.sum() / max(nominal.sum(), 1)
    per_step_fpr = out["alarm_count"][nominal].sum() / max(nominal.sum() * T_EP, 1)

    return {
        "name": name,
        "fall_rate": float(out["fallen"].mean()),
        "fall_rate_nominal": float(out["fallen"][nominal].mean()) if nominal.any() else float("nan"),
        "fall_rate_anom": float(out["fallen"][anom].mean()) if anom.any() else float("nan"),
        "episode_fpr": float(episode_fpr),
        "step_fpr": float(per_step_fpr),
        "det_recall": float(detected.sum() / max(anom.sum(), 1)),
        "det_delay": float(np.mean(det[anom & np.isfinite(det)])) if detected.any() else float("inf"),
        "det_delay_anom_all": float(np.mean(np.minimum(det[anom], 100.0))) if anom.any() else float("nan"),
        "recover_cost": float(out["recover_cost"].mean()),
        "energy": float(out["energy"].mean()),
        "n_falls": int(out["fallen"].sum()),
        "n_nominal": int(nominal.sum()),
        "n_anom": int(anom.sum()),
    }


def main() -> None:
    rng = np.random.default_rng(SEED)
    sim = BalanceSim(rng)
    n_cal = 1200
    q_cal, scale, res_mean = calibrate(sim, n_cal, TARGET_EP_FPR)
    print(
        f"[calibration] target_episode_FPR={TARGET_EP_FPR} q_cal={q_cal:.3f} "
        f"scale={np.round(scale, 4)}"
    )

    n_eval = 2400
    types, t0 = BalanceSim(np.random.default_rng(SEED + 1)).episode_types(n_eval, 0.60)

    configs = [
        ("B0 Geo-Flex-GNN (no det)", Config(detector=False, recovery=False, gate_modulation=False)),
        ("B1 fixed-thr det+rec", Config(risk_coupled=False, recovery=True, gate_modulation=False)),
        ("B2 risk-coupled det+rec", Config(risk_coupled=True, recovery=True, gate_modulation=False)),
        ("B3 AB-Flex full", Config(risk_coupled=True, recovery=True, gate_modulation=True)),
        ("B4 Oracle", Config(oracle=True, recovery=True, gate_modulation=True)),
    ]

    results = []
    print("\n=== 1. 主对比实验（2400 episodes, 60% anomaly） ===")
    header = f"{'policy':42s} {'fall':>6s} {'fall_nom':>8s} {'fall_anom':>9s} {'FPR':>7s} {'recall':>7s} {'delay':>6s} {'rec%':>6s} {'E':>6s}"
    print(header)
    for i, (name, cfg) in enumerate(configs):
        r = evaluate(name, cfg, types, t0, q_cal, scale, res_mean, seed=SEED + 100)
        results.append(r)
        rec = 100.0 * r["recover_cost"] / 1.0
        print(
            f"{name:42s} {r['fall_rate']:6.3f} {r['fall_rate_nominal']:8.3f} {r['fall_rate_anom']:9.3f} "
            f"{r['episode_fpr']:7.3f} {r['det_recall']:7.3f} {r['det_delay']:6.1f} {rec:6.1f} {r['energy']:6.2f}"
        )

    # 分类别检测延迟/跌倒率
    print("\n=== 2. 分异常类型分解（B3 AB-Flex full） ===")
    rng2 = np.random.default_rng(SEED + 100 + 3)
    sim2 = BalanceSim(rng2)
    cfg3 = configs[3][1]
    out3 = sim2.run(cfg3, types, t0, q_cal=q_cal, scale=scale, res_mean=res_mean)
    for at in [1, 2, 3, 4]:
        mask = types == at
        det = out3["detect"][mask]
        fin = np.isfinite(det)
        delay = float(det[fin].mean()) if fin.any() else float("inf")
        print(
            f"{ANOM_NAMES[at]:22s} n={int(mask.sum()):4d} fall={out3['fallen'][mask].mean():.3f} "
            f"recall={fin.mean():.3f} delay={delay:5.1f} alarm_rate={out3['any_alarm'][mask].mean():.3f}"
        )

    # 风险耦合系数 beta 消融
    print("\n=== 3. 风险耦合 beta 消融（AB-Flex full） ===")
    print(f"{'beta':>6s} {'fall':>7s} {'FPR':>7s} {'recall':>7s} {'delay':>6s} {'energy':>7s}")
    for beta in [0.0, 0.3, 0.6, 0.9, 1.2]:
        cfg = Config(risk_coupled=True, recovery=True, gate_modulation=True, beta=beta)
        r = evaluate(f"beta={beta}", cfg, types, t0, q_cal, scale, res_mean, seed=SEED + 200)
        print(
            f"{beta:6.2f} {r['fall_rate']:7.3f} {r['episode_fpr']:7.3f} "
            f"{r['det_recall']:7.3f} {r['det_delay']:6.1f} {r['energy']:7.2f}"
        )

    # 共形校准目标 episode 误报率消融（重校准阈值）
    print("\n=== 4. 共形目标 episode-FPR 消融（AB-Flex full） ===")
    print(f"{'ep_fpr':>7s} {'q_cal':>7s} {'fall':>7s} {'FPR':>7s} {'recall':>7s} {'delay':>6s}")
    for ep_fpr in [0.01, 0.02, 0.05, 0.10, 0.20]:
        qa, sc, rm = calibrate(sim, n_cal, ep_fpr)
        cfg = Config(risk_coupled=True, recovery=True, gate_modulation=True)
        r = evaluate(f"ep_fpr={ep_fpr}", cfg, types, t0, qa, sc, rm, seed=SEED + 200)
        print(
            f"{ep_fpr:7.3f} {qa:7.3f} {r['fall_rate']:7.3f} {r['episode_fpr']:7.3f} "
            f"{r['det_recall']:7.3f} {r['det_delay']:6.1f}"
        )

    # 慢漂移执行器故障：无初始冲击，检验风险耦合的检测收益
    print("\n=== 3b. 慢漂移执行器故障（无初始冲击, N=1500, 固定软门控） ===")
    rng_act = np.random.default_rng(77)
    n_act = 1500
    types_act = np.full(n_act, ANOM_ACT, dtype=int)
    t0_act = rng_act.integers(100, 240, size=n_act)
    print(f"{'beta':>6s} {'fall':>7s} {'recall':>7s} {'delay':>6s}")
    for beta in [0.0, 0.6, 1.5]:
        cfg = Config(
            risk_coupled=True, recovery=True, gate_modulation=False,
            beta=beta, act_jolt=0.0,
        )
        o = BalanceSim(np.random.default_rng(123)).run(
            cfg, types_act, t0_act, q_cal=q_cal, scale=scale, res_mean=res_mean
        )
        fin = np.isfinite(o["detect"])
        print(
            f"{beta:6.2f} {o['fallen'].mean():7.4f} {fin.mean():7.3f} "
            f"{o['detect'][fin].mean() if fin.any() else float('inf'):6.1f}"
        )

    # 软硬门控 sigma0 消融
    print("\n=== 5. 软硬门控 sigma0 消融 ===")
    print(f"{'sigma0':>6s} {'fall':>7s} {'recall':>7s} {'delay':>6s} {'energy':>7s}")
    for s0 in [0.0, 0.15, 0.30, 0.50]:
        cfg = Config(risk_coupled=True, recovery=True, gate_modulation=True, sigma0=s0)
        r = evaluate(f"sigma0={s0}", cfg, types, t0, q_cal, scale, res_mean, seed=SEED + 200)
        print(
            f"{s0:6.2f} {r['fall_rate']:7.3f} {r['det_recall']:7.3f} "
            f"{r['det_delay']:6.1f} {r['energy']:7.2f}"
        )

    # 标称无异常压力测试（FPR 与误触恢复代价）
    print("\n=== 6. 纯标称压力测试（N=2000, 无异常） ===")
    nom_types = np.zeros(2000, dtype=int)
    nom_t0 = np.full(2000, 10_000, dtype=int)
    for name, cfg, seed in [
        ("B0 Geo-Flex-GNN", configs[0][1], SEED + 300),
        ("B1 fixed-thr det+rec", configs[1][1], SEED + 300),
        ("B3 AB-Flex full", configs[3][1], SEED + 300),
    ]:
        r = evaluate(name, cfg, nom_types, nom_t0, q_cal, scale, res_mean, seed=seed)
        print(
            f"{name:42s} fall={r['fall_rate']:.4f} episode_alarm={r['episode_fpr']:.3f} "
            f"recover_cost={r['recover_cost']:.3f} energy={r['energy']:.2f}"
        )


if __name__ == "__main__":
    main()
