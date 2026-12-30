#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round-4 (v1.5) battery-management / torque-sensing self-check.

Inputs:
  - unibot_leaderboard_2026-12-30.json (8 models x 32 tasks, avg durations)
Outputs:
  - /tmp/opencode/round4_bms_torque.out

All robot constants are quoted from public sources (see research.md D):
  G1 pack: 46.8 V rated, 54.6 V charge limit, 39 V over-discharge cutoff,
           9000 mAh / 421.2 Wh, ~2 h runtime; charger 54.6 V 5.5 A 300.3 W.
  G1 BMS topic rt/lf/bmsstate ~1 Hz (soc, soh, current, bmsvoltage, cell_vol,
           temperature, cycle); rt/lowstate motor_state ~500 Hz (q, dq, ddq,
           tau_est, temperature[2], vol).
  Official deployment observation catalog has 43 state dims and no torque,
  current, BMS, or tactile field; public 32-dataset schema has no effort/
  torque/current/BMS field.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path("/tmp/opencode/round4_bms_torque.out")

V_RATED = 46.8
V_CHARGE = 54.6
V_CUTOFF = 39.0
PACK_WH = 421.2
PACK_RUNTIME_H = 2.0
CHARGER_W = 300.3
CHARGER_H = 1.5
BMS_HZ = 1.0
LOWSTATE_HZ = 500.0


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    i = min(len(xs) - 1, max(0, int(math.ceil(p * len(xs))) - 1))
    return xs[i]


def main():
    d = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    models = d["models"]
    n_tasks = len(d["tasks"])
    n_runs = 10  # official nominal 10 runs/task
    lines = []
    lines.append("=== G1 battery / evaluation-session envelope ===")
    avg_runtime = PACK_WH / PACK_RUNTIME_H
    lines.append(f"mean_pack_power_at_rated_runtime={avg_runtime:.1f} W")
    lines.append(f"voltage_headroom_loss_vs_rated_at_cutoff={(1 - V_CUTOFF / V_RATED) * 100:.1f}%")
    lines.append(f"voltage_headroom_loss_vs_charged_at_cutoff={(1 - V_CUTOFF / V_CHARGE) * 100:.1f}%")
    lines.append(f"BMS_samples_per_44s_run={44.38 * BMS_HZ:.1f}; lowstate_samples_per_44s_run={44.38 * LOWSTATE_HZ:.0f}")
    lines.append(f"BMS_interval_ms={1000 / BMS_HZ:.0f}; lowstate_interval_ms={1000 / LOWSTATE_HZ:.2f}")
    lines.append("")
    lines.append("=== Official 32 tasks x 10 runs duration budget (per model, no reset overhead) ===")
    for m in models:
        durs = [t["avg_duration_sec"] for t in m["task_metrics"]]
        total_s = sum(durs) * n_runs
        total_h = total_s / 3600.0
        runs_per_pack = (PACK_RUNTIME_H * 3600.0) / (sum(durs) / n_tasks)
        lines.append(
            f"{m['model_name']:16s} mean_task={sum(durs)/n_tasks:5.2f}s "
            f"total_320run={total_h:5.2f}h packs_needed={total_h/PACK_RUNTIME_H:.2f} "
            f"runs_per_2h_pack~{runs_per_pack:5.0f} "
            f"energy_320run_kWh={total_h*avg_runtime/1000:.2f} "
            f"mean_energy_per_run_kJ={avg_runtime*(sum(durs)/n_tasks)/1000:.2f}"
        )
    all_task_durs = [t["avg_duration_sec"] for m in models for t in m["task_metrics"]]
    lines.append("")
    lines.append(
        f"ALL_256_units_duration: mean={sum(all_task_durs)/len(all_task_durs):.2f}s "
        f"p50={q(all_task_durs,0.5):.2f}s p90={q(all_task_durs,0.9):.2f}s "
        f"max={max(all_task_durs):.2f}s"
    )
    lines.append(
        f"320-run task time at all-model mean: "
        f"{n_tasks*n_runs*sum(all_task_durs)/len(all_task_durs)/3600:.2f}h"
    )
    total_h = n_tasks * n_runs * sum(all_task_durs) / len(all_task_durs) / 3600.0
    lines.append(f"recharge_time_1.5h; total_task_time={total_h:.2f}h; "
                 f"one_pack_total_only_if_N=1 ({'yes' if total_h > PACK_RUNTIME_H else 'no'} swap needed)")
    lines.append("per-robot task time if N robots run in parallel (no reset overhead):")
    for n_robots in (1, 2, 3, 4, 8):
        per = total_h / n_robots
        lines.append(f"  N={n_robots}: per_robot={per:.2f}h "
                     f"packs_per_robot={per/PACK_RUNTIME_H:.2f} "
                     f"swap_needed={'yes' if per > PACK_RUNTIME_H else 'no'}")
    lines.append("")
    lines.append("=== Torque / contact sensing observability scale ===")
    # CoPRE G1 numbers (arXiv:2609.27381)
    lines.append("CoPRE G1: recall=82.2% (95% CI 72.6-91.1%), F90=5.5N, FA_task=1.37%, FA_broad=0.86%")
    lines.append("CoPRE baselines G1: neural recall=16.3%, dynamics recall=42.2%")
    # Minimalist compliance (RSS 2026 p123): G1 deploy <5h without motor sysID, 20min/motor model sysID
    lines.append("Minimalist Compliance Control: G1 deploy within 5h without motor sysID; sysID <20min/motor model")
    # power model G1 arm (arXiv:2606.15915 / 2606.15918)
    lines.append("G1 arm power model: R2=0.933 RMSE=1.07W (897 trajectories), unseen-speed R2=0.965")
    lines.append("G1 arm hardware (n=30): energy=71.5+/-48.3J, mean power=131.5+/-18.1W, max|tau|=15.2+/-3.1 Nm")
    # PACE (LRA 2026)
    lines.append("PACE (Kinova): baseline bursts >200W; budget compliance 100% vs 0%; 2.3x runtime")
    # torque / voltage coupling simple sensitivity
    lines.append("")
    lines.append("=== simple voltage-torque/speed sensitivity (ideal PMSM envelope, no claim of G1 calibration) ===")
    for v in (V_CHARGE, V_RATED, 42.0, V_CUTOFF):
        lines.append(f"V={v:.1f}V: V/V_rated={v/V_RATED:.3f} V/V_charge={v/V_CHARGE:.3f}")
    lines.append("")
    lines.append("=== key structural facts ===")
    lines.append("official deployment state dims=43 = left_arm7+right_arm7+left_ee6+right_ee6+left_gripper1+right_gripper1+lower_body15")
    lines.append("official obs keys with torque/current/BMS/tactile=0")
    lines.append("public 32-task HF dataset features with torque/effort/current/BMS/tactile=0")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
