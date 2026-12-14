#!/usr/bin/env python3
"""v24 EMPATH-VLA controlled toy simulation (mechanism isolation only).

Experiment A (ECI): chunk-level intent-divergence detection BEFORE physical
execution, under stochastic vs systematic VLA grounding errors.
Experiment B (EIM): hidden-plan ("theory of mind") next-disturbance prediction
vs a memoryless marginal predictor, on a plug_in_ethernet-like two-note task.

No G1/UniBot measurement is claimed; parameters are illustrative.
"""
import json
import math
import random

random.seed(20261214)

# ---------------- Experiment A: Expressive Chunk Interface ----------------
K = 8
DT = 1.0 / 30.0
CHUNK_EXEC = K * DT          # 0.2667 s executed motion per chunk
GEN = 0.05                   # VLA sampling / inference cost per chunk
SENS = 0.96                  # detector sensitivity (wrong -> flag)
SPEC = 0.96                  # detector specificity (good -> accept)
P_STO = 0.15                 # per-sample stochastic grounding error
P_FIX = 0.85                 # re-instruction fixes a systematic error
ESC = 0.80                   # escalation cost (s), PGIS/I62 verify
MAX_CHUNKS = 8
R_RESAMPLE = 2
STEPS = 4
WEIGHTS = [0.2, 0.2, 0.2, 0.4]  # 末步权重更高的量级
N_EP = 8000


def run_policy(policy, p_sys):
    total_time = 0.0
    total_score = 0.0
    total_knock = 0
    total_detect = 0
    total_err_chunks = 0
    total_fp = 0
    total_samples = 0
    total_escalations = 0
    for _ in range(N_EP):
        for w in WEIGHTS:
            sys_bad = random.random() < p_sys
            fixed = not sys_bad
            chunks = 0
            consec_flag = 0
            step_done = False
            esc_done = False
            while chunks < MAX_CHUNKS and not step_done:
                if policy == "physical":
                    chunks += 1
                    total_samples += 1
                    total_time += GEN + CHUNK_EXEC
                    is_good = fixed if sys_bad else (random.random() > P_STO)
                    if is_good:
                        step_done = True
                    else:
                        total_knock += 1
                        if chunks >= 2 and not esc_done:
                            total_time += ESC
                            total_escalations += 1
                            esc_done = True
                            if sys_bad and random.random() < P_FIX:
                                fixed = True
                else:
                    chunks += 1
                    total_samples += 1
                    total_time += GEN
                    is_good = fixed if sys_bad else (random.random() > P_STO)
                    if not is_good:
                        total_err_chunks += 1
                    flagged = (random.random() < SENS) if not is_good else (random.random() > SPEC)
                    if not is_good and flagged:
                        total_detect += 1
                    if is_good and flagged:
                        total_fp += 1
                    if flagged:
                        consec_flag += 1
                        if policy == "eci_resample" and consec_flag <= R_RESAMPLE:
                            continue
                        if policy == "eci_escalate":
                            if consec_flag == 1:
                                continue
                            if consec_flag >= 2 and not esc_done:
                                total_time += ESC
                                total_escalations += 1
                                esc_done = True
                                if sys_bad and random.random() < P_FIX:
                                    fixed = True
                                consec_flag = 0
                                continue
                    total_time += CHUNK_EXEC
                    if is_good:
                        step_done = True
                    else:
                        total_knock += 1
            if step_done:
                total_score += w
    return {
        "score": round(total_score / N_EP, 4),
        "time_s": round(total_time / N_EP, 4),
        "knocks_per_ep": round(total_knock / N_EP, 4),
        "detected_err_frac": round(total_detect / total_err_chunks, 4) if total_err_chunks else 0.0,
        "fp_per_sample": round(total_fp / total_samples, 4),
        "escalations_per_ep": round(total_escalations / N_EP, 4),
    }


def exp_a():
    out = {}
    for p_sys in [0.05, 0.15, 0.30]:
        out[f"p_sys={p_sys}"] = {}
        for pol in ["physical", "eci_resample", "eci_escalate"]:
            out[f"p_sys={p_sys}"][pol] = run_policy(pol, p_sys)
    return out


# ---------------- Experiment B: Empathic Interferer Model ----------------
def exp_b():
    # plans over two objects (cable, port) from the official plug_in_ethernet
    # notes (human_1_note=move cable, human_4_note=move port)
    plans = {
        "none": [],
        "cable": ["cable"],
        "port": ["port"],
        "cable_then_port": ["cable", "port"],
        "port_then_cable": ["port", "cable"],
    }
    prior = {"none": 0.30, "cable": 0.15, "port": 0.15,
             "cable_then_port": 0.20, "port_then_cable": 0.20}
    # memoryless ("i.i.d.") predictor: distribution over next-event outcome
    # {none, cable, port} computed from the prior without using the observation.
    def outcome_dist_from_weights(w):
        # w: plan -> weight; outcome after a first event:
        # plan's remaining next object, or none if plan ends after first event
        out = {"none": 0.0, "cable": 0.0, "port": 0.0}
        for g, v in w.items():
            seq = plans[g]
            if len(seq) > 1:
                out[seq[1]] += v
            else:
                out["none"] += v
        s = sum(out.values())
        return {k: v / s for k, v in out.items()} if s > 0 else out

    # i.i.d. marginal: weights proportional to probability of first event by plan
    first_w = {g: v for g, v in prior.items() if plans[g]}
    # exclude none (no observation would occur); for a task where an event is observed
    s0 = sum(first_w.values())
    iid_w = {g: v / s0 for g, v in first_w.items()}
    iid_pred = outcome_dist_from_weights(iid_w)

    posterior = {}
    for obs in ["cable", "port"]:
        post = {g: v for g, v in prior.items() if plans[g] and plans[g][0] == obs}
        s = sum(post.values())
        posterior[obs] = outcome_dist_from_weights({g: v / s for g, v in post.items()})

    # Marginal next-object belief under each posterior (for top-1 object prediction)
    def obj_marg(d):
        s = d["cable"] + d["port"]
        if s <= 0:
            return {"cable": 0.5, "port": 0.5}
        return {"cable": d["cable"] / s, "port": d["port"] / s}

    def mix_noise(d, eps):
        return {k: (1 - eps) * d[k] + eps / 3.0 for k in ("none", "cable", "port")}

    N = 40000
    results = {}
    for eps in [0.0, 0.2]:
        brier_iid = brier_tom = logloss_iid = logloss_tom = 0.0
        acc_iid = acc_tom = 0
        n_follow = 0
        n_first = 0
        for _ in range(N):
            g = random.choices(list(prior), weights=list(prior.values()))[0]
            seq = plans[g]
            if not seq:
                continue
            n_first += 1
            obs = seq[0]
            plan_out = seq[1] if len(seq) > 1 else "none"
            if random.random() < eps:
                outcome = random.choice(["none", "cable", "port"])
            else:
                outcome = plan_out
            pi_dist = mix_noise(iid_pred, eps)
            pt_dist = mix_noise(posterior[obs], eps)
            for m in ("none", "cable", "port"):
                y = 1.0 if outcome == m else 0.0
                brier_iid += (pi_dist[m] - y) ** 2
                brier_tom += (pt_dist[m] - y) ** 2
                logloss_iid += -math.log(max(1e-9, pi_dist[m] if y else 1 - pi_dist[m]))
                logloss_tom += -math.log(max(1e-9, pt_dist[m] if y else 1 - pt_dist[m]))
            if outcome != "none":
                n_follow += 1
                pi = obj_marg(pi_dist)
                pt = obj_marg(pt_dist)
                acc_iid += (("cable" if pi["cable"] >= pi["port"] else "port") == outcome)
                acc_tom += (("cable" if pt["cable"] >= pt["port"] else "port") == outcome)
        results[f"eps={eps}"] = {
            "n_first_event": n_first,
            "n_with_followup": n_follow,
            "acc_iid_followup": round(acc_iid / max(1, n_follow), 4),
            "acc_tom_followup": round(acc_tom / max(1, n_follow), 4),
            "brier_iid": round(brier_iid / max(1, n_first) / 3, 4),
            "brier_tom": round(brier_tom / max(1, n_first) / 3, 4),
            "logloss_iid": round(logloss_iid / max(1, n_first), 4),
            "logloss_tom": round(logloss_tom / max(1, n_first), 4),
        }
    return {
        "iid_outcome_dist": {k: round(v, 4) for k, v in iid_pred.items()},
        "tom_outcome_after_cable": {k: round(v, 4) for k, v in posterior["cable"].items()},
        "tom_outcome_after_port": {k: round(v, 4) for k, v in posterior["port"].items()},
        "by_plan_deviation": results,
    }


if __name__ == "__main__":
    res = {"experiment_a_eci": exp_a(), "experiment_b_eim": exp_b()}
    print(json.dumps(res, indent=2, ensure_ascii=False))
    with open("/home/runner/work/xuen/xuen/workspace/exp/v24_empathy_results.json", "w") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
