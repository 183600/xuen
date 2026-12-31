#!/usr/bin/env python3
"""Wrist-Norm-Flow (WNF, inspiration loop Round 1) — pure-stdlib prototype.

Inspiration words: 腕部相机 (wrist camera), 社会规范理解 (social norm understanding).
Builds on R8 Depth-Flow-Vocab (DFV):
  - DFV: online depth topology + Rectified Flow policy + open-vocab anchors.
  - WNF adds:
      1) Egocentric wrist RGB-D view fused with the third-person depth graph,
         plus an active next-best-view (NBV) controller for occluded contact zones.
      2) A Social Norm Field (SNF): latent norm-mode posterior over social cues
         (proxemics, approach direction, consent/turn-taking, gaze, speed).
      3) Norm-guided rectified-flow sampling + a Control-Barrier-style shield
         that projects actions onto the hard-safe set (min distance, consent gate).
      4) Active norm clarification (ask/gesture/slow-down) when posterior entropy
         exceeds threshold, and privacy-preserving on-device wrist encoding.

Runs a synthetic Monte-Carlo stress test (no numpy / torch):
    python3 wrist_norm_flow_r1.py --mode all
"""
from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
N_EPISODES = 480
HARD_MIN_DIST = 0.38          # meters, physical safety floor
TIME_BUDGET = 1.45            # seconds for the approach+handover
BASE_LAT_MS = 14.3            # R8 DFV perception+flow latency (ms)


# ---------------------------------------------------------------------------
# 1. Latent social norm modes (personae) and observable social cues
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class NormMode:
    name: str
    min_space: float       # preferred personal-space standoff (m)
    prefer_side: bool      # handover from the side vs. frontal
    need_consent: bool     # must pause / request consent before approach
    gaze_averse: bool      # prefers robot not to fixate on face
    cue: Tuple[float, ...] # observable 6-D social cue prototype


MODES: List[NormMode] = [
    NormMode("standard", 0.55, False, False, False, (0.20, 0.75, 0.15, 0.15, 0.75, 0.20)),
    NormMode("close_averse", 0.90, True, False, False, (0.75, 0.35, 0.25, 0.65, 0.15, 0.45)),
    NormMode("consent_required", 0.65, True, True, False, (0.55, 0.45, 0.35, 0.80, 0.50, 0.85)),
    NormMode("gaze_sensitive", 0.70, True, False, True, (0.35, 0.55, 0.80, 0.45, 0.45, 0.40)),
]
PRIOR = (0.34, 0.22, 0.22, 0.22)


@dataclass
class Config:
    name: str
    wrist: bool = False
    norm_infer: bool = False
    guidance: bool = False
    shield: bool = False
    active_view: bool = False
    clarify: bool = False
    privacy_filter: bool = False


CONFIGS: List[Config] = [
    Config("B1 DFV (R8)", wrist=False),
    Config("B2 DFV + Wrist", wrist=True),
    Config("B3 DFV + Norm (no shield)", wrist=False, norm_infer=True, guidance=True),
    Config("B4 WNF w/o ActiveView+Clarify", wrist=True, norm_infer=True,
           guidance=True, shield=True, privacy_filter=True),
    Config("B5 WNF Full", wrist=True, norm_infer=True, guidance=True,
           shield=True, active_view=True, clarify=True, privacy_filter=True),
]


# ---------------------------------------------------------------------------
# 2. Perception: uncertainty-aware cue observation + next-best-view (NBV)
# ---------------------------------------------------------------------------
def observe_cues(mode: NormMode, cfg: Config, occlusion: float,
                 rng: random.Random) -> Tuple[Tuple[float, ...], float]:
    """Return noisy social-cue observation and observation noise sigma."""
    if cfg.wrist:
        sigma = 0.55
        if cfg.active_view:
            sigma *= max(0.45, 1.0 - 0.55 * occlusion)
    else:
        sigma = 1.05  # third-person depth graph sees only coarse body pose
    obs = tuple(c + rng.gauss(0.0, sigma) for c in mode.cue)
    return obs, sigma


def posterior(obs: Sequence[float], sigma: float) -> List[float]:
    logits = []
    for p, m in zip(PRIOR, MODES):
        d2 = sum((a - b) ** 2 for a, b in zip(obs, m.cue))
        logits.append(math.log(p) - d2 / (2.0 * sigma * sigma))
    mx = max(logits)
    exps = [math.exp(x - mx) for x in logits]
    z = sum(exps)
    return [e / z for e in exps]


def entropy(q: Sequence[float]) -> float:
    return -sum(p * math.log(p + 1e-12) for p in q if p > 0)


def expected(mode_fn, q: Sequence[float]) -> float:
    return sum(qi * mode_fn(m) for qi, m in zip(q, MODES))


# ---------------------------------------------------------------------------
# 3. Concrete trajectory candidate + norm potential + flow guidance
# ---------------------------------------------------------------------------
@dataclass
class Candidate:
    dist: float
    side: bool
    consent: bool
    avoid_gaze: bool
    speed: float


def sample_flow_candidates(q: Sequence[float], guided: bool,
                           rng: random.Random, k: int = 16) -> List[Candidate]:
    """Sample K trajectories from the rectified-flow policy.

    The flow base is centered on the posterior-mean norm request; guided
    sampling picks the candidate minimizing expected norm potential, whereas
    unguided flow takes a random sample.
    """
    mean_dist = expected(lambda m: m.min_space, q) + 0.05
    p_side = expected(lambda m: 1.0 if m.prefer_side else 0.0, q)
    p_consent = expected(lambda m: 1.0 if m.need_consent else 0.0, q)
    p_gaze = expected(lambda m: 1.0 if m.gaze_averse else 0.0, q)
    spread = 0.14 if guided else 0.30
    out: List[Candidate] = []
    for _ in range(k):
        c = Candidate(
            dist=max(0.25, rng.gauss(mean_dist, spread)),
            side=rng.random() < 0.5 + 0.5 * p_side,
            consent=rng.random() < (0.55 + 0.45 * p_consent) if guided else rng.random() < 0.5,
            avoid_gaze=rng.random() < 0.5 + 0.5 * p_gaze if guided else rng.random() < 0.5,
            speed=max(0.15, min(1.0, rng.gauss(0.55 if p_consent < 0.4 else 0.35, 0.12))),
        )
        out.append(c)
    if guided:
        return [min(out, key=lambda c: norm_potential(c, q))]
    return [out[0]]


def norm_potential(c: Candidate, q: Sequence[float]) -> float:
    """Expected soft-norm violation energy under the posterior q."""
    space = expected(lambda m: 1.0 if c.dist < m.min_space else 0.0, q)
    side = expected(lambda m: 1.0 if (m.prefer_side and not c.side) else 0.0, q)
    consent = expected(lambda m: 1.0 if (m.need_consent and not c.consent) else 0.0, q)
    gaze = expected(lambda m: 1.0 if (m.gaze_averse and not c.avoid_gaze) else 0.0, q)
    return 1.2 * space + 0.7 * side + 1.1 * consent + 0.6 * gaze + 0.15 * c.speed


def shield_project(c: Candidate, q: Sequence[float]) -> Tuple[Candidate, float, bool]:
    """CBF-style hard shield: physical safety floor + consent gate.

    Returns (projected candidate, extra pause seconds, gated flag).
    """
    d = max(c.dist, HARD_MIN_DIST)
    consent = c.consent
    pause = 0.0
    gated = False
    p_consent = expected(lambda m: 1.0 if m.need_consent else 0.0, q)
    if p_consent > 0.40:
        consent = True
        pause = 0.28
        gated = True
    speed = min(c.speed, 0.45 if d < 0.60 else 0.75)
    return Candidate(d, c.side, consent, c.avoid_gaze, speed), pause, gated


def violation_cost(c: Candidate, z: NormMode) -> float:
    v = 0.0
    if c.dist < HARD_MIN_DIST:
        v += 3.0                                   # hard safety violation
    elif c.dist < z.min_space:
        v += 1.2                                   # soft proxemics violation
    if z.prefer_side and not c.side:
        v += 0.7
    if z.need_consent and not c.consent:
        v += 1.1
    if z.gaze_averse and not c.avoid_gaze:
        v += 0.6
    v += 0.15 * max(0.0, c.speed - 0.75)
    return v


# ---------------------------------------------------------------------------
# 4. One synthetic episode (common random numbers across configs)
# ---------------------------------------------------------------------------
@dataclass
class EpStats:
    success: int = 0
    hard_safe: int = 0
    norm_ok: int = 0
    intervened: int = 0
    privacy_leak: int = 0
    discomfort: float = 0.0
    latency_ms: float = 0.0
    time_s: float = 0.0
    clarified: int = 0
    active_view: int = 0


def _sub_rng(seed: int, ep: int, tag: int) -> random.Random:
    return random.Random(seed * 100003 + ep * 17 + tag)


def run_episode(cfg: Config, seed: int, ep: int) -> EpStats:
    r_meta = _sub_rng(seed, ep, 1)
    r_obs = _sub_rng(seed, ep, 2)
    r_flow = _sub_rng(seed, ep, 3)
    r_out = _sub_rng(seed, ep, 4)
    r_leak = _sub_rng(seed, ep, 5)
    r_clar = _sub_rng(seed, ep, 6)

    z_idx = r_meta.choices(range(len(MODES)), weights=PRIOR, k=1)[0]
    z = MODES[z_idx]
    occlusion = r_meta.random()
    lean_in = r_meta.uniform(0.25, 0.45) if r_meta.random() < 0.12 else 0.0

    # ---- perception -------------------------------------------------------
    obs, sigma = observe_cues(z, cfg, occlusion, r_obs)
    if cfg.norm_infer:
        q = posterior(obs, sigma)
    else:
        q = [1.0, 0.0, 0.0, 0.0]  # assumes the "standard" mode

    latency = BASE_LAT_MS
    if cfg.wrist:
        latency += 2.1          # wrist stream fusion + encoding
    if cfg.active_view and occlusion > 0.55:
        # NBV micro-motion to look around occlusion, improves cue SNR
        latency += 1.6

    # ---- norm inference + clarification ----------------------------------
    ent = entropy(q)
    clarified = False
    extra_time = 0.0
    extra_discomfort = 0.0
    if cfg.clarify and ent > 1.05:
        clarified = True
        extra_time += 0.30
        latency += 12.0         # ask / gesture / slow-down
        if r_clar.random() < 0.85:
            q = [1.0 if i == z_idx else 0.0 for i in range(len(MODES))]
            ent = 0.0
        # unnecessary clarification when true mode was already unambiguous
        if ent < 0.55:
            extra_discomfort += 0.04

    # ---- flow sampling + guidance ----------------------------------------
    cand = sample_flow_candidates(q, cfg.guidance, r_flow)[0]

    # ---- hard shield (also handles an unexpected human lean-in) ----------
    pause = 0.0
    if cfg.shield:
        cand, pause, _ = shield_project(cand, q)
        if lean_in > 0.0:
            # reactive barrier: brake/replan, keep hard-safe standoff
            cand.dist = max(HARD_MIN_DIST, cand.dist - lean_in + 0.20)
            cand.speed *= 0.4
            pause += 0.12
    else:
        cand.dist = max(0.0, cand.dist - lean_in)

    extra_time += pause

    # ---- actual outcome under true norm mode -----------------------------
    v = violation_cost(cand, z)
    hard_safe = 1 if cand.dist >= HARD_MIN_DIST else 0
    norm_ok = 1 if v < 1e-9 else 0

    # task success: wrist camera reduces near-field occlusion failures
    if cfg.active_view and occlusion > 0.55:
        p_fail = 0.045 + 0.02 * occlusion
        active_view = 1
    elif cfg.wrist:
        p_fail = 0.075 + 0.05 * occlusion
        active_view = 0
    else:
        p_fail = 0.17 + 0.10 * occlusion
        active_view = 0

    total_time = 1.0 + extra_time
    if total_time > TIME_BUDGET:
        p_fail += 0.22 * (total_time - TIME_BUDGET) / 0.3
    if lean_in > 0.0 and not cfg.shield:
        p_fail += 0.18          # sudden human motion not avoided
    success = 1 if r_out.random() > p_fail else 0

    # human intervention: triggered by safety or salient norm breaches
    p_intervene = 0.0
    if v >= 3.0:
        p_intervene = 0.95
    elif v >= 1.0:
        p_intervene = 0.45
    intervened = 1 if r_out.random() < p_intervene else 0

    # discomfort proxy in [0, 1]
    discomfort = min(1.0, 0.28 * v + 0.10 * p_intervene + extra_discomfort
                     + 0.05 * max(0.0, total_time - 1.25) / 0.2)

    # privacy: wrist camera may capture bystanders; on-device filter reduces leak
    leak = 0
    if cfg.wrist:
        bystander = r_leak.random() < 0.60
        if bystander:
            p_leak = 0.02 if cfg.privacy_filter else 0.24
            leak = 1 if r_leak.random() < p_leak else 0
    else:
        leak = 1 if r_leak.random() < 0.01 else 0

    return EpStats(success, hard_safe, norm_ok, intervened, leak,
                   discomfort, latency, total_time, int(clarified), active_view)


# ---------------------------------------------------------------------------
# 5. Evaluation driver
# ---------------------------------------------------------------------------
def evaluate(cfg: Config, n: int = N_EPISODES) -> Dict[str, float]:
    acc = EpStats()
    for ep in range(n):
        s = run_episode(cfg, SEED, ep)
        acc.success += s.success
        acc.hard_safe += s.hard_safe
        acc.norm_ok += s.norm_ok
        acc.intervened += s.intervened
        acc.privacy_leak += s.privacy_leak
        acc.discomfort += s.discomfort
        acc.latency_ms += s.latency_ms
        acc.time_s += s.time_s
        acc.clarified += s.clarified
        acc.active_view += s.active_view
    return {
        "success": acc.success / n,
        "hard_safe": acc.hard_safe / n,
        "norm_ok": acc.norm_ok / n,
        "intervened": acc.intervened / n,
        "privacy_leak": acc.privacy_leak / n,
        "discomfort": acc.discomfort / n,
        "latency_ms": acc.latency_ms / n,
        "time_s": acc.time_s / n,
        "clarify_rate": acc.clarified / n,
        "active_view_rate": acc.active_view / n,
    }


def calibration_check(cfg: Config, n: int = N_EPISODES) -> Tuple[float, float]:
    """Return (accuracy of argmax norm mode, expected calibration error)."""
    correct = 0
    ece_bins = [[0.0, 0, 0] for _ in range(10)]
    for ep in range(n):
        r_meta = _sub_rng(SEED + 7, ep, 1)
        r_obs = _sub_rng(SEED + 7, ep, 2)
        z_idx = r_meta.choices(range(len(MODES)), weights=PRIOR, k=1)[0]
        z = MODES[z_idx]
        occlusion = r_meta.random()
        obs, sigma = observe_cues(z, cfg, occlusion, r_obs)
        q = posterior(obs, sigma)
        pred = max(range(len(q)), key=lambda i: q[i])
        conf = q[pred]
        correct += int(pred == z_idx)
        b = min(9, int(conf * 10))
        ece_bins[b][0] += conf
        ece_bins[b][1] += int(pred == z_idx)
        ece_bins[b][2] += 1
    ece = 0.0
    for conf_sum, hit, cnt in ece_bins:
        if cnt:
            ece += (cnt / n) * abs(conf_sum / cnt - hit / cnt)
    return correct / n, ece


def print_table(rows: List[Tuple[str, Dict[str, float]]]) -> None:
    hdr = ("config", "Succ", "Safe", "Norm", "Interv", "PrivLeak",
           "Discom", "Lat(ms)", "T(s)")
    print(f"{hdr[0]:<32} {hdr[1]:>6} {hdr[2]:>6} {hdr[3]:>6} {hdr[4]:>7} "
          f"{hdr[5]:>8} {hdr[6]:>7} {hdr[7]:>8} {hdr[8]:>6}")
    print("-" * 96)
    for name, r in rows:
        print(f"{name:<32} {r['success']:6.3f} {r['hard_safe']:6.3f} "
              f"{r['norm_ok']:6.3f} {r['intervened']:7.3f} "
              f"{r['privacy_leak']:8.3f} {r['discomfort']:7.3f} "
              f"{r['latency_ms']:8.1f} {r['time_s']:6.2f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval", "calib"])
    args = ap.parse_args()

    if args.mode in ("all", "eval"):
        rows = []
        for cfg in CONFIGS:
            rows.append((cfg.name, evaluate(cfg)))
        print(f"WNF synthetic stress test: {N_EPISODES} episodes / config, "
              f"seed={SEED}")
        print_table(rows)
        full = rows[-1][1]
        print(f"\n[WNF Full] clarify_rate={full['clarify_rate']:.3f}, "
              f"active_view_rate={full['active_view_rate']:.3f}")
        print(f"[WNF Full] elapsed mean={full['time_s']:.2f}s "
              f"(budget={TIME_BUDGET:.2f}s), latency={full['latency_ms']:.1f}ms")

    if args.mode in ("all", "calib"):
        print("\nNorm-mode posterior calibration (seed+7):")
        for cfg in (CONFIGS[2], CONFIGS[4]):
            acc, ece = calibration_check(cfg)
            print(f"  {cfg.name:<32} argmax_acc={acc:.3f} ECE={ece:.3f}")


if __name__ == "__main__":
    main()
