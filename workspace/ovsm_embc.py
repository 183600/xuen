"""OVSM-EMBC: Open-Vocabulary State-Machine Embodied Behavioral Controller.

Round artifact: open-vocabulary event grounding + conformal abstention +
typed state machine with an explicit UNKNOWN/ASK state.  Standalone synthetic
self-check (numpy only).  Run:
    PYTHONPATH=.pylibs python ovsm_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple, Callable
import numpy as np

# ---------------------------------------------------------------------------
# 1. Open-vocabulary embedding space and conformal grounder
# ---------------------------------------------------------------------------

CANONICAL_EVENTS = [
    "reach_target",
    "grasp_success",
    "carry_complete",
    "place_ok",
    "handoff_complete",
    "release_ok",
]

SYNONYMS = {
    "reach_target": "move_to_object",
    "grasp_success": "grip_and_lift",
    "carry_complete": "transport_object",
    "place_ok": "deposit_on_target",
    "handoff_complete": "transfer_to_person",
    "release_ok": "let_go_safely",
}

DIM = 10


def build_prototypes(seed: int = 7) -> Dict[str, np.ndarray]:
    """Build unit prototypes with controlled semantic correlations.

    Baseline pairwise cosine = 0.25 (shared task context); adjacent task
    stages have cosine = 0.70 (semantic overlap).  This creates realistic
    ambiguity between neighbouring events.
    """
    n = len(CANONICAL_EVENTS)
    gram = np.full((n, n), 0.25)
    np.fill_diagonal(gram, 1.0)
    for i in range(n - 1):
        gram[i, i + 1] = gram[i + 1, i] = 0.70
    eigval, eigvec = np.linalg.eigh(gram)
    eigval = np.clip(eigval, 0.0, None)
    coords = eigvec * np.sqrt(eigval)          # (n, n), coords @ coords.T = gram
    anchor = np.zeros((n, DIM))
    anchor[:, :n] = coords
    # small orthogonal component so all prototypes span only n of DIM dims
    protos = {name: anchor[i] for i, name in enumerate(CANONICAL_EVENTS)}
    return protos


def _unit(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v) + 1e-12)



def obs_known(protos: Dict[str, np.ndarray], label: str,
              rng: np.random.Generator, sigma: float = 0.25) -> np.ndarray:
    return _unit(protos[label] + sigma * _unit(rng.normal(size=DIM)))


def obs_synonym(protos: Dict[str, np.ndarray], label: str,
                rng: np.random.Generator, sigma: float = 0.35) -> np.ndarray:
    """A paraphrased surface form: embedding close to the canonical prototype."""
    return _unit(protos[label] + sigma * _unit(rng.normal(size=DIM)))


def obs_ambiguous(protos: Dict[str, np.ndarray], label_a: str, label_b: str,
                  rng: np.random.Generator, noise: float = 0.08) -> np.ndarray:
    return _unit(protos[label_a] + protos[label_b]
                 + noise * _unit(rng.normal(size=DIM)))


def obs_novel(protos: Dict[str, np.ndarray], rng: np.random.Generator) -> np.ndarray:
    """A genuinely out-of-vocabulary observation: orthogonal to all prototypes."""
    basis = np.stack([protos[label] for label in CANONICAL_EVENTS], axis=0)  # (n, DIM)
    v = rng.normal(size=DIM)
    # project out span of prototypes
    proj = basis.T @ (basis @ v)
    v = _unit(v - proj + 1e-3 * _unit(rng.normal(size=DIM)))
    return v


class ConformalGrounder:
    """Split-conformal open-vocabulary grounder with novelty abstention.

    Nonconformity of observation x for label y:
        s(x, y) = 1 - cosine(x, g(y)).
    Prediction set C(x) = {y : s(x, y) <= q_hat}, where q_hat is the
    finite-sample (1 - alpha) conformal quantile of calibration scores of the
    true labels.  C(x) is empty -> novel/out-of-vocabulary; |C(x)| > 1 -> ambiguous.
    """

    def __init__(self, prototypes: Dict[str, np.ndarray],
                 alpha: float = 0.05):
        self.prototypes = prototypes
        self.alpha = alpha
        self.labels = list(prototypes.keys())
        self.P = np.stack([prototypes[l] for l in self.labels], axis=0)
        self.q_hat: float = float("inf")
        self.n_cal: int = 0

    def scores(self, x: np.ndarray) -> np.ndarray:
        x = _unit(x)
        sims = self.P @ x
        return 1.0 - sims

    def calibrate(self, cal_obs: Sequence[np.ndarray],
                  cal_true: Sequence[str]) -> float:
        scores = np.array([self.scores(x)[self.labels.index(y)]
                           for x, y in zip(cal_obs, cal_true)])
        n = len(scores)
        k = int(np.ceil((n + 1) * (1.0 - self.alpha)))
        sorted_scores = np.sort(scores)
        self.q_hat = float(sorted_scores[min(k - 1, n - 1)]) if k <= n else float("inf")
        self.n_cal = n
        return self.q_hat

    def prediction_set(self, x: np.ndarray) -> List[str]:
        s = self.scores(x)
        return [self.labels[i] for i in range(len(self.labels))
                if s[i] <= self.q_hat + 1e-12]

    def point_prediction(self, x: np.ndarray) -> str:
        s = self.scores(x)
        return self.labels[int(np.argmin(s))]

    def novelty(self, x: np.ndarray) -> float:
        return float(np.min(self.scores(x)))

    def set_contains_true(self, x: np.ndarray, y: str) -> bool:
        return y in self.prediction_set(x)


# ---------------------------------------------------------------------------
# 2. Typed open-vocabulary state machine with explicit UNKNOWN state
# ---------------------------------------------------------------------------

@dataclass
class StepResult:
    state: str
    status: str
    committed: bool
    prediction_set: List[str] = field(default_factory=list)
    next_state: Optional[str] = None


class OVSM:
    """Open-vocabulary event state machine.

    Commit rule (safe):
        Pset != empty
        and Pset subset of valid events at the current state
        and all labels in Pset lead to the same next state.
    Otherwise abstain: empty -> UNKNOWN/HOLD, non-subset or multi-next -> ASK/AMBIGUOUS.
    """

    def __init__(self, grounder: ConformalGrounder,
                 transitions: Dict[str, Dict[str, str]],
                 start: str = "start", accept: str = "done"):
        self.grounder = grounder
        self.transitions = transitions   # state -> {event_label: next_state}
        self.start = start
        self.accept = accept

    def step(self, state: str, obs: np.ndarray) -> StepResult:
        pset = self.grounder.prediction_set(obs)
        if not pset:
            return StepResult(state, "UNKNOWN_HOLD", False, pset)
        valid = self.transitions.get(state, {})
        if not set(pset).issubset(valid.keys()):
            # includes an event that is not executable from current state
            # (novel, out-of-order, or ambiguous with invalid label)
            return StepResult(state, "AMBIGUOUS_ASK", False, pset)
        next_states = {valid[e] for e in pset}
        if len(next_states) == 1:
            nxt = next_states.pop()
            return StepResult(nxt, "COMMIT", True, pset, nxt)
        return StepResult(state, "AMBIGUOUS_ASK", False, pset)


class ClosedSetController:
    """Baseline B1: closed-vocabulary exact surface match, no open-vocab grounding."""

    def __init__(self, transitions: Dict[str, Dict[str, str]], start: str = "start"):
        self.transitions = transitions
        self.start = start

    def step(self, state: str, surface: Optional[str] = None) -> StepResult:
        valid = self.transitions.get(state, {})
        if surface in valid:
            nxt = valid[surface]
            return StepResult(nxt, "COMMIT", True, [surface], nxt)
        return StepResult(state, "UNKNOWN_HOLD", False, [surface] if surface else [])


class OpenVocabArgmaxController:
    """Baseline B2: open-vocab nearest-neighbor point prediction, no abstention.

    Given the current state, it chooses the closest valid transition label
    (a naive open-vocabulary system that forces a closed-schema decision).
    """

    def __init__(self, grounder: ConformalGrounder,
                 transitions: Dict[str, Dict[str, str]], start: str = "start"):
        self.grounder = grounder
        self.transitions = transitions
        self.start = start

    def step(self, state: str, obs: np.ndarray) -> StepResult:
        valid = self.transitions.get(state, {})
        if not valid:
            return StepResult(state, "UNKNOWN_HOLD", False, [])
        # nearest valid label by cosine similarity
        labels = list(valid.keys())
        P = np.stack([self.grounder.prototypes[l] for l in labels], axis=0)
        sims = P @ _unit(obs)
        pred = labels[int(np.argmax(sims))]
        nxt = valid[pred]
        return StepResult(nxt, "COMMIT", True, [pred], nxt)


# ---------------------------------------------------------------------------
# 3. Instruction -> open-vocabulary state machine compilation
# ---------------------------------------------------------------------------

@dataclass
class Slot:
    name: str
    text: str
    grounded: bool = True


@dataclass
class CompileResult:
    ok: bool
    schema: str
    slots: List[Slot]
    unresolved: List[str]
    transitions: Dict[str, Dict[str, str]]
    notes: str


class InstructionCompiler:
    """Template library + open-vocabulary slot grounding + guard verification.

    A compiled automaton is accepted only if every transition has (i) a
    grounded event label and (ii) a verifier predicate registered for its
    schema type.  Unbound / unverifiable open-vocabulary relations are kept as
    UNKNOWN slots and force ASK/HOLD rather than silent execution.
    """

    SCHEMAS: Dict[str, Dict[str, str]] = {
        "pick_place": {
            "start": {"reach_target": "reached"},
            "reached": {"grasp_success": "grasped"},
            "grasped": {"carry_complete": "carried"},
            "carried": {"place_ok": "placed"},
        },
        "handoff": {
            "placed": {"handoff_complete": "handed"},
            "handed": {"release_ok": "done"},
        },
    }

    VERIFIERS = {
        "reach_target": "in_reach(object)",
        "grasp_success": "grip_force_ok(object)",
        "carry_complete": "object_at_goal(object, target)",
        "place_ok": "pose_and_force_ok(object, target)",
        "handoff_complete": "handoff_ok(object, recipient)",
        "release_ok": "release_ok(object, recipient)",
    }

    def compile(self, instruction: str,
                slots: Dict[str, Slot]) -> CompileResult:
        inst = instruction.lower()
        has_pick = any(k in inst for k in ["拿", "抓", "pick", "grasp", "取"])
        has_place = any(k in inst for k in ["放", "place", "deposit", "置"])
        has_handoff = any(k in inst for k in ["交", "递", "handoff", "hand", "给"])
        # unsupported compositional verb detected explicitly
        unsupported = any(k in inst for k in ["同时", "simultaneous", "并排清空"])
        unresolved = [s.name for s in slots.values() if not s.grounded]
        if unsupported:
            return CompileResult(False, "UNSUPPORTED", list(slots.values()),
                                 unresolved + ["instruction"], {}, "compositional scope not typed")
        if not ((has_pick and has_place) or has_handoff):
            return CompileResult(False, "UNSUPPORTED", list(slots.values()),
                                 unresolved + ["instruction"], {}, "no matching schema")
        trans: Dict[str, Dict[str, str]] = {}
        for s, edges in self.SCHEMAS["pick_place"].items():
            trans.setdefault(s, {}).update(edges)
        if has_handoff:
            for s, edges in self.SCHEMAS["handoff"].items():
                trans.setdefault(s, {}).update(edges)
        else:
            trans.setdefault("placed", {})["release_ok"] = "done"
        # every transition needs a registered verifier
        unverifiable = [e for edges in trans.values() for e in edges
                        if e not in self.VERIFIERS]
        if unverifiable:
            return CompileResult(False, "UNVERIFIABLE", list(slots.values()),
                                 unresolved + unverifiable, trans,
                                 "guard missing from verifier registry")
        if unresolved:
            return CompileResult(False, "UNRESOLVED_SLOTS", list(slots.values()),
                                 unresolved, trans,
                                 "open-vocabulary slot must be grounded/asked first")
        schema = "pick_place_handoff" if has_handoff else "pick_place"
        return CompileResult(True, schema, list(slots.values()), [], trans,
                             "all guards grounded and verifiable")


# ---------------------------------------------------------------------------
# 4. Synthetic experiment: open vocabulary vs closed set vs naive argmax
# ---------------------------------------------------------------------------

def build_ovsm_transitions() -> Dict[str, Dict[str, str]]:
    return {
        "start": {"reach_target": "reached"},
        "reached": {"grasp_success": "grasped"},
        "grasped": {"carry_complete": "carried"},
        "carried": {"place_ok": "placed"},
        "placed": {"handoff_complete": "handed"},
        "handed": {"release_ok": "done"},
    }



def run_episode(controller_kind: str, grounder: ConformalGrounder,
                transitions: Dict[str, Dict[str, str]],
                rng: np.random.Generator, protos: Dict[str, np.ndarray],
                paraphrase_prob: float = 0.5,
                n_distractors: int = 2) -> Dict[str, float]:
    n_advance = len(CANONICAL_EVENTS)
    # build event timeline with distractors inserted randomly
    timeline: List[Tuple[str, str]] = []  # (kind, label/surface)
    for lab in CANONICAL_EVENTS:
        timeline.append(("advance", lab))
    for _ in range(n_distractors):
        pos = int(rng.integers(1, len(timeline)))
        kind = "novel" if rng.random() < 0.5 else "ambiguous"
        timeline.insert(pos, (kind, ""))
    # assign observation variants to advance events
    events = []
    for kind, lab in timeline:
        if kind == "advance":
            use_syn = rng.random() < paraphrase_prob
            if use_syn:
                surface = SYNONYMS[lab]
                obs = obs_synonym(protos, lab, rng)
            else:
                surface = lab
                obs = obs_known(protos, lab, rng)
            events.append(("advance", lab, surface, obs))
        elif kind == "novel":
            obs = obs_novel(protos, rng)
            events.append(("distractor", "unexpected_event", "unexpected_event", obs))
        else:
            i = int(rng.integers(0, len(CANONICAL_EVENTS)))
            j = min(i + 1, len(CANONICAL_EVENTS) - 1)
            if i == j:
                j = max(0, i - 1)
            obs = obs_ambiguous(protos, CANONICAL_EVENTS[i], CANONICAL_EVENTS[j], rng)
            events.append(("distractor", "ambiguous_event", "ambiguous_event", obs))

    if controller_kind == "closed":
        ctrl = ClosedSetController(transitions)
    elif controller_kind == "argmax":
        ctrl = OpenVocabArgmaxController(grounder, transitions)
    else:
        ctrl = OVSM(grounder, transitions)

    state = "start"
    committed = 0
    wrong = 0
    unsafe = 0
    abstain = 0
    for kind, true_label, surface, obs in events:
        if controller_kind == "closed":
            res = ctrl.step(state, surface=surface)
        else:
            res = ctrl.step(state, obs)
        if res.committed:
            committed += 1
            # correct transition iff this was an advance event and next state matches
            if kind == "advance":
                expected_next = transitions[state].get(true_label)
                if expected_next is None or res.next_state != expected_next:
                    wrong += 1
                state = res.next_state
            else:
                unsafe += 1
                state = res.next_state
        else:
            abstain += 1
            if kind == "advance":
                # missed required advance: task cannot complete
                pass
    completed = 1.0 if state == "done" and wrong == 0 and unsafe == 0 else 0.0
    return {
        "completed": completed,
        "committed": committed,
        "wrong": wrong,
        "unsafe": unsafe,
        "abstain": abstain,
        "final_state": state,
    }


def evaluate_grounder(grounder: ConformalGrounder,
                      protos: Dict[str, np.ndarray],
                      rng: np.random.Generator,
                      n_test: int = 500) -> Dict[str, float]:
    labels = list(protos.keys())
    covered = 0
    set_sizes = []
    for _ in range(n_test):
        lab = labels[int(rng.integers(0, len(labels)))]
        x = obs_known(protos, lab, rng, sigma=0.5)
        pset = grounder.prediction_set(x)
        covered += int(lab in pset)
        set_sizes.append(len(pset))
    return {
        "empirical_coverage": covered / n_test,
        "avg_set_size": float(np.mean(set_sizes)),
        "target_coverage": 1.0 - grounder.alpha,
        "q_hat": grounder.q_hat,
    }


def demo() -> None:
    rng = np.random.default_rng(2026)
    protos = build_prototypes()
    transitions = build_ovsm_transitions()

    print("=" * 72)
    print("[1] 开放词汇 grounding 原型语义矩阵（相邻事件余弦 0.70，其余 0.25）")
    P = np.stack([protos[l] for l in CANONICAL_EVENTS])
    G = P @ P.T
    print("  cosine(row0, all):", np.round(G[0], 3).tolist())

    # ---- conformal calibration ----
    grounder = ConformalGrounder(protos, alpha=0.05)
    n_cal = 400
    cal_obs, cal_true = [], []
    for _ in range(n_cal):
        lab = CANONICAL_EVENTS[int(rng.integers(0, len(CANONICAL_EVENTS)))]
        cal_obs.append(obs_known(protos, lab, rng, sigma=0.5))
        cal_true.append(lab)
    q = grounder.calibrate(cal_obs, cal_true)
    print("\n[2] 分裂共形校准（alpha=0.05, n_cal=400）")
    print(f"  q_hat = {q:.4f}  -> 接受阈值 cosine >= {1 - q:.4f}")
    ev = evaluate_grounder(grounder, protos, rng)
    print(f"  test coverage = {ev['empirical_coverage']:.3f} "
          f"(target {ev['target_coverage']:.3f}), avg |C(x)| = {ev['avg_set_size']:.3f}")

    # ---- show prediction sets on four observation types ----
    print("\n[3] 预测集行为：同义/模糊/新词")
    x_syn = obs_synonym(protos, "grasp_success", rng)
    x_amb = obs_ambiguous(protos, "grasp_success", "carry_complete", rng)
    x_nov = obs_novel(protos, rng)
    print(f"  synonym(grip_and_lift) -> {grounder.prediction_set(x_syn)}")
    print(f"  ambiguous(grasp~carry) -> {grounder.prediction_set(x_amb)}")
    print(f"  novel(unexpected)      -> {grounder.prediction_set(x_nov)}")

    # ---- OVSM single-step safety check ----
    print("\n[4] OVSM 单步迁移与安全弃权")
    sm = OVSM(grounder, transitions)
    for name, x in [("canonical", obs_known(protos, "reach_target", rng)),
                    ("synonym", obs_synonym(protos, "reach_target", rng)),
                    ("ambiguous", obs_ambiguous(protos, "reach_target", "grasp_success", rng)),
                    ("novel", obs_novel(protos, rng))]:
        res = sm.step("start", x)
        print(f"  {name:10s} status={res.status:14s} committed={res.committed} "
              f"next={res.next_state} pset={res.prediction_set}")

    # ---- comparative episodes ----
    print("\n[5] 对比实验：400 episodes, 50% 新同义词 + 2 个 OOV/模糊干扰事件")
    results = {}
    for kind in ["closed", "argmax", "ovsm"]:
        ep_rng = np.random.default_rng(123)
        rows = [run_episode(kind, grounder, transitions, ep_rng, protos)
                for _ in range(400)]
        results[kind] = {
            "completion": float(np.mean([r["completed"] for r in rows])),
            "unsafe_rate": float(np.mean([r["unsafe"] / 2.0 for r in rows])),
            "wrong_steps": float(np.mean([r["wrong"] for r in rows])),
            "abstain_per_ep": float(np.mean([r["abstain"] for r in rows])),
        }
        print(f"  {kind:7s}: completion={results[kind]['completion']:.3f} "
              f"unsafe_on_distractor={results[kind]['unsafe_rate']:.3f} "
              f"wrong_advances={results[kind]['wrong_steps']:.3f} "
              f"abstain/ep={results[kind]['abstain_per_ep']:.3f}")

    # ---- instruction compilation ----
    print("\n[6] 指令 -> OVSM 编译（开放词汇槽位 + 验证器守卫检查）")
    comp = InstructionCompiler()
    slots = {
        "object": Slot("object", "陶瓷杯", grounded=True),
        "target": Slot("target", "抽屉", grounded=True),
        "recipient": Slot("recipient", "左侧的人", grounded=True),
    }
    r1 = comp.compile("把陶瓷杯从桌上拿起，放进抽屉，再交给左侧的人", slots)
    print(f"  supported instruction: ok={r1.ok} schema={r1.schema} "
          f"n_states={len(r1.transitions)} unresolved={r1.unresolved}")
    r2 = comp.compile("拿起陶瓷杯，放进一个从未见过的量子容器", {
        "object": Slot("object", "陶瓷杯", True),
        "target": Slot("target", "量子容器", False),
    })
    print(f"  ungrounded slot:      ok={r2.ok} schema={r2.schema} "
          f"unresolved={r2.unresolved} notes={r2.notes}")
    r3 = comp.compile("同时清空三个抽屉并重新排列", slots)
    print(f"  unsupported scope:    ok={r3.ok} schema={r3.schema} "
          f"unresolved={r3.unresolved} notes={r3.notes}")

    # ---- latency cascade check ----
    print("\n[7] 开放词汇级联 grounding 延迟核算（承袭第 3 轮 deadline 约束）")
    L_fast, L_slow, L_ask = 0.02, 0.35, 0.40
    p_novel = 0.08
    expected = L_fast + p_novel * (L_slow + L_ask)
    print(f"  E[L_ground] = {L_fast} + {p_novel}*({L_slow}+{L_ask}) "
          f"= {expected:.3f}s;  deadline=0.50s -> feasible={expected < 0.50}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
