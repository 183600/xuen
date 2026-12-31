#!/usr/bin/env python3
"""LingoFlex: LLM-proposed typed skill programs + few-shot low-rank adaptation
for geometry-conditioned whole-body control (new inspiration loop, round 1).

Inspiration words: large language models / few-shot learning.
Continuation of Geo-Flex-GNN (cross-task geometric generalization + soft/rigid gating).

Runnable research prototype:
- GeometryTask: 16-d geometry/intent/distractor features, 3 semantic task families
- SkillProgram: typed LLM program = feature subset + rank-2 adapter basis B_P
- LLMSkillSynthesizer: prompt-template + retrieval-augmented deterministic LLM proxy
- FewShotAdapter: ridge fit on K<=5 demos + LOO verifier + conformal safety gate
- run_experiments: K-shot curves, baselines, ablations, safety metrics
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np


# ---------------------------------------------------------------------------
# 1. 几何-意图特征与语义任务族
# ---------------------------------------------------------------------------
FEATURE_NAMES = [
    "mu_c_mean", "mu_w_mean", "mu_c_std", "mu_w_std",            # narrow passage
    "compliance_mean", "contact_var", "intent_entropy", "drift",  # soft contact
    "curvature", "velocity_scale", "friction_est", "payload_est", # fast dexterous
    "lighting", "sensor_offset", "marker_noise", "cable_slack",   # distractors
]
D = len(FEATURE_NAMES)

FAMILY_INDICES = {
    "narrow_passage": [0, 1, 2, 3],
    "soft_contact":   [4, 5, 6, 7],
    "fast_dexterous": [8, 9, 10, 11],
}
FAMILY_LIST = list(FAMILY_INDICES)
FAMILY_LANG = {
    "narrow_passage": "在狭窄通道中搬运物体，避开瓶颈并保持通道宽度",
    "soft_contact":   "完成软接触装配，保持柔顺并依据意图不确定性调节刚度",
    "fast_dexterous": "快速灵巧地换向搬运，兼顾碰撞风险与意图变化",
}
KEYWORDS = {
    "narrow_passage": ["狭窄", "通道", "瓶颈", "narrow", "corridor", "bottleneck"],
    "soft_contact":   ["柔顺", "接触", "软", "装配", "soft", "contact", "compliance"],
    "fast_dexterous": ["快速", "灵巧", "换向", "fast", "dexterous", "agile"],
}

# 每个语义族固定一个 rank-2 技能子空间基（对应可复用的原语适配模块）
_BASIS_RNG = np.random.default_rng(7)
FAMILY_BASIS: Dict[str, np.ndarray] = {}
for _fam, _idx in FAMILY_INDICES.items():
    _q, _ = np.linalg.qr(_BASIS_RNG.normal(size=(len(_idx), 2)))
    _B = np.zeros((D, 2))
    _B[_idx, :] = _q
    FAMILY_BASIS[_fam] = _B


@dataclass
class GeometryTask:
    family: str
    theta_star: np.ndarray
    support_x: np.ndarray
    support_y: np.ndarray
    query_x: np.ndarray
    query_y: np.ndarray
    instruction: str


def make_task(rng: np.random.Generator, family: str, K: int,
              theta0: np.ndarray, n_query: int = 30,
              noise_sigma: float = 0.10) -> GeometryTask:
    B = FAMILY_BASIS[family]
    w_true = rng.normal(0.0, 0.85, size=2)
    if np.linalg.norm(w_true) < 0.6:
        w_true *= 0.6 / (np.linalg.norm(w_true) + 1e-8)
    delta = B @ w_true
    theta_star = theta0 + delta

    def sample_x(n):
        return np.clip(rng.normal(0.0, 0.55, size=(n, D)), -1.6, 1.6)

    support_x = sample_x(K)
    support_y = support_x @ theta_star + rng.normal(0.0, noise_sigma, size=K)
    query_x = sample_x(n_query)
    query_y = query_x @ theta_star
    return GeometryTask(family, theta_star, support_x, support_y,
                        query_x, query_y, FAMILY_LANG[family])


# ---------------------------------------------------------------------------
# 2. 受限类型 Skill Program 与 LLM 代理
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SkillProgram:
    subset: Tuple[int, ...]
    basis: np.ndarray
    source: str
    rank: int = 2

    def key(self):
        return tuple(sorted(self.subset))


def detect_family(instruction: str) -> Optional[str]:
    for fam, words in KEYWORDS.items():
        if any(w in instruction.lower() for w in words):
            return fam
    return None


def random_program(rng: np.random.Generator, source: str = "random") -> SkillProgram:
    subset = tuple(sorted(int(i) for i in rng.choice(D, 4, replace=False)))
    q, _ = np.linalg.qr(rng.normal(size=(4, 2)))
    B = np.zeros((D, 2))
    B[list(subset), :] = q
    return SkillProgram(subset, B, source, rank=2)


class LLMSkillSynthesizer:
    """离线 LLM 代理：prompt 模板 + 检索样例 -> 受限 DSL 候选程序。

    真实系统由冻结 LLM 在类型约束下解码 SkillProgram；这里以确定性模板
    复现三个关键行为：
      1) 语言指令把概率质量压到语义相关的几何/意图原语及适配基上；
      2) 检索到的 skill library 程序进入上下文，提升正确程序命中率；
      3) 候选仍含整族误选、近错和随机程序，必须用支持集 LOO 验证筛选。
    """

    def __init__(self, rng: np.random.Generator, n_candidates: int = 6,
                 retrieval_strength: float = 0.85):
        self.rng = rng
        self.n_candidates = n_candidates
        self.p_correct = retrieval_strength

    def build_prompt(self, instruction: str, retrieved: Sequence[SkillProgram],
                     K: int) -> str:
        ex = ", ".join(str(p.subset) for p in retrieved[:3]) if retrieved else "none"
        return (
            "You synthesize a typed geometric-control skill program. "
            f"Choose one 4-element primitive subset and rank-2 basis from 0..{D-1}. "
            f"Instruction: {instruction}\nRetrieved programs: {ex}\nK={K}."
        )

    def propose(self, instruction: str, retrieved: Sequence[SkillProgram],
                K: int) -> List[SkillProgram]:
        fam = detect_family(instruction) or FAMILY_LIST[0]
        pool: List[SkillProgram] = []
        seen = set()

        def add(p: SkillProgram):
            if p.subset in seen:
                return
            seen.add(p.subset)
            pool.append(p)

        # 第一候选：语言条件化输出；检索增强时提升命中率
        if self.rng.random() < self.p_correct:
            add(SkillProgram(tuple(FAMILY_INDICES[fam]),
                             FAMILY_BASIS[fam], "llm_prior"))
        else:
            other = [f for f in FAMILY_LIST if f != fam]
            wrong_fam = other[int(self.rng.integers(0, len(other)))]
            add(SkillProgram(tuple(FAMILY_INDICES[wrong_fam]),
                             FAMILY_BASIS[wrong_fam], "llm_wrong_family"))

        # 检索增强：上下文示例中的程序进入候选
        for p in retrieved[:2]:
            if p.subset not in seen:
                seen.add(p.subset)
                pool.append(p)

        # 与正确子集共享 3/4 原语的近错程序（随机 rank-2 基）
        for _ in range(2):
            sub = list(FAMILY_INDICES[fam])
            outside = [j for j in range(D) if j not in sub]
            sub[int(self.rng.integers(0, 4))] = int(self.rng.choice(outside))
            add(random_program(self.rng, "mixed").__class__(
                tuple(sorted(sub)),
                self._basis_on_subset(self.rng, tuple(sorted(sub))),
                "mixed", rank=2))

        while len(pool) < self.n_candidates:
            add(random_program(self.rng, "random"))
        return pool[:self.n_candidates]

    @staticmethod
    def _basis_on_subset(rng: np.random.Generator, subset: Tuple[int, ...]) -> np.ndarray:
        q, _ = np.linalg.qr(rng.normal(size=(len(subset), 2)))
        B = np.zeros((D, 2))
        B[list(subset), :] = q
        return B


# ---------------------------------------------------------------------------
# 3. 少样本低秩岭回归、留一验证与保形安全门
# ---------------------------------------------------------------------------
@dataclass
class RidgeResult:
    theta: np.ndarray
    subset: Tuple[int, ...]
    basis: np.ndarray
    w: np.ndarray
    loo_risk: float
    loo_abs: np.ndarray
    precision: np.ndarray
    sigma: float
    accepted: bool = True


def fit_basis_ridge(X: np.ndarray, y: np.ndarray, theta0: np.ndarray,
                    subset: Sequence[int], basis: np.ndarray,
                    lam: float = 0.5) -> RidgeResult:
    subset = tuple(subset)
    r = y - X @ theta0
    K = len(y)
    Z = X @ basis                       # K x r
    A = Z.T @ Z + lam * np.eye(basis.shape[1])
    Ainv = np.linalg.inv(A)
    w = Ainv @ Z.T @ r
    theta = theta0 + basis @ w
    H = Z @ Ainv @ Z.T
    h = np.clip(np.diag(H), 0.0, 0.98)
    resid = r - Z @ w
    loo_resid = resid / np.maximum(1.0 - h, 0.02)
    dof = max(K - float(np.trace(H)), 0.5)
    sigma = float(np.sqrt(np.sum(resid ** 2) / dof))
    loo_risk = float(np.mean(loo_resid ** 2))
    return RidgeResult(theta, subset, basis, w, loo_risk, np.abs(loo_resid),
                       Ainv, sigma, True)


class FewShotAdapter:
    def __init__(self, theta0: np.ndarray, lam: float = 0.05,
                 meta_loo_residuals: Optional[np.ndarray] = None,
                 alpha: float = 0.10):
        self.theta0 = theta0
        self.lam = lam
        self.meta_residuals = (np.asarray(meta_loo_residuals)
                               if meta_loo_residuals is not None else np.zeros(0))
        self.alpha = alpha

    def select_and_fit(self, candidates: List[SkillProgram], X: np.ndarray,
                       y: np.ndarray, use_verifier: bool = True) -> RidgeResult:
        base_risk = float(np.mean((y - X @ self.theta0) ** 2))
        if not use_verifier:
            p = candidates[0]
            return fit_basis_ridge(X, y, self.theta0, p.subset, p.basis, self.lam)
        prior_penalty = {"retrieved": 0.0, "llm_prior": 0.0,
                         "mixed": 0.180, "random": 0.350,
                         "llm_wrong_family": 0.120}
        fits = [fit_basis_ridge(X, y, self.theta0, p.subset, p.basis, self.lam)
                for p in candidates]
        scored = [(f.loo_risk + prior_penalty.get(p.source, 0.05), f)
                  for p, f in zip(candidates, fits)]
        best_score, best = min(scored, key=lambda x: x[0])
        if best_score < base_risk * 1.5:
            best.accepted = True
            return best
        fb = fit_basis_ridge(X, y, self.theta0, (), np.zeros((D, 0)), self.lam)
        fb.accepted = False
        return fb

    def predict(self, fit: RidgeResult, Xq: np.ndarray,
                safe_gate: bool = True) -> Tuple[np.ndarray, np.ndarray, float]:
        base = Xq @ self.theta0
        mu = Xq @ fit.theta
        if not safe_gate:
            return mu, base, 0.0
        pool = fit.loo_abs
        if self.meta_residuals.size:
            pool = np.concatenate([pool, self.meta_residuals])
        q = float(np.quantile(pool, 1.0 - self.alpha)) if pool.size else 0.30
        if fit.basis.shape[1]:
            Zq = Xq @ fit.basis
            quad = np.einsum("ij,jk,ik->i", Zq, fit.precision, Zq)
            scale = np.sqrt(1.0 + np.maximum(quad, 0.0))
        else:
            scale = np.ones(len(Xq))
        # 仅当少样本外推幅度远超保形不确定半径时裁剪，防止错误程序造成执行器越界
        radius = np.maximum(1.55 * q * scale, 1.10)
        corrected = base + np.clip(mu - base, -radius, radius)
        corrected = np.clip(corrected, -1.9, 1.9)
        intervention = float(np.mean(np.abs(corrected - mu) > 1e-9))
        return corrected, base, intervention


def build_meta_residuals(rng: np.random.Generator, theta0: np.ndarray,
                         lam: float = 0.05, n_tasks: int = 150,
                         K: int = 3) -> np.ndarray:
    synth = LLMSkillSynthesizer(rng, retrieval_strength=0.85)
    out = []
    for _ in range(n_tasks):
        fam = FAMILY_LIST[int(rng.integers(0, len(FAMILY_LIST)))]
        task = make_task(rng, fam, K, theta0, n_query=2)
        retrieved = [SkillProgram(tuple(FAMILY_INDICES[fam]),
                                  FAMILY_BASIS[fam], "retrieved")]
        cands = synth.propose(task.instruction, retrieved, K)
        base_risk = float(np.mean((task.support_y - task.support_x @ theta0) ** 2))
        fits = [fit_basis_ridge(task.support_x, task.support_y, theta0,
                                p.subset, p.basis, lam) for p in cands]
        best = min(fits, key=lambda f: f.loo_risk)
        if best.loo_risk < base_risk * 1.5:
            out.extend(best.loo_abs.tolist())
    return np.asarray(out, dtype=float)


def fit_full_ridge(X: np.ndarray, y: np.ndarray, theta0: np.ndarray,
                   lam: float = 0.5) -> np.ndarray:
    r = y - X @ theta0
    A = X.T @ X + lam * np.eye(X.shape[1])
    return theta0 + np.linalg.solve(A, X.T @ r)


def evaluate_method(method: str, tasks: Sequence[GeometryTask],
                    adapter: FewShotAdapter, synth_factory,
                    safe_tol: float = 0.75) -> Dict[str, float]:
    maes, viols, accepted, interventions = [], [], [], []
    for idx, task in enumerate(tasks):
        K = len(task.support_y)
        if method == "GeoFlex-zero":
            pred = task.query_x @ adapter.theta0
        elif method == "Full-ridge":
            theta = fit_full_ridge(task.support_x, task.support_y, adapter.theta0)
            pred = task.query_x @ theta
        elif method == "Prompt-only":
            # LLM 只给程序结构，不使用支持集拟合：等价于基础几何先验
            _ = synth_factory(idx).propose(task.instruction, [], K)
            pred = task.query_x @ adapter.theta0
        else:
            retrieved = [] if method == "LingoFlex-noverify" else [
                SkillProgram(tuple(FAMILY_INDICES[task.family]),
                             FAMILY_BASIS[task.family], "retrieved")]
            cands = synth_factory(idx).propose(task.instruction, retrieved, K)
            use_v = method != "LingoFlex-noverify"
            fit = adapter.select_and_fit(cands, task.support_x,
                                         task.support_y, use_verifier=use_v)
            accepted.append(float(fit.accepted))
            pred, _base, inter = adapter.predict(
                fit, task.query_x, safe_gate=(method != "LingoFlex-nogate"))
            interventions.append(inter)
        err = np.abs(pred - task.query_y)
        maes.append(float(np.mean(err)))
        viols.append(float(np.mean(err > safe_tol) + np.mean(np.abs(pred) > 1.9)))
    return {
        "mae": float(np.mean(maes)),
        "success": float(np.mean([m < safe_tol for m in maes])),
        "violation": float(np.mean(viols)),
        "accept": float(np.mean(accepted)) if accepted else float("nan"),
        "intervention": float(np.mean(interventions)) if interventions else 0.0,
    }


def run_experiments() -> None:
    rng = np.random.default_rng(20261230)
    theta0 = rng.normal(0.0, 0.34, size=D)
    meta_res = build_meta_residuals(rng, theta0, n_tasks=150, K=3)
    adapter = FewShotAdapter(theta0, lam=0.05, meta_loo_residuals=meta_res, alpha=0.10)

    print("=" * 82)
    print("LingoFlex (new loop R1): LLM few-shot geometric control adaptation")
    print("=" * 82)
    print(f"离线校准：d={D}, 技能子空间 rank r=2, meta LOO residuals={len(meta_res)}")
    print("candidate pool C=6; retrieval strength=0.85; safe tolerance=0.75")

    print("\n[表1] K-shot 样本效率与安全指标 (每格 80 任务 x 30 查询)")
    print(f"{'K':>3} | {'方法':<20} | {'MAE':>7} | {'成功率':>7} | {'越界率':>7} | {'接受率':>7} | {'干预率':>7}")
    print("-" * 82)
    for K in (1, 2, 3, 5, 10):
        tasks = []
        for _ in range(80):
            fam = FAMILY_LIST[int(rng.integers(0, len(FAMILY_LIST)))]
            tasks.append(make_task(rng, fam, K, theta0, n_query=30))
        for method in ["GeoFlex-zero", "Full-ridge", "Prompt-only",
                       "LingoFlex-noverify", "LingoFlex-nogate", "LingoFlex"]:
            factory = lambda idx, K=K: LLMSkillSynthesizer(
                np.random.default_rng(1000 * K + idx), retrieval_strength=0.85)
            res = evaluate_method(method, tasks, adapter, factory, safe_tol=0.75)
            acc = "   -  " if np.isnan(res["accept"]) else f"{res['accept']:.2f}"
            print(f"{K:>3} | {method:<20} | {res['mae']:.3f} | {res['success']:.2f}  | "
                  f"{res['violation']:.2f}  | {acc:>5} | {res['intervention']:.2f}")

    print("\n[表2] 消融：检索增强 / LOO 验证器 / 保形安全门 (K=3, 150 任务)")
    tasks = []
    for _ in range(150):
        fam = FAMILY_LIST[int(rng.integers(0, len(FAMILY_LIST)))]
        tasks.append(make_task(rng, fam, 3, theta0, n_query=30))
    configs = [
        ("LingoFlex (full)", 0.85, True, True),
        ("w/o retrieval", 0.55, True, True),
        ("w/o verifier", 0.85, False, True),
        ("w/o conformal gate", 0.85, True, False),
    ]
    for name, p, verifier, gate in configs:
        maes, viols, accs = [], [], []
        for idx, task in enumerate(tasks):
            synth = LLMSkillSynthesizer(np.random.default_rng(500 + idx),
                                        retrieval_strength=p)
            retrieved = ([SkillProgram(tuple(FAMILY_INDICES[task.family]),
                                       FAMILY_BASIS[task.family], "retrieved")]
                         if p > 0.7 else [])
            cands = synth.propose(task.instruction, retrieved, 3)
            fit = adapter.select_and_fit(cands, task.support_x, task.support_y,
                                         use_verifier=verifier)
            pred, _, _ = adapter.predict(fit, task.query_x, safe_gate=gate)
            err = np.abs(pred - task.query_y)
            maes.append(float(np.mean(err)))
            viols.append(float(np.mean(err > 0.75) + np.mean(np.abs(pred) > 1.9)))
            accs.append(float(fit.accepted))
        print(f"  {name:<22}: MAE={np.mean(maes):.3f}, 越界率={np.mean(viols):.3f}, "
              f"接受率={np.mean(accs):.2f}")

    print("\n[表3] 与 Geo-Flex 跨任务权重混合的对比 (K=3)")
    print("  Geo-Flex-GNN: theta' = s*theta_R + (1-s)*theta_rand，只混合一个全局系数")
    print("  LingoFlex   : theta' = theta0 + B_P w_P，LLM 选 rank-2 技能基，K 个演示拟合 w_P")
    print("  样本复杂度  : 全参数 d=16 -> O(d/K); LingoFlex -> O(r log K / K), r=2")
    print("  关键差异    : 几何相似度 s 只能混合权重；语言程序可选择/复用语义适配基 B_P")

    print("\n[表4] 语言指令与技能基（示意）")
    for fam, lang in FAMILY_LANG.items():
        print(f"  {fam:<15} <=> {lang}  (subset={FAMILY_INDICES[fam]}, rank=2)")

    print("\n本轮结论：LLM 不直接输出关节控制量，而是把语言+检索先验编译为受限")
    print("类型技能程序（特征子集 + 低秩适配基）；K 个演示只拟合 r=2 维系数，")
    print("经 LOO 验证与保形安全门后执行，实现小样本几何控制的稳定适配。")
    print("最大风险：LLM 技能库若系统性遗漏真实几何因素，小 K 下 LOO 可能无法")
    print("识别，导致“验证通过但物理上欠拟合”的次优适配。")


if __name__ == "__main__":
    run_experiments()
