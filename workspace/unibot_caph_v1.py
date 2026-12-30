#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UniBot CAPH-Stack v1 (Round with inspiration: collision avoidance / hierarchical planning).

Part A: local facts from saved 2026-12-30 snapshots (leaderboard / pose sample)
        and simple latency/MDE calculations.
Part B: synthetic 2-D tabletop mechanism check of
        A.20 CAS (**collision-aware shield**) and
        A.21 HPL (**hierarchical subtask + geometric replanning**).
        This is a mechanism sanity check ONLY, not a real-robot result.

Output: /tmp/opencode/caph_v1.out
"""
from __future__ import annotations

import heapq
import json
import math
import os
import random
import statistics as st
from pathlib import Path

WS = Path(__file__).resolve().parent
OUT = Path('/tmp/opencode/caph_v1.out')
LINES = []


def P(s=''):
    LINES.append(str(s))
    print(s)


def load(name):
    return json.loads((WS / name).read_text(encoding='utf-8'))


def paired_mde_pp(p, n, rho, alpha=0.05, power=0.80):
    za = 1.959963984540054 if alpha == 0.05 else 1.96
    zb = 0.8416212335729143 if power == 0.80 else 0.84
    se = math.sqrt(2.0 * p * (1.0 - p) * (1.0 - rho) / n)
    return (za + zb) * se * 100.0


def paired_n(p, delta_pp, rho, alpha=0.05, power=0.80):
    za = 1.959963984540054 if alpha == 0.05 else 1.96
    zb = 0.8416212335729143 if power == 0.80 else 0.84
    return math.ceil(((za + zb) ** 2) * 2.0 * p * (1.0 - p) * (1.0 - rho)
                     / ((delta_pp / 100.0) ** 2))


# ---------------------------------------------------------------------------
# Part A: facts from saved snapshots
# ---------------------------------------------------------------------------

def part_a():
    lead = load('unibot_leaderboard_2026-12-30.json')
    pose = load('unibot_pose_sample_summary_2026-12-30.json')
    meta = load('unibot_dataset_meta_summary_2026-12-30.json')
    tasks = lead['tasks']
    models = lead['models']
    task_rows = []
    for t in tasks:
        vals, durs = [], []
        for m in models:
            tm = next(x for x in m['task_metrics'] if x['task'] == t)
            vals.append(tm['success_rate'])
            durs.append(tm['avg_duration_sec'])
        task_rows.append((t, st.mean(vals), max(vals), st.mean(durs)))
    task_rows.sort(key=lambda x: x[1])
    P('== Part A. Saved-snapshot facts (2026-12-30) ==')
    P(f"leaderboard: {len(tasks)} tasks x {len(models)} models = {len(tasks)*len(models)} cells; "
      f"dataset repos={len(meta['tasks'])}")
    P(f"overall model-mean success={st.mean([m['avg_success_rate'] for m in models]):.2f}%; "
      f"Top1={models[0]['model_name']} {models[0]['avg_success_rate']:.1f}%")
    P('hardest 5 tasks by model-mean success:')
    for t, mu, mx, du in task_rows[:5]:
        P(f'  {t}: mean={mu:.2f}% best={mx:.2f}% avg_dur={du:.1f}s')
    P('easiest 3 tasks by model-mean success:')
    for t, mu, mx, du in task_rows[-3:]:
        P(f'  {t}: mean={mu:.2f}% best={mx:.2f}% avg_dur={du:.1f}s')

    agg = pose['aggregate']
    speeds = agg['speed_quantiles']
    smax = agg['speed_max']
    dt = 1.0 / 30.0
    chunk_s = 16 * dt
    P('\npose sample (9600 frames from 32 tasks, 3 windows x 100 rows):')
    P(f"  speed quantiles(m/s)={speeds}; max={smax:.4f}; median={agg['speed_median']:.4f}")
    P(f"  static<0.02={agg['static_frac_lt_0.02']*100:.1f}% slow<0.05={agg['slow_frac_lt_0.05']*100:.1f}% "
      f"fast>0.2={agg['fast_frac_gt_0.2']*100:.1f}%")
    P(f"  action-state position mismatch median={pose['tasks']['Hang the Cup']['action_state_pos_mm']:.2f}mm "
      f"(range over tasks: {min(v['action_state_pos_mm'] for v in pose['tasks'].values()):.2f}-"
      f"{max(v['action_state_pos_mm'] for v in pose['tasks'].values()):.2f}mm)")
    P(f"  one policy chunk = 16 ticks @30Hz = {chunk_s*1000:.0f}ms; one tick = {dt*1000:.1f}ms")
    P('  open-loop displacement in one chunk / one tick / reaction budget (policy ~1s, TabTabTab):')
    P(f"    median speed: chunk={speeds[2]*chunk_s*1000:.1f}mm tick={speeds[2]*dt*1000:.1f}mm 1s={speeds[2]*1000:.1f}mm")
    P(f"    p90 speed:    chunk={speeds[4]*chunk_s*1000:.1f}mm tick={speeds[4]*dt*1000:.1f}mm 1s={speeds[4]*1000:.1f}mm")
    P(f"    max speed:    chunk={smax*chunk_s*1000:.1f}mm tick={smax*dt*1000:.1f}mm 1s={smax*1000:.1f}mm")
    P(f"  multi-link shield literature CPU p99=2.2ms = {2.2/(dt*1000)*100:.1f}% of a 33.3ms tick; "
      f"10ms = {10/(dt*1000)*100:.1f}%")

    P('\nsingle-task paired A/B MDE (binary success, alpha=.05, power=.80):')
    P('  p    rho   n=100/arm n=200/arm n=400/arm  n needed for 5pp / 8pp')
    for p in (0.20, 0.25, 0.30):
        for rho in (0.4, 0.7):
            m100 = paired_mde_pp(p, 100, rho)
            m200 = paired_mde_pp(p, 200, rho)
            m400 = paired_mde_pp(p, 400, rho)
            n5 = paired_n(p, 5.0, rho)
            n8 = paired_n(p, 8.0, rho)
            P(f'  {p:.2f} {rho:.1f}   {m100:7.1f}pp {m200:7.1f}pp {m400:7.1f}pp   {n5:5d} / {n8:5d}')


# ---------------------------------------------------------------------------
# Part B: synthetic 2-D tabletop simulator (NO real-robot claim)
# ---------------------------------------------------------------------------

WORKSPACE = (0.0, 0.58, -0.32, 0.32)  # xmin xmax ymin ymax
R_ROBOT = 0.022
R_TARGET = 0.018
R_HUMAN = 0.050
SHIELD_MARGIN = 0.015
PLAN_MARGIN = 0.020
DT = 1.0 / 30.0
CHUNK = 16
V_MAX = 0.26
MAX_TICKS = 600
GRID = 0.035


def dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


def seg_point_dist(ax, ay, bx, by, px, py):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    vv = vx * vx + vy * vy
    if vv < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / vv))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


class Scenario:
    def __init__(self, seed):
        rng = random.Random(seed)
        self.start = (0.06, -0.23 + rng.uniform(-0.03, 0.03))
        self.target = (0.20 + rng.uniform(-0.03, 0.03), 0.02 + rng.uniform(-0.06, 0.06))
        self.goal = (0.47 + rng.uniform(-0.03, 0.03), 0.20 + rng.uniform(-0.05, 0.05))
        self.obstacles = []
        tries = 0
        while len(self.obstacles) < 5 and tries < 200:
            tries += 1
            x = rng.uniform(0.12, 0.48)
            y = rng.uniform(-0.25, 0.25)
            r = rng.uniform(0.028, 0.047)
            if dist(x, y, *self.start) < 0.11:
                continue
            if dist(x, y, *self.target) < 0.10:
                continue
            if dist(x, y, *self.goal) < 0.10:
                continue
            if any(dist(x, y, ox, oy) < r + orr + 0.022 for ox, oy, orr in self.obstacles):
                continue
            self.obstacles.append((x, y, r))
        # moving human hand: crossing vertical/horizontal corridor
        self.human_vertical = rng.random() < 0.55
        if self.human_vertical:
            self.hx0 = rng.uniform(0.25, 0.38)
            self.hy0 = -0.36
            self.hvx, self.hvy = 0.0, rng.uniform(0.20, 0.32)
        else:
            self.hx0 = -0.05
            self.hy0 = rng.uniform(-0.10, 0.10)
            self.hvx, self.hvy = rng.uniform(0.22, 0.36), 0.0
        self.human_start_t = rng.uniform(0.8, 2.6)

    def human_at(self, t):
        tt = max(0.0, t - self.human_start_t)
        return (self.hx0 + self.hvx * tt, self.hy0 + self.hvy * tt)

    def human_active(self, t):
        hx, hy = self.human_at(t)
        return (-0.15 <= hx <= 0.75) and (-0.45 <= hy <= 0.45) and t >= self.human_start_t


def collision_free_static(x, y, sc, margin, robot_r):
    for ox, oy, orr in sc.obstacles:
        if dist(x, y, ox, oy) < robot_r + orr + margin:
            return False
    xmin, xmax, ymin, ymax = WORKSPACE
    if not (xmin + robot_r + margin * 0.5 <= x <= xmax - robot_r - margin * 0.5 and
            ymin + robot_r + margin * 0.5 <= y <= ymax - robot_r - margin * 0.5):
        return False
    return True


def build_grid(sc, holding):
    robot_r = R_ROBOT + (0.010 if holding else 0.0)
    xmin, xmax, ymin, ymax = WORKSPACE
    nx = int((xmax - xmin) / GRID) + 1
    ny = int((ymax - ymin) / GRID) + 1
    free = [[False] * ny for _ in range(nx)]
    for i in range(nx):
        x = xmin + i * GRID
        for j in range(ny):
            y = ymin + j * GRID
            free[i][j] = collision_free_static(x, y, sc, PLAN_MARGIN, robot_r)
    return free, nx, ny


def astar(sc, start, goal, holding, human=None):
    human_r = R_HUMAN + 0.028 if human is not None else 0.0
    robot_r = R_ROBOT + (0.010 if holding else 0.0)
    free, nx, ny = build_grid(sc, holding)
    xmin, xmax, ymin, ymax = WORKSPACE

    def to_cell(p):
        i = max(0, min(nx - 1, int(round((p[0] - xmin) / GRID))))
        j = max(0, min(ny - 1, int(round((p[1] - ymin) / GRID))))
        return i, j

    def cell_ok(i, j):
        if not (0 <= i < nx and 0 <= j < ny) or not free[i][j]:
            return False
        if human is not None:
            x = xmin + i * GRID
            y = ymin + j * GRID
            if dist(x, y, *human) < robot_r + human_r:
                return False
        return True

    s = to_cell(start)
    g = to_cell(goal)
    if not cell_ok(*g):
        # nearest free cell around goal
        best = None
        for di in range(-3, 4):
            for dj in range(-3, 4):
                ii, jj = g[0] + di, g[1] + dj
                if cell_ok(ii, jj):
                    d = di * di + dj * dj
                    if best is None or d < best[0]:
                        best = (d, ii, jj)
        if best is None:
            return None
        g = (best[1], best[2])
    if not cell_ok(*s):
        return None

    openq = [(0.0, s)]
    gscore = {s: 0.0}
    parent = {}
    neigh = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
             (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
    while openq:
        _, cur = heapq.heappop(openq)
        if cur == g:
            path = []
            while cur in parent:
                path.append((xmin + cur[0] * GRID, ymin + cur[1] * GRID))
                cur = parent[cur]
            path.append((xmin + cur[0] * GRID, ymin + cur[1] * GRID))
            path.reverse()
            return path
        ci, cj = cur
        for di, dj, cost in neigh:
            ni, nj = ci + di, cj + dj
            if not cell_ok(ni, nj):
                continue
            if di != 0 and dj != 0:
                if not cell_ok(ci + di, cj) or not cell_ok(ci, cj + dj):
                    continue
            ng = gscore[cur] + cost
            if ng < gscore.get((ni, nj), 1e18):
                gscore[(ni, nj)] = ng
                parent[(ni, nj)] = cur
                h = math.hypot(g[0] - ni, g[1] - nj)
                heapq.heappush(openq, (ng + h, (ni, nj)))
    return None


def rollout(seed, use_hierarchy, use_shield):
    sc = Scenario(seed)
    rng = random.Random(seed * 7919 + 17)
    p = list(sc.start)
    phase = 'approach'  # approach -> grasp -> transport -> place
    holding = False
    grasp_ticks = 0
    place_ticks = 0
    path = None
    path_i = 0
    chunk_bias = (0.0, 0.0)
    chunk_left = 0
    last_replan_t = 0.0
    replans = 0
    interventions = 0
    ticks = 0
    collided = False
    human_hit = False
    out_of_workspace = False
    t = 0.0
    path_len = 0.0
    prev = tuple(p)
    stuck_ticks = 0
    last_progress_pos = tuple(p)
    last_progress_t = 0.0
    shield_hold = 0

    def goal_pos():
        return sc.target if phase in ('approach', 'grasp') else sc.goal

    while ticks < MAX_TICKS:
        ticks += 1
        # update phase transitions
        gx, gy = goal_pos()
        if phase == 'approach':
            if dist(p[0], p[1], *sc.target) <= 0.030:
                phase = 'grasp'
                grasp_ticks = 0
        elif phase == 'grasp':
            grasp_ticks += 1
            if grasp_ticks >= 4:
                holding = True
                phase = 'transport'
                path = None
        elif phase == 'transport':
            if dist(p[0], p[1], *sc.goal) <= 0.032:
                phase = 'place'
                place_ticks = 0
        elif phase == 'place':
            place_ticks += 1
            if place_ticks >= 4:
                # success unless forbidden collision already happened
                if not collided and not human_hit and not out_of_workspace:
                    return {
                        'success': 1, 'collision': int(collided), 'human': int(human_hit),
                        'replans': replans, 'interventions': interventions,
                        'ticks': ticks, 'path_len': path_len,
                    }
                break

        # hierarchy: recompute symbolic phase if stuck / no progress
        if use_hierarchy:
            if ticks % CHUNK == 1 or path is None or (t - last_replan_t) > 2.0 * CHUNK * DT:
                human_now = sc.human_at(t) if sc.human_active(t) else None
                new_path = astar(sc, tuple(p), goal_pos(), holding, human_now)
                replans += 1
                last_replan_t = t
                if new_path and len(new_path) >= 2:
                    path = new_path
                    path_i = 1
                else:
                    path = None
            # guard-triggered replanning if shield kept intervening
            if use_shield and shield_hold >= 8 and ticks % 4 == 0:
                human_now = sc.human_at(t) if sc.human_active(t) else None
                new_path = astar(sc, tuple(p), goal_pos(), holding, human_now)
                if new_path:
                    path = new_path
                    path_i = 1
                    replans += 1
                shield_hold = 0
        # stuck/backtrack for hierarchy: progress monitor
        if use_hierarchy and (t - last_progress_t) > 2.2 and dist(p[0], p[1], *last_progress_pos) < 0.025:
            human_now = sc.human_at(t) if sc.human_active(t) else None
            new_path = astar(sc, tuple(p), goal_pos(), holding, human_now)
            if new_path and len(new_path) >= 2:
                # choose a side-step waypoint around current blockage
                path = new_path
                path_i = min(len(new_path) - 1, 2 + rng.randrange(0, 2))
                replans += 1
            last_progress_t = t
            last_progress_pos = tuple(p)
        if dist(p[0], p[1], *last_progress_pos) > 0.04:
            last_progress_t = t
            last_progress_pos = tuple(p)

        # nominal action for current chunk
        if chunk_left <= 0:
            chunk_left = CHUNK
            # per-chunk policy noise / bias (approximation of VLA error & direction reversal)
            ang = rng.gauss(0.0, 0.16)
            mag = abs(rng.gauss(0.0, 0.12))
            chunk_bias = (mag * math.cos(ang), mag * math.sin(ang))
        chunk_left -= 1

        if phase in ('grasp', 'place'):
            vx = vy = 0.0
        elif use_hierarchy and path is not None:
            # follow geometric path with small tracking noise + chunk bias
            if path_i >= len(path) - 1:
                path_i = len(path) - 1
            while path_i < len(path) - 1 and dist(p[0], p[1], *path[path_i]) < 0.025:
                path_i += 1
            wx, wy = path[path_i]
            dx, dy = wx - p[0], wy - p[1]
            nd = math.hypot(dx, dy)
            if nd < 1e-9:
                vx, vy = 0.0, 0.0
            else:
                sp = V_MAX * rng.uniform(0.75, 1.0)
                vx, vy = sp * dx / nd, sp * dy / nd
                # small cross-track noise, scaled per tick (not per chunk)
                vx += rng.gauss(0.0, 0.015)
                vy += rng.gauss(0.0, 0.015)
        else:
            # flat policy: straight to current goal + chunk-level bias, no obstacle reasoning
            dx, dy = gx - p[0], gy - p[1]
            nd = math.hypot(dx, dy)
            if nd < 1e-9:
                vx = vy = 0.0
            else:
                sp = V_MAX * (0.85 + chunk_bias[0] * 0.5)
                vx = sp * dx / nd + chunk_bias[0] * 0.45
                vy = sp * dy / nd + chunk_bias[1] * 0.45

        # limit nominal speed
        sp = math.hypot(vx, vy)
        if sp > V_MAX * 1.15:
            vx *= V_MAX * 1.15 / sp
            vy *= V_MAX * 1.15 / sp

        cmd_vx, cmd_vy = vx, vy
        robot_r = R_ROBOT + (0.010 if holding else 0.0)

        if use_shield:
            # per-tick collision shield: evaluate a 6-step (200 ms) lookahead
            # against static clutter/table and the linearly predicted human hand.
            # Minimal intervention: prefer nominal command, then slow down, then
            # rotate away, then hold/retreat.
            horizon = 6

            def path_ok(vx, vy):
                for k in range(1, horizon + 1):
                    nx_ = p[0] + vx * DT * k
                    ny_ = p[1] + vy * DT * k
                    if not collision_free_static(nx_, ny_, sc, SHIELD_MARGIN, robot_r):
                        return False
                    tk = t + DT * k
                    if sc.human_active(tk):
                        hx, hy = sc.human_at(tk)
                        if dist(nx_, ny_, hx, hy) < robot_r + R_HUMAN + SHIELD_MARGIN + 0.01:
                            return False
                return True

            chosen = None
            if path_ok(cmd_vx, cmd_vy):
                chosen = (cmd_vx, cmd_vy)
            else:
                interventions += 1
                shield_hold += 1
                # radial scaling of nominal command (slow near obstacle)
                for alpha in (0.7, 0.45, 0.25, 0.1, 0.0):
                    if path_ok(cmd_vx * alpha, cmd_vy * alpha):
                        chosen = (cmd_vx * alpha, cmd_vy * alpha)
                        break
                if chosen is None:
                    # rotate / swerve around hazard; prefer small angular deviation
                    base_ang = math.atan2(cmd_vy, cmd_vx) if (abs(cmd_vx) + abs(cmd_vy)) > 1e-9 else 0.0
                    for k in range(1, 13):
                        for sign in (1, -1):
                            a = base_ang + sign * k * (math.pi / 12)
                            for sp in (V_MAX, V_MAX * 0.6):
                                vx_, vy_ = sp * math.cos(a), sp * math.sin(a)
                                if path_ok(vx_, vy_):
                                    chosen = (vx_, vy_)
                                    break
                            if chosen is not None:
                                break
                        if chosen is not None:
                            break
                if chosen is None:
                    # retreat from predicted human if possible, else hold
                    retreat = None
                    if sc.human_active(t):
                        hx, hy = sc.human_at(t)
                        dx, dy = p[0] - hx, p[1] - hy
                        nn = math.hypot(dx, dy) or 1.0
                        for sp in (V_MAX, V_MAX * 0.6):
                            vx_, vy_ = sp * dx / nn, sp * dy / nn
                            if path_ok(vx_, vy_):
                                retreat = (vx_, vy_)
                                break
                    if retreat is not None:
                        chosen = retreat
                    elif path_ok(0.0, 0.0):
                        chosen = (0.0, 0.0)
                    else:
                        chosen = (0.0, 0.0)
            cmd_vx, cmd_vy = chosen
        else:
            shield_hold = 0

        # integrate with tracking error (small per-tick noise)
        p[0] += (cmd_vx + rng.gauss(0.0, 0.006)) * DT
        p[1] += (cmd_vy + rng.gauss(0.0, 0.006)) * DT
        path_len += dist(prev[0], prev[1], p[0], p[1])
        prev = tuple(p)
        t += DT
        if phase == 'grasp' and dist(p[0], p[1], *sc.target) > 0.065:
            phase = 'approach'
        if phase == 'place' and dist(p[0], p[1], *sc.goal) > 0.070:
            phase = 'transport'
            place_ticks = 0

        xmin, xmax, ymin, ymax = WORKSPACE
        if not (xmin + R_ROBOT <= p[0] <= xmax - R_ROBOT and ymin + R_ROBOT <= p[1] <= ymax - R_ROBOT):
            out_of_workspace = True
            collided = True
            break

        # physical collision with clutter
        for ox, oy, orr in sc.obstacles:
            if dist(p[0], p[1], ox, oy) < robot_r + orr:
                collided = True
                break
        if collided:
            break
        # physical collision with human
        if sc.human_active(t):
            hx, hy = sc.human_at(t)
            if dist(p[0], p[1], hx, hy) < robot_r + R_HUMAN:
                human_hit = True
                collided = True
                break

    return {
        'success': 0, 'collision': int(collided), 'human': int(human_hit),
        'replans': replans, 'interventions': interventions,
        'ticks': ticks, 'path_len': path_len,
    }


def summarize(results):
    n = len(results)
    succ = sum(r['success'] for r in results) / n
    coll = sum(r['collision'] for r in results) / n
    human = sum(r['human'] for r in results) / n
    repl = st.mean(r['replans'] for r in results)
    inter = st.mean(r['interventions'] for r in results)
    ticks = st.mean(r['ticks'] for r in results)
    plen = st.mean(r['path_len'] for r in results)
    return dict(success=succ, collision=coll, human=human, replans=repl,
                interventions=inter, ticks=ticks, path_len=plen)


def paired_ci(a, b):
    """Paired difference b-a mean and normal 95% CI (paired binary)."""
    n = len(a)
    diffs = [y - x for x, y in zip(a, b)]
    mu = st.mean(diffs)
    sd = st.stdev(diffs) if n > 1 else 0.0
    se = sd / math.sqrt(n)
    lo, hi = mu - 1.96 * se, mu + 1.96 * se
    return mu, lo, hi


def part_b(n_ep=900):
    P('\n== Part B. Synthetic tabletop mechanism check (NOT real-robot) ==')
    P(f'episodes per condition={n_ep}; paired common scenarios; dt={DT*1000:.2f}ms; '
      f'chunk={CHUNK} ticks={CHUNK*DT*1000:.1f}ms; max_ticks={MAX_TICKS}')
    conds = [
        ('flat-VLA', False, False),
        ('flat+shield(A.20)', False, True),
        ('hierarchy(A.21)', True, False),
        ('hier+shield', True, True),
    ]
    all_res = {}
    for name, h, s in conds:
        res = [rollout(seed, h, s) for seed in range(n_ep)]
        all_res[name] = res
        sm = summarize(res)
        P(f"{name:20s} success={sm['success']*100:5.1f}% collision={sm['collision']*100:5.1f}% "
          f"human_hit={sm['human']*100:4.1f}% replans={sm['replans']:4.1f} "
          f"interventions={sm['interventions']:5.1f} ticks={sm['ticks']:5.1f} "
          f"path_len={sm['path_len']:.2f}m")
    base = all_res['flat-VLA']
    print('\nPaired deltas vs flat-VLA (95% CI):')
    for name in ['flat+shield(A.20)', 'hierarchy(A.21)', 'hier+shield']:
        for metric in ('success', 'collision'):
            a = [r[metric] for r in base]
            b = [r[metric] for r in all_res[name]]
            mu, lo, hi = paired_ci(a, b)
            P(f'  {name:18s} {metric:9s} delta={mu*100:+5.1f}pp CI=[{lo*100:+5.1f},{hi*100:+5.1f}]pp')
    # interaction contrast: success(hier+shield) - success(hier) - success(flat+shield) + success(flat)
    hs = [r['success'] for r in all_res['hier+shield']]
    hh = [r['success'] for r in all_res['hierarchy(A.21)']]
    fs = [r['success'] for r in all_res['flat+shield(A.20)']]
    fl = [r['success'] for r in base]
    inter = [a - b - c + d for a, b, c, d in zip(hs, hh, fs, fl)]
    mu = st.mean(inter)
    se = st.stdev(inter) / math.sqrt(len(inter))
    P(f"  interaction contrast (hier+shield - hier - flat+shield + flat): "
      f"{mu*100:+.1f}pp CI=[{(mu-1.96*se)*100:+.1f},{(mu+1.96*se)*100:+.1f}]pp")

    # difficulty stratification by static clutter (same scenarios)
    P('\nBy static difficulty (number of obstacles intersecting straight-line tabletop corridors is fixed=5; '
      'report only fixed scenario groups): no extra split (avoid post-hoc cherry-picking).')


def main():
    os.makedirs('/tmp/opencode', exist_ok=True)
    part_a()
    part_b()
    OUT.write_text('\n'.join(LINES) + '\n', encoding='utf-8')
    P(f'\noutput saved to {OUT}')


if __name__ == '__main__':
    main()
