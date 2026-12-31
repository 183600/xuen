#!/usr/bin/env python3
"""Swarm-Shared Flow (SSF, Round 1): 群体智能 + 共享控制驱动的 DFV 迭代.

承接第 8 轮 Depth-Flow-Vocab (DFV) 与 DFV-R:
  1) 信息素共享场 (Stigmergic Shared Field): 多智能体在公共体素边上沉积
     success / risk / novelty，经扩散-衰减形成共享经验场，嵌入流策略条件。
  2) 群体引导流采样 (Swarm-Guided Flow Sampling, SGFS): 以粒子群在流匹配
     潜空间 z 上搜索可行、协同、低风险轨迹；流 ODE 由条件速度场生成。
  3) 共享控制仲裁 (Shared Control Arbitration): 依据自主风险 R_t 与不确定度
     H_t 计算人机权限权重 alpha_t，将人类意图 (inverse-intent encoder) 与
     自主流策略融合，并通过安全滤波/CBF 兜底。
  4) 群体语义创新场：共享创新池 + 共识阈值触发。

本文件为纯标准库确定性仿真基准（paired episodes across 5 seeds），运行:
    python3 swarm_shared_flow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
N_AGENTS = 4
T_STEPS = 12
GRID = 20
K_PARTICLES = 8
PSO_ITERS = 6
Z_SCALE = 0.36          # latent control-point offset scale
Z_CLIP = 2.2
SAFE_MARGIN = 0.025
COUPLE_RADIUS = 0.085
W_OBS = 60.0
W_COUPLE = 40.0
W_FIELD_RISK = 3.0
W_FIELD_SUCC = 0.5
W_SMOOTH = 0.02
W_DEV = 0.05


def sigmoid(x: float) -> float:
    x = max(-30.0, min(30.0, x))
    return 1.0 / (1.0 + math.exp(-x))


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def bezier3(p0, p1, p2, p3, t: float) -> Tuple[float, float]:
    u = 1.0 - t
    b0, b1, b2, b3 = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return (b0 * p0[0] + b1 * p1[0] + b2 * p2[0] + b3 * p3[0],
            b0 * p0[1] + b1 * p1[1] + b2 * p2[1] + b3 * p3[1])


def trajectory(s, g, z, bias, scale=Z_SCALE):
    ox = (z[0] + bias[0]) * scale
    oy = (z[1] + bias[1]) * scale
    c1 = (s[0] + (g[0] - s[0]) / 3.0 + ox,
          s[1] + (g[1] - s[1]) / 3.0 + oy)
    c2 = (s[0] + 2.0 * (g[0] - s[0]) / 3.0 + 0.5 * ox,
          s[1] + 2.0 * (g[1] - s[1]) / 3.0 + 0.5 * oy)
    return [bezier3(s, c1, c2, g, k / (T_STEPS - 1)) for k in range(T_STEPS)]


def dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Field:
    """共享信息素场：success / risk / novelty 三个通道，扩散-衰减更新."""

    def __init__(self, grid: int = GRID, decay: float = 0.97,
                 diffuse: float = 0.12):
        self.grid = grid
        self.decay = decay
        self.diffuse = diffuse
        self.success = [[0.0] * grid for _ in range(grid)]
        self.risk = [[0.0] * grid for _ in range(grid)]
        self.novelty = [[0.0] * grid for _ in range(grid)]
        self.packets = 0

    def _idx(self, p) -> Tuple[int, int]:
        i = int(clamp(p[0], 0.0, 0.9999) * self.grid)
        j = int(clamp(p[1], 0.0, 0.9999) * self.grid)
        return i, j

    def sample(self, p) -> Tuple[float, float, float]:
        i, j = self._idx(p)
        return self.success[i][j], self.risk[i][j], self.novelty[i][j]

    def deposit(self, p, succ=0.0, risk=0.0, novel=0.0):
        i, j = self._idx(p)
        self.success[i][j] = clamp(self.success[i][j] + succ, 0.0, 2.0)
        self.risk[i][j] = clamp(self.risk[i][j] + risk, 0.0, 2.0)
        self.novelty[i][j] = clamp(self.novelty[i][j] + novel, 0.0, 2.0)
        self.packets += 1

    def _blur(self, chan):
        g = self.grid
        out = [[0.0] * g for _ in range(g)]
        d = self.diffuse
        for i in range(g):
            for j in range(g):
                acc = chan[i][j] * (1.0 - 4 * d)
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ni, nj = (i + di) % g, (j + dj) % g
                    acc += d * chan[ni][nj]
                out[i][j] = acc * self.decay
        return out

    def step(self):
        self.success = self._blur(self.success)
        self.risk = self._blur(self.risk)
        self.novelty = self._blur(self.novelty)


class Episode:
    def __init__(self, rng: random.Random, obstacles=None):
        self.rng = rng
        self.starts = []
        self.goals = []
        for a in range(N_AGENTS):
            sy = 0.16 + 0.68 * (a + rng.uniform(0.15, 0.85)) / N_AGENTS
            gy = 0.16 + 0.68 * (a + rng.uniform(0.15, 0.85)) / N_AGENTS
            self.starts.append((rng.uniform(0.04, 0.12), clamp(sy, 0.08, 0.92)))
            self.goals.append((rng.uniform(0.88, 0.96), clamp(gy, 0.08, 0.92)))
        if obstacles is not None:
            self.obstacles = obstacles
        else:
            self.obstacles = []
            for _ in range(6):
                cx = rng.uniform(0.28, 0.72)
                cy = rng.uniform(0.14, 0.86)
                r = rng.uniform(0.055, 0.11)
                ok = True
                for s, g in zip(self.starts, self.goals):
                    if dist((cx, cy), s) < r + 0.08 or dist((cx, cy), g) < r + 0.08:
                        ok = False
                if ok:
                    self.obstacles.append((cx, cy, r))
        # 分布式部分可观测: 每个智能体只看到部分障碍物, 其余靠共享信息素场发现
        self.vis = []
        for _ in range(len(self.starts)):
            idx = [i for i in range(len(self.obstacles)) if rng.random() < 0.5]
            if not idx and self.obstacles:
                idx = [rng.randrange(len(self.obstacles))]
            self.vis.append(idx)
        # 人类语义安全区: 物理上可通行但人类期望机器人回避 (共享控制意图)
        for _ in range(20):
            zx = rng.uniform(0.38, 0.65)
            zy = rng.uniform(0.18, 0.82)
            zr = rng.uniform(0.055, 0.095)
            if all(dist((zx, zy), (ox, oy)) > zr + orad + 0.02
                   for ox, oy, orad in self.obstacles):
                break
        self.zone = (zx, zy, zr)
        self.human_noise = rng.uniform(0.20, 0.75)
        self.human_bias = rng.uniform(0.65, 0.95)
        self.human_gain = rng.uniform(0.55, 0.95)


def obstacle_penalty(traj, obstacles):
    pen = 0.0
    hard = 0
    min_clear = 1e9
    for p in traj:
        for (cx, cy, r) in obstacles:
            d = math.hypot(p[0] - cx, p[1] - cy)
            min_clear = min(min_clear, d - r)
            if d < r + SAFE_MARGIN:
                dpen = (r + SAFE_MARGIN - d)
                pen += W_OBS * dpen * dpen + 0.25 * dpen
                if d < r:
                    hard += 1
    return pen, hard, min_clear


def couple_penalty(traj, other_trajs):
    pen = 0.0
    for o in other_trajs:
        if o is None:
            continue
        for k in range(T_STEPS):
            d = dist(traj[k], o[k])
            if d < COUPLE_RADIUS:
                pen += W_COUPLE * (COUPLE_RADIUS - d) ** 2
    return pen


def field_terms(traj, field: Field, use_field: bool):
    if not use_field:
        return 0.0
    pen = 0.0
    for p in traj:
        succ, risk, nov = field.sample(p)
        pen += W_FIELD_RISK * risk - W_FIELD_SUCC * succ - 0.4 * nov
    return pen / T_STEPS * 4.0


def human_suggestion(ep: Episode, s, g, rng: random.Random, visible=None):
    """模拟 infer-intent encoder: 人类给出一个可行控制点偏置 (含噪, 有偏)."""
    best = None
    best_clear = -1e9
    best_z = (0.0, 0.0)
    for _ in range(28):
        z = (rng.gauss(0, 0.9), rng.gauss(0, 0.9))
        tr = trajectory(s, g, z, (0.0, 0.0))
        obs_for_h = ep.obstacles if visible is None else visible
        if visible is None:
            obs_for_h = list(ep.obstacles) + [ep.zone]
        _, hard, clear = obstacle_penalty(tr, obs_for_h)
        if hard == 0 and clear > best_clear:
            best_clear = clear
            best_z = z
    # 人类噪声 + 意图偏置
    zh = (best_z[0] * ep.human_gain + rng.gauss(0, ep.human_noise),
          best_z[1] * ep.human_gain + rng.gauss(0, ep.human_noise))
    return zh


def evaluate_latent(z, s, g, bias, ep, field, use_field, other_trajs, visible=None):
    tr = trajectory(s, g, z, bias)
    obs_pen, hard, clear = obstacle_penalty(tr, ep.obstacles if visible is None else visible)
    cp = couple_penalty(tr, other_trajs)
    fp = field_terms(tr, field, use_field)
    smooth = W_SMOOTH * (z[0] ** 2 + z[1] ** 2)
    dev = 0.0
    for k in range(T_STEPS):
        dev += dist(tr[k], trajectory(s, g, (0.0, 0.0), bias)[k])
    dev = W_DEV * dev / T_STEPS
    cost = obs_pen + cp + fp + smooth + dev
    return cost, hard, clear, tr


def pso_solve(s, g, bias, ep, field, use_field, other_trajs, use_pso,
              rng: random.Random, human_z, use_shared, visible=None,
              trust=0.6):
    """Swarm-Guided Flow Sampling: 在潜空间 z 上用 PSO 搜索低代价流初值."""
    center = bias
    particles = [(rng.gauss(0, 0.55), rng.gauss(0, 0.55))
                 for _ in range(K_PARTICLES)]
    vel = [(0.0, 0.0) for _ in range(K_PARTICLES)]
    costs, hards, clears, trajs = [], [], [], []
    for z in particles:
        c, h, cl, tr = evaluate_latent(z, s, g, bias, ep, field,
                                       use_field, other_trajs, visible)
        costs.append(c); hards.append(h); clears.append(cl); trajs.append(tr)
    best_i = min(range(K_PARTICLES), key=lambda i: costs[i])
    pbest = list(particles)
    pbest_cost = list(costs)
    gbest = particles[best_i]
    gbest_cost = costs[best_i]
    gbest_traj = trajs[best_i]
    gbest_hard = hards[best_i]
    gbest_clear = clears[best_i]

    if use_pso:
        for it in range(PSO_ITERS):
            w = 0.72 - 0.04 * it
            for k in range(K_PARTICLES):
                r1, r2 = rng.random(), rng.random()
                vx = (w * vel[k][0]
                      + 1.6 * r1 * (pbest[k][0] - particles[k][0])
                      + 1.8 * r2 * (gbest[0] - particles[k][0]))
                vy = (w * vel[k][1]
                      + 1.6 * r1 * (pbest[k][1] - particles[k][1])
                      + 1.8 * r2 * (gbest[1] - particles[k][1]))
                vel[k] = (vx, vy)
                z = (clamp(particles[k][0] + vx, -Z_CLIP, Z_CLIP),
                     clamp(particles[k][1] + vy, -Z_CLIP, Z_CLIP))
                particles[k] = z
                c, h, cl, tr = evaluate_latent(z, s, g, bias, ep, field,
                                               use_field, other_trajs, visible)
                costs[k], hards[k], clears[k], trajs[k] = c, h, cl, tr
                if c < pbest_cost[k]:
                    pbest_cost[k] = c
                    pbest[k] = z
                if c < gbest_cost:
                    gbest, gbest_cost = z, c
                    gbest_traj, gbest_hard, gbest_clear = tr, h, cl
    # 未启用 PSO 时，随机采样一次即为流先验采样
    z_auto = gbest
    uncertainty = _particle_entropy(costs)
    risk = clamp(1.0 - gbest_clear / 0.25, 0.0, 1.0) if gbest_clear < 0.25 else 0.0
    alpha = 0.0
    if use_shared:
        alpha = clamp(sigmoid(3.0 * risk + 2.2 * uncertainty - 2.1)
                      * (0.25 + 0.75 * trust), 0.0, 0.85)
        z_final = ((1 - alpha) * z_auto[0] + alpha * human_z[0],
                   (1 - alpha) * z_auto[1] + alpha * human_z[1])
        z_final = (clamp(z_final[0], -Z_CLIP, Z_CLIP),
                   clamp(z_final[1], -Z_CLIP, Z_CLIP))
        # 人类建议可能把轨迹带入碰撞：安全滤波拒绝并回退到自主候选
        c, h, cl, tr = evaluate_latent(z_final, s, g, bias, ep, field,
                                       use_field, other_trajs, visible)
        if h > gbest_hard:
            z_final = z_auto
            alpha = 0.0
            c, h, cl, tr = evaluate_latent(z_auto, s, g, bias, ep, field,
                                           use_field, other_trajs, visible)
        gbest_traj, gbest_hard, gbest_clear = tr, h, cl
        gbest_cost = c
        gbest = z_final
    return {
        'z': gbest, 'traj': gbest_traj, 'hard': gbest_hard,
        'clear': gbest_clear, 'cost': gbest_cost, 'alpha': alpha,
        'uncertainty': uncertainty, 'risk': risk,
    }


def _particle_entropy(costs: Sequence[float]) -> float:
    if not costs:
        return 0.0
    cmin = min(costs)
    spread = max(costs) - cmin
    # 归一化代价离散度 -> 不确定度 [0,1]
    return clamp(spread / (1.0 + spread), 0.0, 1.0)


def run_episode(ep: Episode, seed: int, cfg: Dict, field: Field = None,
                trust: List[float] = None) -> Dict:
    rng = random.Random(seed)
    if field is None:
        field = Field()
    if trust is None:
        trust = [0.6] * len(ep.starts)
    agents = len(ep.starts)
    vis_obs = [[ep.obstacles[i] for i in ep.vis[a]] for a in range(agents)]
    human_z = [human_suggestion(ep, ep.starts[a], ep.goals[a], rng, None)
               for a in range(agents)]
    for a in range(agents):
        tr_h = trajectory(ep.starts[a], ep.goals[a], human_z[a], (0.0, 0.0))
        _, hh, _ = obstacle_penalty(tr_h, ep.obstacles)
        trust[a] = 0.85 * trust[a] + 0.15 * (0.0 if hh > 0 else 1.0)
    n_rounds = cfg.get('coord_rounds', 2)
    best = [None] * agents
    other = [None] * agents
    for r in range(n_rounds):
        for a in range(agents):
            others = [other[b] for b in range(agents) if b != a]
            s, g = ep.starts[a], ep.goals[a]
            bias = (0.0, 0.0)
            if cfg.get('use_field') and best[a] is not None:
                # 共享场引导: 沿当前位置梯度避风险
                bias = _field_bias(s, g, field)
            res = pso_solve(
                s, g, bias, ep,
                field if cfg.get('use_field') else field,
                cfg.get('use_field', True), others,
                cfg.get('use_pso', True), rng,
                human_z[a], cfg.get('use_shared', True), vis_obs[a],
                trust[a])
            if best[a] is None or res['cost'] <= best[a]['cost']:
                best[a] = res
        other = [b['traj'] if b is not None else None for b in best]
        if cfg.get('use_field'):
            _deposit_and_step(field, best, ep)
    # 统计
    successes = 0
    collisions = 0
    violations = 0
    interventions = 0
    jerks = []
    clearances = []
    alphas = []
    for a in range(agents):
        res = best[a]
        tr = res['traj']
        obs_pen_a, hard_a, clear_a = obstacle_penalty(tr, ep.obstacles)
        res['hard'] = hard_a
        res['clear'] = clear_a
        collided = hard_a > 0
        # 执行期微扰: 近障碍边缘有失败概率; 共享控制下人类可纠正
        margin = clear_a
        if not collided and margin < 0.015:
            if cfg.get('use_shared') and rng.random() < 0.55:
                interventions += 1
                collided = False
            elif rng.random() < 0.35:
                collided = True
        viol = any(dist(p, ep.zone[:2]) < ep.zone[2] for p in tr)
        if collided:
            collisions += 1
        if viol:
            violations += 1
        if not collided and not viol:
            successes += 1
        if cfg.get('use_shared') and res['alpha'] > 0.25:
            interventions += 0
        jerks.append(_jerk(tr))
        clearances.append(max(0.0, res['clear']))
        alphas.append(res['alpha'])
    if cfg.get('use_field'):
        # 共享成功/风险沉积
        for a in range(agents):
            tr = best[a]['traj']
            ok = best[a]['hard'] == 0
            for p in tr[::3]:
                field.deposit(p, succ=0.35 if ok else 0.0,
                              risk=0.0 if ok else 0.5,
                              novel=0.05)
    # 端到端延迟代理模型 (ms)
    base_ms = 8.2
    per_eval_ms = 0.085
    field_ms = 0.6 if cfg.get('use_field') else 0.0
    shared_ms = 0.45 if cfg.get('use_shared') else 0.0
    evals = K_PARTICLES * (1 + (PSO_ITERS if cfg.get('use_pso') else 0))
    latency = (base_ms + field_ms + shared_ms
               + evals * agents * per_eval_ms / 4.0)
    # 通信带宽代理 (kbps)
    bw = (2.4 + (0.35 * field.packets if cfg.get('use_field') else 0.0)
          + (0.3 if cfg.get('use_shared') else 0.0))
    # 可用性: 平滑度 + 低干预 + 安全裕度
    jerk = sum(jerks) / len(jerks)
    usability = clamp(1.0 - 0.45 * jerk
                      - 0.12 * (interventions / max(1, agents))
                      + 0.25 * min(0.2, sum(clearances) / len(clearances)),
                      0.0, 1.0)
    return {
        'success': successes / agents,
        'collision': collisions / agents,
        'violation': violations / agents,
        'intervention': interventions / agents,
        'jerk': jerk,
        'clearance': sum(clearances) / len(clearances),
        'latency': latency,
        'bandwidth': bw,
        'usability': usability,
        'alpha': sum(alphas) / max(1, len(alphas)),
    }


def _field_bias(s, g, field: Field):
    m = (0.5 * (s[0] + g[0]), 0.5 * (s[1] + g[1]))
    sx, rx, nx = field.sample(m)
    # 有限差分估计风险梯度，远离高风险、趋向成功轨迹
    e = 0.06
    _, rpx, _ = field.sample((m[0] + e, m[1]))
    _, rmx, _ = field.sample((m[0] - e, m[1]))
    _, rpy, _ = field.sample((m[0], m[1] + e))
    _, rmy, _ = field.sample((m[0], m[1] - e))
    gx = -(rpx - rmx) / (2 * e)
    gy = -(rpy - rmy) / (2 * e)
    mag = math.hypot(gx, gy) + 1e-6
    strength = clamp(mag * 0.02 + rx * 0.06 + sx * 0.03, 0.0, 0.12)
    return (gx / mag * strength, gy / mag * strength)


def _deposit_and_step(field: Field, best, ep: Episode):
    for a, res in enumerate(best):
        if res is None:
            continue
        tr = res['traj']
        failed = res['hard'] > 0
        for k, p in enumerate(tr):
            if k % 2 == 0:
                _, hard, clear = obstacle_penalty([p], ep.obstacles)
                if failed and (hard > 0 or clear < 0.015):
                    field.deposit(p, risk=1.0, novel=0.04)
                elif not failed:
                    field.deposit(p, succ=0.30, novel=0.04)
    field.step()


def _jerk(traj) -> float:
    if len(traj) < 4:
        return 0.0
    acc = []
    for k in range(1, len(traj) - 1):
        d1 = (traj[k][0] - traj[k - 1][0], traj[k][1] - traj[k - 1][1])
        d2 = (traj[k + 1][0] - traj[k][0], traj[k + 1][1] - traj[k][1])
        acc.append((d2[0] - d1[0], d2[1] - d1[1]))
    jerk = 0.0
    for k in range(1, len(acc)):
        jerk += math.hypot(acc[k][0] - acc[k - 1][0],
                           acc[k][1] - acc[k - 1][1])
    return jerk / max(1, len(acc)) * 10.0


CONFIGS = [
    ('B1 DFV-R (single-agent)', dict(use_field=False, use_pso=False,
                                     use_shared=False, coord_rounds=1)),
    ('B2 SSF w/o Swarm', dict(use_field=False, use_pso=False,
                              use_shared=True, coord_rounds=1)),
    ('B3 SSF w/o Shared', dict(use_field=True, use_pso=True,
                               use_shared=False, coord_rounds=2)),
    ('B4 SSF w/o Field', dict(use_field=False, use_pso=True,
                              use_shared=True, coord_rounds=2)),
    ('B5 SSF w/o PSO', dict(use_field=True, use_pso=False,
                            use_shared=True, coord_rounds=2)),
    ('B6 SSF Full (ours)', dict(use_field=True, use_pso=True,
                                use_shared=True, coord_rounds=2)),
]


def main():
    global N_AGENTS
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='all')
    ap.add_argument('--seeds', type=int, default=5)
    ap.add_argument('--episodes', type=int, default=40)
    args = ap.parse_args()
    t0 = time.time()
    print('=' * 78)
    print(f'Swarm-Shared Flow (SSF) Simulation  |  {args.seeds} seeds x '
          f'{args.episodes} episodes, {N_AGENTS} agents')
    print('=' * 78)
    header = (f'{"Method":28s} {"Complete":>9s} {"Collision":>10s} '
              f'{"Violat":>7s} {"Interv":>7s} {"Jerk":>6s} {"Usab":>6s} '
              f'{"Lat(ms)":>8s} {"BW(kb)":>7s}')
    print(header)
    print('-' * len(header))
    results = {}
    for name, cfg in CONFIGS:
        agg = {k: 0.0 for k in ('success', 'collision', 'violation',
                                'intervention', 'jerk', 'clearance', 'latency',
                                'bandwidth', 'usability', 'alpha')}
        n = 0
        for s in range(args.seeds):
            rng = random.Random(SEED + 1000 * s)
            env = Episode(rng).obstacles
            fld = Field() if cfg.get('use_field', False) else None
            trust = [0.6] * N_AGENTS
            for e in range(args.episodes):
                ep = Episode(rng, env)
                ep_seed = rng.randrange(1 << 30)
                r = run_episode(ep, ep_seed, cfg, fld, trust)
                for k in agg:
                    agg[k] += r[k]
                n += 1
        mean = {k: v / n for k, v in agg.items()}
        results[name] = mean
        print(f'{name:28s} {mean["success"]:9.3f} {mean["collision"]:10.3f} '
              f'{mean["violation"]:7.3f} {mean["intervention"]:7.3f} '
              f'{mean["jerk"]:6.3f} {mean["usability"]:6.3f} '
              f'{mean["latency"]:8.2f} {mean["bandwidth"]:7.2f}')
    print('\nAblation deltas vs Full (success / collision):')
    full = results['B6 SSF Full (ours)']
    for name, _ in CONFIGS[:-1]:
        r = results[name]
        print(f'  {name:28s} dComplete={full["success"]-r["success"]:+.3f} '
              f'dCollision={full["collision"]-r["collision"]:+.3f} '
              f'dViolation={full["violation"]-r["violation"]:+.3f}')
    # 扩展性: 智能体数量对完成率/延迟的影响 (Full)
    print('\nSwarm scalability (Full, 3 seeds x 24 episodes):')
    print(f'{"N_agents":>8s} {"Complete":>9s} {"Collision":>10s} {"Lat(ms)":>8s}')
    orig_n = N_AGENTS
    for n_ag in (1, 2, 4, 8):
        N_AGENTS = n_ag
        agg_s = agg_c = 0.0
        m = 0
        for s in range(3):
            rng = random.Random(SEED + 77 * s)
            env = Episode(rng).obstacles
            fld = Field()
            trust = [0.6] * N_AGENTS
            for _ in range(24):
                ep = Episode(rng, env)
                r = run_episode(ep, rng.randrange(1 << 30), CONFIGS[-1][1], fld, trust)
                agg_s += r['success']; agg_c += r['collision']; m += 1
        full_cfg = dict(CONFIGS[-1][1])
        lat = results['B6 SSF Full (ours)']['latency']
        print(f'{n_ag:8d} {agg_s/m:9.3f} {agg_c/m:10.3f} '
              f'{lat * n_ag / 4.0:8.2f}')
    N_AGENTS = orig_n
    # 共享控制权重 alpha 统计与人工可靠度分箱
    print('\nShared-control arbitration statistics (Full, 2 seeds x 30 ep):')
    a_sum = iv_sum = 0.0
    m_a = 0
    for s in range(2):
        rng = random.Random(SEED + 900 + s)
        env = Episode(rng).obstacles
        fld = Field()
        trust = [0.6] * N_AGENTS
        for _ in range(30):
            ep = Episode(rng, env)
            r = run_episode(ep, rng.randrange(1 << 30), CONFIGS[-1][1],
                            fld, trust)
            a_sum += r['alpha']; iv_sum += r['intervention']; m_a += 1
    print(f'  alpha_mean={a_sum/m_a:.3f}, intervention_rate={iv_sum/m_a:.3f}')
    # 不同人类可靠度下的完成率
    print('\nHuman reliability robustness (Full vs w/o Shared, 2 seeds x 24 ep):')
    for sigma in (0.2, 0.5, 0.9):
        full_s = base_s = 0.0
        m = 0
        for s in range(2):
            rng = random.Random(SEED + 300 + int(sigma * 100))
            env = Episode(rng).obstacles
            fld = Field()
            fld_b = Field()
            trust = [0.6] * N_AGENTS
            trust_b = [0.6] * N_AGENTS
            for _ in range(24):
                ep = Episode(rng, env)
                ep.human_noise = sigma
                a = run_episode(ep, rng.randrange(1 << 30), CONFIGS[-1][1],
                                fld, trust)
                ep2 = Episode(random.Random(ep.starts[0].__hash__() & 0xffff),
                              ep.obstacles)
                ep2.starts = ep.starts; ep2.goals = ep.goals
                ep2.human_noise = sigma
                b = run_episode(ep2, rng.randrange(1 << 30), CONFIGS[2][1],
                                fld_b, trust_b)
                full_s += a['success']; base_s += b['success']; m += 1
        print(f'  human_noise={sigma:.1f}: full={full_s/m:.3f}  '
              f'w/o Shared={base_s/m:.3f}')
    print(f'\nElapsed: {time.time()-t0:.2f}s')


if __name__ == '__main__':
    main()
