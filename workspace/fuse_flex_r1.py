#!/usr/bin/env python3
"""FUSE-Flex-GNN: sensor-fusion reliability calibration and uncertainty-gated generalization for Geo-Flex control."""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.ndimage import distance_transform_edt

SEED = 20261230
G = 8
MODS = ["lidar", "depth", "prior", "tactile"]
TAU_CONFLICT = 0.7
GATE_KAPPA = 0.8
TAU_FPR = 0.05

ENVS = {
    "S0_nominal": dict(bias=[0, 0, 0, 0], sigma=[0.5, 0.8, 0.4, 1.0],
                       csig=[0.15, 0.25, 0.12, 0.30], prior="same"),
    "S1_lidar_degrade": dict(bias=[3.0, 0, 0, 0], sigma=[2.5, 0.8, 0.4, 1.0],
                             csig=[1.0, 0.25, 0.12, 0.30], prior="same"),
    "S2_depth_degrade": dict(bias=[0, -3.0, 0, 0], sigma=[0.5, 2.5, 0.4, 1.0],
                             csig=[0.15, 1.0, 0.12, 0.30], prior="same"),
    "S3_prior_stale": dict(bias=[0, 0, 2.5, 0], sigma=[0.5, 0.8, 2.0, 1.0],
                           csig=[0.15, 0.25, 1.2, 0.30], prior="shift"),
    "T0_multi_bias": dict(bias=[3.5, -3.5, 0, 3.0], sigma=[2.5, 2.5, 0.4, 2.5],
                          csig=[1.0, 1.0, 0.12, 0.8], prior="same"),
    "T1_stale_prior": dict(bias=[0, 0, 3.0, 0], sigma=[0.5, 0.8, 2.0, 1.0],
                           csig=[0.15, 0.25, 1.5, 0.30], prior="shift"),
    "T2_dropout_clutter": dict(bias=[0, 0, 0, 0], sigma=[1.0, 1.2, 0.6, 1.2],
                               csig=[0.3, 0.4, 0.2, 0.4], prior="noise",
                               dropout=0.4, clutter=True),
    "T3_new_robot": dict(bias=[0, 0, 0, 0], sigma=[0.5, 0.8, 0.4, 1.0],
                         csig=[0.15, 0.25, 0.12, 0.30], prior="same"),
    "T4_missing_two": dict(bias=[0, 0, 0, 0], sigma=[0.5, 0.8, 0.4, 1.0],
                           csig=[0.15, 0.25, 0.12, 0.30], prior="same",
                           missing=[1, 2]),
    "T5_missing_noisy": dict(bias=[0, 0, 0, 0], sigma=[1.2, 0.8, 0.4, 1.5],
                             csig=[0.4, 0.25, 0.12, 0.5], prior="same",
                             missing=[1, 2]),
    "T6_lidar_dropout": dict(bias=[0, 0, 0, 0], sigma=[0.5, 0.8, 0.4, 1.0],
                             csig=[0.15, 0.25, 0.12, 0.30], prior="same",
                             missing=[0]),
    "T7_missing_stale": dict(bias=[0, 0, 0.5, 0], sigma=[1.5, 0.8, 1.0, 1.0],
                             csig=[0.5, 0.25, 0.6, 0.30], prior="shift",
                             missing=[0]),
}
SRC_ENVS = ["S0_nominal", "S1_lidar_degrade", "S2_depth_degrade", "S3_prior_stale"]
TGT_ENVS = ["T0_multi_bias", "T1_stale_prior", "T2_dropout_clutter",
            "T3_new_robot", "T4_missing_two", "T5_missing_noisy",
            "T6_lidar_dropout", "T7_missing_stale"]


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def gen_scene(rng: np.random.Generator, clutter: bool = False):
    occ = np.zeros((G, G), dtype=bool)
    nrect = int(rng.integers(4, 8) if clutter else rng.integers(2, 5))
    for _ in range(nrect):
        w = int(rng.integers(1, 4))
        h = int(rng.integers(1, 4))
        x = int(rng.integers(0, G - w + 1))
        y = int(rng.integers(0, G - h + 1))
        occ[x:x + w, y:y + h] = True
    if (~occ).sum() < 12:
        occ[:3, :3] = False
    free = (~occ).astype(float)
    clear = distance_transform_edt(free)
    return occ.astype(float), clear


def make_scene(rng: np.random.Generator, env: str, robot_radius: Optional[float] = None):
    cfg = ENVS[env]
    clutter = cfg.get("clutter", False)
    occ, clear = gen_scene(rng, clutter=clutter)
    if cfg.get("prior", "same") == "same":
        pr_occ, pr_clear = occ.copy(), clear.copy()
    elif cfg.get("prior") == "shift":
        pr_occ, pr_clear = gen_scene(rng, clutter=clutter)
    else:
        flip = rng.random((G, G)) < 0.25
        pr_occ = np.where(flip, 1.0 - occ, occ)
        pr_clear = np.clip(clear + rng.normal(0, 1.0, (G, G)), 0, None)
    P, C = [], []
    for m in range(4):
        src_occ = pr_occ if m == 2 else occ
        src_clear = pr_clear if m == 2 else clear
        logit = 5.0 * (2.0 * src_occ - 1.0) + cfg["bias"][m] + rng.normal(0, cfg["sigma"][m], (G, G))
        if m == 3:
            w = np.exp(-clear / 1.5)
            logit = (1 - w) * 0.0 + w * logit + rng.normal(0, 0.8, (G, G))
        pm = sigmoid(logit)
        cm = src_clear + rng.normal(0, cfg["csig"][m], (G, G))
        if cfg.get("dropout", 0) > 0:
            drop = rng.random((G, G)) < cfg["dropout"]
            pm = np.where(drop, 0.5, pm)
            cm = np.where(drop, 0.0, cm)
        P.append(np.clip(pm, 0, 1))
        C.append(np.clip(cm, 0, 6))
    for m in cfg.get("missing", []):
        P[m] = np.full((G, G), 0.5)
        C[m] = np.zeros((G, G))
    if robot_radius is None:
        if env == "T3_new_robot":
            robot_radius = rng.uniform(2.1, 2.6)
        else:
            robot_radius = rng.uniform(0.5, 2.0)
    return dict(occ=occ, clear=clear, P=np.stack(P), C=np.stack(C),
                r=robot_radius, env=env)


def scene_descriptor(sample: Dict) -> np.ndarray:
    P, C = sample["P"], sample["C"]
    M = P.shape[0]
    sharp_node = np.abs(2.0 * P - 1.0)
    out = []
    for m in range(M):
        pm = P[m]
        idx = [k for k in range(M) if k != m]
        w = sharp_node[idx]
        wsum = w.sum(0)
        other_p = (w * np.stack([P[k] for k in idx])).sum(0) / (wsum + 1e-9)
        peer_inf = np.clip(wsum / (wsum + 0.5), 0.0, 1.0)
        agree = float(np.mean(1.0 - peer_inf * np.abs(pm - other_p)))
        sharp = float(np.mean(sharp_node[m]))
        other_c = (w * np.stack([C[k] for k in idx])).sum(0) / (wsum + 1e-9)
        agree_c_node = 1.0 - peer_inf * np.minimum(1.0, np.abs(C[m] - other_c) / 3.0)
        agree_c = float(np.mean(agree_c_node))
        out.append([1.0, np.log(sharp + 1e-3), np.log(agree + 1e-3), np.log(agree_c + 1e-3)])
    return np.asarray(out)


def reliability_skill(sample: Dict) -> np.ndarray:
    occ = sample["occ"].reshape(-1)
    clear = sample["clear"].reshape(-1)
    P = sample["P"].reshape(4, -1)
    C = sample["C"].reshape(4, -1)
    out = []
    for m in range(4):
        skill_occ = 1.0 - 4.0 * float(np.mean((P[m] - occ) ** 2))
        skill_clr = 1.0 - min(1.0, float(np.mean((C[m] - clear) ** 2)) / 4.0)
        out.append(0.7 * skill_occ + 0.3 * skill_clr)
    return np.clip(np.asarray(out), 0.05, 1.0)


def fit_reliability(samples: List[Dict]) -> np.ndarray:
    X, Y = [], []
    for s in samples:
        X.append(scene_descriptor(s))
        t = np.clip(reliability_skill(s), 0.06, 0.98)
        Y.append(np.log(t / (1.0 - t)))
    X = np.concatenate(X)
    Y = np.concatenate(Y)
    return np.linalg.solve(X.T @ X + 0.1 * np.eye(X.shape[1]), X.T @ Y)


def predict_reliability(sample: Dict, w: np.ndarray) -> np.ndarray:
    z = scene_descriptor(sample) @ w
    return np.clip(1.0 / (1.0 + np.exp(-z)), 0.05, 1.0)


def fuse_ds(P: np.ndarray, C: np.ndarray, rho: np.ndarray, temper: float = TAU_CONFLICT):
    M, N = P.shape
    r = rho[:, None] * P
    s = rho[:, None] * (1.0 - P)
    u = np.clip(1.0 - rho[:, None] + 0.0 * P, 0.0, 1.0)
    rf, sf, uf = r[0].copy(), s[0].copy(), u[0].copy()
    conflict = np.zeros(N)
    for m in range(1, M):
        r2, s2, u2 = r[m], s[m], u[m]
        K = rf * s2 + sf * r2
        conflict = np.maximum(conflict, K)
        den = np.clip(1.0 - K, 1e-6, None)
        rn = (rf * r2 + rf * u2 + uf * r2) / den
        sn = (sf * s2 + sf * u2 + uf * s2) / den
        un = uf * u2 / den
        tot = rn + sn + un + 1e-9
        rf, sf, uf = rn / tot, sn / tot, un / tot
    r_lin = (rho[:, None] * P).sum(0) / rho.sum()
    s_lin = (rho[:, None] * (1.0 - P)).sum(0) / rho.sum()
    gamma = np.clip(temper * conflict, 0.0, 0.85)
    rf = (1.0 - gamma) * rf + gamma * r_lin
    sf = (1.0 - gamma) * sf + gamma * s_lin
    uf = np.clip(1.0 - rf - sf, 0.0, 1.0)
    wsum = rho.sum()
    cf = (rho[:, None] * C).sum(0) / wsum
    var = (rho[:, None] * (C - cf[None]) ** 2).sum(0) / wsum
    cu = np.sqrt(var + 0.05 / (wsum + 1e-6))
    u_ep = np.clip(uf + 0.5 * conflict + 0.25 * (1.0 - float(rho.mean())), 0.0, 1.0)
    return rf, sf, uf, cf, cu, u_ep


EDGES = []
for _i in range(G):
    for _j in range(G):
        for _di, _dj in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            _ni, _nj = _i + _di, _j + _dj
            if 0 <= _ni < G and 0 <= _nj < G:
                EDGES.append((_i * G + _j, _ni * G + _nj))
EDGES = np.asarray(EDGES)
DEG = np.zeros(G * G)
for _a, _b in EDGES:
    DEG[_a] += 1.0
    DEG[_b] += 1.0
A = np.zeros((G * G, G * G))
for _a, _b in EDGES:
    A[_a, _b] = 1.0
    A[_b, _a] = 1.0
A += np.eye(G * G)
A_norm = A / A.sum(1, keepdims=True)
EDGE_LEN = np.array([np.linalg.norm(np.array([a // G, a % G]) - np.array([b // G, b % G])) / np.sqrt(2.0)
                     for a, b in EDGES])


def node_fields(sample: Dict, mode: str, rel_w: Optional[np.ndarray] = None,
                static_rho: Optional[np.ndarray] = None):
    P = sample["P"].reshape(4, -1)
    C = sample["C"].reshape(4, -1)
    r = sample["r"]
    if mode == "lidar":
        rf = P[0].copy()
        sf = 1.0 - rf
        uf = np.zeros_like(rf)
        cf = C[0].copy()
        cu = np.full_like(cf, 0.05)
        u_ep = np.zeros_like(rf)
    elif mode == "mean":
        rf = P.mean(0)
        sf = 1.0 - rf
        uf = np.zeros_like(rf)
        cf = C.mean(0)
        cu = C.std(0)
        u_ep = 0.25 * P.std(0)
    elif mode in ("weighted", "static", "static_ds"):
        rho = static_rho
        if mode == "weighted":
            rf = (rho[:, None] * P).sum(0) / rho.sum()
            sf = 1.0 - rf
            uf = np.zeros_like(rf)
            cf = (rho[:, None] * C).sum(0) / rho.sum()
            cu = np.sqrt((rho[:, None] * (C - cf[None]) ** 2).sum(0) / rho.sum())
            u_ep = 0.25 * P.std(0)
        elif mode == "static":
            rf, sf, uf, cf, cu = fuse_ds(P, C, rho, temper=0.0)[:5]
            u_ep = np.zeros_like(rf)
        else:
            rf, sf, uf, cf, cu, u_ep = fuse_ds(P, C, rho, temper=TAU_CONFLICT)
    elif mode in ("ours", "ours_no_temper"):
        rho = predict_reliability(sample, rel_w)
        temper = TAU_CONFLICT if mode == "ours" else 0.0
        rf, sf, uf, cf, cu, u_ep = fuse_ds(P, C, rho, temper=temper)
    elif mode == "oracle":
        rho = reliability_skill(sample)
        rf, sf, uf, cf, cu, u_ep = fuse_ds(P, C, rho, temper=TAU_CONFLICT)
    else:
        raise ValueError(mode)
    p_occ = rf + 0.5 * uf
    margin = cf - r
    snr = np.clip(margin / (cu + 0.25), -4.0, 4.0) / 4.0
    X = np.stack([
        rf, sf, uf, p_occ, cf / 4.0, margin / 3.0, cu, u_ep,
        np.full_like(cf, r / 3.0), snr,
    ], axis=1)
    return X, u_ep, cu


def edge_labels(sample: Dict) -> np.ndarray:
    occ = sample["occ"].reshape(-1)
    clear = sample["clear"].reshape(-1)
    i, j = EDGES[:, 0], EDGES[:, 1]
    return ((occ[i] < 0.5) & (occ[j] < 0.5) &
            (np.minimum(clear[i], clear[j]) >= sample["r"])).astype(float)


def scene_to_features(sample: Dict, mode: str, rel_w: Optional[np.ndarray] = None,
                      static_rho: Optional[np.ndarray] = None):
    X0, u_ep, cu = node_fields(sample, mode, rel_w, static_rho)
    X1 = A_norm @ X0
    X2 = A_norm @ X1
    i, j = EDGES[:, 0], EDGES[:, 1]

    def pair(Z):
        a, b = Z[i], Z[j]
        return np.concatenate([a + b, np.abs(a - b)], axis=1)

    E = np.concatenate([pair(X0), pair(X1), pair(X2), EDGE_LEN[:, None]], axis=1)
    y = edge_labels(sample)
    u_edge = (0.6 * 0.5 * (u_ep[i] + u_ep[j]) +
              0.4 * np.clip(0.5 * (cu[i] + cu[j]) / (1.0 + 0.5 * (cu[i] + cu[j])), 0.0, 1.0))
    return E, y, u_edge


def build_dataset(samples: List[Dict], mode: str, rel_w, static_rho):
    Es, ys, us, env_ids = [], [], [], []
    for s in samples:
        E, y, u = scene_to_features(s, mode, rel_w, static_rho)
        Es.append(E)
        ys.append(y)
        us.append(u)
        env_ids.append(np.full(len(y), SRC_ENVS.index(s["env"]) if s["env"] in SRC_ENVS else 0))
    return np.concatenate(Es), np.concatenate(ys), np.concatenate(us), np.concatenate(env_ids)


class EdgeMLP:
    def __init__(self, D: int, H: int = 24, seed: int = 0, lr: float = 0.01, wd: float = 1e-4):
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, np.sqrt(2.0 / D), (D, H))
        self.b1 = np.zeros(H)
        self.W2 = rng.normal(0, np.sqrt(2.0 / H), H)
        self.b2 = 0.0
        self.lr = lr
        self.wd = wd
        self.t = 0
        self.m = {k: np.zeros_like(v) for k, v in self._params().items()}
        self.v = {k: np.zeros_like(v) for k, v in self._params().items()}

    def _params(self):
        return dict(W1=self.W1, b1=self.b1, W2=self.W2, b2=np.array(self.b2))

    def logits(self, E: np.ndarray) -> np.ndarray:
        pre = E @ self.W1 + self.b1
        h = np.maximum(pre, 0.0)
        return h @ self.W2 + self.b2

    def fit(self, E: np.ndarray, y: np.ndarray, epochs: int = 25):
        N = len(y)
        for _ in range(epochs):
            pre = E @ self.W1 + self.b1
            h = np.maximum(pre, 0.0)
            z = h @ self.W2 + self.b2
            p = sigmoid(z)
            dz = (p - y) / N
            gW2 = h.T @ dz + self.wd * self.W2
            gb2 = float(dz.sum())
            dh = dz[:, None] * self.W2[None, :]
            dpre = dh * (pre > 0)
            gW1 = E.T @ dpre + self.wd * self.W1
            gb1 = dpre.sum(0)
            self._adam(dict(W1=gW1, b1=gb1, W2=gW2, b2=gb2))
        return self

    def _adam(self, grads, b1=0.9, b2=0.999, eps=1e-8):
        self.t += 1
        for k, g in grads.items():
            self.m[k] = b1 * self.m[k] + (1.0 - b1) * g
            self.v[k] = b2 * self.v[k] + (1.0 - b2) * g * g
            step = self.lr * (self.m[k] / (1.0 - b1 ** self.t)) / (np.sqrt(self.v[k] / (1.0 - b2 ** self.t)) + eps)
            if k == "b2":
                self.b2 = float(self.b2 - step)
            else:
                setattr(self, k, getattr(self, k) - step)


def auroc(y: np.ndarray, s: np.ndarray) -> float:
    order = np.argsort(s)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(len(s))
    npos = float(y.sum())
    nneg = float(len(y) - npos)
    if npos == 0 or nneg == 0:
        return 0.5
    return float((ranks[y == 1].sum() - npos * (npos - 1) / 2.0) / (npos * nneg))


def edge_metrics(y: np.ndarray, p: np.ndarray, tau: float) -> Dict[str, float]:
    acc = p >= tau
    tp = float(((acc) & (y == 1)).sum())
    fp = float(((acc) & (y == 0)).sum())
    fn = float(((~acc) & (y == 1)).sum())
    tn = float(((~acc) & (y == 0)).sum())
    tpr = tp / max(tp + fn, 1.0)
    fpr = fp / max(fp + tn, 1.0)
    prec = tp / max(tp + fp, 1.0)
    f1 = 2.0 * prec * tpr / max(prec + tpr, 1e-9)
    return dict(auroc=auroc(y, p), fpr=fpr, tpr=tpr, f1=f1, acc=(tp + tn) / max(tp + fp + fn + tn, 1.0))


def bfs_path(adj: List[List[int]], start: int, goal: int) -> Optional[List[int]]:
    q = deque([start])
    prev = {start: None}
    while q:
        u = q.popleft()
        if u == goal:
            path = []
            while u is not None:
                path.append(u)
                u = prev[u]
            return path[::-1]
        for v in adj[u]:
            if v not in prev:
                prev[v] = u
                q.append(v)
    return None


def shortest_path(edge_mask: np.ndarray, start: int, goal: int) -> Optional[List[int]]:
    adj: List[List[int]] = [[] for _ in range(G * G)]
    for k, (a, b) in enumerate(EDGES):
        if edge_mask[k]:
            adj[a].append(b)
            adj[b].append(a)
    return bfs_path(adj, start, goal)


def scene_endpoints(sample: Dict) -> Tuple[int, int]:
    occ = sample["occ"].reshape(-1)
    free_idx = np.where(occ < 0.5)[0]
    if len(free_idx) < 2:
        return 0, 0
    coords = np.stack([free_idx // G, free_idx % G], axis=1)
    start = int(free_idx[np.argmin(coords.sum(1) + 0.01 * coords[:, 1])])
    goal = int(free_idx[np.argmax(coords.sum(1) - 0.01 * coords[:, 0])])
    if start == goal:
        goal = int(free_idx[np.argmax(np.abs(coords - coords[0]).sum(1))])
    return start, goal


def feasible_endpoints(y: np.ndarray) -> Optional[Tuple[int, int]]:
    adj: List[List[int]] = [[] for _ in range(G * G)]
    for k, (a, b) in enumerate(EDGES):
        if y[k] > 0.5:
            adj[int(a)].append(int(b))
            adj[int(b)].append(int(a))
    seen = set()
    best_comp: List[int] = []
    for u in range(G * G):
        if u in seen or not adj[u]:
            continue
        comp, q = [], deque([u])
        seen.add(u)
        while q:
            x = q.popleft()
            comp.append(x)
            for v in adj[x]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        if len(comp) > len(best_comp):
            best_comp = comp
    if len(best_comp) < 2:
        return None
    def farthest(src: int):
        dist = {src: 0}
        q = deque([src])
        while q:
            x = q.popleft()
            for v in adj[x]:
                if v not in dist:
                    dist[v] = dist[x] + 1
                    q.append(v)
        return max(dist, key=dist.get)
    a = farthest(best_comp[0])
    b = farthest(a)
    return a, b


def path_success_rate(samples: List[Dict], scores_and_labels, tau: float, kappa: float = 0.0):
    found = 0
    success = 0
    feasible = 0
    edge_pos = {}
    for k, (a, b) in enumerate(EDGES):
        edge_pos[(int(a), int(b))] = k
        edge_pos[(int(b), int(a))] = k
    for sample, (logit, y, u) in zip(samples, scores_and_labels):
        p = sigmoid(logit - kappa * u) if kappa > 0 else sigmoid(logit)
        dedges = (p >= tau)
        gt_edges = (y > 0.5)
        endpoints = feasible_endpoints(y)
        if endpoints is None:
            continue
        start, goal = endpoints
        feasible += 1
        pred_path = shortest_path(dedges, start, goal)
        if pred_path is None:
            continue
        found += 1
        ok = True
        for a, b in zip(pred_path[:-1], pred_path[1:]):
            k = edge_pos[(a, b)]
            if y[k] < 0.5:
                ok = False
                break
        if ok:
            success += 1
    if feasible == 0:
        return dict(feasible=0, found=0.0, success=0.0)
    return dict(feasible=feasible, found=found / feasible, success=success / feasible)


def make_list(envs: List[str], n: int, seed: int) -> List[Dict]:
    rng = np.random.default_rng(seed)
    out = []
    for e in envs:
        for _ in range(n):
            out.append(make_scene(rng, e))
    return out


def eval_mode(mode: str, rel_w: np.ndarray, static_rho: np.ndarray,
              train_samples: List[Dict], val_samples: List[Dict],
              test_by_env: Dict[str, List[Dict]], kappa: float = 0.0):
    E, y, _, _ = build_dataset(train_samples, mode, rel_w, static_rho)
    mu = E.mean(0)
    sd = np.maximum(E.std(0), 0.10)
    En = (E - mu) / sd
    model = EdgeMLP(En.shape[1])
    model.fit(En, y, epochs=25)

    def predict(samples):
        out = []
        for s in samples:
            E2, y2, u2 = scene_to_features(s, mode, rel_w, static_rho)
            logit = model.logits((E2 - mu) / sd)
            out.append((logit, y2, u2))
        return out

    val_pred = predict(val_samples)
    val_logits = np.concatenate([x[0] for x in val_pred])
    val_y = np.concatenate([x[1] for x in val_pred])
    val_u = np.concatenate([x[2] for x in val_pred])
    val_p = sigmoid(val_logits - kappa * val_u) if kappa > 0 else sigmoid(val_logits)
    tau = float(np.quantile(val_p[val_y == 0], 1.0 - TAU_FPR))
    result = {"tau": tau}
    val_dict = edge_metrics(val_y, val_p, tau)
    result["val"] = val_dict
    for env, samples in test_by_env.items():
        preds = predict(samples)
        logits = np.concatenate([x[0] for x in preds])
        yy = np.concatenate([x[1] for x in preds])
        uu = np.concatenate([x[2] for x in preds])
        pp = sigmoid(logits - kappa * uu) if kappa > 0 else sigmoid(logits)
        m = edge_metrics(yy, pp, tau)
        ps = path_success_rate(samples, preds, tau, kappa=kappa)
        m.update(path_found=ps["found"], path_success=ps["success"], feasible=ps["feasible"])
        result[env] = m
    return result


def main():
    train_samples = make_list(SRC_ENVS, 30, 1)
    val_samples = make_list(SRC_ENVS, 10, 2)
    test_by_env = {e: make_list([e], 25, 200 + i) for i, e in enumerate(TGT_ENVS)}
    rel_w = fit_reliability(train_samples)
    static_rho = np.clip(np.mean([reliability_skill(s) for s in train_samples], axis=0), 0.05, 1.0)
    print("=" * 78)
    print("FUSE-Flex-GNN (Round 1 / after Geo-Flex-GNN R7)")
    print("=" * 78)
    print(f"source envs: {SRC_ENVS}")
    print(f"target envs: {TGT_ENVS}")
    print(f"reliability logit model weights: {np.round(rel_w, 3)}")
    print(f"static source reliability: {np.round(static_rho, 3)}")

    print("\n[1] Unlabeled target reliability prediction (mean rho over 20 scenes)")
    for e in SRC_ENVS + TGT_ENVS:
        ss = make_list([e], 20, 555)
        true = np.mean([reliability_skill(s) for s in ss], axis=0)
        pred = np.mean([predict_reliability(s, rel_w) for s in ss], axis=0)
        mae = float(np.mean(np.abs(true - pred)))
        print(f"  {e:20s} true={np.round(true,2)} pred={np.round(pred,2)} MAE={mae:.3f}")

    configs = [
        ("lidar", "B0 LiDAR-only", 0.0, "lidar"),
        ("mean", "B1 mean fusion", 0.0, "mean"),
        ("weighted", "B2 static weighted", 0.0, "weighted"),
        ("static_ds", "B3 static DS+temper", 0.0, "static_ds"),
        ("ours", "FUSE-Flex (full)", GATE_KAPPA, "ours"),
        ("ours", "FUSE-Flex (no gate)", 0.0, "ours"),
        ("ours_no_temper", "Abl. no conflict temper", GATE_KAPPA, "ours_no_temper"),
        ("oracle", "Oracle fusion", GATE_KAPPA, "oracle"),
    ]
    all_results = {}
    for mode, label, kappa, key in configs:
        res = eval_mode(mode, rel_w, static_rho, train_samples, val_samples,
                        test_by_env, kappa=kappa)
        all_results[label] = res

    print("\n[2] Edge-level generalization (threshold calibrated on source val to FPR<=5%)")
    header = f"{'policy':28s} {'AUROC':>6s} {'FPR':>6s} {'TPR':>6s} {'F1':>6s} {'pathSucc':>9s}"
    print(header)
    print("-" * len(header))
    labels = [c[1] for c in configs]
    for label in labels:
        res = all_results[label]
        # macro average over target envs
        au = np.mean([res[e]["auroc"] for e in TGT_ENVS])
        fpr = np.mean([res[e]["fpr"] for e in TGT_ENVS])
        tpr = np.mean([res[e]["tpr"] for e in TGT_ENVS])
        f1 = np.mean([res[e]["f1"] for e in TGT_ENVS])
        feas = sum(res[e]["feasible"] for e in TGT_ENVS)
        ps = sum(res[e]["path_success"] * res[e]["feasible"] for e in TGT_ENVS) / max(feas, 1)
        print(f"{label:28s} {au:6.3f} {fpr:6.3f} {tpr:6.3f} {f1:6.3f} {ps:9.3f}")

    print("\n[3] Per-target detail (FUSE-Flex full, kappa=%.2f)" % GATE_KAPPA)
    print(f"{'env':20s} {'AUROC':>6s} {'FPR':>6s} {'TPR':>6s} {'F1':>6s} {'found':>6s} {'succ':>6s} {'nFeas':>5s}")
    for e in TGT_ENVS:
        r = all_results["FUSE-Flex (full)"][e]
        print(f"{e:20s} {r['auroc']:6.3f} {r['fpr']:6.3f} {r['tpr']:6.3f} {r['f1']:6.3f} "
              f"{r['path_found']:6.3f} {r['path_success']:6.3f} {r['feasible']:5d}")

    print("\n[4] Per-target AUROC / TPR comparison")
    print(f"{'env':20s}" + "".join(f" {name[:14]:>16s}" for name in ["B0 LiDAR-only", "B3 static DS+temper", "FUSE-Flex (full)", "Oracle fusion"]))
    for e in TGT_ENVS:
        cells = []
        for label in ["B0 LiDAR-only", "B3 static DS+temper", "FUSE-Flex (full)", "Oracle fusion"]:
            r = all_results[label][e]
            cells.append(f"{r['auroc']:.2f}/{r['tpr']:.2f}".rjust(16))
        print(f"{e:20s}" + "".join(cells))

    print("\n[5] Ablation: uncertainty gate kappa (FUSE-Flex, target macro average)")
    for k in [0.0, 0.8, 1.6, 3.2, 4.8]:
        res = eval_mode("ours", rel_w, static_rho, train_samples, val_samples,
                        test_by_env, kappa=k)
        au = np.mean([res[e]["auroc"] for e in TGT_ENVS])
        fpr = np.mean([res[e]["fpr"] for e in TGT_ENVS])
        tpr = np.mean([res[e]["tpr"] for e in TGT_ENVS])
        feas = sum(res[e]["feasible"] for e in TGT_ENVS)
        ps = sum(res[e]["path_success"] * res[e]["feasible"] for e in TGT_ENVS) / max(feas, 1)
        print(f"  kappa={k:4.1f} AUROC={au:.3f} FPR={fpr:.3f} TPR={tpr:.3f} pathSucc={ps:.3f}")

    print("\n[6] Fusion occupancy Brier error on target envs")
    for mode, label in [("lidar", "LiDAR-only"), ("mean", "mean"), ("weighted", "static weighted"),
                        ("ours", "FUSE-Flex"), ("oracle", "oracle")]:
        errs = []
        for e in TGT_ENVS:
            ss = test_by_env[e]
            for s in ss:
                X, _, _ = node_fields(s, mode, rel_w, static_rho)
                occ = s["occ"].reshape(-1)
                errs.append(float(np.mean(np.abs(X[:, 3] - occ))))
        print(f"  {label:20s} MAE={np.mean(errs):.4f}")


if __name__ == "__main__":
    main()
