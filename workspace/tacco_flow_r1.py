#!/usr/bin/env python3
"""TacCo-Flow (Round 1): tactile-grounded contact-grammar + cooperative control.

Pure-stdlib deterministic simulation for the five incremental modules built on
DFV-R: (A) contact grammar Viterbi decoding, (B) active tactile probing in
depth blind spots, (C) human-robot adaptive shared control with safety veto,
(D) dual-arm cooperative transport consensus, (E) multi-rate event-triggered
replanning.  Run: python3 tacco_flow_r1.py --mode all
"""
import argparse
import math
import random

SEED = 20261230

# --------------------------------------------------------------------------
# Part A: tactile contact grammar
# --------------------------------------------------------------------------
STATES = ["free", "contact", "incipient_slip", "gross_slip", "impact"]
NS = len(STATES)
ALLOWED = [
    {0, 1, 4},
    {0, 1, 2, 4},
    {0, 1, 2, 3},
    {0, 1, 2, 3},
    {0, 1, 2},
]
# P(observation y | true state z)
EMIT = [
    [0.85, 0.10, 0.02, 0.00, 0.03],
    [0.10, 0.75, 0.12, 0.00, 0.03],
    [0.05, 0.15, 0.68, 0.12, 0.00],
    [0.06, 0.00, 0.18, 0.72, 0.04],
    [0.08, 0.15, 0.07, 0.00, 0.70],
]


def build_transition():
    T = []
    for i in range(NS):
        allowed = sorted(ALLOWED[i])
        row = [0.0] * NS
        others = [j for j in allowed if j != i]
        has_self = i in ALLOWED[i]
        if has_self:
            stay = 0.58
            row[i] = stay
            for j in others:
                row[j] = (1.0 - stay) / len(others)
        else:
            for j in others:
                row[j] = 1.0 / len(others)
        T.append(row)
    return T


TRANS = build_transition()


def viterbi_decode(y, init, emit, trans):
    T = len(y)
    log_init = [math.log(max(init[s], 1e-12)) for s in range(NS)]
    log_emit = [[math.log(max(emit[s][o], 1e-12)) for o in range(NS)]
                for s in range(NS)]
    log_trans = [[math.log(max(trans[a][b], 1e-12)) for b in range(NS)]
                 for a in range(NS)]
    dp = [[-1e18] * NS for _ in range(T)]
    back = [[0] * NS for _ in range(T)]
    for s in range(NS):
        dp[0][s] = log_init[s] + log_emit[s][y[0]]
    for t in range(1, T):
        for b in range(NS):
            best, arg = -1e18, 0
            for a in range(NS):
                if trans[a][b] <= 0.0:
                    continue
                v = dp[t - 1][a] + log_trans[a][b]
                if v > best:
                    best, arg = v, a
            dp[t][b] = best + log_emit[b][y[t]]
            back[t][b] = arg
    last = max(range(NS), key=lambda s: dp[T - 1][s])
    path = [last]
    for t in range(T - 1, 0, -1):
        path.append(back[t][path[-1]])
    path.reverse()
    return path


def part_a(n_seq=2000, seq_len=8):
    rng = random.Random(SEED + 11)
    init = [0.2] * NS
    n_frames = n_seq * seq_len
    n_trans = n_seq * (seq_len - 1)
    raw_correct = gram_correct = 0
    raw_illegal_tr = gram_illegal_tr = 0
    raw_legal_seq = gram_legal_seq = 0
    for _ in range(n_seq):
        z = [rng.randrange(NS)]
        for _t in range(1, seq_len):
            row = TRANS[z[-1]]
            r, acc = rng.random(), 0.0
            nxt = z[-1]
            for s, p in enumerate(row):
                acc += p
                if r <= acc:
                    nxt = s
                    break
            z.append(nxt)
        y = []
        for t in range(seq_len):
            r, acc, obs = rng.random(), 0.0, 0
            for s, p in enumerate(EMIT[z[t]]):
                acc += p
                if r <= acc:
                    obs = s
                    break
            y.append(obs)
        raw = y
        gram = viterbi_decode(y, init, EMIT, TRANS)
        raw_legal = all(raw[t] in ALLOWED[raw[t - 1]]
                        for t in range(1, seq_len))
        gram_legal = all(gram[t] in ALLOWED[gram[t - 1]]
                         for t in range(1, seq_len))
        raw_legal_seq += int(raw_legal)
        gram_legal_seq += int(gram_legal)
        for t in range(seq_len):
            raw_correct += int(raw[t] == z[t])
            gram_correct += int(gram[t] == z[t])
        for t in range(1, seq_len):
            raw_illegal_tr += int(raw[t] not in ALLOWED[raw[t - 1]])
            gram_illegal_tr += int(gram[t] not in ALLOWED[gram[t - 1]])
    return {
        "raw_legal_seq": raw_legal_seq / n_seq,
        "gram_legal_seq": gram_legal_seq / n_seq,
        "raw_illegal_tr": raw_illegal_tr / n_trans,
        "gram_illegal_tr": gram_illegal_tr / n_trans,
        "raw_acc": raw_correct / n_frames,
        "gram_acc": gram_correct / n_frames,
    }


# --------------------------------------------------------------------------
# Part B: active tactile probing in depth blind spots
# --------------------------------------------------------------------------
GRID = 12
LCELL = GRID * GRID
ZONE = 4
P_DET = 0.9
P_FA = 0.05


def _entropy(b):
    return -sum(p * math.log(p) for p in b if p > 1e-15)


def _base_logsum(b, c):
    """sum_j b_j c log(b_j c) for c constant."""
    s = 0.0
    for p in b:
        if p > 1e-15:
            q = p * c
            s += q * math.log(q)
    return s


def _post_entropy_given_query(b, i, hit_l, miss_l, base_sum, cur_sum):
    """Entropy of posterior after querying cell i with observation likelihood.

    For target==i use hit_l, else miss_l. base_sum is sum_j b_j*c*log(b_j*c)
    with c=miss_l; cur_sum is the same sum over nonzero b for adjustment.
    """
    bi = b[i]
    c = miss_l
    S_base = c * (1.0 - bi)
    # base_sum computed with c already includes all j; adjust i
    if bi > 1e-15:
        term_old = bi * c * math.log(bi * c)
        term_new = bi * hit_l * math.log(bi * hit_l)
    else:
        term_old = 0.0
        term_new = 0.0
    num = base_sum - term_old + term_new
    S = S_base + bi * hit_l
    if S <= 1e-15:
        return 0.0
    return math.log(S) - num / S


def _best_probe(b, exclude):
    bsum05 = _base_logsum(b, P_FA)
    bsum95 = _base_logsum(b, 1.0 - P_FA)
    best_i, best_ei = -1, 1e18
    for i in range(LCELL):
        if i in exclude or b[i] <= 1e-15:
            continue
        p1 = P_DET * b[i] + P_FA * (1.0 - b[i])
        h1 = _post_entropy_given_query(b, i, P_DET, P_FA, bsum05, None)
        h0 = _post_entropy_given_query(b, i, 1.0 - P_DET, 1.0 - P_FA,
                                       bsum95, None)
        ei = p1 * h1 + (1.0 - p1) * h0
        if ei < best_ei - 1e-12:
            best_ei, best_i = ei, i
    return best_i


def _update(b, i, detected):
    if detected:
        li, lj = P_DET, P_FA
    else:
        li, lj = 1.0 - P_DET, 1.0 - P_FA
    nb = [0.0] * LCELL
    for j, p in enumerate(b):
        if p <= 1e-15:
            continue
        nb[j] = p * (li if j == i else lj)
    s = sum(nb)
    return [v / s for v in nb]


def _make_scene(rng):
    visible = rng.random() > 0.40
    if visible:
        target = (rng.randrange(GRID), rng.randrange(GRID))
        mx = target[0] + rng.gauss(0, 0.55)
        my = target[1] + rng.gauss(0, 0.55)
        b = []
        for y in range(GRID):
            for x in range(GRID):
                d2 = (x - mx) ** 2 + (y - my) ** 2
                b.append(math.exp(-d2 / (2 * 0.55 ** 2)) + 1e-6)
        s = sum(b)
        b = [v / s for v in b]
    else:
        zx = rng.randrange(GRID - ZONE + 1)
        zy = rng.randrange(GRID - ZONE + 1)
        target = (zx + rng.randrange(ZONE), zy + rng.randrange(ZONE))
        b = [0.0] * LCELL
        for y in range(zy, zy + ZONE):
            for x in range(zx, zx + ZONE):
                b[y * GRID + x] = 1.0 / (ZONE * ZONE)
    return target[1] * GRID + target[0], visible, b


def part_b(n_ep=300):
    rng = random.Random(SEED + 23)
    configs = ["depth_only", "random_k4", "active_k4", "active_gated"]
    stats = {c: dict(total=0.0, blind=0.0, blind_n=0, probes=0.0)
             for c in configs}
    for _ in range(n_ep):
        tgt, visible, prior = _make_scene(rng)
        # shared observation noise for each probe cell per episode
        query_r = rng.random()

        def run(cfg):
            b = prior[:]
            probes = 0
            if cfg == "depth_only":
                pass
            else:
                kmax = 4 if cfg != "active_gated" else 6
                exclude = set()
                rnd = random.Random(SEED + 23 + tgt * 7 + int(cfg == "random_k4"))
                while probes < kmax:
                    if cfg == "random_k4":
                        cands = [i for i in range(LCELL) if i not in exclude]
                        idx = cands[rnd.randrange(len(cands))]
                    else:
                        idx = _best_probe(b, exclude)
                        if idx < 0:
                            break
                    if cfg == "active_gated" and max(b) >= 0.75:
                        break
                    # correlated deterministic sensor draw per (episode, query)
                    r = (query_r + 0.137 * len(exclude) + 0.061 * idx) % 1.0
                    if idx == tgt:
                        det = r < P_DET
                    else:
                        det = r < P_FA
                    b = _update(b, idx, det)
                    exclude.add(idx)
                    probes += 1
            commit = max(range(LCELL), key=lambda i: b[i])
            return int(commit == tgt), probes

        for cfg in configs:
            ok, pr = run(cfg)
            stats[cfg]["total"] += ok
            stats[cfg]["probes"] += pr
            if not visible:
                stats[cfg]["blind"] += ok
                stats[cfg]["blind_n"] += 1
    out = {}
    for cfg in configs:
        s = stats[cfg]
        out[cfg] = {
            "acc": s["total"] / n_ep,
            "blind_acc": s["blind"] / max(1, s["blind_n"]),
            "probes": s["probes"] / n_ep,
        }
    out["_n_ep"] = n_ep
    out["_blind_n"] = stats["depth_only"]["blind_n"]
    return out


# --------------------------------------------------------------------------
# Part C: human-robot shared control with adaptive arbitration
# --------------------------------------------------------------------------
def _clip_vec(vx, vy, vmax):
    n = math.hypot(vx, vy)
    if n > vmax:
        return vx * vmax / n, vy * vmax / n
    return vx, vy


def part_c(n_ep=120):
    rng = random.Random(SEED + 37)
    goal = (5.0, 0.0)
    dt = 0.1
    steps = 80
    vmax = 1.6
    sig_a0, sig_a_inf, decay = 0.38, 0.12, 18.0
    configs = ["human", "autonomy", "fixed05", "adaptive", "tacco_shared"]
    noise_levels = [0.15, 0.45, 0.85]
    res = {}
    for sig_h in noise_levels:
        agg = {c: dict(succ=0, rms=0.0, final=0.0, viol=0, jerk=0.0,
                       alpha=0.0, maxy=0.0, veto=0) for c in configs}
        for _ in range(n_ep):
            hnoise = [(rng.gauss(0, 1), rng.gauss(0, 1))
                      for _ in range(steps)]
            anoise = [(rng.gauss(0, 1), rng.gauss(0, 1))
                      for _ in range(steps)]
            # episode-level human lateral bias grows with operator noise
            hbias_y = rng.gauss(0, 0.8) * max(0.0, sig_h - 0.15) * 8.0
            imp_t = 28 + rng.randrange(10)
            imp_sign = 1 if rng.random() < 0.5 else -1
            for cfg in configs:
                x, y = 0.0, 0.0
                px, py = 0.0, 0.0
                eh = 0.25
                ea = 0.30
                alpha_sum = 0.0
                jerk_sum = 0.0
                rms = 0.0
                viol = 0
                maxy = 0.0
                n_veto = 0
                for t in range(steps):
                    sx = goal[0] - x
                    sy = goal[1] - y
                    d = math.hypot(sx, sy)
                    if d < 1e-6:
                        ux, uy = 0.0, 0.0
                    else:
                        s = min(1.0, d / dt)
                        ux, uy = sx / d * s, sy / d * s
                    ux, uy = _clip_vec(ux, uy, vmax)
                    # human command (noisy + lateral bias, no wall knowledge)
                    hx = ux + sig_h * hnoise[t][0]
                    hy = uy + sig_h * hnoise[t][1] + hbias_y
                    if imp_t <= t < imp_t + 3:
                        hy += imp_sign * 6.0
                    hx, hy = _clip_vec(hx, hy, vmax)
                    # autonomy command (decaying noise + wall repulsion)
                    sig_a = sig_a_inf + (sig_a0 - sig_a_inf) * math.exp(-t / decay)
                    ax = ux + sig_a * anoise[t][0]
                    ay = uy + sig_a * anoise[t][1] - 0.5 * y
                    ax, ay = _clip_vec(ax, ay, vmax)
                    dh = math.hypot(hx - ux, hy - uy)
                    da = math.hypot(ax - ux, ay - uy)
                    eh = 0.85 * eh + 0.15 * dh
                    ea = 0.85 * ea + 0.15 * da
                    risk = max(0.0, abs(y) - 0.25) / 0.4
                    if cfg == "human":
                        al = 0.0
                    elif cfg == "autonomy":
                        al = 1.0
                    elif cfg == "fixed05":
                        al = 0.5
                    else:
                        al = eh / (eh + ea + 1e-6)
                        if cfg == "adaptive":
                            al = min(1.0, max(0.0, al))
                        else:  # tacco_shared: adaptive + safety veto
                            al = min(1.0, max(0.0, al))
                            if risk > 0.25:
                                al = 1.0
                                n_veto += 1
                                ax = ux
                                ay = uy - 3.0 * y
                                ax, ay = _clip_vec(ax, ay, vmax)
                    alpha_sum += al
                    ux_c = (1 - al) * hx + al * ax
                    uy_c = (1 - al) * hy + al * ay
                    ux_c, uy_c = _clip_vec(ux_c, uy_c, vmax)
                    xnew = x + dt * ux_c
                    ynew = y + dt * uy_c
                    if abs(ynew) > 0.9:
                        viol += 1
                    if abs(ynew) > 2.5:
                        ynew = math.copysign(2.5, ynew)
                    if xnew < -1.0:
                        xnew = -1.0
                    if xnew > 8.0:
                        xnew = 8.0
                    jerk_sum += math.hypot(ux_c - px, uy_c - py)
                    px, py = ux_c, uy_c
                    x, y = xnew, ynew
                    maxy = max(maxy, abs(y))
                    if t >= 40:
                        rms += (x - goal[0]) ** 2 + (y - goal[1]) ** 2
                ferr = math.hypot(x - goal[0], y - goal[1])
                agg[cfg]["succ"] += int(ferr < 0.5 and viol == 0)
                agg[cfg]["rms"] += math.sqrt(rms / (steps - 40))
                agg[cfg]["final"] += ferr
                agg[cfg]["viol"] += viol
                agg[cfg]["jerk"] += jerk_sum
                agg[cfg]["alpha"] += alpha_sum / steps
                agg[cfg]["maxy"] += maxy
                agg[cfg]["veto"] += n_veto
        for c in configs:
            agg[c]["succ"] /= n_ep
            agg[c]["rms"] /= n_ep
            agg[c]["final"] /= n_ep
            agg[c]["viol"] /= n_ep
            agg[c]["jerk"] /= n_ep
            agg[c]["alpha"] /= n_ep
            agg[c]["maxy"] /= n_ep
            agg[c]["veto"] /= n_ep
        res[sig_h] = agg
    return res


# --------------------------------------------------------------------------
# Part D: dual-arm cooperative transport
# --------------------------------------------------------------------------
def part_d(n_ep=100):
    rng = random.Random(SEED + 41)
    L = 1.0
    goal = (4.0, 1.0)
    dt = 0.1
    steps = 100
    vmax = 1.4
    a1 = [-L / 2, 0.0]
    a2 = [L / 2, 0.0]
    delta = (a2[0] - a1[0], a2[1] - a1[1])
    configs = ["independent", "leader_follower", "consensus_only",
               "tacco_coop"]
    agg = {c: dict(succ=0, lenerr=0.0, mid=0.0, effort=0.0, stress=0.0)
           for c in configs}
    for _ in range(n_ep):
        p1 = [a1[0], a1[1]]
        p2 = [a2[0], a2[1]]
        ep_seed = rng.randrange(10 ** 9)
        for cfg in configs:
            r = random.Random(ep_seed)
            q1 = [a1[0], a1[1]]
            q2 = [a2[0], a2[1]]
            last_seen1 = q1[:]
            last_seen2 = q2[:]
            effort = 0.0
            stress = 0.0
            for t in range(steps):
                # communication: packet loss 10%, 1-step stale otherwise
                if r.random() > 0.10:
                    last_seen1 = q1[:]
                    last_seen2 = q2[:]
                c = [(q1[0] + q2[0]) / 2, (q1[1] + q2[1]) / 2]
                c_obs = [(last_seen1[0] + last_seen2[0]) / 2,
                         (last_seen1[1] + last_seen2[1]) / 2]
                # nominal midpoint flow toward goal
                gx, gy = goal[0] - c_obs[0], goal[1] - c_obs[1]
                gd = math.hypot(gx, gy)
                if gd > 1e-6:
                    sp = min(vmax, gd / dt)
                    vmx, vmy = gx / gd * sp, gy / gd * sp
                else:
                    vmx, vmy = 0.0, 0.0
                if cfg == "independent":
                    for qi, out in ((q1, 0), (q2, 1)):
                        ddx, ddy = goal[0] - qi[0], goal[1] - qi[1]
                        dn = math.hypot(ddx, ddy)
                        if dn > 1e-6:
                            sp = min(vmax, dn / dt)
                            vx, vy = ddx / dn * sp, ddy / dn * sp
                        else:
                            vx, vy = 0.0, 0.0
                        if out == 0:
                            u1x, u1y = vx, vy
                        else:
                            u2x, u2y = vx, vy
                elif cfg == "leader_follower":
                    d1x = goal[0] + a1[0] - q1[0]
                    d1y = goal[1] + a1[1] - q1[1]
                    n1 = math.hypot(d1x, d1y)
                    if n1 > 1e-6:
                        s1 = min(vmax, n1 / dt)
                        u1x, u1y = d1x / n1 * s1, d1y / n1 * s1
                    else:
                        u1x, u1y = 0.0, 0.0
                    tgt2x = last_seen1[0] + delta[0]
                    tgt2y = last_seen1[1] + delta[1]
                    d2x, d2y = tgt2x - q2[0], tgt2y - q2[1]
                    n2 = math.hypot(d2x, d2y)
                    if n2 > 1e-6:
                        s2 = min(vmax, n2 / dt)
                        u2x, u2y = d2x / n2 * s2, d2y / n2 * s2
                    else:
                        u2x, u2y = 0.0, 0.0
                elif cfg == "consensus_only":
                    # attraction without formation offsets -> collapse
                    u1x = vmx + 1.2 * (last_seen2[0] - q1[0])
                    u1y = vmy + 1.2 * (last_seen2[1] - q1[1])
                    u2x = vmx + 1.2 * (last_seen1[0] - q2[0])
                    u2y = vmy + 1.2 * (last_seen1[1] - q2[1])
                    u1x, u1y = _clip_vec(u1x, u1y, vmax)
                    u2x, u2y = _clip_vec(u2x, u2y, vmax)
                else:  # tacco_coop: formation consensus + force/admittance limit
                    # desired relative vector p2-p1 = delta
                    e1x = (last_seen2[0] - q1[0]) - delta[0]
                    e1y = (last_seen2[1] - q1[1]) - delta[1]
                    e2x = (last_seen1[0] - q2[0]) + delta[0]
                    e2y = (last_seen1[1] - q2[1]) + delta[1]
                    u1x = vmx + 1.6 * e1x
                    u1y = vmy + 1.6 * e1y
                    u2x = vmx + 1.6 * e2x
                    u2y = vmy + 1.6 * e2y
                    # admittance: clip internal-force-induced component
                    sep = math.hypot(q2[0] - q1[0], q2[1] - q1[1])
                    over = max(0.0, abs(sep - L) - 0.08)
                    if over > 0:
                        u1x -= 0.8 * over * (q2[0] - q1[0]) / max(sep, 1e-6)
                        u1y -= 0.8 * over * (q2[1] - q1[1]) / max(sep, 1e-6)
                        u2x += 0.8 * over * (q2[0] - q1[0]) / max(sep, 1e-6)
                        u2y += 0.8 * over * (q2[1] - q1[1]) / max(sep, 1e-6)
                    u1x, u1y = _clip_vec(u1x, u1y, vmax)
                    u2x, u2y = _clip_vec(u2x, u2y, vmax)
                # actuator noise shared per config via deterministic r
                n1x, n1y = r.gauss(0, 0.06), r.gauss(0, 0.06)
                n2x, n2y = r.gauss(0, 0.06), r.gauss(0, 0.06)
                q1[0] += dt * (u1x + n1x)
                q1[1] += dt * (u1y + n1y)
                q2[0] += dt * (u2x + n2x)
                q2[1] += dt * (u2y + n2y)
                effort += math.hypot(u1x, u1y) + math.hypot(u2x, u2y)
                sep = math.hypot(q2[0] - q1[0], q2[1] - q1[1])
                stress = max(stress, abs(sep - L))
            mid = [((q1[0] + q2[0]) / 2 - goal[0]),
                   ((q1[1] + q2[1]) / 2 - goal[1])]
            mid_err = math.hypot(mid[0], mid[1])
            sep = math.hypot(q2[0] - q1[0], q2[1] - q1[1])
            len_err = abs(sep - L)
            ok = int(mid_err < 0.25 and len_err < 0.15)
            agg[cfg]["succ"] += ok
            agg[cfg]["lenerr"] += len_err
            agg[cfg]["mid"] += mid_err
            agg[cfg]["effort"] += effort / steps
            agg[cfg]["stress"] += stress
    for c in configs:
        for k in agg[c]:
            agg[c][k] /= n_ep
    return agg


# --------------------------------------------------------------------------
# Part E: multi-rate event-triggered replanning
# --------------------------------------------------------------------------
def part_e(n_ep=200):
    rng = random.Random(SEED + 53)
    duration = 1000
    decay = 0.95
    thresh = 0.1
    dfv_rec, tac_rec = [], []
    tac_calls = 0
    dfv_calls = 0
    for _ in range(n_ep):
        ev_times = []
        t = 120
        while t < duration - 100:
            ev_times.append(int(t + rng.randint(-40, 40)))
            t += 300
        # DFV-R: periodic 30Hz replan, 14ms inference
        E = 0.0
        events = sorted(ev_times)
        ei = 0
        recover_at = {}
        pending = False
        apply_at = None
        for ms in range(duration):
            E *= decay
            if ei < len(events) and ms >= events[ei]:
                E += 1.0
                # next vision tick boundary
                tick = ((ms + 32) // 33) * 33
                apply_at = tick + 14
                recover_at[ei] = ms
                ei += 1
            if apply_at is not None and ms >= apply_at:
                E *= 0.05
                apply_at = None
            for k, t0 in list(recover_at.items()):
                if ms > t0 and E < thresh:
                    dfv_rec.append(ms - t0)
                    del recover_at[k]
        dfv_calls += 30
        # TacCo: 1kHz tactile reflex (detect 0-1ms, correct +2ms), async flow
        E = 0.0
        ei = 0
        recover_at = {}
        pending_corr = []
        last_call = -1000
        for ms in range(duration):
            E *= decay
            if ei < len(events) and ms >= events[ei]:
                E += 1.0
                det = rng.randint(0, 1)
                pending_corr.append(ms + det + 2)
                if ms - last_call >= 100:
                    last_call = ms
                    tac_calls += 1
                recover_at[ei] = ms
                ei += 1
            if any(c == ms for c in pending_corr):
                E *= 0.05
            pending_corr = [c for c in pending_corr if c > ms]
            for k, t0 in list(recover_at.items()):
                if ms > t0 and E < thresh:
                    tac_rec.append(ms - t0)
                    del recover_at[k]
    def stats(a):
        a = sorted(a)
        return (sum(a) / len(a), a[int(0.95 * (len(a) - 1))])
    dmean, dp95 = stats(dfv_rec)
    tmean, tp95 = stats(tac_rec)
    return {
        "dfv_mean": dmean, "dfv_p95": dp95,
        "tac_mean": tmean, "tac_p95": tp95,
        "dfv_calls": dfv_calls / n_ep,
        "tac_calls": tac_calls / n_ep,
        "ratio": dmean / tmean,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all")
    args = ap.parse_args()
    print("=" * 78)
    print("TacCo-Flow (Round 1): 触觉语法 + 主动探测 + 协同控制 确定性合成基准")
    print("=" * 78)
    if args.mode in ("all", "a"):
        r = part_a()
        print("\n[Part A] 接触语法 Viterbi 解码 (2000 序列 x 8 帧)")
        print(f"{'解码方式':<12}{'合法完成率':>10}{'序列违规率':>11}"
              f"{'转移违规率':>11}{'逐帧准确率':>11}")
        print(f"{'无语法约束':<12}{r['raw_legal_seq']:>10.4f}"
              f"{(1-r['raw_legal_seq']):>11.4f}"
              f"{r['raw_illegal_tr']:>11.4f}{r['raw_acc']:>11.4f}")
        print(f"{'语法约束解码':<12}{r['gram_legal_seq']:>10.4f}"
              f"{(1-r['gram_legal_seq']):>11.4f}"
              f"{r['gram_illegal_tr']:>11.4f}{r['gram_acc']:>11.4f}")
    if args.mode in ("all", "b"):
        r = part_b()
        print(f"\n[Part B] 深度盲区主动触觉探测 (300 场景, 盲区={r['_blind_n']})")
        names = {"depth_only": "B1 DFV-R (仅深度)",
                 "random_k4": "B2 随机触觉 K=4",
                 "active_k4": "B3 主动触觉 K=4",
                 "active_gated": "B4 TacCo 主动+门控"}
        print(f"{'配置':<22}{'总成功率':>9}{'盲区成功率':>11}{'平均探测':>9}")
        for c in ["depth_only", "random_k4", "active_k4", "active_gated"]:
            s = r[c]
            print(f"{names[c]:<22}{s['acc']:>9.4f}{s['blind_acc']:>11.4f}"
                  f"{s['probes']:>9.2f}")
    if args.mode in ("all", "c"):
        r = part_c()
        print("\n[Part C] 人-机共享控制仲裁 (120 回合 x 80 步)")
        print(f"{'人类噪声':<7}{'配置':<14}{'成功率':>7}{'终态误差':>8}"
              f"{'RMS误差':>8}{'越界率':>7}{'峰值|y|':>8}"
              f"{'控制抖动':>8}{'α均值':>7}{'否决/回':>7}")
        for sig in [0.15, 0.45, 0.85]:
            for c in ["human", "autonomy", "fixed05", "adaptive",
                      "tacco_shared"]:
                s = r[sig][c]
                print(f"{sig:<7.2f}{c:<14}{s['succ']:>7.3f}"
                      f"{s['final']:>8.3f}{s['rms']:>8.3f}{s['viol']:>7.2f}"
                      f"{s['maxy']:>8.3f}{s['jerk']:>8.2f}"
                      f"{s['alpha']:>7.2f}{s['veto']:>7.2f}")
    if args.mode in ("all", "d"):
        r = part_d()
        print("\n[Part D] 双臂协同搬运 (100 回合 x 100 步, 10% 丢包)")
        print(f"{'配置':<18}{'成功率':>8}{'长度误差':>9}{'中点误差':>9}"
              f"{'平均控制力':>11}{'峰值形变':>9}")
        names = {"independent": "独立控制", "leader_follower": "领航-跟随",
                 "consensus_only": "仅共识(无编队)", "tacco_coop": "TacCo 编队共识"}
        for c in ["independent", "leader_follower", "consensus_only",
                  "tacco_coop"]:
            s = r[c]
            print(f"{names[c]:<18}{s['succ']:>8.3f}{s['lenerr']:>9.3f}"
                  f"{s['mid']:>9.3f}{s['effort']:>11.3f}"
                  f"{s['stress']:>9.3f}")
    if args.mode in ("all", "e"):
        r = part_e()
        print("\n[Part E] 多速率事件触发重规划 (200 回合, 1000ms)")
        print(f"{'方案':<14}{'平均响应ms':>11}{'P95响应ms':>10}"
              f"{'流调用/秒':>10}{'滑动恢复倍数':>12}")
        print(f"{'DFV-R 周期':<14}{r['dfv_mean']:>11.2f}"
              f"{r['dfv_p95']:>10.1f}{r['dfv_calls']:>10.1f}{1.0:>12.2f}")
        print(f"{'TacCo 事件':<14}{r['tac_mean']:>11.2f}"
              f"{r['tac_p95']:>10.1f}{r['tac_calls']:>10.1f}"
              f"{r['ratio']:>12.2f}x")
    print("\n结论: 触觉语法消除非法状态跳变；主动探测大幅提升深度盲区成功率；"
          "自适应仲裁与安全否决在高人类噪声下保持稳定；编队共识避免双臂内耗；"
          "1kHz 触觉反射 + 事件触发流重规划将滑移响应延迟降低约数倍。")


if __name__ == "__main__":
    main()
