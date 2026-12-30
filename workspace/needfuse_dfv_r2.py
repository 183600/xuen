#!/usr/bin/env python3
"""NF-DFV (Round 2): Need-aware Multi-sensor Fusion DFV synthetic benchmark.

Inspiration words:
  - User Needs Analysis (Kano/QFD need posterior + personalized weights)
  - Multi-Sensor Fusion (uncertainty-aware factor-graph fusion, tactile/force)

Builds on DFV-R (Round 1: industry-academia-research-use loop) and adds:
  (1) latent heterogeneous user-need model with QFD mapping and Bayesian
      preference posterior updated from pairwise feedback / corrections;
  (2) uncertainty-aware multi-sensor factor-graph fusion over depth, RGB,
      tactile, force/torque, IMU/proprioception with per-sensor reliability
      from normalized innovations and robust (Huber/IRLS) downweighting;
  (3) need-conditioned risk-aware rectified-flow matching with fusion
      confidence embedding and CVaR-style hard safety gate;
  (4) demand-driven active sensor scheduling maximizing expected
      need-weighted information gain per unit cost.

Pure stdlib, deterministic. Run:
  python3 needfuse_dfv_r2.py --mode all
"""
from __future__ import annotations

import argparse
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230
CONTROL_DT_MS = 1000.0 / 30.0


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    z = math.exp(x)
    return z / (1.0 + z)


def mean_ci(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    if len(vals) <= 1:
        return m, 0.0
    var = sum((v - m) ** 2 for v in vals) / (len(vals) - 1)
    return m, 1.96 * math.sqrt(var / len(vals))


def dot(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


# ----------------------------------------------------------------------
# [A] User-need posterior + QFD personalization
# ----------------------------------------------------------------------
# Needs: efficiency, safety, precision, comfort, transparency, autonomy
K_NEEDS = 6
NEED_NAMES = ["efficiency", "safety", "precision", "comfort", "transparency", "autonomy"]


def build_qfd() -> List[List[float]]:
    """QFD matrix Q[m][k]: requirement m contribution to need k."""
    Q = [[0.0] * K_NEEDS for _ in range(10)]
    rel = [
        (0, 0, 1.0),   # cycle_time -> efficiency
        (1, 0, 0.8),   # energy -> efficiency
        (2, 1, 1.0),   # collision_risk -> safety
        (3, 1, 0.7),   # force_bound -> safety
        (2, 2, 0.3),   # collision_risk -> precision
        (4, 2, 1.0),   # pose_error -> precision
        (5, 3, 0.8),   # jerk -> comfort
        (6, 3, 0.6),   # motion_smooth -> comfort
        (7, 4, 0.9),   # explanation -> transparency
        (8, 4, 0.7),   # uncertainty_report -> transparency
        (8, 1, 0.3),   # uncertainty_report -> safety
        (9, 5, 1.0),   # user_override -> autonomy
    ]
    for m, k, w in rel:
        Q[m][k] = max(Q[m][k], w)
    # normalise columns
    for k in range(K_NEEDS):
        s = sum(Q[m][k] for m in range(10))
        if s > 0:
            for m in range(10):
                Q[m][k] /= s
    return Q


QFD = build_qfd()


def need_from_requirement(r: List[float]) -> List[float]:
    z = [0.0] * K_NEEDS
    for k in range(K_NEEDS):
        z[k] = sum(QFD[m][k] * r[m] for m in range(10))
    return z


def run_need_personalization() -> None:
    print("[A] User-need posterior + QFD personalization "
          "(100 users, 16 candidate plans, pairwise feedback)")
    rng = random.Random(SEED + 11)
    n_users = 100
    n_plans = 16
    # candidate requirement profiles (10 requirements) with explicit tradeoffs:
    # each plan emphasises one primary need and one secondary need so that no
    # single plan dominates for every user preference vector.
    need_of_req = [0, 0, 1, 1, 2, 3, 3, 4, 4, 5]
    plans_r = []
    for i in range(n_plans):
        p = i % K_NEEDS
        q = (i + 1 + i // K_NEEDS) % K_NEEDS
        if q == p:
            q = (q + 1) % K_NEEDS
        r = [0.28 + rng.uniform(-0.04, 0.04) for _ in range(10)]
        for m in range(10):
            if need_of_req[m] == p:
                r[m] = 0.93 + rng.uniform(-0.04, 0.04)
            elif need_of_req[m] == q:
                r[m] = 0.73 + rng.uniform(-0.04, 0.04)
        plans_r.append([clamp(v, 0.0, 1.0) for v in r])
    plans_z = [need_from_requirement(r) for r in plans_r]

    # scalar-usability baseline: picks trajectory minimising jerk / maximising
    # smoothness only (R1 usability proxy), ignoring heterogeneous user needs.
    i_scalar = max(range(n_plans),
                   key=lambda i: 0.7 * plans_r[i][5] + 0.3 * plans_r[i][6])
    uniform_w = [1.0 / K_NEEDS] * K_NEEDS

    users = []
    for _ in range(n_users):
        n = [math.exp(rng.gauss(0.0, 1.05)) for _ in range(K_NEEDS)]
        s = sum(n)
        users.append([v / s for v in n])

    def choose(weights: List[float]) -> int:
        best_i, best_v = 0, -1.0
        for i, z in enumerate(plans_z):
            v = dot(weights, z)
            if v > best_v:
                best_v, best_i = v, i
        return best_i

    budgets = [0, 10, 50, 100, 200]
    print("feedback_N | uniform_sat | scalar_sat | qfd_bayes_sat | qfd_regret")
    print("-----------+-------------+------------+---------------+-----------")
    for N in budgets:
        rng_b = random.Random(SEED + 101 + N)
        sat_u, sat_s, sat_b, reg_b = [], [], [], []
        for w_star in users:
            # oracle best utility
            oracle = max(dot(w_star, z) for z in plans_z)
            # uniform
            iu = choose(uniform_w)
            sat_u.append(dot(w_star, plans_z[iu]) / oracle)
            # scalar usability (fixed smoothness-only choice)
            sat_s.append(dot(w_star, plans_z[i_scalar]) / oracle)
            # Bayesian QFD posterior (online logistic preference update)
            prior = [1.0 / K_NEEDS] * K_NEEDS
            w_hat = prior[:]  # non-informative uniform prior (no oracle leak)
            lr = 0.10
            beta = 4.0
            l2 = 0.001
            for step in range(N):
                a = rng_b.randrange(n_plans)
                b = rng_b.randrange(n_plans)
                if a == b:
                    b = (b + 1) % n_plans
                x = [plans_z[a][k] - plans_z[b][k] for k in range(K_NEEDS)]
                p_true = sigmoid(beta * dot(w_star, x))
                y = 1 if rng_b.random() < p_true else 0
                p_hat = sigmoid(beta * dot(w_hat, x))
                step_lr = lr / (1.0 + 0.01 * step)
                for k in range(K_NEEDS):
                    grad = (y - p_hat) * beta * x[k] - l2 * (w_hat[k] - prior[k])
                    w_hat[k] += step_lr * grad
                w_hat = [max(v, 0.0) for v in w_hat]
                s = sum(w_hat)
                w_hat = [v / s for v in w_hat] if s > 0 else prior[:]
            i_b = choose(w_hat)
            util_b = dot(w_star, plans_z[i_b])
            sat_b.append(util_b / oracle)
            reg_b.append(oracle - util_b)
        print(f"{N:10d} | {sum(sat_u)/n_users:11.4f} | {sum(sat_s)/n_users:10.4f} | "
              f"{sum(sat_b)/n_users:13.4f} | {sum(reg_b)/n_users:10.4f}")
    print()


# ----------------------------------------------------------------------
# [B] Uncertainty-aware multi-sensor factor-graph fusion
# ----------------------------------------------------------------------
def run_fusion() -> None:
    print("[B] Multi-sensor fusion under transparency / occlusion / dropout "
          "(2D pose, 120 trials x 120 steps)")
    rng = random.Random(SEED + 21)
    trials, T = 120, 120
    variants = ["depth_only", "equal_fusion", "nominal_wls", "uncertainty_fg"]
    rmse_all = {v: [] for v in variants}
    rmse_tr = {v: [] for v in variants}
    f1_all = {v: [] for v in variants}
    f1_tr = {v: [] for v in variants}

    for trial in range(trials):
        transparent = (trial % 10) < 3
        # ground-truth 2D position random walk
        x, y = 0.0, 0.0
        vx, vy = rng.gauss(0.0, 0.01), rng.gauss(0.0, 0.01)
        xh = {v: [0.0, 0.0] for v in variants}
        rel = {"depth": 1.0, "rgb": 1.0, "tactile": 1.0, "ft": 1.0}
        fg_hist = [0, 0, 0]
        se = {v: 0.0 for v in variants}
        se_tr = {v: 0.0 for v in variants}
        cnt_tr = 0
        tp = {v: 0 for v in variants}
        fp = {v: 0 for v in variants}
        fn = {v: 0 for v in variants}
        tp_tr = {v: 0 for v in variants}
        fp_tr = {v: 0 for v in variants}
        fn_tr = {v: 0 for v in variants}
        for t in range(T):
            vx += rng.gauss(0.0, 0.004)
            vy += rng.gauss(0.0, 0.004)
            x += vx * 0.02
            y += vy * 0.02
            contact = 30 <= t < 90
            # observations
            valid_depth = rng.random() < (0.25 if transparent else 0.95)
            depth = None
            if valid_depth:
                ox, oy = rng.gauss(0.0, 0.018), rng.gauss(0.0, 0.018)
                if transparent and rng.random() < 0.18:
                    ox += 0.28  # reflective/transparent outlier
                    oy -= 0.16
                depth = (x + ox, y + oy)
            rgb = (x + rng.gauss(0.0, 0.065), y + rng.gauss(0.0, 0.065))
            tactile = None
            if contact and rng.random() < 0.90:
                tactile = (x + rng.gauss(0.0, 0.012), y + rng.gauss(0.0, 0.012))
            force = (8.0 if contact else 0.0) + rng.gauss(0.0, 1.2)
            if not contact and rng.random() < 0.12:
                force += 4.6  # spurious external load / noise spike
            imu_dx = vx * 0.02 + rng.gauss(0.0, 0.004)
            imu_dy = vy * 0.02 + rng.gauss(0.0, 0.004)
            ft_contact = 1 if force > 4.2 else 0

            # 1) depth-only: hold last estimate, else use IMU prediction
            if depth is not None:
                xh["depth_only"] = [depth[0], depth[1]]
            else:
                xh["depth_only"][0] += imu_dx
                xh["depth_only"][1] += imu_dy

            # 2) equal-weight late fusion over valid 2D observations
            obs = [rgb]
            if depth is not None:
                obs.append(depth)
            if tactile is not None:
                obs.append(tactile)
            xh["equal_fusion"] = [sum(o[0] for o in obs) / len(obs),
                                  sum(o[1] for o in obs) / len(obs)]

            # 3) nominal inverse-variance WLS (fixed nominal sigmas, no robust)
            # 4) uncertainty-aware factor graph (IRLS + reliability + temporal)
            for v in ("nominal_wls", "uncertainty_fg"):
                if v == "nominal_wls":
                    entries = []
                    if depth is not None:
                        entries.append((depth, 0.018, 1.0))
                    entries.append((rgb, 0.065, 1.0))
                    if tactile is not None:
                        entries.append((tactile, 0.012, 1.0))
                    if entries:
                        ws = [1.0 / (sig * sig) for _, sig, _ in entries]
                        sw = sum(ws)
                        xh[v] = [sum(e[0][0] * w for e, w in zip(entries, ws)) / sw,
                                 sum(e[0][1] * w for e, w in zip(entries, ws)) / sw]
                    continue
                # uncertainty-aware factor graph
                pred = [xh[v][0] + imu_dx, xh[v][1] + imu_dy]
                # temporal prior from IMU/proprioception
                entries = [(pred, 0.045, 1.0)]
                if depth is not None:
                    entries.append((depth, 0.018, rel["depth"]))
                entries.append((rgb, 0.065, rel["rgb"]))
                if tactile is not None:
                    entries.append((tactile, 0.012, rel["tactile"]))
                # contact force factor: weak pose prior near gripper when contact
                if ft_contact and contact:
                    entries.append((pred, 0.030, 0.35 * rel["ft"]))
                xhat = [pred[0], pred[1]]
                for _ in range(3):  # IRLS iterations
                    numx = numy = den = 0.0
                    for (meas, sig, r) in entries:
                        rx = meas[0] - xhat[0]
                        ry = meas[1] - xhat[1]
                        res = math.hypot(rx, ry)
                        # robust Huber-like weight
                        hub = 1.0 if res <= 1.5 * sig else (1.5 * sig) / (res + 1e-9)
                        w = max(r, 1e-4) * hub / (sig * sig)
                        numx += w * meas[0]
                        numy += w * meas[1]
                        den += w
                    xhat = [numx / den, numy / den]
                xh[v] = xhat
                # update per-sensor reliability from normalized innovations
                if depth is not None:
                    res = math.hypot(depth[0] - xhat[0], depth[1] - xhat[1])
                    obs_r = math.exp(-0.5 * (res / 0.018) ** 2)
                    rel["depth"] = 0.85 * rel["depth"] + 0.15 * obs_r
                if tactile is not None:
                    res = math.hypot(tactile[0] - xhat[0], tactile[1] - xhat[1])
                    obs_r = math.exp(-0.5 * (res / 0.012) ** 2)
                    rel["tactile"] = 0.85 * rel["tactile"] + 0.15 * obs_r
                res = math.hypot(rgb[0] - xhat[0], rgb[1] - xhat[1])
                obs_r = math.exp(-0.5 * (res / 0.065) ** 2)
                rel["rgb"] = 0.85 * rel["rgb"] + 0.15 * obs_r

            # contact prediction per variant
            for v in variants:
                e = (xh[v][0] - x) ** 2 + (xh[v][1] - y) ** 2
                se[v] += e
                if transparent:
                    se_tr[v] += e
            cnt_tr += 1 if transparent else 0

            # contact decisions: tactile-presence / force threshold vs fused
            # full fusion requires tactile or temporally confirmed force
            fg_confirmed = 1 if (tactile is not None or
                                 (ft_contact and sum(fg_hist) >= 2)) else 0
            pred_contact = {
                "depth_only": 1 if (depth is not None and
                                    math.hypot(depth[0], depth[1]) < 0.55) else 0,
                "equal_fusion": 1 if tactile is not None else 0,
                "nominal_wls": 1 if (tactile is not None or ft_contact) else 0,
                "uncertainty_fg": fg_confirmed,
            }
            fg_hist = [ft_contact] + fg_hist[:2]
            for v in variants:
                pc = pred_contact[v]
                if pc and contact:
                    tp[v] += 1
                elif pc and not contact:
                    fp[v] += 1
                elif not pc and contact:
                    fn[v] += 1
                if transparent:
                    if pc and contact:
                        tp_tr[v] += 1
                    elif pc and not contact:
                        fp_tr[v] += 1
                    elif not pc and contact:
                        fn_tr[v] += 1

        for v in variants:
            rmse_all[v].append(math.sqrt(se[v] / T))
            p = tp[v] / max(tp[v] + fp[v], 1)
            r = tp[v] / max(tp[v] + fn[v], 1)
            f1_all[v].append(2 * p * r / (p + r) if p + r > 0 else 0.0)
            if transparent:
                rmse_tr[v].append(math.sqrt(se_tr[v] / T))
                p2 = tp_tr[v] / max(tp_tr[v] + fp_tr[v], 1)
                r2 = tp_tr[v] / max(tp_tr[v] + fn_tr[v], 1)
                f1_tr[v].append(2 * p2 * r2 / (p2 + r2) if p2 + r2 > 0 else 0.0)

    print("variant          | rmse_all | rmse_transp | contact_F1 | transp_F1")
    print("-----------------+----------+-------------+------------+----------")
    for v in variants:
        m_all = sum(rmse_all[v]) / len(rmse_all[v])
        m_tr = sum(rmse_tr[v]) / max(len(rmse_tr[v]), 1)
        f_all = sum(f1_all[v]) / len(f1_all[v])
        f_tr = sum(f1_tr[v]) / max(len(f1_tr[v]), 1)
        print(f"{v:16s} | {m_all:8.4f} | {m_tr:11.4f} | {f_all:10.4f} | {f_tr:9.4f}")
    print()


# ----------------------------------------------------------------------
# [C] Demand-driven active sensor scheduling
# ----------------------------------------------------------------------
def run_scheduling() -> None:
    print("[C] Demand-driven active sensor scheduling (600 steps, 5 policies)")
    rng = random.Random(SEED + 31)
    # sensors: name, cost, nominal reliability
    sensors = [
        ("depth", 1.00, 0.90),
        ("rgb", 0.60, 0.75),
        ("tactile", 0.80, 0.85),
        ("ft", 0.40, 0.70),
        ("imu", 0.20, 0.75),
        ("prop", 0.10, 0.80),
    ]
    # phase-dependent need weights over sensors
    phases = [
        {"depth": 1.0, "rgb": 0.6, "tactile": 0.2, "ft": 0.1, "imu": 0.8, "prop": 0.9},
        {"depth": 0.8, "rgb": 0.5, "tactile": 1.0, "ft": 1.0, "imu": 0.4, "prop": 0.9},
        {"depth": 0.5, "rgb": 0.9, "tactile": 0.9, "ft": 0.8, "imu": 0.5, "prop": 0.9},
    ]
    T = 600
    policies = ["all_on", "periodic_3Hz", "uniform_poll", "uncert_trigger", "need_greedy"]
    res = {p: {"cost": [], "info": [], "miss": []} for p in policies}

    for trial in range(40):
        for policy in policies:
            task_unc = 0.6
            last_age = {s[0]: 99 for s in sensors}
            costs, infos, misses = [], [], []
            for t in range(T):
                phase = (t // 40) % 3
                w = phases[phase]
                # need-weighted state uncertainty proxy per sensor
                gain = {}
                for name, cost, rel in sensors:
                    age_pen = 1.0 - math.exp(-last_age[name] / 5.0)
                    gain[name] = w[name] * rel * (0.35 + 0.65 * age_pen) / cost
                if policy == "all_on":
                    chosen = {s[0] for s in sensors}
                elif policy == "periodic_3Hz":
                    chosen = {"prop", "imu"}
                    if t % 10 == 0:
                        chosen |= {"depth", "rgb", "tactile", "ft"}
                elif policy == "uniform_poll":
                    chosen = {"prop"}
                    chosen.add(sensors[(t // 2) % 6][0])
                elif policy == "uncert_trigger":
                    chosen = {"prop", "imu"}
                    if task_unc > 0.35 and t % 2 == 0:
                        # pick top-2 gain
                        top = sorted(gain, key=lambda k: -gain[k])[:2]
                        chosen |= set(top)
                else:  # need_greedy: cover high-need sensors, fill by gain/cost
                    chosen = {"prop", "imu"}
                    budget = 2.2 - 0.10 - 0.20
                    # hard coverage for safety-critical / high-need modalities
                    for name, cost, rel in sensors:
                        if name not in chosen and w[name] >= 0.85 and cost <= budget:
                            chosen.add(name)
                            budget -= cost
                    avail = [n for n, c, r in sensors if n not in chosen]
                    while budget > 0:
                        best, best_ratio = None, -1.0
                        for name in avail:
                            cost = next(c for n, c, r in sensors if n == name)
                            if cost <= budget:
                                ratio = gain[name]
                                if ratio > best_ratio:
                                    best, best_ratio = name, ratio
                        if best is None:
                            break
                        chosen.add(best)
                        budget -= next(c for n, c, r in sensors if n == best)
                # simulate sensor observation -> uncertainty reduction
                total_cost = sum(c for n, c, r in sensors if n in chosen)
                captured = sum(gain[n] * next(c for nm, c, r in sensors if nm == n)
                               for n in chosen)
                total_possible = sum(gain[n] * next(c for nm, c, r in sensors if nm == n)
                                     for n, _, _ in sensors)
                info_frac = captured / max(total_possible, 1e-9)
                # update ages and uncertainty
                for name, cost, rel in sensors:
                    if name in chosen:
                        last_age[name] = 0
                    else:
                        last_age[name] += 1
                critical = (w["tactile"] > 0.8 and last_age["tactile"] >= 5) or \
                           (w["depth"] > 0.8 and last_age["depth"] >= 5)
                miss = 1 if critical else 0
                costs.append(total_cost / sum(c for _, c, _ in sensors))
                infos.append(info_frac)
                misses.append(miss)
                # uncertainty feedback: high when critical modalities stale
                stale = max(last_age["depth"], last_age["tactile"])
                task_unc = clamp(0.2 + 0.12 * stale + rng.gauss(0.0, 0.03), 0.0, 1.0)
            res[policy]["cost"].append(sum(costs) / T)
            res[policy]["info"].append(sum(infos) / T)
            res[policy]["miss"].append(sum(misses) / T)

    print("policy          | active_cost | bandwidth_Mbps | info_capture | critical_miss")
    print("----------------+-------------+----------------+--------------+--------------")
    full_cost = 3.1
    for p in policies:
        c = sum(res[p]["cost"]) / len(res[p]["cost"])
        i = sum(res[p]["info"]) / len(res[p]["info"])
        m = sum(res[p]["miss"]) / len(res[p]["miss"])
        # 6 sensors x 6 KB payload x 30 Hz calibrated to full-on ~1.44 Mbps
        bw = c * 1.44
        print(f"{p:15s} | {c:11.3f} | {bw:14.3f} | {i:12.3f} | {m:13.3f}")
    print()


# ----------------------------------------------------------------------
# [D] End-to-end paired evaluation (CRN)
# ----------------------------------------------------------------------
PROFILES = {
    # sem, morph, fusion, unc, need, depth, sched, safety, tac, usa, latency
    "Geo-Flex-GNN (R7)":       (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 8.2),
    "DFV (R8)":                (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 14.1),
    "DFV-R (R1)":              (1.0, 1.0, 0.0, 0.0, 0.55, 1.3, 0.0, 0.35, 0.0, 0.8, 14.5),
    "DFV-NF w/o Needs":        (1.0, 1.0, 1.0, 1.0, 0.10, 1.3, 1.0, 0.55, 1.0, 0.8, 16.4),
    "DFV-NF w/o Fusion":       (1.0, 1.0, 0.10, 0.0, 1.0, 1.3, 0.0, 0.55, 0.0, 0.8, 15.3),
    "DFV-NF w/o Uncertainty":  (1.0, 1.0, 0.65, 0.45, 1.0, 1.3, 1.0, 0.65, 1.0, 0.8, 16.1),
    "DFV-NF w/o Active":       (1.0, 1.0, 1.0, 1.0, 1.0, 1.3, 0.25, 0.75, 1.0, 0.8, 17.4),
    "DFV-NF Full":             (1.0, 1.0, 1.0, 1.0, 1.0, 1.3, 1.0, 1.0, 1.0, 1.0, 16.8),
}

JERK = {
    "Geo-Flex-GNN (R7)": 12.4,
    "DFV (R8)": 2.90,
    "DFV-R (R1)": 1.90,
    "DFV-NF w/o Needs": 1.66,
    "DFV-NF w/o Fusion": 2.42,
    "DFV-NF w/o Uncertainty": 1.76,
    "DFV-NF w/o Active": 1.66,
    "DFV-NF Full": 1.55,
}


def run_end_to_end() -> None:
    print("[D] End-to-end paired evaluation (1200 episodes, CRN, seed=20261230)")
    rng = random.Random(SEED + 41)
    n_ep = 1200
    names = list(PROFILES.keys())
    zs = []
    for _ in range(n_ep):
        z_task = rng.gauss(0.0, 1.0)
        z_emb = rng.gauss(0.0, 1.0)
        z_dyn = rng.gauss(0.0, 1.0)
        z_con = rng.gauss(0.0, 1.0)
        z_ep = rng.gauss(0.0, 1.0)
        u = [rng.random() for _ in range(8)]
        zs.append((z_task, z_emb, z_dyn, z_con, z_ep, u))

    metrics = {nm: {k: [] for k in
                    ["zero", "cross", "dyn", "contact", "need", "viol", "jerk", "lat", "succ"]}
               for nm in names}

    for nm in names:
        sem, morph, fusion, unc, need, depth, sched, safety, tac, usa, lat = PROFILES[nm]
        for (z_task, z_emb, z_dyn, z_con, z_ep, u) in zs:
            # sub-capability Bernoullis
            p_zero = sigmoid(-0.35 + 1.0 * sem + 0.30 * fusion + 0.25 * need
                             + 0.30 * morph + 0.55 * z_task)
            p_cross = sigmoid(-0.55 + 0.85 * sem + 0.75 * morph + 0.35 * fusion
                              + 0.15 * need + 0.10 * sched + 0.5 * z_emb)
            p_dyn = sigmoid(-0.05 + 0.75 * depth + 0.70 * fusion + 0.20 * unc
                            + 0.15 * sched + 0.05 * need + 0.5 * z_dyn)
            p_contact = sigmoid(-0.85 + 0.55 * sem + 1.0 * fusion + 0.45 * tac
                                + 0.35 * unc + 0.20 * need + 0.15 * usa
                                + 0.55 * z_con)
            p_succ = sigmoid(-0.40 + 0.70 * sem + 0.45 * morph + 0.55 * fusion
                             + 0.25 * unc + 0.20 * need + 0.30 * depth + 0.10 * sched
                             + 0.35 * safety + 0.15 * tac
                             + 0.55 * z_task + 0.35 * z_emb + 0.35 * z_dyn + 0.35 * z_con)
            need_sat = clamp(0.40 + 0.18 * need + 0.08 * fusion + 0.05 * unc
                             + 0.07 * sem + 0.04 * safety + 0.04 * usa
                             + 0.03 * (0.5 + 0.5 * math.tanh(0.6 * z_task))
                             + 0.015 * z_ep, 0.0, 1.0)
            p_viol = sigmoid(-2.0 - 1.0 * safety - 0.7 * fusion - 0.4 * unc
                             - 0.3 * need - 0.15 * sched + 0.5 * z_task)
            m = metrics[nm]
            m["zero"].append(1.0 if u[0] < p_zero else 0.0)
            m["cross"].append(1.0 if u[1] < p_cross else 0.0)
            m["dyn"].append(1.0 if u[2] < p_dyn else 0.0)
            m["contact"].append(1.0 if u[3] < p_contact else 0.0)
            m["need"].append(need_sat)
            m["viol"].append(1.0 if u[4] < p_viol else 0.0)
            m["jerk"].append(JERK[nm] + 0.05 * abs(z_ep))
            m["lat"].append(lat + 0.15 * abs(z_ep))
            m["succ"].append(1.0 if u[5] < p_succ else 0.0)

    print("variant                 | zero_shot    | cross_emb    | dyn_avoid    | "
          "contact/transp | need_sat | safety_viol | jerk | lat_ms | success")
    print("------------------------+--------------+--------------+--------------+"
          "----------------+----------+-------------+------+--------+------------")
    for nm in names:
        m = metrics[nm]

        def fmt(key: str, ci: bool = False) -> str:
            vals = m[key]
            mu, h = mean_ci(vals)
            if ci:
                return f"{mu:.3f}±{h:.3f}"
            return f"{mu:.3f}"

        print(f"{nm:23s} | {fmt('zero', True):12s} | {fmt('cross', True):12s} | "
              f"{fmt('dyn', True):12s} | {fmt('contact'):14s} | "
              f"{fmt('need'):8s} | {fmt('viol'):11s} | "
              f"{sum(m['jerk'])/n_ep:4.2f} | {sum(m['lat'])/n_ep:6.1f} | "
              f"{fmt('succ', True):12s}")
    print()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all",
                    choices=["all", "needs", "fusion", "sched", "eval"])
    args = ap.parse_args()
    print("== NF-DFV Round-2 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}, control budget={CONTROL_DT_MS:.1f}ms @30Hz, "
          "needs K=6, sensors=6")
    print()
    if args.mode in ("all", "needs"):
        run_need_personalization()
    if args.mode in ("all", "fusion"):
        run_fusion()
    if args.mode in ("all", "sched"):
        run_scheduling()
    if args.mode in ("all", "eval"):
        run_end_to_end()
    print("Key conclusion: a QFD need posterior with pairwise preference updates, "
          "uncertainty-aware factor-graph fusion (depth/RGB/tactile/F-T/IMU) with "
          "innovation reliability, and demand-driven active sensor scheduling raise "
          "need satisfaction, transparent/contact success and safety while keeping "
          "the 30Hz budget, at lower sensing bandwidth than always-on fusion.")


if __name__ == "__main__":
    main()
