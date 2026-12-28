from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Optional, Tuple
import numpy as np


# ================= 用户画像层 =================
@dataclass
class Persona:
    risk_aversion: float = 0.5
    speed_pref: float = 0.5
    force_sensitivity: float = 0.5
    explanation_need: float = 0.5
    skill: float = 0.5

    def as_array(self) -> np.ndarray:
        return np.array([
            self.risk_aversion, self.speed_pref,
            self.force_sensitivity, self.explanation_need, self.skill,
        ])


class PersonaTracker:
    """用一个 Beta 后验近似五个画像维度，支持在线反馈更新。"""

    def __init__(self, prior: Optional[Persona] = None):
        p = prior or Persona()
        x = np.clip(p.as_array(), 0.05, 0.95)
        self.alpha = 2.0 * x + 1.0
        self.beta = 2.0 * (1.0 - x) + 1.0

    def update(self, feedback: np.ndarray, weight: float = 1.0) -> None:
        f = np.clip(np.asarray(feedback, dtype=float), 0.0, 1.0)
        self.alpha += weight * f
        self.beta += weight * (1.0 - f)

    def estimate(self) -> Persona:
        mean = self.alpha / (self.alpha + self.beta)
        return Persona(*mean.tolist())

    def uncertainty(self) -> float:
        total = self.alpha + self.beta
        var = self.alpha * self.beta / ((total ** 2) * (total + 1.0))
        return float(np.mean(np.sqrt(var)))


@dataclass
class RewardWeights:
    w_task: float
    w_smooth: float
    w_energy: float
    w_safe: float
    d_safe: float
    force_limit: float
    explanation_level: int


def personalize(p: Persona) -> RewardWeights:
    """画像到奖励权重、安全边际、力度上限、解释粒度的可解释映射。"""
    return RewardWeights(
        w_task=1.0,
        w_smooth=0.03 + 0.12 * p.risk_aversion + 0.04 * p.skill,
        w_energy=0.02 + 0.10 * p.force_sensitivity,
        w_safe=1.0 + 6.0 * p.risk_aversion,
        d_safe=0.15 + 0.12 * p.risk_aversion,
        force_limit=float(np.clip(0.30 + 0.60 * (1.0 - p.force_sensitivity), 0.1, 1.0)),
        explanation_level=int(round(1 + 4 * p.explanation_need)),
    )


# ================= 专利布局层 =================
@dataclass(frozen=True)
class PrimitiveVariant:
    name: str
    primitive: str
    elements: frozenset
    quality: float
    explanation: str


@dataclass(frozen=True)
class PatentClaim:
    claim_id: str
    elements: frozenset
    status: str  # "blocked" | "open"


class PatentLandscape:
    """专利布局图：权利要求要素集合 + 原语变体要素签名 + 规避映射。"""

    def __init__(self) -> None:
        self.claims = [
            PatentClaim("P1", frozenset({"llm_to_joint", "cubic_spline"}), "blocked"),
            PatentClaim("P2", frozenset({"reward_projection", "weighted_sum"}), "open"),
            PatentClaim("P3", frozenset({"avoid", "arc_trajectory"}), "blocked"),
            PatentClaim("P4", frozenset({"grasp", "constant_force_hold"}), "blocked"),
            PatentClaim("P5", frozenset({"multi_agent", "leader_follower"}), "blocked"),
        ]
        self.variants: Dict[str, PrimitiveVariant] = {
            "cubic": PrimitiveVariant("cubic", "reach", frozenset({"llm_to_joint", "cubic_spline"}), 1.00, "三次样条插值"),
            "quintic": PrimitiveVariant("quintic", "reach", frozenset({"llm_to_joint", "quintic_min_jerk"}), 0.95, "五次最小加加速度插值（规避设计）"),
            "arc": PrimitiveVariant("arc", "avoid", frozenset({"llm_to_joint", "avoid", "arc_trajectory"}), 1.00, "圆弧绕行"),
            "potential": PrimitiveVariant("potential", "avoid", frozenset({"llm_to_joint", "avoid", "repulsive_potential"}), 0.94, "势场绕行（规避设计）"),
            "constant": PrimitiveVariant("constant", "grasp", frozenset({"llm_to_joint", "grasp", "constant_force_hold"}), 1.00, "恒定力度保持"),
            "ramped": PrimitiveVariant("ramped", "grasp", frozenset({"llm_to_joint", "grasp", "ramped_force_hold"}), 0.95, "斜坡力度保持（规避设计）"),
            "leader": PrimitiveVariant("leader", "collaborate", frozenset({"multi_agent", "leader_follower"}), 1.00, "主从协调"),
            "priority": PrimitiveVariant("priority", "collaborate", frozenset({"multi_agent", "priority_time_scaling"}), 0.94, "优先级时标协调（规避设计）"),
        }
        self.default_variant = {
            "reach": "cubic", "avoid": "arc", "grasp": "constant", "collaborate": "leader",
        }
        self.design_around = {
            "cubic": "quintic", "arc": "potential",
            "constant": "ramped", "leader": "priority",
        }

    def is_claimed(self, v: PrimitiveVariant) -> bool:
        return any(c.status == "blocked" and c.elements <= v.elements for c in self.claims)

    def fto(self, v: PrimitiveVariant) -> bool:
        return not self.is_claimed(v)

    def select_admissible(self, primitive: str) -> Tuple[PrimitiveVariant, str]:
        v = self.variants[self.default_variant[primitive]]
        if self.fto(v):
            return v, "原语可直接使用"
        alt = self.variants[self.design_around[v.name]]
        if self.fto(alt):
            return alt, f"绕开 {v.name} 的权利要求，采用 {alt.name}"
        return v, "无可用规避方案，需人工法务复核"

    def white_space(self) -> set:
        covered = set().union(*(c.elements for c in self.claims))
        return {"persona_conditioned_reward", "persona_safe_margin",
                "fto_aware_selection", "claim_tree_evidence"} - covered


# ================= 合成评测 =================
def ideal_persona(kind: str) -> Persona:
    if kind == "novice":
        return Persona(0.85, 0.25, 0.75, 0.85, 0.25)
    if kind == "expert":
        return Persona(0.25, 0.85, 0.35, 0.25, 0.90)
    return Persona(0.55, 0.60, 0.65, 0.50, 0.65)  # operator / factory


def run_method(method: Dict[str, bool], n_tasks_per_persona: int = 20, seed: int = 7) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    landscape = PatentLandscape()
    neutral = Persona()
    ops = ["reach", "avoid", "grasp", "collaborate"]
    records = []
    for kind in ("novice", "expert", "operator"):
        ideal = ideal_persona(kind)
        # 历史反馈：围绕真实偏好加噪，模拟 6 次交互
        tracker = PersonaTracker()
        for _ in range(6):
            fb = np.clip(ideal.as_array() + rng.normal(0, 0.16, size=5), 0.0, 1.0)
            tracker.update(fb)
        est = tracker.estimate() if method["persona"] else neutral
        w = personalize(est)
        align = float(np.clip(1.0 - np.mean(np.abs(est.as_array() - ideal.as_array())) / 0.6, 0.0, 1.0))
        req_margin = 0.15 + 0.12 * ideal.risk_aversion
        for t in range(n_tasks_per_persona):
            op = ops[t % len(ops)]
            if method["patent"]:
                variant, _ = landscape.select_admissible(op)
            else:
                variant = landscape.variants[landscape.default_variant[op]]
            fto_ok = 1.0 if landscape.fto(variant) else 0.0
            obstacle_dist = rng.uniform(0.12, 0.55)
            margin_ok = w.d_safe >= req_margin - 0.03
            constraint_ok = margin_ok and (obstacle_dist >= req_margin or rng.random() < 0.65)
            succ_prob = 0.20 + 0.35 * align + 0.20 * variant.quality + 0.20 * float(constraint_ok)
            # 非专利感知方法使用受保护原语时，不因侵权获得额外成功率加成
            success = rng.random() < np.clip(succ_prob, 0.0, 0.98)
            if method["persona"]:
                exp_ok = rng.random() < 0.85
            else:
                exp_ok = rng.random() < 0.45
            base_ms = 10.0
            extra = 0.0
            extra += 1.2 if method["persona"] else 0.0
            extra += 1.8 if method["patent"] else 0.0
            records.append({
                "success": float(success),
                "constraint": float(constraint_ok),
                "alignment": align,
                "fto": fto_ok,
                "explanation": float(exp_ok),
                "latency": base_ms + extra,
            })
    keys = ["success", "constraint", "alignment", "fto", "explanation", "latency"]
    out = {k: float(np.mean([r[k] for r in records])) for k in keys}
    out["white_space_coverage"] = float(len(landscape.white_space()) / 4.0) if method["patent"] else 0.0
    return out


if __name__ == "__main__":
    methods = {
        "B0 LLM-EMBC 2.0": {"persona": False, "patent": False},
        "M1 +Persona": {"persona": True, "patent": False},
        "M2 +Patent": {"persona": False, "patent": True},
        "M3 Ours": {"persona": True, "patent": True},
    }
    print(f"{'方法':<18}{'成功率':>8}{'约束满足':>9}{'偏好对齐':>9}{'FTO合规':>9}{'解释满意':>9}{'延迟ms':>8}{'空白覆盖':>9}")
    for name, cfg in methods.items():
        r = run_method(cfg)
        print(f"{name:<18}{r['success']:>8.3f}{r['constraint']:>9.3f}{r['alignment']:>9.3f}"
              f"{r['fto']:>9.3f}{r['explanation']:>9.3f}{r['latency']:>8.1f}{r['white_space_coverage']:>9.3f}")

    # 打印专利空白区与规避映射
    print("\nwhite_space =", sorted(PatentLandscape().white_space()))
    for op in ("reach", "avoid", "grasp", "collaborate"):
        v, note = PatentLandscape().select_admissible(op)
        print(f"{op:>11} -> {v.name:<9} q={v.quality:.2f} | {note}")
