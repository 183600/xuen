#!/usr/bin/env python3
"""DUAL×QUANT toy checks (round: 双臂协作 / 模型量化).

NOT benchmark evidence. Two isolated mechanism checks:

A. Bimanual differential-mode statistics on the cached official action rows
   (G1_Dex1_<Task>, action.*_ee_pose_gripper_base). Quantifies how "coupled"
   the two hands actually are: locked-phase fraction and the ratio of
   differential-motion energy to common-mode energy. Grounds the claim that
   coupling is task/phase dependent, not a universal rigid constraint.

B. Precision-zoning: take REAL relative poses in their locked phases, add
   uniform pose quantization noise at bit depth b, and measure the SNR of the
   per-frame differential displacement. Shows why a difference of two nearly
   equal poses must stay in high precision even if the policy backbone is
   quantized.

C. Quantization-robust conformal: clean-calibrated quantile deployed on a
   perturbed score. Measures the coverage gap and shows the epsilon-inflated
   (QR-conformal) repair, including a group-conditional counterexample where
   marginal coverage hides a group violation.

Stdlib + numpy only, seeded, ~2s.
"""
import glob
import json
import os
from collections import defaultdict

import numpy as np

rng = np.random.default_rng(20261214)
HERE = os.path.dirname(os.path.abspath(__file__))


def load_ee():
    bytask = defaultdict(list)
    for f in glob.glob(os.path.join(HERE, "duo_rows_cache", "*.json")):
        task = os.path.basename(f).rsplit("_", 1)[0]
        try:
            d = json.load(open(f))
        except Exception:
            continue
        rows = d.get("rows", []) if isinstance(d, dict) else d
        for it in rows:
            r = it.get("row", it)
            if "action.left_ee_pose_gripper_base" in r:
                bytask[task].append(r)
    out = {}
    for task, rows in bytask.items():
        rows.sort(key=lambda r: (r["episode_index"], r["index"]))
        L = np.array([np.asarray(r["action.left_ee_pose_gripper_base"], float)[:3] for r in rows])
        R = np.array([np.asarray(r["action.right_ee_pose_gripper_base"], float)[:3] for r in rows])
        ep = np.array([r["episode_index"] for r in rows])
        out[task] = (L, R, ep)
    return out


def part_A(data, locked_mm=3.0):
    rows = []
    for task, (L, R, ep) in sorted(data.items()):
        rel = L - R
        same = np.diff(ep) == 0
        drel = np.linalg.norm(np.diff(rel, axis=0), axis=1)[same]
        com = 0.5 * (L + R)
        dcom = np.linalg.norm(np.diff(com, axis=0), axis=1)[same]
        locked = float(np.mean(drel < locked_mm / 1000.0)) if len(drel) else 0.0
        rows.append({
            "task": task, "n": int(len(L)),
            "interhand_med_m": float(np.median(np.linalg.norm(rel, axis=1))),
            "relpos_sd_m": float(np.mean([np.std(rel[ep == e], axis=0).mean()
                                          for e in np.unique(ep) if (ep == e).sum() > 5])),
            "locked_frac": locked,
            "diff_over_common": float(np.mean(drel) / (np.mean(dcom) + 1e-9)),
        })
    return rows


def part_B(data, bits=(8, 10, 12, 14, 16, 20), span_m=2.0, n_mc=200):
    tasks = ["Unlock", "FoldTowel", "FruitCollection"]  # hi/mid/lo coupling
    out = {}
    for task in tasks:
        if task not in data:
            continue
        L, R, ep = data[task]
        rel = L - R
        same = np.diff(ep) == 0
        d = np.linalg.norm(np.diff(rel, axis=0), axis=1)
        locked = same & (d < 0.003)
        # true per-axis differential displacement in locked phases
        dr = np.diff(rel, axis=0)[locked]
        true_rms = float(np.sqrt(np.mean(dr ** 2))) if len(dr) else 0.0
        res = {}
        for b in bits:
            dq = span_m / (2 ** b)
            # pose noise uniform +-dq/2 on each of 4 coordinates entering a diff
            var_delta = 4 * dq ** 2 / 12.0
            err_rms = float(np.sqrt(var_delta))
            res[str(b)] = {
                "quant_step_mm": dq * 1000,
                "diff_err_rms_m": err_rms,
                "true_diff_rms_m": true_rms,
                "snr": true_rms / err_rms if err_rms else float("inf"),
            }
        out[task] = res
    return out


def part_C(n=4000, alpha=0.1, eps_list=(0.0, 0.2, 0.5, 1.0), groups=("g0", "g1")):
    # nonconformity score ~ |harm residual|, mildly heavy-tailed
    s_cal = rng.lognormal(mean=-0.2, sigma=0.5, size=n)
    q = float(np.quantile(s_cal, 1 - alpha))
    # quantized deployment: score perturbation bounded by eps (symmetric),
    # plus a group-specific bias (quantization is data-dependent)
    out = {"q_hat_clean": q, "alpha": alpha, "runs": []}
    for eps in eps_list:
        s_new = rng.lognormal(mean=-0.15, sigma=0.55, size=n)  # quantized dist
        xi = rng.uniform(-eps, eps, size=n)
        s_q = s_new + xi
        cov = float(np.mean(s_q <= q))
        cov_qr = float(np.mean(s_q <= q + eps))
        out["runs"].append({"eps": eps, "coverage": cov, "coverage_QR": cov_qr})
    # group-conditional trap: g1 shifted up by bias > eps
    bias = {"g0": 0.0, "g1": 0.6}
    s_new = rng.lognormal(mean=-0.15, sigma=0.55, size=n)
    gid = rng.integers(0, 2, size=n)
    s_q = s_new + np.array([bias[groups[g]] for g in gid])
    out["group_trap"] = {
        "marginal_cov": float(np.mean(s_q <= q)),
        "g0_cov": float(np.mean(s_q[gid == 0] <= q)),
        "g1_cov": float(np.mean(s_q[gid == 1] <= q)),
        "target": 1 - alpha,
    }
    return out


def main():
    data = load_ee()
    A = part_A(data)
    B = part_B(data)
    C = part_C()
    print("== A. bimanual differential statistics (real cached actions) ==")
    for r in sorted(A, key=lambda x: -x["locked_frac"]):
        print(f"  {r['task']:22s} N={r['n']:5d} interhand={r['interhand_med_m']:.3f}m "
              f"relsd={r['relpos_sd_m']:.3f} locked={r['locked_frac']*100:5.1f}% "
              f"diff/com={r['diff_over_common']:.2f}")
    print("== B. differential SNR vs pose bit depth ==")
    for task, res in B.items():
        s = " | ".join(f"{b}b:{v['snr']:.2f}" for b, v in res.items())
        base = next(iter(res.values()))
        print(f"  {task:16s} true_d={base['true_diff_rms_m']*1000:.2f}mm  {s}")
    print("== C. quantization-robust conformal ==")
    print(f"  q_hat(clean, 1-a={1-C['alpha']:.2f}) = {C['q_hat_clean']:.3f}")
    for r in C["runs"]:
        print(f"  eps={r['eps']:.2f}  naive_cov={r['coverage']:.3f}  QR_cov={r['coverage_QR']:.3f}")
    g = C["group_trap"]
    print(f"  group trap: marginal={g['marginal_cov']:.3f} "
          f"g0={g['g0_cov']:.3f} g1={g['g1_cov']:.3f} (target {g['target']:.2f})")
    with open(os.path.join(HERE, "dual_quant_results.json"), "w") as f:
        json.dump({"A": A, "B": B, "C": C}, f, indent=2)


if __name__ == "__main__":
    main()
