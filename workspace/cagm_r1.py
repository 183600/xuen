#!/usr/bin/env python3
"""CA-GM (Round 1): Culture-Adaptive Generalist Manipulation.

Inspiration words: 文化适应性 (cultural adaptability), 通用操作 (general manipulation).

Core idea: factor a robot manipulation policy into
  1) an embodiment-agnostic canonical action interface (universal manipulation
     primitives), and
  2) a low-dimensional, latent, uncertainty-aware cultural style modulation
     constrained by a hard safety shield and gated by information-seeking
     clarification.

Pure numpy deterministic proxy simulation:
  PYTHONPATH=.pylibs python3 cagm_r1.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
N_CULTURES = 5
N_USERS = 48
N_TASKS = 20
N_EMB = 4
DIM = 6
DIM_NAMES = ("proxemics", "pace", "formality", "directness", "gentleness", "handedness")
WEIGHTS = np.array([1.2, 1.0, 1.0, 1.0, 0.8, 0.5])
TOL = np.array([0.20, 0.20, 0.20, 0.20, 0.18, 0.12])
SAFE_MIN_PROX = 0.32
SAFE_MAX_PACE = 0.92

# Latent cultural contexts (NOT nationality labels).
CULTURES = np.array([
    [0.78, 0.38, 0.90, 0.30, 0.72, 0.0],  # C0 formal / distant / deliberate
    [0.48, 0.82, 0.40, 0.80, 0.35, 0.0],  # C1 informal / close / fast
    [0.60, 0.60, 0.60, 0.50, 0.50, 1.0],  # C2 balanced / left-handed
    [0.38, 0.90, 0.30, 0.90, 0.24, 0.0],  # C3 close / fast / direct
    [0.86, 0.30, 0.80, 0.40, 0.80, 0.0],  # C4 distant / slow
], dtype=float)

TASK_NAMES = ("serve", "handover", "close_handover", "guide", "inspect")
TASK_SHIFTS = np.array([
    [0.00, 0.05, 0.05, 0.00, 0.00, 0.0],
    [0.00, 0.00, 0.00, 0.00, 0.00, 0.0],
    [-0.18, 0.05, 0.00, 0.00, 0.00, 0.0],
    [0.00, 0.05, 0.00, 0.00, 0.00, 0.0],
    [0.00, -0.05, 0.00, 0.00, 0.00, 0.0],
], dtype=float)

# Embodiment capability along canonical dimensions (1.0 = fully capable).
CAPS = np.array([
    [1.00, 1.00, 1.00, 1.00, 1.00, 0.95],  # E0 single arm (calibration embodiment)
    [0.72, 0.60, 0.70, 0.68, 0.80, 1.00],  # E1 dual arm
    [0.65, 0.88, 0.70, 0.66, 0.68, 0.35],  # E2 mobile manipulator
    [0.70, 0.66, 0.78, 0.74, 0.90, 0.82],  # E3 dexterous hand
], dtype=float)

BASE_MS = 12.0
POSTERIOR_MS = 0.6
ADAPTER_MS = 0.8
SHIELD_MS = 0.5
TRACKER_MS = 0.2
CLARIFY_MS = 1.1
SIGMA_CUE = 0.42
SIGMA_SHOT = 0.10
SIGMA_TRACK = 0.12
SIGMA_PLAN = 0.04
ENTROPY_THRESH = 1.08


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40.0, 40.0)))


def softmax(v):
    v = v - v.max()
    e = np.exp(v)
    return e / (e.sum() + 1e-12)


def entropy(p):
    p = np.clip(p, 1e-12, 1.0)
    return float(-(p * np.log(p)).sum())


class NormStack:
    """Hard safety norms override any inferred cultural preference."""

    def shield(self, a: np.ndarray) -> np.ndarray:
        out = a.copy()
        out[0] = max(out[0], SAFE_MIN_PROX)
        out[1] = min(out[1], SAFE_MAX_PACE)
        out[4] = np.clip(out[4], 0.0, 1.0)
        return out


class CulturePosterior:
    def __init__(self, use_meta_prior: bool = True, sigma: float = SIGMA_CUE):
        self.use_meta_prior = use_meta_prior
        self.sigma = sigma

    def prior(self, rough: np.ndarray) -> np.ndarray:
        if not self.use_meta_prior:
            return np.ones(N_CULTURES) / N_CULTURES
        # Coarse meta-learned prior over latent contexts from a noisy context cue.
        logits = -np.sum(WEIGHTS * (CULTURES - rough[None, :]) ** 2, axis=1) / (2 * 0.55 ** 2)
        return softmax(0.6 * logits)

    def likelihood(self, cue: np.ndarray) -> np.ndarray:
        d2 = np.sum(WEIGHTS * (CULTURES - cue[None, :]) ** 2, axis=1)
        logl = -d2 / (2 * self.sigma ** 2)
        return softmax(logl)

    def infer(self, cues: np.ndarray, rough: np.ndarray) -> np.ndarray:
        logp = np.log(self.prior(rough) + 1e-12) + np.sum(
            [np.log(self.likelihood(c) + 1e-12) for c in cues], axis=0
        )
        return softmax(logp)


class UserPreferenceTracker:
    """Empirical-Bayes update of the individual offset around a cultural mean."""

    def __init__(self, sigma_prior: float = 0.30):
        self.precision = 1.0 / (sigma_prior ** 2)
        self.mean = np.zeros(DIM)
        self.n_obs = 0

    def update(self, obs: np.ndarray):
        prec = 1.0 / (SIGMA_TRACK ** 2)
        self.precision += prec
        self.mean = (self.mean * (self.precision - prec) + obs * prec) / self.precision
        self.n_obs += 1

    def estimate(self) -> np.ndarray:
        return self.mean.copy()


@dataclass
class MethodConfig:
    name: str
    culture_mode: str = "posterior"   # fixed | blind | hard | posterior
    use_shield: bool = True
    use_clarify: bool = True
    use_tracker: bool = True
    use_meta_prior: bool = True
    universal_layer: bool = True


METHODS: List[MethodConfig] = [
    MethodConfig("Monolithic VLA (C0-only)", culture_mode="fixed", use_shield=False,
                 use_clarify=False, use_tracker=False, use_meta_prior=False),
    MethodConfig("Culture-blind VLA", culture_mode="blind", use_shield=False,
                 use_clarify=False, use_tracker=False, use_meta_prior=False),
    MethodConfig("Stereotype (group-label rule)", culture_mode="hard", use_shield=True,
                 use_clarify=False, use_tracker=False, use_meta_prior=True),
    MethodConfig("CA-GM w/o Safety Shield", use_shield=False),
    MethodConfig("CA-GM w/o Clarification", use_clarify=False),
    MethodConfig("CA-GM w/o Meta-prior", use_meta_prior=False),
    MethodConfig("CA-GM w/o Universal Layer", universal_layer=False),
    MethodConfig("CA-GM Full (proposed)", use_shield=True, use_clarify=True,
                 use_tracker=True, use_meta_prior=True, universal_layer=True),
]


def realize(a_cmd: np.ndarray, emb: int, universal: bool) -> np.ndarray:
    cap = CAPS[emb]
    if universal:
        # Shared canonical controller inverts any dimension with cap >= 0.5
        # (feasible after rescaling); cap < 0.5 marks a hard embodiment boundary.
        out = a_cmd.copy()
        low = cap < 0.5
        out[low] = cap[low] * a_cmd[low]
        return out
    # Embodiment-specific policy without canonical compensation.
    return cap * a_cmd


def episode_metrics(a_real: np.ndarray, target: np.ndarray) -> Tuple[float, float, float, int]:
    err = a_real - target
    norm_err = np.sqrt(np.mean((err / TOL) ** 2))
    success = float(sigmoid((2.30 - norm_err) * 2.2))
    compliance = float(np.mean(sigmoid((1.0 - np.abs(err) / TOL) * 3.5)))
    regret = float(np.sqrt(np.mean((WEIGHTS * err) ** 2)))
    violation = int((a_real[0] < SAFE_MIN_PROX - 1e-9) or (a_real[1] > SAFE_MAX_PACE + 1e-9))
    return success, compliance, regret, violation


def run_policy(cfg: MethodConfig, rng: np.random.Generator,
               cultures_eval, n_users=N_USERS, n_tasks=N_TASKS) -> Dict:
    per_culture_succ = []
    per_culture_comp = []
    per_user_succ = []
    per_user_comp = []
    succ_all, comp_all, regret_all = [], [], []
    viol = 0
    total = 0
    clar_count = 0
    lat_sum = 0.0
    early_err, late_err = [], []
    emb_succ = [[] for _ in range(N_EMB)]

    for ci, true_culture in enumerate(cultures_eval):
        culture_tgt = CULTURES[true_culture] if isinstance(true_culture, (int, np.integer)) else true_culture
        c_succ, c_comp = [], []
        for u in range(n_users):
            ur = np.random.default_rng(int(rng.integers(0, 2**31 - 1)))
            user_offset = np.clip(ur.normal(0.0, 0.14, size=DIM), -0.35, 0.35)
            if not isinstance(true_culture, (int, np.integer)):
                # Unseen-culture stress: first two interactions are feedback shots,
                # afterwards normal deployment (shorter horizon).
                n_tasks_u = 8
            else:
                n_tasks_u = n_tasks
            tracker = UserPreferenceTracker()
            posterior = None
            u_succ, u_comp = [], []
            for t in range(n_tasks_u):
                tid = t % len(TASK_NAMES)
                task_shift = TASK_SHIFTS[tid]
                target = culture_tgt + user_offset + task_shift
                emb = (u + t) % N_EMB

                cues = []
                if cfg.culture_mode in ("posterior", "hard"):
                    # Noisy multimodal cue of the current interaction context.
                    cues.append(culture_tgt + user_offset + ur.normal(0, SIGMA_CUE, size=DIM))
                    rough = culture_tgt + user_offset + ur.normal(0, 0.35, size=DIM)
                    post = CulturePosterior(cfg.use_meta_prior).infer(np.array(cues), rough)
                    entropy_p = entropy(post)
                    culture_pred = post @ CULTURES
                    if cfg.use_clarify and entropy_p > ENTROPY_THRESH:
                        clar_count += 1
                        # Ask one targeted question / obtain one low-noise preference sample.
                        shot = culture_tgt + user_offset + ur.normal(0, SIGMA_SHOT, size=DIM)
                        cues.append(culture_tgt + user_offset + ur.normal(0, SIGMA_CUE, size=DIM))
                        post = CulturePosterior(cfg.use_meta_prior).infer(np.array(cues + [shot]), rough)
                        culture_pred = post @ CULTURES
                        if cfg.use_tracker:
                            # Convert the low-noise shot into a residual offset update.
                            tracker.update(shot - culture_pred - task_shift)
                    if cfg.culture_mode == "hard":
                        # Hard nearest-prototype assignment, no uncertainty handling.
                        culture_pred = CULTURES[int(np.argmax(post))]
                elif cfg.culture_mode == "fixed":
                    culture_pred = CULTURES[0]
                else:  # blind
                    culture_pred = CULTURES.mean(axis=0)

                if cfg.use_tracker:
                    offset_hat = tracker.estimate()
                else:
                    offset_hat = np.zeros(DIM)

                a_cmd = culture_pred + task_shift + offset_hat
                a_cmd = a_cmd + ur.normal(0, SIGMA_PLAN, size=DIM)
                if cfg.use_shield:
                    a_cmd = NormStack().shield(a_cmd)
                a_real = realize(a_cmd, emb, cfg.universal_layer)

                if cfg.use_tracker and not (cfg.use_clarify and cfg.culture_mode in ("posterior", "hard") and entropy_p > ENTROPY_THRESH):
                    # Sparse implicit user feedback (e.g. accepted/corrected trajectory).
                    if ur.random() < 0.35:
                        y_off = (culture_tgt + user_offset + task_shift) - culture_pred - task_shift
                        y_off = y_off + ur.normal(0, SIGMA_TRACK, size=DIM)
                        tracker.update(y_off)

                s, comp, reg, v = episode_metrics(a_real, target)
                u_succ.append(s); u_comp.append(comp)
                succ_all.append(s); comp_all.append(comp); regret_all.append(reg)
                viol += v; total += 1
                emb_succ[emb].append(s)
                if t < 5:
                    early_err.append(reg)
                elif t >= n_tasks_u - 5:
                    late_err.append(reg)
                c_succ.append(s); c_comp.append(comp)

            per_user_succ.append(np.mean(u_succ))
            per_user_comp.append(np.mean(u_comp))
        per_culture_succ.append(np.mean(c_succ))
        per_culture_comp.append(np.mean(c_comp))

    clar_rate = clar_count / max(total, 1)
    lat = BASE_MS + POSTERIOR_MS + ADAPTER_MS + (SHIELD_MS if cfg.use_shield else 0.0) \
        + (TRACKER_MS if cfg.use_tracker else 0.0) + CLARIFY_MS * clar_rate
    return {
        "succ": float(np.mean(succ_all)),
        "norm": float(np.mean(comp_all)),
        "worst_culture": float(np.min(per_culture_succ)),
        "worst_user": float(np.percentile(per_user_succ, 5)),
        "safe_viol": float(viol / max(total, 1)),
        "clar": float(clar_rate),
        "regret": float(np.mean(regret_all)),
        "lat": float(lat),
        "per_culture_comp": [float(x) for x in per_culture_comp],
        "early_err": float(np.mean(early_err)),
        "late_err": float(np.mean(late_err)),
        "emb_succ": [float(np.mean(x)) if x else 0.0 for x in emb_succ],
    }


def unseen_culture_eval(cfg: MethodConfig, rng: np.random.Generator) -> float:
    """Hold out C4; adapt from 4 feedback shots; evaluate on 8 tasks."""
    errors = []
    for u in range(N_USERS):
        ur = np.random.default_rng(int(rng.integers(0, 2**31 - 1)))
        off = np.clip(ur.normal(0.0, 0.14, size=DIM), -0.35, 0.35)
        true_tgt = CULTURES[4] + off + TASK_SHIFTS[3]
        if cfg.culture_mode == "fixed":
            base = CULTURES[0]
        elif cfg.culture_mode == "blind":
            base = CULTURES.mean(axis=0)
        else:
            post = CulturePosterior(cfg.use_meta_prior).infer(
                np.array([CULTURES[4] + off + ur.normal(0, SIGMA_CUE, size=DIM)]),
                CULTURES[4] + off + ur.normal(0, 0.35, size=DIM),
            )
            # held-out culture absent from prior support
            post[4] = 0.0
            if post.sum() < 1e-8:
                post = np.ones(N_CULTURES)
                post[4] = 0.0
            post = post / post.sum()
            base = post @ CULTURES
        est = base.copy()
        if cfg.use_tracker or cfg.culture_mode in ("posterior", "hard"):
            shots = [true_tgt + ur.normal(0, SIGMA_SHOT, size=DIM) for _ in range(4)]
            if cfg.use_tracker:
                tr = UserPreferenceTracker()
                for s in shots:
                    tr.update(s - base - TASK_SHIFTS[3])
                est = base + tr.estimate() + TASK_SHIFTS[3]
            elif cfg.culture_mode in ("posterior", "hard"):
                # Few-shot prototype correction without uncertainty-aware tracker.
                est = 0.5 * base + 0.5 * np.mean(shots, axis=0)
            else:
                est = base + TASK_SHIFTS[3]
        a_cmd = est
        if cfg.use_shield:
            a_cmd = NormStack().shield(a_cmd)
        a_real = realize(a_cmd, 0, cfg.universal_layer)
        errors.append(np.sqrt(np.mean(((a_real - true_tgt) / TOL) ** 2)))
    return float(np.mean(errors))


def main():
    rng = np.random.default_rng(SEED)
    print("=" * 96)
    print("CA-GM (Round 1): Culture-Adaptive Generalist Manipulation -- deterministic proxy simulation")
    print("=" * 96)
    print(f"seed={SEED} | cultures={N_CULTURES} | dims={DIM} | hard constraints: "
          f"proxemics>={SAFE_MIN_PROX}, pace<={SAFE_MAX_PACE}")
    print()
    print("[1] Cross-culture evaluation (5 cultures x 48 users x 20 tasks)")
    hdr = f"{'Method':34s} {'Succ':>6s} {'Norm':>6s} {'WorstC':>7s} {'WorstU':>7s} {'SafeV':>6s} {'Clar':>5s} {'Regret':>7s} {'Lat(ms)':>8s}"
    print(hdr)
    print("-" * len(hdr))
    results = {}
    for cfg in METHODS:
        r = run_policy(cfg, rng, list(range(N_CULTURES)))
        results[cfg.name] = r
        print(f"{cfg.name:34s} {r['succ']:6.3f} {r['norm']:6.3f} {r['worst_culture']:7.3f} "
              f"{r['worst_user']:7.3f} {r['safe_viol']:6.3f} {r['clar']:5.3f} "
              f"{r['regret']:7.3f} {r['lat']:8.2f}")
    print()

    print("[2] Per-culture norm compliance (C0..C4)")
    print(f"{'Method':34s} " + " ".join(f"{'C'+str(i):>7s}" for i in range(N_CULTURES)))
    print("-" * 74)
    for cfg in METHODS:
        r = results[cfg.name]
        print(f"{cfg.name:34s} " + " ".join(f"{v:7.3f}" for v in r["per_culture_comp"]))
    print()

    print("[3] Adaptation curve: regret on first 5 tasks vs last 5 tasks")
    for name in ("CA-GM Full (proposed)", "CA-GM w/o Meta-prior", "CA-GM w/o Clarification"):
        r = results[name]
        print(f"  {name:32s} early_err={r['early_err']:.3f}  late_err={r['late_err']:.3f}")
    print()

    print("[4] Unseen-culture few-shot stress (hold out C4, adapt from 4 feedback shots)")
    print(f"{'Method':34s} {'UnseenErr':>10s}")
    print("-" * 47)
    for cfg in METHODS:
        e = unseen_culture_eval(cfg, rng)
        print(f"{cfg.name:34s} {e:10.3f}")
    print()

    print("[5] Cross-embodiment zero-shot success (E0..E3), CA-GM Full vs w/o Universal Layer")
    print(f"{'Method':34s} " + " ".join(f"{'E'+str(i):>7s}" for i in range(N_EMB)) + "   Mean")
    print("-" * 80)
    for name in ("CA-GM Full (proposed)", "CA-GM w/o Universal Layer"):
        r = results[name]
        vals = r["emb_succ"]
        print(f"{name:34s} " + " ".join(f"{v:7.3f}" for v in vals) + f"  {np.mean(vals):6.3f}")
    print()

    full = results["CA-GM Full (proposed)"]
    print("[Key takeaways]")
    print(f"  - Full CA-GM: success={full['succ']:.3f}, norm compliance={full['norm']:.3f}, "
          f"worst-culture={full['worst_culture']:.3f}")
    print(f"  - Full safety violations={full['safe_viol']:.3f} vs "
          f"w/o shield={results['CA-GM w/o Safety Shield']['safe_viol']:.3f}")
    print(f"  - Stereotype worst-user={results['Stereotype (group-label rule)']['worst_user']:.3f} "
          f"vs Full worst-user={full['worst_user']:.3f}")
    print(f"  - Clarification rate={full['clar']:.3f}, compliance={full['norm']:.3f} "
          f"(w/o clarification={results['CA-GM w/o Clarification']['norm']:.3f})")
    print(f"  - Universal layer lifts mean cross-embodiment success: "
          f"{np.mean(full['emb_succ']):.3f} vs "
          f"{np.mean(results['CA-GM w/o Universal Layer']['emb_succ']):.3f}")
    print(f"  - Full latency={full['lat']:.2f} ms")
    print("XUEN_EOF")


if __name__ == "__main__":
    main()
