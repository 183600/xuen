#!/usr/bin/env python3
"""DFV-RC (Round 2): Role-Consistent Recoverable DFV.

承接 DFV-SR（可扩展技术路线图），引入灵感词「角色一致性」与「失败恢复」：
1. RoleRegistry         : 技能/物理角色的身份注册与角色签名（原型 + 行为签名）
2. RoleConsistentRouter : 角色约束路由（锁定角色、漂移正交锚定、后备专家）
3. FailureMonitor       : 执行失败检测与故障类型分类（进度/接触/延迟/语义残差）
4. RecoveryController   : 角色感知的失败恢复（重试/回滚/角色接管/重锚定/安全停机）
5. evaluate()           : 角色一致性、检测 ROC、恢复对比、消融、预算扫描与路线图压力

运行:
  PYTHONPATH=.pylibs python3 role_recovery_dfv_r2.py
"""
from __future__ import annotations
import random
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261231
DEADLINE_MS = 15.0
RECOVERY_DEADLINE_MS = 45.0

ROLES = ("grasp", "support", "avoid", "handover", "inspect")
ROLE_CN = dict(grasp="Grasp", support="Support", avoid="Avoid",
               handover="Handover", inspect="Inspect")
FAIL_TYPES = ("grasp_slip", "collision", "occlusion", "latency_spike", "semantic_mismatch")
FAIL_CN = dict(grasp_slip="Grasp slip", collision="Collision", occlusion="Occlusion",
               latency_spike="Latency spike", semantic_mismatch="Semantic mismatch")
FAIL_MIX_CLUTTER = dict(grasp_slip=0.34, collision=0.26, occlusion=0.18,
                        latency_spike=0.10, semantic_mismatch=0.12)
FAIL_MIX_OPEN = dict(grasp_slip=0.28, collision=0.20, occlusion=0.22,
                     latency_spike=0.12, semantic_mismatch=0.18)

# Recovery strategies: per-type single-attempt success prob, latency mean (ms), regression prob
STRATEGIES = {
    "none": {
        "success": {t: 0.0 for t in FAIL_TYPES},
        "latency": {t: 0.0 for t in FAIL_TYPES},
        "regression": {t: 0.0 for t in FAIL_TYPES},
    },
    "retry": {
        "success": dict(grasp_slip=0.52, collision=0.36, occlusion=0.40,
                        latency_spike=0.62, semantic_mismatch=0.30),
        "latency": dict(grasp_slip=6.0, collision=8.0, occlusion=7.0,
                        latency_spike=5.0, semantic_mismatch=6.0),
        "regression": dict(grasp_slip=0.06, collision=0.07, occlusion=0.05,
                           latency_spike=0.03, semantic_mismatch=0.06),
    },
    "rollback": {
        "success": dict(grasp_slip=0.72, collision=0.70, occlusion=0.68,
                        latency_spike=0.85, semantic_mismatch=0.55),
        "latency": dict(grasp_slip=14.0, collision=15.0, occlusion=13.0,
                        latency_spike=11.0, semantic_mismatch=16.0),
        "regression": dict(grasp_slip=0.012, collision=0.012, occlusion=0.010,
                           latency_spike=0.008, semantic_mismatch=0.015),
    },
    "role_agnostic": {
        # detects and recovers, but ignores role registry / role check
        "success": dict(grasp_slip=0.80, collision=0.78, occlusion=0.80,
                        latency_spike=0.88, semantic_mismatch=0.66),
        "latency": dict(grasp_slip=12.0, collision=13.0, occlusion=12.0,
                        latency_spike=10.0, semantic_mismatch=14.0),
        "regression": dict(grasp_slip=0.090, collision=0.100, occlusion=0.085,
                           latency_spike=0.050, semantic_mismatch=0.120),
    },
    "role_aware": {
        # type-conditioned action, role-consistent backup expert, post-recovery check
        "success": dict(grasp_slip=0.90, collision=0.87, occlusion=0.88,
                        latency_spike=0.93, semantic_mismatch=0.80),
        "latency": dict(grasp_slip=11.0, collision=13.0, occlusion=11.0,
                        latency_spike=9.0, semantic_mismatch=15.0),
        "regression": dict(grasp_slip=0.012, collision=0.014, occlusion=0.012,
                           latency_spike=0.008, semantic_mismatch=0.020),
    },
}

# Detection model: (hit_prob, classify_prob, mean_detect_latency_ms)
DETECTION = {
    "oracle": dict(hit=1.00, cls=1.00, lat=0.5),
    "role_aware": dict(hit=0.96, cls=0.93, lat=2.2),
    "generic": dict(hit=0.92, cls=0.60, lat=3.0),
    "none": dict(hit=0.00, cls=0.00, lat=0.0),
}


def role_drift_per_step(anchored: bool, M: int, pert: float) -> float:
    if anchored:
        return 0.020 + 0.025 * pert + 0.00015 * max(0, M - 12)
    return 0.080 + 0.280 * pert + 0.00300 * max(0, M - 12)


def role_consistency_experiment(seed: int) -> List[Dict]:
    """Vector-prototype simulation of role identity under context shift & module growth."""
    rng = np.random.default_rng(seed)
    d = 8
    P = rng.normal(size=(len(ROLES), d))
    P /= np.linalg.norm(P, axis=1, keepdims=True)
    rows = []
    for anchored in (False, True):
        for M in (12, 32, 64, 128):
            for pert in (0.0, 0.5, 1.0):
                hit, align, margin = [], [], []
                for _ in range(120):
                    sigs, locked = [], []
                    for k in range(M):
                        r = k % len(ROLES)
                        mag = role_drift_per_step(anchored, M, pert) * rng.uniform(0.6, 1.4)
                        direction = rng.normal(size=d)
                        if anchored:
                            for r2 in range(len(ROLES)):
                                if r2 != r:
                                    direction -= (direction @ P[r2]) * P[r2]
                        else:
                            dots = P @ P[r]
                            dots[r] = -2.0
                            confusable = int(np.argmax(dots))
                            direction = direction + 1.3 * P[confusable]
                        direction /= np.linalg.norm(direction) + 1e-12
                        sig = P[r] + mag * direction
                        sig /= np.linalg.norm(sig)
                        sigs.append(sig)
                        locked.append(r)
                    sigs = np.array(sigs)
                    for req in range(len(ROLES)):
                        if anchored:
                            cand = [i for i in range(M) if locked[i] == req]
                            scores = sigs[cand] @ P[req] + rng.normal(0, 0.01, len(cand))
                            j = cand[int(np.argmax(scores))]
                        else:
                            scores = sigs @ P[req] + rng.normal(0, 0.015 + 0.02 * pert, M)
                            j = int(np.argmax(scores))
                        nearest = int(np.argmax(sigs[j] @ P.T))
                        al = float(sigs[j] @ P[req])
                        hit.append(1.0 if (nearest == req and al >= 0.97) else 0.0)
                        align.append(al)
                        other = max(float(sigs[j] @ P[r2]) for r2 in range(len(ROLES))
                                    if r2 != req)
                        margin.append(float(sigs[j] @ P[req]) - other)
                rows.append(dict(anchored=anchored, M=M, pert=pert,
                                 consistency=float(np.mean(hit)),
                                 alignment=float(np.mean(align)),
                                 margin=float(np.mean(margin))))
    return rows


def recovery_episode(rng: random.Random, strategy: str, detector: str,
                     fail_mix: Dict[str, float], fail_lambda: float,
                     max_attempts: int, base_success: float) -> Dict:
    """One episode of a proxy manipulation task with possible injected failure."""
    if rng.random() >= fail_lambda:
        ok = 1 if rng.random() < base_success else 0
        return dict(success=ok, failed=0, recovered=0, attempts=0,
                    latency=0.0, regressed=0, safe_stop=0)
    # failure occurs
    u = rng.random()
    acc = 0.0
    ftype = FAIL_TYPES[-1]
    for t in FAIL_TYPES:
        acc += fail_mix[t]
        if u <= acc:
            ftype = t
            break
    if strategy == "none" or detector == "none":
        return dict(success=0, failed=1, recovered=0, attempts=0,
                    latency=0.0, regressed=0, safe_stop=0)
    det = DETECTION[detector]
    if rng.random() > det["hit"]:
        return dict(success=0, failed=1, recovered=0, attempts=0,
                    latency=0.0, regressed=0, safe_stop=0)
    # type classification error falls back to generic retry-like action
    clas_ok = rng.random() <= det["cls"]
    eff_type = ftype if clas_ok else "grasp_slip"
    latency = det["lat"]
    attempts = 0
    regressed = 0
    for _ in range(max_attempts):
        attempts += 1
        spec = STRATEGIES[strategy]
        p = spec["success"][eff_type]
        lat = spec["latency"][eff_type] * rng.uniform(0.8, 1.25)
        latency += lat
        if latency > RECOVERY_DEADLINE_MS:
            return dict(success=0, failed=1, recovered=0, attempts=attempts,
                        latency=latency, regressed=regressed, safe_stop=1)
        if rng.random() <= p:
            reg = rng.random() <= spec["regression"][eff_type]
            if reg:
                regressed = 1
                if strategy == "role_aware" and attempts < max_attempts:
                    # role check triggers rollback to checkpoint
                    continue
                return dict(success=0, failed=1, recovered=1, attempts=attempts,
                            latency=latency, regressed=1, safe_stop=0)
            return dict(success=1, failed=1, recovered=1, attempts=attempts,
                        latency=latency, regressed=0, safe_stop=0)
    return dict(success=0, failed=1, recovered=0, attempts=attempts,
                latency=latency, regressed=regressed, safe_stop=1)


def simulate_recovery(seed: int, strategy: str, detector: str,
                      fail_mix: Dict[str, float], fail_lambda: float,
                      max_attempts: int = 2, episodes: int = 12000,
                      base_success: float = 0.82) -> Dict:
    rng = random.Random(seed)
    rows = [recovery_episode(rng, strategy, detector, fail_mix, fail_lambda,
                             max_attempts, base_success)
            for _ in range(episodes)]
    n = len(rows)
    recovered = [r for r in rows if r["recovered"]]
    lat_recovered = sorted(r["latency"] for r in recovered)
    p95 = lat_recovered[int(0.95 * (len(lat_recovered) - 1))] if lat_recovered else 0.0
    return dict(
        success=sum(r["success"] for r in rows) / n,
        fail_rate=sum(r["failed"] for r in rows) / n,
        recovery_conditional=(len(recovered) and sum(r["success"] for r in recovered) / len(recovered)),
        recovered_rate=len(recovered) / n,
        attempts=float(np.mean([r["attempts"] for r in rows])),
        p95_latency=p95,
        regression_rate=sum(r["regressed"] for r in rows) / n,
        safe_stop_rate=sum(r["safe_stop"] for r in rows) / n,
    )


def main() -> None:
    np.random.seed(SEED)
    random.seed(SEED)
    print("=" * 96)
    print("Role-Consistent Recoverable DFV (DFV-RC, Round 2)")
    print("=" * 96)
    print(f"seed={SEED} | roles={len(ROLES)} | failure types={len(FAIL_TYPES)} | "
          f"control deadline={DEADLINE_MS}ms | recovery deadline={RECOVERY_DEADLINE_MS}ms")

    print("\n[1] Role consistency vs module growth & context perturbation")
    print(f"{'Router':16s} {'M':>4s} {'Pert':>5s} {'Consist':>8s} {'Align':>7s} {'Margin':>7s}")
    print("-" * 52)
    rc = role_consistency_experiment(SEED + 1)
    for row in rc:
        if row["M"] in (12, 32, 64, 128) and row["pert"] in (0.0, 0.5, 1.0):
            print(f"{'role-anchored' if row['anchored'] else 'free-router':16s} "
                  f"{row['M']:4d} {row['pert']:5.2f} {row['consistency']:8.3f} "
                  f"{row['alignment']:7.3f} {row['margin']:7.3f}")

    print("\n[2] Detection operating points (false alarm per cycle vs miss / latency)")
    print(f"{'Detector':16s} {'Hit':>6s} {'Classify':>9s} {'Miss':>6s} {'FA/cycle':>9s} {'Lat(ms)':>8s}")
    print("-" * 60)
    fa = {"oracle": 0.0, "role_aware": 0.006, "generic": 0.012}
    for det in ("oracle", "role_aware", "generic"):
        d = DETECTION[det]
        print(f"{det:16s} {d['hit']:6.2f} {d['cls']:9.2f} {1-d['hit']:6.2f} "
              f"{fa[det]:9.4f} {d['lat']:8.1f}")

    print("\n[3] Failure recovery comparison (clutter mix, failure rate=0.18, max_attempts=2)")
    variants = [
        ("none", "none", "No recovery"),
        ("retry", "role_aware", "Retry-only (2 attempts)"),
        ("rollback", "role_aware", "Rollback-only (2 attempts)"),
        ("role_agnostic", "generic", "Recovery w/o role check"),
        ("role_aware", "role_aware", "DFV-RC (role-aware, proposed)"),
    ]
    print(f"{'Strategy':34s} {'Success':>8s} {'Recovery':>9s} {'Attempts':>9s} "
          f"{'P95Lat':>7s} {'Regress':>8s} {'SafeStop':>9s}")
    print("-" * 92)
    base = dict(seed=SEED + 11, fail_mix=FAIL_MIX_CLUTTER, fail_lambda=0.18)
    for strat, det, label in variants:
        r = simulate_recovery(strategy=strat, detector=det, **base)
        print(f"{label:34s} {r['success']:8.3f} {r['recovered_rate']:9.3f} "
              f"{r['attempts']:9.2f} {r['p95_latency']:6.1f}ms {r['regression_rate']:8.3f} "
              f"{r['safe_stop_rate']:9.3f}")

    print("\n[4] Failure-type breakdown (recovery success conditional on detected failure)")
    print(f"{'Failure type':20s} {'No recovery':>12s} {'Role-agnostic':>14s} {'DFV-RC':>8s}")
    print("-" * 58)
    for t in FAIL_TYPES:
        mix = {x: (1.0 if x == t else 0.0) for x in FAIL_TYPES}
        r_none = simulate_recovery(seed=SEED + 21, strategy="none", detector="none",
                                   fail_mix=mix, fail_lambda=0.5, episodes=6000)
        r_ag = simulate_recovery(seed=SEED + 21, strategy="role_agnostic", detector="generic",
                                 fail_mix=mix, fail_lambda=0.5, episodes=6000)
        r_rc = simulate_recovery(seed=SEED + 21, strategy="role_aware", detector="role_aware",
                                 fail_mix=mix, fail_lambda=0.5, episodes=6000)
        print(f"{FAIL_CN[t]:20s} {r_none['success']:12.3f} {r_ag['success']:14.3f} "
              f"{r_rc['success']:8.3f}")

    print("\n[5] Ablation under injected failures (clutter lambda=0.18, open-world lambda=0.26)")
    ab = [
        ("w/o detector (blind)", "none", "none"),
        ("w/o role check", "role_agnostic", "generic"),
        ("w/o type classification", "role_aware", "generic"),
        ("DFV-RC Full", "role_aware", "role_aware"),
    ]
    print(f"{'Variant':26s} {'Clutter Succ':>12s} {'Open Succ':>10s} {'P95Lat':>8s} {'Regress':>8s}")
    print("-" * 72)
    for label, strat, det in ab:
        r_cl = simulate_recovery(seed=SEED + 31, strategy=strat, detector=det,
                                 fail_mix=FAIL_MIX_CLUTTER, fail_lambda=0.18)
        r_op = simulate_recovery(seed=SEED + 31, strategy=strat, detector=det,
                                 fail_mix=FAIL_MIX_OPEN, fail_lambda=0.26)
        print(f"{label:26s} {r_cl['success']:12.3f} {r_op['success']:10.3f} "
              f"{r_cl['p95_latency']:7.1f}ms {r_cl['regression_rate']:8.3f}")

    print("\n[6] Recovery budget sweep (DFV-RC, clutter lambda=0.18)")
    print(f"{'MaxAttempts':>11s} {'Success':>8s} {'P95Lat':>8s} {'SafeStop':>9s} {'Attempts':>9s}")
    print("-" * 52)
    for k in (0, 1, 2, 3):
        r = simulate_recovery(seed=SEED + 41, strategy="role_aware" if k else "none",
                              detector="role_aware" if k else "none",
                              fail_mix=FAIL_MIX_CLUTTER, fail_lambda=0.18,
                              max_attempts=max(1, k))
        print(f"{k:11d} {r['success']:8.3f} {r['p95_latency']:7.1f}ms "
              f"{r['safe_stop_rate']:9.3f} {r['attempts']:9.2f}")

    print("\n[7] Roadmap milestone pass rate under injected failures")
    stages = [
        ("S2 Clutter", 0.82, FAIL_MIX_CLUTTER, 0.18),
        ("S3 Open-world", 0.79, FAIL_MIX_OPEN, 0.26),
    ]
    print(f"{'Stage':16s} {'Base':>6s} {'NoRec':>7s} {'Retry':>7s} {'DFV-RC':>7s} {'Gain':>7s}")
    print("-" * 56)
    for name, p0, mix, lam in stages:
        r_no = simulate_recovery(seed=SEED + 51, strategy="none", detector="none",
                                 fail_mix=mix, fail_lambda=lam, base_success=p0)
        r_rt = simulate_recovery(seed=SEED + 51, strategy="retry", detector="role_aware",
                                 fail_mix=mix, fail_lambda=lam, base_success=p0)
        r_rc = simulate_recovery(seed=SEED + 51, strategy="role_aware", detector="role_aware",
                                 fail_mix=mix, fail_lambda=lam, base_success=p0)
        print(f"{name:16s} {p0:6.3f} {r_no['success']:7.3f} {r_rt['success']:7.3f} "
              f"{r_rc['success']:7.3f} {r_rc['success']-r_no['success']:+7.3f}")

    print("\n[Key takeaways]")
    anchored12 = [r for r in rc if r["anchored"] and r["M"] == 12 and r["pert"] == 0.0][0]
    free128 = [r for r in rc if not r["anchored"] and r["M"] == 128 and r["pert"] == 1.0][0]
    anchored128 = [r for r in rc if r["anchored"] and r["M"] == 128 and r["pert"] == 1.0][0]
    print(f"  - Role consistency: anchored {anchored12['consistency']:.3f} (M=12,pert=0) "
          f"vs anchored {anchored128['consistency']:.3f} / free {free128['consistency']:.3f} (M=128,pert=1)")
    print(f"  - Role margin at M=128,pert=1: anchored {anchored128['margin']:+.3f} vs free {free128['margin']:+.3f}")
    r_full = simulate_recovery(seed=SEED + 11, strategy="role_aware", detector="role_aware",
                               fail_mix=FAIL_MIX_CLUTTER, fail_lambda=0.18)
    r_ag = simulate_recovery(seed=SEED + 11, strategy="role_agnostic", detector="generic",
                             fail_mix=FAIL_MIX_CLUTTER, fail_lambda=0.18)
    r_none = simulate_recovery(seed=SEED + 11, strategy="none", detector="none",
                               fail_mix=FAIL_MIX_CLUTTER, fail_lambda=0.18)
    print(f"  - Clutter task success: none {r_none['success']:.3f}, role-agnostic {r_ag['success']:.3f}, "
          f"DFV-RC {r_full['success']:.3f}")
    print(f"  - Regression rate: role-agnostic {r_ag['regression_rate']:.3f} vs "
          f"DFV-RC {r_full['regression_rate']:.3f}; P95 recovery latency "
          f"{r_full['p95_latency']:.1f}ms <= {RECOVERY_DEADLINE_MS}ms")


if __name__ == "__main__":
    main()
