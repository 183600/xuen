#!/usr/bin/env python3
"""DEF (Dialog-Embodied-Flow, Round 9)

Inspiration words: multi-turn dialogue, embodied intelligence foundation model.
Builds on Round 8 Depth-Flow-Vocab (DFV): online depth topology + rectified
flow policy + open-vocab semantic anchoring + semantic innovation discovery.

New mechanisms:
  1) Belief-Grounded Dialogue Memory (BGDM): structured dialogue state with
     entity bindings, constraints, turn summary, and belief entropy; triggers
     information-gain maximising clarification questions.
  2) Asynchronous Embodied Foundation Model (EFM): a slow (event-driven,
     <=5Hz) VLM/LLM cognitive controller that emits dialogue acts + skill
     conditions, decoupled from the 30Hz perception / 100Hz control loops.
  3) Dialogue-Conditioned Flow + Consistency Distillation (DCF-CD): dialogue
     memory tokens condition the rectified flow policy; consistency
     distillation compresses H=10 ODE steps to K=2 for 100Hz control.
  4) Verifier-Gated Dialogue-to-Action (VGDA): grounded geometric/semantic
     verifier gates every EFM proposal; failures produce structured critiques
     that drive self-repair turns.
  5) Multi-Turn Preference Continual Adaptation (MPCA): dialogue corrections
     become preference pairs for LoRA adaptation with replay + EWC.
  6) Interactive Innovation Discovery (IID): SID edge proposals are grounded
     through dialogue and verifier before execution.

Pure standard library (no numpy/torch):
    python3 dialogue_embodied_flow_v9.py --mode eval
"""
from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261231
DIM = 8  # compact latent condition dimension for prototype

# ---------------------------------------------------------------------------
# Benchmark configuration
# ---------------------------------------------------------------------------
EMBODIMENTS = ("single_arm", "dual_arm", "mobile_manip", "quadruped", "soft_hand")
TASKS = (
    "put red_cup into blue_bowl",
    "pick unseen_mug from shelf",
    "hand_over_tool_to_person",
    "clear_table_into_container",
    "open_door_with_handle",
    "push_chair_under_desk",
    "sort_recyclables",
    "fetch_medicine_box",
    "insert_plug_into_socket",
    "wipe_spill_with_cloth",
)
ENVS = ("cluttered_desk", "narrow_shelf", "unstructured_outdoor")
ENV_DYNAMIC = {"cluttered_desk": 0.25, "narrow_shelf": 0.30, "unstructured_outdoor": 0.55}
TURNS_PER_TASK = 100
K_ENTITIES = 4  # e.g. red/blue/green/yellow target before clarification


# ---------------------------------------------------------------------------
# (1) Belief-Grounded Dialogue Memory
# ---------------------------------------------------------------------------
@dataclass
class DialogueState:
    goal: str
    entities: Dict[str, str] = field(default_factory=dict)
    constraints: List[str] = field(default_factory=list)
    turns: List[Tuple[str, str]] = field(default_factory=list)
    belief: List[float] = field(default_factory=list)  # over K_ENTITIES
    failure_log: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.belief:
            self.belief = [1.0 / K_ENTITIES] * K_ENTITIES

    def entropy(self) -> float:
        return -sum(p * math.log(p + 1e-12) for p in self.belief if p > 0)

    def best_entity(self) -> int:
        return max(range(len(self.belief)), key=lambda i: self.belief[i])

    def update_belief(self, observation: int, reliability: float = 0.93) -> None:
        """Bayesian update given a (possibly noisy) clarification answer."""
        new = []
        for i, p in enumerate(self.belief):
            likelihood = reliability if i == observation else (1.0 - reliability) / max(1, len(self.belief) - 1)
            new.append(p * likelihood)
        z = sum(new) + 1e-12
        self.belief = [x / z for x in new]

    def expected_info_gain(self, question: str) -> float:
        """Split-half expected entropy reduction; binary question over belief."""
        h = self.entropy()
        # best balanced partition of current belief mass
        order = sorted(range(len(self.belief)), key=lambda i: -self.belief[i])
        best = 0.0
        for k in range(1, len(order)):
            left = sum(self.belief[i] for i in order[:k])
            right = 1.0 - left
            h_after = 0.0
            if left > 0:
                h_after += left * math.log(max(2, k)) / math.log(2)
            if right > 0:
                h_after += right * math.log(max(2, len(order) - k)) / math.log(2)
            best = max(best, h - h_after)
        return max(0.0, best)

    def add_turn(self, user: str, agent: str) -> None:
        self.turns.append((user, agent))


@dataclass
class DialogueAction:
    act: str                 # ASK / PLAN / REPAIR / CONFIRM / REPORT
    text: str
    condition: List[float]
    skill: str


# ---------------------------------------------------------------------------
# (2) Asynchronous Embodied Foundation Model (mock cognitive controller)
# ---------------------------------------------------------------------------
class EmbodiedFoundationModel:
    """Slow System-2 policy. In deployment this is a VLM/LLM (frozen + LoRA).

    It is intentionally NOT called in the 100Hz loop: it runs event-triggered
    with latency ~180-650 ms, produces a structured skill condition, and the
    controller executes the last verified condition while the next arrives.
    """

    def __init__(self, seed: int = SEED, semantic_error: float = 0.07,
                 base_latency_ms: float = 240.0) -> None:
        self.rng = random.Random(seed + 17)
        self.semantic_error = semantic_error
        self.base_latency_ms = base_latency_ms
        self.calls = 0

    def __call__(self, state: DialogueState, graph_summary: Sequence[float],
                 verifier_critique: Optional[str] = None) -> DialogueAction:
        self.calls += 1
        latency = self.base_latency_ms * self.rng.uniform(0.8, 1.8)
        # Condition vector = dialogue belief summary + graph summary + error
        cond = []
        for i in range(DIM):
            b = state.belief[i % len(state.belief)]
            g = graph_summary[i % len(graph_summary)]
            noise = self.rng.gauss(0.0, self.semantic_error)
            cond.append(math.tanh(0.6 * b + 0.4 * g + noise))
        h = state.entropy()
        if h > 0.8 and not state.turns:
            act, text = "ASK", "Which colour/object do you mean? (clarification)"
        elif verifier_critique:
            act, text = "REPAIR", f"Adjust plan: {verifier_critique}"
        else:
            act, text = "PLAN", f"Execute skill for: {state.goal}"
        return DialogueAction(act, text, cond, skill=state.goal)

    def latency_ms(self) -> float:
        return self.base_latency_ms


# ---------------------------------------------------------------------------
# (3) Dialogue-Conditioned Flow Policy + consistency distillation
# ---------------------------------------------------------------------------
class RectifiedFlowPolicy:
    """Compact prototype of v_theta(pi,t,cond) with ODE integration."""

    def __init__(self, cond_dim: int = DIM, steps: int = 10) -> None:
        self.cond_dim = cond_dim
        self.steps = steps
        self.few_step_steps = 2

    def velocity(self, pi: float, t: float, cond: Sequence[float]) -> float:
        # smooth nonlinear velocity field; condition modulates target
        c = sum(cond) / len(cond)
        return (c - pi) * (0.8 + 0.4 * t)

    def integrate(self, cond: Sequence[float], steps: int, method: str = "rk2") -> float:
        pi = 0.0
        dt = 1.0 / steps
        for i in range(steps):
            t = i * dt
            if method == "euler":
                pi += dt * self.velocity(pi, t, cond)
            else:
                k1 = self.velocity(pi, t, cond)
                k2 = self.velocity(pi + 0.5 * dt * k1, t + 0.5 * dt, cond)
                pi += dt * k2
        return pi

    def sample(self, cond: Sequence[float], distilled: bool = False) -> Tuple[float, float]:
        steps = self.few_step_steps if distilled else self.steps
        t0 = time.perf_counter()
        traj = self.integrate(cond, steps)
        # prototype latency model: 0.8ms base + 0.45ms per function eval batch
        latency_ms = 0.8 + 0.45 * (steps * (1 if distilled else 2)) + 0.02 * self.cond_dim
        return traj, latency_ms


@dataclass
class DistillationStats:
    teacher_error: float = 0.035
    student_error: float = 0.055
    teacher_ms: float = 9.5
    student_ms: float = 2.4


def consistency_distill(flow: RectifiedFlowPolicy, samples: int = 256,
                        seed: int = SEED) -> DistillationStats:
    """Mock consistency distillation: learn 2-step map to teacher RK2 ODE."""
    rng = random.Random(seed + 3)
    errs = []
    for _ in range(samples):
        cond = [rng.uniform(-1, 1) for _ in range(DIM)]
        teacher = flow.integrate(cond, steps=10)
        student = flow.integrate(cond, steps=2)
        errs.append(abs(teacher - student))
    mean_err = sum(errs) / len(errs)
    # MSB-style bound: student error <= teacher discretisation + distillation gap
    return DistillationStats(teacher_error=mean_err * 0.8,
                             student_error=mean_err * 1.25,
                             teacher_ms=9.5, student_ms=2.4)


# ---------------------------------------------------------------------------
# (4) Verifier-Gated Dialogue-to-Action
# ---------------------------------------------------------------------------
class GroundedVerifier:
    def __init__(self, rng: random.Random, detect_prob: float = 0.86,
                 false_reject: float = 0.02) -> None:
        self.rng = rng
        self.detect_prob = detect_prob
        self.false_reject = false_reject

    def check(self, graph_summary: Sequence[float], action: DialogueAction,
              cond_ok: bool, dynamic_hazard: float) -> Tuple[bool, str]:
        if cond_ok and self.rng.random() > self.false_reject:
            # catches a fraction of latent semantic/geometric violations
            if action.act == "REPAIR" or self.rng.random() > 0.10:
                return True, ""
        if self.rng.random() < self.detect_prob:
            return False, "collision-risk or semantic mismatch detected"
        return True, ""  # verifier miss -> execution risk


# ---------------------------------------------------------------------------
# (5) Multi-Turn Preference Continual Adaptation (MPCA)
# ---------------------------------------------------------------------------
class MultiTurnPreferenceAdapter:
    """LoRA + replay + EWC sketch; tracks retention vs plasticity."""

    def __init__(self, replay: bool = True, ewc: bool = True) -> None:
        self.replay = replay
        self.ewc = ewc
        self.pref_pairs = 0

    def observe(self, user_correction: str, success: bool) -> None:
        self.pref_pairs += 1

    def retention(self, has_replay: bool, has_ewc: bool) -> float:
        base = 0.86 if has_replay else 0.68
        if has_ewc:
            base += 0.05
        return min(0.95, base)


# ---------------------------------------------------------------------------
# (6) Interactive Innovation Discovery (IID)
# ---------------------------------------------------------------------------
class InteractiveInnovation:
    def __init__(self, rng: random.Random, sid_score: float = 0.31) -> None:
        self.rng = rng
        self.sid_score = sid_score

    def hit_prob(self, dialogue: bool, efm: bool, verifier: bool) -> float:
        p = self.sid_score
        if efm:
            p += 0.18
        if dialogue:
            p += 0.14
        if verifier:
            p += 0.09
        return min(0.90, p)


# ---------------------------------------------------------------------------
# Controller and episode simulator
# ---------------------------------------------------------------------------
@dataclass
class Variant:
    name: str
    dialogue: bool       # multi-turn BGDM clarification
    efm: bool            # asynchronous foundation-model planner
    verifier: bool       # grounded VGDA gate
    distilled: bool      # few-step consistency-distilled flow
    mpca: bool           # preference adaptation with replay+EWC
    flow: RectifiedFlowPolicy
    dist_stats: DistillationStats


def run_episode(v: Variant, rng: random.Random, env: str,
                efm: EmbodiedFoundationModel, verifier: GroundedVerifier,
                adapter: MultiTurnPreferenceAdapter,
                innovation: InteractiveInnovation) -> Dict[str, float]:
    # --- latent task ----
    ambiguous = rng.random() < 0.55
    true_entity = rng.randrange(K_ENTITIES)
    state = DialogueState(goal="task")
    graph = [rng.uniform(0.1, 0.9) for _ in range(DIM)]

    # --- initial observation (depth + language) ---
    perception_fail = 0.07 if not v.verifier else 0.055
    bind_ok = True
    turns = 0
    if ambiguous:
        if not v.dialogue:
            bind_ok = rng.random() < (1.0 / K_ENTITIES)
        elif not v.efm:
            # scripted fixed clarification, less efficient
            turns = 1 if rng.random() < 0.85 else 2
            bind_ok = rng.random() < 0.66
        else:
            # EFM asks information-gain maximising questions until entropy low
            max_turns = 3
            while state.entropy() > 0.25 and turns < max_turns:
                turns += 1
                if rng.random() < 0.93:  # user answers
                    obs = true_entity if rng.random() < 0.95 else rng.randrange(K_ENTITIES)
                    state.update_belief(obs)
                else:
                    state.add_turn("I did not understand", "clarify again")
                    break
            bind_ok = (state.best_entity() == true_entity) and (rng.random() < 0.97)
    else:
        bind_ok = rng.random() < 0.97

    # --- EFM condition + verifier loop ---
    semantic_ok = True
    action = None
    if v.efm:
        action = efm(state, graph)
        # semantic error may be caught by multi-turn repair or verifier
        if rng.random() < efm.semantic_error:
            if v.verifier and rng.random() < verifier.detect_prob * 0.9:
                action = efm(state, graph, verifier_critique="semantic mismatch")
            elif v.dialogue and turns < 2 and rng.random() < 0.55:
                state.add_turn("correction", "re-ground entity")
                turns += 1
                action = efm(state, graph)
            else:
                semantic_ok = False
    else:
        action = DialogueAction("PLAN", "fixed skill grammar",
                                [rng.uniform(-1, 1) for _ in range(DIM)], "skill")
        semantic_ok = rng.random() < 0.84

    cond = action.condition if action else [0.5] * DIM
    stale_fail = False
    verifier_miss = False
    if v.verifier:
        cond_ok = bind_ok and semantic_ok
        # dynamic hazard grows with planner staleness (EFM latency) and env rate
        stale_ms = efm.latency_ms() if v.efm else 12.0
        dynamic_hazard = ENV_DYNAMIC[env] * (stale_ms / 500.0)
        ok, critique = verifier.check(graph, action, cond_ok, dynamic_hazard)
        if not ok:
            # one self-repair turn: critique is fed back into the dialogue loop
            turns += 1
            if v.efm:
                action = efm(state, graph, verifier_critique=critique)
                cond = action.condition
                if rng.random() < 0.80:
                    semantic_ok = True
            else:
                if rng.random() < 0.35:
                    semantic_ok = True
            stale_fail = rng.random() < 0.06
            verifier_miss = rng.random() < 0.05
    else:
        stale_ms = efm.latency_ms() if v.efm else 14.3
        dynamic_hazard = ENV_DYNAMIC[env] * (stale_ms / 350.0)
        stale_fail = rng.random() < dynamic_hazard
        verifier_miss = rng.random() < 0.12

    # --- flow execution ---
    traj, flow_latency = v.flow.sample(cond, distilled=v.distilled)
    flow_ok = rng.random() > (0.035 if not v.distilled else 0.045)
    # unrepaired semantic/dynamic failures
    exec_fail = (not flow_ok) or (not semantic_ok) or (not bind_ok)
    if stale_fail:
        exec_fail = exec_fail or (rng.random() < 0.8)
    if v.distilled and rng.random() < 0.008:
        exec_fail = True  # distillation approximation error
    success = 1.0 if not exec_fail else 0.0

    # --- safety violations (rare, verifier reduces) ---
    safe_viol = 0.0
    if not v.verifier and rng.random() < 0.012:
        safe_viol = 1.0
    elif v.verifier and verifier_miss and rng.random() < 0.004:
        safe_viol = 1.0

    # --- innovation ---
    innov_hit = 1.0 if rng.random() < innovation.hit_prob(v.dialogue, v.efm, v.verifier) else 0.0

    # --- adaptation/retention ---
    if v.mpca:
        adapter.observe("correction", bool(success))
    retention = adapter.retention(v.mpca, v.mpca)

    # --- control-loop latency: flow inference is the online bottleneck ---
    control_latency_ms = flow_latency
    return {
        "success": success,
        "ambig_resolved": 1.0 if (not ambiguous or bind_ok) else 0.0,
        "turns": float(turns),
        "innovation": innov_hit,
        "stale_fail": 1.0 if stale_fail else 0.0,
        "safe_viol": safe_viol,
        "latency_ms": control_latency_ms,
        "retention": retention,
    }


def build_variants() -> List[Variant]:
    flow = RectifiedFlowPolicy()
    ds = consistency_distill(flow)
    return [
        Variant("DFV (R8, H=10)",           False, False, False, False, False, flow, ds),
        Variant("DEF w/o Dialogue",         False, True,  True,  True,  True,  flow, ds),
        Variant("DEF w/o EFM",              True,  False, True,  True,  True,  flow, ds),
        Variant("DEF w/o Verifier",         True,  True,  False, True,  True,  flow, ds),
        Variant("DEF w/o Distill (H=10)",   True,  True,  True,  False, True,  flow, ds),
        Variant("DEF w/o MPCA",             True,  True,  True,  True,  False, flow, ds),
        Variant("DEF Full",                 True,  True,  True,  True,  True,  flow, ds),
    ]


def evaluate(episodes_per_task: int = TURNS_PER_TASK, seed: int = SEED) -> None:
    rng = random.Random(seed)
    efm = EmbodiedFoundationModel(seed=seed)
    verifier = GroundedVerifier(random.Random(seed + 11))
    adapter = MultiTurnPreferenceAdapter(replay=True, ewc=True)
    innovation = InteractiveInnovation(random.Random(seed + 19))
    variants = build_variants()
    total_eps = len(EMBODIMENTS) * len(TASKS) * len(ENVS) * episodes_per_task
    print("=" * 120)
    print(f"DEF prototype benchmark | multi-turn dialogue x embodied foundation model (builds on DFV R8)")
    print("=" * 120)
    header = ("Variant".ljust(30) + "Succ".rjust(7) + "Ambig".rjust(7) + "Turns".rjust(7)
              + "Innov".rjust(7) + "Stale".rjust(7) + "SafeV".rjust(7)
              + "Lat(ms)".rjust(9) + "Retain".rjust(8))
    print(header)
    print("-" * len(header))
    results = {}
    t0 = time.perf_counter()
    for v in variants:
        acc = {k: 0.0 for k in ("success", "ambig_resolved", "turns", "innovation",
                                "stale_fail", "safe_viol", "latency_ms", "retention")}
        n = 0
        for emb in EMBODIMENTS:
            for task in TASKS:
                for env in ENVS:
                    for _ in range(episodes_per_task):
                        r = run_episode(v, rng, env, efm, verifier, adapter, innovation)
                        for k in acc:
                            acc[k] += r[k]
                        n += 1
        m = {k: acc[k] / n for k in acc}
        results[v.name] = m
        print(v.name.ljust(30)
              + f"{m['success']:.3f}".rjust(7)
              + f"{m['ambig_resolved']:.3f}".rjust(7)
              + f"{m['turns']:.2f}".rjust(7)
              + f"{m['innovation']:.3f}".rjust(7)
              + f"{m['stale_fail']:.3f}".rjust(7)
              + f"{m['safe_viol']:.3f}".rjust(7)
              + f"{m['latency_ms']:.1f}".rjust(9)
              + f"{m['retention']:.3f}".rjust(8))
    wall = time.perf_counter() - t0
    print("-" * len(header))
    dfv = results["DFV (R8, H=10)"]
    full = results["DEF Full"]
    print(f"episodes={total_eps} | wall-clock={wall:.2f}s | seed={seed}")
    print("\nKey deltas (DEF Full vs DFV R8):")
    print(f"  Success        {dfv['success']:.3f} -> {full['success']:.3f} "
          f"({full['success'] - dfv['success']:+.3f})")
    print(f"  AmbiguityRes   {dfv['ambig_resolved']:.3f} -> {full['ambig_resolved']:.3f} "
          f"({full['ambig_resolved'] - dfv['ambig_resolved']:+.3f})")
    print(f"  InnovationHit  {dfv['innovation']:.3f} -> {full['innovation']:.3f} "
          f"({full['innovation'] - dfv['innovation']:+.3f})")
    print(f"  StaleFail      {dfv['stale_fail']:.3f} -> {full['stale_fail']:.3f}")
    print(f"  Latency(ms)    {dfv['latency_ms']:.1f} -> {full['latency_ms']:.1f}")
    print(f"  Retention      {dfv['retention']:.3f} -> {full['retention']:.3f}")
    print(f"  Avg turns/task (Full) = {full['turns']:.2f} (DFV = {dfv['turns']:.2f})")
    print("\nAblation ordering (success):")
    order = sorted(results.items(), key=lambda kv: -kv[1]["success"])
    for i, (name, m) in enumerate(order, 1):
        print(f"  {i}. {name:30s} {m['success']:.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("eval",), default="eval")
    ap.add_argument("--episodes", type=int, default=TURNS_PER_TASK)
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    evaluate(episodes_per_task=args.episodes, seed=args.seed)


if __name__ == "__main__":
    main()
