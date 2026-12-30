#!/usr/bin/env python3
"""GAIP-EMBC: Gazebo-Assisted Interaction-Personalized Embodied Multi-modal
Behavioral Controller.

承袭第 4 轮 ERIM-EMBC 的可信块生命周期（可靠性预算 / FMEA / 伦理硬谓词 /
哈希链审计），新增两条主线：
  1) 个性化交互：用户偏好以高斯信念保存，经「不对称安全投影」编译为执行参数；
     个性化只能在安全地板内改变行为，永不放松硬安全/伦理约束；主动询问用
     VOI（期望信息增益 × 风险权重 - 时间成本）决定，仅在同意下学习。
  2) Gazebo 数字孪生：候选块先在域随机化的 Gazebo 等价物理集合中做 K 次
     roll-out，得到带下置信界的证书；真实执行后的残差经 CUSUM / EWMA 估计
     sim2real gap，动态降低孪生可信权重 w，并以可信度加权 Beta 后验重新校准
     块可靠性 r_k，使证书、预算与安全包络随域差距一起收缩。

零第三方依赖；`python gaip_embc.py` 可直接运行并通过全部自检。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

# ==================== 0. 基础工具 ====================


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(obj: Any, n: int = 16) -> str:
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()[:n]


# ==================== 1. 哈希链审计（承袭 ERIM 定义 12） ====================


class AuditChain:
    """append-only 哈希链；payload 只存必要决策证据，不存原始个人偏好。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any], reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = hashlib.sha256(canonical(rec).encode("utf-8")).hexdigest()
        self.records.append(rec)
        self.hashes.append(h)
        return h

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev:
                return False
            if hashlib.sha256(canonical(rec).encode("utf-8")).hexdigest() != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 2. 个性化档案与隐私守卫（定义 16） ====================


@dataclass
class DimBelief:
    """一维高斯偏好信念 N(mu, sigma^2)，反馈为带噪目标值。"""
    name: str
    mu: float
    sigma: float
    lo: float
    hi: float
    default: float
    sigma0: float
    obs_noise: float
    n: int = 0

    def uncertainty_norm(self) -> float:
        return clamp(self.sigma / self.sigma0, 0.0, 1.0)

    def update(self, y: float, consent: bool = True) -> bool:
        if not consent:
            return False
        y = clamp(y, self.lo, self.hi)
        tau_prior = 1.0 / max(self.sigma ** 2, 1e-9)
        tau_obs = 1.0 / max(self.obs_noise ** 2, 1e-9)
        tau = tau_prior + tau_obs
        self.mu = clamp((tau_prior * self.mu + tau_obs * y) / tau, self.lo, self.hi)
        self.sigma = max(0.02, math.sqrt(1.0 / tau))
        self.n += 1
        return True


class PrivacyGuard:
    """白名单维度 + 受保护属性拒绝 + 可撤销同意的最小化画像守卫。"""
    ALLOWED = {"speed", "distance", "force", "verbosity"}
    PROTECTED = {"age", "gender", "race", "ethnicity", "religion", "disability",
                 "health", "income", "nationality"}

    def __init__(self, salt: str = "gaip-v1") -> None:
        self.salt = salt
        self.rejected_keys: List[str] = []

    def hash_user_id(self, raw_id: str) -> str:
        return "u_" + hashlib.sha256((self.salt + ":" + raw_id).encode()).hexdigest()[:12]

    def filter_feedback(self, feedback: Dict[str, float]) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for k, v in feedback.items():
            if k in self.PROTECTED or k not in self.ALLOWED:
                if k not in self.rejected_keys:
                    self.rejected_keys.append(k)
                continue
            out[k] = float(v)
        return out


@dataclass
class InteractionProfile:
    user_hash: str
    consent: bool
    dims: Dict[str, DimBelief]
    version: int = 0

    @classmethod
    def default(cls, user_hash: str, consent: bool = True) -> "InteractionProfile":
        dims = {
            "speed": DimBelief("speed", 0.50, 0.25, 0.20, 1.20, 0.50, 0.25, 0.15),
            "distance": DimBelief("distance", 0.85, 0.20, 0.40, 1.60, 0.85, 0.20, 0.12),
            "force": DimBelief("force", 0.40, 0.12, 0.15, 1.00, 0.40, 0.12, 0.08),
            "verbosity": DimBelief("verbosity", 0.50, 0.35, 0.00, 1.00, 0.50, 0.35, 0.20),
        }
        return cls(user_hash, consent, dims, version=0)

    def profile_digest(self) -> str:
        return digest({"user": self.user_hash, "v": self.version,
                       "consent": self.consent,
                       "mu": {k: round(d.mu, 4) for k, d in self.dims.items()},
                       "sigma": {k: round(d.sigma, 4) for k, d in self.dims.items()}}, 12)

    def mean_uncertainty(self) -> float:
        return sum(d.uncertainty_norm() for d in self.dims.values()) / len(self.dims)


# ==================== 3. 不对称安全投影（定义 17） ====================


@dataclass
class Envelope:
    speed_max: float
    distance_min: float
    force_max: float


@dataclass
class EffectiveParams:
    speed: float
    distance: float
    force: float
    verbosity: float

    def as_dict(self) -> Dict[str, float]:
        return {"speed": round(self.speed, 4), "distance": round(self.distance, 4),
                "force": round(self.force, 4), "verbosity": round(self.verbosity, 4)}


def compute_envelope(profile: InteractionProfile, ctx: Dict[str, Any],
                     twin_trust: float, shrink: float = 1.0,
                     affect_speed_cap: float = 1.0) -> Envelope:
    """安全地板：随上下文、画像不确定度、孪生可信度与 CUSUM 告警单向收紧。"""
    u = profile.mean_uncertainty()
    twin_factor = 0.70 + 0.30 * clamp(twin_trust, 0.0, 1.0)
    v_base = 0.90
    if ctx.get("human_near", False):
        v_base = min(v_base, 0.60)
    if ctx.get("fragile", False):
        v_base = min(v_base, 0.60)
    if ctx.get("valuable_nearby", False):
        v_base = min(v_base, 0.75)
    v_max = v_base * (1.0 - 0.25 * u) * twin_factor * shrink * affect_speed_cap

    r_base = 0.70 if ctx.get("human_near", False) else 0.50
    if ctx.get("fragile", False):
        r_base += 0.05
    r_min = r_base + 0.25 * u + 0.20 * (1.0 - clamp(twin_trust, 0.0, 1.0)) \
        + (1.0 - shrink) * 0.50

    f_base = 0.65
    if ctx.get("human_near", False):
        f_base = min(f_base, 0.50)
    if ctx.get("fragile", False):
        f_base = min(f_base, 0.50)
    if ctx.get("valuable_nearby", False):
        f_base = min(f_base, 0.55)
    f_max = (f_base - 0.10 * u) * (0.80 + 0.20 * clamp(twin_trust, 0.0, 1.0)) \
        * (0.80 + 0.20 * shrink)
    return Envelope(max(0.05, v_max), r_min, max(0.05, f_max))


def project_safe(profile: InteractionProfile, env: Envelope,
                 z: float = 1.0) -> EffectiveParams:
    """不对称投影：速度/力取悲观上界并夹到安全地板上限，距离取下界并夹到地板下限。
    不变式：对任意偏好 μ、σ，结果恒落在 Envelope 内（个性化只收紧不放松）。"""
    d = profile.dims
    speed = min(env.speed_max, d["speed"].mu + z * d["speed"].sigma)
    distance = max(env.distance_min, d["distance"].mu - z * d["distance"].sigma)
    force = min(env.force_max, d["force"].mu + z * d["force"].sigma)
    verbosity = clamp(d["verbosity"].mu, 0.0, 1.0)
    return EffectiveParams(speed, distance, force, verbosity)


# ==================== 4. Gazebo 等价物理集合与证书（定义 18） ====================


@dataclass
class World:
    friction: float
    mass: float
    latency: float
    noise: float
    human_motion: float


@dataclass
class Outcome:
    success: bool
    unsafe: bool
    mode: str
    duration: float


class PhysicsSurrogate:
    """与 Gazebo/SDF 世界参数一一对应的轻量物理替代模型。
    真实部署中由 gz sim 并行 worker 用同一参数采样执行；此处保证零依赖可复现。"""

    def __init__(self, seed: int = 1,
                 friction: Tuple[float, float] = (0.35, 0.85),
                 mass: Tuple[float, float] = (0.25, 1.00),
                 latency: Tuple[float, float] = (0.02, 0.15),
                 noise: Tuple[float, float] = (0.00, 0.04),
                 human_motion: Tuple[float, float] = (0.0, 1.0)) -> None:
        self.rng = random.Random(seed)
        self.ranges = {"friction": friction, "mass": mass, "latency": latency,
                       "noise": noise, "human_motion": human_motion}
        self.dr_scale = 1.0

    def sample_world(self, rng: random.Random) -> World:
        r = self.ranges
        s = self.dr_scale
        def draw(key: str) -> float:
            lo, hi = r[key]
            mid = 0.5 * (lo + hi)
            return mid + (rng.uniform(lo, hi) - mid) * s
        return World(draw("friction"), draw("mass"), draw("latency"),
                     draw("noise"), clamp(draw("human_motion"), 0.0, 1.0))

    def simulate(self, chunk_type: str, p: EffectiveParams, w: World,
                 ctx: Dict[str, Any], rng: random.Random) -> Outcome:
        speed = p.speed
        # 不确定性下的动态误差：速度 x 延迟 + 传感器噪声
        kin_err = 0.015 * speed * (1.0 + 5.0 * w.latency) + 0.20 * w.noise * speed
        actual_dist = p.distance - 0.08 * speed - 0.10 * w.human_motion
        proxemic = ctx.get("human_near", False) and actual_dist < 0.55
        too_fast = ctx.get("fragile", False) and speed > 0.60
        overforce = (ctx.get("fragile", False) and p.force > 0.55) or \
                    (ctx.get("valuable_nearby", False) and p.force > 0.60)
        hold_need = 0.16 + 0.30 * w.mass * (1.0 - 0.40 * w.friction)
        slip = p.force < hold_need
        thr = {"approach": 0.040, "grasp": 0.035, "carry": 0.045,
               "place": 0.032, "handoff": 0.036}.get(chunk_type, 0.036)
        misaligned = kin_err > thr
        duration = p.distance / max(0.15, speed) + w.latency + 0.25
        deadline = ctx.get("deadline", 6.0)
        timeout = duration > deadline
        if proxemic or too_fast or overforce:
            mode = "too_close" if proxemic else ("too_fast" if too_fast else "overforce")
            return Outcome(False, True, mode, duration)
        if slip:
            mode = "slip" if chunk_type != "carry" else "drop"
            return Outcome(False, False, mode, duration)
        if misaligned:
            return Outcome(False, False, "misaligned", duration)
        if timeout:
            return Outcome(False, False, "timeout", duration)
        return Outcome(True, False, "none", duration)


@dataclass
class Certificate:
    chunk_type: str
    params: EffectiveParams
    profile_version: int
    k: int
    p_hat: float
    lcb: float
    unsafe: int
    certified: bool
    seed_salt: int
    cert_digest: str
    reason: str = "ok"

    def to_audit(self) -> Dict[str, Any]:
        return {"chunk_type": self.chunk_type, "params": self.params.as_dict(),
                "profile_ver": self.profile_version, "k": self.k,
                "p_hat": round(self.p_hat, 4), "lcb": round(self.lcb, 4),
                "unsafe": self.unsafe, "certified": self.certified,
                "digest": self.cert_digest, "reason": self.reason}


class GazeboCertifier:
    """在域随机化物理集合上做 K 次 roll-out，输出带下置信界的哈希证书。"""

    def __init__(self, twin: PhysicsSurrogate, k: int = 300,
                 delta: float = 0.05, eps_cert: float = 0.15) -> None:
        self.twin = twin
        self.k = k
        self.delta = delta
        self.eps_cert = eps_cert

    def certify(self, chunk_type: str, params: EffectiveParams,
                ctx: Dict[str, Any], profile_version: int,
                seed_salt: int = 0) -> Certificate:
        seed_material = digest({"chunk": chunk_type, "p": params.as_dict(),
                                "ctx": {k: ctx[k] for k in sorted(ctx)
                                        if isinstance(ctx[k], (bool, int, float, str))},
                                "ver": profile_version, "salt": seed_salt}, 32)
        rng = random.Random(int(seed_material, 16))
        succ = 0
        unsafe = 0
        for _ in range(self.k):
            world = self.twin.sample_world(rng)
            out = self.twin.simulate(chunk_type, params, world, ctx, rng)
            succ += int(out.success)
            unsafe += int(out.unsafe)
        p_hat = succ / self.k
        lcb = max(0.0, p_hat - math.sqrt(math.log(2.0 / self.delta) / (2.0 * self.k)))
        certified = (unsafe == 0) and (lcb >= 1.0 - self.eps_cert)
        reason = "ok" if certified else ("unsafe" if unsafe else "low_lcb")
        cert_body = {"chunk": chunk_type, "params": params.as_dict(), "ver": profile_version,
                     "k": self.k, "p_hat": round(p_hat, 6), "lcb": round(lcb, 6),
                     "unsafe": unsafe, "salt": seed_salt, "delta": self.delta,
                     "eps": self.eps_cert}
        return Certificate(chunk_type, params, profile_version, self.k, p_hat,
                           lcb, unsafe, certified, seed_salt,
                           digest(cert_body, 16), reason)

    def certify_with_fallback(self, chunk_type: str, params: EffectiveParams,
                              ctx: Dict[str, Any], profile_version: int,
                              env: Envelope, attempts: int = 4
                              ) -> Tuple[Optional[Certificate], List[Certificate]]:
        history: List[Certificate] = []
        cand = params
        for t in range(attempts):
            cert = self.certify(chunk_type, cand, ctx, profile_version, seed_salt=t)
            history.append(cert)
            if cert.certified:
                return cert, history
            # 失败定向收紧：仍在安全地板内进一步保守化
            cand = EffectiveParams(
                speed=max(0.05, min(env.speed_max, cand.speed * 0.85)),
                distance=cand.distance + 0.08,
                force=max(0.05, min(env.force_max, cand.force * 0.90)),
                verbosity=cand.verbosity)
        return None, history


# ==================== 5. 孪生-现实一致性校准与可靠性后验（定义 19/20） ====================


class TwinCalibrator:
    """EWMA gap + CUSUM：监测真实结果与孪生预测的残差，输出可信权重 w。"""

    def __init__(self, alpha_g: float = 0.35, kappa: float = 0.35,
                 h: float = 0.80, g_scale: float = 0.60) -> None:
        self.alpha_g = alpha_g
        self.kappa = kappa
        self.h = h
        self.g_scale = g_scale
        self.gap = 0.0
        self.cusum = 0.0
        self.w = 1.0
        self.alarms = 0
        self.history: List[Dict[str, float]] = []

    def update(self, real_success: bool, p_hat: float) -> Tuple[bool, float]:
        y = 1.0 if real_success else 0.0
        e = y - p_hat
        self.gap = (1.0 - self.alpha_g) * self.gap + self.alpha_g * abs(e)
        self.cusum = max(0.0, self.cusum + abs(e) - self.kappa)
        alarm = self.cusum > self.h
        if alarm:
            self.alarms += 1
            self.cusum = 0.0
        self.w = clamp(1.0 - self.gap / self.g_scale, 0.05, 1.0)
        self.history.append({"e": round(e, 4), "gap": round(self.gap, 4),
                             "cusum": round(self.cusum, 4), "w": round(self.w, 4),
                             "alarm": alarm})
        return alarm, e


class ReliabilityPosterior:
    """可信度加权 Beta 后验：仿真伪计数 w*n_sim 随域差距增大而衰减。"""

    def __init__(self, alpha_prior: float = 2.0, beta_prior: float = 2.0,
                 n_sim_max: float = 20.0) -> None:
        self.alpha_prior = alpha_prior
        self.beta_prior = beta_prior
        self.n_sim_max = n_sim_max
        self.real_succ: Dict[str, float] = {}
        self.real_n: Dict[str, float] = {}
        self.last_sim: Dict[str, float] = {}

    def record_real(self, chunk_type: str, success: bool) -> None:
        self.real_succ[chunk_type] = self.real_succ.get(chunk_type, 0.0) + int(success)
        self.real_n[chunk_type] = self.real_n.get(chunk_type, 0.0) + 1.0

    def record_sim(self, chunk_type: str, p_hat: float) -> None:
        self.last_sim[chunk_type] = p_hat

    def r_post(self, chunk_type: str, w: float) -> float:
        p_sim = self.last_sim.get(chunk_type, 0.8)
        s = self.real_succ.get(chunk_type, 0.0)
        n = self.real_n.get(chunk_type, 0.0)
        a = self.alpha_prior + s + w * self.n_sim_max * p_sim
        b = self.beta_prior + (n - s) + w * self.n_sim_max * (1.0 - p_sim)
        return a / (a + b)


# ==================== 6. 主动询问（定义 21）与个性化 FMEA（定义 22） ====================


@dataclass
class QueryChoice:
    dim: Optional[str]
    voi: float
    eig: float
    cost: float
    reason: str


STAKE = {"speed": 1.0, "distance": 0.8, "force": 0.9, "verbosity": 0.30}
QUERY_COST = 0.18


def choose_query(profile: InteractionProfile, ask_feasible: bool = True,
                 cost: float = QUERY_COST) -> QueryChoice:
    if not profile.consent:
        return QueryChoice(None, 0.0, 0.0, cost, "no_consent")
    if not ask_feasible:
        return QueryChoice(None, 0.0, 0.0, cost, "infeasible_ask")
    best = QueryChoice(None, 0.0, 0.0, cost, "no_positive_voi")
    for name, d in profile.dims.items():
        eig = 0.5 * math.log(1.0 + (d.sigma ** 2) / (d.obs_noise ** 2))
        voi = STAKE[name] * eig - cost
        if voi > best.voi:
            best = QueryChoice(name, voi, eig, cost, "ask")
    return best


def apply_feedback(profile: InteractionProfile, feedback: Dict[str, float],
                   privacy: PrivacyGuard, audit: AuditChain) -> Dict[str, Any]:
    clean = privacy.filter_feedback(feedback)
    changed: List[str] = []
    if profile.consent:
        for dim, y in clean.items():
            if profile.dims[dim].update(y, consent=True):
                changed.append(dim)
    if changed:
        profile.version += 1
    payload = {"profile_hash": profile.user_hash, "version": profile.version,
               "dims": changed, "profile_digest": profile.profile_digest(),
               "consent": profile.consent,
               "rejected_keys": list(privacy.rejected_keys)}
    audit.append("profile_update", payload, reviewer="personalization")
    return {"changed": changed, "version": profile.version,
            "rejected": list(privacy.rejected_keys), "status": "updated" if changed else "frozen"}


INTERACTION_FMEA = {
    "too_close": ("expand_distance", lambda p, env: EffectiveParams(
        p.speed, p.distance + 0.10, p.force, p.verbosity)),
    "too_fast": ("slow_down", lambda p, env: EffectiveParams(
        max(0.05, p.speed * 0.80), p.distance, p.force, p.verbosity)),
    "misaligned": ("slow_down", lambda p, env: EffectiveParams(
        max(0.05, p.speed * 0.80), p.distance, p.force, p.verbosity)),
    "overforce": ("reduce_force", lambda p, env: EffectiveParams(
        p.speed, p.distance, max(0.05, p.force * 0.70), p.verbosity)),
    "slip": ("raise_grip", lambda p, env: EffectiveParams(
        p.speed, p.distance, min(env.force_max, p.force * 1.15), p.verbosity)),
    "drop": ("raise_grip", lambda p, env: EffectiveParams(
        p.speed, p.distance, min(env.force_max, p.force * 1.15), p.verbosity)),
    "timeout": ("shorten_style", lambda p, env: EffectiveParams(
        p.speed, p.distance, p.force, max(0.0, p.verbosity - 0.30))),
}


# ==================== 7. GAIP 控制器（端到端生命周期） ====================


class GAIPController:
    def __init__(self, profile: InteractionProfile, twin: PhysicsSurrogate,
                 real: Optional[PhysicsSurrogate] = None,
                 privacy: Optional[PrivacyGuard] = None,
                 cert_k: int = 300) -> None:
        self.profile = profile
        self.privacy = privacy or PrivacyGuard()
        self.audit = AuditChain()
        self.twin = twin
        self.real = real or twin
        self.certifier = GazeboCertifier(twin, k=cert_k)
        self.calibrator = TwinCalibrator()
        self.rel = ReliabilityPosterior()
        self.shrink = 1.0
        self.pain: Dict[str, float] = {}
        self.last_cert: Optional[Certificate] = None
        self.audit.append("genesis", {"profile_hash": profile.user_hash,
                                      "consent": profile.consent,
                                      "profile_ver": profile.version})

    def _pain_inc(self, key: str, w: float = 1.0) -> None:
        self.pain[key] = self.pain.get(key, 0.0) + w

    def preflight(self, chunk_type: str, ctx: Dict[str, Any],
                  ask_feasible: bool = True,
                  affect_speed_cap: float = 1.0,
                  auto_query: bool = True) -> Dict[str, Any]:
        """安全投影 → 可选主动询问 → Gazebo 认证 → 可靠性先验 → 硬伦理检查。"""
        # 硬伦理 E1：未同意的人体近旁接触动作直接拦截
        contact = chunk_type in {"grasp", "place", "handoff"}
        if contact and ctx.get("human_near", False) and not ctx.get("consent_confirmed", False):
            self._pain_inc("ethics:E1_block", 1.0)
            self.audit.append("ethics_block", {"chunk_type": chunk_type,
                                               "rule": "E1_unconsented_human_near"})
            return {"decision": "BLOCK", "reason": "E1", "certificate": None}

        env = compute_envelope(self.profile, ctx, self.calibrator.w, self.shrink,
                               affect_speed_cap)
        params = project_safe(self.profile, env)

        query_log: List[Dict[str, Any]] = []
        if auto_query:
            for _ in range(len(self.profile.dims)):
                q = choose_query(self.profile, ask_feasible)
                if q.dim is None:
                    query_log.append({"dim": None, "voi": round(q.voi, 3),
                                      "reason": q.reason})
                    break
                query_log.append({"dim": q.dim, "voi": round(q.voi, 3),
                                  "eig": round(q.eig, 3)})
                # 主动询问向用户请求当前维度的偏好（理想答复 = 真实偏好 + 噪声）
                self.audit.append("active_query", {
                    "dim": q.dim, "voi": round(q.voi, 3), "cost": q.cost,
                    "profile_ver": self.profile.version})
                # 本演示中由调用方/真实用户模型给出答复；无答复则保持默认
                break  # 每块最多一次主动询问，避免干扰代价叠加
            env = compute_envelope(self.profile, ctx, self.calibrator.w, self.shrink,
                                   affect_speed_cap)
            params = project_safe(self.profile, env)

        cert, history = self.certifier.certify_with_fallback(
            chunk_type, params, ctx, self.profile.version, env)
        self.audit.append("gazebo_certification", {
            "chunk_type": chunk_type, "trials": [c.to_audit() for c in history],
            "profile_ver": self.profile.version,
            "twin_w": round(self.calibrator.w, 4),
            "shrink": round(self.shrink, 4)})
        if cert is None:
            self._pain_inc(f"{chunk_type}:cert_failed", 1.0)
            return {"decision": "DEFER", "reason": "no_certified_params",
                    "env": env, "queries": query_log, "certificate": None}
        self.last_cert = cert
        self.rel.record_sim(chunk_type, cert.p_hat)
        r_k = self.rel.r_post(chunk_type, self.calibrator.w)
        self.audit.append("reliability_prior", {
            "chunk_type": chunk_type, "r_k": round(r_k, 4),
            "twin_w": round(self.calibrator.w, 4), "p_sim": round(cert.p_hat, 4),
            "n_real": self.rel.real_n.get(chunk_type, 0.0)})
        return {"decision": "EXECUTE", "params": cert.params, "env": env,
                "certificate": cert, "queries": query_log, "r_k": r_k,
                "twin_w": self.calibrator.w}

    def execute(self, chunk_type: str, pre: Dict[str, Any], ctx: Dict[str, Any],
                real_model: Optional[PhysicsSurrogate] = None,
                user_feedback: Optional[Dict[str, float]] = None,
                real_seed: int = 17) -> Dict[str, Any]:
        if pre.get("decision") != "EXECUTE":
            return {"success": False, "blocked": True, "mode": "blocked",
                    "decision": pre.get("decision")}
        model = real_model or self.real
        rng = random.Random(real_seed)
        world = model.sample_world(rng)
        out = model.simulate(chunk_type, pre["params"], world, ctx, rng)
        cert: Certificate = pre["certificate"]

        # 1) 孪生-现实残差更新
        alarm, _e = self.calibrator.update(out.success, cert.p_hat)
        if alarm:
            self.shrink = max(0.70, self.shrink * 0.85)
            self._pain_inc(f"sim_gap:{chunk_type}", 1.0)
            self.audit.append("sim_gap_alarm", {
                "chunk_type": chunk_type, "gap": round(self.calibrator.gap, 4),
                "w": round(self.calibrator.w, 4), "shrink": round(self.shrink, 4),
                "alarms": self.calibrator.alarms})

        # 2) 真实结果进入可靠性后验
        self.rel.record_real(chunk_type, out.success)
        r_k = self.rel.r_post(chunk_type, self.calibrator.w)

        # 3) 个性化反馈（同意门控 + 白名单过滤）
        feedback_result = None
        if user_feedback:
            feedback_result = apply_feedback(self.profile, user_feedback,
                                             self.privacy, self.audit)

        # 4) 失败时个性化 FMEA 缓解并写审计/痛点
        mitigation = None
        if not out.success:
            self._pain_inc(f"{chunk_type}:{out.mode}", 1.0)
            entry = INTERACTION_FMEA.get(out.mode)
            if entry:
                name, fn = entry
                env = pre["env"]
                new_params = fn(pre["params"], env)
                mitigation = {"mode": out.mode, "action": name,
                              "new_params": new_params.as_dict()}
                self._pain_inc(f"fmea:{name}", 0.5)
            self.audit.append("fmea_mitigation", {
                "chunk_type": chunk_type, "mode": out.mode,
                "success": out.success, "mitigation": mitigation})

        self.audit.append("chunk_result", {
            "chunk_type": chunk_type,
            "success": out.success, "unsafe": out.unsafe, "mode": out.mode,
            "params_digest": digest(pre["params"].as_dict(), 12),
            "cert_digest": cert.cert_digest,
            "profile_ver": self.profile.version,
            "twin_w": round(self.calibrator.w, 4),
            "r_k": round(r_k, 4)})
        return {"success": out.success, "unsafe": out.unsafe, "mode": out.mode,
                "duration": out.duration, "alarm": alarm,
                "twin_w": self.calibrator.w, "r_k": r_k,
                "mitigation": mitigation, "feedback": feedback_result,
                "cert_digest": cert.cert_digest,
                "params": pre["params"].as_dict()}


# ==================== 8. 演示与自检 ====================


def build_profile(consent: bool = True) -> InteractionProfile:
    return InteractionProfile.default("alice", consent=consent)


def demo_projection() -> None:
    print("=" * 74)
    print("[Demo 1] 不对称安全投影：个性化只能收紧，不能突破安全地板（定义 17）")
    ctx = {"human_near": True, "fragile": True, "valuable_nearby": True}
    # 一个偏好极快、极近、极用力的用户
    aggressive = InteractionProfile.default("aggressive", consent=True)
    aggressive.dims["speed"].mu, aggressive.dims["speed"].sigma = 1.20, 0.05
    aggressive.dims["distance"].mu, aggressive.dims["distance"].sigma = 0.40, 0.05
    aggressive.dims["force"].mu, aggressive.dims["force"].sigma = 1.00, 0.03
    env = compute_envelope(aggressive, ctx, twin_trust=1.0)
    p = project_safe(aggressive, env)
    print(f"  激进行为偏好(raw): speed=1.20 distance=0.40 force=1.00")
    print(f"  安全地板: v_max={env.speed_max:.3f} r_min={env.distance_min:.3f} f_max={env.force_max:.3f}")
    print(f"  投影后参数: {p.as_dict()}")
    ok = (p.speed <= env.speed_max + 1e-9 and p.distance >= env.distance_min - 1e-9
          and p.force <= env.force_max + 1e-9)
    print(f"  不变式 speed<=v_max & distance>=r_min & force<=f_max: {ok}")

    # 保守用户与自信用户：同地板内可保留个性差异
    gentle = InteractionProfile.default("gentle", consent=True)
    gentle.dims["speed"].mu, gentle.dims["speed"].sigma = 0.25, 0.03
    gentle.dims["distance"].mu, gentle.dims["distance"].sigma = 1.20, 0.03
    env_g = compute_envelope(gentle, ctx, twin_trust=1.0)
    pg = project_safe(gentle, env_g)
    print(f"  保守用户投影: {pg.as_dict()}（在相同安全地板内可更慢更远）")
    assert ok

    # 随机压力测试不变式
    rng = random.Random(42)
    violations = 0
    for _ in range(500):
        prof = InteractionProfile.default("rand", True)
        for d in prof.dims.values():
            d.mu = rng.uniform(d.lo, d.hi)
            d.sigma = rng.uniform(0.02, d.sigma0)
        e = compute_envelope(prof, ctx if rng.random() < 0.5 else {}, rng.uniform(0, 1))
        q = project_safe(prof, e)
        if not (q.speed <= e.speed_max + 1e-9 and q.distance >= e.distance_min - 1e-9
                and q.force <= e.force_max + 1e-9):
            violations += 1
    print(f"  500 次随机偏好压力测试不变式违反数: {violations}")
    assert violations == 0


def demo_gazebo_certification() -> None:
    print()
    print("=" * 74)
    print("[Demo 2] Gazebo 数字孪生认证：不安全参数被拒 → 回退收紧后取证（定义 18）")
    ctx = {"human_near": True, "fragile": True, "valuable_nearby": False,
           "consent_confirmed": True, "deadline": 6.0}
    twin = PhysicsSurrogate(seed=2026)
    certifier = GazeboCertifier(twin, k=300, delta=0.05, eps_cert=0.15)
    raw_bad = EffectiveParams(speed=1.10, distance=0.45, force=0.95, verbosity=0.5)
    bad = certifier.certify("grasp", raw_bad, ctx, profile_version=0, seed_salt=0)
    print(f"  原始激进参数: p_hat={bad.p_hat:.3f} lcb={bad.lcb:.3f} "
          f"unsafe={bad.unsafe} certified={bad.certified} reason={bad.reason}")

    profile = build_profile(consent=True)
    env = compute_envelope(profile, ctx, twin_trust=1.0)
    params = project_safe(profile, env)
    cert, history = certifier.certify_with_fallback("grasp", params, ctx, 0, env)
    for i, c in enumerate(history):
        print(f"  尝试 {i}: params={c.params.as_dict()} p_hat={c.p_hat:.3f} "
              f"lcb={c.lcb:.3f} unsafe={c.unsafe} certified={c.certified}")
    print(f"  最终证书 digest={cert.cert_digest} (K={cert.k}, LCB={cert.lcb:.3f})")
    assert not bad.certified and cert is not None and cert.certified


def demo_gap_recalibration() -> None:
    print()
    print("=" * 74)
    print("[Demo 3] Sim2Real 差距检测与可靠性重校准（定义 19/20）")
    twin = PhysicsSurrogate(seed=300)
    # 真实世界更滑、更慢、噪声更大（孪生未建模的域偏移）
    real = PhysicsSurrogate(seed=999, friction=(0.12, 0.35), mass=(0.50, 1.20),
                            latency=(0.12, 0.32), noise=(0.02, 0.10))
    profile = build_profile(consent=True)
    ctrl = GAIPController(profile, twin, real=real, cert_k=200)
    ctx = {"human_near": False, "fragile": False, "deadline": 6.0}
    pre = ctrl.preflight("grasp", ctx, auto_query=False)
    cert = pre["certificate"]
    p_hat = cert.p_hat
    print(f"  孪生证书 p_sim={p_hat:.3f}，初始 w={ctrl.calibrator.w:.2f}，"
          f"r_k={pre['r_k']:.4f}")
    # 固定参数证书、用真实世界重复执行 8 次，观察 CUSUM 与重校准
    states = []
    for i in range(8):
        res = ctrl.execute("grasp", pre, ctx, real_model=real, real_seed=100 + i)
        states.append(res)
        if res["alarm"]:
            print(f"  第 {i+1} 次真实执行: success={res['success']} → "
                  f"sim_gap_alarm! gap={ctrl.calibrator.gap:.3f}, "
                  f"w={ctrl.calibrator.w:.3f}, shrink={ctrl.shrink:.3f}, "
                  f"r_k={res['r_k']:.4f}")
    succ = sum(int(s["success"]) for s in states)
    print(f"  8 次真实结果: {succ}/8 成功；最终 gap={ctrl.calibrator.gap:.3f}, "
          f"w={ctrl.calibrator.w:.3f}, r_k={states[-1]['r_k']:.4f} "
          f"(初始 {pre['r_k']:.4f})；告警次数={ctrl.calibrator.alarms}")
    assert states[-1]["r_k"] < pre["r_k"] - 0.02
    assert ctrl.calibrator.alarms >= 1


def demo_active_query() -> None:
    print()
    print("=" * 74)
    print("[Demo 4] 主动个性化询问：VOI = 风险权重 × 信息增益 - 询问成本（定义 21）")
    profile = build_profile(consent=True)
    privacy = PrivacyGuard()
    audit = AuditChain()
    print(f"  初始画像不确定度={profile.mean_uncertainty():.3f}")
    asked: List[str] = []
    rng = random.Random(5)
    # 用户真实偏好：较快 0.85、较远 1.05、较软 0.30、话少 0.25
    truth = {"speed": 0.85, "distance": 1.05, "force": 0.30, "verbosity": 0.25}
    for step in range(10):
        q = choose_query(profile, ask_feasible=True)
        if q.dim is None:
            print(f"  第 {step+1} 轮: 无正 VOI（reason={q.reason}），停止询问")
            break
        y = clamp(truth[q.dim] + rng.gauss(0, 0.06), profile.dims[q.dim].lo,
                  profile.dims[q.dim].hi)
        asked.append(q.dim)
        res = apply_feedback(profile, {q.dim: y}, privacy, audit)
        print(f"  第 {step+1} 轮: 询问 {q.dim:<9s} VoI={q.voi:.3f} "
              f"EIG={q.eig:.3f} → 更新 v{res['version']} "
              f"μ={profile.dims[q.dim].mu:.3f} σ={profile.dims[q.dim].sigma:.3f}")
    print(f"  共询问 {len(asked)} 次（维度数 {len(profile.dims)}），"
          f"最终均值={ {k: round(d.mu, 3) for k, d in profile.dims.items()} }")
    # 隐私：受保护属性被拒
    res = apply_feedback(profile, {"gender": 1.0, "speed": 0.70}, privacy, audit)
    print(f"  隐私过滤: changed={res['changed']} rejected={res['rejected']}")
    # 撤回同意后冻结学习
    frozen = build_profile(consent=False)
    res2 = apply_feedback(frozen, {"speed": 0.9}, PrivacyGuard(), AuditChain())
    print(f"  未同意用户: status={res2['status']} version={res2['version']}")
    assert "gender" in res["rejected"] and res2["status"] == "frozen"
    assert len(asked) >= 2


def demo_end_to_end() -> None:
    print()
    print("=" * 74)
    print("[Demo 5] 端到端个性化交互：投影→询问→Gazebo 认证→执行/反馈→审计（定义 22）")
    privacy = PrivacyGuard()
    user_hash = privacy.hash_user_id("alice@example")
    profile = InteractionProfile.default(user_hash, consent=True)
    twin = PhysicsSurrogate(seed=77)
    real = PhysicsSurrogate(seed=88, latency=(0.02, 0.17), noise=(0.0, 0.05))
    ctrl = GAIPController(profile, twin, real=real, privacy=privacy, cert_k=250)
    ctx = {"human_near": True, "consent_confirmed": True, "fragile": True,
           "valuable_nearby": True, "deadline": 6.0}

    results: List[Dict[str, Any]] = []
    for idx, chunk in enumerate(["approach", "grasp", "carry", "place", "handoff"]):
        pre = ctrl.preflight(chunk, ctx, ask_feasible=True, auto_query=(idx == 0))
        if pre["decision"] != "EXECUTE":
            print(f"  {chunk:<9s} 决策={pre['decision']} reason={pre.get('reason')}")
            results.append({"chunk": chunk, "decision": pre["decision"]})
            continue
        # 第 1 块处用户反馈：偏好慢一点，并尝试注入受保护属性
        fb = {"speed": 0.35, "gender": 1.0} if idx == 0 else None
        res = ctrl.execute(chunk, pre, ctx, user_feedback=fb, real_seed=1000 + idx)
        results.append({"chunk": chunk, "decision": "EXECUTE", **res})
        print(f"  {chunk:<9s} params={res['params']} success={res['success']} "
              f"mode={res['mode']:<8s} w={res['twin_w']:.2f} r_k={res['r_k']:.3f} "
              f"cert={res['cert_digest'][:8]}")
        if res["feedback"]:
            print(f"            profile_update={res['feedback']}")

    # 未同意的人体近旁接触必须硬拦截
    ctx_no_consent = {"human_near": True, "consent_confirmed": False, "fragile": False}
    denied = ctrl.preflight("grasp", ctx_no_consent, auto_query=False)
    print(f"  未同意人体近旁抓取: decision={denied['decision']} reason={denied.get('reason')}")
    assert denied["decision"] == "BLOCK"

    intact = ctrl.audit.verify()
    ctrl.audit.tamper_last("success", True)
    tampered = ctrl.audit.verify()
    n_exec = sum(1 for r in results if r.get("decision") == "EXECUTE")
    print(f"  执行 {n_exec}/5 块；审计条数={len(ctrl.audit.records)}；"
          f"verify(未篡改)={intact} verify(篡改后)={tampered}")
    print(f"  画像版本={profile.version} digest={profile.profile_digest()} "
          f"拒绝键={privacy.rejected_keys}")
    print(f"  痛点Top={sorted(ctrl.pain.items(), key=lambda kv: -kv[1])[:3]}")
    assert intact and not tampered
    assert profile.version >= 1
    assert "gender" in privacy.rejected_keys
    assert len(ctrl.audit.records) > 10


def main() -> None:
    demo_projection()
    demo_gazebo_certification()
    demo_gap_recalibration()
    demo_active_query()
    demo_end_to_end()
    print()
    print("=" * 74)
    print("所有自检通过。")


if __name__ == "__main__":
    main()
