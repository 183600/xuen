import json
import os
from itertools import product

import numpy as np

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "duo_rows_cache")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "u41_context_eval_probe_results.json")

DATASETS = [
    "ArrangePlates", "ArrangeTestTubes", "ColorArrangement", "ConveyorSorting",
    "DisconnectEthernet", "FoldTowel", "FruitCollection", "HangCup",
    "OrganizeBookshelf", "PlugCharger", "PlugInEthernet", "PourOutMedicine",
    "SyringeWaterTransfer", "Unlock", "ZipUp",
]

STATE_KEYS = [
    ("observation.state.left_arm", 7),
    ("observation.state.right_arm", 7),
    ("observation.state.left_gripper", 1),
    ("observation.state.right_gripper", 1),
    ("observation.state.left_ee_pose_gripper_base", 6),
    ("observation.state.right_ee_pose_gripper_base", 6),
]
ACTION_KEYS = [
    ("action.left_arm", 7),
    ("action.right_arm", 7),
    ("action.left_gripper", 1),
    ("action.right_gripper", 1),
]


def flat(row, key, dim):
    v = row[key]
    if dim == 1:
        return np.asarray([v], dtype=np.float64)
    return np.asarray(v, dtype=np.float64)


def load_dataset(name):
    rows = []
    for off in range(0, 3000, 100):
        path = os.path.join(CACHE, f"{name}_{off}.json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rows.extend(item["row"] for item in data.get("rows", []))
    rows.sort(key=lambda r: (r["episode_index"], r["frame_index"]))
    if not rows:
        return None
    ep_ids = sorted(set(r["episode_index"] for r in rows))
    by_ep = []
    for eid in ep_ids:
        er = [r for r in rows if r["episode_index"] == eid]
        if len(er) < 20:
            continue
        s = np.stack([np.concatenate([flat(r, k, d) for k, d in STATE_KEYS]) for r in er])
        a = np.stack([np.concatenate([flat(r, k, d) for k, d in ACTION_KEYS]) for r in er])
        by_ep.append((eid, s, a))
    return by_ep


def build_context(s, offsets):
    n = s.shape[0]
    feats = []
    for off in offsets:
        idx = np.clip(np.arange(n) + off, 0, n - 1)
        feats.append(s[idx])
    return np.concatenate(feats, axis=1)


def ridge_eval(train_x, train_y, test_x, test_y, lam=1e-2):
    x_mean = train_x.mean(axis=0, keepdims=True)
    x_std = train_x.std(axis=0, keepdims=True)
    x_std[x_std < 0.05] = 1.0
    y_mean = train_y.mean(axis=0, keepdims=True)
    y_std = train_y.std(axis=0, keepdims=True)
    y_std[y_std < 0.02] = 1.0
    xt = (train_x - x_mean) / x_std
    xe = (test_x - x_mean) / x_std
    yt = (train_y - y_mean) / y_std
    ye = (test_y - y_mean) / y_std
    n, p = xt.shape
    xt_a = np.concatenate([xt, np.ones((n, 1))], axis=1)
    gram = xt_a.T @ xt_a
    gram[np.arange(p + 1), np.arange(p + 1)] += lam
    coef = np.linalg.solve(gram, xt_a.T @ yt)
    xe_a = np.concatenate([xe, np.ones((xe.shape[0], 1))], axis=1)
    pred = xe_a @ coef
    mse = np.mean((pred - ye) ** 2)
    var = np.mean((ye - ye.mean(axis=0, keepdims=True)) ** 2)
    return float(1.0 - mse / max(var, 1e-12)), float(mse)


CONFIGS = {
    "current[0]": [0],
    "dense3[-2,-1,0]": [-2, -1, 0],
    "dense5[-4..0]": [-4, -3, -2, -1, 0],
    "dense10[-9..0]": list(range(-9, 1)),
    "sparse4[-10,-5,-2,0]": [-10, -5, -2, 0],
    "sparse5[-20,-10,-5,-2,0]": [-20, -10, -5, -2, 0],
}


def main():
    datasets = {}
    for name in DATASETS:
        eps = load_dataset(name)
        if eps:
            datasets[name] = eps
    results = {"configs": {}, "per_task": {}}
    for cname, offsets in CONFIGS.items():
        r2s, mses, rel_improvements = [], [], []
        per_task = {}
        for name, eps in datasets.items():
            train_eps = eps[:-1] if len(eps) > 1 else eps[:1]
            test_eps = eps[-1:] if len(eps) > 1 else eps[:1]
            if len(eps) == 1:
                n = eps[0][1].shape[0]
                cut = int(n * 0.8)
                train_parts = [(e, s[:cut], a[:cut]) for e, s, a in eps]
                test_parts = [(e, s[cut:], a[cut:]) for e, s, a in eps]
            else:
                train_parts, test_parts = train_eps, test_eps
            tx, ty = [], []
            for _, s, a in train_parts:
                x = build_context(s, offsets)
                tx.append(x)
                ty.append(a)
            ex, ey = [], []
            for _, s, a in test_parts:
                x = build_context(s, offsets)
                ex.append(x)
                ey.append(a)
            tx = np.concatenate(tx, axis=0)
            ty = np.concatenate(ty, axis=0)
            ex = np.concatenate(ex, axis=0)
            ey = np.concatenate(ey, axis=0)
            r2, mse = ridge_eval(tx, ty, ex, ey, lam=1e-2)
            r2s.append(r2)
            mses.append(mse)
            per_task[name] = {"r2": r2, "mse": mse}
        results["configs"][cname] = {
            "n_frames_features": len(offsets) * 28,
            "mean_r2": float(np.mean(r2s)),
            "median_r2": float(np.median(r2s)),
            "mean_mse": float(np.mean(mses)),
        }
        results["per_task"][cname] = per_task
    base = results["configs"]["current[0]"]["mean_r2"]
    base_mse = results["configs"]["current[0]"]["mean_mse"]
    for cname in results["configs"]:
        r2 = results["configs"][cname]["mean_r2"]
        mse = results["configs"][cname]["mean_mse"]
        results["configs"][cname]["delta_r2_vs_current"] = r2 - base
        results["configs"][cname]["mse_reduction_vs_current"] = 1.0 - mse / base_mse
    results["payload_bytes"] = {
        "state_per_frame": 28 * 4,
        "action_per_frame": 16 * 4,
        "image_480x640x3_per_frame": 480 * 640 * 3,
        "image_240x320x3_per_frame": 240 * 320 * 3,
        "state_stack_5_frames": 28 * 4 * 5,
        "image_stack_5_frames": 480 * 640 * 3 * 5,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results["configs"], ensure_ascii=False, indent=2))
    print(json.dumps(results["payload_bytes"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
