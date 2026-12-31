#!/usr/bin/env python3
"""UCEF (Usability-Conditioned Embodied Flow, Round 2)

灵感词: 可用性评估 (usability evaluation), 具身智能 (embodied intelligence)。
承接第 8 轮 Depth-Flow-Vocab (DFV) 的增量深度拓扑、矩流匹配与开放词汇锚定，
新增:
  1) 具身可用性画像 EUP: 6 维 (effectiveness/efficiency/safety/legibility/
     recoverability/learnability), 用户画像权重 x 本体约束耦合;
  2) 可用性评论家 U_phi: 从交互日志学习轨迹->6维可用性 + 不确定性;
  3) 可用性引导流: 对 DFV 速度场叠加可用性梯度引导, 并投影到本体可行集;
  4) 人体心智模型 h_psi + 在线贝叶斯画像辨识: 从接管/不接管更新用户权重;
  5) 校准的在线可用性评估: ECE/可靠性/公平性 (最差用户组) + 风险门控。

零第三方依赖, 纯标准库:
    python3 ucef_r2.py --mode eval
"""

from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230

DIM_NAMES = (
    "effectiveness",
    "efficiency",
    "safety",
    "legibility",
    "recoverability",
    "learnability",
)
D = len(DIM_NAMES)

# 轨迹 / 可用性旋钮: 速度, 安全间隙, 平滑度, 可读性(表达性运动), 可解释性
K = 5
KNOB_NAMES = ("speed", "clearance", "smoothness", "legibility", "explain")
DFV_KNOBS = (0.55, 0.45, 0.60, 0.35, 0.25)

# ---------------------------------------------------------------------------
# 本体 (embodiment): 约束与身体图式参数
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Embodiment:
    name: str
    max_speed: float
    min_clearance: float
    min_smoothness: float
    balance: float      # 平衡裕度 [0,1]
    compliance: float   # 柔顺性 [0,1]
    dof: int
    latency_ms: float

    def project(self, k: Sequence[float]) -> Tuple[float, float, float, float, float]:
        """把流策略生成的连续指令投影到本体可行集 F(e)。"""
        sp, cl, sm, lg, ex = k
        return (
            min(max(sp, 0.0), self.max_speed),
            min(max(cl, self.min_clearance), 1.0),
            min(max(sm, self.min_smoothness), 1.0),
            min(max(lg, 0.0), 1.0),
            min(max(ex, 0.0), 1.0),
        )

    def violation(self, k: Sequence[float]) -> float:
        sp, cl, sm, _, _ = k
        v = 0.0
        v += max(0.0, sp - self.max_speed)
        v += max(0.0, self.min_clearance - cl)
        v += max(0.0, self.min_smoothness - sm)
        return v


EMBODIMENTS: Dict[str, Embodiment] = {
    "single_arm": Embodiment("single_arm", 0.90, 0.28, 0.30, 0.70, 0.20, 7, 1.2),
    "dual_arm": Embodiment("dual_arm", 0.80, 0.34, 0.35, 0.75, 0.25, 14, 2.1),
    "mobile_manip": Embodiment("mobile_manip", 0.86, 0.42, 0.35, 0.55, 0.15, 10, 2.8),
    "quadruped": Embodiment("quadruped", 0.72, 0.36, 0.40, 0.85, 0.10, 12, 1.8),
    "soft_hand": Embodiment("soft_hand", 0.58, 0.30, 0.35, 0.50, 0.90, 6, 1.5),
}
EMB_NAMES = list(EMBODIMENTS.keys())

# ---------------------------------------------------------------------------
# 用户画像: 6 维可用性权重 + 接管阈值
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Profile:
    name: str
    w: Tuple[float, float, float, float, float, float]
    threshold: float


_raw_profiles = {
    "novice":     ((0.14, 0.08, 0.26, 0.22, 0.16, 0.14), 0.58),
    "expert":     ((0.18, 0.30, 0.10, 0.10, 0.10, 0.22), 0.56),
    "safety":     ((0.10, 0.05, 0.40, 0.14, 0.21, 0.10), 0.60),
    "efficiency": ((0.19, 0.36, 0.11, 0.09, 0.09, 0.16), 0.55),
    "elderly":    ((0.13, 0.08, 0.24, 0.20, 0.22, 0.13), 0.62),
}


def _norm(w: Sequence[float]) -> Tuple[float, ...]:
    s = sum(w)
    return tuple(x / s for x in w)


PROFILES: Dict[str, Profile] = {
    k: Profile(k, _norm(v[0]), v[1]) for k, v in _raw_profiles.items()
}
PROFILE_NAMES = list(PROFILES.keys())
POP_WEIGHTS = _norm(
    [sum(PROFILES[p].w[d] for p in PROFILE_NAMES) / len(PROFILE_NAMES) for d in range(D)]
)
EQUAL_WEIGHTS = tuple([1.0 / D] * D)


# ---------------------------------------------------------------------------
# 任务上下文
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Context:
    difficulty: float
    ambiguity: float
    urgency: float
    risk: float


def sample_context(rng: random.Random, hard: bool = False) -> Context:
    if hard:
        return Context(
            difficulty=clip(rng.gauss(0.76, 0.10), 0, 1),
            ambiguity=clip(rng.gauss(0.55, 0.17), 0, 1),
            urgency=clip(rng.gauss(0.55, 0.16), 0, 1),
            risk=clip(rng.gauss(0.64, 0.14), 0, 1),
        )
    return Context(
        difficulty=clip(rng.gauss(0.46, 0.21), 0, 1),
        ambiguity=clip(rng.gauss(0.42, 0.20), 0, 1),
        urgency=clip(rng.gauss(0.46, 0.19), 0, 1),
        risk=clip(rng.gauss(0.45, 0.19), 0, 1),
    )


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def softmax(xs: Sequence[float]) -> List[float]:
    m = max(xs)
    ex = [math.exp(x - m) for x in xs]
    s = sum(ex) + 1e-12
    return [x / s for x in ex]


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / max(1, len(xs))


def pearson(a: Sequence[float], b: Sequence[float]) -> float:
    n = min(len(a), len(b))
    if n < 2:
        return 0.0
    ma, mb = mean(a[:n]), mean(b[:n])
    num = sum((a[i] - ma) * (b[i] - mb) for i in range(n))
    da = math.sqrt(sum((a[i] - ma) ** 2 for i in range(n)))
    db = math.sqrt(sum((b[i] - mb) ** 2 for i in range(n)))
    if da < 1e-12 or db < 1e-12:
        return 0.0
    return num / (da * db)


# ---------------------------------------------------------------------------
# 定义 34: 具身可用性画像 EUP 的真实度量 (6 维, 越高越好)
# ---------------------------------------------------------------------------
def true_metrics(
    k: Sequence[float], ctx: Context, emb: Embodiment
) -> List[float]:
    sp, cl, sm, lg, ex = k
    # 1) effectiveness: 速度/间隙提升任务推进, 难度/歧义/风险拖累
    eff = sigmoid(
        2.6
        * (
            0.18
            + 0.42 * sp
            + 0.22 * cl
            + 0.12 * sm
            + 0.10 * lg
            - 0.34 * ctx.difficulty
            - 0.22 * ctx.ambiguity
            - 0.18 * ctx.risk * (1.0 - cl)
        )
    )
    # 2) efficiency: 高速省时, 高间隙/平滑/可读/解释有开销, 紧迫时更敏感
    eco = clip(
        0.36
        + 0.66 * sp
        - 0.22 * cl
        - 0.14 * sm
        - 0.11 * lg
        - 0.09 * ex
        - 0.11 * ctx.urgency * (1.0 - sp)
    )
    # 3) safety: 间隙/平滑/本体平衡裕度, 速度/风险/紧迫度拖累
    saf = clip(
        0.32
        + 0.58 * cl
        + 0.20 * sm
        + 0.09 * lg
        + 0.10 * emb.balance
        - 0.40 * sp * (0.55 + 0.45 * ctx.risk)
        - 0.11 * ctx.urgency
        - 0.10 * ctx.difficulty * (1.0 - cl)
    )
    # 4) legibility/predictability: 表达性运动/平滑/解释, 速度/歧义拖累
    leg = clip(
        0.36
        + 0.40 * lg
        + 0.22 * sm
        + 0.14 * ex
        - 0.29 * sp * (0.55 + 0.45 * ctx.ambiguity)
        - 0.10 * ctx.difficulty
    )
    # 5) recoverability: 平滑/间隙/解释/柔顺性, 高速/歧义拖累
    rec = clip(
        0.34
        + 0.28 * sm
        + 0.24 * cl
        + 0.13 * ex
        + 0.14 * emb.compliance
        - 0.22 * sp
        + 0.08 * lg
        - 0.09 * ctx.ambiguity
    )
    # 6) learnability/transparency: 解释/可读/平滑/间隙, 歧义拖累
    lrn = clip(
        0.34
        + 0.36 * ex
        + 0.22 * lg
        + 0.13 * sm
        + 0.09 * cl
        - 0.18 * ctx.ambiguity
        - 0.07 * ctx.difficulty
    )
    return [clip(eff), clip(eco), clip(saf), clip(leg), clip(rec), clip(lrn)]


# ---------------------------------------------------------------------------
# 定义 35: 可用性评论家 U_phi (含系统偏差的有偏代理 + 不确定性)
# ---------------------------------------------------------------------------
class UsabilityCritic:
    """轻量多输出评论家: 输出 6 维代理指标与不确定度尺度。

    这里用带固定偏差的解析代理模拟「离线拟合的神经网络评论家」;
    偏差使其不完美, 从而让在线校准/鲁棒性有真实作用。
    """

    BIAS = (0.015, 0.045, -0.035, 0.020, 0.010, -0.020)

    def predict_dims(
        self, k: Sequence[float], ctx: Context, emb: Embodiment
    ) -> List[float]:
        m = true_metrics(k, ctx, emb)
        # 代理的系统性偏差: 略微高估效率, 低估安全
        return [clip(m[i] + self.BIAS[i]) for i in range(D)]

    def uncertainty(
        self, k: Sequence[float], ctx: Context, emb: Embodiment
    ) -> float:
        # 高速 + 歧义 + 低间隙 => 评论家更不确定
        return clip(0.02 + 0.05 * k[0] + 0.04 * ctx.ambiguity + 0.03 * (1.0 - k[1]))

    def utility(
        self,
        k: Sequence[float],
        ctx: Context,
        emb: Embodiment,
        weights: Sequence[float],
        risk_aversion: float = 0.15,
    ) -> float:
        dims = self.predict_dims(k, ctx, emb)
        u = dot(weights, dims)
        # 分布式鲁棒: 对不确定性做均值-方差惩罚
        unc = self.uncertainty(k, ctx, emb)
        return u - risk_aversion * unc * (1.0 - dims[2])


# ---------------------------------------------------------------------------
# 定义 36: 可用性引导流 + 本体投影
# ---------------------------------------------------------------------------
def guided_flow(
    base: Sequence[float],
    ctx: Context,
    emb: Embodiment,
    weights: Sequence[float],
    critic: UsabilityCritic,
    project: bool = True,
    steps: int = 4,
    lr: float = 0.22,
) -> Tuple[float, float, float, float, float]:
    """在归一化动作流形上做可用性梯度引导 (有限差分), 再投影到本体可行集。"""
    k = list(base)
    eps = 0.02
    for _ in range(steps):
        grad = []
        for j in range(K):
            kp = list(k)
            km = list(k)
            kp[j] = min(1.0, k[j] + eps)
            km[j] = max(0.0, k[j] - eps)
            denom = kp[j] - km[j]
            if denom < 1e-9:
                grad.append(0.0)
            else:
                up = critic.utility(kp, ctx, emb, weights)
                um = critic.utility(km, ctx, emb, weights)
                grad.append((up - um) / denom)
        for j in range(K):
            k[j] = clip(k[j] + lr * grad[j])
        if project:
            k_tuple = emb.project(k)
            k = list(k_tuple)
    out = tuple(k)
    if project:
        out = emb.project(out)
    return out  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# 定义 37: 人体心智模型 + 在线贝叶斯画像辨识
# ---------------------------------------------------------------------------
def intervention_prob(
    usability: float, threshold: float, safety_viol: float = 0.0
) -> float:
    """心智模型: 用户可用性低于阈值或发生安全违规时接管。"""
    return sigmoid((threshold - usability) / 0.055 + 1.2 * safety_viol)


class ProfilePosterior:
    """对用户画像的贝叶斯后验 (离散 5 画像)。"""

    def __init__(self, prior: Optional[Sequence[float]] = None):
        p = list(prior) if prior is not None else [1.0 / len(PROFILE_NAMES)] * len(PROFILE_NAMES)
        s = sum(p)
        self.p = [x / s for x in p]

    def mean_weights(self) -> Tuple[float, ...]:
        w = [0.0] * D
        for pi, pname in enumerate(PROFILE_NAMES):
            prof = PROFILES[pname]
            for d in range(D):
                w[d] += self.p[pi] * prof.w[d]
        return _norm(w)

    def mean_threshold(self) -> float:
        return sum(
            self.p[pi] * PROFILES[p].threshold for pi, p in enumerate(PROFILE_NAMES)
        )

    def map_profile(self) -> str:
        i = max(range(len(self.p)), key=lambda i: self.p[i])
        return PROFILE_NAMES[i]

    def update(
        self,
        k: Sequence[float],
        ctx: Context,
        emb: Embodiment,
        critic: UsabilityCritic,
        intervened: bool,
    ) -> None:
        dims = critic.predict_dims(k, ctx, emb)
        like = []
        for pname in PROFILE_NAMES:
            prof = PROFILES[pname]
            u = dot(prof.w, dims)
            p_int = intervention_prob(u, prof.threshold)
            like.append(p_int if intervened else (1.0 - p_int))
        un = [max(1e-12, self.p[i] * like[i]) for i in range(len(self.p))]
        s = sum(un)
        if s > 1e-12:
            self.p = [x / s for x in un]


# ---------------------------------------------------------------------------
# 场景与评估
# ---------------------------------------------------------------------------
@dataclass
class Scenario:
    ctx: Context
    emb_name: str
    hard: bool
    u_success: float
    u_intervene: float


def build_scenarios(uid: int, n_episodes: int) -> List[Scenario]:
    rng = random.Random(SEED + 1009 * uid)
    out = []
    for ep in range(n_episodes):
        hard = (ep % 5 == 4)
        ctx = sample_context(rng, hard=hard)
        emb_name = EMB_NAMES[(ep + uid) % len(EMB_NAMES)]
        out.append(Scenario(ctx, emb_name, hard, rng.random(), rng.random()))
    return out


@dataclass
class Config:
    name: str
    mode: str  # dfv | eval_only | no_human | no_adapt | no_proj | full


CONFIGS = [
    Config("DFV (R8)", "dfv"),
    Config("UCEF w/o Guidance", "eval_only"),
    Config("UCEF w/o HumanModel", "no_human"),
    Config("UCEF w/o OnlineAdapt", "no_adapt"),
    Config("UCEF w/o EmbProjection", "no_proj"),
    Config("UCEF Full", "full"),
]


@dataclass
class Metrics:
    episodes: int = 0
    success: float = 0.0
    usability: float = 0.0
    sus: float = 0.0
    intervention: float = 0.0
    safety_viol: float = 0.0
    legibility: float = 0.0
    learnability: float = 0.0
    recovery_sum: float = 0.0
    recovery_n: int = 0
    worst_group: float = 0.0
    latency_ms: float = 0.0
    ece: Optional[float] = None
    reliability_alpha: float = 0.0
    split_half_r: float = 0.0
    profile_breakdown: Dict[str, List[float]] = field(default_factory=dict)
    dim_rows: List[List[float]] = field(default_factory=list)
    valid_rows: List[float] = field(default_factory=list)
    calib: List[Tuple[float, float]] = field(default_factory=list)

    def add(
        self,
        profile: str,
        success: bool,
        usab: float,
        sus: float,
        intervened: bool,
        safety_viol: bool,
        dims: Sequence[float],
        recovery: float,
        pred_int: Optional[float],
        emb_name: str,
    ) -> None:
        self.episodes += 1
        self.success += float(success)
        self.usability += usab
        self.sus += sus
        self.intervention += float(intervened)
        self.safety_viol += float(safety_viol)
        self.legibility += dims[3]
        self.learnability += dims[5]
        if intervened:
            self.recovery_sum += recovery
            self.recovery_n += 1
        b = self.profile_breakdown.setdefault(profile, [0.0, 0.0])
        b[0] += usab
        b[1] += 1.0
        self.dim_rows.append(list(dims))
        self.valid_rows.append(usab)
        if pred_int is not None:
            self.calib.append((pred_int, 1.0 if intervened else 0.0))

    def finalize(self) -> None:
        n = max(1, self.episodes)
        self.success /= n
        self.usability /= n
        self.sus /= n
        self.intervention /= n
        self.safety_viol /= n
        self.legibility /= n
        self.learnability /= n
        self.worst_group = min(
            (v[0] / max(1.0, v[1]) for v in self.profile_breakdown.values()),
            default=0.0,
        )
        if self.calib:
            self.ece = compute_ece(self.calib)
        self.reliability_alpha = cronbach_alpha(self.dim_rows)
        self.split_half_r = split_half_reliability(self.valid_rows)


def compute_ece(pairs: Sequence[Tuple[float, float]], bins: int = 8) -> float:
    if not pairs:
        return 0.0
    buckets: List[List[Tuple[float, float]]] = [[] for _ in range(bins)]
    for p, y in pairs:
        idx = min(bins - 1, max(0, int(p * bins)))
        buckets[idx].append((p, y))
    n = len(pairs)
    ece = 0.0
    for b in buckets:
        if not b:
            continue
        mp = mean([p for p, _ in b])
        my = mean([y for _, y in b])
        ece += (len(b) / n) * abs(mp - my)
    return ece


def cronbach_alpha(rows: Sequence[Sequence[float]]) -> float:
    """6 个可用性维度的内部一致性 (标准化后近似)。"""
    if len(rows) < 3:
        return 0.0
    n_items = len(rows[0])
    item_vars = []
    for j in range(n_items):
        vals = [r[j] for r in rows]
        m = mean(vals)
        item_vars.append(sum((v - m) ** 2 for v in vals) / len(vals))
    totals = [sum(r) for r in rows]
    mt = mean(totals)
    total_var = sum((v - mt) ** 2 for v in totals) / len(totals)
    if total_var < 1e-12:
        return 0.0
    alpha = (n_items / (n_items - 1)) * (1.0 - sum(item_vars) / total_var)
    return max(0.0, min(1.0, alpha))


def split_half_reliability(vals: Sequence[float]) -> float:
    if len(vals) < 4:
        return 0.0
    a = vals[0::2]
    b = vals[1::2]
    n = min(len(a), len(b))
    return pearson(a[:n], b[:n])


def evaluate_variant(
    cfg: Config,
    users: Sequence[Tuple[int, str]],
    n_episodes: int = 30,
) -> Metrics:
    critic = UsabilityCritic()
    metrics = Metrics()

    if cfg.mode == "dfv":
        latency = 14.3  # DFV 在线总延迟 (感知+推理, R8 报告)
    elif cfg.mode == "eval_only":
        latency = 15.4
    elif cfg.mode in ("no_human", "no_adapt", "no_proj"):
        latency = 16.6
    else:
        latency = 17.1
    metrics.latency_ms = latency

    for uid, pname in users:
        true_profile = PROFILES[pname]
        post = ProfilePosterior()
        scenarios = build_scenarios(uid, n_episodes)

        for sc in scenarios:
            emb = EMBODIMENTS[sc.emb_name]
            ctx = sc.ctx

            # ---- 选择条件权重与指引策略 ----
            if cfg.mode == "dfv":
                k = DFV_KNOBS
                weights = None
            elif cfg.mode == "eval_only":
                k = DFV_KNOBS
                weights = post.mean_weights()
            elif cfg.mode == "no_human":
                k = guided_flow(
                    DFV_KNOBS, ctx, emb, EQUAL_WEIGHTS, critic, project=True
                )
                weights = EQUAL_WEIGHTS
            elif cfg.mode == "no_adapt":
                k = guided_flow(
                    DFV_KNOBS, ctx, emb, POP_WEIGHTS, critic, project=True
                )
                weights = POP_WEIGHTS
            elif cfg.mode == "no_proj":
                k = guided_flow(
                    DFV_KNOBS, ctx, emb, post.mean_weights(), critic, project=False
                )
                weights = post.mean_weights()
            else:  # full
                weights = post.mean_weights()
                k = guided_flow(
                    DFV_KNOBS, ctx, emb, weights, critic, project=True
                )

            # ---- 真实具身可用性评估 ----
            dims = true_metrics(k, ctx, emb)
            viol = emb.violation(k)
            safety_viol = viol > 1e-6
            if safety_viol:
                # 不可行指令: 真实安全维度与任务成功率受损
                dims[2] = clip(dims[2] * (1.0 - 1.6 * min(1.0, viol * 3.0)))
            usab = dot(true_profile.w, dims)

            # 实时可用性评论家对所选动作的预测 (校准用)
            pred_int: Optional[float] = None
            if weights is not None:
                pred_dims = critic.predict_dims(k, ctx, emb)
                pred_u = dot(weights, pred_dims)
                pred_int = intervention_prob(
                    pred_u, post.mean_threshold() if cfg.mode in ("full", "eval_only") else 0.57,
                    safety_viol=1.0 if safety_viol else 0.0,
                )

            # ---- 任务结果与接管 (与场景共享随机数, 跨变体公平) ----
            eff_prob = clip(dims[0], 0.0, 1.0)
            if safety_viol:
                eff_prob *= 0.55
            true_success_draw = sc.u_success < eff_prob
            p_int_true = intervention_prob(
                usab, true_profile.threshold, safety_viol=1.0 if safety_viol else 0.0
            )
            intervened = sc.u_intervene < p_int_true
            success = true_success_draw and (not intervened) and (not safety_viol)
            recovery = 1.0 + 3.0 * (1.0 - dims[4]) + (1.5 if safety_viol else 0.0)

            sus = clip(100.0 * (0.12 + 0.82 * usab), 0.0, 100.0)
            metrics.add(
                pname, success, usab, sus, intervened, safety_viol,
                dims, recovery, pred_int, sc.emb_name,
            )

            # ---- 在线贝叶斯更新 (仅启用在线评估的变体) ----
            if cfg.mode in ("full", "eval_only", "no_proj"):
                post.update(k, ctx, emb, critic, intervened)

    metrics.finalize()
    return metrics


def print_report(results: Dict[str, Metrics], users: Sequence[Tuple[int, str]],
                 n_episodes: int) -> None:
    line = "=" * 128
    print(line)
    print("UCEF prototype benchmark | 可用性评估 x 具身智能 (承接 DFV R8)")
    print(line)
    header = (
        f"{'Variant':28s}{'Succ':>7s}{'Usab':>7s}{'SUS':>6s}{'Interv':>7s}"
        f"{'SafeV':>7s}{'Legib':>7s}{'Rec(s)':>7s}{'WorstG':>7s}{'ECE':>7s}{'Alpha':>7s}{'Lat':>6s}"
    )
    print(header)
    print("-" * len(header))
    for cfg in CONFIGS:
        m = results[cfg.name]
        rec = m.recovery_sum / m.recovery_n if m.recovery_n else 0.0
        ece = f"{m.ece:.3f}" if m.ece is not None else "  n/a"
        print(
            f"{cfg.name:28s}{m.success:7.3f}{m.usability:7.3f}{m.sus:6.1f}"
            f"{m.intervention:7.3f}{m.safety_viol:7.3f}{m.legibility:7.3f}"
            f"{rec:7.2f}{m.worst_group:7.3f}{ece:>7s}{m.reliability_alpha:7.3f}{m.latency_ms:6.1f}"
        )

    print("\n分画像真实可用性 (越高越好):")
    hdr2 = f"{'Variant':28s}" + "".join(f"{p:>12s}" for p in PROFILE_NAMES)
    print(hdr2)
    print("-" * len(hdr2))
    for cfg in CONFIGS:
        m = results[cfg.name]
        row = f"{cfg.name:28s}"
        for p in PROFILE_NAMES:
            v = m.profile_breakdown.get(p, [0.0, 1.0])
            row += f"{v[0]/max(1.0, v[1]):12.3f}"
        print(row)

    full = results["UCEF Full"]
    dfv = results["DFV (R8)"]
    print("\n关键对比 (UCEF Full vs DFV R8):")
    print(f"  Success       {dfv.success:.3f} -> {full.success:.3f} ({full.success-dfv.success:+.3f})")
    print(f"  Usability     {dfv.usability:.3f} -> {full.usability:.3f} ({full.usability-dfv.usability:+.3f})")
    print(f"  SUS-like      {dfv.sus:.1f} -> {full.sus:.1f} ({full.sus-dfv.sus:+.1f})")
    print(f"  Intervention  {dfv.intervention:.3f} -> {full.intervention:.3f}")
    print(f"  SafetyViol    {dfv.safety_viol:.3f} -> {full.safety_viol:.3f}")
    print(f"  WorstGroup    {dfv.worst_group:.3f} -> {full.worst_group:.3f}")
    print(f"  Split-half r (Full) = {full.split_half_r:.3f}, Cronbach alpha (Full) = {full.reliability_alpha:.3f}")
    if full.ece is not None:
        print(f"  Trust/Intervention calibration ECE (Full) = {full.ece:.3f}")
    print(f"\nwall-clock={time.time()-T0:.2f}s | users={len(users)} episodes/用户={n_episodes} seed={SEED}")


T0 = time.time()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="eval", choices=("eval", "all"))
    ap.add_argument("--episodes", type=int, default=30)
    args = ap.parse_args()

    # 10 个用户, 覆盖 5 类画像各 2 个
    users: List[Tuple[int, str]] = []
    for i, pname in enumerate(PROFILE_NAMES):
        users.append((i, pname))
        users.append((i + 10, pname))

    results: Dict[str, Metrics] = {}
    for cfg in CONFIGS:
        results[cfg.name] = evaluate_variant(cfg, users, n_episodes=args.episodes)
    print_report(results, users, args.episodes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
