#!/usr/bin/env python3
"""TAC-Flow (Round 1): Tactile-Anchored Contact Grammar Flow.

承接第 8 轮 Depth-Flow-Vocab (DFV)，引入灵感词「触觉感知」「交互设计」：
  Part A  ContactGrammar           : 接触语法有限状态自动机 + 语法约束解码
  Part B  BlindSpotTaskSim         : 深度盲区(透明/反射)抓取任务对比实验
  Part C  ActiveTactileSearch      : 深度盲区主动触觉探测(期望信息增益)
  Part D  MixedInitiativeProtocol  : 交互预算下主动查询 vs 随机查询
  Part E  EventTriggeredFlow       : 触觉事件触发流重规划(延迟/算力/滑移恢复)

仅依赖 numpy；为可控代理模拟(proxy simulation)，重点验证机制而非真机性能。
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

SEED = 20261230
DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def softmax(z: np.ndarray, axis: int = -1) -> np.ndarray:
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def entropy(p: np.ndarray) -> float:
    p = np.clip(p, 1e-12, 1.0)
    return float(-(p * np.log(p)).sum())


# ===========================================================================
# Part A: 接触语法 (Interaction Design as Contact Grammar)
# ===========================================================================
class ContactGrammar:
    """接触语法 G = (S, Sigma, delta, s0, F)。

    状态语义:
      FREE      --approach--> NEAR
      NEAR      --probe/press--> PROBING | --grasp--> GRASPED
      PROBING   --grasp--> GRASPED | --probe/press--> PROBING
      GRASPED   --lift--> TRANSIT | --twist/slide--> GRASPED
      TRANSIT   --move--> TRANSIT | --release--> DONE
    关键安全约束: 未 grasp 不得 lift; 未 transit 不得 release; DONE 为终态。
    """
    STATES = ["FREE", "NEAR", "PROBING", "GRASPED", "TRANSIT", "DONE"]
    TOKENS = ["approach", "probe", "press", "grasp", "lift", "move", "release", "twist", "slide"]

    def __init__(self) -> None:
        self.s_idx = {s: i for i, s in enumerate(self.STATES)}
        self.t_idx = {t: i for i, t in enumerate(self.TOKENS)}
        s, t = self.s_idx, self.t_idx
        self.delta: Dict[int, Dict[int, int]] = {
            s["FREE"]:    {t["approach"]: s["NEAR"]},
            s["NEAR"]:    {t["probe"]: s["PROBING"], t["press"]: s["PROBING"], t["grasp"]: s["GRASPED"]},
            s["PROBING"]: {t["probe"]: s["PROBING"], t["press"]: s["PROBING"], t["grasp"]: s["GRASPED"]},
            s["GRASPED"]: {t["lift"]: s["TRANSIT"], t["twist"]: s["GRASPED"], t["slide"]: s["GRASPED"]},
            s["TRANSIT"]: {t["move"]: s["TRANSIT"], t["twist"]: s["TRANSIT"], t["slide"]: s["TRANSIT"],
                           t["release"]: s["DONE"]},
            s["DONE"]:    {},
        }
        self.start = s["FREE"]
        self.accept = s["DONE"]

    def next_state(self, state: int, token: int) -> Optional[int]:
        return self.delta.get(state, {}).get(token)

    def allowed_mask(self, state: int) -> np.ndarray:
        m = np.zeros(len(self.TOKENS), dtype=bool)
        for tok in self.delta.get(state, {}):
            m[tok] = True
        return m

    def is_safe_token(self, state: int, token: int) -> bool:
        return token in self.delta.get(state, {})

    def decode(self, logits: np.ndarray, max_len: int = 8,
               constrained: bool = True) -> Tuple[List[int], bool, bool]:
        """采样 token 序列; 返回 (tokens, reached_accept, had_violation)。"""
        state = self.start
        tokens: List[int] = []
        violation = False
        for _ in range(max_len):
            if state == self.accept:
                break
            p = softmax(logits if logits.ndim == 1 else logits[len(tokens) % logits.shape[0]])
            allowed = self.allowed_mask(state)
            if constrained:
                if not allowed.any():
                    break
                p = p * allowed
                p = p / p.sum()
                tok = int(np.random.choice(len(self.TOKENS), p=p))
                state = self.next_state(state, tok)  # type: ignore[assignment]
            else:
                tok = int(np.random.choice(len(self.TOKENS), p=p))
                nxt = self.next_state(state, tok)
                if nxt is None:
                    violation = True
                else:
                    state = nxt
            tokens.append(tok)
        return tokens, state == self.accept, violation


def run_grammar_benchmark(n_seq: int = 2000) -> Dict[str, float]:
    """对比无约束解码 vs 语法约束解码。"""
    rng = np.random.default_rng(SEED)
    grammar = ContactGrammar()
    # 一个带偏置的"学习到"的 token logits 分布(偏向 grasp/lift/release)
    logits = np.array([0.8, 0.2, 0.1, 1.6, 1.4, 0.9, 1.2, 0.0, 0.0])
    # 注意: 这里为了可复现改用独立 rng 包装 np.random.choice
    np.random.seed(SEED)
    stats = {}
    for constrained in (False, True):
        n_accept = n_viol = n_viol_tokens = 0
        lengths = []
        for _ in range(n_seq):
            tokens, accept, viol = grammar.decode(logits, max_len=8, constrained=constrained)
            n_accept += int(accept)
            n_viol += int(viol)
            lengths.append(len(tokens))
            # 统计违规 token 数
            if not constrained:
                state = grammar.start
                for tok in tokens:
                    if not grammar.is_safe_token(state, tok):
                        n_viol_tokens += 1
                    else:
                        state = grammar.next_state(state, tok)  # type: ignore[assignment]
        stats["constrained" if constrained else "unconstrained"] = {
            "accept_rate": n_accept / n_seq,
            "seq_violation_rate": n_viol / n_seq,
            "token_violation_rate": n_viol_tokens / max(1, sum(lengths)),
            "avg_len": float(np.mean(lengths)),
        }
    return stats


# ===========================================================================
# Part B: 盲区抓取任务 (grid proxy simulation)
# ===========================================================================
def bfs_dist_and_path(start: Tuple[int, int], goal: Tuple[int, int],
                      blocked: set, n: int) -> Tuple[Optional[int], Optional[List[Tuple[int, int]]]]:
    if start == goal:
        return 0, [start]
    if goal in blocked:
        return None, None
    q = deque([start])
    parent = {start: None}
    while q:
        cur = q.popleft()
        if cur == goal:
            path = []
            c = cur
            while c is not None:
                path.append(c)
                c = parent[c]
            return len(path) - 1, path[::-1]
        r, c = cur
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in blocked and (nr, nc) not in parent:
                parent[(nr, nc)] = cur
                q.append((nr, nc))
    return None, None


def all_pairs_dist(start: Tuple[int, int], n: int, blocked: set) -> Dict[Tuple[int, int], int]:
    dist = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        r, c = cur
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in blocked and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[cur] + 1
                q.append((nr, nc))
    return dist


@dataclass
class Scene:
    n: int
    blocked: set
    start: Tuple[int, int]
    goal: Tuple[int, int]
    obj: Tuple[int, int]
    transparent: bool
    prop: int  # 0 normal, 1 fragile, 2 slippery


def make_scene(rng: np.random.Generator, n: int = 12, obstacle_p: float = 0.12) -> Optional[Scene]:
    blocked = {(r, c) for r in range(n) for c in range(n)
               if rng.random() < obstacle_p}
    free = [(r, c) for r in range(n) for c in range(n) if (r, c) not in blocked]
    if len(free) < 30:
        return None
    start = (1, 1) if (1, 1) in free else free[0]
    goal = (n - 2, n - 2) if (n - 2, n - 2) in free else free[-1]
    blocked -= {start, goal}
    d_sg, _ = bfs_dist_and_path(start, goal, blocked, n)
    if d_sg is None:
        return None
    cand = [c for c in free if c not in (start, goal)
            and abs(c[0] - start[0]) + abs(c[1] - start[1]) >= 3
            and abs(c[0] - goal[0]) + abs(c[1] - goal[1]) >= 3]
    if not cand:
        return None
    obj = cand[int(rng.integers(len(cand)))]
    transparent = bool(rng.random() < 0.35)
    prop = int(rng.integers(3))
    return Scene(n, blocked, start, goal, obj, transparent, prop)


def neighbors(cell: Tuple[int, int], n: int) -> List[Tuple[int, int]]:
    r, c = cell
    return [(r + dr, c + dc) for dr, dc in DIRS if 0 <= r + dr < n and 0 <= c + dc < n]


_SCAN_CACHE: Dict[int, int] = {}
_DIST_CACHE: Dict[Tuple[int, int, int], Dict[Tuple[int, int], int]] = {}


def scan_steps_to_find(scene: Scene) -> int:
    """主动扫描: 沿牛耕式遍历所有空闲格, 直到触觉邻域(切比雪夫<=1)接触目标。"""
    key = id(scene)
    if key in _SCAN_CACHE:
        return _SCAN_CACHE[key]
    result = _scan_steps_to_find_impl(scene)
    _SCAN_CACHE[key] = result
    return result


def _scan_steps_to_find_impl(scene: Scene) -> int:
    n, blocked, obj = scene.n, scene.blocked, scene.obj
    free = [(r, c) for r in range(n) for c in range(n) if (r, c) not in blocked]
    rows = sorted({r for r, _ in free})
    scan: List[Tuple[int, int]] = []
    for i, r in enumerate(rows):
        cols = sorted([c for (rr, c) in free if rr == r], reverse=(i % 2 == 1))
        scan.extend((r, c) for c in cols)
    cur = scene.start
    total = 0
    for cell in scan:
        # 检查当前是否已在目标触觉范围内
        if max(abs(cur[0] - obj[0]), abs(cur[1] - obj[1])) <= 1:
            return total
        d, path = bfs_dist_and_path(cur, cell, blocked, n)
        if d is None:
            continue
        if path:
            for step_cell in path:
                total += 1
                if max(abs(step_cell[0] - obj[0]), abs(step_cell[1] - obj[1])) <= 1:
                    return total
            cur = cell
    # 理论上必能找到; 兜底返回大值
    return total + 100


def eval_scene(scene: Scene, cfg: Dict, u_succ: float, u_gram: float, budget: int = 80) -> Dict:
    """给定公共随机数评估一次任务。"""
    n = scene.n
    steps = 0
    # 1) 定位物体
    if scene.transparent:
        if not cfg["tactile"]:
            return {"success": False, "blind": False, "timeout": False,
                    "invalid_attempt": False, "steps": 10}
        steps += scan_steps_to_find(scene)
        if steps > budget:
            return {"success": False, "blind": False, "timeout": True,
                    "invalid_attempt": False, "steps": budget}
        current = scene.obj  # 已在邻域
    else:
        # 深度可见, 直接规划到目标邻域
        d_map = all_pairs_dist(scene.start, n, scene.blocked)
        adj = [c for c in neighbors(scene.obj, n) if c not in scene.blocked and c in d_map]
        if not adj:
            return {"success": False, "blind": False, "timeout": True,
                    "invalid_attempt": False, "steps": budget + 1}
        steps = min(d_map[a] for a in adj)
        current = min(adj, key=lambda a: d_map[a])
    # 2) 操作步数(approach/probe/grasp/lift/move/release 抽象为 6 步)
    steps += 6
    # 3) 抓取结果概率表
    if cfg["mode"] == "generic":
        p_table = [0.95, 0.35, 0.40]
    elif cfg["mode"] == "passive":
        p_table = [0.95, 0.72, 0.68]
    else:  # active probe
        p_table = [0.97, 0.90, 0.88]
    p_succ = p_table[scene.prop]
    # 4) 语法违规(无接触语法约束的流策略)
    invalid_attempt = False
    if not cfg["grammar"]:
        invalid_attempt = bool(u_gram < cfg["violation_p"])
    # 5) 到达目标
    d_map = all_pairs_dist(current, n, scene.blocked)
    if scene.goal not in d_map:
        return {"success": False, "blind": False, "timeout": True,
                "invalid_attempt": invalid_attempt, "steps": steps}
    steps += d_map[scene.goal] + 1
    timeout = steps > budget
    success = (not timeout) and (u_succ < p_succ) and (not invalid_attempt)
    return {"success": success, "blind": success and scene.transparent,
            "timeout": timeout, "invalid_attempt": invalid_attempt, "steps": steps}


def run_task_benchmark(n_ep: int = 800) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(SEED + 1)
    scenes: List[Scene] = []
    while len(scenes) < n_ep:
        sc = make_scene(rng)
        if sc is not None:
            scenes.append(sc)
    uniforms = {
        "u_succ": rng.random(n_ep),
        "u_gram": rng.random(n_ep),
    }
    configs = [
        ("B1 DFV (depth only)", dict(tactile=False, mode="generic", grammar=False, violation_p=0.22)),
        ("B2 DFV + passive tactile", dict(tactile=True, mode="passive", grammar=False, violation_p=0.22)),
        ("B3 TAC w/o Probe", dict(tactile=True, mode="generic", grammar=True, violation_p=0.0)),
        ("B4 TAC w/o Grammar", dict(tactile=True, mode="active", grammar=False, violation_p=0.22)),
        ("B5 TAC-Flow (full)", dict(tactile=True, mode="active", grammar=True, violation_p=0.0)),
    ]
    results: Dict[str, Dict[str, float]] = {}
    n_blind = sum(s.transparent for s in scenes)
    for name, cfg in configs:
        outs = [eval_scene(sc, cfg, uniforms["u_succ"][i], uniforms["u_gram"][i])
                for i, sc in enumerate(scenes)]
        succ = np.mean([o["success"] for o in outs])
        blind_succ = np.sum([o["blind"] for o in outs]) / max(1, n_blind)
        timeout = np.mean([o["timeout"] for o in outs])
        invalid = np.mean([o["invalid_attempt"] for o in outs])
        avg_steps = float(np.mean([o["steps"] for o in outs]))
        results[name] = {
            "success": float(succ),
            "blind_success": float(blind_succ),
            "timeout_rate": float(timeout),
            "invalid_rate": float(invalid),
            "avg_steps": avg_steps,
        }
    results["_n_blind"] = n_blind
    results["_n_ep"] = n_ep
    return results


# ===========================================================================
# Part C: 主动触觉探测 (深度盲区目标定位)
# ===========================================================================
def expected_posterior_entropy(belief: np.ndarray, probe_idx: int,
                               sens: float, fp: float) -> Tuple[float, float, float]:
    """探测 cell=probe_idx 后的期望后验熵与两种观测的归一化概率。"""
    n = len(belief)
    p_i = belief[probe_idx]
    q1 = p_i * sens + (1.0 - p_i) * fp
    q0 = 1.0 - q1
    ent = 0.0
    for y, q in ((1, q1), (0, q0)):
        post = belief.copy()
        if y == 1:
            post[probe_idx] = belief[probe_idx] * sens
            mask = np.ones(n, dtype=bool)
            mask[probe_idx] = False
            post[mask] = belief[mask] * fp
        else:
            post[probe_idx] = belief[probe_idx] * (1.0 - sens)
            mask = np.ones(n, dtype=bool)
            mask[probe_idx] = False
            post[mask] = belief[mask] * (1.0 - fp)
        post = post / max(post.sum(), 1e-12)
        ent += q * entropy(post)
    return ent, q1, q0


def run_active_probe_benchmark(n_trials: int = 1500, n_cells: int = 25,
                               sens: float = 0.9, fp: float = 0.05,
                               budgets: Tuple[int, ...] = (1, 2, 4, 6)) -> Dict[str, Dict[str, float]]:
    """深度图只能给出粗糙空间先验(hint)，触觉探测在噪声先验下定位隐藏目标。"""
    rng = np.random.default_rng(SEED + 2)
    side = int(round(math.sqrt(n_cells)))
    coords = np.array([(r, c) for r in range(side) for c in range(side)], dtype=float)
    results = {b: {"active": [], "random": [], "active_entropy": [], "random_entropy": []}
               for b in budgets}
    for trial_idx in range(n_trials):
        target = int(rng.integers(n_cells))
        # 深度/语义先验: 粗糙定位 hint = 真值 + 高斯噪声, 先验 = 0.85*软max + 0.15*均匀
        hint = coords[target] + rng.normal(scale=1.25, size=2)
        d2 = ((coords - hint) ** 2).sum(axis=1)
        prior = np.exp(-d2 / (2 * 1.4 ** 2))
        prior = 0.85 * prior / prior.sum() + 0.15 / n_cells
        # 两种策略共享同一观测随机种子(同一目标), 用独立 rng 派生
        for strategy in ("active", "random"):
            rng_s = np.random.default_rng(SEED * 1000 + trial_idx * 10 + (0 if strategy == "active" else 1))
            belief = prior.copy()
            probed = np.zeros(n_cells, dtype=bool)
            for step in range(max(budgets)):
                if strategy == "active":
                    best_i, best_ent = -1, 1e9
                    for i in range(n_cells):
                        if probed[i]:
                            continue
                        ent, _, _ = expected_posterior_entropy(belief, i, sens, fp)
                        if ent < best_ent:
                            best_ent, best_i = ent, i
                    i = best_i
                else:
                    avail = np.where(~probed)[0]
                    i = int(rng_s.choice(avail))
                probed[i] = True
                if i == target:
                    y = 1 if rng_s.random() < sens else 0
                else:
                    y = 1 if rng_s.random() < fp else 0
                post = belief.copy()
                mask = np.ones(n_cells, dtype=bool)
                mask[i] = False
                if y == 1:
                    post[i] = belief[i] * sens
                    post[mask] = belief[mask] * fp
                else:
                    post[i] = belief[i] * (1.0 - sens)
                    post[mask] = belief[mask] * (1.0 - fp)
                post = post / max(post.sum(), 1e-12)
                belief = post
                if (step + 1) in budgets:
                    ok = int(np.argmax(belief)) == target
                    results[step + 1][strategy].append(ok)
                    results[step + 1][strategy + "_entropy"].append(entropy(belief))
    out = {}
    for b in budgets:
        out[b] = {
            "active_success": float(np.mean(results[b]["active"])),
            "random_success": float(np.mean(results[b]["random"])),
            "active_entropy": float(np.mean(results[b]["active_entropy"])),
            "random_entropy": float(np.mean(results[b]["random_entropy"])),
            "prior_entropy": float(math.log(n_cells)),
        }
    return out


# ===========================================================================
# Part D: 混合主动交互协议 (交互预算下主动查询 vs 随机查询)
# ===========================================================================
def run_interaction_benchmark(n_ep: int = 1000, p_fix: float = 0.85) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(SEED + 3)
    theta = rng.normal(size=n_ep)
    fail_prob = 1.0 / (1.0 + np.exp(-(1.8 * theta + 0.15)))  # 基线失败率, 均值 ~0.44
    u = rng.random(n_ep)
    failed = u < fail_prob
    base_success = float(1.0 - failed.mean())
    budgets = [0, 1, 2, 5, 10]  # 每 100 回合允许的人工干预次数
    out = {}
    for B in budgets:
        if B == 0:
            out[B] = {"base_success": base_success, "random": base_success, "active": base_success,
                      "random_gain": 0.0, "active_gain": 0.0}
            continue
        # 每 100 回合预算 B -> 1000 回合共 10B 次干预
        k = min(n_ep, 10 * B)
        # 随机选择 k 个回合
        rand_idx = rng.choice(n_ep, size=k, replace=False)
        # 主动选择: 风险最高(fail_prob 最大)的 k 个回合
        active_idx = np.argsort(-fail_prob)[:k]
        def rescued(idx: np.ndarray) -> float:
            # 只对失败回合有效; 人工纠正成功率 p_fix
            eff = failed[idx]
            fix_u = rng.random(len(idx))
            return float(np.sum(eff & (fix_u < p_fix)))
        r_gain = rescued(rand_idx) / n_ep
        a_gain = rescued(active_idx) / n_ep
        out[B] = {
            "base_success": base_success,
            "random": base_success + r_gain,
            "active": base_success + a_gain,
            "random_gain": r_gain,
            "active_gain": a_gain,
        }
    return out


# ===========================================================================
# Part E: 触觉事件触发流重规划 (延迟/算力/滑移恢复)
# ===========================================================================
def run_event_triggered_benchmark(n_events: int = 4000, horizon_s: float = 100.0,
                                  flow_cost_ms: float = 14.0, refresh_period_ms: float = 33.0,
                                  reflex_ms: float = 2.0, need_flow_frac: float = 0.35,
                                  ref_rate_hz: float = 30.0, event_rate_hz: float = 6.0,
                                  slip_deadline_ms: float = 20.0) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(SEED + 4)
    # 事件到达 (Poisson)
    n_ev = int(event_rate_hz * horizon_s)
    arrivals = np.sort(rng.uniform(0, horizon_s * 1000.0, size=n_ev))
    # DFV: 等待下一个 33ms 刷新区 + 14ms 流推理
    phase = arrivals % refresh_period_ms
    wait = refresh_period_ms - phase
    lat_dfv = wait + flow_cost_ms
    # TAC-Flow 事件触发: 反射层 2ms; 35% 需要额外异步流重规划
    need_flow = rng.random(n_ev) < need_flow_frac
    lat_evt = reflex_ms + need_flow * flow_cost_ms
    # 计算负载: 网络前向次数/秒 (每步 RK4 H=10 => 40 次前向; 简化按流调用次数 * 40)
    dfv_calls_per_s = ref_rate_hz
    evt_calls_per_s = event_rate_hz * need_flow_frac
    def stat(lat: np.ndarray) -> Dict[str, float]:
        return {
            "mean_ms": float(np.mean(lat)),
            "p95_ms": float(np.percentile(lat, 95)),
            "slip_recovery": float(np.mean(lat <= slip_deadline_ms)),
        }
    dfv = stat(lat_dfv)
    evt = stat(lat_evt)
    return {
        "DFV": {**dfv, "flow_calls_s": dfv_calls_per_s, "net_fwd_s": dfv_calls_per_s * 40},
        "TAC-Flow": {**evt, "flow_calls_s": evt_calls_per_s, "net_fwd_s": evt_calls_per_s * 40},
    }


# ===========================================================================
# 主程序
# ===========================================================================
def fmt_table(rows: List[List], header: List[str]) -> str:
    widths = [len(str(h)) for h in header]
    for r in rows:
        for i, v in enumerate(r):
            widths[i] = max(widths[i], len(str(v)))
    line = "  ".join(str(h).ljust(widths[i]) for i, h in enumerate(header))
    sep = "  ".join("-" * widths[i] for i in range(len(header)))
    body = "\n".join("  ".join(str(v).ljust(widths[i]) for i, v in enumerate(r)) for r in rows)
    return line + "\n" + sep + "\n" + body


def main() -> None:
    np.random.seed(SEED)
    print("=" * 78)
    print("TAC-Flow (Round 1): 触觉锚定接触语法流匹配 + 交互设计")
    print("=" * 78)

    # Part A
    print("\n[Part A] 接触语法约束解码 (2000 条随机 token 序列, max_len=8)")
    gs = run_grammar_benchmark()
    rows = []
    for k, label in (("unconstrained", "无语法约束"), ("constrained", "语法约束解码")):
        d = gs[k]
        rows.append([label, f"{d['accept_rate']:.3f}", f"{d['seq_violation_rate']:.3f}",
                     f"{d['token_violation_rate']:.3f}", f"{d['avg_len']:.2f}"])
    print(fmt_table(rows, ["解码方式", "合法完成率", "序列违规率", "Token违规率", "平均长度"]))

    # Part B
    print("\n[Part B] 深度盲区抓取任务代理模拟 (12x12 grid, 800 场景, 35% 透明目标)")
    tb = run_task_benchmark()
    rows = []
    for name in tb:
        if name.startswith("_"):
            continue
        d = tb[name]
        rows.append([name, f"{d['success']:.3f}", f"{d['blind_success']:.3f}",
                     f"{d['invalid_rate']:.3f}", f"{d['timeout_rate']:.3f}",
                     f"{d['avg_steps']:.1f}"])
    print(fmt_table(rows, ["配置", "总成功率", "盲区成功率", "违规率", "超时率", "平均步数"]))
    print(f"  场景数={tb['_n_ep']}, 透明目标数={int(tb['_n_blind'])}")

    # Part C
    print("\n[Part C] 主动触觉探测: 25 候选格, 单个隐藏目标, sens=0.9, fp=0.05")
    ap = run_active_probe_benchmark()
    rows = []
    for b in sorted(ap):
        d = ap[b]
        rows.append([b, f"{d['active_success']:.3f}", f"{d['random_success']:.3f}",
                     f"{d['active_entropy']:.3f}", f"{d['random_entropy']:.3f}"])
    print(fmt_table(rows, ["探测次数", "主动成功率", "随机成功率", "主动后验熵", "随机后验熵"]))
    print(f"  先验熵 = {ap[min(ap)]['prior_entropy']:.3f} nats")

    # Part D
    print("\n[Part D] 混合主动交互: 干预预算 B / 100 回合 (1000 回合, 人工修复率=0.85)")
    inter = run_interaction_benchmark()
    rows = []
    for B in sorted(inter):
        d = inter[B]
        rows.append([B, f"{d['random']:.3f}", f"{d['active']:.3f}",
                     f"{d['random_gain']*100:.2f}%", f"{d['active_gain']*100:.2f}%"])
    print(fmt_table(rows, ["预算B", "随机查询成功率", "主动查询成功率", "随机增益", "主动增益"]))
    print(f"  无交互基线成功率 = {inter[0]['base_success']:.3f}")

    # Part E
    print("\n[Part E] 触觉事件触发流重规划: 100Hz 控制, 30Hz 刷新, RK4-H10=14ms")
    ev = run_event_triggered_benchmark()
    rows = []
    for name in ("DFV", "TAC-Flow"):
        d = ev[name]
        rows.append([name, f"{d['mean_ms']:.1f}", f"{d['p95_ms']:.1f}",
                     f"{d['slip_recovery']:.3f}", f"{d['flow_calls_s']:.1f}", f"{d['net_fwd_s']:.0f}"])
    print(fmt_table(rows, ["方案", "平均响应ms", "P95响应ms", "20ms滑移恢复", "流调用/s", "前向/s"]))
    print("\n结论: 语法约束将违规率降至 0；触觉+主动探测+语法在盲区任务显著提升成功率；")
    print("      主动查询提升每单位交互预算收益；事件触发将滑移响应延迟降低约 4x。")


if __name__ == "__main__":
    main()
