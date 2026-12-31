#!/usr/bin/env python3
"""CoCreate-PainFlow (CPF, Round 1): 用户共创与痛点分析驱动的流匹配全身控制。

灵感词: 用户共创 (user co-creation), 痛点分析 (pain point analysis)。

承接 Depth-Flow-Vocab (DFV, R8) 的流匹配主干、在线深度拓扑与开放词汇锚定，
新增五个耦合模块:
  1) 痛点表征与贝叶斯推断: 自然语言抱怨 / 接管 / 偏好选择 -> 痛点向量后验;
  2) 痛点根因归因: 感知 / 语义 / 流策略 / 控制 四类根因的贝叶斯归因;
  3) 主动共创查询: 以期望信息增益最大化选择 A/B 探针，降低用户交互负担;
  4) 痛点引导流匹配: 以用户痛点后验条件化流策略的候选排序与引导权重;
  5) 公平共识与共创配方库: minimax 安全底线 + 跨用户/跨任务配方迁移。

零第三方依赖，运行:
    python3 cocreate_painflow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SEED = 20261230

# ---------------------------------------------------------------------------
# 痛点维度与策略旋钮
# ---------------------------------------------------------------------------
# 痛点维度: 安全, 效率, 舒适, 透明
D = 4
DIM_NAMES = ("safety", "efficiency", "comfort", "transparency")

# 流策略可调旋钮: 安全间隙, 速度, 平滑度, 解释度
K = 4
KNOB_NAMES = ("clearance", "speed", "smoothness", "explanation")

# 流匹配主干输出的候选 chunk 网格 (4^4 = 256)
KNOB_VALUES = (0.15, 0.40, 0.65, 0.90)
KNOB_GRID: List[Tuple[float, float, float, float]] = [
    (c, s, m, e)
    for c in KNOB_VALUES
    for s in KNOB_VALUES
    for m in KNOB_VALUES
    for e in KNOB_VALUES
]
DFV_KNOBS = (0.75, 0.45, 0.80, 0.70)

# 痛点权重候选网格 (simplex lattice, 4 维 / 4 份 => 35 个候选)
W_DENOM = 4
W_GRID: List[Tuple[float, float, float, float]] = []


def _build_w_grid():
    out = []
    for a in range(W_DENOM + 1):
        for b in range(W_DENOM + 1 - a):
            for c in range(W_DENOM + 1 - a - b):
                d = W_DENOM - a - b - c
                out.append((a / W_DENOM, b / W_DENOM, c / W_DENOM, d / W_DENOM))
    return out


W_GRID = _build_w_grid()
W_GRID = sorted(W_GRID)
N_W = len(W_GRID)

# 人群画像 (痛点权重原型)
PERSONAS: Dict[str, Tuple[float, Tuple[float, float, float, float]]] = {
    "balanced": (0.30, (0.30, 0.25, 0.20, 0.25)),
    "expert":   (0.25, (0.10, 0.60, 0.10, 0.20)),
    "safety":   (0.20, (0.60, 0.05, 0.20, 0.15)),
    "comfort":  (0.15, (0.25, 0.05, 0.55, 0.15)),
    "novice":   (0.10, (0.25, 0.05, 0.15, 0.55)),
}
PERSONA_NAMES = list(PERSONAS.keys())

# 根因: 深度感知盲区 / 语义误解 / 流轨迹动力学 / 底层控制
CAUSES = ("perception", "semantic", "flow", "control")
N_CAUSE = len(CAUSES)

# 未解决根因事件带来的额外痛点 (按 D 维)
CAUSE_PAIN = {
    "perception": (0.26, 0.02, 0.02, 0.04),
    "semantic":   (0.04, 0.24, 0.04, 0.14),
    "flow":       (0.02, 0.03, 0.26, 0.05),
    "control":    (0.18, 0.03, 0.14, 0.04),
}

# 成功与安全阈值
SUCCESS_PAIN = 0.43
SAFETY_COST_VIOL = 0.58
INTERVENE_PAIN = 0.50
QUERY_BUDGET = 5            # 每个用户最多主动提问次数

# 交互/推断超参
QUERY_TAU = 0.07          # 用户 A/B 选择的 Bradley-Terry 温度
REPORT_TAU = 0.06         # 痛点报告 softmax 温度
ATTRIB_SIGMA = 0.55       # 诊断特征噪声
ENTROPY_STOP = 0.85       # 后验熵低于此值停止主动提问


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def softmax(xs: Sequence[float]) -> List[float]:
    m = max(xs)
    ex = [math.exp(x - m) for x in xs]
    s = sum(ex) + 1e-12
    return [e / s for e in ex]


def normalize_weights(ws: Sequence[float]) -> List[float]:
    ws = [max(0.0, w) for w in ws]
    s = sum(ws)
    if s < 1e-12:
        return [1.0 / len(ws)] * len(ws)
    return [w / s for w in ws]


def entropy(p: Sequence[float]) -> float:
    h = 0.0
    for x in p:
        if x > 1e-12:
            h -= x * math.log(x)
    return h


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# 任务上下文 / 物理痛点代价
# ---------------------------------------------------------------------------
@dataclass
class Context:
    difficulty: float      # 场景杂乱 / 遮挡难度
    urgency: float         # 任务时限压力
    uncertainty: float     # 语义/环境不确定性


def sample_context(rng: random.Random, hard: bool = False) -> Context:
    if hard:
        d = clip(rng.gauss(0.78, 0.10), 0.0, 1.0)
        u = clip(rng.gauss(0.55, 0.18), 0.0, 1.0)
        q = clip(rng.gauss(0.55, 0.18), 0.0, 1.0)
    else:
        d = clip(rng.gauss(0.48, 0.22), 0.0, 1.0)
        u = clip(rng.gauss(0.48, 0.22), 0.0, 1.0)
        q = clip(rng.gauss(0.48, 0.22), 0.0, 1.0)
    return Context(d, u, q)


def dim_costs(knobs: Sequence[float], ctx: Context) -> List[float]:
    """给定流策略旋钮与任务上下文，返回四个维度上的归一化痛点代价。

    四个旋钮之间存在真实权衡: 间隙/平滑/解释提升安全或体验，但会牺牲效率;
    速度提升效率，但抬高安全风险、抖动与不可预测性。
    """
    cl, sp, sm, ex = knobs
    # 安全: 低速/大间隙降低碰撞风险；高速与低间隙放大风险
    safety = ctx.difficulty * (
        0.04 + 1.00 * (1.0 - cl) ** 2 + 0.70 * sp * sp * (1.0 - cl)
    ) + 0.30 * sp * sp
    # 效率: 高速降低时间成本；大间隙/高平滑/多解释带来时间开销
    efficiency = 0.68 * (
        (1.0 - sp) * (0.55 + 0.65 * ctx.urgency)
        + 0.30 * cl * (0.50 + 0.50 * ctx.urgency)
        + 0.22 * sm * (0.50 + 0.50 * ctx.urgency)
        + 0.15 * ex
    )
    # 舒适: 高速且低平滑 -> 抖动 / 加速度
    comfort = (
        0.05
        + 1.50 * sp * sp * (1.0 - sm) * (1.0 + 0.60 * (1.0 - sm))
        + 0.20 * (1.0 - sm)
    )
    # 透明: 缺少解释 + 不确定性 + 高速 -> 不可控感
    transparency = (
        (1.0 - ex) * (0.55 + 0.70 * ctx.uncertainty)
        + 0.50 * sp * (1.0 - ex)
        + 0.25 * sp
    )
    return [
        clip(safety, 0.0, 1.0),
        clip(efficiency, 0.0, 1.0),
        clip(comfort, 0.0, 1.0),
        clip(transparency, 0.0, 1.0),
    ]


def pain_of(knobs: Sequence[float], ctx: Context, w: Sequence[float]) -> float:
    c = dim_costs(knobs, ctx)
    return dot(w, c)


# ---------------------------------------------------------------------------
# 用户画像与潜在痛点
# ---------------------------------------------------------------------------
@dataclass
class User:
    uid: int
    persona: str
    weights: Tuple[float, float, float, float]
    threshold: float
    special_edit: Tuple[float, float, float, float]  # 用户偏好的共创旋钮
    rng_seed: int


def sample_users(n_users: int, seed: int) -> List[User]:
    rng = random.Random(seed)
    names = PERSONA_NAMES
    probs = [PERSONAS[n][0] for n in names]
    users: List[User] = []
    # 保证每个画像至少有若干用户，同时保持比例
    for uid in range(n_users):
        if uid < len(names):
            pname = names[uid]
        else:
            pname = rng.choices(names, weights=probs, k=1)[0]
        base = list(PERSONAS[pname][1])
        # 个体差异: 围绕原型做有界 Dirichlet 扰动
        perturbed = [
            max(0.02, base[d] + rng.gauss(0.0, 0.09)) for d in range(D)
        ]
        w = normalize_weights(perturbed)
        thr = clip(rng.gauss(0.50, 0.07), 0.32, 0.70)
        # 潜在"共创编辑": 在原型最优旋钮附近加个体偏好扰动
        edit = (
            clip(0.50 + rng.gauss(0.0, 0.20), 0.1, 0.95),
            clip(0.50 + rng.gauss(0.0, 0.20), 0.1, 0.95),
            clip(0.50 + rng.gauss(0.0, 0.20), 0.1, 0.95),
            clip(0.50 + rng.gauss(0.0, 0.20), 0.1, 0.95),
        )
        users.append(User(uid, pname, tuple(w), thr, edit, rng.randrange(1 << 30)))
    return users


# ---------------------------------------------------------------------------
# 贝叶斯痛点后验
# ---------------------------------------------------------------------------
def posterior_mean(b: Sequence[float]) -> List[float]:
    m = [0.0] * D
    for w, p in zip(W_GRID, b):
        for d in range(D):
            m[d] += p * w[d]
    return m


def posterior_l1_gap(b: Sequence[float], w_true: Sequence[float]) -> float:
    m = posterior_mean(b)
    return 0.5 * sum(abs(m[d] - w_true[d]) for d in range(D))


def posterior_top_dim(b: Sequence[float]) -> int:
    m = posterior_mean(b)
    return max(range(D), key=lambda d: m[d])


def bayes_update(b: Sequence[float], likelihood: Sequence[float]) -> List[float]:
    un = [max(1e-15, bi * li) for bi, li in zip(b, likelihood)]
    s = sum(un)
    if s < 1e-15:
        return list(b)
    return [x / s for x in un]


def update_from_report(
    b: Sequence[float], costs: Sequence[float], reported_dim: int
) -> List[float]:
    """用户报告"最痛的维度"，按每个候选权重的 softmax 似然更新后验。"""
    like = []
    for w in W_GRID:
        vals = [w[d] * costs[d] for d in range(D)]
        probs = softmax([v / REPORT_TAU for v in vals])
        like.append(max(1e-12, probs[reported_dim]))
    return bayes_update(b, like)


def update_from_intervention(
    b: Sequence[float], costs: Sequence[float], intervened: bool
) -> List[float]:
    """接管/不接管作为高痛点事件的粗粒度信号。"""
    like = []
    for w in W_GRID:
        j = dot(w, costs)
        p_int = sigmoid((j - INTERVENE_PAIN) / 0.07)
        like.append(p_int if intervened else (1.0 - p_int))
    return bayes_update(b, like)


def update_from_pairwise(
    b: Sequence[float],
    costs_a: Sequence[float],
    costs_b: Sequence[float],
    chose_a: bool,
) -> List[float]:
    like = []
    for w in W_GRID:
        ja = dot(w, costs_a)
        jb = dot(w, costs_b)
        p_a = sigmoid((jb - ja) / QUERY_TAU)
        p = p_a if chose_a else (1.0 - p_a)
        like.append(max(1e-12, p))
    return bayes_update(b, like)


def expected_info_gain(
    b: Sequence[float], costs_a: Sequence[float], costs_b: Sequence[float]
) -> float:
    """A/B 查询的期望信息增益 (后验熵下降)。"""
    h0 = entropy(b)
    like_a = []
    like_b = []
    for w in W_GRID:
        ja = dot(w, costs_a)
        jb = dot(w, costs_b)
        pa = sigmoid((jb - ja) / QUERY_TAU)
        like_a.append(pa)
        like_b.append(1.0 - pa)
    p_a = sum(bi * li for bi, li in zip(b, like_a))
    p_b = 1.0 - p_a
    h_after = 0.0
    if p_a > 1e-9:
        ba = bayes_update(b, like_a)
        h_after += p_a * entropy(ba)
    if p_b > 1e-9:
        bb = bayes_update(b, like_b)
        h_after += p_b * entropy(bb)
    return h0 - h_after


# ---------------------------------------------------------------------------
# 策略选择: 痛点引导的流候选排序 + 公平/安全底线
# ---------------------------------------------------------------------------
def choose_policy(
    b: Sequence[float],
    ctx: Context,
    use_cocreation: bool,
    use_fairness: bool,
    library_hint: Optional[Sequence[float]] = None,
) -> Tuple[Tuple[float, float, float, float], List[Tuple[float, float, float, float]], List[List[float]]]:
    """在后验期望痛点下选择流策略旋钮。

    返回 (选中旋钮, 前若干候选旋钮, 对应候选的每维度代价)。
    """
    # 预先计算该上下文下每个候选旋钮的维度代价
    knob_costs = [dim_costs(k, ctx) for k in KNOB_GRID]

    best_score = float("inf")
    best_idx = 0
    scored: List[Tuple[float, int]] = []
    for i, costs in enumerate(knob_costs):
        # 每个候选权重下的痛点
        per_w = [dot(w, costs) for w in W_GRID]
        expected = sum(bi * ji for bi, ji in zip(b, per_w))
        if use_fairness:
            # 条件风险价值 proxy: 最差 25% 候选权重用户的风险
            k_tail = max(1, N_W // 4)
            top_vals = sorted(per_w)[-k_tail:]
            cvar = sum(top_vals) / len(top_vals)
            score = 0.88 * expected + 0.12 * cvar
            # 公平/安全底线: 最小间隙 + 上下文相关安全屏障
            if KNOB_GRID[i][0] < 0.40 or costs[0] > 0.55:
                score += 10.0
        else:
            score = expected
        scored.append((score, i))
        if score < best_score:
            best_score = score
            best_idx = i

    scored.sort(key=lambda x: x[0])
    top_indices = [i for _, i in scored[:8]]
    return KNOB_GRID[best_idx], [KNOB_GRID[i] for i in top_indices], [knob_costs[i] for i in top_indices]


def active_query(
    b: Sequence[float],
    ctx: Context,
    current_knobs: Sequence[float],
    top_knobs: Sequence[Sequence[float]],
    true_w: Sequence[float],
    rng: random.Random,
    use_info_gain: bool = True,
) -> Tuple[Optional[Tuple[Sequence[float], Sequence[float]]], int]:
    """在当前上下文选择 A/B 探针。

    use_info_gain=True 时选择期望信息增益最大的探针对；False 时等预算随机探测
    (用于消融主动信息增益选择)。返回 (用户选择结果, 查询代价)。
    若后验熵已足够低则返回 (None, 0)。
    """
    if entropy(b) <= ENTROPY_STOP:
        return None, 0
    # 候选对: 当前策略 vs Top 候选 / 远端点探针
    probe_knobs: List[Sequence[float]] = [current_knobs]
    for k in top_knobs[:3]:
        probe_knobs.append(k)
    # 加三个极端探针以区分安全型/效率型/新颖型用户
    probe_knobs.append((0.90, 0.15, 0.65, 0.65))
    probe_knobs.append((0.15, 0.90, 0.65, 0.40))
    probe_knobs.append((0.65, 0.65, 0.90, 0.90))
    # 加两个"近似当前策略"的弱探针: 随机查询常选中它们(低信息量)
    cur = list(current_knobs)
    near1 = list(cur)
    near1[0] = 0.15 if cur[0] > 0.5 else 0.90
    near2 = list(cur)
    near2[1] = 0.15 if cur[1] > 0.5 else 0.90
    probe_knobs.append(tuple(near1))
    probe_knobs.append(tuple(near2))
    # 去重
    uniq: List[Sequence[float]] = []
    for k in probe_knobs:
        if all(tuple(k) != tuple(u) for u in uniq):
            uniq.append(k)
    pairs = [
        (i, j) for i in range(len(uniq)) for j in range(i + 1, len(uniq))
    ]
    best_ig = -1.0
    best_pair: Optional[Tuple[Sequence[float], Sequence[float]]] = None
    best_costs: Optional[Tuple[List[float], List[float]]] = None
    if use_info_gain:
        for i, j in pairs:
            ca = dim_costs(uniq[i], ctx)
            cb = dim_costs(uniq[j], ctx)
            ig = expected_info_gain(b, ca, cb)
            if ig > best_ig + 1e-9:
                best_ig = ig
                best_pair = (uniq[i], uniq[j])
                best_costs = (ca, cb)
    else:
        # 等预算随机探针: 随机选一对，不利用信息增益
        i, j = rng.choice(pairs)
        best_pair = (uniq[i], uniq[j])
        best_costs = (dim_costs(uniq[i], ctx), dim_costs(uniq[j], ctx))
    if best_pair is None or best_costs is None:
        return None, 0
    ka, kb = best_pair
    ca, cb = best_costs
    true_ja = dot(true_w, ca)
    true_jb = dot(true_w, cb)
    p_a = sigmoid((true_jb - true_ja) / QUERY_TAU)
    chose_a = rng.random() < p_a
    return (ka, kb, chose_a, ca, cb), 1


# ---------------------------------------------------------------------------
# 痛点根因归因 (感知 / 语义 / 流 / 控制)
# ---------------------------------------------------------------------------
def sample_incident(
    ctx: Context, rng: random.Random
) -> Tuple[str, List[float]]:
    """采样一个根因事件及其带噪诊断特征。"""
    # 上下文调制根因先验
    logits = [
        0.2 + 1.2 * ctx.difficulty,          # perception: 遮挡/杂乱
        0.2 + 1.4 * ctx.uncertainty,         # semantic: 指令不确定
        0.2 + 1.0 * ctx.urgency,             # flow: 赶时间导致激进
        0.1 + 0.8 * ctx.difficulty + 0.6 * ctx.urgency,  # control
    ]
    probs = softmax(logits)
    r = rng.random()
    acc = 0.0
    cause = CAUSES[-1]
    for name, p in zip(CAUSES, probs):
        acc += p
        if r <= acc:
            cause = name
            break
    # 带噪 one-hot 诊断特征
    z = []
    for name in CAUSES:
        signal = 1.0 if name == cause else 0.0
        z.append(signal + rng.gauss(0.0, ATTRIB_SIGMA))
    return cause, z


def infer_cause(z: Sequence[float], use_attribution: bool) -> Optional[str]:
    if not use_attribution:
        return None
    logits = [2.5 * v for v in z]
    probs = softmax(logits)
    idx = max(range(N_CAUSE), key=lambda i: probs[i])
    return CAUSES[idx]


# ---------------------------------------------------------------------------
# 变体配置与评估
# ---------------------------------------------------------------------------
@dataclass
class Config:
    name: str
    is_dfv: bool = False
    use_cocreation: bool = True
    use_attribution: bool = True
    use_active_query: bool = True
    use_fairness: bool = True


CONFIGS = [
    Config("DFV (R8)", is_dfv=True, use_cocreation=False,
           use_attribution=False, use_active_query=False, use_fairness=False),
    Config("CPF w/o Attribution", use_attribution=False),
    Config("CPF w/o ActiveQuery", use_active_query=False),
    Config("CPF w/o CoCreation", use_cocreation=False, use_active_query=False),
    Config("CPF w/o Fairness", use_fairness=False),
    Config("CPF Full"),
]


@dataclass
class Metrics:
    episodes: int = 0
    success: float = 0.0
    pain: float = 0.0
    align: float = 0.0       # 1 - 后验权重 L1/2 误差
    pref_acc: float = 0.0
    safety_viol: float = 0.0
    interventions: float = 0.0
    queries: float = 0.0
    burden: float = 0.0
    worst_pain: float = 0.0
    worst_risk: float = 0.0
    persona_pain: Dict[str, List[float]] = field(default_factory=dict)
    persona_safe: Dict[str, List[float]] = field(default_factory=dict)
    latency_ms: float = 0.0

    def add_episode(self, persona: str, success: bool, pain: float,
                    align: float, pref_ok: bool, safe_viol: bool,
                    intervened: bool, queries: int):
        self.episodes += 1
        self.success += float(success)
        self.pain += pain
        self.align += align
        self.pref_acc += float(pref_ok)
        self.safety_viol += float(safe_viol)
        self.interventions += float(intervened)
        self.queries += queries
        self.burden += queries + float(intervened)
        bucket = self.persona_pain.setdefault(persona, [0.0, 0.0])
        bucket[0] += pain
        bucket[1] += 1.0
        sb = self.persona_safe.setdefault(persona, [0.0, 0.0])
        sb[0] += float(safe_viol)
        sb[1] += 1.0

    def finalize(self):
        n = max(1, self.episodes)
        self.success /= n
        self.pain /= n
        self.align /= n
        self.pref_acc /= n
        self.safety_viol /= n
        self.interventions /= n
        self.queries /= n
        self.burden /= n
        worst = 0.0
        worst_risk = 0.0
        for p, vals in self.persona_pain.items():
            mp = vals[0] / max(1.0, vals[1])
            worst = max(worst, mp)
            sv = self.persona_safe.get(p, [0.0, 1.0])
            msv = sv[0] / max(1.0, sv[1])
            worst_risk = max(worst_risk, mp + 1.5 * msv)
        self.worst_pain = worst
        self.worst_risk = worst_risk


def evaluate_variant(
    cfg: Config,
    users: Sequence[User],
    n_episodes: int = 14,
    seed: int = SEED,
) -> Metrics:
    metrics = Metrics()
    # 全局共创配方库: 累积历史用户的后验均值 (跨用户迁移)
    library_sum = [0.0] * D
    library_count = 0
    rng = random.Random(seed)

    # 估计延迟代理 (ms): DFV 基线 + 模块开销
    latency = 12.5
    if not cfg.is_dfv:
        if cfg.use_attribution:
            latency += 0.9
        if cfg.use_cocreation:
            latency += 0.7
        if cfg.use_active_query:
            latency += 1.3
        if cfg.use_fairness:
            latency += 0.5
    metrics.latency_ms = latency

    for user in users:
        u_rng = random.Random(user.rng_seed)
        true_w = user.weights

        # 初始后验: 均匀先验 + 可选人群配方迁移
        uniform = [1.0 / N_W] * N_W
        if cfg.use_cocreation and library_count > 0:
            mean_hist = [x / library_count for x in library_sum]
            mean_hist = normalize_weights(mean_hist)
            like = []
            for w in W_GRID:
                # 类似高斯核的配方先验
                dist2 = sum((w[d] - mean_hist[d]) ** 2 for d in range(D))
                like.append(math.exp(-dist2 / 0.08))
            warm = bayes_update(uniform, like)
            mix = 0.30 if cfg.use_fairness else 0.65
            b = [(1.0 - mix) * u + mix * wv for u, wv in zip(uniform, warm)]
        else:
            b = list(uniform)

        # 一次性的初始痛点报告 (所有非 DFV 变体都有)
        init_ctx = sample_context(u_rng)
        init_knobs = DFV_KNOBS if cfg.is_dfv else KNOB_GRID[0]
        init_costs = dim_costs(init_knobs, init_ctx)
        if not cfg.is_dfv:
            init_dims = [true_w[d] * init_costs[d] for d in range(D)]
            init_report = max(range(D), key=lambda d: init_dims[d] + u_rng.gauss(0, 0.01))
            b = update_from_report(b, init_costs, init_report)

        # w/o CoCreation: 一次性报告后固定，不再在线迭代
        frozen = not cfg.use_cocreation
        query_budget = QUERY_BUDGET

        for ep in range(n_episodes):
            hard = (ep % 5 == 4)
            ctx = sample_context(u_rng, hard=hard)
            q_count = 0

            if cfg.is_dfv:
                knobs = DFV_KNOBS
                costs = dim_costs(knobs, ctx)
            else:
                knobs, top_knobs, top_costs = choose_policy(
                    b, ctx, cfg.use_cocreation, cfg.use_fairness
                )
                costs = dim_costs(knobs, ctx)

                # 主动共创查询 (信息增益最大化)
                if cfg.use_cocreation and ep < 8 and query_budget > 0:
                    q_res, q_cost = active_query(
                        b, ctx, knobs, top_knobs, true_w, u_rng,
                        use_info_gain=cfg.use_active_query,
                    )
                    if q_res is not None:
                        ka, kb, chose_a, ca, cb = q_res
                        b = update_from_pairwise(b, ca, cb, chose_a)
                        q_count += q_cost
                        query_budget -= q_cost

                # 被动痛点报告 (用户自然语言抱怨)
                if (not frozen) and u_rng.random() < 0.05:
                    pain_dims = [true_w[d] * costs[d] for d in range(D)]
                    probs = softmax([v / REPORT_TAU for v in pain_dims])
                    rr = u_rng.random()
                    acc = 0.0
                    rep = D - 1
                    for d, p_d in enumerate(probs):
                        acc += p_d
                        if rr <= acc:
                            rep = d
                            break
                    b = update_from_report(b, costs, rep)

                # 共创编辑: 用户偶尔提出一个"更好的旋钮"并存入配方库
                if cfg.use_cocreation and u_rng.random() < 0.04:
                    edit = user.special_edit
                    edit_costs = dim_costs(edit, ctx)
                    # 把编辑当作 A/B 偏好反馈: 当前策略 vs 用户编辑
                    ja = dot(true_w, costs)
                    jb = dot(true_w, edit_costs)
                    chose_edit = u_rng.random() < sigmoid((ja - jb) / QUERY_TAU)
                    if chose_edit:
                        b = update_from_pairwise(b, costs, edit_costs, False)
                        knobs = edit
                        costs = edit_costs
                    else:
                        b = update_from_pairwise(b, costs, edit_costs, True)
                    q_count += 1

                # 若后验已定型，使用后验最优策略重选一次旋钮
                if (not frozen) and q_count > 0:
                    knobs, _, _ = choose_policy(
                        b, ctx, cfg.use_cocreation, cfg.use_fairness
                    )
                    costs = dim_costs(knobs, ctx)

            base_pain = dot(true_w, costs)
            safety_viol = costs[0] > SAFETY_COST_VIOL

            # --- 根因事件 ---
            incident_pain = 0.0
            incident_p = 0.48 if not hard else 0.64
            if u_rng.random() < incident_p:
                cause, z = sample_incident(ctx, u_rng)
                guessed = infer_cause(z, cfg.use_attribution)
                if cfg.is_dfv:
                    resolved = False
                elif guessed is None:
                    # 无归因: 一律按流策略抖动做通用调整，仅对 flow 部分有效
                    resolved = (cause == "flow") and (u_rng.random() < 0.65)
                elif guessed == cause:
                    # 归因正确: 语义根因需要用户澄清 (共创), 其余自动修复
                    p_fix = 0.88 if cause != "semantic" else (0.90 if cfg.use_cocreation else 0.55)
                    resolved = u_rng.random() < p_fix
                    if cause == "semantic" and cfg.use_cocreation:
                        q_count += 1
                else:
                    resolved = u_rng.random() < 0.12
                if not resolved:
                    cp = CAUSE_PAIN[cause]
                    incident_pain = dot(true_w, cp)
                    if cause in ("perception", "control"):
                        safety_viol = safety_viol or (u_rng.random() < 0.35)
                # 未归因时不会产生主动/被动反馈

            total_pain = base_pain + incident_pain

            # --- 隐式接管信号 ---
            intervened = total_pain > user.threshold
            if intervened and (not cfg.is_dfv) and (not frozen):
                b = update_from_intervention(b, costs, True)
            if intervened:
                success = False
            else:
                success = (total_pain < SUCCESS_PAIN) and (not safety_viol)

            align = 1.0 - posterior_l1_gap(b, true_w)
            pref_ok = posterior_top_dim(b) == max(range(D), key=lambda d: true_w[d])

            metrics.add_episode(
                user.persona, success, total_pain, align, pref_ok,
                safety_viol, intervened, q_count,
            )

        # 更新共创配方库 (仅启用共创的变体)
        if cfg.use_cocreation:
            m = posterior_mean(b)
            for d in range(D):
                library_sum[d] += m[d]
            library_count += 1

    metrics.finalize()
    return metrics


# ---------------------------------------------------------------------------
# 报告输出
# ---------------------------------------------------------------------------
def format_table(results: Sequence[Tuple[Config, Metrics]]) -> str:
    header = (
        f"{'Variant':24s} {'Succ':>6s} {'Pain':>6s} {'Align':>6s} "
        f"{'PrefAcc':>7s} {'SafeViol':>8s} {'Burden':>7s} "
        f"{'WorstPain':>9s} {'WorstRisk':>9s} {'Lat(ms)':>7s}"
    )
    lines = ["=" * 116, "CoCreate-PainFlow (CPF) prototype benchmark | 用户共创 + 痛点分析", "=" * 116, header, "-" * 116]
    for cfg, m in results:
        lines.append(
            f"{cfg.name:24s} {m.success:6.3f} {m.pain:6.3f} {m.align:6.3f} "
            f"{m.pref_acc:7.3f} {m.safety_viol:8.3f} {m.burden:7.3f} "
            f"{m.worst_pain:9.3f} {m.worst_risk:9.3f} {m.latency_ms:7.1f}"
        )
    return "\n".join(lines)


def format_persona_table(results: Sequence[Tuple[Config, Metrics]]) -> str:
    lines = ["", "分画像真实痛点 (越低越好):"]
    header = f"{'Variant':24s} " + " ".join(f"{p:>10s}" for p in PERSONA_NAMES)
    lines.append(header)
    lines.append("-" * len(header))
    for cfg, m in results:
        vals = []
        for p in PERSONA_NAMES:
            bucket = m.persona_pain.get(p)
            vals.append(bucket[0] / max(1.0, bucket[1]) if bucket else 0.0)
        lines.append(f"{cfg.name:24s} " + " ".join(f"{v:10.3f}" for v in vals))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="all", choices=["all", "quick"])
    parser.add_argument("--users", type=int, default=60)
    parser.add_argument("--episodes", type=int, default=14)
    args = parser.parse_args()

    t0 = time.time()
    n_users = args.users if args.mode == "all" else min(30, args.users)
    n_eps = args.episodes if args.mode == "all" else 8

    users = sample_users(n_users, SEED)
    results: List[Tuple[Config, Metrics]] = []
    for cfg in CONFIGS:
        m = evaluate_variant(cfg, users, n_episodes=n_eps, seed=SEED)
        results.append((cfg, m))

    print(format_table(results))
    print(format_persona_table(results))
    dfv = results[0][1]
    full = results[-1][1]
    print("")
    print(
        f"CPF Full vs DFV(R8): success {dfv.success:.3f} -> {full.success:.3f} "
        f"(+{full.success - dfv.success:.3f}), pain {dfv.pain:.3f} -> {full.pain:.3f}, "
        f"worst-group pain {dfv.worst_pain:.3f} -> {full.worst_pain:.3f}, "
        f"align {dfv.align:.3f} -> {full.align:.3f}"
    )
    print(
        f"User burden (queries+interventions)/episode: DFV {dfv.burden:.3f} -> "
        f"CPF Full {full.burden:.3f}; latency proxy {dfv.latency_ms:.1f} -> "
        f"{full.latency_ms:.1f} ms"
    )
    print("")
    print("交互统计 (per episode):")
    for cfg, m in results:
        print(
            f"  {cfg.name:24s} queries={m.queries:.3f} "
            f"interventions={m.interventions:.3f} burden={m.burden:.3f}"
        )
    print(f"wall-clock: {time.time() - t0:.2f}s | users={n_users} episodes={n_eps} seed={SEED}")


if __name__ == "__main__":
    main()
