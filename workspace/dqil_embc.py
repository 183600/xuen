#!/usr/bin/env python3
"""DQ-IL-EMBC: Data-Quality-aware Imitation Learning for Embodied Multi-modal
Behavioral Control.

本产物承接 ERIM-EMBC 的块级生命周期（第 4 轮），把「块策略从哪来」纳入可信
链条：用可观测代理估计每条示范的质量向量，做非补偿式几何聚合，按质量加权
模仿学习，再用质量加权有效样本量给块级可靠性预算提供保守先验，并在数据
债触发时做质量感知的主动重标注。

零第三方依赖，`python dqil_embc.py` 可直接运行全部自检。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

CHUNK_TYPES = ("approach", "grasp", "carry")
N_ACTIONS = 3
STATE_DIM = 4
FEAT_DIM = 1 + STATE_DIM * len(CHUNK_TYPES)  # 1 + 12 = 13

# ---------------------------------------------------------------------------
# 0. 合成真实策略与数据生成（用于可复现自检；不依赖真实机器人）
# ---------------------------------------------------------------------------


class TruePolicy:
    def __init__(self, seed: int = 11) -> None:
        rng = random.Random(seed)
        self.w: List[List[List[float]]] = []
        self.b: List[List[float]] = []
        for _ in CHUNK_TYPES:
            cw, cb = [], []
            for _a in range(N_ACTIONS):
                cw.append([rng.uniform(-1.2, 1.2) for _ in range(STATE_DIM)])
                cb.append(rng.uniform(-0.15, 0.15))
            self.w.append(cw)
            self.b.append(cb)

    def scores(self, ctype: str, x: Sequence[float]) -> List[float]:
        c = CHUNK_TYPES.index(ctype)
        return [sum(self.w[c][a][k] * x[k] for k in range(STATE_DIM)) + self.b[c][a]
                for a in range(N_ACTIONS)]

    def act(self, ctype: str, x: Sequence[float]) -> int:
        s = self.scores(ctype, x)
        return max(range(N_ACTIONS), key=lambda a: s[a])


QUALITY_WEIGHTS = {
    "sensor": 0.10,   # 传感器质量：噪声/掉帧代理
    "smooth": 0.15,   # 动作平滑度：jerk 归一化
    "agree": 0.30,    # 多标注者一致性
    "dyn": 0.25,      # 逆动力学一致性残差
    "outcome": 0.20,  # 块级验证结果（硬门控）
}


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def aggregate_quality(q: Dict[str, float]) -> float:
    """非补偿式几何聚合 q_i = exp(Σ β_j log q_ij / Σ β_j)；失败结果硬门控为 0。"""
    if q.get("outcome", 0.0) < 0.5:
        return 0.0
    s = 0.0
    for k, beta in QUALITY_WEIGHTS.items():
        if k == "outcome":
            continue
        s += beta * math.log(max(1e-3, q.get(k, 1e-3)))
    return math.exp(s / sum(v for k, v in QUALITY_WEIGHTS.items() if k != "outcome"))


@dataclass
class Demo:
    ctype: str
    x: List[float]               # 观测状态（可含传感器噪声）
    action: int                  # 示范动作（多标注者多数票）
    q: Dict[str, float]          # 质量向量
    quality: float               # 聚合质量 q_i
    correct: bool                # 仅仿真可得，用于评估质量代理
    true_action: int = -1        # 仅仿真 oracle 重标注可得
    relabeled: bool = False


def quality_summary(data: Sequence[Demo]) -> Dict[str, float]:
    qs = [d.quality for d in data]
    return {
        "mean_q": sum(qs) / max(1, len(qs)),
        "correct_rate": sum(1.0 for d in data if d.correct) / max(1, len(data)),
        "mean_q_correct": (sum(d.quality for d in data if d.correct) /
                           max(1, sum(1 for d in data if d.correct))),
        "mean_q_wrong": (sum(d.quality for d in data if not d.correct) /
                         max(1, sum(1 for d in data if not d.correct))),
    }


def generate_dataset(n: int, rng: random.Random, true_policy: TruePolicy,
                     clean: bool = False) -> List[Demo]:
    # 不同块类型的数据质量天然不均：grasp 最难采、噪声最大（数据债高发区）
    beta_params = {
        "approach": (4.0, 1.5),
        "grasp": (1.5, 3.0),
        "carry": (2.5, 2.5),
    }
    data: List[Demo] = []
    for _ in range(n):
        ctype = rng.choice(CHUNK_TYPES)
        x_true = [rng.uniform(-1.0, 1.0) for _ in range(STATE_DIM)]
        y_true = true_policy.act(ctype, x_true)
        if clean:
            t = 1.0
            x_obs = list(x_true)
            q = {k: 1.0 for k in QUALITY_WEIGHTS}
            action = y_true
            outcome_ok = True
        else:
            a, b = beta_params[ctype]
            t = rng.betavariate(a, b)
            # 三个标注者独立投票；质量 t 越高，单票正确的概率越高
            votes: List[int] = []
            for _v in range(3):
                if rng.random() < 0.5 + 0.5 * t:
                    votes.append(y_true)
                else:
                    votes.append(rng.choice([z for z in range(N_ACTIONS) if z != y_true]))
            counts = [votes.count(z) for z in range(N_ACTIONS)]
            best = max(range(N_ACTIONS), key=lambda z: counts[z])
            tied = [z for z in range(N_ACTIONS) if counts[z] == counts[best]]
            action = rng.choice(tied)
            agree_q = counts[action] / 3.0
            sensor_noise = 0.25 * (1.0 - t)
            x_obs = [clamp(x_true[k] + rng.gauss(0.0, sensor_noise), -1.5, 1.5)
                     for k in range(STATE_DIM)]
            q = {
                "sensor": clamp(t + rng.gauss(0.0, 0.08), 0.05, 1.0),
                "smooth": clamp(t + rng.gauss(0.0, 0.08), 0.05, 1.0),
                "agree": clamp(agree_q, 0.05, 1.0),
                "dyn": clamp(t + rng.gauss(0.0, 0.10), 0.05, 1.0),
                "outcome": 1.0 if rng.random() < (0.55 + 0.45 * t) else 0.0,
            }
            outcome_ok = q["outcome"] > 0.5
        quality = aggregate_quality(q)
        data.append(Demo(
            ctype=ctype, x=x_obs, action=action, q=q, quality=quality,
            correct=(action == y_true), true_action=y_true,
        ))
    return data


def features(ctype: str, x: Sequence[float]) -> List[float]:
    c = CHUNK_TYPES.index(ctype)
    f = [1.0]
    for cc in range(len(CHUNK_TYPES)):
        f.extend(x if cc == c else [0.0] * STATE_DIM)
    return f


# ---------------------------------------------------------------------------
# 1. 线性 softmax 模仿策略（加权行为克隆）
# ---------------------------------------------------------------------------


def softmax(z: Sequence[float]) -> List[float]:
    m = max(z)
    ex = [math.exp(v - m) for v in z]
    s = sum(ex)
    return [v / s for v in ex]


class LinearSoftmaxPolicy:
    def __init__(self) -> None:
        self.W: List[List[float]] = [[0.0] * N_ACTIONS for _ in range(FEAT_DIM)]

    def probs(self, ctype: str, x: Sequence[float]) -> List[float]:
        f = features(ctype, x)
        z = [sum(self.W[j][a] * f[j] for j in range(FEAT_DIM))
             for a in range(N_ACTIONS)]
        return softmax(z)

    def predict(self, ctype: str, x: Sequence[float]) -> int:
        p = self.probs(ctype, x)
        return max(range(N_ACTIONS), key=lambda a: p[a])

    def entropy(self, ctype: str, x: Sequence[float]) -> float:
        p = self.probs(ctype, x)
        return -sum(v * math.log(max(1e-12, v)) for v in p) / math.log(N_ACTIONS)

    def train(self, data: Sequence[Demo], weights: Sequence[float],
              epochs: int = 320, lr: float = 0.6, l2: float = 1e-3) -> None:
        total = sum(w for w in weights)
        if total <= 0.0:
            return
        for _ in range(epochs):
            grad = [[0.0] * N_ACTIONS for _ in range(FEAT_DIM)]
            for d, w in zip(data, weights):
                if w <= 0.0:
                    continue
                f = features(d.ctype, d.x)
                p = self.probs(d.ctype, d.x)
                for a in range(N_ACTIONS):
                    diff = p[a] - (1.0 if a == d.action else 0.0)
                    gw = w * diff
                    for j in range(FEAT_DIM):
                        grad[j][a] += gw * f[j]
            for j in range(FEAT_DIM):
                for a in range(N_ACTIONS):
                    self.W[j][a] -= lr * (grad[j][a] / total + l2 * self.W[j][a])

    def snapshot(self) -> List[List[float]]:
        return [row[:] for row in self.W]

    def load(self, W: Sequence[Sequence[float]]) -> None:
        self.W = [list(row) for row in W]


def evaluate(policy: LinearSoftmaxPolicy, test: Sequence[Demo]) -> Dict[str, float]:
    n = len(test)
    correct = 0
    per_ctype = {c: [0, 0] for c in CHUNK_TYPES}
    bins: List[List[float]] = [[] for _ in range(10)]
    for d in test:
        p = policy.probs(d.ctype, d.x)
        y = policy.predict(d.ctype, d.x)
        ok = 1 if y == d.action else 0
        correct += ok
        per_ctype[d.ctype][0] += ok
        per_ctype[d.ctype][1] += 1
        conf = max(p)
        bins[min(9, int(conf * 10))].append((conf, ok))
    acc = correct / max(1, n)
    ece = 0.0
    for b in bins:
        if b:
            avg_conf = sum(c for c, _ in b) / len(b)
            avg_acc = sum(o for _, o in b) / len(b)
            ece += (len(b) / max(1, n)) * abs(avg_conf - avg_acc)
    return {
        "acc": acc,
        "ece": ece,
        "acc_approach": per_ctype["approach"][0] / max(1, per_ctype["approach"][1]),
        "acc_grasp": per_ctype["grasp"][0] / max(1, per_ctype["grasp"][1]),
        "acc_carry": per_ctype["carry"][0] / max(1, per_ctype["carry"][1]),
    }


# ---------------------------------------------------------------------------
# 2. 质量权重：非补偿聚合 + 下界裁剪 + 块覆盖地板
# ---------------------------------------------------------------------------


def make_weights(data: Sequence[Demo], mode: str, alpha: float = 1.0,
                 hard_threshold: float = 0.60, coverage_floor: float = 0.12
                 ) -> List[float]:
    if mode == "uniform_all":
        return [1.0] * len(data)
    if mode == "uniform_ok":
        return [1.0 if d.q.get("outcome", 0.0) >= 0.5 else 0.0 for d in data]
    if mode == "hard_filter":
        return [1.0 if (d.q.get("outcome", 0.0) >= 0.5
                        and d.quality >= hard_threshold) else 0.0
                for d in data]
    if mode == "quality_weighted":
        w = [0.0 if d.q.get("outcome", 0.0) < 0.5
             else clamp(d.quality ** alpha, 0.02, 1.0) for d in data]
        total = sum(w)
        if total <= 0.0 or coverage_floor <= 0.0:
            return w
        # 块覆盖地板：任何块类型的有效权重份额不得低于 coverage_floor
        for c in CHUNK_TYPES:
            idxs = [i for i, d in enumerate(data) if d.ctype == c]
            share = sum(w[i] for i in idxs) / max(1e-12, total)
            if 0.0 < share < coverage_floor:
                scale = coverage_floor / share
                for i in idxs:
                    w[i] *= scale
                total = sum(w)
        return w
    raise ValueError(f"unknown mode: {mode}")


def effective_sample_size(weights: Sequence[float]) -> float:
    s1 = sum(w for w in weights if w > 0.0)
    s2 = sum(w * w for w in weights if w > 0.0)
    return (s1 * s1 / s2) if s2 > 0.0 else 0.0


def quality_auc(data: Sequence[Demo]) -> float:
    """质量分对「示范标签是否正确」的 AUROC（仅评估用）。"""
    pos = [d.quality for d in data if d.correct]
    neg = [d.quality for d in data if not d.correct]
    if not pos or not neg:
        return float("nan")
    wins = 0.0
    for p in pos:
        for n in neg:
            wins += 1.0 if p > n else (0.5 if p == n else 0.0)
    return wins / (len(pos) * len(neg))


# ---------------------------------------------------------------------------
# 3. 质量感知主动重标注（DAgger 式数据修复）
# ---------------------------------------------------------------------------


def acquisition_scores(policy: LinearSoftmaxPolicy,
                       data: Sequence[Demo]) -> List[float]:
    scores: List[float] = []
    for d in data:
        if d.q.get("outcome", 0.0) < 0.5:
            scores.append(-1.0)   # 失败结果先丢弃/重执行，不靠重标注修复
            continue
        u = policy.entropy(d.ctype, d.x)
        # 低一致性/低动力学一致性 + 策略高熵 => 最值得花人力重标
        label_risk = (1.0 - d.q.get("agree", 0.0)) * 0.7 + \
                     (1.0 - d.q.get("dyn", 0.0)) * 0.3
        scores.append(u * (0.25 + label_risk))
    return scores


def active_relabel(policy: LinearSoftmaxPolicy, data: List[Demo],
                   true_policy: TruePolicy, budget: int,
                   rng: random.Random) -> Tuple[List[Demo], int]:
    scores = acquisition_scores(policy, data)
    order = sorted(range(len(data)), key=lambda i: -scores[i])
    chosen = [i for i in order[:budget] if scores[i] >= 0.0]
    out: List[Demo] = []
    fixed = 0
    chosen_set = set(chosen)
    for i, d in enumerate(data):
        if i in chosen_set:
            # 重标注 oracle（仿真中可得）：用真实状态给出正确动作
            correct_action = d.true_action
            if correct_action != d.action:
                fixed += 1
            new_q = dict(d.q)
            new_q["agree"] = 1.0
            new_q["dyn"] = max(new_q["dyn"], 0.9)
            out.append(replace(d, action=correct_action,
                               q=new_q,
                               quality=aggregate_quality(new_q),
                               correct=True, relabeled=True))
        else:
            out.append(d)
    return out, fixed


# ---------------------------------------------------------------------------
# 4. 质量校准的块可靠性先验 + 数据债 + 重试预算
# ---------------------------------------------------------------------------


def wilson_lcb(k: float, n_eff: float, z: float = 1.96) -> float:
    if n_eff <= 0.0:
        return 0.0
    p = clamp(k / n_eff, 0.0, 1.0)
    den = 1.0 + z * z / n_eff
    center = (p + z * z / (2.0 * n_eff)) / den
    half = z * math.sqrt(max(0.0, p * (1.0 - p) / n_eff
                            + z * z / (4.0 * n_eff * n_eff))) / den
    return clamp(center - half, 0.0, 1.0)


@dataclass
class ChunkDataHealth:
    ctype: str
    n: int
    n_eff: float
    mean_q: float
    raw_rate: float
    weighted_rate: float
    lcb: float
    data_debt: bool


def assess_data_health(data: Sequence[Demo], q_min: float = 0.62,
                       ess_ratio_min: float = 0.55) -> Dict[str, ChunkDataHealth]:
    out: Dict[str, ChunkDataHealth] = {}
    for c in CHUNK_TYPES:
        ds = [d for d in data if d.ctype == c]
        ws = [max(0.0, d.quality) for d in ds]
        ess = effective_sample_size(ws)
        mean_q = sum(ws) / max(1, len(ws))
        raw_rate = sum(1.0 for d in ds if d.correct) / max(1, len(ds))
        wsum = sum(ws)
        w_rate = (sum(w * (1.0 if d.correct else 0.0) for w, d in zip(ws, ds))
                  / wsum) if wsum > 0 else 0.0
        lcb = wilson_lcb(w_rate * ess, ess)
        debt = (mean_q < q_min) or (ess / max(1, len(ds)) < ess_ratio_min)
        out[c] = ChunkDataHealth(c, len(ds), ess, mean_q, raw_rate,
                                 w_rate, lcb, debt)
    return out


class ReliabilityBudget:
    """承接 ERIM-EMBC 定义 9：对数域预算 Σ -log R_k(n_k) ≤ -log R_target。"""

    def __init__(self, target: float = 0.85, retry_corr: float = 0.3) -> None:
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, rates: Dict[str, float], max_n: int = 6,
                 retry_cost: float = 0.35) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        alloc = {c: 1 for c in CHUNK_TYPES}
        usage = sum(-math.log(max(1e-9, self.chunk_reliability(rates[c], 1)))
                    for c in CHUNK_TYPES)
        while usage > budget:
            best, best_gain = None, 0.0
            for c in CHUNK_TYPES:
                n = alloc[c]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9, self.chunk_reliability(rates[c], n)))
                b_next = -math.log(max(1e-9, self.chunk_reliability(rates[c], n + 1)))
                gain = (b_now - b_next) / retry_cost
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return alloc, False, usage
            n = alloc[best]
            b_now = -math.log(max(1e-9, self.chunk_reliability(rates[best], n)))
            b_next = -math.log(max(1e-9, self.chunk_reliability(rates[best], n + 1)))
            usage -= (b_now - b_next)
            alloc[best] = n + 1
        return alloc, True, usage


# ---------------------------------------------------------------------------
# 5. 自检演示
# ---------------------------------------------------------------------------


def run_seed(seed: int, n_train: int = 480, n_test: int = 420,
             verbose: bool = False) -> Dict[str, Any]:
    rng = random.Random(seed)
    true_policy = TruePolicy(seed=11)
    train = generate_dataset(n_train, rng, true_policy, clean=False)
    test = generate_dataset(n_test, rng, true_policy, clean=True)

    res: Dict[str, Any] = {
        "seed": seed,
        "quality_auc": quality_auc(train),
        "summary": quality_summary(train),
    }
    w_uniform_all = make_weights(train, "uniform_all")
    w_uniform_ok = make_weights(train, "uniform_ok")
    w_hard = make_weights(train, "hard_filter", hard_threshold=0.60)
    w_qw = make_weights(train, "quality_weighted", alpha=1.0)

    for name, ws in (("uniform_all", w_uniform_all),
                     ("uniform_ok", w_uniform_ok),
                     ("hard_filter", w_hard),
                     ("quality_weighted", w_qw)):
        pol = LinearSoftmaxPolicy()
        pol.train(train, ws)
        ev = evaluate(pol, test)
        res[name] = {
            "metrics": ev,
            "ess": effective_sample_size(ws),
            "kept": sum(1 for w in ws if w > 0.0),
            "weight_share": {
                c: (sum(w for d, w in zip(train, ws) if d.ctype == c) /
                    max(1e-12, sum(ws))) for c in CHUNK_TYPES
            },
        }

    # 主动重标注：在 quality_weighted 策略上选 10% 样本重标
    pol_qw = LinearSoftmaxPolicy()
    pol_qw.train(train, w_qw)
    budget = int(0.10 * len(train))
    repaired, n_fixed = active_relabel(pol_qw, train, true_policy, budget, rng)
    w_repaired = make_weights(repaired, "quality_weighted", alpha=1.0)
    pol_rep = LinearSoftmaxPolicy()
    pol_rep.train(repaired, w_repaired)
    ev_rep = evaluate(pol_rep, test)
    res["quality_weighted_relabel"] = {
        "metrics": ev_rep,
        "ess": effective_sample_size(w_repaired),
        "kept": sum(1 for w in w_repaired if w > 0.0),
        "relabel_budget": budget,
        "labels_fixed": n_fixed,
        "relabeled_count": sum(1 for d in repaired if d.relabeled),
    }

    # 数据健康 + 保守可靠性先验 + 预算
    health = assess_data_health(train)
    res["health"] = {c: health[c].__dict__ for c in CHUNK_TYPES}
    res["quality_auc_grasp"] = quality_auc([d for d in train if d.ctype == "grasp"])

    # 用保守 LCB 与「原始成功率」分别做预算对照（串行三块，各类型一次）
    raw_rates = {c: max(0.05, health[c].raw_rate) for c in CHUNK_TYPES}
    lcb_rates = {c: max(0.05, health[c].lcb) for c in CHUNK_TYPES}
    budget = ReliabilityBudget(target=0.80)
    alloc_raw, feas_raw, use_raw = budget.allocate(raw_rates, max_n=8)
    alloc_lcb, feas_lcb, use_lcb = budget.allocate(lcb_rates, max_n=8)
    res["budget_raw"] = {"rates": raw_rates, "alloc": alloc_raw,
                         "feasible": feas_raw, "usage": use_raw}
    res["budget_lcb"] = {"rates": lcb_rates, "alloc": alloc_lcb,
                         "feasible": feas_lcb, "usage": use_lcb}
    res["data_debt_types"] = [c for c in CHUNK_TYPES if health[c].data_debt]

    if verbose:
        print(f"seed={seed}  n_train={n_train}  n_test={n_test}")
        print(f"  quality AUROC(correct)={res['quality_auc']:.3f}  "
              f"mean_q={res['summary']['mean_q']:.3f}  "
              f"correct={res['summary']['correct_rate']:.3f}")
        print(f"  mean_q correct={res['summary']['mean_q_correct']:.3f} vs "
              f"wrong={res['summary']['mean_q_wrong']:.3f}")
        print("  " + "-" * 66)
        for name in ("uniform_all", "uniform_ok", "hard_filter", "quality_weighted"):
            m = res[name]["metrics"]
            share = res[name]["weight_share"]
            print(f"  {name:<18s} acc={m['acc']:.3f} ece={m['ece']:.3f} "
                  f"grasp={m['acc_grasp']:.3f} carry={m['acc_carry']:.3f} "
                  f"ess={res[name]['ess']:5.1f} kept={res[name]['kept']:3d} "
                  f"share_grasp={share['grasp']:.2f}")
        m = res["quality_weighted_relabel"]["metrics"]
        print(f"  {'quality+relabel':<18s} acc={m['acc']:.3f} ece={m['ece']:.3f} "
              f"grasp={m['acc_grasp']:.3f} carry={m['acc_carry']:.3f} "
              f"fixed={res['quality_weighted_relabel']['labels_fixed']}/"
              f"{res['quality_weighted_relabel']['relabel_budget']}")
        print("  " + "-" * 66)
        for c in CHUNK_TYPES:
            h = health[c]
            print(f"  health {c:<8s} n={h.n:3d} ess={h.n_eff:5.1f} "
                  f"q={h.mean_q:.3f} raw={h.raw_rate:.3f} "
                  f"weighted={h.weighted_rate:.3f} lcb={h.lcb:.3f} "
                  f"debt={h.data_debt}")
        print(f"  budget raw feasible={feas_raw} usage={use_raw:.3f} alloc={alloc_raw}")
        print(f"  budget lcb feasible={feas_lcb} usage={use_lcb:.3f} alloc={alloc_lcb}")
        print(f"  data-debt types={res['data_debt_types']}")
    return res


def demo() -> None:
    print("=" * 78)
    print("DQ-IL-EMBC 自检：质量感知模仿学习 + 数据债 + 可靠性先验")
    print("=" * 78)
    all_res = []
    for seed in (1, 2, 3, 4, 5):
        r = run_seed(seed)
        all_res.append(r)

    # 汇总
    print("\n[1] 5 seeds 汇总（均值）")
    names = ("uniform_all", "uniform_ok", "hard_filter", "quality_weighted",
             "quality_weighted_relabel")
    for name in names:
        acc = sum(r[name]["metrics"]["acc"] for r in all_res) / len(all_res)
        ece = sum(r[name]["metrics"]["ece"] for r in all_res) / len(all_res)
        grasp = sum(r[name]["metrics"]["acc_grasp"] for r in all_res) / len(all_res)
        carry = sum(r[name]["metrics"]["acc_carry"] for r in all_res) / len(all_res)
        print(f"  {name:<24s} acc={acc:.4f} ece={ece:.4f} "
              f"grasp={grasp:.4f} carry={carry:.4f}")
    auc = sum(r["quality_auc"] for r in all_res) / len(all_res)
    print(f"  quality AUROC(correct)={auc:.4f}")

    print("\n[2] 单 seed 详情（seed=1）")
    run_seed(1, verbose=True)

    # 自检断言（防回归）
    r = all_res[0]
    def acc_of(res: Dict[str, Any], name: str) -> float:
        return res[name]["metrics"]["acc"]
    assert 0.0 < r["quality_auc"] < 1.0
    for rr in all_res:
        assert 0.0 < rr["quality_auc"] < 1.0
        assert acc_of(rr, "quality_weighted") >= acc_of(rr, "uniform_ok") - 1e-9
        assert rr["quality_weighted"]["ess"] > 0
        assert rr["quality_weighted"]["kept"] > rr["hard_filter"]["kept"]
        assert rr["quality_weighted_relabel"]["labels_fixed"] >= 0
        assert (acc_of(rr, "quality_weighted_relabel")
                >= acc_of(rr, "quality_weighted") - 0.015)
    avg_q = sum(rr["quality_weighted"]["metrics"]["acc"] for rr in all_res) / len(all_res)
    avg_u = sum(rr["uniform_all"]["metrics"]["acc"] for rr in all_res) / len(all_res)
    avg_h = sum(rr["hard_filter"]["metrics"]["acc"] for rr in all_res) / len(all_res)
    avg_r = sum(rr["quality_weighted_relabel"]["metrics"]["acc"] for rr in all_res) / len(all_res)
    assert avg_q > avg_u, (avg_q, avg_u)
    assert avg_q > avg_h, (avg_q, avg_h)
    assert avg_r > avg_q, (avg_r, avg_q)
    # 消融/敏感性：alpha 与硬阈值
    print("\n[3] 敏感性：质量权重指数 alpha（seed=1..3 平均 acc）")
    for alpha in (0.0, 0.5, 1.0, 2.0, 3.0):
        accs = []
        for seed in (1, 2, 3):
            rng = random.Random(seed)
            tp = TruePolicy(seed=11)
            tr = generate_dataset(480, rng, tp, clean=False)
            te = generate_dataset(420, rng, tp, clean=True)
            ws = make_weights(tr, "uniform_all" if alpha == 0.0
                              else "quality_weighted", alpha=max(alpha, 1e-9))
            pol = LinearSoftmaxPolicy()
            pol.train(tr, ws)
            accs.append(evaluate(pol, te)["acc"])
        print(f"  alpha={alpha:<4.1f} mean_acc={sum(accs)/len(accs):.4f}")

    print("\n[4] 消融：覆盖率地板 coverage_floor（seed=1..3 平均 acc / grasp）")
    for floor in (0.0, 0.05, 0.12, 0.25):
        accs, grasps = [], []
        for seed in (1, 2, 3):
            rng = random.Random(seed)
            tp = TruePolicy(seed=11)
            tr = generate_dataset(480, rng, tp, clean=False)
            te = generate_dataset(420, rng, tp, clean=True)
            ws = make_weights(tr, "quality_weighted", alpha=1.0,
                              coverage_floor=floor)
            pol = LinearSoftmaxPolicy()
            pol.train(tr, ws)
            ev = evaluate(pol, te)
            accs.append(ev["acc"])
            grasps.append(ev["acc_grasp"])
        print(f"  floor={floor:<4.2f} mean_acc={sum(accs)/len(accs):.4f} "
              f"grasp={sum(grasps)/len(grasps):.4f}")
    print("=" * 78)
    print("全部自检通过。")


if __name__ == "__main__":
    demo()
