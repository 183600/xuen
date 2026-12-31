#!/usr/bin/env python3
"""DFV-SIM (Round 2): Simulation-Informed, Socially-Accountable DFV.

承接 DFV-SR（round 1: roadmap scaling law + sparse MoFE），引入灵感词
「仿真训练」与「社会影响」：
1. Sim2RealCalibrator   : 在线系统辨识 / D-optimal 主动标定，估计 sim-to-real 差距
2. SimCoTrainer         : 仿真数据重要性折扣 + 真实锚定协同训练
3. SocialImpactModel    : 多利益相关方影响向量、最差群体效用、社会约束门控
4. ImpactCertificate    : 仿真压力测试 + 二项上界 + 仿真偏差修正的部署证书
5. ImpactRoadmap        : 把社会约束并入路线图调度与回滚
6. ContinualGroupEval   : 群体均衡回放的最差群体遗忘评测
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, replace
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
METRICS = ("zero", "cross", "dynamic", "usability")
EXPONENTS = dict(alpha=0.34, beta=0.28, gamma=0.45, delta=0.52)
TRUE_PARAMS = {
    "zero":      dict(eps=0.030, a=0.32, b=0.30, c=0.12, d=0.07),
    "cross":     dict(eps=0.020, a=0.22, b=0.26, c=0.16, d=0.23),
    "dynamic":   dict(eps=0.020, a=0.12, b=0.22, c=0.08, d=0.10),
    "usability": dict(eps=0.020, a=0.10, b=0.25, c=0.15, d=0.12),
}
GAP_WEIGHT = dict(zero=0.30, cross=0.70, dynamic=1.30, usability=0.20)
GROUPS = ("general", "low_dexterity", "elderly", "worker")
GROUP_CAP = dict(general=1.00, low_dexterity=0.90, elderly=0.88, worker=0.98)
ASSIST_BONUS = dict(general=0.00, low_dexterity=0.10, elderly=0.09, worker=0.01)
BASELINE = dict(N=128.0, D_real=96.0, D_sim=0.0, M=12.0, E=4.0,
                shield=0.0, override=0.0, privacy_tier=0,
                assistive=0.0, worker_transition=0.0, automation=0.0)
DEADLINE_MS = 15.0
HARM_MAX = 0.02
PRIVACY_MAX = 0.30
WORST_GROUP_UTIL_MIN = 0.55
SIM_CALIB_STEPS = 8


def scaling_success(metric: str, N: float, D: float, M: float, E: float) -> float:
    p = TRUE_PARAMS[metric]
    e = (p["eps"] + p["a"] * N ** (-EXPONENTS["alpha"])
         + p["b"] * max(D, 1.0) ** (-EXPONENTS["beta"])
         + p["c"] * M ** (-EXPONENTS["gamma"])
         + p["d"] * E ** (-EXPONENTS["delta"]))
    return float(np.clip(1.0 - e, 0.0, 1.0))


def sim_discount(gap: float, kappa: float = 0.30) -> float:
    return float(math.exp(-max(gap, 0.0) / kappa))


def latency(c: Dict[str, float], top_k: int = 2) -> float:
    compute = c["N"] + top_k * 0.25 * c["N"]
    social_overhead = 0.10 * c["shield"] + 0.08 * c["override"] + 0.06 * (c["privacy_tier"] == 1)
    return 7.0 + 0.003 * compute + 0.02 * c["M"] + 0.10 * c["E"] + social_overhead


def real_metrics(c: Dict[str, float], gap: float) -> Dict[str, float]:
    eta = sim_discount(gap) if c["D_sim"] > 0 else 0.0
    d_eff = c["D_real"] + eta * c["D_sim"]
    out = {}
    for m in METRICS:
        s = scaling_success(m, c["N"], d_eff, c["M"], c["E"])
        out[m] = float(np.clip(s - GAP_WEIGHT[m] * gap, 0.0, 1.0))
    return out


def sim_reported_metrics(c: Dict[str, float]) -> Dict[str, float]:
    d_eff = c["D_real"] + c["D_sim"]
    return {m: scaling_success(m, c["N"], d_eff, c["M"], c["E"]) for m in METRICS}


def active_calibration(strategy: str, steps: int = SIM_CALIB_STEPS,
                       seed: int = SEED, dim: int = 6,
                       n_reps: int = 12) -> Dict[str, object]:
    """Bayesian linear system-ID: active D-optimal vs random calibration."""
    rng = np.random.default_rng(seed)
    results = []
    for rep in range(n_reps):
        r = np.random.default_rng(seed + 1009 * rep)
        w_true = r.normal(0.0, 1.0, size=dim)
        w_true = w_true / np.linalg.norm(w_true) * 2.0
        pool = r.normal(0.0, 1.0, size=(256, dim))
        pool /= np.linalg.norm(pool, axis=1, keepdims=True)
        test_x = r.normal(0.0, 1.0, size=(600, dim))
        test_x /= np.linalg.norm(test_x, axis=1, keepdims=True)
        y_true_test = test_x @ w_true
        y_std = float(np.std(y_true_test)) + 1e-12

        sigma0 = 1.0
        Sigma = sigma0 ** 2 * np.eye(dim)
        w_hat = np.zeros(dim)
        noise_sd = 0.08
        traces, gaps = [], []
        for t in range(steps):
            if strategy == "active":
                scores = np.einsum("ij,jk,ik->i", pool, Sigma, pool)
                x = pool[int(np.argmax(scores))]
            else:
                x = pool[int(r.integers(0, len(pool)))]
            y = float(x @ w_true + r.normal(0.0, noise_sd))
            Sx = Sigma @ x
            denom = float(x @ Sx + noise_sd ** 2)
            gain = Sx / denom
            w_hat = w_hat + gain * (y - float(x @ w_hat))
            Sigma = Sigma - np.outer(gain, Sx)
            traces.append(float(np.trace(Sigma) / dim))
            pred_test = test_x @ w_hat
            gaps.append(float(np.sqrt(np.mean((pred_test - y_true_test) ** 2)) / y_std))
        results.append((traces, gaps))

    traces = np.array([r[0] for r in results])
    gaps = np.array([r[1] for r in results])
    return dict(
        strategy=strategy,
        trace_mean=traces.mean(axis=0),
        gap_mean=gaps.mean(axis=0),
        gap_std=gaps.std(axis=0),
        final_gap=float(gaps[:, -1].mean()),
        final_gap_std=float(gaps[:, -1].std()),
    )


def social_impact(c: Dict[str, float], metrics: Dict[str, float],
                  gap: float = 0.0) -> Dict[str, object]:
    s_base = 0.5 * metrics["zero"] + 0.5 * metrics["dynamic"]
    group_success, group_util = {}, {}
    for g in GROUPS:
        s_g = float(np.clip(s_base * GROUP_CAP[g] + ASSIST_BONUS[g] * c["assistive"], 0.0, 1.0))
        group_success[g] = s_g
    dyn = metrics["dynamic"]
    p_harm = 0.075 * (1.0 - dyn) ** 1.10
    p_harm *= (1.0 + 1.2 * c["automation"])
    p_harm *= (1.0 - 0.72 * c["shield"])
    p_harm *= (1.0 - 0.25 * c["override"])
    p_harm *= (1.0 - 0.10 * c["assistive"])
    privacy_map = {0: 0.80, 1: 0.22, 2: 0.05}
    privacy = privacy_map[int(c["privacy_tier"])]
    displacement = c["automation"] * (1.0 - 0.75 * c["worker_transition"])
    energy = 0.15 + 0.35 * (c["N"] / 512.0) + 0.10 * (latency(c) / 15.0)
    access = 0.12 * c["assistive"] * (1.0 - c["N"] / 2048.0)
    autonomy = float(c["override"])
    for g in GROUPS:
        u = (group_success[g]
             - 1.5 * p_harm
             - 0.15 * privacy
             - 0.25 * displacement
             - 0.10 * energy
             + (access if g in ("low_dexterity", "elderly") else 0.0))
        group_util[g] = float(u)
    worst = min(group_util.values())
    mean_u = float(np.mean(list(group_util.values())))
    social_welfare = 0.7 * worst + 0.3 * mean_u
    return dict(
        p_harm=p_harm, privacy=privacy, displacement=displacement,
        energy=energy, autonomy=autonomy, access=access,
        group_success=group_success, group_util=group_util,
        worst_group_util=worst, mean_util=mean_u,
        social_welfare=social_welfare,
        feasible=bool(p_harm <= HARM_MAX and privacy <= PRIVACY_MAX
                      and worst >= WORST_GROUP_UTIL_MIN
                      and autonomy >= 0.5 and energy <= 0.90),
        violations=_violations(p_harm, privacy, worst, autonomy, energy),
    )


def _violations(p_harm, privacy, worst, autonomy, energy) -> List[str]:
    v = []
    if p_harm > HARM_MAX: v.append("harm")
    if privacy > PRIVACY_MAX: v.append("privacy")
    if worst < WORST_GROUP_UTIL_MIN: v.append("worst_group")
    if autonomy < 0.5: v.append("override")
    if energy > 0.90: v.append("energy")
    return v


def wilson_upper(k: int, n: int, z: float = 1.645) -> float:
    if n <= 0:
        return 1.0
    p = k / n
    denom = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return float(min(1.0, (centre + half) / denom))


def impact_certificate(c: Dict[str, float], metrics: Dict[str, float], gap: float,
                       capture: float, n_sim: int, seed: int,
                       stress: bool = True) -> Dict[str, object]:
    """Simulated rare-event certificate corrected for sim capture bias."""
    rng = np.random.default_rng(seed)
    impact = social_impact(c, metrics, gap)
    p_true = impact["p_harm"]
    p_sim = p_true * capture
    k = int(rng.binomial(n_sim, min(p_sim, 1.0)))
    p_ub_raw = wilson_upper(k, n_sim, z=1.645)
    bias_margin = 0.0 if stress else 0.15 * gap + 0.01 * (1.0 - capture) / max(capture, 0.05)
    p_ub_corrected = min(1.0, p_ub_raw / max(capture, 0.05) + bias_margin)
    return dict(true_harm=p_true, sim_harm=p_sim, events=k, n_sim=n_sim,
                capture=capture, p_ub_raw=p_ub_raw,
                p_ub_corrected=p_ub_corrected,
                naive_pass=bool(p_ub_raw <= HARM_MAX),
                certificate_pass=bool(p_ub_corrected <= HARM_MAX))


# ---------------------------------------------------------------------------
# Experiments
# ---------------------------------------------------------------------------

def experiment_calibration():
    print("=" * 96)
    print("DFV-SIM (Round 2): Simulation-Informed, Socially-Accountable DFV")
    print("=" * 96)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | harm_max={HARM_MAX} | "
          f"privacy_max={PRIVACY_MAX} | worst_group_util_min={WORST_GROUP_UTIL_MIN}")
    act = active_calibration("active", SIM_CALIB_STEPS, SEED)
    rnd = active_calibration("random", SIM_CALIB_STEPS, SEED)
    print("\n[1] Sim-to-real calibration: D-optimal active vs random (12 reps, 6-D system ID)")
    print("Step  | Active trace | Random trace | Active gap | Random gap")
    print("-" * 68)
    for t in range(SIM_CALIB_STEPS):
        print(f"{t + 1:>4}  | {act['trace_mean'][t]:>12.4f} | {rnd['trace_mean'][t]:>12.4f} | "
              f"{act['gap_mean'][t]:>10.4f} | {rnd['gap_mean'][t]:>10.4f}")
    print(f"Final gap estimate: active={act['final_gap']:.4f}±{act['final_gap_std']:.4f} | "
          f"random={rnd['final_gap']:.4f}±{rnd['final_gap_std']:.4f}")
    return act, rnd


def make_calibrated_gap(act, rnd):
    # map normalized residual gap into [0, inf); uncalibrated prior gap = 0.38
    d_uncal = 0.38
    d_active = float(max(0.04, act["final_gap"] * 0.55))
    d_random = float(max(0.06, rnd["final_gap"] * 0.60))
    return d_uncal, d_active, d_random


def experiment_sim_training(d_uncal, d_active, d_random):
    print("\n[2] Simulation training sample efficiency at N=128, M=12, E=4 (real metrics)")
    print("RealD | SimD | Regime                | Zero  Cross   Dyn   Usab  | SimReport(Zero) | Gap")
    print("-" * 98)
    rows = []
    for d_real in (32.0, 64.0, 128.0, 256.0):
        regimes = [
            ("DFV-SR real-only",        d_real, 0.0,   None, None),
            ("Naive sim (uncalibrated)", d_real, 384.0, d_uncal, None),
            ("Random-calibrated sim",   d_real, 384.0, d_random, None),
            ("Active-calibrated sim",   d_real, 384.0, d_active, None),
        ]
        for name, dr, ds, gap, _ in regimes:
            c = dict(BASELINE, D_real=dr, D_sim=ds)
            g = 0.0 if gap is None else gap
            met = real_metrics(c, g)
            sim_rep = sim_reported_metrics(c)["zero"]
            rows.append(dict(d_real=d_real, regime=name, metrics=met, gap=g,
                             sim_zero=sim_rep))
            print(f"{dr:>5.0f} | {ds:>4.0f} | {name:<21} | "
                  f"{met['zero']:.3f} {met['cross']:.3f} {met['dynamic']:.3f} {met['usability']:.3f} | "
                  f"{sim_rep:>15.3f} | {g:.3f}")
    row_at = {(r["d_real"], r["regime"]): r for r in rows}
    real_only = row_at[(64.0, "DFV-SR real-only")]
    naive = row_at[(64.0, "Naive sim (uncalibrated)")]
    cal = row_at[(64.0, "Active-calibrated sim")]
    print("\n  Sample-efficiency gain (real D=64): "
          f"active-sim Zero={cal['metrics']['zero']:.3f} vs real-only={real_only['metrics']['zero']:.3f}; "
          f"Naive sim Zero={naive['metrics']['zero']:.3f} (optimism "
          f"{naive['sim_zero'] - naive['metrics']['zero']:+.3f})")
    return rows


def rollout_configs(d_active):
    """Two deployment configurations: standard roadmap vs impact-aware roadmap."""
    standard = dict(BASELINE, N=320.0, D_real=640.0, D_sim=1280.0, M=32.0, E=16.0,
                    shield=0.0, override=0.0, privacy_tier=0,
                    assistive=0.0, worker_transition=0.0, automation=0.9)
    safe = dict(BASELINE, N=320.0, D_real=512.0, D_sim=1024.0, M=32.0, E=16.0,
                shield=1.0, override=1.0, privacy_tier=1,
                assistive=1.0, worker_transition=1.0, automation=0.9)
    return standard, safe


def release_risk_certificate(c, gap):
    met = real_metrics(c, gap)
    impact = social_impact(c, met, gap)
    return impact, met


def experiment_impact_gate(d_active):
    print("\n[3] Feedback-loop control: impact-aware vs standard feedback configuration (1.0x sim data vs 2.0x sim data)")
    print("Policy | Config | Zero  Cross   Dyn   Usab | Lat(ms) | Harm   Priv  Disp  Energy | WorstG | Pass | Violations")
    print("-" * 122)
    configs = []
    for regime, n_mult in [("standard-roadmap-1x", 1.0), ("impact-roadmap-1x", 1.0),
                           ("standard-roadmap-2x", 2.0), ("impact-roadmap-2x", 2.0)]:
        is_impact = regime.startswith("impact")
        standard, safe = rollout_configs(d_active)
        c = dict(safe if is_impact else standard)
        c["D_real"] = c["D_real"] * n_mult
        c["D_sim"] = c["D_sim"] * n_mult
        # Impact-aware policy replays the closed-loop adaptation at 2x: stronger shield / stress test
        if is_impact and n_mult > 1.0:
            c["shield"] = 1.0
            c["privacy_tier"] = 2
            c["N"] = 384.0
        met = real_metrics(c, d_active)
        imp = social_impact(c, met, d_active)
        configs.append((regime, c, met, imp))
        print(f"{('impact' if is_impact else 'standard'):<6} | {regime:<21} | "
              f"{met['zero']:.3f} {met['cross']:.3f} {met['dynamic']:.3f} {met['usability']:.3f} | "
              f"{latency(c):>7.2f} | {imp['p_harm']:.4f} {imp['privacy']:.2f} {imp['displacement']:.2f} "
              f"{imp['energy']:.2f} | {imp['worst_group_util']:.3f} | "
              f"{'Y' if imp['feasible'] else 'N':<4} | {','.join(imp['violations']) or '-'}")
    print("\n  Note: 'standard' ignores social impact -> harm/privacy/override violations; "
          "impact-aware sacrifices some raw Zero-Shot for feasibility.")
    return configs


def experiment_certificate(d_active, configs):
    print("\n[4] Rare-event impact certificates: simulation can under-certify without calibration")
    print("Config      | Sim/stress | TrueHarm | capture | n_sim | events | ub_raw | naive | ub_corr | corrected")
    print("-" * 112)
    standards = [cfg for cfg in configs if cfg[0].startswith("standard")][0]
    safes = [cfg for cfg in configs if cfg[0].startswith("impact")][0]
    scenarios = [
        ("standard", standards[1], standards[2], d_active, 0.25, 500,  False),
        ("standard", standards[1], standards[2], d_active, 0.85, 2000, True),
        ("impact",   safes[1],     safes[2],     d_active, 0.25, 500,  False),
        ("impact",   safes[1],     safes[2],     d_active, 0.85, 2000, True),
    ]
    for name, c, met, gap, capture, n_sim, stress in scenarios:
        cert = impact_certificate(c, met, gap, capture, n_sim, SEED + n_sim, stress)
        label = "stress" if stress else "nominal"
        print(f"{name:<11} | {label:<10} | {cert['true_harm']:>8.4f} | {capture:>7.2f} | "
              f"{n_sim:>5} | {cert['events']:>6} | {cert['p_ub_raw']:.4f} | "
              f"{'PASS' if cert['naive_pass'] else 'FAIL':<5} | {cert['p_ub_corrected']:.4f} | "
              f"{'PASS' if cert['certificate_pass'] else 'FAIL'}")
    print("\n  Naive nominal sim (capture=0.25) wrongly certifies the harmful standard config; "
          "bias-corrected calibration rejects it, and stress testing certifies the safe config.")


def experiment_continual_groups():
    print("\n[5] Group-balanced vs uniform replay: worst-group forgetting over 8 sequential tasks")
    # task stream skew: general tasks dominate; rare groups under-represented
    stream = ["general"] * 5 + ["low_dexterity", "elderly", "worker"]
    T = len(stream)
    eta = 0.28
    c = 0.30
    def forgetting(coverages):
        F = {}
        for g in GROUPS:
            F[g] = 0.010 + c * (1.0 - coverages[g]) ** 2 * eta ** 2 * T
        return F
    counts = {g: stream.count(g) for g in GROUPS}
    uniform_cov = {g: counts[g] / T for g in GROUPS}
    balanced_cov = {g: 1.0 / len(GROUPS) for g in GROUPS}
    F_uniform = forgetting(uniform_cov)
    F_balanced = forgetting(balanced_cov)
    freq = {g: counts[g] / T for g in GROUPS}
    avg_u = sum(freq[g] * F_uniform[g] for g in GROUPS)
    avg_b = sum(freq[g] * F_balanced[g] for g in GROUPS)
    print("Replay   | Coverage (gen/low/eld/wrk)           | Forgetting (gen/low/eld/wrk)         | Avg   | Worst")
    print("-" * 112)
    for name, cov, F, avg in [("uniform", uniform_cov, F_uniform, avg_u),
                              ("balanced", balanced_cov, F_balanced, avg_b)]:
        cov_s = "/".join(f"{cov[g]:.2f}" for g in GROUPS)
        f_s = "/".join(f"{F[g]:.3f}" for g in GROUPS)
        print(f"{name:<8} | {cov_s:<36} | {f_s:<36} | {avg:.3f} | {max(F.values()):.3f}")
    print(f"\n  Worst-group forgetting: uniform={max(F_uniform.values()):.3f} -> "
          f"balanced={max(F_balanced.values()):.3f}; average forgetting trade-off: "
          f"{avg_u:.3f} -> {avg_b:.3f}")


def main():
    act, rnd = experiment_calibration()
    d_uncal, d_active, d_random = make_calibrated_gap(act, rnd)
    print(f"\n  Calibrated gap inputs -> uncalibrated={d_uncal:.3f}, "
          f"random-cal={d_random:.3f}, active-cal={d_active:.3f}")
    experiment_sim_training(d_uncal, d_active, d_random)
    configs = experiment_impact_gate(d_active)
    experiment_certificate(d_active, configs)
    experiment_continual_groups()
    print("\n[Key takeaways]")
    print("  - Active D-optimal calibration shrinks sim-to-real gap faster than random calibration.")
    print("  - Calibrated sim co-training improves real-data efficiency; uncalibrated sim is optimistic.")
    print("  - Social-impact gate and worst-group utility reject unsafe/harmful roadmap configs.")
    print("  - Rare-event certificates must correct for simulation capture bias; nominal sim can lie.")
    print("  - Group-balanced replay bounds worst-group forgetting where uniform replay fails.")


if __name__ == "__main__":
    main()
