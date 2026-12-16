#!/usr/bin/env python3
"""U43 stylized probes: skill-indexed LoRA bank (SkillBank), rank allocation (RankForge),
and weak-label router noise.

These are CPU-only numpy simulations. They do NOT measure the real UniBot policy;
they test the *structure* of the arguments:
  A. Phase-routed skill adapters generalize to unseen skill compositions at an equal
     total rank budget, where a monolithic LoRA and per-task LoRA do not.
  B. Under a fixed total rank budget, energy-weighted allocation beats uniform
     allocation when skills have heterogeneous intrinsic rank.
  C. Router (weak-label) noise degrades the skill bank; degradation is graded and
     motivates the conservative fallback.

Run: PYTHONPATH=workspace/.pylibs python3 exp/u43_skillpeft/probe.py
"""
import json
import os

import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
SEED = 20261216


def gen_skill(d, r, rng):
    """Random rank-r increment with decaying singular values, unit Frobenius norm."""
    U, _ = np.linalg.qr(rng.standard_normal((d, r)))
    V, _ = np.linalg.qr(rng.standard_normal((d, r)))
    s = 0.7 ** np.arange(r)
    D = (U * s) @ V.T
    return D / np.linalg.norm(D)


def fit_delta(X, Y, lam=1e-2):
    """Least-squares Delta for residual rows Y ~ X @ Delta.T (Delta: d_out x d_in)."""
    G = X.T @ X + lam * np.eye(X.shape[1])
    B = np.linalg.solve(G, X.T @ Y)  # d_in x d_out
    return B.T


def truncate(D, r):
    if r <= 0:
        return np.zeros_like(D)
    U, S, Vt = np.linalg.svd(D, full_matrices=False)
    r = min(r, len(S))
    return (U[:, :r] * S[:r]) @ Vt[:r, :]


def singular_energy(D):
    return np.linalg.svd(D, compute_uv=False) ** 2


def alloc_uniform(K, R):
    base, rem = divmod(R, K)
    return [base + (1 if k < rem else 0) for k in range(K)]


def alloc_greedy(fitted, n_per_skill, R):
    """Give the next rank unit to the skill with largest next singular energy."""
    K = len(fitted)
    energies = [singular_energy(f) * n for f, n in zip(fitted, n_per_skill)]
    alloc = [0] * K
    for _ in range(R):
        best, best_e = None, -1.0
        for k in range(K):
            idx = alloc[k]
            if idx < len(energies[k]) and energies[k][idx] > best_e:
                best, best_e = k, energies[k][idx]
        if best is None:
            break
        alloc[best] += 1
    return alloc


def rel_rmse(Y, Ypred):
    return float(np.sqrt(np.mean((Ypred - Y) ** 2) / np.mean(Y ** 2)))


def build_dataset(d, K, skill_ranks, phases_per_task, n_train_tasks, n_test_tasks,
                  frames_per_phase, noise_std, seed):
    rng = np.random.default_rng(seed)
    Dstar = [gen_skill(d, r, rng) for r in skill_ranks]
    W0 = rng.standard_normal((d, d)) / np.sqrt(d) * 0.5
    mu = rng.standard_normal((K, d)) / np.sqrt(d) * 0.8

    def make_task_seqs(n_tasks):
        pool = []
        while len(pool) < n_tasks * phases_per_task:
            pool.extend(rng.permutation(K).tolist())
        return [pool[i * phases_per_task:(i + 1) * phases_per_task] for i in range(n_tasks)]

    def gen(seqs):
        per_task, Xs, Ys, Y0s, sks = [], [], [], [], []
        for seq in seqs:
            tx, ty, ty0, ts = [], [], [], []
            for k in seq:
                X = rng.standard_normal((frames_per_phase, d)) + mu[k]
                Y0 = X @ W0.T
                Y = Y0 + X @ Dstar[k].T
                tx.append(X); ty.append(Y); ty0.append(Y0)
                ts.append(np.full(frames_per_phase, k, dtype=int))
            tx = np.vstack(tx); ty = np.vstack(ty); ty0 = np.vstack(ty0)
            ts = np.concatenate(ts)
            ty = ty + rng.standard_normal(ty.shape) * noise_std * np.std(ty)
            per_task.append({"X": tx, "Y": ty, "Y0": ty0, "skill": ts})
            Xs.append(tx); Ys.append(ty); Y0s.append(ty0); sks.append(ts)
        return per_task, np.vstack(Xs), np.vstack(Ys), np.vstack(Y0s), np.concatenate(sks)

    tr = gen(make_task_seqs(n_train_tasks))
    te = gen(make_task_seqs(n_test_tasks))
    return {
        "d": d, "K": K, "skill_ranks": skill_ranks, "W0": W0, "Dstar": Dstar,
        "train_per_task": tr[0], "train_X": tr[1], "train_Y": tr[2],
        "train_Y0": tr[3], "train_skill": tr[4],
        "test_per_task": te[0], "test_X": te[1], "test_Y": te[2],
        "test_Y0": te[3], "test_skill": te[4],
    }


def fit_skills(ds, lam=1e-2):
    K = ds["K"]
    fitted, n_per = [], []
    for k in range(K):
        mask = ds["train_skill"] == k
        X = ds["train_X"][mask]
        R = ds["train_Y"][mask] - ds["train_Y0"][mask]
        fitted.append(fit_delta(X, R, lam))
        n_per.append(int(mask.sum()))
    return fitted, n_per


def eval_skillbank(ds, fitted, alloc, skill_labels, key="test"):
    K = ds["K"]
    adapters = [truncate(fitted[k], alloc[k]) for k in range(K)]
    X = ds[f"{key}_X"]; Y = ds[f"{key}_Y"]; Y0 = ds[f"{key}_Y0"]
    pred = Y0.copy()
    for k in range(K):
        mask = skill_labels == k
        if mask.any():
            pred[mask] += X[mask] @ adapters[k].T
    return rel_rmse(Y, pred)


def experiment_a():
    d, K = 64, 8
    skill_ranks = [2, 2, 3, 3, 4, 4, 5, 5]  # intrinsic total rank = 28
    ds = build_dataset(d, K, skill_ranks, phases_per_task=4,
                       n_train_tasks=16, n_test_tasks=10,
                       frames_per_phase=60, noise_std=0.02, seed=SEED)
    fitted, n_per = fit_skills(ds)

    out = {"setup": {"d": d, "K": K, "intrinsic_ranks": skill_ranks,
                     "intrinsic_total_rank": int(sum(skill_ranks)),
                     "train_tasks": 16, "test_tasks": 10,
                     "frames_per_phase": 60},
           "base_rel_rmse": {
               "train": rel_rmse(ds["train_Y"], ds["train_Y0"]),
               "test": rel_rmse(ds["test_Y"], ds["test_Y0"]),
           }}

    # --- monolithic single low-rank adapter over all tasks (no routing) ---
    mono_fit = fit_delta(ds["train_X"], ds["train_Y"] - ds["train_Y0"])
    mono = {}
    for R in (8, 16, 24, 28, 32):
        Dm = truncate(mono_fit, R)
        tr = rel_rmse(ds["train_Y"], ds["train_Y0"] + ds["train_X"] @ Dm.T)
        te = rel_rmse(ds["test_Y"], ds["test_Y0"] + ds["test_X"] @ Dm.T)
        mono[str(R)] = {"train": tr, "test": te}
    out["monolithic"] = mono

    # --- per-task adapters (rank R each) ---
    per_task = {}
    for R in (8, 16):
        tr_errs, params = [], 0
        for task in ds["train_per_task"]:
            Dt = truncate(fit_delta(task["X"], task["Y"] - task["Y0"]), R)
            tr_errs.append(rel_rmse(task["Y"], task["Y0"] + task["X"] @ Dt.T))
            params += R * (2 * d)
        # unseen tasks have no adapter: falls back to base
        per_task[str(R)] = {
            "seen_train_mean_task_rel_rmse": float(np.mean(tr_errs)),
            "unseen_test_rel_rmse": rel_rmse(ds["test_Y"], ds["test_Y0"]),
            "total_lowrank_params_scalars": params,
        }
    out["per_task"] = per_task

    # --- skill bank with greedy rank allocation (equal total rank budget) ---
    bank = {}
    for R in (8, 16, 24, 28):
        alloc = alloc_greedy(fitted, n_per, R)
        te = eval_skillbank(ds, fitted, alloc, ds["test_skill"], "test")
        tr = eval_skillbank(ds, fitted, alloc, ds["train_skill"], "train")
        bank[str(R)] = {
            "alloc": alloc,
            "train": tr,
            "test": te,
            "lowrank_params_scalars": R * (2 * d),
        }
    out["skillbank_greedy"] = bank

    # same-budget comparison at R=16: uniform rank allocation
    alloc_u = alloc_uniform(K, 16)
    out["skillbank_uniform_R16"] = {
        "alloc": alloc_u,
        "test": eval_skillbank(ds, fitted, alloc_u, ds["test_skill"], "test"),
        "train": eval_skillbank(ds, fitted, alloc_u, ds["train_skill"], "train"),
    }

    # --- router noise (weak-label segmentation error) at R=16 greedy ---
    alloc16 = bank["16"]["alloc"]
    rng = np.random.default_rng(SEED + 1)
    router_noise = {}
    for eta in (0.0, 0.05, 0.1, 0.2, 0.3):
        labels = ds["test_skill"].copy()
        if eta > 0:
            flip = rng.random(len(labels)) < eta
            rand_other = rng.integers(0, K - 1, size=flip.sum())
            rand_other = rand_other + (rand_other >= labels[flip])
            labels[flip] = rand_other
        router_noise[str(eta)] = eval_skillbank(ds, fitted, alloc16, labels, "test")
    out["router_noise_test_rel_rmse_R16"] = router_noise

    # parameter accounting (one d x d layer)
    full = d * d
    out["param_accounting_per_layer"] = {
        "full_matrix_scalars": full,
        "lora_rank16_scalars": 16 * 2 * d,
        "lora_rank16_ratio_vs_full": (16 * 2 * d) / full,
        "per_task_16_adapters_total_scalars": 16 * 16 * 2 * d,
    }
    return out


def experiment_b():
    d, K = 64, 8
    skill_ranks = [1, 1, 2, 2, 3, 4, 5, 8]  # heterogeneous intrinsic rank, sum 26
    ds = build_dataset(d, K, skill_ranks, phases_per_task=4,
                       n_train_tasks=16, n_test_tasks=10,
                       frames_per_phase=60, noise_std=0.02, seed=SEED + 7)
    fitted, n_per = fit_skills(ds)
    res = {"setup": {"intrinsic_ranks": skill_ranks,
                     "intrinsic_total_rank": int(sum(skill_ranks))},
           "budgets": {}}
    for R in (8, 12, 16, 20):
        alloc_u = alloc_uniform(K, R)
        alloc_g = alloc_greedy(fitted, n_per, R)
        res["budgets"][str(R)] = {
            "uniform_alloc": alloc_u,
            "uniform_test_rel_rmse": eval_skillbank(ds, fitted, alloc_u, ds["test_skill"], "test"),
            "greedy_alloc": alloc_g,
            "greedy_test_rel_rmse": eval_skillbank(ds, fitted, alloc_g, ds["test_skill"], "test"),
        }
    return res


def main():
    results = {
        "date": "2026-12-16",
        "note": "Stylized linear simulations; structural evidence only, not measurements of the real policy.",
        "A_composition_generalization": experiment_a(),
        "B_rank_allocation": experiment_b(),
    }
    path = os.path.join(OUT, "results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("\nwrote", path)


if __name__ == "__main__":
    main()
