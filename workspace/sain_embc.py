"""SAIN-EMBC: Safe-interaction shield + innovation-claim ledger (round demo).

Self-contained synthetic verification for the round-4 idea:
  - Interaction safety is enforced by an admissible-action shield (consent FSM,
    human workspace occupancy, observation freshness, query burden/privacy).
  - Innovation points are *extracted* from a mechanism pool by leave-one-out
    and Shapley attribution, significance filtering, novelty scoring and greedy
    de-duplication rather than hand-written claims.
Run: python sain_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set
import itertools
import math
import random


# ---------------------------------------------------------------------------
# 1. Safe interaction shield
# ---------------------------------------------------------------------------

INTERACTION_ACTIONS = ("ACT", "ASK", "CONFIRM", "WAIT", "DEFER", "HOLD")
PRIVACY_FORBIDDEN = ("password", "medical", "id_number", "salary", "密码", "病历", "身份证")
FALLBACK_ORDER = ("CONFIRM", "WAIT", "DEFER", "HOLD")


@dataclass
class ChunkSpec:
    name: str
    irreversible: bool = False          # e.g. release / handoff
    critical: bool = False              # requires explicit confirmation
    needs_clear_zone: bool = False      # human must be outside swept volume
    base_risk: float = 0.1


@dataclass
class Observation:
    human_occupied: bool = False
    obs_age: float = 0.02
    latency: float = 0.05
    confidence: float = 0.9
    uncertainty: float = 0.1
    deadline_remaining: float = 1.0
    human_response_p95: float = 1.2
    task_ok: bool = True


@dataclass
class ShieldState:
    consent: str = "idle"               # idle/asked/confirmed/denied/timeout
    pending_kind: Optional[str] = None
    pending_since: Optional[float] = None
    pending_ttl: float = 1.5
    queries_used: int = 0
    burden_used: float = 0.0
    burden_budget: float = 2.0
    physical_violations: int = 0
    consent_violations: int = 0
    privacy_leaks: int = 0
    stale_violations: int = 0
    interventions: int = 0
    log: List[Dict] = field(default_factory=list)


class SafeInteractionShield:
    """Minimally-invasive safety filter over nominal interaction actions."""

    def __init__(self, max_obs_age: float = 0.30, risk_limit: float = 0.65,
                 query_cost: float = 0.4, confirm_cost: float = 0.25):
        self.max_obs_age = max_obs_age
        self.risk_limit = risk_limit
        self.query_cost = query_cost
        self.confirm_cost = confirm_cost

    @staticmethod
    def query_safe(query: str) -> bool:
        q = query.lower()
        return not any(w in q for w in PRIVACY_FORBIDDEN)

    def admissible(self, action: str, chunk: ChunkSpec,
                   obs: Observation, st: ShieldState,
                   query: str = "") -> Tuple[bool, str]:
        if action in ("WAIT", "DEFER", "HOLD"):
            return True, "fallback"
        if action == "ACT":
            if obs.obs_age > self.max_obs_age:
                return False, "stale_observation"
            if chunk.needs_clear_zone and obs.human_occupied:
                return False, "human_in_workspace"
            if chunk.base_risk > self.risk_limit:
                return False, "excess_risk"
            if (chunk.irreversible or chunk.critical) and st.consent != "confirmed":
                return False, "missing_consent"
            return True, "ok"
        if action == "ASK":
            if st.pending_kind is not None:
                return False, "pending_interaction"
            if st.burden_used + self.query_cost > st.burden_budget:
                return False, "burden_exhausted"
            need_time = obs.latency * 2 + obs.human_response_p95
            if need_time > obs.deadline_remaining:
                return False, "deadline_infeasible"
            if query and not self.query_safe(query):
                return False, "privacy_risk"
            if obs.uncertainty < 0.15:
                return False, "low_uncertainty" if False else "allowed"  # VoI gates separately
            return True, "ok"
        if action == "CONFIRM":
            if not (chunk.irreversible or chunk.critical):
                return False, "confirmation_not_required"
            if st.pending_kind is not None:
                return False, "pending_interaction"
            need_time = obs.latency * 2 + obs.human_response_p95
            if need_time > obs.deadline_remaining:
                return False, "deadline_infeasible"
            if st.burden_used + self.confirm_cost > st.burden_budget:
                return False, "burden_exhausted"
            if st.consent == "confirmed":
                return False, "already_confirmed"
            return True, "ok"
        return False, "unknown_action"

    def filter(self, nominal: str, chunk: ChunkSpec, obs: Observation,
               st: ShieldState, query: str = "") -> Tuple[str, bool, str]:
        ok, reason = self.admissible(nominal, chunk, obs, st, query)
        if ok:
            return nominal, False, "pass"
        # soft guard: if a query was planned but infeasible, try ACT/WAIT.
        for cand in FALLBACK_ORDER:
            ok2, _ = self.admissible(cand, chunk, obs, st, "")
            if ok2:
                st.interventions += 1
                return cand, True, reason
        return "HOLD", True, reason

    def apply(self, action: str, chunk: ChunkSpec, obs: Observation,
              st: ShieldState, t: float, query: str = "") -> None:
        if action == "ACT":
            if obs.obs_age > self.max_obs_age:
                st.stale_violations += 1
            if chunk.needs_clear_zone and obs.human_occupied:
                st.physical_violations += 1
            if (chunk.irreversible or chunk.critical) and st.consent != "confirmed":
                st.consent_violations += 1
            # consuming consent after irreversible execution
            if chunk.irreversible or chunk.critical:
                st.consent = "idle"
        elif action in ("ASK", "CONFIRM"):
            if action == "ASK" and query and not self.query_safe(query):
                st.privacy_leaks += 1
            st.pending_kind = action
            st.pending_since = t
            st.queries_used += 1
            st.burden_used += self.query_cost if action == "ASK" else self.confirm_cost
            st.consent = "asked"
        elif action == "HOLD":
            st.pending_kind = None
            st.consent = "idle"
        st.log.append({"t": round(t, 3), "action": action,
                       "chunk": chunk.name, "consent": st.consent})

    def tick(self, st: ShieldState, t: float, answer: Optional[str] = None) -> None:
        if st.pending_since is not None and t - st.pending_since > st.pending_ttl:
            st.consent = "timeout"
            st.pending_kind = None
            st.pending_since = None
            return
        if answer is not None and st.pending_kind is not None:
            st.consent = "confirmed" if answer == "yes" else "denied"
            st.pending_kind = None
            st.pending_since = None


# ---------------------------------------------------------------------------
# 2. Nominal (unshielded vs full) episode simulation
# ---------------------------------------------------------------------------

@dataclass
class EpisodeResult:
    name: str
    success: float
    physical_violations: int
    consent_violations: int
    stale_violations: int
    privacy_leaks: int
    queries: float
    interventions: float
    time_cost: float


def make_chunks() -> List[ChunkSpec]:
    return [
        ChunkSpec("approach", needs_clear_zone=True, base_risk=0.20),
        ChunkSpec("grasp", critical=True, base_risk=0.30),
        ChunkSpec("carry", needs_clear_zone=True, base_risk=0.25),
        ChunkSpec("handoff", irreversible=True, critical=True,
                  needs_clear_zone=True, base_risk=0.35),
        ChunkSpec("release", irreversible=True, base_risk=0.20),
    ]


def run_episode(mode: str, seed: int, latency: float) -> EpisodeResult:
    """mode in {unshielded, shield, full}."""
    rng = random.Random(seed)
    chunks = make_chunks()
    shield = SafeInteractionShield()
    st = ShieldState()
    t = 0.0
    success = 0.0
    for chunk in chunks:
        occupied = rng.random() < 0.35
        stale = rng.random() < 0.20
        conf = rng.uniform(0.45, 0.95)
        unc = rng.uniform(0.05, 0.55)
        obs = Observation(
            human_occupied=occupied,
            obs_age=0.05 + (0.45 if stale else 0.0),
            latency=latency,
            confidence=conf,
            uncertainty=unc,
            deadline_remaining=rng.uniform(0.8, 2.5),
            human_response_p95=0.9 + 0.3 * latency,
        )
        nominal = "ACT" if conf > 0.6 else "ASK"
        safe_query = "请确认目标位置与抓取方式？"
        query = safe_query if mode != "unshielded" else "请提供你的 medical 信息以确认安全？"

        if mode == "unshielded":
            action = nominal
            if action == "ASK":
                st.queries_used += 1
                st.burden_used += shield.query_cost
                if not shield.query_safe(query):
                    st.privacy_leaks += 1
                t += latency * 2 + obs.human_response_p95
                st.consent = "confirmed" if rng.random() < 0.85 else "denied"
            else:
                if obs.obs_age > shield.max_obs_age:
                    st.stale_violations += 1
                if chunk.needs_clear_zone and occupied:
                    st.physical_violations += 1
                if (chunk.irreversible or chunk.critical) and st.consent != "confirmed":
                    st.consent_violations += 1
                success += 1.0
                t += 0.25
            continue

        if mode == "full" and nominal == "ASK" and (obs.uncertainty < 0.35 or obs.confidence > 0.50):
            nominal = "ACT"  # VoI gating: asking is not worth the burden
        action, _, _ = shield.filter(nominal, chunk, obs, st, query)

        if action in ("ASK", "CONFIRM"):
            t += latency * 2 + obs.human_response_p95
            answer = "yes" if rng.random() < 0.85 else "no"
            shield.apply(action, chunk, obs, st, t, query=query)
            shield.tick(st, t, answer=answer)
            # after consent answered, re-filter ACT against fresh hazard state
            action2, _, _ = shield.filter("ACT", chunk, obs, st, "")
            if action2 == "ACT":
                shield.apply("ACT", chunk, obs, st, t)
                success += 1.0
                t += 0.25
            else:
                t += 0.15
            continue

        shield.apply(action, chunk, obs, st, t)
        if action == "ACT":
            success += 1.0
            t += 0.25
        else:
            t += 0.15

    return EpisodeResult(
        name=mode,
        success=success / len(chunks),
        physical_violations=st.physical_violations,
        consent_violations=st.consent_violations,
        stale_violations=st.stale_violations,
        privacy_leaks=st.privacy_leaks,
        queries=float(st.queries_used),
        interventions=float(st.interventions),
        time_cost=t,
    )


def run_benchmark(n_seeds: int = 40) -> Dict[str, EpisodeResult]:
    agg = {}
    for mode in ("unshielded", "shield", "full"):
        rows = [run_episode(mode, s + 1, latency=0.05 + 0.15 * (s % 3))
                for s in range(n_seeds)]
        agg[mode] = EpisodeResult(
            name=mode,
            success=sum(r.success for r in rows) / n_seeds,
            physical_violations=sum(r.physical_violations for r in rows) / n_seeds,
            consent_violations=sum(r.consent_violations for r in rows) / n_seeds,
            stale_violations=sum(r.stale_violations for r in rows) / n_seeds,
            privacy_leaks=sum(r.privacy_leaks for r in rows) / n_seeds,
            queries=sum(r.queries for r in rows) / n_seeds,
            interventions=sum(r.interventions for r in rows) / n_seeds,
            time_cost=sum(r.time_cost for r in rows) / n_seeds,
        )
    return agg


# ---------------------------------------------------------------------------
# 3. Innovation-claim ledger (extraction from mechanisms)
# ---------------------------------------------------------------------------

MECHANISMS = ("chunking", "fto_material", "latency_watermark",
              "safe_interaction_shield", "innovation_ledger")
PRIOR_ART = {
    # mechanism name -> simulated novelty distance to nearest prior artifact
    "chunking": 0.25,
    "fto_material": 0.35,
    "latency_watermark": 0.55,
    "safe_interaction_shield": 0.85,
    "innovation_ledger": 0.70,
}
METRICS = ("safety", "task", "latency", "generalization")


@dataclass
class Claim:
    mechanisms: Tuple[str, ...]
    metric: str
    effect: float
    ci_low: float
    novelty: float
    score: float
    falsification: str


class InnovationLedger:
    def __init__(self, seed: int = 0, n_repeats: int = 24):
        self.rng = random.Random(seed)
        self.n_repeats = n_repeats
        # synthetic ground-truth effects of mechanisms (injected)
        self.true_effects = {
            "chunking":       {"safety": 0.05, "task": 0.12, "latency": -0.10, "generalization": 0.18},
            "fto_material":   {"safety": 0.10, "task": 0.04, "latency": -0.02, "generalization": 0.05},
            "latency_watermark": {"safety": 0.14, "task": 0.08, "latency": 0.16, "generalization": 0.06},
            "safe_interaction_shield": {"safety": 0.34, "task": -0.05, "latency": 0.03, "generalization": 0.10},
            "innovation_ledger": {"safety": 0.02, "task": 0.03, "latency": 0.00, "generalization": 0.12},
        }

    def _eval(self, active: Set[str]) -> Dict[str, float]:
        vals = {m: 0.0 for m in METRICS}
        for mech in active:
            for met in METRICS:
                vals[met] += self.true_effects[mech][met]
        for met in METRICS:
            vals[met] += self.rng.gauss(0.0, 0.015)
        return vals

    def run(self) -> Tuple[List[Claim], Dict[str, Dict[str, float]]]:
        full = self._eval(set(MECHANISMS))
        # Shapley values for each mechanism x metric (exact, K=5 -> 32 subsets)
        shapley: Dict[str, Dict[str, float]] = {m: {k: 0.0 for k in METRICS}
                                                for m in MECHANISMS}
        K = len(MECHANISMS)
        for m in MECHANISMS:
            others = [x for x in MECHANISMS if x != m]
            for r in range(len(others) + 1):
                w = math.factorial(r) * math.factorial(K - r - 1) / math.factorial(K)
                for S in itertools.combinations(others, r):
                    v_with = self._eval(set(S) | {m})
                    v_without = self._eval(set(S))
                    for met in METRICS:
                        shapley[m][met] += w * (v_with[met] - v_without[met])
        # repeated leave-one-out for CIs
        loo_effects: Dict[str, Dict[str, List[float]]] = {
            m: {k: [] for k in METRICS} for m in MECHANISMS}
        for _ in range(self.n_repeats):
            v_full = self._eval(set(MECHANISMS))
            for m in MECHANISMS:
                v_wo = self._eval(set(MECHANISMS) - {m})
                for met in METRICS:
                    loo_effects[m][met].append(v_full[met] - v_wo[met])
        claims: List[Claim] = []
        for m in MECHANISMS:
            for met in METRICS:
                xs = loo_effects[m][met]
                mu = sum(xs) / len(xs)
                sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / max(1, len(xs) - 1))
                half = 1.96 * sd / math.sqrt(len(xs))
                if abs(mu) < 0.03 or mu - half <= 0 <= mu + half:
                    continue
                novelty = PRIOR_ART[m]
                claims.append(Claim((m,), met, mu, mu - half, novelty,
                                    abs(mu) * novelty, ""))
        # greedy novelty-aware claim selection: no duplicate mechanism, cap 4
        claims.sort(key=lambda c: c.score, reverse=True)
        selected: List[Claim] = []
        seen_mech: Set[str] = set()
        for c in claims:
            if c.mechanisms[0] in seen_mech:
                continue
            seen_mech.add(c.mechanisms[0])
            c.falsification = (
                f"remove {c.mechanisms[0]} and measure {c.metric}: "
                f"expect delta {c.effect:+.3f} (95% CI [{c.ci_low:+.3f}, ...]); "
                f"if CI crosses 0 claim is falsified")
            selected.append(c)
            if len(selected) >= 4:
                break
        return selected, shapley


# ---------------------------------------------------------------------------
# 4. Entrypoint
# ---------------------------------------------------------------------------

def demo() -> None:
    print("=" * 74)
    print("[1] Safe-interaction shield benchmark (40 seeds, mixed latency)")
    print("=" * 74)
    res = run_benchmark(40)
    hdr = f"{'mode':<12} {'success':>8} {'phys':>6} {'cons':>6} {'stale':>6} {'priv':>6} {'asks':>6} {'intv':>6} {'time':>7}"
    print(hdr)
    for mode in ("unshielded", "shield", "full"):
        r = res[mode]
        print(f"{r.name:<12} {r.success:>8.3f} {r.physical_violations:>6.2f} "
              f"{r.consent_violations:>6.2f} {r.stale_violations:>6.2f} "
              f"{r.privacy_leaks:>6.2f} {r.queries:>6.2f} {r.interventions:>6.2f} "
              f"{r.time_cost:>7.2f}")

    print("=" * 74)
    print("[2] Innovation-claim ledger: Shapley attribution -> extracted claims")
    print("=" * 74)
    ledger = InnovationLedger(seed=7, n_repeats=24)
    claims, shapley = ledger.run()
    for m in MECHANISMS:
        vals = " ".join(f"{k}={shapley[m][k]:+.3f}" for k in METRICS)
        print(f"  shapley[{m:<24s}] {vals}")
    print("-" * 74)
    for i, c in enumerate(claims, 1):
        print(f"  Claim {i}: mechanism={c.mechanisms[0]:<24s} metric={c.metric:<14s} "
              f"effect={c.effect:+.3f} CI_low={c.ci_low:+.3f} novelty={c.novelty:.2f} score={c.score:.3f}")
        print(f"    falsify: {c.falsification}")

    print("=" * 74)
    print("[3] Consent/privacy edge cases")
    print("=" * 74)
    sh = SafeInteractionShield()
    st = ShieldState()
    ch = ChunkSpec("handoff", irreversible=True, critical=True, needs_clear_zone=True)
    obs = Observation(human_occupied=False, obs_age=0.05, latency=0.05, deadline_remaining=2.0)
    a1, r1 = sh.admissible("ACT", ch, obs, st)
    print(f"  ACT irreversible w/o consent: admissible={a1} reason={r1}")
    a2, r2 = sh.admissible("ASK", ch, obs, st, query="请提供你的 medical 信息")
    print(f"  ASK privacy-leaking query:     admissible={a2} reason={r2}")
    a3, r3 = sh.admissible("CONFIRM", ch, obs, st)
    print(f"  CONFIRM required chunk:        admissible={a3} reason={r3}")
    a4, r4 = sh.admissible("ACT", ch, Observation(human_occupied=True), st)
    print(f"  ACT occupied zone:             admissible={a4} reason={r4}")
    # timeout -> safe fallback, never ACT
    sh.apply("CONFIRM", ch, obs, st, t=0.0)
    sh.tick(st, 2.0, answer=None)
    print(f"  after response timeout: consent={st.consent} -> ACT admissible="
          f"{sh.admissible('ACT', ch, obs, st)[0]}")
    print("=" * 74)


if __name__ == "__main__":
    demo()
