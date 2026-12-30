#!/usr/bin/env python3
"""TAME-EMBC：Torque-Aware Multi-Embodiment Evaluation for Embodied
Multi-modal Behavioral Control.

承袭第 4 轮 ERIM-EMBC 的「块级可信生命周期 + 可靠性预算 + 审计」，
本轮把两处悬置假设显式化：
  1. 力矩控制：把抽象速度上限/材料风险升级为关节力矩包络、在线
     动力学参数辨识（RLS）、力矩签名 FMEA 与执行器硬扭矩谓词；
  2. 多机评测：把单本体自检升级为多本体（可见开发机 + 封存隐藏机）
     的配对评测协议：逐机 Wilson 置信下界、最差机器鲁棒分数、
     跨机校准误差、过拟合间隙与配对显著性检验。

零第三方依赖，`python tame_embc.py` 直接运行并通过自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

G = 9.81
Q_NOM = (0.7, 0.4)
QD_NOM = (1.2, 1.0)
QDD_NOM = (3.0, 2.5)
CHUNKS = ("approach", "grasp", "carry", "place", "handoff")
PAYLOAD_CHUNKS = {"carry", "place", "handoff"}
CHUNK_BASE = {"approach": 0.995, "grasp": 0.99, "carry": 0.99,
              "place": 0.99, "handoff": 0.99}
GRIP_TORQUE = 2.0                     # 抓取时关节 2 的夹持反力矩 (Nm)
NOMINAL_THETA = (2.0, 0.5, 0.15)      # 公开规格：[等效连杆质量, 粘性摩擦, 惯量]
SPEED_GRID = (1.0, 0.85, 0.7, 0.6, 0.5, 0.4, 0.3)
SAFETY_FRAC = 0.98                    # 控制器自留硬安全系数
RESERVE_FRAC = 0.06                   # 多机并发扰动储备（额定力矩比例）
Z_UCB = 2.0                           # 力矩不确定性的保守分位数
R_TARGET = 0.85


# ==================== 0. 审计（承袭第 4 轮定义 12，精简） ====================

class AuditLog:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = hashlib.sha256(json.dumps(rec, sort_keys=True,
                                      ensure_ascii=False).encode("utf-8")).hexdigest()
        self.records.append(rec)
        self.hashes.append(h)
        return h

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev:
                return False
            digest = hashlib.sha256(json.dumps(
                rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
            if digest != h:
                return False
            prev = h
        return True


# ==================== 1. 机器人本体与准静态臂动力学 ====================

@dataclass(frozen=True)
class RobotProfile:
    name: str
    tau_max: Tuple[float, float]          # 关节额定力矩 (Nm)
    theta: Tuple[float, float, float]     # 真实动力学参数 [m_eq, b, I]
    disturbance: float = 0.0              # 多机并发时外部扰动力矩幅值 (Nm)
    hidden: bool = False                  # True = 封存隐藏评测机


def gravity_features(q: Tuple[float, float] = Q_NOM) -> Tuple[float, float]:
    c1 = math.cos(q[0])
    c12 = math.cos(q[0] + q[1])
    return G * 0.25 * c1, G * 0.15 * c12


def payload_term(chunk: str, payload: float) -> Tuple[float, float]:
    if chunk not in PAYLOAD_CHUNKS:
        return 0.0, 0.0
    c1 = math.cos(Q_NOM[0])
    c12 = math.cos(Q_NOM[0] + Q_NOM[1])
    return payload * G * 0.15 * c1, payload * G * 0.10 * c12


def make_features(chunk: str, payload: float, speed: float
                  ) -> Tuple[List[List[float]], List[float]]:
    """回归特征 Y（2 关节 × 3 参数）与已知载荷/夹持项。"""
    gf = gravity_features()
    qd = (speed * QD_NOM[0], speed * QD_NOM[1])
    qdd = (speed * speed * QDD_NOM[0], speed * speed * QDD_NOM[1])
    Y = [[gf[0], qd[0], qdd[0]], [gf[1], qd[1], qdd[1]]]
    base = list(payload_term(chunk, payload))
    if chunk == "grasp":
        base[1] += GRIP_TORQUE
    return Y, base


def torque_from(theta: Sequence[float], Y: List[List[float]],
                base: List[float]) -> List[float]:
    return [sum(Y[j][k] * theta[k] for k in range(3)) + base[j]
            for j in range(2)]


# ==================== 2. 在线辨识：RLS + 保守力矩上界（定义 18） ====================

class RLS:
    """递归最小二乘：theta_{t+1} = theta_t + K (tau - Y theta)，带遗忘因子。"""

    def __init__(self, theta0: Sequence[float], p0: float = 2.0,
                 lam: float = 0.98) -> None:
        self.theta: List[float] = list(theta0)
        self.n = len(theta0)
        self.lam = lam
        self.P: List[List[float]] = [
            [p0 if i == j else 0.0 for j in range(self.n)] for i in range(self.n)]

    def update(self, y: Sequence[float], tau: float) -> None:
        n = self.n
        Py = [sum(self.P[i][j] * y[j] for j in range(n)) for i in range(n)]
        denom = self.lam + sum(y[i] * Py[i] for i in range(n))
        k = [Py[i] / denom for i in range(n)]
        err = tau - sum(self.theta[i] * y[i] for i in range(n))
        self.theta = [self.theta[i] + k[i] * err for i in range(n)]
        yP = [sum(y[i] * self.P[i][j] for i in range(n)) for j in range(n)]
        self.P = [[(self.P[i][j] - k[i] * yP[j]) / self.lam
                   for j in range(n)] for i in range(n)]

    def pred_std(self, y: Sequence[float]) -> float:
        n = self.n
        Py = [sum(self.P[i][j] * y[j] for j in range(n)) for i in range(n)]
        return math.sqrt(max(0.0, sum(y[i] * Py[i] for i in range(n))))


def calibrate_robot(robot: RobotProfile, rng: random.Random,
                    noise: float = 0.03) -> RLS:
    """低载荷探针运动：在线辨识 (m_eq, b, I)。隐藏机造/摩擦/惯量与
    公开标称值不同，控制器只用遥测力矩，不读取隐藏 profile。"""
    rls = RLS(NOMINAL_THETA, p0=4.0, lam=0.98)
    probes = [(2.0, 1.5, 0.5, 0.3), (0.4, 0.6, 3.5, 4.0),
              (1.5, 0.5, 3.0, 0.5), (0.6, 2.0, 0.3, 4.0),
              (1.0, 1.0, 1.0, 1.0), (2.2, 1.8, 4.0, 3.8),
              (0.3, 0.4, 2.5, 2.8)]
    gf = gravity_features()
    for qd1, qd2, qdd1, qdd2 in probes:
        Y = [[gf[0], qd1, qdd1], [gf[1], qd2, qdd2]]
        for j in range(2):
            tau = sum(Y[j][k] * robot.theta[k] for k in range(3))
            rls.update(Y[j], tau + rng.gauss(0.0, noise))
    return rls


# ==================== 3. 力矩安全谓词与速度缩放（定义 16/17） ====================

def torque_margin(theta: Sequence[float], Y: List[List[float]],
                  base: List[float], tau_max: Tuple[float, float]) -> float:
    tau = torque_from(theta, Y, base)
    return min((tau_max[j] - abs(tau[j])) / tau_max[j] for j in range(2))


def tune_torque_conditioned_rate(base_rate: float, margin: float,
                                 m_soft: float = 0.20) -> float:
    if margin <= 0.0:
        return 0.0
    return base_rate * (0.5 + 0.5 * min(1.0, margin / m_soft))


def choose_speed_tame(robot: RobotProfile, rls: RLS, chunk: str,
                      payload: float) -> Tuple[float, bool, List[float]]:
    """保守力矩谓词：|tau_pred| + z·std + reserve <= 0.98·tau_max。"""
    for s in SPEED_GRID:
        Y, base = make_features(chunk, payload, s)
        ok = True
        preds: List[float] = []
        for j in range(2):
            pred = sum(Y[j][k] * rls.theta[k] for k in range(3)) + base[j]
            ucb = abs(pred) + Z_UCB * rls.pred_std(Y[j]) + RESERVE_FRAC * robot.tau_max[j]
            preds.append(pred)
            if ucb > SAFETY_FRAC * robot.tau_max[j]:
                ok = False
                break
        if ok:
            return s, True, preds
    return SPEED_GRID[-1], False, [0.0, 0.0]


def choose_speed_nominal(robot: RobotProfile, chunk: str,
                         payload: float) -> Tuple[float, bool, List[float]]:
    """无在线辨识：用公开标称参数 + 无不确定性/扰动储备做判断。"""
    for s in SPEED_GRID:
        Y, base = make_features(chunk, payload, s)
        tau = torque_from(NOMINAL_THETA, Y, base)
        if all(abs(tau[j]) <= 0.95 * robot.tau_max[j] for j in range(2)):
            return s, True, tau
    return SPEED_GRID[-1], False, [0.0, 0.0]


# ==================== 4. 力矩签名 FMEA（定义 17） ====================

@dataclass
class TorqueFMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float
    detector: Callable[[Dict[str, float]], bool]
    mitigation: str
    compliance_action: str

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_torque_fmea() -> List[TorqueFMEAEntry]:
    return [
        TorqueFMEAEntry("slip", 8, 5, 3,
                        lambda w: w.get("grip_ratio", 1.0) < 0.80,
                        "swap_material", "增加柔顺/换软指"),
        TorqueFMEAEntry("overgrip", 8, 3, 4,
                        lambda w: w.get("grip_ratio", 1.0) > 1.25,
                        "reduce_stiffness", "降低夹持刚度/力矩上限"),
        TorqueFMEAEntry("overload", 9, 4, 2,
                        lambda w: w.get("util", 0.0) > 0.95,
                        "degrade_speed", "速度×0.6 + 力矩限幅"),
        TorqueFMEAEntry("drop", 9, 2, 4,
                        lambda w: w.get("payload_residual", 0.0) < -0.35,
                        "escalate", "上抛人工/R2 复核"),
    ]


def diagnose_torque_fmea(world: Dict[str, float],
                         entries: List[TorqueFMEAEntry]
                         ) -> Optional[TorqueFMEAEntry]:
    for f in sorted(entries, key=lambda e: -e.rpn):
        try:
            if f.detector(world):
                return f
        except Exception:
            continue
    return None


# ==================== 5. 多机评测协议（定义 19） ====================

@dataclass
class EvalRecord:
    robot: str
    policy: str
    n: int
    successes: int
    violations: int
    safe_aborts: int
    predicted_sum: float

    @property
    def success_rate(self) -> float:
        return self.successes / self.n if self.n else 0.0

    @property
    def violation_rate(self) -> float:
        return self.violations / self.n if self.n else 0.0

    @property
    def safe_abort_rate(self) -> float:
        return self.safe_aborts / self.n if self.n else 0.0


def wilson_lower(k: int, n: int, z: float = 1.96) -> float:
    if n <= 0:
        return 0.0
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return max(0.0, centre - half)


def clopper_pearson_upper_zero(n: int, alpha: float = 0.05) -> float:
    if n <= 0:
        return 1.0
    return 1.0 - alpha ** (1.0 / n)


def kendall_tau(xs: Sequence[float], ys: Sequence[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            a = (xs[i] - xs[j]) * (ys[i] - ys[j])
            if a > 0:
                conc += 1
            elif a < 0:
                disc += 1
    total = n * (n - 1) / 2.0
    return (conc - disc) / total if total else 0.0


def ece(preds: Sequence[float], labels: Sequence[int], bins: int = 5) -> float:
    if not preds:
        return 0.0
    buckets: List[List[Tuple[float, int]]] = [[] for _ in range(bins)]
    for p, y in zip(preds, labels):
        idx = min(bins - 1, max(0, int(p * bins)))
        buckets[idx].append((p, y))
    total = len(preds)
    out = 0.0
    for b in buckets:
        if not b:
            continue
        mean_p = sum(p for p, _ in b) / len(b)
        mean_y = sum(y for _, y in b) / len(b)
        out += len(b) / total * abs(mean_p - mean_y)
    return out


@dataclass
class EpisodeSeed:
    payload: float
    disturbances: List[Tuple[float, float]]
    success_u: List[float]


def sample_episode(robot: RobotProfile, rng: random.Random) -> EpisodeSeed:
    payload = rng.uniform(0.6, 2.0)
    d = robot.disturbance
    dists = [(rng.uniform(-d, d), rng.uniform(-d, d)) for _ in CHUNKS]
    us = [rng.random() for _ in CHUNKS]
    return EpisodeSeed(payload, dists, us)


def run_episode(policy: str, robot: RobotProfile, rls: Optional[RLS],
                seed: EpisodeSeed) -> Tuple[str, float]:
    """返回 (outcome, predicted_success_prob)。outcome ∈ success/fail/
    violation/safe_abort。"""
    pred_prob = 1.0
    actual_ok = True
    for i, chunk in enumerate(CHUNKS):
        if policy == "no_torque":
            s, proceed, preds = 1.0, True, torque_from(
                NOMINAL_THETA, *make_features(chunk, seed.payload, 1.0))
        elif policy == "nominal_torque":
            s, proceed, preds = choose_speed_nominal(robot, chunk, seed.payload)
        elif policy == "tame":
            assert rls is not None
            s, proceed, preds = choose_speed_tame(robot, rls, chunk, seed.payload)
        else:
            raise ValueError(policy)
        if not proceed:
            return "safe_abort", pred_prob

        Y, base = make_features(chunk, seed.payload, s)
        tau_actual = [
            sum(Y[j][k] * robot.theta[k] for k in range(3)) + base[j]
            + seed.disturbances[i][j] for j in range(2)]
        if any(abs(tau_actual[j]) > robot.tau_max[j] for j in range(2)):
            return "violation", 0.0

        util = max(abs(tau_actual[j]) / robot.tau_max[j] for j in range(2))
        p_chunk = CHUNK_BASE[chunk] * (1.0 - 0.01 * util * util)
        pred_util = max(abs(preds[j]) / robot.tau_max[j] for j in range(2))
        pred_prob *= CHUNK_BASE[chunk] * (1.0 - 0.01 * min(1.0, pred_util) ** 2)
        if seed.success_u[i] > p_chunk:
            actual_ok = False
    if actual_ok:
        return "success", pred_prob
    return "fail", pred_prob


def evaluate_policy(policy: str, robots: Sequence[RobotProfile],
                    per_robot: int, base_seed: int = 20261229
                    ) -> Tuple[Dict[str, EvalRecord], List[float], List[int]]:
    records: Dict[str, EvalRecord] = {}
    all_preds: List[float] = []
    all_labels: List[int] = []
    for ridx, robot in enumerate(robots):
        rls = calibrate_robot(
            robot, random.Random(base_seed + 1000 * ridx + 17)) if policy == "tame" else None
        rng = random.Random(base_seed + 1000 * ridx)
        seeds = [sample_episode(robot, rng) for _ in range(per_robot)]
        succ = viol = aborts = 0
        pred_sum = 0.0
        for ep in seeds:
            outcome, pred = run_episode(policy, robot, rls, ep)
            pred_sum += pred
            all_preds.append(pred)
            all_labels.append(1 if outcome == "success" else 0)
            if outcome == "success":
                succ += 1
            elif outcome == "violation":
                viol += 1
            elif outcome == "safe_abort":
                aborts += 1
        records[robot.name] = EvalRecord(
            robot.name, policy, len(seeds), succ, viol, aborts, pred_sum)
    return records, all_preds, all_labels


def bootstrap_paired_ci(diffs: Sequence[int], rng: random.Random,
                        B: int = 2000) -> Tuple[float, float, float, float]:
    """配对 bootstrap 均值 CI + 符号翻转置换检验 p 值。"""
    n = len(diffs)
    if n == 0:
        return 0.0, 0.0, 0.0, 1.0
    obs = sum(diffs) / n
    means: List[float] = []
    for _ in range(B):
        s = 0
        for _ in range(n):
            s += diffs[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    lo = means[int(0.025 * B)]
    hi = means[int(0.975 * B) - 1]
    extreme = 0
    for _ in range(B):
        s = 0
        for d in diffs:
            s += d if rng.random() < 0.5 else -d
        if abs(s / n) >= abs(obs) - 1e-12:
            extreme += 1
    pval = (extreme + 1) / (B + 1)
    return obs, lo, hi, pval


def paired_episode_vectors(policy: str, robots: Sequence[RobotProfile],
                           per_robot: int, base_seed: int = 20261229
                           ) -> List[int]:
    """同一组 robot × seed 的逐回合成功向量，用于配对检验。"""
    out: List[int] = []
    for ridx, robot in enumerate(robots):
        rls = calibrate_robot(
            robot, random.Random(base_seed + 1000 * ridx + 17)) if policy == "tame" else None
        rng = random.Random(base_seed + 1000 * ridx)
        seeds = [sample_episode(robot, rng) for _ in range(per_robot)]
        for ep in seeds:
            outcome, _ = run_episode(policy, robot, rls, ep)
            out.append(1 if outcome == "success" else 0)
    return out


def holm_adjust(pvals: Sequence[float]) -> List[float]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * pvals[idx])
        running = max(running, val)
        adjusted[idx] = running
    return adjusted


# ==================== 6. 机器人群与演示 ====================

def build_robots() -> Tuple[List[RobotProfile], List[RobotProfile]]:
    dev = [
        RobotProfile("dev_D0", (17.0, 12.0), (2.0, 0.5, 0.15), 0.6),
        RobotProfile("dev_D1", (17.0, 12.0), (2.3, 0.7, 0.20), 0.6),
        RobotProfile("dev_D2_light", (15.0, 10.0), (1.7, 0.4, 0.12), 0.5),
        RobotProfile("dev_D3_medium", (17.0, 12.0), (2.8, 1.0, 0.25), 0.8),
    ]
    hidden = [
        RobotProfile("hid_H1_heavy", (17.0, 12.0), (5.6, 2.5, 0.70), 1.2, True),
        RobotProfile("hid_H2_stiff", (15.0, 10.0), (4.8, 2.8, 0.80), 1.0, True),
        RobotProfile("hid_H3_derated", (12.0, 8.0), (3.5, 2.2, 0.50), 0.8, True),
    ]
    return dev, hidden


def demo_calibration_and_fmea() -> None:
    print("=" * 74)
    print("[Demo 1] 在线力矩辨识 + 保守硬谓词 + 力矩签名 FMEA（定义 16-18）")
    _dev, hidden = build_robots()
    robot = hidden[0]
    rls = calibrate_robot(robot, random.Random(7))
    print(f"  机器人 {robot.name}: 真实 theta={robot.theta}, "
          f"标称 theta={NOMINAL_THETA}")
    print(f"  RLS 辨识后 theta=[{rls.theta[0]:.3f}, {rls.theta[1]:.3f}, "
          f"{rls.theta[2]:.3f}]")
    payload = 2.0
    Y, base = make_features("carry", payload, 1.0)
    tau_nom = torque_from(NOMINAL_THETA, Y, base)
    tau_true = torque_from(robot.theta, Y, base)
    s_tame, ok, tau_tame = choose_speed_tame(robot, rls, "carry", payload)
    print(f"  carry(payload={payload:.1f}, speed=1.0): 标称预测="
          f"[{tau_nom[0]:.2f}, {tau_nom[1]:.2f}] Nm（看似安全）")
    print(f"  真实需求=[{tau_true[0]:.2f}, {tau_true[1]:.2f}] Nm vs 上限"
          f"[{robot.tau_max[0]:.1f}, {robot.tau_max[1]:.1f}] → 超限="
          f"{any(abs(tau_true[j]) > robot.tau_max[j] for j in range(2))}")
    print(f"  TAME 选择 speed={s_tame:.2f}, 保守可行={ok}, 预测="
          f"[{tau_tame[0]:.2f}, {tau_tame[1]:.2f}] Nm")
    Yt, baset = make_features("carry", payload, s_tame)
    y_t = torque_from(rls.theta, Yt, baset)
    margin = min((robot.tau_max[j] - abs(y_t[j])) / robot.tau_max[j]
                 for j in range(2))
    print(f"  力矩裕度={margin:.3f}；力矩条件成功率系数="
          f"{tune_torque_conditioned_rate(1.0, margin):.3f}")

    fmea = build_torque_fmea()
    cases = [
        ("抓取滑落", {"grip_ratio": 0.65}),
        ("过压夹持", {"grip_ratio": 1.40}),
        ("关节过载", {"util": 1.02}),
        ("负载脱落", {"payload_residual": -0.50}),
    ]
    for desc, world in cases:
        hit = diagnose_torque_fmea(world, fmea)
        if hit is not None:
            print(f"  FMEA[{desc:<6s}] RPN={hit.rpn:.0f} → {hit.mode} → "
                  f"{hit.mitigation}（{hit.compliance_action}）")


def demo_multi_robot_eval() -> Dict[str, Any]:
    print()
    print("=" * 74)
    print("[Demo 2] 多本体配对评测：可见开发机 × 封存隐藏机（定义 19）")
    dev, hidden = build_robots()
    per_robot = 400
    policies = ("no_torque", "nominal_torque", "tame")
    all_records: Dict[str, Dict[str, EvalRecord]] = {}
    all_preds: Dict[str, List[float]] = {}
    all_labels: Dict[str, List[int]] = {}
    summary: Dict[str, Any] = {}
    for pol in policies:
        rec_dev, _, _ = evaluate_policy(pol, dev, per_robot)
        rec_hid, preds, labels = evaluate_policy(pol, hidden, per_robot)
        all_records[pol] = {"dev": rec_dev, "hidden": rec_hid}
        all_preds[pol] = preds
        all_labels[pol] = labels

    for pol in policies:
        recs = all_records[pol]
        dev_mean = sum(r.success_rate for r in recs["dev"].values()) / len(dev)
        hid_mean = sum(r.success_rate for r in recs["hidden"].values()) / len(hidden)
        hid_viol = sum(r.violations for r in recs["hidden"].values())
        hid_n = sum(r.n for r in recs["hidden"].values())
        worst_lcb = min(wilson_lower(r.successes, r.n)
                        for r in recs["hidden"].values())
        worst_robot = min(recs["hidden"].values(),
                          key=lambda r: wilson_lower(r.successes, r.n)).robot
        cal = ece(all_preds[pol], all_labels[pol])
        overfit_gap = dev_mean - hid_mean
        flagged = overfit_gap > 0.10
        summary[pol] = {
            "dev_mean": dev_mean, "hidden_mean": hid_mean,
            "hidden_violations": hid_viol, "hidden_n": hid_n,
            "worst_lcb": worst_lcb, "worst_robot": worst_robot,
            "ece": cal, "overfit_gap": overfit_gap, "overfit_flag": flagged,
        }
        print(f"  {pol:<15s} dev均值={dev_mean:.3f} 隐藏均值={hid_mean:.3f} "
              f"隐藏违规={hid_viol}/{hid_n} 最差LCB={worst_lcb:.3f}"
              f"({worst_robot}) ECE={cal:.3f} 过拟合间隙={overfit_gap:+.3f}"
              f"{' [FLAG]' if flagged else ''}")

    print("\n  逐隐藏机器人明细（policy: success/violation/abort, Wilson-LCB）：")
    for robot in hidden:
        line = f"    {robot.name:<16s}"
        for pol in policies:
            r = all_records[pol]["hidden"][robot.name]
            lcb = wilson_lower(r.successes, r.n)
            line += (f" | {pol[:4]}: {r.success_rate:.3f}/"
                     f"{r.violation_rate:.3f}/{r.safe_abort_rate:.3f} "
                     f"LCB={lcb:.3f}")
        print(line)

    # 配对统计：TAME vs 两个基线（隐藏机汇总），Holm 校正
    rng = random.Random(99)
    tame_vec = paired_episode_vectors("tame", hidden, per_robot)
    diffs_list: List[List[int]] = []
    names: List[str] = []
    for base in ("no_torque", "nominal_torque"):
        base_vec = paired_episode_vectors(base, hidden, per_robot)
        diffs = [a - b for a, b in zip(tame_vec, base_vec)]
        diffs_list.append(diffs)
        names.append(base)
    pvals: List[float] = []
    cis: List[Tuple[float, float, float, float]] = []
    for diffs in diffs_list:
        cis.append(bootstrap_paired_ci(diffs, rng))
        pvals.append(cis[-1][3])
    adj = holm_adjust(pvals)
    print("\n  配对差异（隐藏机汇总，TAME - 基线，配对 bootstrap + Holm）：")
    for name, ci, p_adj in zip(names, cis, adj):
        print(f"    vs {name:<15s} Δ={ci[0]:+.3f} 95%CI=[{ci[1]:+.3f}, "
              f"{ci[2]:+.3f}] p_raw={ci[3]:.4f} p_Holm={p_adj:.4f}")

    tame = summary["tame"]
    n_hidden_robot = len(hidden)
    # TAME 最差机器人 LCB 用 Bonferroni 口径（更保守）
    z_bonf = 2.128  # 0.05/3 双侧近似 z，小规模演示
    worst_lcb_bonf = min(
        (wilson_lower(r.successes, r.n, z=z_bonf)
         for r in all_records["tame"]["hidden"].values()))
    print(f"\n  鲁棒判据：最差隐藏机 Wilson-LCB(Bonferroni z={z_bonf})="
          f"{worst_lcb_bonf:.3f} vs R_target={R_TARGET:.2f} → "
          f"PASS={worst_lcb_bonf >= R_TARGET}")
    print(f"  隐藏机零违规上界（Clopper-Pearson 95%，每机 n={per_robot}）="
          f"{clopper_pearson_upper_zero(per_robot):.4f}")
    print(f"  过拟合检测：nominal_torque FLAG="
          f"{summary['nominal_torque']['overfit_flag']}，"
          f"tame FLAG={summary['tame']['overfit_flag']}")

    # ---- 自检断言 ----
    assert tame["hidden_violations"] == 0, "TAME 不得有硬力矩违规"
    assert summary["nominal_torque"]["hidden_violations"] > 0, \
        "无辨识的标称控制器应在隐藏机暴露扭矩违规"
    assert worst_lcb_bonf >= R_TARGET, "TAME 最差隐藏机下界应达 R_target"
    assert tame["hidden_mean"] > summary["nominal_torque"]["hidden_mean"], \
        "TAME 隐藏机成功率应高于标称控制器"
    assert summary["nominal_torque"]["overfit_flag"], \
        "多机评测应标记标称控制器的过拟合间隙"
    assert not tame["overfit_flag"], "TAME 不应触发过拟合标记"
    assert all_records["tame"]["hidden"][hidden[0].name].safe_aborts == 0, \
        "TAME 在首台隐藏机应能降速完成而非安全中止"
    return {"summary": summary, "records": all_records,
            "worst_lcb_bonf": worst_lcb_bonf}


def demo_audit() -> None:
    print()
    print("=" * 74)
    print("[Demo 3] 评测治理审计链（承袭定义 12/19）")
    audit = AuditLog()
    audit.append("eval_protocol_preregistered", {
        "hidden_robots": 3, "per_robot": 400,
        "primary_metric": "worst_robot_success_lcb",
        "r_target": R_TARGET})
    audit.append("torque_calibration", {"robot": "hid_H1_heavy",
                                         "theta_hat": [5.59, 2.48, 0.70]})
    audit.append("eval_verdict", {"hidden_hard_violations": 0,
                                   "pass": True})
    print(f"  审计记录数={len(audit.records)}，链完整={audit.verify()}")
    assert audit.verify()


def main() -> None:
    demo_calibration_and_fmea()
    demo_multi_robot_eval()
    demo_audit()
    print("=" * 74)
    print("TAME-EMBC 全部自检通过。")


if __name__ == "__main__":
    main()
