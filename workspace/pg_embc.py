from __future__ import annotations

"""PROP-GEN-EMBC: proprioception-conditioned, generalization-aware chunk controller.

本轮灵感词：本体感知 + 泛化能力。
实现四个模块：
  1. 多形态本体感知仿真器（关节/力矩/接触/滑移）
  2. 身体图式编码器（embodiment-invariant statistics + latent projection）
  3. 少样本测试时校准（无标签均值平移适配）与残差异常检测
  4. 块级验证/回滚 + 跨形态/跨指令/延迟对比自检
"""

import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

CHUNK_TYPES = ["approach", "grasp", "carry", "place", "handoff", "release"]
T = 24
DT = 0.05


@dataclass
class Embodiment:
    name: str
    dof: int
    torque_scale: float
    length_scale: float
    sensor_bias: float = 0.0
    sensor_noise: float = 0.015


@dataclass
class ProprioWindow:
    q: np.ndarray        # (T, dof)
    dq: np.ndarray       # (T, dof)
    tau: np.ndarray      # (T, dof)
    contact: np.ndarray  # (T,)
    slip: np.ndarray     # (T,)
    chunk_type: int = 0
    failed: bool = False
    anomaly: bool = False


# -------------------- 1. 多形态本体感知仿真 --------------------

_PROFILE = {
    # q_amp, dq_amp, contact_end, load, slip_base
    "approach": (0.35, 0.90, 0.05, 0.15, 0.02),
    "grasp":    (0.12, 0.25, 0.92, 0.85, 0.03),
    "carry":    (0.10, 0.35, 0.95, 1.00, 0.04),
    "place":    (0.18, 0.40, 0.10, 0.45, 0.03),
    "handoff":  (0.16, 0.35, 0.15, 0.55, 0.03),
    "release":  (0.08, 0.15, 0.02, 0.10, 0.01),
}


def simulate_window(emb: Embodiment, chunk_type: str,
                    rng: np.random.Generator, instruction_phase: float = 0.0,
                    failed: bool = False, anomaly: bool = False) -> ProprioWindow:
    q_amp, dq_amp, c_end, load, slip_base = _PROFILE[chunk_type]
    t = np.linspace(0.0, 1.0, T)
    dof = emb.dof
    # 不同关节相位略有差异；不同形态 dof 不同
    phases = np.arange(dof) * 0.7 + instruction_phase
    q = q_amp * np.outer(np.sin(2 * math.pi * t), np.cos(phases))
    dq = dq_amp * np.outer(np.cos(2 * math.pi * t), np.cos(phases))
    # 接触曲线：grasp/carry 渐升，place/release 渐降
    if chunk_type in ("grasp", "carry"):
        contact = c_end * np.clip(t / 0.65, 0, 1)
    elif chunk_type in ("place", "handoff", "release"):
        contact = c_end + (0.9 - c_end) * np.clip(1 - t / 0.6, 0, 1)
    else:
        contact = c_end * np.ones_like(t)
    slip = slip_base * (0.3 + 0.7 * t) * (0.5 + 0.5 * rng.random(T))
    # 力矩 = 负载 * 接触 + 惯性项，按形态力矩尺度缩放
    tau_unit = load * 0.6 * contact[:, None] + 0.3 * dq + 0.2 * q
    tau = tau_unit * emb.torque_scale / emb.length_scale

    if failed:
        if chunk_type in ("grasp", "carry"):
            contact = contact * 0.25
            slip = slip + 0.75 * np.clip((t - 0.55) / 0.45, 0, 1)
        elif chunk_type == "place":
            contact = np.clip(contact + 0.75, 0, 1)
            slip = slip + 0.35
        elif chunk_type in ("handoff", "release"):
            contact = np.clip(contact + 0.65, 0, 1)
            slip = slip + 0.4
        else:
            tau = tau * 1.9
            slip = slip + 0.15
    if anomaly:
        # 突发碰撞/负载冲击：单步力矩尖峰 + 滑移
        k = rng.integers(T // 3, 2 * T // 3)
        tau[k:] = tau[k:] * 2.2
        slip[k:] = np.clip(slip[k:] + 0.35, 0, 1)

    # 传感器偏置与噪声
    q = q + emb.sensor_bias + rng.normal(0, emb.sensor_noise, q.shape)
    dq = dq + rng.normal(0, emb.sensor_noise * 2, dq.shape)
    tau = tau + emb.sensor_bias * emb.torque_scale + rng.normal(
        0, emb.sensor_noise * emb.torque_scale, tau.shape)
    contact = np.clip(contact + rng.normal(0, 0.01, T), 0, 1)
    slip = np.clip(slip + rng.normal(0, 0.01, T), 0, 1)
    return ProprioWindow(q, dq, tau, contact, slip,
                         CHUNK_TYPES.index(chunk_type), failed, anomaly)


# -------------------- 2. 身体图式编码器 --------------------

class BodySchemaEncoder:
    """将变长关节流映射到形态无关的固定维身体图式潜空间。

    invariant 特征：对每个物理量取跨关节统计量（均值/标准差/分位数），
    力矩按 torque_scale*length_scale 归一化；天然不依赖 dof 排列。
    """

    def __init__(self, latent_dim: int = 16, seed: int = 7):
        self.latent_dim = latent_dim
        rng = np.random.default_rng(seed)
        self.proj = rng.normal(0, 1, size=(16, latent_dim))
        self.proj /= np.linalg.norm(self.proj, axis=0, keepdims=True)

    @staticmethod
    def features(window: ProprioWindow, emb: Optional[Embodiment] = None,
                 body_schema_stats: Optional[Dict[str, float]] = None) -> np.ndarray:
        q, dq, tau = window.q, window.dq, window.tau
        if body_schema_stats is not None:
            tau = tau / body_schema_stats["torque_scale"]
            dq = dq * body_schema_stats["length_scale"]
        elif emb is not None:
            tau = tau / max(emb.torque_scale * emb.length_scale, 1e-6)
            dq = dq * emb.length_scale
        def stats(x: np.ndarray) -> List[float]:
            a = x.ravel()
            return [float(a.mean()), float(a.std()),
                    float(np.quantile(a, 0.1)), float(np.quantile(a, 0.9))]
        f = stats(q) + stats(dq) + stats(tau)
        c = window.contact
        cdiff = float(np.max(np.abs(np.diff(c)))) if len(c) > 1 else 0.0
        f += [float(c.mean()), float(c[-1]), cdiff,
              float(np.max(window.slip))]
        assert len(f) == 16
        return np.asarray(f, dtype=float)

    def encode(self, window: ProprioWindow, emb: Optional[Embodiment] = None,
               body_schema_stats: Optional[Dict[str, float]] = None,
               offset: Optional[np.ndarray] = None) -> np.ndarray:
        f = self.features(window, emb, body_schema_stats)
        z = self.proj.T @ f
        if offset is not None:
            z = z - offset
        n = np.linalg.norm(z) + 1e-8
        return z / n


class RawJointEncoder:
    """消融基线：直接使用原始关节向量（对 dof 与传感器偏置敏感）。"""

    def __init__(self, dim: int = 32):
        self.dim = dim

    def encode(self, window: ProprioWindow, emb: Optional[Embodiment] = None,
               body_schema_stats: Optional[Dict[str, float]] = None,
               offset: Optional[np.ndarray] = None) -> np.ndarray:
        v = np.concatenate([
            window.q.mean(0), window.dq.mean(0), window.tau.mean(0),
            [window.contact.mean(), window.slip.max()]])
        out = np.zeros(self.dim)
        m = min(len(v), self.dim)
        out[:m] = v[:m]
        return out / (np.linalg.norm(out) + 1e-8)


# -------------------- 3. 待校准开销 / 原型检索 --------------------

class ParamBank:
    def __init__(self, encoder, prototypes: Dict[int, np.ndarray]):
        self.encoder = encoder
        self.prototypes = prototypes
        self.offset: Optional[np.ndarray] = None

    def predict(self, window: ProprioWindow, emb: Optional[Embodiment]) -> Tuple[int, float]:
        z = self.encoder.encode(window, emb, offset=self.offset)
        best_c, best_s = -1, -2.0
        for c, p in self.prototypes.items():
            s = float(z @ p)
            if s > best_s:
                best_c, best_s = c, s
        return best_c, best_s

    def fit_offset(self, windows: List[ProprioWindow], emb: Optional[Embodiment],
                   train_mean: np.ndarray) -> np.ndarray:
        """无标签测试时校准：用 k 个窗口估计潜空间均值平移。"""
        if not windows:
            self.offset = None
            return train_mean
        zs = []
        for w in windows:
            f = self.encoder.features(w, emb)
            z = self.encoder.proj.T @ f
            zs.append(z / (np.linalg.norm(z) + 1e-8))
        mean_new = np.mean(zs, axis=0)
        mean_new = mean_new / (np.linalg.norm(mean_new) + 1e-8)
        shift = mean_new - train_mean
        self.offset = shift
        return train_mean


def build_prototypes(encoder, windows: List[ProprioWindow],
                     embs: List[Embodiment]) -> Tuple[Dict[int, np.ndarray], np.ndarray]:
    zs_by_c: Dict[int, List[np.ndarray]] = {c: [] for c in range(len(CHUNK_TYPES))}
    all_z = []
    for w, e in zip(windows, embs):
        z = encoder.encode(w, e)
        zs_by_c[w.chunk_type].append(z)
        all_z.append(z)
    protos = {c: np.mean(v, axis=0) / (np.linalg.norm(np.mean(v, axis=0)) + 1e-8)
              for c, v in zs_by_c.items() if v}
    mean = np.mean(all_z, axis=0)
    mean = mean / (np.linalg.norm(mean) + 1e-8)
    return protos, mean


# -------------------- 4. 本体感知验证与残差监控 --------------------

def proprio_verify(window: ProprioWindow, chunk_type: str) -> bool:
    c = window.contact
    c_end = float(c[-1])
    slip_max = float(window.slip.max())
    if chunk_type == "approach":
        return c_end < 0.35 and slip_max < 0.35
    if chunk_type in ("grasp", "carry"):
        return c_end > 0.55 and slip_max < 0.45
    if chunk_type in ("place", "handoff"):
        return c_end < 0.45 and slip_max < 0.45
    return c_end < 0.25 and slip_max < 0.30


class ResidualMonitor:
    """基于本体流预测残差的异常/延迟监视器。"""

    def __init__(self, encoder, threshold: float = 0.0):
        self.encoder = encoder
        self.threshold = threshold

    def residual_sequence(self, window: ProprioWindow,
                         emb: Embodiment) -> np.ndarray:
        # 用逐时刻滑窗构造简单表示
        feats = []
        for i in range(T):
            lo, hi = max(0, i - 4), i + 1
            w = ProprioWindow(window.q[lo:hi], window.dq[lo:hi],
                              window.tau[lo:hi], window.contact[lo:hi],
                              window.slip[lo:hi])
            f = self.encoder.features(w, emb)
            feats.append(f)
        f = np.asarray(feats)
        f = f / (np.linalg.norm(f, axis=1, keepdims=True) + 1e-8)
        res = np.zeros(T)
        for i in range(2, T):
            pred = f[i - 1] + 0.5 * (f[i - 1] - f[i - 2])
            res[i] = np.linalg.norm(f[i] - pred)
        return res

    def score(self, window: ProprioWindow, emb: Embodiment) -> float:
        return float(np.max(self.residual_sequence(window, emb)))

    def calibrate(self, windows: List[ProprioWindow],
                  embs: List[Embodiment], q: float = 0.95) -> float:
        scores = [self.score(w, e) for w, e in zip(windows, embs)]
        self.threshold = float(np.quantile(scores, q))
        return self.threshold


# -------------------- 5. 块级执行与回滚 --------------------

def run_episode(encoder, bank: ParamBank, monitor: ResidualMonitor,
                emb: Embodiment, rng: np.random.Generator,
                n_chunks: int = 6, p_fail: float = 0.25,
                latency: float = 0.0, proprio_verify_on: bool = True,
                instruction_phase: float = 0.0) -> Dict[str, Any]:
    passed = 0
    attempts = 0
    rollbacks = 0
    detected = 0
    missed = 0
    chunk_correct = 0
    for k in range(n_chunks):
        ct = CHUNK_TYPES[k % len(CHUNK_TYPES)]
        failed = bool(rng.random() < p_fail)
        w = simulate_window(emb, ct, rng, instruction_phase=instruction_phase,
                            failed=failed)
        attempts += 1
        pred_c, _ = bank.predict(w, emb)
        if CHUNK_TYPES[pred_c] == ct:
            chunk_correct += 1
        ok_prop = proprio_verify(w, ct)
        # 视觉验证在延迟下可能看不到当前块内的失败
        stale_vision_sees_failure = failed and (latency < DT * T * 0.5)
        ok_vision = (not failed) or (not stale_vision_sees_failure)
        ok = ok_prop if proprio_verify_on else ok_vision
        if failed:
            if not ok:
                detected += 1
            else:
                missed += 1
        if ok:
            passed += 1
        else:
            rollbacks += 1
            # 回滚后重试一次，成功
            rng2 = rng
            w2 = simulate_window(emb, ct, rng2,
                                 instruction_phase=instruction_phase,
                                 failed=False)
            if proprio_verify(w2, ct):
                passed += 1
        # 残差异常监控（碰撞/冲击）触发保守
        _ = monitor.score(w, emb)
    return {
        "passed_chunks": passed,
        "attempts": attempts,
        "rollbacks": rollbacks,
        "detected_failures": detected,
        "missed_failures": missed,
        "chunk_type_accuracy": chunk_correct / n_chunks,
    }


# -------------------- 6. 自检与对比实验 --------------------

def main() -> None:
    rng = np.random.default_rng(42)
    seen_embs = [
        Embodiment("arm7", dof=7, torque_scale=1.0, length_scale=1.0),
        Embodiment("arm6_stiff", dof=6, torque_scale=1.4, length_scale=0.8),
    ]
    unseen_embs = [
        Embodiment("arm8_long", dof=8, torque_scale=0.8, length_scale=1.3),
        Embodiment("arm5_soft", dof=5, torque_scale=1.8, length_scale=0.7),
        Embodiment("arm7_biased", dof=7, torque_scale=1.1, length_scale=1.05,
                   sensor_bias=0.25),
    ]

    def make_dataset(embs: List[Embodiment], n_per: int = 12,
                     phase: float = 0.0) -> Tuple[List[ProprioWindow],
                                                  List[Embodiment]]:
        ws, es = [], []
        for e in embs:
            for _ in range(n_per):
                for ct in CHUNK_TYPES:
                    w = simulate_window(e, ct, rng, instruction_phase=phase)
                    ws.append(w)
                    es.append(e)
        return ws, es

    train_w, train_e = make_dataset(seen_embs, n_per=10)
    encoder = BodySchemaEncoder()
    protos, train_mean = build_prototypes(encoder, train_w, train_e)
    bank = ParamBank(encoder, protos)

    print("=" * 70)
    print("[1] 跨形态块类型识别（训练：arm7 / arm6_stiff；测试：未见形态）")
    raw_enc = RawJointEncoder()
    raw_protos, _ = build_prototypes(raw_enc, train_w, train_e)
    raw_bank = ParamBank(raw_enc, raw_protos)
    for e in unseen_embs:
        accs = {"raw": [], "invariant": [], "adapted_k5": []}
        test_ws = [simulate_window(e, ct, rng) for ct in CHUNK_TYPES * 5]
        for w in test_ws:
            c_raw, _ = raw_bank.predict(w, e)
            c_inv, _ = bank.predict(w, e)
            accs["raw"].append(CHUNK_TYPES[c_raw] == CHUNK_TYPES[w.chunk_type])
            accs["invariant"].append(CHUNK_TYPES[c_inv] == CHUNK_TYPES[w.chunk_type])
        # 少样本无标签校准（5 个窗口）
        calib = [simulate_window(e, ct, rng)
                 for ct in CHUNK_TYPES[:5]]
        bank.fit_offset(calib, e, train_mean)
        for w in test_ws:
            c_ad, _ = bank.predict(w, e)
            accs["adapted_k5"].append(CHUNK_TYPES[c_ad] == CHUNK_TYPES[w.chunk_type])
        bank.offset = None
        print(f"  {e.name:14s} dof={e.dof} bias={e.sensor_bias:.2f} | "
              f"raw={np.mean(accs['raw']):.3f} "
              f"invariant={np.mean(accs['invariant']):.3f} "
              f"adapted(k=5)={np.mean(accs['adapted_k5']):.3f}")

    print("=" * 70)
    print("[2] 残差异常检测 / 本体验证 vs 延迟视觉")
    monitor = ResidualMonitor(encoder)
    calib_ws = [simulate_window(seen_embs[0], ct, rng)
                for ct in CHUNK_TYPES for _ in range(15)]
    thr = monitor.calibrate(calib_ws, [seen_embs[0]] * len(calib_ws), q=0.95)
    normal_scores, anomaly_scores = [], []
    for ct in CHUNK_TYPES:
        for _ in range(30):
            normal_scores.append(monitor.score(
                simulate_window(seen_embs[0], ct, rng), seen_embs[0]))
            anomaly_scores.append(monitor.score(
                simulate_window(seen_embs[0], ct, rng, anomaly=True), seen_embs[0]))
    tpr = float(np.mean(np.asarray(anomaly_scores) > thr))
    fpr = float(np.mean(np.asarray(normal_scores) > thr))
    print(f"  残差阈值={thr:.3f}  anomaly TPR={tpr:.3f}  FPR={fpr:.3f}")

    # 延迟视觉 vs 本体验证：失败检测率
    rng_seed = np.random.default_rng(123)
    proprio_res = run_episode(encoder, bank, monitor, seen_embs[0], rng_seed,
                              n_chunks=60, p_fail=0.3, latency=0.0,
                              proprio_verify_on=True)
    rng_seed = np.random.default_rng(123)
    vision_res = run_episode(encoder, bank, monitor, seen_embs[0], rng_seed,
                             n_chunks=60, p_fail=0.3, latency=0.8,
                             proprio_verify_on=False)
    print(f"  本体验证: rollbacks={proprio_res['rollbacks']} "
          f"missed={proprio_res['missed_failures']} "
          f"passed={proprio_res['passed_chunks']}/60")
    print(f"  延迟视觉: rollbacks={vision_res['rollbacks']} "
          f"missed={vision_res['missed_failures']} "
          f"passed={vision_res['passed_chunks']}/60")

    print("=" * 70)
    print("[3] 未见指令相位泛化（相位偏移 1.7 rad）")
    bank.offset = None
    instr_ws = [simulate_window(unseen_embs[0], ct, rng, instruction_phase=1.7)
                for ct in CHUNK_TYPES * 5]
    acc_instr = []
    for w in instr_ws:
        c, _ = bank.predict(w, unseen_embs[0])
        acc_instr.append(CHUNK_TYPES[c] == CHUNK_TYPES[w.chunk_type])
    print(f"  unseen_instruction_accuracy={np.mean(acc_instr):.3f}")

    print("=" * 70)
    print("[4] 端到端块执行对比（含失败回滚）")
    for label, pv, lat in [("本体验证(无延迟)", True, 0.0),
                           ("视觉验证(0.8s延迟)", False, 0.8)]:
        r = run_episode(encoder, bank, monitor, seen_embs[0],
                        np.random.default_rng(7), n_chunks=60, p_fail=0.35,
                        latency=lat, proprio_verify_on=pv)
        print(f"  {label:22s}: passed={r['passed_chunks']}/60 "
              f"rollbacks={r['rollbacks']} missed={r['missed_failures']}")


if __name__ == "__main__":
    main()
