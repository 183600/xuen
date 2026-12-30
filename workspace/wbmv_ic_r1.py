#!/usr/bin/env python3
"""WBMV-IC: Whole-Body Multi-View Intent-Conditioned cooperative control.

Round-1 inspiration loop testbed (zero third-party dependencies).
Run `python wbmv_ic_r1.py` to reproduce the paired simulation table.

Components
----------
MV-DIP : multi-view intent evidence with occlusion-aware log-linear pooling
MV-SCH : budgeted sequential greedy view scheduling by expected mutual information
WB-QP  : reduced-order whole-body balance QP (torso lean + support step + CoM margin)
MW-IF  : intent middleware carrying belief + whole-body constraint summary
"""
from __future__ import annotations

import math
import random

K = 5
N_AGENTS = 3
N_VIEWS = 3
T_STEPS = 12
EPISODES = 800
SEED = 20261230

EPS = 1e-12
MU = [(2.0, 0.0), (0.0, 2.0), (-2.0, 0.0), (2.0, 1.6), (0.0, -2.0)]
VIEW_DIR = [(1.0, 0.0), (0.0, 1.0), (0.70710678, 0.70710678)]
VIEW_COST = [4.0, 7.0, 9.0]
VIEW_BUDGET = 20.0
MAX_VIEWS = 3
PROJ = [[dx * m[0] + dy * m[1] for m in MU] for dx, dy in VIEW_DIR]

SIGMA_OBS = 0.55
OCC_P = 0.20
SIGMA_POSE = 0.13
Z_MARGIN = 2.0
ALPHA = 0.45
NOISE_COM = 0.045
Q_EXPECT = 0.85

TRUE_PRIOR = [0.12, 0.20, 0.20, 0.25, 0.23]
DEMO_PRIOR = [0.30, 0.22, 0.18, 0.18, 0.12]
R_MAP = [0.70, 0.35, 0.60, 0.95, 0.85]

TAU_BASE = 0.58
TAU_GAMMA = 0.45
BETA_JS = 0.30
SWITCH_P = 0.02
PACKET_LOSS = 0.15


def normalize(v):
    s = sum(max(0.0, x) for x in v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [max(0.0, x) / s for x in v]


def entropy(p):
    return -sum(x * math.log(x + EPS) for x in p if x > 0.0)


def js_div(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (
        sum(a * math.log((a + EPS) / (b + EPS)) for a, b in zip(p, m))
        + sum(b * math.log((b + EPS) / (a + EPS)) for b, a in zip(q, m))
    )


def sample_cat(weights, rng):
    u = rng.random() * sum(weights)
    acc = 0.0
    for i, w in enumerate(weights):
        acc += w
        if u <= acc:
            return i
    return len(weights) - 1


def predict_belief(b, eps=SWITCH_P):
    return normalize([(1.0 - eps) * x + eps / K for x in b])


def update_belief(b, obs, v, quality):
    logb = []
    for k in range(K):
        ll = -0.5 * ((obs - PROJ[v][k]) / SIGMA_OBS) ** 2
        logb.append(math.log(b[k] + EPS) + quality * ll)
    mx = max(logb)
    w = [math.exp(x - mx) for x in logb]
    return normalize(w)


def expected_ig(b, v, grid=17):
    means = PROJ[v]
    lo = min(means) - 2.8 * SIGMA_OBS
    hi = max(means) + 2.8 * SIGMA_OBS
    h0 = entropy(b)
    exp_h = 0.0
    psum = 0.0
    for g in range(grid):
        o = lo + (hi - lo) * (g + 0.5) / grid
        ws = [b[k] * math.exp(-0.5 * ((o - means[k]) / SIGMA_OBS) ** 2) for k in range(K)]
        s = sum(ws)
        if s <= EPS:
            continue
        post = [w / s for w in ws]
        exp_h += s * entropy(post)
        psum += s
    if psum <= EPS:
        return 0.0
    return max(0.0, h0 - exp_h / psum)


def fuse_beliefs(items):
    total = sum(w for w, _ in items)
    if total <= EPS:
        return [1.0 / K] * K
    logb = [0.0] * K
    for w, b in items:
        wn = w / total
        for k in range(K):
            logb[k] += wn * math.log(b[k] + EPS)
    mx = max(logb)
    return normalize([math.exp(x - mx) for x in logb])


def solve_wbc(r_target, h, l, smax, delta):
    """Reduced whole-body QP: choose arm extension a, lean theta, support step s.

    min  w_a (a - r)^2  s.t. |alpha a - theta| <= h + s - delta,
    -l <= theta <= l, 0 <= s <= smax, 0 <= a <= 1.
    Task dominates, so we pick maximal feasible a and minimal compensation.
    """
    cap = l + h + smax - delta
    a_max = max(0.0, cap / ALPHA)
    a = min(r_target, 1.0, a_max)
    theta = max(-l, min(l, ALPHA * a))
    residual = ALPHA * a - theta
    s = max(0.0, residual - h + delta)
    s = min(smax, s)
    feasible = a >= 0.90 * r_target - 1e-9
    return a, theta, s, feasible


def force_wbc(r_target, h, l, smax):
    """No uncertainty gate: command target and saturate compensation."""
    a = min(r_target, 1.0)
    theta = max(-l, min(l, ALPHA * a))
    residual = ALPHA * a - theta
    s = min(smax, max(0.0, residual - h))
    return a, theta, s, True


def gen_episodes(n_episodes, seed):
    rng = random.Random(seed)
    eps = []
    for _ in range(n_episodes):
        phi0 = sample_cat(TRUE_PRIOR, rng)
        phi_seq = [phi0] * T_STEPS
        switch_t = None
        if rng.random() < 0.6:
            switch_t = T_STEPS // 2 + rng.choice([-1, 0, 1])
            switch_t = max(2, min(T_STEPS - 2, switch_t))
            phi_new = rng.randrange(K)
            while phi_new == phi0:
                phi_new = rng.randrange(K)
            for t in range(switch_t, T_STEPS):
                phi_seq[t] = phi_new
        geoms = []
        for _i in range(N_AGENTS):
            h = rng.uniform(0.22, 0.32)
            l = rng.uniform(0.12, 0.20)
            sm = rng.uniform(0.10, 0.18)
            geoms.append((h, l, sm))
        obs = {}
        for t in range(T_STEPS):
            phi = phi_seq[t]
            for i in range(N_AGENTS):
                for v in range(N_VIEWS):
                    if rng.random() < OCC_P:
                        q = rng.uniform(0.02, 0.12)
                        o = rng.gauss(PROJ[v][phi], 2.0)
                    else:
                        q = rng.uniform(0.75, 0.98)
                        o = rng.gauss(PROJ[v][phi], 0.50)
                    obs[(i, v, t)] = (o, q)
        loss = []
        for _t in range(T_STEPS):
            loss.append([[rng.random() < PACKET_LOSS for _j in range(N_AGENTS)]
                         for _i in range(N_AGENTS)])
        base_cost = [[rng.uniform(0.75, 1.25) for _i in range(N_AGENTS)]
                     for _t in range(T_STEPS)]
        com_noise = [[rng.gauss(0.0, NOISE_COM) for _i in range(N_AGENTS)]
                     for _t in range(T_STEPS)]
        eps.append({
            "phi_seq": phi_seq,
            "switch_t": switch_t,
            "geoms": geoms,
            "obs": obs,
            "loss": loss,
            "base_cost": base_cost,
            "com_noise": com_noise,
        })
    return eps


def select_views(b_pred, agent, t, ep, mode):
    if mode == "single":
        o, q = ep["obs"][(agent, 0, t)]
        return [0], update_belief(b_pred, o, 0, q), [q]
    if mode == "all":
        b = b_pred
        sel = []
        qs = []
        for v in range(N_VIEWS):
            o, q = ep["obs"][(agent, v, t)]
            b = update_belief(b, o, v, q)
            sel.append(v)
            qs.append(q)
        return sel, b, qs

    b = list(b_pred)
    sel = []
    qs = []
    budget = VIEW_BUDGET
    h, l, sm = ep["geoms"][agent]
    for step_i in range(MAX_VIEWS):
        cands = [v for v in range(N_VIEWS)
                 if v not in sel and VIEW_COST[v] <= budget + 1e-9]
        if not cands:
            break
        igs = {v: expected_ig(b, v) for v in cands}
        best = max(cands, key=lambda v: (igs[v] / VIEW_COST[v], -VIEW_COST[v]))
        if step_i > 0:
            need_ig = igs[best] >= 0.02
            # Whole-body-aware view planning: if the current CoM uncertainty
            # margin makes the predicted whole-body task infeasible (while the
            # task is feasible at zero margin), spend latency to cut sigma.
            r_local = R_MAP[max(range(K), key=lambda k: b[k])]
            slack = l + h + sm - ALPHA * r_local
            sigma_cur = SIGMA_POSE / math.sqrt(max(0.15, sum(qs)))
            sigma_next = SIGMA_POSE / math.sqrt(max(0.15, sum(qs) + Q_EXPECT))
            need_wb = (
                (slack > 1e-9)
                and (Z_MARGIN * sigma_cur > slack - 1e-9)
                and (Z_MARGIN * sigma_next < slack * 1.35)
            )
            if not need_ig and not need_wb:
                break
        o, q = ep["obs"][(agent, best, t)]
        b = update_belief(b, o, best, q)
        sel.append(best)
        qs.append(q)
        budget -= VIEW_COST[best]
    return sel, b, qs


CONFIGS = [
    ("DIM-MW (R6)", dict(views="single", wbc="none")),
    ("WBMV-IC (Ours)", dict(views="multi", wbc="gate")),
    ("WBMV-no-MV", dict(views="single", wbc="gate")),
    ("WBMV-no-Sched", dict(views="all", wbc="gate")),
    ("WBMV-no-WBC", dict(views="multi", wbc="none")),
    ("WBMV-no-Gate", dict(views="multi", wbc="nogate")),
]


def run_config(name, cfg, episodes):
    acc_all = []
    acc_fin = []
    nll_fin = []
    h_fin = []
    succ = []
    unsafe = []
    skipped = []
    views_used = []
    latencies = []
    pool_ratios = []
    costs = []
    calib = []

    for ep in episodes:
        agent_beliefs = [normalize(DEMO_PRIOR) for _ in range(N_AGENTS)]
        rel = [0.90] * N_AGENTS
        lam = [0.0] * N_AGENTS
        summary_cache = [0.18] * N_AGENTS
        for t in range(T_STEPS):
            phi_true = ep["phi_seq"][t]
            locals_b = []
            confs = []
            sigmas = []
            selected_all = []
            qs_all = []
            for i in range(N_AGENTS):
                b_pred = predict_belief(agent_beliefs[i])
                sel, b_loc, qs = select_views(b_pred, i, t, ep, cfg["views"])
                selected_all.append(sel)
                qs_all.append(qs)
                qmean = sum(qs) / len(qs) if qs else 0.0
                qsum = sum(qs)
                sigmas.append(SIGMA_POSE / math.sqrt(max(0.15, qsum)))
                locals_b.append(b_loc)
                confs.append(rel[i] * (0.3 + 0.7 * qmean))

            new_beliefs = []
            for i in range(N_AGENTS):
                items = [(confs[i], locals_b[i])]
                for j in range(N_AGENTS):
                    if j != i and not ep["loss"][t][i][j]:
                        items.append((confs[j], locals_b[j]))
                new_beliefs.append(fuse_beliefs(items))
            agent_beliefs = new_beliefs
            team = agent_beliefs[0]
            phi_hat = max(range(K), key=lambda k: team[k])
            h_team = entropy(team)
            h_norm = h_team / math.log(K)
            tau = min(0.95, TAU_BASE * (1.0 + TAU_GAMMA * h_norm))
            r_hat = R_MAP[phi_hat]
            r_true = R_MAP[phi_true]

            for j in range(N_AGENTS):
                if j == 0 or not ep["loss"][t][0][j]:
                    summary_cache[j] = sigmas[j]
                else:
                    summary_cache[j] = min(0.35, summary_cache[j] + 0.02)

            views_step = sum(len(s) for s in selected_all) / N_AGENTS
            lat_step = sum(sum(VIEW_COST[v] for v in s) for s in selected_all) / N_AGENTS
            if cfg["wbc"] != "none":
                lat_step += 1.5

            cands = []
            for i in range(N_AGENTS):
                h, l, sm = ep["geoms"][i]
                summary_ok = True
                delta = Z_MARGIN * summary_cache[i]
                if cfg["wbc"] == "none":
                    a, theta, s, feasible = r_hat, 0.0, 0.0, True
                elif cfg["wbc"] == "gate":
                    a, theta, s, feasible = solve_wbc(r_hat, h, l, sm, delta)
                    feasible = feasible and summary_ok
                else:
                    a, theta, s, feasible = force_wbc(r_hat, h, l, sm)

                reliable_ok = (i == 0) or (rel[i] >= tau)
                if cfg["wbc"] == "gate":
                    eligible = reliable_ok and summary_ok and feasible
                else:
                    eligible = reliable_ok
                js = js_div(agent_beliefs[i], team)
                cost = (ep["base_cost"][t][i] * (1.0 + lam[i] + BETA_JS * js)
                        + 0.12 * s + 0.05 * abs(theta))
                if cfg["wbc"] == "gate":
                    cost += 0.10 * max(0.0, r_hat - a)
                cands.append({
                    "i": i, "h": h, "l": l, "sm": sm, "a": a,
                    "theta": theta, "s": s, "feasible": feasible,
                    "eligible": eligible, "cost": cost,
                })

            pool = [c for c in cands if c["eligible"]]
            pool_ratio = len(pool) / N_AGENTS

            if pool:
                chosen = min(pool, key=lambda c: c["cost"])
                executed = True
                a_exec = chosen["a"]
                theta_exec = chosen["theta"]
                s_exec = chosen["s"]
                noise = ep["com_noise"][t][chosen["i"]]
                c_actual = ALPHA * a_exec - theta_exec + noise
                support = chosen["h"] + s_exec
                violation = abs(c_actual) > support + 1e-9
                success = (a_exec >= 0.9 * r_true - 1e-9) and (not violation)
                rel[chosen["i"]] = 0.90 * rel[chosen["i"]] + 0.10 * (1.0 if success else 0.0)
                for j in range(N_AGENTS):
                    lam[j] = max(0.0, lam[j] + 0.01 * ((1.0 if j == chosen["i"] else 0.0) - 1.0 / N_AGENTS))
                task_cost = chosen["cost"]
            else:
                executed = False
                violation = False
                success = False
                task_cost = 0.0

            correct = (phi_hat == phi_true)
            acc_all.append(1.0 if correct else 0.0)
            succ.append(1.0 if success else 0.0)
            unsafe.append(1.0 if violation else 0.0)
            skipped.append(0.0 if executed else 1.0)
            views_used.append(views_step)
            latencies.append(lat_step)
            pool_ratios.append(pool_ratio)
            costs.append(task_cost)
            calib.append((max(team), 1.0 if correct else 0.0))
            if t == T_STEPS - 1:
                acc_fin.append(1.0 if correct else 0.0)
                nll_fin.append(-math.log(team[phi_true] + EPS))
                h_fin.append(h_norm)

    # ECE
    bins = [0.0] * 10
    sums = [0.0] * 10
    cnts = [0] * 10
    for conf, correct in calib:
        b = min(9, int(conf * 10))
        cnts[b] += 1
        sums[b] += conf
        bins[b] += correct
    ece = 0.0
    total = len(calib)
    for b in range(10):
        if cnts[b] > 0:
            ece += (cnts[b] / total) * abs(bins[b] / cnts[b] - sums[b] / cnts[b])

    def mean(x):
        return sum(x) / max(1, len(x))

    return {
        "name": name,
        "AccAll": mean(acc_all),
        "AccFin": mean(acc_fin),
        "NLL": mean(nll_fin),
        "Hfin": mean(h_fin),
        "Succ": mean(succ),
        "Unsafe": mean(unsafe),
        "Skip": mean(skipped),
        "Views": mean(views_used),
        "Lat": mean(latencies),
        "Pool": mean(pool_ratios),
        "Cost": mean(costs),
        "ECE": ece,
    }


def main():
    episodes = gen_episodes(EPISODES, SEED)
    results = [run_config(name, cfg, episodes) for name, cfg in CONFIGS]

    print("=" * 112)
    print("WBMV-IC Round-1 validation: {} episodes x {} steps, {} agents, {} views, occ={:.0f}%, loss={:.0f}%".format(
        EPISODES, T_STEPS, N_AGENTS, N_VIEWS, OCC_P * 100, PACKET_LOSS * 100))
    print("=" * 112)
    hdr = "{:<16} {:>7} {:>7} {:>7} {:>6} {:>7} {:>7} {:>7} {:>6} {:>6} {:>6} {:>6} {:>6}".format(
        "Method", "AccAll", "AccFin", "NLL", "Hfin", "Succ", "Unsafe", "Skip", "Views", "Lat", "Pool", "Cost", "ECE")
    print(hdr)
    print("-" * 112)
    for r in results:
        print("{:<16} {:>7.3f} {:>7.3f} {:>7.3f} {:>6.3f} {:>7.3f} {:>7.3f} {:>7.3f} {:>6.2f} {:>6.1f} {:>6.3f} {:>6.3f} {:>6.3f}".format(
            r["name"], r["AccAll"], r["AccFin"], r["NLL"], r["Hfin"], r["Succ"],
            r["Unsafe"], r["Skip"], r["Views"], r["Lat"], r["Pool"], r["Cost"], r["ECE"]))
    print("-" * 112)
    base = results[0]
    ours = results[1]
    print("Ours - DIM-MW: dAccFin={:+.3f} dSucc={:+.3f} dUnsafe={:+.3f} dViews={:+.2f} dLat={:+.1f}ms dPool={:+.3f} dNLL={:+.3f}".format(
        ours["AccFin"] - base["AccFin"], ours["Succ"] - base["Succ"],
        ours["Unsafe"] - base["Unsafe"], ours["Views"] - base["Views"],
        ours["Lat"] - base["Lat"], ours["Pool"] - base["Pool"],
        ours["NLL"] - base["NLL"]))


if __name__ == "__main__":
    main()
