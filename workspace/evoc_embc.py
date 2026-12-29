#!/usr/bin/env python3
"""EVOC-EMBC: Event-Vision-grounded Online Speech-chunk Controller.

Self-contained synthetic prototype: event-camera onsets anchor and retime
streaming speech synthesis; event-gated speech acts prevent unverified claims;
event-based listener cues enable sub-frame barge-in. Only numpy is required.

Run: python evoc_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

ROI = Tuple[int, int, int, int]


# ==================== 1. Affect & speech prosody ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def rate_scale(self) -> float:
        return {"calm": 1.00, "anxious": 1.12, "excited": 1.18,
                "fatigued": 0.82}[self.label]

    @property
    def f0_hz(self) -> float:
        return {"calm": 185.0, "anxious": 225.0, "excited": 238.0,
                "fatigued": 155.0}[self.label]

    @property
    def energy(self) -> float:
        return {"calm": 0.60, "anxious": 0.56, "excited": 0.80,
                "fatigued": 0.44}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.00, "anxious": 0.58, "excited": 1.08,
                "fatigued": 0.74}[self.label]


# ==================== 2. Event stream & onset detection ====================

@dataclass
class EventStream:
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    p: np.ndarray

    def __len__(self) -> int:
        return int(self.t.size)

    def in_roi(self, roi: ROI) -> np.ndarray:
        x0, x1, y0, y1 = roi
        m = (self.x >= x0) & (self.x < x1) & (self.y >= y0) & (self.y < y1)
        return self.t[m]

    def sorted(self) -> "EventStream":
        idx = np.argsort(self.t)
        return EventStream(self.t[idx], self.x[idx], self.y[idx], self.p[idx])


def _poisson_times(t0: float, t1: float, rate: float,
                   rng: np.random.Generator) -> np.ndarray:
    if t1 <= t0 or rate <= 0.0:
        return np.empty(0, dtype=float)
    n = int(rng.poisson(rate * (t1 - t0)))
    return np.sort(rng.uniform(t0, t1, size=n)) if n else np.empty(0)


def simulate_events(rois: Dict[str, ROI],
                    bursts: Sequence[Tuple[str, float, float, float]],
                    t_end: float, bg_rate: float = 6.0,
                    rng: Optional[np.random.Generator] = None) -> EventStream:
    """Bursts are (roi_name, t_on, t_off, extra_rate_hz)."""
    if rng is None:
        rng = np.random.default_rng(0)
    ts, xs, ys, ps = [], [], [], []
    for name, (x0, x1, y0, y1) in rois.items():
        times = [_poisson_times(0.0, t_end, bg_rate / max(1, len(rois)), rng)]
        for b_name, on, off, rate in bursts:
            if b_name == name:
                times.append(_poisson_times(on, off, rate, rng))
        bt = np.sort(np.concatenate(times))
        if bt.size == 0:
            continue
        ts.append(bt)
        xs.append(rng.integers(x0, x1, size=bt.size))
        ys.append(rng.integers(y0, y1, size=bt.size))
        ps.append(rng.choice(np.array([-1, 1]), size=bt.size))
    if not ts:
        return EventStream(np.empty(0), np.empty(0, dtype=int),
                           np.empty(0, dtype=int), np.empty(0, dtype=int))
    return EventStream(np.concatenate(ts), np.concatenate(xs),
                       np.concatenate(ys), np.concatenate(ps)).sorted()


def detect_event_onsets(times: np.ndarray, tau: float = 0.02,
                        theta: float = 5.0,
                        refractory: float = 0.05) -> List[float]:
    """Leaky integrate-and-fire onset detector on event timestamps."""
    ts = np.sort(np.asarray(times, dtype=float))
    fires: List[float] = []
    a = 0.0
    last: Optional[float] = None
    last_fire = -1e9
    for t in ts:
        if last is not None:
            a *= math.exp(-(t - last) / tau)
        last = t
        a += 1.0
        if a >= theta and t - last_fire >= refractory:
            fires.append(float(t))
            last_fire = float(t)
            a = 0.0
    return fires


def detect_frame_onsets(times: np.ndarray, fps: float = 30.0,
                        exposure: float = 0.002,
                        count_thresh: int = 8,
                        refractory: float = 0.05) -> List[float]:
    """Frame-camera baseline: bucket events per frame, fire on count spike."""
    ts = np.sort(np.asarray(times, dtype=float))
    if ts.size == 0:
        return []
    idx = np.ceil((ts + exposure) * fps - 1e-12).astype(int)
    fires: List[float] = []
    last_fire = -1e9
    k = 0
    while k < ts.size:
        frame = idx[k]
        j = k
        while j < ts.size and idx[j] == frame:
            j += 1
        count = j - k
        t_frame = frame / fps
        if count >= count_thresh and t_frame - last_fire >= refractory:
            fires.append(float(t_frame))
            last_fire = float(t_frame)
        k = j
    return fires


# ==================== 3. Event-anchored speech time warping ====================

@dataclass
class SpeechUnit:
    text: str
    duration: float
    optional: bool = False
    anchor: bool = False


@dataclass
class WarpResult:
    starts: np.ndarray
    durations: np.ndarray
    residuals: np.ndarray
    rmse: float
    max_rate_dev: float
    intelligibility: float


def nominal_starts(units: Sequence[SpeechUnit], t0: float) -> np.ndarray:
    d = np.array([u.duration for u in units], dtype=float)
    return t0 + np.concatenate(([0.0], np.cumsum(d)[:-1]))


def warp_speech(units: Sequence[SpeechUnit], t0: float,
                anchors: Sequence[Tuple[int, float]],
                max_rate_dev: float = 0.25, mu: float = 0.05,
                iters: int = 400) -> WarpResult:
    """Monotone bounded time-warp aligning unit starts to event anchors."""
    m = len(units)
    d = np.array([u.duration for u in units], dtype=float)
    lo = (1.0 - max_rate_dev) * d
    hi = (1.0 + max_rate_dev) * d
    delta = d.copy()
    if anchors and m > 0:
        a_idx = np.array([a for a, _ in anchors], dtype=int)
        a_tgt = np.array([tau for _, tau in anchors], dtype=float)
        n_anchor = len(anchors)
        denom = 2.0 * (m * n_anchor + mu) + 1e-9
        for _ in range(iters):
            starts = t0 + np.concatenate(([0.0], np.cumsum(delta)[:-1]))
            w = starts[a_idx]
            err = w - a_tgt
            g = np.zeros(m)
            for i in range(m):
                mask = a_idx > i
                g[i] = 2.0 * np.sum(err[mask]) + 2.0 * mu * (delta[i] - d[i])
            delta = np.clip(delta - g / denom, lo, hi)
    starts = t0 + np.concatenate(([0.0], np.cumsum(delta)[:-1]))
    if anchors:
        a_idx = np.array([a for a, _ in anchors], dtype=int)
        a_tgt = np.array([tau for _, tau in anchors], dtype=float)
        res = starts[a_idx] - a_tgt
    else:
        res = np.empty(0)
    rmse = float(np.sqrt(np.mean(res ** 2))) if res.size else 0.0
    max_dev = float(np.max(np.abs(delta / d - 1.0))) if m else 0.0
    intel = float(math.exp(-2.0 * max_dev ** 2))
    return WarpResult(starts, delta, res, rmse, max_dev, intel)


def align_nominal_rmse(units: Sequence[SpeechUnit], t0: float,
                       anchors: Sequence[Tuple[int, float]]) -> float:
    starts = nominal_starts(units, t0)
    if not anchors:
        return 0.0
    res = np.array([starts[a] - tau for a, tau in anchors])
    return float(np.sqrt(np.mean(res ** 2)))


# ==================== 4. Deadline-aware speech compression ====================

@dataclass
class CompressionResult:
    units: List[SpeechUnit]
    rate_factor: float
    degraded: bool
    fits_deadline: bool
    total_duration: float


def fit_speech_to_deadline(units: Sequence[SpeechUnit], affect: Affect,
                           available: float,
                           max_rate_dev: float = 0.30) -> CompressionResult:
    """Compress by rate warp, then drop optional units, then degrade."""
    kept = list(units)
    rate = affect.rate_scale
    nominal = sum(u.duration for u in kept) / rate
    factor = nominal / max(available, 1e-9) if available > 0 else float("inf")
    degraded = False
    if factor > 1.0 + max_rate_dev:
        dropped = False
        while kept and any(u.optional for u in kept):
            for i, u in enumerate(kept):
                if u.optional:
                    kept.pop(i)
                    dropped = True
                    break
            nominal = sum(u.duration for u in kept) / rate
            factor = nominal / max(available, 1e-9) if available > 0 else float("inf")
            if factor <= 1.0 + max_rate_dev:
                break
        degraded = dropped
    fits = factor <= 1.0 + max_rate_dev
    eff_factor = min(max(factor, 1.0 - max_rate_dev), 1.0 + max_rate_dev)
    total = sum(u.duration for u in kept) / (rate * eff_factor)
    return CompressionResult(kept, eff_factor, degraded, fits, total)


# ==================== 5. Event-gated speech acts & streaming controller ====================

@dataclass
class SpeechChunk:
    act: str
    text: str
    units: List[SpeechUnit]
    issue_t: float
    deadline: Optional[float] = None
    anchors: List[Tuple[int, float]] = field(default_factory=list)


@dataclass
class Evidence:
    stable_contact: bool = True
    slip_active: bool = False
    human_speaking: bool = False
    motion_onset: bool = False

    @property
    def slip_free(self) -> bool:
        return self.stable_contact and not self.slip_active


class EventSpeechGate:
    """Speech acts are licensed by event-derived physical predicates."""

    LICENSES = {
        "CONFIRM": lambda e: e.slip_free and not e.human_speaking,
        "REPORT": lambda e: e.slip_free and not e.human_speaking,
        "WARN": lambda e: e.slip_active or not e.stable_contact,
        "CUE": lambda e: e.motion_onset or e.slip_free,
        "YIELD": lambda e: e.human_speaking,
    }

    @classmethod
    def licensed(cls, act: str, evidence: Evidence) -> bool:
        return bool(cls.LICENSES.get(act, lambda e: False)(evidence))


@dataclass
class TTSConfig:
    streaming_first_packet: float = 0.020
    repair_latency: float = 0.015
    batch_latency: float = 0.280
    stop_latency: float = 0.020


@dataclass
class Utterance:
    chunk: SpeechChunk
    start_t: float
    end_t: float
    retracted: bool = False
    repair_t: Optional[float] = None


class StreamingSpeechController:
    def __init__(self, tts: Optional[TTSConfig] = None):
        self.tts = tts or TTSConfig()
        self.utterances: List[Utterance] = []
        self.current: Optional[Utterance] = None
        self.blocked_acts = 0
        self.repairs = 0

    def speak(self, chunk: SpeechChunk, start_t: Optional[float] = None) -> Utterance:
        start = chunk.issue_t if start_t is None else start_t
        dur = sum(u.duration for u in chunk.units)
        ut = Utterance(chunk, start, start + dur)
        self.utterances.append(ut)
        self.current = ut
        return ut

    def maybe_repair(self, t_detect: float, act: str, text: str,
                     evidence: Evidence, units: Optional[List[SpeechUnit]] = None) -> bool:
        if self.current is None or self.current.retracted:
            return False
        if self.current.end_t <= t_detect:
            return False
        if not EventSpeechGate.licensed(act, evidence):
            self.blocked_acts += 1
            return False
        self.current.retracted = True
        self.current.repair_t = t_detect + self.tts.repair_latency
        self.repairs += 1
        warn_units = units or [SpeechUnit(text, 0.45)]
        self.speak(SpeechChunk(act, text, warn_units, t_detect), self.current.repair_t)
        return True

    def yield_now(self, t_detect: float) -> float:
        return t_detect + self.tts.stop_latency


# ==================== 6. Demos & synthetic benchmarks ====================

SLIP_ROI: ROI = (60, 80, 40, 60)
MOUTH_ROI: ROI = (10, 30, 10, 20)


def run_alignment_demo() -> Dict[str, float]:
    units = [SpeechUnit("left", 0.16), SpeechUnit("arm", 0.14),
             SpeechUnit("now", 0.18, anchor=True),
             SpeechUnit("close", 0.17), SpeechUnit("grasp", 0.20, anchor=True)]
    t0 = 0.0
    anchors = [(2, 0.36), (4, 0.64)]
    nominal = align_nominal_rmse(units, t0, anchors)
    warped = warp_speech(units, t0, anchors, max_rate_dev=0.27)
    print("[Demo 1] 事件锚点对齐：词 'now'/'grasp' 对齐到接触/闭合事件")
    print(f"  nominal start_t={np.round(nominal_starts(units, t0), 3).tolist()}")
    print(f"  warped  start_t={np.round(warped.starts, 3).tolist()}")
    print(f"  warp duration={np.round(warped.durations, 3).tolist()}")
    print(f"  nominal RMSE={nominal*1000:.1f} ms -> warped RMSE={warped.rmse*1000:.1f} ms; "
          f"max_rate_dev={warped.max_rate_dev:.2f}; intelligibility={warped.intelligibility:.3f}")
    return {"nominal_rmse_ms": nominal * 1000,
            "warped_rmse_ms": warped.rmse * 1000,
            "max_rate_dev": warped.max_rate_dev,
            "intelligibility": warped.intelligibility}


def run_slip_benchmark(n_trials: int = 200, seed: int = 0,
                       fps: float = 30.0) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    rois = {"slip": SLIP_ROI, "mouth": MOUTH_ROI}
    tts = TTSConfig()
    slip_lat_ev, slip_lat_fr = [], []
    react = {k: [] for k in ("chunk_frame", "chunk_event",
                              "stream_frame", "evoc")}
    false_claim = {k: 0 for k in react}
    rescue = {k: 0 for k in react}
    fall_horizon = 0.15
    confirm_dur = 0.55

    for i in range(n_trials):
        slip = float(rng.uniform(0.05, 1.05))
        stream = simulate_events(
            rois,
            bursts=[("slip", slip, slip + 0.25, 1200.0)],
            t_end=1.6, bg_rate=8.0, rng=rng)
        t_ev = stream.in_roi(SLIP_ROI)
        fires_ev = detect_event_onsets(t_ev, tau=0.02, theta=5.0, refractory=0.08)
        fires_fr = detect_frame_onsets(t_ev, fps=fps, exposure=0.002,
                                       count_thresh=8, refractory=0.08)
        ev_lat = max(0.0, fires_ev[0] - slip) if fires_ev else 0.1
        fr_lat = max(0.0, fires_fr[0] - slip) if fires_fr else 1.0 / fps
        slip_lat_ev.append(ev_lat)
        slip_lat_fr.append(fr_lat)

        H = 0.5
        chunk_boundary = math.ceil((slip + 0.05) / H) * H
        t_chunk_frame = chunk_boundary + tts.batch_latency
        t_chunk_event = chunk_boundary + tts.batch_latency
        t_stream_frame = slip + fr_lat + tts.streaming_first_packet
        t_evoc = slip + ev_lat + tts.repair_latency

        react["chunk_frame"].append(t_chunk_frame - slip)
        react["chunk_event"].append(t_chunk_event - slip)
        react["stream_frame"].append(t_stream_frame - slip)
        react["evoc"].append(t_evoc - slip)

        claim_end_chunk = tts.batch_latency + confirm_dur
        claim_end_stream = tts.streaming_first_packet + confirm_dur
        if slip < claim_end_chunk:
            false_claim["chunk_frame"] += 1
            false_claim["chunk_event"] += 1
        if slip < claim_end_stream and t_stream_frame > claim_end_stream:
            false_claim["stream_frame"] += 1
        if slip < claim_end_stream and t_evoc > claim_end_stream:
            false_claim["evoc"] += 1
        for k, t_warn in (("chunk_frame", t_chunk_frame),
                          ("chunk_event", t_chunk_event),
                          ("stream_frame", t_stream_frame),
                          ("evoc", t_evoc)):
            if t_warn - slip <= fall_horizon:
                rescue[k] += 1

    def p95(x):
        return float(np.percentile(x, 95))

    out = {
        "event_detect_ms_mean": float(np.mean(slip_lat_ev) * 1000),
        "event_detect_ms_p95": p95(slip_lat_ev) * 1000,
        "frame_detect_ms_mean": float(np.mean(slip_lat_fr) * 1000),
        "frame_detect_ms_p95": p95(slip_lat_fr) * 1000,
        "false_claim_rate": {k: v / n_trials for k, v in false_claim.items()},
        "warning_latency_ms": {k: float(np.mean(v) * 1000) for k, v in react.items()},
        "rescue_rate": {k: v / n_trials for k, v in rescue.items()},
    }
    print("[Demo 2] 抓滑事件 -> 语音告警/修复（200 trials, 30Hz frame baseline）")
    print(f"  detection: event mean={out['event_detect_ms_mean']:.1f}ms "
          f"p95={out['event_detect_ms_p95']:.1f}ms; "
          f"frame mean={out['frame_detect_ms_mean']:.1f}ms "
          f"p95={out['frame_detect_ms_p95']:.1f}ms")
    for k in react:
        print(f"  {k:<13s}: warn_latency={out['warning_latency_ms'][k]:6.1f}ms "
              f"false_claim={out['false_claim_rate'][k]:.3f} "
              f"rescue={out['rescue_rate'][k]:.3f}")
    return out


def run_bargein_benchmark(n_trials: int = 200, seed: int = 1) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    rois = {"slip": SLIP_ROI, "mouth": MOUTH_ROI}
    ev_lat, fr_lat, vad_lat = [], [], []
    overlap = {"event_stream": [], "frame_stream": [], "asr_vad": []}
    stop_latency = 0.020
    for _ in range(n_trials):
        onset = float(rng.uniform(0.1, 1.0))
        stream = simulate_events(
            rois, bursts=[("mouth", onset, onset + 0.35, 700.0)],
            t_end=1.5, bg_rate=8.0, rng=rng)
        t_m = stream.in_roi(MOUTH_ROI)
        fe = detect_event_onsets(t_m, tau=0.02, theta=4.0, refractory=0.08)
        ff = detect_frame_onsets(t_m, fps=30.0, exposure=0.002,
                                 count_thresh=6, refractory=0.08)
        le = max(0.0, fe[0] - onset) if fe else 0.05
        lf = max(0.0, ff[0] - onset) if ff else 1.0 / 30.0
        lv = 0.30
        ev_lat.append(le); fr_lat.append(lf); vad_lat.append(lv)
        overlap["event_stream"].append(le + stop_latency)
        overlap["frame_stream"].append(lf + stop_latency)
        overlap["asr_vad"].append(lv + 0.05)

    out = {
        "event_detect_ms": float(np.mean(ev_lat) * 1000),
        "frame_detect_ms": float(np.mean(fr_lat) * 1000),
        "asr_vad_ms": float(np.mean(vad_lat) * 1000),
        "overlap_ms": {k: float(np.mean(v) * 1000) for k, v in overlap.items()},
    }
    print("[Demo 3] 听者开口事件 -> 机器人打断/让话（barge-in）")
    print(f"  detect: event={out['event_detect_ms']:.1f}ms "
          f"frame={out['frame_detect_ms']:.1f}ms "
          f"asr_vad={out['asr_vad_ms']:.1f}ms")
    print(f"  robot speech overlap after human onset: "
          f"{ {k: round(v, 1) for k, v in out['overlap_ms'].items()} } ms")
    return out


def run_deadline_demo() -> Dict[str, object]:
    affect = Affect("calm", 0.8)
    units = [SpeechUnit("please-wait", 0.50, optional=True),
             SpeechUnit("i-am-grasping-now", 1.40)]
    chunks = []
    print("[Demo 4] 截止时间感知语音压缩/降级")
    for avail in (2.00, 1.60, 1.30, 1.05):
        r = fit_speech_to_deadline(units, affect, avail)
        print(f"  available={avail:.2f}s -> rate_factor={r.rate_factor:.2f} "
              f"degraded={r.degraded} fits={r.fits_deadline} "
              f"kept={[u.text for u in r.units]} dur={r.total_duration:.2f}s")
        chunks.append({"available": avail, "rate_factor": r.rate_factor,
                       "degraded": r.degraded, "fits": r.fits_deadline,
                       "kept": [u.text for u in r.units],
                       "duration": r.total_duration})
    return {"compression": chunks}


def run_gating_demo() -> Dict[str, int]:
    gate = EventSpeechGate()
    ctrl = StreamingSpeechController()
    ev_ok = Evidence(stable_contact=True, slip_active=False)
    ev_slip = Evidence(stable_contact=True, slip_active=True)
    ev_human = Evidence(stable_contact=True, slip_active=False,
                        human_speaking=True)
    confirm = SpeechChunk("CONFIRM", "grasp stable", [
        SpeechUnit("grasp", 0.25), SpeechUnit("stable", 0.30)], issue_t=0.0)
    assert gate.licensed("CONFIRM", ev_ok)
    assert not gate.licensed("CONFIRM", ev_slip)
    assert gate.licensed("WARN", ev_slip)
    assert gate.licensed("YIELD", ev_human)

    u1 = ctrl.speak(confirm, start_t=0.02)
    repaired = ctrl.maybe_repair(0.33, "WARN", "wait slipping", ev_slip)
    print("[Demo 5] 事件门控言语行为 + 句中修复")
    print(f"  CONFIRM licensed={gate.licensed('CONFIRM', ev_ok)}; "
          f"slip during utterance -> repair={repaired}, retracted={u1.retracted}, "
          f"repair_t={u1.repair_t:.3f}s, repairs={ctrl.repairs}")
    blocked = 0
    for act in ("CONFIRM", "REPORT"):
        if not gate.licensed(act, ev_slip):
            blocked += 1
    print(f"  unlicensed CONFIRM/REPORT under slip blocked={blocked}")
    return {"repairs": ctrl.repairs, "blocked": blocked}


def demo() -> None:
    print("=" * 74)
    print("EVOC-EMBC self-check demo")
    print("=" * 74)
    run_alignment_demo()
    print("-" * 74)
    run_slip_benchmark()
    print("-" * 74)
    run_bargein_benchmark()
    print("-" * 74)
    run_deadline_demo()
    print("-" * 74)
    run_gating_demo()
    print("=" * 74)


if __name__ == "__main__":
    demo()
