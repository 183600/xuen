"""Synthetic mechanism check for SC2M-9 / TEMPO-CUE-v3 (UniBot-V5), round 1.

NOT benchmark evidence.  Three isolated questions, each with a declared
generative model (not fitted):

A. LATENCY RESPONSE IDENTIFICATION.  Manipulation combos differ in the
   communication delay they experience; a per-combo outcome mean therefore
   mixes "combo quality" with "delay penalty".  Can a randomized latency
   probe identify the delay-response slope psi that a naive regression on
   endogenous delay cannot, and does that repair the ranking?

B. SEGMENTATION QUALITY.  Does event-anchored (IMU change-point) segmentation
   reduce regime contamination of the segment-level outcome, and hence the
   selection bias of the segment-level estimator, relative to fixed tick
   windows and relative to oracle boundaries?

C. POSE-AUDIT LOOP.  Can the IMU-vs-pose angular-velocity residual detect
   pose staleness/drift with controlled false alarms, and can that residual
   audit a mis-calibrated pose uncertainty so that grasp selection improves?

Outputs: exp/lcg_results.json
"""
import json
import math
import random
import statistics
import time

SEED = 20261208
OUT = "/home/runner/work/xuen/xuen/workspace/exp/lcg_results.json"


def gauss(rng, mu=0.0, sd=1.0):
    return rng.gauss(mu, sd)


def logistic(x):
    if x < -40.0:
        return 0.0
    if x > 40.0:
        return 1.0
    return 1.0 / (1.0 + math.exp(-x))


def weighted_mean(pairs):
    num = sum(w * x for w, x in pairs)
    den = sum(w for w, _ in pairs)
    if den == 0.0:
        return float("nan")
    return num / den


def demean_by_key(rows, key, field):
    groups = {}
    for r in rows:
        groups.setdefault(r[key], []).append(r[field])
    means = {k: sum(v) / len(v) for k, v in groups.items()}
    return [r[field] - means[r[key]] for r in rows]


def rankdata(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def pearson(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = math.sqrt(sum((x - ma) ** 2 for x in a))
    db = math.sqrt(sum((y - mb) ** 2 for y in b))
    if da == 0.0 or db == 0.0:
        return float("nan")
    return num / (da * db)


def spearman(a, b):
    return pearson(rankdata(a), rankdata(b))


def centered_err(est, truth):
    diffs = [e - t for e, t in zip(est, truth)]
    m = sum(diffs) / len(diffs)
    return [d - m for d in diffs]


def top1(est, truth):
    return int(max(range(len(est)), key=lambda i: est[i]) ==
               max(range(len(truth)), key=lambda i: truth[i]))


# --------------------------------------------------------------------------
# PART A -- latency response identification and ranking repair
# --------------------------------------------------------------------------
COMBOS = ["A", "B", "C", "D"]
V_TRUE = [0.70, 0.66, 0.62, 0.74]
DELTA_DELAY = [0.0, 5.0, 10.0, 25.0]
TASKS = [0, 1, 2, 3, 4, 5]
TASK_DIFF = [0, 0, 1, 1, 2, 2]
PSI_TRUE = 0.0016
TAU_REF = 25.0
PROBE_GRID = [0, 10, 20, 30, 40, 50]


def gen_rows(probe_frac, n_ep, rng, delay_shift=0.0):
    rows = []
    for k in TASKS:
        d = TASK_DIFF[k]
        raw = [1.0 + 0.2 * rng.random() for _ in COMBOS]
        tot = sum(raw)
        p = [0.95 * (r / tot) + 0.05 / len(COMBOS) for r in raw]
        for ci, combo in enumerate(COMBOS):
            for _ in range(n_ep):
                u = gauss(rng, 0.0, 0.5)
                z = rng.choice(PROBE_GRID) if rng.random() < probe_frac else 0.0
                tau = (15.0 + delay_shift + DELTA_DELAY[ci] + 10.0 * u + z
                       + gauss(rng, 0.0, 3.0))
                y = (V_TRUE[ci] - 0.04 * d - PSI_TRUE * (tau - TAU_REF)
                     - 0.05 * u + gauss(rng, 0.0, 0.03))
                rows.append({"task": k, "combo": ci, "tau": tau, "y": y,
                             "z": z, "p": p[ci]})
    return rows


def estimate(rows):
    y_task = demean_by_key(rows, "task", "y")
    tau_task = demean_by_key(rows, "task", "tau")
    for r, yt, tt in zip(rows, y_task, tau_task):
        r["yt"], r["tt"] = yt, tt

    alpha_hat = []
    delta_hat = []
    for ci in range(len(COMBOS)):
        sel = [r for r in rows if r["combo"] == ci]
        alpha_hat.append(weighted_mean([(1.0 / r["p"], r["yt"]) for r in sel]))
        delta_hat.append(sum(r["tau"] for r in sel) / len(sel) - TAU_REF)

    cell = [f'{r["task"]}_{r["combo"]}' for r in rows]
    for r, c in zip(rows, cell):
        r["cell"] = c
    y_cell = demean_by_key(rows, "cell", "yt")
    tau_cell = demean_by_key(rows, "cell", "tt")
    z_cell = demean_by_key(rows, "cell", "z")
    num_ols = sum(a * b for a, b in zip(y_cell, tau_cell))
    den_ols = sum(b * b for b in tau_cell)
    psi_ols = num_ols / den_ols if den_ols > 0 else float("nan")
    num_iv = sum(a * b for a, b in zip(y_cell, z_cell))
    den_iv = sum(a * b for a, b in zip(tau_cell, z_cell))
    psi_iv = num_iv / den_iv if den_iv > 0 else float("nan")
    num_fs = sum(a * b for a, b in zip(tau_cell, z_cell))
    den_fs = sum(b * b for b in z_cell)
    pi1 = num_fs / den_fs if den_fs > 0 else float("nan")
    resid = [t - (pi1 * z) for t, z in zip(tau_cell, z_cell)]
    var_z = sum(b * b for b in z_cell)
    f_stat = (pi1 ** 2 * var_z / len(rows)) / (sum(r * r for r in resid) /
                                                len(rows)) if den_fs > 0 else 0.0

    naive = list(alpha_hat)
    corrected_iv = [a + psi_iv * d for a, d in zip(alpha_hat, delta_hat)]
    corrected_ols = [a + psi_ols * d for a, d in zip(alpha_hat, delta_hat)]
    return {"alpha": alpha_hat, "delta": delta_hat, "psi_ols": psi_ols,
            "psi_iv": psi_iv, "first_stage": pi1, "f_stat": f_stat,
            "naive": naive, "corrected_iv": corrected_iv,
            "corrected_ols": corrected_ols}


def ranking_block(est, truth):
    return {"mae_centered": sum(abs(e) for e in centered_err(est, truth)) / len(truth),
            "spearman": spearman(est, truth), "top1": top1(est, truth)}


def tournament_phase(scores, n_ep, rng, truth=None):
    if truth is None:
        truth = scores
    q = {c: 0.0 for c in range(len(COMBOS))}
    pick = {c: 0 for c in range(len(COMBOS))}
    total = 0.0
    beta = 3.0
    for _ in range(n_ep):
        vals = [beta * truth[c] for c in range(len(COMBOS))]
        mx = max(vals)
        ex = [math.exp(v - mx) for v in vals]
        tot = sum(ex)
        pi = [0.95 * e / tot + 0.05 / len(COMBOS) for e in ex]
        r = rng.random()
        acc = 0.0
        ci = len(COMBOS) - 1
        for c in range(len(COMBOS)):
            acc += pi[c]
            if r <= acc:
                ci = c
                break
        pick[ci] += 1
        u = gauss(rng, 0.0, 0.5)
        tau = 15.0 + DELTA_DELAY[ci] + 10.0 * u + gauss(rng, 0.0, 3.0)
        y = (truth[ci] - 0.04 * TASK_DIFF[rng.randrange(len(TASKS))]
             - PSI_TRUE * (tau - TAU_REF) - 0.05 * u + gauss(rng, 0.0, 0.03))
        total += y
        q[ci] += 0.12 * (y - q[ci])
    return {"mean_outcome": total / n_ep,
            "pick_share": [pick[c] / n_ep for c in range(len(COMBOS))],
            "posterior": [q[c] for c in range(len(COMBOS))]}


def part_a():
    out = {"probe_sweep": [], "session_shift": {}, "downstream": {}}
    for frac in [0.0, 0.15, 0.30, 0.50]:
        rng = random.Random(SEED + 101)
        rows = gen_rows(frac, 150, rng)
        est = estimate(rows)
        blk = {"probe_frac": frac,
               "psi_true": PSI_TRUE,
               "psi_ols": est["psi_ols"],
               "psi_iv": est["psi_iv"],
               "psi_ols_rel_err": abs(est["psi_ols"] - PSI_TRUE) / PSI_TRUE,
               "psi_iv_rel_err": abs(est["psi_iv"] - PSI_TRUE) / PSI_TRUE,
               "first_stage": est["first_stage"],
               "f_stat": est["f_stat"],
               "delta_hat": est["delta"],
               "naive": ranking_block(est["naive"], V_TRUE),
               "corrected_iv": ranking_block(est["corrected_iv"], V_TRUE),
               "corrected_ols": ranking_block(est["corrected_ols"], V_TRUE)}
        out["probe_sweep"].append(blk)

    rng = random.Random(SEED + 202)
    rows_s0 = gen_rows(0.30, 200, rng, delay_shift=0.0)
    rows_s1 = gen_rows(0.30, 200, rng, delay_shift=25.0)
    e0 = estimate(rows_s0)
    e1 = estimate(rows_s1)
    shift = {"naive_max_abs_shift": max(abs(a - b) for a, b in
                                         zip(e0["naive"], e1["naive"])),
             "corrected_max_abs_shift": max(abs(a - b) for a, b in
                                            zip(e0["corrected_iv"],
                                                e1["corrected_iv"])),
             "expected_common_shift": PSI_TRUE * 25.0}
    out["session_shift"] = shift

    rng = random.Random(SEED + 303)
    rows = gen_rows(0.30, 200, rng)
    est = estimate(rows)
    out["downstream"] = {
        "oracle": tournament_phase(V_TRUE, 1200, random.Random(SEED + 404)),
        "naive": tournament_phase(est["naive"], 1200, random.Random(SEED + 405)),
        "corrected": tournament_phase(est["corrected_iv"], 1200,
                                      random.Random(SEED + 406)),
        "best_combo_index": max(range(len(V_TRUE)),
                                key=lambda i: V_TRUE[i])}
    return out


# --------------------------------------------------------------------------
# PART B -- segmentation quality (tick windows vs IMU change points vs oracle)
# --------------------------------------------------------------------------
REGIMES = 5
DIM = 4
NOISE = 0.25
QUALITY = [0.70, 0.66, 0.62, 0.74]
REG_EFFECT = [0.0, -0.05, 0.02, 0.0, -0.03]


def centers():
    cs = []
    for r in range(REGIMES):
        ang = 2.0 * math.pi * r / REGIMES
        cs.append([2.2 * math.cos(ang), 2.2 * math.sin(ang),
                   0.55 * math.cos(math.pi * r), 0.55 * math.sin(math.pi * r)])
    return cs


def cusum_stream(zs, kappa, h, min_len, refractory):
    alarms = []
    mu = list(zs[0]) if zs else [0.0] * DIM
    s = 0.0
    last = -10 ** 9
    for t, z in enumerate(zs):
        s = max(0.0, s + sum((z[d] - mu[d]) ** 2 for d in range(DIM)) - kappa)
        if s > h and (t - last) >= refractory and (t - alarms[-1] if alarms else 10 ** 9) >= min_len:
            alarms.append(t)
            mu = list(z)
            s = 0.0
            last = t
        else:
            mu = [0.99 * mu[d] + 0.01 * z[d] for d in range(DIM)]
    return alarms


def bernstein_h(var_per_tick, drift, target):
    h = 0.1
    for _ in range(200):
        denom = 2.0 * (var_per_tick + drift * h / 3.0)
        if denom <= 0:
            break
        if -h * h / denom <= math.log(target):
            return h
        h *= 1.05
    return h


def part_b():
    rng = random.Random(SEED + 501)
    cs = centers()
    eps = 0.15
    noisy_cs = [[c[d] + gauss(rng, 0.0, eps) for d in range(DIM)] for c in cs]
    dwell_total = [0] * REGIMES
    episodes = []
    n_ep, ep_len = 40, 1000
    for _ in range(n_ep):
        regimes = []
        t = 0
        r = rng.randrange(REGIMES)
        while t < ep_len:
            L = rng.randint(40, 160)
            regimes.append((r, t, min(t + L, ep_len)))
            dwell_total[r] += min(t + L, ep_len) - t
            t += L
            r = (r + 1) % REGIMES
        zs, ys, regs, picks, probs = [], [], [], [], []
        for (rr, a, b) in regimes:
            vals = [QUALITY[c] + REG_EFFECT[rr] for c in range(len(COMBOS))]
            mx = max(vals)
            ex = [math.exp(v - mx) for v in vals]
            tot = sum(ex)
            pi = [0.95 * e / tot + 0.05 / len(COMBOS) for e in ex]
            for t in range(a, b):
                z = [cs[rr][d] + gauss(rng, 0.0, NOISE) for d in range(DIM)]
                u = rng.random()
                acc = 0.0
                ci = len(COMBOS) - 1
                for c in range(len(COMBOS)):
                    acc += pi[c]
                    if u <= acc:
                        ci = c
                        break
                zs.append(z)
                ys.append(QUALITY[ci] + REG_EFFECT[rr] + gauss(rng, 0.0, 0.04))
                regs.append(rr)
                picks.append(ci)
                probs.append(pi[ci])
        episodes.append({"z": zs, "y": ys, "reg": regs, "pick": picks,
                         "p": probs, "bounds": [a for (_, a, _) in regimes]})
    P = [d / sum(dwell_total) for d in dwell_total]

    var_per_tick = DIM * NOISE ** 2
    kappa = var_per_tick + 0.10
    h = bernstein_h(var_per_tick, kappa, 1.0 / 60000.0)

    null_rng = random.Random(SEED + 502)
    null_alarms = 0
    block_ticks = 60000
    blocks = 30
    for _ in range(blocks):
        zs = [[gauss(null_rng, 0.0, NOISE) for _ in range(DIM)]
              for _ in range(block_ticks)]
        null_alarms += len(cusum_stream(zs, kappa, h, 5, 2))
    fa_per_hour = null_alarms / blocks * 6.0

    def segment(ep, bounds):
        segs = []
        cuts = sorted(set(bounds))
        for bi, b in enumerate(cuts):
            nxt = cuts[bi + 1] if bi + 1 < len(cuts) else len(ep["y"])
            t = b
            while t < nxt:
                c = ep["pick"][t]
                u = t
                while u < nxt and ep["pick"][u] == c:
                    u += 1
                segs.append({"t0": t, "t1": u, "combo": c})
                t = u
        return segs

    def estimate_from(segs_all):
        num = {c: 0.0 for c in range(len(COMBOS))}
        den = {c: 0.0 for c in range(len(COMBOS))}
        contam = 0
        nseg = 0
        for ep, segs in segs_all:
            for sg in segs:
                nseg += 1
                rr = set(ep["reg"][sg["t0"]:sg["t1"]])
                if len(rr) > 1:
                    contam += 1
                zs = ep["z"][sg["t0"]:sg["t1"]]
                zbar = [sum(z[d] for z in zs) / len(zs) for d in range(DIM)]
                rhat = min(range(REGIMES),
                           key=lambda r: sum((zbar[d] - noisy_cs[r][d]) ** 2
                                             for d in range(DIM)))
                pbar = sum(ep["p"][sg["t0"]:sg["t1"]]) / (sg["t1"] - sg["t0"])
                w = P[rhat] / pbar
                ybar = sum(ep["y"][sg["t0"]:sg["t1"]]) / (sg["t1"] - sg["t0"])
                num[sg["combo"]] += w * ybar
                den[sg["combo"]] += w
        est = [num[c] / den[c] if den[c] > 0 else float("nan")
               for c in range(len(COMBOS))]
        neff = [den[c] for c in range(len(COMBOS))]
        return est, contam / max(1, nseg), nseg, neff

    truth = [sum(P[r] * (QUALITY[c] + REG_EFFECT[r]) for r in range(REGIMES))
             for c in range(len(COMBOS))]

    tick_segs, ics_segs, orc_segs = [], [], []
    bnd_err_ics = []
    for ep in episodes:
        tick_segs.append((ep, segment(ep, list(range(0, len(ep["y"]), 5)))))
        alarms = cusum_stream(ep["z"], kappa, h, 5, 2)
        bounds = sorted(set([0] + [a + 1 for a in alarms] +
                            list(range(0, len(ep["y"]), 500))))
        ics_segs.append((ep, segment(ep, bounds)))
        orc_segs.append((ep, segment(ep, ep["bounds"])))
        true_b = set(ep["bounds"])
        for a in alarms:
            near = min(abs(a + 1 - b) for b in true_b)
            bnd_err_ics.append(near)

    res = {}
    for name, segs in [("tick_window", tick_segs), ("imu_change_point", ics_segs),
                       ("oracle", orc_segs)]:
        est, contam, nseg, neff = estimate_from(segs)
        res[name] = {"estimate": est, "contamination": contam, "n_segments": nseg,
                     "weight_mass": neff,
                     "mae_centered": sum(abs(e) for e in
                                         centered_err(est, truth)) / len(truth),
                     "spearman": spearman(est, truth),
                     "top1": top1(est, truth)}
    res["truth"] = truth
    res["cusum"] = {"kappa": kappa, "h": h, "null_fa_per_hour": fa_per_hour,
                    "null_blocks": blocks,
                    "boundary_error_ms_mean":
                        10.0 * sum(bnd_err_ics) / max(1, len(bnd_err_ics)),
                    "boundary_error_ms_p95":
                        10.0 * sorted(bnd_err_ics)[int(0.95 * (len(bnd_err_ics) - 1))]
                    if bnd_err_ics else None}
    return res


# --------------------------------------------------------------------------
# PART C -- IMU-vs-pose consistency monitor
# --------------------------------------------------------------------------
def part_c():
    dt = 0.01
    sigma_p = 0.001
    sigma_g = 0.01
    n = 60000

    def stream(fault, rng):
        ws = []
        freqs = [(0.7, 0.8), (1.3, 0.5), (0.23, 1.1)]
        for t in range(n):
            w = sum(a * math.sin(2 * math.pi * f * t * dt + ph)
                    for (f, a), ph in zip(freqs, [0.2, 1.1, 2.3]))
            ws.append(w)
        gyro, pose = [], []
        for t in range(n):
            g = ws[t] + gauss(rng, 0.0, sigma_g) + 0.002
            if fault["kind"] == "stale":
                wp = ws[max(0, t - fault["lag"])] + gauss(rng, 0.0, sigma_p / dt)
            elif fault["kind"] == "drift":
                wp = ws[t] + fault["rate"] * t * dt + gauss(rng, 0.0, sigma_p / dt)
            else:
                wp = ws[t] + gauss(rng, 0.0, sigma_p / dt)
            gyro.append(g)
            pose.append(wp)
        return [abs(p - g) for p, g in zip(pose, gyro)]

    def cusum_scalar(xs, delta, h, min_len=5):
        s = 0.0
        alarms = []
        last = -10 ** 9
        for t, x in enumerate(xs):
            s = max(0.0, s + x - delta)
            if s > h and (t - last) >= min_len:
                alarms.append(t)
                s = 0.0
                last = t
        return alarms

    rng = random.Random(SEED + 601)
    null = stream({"kind": "none"}, rng)
    null_sorted = sorted(null)
    delta = null_sorted[int(0.99 * (len(null) - 1))]
    ex = [x - delta for x in null if x > delta]
    var_ex = sum(e * e for e in ex) / max(1, len(ex))
    h = bernstein_h(var_ex, 0.0, 1.0 / 60000.0)

    fa_blocks = 60
    fa_alarms = 0
    for _ in range(fa_blocks):
        r2 = random.Random(SEED + 700 + _)
        seg = stream({"kind": "none"}, r2)[:60000]
        fa_alarms += len(cusum_scalar(seg, delta, h))
    fa_per_hour = fa_alarms / fa_blocks * 6.0

    out = {"delta_threshold": delta, "h": h, "null_fa_per_hour": fa_per_hour,
           "faults": {}}
    for kind, fault in [("stale_40ms", {"kind": "stale", "lag": 4}),
                        ("drift_0.02rads2", {"kind": "drift", "rate": 0.02}),
                        ("stale_10ms", {"kind": "stale", "lag": 1})]:
        r3 = random.Random(SEED + 800)
        r = stream(fault, r3)
        alarms = cusum_scalar(r, delta, h)
        out["faults"][kind] = {"n_alarms": len(alarms),
                               "first_alarm_ms": (alarms[0] * 10.0) if alarms else None,
                               "alarms_per_min": len(alarms) / (n * dt / 60.0)}
    return out


# --------------------------------------------------------------------------
# PART D -- grasp selection under pose uncertainty, audited by IMU
# --------------------------------------------------------------------------
def part_d():
    rng = random.Random(SEED + 901)
    tol = [0.045, 0.040, 0.033, 0.028]
    s_scale = 0.008
    k_link = 20.0
    lam = 0.5
    dt = 0.01
    sigma_g = 0.01

    def fail_prob(combo, sigma_pos, n=4000, r=None):
        rr = r or random.Random(SEED + 1000 + combo * 17 + int(sigma_pos * 1e6))
        fails = 0
        for _ in range(n):
            e = math.sqrt(sum(rr.gauss(0.0, sigma_pos) ** 2 for _ in range(3)))
            if logistic(4.0 * (tol[combo] - e) / s_scale) < rr.random():
                fails += 1
        return fails / n

    def ipcm_sigma_pos(r=None):
        rr = r or random.Random(SEED + 1100)
        w = [sum(a * math.sin(2 * math.pi * f * i * dt + ph)
                 for (f, a), ph in zip([(0.7, 0.8), (1.3, 0.5)], [0.2, 1.1]))
             for i in range(2000)]
        acc = 0.0
        for i in range(1, len(w)):
            gyro = w[i] + rr.gauss(0.0, sigma_g)
            pose = w[i] + rr.gauss(0.0, 0.001 / dt)
            acc += (pose - gyro) ** 2
        mean_r2 = acc / (len(w) - 1)
        sigma_p = dt * math.sqrt(max(0.0, (mean_r2 - 2 * sigma_g ** 2) / 2.0))
        return k_link * sigma_p

    def run_policy(scores, sigma_true, n=6000, r=None):
        rr = r or random.Random(SEED + 1200)
        succ = 0
        picks = [0] * len(COMBOS)
        for _ in range(n):
            vals = [4.0 * s for s in scores]
            mx = max(vals)
            ex = [math.exp(v - mx) for v in vals]
            tot = sum(ex)
            pi = [0.9 * e / tot + 0.1 / len(COMBOS) for e in ex]
            u = rr.random()
            acc = 0.0
            ci = len(COMBOS) - 1
            for c in range(len(COMBOS)):
                acc += pi[c]
                if u <= acc:
                    ci = c
                    break
            picks[ci] += 1
            e = math.sqrt(sum(rr.gauss(0.0, sigma_true) ** 2 for _ in range(3)))
            if rr.random() < logistic(4.0 * (tol[ci] - e) / s_scale):
                succ += 1
        return {"success": succ / n, "pick_share": [p / n for p in picks]}

    sigma_imu = ipcm_sigma_pos()
    out = {"sigma_imu_estimate_pos": sigma_imu, "k_link": k_link,
           "tolerance": tol, "lambda": lam, "conditions": {}}
    for sig_true in [0.010, 0.040]:
        for kappa in [1.0, 0.5, 1.5]:
            sig_rep = kappa * sig_true
            ell_rep = [fail_prob(c, sig_rep) for c in range(len(COMBOS))]
            ell_imu = [fail_prob(c, sigma_imu) for c in range(len(COMBOS))]
            base = list(QUALITY)
            gpe_rep = [base[c] - lam * ell_rep[c] for c in range(len(COMBOS))]
            gpe_imu = [base[c] - lam * ell_imu[c] for c in range(len(COMBOS))]
            key = f"sigma_true_{sig_true}_kappa_{kappa}"
            out["conditions"][key] = {
                "sigma_reported": sig_rep,
                "ell_reported": ell_rep,
                "ell_imu": ell_imu,
                "no_coupling": run_policy(base, sig_true,
                                          r=random.Random(SEED + 1300)),
                "gpe_reported": run_policy(gpe_rep, sig_true,
                                          r=random.Random(SEED + 1301)),
                "gpe_imu_corrected": run_policy(gpe_imu, sig_true,
                                                r=random.Random(SEED + 1302)),
                "oracle_coupling": run_policy(
                    [base[c] - lam * fail_prob(c, sig_true) for c in range(len(COMBOS))],
                    sig_true, r=random.Random(SEED + 1303))}
    return out


def main():
    t0 = time.time()
    res = {"seed": SEED,
           "note": "Synthetic mechanism checks only. NOT benchmark evidence.",
           "part_a_latency_identification": part_a(),
           "part_b_segmentation": part_b(),
           "part_c_pose_audit": part_c(),
           "part_d_grasp_coupling": part_d(),
           "runtime_sec": None}
    res["runtime_sec"] = round(time.time() - t0, 1)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print("runtime_sec", res["runtime_sec"])
    print(json.dumps(res["part_a_latency_identification"], indent=1)[:2500])
    print(json.dumps(res["part_b_segmentation"], indent=1)[:2500])
    print(json.dumps(res["part_c_pose_audit"], indent=1)[:1500])
    print(json.dumps(res["part_d_grasp_coupling"], indent=1)[:2000])


if __name__ == "__main__":
    main()
