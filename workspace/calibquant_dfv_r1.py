#!/usr/bin/env python3
"""CQ-DFV (Round 1): Calibration-Quantization Co-design for DFV.

Two inspiration words: model quantization + hand-eye calibration.
Synthetic benchmark (pure stdlib) comparing:
  - static hand-eye calibration + fp32 flow (DFV-R baseline)
  - static calibration + int8 PTQ
  - online uncertainty-aware hand-eye calibration (UHEC) + fp32
  - online UHEC + int8 uniform
  - calibration-coupled adaptive mixed precision (CCQ) ablations
  - CQ-DFV full (UHEC + CCQ + calibration-noise-aware QAT)

Run: python3 calibquant_dfv_r1.py --mode all
"""

from __future__ import annotations

import argparse
import json
import math
import random
from typing import Dict, List, Tuple

SEED = 20261230
EPISODES_PER_TASK = 400
STEPS = 30

# Task tolerances (mm-equivalent end-effector error): fine / medium / coarse
TASKS = [(1.2, 0.35, "fine_insert"), (2.0, 0.40, "pick_place"), (3.2, 0.25, "coarse_move")]

# Quantization RMS action error (mm) per module bitwidth.
Q_ERR = {32: 0.03, 8: 0.35, 4: 2.20, 2: 8.00}
# Per-module fp32 latency (ms); scales linearly with bitwidth (memory bandwidth).
LAT_FP32 = {32: 7.0, 8: 2.0, 4: 1.1, 2: 1.0}
SENS = {"graph": 1.0, "flow": 0.7}

# Hand-eye calibration dynamics.
SIGMA0 = 1.5      # initial extrinsic error std per axis (mm equivalent)
DRIFT = 0.12      # random-walk std per axis per control step
BUMP_P = 0.020    # probability of camera bump / re-grasp event per step
BUMP_STD = 4.5    # bump std per axis
R_PASSIVE = 0.80  # passive fiducial measurement noise
R_ACTIVE = 0.40   # active recalibration measurement noise
P_PASSIVE = 0.55  # visibility probability
ACTIVE_THR = 3.5  # variance threshold triggering active recalibration
BASE_LAT = 0.6    # fixed control overhead (ms)
CAL_COST_PASSIVE = 0.25
CAL_COST_ACTIVE = 1.5
OTHER_NOISE = 0.15


def gauss(rng: random.Random, sigma: float) -> float:
    return rng.gauss(0.0, sigma)


def vec_norm(v: List[float]) -> float:
    return math.sqrt(sum(x * x for x in v))


def quant_error(bits_g: int, bits_f: int, qat: bool) -> float:
    q = math.sqrt((SENS["graph"] * Q_ERR[bits_g]) ** 2
                  + (SENS["flow"] * Q_ERR[bits_f]) ** 2)
    return 0.80 * q if qat else q


def allocate_bits(p_var: float) -> Tuple[int, int, float]:
    """Calibration-coupled mixed precision: precision tracks calibration certainty."""
    e_target = max(0.30, 0.9 * math.sqrt(p_var + 0.20))
    share = e_target / math.sqrt(2.0)
    bits_g = next((b for b in (4, 8, 32)
                   if SENS["graph"] * Q_ERR[b] <= share), 32)
    bits_f = next((b for b in (4, 8, 32)
                   if SENS["flow"] * Q_ERR[b] <= share), 32)
    return bits_g, bits_f, LAT_FP32[bits_g] + LAT_FP32[bits_f] + BASE_LAT


def run_config(cfg: Dict, rng: random.Random) -> Dict:
    online = cfg["online"]
    adaptive = cfg["adaptive"]
    qat = cfg["qat"]
    active_refresh = cfg["active_refresh"]
    fixed_bits = cfg.get("fixed_bits", (8, 8))

    n_ep = 0
    n_succ = 0
    errors: List[float] = []
    latencies: List[float] = []
    cal_errs: List[float] = []
    bit_vals: List[float] = []
    bump_n = bump_succ = 0

    for tol, prob, _name in TASKS:
        for _ in range(EPISODES_PER_TASK):
            n_ep += 1
            # true extrinsic error (3 axes) and estimator belief
            e = [gauss(rng, SIGMA0) for _ in range(3)]
            e_hat = [0.0, 0.0, 0.0]
            p_var = SIGMA0 ** 2
            ep_err: List[float] = []
            had_bump = False
            # start with one passive calibration look
            for t in range(STEPS):
                # process: drift + possible bump
                for a in range(3):
                    e[a] += gauss(rng, DRIFT)
                p_var += DRIFT ** 2
                if rng.random() < BUMP_P:
                    had_bump = True
                    for a in range(3):
                        e[a] += gauss(rng, BUMP_STD)
                    if online:
                        p_var += BUMP_STD ** 2

                cal_cost = 0.0
                measured = False
                # passive fiducial observation
                if online and rng.random() < P_PASSIVE:
                    measured = True
                    cal_cost += CAL_COST_PASSIVE
                    k = p_var / (p_var + R_PASSIVE ** 2)
                    for a in range(3):
                        z = e[a] + gauss(rng, R_PASSIVE)
                        e_hat[a] += k * (z - e_hat[a])
                    p_var *= (1.0 - k)
                # active recalibration if belief is too uncertain
                if online and active_refresh and (not measured) and p_var > ACTIVE_THR:
                    cal_cost += CAL_COST_ACTIVE
                    k = p_var / (p_var + R_ACTIVE ** 2)
                    for a in range(3):
                        z = e[a] + gauss(rng, R_ACTIVE)
                        e_hat[a] += k * (z - e_hat[a])
                    p_var *= (1.0 - k)

                # quantization bit allocation
                if adaptive:
                    p_for_alloc = p_var if online else (SIGMA0 ** 2 * 0.5)
                    bg, bf, qlat = allocate_bits(p_for_alloc)
                else:
                    bg, bf = fixed_bits
                    qlat = LAT_FP32[bg] + LAT_FP32[bf] + BASE_LAT

                cal_res = vec_norm([e[a] - e_hat[a] for a in range(3)])
                qerr = quant_error(bg, bf, qat)
                err = math.sqrt(cal_res ** 2 + qerr ** 2 + OTHER_NOISE ** 2)
                ep_err.append(err)
                cal_errs.append(cal_res)
                latencies.append(qlat + cal_cost)
                bit_vals.append(0.5 * (bg + bf))

            ep_err_sorted = sorted(ep_err)
            p90 = ep_err_sorted[int(0.9 * (len(ep_err_sorted) - 1))]
            ok = p90 < tol
            n_succ += int(ok)
            errors.append(sum(ep_err) / len(ep_err))
            if had_bump:
                bump_n += 1
                bump_succ += int(ok)

    errors_sorted = sorted(errors)
    lat_sorted = sorted(latencies)
    return {
        "success": n_succ / n_ep,
        "mean_err": sum(errors) / len(errors),
        "p95_ep_err": errors_sorted[int(0.95 * (len(errors_sorted) - 1))],
        "mean_lat_ms": sum(latencies) / len(latencies),
        "p95_lat_ms": lat_sorted[int(0.95 * (len(lat_sorted) - 1))],
        "cal_rmse": sum(cal_errs) / len(cal_errs),
        "avg_bits": sum(bit_vals) / len(bit_vals),
        "bump_succ": bump_succ / bump_n if bump_n else 1.0,
        "bump_episodes": bump_n,
        "episodes": n_ep,
    }


CONFIGS = [
    ("DFV-R (fp32 + static calib)", dict(online=False, adaptive=False, qat=False, active_refresh=False, fixed_bits=(32, 32))),
    ("Static calib + int8 PTQ", dict(online=False, adaptive=False, qat=False, active_refresh=False, fixed_bits=(8, 8))),
    ("Online UHEC + fp32", dict(online=True, adaptive=False, qat=False, active_refresh=False, fixed_bits=(32, 32))),
    ("Online UHEC + int8 uniform", dict(online=True, adaptive=False, qat=False, active_refresh=False, fixed_bits=(8, 8))),
    ("CQ w/o UHEC (adaptive quant, static)", dict(online=False, adaptive=True, qat=True, active_refresh=False)),
    ("CQ w/o active refresh", dict(online=True, adaptive=True, qat=True, active_refresh=False)),
    ("CQ w/o Calib-QAT", dict(online=True, adaptive=True, qat=False, active_refresh=True)),
    ("CQ-DFV Full", dict(online=True, adaptive=True, qat=True, active_refresh=True)),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval"])
    args = ap.parse_args()
    rng = random.Random(SEED)
    rows = {}
    for name, cfg in CONFIGS:
        rows[name] = run_config(cfg, rng)
    header = f"{'Config':38s} | {'Succ':>6s} | {'Err(mm)':>7s} | {'P95Err':>6s} | {'Lat(ms)':>7s} | {'P95Lat':>6s} | {'CalRMSE':>7s} | {'Bits':>5s} | {'BumpSucc':>8s}"
    print(header)
    print("-" * len(header))
    for name, r in rows.items():
        print(f"{name:38s} | {r['success']:6.3f} | {r['mean_err']:7.3f} | {r['p95_ep_err']:6.3f} | "
              f"{r['mean_lat_ms']:7.2f} | {r['p95_lat_ms']:6.2f} | {r['cal_rmse']:7.3f} | "
              f"{r['avg_bits']:5.1f} | {r['bump_succ']:8.3f}")
    with open("calibquant_dfv_r1_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
