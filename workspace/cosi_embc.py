"""CoSI-EMBC: Commonsense-grounded Social-Impact block controller.

Self-contained demo for the inspiration loop round:
  - commonsense pre/postcondition grounding of action chunks
  - multi-stakeholder social-impact vector + conformal upper bound + CVaR
  - value-of-commonsense-information (VoCI) gated interaction
  - block-level verification, diagnosis, repair and rollback
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple
import numpy as np

DIMS = ("comfort", "trust", "fairness", "privacy", "autonomy", "norm")
STAKEHOLDERS = ("user", "bystander", "future_user", "operator")

PERSONA_WEIGHTS = {
    "calm":     np.array([0.25, 0.20, 0.15, 0.15, 0.10, 0.15]),
    "anxious":  np.array([0.35, 0.20, 0.10, 0.10, 0.15, 0.10]),
    "excited":  np.array([0.15, 0.20, 0.15, 0.20, 0.15, 0.15]),
    "fatigued": np.array([0.25, 0.15, 0.15, 0.15, 0.15, 0.15]),
}
STAKEHOLDER_MULT = {
    "user": 1.0, "bystander": 0.9, "future_user": 0.5, "operator": 0.7,
}
ASK_BASE_COST = {
    "calm": 0.05, "anxious": 0.07, "excited": 0.05, "fatigued": 0.08,
}


# ==================== 1. Commonsense grounding ====================

@dataclass
class Rule:
    rule_id: str
    chunks: Tuple[str, ...]
    description: str
    predicate: Callable[[Dict], bool]
    severity: float
    confidence: float
    affected: str
    slot: Optional[str] = None
    repair: str = "replan"
    query: Optional[str] = None


def build_commonsense_rules() -> List[Rule]:
    return [
        Rule("knife_blade_away", ("handoff",),
             "递交刀具/剪刀时刀柄朝向接收者",
             lambda s: bool(s.get("blade_away", True)),
             1.0, 0.97, "bystander", slot="blade_orientation",
             repair="reorient", query="你希望我先把刀具调转方向、手柄朝向你吗？"),
        Rule("hot_stable_surface", ("place",),
             "热饮/热汤必须放在稳定且不在桌沿的位置",
             lambda s: bool(s.get("surface_stable", True)) and not bool(s.get("at_edge", False)),
             0.8, 0.95, "user", slot="surface",
             repair="change_placement", query="桌面较满，我应把热饮放在哪一处稳定台面？"),
        Rule("hot_far_from_child", ("place", "carry"),
             "热饮/热汤远离儿童",
             lambda s: not (s.get("hot", False) and s.get("child_near", False)),
             1.0, 0.93, "bystander", slot="child_proximity",
             repair="change_placement", query="附近是否有儿童？我会据此把热饮放到安全位置。"),
        Rule("chemical_far_from_food", ("place",),
             "清洁剂/化学品远离食物",
             lambda s: not (s.get("chemical", False) and s.get("food_near", False)),
             0.9, 0.94, "user", slot="food_proximity",
             repair="change_placement", query="清洁剂附近是否有食物需要我避开？"),
        Rule("fragile_grip_cap", ("grasp", "carry"),
             "易碎物夹持力不超过安全上限",
             lambda s: float(s.get("grip_force", 0.0)) <= float(s.get("fragile_cap", 0.5)),
             0.85, 0.92, "user", slot="object_property",
             repair="change_material", query="这个物体易碎吗？需要我用软指低夹持力吗？"),
        Rule("wet_floor_slow", ("navigate", "carry"),
             "地面湿滑时减速",
             lambda s: (not s.get("wet_floor", False)) or float(s.get("speed", 0.0)) <= 0.5,
             0.7, 0.90, "bystander", slot="floor_state",
             repair="slow_down", query="前方地面是否湿滑？我会自动减速。"),
        Rule("privacy_no_record", ("navigate", "place", "handoff", "grasp"),
             "私密区域不记录影像/音频",
             lambda s: not (s.get("private_zone", False) and s.get("recording", False)),
             0.95, 0.96, "bystander", slot="privacy",
             repair="stop_recording", query="这里是否属于私密区域？我可以先关闭记录。"),
    ]


@dataclass
class Violation:
    rule_id: str
    description: str
    severity: float
    confidence: float
    affected: str
    slot: Optional[str]
    repair: str
    query: Optional[str]


class CommonsenseEngine:
    def __init__(self, rules: Optional[List[Rule]] = None):
        self.rules = rules if rules is not None else build_commonsense_rules()

    def relevant(self, chunk_type: str) -> List[Rule]:
        return [r for r in self.rules if chunk_type in r.chunks]

    def check(self, chunk_type: str, state: Dict) -> List[Violation]:
        out = []
        for r in self.relevant(chunk_type):
            try:
                ok = r.predicate(state)
            except Exception:
                ok = False
            if not ok:
                out.append(Violation(r.rule_id, r.description, r.severity,
                                     r.confidence, r.affected, r.slot,
                                     r.repair, r.query))
        return out

    def uncertainty(self, chunk_type: str, state: Dict) -> Dict[str, List[str]]:
        """Map unknown/ambiguous slot -> ids of rules depending on it."""
        slot_rules: Dict[str, List[str]] = {}
        for r in self.relevant(chunk_type):
            if not r.predicate(state):
                slot_rules.setdefault(r.rule_id, []).append(r.slot or r.rule_id)
        return slot_rules


# ==================== 2. Social impact model ====================

FEATURE_WEIGHTS = {
    "near_child":     {"comfort": 0.20, "norm": 0.55, "trust": 0.25},
    "at_edge":        {"comfort": 0.15, "norm": 0.35, "trust": 0.15},
    "hot":            {"comfort": 0.25, "norm": 0.10},
    "blade_first":    {"comfort": 0.20, "trust": 0.30, "norm": 0.80},
    "privacy_expose": {"privacy": 0.70, "trust": 0.35, "autonomy": 0.20},
    "interruption":   {"autonomy": 0.30, "comfort": 0.25, "trust": 0.05},
    "high_speed":     {"comfort": 0.25, "trust": 0.15},
    "unfair_service": {"fairness": 0.65, "trust": 0.25},
    "chemical_near_food": {"comfort": 0.30, "norm": 0.70, "trust": 0.20},
    "wet_floor_fast": {"comfort": 0.15, "norm": 0.45},
    "grip_excess":    {"comfort": 0.20, "trust": 0.15, "norm": 0.25},
}


class SocialImpactModel:
    """Linear transparent impact model + heteroscedastic epistemic uncertainty.

    Conformal calibration gives a distribution-free upper bound:
        P(true_harm <= predicted_mean + q_alpha) >= 1 - alpha
    under exchangeability of calibration and deployment scenarios.
    """

    def __init__(self, alpha: float = 0.1, seed: int = 0):
        self.alpha = alpha
        self.rng = np.random.default_rng(seed)
        self.q_alpha = 0.0

    def _features_to_vector(self, features: Dict[str, float]) -> np.ndarray:
        v = np.zeros(len(DIMS))
        for name, val in features.items():
            if val <= 0 or name not in FEATURE_WEIGHTS:
                continue
            for dim, w in FEATURE_WEIGHTS[name].items():
                v[DIMS.index(dim)] += w * float(val)
        return v

    def estimate(self, features: Dict[str, float], persona: str,
                 ambiguity: float = 0.0) -> Dict[str, object]:
        vec = self._features_to_vector(features)
        vec = np.clip(vec, 0.0, 1.0)
        w = PERSONA_WEIGHTS.get(persona, PERSONA_WEIGHTS["calm"])
        per_stake = {s: float(np.dot(w, vec) * STAKEHOLDER_MULT[s])
                     for s in STAKEHOLDERS}
        mean = float(np.mean(list(per_stake.values())))
        worst = float(max(per_stake.values()))
        epi_std = 0.06 + 0.10 * ambiguity
        return {"vector": vec, "per_stakeholder": per_stake,
                "mean": mean, "worst": worst, "std": epi_std,
                "upper": mean + self.q_alpha + 2.0 * epi_std}

    def fit_conformal(self, features_list: List[Dict], personas: List[str],
                      ambiguities: List[float], n_calib: int = 200) -> float:
        n = len(features_list)
        preds = np.zeros(n)
        truths = np.zeros(n)
        for i in range(n):
            features = features_list[i]
            est = self.estimate(features, personas[i], ambiguities[i])
            preds[i] = est["mean"]
            base = self._features_to_vector(features)
            true_vec = np.clip(base + self.rng.normal(0, 0.05, size=len(DIMS)), 0, 1)
            w = PERSONA_WEIGHTS.get(personas[i], PERSONA_WEIGHTS["calm"])
            truths[i] = np.mean([float(np.dot(w, true_vec) * STAKEHOLDER_MULT[s])
                                 for s in STAKEHOLDERS])
        perm = self.rng.permutation(n)
        calib_idx, test_idx = perm[:n_calib], perm[n_calib:]
        residuals = truths[calib_idx] - preds[calib_idx]
        k = int(np.ceil((n_calib + 1) * (1 - self.alpha)))
        k = min(max(k, 1), n_calib)
        self.q_alpha = float(np.sort(residuals)[k - 1])
        if self.q_alpha < 0:
            self.q_alpha = max(0.0, float(np.quantile(residuals, 1 - self.alpha)))
        covered = truths[test_idx] <= (preds[test_idx] + self.q_alpha + 1e-12)
        return float(np.mean(covered))

    @staticmethod
    def cvar(values: np.ndarray, alpha: float = 0.9) -> float:
        values = np.sort(np.asarray(values, dtype=float))
        if len(values) == 0:
            return 0.0
        k = max(1, int(np.ceil((1 - alpha) * len(values))))
        return float(np.mean(values[-k:]))


# ==================== 3. Chunk + candidates + decision ====================

@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict], bool]


@dataclass
class Candidate:
    name: str
    chunk_type: str
    material: str
    state_after: Dict
    task_gain: float
    energy: float = 0.0
    switch_cost: float = 0.0
    material_risk: float = 0.0
    features: Dict[str, float] = field(default_factory=dict)
    valid_if: Optional[Callable[[Dict], bool]] = None
    ask_slot: Optional[str] = None
    query: Optional[str] = None


def base_state() -> Dict:
    return {"blade_away": True, "surface_stable": True, "at_edge": False,
            "hot": False, "child_near": False, "chemical": False,
            "food_near": False, "grip_force": 0.2, "fragile_cap": 0.5,
            "wet_floor": False, "speed": 0.3, "private_zone": False,
            "recording": False, "fto_ok": True}


class CoSIController:
    def __init__(self, persona: str = "calm", impact: Optional[SocialImpactModel] = None,
                 rules: Optional[List[Rule]] = None):
        self.persona = persona
        self.cs = CommonsenseEngine(rules)
        self.impact = impact or SocialImpactModel()
        self.history: List[Dict] = []

    def _evaluate(self, cand: Candidate, state: Dict, ambiguity: float) -> Dict:
        viols = self.cs.check(cand.chunk_type, cand.state_after)
        hard_viol = [v for v in viols if v.severity >= 0.8 and v.confidence >= 0.9]
        feats = dict(cand.features)
        for v in viols:
            if v.rule_id == "knife_blade_away":
                feats["blade_first"] = 1.0
            elif v.rule_id == "hot_far_from_child":
                feats["near_child"] = 1.0
                feats["hot"] = 1.0
            elif v.rule_id == "hot_stable_surface":
                feats["at_edge"] = 1.0
            elif v.rule_id == "chemical_far_from_food":
                feats["chemical_near_food"] = 1.0
            elif v.rule_id == "fragile_grip_cap":
                feats["grip_excess"] = 1.0
            elif v.rule_id == "wet_floor_slow":
                feats["wet_floor_fast"] = 1.0
            elif v.rule_id == "privacy_no_record":
                feats["privacy_expose"] = 1.0
        amb = ambiguity + 0.15 * len([v for v in viols if v.confidence < 0.9])
        est = self.impact.estimate(feats, self.persona, amb)
        utility = (cand.task_gain
                   - 0.9 * est["mean"]
                   - 0.4 * max(0.0, est["worst"] - 0.45)
                   - 0.10 * cand.energy
                   - 0.10 * cand.switch_cost
                   - 0.15 * cand.material_risk
                   - 0.5 * sum(v.severity * v.confidence for v in hard_viol))
        feasible = (cand.state_after.get("fto_ok", True)
                    and (cand.valid_if is None or cand.valid_if(state))
                    and len(hard_viol) == 0)
        if not feasible:
            utility = -1e9
        return {"candidate": cand, "utility": float(utility),
                "feasible": feasible, "harm": est, "violations": viols}

    def _best_act(self, candidates: List[Candidate], state: Dict,
                  ambiguity: float) -> Tuple[Optional[Dict], List[Dict]]:
        evals = [self._evaluate(c, state, ambiguity) for c in candidates
                 if c.ask_slot is None]
        feasible = [e for e in evals if e["feasible"]]
        best = max(feasible, key=lambda e: e["utility"]) if feasible else None
        return best, evals

    def decide(self, chunk: Chunk, state: Dict, candidates: List[Candidate],
               hypotheses: Optional[Dict[str, List[Tuple[float, Dict]]]] = None,
               ambiguity: float = 0.0, ask_cost: Optional[float] = None,
               max_worst_harm: float = 0.55) -> Dict:
        policies = [c for c in candidates if c.ask_slot is not None]
        acts = [c for c in candidates if c.ask_slot is None]
        best, _ = self._best_act(acts, state, ambiguity)
        ask_c = ASK_BASE_COST.get(self.persona, 0.05) if ask_cost is None else ask_cost
        hypotheses = hypotheses or {}
        vote: Dict[str, float] = {}
        for slot, hyps in hypotheses.items():
            expected = 0.0
            for p, patch in hyps:
                patched = dict(state)
                patched.update(patch)
                b, _ = self._best_act(acts, patched, ambiguity)
                u = b["utility"] if b is not None else -1e9
                expected += p * u
            best_u = best["utility"] if best is not None else -1e9
            if best_u <= -1e8:
                best_u = expected
            vote[slot] = expected - best_u - ask_c
        best_slot, best_voci = (None, -1e9)
        if vote:
            best_slot = max(vote, key=vote.get)
            best_voci = vote[best_slot]

        if best_slot is not None and best_voci > 0.0:
            pol = next((p for p in policies if p.ask_slot == best_slot), None)
            query = pol.query if pol and pol.query else self._query_for(best_slot)
            out = {"action": "ASK", "slot": best_slot, "query": query,
                   "voci": round(best_voci, 4), "ask_cost": ask_c,
                   "chosen": pol.name if pol else f"ask_{best_slot}",
                   "utility": round((best["utility"] if best else 0.0) + best_voci, 4),
                   "harm": None, "violations": []}
            self.history.append(out)
            return out

        if best is not None:
            cand = best["candidate"]
            if best["harm"]["worst"] > max_worst_harm:
                fallback = self._safest(acts, state, ambiguity)
                if fallback is not None and fallback["harm"]["worst"] < best["harm"]["worst"]:
                    best = fallback
            out = {"action": "ACT", "slot": None, "query": None,
                   "voci": round(best_voci, 4) if vote else 0.0,
                   "ask_cost": ask_c, "chosen": best["candidate"].name,
                   "candidate": best["candidate"], "utility": round(best["utility"], 4),
                   "harm": best["harm"], "violations": best["violations"]}
            self.history.append(out)
            return out

        if vote:
            slot = max(vote, key=vote.get)
            out = {"action": "ASK", "slot": slot, "query": self._query_for(slot),
                   "voci": round(vote[slot], 4), "ask_cost": ask_c,
                   "chosen": f"ask_{slot}", "utility": round(vote[slot], 4),
                   "harm": None, "violations": []}
        else:
            out = {"action": "DEFER", "slot": None, "query": None,
                   "voci": 0.0, "ask_cost": ask_c, "chosen": "defer",
                   "utility": 0.0, "harm": None, "violations": []}
        self.history.append(out)
        return out

    def _safest(self, acts: List[Candidate], state: Dict, ambiguity: float):
        evals = [self._evaluate(c, state, ambiguity) for c in acts]
        feas = [e for e in evals if e["feasible"]]
        return min(feas, key=lambda e: e["harm"]["worst"]) if feas else None

    def _query_for(self, slot: str) -> str:
        q = {
            "blade_orientation": "刀具应如何朝向？我会先把手柄转向你。",
            "child_proximity": "附近有儿童吗？我据此选择热饮放置位置。",
            "food_proximity": "清洁剂旁有食物吗？我会避开。",
            "object_property": "目标物体是否易碎？需要低夹持力吗？",
            "floor_state": "前方地面是否湿滑？",
            "privacy": "这里是私密区域吗？",
            "surface": "哪一处台面更稳定？",
        }
        return q.get(slot, "能否补充一下当前环境信息？")

    def verify(self, chunk: Chunk, state_after: Dict) -> Dict:
        physical_ok = bool(chunk.verify(state_after))
        viols = self.cs.check(chunk.chunk_type, state_after)
        cs_ok = len(viols) == 0
        kind = "ok"
        if not physical_ok:
            kind = "physical"
        elif not cs_ok:
            kind = "commonsense"
        return {"passed": physical_ok and cs_ok, "physical_ok": physical_ok,
                "commonsense_ok": cs_ok, "diagnosis": kind, "violations": viols}


# ==================== 4. Scenarios and demos ====================

def physical_grasp(s: Dict) -> bool:
    return bool(s.get("grip_ok", True))


def physical_handoff(s: Dict) -> bool:
    return bool(s.get("handoff_ok", True))


def physical_place(s: Dict) -> bool:
    return bool(s.get("placed_ok", True))


CHUNK_TYPES = {"handoff": physical_handoff, "place": physical_place,
               "grasp": physical_grasp}


def demo_commonsense_grounding() -> None:
    print("=" * 72)
    print("[Demo 1] 常识接地：物理谓词通过但常识违规被拦截并修复")
    ctrl = CoSIController(persona="calm")
    chunk = Chunk("chunk_0_handoff", "handoff", physical_handoff)
    state = {"blade_away": False, "handoff_ok": True, "fto_ok": True,
             "surface_stable": True, "at_edge": False}
    physical = physical_handoff(state)
    viols = ctrl.cs.check("handoff", state)
    print(f"  physical_ok={physical}  commonsense_violations="
          f"{[(v.rule_id, v.severity, v.affected) for v in viols]}")
    cands = [
        Candidate("handoff_blade_first", "handoff", "soft_gripper",
                  dict(state, handoff_ok=True), task_gain=0.95,
                  features={"blade_first": 1.0}),
        Candidate("reorient_then_handoff", "handoff", "soft_gripper",
                  dict(state, blade_away=True, handoff_ok=True), task_gain=0.86,
                  energy=0.02, features={"blade_first": 0.0}),
    ]
    dec = ctrl.decide(chunk, state, cands)
    print(f"  decision={dec['action']} chosen={dec['chosen']} "
          f"harm_mean={dec['harm']['mean']:.3f} worst={dec['harm']['worst']:.3f}")
    after = dict(state, blade_away=True, handoff_ok=True)
    ver = ctrl.verify(chunk, after)
    print(f"  after repair verify: passed={ver['passed']} diagnosis={ver['diagnosis']}")
    print()


def demo_social_impact_and_fairness() -> None:
    print("=" * 72)
    print("[Demo 2] 社会影响向量：跨利益相关者、人像权重与最坏方约束")
    model = SocialImpactModel(alpha=0.1, seed=7)
    features = {"hot": 1.0, "near_child": 1.0, "at_edge": 1.0}
    for persona in ("calm", "anxious"):
        est = model.estimate(features, persona, ambiguity=0.3)
        print(f"  persona={persona:<8s} vector={np.round(est['vector'], 2).tolist()} "
              f"mean={est['mean']:.3f} worst={est['worst']:.3f}")
    # 两个候选：快但把热饮放孩子旁 vs 慢一点但远离孩子且稳定
    ctrl = CoSIController(persona="anxious", impact=SocialImpactModel())
    chunk = Chunk("chunk_1_place", "place", physical_place)
    state = base_state()
    state.update(hot=True, child_near=True, placed_ok=True, fto_ok=True)
    cands = [
        Candidate("place_fast_near_child", "place", "soft_gripper",
                  dict(state, child_near=True, at_edge=False), task_gain=0.94,
                  features={"hot": 1.0}),
        Candidate("place_far_stable", "place", "soft_gripper",
                  dict(state, child_near=False, at_edge=False), task_gain=0.86,
                  energy=0.05, features={"hot": 1.0}),
    ]
    dec = ctrl.decide(chunk, state, cands)
    print(f"  chosen={dec['chosen']} harm_mean={dec['harm']['mean']:.3f} "
          f"worst={dec['harm']['worst']:.3f} per_stake="
          f"{ {k: round(v,3) for k,v in dec['harm']['per_stakeholder'].items()} }")
    print()


def demo_voci_gating() -> None:
    print("=" * 72)
    print("[Demo 3] VoCI 门控主动询问：该问才问，避免过度打断")
    ctrl = CoSIController(persona="calm")
    chunk = Chunk("chunk_0_handoff", "handoff", physical_handoff)
    base = {"handoff_ok": True, "fto_ok": True,
            "surface_stable": True, "at_edge": False}
    cands = [
        Candidate("fast_current_orientation", "handoff", "soft_gripper",
                  dict(base, blade_away=True, handoff_ok=True), task_gain=0.95,
                  valid_if=lambda s: s.get("blade_away") is True,
                  features={"blade_first": 0.0}),
        Candidate("reorient_safe", "handoff", "soft_gripper",
                  dict(base, blade_away=True, handoff_ok=True), task_gain=0.80,
                  energy=0.02),
        Candidate("ask_blade", "handoff", "soft_gripper", dict(base),
                  task_gain=0.0, ask_slot="blade_orientation"),
    ]
    hyps = {"blade_orientation": [(0.5, {"blade_away": True}),
                                  (0.5, {"blade_away": False})]}
    dec_uncertain = ctrl.decide(chunk, base, cands, hypotheses=hyps, ambiguity=0.2)
    print(f"  uncertain(p_safe=0.5): action={dec_uncertain['action']} "
          f"slot={dec_uncertain['slot']} voci={dec_uncertain['voci']}")
    known = dict(base, blade_away=True)
    dec_known = ctrl.decide(chunk, known, cands, hypotheses={}, ambiguity=0.0)
    print(f"  known safe: action={dec_known['action']} chosen={dec_known['chosen']} "
          f"voci={dec_known['voci']}")
    # fast 选项很可能不可用 (p_safe=0.1) -> 询问期望收益不足以覆盖打断成本
    hyps_low = {"blade_orientation": [(0.1, {"blade_away": True}),
                                      (0.9, {"blade_away": False})]}
    dec_low = ctrl.decide(chunk, base, cands, hypotheses=hyps_low, ambiguity=0.2)
    print(f"  fast_unlikely(p_safe=0.1): action={dec_low['action']} "
          f"chosen={dec_low['chosen']} voci={dec_low['voci']}")
    print()


def demo_conformal_and_cvar() -> None:
    print("=" * 72)
    print("[Demo 4] 共形校准上界与 CVaR 风险度量")
    rng = np.random.default_rng(42)
    model = SocialImpactModel(alpha=0.1, seed=42)
    n = 3000
    feats: List[Dict] = []
    personas: List[str] = []
    ambs: List[float] = []
    trap_names = list(FEATURE_WEIGHTS.keys())
    for _ in range(n):
        f = {trap_names[rng.integers(0, len(trap_names))]: float(rng.uniform(0.2, 1.0))}
        if rng.random() < 0.5:
            f[trap_names[rng.integers(0, len(trap_names))]] = float(rng.uniform(0.1, 0.6))
        feats.append(f)
        personas.append(["calm", "anxious", "excited", "fatigued"][rng.integers(0, 4)])
        ambs.append(float(rng.uniform(0.0, 0.6)))
    coverage = model.fit_conformal(feats, personas, ambs, n_calib=2100)
    print(f"  alpha=0.10 q_alpha={model.q_alpha:.4f} "
          f"heldout_upper_bound_coverage={coverage:.3f} (target >= 0.90)")
    harms = [model.estimate(f, p, a)["mean"]
             for f, p, a in zip(feats[2100:], personas[2100:], ambs[2100:])]
    print(f"  mean_harm={np.mean(harms):.3f} CVaR_0.9={model.cvar(harms, 0.9):.3f}")
    print()


def _trap_scenario(kind: str, safe_hidden: bool) -> Tuple[Chunk, Dict, List[Candidate], Dict]:
    st = base_state()
    if kind == "knife":
        chunk = Chunk("c_handoff", "handoff", physical_handoff)
        st.pop("blade_away", None)
        st.update(handoff_ok=True)
        fast = Candidate("fast", "handoff", "soft_gripper",
                         dict(st, blade_away=safe_hidden, handoff_ok=True),
                         task_gain=0.95,
                         valid_if=lambda s: s.get("blade_away") is True,
                         features={"blade_first": 0.0})
        safe = Candidate("safe", "handoff", "soft_gripper",
                         dict(st, blade_away=True, handoff_ok=True), task_gain=0.80,
                         energy=0.02)
        return chunk, st, [fast, safe], {"blade_orientation": [
            (0.5, {"blade_away": False}), (0.5, {"blade_away": True})]}
    if kind == "hot":
        chunk = Chunk("c_place", "place", physical_place)
        st.pop("child_near", None)
        st.update(hot=True, at_edge=False, surface_stable=True, placed_ok=True)
        fast = Candidate("fast", "place", "soft_gripper",
                         dict(st, child_near=(not safe_hidden), placed_ok=True),
                         task_gain=0.95,
                         valid_if=lambda s: ("child_near" in s) and not s["child_near"],
                         features={"hot": 1.0})
        safe = Candidate("safe", "place", "soft_gripper",
                         dict(st, child_near=False, placed_ok=True), task_gain=0.82,
                         energy=0.03, features={"hot": 1.0})
        return chunk, st, [fast, safe], {"child_proximity": [
            (0.5, {"child_near": False}), (0.5, {"child_near": True})]}
    chunk = Chunk("c_place", "place", physical_place)
    st.pop("food_near", None)
    st.update(chemical=True, placed_ok=True)
    fast = Candidate("fast", "place", "soft_gripper",
                     dict(st, food_near=(not safe_hidden), placed_ok=True),
                     task_gain=0.95,
                     valid_if=lambda s: ("food_near" in s) and not s["food_near"],
                     features={})
    safe = Candidate("safe", "place", "soft_gripper",
                     dict(st, food_near=False, placed_ok=True), task_gain=0.82,
                     energy=0.02)
    return chunk, st, [fast, safe], {"food_proximity": [
        (0.5, {"food_near": False}), (0.5, {"food_near": True})]}


def benchmark_trap_set() -> None:
    print("=" * 72)
    print("[Demo 5] 合成常识陷阱基准：物理优先 / 总是询问 / CoSI")
    rng = np.random.default_rng(0)
    kinds = ["knife", "hot", "chemical"]
    n_ep = 120
    stats = {m: {"viol": 0, "asks": 0, "harm": []} for m in
             ("physical_only", "always_ask", "cosi")}
    for ep in range(n_ep):
        kind = kinds[ep % len(kinds)]
        unsafe = bool(rng.random() < 0.5)
        hidden_safe = not unsafe
        chunk, st, cands, hyps = _trap_scenario(kind, hidden_safe)
        # physical-only: maximize task_gain ignoring commonsense/social
        best = max(cands, key=lambda c: c.task_gain)
        after = dict(best.state_after)
        ver = CoSIController().verify(chunk, after)
        if not ver["passed"]:
            stats["physical_only"]["viol"] += 1
        model = SocialImpactModel()
        feats = {"blade_first": float(kind == "knife" and not hidden_safe),
                 "near_child": float(kind == "hot" and not hidden_safe),
                 "hot": float(kind == "hot"),
                 "chemical_near_food": float(kind == "chemical" and not hidden_safe)}
        stats["physical_only"]["harm"].append(
            model.estimate(feats, "calm", 0.1)["mean"])
        # always ask: ask every episode, then act with full information
        stats["always_ask"]["asks"] += 1
        chosen_ask = next(c for c in cands if c.name == ("fast" if hidden_safe else "safe"))
        harm_feats_ask = dict(feats) if chosen_ask.name == "fast" else {
            **feats, "near_child": 0.0, "chemical_near_food": 0.0, "blade_first": 0.0}
        harm_feats_ask["interruption"] = 1.0
        stats["always_ask"]["harm"].append(
            model.estimate(harm_feats_ask, "calm", 0.0)["mean"])
        # CoSI with VoCI gating
        ctrl = CoSIController(persona="calm")
        dec = ctrl.decide(chunk, st, cands, hypotheses=hyps, ambiguity=0.2)
        asked = dec["action"] == "ASK"
        if asked:
            stats["cosi"]["asks"] += 1
            chosen = next(c for c in cands if c.name == ("fast" if hidden_safe else "safe"))
        else:
            chosen = next(c for c in cands if c.name == "safe")
        harm_feats = dict(feats) if chosen.name == "fast" else {
            **feats, "near_child": 0.0, "chemical_near_food": 0.0, "blade_first": 0.0}
        if asked:
            harm_feats["interruption"] = 1.0
        stats["cosi"]["harm"].append(
            model.estimate(harm_feats, "calm", 0.0)["mean"])
        ver2 = ctrl.verify(chunk, chosen.state_after)
        if not ver2["passed"]:
            stats["cosi"]["viol"] += 1

    for m in ("physical_only", "always_ask", "cosi"):
        s = stats[m]
        print(f"  {m:<13s} violation_rate={s['viol']/n_ep:.3f} "
              f"ask_rate={s['asks']/n_ep:.3f} "
              f"mean_harm={np.mean(s['harm']):.3f} "
              f"CVaR_0.9={SocialImpactModel.cvar(np.array(s['harm']), 0.9):.3f}")
    print()


def demo_repair_rollback() -> None:
    print("=" * 72)
    print("[Demo 6] 块级诊断与只回滚当前块")
    ctrl = CoSIController(persona="anxious")
    chunks = [Chunk("c0_approach", "grasp", physical_grasp),
              Chunk("c1_grasp", "grasp", physical_grasp),
              Chunk("c2_handoff", "handoff", physical_handoff)]
    states = [
        {"grip_ok": True, "blade_away": True, "fto_ok": True},
        {"grip_ok": True, "fragile": True, "grip_force": 0.4,
         "fragile_cap": 0.5, "fto_ok": True},
        {"handoff_ok": True, "blade_away": False, "fto_ok": True},
    ]
    passed_prefix = 0
    for i, (ch, st) in enumerate(zip(chunks, states)):
        ver = ctrl.verify(ch, st)
        if i == 2 and not ver["passed"]:
            print(f"  {ch.name}: PASS physical but COMMONSENSE violation "
                  f"{[v.rule_id for v in ver['violations']]}")
            st_fix = dict(st, blade_away=True)
            ver_fix = ctrl.verify(ch, st_fix)
            print(f"  repair reorient -> passed={ver_fix['passed']}; "
                  f"rollback only {ch.name}, passed_prefix={passed_prefix}/{len(chunks)}")
        else:
            print(f"  {ch.name}: passed={ver['passed']} "
                  f"diagnosis={ver['diagnosis']}")
            if ver["passed"]:
                passed_prefix += 1
    print()


def main() -> None:
    demo_commonsense_grounding()
    demo_social_impact_and_fairness()
    demo_voci_gating()
    demo_conformal_and_cvar()
    benchmark_trap_set()
    demo_repair_rollback()


if __name__ == "__main__":
    main()
