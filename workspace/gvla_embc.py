"""GVLA-EMBC self-check: factorized latency-predictive visual encoder +
conformal predicate gating + shared general-purpose skill chunks.

第 4 轮（灵感词：视觉编码器 / 通用操作）想法的可运行合成自检。
它用一个低维物理状态 + 任务/本体 nuisance 偏置 + 延迟前向漂移 +
共形校准谓词门控，比较：语义编码器基线、无因子化、无延迟预测、
无共形门控、无在线接地、完整 GVLA-EMBC 在跨任务/跨本体/跨延迟下的表现。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


# ==================== 1. 数据结构 ====================

@dataclass
class VisualObservation:
    x: np.ndarray                 # 视觉特征（抽象为带噪、带 nuisance 的物理观测）
    age: float                    # 观测年龄/延迟 L
    task: str
    embodiment: str


@dataclass
class PhysicalLatent:
    z: np.ndarray                 # 物理/可供性潜变量
    uncertainty: float
    conformal_q: float = 0.0


@dataclass
class SkillChunk:
    name: str
    dim: int
    threshold: float
    relation: str                 # "ge" / "le"

    def true_ok(self, s: np.ndarray) -> bool:
        return s[self.dim] >= self.threshold if self.relation == "ge" else s[self.dim] <= self.threshold

    def point_ok(self, z: np.ndarray) -> bool:
        return z[self.dim] >= self.threshold if self.relation == "ge" else z[self.dim] <= self.threshold

    def robust_ok(self, z: np.ndarray, q) -> Tuple[bool, bool]:
        """返回 (明确满足, 明确不满足)；两者皆 False 表示区间跨阈值。"""
        qd = float(q[self.dim] if isinstance(q, np.ndarray) else q)
        lo, hi = z[self.dim] - qd, z[self.dim] + qd
        if self.relation == "ge":
            if lo >= self.threshold:
                return True, False
            if hi < self.threshold:
                return False, True
            return False, False
        if hi <= self.threshold:
            return True, False
        if lo > self.threshold:
            return False, True
        return False, False


@dataclass
class EncoderConfig:
    factorization: bool = True
    latency_predict: bool = True
    conformal_gate: bool = True
    online_grounding: bool = True
    noise_scale: float = 0.04
    nuisance_scale: float = 2.5
    # 各物理维在观测延迟期间的自然漂移速度（近似传感器/过程模型）
    drift_vel: np.ndarray = field(default_factory=lambda: np.array(
        [-0.30, 0.28, 0.22, 0.18, 0.32]))


@dataclass
class EpisodeResult:
    success: bool
    chunks_total: int
    chunks_passed: int
    false_positives: int
    false_negatives: int
    active_perception: int
    predicate_checks: int


# ==================== 2. 合成世界：任务/本体偏置 + 共享块词汇 ====================

TASKS = ["pick_place", "push", "handoff"]
EMBS = ["arm7", "dual_arm", "mobile_arm"]
SEEN_TASKS = ["pick_place", "push"]
SEEN_EMBS = ["arm7", "dual_arm"]

TASK_BIAS = {
    "pick_place": np.array([0.16, -0.14, 0.06, 0.10, 0.0]),
    "push":       np.array([0.13, 0.06, -0.12, -0.10, 0.0]),
    "handoff":    np.array([0.10, -0.11, 0.09, 0.14, 0.0]),
}
EMB_BIAS = {
    "arm7":       np.array([-0.08, 0.07, 0.05, 0.03, 0.0]),
    "dual_arm":   np.array([0.07, 0.09, -0.06, 0.04, 0.0]),
    "mobile_arm": np.array([0.05, -0.09, 0.11, -0.07, 0.0]),
}

# 共享通用块词汇：跨任务复用，每块有可供性/物理谓词
CHUNKS = {
    "approach_target": SkillChunk("approach_target", dim=0, threshold=0.55, relation="le"),
    "grasp_object":    SkillChunk("grasp_object",    dim=1, threshold=0.60, relation="ge"),
    "contact_check":   SkillChunk("contact_check",   dim=2, threshold=0.50, relation="ge"),
    "clear_height":    SkillChunk("clear_height",    dim=3, threshold=0.45, relation="ge"),
    "goal_progress":   SkillChunk("goal_progress",   dim=4, threshold=0.75, relation="ge"),
}
TASK_SEQUENCE = {
    "pick_place": ["approach_target", "grasp_object", "contact_check", "clear_height", "goal_progress"],
    "push":       ["approach_target", "contact_check", "goal_progress"],
    "handoff":    ["approach_target", "grasp_object", "contact_check", "goal_progress"],
}
TRUE_OK_PROB = 0.55


def sample_chunk_state(chunk: SkillChunk, rng: np.random.Generator) -> np.ndarray:
    """采样块结束时的物理状态：谓词维度多数为真(约 82%)，少数为假(需拒收)。"""
    s = rng.uniform(0.15, 0.85, size=5)
    if chunk.relation == "ge":
        val = chunk.threshold + rng.normal(0.16, 0.04)
    else:
        val = chunk.threshold - rng.normal(0.16, 0.04)
    s[chunk.dim] = float(np.clip(val, 0.0, 1.0))
    return s


# ==================== 3. 因子化视觉编码器 ====================

class FactorizedVisualEncoder:
    def __init__(self, cfg: EncoderConfig):
        self.cfg = cfg
        self.dim = 5
        # 预训练阶段只见过 SEEN_TASKS / SEEN_EMBS 的 nuisance 均值
        self.task_mean = {t: TASK_BIAS[t].copy() for t in SEEN_TASKS}
        self.emb_mean = {e: EMB_BIAS[e].copy() for e in SEEN_EMBS}
        self.residual_bias: Dict[str, np.ndarray] = {}
        self.bias_uncertainty: Dict[str, float] = {}
        self.conformal_q: Dict[str, Dict[float, np.ndarray]] = {}
        self.pooled_q: Dict[float, np.ndarray] = {}

    def _world_nuisance(self, task: str, emb: str) -> np.ndarray:
        b = np.zeros(self.dim)
        if task in TASK_BIAS:
            b += TASK_BIAS[task]
        if emb in EMB_BIAS:
            b += EMB_BIAS[emb]
        return b

    def _learned_nuisance(self, task: str, emb: str) -> np.ndarray:
        b = np.zeros(self.dim)
        if task in self.task_mean:
            b += self.task_mean[task]
        if emb in self.emb_mean:
            b += self.emb_mean[emb]
        return b

    def _nuisance(self, task: str, emb: str) -> np.ndarray:
        if not self.cfg.factorization:
            return np.zeros(self.dim)
        return self._learned_nuisance(task, emb)

    def _key_uncertainty(self, task: str, emb: str) -> float:
        known = (task in self.task_mean) and (emb in self.emb_mean)
        if self.cfg.online_grounding:
            return 0.02 if known else 0.35
        return 0.02 if known else 0.50

    def observe(self, s_true: np.ndarray, task: str, emb: str,
                age: float, rng: np.random.Generator) -> VisualObservation:
        """t-L 时捕获的带噪视觉特征：状态比当前 s_true 少漂移了 v*L。"""
        s_old = s_true - self.cfg.drift_vel * age
        x = (s_old + self._world_nuisance(task, emb) * self.cfg.nuisance_scale
             + rng.normal(0, self.cfg.noise_scale, size=self.dim))
        return VisualObservation(x=x, age=age, task=task, embodiment=emb)

    def encode_point(self, obs: VisualObservation) -> np.ndarray:
        if not self.cfg.factorization:
            return obs.x.copy()
        b = self._nuisance(obs.task, obs.embodiment) * self.cfg.nuisance_scale
        key = f"{obs.task}|{obs.embodiment}"
        rb = self.residual_bias.get(key, np.zeros(self.dim)) if self.cfg.online_grounding else np.zeros(self.dim)
        return obs.x - b - rb

    def predict(self, obs: VisualObservation) -> PhysicalLatent:
        z = self.encode_point(obs)
        if self.cfg.latency_predict:
            z = z + self.cfg.drift_vel * obs.age
        q = self.get_q(obs.task, obs.embodiment, obs.age)
        key = f"{obs.task}|{obs.embodiment}"
        extra = self.bias_uncertainty.get(key, self._key_uncertainty(obs.task, obs.embodiment))
        q_eff = q + extra
        return PhysicalLatent(z=np.clip(z, 0.0, 1.0), uncertainty=float(np.mean(q_eff)),
                              conformal_q=q_eff)

    def get_q(self, task: str, emb: str, age: float) -> np.ndarray:
        key = f"{task}|{emb}"
        bins = self.conformal_q.get(key)
        if bins:
            nearest = min(bins.keys(), key=lambda a: abs(a - age))
            return bins[nearest]
        # 未见任务/本体：用已校准键的 pooled 分位数，残余偏置由 bias_uncertainty 吸收
        if self.pooled_q:
            nearest = min(self.pooled_q.keys(), key=lambda a: abs(a - age))
            return self.pooled_q[nearest]
        base = 1.5 * self.cfg.noise_scale + 1.5 * np.abs(self.cfg.drift_vel) * age
        return base

    def calibrate(self, residuals: List[np.ndarray], task: str, emb: str,
                  age: float, alpha: float = 0.1) -> np.ndarray:
        key = f"{task}|{emb}"
        arr = np.asarray(residuals)
        q = np.quantile(arr, min(1.0, 1.0 - alpha), axis=0)
        self.conformal_q.setdefault(key, {})[age] = q
        prev = self.pooled_q.get(age)
        self.pooled_q[age] = q.copy() if prev is None else np.maximum(prev, q)
        return q

    def ground(self, obs: VisualObservation, true_measurement: np.ndarray,
               lr: float = 0.4) -> None:
        """执行结果（力/接触/块成败）作为免费标签，在线校正残余偏置。"""
        if not (self.cfg.factorization and self.cfg.online_grounding):
            return
        key = f"{obs.task}|{obs.embodiment}"
        cur = self.residual_bias.get(key, np.zeros(self.dim))
        b_known = self._nuisance(obs.task, obs.embodiment) * self.cfg.nuisance_scale
        z_no_bias = obs.x - b_known
        if self.cfg.latency_predict:
            z_no_bias = z_no_bias + self.cfg.drift_vel * obs.age
        err = z_no_bias - true_measurement
        self.residual_bias[key] = cur + lr * (err - cur)
        unc = self.bias_uncertainty.get(key, self._key_uncertainty(obs.task, obs.embodiment))
        self.bias_uncertainty[key] = unc * (1.0 - lr)


# ==================== 4. 块执行器：共形门控 + 块级回滚/重试 ====================

def run_episode(encoder: FactorizedVisualEncoder, task: str, emb: str,
                latency: float, rng: np.random.Generator,
                max_retries: int = 3) -> EpisodeResult:
    seq = [CHUNKS[name] for name in TASK_SEQUENCE[task]]
    passed = 0
    fp = fn = ap_calls = pred_checks = 0

    for chunk in seq:
        chunk_passed = False
        s_true = sample_chunk_state(chunk, rng)
        true_ok = rng.random() < TRUE_OK_PROB
        # 保证真实谓词符号与 sampled state 一致（留 0.16 的阈值边际）
        margin = abs(rng.normal(0.16, 0.04))
        if chunk.relation == "ge":
            s_true[chunk.dim] = chunk.threshold + (margin if true_ok else -margin)
        else:
            s_true[chunk.dim] = chunk.threshold + (-margin if true_ok else margin)
        s_true = np.clip(s_true, 0.0, 1.0)
        true_ok = chunk.true_ok(s_true)
        for attempt in range(max_retries + 1):
            if attempt > 0:
                # 上一轮拒收后：若真实不满足则执行恢复动作（高概率修复），
                # 若真实满足（假阴性）则保持状态重观测
                if not true_ok and rng.random() < 0.9:
                    margin = abs(rng.normal(0.16, 0.04))
                    s_true[chunk.dim] = (chunk.threshold + margin if chunk.relation == "ge"
                                         else chunk.threshold - margin)
                    s_true[chunk.dim] = float(np.clip(s_true[chunk.dim], 0.0, 1.0))
                    true_ok = chunk.true_ok(s_true)

            obs = encoder.observe(s_true, task, emb, latency, rng)
            lat = encoder.predict(obs)
            pred_checks += 1

            if encoder.cfg.conformal_gate:
                satisfied, rejected = chunk.robust_ok(lat.z, lat.conformal_q)
                if not satisfied and not rejected:
                    ap_calls += 1
                    obs2 = encoder.observe(s_true, task, emb, latency * 0.5, rng)
                    obs = VisualObservation(x=0.65 * obs.x + 0.35 * obs2.x, age=latency,
                                            task=task, embodiment=emb)
                    lat = encoder.predict(obs)
                    satisfied, rejected = chunk.robust_ok(lat.z, lat.conformal_q)
                if not satisfied and not rejected:
                    accepted = False
                else:
                    accepted = satisfied
            else:
                accepted = chunk.point_ok(lat.z)

            # 执行结果作为在线 grounding 的真实状态代理测量
            measurement = s_true + rng.normal(0, 0.02, size=5)
            encoder.ground(obs, measurement)

            if accepted and not true_ok:
                fp += 1
            if (not accepted) and true_ok:
                fn += 1

            if accepted:
                if true_ok:
                    passed += 1
                    chunk_passed = True
                    break
                else:
                    # 假阳性：错误提交块，任务不可恢复失败
                    return EpisodeResult(False, len(seq), passed, fp, fn, ap_calls, pred_checks)
            # 拒收：若真实不满足则恢复动作；若真实满足（假阴性）则重观测
            # 重试时 attempt>0 的 true_ok 设为 True 模拟成功恢复
            continue
        if not chunk_passed:
            return EpisodeResult(False, len(seq), passed, fp, fn, ap_calls, pred_checks)

    return EpisodeResult(passed == len(seq), len(seq), passed, fp, fn, ap_calls, pred_checks)


# ==================== 5. 校准与对比实验 ====================

LATENCIES = {"LAN": 0.02, "WiFi": 0.10, "Congested": 0.45}


def calibrate_encoder(cfg: EncoderConfig, latency: float,
                      n_samples: int = 400, seed: int = 123) -> FactorizedVisualEncoder:
    rng = np.random.default_rng(seed)
    enc = FactorizedVisualEncoder(cfg)
    residual_samples: Dict[str, List[np.ndarray]] = {}
    for task in SEEN_TASKS:
        for emb in SEEN_EMBS:
            key = f"{task}|{emb}"
            residual_samples[key] = []
            for _ in range(n_samples // 4):
                chunk = CHUNKS["goal_progress"]
                s = sample_chunk_state(chunk, rng)
                obs = enc.observe(s, task, emb, latency, rng)
                z = enc.predict(obs).z
                residual_samples[key].append(np.abs(z - s))
    for key, vals in residual_samples.items():
        task, emb = key.split("|")
        enc.calibrate(vals, task, emb, latency, alpha=0.1)
    return enc


def evaluate_config(name: str, cfg: EncoderConfig,
                    episodes_per_cell: int = 80, seed: int = 777) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    enc_by_lat = {ln: calibrate_encoder(cfg, lat, seed=seed + 1 + i)
                  for i, (ln, lat) in enumerate(LATENCIES.items())}
    for enc in enc_by_lat.values():
        enc.residual_bias.clear()
        enc.bias_uncertainty.clear()

    total_success = total_passed = total_fp = total_fn = total_ap = total_checks = 0
    unseen_success = unseen_total = 0
    congested_success = congested_total = 0
    per_task_success = {t: [0, 0] for t in TASKS}
    n_episodes = 0

    for task in TASKS:
        for emb in EMBS:
            for ln, lat in LATENCIES.items():
                enc = enc_by_lat[ln]
                for _ in range(max(4, episodes_per_cell // 9)):
                    res = run_episode(enc, task, emb, lat, rng)
                    n_episodes += 1
                    total_success += int(res.success)
                    total_passed += res.chunks_passed
                    total_fp += res.false_positives
                    total_fn += res.false_negatives
                    total_ap += res.active_perception
                    total_checks += res.predicate_checks
                    per_task_success[task][1] += 1
                    per_task_success[task][0] += int(res.success)
                    if task not in SEEN_TASKS or emb not in SEEN_EMBS:
                        unseen_total += 1
                        unseen_success += int(res.success)
                    if ln == "Congested":
                        congested_total += 1
                        congested_success += int(res.success)

    return {
        "name": name,
        "success_rate": total_success / n_episodes,
        "unseen_task_emb_success": unseen_success / max(1, unseen_total),
        "congested_success": congested_success / max(1, congested_total),
        "chunk_pass_rate": total_passed / max(1, total_checks),
        "predicate_fp_rate": total_fp / max(1, total_checks),
        "predicate_fn_rate": total_fn / max(1, total_checks),
        "active_perception_per_ep": total_ap / n_episodes,
        "handoff_success": per_task_success["handoff"][0] / max(1, per_task_success["handoff"][1]),
    }


def demo() -> None:
    print("=" * 80)
    print("GVLA-EMBC synthetic self-check (灵感词: 视觉编码器 / 通用操作)")
    print("=" * 80)
    configs = [
        ("B1 LD-ROS-EMBC (无因子化视觉, 无延迟/门控)", EncoderConfig(
            factorization=False, latency_predict=False, conformal_gate=False, online_grounding=False)),
        ("B2 语义编码器+共形门控 (无因子化/无延迟预测)", EncoderConfig(
            factorization=False, latency_predict=False, conformal_gate=True, online_grounding=False)),
        ("B3 因子化但无延迟预测", EncoderConfig(
            factorization=True, latency_predict=False, conformal_gate=True, online_grounding=True)),
        ("B4 因子化+延迟预测但无共形门控", EncoderConfig(
            factorization=True, latency_predict=True, conformal_gate=False, online_grounding=True)),
        ("B5 因子化+延迟预测+共形门控但无在线接地", EncoderConfig(
            factorization=True, latency_predict=True, conformal_gate=True, online_grounding=False)),
        ("B6 GVLA-EMBC (全机制)", EncoderConfig(
            factorization=True, latency_predict=True, conformal_gate=True, online_grounding=True)),
    ]
    results = []
    for name, cfg in configs:
        r = evaluate_config(name, cfg)
        results.append(r)
        print(f"{name}")
        print(f"  success={r['success_rate']:.3f}  unseen={r['unseen_task_emb_success']:.3f}  "
              f"congested={r['congested_success']:.3f}  handoff={r['handoff_success']:.3f}")
        print(f"  pred_FP={r['predicate_fp_rate']:.3f}  pred_FN={r['predicate_fn_rate']:.3f}  "
              f"active_perception/ep={r['active_perception_per_ep']:.2f}")
    print("-" * 80)
    best, b1 = results[-1], results[0]
    print(f"GVLA-EMBC vs B1: success +{100*(best['success_rate']-b1['success_rate']):.1f}pp, "
          f"unseen +{100*(best['unseen_task_emb_success']-b1['unseen_task_emb_success']):.1f}pp, "
          f"congested +{100*(best['congested_success']-b1['congested_success']):.1f}pp, "
          f"FP {b1['predicate_fp_rate']:.3f}->{best['predicate_fp_rate']:.3f}")


if __name__ == "__main__":
    demo()
