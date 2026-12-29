from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set
import numpy as np


# ==================== 基础数据结构 ====================

@dataclass
class Persona:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_req(self) -> float:
        return {"calm": 0.25, "anxious": 0.45, "excited": 0.30, "fatigued": 0.40}[self.label]

    @property
    def speed_pref(self) -> float:
        return {"calm": 0.50, "anxious": 0.25, "excited": 0.85, "fatigued": 0.40}[self.label]

    @property
    def stability_weight(self) -> float:
        return 0.8 if self.label == "anxious" else 0.5


@dataclass
class PlacementCandidate:
    name: str
    xy: Tuple[float, float]
    stability: float
    clearance: float
    speed: float
    base_value: float

    @property
    def feature(self) -> np.ndarray:
        return np.array([self.xy[0], self.xy[1], self.stability,
                         self.clearance, self.speed], dtype=float)

    def task_value(self, persona: Persona) -> float:
        w_s = persona.stability_weight
        w_c = persona.margin_req
        w_v = 0.30 + 0.40 * persona.speed_pref
        return float(self.base_value + w_s * self.stability
                     + w_c * self.clearance + w_v * self.speed)


# ==================== 1. 差异化定位效用与 DPP 选点 ====================

class DifferentiatedUtility:
    """U(S)=任务价值 - 碰撞惩罚 + λ_diff·空间/功能覆盖度。"""

    def __init__(self, persona: Persona, lam_diff: float = 0.9,
                 min_sep: float = 0.35, collision_weight: float = 2.0):
        self.persona = persona
        self.lam_diff = lam_diff
        self.min_sep = min_sep
        self.collision_weight = collision_weight

    @staticmethod
    def dist(a: PlacementCandidate, b: PlacementCandidate) -> float:
        return float(np.linalg.norm(np.asarray(a.xy) - np.asarray(b.xy)))

    def coverage(self, chosen: List[PlacementCandidate]) -> float:
        if len(chosen) < 2:
            return 0.0
        vals = []
        for i in range(len(chosen)):
            for j in range(i + 1, len(chosen)):
                vals.append(min(self.dist(chosen[i], chosen[j]) / 0.60, 1.0))
        return float(np.mean(vals)) if vals else 0.0

    def utility(self, chosen: List[PlacementCandidate]) -> float:
        if not chosen:
            return 0.0
        task = sum(c.task_value(self.persona) for c in chosen)
        pen = 0.0
        for i in range(len(chosen)):
            for j in range(i + 1, len(chosen)):
                d = self.dist(chosen[i], chosen[j])
                pen += self.collision_weight * max(0.0, self.min_sep - d) ** 2
        return float(task - pen + self.lam_diff * self.coverage(chosen))


class DPPSelector:
    """贪心 DPP：L=diag(q)Kdiag(q)，q_i=exp(v_i/τ)，K_ij 为特征相似核。"""

    def __init__(self, sigma: float = 0.40, temperature: float = 0.35):
        self.sigma = sigma
        self.temperature = temperature

    def _kernel(self, candidates: List[PlacementCandidate]) -> np.ndarray:
        feats = np.stack([c.feature for c in candidates])
        diff = feats[:, None, :] - feats[None, :, :]
        sq = np.sum(diff ** 2, axis=-1)
        return np.exp(-sq / (2.0 * self.sigma ** 2))

    def select(self, candidates: List[PlacementCandidate], k: int,
               persona: Persona) -> List[PlacementCandidate]:
        n = len(candidates)
        if n == 0:
            return []
        k = min(k, n)
        values = np.array([c.task_value(persona) for c in candidates])
        q = np.exp(values / self.temperature)
        K = self._kernel(candidates)
        L = np.outer(q, q) * K
        chosen_idx: List[int] = []
        for _ in range(k):
            best_i, best_gain = -1, -1.0
            for i in range(n):
                if i in chosen_idx:
                    continue
                sub_idx = chosen_idx + [i]
                sub = L[np.ix_(sub_idx, sub_idx)]
                gain = float(np.linalg.det(sub))
                if gain > best_gain + 1e-12:
                    best_gain, best_i = gain, i
            if best_i < 0:
                break
            chosen_idx.append(best_i)
        return [candidates[i] for i in chosen_idx]


# ==================== 2. 差异化优势 / 差值奖励 RL ====================

class SoftmaxPolicy:
    """按 (persona, step) 条件化的表格 softmax 策略，支持动作掩码。"""

    def __init__(self, n_candidates: int, lr: float = 0.12, seed: int = 0):
        self.lr = lr
        self.rng = np.random.default_rng(seed)
        self.logits: Dict[Tuple[str, int], np.ndarray] = {}
        self.baseline: Dict[Tuple[str, int], float] = {}
        self.n_candidates = n_candidates

    def _ensure(self, key: Tuple[str, int]) -> None:
        if key not in self.logits:
            self.logits[key] = np.zeros(self.n_candidates, dtype=float)
            self.baseline[key] = 0.0

    def probs(self, key: Tuple[str, int], mask: List[int]) -> np.ndarray:
        self._ensure(key)
        z = np.full(self.n_candidates, -1e9)
        z[mask] = self.logits[key][mask]
        z = z - np.max(z)
        e = np.exp(z)
        e[~np.isin(np.arange(self.n_candidates), mask)] = 0.0
        s = e.sum()
        return e / s if s > 0 else e

    def sample(self, key: Tuple[str, int], mask: List[int]) -> int:
        p = self.probs(key, mask)
        return int(self.rng.choice(np.arange(self.n_candidates), p=p))

    def update(self, key: Tuple[str, int], mask: List[int], action: int,
               advantage: float, gamma: float = 0.95) -> None:
        self._ensure(key)
        p = self.probs(key, mask)
        self.baseline[key] += self.lr * (advantage - self.baseline[key])
        adv = advantage - self.baseline[key]
        grad = -p.copy()
        grad[action] += 1.0
        self.logits[key] += self.lr * adv * grad
        self.logits[key] -= 0.002 * self.logits[key]  # 轻微 L2 稳定

    def greedy(self, key: Tuple[str, int], mask: List[int]) -> int:
        self._ensure(key)
        scores = self.logits[key][mask]
        return int(mask[int(np.argmax(scores))])


class DAPPOAgent:
    """Differentiated Advantage Positioning Policy Optimization 的教学版。"""

    def __init__(self, n_candidates: int, lr: float = 0.12, seed: int = 42):
        self.policy = SoftmaxPolicy(n_candidates, lr=lr, seed=seed)

    def run_episode(self, candidates: List[PlacementCandidate], persona: Persona,
                    utility: DifferentiatedUtility, k: int,
                    use_difference: bool = True) -> Tuple[List[PlacementCandidate], List[Tuple]]:
        chosen: List[PlacementCandidate] = []
        trajectory: List[Tuple[Tuple[str, int], List[int], int, float]] = []
        idx_of = {c.name: i for i, c in enumerate(candidates)}
        for t in range(k):
            mask = [idx_of[c.name] for c in candidates if c not in chosen]
            if not mask:
                break
            key = (persona.label, t)
            a = self.policy.sample(key, mask)
            c = candidates[a]
            prev_u = utility.utility(chosen)
            chosen.append(c)
            if use_difference:
                r = utility.utility(chosen) - prev_u
            else:
                r = c.task_value(persona)
            trajectory.append((key, mask, a, r))
        # 蒙特卡洛回报 + 策略梯度更新
        G = 0.0
        returns = [0.0] * len(trajectory)
        for t in reversed(range(len(trajectory))):
            G = trajectory[t][3] + 0.95 * G
            returns[t] = G
        for (key, mask, a, _), g in zip(trajectory, returns):
            self.policy.update(key, mask, a, g)
        return chosen, trajectory

    def greedy_placement(self, candidates: List[PlacementCandidate],
                         persona: Persona, k: int) -> List[PlacementCandidate]:
        chosen: List[PlacementCandidate] = []
        idx_of = {c.name: i for i, c in enumerate(candidates)}
        for t in range(k):
            mask = [idx_of[c.name] for c in candidates if c not in chosen]
            a = self.policy.greedy((persona.label, t), mask)
            chosen.append(candidates[a])
        return chosen


# ==================== 3. 宏观差异化定位：利基组合 ====================

@dataclass
class Niche:
    name: str
    signature: np.ndarray
    agent_score: float = 0.0
    reference_score: float = 0.0
    visits: int = 0

    @property
    def differentiated_advantage(self) -> float:
        return self.agent_score - self.reference_score


class NichePortfolio:
    """按“相对参考策略的差异优势 + 覆盖不足”选择要投入的定位利基。"""

    def __init__(self, niches: List[Niche], kappa: float = 0.3):
        self.niches = niches
        self.kappa = kappa
        self.total_visits = 0

    def select(self) -> Niche:
        if self.total_visits == 0:
            best = max(self.niches, key=lambda n: n.differentiated_advantage)
        else:
            def score(n: Niche) -> float:
                coverage = n.visits / max(1, self.total_visits)
                return n.differentiated_advantage + self.kappa * (1.0 - coverage)
            best = max(self.niches, key=score)
        best.visits += 1
        self.total_visits += 1
        return best


# ==================== 4. 演示与自检 ====================

def build_candidates() -> List[PlacementCandidate]:
    return [
        PlacementCandidate("c0", (0.20, 0.20), stability=0.80, clearance=0.40, speed=0.50, base_value=1.00),
        PlacementCandidate("c1", (0.27, 0.26), stability=0.80, clearance=0.45, speed=0.50, base_value=0.98),
        PlacementCandidate("c2", (0.82, 0.82), stability=0.75, clearance=0.80, speed=0.60, base_value=0.84),
        PlacementCandidate("c3", (0.20, 0.82), stability=0.65, clearance=0.70, speed=0.55, base_value=0.78),
        PlacementCandidate("c4", (0.82, 0.20), stability=0.70, clearance=0.60, speed=0.70, base_value=0.76),
    ]


def demo() -> None:
    rng = np.random.default_rng(7)
    candidates = build_candidates()
    persona = Persona("calm", 0.8)
    k = 2
    utility = DifferentiatedUtility(persona)
    dpp = DPPSelector()

    print("=" * 76)
    print("[Demo 1] 差异化定位：DPP 选点 vs 贪心最高任务价值")
    dpp_set = dpp.select(candidates, k, persona)
    greedy_set = sorted(candidates, key=lambda c: -c.task_value(persona))[:k]
    print("  DPP      :", [c.name for c in dpp_set], "U=%.3f" % utility.utility(dpp_set))
    print("  贪心任务值:", [c.name for c in greedy_set], "U=%.3f" % utility.utility(greedy_set))
    print()

    print("=" * 76)
    print("[Demo 2] 差值奖励 RL：DAPPO 学到差异化定位，普通 RL 塌缩到高价值簇")
    for use_diff, label in [(False, "普通 RL (仅任务价值)"), (True, "DAPPO (差值/差异化奖励)")]:
        agent = DAPPOAgent(len(candidates), lr=0.10, seed=0)
        for ep in range(600):
            agent.run_episode(candidates, persona, utility, k, use_difference=use_diff)
        chosen = agent.greedy_placement(candidates, persona, k)
        print(f"  {label:<28s} greedy={[c.name for c in chosen]} U={utility.utility(chosen):.3f}")
    print()

    print("=" * 76)
    print("[Demo 3] 宏观差异化定位：按差异优势 + 低覆盖选择利基")
    niches = [
        Niche("fragile_place", np.array([0.1, 0.9, 0.2]), agent_score=0.72, reference_score=0.75),
        Niche("crowded_handoff", np.array([0.8, 0.5, 0.4]), agent_score=0.81, reference_score=0.70),
        Niche("fast_carry", np.array([0.2, 0.3, 0.9]), agent_score=0.78, reference_score=0.71),
        Niche("stable_grasp", np.array([0.6, 0.8, 0.1]), agent_score=0.76, reference_score=0.74),
    ]
    portfolio = NichePortfolio(niches, kappa=0.3)
    picks = [portfolio.select().name for _ in range(6)]
    print("  选择序列:", picks)
    print("  访问计数:", {n.name: n.visits for n in niches})
    print("=" * 76)


if __name__ == "__main__":
    demo()
