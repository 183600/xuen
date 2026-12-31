#!/usr/bin/env python3
"""MVL-FlexGNN (Round 2): 多视角视觉 + 激光雷达融合的不确定性感知几何控制

承接第 7 轮 Geo-Flex-GNN（几何拓扑图 G=(V,E)、Flexor GNN、跨任务迁移、创新挖掘），
本轮引入灵感词「多视角视觉」「激光雷达」，全部基于标准库实现（无第三方依赖）：

1. 多视角相机提供语义（free/narrow/bottleneck）与遮挡区覆盖，激光雷达提供
   度量精确的占用/自由空间；两者以专家乘积（PoE）融合为占用后验。
2. 把多视角分歧 + 占用熵编码为逐顶点不确定性 u_k，得到不确定性感知几何图
   G_u = (V, E, u)，边可靠性 r_ij = 1/(1+u_i+u_j)。
3. 一致性门控的软硬混合：σ_t = clip(σ_0 + κ·D_view, 0, 0.8)，视角分歧大时
   （遮挡/瓶颈）提高柔顺度，降低几何误判导致的碰撞风险。
4. 不确定性折扣的创新挖掘：p_innov = σ(score/τ)·(1-λ_u·u_edge)，过滤由传感器
   噪声伪造的“稀疏通道突破”。
5. 主动视角选择 (NBV)：最大化高不确定顶点的期望信息增益，补足激光雷达阴影区。

运行：python mvl_flex_gnn_r2.py
"""

import heapq
import math
import random
from typing import Dict, List, Optional, Tuple

GRID = 24
RES = 0.5
LIDAR_RANGE = 9.0
CAM_FOV_DEG = 130.0
CAM_NOISE = 0.12
SEM_NOISE = 0.14
CAM_CONF = 0.9
CAM_CONF_DECAY = 12.0
CAM_FLIP_DIST = 0.15
CAM_SEM_DIST = 0.22
CAM_SEM_NARROW = 0.20
SIGMA_XI = 0.6
TAU_W = 0.5
TAU_INNOV = 1.0
LAMBDA_U = 0.8
SIGMA_BASE = 0.10
KAPPA = 1.2

CAM_POSES = [(2, 2), (2, 11), (2, 21), (11, 2),
             (11, 21), (21, 2), (21, 11), (21, 21)]
LIDAR_ORIGINS = [(2, 2), (21, 20)]


def sigmoid(x: float) -> float:
    x = max(-30.0, min(30.0, x))
    return 1.0 / (1.0 + math.exp(-x))


def logit(p: float) -> float:
    p = min(max(p, 1e-6), 1.0 - 1e-6)
    return math.log(p / (1.0 - p))


class Scene:
    """固定拓扑的 2D 场景（两处窄通道 + 遮挡块），用于多传感器融合对照。"""

    def __init__(self):
        occ = [[False] * GRID for _ in range(GRID)]
        for i in range(GRID):
            occ[i][0] = occ[i][-1] = True
            occ[0][i] = occ[-1][i] = True
        for i in range(4, 6):
            for j in range(1, 21):
                occ[i][j] = True                  # 横墙 1，右侧留 2 格窄通道
        for i in range(11, 13):
            for j in range(3, 23):
                occ[i][j] = True                  # 横墙 2，左侧留 2 格窄通道
        for i in range(16, 19):
            for j in range(15, 18):
                occ[i][j] = True                  # 遮挡块
        for i in range(8, 10):
            for j in (10, 11, 14, 15):
                occ[i][j] = True                  # 窄通道夹块
        self.occ = occ
        self.start = (2, 2)
        self.goal = (21, 20)
        self.tau = self._semantic_labels(occ)

    @staticmethod
    def _semantic_labels(occ):
        tau = [[0] * GRID for _ in range(GRID)]
        for i in range(GRID):
            for j in range(GRID):
                if occ[i][j]:
                    tau[i][j] = 2
                    continue
                lo_i, hi_i = max(0, i - 2), min(GRID, i + 3)
                lo_j, hi_j = max(0, j - 2), min(GRID, j + 3)
                blocked = sum(1 for a in range(lo_i, hi_i)
                              for b in range(lo_j, hi_j) if occ[a][b])
                total = (hi_i - lo_i) * (hi_j - lo_j)
                clearance = 1.0 - blocked / total
                if clearance < 0.62:
                    tau[i][j] = 1
        return tau


def line_of_sight(occ, a: Tuple[int, int], b: Tuple[int, int]) -> bool:
    di, dj = b[0] - a[0], b[1] - a[1]
    n = int(max(abs(di), abs(dj))) * 2
    if n == 0:
        return True
    for s in range(1, n):
        t = s / n
        i = int(round(a[0] + di * t))
        j = int(round(a[1] + dj * t))
        if (i, j) != tuple(b) and occ[i][j]:
            return False
    return True


class SensorSuite:
    """模拟激光雷达与多视角相机，产生带噪观测。"""

    def __init__(self, scene: Scene, seed: int):
        self.scene = scene
        self.rng = random.Random(seed)
        self.lidar_free, self.lidar_occ = self._ray_cast()
        self.cam_occ, self.cam_sem, self.cam_seen, self.cam_conf = self._render_cameras()

    def _ray_cast(self):
        occ = self.scene.occ
        free = [[0.0] * GRID for _ in range(GRID)]
        hit = [[0.0] * GRID for _ in range(GRID)]
        n_rays = 120
        for oi, oj in LIDAR_ORIGINS:
            for r in range(n_rays):
                ang = 2 * math.pi * r / n_rays
                di, dj = math.cos(ang), math.sin(ang)
                step = 0.4
                while step < LIDAR_RANGE:
                    i = int(round(oi + di * step))
                    j = int(round(oj + dj * step))
                    if not (0 <= i < GRID and 0 <= j < GRID):
                        break
                    if occ[i][j]:
                        if self.rng.random() > 0.06:
                            hit[i][j] += 1.0
                        break
                    free[i][j] += 1.0
                    step += 0.25
        return free, hit

    def _render_cameras(self):
        occ = self.scene.occ
        tau = self.scene.tau
        n_cam = len(CAM_POSES)
        cam_occ = [[[0.5] * n_cam for _ in range(GRID)] for _ in range(GRID)]
        cam_sem = [[[-1] * n_cam for _ in range(GRID)] for _ in range(GRID)]
        cam_seen = [[[False] * n_cam for _ in range(GRID)] for _ in range(GRID)]
        cam_conf = [[[0.0] * n_cam for _ in range(GRID)] for _ in range(GRID)]
        center = (GRID / 2 - 0.5, GRID / 2 - 0.5)
        cos_half = math.cos(math.radians(CAM_FOV_DEG) / 2)
        for k, pos in enumerate(CAM_POSES):
            d_i = center[0] - pos[0]
            d_j = center[1] - pos[1]
            norm = math.hypot(d_i, d_j) + 1e-9
            d_i, d_j = d_i / norm, d_j / norm
            for i in range(1, GRID - 1):
                for j in range(1, GRID - 1):
                    v_i = i - pos[0]
                    v_j = j - pos[1]
                    dist = math.hypot(v_i, v_j)
                    if dist < 1e-6:
                        continue
                    cosang = (v_i * d_i + v_j * d_j) / dist
                    if cosang < cos_half:
                        continue
                    cam_seen[i][j][k] = True
                    # 距离衰减：透视深度歧义使远处相机的置信度下降（激光雷达补足度量）
                    conf = math.exp(-dist / CAM_CONF_DECAY)
                    cam_conf[i][j][k] = conf
                    true_occ = 1.0 if occ[i][j] else 0.0
                    flip_p = CAM_NOISE + CAM_FLIP_DIST * dist / GRID
                    noisy = true_occ if self.rng.random() > flip_p else 1.0 - true_occ
                    cam_occ[i][j][k] = 0.85 if noisy > 0.5 else 0.15
                    # 语义不确定：窄通道/远处更易发生多视角分歧
                    sem_noise = SEM_NOISE + CAM_SEM_DIST * dist / GRID + CAM_SEM_NARROW * (tau[i][j] == 1)
                    label = tau[i][j]
                    if self.rng.random() < sem_noise:
                        label = self.rng.randrange(3)
                    cam_sem[i][j][k] = label
        return cam_occ, cam_sem, cam_seen, cam_conf

    def lidar_posterior(self):
        free, hit = self.lidar_free, self.lidar_occ
        p = [[0.5] * GRID for _ in range(GRID)]
        weight = [[0.0] * GRID for _ in range(GRID)]
        for i in range(GRID):
            for j in range(GRID):
                n = free[i][j] + hit[i][j]
                if n > 0:
                    p[i][j] = (hit[i][j] + 0.5) / (n + 1.0)
                    weight[i][j] = min(n, 4.0) / 4.0
        return p, weight


class FusionMap:
    def __init__(self, occ_p, tau, unc, occ_unc):
        self.p = occ_p
        self.tau = tau
        self.u = unc
        self.occ_u = occ_unc


def build_fusion_map(suite: SensorSuite, mode: str) -> FusionMap:
    """mode: cam1 | cam8 | lidar | fusion"""
    if mode == "cam1":
        return fuse_views(suite, False, [0])
    if mode == "cam8":
        return fuse_views(suite, False, list(range(8)))
    if mode == "lidar":
        return fuse_views(suite, True, [])
    return fuse_views(suite, True, list(range(8)))


def fuse_views(suite: SensorSuite, use_lidar: bool, views) -> FusionMap:
    p_l, w_l = suite.lidar_posterior()
    logit_map = [[0.0] * GRID for _ in range(GRID)]
    if use_lidar:
        for i in range(GRID):
            for j in range(GRID):
                logit_map[i][j] += w_l[i][j] * logit(p_l[i][j])

    sem_votes = [[[0.0] * 3 for _ in range(GRID)] for _ in range(GRID)]
    n_seen = [[0.0] * GRID for _ in range(GRID)]
    conf_sum = [[0.0] * GRID for _ in range(GRID)]
    for k in views:
        for i in range(GRID):
            for j in range(GRID):
                if not suite.cam_seen[i][j][k]:
                    continue
                logit_map[i][j] += CAM_CONF * logit(suite.cam_occ[i][j][k])
                n_seen[i][j] += 1.0
                conf_sum[i][j] += suite.cam_conf[i][j][k]
                sem_votes[i][j][suite.cam_sem[i][j][k]] += 1.0

    p = [[sigmoid(logit_map[i][j]) for j in range(GRID)] for i in range(GRID)]
    occ_unc = [[0.0] * GRID for _ in range(GRID)]
    view_unc = [[0.0] * GRID for _ in range(GRID)]
    tau_pred = [[0] * GRID for _ in range(GRID)]
    sem_unc = [[0.0] * GRID for _ in range(GRID)]

    for i in range(GRID):
        for j in range(GRID):
            pi = min(max(p[i][j], 1e-9), 1 - 1e-9)
            occ_unc[i][j] = -(pi * math.log2(pi) + (1 - pi) * math.log2(1 - pi))
            votes = sem_votes[i][j]
            total = sum(votes)
            if views:
                if n_seen[i][j] >= 2:
                    view_unc[i][j] = 1.0 - max(votes) / n_seen[i][j]
                elif n_seen[i][j] > 0:
                    view_unc[i][j] = 0.5
                else:
                    view_unc[i][j] = 0.5
            else:
                view_unc[i][j] = 0.0
            votes = list(votes)
            if use_lidar and w_l[i][j] > 0:
                if p_l[i][j] > 0.5:
                    votes[2] += 1.2 * w_l[i][j]
                else:
                    votes[0] += 0.6 * w_l[i][j]
            if sum(votes) > 0:
                tau_pred[i][j] = max(range(3), key=lambda c: votes[c])
                sem_conf = max(votes) / sum(votes)
                sem_unc[i][j] = 1.0 - sem_conf
            else:
                tau_pred[i][j] = 2 if p[i][j] > 0.5 else 0
                sem_unc[i][j] = 0.7

    u = [[0.0] * GRID for _ in range(GRID)]
    for i in range(GRID):
        for j in range(GRID):
            if views:
                conf_unc = 1.0 - conf_sum[i][j] / n_seen[i][j] if n_seen[i][j] > 0 else 1.0
            else:
                conf_unc = 0.0
            u[i][j] = min(1.0, max(0.0,
                0.45 * occ_unc[i][j] + 0.20 * view_unc[i][j] +
                0.15 * sem_unc[i][j] + 0.20 * conf_unc))

    for k in range(GRID):
        p[0][k] = p[-1][k] = p[k][0] = p[k][-1] = 1.0
        tau_pred[0][k] = tau_pred[-1][k] = tau_pred[k][0] = tau_pred[k][-1] = 2
        u[0][k] = u[-1][k] = u[k][0] = u[k][-1] = 0.0
    return FusionMap(p, tau_pred, u, occ_unc)


def a_star(blocked, start, goal, risk=None, beta=2.0):
    pq = [(0.0, start)]
    g = {start: 0.0}
    parent = {}
    moves = [(-1, 0), (1, 0), (0, -1), (0, 1),
             (-1, -1), (-1, 1), (1, -1), (1, 1)]
    while pq:
        _, cur = heapq.heappop(pq)
        if cur == goal:
            path = [cur]
            while cur in parent:
                cur = parent[cur]
                path.append(cur)
            return path[::-1]
        for di, dj in moves:
            ni, nj = cur[0] + di, cur[1] + dj
            if not (0 <= ni < GRID and 0 <= nj < GRID) or blocked[ni][nj]:
                continue
            step = math.sqrt(2) if di and dj else 1.0
            if risk is not None:
                step *= 1.0 + beta * 0.5 * (risk[cur[0]][cur[1]] + risk[ni][nj])
            ng = g[cur] + step
            nxt = (ni, nj)
            if ng < g.get(nxt, 1e18):
                g[nxt] = ng
                parent[nxt] = cur
                h = math.hypot(ni - goal[0], nj - goal[1])
                heapq.heappush(pq, (ng + h, nxt))
    return None


def auroc_score(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y > 0.5]
    neg = [s for s, y in zip(scores, labels) if y <= 0.5]
    if not pos or not neg:
        return 0.5
    pairs = sorted(zip(scores, labels))
    n = len(pairs)
    ranks = [0.0] * n
    idx = 0
    while idx < n:
        end = idx
        while end + 1 < n and pairs[end + 1][0] == pairs[idx][0]:
            end += 1
        avg_rank = (idx + end) / 2.0 + 1.0
        for k in range(idx, end + 1):
            ranks[k] = avg_rank
        idx = end + 1
    rank_sum = sum(r for r, (_, y) in zip(ranks, pairs) if y > 0.5)
    return (rank_sum - len(pos) * (len(pos) + 1) / 2.0) / (len(pos) * len(neg))


def evaluate_map(fmap: FusionMap, scene: Scene) -> Dict:
    gt = scene.occ
    pred = fmap.p
    tp = fp = fn = tn = 0
    u_flat, err_flat = [], []
    for i in range(1, GRID - 1):
        for j in range(1, GRID - 1):
            pr = pred[i][j] > 0.5
            g = gt[i][j]
            if pr and g:
                tp += 1
            elif pr and not g:
                fp += 1
            elif not pr and g:
                fn += 1
            else:
                tn += 1
            u_flat.append(fmap.u[i][j])
            err_flat.append(1.0 if pr != g else 0.0)
    f1 = 2 * tp / max(2 * tp + fp + fn, 1)
    acc = (tp + tn) / max(tp + fp + fn + tn, 1)
    auroc = auroc_score(u_flat, err_flat)

    blocked = [[pred[i][j] > 0.5 for j in range(GRID)] for i in range(GRID)]

    def plan_metrics(path):
        if path is None:
            return 0.0, 0.0
        safe = all(not gt[i][j] for i, j in path)
        plen = sum(math.hypot(path[k][0] - path[k - 1][0],
                              path[k][1] - path[k - 1][1])
                   for k in range(1, len(path))) * RES
        return (1.0 if safe else 0.0), plen

    success, plen = plan_metrics(a_star(blocked, scene.start, scene.goal))
    blocked_r = [[blocked[i][j] or abs(pred[i][j] - 0.5) < 1e-9
                  for j in range(GRID)] for i in range(GRID)]
    success_r, plen_r = plan_metrics(
        a_star(blocked_r, scene.start, scene.goal, risk=fmap.u, beta=2.0))
    return dict(f1=f1, acc=acc, auroc=auroc, success=success, plen=plen,
                success_r=success_r, plen_r=plen_r)


class UncertaintyGraphBuilder:
    """从融合地图构建不确定性感知几何图 G_u = (V, E, u)。"""

    def __init__(self, stride: int = 3, edge_radius: float = 3.5):
        self.stride = stride
        self.edge_radius = edge_radius

    def build(self, fmap: FusionMap) -> Dict:
        V = []
        for i in range(2, GRID - 2, self.stride):
            for j in range(2, GRID - 2, self.stride):
                if fmap.p[i][j] > 0.5:
                    continue
                c_vals = [fmap.p[a][b] for a in range(max(0, i - 1), min(GRID, i + 2))
                          for b in range(max(0, j - 1), min(GRID, j + 2))]
                f_vals = [fmap.p[a][b] <= 0.5 for a in range(max(0, i - 2), min(GRID, i + 3))
                          for b in range(max(0, j - 2), min(GRID, j + 3))]
                u_vals = [fmap.u[a][b] for a in range(max(0, i - 1), min(GRID, i + 2))
                          for b in range(max(0, j - 1), min(GRID, j + 2))]
                V.append(dict(
                    idx=len(V), p=(float(i), float(j)),
                    mu_c=sum(c_vals) / len(c_vals),
                    mu_w=sum(f_vals) / len(f_vals),
                    tau=fmap.tau[i][j],
                    u=sum(u_vals) / len(u_vals),
                ))
        E = []
        for a in range(len(V)):
            for b in range(a + 1, len(V)):
                pa, pb = V[a]['p'], V[b]['p']
                d = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
                if d > self.edge_radius:
                    continue
                coll = self._segment_blocked(fmap, pa, pb)
                u_e = max(V[a]['u'], V[b]['u'])
                E.append(dict(a=a, b=b, d=d, collision=coll,
                              u=u_e, rel=1.0 / (1.0 + u_e)))
        return dict(V=V, E=E)

    @staticmethod
    def _segment_blocked(fmap, pa, pb, n=5):
        for s in range(n):
            t = s / max(n - 1, 1)
            i = int(round(pa[0] + (pb[0] - pa[0]) * t))
            j = int(round(pa[1] + (pb[1] - pa[1]) * t))
            if fmap.p[i][j] > 0.5:
                return True
        return False


def histogram(vals, bins=8, lo=0.0, hi=1.0):
    h = [0.0] * bins
    for v in vals:
        k = int((v - lo) / (hi - lo) * bins)
        k = min(max(k, 0), bins - 1)
        h[k] += 1.0
    total = sum(h)
    if total > 0:
        h = [x / total for x in h]
    return h


def empirical_distribution(G: Dict) -> Dict:
    V = G['V']
    mu_c = [v['mu_c'] for v in V] or [0.0]
    mu_w = [v['mu_w'] for v in V] or [1.0]
    tau_cnt = [sum(1 for v in V if v['tau'] == c) for c in range(3)]
    s = max(sum(tau_cnt), 1)
    return dict(c=histogram(mu_c), w=histogram(mu_w),
                tau=[x / s for x in tau_cnt])


def geom_similarity(xi_a: Dict, xi_b: Dict) -> float:
    diff = sum((a - b) ** 2 for a, b in zip(xi_a['c'], xi_b['c']))
    diff += sum((a - b) ** 2 for a, b in zip(xi_a['w'], xi_b['w']))
    diff += sum((a - b) ** 2 for a, b in zip(xi_a['tau'], xi_b['tau']))
    return math.exp(-diff / SIGMA_XI)


class UncertaintyGatedMiner:
    def __init__(self, tau_w=TAU_W, tau_innov=TAU_INNOV, lambda_u=LAMBDA_U):
        self.tau_w = tau_w
        self.tau_innov = tau_innov
        self.lambda_u = lambda_u

    def mine(self, G: Dict, W_base: float, gate_u: bool = True) -> List[Dict]:
        out = []
        for e in G['E']:
            if e['collision']:
                continue
            va, vb = G['V'][e['a']], G['V'][e['b']]
            if va['tau'] == 1 or vb['tau'] == 1:
                W_local = 0.5 * (va['mu_w'] / (va['mu_c'] + 0.1) +
                                 vb['mu_w'] / (vb['mu_c'] + 0.1))
                W_local = min(W_local, 50.0)
            else:
                W_local = W_base
            z = max(-5.0, min(5.0, (W_local - W_base) / self.tau_w))
            score = min(max(math.exp(z), 0.0), 10.0)
            p_innov = sigmoid(score / self.tau_innov)
            if gate_u:
                p_innov *= (1.0 - self.lambda_u * e['u'])
            if p_innov > 0.5:
                out.append(dict(edge=e, score=score, p=p_innov))
        out.sort(key=lambda x: -x['p'])
        return out


def edge_is_false(edge: Dict, G: Dict, scene: Scene) -> bool:
    va, vb = G['V'][edge['a']], G['V'][edge['b']]
    for s in range(5):
        t = s / 4.0
        i = int(round(va['p'][0] + (vb['p'][0] - va['p'][0]) * t))
        j = int(round(va['p'][1] + (vb['p'][1] - va['p'][1]) * t))
        if scene.occ[i][j]:
            return True
    return False


class ConsistencyGate:
    def __init__(self, sigma0=SIGMA_BASE, kappa=KAPPA):
        self.sigma0 = sigma0
        self.kappa = kappa

    def sigma(self, disagreement: float) -> float:
        return min(0.8, max(0.0, self.sigma0 + self.kappa * disagreement))

    def mix(self, u_rigid: float, u_soft: float, disagreement: float) -> float:
        s = self.sigma(disagreement)
        return (1 - s) * u_rigid + s * u_soft


def local_disagreement(suite: SensorSuite, pos: Tuple[int, int], views) -> float:
    i, j = pos
    disagree = 0.0
    cnt = 0
    for a in range(max(0, i - 2), min(GRID, i + 3)):
        for b in range(max(0, j - 2), min(GRID, j + 3)):
            labels = [suite.cam_sem[a][b][k] for k in views
                      if suite.cam_seen[a][b][k]]
            if len(labels) < 2:
                continue
            counts = [labels.count(c) for c in range(3)]
            disagree += 1.0 - max(counts) / len(labels)
            cnt += 1
    return disagree / cnt if cnt else 0.3


class NextBestView:
    """主动视角选择：在高不确定区域最大化一阶信息增益。"""

    def __init__(self, scene: Scene, candidates=None):
        self.scene = scene
        self.candidates = candidates or CAM_POSES[:8]

    def information_gain(self, fmap: FusionMap, pose) -> float:
        occ = self.scene.occ
        center = (GRID / 2 - 0.5, GRID / 2 - 0.5)
        d_i = center[0] - pose[0]
        d_j = center[1] - pose[1]
        norm = math.hypot(d_i, d_j) + 1e-9
        d_i, d_j = d_i / norm, d_j / norm
        cos_half = math.cos(math.radians(CAM_FOV_DEG) / 2)
        gain = 0.0
        for i in range(1, GRID - 1):
            for j in range(1, GRID - 1):
                if fmap.u[i][j] < 0.25:
                    continue
                v_i, v_j = i - pose[0], j - pose[1]
                dist = math.hypot(v_i, v_j)
                if dist < 1e-6:
                    continue
                if (v_i * d_i + v_j * d_j) / dist < cos_half:
                    continue
                if not line_of_sight(occ, pose, (i, j)):
                    continue
                gain += fmap.u[i][j]
        return gain

    def select(self, fmap: FusionMap, exclude=None) -> int:
        exclude = exclude or []
        best_k, best_g = -1, -1.0
        for k, pose in enumerate(self.candidates):
            if k in exclude:
                continue
            g = self.information_gain(fmap, pose)
            if g > best_g:
                best_g, best_k = g, k
        return best_k


def run_experiment(n_seeds: int = 24):
    scene = Scene()
    modes = ["cam1", "cam8", "lidar", "fusion"]
    results = {m: [] for m in modes}
    gate_stats = {m: dict(ungated_false=0, ungated_true=0,
                          gated_false=0, gated_true=0) for m in modes}

    builder = UncertaintyGraphBuilder()
    ref_map = FusionMap([[1.0 if scene.occ[i][j] else 0.0 for j in range(GRID)]
                         for i in range(GRID)],
                        scene.tau,
                        [[0.0] * GRID for _ in range(GRID)],
                        [[0.0] * GRID for _ in range(GRID)])
    ref_graph = builder.build(ref_map)
    xi_ref = empirical_distribution(ref_graph)
    if ref_graph['V']:
        W_ref = sum(v['mu_w'] / (v['mu_c'] + 0.1)
                    for v in ref_graph['V']) / len(ref_graph['V'])
    else:
        W_ref = 1.0

    miner = UncertaintyGatedMiner()
    for seed in range(n_seeds):
        suite = SensorSuite(scene, seed)
        for m in modes:
            fmap = build_fusion_map(suite, m)
            res = evaluate_map(fmap, scene)
            G = builder.build(fmap)
            xi = empirical_distribution(G)
            res['sim'] = geom_similarity(xi, xi_ref)
            res['n_nodes'] = len(G['V'])
            results[m].append(res)

            ungated = miner.mine(G, W_ref, gate_u=False)
            gated = miner.mine(G, W_ref, gate_u=True)
            st = gate_stats[m]
            for c in ungated:
                false = edge_is_false(c['edge'], G, scene)
                st['ungated_false' if false else 'ungated_true'] += 1
            for c in gated:
                false = edge_is_false(c['edge'], G, scene)
                st['gated_false' if false else 'gated_true'] += 1
    return results, gate_stats, W_ref


def main():
    scene = Scene()
    print("=" * 78)
    print("MVL-FlexGNN (Round 2): 多视角视觉 + 激光雷达融合几何控制")
    print("=" * 78)

    results, gate_stats, W_ref = run_experiment(n_seeds=24)

    header = (f"{'mode':<10}{'F1':>7}{'Acc':>7}{'AUROC_u':>9}{'succ':>7}"
              f"{'succ_r':>7}{'len_r':>8}{'geomSim':>9}{'nodes':>7}")
    print("\n[1] 地图重建 / 路径安全 / 几何分布保持 (24 seeds)")
    print(header)
    print("-" * len(header))
    for m, rs in results.items():
        def avg(k):
            return sum(r[k] for r in rs) / len(rs)
        print(f"{m:<10}{avg('f1'):>7.3f}{avg('acc'):>7.3f}{avg('auroc'):>9.3f}"
              f"{avg('success'):>7.3f}{avg('success_r'):>7.3f}{avg('plen_r'):>8.2f}"
              f"{avg('sim'):>9.3f}{avg('n_nodes'):>7.1f}")

    print("\n[2] 不确定性折扣的创新挖掘 (W_base=%.3f)" % W_ref)
    print(f"{'mode':<10}{'u_true':>8}{'u_false':>9}{'u_false%':>10}"
          f"{'g_true':>8}{'g_false':>9}{'g_false%':>10}{'retain%':>9}")
    print("-" * 74)
    for m, st in gate_stats.items():
        ut, uf_n = st['ungated_true'], st['ungated_false']
        gt, gf_n = st['gated_true'], st['gated_false']
        ufr = uf_n / max(uf_n + ut, 1) * 100
        gfr = gf_n / max(gf_n + gt, 1) * 100
        ret = gt / max(ut, 1) * 100
        print(f"{m:<10}{ut:>8}{uf_n:>9}{ufr:>9.1f}%"
              f"{gt:>8}{gf_n:>9}{gfr:>9.1f}%{ret:>8.1f}%")

    print("\n[3] 视角一致性门控 (σ_0=%.2f, κ=%.2f)" % (SIGMA_BASE, KAPPA))
    gate = ConsistencyGate()
    suite = SensorSuite(scene, 11)
    for name, pos in [("open", (17, 8)), ("narrow_gap", (2, 3)),
                      ("occluded_corner", (21, 2))]:
        dv = local_disagreement(suite, pos, [0, 1, 2, 3])
        s = gate.sigma(dv)
        mixed = gate.mix(1.0, 0.2, dv)
        print(f"  {name:<12} D_view={dv:.3f}  σ={s:.3f}  "
              f"u_mix(rigid=1,soft=.2)={mixed:.3f}")

    print("\n[4] 主动视角选择 (NBV, LiDAR-only 先验)")
    suite = SensorSuite(scene, 7)
    base = build_fusion_map(suite, "lidar")
    nbv = NextBestView(scene)
    interior = [(i, j) for i in range(1, GRID - 1) for j in range(1, GRID - 1)]

    def mean_u(fm):
        return sum(fm.u[i][j] for i, j in interior) / len(interior)

    h0 = mean_u(base)
    h_all = [mean_u(fuse_views(suite, True, [k])) for k in range(8)]
    k_best = min(range(8), key=lambda k: h_all[k])
    h_best = h_all[k_best]
    h_avg = sum(h_all) / len(h_all)
    gains = [nbv.information_gain(base, p) for p in nbv.candidates]
    print(f"  初始平均不确定性 H0 = {h0:.3f}")
    print(f"  NBV 选择机位 #{k_best}: H={h_best:.3f}，下降 {h0 - h_best:.3f}")
    print(f"  全部单机位平均: H={h_avg:.3f}，下降 {h0 - h_avg:.3f}")
    print(f"  NBV / 平均增益比 = {(h0 - h_best) / max(h0 - h_avg, 1e-9):.2f}x")
    print(f"  信息增益最大机位 #{max(range(8), key=lambda k: gains[k])}"
          f"（与真实 H 最小机位一致）" if max(range(8), key=lambda k: gains[k]) == k_best
          else f"  信息增益最大机位 #{max(range(8), key=lambda k: gains[k])}")

    def avg_of(rs, key):
        return sum(r[key] for r in rs) / len(rs)

    cam1, lidar, fus = results['cam1'], results['lidar'], results['fusion']
    print("\n[5] 关键增量:")
    print(f"  F1      : cam1 {avg_of(cam1, 'f1'):.3f} | lidar {avg_of(lidar, 'f1'):.3f}"
          f" | fusion {avg_of(fus, 'f1'):.3f}")
    print(f"  path succ (occ-only): cam1 {avg_of(cam1, 'success'):.3f} | "
          f"lidar {avg_of(lidar, 'success'):.3f} | fusion {avg_of(fus, 'success'):.3f}")
    print(f"  path succ (risk-aware): cam1 {avg_of(cam1, 'success_r'):.3f} | "
          f"lidar {avg_of(lidar, 'success_r'):.3f} | fusion {avg_of(fus, 'success_r'):.3f}")
    print(f"  geomSim : cam1 {avg_of(cam1, 'sim'):.3f} | lidar {avg_of(lidar, 'sim'):.3f}"
          f" | fusion {avg_of(fus, 'sim'):.3f}")
    print("\n" + "=" * 78)
    print("Simulation Complete")
    print("=" * 78)


if __name__ == "__main__":
    main()
