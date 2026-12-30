#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OAC-MW: 开源动作分块协作中间件 (Open-source Action-Chunk Middleware)
纯标准库实现，运行: python oac_mw_r7.py
"""
import math
import random
import hashlib
from collections import defaultdict

H = 3            # 动作块长度
GRID = 7         # 7x7 网格
CELL = {'R': (1, 0), 'L': (-1, 0), 'U': (0, -1), 'D': (0, 1), 'W': (0, 0)}


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def forward_dir(pos, goal):
    dx = goal[0] - pos[0]
    dy = goal[1] - pos[1]
    if dx == 0 and dy == 0:
        return (0, 0)
    if abs(dx) >= abs(dy) and dx != 0:
        return (1 if dx > 0 else -1, 0)
    return (0, 1 if dy > 0 else -1)


def rel_delta(pos, goal, sym):
    """相对动作：F=朝目标前进一步, B=后退, L/R=侧移, W=等待。"""
    f = forward_dir(pos, goal)
    if sym == 'F':
        return f
    if sym == 'B':
        return (-f[0], -f[1])
    if sym == 'W':
        return (0, 0)
    if sym == 'L':
        return (-f[1], f[0])
    if sym == 'R':
        return (f[1], -f[0])
    raise ValueError(sym)


def project_pattern(pos, goal, pattern):
    out = [pos]
    cur = pos
    for sym in pattern:
        d = rel_delta(cur, goal, sym)
        cur = (cur[0] + d[0], cur[1] + d[1])
        out.append(cur)
    return out


def has_conflict(prev, cur, t, peer_previews):
    for pv in peer_previews:
        if pv[t] == cur:
            return True
        if cur == pv[t - 1] and prev == pv[t]:
            return True
    return False


# ----------------------------------------------------------------------
# 1. 开源动作块注册表：版本 / fork / 溯源 / 许可 / 信誉 / 供应链校验
# ----------------------------------------------------------------------
class ActionChunk:
    def __init__(self, key, pattern, version, author, parent=None,
                 license='MIT-COOP'):
        self.key = key
        self.pattern = tuple(pattern)
        self.version = version
        self.author = author
        self.parent = parent
        self.license = license
        self.checksum = hashlib.sha1(
            (str(key) + str(pattern) + str(author)).encode()).hexdigest()[:10]
        self.success = 0
        self.failure = 0
        self.uses = 0
        self.reviewed = False

    @property
    def reputation(self):
        return (self.success + 1.0) / (self.success + self.failure + 2.0)

    def __repr__(self):
        return (f"Chunk(v{'.'.join(map(str, self.version))}, "
                f"rep={self.reputation:.2f}, uses={self.uses})")


class OpenChunkRegistry:
    def __init__(self):
        self.entries = defaultdict(list)
        self.fork_count = 0
        self.review_count = 0

    def publish(self, key, pattern, author, parent=None, license='MIT-COOP'):
        versions = self.entries[key]
        if versions:
            if parent is None:
                parent = versions[-1]
            major, minor, patch = parent.version
            version = (major, minor, patch + 1)
            self.fork_count += 1
        else:
            version = (1, 0, 0)
        chunk = ActionChunk(key, pattern, version, author, parent, license)
        versions.append(chunk)
        return chunk

    @staticmethod
    def validate(chunk, start, goal, horizon, grid, blocked, peer_previews=None):
        """兼容性/供应链预检：越界、障碍、倒退、动态预览冲突均拒绝。"""
        if len(chunk.pattern) != horizon:
            return False
        pos = start
        dist0 = manhattan(start, goal)
        for t, sym in enumerate(chunk.pattern, start=1):
            d = rel_delta(pos, goal, sym)
            nx = (pos[0] + d[0], pos[1] + d[1])
            if not (0 <= nx[0] < grid and 0 <= nx[1] < grid):
                return False
            if nx in blocked:
                return False
            if peer_previews is not None and has_conflict(pos, nx, t, peer_previews):
                return False
            pos = nx
        return manhattan(pos, goal) <= dist0

    def lookup(self, key, start, goal, horizon, grid, blocked, peer_previews=None):
        for chunk in reversed(self.entries.get(key, [])):
            if self.validate(chunk, start, goal, horizon, grid, blocked,
                             peer_previews):
                return chunk
        return None

    def record(self, chunk, success, by_author):
        chunk.uses += 1
        if success:
            chunk.success += 1
            if chunk.author != by_author and not chunk.reviewed:
                chunk.reviewed = True
                self.review_count += 1
        else:
            chunk.failure += 1


# ----------------------------------------------------------------------
# 2. 动作块中间件总线：发布块预览 + 意图信念，前瞻冲突检测
# ----------------------------------------------------------------------
class ChunkMiddleware:
    def __init__(self, n_agents):
        self.n_agents = n_agents
        self.previews = {}
        self.beliefs = {}
        self.messages = 0

    def begin_round(self):
        self.previews = {}

    def publish_preview(self, agent, positions):
        self.previews[agent] = list(positions)
        self.messages += 1

    def publish_belief(self, agent, belief):
        self.beliefs[agent] = list(belief)
        self.messages += 1

    def fuse_belief(self, agent, local_belief, prior, weights=None):
        """去先验重复计数的对数线性池融合队友意图信念。"""
        peers = [b for j, b in self.beliefs.items() if j != agent]
        if not peers:
            return list(local_belief)
        all_b = [local_belief] + peers
        if weights is None:
            weights = [1.0] * len(all_b)
        K = len(local_belief)
        logb = [0.0] * K
        for w, b in zip(weights, all_b):
            for k in range(K):
                logb[k] += w * math.log(max(b[k], 1e-12))
        n = len(all_b)
        logb = [logb[k] - (n - 1) * math.log(max(prior[k], 1e-12))
                for k in range(K)]
        m = max(logb)
        ex = [math.exp(v - m) for v in logb]
        s = sum(ex)
        return [v / s for v in ex]


# ----------------------------------------------------------------------
# 3. 块级贝叶斯意图推断（演示先验 + 块特征似然）
# ----------------------------------------------------------------------
class ChunkIntentInference:
    """隐藏意图 phi in {0..K-1}，块内每步观测 wait 特征 x in {0,1}。"""

    def __init__(self, demo_chunks, n_intents=5):
        self.K = n_intents
        counts = [0.0] * n_intents
        wait1 = [1.0] * n_intents
        waitN = [2.0] * n_intents
        for phi, pattern in demo_chunks:
            counts[phi] += 1
            for a in pattern:
                waitN[phi] += 1
                if a == 'W':
                    wait1[phi] += 1
        total = sum(counts)
        self.prior = [c / total for c in counts]
        self.p_wait = [wait1[k] / waitN[k] for k in range(n_intents)]

    def step_update(self, belief, observed_wait):
        new = []
        for k in range(self.K):
            p = self.p_wait[k] if observed_wait else (1.0 - self.p_wait[k])
            new.append(belief[k] * max(p, 1e-9))
        s = sum(new)
        return [v / s for v in new]

    def entropy(self, b):
        return -sum(v * math.log(max(v, 1e-12)) for v in b)

    def chunk_update(self, belief, pattern):
        for a in pattern:
            belief = self.step_update(belief, a == 'W')
        return belief


# ----------------------------------------------------------------------
# 4. 规划与仿真
# ----------------------------------------------------------------------
def greedy_pattern(pos, goal, horizon):
    return ['F'] * horizon


def conflict_bits(pos, goal, peers, horizon):
    proj = project_pattern(pos, goal, ['F'] * horizon)
    bits = []
    for t in range(1, horizon + 1):
        hit = 0
        for pv in peers:
            if pv[t] == proj[t]:
                hit = 1
            if proj[t] == pv[t - 1] and proj[t - 1] == pv[t]:
                hit = 1
        bits.append(hit)
    return tuple(bits)


def plan_avoiding(pos, goal, horizon, peers, grid, blocked):
    """带前瞻避让的块规划，输出相对动作序列。"""
    cur = pos
    actions = []
    for t in range(1, horizon + 1):
        chosen = None
        for sym in ('F', 'W', 'L', 'R', 'B'):
            d = rel_delta(cur, goal, sym)
            nx = (cur[0] + d[0], cur[1] + d[1])
            if not (0 <= nx[0] < grid and 0 <= nx[1] < grid):
                continue
            if nx in blocked:
                continue
            if has_conflict(cur, nx, t, peers):
                continue
            chosen = sym
            break
        if chosen is None:
            chosen = 'W'
            nx = cur
        actions.append(chosen)
        cur = nx
    return actions


def make_episode(seed):
    rnd = random.Random(seed)
    ra = rnd.choice([1, 2, 3])
    cc = rnd.choice([1, 2, 3])
    return {
        'A': ((0, ra), (6, ra)),
        'B': ((6, 4), (0, 4)),
        'C': ((cc, 0), (cc, 6)),
        'D': ((4, 6), (4, 0)),
    }


def reactive_step(pos, goal):
    f = forward_dir(pos, goal)
    return (pos[0] + f[0], pos[1] + f[1])


def simulate(seed, mode, reg=None):
    """mode: reactive / chunk_nomw / chunk_preview / oac_mw"""
    agents = make_episode(seed)
    positions = {i: s for i, (s, g) in agents.items()}
    goals = {i: g for i, (s, g) in agents.items()}
    ids = sorted(agents)
    blocked = set()
    grid = GRID
    horizon = H
    collisions = 0
    steps = 0
    plan_calls = 0
    reuse_calls = 0
    lead_times = []
    if reg is None:
        reg = OpenChunkRegistry()
    mw = ChunkMiddleware(len(ids))

    if mode == 'reactive':
        cooldown = {i: 0 for i in ids}
        max_steps = 80
        while steps < max_steps and any(positions[i] != goals[i] for i in ids):
            steps += 1
            intent = {}
            for i in ids:
                if positions[i] == goals[i] or cooldown[i] > 0:
                    intent[i] = positions[i]
                    if cooldown[i] > 0:
                        cooldown[i] -= 1
                    continue
                plan_calls += 1
                nx = reactive_step(positions[i], goals[i])
                nx = (max(0, min(grid - 1, nx[0])),
                      max(0, min(grid - 1, nx[1])))
                if any(positions[j] == nx for j in ids if j != i):
                    intent[i] = positions[i]
                else:
                    intent[i] = nx
            collided = set()
            for x in range(len(ids)):
                for y in range(x + 1, len(ids)):
                    i, j = ids[x], ids[y]
                    if intent[i] == intent[j] and intent[i] != positions[i]:
                        collided.update([i, j])
                    if intent[i] == positions[j] and intent[j] == positions[i] \
                            and positions[i] != positions[j]:
                        collided.update([i, j])
            if collided:
                collisions += 1
                for i in collided:
                    intent[i] = positions[i]
                loser = sorted(collided)[-1]
                cooldown[loser] = 2
            positions = intent
        makespan = steps if all(positions[i] == goals[i] for i in ids) else max_steps
        return dict(collisions=collisions, makespan=makespan,
                    plan_calls=plan_calls, reuse=0, reuse_rate=0.0,
                    forks=0, lead=0.0,
                    success=all(positions[i] == goals[i] for i in ids),
                    registry_verified=0, registry_chunks=0)

    max_steps = 80
    while steps < max_steps and any(positions[i] != goals[i] for i in ids):
        mw.begin_round()
        for i in ids:
            if positions[i] == goals[i]:
                mw.publish_preview(i, [positions[i]] * (horizon + 1))
        order = sorted(ids, key=lambda i: (-manhattan(positions[i], goals[i]), i))
        active = []
        active_chunks = {}
        start_positions = dict(positions)
        for i in order:
            if positions[i] == goals[i]:
                continue
            active.append(i)
            peers = list(mw.previews.values())
            bits = conflict_bits(positions[i], goals[i], peers, horizon)
            rem = manhattan(positions[i], goals[i])
            rem_key = rem if rem <= horizon else horizon + 1
            key = (horizon, bits, rem_key)
            chunk = None
            if mode == 'oac_mw':
                chunk = reg.lookup(key, positions[i], goals[i], horizon,
                                   grid, blocked, peers)
            if chunk is not None:
                pattern = list(chunk.pattern)
                reuse_calls += 1
            else:
                if mode == 'chunk_nomw':
                    pattern = greedy_pattern(positions[i], goals[i], horizon)
                else:
                    pattern = plan_avoiding(positions[i], goals[i], horizon,
                                            peers, grid, blocked)
                plan_calls += 1
                if mode == 'oac_mw':
                    chunk = reg.publish(key, pattern, i)
            if mode == 'oac_mw':
                active_chunks[i] = chunk
            if bits and any(bits) and mode in ('chunk_preview', 'oac_mw'):
                lead_times.append(bits.index(1) + 1)
            proj = project_pattern(positions[i], goals[i], pattern)
            mw.publish_preview(i, proj)

        block_start_steps = steps
        block_collisions = 0
        for t in range(1, horizon + 1):
            if steps >= max_steps:
                break
            steps += 1
            new_pos = {}
            for i in ids:
                if positions[i] == goals[i]:
                    new_pos[i] = positions[i]
                else:
                    new_pos[i] = mw.previews[i][t]
            for x in range(len(ids)):
                for y in range(x + 1, len(ids)):
                    i, j = ids[x], ids[y]
                    if new_pos[i] == new_pos[j] and positions[i] != positions[j]:
                        block_collisions += 1
                    if new_pos[i] == positions[j] and new_pos[j] == positions[i] \
                            and positions[i] != positions[j]:
                        block_collisions += 1
            positions = new_pos
            if all(positions[i] == goals[i] for i in ids):
                break
        collisions += block_collisions
        if mode == 'oac_mw':
            for i, chunk in active_chunks.items():
                ok = (block_collisions == 0 and
                      manhattan(positions[i], goals[i]) <=
                      manhattan(start_positions[i], goals[i]))
                reg.record(chunk, ok, i)

    makespan = steps if all(positions[i] == goals[i] for i in ids) else max_steps
    total_chunks = plan_calls + reuse_calls
    return dict(collisions=collisions, makespan=makespan,
                plan_calls=plan_calls, reuse=reuse_calls,
                reuse_rate=(reuse_calls / total_chunks if total_chunks else 0.0),
                forks=reg.fork_count,
                lead=(sum(lead_times) / len(lead_times) if lead_times else 0.0),
                success=all(positions[i] == goals[i] for i in ids),
                registry_verified=reg.review_count,
                registry_chunks=sum(len(v) for v in reg.entries.values()))


# ----------------------------------------------------------------------
# 5. 意图推断评估
# ----------------------------------------------------------------------
def eval_intent(seed=0, n_chunks=1000, horizon=5):
    rnd = random.Random(seed)
    K = 5
    true_p = [0.02, 0.12, 0.30, 0.55, 0.82]
    demo = []
    for phi in range(K):
        for _ in range(200):
            pat = ['W' if rnd.random() < true_p[phi] else 'F'
                   for _ in range(horizon)]
            demo.append((phi, pat))
    inf = ChunkIntentInference(demo, K)
    step_correct = chunk_correct = fused_correct = 0
    step_ent = chunk_ent = fused_ent = 0.0
    local_correct = 0
    local_ent = 0.0
    for _ in range(n_chunks):
        phi = rnd.randrange(K)
        pat = ['W' if rnd.random() < true_p[phi] else 'F'
               for _ in range(horizon)]
        b = list(inf.prior)
        for a in pat:
            b = inf.step_update(b, a == 'W')
        step_ent += inf.entropy(b)
        step_correct += int(max(range(K), key=lambda k: b[k]) == phi)
        bc = inf.chunk_update(list(inf.prior), pat)
        chunk_ent += inf.entropy(bc)
        chunk_correct += int(max(range(K), key=lambda k: bc[k]) == phi)
        beliefs = []
        for j in range(3):
            bj = inf.chunk_update(list(inf.prior), pat[j::3])
            beliefs.append(bj)
            local_ent += inf.entropy(bj) / 3.0
            local_correct += int(max(range(K), key=lambda k: bj[k]) == phi) / 3.0
        logb = [sum(math.log(max(b[k], 1e-12)) for b in beliefs) for k in range(K)]
        logb = [logb[k] - 2 * math.log(inf.prior[k]) for k in range(K)]
        m = max(logb)
        ex = [math.exp(v - m) for v in logb]
        s = sum(ex)
        bf = [v / s for v in ex]
        fused_ent += inf.entropy(bf)
        fused_correct += int(max(range(K), key=lambda k: bf[k]) == phi)
    return dict(step_acc=step_correct / n_chunks,
                chunk_acc=chunk_correct / n_chunks,
                local_acc=local_correct / n_chunks,
                fused_acc=fused_correct / n_chunks,
                step_ent=step_ent / n_chunks,
                chunk_ent=chunk_ent / n_chunks,
                local_ent=local_ent / n_chunks,
                fused_ent=fused_ent / n_chunks)


def supply_chain_check():
    """注入被投毒动作块，验证供应链预检与 fork。"""
    reg = OpenChunkRegistry()
    key = (H, (0, 0, 0), H + 1)
    bad = reg.publish(key, ('R', 'R', 'R'), 'malicious')
    # 被投毒块向侧上方越界；合法块应为前进后等待
    start, goal = (0, 0), (1, 0)
    naive_oob = False
    pos = start
    for sym in bad.pattern:
        d = rel_delta(pos, goal, sym)
        pos = (pos[0] + d[0], pos[1] + d[1])
        if not (0 <= pos[0] < GRID and 0 <= pos[1] < GRID):
            naive_oob = True
            break
    valid = OpenChunkRegistry.validate(bad, start, goal, H, GRID, set())
    fork = reg.publish(key, ('F', 'W', 'W'), 'verifier', parent=bad)
    return dict(rejected=(not valid),
                naive_execution_oob=naive_oob,
                fork_version='.'.join(map(str, fork.version)),
                fork_parent='.'.join(map(str, bad.version)),
                versions=len(reg.entries[key]))


def main():
    print("=== OAC-MW 仿真结果（8 episodes, H=3, 7x7）===")
    modes = ['reactive', 'chunk_nomw', 'chunk_preview', 'oac_mw']
    n_episodes = 8
    results = {}
    for mode in modes:
        shared_reg = OpenChunkRegistry()
        res = [simulate(s, mode, reg=shared_reg) for s in range(n_episodes)]
        results[mode] = res
        agg = {k: sum(r[k] for r in res) / len(res) for k in
               ('collisions', 'makespan', 'plan_calls', 'reuse_rate',
                'lead')}
        agg['success_rate'] = sum(r['success'] for r in res) / len(res)
        print(f"\n[{mode}]")
        for k, v in agg.items():
            print(f"  {k:20s}: {v:.3f}")
        if mode == 'oac_mw':
            ep1, later = res[0], res[1:]
            print(f"  {'reuse_ep1':20s}: {ep1['reuse_rate']:.3f}")
            print(f"  {'reuse_ep_later':20s}: "
                  f"{sum(r['reuse_rate'] for r in later) / len(later):.3f}")
            print(f"  {'plan_ep1':20s}: {ep1['plan_calls']}")
            print(f"  {'plan_ep_later':20s}: "
                  f"{sum(r['plan_calls'] for r in later) / len(later):.3f}")
            print(f"  {'chunks_total':20s}: {len(shared_reg.entries)} keys / "
                  f"{sum(len(v) for v in shared_reg.entries.values())} versions")
            print(f"  {'forks_total':20s}: {shared_reg.fork_count}")
            print(f"  {'community_reviewed':20s}: {shared_reg.review_count}")

    print("\n=== 块级意图推断评估 ===")
    for k, v in eval_intent().items():
        print(f"  {k:20s}: {v:.3f}")

    print("\n=== 供应链投毒预检 ===")
    for k, v in supply_chain_check().items():
        print(f"  {k:20s}: {v}")

    print("\n=== 一句话结论 ===")
    print("动作块预览把冲突发现提前并消除碰撞，开源动作块注册表使规划调用随")
    print("社区积累下降；最大风险是被复用块的上下文偏移与供应链投毒。")


if __name__ == '__main__':
    main()
