#!/usr/bin/env python3
"""DFV-SI (Round 1): Service-Blueprint-guided Interactive Imitation Flow.

灵感词：模仿学习 / 服务设计。承接 DFV-SR（可扩展路线图 + 稀疏 MoFE +
形态适配器）与 DFV-R（在线深度拓扑 + 流匹配策略 + 开放词汇锚定）：
  1) ServiceBlueprint     : 服务蓝图（接触点/失败点/风险/人工查询成本/恢复动作）
  2) ImitationPolicySim   : 流匹配模仿策略的协变量漂移与复合误差代理模型
  3) TouchpointQueryer    : 服务蓝图加权主动 DAgger 查询分配（次模贪心）
  4) ServiceQuality       : SERVQUAL 五维服务质量和差距评估
  5) evaluate()           : BC / DAgger 变体 / 消融 / 预算扫描 / 恢复实验

运行:
  PYTHONPATH=.pylibs python3 sb_imitation_dfv_r1.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
T = 24

TOUCHPOINTS = [
    dict(name="T0 Request/Confirm", lo=0, hi=2, risk=0.45, qcost=0.35,
         intrinsic_u=0.16, fail_thr=0.16, hard_prob=0.00,
         recovery="re-confirm", rec_prob=0.94, rec_cost=0.25,
         front="receive request, confirm goal", back="language grounding + task parse"),
    dict(name="T1 Approach", lo=3, hi=6, risk=0.80, qcost=0.55,
         intrinsic_u=0.24, fail_thr=0.105, hard_prob=0.07,
         recovery="reobserve", rec_prob=0.86, rec_cost=0.45,
         front="robot moves toward object", back="incremental depth topology"),
    dict(name="T2 Grasp/Align", lo=7, hi=11, risk=1.85, qcost=1.10,
         intrinsic_u=0.36, fail_thr=0.085, hard_prob=0.20,
         recovery="regrasp", rec_prob=0.76, rec_cost=0.85,
         front="align gripper and grasp", back="rectified flow + contact check"),
    dict(name="T3 Transfer", lo=12, hi=17, risk=1.35, qcost=0.80,
         intrinsic_u=0.29, fail_thr=0.085, hard_prob=0.14,
         recovery="replan", rec_prob=0.80, rec_cost=0.70,
         front="carry object to target", back="dynamic obstacle avoidance"),
    dict(name="T4 Handover/Confirm", lo=18, hi=23, risk=0.80, qcost=0.60,
         intrinsic_u=0.22, fail_thr=0.130, hard_prob=0.03,
         recovery="reorient", rec_prob=0.88, rec_cost=0.40,
         front="deliver and confirm receipt", back="usability + user feedback"),
]

STEP_TO_TP: List[int] = []
for _i, _tp in enumerate(TOUCHPOINTS):
    STEP_TO_TP.extend([_i] * (_tp["hi"] - _tp["lo"] + 1))
assert len(STEP_TO_TP) == T

COV_C0 = 6.0
R0 = 0.065
R1 = 0.105
SIGMA_BASE = 0.013
SHIFT_AMP = 6.0
GOAL_THR = 0.12


@dataclass
class EpisodeResult:
    first_pass_success: bool
    service_success: bool
    hard_violation: bool
    recovery_attempts: int
    recovery_successes: int
    final_dev: float
    peak_dev: float
    trajectory_devs: List[float] = field(default_factory=list)


def effective_cov(cov: np.ndarray) -> np.ndarray:
    return cov / (cov + COV_C0)


def run_episode(cov: np.ndarray, rng: np.random.Generator,
                recovery_enabled: bool = True,
                shifted: bool = False) -> EpisodeResult:
    g = effective_cov(cov)
    d = abs(rng.normal(0.0, 0.006))
    peak = d
    first_pass = True
    hard = False
    failed = False
    attempts = 0
    recovered = 0
    devs: List[float] = []
    for t in range(T):
        tp = STEP_TO_TP[t]
        p = TOUCHPOINTS[tp]
        fail_thr = p["fail_thr"]
        hard_prob = p["hard_prob"]
        if shifted and tp == 3:
            fail_thr = 0.068
            hard_prob = 0.24
        R = R0 + R1 * g[tp]
        sigma = (SIGMA_BASE * (1.0 + p["intrinsic_u"]) * (1.0 - 0.45 * g[tp])
                 * (1.0 + SHIFT_AMP * max(0.0, d - R)))
        d = 0.90 * d + abs(rng.normal(0.0, sigma))
        d = min(d, 1.5)
        peak = max(peak, d)
        devs.append(d)
        if d > fail_thr:
            first_pass = False
            if not failed:
                attempts += 1
                is_hard = rng.random() < hard_prob
                if is_hard:
                    hard = True
                    failed = True
                elif recovery_enabled and rng.random() < p["rec_prob"] * (0.75 + 0.25 * g[tp]):
                    recovered += 1
                    d = 0.35 * d
                else:
                    failed = True
    success = (not failed) and (d <= GOAL_THR)
    return EpisodeResult(
        first_pass_success=first_pass and d <= GOAL_THR,
        service_success=success,
        hard_violation=hard,
        recovery_attempts=attempts,
        recovery_successes=recovered,
        final_dev=float(d),
        peak_dev=float(peak),
        trajectory_devs=devs,
    )


def eval_policy(cov: np.ndarray, n_episodes: int, seed: int,
                recovery_enabled: bool = True,
                shifted: bool = False) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    res = [run_episode(cov, rng, recovery_enabled, shifted)
           for _ in range(n_episodes)]
    n = len(res)
    return dict(
        first_pass=float(np.mean([r.first_pass_success for r in res])),
        service_success=float(np.mean([r.service_success for r in res])),
        hard_violation=float(np.mean([r.hard_violation for r in res])),
        recovery_rate=float(sum(r.recovery_successes for r in res)
                            / max(1, sum(r.recovery_attempts for r in res))),
        final_dev=float(np.mean([r.final_dev for r in res])),
        peak_dev=float(np.mean([r.peak_dev for r in res])),
        p95_dev=float(np.percentile([r.peak_dev for r in res], 95)),
    )


def u_intrinsic_vec() -> np.ndarray:
    return np.array([p["intrinsic_u"] for p in TOUCHPOINTS])


def risk_vec(shift: bool = False) -> np.ndarray:
    r = np.array([p["risk"] for p in TOUCHPOINTS], dtype=float)
    if shift:
        r = r.copy()
        r[3] *= 1.25
        r[4] *= 1.02
    return r


def qcost_vec() -> np.ndarray:
    return np.array([p["qcost"] for p in TOUCHPOINTS], dtype=float)


def fail_prob_prior(cov: np.ndarray, shift: bool = False) -> np.ndarray:
    g = effective_cov(cov)
    u = u_intrinsic_vec()
    thr = np.array([p["fail_thr"] for p in TOUCHPOINTS], dtype=float)
    if shift:
        thr[3] = 0.068
    vuln = u * (0.09 / thr)
    return np.clip(0.05 + 0.48 * vuln * (1.0 - g) + 0.10 * (1.0 - g), 0.0, 0.95)


def weighted_risk(cov: np.ndarray, shift: bool = False) -> float:
    return float(np.sum(risk_vec(shift) * fail_prob_prior(cov, shift)))


def allocate_budget(method: str, budget: float, seed: int = SEED,
                    shift: bool = False) -> Tuple[np.ndarray, float, float]:
    cov = np.full(len(TOUCHPOINTS), 6.0)
    qcost = qcost_vec()
    u = u_intrinsic_vec()
    rng = np.random.default_rng(seed)
    spent = 0.0
    n_q = np.zeros(len(TOUCHPOINTS), dtype=int)

    if method == "bc":
        return n_q, 0.0, weighted_risk(cov, shift)
    if method == "random":
        while True:
            affordable = [i for i in range(len(TOUCHPOINTS)) if spent + qcost[i] <= budget + 1e-9]
            if not affordable:
                break
            i = int(rng.choice(affordable))
            n_q[i] += 1
            cov[i] += 1.0
            spent += qcost[i]
        return n_q, spent, weighted_risk(cov, shift)

    if method in ("dagger_uncertainty", "sb_active"):
        while True:
            best_i = None
            best_score = -1.0
            for i in range(len(TOUCHPOINTS)):
                if spent + qcost[i] > budget + 1e-9:
                    continue
                if method == "dagger_uncertainty":
                    cur = u[i] / math.sqrt(1.0 + cov[i])
                    nxt = u[i] / math.sqrt(1.0 + cov[i] + 1.0)
                    gain = cur - nxt
                else:
                    cur = risk_vec(shift)[i] * fail_prob_prior(cov, shift)[i]
                    cov2 = cov.copy()
                    cov2[i] += 1.0
                    gain = (cur - risk_vec(shift)[i] * fail_prob_prior(cov2, shift)[i]) / qcost[i]
                if gain > best_score:
                    best_score = gain
                    best_i = i
            if best_i is None or best_score <= 1e-12:
                break
            n_q[best_i] += 1
            cov[best_i] += 1.0
            spent += qcost[best_i]
        return n_q, spent, weighted_risk(cov, shift)
    raise ValueError(method)


def servqual(dims: Dict[str, float], expected: float = 0.82) -> Dict[str, float]:
    w = dict(reliability=0.38, responsiveness=0.18, assurance=0.24,
             empathy=0.12, tangibility=0.08)
    perceived = sum(w[k] * dims[k] for k in w)
    return dict(perceived=perceived, expected=expected, gap=perceived - expected)


def evaluate_policy(cov: np.ndarray, method: str, n_episodes: int = 5000,
                    seed: int = SEED + 99, recovery: bool = True,
                    query_cost: float = 0.0, n_queries: int = 0,
                    shifted: bool = False) -> Dict[str, float]:
    m = eval_policy(cov, n_episodes, seed, recovery_enabled=recovery,
                    shifted=shifted)
    g = effective_cov(cov)
    smoothness = float(np.clip(1.0 - 1.65 * m["peak_dev"], 0.0, 1.0))
    empathy = float(np.clip(0.60 + 0.25 * smoothness + 0.15 * g.mean(), 0.0, 1.0))
    dims = dict(
        reliability=m["service_success"],
        responsiveness=0.99,
        assurance=1.0 - m["hard_violation"],
        empathy=empathy,
        tangibility=0.93,
    )
    sq = servqual(dims)
    out = dict(m)
    out.update(dims)
    out.update(method=method, human_cost=query_cost, n_queries=n_queries,
               smoothness=smoothness, empathy=empathy, **sq)
    return out


def main() -> None:
    np.random.seed(SEED)
    print("=" * 100)
    print("DFV-SI: Service-Blueprint-guided Interactive Imitation Flow (Round 1)")
    print("=" * 100)
    print(f"seed={SEED} | horizon T={T} | touchpoints={len(TOUCHPOINTS)} | query_budget=18.0 cost units")
    print("\n[1] Service blueprint (frontstage / backstage / fail point / query cost / recovery)")
    print(f"{'Touchpoint':22s} {'Risk':>5s} {'QCost':>6s} {'U_int':>6s} {'Thr':>5s} {'Recovery':>10s} {'RecP':>5s}")
    print("-" * 72)
    for p in TOUCHPOINTS:
        print(f"{p['name']:22s} {p['risk']:5.2f} {p['qcost']:6.2f} {p['intrinsic_u']:6.2f} "
              f"{p['fail_thr']:5.2f} {p['recovery']:>10s} {p['rec_prob']:5.2f}")

    print("\n[2] Interactive imitation learning allocation @ human-cost budget 18.0")
    methods = [("bc", "B0 Behavior Cloning (no query)"),
               ("random", "B1 DAgger random query"),
               ("dagger_uncertainty", "B2 DAgger max-uncertainty"),
               ("sb_active", "B3 SB-DFV active DAgger (ours)")]
    rows = {}
    print(f"{'Method':34s} {'Alloc T0..T4':>22s} {'Q':>3s} {'Cost':>6s} {'Risk':>6s} "
          f"{'FirstP':>6s} {'Succ':>6s} {'Hard':>5s} {'RecR':>5s} {'Gap':>6s}")
    print("-" * 105)
    for m, label in methods:
        n_q, spent, risk = allocate_budget(m, 18.0)
        cov = 6.0 + n_q.astype(float)
        r = evaluate_policy(cov, m, query_cost=spent, n_queries=int(n_q.sum()))
        rows[m] = (n_q, spent, risk, cov, r)
        alloc = "/".join(str(int(x)) for x in n_q)
        print(f"{label:34s} {alloc:>22s} {int(n_q.sum()):3d} {spent:6.2f} {risk:6.3f} "
              f"{r['first_pass']:6.3f} {r['service_success']:6.3f} {r['hard_violation']:5.3f} "
              f"{r['recovery_rate']:5.3f} {r['gap']:6.3f}")

    print("\n[3] SERVQUAL service quality and service gap (expected=0.82)")
    print(f"{'Method':34s} {'Reliab':>7s} {'Respon':>7s} {'Assur':>7s} {'Empath':>7s} {'Tangib':>7s} {'Perc':>7s} {'Gap':>7s}")
    print("-" * 95)
    for m, label in methods:
        r = rows[m][4]
        print(f"{label:34s} {r['service_success']:7.3f} {r['responsiveness']:7.3f} "
              f"{1.0 - r['hard_violation']:7.3f} {r['empathy']:7.3f} {r['tangibility']:7.3f} "
              f"{r['perceived']:7.3f} {r['gap']:7.3f}")

    print("\n[4] Ablations of SB-DFV (budget 18.0)")
    ablations = [
        ("Full SB-DFV", "sb_active", True, 18.0, False),
        ("w/o service recovery", "sb_active", False, 18.0, False),
        ("w/o blueprint weights (uncertainty)", "dagger_uncertainty", True, 18.0, False),
        ("w/o cost-aware querying", "sb_active_nocost", True, 18.0, False),
        ("w/o interactive learning (BC)", "bc", True, 0.0, False),
        ("Blueprint shifted risk (nominal alloc)", "sb_active_nomalloc", True, 18.0, True),
        ("Blueprint shifted risk (re-allocated)", "sb_active_shift", True, 18.0, True),
    ]
    print(f"{'Variant':42s} {'Succ':>6s} {'FirstP':>6s} {'Hard':>5s} {'Risk':>6s} {'Gap':>6s} {'Cost':>6s}")
    print("-" * 82)
    for name, method, rec, budget, shift in ablations:
        base_method = method
        if method == "sb_active_shift":
            base_method = "sb_active"
            n_q, spent, risk = allocate_budget("sb_active", budget, shift=True)
            cov = 6.0 + n_q.astype(float)
        elif method == "sb_active_nomalloc":
            base_method = "sb_active"
            n_q, spent, risk = allocate_budget("sb_active", budget, shift=False)
            cov = 6.0 + n_q.astype(float)
        elif method == "sb_active_nocost":
            cov = np.full(len(TOUCHPOINTS), 6.0)
            u = u_intrinsic_vec()
            n_q = np.zeros(len(TOUCHPOINTS), dtype=int)
            spent = 0.0
            while True:
                best_i, best_gain = None, -1.0
                for i in range(len(TOUCHPOINTS)):
                    if spent + qcost_vec()[i] > budget + 1e-9:
                        continue
                    cur = risk_vec(shift)[i] * fail_prob_prior(cov, shift)[i]
                    cov2 = cov.copy()
                    cov2[i] += 1.0
                    gain = cur - risk_vec(shift)[i] * fail_prob_prior(cov2, shift)[i]
                    if gain > best_gain:
                        best_gain, best_i = gain, i
                if best_i is None or best_gain <= 1e-12:
                    break
                n_q[best_i] += 1
                cov[best_i] += 1.0
                spent += qcost_vec()[best_i]
            risk = weighted_risk(cov, shift)
        else:
            n_q, spent, risk = allocate_budget(base_method, budget, shift=shift)
            cov = 6.0 + n_q.astype(float)
        r = evaluate_policy(cov, name, recovery=rec, query_cost=spent,
                            n_queries=int(n_q.sum()), shifted=shift)
        print(f"{name:42s} {r['service_success']:6.3f} {r['first_pass']:6.3f} "
              f"{r['hard_violation']:5.3f} {risk:6.3f} {r['gap']:6.3f} {spent:6.2f}")

    print("\n[5] Query-budget sweep (human cost units): success and service gap")
    budgets = [0.0, 6.0, 12.0, 18.0, 24.0, 30.0]
    print(f"{'Budget':>7s} {'BC_Succ':>8s} {'Rand_Succ':>10s} {'Unc_Succ':>9s} {'SB_Succ':>8s} {'SB_Hard':>8s} {'SB_Gap':>7s}")
    print("-" * 70)
    for b in budgets:
        vals = {}
        for m in ("bc", "random", "dagger_uncertainty", "sb_active"):
            n_q, spent, _ = allocate_budget(m, b)
            cov = 6.0 + n_q.astype(float)
            r = evaluate_policy(cov, m, n_episodes=3000, seed=SEED + 99,
                                query_cost=spent, n_queries=int(n_q.sum()))
            vals[m] = r
        print(f"{b:7.1f} {vals['bc']['service_success']:8.3f} {vals['random']['service_success']:10.3f} "
              f"{vals['dagger_uncertainty']['service_success']:9.3f} {vals['sb_active']['service_success']:8.3f} "
              f"{vals['sb_active']['hard_violation']:8.3f} {vals['sb_active']['gap']:7.3f}")

    print("\n[6] Demonstration-count sweep: initial coverage per touchpoint (no extra query)")
    print(f"{'Demos':>6s} {'Succ':>7s} {'FirstP':>7s} {'Hard':>6s} {'FinalDev':>9s}")
    print("-" * 40)
    for d0 in (1, 2, 4, 8, 16, 32):
        cov = np.full(len(TOUCHPOINTS), float(d0))
        r = evaluate_policy(cov, f"demo{d0}", n_episodes=800, seed=SEED + 77)
        print(f"{d0:6d} {r['service_success']:7.3f} {r['first_pass']:7.3f} "
              f"{r['hard_violation']:6.3f} {r['final_dev']:9.4f}")

    print("\n[7] Scalability of service-blueprint querying under shifted fail points")
    print(f"{'Shift':>6s} {'Alloc':>18s} {'SB_Succ':>8s} {'Unc_Succ':>9s} {'Risk_SB':>8s} {'Risk_Unc':>9s}")
    print("-" * 68)
    for shift in (False, True):
        n_sb, spent_sb, risk_sb = allocate_budget("sb_active", 18.0, shift=shift)
        n_un, spent_un, risk_un = allocate_budget("dagger_uncertainty", 18.0, shift=shift)
        r_sb = evaluate_policy(6.0 + n_sb.astype(float), "sb", n_episodes=5000,
                               seed=SEED + 31, recovery=True,
                               query_cost=spent_sb, shifted=shift)
        r_un = evaluate_policy(6.0 + n_un.astype(float), "unc", n_episodes=5000,
                               seed=SEED + 31, recovery=True,
                               query_cost=spent_un, shifted=shift)
        alloc = "/".join(str(int(x)) for x in n_sb)
        print(f"{str(shift):>6s} {alloc:>18s} {r_sb['service_success']:8.3f} "
              f"{r_un['service_success']:9.3f} {risk_sb:8.3f} {risk_un:9.3f}")

    print("\n[Key takeaways]")
    sb = rows["sb_active"][4]
    bc = rows["bc"][4]
    unc = rows["dagger_uncertainty"][4]
    print(f"  - SB-DFV service success {sb['service_success']:.3f} vs BC {bc['service_success']:.3f} "
          f"(+{(sb['service_success']-bc['service_success'])*100:.1f} pts) and "
          f"max-uncertainty {unc['service_success']:.3f} (+{(sb['service_success']-unc['service_success'])*100:.1f} pts)")
    print(f"  - SB-DFV hard safety violations {sb['hard_violation']:.3f} vs BC {bc['hard_violation']:.3f}; "
          f"service gap {sb['gap']:.3f} vs BC {bc['gap']:.3f}")
    print(f"  - Human query cost capped at 18.0; SB allocation = "
          + "/".join(str(int(x)) for x in rows['sb_active'][0]))
    print(f"  - Recovery converts first-pass {sb['first_pass']:.3f} to service success "
          f"{sb['service_success']:.3f} (recovery rate {sb['recovery_rate']:.3f})")


if __name__ == "__main__":
    main()
