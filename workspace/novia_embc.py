from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Callable, Set, Optional
from itertools import permutations
from math import factorial
import numpy as np


@dataclass
class InnovationPoint:
    pid: str
    component: str
    metric: str
    baseline_value: float
    new_value: float
    p_value: float
    verified: bool
    seed: int
    tags: Set[str] = field(default_factory=set)
    feat: Optional[np.ndarray] = None

    @property
    def delta(self) -> float:
        return self.new_value - self.baseline_value


@dataclass
class AffectProfile:
    label: str
    query_cost_scale: float
    speed_cap: float
    margin_boost: float


AFFECT = {
    "calm": AffectProfile("calm", 1.0, 1.0, 0.05),
    "anxious": AffectProfile("anxious", 0.6, 0.55, 0.18),
    "excited": AffectProfile("excited", 0.8, 1.1, 0.08),
    "fatigued": AffectProfile("fatigued", 0.9, 0.7, 0.12),
}


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    d = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / d) if d > 1e-12 else 0.0


class EpistemicBelief:
    """Categorical belief over latent hypotheses with query info-gain."""

    def __init__(self, hypotheses: List[str], prior: np.ndarray):
        self.hypotheses = list(hypotheses)
        p = np.asarray(prior, dtype=float)
        self.p = p / p.sum()

    def entropy(self) -> float:
        q = self.p[self.p > 0]
        return float(-(q * np.log2(q)).sum())

    def info_gain(self, channel: np.ndarray) -> float:
        ch = np.asarray(channel, dtype=float)
        ch = ch / ch.sum(axis=1, keepdims=True)
        p_o = self.p @ ch
        h_before = self.entropy()
        h_after = 0.0
        for o in range(ch.shape[1]):
            if p_o[o] <= 1e-12:
                continue
            post = self.p * ch[:, o] / p_o[o]
            h_after += p_o[o] * EpistemicBelief(self.hypotheses, post).entropy()
        return max(0.0, h_before - h_after)

    def update(self, obs: int, channel: np.ndarray) -> None:
        ch = np.asarray(channel, dtype=float)
        ch = ch / ch.sum(axis=1, keepdims=True)
        self.p = self.p * ch[:, obs]
        self.p = self.p / self.p.sum()


class VoIDecider:
    """Value-of-Information proactive interaction selector."""

    def __init__(self, kappa: float = 2.0, lambda_cost: float = 0.5,
                 threshold: float = 0.15, base_query_cost: float = 0.3):
        self.kappa = kappa
        self.lambda_cost = lambda_cost
        self.threshold = threshold
        self.base_query_cost = base_query_cost

    def evaluate(self, belief: EpistemicBelief,
                 query_channels: Dict[str, np.ndarray],
                 affect: AffectProfile, deadline_remaining: float,
                 l_cmd: float, l_human_p95: float, l_obs: float,
                 risk: float) -> Dict[str, Dict[str, float]]:
        out: Dict[str, Dict[str, float]] = {}
        for name, ch in query_channels.items():
            ig = belief.info_gain(ch)
            cost = self.base_query_cost * affect.query_cost_scale + 0.2 * risk
            feasible = (l_cmd + l_human_p95 + l_obs) <= deadline_remaining
            voi = self.kappa * ig - self.lambda_cost * cost
            if not feasible:
                voi = -1e9
            out[name] = {"ig": ig, "cost": cost,
                         "feasible": float(feasible), "voi": voi}
        return out

    def decide(self, belief: EpistemicBelief,
               query_channels: Dict[str, np.ndarray],
               affect: AffectProfile, deadline_remaining: float,
               l_cmd: float, l_human_p95: float, l_obs: float,
               risk: float, act_value: float) -> Tuple[str, str, float, Dict]:
        scores = self.evaluate(belief, query_channels, affect,
                               deadline_remaining, l_cmd, l_human_p95,
                               l_obs, risk)
        best_q, best_voi = None, -1e18
        for name, s in scores.items():
            if s["feasible"] > 0.5 and s["voi"] > best_voi:
                best_q, best_voi = name, s["voi"]
        if act_value >= max(best_voi, self.threshold):
            return "ACT", None, act_value, scores
        if best_q is not None and best_voi > self.threshold:
            return "ASK", best_q, best_voi, scores
        return "WAIT", None, max(0.0, best_voi), scores


class InnovationLedger:
    """Certifies and stores attributable innovation points."""

    def __init__(self, delta_min: float = 0.05, alpha: float = 0.05,
                 novelty_threshold: float = 0.92):
        self.points: List[InnovationPoint] = []
        self.delta_min = delta_min
        self.alpha = alpha
        self.novelty_threshold = novelty_threshold

    def make(self, pid: str, component: str, metric: str,
             baseline: float, new: float, p_value: float,
             verified: bool, seed: int, tags: Optional[Set[str]] = None,
             feat: Optional[np.ndarray] = None) -> InnovationPoint:
        return InnovationPoint(pid, component, metric, baseline, new,
                               p_value, verified, seed,
                               set(tags or ()), feat)

    def certify(self, point: InnovationPoint) -> Tuple[bool, str]:
        if not point.verified:
            return False, "unverified"
        if point.p_value > self.alpha:
            return False, "not_significant"
        if abs(point.delta) < self.delta_min:
            return False, "delta_too_small"
        if point.feat is not None:
            for q in self.points:
                if q.metric == point.metric and q.feat is not None:
                    if cosine(point.feat, q.feat) >= self.novelty_threshold:
                        return False, f"duplicate_of_{q.pid}"
        self.points.append(point)
        return True, "certified"


def shapley_attribution(components: List[str],
                        value_fn: Callable[[Set[str]], float]) -> Dict[str, float]:
    n = len(components)
    phi = {c: 0.0 for c in components}
    for perm in permutations(components):
        S: Set[str] = set()
        prev = value_fn(S)
        for c in perm:
            S = S | {c}
            cur = value_fn(S)
            phi[c] += cur - prev
            prev = cur
    for c in components:
        phi[c] /= factorial(n)
    return phi


def greedy_innovation_portfolio(points: List[InnovationPoint], budget: int,
                                tag_weights: Dict[str, float],
                                redundancy_penalty: float = 0.1
                                ) -> Tuple[List[InnovationPoint], Set[str], Dict[str, float]]:
    selected: List[InnovationPoint] = []
    covered: Set[str] = set()
    remaining = list(points)
    gains: Dict[str, float] = {}
    for _ in range(budget):
        best, best_gain = None, 0.0
        for p in remaining:
            new_tags = p.tags - covered
            gain = sum(tag_weights.get(t, 1.0) for t in new_tags)
            if p.feat is not None and selected:
                sim = max(cosine(p.feat, q.feat) for q in selected if q.feat is not None)
                gain -= redundancy_penalty * max(0.0, sim)
            if gain > best_gain:
                best, best_gain = p, gain
        if best is None:
            break
        selected.append(best)
        gains[best.pid] = best_gain
        covered |= best.tags
        remaining.remove(best)
    return selected, covered, gains


def build_query_channels() -> Dict[str, np.ndarray]:
    # hypotheses: fragile / rigid / deformable / sealed
    q_grasp = np.array([
        [0.90, 0.05, 0.03, 0.02],
        [0.05, 0.90, 0.03, 0.02],
        [0.04, 0.06, 0.85, 0.05],
        [0.05, 0.05, 0.05, 0.85],
    ])
    q_affect = np.array([
        [0.35, 0.35, 0.30],
        [0.35, 0.35, 0.30],
        [0.33, 0.33, 0.34],
        [0.33, 0.33, 0.34],
    ])
    q_material = np.array([
        [0.55, 0.15, 0.15, 0.15],
        [0.15, 0.55, 0.15, 0.15],
        [0.15, 0.15, 0.55, 0.15],
        [0.15, 0.15, 0.15, 0.55],
    ])
    return {"grasp_query": q_grasp, "affect_query": q_affect,
            "material_query": q_material}


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 信念熵与主动查询信息增益 IG(q)")
    hyps = ["fragile", "rigid", "deformable", "sealed"]
    belief = EpistemicBelief(hyps, np.array([0.4, 0.3, 0.2, 0.1]))
    chs = build_query_channels()
    print(f"  prior entropy H(b) = {belief.entropy():.3f} bits")
    for name, ch in chs.items():
        print(f"  IG({name:<14s}) = {belief.info_gain(ch):.3f} bits")

    print("=" * 72)
    print("[Demo 2] VoI 主动交互决策：LAN vs Congested / calm vs anxious")
    dec = VoIDecider()
    converged = EpistemicBelief(hyps, np.array([0.97, 0.01, 0.01, 0.01]))
    scenarios = [
        ("LAN/calm", belief, "calm", 0.40, 0.010, 0.40),
        ("LAN/anxious", belief, "anxious", 0.40, 0.010, 0.60),
        ("Congested/calm", belief, "calm", 0.10, 0.800, 0.40),
        ("Congested/anxious", belief, "anxious", 0.10, 0.800, 0.60),
        ("LAN/converged", converged, "calm", 0.40, 0.010, 0.10),
    ]
    for label, bl, aff_name, deadline, l_cmd, act_val in scenarios:
        aff = AFFECT[aff_name]
        kind, q, val, scores = dec.decide(
            bl, chs, aff, deadline,
            l_cmd=l_cmd, l_human_p95=0.20, l_obs=l_cmd,
            risk=0.2, act_value=act_val)
        best = max(scores.items(), key=lambda kv: kv[1]["voi"])
        print(f"  {label:<18s} -> {kind:<4s} query={str(q):<14s} "
              f"voi={val:.3f} best={best[0]}(IG={best[1]['ig']:.3f},"
              f"feasible={int(best[1]['feasible'])})")

    print("=" * 72)
    print("[Demo 3] 创新点认证：显著性 / 增量 / 去重（新颖性）")
    ledger = InnovationLedger(delta_min=0.05, alpha=0.05, novelty_threshold=0.92)
    base_feat = np.array([1.0, 0.0, 0.0, 0.0])
    proposals = [
        ledger.make("I1", "latency_watermark", "boundary_acc", 0.65, 0.985,
                    1e-4, True, 0, {"latency", "correctness"}, base_feat),
        ledger.make("I2", "voi_interaction", "success_rate", 0.70, 0.78,
                    0.02, True, 0, {"interaction"}, np.array([0.0, 1.0, 0.0, 0.0])),
        ledger.make("I3", "duplicate_probe", "boundary_acc", 0.65, 0.980,
                    1e-3, True, 1, {"latency"}, base_feat * 0.99),
        ledger.make("I4", "noise_probe", "success_rate", 0.72, 0.73,
                    0.30, True, 0, {"interaction"}, np.array([0.0, 0.9, 0.1, 0.0])),
        ledger.make("I5", "affect_joint", "control_energy", 0.80, 0.62,
                    0.01, True, 0, {"affect", "joint"}, np.array([0.0, 0.0, 1.0, 0.0])),
        ledger.make("I6", "unverified_probe", "success_rate", 0.70, 0.85,
                    0.001, False, 0, {"affect"}, np.array([0.0, 0.0, 0.0, 1.0])),
    ]
    for p in proposals:
        ok, reason = ledger.certify(p)
        print(f"  {p.pid} ({p.component:<18s}) delta={p.delta:+.3f} "
              f"p={p.p_value:.3g} -> {reason}")
    print(f"  certified={len(ledger.points)}: {[p.pid for p in ledger.points]}")

    print("=" * 72)
    print("[Demo 4] Shapley 归因：四组件对官方得分提升的贡献")
    comps = ["chunk_automaton", "latency_watermark",
             "affect_joint", "voi_interaction"]
    base_score = 0.55

    def value_fn(S: Set[str]) -> float:
        contrib = {"chunk_automaton": 0.08, "latency_watermark": 0.06,
                   "affect_joint": 0.05, "voi_interaction": 0.07}
        synergy = 0.02 if {"latency_watermark", "voi_interaction"} <= S else 0.0
        return base_score + sum(contrib[c] for c in S) + synergy

    phi = shapley_attribution(comps, value_fn)
    for c in comps:
        print(f"  phi({c:<18s}) = {phi[c]:.4f}")
    print(f"  sum_phi={sum(phi.values()):.4f}  "
          f"v(all)-v(empty)={value_fn(set(comps)) - value_fn(set()):.4f}")

    print("=" * 72)
    print("[Demo 5] 子模创新组合：贪心选择多样且互补的创新点")
    tag_w = {"latency": 1.0, "correctness": 1.2, "interaction": 1.1,
             "affect": 0.9, "joint": 0.8}
    for budget in (2, 3):
        sel, cov, gains = greedy_innovation_portfolio(
            ledger.points, budget, tag_w)
        print(f"  budget={budget}: selected={[p.pid for p in sel]} "
              f"covered={sorted(cov)} gains={ {k: round(v,3) for k,v in gains.items()} }")
    print("=" * 72)


if __name__ == "__main__":
    demo()
