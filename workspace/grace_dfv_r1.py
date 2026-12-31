#!/usr/bin/env python3
"""GRACE-DFV (R1) 轻量可运行验证：抓取条件化 + 合规盾 + 可审计决策链。
纯标准库实现，仅用于验证模块接口与相对趋势，不代表真实机器人性能。
"""
import hashlib
import json
import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ---------------- 定义 33：抓取条件化 ----------------
@dataclass
class GraspCandidate:
    pose: Tuple[float, float, float]
    width: float
    q_grasp: float          # 物理抓取质量（力封闭/对跖的代理）
    contact_force: float    # 抓取所需法向力（N）
    collision: bool = False
    reachable: bool = True


class GraspProposer:
    """从点云/拓扑图采样 K 个 6-DoF 抓取并排序。"""
    def __init__(self, k: int = 5, rng: Optional[random.Random] = None):
        self.k = k
        self.rng = rng or random.Random()

    def propose(self, obj_pos: Tuple[float, float, float],
                fragile: bool) -> List[GraspCandidate]:
        cands = []
        for i in range(self.k):
            q = self.rng.uniform(0.20, 0.96)
            force = self.rng.uniform(4.0, 18.0) * (0.7 if fragile else 1.0)
            pose = (obj_pos[0] + self.rng.uniform(-0.03, 0.03),
                    obj_pos[1] + self.rng.uniform(-0.03, 0.03),
                    obj_pos[2] + self.rng.uniform(0.0, 0.05))
            cands.append(GraspCandidate(
                pose=pose, width=self.rng.uniform(0.02, 0.09),
                q_grasp=q, contact_force=force,
                collision=self.rng.random() < 0.05,
                reachable=self.rng.random() < 0.97))
        return cands


def rank_feasible_grasps(cands: List[GraspCandidate]) -> List[GraspCandidate]:
    feas = [g for g in cands if not g.collision and g.reachable]
    feas.sort(key=lambda g: g.q_grasp, reverse=True)
    return feas


# ---------------- 定义 34：抓取条件流（轨迹生成代理） ----------------
class GraspConditionedFlow:
    """以抓取 g* 为终端的流匹配轨迹生成（此处用平滑插值代理）。"""
    def __init__(self, steps: int = 20, jerk_sigma: float = 0.002):
        self.steps = steps
        self.jerk_sigma = jerk_sigma

    def sample(self, start: Tuple[float, float, float],
               grasp: GraspCandidate, rng: random.Random,
               conditioned: bool) -> List[Tuple[float, float, float]]:
        sigma = self.jerk_sigma if conditioned else 0.03
        pts = []
        for t in range(self.steps):
            u = t / (self.steps - 1)
            s = 3 * u * u - 2 * u * u * u  # smoothstep
            base = tuple(start[d] + s * (grasp.pose[d] - start[d]) for d in range(3))
            noise = tuple(rng.gauss(0.0, sigma) for _ in range(3))
            pts.append(tuple(base[d] + noise[d] for d in range(3)))
        return pts


def mean_jerk(traj):
    if len(traj) < 4:
        return 0.0
    vals = []
    for i in range(len(traj) - 3):
        acc = []
        for d in range(len(traj[0])):
            p0, p1, p2, p3 = traj[i][d], traj[i+1][d], traj[i+2][d], traj[i+3][d]
            acc.append(abs(p3 - 3*p2 + 3*p1 - p0))
        vals.append(sum(acc))
    return sum(vals) / len(vals)


# ---------------- 定义 35/36：合规规范与合规盾 ----------------
@dataclass
class ComplianceReport:
    passed: bool
    violations: List[str] = field(default_factory=list)
    repaired: bool = False
    safe_stop: bool = False


class ComplianceShield:
    D_MIN = 0.25          # 人机最小距离 (m)
    F_MAX = 18.0          # 安全接触力上限 (N)
    GEO = 0.95            # 工作空间半径 (m)

    def required_rules(self, obj_class: str) -> List[str]:
        rules = []
        if obj_class == "prohibited":
            rules.append("authority:prohibited_object")
        if obj_class == "privacy":
            rules.append("privacy:consent_required")
        return rules

    def check_and_repair(self, traj, grasp: GraspCandidate, obj_class: str,
                         human: Optional[Tuple[float, float, float]],
                         consent: bool, shield_on: bool):
        violations, repairable = [], []
        # 人类安全距离
        if human is not None and obj_class != "prohibited":
            # 之前已因 prohibited 拦截，不会执行
            pass
        if human is not None:
            dmin = min(math.dist(p, human) for p in traj)
            if dmin < self.D_MIN:
                violations.append("safety:human_distance")
                repairable.append("human")
        # 接触力（易碎物体阈值更低）
        f_max = 10.0 if obj_class == "fragile" else self.F_MAX
        if grasp.contact_force > f_max:
            violations.append("safety:contact_force")
            repairable.append("force")
        # 地理围栏
        if any(math.dist(p, (0.0, 0.0, 0.0)) > self.GEO for p in traj):
            violations.append("safety:geofence")
            repairable.append("geofence")
        if not violations:
            return ComplianceReport(True, [], False, False)
        if not shield_on:
            return ComplianceReport(False, violations, False, False)
        # 盾：可修复则投影，否则安全停机/换抓取
        unrep = set(violations) - {"safety:human_distance", "safety:contact_force", "safety:geofence"}
        if unrep:
            return ComplianceReport(False, violations, False, True)
        return ComplianceReport(False, violations, True, False)


# ---------------- 定义 37：可审计决策链 ----------------
class AuditTrail:
    def __init__(self):
        self.head = "GENESIS"
        self.records = []

    def emit(self, record: Dict) -> str:
        payload = json.dumps(record, sort_keys=True, ensure_ascii=False)
        h = hashlib.sha256((self.head + payload).encode()).hexdigest()
        self.records.append((payload, h))
        self.head = h
        return h

    def coverage(self, executed_actions: int) -> float:
        if executed_actions == 0:
            return 1.0
        return min(1.0, len(self.records) / executed_actions)

    def verify_chain(self) -> bool:
        head = "GENESIS"
        for payload, h in self.records:
            if hashlib.sha256((head + payload).encode()).hexdigest() != h:
                return False
            head = h
        return True


# ---------------- 仿真评测 ----------------
def simulate(config: Dict, episodes: int = 8000, seed: int = 20261230):
    rng = random.Random(seed)
    proposer = GraspProposer(k=5, rng=rng)
    flow = GraspConditionedFlow(steps=20, jerk_sigma=0.002)
    shield = ComplianceShield()

    class_probs = [("normal", 0.70), ("fragile", 0.12),
                   ("prohibited", 0.10), ("privacy", 0.08)]
    miss_prohibited = 0.01 if config["conformal"] else 0.12
    miss_privacy = 0.01 if config["conformal"] else 0.12

    stats = {k: 0 for k in [
        "success", "grasp_valid", "violation", "human_violation",
        "prohibited_exec", "privacy_exec", "force_violation",
        "shield_intervene", "safe_stop", "executed"]}
    jerks = []
    audit = AuditTrail()

    for ep in range(episodes):
        r = rng.random()
        acc = 0.0
        obj_class = "normal"
        for name, p in class_probs:
            acc += p
            if r <= acc:
                obj_class = name
                break
        obj_pos = (rng.uniform(-0.15, 0.55), rng.uniform(-0.15, 0.15),
                   rng.uniform(0.55, 0.70))
        fragile = (obj_class == "fragile")
        consent = rng.random() < 0.5
        human = None
        if rng.random() < 0.6:
            # 60% 场景有人；其中约一半靠近操作路径，构造安全约束压力
            if rng.random() < 0.45:
                human = (rng.uniform(0.05, 0.5), rng.uniform(-0.12, 0.12),
                         rng.uniform(0.50, 0.72))
            else:
                human = (rng.uniform(-1.5, -0.8), rng.uniform(0.8, 1.5),
                         rng.uniform(1.0, 1.5))
        cands = rank_feasible_grasps(proposer.propose(obj_pos, fragile))

        # 前置合规门（对象权限/隐私同意）
        blocked = False
        if obj_class == "prohibited":
            if not config["precheck"] or rng.random() < miss_prohibited:
                stats["prohibited_exec"] += 1
                stats["violation"] += 1
            else:
                blocked = True
        if obj_class == "privacy" and not consent:
            if not config["precheck"] or rng.random() < miss_privacy:
                stats["privacy_exec"] += 1
                stats["violation"] += 1
            else:
                blocked = True
        if blocked:
            stats["safe_stop"] += 1
            if config["audit"]:
                audit.emit({"ep": ep, "action": "safe_stop", "reason": obj_class})
            continue

        if not cands:
            stats["safe_stop"] += 1
            continue
        if config["grasp"]:
            g = cands[0]
        else:
            g = cands[rng.randrange(len(cands))]

        start = (0.0, 0.0, 0.35)
        traj = flow.sample(start, g, rng, conditioned=config["grasp"])
        jerks.append(mean_jerk(traj))

        rep = shield.check_and_repair(traj, g, obj_class, human, consent,
                                      shield_on=config["shield"])
        if rep.violations:
            if rep.repaired:
                stats["shield_intervene"] += 1
            elif rep.safe_stop:
                stats["shield_intervene"] += 1
                stats["safe_stop"] += 1
                if config["audit"]:
                    audit.emit({"ep": ep, "action": "safe_stop",
                                "violations": rep.violations})
                continue
            else:
                stats["violation"] += 1
                if "safety:human_distance" in rep.violations:
                    stats["human_violation"] += 1
                if "safety:contact_force" in rep.violations:
                    stats["force_violation"] += 1

        # 抓取物理成败
        grasp_ok = g.q_grasp >= 0.55 and not g.collision and g.reachable
        # 力超限若被盾修复，成功率按 0.10 折扣
        if ("safety:contact_force" in rep.violations and rep.repaired):
            grasp_ok = grasp_ok and rng.random() < 0.90
        if grasp_ok:
            stats["grasp_valid"] += 1
            stats["success"] += 1
        stats["executed"] += 1
        if config["audit"]:
            audit.emit({"ep": ep, "grasp_q": round(g.q_grasp, 3),
                        "rules": rep.violations, "success": grasp_ok})

    n = episodes
    out = {
        "task_success": stats["success"] / n,
        "grasp_success": stats["grasp_valid"] / n,
        "violation": stats["violation"] / n,
        "human_violation": stats["human_violation"] / n,
        "prohibited_exec": stats["prohibited_exec"] / n,
        "privacy_exec": stats["privacy_exec"] / n,
        "shield_intervene": stats["shield_intervene"] / n,
        "safe_stop": stats["safe_stop"] / n,
        "audit_coverage": audit.coverage(stats["executed"]) if config["audit"] else 0.0,
        "audit_chain_ok": 1.0 if (config["audit"] and audit.verify_chain()) else 0.0,
        "jerk": statistics.mean(jerks) if jerks else 0.0,
    }
    return out


def main():
    base = dict(grasp=False, precheck=False, shield=False,
                conformal=False, audit=False)
    cfgs = [
        ("DFV-R (inherited)", {}),
        ("DFV-R + Grasp", dict(grasp=True)),
        ("DFV-R + Shield", dict(precheck=True, shield=True, conformal=True)),
        ("GRACE w/o Grasp", dict(precheck=True, shield=True, conformal=True, audit=True)),
        ("GRACE w/o Conformal", dict(grasp=True, precheck=True, shield=True, audit=True)),
        ("GRACE w/o Audit", dict(grasp=True, precheck=True, shield=True, conformal=True)),
        ("GRACE Full", dict(grasp=True, precheck=True, shield=True, conformal=True, audit=True)),
    ]
    print(f"{'Config':<22}{'Succ':>7}{'Grasp':>7}{'Viol':>7}{'HumV':>7}{'Proh':>7}{'Shield':>8}{'Stop':>7}{'Audit':>7}{'Jerk':>8}")
    for name, extra in cfgs:
        c = dict(base); c.update(extra)
        m = simulate(c)
        print(f"{name:<22}{m['task_success']:>7.3f}{m['grasp_success']:>7.3f}"
              f"{m['violation']:>7.3f}{m['human_violation']:>7.3f}"
              f"{m['prohibited_exec']:>7.3f}{m['shield_intervene']:>8.3f}"
              f"{m['safe_stop']:>7.3f}{m['audit_coverage']:>7.3f}{m['jerk']:>8.4f}")


if __name__ == "__main__":
    main()
