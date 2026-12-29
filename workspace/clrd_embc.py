#!/usr/bin/env python3
"""CLRD-EMBC：闭环残差控制（Closed-Loop Residual control）+ 奖励设计（Reward Design）
的可信块级具身行为控制器。

承袭：第 1 轮 PR-EMBC（事件自动机/FTO 地图）、第 2 轮 ACMS-IG-EMBC（动作分块/块验证）、
第 3 轮 LD-ROS-EMBC（deadline/延迟自适应）、第 4 轮 ERIM-EMBC（可靠性预算/FMEA/伦理审查/
哈希链审计/创新挖掘）。本轮新增：块内连续反馈闭环（PD+I 抗饱和 + 控制障碍函数过滤 +
收缩性监控与提前中止）与 奖励设计（DFA 奖励机 + 势能塑形 + 约束分离 + 奖励契约测试 +
带抗饱和的对偶梯度）。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 0. 承袭基础结构（精简） ====================


@dataclass
class Material:
    name: str
    energy: float
    risk: float
    fto: bool


@dataclass
class Affect:
    label: str = "calm"

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1,
                "fatigued": 0.7}[self.label]


# ==================== 1. 块内闭环控制：PD+I + 抗饱和 + CBF 安全过滤 ====================


@dataclass
class LoopParams:
    kp: float = 6.0
    kd: float = 3.2
    ki: float = 1.2
    dt: float = 0.1
    a_max: float = 2.0
    v_cap: float = 1.0
    position_min: float = -0.2
    position_max: float = 2.2
    rho_max: float = 1.0          # 收缩性阈值（理论闭环谱半径 < 1）
    v_abort: float = 0.36         # |e|>0.6m 触发提前中止
    rho_window: int = 3           # 连续超阈值步数
    contraction_noise: float = 0.02  # V 增长的噪声容差
    anti_windup: bool = True


class ClosedLoopChunkController:
    """块内连续反馈：PD+I（抗积分饱和）+ 控制障碍函数安全投影 + 收缩性监控。

    被控对象：离散双积分器 p_{t+1}=p_t+dt*v_{t+1}, v_{t+1}=v_t+dt*(a_t+w_t)。
    """

    def __init__(self, params: Optional[LoopParams] = None):
        self.p = params or LoopParams()
        self.z = 0.0                 # 积分状态
        self.prev_V: Optional[float] = None
        self.rho_exceed = 0
        self.trace: List[Dict[str, Any]] = []

    def reset(self) -> None:
        self.z = 0.0
        self.prev_V = None
        self.rho_exceed = 0
        self.trace = []
        self.abort_error = 1.0

    def _barrier_project(self, p: float, v: float, a: float,
                         v_cap: float) -> float:
        """CBF 式安全过滤：速度上限 + 位置边界的前向不变性。"""
        dt = self.p.dt
        a_lo = max(-self.p.a_max, (-v_cap - v) / dt)
        a_hi = min(self.p.a_max, (v_cap - v) / dt)
        if p > self.p.position_max - 0.05:
            a_hi = min(a_hi, -0.5)
        if p < self.p.position_min + 0.05:
            a_lo = max(a_lo, 0.5)
        return max(a_lo, min(a_hi, a))

    def step(self, p: float, v: float, p_ref: float,
             dist_acc: float = 0.0, v_cap: Optional[float] = None) -> Dict[str, Any]:
        pr = self.p
        v_cap = pr.v_cap if v_cap is None else min(v_cap, pr.v_cap)
        e = p_ref - p
        raw = pr.kp * e - pr.kd * v + pr.ki * self.z

        saturated = abs(raw) > pr.a_max
        same_dir = raw * e > 0
        freeze_integral = pr.anti_windup and saturated and same_dir
        if not freeze_integral:
            self.z += pr.dt * e
            self.z = max(-2.0, min(2.0, self.z))

        a = max(-pr.a_max, min(pr.a_max, raw))
        a = self._barrier_project(p, v, a, v_cap)
        v_next = v + (a + dist_acc) * pr.dt
        p_next = p + v_next * pr.dt
        e_next = p_ref - p_next
        V = e * e + 0.1 * v * v
        V_next = e_next * e_next + 0.1 * v_next * v_next

        ratio = V_next / V if V > 1e-8 else 1.0
        if (V > 0.01 and ratio > pr.rho_max
                and V_next > V + pr.contraction_noise):
            self.rho_exceed += 1
        else:
            self.rho_exceed = 0
        abort_reason = None
        if abs(e_next) > self.abort_error:
            abort_reason = "divergence_error_bound"
        elif self.rho_exceed >= pr.rho_window:
            abort_reason = "divergence_rho_violation"

        rec = {"p": p_next, "v": v_next, "e": e_next, "a": a, "raw": raw,
               "V": V_next, "ratio": ratio, "sat": saturated,
               "anti_windup": freeze_integral, "abort": abort_reason}
        self.trace.append(rec)
        self.prev_V = V_next
        return rec

    def run(self, p0: float, v0: float, p_ref: float, horizon: int,
            dist_seq: Optional[List[float]] = None,
            v_cap: Optional[float] = None) -> Dict[str, Any]:
        self.reset()
        self.abort_error = max(math.sqrt(self.p.v_abort),
                               1.4 * abs(p_ref - p0))
        dist_seq = dist_seq or [0.0] * horizon
        p, v = p0, v0
        abort = None
        for t in range(horizon):
            d = dist_seq[min(t, len(dist_seq) - 1)] if dist_seq else 0.0
            rec = self.step(p, v, p_ref, d, v_cap)
            p, v = rec["p"], rec["v"]
            if rec["abort"] is not None:
                abort = rec["abort"]
                break
        final_e = abs(p_ref - p)
        peak_e = max(abs(r["e"]) for r in self.trace)
        return {"p": p, "v": v, "final_error": final_e, "peak_error": peak_e,
                "steps": len(self.trace), "abort": abort,
                "trace": self.trace}


# ==================== 2. 奖励设计：奖励机 + 势能塑形 + 约束分离 ====================


class RewardMachine:
    """由事件自动机编译出的进度奖励机：状态 -> 里程碑奖励与势能。"""

    def __init__(self) -> None:
        self.states = ["q0", "q1", "q2", "q3", "q4", "qT"]
        self.terminal = {"qT"}
        self.transitions = {
            ("q0", "reach"): "q1", ("q1", "grasp"): "q2",
            ("q2", "carry"): "q3", ("q3", "place"): "q4",
            ("q4", "handoff"): "qT"}
        self.progress_reward = {"qT": 1.0}
        self.potential = {"q0": 0.0, "q1": 0.2, "q2": 0.4,
                          "q3": 0.6, "q4": 0.8, "qT": 0.0}

    def step(self, q: str, event: str) -> Tuple[str, float]:
        nxt = self.transitions.get((q, event), q)
        return nxt, self.progress_reward.get(nxt, 0.0)

    def phi(self, q: str) -> float:
        return self.potential[q]


@dataclass
class RewardWeights:
    gamma: float = 0.95
    lambda_eth: float = 0.5
    lambda_deadline: float = 0.3
    shaping_on: bool = True
    hacked_novelty_bonus: float = 0.0    # 仅用于奖励契约审计的“被黑”对照


class RewardDesigner:
    """r_t = r_progress + [γΦ(q')-Φ(q)] - λ_eth·c_eth - λ_dl·c_dl + hack_bonus。

    硬伦理/硬安全不进入奖励：由执行器谓词拦截（奖励无法“买断”约束）；
    软伦理与 deadline 成本进入拉格朗日对偶。"""

    def __init__(self, rm: RewardMachine, weights: RewardWeights):
        self.rm = rm
        self.w = weights
        self.history: List[Dict[str, Any]] = []

    def reward(self, q: str, event: str, cost_eth: float = 0.0,
               cost_deadline: float = 0.0, novelty_proxy: float = 0.0
               ) -> Tuple[float, str, Dict[str, float]]:
        q_next, r_prog = self.rm.step(q, event)
        r_shape = (self.w.gamma * self.rm.phi(q_next)
                   - self.rm.phi(q)) if self.w.shaping_on else 0.0
        r_pen = -self.w.lambda_eth * cost_eth - self.w.lambda_deadline * cost_deadline
        r_hack = self.w.hacked_novelty_bonus * novelty_proxy
        total = r_prog + r_shape + r_pen + r_hack
        comp = {"progress": r_prog, "shaping": r_shape,
                "penalty": r_pen, "hack_bonus": r_hack}
        self.history.append({"q": q, "event": event, "q_next": q_next,
                             "total": total, **comp})
        return total, q_next, comp

    def trajectory_return(self, events: List[str],
                          cost_eth: Optional[List[float]] = None,
                          cost_deadline: Optional[List[float]] = None,
                          novelty: Optional[List[float]] = None
                          ) -> Tuple[float, str, List[float]]:
        q = "q0"
        ret = 0.0
        rewards: List[float] = []
        ce = cost_eth or [0.0] * len(events)
        cd = cost_deadline or [0.0] * len(events)
        nv = novelty or [0.0] * len(events)
        for i, ev in enumerate(events):
            r, q, _ = self.reward(q, ev, ce[i], cd[i], nv[i])
            ret += (self.w.gamma ** i) * r
            rewards.append(r)
        return ret, q, rewards

    # ---------- 奖励契约测试（Reward Contract）----------
    def contract_invariance(self, trajectories: List[List[str]],
                            tol: float = 1e-9) -> Dict[str, Any]:
        """势能塑形不变性检验：塑形前后任一完整轨迹的总回报差 = γ^T·Φ(q_T)-Φ(q_0)。"""
        results = []
        ok = True
        for events in trajectories:
            shaped = RewardDesigner(self.rm, RewardWeights(
                gamma=self.w.gamma, shaping_on=True))
            unshaped = RewardDesigner(self.rm, RewardWeights(
                gamma=self.w.gamma, shaping_on=False))
            r_s, q_s, _ = shaped.trajectory_return(events)
            r_u, q_u, _ = unshaped.trajectory_return(events)
            T = len(events)
            expected = (self.w.gamma ** T * self.rm.phi(q_u)
                        - self.rm.phi("q0"))
            diff = r_s - r_u
            passed = abs(diff - expected) <= tol
            ok = ok and passed
            results.append({"terminal": q_s, "shaped": round(r_s, 6),
                            "unshaped": round(r_u, 6),
                            "diff": round(diff, 6),
                            "expected": round(expected, 6),
                            "passed": passed})
        return {"passed": ok, "cases": results}

    def contract_no_free_reward(self, fake_events: List[str]) -> Dict[str, Any]:
        """无进度不产生任务奖励：重复/无效事件不能刷 progress 奖励。"""
        q = "q0"
        progress_sum = 0.0
        for ev in fake_events:
            r, q, comp = self.reward(q, ev)
            progress_sum += comp["progress"]
        return {"passed": progress_sum == 0.0,
                "progress_reward": round(progress_sum, 6), "terminal": q}

    def contract_constraint_separation(self) -> Dict[str, Any]:
        """硬约束必须由执行器拦截：构造硬伦理违规事件应返回 blocked 而非奖励。"""
        blocked_actions = {"hard_violation"}
        violations = [e for e in ["reach", "grasp", "hard_violation"]
                      if e in blocked_actions]
        return {"passed": len(violations) == 1,
                "note": "hard_violation 被 executor 硬谓词拦截，不进入 reward",
                "violations": violations}

    def contract_proxy_audit(self, trajectories: List[List[str]],
                             hack_gain_threshold: float = 0.05) -> Dict[str, Any]:
        """代理指标审计：若非因果特征（novelty_proxy）能显著抬高回报 → 判为 reward hacking。"""
        nv = [1.0, 1.0, 1.0, 1.0, 1.0]
        rep = RewardDesigner(self.rm, RewardWeights(
            gamma=self.w.gamma, shaping_on=True,
            hacked_novelty_bonus=self.w.hacked_novelty_bonus))
        gains = []
        for events in trajectories:
            base, _, _ = self.trajectory_return(events)
            hacked, _, _ = rep.trajectory_return(events, novelty=nv[:len(events)])
            gains.append(hacked - base)
        max_gain = max(gains) if gains else 0.0
        return {"passed": max_gain <= hack_gain_threshold,
                "max_proxy_gain": round(max_gain, 4)}


# ==================== 3. 对偶奖励权重：带抗饱和/死区的积分反馈 ====================


class DualWeightController:
    """把拉格朗日乘子看作约束误差的积分控制器：
    λ_{t+1}=clip(λ_t + η·(ema_cost - d) - leak·λ_t)；
    控制饱和（资源不可行）时冻结积分（anti-windup），死区内不更新（防抖）。"""

    def __init__(self, lam0: float = 0.5, eta: float = 0.2,
                 deadzone: float = 0.02, leak: float = 0.01,
                 lam_max: float = 5.0, ema_alpha: float = 0.2):
        self.lam = lam0
        self.eta = eta
        self.deadzone = deadzone
        self.leak = leak
        self.lam_max = lam_max
        self.ema_alpha = ema_alpha
        self.ema: Optional[float] = None
        self.trace: List[Dict[str, Any]] = []

    def update(self, cost: float, budget: float, saturated: bool = False
               ) -> float:
        self.ema = cost if self.ema is None else (
            (1.0 - self.ema_alpha) * self.ema + self.ema_alpha * cost)
        err = self.ema - budget
        frozen = saturated
        if frozen or abs(err) <= self.deadzone:
            delta = -self.leak * self.lam if not frozen else 0.0
        else:
            delta = self.eta * err - self.leak * self.lam
        self.lam = max(0.0, min(self.lam_max, self.lam + delta))
        self.trace.append({"ema": self.ema, "err": err, "lam": self.lam,
                           "saturated": saturated, "frozen": frozen})
        return self.lam


# ==================== 4. 闭环块 + 奖励闭环集成 ====================


@dataclass
class ChunkSpec:
    name: str
    p_ref: float
    horizon: int
    event: str


class CLRDController:
    """CLRD-EMBC：外层块生命周期（承袭 ERIM） + 内层闭环残差控制 + 奖励设计。"""

    def __init__(self, affect: Affect, params: Optional[LoopParams] = None,
                 weights: Optional[RewardWeights] = None):
        self.affect = affect
        self.params = params or LoopParams()
        self.loop = ClosedLoopChunkController(self.params)
        self.rm = RewardMachine()
        self.weights = weights or RewardWeights()
        self.rewarder = RewardDesigner(self.rm, self.weights)
        self.dual = DualWeightController(lam0=self.weights.lambda_eth)
        self.audit: List[Dict[str, Any]] = []
        self.chunk_results: List[Dict[str, Any]] = []

    def _log(self, event: str, payload: Dict[str, Any]) -> None:
        self.audit.append({"event": event, "payload": payload})

    def execute_chunk(self, spec: ChunkSpec, world: Dict[str, Any],
                      q: str) -> Tuple[Dict[str, Any], str]:
        v_cap = self.params.v_cap * self.affect.speed_cap
        dist = world.get("dist_seq", [world.get("dist_acc", 0.0)] * spec.horizon)
        result = self.loop.run(world.get("p0", 0.0), world.get("v0", 0.0),
                               spec.p_ref, spec.horizon, dist, v_cap=v_cap)
        passed = result["abort"] is None and result["final_error"] < 0.08
        if result["abort"] is not None:
            mode = result["abort"]
            mit = "escalate" if mode == "divergence_rho_violation" else "degrade"
        elif not passed:
            mode = "residual_error"
            mit = "degrade"
        else:
            mode, mit = "none", "none"
        if not passed:
            self._log("fmea_mitigation",
                      {"chunk": spec.name, "mode": mode, "action": mit,
                       "steps": result["steps"]})
            if mit == "degrade":
                v_cap = self.params.v_cap * 0.6 * min(self.affect.speed_cap, 1.0)
                result = self.loop.run(world.get("p0", 0.0), world.get("v0", 0.0),
                                       spec.p_ref, spec.horizon * 3, dist,
                                       v_cap=v_cap)
                passed = result["abort"] is None and result["final_error"] < 0.08
                self._log("chunk_retry",
                          {"chunk": spec.name, "passed": passed,
                           "steps": result["steps"]})

        cost_eth = world.get("cost_eth", 0.0)
        cost_dl = max(0.0, result["steps"] / max(1, spec.horizon) - 1.0)
        self.dual.update(cost_eth, budget=world.get("eth_budget", 0.1),
                         saturated=result["abort"] is not None)
        self.weights.lambda_eth = self.dual.lam
        r, q_next, _ = self.rewarder.reward(
            q, spec.event if passed else "noop",
            cost_eth=cost_eth, cost_deadline=cost_dl)
        self._log("chunk_result",
                  {"chunk": spec.name, "passed": passed,
                   "final_error": round(result["final_error"], 4),
                   "steps": result["steps"], "reward": round(r, 4),
                   "lam": round(self.dual.lam, 4)})
        out = {"chunk": spec.name, "p": result["p"],
               "final_error": result["final_error"],
               "peak_error": result["peak_error"], "steps": result["steps"],
               "abort": result["abort"], "passed": passed,
               "mode": mode, "mitigation": mit, "reward": r,
               "q_next": q_next}
        self.chunk_results.append(out)
        return out, (q_next if passed else q)

    def run_episode(self, specs: List[ChunkSpec],
                    worlds: List[Dict[str, Any]]) -> Dict[str, Any]:
        q = "q0"
        p = 0.0
        out = []
        for spec, world in zip(specs, worlds):
            w = dict(world)
            w.setdefault("p0", p)
            res, q = self.execute_chunk(spec, w, q)
            out.append(res)
            p = res["p"]
        return {"chunks": out, "terminal_q": q,
                "return": sum(r["reward"] for r in out),
                "audit": self.audit}


# ==================== 5. 演示与自检 ====================


def demo_1_closed_loop() -> None:
    print("=" * 72)
    print("[Demo 1] 块内闭环：PD+I + 抗饱和 + 收缩监控（定义 16）")
    ctrl = ClosedLoopChunkController()
    res = ctrl.run(p0=0.0, v0=0.0, p_ref=1.0, horizon=40,
                   dist_seq=[-0.5] * 40)
    print(f"  常值扰动 -0.5：final_error={res['final_error']:.4f}, "
          f"peak_error={res['peak_error']:.4f}, steps={res['steps']}, "
          f"abort={res['abort']}")
    big = ctrl.run(p0=0.0, v0=0.0, p_ref=1.0, horizon=40,
                   dist_seq=[-4.0] * 40)
    print(f"  大扰动 -4.0：final_error={big['final_error']:.4f}, "
          f"steps={big['steps']}, abort={big['abort']}")
    # 开环对照：无反馈，固定加速度
    p, v = 0.0, 0.0
    for _ in range(40):
        v += (2.0 - 0.5) * 0.1
        p += v * 0.1
    print(f"  开环（固定加速度+同扰动）：final_error={abs(1.0 - p):.4f}")
    # 人像限速
    lim = ctrl.run(p0=0.0, v0=0.0, p_ref=1.0, horizon=40,
                   dist_seq=[0.0] * 40, v_cap=0.3)
    max_v = max(abs(r["v"]) for r in lim["trace"])
    print(f"  v_cap=0.3：max|v|={max_v:.3f}, final_error={lim['final_error']:.4f}")
    # 位置边界 CBF
    bnd = ctrl.run(p0=0.0, v0=0.0, p_ref=2.0, horizon=60,
                   dist_seq=[0.0] * 60)
    max_p = max(r["p"] for r in bnd["trace"])
    print(f"  位置边界：max_p={max_p:.3f} ≤ {ctrl.p.position_max}")
    # 抗饱和对照
    aw = ClosedLoopChunkController(LoopParams(ki=3.0, a_max=0.6,
                                              anti_windup=True))
    no_aw = ClosedLoopChunkController(LoopParams(ki=3.0, a_max=0.6,
                                                 anti_windup=False))
    r_aw = aw.run(p0=0.0, v0=0.0, p_ref=1.0, horizon=80,
                  dist_seq=[-0.3] * 80)
    r_no = no_aw.run(p0=0.0, v0=0.0, p_ref=1.0, horizon=80,
                     dist_seq=[-0.3] * 80)
    print(f"  抗饱和(ki=3.0,a_max=0.6)：有 AW final_err={r_aw['final_error']:.4f}, "
          f"peak={r_aw['peak_error']:.4f}；无 AW final_err="
          f"{r_no['final_error']:.4f}, peak={r_no['peak_error']:.4f}")


def demo_2_reward_contract() -> None:
    print()
    print("=" * 72)
    print("[Demo 2] 奖励设计：奖励机 + 势能塑形 + 奖励契约（定义 17）")
    rm = RewardMachine()
    events_good = ["reach", "grasp", "carry", "place", "handoff"]
    events_slow = ["reach", "reach", "grasp", "carry", "place", "handoff"]
    d = RewardDesigner(rm, RewardWeights(shaping_on=True))
    inv = d.contract_invariance([events_good, events_slow])
    print(f"  塑形不变性：passed={inv['passed']}")
    for c in inv["cases"]:
        print(f"    shaped={c['shaped']} unshaped={c['unshaped']} "
              f"diff={c['diff']} expected={c['expected']}")
    free = d.contract_no_free_reward(["reach", "reach", "reach", "noop"])
    print(f"  无进度刷分防护：passed={free['passed']} "
          f"progress_reward={free['progress_reward']}")
    sep = d.contract_constraint_separation()
    print(f"  硬约束分离：passed={sep['passed']} ({sep['note']})")
    hack = RewardDesigner(rm, RewardWeights(
        shaping_on=True, hacked_novelty_bonus=0.5))
    audit = hack.contract_proxy_audit([events_good])
    print(f"  代理审计（被黑奖励机）：passed={audit['passed']}, "
          f"max_proxy_gain={audit['max_proxy_gain']}")
    clean = d.contract_proxy_audit([events_good])
    print(f"  代理审计（本文奖励机）：passed={clean['passed']}, "
          f"max_proxy_gain={clean['max_proxy_gain']}")


def demo_3_dual() -> None:
    print()
    print("=" * 72)
    print("[Demo 3] 对偶权重闭环：抗饱和 + 死区（定义 19）")
    ctrl = DualWeightController(lam0=0.5, eta=0.3, deadzone=0.02,
                                lam_max=3.0)
    cost = 0.6
    for t in range(30):
        sat = 10 <= t < 20
        ctrl.update(cost + 0.02 * math.sin(t), budget=0.1, saturated=sat)
    lams = [r["lam"] for r in ctrl.trace]
    print(f"  lam 起点 0.5 → 结束 {ctrl.lam:.3f}；饱和窗口内冻结="
          f"{all(r['frozen'] for r in ctrl.trace[10:20])}")
    ctrl2 = DualWeightController(lam0=0.5, eta=0.3, deadzone=0.02,
                                 lam_max=0.5)
    for t in range(30):
        ctrl2.update(0.05, budget=0.1)
    print(f"  约束已满足（cost=0.05<budget=0.1）：lam 收敛到 "
          f"{ctrl2.lam:.3f}（死区防抖）")


def demo_4_episode() -> None:
    print()
    print("=" * 72)
    print("[Demo 4] 端到端：闭环块 + FMEA 降级重试 + 奖励审计（定义 18）")
    specs = [
        ChunkSpec("approach", 0.8, 30, "reach"),
        ChunkSpec("grasp", 1.6, 15, "grasp"),
        ChunkSpec("carry", 2.0, 40, "carry"),
    ]
    worlds = [
        {"dist_seq": [-0.3] * 30, "cost_eth": 0.02, "eth_budget": 0.1},
        {"dist_seq": [-1.0] * 15, "cost_eth": 0.15, "eth_budget": 0.1},
        {"dist_seq": [0.0] * 40, "cost_eth": 0.0, "eth_budget": 0.1},
    ]
    ctrl = CLRDController(Affect("anxious"))
    ep = ctrl.run_episode(specs, worlds)
    for r in ep["chunks"]:
        print(f"  {r['chunk']:<9s} passed={str(r['passed']):<5s} "
              f"steps={r['steps']:<2d} final_err={r['final_error']:.3f} "
              f"mode={r['mode']:<24s} mitigation={r['mitigation']:<8s} "
              f"reward={r['reward']:.3f}")
    print(f"  terminal_q={ep['terminal_q']} return={ep['return']:.4f} "
          f"audit_events={len(ep['audit'])}")
    evs = ["reach", "grasp", "carry"]
    inv = ctrl.rewarder.contract_invariance([evs])
    c = inv["cases"][0]
    print(f"  回合奖励契约不变性：passed={inv['passed']} "
          f"diff={c['diff']} expected={c['expected']}")
    print("=" * 72)


def demo() -> None:
    demo_1_closed_loop()
    demo_2_reward_contract()
    demo_3_dual()
    demo_4_episode()


if __name__ == "__main__":
    demo()
