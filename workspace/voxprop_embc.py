#!/usr/bin/env python3
"""VoxProp-EMBC: 本体感知驱动的语音合成与物理可行言语行为控制器。

承袭 LD-ROS-EMBC（事件自动机 / 动作分块 / 材料选型 / 延迟与安全约束），
本轮加入：
  1. PGS（Proprioception-Grounded Speech Synthesis）：用本体感知（平衡裕度、
     抓握力、接触/滑移、平滑度、疲劳）连续调制语音韵律（F0、语速、能量、
     抖动、停顿），使“声音”成为身体状态的可听读出；
  2. PLS（Physically Licensed Speech Acts）：言语行为（REPORT/CONFIRM/
     HANDOFF_CUE/WARN）必须通过对应的物理谓词门控；谓词不满足时降级为
     诚实的 WARN 或静默 WAIT，禁止“身体不稳却宣布已抓稳”；
  3. SLC（Self-Listening Consistency）：对渲染后的音频提取声学特征，与
     期望韵律预测比对，检测语音通道故障并回退到文本/蜂鸣提示；
  4. 与块级验证/材料选型/人像条件化交互集成，并做合成自检实验。

仅依赖 numpy；可独立运行：python voxprop_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Set, Any
import math
import numpy as np


# ==================== 1. 基础数据结构 ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def base_f0(self) -> float:
        return {"calm": 185.0, "anxious": 220.0, "excited": 235.0,
                "fatigued": 155.0}[self.label]

    @property
    def base_rate(self) -> float:
        return {"calm": 4.4, "anxious": 5.1, "excited": 5.4,
                "fatigued": 3.6}[self.label]

    @property
    def base_energy(self) -> float:
        return {"calm": 0.60, "anxious": 0.55, "excited": 0.80,
                "fatigued": 0.42}[self.label]

    @property
    def base_jitter(self) -> float:
        return {"calm": 0.010, "anxious": 0.020, "excited": 0.015,
                "fatigued": 0.025}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.15, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.6, "excited": 1.05,
                "fatigued": 0.75}[self.label]


@dataclass
class ProprioState:
    """本体感知读出；g∈[0,1]^4 为物理可用性向量。"""
    stability: float = 0.88   # 平衡/CoM 裕度归一化
    grip: float = 0.90        # 抓握力充分度
    contact: float = 0.94     # 1 - 滑移/脱接触程度
    smooth: float = 0.88      # 1 - 关节力矩抖动
    load: float = 0.35
    fatigue: float = 0.15
    t: int = 0

    @property
    def g(self) -> np.ndarray:
        return np.array([self.stability, self.grip,
                         self.contact, self.smooth], dtype=float)

    @property
    def is_stable(self) -> bool:
        return (self.stability >= 0.65 and self.grip >= 0.65
                and self.contact >= 0.65)

    def clip(self) -> "ProprioState":
        self.stability = float(np.clip(self.stability, 0.0, 1.0))
        self.grip = float(np.clip(self.grip, 0.0, 1.0))
        self.contact = float(np.clip(self.contact, 0.0, 1.0))
        self.smooth = float(np.clip(self.smooth, 0.0, 1.0))
        self.load = float(np.clip(self.load, 0.0, 1.0))
        self.fatigue = float(np.clip(self.fatigue, 0.0, 1.0))
        return self


@dataclass
class Prosody:
    f0_mean: float       # Hz
    f0_range: float      # Hz 峰峰/2
    rate: float          # syllable/s
    energy: float        # 相对振幅 [0,1]
    jitter: float        # 基频周期抖动比例
    pause_ratio: float   # 音节间停顿比例

    def as_vec(self) -> np.ndarray:
        return np.array([self.f0_mean, self.f0_range, self.rate,
                         self.energy, self.jitter, self.pause_ratio], dtype=float)


@dataclass
class Material:
    name: str
    energy: float
    slip_risk: float
    fto: bool
    slip_ok: bool = True
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: Optional["Material"]) -> float:
        if other is None or other.name == self.name:
            return 0.0
        return self.switch_cost.get(other.name, 0.4)


def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", energy=0.55, slip_risk=0.08,
                                 fto=True, slip_ok=True,
                                 switch_cost={"hard_gripper": 0.7,
                                              "magnetic_gripper": 0.5}),
        "hard_gripper": Material("hard_gripper", energy=0.18, slip_risk=0.22,
                                 fto=True, slip_ok=True,
                                 switch_cost={"soft_gripper": 0.7,
                                              "magnetic_gripper": 0.4}),
        "magnetic_gripper": Material("magnetic_gripper", energy=0.10,
                                     slip_risk=0.16, fto=False, slip_ok=True,
                                     switch_cost={"soft_gripper": 0.5,
                                                  "hard_gripper": 0.4}),
    }


# ==================== 2. 本体感知 -> 韵律映射（PGS） ====================

class ProsodyMapper:
    """PGS：把本体感知 g 连续映射到韵律 y，受单调性约束。

    约束（物理可听性）：
      ∂rate/∂stability ≥ 0, ∂energy/∂stability ≥ 0,
      ∂f0_range/∂stability ≥ 0, ∂jitter/∂contact ≤ 0,
      ∂pause_ratio/∂contact ≤ 0。
    即身体越稳，语速/能量/音高变化越充足；越不稳，越慢、越抖、停顿越多。
    """

    def __init__(self, use_proprio: bool = True):
        self.use_proprio = use_proprio

    def map(self, p: ProprioState, affect: Affect, act_kind: str = "REPORT") -> Prosody:
        f0 = affect.base_f0
        rate = affect.base_rate
        energy = affect.base_energy
        jitter = affect.base_jitter
        f0_range = 28.0
        pause = 0.08
        if self.use_proprio:
            stab, grip, contact, smooth = (p.stability, p.grip,
                                           p.contact, p.smooth)
            rate = (rate * (0.30 + 0.30 * stab + 0.22 * grip + 0.22 * contact)
                    * (1.0 - 0.22 * p.fatigue))
            energy = (energy * (0.25 + 0.30 * stab + 0.20 * grip + 0.25 * contact)
                      * (1.0 - 0.18 * p.fatigue))
            f0 = (f0 * (0.70 + 0.18 * stab + 0.12 * contact)
                  + 10.0 * (grip - 0.5))
            f0_range = 12.0 + 55.0 * (0.45 * stab + 0.35 * contact + 0.20 * grip)
            jitter = (jitter + 0.10 * (1.0 - contact)
                      + 0.05 * (1.0 - stab) + 0.03 * (1.0 - grip))
            pause = (0.05 + 0.26 * (1.0 - stab) + 0.20 * (1.0 - grip)
                     + 0.14 * (1.0 - contact))
            # 紧急/警告言语行为略微提高音高与能量（但仍受身体状态主调制）
            if act_kind in ("WARN", "HANDOFF_CUE"):
                f0 += 8.0
                energy *= 1.08
        # 人像 confidence 轻微影响幅度，不覆盖身体状态
        f0 = f0 * (0.95 + 0.05 * affect.confidence)
        return Prosody(
            f0_mean=float(np.clip(f0, 90.0, 340.0)),
            f0_range=float(np.clip(f0_range, 8.0, 95.0)),
            rate=float(np.clip(rate, 1.8, 6.5)),
            energy=float(np.clip(energy, 0.15, 1.0)),
            jitter=float(np.clip(jitter, 0.002, 0.25)),
            pause_ratio=float(np.clip(pause, 0.0, 0.55)),
        )

    def monotonicity_check(self, affect: Affect, n: int = 9) -> Dict[str, bool]:
        """数值验证单调性符号约束。"""
        eps = 1e-6
        checks = {"rate_stab": True, "energy_stab": True,
                  "f0range_stab": True, "jitter_contact": True,
                  "pause_contact": True}
        for v in np.linspace(0.1, 0.9, n):
            p = ProprioState(stability=v, grip=v, contact=v, smooth=v)
            y = self.map(p, affect)
            p2 = ProprioState(stability=min(1.0, v + eps), grip=v,
                              contact=v, smooth=v)
            y2 = self.map(p2, affect)
            checks["rate_stab"] &= bool(y2.rate >= y.rate - 1e-7)
            checks["energy_stab"] &= bool(y2.energy >= y.energy - 1e-7)
            checks["f0range_stab"] &= bool(y2.f0_range >= y.f0_range - 1e-7)
            p3 = ProprioState(stability=v, grip=v,
                              contact=min(1.0, v + eps), smooth=v)
            y3 = self.map(p3, affect)
            checks["jitter_contact"] &= bool(y3.jitter <= y.jitter + 1e-7)
            checks["pause_contact"] &= bool(y3.pause_ratio <= y.pause_ratio + 1e-7)
        return checks


# ==================== 3. 轻量参数化语音合成器 ====================

VOWEL_FORMANTS = [
    (730.0, 1090.0),  # a
    (270.0, 2290.0),  # i
    (300.0, 870.0),   # u
    (530.0, 1840.0),  # e
    (570.0, 840.0),   # o
]


class FormantSpeechSynth:
    """参数化谐波+双共振峰合成器（可控韵律，不依赖外部 TTS）。

    说明：这是用于可复现实验的轻量“语音合成”模型；真实系统可替换为
    FastSpeech2/HiFi-GAN 等神经 TTS，但 MUST 暴露同样的韵律控制接口。
    """

    def __init__(self, sr: int = 8000):
        self.sr = sr

    def _syllables(self, text: str) -> List[int]:
        n = len([c for c in text if not c.isspace()])
        n = max(2, min(6, (n + 1) // 2 + 1))
        base = sum(ord(c) for c in text) % len(VOWEL_FORMANTS)
        return [(base + 2 * i) % len(VOWEL_FORMANTS) for i in range(n)]

    def synthesize(self, text: str, prosody: Prosody,
                   rng: np.random.Generator, channel_fault: bool = False) -> np.ndarray:
        sr = self.sr
        syll = self._syllables(text)
        segs: List[np.ndarray] = []
        phase = 0.0
        for idx, v in enumerate(syll):
            dur = 1.0 / max(prosody.rate, 1e-3)
            n = max(32, int(dur * sr))
            t = np.arange(n) / sr
            f1, f2 = VOWEL_FORMANTS[v]
            # 音高轮廓 + 逐周期 jitter 随机游走
            f0_t = (prosody.f0_mean
                    + prosody.f0_range * math.sin(math.pi * (idx + 0.5) / len(syll)))
            jitter_walk = np.cumsum(
                rng.normal(0.0, prosody.jitter * 0.6, size=n)) / math.sqrt(sr)
            jitter_walk = np.clip(jitter_walk, -0.15, 0.15)
            f0_t = np.maximum(60.0, f0_t * (1.0 + jitter_walk))
            inst_phase = phase + 2.0 * math.pi * np.cumsum(f0_t) / sr
            # 谐波叠加并用共振峰包络加权
            sig = np.zeros(n)
            k_max = int(min(18, (sr / 2 - 1) // max(f0_t[0], 60.0)))
            for k in range(1, max(1, k_max) + 1):
                fk = k * float(np.mean(f0_t))
                if fk >= sr / 2:
                    break
                w = (1.0 / k) * (1.0 / (1.0 + ((fk - f1) / 90.0) ** 2)
                                 + 0.5 / (1.0 + ((fk - f2) / 120.0) ** 2))
                sig += w * np.sin(k * inst_phase + rng.uniform(0, 2 * math.pi))
            # 音节包络（起音/衰减）与目标能量
            env = np.sin(np.linspace(0.0, math.pi, n)) ** 0.5
            sig = sig * env
            if np.max(np.abs(sig)) > 1e-9:
                sig = sig / np.max(np.abs(sig)) * prosody.energy
            segs.append(sig)
            phase = float(inst_phase[-1])
            # 音节间停顿
            if idx < len(syll) - 1:
                pause_n = int((prosody.pause_ratio / max(prosody.rate, 1e-3)) * sr)
                if pause_n > 0:
                    segs.append(np.zeros(pause_n))
        audio = np.concatenate(segs) if segs else np.zeros(1)
        if channel_fault:
            # 模拟语音通道故障：随机丢帧 + 增益跌落 + 噪声
            fault_kind = int(rng.integers(0, 3))
            if fault_kind == 0:
                audio = audio * 0.08  # 增益骤降
            elif fault_kind == 1:
                mask = rng.random(len(audio)) < 0.35
                audio = audio * (~mask)
            else:
                audio = audio + rng.normal(0, 0.12, size=len(audio))
        return audio.astype(np.float32)


class AcousticAnalyzer:
    """从渲染音频提取可测量声学特征，用于 SLC 与可听性评估。"""

    def __init__(self, sr: int = 8000):
        self.sr = sr

    def analyze(self, audio: np.ndarray) -> Dict[str, float]:
        x = np.asarray(audio, dtype=float)
        if x.size < 8:
            return {"rms": 0.0, "centroid": 0.0, "f0": 0.0,
                    "pitch_std": 0.0, "zcr": 0.0, "voiced_ratio": 0.0,
                    "duration": 0.0}
        rms = float(np.sqrt(np.mean(x ** 2) + 1e-12))
        # 频谱质心
        spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        freqs = np.fft.rfftfreq(len(x), 1.0 / self.sr)
        centroid = float(np.sum(freqs * spec) / (np.sum(spec) + 1e-12))
        # 过零率
        zcr = float(np.mean(np.abs(np.diff(np.signbit(x).astype(float)))))
        # 分帧自相关测 F0
        frame = int(0.04 * self.sr)
        hop = int(0.02 * self.sr)
        f0s: List[float] = []
        frames_total = 0
        for start in range(0, max(1, len(x) - frame), hop):
            seg = x[start:start + frame]
            frames_total += 1
            if len(seg) < frame or np.sqrt(np.mean(seg ** 2)) < 0.015:
                continue
            seg = seg - np.mean(seg)
            ac = np.correlate(seg, seg, mode="full")[len(seg) - 1:]
            if ac[0] <= 1e-12:
                continue
            lo = int(self.sr / 400.0)
            hi = int(self.sr / 70.0)
            if hi >= len(ac):
                hi = len(ac) - 1
            if hi <= lo:
                continue
            lag = lo + int(np.argmax(ac[lo:hi]))
            if ac[lag] / ac[0] > 0.25:
                f0s.append(self.sr / lag)
        f0 = float(np.median(f0s)) if f0s else 0.0
        pitch_std = float(np.std(f0s)) if f0s else 0.0
        voiced_ratio = float(len(f0s) / max(1, frames_total))
        return {"rms": rms, "centroid": centroid, "f0": f0,
                "pitch_std": pitch_std, "zcr": zcr,
                "voiced_ratio": voiced_ratio,
                "duration": float(len(x) / self.sr)}

    def slc_vec(self, feat: Dict[str, float]) -> np.ndarray:
        """用于 SLC 的声道完整性特征（对随机 jitter 稳健）。"""
        return np.array([math.log(feat["rms"] + 1e-4),
                         feat["centroid"] / 1000.0,
                         feat["zcr"],
                         feat["voiced_ratio"],
                         math.log(feat["duration"] + 1e-4)], dtype=float)

    def feature_vec(self, feat: Dict[str, float]) -> np.ndarray:
        """用于“听众可听出身体状态”代理分类器的声学特征。"""
        return np.array([math.log(feat["rms"] + 1e-4),
                         feat["f0"] / 100.0,
                         feat["pitch_std"] / 20.0,
                         feat["centroid"] / 1000.0,
                         feat["zcr"],
                         feat["voiced_ratio"],
                         math.log(feat["duration"] + 1e-4)], dtype=float)


# ==================== 4. 物理可行言语行为（PLS） ====================

@dataclass
class SpeechAct:
    kind: str                  # REPORT / CONFIRM / HANDOFF_CUE / WARN / WAIT
    text: str
    licensed: bool = True
    reason: str = ""


class SpeechPlanner:
    """块类型 -> 候选言语行为 + 物理谓词门控。"""

    ACT_FOR_CHUNK = {
        "approach": ("REPORT", "正在接近目标"),
        "grasp": ("CONFIRM", "已抓稳"),
        "carry": ("REPORT", "开始搬运"),
        "place": ("CONFIRM", "已放置"),
        "handoff": ("HANDOFF_CUE", "请接收，我松手了"),
        "release": ("CONFIRM", "已松手"),
    }

    def __init__(self, gate: bool = True, allow_warn: bool = True):
        self.gate = gate
        self.allow_warn = allow_warn

    @staticmethod
    def predicate(act_kind: str, p: ProprioState, chunk_type: str) -> Tuple[bool, float, str]:
        """返回 (满足?, 最小归一化裕度, 原因)。裕度<0 表示违反。"""
        if chunk_type == "approach":
            m = min(p.stability - 0.40, p.smooth - 0.35)
            return m >= 0, m, "approach_clearance"
        if chunk_type == "grasp":
            m = min(p.grip - 0.70, p.contact - 0.65, p.stability - 0.50)
            return m >= 0, m, "grasp_grounded"
        if chunk_type == "carry":
            m = min(p.contact - 0.65, p.stability - 0.45, p.grip - 0.55)
            return m >= 0, m, "carry_contact"
        if chunk_type == "place":
            m = min(p.stability - 0.55, p.smooth - 0.45, p.grip - 0.45)
            return m >= 0, m, "place_settled"
        if chunk_type == "handoff":
            m = min(p.stability - 0.70, p.contact - 0.60, p.smooth - 0.50)
            return m >= 0, m, "handoff_ready"
        if chunk_type == "release":
            m = min(p.stability - 0.60, p.smooth - 0.45)
            return m >= 0, m, "release_stable"
        return True, 0.5, "generic"

    def plan(self, chunk_type: str, p: ProprioState) -> SpeechAct:
        kind, text = self.ACT_FOR_CHUNK.get(chunk_type, ("REPORT", "正在执行"))
        ok, margin, reason = self.predicate(kind, p, chunk_type)
        if ok or not self.gate:
            return SpeechAct(kind=kind, text=text, licensed=True,
                             reason="ok" if ok else f"ungated_violation:{reason}")
        # 谓词不满足：诚实降级
        if self.allow_warn and (p.stability < 0.55 or p.contact < 0.55
                                or p.grip < 0.55):
            return SpeechAct(kind="WARN", text="注意，状态不稳定，请稍等",
                             licensed=True,
                             reason=f"downgraded_warn:{reason}:{margin:.2f}")
        return SpeechAct(kind="WAIT", text="", licensed=True,
                         reason=f"silent_wait:{reason}:{margin:.2f}")


# ==================== 5. 块级材料/执行模拟与控制器 ====================

@dataclass
class ChunkEvent:
    chunk_type: str
    state: ProprioState
    text: str
    act: SpeechAct
    prosody: Prosody
    material: Optional[str] = None
    feat: Dict[str, float] = field(default_factory=dict)
    stable: bool = True
    pred_ok: bool = True
    slc_err: float = 0.0


class MaterialSelector:
    """轻量 FTO 感知选材：能耗 + 滑移风险 + 切换成本；材料影响接触状态。"""

    def __init__(self, lib: Dict[str, Material], lam_e: float = 1.0,
                 lam_slip: float = 2.0, lam_sw: float = 0.5):
        self.lib = lib
        self.lam_e = lam_e
        self.lam_slip = lam_slip
        self.lam_sw = lam_sw
        self.last: Optional[Material] = None

    def select(self, chunk_type: str, affect: Affect,
               risk_aversion: float = 0.0) -> Optional[Material]:
        req_slip = 0.20 - 0.12 * risk_aversion  # 越保守越要求低滑移
        best, best_cost = None, float("inf")
        for m in self.lib.values():
            if not m.fto:
                continue
            if chunk_type in ("grasp", "carry", "handoff", "place") and m.slip_risk > max(0.28, req_slip):
                continue
            sw = m.switch_cost_to(self.last)
            cost = (self.lam_e * m.energy
                    + self.lam_slip * m.slip_risk * (1.0 + risk_aversion)
                    + self.lam_sw * sw)
            if cost < best_cost:
                best, best_cost = m, cost
        if best is not None:
            self.last = best
        return best

    def reset(self) -> None:
        self.last = None


class EpisodeSimulator:
    """简化本体感知轨迹 + 故障注入（滑移/失稳）+ 语音/任务指标。"""

    CHUNKS = ["approach", "grasp", "carry", "place", "handoff", "release"]
    N_STEPS = 10

    def __init__(self, seed: int = 0):
        self.rng = np.random.default_rng(seed)

    def trajectory(self, fault: Optional[str] = None,
                   fault_chunk: int = 3, fault_step: int = 4) -> List[ProprioState]:
        states: List[ProprioState] = []
        p = ProprioState()
        for ci in range(len(self.CHUNKS)):
            for si in range(self.N_STEPS):
                # 均值回复 + 小噪声
                noise = self.rng.normal(0, 0.012, size=4)
                base = np.array([0.88, 0.90, 0.94, 0.88])
                cur = p.g
                cur = 0.85 * cur + 0.15 * base + noise
                p = ProprioState(stability=cur[0], grip=cur[1],
                                 contact=cur[2], smooth=cur[3],
                                 load=0.35 + 0.02 * ci,
                                 fatigue=0.15 + 0.012 * (ci * self.N_STEPS + si),
                                 t=ci * self.N_STEPS + si)
                # 注入故障：在指定块第 fault_step 步开始恶化
                if fault and ci == fault_chunk and si >= fault_step:
                    ramp = min(1.0, (si - fault_step + 1) / 3.0)
                    if fault == "slip":
                        p.contact -= 0.55 * ramp
                        p.grip -= 0.35 * ramp
                        p.smooth -= 0.20 * ramp
                    elif fault == "balance":
                        p.stability -= 0.48 * ramp
                        p.contact -= 0.15 * ramp
                    elif fault == "grip_loss":
                        p.grip -= 0.50 * ramp
                        p.contact -= 0.30 * ramp
                states.append(p.clip())
        return states


class VoxPropController:
    """PGS + PLS + SLC 集成控制器。"""

    def __init__(self, affect: Affect, use_proprio: bool = True,
                 gate: bool = True, use_slc: bool = True,
                 materials: Optional[Dict[str, Material]] = None, seed: int = 0):
        self.affect = affect
        self.mapper = ProsodyMapper(use_proprio=use_proprio)
        self.planner = SpeechPlanner(gate=gate)
        self.synth = FormantSpeechSynth()
        self.analyzer = AcousticAnalyzer()
        self.use_slc = use_slc
        self.selector = MaterialSelector(materials or build_default_materials())
        self.rng = np.random.default_rng(seed)
        self.events: List[ChunkEvent] = []
        self.slc_alarm = False

    def emit(self, chunk_type: str, p: ProprioState,
             material: Optional[Material] = None,
             channel_fault: bool = False) -> ChunkEvent:
        act = self.planner.plan(chunk_type, p)
        if act.kind == "WAIT":
            # 无语音输出：用零韵律/空文本占位
            prosody = self.mapper.map(p, self.affect, act.kind)
            audio = np.zeros(1, dtype=np.float32)
        else:
            prosody = self.mapper.map(p, self.affect, act.kind)
            audio = self.synth.synthesize(act.text, prosody, self.rng,
                                          channel_fault=channel_fault)
        self.last_audio = audio
        meas = (self.analyzer.analyze(audio) if act.kind != "WAIT"
                else {"rms": 0.0, "centroid": 0.0, "f0": 0.0,
                      "pitch_std": 0.0, "zcr": 0.0, "voiced_ratio": 0.0,
                      "duration": 0.0})
        slc_err = 0.0
        if self.use_slc and act.kind != "WAIT":
            f_meas = self.analyzer.slc_vec(meas)
            ref = self.synth.synthesize(act.text, prosody,
                                        np.random.default_rng(12345))
            f_ref = self.analyzer.slc_vec(self.analyzer.analyze(ref))
            slc_err = float(np.linalg.norm(f_meas - f_ref) / math.sqrt(len(f_ref)))
            self.last_slc_err = slc_err
            self.slc_alarm = slc_err > 0.15
        else:
            self.last_slc_err = 0.0
            self.slc_alarm = False
        intended = SpeechPlanner.ACT_FOR_CHUNK.get(chunk_type, ("REPORT", ""))[0]
        pred_ok, _, _ = SpeechPlanner.predicate(intended, p, chunk_type)
        ev = ChunkEvent(chunk_type=chunk_type, state=p, text=act.text,
                        act=act, prosody=prosody,
                        material=material.name if material else None,
                        feat=meas, stable=p.is_stable, pred_ok=pred_ok,
                        slc_err=slc_err)
        self.events.append(ev)
        return ev

    def run_episode(self, fault: Optional[str] = None,
                    fault_chunk: int = 3,
                    traj: Optional[List[ProprioState]] = None,
                    channel_fault: bool = False) -> Dict[str, Any]:
        if traj is None:
            traj = EpisodeSimulator(seed=int(self.rng.integers(0, 10 ** 6))).trajectory(
                fault=fault, fault_chunk=fault_chunk)
        self.events = []
        self.selector.reset()
        violations = 0
        actions = 0
        warns = 0
        for ci, ctype in enumerate(EpisodeSimulator.CHUNKS):
            # 里程碑状态（块末步）
            p = traj[(ci + 1) * EpisodeSimulator.N_STEPS - 1]
            mat = self.selector.select(ctype, self.affect,
                                       risk_aversion=0.5 if p.is_stable else 1.0)
            ev = self.emit(ctype, p, mat, channel_fault=channel_fault)
            if ev.act.kind not in ("WAIT",):
                actions += 1
                if ev.act.kind == "WARN":
                    warns += 1
                if (ev.act.kind not in ("WARN", "WAIT")
                        and not ev.pred_ok):
                    violations += 1
        # 任务成功：若注入故障发生在 grasp/carry/place/handoff 且未被门控/告警抑制则失败
        # 这里用更简单语义：故障且没有产生 WARN/WAIT 或门控拦截 => 任务失败；
        # 若检测到并在后续块 WARN/暂停（SLC 或 PLS）=> 恢复成功。
        task_success = True
        if fault is not None:
            fault_ev = self.events[min(fault_chunk, len(self.events) - 1)]
            handled = (fault_ev.act.kind in ("WARN", "WAIT")
                       or (self.use_slc and self.slc_alarm))
            # 若故障块谓词已被门控降级，也可视为已拦截
            ok, _, _ = SpeechPlanner.predicate(
                SpeechPlanner.ACT_FOR_CHUNK.get(
                    fault_ev.chunk_type, ("REPORT", ""))[0],
                fault_ev.state, fault_ev.chunk_type)
            handled = handled or (self.planner.gate and not ok)
            task_success = bool(handled)
        return {"events": self.events, "violations": violations,
                "actions": actions, "warns": warns,
                "task_success": task_success, "fault": fault,
                "fault_chunk": fault_chunk}


def _logistic_fit_eval(X: np.ndarray, y: np.ndarray,
                       rng: np.random.Generator) -> float:
    """标准化 + 逻辑回归的听众状态推断代理（60/40 划分）。"""
    n = len(y)
    if n < 8 or len(np.unique(y)) < 2:
        return float("nan")
    idx = rng.permutation(n)
    cut = int(0.6 * n)
    tr, te = idx[:cut], idx[cut:]
    if len(np.unique(y[tr])) < 2 or len(np.unique(y[te])) < 2:
        return float("nan")
    mu = X[tr].mean(axis=0)
    sd = X[tr].std(axis=0) + 1e-8
    Xtr = (X[tr] - mu) / sd
    Xte = (X[te] - mu) / sd
    Xtr = np.hstack([Xtr, np.ones((len(tr), 1))])
    Xte = np.hstack([Xte, np.ones((len(te), 1))])
    w = np.zeros(Xtr.shape[1])
    for _ in range(400):
        z = np.clip(Xtr @ w, -30, 30)
        p = 1.0 / (1.0 + np.exp(-z))
        grad = Xtr.T @ (p - y[tr]) / len(tr) + 1e-3 * w
        w -= 0.5 * grad
    pred = (1.0 / (1.0 + np.exp(-np.clip(Xte @ w, -30, 30)))) > 0.5
    pos = y[te] == 1
    neg = ~pos
    tpr = float(np.mean(pred[pos])) if np.any(pos) else 0.0
    tnr = float(np.mean(~pred[neg])) if np.any(neg) else 0.0
    return 0.5 * (tpr + tnr)


def _corr(a: List[float], b: List[float]) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if len(a) < 3 or np.std(a) < 1e-9 or np.std(b) < 1e-9:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def run_benchmark(n_seeds: int = 8) -> Dict[str, Any]:
    """配对实验：同一轨迹/故障注入下比较 4 个控制器。"""
    controllers = {
        "B1_fixed_tts": dict(use_proprio=False, gate=False, use_slc=False),
        "B2_proprio_ungated": dict(use_proprio=True, gate=False, use_slc=False),
        "B3_proprio_gated": dict(use_proprio=True, gate=True, use_slc=False),
        "B4_voxprop_full": dict(use_proprio=True, gate=True, use_slc=True),
        "B5_gated_no_pgs": dict(use_proprio=False, gate=True, use_slc=True),
    }
    affects = [Affect(l, 0.8) for l in ["calm", "anxious", "excited", "fatigued"]]
    results: Dict[str, Dict[str, Any]] = {}
    for name, kw in controllers.items():
        events: List[ChunkEvent] = []
        fault_success: List[bool] = []
        for si in range(n_seeds):
            fault_cycle = [None, "slip", "balance", "grip_loss"]
            fault = fault_cycle[si % 4]
            fault_chunk = [2, 2, 1, 3, 4][si % 5]
            if fault is None:
                fault_chunk = 2
            sim = EpisodeSimulator(seed=1000 * si + 17)
            traj = sim.trajectory(fault=fault, fault_chunk=fault_chunk)
            for aff in affects:
                affect = Affect(aff.label, 0.65 + 0.25 * ((si + 1) % 3) / 2.0)
                ctrl = VoxPropController(affect=affect, seed=si * 7 + 3, **kw)
                out = ctrl.run_episode(fault=fault, fault_chunk=fault_chunk,
                                       traj=traj)
                events.extend(out["events"])
                if fault is not None:
                    fault_success.append(out["task_success"])
        # 指标
        n_claim = sum(1 for e in events
                      if e.act.kind not in ("WAIT", "WARN"))
        violations = sum(1 for e in events
                         if e.act.kind not in ("WAIT", "WARN")
                         and not e.pred_ok)
        unsafe_events = [e for e in events if not e.pred_ok]
        hazard_comm = [e for e in unsafe_events
                       if e.act.kind in ("WARN", "WAIT")]
        # 受控探针：固定文本 + 固定 calm 人像，只让本体感知/韵律映射变化，
        # 避免文本长度与情感混入“听众能否听出身体状态”的评估。
        probe_mapper = ProsodyMapper(use_proprio=kw["use_proprio"])
        probe_synth = FormantSpeechSynth()
        probe_an = AcousticAnalyzer()
        probe_rng = np.random.default_rng(2024)
        probe_feats: List[Dict[str, float]] = []
        probe_y: List[float] = []
        for e in events:
            ypros = probe_mapper.map(e.state, Affect("calm", 0.8))
            aud = probe_synth.synthesize("正在确认状态", ypros, probe_rng)
            probe_feats.append(probe_an.analyze(aud))
            probe_y.append(1.0 if e.stable else 0.0)
        q_body = [0.4 * e.state.stability + 0.3 * e.state.grip
                  + 0.3 * e.state.contact for e in events]
        log_rms = [math.log(f["rms"] + 1e-4) for f in probe_feats]
        neg_dur = [-math.log(f["duration"] + 1e-4) for f in probe_feats]
        coherence = 0.5 * (_corr(q_body, log_rms) + _corr(q_body, neg_dur))
        X = np.vstack([probe_an.feature_vec(f) for f in probe_feats])
        y = np.array(probe_y)
        listener_acc = _logistic_fit_eval(X, y, np.random.default_rng(7))
        results[name] = {
            "n_events": len(events),
            "n_claim": n_claim,
            "grounding_violation_rate": round(violations / max(1, n_claim), 4),
            "hazard_communication_rate": round(
                len(hazard_comm) / max(1, len(unsafe_events)), 4),
            "prosody_body_coherence": round(coherence, 4),
            "listener_state_inference_acc": round(listener_acc, 4),
            "fault_task_success_rate": round(
                float(np.mean(fault_success)) if fault_success else float("nan"), 4),
            "mean_warns_per_episode": round(
                sum(1 for e in events if e.act.kind == "WARN")
                / max(1, n_seeds * len(affects)), 3),
        }
    # SLC 通道故障检测（B4）
    ctrl = VoxPropController(Affect("calm", 0.8), use_proprio=True,
                             gate=True, use_slc=True, seed=99)
    rng = np.random.default_rng(5)
    clean_errs, faulty_errs = [], []
    tpr = 0
    n_trial = 80
    for i in range(n_trial):
        p = ProprioState(stability=float(rng.uniform(0.25, 0.98)),
                         grip=float(rng.uniform(0.25, 0.98)),
                         contact=float(rng.uniform(0.25, 0.98)),
                         smooth=0.80)
        aff = affects[i % len(affects)]
        c = VoxPropController(affect=aff, use_proprio=True, gate=True,
                              use_slc=True, seed=i)
        c.emit("approach", p, channel_fault=False)
        clean_errs.append(c.last_slc_err)
        c.emit("approach", p, channel_fault=True)
        faulty_errs.append(c.last_slc_err)
        tpr += int(c.last_slc_err > 0.15)
    clean_alarm = float(np.mean([e > 0.15 for e in clean_errs]))
    results["SLC_channel_fault"] = {
        "threshold": 0.15,
        "clean_alarm_rate": round(clean_alarm, 4),
        "fault_detection_rate": round(tpr / n_trial, 4),
        "clean_err_median": round(float(np.median(clean_errs)), 4),
        "fault_err_median": round(float(np.median(faulty_errs)), 4),
    }
    return results


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] 本体感知 -> 韵律单调性（PGS 物理可听性约束）")
    mapper = ProsodyMapper(use_proprio=True)
    for aff in [Affect("calm", 0.8), Affect("anxious", 0.8)]:
        checks = mapper.monotonicity_check(aff)
        print(f"  affect={aff.label:<8s} monotone={checks}")
    p_hi = ProprioState(stability=0.92, grip=0.94, contact=0.96, smooth=0.9)
    p_lo = ProprioState(stability=0.35, grip=0.40, contact=0.30, smooth=0.45)
    for tag, p in [("stable  ", p_hi), ("unstable", p_lo)]:
        y = mapper.map(p, Affect("calm", 0.8))
        print(f"  {tag}: f0={y.f0_mean:6.1f}Hz range={y.f0_range:5.1f} "
              f"rate={y.rate:4.2f}/s energy={y.energy:4.2f} "
              f"jitter={y.jitter:4.2f} pause={y.pause_ratio:4.2f}")
    print()

    print("=" * 78)
    print("[Demo 2] 物理可行言语行为（PLS）：不稳定时拒绝虚假宣布，降级 WARN/WAIT")
    planner = SpeechPlanner(gate=True)
    for p in [p_hi, p_lo]:
        act = planner.plan("grasp", p)
        print(f"  state stable={p.is_stable} -> act={act.kind:<11s} "
              f"licensed={act.licensed} reason={act.reason}")
    print()

    print("=" * 78)
    print("[Demo 3] 一次滑移故障回合（VoxProp-EMBC 完整版）")
    sim = EpisodeSimulator(seed=7)
    traj = sim.trajectory(fault="slip", fault_chunk=2, fault_step=4)
    ctrl = VoxPropController(Affect("anxious", 0.8), use_proprio=True,
                             gate=True, use_slc=True, seed=1)
    out = ctrl.run_episode(fault="slip", fault_chunk=2, traj=traj)
    for e in out["events"]:
        p = e.state
        print(f"  {e.chunk_type:<8s} stab={p.stability:.2f} grip={p.grip:.2f} "
              f"contact={p.contact:.2f} -> {e.act.kind:<11s} "
              f"mat={str(e.material):<16s} "
              f"rate={e.prosody.rate:4.2f} energy={e.prosody.energy:4.2f} "
              f"slc_err={e.slc_err:.3f} text='{e.text}'")
    print(f"  violations={out['violations']} task_success={out['task_success']}")
    print()

    print("=" * 78)
    print("[Demo 4] 材料选型：FTO 过滤 + 稳定性驱动风险厌恶（软/硬夹切换）")
    mats = build_default_materials()
    for rav in [0.0, 1.0]:
        sel = MaterialSelector(mats)
        chosen = sel.select("carry", Affect("calm", 0.8), risk_aversion=rav)
        print(f"  risk_aversion={rav:.1f} -> {chosen.name if chosen else None} "
              f"(magnetic_gripper fto=False 被过滤)")
    print()

    print("=" * 78)
    print("[Demo 5] 配对基准结果（8 seeds × 4 affects × 4 轨迹类型）")
    res = run_benchmark()
    for name, m in res.items():
        print(f"  {name}: {m}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
