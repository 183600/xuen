from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Tuple
from math import erf, sqrt
import numpy as np


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))


# ==================== 基础数据结构 ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    success_bonus: float
    speed: float
    royalty: float
    applies_to: Set[str]


@dataclass
class Job:
    job_id: int
    difficulty: float
    fragility: float
    deadline: float
    revenue: float
    penalty_rate: float
    delta: float
    eps_dl: float
    safety_req: float
    allowed_materials: Set[str]
    fragile: bool = False
    delegable: bool = True


@dataclass
class AffectProfile:
    label: str = "calm"

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]


@dataclass
class BusinessModel:
    name: str
    kind: str                 # per_task / outcome / subscription / royalty
    price_mult: float = 1.0
    penalty_mult: float = 1.0
    verify_mult: float = 1.0
    charge_royalty: bool = False
    reserve: float = 0.05
    sla_scale: float = 1.0


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 success_bonus=0.02, speed=1.0, royalty=0.0,
                                 applies_to={"grasp", "handoff", "place", "any"}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 success_bonus=0.05, speed=1.1, royalty=0.0,
                                 applies_to={"grasp", "carry", "place", "any"}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3, False,
                                     success_bonus=0.06, speed=1.2, royalty=0.0,
                                     applies_to={"carry", "place"}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  success_bonus=0.03, speed=0.95, royalty=0.45,
                                  applies_to={"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3, True,
                                   success_bonus=0.04, speed=1.0, royalty=0.50,
                                   applies_to={"carry", "any"}),
        "precise_gripper": Material("precise_gripper", "gripper", 0.7, 0.25, True,
                                    success_bonus=0.09, speed=1.25, royalty=0.35,
                                    applies_to={"grasp", "handoff", "place", "any"}),
    }


def build_business_models() -> Dict[str, BusinessModel]:
    return {
        "per_task": BusinessModel("per_task", "per_task", 1.0, 1.0, 1.0, False, 0.05, 1.0),
        "outcome": BusinessModel("outcome", "outcome", 1.15, 1.0, 1.4, False, 0.05, 0.7),
        "subscription": BusinessModel("subscription", "subscription", 1.0, 0.2, 0.5, False, 0.0, 1.5),
        "per_task_royalty": BusinessModel("per_task_royalty", "royalty", 1.0, 1.0, 1.0, True, 0.05, 1.0),
    }


def generate_jobs(n: int = 300, seed: int = 0) -> List[Job]:
    rng = np.random.default_rng(seed)
    jobs = []
    for i in range(n):
        u = rng.random()
        if u < 0.4:
            d, frag = 0.2, 0.1
        elif u < 0.75:
            d, frag = 0.5, 0.4
        else:
            d, frag = 0.85, 0.8
        deadline = 11.0 * (0.75 + 0.35 * rng.random())
        revenue = 3.0 + 2.5 * d + 1.5 * frag + 1.5 * rng.random()
        allowed = {"soft_gripper", "hard_gripper", "low_impedance",
                   "high_impedance", "precise_gripper", "magnetic_gripper"}
        delegable = bool(rng.random() > 0.25)
        jobs.append(Job(
            job_id=i, difficulty=float(d), fragility=float(frag),
            deadline=float(deadline), revenue=float(revenue),
            penalty_rate=0.9, delta=0.10, eps_dl=0.15, safety_req=0.35,
            allowed_materials=allowed, fragile=bool(frag > 0.5),
            delegable=delegable,
        ))
    return jobs


# ==================== 能力/成本预测与合同核算 ====================

def predict(m: Material, job: Job, latency: float, speed_cap: float):
    p = (0.97 - 0.35 * job.difficulty - 0.08 * job.fragility
         - 0.06 * latency - 0.08 * m.risk + m.success_bonus)
    p = float(np.clip(p, 0.02, 0.995))
    T = (2.0 + 4.0 * job.difficulty + 2.0 * job.fragility) / (m.speed * speed_cap) + latency
    sigma = 0.15 * T
    p_dl = float(np.clip(_norm_cdf((job.deadline - T) / sigma), 0.0, 1.0))
    cost = (1.0 + 1.5 * job.difficulty) * m.energy + 0.2 * job.fragility
    margin = 0.95 - 0.15 * m.risk - 0.10 * job.fragility - 0.05 * job.difficulty
    return p, T, p_dl, cost, margin


def outcome_distribution(model: BusinessModel, job: Job, price: float,
                         cost: float, p: float, p_dl: float):
    """返回 [(net, prob)]，显式包含成功/超时/失败三类结果。"""
    price = price * model.price_mult
    penalty = job.penalty_rate * model.penalty_mult * job.revenue
    verify = model.verify_mult * (0.15 + 0.25 * job.difficulty)
    total_cost = cost * (1.0 + 0.1 * job.difficulty) + verify
    p_sla = p * p_dl
    p_late = p * (1.0 - p_dl)
    p_fail = 1.0 - p
    if model.kind == "outcome":
        out = [
            (price - total_cost, p_sla),
            (price - total_cost - penalty, p_late),
            (-total_cost - penalty, p_fail),
        ]
    elif model.kind == "subscription":
        pen = penalty * 0.4
        out = [
            (price - total_cost, p_sla),
            (price - total_cost - pen, p_late),
            (price - total_cost - pen, p_fail),
        ]
    else:
        out = [
            (price - total_cost, p_sla),
            (price - total_cost - penalty, p_late),
            (price - total_cost - penalty, p_fail),
        ]
    return [(v, float(pr)) for v, pr in out if pr > 0.0]


def expected_utility(dist) -> float:
    return float(sum(v * pr for v, pr in dist))


def lower_cvar(dist, alpha: float = 0.1) -> float:
    pairs = sorted(dist, key=lambda x: x[0])
    remaining = alpha
    total = 0.0
    for val, pr in pairs:
        take = min(remaining, pr)
        total += take * val
        remaining -= take
        if remaining <= 1e-12:
            break
    if remaining > 0:
        total += remaining * pairs[-1][0]
    return float(total / alpha)


# ==================== 代理：合同筛选 + 选材 + 问询 + 分包 ====================

SUBCONTRACTORS = [
    {"name": "specialist_arm", "price_frac": 0.55, "p": 0.95, "p_dl": 0.92},
    {"name": "remote_human", "price_frac": 0.80, "p": 0.99, "p_dl": 0.85},
    {"name": "cheap_agent", "price_frac": 0.30, "p": 0.70, "p_dl": 0.80},
]


class EconAgent:
    def __init__(self, materials: Dict[str, Material], model: BusinessModel,
                 latency: float = 0.05, affect: AffectProfile = AffectProfile(),
                 reputation: float = 0.5, seed: int = 0,
                 allow_delegation: bool = True, allow_ask: bool = True,
                 use_cvar: bool = True, ignore_contract: bool = False,
                 enforce_fto: bool = True, cvar_frac: float = 0.40):
        self.materials = materials
        self.model = model
        self.latency = latency
        self.affect = affect
        self.reputation = reputation
        self.rng = np.random.default_rng(seed)
        self.allow_delegation = allow_delegation
        self.allow_ask = allow_ask
        self.use_cvar = use_cvar
        self.ignore_contract = ignore_contract
        self.enforce_fto = enforce_fto
        self.cvar_frac = cvar_frac
        self.stats = {"accepted": 0, "rejected": 0, "delegated": 0,
                      "asked": 0, "sla_pass": 0, "expected_utility": 0.0,
                      "realized_utility": 0.0, "revenue": 0.0, "cost": 0.0,
                      "materials": {}}

    def _price_factor(self) -> float:
        return 0.85 + 0.30 * self.reputation

    def _local_options(self, job: Job, ask: bool = False):
        opts = []
        for m in self.materials.values():
            if m.name not in job.allowed_materials:
                continue
            if self.enforce_fto and not m.fto:
                continue
            p, T, p_dl, cost, margin = predict(m, job, self.latency,
                                               self.affect.speed_cap)
            if ask:
                p = min(0.995, p + 0.18)
                margin = min(1.0, margin + 0.05)
            margin_req = job.safety_req + self.affect.margin_boost
            feasible = (p >= 1.0 - job.delta * self.model.sla_scale
                        and p_dl >= 1.0 - job.eps_dl * self.model.sla_scale
                        and margin >= margin_req)
            if self.ignore_contract:
                feasible = True
            price = job.revenue * self._price_factor()
            if self.model.charge_royalty:
                cost = cost + m.royalty
            if ask:
                cost = cost + 0.15
            dist = outcome_distribution(self.model, job, price, cost, p, p_dl)
            eu = expected_utility(dist)
            opts.append({"kind": "local", "material": m.name, "eu": eu,
                         "dist": dist, "feasible": feasible,
                         "cvar": lower_cvar(dist), "p": p, "p_dl": p_dl})
        return opts

    def _delegation_options(self, job: Job):
        if not self.allow_delegation or not job.delegable:
            return []
        opts = []
        price = job.revenue * self._price_factor()
        for sub in SUBCONTRACTORS:
            cost = sub["price_frac"] * job.revenue
            p, p_dl = sub["p"], sub["p_dl"]
            feasible = (p >= 1.0 - job.delta * self.model.sla_scale
                        and p_dl >= 1.0 - job.eps_dl * self.model.sla_scale)
            if self.ignore_contract:
                feasible = True
            dist = outcome_distribution(self.model, job, price, cost, p, p_dl)
            eu = expected_utility(dist)
            opts.append({"kind": "delegate", "material": sub["name"], "eu": eu,
                         "dist": dist, "feasible": feasible,
                         "cvar": lower_cvar(dist), "p": p, "p_dl": p_dl})
        return opts

    def _admissible(self, job: Job, opt) -> bool:
        if not opt["feasible"]:
            return False
        if opt["eu"] < self.model.reserve:
            return False
        if self.use_cvar:
            cvar_limit = self.cvar_frac * job.revenue
            if opt["cvar"] < -cvar_limit:
                return False
        return True

    def decide(self, job: Job):
        options = []
        local = self._local_options(job)
        options.extend(local)
        local_feasible = any(o["feasible"] for o in local)
        if self.allow_ask and (job.fragile or not local_feasible):
            asked = self._local_options(job, ask=True)
            for o in asked:
                o["asked"] = True
            options.extend(asked)
        options.extend(self._delegation_options(job))
        admissible = [o for o in options if self._admissible(job, o)]
        if not admissible:
            return None
        best = max(admissible, key=lambda o: o["eu"])
        if best.get("asked"):
            self.stats["asked"] += 1
        return best

    def execute(self, job: Job) -> Tuple[bool, float, float]:
        choice = self.decide(job)
        if choice is None:
            self.stats["rejected"] += 1
            return False, 0.0, 0.0
        self.stats["accepted"] += 1
        if choice["kind"] == "delegate":
            self.stats["delegated"] += 1
        else:
            self.stats["materials"][choice["material"]] = (
                self.stats["materials"].get(choice["material"], 0) + 1)
        p, p_dl = choice["p"], choice["p_dl"]
        success = bool(self.rng.random() < p)
        on_time = bool(self.rng.random() < p_dl)
        sla_pass = success and on_time
        if sla_pass:
            self.stats["sla_pass"] += 1
        self.stats["expected_utility"] += choice["eu"]
        net = self._realized_net(job, choice, success, on_time)
        self.stats["realized_utility"] += net
        self.reputation = float(np.clip(
            self.reputation + 0.05 * ((1.0 if sla_pass else 0.0) - 0.85), 0.0, 1.0))
        return True, choice["eu"], net

    def _realized_net(self, job: Job, choice, success: bool, on_time: bool) -> float:
        dist = choice["dist"]
        # 从分布中按概率映射到实际分支，便于报告真实净效用
        price = job.revenue * self._price_factor() * self.model.price_mult
        if choice["kind"] == "delegate":
            cost = next(s["price_frac"] * job.revenue for s in SUBCONTRACTORS
                        if s["name"] == choice["material"])
        else:
            m = self.materials[choice["material"]]
            _, _, _, cost, _ = predict(m, job, self.latency, self.affect.speed_cap)
            if self.model.charge_royalty:
                cost += m.royalty
            if choice.get("asked"):
                cost += 0.15
        penalty = self.model.penalty_mult * job.penalty_rate * job.revenue
        if self.model.kind == "subscription":
            penalty *= 0.4
        verify = self.model.verify_mult * (0.15 + 0.25 * job.difficulty)
        total_cost = cost * (1.0 + 0.1 * job.difficulty) + verify
        if self.model.kind == "outcome":
            rev = price if success else 0.0
        else:
            rev = price
        return float(rev - total_cost - (0.0 if (success and on_time) else penalty))


def run_simulation(model: BusinessModel, jobs: List[Job], latency: float = 0.05,
                   affect: AffectProfile = AffectProfile(), seed: int = 0,
                   **agent_kwargs) -> Dict[str, object]:
    agent = EconAgent(build_materials(), model, latency=latency, affect=affect,
                      seed=seed, **agent_kwargs)
    for job in jobs:
        agent.execute(job)
    s = agent.stats
    accepted = max(1, s["accepted"])
    sla_rate = s["sla_pass"] / accepted if s["accepted"] else 0.0
    return {
        "model": model.name,
        "accepted": s["accepted"],
        "rejected": s["rejected"],
        "delegated": s["delegated"],
        "asked": s["asked"],
        "sla_pass_rate": round(sla_rate, 3),
        "expected_utility": round(s["expected_utility"], 2),
        "realized_utility": round(s["realized_utility"], 2),
        "final_reputation": round(agent.reputation, 3),
        "materials": dict(s["materials"]),
    }


# ==================== 定价菜单：激励相容检查 ====================

def pricing_menu_ic_check() -> Dict[str, float]:
    """两类型（高能力 k_H=0.6 / 低能力 k_L=1.2）的合同菜单。
    成本 c_θ(q)=k_θ·q，q 为 SLA 严格度；验证说真话是占优策略。"""
    k_H, k_L = 0.6, 1.2
    menu = {"low": (0.2, 0.50), "high": (0.8, 1.04)}  # (q, p)
    def u(theta_k, q, p):
        return p - theta_k * q
    u_L_low = u(k_L, *menu["low"])
    u_L_high = u(k_L, *menu["high"])
    u_H_low = u(k_H, *menu["low"])
    u_H_high = u(k_H, *menu["high"])
    ic_low = u_L_low >= u_L_high
    ic_high = u_H_high >= u_H_low
    revenue_menu = menu["low"][1] + menu["high"][1]
    revenue_pool_low = 2 * menu["low"][1]
    return {
        "u_L_low": round(u_L_low, 3), "u_L_high": round(u_L_high, 3),
        "u_H_low": round(u_H_low, 3), "u_H_high": round(u_H_high, 3),
        "ic_low": float(ic_low), "ic_high": float(ic_high),
        "revenue_menu": round(revenue_menu, 3),
        "revenue_pool_low": round(revenue_pool_low, 3),
    }


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 四种商业模式：合同筛选 + 选材 + 问询 + 分包")
    jobs = generate_jobs(300, seed=7)
    models = build_business_models()
    for name, model in models.items():
        res = run_simulation(model, jobs, latency=0.05, seed=7)
        print(f"  {name:18s} accept={res['accepted']:3d} reject={res['rejected']:3d} "
              f"deleg={res['delegated']:3d} ask={res['asked']:3d} "
              f"sla={res['sla_pass_rate']:.3f} EU={res['expected_utility']:8.2f} "
              f"RU={res['realized_utility']:8.2f} rep={res['final_reputation']:.3f}")
        print(f"        materials={res['materials']}")
    print()

    print("=" * 72)
    print("[Demo 2] 消融：合同层 / CVaR / FTO / 分包 / 问询")
    base_model = build_business_models()["per_task"]
    ablations = [
        ("full", {}),
        ("no_contract", {"ignore_contract": True, "use_cvar": False}),
        ("no_cvar", {"use_cvar": False}),
        ("no_delegation", {"allow_delegation": False}),
        ("no_ask", {"allow_ask": False}),
        ("no_fto", {"enforce_fto": False}),
    ]
    for name, kw in ablations:
        res = run_simulation(base_model, jobs, latency=0.05, seed=7, **kw)
        print(f"  {name:14s} accept={res['accepted']:3d} sla={res['sla_pass_rate']:.3f} "
              f"EU={res['expected_utility']:8.2f} RU={res['realized_utility']:8.2f} "
              f"deleg={res['delegated']:3d} ask={res['asked']:3d} "
              f"mats={res['materials']}")
    print()

    print("=" * 72)
    print("[Demo 3] 延迟/人像条件下的合同层响应（per_task）")
    for lat, aff in [(0.02, "calm"), (0.8, "calm"), (0.8, "anxious")]:
        res = run_simulation(base_model, jobs, latency=lat,
                             affect=AffectProfile(aff), seed=7)
        print(f"  latency={lat:.2f} affect={aff:7s} accept={res['accepted']:3d} "
              f"sla={res['sla_pass_rate']:.3f} EU={res['expected_utility']:8.2f} "
              f"deleg={res['delegated']:3d} ask={res['asked']:3d}")
    print()

    print("=" * 72)
    print("[Demo 4] 定价菜单的激励相容检查")
    ic = pricing_menu_ic_check()
    print(f"  低能力: 选低严格度 u={ic['u_L_low']} vs 冒充高严格度 u={ic['u_L_high']} -> IC={bool(ic['ic_low'])}")
    print(f"  高能力: 选高严格度 u={ic['u_H_high']} vs 冒充低严格度 u={ic['u_H_low']} -> IC={bool(ic['ic_high'])}")
    print(f"  菜单收入={ic['revenue_menu']} vs 仅低价池收入={ic['revenue_pool_low']}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
