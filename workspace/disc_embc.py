#!/usr/bin/env python3
"""DISC-EMBC: Data-scale Imitation with Shielded Chunks —
Embodied Multi-modal Behavioral Controller.

承袭第 1-4 轮：事件自动机 / FTO 选型 / 块验证 / 延迟与重试预算 /
ERIM-EMBC（可靠性预算、FMEA、伦理三级审查、哈希链审计、痛点挖掘）。
本轮（第 5 轮，灵感词：模仿学习、数据规模）新增：
  1) 分层示范数据集 + 去重/质量/同意过滤的有效样本量 N_eff；
  2) 分层幂律数据缩放律 r(N)=r_inf-A(N+n0)^(-beta) 与 split-conformal LCB；
  3) 模仿策略 π_IL 作为提案、保护性门控 + 硬谓词 shield（review-then-act）；
  4) 数据预算 × 在线重试预算的联合（摊销成本）可靠性分配；
  5) 痛点 × 覆盖缺口 × 边际价值的 DAgger 式数据飞轮；
  6) 缩放律有效性域 / OOD 失效保护与数据血缘哈希链审计。

零第三方依赖，`python disc_embc.py` 直接运行并通过全部自检。
"""
from __future__ import annotations

import itertools
import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

# ==================== 0. 承袭第 4 轮：审计哈希链 ====================


class AuditLog:
    """append-only 审计日志；SHA-256 哈希链使任何篡改可被 verify() 检出。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 1. 分层数据缩放律与保形下界（定义 17） ====================


@dataclass
class ScalingLaw:
    """r(N) = r_inf - A * (N + n0)^(-beta)，beta in (0,1]，A >= 0。"""

    r_inf: float
    A: float
    beta: float
    n0: float = 5.0
    resid_q: float = 0.0
    fit_min: float = 0.0
    fit_max: float = 0.0
    n_fit: int = 0

    def predict_raw(self, N: float) -> float:
        N = max(0.0, float(N))
        return self.r_inf - self.A * ((N + self.n0) ** (-self.beta))

    def predict(self, N: float) -> float:
        return min(0.999, max(0.0, self.predict_raw(N)))

    def lcb(self, N: float) -> float:
        return max(0.0, min(0.999, self.predict(N) - self.resid_q))

    def ucb(self, N: float) -> float:
        return max(0.0, min(0.999, self.predict(N) + self.resid_q))

    def in_domain(self, N: float, extrap_factor: float = 1.5) -> bool:
        return (self.fit_min * 0.5 - 1e-9 <= N
                <= self.fit_max * extrap_factor + 1e-9)


def _solve_linear(A: List[List[float]], b: List[float]) -> Optional[List[float]]:
    """小规模高斯消元（带部分主元）；奇异返回 None。"""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            return None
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


def _fit_params(xs: Sequence[float], ys: Sequence[float], n0: float
                ) -> Optional[Tuple[float, float, float]]:
    """对给定 beta 网格做 2 参数线性最小二乘，返回 (r_inf, A, beta)。"""
    if len(xs) < 2:
        return None
    best: Optional[Tuple[float, float, float, float]] = None  # sse, r_inf, A, beta
    for bi in range(5, 101, 2):                       # beta = 0.05 .. 1.00
        beta = bi / 100.0
        s11 = float(len(xs))
        s12 = 0.0
        s22 = 0.0
        r1 = 0.0
        r2 = 0.0
        ts: List[float] = []
        for x, y in zip(xs, ys):
            t = (max(0.0, x) + n0) ** (-beta)
            ts.append(t)
            s12 -= t
            s22 += t * t
            r1 += y
            r2 -= t * y
        det = s11 * s22 - s12 * s12
        if abs(det) < 1e-14:
            continue
        r_inf = (r1 * s22 - s12 * r2) / det
        A = (s11 * r2 - r1 * s12) / det
        # 硬约束投影：A >= 0, r_inf <= 0.999
        if r_inf > 0.999:
            r_inf = 0.999
            denom = sum(t * t for t in ts)
            A = sum(t * (r_inf - y) for t, y in zip(ts, ys)) / max(1e-12, denom)
        if r_inf < 0.0:
            r_inf = 0.0
        if A < 0.0:
            A = 0.0
        sse = 0.0
        for x, y in zip(xs, ys):
            pred = r_inf - A * ((max(0.0, x) + n0) ** (-beta))
            pred = min(0.999, max(0.0, pred))
            sse += (y - pred) ** 2
        if best is None or sse < best[0]:
            best = (sse, r_inf, A, beta)
    if best is None:
        return None
    _, r_inf, A, beta = best
    return r_inf, A, beta


def fit_scaling_law(observations: Sequence[Tuple[float, float]],
                    n0: float = 5.0, delta: float = 0.05
                    ) -> Optional[ScalingLaw]:
    """train/cal split 拟合幂律 + split-conformal 单侧残差分位数。"""
    obs = sorted(observations, key=lambda p: p[0])
    if len(obs) < 4:
        return None
    train = [p for i, p in enumerate(obs) if i % 2 == 0]
    cal = [p for i, p in enumerate(obs) if i % 2 == 1]
    xs = [p[0] for p in train]
    ys = [p[1] for p in train]
    params = _fit_params(xs, ys, n0)
    if params is None:
        return None
    r_inf, A, beta = params
    tmp = ScalingLaw(r_inf, A, beta, n0=n0)
    residuals = sorted(abs(y - tmp.predict(x)) for x, y in cal)
    # split conformal 单侧 (1-delta) 分位（小样本保守取上界）
    if residuals:
        k = min(len(residuals) - 1,
                max(0, math.ceil((len(residuals) + 1) * (1.0 - delta)) - 1))
        resid_q = max(0.0, residuals[k])
    else:
        resid_q = 0.0
    law = ScalingLaw(r_inf, A, beta, n0=n0, resid_q=resid_q,
                     fit_min=min(p[0] for p in obs),
                     fit_max=max(p[0] for p in obs),
                     n_fit=len(train))
    return law


# ==================== 2. 分层示范数据与有效样本量（定义 16） ====================


@dataclass
class Demo:
    stratum: str
    feature: Tuple[float, float, float]
    action: float
    quality: float = 1.0
    safe: bool = True
    consent: bool = True


def _dist(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def effective_size(demos: Sequence[Demo], stratum: str, eps: float = 0.06
                   ) -> float:
    """N_eff = Σ q_d / (1 + 近邻重复数)；只统计 safe ∧ consent 的示范。"""
    elig = [d for d in demos
            if d.stratum == stratum and d.safe and d.consent]
    total = 0.0
    for d in elig:
        dup = 1 + sum(1 for o in elig
                      if o is not d and _dist(o.feature, d.feature) <= eps)
        total += d.quality / dup
    return total


# ==================== 3. 模仿策略集成 + 门控 + 硬谓词 shield（定义 18） ====================


def ridge_fit(X: List[List[float]], y: List[float], lam: float = 0.05
              ) -> List[float]:
    n = len(X[0])
    A = [[sum(row[i] * row[j] for row in X) + (lam if i == j else 0.0)
          for j in range(n)] for i in range(n)]
    b = [sum(row[i] * yi for row, yi in zip(X, y)) for i in range(n)]
    w = _solve_linear(A, b)
    return w if w is not None else [0.0] * n


class RidgeEnsemble:
    """M 个 bootstrap ridge 线性策略；预测均值与集成不一致度。"""

    def __init__(self, demos: Sequence[Demo], stratum: str, M: int = 5,
                 lam: float = 0.05, seed: int = 0):
        elig = [d for d in demos
                if d.stratum == stratum and d.safe and d.consent]
        self.models: List[List[float]] = []
        self.eligible = elig
        rng = random.Random(seed)
        if not elig:
            self.models = [[0.0, 0.0, 0.0, 0.0] for _ in range(M)]
            return
        for _ in range(M):
            sample = [elig[rng.randrange(len(elig))] for _ in range(len(elig))]
            X = [[1.0, d.feature[0], d.feature[1], d.feature[2]] for d in sample]
            y = [d.action for d in sample]
            self.models.append(ridge_fit(X, y, lam=lam))

    def predict(self, x: Tuple[float, float, float]) -> Tuple[float, float]:
        row = [1.0, x[0], x[1], x[2]]
        preds = [sum(w * v for w, v in zip(m, row)) for m in self.models]
        mean = sum(preds) / len(preds)
        var = sum((p - mean) ** 2 for p in preds) / len(preds)
        return mean, math.sqrt(var)

    def ood_score(self, x: Tuple[float, float, float]) -> float:
        if not self.eligible:
            return float("inf")
        return min(_dist(x, d.feature) for d in self.eligible)


def true_action(x: Tuple[float, float, float]) -> float:
    return min(0.95, max(0.02, 0.20 + 0.50 * x[0] + 0.35 * x[1] - 0.10 * x[2]))


def rule_action(x: Tuple[float, float, float]) -> float:
    return min(0.90, max(0.05, 0.20 + 0.20 * x[0] + 0.15 * x[1]))


def hard_shield(action: float, ctx: Dict[str, Any]) -> Tuple[bool, str]:
    """硬安全/伦理谓词（零容忍）；返回 (允许?, 原因)。"""
    if ctx.get("human_near", False) and not ctx.get("consent_confirmed", False):
        return False, "E1_human_no_consent"
    if ctx.get("fragile", False) and action > 0.60:
        return False, "E2_fragile_speed"
    if action > 0.90:
        return False, "S1_speed_limit"
    if action < 0.0:
        return False, "S2_negative_action"
    return True, "ok"


@dataclass
class GateDecision:
    accepted: bool
    action: float
    source: str            # IL / RULE / BLOCK
    uncertainty: float
    ood: float
    reasons: List[str] = field(default_factory=list)


def gated_act(ensemble: RidgeEnsemble, x: Tuple[float, float, float],
              ctx: Dict[str, Any], r_lcb: float,
              u_max: float = 0.12, ood_max: float = 0.55,
              r_min: float = 0.80) -> GateDecision:
    mean, u = ensemble.predict(x)
    ood = ensemble.ood_score(x)
    reasons: List[str] = []
    gate_open = True
    if u > u_max:
        gate_open = False
        reasons.append("uncertain")
    if ood > ood_max:
        gate_open = False
        reasons.append("ood")
    if r_lcb < r_min:
        gate_open = False
        reasons.append("low_lcb")
    if gate_open:
        ok, why = hard_shield(mean, ctx)
        if ok:
            return GateDecision(True, mean, "IL", u, ood, ["gate_open", "shield_ok"])
        reasons.append("shield:" + why)
    ruled = rule_action(x)
    ok_r, why_r = hard_shield(ruled, ctx)
    if not ok_r:
        return GateDecision(False, ruled, "BLOCK", u, ood, reasons + ["rule_block:" + why_r])
    return GateDecision(False, ruled, "RULE", u, ood, reasons + ["fallback_rule"])


# ==================== 4. 联合数据/重试预算分配（定义 19） ====================


@dataclass
class StratumSpec:
    name: str
    law: ScalingLaw
    true_law: Optional[ScalingLaw] = None
    data_cost: float = 1.0
    retry_cost: float = 0.35
    pain: float = 1.0


def block_b(r: float, n: int, retry_corr: float = 0.3) -> float:
    """b = -log(1-(1-r)^n_eff)，与第 4 轮定义 9 一致。"""
    if r <= 0.0:
        return 1e9
    n = max(1, int(n))
    n_eff = n / (1.0 + (n - 1) * retry_corr)
    R = 1.0 - (1.0 - r) ** n_eff
    return -math.log(max(1e-12, R))


def allocate_joint(specs: Sequence[StratumSpec], target: float,
                   C_data: float, C_retry: float, H: int = 100,
                   N_min: int = 5, n_max: int = 3,
                   retry_corr: float = 0.3,
                   use_lcb: bool = True) -> Dict[str, Any]:
    """双预算下按 边际 b 降幅/摊销成本 贪心分配数据量与重试次数。"""
    B = -math.log(target)
    N = {s.name: N_min for s in specs}
    n = {s.name: 1 for s in specs}
    data_spent = sum(s.data_cost * N_min for s in specs)
    retry_spent = sum(s.retry_cost * 1 for s in specs)

    def rfun(s: StratumSpec, Nv: int) -> float:
        return s.law.lcb(Nv) if use_lcb else s.law.predict(Nv)

    usage = sum(block_b(rfun(s, N[s.name]), n[s.name], retry_corr)
                for s in specs)
    while usage > B + 1e-12:
        best: Optional[Tuple[float, str, str]] = None
        for s in specs:
            r_now = rfun(s, N[s.name])
            b_now = block_b(r_now, n[s.name], retry_corr)
            # 加 1 个有效示范
            N_new = N[s.name] + 1
            if (data_spent + s.data_cost <= C_data + 1e-9
                    and s.law.in_domain(N_new, 2.0)):
                b_new = block_b(rfun(s, N_new), n[s.name], retry_corr)
                gain = (b_now - b_new) / (s.data_cost / H)
                if gain > 0 and (best is None or gain > best[0]):
                    best = (gain, "data", s.name)
            # 加 1 次重试
            if (n[s.name] < n_max
                    and retry_spent + s.retry_cost <= C_retry + 1e-9):
                b_new = block_b(r_now, n[s.name] + 1, retry_corr)
                gain = (b_now - b_new) / s.retry_cost
                if gain > 0 and (best is None or gain > best[0]):
                    best = (gain, "retry", s.name)
        if best is None:
            break
        _, kind, name = best
        s = next(x for x in specs if x.name == name)
        if kind == "data":
            N[name] += 1
            data_spent += s.data_cost
            usage = sum(block_b(rfun(x, N[x.name]), n[x.name], retry_corr)
                        for x in specs)
        else:
            n[name] += 1
            retry_spent += s.retry_cost
            usage = sum(block_b(rfun(x, N[x.name]), n[x.name], retry_corr)
                        for x in specs)
    return {
        "N": N, "n": n, "usage": usage, "B": B,
        "feasible": usage <= B + 1e-9,
        "data_spent": data_spent, "retry_spent": retry_spent,
        "amort_cost": data_spent / H + retry_spent,
        "r_used": {s.name: rfun(s, N[s.name]) for s in specs},
    }


def polish_allocation(specs: Sequence[StratumSpec], alloc: Dict[str, Any],
                      target: float, C_data: float, C_retry: float, H: int = 100,
                      N_min: int = 5, n_max: int = 3,
                      retry_corr: float = 0.3,
                      use_lcb: bool = True, passes: int = 8) -> Dict[str, Any]:
    """贪心后的单块精确坐标下降：对每个块尝试 (N', n') 以降低摊销成本。"""
    B = -math.log(target)
    N = dict(alloc["N"])
    n = dict(alloc["n"])
    data_spent = alloc["data_spent"]
    retry_spent = alloc["retry_spent"]

    def rfun(s: StratumSpec, Nv: int) -> float:
        return s.law.lcb(Nv) if use_lcb else s.law.predict(Nv)

    def usage_of(Nd: Dict[str, int], nd: Dict[str, int]) -> float:
        return sum(block_b(rfun(s, Nd[s.name]), nd[s.name], retry_corr)
                   for s in specs)

    def cost_of(ds: float, rs: float) -> float:
        return ds / H + rs

    best_cost = cost_of(data_spent, retry_spent)
    for _ in range(passes):
        improved = False
        for s in specs:
            cur_N, cur_n = N[s.name], n[s.name]
            data_rest = data_spent - s.data_cost * cur_N
            retry_rest = retry_spent - s.retry_cost * cur_n
            N_hi = int(min(
                (C_data - data_rest) // s.data_cost,
                math.floor(s.law.fit_max * 2.0)))
            if N_hi < N_min:
                continue
            for n_new in range(1, n_max + 1):
                if retry_rest + s.retry_cost * n_new > C_retry + 1e-9:
                    continue
                # 二元搜索最小 N 使总 usage <= B
                lo, hi = N_min, N_hi
                def ok(Nv: int) -> bool:
                    return usage_of({**N, s.name: Nv}, {**n, s.name: n_new}) <= B + 1e-12
                if not ok(hi):
                    continue
                while lo < hi:
                    mid = (lo + hi) // 2
                    if ok(mid):
                        hi = mid
                    else:
                        lo = mid + 1
                N_try = lo
                ds_try = data_rest + s.data_cost * N_try
                rs_try = retry_rest + s.retry_cost * n_new
                c_try = cost_of(ds_try, rs_try)
                if c_try < best_cost - 1e-9:
                    N[s.name] = N_try
                    n[s.name] = n_new
                    data_spent, retry_spent = ds_try, rs_try
                    best_cost = c_try
                    improved = True
                    break
        if not improved:
            break
    usage = usage_of(N, n)
    return {
        "N": N, "n": n, "usage": usage, "B": B,
        "feasible": usage <= B + 1e-9,
        "data_spent": data_spent, "retry_spent": retry_spent,
        "amort_cost": cost_of(data_spent, retry_spent),
        "r_used": {s.name: rfun(s, N[s.name]) for s in specs},
    }


def allocate_uniform_data_retry_greedy(specs: Sequence[StratumSpec], target: float,
                                       C_data: float, C_retry: float, H: int = 100,
                                       n_max: int = 3, retry_corr: float = 0.3
                                       ) -> Dict[str, Any]:
    """基线：所有 stratum 取相同 N，扫描最小可行的 N，再用重试贪心补可靠性。"""
    B = -math.log(target)
    total_cost = sum(s.data_cost for s in specs)
    max_common = max(1, int(C_data // total_cost))
    best_feasible: Optional[Dict[str, Any]] = None
    for N_common in range(1, max_common + 1):
        N = {s.name: N_common for s in specs}
        n = {s.name: 1 for s in specs}
        retry_spent = sum(s.retry_cost for s in specs)
        usage = sum(block_b(s.law.lcb(N[s.name]), 1, retry_corr) for s in specs)
        while usage > B + 1e-12:
            best: Optional[Tuple[float, str]] = None
            for s in specs:
                if n[s.name] >= n_max:
                    continue
                if retry_spent + s.retry_cost > C_retry + 1e-9:
                    continue
                r = s.law.lcb(N[s.name])
                b_now = block_b(r, n[s.name], retry_corr)
                b_new = block_b(r, n[s.name] + 1, retry_corr)
                gain = (b_now - b_new) / s.retry_cost
                if gain > 0 and (best is None or gain > best[0]):
                    best = (gain, s.name)
            if best is None:
                break
            _, name = best
            s = next(x for x in specs if x.name == name)
            n[name] += 1
            retry_spent += s.retry_cost
            usage = sum(block_b(x.law.lcb(N[x.name]), n[x.name], retry_corr)
                        for x in specs)
        if usage <= B + 1e-9:
            data_spent = sum(s.data_cost * N[s.name] for s in specs)
            cand = {
                "N": N, "n": n, "usage": usage, "B": B, "feasible": True,
                "data_spent": data_spent, "retry_spent": retry_spent,
                "amort_cost": data_spent / H + retry_spent,
            }
            if best_feasible is None or cand["amort_cost"] < best_feasible["amort_cost"]:
                best_feasible = cand
    if best_feasible is not None:
        return best_feasible
    N = {s.name: max_common for s in specs}
    return {"N": N, "n": {s.name: 1 for s in specs}, "usage": float("inf"),
            "B": B, "feasible": False,
            "data_spent": sum(s.data_cost * max_common for s in specs),
            "retry_spent": sum(s.retry_cost for s in specs),
            "amort_cost": float("inf")}


def brute_force_optimal(specs: Sequence[StratumSpec], target: float,
                        C_data: float, C_retry: float, H: int = 100,
                        N_max: int = 80, n_max: int = 3,
                        retry_corr: float = 0.3) -> Optional[Dict[str, Any]]:
    """小规模穷举，检验联合贪心的成本差距（K=2 时使用）。"""
    B = -math.log(target)
    best: Optional[Dict[str, Any]] = None
    ranges = [range(1, N_max + 1) for _ in specs]
    for Ns in itertools.product(*ranges):
        data_spent = sum(s.data_cost * v for s, v in zip(specs, Ns))
        if data_spent > C_data + 1e-9:
            continue
        for ns in itertools.product(range(1, n_max + 1), repeat=len(specs)):
            if any(not s.law.in_domain(v, 2.0) for s, v in zip(specs, Ns)):
                continue
            retry_spent = sum(s.retry_cost * v for s, v in zip(specs, ns))
            if retry_spent > C_retry + 1e-9:
                continue
            usage = sum(block_b(s.law.lcb(Nv), nv, retry_corr)
                        for s, Nv, nv in zip(specs, Ns, ns))
            if usage > B + 1e-12:
                continue
            cost = data_spent / H + retry_spent
            if best is None or cost < best["amort_cost"]:
                best = {"N": {s.name: Nv for s, Nv in zip(specs, Ns)},
                        "n": {s.name: nv for s, nv in zip(specs, ns)},
                        "usage": usage, "amort_cost": cost}
    return best


# ==================== 5. 数据飞轮：原始规模 → 有效覆盖（定义 20） ====================


def simulate_flywheel(specs: Sequence[StratumSpec], target: float,
                      capacity: Dict[str, int], chunk: int = 20,
                      max_raw: int = 6000, n_fixed: int = 2,
                      retry_corr: float = 0.3,
                      strategy: str = "priority") -> Dict[str, Any]:
    """对比随机均匀采集与痛点×覆盖缺口×边际价值优先级采集。

    uniform: 每个 stratum 均匀分摊 raw 数据，按容量 M 的无放回/重复模型
             （期望新覆盖 = (M-cov)*(1-exp(-r/M))），会因重复而浪费规模。
    priority: 逐条把 raw 数据投给 边际可靠性增益/成本 × 覆盖缺口 × 痛点
             最大的 stratum（等价于选未覆盖单元），直到达到目标可靠度。"""
    cov = {s.name: 0 for s in specs}
    raw_total = 0
    B = -math.log(target)
    n = {s.name: n_fixed for s in specs}

    def usage() -> float:
        return sum(block_b(s.law.lcb(cov[s.name]), n[s.name], retry_corr)
                   for s in specs)

    while usage() > B and raw_total < max_raw:
        if strategy == "uniform":
            for s in specs:
                share = chunk / len(specs)
                M = max(1, capacity[s.name])
                uncovered = max(0, M - cov[s.name])
                new = uncovered * (1.0 - math.exp(-share / M))
                cov[s.name] += new
            raw_total += chunk
        else:
            for _ in range(chunk):
                best: Optional[Tuple[float, str]] = None
                for s in specs:
                    M = capacity[s.name]
                    if cov[s.name] >= M - 1e-9:
                        continue
                    gap = max(0.0, 1.0 - cov[s.name] / M)
                    b_now = block_b(s.law.lcb(cov[s.name]), n[s.name], retry_corr)
                    b_next = block_b(s.law.lcb(cov[s.name] + 1.0), n[s.name], retry_corr)
                    marginal = max(0.0, b_now - b_next) / s.data_cost
                    score = s.pain * gap * marginal
                    if score > 0 and (best is None or score > best[0]):
                        best = (score, s.name)
                if best is None:
                    # 所有容量已满：仍消耗 raw 但无有效增益（重复采集）
                    raw_total += 1
                    continue
                cov[best[1]] += 1.0
                raw_total += 1
        # 每 chunk 结束检查；防浮点死循环
    eff = sum(cov.values())
    return {"strategy": strategy, "raw_demos": raw_total,
            "effective_demos": round(eff, 2),
            "efficiency": round(eff / max(1, raw_total), 3),
            "coverage": {k: round(v, 2) for k, v in cov.items()},
            "usage": round(usage(), 4), "target_B": round(B, 4),
            "reached": usage() <= B + 1e-9}


# ==================== 6. 默认场景构造与演示 ====================


TRUE_PARAMS: Dict[str, Tuple[float, float, float]] = {
    # (r_inf, A, beta)；r_inf 为不可约错误上限下的渐近成功率
    "approach": (0.998, 0.18, 0.45),
    "grasp":    (0.990, 0.32, 0.34),
    "carry":    (0.994, 0.24, 0.40),
    "place":    (0.995, 0.23, 0.38),
    "handoff":  (0.988, 0.36, 0.30),
}
DATA_COSTS = {"approach": 0.8, "grasp": 1.6, "carry": 1.1,
              "place": 1.3, "handoff": 1.8}
PAIN = {"approach": 0.4, "grasp": 1.0, "carry": 0.7,
        "place": 0.6, "handoff": 0.9}
RETRY_COST = 0.35


def true_rate(params: Tuple[float, float, float], N: float,
              n0: float = 5.0) -> float:
    r_inf, A, beta = params
    return min(0.999, max(0.0, r_inf - A * ((max(0.0, N) + n0) ** (-beta))))


def make_observations(params: Tuple[float, float, float],
                      ns: Sequence[float] = (10, 20, 40, 80, 160, 320, 640),
                      noise: float = 0.004, seed: int = 7
                      ) -> List[Tuple[float, float]]:
    rng = random.Random(seed)
    out = []
    for N in ns:
        y = true_rate(params, N) + rng.gauss(0.0, noise)
        out.append((float(N), min(0.999, max(0.0, y))))
    return out


def build_specs() -> List[StratumSpec]:
    specs: List[StratumSpec] = []
    for i, (name, params) in enumerate(TRUE_PARAMS.items()):
        obs = make_observations(params, seed=100 + i)
        law = fit_scaling_law(obs)
        assert law is not None
        specs.append(StratumSpec(
            name=name, law=law, true_law=ScalingLaw(*params),
            data_cost=DATA_COSTS[name], retry_cost=RETRY_COST, pain=PAIN[name]))
    return specs


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] 数据缩放律拟合 + split-conformal LCB（定义 17）")
    specs = build_specs()
    for s in specs:
        tr = s.true_law
        assert tr is not None
        print(f"  {s.name:<9s} true=(r_inf={tr.r_inf:.3f}, A={tr.A:.2f}, beta={tr.beta:.2f}) "
              f"fit=(r_inf={s.law.r_inf:.3f}, A={s.law.A:.2f}, beta={s.law.beta:.2f}) "
              f"q={s.law.resid_q:.4f} | N=100 true={tr.predict(100):.3f} "
              f"lcb={s.law.lcb(100):.3f}")

    print()
    print("=" * 78)
    print("[Demo 2] 联合数据/重试预算分配（定义 19；C_data=550, C_retry=3.9, H=100, R=0.90）")
    target = 0.90
    C_data, C_retry, H = 550.0, 3.9, 100
    joint = allocate_joint(specs, target, C_data, C_retry, H=H)
    joint_polished = polish_allocation(specs, joint, target, C_data, C_retry,
                                       H=H, N_min=5, n_max=3)
    print(f"  [贪心] amort_cost={joint['amort_cost']:.3f} -> "
          f"[坐标下降抛光] amort_cost={joint_polished['amort_cost']:.3f}")
    joint = joint_polished
    for s in specs:
        print(f"  {s.name:<9s} N={joint['N'][s.name]:>3d} n={joint['n'][s.name]} "
              f"r_lcb={joint['r_used'][s.name]:.3f} b={block_b(joint['r_used'][s.name], joint['n'][s.name]):.4f}")
    print(f"  B={joint['B']:.4f} usage={joint['usage']:.4f} feasible={joint['feasible']} "
          f"data_spent={joint['data_spent']:.0f}/{C_data:.0f} "
          f"retry_spent={joint['retry_spent']:.2f}/{C_retry:.2f} "
          f"amort_cost={joint['amort_cost']:.3f}")
    uni = allocate_uniform_data_retry_greedy(specs, target, C_data, C_retry, H=H)
    print(f"  [基线 均匀数据+重试贪心] N_common={uni['N']['approach']} "
          f"n={uni['n']} usage={uni['usage']:.4f} feasible={uni['feasible']} "
          f"amort_cost={uni['amort_cost']:.3f}")
    # 小规模 K=2 穷举校验贪心 gap
    sub = specs[:2]
    bf = brute_force_optimal(sub, 0.88, C_data=140, C_retry=1.5, H=50,
                             N_max=60, n_max=3)
    gr0 = allocate_joint(sub, 0.88, C_data=140, C_retry=1.5, H=50, n_max=3)
    gr = polish_allocation(sub, gr0, 0.88, C_data=140, C_retry=1.5, H=50,
                           N_min=5, n_max=3)
    gap = ((gr["amort_cost"] - bf["amort_cost"]) / bf["amort_cost"]
           if bf and bf["amort_cost"] > 0 else float("nan"))
    print(f"  [K=2 小规模穷举] greedy_cost={gr['amort_cost']:.3f} "
          f"opt_cost={bf['amort_cost'] if bf else None} gap={gap * 100:.2f}%")

    print()
    print("=" * 78)
    print("[Demo 3] 模仿策略缩放 + 门控 + 硬谓词 shield（定义 18）")
    rng = random.Random(11)
    base_demos: List[Demo] = []
    for i in range(600):
        x = (rng.uniform(0.10, 0.50), rng.uniform(0.10, 0.50),
             rng.uniform(0.10, 0.50))
        a = true_action(x) + rng.gauss(0.0, 0.02)
        base_demos.append(Demo("grasp", x, min(0.95, max(0.0, a)),
                               quality=1.0, safe=True, consent=True))
    test_xs = [(rng.uniform(0.10, 0.50), rng.uniform(0.10, 0.50),
                rng.uniform(0.10, 0.50)) for _ in range(120)]
    # 高风险压力点：动作目标接近/超过脆弱物体硬限速 0.60
    stress_xs = [(0.50, 0.50, 0.10)] * 30
    ood_x = (0.95, 0.95, 0.95)
    ctx_safe = {"human_near": False, "fragile": False, "consent_confirmed": True}
    ctx_frag = {"human_near": False, "fragile": True, "consent_confirmed": True}
    for N in (5, 20, 80, 320):
        ens = RidgeEnsemble(base_demos[:N], "grasp", seed=N)
        accepted = 0
        il_err = 0.0
        rule_err = 0.0
        shields = 0
        hard_violations = 0
        all_xs = test_xs + stress_xs
        for x in all_xs:
            d = gated_act(ens, x, ctx_frag,
                          r_lcb=specs[1].law.lcb(N), u_max=0.008,
                          ood_max=0.55, r_min=0.88)
            if d.accepted:
                accepted += 1
            if any(r.startswith("shield:") for r in d.reasons):
                shields += 1
            ok, _ = hard_shield(d.action, ctx_frag)
            if not ok:
                hard_violations += 1
            il_err += abs(ens.predict(x)[0] - true_action(x))
            rule_err += abs(rule_action(x) - true_action(x))
        ood_dec = gated_act(ens, ood_x, ctx_safe,
                            r_lcb=specs[1].law.lcb(N), u_max=0.008,
                            ood_max=0.55, r_min=0.88)
        print(f"  N={N:>3d} | IL_MAE={il_err / len(all_xs):.3f} "
              f"rule_MAE={rule_err / len(all_xs):.3f} "
              f"gate_accept={accepted / len(all_xs):.2f} "
              f"shield_overrides={shields} hard_violations={hard_violations} "
              f"| OOD: source={ood_dec.source} ood={ood_dec.ood:.2f} "
              f"reasons={ood_dec.reasons}")

    print()
    print("=" * 78)
    print("[Demo 4] 数据飞轮：随机规模 vs 痛点×覆盖×边际价值（定义 20）")
    capacity = {"approach": 45, "grasp": 45, "carry": 45,
                "place": 45, "handoff": 70}
    for strat in ("uniform", "priority"):
        res = simulate_flywheel(specs, target=0.90, capacity=capacity,
                                chunk=20, max_raw=6000, n_fixed=2,
                                strategy=strat)
        print(f"  [{strat:<8s}] raw={res['raw_demos']:>4d} "
              f"effective={res['effective_demos']:>6.1f} "
              f"eff/raw={res['efficiency']:.3f} "
              f"usage={res['usage']:.4f} (B={res['target_B']:.4f}) "
              f"reached={res['reached']}")

    print()
    print("=" * 78)
    print("[Demo 5] 数据治理 + 血缘审计链（定义 16/21）")
    audit = AuditLog()
    demos = list(base_demos[:80])
    # 注入：10 条不安全示范、8 条无同意、12 条重复示范
    for i in range(10):
        demos.append(Demo("grasp", (0.9, 0.9, 0.9), 0.95, 1.0,
                          safe=False, consent=True))
    for i in range(8):
        demos.append(Demo("grasp", (0.8, 0.8, 0.8), 0.5, 1.0,
                          safe=True, consent=False))
    for i in range(12):
        d = base_demos[0]
        demos.append(Demo("grasp", d.feature, d.action, 1.0,
                          safe=True, consent=True))
    raw_eligible = sum(1 for d in demos if d.stratum == "grasp" and d.safe and d.consent)
    eff = effective_size(demos, "grasp")
    audit.append("data_ingest", {
        "raw": len(demos), "eligible_raw": raw_eligible,
        "effective": round(eff, 2),
        "filtered_unsafe": 10, "filtered_no_consent": 8,
        "duplicate_weight_lost": round(raw_eligible - eff, 2)})
    audit.append("law_fit", {
        "stratum": "grasp", "r_inf": round(specs[1].law.r_inf, 4),
        "A": round(specs[1].law.A, 4), "beta": round(specs[1].law.beta, 4),
        "resid_q": round(specs[1].law.resid_q, 5)})
    audit.append("budget_alloc", {
        "target": target, "feasible": joint["feasible"],
        "usage": round(joint["usage"], 4),
        "N": joint["N"], "n": joint["n"]})
    audit.append("gate_decision", {
        "accepted": False, "source": "RULE", "reasons": ["ood"]})
    print(f"  raw={len(demos)} eligible_raw={raw_eligible} safe&consent_filtered "
          f"effective_N={eff:.2f} (unsafe=10, no_consent=8, duplicates_loss="
          f"{raw_eligible - eff:.2f})")
    print(f"  audit records={len(audit.records)} verify={audit.verify()}")
    audit.tamper_last("usage", 0.0)
    print(f"  after tamper verify={audit.verify()}")

    # ---- 自检断言 ----
    assert joint["feasible"]
    assert joint["usage"] <= joint["B"] + 1e-9
    assert joint["amort_cost"] <= uni["amort_cost"] + 0.05
    assert bf is not None and gap <= 0.10
    assert eff < raw_eligible < len(demos)
    print()
    print("=" * 78)
    print("ALL SELF-CHECKS PASSED")


if __name__ == "__main__":
    demo()
