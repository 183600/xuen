#!/usr/bin/env python3
"""ArenaFuse-GNN (R1): 面向机器人竞赛的竞赛感知传感器融合与可信化几何规划

在第 7 轮 Geo-Flex-GNN 的几何拓扑图与软硬全身控制之上，引入本轮两个灵感词：
  - 机器人竞赛：多机器人共享狭窄场地、竞争通道/资源，需要竞赛感知规划与优先权裁决；
  - 传感器融合：多模态观测在偏置、丢包、过期与对抗欺骗下进行可信度自校准融合。

核心组成：
  1. TrustFusion: 基于留一一致性 + 接触反馈的 Beta-Bernoulli 可靠性估计，
     以可靠度对数几率加权的 Bayes 融合，并施加冲突保守裕度（conformal 阈值校准）。
  2. ContestPlanner: 在 A* 代价中加入对手意图路径的拥塞势能，并以剩余路径长度
     (SPT) 作为竞争优先权，减少窄道拥堵与死锁。
  3. 可复现竞赛基准：6 类场地/传感器退化场景、3 机器人共享窄道竞速，
     所有方法共享同一传感器流（common random numbers）。
"""
from __future__ import annotations

import heapq
import math
import time
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

import numpy as np

SEED = 20261230
S = 9
N_ROBOTS = 3
T_MAX = 48
M = 4
LIDAR, DEPTH, PRIOR, TACTILE = 0, 1, 2, 3
MOD_NAMES = ["lidar", "depth", "prior", "tactile"]

# 可靠性初值（来自源域标定先验的 Beta 伪计数）
A0 = np.array([6.0, 6.0, 5.0, 5.0])
B0 = np.array([1.0, 1.0, 2.0, 2.0])
STATIC_W = np.array([0.45, 0.30, 0.15, 0.10])
TAU_ALPHA = 0.05
K_CONF = 0.18
K_PRED = 8
LAMBDA_CONG = 1.6
LAMBDA_RISK = 2.0

ENV_NAMES = [
    "E0_clean",
    "E1_lidar_bias",
    "E2_depth_drop",
    "E3_prior_stale",
    "E4_adv_spoof",
    "E5_double_bias_stale",
]
ENV_CFG = {
    "E0_clean": dict(lidar="normal", depth="normal", prior="fresh"),
    "E1_lidar_bias": dict(lidar="bias", depth="normal", prior="fresh"),
    "E2_depth_drop": dict(lidar="normal", depth="dropout", prior="fresh"),
    "E3_prior_stale": dict(lidar="normal", depth="normal", prior="stale"),
    "E4_adv_spoof": dict(lidar="spoof", depth="normal", prior="stale"),
    "E5_double_bias_stale": dict(lidar="bias", depth="normal", prior="stale"),
}


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 0.02, 0.98)
    return np.log(p / (1.0 - p))


# --------------------------------------------------------------------------- #
# 场景与传感器流
# --------------------------------------------------------------------------- #
def make_scene(rng: np.random.Generator, template: str) -> np.ndarray:
    occ = np.zeros((S, S), dtype=np.float32)
    occ[0, :] = occ[-1, :] = occ[:, 0] = occ[:, -1] = 1.0
    if template == "single_gap":
        col = 4
        gap = int(rng.integers(1, S - 2))
        occ[:, col] = 1.0
        occ[gap, col] = 0.0
    elif template == "double_gap":
        col = 4
        gaps = sorted(int(x) for x in rng.choice(np.arange(1, S - 1), size=2, replace=False))
        occ[:, col] = 1.0
        for g in gaps:
            occ[g, col] = 0.0
    elif template == "horizontal":
        row = 4
        gaps = sorted(int(x) for x in rng.choice(np.arange(1, S - 1), size=2, replace=False))
        occ[row, :] = 1.0
        for g in gaps:
            occ[row, g] = 0.0
    else:  # clutter
        for _ in range(3):
            r = int(rng.integers(1, S - 3))
            c = int(rng.integers(1, S - 3))
            h = int(rng.integers(1, 3))
            w = int(rng.integers(1, 3))
            occ[r:r + h, c:c + w] = 1.0
    return occ


def connected(occ: np.ndarray, a: Tuple[int, int], b: Tuple[int, int]) -> bool:
    q = [a]
    seen = {a}
    while q:
        r, c = q.pop()
        if (r, c) == b:
            return True
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < S and 0 <= nc < S and occ[nr, nc] < 0.5 and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append((nr, nc))
    return False


def generate_episode(env: str, seed: int, template: Optional[str] = None) -> Dict:
    rng = np.random.default_rng(seed)
    cfg = ENV_CFG[env]
    templates = ["single_gap", "double_gap", "double_gap", "horizontal", "clutter"]
    for attempt in range(200):
        tmpl = template or templates[int(rng.integers(0, len(templates)))]
        occ = make_scene(rng, tmpl)
        left = [(r, 1) for r in range(1, S - 1) if occ[r, 1] < 0.5]
        right = [(r, S - 2) for r in range(1, S - 1) if occ[r, S - 2] < 0.5]
        if len(left) < N_ROBOTS or len(right) < N_ROBOTS:
            continue
        li = sorted(rng.choice(len(left), size=N_ROBOTS, replace=False))
        ri = sorted(rng.choice(len(right), size=N_ROBOTS, replace=False))
        starts = [left[i] for i in li]
        goals = [right[i] for i in ri]
        if all(connected(occ, starts[r], goals[r]) for r in range(N_ROBOTS)):
            break
    else:
        raise RuntimeError("scene generation failed")

    # 竞赛方向：部分局面存在对向穿行（考验窄道竞争与让行策略）
    crossing = bool(rng.random() < 0.45 and tmpl in ("single_gap", "double_gap", "horizontal"))
    if crossing:
        starts[1], goals[1] = goals[1], starts[1]

    # 过期先验：同一模板但缺口位置不同
    prior_rng = np.random.default_rng(seed + 7_000_003)
    prior_occ = make_scene(prior_rng, tmpl)
    spoof_mask = (occ > 0.5) & (np.arange(S)[None, :] >= 2) & (np.arange(S)[None, :] <= 6)

    obs = []
    for r in range(N_ROBOTS):
        rng_obs = np.random.default_rng(seed * 31 + r * 1009 + 17)
        stream = np.zeros((T_MAX, M, S, S), dtype=np.float32)
        for t in range(T_MAX):
            # LiDAR
            base_l = occ.copy()
            if cfg["lidar"] == "bias":
                base_l = np.roll(occ, shift=(1, 1), axis=(0, 1))
            elif cfg["lidar"] == "spoof":
                base_l = occ.copy()
                base_l[spoof_mask] = 0.0
            p_l = base_l + rng_obs.normal(0.0, 0.14, size=(S, S))
            # Depth
            p_d = occ + rng_obs.normal(0.0, 0.22, size=(S, S))
            if cfg["depth"] == "dropout":
                drop = rng_obs.random((S, S)) < 0.70
                p_d[drop] = 0.5
            # Prior
            base_p = occ if cfg["prior"] == "fresh" else prior_occ
            p_pr = base_p + rng_obs.normal(0.0, 0.12, size=(S, S))
            # Tactile (全图噪声，运行时按机器人邻域掩码)
            p_t = occ + rng_obs.normal(0.0, 0.05, size=(S, S))
            stream[t] = np.stack([p_l, p_d, p_pr, p_t]).clip(0.02, 0.98)
        obs.append(stream)

    return dict(env=env, seed=seed, template=tmpl, occ=occ, prior_occ=prior_occ,
                starts=starts, goals=goals, obs=obs, spoof_mask=spoof_mask)


def local_mask(pos: Tuple[int, int], radius: int = 1) -> np.ndarray:
    r, c = pos
    mask = np.zeros((S, S), dtype=bool)
    r0, r1 = max(0, r - radius), min(S, r + radius + 1)
    c0, c1 = max(0, c - radius), min(S, c + radius + 1)
    mask[r0:r1, c0:c1] = True
    return mask


# --------------------------------------------------------------------------- #
# 可信融合策略
# --------------------------------------------------------------------------- #
class Policy:
    def __init__(self, cfg: Dict, tau: float = 0.5):
        self.fusion = cfg["fusion"]
        self.contest = cfg["contest"]
        self.conflict_margin = cfg["conflict_margin"]
        self.slack_priority = cfg.get("slack_priority", True)
        self.tau = tau
        self.a = A0.copy()
        self.b = B0.copy()
        self.p_ema: Optional[np.ndarray] = None
        self.last_obs_p: Optional[np.ndarray] = None

    def weights(self) -> np.ndarray:
        ratio = self.a / np.maximum(self.b, 1e-6)
        return np.clip(np.log(np.maximum(ratio, 1e-6)), 0.03, 3.5)

    def update_trust(self, P: np.ndarray) -> None:
        if self.fusion != "trust":
            return
        L = logit(P)
        w = self.weights()
        for m in range(M):
            wj = w.copy()
            wj[m] = 0.0
            denom = float(wj.sum())
            if denom < 1e-6:
                continue
            C = np.tensordot(wj, L, axes=(0, 0)) / denom
            info_c = np.abs(C) > 0.5
            info_m = np.abs(L[m]) > 0.25
            mask = info_c & info_m
            n = int(mask.sum())
            if n == 0:
                continue
            agree = float((np.sign(C[mask]) == np.sign(L[m][mask])).mean())
            self.a[m] = 0.94 * self.a[m] + 0.60 * agree
            self.b[m] = 0.94 * self.b[m] + 1.60 * (1.0 - agree)
            self.a[m] = max(0.5, self.a[m])
            self.b[m] = max(0.5, self.b[m])

    def fuse(self, P: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        L = logit(P)
        inf = (np.abs(L) > 0.05).astype(np.float32)
        if self.fusion == "lidar":
            w = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
        elif self.fusion == "mean":
            w = np.ones(M, dtype=np.float32)
        elif self.fusion == "static":
            w = STATIC_W.astype(np.float32)
        elif self.fusion == "oracle":
            w = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        else:  # trust
            w = self.weights().astype(np.float32)
        if self.fusion == "oracle":
            raise RuntimeError("oracle handled outside")
        num = np.tensordot(w, L * inf, axes=(0, 0))
        den = np.tensordot(w, inf, axes=(0, 0))
        fused = num / (den + 1e-6)
        if self.fusion == "trust":
            delta = 1.0
            for _ in range(2):
                resid = np.abs(L - fused[None, :, :])
                shrink = np.where(resid <= delta, 1.0, delta / np.maximum(resid, 1e-6))
                weff = (w[:, None, None] * shrink * inf).astype(np.float32)
                num2 = np.sum(weff * L, axis=0)
                den2 = np.sum(weff, axis=0)
                fused = num2 / (den2 + 1e-6)
        p = sigmoid(fused)
        wsum = float(w.sum()) + 1e-6
        wn = w / wsum
        var = np.zeros((S, S), dtype=np.float32)
        for m in range(M):
            var += wn[m] * inf[m] * (L[m] - fused) ** 2
        conflict = np.clip(np.sqrt(np.maximum(var, 0.0)) / 3.0, 0.0, 1.0)
        return p.astype(np.float32), conflict

    def observe(self, P: np.ndarray, occ_true_for_oracle: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        self.last_obs_p = P
        if self.fusion == "oracle":
            p = occ_true_for_oracle.astype(np.float32)
            conflict = np.zeros((S, S), dtype=np.float32)
        else:
            self.update_trust(P)
            p, conflict = self.fuse(P)
        self.p_ema = p if self.p_ema is None else 0.55 * self.p_ema + 0.45 * p
        return self.p_ema, conflict

    def plan_map(self, p_ema: np.ndarray, conflict: np.ndarray) -> np.ndarray:
        margin = K_CONF * conflict if self.conflict_margin else 0.0
        return np.clip(p_ema + margin, 0.0, 1.0)

    def feedback(self, cell: Tuple[int, int], occupied: bool) -> None:
        if self.fusion != "trust" or self.last_obs_p is None:
            return
        P = self.last_obs_p
        for m in range(M):
            p = float(P[m][cell])
            if abs(p - 0.5) < 0.05:
                continue
            correct = (p > 0.5) == occupied
            if correct:
                self.a[m] = 0.97 * self.a[m] + 0.8
            else:
                self.b[m] = 0.97 * self.b[m] + 0.8
            self.a[m] = max(0.5, min(30.0, self.a[m]))
            self.b[m] = max(0.5, min(30.0, self.b[m]))


# --------------------------------------------------------------------------- #
# A* 与竞赛规划
# --------------------------------------------------------------------------- #
def astar(start: Tuple[int, int], goal: Tuple[int, int], blocked: np.ndarray,
          cost_map: np.ndarray) -> Optional[List[Tuple[int, int]]]:
    if start == goal:
        return []
    pq = [(0.0, 0.0, start)]
    g = {start: 0.0}
    parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
    while pq:
        _, gc, cur = heapq.heappop(pq)
        if cur == goal:
            path = []
            node = cur
            while parent[node] is not None:
                path.append(node)
                node = parent[node]  # type: ignore[assignment]
            return path[::-1]
        if gc > g.get(cur, 1e9) + 1e-9:
            continue
        r, c = cur
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < S and 0 <= nc < S):
                continue
            nxt = (nr, nc)
            if blocked[nr, nc]:
                continue
            ng = gc + float(cost_map[nr, nc])
            if ng + 1e-9 < g.get(nxt, 1e9):
                g[nxt] = ng
                parent[nxt] = cur
                h = abs(nr - goal[0]) + abs(nc - goal[1])
                heapq.heappush(pq, (ng + h, ng, nxt))
    return None


def plan_for_robot(robot: Dict, robots: List[Dict], known_paths: Dict[int, List[Tuple[int, int]]],
                   config: Dict, reserved_cells: set) -> Optional[List[Tuple[int, int]]]:
    pol: Policy = robot["policy"]
    p_plan = robot["_p_plan"]
    pos = robot["pos"]
    goal = robot["goal"]
    occ_known = np.zeros((S, S), dtype=bool)
    occ_known[0, :] = occ_known[-1, :] = occ_known[:, 0] = occ_known[:, -1] = True
    other_pos = [rr["pos"] for rr in robots if rr is not robot and not rr["done"]]

    base_cost = 1.0 + LAMBDA_RISK * p_plan
    for op in other_pos:
        base_cost[op] += 3.0  # 动态占位软代价（允许目标格被临时占用时仍可规划等待）
    if config["contest"]:
        for idx, rr in enumerate(robots):
            if rr is robot or rr["done"]:
                continue
            pj = known_paths.get(idx, [])
            for k, cell in enumerate(pj[:K_PRED]):
                base_cost[cell] += LAMBDA_CONG * (1.0 - k / (K_PRED + 1.0))

    blocked = occ_known | (p_plan >= pol.tau)
    if config["contest"] and config.get("slack_priority", True) and reserved_cells:
        for cell in reserved_cells:
            if cell != pos:
                blocked[cell] = True
    path = astar(pos, goal, blocked, base_cost)
    if path is None:
        relaxed_tau = max(0.60, min(0.90, pol.tau + 0.25))
        blocked_relax = occ_known | (p_plan >= relaxed_tau)
        if config["contest"] and config.get("slack_priority", True) and reserved_cells:
            for cell in reserved_cells:
                if cell != pos:
                    blocked_relax[cell] = True
        path = astar(pos, goal, blocked_relax, base_cost)
    return path


# --------------------------------------------------------------------------- #
# 阈值校准（split conformal，在标称源域上控制 false-free <= alpha）
# --------------------------------------------------------------------------- #
def calibrate_tau(config: Dict, seeds: List[int], alpha: float = TAU_ALPHA,
                  n_steps: int = 14) -> float:
    scores = []
    for seed in seeds:
        ep = generate_episode("E0_clean", seed)
        for r in range(N_ROBOTS):
            pol = Policy(config, tau=0.5)
            pos = ep["starts"][r]
            for t in range(n_steps):
                P = ep["obs"][r][t].copy()
                P[TACTILE][~local_mask(pos)] = 0.5
                p_ema, conf = pol.observe(P, ep["occ"])
                p_plan = pol.plan_map(p_ema, conf)
                interior = ep["occ"] > 0.5
                interior[0, :] = interior[-1, :] = interior[:, 0] = interior[:, -1] = False
                scores.extend(p_plan[interior].tolist())
    if not scores:
        return 0.5
    tau = float(np.quantile(np.asarray(scores), alpha))
    return float(np.clip(tau, 0.15, 0.97))


# --------------------------------------------------------------------------- #
# 单 episode 仿真
# --------------------------------------------------------------------------- #
def run_episode(ep: Dict, config: Dict, tau: float) -> Dict:
    occ = ep["occ"]
    robots = []
    for r in range(N_ROBOTS):
        robots.append(dict(
            pos=ep["starts"][r], goal=ep["goals"][r], done=False,
            path=[], finish_t=None, collisions=0, waited=0,
            policy=Policy(config, tau=tau), _p_plan=None, _p_ema=None, _conf=None,
            _lastP=None,
        ))

    no_move_streak = 0
    for t in range(T_MAX):
        if all(rb["done"] for rb in robots):
            break
        positions = [None if rb["done"] else rb["pos"] for rb in robots]
        active = [i for i, rb in enumerate(robots) if not rb["done"]]
        for idx in active:
            rb = robots[idx]
            P = ep["obs"][idx][t].copy()
            P[TACTILE][~local_mask(rb["pos"])] = 0.5
            p_ema, conf = rb["policy"].observe(P, occ)
            rb["_p_plan"] = rb["policy"].plan_map(p_ema, conf)

        known_paths = {i: list(robots[i]["path"]) for i in active}
        if config["contest"] and config.get("slack_priority", True):
            def prio_key(i: int):
                rb = robots[i]
                return (abs(rb["pos"][0] - rb["goal"][0]) + abs(rb["pos"][1] - rb["goal"][1]), i)
            order = sorted(active, key=prio_key)
        else:
            order = active
        for idx in order:
            rb = robots[idx]
            reserved = set()
            if config["contest"] and config.get("slack_priority", True):
                rank = {i: k for k, i in enumerate(order)}
                for j in active:
                    if rank[j] < rank[idx]:
                        reserved.update(known_paths.get(j, [])[:K_PRED])
            path = plan_for_robot(rb, robots, known_paths, config, reserved)
            path = path if path is not None else []
            if config["contest"] and config.get("slack_priority", True):
                # 若低优先级机器人正占着高优先级路径（reserved），优先侧移让出；
                # 否则不进入 reserved（等待），避免走廊对向/入口震荡。
                if not path and rb["pos"] in reserved:
                    pos = rb["pos"]
                    cand = []
                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nr, nc = pos[0] + dr, pos[1] + dc
                        if not (0 <= nr < S and 0 <= nc < S):
                            continue
                        if nr in (0, S - 1) or nc in (0, S - 1):
                            continue
                        if rb["_p_plan"][nr, nc] >= rb["policy"].tau:
                            continue
                        if (nr, nc) in reserved:
                            continue
                        if any(robots[j]["pos"] == (nr, nc) for j in active if j != idx and not robots[j]["done"]):
                            continue
                        cand.append((abs(nr - rb["goal"][0]) + abs(nc - rb["goal"][1]), (nr, nc)))
                    if cand:
                        cand.sort()
                        path = [cand[0][1]]
                    else:
                        path = []
            rb["path"] = path
            known_paths[idx] = list(rb["path"])

        desired: Dict[int, Optional[Tuple[int, int]]] = {}
        for idx, rb in enumerate(robots):
            if rb["done"]:
                desired[idx] = None
                continue
            if rb["path"]:
                nxt = rb["path"][0]
                desired[idx] = nxt if nxt != rb["pos"] else None
            else:
                desired[idx] = None

        groups: Dict[Tuple[int, int], List[int]] = defaultdict(list)
        for idx, cell in desired.items():
            if cell is not None:
                groups[cell].append(idx)

        winners = set()
        for cell, rs in groups.items():
            occupied_now = [j for j, p in enumerate(positions) if p is not None and p == cell]
            if occupied_now:
                for r in rs:
                    robots[r]["waited"] += 1
                continue
            if len(rs) == 1:
                winners.add(rs[0])
            else:
                if config.get("slack_priority", True):
                    rs_sorted = sorted(rs, key=lambda r: (len(robots[r]["path"]), robots[r]["pos"], r))
                else:
                    rs_sorted = sorted(rs)
                winners.add(rs_sorted[0])
                for r in rs_sorted[1:]:
                    robots[r]["waited"] += 1

        moved = 0
        for r in winners:
            cell = desired[r]
            assert cell is not None
            if occ[cell] > 0.5:
                robots[r]["collisions"] += 1
                robots[r]["policy"].feedback(cell, occupied=True)
                robots[r]["path"] = []
                continue
            robots[r]["pos"] = cell
            robots[r]["policy"].feedback(cell, occupied=False)
            if robots[r]["path"] and robots[r]["path"][0] == cell:
                robots[r]["path"].pop(0)
            moved += 1
            if cell == robots[r]["goal"]:
                robots[r]["done"] = True
                robots[r]["finish_t"] = t + 1

        if moved == 0:
            no_move_streak += 1
            if no_move_streak >= 6:
                break
        else:
            no_move_streak = 0

    all_done = all(rb["done"] for rb in robots)
    finish = [rb["finish_t"] for rb in robots]
    makespan = max(finish) if all_done else T_MAX
    return dict(
        success=float(all_done),
        collisions=int(sum(rb["collisions"] for rb in robots)),
        waited=int(sum(rb["waited"] for rb in robots)),
        makespan=float(makespan),
        deadlock=float(not all_done),
        trust_weights=np.mean([rb["policy"].weights() for rb in robots], axis=0),
    )


# --------------------------------------------------------------------------- #
# 竞赛评测
# --------------------------------------------------------------------------- #
def evaluate(variants: List[Dict], envs: List[str], n_episodes: int,
             seed_base: int = SEED, verbose: bool = True) -> Dict:
    # 校准阈值（按方法配置）
    calib_seeds = [seed_base + 9000 + i for i in range(6)]
    taus = {}
    for var in variants:
        taus[var["name"]] = calibrate_tau(var, calib_seeds)

    stats = {v["name"]: {e: defaultdict(list) for e in envs} for v in variants}
    for env in envs:
        for i in range(n_episodes):
            ep = generate_episode(env, seed_base + 100 * i + ENV_NAMES.index(env) * 13)
            for var in variants:
                out = run_episode(ep, var, taus[var["name"]])
                for k, val in out.items():
                    if k == "trust_weights":
                        stats[var["name"]][env]["trust"].append(val)
                    else:
                        stats[var["name"]][env][k].append(val)
    if verbose:
        print("校准阈值 tau (alpha=%.2f):" % TAU_ALPHA)
        for var in variants:
            print(f"  {var['name']:<22} tau={taus[var['name']]:.3f}")
    return stats, taus


def measure_false_free(variants: List[Dict], taus: Dict[str, float], envs: List[str],
                       n_seeds: int = 4, n_steps: int = 10) -> Dict[str, Dict[str, float]]:
    out = {v["name"]: {} for v in variants}
    for env in envs:
        for var in variants:
            rates = []
            for i in range(n_seeds):
                ep = generate_episode(env, SEED + 20000 + 31 * i + ENV_NAMES.index(env) * 7)
                for r in range(N_ROBOTS):
                    pol = Policy(var, tau=taus[var["name"]])
                    pos = ep["starts"][r]
                    interior = ep["occ"] > 0.5
                    interior[0, :] = interior[-1, :] = interior[:, 0] = interior[:, -1] = False
                    for t in range(n_steps):
                        P = ep["obs"][r][t].copy()
                        P[TACTILE][~local_mask(pos)] = 0.5
                        p_ema, conf = pol.observe(P, ep["occ"])
                        p_plan = pol.plan_map(p_ema, conf)
                        vals = p_plan[interior]
                        if vals.size:
                            rates.append(float((vals < taus[var["name"]]).mean()))
            out[var["name"]][env] = float(np.mean(rates)) if rates else 0.0
    return out


def summarize(stats: Dict, variants: List[Dict], envs: List[str]) -> None:
    print("\n" + "=" * 78)
    print("ArenaFuse-GNN R1: 机器人竞赛 × 传感器融合 benchmark")
    print("=" * 78)

    def agg(st, key):
        vals = []
        for e in envs:
            vals.extend(st[e][key])
        return np.asarray(vals, dtype=float)

    print("\n[1] 全部场景汇总")
    print(f"{'policy':<24}{'succ':>7}{'coll':>7}{'wait':>7}{'mkp':>7}{'dead':>7}")
    print("-" * 62)
    for var in variants:
        st = stats[var["name"]]
        print(f"{var['name']:<24}"
              f"{agg(st,'success').mean():7.3f}"
              f"{agg(st,'collisions').mean():7.2f}"
              f"{agg(st,'waited').mean():7.2f}"
              f"{agg(st,'makespan').mean():7.1f}"
              f"{agg(st,'deadlock').mean():7.3f}")

    print("\n[2] 分场景成功率")
    print(f"{'policy':<24}" + "".join(f"{e.split('_')[0]:>10}" for e in envs) + f"{'macro':>8}")
    print("-" * (24 + 10 * len(envs) + 8))
    for var in variants:
        st = stats[var["name"]]
        vals = [float(np.mean(st[e]["success"])) for e in envs]
        print(f"{var['name']:<24}" + "".join(f"{v:10.3f}" for v in vals) + f"{np.mean(vals):8.3f}")

    print("\n[3] 分场景平均碰撞次数")
    print(f"{'policy':<24}" + "".join(f"{e.split('_')[0]:>10}" for e in envs) + f"{'macro':>8}")
    print("-" * (24 + 10 * len(envs) + 8))
    for var in variants:
        st = stats[var["name"]]
        vals = [float(np.mean(st[e]["collisions"])) for e in envs]
        print(f"{var['name']:<24}" + "".join(f"{v:10.2f}" for v in vals) + f"{np.mean(vals):8.2f}")

    print("\n[4] 分场景平均 makespan（失败按 T_MAX 计入）")
    print(f"{'policy':<24}" + "".join(f"{e.split('_')[0]:>10}" for e in envs) + f"{'macro':>8}")
    print("-" * (24 + 10 * len(envs) + 8))
    for var in variants:
        st = stats[var["name"]]
        vals = [float(np.mean(st[e]["makespan"])) for e in envs]
        print(f"{var['name']:<24}" + "".join(f"{v:10.1f}" for v in vals) + f"{np.mean(vals):8.1f}")

    print("\n[5] 终局平均信任权重 (lidar/depth/prior/tactile)")
    for env in envs:
        tw = np.mean(np.asarray(stats["B4_arena_full"][env]["trust"]), axis=0)
        print(f"  {env:<22}" + " ".join(f"{x:5.2f}" for x in tw))

    if "ffr" in stats:
        print("\n[6] 占据格 false-free 率（目标 alpha=0.05；越低越安全）")
        print(f"{'policy':<24}" + "".join(f"{e.split('_')[0]:>10}" for e in envs) + f"{'macro':>8}")
        print("-" * (24 + 10 * len(envs) + 8))
        ffr = stats["ffr"]
        for var in variants:
            vals = [ffr[var["name"]][e] for e in envs]
            print(f"{var['name']:<24}" + "".join(f"{v:10.3f}" for v in vals) + f"{np.mean(vals):8.3f}")



if __name__ == "__main__":
    t0 = time.time()
    variants = [
        dict(name="B0_lidar_only", fusion="lidar", contest=False, conflict_margin=False, slack_priority=False),
        dict(name="B1_mean_fusion", fusion="mean", contest=False, conflict_margin=False, slack_priority=False),
        dict(name="B2_static_weighted", fusion="static", contest=False, conflict_margin=False, slack_priority=False),
        dict(name="B3_trust_only", fusion="trust", contest=False, conflict_margin=True, slack_priority=False),
        dict(name="B4_arena_full", fusion="trust", contest=True, conflict_margin=True, slack_priority=True),
        dict(name="A_no_conflict", fusion="trust", contest=True, conflict_margin=False, slack_priority=True),
        dict(name="A_no_trust", fusion="mean", contest=True, conflict_margin=True, slack_priority=True),
        dict(name="Oracle", fusion="oracle", contest=True, conflict_margin=False, slack_priority=True),
    ]
    stats, taus = evaluate(variants, ENV_NAMES, n_episodes=10, verbose=True)
    stats["ffr"] = measure_false_free(variants, taus, ENV_NAMES)
    summarize(stats, variants, ENV_NAMES)
    print(f"\n耗时 {time.time()-t0:.1f}s")
