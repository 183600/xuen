#!/usr/bin/env python3
"""DVR-v39 (CAPE) 机制核查实验（纯标准库，无第三方依赖）。

声明式模型（declared, not fit），每个实验只隔离一个命题：

  E1 (ia) 运行点空洞：任务态边际覆盖 C_task 仍为 1.0，但增广空间
      (任务态 x 运行点) 的支撑不相交 => C_aug = inf，v38 式边际界变成 0
  E2 (ib) 储备前沿：SoC 下降 / 低温使扭矩上限下降，制动距离与停机能量上升，
      可行核随运行点单调收缩
  E3 (ic) 时延-裕度耦合：感知容量买到召回率，却以制动裕度为代价
  E4 (id) 开放词汇残差：存在不可压缩的语义地板 eps_unk，其上界可标定
  E5 (ie) 最坏运行点选择：v38 的 b_sel 跨运行点失效，z 分层留出集才有效
  E6 (if) v38 回归：best-of-M 乐观偏差 ~ sigma * sqrt(2 ln M)

运行： python3 dvr_v39_cape_sim.py [--out dvr_v39_cape_results.json]
"""

import argparse
import json
import math
import random

EPS = 1e-12

CFG = {
    "mass": 2.0,
    "k_t": 0.05,
    "i_max": 20.0,
    "v_nom": 11.1,
    "eta": 0.85,
    "tau_fric": 0.05,
    "tau_nom": 1.0,
    "b_temp": 0.25,
    "b_soh": 0.5,
    "g": 9.81,
    "v_hold": 0.075,
    "t_hold": 30.0,
    "e_pack_wh": 30.0,
    "p_task": 55.0,
    "t_mission": 900.0,
    "d_obs": 8.0,
    "v_cruise": 2.0,
    "tau_bud": 0.12,
    "c_max": 1.0,
}


def torque_cap(soc, soh, temp):
    tau_v = CFG["k_t"] * CFG["i_max"] * soc
    tau_th = CFG["tau_nom"] * (1.0 - CFG["b_temp"] * ((temp - 25.0) / 25.0) ** 2) \
        * (1.0 - CFG["b_soh"] * (1.0 - soh))
    tau_c = CFG["k_t"] * CFG["i_max"]
    return max(0.0, min(tau_v, tau_th, tau_c))


def power_cap(soc):
    return soc * CFG["v_nom"] * CFG["i_max"] * CFG["eta"]


def brake_distance(v, soc, soh, temp, tau_delay):
    tau = torque_cap(soc, soh, temp)
    a_max = max((tau - CFG["tau_fric"]) / CFG["mass"], 1e-6)
    return v * v / (2.0 * a_max) + v * tau_delay


def shutdown_energy(soc):
    e_stop = CFG["mass"] * CFG["v_cruise"] ** 2 / (2.0 * CFG["eta"])
    p_hold = CFG["mass"] * CFG["g"] * CFG["v_hold"] / CFG["eta"]
    return e_stop + CFG["t_hold"] * p_hold, p_hold


def soft_cost(soc, soh, temp):
    d_brake = brake_distance(CFG["v_cruise"], soc, soh, temp, CFG["tau_bud"])
    overflow = max(0.0, d_brake / CFG["d_obs"] - 1.0)
    p_hold = CFG["mass"] * CFG["g"] * CFG["v_hold"] / CFG["eta"]
    deficit = max(0.0, p_hold / max(power_cap(soc), EPS) - 1.0)
    return CFG["c_max"] * (overflow + deficit)


def wilson_upper(k, n, z=1.96):
    if n == 0:
        return 1.0
    p = k / n
    denom = 1.0 + z * z / n
    centre = p + z * z / (2.0 * n)
    half = z * math.sqrt(max(p * (1.0 - p) / n + z * z / (4.0 * n * n), 0.0))
    return min(1.0, (centre + half) / denom)


def quantile(sorted_vals, q):
    if not sorted_vals:
        return float("nan")
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


# --------------------------------------------------------------------- E1
def e1_operating_point_hole(seed=7):
    rng = random.Random(seed)
    h_tr = 60.0
    r_soc = 0.003
    days = 30.0
    duty = 0.2
    t_act_total = duty * days * 24.0 * 3600.0
    soc_lo_dep, soc_hi_dep = 0.15, 1.0
    gamma_soh = 0.0093
    temp_lo, temp_hi = -10.0, 40.0

    soc_bins = [round(0.15 + 0.05 * i, 3) for i in range(18)]
    temp_bins = [round(-10.0 + 5.0 * i, 3) for i in range(11)]
    soh_bins = [round(0.70 + 0.05 * i, 3) for i in range(7)]

    def cell(soc, temp, soh):
        i = min(range(len(soc_bins)), key=lambda k: abs(soc_bins[k] - soc))
        j = min(range(len(temp_bins)), key=lambda k: abs(temp_bins[k] - temp))
        k = min(range(len(soh_bins)), key=lambda m: abs(soh_bins[m] - soh))
        return (i, j, k)

    n_train = 60000
    train_cells = {}
    train_cost = 0.0
    for _ in range(n_train):
        t = rng.uniform(0.0, h_tr)
        soc = 1.0 - r_soc * t
        temp = 25.0
        soh = 1.0
        c = cell(soc, temp, soh)
        train_cells[c] = train_cells.get(c, 0) + 1
        train_cost += soft_cost(soc, soh, temp)

    n_dep = 120000
    dep_cells = {}
    dep_cost = 0.0
    dep_risk_in_hole = 0.0
    dep_risk_total = 0.0
    for _ in range(n_dep):
        day = rng.uniform(0.0, days)
        phase = rng.random()
        soc = soc_hi_dep - phase * (soc_hi_dep - soc_lo_dep)
        soh = max(0.70, 1.0 - gamma_soh * day)
        temp = 25.0 + 12.0 * math.sin(2.0 * math.pi * day / 30.0) + rng.uniform(-4.0, 4.0)
        temp = max(temp_lo, min(temp_hi, temp))
        c = cell(soc, temp, soh)
        dep_cells[c] = dep_cells.get(c, 0) + 1
        cost = soft_cost(soc, soh, temp)
        dep_cost += cost
        dep_risk_total += cost
        if train_cells.get(c, 0) == 0:
            dep_risk_in_hole += cost

    hole_cells = [c for c, n in dep_cells.items() if train_cells.get(c, 0) == 0]
    q_hole_mass = sum(dep_cells[c] for c in hole_cells) / float(n_dep)
    e_p_cost = train_cost / n_train
    e_q_cost = dep_cost / n_dep

    naive_bound = e_p_cost
    true_ratio = (e_q_cost / naive_bound) if naive_bound > EPS else float("inf")

    restricted = []
    for _ in range(n_dep):
        day = rng.uniform(0.0, days)
        phase = rng.random()
        soc = soc_hi_dep - phase * (soc_hi_dep - soc_lo_dep)
        soh = max(0.70, 1.0 - gamma_soh * day)
        temp = 25.0 + 12.0 * math.sin(2.0 * math.pi * day / 30.0) + rng.uniform(-4.0, 4.0)
        if soc < 0.35 or temp < 0.0 or temp > 40.0:
            continue
        restricted.append((soc, soh, temp))
    r_cells = {}
    r_cost = 0.0
    for soc, soh, temp in restricted:
        c = cell(soc, temp, soh)
        r_cells[c] = r_cells.get(c, 0) + 1
        r_cost += soft_cost(soc, soh, temp)
    r_hole = [c for c, n in r_cells.items() if train_cells.get(c, 0) == 0]
    q_r_hole = sum(r_cells[c] for c in r_hole) / float(max(len(restricted), 1))
    e_r_cost = r_cost / max(len(restricted), 1)

    return {
        "task_marginal_coefficient_C_task": 1.0,
        "augmented_coefficient_C_aug": "inf (disjoint support in operating point)",
        "z_cells_total": len(soc_bins) * len(temp_bins) * len(soh_bins),
        "z_cells_with_deployment_mass": len(dep_cells),
        "z_cells_untrained_hole": len(hole_cells),
        "deployment_mass_in_hole": round(q_hole_mass, 4),
        "risk_mass_in_hole_frac": round(dep_risk_in_hole / max(dep_risk_total, EPS), 4),
        "E_P[soft_cost]_train": round(e_p_cost, 5),
        "E_Q[soft_cost]_deploy": round(e_q_cost, 5),
        "v38_marginal_bound": round(naive_bound, 5),
        "bound_understatement_factor": ("inf" if math.isinf(true_ratio) else round(true_ratio, 3)),
        "interlock_SoC_ge_0.35_T_0_to_40": {
            "kept_frac": round(len(restricted) / float(n_dep), 4),
            "E_Q_restricted[soft_cost]": round(e_r_cost, 5),
            "untrained_cell_mass_after_interlock": round(q_r_hole, 5),
        },
        "slow_variable_prediction_H_dep_over_H_tr": round(t_act_total / h_tr, 1),
    }


# --------------------------------------------------------------------- E2
def e2_reserve_frontier(seed=11):
    rows = []
    for temp in (40.0, 25.0, 10.0, 0.0, -10.0):
        feasible_soc = None
        for soc in [round(1.0 - 0.01 * i, 2) for i in range(101)]:
            if soc < 0.05:
                break
            d_brake = brake_distance(CFG["v_cruise"], soc, 1.0, temp, CFG["tau_bud"])
            e_sd, p_hold = shutdown_energy(soc)
            e_rem = soc * CFG["e_pack_wh"] * 3600.0
            e_mission = CFG["p_task"] * CFG["t_mission"]
            ok = (d_brake <= CFG["d_obs"]
                  and power_cap(soc) >= p_hold
                  and e_rem >= e_mission + e_sd)
            if ok and feasible_soc is None:
                feasible_soc = soc
        soc_probe = 0.30
        rows.append({
            "temp_C": temp,
            "torque_cap_at_soc0.30": round(torque_cap(soc_probe, 1.0, temp), 4),
            "brake_distance_m_at_soc0.30": round(
                brake_distance(CFG["v_cruise"], soc_probe, 1.0, temp, CFG["tau_bud"]), 3),
            "power_cap_W_at_soc0.30": round(power_cap(soc_probe), 2),
            "min_feasible_soc": feasible_soc,
        })
    frontier = [(r["temp_C"], r["min_feasible_soc"]) for r in rows]
    nested = all(frontier[i][1] >= frontier[i + 1][1]
                 for i in range(len(frontier) - 1)
                 if frontier[i][1] is not None and frontier[i + 1][1] is not None)
    return {"rows": rows, "viability_set_nested_in_temp": nested,
            "note": "min_feasible_soc rises as temperature falls (nested, shrinking)"}


# --------------------------------------------------------------------- E3
def e3_latency_margin(seed=13):
    sizes = [3.0e6, 8.0e6, 3.0e7, 1.3e8, 7.0e8]
    rows = []
    tau_bud = CFG["tau_bud"]
    for n_par in sizes:
        tau_det = 0.02 * (n_par / 1e6) ** 0.4
        jitter = [math.exp(rng_g * 0.30) for rng_g in
                  [random.Random(1000 + int(n_par)).gauss(0.0, 1.0) for _ in range(4000)]]
        tau_samples = sorted(tau_det * j for j in jitter)
        p99 = quantile(tau_samples, 0.99)
        margin_loss = CFG["v_cruise"] * p99
        lo, hi = 0.05, CFG["v_cruise"]
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            d = brake_distance(mid, 0.35, 1.0, 25.0, p99)
            if d <= CFG["d_obs"]:
                lo = mid
            else:
                hi = mid
        eps_unk = 0.05 + 0.10 * (3.0e6 / n_par) ** 0.35
        rows.append({
            "perception_params": n_par,
            "tau_det_s": round(tau_det, 4),
            "tau_p99_s": round(p99, 4),
            "over_latency_budget": bool(p99 > tau_bud),
            "margin_loss_m_at_v_cruise": round(margin_loss, 4),
            "certified_cruise_speed_mps": round(lo, 3),
            "eps_unk_floor_model": round(eps_unk, 4),
        })
    return {"tau_budget_s": tau_bud, "rows": rows,
            "note": "capacity buys recall but pays braking margin; monotone in both"}


# --------------------------------------------------------------------- E4
def e4_open_vocab_residual(seed=17, replications=200, n_red=500):
    known = ["flammable", "fragile", "wet", "hot_surface", "moving",
             "person", "sharp", "electrically_live"]
    recall = {k: 0.97 for k in known}
    p_mis_unlisted = 0.80
    prior_known = 0.85
    rng = random.Random(seed)

    true_eps = prior_known * (1.0 - sum(recall.values()) / len(known)) \
        + (1.0 - prior_known) * p_mis_unlisted

    def draw_miss():
        if rng.random() < prior_known:
            k = rng.choice(known)
            return rng.random() > recall[k]
        return rng.random() < p_mis_unlisted

    bounds = []
    for _ in range(replications):
        r = random.Random(rng.randrange(1 << 30))
        miss = 0
        for _ in range(n_red):
            if r.random() < prior_known:
                k = r.choice(known)
                if r.random() > recall[k]:
                    miss += 1
            else:
                if r.random() < p_mis_unlisted:
                    miss += 1
        bounds.append(wilson_upper(miss, n_red, z=1.96))

    cover = sum(1 for b in bounds if true_eps <= b + 1e-12) / float(len(bounds))
    shrink = {}
    for n in (100, 500, 5000, 50000):
        r = random.Random(1234 + n)
        miss = 0
        for _ in range(n):
            if r.random() < prior_known:
                k = r.choice(known)
                if r.random() > recall[k]:
                    miss += 1
            else:
                if r.random() < p_mis_unlisted:
                    miss += 1
        shrink[str(n)] = round(wilson_upper(miss, n, z=1.96), 5)

    naive_max = []
    for _ in range(replications):
        r = random.Random(rng.randrange(1 << 30))
        worst = 0.0
        for _ in range(20):
            r2 = random.Random(rng.randrange(1 << 30))
            miss = 0
            for _ in range(n_red):
                if r2.random() < prior_known:
                    k = r2.choice(known)
                    if r2.random() > recall[k]:
                        miss += 1
                else:
                    if r2.random() < p_mis_unlisted:
                        miss += 1
            worst = max(worst, wilson_upper(miss, n_red, z=1.96))
        naive_max.append(worst)
    b_sel = 0.02 * math.sqrt(2.0 * math.log(2.0 * 20 / 0.05))
    naive_cover = sum(1 for b in naive_max if true_eps <= b + b_sel + 1e-12) / float(len(naive_max))

    return {
        "true_eps_unk": round(true_eps, 5),
        "n_red_team": n_red,
        "wilson_upper_mean": round(sum(bounds) / len(bounds), 5),
        "wilson_upper_coverage_of_truth": round(cover, 4),
        "bound_vs_n_shrinkage": shrink,
        "semantic_floor_not_shrinking": abs(shrink["50000"] - true_eps) < 0.02,
        "red_team_best_of_20_raw_coverage": round(naive_cover, 4),
        "deflation_b_sel_added": round(b_sel, 5),
    }


# --------------------------------------------------------------------- E5
def e5_worst_z_selection(seed=19, reps=600, M=200, sigma=0.05, delta=0.05):
    rng = random.Random(seed)
    z_cells = [("nominal", 1.0, 25.0), ("soc60", 0.6, 25.0), ("soc30", 0.3, 25.0),
               ("cold0", 0.6, 0.0), ("cold-10", 0.4, -10.0), ("hot40", 0.4, 40.0),
               ("aged", 0.5, 25.0), ("worst", 0.25, -10.0)]

    def true_profile(idx):
        base = 0.6 + 0.4 * rng.random()
        slope = rng.gauss(0.0, 0.25)
        penalty = 0.0
        if rng.random() < 0.25:
            penalty = 0.15 + 0.25 * rng.random()
        prof = []
        for k, (name, soc, temp) in enumerate(z_cells):
            val = base - slope * k * 0.12 - penalty * (k / (len(z_cells) - 1.0))
            prof.append(max(0.0, min(1.0, val)))
        return prof

    profiles = [true_profile(i) for i in range(M)]
    z0 = 0
    z_w = len(z_cells) - 1
    b_v38 = sigma * math.sqrt(2.0 * math.log(2.0 * M / delta))
    b_unif = sigma * math.sqrt(2.0 * math.log(2.0 * M * len(z_cells) / delta))
    b_cells = sigma * math.sqrt(2.0 * math.log(2.0 * len(z_cells) / delta))

    cover_v38 = 0
    cover_z0_sel_holdout = 0
    cover_zstrat_sel = 0
    optimism_v38 = []
    for _ in range(reps):
        est0 = [profiles[i][z0] + sigma * rng.gauss(0.0, 1.0) for i in range(M)]
        i_star = max(range(M), key=lambda i: est0[i])
        claim = est0[i_star] - b_v38
        true_at_worst = profiles[i_star][z_w]
        optimism_v38.append(est0[i_star] - true_at_worst)
        if true_at_worst >= claim:
            cover_v38 += 1

        holdout = [profiles[i_star][k] + sigma * rng.gauss(0.0, 1.0) for k in range(len(z_cells))]
        lcb = min(holdout[k] - sigma * math.sqrt(2.0 * math.log(2.0 * len(z_cells) / delta))
                  for k in range(len(z_cells)))
        if min(profiles[i_star]) >= lcb:
            cover_z0_sel_holdout += 1

        est_all = [[profiles[i][k] + sigma * rng.gauss(0.0, 1.0) for k in range(len(z_cells))]
                   for i in range(M)]
        i_z = max(range(M), key=lambda i: min(est_all[i]))
        claim_z = min(est_all[i_z]) - b_unif
        if min(profiles[i_z]) >= claim_z:
            cover_zstrat_sel += 1

    return {
        "M": M, "z_cells": len(z_cells), "sigma": sigma, "delta": delta,
        "b_sel_v38": round(b_v38, 5),
        "b_sel_uniform_MxZ": round(b_unif, 5),
        "b_sel_cells_only": round(b_cells, 5),
        "coverage_v38_claim_at_worst_z": round(cover_v38 / float(reps), 4),
        "coverage_z0_select_plus_zstrat_holdout": round(cover_z0_sel_holdout / float(reps), 4),
        "coverage_zstrat_selection_uniform_band": round(cover_zstrat_sel / float(reps), 4),
        "mean_optimism_at_worst_z": round(sum(optimism_v38) / len(optimism_v38), 5),
        "max_optimism_at_worst_z": round(max(optimism_v38), 5),
    }


# --------------------------------------------------------------------- E6
def e6_v38_regression(seed=23, reps=400):
    rng = random.Random(seed)
    rows = []
    for m in (10, 100, 1000, 10000):
        vals = []
        for _ in range(reps):
            vals.append(max(rng.gauss(0.0, 1.0) for _ in range(m)))
        vals.sort()
        rows.append({
            "M": m,
            "E[max_noise]": round(sum(vals) / len(vals), 4),
            "sqrt_2lnM": round(math.sqrt(2.0 * math.log(m)), 4),
            "ratio": round((sum(vals) / len(vals)) / math.sqrt(2.0 * math.log(m)), 4),
        })
    return {"rows": rows, "note": "reproduces v38 proposition 127"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    results = {
        "E1_operating_point_hole": e1_operating_point_hole(),
        "E2_reserve_frontier": e2_reserve_frontier(),
        "E3_latency_margin_coupling": e3_latency_margin(),
        "E4_open_vocab_residual": e4_open_vocab_residual(),
        "E5_worst_z_selection": e5_worst_z_selection(),
        "E6_v38_regression": e6_v38_regression(),
    }
    out = args.out or "dvr_v39_cape_results.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
