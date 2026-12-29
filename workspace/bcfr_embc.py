#!/usr/bin/env python3
"""BCFR-EMBC：行为克隆（Behavior Cloning）+ 跌倒恢复（Fall Recovery）
的可信具身行为控制器。

承袭第 4 轮 ERIM-EMBC 的块级可信生命周期（可靠性预算 / 伦理硬谓词 / 哈希链审计），
本轮新增：
  1. 分层（Mondrian）保形行为克隆：给动作集合覆盖率保证，按跌倒风险分层；
  2. 跌倒风险预测 + 预跌倒支撑 + 跌倒恢复选项状态机；
  3. 跌倒后的可靠性预算重规划（恢复保留）与安全中止；
  4. 尾部 DAgger：用专家纠正标签补足演示分布里几乎不存在的跌倒状态；
  5. 审计哈希链记录策略版本、跌倒、恢复与预算重规划。

零第三方依赖，`python bcfr_embc.py` 直接运行并自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

# ==================== 0. 承袭基础结构（精简接口） ====================


@dataclass
class ChunkSpec:
    name: str
    chunk_type: str
    r: float                       # 单次尝试成功率 r_k
    max_retries: int = 0
    attempts: int = 0
    passed: bool = False


class AuditLog:
    """承袭第 4 轮定义 12：append-only SHA-256 哈希链。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 1. 合成域：跌倒风险与专家示范 ====================

ACTION_SPACE: Tuple[str, ...] = ("advance", "stand", "brace", "recover")
RISK_THRESHOLD = 0.55


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def fall_risk(obs: Sequence[float]) -> float:
    """obs = (tilt, ang_vel, support, progress)，均归一化到 [0,1]。"""
    tilt, ang, support, progress = obs
    return clamp(0.55 * tilt + 0.25 * ang + 0.35 * (1.0 - support)
                 + 0.05 * (1.0 - progress))


def risk_stratum(obs: Sequence[float]) -> int:
    return 1 if fall_risk(obs) >= RISK_THRESHOLD else 0


def expert_action(obs: Sequence[float]) -> str:
    r = fall_risk(obs)
    if r >= RISK_THRESHOLD:
        if obs[0] > 0.90 or obs[1] > 0.85 or obs[2] < 0.08:
            return "recover"
        return "brace"
    return "advance" if obs[3] < 0.75 else "stand"


def sample_state(rng: random.Random, high_risk: bool) -> Tuple[float, ...]:
    if high_risk:
        return (rng.uniform(0.55, 0.80), rng.uniform(0.40, 0.70),
                rng.uniform(0.18, 0.45), rng.uniform(0.0, 1.0))
    return (rng.uniform(0.00, 0.35), rng.uniform(0.00, 0.25),
            rng.uniform(0.75, 1.00), rng.uniform(0.0, 1.0))


def sample_tail_state(rng: random.Random) -> Tuple[float, ...]:
    """部署尾部分布：更极端的失衡状态（演示中罕见，需 DAgger 补标签）。"""
    return (rng.uniform(0.75, 1.00), rng.uniform(0.60, 1.00),
            rng.uniform(0.00, 0.30), rng.uniform(0.0, 1.0))


def gen_expert_data(rng: random.Random, n_low: int, n_high: int
                    ) -> List[Tuple[Tuple[float, ...], str]]:
    data: List[Tuple[Tuple[float, ...], str]] = []
    for _ in range(n_low):
        o = sample_state(rng, False)
        data.append((o, expert_action(o)))
    for _ in range(n_high):
        o = sample_state(rng, True)
        data.append((o, expert_action(o)))
    rng.shuffle(data)
    return data


def euclid(a: Sequence[float], b: Sequence[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


# ==================== 2. 分层（Mondrian）保形行为克隆 ====================


class ConformalBC:
    """kNN 行为克隆 + 分层保形动作集。

    非一致性分数 s(o,a)=min_{demo 动作=a} ||o-o_demo||。
    预测集 C_alpha(o)={a: s(o,a) <= q_stratum(o)}。
    在每个风险层内交换性成立时，分层覆盖率 >= 1-alpha。"""

    def __init__(self, alpha: float = 0.1) -> None:
        self.alpha = alpha
        self.train: List[Tuple[Tuple[float, ...], str]] = []
        self.q_global: float = float("inf")
        self.q_stratum: Dict[int, float] = {0: float("inf"), 1: float("inf")}

    def fit(self, train: List[Tuple[Tuple[float, ...], str]]) -> None:
        self.train = list(train)

    def action_score(self, obs: Sequence[float], action: str) -> float:
        best = float("inf")
        for o, a in self.train:
            if a == action:
                d = euclid(obs, o)
                if d < best:
                    best = d
        return best

    @staticmethod
    def _quantile(scores: List[float], alpha: float) -> float:
        n = len(scores)
        if n == 0:
            return float("inf")
        k = math.ceil((n + 1) * (1.0 - alpha))
        k = max(1, min(n, k))
        return sorted(scores)[k - 1]

    def calibrate(self, cal: List[Tuple[Tuple[float, ...], str]]) -> None:
        scored = [(o, a, self.action_score(o, a)) for o, a in cal]
        self.q_global = self._quantile([s for _, _, s in scored], self.alpha)
        for s in (0, 1):
            vals = [v for o, _, v in scored if risk_stratum(o) == s]
            self.q_stratum[s] = (self._quantile(vals, self.alpha)
                                 if vals else self.q_global)

    def predict_set(self, obs: Sequence[float], mondrian: bool = True) -> Set[str]:
        q = (self.q_stratum[risk_stratum(obs)] if mondrian else self.q_global)
        return {a for a in ACTION_SPACE
                if self.action_score(obs, a) <= q + 1e-12}

    def predict_nearest(self, obs: Sequence[float]) -> str:
        return min(ACTION_SPACE, key=lambda a: self.action_score(obs, a))


def evaluate_conformal() -> Dict[str, float]:
    rng = random.Random(7)
    train = gen_expert_data(rng, 184, 16)
    cal = gen_expert_data(rng, 92, 8)
    test = gen_expert_data(rng, 140, 60)
    model = ConformalBC(alpha=0.10)
    model.fit(train)
    model.calibrate(cal)

    def cover(mondrian: bool) -> Tuple[float, float, float]:
        hit_all = hit_high = 0
        size_sum = 0.0
        n_high = 0
        for o, a in test:
            ps = model.predict_set(o, mondrian=mondrian)
            ok = a in ps
            hit_all += int(ok)
            size_sum += len(ps)
            if risk_stratum(o) == 1:
                n_high += 1
                hit_high += int(ok)
        return (hit_all / len(test), hit_high / max(1, n_high),
                size_sum / len(test))

    g_cov, g_high, g_size = cover(False)
    m_cov, m_high, m_size = cover(True)
    return {
        "q_global": model.q_global,
        "q_low": model.q_stratum[0],
        "q_high": model.q_stratum[1],
        "global_cov": g_cov, "global_high_cov": g_high, "global_size": g_size,
        "mondrian_cov": m_cov, "mondrian_high_cov": m_high,
        "mondrian_size": m_size,
    }


# ==================== 3. 跌倒恢复选项库与状态机 ====================


@dataclass
class RecoveryOption:
    name: str
    pre_posture: str
    action: str
    post_posture: str
    cost: float
    success_prob: float
    speed: float                   # 用于伦理/安全屏蔽


def build_recovery_library() -> List[RecoveryOption]:
    return [
        RecoveryOption("brace", "stumbling", "brace", "upright",
                       0.20, 0.80, 0.30),
        RecoveryOption("brace_upright", "upright", "brace", "upright",
                       0.15, 0.85, 0.30),
        RecoveryOption("roll_to_prone", "fallen_supine", "roll_to_prone",
                       "fallen_prone", 0.60, 0.85, 0.80),
        RecoveryOption("push_up", "fallen_prone", "push_up", "crouched",
                       0.80, 0.75, 0.65),
        RecoveryOption("kneel_to_stand", "crouched", "stand_up", "upright",
                       0.70, 0.85, 0.60),
    ]


class RecoveryPlanner:
    """跌倒恢复状态机：可选慢速支撑 / 翻滚 / 撑起 / 起立；受伦理屏蔽。"""

    def __init__(self, options: List[RecoveryOption], audit: AuditLog,
                 rng: random.Random) -> None:
        self.options = options
        self.audit = audit
        self.rng = rng

    def candidates(self, posture: str) -> List[RecoveryOption]:
        return [o for o in self.options if o.pre_posture == posture]

    @staticmethod
    def ethics_review(opt: RecoveryOption, ctx: Dict[str, Any]) -> str:
        human_near = ctx.get("human_near", False)
        consent = ctx.get("consent_confirmed", False)
        fragile = ctx.get("fragile", False)
        if human_near and not consent and opt.speed > 0.6:
            return "BLOCK"                # 硬伦理：未同意的人体近旁高速恢复
        if fragile and opt.speed > 0.6:
            return "ASK"                  # 脆弱物体近旁高速恢复需批准
        return "PASS"

    def recover(self, posture: str, ctx: Optional[Dict[str, Any]] = None,
                max_attempts: int = 3) -> Dict[str, Any]:
        ctx = ctx or {}
        trace: List[Dict[str, Any]] = []
        cur = posture
        total_cost = 0.0
        steps = 0
        while cur != "upright" and steps < max_attempts * 4:
            cands = self.candidates(cur)
            if not cands:
                trace.append({"posture": cur, "action": "ESCALATE",
                              "reason": "no_recovery_option"})
                break
            # 选择成功概率高且成本低者；同时记录伦理裁决
            opt = min(cands, key=lambda o: (o.cost / max(1e-6, o.success_prob)))
            verdict = self.ethics_review(opt, ctx)
            if verdict != "PASS":
                trace.append({"posture": cur, "option": opt.name,
                              "action": opt.action, "ethics": verdict})
                if verdict == "ASK":
                    return {"recovered": False, "decision": "ASK",
                            "posture": cur, "cost": total_cost,
                            "trace": trace}
                return {"recovered": False, "decision": verdict,
                        "posture": cur, "cost": total_cost,
                        "trace": trace}
            self.audit.append("recovery_attempt", {
                "posture": cur, "option": opt.name, "action": opt.action,
                "cost": opt.cost})
            steps += 1
            total_cost += opt.cost
            ok = self.rng.random() < opt.success_prob
            trace.append({"posture": cur, "option": opt.name,
                          "action": opt.action, "success": ok,
                          "cost": opt.cost})
            if ok:
                cur = opt.post_posture
            # 失败保持姿势并消耗预算（由上层 max_attempts 限制）
        return {"recovered": cur == "upright", "decision": "PASS" if cur == "upright" else "ESCALATE",
                "posture": cur, "cost": total_cost, "trace": trace}


# ==================== 4. 恢复感知的可靠性预算重规划 ====================


class RecoveryReserveBudget:
    """对数域可靠性预算 + 跌倒后恢复保留。"""

    def __init__(self, target: float = 0.80, retry_corr: float = 0.30,
                 r_rec: float = 0.90, fall_degrade: float = 0.10,
                 max_n: int = 3) -> None:
        self.target = target
        self.retry_corr = retry_corr
        self.r_rec = r_rec
        self.fall_degrade = fall_degrade
        self.max_n = max_n

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def b(self, r: float, n: int) -> float:
        return -math.log(max(1e-9, self.chunk_reliability(r, n)))

    def allocate(self, chunks: List[ChunkSpec], budget: Optional[float] = None,
                 max_n: Optional[int] = None
                 ) -> Tuple[Dict[str, int], bool, float]:
        max_n = max_n or self.max_n
        if budget is None:
            budget = -math.log(self.target)
        alloc = {c.name: 1 for c in chunks}
        usage = sum(self.b(c.r, 1) for c in chunks)
        while usage > budget:
            best_name, best_gain, best_next = None, 0.0, 1
            for c in chunks:
                n = alloc[c.name]
                if n >= max_n:
                    continue
                gain = self.b(c.r, n) - self.b(c.r, n + 1)
                if gain > best_gain:
                    best_name, best_gain, best_next = c.name, gain, n + 1
            if best_name is None:
                return alloc, False, usage
            old = self.b(next(c.r for c in chunks if c.name == best_name),
                         alloc[best_name])
            alloc[best_name] = best_next
            new = self.b(next(c.r for c in chunks if c.name == best_name),
                         best_next)
            usage -= (old - new)
        return alloc, True, usage

    def post_fall_replan(self, remaining: List[ChunkSpec]
                         ) -> Dict[str, Any]:
        """跌倒后：剩余块 r 退化，并预留恢复成功预算 b_rec。"""
        B = -math.log(self.target)
        b_rec = -math.log(self.r_rec)
        task_budget = B - b_rec
        degraded = [ChunkSpec(c.name, c.chunk_type,
                              max(0.01, c.r * (1.0 - self.fall_degrade)))
                    for c in remaining]
        if task_budget <= 0:
            return {"feasible": False, "reason": "recovery_reserve_exceeds_budget",
                    "B": B, "b_rec": b_rec, "task_budget": task_budget,
                    "usage": float("inf"), "alloc": {}}
        alloc, feasible, usage = self.allocate(degraded, budget=task_budget)
        return {"feasible": feasible, "reason": "ok" if feasible else "remaining_infeasible",
                "B": B, "b_rec": b_rec, "task_budget": task_budget,
                "usage": usage, "alloc": alloc}


# ==================== 5. 尾部 DAgger 与恢复门 ====================


def recovery_gate(obs: Sequence[float], pred: str) -> str:
    """运行时恢复门：高风险且 BC 预测非恢复动作时，保守切到 recover。"""
    if fall_risk(obs) >= 0.75 and pred != "recover":
        return "recover"
    return pred


def evaluate_dagger() -> Dict[str, float]:
    rng = random.Random(11)
    train = gen_expert_data(rng, 147, 13)
    # 评测集里 60% 为极端尾部分布，模拟跌倒高发工况
    test = gen_expert_data(rng, 140, 0) + [
        (o, expert_action(o))
        for o in (sample_tail_state(rng) for _ in range(60))
    ]
    model = ConformalBC(alpha=0.10)
    model.fit(train)

    def accuracy(data, gate: bool) -> Tuple[float, float]:
        ok_all = ok_high = 0
        n_high = 0
        for o, a in data:
            p = model.predict_nearest(o)
            if gate:
                p = recovery_gate(o, p)
            if p == a:
                ok_all += 1
                if risk_stratum(o) == 1:
                    ok_high += 1
            if risk_stratum(o) == 1:
                n_high += 1
        return ok_all / len(data), ok_high / max(1, n_high)

    bc_all, bc_high = accuracy(test, gate=False)
    gated_all, gated_high = accuracy(test, gate=True)

    # 尾部 DAgger：从极端尾部取 150 条专家纠正标签加入训练集
    corrections = [(o, expert_action(o))
                   for o in (sample_tail_state(rng) for _ in range(150))]
    model.fit(train + corrections)
    dag_all, dag_high = accuracy(test, gate=False)
    return {
        "bc_all": bc_all, "bc_high": bc_high,
        "gated_all": gated_all, "gated_high": gated_high,
        "dagger_all": dag_all, "dagger_high": dag_high,
        "n_train": len(train + corrections),
    }


# ==================== 6. 集成回合：BC → 盾 → 跌倒 → 恢复 → 重规划 ====================


class BCFRController:
    def __init__(self, budget: RecoveryReserveBudget, audit: AuditLog,
                 rng: random.Random, target: float = 0.80) -> None:
        self.budget = budget
        self.budget.target = target
        self.audit = audit
        self.rng = rng
        self.recovery = RecoveryPlanner(build_recovery_library(), audit, rng)
        self.policy_version = "bc-knn-v1"
        self.audit.append("policy_version", {"version": self.policy_version,
                                             "alpha": 0.10})

    def run_episode(self, chunks: List[ChunkSpec],
                    fall_at: Optional[int] = None,
                    ctx: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ctx = ctx or {}
        alloc, feasible, usage = self.budget.allocate(chunks)
        for c in chunks:
            c.max_retries = alloc[c.name] - 1
        self.audit.append("reliability_budget", {
            "target": self.budget.target, "feasible": feasible,
            "usage": round(usage, 4), "alloc": alloc})
        recovered = False
        aborted = False
        passed = 0
        for i, c in enumerate(chunks):
            if fall_at is not None and i == fall_at:
                self.audit.append("fall_detected", {"chunk": c.name,
                                                    "risk": 0.92})
                rec = self.recovery.recover("fallen_supine", ctx)
                self.audit.append("recovery_result", {
                    "recovered": rec["recovered"],
                    "decision": rec["decision"],
                    "cost": round(rec["cost"], 3)})
                if not rec["recovered"]:
                    aborted = True
                    break
                recovered = True
                remaining = chunks[i:]
                replan = self.budget.post_fall_replan(remaining)
                self.audit.append("post_fall_replan", {
                    "feasible": replan["feasible"],
                    "reason": replan["reason"],
                    "task_budget": round(replan["task_budget"], 4),
                    "usage": (round(replan["usage"], 4)
                              if math.isfinite(replan["usage"]) else "inf")})
                if not replan["feasible"]:
                    aborted = True
                    break
            # 块执行：按预算尝试
            attempts = 0
            ok = False
            while attempts < 1 + c.max_retries:
                attempts += 1
                if attempts == 1 or self.rng.random() < 0.7:
                    ok = True
                    break
            c.attempts = attempts
            c.passed = ok
            self.audit.append("chunk_result", {"chunk": c.name,
                                               "passed": ok,
                                               "attempts": attempts})
            if ok:
                passed += 1
            else:
                aborted = True
                break
        return {"passed": passed, "total": len(chunks),
                "aborted": aborted, "recovered": recovered,
                "alloc": alloc, "audit_n": len(self.audit.records),
                "audit_ok": self.audit.verify()}


# ==================== 7. 演示与自检 ====================


def build_chunks() -> List[ChunkSpec]:
    return [
        ChunkSpec("chunk_0_approach", "approach", 0.95),
        ChunkSpec("chunk_1_grasp", "grasp", 0.93),
        ChunkSpec("chunk_2_carry", "carry", 0.94),
        ChunkSpec("chunk_3_place", "place", 0.92),
    ]


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 分层保形行为克隆：平均覆盖 vs 高风险尾层覆盖")
    r = evaluate_conformal()
    print(f"  校准分位数 q_global={r['q_global']:.3f} "
          f"q_low={r['q_low']:.3f} q_high={r['q_high']:.3f}")
    print(f"  全局保形: 总体覆盖={r['global_cov']:.3f} "
          f"高风险层覆盖={r['global_high_cov']:.3f} "
          f"平均集合大小={r['global_size']:.2f}")
    print(f"  分层保形: 总体覆盖={r['mondrian_cov']:.3f} "
          f"高风险层覆盖={r['mondrian_high_cov']:.3f} "
          f"平均集合大小={r['mondrian_size']:.2f}")

    print()
    print("=" * 72)
    print("[Demo 2] 跌倒恢复状态机 + 伦理屏蔽")
    audit = AuditLog()
    rng = random.Random(3)
    planner = RecoveryPlanner(build_recovery_library(), audit, rng)
    rec = planner.recover("fallen_supine")
    seq = "→".join(f"{t['option']}({'ok' if t.get('success') else 'fail'})"
                   for t in rec["trace"])
    print(f"  正常恢复: recovered={rec['recovered']} posture={rec['posture']} "
          f"cost={rec['cost']:.2f} 路径={seq}")
    rec_block = planner.recover("fallen_supine", {
        "human_near": True, "consent_confirmed": False})
    print(f"  人体近旁未同意: decision={rec_block['decision']} "
          f"recovered={rec_block['recovered']}（高速翻滚被硬拦截）")
    rec_ok = planner.recover("fallen_supine", {
        "human_near": True, "consent_confirmed": True})
    print(f"  已获同意: recovered={rec_ok['recovered']} decision={rec_ok['decision']}")

    print()
    print("=" * 72)
    print("[Demo 3] 跌倒后可靠性预算重规划（恢复保留 b_rec）")
    for target in (0.85, 0.80, 0.70):
        budget = RecoveryReserveBudget(target=target)
        chunks = build_chunks()
        replan = budget.post_fall_replan(chunks[2:])
        print(f"  R_target={target:.2f}: B={replan['B']:.4f} "
              f"b_rec={replan['b_rec']:.4f} task_budget={replan['task_budget']:.4f} "
              f"usage={replan['usage']:.4f} feasible={replan['feasible']} "
              f"reason={replan['reason']}")

    print()
    print("=" * 72)
    print("[Demo 4] 尾部 DAgger：演示分布里稀有的跌倒状态")
    d = evaluate_dagger()
    print(f"  BC-only: 总体匹配率={d['bc_all']:.3f} 高风险层={d['bc_high']:.3f}")
    print(f"  BC+恢复门: 总体匹配率={d['gated_all']:.3f} "
          f"高风险层={d['gated_high']:.3f}")
    print(f"  BC+尾部DAgger(n={d['n_train']}): "
          f"总体匹配率={d['dagger_all']:.3f} 高风险层={d['dagger_high']:.3f}")

    print()
    print("=" * 72)
    print("[Demo 5] 端到端回合：BC → 注入跌倒 → 恢复 → 重规划 → 完成")
    audit = AuditLog()
    rng = random.Random(5)
    budget = RecoveryReserveBudget(target=0.80)
    ctrl = BCFRController(budget, audit, rng, target=0.80)
    res = ctrl.run_episode(build_chunks(), fall_at=2,
                           ctx={"human_near": False, "consent_confirmed": False})
    print(f"  通过 {res['passed']}/{res['total']} 块；"
          f"跌倒后恢复={res['recovered']}；中止={res['aborted']}")
    print(f"  预算分配={res['alloc']}")
    print(f"  审计条数={res['audit_n']}；审计链完整={res['audit_ok']}")
    events = [r["event"] for r in audit.records]
    print(f"  审计事件序列={events}")
    audit.tamper_last("recovered", False)
    print(f"  篡改后审计验证={audit.verify()}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
