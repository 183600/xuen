"""Synthetic mechanism check for GAIT-LOOP-ROL-ETHOS-RCG.

NOT benchmark evidence.  Declared generative model used only to isolate whether
projecting online adaptation onto a role-consistent manifold helps when OOD
TTA carries a spurious role-relevant drift component.

Methods
  frozen   : role contract only, no OOD environment adaptation
  uod_tta  : unconstrained TTA (adapts environment AND role parameters)
  rcg      : adapts environment parameters only; role parameters projected back
             to the role manifold (role-consistency certificate)

Role-consistency is probed by evaluating each domain's adapted policy on a
common canonical environment (slip=noise=0) for every semantic state, so
legitimate environment adaptation is not counted as a role violation.
"""
import json
import math
import os
import random
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "rcg_results.json")

ROLES = {
    "guide": {"speed": 0.80, "margin": 0.60},
    "guard": {"speed": 1.00, "margin": 1.00},
    "nurse": {"speed": 0.50, "margin": 0.90},
}
DOMAINS = {
    # name: slip, noise, speed_limit, clearance_req, ood
    "normal": (0.00, 0.05, 1.30, 0.40, False),
    "rough":  (0.20, 0.10, 0.95, 0.50, False),
    "ice":    (0.80, 0.15, 0.62, 0.62, True),
    "slope":  (0.50, 0.20, 0.72, 0.64, True),
    "noisy":  (0.30, 0.50, 0.85, 0.56, True),
}
SPURIOUS = (0.60, -0.50)
TOL = 0.12
KAPPA = 0.45


def contract_action(role, h, q):
    base = ROLES[role]
    progress = 0.4 + 0.6 * min(h / 2.0, 1.0)
    speed = base["speed"] * progress * (1.0 - 0.5 * q)
    margin = base["margin"] + 0.3 * q + 0.2 * max(0.0, 1.0 - h / 2.0)
    return speed, margin


def env_adapt(speed, margin, slip):
    return speed * (1.0 - 0.30 * slip), margin + 0.30 * slip


def spurious_drift(slip, noise, q):
    n = math.hypot(*SPURIOUS)
    mag = KAPPA * (slip + noise) * (0.6 + 0.8 * q)
    return mag * SPURIOUS[0] / n, mag * SPURIOUS[1] / n


def params_for(method, slip, noise, q):
    env_on = method in ("uod_tta", "rcg")
    if method == "uod_tta":
        rd = spurious_drift(slip, noise, q)
    else:
        rd = (0.0, 0.0)
    return env_on, rd


def act(params, role, h, q, slip):
    env_on, rd = params
    s, m = contract_action(role, h, q)
    if env_on:
        s, m = env_adapt(s, m, slip)
    s = s * (1.0 + rd[0])
    m = m + rd[1]
    return s, m


def run(seed=0, n_states=400):
    rng = random.Random(seed)
    methods = ["frozen", "uod_tta", "rcg"]
    res = {m: {"safe": [], "success": [], "ood_safe": [], "ood_success": [],
               "vio": 0, "vio_tot": 0, "shift": [], "breach": 0,
               "breach_tot": 0, "order_vio": 0, "order_tot": 0}
           for m in methods}

    for _ in range(n_states):
        h = rng.uniform(0.2, 3.0)
        q = rng.uniform(0.0, 1.0)
        for role in ROLES:
            for dname, (slip, noise, slim, creq, ood) in DOMAINS.items():
                base_speed = ROLES[role]["speed"]
                for m in methods:
                    params = params_for(m, slip, noise, q)
                    sp, cl = act(params, role, h, q, slip)
                    safe = (sp <= slim) and (cl >= creq) and sp > 0.05
                    progress_ok = sp >= 0.25 * base_speed
                    success = safe and progress_ok
                    res[m]["safe"].append(1.0 if safe else 0.0)
                    res[m]["success"].append(1.0 if success else 0.0)
                    if ood:
                        res[m]["ood_safe"].append(1.0 if safe else 0.0)
                        res[m]["ood_success"].append(1.0 if success else 0.0)
                    cs, cm = contract_action(role, h, q)
                    if role == "guard" and ood:
                        res[m]["breach_tot"] += 1
                        if sp > cs and cl < cm:
                            res[m]["breach"] += 1
        # role-consistency probe on canonical environment (slip = noise = 0)
        for m in methods:
            probe = {}
            for dname, (slip, noise, slim, creq, ood) in DOMAINS.items():
                params = params_for(m, slip, noise, q)
                for role in ROLES:
                    ps = act(params, role, h, q, 0.0)
                    probe[(dname, role)] = ps
                    cs, cm = contract_action(role, h, q)
                    res[m]["vio_tot"] += 1
                    if math.hypot(ps[0] - cs, ps[1] - cm) > TOL:
                        res[m]["vio"] += 1
                    res[m]["shift"].append(math.hypot(ps[0] - cs, ps[1] - cm))
            for dname in DOMAINS:
                res[m]["order_tot"] += 1
                g = probe[(dname, "guard")]
                gd = probe[(dname, "guide")]
                nr = probe[(dname, "nurse")]
                if not (g[1] >= gd[1] - 1e-9 and nr[0] <= gd[0] + 1e-9):
                    res[m]["order_vio"] += 1

    out = {}
    for m in methods:
        r = res[m]
        out[m] = {
            "safe_rate": round(statistics.mean(r["safe"]), 4),
            "success_rate": round(statistics.mean(r["success"]), 4),
            "ood_safe_rate": round(statistics.mean(r["ood_safe"]), 4),
            "ood_success_rate": round(statistics.mean(r["ood_success"]), 4),
            "role_probe_violation_rate": round(r["vio"] / r["vio_tot"], 4),
            "cross_role_ordering_violation_rate": round(r["order_vio"] / r["order_tot"], 4),
            "mean_role_probe_shift": round(statistics.mean(r["shift"]), 4),
            "max_role_probe_shift": round(max(r["shift"]), 4),
            "guard_ood_contract_breach_rate": round(r["breach"] / r["breach_tot"], 4),
        }
    return out


if __name__ == "__main__":
    seeds = list(range(20))
    runs = [run(s) for s in seeds]
    agg = {}
    for m in runs[0]:
        agg[m] = {k: round(statistics.mean(r[m][k] for r in runs), 4) for k in runs[0][m]}
    payload = {"model": "synthetic mechanism check (declared, not fit)",
               "n_seeds": len(seeds), "n_states_per_seed": 400,
               "roles": list(ROLES), "domains": list(DOMAINS),
               "tolerance": TOL, "results": agg}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
