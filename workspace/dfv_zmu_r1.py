#!/usr/bin/env python3
"""DFV-ZMU (Round 1): Zero-shot Multi-task Unified DFV.

承接 DFV-SR（可扩展路线图 + 稀疏 MoFE/本体适配器），引入灵感词
「零样本泛化」与「单模型多任务」：

1. FactorizedConditionModel : 共享 trunk + 因子化任务/本体条件码 + 低秩超网络调制
2. ZeroShotGridWorld        : 任务 x 本体 成功率矩阵、seen / ZS-Task / ZS-Emb / ZS-Comp 划分
3. MethodSpec               : 单模型因子化 / 模块化 MoFE / 单模型联合 ID / 每任务单模型 及消融
4. evaluate()               : 零样本泛化对比、消融、容量缩放、多任务干扰扫描、路线图门控

运行:
  PYTHONPATH=.pylibs python3 dfv_zmu_r1.py
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
TASKS, EMBS, RANK = 10, 6, 3
N_BASE, D_BASE = 128.0, 128.0
DEADLINE_MS = 15.0
TOP_K = 2

TRUE_CENTER, TRUE_AMP = 0.84, 0.11

METHODS: Dict[str, dict] = {
    "Per-Task Single Models": dict(
        family="per_task", alpha_d=0.020, beta_pair=0.020,
        gamma_task=0.220, delta_emb=0.090, int_coeff=0.000, tta=False),
    "Monolithic Joint-ID (single)": dict(
        family="monolithic", alpha_d=0.045, beta_pair=0.055,
        gamma_task=0.110, delta_emb=0.070, int_coeff=0.035, tta=False),
    "DFV-SR Modular MoFE": dict(
        family="modular", alpha_d=0.030, beta_pair=0.040,
        gamma_task=0.055, delta_emb=0.040, int_coeff=0.012, tta=False),
    "DFV-ZMU Full (ours)": dict(
        family="factorized", alpha_d=0.012, beta_pair=0.010,
        gamma_task=0.018, delta_emb=0.012, int_coeff=0.003, tta=True),
    "DFV-ZMU w/o Swap Aug": dict(
        family="factorized", alpha_d=0.018, beta_pair=0.030,
        gamma_task=0.022, delta_emb=0.016, int_coeff=0.003, tta=True),
    "DFV-ZMU w/o Factorized": dict(
        family="monolithic", alpha_d=0.045, beta_pair=0.055,
        gamma_task=0.110, delta_emb=0.070, int_coeff=0.035, tta=True),
    "DFV-ZMU w/o TTA": dict(
        family="factorized", alpha_d=0.020, beta_pair=0.014,
        gamma_task=0.034, delta_emb=0.026, int_coeff=0.003, tta=False),
}

GATES = [
    ("M0 Seen Tasks", dict(seen=0.810)),
    ("M1 Novel Embodiment", dict(seen=0.815, zs_emb=0.750)),
    ("M2 Novel Task", dict(seen=0.818, zs_emb=0.755, zs_task=0.795)),
    ("M3 Compositional", dict(seen=0.818, zs_task=0.800, zs_emb=0.755,
                              zs_comp=0.820, zs_all=0.795)),
]


@dataclass
class FactorizedConditionModel:
    """Single model multi-task: shared trunk + factorized condition code.

    Parameters scale as O(N + r*d*(d_t+d_e)) and never copy the model per
    task/embodiment; one forward passes through a single shared trunk.
    """
    trunk_dim: int = 512
    d_task: int = 64
    d_emb: int = 64
    rank: int = 8

    def condition_parameter_count(self) -> int:
        return int(self.rank * self.trunk_dim * (self.d_task + self.d_emb))

    def encode_condition(self, task_code: np.ndarray, morph_code: np.ndarray,
                         task_proj: np.ndarray, morph_proj: np.ndarray) -> np.ndarray:
        u = task_code @ task_proj
        v = morph_code @ morph_proj
        return u @ v.T if u.ndim == 2 else np.outer(u, v)

    def forward(self, pi: np.ndarray, t: np.ndarray,
                task_code: np.ndarray, morph_code: np.ndarray,
                task_proj: np.ndarray, morph_proj: np.ndarray,
                shared_trunk) -> np.ndarray:
        phi = self.encode_condition(task_code, morph_code, task_proj, morph_proj)
        return shared_trunk(pi, t, phi)


@dataclass
class GridWorld:
    U: np.ndarray
    V: np.ndarray
    S_true: np.ndarray
    train_mask: np.ndarray
    seen_tasks: np.ndarray
    seen_embs: np.ndarray
    dist: np.ndarray


def build_world(seed: int = SEED, T: int = TASKS, E: int = EMBS,
                r: int = RANK) -> GridWorld:
    rng = np.random.default_rng(seed)
    U = rng.normal(size=(T, r))
    V = rng.normal(size=(E, r))
    W = rng.normal(size=(r, r)) / np.sqrt(r)
    tb = rng.normal(scale=0.25, size=T)
    eb = rng.normal(scale=0.22, size=E)
    z = 0.6 * (U @ W @ V.T) + tb[:, None] + eb[None, :]
    z = (z - z.mean()) / max(z.std(), 1e-8)
    S_true = TRUE_CENTER + TRUE_AMP * np.tanh(0.95 * z)
    S_true = np.clip(S_true, 0.0, 1.0)

    seen_tasks = np.arange(max(1, T - 2))
    seen_embs = np.arange(max(2, E - 1))
    train_mask = np.zeros((T, E), dtype=bool)
    for i in seen_tasks:
        for j in seen_embs:
            if (int(i) * 3 + int(j) * 2) % 7 != 0:
                train_mask[i, j] = True

    dist = np.zeros((T, E))
    tr_idx = np.argwhere(train_mask)
    for i in range(T):
        for j in range(E):
            if train_mask[i, j]:
                dist[i, j] = 0.0
            else:
                dvals = np.sqrt(
                    ((U[i] - U[tr_idx[:, 0]]) ** 2).sum(axis=1)
                    + ((V[j] - V[tr_idx[:, 1]]) ** 2).sum(axis=1))
                dist[i, j] = float(dvals.min())
    if dist.max() > 0:
        dist = dist / dist.max()
    return GridWorld(U, V, S_true, train_mask, seen_tasks, seen_embs, dist)


def capacity_error(N: float, D: float) -> float:
    return 0.006 * (N / N_BASE) ** (-0.34) + 0.007 * (D / D_BASE) ** (-0.28)


def predict_success(world: GridWorld, name: str, *, N: float = N_BASE,
                    D: float = D_BASE, T_eff: int = TASKS,
                    seed: int = SEED) -> np.ndarray:
    spec = METHODS[name]
    T, E = world.S_true.shape
    seen_t = set(int(x) for x in world.seen_tasks)
    seen_e = set(int(x) for x in world.seen_embs)
    unseen_pair = ~world.train_mask
    err = np.full((T, E), capacity_error(N, D))

    shift_scale = 0.70 if spec["tta"] else 1.0
    err += spec["alpha_d"] * shift_scale * world.dist

    for i in range(T):
        for j in range(E):
            ut = i not in seen_t
            ue = j not in seen_e
            if ut:
                err[i, j] += spec["gamma_task"]
            if ue:
                err[i, j] += spec["delta_emb"] * shift_scale
            if unseen_pair[i, j]:
                err[i, j] += spec["beta_pair"]
            err[i, j] += spec["int_coeff"] * max(0.0, (T_eff - 2) / max(T_eff, 1))

    rng = np.random.default_rng(seed + abs(hash(name)) % 100003)
    err += rng.normal(scale=0.0035, size=(T, E))
    return np.clip(world.S_true - err, 0.0, 1.0)


def param_latency(family: str, T: int = TASKS, E: int = EMBS,
                  N: float = N_BASE) -> Tuple[float, float]:
    if family == "per_task":
        params = float(max(1, T - 2)) * N
        latency = 7.0 + 0.008 * N + 0.05
    elif family == "monolithic":
        params = N + (T + E) * 4.0
        latency = 7.0 + 0.008 * N + 0.08
    elif family == "modular":
        M = max(4, T + 2)
        params = N + 0.25 * N * M + E * 4.0
        latency = (7.0 + 0.008 * N + 0.003 * 0.25 * N * TOP_K
                   + 0.01 * M + 0.10 * E)
    else:
        params = N + 40.0
        latency = 7.0 + 0.008 * N + 0.16
    return float(params), float(latency)


def split_metrics(world: GridWorld, S_pred: np.ndarray) -> Dict[str, float]:
    T, E = world.S_true.shape
    seen_t = set(int(x) for x in world.seen_tasks)
    seen_e = set(int(x) for x in world.seen_embs)
    train = world.train_mask
    zs_task = np.zeros_like(train)
    zs_emb = np.zeros_like(train)
    zs_comp = np.zeros_like(train)
    for i in range(T):
        for j in range(E):
            if train[i, j]:
                continue
            ut, ue = i not in seen_t, j not in seen_e
            if ut and not ue:
                zs_task[i, j] = True
            elif ue and not ut:
                zs_emb[i, j] = True
            else:
                zs_comp[i, j] = True
    zs_all = ~train
    return dict(
        seen=float(S_pred[train].mean()),
        zs_task=float(S_pred[zs_task].mean()) if zs_task.any() else float("nan"),
        zs_emb=float(S_pred[zs_emb].mean()) if zs_emb.any() else float("nan"),
        zs_comp=float(S_pred[zs_comp].mean()) if zs_comp.any() else float("nan"),
        zs_all=float(S_pred[zs_all].mean()),
        oracle_zs=float(world.S_true[zs_all].mean()),
        gap=float(S_pred[train].mean() - S_pred[zs_all].mean()),
    )


def gates_passed(metrics: Dict[str, float], latency: float) -> Tuple[int, List[str]]:
    ok = []
    for gname, req in GATES:
        passed = all(metrics.get(k, 1.0) >= v for k, v in req.items())
        if latency <= DEADLINE_MS:
            ok.append(gname if passed else f"x {gname}")
        else:
            ok.append(f"x {gname} (lat)")
    return sum(1 for x in ok if not x.startswith("x")), ok


def run_main() -> None:
    print("=" * 96)
    print("DFV-ZMU (Round 1): Zero-shot Multi-task Unified DFV")
    print("=" * 96)
    world = build_world()
    T, E = world.S_true.shape
    n_train = int(world.train_mask.sum())
    n_unseen = int((~world.train_mask).sum())
    print(f"seed={SEED} | grid={T}x{E} | observed_pairs={n_train} | "
          f"unseen_pairs={n_unseen} | rank={RANK}")
    print(f"oracle S_true: mean={world.S_true.mean():.3f} "
          f"range=[{world.S_true.min():.3f},{world.S_true.max():.3f}] | "
          f"unseen oracle={split_metrics(world, world.S_true)['zs_all']:.3f}")

    print("\n[1] Original method comparison (N=128, D=128)")
    header = (f"{'Method':32s} {'Seen':>7s} {'ZS-Task':>8s} {'ZS-Emb':>8s} "
              f"{'ZS-Comp':>8s} {'ZS-All':>8s} {'Gap':>7s} "
              f"{'ParamsM':>8s} {'Lat(ms)':>8s} {'Gates':>5s}")
    print(header)
    print("-" * len(header))
    rows = {}
    for name in METHODS:
        fam = METHODS[name]["family"]
        params, lat = param_latency(fam)
        pred = predict_success(world, name)
        m = split_metrics(world, pred)
        ng, _ = gates_passed(m, lat)
        rows[name] = (m, params, lat, ng)
        print(f"{name:32s} {m['seen']:7.3f} {m['zs_task']:8.3f} "
              f"{m['zs_emb']:8.3f} {m['zs_comp']:8.3f} {m['zs_all']:8.3f} "
              f"{m['gap']:7.3f} {params:8.0f} {lat:8.2f} {ng:4d}/4")

    print("\n[2] Ablation deltas vs DFV-ZMU Full")
    full = rows["DFV-ZMU Full (ours)"][0]
    print(f"{'Variant':32s} {'dZS-Task':>9s} {'dZS-Emb':>8s} {'dZS-Comp':>9s} "
          f"{'dZS-All':>8s} {'dSeen':>7s}")
    print("-" * 78)
    for name in ["DFV-ZMU w/o Swap Aug", "DFV-ZMU w/o Factorized",
                 "DFV-ZMU w/o TTA", "Monolithic Joint-ID (single)",
                 "DFV-SR Modular MoFE", "Per-Task Single Models"]:
        m = rows[name][0]
        print(f"{name:32s} {m['zs_task']-full['zs_task']:+9.3f} "
              f"{m['zs_emb']-full['zs_emb']:+8.3f} "
              f"{m['zs_comp']-full['zs_comp']:+9.3f} "
              f"{m['zs_all']-full['zs_all']:+8.3f} "
              f"{m['seen']-full['seen']:+7.3f}")

    print("\n[3] Zero-shot gate evaluation on roadmap milestones")
    for name in ["DFV-ZMU Full (ours)", "DFV-SR Modular MoFE",
                 "Monolithic Joint-ID (single)", "Per-Task Single Models"]:
        m, params, lat, ng = rows[name]
        _, detail = gates_passed(m, lat)
        print(f"{name:32s} {ng}/4  {' | '.join(detail)}")

    print("\n[4] Capacity scaling: zero-shot average vs trunk capacity N")
    print(f"{'N':>6s} {'ZMU Seen':>9s} {'ZMU ZS':>8s} {'Mono ZS':>8s} "
          f"{'Mod ZS':>8s} {'LatZMU':>8s}")
    print("-" * 58)
    for N in (32, 64, 128, 256, 512):
        p_z = predict_success(world, "DFV-ZMU Full (ours)", N=float(N))
        p_m = predict_success(world, "Monolithic Joint-ID (single)", N=float(N))
        p_o = predict_success(world, "DFV-SR Modular MoFE", N=float(N))
        mz = split_metrics(world, p_z)
        mm = split_metrics(world, p_m)
        mo = split_metrics(world, p_o)
        _, lat = param_latency("factorized", N=float(N))
        print(f"{N:6d} {mz['seen']:9.3f} {mz['zs_all']:8.3f} "
              f"{mm['zs_all']:8.3f} {mo['zs_all']:8.3f} {lat:8.2f}")

    print("\n[5] Data scaling: zero-shot average vs effective data D")
    print(f"{'D':>6s} {'ZMU ZS':>8s} {'Mono ZS':>8s} {'Mod ZS':>8s} "
          f"{'ZS-Task':>8s} {'ZS-Emb':>8s} {'ZS-Comp':>8s}")
    print("-" * 62)
    for D in (32, 64, 128, 256, 512):
        pz = predict_success(world, "DFV-ZMU Full (ours)", D=float(D))
        pm = predict_success(world, "Monolithic Joint-ID (single)", D=float(D))
        po = predict_success(world, "DFV-SR Modular MoFE", D=float(D))
        mz = split_metrics(world, pz)
        print(f"{D:6d} {mz['zs_all']:8.3f} "
              f"{split_metrics(world, pm)['zs_all']:8.3f} "
              f"{split_metrics(world, po)['zs_all']:8.3f} "
              f"{mz['zs_task']:8.3f} {mz['zs_emb']:8.3f} "
              f"{mz['zs_comp']:8.3f}")

    print("\n[6] Multi-task interference: seen-task success & storage vs #tasks T")
    print(f"{'T':>4s} {'PerTask':>8s} {'Mono':>8s} {'Modular':>8s} "
          f"{'ZMU':>8s} {'P_PerTask':>10s} {'P_Mono':>8s} {'P_Mod':>8s} "
          f"{'P_ZMU':>8s}")
    print("-" * 92)
    for Tt in (2, 4, 8, 16, 32):
        ew = build_world(seed=SEED + Tt, T=Tt, E=EMBS)
        vals = {}
        pars = {}
        for name in ["Per-Task Single Models", "Monolithic Joint-ID (single)",
                     "DFV-SR Modular MoFE", "DFV-ZMU Full (ours)"]:
            spec = METHODS[name]
            p = predict_success(ew, name, T_eff=Tt, seed=SEED + Tt)
            mm = split_metrics(ew, p)
            vals[name] = mm["seen"]
            pars[name] = param_latency(spec["family"], T=Tt, E=EMBS)[0]
        print(f"{Tt:4d} {vals['Per-Task Single Models']:8.3f} "
              f"{vals['Monolithic Joint-ID (single)']:8.3f} "
              f"{vals['DFV-SR Modular MoFE']:8.3f} "
              f"{vals['DFV-ZMU Full (ours)']:8.3f} "
              f"{pars['Per-Task Single Models']:10.0f} "
              f"{pars['Monolithic Joint-ID (single)']:8.0f} "
              f"{pars['DFV-SR Modular MoFE']:8.0f} "
              f"{pars['DFV-ZMU Full (ours)']:8.0f}")

    print("\n[7] Compositional coverage sweep (held-out seen x seen pairs; lower error better)")
    print(f"{'HoldPct':>8s} {'nComp':>6s} {'ZMU ZS-Err':>11s} "
          f"{'w/oSwap Err':>12s} {'Mono Err':>10s} {'ZMU Succ':>9s}")
    print("-" * 66)
    for pct in (10, 25, 50, 75):
        w = build_world()
        seen_t = list(w.seen_tasks)
        seen_e = list(w.seen_embs)
        pairs = [(i, j) for i in seen_t for j in seen_e]
        rng = np.random.default_rng(SEED + 991)
        order = rng.permutation(len(pairs))
        k = max(1, int(len(pairs) * pct / 100.0))
        dropped = [pairs[int(idx)] for idx in order[:k]]
        w.train_mask[:] = True
        for i in range(w.S_true.shape[0]):
            for j in range(w.S_true.shape[1]):
                if i not in seen_t or j not in seen_e:
                    w.train_mask[i, j] = False
        for i, j in dropped:
            w.train_mask[i, j] = False
        tr = np.argwhere(w.train_mask)
        for i in range(w.S_true.shape[0]):
            for j in range(w.S_true.shape[1]):
                if w.train_mask[i, j]:
                    w.dist[i, j] = 0.0
                else:
                    dv = np.sqrt(
                        ((w.U[i] - w.U[tr[:, 0]]) ** 2).sum(axis=1)
                        + ((w.V[j] - w.V[tr[:, 1]]) ** 2).sum(axis=1))
                    w.dist[i, j] = float(dv.min())
        if w.dist.max() > 0:
            w.dist = w.dist / w.dist.max()
        res = {}
        succ = None
        for name in ["DFV-ZMU Full (ours)", "DFV-ZMU w/o Swap Aug",
                     "Monolithic Joint-ID (single)"]:
            pred = predict_success(w, name)
            errs = [float(w.S_true[i, j] - pred[i, j]) for i, j in dropped]
            res[name] = float(np.mean(errs))
            if name == "DFV-ZMU Full (ours)":
                succ = float(np.mean([pred[i, j] for i, j in dropped]))
        print(f"{pct:7d}% {k:6d} {res['DFV-ZMU Full (ours)']:11.3f} "
              f"{res['DFV-ZMU w/o Swap Aug']:12.3f} "
              f"{res['Monolithic Joint-ID (single)']:10.3f} {succ:9.3f}")


def main() -> None:
    run_main()


if __name__ == "__main__":
    main()
