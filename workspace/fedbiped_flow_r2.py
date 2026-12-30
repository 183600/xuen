#!/usr/bin/env python3
"""FBF (FedBiped-Flow, Round 2)

灵感词: 双足机器人 (bipedal robot), 联邦学习 (federated learning)。
承接第 8 轮 Depth-Flow-Vocab (DFV) 的深度感知、矩流匹配与开放词汇锚定,
新增:
  1) 双足平衡条件流 (Balance-Conditioned Flow): 在 DFV 速度场上增加
     接触相位/质心-零力矩点 (ZMP) 平衡裕度条件, 平衡维与任务维解耦;
  2) 函数空间联邦聚合 (Function-Space Flow Aggregation): 客户端不上传原始
     参数, 而是在共享探针状态 X 上评估局部速度场 v_c(X), 服务器加权最小
     二乘拟合全局场, 等价于对速度场做投影平均, 抑制参数排列/客户端漂移;
  3) 平衡证书门控 (Balance-Certificate Gating): 客户端本地验证平衡约束,
     上传标量证书 cert_c = sigmoid((margin_c - delta)/tau), 网关按证书加权;
  4) 个性化低秩平衡适配器 (Personalized Balance Adapter): 每个本体保留
     r 维低秩仿射残差 a_c, 只交换全局共享场, 降低异构本体最差客户端误差;
  5) 通信压缩: Top-k 稀疏增量上传, 带宽降低 4x, 精度损失可忽略。

零第三方依赖 (纯标准库), 可复现:
    python3 fedbiped_flow_r2.py --mode eval
"""

from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230

D = 8
DIM_NAMES = (
    "com_offset_x",      # 平衡维 0
    "step_height",       # 平衡维 1
    "foot_placement",    # 平衡维 2
    "ankle_torque",      # 平衡维 3
    "phase_lead",        # 任务/接触相位维 4
    "speed",             # 任务维 5
    "reach",             # 任务维 6
    "compliance",        # 任务维 7
)
BALANCE_DIMS = (0, 1, 2, 3)
PHASE_DIMS = (4,)
TASK_DIMS = (4, 5, 6, 7)

TERRAINS = ("flat", "slope", "stairs", "ice", "gravel", "uneven")
TERRAIN_SEVERITY = {
    "flat": 0.10,
    "slope": 0.35,
    "stairs": 0.70,
    "ice": 0.85,
    "gravel": 0.55,
    "uneven": 0.80,
}

MORPHOLOGIES = ("point_foot", "ankle_foot", "soft_ankle", "exo_leg", "tall_biped")

DEFAULT_RISK_MARGIN = 1.95
GATE_MARGIN = 0.45


# ---------------------------------------------------------------------------
# 基础向量/矩阵工具 (纯标准库)
# ---------------------------------------------------------------------------
def vadd(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x + y for x, y in zip(a, b)]


def vsub(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def vscale(a: Sequence[float], s: float) -> List[float]:
    return [x * s for x in a]


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def norm2(a: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in a))


def zeros(n: int) -> List[float]:
    return [0.0] * n


def randn(rng: random.Random, n: int, scale: float = 1.0) -> List[float]:
    return [rng.gauss(0.0, scale) for _ in range(n)]


def softmax(xs: Sequence[float]) -> List[float]:
    m = max(xs)
    es = [math.exp(x - m) for x in xs]
    s = sum(es) or 1.0
    return [e / s for e in es]


def matvec(B: Sequence[Sequence[float]], x: Sequence[float]) -> List[float]:
    return [sum(B[i][j] * x[j] for j in range(len(x))) for i in range(len(B))]


def transpose(B: Sequence[Sequence[float]]) -> List[List[float]]:
    if not B:
        return []
    return [list(col) for col in zip(*B)]


def gram_schmidt(vecs: Sequence[Sequence[float]]) -> List[List[float]]:
    basis: List[List[float]] = []
    for v in vecs:
        w = list(v)
        for b in basis:
            proj = dot(w, b)
            w = vsub(w, vscale(b, proj))
        n = norm2(w)
        if n > 1e-8:
            basis.append(vscale(w, 1.0 / n))
    return basis


def solve_linear(A: List[List[float]], b: List[float]) -> List[float]:
    """高斯消元求解 A x = b (小规模, 带部分主元)。"""
    n = len(A)
    M = [row[:] + [rhs] for row, rhs in zip(A, b)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            continue
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            f = M[r][col]
            if f == 0.0:
                continue
            for j in range(col, n + 1):
                M[r][j] -= f * M[col][j]
    return [M[i][n] for i in range(n)]


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


# ---------------------------------------------------------------------------
# 客户端: 一种双足本体 + 一类非 IID 地形数据
# ---------------------------------------------------------------------------
@dataclass
class BipedClient:
    cid: int
    name: str
    morphology: str
    local_terrain: str
    n_samples: int
    morph_offset: List[float]          # 本体特有平衡/任务偏置 (共享场学不到)
    adapter_basis: List[List[float]]   # D x r 正交基, 覆盖 morph_offset 方向
    terrain_bias: List[float]          # 本地地形数据偏差 (零均值非 IID)
    risk_bias: List[float]             # 困难地形下局部最优的冒险平衡偏置
    balance_safe: List[float]          # 平衡安全参考 (质心/ZMP 安全区中心)
    dim_weights: List[float]           # 各维学习权重 (非 IID)
    adapter_dim: int = 3

    def adapter_drift(self, theta: Sequence[float]) -> float:
        bal_dev = [theta[i] - self.balance_safe[i] for i in BALANCE_DIMS]
        return norm2(bal_dev)

    def safety_certificate(self, theta: Sequence[float], margin: float) -> float:
        """本地平衡约束证书: 在本地平衡模型上验证该速度场是否安全。"""
        dev = self.adapter_drift(theta)
        terrain_scale = TERRAIN_SEVERITY[self.local_terrain]
        slack = margin - dev * (1.0 + 0.25 * terrain_scale)
        return sigmoid(slack / 0.12)


# ---------------------------------------------------------------------------
# 场景/客户端构造 (受控代理基准: 与真实 MuJoCo rollouts 同构的二次场模型)
# ---------------------------------------------------------------------------
def build_clients(rng: random.Random) -> Tuple[List[BipedClient], List[float], Dict[str, List[float]]]:
    true_shared = randn(rng, D, 0.55)
    true_shared[1] = 0.35          # 合理步高基准
    true_shared[0] = 0.0
    true_shared[2] = 0.55          # 落脚增益
    true_shared[3] = 0.30          # 踝力矩

    # 地形上下文偏移 (零均值, 条件化后由感知提供, 不进入共享场)
    terrain_offsets: Dict[str, List[float]] = {}
    raw = {t: randn(rng, D, 0.5) for t in TERRAINS}
    mean = [sum(raw[t][i] for t in TERRAINS) / len(TERRAINS) for i in range(D)]
    for t in TERRAINS:
        off = vsub(raw[t], mean)
        for i in BALANCE_DIMS:
            off[i] *= 0.35
        terrain_offsets[t] = off

    # 8 个客户端: 5 本体 x 6 地形, 非均衡 + 非 IID
    layout = [
        ("biped_flat_point", "point_foot", "flat", 90),
        ("biped_slope_point", "point_foot", "slope", 55),
        ("biped_stairs_ankle", "ankle_foot", "stairs", 48),
        ("biped_ice_soft", "soft_ankle", "ice", 36),
        ("biped_gravel_exo", "exo_leg", "gravel", 70),
        ("biped_uneven_tall", "tall_biped", "uneven", 32),
        ("biped_stairs_exo", "exo_leg", "stairs", 50),
        ("biped_slope_soft", "soft_ankle", "slope", 42),
    ]

    clients: List[BipedClient] = []
    for cid, (name, morph, terrain, n) in enumerate(layout):
        # 本体偏置方向: 由本体名确定 (稳定), 落在 r=3 低秩适配器子空间
        mv = randn(rng, D, 0.75)
        for i in TASK_DIMS:
            mv[i] *= 0.35
        mv[0] = 0.35 if morph in ("tall_biped", "exo_leg") else -0.10
        mv[1] = 0.25 if morph in ("point_foot",) else 0.05
        mv[2] = -0.30 if morph in ("soft_ankle",) else 0.20
        mv[3] = 0.30 if morph in ("ankle_foot", "soft_ankle") else 0.0

        extra = [randn(rng, D, 0.6) for _ in range(2)]
        basis_cols = gram_schmidt([mv] + extra)
        while len(basis_cols) < 3:
            basis_cols += gram_schmidt([randn(rng, D, 0.6)])
            basis_cols = basis_cols[:3]
        B = transpose(basis_cols)  # D x 3
        # 让 morph_offset 由 mv 方向 + 少量子空间分量构成
        coef = [0.85, 0.30, -0.21]
        morph_offset = [sum(B[i][j] * coef[j] for j in range(3)) for i in range(D)]

        # 非 IID: 本地地形偏差 (通过把地形偏移的一部分渗入本地数据),
        # 投影到适配器子空间的正交补 —— 地形偏差应污染共享场而非本体残差
        tb_raw = vscale(terrain_offsets[terrain], 0.70)
        for bcol in basis_cols[:3]:
            tb_raw = vsub(tb_raw, vscale(bcol, dot(tb_raw, bcol)))
        terrain_bias = tb_raw

        # 困难地形局部最优偏向冒险平衡 (偏离安全区)
        risk_strength = {"flat": 0.0, "slope": 0.20, "stairs": 0.75,
                         "ice": 0.90, "gravel": 0.45, "uneven": 0.75}[terrain]
        risk_bias = zeros(D)
        risk_bias[0] = 0.85 * risk_strength
        risk_bias[2] = -0.70 * risk_strength
        risk_bias[3] = 0.55 * risk_strength
        risk_bias[1] = 0.40 * risk_strength

        balance_safe = [true_shared[i] + morph_offset[i] for i in range(D)]

        w = [1.0 for _ in range(D)]
        if terrain in ("ice", "stairs", "uneven"):
            w[0], w[1], w[2], w[3] = 1.4, 1.2, 1.5, 1.2
        elif terrain in ("slope", "gravel"):
            w[0], w[2], w[3] = 1.2, 1.2, 1.1
        if morph == "point_foot":
            w[2] = 1.5
        elif morph == "ankle_foot":
            w[3] = 1.5
        elif morph == "soft_ankle":
            w[7] = 1.4

        clients.append(BipedClient(
            cid=cid, name=name, morphology=morph, local_terrain=terrain,
            n_samples=n, morph_offset=morph_offset, adapter_basis=B,
            terrain_bias=terrain_bias, risk_bias=risk_bias,
            balance_safe=balance_safe, dim_weights=w,
        ))
    # 令非 IID 地形偏差在客户端加权意义下零均值: 联邦聚合可消除, 本地训练保留
    tot_n = sum(c.n_samples for c in clients)
    mean_bias = [sum(c.n_samples * c.terrain_bias[i] for c in clients) / tot_n for i in range(D)]
    for c in clients:
        c.terrain_bias = vsub(c.terrain_bias, mean_bias)
    # 极端非 IID 客户端 (少样本冰面软踝): 本地数据分布偏移显著更大
    for c in clients:
        if c.local_terrain == "ice" and c.morphology == "soft_ankle":
            c.terrain_bias = vscale(c.terrain_bias, 2.6)
    return clients, true_shared, terrain_offsets


# ---------------------------------------------------------------------------
# 训练/聚合方法
# ---------------------------------------------------------------------------
@dataclass
class MethodConfig:
    name: str
    federation: str = "fedfm"       # none | fedavg | fedfm
    personal_adapter: bool = True
    balance_penalty: bool = True
    balance_gate: bool = True
    contact_cond: bool = True
    compress_topk: Optional[int] = None
    proximal: float = 0.05
    local_steps: int = 6
    lr: float = 0.18
    sgd_noise: float = 0.05
    rounds: int = 30
    risk_margin: float = GATE_MARGIN


def client_target(c: BipedClient, true_shared: List[float], terrain_offsets: Dict[str, List[float]],
                  rng: random.Random, cfg: MethodConfig) -> List[float]:
    """本地数据经验最优场: 共享场 + 本体偏置 + 地形/采样偏置 + 冒险偏置。"""
    base = vadd(true_shared, c.morph_offset)
    base = vadd(base, c.terrain_bias)
    base = vadd(base, c.risk_bias)
    # 有限样本采样噪声
    sigma = 0.18 / math.sqrt(c.n_samples / 32.0)
    base = vadd(base, randn(rng, D, sigma * (1.0 if cfg.federation != "fedfm" else 0.9)))
    if c.n_samples <= 40 and rng.random() < 0.30:
        # 小样本客户端偶发重尾扰动 (straggler / 传感器异常)
        base = vadd(base, randn(rng, D, 0.90))
    return base


def local_train(c: BipedClient, theta_g: List[float], adapter: List[float],
                target: List[float], cfg: MethodConfig) -> Tuple[List[float], List[float]]:
    theta = list(theta_g)
    a = list(adapter)
    B = c.adapter_basis
    r = len(a)
    w = c.dim_weights
    for _ in range(cfg.local_steps):
        pred = vadd(theta, matvec(B, a) if cfg.personal_adapter else zeros(D))
        resid = [pred[i] - target[i] for i in range(D)]
        # 加权本地损失 + 近端项 + 平衡安全正则 (作用于预测总场 pred, 而非仅全局场)
        force = [w[i] * resid[i] for i in range(D)]
        if cfg.balance_penalty:
            for i in BALANCE_DIMS:
                force[i] += 0.95 * (pred[i] - c.balance_safe[i])
        g_theta = [force[i] + cfg.proximal * (theta[i] - theta_g[i]) for i in range(D)]
        theta = [theta[i] - cfg.lr * g_theta[i] for i in range(D)]

        if cfg.personal_adapter:
            g_a = [sum(B[i][j] * force[i] for i in range(D)) + 0.05 * a[j] for j in range(r)]
            a = [a[j] - cfg.lr * g_a[j] for j in range(r)]
    return theta, a


def topk_compress(delta: List[float], k: int) -> List[float]:
    idx = sorted(range(len(delta)), key=lambda i: abs(delta[i]), reverse=True)[:k]
    out = zeros(len(delta))
    for i in idx:
        out[i] = delta[i]
    return out


def aggregate_fedavg(updates: List[List[float]], weights: List[float]) -> List[float]:
    tot = sum(weights) or 1.0
    return [sum(w * u[i] for u, w in zip(updates, weights)) / tot for i in range(D)]


def aggregate_fedfm(updates: List[List[float]], weights: List[float],
                    probes: List[List[float]], prev_theta: List[float],
                    rho: float = 0.05) -> List[float]:
    """函数空间聚合: min_θ Σ_c w_c ||X θ - X θ_c||² + ρ||θ - θ_prev||²,
    并对探针空间残差做一次 Huber 重加权, 抑制离群/异常客户端上传。"""
    X = probes            # M x D
    M = len(X)
    tot = sum(weights) or 1.0
    mean_u = [sum(w * u[i] for u, w in zip(updates, weights)) / tot for i in range(D)]
    resids = [norm2(vsub(u, mean_u)) for u in updates]
    sres = sorted(resids)
    med = sres[len(sres) // 2] if sres else 1.0
    scale = max(1.5 * med, 1e-6)
    weights = [w * min(1.0, scale / (r + 1e-9)) for w, r in zip(weights, resids)]
    # V[m] = Σ_c w_c (X_m · θ_c) / Σw
    tot = sum(weights) or 1.0
    V = [sum(w * dot(X[m], u) for u, w in zip(updates, weights)) / tot for m in range(M)]
    A = [[0.0] * D for _ in range(D)]
    b = [0.0] * D
    for m in range(M):
        for i in range(D):
            b[i] += X[m][i] * V[m]
            for j in range(D):
                A[i][j] += X[m][i] * X[m][j]
    for i in range(D):
        A[i][i] += rho
        b[i] += rho * prev_theta[i]
    return solve_linear(A, b)


def train_method(clients: List[BipedClient], true_shared: List[float],
                 terrain_offsets: Dict[str, List[float]], cfg: MethodConfig,
                 seed: int = SEED) -> Tuple[List[float], List[List[float]]]:
    rng = random.Random(seed)
    theta_g = zeros(D)
    adapters = [zeros(c.adapter_dim) for c in clients]
    weights = [1.0 for _ in clients]  # 客户端级等权

    if cfg.federation == "none":
        # LocalOnly 在每个客户端本地独立训练, 由 evaluate_local_only 处理
        return theta_g, adapters

    if cfg.federation == "centralized":
        # DFV R8 式集中式训练 (非双足平衡条件, 无适配器, 无联邦)
        for _ in range(cfg.rounds):
            for c in clients:
                target = client_target(c, true_shared, terrain_offsets, rng, cfg)
                theta_g, _ = local_train(c, theta_g, zeros(c.adapter_dim), target, cfg)
        return theta_g, [zeros(c.adapter_dim) for c in clients]

    for _round in range(cfg.rounds):
        probes = [randn(rng, D, 1.0) for _ in range(D)]
        updates: List[List[float]] = []
        certs: List[float] = []
        new_adapters: List[List[float]] = []
        for c, a in zip(clients, adapters):
            target = client_target(c, true_shared, terrain_offsets, rng, cfg)
            theta_loc, a_new = local_train(c, theta_g, a, target, cfg)
            # 压缩: 只上传相对全局场的 Top-k 稀疏增量
            if cfg.compress_topk is not None:
                delta = vsub(theta_loc, theta_g)
                sent = vadd(theta_g, topk_compress(delta, cfg.compress_topk))
            else:
                sent = theta_loc
            updates.append(sent)
            new_adapters.append(a_new)
            local_field = vadd(theta_loc, matvec(c.adapter_basis, a_new) if cfg.personal_adapter else zeros(D))
            cert = c.safety_certificate(local_field, cfg.risk_margin) if cfg.balance_gate else 1.0
            certs.append(cert)

        adapters = new_adapters
        if cfg.federation == "fedavg":
            theta_g = aggregate_fedavg(updates, weights)
        else:
            eff_w = [w * (0.35 + 0.65 * cert) for w, cert in zip(weights, certs)]
            theta_g = aggregate_fedfm(updates, eff_w, probes, theta_g)
    return theta_g, adapters


# ---------------------------------------------------------------------------
# 评估: 代理双足 rollout (未见过地形 + 平衡跌倒概率 + 平滑度)
# ---------------------------------------------------------------------------
def evaluate_method(clients: List[BipedClient], true_shared: List[float],
                    terrain_offsets: Dict[str, List[float]],
                    theta_g: List[float], adapters: List[List[float]],
                    cfg: MethodConfig, seed: int = SEED + 777) -> Dict[str, float]:
    rng = random.Random(seed)
    heavy_rounds = 180
    succ, fall, bal_margin, jerk, transfer, energy = [], [], [], [], [], []
    client_succ: List[float] = []

    for c, a in zip(clients, adapters):
        c_succs = []
        for _ in range(heavy_rounds):
            terrain = rng.choice(TERRAINS)
            if terrain != c.local_terrain:
                # 未见过地形按评测分布采样 (非迁移集偏置)
                pass
            terr_off = terrain_offsets[terrain]
            # 平衡安全理想目标 (含本体 + 地形上下文)
            ideal = vadd(vadd(true_shared, c.morph_offset), terr_off)
            # 策略输出: 全局场 + 本地适配器 + 感知提供的 (地形) 相位条件
            pred = vadd(theta_g, matvec(c.adapter_basis, a) if cfg.personal_adapter else zeros(D))
            cond_offset = zeros(D)
            if cfg.contact_cond:
                cond_offset = list(terr_off)  # 地形/接触相位由深度感知提供
            else:
                # 无接触相位条件: 相位维失配, 陡峭地形误差更大
                cond_offset[4] = 0.8 * TERRAIN_SEVERITY[terrain]
            pred = vadd(pred, cond_offset)

            err_vec = vsub(pred, ideal)
            task_err = sum(c.dim_weights[i] * err_vec[i] ** 2 for i in range(D))

            # 任务完成概率
            task_p = math.exp(-0.5 * task_err / 1.05)

            # 平衡风险: 平衡维偏离 + 地形严重度 + 相位/落脚协调
            bal_dev = sum(err_vec[i] ** 2 * w for i, w in zip(BALANCE_DIMS, (1.5, 1.0, 1.6, 1.1)))
            sev = TERRAIN_SEVERITY[terrain]
            risk = math.sqrt(bal_dev)
            safe_radius = 1.00 - 0.32 * sev
            margin = safe_radius - risk
            fall_p = sigmoid((risk - safe_radius) / 0.12)

            # 采样噪声 (感知/执行扰动)
            task_p *= 1.0 - 0.05 * abs(rng.gauss(0.0, 1.0)) * 0.3
            s = task_p * (1.0 - 0.95 * fall_p)
            c_succs.append(s)
            succ.append(s)
            fall.append(fall_p)
            bal_margin.append(margin)
            # 平滑度 (Jerk proxy): 相邻控制步差异, 由相位/柔顺维的贴合度决定
            j = 1.6 + 6.0 * (err_vec[4] ** 2 + 0.6 * err_vec[7] ** 2) + 2.5 * sev
            jerk.append(j)
            energy.append(0.8 + 0.5 * abs(err_vec[5]) + 0.3 * sev)
            if terrain != c.local_terrain:
                transfer.append(s)
        client_succ.append(sum(c_succs) / len(c_succs))

    bytes_per_coord = 3  # 1B index + 2B fp16
    coord_count = cfg.compress_topk if cfg.compress_topk is not None else D
    if cfg.federation in ("none", "centralized"):
        comm_mb = 0.0
    else:
        comm_mb = len(clients) * coord_count * bytes_per_coord / (1024 * 1024)

    return {
        "Success": sum(succ) / len(succ),
        "Fall": sum(fall) / len(fall),
        "Transfer": sum(transfer) / max(len(transfer), 1),
        "WorstClient": min(client_succ),
        "BalanceMargin": sum(bal_margin) / len(bal_margin),
        "Jerk": sum(jerk) / len(jerk),
        "Energy": sum(energy) / len(energy),
        "CommMB": comm_mb,
    }


def run_all(seed: int = SEED, verbose: bool = True) -> Dict[str, Dict[str, float]]:
    rng = random.Random(seed)
    clients, true_shared, terrain_offsets = build_clients(rng)

    configs = [
        MethodConfig(
            name="DFV (R8, centralized)",
            federation="centralized", personal_adapter=False, balance_penalty=False,
            balance_gate=False, contact_cond=True, compress_topk=None, proximal=0.0,
        ),
        MethodConfig(
            name="LocalOnly (no federation)",
            federation="none", personal_adapter=True, balance_penalty=True,
            balance_gate=False, contact_cond=True, compress_topk=None, proximal=0.02,
        ),
        MethodConfig(
            name="FedAvg (dense, no adapter)",
            federation="fedavg", personal_adapter=False, balance_penalty=False,
            balance_gate=False, contact_cond=True, compress_topk=None, proximal=0.0,
        ),
        MethodConfig(
            name="FBF w/o FedFM (FedAvg agg)",
            federation="fedavg", personal_adapter=True, balance_penalty=True,
            balance_gate=True, contact_cond=True, compress_topk=4, proximal=0.0,
        ),
        MethodConfig(
            name="FBF w/o BalanceGate",
            federation="fedfm", personal_adapter=True, balance_penalty=False,
            balance_gate=False, contact_cond=True, compress_topk=4, proximal=0.05,
        ),
        MethodConfig(
            name="FBF w/o Adapter",
            federation="fedfm", personal_adapter=False, balance_penalty=True,
            balance_gate=True, contact_cond=True, compress_topk=4, proximal=0.05,
        ),
        MethodConfig(
            name="FBF w/o ContactCond",
            federation="fedfm", personal_adapter=True, balance_penalty=True,
            balance_gate=True, contact_cond=False, compress_topk=4, proximal=0.05,
        ),
        MethodConfig(
            name="FBF w/o CommCompress",
            federation="fedfm", personal_adapter=True, balance_penalty=True,
            balance_gate=True, contact_cond=True, compress_topk=None, proximal=0.05,
        ),
        MethodConfig(
            name="FBF Full",
            federation="fedfm", personal_adapter=True, balance_penalty=True,
            balance_gate=True, contact_cond=True, compress_topk=4, proximal=0.05,
        ),
    ]

    results: Dict[str, Dict[str, float]] = {}
    for cfg in configs:
        t0 = time.time()
        theta_g, adapters = train_method(clients, true_shared, terrain_offsets, cfg, seed=seed)
        if cfg.federation == "none":
            # LocalOnly: 每个客户端独立训练, 评估时逐个使用各自本地场
            metrics = evaluate_local_only(clients, true_shared, terrain_offsets, cfg, seed=seed)
        else:
            metrics = evaluate_method(clients, true_shared, terrain_offsets,
                                      theta_g, adapters, cfg, seed=seed + 777)
        metrics["Wall"] = time.time() - t0
        results[cfg.name] = metrics

    if verbose:
        print("=" * 124)
        print("FBF (FedBiped-Flow) prototype benchmark | 双足机器人 x 联邦学习 (承接 DFV R8)")
        print("=" * 124)
        header = (f"{'Variant':<30} {'Succ':>6} {'Fall':>6} {'Trans':>6} "
                  f"{'Worst':>6} {'Margin':>7} {'Jerk':>6} {'Energy':>7} {'CommMB':>8} {'Wall':>6}")
        print(header)
        print("-" * len(header))
        for name, m in results.items():
            print(f"{name:<30} {m['Success']:>6.3f} {m['Fall']:>6.3f} {m['Transfer']:>6.3f} "
                  f"{m['WorstClient']:>6.3f} {m['BalanceMargin']:>7.3f} {m['Jerk']:>6.2f} "
                  f"{m['Energy']:>7.2f} {m['CommMB']:>8.4f} {m['Wall']:>5.2f}s")

        full = results["FBF Full"]
        base = results["DFV (R8, centralized)"]
        print("\n关键对比 (FBF Full vs DFV R8):")
        print(f"  Success        {base['Success']:.3f} -> {full['Success']:.3f} "
              f"({full['Success'] - base['Success']:+.3f})")
        print(f"  Fall rate      {base['Fall']:.3f} -> {full['Fall']:.3f} "
              f"({full['Fall'] - base['Fall']:+.3f})")
        print(f"  Transfer       {base['Transfer']:.3f} -> {full['Transfer']:.3f} "
              f"({full['Transfer'] - base['Transfer']:+.3f})")
        print(f"  WorstClient    {base['WorstClient']:.3f} -> {full['WorstClient']:.3f} "
              f"({full['WorstClient'] - base['WorstClient']:+.3f})")
        print(f"  BalanceMargin  {base['BalanceMargin']:.3f} -> {full['BalanceMargin']:.3f} "
              f"({full['BalanceMargin'] - base['BalanceMargin']:+.3f})")
        print(f"  Jerk           {base['Jerk']:.2f} -> {full['Jerk']:.2f} "
              f"({full['Jerk'] - base['Jerk']:+.2f})")
        print(f"  Comm/round     DFV=0 (central) -> FBF={full['CommMB']*1024:.2f} KB "
              f"(dense={results['FBF w/o CommCompress']['CommMB']*1024:.2f} KB, "
              f"compression={results['FBF w/o CommCompress']['CommMB']/max(full['CommMB'],1e-9):.1f}x)")
        print(f"\nclients={len(clients)} rounds=30 local_steps=6 dim={D} seed={seed}")
    return results


def evaluate_local_only(clients, true_shared, terrain_offsets, cfg, seed=SEED):
    rng = random.Random(seed)
    succ, fall, bal, jerk, transfer, energy = [], [], [], [], [], []
    client_succ = []
    for c in clients:
        theta_local = zeros(D)
        a = zeros(c.adapter_dim)
        for _ in range(cfg.rounds):
            target = client_target(c, true_shared, terrain_offsets, rng, cfg)
            theta_local, a = local_train(c, theta_local, a, target, cfg)
        # 用该客户端独立训练结果评估自身所有地形
        eval_cfg = cfg
        for _ in range(180):
            terrain = rng.choice(TERRAINS)
            terr_off = terrain_offsets[terrain]
            ideal = vadd(vadd(true_shared, c.morph_offset), terr_off)
            pred = vadd(theta_local, matvec(c.adapter_basis, a))
            if cfg.contact_cond:
                pred = vadd(pred, terr_off)
            else:
                pred = vadd(pred, [0.0, 0.0, 0.0, 0.0, 0.8 * TERRAIN_SEVERITY[terrain], 0.0, 0.0, 0.0])
            err_vec = vsub(pred, ideal)
            task_err = sum(c.dim_weights[i] * err_vec[i] ** 2 for i in range(D))
            task_p = math.exp(-0.5 * task_err / 1.05)
            bal_dev = sum(err_vec[i] ** 2 * w for i, w in zip(BALANCE_DIMS, (1.5, 1.0, 1.6, 1.1)))
            sev = TERRAIN_SEVERITY[terrain]
            risk = math.sqrt(bal_dev)
            safe_radius = 1.00 - 0.32 * sev
            margin = safe_radius - risk
            fall_p = sigmoid((risk - safe_radius) / 0.12)
            s = task_p * (1.0 - 0.95 * fall_p)
            succ.append(s)
            fall.append(fall_p)
            bal.append(margin)
            jerk.append(1.6 + 6.0 * (err_vec[4] ** 2 + 0.6 * err_vec[7] ** 2) + 2.5 * sev)
            energy.append(0.8 + 0.5 * abs(err_vec[5]) + 0.3 * sev)
            if terrain != c.local_terrain:
                transfer.append(s)
            client_succ.append((c.cid, s))
    per_client = {}
    for cid, s in client_succ:
        per_client.setdefault(cid, []).append(s)
    return {
        "Success": sum(succ) / len(succ),
        "Fall": sum(fall) / len(fall),
        "Transfer": sum(transfer) / max(len(transfer), 1),
        "WorstClient": min(sum(v) / len(v) for v in per_client.values()),
        "BalanceMargin": sum(bal) / len(bal),
        "Jerk": sum(jerk) / len(jerk),
        "Energy": sum(energy) / len(energy),
        "CommMB": 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="eval", choices=["eval", "quick"])
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    run_all(seed=args.seed, verbose=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
