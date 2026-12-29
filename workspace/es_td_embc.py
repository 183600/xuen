from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import numpy as np

EMOTIONS = ("calm", "anxious", "excited", "fatigued")

PROTOTYPES = {
    "calm": np.array([0.40, 0.40, 0.40, 0.40, 0.20, 0.95]),
    "anxious": np.array([0.75, 0.65, 0.70, 0.25, 0.70, 0.70]),
    "excited": np.array([0.70, 0.85, 0.80, 0.20, 0.25, 0.85]),
    "fatigued": np.array([0.25, 0.20, 0.20, 0.65, 0.35, 0.75]),
}
FEATURE_WEIGHTS = np.array([1.0, 1.0, 1.0, 1.0, 1.2, 0.8])

AFFECT_BUDGET = {"calm": 0.36, "anxious": 0.16, "excited": 0.55, "fatigued": 0.14}


@dataclass
class Plan:
    name: str
    steps: List[str]
    risk: float
    cost: float
    time: float


PLANS = [
    Plan("quick", ["approach", "grasp", "place"], risk=0.50, cost=1.0, time=3.0),
    Plan("standard", ["approach", "grasp", "carry", "place", "handoff"],
         risk=0.25, cost=1.5, time=4.2),
    Plan("cautious", ["approach", "precheck", "grasp", "verify_grasp",
                      "carry", "verify_place", "place", "handoff"],
         risk=0.08, cost=2.3, time=6.0),
]
PLAN_BY_NAME = {p.name: p for p in PLANS}

CAUTIOUS_STEPS = {s for s in PLAN_BY_NAME["cautious"].steps}


@dataclass
class SpeechAffect:
    post: Dict[str, float]
    features: np.ndarray
    asr_conf: float

    @property
    def entropy(self) -> float:
        ps = [max(1e-9, v) for v in self.post.values()]
        h = -sum(p * math.log(p) for p in ps) / math.log(len(EMOTIONS))
        return float(np.clip(h, 0.0, 1.0))

    @property
    def uncertainty(self) -> float:
        return float(np.clip(0.7 * self.entropy + 0.3 * (1.0 - self.asr_conf), 0.0, 1.0))

    @property
    def label(self) -> str:
        return max(self.post, key=self.post.get)

    @property
    def confidence(self) -> float:
        return float(max(self.post.values()))

    def expect(self, table: Dict[str, float]) -> float:
        return float(sum(self.post[k] * table[k] for k in EMOTIONS))

    @property
    def arousal(self) -> float:
        return self.expect({"calm": 0.35, "anxious": 0.80,
                            "excited": 0.85, "fatigued": 0.15})

    @property
    def valence(self) -> float:
        return self.expect({"calm": 0.60, "anxious": -0.50,
                            "excited": 0.55, "fatigued": -0.30})

    @property
    def urgency(self) -> float:
        return self.expect({"calm": 0.30, "anxious": 0.75,
                            "excited": 0.80, "fatigued": 0.25})

    @property
    def speed_cap(self) -> float:
        return float(np.clip(0.55 + 0.45 * self.arousal
                             - 0.30 * self.uncertainty, 0.45, 1.10))

    @property
    def margin_boost(self) -> float:
        base = self.expect({"calm": 0.05, "anxious": 0.18,
                            "excited": 0.08, "fatigued": 0.12})
        return float(np.clip(base + 0.15 * self.uncertainty, 0.0, 0.35))

    @property
    def risk_budget(self) -> float:
        exp = self.expect(AFFECT_BUDGET)
        return float(np.clip(exp - 0.20 * self.uncertainty, 0.08, 0.60))

    def chunk_horizon(self, latency: float, alpha: float = 0.04,
                      beta: float = 0.6) -> Tuple[float, float]:
        raw = math.sqrt(alpha * (1.0 + latency) / beta)
        cap = 0.50 * self.speed_cap * (1.0 - 0.5 * self.risk_budget)
        lo, hi = 0.10, max(0.10, cap)
        return float(np.clip(raw, lo, hi)), raw


class EmotionalSpeechEstimator:
    def __init__(self, tau: float = 0.12):
        self.tau = tau

    def estimate(self, features: np.ndarray) -> SpeechAffect:
        f = np.clip(np.asarray(features, dtype=float), 0.0, 1.0)
        logits = []
        for e in EMOTIONS:
            d = f - PROTOTYPES[e]
            logits.append(-float(np.sum(FEATURE_WEIGHTS * d * d)) / self.tau)
        logits = np.array(logits)
        logits -= logits.max()
        p = np.exp(logits)
        p /= p.sum()
        return SpeechAffect({e: float(p[i]) for i, e in enumerate(EMOTIONS)},
                            features=f, asr_conf=float(f[5]))

    @staticmethod
    def sample_features(label: str, rng: np.random.Generator,
                        noise: float = 0.05) -> np.ndarray:
        proto = PROTOTYPES[label].copy()
        jitter = rng.normal(0.0, noise, size=proto.shape)
        return np.clip(proto + jitter, 0.0, 1.0)


def _boundary_score(pause: float, pitch_reset: float) -> float:
    z = 6.0 * (pause - 0.15) + 2.0 * (pitch_reset - 0.40)
    return 1.0 / (1.0 + math.exp(-z))


def prosody_segment(pauses: List[float], pitch_resets: List[float],
                    cohesion: List[float], max_len: int = 2,
                    penalty: float = 0.20) -> Tuple[List[int], List[float]]:
    n = len(cohesion) + 1
    gain = [(_boundary_score(pauses[i], pitch_resets[i]) - cohesion[i] - penalty)
            for i in range(n - 1)]
    neg = -1e9
    dp = np.full((n + 1, n + 1), neg)
    prev = np.full((n + 1, n + 1), -1, dtype=int)
    dp[0][0] = 0.0
    for end in range(1, n + 1):
        for start in range(max(0, end - max_len), end):
            boundary_idx = end - 1
            if boundary_idx < len(gain):
                add = gain[boundary_idx]
            else:
                add = 0.0
            for p0 in range(n + 1):
                if dp[start][p0] <= neg / 2:
                    continue
                val = dp[start][p0] + add
                if val > dp[end][start]:
                    dp[end][start] = val
                    prev[end][start] = p0
    best_last = int(np.argmax(dp[n]))
    cuts = []
    cur = best_last
    end = n
    while end > 0:
        if cur > 0:
            cuts.append(cur - 1)
        end, cur = cur, int(prev[end][cur])
    cuts = sorted(set(cuts))
    return cuts, gain


def select_plan(affect: SpeechAffect, fragile_cue: bool,
                urgent_cue: bool) -> Plan:
    budget = affect.risk_budget
    if fragile_cue:
        budget = min(budget, 0.15)
    if urgent_cue:
        budget = min(0.60, budget + 0.15)
    time_weight = 0.25 if urgent_cue else 0.08
    feasible = [p for p in PLANS if p.risk <= budget + 1e-9]
    if not feasible:
        feasible = [min(PLANS, key=lambda p: p.risk)]
    return min(feasible, key=lambda p: p.cost + time_weight * p.time)


def text_only_plan(fragile_cue: bool, urgent_cue: bool) -> Plan:
    budget = AFFECT_BUDGET["calm"]
    if fragile_cue:
        budget = min(budget, 0.15)
    if urgent_cue:
        budget = min(0.60, budget + 0.15)
    feasible = [p for p in PLANS if p.risk <= budget]
    return max(feasible, key=lambda p: p.risk) if feasible else PLAN_BY_NAME["cautious"]


def greedy_affect_plan(affect: SpeechAffect, fragile_cue: bool,
                       urgent_cue: bool) -> Plan:
    label = affect.label
    budget = AFFECT_BUDGET[label]
    if fragile_cue:
        budget = min(budget, 0.15)
    if urgent_cue:
        budget = min(0.60, budget + 0.15)
    feasible = [p for p in PLANS if p.risk <= budget]
    if not feasible:
        feasible = [min(PLANS, key=lambda p: p.risk)]
    return min(feasible, key=lambda p: p.cost)


def proposed_decision(affect: SpeechAffect, fragile_cue: bool,
                      urgent_cue: bool, latency: float,
                      penalty: float = 4.0,
                      ask_cost: float = 0.45,
                      deadline_weight: float = 0.80) -> Tuple[Plan, bool, float]:
    budgets = dict(AFFECT_BUDGET)
    if fragile_cue:
        budgets = {e: min(v, 0.15) for e, v in budgets.items()}
    if urgent_cue:
        budgets = {e: min(0.60, v + 0.15) for e, v in budgets.items()}

    def feasible_plan(e: str) -> Plan:
        cands = [p for p in PLANS if p.risk <= budgets[e] + 1e-9]
        if not cands:
            cands = [min(PLANS, key=lambda p: p.risk)]
        tw = 0.25 if urgent_cue else 0.08
        return min(cands, key=lambda p: p.cost + tw * p.time)

    def expected_act(p: Plan) -> float:
        val = 0.0
        for e in EMOTIONS:
            pen = penalty if p.risk > budgets[e] + 1e-9 else 0.0
            val += affect.post[e] * (p.cost + pen)
        return val

    best_act = min(PLANS, key=expected_act)
    eu_act = expected_act(best_act)
    reveal_prob = 0.95
    eu_ask = ask_cost + deadline_weight * latency
    for e in EMOTIONS:
        oracle = feasible_plan(e)
        eu_ask += affect.post[e] * reveal_prob * oracle.cost
        eu_ask += affect.post[e] * (1.0 - reveal_prob) * (best_act.cost)
    if affect.uncertainty > 0.25 and eu_ask + 1e-9 < eu_act:
        return best_act, True, eu_ask
    return best_act, False, eu_act


@dataclass
class PlanDecomposer:
    rng_seed: int = 0

    def decompose(self, instruction: str, affect: SpeechAffect,
                  latency: float = 0.02) -> Dict[str, object]:
        fragile = any(k in instruction for k in ("易碎", "小心", "玻璃"))
        urgent = any(k in instruction for k in ("赶快", "马上", "立刻", "急"))
        plan = select_plan(affect, fragile, urgent)
        horizon, raw = affect.chunk_horizon(latency)
        chunks = []
        for i, step in enumerate(plan.steps):
            verify = {
                "approach": "target_in_reach",
                "precheck": "fragility_checked",
                "grasp": "grip_force_ok",
                "verify_grasp": "grip_force_ok",
                "carry": "object_at_goal",
                "verify_place": "pose_and_force_ok",
                "place": "pose_and_force_ok",
                "handoff": "handoff_ok",
            }[step]
            chunks.append({
                "idx": i, "step": step, "verify": verify,
                "horizon": round(horizon, 3),
                "material_req": "low_impedance" if step in CAUTIOUS_STEPS else "soft_gripper",
            })
        return {
            "instruction": instruction,
            "affect_label": affect.label,
            "affect_confidence": round(affect.confidence, 3),
            "uncertainty": round(affect.uncertainty, 3),
            "plan": plan.name,
            "risk": plan.risk,
            "cost": plan.cost,
            "risk_budget": round(affect.risk_budget, 3),
            "horizon": round(horizon, 3),
            "raw_horizon": round(raw, 3),
            "fragile_cue": fragile,
            "urgent_cue": urgent,
            "chunks": chunks,
        }


@dataclass
class SpeechChunkEncoder:
    dim: int = 8
    seed: int = 0

    def __post_init__(self):
        rng = np.random.default_rng(self.seed)
        self.task_proto = {}
        self.proj = rng.normal(0.0, 1.0, size=(self.dim, self.dim))
        self.proj /= np.linalg.norm(self.proj, axis=0, keepdims=True) + 1e-8

    def encode(self, chunk_type: str, instruction: str,
               affect: SpeechAffect) -> np.ndarray:
        if chunk_type not in self.task_proto:
            h = abs(hash(f"{chunk_type}:{instruction}")) % 1000
            self.task_proto[chunk_type] = 0.3 * np.sin(
                np.linspace(0, h + 1, self.dim))
        base = self.task_proto[chunk_type].copy()
        aff_vec = np.array([affect.arousal, affect.valence, affect.urgency,
                            affect.confidence, affect.entropy,
                            affect.speed_cap, affect.margin_boost,
                            affect.risk_budget])[:self.dim]
        aff_vec = self.proj @ aff_vec
        return np.clip(base + 0.15 * aff_vec, -1.0, 1.0)

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))


def _proposed_model(latency: float):
    def _fn(f, frag, urg, aff):
        plan, asked, _ = proposed_decision(aff, frag, urg, latency)
        return plan, asked
    return _fn


def simulate_comparison(n_episodes: int = 600, noise: float = 0.07,
                        latency: float = 0.04, seed: int = 7) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    est = EmotionalSpeechEstimator()
    models = {
        "B1_text_only": lambda f, frag, urg, aff: (text_only_plan(frag, urg), False),
        "B2_greedy_affect": lambda f, frag, urg, aff: (greedy_affect_plan(aff, frag, urg), False),
        "B3_uncertainty_voi": _proposed_model(latency),
    }
    stats = {k: {"success": 0, "violation": 0, "ask": 0, "cost": 0.0, "utility": 0.0}
             for k in models}
    for _ in range(n_episodes):
        true_e = EMOTIONS[int(rng.integers(0, len(EMOTIONS)))]
        fragile = bool(rng.random() < 0.25)
        fragile_cue = bool(fragile and rng.random() < 0.35)
        urgent_cue = bool(rng.random() < 0.15)
        feats = est.sample_features(true_e, rng, noise=noise)
        if rng.random() < 0.15:
            feats[0] += rng.normal(0.0, 0.09)
            feats[4] += rng.normal(0.0, 0.12)
        affect = est.estimate(feats)
        true_budget = AFFECT_BUDGET[true_e]
        if fragile:
            true_budget = min(true_budget, 0.15)
        if urgent_cue:
            true_budget = min(0.60, true_budget + 0.15)
        for name, fn in models.items():
            plan, asked = fn(feats, fragile_cue, urgent_cue, affect)
            if asked:
                oracle = [p for p in PLANS if p.risk <= true_budget + 1e-9]
                chosen = min(oracle, key=lambda p: p.cost) if oracle else PLAN_BY_NAME["cautious"]
            else:
                chosen = plan
            violation = chosen.risk > true_budget + 1e-9
            s = stats[name]
            s["success"] += int(not violation)
            s["violation"] += int(violation)
            s["ask"] += int(asked)
            ask_cost_total = (0.45 + 0.80 * latency) if asked else 0.0
            s["cost"] += chosen.cost + ask_cost_total
            s["utility"] += -(chosen.cost + ask_cost_total + (4.0 if violation else 0.0))
    out = {}
    for name, s in stats.items():
        out[name] = {
            "success_rate": round(s["success"] / n_episodes, 3),
            "violation_rate": round(s["violation"] / n_episodes, 3),
            "ask_rate": round(s["ask"] / n_episodes, 3),
            "avg_cost": round(s["cost"] / n_episodes, 3),
            "avg_utility": round(s["utility"] / n_episodes, 3),
        }
    return out


def demo() -> None:
    print("=" * 72)
    print("[1] 情感语音估计：原型后验 -> 调制参数")
    est = EmotionalSpeechEstimator()
    for e in EMOTIONS:
        rng = np.random.default_rng(0)
        f = est.sample_features(e, rng, noise=0.04)
        aff = est.estimate(f)
        print(f"  true={e:<9s} pred={aff.label:<9s} conf={aff.confidence:.3f} "
              f"unc={aff.uncertainty:.3f} speed={aff.speed_cap:.2f} "
              f"margin+={aff.margin_boost:.2f} budget={aff.risk_budget:.2f}")
    print()

    print("=" * 72)
    print("[2] 韵律+语义 DP 分句：恢复子任务边界")
    pauses = [0.04, 0.38, 0.06, 0.42]
    resets = [0.05, 0.80, 0.10, 0.75]
    cohesion = [0.85, 0.15, 0.80, 0.20]
    cuts, gains = prosody_segment(pauses, resets, cohesion)
    print(f"  clauses=5 true_cuts=[1, 3] predicted_cuts={cuts}")
    print("  gap_gains=" + ", ".join(f"{g:+.2f}" for g in gains))
    print()

    print("=" * 72)
    print("[3] 情感语音条件化任务分解")
    dec = PlanDecomposer()
    rng = np.random.default_rng(1)
    scenarios = [
        ("calm", "把杯子搬到桌上", False, False, 0.02),
        ("excited", "把杯子搬到桌上", False, False, 0.02),
        ("anxious", "把杯子搬到桌上", False, False, 0.02),
        ("calm", "把易碎杯子搬到桌上", True, False, 0.02),
        ("excited", "赶快把杯子搬到桌上", False, True, 0.02),
        ("fatigued", "把杯子搬到桌上", False, False, 0.80),
    ]
    for e, instr, frag, urg, lat in scenarios:
        f = est.sample_features(e, np.random.default_rng(2), noise=0.03)
        aff = est.estimate(f)
        out = dec.decompose(instr, aff, latency=lat)
        print(f"  {e:<9s} frag={int(frag)} urg={int(urg)} L={lat:.2f} -> "
              f"plan={out['plan']:<8s} risk={out['risk']:.2f} "
              f"budget={out['risk_budget']:.2f} H={out['horizon']:.3f} "
              f"chunks={[c['step'] for c in out['chunks']]}")
    print()

    print("=" * 72)
    print("[4] 不确定性 -> VOI 澄清决策（ASK 随混合比例/延迟变化）")
    rng = np.random.default_rng(3)
    for mix in (0.05, 0.30, 0.50):
        f = ((1.0 - mix) * PROTOTYPES["excited"]
             + mix * PROTOTYPES["anxious"]
             + rng.normal(0.0, 0.03, size=6))
        f = np.clip(f, 0.0, 1.0)
        aff = est.estimate(f)
        for lat in (0.02, 0.50):
            plan, asked, eu = proposed_decision(aff, False, False, lat)
            print(f"  mix={mix:.2f} L={lat:.2f} unc={aff.uncertainty:.3f} "
                  f"-> plan={plan.name:<8s} ask={int(asked)} EU={eu:.3f}")
    print()

    print("=" * 72)
    print("[5] 语音情感条件化块编码相似度")
    enc = SpeechChunkEncoder()
    a_calm = est.estimate(est.sample_features("calm", np.random.default_rng(4), 0.03))
    a_anx = est.estimate(est.sample_features("anxious", np.random.default_rng(5), 0.03))
    c1 = enc.encode("grasp", "把杯子放桌上", a_calm)
    c2 = enc.encode("grasp", "把杯子放桌上", a_anx)
    c3 = enc.encode("place", "把杯子放桌上", a_calm)
    print(f"  sim(grasp+calm, grasp+anxious) = {enc.similarity(c1, c2):.3f}")
    print(f"  sim(grasp+calm, place+calm)    = {enc.similarity(c1, c3):.3f}")
    print()

    print("=" * 72)
    print("[6] 合成对比实验（600 episodes）")
    for noise in (0.04, 0.10, 0.18):
        stats = simulate_comparison(n_episodes=600, noise=noise, latency=0.04)
        print(f"  acoustic_noise={noise:.2f}")
        for name, m in stats.items():
            print(f"    {name:<20s} success={m['success_rate']:.3f} "
                  f"viol={m['violation_rate']:.3f} ask={m['ask_rate']:.3f} "
                  f"cost={m['avg_cost']:.3f} util={m['avg_utility']:.3f}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
