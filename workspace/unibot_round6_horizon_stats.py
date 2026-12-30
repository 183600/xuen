#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 6 (v1.5 HORIZON-Stack) self-check.

All leaderboard/dataset numbers are read from the saved 2026-12-30 files.
The timing table is derived from the official 30 Hz / chunk-16 / 1 s policy
call baseline; the paired-SPRT and 2-D obstacle toy are explicitly synthetic
mechanism checks, NOT real-robot claims.

Outputs: /tmp/opencode/round6_horizon_stats.out
"""
import json
import math
import os
import random
import statistics as st
from statistics import NormalDist

WS = '/home/runner/work/xuen/xuen/workspace'
OUT = '/tmp/opencode/round6_horizon_stats.out'
ND = NormalDist()

L = []


def P(s=''):
    L.append(s)
    print(s)


def paired_mde_pp(p, n, rho, alpha=0.05, power=0.80):
    za = ND.inv_cdf(1 - alpha / 2)
    zb = ND.inv_cdf(power)
    se = math.sqrt(2 * p * (1 - p) * (1 - rho) / n)
    return (za + zb) * se * 100.0


def paired_n(p, delta_pp, rho, alpha=0.05, power=0.80):
    za = ND.inv_cdf(1 - alpha / 2)
    zb = ND.inv_cdf(power)
    d = delta_pp / 100.0
    return math.ceil(((za + zb) ** 2) * 2 * p * (1 - p) * (1 - rho) / (d * d))


def main():
    os.makedirs('/tmp/opencode', exist_ok=True)
    lead = json.load(open(f'{WS}/unibot_leaderboard_2026-12-30.json', encoding='utf-8'))
    meta = json.load(open(f'{WS}/unibot_dataset_meta_summary_2026-12-30.json', encoding='utf-8'))
    audit = json.load(open(f'{WS}/unibot_schema_audit_2026-12-30.json', encoding='utf-8'))

    models = lead['models']
    tasks = lead['tasks']
    succ = [tm['success_rate'] for m in models for tm in m['task_metrics']]
    dur = [tm['avg_duration_sec'] for m in models for tm in m['task_metrics']]
    pbar = st.mean(succ) / 100.0
    dur_mean = st.mean(dur)
    dur_sorted = sorted(dur)

    P('== Round 6 HORIZON-Stack self-check (data retrieved 2026-12-30) ==')
    P(f'leaderboard: {len(tasks)} tasks x {len(models)} models = {len(succ)} cells; '
      f'mean success={st.mean(succ):.2f}% (p={pbar:.3f})')
    P(f'duration: mean={dur_mean:.2f}s median={st.median(dur):.2f}s '
      f'P90={dur_sorted[int(0.9*len(dur_sorted))-1]:.2f}s max={max(dur):.2f}s')
    P('NB: official per-task success_rate is not a 10% multiple; use these as noise-scale estimates only.')

    # ------------------------------------------------------------------
    P('\n[1] Evaluation economics (paired, alpha=.05, power=.80)')
    P('MDE (pp) at n pairs per comparison:')
    P('  n    rho=0  rho=.4 rho=.7')
    for n in (10, 40, 160, 320):
        P(f'  {n:4d} ' + ' '.join(f'{paired_mde_pp(pbar, n, r):5.1f}' for r in (0.0, 0.4, 0.7)))
    P('Pairs needed for target MDE (pp):')
    P('  target  rho=.4  rho=.7   robot_h(rho=.4)*  robot_h(rho=.7)*')
    for d in (3, 5, 8, 10):
        n4, n7 = paired_n(pbar, d, 0.4), paired_n(pbar, d, 0.7)
        P(f'  {d:4d}pp {n4:8d} {n7:7d}   {n4*dur_mean/3600:8.1f}       {n7*dur_mean/3600:8.1f}')
    P('  * pure execution seconds only, excludes reset/startup/failure overhead.')

    official_runs = 32 * 10
    exec_h = official_runs * dur_mean / 3600.0
    P(f'\nOfficial single-model eval: {official_runs} runs x {dur_mean:.2f}s = {exec_h:.2f} robot-hours pure execution')
    for overhead in (1.0, 2.0, 3.0):
        total = exec_h * overhead
        P(f'  overhead x{overhead:.1f}: {total:.2f} robot-hours; 8 G1 parallel = {total/8:.2f} wall-hours (excluding setup)')

    # Sequential paired SPRT on discordant pairs: synthetic illustrative.
    P('\n[2] Synthetic paired sequential check (p0=.25; latent-normal paired outcomes; alpha=.05, power=.80)')
    P('  delta  rho  discordance  SPRT mean pairs  SPRT median  fixed-n(rho)  savings')
    rng = random.Random(20261230)
    for delta_pp in (5, 10):
        for rho in (0.0, 0.4, 0.7):
            p0, p1 = 0.25, 0.25 + delta_pp / 100.0
            zmax = 200000
            c = [0, 0, 0, 0]  # p00,p01,p10,p11
            t0, t1 = ND.inv_cdf(1 - p0), ND.inv_cdf(1 - p1)
            for _ in range(zmax):
                x = rng.gauss(0, 1)
                y = rho * x + math.sqrt(max(0.0, 1 - rho * rho)) * rng.gauss(0, 1)
                b0 = 1 if x > t0 else 0
                b1 = 1 if y > t1 else 0
                c[((1 - b0) * 2 + (1 - b1))] += 1
            # index mapping: 0=p00,1=p01(b0=0,b1=1),2=p10(b0=1,b1=0),3=p11
            probs = [v / zmax for v in c]
            disc = probs[1] + probs[2]
            q1 = probs[1] / disc if disc > 0 else 0.5
            hi = math.log(0.80 / 0.05)
            lo = math.log(0.20 / 0.95)
            l_hi, l_lo = math.log(q1 / 0.5), math.log((1 - q1) / 0.5)
            stops = []
            for _ in range(2000):
                llr = 0.0
                n = 0
                while n < 2000:
                    n += 1
                    idx = rng.choices((0, 1, 2, 3), probs)[0]
                    if idx == 1:
                        llr += l_hi
                    elif idx == 2:
                        llr += l_lo
                    if llr >= hi or llr <= lo:
                        stops.append(n)
                        break
                else:
                    stops.append(n)
            fixed = paired_n(p0, delta_pp, rho)
            mean_s = st.mean(stops)
            med_s = st.median(stops)
            P(f'  {delta_pp:2d}pp  {rho:.1f}  {disc:.3f}         {mean_s:8.1f}      {med_s:7.1f}    {fixed:8d}    {1-mean_s/fixed:6.1%}')

    # ------------------------------------------------------------------
    P('\n[3] Control-loop timing budget (dt=1/30 s; policy chunk=16 steps=0.533 s)')
    chunk_s = 16 / 30.0
    for lat in (0.2, 0.5, 1.0):
        sync_cycle = lat + chunk_s
        async_cycle = max(lat, chunk_s)
        P(f'  policy_latency={lat:.1f}s: sync cycle={sync_cycle:.3f}s exec_frac={chunk_s/sync_cycle:.2f}; '
          f'async cycle={async_cycle:.3f}s exec_frac={chunk_s/async_cycle:.2f} stall/chunk={max(0.0, lat-chunk_s):.3f}s')

    P('\nReplans per 44.38 s episode and serialized solver overhead:')
    P('  M(steps) chunk_s replans  solver50ms  solver100ms solver250ms')
    for M in (4, 8, 16, 32):
        c_s = M / 30.0
        reps = dur_mean / c_s
        P(f'  {M:7d} {c_s:7.3f} {reps:7.1f}   {0.05*reps:7.1f}s   {0.10*reps:7.1f}s    {0.25*reps:7.1f}s')
    P('  Serialized overhead shares of 44.38 s: text above in seconds; async/parallel is required for M<=8.')

    P('\nCandidate rollout compute per replan: cost = N * H * c_step')
    P('  N=8,H=16  -> steps=128: c_step=0.5/1/2/5ms -> 64/128/256/640ms')
    P('  N=16,H=32 -> steps=512: c_step=0.5/1/2/5ms -> 256/512/1024/2560ms')
    P('  => 250ms budget allows ~1.95ms/step at N=8,H=16; ~0.49ms/step at N=16,H=32.')
    P('  At TabTabTab ~1s policy service and 0.53s chunk execution, solver must be pipelined/anytime, not blocking.')

    # ------------------------------------------------------------------
    P('\n[4] Dataset / schema scalability (data retrieved 2026-12-30)')
    tmeta = meta['tasks']
    eps = [v['total_episodes'] for v in tmeta.values()]
    hrs = [v['total_frames'] / 30 / 3600.0 for v in tmeta.values()]
    total_eps, total_frames = sum(eps), sum(v['total_frames'] for v in tmeta.values())
    P(f'32 repos: episodes={total_eps} frames={total_frames} hours@30fps={total_frames/30/3600:.2f}')
    P(f'episodes/task: min={min(eps)} max={max(eps)} mean={st.mean(eps):.1f} CV={st.pstdev(eps)/st.mean(eps):.3f}')
    P(f'hours/task: min={min(hrs):.2f} max={max(hrs):.2f} mean={st.mean(hrs):.2f} '
      f'CV={st.pstdev(hrs)/st.mean(hrs):.3f} max/min={max(hrs)/min(hrs):.2f}x')
    sh = sorted(hrs, reverse=True)
    se = sorted(eps, reverse=True)
    P(f'top-5 task share: hours={sum(sh[:5])/sum(hrs):.1%} episodes={sum(se[:5])/sum(eps):.1%}')
    P(f'schema: distinct_feature_sets={audit["distinct_feature_sets"]} n_features={audit["n_features"]} '
      f'state_dims={audit["dataset_state_dims"]}->deploy {audit["deployment_obs_state_dims_catalog"]} '
      f'({audit["dataset_state_dims"]/audit["deployment_obs_state_dims_catalog"]:.2f}x)')
    P(f'action_dims={audit["dataset_action_dims"]}->joint {audit["deployment_action_dims_joint_catalog"]} / '
      f'ee {audit["deployment_action_dims_ee_catalog"]} '
      f'({audit["dataset_action_dims"]/audit["deployment_action_dims_joint_catalog"]:.2f}x / '
      f'{audit["dataset_action_dims"]/audit["deployment_action_dims_ee_catalog"]:.2f}x)')
    P(f'declared derivable/duplicate state dims: {audit["duplicate_or_derived_state_dims"]}')
    P(f'base/torso transform check med={audit["base_torso_transform_check"]["median_mm"]:.1e}mm '
      f'max={audit["base_torso_transform_check"]["max_mm"]:.1e}mm')
    P('=> cross-task pooling is schema-compatible, but frame-uniform sampling is dominated by long tasks; use task/phase stratification.')

    # ------------------------------------------------------------------
    P('\n[5] Toy 2-D obstacle RHC sanity check (synthetic; NOT a real-robot claim)')
    P('Plant: 2-D point mass at 30 Hz, first-order actuator lag alpha=.8, speed<=.25 m/s,')
    P('start (0,0) -> goal (0.30,0), obstacle (0.15,0) radius 0.05 m. Policy aims straight')
    P('at goal (0% success); RHC samples steering-angle chunks, predicts with model, picks')
    P('min cost with obstacle penalty + goal distance, executes M=4, replans.')

    DT = 1 / 30.0
    START = (0.0, 0.0)
    GOAL = (0.30, 0.0)
    OBS = (0.15, 0.0)
    R_SAFE = 0.05
    ALPHA_ACT, ALPHA_MOD = 0.8, 0.8

    def dist(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def policy_cmd(p, v, steer):
        dx, dy = GOAL[0] - p[0], GOAL[1] - p[1]
        d = math.hypot(dx, dy)
        if d < 1e-9:
            return 0.0, 0.0
        speed = min(0.25, 4.0 * d)
        ux, uy = dx / d, dy / d
        cs, sn = math.cos(steer), math.sin(steer)
        return speed * (cs * ux - sn * uy), speed * (sn * ux + cs * uy)

    def grid_candidates(N):
        if N <= 1:
            return [0.0]
        out = [0.0]
        mx = math.radians(80)
        half = max(1, (N - 1) // 2)
        for i in range(N - 1):
            k = (i // 2) + 1
            sign = 1 if i % 2 == 0 else -1
            out.append(sign * mx * k / half)
        return out[:N]

    def run_toy(mode, N, H, seed, offset=0.0, margin=0.0, M=4):
        rng = random.Random(seed)
        p, v = START, (0.0, 0.0)
        steps, collisions, min_obs = 0, 0, 10.0
        actual_obs = (OBS[0], OBS[1] + offset)
        cands = grid_candidates(N)
        while steps < 240 and dist(p, GOAL) >= 0.02:
            if mode == 'nominal':
                steer = 0.0
            else:
                best, bc, nomc = 0.0, None, None
                for a in cands:
                    pp, vv, cost, md = p, v, 0.0, dist(p, OBS)
                    for _ in range(H):
                        u = policy_cmd(pp, vv, a)
                        vx = (1 - ALPHA_MOD) * vv[0] + ALPHA_MOD * u[0]
                        vy = (1 - ALPHA_MOD) * vv[1] + ALPHA_MOD * u[1]
                        vv = (vx, vy)
                        pp = (pp[0] + vx * DT, pp[1] + vy * DT)
                        d = dist(pp, OBS)
                        md = min(md, d)
                        R = R_SAFE + margin
                        if d < R:
                            pen = R - d
                            cost += 30.0 * pen + 200.0 * pen * pen
                        cost += 0.1 * (u[0] ** 2 + u[1] ** 2) * DT
                    cost += dist(pp, GOAL)
                    if a == 0.0:
                        nomc = cost
                    if bc is None or cost < bc:
                        bc, best = cost, a
                steer = 0.0 if (mode == 'fallback' and nomc is not None and (nomc - bc) < 0.01) else best
            for _ in range(M):
                u = policy_cmd(p, v, steer)
                vx = (1 - ALPHA_ACT) * v[0] + ALPHA_ACT * u[0] + rng.gauss(0, 0.003)
                vy = (1 - ALPHA_ACT) * v[1] + ALPHA_ACT * u[1] + rng.gauss(0, 0.003)
                v = (vx, vy)
                p = (p[0] + vx * DT, p[1] + vy * DT)
                d = math.hypot(p[0] - actual_obs[0], p[1] - actual_obs[1])
                min_obs = min(min_obs, d)
                if d < R_SAFE:
                    collisions += 1
                steps += 1
                if dist(p, GOAL) < 0.02:
                    break
        succ = dist(p, GOAL) < 0.02 and collisions == 0
        return succ, collisions, steps, min_obs

    base_succ = sum(run_toy('nominal', 9, 16, s)[0] for s in range(50)) / 50.0
    P(f'  nominal straight-line policy success={base_succ:.2f} (50 seeds)')
    P('  RHC compute scaling (margin=0.02, 25 seeds): success / ~predictor-step evals per episode')
    for N in (1, 3, 5, 9, 17):
        row = []
        for H in (8, 16, 24, 32):
            outs = [run_toy('mpc', N, H, s, margin=0.02) for s in range(25)]
            succ = sum(o[0] for o in outs) / 25.0
            steps = st.mean(o[2] for o in outs)
            evals = (steps / 4.0) * N * H
            row.append(f'H{H}:{succ:.2f}/{evals:.0f}')
        P(f'    N={N:2d} ' + ' '.join(row))

    P('  Model/perception error sensitivity (RHC, N=9,H=16, 40 seeds): success vs obstacle y-offset and safety margin')
    P('    margin   off=0  off=1cm off=2cm off=3cm')
    for margin in (0.0, 0.01, 0.02, 0.03):
        vals = []
        for off in (0.0, 0.01, 0.02, 0.03):
            succ = sum(run_toy('mpc', 9, 16, s, offset=off, margin=margin)[0] for s in range(40)) / 40.0
            vals.append(f'{succ:.2f}')
        P(f'    {margin:.2f}     ' + '   '.join(vals))

    P('\nKey readings:')
    P('- Toy RHC needs only N=3,H=8 to saturate here, so compute must be scaled to a measured knee, not maximized.')
    P('- A 1 cm obstacle model/perception error collapses success from 1.0 to 0.0 without a safety margin;')
    P('  2 cm constraint tightening restores success up to 2 cm offset. This is the core model-error risk.')
    P('- The toy is optimistic (2-D, known dynamics); it validates the need for calibration + margin + fallback,')
    P('  not the real-robot gain. Only paired real A/B (A.13) can accept A.20.')

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print(f'\n[written] {OUT}')


if __name__ == '__main__':
    main()
