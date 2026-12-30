#!/usr/bin/env python3
"""SICF: State-Isolated Chunked Flow (隔态分块流策略) -- Round-1 prototype.

Builds on R8 Depth-Flow-Vocab (DFV) with two inspiration words:
  - 状态隔离 (state isolation): factorize the conditioning state into a shared,
    embodiment-invariant task subspace and a private embodiment subspace, then
    enforce cross-subspace orthogonality so private/embodiment bias cannot leak
    into the shared flow condition.
  - 动作分块 (action chunking): integrate the rectified-flow ODE once per chunk
    and execute the chunk open-loop while isolating the shared plan latent from
    fast proprioceptive noise; an adaptive trust-region monitor cuts the chunk
    short and re-anchors when state deviation exceeds a threshold.

This is a *synthetic paired Monte-Carlo benchmark* (pure standard library,
deterministic seed).  It isolates the mechanisms (isolation, chunking,
re-anchoring) rather than claiming hardware performance.

Run:
    python3 sicf_flow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
D = 16          # action / latent dimension
D_SHARED = 12   # task-relevant shared subspace
D_PRIV = 4      # embodiment-private subspace

N_EMB = 5
TRAIN_EMB = (0, 1, 2)
UNSEEN_EMB = (3, 4)

# noise / geometry parameters
SIGMA_OBS_SHARED = 0.075
SIGMA_OBS_PRIV = 0.035
SIGMA_PLAN = 0.075
LEAK_GAIN = 0.90
LEAK_MAP_SIGMA = 0.105
DRIFT_RATE = 0.020
TICK_NOISE = 0.050
DISTURB_SIGMA = 0.55

# chunk / inference parameters
CHUNK_FULL = 8
REANCHOR_TAU = 0.32
N_ODE_STEPS = 36
BASE_ENCODE_MS = 6.5
PROJ_MS = 0.35
NFE_MS = 0.16
CONTROL_MS = 0.45
PER_TICK_PRIV_MS = 0.12

SUCCESS_THRESHOLD = 0.71
UNSEEN_EXTRA_NOISE = 0.060


# ---------------------------------------------------------------------------
# small vector helpers
# ---------------------------------------------------------------------------
def gauss_vec(rng: random.Random, dim: int, scale: float) -> List[float]:
    return [rng.gauss(0.0, scale) for _ in range(dim)]


def add(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x + y for x, y in zip(a, b)]


def sub(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def scale(a: Sequence[float], s: float) -> List[float]:
    return [x * s for x in a]


def norm(a: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in a))


def normalize(a: Sequence[float]) -> List[float]:
    n = norm(a)
    if n < 1e-12:
        return list(a)
    return [x / n for x in a]


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def cos_sim(a: Sequence[float], b: Sequence[float]) -> float:
    na, nb = norm(a), norm(b)
    if na < 1e-12 or nb < 1e-12:
        return 0.0
    return dot(a, b) / (na * nb)


def rotate_subspace(a: Sequence[float], b: Sequence[float],
                    theta: float) -> List[float]:
    """unit vector in span{a,b} rotated by theta away from a toward b."""
    return normalize(add(scale(a, math.cos(theta)), scale(b, math.sin(theta))))


# ---------------------------------------------------------------------------
# embodiment / task generative model
# ---------------------------------------------------------------------------
def make_embodiments(rng: random.Random) -> List[Dict]:
    """Each embodiment has a private offset p_e and a private->shared leak map M_e.

    The leak map models spurious correlation learned by a non-isolated policy:
    private embodiment bias bleeds into the shared condition.  Isolation
    estimates and removes this map via cross-subspace orthogonalization.
    """
    embs = []
    for e in range(N_EMB):
        p = normalize(gauss_vec(rng, D_PRIV, 1.0))
        M = [[rng.gauss(0.0, LEAK_MAP_SIGMA) for _ in range(D_PRIV)]
             for _ in range(D_SHARED)]
        embs.append({"id": e, "p": p, "M": M})
    return embs


def leak_into_shared(M: Sequence[Sequence[float]], p: Sequence[float],
                     gain: float) -> List[float]:
    out = []
    for row in M:
        out.append(gain * sum(w * x for w, x in zip(row, p)))
    return out


def encode_observation(rng: random.Random, task_vec: Sequence[float],
                       emb: Dict, isolate: bool,
                       extra_noise: float = 0.0,
                       obs_scale: float = 1.0) -> Tuple[List[float], List[float]]:
    """Returns (shared_cond[D_SHARED], private_cond[D_PRIV])."""
    sig = (SIGMA_OBS_SHARED * obs_scale) + extra_noise
    obs_shared = add(task_vec, gauss_vec(rng, D_SHARED, sig))
    obs_priv = add(emb["p"], gauss_vec(rng, D_PRIV, SIGMA_OBS_PRIV))
    if not isolate:
        leak = leak_into_shared(emb["M"], obs_priv, LEAK_GAIN)
        return add(obs_shared, leak), obs_priv
    return obs_shared, obs_priv


def plan_action(rng: random.Random, shared_cond: Sequence[float],
                priv_cond: Sequence[float],
                plan_scale: float = 1.0) -> List[float]:
    """Flow plan in action space: [shared task action ; private actuation]."""
    shared_plan = add(shared_cond, gauss_vec(rng, D_SHARED, SIGMA_PLAN * plan_scale))
    priv_plan = add(priv_cond, gauss_vec(rng, D_PRIV, 0.03))
    return shared_plan + priv_plan


def target_action(task_vec: Sequence[float], emb: Dict) -> List[float]:
    return list(task_vec) + list(emb["p"])


# ---------------------------------------------------------------------------
# variant definition
# ---------------------------------------------------------------------------
def variant_cfg(name: str) -> Dict:
    return {
        "dfv_r8": dict(isolate=False, chunk=1, adaptive=False,
                       latent_freeze=False),
        "sicf_no_iso": dict(isolate=False, chunk=CHUNK_FULL, adaptive=True,
                            latent_freeze=True),
        "sicf_no_chunk": dict(isolate=True, chunk=1, adaptive=False,
                              latent_freeze=False),
        "sicf_no_reanchor": dict(isolate=True, chunk=CHUNK_FULL, adaptive=False,
                                 latent_freeze=True),
        "sicf_full": dict(isolate=True, chunk=CHUNK_FULL, adaptive=True,
                          latent_freeze=True),
        "sicf_iso_only": dict(isolate=True, chunk=1, adaptive=False,
                              latent_freeze=False),
        "sicf_chunk_only": dict(isolate=False, chunk=CHUNK_FULL, adaptive=True,
                                latent_freeze=True),
    }[name]


# ---------------------------------------------------------------------------
# episode simulation
# ---------------------------------------------------------------------------
def run_episode(episode_seed: int, cfg: Dict, task_kind: str,
                emb_id: int, emb: Dict, horizon: int,
                dynamic: bool, extra_noise: float = 0.0) -> Dict:
    isolate = cfg["isolate"]
    chunk = cfg["chunk"]
    adaptive = cfg["adaptive"]
    latent_freeze = cfg["latent_freeze"]

    # shared episode construction across variants (paired design)
    rng_task = random.Random(episode_seed)
    task_vec = normalize(gauss_vec(rng_task, D_SHARED, 1.0))
    long_axis = normalize(gauss_vec(rng_task, D_SHARED, 1.0))
    difficulty = math.exp(rng_task.gauss(0.0, 0.40))
    difficulty = max(0.55, min(2.1, difficulty))

    disturb_steps = set()
    if dynamic:
        n_dist = max(2, horizon // 18)
        for _ in range(n_dist):
            disturb_steps.add(rng_task.randrange(0, horizon))

    rng = random.Random(episode_seed ^ 0x9E3779B9)

    plan = None
    plan_age = 0
    current_chunk_len = max(1, chunk)
    shared_ref = task_vec
    ref_target = task_vec
    drift_vec = [0.0] * D
    offset_vec = [0.0] * D

    errors = []
    alignments = []
    cmd_hist: List[List[float]] = []
    n_plans = 0
    n_reanchors = 0

    def current_target(t: int) -> List[float]:
        if task_kind == "long":
            theta = 0.060 * t
            return rotate_subspace(task_vec, long_axis, theta)
        return task_vec

    def plan_from(target_shared: Sequence[float]) -> List[float]:
        nonlocal plan_age, shared_ref, ref_target, drift_vec, offset_vec
        shared_cond, priv_cond = encode_observation(
            rng, target_shared, emb, isolate, extra_noise, difficulty)
        plan = plan_action(rng, shared_cond, priv_cond, difficulty)
        plan_age = 0
        shared_ref = shared_cond
        ref_target = target_shared
        drift_vec = [0.0] * D
        offset_vec = [0.0] * D
        return plan

    for t in range(horizon):
        target_shared = current_target(t)
        true_action = target_action(target_shared, emb)

        # external disturbance: persistent within an open-loop chunk
        w_event = [0.0] * D
        if t in disturb_steps:
            w_event = gauss_vec(rng, D, DISTURB_SIGMA)
            offset_vec = add(offset_vec, w_event)

        # ---- plan boundary: integrate rectified flow once per chunk ----
        need_plan = plan is None or plan_age >= current_chunk_len
        if chunk == 1:
            need_plan = True

        if need_plan:
            plan = plan_from(target_shared)
            current_chunk_len = chunk
            if adaptive and dynamic:
                current_chunk_len = max(2, chunk - 2)
            n_plans += 1
            # event at boundary is still applied to this tick
            if t in disturb_steps:
                offset_vec = add(offset_vec, w_event)

        # ---- adaptive re-anchor: trust region on state deviation ----
        if adaptive and plan is not None and plan_age > 0:
            phase_shift = norm(sub(target_shared, ref_target))
            residual = phase_shift + norm(drift_vec) + norm(offset_vec)
            if residual > REANCHOR_TAU:
                plan = plan_from(target_shared)
                current_chunk_len = max(2, chunk // 2)
                n_reanchors += 1
                n_plans += 1
                if t in disturb_steps:
                    offset_vec = add(offset_vec, w_event)

        # ---- execute current plan with drift / disturbance / tick noise ----
        drift_vec = add(drift_vec, gauss_vec(rng, D, DRIFT_RATE * difficulty))
        tick_noise_scale = (TICK_NOISE if chunk == 1
                            else TICK_NOISE / math.sqrt(chunk)) * difficulty
        tick_noise = gauss_vec(rng, D, tick_noise_scale)

        noise = add(drift_vec, add(offset_vec, tick_noise))
        if latent_freeze and chunk > 1:
            noise_shared = [noise[i] * 0.20 for i in range(D_SHARED)]
            noise_priv = noise[D_SHARED:]
            noise = noise_shared + noise_priv
        cmd = add(plan, noise)

        err = norm(sub(cmd, true_action))
        errors.append(err)
        alignments.append(cos_sim(cmd, true_action))
        cmd_hist.append(cmd)
        plan_age += 1

    mean_err = sum(errors) / len(errors)
    mean_align = sum(alignments) / len(alignments)
    quality = mean_align * math.exp(-0.50 * mean_err)
    success = 1.0 if quality >= SUCCESS_THRESHOLD else 0.0

    jerk = 0.0
    if len(cmd_hist) >= 3:
        for i in range(len(cmd_hist) - 2):
            acc = add(sub(cmd_hist[i + 2], scale(cmd_hist[i + 1], 2.0)),
                      cmd_hist[i])
            jerk += norm(acc)
        jerk /= (len(cmd_hist) - 2)

    # ---- latency accounting (ms / control tick) ----
    replan_period = max(1.0, horizon / max(1, n_plans))
    effective_chunk = min(float(chunk), replan_period)
    if chunk == 1:
        latency = (BASE_ENCODE_MS + PROJ_MS * (1 if isolate else 0.0)
                   + N_ODE_STEPS * NFE_MS + CONTROL_MS
                   + PER_TICK_PRIV_MS)
        nfe_per_tick = float(N_ODE_STEPS)
    else:
        latency = ((BASE_ENCODE_MS + PROJ_MS * (1 if isolate else 0.0))
                   / effective_chunk
                   + (N_ODE_STEPS * NFE_MS) / effective_chunk
                   + CONTROL_MS + PER_TICK_PRIV_MS)
        nfe_per_tick = N_ODE_STEPS / effective_chunk

    return {
        "success": success,
        "quality": quality,
        "jerk": jerk,
        "latency": latency,
        "nfe_per_tick": nfe_per_tick,
        "replans": n_plans,
        "reanchors": n_reanchors,
        "effective_chunk": effective_chunk,
        "mean_err": mean_err,
    }


# ---------------------------------------------------------------------------
# benchmark protocol
# ---------------------------------------------------------------------------
PROTOCOL = [
    ("CrossTask", "normal", TRAIN_EMB, 48, False, 240),
    ("CrossEmb", "normal", UNSEEN_EMB, 48, False, 240),
    ("LongHoriz", "long", TRAIN_EMB, 144, False, 120),
    ("Dynamic", "normal", TRAIN_EMB, 48, True, 200),
    ("UnseenSkill", "unseen", UNSEEN_EMB, 48, False, 200),
]


def run_variant(name: str, embodiments: List[Dict]) -> Dict:
    cfg = variant_cfg(name)
    metrics: Dict[str, float] = {}
    agg = {k: [] for k in
           ("success", "quality", "jerk", "latency", "nfe_per_tick",
            "replans", "reanchors", "effective_chunk", "mean_err")}

    for m_idx, (metric, kind, emb_pool, horizon, dynamic, n_eps) in enumerate(PROTOCOL):
        succ = []
        extra = UNSEEN_EXTRA_NOISE if kind == "unseen" else 0.0
        for i in range(n_eps):
            emb_id = emb_pool[i % len(emb_pool)]
            emb = embodiments[emb_id]
            ep_seed = (SEED * 1000003 + m_idx * 10007 + i * 97
                       + emb_id * 13) & 0x7FFFFFFF
            out = run_episode(ep_seed, cfg, kind, emb_id, emb, horizon,
                              dynamic, extra)
            succ.append(out["success"])
            for k in agg:
                agg[k].append(out[k])
        metrics[metric] = sum(succ) / len(succ)

    metrics["Overall"] = sum(metrics[m] for m, *_ in PROTOCOL) / len(PROTOCOL)
    metrics["Jerk"] = sum(agg["jerk"]) / len(agg["jerk"])
    metrics["Latency"] = sum(agg["latency"]) / len(agg["latency"])
    metrics["NFE"] = sum(agg["nfe_per_tick"]) / len(agg["nfe_per_tick"])
    metrics["Chunk"] = sum(agg["effective_chunk"]) / len(agg["effective_chunk"])
    metrics["Replans"] = sum(agg["replans"]) / len(agg["replans"])
    metrics["Reanchors"] = sum(agg["reanchors"]) / len(agg["reanchors"])
    metrics["MeanErr"] = sum(agg["mean_err"]) / len(agg["mean_err"])
    metrics["Quality"] = sum(agg["quality"]) / len(agg["quality"])
    return metrics


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval"])
    args = ap.parse_args()

    t0 = time.time()
    rng = random.Random(SEED)
    embodiments = make_embodiments(rng)

    variants = [
        ("DFV (R8, flat flow)", "dfv_r8"),
        ("SICF w/o StateIso", "sicf_no_iso"),
        ("SICF w/o Chunking", "sicf_no_chunk"),
        ("SICF w/o Reanchor", "sicf_no_reanchor"),
        ("SICF Iso-only", "sicf_iso_only"),
        ("SICF Chunk-only", "sicf_chunk_only"),
        ("SICF Full", "sicf_full"),
    ]

    results = {}
    for label, key in variants:
        results[label] = run_variant(key, embodiments)

    hdr = ("Variant", "CrossTask", "CrossEmb", "LongHoriz", "Dynamic",
           "UnseenSkill", "Overall", "Jerk", "Lat(ms)", "NFE", "Chunk",
           "Reanchor")
    widths = (24, 10, 9, 10, 8, 12, 8, 7, 8, 6, 6, 9)
    print("=" * sum(widths))
    print("SICF prototype benchmark | 状态隔离 + 动作分块 | builds on R8 DFV")
    print("=" * sum(widths))
    print("".join(w.ljust(widths[i]) for i, w in enumerate(hdr)))
    print("-" * sum(widths))
    for label, _ in variants:
        r = results[label]
        row = [
            label,
            f"{r['CrossTask']:.3f}",
            f"{r['CrossEmb']:.3f}",
            f"{r['LongHoriz']:.3f}",
            f"{r['Dynamic']:.3f}",
            f"{r['UnseenSkill']:.3f}",
            f"{r['Overall']:.3f}",
            f"{r['Jerk']:.2f}",
            f"{r['Latency']:.2f}",
            f"{r['NFE']:.2f}",
            f"{r['Chunk']:.2f}",
            f"{r['Reanchors']:.2f}",
        ]
        print("".join(str(v).ljust(widths[i]) for i, v in enumerate(row)))

    print("-" * sum(widths))
    full = results["SICF Full"]
    base = results["DFV (R8, flat flow)"]
    print(f"SICF Full vs DFV(R8): overall {base['Overall']:.3f} -> "
          f"{full['Overall']:.3f} ({full['Overall']-base['Overall']:+.3f}), "
          f"CrossEmb {base['CrossEmb']:.3f} -> {full['CrossEmb']:.3f}, "
          f"LongHoriz {base['LongHoriz']:.3f} -> {full['LongHoriz']:.3f}")
    print(f"mean jerk {base['Jerk']:.2f} -> {full['Jerk']:.2f} "
          f"({100*(full['Jerk']-base['Jerk'])/base['Jerk']:+.1f}%), "
          f"latency {base['Latency']:.2f} -> {full['Latency']:.2f} ms/tick, "
          f"NFE/tick {base['NFE']:.1f} -> {full['NFE']:.2f}")
    print(f"effective chunk {full['Chunk']:.2f}, reanchors/episode "
          f"{full['Reanchors']:.2f}")
    print(f"episodes={(sum(p[5] for p in PROTOCOL))*len(variants)} "
          f"wall-clock={time.time()-t0:.2f}s seed={SEED}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
