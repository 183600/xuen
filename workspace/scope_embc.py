#!/usr/bin/env python3
"""SCOPE-EMBC: Success-Calibrated Optimal-control Policy Engine for
Embodied Multi-modal Behavioral Control.

承袭第 4 轮 ERIM-EMBC（块生命周期/可靠性预算/FMEA/伦理审查/哈希链审计/
痛点挖掘），第 3 轮 LD-ROS-EMBC（deadline 折返），第 2 轮 ACMS-IG-EMBC
（分块验证/材料选型），第 1 轮 PR-EMBC（事件自动机/FTO）。

本轮新增两条主线：
1) 成功率场（成功率）：上下文/动作条件化的 p(s,a)、在线 Laplace 不确定性、
   温度校准、OOD 膨胀与保守下界 p_LB（替代第 4 轮静态 r_k）。
2) 约束随机最优控制（最优控制）：在时间/重试/硬安全-伦理动作掩码下，
   用后向动态规划（Bellman）求反馈策略与成功率证书 V(s)；V(s) 在
   对数域 -log V 下退化为第 4 轮的可靠性预算。
零第三方依赖：python scope_embc.py
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple


def sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def logit(p: float) -> float:
    p = min(1.0 - 1e-9, max(1e-9, p))
    return math.log(p / (1.0 - p))


# ==================== 0. 承袭基础结构 ====================


@dataclass
class Material:
    name: str
    risk: float
    energy: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.16, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.65, "excited": 1.1,
                "fatigued": 0.7}[self.label]


@dataclass
class Stage:
    """一个块级阶段（承袭分段结果，供最优控制规划使用）。"""
    name: str
    chunk_type: str
    base_rate: float          # 第 4 轮 r_k 先验（模型先验/静态基线）
    nominal_ticks: int        # speed=0.5 时的耗时（tick）
    difficulty: float         # 环境难度（训练分布内 0..1）
    materials: List[Material]

    @property
    def base_logit(self) -> float:
        return logit(self.base_rate)


# ==================== 1. 审计哈希链（承袭第 4 轮定义 12） ====================


class AuditLog:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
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


# ==================== 2. 成功率场：校准 + 不确定性 + OOD（定义 16） ====================


@dataclass
class Prediction:
    z_raw: float
    z_cal: float
    p_hat: float
    sigma: float
    ood: float
    ood_flag: bool
    p_lcb: float
    p_ucb: float


class CalibratedSuccessModel:
    """上下文/动作条件化成功率模型 p_theta(s,a)=sigmoid(phi^T theta / T)。

    - 在线 logistic SGD 更新 theta；
    - 对角 Fisher 近似给出 Laplace 预测方差 sigma^2 = sum phi_i^2/(I_i+1)；
    - 温度 T 在滚动缓冲上最小化 log-loss（Platt scaling）；
    - OOD 分数由训练特征均值/方差的标准ized 距离给出，超阈值时膨胀 sigma
      并把下界向先验方向收缩（Sim2Real/分布漂移的保守兜底）。
    """

    def __init__(self, dim: int = 6, lr: float = 0.12,
                 fisher_decay: float = 0.997, kappa: float = 1.28,
                 ood_threshold: float = 1.8, ood_gamma: float = 0.8,
                 buffer_size: int = 3000, temp_every: int = 500):
        self.w = [0.0] * dim
        self.w[-1] = 1.0                 # 初始即第 4 轮静态 r_k 先验
        self.fisher = [1.0] * dim
        self.fisher_decay = fisher_decay
        self.lr = lr
        self.kappa = kappa
        self.ood_threshold = ood_threshold
        self.ood_gamma = ood_gamma
        self.temp = 1.0
        self.buffer: List[Tuple[List[float], int]] = []
        self.buffer_size = buffer_size
        self.temp_every = temp_every
        self.n_updates = 0
        self.feat_mean: Optional[List[float]] = None
        self.feat_m2: Optional[List[float]] = None
        self.feat_n = 0

    @staticmethod
    def features(speed: float, margin: float, risk: float,
                 difficulty: float, base_logit: float) -> List[float]:
        return [1.0, speed, margin, risk, difficulty, base_logit]

    @staticmethod
    def _ood_vec(phi: List[float]) -> List[float]:
        # 去掉 bias 项，保留 speed/margin/risk/difficulty/base_logit
        return phi[1:]

    def _raw(self, phi: List[float]) -> float:
        return sum(w * x for w, x in zip(self.w, phi))

    def update(self, phi: List[float], y: int) -> None:
        raw = self._raw(phi)
        p = sigmoid(raw / self.temp)
        for i in range(len(self.w)):
            self.w[i] += self.lr * (y - p) * phi[i]
        for i in range(len(self.fisher)):
            self.fisher[i] = (self.fisher_decay * self.fisher[i]
                              + p * (1.0 - p) * phi[i] * phi[i])
        self.buffer.append((list(phi), int(y)))
        if len(self.buffer) > self.buffer_size:
            self.buffer.pop(0)
        self._update_ood_stats(phi)
        self.n_updates += 1
        if self.n_updates % self.temp_every == 0:
            self.fit_temperature()

    def _update_ood_stats(self, phi: List[float]) -> None:
        x = self._ood_vec(phi)
        if self.feat_mean is None:
            self.feat_mean = list(x)
            self.feat_m2 = [0.0] * len(x)
            self.feat_n = 1
            return
        self.feat_n += 1
        for i, v in enumerate(x):
            d = v - self.feat_mean[i]
            self.feat_mean[i] += d / self.feat_n
            d2 = v - self.feat_mean[i]
            self.feat_m2[i] += d * d2

    def _ood_score(self, phi: List[float]) -> float:
        if self.feat_mean is None or self.feat_n < 2:
            return 0.0
        x = self._ood_vec(phi)
        sq = 0.0
        for i, v in enumerate(x):
            var = self.feat_m2[i] / max(1, self.feat_n - 1)
            std = max(0.08, math.sqrt(max(var, 1e-8)))
            sq += ((v - self.feat_mean[i]) / std) ** 2
        return math.sqrt(sq / max(1, len(x)))

    def fit_temperature(self) -> float:
        if len(self.buffer) < 50:
            return self.temp
        best_t, best_loss = self.temp, float("inf")
        grid = [0.5 + 0.05 * i for i in range(41)]     # 0.50 .. 2.50
        for t in grid:
            loss = 0.0
            for phi, y in self.buffer:
                p = min(1.0 - 1e-7, max(1e-7, sigmoid(self._raw(phi) / t)))
                loss -= y * math.log(p) + (1 - y) * math.log(1 - p)
            if loss < best_loss:
                best_loss, best_t = loss, t
        self.temp = best_t
        return best_t

    def predict(self, phi: List[float], use_lcb: bool = True) -> Prediction:
        raw = self._raw(phi)
        z = raw / self.temp
        var = sum((phi[i] ** 2) / (self.fisher[i] + 1.0)
                  for i in range(len(phi)))
        sigma = math.sqrt(max(var, 1e-12)) / self.temp
        ood = self._ood_score(phi)
        flag = ood > self.ood_threshold
        excess = max(0.0, ood - self.ood_threshold)
        mult = 1.0 + 2.5 * excess if flag else 1.0
        shift = self.ood_gamma * excess
        p_hat = sigmoid(z)
        p_lcb = sigmoid(z - self.kappa * sigma * mult - shift)
        p_ucb = sigmoid(z + self.kappa * sigma * mult + shift)
        return Prediction(raw, z, p_hat, sigma, ood, flag, p_lcb, p_ucb)


# ==================== 3. 真值仿真模型（仅用于自检/校准评估） ====================


def margin_for(material: Material, affect: Affect) -> float:
    return min(0.95, 0.35 + affect.margin_boost
               + 0.08 * (1.0 - material.risk))


def true_success_prob(stage: Stage, speed: float, margin: float,
                      material: Material, difficulty: Optional[float] = None) -> float:
    """仿真真值：含 difficulty×speed 交互项（模型有意 misspecified），
    用于检验温度校准、LCB 覆盖与 OOD 保守性。"""
    d = stage.difficulty if difficulty is None else difficulty
    z = (stage.base_logit
         + 1.8 * (0.5 - speed)
         + 1.2 * (margin - 0.3)
         - 0.9 * material.risk
         - 0.7 * d
         + 0.9 * d * (speed - 0.5))
    return sigmoid(z)


# ==================== 4. 约束随机最优控制（Bellman DP，定义 17/19） ====================


@dataclass
class Action:
    stage_idx: int
    speed: float
    material: Material
    margin: float
    ticks: int
    eth_cost: float
    phi: List[float]
    info_gain: float = 0.0



def hard_mask(stage: Stage, speed: float, material: Material,
              ctx: Dict[str, Any]) -> List[str]:
    """承袭第 4 轮硬谓词：执行器层零容忍，DP 的可行动作集在求解前被裁剪。"""
    reasons: List[str] = []
    if not material.fto:
        reasons.append("FTO")
    contact = stage.chunk_type in {"grasp", "place", "handoff"}
    if ctx.get("human_near", False) and not ctx.get("consent_confirmed", False) and contact:
        reasons.append("E1_human_near_no_consent")
    if ctx.get("fragile", False) and speed > 0.6 + 1e-9:
        reasons.append("E2_fragile_high_speed")
    return reasons


def soft_eth_cost(stage: Stage, speed: float, ctx: Dict[str, Any]) -> float:
    cost = 0.0
    if stage.chunk_type == "approach" and ctx.get("camera_facing_person", False):
        cost += 0.3
    if stage.chunk_type in {"place", "handoff"} and ctx.get("valuable_nearby", False):
        cost += 0.3
    if stage.chunk_type in {"grasp", "place", "handoff"} and ctx.get("human_near", False):
        cost += 0.1 * speed
    return cost


class OptimalPlanner:
    """有限时域约束随机最优控制（离散时间 Bellman / 滚动时域）。

    V[k][t][r] = max_{a in A_feasible(k)} {
        p(s,a) * V[k+1][t-T_a][r]
      + (1-p(s,a)) * V[k][t-T_a-T_retry][r-1]
    }
    终端 V[K][t][r]=1；时间/重试耗尽、或故障无法恢复时 V=0（安全中止）。
    p 可取 p_LB（保守证书）或 p_hat（名义）；硬约束由 A_feasible 掩码保证。
    """

    def __init__(self, model: CalibratedSuccessModel, affect: Affect,
                 time_budget: int = 18, retry_budget: int = 2,
                 retry_overhead: int = 1, lam_eth: float = 0.0,
                 info_weight: float = 0.0, use_lcb: bool = True):
        self.model = model
        self.affect = affect
        self.T = time_budget
        self.R = retry_budget
        self.retry_overhead = retry_overhead
        self.lam_eth = lam_eth
        self.info_weight = info_weight
        self.use_lcb = use_lcb

    def feasible_actions(self, stage_idx: int, stage: Stage,
                         ctx: Dict[str, Any]) -> Tuple[List[Action], List[Dict[str, Any]]]:
        acts: List[Action] = []
        blocked: List[Dict[str, Any]] = []
        speeds = [s for s in (0.4, 0.5, 0.6, 0.7, 0.8)
                  if s <= self.affect.speed_cap + 1e-9]
        for m in stage.materials:
            for speed in speeds:
                reasons = hard_mask(stage, speed, m, ctx)
                if reasons:
                    if not m.fto or reasons:
                        blocked.append({"material": m.name, "speed": speed,
                                        "reasons": reasons})
                    continue
                margin = margin_for(m, self.affect)
                ticks = max(1, int(round(stage.nominal_ticks * 0.5 / speed)))
                phi = CalibratedSuccessModel.features(
                    speed, margin, m.risk, stage.difficulty, stage.base_logit)
                pred = self.model.predict(phi, use_lcb=self.use_lcb)
                info = sum((phi[i] ** 2) / (self.model.fisher[i] + 1.0)
                           for i in range(len(phi)))
                acts.append(Action(stage_idx, speed, m, margin, ticks,
                                   soft_eth_cost(stage, speed, ctx), phi,
                                   info_gain=info))
        return acts, blocked

    def solve(self, stages: List[Stage], ctx: Dict[str, Any]
              ) -> Tuple[List[List[List[float]]], List[List[List[Optional[Action]]]],
                         List[List[Action]], List[Dict[str, Any]]]:
        K, T, R = len(stages), self.T, self.R
        actions_by_stage: List[List[Action]] = []
        all_blocked: List[Dict[str, Any]] = []
        for k, st in enumerate(stages):
            acts, blocked = self.feasible_actions(k, st, ctx)
            actions_by_stage.append(acts)
            all_blocked.extend({**b, "stage": st.name} for b in blocked)
        V = [[[0.0] * (R + 1) for _ in range(T + 1)] for _ in range(K + 1)]
        policy: List[List[List[Optional[Action]]]] = [
            [[None] * (R + 1) for _ in range(T + 1)] for _ in range(K)]
        for t in range(T + 1):
            for r in range(R + 1):
                V[K][t][r] = 1.0
        for k in range(K - 1, -1, -1):
            stage = stages[k]
            for r in range(R + 1):
                for t in range(T + 1):
                    best_v, best_a = 0.0, None
                    for a in actions_by_stage[k]:
                        if a.ticks > t:
                            continue
                        p = self.model.predict(a.phi, use_lcb=self.use_lcb)
                        p_s = p.p_lcb if self.use_lcb else p.p_hat
                        succ = V[k + 1][t - a.ticks][r]
                        fail = 0.0
                        if r > 0 and t - a.ticks - self.retry_overhead >= 0:
                            fail = V[k][t - a.ticks - self.retry_overhead][r - 1]
                        val = p_s * succ + (1.0 - p_s) * fail - self.lam_eth * a.eth_cost
                        if self.info_weight > 0 and stage.chunk_type not in {"grasp", "place", "handoff"}:
                            val += self.info_weight * min(0.05, a.info_gain)
                        if val > best_v + 1e-12:
                            best_v, best_a = val, a
                    V[k][t][r] = best_v
                    policy[k][t][r] = best_a
        return V, policy, actions_by_stage, all_blocked


# ==================== 5. 第 4 轮静态预算基线（greedy, r_k 常数） ====================


def reliability_budget_greedy(stages: List[Stage], retry_budget: int,
                              retry_corr: float = 0.3) -> Dict[str, int]:
    """第 4 轮定义 9 的静态重试分配（对数域边际贪心）。"""
    alloc = {s.name: 1 for s in stages}

    def Rk(r: float, n: int) -> float:
        if r <= 0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    for _ in range(retry_budget):
        best, best_gain = None, -1.0
        for s in stages:
            n = alloc[s.name]
            b_now = -math.log(max(1e-9, Rk(s.base_rate, n)))
            b_next = -math.log(max(1e-9, Rk(s.base_rate, n + 1)))
            gain = b_now - b_next
            if gain > best_gain:
                best, best_gain = s, gain
        if best is not None:
            alloc[best.name] += 1
    return alloc


def greedy_static_success(stages: List[Stage], alloc: Dict[str, int],
                          affect: Affect, ctx: Dict[str, Any],
                          independent: bool = True) -> float:
    """评估第 4 轮静态分配在真值下的成功率（固定 speed=0.5、低风险 FTO 材料）。"""
    prod = 1.0
    for st in stages:
        mats = [m for m in st.materials if m.fto]
        mat = min(mats, key=lambda m: m.risk) if mats else st.materials[0]
        if hard_mask(st, 0.5, mat, ctx):
            return 0.0
        p = true_success_prob(st, 0.5, margin_for(mat, affect), mat)
        n = alloc[st.name]
        if independent:
            prod *= 1.0 - (1.0 - p) ** n
        else:
            n_eff = n / (1.0 + (n - 1) * 0.3)
            prod *= 1.0 - (1.0 - p) ** n_eff
    return prod


# ==================== 6. 演示与自检 ====================


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", 0.2, 0.4, True,
                                 {"grasp", "place", "handoff"}),
        "hard_gripper": Material("hard_gripper", 0.4, 0.6, True,
                                 {"grasp", "carry", "place"}),
        "magnetic_gripper": Material("magnetic_gripper", 0.3, 0.3, False,
                                     {"carry", "place", "handoff"}),
        "low_impedance": Material("low_impedance", 0.2, 0.3, True,
                                  {"grasp", "place", "handoff"}),
        "high_impedance": Material("high_impedance", 0.3, 0.5, True,
                                   {"carry"}),
        "wheel": Material("wheel", 0.1, 0.2, True, {"carry"}),
    }


def build_stages(mats: Dict[str, Material]) -> List[Stage]:
    return [
        Stage("approach", "approach", 0.92, 4, 0.25,
              [Material("leg", 0.3, 0.7, True, {"approach"})]),
        Stage("grasp", "grasp", 0.85, 3, 0.50,
              [mats["soft_gripper"], mats["low_impedance"]]),
        Stage("carry", "carry", 0.88, 3, 0.40,
              [mats["wheel"], mats["hard_gripper"]]),
        Stage("place", "place", 0.90, 3, 0.40,
              [mats["soft_gripper"], mats["low_impedance"]]),
        Stage("handoff", "handoff", 0.86, 2, 0.50,
              [mats["soft_gripper"], mats["low_impedance"]]),
    ]


def train_model(stages: List[Stage], affect: Affect, n_train: int = 2500,
                seed: int = 7) -> Tuple[CalibratedSuccessModel, List[Stage]]:
    rng = random.Random(seed)
    model = CalibratedSuccessModel()
    speeds = [0.35, 0.45, 0.55, 0.65, 0.75, 0.85]
    for _ in range(n_train):
        st = rng.choice(stages)
        mats = [m for m in st.materials if m.fto] or st.materials
        mat = rng.choice(mats)
        speed = rng.choice(speeds)
        margin = max(0.2, min(0.8, margin_for(mat, affect) + rng.gauss(0.0, 0.04)))
        difficulty = max(0.0, min(1.0, st.difficulty + rng.gauss(0.0, 0.08)))
        p = true_success_prob(st, speed, margin, mat, difficulty)
        y = 1 if rng.random() < p else 0
        phi = CalibratedSuccessModel.features(
            speed, margin, mat.risk, difficulty, st.base_logit)
        model.update(phi, y)
    model.fit_temperature()
    return model, stages


def ece_report(model: CalibratedSuccessModel, stages: List[Stage],
               affect: Affect, n_test: int = 2000, seed: int = 11,
               use_static: bool = False) -> Tuple[float, float]:
    """返回 (ECE, mean_pred)；静态对照用第 4 轮常数 r_k。"""
    rng = random.Random(seed)
    bins = [[] for _ in range(10)]
    preds, ys = [], []
    for _ in range(n_test):
        st = rng.choice(stages)
        mats = [m for m in st.materials if m.fto] or st.materials
        mat = rng.choice(mats)
        speed = rng.choice([0.35, 0.45, 0.55, 0.65, 0.75, 0.85])
        margin = max(0.2, min(0.8, margin_for(mat, affect) + rng.gauss(0.0, 0.04)))
        difficulty = max(0.0, min(1.0, st.difficulty + rng.gauss(0.0, 0.08)))
        p_true = true_success_prob(st, speed, margin, mat, difficulty)
        y = 1 if rng.random() < p_true else 0
        if use_static:
            p_pred = st.base_rate
        else:
            phi = CalibratedSuccessModel.features(
                speed, margin, mat.risk, difficulty, st.base_logit)
            p_pred = model.predict(phi).p_hat
        preds.append(p_pred)
        ys.append(y)
        b = min(9, int(p_pred * 10))
        bins[b].append((p_pred, y))
    ece = 0.0
    for b in range(10):
        if not bins[b]:
            continue
        mp = sum(p for p, _ in bins[b]) / len(bins[b])
        my = sum(y for _, y in bins[b]) / len(bins[b])
        ece += (len(bins[b]) / n_test) * abs(mp - my)
    return ece, sum(preds) / n_test


def coverage_report(model: CalibratedSuccessModel, stages: List[Stage],
                     affect: Affect, n_test: int = 2000, seed: int = 13
                     ) -> Dict[str, float]:
    rng = random.Random(seed)
    lcb_ok, interval_ok, gap = 0, 0, 0.0
    for _ in range(n_test):
        st = rng.choice(stages)
        mats = [m for m in st.materials if m.fto] or st.materials
        mat = rng.choice(mats)
        speed = rng.choice([0.35, 0.45, 0.55, 0.65, 0.75, 0.85])
        margin = max(0.2, min(0.8, margin_for(mat, affect) + rng.gauss(0.0, 0.04)))
        difficulty = max(0.0, min(1.0, st.difficulty + rng.gauss(0.0, 0.08)))
        p_true = true_success_prob(st, speed, margin, mat, difficulty)
        phi = CalibratedSuccessModel.features(
            speed, margin, mat.risk, difficulty, st.base_logit)
        pr = model.predict(phi)
        lcb_ok += int(pr.p_lcb <= p_true + 1e-9)
        interval_ok += int(pr.p_lcb <= p_true + 1e-9 <= pr.p_ucb + 1e-9)
        gap += p_true - pr.p_lcb
    return {"lcb_coverage": lcb_ok / n_test,
            "interval_coverage": interval_ok / n_test,
            "mean_lcb_gap": gap / n_test}


def shifted_metrics(model: CalibratedSuccessModel, stages: List[Stage],
                    affect: Affect, difficulty_value: float = 0.9,
                    n_test: int = 1200, seed: int = 17) -> Dict[str, float]:
    rng = random.Random(seed)
    ood_scores, flagged, gaps_hat, gaps_lcb = [], 0, 0.0, 0.0
    for _ in range(n_test):
        st = rng.choice(stages)
        mats = [m for m in st.materials if m.fto] or st.materials
        mat = rng.choice(mats)
        speed = rng.choice([0.35, 0.45, 0.55, 0.65, 0.75, 0.85])
        margin = max(0.2, min(0.8, margin_for(mat, affect) + rng.gauss(0.0, 0.04)))
        d = difficulty_value
        p_true = true_success_prob(st, speed, margin, mat, d)
        phi = CalibratedSuccessModel.features(
            speed, margin, mat.risk, d, st.base_logit)
        pr = model.predict(phi)
        ood_scores.append(pr.ood)
        flagged += int(pr.ood_flag)
        gaps_hat += pr.p_hat - p_true
        gaps_lcb += p_true - pr.p_lcb
    return {"mean_ood": sum(ood_scores) / n_test,
            "flag_rate": flagged / n_test,
            "overestimation_hat": gaps_hat / n_test,
            "lcb_safety_gap": gaps_lcb / n_test}


def expected_true_dp(stages: List[Stage], affect: Affect, ctx: Dict[str, Any],
                     T: int, R: int, difficulty_override: Optional[float] = None,
                     retry_overhead: int = 1) -> float:
    """用真值概率跑同构 DP，作为 oracle 上界/真实期望成功率。"""
    speeds = [s for s in (0.4, 0.5, 0.6, 0.7, 0.8) if s <= affect.speed_cap + 1e-9]
    K = len(stages)
    V = [[[0.0] * (R + 1) for _ in range(T + 1)] for _ in range(K + 1)]
    for t in range(T + 1):
        for r in range(R + 1):
            V[K][t][r] = 1.0
    for k in range(K - 1, -1, -1):
        st = stages[k]
        acts = []
        for m in st.materials:
            for speed in speeds:
                if hard_mask(st, speed, m, ctx):
                    continue
                ticks = max(1, int(round(st.nominal_ticks * 0.5 / speed)))
                p = true_success_prob(st, speed, margin_for(m, affect), m,
                                      difficulty_override)
                acts.append((ticks, p))
        for r in range(R + 1):
            for t in range(T + 1):
                best = 0.0
                for ticks, p in acts:
                    if ticks > t:
                        continue
                    succ = V[k + 1][t - ticks][r]
                    fail = 0.0
                    if r > 0 and t - ticks - retry_overhead >= 0:
                        fail = V[k][t - ticks - retry_overhead][r - 1]
                    best = max(best, p * succ + (1 - p) * fail)
                V[k][t][r] = best
    return V[0][T][R]


def demo() -> None:
    rng = random.Random(42)
    mats = build_materials()
    stages = build_stages(mats)
    affect = Affect("anxious", 0.7)
    ctx = {"human_near": False, "consent_confirmed": False,
           "fragile": True, "camera_facing_person": False,
           "valuable_nearby": False}
    print("=" * 74)
    print("[Demo 1] 成功率场校准：第 4 轮静态 r_k vs 在线条件化模型（定义 16）")
    model, stages = train_model(stages, affect, n_train=2500, seed=7)
    ece_static, mean_static = ece_report(model, stages, affect, 2000, 11, True)
    temp_opt = model.temp
    model.temp = 1.0
    ece_raw, mean_raw = ece_report(model, stages, affect, 2000, 11, False)
    model.temp = temp_opt
    ece_model, mean_model = ece_report(model, stages, affect, 2000, 11, False)
    cov = coverage_report(model, stages, affect, 2000, 13)
    print(f"  静态 r_k：ECE={ece_static:.4f}, 平均预测={mean_static:.3f}")
    print(f"  未温度校准 (T=1.00)：ECE={ece_raw:.4f}, 平均预测={mean_raw:.3f}")
    print(f"  SCOPE 模型（温度 T={model.temp:.2f}）：ECE={ece_model:.4f}, "
          f"平均预测={mean_model:.3f}")
    print(f"  LCB 覆盖 P(p_LB<=p_true)={cov['lcb_coverage']:.3f}，"
          f"区间覆盖={cov['interval_coverage']:.3f}，LCB 保守间隙={cov['mean_lcb_gap']:.3f}")

    print()
    print("=" * 74)
    print("[Demo 2] 约束最优控制：Bellman DP vs 第 4 轮静态重试分配（定义 17）")
    T_budget, R_budget = 20, 3
    planner = OptimalPlanner(model, affect, time_budget=T_budget,
                             retry_budget=R_budget, use_lcb=True)
    V_lcb, policy_lcb, acts, blocked = planner.solve(stages, ctx)
    planner_hat = OptimalPlanner(model, affect, time_budget=T_budget,
                                 retry_budget=R_budget, use_lcb=False)
    V_hat, _, _, _ = planner_hat.solve(stages, ctx)
    V_oracle = expected_true_dp(stages, affect, ctx, T_budget, R_budget)
    alloc = reliability_budget_greedy(stages, retry_budget=R_budget)
    p_static = greedy_static_success(stages, alloc, affect, ctx, independent=True)
    print(f"  动作空间：每 stage 高速/材料组合经硬掩码后共 "
          f"{[len(a) for a in acts]} 个可行动作；被阻断动作记录 {len(blocked)} 条")
    print(f"  静态重试分配（第 4 轮）：{alloc} → 真值成功率={p_static:.4f}")
    print(f"  SCOPE DP (p_LB)  V(0,T,R)={V_lcb[0][T_budget][R_budget]:.4f}")
    print(f"  SCOPE DP (p_hat) V(0,T,R)={V_hat[0][T_budget][R_budget]:.4f}")
    print(f"  Oracle DP  真值  V(0,T,R)={V_oracle:.4f}")
    print(f"  DP(p_LB) >= 静态: {V_lcb[0][T_budget][R_budget] >= p_static}；"
          f"DP(p_LB) <= Oracle: {V_lcb[0][T_budget][R_budget] <= V_oracle + 1e-9}")

    # 打印首 stage 最优策略
    a0 = policy_lcb[0][T_budget][R_budget]
    if a0 is not None:
        pr0 = model.predict(a0.phi, use_lcb=True)
        print(f"  首块最优动作：speed={a0.speed:.1f}, material={a0.material.name}, "
              f"ticks={a0.ticks}, p_LB={pr0.p_lcb:.3f}, p_hat={pr0.p_hat:.3f}")

    print()
    print("=" * 74)
    print("[Demo 3] 分布漂移（Sim2Real 难度跳变）：OOD 保守下界（定义 16）")
    shifted = shifted_metrics(model, stages, affect, difficulty_value=0.9)
    normal = shifted_metrics(model, stages, affect, difficulty_value=0.45)
    shifted_stages = [Stage(st.name, st.chunk_type, st.base_rate,
                            st.nominal_ticks, 0.9, st.materials)
                      for st in stages]
    print(f"  分布内(d≈0.45): OOD={normal['mean_ood']:.2f}, "
          f"flag率={normal['flag_rate']:.2f}, "
          f"p_hat 高估={normal['overestimation_hat']:+.3f}, "
          f"p_LB 安全余量={normal['lcb_safety_gap']:+.3f}")
    print(f"  漂移(d=0.90):  OOD={shifted['mean_ood']:.2f}, "
          f"flag率={shifted['flag_rate']:.2f}, "
          f"p_hat 高估={shifted['overestimation_hat']:+.3f}, "
          f"p_LB 安全余量={shifted['lcb_safety_gap']:+.3f}")
    V_hat_shift, _, _, _ = planner_hat.solve(shifted_stages, ctx)
    V_lcb_shift, _, _, _ = planner.solve(shifted_stages, ctx)
    V_oracle_shift = expected_true_dp(stages, affect, ctx, T_budget, R_budget,
                                      difficulty_override=0.9)
    print(f"  漂移场景 DP：p_hat 预测={V_hat_shift[0][T_budget][R_budget]:.4f} "
          f"vs 真值 oracle={V_oracle_shift:.4f}；"
          f"p_LB DP={V_lcb_shift[0][T_budget][R_budget]:.4f}（保守下界）")

    print()
    print("=" * 74)
    print("[Demo 4] 硬伦理掩码 + 哈希链审计（承袭第 4 轮定义 11/12）")
    fragile_ctx = {"human_near": True, "consent_confirmed": False,
                   "fragile": True, "camera_facing_person": False,
                   "valuable_nearby": False}
    planner_calm = OptimalPlanner(model, Affect("calm", 0.8),
                                  time_budget=T_budget, retry_budget=R_budget,
                                  use_lcb=True)
    _, _, acts_f, blocked_f = planner_calm.solve(stages, fragile_ctx)
    reasons = sorted({r for b in blocked_f for r in b["reasons"]})
    print(f"  人体近旁未同意 + 易碎（calm 速度上限）：可行动作={[len(a) for a in acts_f]}；"
          f"阻断原因={reasons}；阻断记录={len(blocked_f)} 条")
    audit = AuditLog()
    t, r, k = T_budget, R_budget, 0
    ok = True
    trace = []
    while k < len(stages) and ok:
        act = policy_lcb[k][t][r]
        if act is None:
            ok = False
            break
        pr = model.predict(act.phi, use_lcb=True)
        audit.append("dp_decision", {
            "stage": stages[k].name, "speed": act.speed,
            "material": act.material.name, "p_hat": round(pr.p_hat, 4),
            "p_lcb": round(pr.p_lcb, 4), "ticks": act.ticks})
        p_true = true_success_prob(stages[k], act.speed, act.margin,
                                   act.material)
        y = 1 if rng.random() < p_true else 0
        t -= act.ticks
        trace.append((stages[k].name, y, act.material.name, act.speed))
        if y:
            k += 1
        elif r > 0 and t - 1 >= 0:
            r -= 1
            t -= 1
        else:
            ok = False
    audit.append("episode_result", {"success": bool(k == len(stages)),
                                     "stage_reached": k})
    print(f"  抽签轨迹={trace}")
    print(f"  回合成功={k == len(stages)}；审计条数={len(audit.records)}；"
          f"verify={audit.verify()}")
    audit.tamper_last("success", not (k == len(stages)))
    print(f"  篡改末条后 verify={audit.verify()}")

    print()
    print("=" * 74)
    print("[Demo 5] 对数域连接：-log V 与第 4 轮预算 B=-log R_target（引理 13）")
    target = 0.85
    B = -math.log(target)
    print(f"  R_target={target} → B={B:.4f}")
    print(f"  V_lcb={V_lcb[0][T_budget][R_budget]:.4f} → "
          f"-log V_lcb={-math.log(max(1e-12, V_lcb[0][T_budget][R_budget])):.4f}")
    print(f"  -log V_lcb <= B ? "
          f"{-math.log(max(1e-12, V_lcb[0][T_budget][R_budget])) <= B}")
    print(f"  静态分配真值成功={p_static:.4f} ≥ R_target ? {p_static >= target}")
    print("=" * 74)


if __name__ == "__main__":
    demo()
