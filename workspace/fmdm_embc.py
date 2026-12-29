#!/usr/bin/env python3
"""FMDM-EMBC：流匹配策略（Flow Matching Policy）+ 自适应数据配比（Data Mixing）
的可信具身行为控制器（承袭第 4 轮 ERIM-EMBC 的块生命周期 / 伦理硬谓词 /
哈希链审计，把连续动作块生成与训练数据配比编译为一等模块）。

零第三方依赖，python fmdm_embc.py 直接运行。
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==================== 0. 承袭第 4 轮：审计与安全接口 ====================


class AuditLog:
    """append-only SHA-256 哈希链审计（承袭定义 12）。"""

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
            if rec["prev"] != prev:
                return False
            if AuditLog._hash(rec) != h:
                return False
            prev = h
        return True

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def tamper_last(self, key: str, value: Any) -> None:
        if self.records:
            self.records[-1]["payload"][key] = value


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55,
                "excited": 1.1, "fatigued": 0.7}[self.label]


# ==================== 1. 条件流匹配策略（定义 16） ====================


def fm_features(x: float, t: float, c: float) -> List[float]:
    """线性基函数：对 x 仿射，且对条件 c 与时间 t 可交互。"""
    return [1.0, t, c, t * c, x, t * x, c * x]


class ConditionalFlowPolicy:
    """1D 连续动作块的条件流匹配策略。

    OT-CFM 路径：x_t = (1-t) x_0 + t x_1, x_0 ~ N(0,1),
    回归目标 v = x_1 - x_0；采样用 Euler 积分 dx/dt = v_θ(x,t,c)。
    特征对 x 仿射，因此散度 div v = ∂v/∂x 可解析计算，可用变量替换
    公式估计 log p_θ(x_1 | c)，作为 OOD/不可信动作门控信号。
    """

    N_FEAT = 7
    X_IDX = 4
    TX_IDX = 5
    CX_IDX = 6

    def __init__(self, lr: float = 0.02) -> None:
        self.lr = lr
        self.w: List[float] = [0.0] * self.N_FEAT

    def velocity(self, x: float, t: float, c: float) -> float:
        return sum(wi * fi for wi, fi in zip(self.w, fm_features(x, t, c)))

    def divergence(self, t: float, c: float) -> float:
        # 特征对 x 的偏导：1, 0, 0, 0, 1, t, c
        return self.w[self.X_IDX] + t * self.w[self.TX_IDX] + c * self.w[self.CX_IDX]

    def cfm_loss(self, batch: List[Tuple[float, float, float]]) -> float:
        """batch: (x1, t, c) 上对 x0 解析/平均的 CFM 回归损失。"""
        total = 0.0
        for x1, t, c in batch:
            # 用若干固定 x0 近似 E_{x0}；这里由 evaluate 传入已采样数据
            x0 = 0.0
            xt = (1.0 - t) * x0 + t * x1
            v = self.velocity(xt, t, c)
            total += (v - (x1 - x0)) ** 2
        return total / max(1, len(batch))

    def sgd_step(self, xt: float, t: float, c: float, target: float) -> float:
        f = fm_features(xt, t, c)
        pred = sum(wi * fi for wi, fi in zip(self.w, f))
        err = pred - target
        for i in range(self.N_FEAT):
            self.w[i] -= self.lr * 2.0 * err * f[i]
        return err * err

    def sample(self, c: float, steps: int = 8,
               rng: Optional[random.Random] = None) -> float:
        rng = rng or random
        x = rng.gauss(0.0, 1.0)
        dt = 1.0 / steps
        for k in range(steps):
            t = k * dt
            x += self.velocity(x, t, c) * dt
        return x

    def log_likelihood(self, x1: float, c: float, steps: int = 16) -> float:
        """变量替换：log p(x1|c) = log p0(x0) - ∫_0^1 div v dt。"""
        x = x1
        dt = 1.0 / steps
        log_det = 0.0
        # 反向 Euler 从 t=1 积分到 t=0
        for k in range(steps, 0, -1):
            t = k * dt
            x -= self.velocity(x, t, c) * dt
            log_det += self.divergence(t, c) * dt
        log_p0 = -0.5 * (x * x) - 0.5 * math.log(2.0 * math.pi)
        return log_p0 - log_det


# ==================== 2. 数据源与自适应配比（定义 17/18） ====================


@dataclass
class DataSource:
    name: str
    mean: float
    sigma: float
    context: float
    criticality: float = 0.5          # 失效回放 / 伦理边缘应接近 1
    floor: float = 0.0                # 覆盖下限 w_s^min
    domain_gap: float = 0.0           # 与目标域的估计差异


class DataMixer:
    """自适应数据配比：指数梯度按源验证损失上调困难源，并投影到带下界的单纯形。"""

    def __init__(self, sources: List[DataSource], init_weights: List[float],
                 eta: float = 0.5, eps: float = 1e-9) -> None:
        assert len(sources) == len(init_weights)
        self.sources = sources
        self.eta = eta
        self.eps = eps
        self.w = self._project(init_weights[:])

    def _project(self, v: List[float]) -> List[float]:
        floors = [s.floor for s in self.sources]
        if sum(floors) >= 1.0:
            return [f / sum(floors) for f in floors]
        lo = min(v) - 1.0
        hi = max(v) + 1.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            total = sum(max(f, vi + mid) for f, vi in zip(floors, v))
            if total > 1.0:
                hi = mid
            else:
                lo = mid
        tau = 0.5 * (lo + hi)
        return [max(f, vi + tau) for f, vi in zip(floors, v)]

    def update(self, source_losses: List[float]) -> List[float]:
        mx = max(max(source_losses), self.eps)
        raw = [wi * math.exp(self.eta * li / mx)
               for wi, li in zip(self.w, source_losses)]
        self.w = self._project(raw)
        return self.w

    def sample_index(self, rng: random.Random) -> int:
        u = rng.random()
        acc = 0.0
        for i, wi in enumerate(self.w):
            acc += wi
            if u <= acc:
                return i
        return len(self.w) - 1

    def feedback(self, source_name: str, delta: float = 0.02,
                 audit: Optional[AuditLog] = None) -> List[float]:
        """运行期痛点回写：失效回放源的覆盖下界抬升（闭环数据配比）。"""
        for s in self.sources:
            if s.name == source_name:
                s.floor = min(0.6, s.floor + delta)
        self.w = self._project(self.w)
        if audit is not None:
            audit.append("mixture_feedback", {
                "source": source_name, "delta": delta,
                "floors": [round(s.floor, 4) for s in self.sources],
                "weights": [round(x, 4) for x in self.w]},
                reviewer="data_mixer")
        return list(self.w)


class MixtureTrainer:
    """流匹配置信训练的静态 vs 自适应配比对照实验。"""

    def __init__(self, sources: List[DataSource], init_weights: List[float],
                 steps: int = 200, batch: int = 16, lr: float = 0.02,
                 seed: int = 2) -> None:
        self.sources = sources
        self.init_weights = init_weights
        self.steps = steps
        self.batch = batch
        self.lr = lr
        self.seed = seed
        self.val_sets = self._make_validation()

    def _make_validation(self) -> Dict[str, List[Tuple[float, float]]]:
        out: Dict[str, List[Tuple[float, float]]] = {}
        for s in self.sources:
            rng = random.Random(1000 + int(abs(s.context) * 97) + len(s.name))
            out[s.name] = [(rng.gauss(s.mean, s.sigma), s.context)
                           for _ in range(300)]
        return out

    def _val_losses(self, policy: ConditionalFlowPolicy) -> List[float]:
        losses: List[float] = []
        for s in self.sources:
            rng = random.Random(77)
            total = 0.0
            for x1, c in self.val_sets[s.name]:
                lsum = 0.0
                m = 8
                for _ in range(m):
                    x0 = rng.gauss(0.0, 1.0)
                    t = rng.random()
                    xt = (1.0 - t) * x0 + t * x1
                    v = policy.velocity(xt, t, c)
                    lsum += (v - (x1 - x0)) ** 2
                total += lsum / m
            losses.append(total / len(self.val_sets[s.name]))
        return losses

    def train(self, adaptive: bool,
              audit: Optional[AuditLog] = None) -> Dict[str, Any]:
        rng = random.Random(self.seed)
        policy = ConditionalFlowPolicy(lr=self.lr)
        mixer = DataMixer(self.sources, self.init_weights) if adaptive else None
        weights = list(self.init_weights)
        for step in range(self.steps):
            if mixer is not None:
                si = mixer.sample_index(rng)
                weights = list(mixer.w)
            else:
                si = self._sample_static(rng, weights)
            s = self.sources[si]
            for _ in range(self.batch):
                x1 = rng.gauss(s.mean, s.sigma)
                x0 = rng.gauss(0.0, 1.0)
                t = rng.random()
                xt = (1.0 - t) * x0 + t * x1
                policy.sgd_step(xt, t, s.context, x1 - x0)
            if mixer is not None and (step + 1) % 20 == 0:
                losses = self._val_losses(policy)
                mixer.update(losses)
                if audit is not None:
                    audit.append("mixture_update", {
                        "step": step + 1,
                        "weights": [round(x, 4) for x in mixer.w],
                        "losses": [round(x, 4) for x in losses]},
                        reviewer="data_mixer")
        final_losses = self._val_losses(policy)
        final_weights = list(mixer.w) if mixer else list(self.init_weights)
        if audit is not None:
            audit.append("flow_train_done", {
                "adaptive": adaptive,
                "weights": [round(x, 4) for x in final_weights],
                "val_losses": [round(x, 4) for x in final_losses]})
        return {"policy": policy,
                "weights": final_weights,
                "val_losses": final_losses,
                "worst_group_loss": max(final_losses)}

    @staticmethod
    def _sample_static(rng: random.Random, weights: List[float]) -> int:
        u = rng.random()
        acc = 0.0
        for i, wi in enumerate(weights):
            acc += wi
            if u <= acc:
                return i
        return len(weights) - 1


# ==================== 3. 似然门控 + 安全护盾（定义 19） ====================


@dataclass
class Decision:
    kind: str                 # ACT / WAIT / FALLBACK
    action: Optional[float]
    logp: float = 0.0
    passed: bool = False
    reason: str = ""


class FlowController:
    """运行期：硬伦理谓词 → 流采样 → 似然门控 → 速度护盾 → 块验证 → 审计。"""

    def __init__(self, policy: ConditionalFlowPolicy, affect: Affect,
                 audit: Optional[AuditLog] = None,
                 tau_ll: float = -2.5, steps: int = 8,
                 seed: int = 0) -> None:
        self.policy = policy
        self.affect = affect
        self.audit = audit or AuditLog()
        self.tau_ll = tau_ll
        self.steps = steps
        self.rng = random.Random(seed)
        self.pain: Dict[str, float] = {}

    def _pain(self, key: str) -> None:
        self.pain[key] = self.pain.get(key, 0.0) + 1.0

    def decide(self, c: float, target: float, tol: float = 0.5,
               ctx: Optional[Dict[str, Any]] = None) -> Decision:
        ctx = ctx or {}
        # 1) 承袭第 4 轮：硬伦理谓词零容忍，executor 层拦截
        if ctx.get("human_near", False) and not ctx.get("consent_confirmed", False):
            self._pain("ethics_block")
            self.audit.append("ethics_block", {"rule": "no_consent_near_human"},
                              reviewer="ethics:hard")
            return Decision("WAIT", None, 0.0, False, "硬伦理拦截：人体近旁未同意")
        # 2) 流匹配采样 + 精确似然
        a = self.policy.sample(c, self.steps, self.rng)
        logp = self.policy.log_likelihood(a, c)
        # 3) 似然门控：低似然/OOD 动作拒绝，回退到保守块原语
        if logp < self.tau_ll:
            self._pain("flow_reject")
            self.audit.append("flow_reject", {
                "c": c, "action": round(a, 4), "logp": round(logp, 4),
                "tau_ll": self.tau_ll})
            return Decision("FALLBACK", 0.0, logp, False,
                            "流策略低似然，回退离散安全原语")
        # 4) 速度护盾（人像 speed_cap 硬截断）
        cap = self.affect.speed_cap
        projected = False
        if abs(a) > cap:
            a = math.copysign(cap, a)
            projected = True
            self.audit.append("shield_project", {
                "c": c, "speed_cap": cap, "action": round(a, 4)})
        # 5) 块验证
        passed = abs(a - target) <= tol
        if not passed:
            self._pain("flow_verify_fail")
        self.audit.append("flow_act", {
            "c": c, "action": round(a, 4), "logp": round(logp, 4),
            "projected": projected, "target": target, "passed": passed})
        return Decision("ACT", a, logp, passed,
                        "护盾投影" if projected else "通过")


# ==================== 4. 默认场景与演示 ====================


def default_sources() -> List[DataSource]:
    return [
        DataSource("nominal", mean=1.0, sigma=0.3, context=0.0,
                   criticality=0.4, floor=0.15, domain_gap=0.02),
        DataSource("failure_replay", mean=-1.0, sigma=0.3, context=1.0,
                   criticality=1.0, floor=0.25, domain_gap=0.08),
    ]


def demo() -> None:
    sources = default_sources()
    init_w = [0.88, 0.12]
    audit = AuditLog()

    print("=" * 72)
    print("[Demo 1] 条件流匹配策略：OT-CFM 训练 + 条件采样 + 收敛损失")
    tr = MixtureTrainer(sources, init_w, steps=200, batch=2, lr=0.02, seed=2)
    # 记录初始损失
    init_policy = ConditionalFlowPolicy()
    init_loss = tr._val_losses(init_policy)
    res = tr.train(adaptive=True, audit=audit)
    policy = res["policy"]
    print(f"  初始逐源 CFM 损失: {[round(x,4) for x in init_loss]}")
    print(f"  训练后逐源 CFM 损失: {[round(x,4) for x in res['val_losses']]}")
    for c, mu in ((0.0, 1.0), (1.0, -1.0)):
        srng = random.Random(100 + int(c))
        samples = [policy.sample(c, 8, srng) for _ in range(200)]
        mean = sum(samples) / len(samples)
        print(f"  c={c:.1f} 采样均值={mean:+.3f}（目标 mean={mu:+.1f}），"
              f"std={math.sqrt(sum((x-mean)**2 for x in samples)/len(samples)):.3f}")

    print()
    print("=" * 72)
    print("[Demo 2] 数据配比：静态 π vs 自适应 Group-DRO 配比（关注最差源）")
    static_res = MixtureTrainer(
        sources, init_w, steps=200, batch=2, lr=0.02, seed=2).train(False)
    print(f"  静态配比 w={[round(x,3) for x in static_res['weights']]} "
          f"逐源损失={[round(x,4) for x in static_res['val_losses']]} "
          f"最差源={static_res['worst_group_loss']:.4f}")
    print(f"  自适应配比 w={[round(x,3) for x in res['weights']]} "
          f"逐源损失={[round(x,4) for x in res['val_losses']]} "
          f"最差源={res['worst_group_loss']:.4f}")
    gain = (static_res['worst_group_loss'] - res['worst_group_loss']) / max(
        1e-9, static_res['worst_group_loss']) * 100
    print(f"  最差源损失相对下降 {gain:.1f}%（failure_replay floor={sources[1].floor}）")

    print()
    print("=" * 72)
    print("[Demo 3] 似然门控：分布内动作 vs OOD 动作的精确 log p")
    for x1, desc in ((1.0, "分布内 c=0 目标附近"), (7.0, "OOD 远离数据")):
        ll = policy.log_likelihood(x1, 0.0)
        print(f"  x1={x1:4.1f} ({desc}) log p = {ll:+.3f} "
              f"{'→ 拒绝' if ll < -2.5 else '→ 接受'}")

    print()
    print("=" * 72)
    print("[Demo 4] 安全护盾 + 哈希链审计 + 运行期闭环")
    ctrl = FlowController(policy, Affect("anxious", 0.7), audit,
                          tau_ll=-2.5, seed=3)
    cases = [
        ("正常块 c=0", 0.0, 1.0, {"human_near": False}),
        ("未同意人体近旁", 0.0, 1.0,
         {"human_near": True, "consent_confirmed": False}),
        ("已同意人体近旁", 0.0, 1.0,
         {"human_near": True, "consent_confirmed": True}),
        ("OOD 条件 c=8", 8.0, 1.0, {"human_near": False}),
    ]
    for desc, c, target, ctx in cases:
        d = ctrl.decide(c, target, tol=0.5, ctx=ctx)
        print(f"  {desc:<12s} kind={d.kind:<8s} action={str(round(d.action,3) if d.action is not None else None):<6s} "
              f"logp={d.logp:+.2f} passed={d.passed} reason={d.reason}")
    print(f"  痛点={ctrl.pain}；审计条数={len(audit.records)}；"
          f"审计链完整={audit.verify()}")
    if ctrl.pain.get("flow_verify_fail", 0.0) > 0:
        mixer = DataMixer(sources, res["weights"])
        new_w = mixer.feedback("failure_replay", delta=0.02, audit=audit)
        print(f"  运行期失效回写 failure_replay floor=0.25→0.27，"
              f"新配比 w={[round(x,3) for x in new_w]}，"
              f"审计条数={len(audit.records)}")
    audit.tamper_last("action", 9.9)
    print(f"  篡改末尾记录后 verify={audit.verify()}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
