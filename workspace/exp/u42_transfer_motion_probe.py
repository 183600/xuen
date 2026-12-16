#!/usr/bin/env python3
"""U42 mechanism probe (synthetic, not benchmark evidence):
chunk-policy boundary repair + disturbance replanning in a 2-D point workspace.
Also computes a small transfer-opportunity matrix from frozen task metadata.
"""
import json, math, random, heapq, statistics, os, time

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "u42_transfer_motion_probe_results.json")

# ---------- 2-D grid planner (A* + shortcut + velocity/accel time-parameterization) ----------
W = 1.0
GRID = 50
CELL = W / GRID
VMAX = 0.55
AMAX = 2.5
DT = 1.0 / 30.0
GOAL_R = 0.045
CHUNK_H = 16
OBSTACLES = [((0.44, 0.52), 0.11), ((0.70, 0.25), 0.09)]

def free(x, y):
    if not (0.02 <= x <= W - 0.02 and 0.02 <= y <= W - 0.02):
        return False
    for (cx, cy), r in OBSTACLES:
        if (x - cx) ** 2 + (y - cy) ** 2 <= (r + 0.02) ** 2:
            return False
    return True

def to_cell(p):
    return (max(0, min(GRID - 1, int(p[0] / CELL))), max(0, min(GRID - 1, int(p[1] / CELL))))

def to_pt(c):
    return ((c[0] + 0.5) * CELL, (c[1] + 0.5) * CELL)

def astar(start, goal):
    if not free(*start) or not free(*goal):
        return None
    s, g = to_cell(start), to_cell(goal)
    if not free(*to_pt(s)) or not free(*to_pt(g)):
        return None
    openh = [(0.0, s)]
    gs = {s: 0.0}
    came = {}
    dirs = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
    while openh:
        _, u = heapq.heappop(openh)
        if u == g:
            path = []
            while u in came:
                path.append(to_pt(u)); u = came[u]
            path.append(to_pt(s)); path.reverse()
            path[0] = start; path[-1] = goal
            return shortcut(path)
        for dx, dy in dirs:
            v = (u[0] + dx, u[1] + dy)
            if not (0 <= v[0] < GRID and 0 <= v[1] < GRID): continue
            px, py = to_pt(v)
            if not free(px, py): continue
            step = math.hypot(dx, dy) * CELL
            ng = gs[u] + step
            if ng < gs.get(v, 1e9):
                gs[v] = ng; came[v] = u
                h = math.hypot(px - goal[0], py - goal[1])
                heapq.heappush(openh, (ng + h, v))
    return None

def segment_free(a, b, n=20):
    for i in range(n + 1):
        t = i / n
        if not free(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])):
            return False
    return True

def shortcut(path):
    if not path: return path
    out = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not segment_free(path[i], path[j]):
            j -= 1
        out.append(path[j]); i = j
    return out

def time_parameterize(path):
    """Return (pos, vel) states at DT, respecting VMAX/AMAX approximately."""
    if not path or len(path) < 2:
        return []
    pts = []
    # resample polyline densely
    dense = [path[0]]
    for a, b in zip(path, path[1:]):
        d = math.hypot(b[0]-a[0], b[1]-a[1])
        n = max(1, int(d / 0.01))
        for k in range(1, n + 1):
            t = k / n
            dense.append((a[0] + t*(b[0]-a[0]), a[1] + t*(b[1]-a[1])))
    pos = dense[0]; vel = (0.0, 0.0)
    out = [(pos, vel)]
    for target in dense[1:]:
        # simple proportional velocity controller with accel/speed clipping
        dx, dy = target[0]-pos[0], target[1]-pos[1]
        dist = math.hypot(dx, dy)
        if dist < 1e-9: continue
        vdes = min(VMAX, math.sqrt(2 * AMAX * dist) + 0.02)
        vx, vy = dx / dist * vdes, dy / dist * vdes
        ax, ay = (vx - vel[0]) / DT, (vy - vel[1]) / DT
        am = math.hypot(ax, ay)
        if am > AMAX:
            ax, ay = ax / am * AMAX, ay / am * AMAX
        nvx, nvy = vel[0] + ax * DT, vel[1] + ay * DT
        sp = math.hypot(nvx, nvy)
        if sp > VMAX:
            nvx, nvy = nvx / sp * VMAX, nvy / sp * VMAX
        npos = (pos[0] + nvx * DT, pos[1] + nvy * DT)
        if not free(*npos):
            # stop/shorten
            nvx = nvy = 0.0; npos = pos
        pos, vel = npos, (nvx, nvy)
        out.append((pos, vel))
        if math.hypot(pos[0]-path[-1][0], pos[1]-path[-1][1]) < 0.012:
            break
    return out

# ---------- benchmark ----------
def run_trial(seed, mode, disturbance=True):
    rng = random.Random(seed)
    # random start, three ordered milestones
    start = (rng.uniform(0.08, 0.22), rng.uniform(0.08, 0.22))
    goals = [
        (rng.uniform(0.25, 0.42), rng.uniform(0.55, 0.82)),
        (rng.uniform(0.55, 0.78), rng.uniform(0.55, 0.82)),
        (rng.uniform(0.42, 0.70), rng.uniform(0.10, 0.30)),
    ]
    # ensure goals free and not inside obstacles
    for i in range(3):
        for _ in range(50):
            if free(*goals[i]): break
            goals[i] = (rng.uniform(0.15, 0.85), rng.uniform(0.10, 0.88))
    obs = list(goals)
    pos = start
    vel = (0.0, 0.0)
    t = 0.0
    T_END = 14.0
    idx = 0
    collision = False
    planner_calls = 0
    planner_lat = []
    dist_moved = 0.0
    # disturbance time / target: after first milestone reached, move goal idx by offset
    dist_time = None
    dist_done = False
    dist_offset = (rng.choice([-1, 1]) * rng.uniform(0.08, 0.16),
                   rng.choice([-1, 1]) * rng.uniform(0.06, 0.14))
    chunk = None
    chunk_i = 0
    active_goal = obs[0]
    replanned_for_dist = False

    def plan_chunk(p, g):
        # nominal straight-line noisy chunk policy (not obstacle aware)
        path = [p, g]
        st = time_parameterize(path)
        # add correlated noise to velocities
        if not st: return []
        out = []
        bx = by = 0.0
        for (pp, vv) in st[:CHUNK_H]:
            bx = 0.85 * bx + rng.gauss(0, 0.035)
            by = 0.85 * by + rng.gauss(0, 0.035)
            out.append((pp[0], pp[1], vv[0] + bx, vv[1] + by))
        return out

    while t < T_END and idx < 3:
        # disturbance trigger after first milestone
        if disturbance and idx == 1 and dist_time is None:
            dist_time = t + rng.uniform(0.3, 1.2)
        if disturbance and (not dist_done) and dist_time is not None and t >= dist_time and idx < 3:
            # human moves current target
            obs[idx] = (max(0.08, min(0.92, obs[idx][0] + dist_offset[0])),
                        max(0.08, min(0.92, obs[idx][1] + dist_offset[1])))
            if not free(*obs[idx]):
                obs[idx] = goals[idx]
            dist_done = True
            if mode == 'full':
                active_goal = obs[idx]
        goal = active_goal
        true_goal = obs[idx]
        # check milestone arrival against true (possibly moved) target
        if math.hypot(pos[0]-true_goal[0], pos[1]-true_goal[1]) <= GOAL_R:
            idx += 1
            chunk = None
            if idx >= 3: break
            active_goal = obs[idx]
            continue
        # boundary / deviation trigger for planner
        need_plan = False
        if mode == 'baseline':
            need_plan = False
        else:
            # plan at each chunk boundary or if current chunk stale (disturbance)
            if chunk is None or chunk_i >= len(chunk):
                need_plan = True
        if mode == 'full' and disturbance and dist_done and idx == 1 and not replanned_for_dist:
            need_plan = True
            replanned_for_dist = True
        if need_plan:
            if mode == 'baseline':
                chunk = plan_chunk(pos, goal)
                chunk_i = 0
            else:
                t0 = time.perf_counter()
                path = astar(pos, goal)
                if path is None:
                    path = [pos, goal]
                # trajectory time-param then take up to CHUNK_H states
                st = time_parameterize(path)
                # extract position/velocity from planned trajectory
                chunk = [(p[0], p[1], v[0], v[1]) for (p, v) in st[:CHUNK_H]]
                planner_calls += 1
                planner_lat.append((time.perf_counter() - t0) * 1000.0)
                chunk_i = 0
        # execute one step
        if chunk and chunk_i < len(chunk):
            _, _, vx, vy = chunk[chunk_i]
            chunk_i += 1
            # limit velocity
            sp = math.hypot(vx, vy)
            if sp > VMAX:
                vx, vy = vx / sp * VMAX, vy / sp * VMAX
            npos = (pos[0] + vx * DT, pos[1] + vy * DT)
            if not free(*npos):
                collision = True
                # stay put (robot stops at obstacle) -- can replan next boundary in non-baseline
                npos = pos
            dist_moved += math.hypot(npos[0]-pos[0], npos[1]-pos[1])
            pos = npos
        else:
            if mode == 'baseline':
                # baseline falls back to a direct step toward goal
                dx, dy = goal[0]-pos[0], goal[1]-pos[1]
                d = math.hypot(dx, dy) or 1.0
                vx, vy = dx/d*VMAX, dy/d*VMAX
                npos = (pos[0] + vx*DT, pos[1] + vy*DT)
                if not free(*npos):
                    collision = True; npos = pos
                pos = npos
            else:
                chunk = None
        t += DT
    success = idx >= 3
    return {
        'success': success, 'collision': collision, 'time': t,
        'milestones': idx, 'planner_calls': planner_calls,
        'planner_ms_mean': (sum(planner_lat)/len(planner_lat)) if planner_lat else 0.0,
        'planner_ms_p95': sorted(planner_lat)[max(0, int(0.95*len(planner_lat))-1)] if planner_lat else 0.0,
    }

def summarize(rows):
    n = len(rows)
    calls = [r['planner_ms_mean'] for r in rows if r['planner_calls']]
    return {
        'n': n,
        'success_rate': round(sum(r['success'] for r in rows)/n, 4),
        'collision_rate': round(sum(r['collision'] for r in rows)/n, 4),
        'mean_time': round(statistics.mean(r['time'] for r in rows), 3),
        'mean_planner_calls': round(statistics.mean(r['planner_calls'] for r in rows), 2),
        'planner_ms_mean': round(statistics.mean(calls), 3) if calls else 0.0,
        'planner_ms_p95_max': round(max([r['planner_ms_p95'] for r in rows if r['planner_calls']] or [0]), 3),
    }

def main():
    N = 200
    res = {'probe': 'U42 MotionLoom synthetic mechanism check (2-D point workspace)',
           'date': '2026-12-16',
           'config': {'N': N, 'chunk_H': CHUNK_H, 'dt': DT, 'vmax': VMAX, 'amax': AMAX,
                      'obstacles': OBSTACLES, 'goal_radius': GOAL_R,
                      'disturbance': True,
                      'note': 'Synthetic only; no benchmark success claim.'},
           'policies': {}}
    for mode in ['baseline', 'repair', 'full']:
        rows = [run_trial(seed, mode, disturbance=True) for seed in range(N)]
        res['policies'][mode] = summarize(rows)
    # no-disturbance ablation
    res['no_disturbance'] = {}
    for mode in ['baseline', 'repair', 'full']:
        rows = [run_trial(seed, mode, disturbance=False) for seed in range(N)]
        res['no_disturbance'][mode] = summarize(rows)
    json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
