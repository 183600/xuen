#!/usr/bin/env python3
"""FORGE (round 3) directional Monte Carlo.

Question: under UniBot's *position-only, force-blind, blind-chunk* interface,
does annotation-driven contact-phase prediction + target-space shaping +
residual-sensor recovery buy measurable success/step-score over a plain
position-imitation baseline?

This is a parameterized toy model used ONLY to generate directional
hypotheses. It is NOT a real-robot result and must be calibrated in the
digital twin / debug channel before use.

Run:
    PYTHONPATH=.pylibs python3 exp/forge_sim.py
"""
import json
import os

import numpy as np

TAU = 1.0 / 30.0
BUDGET = 180.0
K = 10                 # milestones / subtasks per episode
F_CONTACT = 0.60       # fraction of milestones that are contact-rich


# ----------------------------------------------------------------------------
# Annotation -> contact-phase model quality
# ----------------------------------------------------------------------------
def p_phase(budget, active, p_min=0.55, p_max=0.97, n0=260.0):
    """Predicted contact-phase accuracy vs number of human-verified segments.

    Uniform sampling rarely hits informative segments (contact transitions,
    rare objects); active sampling concentrates the same budget there.
    """
    if budget <= 0:
        return p_min
    n_eff = (0.80 if active else 0.12) * budget
    return p_max - (p_max - p_min) * np.exp(-n_eff / n0)


# ----------------------------------------------------------------------------
# Episode simulator
# ----------------------------------------------------------------------------
def run(profile, T_a=4, n_ep=6000, seed=0,
        rho_shape=0.45,       # shaping cuts contact failure by this much
        rho_wrong=0.30,       # mis-timed shaping can make it worse
        rho_rec=0.55,         # recovery success
        c_rec=2.5,            # recovery wall-clock (s)
        shape_extra=0.35,     # shaping wall-clock per contact milestone (s)
        b_ood=0.7,            # OOD object property multiplier on hazard
        b_pose=0.5,           # pose-error multiplier on hazard
        lam_c=0.10):          # base contact hazard per second
    rng = np.random.default_rng(seed)
    p_phi = profile["p_phi"]
    p_det = profile["p_det"]
    use_shape = profile["shape"]
    use_rec = profile["rec"]

    # longer blind chunks make intra-chunk phase timing harder
    p_phi_eff = p_phi * (1.0 - 0.045 * max(0, T_a - 2))
    p_phi_eff = float(np.clip(p_phi_eff, 0.0, 1.0))

    succ = 0
    timeouts = 0
    step_sum = 0.0
    wstep_sum = 0.0
    w = 1.5 ** np.arange(K)
    w = w / w.sum()
    contact_fail = 0
    rec_attempts = 0
    rec_success = 0
    total_time = 0.0

    for _ in range(n_ep):
        t = 0.0
        done = 0
        failed = False
        done_mask = np.zeros(K, dtype=bool)
        rec_left = 1
        for m in range(K):
            if t >= BUDGET:
                break
            contact = rng.random() < F_CONTACT
            ood = rng.random() < 0.25
            pose_err = abs(rng.normal(0.0, 1.0))
            free_time = rng.uniform(1.0, 2.5)
            contact_time = rng.uniform(0.8, 2.0) if contact else 0.0

            if not contact:
                q = 0.95
                dur = free_time
            else:
                # base contact success over the contact window
                haz = lam_c * contact_time * (1.0 + b_ood * ood + b_pose * pose_err)
                q_base = float(np.exp(-haz))
                if use_shape:
                    predicted = rng.random() < p_phi_eff
                    if predicted:
                        q = 1.0 - (1.0 - q_base) * (1.0 - rho_shape)
                        dur = free_time + contact_time + shape_extra
                    else:
                        q = 1.0 - (1.0 - q_base) * (1.0 + rho_wrong)
                        q = float(np.clip(q, 0.0, 1.0))
                        dur = free_time + contact_time
                else:
                    q = q_base
                    dur = free_time + contact_time

            if rng.random() < q:
                t += dur
                done += 1
                done_mask[m] = True
            else:
                contact_fail += 1
                failed = True
                if use_rec and rec_left > 0:
                    rec_left -= 1
                    rec_attempts += 1
                    if rng.random() < p_det:
                        t += c_rec
                        if rng.random() < rho_rec:
                            t += 0.5 * dur
                            done += 1
                            done_mask[m] = True
                            rec_success += 1
                            failed = False
                    else:
                        t += 0.25
                else:
                    t += 0.25
                if failed:      # sequential task: a failed milestone blocks the rest
                    break
        if t >= BUDGET:
            timeouts += 1
        total_time += t
        step_sum += done / K
        wstep_sum += float(w[done_mask].sum())
        if (not failed) and done == K and t < BUDGET:
            succ += 1

    return {
        "success": succ / n_ep,
        "step_score": step_sum / n_ep,
        "weighted_step": wstep_sum / n_ep,
        "timeout": timeouts / n_ep,
        "mean_time": total_time / n_ep,
        "contact_fail": contact_fail / n_ep,
        "rec_attempts": rec_attempts / n_ep,
        "rec_success": rec_success / n_ep,
    }


def p_det_from_phase(p_phi, floor=0.30, gain=0.50):
    # residual sensor quality is correlated with phase-model quality
    return float(np.clip(floor + gain * (p_phi - 0.5) / 0.45, 0.0, 0.97))


def main():
    out = {"params": {"tau": TAU, "budget": BUDGET, "K": K,
                      "f_contact": F_CONTACT}, "annotation": {}, "main": {},
           "ta_sweep": {}}

    # --- Experiment A: annotation efficiency -------------------------------
    grid = [50, 100, 200, 400, 800, 1600]
    for b in grid:
        out["annotation"][str(b)] = {
            "uniform": round(p_phase(b, active=False), 4),
            "active": round(p_phase(b, active=True), 4),
        }

    # --- Experiment B: execution profiles at a fixed human budget ----------
    B_LAB = 300
    p_u = p_phase(B_LAB, active=False)
    p_a = p_phase(B_LAB, active=True)
    profiles = {
        "B0 baseline (no labels)":      dict(p_phi=p_phase(0, False), p_det=0.30, shape=False, rec=False),
        "B1 uniform annot.":            dict(p_phi=p_u, p_det=p_det_from_phase(p_u), shape=True, rec=False),
        "B2 active annot.":             dict(p_phi=p_a, p_det=p_det_from_phase(p_a), shape=True, rec=False),
        "B3 active + residual recovery": dict(p_phi=p_a, p_det=p_det_from_phase(p_a), shape=True, rec=True),
        "B4 oracle labels+rec":         dict(p_phi=0.97, p_det=0.95, shape=True, rec=True),
    }
    for name, prof in profiles.items():
        r = run(prof, T_a=4, n_ep=6000, seed=7)
        r["p_phi"] = round(prof["p_phi"], 4)
        r["p_det"] = round(prof["p_det"], 4)
        out["main"][name] = {k: (round(v, 4) if isinstance(v, float) else v)
                             for k, v in r.items()}

    # --- Experiment C: T_a sensitivity (active + recovery) ----------------
    best = profiles["B3 active + residual recovery"]
    for T_a in [2, 4, 8]:
        r = run(best, T_a=T_a, n_ep=6000, seed=11)
        out["ta_sweep"][str(T_a)] = {k: (round(v, 4) if isinstance(v, float) else v)
                                     for k, v in r.items()}

    path = os.path.join(os.path.dirname(__file__), "forge_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
