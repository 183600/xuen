#!/usr/bin/env python3
"""U43 E-P4: whole-body pivot / torso-frame calibration probe.

Fetches the first-rows (and two later offset windows) of all 32 G1_Dex1_*
datasets from the HuggingFace datasets-server and verifies the structural
claims that ground C21 PivotCal / C22 TorsoCal / C23 SchemaCal:

  1. observation.state.lower_body[15] == left_leg[6] ++ right_leg[6] ++ waist[3]
  2. action.pivot[7] encodes base_command[4]:
       pivot[0:3] == base_command[0:3], pivot[6] == base_command[3]
  3. base-frame <-> torso-frame EE poses are an exact rigid transform given by
     observation.state.state_torso under R = Rz(y) Ry(p) Rx(r)
  4. state_torso rpy is a (near-identity, signed-permuted) function of the
     waist joints: torso_rpy ~= [waist[1], waist[2], waist[0]]
  5. base_command is static (velocity 0) in the sampled windows; dynamic
     pivot torso targets are rare (OrganizeTools only in this sample)
  6. sensitivity: a waist zero-offset delta shifts the reconstructed
     torso-frame EE by ~delta * lever_arm
"""

from __future__ import annotations

import json
import math
import os
import statistics
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "/home/runner/work/xuen/xuen/workspace/exp"
OUT = f"{BASE}/u43_wholebody_calib_probe_results.json"
DS = "https://datasets-server.huggingface.co"
TASKS = [
    "HangCup", "ArrangePlates", "ArrangeTestTubes", "ZipUp", "ColorArrangement",
    "Unlock", "DisconnectEthernet", "ConveyorSorting", "FruitCollection",
    "FoldTowel", "OrganizeBookshelf", "FruitSorting", "SpellRobot",
    "OrganizePencilCase", "OrganizeStationery", "StackBowls", "StoreCups",
    "OrganizeTools", "PackDoll", "PackBag", "PackPhone", "StoreEarphones",
    "StorePaddle", "PaperCupStacking", "PickOutBatteries", "ToolboxStorage",
    "PlugCharger", "SyringeWaterTransfer", "PlugInEthernet", "PlacePhotoFrame",
    "RemovePinnedNote", "PourOutMedicine",
]


def fetch_json(url: str, tries: int = 2):
    last = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last = exc
    return {"error": repr(last)}


def first_rows(task: str):
    return fetch_json(f"{DS}/first-rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train")


def rows_window(task: str, offset: int, length: int = 20):
    return fetch_json(
        f"{DS}/rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train&offset={offset}&length={length}"
    )


def rpy_to_R(r, p, y):
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cy, sy = math.cos(y), math.sin(y)
    return [
        [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
        [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
        [-sp, cp * sr, cp * cr],
    ]


def matT_R(R):
    return [[R[j][i] for j in range(3)] for i in range(3)]


def matvec(R, v):
    return [sum(R[i][j] * v[j] for j in range(3)) for i in range(3)]


def solve_ls(A, b):
    n = len(A[0])
    M = [[0.0] * (n + 1) for _ in range(n)]
    for row, y in zip(A, b):
        for i in range(n):
            for j in range(n):
                M[i][j] += row[i] * row[j]
            M[i][n] += row[i] * y
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        if abs(M[i][i]) < 1e-12:
            continue
        for j in range(i + 1, n):
            f = M[j][i] / M[i][i]
            for k in range(i, n + 1):
                M[j][k] -= f * M[i][k]
    x = [0.0] * n
    for i in reversed(range(n)):
        s = M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))
        x[i] = s / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0
    return x


def row_list(payload):
    return [r["row"] for r in payload.get("rows", [])]


def main():
    with ThreadPoolExecutor(max_workers=12) as ex:
        first_payloads = list(ex.map(first_rows, TASKS))
        windows = list(ex.map(lambda t: [rows_window(t, 600), rows_window(t, 1100)], TASKS))

    all_rows = []
    per_task = {}
    for task, payload in zip(TASKS, first_payloads):
        rows = row_list(payload)
        if not rows:
            per_task[task] = {"error": payload.get("error", "no rows")}
            continue
        per_task[task] = {"rows": len(rows)}
        all_rows.extend((task, r) for r in rows)

    n = len(all_rows)
    n_tasks_ok = sum(1 for t in TASKS if "rows" in per_task[t])

    # 1. lower_body decomposition
    concat_ok = 0
    for _, r in all_rows:
        lb = r["observation.state.lower_body"]
        cat = (
            r["observation.state.left_leg"]
            + r["observation.state.right_leg"]
            + r["observation.state.waist_state_joint"]
        )
        if max(abs(a - b) for a, b in zip(lb, cat)) < 1e-6:
            concat_ok += 1

    # 2. pivot encodes base_command
    pivot_v03_ok = pivot_v6_ok = 0
    for _, r in all_rows:
        p, b = r["action.pivot"], r["action.base_command"]
        if all(abs(p[k] - b[k]) < 1e-6 for k in range(3)):
            pivot_v03_ok += 1
        if abs(p[6] - b[3]) < 1e-6:
            pivot_v6_ok += 1

    # 3. rigid transform base <- torso
    rigid_errs = []
    for _, r in all_rows:
        st = r["observation.state.state_torso"]
        t, R = st[:3], rpy_to_R(st[3], st[4], st[5])
        for side in ("left", "right"):
            pb = r[f"observation.state.{side}_ee_pose_gripper_base"][:3]
            pt = r[f"observation.state.{side}_ee_pose_gripper_torso"][:3]
            pred = [t[i] + sum(R[i][j] * pt[j] for j in range(3)) for i in range(3)]
            rigid_errs.append(max(abs(pred[i] - pb[i]) for i in range(3)))

    # 4. torso rpy vs waist permutation + affine fit
    perm_res = []
    for _, r in all_rows:
        st = r["observation.state.state_torso"]
        w = r["observation.state.waist_state_joint"]
        cand = [w[1], w[2], w[0]]
        perm_res.extend(abs(st[3 + k] - cand[k]) for k in range(3))
    A = [
        [
            r["observation.state.waist_state_joint"][0],
            r["observation.state.waist_state_joint"][1],
            r["observation.state.waist_state_joint"][2],
            1.0,
        ]
        for _, r in all_rows
    ]
    affine_fit = {}
    affine_max = 0.0
    for k in range(3):
        b = [r["observation.state.state_torso"][3 + k] for _, r in all_rows]
        coef = solve_ls(A, b)
        err = max(
            abs(sum(c * x for c, x in zip(coef, a)) - y) for a, y in zip(A, b)
        )
        affine_fit[f"torso_rpy_{k}"] = [round(c, 6) for c in coef]
        affine_max = max(affine_max, err)
    torso_pos = [
        [r["observation.state.state_torso"][k] for _, r in all_rows] for k in range(3)
    ]

    # 5. base static + dynamic pivot targets (all first-rows + offset windows)
    def max_base_norm(rows):
        return max(
            math.sqrt(sum(r["action.base_command"][k] ** 2 for k in range(3))) for r in rows
        ) if rows else 0.0

    base_max_first = max(max_base_norm([r for t, r in all_rows if t == tk]) for tk in TASKS)
    base_max_windows = 0.0
    dynamic_tasks = {}
    torso_state_rng = {}
    pivot_target_rng = {}
    n_win_rows = 0
    n_win_ok = 0
    for task, wins in zip(TASKS, windows):
        wrows = []
        for payload in wins:
            rs = row_list(payload)
            if rs:
                n_win_ok += 1
            wrows.extend(rs)
        n_win_rows += len(wrows)
        if not wrows:
            continue
        base_max_windows = max(base_max_windows, max_base_norm(wrows))
        pivt = {tuple(round(x, 3) for x in r["action.pivot"][3:6]) for r in wrows}
        if len(pivt) > 2:
            dynamic_tasks[task] = len(pivt)
    for task in TASKS:
        rows = [r for t, r in all_rows if t == task]
        if not rows:
            continue
        torso_state_rng[task] = round(
            max(
                max(r["observation.state.state_torso"][3 + k] for r in rows)
                - min(r["observation.state.state_torso"][3 + k] for r in rows)
                for k in range(3)
            ),
            4,
        )
        pivot_target_rng[task] = round(
            max(
                max(r["action.pivot"][3 + k] for r in rows)
                - min(r["action.pivot"][3 + k] for r in rows)
                for k in range(3)
            ),
            4,
        )

    # 6. waist zero-offset -> reconstructed torso-frame EE sensitivity
    # Use the dataset's own state_torso as nominal torso orientation and treat
    # the perturbation as a waist zero offset in the reconstructed orientation.
    deltas = [0.01, 0.05, 0.1]
    sens = {}
    for d in deltas:
        errs = []
        for _, r in all_rows:
            st = r["observation.state.state_torso"]
            t0 = st[:3]
            R0 = rpy_to_R(st[3], st[4], st[5])
            # perturb orientation by +d on each of roll/pitch/yaw
            Rp = rpy_to_R(st[3] + d, st[4] + d, st[5] + d)
            for side in ("left", "right"):
                eb = r[f"observation.state.{side}_ee_pose_gripper_base"][:3]
                # nominal torso-frame EE and perturbed torso-frame EE
                et0 = matvec(matT_R(R0), [eb[i] - t0[i] for i in range(3)])
                etp = matvec(matT_R(Rp), [eb[i] - t0[i] for i in range(3)])
                errs.append(
                    math.sqrt(sum((et0[i] - etp[i]) ** 2 for i in range(3)))
                )
        sens[str(d)] = {
            "mean_m": round(statistics.mean(errs), 5),
            "max_m": round(max(errs), 5),
        }

    # 7. lever arm (torso origin -> EE)
    levers = []
    for _, r in all_rows:
        st = r["observation.state.state_torso"]
        for side in ("left", "right"):
            eb = r[f"observation.state.{side}_ee_pose_gripper_base"][:3]
            levers.append(
                math.sqrt(sum((eb[i] - st[i]) ** 2 for i in range(3)))
            )

    # 8. recomputed_ee_valid values
    valid_vals = sorted({int(r["observation.state.recomputed_ee_valid"]) for _, r in all_rows})

    out = {
        "probe": "U43 E-P4 whole-body pivot / torso-frame calibration",
        "date": "2026-12-16",
        "source": "https://datasets-server.huggingface.co/{first-rows,rows} for all 32 G1_Dex1_* datasets",
        "sample": {
            "tasks": n_tasks_ok,
            "first_row_episodes_rows": n,
            "offset_windows": "offset=600,1100 length=20 per task",
            "offset_window_rows": n_win_rows,
            "offset_windows_nonempty": n_win_ok,
        },
        "lower_body_concat": {"ok": concat_ok, "total": n, "rate": round(concat_ok / n, 4)},
        "pivot_base_command": {
            "pivot_0_3_eq_base_command_0_3": {"ok": pivot_v03_ok, "total": n},
            "pivot_6_eq_base_command_3": {"ok": pivot_v6_ok, "total": n},
        },
        "rigid_transform_base_from_torso": {
            "max_error_m": max(rigid_errs),
            "mean_error_m": statistics.mean(rigid_errs),
        },
        "torso_rpy_from_waist": {
            "permutation_identity": "torso_rpy ~= [waist[1], waist[2], waist[0]]",
            "max_abs_residual_rad": round(max(perm_res), 5),
            "affine_fit_coefficients_w0_w1_w2_bias": affine_fit,
            "affine_fit_max_residual_rad": round(affine_max, 6),
        },
        "torso_translation_constant": {
            "mean_xyz": [round(statistics.mean(v), 6) for v in torso_pos],
            "range_xyz": [
                [round(min(v), 6), round(max(v), 6)] for v in torso_pos
            ],
        },
        "base_command_static": {
            "max_linear_speed_first_rows": round(base_max_first, 4),
            "max_linear_speed_offset_windows": round(base_max_windows, 4),
        },
        "dynamic_pivot_target_tasks_offsets": dynamic_tasks,
        "torso_state_range_top": sorted(
            ((k, v) for k, v in torso_state_rng.items()), key=lambda kv: -kv[1]
        )[:8],
        "pivot_target_range_top": sorted(
            ((k, v) for k, v in pivot_target_rng.items()), key=lambda kv: -kv[1]
        )[:8],
        "n_tasks_torso_state_range_gt_0.01": sum(
            1 for v in torso_state_rng.values() if v > 0.01
        ),
        "n_tasks_pivot_target_range_gt_0.01": sum(
            1 for v in pivot_target_rng.values() if v > 0.01
        ),
        "ee_lever_arm_m": {
            "mean": round(statistics.mean(levers), 4),
            "max": round(max(levers), 4),
        },
        "waist_zero_offset_sensitivity": sens,
        "recomputed_ee_valid_values": valid_vals,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
