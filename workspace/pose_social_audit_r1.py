import glob
import json
import os

import numpy as np
from scipy.stats import spearmanr

BASE = "/home/runner/work/xuen/xuen/workspace"
ALIAS = {
    "ArrangeTestTubes": "Arrange Test Tubes",
    "ConveyorSorting": "Conveyor Food Sorting",
    "FoldTowel": "Fold Towel",
    "HangCup": "Hang the Cup",
    "OrganizeTools": "Organize Tools",
    "PackDoll": "Pack the Doll",
    "PlugInEthernet": "Plug In Ethernet",
    "SpellRobot": "Spell robot",
    "StackBowls": "Stack Bowls",
    "ToolboxStorage": "Toolbox Storage",
    "Unlock": "Unlock",
    "ZipUp": "Zip Up",
}
HAZARD_TERMS = (
    "syringe", "pill", "plug", "ethernet", "unlock", "battery",
    "cup", "bowl", "plate", "charger",
)


def pose_metrics(state):
    out = {}
    for side in ("left", "right"):
        pose = state[f"observation.state.{side}_ee_pose_gripper_base"][:, :3]
        speeds, jerks, reversals, pairs = [], [], 0, 0
        for ep in np.unique(state["episode_index"]):
            idx = np.where(state["episode_index"] == ep)[0]
            q = pose[idx]
            if len(q) < 5:
                continue
            dp = np.diff(q, axis=0)
            ddp = np.diff(dp, axis=0)
            dddp = np.diff(ddp, axis=0)
            speeds.append(np.linalg.norm(dp, axis=1))
            jerks.append(np.linalg.norm(dddp, axis=1))
            dots = (dp[1:] * dp[:-1]).sum(axis=1)
            reversals += int((dots < 0).sum())
            pairs += len(dots)
        grip = state[f"observation.state.{side}_gripper"]
        out[side] = {
            "speed": float(np.concatenate(speeds).mean()),
            "jerk": float(np.concatenate(jerks).mean()),
            "reversal_rate": reversals / max(pairs, 1),
            "gripper_range": float(grip.max() - grip.min()),
        }
    return out


def main():
    lb = json.load(open(f"{BASE}/exp/unibot_leaderboard_20261102.json", encoding="utf-8"))
    rows = []
    print("== A. local 12-task 800-frame contiguous slices: pose/gripper dynamics ==")
    print(f"{'task':18s} {'succ':>6s} {'step':>6s} {'v_mean':>8s} {'jerk':>8s} {'rev':>7s} {'gripL':>6s} {'gripR':>6s}")
    for path in sorted(glob.glob(f"{BASE}/exp/unibot_states/*.npz")):
        data = np.load(path, allow_pickle=True)
        state = data["contig"].item()
        name = os.path.basename(path).replace("G1_Dex1_", "").replace(".npz", "")
        task = ALIAS[name]
        succ, step = [], []
        for model in lb["models"]:
            for tm in model["task_metrics"]:
                if tm["task"] == task:
                    succ.append(tm["success_rate"])
                    step.append(tm["step_score"])
        m = pose_metrics(state)
        v = (m["left"]["speed"] + m["right"]["speed"]) / 2
        j = (m["left"]["jerk"] + m["right"]["jerk"]) / 2
        rev = (m["left"]["reversal_rate"] + m["right"]["reversal_rate"]) / 2
        rows.append((name, np.mean(succ), np.mean(step), v, j, rev,
                     m["left"]["gripper_range"], m["right"]["gripper_range"]))
        print(f"{name:18s} {np.mean(succ):6.1f} {np.mean(step):6.1f} {v:8.4f} {j:8.4f} {rev:7.3f} "
              f"{m['left']['gripper_range']:6.2f} {m['right']['gripper_range']:6.2f}")

    print("\n== B. Spearman correlation with leaderboard (n=12 slices, exploratory only) ==")
    for label, col in (("speed", 3), ("jerk", 4), ("reversal_rate", 5)):
        x = [r[col] for r in rows]
        print(f"{label:14s} success rho={spearmanr(x, [r[1] for r in rows]).statistic:+.3f} "
              f"p={spearmanr(x, [r[1] for r in rows]).pvalue:.3f} "
              f"step rho={spearmanr(x, [r[2] for r in rows]).statistic:+.3f} "
              f"p={spearmanr(x, [r[2] for r in rows]).pvalue:.3f}")

    print("\n== C. hazard-relevant task subset vs all tasks (local leaderboard snapshot) ==")
    for subset_name, pred in (
        ("all", lambda t: True),
        ("hazard", lambda t: any(w in t.lower() for w in HAZARD_TERMS)),
    ):
        print(f"-- {subset_name} --")
        out = []
        for model in lb["models"]:
            vals = [tm for tm in model["task_metrics"] if pred(tm["task"])]
            out.append((model["model_name"], np.mean([v["success_rate"] for v in vals]),
                        np.mean([v["step_score"] for v in vals]), len(vals)))
        for name, succ, step, n in sorted(out, key=lambda x: -x[1]):
            print(f"{name:16s} success={succ:5.1f} step={step:5.1f} n={n}")

    print("\n== D. per-task leaderboard range across 8 models ==")
    task_rows = []
    for task in lb["tasks"]:
        vals = []
        for model in lb["models"]:
            for tm in model["task_metrics"]:
                if tm["task"] == task:
                    vals.append((tm["success_rate"], tm["step_score"]))
        a = np.array(vals)
        task_rows.append((task, a[:, 0].mean(), a[:, 1].mean(),
                          a[:, 0].max() - a[:, 0].min(), a[:, 1].max() - a[:, 1].min()))
    for r in sorted(task_rows, key=lambda x: x[3], reverse=True)[:8]:
        print(f"{r[0]:28s} mean_succ={r[1]:5.1f} mean_step={r[2]:5.1f} "
              f"succ_range={r[3]:5.1f} step_range={r[4]:5.1f}")


if __name__ == "__main__":
    main()
