#!/usr/bin/env python3
"""U22 cloud-edge split + ablation study.

Two clearly separated pieces:
  [real]  exp/unibot_states/G1_Dex1_*.npz (12 tasks x {random,contig}) ->
          per-arm open-loop EEF error at horizon K for two "edge fillers"
          (hold vs linear extrapolation), plus success at tolerances tau.
  [toy]   an episode-level composition that adds an RGB-only geometry floor
          and a cloud latency floor, then reports a full-minus-one ablation.

Every number is either measured on the local state subset or an explicit
assumption printed into the JSON.  NOT UniBot benchmark results.

Run:
  cd workspace && PYTHONPATH=.pylibs python3 exp/u22_ce_ablation.py
"""
import glob
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "u22_ce_ablation_results.json")
HORIZONS = [1, 2, 3, 4, 5, 8, 10, 15, 20, 30, 45, 60]
TAUS_MM = [2, 3, 5, 10, 20]          # insertion / alignment tolerances
SIGMA_G_GEO_MM = 3.0                 # [assumption] RGB+geometry target std
SIGMA_G_NOGEO_MM = 15.0             # [assumption] RGB-only target std
FPS = 30.0
RNG = np.random.default_rng(20261214)


def _load_arms():
    arms = []
    for path in sorted(glob.glob(os.path.join(HERE, "unibot_states", "G1_Dex1_*.npz"))):
        task = os.path.basename(path)[len("G1_Dex1_"):-4]
        z = np.load(path, allow_pickle=True)
        for split in z.files:
            d = z[split].item()
            for side, key in [("L", "action.left_ee_pose_gripper_base"),
                              ("R", "action.right_ee_pose_gripper_base")]:
                A = np.asarray(d.get(key, []), dtype=float)
                if len(A) < 90:
                    continue
                arms.append(dict(task=task, split=split, side=side,
                                 A=A[:, :3]))  # translation only (m)
    return arms


def _errors(arms):
    """Per-sample open-loop translation error curves for hold / linear."""
    hold = {k: [] for k in HORIZONS}
    lin = {k: [] for k in HORIZONS}
    for arm in arms:
        A = arm["A"]
        n = len(A)
        for k in HORIZONS:
            if n <= k + 2:
                continue
            true = A[k:]
            hold[k].append(np.linalg.norm(A[:-k] - true, axis=1))
            if k == 1:
                pred = A[:-1]
            else:
                pred = A[:-k] + k * (A[1:-k + 1] - A[:-k])
            lin[k].append(np.linalg.norm(pred - true, axis=1))
    return ({k: np.concatenate(v) for k, v in hold.items() if v},
            {k: np.concatenate(v) for k, v in lin.items() if v})


def _p_below(err_m, tau_m, sigma_g_m):
    """P(||drift|| + ||geometry error|| < tau), geometry ~ Rayleigh(sigma_g)."""
    if err_m.size == 0:
        return float("nan")
    if sigma_g_m <= 0:
        return float(np.mean(err_m < tau_m))
    # 16 antithetic-free samples per error sample is plenty for a mean
    dg = RNG.rayleigh(sigma_g_m, size=(err_m.size, 16))
    return float(np.mean(err_m[:, None] + dg < tau_m))


def _table(curves, label):
    hold, lin = curves
    rows = []
    for k in HORIZONS:
        if k not in hold:
            continue
        h, l = hold[k], lin[k]
        row = dict(K=k, t_s=round(k / FPS, 3),
                   hold_med_mm=round(float(np.median(h)) * 1e3, 2),
                   hold_p90_mm=round(float(np.percentile(h, 90)) * 1e3, 2),
                   lin_med_mm=round(float(np.median(l)) * 1e3, 2),
                   lin_p90_mm=round(float(np.percentile(l, 90)) * 1e3, 2))
        for tau in TAUS_MM:
            row[f"hold_succ@{tau}"] = round(_p_below(h, tau * 1e-3, SIGMA_G_GEO_MM * 1e-3), 3)
            row[f"lin_succ@{tau}"] = round(_p_below(l, tau * 1e-3, SIGMA_G_GEO_MM * 1e-3), 3)
        rows.append(row)
    return dict(label=label, rows=rows)


def _decorr(curves):
    """Lag where the median linear-hold advantage flips sign (effective horizon)."""
    hold, lin = curves
    cross = None
    prev = None
    for k in HORIZONS:
        if k not in hold:
            continue
        adv = float(np.median(lin[k]) - np.median(hold[k]))
        if prev is not None and prev < 0 <= adv and cross is None:
            cross = k
        prev = adv
    return dict(flip_lag_frames=cross,
                flip_lag_s=round(cross / FPS, 3) if cross else None)


def _ablation(curves):
    """Full-minus-one at a mm-level alignment step. [toy] composition."""
    hold, lin = curves
    # effective horizon adds cloud latency (obs age) before the chunk starts
    def horizon(k, latency_s):
        return min(HORIZONS, key=lambda x: abs(x - (k + latency_s * FPS)))

    variants = {
        # name: (K_frames, filler, sigma_g_mm, latency_s)
        "full_cloudedge_geo":        (4, "lin", SIGMA_G_GEO_MM, 0.10),
        "A1_no_geometry":            (4, "lin", SIGMA_G_NOGEO_MM, 0.10),
        "A2_no_edge_extrapolation":  (4, "hold", SIGMA_G_GEO_MM, 0.10),
        "A3_cloud_only_chunk60":     (60, "hold", SIGMA_G_GEO_MM, 0.10),
        "A4_cloud_latency_3s":       (4, "lin", SIGMA_G_GEO_MM, 3.00),
        "A5_cloud_only_chunk16":     (16, "hold", SIGMA_G_GEO_MM, 0.10),
    }
    out = {}
    for name, (k, filler, sg, lat) in variants.items():
        kh = horizon(k, lat)
        err = lin[kh] if filler == "lin" else hold[kh]
        row = dict(K=k, effective_horizon_K=kh, filler=filler,
                   sigma_g_mm=sg, cloud_latency_s=lat)
        for tau in TAUS_MM:
            row[f"succ@{tau}"] = round(_p_below(err, tau * 1e-3, sg * 1e-3), 3)
        out[name] = row
    # paired marginal contributions relative to the full system (at tau=5mm)
    base = out["full_cloudedge_geo"]["succ@5"]
    for name, row in out.items():
        row["delta_vs_full@5"] = round(row["succ@5"] - base, 3)
    return out


def main():
    arms = _load_arms()
    curves = _errors(arms)
    hold, lin = curves
    n_frames = int(sum(len(a["A"]) for a in arms))
    result = dict(
        source="exp/unibot_states/G1_Dex1_*.npz (local subset, 12 tasks)",
        units="EEF translation assumed metres, 30 fps",
        n_arms=len(arms),
        n_frames=n_frames,
        assumptions=dict(
            sigma_g_geo_mm=SIGMA_G_GEO_MM,
            sigma_g_nogeo_mm=SIGMA_G_NOGEO_MM,
            taus_mm=TAUS_MM,
            note="geometry floor and cloud latency are assumptions, not measured",
        ),
        real_hold_vs_linear=_table(curves, "open-loop EEF error, hold vs linear"),
        effective_horizon=_decorr(curves),
        ablation=_ablation(curves),
        disclaimer="Real state subset + toy composition; not UniBot results.",
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
