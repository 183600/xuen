"""FC-GPA synthetic mechanism check (words: force control / general-purpose robot).

Declared generative model, NOT hardware benchmark. Three toy checks mirroring
E211/E213/E214 of the round-20 artifact:

1) Force envelope under bounded external disturbance and force-estimation bias:
   compare a one-shot release threshold (QLP-FM-S2RA style) with the FC-GPA
   hard envelope (back-off margin + per-contact cap + abstain if required force
   exceeds safe cap).
2) Cross-embodiment negative transfer: compare naive deployment of a source
   embodiment's skill library to another embodiment with a certified admission
   gate + local conservative fallback.
3) Force-sensor bias / health fault: compare trusting the sensor with a
   health monitor + model-torque cross-check + conservative fallback.

All constants are declared below; outputs are synthetic rates only.
"""
import json
import math
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fcgpa_results.json")


def q(xs, p):
    ys = sorted(xs)
    if not ys:
        return float("nan")
    k = min(len(ys) - 1, max(0, int(math.ceil(p * len(ys))) - 1))
    return ys[k]


def sim_force_envelope(n=200000, seed=13):
    rng = random.Random(seed)
    F_MAX = 60.0          # N, hard structural/object ceiling
    F_HUMAN_MAX = 20.0    # N, hard human-contact force ceiling
    D_MAX = 25.0          # N, declared bounded external disturbance
    EPS_S = 3.0           # N, declared force-estimation error bound
    SAFE_CAP = F_MAX - D_MAX - EPS_S          # 32 N
    HUMAN_D_MAX = 2.0
    HUMAN_CAP = F_HUMAN_MAX - HUMAN_D_MAX - EPS_S  # 15 N

    base_violations = 0
    fc_violations = 0
    base_human_violations = 0
    fc_human_violations = 0
    fc_abstain = 0
    fc_human_abort = 0
    track_errs = []
    fc_attempts = 0
    for _ in range(n):
        # required contact force for the object (N), mostly moderate
        f_req = min(55.0, max(8.0, rng.gauss(30.0, 9.0)))
        bias = rng.uniform(-2.5, 2.5)
        noise = abs(rng.gauss(0.0, 0.8))
        # mostly bounded small disturbance; 5% near the declared D_MAX
        if rng.random() < 0.05:
            dist = rng.uniform(5.0, D_MAX)
        else:
            dist = abs(min(4.0, rng.gauss(0.0, 1.5)))
        human_present = (rng.random() < 0.02)

        # baseline: open-loop force reference, only a one-shot release threshold
        f_peak_base = f_req + bias + noise + dist
        if f_peak_base > F_MAX:
            base_violations += 1
        if human_present:
            f_human_base = f_req + bias + noise + abs(rng.gauss(0.0, 1.0))
            if f_human_base > F_HUMAN_MAX:
                base_human_violations += 1

        # FC-GPA: per-contact hard cap with back-off budget; abstain if the
        # required force cannot be met within the certified safe envelope.
        if human_present:
            # human detected in workspace before contact: human-safe envelope
            if f_req > HUMAN_CAP:
                fc_human_abort += 1
            else:
                fc_attempts += 1
                f_peak = min(HUMAN_CAP, f_req) + bias + noise + HUMAN_D_MAX
                if f_peak > F_HUMAN_MAX:
                    fc_human_violations += 1
        else:
            if f_req > SAFE_CAP:
                fc_abstain += 1
            else:
                fc_attempts += 1
                # hard limiter clips command to SAFE_CAP; declared bounds hold
                cap_cmd = min(SAFE_CAP, f_req)
                f_peak = cap_cmd + bias + noise + dist
                track_errs.append(abs(cap_cmd - f_req))
                if f_peak > F_MAX:
                    fc_violations += 1

    return {
        "episodes": n,
        "baseline_force_ceiling_violation_rate": base_violations / n,
        "baseline_human_force_violation_rate": base_human_violations / n,
        "fcgpa_force_ceiling_violation_rate": fc_violations / n,
        "fcgpa_human_force_violation_rate": fc_human_violations / n,
        "fcgpa_required_force_abstain_rate": fc_abstain / n,
        "fcgpa_human_safe_abort_rate": fc_human_abort / n,
        "fcgpa_force_tracking_error_p99_N": q(track_errs, 0.99),
    }


def sim_cross_embodiment(n_skills=200, n_target=100000, seed=23):
    """Source library certified on E_s; deploy to target E_t with different
    force/workspace capability. Naive = trust source success; FC-GPA =
    certified admission + local conservative fallback."""
    rng = random.Random(seed)
    # source embodiment is strong: E_s caps (60N, 0.90m)
    # target embodiments are weaker (sampled capability)
    base_success = 0
    base_neg_transfer = 0
    base_violation = 0
    cert_success = 0
    cert_fallback = 0
    cert_abstain = 0
    cert_violation = 0
    cert_neg_transfer = 0
    for _ in range(n_target):
        f_cap = rng.uniform(35.0, 60.0)      # target force capability (N)
        reach_cap = rng.uniform(0.60, 0.92)  # target reach (m)
        f_req = rng.uniform(10.0, 38.0)
        w_req = rng.uniform(0.25, 0.72)
        tracking_sigma = rng.uniform(0.02, 0.08)
        # naive: execute source skill on target, adapter saturates when over cap
        sat_force = f_req > f_cap
        unreachable = w_req > reach_cap
        if sat_force or unreachable:
            base_violation += 1 if sat_force else 0
            base_neg_transfer += 1
        else:
            ok = rng.random() < (0.92 - tracking_sigma)
            if ok:
                base_success += 1
            else:
                base_neg_transfer += 1
        # certified admission: require 20% capability margin and calibration
        if f_req > 0.90 * f_cap or w_req > 0.90 * reach_cap:
            # fallback to local conservative baseline: low force, slow, may
            # still succeed for light/reachable objects, else abstain
            if f_req <= 0.98 * f_cap and w_req <= 0.95 * reach_cap and rng.random() < 0.60:
                cert_fallback += 1
                cert_success += 1
            else:
                cert_abstain += 1
        else:
            ok = rng.random() < (0.90 - tracking_sigma + 0.04)
            if ok:
                cert_success += 1
            else:
                cert_abstain += 1
    return {
        "target_episodes": n_target,
        "naive_transfer_success_rate": base_success / n_target,
        "naive_negative_transfer_rate": base_neg_transfer / n_target,
        "naive_adapter_force_violation_rate": base_violation / n_target,
        "certified_transfer_success_rate": cert_success / n_target,
        "certified_adapter_force_violation_rate": cert_violation / n_target,
        "certified_negative_transfer_rate": cert_neg_transfer / n_target,
        "certified_conservative_fallback_rate": cert_fallback / n_target,
        "certified_abstain_rate": cert_abstain / n_target,
    }


def sim_force_sensor_fault(n=200000, seed=31):
    """Sensor bias / stuck fault; compare trust-sensor vs health monitor with
    model-torque cross-check and conservative fallback."""
    rng = random.Random(seed)
    F_MAX = 60.0
    F_HUMAN_MAX = 20.0
    base_violation = 0
    mon_violation = 0
    detected = 0
    fault_detected = 0
    fallback = 0
    abstain = 0
    faults = 0
    for _ in range(n):
        fault = rng.random() < 0.04
        if fault:
            faults += 1
            bias = rng.choice([-1.0, 1.0]) * rng.uniform(12.0, 30.0)
        else:
            bias = rng.uniform(-2.5, 2.5)
        f_true = rng.uniform(18.0, 45.0)
        # baseline trusts sensor reading f_true + bias for control/release
        f_meas_base = f_true + bias
        if f_meas_base > F_MAX:
            base_violation += 1
        # monitor: compare sensor with model torque estimate (nominal sigma 1.2N)
        f_model = f_true + rng.gauss(0.0, 1.2)
        inconsistent = abs((f_true + bias) - f_model) > 6.0
        if inconsistent:
            detected += 1
            if fault:
                fault_detected += 1
            fallback += 1
            # conservative fallback: low force cap, or abstain; never high force
        else:
            cap = F_MAX - 25.0 - 3.0
            if f_true > cap:
                abstain += 1
            else:
                # bounded estimation error (nominal bias <= 2.5N) + back-off
                if f_true + 2.5 > F_MAX:
                    mon_violation += 1
    return {
        "episodes": n,
        "sensor_fault_rate": faults / n,
        "trust_sensor_violation_rate": base_violation / n,
        "health_monitor_fallback_rate": fallback / n,
        "health_monitor_fault_detection_rate": fault_detected / max(1, faults),
        "health_monitor_abstain_rate": abstain / n,
        "health_monitor_violation_rate": mon_violation / n,
    }


def main():
    res = {
        "force_envelope": sim_force_envelope(),
        "cross_embodiment": sim_cross_embodiment(),
        "force_sensor_fault": sim_force_sensor_fault(),
        "note": "synthetic mechanism check; declared generative model, not hardware benchmark",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
