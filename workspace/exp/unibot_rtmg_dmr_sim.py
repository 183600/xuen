#!/usr/bin/env python3
"""RTMG / DMR mechanistic simulation (pure stdlib; NOT real-robot evidence).

A synthetic 3D pick-place-like reference is tracked by a chunked policy.
The policy outputs absolute EE pose targets + yaw + gripper on a fixed
execution horizon h (outer action_chunk_size) while internally proposing an
H=30-step plan (WLA native chunk).  We compare:
  raw            : return new chunk prefix directly
  blend_linear   : temporal ensembling with linear yaw interpolation
  blend_geo      : temporal ensembling with geodesic yaw interpolation
  rtmg           : blend_geo + projection (workspace, vel/acc/jerk, yaw rate,
                   gripper rate) + seam continuity from last executed action
and sweep observation/inference staleness (delay_s).  All numbers are toy
mechanism checks; real numbers must come from E2/E11.
"""
import json
import math
import random
import statistics

DT = 1.0 / 30.0
H = 30          # internal WLA horizon (steps)
KAPPA = 8.0     # temporal-ensembling decay (steps)
V_MAX = 0.60    # m/s
A_MAX = 3.00    # m/s^2
J_MAX = 20.0    # m/s^3
OMEGA_MAX = 4.0 # rad/s
GRIP_RATE = 4.0  # 1/s
WP_MIN = (0.20, -0.30, 0.04)
WP_MAX = (0.60,  0.40, 0.55)
DURATION = 6.0
N_TICKS = int(DURATION / DT)

def minjerk(s):
    s = min(1.0, max(0.0, s))
    return 10*s**3 - 15*s**4 + 6*s**5

def lerp(a, b, s):
    return a + (b - a) * s

def wrap(a):
    return (a + math.pi) % (2*math.pi) - math.pi

def adiff(a, b):
    return wrap(a - b)

def ageo(a, b, w):
    return wrap(a + w * adiff(b, a))

SEG = [
    (0.0, 0.4, (0.35, -0.10, 0.25), (0.35, -0.10, 0.25), 3.05, 3.05, 1.0, 1.0, "dwellA"),
    (0.4, 2.0, (0.35, -0.10, 0.25), (0.40, 0.10, 0.16), 3.05, -3.05, 1.0, 1.0, "moveA2B"),
    (2.0, 2.5, (0.40, 0.10, 0.16), (0.40, 0.10, 0.16), -3.05, -3.05, 1.0, 0.0, "close"),
    (2.5, 4.0, (0.40, 0.10, 0.16), (0.32, 0.18, 0.32), -3.05, 0.0, 0.0, 0.0, "moveB2C"),
    (4.0, 4.5, (0.32, 0.18, 0.32), (0.32, 0.18, 0.32), 0.0, 0.0, 0.0, 1.0, "open"),
    (4.5, 5.5, (0.32, 0.18, 0.32), (0.35, -0.10, 0.25), 0.0, 0.5, 1.0, 1.0, "moveC2A"),
    (5.5, 6.0, (0.35, -0.10, 0.25), (0.35, -0.10, 0.25), 0.5, 0.5, 1.0, 1.0, "dwellA2"),
]

def desired(t):
    for (t0, t1, p0, p1, y0, y1, g0, g1, _name) in SEG:
        if t <= t1 + 1e-9:
            s = minjerk((max(t, t0) - t0) / max(t1 - t0, 1e-9))
            p = tuple(lerp(a, b, s) for a, b in zip(p0, p1))
            yaw = ageo(y0, y1, s)
            grip = lerp(g0, g1, s)
            return p, yaw, grip
    p, yaw, grip = SEG[-1][3], SEG[-1][5], SEG[-1][7]
    return p, yaw, grip

def make_chunks(delay_s, h, seed, noise=1.0):
    """Pre-generate per-call internal-H proposals; same seed across modes."""
    rng = random.Random(seed)
    chunks = []
    n_calls = math.ceil(N_TICKS / h)
    for c in range(n_calls):
        t_exec0 = c * h * DT
        bias_p = [rng.gauss(0.0, 0.012 * noise) for _ in range(3)]
        bias_y = rng.gauss(0.0, 0.030 * noise)
        # seam-independent base: policy sees delayed world and plans ahead from it
        arr = []
        for j in range(h):
            t_src = t_exec0 + j * DT - delay_s
            p, yaw, grip = desired(t_src)
            p = tuple(p[i] + bias_p[i] + rng.gauss(0.0, 0.004 * noise) for i in range(3))
            yaw = wrap(yaw + bias_y + rng.gauss(0.0, 0.010 * noise))
            grip = min(1.0, max(0.0, grip + rng.gauss(0.0, 0.008 * noise)))
            arr.append((p, yaw, grip))
        # internal tail (H steps) for receding-horizon overlap
        tail = []
        for j in range(H - h):
            t_src = t_exec0 + (h + j) * DT - delay_s
            p, yaw, grip = desired(t_src)
            p = tuple(p[i] + bias_p[i] + rng.gauss(0.0, 0.004 * noise) for i in range(3))
            yaw = wrap(yaw + bias_y + rng.gauss(0.0, 0.010 * noise))
            grip = min(1.0, max(0.0, grip + rng.gauss(0.0, 0.008 * noise)))
            tail.append((p, yaw, grip))
        chunks.append((arr, tail))
    return chunks

def blend(a, b, w, geo=True):
    pa, ya, ga = a
    pb, yb, gb = b
    p = tuple(lerp(pa[i], pb[i], w) for i in range(3))
    y = ageo(ya, yb, w) if geo else lerp(ya, yb, w)
    g = lerp(ga, gb, w)
    return (p, y, g)

class Projector:
    def __init__(self):
        self.hist = []
    def step(self, act, prev_ret=None):
        p, yaw, grip = act
        p = list(p)
        for i in range(3):
            p[i] = min(WP_MAX[i], max(WP_MIN[i], p[i]))
        if self.hist:
            p_prev, y_prev, g_prev = self.hist[-1]
        else:
            p_prev, y_prev, g_prev = p, yaw, grip
        # velocity clamp
        dp = [p[i] - p_prev[i] for i in range(3)]
        n = math.sqrt(sum(v*v for v in dp))
        lim = V_MAX * DT
        if n > lim and n > 1e-12:
            dp = [v * lim / n for v in dp]
            p = [p_prev[i] + dp[i] for i in range(3)]
        # acceleration clamp (second difference)
        if len(self.hist) >= 2:
            p_prev2 = self.hist[-2][0]
            v_prev = [p_prev[i] - p_prev2[i] for i in range(3)]
            v_now = [p[i] - p_prev[i] for i in range(3)]
            dv = [v_now[i] - v_prev[i] for i in range(3)]
            an = math.sqrt(sum(v*v for v in dv))
            alim = A_MAX * DT * DT
            if an > alim and an > 1e-12:
                scale = alim / an
                dv = [v * scale for v in dv]
                v_now = [v_prev[i] + dv[i] for i in range(3)]
                p = [p_prev[i] + v_now[i] for i in range(3)]
                # re-check velocity after accel clamp
                dp = [p[i] - p_prev[i] for i in range(3)]
                n = math.sqrt(sum(v*v for v in dp))
                if n > lim and n > 1e-12:
                    dp = [v * lim / n for v in dp]
                    p = [p_prev[i] + dp[i] for i in range(3)]
        # yaw rate clamp (geodesic)
        dy = adiff(yaw, y_prev)
        ylim = OMEGA_MAX * DT
        if abs(dy) > ylim:
            dy = ylim if dy > 0 else -ylim
        yaw = wrap(y_prev + dy)
        # gripper rate clamp
        dg = grip - g_prev
        glim = GRIP_RATE * DT
        if abs(dg) > glim:
            dg = glim if dg > 0 else -glim
        grip = min(1.0, max(0.0, g_prev + dg))
        out = (tuple(p), yaw, grip)
        self.hist.append(out)
        if len(self.hist) > 3:
            self.hist.pop(0)
        return out

def execute_mode(chunks, h, mode, delay_s=0.0):
    out = []
    prev_tail = None
    proj = Projector() if mode == "rtmg" else None
    for c, (arr, tail) in enumerate(chunks):
        plan = []
        for j in range(h):
            if mode in ("raw",):
                a = arr[j]
            elif mode == "blend_linear":
                if prev_tail is None or j >= len(prev_tail):
                    a = arr[j]
                else:
                    w_old = math.exp(-(h + j) / KAPPA)
                    a = blend(prev_tail[j], arr[j], 1.0 - w_old, geo=False)
            elif mode in ("blend_geo", "rtmg"):
                if prev_tail is None or j >= len(prev_tail):
                    a = arr[j]
                else:
                    w_old = math.exp(-(h + j) / KAPPA)
                    a = blend(prev_tail[j], arr[j], 1.0 - w_old, geo=True)
            if mode == "rtmg":
                a = proj.step(a)
            plan.append(a)
        out.extend(plan)
        # retain previous internal plan tail aligned to next chunk start:
        # old plan covered [c*h, c*h+H); next call starts at (c+1)*h in
        # *execution* time.  The old plan's future actions for next window
        # are arr[h:] + tail, shifted by one chunk.  We approximate with the
        # previous chunk's tail (H-h steps) prepended to its last action.
        # For next chunk overlap we want old predictions for offsets
        # (c+1)*h + j; our stored tail[j] was predicted for that time.
        # Blend needs index j at next call to correspond to offset j from
        # next chunk start => old predictions tail[j] (j < H-h).
        prev_tail = tail
    return out[:N_TICKS]

def metrics(actions, h, delay_s):
    p_err2, vel_viol, acc_viol, yaw_viol = [], 0, 0, 0
    seam_jumps, seam_yaw = [], []
    jerk_terms = []
    prev = None
    prev2 = None
    for n, (p, yaw, grip) in enumerate(actions):
        t = n * DT
        pd, yd, gd = desired(t)
        p_err2.append(sum((p[i] - pd[i])**2 for i in range(3)))
        if prev is not None:
            dp = [p[i] - prev[0][i] for i in range(3)]
            # geodesic difference for wrap
            dy = adiff(yaw, prev[1])
            dg = grip - prev[2]
            v = math.sqrt(sum(x*x for x in dp)) / DT
            if v > V_MAX * 1.001:
                vel_viol += 1
            if abs(dy) / DT > OMEGA_MAX * 1.001:
                yaw_viol += 1
            if n % h == 0:
                seam_jumps.append(math.sqrt(sum(x*x for x in dp)))
                seam_yaw.append(abs(dy))
            if prev2 is not None:
                pp2 = prev2[0]
                pv = prev[0]
                dv = [p[i] - 2*pv[i] + pp2[i] for i in range(3)]
                acc = math.sqrt(sum(x*x for x in dv)) / (DT*DT)
                if acc > A_MAX * 1.001:
                    acc_viol += 1
                jerk_terms.append(acc)
        prev2 = prev
        prev = (p, yaw, grip)
    rmse = math.sqrt(sum(p_err2) / max(1, len(p_err2)))
    return {
        "rmse_m": round(rmse, 5),
        "vel_viol_pct": round(100.0 * vel_viol / max(1, N_TICKS), 2),
        "acc_viol_pct": round(100.0 * acc_viol / max(1, N_TICKS), 2),
        "yaw_rate_viol_pct": round(100.0 * yaw_viol / max(1, N_TICKS), 2),
        "seam_jump_mean_m": round(statistics.mean(seam_jumps), 5) if seam_jumps else 0.0,
        "seam_jump_max_m": round(max(seam_jumps), 5) if seam_jumps else 0.0,
        "seam_yaw_mean_rad": round(statistics.mean(seam_yaw), 5) if seam_yaw else 0.0,
        "mean_acc_m_s2": round(statistics.mean(jerk_terms), 4) if jerk_terms else 0.0,
    }

def main():
    results = {"config": {"DT": DT, "H": H, "V_MAX": V_MAX, "A_MAX": A_MAX,
                          "OMEGA_MAX": OMEGA_MAX, "KAPPA": KAPPA,
                          "duration_s": DURATION, "ticks": N_TICKS},
               "note": "synthetic mechanistic simulation only; not robot evidence"}
    # rotation wrap demonstration
    y0, y1 = 3.05, -3.05
    results["rotation_wrap_demo"] = {
        "yaw_pair_rad": [y0, y1],
        "linear_midpoint_rad": round(lerp(y0, y1, 0.5), 4),
        "geodesic_midpoint_rad": round(ageo(y0, y1, 0.5), 4),
        "linear_step_to_mid_rad": round(abs(lerp(y0, y1, 0.5) - y0), 4),
        "geodesic_step_to_mid_rad": round(abs(adiff(ageo(y0, y1, 0.5), y0)), 4),
        "true_shortest_arc_rad": round(abs(adiff(y1, y0)), 4),
    }
    # main table at delay=100ms, h=8
    h = 8
    delay = 0.100
    chunks = make_chunks(delay, h, seed=7)
    modes = ["raw", "blend_linear", "blend_geo", "rtmg"]
    table = {}
    for m in modes:
        acts = execute_mode(chunks, h, m, delay)
        table[m] = metrics(acts, h, delay)
    results["modes_h8_delay100"] = table
    # projection idempotence on a feasible reference stream
    proj = Projector()
    max_dev = 0.0
    altered = 0
    for n in range(N_TICKS):
        pd, yd, gd = desired(n * DT)
        out = proj.step((pd, yd, gd))
        dev = max(max(abs(out[0][i] - pd[i]) for i in range(3)),
                  abs(adiff(out[1], yd)), abs(out[2] - gd))
        max_dev = max(max_dev, dev)
        if dev > 1e-9:
            altered += 1
    results["projection_idempotence"] = {
        "max_dev_on_feasible_reference": round(max_dev, 8),
        "altered_ticks": altered,
        "total_ticks": N_TICKS,
    }
    # delay sweep (raw vs rtmg), h=8
    sweep = {}
    for d_ms in [0, 33, 67, 100, 150, 200, 300]:
        d = d_ms / 1000.0
        ch = make_chunks(d, h, seed=7)
        row = {}
        for m in ("raw", "blend_geo", "rtmg"):
            row[m] = metrics(execute_mode(ch, h, m, d), h, d)
        sweep[str(d_ms)] = row
    results["delay_sweep_ms_h8"] = sweep
    # horizon / deadline tradeoff with illustrative latency distribution
    # (clipped normal mean 150ms sd 60ms); replace with E2 measured p99.
    rng = random.Random(11)
    lat = [max(5.0, min(600.0, rng.gauss(150.0, 60.0))) for _ in range(20000)]
    lat.sort()
    p50 = lat[len(lat)//2]
    p95 = lat[int(len(lat)*0.95)]
    p99 = lat[int(len(lat)*0.99)]
    sched = {"assumed_latency_ms": {"p50": round(p50, 1), "p95": round(p95, 1), "p99": round(p99, 1)},
             "rows": []}
    for h_opt in [4, 8, 12, 15, 30]:
        budget = h_opt * DT * 1000.0
        miss = sum(1 for x in lat if x > budget) / len(lat)
        sched["rows"].append({
            "T_a": h_opt,
            "exec_budget_ms": round(budget, 1),
            "slack_vs_p99_ms": round(budget - p99, 1),
            "deadline_miss_prob": round(miss, 4),
            "obs_age_first_ms_p99": round(p99, 1),
            "obs_age_last_ms_p99": round(p99 + (h_opt - 1) * DT * 1000.0, 1),
        })
    results["chunk_horizon_tradeoff_illustrative"] = sched
    # deadline sweep in simulation: raw/blend at T_a = 8 and 30 (same delay 100ms)
    h_compare = {}
    for h_opt in [4, 8, 15, 30]:
        ch = make_chunks(0.100, h_opt, seed=7)
        h_compare[str(h_opt)] = {
            m: metrics(execute_mode(ch, h_opt, m, 0.100), h_opt, 0.100)
            for m in ("raw", "blend_geo", "rtmg")
        }
    results["horizon_compare_delay100"] = h_compare
    out = "/home/runner/work/xuen/xuen/workspace/exp/unibot_rtmg_dmr_results.json"
    with open(out, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(json.dumps(results, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
