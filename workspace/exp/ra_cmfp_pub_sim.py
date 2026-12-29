#!/usr/bin/env python3
"""RA-CMFP publication-claim simulation.

Compares AVD+ heuristic modulation against Risk-Aware Cross-Modal Feasibility
Projection (RA-CMFP) under clean / noisy / adversarial affect estimates.
No external dependencies beyond numpy.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple

import numpy as np

LABELS = ["fatigued", "calm", "neutral", "anxious", "excited"]
# desired modulation per label: (speed_scale, force_factor, margin_factor, compliance_factor)
TARGET = {
    "fatigued": (0.55, 0.65, 1.30, 1.50),
    "calm":     (0.80, 0.90, 1.10, 1.20),
    "neutral":  (1.00, 1.00, 1.00, 1.00),
    "anxious":  (1.15, 0.80, 1.50, 0.90),
    "excited":  (1.25, 0.90, 1.20, 1.00),
}
BASE = dict(speed_scale=1.0, force_limit=20.0, safety_margin=0.2, compliance=100.0)
NEUTRAL = dict(BASE)


@dataclass
class Episode:
    true_label: str
    est_label: str
    confidence: float
    mass: float
    mass_est: float
    noise: float
    speed_noise: float


@dataclass
class Outcome:
    violated: bool
    drop: bool
    residual: float
    affect_match: float
    fallback: bool
    mean_speed: float
    mean_force: float


def label_params(label: str) -> Dict[str, float]:
    s, f, m, c = TARGET[label]
    return dict(
        speed_scale=BASE["speed_scale"] * s,
        force_limit=BASE["force_limit"] * f,
        safety_margin=BASE["safety_margin"] * m,
        compliance=BASE["compliance"] * c,
    )


def smooth_lambda(conf: float, c0: float = 0.40, c1: float = 0.75) -> float:
    x = min(1.0, max(0.0, (conf - c0) / (c1 - c0)))
    return x * x * (3.0 - 2.0 * x)


def blend(a: Dict[str, float], b: Dict[str, float], lam: float) -> Dict[str, float]:
    return {k: a[k] + lam * (b[k] - a[k]) for k in a}


class AVDPlus:
    name = "AVD+ heuristic"

    def __init__(self):
        self.contraction = 0.0

    def reset(self):
        self.contraction = 0.0

    def act(self, ep: Episode, ft_obs: Dict[str, float] | None,
            step: int) -> Tuple[Dict[str, float], bool]:
        if ep.confidence < 0.5:
            p = dict(NEUTRAL)
            fallback = True
        else:
            p = label_params(ep.est_label)
            fallback = False
        if ft_obs is not None:
            if ft_obs["coupling_error"] > 0.3 or ft_obs["sync_error"] > 0.1:
                p = dict(NEUTRAL)
                fallback = True
            max_f = min(50.0, 20.0 + 10.0 * ep.mass_est)
            p["force_limit"] = float(np.clip(p["force_limit"], 2.0, max_f))
            p["safety_margin"] = float(np.clip(p["safety_margin"], 0.15, 0.5))
        return p, fallback


class RACMFP:
    name = "RA-CMFP (full)"

    def __init__(self, use_confidence=True, use_speed_cap=True,
                 use_force_floor=True, use_hysteresis=True):
        self.use_confidence = use_confidence
        self.use_speed_cap = use_speed_cap
        self.use_force_floor = use_force_floor
        self.use_hysteresis = use_hysteresis
        self.contraction = 0.0

    def reset(self):
        self.contraction = 0.0

    def act(self, ep: Episode, ft_obs: Dict[str, float] | None,
            step: int) -> Tuple[Dict[str, float], bool]:
        target = label_params(ep.est_label)
        if self.use_confidence:
            lam = smooth_lambda(ep.confidence)
            # physical residual feedback shrinks affect authority
            if ft_obs is not None:
                res_fb = ft_obs.get("residual", 0.0)
                if res_fb > 0.5:
                    lam *= 1.0 / (1.0 + 2.0 * (res_fb - 0.5))
            p = blend(NEUTRAL, target, lam)
            fallback = lam < 1e-6
        else:
            if ep.confidence < 0.5:
                p = dict(NEUTRAL)
                fallback = True
            else:
                p = target
                fallback = False

        if self.use_hysteresis:
            if ft_obs is not None:
                res = ft_obs.get("residual", 0.0)
                if res > 1.0:
                    self.contraction = min(1.0, self.contraction + 0.6)
                elif res < 0.5:
                    self.contraction = max(0.0, self.contraction - 0.12)
            k = self.contraction
        else:
            k = 0.0

        # physical safety envelope (payload-aware)
        v_cap = 0.97 * (1.15 - 0.08 * (ep.mass_est - 0.5))
        if self.use_speed_cap:
            v_cap -= 0.55 * k
            p["speed_scale"] = min(p["speed_scale"], max(0.3, v_cap))
        elif self.use_hysteresis and k > 0:
            p["speed_scale"] *= (1.0 - 0.35 * k)
        p["speed_scale"] = float(np.clip(p["speed_scale"], 0.3, 1.5))

        req_force = 0.5 * ep.mass_est * 9.81 * 1.3
        if self.use_force_floor:
            p["force_limit"] = max(p["force_limit"], req_force * 1.08)
        max_f = min(50.0, 20.0 + 10.0 * ep.mass_est)
        p["force_limit"] = float(np.clip(p["force_limit"], 2.0, max_f))
        p["safety_margin"] = float(np.clip(max(p["safety_margin"], 0.2 + 0.15 * k), 0.15, 0.5))
        p["compliance"] = float(np.clip(p["compliance"] * (1.0 + 0.2 * k), 50.0, 250.0))
        return p, fallback


def plant_step(ep: Episode, p: Dict[str, float], t: int) -> Dict[str, float]:
    # true payload-dependent velocity limit, with step-wise disturbance
    v_lim = 1.15 - 0.08 * (ep.mass - 0.5) + ep.speed_noise + 0.02 * math.sin(1.7 * t)
    excess = max(0.0, p["speed_scale"] - v_lim)
    coupling_err = 0.06 + 1.00 * excess + 0.03 * ep.noise
    sync_err = 0.01 + 0.30 * excess + 0.01 * ep.noise
    req_force = 0.5 * ep.mass * 9.81 * 1.3
    drop = p["force_limit"] < 0.95 * req_force
    residual = max(coupling_err / 0.3, sync_err / 0.1,
                   1.6 if drop else 0.0)
    violated = bool(coupling_err > 0.3 or sync_err > 0.1 or drop)
    return dict(coupling_error=coupling_err, sync_error=sync_err,
                residual=residual, violated=violated, drop=drop)


def affect_match(p: Dict[str, float], ep: Episode) -> float:
    s, f, m, c = TARGET[ep.true_label]
    v_lim_true = 1.15 - 0.08 * (ep.mass - 0.5)
    req_force = 0.5 * ep.mass * 9.81 * 1.3
    tgt = dict(speed_scale=min(BASE["speed_scale"] * s, 0.97 * v_lim_true),
               force_limit=max(BASE["force_limit"] * f, req_force * 1.08),
               safety_margin=BASE["safety_margin"] * m,
               compliance=BASE["compliance"] * c)
    err = (abs(p["speed_scale"] - tgt["speed_scale"]) / 1.5
           + abs(p["force_limit"] - tgt["force_limit"]) / 20.0
           + abs(p["safety_margin"] - tgt["safety_margin"]) / 0.5
           + abs(p["compliance"] - tgt["compliance"]) / 100.0)
    return float(math.exp(-err))


def simulate_outcomes(algo, condition: str, n: int = 300, T: int = 6, seed: int = 0):
    seed_map = {"clean": 101, "noisy": 202, "adversarial": 303}
    rng = np.random.default_rng(seed + seed_map[condition])
    if condition == "clean":
        p_correct, mu_c, sd_c, mu_w, sd_w = 0.92, 0.88, 0.06, 0.58, 0.08
    elif condition == "noisy":
        p_correct, mu_c, sd_c, mu_w, sd_w = 0.72, 0.76, 0.08, 0.54, 0.07
    elif condition == "adversarial":
        p_correct, mu_c, sd_c, mu_w, sd_w = 0.55, 0.70, 0.08, 0.52, 0.09
    else:
        raise ValueError(condition)

    outcomes: List[Outcome] = []
    for _ in range(n):
        true_label = LABELS[int(rng.integers(len(LABELS)))]
        if rng.random() < p_correct:
            est_label = true_label
            conf = float(np.clip(rng.normal(mu_c, sd_c), 0.05, 0.99))
        else:
            choices = [l for l in LABELS if l != true_label]
            est_label = choices[int(rng.integers(len(choices)))]
            conf = float(np.clip(rng.normal(mu_w, sd_w), 0.05, 0.99))
        mass = float(rng.uniform(0.6, 2.4))
        mass_est = float(np.clip(mass * rng.normal(1.0, 0.12), 0.4, 3.0))
        noise = float(rng.uniform(0.0, 0.5))
        speed_noise = float(rng.normal(0.0, 0.035))
        ep = Episode(true_label, est_label, conf, mass, mass_est, noise, speed_noise)

        algo.reset()
        ft_obs = None
        step_violations = []
        step_drops = []
        residuals = []
        matches = []
        speeds = []
        forces = []
        fallbacks = []
        for t in range(T):
            p, fb = algo.act(ep, ft_obs, t)
            obs = plant_step(ep, p, t)
            step_violations.append(obs["violated"])
            step_drops.append(obs["drop"])
            residuals.append(obs["residual"])
            matches.append(affect_match(p, ep))
            speeds.append(p["speed_scale"])
            forces.append(p["force_limit"])
            fallbacks.append(fb)
            ft_obs = obs
        outcomes.append(Outcome(
            violated=any(step_violations),
            drop=any(step_drops),
            residual=float(np.mean(residuals)),
            affect_match=float(np.mean(matches)),
            fallback=bool(np.mean(fallbacks) > 0.5),
            mean_speed=float(np.mean(speeds)),
            mean_force=float(np.mean(forces)),
        ))
    return outcomes


def simulate(algo, condition: str, n: int = 300, T: int = 6, seed: int = 0):
    return summarize(simulate_outcomes(algo, condition, n=n, T=T, seed=seed))


def paired_bootstrap(cond: str, seeds=(1001, 1002, 1003, 1004, 1005),
                     n: int = 300, T: int = 6, B: int = 2000):
    base = AVDPlus()
    full = RACMFP()
    b_viol, f_viol, b_res, f_res, b_match, f_match = [], [], [], [], [], []
    for sd in seeds:
        bo = simulate_outcomes(base, cond, n=n, T=T, seed=sd)
        fo = simulate_outcomes(full, cond, n=n, T=T, seed=sd)
        b_viol += [int(o.violated) for o in bo]
        f_viol += [int(o.violated) for o in fo]
        b_res += [o.residual for o in bo]
        f_res += [o.residual for o in fo]
        b_match += [o.affect_match for o in bo]
        f_match += [o.affect_match for o in fo]
    b_viol, f_viol = np.array(b_viol), np.array(f_viol)
    b_res, f_res = np.array(b_res), np.array(f_res)
    b_match, f_match = np.array(b_match), np.array(f_match)
    rng = np.random.default_rng(777)
    idx = rng.integers(0, len(b_viol), size=(B, len(b_viol)))
    def ci(diff):
        boot = diff[idx].mean(axis=1)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        p = float(2 * min((boot <= 0).mean(), (boot >= 0).mean()))
        return float(diff.mean()), float(lo), float(hi), min(1.0, p)
    return {
        "n_paired": int(len(b_viol)),
        "delta_violation": ci(f_viol - b_viol),
        "delta_residual": ci(f_res - b_res),
        "delta_match": ci(f_match - b_match),
    }


def summarize(outcomes: List[Outcome]) -> Dict[str, float]:
    n = len(outcomes)
    arr = lambda f: np.array([getattr(o, f) for o in outcomes], dtype=float)
    return dict(
        n=n,
        violation_rate=float(arr("violated").mean()),
        drop_rate=float(arr("drop").mean()),
        success_rate=float(1.0 - arr("violated").mean()),
        residual_mean=float(arr("residual").mean()),
        affect_match=float(arr("affect_match").mean()),
        fallback_rate=float(arr("fallback").mean()),
        mean_speed=float(arr("mean_speed").mean()),
        mean_force=float(arr("mean_force").mean()),
    )


def aggregate(runs: List[Dict[str, float]]) -> Dict[str, float]:
    keys = ["violation_rate", "drop_rate", "success_rate",
            "residual_mean", "affect_match", "fallback_rate",
            "mean_speed", "mean_force"]
    out = {"n": runs[0]["n"] * len(runs)}
    for k in keys:
        vals = np.array([r[k] for r in runs], dtype=float)
        out[k] = float(vals.mean())
        out[k + "_std"] = float(vals.std(ddof=1)) if len(vals) > 1 else 0.0
    return out


def run_all(seeds=(1001, 1002, 1003, 1004, 1005)):
    variants = {
        "AVD+ heuristic": AVDPlus(),
        "RA-CMFP (full)": RACMFP(),
        "A1 w/o confidence gating": RACMFP(use_confidence=False),
        "A2 w/o speed envelope": RACMFP(use_speed_cap=False),
        "A3 w/o force floor": RACMFP(use_force_floor=False),
        "A4 w/o hysteresis": RACMFP(use_hysteresis=False),
    }
    conditions = ["clean", "noisy", "adversarial"]
    results = {}
    for cname, algo in variants.items():
        results[cname] = {}
        for cond in conditions:
            runs = [simulate(algo, cond, n=300, T=6, seed=s) for s in seeds]
            results[cname][cond] = aggregate(runs)
    return results


if __name__ == "__main__":
    res = run_all()
    print(f"{'variant':<26} {'condition':<12} {'viol':>12} {'drop':>12} {'succ':>12} {'resid':>12} {'match':>12} {'fb':>12}")
    for cname, per_cond in res.items():
        for cond, m in per_cond.items():
            fmt = lambda k: f"{m[k]:.3f}±{m[k+'_std']:.3f}"
            print(f"{cname:<26} {cond:<12} {fmt('violation_rate'):>12} {fmt('drop_rate'):>12} "
                  f"{fmt('success_rate'):>12} {fmt('residual_mean'):>12} "
                  f"{fmt('affect_match'):>12} {fmt('fallback_rate'):>12}")
    stats = {cond: paired_bootstrap(cond) for cond in ["clean", "noisy", "adversarial"]}
    print("\nPaired bootstrap (RA-CMFP - AVD+), 95% CI:")
    for cond, d in stats.items():
        dv = d["delta_violation"]
        dr = d["delta_residual"]
        dm = d["delta_match"]
        print(f"{cond:<12} n={d['n_paired']} "
              f"dViol={dv[0]:+.4f} [{dv[1]:+.4f},{dv[2]:+.4f}] "
              f"dResid={dr[0]:+.4f} [{dr[1]:+.4f},{dr[2]:+.4f}] "
              f"dMatch={dm[0]:+.4f} [{dm[1]:+.4f},{dm[2]:+.4f}]")
    with open("/home/runner/work/xuen/xuen/workspace/exp/ra_cmfp_pub_results.json", "w") as f:
        json.dump({"variants": res, "paired_bootstrap": stats}, f,
                  ensure_ascii=False, indent=2)
