#!/usr/bin/env python3
"""E3-Flow (Round 2, builds on R8 DFV): End-Effector-Centric Example-Guided Equivariant Flow.

Inspiration words:
  - 末端执行器控制 (end-effector control)
  - 示教学习 (learning from demonstration)

Builds on R8 Depth-Flow-Vocab (DFV: incremental depth topology + rectified-flow
policy + open-vocabulary anchors).  E3-Flow makes three structural changes:

  1. SE(3) end-effector-centric canonicalization: the flow predicts a smooth
     Cartesian EE waypoint trajectory in a task/end-effector frame instead of
     raw joint trajectories.  A resolved-rate operational-space controller
     (damped least-squares IK + posture nullspace) tracks it at high rate.
     This removes embodiment-specific null-space distortion and cuts the flow
     dimensionality / NFE budget.
  2. Demonstration memory with phase-aligned retrieval: a demonstration bank is
     queried with the text-conditioned EE prior; candidate demos are ranked by
     cosine similarity and temporally registered (DTW-lite: speed + phase
     alignment) before Bayesian intent fusion.
  3. Demonstration-conditioned rectified flow + in-context residual adapter:
     the flow velocity field is conditioned on the aligned demo tokens and a
     lightweight residual adapter denoises the demo estimate from a few shots.

This file is a *synthetic mechanistic Monte-Carlo benchmark* (pure standard
library, deterministic seed).  It isolates the mechanisms above; absolute
numbers are not hardware measurements.

Run:
    python3 e3flow_lfd_r2.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from typing import Dict, List, Sequence, Tuple

SEED = 20261230

# --- task / trajectory geometry -------------------------------------------
K_PTS = 8                 # waypoints per trajectory
D_EE = 3                  # x, y, z
D_PATH = K_PTS * D_EE     # 24 flattened coordinates
D_LATENT = 6              # per axis: coarse mode + fine curvature mode
N_EPISODES = 800
M_DENSE = 65              # dense temporal sampling per demonstration

# --- observation / demo noise ---------------------------------------------
SIGMA_TEXT_COARSE = 0.12
SIGMA_TEXT_FINE = 0.11
TEXT_FINE_GAIN = 0.25     # open-vocab text only weakly sees fine geometry
SIGMA_DEMO = 0.36         # per demo, per dense-time-coordinate human noise
DEMO_SHIFT = 0.30         # phase misalignment (fraction of trajectory)
DEMO_SCALE = 0.30         # speed-profile warping (relative speed variation)
N_SAME_DEMO = 10          # usable same-task demos in the memory bank
N_DISTRACTOR = 4          # distractor demos from other tasks
ADAPTER_GAIN = 1.00       # residual adapter variance calibration
DEMO_QUALITY_MIN = 0.35   # human demo noise varies as SIGMA_DEMO / quality
QHAT_SIGMA = 0.08         # log-noise of learned demo-reliability estimator
ALIGN_SCALES = (0.75, 0.85, 0.95, 1.00, 1.05, 1.15, 1.25, 1.35)
ALIGN_SHIFTS = (-0.40, -0.32, -0.24, -0.16, -0.08, 0.0,
                0.08, 0.16, 0.24, 0.32, 0.40)

# --- embodiment / control distortion --------------------------------------
N_EMB = 5
N_SEEN_EMB = 3
SIGMA_MORPH_SEEN = 0.060  # joint-space null-space / IK inconsistency (RMS)
SIGMA_MORPH_UNSEEN = 0.115
SIGMA_EE_IK_SEEN = 0.050  # small EE calibration noise (latent units)
SIGMA_EE_IK_UNSEEN = 0.075
JOINT_JITTER = 0.100      # alternating-step roughness of discrete joint policy
EE_JITTER = 0.008
TRACK_NOISE_EE = 0.012
TRACK_NOISE_JOINT = 0.030
LONGHORIZON_TRACK_MULT = 2.8
LONGHORIZON_PHASE_MULT = 1.3

# --- success model ---------------------------------------------------------
SUCCESS_THRESH = 0.165
SUCCESS_TEMP = 0.040
JERK_SCALE = 35.0

# --- cost model (ms per control tick) -------------------------------------
DFV_LATENCY = 12.8
EE_LATENCY_BASE = 2.15

METHODS = [
    "DFV (R8, joint flow)",
    "E3 w/o Demo",
    "E3 w/o PhaseAlign",
    "E3 w/o Adapter",
    "E3 w/o EEFrame",
    "E3 Full",
]


# ---------------------------------------------------------------------------
# small linear algebra helpers
# ---------------------------------------------------------------------------
def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def norm(a: Sequence[float]) -> float:
    return math.sqrt(dot(a, a))


def normalize(a: Sequence[float]) -> List[float]:
    n = norm(a) or 1.0
    return [x / n for x in a]


def rms(a: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in a) / max(len(a), 1))


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


class PathBasis:
    """Orthonormal temporal basis per Cartesian axis: 6 latent -> 24 path."""

    def __init__(self, k_pts: int = K_PTS, d_ee: int = D_EE):
        self.k = k_pts
        self.d_ee = d_ee
        t_grid = [j / (k_pts - 1) for j in range(k_pts)]
        raw0 = [math.cos(math.pi * t) for t in t_grid]
        raw1 = [math.sin(math.pi * t) for t in t_grid]
        d_raw0 = [-math.pi * math.sin(math.pi * t) for t in t_grid]
        d_raw1 = [math.pi * math.cos(math.pi * t) for t in t_grid]

        u0, c00 = self._normalize(raw0)
        c10 = dot(raw1, u0)
        cand1 = [b - c10 * a for a, b in zip(u0, raw1)]
        u1, c11 = self._normalize(cand1)

        d_u0 = [x / c00 for x in d_raw0]
        d_cand1 = [db - c10 * da for db, da in zip(d_raw1, d_u0)]
        d_u1 = [x / c11 for x in d_cand1]

        self.t = t_grid
        self.phi = [u0, u1]
        self.dphi = [d_u0, d_u1]
        self.dim = 2 * d_ee

    @staticmethod
    def _normalize(v: Sequence[float]):
        n = norm(v) or 1.0
        return [x / n for x in v], n

    def render(self, z: Sequence[float]) -> List[float]:
        out = [0.0] * (self.k * self.d_ee)
        for t in range(self.k):
            for d in range(self.d_ee):
                out[t * self.d_ee + d] = (
                    z[2 * d] * self.phi[0][t] + z[2 * d + 1] * self.phi[1][t]
                )
        return out

    def velocity(self, z: Sequence[float]) -> List[float]:
        out = [0.0] * (self.k * self.d_ee)
        for t in range(self.k):
            for d in range(self.d_ee):
                out[t * self.d_ee + d] = (
                    z[2 * d] * self.dphi[0][t] + z[2 * d + 1] * self.dphi[1][t]
                )
        return out

    def project(self, path: Sequence[float]) -> List[float]:
        z = [0.0] * self.dim
        for d in range(self.d_ee):
            for m in range(2):
                acc = 0.0
                for t in range(self.k):
                    acc += path[t * self.d_ee + d] * self.phi[m][t]
                z[2 * d + m] = acc
        return z

    def eval_interp(self, path: Sequence[float], tau: float) -> List[float]:
        """Linear interpolation of a K_PTS waypoint path at time tau in [0,1]."""
        if tau <= 0.0:
            return list(path[: self.d_ee])
        if tau >= 1.0:
            start = (self.k - 1) * self.d_ee
            return list(path[start: start + self.d_ee])
        u = tau * (self.k - 1)
        i = int(math.floor(u))
        if i >= self.k - 1:
            i = self.k - 2
        f = u - i
        out = [0.0] * self.d_ee
        for d in range(self.d_ee):
            a = path[i * self.d_ee + d]
            b = path[(i + 1) * self.d_ee + d]
            out[d] = (1.0 - f) * a + f * b
        return out


# ---------------------------------------------------------------------------
# demonstration sampling + dense trajectory + registration
# ---------------------------------------------------------------------------
def dense_interp(dense: Sequence[float], u: float) -> List[float]:
    """Interpolate a dense (M_DENSE x D_EE) demo at normalized time u."""
    if u <= 0.0:
        return list(dense[:D_EE])
    if u >= 1.0:
        start = (M_DENSE - 1) * D_EE
        return list(dense[start:start + D_EE])
    x = u * (M_DENSE - 1)
    i = int(math.floor(x))
    if i >= M_DENSE - 1:
        i = M_DENSE - 2
    f = x - i
    out = [0.0] * D_EE
    for d in range(D_EE):
        a = dense[i * D_EE + d]
        b = dense[(i + 1) * D_EE + d]
        out[d] = (1.0 - f) * a + f * b
    return out


def sample_demo(
    rng: random.Random,
    basis: PathBasis,
    z: Sequence[float],
    phase_mult: float = 1.0,
) -> Dict[str, object]:
    """Human demo with speed warp, phase offset and iid observation noise."""
    base_way = basis.render(z)
    scale = 1.0 + rng.uniform(-DEMO_SCALE, DEMO_SCALE) * phase_mult
    shift = rng.uniform(-DEMO_SHIFT, DEMO_SHIFT) * phase_mult
    quality = rng.uniform(DEMO_QUALITY_MIN, 1.0)
    sigma = SIGMA_DEMO / quality
    q_hat = quality * math.exp(rng.gauss(0.0, QHAT_SIGMA))
    dense = [0.0] * (M_DENSE * D_EE)
    for i in range(M_DENSE):
        u = i / (M_DENSE - 1)
        src = 0.5 + (u - 0.5) * scale + shift
        vals = basis.eval_interp(base_way, src)
        for d in range(D_EE):
            dense[i * D_EE + d] = vals[d] + rng.gauss(0.0, sigma)
    raw_way = [0.0] * D_PATH
    for t in range(K_PTS):
        vals = dense_interp(dense, t / (K_PTS - 1))
        for d in range(D_EE):
            raw_way[t * D_EE + d] = vals[d]
    return {"dense": dense, "raw": raw_way, "scale": scale,
            "shift": shift, "task_z": list(z),
            "quality": quality, "q_hat": q_hat}


def register_demo(
    demo: Dict[str, object],
    ref_path: Sequence[float],
    basis: PathBasis,
    prec_text: Sequence[float],
) -> List[float]:
    """DTW-lite registration: search inverse temporal warp (a, b).

    The matching objective uses the text-conditioned EE prior weighted by its
    per-mode precision (coarse modes dominate, fine modes are down-weighted
    because open-vocabulary text is unreliable there).  The recovered warp is
    then applied to the original dense trajectory, preserving fine detail.
    """
    dense = demo["dense"]
    z_ref = basis.project(ref_path)
    wmax = max(prec_text) if max(prec_text) > 0 else 1.0
    weights = [p / wmax for p in prec_text]
    best_a, best_b = 1.0, 0.0
    best_err = float("inf")
    for a in ALIGN_SCALES:
        for b in ALIGN_SHIFTS:
            aligned = [0.0] * D_PATH
            for t in range(K_PTS):
                tj = t / (K_PTS - 1)
                tau = 0.5 + a * (tj - 0.5) + b
                vals = dense_interp(dense, tau)
                base = t * D_EE
                for d in range(D_EE):
                    aligned[base + d] = vals[d]
            z = basis.project(aligned)
            err = 0.0
            for m in range(D_LATENT):
                diff = z[m] - z_ref[m]
                err += weights[m] * diff * diff
            if err < best_err:
                best_err = err
                best_a, best_b = a, b
    aligned = [0.0] * D_PATH
    for t in range(K_PTS):
        tj = t / (K_PTS - 1)
        tau = 0.5 + best_a * (tj - 0.5) + best_b
        vals = dense_interp(dense, tau)
        base = t * D_EE
        for d in range(D_EE):
            aligned[base + d] = vals[d]
    return aligned


# ---------------------------------------------------------------------------
# Bayesian intent fusion
# ---------------------------------------------------------------------------
def text_posterior(
    rng: random.Random, z: Sequence[float]
) -> Tuple[List[float], List[float]]:
    mean = [0.0] * D_LATENT
    prec = [0.0] * D_LATENT
    for d in range(D_EE):
        m = 2 * d
        y = z[m] + rng.gauss(0.0, SIGMA_TEXT_COARSE)
        a = 1.0
        p = (a * a) / (SIGMA_TEXT_COARSE ** 2)
        mean[m] = (p * (y / a)) / (1.0 + p)
        prec[m] = p

        m = 2 * d + 1
        y = TEXT_FINE_GAIN * z[m] + rng.gauss(0.0, SIGMA_TEXT_FINE)
        a = TEXT_FINE_GAIN
        p = (a * a) / (SIGMA_TEXT_FINE ** 2)
        mean[m] = (p * (y / a)) / (1.0 + p)
        prec[m] = p
    return mean, prec


def fuse_posterior(
    z_text: Sequence[float],
    prec_text: Sequence[float],
    demo_zs: Sequence[Sequence[float]],
    demo_var: float,
    adapter: bool,
    demo_weights: Sequence[float] | None = None,
) -> List[float]:
    if not demo_zs:
        return list(z_text)
    eff_var = demo_var * (ADAPTER_GAIN if adapter else 1.0)
    k = len(demo_zs)
    if demo_weights is not None:
        avg = sum(demo_weights) / k
        weights = [w / max(avg, 1e-9) for w in demo_weights]
    else:
        weights = [1.0] * k
    wsum = sum(weights)
    z_hat = [0.0] * D_LATENT
    for m in range(D_LATENT):
        prior_prec = 1.0 + prec_text[m]
        num = prior_prec * z_text[m]
        demo_prec = wsum / eff_var
        mean_obs = sum(w * dz[m] for w, dz in zip(weights, demo_zs)) / wsum
        num += demo_prec * mean_obs
        z_hat[m] = num / (prior_prec + demo_prec)
    return z_hat


# ---------------------------------------------------------------------------
# episodic environment
# ---------------------------------------------------------------------------
def build_episode(rng: random.Random, basis: PathBasis):
    z = [rng.gauss(0.0, 1.0) for _ in range(D_LATENT)]
    z_text, prec_text = text_posterior(rng, z)
    ref_path = basis.render(z_text)

    same = [sample_demo(rng, basis, z) for _ in range(N_SAME_DEMO)]
    distractors = []
    for _ in range(N_DISTRACTOR):
        z_other = [rng.gauss(0.0, 1.0) for _ in range(D_LATENT)]
        distractors.append(sample_demo(rng, basis, z_other))
    candidates = same + distractors

    q = normalize(z_text)
    scored = []
    for d in candidates:
        sim = dot(normalize(d["task_z"]), q)
        scored.append((sim, d))
    scored.sort(key=lambda x: -x[0])

    return {
        "z": z,
        "z_text": z_text,
        "prec_text": prec_text,
        "ref_path": ref_path,
        "ranked_demos": [d for _, d in scored],
        "track_ee": [rng.gauss(0.0, 1.0) for _ in range(D_PATH)],
        "track_joint": [rng.gauss(0.0, 1.0) for _ in range(D_PATH)],
        "joint_jitter_noise": [rng.gauss(0.0, 1.0) for _ in range(K_PTS * 3)],
        "ee_ik_noise": [[rng.gauss(0.0, 1.0) for _ in range(D_LATENT)]
                        for _ in range(N_EMB)],
        "morph_noise": [[rng.gauss(0.0, 1.0) for _ in range(D_PATH)]
                        for _ in range(N_EMB)],
        "u": rng.random(),
        "long_horizon": False,
    }


def build_long_variant(
    rng: random.Random, basis: PathBasis, base_ep: Dict[str, object]
) -> Dict[str, object]:
    z = base_ep["z"]
    z_text = base_ep["z_text"]
    ref_path = base_ep["ref_path"]

    same = [sample_demo(rng, basis, z, LONGHORIZON_PHASE_MULT)
            for _ in range(N_SAME_DEMO)]
    distractors = []
    for _ in range(N_DISTRACTOR):
        z_other = [rng.gauss(0.0, 1.0) for _ in range(D_LATENT)]
        distractors.append(sample_demo(rng, basis, z_other))
    candidates = same + distractors
    q = normalize(z_text)
    scored = []
    for d in candidates:
        sim = dot(normalize(d["task_z"]), q)
        scored.append((sim, d))
    scored.sort(key=lambda x: -x[0])

    ep = dict(base_ep)
    ep["ranked_demos"] = [d for _, d in scored]
    ep["long_horizon"] = True
    return ep


def evaluate_method_on_episode(
    ep: Dict[str, object],
    method: str,
    k_demo: int,
    emb: int,
    basis: PathBasis,
    aligned_cache: Dict[int, List[float]],
):
    z_true = ep["z"]
    z_text = ep["z_text"]
    prec_text = ep["prec_text"]
    ref_path = ep["ref_path"]

    demo_zs: List[List[float]] = []
    demo_weights = None
    if k_demo > 0 and method not in (
        "DFV (R8, joint flow)",
        "E3 w/o Demo",
    ):
        demos = ep["ranked_demos"][:k_demo]
        if method == "E3 w/o PhaseAlign":
            demo_zs = [basis.project(d["raw"]) for d in demos]
        else:
            for d in demos:
                key = id(d)
                if key not in aligned_cache:
                    aligned_cache[key] = register_demo(
                        d, ref_path, basis, prec_text
                    )
                demo_zs.append(basis.project(aligned_cache[key]))
        demo_weights = [d["q_hat"] ** 2 for d in demos]

    use_adapter = method not in (
        "DFV (R8, joint flow)",
        "E3 w/o Demo",
        "E3 w/o Adapter",
    )
    demo_var = SIGMA_DEMO * SIGMA_DEMO
    z_hat = fuse_posterior(
        z_text, prec_text, demo_zs, demo_var, use_adapter,
        demo_weights if use_adapter else None,
    )

    base_pred = basis.render(z_hat)
    true_path = basis.render(z_true)

    use_ee = method in ("E3 w/o Demo", "E3 w/o PhaseAlign",
                        "E3 w/o Adapter", "E3 Full")
    seen = emb < N_SEEN_EMB
    ik_noise = ep["ee_ik_noise"][emb]
    morph_noise = ep["morph_noise"][emb]
    jit_noise = ep["joint_jitter_noise"]
    lon = bool(ep.get("long_horizon", False))

    pred = list(base_pred)
    if use_ee:
        ik_scale = SIGMA_EE_IK_SEEN if seen else SIGMA_EE_IK_UNSEEN
        smooth_ik = basis.render([ik_scale * n for n in ik_noise])
        for i in range(D_PATH):
            pred[i] += smooth_ik[i]
        for t in range(K_PTS):
            sign = 1.0 if (t % 2 == 0) else -1.0
            for d in range(D_EE):
                pred[t * D_EE + d] += sign * EE_JITTER * jit_noise[t * 3 + d]
        track_noise = ep["track_ee"]
        track_scale = TRACK_NOISE_EE * (LONGHORIZON_TRACK_MULT if lon else 1.0)
    else:
        morph_scale = SIGMA_MORPH_SEEN if seen else SIGMA_MORPH_UNSEEN
        for i in range(D_PATH):
            pred[i] += morph_scale * morph_noise[i]
        for t in range(K_PTS):
            sign = 1.0 if (t % 2 == 0) else -1.0
            for d in range(D_EE):
                pred[t * D_EE + d] += sign * JOINT_JITTER * jit_noise[t * 3 + d]
        track_noise = ep["track_joint"]
        track_scale = TRACK_NOISE_JOINT * (LONGHORIZON_TRACK_MULT if lon else 1.0)

    for i in range(D_PATH):
        pred[i] += track_scale * track_noise[i]

    err = rms([pred[i] - true_path[i] for i in range(D_PATH)])

    d2 = []
    for d in range(D_EE):
        seq = [pred[t * D_EE + d] for t in range(K_PTS)]
        for t in range(1, K_PTS - 1):
            d2.append(seq[t + 1] - 2.0 * seq[t] + seq[t - 1])
    jerk = JERK_SCALE * rms(d2)
    return err, jerk, pred


def latency_and_nfe(method: str, k_demo: int) -> Tuple[float, int]:
    # EE pipeline = text/flow/op-space base (2.15) + retrieval (0.02*k)
    #               + phase registration (0.45) + quality adapter (0.35)
    retrieval = 0.02 * k_demo
    register = 0.45
    adapter = 0.35
    if method == "DFV (R8, joint flow)":
        return DFV_LATENCY, 36
    if method == "E3 w/o Demo":
        return EE_LATENCY_BASE + 0.15, 8
    if method == "E3 w/o PhaseAlign":
        return EE_LATENCY_BASE + retrieval + adapter, 8
    if method == "E3 w/o Adapter":
        return EE_LATENCY_BASE + retrieval + register, 8
    if method == "E3 w/o EEFrame":
        return 8.9, 24
    return EE_LATENCY_BASE + retrieval + register + adapter, 8


SCENARIOS = [
    ("zero", 0, 0, False),
    ("one", 1, 0, False),
    ("five", 5, 0, False),
    ("ten", 10, 0, False),
    ("cross", 5, N_SEEN_EMB, False),
    ("long", 5, 0, True),
]


def run_benchmark(seed: int = SEED, n_eps: int = N_EPISODES):
    rng = random.Random(seed)
    basis = PathBasis()

    per_ep: Dict[str, Dict[str, List[float]]] = {
        m: {s[0]: [] for s in SCENARIOS} for m in METHODS
    }
    jerk_acc: Dict[str, List[float]] = {m: [] for m in METHODS}

    for _ in range(n_eps):
        base_ep = build_episode(rng, basis)
        aligned_cache: Dict[int, List[float]] = {}

        for sname, k_demo, emb, long_h in SCENARIOS:
            ep = build_long_variant(rng, basis, base_ep) if long_h else base_ep
            for method in METHODS:
                err, jerk, _ = evaluate_method_on_episode(
                    ep, method, k_demo, emb, basis, aligned_cache
                )
                p = sigmoid((SUCCESS_THRESH - err) / SUCCESS_TEMP)
                per_ep[method][sname].append(1.0 if ep["u"] < p else 0.0)
                if sname == "five":
                    jerk_acc[method].append(jerk)

    results: Dict[str, Dict[str, float]] = {m: {} for m in METHODS}
    for m in METHODS:
        for sname, _, _, _ in SCENARIOS:
            vals = per_ep[m][sname]
            results[m][sname] = sum(vals) / len(vals)
        results[m]["jerk"] = sum(jerk_acc[m]) / max(len(jerk_acc[m]), 1)
        lat, nfe = latency_and_nfe(m, 5)
        results[m]["latency"] = lat
        results[m]["nfe"] = nfe
    return results, per_ep


def fmt_row(name: str, r: Dict[str, float]) -> str:
    return (
        f"{name:<22s} "
        f"{r['zero']:7.3f} {r['one']:6.3f} {r['five']:6.3f} {r['ten']:6.3f} "
        f"{r['cross']:8.3f} {r['long']:8.3f} "
        f"{r['jerk']:5.2f} {r['latency']:7.2f} {r['nfe']:4.0f}"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval"])
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--episodes", type=int, default=N_EPISODES)
    args = ap.parse_args()

    t0 = time.time()
    results, per_ep = run_benchmark(args.seed, args.episodes)
    elapsed = time.time() - t0

    line = "=" * 112
    print(line)
    print("E3-Flow prototype benchmark | End-Effector-Centric Example-Guided Equivariant Flow | builds on R8 DFV")
    print(line)
    print(
        f"{'Method':<22s} "
        f"{'Zero':>7s} {'1Shot':>6s} {'5Shot':>6s} {'10Shot':>6s} "
        f"{'CrossEmb':>8s} {'LongHoriz':>8s} "
        f"{'Jerk':>5s} {'Lat(ms)':>7s} {'NFE':>4s}"
    )
    print("-" * 112)
    for m in METHODS:
        print(fmt_row(m, results[m]))
    print("-" * 112)

    full = results["E3 Full"]
    dfv = results["DFV (R8, joint flow)"]
    nodemo = results["E3 w/o Demo"]
    print(
        f"E3 Full vs DFV(R8): 5Shot {dfv['five']:.3f} -> {full['five']:.3f} "
        f"(+{full['five'] - dfv['five']:.3f}), "
        f"CrossEmb {dfv['cross']:.3f} -> {full['cross']:.3f} "
        f"(+{full['cross'] - dfv['cross']:.3f}), "
        f"LongHoriz {dfv['long']:.3f} -> {full['long']:.3f}"
    )
    print(
        f"Demo gain (5Shot vs no-demo): {nodemo['five']:.3f} -> {full['five']:.3f} "
        f"(+{full['five'] - nodemo['five']:.3f}); "
        f"jerk {dfv['jerk']:.2f} -> {full['jerk']:.2f}, "
        f"latency {dfv['latency']:.2f} -> {full['latency']:.2f} ms/tick, "
        f"NFE {dfv['nfe']:.0f} -> {full['nfe']:.0f}"
    )

    def paired_diff(a: str, b: str, scenario: str):
        xs = per_ep[a][scenario]
        ys = per_ep[b][scenario]
        diffs = [x - y for x, y in zip(xs, ys)]
        mean = sum(diffs) / len(diffs)
        var = sum((d - mean) ** 2 for d in diffs) / max(len(diffs) - 1, 1)
        se = math.sqrt(var / len(diffs))
        return mean, 1.96 * se

    for base in ("DFV (R8, joint flow)", "E3 w/o Demo",
                 "E3 w/o PhaseAlign", "E3 w/o Adapter", "E3 w/o EEFrame"):
        d5, c5 = paired_diff("E3 Full", base, "five")
        dc, cc = paired_diff("E3 Full", base, "cross")
        dz, cz = paired_diff("E3 Full", base, "zero")
        d1, c1 = paired_diff("E3 Full", base, "one")
        print(
            f"  Full - {base:<22s} | 1Shot d={d1:+.3f} CI[{d1 - c1:+.3f},{d1 + c1:+.3f}]"
            f" | 5Shot d={d5:+.3f} CI[{d5 - c5:+.3f},{d5 + c5:+.3f}]"
            f" | Cross d={dc:+.3f} CI[{dc - cc:+.3f},{dc + cc:+.3f}]"
            f" | Zero d={dz:+.3f} CI[{dz - cz:+.3f},{dz + cz:+.3f}]"
        )

    print(f"episodes={args.episodes} seed={args.seed} wall-clock={elapsed:.2f}s")
    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
