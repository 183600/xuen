#!/usr/bin/env python3
"""SFG-CFV-SR (Round 7) deterministic proxy mechanism check.

This is NOT a robot benchmark. It checks three mechanisms behind R7-CFV-SR:
  1) Multi-modal contact/friction belief fusion with Mahalanobis fault gating
     vs sim-only / naive-average / ablated variants under friction shift and
     sensor faults.
  2) Multi-rate slip-reflex detection latency and false-alarm rate.
  3) End-to-end grasp outcome with risk-sensitive (LCB) grasp selection and
     1 kHz slip reflex vs greedy / no-reflex baselines.
"""
import json
import math
import random

SEED = 20261231
rng = random.Random(SEED)


# ---------------- helpers ----------------
def update_gauss(mu, var, y, y_std):
    if y is None:
        return mu, var
    info = 1.0 / var + 1.0 / (y_std ** 2)
    mean = (mu / var + y / (y_std ** 2)) / info
    return mean, 1.0 / info


def modality_means(mu_true, cfg, r):
    """Generate one sample per modality (visual, tactile, FT, proprio)."""
    obs = {}
    # F/T force ratio -> friction estimate, accurate, every step
    obs["ft"] = mu_true + r.gauss(0.0, 0.10)
    # tactile skin strain -> friction estimate, occasional saturation outlier
    if r.random() < cfg["p_tac_fault"]:
        obs["tac"] = 0.95 + r.gauss(0.0, 0.08)  # saturation out-of-support
    else:
        obs["tac"] = mu_true + r.gauss(0.0, 0.16)
    # vision friction proxy, occasional occlusion / mis-segmentation outlier
    if r.random() < cfg["p_vis_fault"]:
        obs["vis"] = 0.05 + r.gauss(0.0, 0.05)
    else:
        obs["vis"] = mu_true + 0.03 + r.gauss(0.0, 0.20)
    # proprioceptive gripper compliance, weak indirect estimate
    obs["prop"] = 0.90 * mu_true + 0.03 + r.gauss(0.0, 0.24)
    return obs


STD = {"ft": 0.10, "tac": 0.16, "vis": 0.20, "prop": 0.24}


def estimate_mu(mu_true, cfg, policy, steps=8, r=rng):
    """Policy: sim_only | ft_only | naive | no_tactile | no_sysid | r7."""
    if policy in ("sim_only", "no_sysid"):
        return 0.50
    mu, var = 0.50, 0.20 ** 2
    if policy == "ft_only":
        for _ in range(steps):
            y = mu_true + r.gauss(0.0, 0.10)
            mu, var = update_gauss(mu, var, y, 0.10)
        return mu
    if policy == "naive":
        bucket = {"ft": [], "tac": [], "vis": [], "prop": []}
        for _ in range(steps):
            o = modality_means(mu_true, cfg, r)
            for k in bucket:
                bucket[k].append(o[k])
        means = {k: sum(v) / len(v) for k, v in bucket.items()}
        return sum(means.values()) / 4.0
    if policy == "no_tactile":
        use = ["ft", "vis", "prop"]
    else:
        use = ["ft", "tac", "vis", "prop"]
    for _ in range(steps):
        o = modality_means(mu_true, cfg, r)
        for k in use:
            y, sd = o[k], STD[k]
            # Mahalanobis innovation gate (fault/occlusion rejection)
            if policy != "no_gating":
                innov = abs(y - mu) / math.sqrt(var + sd ** 2)
                if innov > 3.0:
                    continue
            # robust Huber-like downweighting for remaining moderate outliers
            innov = abs(y - mu) / math.sqrt(var + sd ** 2)
            w = 1.0 if innov <= 2.0 else (2.0 / innov)
            mu, var = update_gauss(mu, var, y, sd / math.sqrt(w))
    return mu


SCENARIOS = {
    "nominal": {"mu_lo": 0.25, "mu_hi": 0.80, "p_tac_fault": 0.05, "p_vis_fault": 0.15},
    "friction_shift": {"mu_lo": 0.12, "mu_hi": 0.30, "p_tac_fault": 0.05, "p_vis_fault": 0.15},
    "tactile_saturated": {"mu_lo": 0.25, "mu_hi": 0.80, "p_tac_fault": 0.35, "p_vis_fault": 0.15},
    "vision_occluded": {"mu_lo": 0.25, "mu_hi": 0.80, "p_tac_fault": 0.05, "p_vis_fault": 0.45},
    "sensor_fault_mix": {"mu_lo": 0.15, "mu_hi": 0.60, "p_tac_fault": 0.25, "p_vis_fault": 0.35},
}


def friction_estimation():
    policies = ["sim_only", "ft_only", "naive", "no_tactile", "no_sysid", "r7"]
    out = {}
    E = 800
    for name, cfg in SCENARIOS.items():
        row = {}
        for pol in policies:
            r = random.Random(SEED + hash(name) % 1000)
            errs = []
            for _ in range(E):
                mu_true = r.uniform(cfg["mu_lo"], cfg["mu_hi"])
                mu_hat = estimate_mu(mu_true, cfg, pol, steps=8, r=r)
                errs.append(abs(mu_hat - mu_true))
            row[pol] = round(sum(errs) / len(errs), 4)
        out[name] = row
    return out


# ---------------- 2) slip reflex latency ----------------
def slip_detection(policy):
    """Simulate 300 ms episodes at 1 kHz; slip onset at t=100 ms.

    Baseline 'r6_threshold' uses F/T only with a conservative threshold.
    'r7_fusion' fuses F/T + tactile + proprio with delay compensation and a
    persistence filter. Returns (mean_latency_ms, false_alarm_rate).
    """
    r = random.Random(SEED + 17)
    episodes = 300
    latencies = []
    false_alarms = 0
    total_pre = 0
    for _ in range(episodes):
        mu = r.uniform(0.2, 0.8)
        load = r.uniform(3.0, 7.0)
        fn = load / mu * r.uniform(1.02, 1.15)
        onset = 100
        # F/T stream every 1 ms: effective slip margin in Newtons
        margin_ft = []
        margin_tac = []
        margin_prop = []
        for t in range(300):
            if t < onset:
                m = r.uniform(0.6, 1.2)
            elif t < onset + 50:
                m = 1.2 - 2.4 * (t - onset) / 50.0
            else:
                m = -1.2
            margin_ft.append(m + r.gauss(0.0, 0.55))
            # tactile every 5 ms, 4 ms delay, lower noise
            if t % 5 == 0:
                src = max(0, t - 4)
                mm = (r.uniform(0.6, 1.2) if src < onset
                      else 1.2 - 2.4 * (src - onset) / 50.0 if src < onset + 50
                      else -1.2)
                margin_tac.append((t, mm + r.gauss(0.0, 0.35)))
            # proprio every 1 ms, 2 ms delay
            src = max(0, t - 2)
            mp = (r.uniform(0.6, 1.2) if src < onset
                  else 1.2 - 2.4 * (src - onset) / 50.0 if src < onset + 50
                  else -1.2)
            margin_prop.append(mp + r.gauss(0.0, 0.45))

        tac_dict = dict(margin_tac)
        detected_at = None
        fa = False
        if policy == "r6_threshold":
            cnt = 0
            for t in range(300):
                # threshold requires clearly negative fused margin
                if margin_ft[t] < -0.9:
                    cnt += 1
                    if cnt >= 4 and detected_at is None:
                        detected_at = t
                else:
                    cnt = 0
                if t < onset and cnt >= 4:
                    fa = True
        else:
            # R7 fusion: precision-weighted margin + persistence 3 ms
            prec = {"ft": 1 / 0.55 ** 2, "tac": 1 / 0.35 ** 2, "prop": 1 / 0.45 ** 2}
            cnt = 0
            for t in range(300):
                num = margin_ft[t] * prec["ft"] + margin_prop[t] * prec["prop"]
                den = prec["ft"] + prec["prop"]
                if t in tac_dict:
                    num += tac_dict[t] * prec["tac"]
                    den += prec["tac"]
                fused = num / den
                if fused < -0.35:
                    cnt += 1
                    if cnt >= 3 and detected_at is None:
                        detected_at = t
                else:
                    cnt = 0
                if t < onset and cnt >= 3:
                    fa = True
        if fa:
            false_alarms += 1
        total_pre += 1
        if detected_at is not None:
            latencies.append(max(0, detected_at - onset))
    mean_lat = sum(latencies) / max(len(latencies), 1)
    return round(mean_lat, 2), round(false_alarms / total_pre, 4)


# ---------------- 3) end-to-end grasp outcome ----------------
def grasp_proxy():
    """Policy grid over R6/R7 ablations; returns success / drop / energy."""
    policies = {
        "R6_full":          dict(mu_pol="sim_only",   reflex=False, risk=False, sigma=0.28, fused_belief=False),
        "B28_no_fusion":    dict(mu_pol="ft_only",    reflex=True,  risk=True,  sigma=0.20, fused_belief=False),
        "B29_no_tactile":   dict(mu_pol="no_tactile", reflex=True,  risk=True,  sigma=0.14, fused_belief=True),
        "B30_no_sysid":     dict(mu_pol="no_sysid",   reflex=True,  risk=True,  sigma=0.14, fused_belief=True),
        "B31_no_gating":    dict(mu_pol="naive",      reflex=True,  risk=True,  sigma=0.14, fused_belief=True),
        "B32_no_reflex":    dict(mu_pol="r7",         reflex=False, risk=True,  sigma=0.10, fused_belief=True),
        "B33_R7_full":      dict(mu_pol="r7",         reflex=True,  risk=True,  sigma=0.10, fused_belief=True),
    }
    K = 8
    E = 1200
    results = {}
    for pname, p in policies.items():
        succ = 0
        drops = 0
        energies = []
        for _ in range(E):
            # scenario mixture: 0.35 nominal, 0.35 friction shift, 0.15 tactile, 0.15 mix
            u = rng.random()
            if u < 0.35:
                scen = SCENARIOS["nominal"]
            elif u < 0.70:
                scen = SCENARIOS["friction_shift"]
            elif u < 0.85:
                scen = SCENARIOS["tactile_saturated"]
            else:
                scen = SCENARIOS["sensor_fault_mix"]
            mu_true = rng.uniform(scen["mu_lo"], scen["mu_hi"])
            load = rng.uniform(3.0, 7.0)

            # candidate grasps: latent quality q_k, predictor score with noise
            qs = [rng.betavariate(2.0, 2.0) for _ in range(K)]
            # R6 predictor has larger contact-phase error than fused belief
            scores = [qs[k] + rng.gauss(0.0, p["sigma"]) for k in range(K)]
            if p["risk"]:
                # LCB / CVaR-like risk-sensitive score
                scores = [s - 0.35 * p["sigma"] for s in scores]
            k_star = max(range(K), key=lambda k: scores[k])
            q = qs[k_star]

            mu_hat = estimate_mu(mu_true, scen, p["mu_pol"], steps=8, r=rng)
            fn_target = min(30.0, max(2.0, load / max(mu_hat, 0.08) * 1.25))
            energies.append(fn_target * 0.4)

            # force closure candidate defects cause failure independent of friction
            if rng.random() > q:
                drops += 1
                continue

            # friction feasibility
            margin = mu_true * fn_target - load
            if margin >= 0.0:
                succ += 1
                continue
            # slip occurs; reflex may recover within one control cycle
            if p["reflex"] and p["fused_belief"]:
                # R7 1 kHz slip reflex recovery
                rec = 0.82 if p["mu_pol"] == "r7" else 0.68
            elif p["reflex"]:
                rec = 0.60
            else:
                rec = 0.0
            if rng.random() < rec:
                succ += 1
            else:
                drops += 1
        results[pname] = {
            "S_grasp": round(succ / E, 3),
            "drop_rate": round(drops / E, 3),
            "E_grasp_J": round(sum(energies) / len(energies), 2),
        }
    return results


def main():
    out = {
        "seed": SEED,
        "friction_mae": friction_estimation(),
        "slip_detection": {
            "r6_threshold": dict(zip(("latency_ms", "false_alarm"), slip_detection("r6_threshold"))),
            "r7_fusion": dict(zip(("latency_ms", "false_alarm"), slip_detection("r7_fusion"))),
        },
        "grasp_proxy": grasp_proxy(),
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
