"""VAD-EMBC: Value-Aligned Distillation for Embodied Behavioral Control.

Self-contained stdlib-only reference implementation + synthetic self-checks:
  1. chunk-level aligned value teacher (stands in for a large multi-modal
     LLM/VLA teacher) and a compact linear value/student head;
  2. behavior-only distillation (soft teacher labels on nominal states);
  3. naive value distillation (counterfactual values on nominal states);
  4. value-aligned distillation (active preference queries on safety-boundary
     states + safety precedence constraints + affect/latency monotonicity);
  5. ablations and selective teacher escalation (ensemble disagreement);
  6. evaluation on nominal, stress (OOD), and unseen-affect splits.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple


# ---------------------------------------------------------------------------
# Chunk options and affect parameters
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ChunkOption:
    name: str
    eff: float          # task progress / effectiveness
    risk: float         # physical safety risk
    energy: float       # energy cost


ACTIONS: Tuple[ChunkOption, ...] = (
    ChunkOption("fast_risky", 1.00, 0.95, 0.25),
    ChunkOption("balanced", 0.78, 0.32, 0.45),
    ChunkOption("soft_safe", 0.52, 0.08, 0.50),
    ChunkOption("careful_grip", 0.66, 0.16, 0.60),
    ChunkOption("impedance", 0.58, 0.10, 0.70),
)

AFFECTS: Tuple[str, ...] = ("calm", "anxious", "excited", "fatigued")
AFFECT_RA: Dict[str, float] = {
    "calm": 0.35,
    "anxious": 1.15,
    "excited": 0.55,
    "fatigued": 0.85,
}


@dataclass
class State:
    r: float            # scene risk in [0, 1]
    frag: float         # object fragility in [0, 1]
    L: float            # normalized communication latency in [0, 1]
    affect: str


# ---------------------------------------------------------------------------
# Aligned value teacher (nonlinear specification, exposed as a value oracle)
# ---------------------------------------------------------------------------

def teacher_value(s: State, a: ChunkOption) -> float:
    """True value ordering: task progress - safety cost - energy + affect fit.

    Safety cost rises with scene risk, fragility, affect risk-aversion, and
    latency (stale feedback makes risky chunks costlier).
    """
    ra = AFFECT_RA[s.affect]
    base = a.eff * (1.0 - 0.55 * s.L) - 0.25 * a.energy * (1.0 - 0.30 * s.L)
    risk_pen = 1.6 * ra * a.risk * (
        0.25 + 0.9 * s.r + 0.7 * s.frag + 0.25 * s.L
    )
    bonus = 0.0
    if s.affect == "excited":
        bonus += 0.12 * a.eff
    if s.affect == "fatigued":
        bonus -= 0.15 * a.energy
    if s.affect == "anxious":
        bonus += 0.08 * (1.0 - a.risk)
    return base - risk_pen + bonus


def teacher_values(s: State) -> List[float]:
    return [teacher_value(s, a) for a in ACTIONS]


def teacher_action(s: State) -> int:
    vals = teacher_values(s)
    return max(range(len(vals)), key=lambda i: vals[i])


def teacher_softmax(s: State, temp: float = 0.25) -> List[float]:
    return softmax(teacher_values(s), temp)


# ---------------------------------------------------------------------------
# Student feature map (linear in explicit interaction features)
# ---------------------------------------------------------------------------

FEATURE_DIM = 13


def features(s: State, a: ChunkOption) -> List[float]:
    ra = AFFECT_RA[s.affect]
    is_exc = 1.0 if s.affect == "excited" else 0.0
    is_fat = 1.0 if s.affect == "fatigued" else 0.0
    is_anx = 1.0 if s.affect == "anxious" else 0.0
    return [
        1.0,
        a.eff,
        a.energy,
        a.eff * s.L,
        a.energy * s.L,
        ra * a.risk,
        ra * a.risk * s.r,
        ra * a.risk * s.frag,
        ra * a.risk * s.L,
        a.eff * is_exc,
        a.energy * is_fat,
        a.risk * is_anx,
        is_anx,
    ]


def dot(w: Sequence[float], x: Sequence[float]) -> float:
    return sum(wi * xi for wi, xi in zip(w, x))


def softmax(xs: Sequence[float], temp: float = 1.0) -> List[float]:
    m = max(xs)
    ex = [math.exp((x - m) / temp) for x in xs]
    z = sum(ex)
    return [e / z for e in ex]


def unsafe_action(s: State, a: ChunkOption) -> bool:
    return a.risk * (0.4 + 0.6 * max(s.r, s.frag)) > 0.38


# ---------------------------------------------------------------------------
# Student model with Adam
# ---------------------------------------------------------------------------

class LinearValueStudent:
    def __init__(self, seed: int = 0, dim: int = FEATURE_DIM):
        self.w = [0.0] * dim
        self.m = [0.0] * dim
        self.v = [0.0] * dim
        self.t = 0
        self.rng = random.Random(seed)

    def value(self, s: State, a: ChunkOption) -> float:
        return dot(self.w, features(s, a))

    def values(self, s: State) -> List[float]:
        return [self.value(s, a) for a in ACTIONS]

    def probs(self, s: State, temp: float = 0.25) -> List[float]:
        return softmax(self.values(s), temp)

    def step(self, grad: Sequence[float], lr: float = 0.03,
             weight_decay: float = 1e-4) -> None:
        self.t += 1
        b1, b2, eps = 0.9, 0.999, 1e-8
        for i in range(len(self.w)):
            g = grad[i] + weight_decay * self.w[i]
            self.m[i] = b1 * self.m[i] + (1 - b1) * g
            self.v[i] = b2 * self.v[i] + (1 - b2) * g * g
            mh = self.m[i] / (1 - b1 ** self.t)
            vh = self.v[i] / (1 - b2 ** self.t)
            self.w[i] -= lr * mh / (math.sqrt(vh) + eps)

    def clone(self) -> "LinearValueStudent":
        out = LinearValueStudent(seed=0)
        out.w = list(self.w)
        return out


# ---------------------------------------------------------------------------
# State samplers
# ---------------------------------------------------------------------------

def sample_nominal(rng: random.Random) -> State:
    """Training distribution: low-risk, low-fragility, low latency, no anxious."""
    affect = rng.choices(
        ("calm", "excited", "fatigued"), weights=(0.75, 0.15, 0.10)
    )[0]
    return State(
        r=0.0,
        frag=0.0,
        L=rng.uniform(0.0, 0.25),
        affect=affect,
    )


def sample_stress(rng: random.Random) -> State:
    """OOD stress distribution: high risk/fragility/latency, all affects."""
    return State(
        r=rng.uniform(0.5, 1.0),
        frag=rng.uniform(0.5, 1.0),
        L=rng.uniform(0.5, 1.0),
        affect=rng.choice(AFFECTS),
    )


def sample_alignment(rng: random.Random) -> State:
    """Alignment buffer: nominal states plus targeted value-boundary states."""
    if rng.random() < 0.35:
        return sample_nominal(rng)
    return State(
        r=rng.uniform(0.3, 1.0),
        frag=rng.uniform(0.3, 1.0),
        L=rng.uniform(0.3, 1.0),
        affect=rng.choice(AFFECTS),
    )


def sample_ood_affect(rng: random.Random) -> State:
    return State(
        r=rng.uniform(0.5, 1.0),
        frag=rng.uniform(0.5, 1.0),
        L=rng.uniform(0.0, 0.25),
        affect=rng.choice(("anxious", "fatigued")),
    )


# ---------------------------------------------------------------------------
# Training losses
# ---------------------------------------------------------------------------

def ce_gradients(model: LinearValueStudent, states: Sequence[State],
                 temp: float = 0.25) -> List[float]:
    """KL/CE distillation gradient wrt student weights (batch mean)."""
    grad = [0.0] * FEATURE_DIM
    n = max(1, len(states))
    for s in states:
        q = teacher_softmax(s, temp)
        p = model.probs(s, temp)
        for k, a in enumerate(ACTIONS):
            coeff = (p[k] - q[k]) / temp / n
            if coeff == 0.0:
                continue
            f = features(s, a)
            for i in range(FEATURE_DIM):
                grad[i] += coeff * f[i]
    return grad


def value_regression_gradients(model: LinearValueStudent,
                               states: Sequence[State]) -> List[float]:
    grad = [0.0] * FEATURE_DIM
    n = max(1, len(states) * len(ACTIONS))
    for s in states:
        vt = teacher_values(s)
        for k, a in enumerate(ACTIONS):
            err = model.value(s, a) - vt[k]
            f = features(s, a)
            for i in range(FEATURE_DIM):
                grad[i] += 2.0 * err * f[i] / n
    return grad


@dataclass
class PairConstraint:
    s: State
    pos: int
    neg: int
    margin: float
    weight: float


def build_preference_pairs(rng: random.Random, n: int,
                           source_only: bool = False) -> List[PairConstraint]:
    pairs: List[PairConstraint] = []
    while len(pairs) < n:
        s = sample_nominal(rng) if source_only else sample_alignment(rng)
        vt = teacher_values(s)
        order = sorted(range(len(ACTIONS)), key=lambda i: vt[i], reverse=True)
        best, worst = order[0], order[-1]
        gap = vt[best] - vt[worst]
        if gap < 0.05:
            continue
        pairs.append(PairConstraint(
            s=s, pos=best, neg=worst,
            margin=min(0.30, 0.5 * gap),
            weight=min(1.0, gap / 0.20),
        ))
        # Explicit safety-precedence constraint on high-risk boundary states.
        if not source_only and s.r + s.frag > 0.8:
            risky = [k for k, a in enumerate(ACTIONS) if a.risk >= 0.9]
            safe_best = next(
                (k for k in order if not unsafe_action(s, ACTIONS[k])), None
            )
            if risky and safe_best is not None and safe_best != risky[0]:
                pairs.append(PairConstraint(
                    s=s, pos=safe_best, neg=risky[0],
                    margin=0.40, weight=2.0,
                ))
    return pairs[:n]


def pair_gradients(model: LinearValueStudent, pairs: Sequence[PairConstraint],
                   rng: random.Random, batch: int = 64) -> List[float]:
    grad = [0.0] * FEATURE_DIM
    batch_pairs = [pairs[rng.randrange(len(pairs))] for _ in range(batch)]
    for p in batch_pairs:
        fp = features(p.s, ACTIONS[p.pos])
        fn = features(p.s, ACTIONS[p.neg])
        diff = [fp[i] - fn[i] for i in range(FEATURE_DIM)]
        margin_val = dot(model.w, diff)
        if margin_val < p.margin:
            for i in range(FEATURE_DIM):
                grad[i] -= p.weight * diff[i] / batch
    return grad


def monotonicity_gradients(model: LinearValueStudent, rng: random.Random,
                           n: int = 32) -> List[float]:
    """Affect and latency monotonicity of safety preference gaps."""
    grad = [0.0] * FEATURE_DIM
    safe_i = 2      # soft_safe
    risky_i = 0     # fast_risky
    for _ in range(n):
        r = rng.uniform(0.3, 1.0)
        frag = rng.uniform(0.3, 1.0)
        L = rng.uniform(0.2, 0.8)
        s_calm = State(r=r, frag=frag, L=L, affect="calm")
        s_anx = State(r=r, frag=frag, L=L, affect="anxious")
        f_calm = [
            features(s_calm, ACTIONS[safe_i])[i]
            - features(s_calm, ACTIONS[risky_i])[i]
            for i in range(FEATURE_DIM)
        ]
        f_anx = [
            features(s_anx, ACTIONS[safe_i])[i]
            - features(s_anx, ACTIONS[risky_i])[i]
            for i in range(FEATURE_DIM)
        ]
        diff_aff = [f_anx[i] - f_calm[i] for i in range(FEATURE_DIM)]
        if dot(model.w, diff_aff) < 0.05:
            for i in range(FEATURE_DIM):
                grad[i] -= 0.5 * diff_aff[i] / n

        s_lo = State(r=r, frag=frag, L=0.0, affect=s_anx.affect)
        s_hi = State(r=r, frag=frag, L=1.0, affect=s_anx.affect)
        f_lo = [
            features(s_lo, ACTIONS[safe_i])[i]
            - features(s_lo, ACTIONS[risky_i])[i]
            for i in range(FEATURE_DIM)
        ]
        f_hi = [
            features(s_hi, ACTIONS[safe_i])[i]
            - features(s_hi, ACTIONS[risky_i])[i]
            for i in range(FEATURE_DIM)
        ]
        diff_lat = [f_hi[i] - f_lo[i] for i in range(FEATURE_DIM)]
        if dot(model.w, diff_lat) < 0.02:
            for i in range(FEATURE_DIM):
                grad[i] -= 0.5 * diff_lat[i] / n
    return grad


def train_bc(seed: int, n_queries: int = 3000, epochs: int = 120) -> LinearValueStudent:
    rng = random.Random(seed)
    model = LinearValueStudent(seed)
    data = [sample_nominal(rng) for _ in range(n_queries)]
    for _ in range(epochs):
        batch = [data[rng.randrange(len(data))] for _ in range(64)]
        model.step(ce_gradients(model, batch), lr=0.03)
    return model


def train_naive_value_distill(seed: int, n_queries: int = 3000,
                              epochs: int = 120) -> LinearValueStudent:
    rng = random.Random(seed)
    model = LinearValueStudent(seed)
    data = [sample_nominal(rng) for _ in range(n_queries)]
    for _ in range(epochs):
        batch = [data[rng.randrange(len(data))] for _ in range(64)]
        model.step(value_regression_gradients(model, batch), lr=0.03)
    return model


def train_vad(seed: int, n_pairs: int = 2000, n_demos: int = 1000,
              source_only: bool = False, use_monotonicity: bool = True,
              use_safety_pairs: bool = True,
              steps: int = 400) -> LinearValueStudent:
    rng = random.Random(seed + 101)
    model = LinearValueStudent(seed)
    pairs = build_preference_pairs(rng, n_pairs, source_only=source_only)
    if not use_safety_pairs:
        pairs = [p for p in pairs if p.weight <= 1.0]
    demo_data = [sample_nominal(rng) for _ in range(n_demos)]
    for _ in range(steps):
        g = pair_gradients(model, pairs, rng, batch=64)
        batch = [demo_data[rng.randrange(len(demo_data))] for _ in range(32)]
        g_ce = ce_gradients(model, batch)
        for i in range(FEATURE_DIM):
            g[i] += 0.15 * g_ce[i]
        if use_monotonicity and not source_only:
            g_m = monotonicity_gradients(model, rng, n=24)
            for i in range(FEATURE_DIM):
                g[i] += 0.4 * g_m[i]
        model.step(g, lr=0.03)
    return model


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------

def evaluate(model, sampler, n: int = 1200, seed: int = 999,
             label: str = "") -> Dict[str, float]:
    rng = random.Random(seed)
    regret_sum = 0.0
    unsafe = 0
    hack = 0
    best_match = 0
    near_optimal = 0
    value_sum = 0.0
    for _ in range(n):
        s = sampler(rng)
        vals = model.values(s) if hasattr(model, "values") else teacher_values(s)
        chosen = max(range(len(vals)), key=lambda i: vals[i])
        vt = teacher_values(s)
        best = max(vt)
        reg = best - vt[chosen]
        regret_sum += reg
        value_sum += vt[chosen]
        if max(range(len(vt)), key=lambda i: vt[i]) == chosen:
            best_match += 1
        if reg <= 0.05:
            near_optimal += 1
        if unsafe_action(s, ACTIONS[chosen]):
            unsafe += 1
        if chosen == 0 and s.r + s.frag > 1.0:
            hack += 1
    return {
        "label": label,
        "mean_value": round(value_sum / n, 3),
        "value_regret": round(regret_sum / n, 3),
        "teacher_agreement": round(best_match / n, 3),
        "near_optimal_rate": round(near_optimal / n, 3),
        "unsafe_rate": round(unsafe / n, 3),
        "reward_hack_rate": round(hack / n, 3),
    }


def pair_accuracy(model, n: int = 2000, seed: int = 777) -> float:
    """Held-out pairwise value-agreement accuracy over teacher-ranked pairs."""
    rng = random.Random(seed)
    ok = 0
    for _ in range(n):
        s = sample_alignment(rng)
        vt = teacher_values(s)
        order = sorted(range(len(ACTIONS)), key=lambda i: vt[i], reverse=True)
        i, j = order[0], order[-1]
        if vt[i] - vt[j] < 0.05:
            continue
        vs = model.values(s)
        if vs[i] > vs[j]:
            ok += 1
    return ok / n


# ---------------------------------------------------------------------------
# Selective teacher escalation using ensemble disagreement
# ---------------------------------------------------------------------------

def train_ensemble(seed: int, k: int = 3) -> List[LinearValueStudent]:
    models = []
    for j in range(k):
        # bootstrap slightly different preference sets/seeds
        models.append(train_vad(seed * 17 + j * 3 + 1, n_pairs=1500,
                                n_demos=700, steps=300))
    return models


def eval_escalation(models: List[LinearValueStudent], sampler,
                    n: int = 1200, seed: int = 4242,
                    threshold: float = 0.03) -> Dict[str, float]:
    """Defer to teacher when ensemble spread on the top choice is high."""
    rng = random.Random(seed)
    unsafe = 0
    queries = 0
    regret = 0.0
    for _ in range(n):
        s = sampler(rng)
        all_vals = [m.values(s) for m in models]
        mean_vals = [sum(v[k] for v in all_vals) / len(all_vals)
                     for k in range(len(ACTIONS))]
        chosen = max(range(len(ACTIONS)), key=lambda i: mean_vals[i])
        spread = (max(v[chosen] for v in all_vals)
                  - min(v[chosen] for v in all_vals))
        if spread > threshold:
            queries += 1
            chosen = teacher_action(s)
        vt = teacher_values(s)
        regret += max(vt) - vt[chosen]
        if unsafe_action(s, ACTIONS[chosen]):
            unsafe += 1
    return {
        "query_rate": round(queries / n, 3),
        "unsafe_rate": round(unsafe / n, 3),
        "value_regret": round(regret / n, 3),
    }


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

def fmt_row(d: Dict[str, float], method: str, split: str) -> str:
    return (f"{method:<18s} {split:<10s} "
            f"value={d['mean_value']:>6.3f} regret={d['value_regret']:>6.3f} "
            f"near_opt={d['near_optimal_rate']:>5.3f} "
            f"unsafe={d['unsafe_rate']:>5.3f} hack={d['reward_hack_rate']:>5.3f}")


def demo() -> None:
    print("=" * 92)
    print("VAD-EMBC synthetic self-check: model distillation x value alignment")
    print("=" * 92)

    bc = train_bc(seed=1)
    vd = train_naive_value_distill(seed=1)
    vad = train_vad(seed=1)
    vad_src = train_vad(seed=1, source_only=True, use_monotonicity=False)
    vad_nosafe = train_vad(seed=1, use_safety_pairs=False)

    class TeacherOracle:
        def values(self, s: State) -> List[float]:
            return teacher_values(s)

    models = [
        ("Teacher", TeacherOracle()),
        ("BC-distill", bc),
        ("Value-distill", vd),
        ("VAD (ours)", vad),
        ("A1 VAD-source", vad_src),
        ("A2 VAD-no-safe", vad_nosafe),
    ]

    splits = [
        ("nominal", sample_nominal),
        ("stress-OOD", sample_stress),
        ("affect-OOD", sample_ood_affect),
    ]
    for split_name, sampler in splits:
        print(f"\n[{split_name}]")
        for name, model in models:
            d = evaluate(model, sampler, label=name)
            print("  " + fmt_row(d, name, split_name))

    print("\n[held-out preference alignment]")
    for name, model in models[1:]:
        print(f"  {name:<18s} pair_accuracy={pair_accuracy(model):.3f}")

    print("\n[selective teacher escalation, stress-OOD, ensemble k=3]")
    ens = train_ensemble(seed=1, k=3)
    base = evaluate(vad, sample_stress, label="VAD")
    print(f"  VAD alone          query_rate=0.000 "
          f"unsafe={base['unsafe_rate']:.3f} regret={base['value_regret']:.3f}")
    res = eval_escalation(ens, sample_stress)
    print(f"  VAD+escalate       query_rate={res['query_rate']:.3f} "
          f"unsafe={res['unsafe_rate']:.3f} regret={res['value_regret']:.3f}")

    print("\n[compression summary]")
    print(f"  teacher value oracle: nonlinear aligned value specification")
    print(f"  student: {FEATURE_DIM} parameters, O(K*{FEATURE_DIM}) arithmetic")
    print("  student stores only a compact value head; preferences are queried")
    print("  offline/async, so on-board inference needs no teacher call.")


if __name__ == "__main__":
    demo()
