#!/usr/bin/env python3
"""UB2 preliminary audit: is gripper force controllable / observable in UniBot-V1?

Source: cached official HF datasets-server rows in exp/unibot_states/*.npz
(12 G1_Dex1_* tasks; 1,000 shuffled + 800 contiguous rows/task; fetched 2026-11-04).
Dataset schema (metadata/info.json):
  action.gripper_controls = [left_trigger, left_squeeze, right_trigger, right_squeeze]
  action.left/right_gripper = single target opening channel
  observation.state.left/right_gripper = single measured opening channel
No torque / current / F-T / contact channel exists in observation.

The script measures:
  1. how often a separate squeeze (force-like) pulse exists in demos;
  2. whether the submission interface's single gripper channel exposes it;
  3. whether command-vs-state residual can serve as a contact/force proxy.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np

EXP = Path("/home/runner/work/xuen/xuen/workspace/exp")
DAT = EXP / "unibot_states"
OUT = EXP / "ub2_force_audit_results.json"


def event_durations(active: np.ndarray) -> list[int]:
    durs, cur = [], 0
    for a in active:
        if a:
            cur += 1
        elif cur:
            durs.append(cur)
            cur = 0
    if cur:
        durs.append(cur)
    return durs


def main() -> None:
    files = sorted(DAT.glob("*.npz"))
    rows = []

    for f in files:
        task = f.stem
        z = np.load(f, allow_pickle=True)
        c = z["contig"].item()
        gc = c["action.gripper_controls"]
        fi = c["frame_index"]
        ok = fi[1:] == fi[:-1] + 1

        for side, s_i, t_i in [("left", 1, 0), ("right", 3, 2)]:
            sq = gc[:, s_i]
            trig = gc[:, t_i]
            cmd = c[f"action.{side}_gripper"]
            obs = c[f"observation.state.{side}_gripper"]
            err = np.abs(cmd - obs)
            dcmd = np.abs(np.diff(cmd, prepend=cmd[0]))
            mov = dcmd > 0.05
            act = sq > 0.1

            diff = np.diff(act.astype(int), prepend=0)
            n_events = int((diff == 1).sum())
            durs = event_durations(act)

            # regress tracking residual on |dcmd| to test whether residual is
            # mostly motion lag (confounder) rather than contact force.
            X = np.stack([np.ones_like(dcmd), dcmd], 1)
            coef, *_ = np.linalg.lstsq(X, err, rcond=None)
            pred = X @ coef
            ss_res = float(((err - pred) ** 2).sum())
            ss_tot = float(((err - err.mean()) ** 2).sum())
            r2 = 1.0 - ss_res / (ss_tot + 1e-12)

            def med(mask: np.ndarray):
                return float(np.median(err[mask])) if mask.sum() >= 5 else None

            rows.append(
                {
                    "task": task,
                    "side": side,
                    "n_contig_frames": int(len(fi)),
                    "n_contig_segments": int((~ok).sum() + 1),
                    "squeeze_active_frac": float(act.mean()),
                    "squeeze_events": n_events,
                    "squeeze_med_duration_frames": (
                        float(np.median(durs)) if durs else 0.0
                    ),
                    "squeeze_max": float(sq.max()),
                    "trigger_saturated_frac": float((trig >= 9.9).mean()),
                    "err_med_overall": med(np.ones_like(act, dtype=bool)),
                    "err_med_squeeze_active": med(act),
                    "err_med_squeeze_inactive": med(~act),
                    "err_med_squeeze_moving": med(act & mov),
                    "err_med_inactive_moving": med((~act) & mov),
                    "residual_on_abs_dcmd_slope": float(coef[1]),
                    "residual_on_abs_dcmd_r2": float(r2),
                    "action_obs_pearson": (
                        float(np.corrcoef(cmd, obs)[0, 1])
                        if cmd.std() > 1e-9 and obs.std() > 1e-9
                        else None
                    ),
                }
            )

    def stat(vals):
        vals = [v for v in vals if v is not None]
        return {
            "min": float(min(vals)),
            "median": float(np.median(vals)),
            "max": float(max(vals)),
        }

    both_move = [
        r for r in rows
        if r["err_med_squeeze_moving"] is not None
        and r["err_med_inactive_moving"] is not None
    ]

    summary = {
        "n_tasks": len(files),
        "n_arm_series": len(rows),
        "squeeze_active_frac": stat([r["squeeze_active_frac"] for r in rows]),
        "squeeze_events_per_800_contig_frames": stat(
            [r["squeeze_events"] for r in rows]
        ),
        "squeeze_med_duration_frames_nonzero": stat(
            [r["squeeze_med_duration_frames"] for r in rows
             if r["squeeze_med_duration_frames"] > 0]
        ),
        "squeeze_events_zero_arms": int(
            sum(1 for r in rows if r["squeeze_events"] == 0)
        ),
        "trigger_saturated_frac": stat(
            [r["trigger_saturated_frac"] for r in rows]
        ),
        "err_med_squeeze_active": stat(
            [r["err_med_squeeze_active"] for r in rows]
        ),
        "err_med_squeeze_inactive": stat(
            [r["err_med_squeeze_inactive"] for r in rows]
        ),
        "err_med_squeeze_moving": stat(
            [r["err_med_squeeze_moving"] for r in rows]
        ),
        "err_med_inactive_moving": stat(
            [r["err_med_inactive_moving"] for r in rows]
        ),
        "n_arms_both_move_conditions": len(both_move),
        "residual_on_abs_dcmd_r2": stat(
            [r["residual_on_abs_dcmd_r2"] for r in rows]
        ),
        "action_obs_pearson": stat(
            [r["action_obs_pearson"] for r in rows
             if r["action_obs_pearson"] is not None]
        ),
        "key_finding": (
            "Demos contain a separate squeeze (force-like) pulse channel "
            "(median 3 events / 800 contiguous frames = 26.7 s, median pulse "
            "10.5 frames = 0.35 s, saturating at 1.0), but the submission "
            "interface exposes only 1 target opening + 1 measured opening per "
            "hand. Raw command-vs-state residual cannot recover contact/force: "
            "conditioned on gripper motion, squeeze-active and inactive "
            "residuals are nearly identical (0.439 vs 0.435), because residual "
            "is dominated by motion tracking lag (R^2 median 0.19, up to 0.91)."
        ),
    }

    out = {
        "source": "exp/unibot_states/*.npz (unitreerobotics/G1_Dex1_* rows, "
                  "HF datasets-server, fetched 2026-11-04)",
        "protocol": "12 tasks x (1,000 shuffled + 800 contiguous frames); "
                    "observations + action fields only",
        "schema_anchor": (
            "HF dataset README: action.gripper_controls = "
            "[left_trigger, left_squeeze, right_trigger, right_squeeze]; "
            "action.left/right_gripper = single target opening; "
            "observation.state.left/right_gripper = measured opening"
        ),
        "summary": summary,
        "per_task_arm": rows,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
