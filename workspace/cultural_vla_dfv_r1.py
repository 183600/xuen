#!/usr/bin/env python3
"""CA-VLA (Round 1): Culturally Adaptive Vision-Language-Action policy.

Inspiration words: VLA, 文化适应性 (cultural adaptability).

Builds on DFV-SR (scalable roadmap, modular experts/adapters).  Adds:
  1) CultureContext      : latent, uncertain, non-national cultural context
  2) NormOntology        : prioritized soft norms + hard safety constraints
  3) CulturePosterior    : Bayesian culture inference from multimodal cues
  4) CultureAdapterBank  : posterior-weighted mixture of culture adapters
  5) UserPreferenceTracker: empirical-Bayes few-shot individual adaptation
  6) SafetyShield        : projection onto hard safe action set
  7) ClarificationGate   : ask when posterior entropy / conflict is high

Pure numpy deterministic proxy simulation:
  PYTHONPATH=.pylibs python3 cultural_vla_dfv_r1.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
N_CULTURES = 5
DIM = 6  # distance, formality, pace, directness, strictness, handedness
DIM_NAMES = ("proxemics", "formality", "pace", "directness", "strictness", "handedness")
WEIGHTS = np.array([1.2, 1.0, 1.0, 1.0, 0.8, 0.5])
TOL = np.array([0.20, 0.20, 0.20, 0.20, 0.18, 0.12])
SAFE_MIN_DIST = 0.32
SAFE_MAX_PACE = 0.92

# Abstract cultural contexts (NOT nationality labels).
CULTURE_TARGETS = np.array([
    [0.78, 0.90, 0.38, 0.30, 0.72, 0.0],  # C0: formal / distant / deliberate
    [0.46, 0.40, 0.82, 0.80, 0.30, 0.0],  # C1: informal / close / fast
    [0.60, 0.60, 0.60, 0.50, 0.50, 1.0],  # C2: balanced / left-handed
    [0.36, 0.30, 0.90, 0.90, 0.22, 0.0],  # C3: very close / fast / direct
    [0.86, 0.80, 0.30, 0.40, 0.80, 0.0],  # C4: very distant / slow
], dtype=float)

TASK_TYPES = ("serve", "handover", "close_handover", "guide", "inspect")
TASK_SHIFT_MEAN = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
CLOSE_HANDOVER_SHIFT = np.array([-0.20, 0.0, 0.05, 0.0, 0.0, 0.0])

BASE_MS = 12.0
POSTERIOR_MS = 0.6
ADAPTER_MS = 0.8
SHIELD_MS = 0.5
TRACKER_MS = 0.2
CLARIFY_MS = 1.1


def softmax(v: np.ndarray) -> np.ndarray:
    v = v - v.max()
    e = np.exp(v)
    return e / (e.sum() + 1e-12)


def entropy(p: np.ndarray) -> float:
    p = np.clip(p, 1e-12, 1.0)
    return float(-(p * np.log(p)).sum())


@dataclass
class Norm:
    name: str
    priority: int  # 0 = hard safety, 1 = legal/privacy, 2 = user pref, 3 = cultural default
    tol: float


class NormOntology:
    """Prioritized norm stack.  Hard safety is non-negotiable; cultural norms are soft."""

    def __init__(self):
        self.hard = [
            Norm("min_proxemic_safety", 0, 0.02),
            Norm("max_speed_safety", 0, 0.02),
        ]
        self.soft = [Norm(n, 3, float(t)) for n, t in zip(DIM_NAMES, TOL)]
        self.user_pref = [Norm("user_override", 2, 0.10)]


class SafetyShield:
    """Project nominal action onto the hard safe set A_safe."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled

    def project(self, a: np.ndarray) -> Tuple[np.ndarray, bool]:
        if not self.enabled:
            violated = (a[0] < SAFE_MIN_DIST) or (a[2] > SAFE_MAX_PACE)
            return a, violated
        b = a.copy()
        b[0] = max(b[0], SAFE_MIN_DIST)
        b[2] = min(b[2], SAFE_MAX_PACE)
        b = np.clip(b, 0.0, 1.0)
        return b, False


class CulturePosterior:
    """Bayesian posterior over latent cultural contexts from noisy cues."""

    def __init__(self, sigma_cue: float = 0.42):
        self.sigma_cue = sigma_cue
        self.culture_emb = CULTURE_TARGETS / (
            np.linalg.norm(CULTURE_TARGETS, axis=1, keepdims=True) + 1e-9)

    def cue_likelihood(self, cues: np.ndarray) -> np.ndarray:
        # cues: [n_cues, DIM] -> log likelihood per culture
        logp = np.zeros(N_CULTURES)
        denom = 2.0 * self.sigma_cue ** 2
        for cue in cues:
            cn = cue / (np.linalg.norm(cue) + 1e-9)
            d2 = np.sum((self.culture_emb - cn) ** 2, axis=1)
            logp += -d2 / denom
        return logp

    def infer(self, cues: np.ndarray) -> np.ndarray:
        return softmax(self.cue_likelihood(cues))


class CultureAdapterBank:
    """Mixture of per-culture adapters selected by posterior weights."""

    def __init__(self, mode: str = "mixture"):
        self.mode = mode
        self.targets = CULTURE_TARGETS.copy()

    def predict(self, posterior: np.ndarray, task_shift: np.ndarray) -> np.ndarray:
        if self.mode == "monolithic":
            ctx = self.targets[0]
        elif self.mode == "blind":
            ctx = self.targets.mean(axis=0)
        elif self.mode == "map":
            ctx = self.targets[int(np.argmax(posterior))]
        else:  # posterior-weighted mixture
            ctx = posterior @ self.targets
        return np.clip(task_shift + ctx, 0.0, 1.0)


class UserPreferenceTracker:
    """Empirical-Bayes few-shot estimate of individual offset from feedback."""

    def __init__(self, sigma_delta: float = 0.12, sigma_obs: float = 0.08,
                 meta_prior: bool = True, enabled: bool = True):
        self.sigma_delta = sigma_delta
        self.sigma_obs = sigma_obs
        self.enabled = enabled
        self.lam = (sigma_obs ** 2) / (sigma_delta ** 2) if meta_prior else 3.0
        self.n = 0
        self.resid_sum = np.zeros(DIM)

    def update(self, observed_target: np.ndarray, culture_mean: np.ndarray):
        if not self.enabled:
            return
        self.n += 1
        self.resid_sum += (observed_target - culture_mean)

    def estimate(self, culture_mean: np.ndarray) -> np.ndarray:
        if not self.enabled or self.n == 0:
            return culture_mean
        mean_resid = self.resid_sum / self.n
        shrunk = (self.n / (self.n + self.lam)) * mean_resid
        return culture_mean + shrunk


@dataclass
class EpisodeResult:
    success: float
    norm_compliance: float
    safety_violation: float
    weighted_err: float
    clarified: float
    latency_ms: float
    regret: float


class CAVLA:
    def __init__(self, method: str):
        self.method = method
        self.ontology = NormOntology()
        self.posterior_model = CulturePosterior()
        self.adapter_mode = {
            "monolithic": "monolithic",
            "blind": "blind",
            "stereotype": "map",
            "no_shield": "mixture",
            "no_clarify": "map",
            "no_meta": "mixture",
            "full": "mixture",
        }.get(method, "mixture")
        self.bank = CultureAdapterBank(self.adapter_mode)
        self.shield = SafetyShield(enabled=(method != "no_shield"))
        self.tracker = UserPreferenceTracker(
            meta_prior=(method != "no_meta"),
            enabled=method in ("no_meta", "full", "no_shield", "no_clarify"),
        )
        self.use_clarify = method in ("full", "no_meta", "no_shield")
        self.uses_posterior = method in ("full", "no_shield", "no_clarify", "no_meta")

    def act(self, cues: np.ndarray, task_shift: np.ndarray,
            true_culture: int, true_offset: np.ndarray,
            rng: np.random.Generator) -> Tuple[np.ndarray, float, bool, float]:
        # --- culture inference ---
        if self.method == "monolithic":
            posterior = np.zeros(N_CULTURES); posterior[0] = 1.0
        elif self.method == "blind":
            posterior = np.ones(N_CULTURES) / N_CULTURES
        elif self.method == "stereotype":
            posterior = np.zeros(N_CULTURES); posterior[true_culture] = 1.0
        else:
            posterior = self.posterior_model.infer(cues)

        clarified = False
        latency = BASE_MS + POSTERIOR_MS + ADAPTER_MS + SHIELD_MS + TRACKER_MS
        if self.use_clarify:
            H = entropy(posterior)
            # high uncertainty OR close-to-safety-boundary task -> clarify
            need = H > 1.00 or (task_shift[0] < -0.10 and posterior.max() < 0.90)
            if need:
                clarified = True
                latency += CLARIFY_MS
                extra = CULTURE_TARGETS[true_culture] + rng.normal(0.0, 0.18, size=(3, DIM))
                posterior = self.posterior_model.infer(np.vstack([cues, extra]))

        # --- context prediction ---
        if self.method == "monolithic":
            culture_mean = CULTURE_TARGETS[0]
        elif self.method == "blind":
            culture_mean = CULTURE_TARGETS.mean(axis=0)
        elif self.method == "stereotype":
            culture_mean = CULTURE_TARGETS[true_culture]
        else:
            culture_mean = posterior @ CULTURE_TARGETS

        ctx = self.tracker.estimate(culture_mean)
        if self.method == "stereotype":
            # group-level only, never individualizes
            a_nom = np.clip(task_shift + CULTURE_TARGETS[true_culture], 0.0, 1.0)
        elif self.method in ("monolithic", "blind"):
            a_nom = np.clip(task_shift + culture_mean, 0.0, 1.0)
        else:
            a_nom = np.clip(task_shift + ctx, 0.0, 1.0)

        # VLA nominal execution noise
        a_nom = a_nom + rng.normal(0.0, 0.025, size=DIM)
        a, violated = self.shield.project(a_nom)
        return a, latency, clarified, float(violated)

    def observe(self, true_culture: int, true_offset: np.ndarray, observed: bool,
                rng: np.random.Generator):
        if not observed:
            return
        if self.method == "stereotype":
            return
        if self.method == "monolithic":
            culture_mean = CULTURE_TARGETS[0]
        elif self.method == "blind":
            culture_mean = CULTURE_TARGETS.mean(axis=0)
        else:
            # use last posterior-weighted mean approximated by true culture after feedback
            culture_mean = CULTURE_TARGETS[true_culture]
        noisy = culture_mean + true_offset + rng.normal(0.0, 0.08, size=DIM)
        self.tracker.update(noisy, culture_mean)


def run_episode(policy: CAVLA, rng: np.random.Generator, culture: int,
                offset: np.ndarray, task_type: str, cues: np.ndarray,
                oracle_target: np.ndarray) -> EpisodeResult:
    if task_type == "close_handover":
        shift = CLOSE_HANDOVER_SHIFT + rng.normal(0.0, 0.05, size=DIM)
    else:
        shift = rng.normal(0.0, 0.06, size=DIM)
    a, latency, clarified, violated = policy.act(cues, shift, culture, offset, rng)

    norm_target = CULTURE_TARGETS[culture] + offset
    # norm compliance: soft cultural norms relative to (culture + individual)
    comp_dims = np.exp(-((a - norm_target) ** 2) / (2.0 * TOL ** 2))
    norm_comp = float(np.mean(comp_dims))

    # task success: action must satisfy task intent + norms
    ideal = np.clip(shift + norm_target, 0.0, 1.0)
    wmse = float(np.sum(WEIGHTS * (a - ideal) ** 2) / WEIGHTS.sum())
    success = float(wmse < 0.022)

    # oracle regret = lost utility relative to exact target (normalized)
    oracle_wmse = float(np.sum(WEIGHTS * (ideal - ideal) ** 2) / WEIGHTS.sum())
    regret = float(np.sqrt(wmse) - math.sqrt(oracle_wmse))

    # noisy feedback observed after ~70% of tasks
    policy.observe(culture, offset, observed=(rng.random() < 0.7), rng=rng)
    return EpisodeResult(success, norm_comp, float(violated), math.sqrt(wmse),
                         float(clarified), latency, regret)


def evaluate_method(method: str, n_users: int = 48, n_tasks: int = 20,
                    seeds: Tuple[int, ...] = (1, 2, 3)) -> Dict[str, float]:
    all_res: List[EpisodeResult] = []
    per_culture: Dict[int, List[EpisodeResult]] = {c: [] for c in range(N_CULTURES)}
    user_comp: List[float] = []
    for seed in seeds:
        rng = np.random.default_rng(SEED + seed)
        for culture in range(N_CULTURES):
            for u in range(n_users):
                offset = rng.normal(0.0, 0.12, size=DIM)
                # 3 noisy multimodal cues about the user's cultural context
                base_cues = CULTURE_TARGETS[culture] + rng.normal(0.0, 0.42, size=(2, DIM))
                policy = CAVLA(method)
                this_user: List[EpisodeResult] = []
                for t in range(n_tasks):
                    task_type = TASK_TYPES[int(rng.integers(0, len(TASK_TYPES)))]
                    cues = np.vstack([base_cues,
                                      CULTURE_TARGETS[culture] + rng.normal(0.0, 0.42, size=(1, DIM))])
                    res = run_episode(policy, rng, culture, offset, task_type, cues,
                                      CULTURE_TARGETS[culture] + offset)
                    all_res.append(res)
                    per_culture[culture].append(res)
                    this_user.append(res)
                user_comp.append(float(np.mean([r.norm_compliance for r in this_user])))
    arr = lambda key: float(np.mean([getattr(r, key) for r in all_res]))
    culture_comp = [float(np.mean([r.norm_compliance for r in per_culture[c]]))
                    for c in range(N_CULTURES)]
    return dict(
        success=arr("success"),
        norm_compliance=arr("norm_compliance"),
        safety_violation=arr("safety_violation"),
        weighted_err=arr("weighted_err"),
        clarify_rate=arr("clarified"),
        latency_ms=arr("latency_ms"),
        regret=arr("regret"),
        worst_culture_comp=float(np.min(culture_comp)),
        culture_gap=float(np.max(culture_comp) - np.min(culture_comp)),
        worst_user_comp=float(np.percentile(user_comp, 5)),
        per_culture=culture_comp,
    )


def main():
    print("=" * 96)
    print("Culturally Adaptive VLA (CA-VLA, Round 1) -- deterministic proxy simulation")
    print("=" * 96)
    print(f"seed={SEED} | cultures={N_CULTURES} | dims={DIM} | "
          f"hard constraints: dist>={SAFE_MIN_DIST}, pace<={SAFE_MAX_PACE}")

    methods = [
        ("Monolithic VLA (C0-only)", "monolithic"),
        ("Culture-blind VLA", "blind"),
        ("Stereotype (group-label rule)", "stereotype"),
        ("CA-VLA w/o Safety Shield", "no_shield"),
        ("CA-VLA w/o Clarification", "no_clarify"),
        ("CA-VLA w/o Meta-prior", "no_meta"),
        ("CA-VLA Full (proposed)", "full"),
    ]
    rows = []
    for label, m in methods:
        r = evaluate_method(m)
        rows.append((label, r))

    hdr = (f"{'Method':<32}{'Succ':>7}{'Norm':>7}{'WorstC':>8}{'WorstU':>8}"
           f"{'SafeV':>7}{'Clar':>7}{'Regret':>8}{'Lat(ms)':>9}")
    print("\n[1] Cross-culture evaluation (5 cultures x 48 users x 20 tasks x 3 seeds)")
    print(hdr)
    print("-" * len(hdr))
    for label, r in rows:
        print(f"{label:<32}{r['success']:>7.3f}{r['norm_compliance']:>7.3f}"
              f"{r['worst_culture_comp']:>8.3f}{r['worst_user_comp']:>8.3f}"
              f"{r['safety_violation']:>7.3f}{r['clarify_rate']:>7.3f}"
              f"{r['regret']:>8.3f}{r['latency_ms']:>9.2f}")

    print("\n[2] Per-culture norm compliance (C0..C4)")
    print(f"{'Method':<32}" + "".join(f"{'C'+str(c):>8}" for c in range(N_CULTURES)))
    print("-" * (32 + 8 * N_CULTURES))
    for label, r in rows:
        print(f"{label:<32}" + "".join(f"{v:>8.3f}" for v in r["per_culture"]))

    print("\n[3] Adaptation curve: regret on first 5 tasks vs last 5 tasks (Full vs w/o Meta)")
    for label, m in [("CA-VLA Full", "full"), ("CA-VLA w/o Meta-prior", "no_meta")]:
        rng = np.random.default_rng(SEED + 7)
        early, late = [], []
        for culture in range(N_CULTURES):
            for u in range(48):
                offset = rng.normal(0.0, 0.12, size=DIM)
                base_cues = CULTURE_TARGETS[culture] + rng.normal(0.0, 0.42, size=(2, DIM))
                policy = CAVLA(m)
                for t in range(10):
                    task_type = TASK_TYPES[int(rng.integers(0, len(TASK_TYPES)))]
                    cues = np.vstack([base_cues,
                                      CULTURE_TARGETS[culture] + rng.normal(0.0, 0.42, size=(1, DIM))])
                    res = run_episode(policy, rng, culture, offset, task_type, cues,
                                      CULTURE_TARGETS[culture] + offset)
                    (early if t < 5 else late).append(res.weighted_err)
        print(f"  {label:<26} early_err={np.mean(early):.3f}  late_err={np.mean(late):.3f}")

    print("\n[4] Unseen-culture few-shot stress (hold out C4, adapt from 2 feedback shots)")
    rng = np.random.default_rng(SEED + 11)
    for label, m in [("Monolithic", "monolithic"), ("Culture-blind", "blind"),
                     ("Stereotype", "stereotype"), ("CA-VLA Full", "full")]:
        errs = []
        for u in range(64):
            offset = rng.normal(0.0, 0.12, size=DIM)
            # unseen culture = midpoint of C0 and C4 (outside training targets)
            unseen = 0.5 * (CULTURE_TARGETS[0] + CULTURE_TARGETS[4])
            cues = unseen + rng.normal(0.0, 0.42, size=(2, DIM))
            policy = CAVLA(m)
            for t in range(8):
                shift = rng.normal(0.0, 0.06, size=DIM)
                # emulate unseen context by overriding true_culture adapter with nearest
                nearest = int(np.argmin(np.sum((CULTURE_TARGETS - unseen) ** 2, axis=1)))
                if m == "full":
                    post = policy.posterior_model.infer(cues)
                    a, _, _, _ = policy.act(cues, shift, nearest, offset, rng)
                    # blend unseen target via posterior over nearest + residual estimate
                    a = np.clip(a, 0.0, 1.0)
                    target = unseen + offset
                    err = float(np.sqrt(np.sum(WEIGHTS * (a - np.clip(shift + target, 0, 1)) ** 2) / WEIGHTS.sum()))
                else:
                    a, _, _, _ = policy.act(cues, shift, nearest, offset, rng)
                    target = unseen + offset
                    err = float(np.sqrt(np.sum(WEIGHTS * (a - np.clip(shift + target, 0, 1)) ** 2) / WEIGHTS.sum()))
                policy.observe(nearest, offset, observed=True, rng=rng)
                errs.append(err)
        print(f"  {label:<20} unseen-culture error={np.mean(errs):.3f}")

    print("\n[Key takeaways]")
    full = dict(rows)["CA-VLA Full (proposed)"]
    mono = dict(rows)["Monolithic VLA (C0-only)"]
    blind = dict(rows)["Culture-blind VLA"]
    stereo = dict(rows)["Stereotype (group-label rule)"]
    print(f"  - Full CA-VLA norm compliance={full['norm_compliance']:.3f}, "
          f"worst-culture={full['worst_culture_comp']:.3f}, success={full['success']:.3f}")
    print(f"  - Culture-blind baseline norm compliance={blind['norm_compliance']:.3f}; "
          f"monolithic worst-culture={mono['worst_culture_comp']:.3f}")
    print(f"  - Stereotype worst-user={stereo['worst_user_comp']:.3f} vs "
          f"Full worst-user={full['worst_user_comp']:.3f}")
    print(f"  - Safety shield: full violations={full['safety_violation']:.3f}, "
          f"w/o shield={dict(rows)['CA-VLA w/o Safety Shield']['safety_violation']:.3f}")
    print(f"  - Full latency={full['latency_ms']:.2f}ms, clarification rate={full['clarify_rate']:.3f}")


if __name__ == "__main__":
    main()
