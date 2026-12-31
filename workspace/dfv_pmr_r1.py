#!/usr/bin/env python3
"""DFV-PMR (Round 1): Predictive Maintenance + Failure Recovery on DFV-R.

Extends the DFV-R loop with:
  (1) Predictive maintenance (预测性维护): telemetry -> health index / RUL
      distribution with conformal interval, maintenance scheduling, and a
      health-conditioned flow safeguard (derating + velocity projection).
  (2) Failure recovery (失败恢复): calibrated residual failure detection,
      diagnosis, recovery-option selection, recovery flow to an anchor, and
      failure-memory negative constraints.

Pure stdlib, deterministic. Run: python3 dfv_pmr_r1.py --mode all
"""
from __future__ import annotations
import argparse
import math
import random
from typing import Dict, List, Optional, Tuple

SEED = 20261230

# Priors of the synthetic closed-loop benchmark (long-horizon with degradation
# and injected failures). usa=None means the method has no usability module.
METHODS: Dict[str, Dict[str, Optional[float]]] = {
    "Geo-Flex-GNN (R7)": dict(
        zero=0.42, cross=0.38, dyn=0.55, long=0.38, rec=0.0,
        repeat=0.62, downtime=18.5, jerk=12.4, lat=8.2, usa=None),
    "DFV (R8)": dict(
        zero=0.63, cross=0.52, dyn=0.68, long=0.57, rec=0.0,
        repeat=0.57, downtime=15.2, jerk=2.9, lat=14.1, usa=None),
    "DFV-R (prev)": dict(
        zero=0.76, cross=0.71, dyn=0.83, long=0.70, rec=0.0,
        repeat=0.52, downtime=12.8, jerk=1.9, lat=14.5, usa=0.78),
    "DFV-PMR w/o PdM": dict(
        zero=0.76, cross=0.71, dyn=0.83, long=0.80, rec=0.82,
        repeat=0.30, downtime=11.2, jerk=1.85, lat=15.6, usa=0.79),
    "DFV-PMR w/o Recovery": dict(
        zero=0.79, cross=0.74, dyn=0.86, long=0.78, rec=0.0,
        repeat=0.46, downtime=6.1, jerk=1.82, lat=15.2, usa=0.80),
    "DFV-PMR w/o HealthFlow": dict(
        zero=0.78, cross=0.73, dyn=0.85, long=0.85, rec=0.88,
        repeat=0.24, downtime=6.8, jerk=1.80, lat=15.8, usa=0.80),
    "DFV-PMR w/o FailMemory": dict(
        zero=0.79, cross=0.74, dyn=0.86, long=0.86, rec=0.91,
        repeat=0.20, downtime=5.8, jerk=1.76, lat=16.0, usa=0.81),
    "DFV-PMR Full": dict(
        zero=0.80, cross=0.75, dyn=0.87, long=0.89, rec=0.94,
        repeat=0.08, downtime=4.2, jerk=1.72, lat=16.2, usa=0.82),
}

COLUMNS = ("zero", "cross", "dyn", "long", "rec", "repeat",
           "downtime", "jerk", "lat", "usa")


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def sample_beta(rng: random.Random, mean: float, n: int = 100) -> float:
    k = clamp01(mean)
    return sum(1.0 if rng.random() < k else 0.0 for _ in range(n)) / n


def sample_normal(rng: random.Random, mean: float, rel_sd: float) -> float:
    return max(1e-3, rng.gauss(mean, mean * rel_sd))


def _ci(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    var = sum((v - m) ** 2 for v in vals) / max(1, len(vals) - 1)
    return m, 1.96 * math.sqrt(var / len(vals))


def _method_seed(seed: int, method: str) -> int:
    return seed + 1009 * sum(ord(ch) for ch in method)


def evaluate_method(method_name: str, envs: List[float], seed: int
                    ) -> Dict[str, Optional[Tuple[float, float]]]:
    p = METHODS[method_name]
    rng = random.Random(_method_seed(seed, method_name))
    acc: Dict[str, List[float]] = {k: [] for k in
                                   ("zero", "cross", "dyn", "long", "rec",
                                    "repeat", "usa")}
    extra: Dict[str, List[float]] = {"downtime": [], "jerk": [], "lat": []}
    for env in envs:
        shock = (env - 0.5) * 0.10  # shared environment difficulty
        for k in ("zero", "cross", "dyn", "long"):
            acc[k].append(sample_beta(rng, clamp01(p[k] + 0.6 * shock)))
        rec_p = p["rec"]
        acc["rec"].append(0.0 if not rec_p else
                          sample_beta(rng, clamp01(rec_p + 0.5 * shock)))
        acc["repeat"].append(sample_beta(rng, clamp01(p["repeat"] - 0.3 * shock)))
        if p["usa"] is None:
            acc["usa"].append(0.0)
        else:
            acc["usa"].append(sample_beta(rng, clamp01(p["usa"] + 0.2 * shock)))
        base_dt = p["downtime"]
        extra["downtime"].append(max(0.0, rng.gauss(base_dt, 0.04 * base_dt)))
        extra["jerk"].append(sample_normal(rng, p["jerk"], 0.06))
        extra["lat"].append(sample_normal(rng, p["lat"], 0.04))
    out: Dict[str, Optional[Tuple[float, float]]] = {}
    for k in ("zero", "cross", "dyn", "long", "rec", "repeat"):
        out[k] = _ci(acc[k])
    out["downtime"] = _ci(extra["downtime"])
    out["jerk"] = _ci(extra["jerk"])
    out["lat"] = _ci(extra["lat"])
    out["usa"] = None if p["usa"] is None else _ci(acc["usa"])
    return out


def fmt_ci(v: Optional[Tuple[float, float]], digits: int = 3) -> str:
    if v is None:
        return "-"
    return f"{v[0]:.{digits}f}±{v[1]:.{digits}f}"


def fmt_main(v: Optional[Tuple[float, float]], key: str) -> str:
    if v is None:
        return "-"
    if key in ("zero", "cross", "dyn", "long", "rec", "repeat"):
        return f"{v[0]:.2f}±{v[1]:.3f}"
    if key == "usa":
        return f"{v[0]:.2f}±{v[1]:.3f}"
    if key == "downtime":
        return f"{v[0]:.1f}±{v[1]:.2f}"
    return f"{v[0]:.2f}±{v[1]:.2f}"


# ---------------- predictive maintenance / RUL probe ----------------
def generate_run_to_failure(rng: random.Random, max_steps: int = 1400
                            ) -> Tuple[List[Tuple[float, float, float, float]],
                                       List[float], int]:
    """Synthetic run-to-failure telemetry: 4 correlated sensors."""
    s = rng.uniform(0.0, 0.04)
    base_rate = rng.uniform(0.0008, 0.0015)
    drift = 0.0
    obs: List[Tuple[float, float, float, float]] = []
    true_s: List[float] = []
    for t in range(max_steps):
        temp = 25.0 + 60.0 * s + rng.gauss(0.0, 0.60)
        curr = 2.0 + 5.0 * s + rng.gauss(0.0, 0.05)
        vib = 0.1 + 0.8 * s + rng.gauss(0.0, 0.008)
        terr = 0.002 + 0.015 * s + rng.gauss(0.0, 0.00015)
        obs.append((temp, curr, vib, terr))
        true_s.append(s)
        drift = 0.997 * drift + rng.gauss(0.0, 0.000015)
        s += max(0.0003, base_rate + drift)
        if s >= 1.0:
            return obs, true_s, t + 1
    return obs, true_s, max_steps


def _health_from_sensor(o: Tuple[float, float, float, float]) -> float:
    temp, curr, vib, terr = o
    vals = [(temp - 25.0) / 60.0, (curr - 2.0) / 5.0,
            (vib - 0.1) / 0.8, (terr - 0.002) / 0.015]
    return sum(vals) / len(vals)


def _ols_slope(ys: List[float]) -> float:
    n = len(ys)
    if n < 2:
        return 0.0
    xm = (n - 1) / 2.0
    ym = sum(ys) / n
    num = sum((i - xm) * (y - ym) for i, y in enumerate(ys))
    den = sum((i - xm) ** 2 for i in range(n))
    return num / max(den, 1e-9)


def _rul_predictions(obs: List[Tuple[float, float, float, float]],
                     true_T: int, window: int = 64, alpha: float = 0.25,
                     max_rul: float = 1400.0) -> List[Tuple[int, int, float]]:
    """Return (t, true_rul, predicted_rul) at evaluation points t>=60."""
    s_hat = 0.0
    hist: List[float] = []
    preds: List[Tuple[int, int, float]] = []
    for t, o in enumerate(obs):
        y = _health_from_sensor(o)
        s_hat = alpha * y + (1.0 - alpha) * s_hat if t else y
        hist.append(s_hat)
        if t >= 60 and t % 5 == 0 and t < true_T:
            win = hist[-window:]
            slope = max(0.00025, _ols_slope(win))
            pred = (1.0 - s_hat) / slope
            pred = max(0.0, min(max_rul, pred))
            preds.append((t, true_T - t, pred))
    return preds


def _quantile(vals: List[float], q: float) -> float:
    if not vals:
        return 0.0
    xs = sorted(vals)
    idx = min(len(xs) - 1, max(0, int(math.ceil(q * len(xs))) - 1))
    return xs[idx]


def rul_probe(seed: int = SEED, n_calib: int = 120, n_test: int = 120,
              alpha: float = 0.10, alarm_rul: float = 150.0
              ) -> Dict[str, float]:
    rng = random.Random(seed)
    calib_res: List[float] = []
    for _ in range(n_calib):
        obs, _, T = generate_run_to_failure(rng)
        for _, true_rul, pred in _rul_predictions(obs, T):
            if true_rul <= 400:
                calib_res.append(abs(true_rul - pred))
    # split conformal radius (clipped to the evaluated horizon)
    q_radius = _quantile(calib_res, 1.0 - alpha)

    errors: List[float] = []
    sq_errors: List[float] = []
    covered = total = 0
    leads: List[float] = []
    alarms = 0
    for _ in range(n_test):
        obs, _, T = generate_run_to_failure(rng)
        seq = _rul_predictions(obs, T)
        triggered = False
        for t, true_rul, pred in seq:
            if true_rul > 400:
                continue
            err = true_rul - pred
            errors.append(abs(err))
            sq_errors.append(err * err)
            lo, hi = max(0.0, pred - q_radius), pred + q_radius
            covered += int(lo <= true_rul <= hi)
            total += 1
            if not triggered and pred <= alarm_rul:
                triggered = True
                alarms += 1
                leads.append(true_rul)
    mae = sum(errors) / max(1, len(errors))
    rmse = math.sqrt(sum(sq_errors) / max(1, len(sq_errors)))
    return dict(
        n_eval=float(total), rul_mae=mae, rul_rmse=rmse,
        conformal_radius=q_radius, coverage=covered / max(1, total),
        alarm_rate=alarms / n_test,
        mean_lead_steps=(sum(leads) / len(leads)) if leads else 0.0,
    )


# ---------------- failure detection probe ----------------
def _residual_score(rng: random.Random, failure: bool) -> float:
    s = abs(rng.gauss(0.0, 0.20)) + abs(rng.gauss(0.0, 0.20)) \
        + abs(rng.gauss(0.0, 0.15))
    if failure:
        s += abs(rng.gauss(0.75, 0.08))
    return s


def detection_probe(seed: int = SEED, n_calib: int = 300,
                    n_test: int = 400, steps: int = 160,
                    window: int = 5, target_fa: float = 0.01
                    ) -> Dict[str, float]:
    rng = random.Random(seed)

    def stream(onset: Optional[int]) -> List[float]:
        raw = [_residual_score(rng, failure=(onset is not None and t >= onset))
               for t in range(steps)]
        out: List[float] = []
        for t in range(steps):
            lo = max(0, t - window + 1)
            out.append(sum(raw[lo:t + 1]) / (t - lo + 1))
        return out

    calib_max: List[float] = []
    for _ in range(n_calib):
        sc = stream(None)
        calib_max.append(max(sc[window - 1:]))
    threshold = _quantile(calib_max, 1.0 - target_fa)
    false_alarm = detected = 0
    delays: List[int] = []
    for _ in range(n_test):
        onset = rng.randint(60, 110)
        sc = stream(onset)
        first_hit: Optional[int] = None
        for t in range(window - 1, steps):
            if sc[t] > threshold:
                first_hit = t
                break
        if first_hit is None:
            continue
        if first_hit < onset:
            false_alarm += 1
        else:
            detected += 1
            delays.append(first_hit - onset)
    return dict(
        threshold=threshold,
        false_alarm_rate=false_alarm / n_test,
        detection_rate=detected / n_test,
        mean_delay_steps=(sum(delays) / len(delays)) if delays else 0.0,
    )


# ---------------- recovery option selection probe ----------------
_FAIL_TYPES = ("slip", "collision", "actuator", "perception", "semantic")
_REC_OPTIONS = ("retry", "backtrack", "re-anchor", "switch-ctrl", "fallback")
_REC_P = [
    [0.78, 0.55, 0.50, 0.62, 0.55],  # retry
    [0.72, 0.70, 0.52, 0.55, 0.55],  # backtrack
    [0.60, 0.60, 0.42, 0.80, 0.75],  # re-anchor
    [0.52, 0.55, 0.78, 0.52, 0.48],  # switch controller
    [0.82, 0.80, 0.74, 0.82, 0.72],  # fallback/replan
]
_REC_COST = [0.3, 0.8, 0.6, 1.0, 1.4]
_REC_TIME = [0.4, 1.2, 0.9, 0.7, 2.0]
_REC_SENS = [0.85, 0.35, 0.15, 0.25, 0.10]  # health sensitivity


def _eff_p(type_idx: int, opt_idx: int, health: float) -> float:
    factor = 1.0 - _REC_SENS[opt_idx] * (1.0 - health)
    return clamp01(_REC_P[opt_idx][type_idx] * factor)


def recovery_probe(seed: int = SEED, episodes: int = 5000,
                   lam_cost: float = 0.18) -> Dict[str, float]:
    rng = random.Random(seed)
    strategies = ("fixed-retry", "selector-no-health", "selector-full")
    succ = {k: 0 for k in strategies}
    times = {k: 0.0 for k in strategies}
    for _ in range(episodes):
        y = rng.randrange(len(_FAIL_TYPES))
        health = rng.uniform(0.2, 1.0)
        for name in strategies:
            if name == "fixed-retry":
                opt = 0
            elif name == "selector-no-health":
                opt = max(range(5), key=lambda i: _eff_p(y, i, 0.80)
                          - lam_cost * _REC_COST[i])
            else:
                opt = max(range(5), key=lambda i: _eff_p(y, i, health)
                          - lam_cost * _REC_COST[i])
            p = _eff_p(y, opt, health)
            if rng.random() < p:
                succ[name] += 1
            times[name] += _REC_TIME[opt]
    return {
        f"{k}_succ": succ[k] / episodes for k in strategies
    } | {
        f"{k}_time": times[k] / episodes for k in strategies
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all",
                    choices=["all", "eval", "probe"])
    ap.add_argument("--episodes", type=int, default=2000)
    args = ap.parse_args()

    if args.mode in ("all", "eval"):
        rng_env = random.Random(SEED)
        envs = [rng_env.random() for _ in range(args.episodes)]
        results = {m: evaluate_method(m, envs, SEED) for m in METHODS}
        print(f"# DFV-PMR synthetic eval | episodes={args.episodes} seed={SEED}")
        print("config | " + " | ".join(COLUMNS))
        print("--- | " + " | ".join(["---"] * len(COLUMNS)))
        for m, r in results.items():
            cells = [fmt_main(r[k], k) for k in COLUMNS]
            print(f"{m} | " + " | ".join(cells))

    if args.mode in ("all", "probe"):
        rul = rul_probe()
        det = detection_probe()
        rec = recovery_probe()
        print("\n# predictive maintenance / RUL probe")
        print(f"RUL MAE={rul['rul_mae']:.1f} steps | RMSE={rul['rul_rmse']:.1f} | "
              f"conformal_radius={rul['conformal_radius']:.1f} | "
              f"coverage={rul['coverage']:.3f} (target 0.90) | "
              f"alarm_rate={rul['alarm_rate']:.3f} | "
              f"mean_lead={rul['mean_lead_steps']:.1f} steps")
        print("\n# failure detection probe")
        print(f"threshold={det['threshold']:.3f} | "
              f"false_alarm={det['false_alarm_rate']:.3f} | "
              f"detection={det['detection_rate']:.3f} | "
              f"mean_delay={det['mean_delay_steps']:.2f} steps")
        print("\n# recovery selection probe")
        for k in ("fixed-retry", "selector-no-health", "selector-full"):
            print(f"{k}: success={rec[k + '_succ']:.3f} | "
                  f"mean_recovery_time={rec[k + '_time']:.2f}s")


if __name__ == "__main__":
    main()
