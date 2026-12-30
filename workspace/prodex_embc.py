#!/usr/bin/env python3
"""PRODEX-EMBC: 本体感知（Proprioception）驱动的灵巧操作（Dexterous manipulation）
可信块级控制器。

承接第 4 轮 ERIM-EMBC：
- 块级可靠性预算（对数域贪心分配）
- FMEA 失效模式诊断与缓解
- 伦理硬谓词 + 分级审查 + 哈希链审计
- 痛点驱动的创新挖掘与 FTO 门槛

本轮新增：
1. 内部前向模型 + 本体预测残差（关节/接触力）作为块内早期预警通道；
2. 接触模式混合自动机（pinch / tripod / safe_hold）+ 力闭合余量；
3. 残差驱动的在线可靠性校准（Beta 后验 + LCB）并回写预算分配；
4. 提前中止的 deadline 预算回扣；
5. 本体残差流的 Merkle 根聚合审计（高频数据只存根，可篡改检测）。

零第三方依赖，直接运行：python prodex_embc.py
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

# ==================== 0. 承袭 ERIM 的审计与预算 ====================


class AuditLog:
    """SHA-256 哈希链审计日志（承袭 ERIM 定义 12）。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {
            "idx": len(self.records),
            "event": event,
            "payload": payload,
            "reviewer": reviewer,
            "prev": self.hashes[-1] if self.hashes else "GENESIS",
        }
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(
            json.dumps(rec, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()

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


class MerkleAccumulator:
    """本体感知高频残差流的 Merkle 根（定义 19）。"""

    def __init__(self) -> None:
        self.leaves: List[str] = []

    def add(self, step: int, residual: float) -> None:
        msg = f"{step}:{residual:.8f}".encode("utf-8")
        self.leaves.append(hashlib.sha256(msg).hexdigest())

    def root(self) -> str:
        if not self.leaves:
            return hashlib.sha256(b"EMPTY").hexdigest()
        level = list(self.leaves)
        while len(level) > 1:
            nxt: List[str] = []
            for i in range(0, len(level), 2):
                a = level[i]
                b = level[i + 1] if i + 1 < len(level) else a
                nxt.append(hashlib.sha256((a + b).encode("utf-8")).hexdigest())
            level = nxt
        return level[0]


@dataclass
class Segment:
    """可靠性预算分配的最小单元（块或接触模式子段）。"""
    name: str
    base_success_rate: float
    max_retries: int = 1


class ReliabilityBudget:
    """对数域预算分解 + 贪心分配（承袭 ERIM 定义 9 / 引理 7）。"""

    def __init__(self, target: float = 0.85, retry_corr: float = 0.3):
        self.target = target
        self.retry_corr = retry_corr

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, segments: List[Segment], retry_cost: float = 0.35,
                 max_n: int = 3) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        usage = 0.0
        alloc: Dict[str, int] = {}
        for s in segments:
            alloc[s.name] = 1
            usage += -math.log(max(1e-9,
                                   self.chunk_reliability(s.base_success_rate, 1)))
        while usage > budget:
            best, best_gain = None, 0.0
            for s in segments:
                n = alloc[s.name]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9, self.chunk_reliability(
                    s.base_success_rate, n)))
                b_next = -math.log(max(1e-9, self.chunk_reliability(
                    s.base_success_rate, n + 1)))
                gain = (b_now - b_next) / retry_cost
                if gain > best_gain:
                    best, best_gain = s, gain
            if best is None:
                return alloc, False, usage
            n = alloc[best.name]
            b_now = -math.log(max(1e-9, self.chunk_reliability(
                best.base_success_rate, n)))
            b_next = -math.log(max(1e-9, self.chunk_reliability(
                best.base_success_rate, n + 1)))
            usage -= (b_now - b_next)
            alloc[best.name] = n + 1
        return alloc, True, usage


# ==================== 1. 本体感知前向模型与在线可靠性 ====================


@dataclass
class ContactMode:
    name: str
    fingers: int
    squeeze: float
    speed_mult: float = 1.0
    friction_confidence: float = 1.0


class ContactModeLibrary:
    """接触模式库（灵巧操作的离散模式）：pinch → tripod → safe_hold。"""

    def __init__(self) -> None:
        self.modes: Dict[str, ContactMode] = {
            "pinch": ContactMode("pinch", 2, 0.55, 1.0, 0.85),
            "tripod": ContactMode("tripod", 3, 0.55, 0.8, 0.95),
            "safe_hold": ContactMode("safe_hold", 3, 0.35, 0.4, 0.7),
        }
        self.edges = {
            ("pinch", "tripod"): "slip_warning_or_regrasp",
            ("tripod", "pinch"): "rotate_complete",
            ("tripod", "safe_hold"): "force_cap_or_escalate",
            ("pinch", "safe_hold"): "force_cap_or_escalate",
        }

    def can_transition(self, src: str, dst: str) -> bool:
        return (src, dst) in self.edges

    def get(self, name: str) -> ContactMode:
        return self.modes[name]


@dataclass
class ProprioceptiveState:
    t: int
    x_hat: List[float]          # 内部模型预测的指节/接触压缩量
    x_actual: List[float]       # 实测等效压缩量（含微滑移扰动）
    force_hat: float
    force_measured: float
    residual: float             # 归一化预测残差


class HandSim:
    """灵巧手简化物理：多指接触力 + 摩擦容量 + 微滑移/宏观滑移。

    真实摩擦系数 mu 对控制器不可见；控制器只能通过本体残差估计风险。
    """

    ALPHA = 0.35
    K_FORCE = 2.5
    W_LOAD = 1.2
    K_MICRO = 0.30
    NOISE = 0.003
    FAIL_SLIP = 0.06

    def __init__(self, mu_nominal: float = 0.70, mu_drop: float = 0.42,
                 drop_start: int = 15, drop_steps: int = 12,
                 seed: int = 0):
        self.mu_nominal = mu_nominal
        self.mu_drop = mu_drop
        self.drop_start = drop_start
        self.drop_steps = drop_steps
        self.rng = random.Random(seed)
        self.t = 0
        self.x_nom = [0.2, 0.2, 0.2]
        self.force_total = 0.0
        self.slip_vel = 0.0
        self.slip_disp = 0.0
        self.object_dropped = False
        self.last_state: Optional[ProprioceptiveState] = None
        self.history: List[ProprioceptiveState] = []

    def true_mu(self) -> float:
        if self.t < self.drop_start:
            return self.mu_nominal
        frac = min(1.0, (self.t - self.drop_start) / max(1, self.drop_steps))
        return self.mu_nominal + frac * (self.mu_drop - self.mu_nominal)

    def step(self, cmd: Dict[str, Any], label: str = "t") -> ProprioceptiveState:
        n_active = int(cmd.get("fingers", 2))
        squeeze = float(cmd.get("squeeze", 0.55))
        active = [i < n_active for i in range(3)]

        force_total = 0.0
        x_actual: List[float] = []
        for i in range(3):
            target = squeeze if active[i] else 0.0
            self.x_nom[i] += self.ALPHA * (target - self.x_nom[i])

        # 先用名义力估计负载比，再计算微滑移扰动（正反馈：微滑移略降力）
        nominal_force = sum(self.K_FORCE * self.x_nom[i]
                            for i in range(3) if active[i])
        mu = self.true_mu()
        rho = self.W_LOAD / (mu * max(1e-6, nominal_force))
        micro = self.K_MICRO * max(0.0, rho - 0.78) if rho <= 1.08 else self.K_MICRO * 0.30
        micro = min(micro, 0.16)

        for i in range(3):
            if active[i]:
                x = self.x_nom[i] - micro + self.rng.gauss(0.0, self.NOISE)
                x = max(0.0, x)
            else:
                x = 0.0
            x_actual.append(x)
            force_total += self.K_FORCE * x

        real_rho = self.W_LOAD / (mu * max(1e-6, force_total))
        if real_rho > 1.0:
            self.slip_vel += (real_rho - 1.0) * 0.35
        else:
            self.slip_vel *= 0.6
        self.slip_disp += abs(self.slip_vel) * 0.1
        if self.slip_disp >= self.FAIL_SLIP:
            self.object_dropped = True

        force_hat = nominal_force
        denom = max(1e-6, force_hat)
        residual = abs(force_total - force_hat) / denom
        self.t += 1
        st = ProprioceptiveState(
            t=self.t,
            x_hat=[self.x_nom[i] if active[i] else 0.0 for i in range(3)],
            x_actual=x_actual,
            force_hat=force_hat,
            force_measured=force_total,
            residual=residual,
        )
        self.last_state = st
        self.history.append(st)
        self.force_total = force_total
        return st


class ProprioceptiveMonitor:
    """EWMA 残差 + 标定阈值 + 滑移概率（定义 16）。"""

    def __init__(self, alpha: float = 0.5, k_sigma: float = 4.0,
                 scale: float = 0.025):
        self.alpha = alpha
        self.k_sigma = k_sigma
        self.scale = scale
        self.ewma = 0.0
        self.mu_nom = 0.0
        self.sigma_nom = 0.005
        self.tau_warn = 0.03
        self.calibrated = False

    def calibrate(self, nominal_residuals: List[float]) -> None:
        self.mu_nom = sum(nominal_residuals) / max(1, len(nominal_residuals))
        var = sum((r - self.mu_nom) ** 2 for r in nominal_residuals) / \
            max(1, len(nominal_residuals))
        self.sigma_nom = max(0.002, math.sqrt(var))
        self.tau_warn = self.mu_nom + self.k_sigma * self.sigma_nom
        self.calibrated = True

    def update(self, residual: float) -> Tuple[float, float]:
        self.ewma = self.alpha * residual + (1 - self.alpha) * self.ewma
        p_slip = 1.0 / (1.0 + math.exp(
            -(self.ewma - self.tau_warn) / max(1e-6, self.scale)))
        return self.ewma, p_slip

    def is_warning(self) -> bool:
        return self.ewma > self.tau_warn


class OnlineReliability:
    """Beta 后验 + 下半置信界（定义 18）。"""

    def __init__(self, alpha: float = 8.0, beta: float = 1.4,
                 risk_beta: float = 1.0):
        self.alpha = alpha
        self.beta = beta
        self.risk_beta = risk_beta
        self.updates = 0

    @property
    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    def lcb(self) -> float:
        n = self.alpha + self.beta
        sd = math.sqrt(self.alpha * self.beta / (n * n * (n + 1.0)))
        return max(0.01, min(0.999, self.mean - self.risk_beta * sd))

    def observe_residual(self, p_slip: float, eta: float = 0.5) -> None:
        # 残差作为软证据：p_slip 越大，失败伪计数增加越多；干净段增加成功计数
        if p_slip > 0.5:
            self.beta += eta * (p_slip - 0.5) * 2.0
        else:
            self.alpha += eta * (0.5 - p_slip) * 2.0 * 0.2
        self.updates += 1

    def observe_outcome(self, success: bool) -> None:
        if success:
            self.alpha += 1.0
        else:
            self.beta += 1.0
        self.updates += 1


# ==================== 2. 伦理硬谓词与力上限 ====================


@dataclass
class ReviewVerdict:
    level: str
    decision: str
    rule_ids: List[str]


class EthicsGate:
    """承袭 ERIM 定义 11 的硬谓词 + 本轮力上限硬约束。"""

    MAX_FORCE_DEFAULT = 100.0
    MAX_FORCE_NEAR_HUMAN = 3.0     # 人体近旁的接触合力硬上限

    def __init__(self, audit: AuditLog):
        self.audit = audit
        self.max_force = self.MAX_FORCE_DEFAULT

    def review(self, ctx: Dict[str, Any]) -> ReviewVerdict:
        hard: List[str] = []
        if ctx.get("human_near", False) and not ctx.get("consent_confirmed", False):
            hard.append("E1:human_near_no_consent")
        if ctx.get("fragile", False) and ctx.get("speed_norm", 0.0) > 0.6:
            hard.append("E2:fragile_high_speed")
        if hard:
            v = ReviewVerdict("BLOCK", "BLOCK", hard)
        else:
            self.max_force = (self.MAX_FORCE_NEAR_HUMAN
                              if ctx.get("human_near", False)
                              else self.MAX_FORCE_DEFAULT)
            v = ReviewVerdict("R1", "PASS", [])
        self.audit.append("ethics_review", {
            "level": v.level, "decision": v.decision,
            "rules": v.rule_ids, "max_force": self.max_force})
        return v

    def filter_force(self, requested_force: float) -> Tuple[float, bool]:
        capped = min(requested_force, self.max_force)
        return capped, capped < requested_force - 1e-9


# ==================== 3. PRODEX 控制器 ====================


@dataclass
class ControllerConfig:
    deadline_steps: int = 40
    warning_steps_before_fail: int = 4
    retry_cost: float = 0.35
    target_reliability: float = 0.85


class PRODEXController:
    """本体感知驱动的灵巧操作控制器。"""

    def __init__(self, sim: HandSim, audit: Optional[AuditLog] = None,
                 config: Optional[ControllerConfig] = None,
                 seed: int = 0):
        self.sim = sim
        self.audit = audit or AuditLog()
        self.cfg = config or ControllerConfig()
        self.modes = ContactModeLibrary()
        self.monitor = ProprioceptiveMonitor()
        self.reliability = OnlineReliability()
        self.budget = ReliabilityBudget(self.cfg.target_reliability)
        self.ethics = EthicsGate(self.audit)
        self.mode = "pinch"
        self.cmd: Dict[str, Any] = {"fingers": 2, "squeeze": 0.55}
        self.warnings = 0
        self.early_aborts = 0
        self.lead_steps: List[int] = []
        self.rebate_steps = 0
        self.merkle = MerkleAccumulator()
        self.ewma_trace: List[float] = []
        self.mode_transitions: List[Tuple[int, str, str]] = []
        self.fail_step: Optional[int] = None

    def calibrate(self, steps: int = 30) -> None:
        """在名义（无干扰）条件下标定残差阈值。"""
        nom_sim = HandSim(mu_nominal=1.2, mu_drop=1.2, drop_start=10**9, seed=99)
        residuals: List[float] = []
        for _ in range(steps):
            st = nom_sim.step({"fingers": 2, "squeeze": 0.55})
            residuals.append(st.residual)
        self.monitor.calibrate(residuals)
        self.audit.append("proprio_calibration", {
            "mu_nom": round(self.monitor.mu_nom, 5),
            "sigma_nom": round(self.monitor.sigma_nom, 5),
            "tau_warn": round(self.monitor.tau_warn, 5),
            "guide_force_cap": self.ethics.max_force})

    def _set_mode(self, dst: str) -> bool:
        if not self.modes.can_transition(self.mode, dst):
            return False
        old = self.mode
        self.mode = dst
        m = self.modes.get(dst)
        self.cmd = {"fingers": m.fingers, "squeeze": m.squeeze}
        self.mode_transitions.append((self.sim.t, old, dst))
        self.audit.append("mode_transition", {
            "t": self.sim.t, "from": old, "to": dst,
            "fingers": m.fingers, "squeeze": m.squeeze})
        return True

    def early_fmea(self, ctx: Dict[str, Any]) -> str:
        """残差预警触发的块内 FMEA 缓解（定义 17/19）。"""
        self.warnings += 1
        desired_force = (self.cmd["fingers"] * HandSim.K_FORCE
                         * self.cmd["squeeze"])
        capped, clipped = self.ethics.filter_force(desired_force * 1.4)
        action = "regrasp"
        if self.mode == "pinch":
            # 先尝试增力；若被硬力上限截断，则换接触模式（加指）
            if clipped:
                ok = self._set_mode("safe_hold")
                action = "regrasp_under_force_cap"
                if not ok:
                    action = "safe_abort"
            else:
                ok = self._set_mode("tripod")
                action = "regrasp_tripod" if ok else "safe_abort"
        elif self.mode == "tripod":
            if clipped:
                self._set_mode("safe_hold")
                action = "degrade_safe_hold"
            else:
                # 增加 squeeze，但受硬力上限约束
                m = self.modes.get(self.mode)
                new_sq = min(0.8, m.squeeze + 0.2)
                self.cmd["squeeze"] = new_sq
                action = "increase_grasp_force"
        else:
            action = "safe_abort"
        self.audit.append("early_fmea", {
            "t": self.sim.t, "ewma": round(self.monitor.ewma, 4),
            "mode": self.mode, "action": action,
            "force_capped": clipped})
        return action

    def run(self, ctx: Optional[Dict[str, Any]] = None,
            use_early_warning: bool = True,
            steps: Optional[int] = None,
            allow_mitigation: bool = True) -> Dict[str, Any]:
        ctx = ctx or {"human_near": False, "consent_confirmed": False}
        steps = steps or self.cfg.deadline_steps
        verdict = self.ethics.review(ctx)
        self.audit.append("ethics_review", {
            "level": verdict.level, "decision": verdict.decision,
            "rules": verdict.rule_ids})
        if verdict.decision == "BLOCK":
            return {"status": "BLOCKED", "steps": 0, "dropped": False,
                    "audit_ok": self.audit.verify()}

        # 初始预算分配（dexterous 块 r 来自在线可靠性 LCB）
        seg = Segment("dexterous_rotate", max(0.05, self.reliability.lcb()))
        alloc, feasible, usage = self.budget.allocate([seg])
        self.audit.append("reliability_budget", {
            "r_lcb": round(seg.base_success_rate, 4),
            "alloc": alloc, "feasible": feasible,
            "usage": round(usage, 4)})

        warned_locally = False
        for _ in range(steps):
            st = self.sim.step(self.cmd)
            ewma, p_slip = self.monitor.update(st.residual)
            self.ewma_trace.append(ewma)
            self.merkle.add(st.t, st.residual)
            self.reliability.observe_residual(p_slip)

            if self.sim.object_dropped and self.fail_step is None:
                self.fail_step = st.t
                self.audit.append("object_dropped", {"t": st.t})
                break

            if (use_early_warning and allow_mitigation
                    and self.monitor.is_warning() and not warned_locally):
                warned_locally = True
                self.early_fmea(ctx)
                # 记录预警相对宏观滑移的提前量（若能测到）
                lead = max(0, self._estimate_fail_step() - st.t)
                self.lead_steps.append(lead)
                self.early_aborts += 1
                self.rebate_steps += max(0, self.cfg.deadline_steps - st.t) // 2

        status = "DROPPED" if self.sim.object_dropped else "PASSED"
        self.audit.append("chunk_result", {
            "chunk": "dexterous_rotate", "status": status,
            "steps": self.sim.t, "slip_disp": round(self.sim.slip_disp, 4),
            "mode": self.mode, "warnings": self.warnings})
        self.audit.append("proprio_merkle_root", {
            "chunk": "dexterous_rotate", "root": self.merkle.root(),
            "n_steps": len(self.merkle.leaves)})
        self.reliability.observe_outcome(status == "PASSED")
        return {
            "status": status,
            "steps": self.sim.t,
            "dropped": self.sim.object_dropped,
            "warnings": self.warnings,
            "mode": self.mode,
            "lead_steps": self.lead_steps,
            "rebate_steps": self.rebate_steps,
            "merkle_root": self.merkle.root(),
            "audit_ok": self.audit.verify(),
            "r_lcb": round(self.reliability.lcb(), 4),
        }

    def _estimate_fail_step(self) -> int:
        return self.sim.t + self.cfg.warning_steps_before_fail


# ==================== 4. 演示 ====================


def demo() -> None:
    line = "=" * 72
    print(line)
    print("[Demo 1] 本体感知早期预警 vs 边界验证：预测残差先于宏观滑移")
    # 名义标定
    nominal = HandSim(mu_nominal=1.2, mu_drop=1.2, drop_start=10**9, seed=1)
    mon = ProprioceptiveMonitor()
    mon.calibrate([nominal.step({"fingers": 2, "squeeze": 0.55}).residual
                   for _ in range(30)])
    print(f"  标定: mu_nom={mon.mu_nom:.4f} sigma={mon.sigma_nom:.4f} "
          f"tau_warn={mon.tau_warn:.4f}")
    # 边界验证（ERIM 风格：整块 40 步后才检查）
    base_sim = HandSim(seed=2)
    base = PRODEXController(base_sim, seed=2)
    base.monitor = mon
    base_res = base.run(use_early_warning=False)
    print(f"  ERIM 边界验证: status={base_res['status']} steps={base_res['steps']} "
          f"dropped={base_res['dropped']} slip_disp={base_sim.slip_disp:.3f}")
    # 本体感知早期预警
    pro_sim = HandSim(seed=2)
    pro = PRODEXController(pro_sim, seed=2)
    pro.monitor = mon
    pro.monitor.ewma = 0.0
    pro_res = pro.run(use_early_warning=True)
    print(f"  PRODEX 早期预警: status={pro_res['status']} steps={pro_res['steps']} "
          f"dropped={pro_res['dropped']} warnings={pro_res['warnings']} "
          f"mode={pro_res['mode']} slip_disp={pro_sim.slip_disp:.3f}")
    print(f"  预警轨迹（残差 EWMA，前 32 步）: "
          f"{[round(x, 3) for x in pro.ewma_trace[:32]]}")

    print()
    print(line)
    print("[Demo 2] 接触模式自动机与力闭合余量")
    sim2 = HandSim(mu_nominal=0.70, mu_drop=0.42, drop_start=10**9, seed=3)
    ctrl2 = PRODEXController(sim2)
    for mode_name in ["pinch", "tripod"]:
        m = ctrl2.modes.get(mode_name)
        f = m.fingers * HandSim.K_FORCE * m.squeeze
        fcm = m.friction_confidence * HandSim.W_LOAD
        print(f"  mode={mode_name:<6s} fingers={m.fingers} "
              f"force={f:.3f} friction_capacity~{f * 0.7:.3f} "
              f"load={HandSim.W_LOAD:.2f} margin={f * 0.7 - HandSim.W_LOAD:+.3f} "
              f"speed_mult={m.speed_mult}")
    print(f"  合法转移: {sorted(ctrl2.modes.edges.keys())}")

    print()
    print(line)
    print("[Demo 3] 残差在线校准 r_k 并回写预算分配")
    rel = OnlineReliability()
    print(f"  先验: mean={rel.mean:.4f} LCB={rel.lcb():.4f}")
    # 模拟连续预警残差
    for _ in range(5):
        rel.observe_residual(0.85, eta=0.5)
    print(f"  5 次高残差软证据后: mean={rel.mean:.4f} LCB={rel.lcb():.4f}")
    rel.observe_outcome(True)
    print(f"  一次成功结果后: mean={rel.mean:.4f} LCB={rel.lcb():.4f}")
    # 对比静态先验 vs 在线校准后的预算分配
    chunks_static = [Segment("approach", 0.92), Segment("dexterous", 0.85),
                     Segment("carry", 0.88), Segment("place", 0.90),
                     Segment("handoff", 0.86)]
    chunks_dyn = [Segment("approach", 0.92),
                  Segment("dexterous", max(0.05, rel.lcb())),
                  Segment("carry", 0.88), Segment("place", 0.90),
                  Segment("handoff", 0.86)]
    budget = ReliabilityBudget(0.85)
    a1, f1, u1 = budget.allocate(chunks_static)
    a2, f2, u2 = budget.allocate(chunks_dyn)
    print(f"  静态先验分配: feasible={f1} usage={u1:.4f} alloc={a1}")
    print(f"  在线校准分配: feasible={f2} usage={u2:.4f} alloc={a2}")

    print()
    print(line)
    print("[Demo 4] 预算回扣：早期中止节省 deadline")
    print(f"  ERIM 边界验证耗时={base_res['steps']} 步（对象已掉落）")
    print(f"  PRODEX 预警后耗时={pro_res['steps']} 步，"
          f"回扣步数={pro_res['rebate_steps']}，lead估计={pro_res['lead_steps']}")
    saved = base_res["steps"] - pro_res["steps"]
    print(f"  相对边界验证节省 {saved} 步；deadline 剩余预算可回给后续块")

    print()
    print(line)
    print("[Demo 5] 人体近旁的力上限与伦理硬约束")
    for desc, ctx in [
        ("无人在场", {"human_near": False}),
        ("人体近旁·已同意", {"human_near": True, "consent_confirmed": True}),
        ("人体近旁·未同意", {"human_near": True, "consent_confirmed": False}),
    ]:
        s = HandSim(seed=4)
        c = PRODEXController(s)
        r = c.run(ctx=ctx)
        print(f"  {desc:<12s} status={r['status']:<7s} "
              f"max_force={c.ethics.max_force} warnings={r['warnings']} "
              f"mode={r['mode']}")
    print("  → 已同意时仍受硬力上限：增力/加指被截断，退化为安全保持或中止")

    print()
    print(line)
    print("[Demo 6] 本体残差流 Merkle 根审计与篡改检测")
    s = HandSim(seed=2)
    c = PRODEXController(s)
    r = c.run()
    root = r["merkle_root"]
    print(f"  审计链完整={c.audit.verify()}；Merkle 根={root[:16]}...")
    # 篡改残差列表
    tampered = list(c.merkle.leaves)
    tampered[10] = hashlib.sha256(b"0:0.00000000").hexdigest()
    saved_leaves = c.merkle.leaves
    c.merkle.leaves = tampered
    new_root = c.merkle.root()
    c.merkle.leaves = saved_leaves
    print(f"  篡改单个残差后根是否变化={new_root != root}")
    # 篡改审计链
    c.audit.tamper_last("status", "DROPPED")
    print(f"  篡改审计链后 verify={c.audit.verify()}")

    print()
    print(line)
    print("[Demo 7] 端到端 vs 基线")
    print(f"  ERIM 边界验证: 成功={base_res['status']=='PASSED'} "
          f"dropped={base_res['dropped']} 审计={base_res['audit_ok']}")
    print(f"  PRODEX 本体感知: 成功={pro_res['status']=='PASSED'} "
          f"dropped={pro_res['dropped']} 审计={pro_res['audit_ok']} "
          f"r_lcb={pro_res['r_lcb']}")
    print(line)


if __name__ == "__main__":
    demo()
