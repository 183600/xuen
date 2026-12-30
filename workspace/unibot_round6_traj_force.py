#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-6 (v1.5) trajectory-optimization / force-control self-check (stdlib only).

Part A: local facts from 2026-12-30 snapshots (leaderboard, schema, pose samples).
Part B: synthetic mechanism simulation of chunk-rate contact insertion with
        contact-guarded retiming + spiral search + proxy-based admittance.
        This is a mechanism sanity check, NOT a real-robot result.
Outputs: /tmp/opencode/round6_traj_force.out
"""
import json
import math
import random
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path("/tmp/opencode/round6_traj_force.out")


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def mde_paired(p, n, rho, alpha=0.05, power=0.80):
    za = 1.959963984540054 if alpha == 0.05 else 1.96
    zb = 0.8416212335729143 if power == 0.80 else 0.84
    se = math.sqrt(2.0 * p * (1.0 - p) * (1.0 - rho) / n)
    return (za + zb) * se * 100.0


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def median(xs):
    return statistics.median(xs) if xs else 0.0


def percentile(xs, q):
    if not xs:
        return 0.0
    ys = sorted(xs)
    pos = (len(ys) - 1) * q / 100.0
    lo = int(math.floor(pos))
    hi = min(len(ys) - 1, lo + 1)
    return ys[lo] + (ys[hi] - ys[lo]) * (pos - lo)


def pearson(x, y):
    n = len(x)
    mx, my = mean(x), mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    dx = math.sqrt(sum((a - mx) ** 2 for a in x))
    dy = math.sqrt(sum((b - my) ** 2 for b in y))
    return num / (dx * dy) if dx and dy else 0.0


def part_a():
    L = load("unibot_leaderboard_2026-12-30.json")
    A = load("unibot_schema_audit_2026-12-30.json")
    D = load("unibot_dataset_meta_summary_2026-12-30.json")["tasks"]
    P = load("unibot_pose_sample_summary_2026-12-30.json")["tasks"]
    tasks = L["tasks"]
    idx = {t: i for i, t in enumerate(tasks)}
    mat = [[mt["success_rate"] for mt in m["task_metrics"]] for m in L["models"]]
    all_mean = [mean([row[i] for row in mat]) for i in range(len(tasks))]

    lines = []
    lines.append("== [A1] Deployment contract vs dataset ==")
    sd, ad = A["dataset_state_dims"], A["dataset_action_dims"]
    od = A["deployment_obs_state_dims_catalog"]
    aj, ae = A["deployment_action_dims_joint_catalog"], A["deployment_action_dims_ee_catalog"]
    lines.append(f"dataset state/action dims: {sd}/{ad}; deploy obs state dims: {od} ({od/sd*100:.1f}%); "
                 f"deploy action dims joint/ee: {aj}/{ae} ({aj/ad*100:.1f}% / {ae/ad*100:.1f}%)")
    meta_keys = set()
    for t in D.values():
        meta_keys |= set(t.get("stats", {}).keys())
    forbidden = ("force", "torque", "wrench", "current", "tactile", "pressure", "compliance", "stiffness")
    hits = sorted(k for k in meta_keys if any(w in k.lower() for w in forbidden))
    lines.append(f"dataset metadata feature names with force/torque/current/tactile/compliance: {hits} (n={len(hits)})")
    lines.append("deploy obs: 4 RGB + 2 arm joint(7+7) + 2 EE xyzrpy(6+6) + 2 gripper opening(1+1) + lower_body(15) + language; "
                 "no force/torque/current/tactile/velocity/depth")
    lines.append("deploy action: joint(14+2 grp+7 pivot) or EE(12+2+7); position targets only; no gain/torque/stiffness")

    lines.append("\n== [A2] Pose-sample trajectory statistics (3x100 rows/task, 32 tasks) ==")
    keys = ["action_state_pos_mm", "action_state_rot_deg", "static_frac", "slow_frac", "fast_frac",
            "median_speed", "median_grip", "pose_bins_occupied"]
    for k in keys:
        vals = [v[k] for v in P.values() if k in v]
        lines.append(f"{k:22s} min={min(vals):7.3f} med={median(vals):7.3f} mean={mean(vals):7.3f} max={max(vals):7.3f}")
    slow_static = [v["slow_frac"] + v["static_frac"] for v in P.values()]
    lines.append(f"slow+static fraction med={median(slow_static):.3f} (range {min(slow_static):.3f}-{max(slow_static):.3f}); "
                 f"fast frac med={median([v['fast_frac'] for v in P.values()]):.3f}")

    contact = ["Plug In Ethernet", "Unlock", "Open Pill Bottle", "Hang the Cup", "Zip Up",
               "Fold Towel", "Stack Bowls", "Syringe Water Transfer", "Plug Charger",
               "Disconnect Ethernet", "Remove Pinned Note", "Pick Out Battery"]
    ci = [idx[t] for t in contact]
    c_mean = mean([all_mean[i] for i in ci])
    rest = [all_mean[i] for i in range(32) if i not in ci]
    rest_mean = mean(rest)
    lines.append("\n== [A3] Contact-critical subset (pre-specified by mechanics) ==")
    lines.append(f"contact n={len(ci)} mean of 8-model task means={c_mean:.2f}%; rest n={32-len(ci)} mean={rest_mean:.2f}%; "
                 f"gap={c_mean-rest_mean:+.2f}pp")
    order = sorted(range(32), key=lambda i: all_mean[i])
    lines.append("lowest 8 task means: " + ", ".join(f"{tasks[i]} {all_mean[i]:.1f}%" for i in order[:8]))
    top1 = mat[0]
    lines.append(f"Top1 overall={mean(top1):.2f}%; contact mean={mean([top1[i] for i in ci]):.2f}%; "
                 f"rest={mean([top1[i] for i in range(32) if i not in ci]):.2f}%")

    lines.append("\n== [A4] Paired A/B MDE (alpha=.05, power=.80, two-sided) ==")
    for p in (0.24, 0.30):
        for n in (30, 100, 320):
            row = [f"rho={r:.1f}:{mde_paired(p, n, r):5.1f}" for r in (0.0, 0.4, 0.7)]
            lines.append(f"p={p:.2f} n={n:3d} | " + " | ".join(row))
    za, zb = 1.959963984540054, 0.8416212335729143
    n_req = 2 * (za + zb) ** 2 * 0.24 * 0.76 * (1 - 0.4) / (0.05 ** 2)
    lines.append(f"n pairs needed to detect +5pp at p=.24, rho=.4: {n_req:.0f}")
    chunk_ms = 16 / 30.0 * 1000.0
    lines.append(f"chunk timing: 16 steps @30Hz = {chunk_ms:.1f}ms; wrapper budget 10ms = {10/chunk_ms*100:.1f}% of chunk cycle")

    pos = [P.get(t, {}).get("action_state_pos_mm") for t in tasks]
    ok = [(a, b) for a, b in zip(pos, all_mean) if a is not None]
    if len(ok) > 2:
        lines.append(f"Pearson r(action_state_pos_mm, task mean success)={pearson([a for a,_ in ok],[b for _,b in ok]):+.3f} "
                     f"(n={len(ok)}); descriptive only")
    slow = [P.get(t, {}).get("slow_frac") for t in tasks]
    ok2 = [(a, b) for a, b in zip(slow, all_mean) if a is not None]
    if len(ok2) > 2:
        lines.append(f"Pearson r(slow_frac, task mean success)={pearson([a for a,_ in ok2],[b for _,b in ok2]):+.3f} "
                     f"(n={len(ok2)}); descriptive only")
    return lines


# ------------------------- synthetic mechanism simulation -------------------------
def simulate_episode(rng, mode, chunk=16, dt=1/30.0, steps=240):
    kz = 2000.0
    r_hole = 0.0030
    z0 = 0.060
    z_target = -0.022
    true_off = [rng.gauss(0.0, 0.0025), rng.gauss(0.0, 0.0025)]
    est_off = [true_off[0] + rng.gauss(0.0, 0.0030), true_off[1] + rng.gauss(0.0, 0.0030)]
    p = [est_off[0], est_off[1], z0]
    alpha = 0.55
    obs_noise = 0.00025
    contact = False
    contact_xy = [p[0], p[1]]
    spiral_phase = 0.0
    spiral_r = 0.0
    engaged = False
    success = False
    aborted = False
    max_force = 0.0
    phi = 0.0
    last_u = list(p)
    plan = None
    plan_idx = 0
    next_plan_t = 0
    t_success = None
    cmd_hist = []
    contact_modes = ("search_only", "retime", "retime_search", "full")

    def dist_xy(x, y):
        return math.hypot(x - true_off[0], y - true_off[1])

    def naive_plan(cur):
        pts = []
        cur_z = cur[2]
        for k in range(chunk):
            frac = (k + 1) / chunk
            z = cur_z + (z_target - cur_z) * frac
            pts.append([est_off[0], est_off[1], z])
        return pts

    def guarded_plan(cur):
        pts = []
        cur_z = cur[2]
        for _ in range(chunk):
            if cur_z > 0.020:
                cur_z = max(0.020, cur_z - 0.060 * dt)
            else:
                cur_z = max(-0.0040, cur_z - 0.018 * dt)
            pts.append([est_off[0], est_off[1], cur_z])
        return pts

    for t in range(steps):
        if t == 0 or t - next_plan_t >= chunk:
            next_plan_t = t
            plan_idx = 0
            # chunk-boundary contact detection from observable tracking residual
            if mode in contact_modes and not contact and not engaged:
                if phi > 0.0020 and p[2] < 0.010:
                    contact = True
                    contact_xy = [p[0], p[1]]
            if mode == "oracle":
                plan = []
                z = p[2]
                for _ in range(chunk):
                    z = max(z_target, z - 0.05 * dt)
                    plan.append([true_off[0], true_off[1], z])
            elif mode in ("naive", "smooth", "search_only"):
                if engaged or not contact:
                    plan = naive_plan(p)
                else:
                    # search_only: spiral after detecting contact, but no guarded approach
                    plan = []
                    for _ in range(chunk):
                        spiral_phase += 0.10
                        spiral_r = min(0.014, spiral_r + 0.00007)
                        plan.append([contact_xy[0] + spiral_r * math.cos(spiral_phase),
                                     contact_xy[1] + spiral_r * math.sin(spiral_phase),
                                     -0.0050])
            else:
                if engaged:
                    plan = []
                    z = p[2]
                    for _ in range(chunk):
                        z = max(z_target, z - 0.030 * dt)
                        plan.append([p[0], p[1], z])
                elif not contact:
                    plan = guarded_plan(p)
                else:
                    # retime: guarded stop; retime_search/full: spiral search
                    if mode == "retime":
                        plan = [[p[0], p[1], p[2]] for _ in range(chunk)]
                    else:
                        plan = []
                        z_cmd = -0.0060 if mode == "retime_search" else -0.0040
                        for _ in range(chunk):
                            spiral_phase += 0.10
                            spiral_r = min(0.014, spiral_r + 0.00007)
                            x = contact_xy[0] + spiral_r * math.cos(spiral_phase)
                            y = contact_xy[1] + spiral_r * math.sin(spiral_phase)
                            z = z_cmd
                            if mode == "full" and phi > 0.0035:
                                # slow admittance back-off when preload proxy is high
                                z = z_cmd + 0.6 * (phi - 0.0035)
                            plan.append([x, y, z])
        target = plan[min(plan_idx, len(plan) - 1)]
        plan_idx += 1
        if mode == "smooth" and not contact:
            u = [p[j] + max(-0.045 * dt, min(0.045 * dt, target[j] - p[j])) for j in range(3)]
        else:
            u = target
        last_u = list(u)

        p_next = [p[j] + alpha * (u[j] - p[j]) + rng.gauss(0.0, obs_noise) for j in range(3)]
        d_now = dist_xy(p[0], p[1])
        if p_next[2] < 0.0 and not engaged and d_now > r_hole:
            p_next[2] = 0.0
        if p_next[2] < 0.0 and not engaged and d_now <= r_hole:
            engaged = True

        # observable tracking residual proxy (blocked-downward depth, lag compensated)
        vz_down = max(0.0, p[2] - p_next[2]) / dt
        lag_base = 0.45 * vz_down * dt
        phi_raw = max(0.0, (p_next[2] - u[2]) - lag_base)
        phi = 0.7 * phi + 0.3 * phi_raw
        force_est = kz * phi
        max_force = max(max_force, force_est)

        if force_est > 15.0:
            aborted = True
            break
        d_next = dist_xy(p_next[0], p_next[1])
        if p_next[2] <= z_target + 0.001 and (engaged or d_next <= r_hole):
            success = True
            t_success = (t + 1) * dt
            cmd_hist.append(list(u))
            break
        if contact and not engaged and mode in ("retime_search", "full", "search_only"):
            if spiral_phase > 2 * math.pi * 4.0:
                # full search failed (time/search-radius budget exhausted)
                aborted = True
                break
        p = p_next
        cmd_hist.append(list(u))

    return dict(success=success, aborted=aborted, time=(t_success if t_success else steps * dt),
                max_force=max_force, cmds=cmd_hist)


def part_b():
    lines = []
    lines.append("\n== [B] Synthetic mechanism self-check (NOT real-robot evidence) ==")
    lines.append("Plant: 3mm clearance peg insertion; true hole offset N(0,2.5mm)/axis + visual estimate error N(0,3mm)/axis;
start pose already above estimated hole; success time is median among successful episodes (timeout 8s);")
    lines.append("low-level first-order tracking alpha=.55 at 30Hz; wrapper replans every 16 steps (~0.533s); kz=2000N/m;")
    lines.append("abort if synthetic force proxy >15N; rng seed fixed; N=3000 episodes/variant.")
    modes = ["naive", "smooth", "search_only", "retime", "retime_search", "full", "oracle"]
    N = 3000
    rng = random.Random(20261230)
    for mode in modes:
        succ = aborts = 0
        forces, times, jerks = [], [], []
        results = []
        for _ in range(N):
            r = simulate_episode(rng, mode)
            results.append(r)
            succ += int(r["success"])
            aborts += int(r["aborted"])
            forces.append(r["max_force"])
            times.append(r["time"])
            c = r["cmds"]
            if len(c) >= 4:
                j2 = []
                for t in range(len(c) - 3):
                    for ax in range(3):
                        j = (c[t+3][ax] - 3*c[t+2][ax] + 3*c[t+1][ax] - c[t][ax]) / (1/30.0)**3
                        j2.append(j * j)
                jerks.append(math.sqrt(mean(j2)))
        succ_times = [r["time"] for r in results if r["success"]]
        lines.append(f"{mode:15s} success={succ/N*100:5.1f}% abort={aborts/N*100:5.1f}% "
                     f"peakF_med={median(forces):5.1f}N peakF_p90={percentile(forces,90):5.1f}N "
                     f"succT_med={(median(succ_times) if succ_times else float('nan')):4.1f}s "
                     f"jerk_med={median(jerks):8.1f}")
    lines.append("Interpretation: guarded approach reduces pre-contact over-force; spiral search recovers initial lateral")
    lines.append("misalignment; admittance clamps preload. Smoothing alone does not fix alignment; search without guarded")
    lines.append("approach still pays force spikes because contact is discovered only at the chunk boundary.")
    return lines


def main():
    lines = part_a() + part_b()
    text = "\n".join(lines)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
