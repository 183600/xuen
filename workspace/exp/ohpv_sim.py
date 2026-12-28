#!/usr/bin/env python3
"""Synthetic prototype-validation check for GFA-FedDHAS 2.9 (OH-PV).

Synthetic mechanism evidence only (not hardware measurements):
  Q1 sim-vs-prototype gap: nominal safety margin passes in sim, fails on prototype
  Q2 conformal safety margin vs nominal / heuristic fixed margins
  Q3 evidence-gated autonomy: Clopper-Pearson bounds vs sample size
  Q4 open-hardware portability predicate across three hardware manifests
  Q5 fault-injection validation of 2.8 failure recovery
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import beta as beta_dist


M = 4
T_AMB = 25.0
T_MAX = 40.0
T_LOW = 30.0
K_AMB = 0.02
COOL_NOM = 1.0
COOL_REAL = 0.72
SENSOR_BIAS = -0.7
SENSOR_NOISE = 0.15
PROC_NOISE = 0.12
LOAD_MEAN = 0.35
LOAD_STD = 0.12
ACTIONS = [0.0, 0.30, 0.60, 1.00]
H = 120
SPIKE_PROB = 0.05


def cp_upper(k, n, delta=0.05):
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta_dist.ppf(1.0 - delta, k + 1, n - k))


def cp_lower(k, n, delta=0.05):
    if n <= 0 or k <= 0:
        return 0.0
    if k >= n:
        return float(delta ** (1.0 / n))
    return float(beta_dist.ppf(delta, k, n - k + 1))


def conformal_quantile(scores, delta=0.05):
    s = np.sort(np.asarray(scores, dtype=float))
    n = len(s)
    if n == 0:
        return 0.0
    idx = math.ceil((n + 1) * (1.0 - delta)) - 1
    return float(s[min(max(idx, 0), n - 1)])


def sample_loads(rng, state):
    loads = np.clip(rng.normal(LOAD_MEAN, LOAD_STD, M), 0.0, None)
    if state["burst_left"] > 0 and state["burst_region"] is not None:
        loads[state["burst_region"]] += float(rng.uniform(0.9, 1.5))
        state["burst_left"] -= 1
    elif rng.random() < SPIKE_PROB:
        state["burst_region"] = int(rng.integers(0, M))
        state["burst_left"] = int(rng.integers(2, 6))
        loads[state["burst_region"]] += float(rng.uniform(0.9, 1.5))
    return loads


def reactive_action(t_meas):
    if t_meas < 34.0:
        return 0
    if t_meas < 35.0:
        return 1
    if t_meas < 36.0:
        return 2
    return 3


def nominal_predict(t_meas, action):
    return (
        t_meas
        + LOAD_MEAN
        - COOL_NOM * ACTIONS[action]
        - K_AMB * (t_meas - T_AMB)
    )


def choose_actions(t_meas, margin):
    a = np.zeros(M, dtype=int)
    for m in range(M):
        a[m] = reactive_action(t_meas[m])
        pred = nominal_predict(t_meas[m], a[m])
        if pred + margin > T_MAX:
            a[m] = 3
        elif pred + margin < T_LOW and a[m] > 0:
            a[m] = a[m] - 1
    return a


def run_episode(rng, margin, real=True, fault_prob=0.0, recover=True, collect_scores=False):
    t = rng.uniform(30.5, 32.5, M)
    load_state = {"burst_left": 0, "burst_region": None}
    viol = 0
    comfort = 0
    energy = 0.0
    peak = 0.0
    scores = []
    faults = 0
    recover_ok = 0
    for _ in range(H):
        loads = sample_loads(rng, load_state)
        t_meas = t + SENSOR_BIAS + rng.normal(0.0, SENSOR_NOISE, M)
        a = choose_actions(t_meas, margin)
        if fault_prob > 0.0 and rng.random() < fault_prob:
            faults += 1
            if recover:
                a[:] = 3
                recover_ok += 1
            else:
                a[:] = 0
        t_next = t.copy()
        for m in range(M):
            c = COOL_REAL if real else COOL_NOM
            bias = SENSOR_BIAS if real else 0.0
            noise = rng.normal(0.0, PROC_NOISE if real else 0.0)
            t_next[m] = (
                t[m] + loads[m] - c * ACTIONS[a[m]] - K_AMB * (t[m] - T_AMB) + noise
            )
            if collect_scores:
                t_meas_step = t[m] + bias
                pred = nominal_predict(t_meas_step, int(a[m]))
                scores.append(float(t_next[m] - pred))
        t = t_next
        viol += int(np.sum(t > T_MAX))
        comfort += int(np.sum((t >= T_LOW) & (t <= T_MAX)))
        energy += float(np.sum([ACTIONS[x] for x in a]))
        peak = max(peak, float(np.max(t)))
    return {
        "violation_steps": viol,
        "comfort_steps": comfort,
        "energy": energy,
        "peak": peak,
        "scores": scores,
        "faults": faults,
        "recover_ok": recover_ok,
    }


def aggregate(episodes, n_ep):
    total = n_ep * H * M
    viol = sum(e["violation_steps"] for e in episodes)
    comfort = sum(e["comfort_steps"] for e in episodes)
    energy = sum(e["energy"] for e in episodes)
    peaks = [e["peak"] for e in episodes]
    safe_ep = sum(1 for e in episodes if e["violation_steps"] == 0)
    return {
        "violation_rate": viol / total,
        "violation_upper95": cp_upper(sum(1 for e in episodes if e["violation_steps"] > 0), n_ep),
        "episode_safe_rate": safe_ep / n_ep,
        "comfort_rate": comfort / total,
        "energy_per_region_step": energy / total,
        "mean_peak_temp": float(np.mean(peaks)),
        "max_peak_temp": float(np.max(peaks)),
    }


def evaluate(margin, real=True, n_ep=200, seed=7):
    rng = np.random.default_rng(seed)
    eps = [run_episode(rng, margin, real=real) for _ in range(n_ep)]
    return aggregate(eps, n_ep)


def collect_calibration(n_ep=200, seed=11):
    rng = np.random.default_rng(seed)
    scores = []
    for _ in range(n_ep):
        out = run_episode(rng, margin=0.0, real=True, collect_scores=True)
        scores.extend(out["scores"])
    return np.asarray(scores)


def coverage_check(q_hat, margin, n_ep=200, seed=13):
    rng = np.random.default_rng(seed)
    covered = 0
    total = 0
    for _ in range(n_ep):
        out = run_episode(rng, margin=margin, real=True, collect_scores=True)
        arr = np.asarray(out["scores"])
        covered += int(np.sum(arr <= q_hat))
        total += len(arr)
    return covered / total


def evidence_gate_table():
    epsilon = 0.02
    delta = 0.05
    true_rate = 0.02
    rows = []
    for n in (20, 50, 100, 150, 200, 500):
        rng = np.random.default_rng(1000 + n)
        trials = 2000
        passed = 0
        k0_upper = cp_upper(0, n, delta)
        for _ in range(trials):
            k = int(rng.binomial(n, true_rate))
            if cp_upper(k, n, delta) <= epsilon:
                passed += 1
        rows.append(
            {
                "n_episodes": n,
                "true_violation_rate": true_rate,
                "upper_bound_if_k0": k0_upper,
                "pass_probability": passed / trials,
            }
        )
    n_min = math.ceil(math.log(delta) / math.log(1.0 - epsilon))
    return {"epsilon": epsilon, "delta": delta, "min_n_for_k0": n_min, "rows": rows}


def portability_check():
    manifests = {
        "open_riscv_sbc": {
            "cpu_ghz": 1.2,
            "mem_mb": 512,
            "wcet_ms": 3.1,
            "budget_ms": 10.0,
            "sensors": 4,
            "actuators": 4,
            "openness": 0.95,
            "reproducible_build": True,
        },
        "open_esp32_mcu": {
            "cpu_ghz": 0.24,
            "mem_mb": 0.5,
            "wcet_ms": 12.4,
            "budget_ms": 10.0,
            "sensors": 4,
            "actuators": 4,
            "openness": 0.90,
            "reproducible_build": True,
        },
        "closed_proprietary": {
            "cpu_ghz": 1.0,
            "mem_mb": 256,
            "wcet_ms": 4.0,
            "budget_ms": 10.0,
            "sensors": 4,
            "actuators": 4,
            "openness": 0.30,
            "reproducible_build": False,
        },
    }
    rows = {}
    for name, h in manifests.items():
        cap_ok = h["sensors"] >= M and h["actuators"] >= M and h["mem_mb"] >= 0.5
        time_ok = h["wcet_ms"] <= h["budget_ms"]
        open_ok = h["openness"] >= 0.80 and h["reproducible_build"]
        port = bool(cap_ok and time_ok and open_ok)
        if port:
            reason = "ok"
            mode = "full_edge"
        elif not cap_ok:
            reason = "capability_mismatch"
            mode = "reject"
        elif not time_ok:
            reason = "wcet_violation"
            mode = "reduced_horizon_or_offload"
        else:
            reason = "openness_violation"
            mode = "reject_or_shadow"
        rows[name] = {
            "capability_ok": cap_ok,
            "timing_ok": time_ok,
            "openness_ok": open_ok,
            "portable": port,
            "reason": reason,
            "recommended_mode": mode,
        }
    return rows


def fault_injection_check(n_ep=300, seed=17):
    rng = np.random.default_rng(seed)
    eps_recover = [
        run_episode(rng, margin=1.0, real=True, fault_prob=0.04, recover=True)
        for _ in range(n_ep)
    ]
    rng = np.random.default_rng(seed)
    eps_no_recover = [
        run_episode(rng, margin=1.0, real=True, fault_prob=0.04, recover=False)
        for _ in range(n_ep)
    ]
    rec_faults = sum(e["faults"] for e in eps_recover)
    rec_ok = sum(e["recover_ok"] for e in eps_recover)
    safe_ep = sum(1 for e in eps_recover if e["violation_steps"] == 0)
    safe_ep_nr = sum(1 for e in eps_no_recover if e["violation_steps"] == 0)
    return {
        "n_episodes": n_ep,
        "fault_prob_per_step": 0.04,
        "with_recovery": {
            "safe_episode_rate": safe_ep / n_ep,
            "safe_episode_lower95": cp_lower(safe_ep, n_ep),
            "faults": rec_faults,
            "recovery_action_rate": rec_ok / max(rec_faults, 1),
        },
        "without_recovery": {"safe_episode_rate": safe_ep_nr / n_ep},
    }


def main():
    cal_scores = collect_calibration(n_ep=200, seed=11)
    q_hat = conformal_quantile(cal_scores, delta=0.05)
    gamma = 0.1
    tube_horizon = 6
    ohpv_margin = tube_horizon * q_hat + gamma

    sim_results = {}
    sim_results["sim_nominal"] = evaluate(margin=0.0, real=False, seed=7)
    sim_results["prototype_nominal"] = evaluate(margin=0.0, real=True, seed=7)
    sim_results["prototype_fixed_1p5"] = evaluate(margin=1.5, real=True, seed=7)
    sim_results["prototype_fixed_3p5"] = evaluate(margin=3.5, real=True, seed=7)
    sim_results["prototype_fixed_6p0"] = evaluate(margin=6.0, real=True, seed=7)
    sim_results["prototype_ohpv"] = evaluate(margin=ohpv_margin, real=True, seed=7)

    coverage = coverage_check(q_hat, ohpv_margin, n_ep=200, seed=13)
    ohpv_safe_ep = round(sim_results["prototype_ohpv"]["episode_safe_rate"] * 200)
    ohpv_viol_ep = 200 - ohpv_safe_ep
    tight_margin = 10 * q_hat + gamma
    tight = evaluate(margin=tight_margin, real=True, seed=7)
    tight_viol_ep = 200 - round(tight["episode_safe_rate"] * 200)

    result = {
        "config": {
            "M": M,
            "H": H,
            "n_episodes_eval": 200,
            "n_calibration_episodes": 200,
            "delta": 0.05,
            "q_hat": q_hat,
            "gamma": gamma,
            "tube_horizon": tube_horizon,
            "ohpv_margin": ohpv_margin,
            "cool_nom": COOL_NOM,
            "cool_real": COOL_REAL,
            "sensor_bias": SENSOR_BIAS,
        },
        "sim_vs_prototype": sim_results,
        "conformal": {
            "q_hat": q_hat,
            "empirical_coverage": coverage,
            "n_nonconformity_scores": int(len(cal_scores)),
        },
        "evidence_gate": evidence_gate_table(),
        "ohpv_validation_gate": {
            "n_episodes": 200,
            "h6": {
                "margin": ohpv_margin,
                "violating_episodes": ohpv_viol_ep,
                "violation_upper95": cp_upper(ohpv_viol_ep, 200),
                "passes_alpha2_eps05": cp_upper(ohpv_viol_ep, 200) <= 0.05,
                "passes_alpha3_eps02": cp_upper(ohpv_viol_ep, 200) <= 0.02,
                "energy_per_region_step": sim_results["prototype_ohpv"]["energy_per_region_step"],
            },
            "h10_tight": {
                "margin": tight_margin,
                "violating_episodes": tight_viol_ep,
                "violation_upper95": cp_upper(tight_viol_ep, 200),
                "passes_alpha3_eps02": cp_upper(tight_viol_ep, 200) <= 0.02,
                "energy_per_region_step": tight["energy_per_region_step"],
                "episode_safe_rate": tight["episode_safe_rate"],
            },
        },
        "portability": portability_check(),
        "fault_injection": fault_injection_check(n_ep=300, seed=17),
    }
    out = Path(__file__).with_name("ohpv_results.json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
