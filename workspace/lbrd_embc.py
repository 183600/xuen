from __future__ import annotations
from dataclasses import dataclass, field
from collections import deque
from typing import Dict, List, Optional, Tuple
import math
import numpy as np


# ==================== 1. 排行榜与竞争者模型 ====================

@dataclass
class LeaderboardModel:
    """排行榜场模型：维护竞争者分数分布，计算平滑名次效用与 top-k 阈值。"""
    pub_scores: np.ndarray
    final_scores: np.ndarray
    k_frac: float = 0.20
    tau: float = 0.025

    def __post_init__(self) -> None:
        self.pub_scores = np.sort(np.asarray(self.pub_scores, dtype=float))
        self.final_scores = np.sort(np.asarray(self.final_scores, dtype=float))

    def threshold(self, final: bool = False) -> float:
        arr = self.final_scores if final else self.pub_scores
        k = max(1, int(round(self.k_frac * len(arr))))
        return float(arr[-k])

    def smooth_rank_utility(self, score: float, final: bool = False) -> float:
        arr = self.final_scores if final else self.pub_scores
        # 击败随机竞争者的平滑概率（单调、可微、名次信息的连续替代）
        return float(np.mean(1.0 / (1.0 + np.exp(-(score - arr) / self.tau))))

    def threshold_bonus(self, score: float, final: bool = False) -> float:
        theta = self.threshold(final=final)
        return float(1.0 / (1.0 + math.exp(-(score - theta) / self.tau)))

    def topk_probability(self, score: float, sigma: float = 0.015,
                         final: bool = False) -> float:
        theta = self.threshold(final=final)
        if sigma <= 1e-12:
            return 1.0 if score >= theta else 0.0
        z = (score - theta) / (sigma * math.sqrt(2.0))
        return float(0.5 * (1.0 + math.erf(z)))

    def rank(self, score: float, final: bool = False) -> int:
        arr = self.final_scores if final else self.pub_scores
        return int(1 + np.sum(arr > score))


# ==================== 2. 策略库与真实/公开指标 ====================

@dataclass(frozen=True)
class PolicyProfile:
    name: str
    official: float
    progress: float
    generalize: float
    safe: float
    affect: float
    fto: float
    deadline: float
    cost: float
    overfit: float

    def features(self, lm: LeaderboardModel) -> Dict[str, float]:
        return {
            "official": self.official,
            "progress": self.progress,
            "generalize": self.generalize,
            "safe": self.safe,
            "affect": self.affect,
            "fto": self.fto,
            "deadline": self.deadline,
            "cost": -self.cost,
            "overfit": -self.overfit,
            "rank_bonus": lm.threshold_bonus(self.official),
        }


def default_policy_library() -> List[PolicyProfile]:
    return [
        PolicyProfile("safe_slow",       0.60, 0.60, 0.78, 0.98, 0.90, 1.00, 0.96, 0.35, 0.05),
        PolicyProfile("balanced",        0.76, 0.85, 0.84, 0.95, 0.86, 1.00, 0.93, 0.55, 0.08),
        PolicyProfile("overfit_shortcut",0.90, 0.90, 0.42, 0.78, 0.55, 1.00, 0.80, 0.50, 0.85),
        PolicyProfile("reckless_fast",   0.85, 0.80, 0.50, 0.42, 0.35, 0.75, 0.55, 0.30, 0.70),
        PolicyProfile("affect_sync",     0.73, 0.78, 0.74, 0.92, 0.99, 1.00, 0.90, 0.60, 0.10),
        PolicyProfile("generalist",      0.68, 0.70, 0.95, 0.93, 0.80, 1.00, 0.95, 0.65, 0.05),
        PolicyProfile("latency_robust",  0.75, 0.82, 0.88, 0.94, 0.78, 1.00, 0.99, 0.58, 0.12),
        PolicyProfile("fto_risk",        0.83, 0.85, 0.48, 0.70, 0.45, 0.15, 0.72, 0.32, 0.75),
    ]


# 真值最终分（隐藏私榜/留出分布）：官方分只占一部分，且惩罚过拟合、FTO/安全/截止违例
def final_score(p: PolicyProfile) -> float:
    s = (0.55 * p.official + 0.25 * p.generalize + 0.12 * p.safe
         + 0.08 * p.affect - 0.35 * p.overfit - 0.05 * p.cost)
    s -= 0.50 * max(0.0, 0.90 - p.fto)
    s -= 0.40 * max(0.0, 0.85 - p.safe)
    s -= 0.40 * max(0.0, 0.85 - p.deadline)
    return float(s)


# ==================== 3. 奖励设计与 Reward Hacking 审计 ====================

WEIGHT_KEYS = ("official", "progress", "generalize", "safe", "affect",
               "fto", "deadline", "cost", "overfit", "rank_bonus")


@dataclass
class RewardSpec:
    weights: Dict[str, float]
    name: str = "custom"

    def score(self, p: PolicyProfile, lm: LeaderboardModel) -> float:
        f = p.features(lm)
        return float(sum(self.weights.get(k, 0.0) * f[k] for k in WEIGHT_KEYS))


@dataclass
class AuditReport:
    overfit_gap: float
    fto_ok: bool
    safe_ok: bool
    deadline_ok: bool
    component_collapse: bool
    risk: float
    flags: List[str] = field(default_factory=list)


class RewardHackingAudit:
    """反奖励劫持审计：公开-验证差、约束违例、分量塌缩。"""
    def __init__(self, min_safe: float = 0.85, min_fto: float = 0.90,
                 min_deadline: float = 0.85, min_gen: float = 0.60,
                 min_affect: float = 0.50):
        self.min_safe = min_safe
        self.min_fto = min_fto
        self.min_deadline = min_deadline
        self.min_gen = min_gen
        self.min_affect = min_affect

    def audit(self, p: PolicyProfile,
              dev_public: Optional[float] = None,
              val_public: Optional[float] = None) -> AuditReport:
        val = p.generalize if val_public is None else val_public
        dev = p.official if dev_public is None else dev_public
        gap = max(0.0, dev - val)
        fto_ok = p.fto >= self.min_fto
        safe_ok = p.safe >= self.min_safe
        dl_ok = p.deadline >= self.min_deadline
        collapse = (p.generalize < self.min_gen or p.safe < self.min_safe
                    or p.affect < self.min_affect or p.fto < self.min_fto)
        flags: List[str] = []
        if gap > 0.20:
            flags.append("public_overfit")
        if not fto_ok:
            flags.append("fto_violation")
        if not safe_ok:
            flags.append("safety_violation")
        if not dl_ok:
            flags.append("deadline_violation")
        if collapse:
            flags.append("component_collapse")
        risk = float(np.clip(
            1.2 * gap
            + 1.5 * max(0.0, self.min_fto - p.fto)
            + 1.2 * max(0.0, self.min_safe - p.safe)
            + 1.0 * max(0.0, self.min_deadline - p.deadline)
            + 0.8 * max(0.0, self.min_gen - p.generalize),
            0.0, 1.0))
        return AuditReport(gap, fto_ok, safe_ok, dl_ok, collapse, risk, flags)

    def feasible(self, p: PolicyProfile) -> bool:
        return (p.fto >= self.min_fto and p.safe >= self.min_safe
                and p.deadline >= self.min_deadline)


# ==================== 4. 双层奖励优化器 ====================

class BilevelRewardDesigner:
    """外层：选择奖励权重 psi 最大化留出验证名次效用；内层：策略对 r_psi 求最优响应。"""

    def __init__(self, policies: List[PolicyProfile], lm: LeaderboardModel,
                 audit: RewardHackingAudit, seed: int = 0,
                 n_candidates: int = 1200):
        self.policies = policies
        self.lm = lm
        self.audit = audit
        self.rng = np.random.default_rng(seed)
        self.n_candidates = n_candidates
        self.trace: List[Dict[str, float]] = []

    def best_response(self, spec: RewardSpec,
                      feasible_only: bool = False) -> PolicyProfile:
        pool = [p for p in self.policies if self.audit.feasible(p)] if feasible_only else self.policies
        if not pool:
            pool = self.policies
        return max(pool, key=lambda p: spec.score(p, self.lm))

    def outer_objective(self, p: PolicyProfile,
                        sigma: float = 0.015, n_val: int = 200) -> float:
        rng = np.random.default_rng(12345)
        base = final_score(p)
        draws = base + rng.normal(0.0, sigma, size=n_val)
        # 验证集上的期望名次效用 + 最终分，减去约束/劫持风险
        rank_u = np.mean([self.lm.smooth_rank_utility(float(x), final=True) for x in draws])
        topk = float(np.mean([self.lm.topk_probability(float(x), sigma=sigma, final=True)
                              for x in draws]))
        rep = self.audit.audit(p)
        pen = (2.5 * rep.risk
               + 10.0 * max(0.0, 0.90 - p.fto)
               + 8.0 * max(0.0, 0.85 - p.safe)
               + 8.0 * max(0.0, 0.85 - p.deadline))
        return float(2.0 * rank_u + 0.5 * topk + 0.8 * base - pen)

    def random_weight(self) -> Dict[str, float]:
        # 半稀疏 Dirichlet：让不同项有机会被关掉，避免均匀权重平均化
        alpha = np.array([0.55, 0.45, 0.75, 0.85, 0.45, 0.85, 0.70, 0.35, 0.65, 0.45])
        w = self.rng.dirichlet(alpha)
        # 随机置零部分小权重，制造稀疏奖励设计
        mask = self.rng.random(len(w)) > 0.18
        if mask.sum() >= 2:
            w = w * mask
        w = w / max(w.sum(), 1e-9)
        return {k: float(v) for k, v in zip(WEIGHT_KEYS, w)}

    def search(self, feasible_only: bool = False) -> Tuple[RewardSpec, PolicyProfile, float]:
        candidates: List[RewardSpec] = [
            RewardSpec({"official": 1.0}, name="official_only"),
            RewardSpec({"rank_bonus": 1.0}, name="rank_only"),
        ]
        for i in range(self.n_candidates):
            candidates.append(RewardSpec(self.random_weight(), name=f"rand_{i}"))

        best_spec, best_p, best_val = None, None, -1e9
        for spec in candidates:
            p = self.best_response(spec, feasible_only=feasible_only)
            mechanism_prior = 0.005 * sum(
                spec.weights.get(k, 0.0)
                for k in ("generalize", "overfit", "safe", "fto", "deadline", "rank_bonus"))
            val = self.outer_objective(p) + mechanism_prior
            if val > best_val:
                best_spec, best_p, best_val = spec, p, val
        self.trace = [{"best_val": best_val, "policy": best_p.name,
                       "spec": best_spec.name}]
        return best_spec, best_p, best_val


# ==================== 5. 排行榜提交/冒险决策 ====================

@dataclass
class SubmissionDecision:
    action: str            # SUBMIT / CONTINUE
    p_topk: float
    expected_rank_u: float
    rationale: str


class LeaderboardSubmissionPolicy:
    """在公开榜噪声下决定是否提交当前成绩：安全提交 vs 继续训练/重跑。"""
    def __init__(self, lm: LeaderboardModel, improvement: float = 0.03,
                 cost: float = 0.015, tau: float = 0.025):
        self.lm = lm
        self.improvement = improvement
        self.cost = cost
        self.tau = tau

    def decide(self, mean: float, std: float, attempts_left: int) -> SubmissionDecision:
        p_topk = self.lm.topk_probability(mean, sigma=max(std, 1e-4), final=False)
        cur_u = self.lm.smooth_rank_utility(mean, final=False)
        if attempts_left <= 0:
            return SubmissionDecision("SUBMIT", p_topk, cur_u, "no attempts left")
        # 若继续改进的期望名次收益 > 成本才会继续
        mu_next = mean + self.improvement
        next_u = self.lm.smooth_rank_utility(mu_next, final=False) - self.cost
        if next_u > cur_u + 0.005 and p_topk < 0.80:
            return SubmissionDecision("CONTINUE", p_topk, cur_u,
                                      f"gap to threshold={self.lm.threshold()-mean:.3f}")
        return SubmissionDecision("SUBMIT", p_topk, cur_u,
                                  "already above threshold or improvement not worth cost")


# ==================== 6. 与块级控制器耦合的奖励整形 ====================

def potential_based_chunk_reward(official_delta: float, progress: float,
                                 prev_potential: float, next_potential: float,
                                 gamma: float = 0.99,
                                 dense_weight: float = 0.2) -> float:
    """PBRS：dense progress 仅以势函数差分进入，理论上不改变最优策略。"""
    shaping = gamma * next_potential - prev_potential
    return float(official_delta + dense_weight * shaping + 0.05 * progress)


def concrete_reward_design_report() -> Dict[str, object]:
    """把外层的奖励权重翻译成块级/回合级奖励项及硬约束。"""
    return {
        "chunk_level": {
            "official_delta": "官方分增量（仅块结束时结算）",
            "progress": "事件自动机里程碑推进（PBRS 势函数差分）",
            "safety": "安全违反平方惩罚（硬约束乘子）",
            "affect": "人像一致速度/交互项",
            "fto": "FTO=0 材料一票否决 + 大负惩罚",
            "deadline": "块 deadline/陈旧状态超时惩罚",
            "cost": "材料切换与通信成本",
            "overfit": "公开探针与本地留出探针的差值惩罚",
        },
        "terminal_rank_bonus": "sigmoid((ρ_pub - θ_k)/τ)，仅在回合结束加入，避免扭曲块内最优策略",
        "hard_constraints": ["safety >= 0.85", "fto >= 0.90", "deadline >= 0.85"],
    }



# ==================== 6b. 非平稳排行榜下的在线奖励设计选择 ====================

class OnlineLeaderboardBandit:
    """滑动窗口 UCB：在非平稳排行榜/验证分布下在线选择奖励设计候选。"""

    def __init__(self, arms: List[str], regime_table: np.ndarray,
                 window: int = 24, exploration: float = 0.3, seed: int = 0):
        self.arms = arms
        self.table = np.asarray(regime_table, dtype=float)
        self.window = window
        self.exploration = exploration
        self.rng = np.random.default_rng(seed)
        self.windows = [deque(maxlen=window) for _ in arms]

    def run(self, regimes: List[int], noise: float = 0.015) -> Dict[str, object]:
        online_rewards: List[float] = []
        chosen: List[int] = []
        regime_noise = self.rng.normal(0.0, noise, size=len(regimes))
        for t, r in enumerate(regimes):
            scores: List[float] = []
            for a in range(len(self.arms)):
                win = self.windows[a]
                if not win:
                    scores.append(1.0)  # 乐观初始化，保证每个候选都被试过
                else:
                    scores.append(float(np.mean(win)
                                        + self.exploration * math.sqrt(
                                            math.log(t + 1) / len(win))))
            arm = int(np.argmax(scores))
            obs = float(self.table[r, arm] + regime_noise[t])
            online_rewards.append(obs)
            chosen.append(arm)
            self.windows[arm].append(obs)
        n = len(regimes)
        regime_counts = np.bincount(regimes, minlength=self.table.shape[0])
        oracle_by_regime = self.table.max(axis=1)
        oracle_mean = float(np.sum(oracle_by_regime * (regime_counts / max(1, n))))
        fixed_means = self.table.mean(axis=0)
        best_fixed_idx = int(np.argmax(fixed_means))
        online_mean = float(np.mean(online_rewards))
        return {
            "online_mean": online_mean,
            "best_fixed_arm": self.arms[best_fixed_idx],
            "best_fixed_mean": float(fixed_means[best_fixed_idx]),
            "oracle_mean": oracle_mean,
            "regret_vs_oracle": float(oracle_mean - online_mean),
            "final_window_means": {
                a: (round(float(np.mean(w)), 3) if w else None)
                for a, w in zip(self.arms, self.windows)},
            "n_rounds": n,
        }


def online_bandit_demo() -> Dict[str, object]:
    arms = ["official_only", "rank_only", "balanced", "generalist", "safety_first", "affect_sync"]
    table = np.array([
        [0.82, 0.85, 0.78, 0.70, 0.62, 0.66],  # 公开榜冲刺期
        [0.40, 0.45, 0.78, 0.86, 0.72, 0.62],  # 私榜泛化期
        [0.52, 0.55, 0.75, 0.72, 0.84, 0.60],  # 延迟拥塞期
        [0.50, 0.55, 0.74, 0.70, 0.76, 0.88],  # 人像焦虑期
    ])
    regimes = ([0] * 12 + [1] * 16 + [2] * 12 + [3] * 12) * 2
    bandit = OnlineLeaderboardBandit(arms, table, window=24, exploration=0.3, seed=5)
    return bandit.run(regimes)

# ==================== 7. 合成自检 ====================

def build_leaderboard(seed: int = 7, n_comp: int = 60) -> LeaderboardModel:
    rng = np.random.default_rng(seed)
    pub = np.clip(rng.normal(0.70, 0.10, size=n_comp), 0.0, 1.0)
    fin = np.clip(rng.normal(0.66, 0.11, size=n_comp), 0.0, 1.0)
    return LeaderboardModel(pub, fin)


def demo() -> None:
    lm = build_leaderboard()
    policies = default_policy_library()
    audit = RewardHackingAudit()
    print("=" * 78)
    print("[Demo 1] 排行榜 threshold / 名次效用")
    print(f"  public k-th threshold = {lm.threshold(final=False):.3f} | "
          f"final k-th threshold = {lm.threshold(final=True):.3f} | k_frac={lm.k_frac}")
    for p in [x for x in policies if x.name in ("balanced", "overfit_shortcut", "generalist", "reckless_fast")]:
        print(f"  {p.name:<17s} pub={p.official:.2f} final={final_score(p):.3f} "
              f"rank_u_pub={lm.smooth_rank_utility(p.official):.3f} "
              f"rank_u_fin={lm.smooth_rank_utility(final_score(p), final=True):.3f} "
              f"topk_fin={lm.topk_probability(final_score(p), final=True):.3f}")
    print()

    print("=" * 78)
    print("[Demo 2] 奖励设计对照：官方分单一奖励 vs 名次奖励 vs 手工平衡 vs LB-RD 双层优化")
    designs = {
        "B1_official_only": RewardSpec({"official": 1.0}, "official_only"),
        "B2_rank_only": RewardSpec({"rank_bonus": 1.0}, "rank_only"),
        "B3_manual_balanced": RewardSpec({"official": 0.20, "progress": 0.08,
                                          "generalize": 0.17, "safe": 0.16,
                                          "affect": 0.05, "fto": 0.12,
                                          "deadline": 0.10, "cost": 0.05,
                                          "overfit": 0.07}, "manual_balanced"),
        "B4_safety_first": RewardSpec({"generalize": 0.25, "safe": 0.30,
                                       "fto": 0.20, "deadline": 0.15,
                                       "affect": 0.05, "official": 0.05}, "safety_first"),
    }
    for label, spec in designs.items():
        p = max(policies, key=lambda x: spec.score(x, lm))
        rep = audit.audit(p)
        print(f"  {label:<20s} -> {p.name:<17s} pub={p.official:.2f} final={final_score(p):.3f} "
              f"topk_pub={lm.topk_probability(p.official):.3f} "
              f"topk_fin={lm.topk_probability(final_score(p), final=True):.3f} "
              f"risk={rep.risk:.2f} flags={rep.flags}")

    designer = BilevelRewardDesigner(policies, lm, audit, seed=3, n_candidates=3000)
    spec_b, p_b, val_b = designer.search(feasible_only=False)
    rep_b = audit.audit(p_b)
    print(f"  {'B5_LB_RD_EMBC':<20s} -> {p_b.name:<17s} pub={p_b.official:.2f} final={final_score(p_b):.3f} "
          f"topk_pub={lm.topk_probability(p_b.official):.3f} "
          f"topk_fin={lm.topk_probability(final_score(p_b), final=True):.3f} "
          f"risk={rep_b.risk:.2f} flags={rep_b.flags}")
    top_w = sorted(((k, v) for k, v in spec_b.weights.items() if v > 0.02),
                   key=lambda kv: -kv[1])
    print("  selected reward weights:", ", ".join(f"{k}={v:.3f}" for k, v in top_w))
    print(f"  outer validation objective = {val_b:.3f}")
    print()

    print("=" * 78)
    print("[Demo 3] 反 Reward Hacking 审计：过拟合策略 vs 平衡策略")
    for p in [x for x in policies if x.name in ("overfit_shortcut", "balanced", "fto_risk")]:
        rep = audit.audit(p)
        print(f"  {p.name:<17s} gap={rep.overfit_gap:.2f} feasible={audit.feasible(p)} "
              f"risk={rep.risk:.2f} flags={rep.flags}")
    print()

    print("=" * 78)
    print("[Demo 4] 排行榜提交决策：落后阈值 / 已超阈值 / 剩余次数耗尽")
    sp = LeaderboardSubmissionPolicy(lm)
    for mean, std, left, note in [(0.70, 0.025, 3, "behind"),
                                  (0.83, 0.020, 3, "above"),
                                  (0.72, 0.030, 0, "no-attempts")]:
        d = sp.decide(mean, std, left)
        print(f"  {note:<12s} score={mean:.2f}±{std:.3f} left={left} -> {d.action:<8s} "
              f"p_topk={d.p_topk:.3f} rank_u={d.expected_rank_u:.3f} ({d.rationale})")
    print()

    print("=" * 78)
    print("[Demo 5] 块级奖励整形（PBRS 势函数差分，不改变最优策略）")
    shapes = []
    for prog in (0.0, 0.25, 0.5, 0.75, 1.0):
        r = potential_based_chunk_reward(0.1, prog, prog, prog + 0.1)
        shapes.append(round(r, 3))
    print(f"  chunk rewards along progress [0,0.25,0.5,0.75,1.0]: {shapes}")
    print("  concrete design:", concrete_reward_design_report()["hard_constraints"])
    print()

    print("=" * 78)
    print("[Demo 6] 非平稳排行榜：滑动窗口 UCB 在线选择奖励设计（观测=留出验证探针分）")
    ob = online_bandit_demo()
    print(f"  rounds={ob['n_rounds']} online_mean={ob['online_mean']:.3f} "
          f"best_fixed={ob['best_fixed_arm']}({ob['best_fixed_mean']:.3f}) "
          f"oracle={ob['oracle_mean']:.3f} regret={ob['regret_vs_oracle']:.3f}")
    print(f"  final window means: {ob['final_window_means']}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
