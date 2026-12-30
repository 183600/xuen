#!/usr/bin/env python3
"""RIVAL-EMBC: 竞品分析驱动的实时性预算与竞争感知 anytime 降级控制器。

Rival-Informed Value-of-computation Anytime-Latency Embodied Multi-modal
Behavioral Controller. 承袭 ERIM-EMBC（块级生命周期 / 硬伦理谓词 / 可靠性预算），
新增：
  1. 竞品拆解：从对手轨迹估计成功率与完成时间分布，生成竞争包络与差距报告；
  2. 双时间尺度契约：硬实时（安全/伦理扫描不可降级）vs 竞争性软目标（赢率）；
  3. 竞争感知 anytime 服务等级选择：每个可选模块有 (WCET, 成功增益) 等级，
     用多选背包精确求 Pareto 前沿，并按对竞争者的赢率一阶条件选点；
  4. 竞争校准的创新门：候选创新必须提升相对竞争者的胜率（win-rate lift）。

零第三方依赖，`python rival_embc.py` 直接运行。
"""
from __future__ import annotations

import bisect
import math
import random
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import product
from typing import Any, Dict, List, Optional, Sequence, Tuple

# ==================== 0. 承袭 ERIM 的块定义与实时常量 ====================

CHUNK_TYPES = ["approach", "grasp", "carry", "place", "handoff"]
BASE_RATE = {"approach": 0.92, "grasp": 0.85, "carry": 0.88,
             "place": 0.90, "handoff": 0.86}

HARD_DEADLINE_MS = 60.0        # 每个块 preflight 的硬实时上限（安全/控制周期）
MANDATORY_MS = 3.0             # 硬扫描（伦理 + 安全谓词）WCET，不可降级
ACTUATION_MS = 100.0           # 每块固定物理执行时间（各策略相同）
EXEC_MEAN = 0.825              # 实际执行时间 / WCET 的经验均值（WCET 保守）
EXEC_LOW, EXEC_HIGH = 0.65, 1.0


# ==================== 1. 竞品拆解与竞争包络（定义 16） ====================


@dataclass
class RivalProfile:
    """一个竞争者的可观测画像：成功率 + 成功条件下的完成时间经验分布。"""
    name: str
    success_rate: float
    time_samples: List[float]

    def __post_init__(self) -> None:
        self.time_samples = sorted(self.time_samples)

    def cdf(self, t: float) -> float:
        """F_r(t) = P(T_r <= t | 竞争者成功)"""
        if not self.time_samples:
            return 0.0
        return bisect.bisect_right(self.time_samples, t) / len(self.time_samples)

    @property
    def p95(self) -> float:
        if not self.time_samples:
            return float("inf")
        idx = min(len(self.time_samples) - 1,
                  int(math.ceil(0.95 * len(self.time_samples))) - 1)
        return self.time_samples[idx]

    @property
    def mean_time(self) -> float:
        return sum(self.time_samples) / max(1, len(self.time_samples))


def _lognormal_samples(mean: float, sd: float, n: int, seed: int) -> List[float]:
    """用对数正态生成带右尾的完成时间样本（模拟竞品轨迹拆解结果）。"""
    rng = random.Random(seed)
    sigma2 = math.log(1.0 + (sd / mean) ** 2)
    mu = math.log(mean) - 0.5 * sigma2
    sigma = math.sqrt(sigma2)
    return [rng.lognormvariate(mu, sigma) for _ in range(n)]


def build_default_rivals(n: int = 200) -> List[RivalProfile]:
    specs = [
        ("Speedster", 0.72, 590.0, 35.0, 11),   # 快但易失败
        ("Balanced", 0.86, 660.0, 45.0, 22),    # 均衡
        ("Reliable", 0.95, 740.0, 40.0, 33),    # 慢但高可靠
        ("Bursty", 0.82, 650.0, 110.0, 44),     # 高方差 / 尾延迟
    ]
    return [RivalProfile(name, p, _lognormal_samples(m, sd, n, s))
            for name, p, m, sd, s in specs]


def win_probability(p_ours: float, t_ours: float,
                    rivals: Sequence[RivalProfile]) -> float:
    """对抗竞赛的胜率模型（成功 + 速度）：

        W_r(p,T) = p * (1 - p_r + p_r * (1 - F_r(T)))
                = p * (1 - p_r * F_r(T))

    解释：我们成功且（对手失败 或 对手成功但比我们慢）。对多个竞品取均值。"""
    if not rivals:
        return p_ours
    total = 0.0
    for r in rivals:
        total += p_ours * (1.0 - r.success_rate * r.cdf(t_ours))
    return total / len(rivals)


@dataclass
class CompetitiveReport:
    ours_success: float
    ours_p95: float
    rows: List[Dict[str, Any]]
    envelope_success: float
    envelope_p95: float
    decisive_gaps: List[str]


def analyze_rivals(ours_success: float, ours_p95: float,
                   rivals: Sequence[RivalProfile]) -> CompetitiveReport:
    """竞品矩阵 + 竞争包络 + 决定性差距（速度/可靠性）。"""
    rows = []
    for r in rivals:
        rows.append({
            "rival": r.name,
            "success": round(r.success_rate, 3),
            "mean_t": round(r.mean_time, 1),
            "p95_t": round(r.p95, 1),
            "gap_success": round(ours_success - r.success_rate, 3),
            "gap_p95": round(ours_p95 - r.p95, 1),
        })
    env_success = max(r.success_rate for r in rivals)
    env_p95 = min(r.p95 for r in rivals)
    gaps = []
    if ours_success + 1e-9 < env_success:
        gaps.append("success_reliability")
    if ours_p95 > env_p95 + 1e-9:
        gaps.append("latency")
    return CompetitiveReport(ours_success, ours_p95, rows,
                             env_success, env_p95, gaps)


# ==================== 2. anytime 模块服务等级（定义 17） ====================


@dataclass(frozen=True)
class LevelSpec:
    level: int
    cost_ms: int        # WCET（毫秒，整数便于精确背包 DP）
    boost: float        # 对当前块成功概率的加性增益（边际递减）


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    dimension: str      # 该模块主要改善的竞争维度
    levels: Tuple[LevelSpec, ...]


def build_modules() -> List[ModuleSpec]:
    return [
        ModuleSpec("reliability_fmea", "reliability", (
            LevelSpec(0, 0, 0.000), LevelSpec(1, 4, 0.025),
            LevelSpec(2, 9, 0.045))),
        ModuleSpec("fto_material", "safety", (
            LevelSpec(0, 0, 0.000), LevelSpec(1, 5, 0.020),
            LevelSpec(2, 11, 0.035))),
        ModuleSpec("planner_anytime", "adaptation", (
            LevelSpec(0, 0, 0.000), LevelSpec(1, 8, 0.015),
            LevelSpec(2, 18, 0.027), LevelSpec(3, 32, 0.035))),
        ModuleSpec("block_verify", "verification", (
            LevelSpec(0, 0, 0.000), LevelSpec(1, 5, 0.018),
            LevelSpec(2, 11, 0.030))),
    ]


MODULES = build_modules()
DEFAULT_LEVELS = (1, 1, 1, 1)
DEFAULT_BOOST = sum(MODULES[i].levels[DEFAULT_LEVELS[i]].boost
                    for i in range(len(MODULES)))
DEFAULT_OPT_WCET = sum(MODULES[i].levels[DEFAULT_LEVELS[i]].cost_ms
                       for i in range(len(MODULES)))


def chunk_success(base_rate: float, boost: float) -> float:
    return min(0.995, base_rate + boost)


@lru_cache(maxsize=8)
def pareto_frontier(slack_ms: int,
                    module_sig: Tuple[Any, ...]) -> Tuple[Tuple[int, float, Tuple[int, ...]], ...]:
    """多选背包精确 Pareto 前沿：(cost, boost, levels)，
    cost 严格增、boost 严格增（其余被支配点剪枝）。"""
    pts: List[Tuple[int, float, Tuple[int, ...]]] = [(0, 0.0, ())]
    for mod in MODULES:
        cand: Dict[int, Tuple[float, Tuple[int, ...]]] = {}
        for cost, boost, levels in pts:
            for lv in mod.levels:
                nc = cost + lv.cost_ms
                if nc > slack_ms:
                    continue
                nb = boost + lv.boost
                old = cand.get(nc)
                if old is None or nb > old[0] + 1e-12:
                    cand[nc] = (nb, levels + (lv.level,))
        pruned: List[Tuple[int, float, Tuple[int, ...]]] = []
        maxb = -1.0
        for c in sorted(cand):
            b, ls = cand[c]
            if b > maxb + 1e-12:
                pruned.append((c, b, ls))
                maxb = b
        pts = pruned
    return tuple(pts)


def frontier() -> Tuple[Tuple[int, float, Tuple[int, ...]], ...]:
    slack = int(HARD_DEADLINE_MS - MANDATORY_MS)
    return pareto_frontier(slack, tuple(m.name for m in MODULES))


# ==================== 3. 实际执行时间采样与轨迹模拟 ====================


def sample_actual_table(rng: random.Random) -> List[List[List[float]]]:
    """对每个 (chunk, module, level) 预采样实际执行时间（≤ WCET 的悲观上界）。"""
    table: List[List[List[float]]] = []
    for _ in CHUNK_TYPES:
        per_chunk: List[List[float]] = []
        for mod in MODULES:
            per_chunk.append([lv.cost_ms * rng.uniform(EXEC_LOW, EXEC_HIGH)
                              for lv in mod.levels])
        table.append(per_chunk)
    return table


def _actual_cost(actual_table: List[List[List[float]]], k: int,
                 levels: Sequence[int]) -> float:
    return MANDATORY_MS + sum(
        actual_table[k][i][levels[i]] for i in range(len(MODULES)))


def _boost(levels: Sequence[int]) -> float:
    return sum(MODULES[i].levels[levels[i]].boost
               for i in range(len(MODULES)))


def _wcet(levels: Sequence[int]) -> float:
    return MANDATORY_MS + sum(MODULES[i].levels[levels[i]].cost_ms
                              for i in range(len(MODULES)))


def _fixed_policy(levels: Sequence[int]) -> Dict[str, Any]:
    boost = _boost(levels)
    return {"levels": tuple(levels), "boost": boost, "wcet": _wcet(levels)}


FIXED_POLICY = _fixed_policy(DEFAULT_LEVELS)
MAX_POLICY = _fixed_policy(tuple(len(m.levels) - 1 for m in MODULES))


def simulate_static(levels: Sequence[int], actual_table,
                    rivals: Sequence[RivalProfile]) -> Dict[str, Any]:
    """固定服务等级（不调度）：硬 deadline 超限即安全中止，胜率为 0。"""
    p_total = 1.0
    elapsed = 0.0
    hard_miss = False
    for k, ctype in enumerate(CHUNK_TYPES):
        cost = _actual_cost(actual_table, k, levels)
        if cost > HARD_DEADLINE_MS + 1e-9:
            hard_miss = True
        elapsed += cost
        p_total *= chunk_success(BASE_RATE[ctype], _boost(levels))
    total_time = ACTUATION_MS * len(CHUNK_TYPES) + elapsed
    win = 0.0 if hard_miss else win_probability(p_total, total_time, rivals)
    return {"win": win, "success": 0.0 if hard_miss else p_total,
            "total_time": total_time, "hard_miss": hard_miss,
            "mean_compute": elapsed / len(CHUNK_TYPES),
            "mean_boost": _boost(levels), "levels": []}


def simulate_own_opt(actual_table, rivals: Sequence[RivalProfile]) -> Dict[str, Any]:
    """竞争盲：每块仅最大化本块成功率（在硬 deadline 内），忽略时间成本。"""
    fr = frontier()
    p_total = 1.0
    elapsed = 0.0
    boosts = []
    chosen = []
    for k, ctype in enumerate(CHUNK_TYPES):
        best = max(fr, key=lambda pt: (chunk_success(BASE_RATE[ctype], pt[1]),
                                       -pt[0]))
        cost, boost, levels = best
        elapsed += _actual_cost(actual_table, k, levels)
        p_total *= chunk_success(BASE_RATE[ctype], boost)
        boosts.append(boost)
        chosen.append(levels)
    total_time = ACTUATION_MS * len(CHUNK_TYPES) + elapsed
    win = win_probability(p_total, total_time, rivals)
    return {"win": win, "success": p_total, "total_time": total_time,
            "hard_miss": False, "mean_compute": elapsed / len(CHUNK_TYPES),
            "mean_boost": sum(boosts) / len(boosts), "levels": chosen}


def simulate_rival(actual_table,
                   rivals: Sequence[RivalProfile]) -> Dict[str, Any]:
    """RIVAL-EMBC 在线策略：硬 deadline 用 WCET 准入；每块按竞争赢率选 Pareto 点。"""
    fr = frontier()
    default_expected_future = (
        MANDATORY_MS
        + (DEFAULT_OPT_WCET - MANDATORY_MS) * EXEC_MEAN)
    p_total = 1.0
    elapsed = 0.0
    boosts = []
    chosen = []
    for k, ctype in enumerate(CHUNK_TYPES):
        # 未来块用默认等级做滚动视界预测（以后可换成剩余块联合规划）
        p_rest = 1.0
        for j in range(k + 1, len(CHUNK_TYPES)):
            p_rest *= chunk_success(
                BASE_RATE[CHUNK_TYPES[j]], DEFAULT_BOOST)
        t_rest = (len(CHUNK_TYPES) - 1 - k) * default_expected_future
        best = None
        for cost, boost, levels in fr:
            pk = chunk_success(BASE_RATE[ctype], boost)
            t_est = (ACTUATION_MS * len(CHUNK_TYPES) + elapsed
                     + MANDATORY_MS + cost * EXEC_MEAN + t_rest)
            w = win_probability(p_rest * pk, t_est, rivals)
            if best is None or w > best[0] + 1e-12:
                best = (w, cost, boost, levels)
        assert best is not None
        _, cost, boost, levels = best
        elapsed += _actual_cost(actual_table, k, levels)
        p_total *= chunk_success(BASE_RATE[ctype], boost)
        boosts.append(boost)
        chosen.append(levels)
    total_time = ACTUATION_MS * len(CHUNK_TYPES) + elapsed
    win = win_probability(p_total, total_time, rivals)
    return {"win": win, "success": p_total, "total_time": total_time,
            "hard_miss": False, "mean_compute": elapsed / len(CHUNK_TYPES),
            "mean_boost": sum(boosts) / len(boosts), "levels": chosen}


@lru_cache(maxsize=1)
def _all_configs() -> Tuple[Tuple[int, float, Tuple[int, ...]], ...]:
    """所有 WCET 可行的服务等级组合（供 clairvoyant oracle 使用）。"""
    out = []
    for levels in product(*[range(len(m.levels)) for m in MODULES]):
        wcet = _wcet(levels)
        if wcet <= HARD_DEADLINE_MS + 1e-9:
            out.append((wcet, _boost(levels), levels))
    return tuple(out)


def simulate_oracle(actual_table,
                    rivals: Sequence[RivalProfile]) -> Dict[str, Any]:
    """Clairvoyant oracle：预知本回合每块的精确执行时间，求最优服务等级组合。"""
    states: List[Tuple[float, float, float]] = [(0.0, 0.0, 0.0)]
    # state = (actual compute time, sum log p_k, sum boost)
    for k, ctype in enumerate(CHUNK_TYPES):
        opts: Dict[float, Tuple[float, float, Tuple[int, ...]]] = {}
        for _wcet_c, boost, levels in _all_configs():
            ac = _actual_cost(actual_table, k, levels)
            lp = math.log(chunk_success(BASE_RATE[ctype], boost))
            old = opts.get(round(ac, 6))
            if old is None or lp > old[0]:
                opts[round(ac, 6)] = (lp, boost, levels)
        block_opts = []
        max_lp = -1e18
        for ac in sorted(opts):
            lp, boost, levels = opts[ac]
            if lp > max_lp + 1e-12:
                block_opts.append((ac, lp, boost, levels))
                max_lp = lp
        nxt: List[Tuple[float, float, float]] = []
        for t, lp, bs in states:
            for ac, blp, bboost, _levels in block_opts:
                nxt.append((t + ac, lp + blp, bs + bboost))
        nxt.sort(key=lambda x: (x[0], -x[1]))
        pruned = []
        max_lp = -1e18
        for t, lp, bs in nxt:
            if lp > max_lp + 1e-12:
                pruned.append((t, lp, bs))
                max_lp = lp
        states = pruned
    best_w = -1.0
    best_s = 0.0
    best_t = 0.0
    best_b = 0.0
    for comp_time, lp, bs in states:
        p = math.exp(lp)
        total_time = ACTUATION_MS * len(CHUNK_TYPES) + comp_time
        w = win_probability(p, total_time, rivals)
        if w > best_w:
            best_w, best_s, best_t, best_b = w, p, total_time, bs
    return {"win": best_w, "success": best_s, "total_time": best_t,
            "hard_miss": False,
            "mean_compute": (best_t - ACTUATION_MS * len(CHUNK_TYPES))
            / len(CHUNK_TYPES),
            "mean_boost": best_b / len(CHUNK_TYPES), "levels": []}


# ==================== 4. 真实时间/创新门接口（定义 19） ====================


def competitive_innovation_gate(cand_pain_relief: float, cost: float,
                                novelty: float, gap_relief: float,
                                ab_win_lift: float,
                                tau_win: float = 0.02,
                                w_gap: float = 0.6) -> Dict[str, Any]:
    """ERIM 创新挖掘的竞争校准扩展：score 增加 gap 项，验证门要求胜率提升。
    gap_relief ∈ [0,1] 表示候选对决定性竞争差距的缓解比例。"""
    score = cand_pain_relief - 0.3 * cost + 0.4 * novelty + w_gap * gap_relief
    promoted = (score > 0.0 and ab_win_lift >= tau_win)
    return {"score": round(score, 3), "promoted": promoted,
            "ab_win_lift": ab_win_lift,
            "reason": ("A/B 胜率提升达标" if promoted
                       else "胜率提升不足或分数为负，保持 provisional")}


# ==================== 5. 评估与演示 ====================


def evaluate(rivals: Sequence[RivalProfile], n_episodes: int = 600,
             seed: int = 7) -> Dict[str, Dict[str, float]]:
    rng = random.Random(seed)
    names = ["fixed", "max_quality", "own_opt", "rival", "oracle"]
    acc: Dict[str, Dict[str, List[float]]] = {
        n: {"win": [], "success": [], "time": [], "hard_miss": [],
            "compute": [], "boost": []} for n in names}
    for _ in range(n_episodes):
        table = sample_actual_table(rng)
        results = {
            "fixed": simulate_static(DEFAULT_LEVELS, table, rivals),
            "max_quality": simulate_static(
                tuple(len(m.levels) - 1 for m in MODULES), table, rivals),
            "own_opt": simulate_own_opt(table, rivals),
            "rival": simulate_rival(table, rivals),
            "oracle": simulate_oracle(table, rivals),
        }
        for n, r in results.items():
            acc[n]["win"].append(r["win"])
            acc[n]["success"].append(r["success"])
            acc[n]["time"].append(r["total_time"])
            acc[n]["hard_miss"].append(1.0 if r["hard_miss"] else 0.0)
            acc[n]["compute"].append(r["mean_compute"])
            acc[n]["boost"].append(r["mean_boost"])
    out: Dict[str, Dict[str, float]] = {}
    for n in names:
        out[n] = {
            "win": sum(acc[n]["win"]) / n_episodes,
            "success": sum(acc[n]["success"]) / n_episodes,
            "time": sum(acc[n]["time"]) / n_episodes,
            "hard_miss": sum(acc[n]["hard_miss"]) / n_episodes,
            "compute": sum(acc[n]["compute"]) / n_episodes,
            "boost": sum(acc[n]["boost"]) / n_episodes,
        }
    return out


def demo() -> None:
    print("=" * 78)
    print("RIVAL-EMBC 合成自检：竞品拆解 / 实时 anytime 调度 / 竞争感知降级")
    print("=" * 78)

    rivals = build_default_rivals()
    # 用 ERIM 固定等级策略的典型表现作为“我们当前基线”做竞品拆解
    fixed_success = 1.0
    for ctype in CHUNK_TYPES:
        fixed_success *= chunk_success(BASE_RATE[ctype], DEFAULT_BOOST)
    fixed_time = ACTUATION_MS * len(CHUNK_TYPES) + 0.86 * _wcet(DEFAULT_LEVELS) * len(CHUNK_TYPES)
    report = analyze_rivals(fixed_success, fixed_time, rivals)
    print("\n[Demo 1] 竞品矩阵与竞争包络")
    print(f"  我方 ERIM 基线: success={fixed_success:.3f}, ~p95_time={report.ours_p95:.1f} ms")
    print(f"  竞争包络: max_success={report.envelope_success:.3f}, "
          f"min_p95={report.envelope_p95:.1f} ms")
    for row in report.rows:
        print(f"  {row['rival']:<9s} p={row['success']:.3f} "
              f"mean={row['mean_t']:.0f}ms p95={row['p95_t']:.0f}ms | "
              f"gap_success={row['gap_success']:+.3f} gap_p95={row['gap_p95']:+.0f}ms")
    print(f"  决定性差距: {report.decisive_gaps}")

    print("\n[Demo 2] anytime 模块等级与 WCET 可行 Pareto 前沿（硬 deadline=60ms）")
    fr = frontier()
    print(f"  mandatory={MANDATORY_MS:.0f}ms; slack={HARD_DEADLINE_MS - MANDATORY_MS:.0f}ms; "
          f"Pareto 点数={len(fr)}")
    for cost, boost, levels in fr[::max(1, len(fr) // 8)]:
        print(f"  opt_cost={cost:2d}ms boost=+{boost:.3f} levels={levels}")
    print("  （任一等级均可随时返回合法动作：anytime 契约）")

    print("\n[Demo 3] 多竞品混合环境：策略对比（600 episodes）")
    table = evaluate(rivals, n_episodes=600, seed=7)
    header = (f"  {'policy':<12s} {'win':>7s} {'success':>7s} "
              f"{'time(ms)':>9s} {'hardMiss':>9s} {'compute':>8s} {'boost':>7s}")
    print(header)
    for name in ["fixed", "max_quality", "own_opt", "rival", "oracle"]:
        m = table[name]
        print(f"  {name:<12s} {m['win']:.4f} {m['success']:.4f} "
              f"{m['time']:9.1f} {m['hard_miss']:9.3f} "
              f"{m['compute']:8.2f} {m['boost']:7.3f}")
    ratio = table["rival"]["win"] / max(1e-9, table["oracle"]["win"])
    print(f"  经验竞争比（RIVAL / clairvoyant oracle） = {ratio:.4f}")

    print("\n[Demo 4] 竞争 regime 自适应：不同竞品画像下 RIVAL 如何改变策略")
    for rival_name in ["Speedster", "Balanced", "Reliable", "Bursty"]:
        only = [r for r in rivals if r.name == rival_name]
        res = evaluate(only, n_episodes=300, seed=17)
        rv, oo = res["rival"], res["own_opt"]
        print(f"  vs {rival_name:<9s}: RIVAL win={rv['win']:.3f} "
              f"(success={rv['success']:.3f}, compute={rv['compute']:.1f}ms) | "
              f"own_opt win={oo['win']:.3f} "
              f"(success={oo['success']:.3f}, compute={oo['compute']:.1f}ms) "
              f"Δwin={rv['win'] - oo['win']:+.3f}")

    print("\n[Demo 5] 竞争校准的创新验证门（承袭 ERIM 挖掘模块）")
    gate = competitive_innovation_gate(
        cand_pain_relief=0.60, cost=0.40, novelty=0.32,
        gap_relief=0.75, ab_win_lift=0.035, tau_win=0.02)
    print(f"  candidate gap_relief=0.75, A/B win_lift=0.035 -> {gate}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
