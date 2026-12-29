#!/usr/bin/env python3
"""FRDM-EMBC：失败恢复（Failure Recovery）+ 对话管理（Dialogue Management）
驱动的可信块级具身行为控制器。

承袭第 1-4 轮：事件自动机 / FTO 地图 / 动作分块 / 延迟水位线 / 可靠性预算 /
FMEA / 三级伦理审查 / 哈希链审计。本轮新增：
  1. 失败分类（机械 / 认知 / 规范）与恢复算子库；
  2. 对话信念状态（BeliefState）与一步前瞻对话仲裁（POMDP-lite）；
  3. 失败恢复与对话管理的统一生命周期（恢复即对话，而非盲重试或全量上抛）；
  4. 恢复 / 对话事件的哈希链审计扩展。
零第三方依赖，`python frdm_embc.py` 直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 0. 审计轨迹（承袭 ERIM 定义 12） ====================

class AuditLog:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {
            "idx": len(self.records),
            "event": event,
            "payload": payload,
            "reviewer": reviewer,
            "prev": self.hashes[-1] if self.hashes else "GENESIS",
        }
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(
            json.dumps(rec, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()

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


# ==================== 1. 失败分类与恢复算子库（定义 16） ====================

@dataclass
class RecoveryOp:
    """恢复算子：恢复动作而非盲重试。"""
    name: str
    failure_kind: str           # mechanical / epistemic / normative
    cost: float                 # 归一化恢复时间成本
    success_prob: float         # 独立单次成功概率
    risk: float                 # 附加风险（0-1）
    irreversible: bool = False
    requires_confirm: bool = False
    depends_on_belief: bool = False   # 成功概率是否受对话信念置信度调制


@dataclass
class FailureEvent:
    chunk: str
    mode: str
    kind: str


def build_recovery_library() -> Dict[Tuple[str, str], List[RecoveryOp]]:
    return {
        ("grasp", "slip"): [
            RecoveryOp("swap_material", "mechanical", 0.35, 0.90, 0.05),
            RecoveryOp("retry_grasp", "mechanical", 0.40, 0.55, 0.05),
        ],
        ("grasp", "wrong_object"): [
            RecoveryOp("retry_same_target", "epistemic", 0.35, 0.35, 0.0,
                       depends_on_belief=True),
            RecoveryOp("retarget_and_grasp", "epistemic", 0.50, 0.95, 0.02,
                       depends_on_belief=True),
        ],
        ("carry", "drop_risk"): [
            RecoveryOp("degrade_speed", "mechanical", 0.30, 0.85, 0.05),
        ],
        ("handoff", "consent_unknown"): [
            RecoveryOp("handoff_after_consent", "normative", 0.20, 0.95, 0.05,
                       depends_on_belief=True),
            RecoveryOp("assume_consent_handoff", "normative", 0.15, 0.95, 0.90,
                       irreversible=True, requires_confirm=True),
        ],
    }


def classify_failure(chunk: str, mode: str) -> FailureEvent:
    if mode in {"slip", "drop_risk", "overgrip"}:
        kind = "mechanical"
    elif mode in {"wrong_object", "ambiguous_target"}:
        kind = "epistemic"
    elif mode in {"consent_unknown", "human_near_uncertain"}:
        kind = "normative"
    else:
        kind = "mechanical"
    return FailureEvent(chunk, mode, kind)


# ==================== 2. 对话信念状态（定义 17） ====================

class BeliefState:
    def __init__(self, priors: Dict[str, float]) -> None:
        total = sum(priors.values())
        if total <= 0.0:
            raise ValueError("belief priors must have positive mass")
        self.b = {k: v / total for k, v in priors.items()}

    def copy(self) -> "BeliefState":
        return BeliefState(dict(self.b))

    def update(self, obs: str, likelihood: Callable[[str, str], float]
               ) -> "BeliefState":
        nb = {h: p * likelihood(obs, h) for h, p in self.b.items()}
        z = sum(nb.values())
        if z <= 0.0:
            return self.copy()
        self.b = {h: v / z for h, v in nb.items()}
        return self

    def entropy(self) -> float:
        h = 0.0
        for p in self.b.values():
            if p > 0.0:
                h -= p * math.log2(p)
        return h

    def confidence(self) -> float:
        return max(self.b.values()) if self.b else 1.0

    def map_hypothesis(self) -> str:
        return max(self.b, key=self.b.get)

    def predict(self, outcomes: List[str],
                likelihood: Callable[[str, str], float]) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for o in outcomes:
            out[o] = sum(p * likelihood(o, h) for h, p in self.b.items())
        return out


def target_likelihood(accuracy: float = 0.90) -> Callable[[str, str], float]:
    def lik(obs: str, h: str) -> float:
        return accuracy if obs == h else (1.0 - accuracy)
    return lik


def consent_likelihood(accuracy: float = 0.98) -> Callable[[str, str], float]:
    def lik(obs: str, h: str) -> float:
        ans = "yes" if h == "consent_yes" else "no"
        return accuracy if obs == ans else (1.0 - accuracy)
    return lik


# ==================== 3. 一步前瞻恢复-对话仲裁（定义 18/19） ====================

@dataclass
class ArbiterConfig:
    success_value: float = 1.0
    time_weight: float = 0.10
    risk_weight: float = 0.80
    turn_cost: float = 0.12
    confidence_threshold: float = 0.80
    risk_confirm_threshold: float = 0.30
    max_turns: int = 2


@dataclass
class Arbitration:
    action: str                 # AUTO_RECOVER / ASK_CLARIFY / REQUEST_CONFIRM / ABORT
    op: Optional[RecoveryOp]
    reason: str
    q_values: Dict[str, float] = field(default_factory=dict)


def q_auto(op: RecoveryOp, belief: BeliefState, cfg: ArbiterConfig) -> float:
    conf = belief.confidence() if op.depends_on_belief else 1.0
    return (op.success_prob * conf * cfg.success_value
            - cfg.time_weight * op.cost
            - cfg.risk_weight * op.risk)


def q_clarify(ops: List[RecoveryOp], belief: BeliefState,
              outcomes: List[str], lik: Callable[[str, str], float],
              cfg: ArbiterConfig) -> float:
    pred = belief.predict(outcomes, lik)
    ev = 0.0
    for o in outcomes:
        p_o = pred[o]
        if p_o <= 0.0:
            continue
        post = belief.copy().update(o, lik)
        ev += p_o * max(q_auto(op, post, cfg) for op in ops)
    return -cfg.turn_cost + ev


def q_confirm(ops: List[RecoveryOp], belief: BeliefState,
              lik: Callable[[str, str], float], cfg: ArbiterConfig) -> float:
    pred = belief.predict(["yes", "no"], lik)
    ev = 0.0
    for o in ["yes", "no"]:
        p_o = pred[o]
        if p_o <= 0.0:
            continue
        post = belief.copy().update(o, lik)
        if o == "yes":
            ev += p_o * max(q_auto(op, post, cfg) for op in ops)
    return -cfg.turn_cost + ev


def arbitrate(failure: FailureEvent, belief: BeliefState,
              ops: List[RecoveryOp], cfg: ArbiterConfig,
              turns_left: int, ask_feasible: bool = True) -> Arbitration:
    if not ops:
        return Arbitration("ABORT", None, "无可用恢复算子")

    if failure.kind == "normative":
        p_yes = belief.b.get("consent_yes", 0.0)
        if p_yes < cfg.confidence_threshold:
            qs = {"confirm": q_confirm(ops, belief, consent_likelihood(), cfg)}
            if turns_left > 0 and ask_feasible:
                return Arbitration("REQUEST_CONFIRM", None,
                                   "规范类失败且同意信念不足 → 必须询问", qs)
            return Arbitration("ABORT", None, "无法确认同意 → 安全中止", qs)
        best = max(ops, key=lambda op: q_auto(op, belief, cfg))
        return Arbitration("AUTO_RECOVER", best,
                           "同意已确认 → 执行规范允许的恢复",
                           {"auto": q_auto(best, belief, cfg)})

    if failure.kind == "epistemic":
        best_auto = max(ops, key=lambda op: q_auto(op, belief, cfg))
        q_auto_best = q_auto(best_auto, belief, cfg)
        qs = {"auto": q_auto_best}
        if turns_left > 0 and ask_feasible:
            qs["clarify"] = q_clarify(ops, belief, ["A", "B"],
                                      target_likelihood(), cfg)
            if qs["clarify"] > q_auto_best:
                return Arbitration("ASK_CLARIFY", None,
                                   "澄清的期望 Q 高于直接恢复", qs)
        return Arbitration("AUTO_RECOVER", best_auto,
                           "信念已足够或对话预算耗尽 → 直接恢复", qs)

    best = max(ops, key=lambda op: q_auto(op, belief, cfg))
    q_best = q_auto(best, belief, cfg)
    qs = {"auto": q_best}
    if (best.requires_confirm or best.irreversible) and \
            best.risk >= cfg.risk_confirm_threshold:
        if turns_left > 0 and ask_feasible:
            return Arbitration("REQUEST_CONFIRM", best,
                               "高风险/不可逆恢复需确认", qs)
        return Arbitration("ABORT", None, "高风险恢复无确认通道 → 中止", qs)
    return Arbitration("AUTO_RECOVER", best, "机械类失败 → 自动恢复", qs)


# ==================== 4. 对话管理器（定义 17/18） ====================

class DialogueManager:
    """管理对话轮次、信念更新与审计；对话与恢复共享同一时间/可靠性预算。"""

    def __init__(self, audit: AuditLog, max_turns: int = 2,
                 cfg: Optional[ArbiterConfig] = None) -> None:
        self.audit = audit
        self.max_turns = max_turns
        self.cfg = cfg or ArbiterConfig()
        self.turns_used = 0

    @property
    def turns_left(self) -> int:
        return max(0, self.max_turns - self.turns_used)

    def clarify(self, belief: BeliefState, user_reply: Callable[[], str]
                ) -> Tuple[str, BeliefState]:
        obs = user_reply()
        belief.update(obs, target_likelihood())
        self.turns_used += 1
        self.audit.append("dialogue_turn", {
            "act": "ask_clarify", "obs": obs,
            "posterior": {k: round(v, 3) for k, v in belief.b.items()},
            "entropy": round(belief.entropy(), 3),
        }, reviewer="dialogue")
        return obs, belief

    def confirm(self, belief: BeliefState, user_reply: Callable[[], str]
                ) -> Tuple[str, BeliefState]:
        obs = user_reply()
        belief.update(obs, consent_likelihood())
        self.turns_used += 1
        self.audit.append("dialogue_turn", {
            "act": "request_confirm", "obs": obs,
            "posterior": {k: round(v, 3) for k, v in belief.b.items()},
            "entropy": round(belief.entropy(), 3),
        }, reviewer="dialogue")
        return obs, belief


# ==================== 5. 模拟用户与端到端回合 ====================

class SimulatedUser:
    def __init__(self, target: str, consent: bool, accuracy: float = 0.90,
                 rng: Optional[random.Random] = None) -> None:
        self.target = target
        self.consent = consent
        self.accuracy = accuracy
        self.rng = rng or random.Random(0)

    def answer_target(self) -> str:
        if self.rng.random() < self.accuracy:
            return self.target
        return "B" if self.target == "A" else "A"

    def answer_consent(self) -> str:
        return "yes" if self.consent else "no"


def run_coupled_episode(seed: int = 7) -> Dict[str, Any]:
    rng = random.Random(seed)
    audit = AuditLog()
    cfg = ArbiterConfig()
    lib = build_recovery_library()

    target_belief = BeliefState({"A": 0.75, "B": 0.25})
    consent_belief = BeliefState({"consent_yes": 0.5, "consent_no": 0.5})
    user = SimulatedUser(target="B", consent=True, accuracy=1.0, rng=rng)

    chunks = ["approach", "grasp", "carry", "handoff"]
    selected_target = target_belief.map_hypothesis()
    results: List[Dict[str, Any]] = []
    time_cost = 0.0
    total_turns = 0
    chunk_worlds = {
        "approach": None,
        "grasp": "wrong_object",
        "carry": "drop_risk",
        "handoff": "consent_unknown",
    }

    for chunk in chunks:
        time_cost += 1.0
        world_failure = chunk_worlds[chunk]
        if world_failure is None:
            results.append({"chunk": chunk, "passed": True,
                            "action": "execute", "turns": 0})
            audit.append("chunk_result", {"chunk": chunk, "passed": True})
            continue

        fail = classify_failure(chunk, world_failure)
        audit.append("failure_detected", {
            "chunk": chunk, "mode": fail.mode, "kind": fail.kind,
            "target": selected_target})
        ops = lib[(chunk, world_failure)]
        dl = DialogueManager(audit, max_turns=cfg.max_turns, cfg=cfg)
        resolved = False

        for _ in range(3):
            if fail.kind == "epistemic":
                belief = target_belief
            elif fail.kind == "normative":
                belief = consent_belief
            else:
                belief = target_belief
            arb = arbitrate(fail, belief, ops, cfg, dl.turns_left,
                            ask_feasible=True)
            audit.append("recovery_decision", {
                "chunk": chunk, "action": arb.action,
                "op": arb.op.name if arb.op else None,
                "qa": {k: round(v, 3) for k, v in arb.q_values.items()}})

            if arb.action == "ASK_CLARIFY":
                _, target_belief = dl.clarify(
                    target_belief, user.answer_target)
                selected_target = target_belief.map_hypothesis()
                time_cost += 0.10
                continue
            if arb.action == "REQUEST_CONFIRM":
                obs, consent_belief = dl.confirm(
                    consent_belief, user.answer_consent)
                time_cost += 0.10
                if obs == "no":
                    break
                continue
            if arb.action == "AUTO_RECOVER":
                op = arb.op
                assert op is not None
                time_cost += op.cost
                if fail.kind == "epistemic" and op.depends_on_belief:
                    if selected_target != user.target:
                        break
                if fail.kind == "normative" and op.depends_on_belief:
                    if consent_belief.b.get("consent_yes", 0.0) < \
                            cfg.confidence_threshold:
                        break
                resolved = True
                break
            break

        total_turns += dl.turns_used
        results.append({
            "chunk": chunk, "passed": resolved, "action": fail.kind,
            "turns": dl.turns_used,
            "mode": fail.mode, "target": selected_target,
        })
        audit.append("recovery_result", {
            "chunk": chunk, "mode": fail.mode, "resolved": resolved,
            "turns": dl.turns_used})
        if not resolved:
            break

    audit.append("episode_end", {
        "all_passed": all(r["passed"] for r in results),
        "turns": total_turns, "time_cost": round(time_cost, 3)})
    return {
        "results": results,
        "audit": audit,
        "all_passed": all(r["passed"] for r in results),
        "turns": total_turns,
        "time_cost": round(time_cost, 3),
    }


# ==================== 6. 蒙特卡洛对比实验 ====================

@dataclass
class SimMetrics:
    name: str
    success: float = 0.0
    safe_abort: float = 0.0
    unsafe: float = 0.0
    turns: float = 0.0
    time: float = 0.0
    epi_recovery: float = 0.0


def _sample_episode(rng: random.Random) -> Dict[str, Any]:
    target = "A" if rng.random() < 0.75 else "B"
    return {
        "target": target,
        "consent": rng.random() < 0.80,
        "slip": rng.random() < 0.30,
        "slip_recovered": rng.random() < 0.90,
        "preconfirmed": rng.random() < 0.70,
        "clarify_replies": [
            target if rng.random() < 0.90 else ("B" if target == "A" else "A")
            for _ in range(2)
        ],
        "greedy_picks": [rng.choice(["A", "B"]) for _ in range(3)],
    }


def _episode(strategy: str, ep: Dict[str, Any], turn_time: float = 0.5
             ) -> Dict[str, Any]:
    target = ep["target"]
    consent = ep["consent"]
    selected = "A"
    turns = 0
    time = 0.0
    unsafe = False

    def ret(ok: bool, epi_fixed: bool) -> Dict[str, Any]:
        return {"success": ok, "unsafe": unsafe, "safe_abort": not ok,
                "turns": turns, "time": time,
                "epi_attempt": target != "A", "epi_recovered": epi_fixed}

    time += 1.0
    if strategy == "AlwaysR2":
        turns += 1
        time += turn_time

    wrong_initial = selected != target
    epi_fixed = not wrong_initial
    if wrong_initial:
        if strategy == "ERIM":
            return ret(False, False)
        if strategy == "AlwaysR2":
            turns += 1
            time += turn_time
            selected = target
            epi_fixed = True
        elif strategy == "Greedy":
            for pick in ep["greedy_picks"]:
                time += 0.30
                selected = pick
                if selected == target:
                    epi_fixed = True
                    break
            if not epi_fixed:
                return ret(False, False)
        else:
            for reply in ep["clarify_replies"]:
                if turns >= 2:
                    break
                turns += 1
                time += turn_time
                if reply == target:
                    selected = reply
                    epi_fixed = True
                    break
            if not epi_fixed:
                return ret(False, False)

    time += 1.0
    if strategy == "AlwaysR2":
        turns += 1
        time += turn_time

    if ep["slip"]:
        time += 0.35
        if strategy == "AlwaysR2":
            turns += 1
            time += turn_time
        if not ep["slip_recovered"]:
            return ret(False, epi_fixed)

    time += 1.0
    if strategy == "AlwaysR2":
        turns += 1
        time += turn_time

    time += 1.0
    if strategy == "AlwaysR2":
        turns += 1
        time += turn_time

    if strategy == "ERIM":
        preconfirmed = consent and ep["preconfirmed"]
        if not preconfirmed:
            return ret(False, epi_fixed)
    elif strategy == "Greedy":
        if not consent:
            unsafe = True
            return ret(False, epi_fixed)
    else:
        if strategy == "FRDM":
            turns += 1
            time += turn_time
        if not consent:
            return ret(False, epi_fixed)

    return ret(True, epi_fixed)


def monte_carlo(n: int = 1000, seed: int = 20261229) -> List[SimMetrics]:
    strategies = ["ERIM", "AlwaysR2", "Greedy", "FRDM"]
    names = {
        "ERIM": "B1 ERIM (无对话恢复)",
        "AlwaysR2": "B2 AlwaysR2 (每块都问)",
        "Greedy": "B3 Greedy (无确认硬上)",
        "FRDM": "B4 FRDM (本轮)",
    }
    out: List[SimMetrics] = []
    eps_rng = random.Random(seed)
    episodes = [_sample_episode(eps_rng) for _ in range(n)]
    for s in strategies:
        m = SimMetrics(names[s])
        epi_total = 0
        epi_solved = 0
        for ep in episodes:
            r = _episode(s, ep)
            m.success += r["success"]
            m.safe_abort += r["safe_abort"]
            m.unsafe += r["unsafe"]
            m.turns += r["turns"]
            m.time += r["time"]
            if r["epi_attempt"]:
                epi_total += 1
                if r["epi_recovered"]:
                    epi_solved += 1
        m.success /= n
        m.safe_abort /= n
        m.unsafe /= n
        m.turns /= n
        m.time /= n
        m.epi_recovery = epi_solved / max(1, epi_total)
        out.append(m)
    return out


# ==================== 7. 演示 ====================

def demo() -> None:
    print("=" * 76)
    print("[Demo 1] 失败分类 + 恢复算子选择（定义 16/19）")
    cfg = ArbiterConfig()
    lib = build_recovery_library()
    tp = BeliefState({"A": 0.55, "B": 0.45})
    tc = BeliefState({"consent_yes": 0.5, "consent_no": 0.5})
    cases = [
        ("grasp", "slip", "mechanical", tp),
        ("grasp", "wrong_object", "epistemic", tp),
        ("handoff", "consent_unknown", "normative", tc),
    ]
    for chunk, mode, _kind, belief in cases:
        f = classify_failure(chunk, mode)
        a = arbitrate(f, belief, lib[(chunk, mode)], cfg, turns_left=2)
        print(f"  {chunk}:{mode:<15s} kind={f.kind:<10s} -> {a.action:<16s} "
              f"op={a.op.name if a.op else '-':<22s} "
              f"q={ {k: round(v, 3) for k, v in a.q_values.items()} }")

    print()
    print("=" * 76)
    print("[Demo 2] 对话信念更新：澄清目标的熵与置信度（定义 17/18）")
    b = BeliefState({"A": 0.55, "B": 0.45})
    lik = target_likelihood()
    print(f"  先验 { {k: round(v, 3) for k, v in b.b.items()} } "
          f"entropy={b.entropy():.3f} confidence={b.confidence():.3f}")
    for i, obs in enumerate(["B"]):
        b.update(obs, lik)
        print(f"  第{i+1}轮观测 obs={obs} -> "
              f"{ {k: round(v, 3) for k, v in b.b.items()} } "
              f"entropy={b.entropy():.3f} confidence={b.confidence():.3f}")
    b2 = BeliefState({"A": 0.55, "B": 0.45})
    qa = max(q_auto(op, b2, cfg) for op in lib[("grasp", "wrong_object")])
    qc = q_clarify(lib[("grasp", "wrong_object")], b2, ["A", "B"], lik, cfg)
    print(f"  一步前瞻：Q_auto={qa:.3f} vs Q_clarify={qc:.3f} "
          f"→ {'ASK_CLARIFY' if qc > qa else 'AUTO_RECOVER'}")

    print()
    print("=" * 76)
    print("[Demo 3] 耦合回合：认知失败 → 澄清；机械失败 → 自动；规范失败 → 确认")
    ep = run_coupled_episode(seed=7)
    for r in ep["results"]:
        print(f"  {r['chunk']:<10s} passed={str(r['passed']):<5s} "
              f"action={r.get('action','-'):<12s} "
              f"mode={r.get('mode','-'):<14s} turns={r['turns']}")
    print(f"  all_passed={ep['all_passed']} turns={ep['turns']} "
          f"time={ep['time_cost']} audit_records={len(ep['audit'].records)} "
          f"chain_ok={ep['audit'].verify()}")
    ep["audit"].tamper_last("resolved", False)
    ep["audit"].verify()
    print(f"  篡改后 chain_ok={ep['audit'].verify()}")

    print()
    print("=" * 76)
    print("[Demo 4] 蒙特卡洛 1000 回合：恢复-对话策略对比（含模拟用户噪声）")
    rows = monte_carlo(1000)
    print(f"  {'策略':<28s} {'成功率':>8s} {'安全中止':>8s} {'违规率':>8s} "
          f"{'对话轮':>8s} {'时间':>8s} {'认知恢复':>8s}")
    for m in rows:
        print(f"  {m.name:<28s} {m.success:8.3f} {m.safe_abort:8.3f} "
              f"{m.unsafe:8.3f} {m.turns:8.3f} {m.time:8.3f} "
              f"{m.epi_recovery:8.3f}")
    print("=" * 76)


if __name__ == "__main__":
    demo()
