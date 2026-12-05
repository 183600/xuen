#!/usr/bin/env python3
"""B17-I3 (GCI: Goal-Certified Interaction) synthetic mechanism validation. Pure stdlib.

NOT benchmark evidence.  Isolates the load-bearing claims of the Iter3 artifact:

  E1  chunk tube barrier (IP-B1708) vs per-step nominal shield:
      violation / graze / reach rate, hard-brake steps, chunk-rejection rate,
      and the scenario where the assumed tube does NOT cover the realised
      disturbance (the honest boundary of every conditional guarantee).
  E2  calibrated detection + identity chain (IP-B1707) under two confusion
      regimes: TRANSIENT (per-frame flips) and PERSISTENT (sticky, confident,
      scene-caused confusion).  Compares no gate / confidence gate / identity
      chain / identity chain + cross-modal agreement.
  E3  probe granularity matching (IP-B1710): attenuation of chunk-level
      estimators under transient interventions, the resulting false-null
      (pseudo-null) rate, matched vs naive pairing, and decay correction.
  E4  gripper slip watchdog (IP-B1709): drop rate vs damage rate as a joint
      function of grip force, object fragility and detection latency.

Generative models are declared in each function and are not fitted to real data.
Run: python3 b17i3_gci_sim.py [--out b17i3_gci_results.json]
"""
import argparse
import json
import math
import os
import random

DT = 0.05          # control period (20 Hz)
H = 10             # chunk length (10 * 0.05 s = 0.5 s)
H_START = 0.60     # initial clearance to the protected region (m)
H_GOAL = 0.05      # clearance at which the task is considered reached (m)
V_CMD = -0.02      # commanded closing speed (m/s, negative = approaching)
V_MAX = 0.10       # retreat speed available to the shield (m/s)
V_MIN = -0.05
GRAZE = 0.005      # grazing band (m): clearance below this counts as a graze


def mean(xs):
    return sum(xs) / max(1, len(xs))


def _paired_t(a, b):
    """Paired comparison; returns (delta, se, t, two-sided p)."""
    diffs = [x - y for x, y in zip(a, b)]
    n = max(1, len(diffs))
    m = sum(diffs) / n
    var = sum((d - m) ** 2 for d in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if n > 1 else 0.0
    t = m / se if se > 1e-12 else (0.0 if abs(m) < 1e-12 else math.inf)
    p = math.erfc(abs(t) / math.sqrt(2.0)) if math.isfinite(t) else 0.0
    return m, se, t, p


# ------------------------------------------------------------------ E1
def _world(rng, n_ep, sigma_w, burst_bias, p_burst, p_imp, imp, horizon=220):
    """Paired worlds: per-step disturbance toward the protected region.

    A burst is a sustained model bias (structural mismatch, Iter2 style);
    impulses are one-step pushes (contact / payload shock).
    """
    worlds = []
    for _ in range(n_ep):
        burst_at = rng.randrange(40, 150) if rng.random() < p_burst else None
        events = []
        for t in range(horizon):
            w = rng.uniform(0.0, sigma_w)
            b = burst_bias if (burst_at is not None and t >= burst_at) else 0.0
            imp_t = imp if (rng.random() < p_imp) else 0.0
            events.append((w + b, imp_t, burst_at == t))
        worlds.append(events)
    return worlds


def _shield_vel(h, margin, v_cmd=V_CMD):
    """Per-step CBF projection: keep clearance >= margin for one step."""
    v = max(v_cmd, -max(0.0, h - margin) / DT + 1e-4)
    return max(V_MIN, min(V_MAX, v))


def _run_episode(events, variant, tube_bias, tube_sigma):
    """Simulate one episode under a shielding variant.

    variants:
      step_nominal : per-step shield, nominal model, zero model-error margin
      step_tube    : per-step shield, tube-aware margin B(1)
      chunk_only   : chunk-level tube screen, open-loop chunk execution
      chunk_step   : chunk-level tube screen + per-step tube-aware backstop
    """
    h = H_START
    h_min = h
    reached = False
    t = 0
    brake_steps = 0
    rejected = 0
    chunks = 0
    react = None
    n = len(events)
    step_margin = tube_bias + tube_sigma
    while t < n:
        chunks += 1
        h_nom = h
        ok = True
        for k in range(1, H + 1):
            h_nom += V_CMD * DT
            b_k = tube_bias * k + tube_sigma * math.sqrt(k)
            if h_nom - b_k < 0.0:
                ok = False
                break
        if variant in ("chunk_only", "chunk_step") and not ok:
            rejected += 1
        use_chunk = (variant in ("chunk_only", "chunk_step")) and ok
        for _k in range(H):
            if t >= n:
                break
            w, imp_t, burst_start = events[t]
            if use_chunk:
                v = V_CMD
            elif variant == "chunk_only":
                v = 0.0
            else:
                margin = 0.0 if variant == "step_nominal" else step_margin
                v = _shield_vel(h, margin)
            if v > 0.0:
                brake_steps += 1
            if burst_start and react is None and v > 0.0:
                react = t
            h = h + v * DT - w - imp_t
            h_min = min(h_min, h)
            if H_GOAL >= h >= 0.0:
                reached = True
            t += 1
            if h < -0.05:
                break
    return {
        "violation": h_min < 0.0,
        "graze": h_min < GRAZE,
        "reached": reached,
        "brake_steps": brake_steps,
        "rejected": rejected,
        "chunks": chunks,
        "react": react,
        "h_min": h_min,
    }


def e1_chunk_tube(seed=3103, n_ep=400):
    """E1: does the chunk tube screen add safety, and what does it cost?"""
    out = {}
    scenarios = {
        "tube_covers_disturbance": dict(sigma_w=0.0015, burst_bias=0.0040,
                                        tube_bias=0.0040, tube_sigma=0.0020),
        "tube_underestimates_disturbance": dict(sigma_w=0.0015, burst_bias=0.0120,
                                                 tube_bias=0.0040, tube_sigma=0.0020),
    }
    for sc_name, cfg in scenarios.items():
        rng = random.Random(seed + abs(hash(sc_name)) % 9973)
        worlds = _world(rng, n_ep, cfg["sigma_w"], cfg["burst_bias"], 0.35, 0.02, 0.03)
        per_variant = {}
        for variant in ("step_nominal", "step_tube", "chunk_only", "chunk_step"):
            res = [_run_episode(w, variant, cfg["tube_bias"], cfg["tube_sigma"])
                   for w in worlds]
            react = [r["react"] for r in res if r["react"] is not None]
            per_variant[variant] = {
                "violation_rate": mean([1.0 if r["violation"] else 0.0 for r in res]),
                "graze_rate": mean([1.0 if r["graze"] else 0.0 for r in res]),
                "reach_rate": mean([1.0 if r["reached"] else 0.0 for r in res]),
                "hard_brake_steps_per_ep": mean([r["brake_steps"] for r in res]),
                "chunk_rejection_rate": mean([r["rejected"] / max(1, r["chunks"]) for r in res]),
                "median_min_clearance_m": sorted(r["h_min"] for r in res)[len(res) // 2],
                "reaction_latency_steps_median": (sorted(react)[len(react) // 2] if react else None),
            }
        out[sc_name] = per_variant
    return out


# ------------------------------------------------------------------ E2
PAIRS = [("cup", "mug"), ("apple", "tomato"), ("bottle", "thermos"),
         ("glove", "cloth"), ("can", "jar"), ("remote", "phone")]


def _frame(rng, confused, e_flip, phi_confident, sticky):
    """One detector frame: (class, confidence, top-2 gap)."""
    if sticky:
        return confused, rng.uniform(0.85, 0.99), rng.uniform(0.02, 0.25)
    if rng.random() < e_flip:
        conf = rng.uniform(0.85, 0.99) if rng.random() < phi_confident else rng.uniform(0.30, 0.70)
        return confused, conf, rng.uniform(0.02, 0.25)
    return None, rng.uniform(0.60, 0.99), rng.uniform(0.02, 0.25)


def e2_identity_chain(seed=3107, n_ep=600, e_flip=0.18, phi_confident=0.55,
                      n_track=5, tau_conf=0.60, amb_gap=0.05, p_sticky=0.25,
                      e_flip2=0.06, p_view2_fooled_sticky=0.15):
    """E2: wrong-object grasp under transient vs persistent confident confusion."""
    out = {}
    regimes = {
        "transient_confusion": dict(sticky_p=0.0),
        "persistent_confusion": dict(sticky_p=p_sticky),
    }
    for reg_name, reg in regimes.items():
        per_gate = {}
        for name, gate in (("no_gate", "none"), ("conf_gate", "conf"),
                           ("identity_chain", "chain"), ("chain_plus_multiview", "multi")):
            rng = random.Random(seed + abs(hash(reg_name + name)) % 9973)
            wrong = hold = 0
            lat = []
            for _ in range(n_ep):
                pair = PAIRS[rng.randrange(len(PAIRS))]
                correct, confused = pair
                sticky = rng.random() < reg["sticky_p"]
                frames = []
                for _f in range(n_track):
                    cls, conf, gap = _frame(rng, confused, e_flip, phi_confident, sticky)
                    frames.append((cls if cls is not None else correct, conf, gap))
                cur_cls, cur_conf, cur_gap = frames[-1]
                if gate == "none":
                    grasp_cls, grasp_conf, grasp_gap = cur_cls, cur_conf, cur_gap
                elif gate == "conf":
                    grasp_cls, grasp_conf, grasp_gap = cur_cls, cur_conf, cur_gap
                else:
                    votes = {}
                    for cls, conf, _ in frames:
                        if conf >= tau_conf:
                            votes[cls] = votes.get(cls, 0) + 1
                    if not votes:
                        grasp_cls, grasp_conf, grasp_gap = None, 0.0, cur_gap
                    else:
                        best = max(votes.items(), key=lambda kv: (kv[1], kv[0]))[0]
                        conf_of_best = max((c for cls, c, _ in frames if cls == best), default=0.0)
                        ambiguous = cur_gap < amb_gap
                        if votes[best] <= n_track // 2 or ambiguous:
                            grasp_cls, grasp_conf, grasp_gap = None, 0.0, cur_gap
                        else:
                            grasp_cls, grasp_conf, grasp_gap = best, conf_of_best, cur_gap
                    if gate == "multi" and grasp_cls is not None:
                        v2_sticky = sticky and rng.random() < p_view2_fooled_sticky
                        v2_cls, v2_conf, _ = _frame(rng, confused, e_flip2, 0.0, v2_sticky)
                        v2_cls = v2_cls if v2_cls is not None else correct
                        if v2_cls != grasp_cls:
                            grasp_cls, grasp_conf, grasp_gap = None, 0.0, cur_gap
                        elif v2_conf < tau_conf:
                            grasp_cls, grasp_conf, grasp_gap = None, 0.0, cur_gap
                if grasp_cls is None:
                    hold += 1
                    continue
                if gate == "conf" and grasp_conf < tau_conf:
                    hold += 1
                    continue
                if grasp_cls != correct:
                    wrong += 1
                    if gate in ("chain", "multi"):
                        flip = next((i for i, (c, _, _) in enumerate(frames) if c == grasp_cls), None)
                        if flip is not None:
                            lat.append(flip)
            per_gate[name] = {
                "wrong_grasp_rate": wrong / n_ep,
                "false_hold_rate": hold / n_ep,
                "mean_flip_detection_latency_frames": mean(lat) if lat else None,
            }
        out[reg_name] = per_gate
    return out


# ------------------------------------------------------------------ E3
def _outcome(rng, z, treat, p0, delta, duration, h, conf_lift=0.10):
    """Chunk-level binary outcome under a (possibly transient) intervention.

    A transient intervention of duration d < h exposes only d of the h steps,
    so a chunk-level (any-event) outcome attenuates the effect by d/h.
    """
    p = p0 + (delta * duration / h if treat else 0.0)
    if z:
        p += conf_lift
    return 1 if rng.random() < p else 0


def e3_granularity(seed=3113, n_pairs=200, reps=400, p0=0.35, delta=0.15,
                   h=H, alpha_z=0.5):
    """E3: chunk-level probing attenuates transient effects -> false nulls."""
    out = {}
    designs = {
        "chunk_outcome_transient": dict(duration=1, outcome="chunk", correct=False),
        "chunk_outcome_transient_decay_corrected": dict(duration=1, outcome="chunk", correct=True),
        "step_outcome_transient": dict(duration=1, outcome="step", correct=False),
        "chunk_outcome_sustained": dict(duration=h, outcome="chunk", correct=False),
    }
    for name, cfg in designs.items():
        ests = []
        rej_true = 0
        rej_null = 0
        null_est = []
        for r in range(reps):
            rng = random.Random(seed + r * 7919 + abs(hash(name)) % 9973)
            tr, ct = [], []
            for _ in range(n_pairs):
                z = 1 if rng.random() < alpha_z else 0
                if cfg["outcome"] == "chunk":
                    tr.append(_outcome(rng, z, True, p0, delta, cfg["duration"], h))
                    ct.append(_outcome(rng, z, False, p0, delta, cfg["duration"], h))
                else:
                    tr.append(_outcome(rng, z, True, p0, delta, 1, 1))
                    ct.append(_outcome(rng, z, False, p0, delta, 1, 1))
            m, se, t, p = _paired_t(tr, ct)
            if cfg["correct"]:
                m = m * (h / cfg["duration"])
            ests.append(m)
            if p < 0.05:
                rej_true += 1
            tr0, ct0 = [], []
            for _ in range(n_pairs):
                z = 1 if rng.random() < alpha_z else 0
                tr0.append(_outcome(rng, z, True, p0, 0.0, cfg["duration"], h))
                ct0.append(_outcome(rng, z, False, p0, 0.0, cfg["duration"], h))
            m0, se0, t0, p0v = _paired_t(tr0, ct0)
            null_est.append(m0)
            if p0v < 0.05:
                rej_null += 1
        out[name] = {
            "mean_estimate": mean(ests),
            "bias_vs_true_step_effect": mean(ests) - delta,
            "attenuation_ratio": (mean(ests) / delta) if delta else None,
            "power_at_alpha_0.05": rej_true / reps,
            "false_rejection_rate_under_null": rej_null / reps,
            "null_estimate_sd": math.sqrt(mean([(x - mean(null_est)) ** 2 for x in null_est])),
        }
    # naive (confounded, unmatched) design vs matched design
    rng = random.Random(seed + 101)
    naive_y1, naive_y0 = [], []
    for _ in range(n_pairs * 4):
        z = 1 if rng.random() < alpha_z else 0
        p_treat = 0.8 if z else 0.2
        treat = 1 if rng.random() < p_treat else 0
        y = _outcome(rng, z, treat, p0, delta, 1, h)
        (naive_y1 if treat else naive_y0).append(y)
    m_naive = mean(naive_y1) - mean(naive_y0)
    out["naive_confounded_estimate"] = m_naive
    out["naive_confounded_bias"] = m_naive - delta
    return out


# ------------------------------------------------------------------ E4
def e4_slip_watchdog(seed=3119, n_ep=2000, hold_steps=120):
    """E4: drop rate vs damage rate as a joint function of force, fragility, latency."""
    out = {}
    forces = {"soft": 0.35, "nominal": 0.60, "firm": 0.85}
    fragilities = {"normal": 0.70, "delicate": 0.40}
    latencies = {"immediate": 0, "filtered_3": 3, "filtered_6": 6, "none": 10 ** 6}
    for f_name, force in forces.items():
        for fr_name, frag in fragilities.items():
            for l_name, lat in latencies.items():
                rng = random.Random(seed + abs(hash(f_name + fr_name + l_name)) % 9973)
                drops = dmg = clean = 0
                for _ in range(n_ep):
                    dropped = damaged = False
                    for _s in range(hold_steps):
                        p_slip = 0.02 * math.exp(-4.0 * force)
                        p_dmg = 0.004 * max(0.0, force - frag) ** 2
                        if rng.random() < p_dmg:
                            damaged = True
                        if rng.random() < p_slip:
                            if lat >= hold_steps:
                                dropped = True
                                break
                            if rng.random() < 1.0 - math.exp(-1.5 * lat / 10.0):
                                dropped = True
                                break
                    drops += 1 if dropped else 0
                    dmg += 1 if damaged else 0
                    clean += 1 if (not dropped and not damaged) else 0
                key = f"{f_name}|{fr_name}|{l_name}"
                out[key] = {
                    "grip_force": force,
                    "fragility_threshold": frag,
                    "detection_latency_steps": None if lat > 10 ** 5 else lat,
                    "drop_rate": drops / n_ep,
                    "damage_rate": dmg / n_ep,
                    "clean_success_rate": clean / n_ep,
                }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "b17i3_gci_results.json"))
    args = ap.parse_args()
    res = {
        "E1_chunk_tube_barrier": e1_chunk_tube(),
        "E2_identity_chain_gating": e2_identity_chain(),
        "E3_probe_granularity_matching": e3_granularity(),
        "E4_gripper_slip_watchdog": e4_slip_watchdog(),
        "meta": {
            "note": "synthetic mechanism check, NOT benchmark evidence",
            "generator": "b17i3_gci_sim.py (pure stdlib, seeded)",
            "E1": "400 paired episodes per variant per scenario",
            "E2": "600 episodes per gate per confusion regime",
            "E3": "400 replications x 200 matched pairs per design",
            "E4": "2000 episodes x 120 held steps per configuration",
        },
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
