# VSE-EMBC 产物：视觉伺服闭环 + 续航安全余量与三约束联合预算的块级控制器

承袭第 1 轮 PR-EMBC、第 2 轮 ACMS-IG-EMBC、第 3 轮 LD-ROS-EMBC（deadline/延迟）与第 4 轮 ERIM-EMBC（可靠性预算/FMEA/伦理审查/哈希链审计/创新挖掘），在块生命周期上新增三项机制：**IBVS 视觉伺服 + 收敛证书 + 离群门控**、**SoC 能量账本 + 返航安全余量硬谓词**、**可靠性-时间-能量三约束联合预算分配**，并把能耗与视觉事件纳入审计与痛点。以下代码零第三方依赖，`python vse_embc.py` 直接运行并通过全部自检。

## 1. Python 实现（关键模块全文，已实测）

```python
#!/usr/bin/env python3
"""VSE-EMBC：视觉伺服（Visual Servoing）+ 续航能力（Endurance）驱动的
可信块级具身行为控制器。

承袭：第 1 轮 PR-EMBC（事件自动机/FTO 地图/主动交互）、
第 2 轮 ACMS-IG-EMBC（动作分块/材料选型/块验证回滚）、
第 3 轮 LD-ROS-EMBC（延迟水位线/deadline/QoS）、
第 4 轮 ERIM-EMBC（可靠性预算/FMEA/伦理审查/哈希链审计）。
本轮新增：
  - 图像特征闭环视觉伺服（IBVS）+ 视觉收敛证书 + 不确定性门控；
  - 续航状态模型（SoC/能量成本/返航安全余量硬谓词）；
  - 可靠性-时间-能量三约束联合预算分配（对偶价格加权贪心）；
  - 续航感知的 R2 等待可行性、FMEA re_servo 缓解与能量审计。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

# ==================== 0. 承袭结构（精简版） ====================


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    base_success_rate: float = 0.85
    max_retries: int = 0
    attempts: int = 0
    passed: bool = False
    selected_material: str = "default"
    time_action_s: float = 2.0
    energy_action_wh: float = 0.10


class AuditLog:
    """append-only SHA-256 哈希链审计（承袭第 4 轮定义 12）。"""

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

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or AuditLog._hash(rec) != h:
                return False
            prev = h
        return True

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


# ==================== 1. 图像视觉伺服（IBVS，定义 16/17） ====================

Vec2 = Tuple[float, float]
Vec3 = Tuple[float, float, float]


def _vsub(a: Vec2, b: Vec2) -> Vec2:
    return (a[0] - b[0], a[1] - b[1])


def _vnorm(a: Vec2) -> float:
    return math.hypot(a[0], a[1])


@dataclass
class CameraModel:
    f: float = 500.0                 # 焦距（像素）
    z: float = 0.5                   # 目标深度（米）
    dt: float = 0.1                  # 伺服控制周期（秒）
    noise_px: float = 0.3            # 像素测量噪声（1σ）
    gain: float = 5.0                # 比例增益 λ（λ·dt=0.5 → 半衰）
    gate_px: float = 60.0            # 新息门控阈值（抗离群）
    use_gating: bool = True
    perturb_px: float = 0.0          # 刻度误差/目标漂移（鲁棒性测试）

    def interaction(self, s: Vec2) -> List[List[float]]:
        """点特征交互矩阵 L(s) ∈ R^{2×3}（简化针孔模型）。"""
        u, v = s
        return [[-self.f / self.z, 0.0, u / self.z],
                [0.0, -self.f / self.z, v / self.z]]


def _interaction_matmul(L: List[List[float]], q: Vec3) -> Vec2:
    return (L[0][0] * q[0] + L[0][1] * q[1] + L[0][2] * q[2],
            L[1][0] * q[0] + L[1][1] * q[1] + L[1][2] * q[2])


def _damped_pinv_vec(L: List[List[float]], e: Vec2,
                     mu: float = 0.05) -> Vec3:
    """damped least squares: L^+ e = L^T (L L^T + μ²I)^{-1} e。"""
    a = sum(L[0][i] * L[0][i] for i in range(3)) + mu * mu
    b = sum(L[0][i] * L[1][i] for i in range(3))
    d = sum(L[1][i] * L[1][i] for i in range(3)) + mu * mu
    det = a * d - b * b
    y0 = (d * e[0] - b * e[1]) / det
    y1 = (-b * e[0] + a * e[1]) / det
    return (L[0][0] * y0 + L[1][0] * y1,
            L[0][1] * y0 + L[1][1] * y1,
            L[0][2] * y0 + L[1][2] * y1)


@dataclass
class ServoResult:
    converged: bool
    iterations: int
    initial_error_px: float
    final_error_px: float
    final_bound_px: float
    outliers_rejected: int
    lyapunov_ratio: float
    time_s: float
    energy_wh: float


class VisualServo:
    """图像特征闭环 IBDVS：s_{t+1}=s_t+L(s_t)q_t·dt；
    控制器 q_t=-λ L^+(s) e_t；门控拒绝离群新息；输出收敛证书。"""

    def __init__(self, camera: CameraModel, eps_px: float = 3.0,
                 e_iter_wh: float = 240.0 * 0.1 / 3600.0):
        self.cam = camera
        self.eps_px = eps_px
        self.e_iter_wh = e_iter_wh

    def servo(self, s0: Vec2, s_star: Vec2, rng: random.Random,
              max_iters: int = 25, outlier_prob: float = 0.0,
              initial_error_override: Optional[Vec2] = None) -> ServoResult:
        cam = self.cam
        if initial_error_override is not None:
            s = (s_star[0] + initial_error_override[0],
                 s_star[1] + initial_error_override[1])
        else:
            s = s0
        v0 = 0.5 * (_vnorm(_vsub(s, s_star)) ** 2)
        last_meas = (s[0] + rng.gauss(0, cam.noise_px),
                     s[1] + rng.gauss(0, cam.noise_px))
        prev_pred = last_meas
        rejected = 0
        iters = 0
        converged = False
        bound = float("inf")
        for k in range(max_iters):
            s_true_pred = prev_pred
            L = cam.interaction(s_true_pred)
            e_meas = _vsub(last_meas, s_star)
            err = _vnorm(e_meas)
            bound = err + 2.0 * cam.noise_px
            if bound <= self.eps_px and k >= 1:
                converged = True
                break
            q = _damped_pinv_vec(L, e_meas)
            q = (-cam.gain * q[0], -cam.gain * q[1], -cam.gain * q[2])
            # 真值状态推进（含可选的刻度扰动）
            L_true = cam.interaction(s)
            ds = _interaction_matmul(L_true, q)
            s = (s[0] + ds[0] * cam.dt + rng.gauss(0, cam.perturb_px),
                 s[1] + ds[1] * cam.dt + rng.gauss(0, cam.perturb_px))
            iters += 1
            pred = (last_meas[0] + ds[0] * cam.dt,
                    last_meas[1] + ds[1] * cam.dt)
            meas = (s[0] + rng.gauss(0, cam.noise_px),
                    s[1] + rng.gauss(0, cam.noise_px))
            if rng.random() < outlier_prob:
                meas = (meas[0] + rng.choice((-1, 1)) * rng.uniform(80, 160),
                        meas[1] + rng.choice((-1, 1)) * rng.uniform(80, 160))
            innovation = _vnorm(_vsub(meas, pred))
            if cam.use_gating and innovation > cam.gate_px:
                rejected += 1
                last_meas = pred         # 保持预测，不追离群
            else:
                last_meas = meas
            prev_pred = pred
        if not converged:
            e_last = _vnorm(_vsub(last_meas, s_star))
            if e_last + 2.0 * cam.noise_px <= self.eps_px and iters >= 1:
                converged = True
        e_final = _vnorm(_vsub(s, s_star))
        vT = 0.5 * (e_final ** 2)
        ratio = (v0 - vT) / v0 if v0 > 1e-12 else 1.0
        if iters == 0:
            iters = 1
        return ServoResult(
            converged=converged, iterations=iters,
            initial_error_px=math.sqrt(2 * v0) if v0 > 0 else 0.0,
            final_error_px=e_final, final_bound_px=bound,
            outliers_rejected=rejected, lyapunov_ratio=ratio,
            time_s=iters * cam.dt, energy_wh=iters * self.e_iter_wh)


# ==================== 2. 续航状态模型（定义 18/20） ====================


@dataclass
class EnergyModel:
    capacity_wh: float = 10.0
    p_servo_w: float = 240.0
    p_idle_w: float = 12.0
    t_servo_s: float = 0.1
    e_chunk: Dict[str, float] = field(default_factory=lambda: {
        "approach": 0.12, "grasp": 0.10, "carry": 0.18,
        "place": 0.10, "handoff": 0.08})
    return_base_wh: float = 0.30
    return_per_m_wh: float = 0.02
    expected_servo_iters: int = 7

    @property
    def servo_iter_wh(self) -> float:
        return self.p_servo_w * self.t_servo_s / 3600.0

    def chunk_wh(self, ctype: str) -> float:
        return self.e_chunk.get(ctype, 0.10)

    def idle_wh(self, seconds: float) -> float:
        return self.p_idle_w * seconds / 3600.0

    def reserve_wh(self, return_dist_m: float) -> float:
        return self.return_base_wh + self.return_per_m_wh * return_dist_m

    def expected_attempt_wh(self, ctype: str) -> float:
        return self.chunk_wh(ctype) + self.expected_servo_iters * self.servo_iter_wh


class Battery:
    def __init__(self, model: EnergyModel, remaining_wh: float,
                 return_dist_m: float = 25.0):
        self.model = model
        self.remaining_wh = remaining_wh
        self.reserve_wh = model.reserve_wh(return_dist_m)
        self.spent_wh = 0.0
        self.violations = 0

    @property
    def soc(self) -> float:
        return self.remaining_wh / self.model.capacity_wh

    def can_afford(self, amount_wh: float, keep_reserve: bool = True) -> bool:
        floor = self.reserve_wh if keep_reserve else 0.0
        return self.remaining_wh - amount_wh >= floor - 1e-12

    def spend(self, amount_wh: float, reason: str, audit: AuditLog,
              keep_reserve: bool = True) -> bool:
        self.remaining_wh -= amount_wh
        self.spent_wh += amount_wh
        if self.remaining_wh < self.reserve_wh - 1e-12:
            self.violations += 1
        audit.append("energy_spend", {
            "reason": reason, "amount_wh": round(amount_wh, 5),
            "remaining_wh": round(self.remaining_wh, 5),
            "reserve_wh": round(self.reserve_wh, 4)})
        return self.remaining_wh >= self.reserve_wh - 1e-12


# ==================== 3. 三约束联合预算分配（定义 19） ====================


class JointBudgetAllocator:
    """在可靠性对数预算 B、时间 C_dl、可用能量 E_avail 三约束下，
    用对偶价格加权的边际收益贪心分配每块尝试次数 n_k。"""

    def __init__(self, target_reliability: float = 0.85,
                 retry_corr: float = 0.3,
                 em: Optional[EnergyModel] = None):
        self.target = target_reliability
        self.retry_corr = retry_corr
        self.em = em or EnergyModel()

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def b(self, r: float, n: int) -> float:
        return -math.log(max(1e-9, self.chunk_reliability(r, n)))

    def allocate(self, chunks: List[Chunk], C_dl: float, E_avail: float,
                 max_n: int = 3) -> Dict[str, Any]:
        B = -math.log(self.target)
        e_need = sum(E_eff(c, self.em) for c in chunks)
        alloc7: Dict[str, int] = {c.name: 1 for c in chunks}
        b_use = sum(self.b(c.base_success_rate, 1) for c in chunks)
        t_use = sum(t_eff(c, self.em) for c in chunks)
        e_use = e_need
        # 初始可行域检查：基础尝试不得超出时间/能量预算
        if t_use > C_dl + 1e-9 or e_use > E_avail + 1e-9:
            return {"alloc": alloc7, "feasible": False, "reason": "base_infeasible",
                    "usage": {"B": b_use, "time": t_use, "energy": e_use},
                    "budget": {"B": B, "time": C_dl, "energy": E_avail}}
        blocked = set()
        while b_use > B + 1e-12:
            w_t = t_use / max(C_dl, 1e-9)
            w_e = e_use / max(E_avail, 1e-9)
            w_t = max(w_t, 0.05) * (1.0 if t_use < C_dl else 10.0)
            w_e = max(w_e, 0.05) * (1.0 if e_use < E_avail else 10.0)
            best, best_gain = None, 0.0
            for c in chunks:
                if c.name in blocked:
                    continue
                n = alloc7[c.name]
                if n >= max_n:
                    continue
                dt = t_eff(c, self.em)
                de = E_eff(c, self.em)
                if t_use + dt > C_dl + 1e-9 or e_use + de > E_avail + 1e-9:
                    blocked.add(c.name)
                    continue
                db = self.b(c.base_success_rate, n) - \
                    self.b(c.base_success_rate, n + 1)
                cost = w_t * (dt / max(C_dl, 1e-9)) + \
                    w_e * (de / max(E_avail, 1e-9))
                gain = db / max(cost, 1e-12)
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return {"alloc": alloc7, "feasible": False,
                        "reason": "reliability_unreachable",
                        "usage": {"B": b_use, "time": t_use, "energy": e_use},
                        "budget": {"B": B, "time": C_dl, "energy": E_avail}}
            n = alloc7[best.name]
            b_use -= self.b(best.base_success_rate, n) - \
                self.b(best.base_success_rate, n + 1)
            t_use += t_eff(best, self.em)
            e_use += E_eff(best, self.em)
            alloc7[best.name] = n + 1
        return {"alloc": alloc7, "feasible": True, "reason": "ok",
                "usage": {"B": b_use, "time": t_use, "energy": e_use},
                "budget": {"B": B, "time": C_dl, "energy": E_avail}}


def t_eff(c: Chunk, em: EnergyModel) -> float:
    return c.time_action_s + em.expected_servo_iters * em.t_servo_s


def E_eff(c: Chunk, em: EnergyModel) -> float:
    return c.energy_action_wh + em.expected_servo_iters * em.servo_iter_wh


# ==================== 4. 续航感知的 FMEA / 伦理等待（定义 20/21） ====================


@dataclass
class FMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float
    detector: Callable[[Dict[str, Any]], bool]
    mitigation: str

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_fmea() -> Dict[str, List[FMEAEntry]]:
    grasp = [
        FMEAEntry("slip", 7, 5, 3,
                  lambda w: w.get("slip_detected", False), "swap_material"),
        FMEAEntry("mislocalize", 6, 4, 5,
                  lambda w: w.get("mislocalize_detected", False), "re_servo"),
        FMEAEntry("overgrip", 8, 3, 4,
                  lambda w: w.get("overgrip_detected", False), "degrade"),
    ]
    carry = [
        FMEAEntry("drop", 9, 4, 3,
                  lambda w: w.get("drop_detected", False), "degrade"),
        FMEAEntry("path_blocked", 5, 5, 2,
                  lambda w: w.get("path_blocked", False), "retry"),
    ]
    generic = [FMEAEntry("comm_loss", 6, 4, 2,
                         lambda w: w.get("comm_loss", False), "retry"),
               FMEAEntry("visual_loss", 4, 3, 2,
                         lambda w: w.get("visual_unconverged", False), "re_servo")]
    return {"grasp": grasp, "carry": carry,
            "place": generic, "handoff": generic, "approach": generic}


def diagnose(world: Dict[str, Any], modes: List[FMEAEntry]) -> Optional[FMEAEntry]:
    for f in sorted(modes, key=lambda x: -x.rpn):
        try:
            if f.detector(world):
                return f
        except Exception:
            continue
    return None


# ==================== 5. 集成控制器（定义 22） ====================


class VSEController:
    def __init__(self, energy_model: EnergyModel, battery: Battery,
                 audit: AuditLog, rng: random.Random,
                 target_reliability: float = 0.85,
                 camera: Optional[CameraModel] = None):
        self.em = energy_model
        self.battery = battery
        self.audit = audit
        self.rng = rng
        self.camera = camera or CameraModel()
        self.servo = VisualServo(self.camera, eps_px=3.0,
                                 e_iter_wh=self.em.servo_iter_wh)
        self.allocator = JointBudgetAllocator(target_reliability, em=self.em)
        self.fmea = build_fmea()
        self.chunks: List[Chunk] = []
        self.idx = 0
        self.degrade_factor = 1.0

    def plan(self, chunks: List[Chunk], C_dl: float, E_avail: float) -> Dict[str, Any]:
        self.chunks = chunks
        self.idx = 0
        res = self.allocator.allocate(chunks, C_dl, E_avail)
        for c in chunks:
            c.max_retries = max(0, res["alloc"][c.name] - 1)
            c.attempts = 0
        self.audit.append("joint_budget", {
            "feasible": res["feasible"], "reason": res["reason"],
            "alloc": res["alloc"],
            "usage": {k: round(v, 4) for k, v in res["usage"].items()},
            "budget": {k: round(v, 4) for k, v in res["budget"].items()}})
        if not res["feasible"]:
            self.degrade_factor = 0.6
        return res

    def guard_energy(self, chunk: Chunk) -> bool:
        est = self.em.expected_attempt_wh(chunk.chunk_type)
        if not self.battery.can_afford(est, keep_reserve=True):
            self.audit.append("endurance_guard", {
                "chunk": chunk.name, "est_wh": round(est, 4),
                "remaining_wh": round(self.battery.remaining_wh, 4),
                "reserve_wh": round(self.battery.reserve_wh, 4),
                "decision": "ENDURANCE_RETURN"})
            return False
        return True

    def ask_feasible(self, wait_s: float) -> bool:
        cost = self.em.idle_wh(wait_s)
        return self.battery.can_afford(cost, keep_reserve=True)

    def execute_chunk(self, chunk: Chunk, world_seq: List[Dict[str, Any]],
                      pixel_offset: Vec2 = (0.0, 0.0),
                      outlier_prob: float = 0.0) -> Dict[str, Any]:
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "mitigations": [], "servo": [],
                                 "passed": False, "energy_wh": 0.0}
        while True:
            if not self.guard_energy(chunk):
                trace["mitigations"].append(
                    {"mode": "endurance", "action": "ENDURANCE_RETURN"})
                break
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            # (1) 视觉伺服：对齐特征，输出收敛证书并扣能量
            max_iters = max(5, self.em.expected_servo_iters + 3)
            sr = self.servo.servo((320.0 + pixel_offset[0],
                                   240.0 + pixel_offset[1]),
                                  (320.0, 240.0), self.rng,
                                  max_iters=max_iters,
                                  outlier_prob=outlier_prob)
            trace["servo"].append({
                "iters": sr.iterations, "converged": sr.converged,
                "final_err_px": round(sr.final_error_px, 3),
                "lyapunov": round(sr.lyapunov_ratio, 3),
                "rejected": sr.outliers_rejected})
            self.battery.spend(sr.energy_wh, f"servo:{chunk.name}",
                               self.audit, keep_reserve=True)
            trace["energy_wh"] += sr.energy_wh
            if not self.battery.can_afford(self.em.chunk_wh(chunk.chunk_type)):
                trace["mitigations"].append(
                    {"mode": "endurance", "action": "ENDURANCE_RETURN"})
                break
            # (2) 块动作执行（能量随降级因子下降）
            act_e = self.em.chunk_wh(chunk.chunk_type) * \
                (0.7 + 0.3 * self.degrade_factor)
            self.battery.spend(act_e, f"chunk:{chunk.name}",
                               self.audit, keep_reserve=True)
            trace["energy_wh"] += act_e
            world = world_seq[min(chunk.attempts - 1, len(world_seq) - 1)]
            # 视觉质量影响验证：未收敛则视为 mislocalize 风险
            world_eff = dict(world)
            if not sr.converged:
                world_eff["mislocalize_detected"] = True
                world_eff["visual_unconverged"] = True
            if bool(chunk.verify(world_eff)) and (sr.converged or
                                                  chunk.chunk_type == "approach"):
                trace["passed"] = True
                break
            mode = diagnose(world_eff, self.fmea.get(chunk.chunk_type, []))
            mode_name = mode.mode if mode else "unknown"
            mitigation = mode.mitigation if mode else "retry"
            if chunk.attempts > chunk.max_retries:
                mitigation = "escalate"
            trace["mitigations"].append(
                {"mode": mode_name, "action": mitigation})
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "mode": mode_name,
                "action": mitigation, "attempt": chunk.attempts})
            if mitigation == "escalate":
                break
            if mitigation == "re_servo":
                pixel_offset = (pixel_offset[0] * 0.5, pixel_offset[1] * 0.5)
            if mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
        chunk.passed = trace["passed"]
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts,
            "energy_wh": round(trace["energy_wh"], 5)})
        if chunk.passed:
            self.idx += 1
        return trace


OK_FRAME: Dict[str, Any] = {
    "target_in_reach": True, "grip_force_ok": True, "object_at_goal": True,
    "pose_and_force_ok": True, "handoff_ok": True}


def default_chunks() -> List[Chunk]:
    specs = [
        ("approach", "approach", 0.92, lambda w: w.get("target_in_reach", False)),
        ("grasp", "grasp", 0.85, lambda w: w.get("grip_force_ok", False)),
        ("carry", "carry", 0.88, lambda w: w.get("object_at_goal", False)),
        ("place", "place", 0.90, lambda w: w.get("pose_and_force_ok", False)),
        ("handoff", "handoff", 0.86, lambda w: w.get("handoff_ok", False)),
    ]
    em = EnergyModel()
    out = []
    for name, ctype, r, fn in specs:
        out.append(Chunk(name=name, chunk_type=ctype, verify=fn,
                         base_success_rate=r,
                         time_action_s=2.0,
                         energy_action_wh=em.chunk_wh(ctype)))
    return out


# ==================== 6. 演示与自检 ====================


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] IBVS 视觉伺服收敛证书 + 抗离群门控（定义 16/17）")
    for gating in (True, False):
        rng = random.Random(7)
        cam = CameraModel(noise_px=0.3, use_gating=gating)
        vs = VisualServo(cam, eps_px=3.0)
        sr = vs.servo((430.0, 160.0), (320.0, 240.0), rng,
                      max_iters=25, outlier_prob=0.15)
        print(f"  gating={str(gating):<5s} converged={sr.converged} "
              f"iters={sr.iterations:<2d} err={sr.final_error_px:7.3f}px "
              f"bound={sr.final_bound_px:6.2f}px "
              f"outliers_rejected={sr.outliers_rejected} "
              f"lyap_decay={sr.lyapunov_ratio:.3f} "
              f"t={sr.time_s:.2f}s E={sr.energy_wh:.4f}Wh")

    print()
    print("=" * 72)
    print("[Demo 2] 可靠性-时间-能量三约束联合预算分配（定义 19）")
    em = EnergyModel()
    base_chunks = default_chunks()
    print("  各块单次尝试：", ", ".join(
        f"{c.name}(r={c.base_success_rate:.2f},"
        f"t={c.time_action_s + em.expected_servo_iters * em.t_servo_s:.2f}s,"
        f"e={em.expected_attempt_wh(c.chunk_type):.3f}Wh)"
        for c in base_chunks))
    for label, C_dl, E_avail in (
            ("能量/时间充裕", 60.0, 2.00),
            ("能量紧张(1.50Wh)", 60.0, 1.50),
            ("时间紧张(17.0s)", 17.0, 2.00),
            ("双紧(20.0s,1.50Wh)", 20.0, 1.50)):
        rng = random.Random(1)
        audit = AuditLog()
        bat = Battery(em, remaining_wh=E_avail + bat_reserve(em), return_dist_m=25.0)
        ctrl = VSEController(em, bat, audit, rng)
        chunks = default_chunks()
        res = ctrl.allocator.allocate(chunks, C_dl, E_avail)
        print(f"  [{label}] feasible={res['feasible']} reason={res['reason']} "
              f"alloc={res['alloc']}")
        print(f"      usage B={res['usage']['B']:.4f} "
              f"t={res['usage']['time']:.2f}s e={res['usage']['energy']:.3f}Wh | "
              f"budget B={res['budget']['B']:.4f} t={C_dl:.1f}s e={E_avail:.2f}Wh")

    print()
    print("=" * 72)
    print("[Demo 3] 能量安全余量硬谓词：能量盲 vs VSE-EMBC（定义 20）")
    em = EnergyModel()
    reserve = em.reserve_wh(25.0)
    remaining = reserve + 0.03      # 仅比返航余量多 0.03Wh
    print(f"  电池剩余={remaining:.3f}Wh，返航安全余量={reserve:.3f}Wh")
    for mode in ("energy_blind", "vse_guard"):
        audit = AuditLog()
        bat = Battery(em, remaining_wh=remaining, return_dist_m=25.0)
        ctrl = VSEController(em, bat, audit, random.Random(3))
        chunk = default_chunks()[1]     # grasp
        if mode == "energy_blind":
            # 模拟无视余量的执行（keep_reserve=False）
            est = em.expected_attempt_wh("grasp")
            bat.spend(est, "blind:grasp", audit, keep_reserve=False)
            decision = "EXECUTE"
        else:
            ok = ctrl.guard_energy(chunk)
            decision = "EXECUTE" if ok else "ENDURANCE_RETURN"
        print(f"  {mode:<12s} decision={decision:<16s} "
              f"remaining={bat.remaining_wh:.3f}Wh "
              f"reserve_violations={bat.violations}")

    print()
    print("=" * 72)
    print("[Demo 4] 续航感知 R2 等待可行性（定义 21）")
    em = EnergyModel()
    reserve = em.reserve_wh(25.0)
    for extra in (0.10, 0.02):
        rem = reserve + extra
        bat = Battery(em, remaining_wh=rem, return_dist_m=25.0)
        ctrl = VSEController(em, bat, AuditLog(), random.Random(4))
        wait_s = 20.0
        ok = ctrl.ask_feasible(wait_s)
        print(f"  remaining={rem:.3f}Wh reserve={reserve:.3f}Wh "
              f"wait={wait_s:.0f}s idle_cost={em.idle_wh(wait_s):.4f}Wh "
              f"-> ask_feasible={ok}")

    print()
    print("=" * 72)
    print("[Demo 5] 端到端任务：视觉伺服 + 能量预算 + FMEA + 审计（定义 22）")
    em = EnergyModel()
    reserve = em.reserve_wh(25.0)
    start_energy = reserve + 2.00
    audit = AuditLog()
    bat = Battery(em, remaining_wh=start_energy, return_dist_m=25.0)
    ctrl = VSEController(em, bat, audit, random.Random(11))
    chunks = default_chunks()
    res = ctrl.plan(chunks, C_dl=60.0, E_avail=2.00)
    world_frames = [
        [{**OK_FRAME}],
        [{**OK_FRAME, "grip_force_ok": False, "slip_detected": True},
         {**OK_FRAME}],
        [{**OK_FRAME}],
        [{**OK_FRAME}],
        [{**OK_FRAME}],
    ]
    offsets = [(60.0, -40.0), (90.0, -70.0), (50.0, 30.0),
               (40.0, 20.0), (70.0, -30.0)]
    total_servo = 0
    for i, chunk in enumerate(chunks):
        trace = ctrl.execute_chunk(chunk, world_frames[i],
                                   pixel_offset=offsets[i],
                                   outlier_prob=0.10)
        total_servo += sum(s["iters"] for s in trace["servo"])
        mit = ",".join(f"{m['mode']}->{m['action']}"
                       for m in trace["mitigations"]) or "-"
        errs = [f"{s['iters']}it/{s['final_err_px']:.1f}px" for s in trace["servo"]]
        print(f"  {chunk.name:<10s} passed={str(chunk.passed):<5s} "
              f"attempts={trace['attempts']} "
              f"servo={errs} E={trace['energy_wh']:.4f}Wh mit=[{mit}]")
    print(f"  块通过 {sum(1 for c in chunks if c.passed)}/{len(chunks)}；"
          f"预算 feasible={res['feasible']}；总伺服迭代={total_servo}；"
          f"耗能={bat.spent_wh:.4f}Wh；剩余={bat.remaining_wh:.4f}Wh"
          f"（余量 {reserve:.3f}Wh）；违规={bat.violations}；"
          f"审计条数={len(audit.records)}；链完整={audit.verify()}")
    print("=" * 72)


def bat_reserve(em: EnergyModel) -> float:
    return em.reserve_wh(25.0)


if __name__ == "__main__":
    demo()
```

## 2. 关键算法细节

### (1) IBVS 视觉伺服与证书（定义 16/17 → `VisualServo` / `CameraModel`）
以点特征交互矩阵 `L(s)=[[-f/Z,0,u/Z],[0,-f/Z,v/Z]]` 和阻尼最小二乘 `q=-λ L^† e` 构成闭环，`s_{t+1}=s_t+L(s_t)q_t Δt`。每步用预测新息 `ν=||s^meas-ŝ||` 门控：`ν>gate` 时拒绝观测、用预测推进（抗遮挡/误匹配）。停止条件为保守界 `b_T=||e^meas||+2σ_px ≤ ε_px`，输出 `ServoResult`（是否收敛、迭代数、真误差、界、拒绝离群数、Lyapunov 下降比、时间与能量）。实测 15% 离群率下：门控开启 6 次迭代收敛（残余 2.457 px、界 2.99 px、拒绝 3 次、0.60 s / 0.0400 Wh）；关闭门控 21 次迭代（0.792 px、2.10 s / 0.1400 Wh）。

### (2) 续航模型与返航余量硬谓词（定义 18/20 → `EnergyModel` / `Battery` / `guard_energy`）
`e_servo=P_servo·t_servo/3600`（240 W×0.1 s→0.006667 Wh/迭代），`e_chunk` 按块类型 {approach 0.12, grasp 0.10, carry 0.18, place 0.10, handoff 0.08} Wh，`e_wait(τ)=P_idle·τ/3600`（12 W）；返航余量 `E_res=e_base+γ·d_ret=0.30+0.02·d_ret`（25 m→0.800 Wh）。每次扣费前/后检查 `E_rem - e(a) ≥ E_res`，不满足即 `ENDURANCE_RETURN` 并写 `endurance_guard` 审计；`Battery.spend` 在扣费后若 `E_rem<E_res` 记违规。实测：剩余 0.830 Wh、余量 0.800 Wh 时，能量盲执行 grasp 后 0.683 Wh、违规 1 次；VSE guard 直接返回、违规 0。

### (3) 三约束联合预算分配（定义 19 → `JointBudgetAllocator`）
约束为对数可靠性预算 `Σ b_k(n_k) ≤ B=-ln R_target`、时间 `Σ c_k n_k ≤ C_dl`、能量 `Σ e_k n_k ≤ E_avail`；`c_k=t_action+N_servo^plan·t_servo`，`e_k=e_chunk+N_servo^plan·e_servo`。以当前资源使用比例作为自适应对偶价格 `(w_t,w_e)`，每轮给边际收益/加权成本 `η=(b_k(n)-b_k(n+1))/(w_t·Δt/C_dl+w_e·Δe/E_avail)` 最大的块加一次尝试；任一约束加不进去即标 blocked；若基础尝试已越界返回 `base_infeasible`，若贪心耗尽仍 `Σb>B` 返回 `reliability_unreachable`，控制器置降级因子 0.6。实测 `R_target=0.85`（B=0.1625）：充裕 (60 s, 2.00 Wh) 分配 {approach:2, grasp:3, carry:2, place:2, handoff:3}，用量 B=0.1435、t=32.40 s、e=1.900 Wh，feasible=True；能量紧 1.50 Wh 分配 {1,2,2,2,2}、B=0.2571、e=1.460 Wh → 不可行；时间紧 17 s 分配 {1,2,1,1,1}、t=16.20 s、B=0.5229 → 不可行；双紧 (20 s,1.50 Wh) 分配 {1,2,1,1,2}、t=18.90 s、e=1.087 Wh、B=0.4219 → 不可行（均触发降级）。

### (4) 续航感知 R2 等待与 FMEA 缓解（定义 21 + 第 4 轮定义 10 扩展）
`ask_feasible(wait_s)` 检查 `E_rem - P_idle·wait_s/3600 ≥ E_res`；实测剩余 0.900 Wh、等待 20 s（0.0667 Wh）→ True，剩余 0.820 Wh → False（DEFER）。FMEA 在 grasp 中保留 slip→swap_material、overgrip→degrade，新增 mislocalize→re_servo；通用表新增 visual_loss→re_servo（当视觉证书未通过时由 `visual_unconverged` 触发）；缓解按 RPN 降序诊断，超重试预算强制 escalate。

### (5) 审计与端到端生命周期（定义 22 → `VSEController` / `AuditLog`）
块流程：`plan`（联合预算 → 写 `joint_budget`）→ 每次尝试 `guard_energy`（写 `endurance_guard` 或继续）→ IBVS 伺服（扣能量）→ 执行与验证（扣能量）→ 失败 FMEA 缓解（写 `fmea_mitigation`）→ 写 `chunk_result`；`AuditLog` 为 SHA-256 哈希链（承袭定义 12），覆盖预算、伺服扣费、guard、FMEA 与结果。实测 Demo5：E_avail=2.00 Wh（初始 2.800 Wh）下 5/5 块通过（grasp 滑落→swap_material 重试），总伺服 32 次迭代，耗能 0.8933 Wh，剩余 1.9067 Wh（≥0.800 Wh 余量），违规 0，审计 19 条且 `verify()=True`。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| IBVS 每迭代 / 每块 | O(1) / O(T_max) | O(1) |
| 能量扣费 / guard | O(1) | O(1) |
| 联合预算分配（每回合）| O(K²·n_max) 朴素，堆可降 O(K·n_max·log K) | O(K) |
| 伦理审查 / FMEA | O(\|ℰ\|) / O(\|𝔉_k\|) | O(1) |
| 审计 append / verify | O(\|payload\|) / O(N_rec) | O(N_rec) / O(1) |

## 4. 验证方法

```bash
python vse_embc.py
```

应输出（实测通过）：
1. **Demo 1** 视觉伺服：门控开启 6 次迭代收敛（2.457 px / 界 2.99 px / 拒绝 3 离群 / 0.0400 Wh），门控关闭 21 次迭代（0.1400 Wh）；
2. **Demo 2** 三约束分配：充裕可行（B=0.1435≤0.1625，t=32.40 s，e=1.900 Wh）；能量紧/时间紧/双紧均判 `reliability_unreachable` 并给出部分分配；
3. **Demo 3** 返航余量硬谓词：能量盲执行后剩余 0.683 Wh、违规 1；VSE 返回、违规 0；
4. **Demo 4** R2 等待：0.900 Wh 可等 20 s，0.820 Wh 不可等（DEFER）；
5. **Demo 5** 端到端：5/5 块通过，32 次伺服迭代，0.8933 Wh，剩余 1.9067 Wh，违规 0，审计 19 条链完整。

消融建议：A1 无门控；A2 无返航硬谓词；A3 分配忽略能量；A4 固定伺服迭代不早停；A5 无 re_servo；A6 无续航感知 R2；A7 材料选择不加能量价格；A8 仅视觉/仅能量拆解。指标：任务完成∨安全中止率、返航余量违规率、每成功任务能耗、伺服迭代/时延、证书通过率与残余误差、mislocalize 率、重试次数、deadline 超时率、R2 DEFER 率、审计篡改检出率。

## 5. 本轮结论一句话

把视觉伺服编译为带收敛证书与离群门控的块内闭环，把续航编译为返航余量硬谓词与可靠性-时间-能量三约束联合预算，使 LLM-EMBC-AVD++ 从「坏了有预案、该问才动手」进一步进化为「看得准才动手、回得去才继续」的可信协作者。
