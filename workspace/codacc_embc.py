"""CoDaC-EMBC: Cooperative Dataset-Curated Embodied Multi-modal Behavioral Controller.

本轮（第 1 轮，灵感词：数据集 / 协同控制）的最小可运行产物骨架：
  1. 协同块级数据集 D 与覆盖半径 rho(D)、设施选址（facility location）覆盖增益；
  2. 预算 + 每智能体配额下的子模贪心数据策展（coverage / coverage+uncertainty / random）；
  3. 小规模精确 Shapley 数据估值，识别高价值、冗余与有害（负价值）episode；
  4. 协同事件自动机与联合块（joint chunk）联合验证 + 局部回滚；
  5. 通信受限下的合同网（contract-net）块分配与截止时间中止；
  6. 延迟消息下的多智能体一致性（consensus）误差收缩；
  7. 差分团队奖励（difference reward）的协同信用分配；
  8. 带留出集门控的闭环数据飞轮（验证不改善则拒绝更新）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
from itertools import combinations
import numpy as np


# ==================== 1. 协同块级数据集与覆盖度量 ====================

@dataclass
class Episode:
    """一条协同块级轨迹（可来自任一智能体 / 人类伙伴）。"""
    eid: int
    agent: str
    domain: str
    feat: np.ndarray
    label: int
    uncertainty: float = 0.0
    quality: float = 1.0


class CooperativeDataset:
    """协同数据集：支持覆盖半径、设施选址增益与按域统计。"""

    def __init__(self, episodes: List[Episode]):
        self.episodes = list(episodes)
        self._X = (np.stack([e.feat for e in episodes])
                   if episodes else np.zeros((0, 0)))
        self._cache_sel: Optional[np.ndarray] = None
        self._cache_max: Optional[np.ndarray] = None

    def features(self) -> np.ndarray:
        return self._X

    def by_agent(self) -> Dict[str, List[int]]:
        out: Dict[str, List[int]] = {}
        for i, e in enumerate(self.episodes):
            out.setdefault(e.agent, []).append(i)
        return out

    def domain_hist(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for e in self.episodes:
            out[e.domain] = out.get(e.domain, 0) + 1
        return out

    @staticmethod
    def similarity(A: np.ndarray, B: np.ndarray, sigma: float = 1.0) -> np.ndarray:
        d2 = ((A[:, None, :] - B[None, :, :]) ** 2).sum(axis=-1)
        return np.exp(-d2 / (2.0 * sigma * sigma))

    @staticmethod
    def _min_dist(A: np.ndarray, B: np.ndarray) -> np.ndarray:
        if A.shape[0] == 0:
            return np.full(B.shape[0], np.inf)
        d2 = ((B[:, None, :] - A[None, :, :]) ** 2).sum(axis=-1)
        return np.sqrt(d2.min(axis=1))

    def coverage_radius(self, ref: np.ndarray) -> float:
        if len(self.episodes) == 0:
            return float("inf")
        return float(self._min_dist(self._X, ref).max())

    def facility_gain(self, idx: int, selected: List[int], ref: np.ndarray,
                      sigma: float = 1.0, ref_weights: Optional[np.ndarray] = None) -> float:
        """F(S) = sum_x w_x max_{s in S} sim(x, s) 的边际增益。"""
        if ref_weights is None:
            ref_weights = np.ones(ref.shape[0]) / max(1, ref.shape[0])
        sim_new = self.similarity(ref, self._X[idx:idx + 1], sigma)[:, 0]
        if not selected:
            cur = np.zeros(ref.shape[0])
        else:
            sim_sel = self.similarity(ref, self._X[selected], sigma)
            cur = sim_sel.max(axis=1)
        return float(np.sum(ref_weights * np.maximum(0.0, sim_new - cur)))


class DatasetCurator:
    """覆盖度 + 不确定性 + 每智能体配额的子模数据策展。"""

    def __init__(self, dataset: CooperativeDataset, seed: int = 0):
        self.ds = dataset
        self.rng = np.random.default_rng(seed)

    def greedy_select(self, budget: int, ref: np.ndarray,
                      per_agent_cap: Optional[int] = None,
                      strategy: str = "facility",
                      sigma: float = 1.0) -> List[int]:
        n = len(self.ds.episodes)
        if n == 0 or budget <= 0:
            return []
        selected: List[int] = []
        counts: Dict[str, int] = {}
        available: Set[int] = set(range(n))
        ref_weights = np.ones(ref.shape[0]) / max(1, ref.shape[0])
        if strategy == "random":
            order = list(self.rng.permutation(n))
            for i in order:
                if len(selected) >= budget:
                    break
                ag = self.ds.episodes[i].agent
                if per_agent_cap is not None and counts.get(ag, 0) >= per_agent_cap:
                    continue
                selected.append(int(i))
                counts[ag] = counts.get(ag, 0) + 1
            return selected

        sim_ref_all = self.ds.similarity(ref, self.ds.features(), sigma)
        cur_max = np.zeros(ref.shape[0])
        for _ in range(min(budget, n)):
            best_i, best_score = None, -1e18
            for i in sorted(available):
                ep = self.ds.episodes[i]
                if per_agent_cap is not None and counts.get(ep.agent, 0) >= per_agent_cap:
                    continue
                cov_gain = float(np.sum(ref_weights * np.maximum(
                    0.0, sim_ref_all[:, i] - cur_max)))
                unc_mult = 1.0 + (0.05 * ep.uncertainty
                                  if strategy == "coverage_uncertainty" else 0.0)
                score = (cov_gain * unc_mult) * max(0.0, ep.quality)
                if score > best_score:
                    best_i, best_score = i, score
            if best_i is None:
                break
            selected.append(best_i)
            available.remove(best_i)
            ep = self.ds.episodes[best_i]
            counts[ep.agent] = counts.get(ep.agent, 0) + 1
            cur_max = np.maximum(cur_max, sim_ref_all[:, best_i])
        return selected

    def active_acquisition(self, pool_indices: List[int], selected: List[int],
                           ref: np.ndarray, k: int = 3) -> List[int]:
        """主动采集：覆盖增益 x 模型不确定性（用已选集的标签均值预测方差近似）。"""
        if not pool_indices:
            return []
        chosen = list(selected)
        out: List[int] = []
        X_sel = self.ds.features()[chosen] if chosen else np.zeros((0, self.ds.features().shape[1]))
        y_sel = np.array([self.ds.episodes[i].label for i in chosen]) if chosen else np.zeros(0)
        for _ in range(min(k, len(pool_indices))):
            best_i, best_score = None, -1e18
            for i in pool_indices:
                if i in out or i in chosen:
                    continue
                ep = self.ds.episodes[i]
                # 不确定性：候选到已选特征的最小距离（越大越不确定）+ 显式 uncertainty
                if X_sel.shape[0] > 0:
                    dmin = float(np.sqrt(((X_sel - ep.feat) ** 2).sum(axis=1).min()))
                else:
                    dmin = 1.0
                unc = 0.5 * dmin + 0.5 * ep.uncertainty
                cov = self.ds.facility_gain(i, chosen, ref)
                score = unc * (0.2 + cov)
                if score > best_score:
                    best_i, best_score = i, score
            if best_i is None:
                break
            out.append(best_i)
            chosen.append(best_i)
            X_sel = self.ds.features()[chosen]
            y_sel = np.array([self.ds.episodes[j].label for j in chosen])
        return out


# ==================== 2. 轻量 kNN 预测器与精确 Shapley 估值 ====================

class KNN:
    def __init__(self, k: int = 3):
        self.k = k
        self.X: Optional[np.ndarray] = None
        self.y: Optional[np.ndarray] = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "KNN":
        self.X = X.copy()
        self.y = y.astype(int).copy()
        return self

    def predict_proba(self, Q: np.ndarray) -> np.ndarray:
        out = np.full(Q.shape[0], 0.5)
        if self.X is None or self.X.shape[0] == 0:
            return out
        d2 = ((Q[:, None, :] - self.X[None, :, :]) ** 2).sum(axis=-1)
        k = min(self.k, self.X.shape[0])
        idx = np.argsort(d2, axis=1)[:, :k]
        out = self.y[idx].mean(axis=1)
        return out

    def accuracy(self, Q: np.ndarray, y: np.ndarray) -> float:
        return float((self.predict_proba(Q) >= 0.5).astype(int).__eq__(y).mean())


def shapley_episode_values(episodes: List[Episode],
                           subset_fn: Callable[[List[int]], float]) -> np.ndarray:
    """小规模精确 Shapley：phi_i = sum_{S subset N\\i} |S|!(n-|S|-1)!/n! [v(S+i)-v(S)]。"""
    n = len(episodes)
    fact = [1] * (n + 1)
    for i in range(1, n + 1):
        fact[i] = fact[i - 1] * i
    cache: Dict[int, float] = {}

    def val(mask: int) -> float:
        if mask not in cache:
            idx = [i for i in range(n) if mask & (1 << i)]
            cache[mask] = subset_fn(idx)
        return cache[mask]

    phi = np.zeros(n)
    full = (1 << n) - 1
    for i in range(n):
        others = [j for j in range(n) if j != i]
        for r in range(len(others) + 1):
            for comb in combinations(others, r):
                s_mask = sum(1 << j for j in comb)
                w = fact[r] * fact[n - r - 1] / fact[n]
                phi[i] += w * (val(s_mask | (1 << i)) - val(s_mask))
    return phi


# ==================== 3. 协同联合块自动机与联合验证 ====================

@dataclass
class JointChunk:
    name: str
    chunk_type: str
    roles: List[str]                 # 需要的智能体角色
    verify: Callable[[Dict[str, Any]], bool]
    deadline_ms: float = 1500.0
    passed: bool = False


class CooperativeAutomaton:
    """协同事件自动机：状态 = (阶段, 共享对象状态)，里程碑产生联合块。"""

    def __init__(self):
        self.states = ["start", "reached", "grasped_A", "handed",
                       "placed_B", "done"]
        self.milestones = ["reached", "grasped_A", "handed", "placed_B", "done"]
        self.transitions = {
            ("start", "reach_A"): "reached",
            ("reached", "grasp_A"): "grasped_A",
            ("grasped_A", "handoff_AB"): "handed",
            ("handed", "place_B"): "placed_B",
            ("placed_B", "release_ok"): "done",
        }
        self.cur = "start"
        self.history = ["start"]

    def reset(self) -> None:
        self.cur = "start"
        self.history = ["start"]

    def step(self, event: str) -> Optional[str]:
        nxt = self.transitions.get((self.cur, event))
        if nxt is not None:
            self.cur = nxt
            self.history.append(nxt)
        return nxt


class JointChunkDecomposer:
    """把协同事件轨迹切分为联合块，每块绑定联合验证谓词。"""

    ROLE_TABLE = {
        "reach_A": ["arm_A"],
        "grasp_A": ["arm_A"],
        "handoff_AB": ["arm_A", "arm_B"],
        "place_B": ["arm_B"],
        "release_ok": ["arm_B"],
    }
    TYPE_TABLE = {
        "reach_A": "approach",
        "grasp_A": "grasp",
        "handoff_AB": "handoff",
        "place_B": "place",
        "release_ok": "release",
    }

    def __init__(self, automaton: CooperativeAutomaton):
        self.auto = automaton

    @staticmethod
    def _verify(ctype: str) -> Callable[[Dict[str, Any]], bool]:
        def _v(w: Dict[str, Any]) -> bool:
            if ctype == "approach":
                return bool(w.get("arm_A_reached", False))
            if ctype == "grasp":
                return bool(w.get("grip_A_force_ok", False))
            if ctype == "handoff":
                return bool(w.get("grip_B_force_ok", False)
                            and w.get("A_released", False)
                            and w.get("rel_pose_ok", False))
            if ctype == "place":
                return bool(w.get("pose_B_force_ok", False))
            if ctype == "release":
                return bool(w.get("done_ok", False))
            return False
        return _v

    def decompose(self, events: List[str]) -> List[JointChunk]:
        self.auto.reset()
        chunks: List[JointChunk] = []
        buf: List[str] = []
        for ev in events:
            nxt = self.auto.step(ev)
            if nxt is None:
                buf.append(ev)
                continue
            buf.append(ev)
            if nxt in self.auto.milestones:
                ev0 = buf[0] if buf else ev
                ctype = self.TYPE_TABLE.get(ev0, "unknown")
                chunks.append(JointChunk(
                    name=f"joint_{len(chunks)}_{ctype}",
                    chunk_type=ctype,
                    roles=list(self.ROLE_TABLE.get(ev0, [])),
                    verify=self._verify(ctype),
                    deadline_ms=1500.0 if ctype != "handoff" else 2500.0,
                ))
                buf = []
        return chunks


# ==================== 4. 合同网分配 + 截止时间中止 ====================

@dataclass
class Bid:
    agent: str
    cost: float
    latency_ms: float
    available: bool = True


class ContractNetAllocator:
    """联合块角色分配：最小化 cost + λ·latency，不满足 deadline 则中止。"""

    def __init__(self, lambda_latency: float = 0.4):
        self.lambda_latency = lambda_latency

    def allocate(self, chunk: JointChunk,
                 bids: Dict[str, List[Bid]]) -> Dict[str, Any]:
        assigned: Dict[str, str] = {}
        used: Set[str] = set()
        max_latency = 0.0
        total_cost = 0.0
        for role in chunk.roles:
            cands = [b for b in bids.get(role, []) if b.available
                     and b.agent not in used]
            if not cands:
                return {"ok": False, "reason": "no_feasible_bid",
                        "assigned": assigned, "latency_ms": max_latency,
                        "cost": total_cost}
            best = min(cands, key=lambda b: b.cost + self.lambda_latency * b.latency_ms)
            assigned[role] = best.agent
            used.add(best.agent)
            max_latency = max(max_latency, best.latency_ms)
            total_cost += best.cost
        if max_latency > chunk.deadline_ms:
            return {"ok": False, "reason": "deadline_exceeded",
                    "assigned": assigned, "latency_ms": max_latency,
                    "cost": total_cost}
        return {"ok": True, "assigned": assigned, "latency_ms": max_latency,
                "cost": total_cost}


# ==================== 5. 通信受限一致性（延迟消息） ====================

class DelayedConsensus:
    """多智能体对共享对象位姿估计的一致性；支持固定通信延迟。"""

    def __init__(self, n: int, edges: List[Tuple[int, int]], delay: int = 1,
                 step: float = 0.35):
        from collections import deque
        self.n = n
        self.edges = list(edges)
        self.delay = max(0, int(delay))
        self.step = step
        self.nbrs: Dict[int, List[int]] = {i: [] for i in range(n)}
        for (i, j) in self.edges:
            self.nbrs[i].append(j)
            self.nbrs[j].append(i)
        self.directed = [(i, j) for (i, j) in self.edges] + \
                        [(j, i) for (i, j) in self.edges]
        self.pending: Dict[Tuple[int, int], Any] = {
            (i, j): deque() for (i, j) in self.directed}

    def run(self, z0: np.ndarray, iters: int = 20) -> List[float]:
        z = z0.copy()
        last: Dict[Tuple[int, int], np.ndarray] = {
            (i, j): z0[i].copy() for (i, j) in self.directed}
        errs: List[float] = []
        for _ in range(iters):
            snap = z.copy()
            for (i, j) in self.directed:
                q = self.pending[(i, j)]
                q.append(snap[i].copy())
                if len(q) > self.delay:
                    last[(i, j)] = q.popleft()
            z_new = z.copy()
            for j in range(self.n):
                if self.nbrs[j]:
                    avg = np.mean([last[(i, j)] for i in self.nbrs[j]], axis=0)
                    z_new[j] = (1 - self.step) * z[j] + self.step * avg
            z = z_new
            errs.append(float(np.max(np.linalg.norm(
                z - z.mean(axis=0, keepdims=True), axis=1))))
        return errs


# ==================== 6. 差分团队奖励（协同信用分配） ====================

def difference_rewards(team_reward: Callable[[Tuple[int, ...]], float],
                       joint_action: Tuple[int, ...],
                       baseline_action: Tuple[int, ...]) -> np.ndarray:
    r_all = team_reward(joint_action)
    out = np.zeros(len(joint_action))
    for i in range(len(joint_action)):
        cf = list(joint_action)
        cf[i] = baseline_action[i]
        out[i] = r_all - team_reward(tuple(cf))
    return out


# ==================== 7. 带留出集门控的闭环数据飞轮 ====================

class FlywheelGate:
    """维护验证集性能；候选数据/模型只有在留出集最差域不退化时才接受。"""

    def __init__(self, X_val: np.ndarray, y_val: np.ndarray,
                 domains_val: List[str]):
        self.X_val = X_val
        self.y_val = y_val
        self.domains_val = domains_val
        self.best_worst = -1.0
        self.best_model: Optional[KNN] = None
        self.log: List[Dict[str, Any]] = []

    def worst_domain_acc(self, model: KNN) -> float:
        worst = 1.0
        for d in sorted(set(self.domains_val)):
            mask = np.array([x == d for x in self.domains_val])
            acc = model.accuracy(self.X_val[mask], self.y_val[mask])
            worst = min(worst, acc)
        return worst

    def check_and_accept(self, candidate: KNN, tag: str) -> bool:
        worst = self.worst_domain_acc(candidate)
        accepted = worst >= self.best_worst - 1e-9
        if accepted:
            self.best_worst = worst
            self.best_model = candidate
        self.log.append({"tag": tag, "worst": round(worst, 3),
                         "accepted": accepted, "best": round(self.best_worst, 3)})
        return accepted


# ==================== 8. 合成数据与完整演示 ====================

def build_synthetic_dataset(seed: int = 0) -> Tuple[List[Episode], np.ndarray,
                                                     np.ndarray, List[str]]:
    """按域非均匀采样 + 长尾域；返回 (episodes, X_val, y_val, domains_val)。"""
    rng = np.random.default_rng(seed)
    centers = {
        "common": np.array([0.0, 0.0, 0.0, 0.0]),
        "fragile": np.array([3.0, 1.0, 0.0, 0.0]),
        "anxious": np.array([0.0, 3.0, 1.0, 0.0]),
        "handoff": np.array([1.5, 1.5, 3.0, 0.0]),
        "long_tail": np.array([3.5, 3.5, 3.5, 3.0]),
    }
    counts = {"common": 100, "fragile": 40, "anxious": 30,
              "handoff": 20, "long_tail": 10}
    agents = ["arm_A", "arm_B", "human_proxy"]
    episodes: List[Episode] = []
    eid = 0
    for dom, cnt in counts.items():
        for _ in range(cnt):
            x = centers[dom] + rng.normal(0, 0.55, size=4)
            label = int(x[0] + 0.6 * x[1] - 0.25 * x[2] > 1.2)
            episodes.append(Episode(
                eid=eid, agent=agents[eid % len(agents)], domain=dom,
                feat=x, label=label,
                uncertainty=float(np.clip(1.0 / (1.0 + cnt / 20.0), 0.0, 1.0)),
                quality=0.8 if dom == "long_tail" else 1.0))
            eid += 1
    # 参考/测试分布：域均衡，强调长尾覆盖
    X_ref, y_ref, dom_ref = [], [], []
    for dom, c in centers.items():
        for _ in range(25):
            x = c + rng.normal(0, 0.55, size=4)
            X_ref.append(x)
            y_ref.append(int(x[0] + 0.6 * x[1] - 0.25 * x[2] > 1.2))
            dom_ref.append(dom)
    return episodes, np.array(X_ref, dtype=float), np.array(y_ref, dtype=int), dom_ref


def evaluate_selection(ds: CooperativeDataset, selected: List[int],
                       X_test: np.ndarray, y_test: np.ndarray,
                       domains_test: List[str]) -> Dict[str, float]:
    X = ds.features()[selected]
    y = np.array([ds.episodes[i].label for i in selected])
    model = KNN(k=3).fit(X, y)
    acc = model.accuracy(X_test, y_test)
    per_dom = []
    for d in sorted(set(domains_test)):
        mask = np.array([x == d for x in domains_test])
        per_dom.append(model.accuracy(X_test[mask], y_test[mask]))
    dist = np.sqrt(((X_test[:, None, :] - X[None, :, :]) ** 2).sum(axis=-1)).min(axis=1)
    return {
        "coverage_radius": round(float(dist.max()), 3),
        "coverage_mean": round(float(dist.mean()), 3),
        "acc": round(acc, 3),
        "worst_domain_acc": round(float(min(per_dom)), 3),
        "n_selected": len(selected),
    }


def run_cooperative_episode(fail_handoff_once: bool = True) -> Dict[str, Any]:
    """协同块执行 + 联合验证 + 失败仅回滚当前联合块。"""
    auto = CooperativeAutomaton()
    dec = JointChunkDecomposer(auto)
    events = ["reach_A", "grasp_A", "handoff_AB", "place_B", "release_ok"]
    chunks = dec.decompose(events)
    allocator = ContractNetAllocator()
    bids = {
        "arm_A": [Bid("arm_A", cost=1.0, latency_ms=120)],
        "arm_B": [Bid("arm_B", cost=1.2, latency_ms=150)],
    }
    world_states = [
        {"arm_A_reached": True},
        {"grip_A_force_ok": True},
        {"grip_B_force_ok": not fail_handoff_once, "A_released": True,
         "rel_pose_ok": True},
        {"grip_B_force_ok": True, "A_released": True, "rel_pose_ok": True,
         "pose_B_force_ok": True},
        {"done_ok": True},
    ]
    passed: List[str] = []
    log: List[Dict[str, Any]] = []
    for k, chunk in enumerate(chunks):
        alloc = allocator.allocate(chunk, bids)
        if not alloc["ok"]:
            log.append({"chunk": chunk.name, "status": "aborted",
                        "reason": alloc["reason"]})
            break
        ok = chunk.verify(world_states[k])
        if not ok and chunk.chunk_type == "handoff" and fail_handoff_once:
            log.append({"chunk": chunk.name, "status": "rollback_retry",
                        "alloc": alloc["assigned"]})
            fail_handoff_once = False
            ok = chunk.verify(world_states[k + 1])
            if ok:
                log.append({"chunk": chunk.name, "status": "retry_ok",
                            "alloc": alloc["assigned"]})
                passed.append(chunk.name)
                continue
        if ok:
            passed.append(chunk.name)
            log.append({"chunk": chunk.name, "status": "passed",
                        "alloc": alloc["assigned"]})
        else:
            log.append({"chunk": chunk.name, "status": "failed",
                        "alloc": alloc["assigned"]})
            break
    return {"n_chunks": len(chunks), "passed": passed,
            "passed_count": len(passed), "log": log}


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 数据集策展：覆盖贪心 vs 随机采样（同预算 30 条，5 种子均值）")
    seeds = [7, 11, 21, 31, 41]
    budget = 30
    agg: Dict[str, Dict[str, List[float]]] = {
        s: {"coverage_radius": [], "coverage_mean": [], "acc": [],
            "worst_domain_acc": []}
        for s in ("random", "facility", "coverage_uncertainty")
    }
    episodes, X_test, y_test, dom_test = build_synthetic_dataset(seed=7)
    ds = CooperativeDataset(episodes)
    print(f"  seed=7 全体 episode={len(episodes)} 域分布={ds.domain_hist()}")
    for seed in seeds:
        eps_s, Xt, yt, dt = build_synthetic_dataset(seed=seed)
        ds_s = CooperativeDataset(eps_s)
        cur_s = DatasetCurator(ds_s, seed=seed + 100)
        for strategy in agg:
            sel = cur_s.greedy_select(budget, Xt, per_agent_cap=None,
                                      strategy=strategy)
            m = evaluate_selection(ds_s, sel, Xt, yt, dt)
            for k in agg[strategy]:
                agg[strategy][k].append(m[k])
    for strategy, vals in agg.items():
        avg = {k: float(np.mean(v)) for k, v in vals.items()}
        print(f"  {strategy:<20s} rho_max={avg['coverage_radius']:.3f} "
              f"rho_mean={avg['coverage_mean']:.3f} acc={avg['acc']:.3f} "
              f"worst_dom={avg['worst_domain_acc']:.3f}")
    # 子模性：边际增益应递减
    gains = []
    sel_path: List[int] = []
    for step in range(8):
        best = max((i for i in range(len(episodes)) if i not in sel_path),
                   key=lambda i: ds.facility_gain(i, sel_path, X_test))
        gains.append(round(ds.facility_gain(best, sel_path, X_test), 4))
        sel_path.append(best)
    print(f"  设施选址边际增益序列（递减验证子模性）: {gains}")
    print()

    print("=" * 72)
    print("[Demo 2] 精确 Shapley 估值：识别高价值 / 冗余 / 有害 episode")
    sub = [
        Episode(0, "arm_A", "r0", np.array([0.0, 0.0, 0.0, 0.0]), 0),
        Episode(1, "arm_A", "r0", np.array([0.4, 0.0, 0.0, 0.0]), 0),
        Episode(2, "arm_B", "r1", np.array([4.0, 4.0, 0.0, 0.0]), 1),
        Episode(3, "arm_A", "r1", np.array([4.4, 4.0, 0.0, 0.0]), 1),
        Episode(4, "arm_B", "r2", np.array([-4.0, 0.0, 0.0, 0.0]), 0),
        Episode(5, "human_proxy", "r2", np.array([-4.0, 4.0, 0.0, 0.0]), 1),
        Episode(99, "human_proxy", "poison", np.array([0.2, 0.05, 0.0, 0.0]), 1),
    ]
    X_val = np.array([
        [0.1, 0.0, 0, 0], [0.3, 0.0, 0, 0],
        [4.1, 4.0, 0, 0], [4.3, 4.0, 0, 0],
        [-4.0, 0.1, 0, 0], [-4.0, 3.9, 0, 0],
        [0.2, 0.05, 0, 0], [0.1, 0.1, 0, 0],
    ])
    y_val = np.array([0, 0, 1, 1, 0, 1, 0, 0])

    def subset_value(idx: List[int]) -> float:
        if not idx:
            return 0.0
        model = KNN(k=1).fit(np.stack([sub[i].feat for i in idx]),
                             np.array([sub[i].label for i in idx]))
        return model.accuracy(X_val, y_val)

    phi = shapley_episode_values(sub, subset_value)
    for e, v in zip(sub, phi):
        print(f"  eid={e.eid:<3d} dom={e.domain:<10s} y={e.label} phi={v:+.4f}")
    good = int(np.argmax(phi))
    bad = int(np.argmin(phi))
    print(f"  最高价值 eid={sub[good].eid} (phi={phi[good]:+.4f}); "
          f"最低价值 eid={sub[bad].eid} (phi={phi[bad]:+.4f}), "
          f"是否负值={bool(phi[bad] < 0)}")
    print()

    print("=" * 72)
    print("[Demo 3] 协同联合块：联合验证 + 局部回滚 + 合同网分配")
    res = run_cooperative_episode(fail_handoff_once=True)
    print(f"  n_chunks={res['n_chunks']} passed={res['passed_count']}/"
          f"{res['n_chunks']}")
    for r in res["log"]:
        print(f"  {r['chunk']:<20s} status={r['status']:<14s} "
              f"alloc={r.get('alloc', '-')}")
    auto_tmp = CooperativeAutomaton()
    handoff = JointChunkDecomposer(auto_tmp).decompose(
        ["reach_A", "grasp_A", "handoff_AB"])[-1]
    slow_bids = {
        "arm_A": [Bid("arm_A", cost=1.0, latency_ms=3000)],
        "arm_B": [Bid("arm_B", cost=1.2, latency_ms=3000)],
    }
    aborted = ContractNetAllocator().allocate(handoff, slow_bids)
    print(f"  deadline 超时中止: ok={aborted['ok']} reason={aborted['reason']} "
          f"latency={aborted['latency_ms']:.0f}ms > {handoff.deadline_ms:.0f}ms")
    print()

    print("=" * 72)
    print("[Demo 4] 通信延迟下的一致性误差收缩（4 agent 环图）")
    rng = np.random.default_rng(1)
    z0 = rng.normal(0, 1.0, size=(4, 2))
    for delay in (0, 1, 3):
        cons = DelayedConsensus(n=4, edges=[(0, 1), (1, 2), (2, 3), (3, 0)],
                                delay=delay, step=0.25)
        errs = cons.run(z0, iters=25)
        print(f"  delay={delay} err@0={errs[0]:.3f} err@10={errs[9]:.3f} "
              f"err@25={errs[-1]:.3f}")
    print()

    print("=" * 72)
    print("[Demo 5] 差分团队奖励（协同信用分配）")
    def team_reward(act: Tuple[int, ...]) -> float:
        a, b = act
        return 2.0 - 0.5 * abs(a - 1) - 0.8 * abs(b - 2) - 0.4 * float(a == b)
    joint = (1, 2)
    base = (0, 0)
    dr = difference_rewards(team_reward, joint, base)
    print(f"  联合动作={joint} 基线={base} r_team={team_reward(joint):.2f} "
          f"difference_rewards={np.round(dr, 3).tolist()}")
    print()

    print("=" * 72)
    print("[Demo 6] 闭环数据飞轮门控（留出最差域不退化才接受）")
    gate = FlywheelGate(X_test, y_test, dom_test)
    X_all = ds.features()
    y_all = np.array([e.label for e in episodes])
    curator = DatasetCurator(ds, seed=3)
    cand_sizes = [20, 40, 80, 120]
    for sz in cand_sizes:
        sel = curator.greedy_select(sz, X_test, per_agent_cap=None,
                                    strategy="facility")
        model = KNN(k=3).fit(X_all[sel], y_all[sel])
        ok = gate.check_and_accept(model, tag=f"n={sz}")
        print(f"  candidate n={sz:<3d} worst_dom={gate.log[-1]['worst']:.3f} "
              f"accepted={ok} best={gate.best_worst:.3f}")
    # 有害更新：标签翻转的候选数据，验证最差域退化，应被门控拒绝
    rng = np.random.default_rng(123)
    harmful_mask = rng.random(len(episodes)) < 0.7
    y_harm = np.where(harmful_mask, 1 - y_all, y_all)
    harmful_model = KNN(k=3).fit(X_all, y_harm)
    ok = gate.check_and_accept(harmful_model, tag="harmful_labels")
    print(f"  candidate harmful   worst_dom={gate.log[-1]['worst']:.3f} "
          f"accepted={ok} best={gate.best_worst:.3f}")
    print(f"  接受次数={sum(1 for x in gate.log if x['accepted'])}/"
          f"{len(gate.log)}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
