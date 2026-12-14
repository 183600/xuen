#!/usr/bin/env python3
"""U22 toy mechanism simulations (stdlib only).

Three independent, explicitly-labelled toy checks:
  A. open-loop insertion vs position-based compliant spiral search under
     lateral geometric error (Rayleigh model).
  B. discrete 1-DOF admittance stability boundary under loop delay d.
  C. competition portfolio scheduler: verify/re-enter masks vs time budget.

NOT benchmark results. Every parameter is an assumption printed to the JSON.
"""
import json, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(20261214)

# ---------------------------------------------------------------- A. search
def spiral_points(R, step):
    """Archimedean spiral from centre to radius R, roughly `step` apart."""
    pts = [(0.0, 0.0)]
    r = 0.0
    theta = 0.0
    while r <= R:
        r = step * theta / (2 * math.pi)
        pts.append((r * math.cos(theta), r * math.sin(theta)))
        # arc-length increment ~ sqrt(r^2 + (dr/dtheta)^2); use small dtheta
        theta += 2 * math.pi * step / max(2 * math.pi * r, step)
    return pts

def sim_search():
    sigma = 3.0e-3          # lateral error std (m)
    r_tol = 1.0e-3          # hole clearance radius (m)
    N = 40000
    samples = []
    for _ in range(N):
        e = (random.gauss(0, sigma), random.gauss(0, sigma))
        samples.append(e)
    rows = []
    for R_mm in [0, 2, 3, 4, 5, 6]:
        R = R_mm * 1e-3
        pts = spiral_points(R, step=r_tol) if R > 0 else [(0.0, 0.0)]
        ok = 0
        for (ex, ey) in samples:
            hit = False
            for (px, py) in pts:
                if (ex - px) ** 2 + (ey - py) ** 2 <= r_tol ** 2:
                    hit = True
                    break
            ok += hit
        # 30 Hz probe cadence: one probe point per control tick, plus insertion
        t_search = max(len(pts) - 1, 0) / 30.0 + 1.0
        rows.append({
            "R_mm": R_mm,
            "probe_points": len(pts),
            "success_rate": ok / N,
            "search_time_s": round(t_search, 3),
            "success_per_s": round((ok / N) / t_search, 4),
        })
    return {"sigma_m": sigma, "r_tol_m": r_tol, "N": N,
            "analytic_open_loop": 1 - math.exp(-(r_tol ** 2) / (2 * sigma ** 2)),
            "rows": rows}

# ---------------------------------------------------------------- B. delay
def admittance_stable(c, d, H=4000, cap=1e6):
    e = [0.0] * (H + d + 2)
    e[0] = 1.0
    for t in range(1, H):
        idx = t - 1 - d
        prev = e[t - 1]
        delayed = e[idx] if idx >= 0 else 0.0
        e[t] = prev - c * delayed
        if abs(e[t]) > cap:
            return False
    return True

def sim_delay():
    rows = []
    for d in range(0, 8):
        lo, hi = 1e-6, 3.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if admittance_stable(mid, d):
                lo = mid
            else:
                hi = mid
        rows.append({"delay_steps_d": d, "delay_ms_at_30Hz": round(d * 1000 / 30, 1),
                     "c_max": round(lo, 4)})
    return {"law": "e[t]=e[t-1]-c*e[t-1-d]; e[-]=0; bounded over 4000 steps",
            "rows": rows}

# ---------------------------------------------------------------- C. scheduler
def run_episode(policy, p, w, c_attempt, c_verify, c_reentry,
                pi_v, pi_r, mu, T, max_reentry=2):
    m = len(p)
    valid = [False] * m
    done = [False] * m
    t = 0.0
    reentries = [0] * m
    # attempt steps in order; each step retried at most once on failure
    for i in range(m):
        if t >= T:
            break
        # attempt (up to 2 tries)
        tries = 0
        while tries < 2 and t < T:
            t += c_attempt[i]
            tries += 1
            if random.random() < p[i]:
                done[i] = True
                valid[i] = True
                break
        if not done[i]:
            continue
        # adversary undo hazard: applied after completion, before episode end
        if random.random() < mu[i]:
            valid[i] = False
        # policy decides whether to verify this step
        if policy[i] and t < T:
            t += c_verify
            if not valid[i] and random.random() < pi_v:
                # detected undone -> re-enter
                while reentries[i] < max_reentry and t < T:
                    reentries[i] += 1
                    t += c_reentry
                    if random.random() < pi_r:
                        valid[i] = True
                        break
    return sum(w[i] for i in range(m) if valid[i]), t

def mean_episode(policy, **kw):
    n = kw.pop("N", 12000)
    tot_s = 0.0
    tot_t = 0.0
    for _ in range(n):
        s, t = run_episode(policy, **kw)
        tot_s += s
        tot_t += t
    return tot_s / n, tot_t / n

def sim_scheduler():
    scenarios = {
        "S1_3step_T16": dict(w=[0.30, 0.30, 0.40], p=[0.75, 0.72, 0.50],
                             c_attempt=[2.0, 2.0, 3.0], mu=[0.25, 0.30, 0.45],
                             T=16.0),
        "S2_4step_T10": dict(w=[0.15, 0.15, 0.20, 0.50], p=[0.80, 0.75, 0.60, 0.45],
                             c_attempt=[1.5, 1.5, 2.0, 3.0], mu=[0.20, 0.25, 0.35, 0.50],
                             T=10.0),
    }
    out = {}
    for name, sc in scenarios.items():
        m = len(sc["w"])
        base = dict(p=sc["p"], w=sc["w"], c_attempt=sc["c_attempt"],
                    c_verify=0.5, c_reentry=2.0, pi_v=0.90, pi_r=0.70,
                    mu=sc["mu"], T=sc["T"])
        policies = {
            "no_verify":        [False] * m,
            "verify_all(U21)":  [True] * m,
            "verify_last_only": [False] * (m - 1) + [True],
            "verify_top2_wmu":  [i in sorted(range(m), key=lambda i: sc["w"][i] * sc["mu"][i], reverse=True)[:2] for i in range(m)],
        }
        rows = []
        for pname, pol in policies.items():
            s, t = mean_episode(pol, **base)
            rows.append({"policy": pname, "mask": pol,
                         "expected_score": round(s, 4),
                         "expected_time_s": round(t, 3)})
        best = None
        for mask in range(1 << m):
            pol = [bool(mask & (1 << i)) for i in range(m)]
            s, t = mean_episode(pol, **base)
            if best is None or s > best["expected_score"]:
                best = {"policy": "mask_" + "".join("1" if x else "0" for x in pol),
                        "mask": pol, "expected_score": round(s, 4),
                        "expected_time_s": round(t, 3)}
        out[name] = {"params": sc, "rows": rows, "oracle": best}
    return out

if __name__ == "__main__":
    out = {"A_search": sim_search(), "B_delay": sim_delay(),
           "C_scheduler": sim_scheduler(),
           "disclaimer": "Toy mechanism checks with assumed parameters; not UniBot results."}
    with open(os.path.join(HERE, "u22_acs_results.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))
