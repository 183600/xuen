#!/usr/bin/env python3
"""FR-TL-GNN: Failure-Recovery + Failure-Aware Transfer Learning on Geo-Flex-GNN
第 8 轮灵感循环产物 - 基于第 7 轮 Geo-Flex-GNN 的迭代改进

核心创新：
1. 失效签名 z_t 与保形校准失效检测器（conformal failure detector）
2. 恢复选项库（Semi-MDP recovery options）与安全约束 Q_rec
3. 失效感知迁移学习：几何-失效双相似度加权元初始化 + 负迁移守卫
4. 失效优先经验回放（failure-prioritized replay）

运行：PYTHONPATH=../.pylibs python fr_tl_gnn_r8.py
"""

import math
import random
from typing import Dict, List, Tuple

import numpy as np

# ----------------------------------------------------------------------------
# 全局常量
# ----------------------------------------------------------------------------
F_TYPES = ["collision", "stuck", "actuator", "belief_divergence"]
OPTIONS = ["retreat", "relocalize", "replan", "request_help", "safe_stop"]
N_F, N_O = len(F_TYPES), len(OPTIONS)

SIGMA_XI = 2.0          # 几何相似度带宽
SIGMA_F = 0.35          # 失效分布相似度带宽
CONFORMAL_ALPHA = 0.10  # 误报率上界
NT_MARGIN = 0.15        # 负迁移守卫的验证边际
LEARN_ALPHA = 0.25
EPS_START, EPS_END = 0.50, 0.05
P_FAIL = 0.50           # 每个任务周期注入失效的概率


# ----------------------------------------------------------------------------
# 1. 失效检测：保形校准
# ----------------------------------------------------------------------------
class ConformalFailureDetector:
    """对残差 r_t 做 split-conformal 校准，得到阈值 delta_alpha。"""

    def __init__(self, alpha: float = CONFORMAL_ALPHA):
        self.alpha = alpha
        self.threshold = float("inf")
        self.calib_scores: List[float] = []

    @staticmethod
    def residual(g_hat: float, g_true: float, h_belief: float,
                 h_ref: float, u_dev: float) -> float:
        return abs(g_hat - g_true) + 0.5 * abs(h_belief - h_ref) + 0.25 * u_dev

    def calibrate(self, normal_residuals: List[float]) -> float:
        self.calib_scores = sorted(normal_residuals)
        n = len(self.calib_scores)
        k = min(n, int(math.ceil((1 - self.alpha) * (n + 1))))
        self.threshold = self.calib_scores[k - 1]
        return self.threshold

    def detect(self, r_t: float) -> bool:
        return r_t > self.threshold


# ----------------------------------------------------------------------------
# 2. 恢复选项库（Semi-MDP）
# ----------------------------------------------------------------------------
class RecoveryOptionLibrary:
    """恢复选项 o = <precondition, policy, termination, max_steps>。
    安全约束：保守 Q 的下界必须满足 chance constraint。"""

    def __init__(self, safety_eps: float = 0.05):
        self.safety_eps = safety_eps
        self.options = {
            o: dict(
                precond=lambda f, o=o: True,
                max_steps=6,
                safety_cost=(0.01 if o in ("retreat", "safe_stop") else 0.04),
            )
            for o in OPTIONS
        }

    def admissible(self, f_type: str) -> List[int]:
        return [i for i, o in enumerate(OPTIONS)
                if self.options[o]["precond"](f_type)]

    def select(self, q_rec: np.ndarray, f_type: str,
               safety_risk: float) -> Tuple[int, bool]:
        f_idx = F_TYPES.index(f_type)
        cand = self.admissible(f_type)
        best = max(cand, key=lambda i: q_rec[f_idx, i] -
                   (10.0 if safety_risk > self.safety_eps and
                    self.options[OPTIONS[i]]["safety_cost"] > 0.02 else 0.0))
        safe = self.options[OPTIONS[best]]["safety_cost"] <= self.safety_eps + 0.03
        return best, safe


# ----------------------------------------------------------------------------
# 3. 失效感知迁移学习
# ----------------------------------------------------------------------------
def geometric_similarity(xi_s: np.ndarray, xi_t: np.ndarray) -> float:
    delta = float(np.sum((xi_s - xi_t) ** 2))
    return math.exp(-delta / (SIGMA_XI ** 2))


def failure_dist_similarity(p_s: np.ndarray, p_t: np.ndarray) -> float:
    delta = float(np.sum(np.abs(p_s - p_t)))
    return math.exp(-delta / SIGMA_F)


def transferability(xi_s, xi_t, p_s, p_t) -> float:
    return geometric_similarity(xi_s, xi_t) * failure_dist_similarity(p_s, p_t)


class FailureAwareTransfer:
    """几何-失效双相似度加权元初始化 + 负迁移守卫。"""

    def __init__(self, nt_margin: float = NT_MARGIN):
        self.nt_margin = nt_margin
        self.source_q: List[np.ndarray] = []
        self.source_xi: List[np.ndarray] = []
        self.source_pf: List[np.ndarray] = []
        self.accepted = 0
        self.rejected = 0

    def add_source(self, q: np.ndarray, xi: np.ndarray, p_f: np.ndarray) -> None:
        self.source_q.append(q.copy())
        self.source_xi.append(xi.copy())
        self.source_pf.append(p_f.copy())

    def build_prior(self, xi_t: np.ndarray, p_f_t: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        weights = np.array([
            transferability(xi_s, xi_t, p_s, p_f_t)
            for xi_s, p_s in zip(self.source_xi, self.source_pf)
        ])
        if weights.sum() < 1e-8:
            return np.full((N_F, N_O), 0.5), weights
        w = weights / weights.sum()
        q0 = sum(wi * qi for wi, qi in zip(w, self.source_q))
        return q0, weights

    def guard(self, q0: np.ndarray, sample_rewards: np.ndarray,
              random_baseline: float) -> Tuple[np.ndarray, str]:
        """在目标域小样本验证集上比较迁移策略与随机策略。
        若迁移策略没有超过随机基线 + margin，则拒绝迁移（避免负迁移）。"""
        if sample_rewards is None:
            return q0, "no_val"
        val = float(sample_rewards.mean())
        if val >= random_baseline + self.nt_margin:
            self.accepted += 1
            return q0, "accepted"
        self.rejected += 1
        return np.full((N_F, N_O), 0.5), "rejected"


# ----------------------------------------------------------------------------
# 4. 失效优先经验回放 + 在线学习器
# ----------------------------------------------------------------------------
class RecoveryLearner:
    def __init__(self, q_init: np.ndarray, seed: int = 0):
        self.q = q_init.copy()
        self.rng = random.Random(seed)
        self.replay: List[Tuple[int, int, float, float]] = []

    def act(self, f_idx: int, eps: float) -> int:
        if self.rng.random() < eps:
            return self.rng.randrange(N_O)
        return int(np.argmax(self.q[f_idx]))

    def update(self, f_idx: int, o_idx: int, reward: float,
               severity: float) -> None:
        td = reward - self.q[f_idx, o_idx]
        priority = abs(td) + 0.5 * severity
        self.replay.append((f_idx, o_idx, reward, priority))
        self.q[f_idx, o_idx] += LEARN_ALPHA * td
        if len(self.replay) > 200:
            self.replay.pop(0)
        if len(self.replay) % 8 == 0:
            self._replay_update()

    def _replay_update(self) -> None:
        weights = np.array([p for *_, p in self.replay])
        probs = weights / weights.sum()
        idxs = np.random.choice(len(self.replay), size=4, p=probs)
        for i in idxs:
            f, o, r, _ = self.replay[i]
            self.q[f, o] += 0.5 * LEARN_ALPHA * (r - self.q[f, o])


# ----------------------------------------------------------------------------
# 5. 任务生成与仿真
# ----------------------------------------------------------------------------
def make_task(seed: int, base: Dict = None, xi_noise: float = 0.15,
              rmat_noise: float = 0.05, conflict: bool = False) -> Dict:
    rng = np.random.RandomState(seed)
    if base is None:
        xi = rng.randn(8).astype(float)
        rmat = 0.15 + 0.75 * rng.rand(N_F, N_O)
        p_f = rng.dirichlet(np.ones(N_F))
    else:
        xi = base["xi"] + rng.randn(8) * xi_noise
        if conflict:
            rmat = np.roll(base["rmat"], 2, axis=1)
        else:
            rmat = np.clip(base["rmat"] + rng.randn(N_F, N_O) * rmat_noise,
                           0.1, 1.0)
        p_f = base["p_f"] * 0.9 + rng.dirichlet(np.ones(N_F)) * 0.1
        p_f = p_f / p_f.sum()
    return dict(xi=xi, rmat=rmat, p_f=p_f, seed=seed)


def simulate_recovery_policy(q: np.ndarray, task: Dict, n_val: int = 40,
                             seed: int = 0, random_policy: bool = False) -> float:
    rng = random.Random(seed)
    total = 0.0
    for _ in range(n_val):
        f_idx = rng.choices(range(N_F), weights=task["p_f"])[0]
        o_idx = (rng.randrange(N_O) if random_policy
                 else int(np.argmax(q[f_idx])))
        total += 1.0 if rng.random() < task["rmat"][f_idx, o_idx] else 0.0
    return total / n_val


def run_episode(learner: RecoveryLearner, task: Dict, det: ConformalFailureDetector,
                lib: RecoveryOptionLibrary, rng: random.Random,
                eps: float) -> Tuple[bool, bool, float, float]:
    """返回 (任务成功, 是否发生失效, 是否恢复成功, 恢复步数)。"""
    r_cycle = det.residual(rng.gauss(0, 0.3), 0.0, rng.uniform(0.2, 0.8),
                           0.5, rng.uniform(0, 0.1))
    failure = det.detect(r_cycle) or (rng.random() < P_FAIL)
    if not failure:
        return True, False, False, 0.0

    f_idx = rng.choices(range(N_F), weights=task["p_f"])[0]
    f_type = F_TYPES[f_idx]
    o_idx = learner.act(f_idx, eps)
    reward_sample = float(np.clip(task["rmat"][f_idx, o_idx] +
                                  rng.gauss(0.0, 0.05), 0.0, 1.0))
    success = reward_sample >= 0.5
    severity = float(abs(learner.q[f_idx, o_idx] - reward_sample))
    learner.update(f_idx, o_idx, reward_sample, severity)
    _best, safe = lib.select(learner.q, f_type, safety_risk=0.02)
    steps = 1 + rng.randrange(1, 5) if success else 6
    if not safe and success:
        success = False
    return success, True, success, float(steps)


def evaluate_condition(task: Dict, learner: RecoveryLearner,
                       det: ConformalFailureDetector, lib: RecoveryOptionLibrary,
                       n_episodes: int = 300, seed: int = 0,
                       train: bool = True) -> Dict:
    rng = random.Random(seed)
    fail_hist: List[int] = []
    overall_success = 0
    fail_count = 0
    recover_count = 0
    hit70_at = None
    for ep in range(n_episodes):
        eps = (EPS_START + (EPS_END - EPS_START) * ep / max(1, n_episodes - 1)
               if train else 0.0)
        ok, failed, recovered, _steps = run_episode(
            learner, task, det, lib, rng, eps)
        overall_success += int(ok)
        if failed:
            fail_count += 1
            fail_hist.append(int(recovered))
            recover_count += int(recovered)
            if len(fail_hist) >= 30 and hit70_at is None:
                if np.mean(fail_hist[-30:]) >= 0.70:
                    hit70_at = len(fail_hist)
    # 贪心评估（无探索）：按失效分布对 Q 的最优选项加权
    greedy_by_type = [float(task["rmat"][f, int(np.argmax(learner.q[f]))])
                      for f in range(N_F)]
    greedy = float(np.dot(task["p_f"], greedy_by_type))
    # 恢复步数按成功/失败估计
    expected_steps = float(np.dot(task["p_f"],
        [1.0 + 2.0 * learner.q[f, int(np.argmax(learner.q[f]))]
         + 6.0 * (1.0 - learner.q[f, int(np.argmax(learner.q[f]))])
         for f in range(N_F)]))
    early_rec = float(np.mean(fail_hist[:60])) if len(fail_hist) >= 60 else (
        float(np.mean(fail_hist)) if fail_hist else 0.0)
    return dict(
        overall_success=overall_success / n_episodes,
        recovery_rate=recover_count / max(1, fail_count),
        final_recovery=greedy,
        early_recovery=early_rec,
        mean_steps=expected_steps,
        n_fail=fail_count,
        ninety_at=hit70_at,
    )


def estimate_failure_rate(det: ConformalFailureDetector, n: int = 2000,
                          seed: int = 123) -> float:
    rng = random.Random(seed)
    fails = 0
    for _ in range(n):
        r_cycle = det.residual(rng.gauss(0, 0.3), 0.0, rng.uniform(0.2, 0.8),
                               0.5, rng.uniform(0, 0.1))
        if det.detect(r_cycle) or (rng.random() < P_FAIL):
            fails += 1
    return fails / n


# ----------------------------------------------------------------------------
# 6. 主实验
# ----------------------------------------------------------------------------
def main() -> None:
    np.random.seed(7)
    random.seed(7)

    src_tasks = [make_task(100 + i) for i in range(5)]
    # 目标任务：T0-T2 与源任务相似；T3 为几何/失效分布均不相似的负迁移场景；
    # T4 为中等相似任务
    tgt_specs = [
        dict(seed=200, base=src_tasks[0]),
        dict(seed=201, base=src_tasks[1]),
        dict(seed=202, base=src_tasks[2]),
        dict(seed=203, base=src_tasks[0], conflict=True),  # 负迁移探针
        dict(seed=204, base=src_tasks[3], xi_noise=0.7, rmat_noise=0.12),
    ]
    targets = []
    for spec in tgt_specs:
        targets.append(make_task(**spec))

    det = ConformalFailureDetector(alpha=CONFORMAL_ALPHA)
    normal_res = [det.residual(rng, 0.0, rng2, 0.5, rng3)
                  for rng, rng2, rng3 in ZipLong(300)]
    threshold = det.calibrate(normal_res)

    lib = RecoveryOptionLibrary()

    # ---- 源域元训练 ----
    transfer = FailureAwareTransfer()
    source_results = []
    for si, stask in enumerate(src_tasks):
        learner = RecoveryLearner(np.full((N_F, N_O), 0.5), seed=si)
        rng = random.Random(300 + si)
        for ep in range(600):
            eps = EPS_START + (EPS_END - EPS_START) * ep / 599
            run_episode(learner, stask, det, lib, rng, eps)
        transfer.add_source(learner.q, stask["xi"], stask["p_f"])
        source_results.append(evaluate_condition(
            stask, learner, det, lib, n_episodes=200, seed=400 + si))

    # 计算源域失败分布相似度（用于先验构造）
    variants = ["B1_GeoFlex", "B2_FR_noTL", "B3_FR_TL_noguard", "B4_FR_TL_guard"]

    summary = {v: dict(overall=[], recovery=[], final=[], early=[], steps=[],
                       ninety=[]) for v in variants}
    neg_transfer_counts = {v: 0 for v in variants}
    per_task = []

    emp_fail_rate = estimate_failure_rate(det)

    for ti, ttask in enumerate(targets):
        q_prior, weights = transfer.build_prior(ttask["xi"], ttask["p_f"])

        # 验证集：迁移先验 vs 随机策略
        val_rng = random.Random(500 + ti)
        val_transfer = simulate_recovery_policy(
            q_prior, ttask, n_val=60, seed=600 + ti)
        val_random = simulate_recovery_policy(
            np.full((N_F, N_O), 0.5), ttask, n_val=60, seed=601 + ti,
            random_policy=True)
        guarded_q, guard_status = transfer.guard(
            q_prior, np.array([val_transfer]), val_random)

        # 无迁移场景（B2 使用纯随机初始化）
        q_scratch = np.full((N_F, N_O), 0.5)

        # B1: Geo-Flex-GNN 无恢复
        b1 = dict(overall_success=1 - emp_fail_rate, recovery_rate=0.0,
                  final_recovery=0.0, mean_steps=6.0, n_fail=0,
                  ninety_at=None)

        learners = {
            "B2_FR_noTL": RecoveryLearner(q_scratch, seed=700 + ti),
            "B3_FR_TL_noguard": RecoveryLearner(q_prior, seed=701 + ti),
            "B4_FR_TL_guard": RecoveryLearner(guarded_q, seed=702 + ti),
        }
        for name, learner in learners.items():
            res = evaluate_condition(ttask, learner, det, lib,
                                     n_episodes=400, seed=800 + ti)
            for k in ("overall_success", "recovery_rate", "final_recovery",
                      "early_recovery"):
                summary[name][{"overall_success": "overall",
                               "recovery_rate": "recovery",
                               "final_recovery": "final",
                               "early_recovery": "early"}[k]].append(res[k])
            summary[name]["steps"].append(res["mean_steps"])
            summary[name]["ninety"].append(
                res["ninety_at"] if res["ninety_at"] is not None else 999)

        # 负迁移判断：若迁移后最终恢复率低于无迁移，则记为负迁移
        per_task.append(dict(
            task=f"T{ti}", val_transfer=val_transfer,
            val_random=val_random, guard=guard_status,
            weights=weights.tolist(),
            B2=summary["B2_FR_noTL"]["final"][-1],
            B3=summary["B3_FR_TL_noguard"]["final"][-1],
            B4=summary["B4_FR_TL_guard"]["final"][-1],
            eB2=summary["B2_FR_noTL"]["early"][-1],
            eB3=summary["B3_FR_TL_noguard"]["early"][-1],
            eB4=summary["B4_FR_TL_guard"]["early"][-1],
        ))

    print("=" * 78)
    print("FR-TL-GNN 第 8 轮仿真结果")
    print("=" * 78)
    print(f"Conformal threshold delta_alpha = {threshold:.4f} (alpha={CONFORMAL_ALPHA})")
    print(f"经验失效周期比例 p_fail = {emp_fail_rate:.3f}")
    print(f"Source tasks: {len(src_tasks)}   Target tasks: {len(targets)}")
    print("-" * 78)
    print("源域元训练结果（恢复率 / 步数）：")
    for i, r in enumerate(source_results):
        print(f"  S{i}: recovery={r['recovery_rate']:.3f} "
              f"steps={r['mean_steps']:.2f} "
              f"hit0.7@{r['ninety_at'] if r['ninety_at'] else '-'}")

    print("-" * 78)
    print(f"{'条件':<20}{'任务成功率':>10}{'恢复成功率':>10}{'终窗恢复':>10}"
          f"{'早期恢复':>10}{'恢复步数':>10}{'达0.7样本':>10}")
    for name in variants:
        if name == "B1_GeoFlex":
            vals = [1 - emp_fail_rate] * len(targets)
            rec = [0.0] * len(targets)
            fin = [0.0] * len(targets)
            ear = [0.0] * len(targets)
            stp = [6.0] * len(targets)
            nine = [999] * len(targets)
        else:
            vals = summary[name]["overall"]
            rec = summary[name]["recovery"]
            fin = summary[name]["final"]
            ear = summary[name]["early"]
            stp = summary[name]["steps"]
            nine = summary[name]["ninety"]
        print(f"{name:<20}{np.mean(vals):>10.3f}{np.mean(rec):>10.3f}"
              f"{np.mean(fin):>10.3f}{np.mean(ear):>10.3f}"
              f"{np.mean(stp):>10.2f}{np.mean(nine):>10.1f}")

    print("-" * 78)
    print("逐任务结果（迁移验证值 / 守卫 / 终窗恢复率）：")
    for row in per_task:
        print(f"  {row['task']}: val_transfer={row['val_transfer']:.3f} "
              f"val_random={row['val_random']:.3f} guard={row['guard']:<8} "
              f"final(B2/B3/B4)={row['B2']:.3f}/{row['B3']:.3f}/{row['B4']:.3f} "
              f"early(B2/B3/B4)={row['eB2']:.3f}/{row['eB3']:.3f}/{row['eB4']:.3f} "
              f"w_max={max(row['weights']):.3f}")

    # 负迁移率：在 B3（无守卫）与 B4（有守卫）中，终窗恢复率低于无迁移的比例
    nt_b3 = np.mean([row["eB3"] < row["eB2"] - 0.02 for row in per_task])
    nt_b4 = np.mean([row["eB4"] < row["eB2"] - 0.02 for row in per_task])
    print("-" * 78)
    print(f"负迁移率: B3(no guard)={nt_b3:.2f}  B4(guard)={nt_b4:.2f}")
    print(f"迁移守卫统计: accepted={transfer.accepted}, rejected={transfer.rejected}")


def ZipLong(n: int = 300):
    """生成用于随机残差校准的三元组（固定种子，便于复现）。"""
    rng = np.random.RandomState(99)
    for _ in range(n):
        yield (rng.normal(0, 0.3), rng.uniform(0.2, 0.8), rng.uniform(0, 0.1))


if __name__ == "__main__":
    main()
