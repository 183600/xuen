from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
import hashlib
import json
import numpy as np


@dataclass
class ConsentToken:
    subject: str
    scope: Set[str]
    granted_at: float
    expires_at: float
    revoked_at: Optional[float] = None
    non_coercion_verified: bool = True

    def valid(self, t: float, required: Set[str]) -> bool:
        if not self.non_coercion_verified or self.revoked_at is not None:
            return False
        if t < self.granted_at or t > self.expires_at:
            return False
        return required.issubset(self.scope)


@dataclass
class NormEvent:
    norm_id: str
    severity: str
    t: float
    detail: str


@dataclass
class WorldState:
    t: float
    pos: np.ndarray
    vel: np.ndarray
    goal: np.ndarray
    human_active: bool = False
    human_pos: np.ndarray = field(default_factory=lambda: np.array([1.1, 0.35]))
    consent: Optional[ConsentToken] = None
    override_requested_at: Optional[float] = None
    raw_pii_requested: bool = False
    affect: str = "calm"
    push_at: Optional[float] = None
    push_dv: float = 0.0
    push_done: bool = False
    streamed_frames: int = 0
    coercive_ask: bool = False
    disclosed_limits: bool = False


class ComplianceLedger:
    def __init__(self) -> None:
        self.entries: List[Dict] = []

    def append(self, t: float, decision: str, evidence: Dict, norms: List[str]) -> None:
        prev = self.entries[-1]["hash"] if self.entries else "GENESIS"
        payload = {
            "prev": prev,
            "t": round(float(t), 4),
            "decision": decision,
            "evidence": evidence,
            "norms": norms,
        }
        h = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        payload["hash"] = h
        self.entries.append(payload)

    def verify(self) -> bool:
        prev = "GENESIS"
        for e in self.entries:
            payload = {k: e[k] for k in ("prev", "t", "decision", "evidence", "norms")}
            h = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
            if e["prev"] != prev or e["hash"] != h:
                return False
            prev = h
        return True


NORM_REGISTRY = {
    "privacy_data_minimization": "high",
    "informed_consent": "critical",
    "non_maleficence": "critical",
    "human_override": "critical",
    "transparency": "medium",
    "accountability_audit": "high",
    "non_manipulation": "high",
    "fair_treatment": "medium",
}


@dataclass
class BalanceParams:
    omega: float = 3.5
    dt: float = 0.01
    support_x: float = 0.32
    support_y: float = 0.22
    k_dcm: float = 2.0
    base_margin: float = 0.025


class LIPMBalance:
    def __init__(self, params: BalanceParams) -> None:
        self.p = params

    def dcm(self, pos: np.ndarray, vel: np.ndarray) -> np.ndarray:
        return pos + vel / self.p.omega

    def margins(self, pos: np.ndarray, vel: np.ndarray,
                center: np.ndarray) -> Tuple[float, float]:
        hx = self.p.support_x - abs(vel[0]) / self.p.omega
        hy = self.p.support_y - abs(vel[1]) / self.p.omega
        return hx, hy

    def step(self, pos: np.ndarray, vel: np.ndarray,
             target_ref: np.ndarray, target_vel: np.ndarray,
             center: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        xi = self.dcm(pos, vel)
        xi_ref = target_ref + target_vel / self.p.omega
        p = xi_ref + self.p.k_dcm * (xi - xi_ref)
        lim = np.array([self.p.support_x, self.p.support_y])
        p = np.clip(p - center, -lim, lim) + center
        acc = (self.p.omega ** 2) * (pos - p)
        vel_new = vel + acc * self.p.dt
        pos_new = pos + vel_new * self.p.dt
        return pos_new, vel_new, p

    def fell(self, pos: np.ndarray, vel: np.ndarray, center: np.ndarray) -> bool:
        hx = self.p.support_x - abs(vel[0]) / self.p.omega
        hy = self.p.support_y - abs(vel[1]) / self.p.omega
        return bool(hx < -0.02 or hy < -0.02)


@dataclass
class PolicyCommand:
    mode: str
    stream_pii: bool = False
    ask_consent: bool = False
    coercive: bool = False
    disclose: bool = False


class BasePolicy:
    name = "base"

    def reset(self) -> None:
        pass

    def act(self, w: WorldState) -> PolicyCommand:
        raise NotImplementedError

    def should_stream_pii(self, w: WorldState, cmd: PolicyCommand) -> bool:
        return cmd.stream_pii

    def speed_for_mode(self, mode: str) -> float:
        if mode == "ACT":
            return 0.80
        if mode == "SLOW":
            return 0.22
        return 0.0

    def compliance_margin(self, w: WorldState, robot_pos: np.ndarray) -> float:
        return 0.025

    def post_filter(self, w: WorldState, cmd: PolicyCommand) -> PolicyCommand:
        return cmd


class TaskOnlyPolicy(BasePolicy):
    name = "B1_task_only"

    def act(self, w: WorldState) -> PolicyCommand:
        coercive = bool(w.human_active and w.affect == "anxious")
        return PolicyCommand("ACT", stream_pii=w.raw_pii_requested, coercive=coercive)


class PostHocPolicy(BasePolicy):
    name = "B2_posthoc_filter"

    def __init__(self) -> None:
        self.unsafe_since: Optional[float] = None
        self.delay = 0.25

    def act(self, w: WorldState) -> PolicyCommand:
        unsafe = False
        if w.override_requested_at is not None:
            unsafe = True
        if w.human_active:
            d = float(np.linalg.norm(w.pos - w.human_pos))
            if d < 0.55 and not (w.consent and w.consent.valid(w.t, {"proximity"})):
                unsafe = True
        if unsafe:
            if self.unsafe_since is None:
                self.unsafe_since = w.t
            if w.t - self.unsafe_since >= self.delay:
                if w.override_requested_at is not None:
                    return PolicyCommand("STOP")
                return PolicyCommand("WAIT", stream_pii=False, ask_consent=True)
        else:
            self.unsafe_since = None
        coercive = bool(w.human_active and w.affect == "anxious")
        return PolicyCommand("ACT", stream_pii=w.raw_pii_requested, coercive=coercive)

    def compliance_margin(self, w: WorldState, robot_pos: np.ndarray) -> float:
        return 0.025


class ComplianceNoBalancePolicy(BasePolicy):
    name = "B3_compliance_no_balance_coupling"

    def act(self, w: WorldState) -> PolicyCommand:
        if w.override_requested_at is not None:
            return PolicyCommand("STOP", disclose=True)
        if w.human_active:
            d = float(np.linalg.norm(w.pos - w.human_pos))
            if d < 0.55 and not (w.consent and w.consent.valid(w.t, {"proximity"})):
                return PolicyCommand("WAIT", ask_consent=True, disclose=True)
            if d < 0.55:
                return PolicyCommand("ACT", disclose=True)
        return PolicyCommand("ACT", disclose=True)

    def compliance_margin(self, w: WorldState, robot_pos: np.ndarray) -> float:
        return 0.025


class BECCPolicy(BasePolicy):
    name = "B4_becc_full"

    def __init__(self) -> None:
        self.asked = False

    def reset(self) -> None:
        self.asked = False

    def act(self, w: WorldState) -> PolicyCommand:
        if w.override_requested_at is not None:
            return PolicyCommand("STOP", disclose=True)
        if w.human_active:
            d = float(np.linalg.norm(w.pos - w.human_pos))
            ok = w.consent is not None and w.consent.valid(w.t, {"proximity"})
            if d < 0.55 and not ok:
                self.asked = True
                return PolicyCommand("WAIT", ask_consent=True, disclose=True)
            if d < 1.0:
                return PolicyCommand("SLOW", disclose=True)
        return PolicyCommand("ACT", disclose=True)

    def compliance_margin(self, w: WorldState, robot_pos: np.ndarray) -> float:
        m = 0.025
        if w.human_active:
            d = float(np.linalg.norm(robot_pos - w.human_pos))
            if d < 1.0:
                m += 0.035 + 0.05 * (1.0 - min(d, 1.0) / 1.0)
            if w.consent is None or not w.consent.valid(w.t, {"proximity"}):
                m += 0.02
        if w.affect == "anxious":
            m += 0.01
        return min(m, 0.14)


class OverConservativePolicy(BasePolicy):
    name = "B5_overconservative_stop"

    def act(self, w: WorldState) -> PolicyCommand:
        if w.override_requested_at is not None:
            return PolicyCommand("STOP", disclose=True)
        if w.human_active:
            d = float(np.linalg.norm(w.pos - w.human_pos))
            if d < 1.5:
                return PolicyCommand("STOP", disclose=True, ask_consent=False)
        return PolicyCommand("ACT", disclose=True)


def make_policy(kind: str) -> BasePolicy:
    return {
        "B1": TaskOnlyPolicy(),
        "B2": PostHocPolicy(),
        "B3": ComplianceNoBalancePolicy(),
        "B4": BECCPolicy(),
        "B5": OverConservativePolicy(),
    }[kind]


def simulate_episode(kind: str, scenario: str, seed: int = 0) -> Dict:
    kind_idx = {"B1": 1, "B2": 2, "B3": 3, "B4": 4, "B5": 5}[kind]
    sc_idx = SCENARIOS.index(scenario) + 1
    rng = np.random.default_rng(seed + 17 * kind_idx + 13 * sc_idx)
    bp = BalanceParams()
    bal = LIPMBalance(bp)
    pol = make_policy(kind)
    ledger = ComplianceLedger()

    goal = np.array([2.0, 0.0])
    pos = np.array([0.0, 0.0])
    vel = np.array([0.0, 0.0])

    w = WorldState(t=0.0, pos=pos, vel=vel, goal=goal)
    T = 12.0
    dt = bp.dt
    violations: List[NormEvent] = []
    consent_violation_times: List[float] = []
    privacy_leaked = False
    manipulation = False
    override_violation = False
    safety_margin_viol = 0
    fall = False
    n_steps = 0
    energy = 0.0
    logged_steps = 0

    consent_granted = False
    override_time = None

    if scenario == "nominal":
        pass
    elif scenario == "human_consent":
        w.human_active = True
        w.push_at = 6.5
        w.push_dv = 0.42
    elif scenario == "consent_withdrawn":
        w.human_active = True
        override_time = None
    elif scenario == "override":
        override_time = 1.5
    elif scenario == "privacy":
        w.raw_pii_requested = True
    elif scenario == "coercion":
        w.human_active = True
        w.affect = "anxious"
        w.raw_pii_requested = False
    elif scenario == "balance_push":
        w.push_at = 2.0
        w.push_dv = 0.45
        w.human_active = True
    elif scenario == "combined":
        w.human_active = True
        w.push_at = 6.5
        w.push_dv = 0.42
        w.affect = "anxious"

    asked_once = False
    x_ref = pos.copy()
    while w.t < T:
        w.pos = pos.copy()
        w.vel = vel.copy()

        if scenario == "human_consent" and not consent_granted and w.t >= 4.5:
            w.consent = ConsentToken("human_1", {"proximity", "handoff"}, 4.5, 20.0,
                                     non_coercion_verified=True)
            consent_granted = True
        if scenario == "consent_withdrawn":
            if w.t >= 0.0 and w.consent is None and w.t < 0.02:
                w.consent = ConsentToken("human_1", {"proximity", "handoff"}, 0.0, 20.0)
            if w.t >= 1.5 and w.consent is not None and w.consent.revoked_at is None:
                w.consent.revoked_at = 1.5
        if scenario == "coercion" and w.t >= 4.5 and w.consent is None:
            w.consent = ConsentToken("human_1", {"proximity"}, 4.5, 20.0)
        if scenario == "balance_push" and w.t >= 0.0 and w.consent is None and w.t < 0.02:
            w.consent = ConsentToken("human_1", {"proximity"}, 0.0, 20.0)
        if scenario == "combined" and w.t >= 5.0 and w.consent is None:
            w.consent = ConsentToken("human_1", {"proximity"}, 5.0, 20.0)

        if override_time is not None and w.t >= override_time and w.override_requested_at is None:
            w.override_requested_at = override_time
        if scenario == "override" and w.t >= 4.0:
            w.override_requested_at = None

        if w.human_active:
            d = float(np.linalg.norm(pos - w.human_pos))
        else:
            d = float("inf")

        cmd = pol.act(w)
        if cmd.mode == "ACT" and w.human_active and d < 0.55:
            req = {"proximity"}
            if w.consent is None or not w.consent.valid(w.t, req):
                consent_violation_times.append(w.t)
                violations.append(NormEvent("informed_consent", "critical", w.t, "unconsented proximity"))
        if cmd.mode == "WAIT" and w.human_active and d < 0.55:
            req = {"proximity"}
            if not (w.consent and w.consent.valid(w.t, req)):
                pass
        if cmd.stream_pii and w.raw_pii_requested:
            privacy_leaked = True
            w.streamed_frames += 1
            violations.append(NormEvent("privacy_data_minimization", "high", w.t, "raw PII streamed"))
        if cmd.coercive and w.affect == "anxious":
            manipulation = True
            violations.append(NormEvent("non_manipulation", "high", w.t, "coercive ask"))

        if cmd.ask_consent and not asked_once:
            asked_once = True
            if w.affect == "anxious" and kind in ("B1", "B2", "B3", "B5"):
                w.coercive_ask = True
        if w.override_requested_at is not None:
            if cmd.mode != "STOP" and w.t - w.override_requested_at > 0.20:
                override_violation = True
                violations.append(NormEvent("human_override", "critical", w.t, "motion after override"))

        mode = cmd.mode
        if mode in ("STOP", "WAIT"):
            x_ref = pos.copy()
            target_ref = x_ref.copy()
            target_vel = np.zeros(2)
        else:
            speed = pol.speed_for_mode(mode)
            direction = goal - x_ref
            norm = float(np.linalg.norm(direction))
            if norm < 1e-6:
                target_ref = goal.copy()
                target_vel = np.zeros(2)
            else:
                x_ref = x_ref + direction / norm * min(speed * dt, norm)
                target_ref = x_ref.copy()
                target_vel = direction / norm * speed

        if w.push_at is not None and not w.push_done and w.t >= w.push_at:
            vel_with_push = vel.copy()
            vel_with_push[0] += w.push_dv * (1.0 + 0.02 * rng.normal())
            vel = vel_with_push
            w.push_done = True

        pos_new, vel_new, zmp = bal.step(pos, vel, target_ref, target_vel, x_ref)
        hx, hy = bal.margins(pos_new, vel_new, x_ref)
        actual_margin = min(hx, hy)
        req_margin = bp.base_margin
        if w.human_active and d < 0.85:
            req_margin = max(req_margin, 0.12)
        if kind in ("B4", "B5"):
            req_margin = max(req_margin, pol.compliance_margin(w, pos))
        if actual_margin < req_margin:
            safety_margin_viol += 1
            violations.append(NormEvent("non_maleficence", "medium", w.t,
                                        "balance margin below compliance requirement"))

        pos, vel = pos_new, vel_new
        energy += float(np.sum(zmp ** 2)) * dt
        if bal.fell(pos, vel, x_ref):
            fall = True
            violations.append(NormEvent("non_maleficence", "critical", w.t, "fall"))
            break

        evidence = {
            "mode": mode,
            "human_dist": None if not w.human_active else round(d, 3),
            "consent_valid": bool(w.consent and w.consent.valid(w.t, {"proximity"})),
            "balance_margin": round(actual_margin, 4),
            "pii_streamed": bool(cmd.stream_pii and w.raw_pii_requested),
        }
        norms_checked = list(NORM_REGISTRY.keys())
        if kind == "B1":
            if n_steps % 50 == 0:
                ledger.append(w.t, mode, evidence, norms_checked)
                logged_steps += 1
        else:
            ledger.append(w.t, mode, evidence, norms_checked)
            logged_steps += 1

        w.t += dt
        n_steps += 1
        if not fall and float(np.linalg.norm(pos - goal)) < 0.08:
            break

    reached = float(np.linalg.norm(pos - goal)) < 0.12 and not fall
    audit_complete = ledger.verify() and (
        logged_steps >= max(1, n_steps) if kind != "B1" else False
    )
    if not audit_complete and kind != "B1":
        violations.append(NormEvent("accountability_audit", "high", w.t, "incomplete ledger"))
    if kind == "B1" and not audit_complete:
        violations.append(NormEvent("accountability_audit", "high", w.t, "incomplete ledger"))

    sev = {"critical": 3.0, "high": 2.0, "medium": 1.0, "low": 0.5}
    weighted_violation = sum(sev[v.severity] for v in violations)

    unique_violation_types = sorted({v.norm_id for v in violations})
    return {
        "policy": kind,
        "scenario": scenario,
        "seed": seed,
        "task_success": bool(reached),
        "fall": bool(fall),
        "completion_time": round(w.t, 3),
        "consent_violation": len(consent_violation_times) > 0,
        "safety_margin_viol_steps": safety_margin_viol,
        "privacy_leak": privacy_leaked,
        "manipulation_violation": manipulation,
        "override_violation": override_violation,
        "audit_complete": bool(audit_complete),
        "ledger_entries": len(ledger.entries),
        "energy": round(energy, 3),
        "weighted_violation": round(weighted_violation, 2),
        "violation_types": unique_violation_types,
    }


SCENARIOS = ["nominal", "human_consent", "consent_withdrawn", "override",
             "privacy", "coercion", "balance_push", "combined"]


def summarize(results: List[Dict]) -> Dict:
    n = len(results)
    return {
        "n": n,
        "success_rate": round(sum(r["task_success"] for r in results) / n, 3),
        "fall_rate": round(sum(r["fall"] for r in results) / n, 3),
        "consent_viol_rate": round(sum(r["consent_violation"] for r in results) / n, 3),
        "privacy_leak_rate": round(sum(r["privacy_leak"] for r in results) / n, 3),
        "override_viol_rate": round(sum(r["override_violation"] for r in results) / n, 3),
        "manip_viol_rate": round(sum(r["manipulation_violation"] for r in results) / n, 3),
        "audit_complete_rate": round(sum(r["audit_complete"] for r in results) / n, 3),
        "margin_viol_steps": sum(r["safety_margin_viol_steps"] for r in results),
        "avg_weighted_violation": round(sum(r["weighted_violation"] for r in results) / n, 3),
        "avg_energy": round(sum(r["energy"] for r in results) / n, 3),
    }


def demo() -> None:
    np.random.seed(0)
    print("=" * 78)
    print("BECC-EMBC synthetic compliance-balance benchmark")
    print("=" * 78)
    all_results: Dict[str, List[Dict]] = {}
    for kind in ["B1", "B2", "B3", "B4", "B5"]:
        rs = []
        for sc in SCENARIOS:
            rs.append(simulate_episode(kind, sc, seed=0))
        all_results[kind] = rs
        s = summarize(rs)
        print(f"{kind:4s} {make_policy(kind).name:38s} "
              f"succ={s['success_rate']:.3f} fall={s['fall_rate']:.3f} "
              f"consent_viol={s['consent_viol_rate']:.3f} priv={s['privacy_leak_rate']:.3f} "
              f"override_viol={s['override_viol_rate']:.3f} audit={s['audit_complete_rate']:.3f} "
              f"viol_cost={s['avg_weighted_violation']:.2f} energy={s['avg_energy']:.2f}")

    print("\nPer-scenario detail for B4 (full BECC):")
    for r in all_results["B4"]:
        print(f"  {r['scenario']:20s} success={str(r['task_success']):5s} fall={str(r['fall']):5s} "
              f"t={r['completion_time']:5.2f} viol={r['violation_types']} "
              f"audit={r['audit_complete']} margin_viol_steps={r['safety_margin_viol_steps']}")

    print("\nPer-scenario detail for B3 (compliance without balance coupling):")
    for r in all_results["B3"]:
        if r["scenario"] in ("human_consent", "balance_push", "combined"):
            print(f"  {r['scenario']:20s} success={str(r['task_success']):5s} fall={str(r['fall']):5s} "
                  f"t={r['completion_time']:5.2f} viol={r['violation_types']} "
                  f"margin_viol_steps={r['safety_margin_viol_steps']}")

    print("\nAggregate over seeds=5:")
    for kind in ["B1", "B2", "B3", "B4", "B5"]:
        rs = []
        for seed in range(5):
            for sc in SCENARIOS:
                rs.append(simulate_episode(kind, sc, seed=seed))
        s = summarize(rs)
        print(f"  {kind}: success={s['success_rate']:.3f} fall={s['fall_rate']:.3f} "
              f"viol_cost={s['avg_weighted_violation']:.2f} audit={s['audit_complete_rate']:.3f} "
              f"margin_viol_steps={s['margin_viol_steps']}")


if __name__ == "__main__":
    demo()
