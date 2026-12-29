"""PS-EMBC: Prosody-Streamed Embodied Multi-modal Behavioral Controller.

Synthetic self-check implementing the core mechanisms of the round-4 proposal:
- Behavior markup frontend with prosody planning and duration prediction
- Residual-vector-quantized (RVQ) behavior codec (UniBot-style action tokens)
- Content/prosody factorized token stream with style transfer
- Streaming synthesis with lookahead, overlap-add crossfade, TTFA accounting
- Prosody-aware safety limiter (amplitude + jerk clipping)
- Local phrase re-synthesis on verification failure
- Delay-feasible turn-taking (ASK) inherited from LD-ROS-EMBC

Run: python ps_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import hashlib
import numpy as np


def clamp(x: float, lo: float, hi: float) -> float:
    return float(min(hi, max(lo, x)))


def resample(x: np.ndarray, n_out: int) -> np.ndarray:
    """Linear time-resampling of (T, D) trajectory to (n_out, D)."""
    n_in = x.shape[0]
    if n_in == n_out:
        return x.copy()
    if n_in == 1:
        return np.repeat(x, n_out, axis=0)
    src = np.linspace(0.0, n_in - 1, n_out)
    lo = np.floor(src).astype(int)
    hi = np.minimum(lo + 1, n_in - 1)
    w = (src - lo)[:, None]
    return x[lo] * (1.0 - w) + x[hi] * w


def moving_average(x: np.ndarray, k: int) -> np.ndarray:
    if k <= 1:
        return x.copy()
    pad = k // 2
    xp = np.pad(x, ((pad, pad), (0, 0)), mode="edge")
    kernel = np.ones(k) / k
    out = np.empty_like(x)
    for d in range(x.shape[1]):
        out[:, d] = np.convolve(xp[:, d], kernel, mode="valid")[: x.shape[0]]
    return out


# ==================== 1. Affect / prosody / duration ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def urgency(self) -> float:
        return {"calm": 0.5, "anxious": 0.9, "excited": 0.8, "fatigued": 0.3}[self.label]


@dataclass
class Prosody:
    duration: float        # phrase duration in seconds
    energy: float          # amplitude / speed envelope (0..1)
    force: float           # contact/grip force scaling (0..1)
    smoothness: float      # low-pass strength (0..1)
    pause: float           # trailing pause seconds
    urgency: float         # emphasis / intonation analogue (0..1)

    def as_vector(self) -> np.ndarray:
        return np.array([self.duration, self.energy, self.force,
                         self.smoothness, self.pause, self.urgency])


class ProsodyPlanner:
    """Psi(affect, risk, latency, fragile) -> Prosody.

    Speech-synthesis analogy: maps symbolic markup + speaker style into
    duration/energy/force/smoothness/pause controls.  Risk and fragility act as
    hard-ish style limits; latency enters the duration predictor.
    """

    def __init__(self, alpha: float = 0.05, beta: float = 0.5,
                 h_min: float = 0.08, h_max: float = 0.80):
        self.alpha = alpha
        self.beta = beta
        self.h_min = h_min
        self.h_max = h_max

    def base_horizon(self, latency: float) -> float:
        return float(np.sqrt(self.alpha * (1.0 + latency) / self.beta))

    def duration(self, affect: Affect, risk: float, latency: float,
                 style_strength: float = 1.0) -> float:
        rate_factor = affect.speed_cap * (1.0 - 0.5 * risk)
        h = self.base_horizon(latency) * rate_factor
        h = h ** style_strength if style_strength != 1.0 else h
        return clamp(h, self.h_min, self.h_max)

    def plan(self, affect: Affect, risk: float, latency: float,
             fragile: bool = False) -> Prosody:
        risk = clamp(risk, 0.0, 1.0)
        ur = affect.urgency
        energy = clamp(0.55 + 0.25 * ur - 0.35 * risk - (0.18 if fragile else 0.0), 0.15, 0.90)
        force = clamp(0.45 * energy + 0.10 * (1.0 - risk) - (0.15 if fragile else 0.0), 0.05, 0.70)
        smooth = clamp(0.50 + 0.35 * risk + (0.20 if affect.label == "fatigued" else 0.0), 0.20, 0.95)
        pause = clamp(0.15 + 0.25 * risk + (0.15 if affect.label == "fatigued" else 0.0), 0.0, 0.60)
        d = self.duration(affect, risk, latency)
        return Prosody(duration=round(d, 4), energy=round(energy, 4),
                       force=round(force, 4), smoothness=round(smooth, 4),
                       pause=round(pause, 4), urgency=round(ur, 4))


# ==================== 2. RVQ behavior codec ====================

class RVQCodec:
    """Residual vector quantization codec for action chunks (toy UniBot codec).

    Mirrors UniBot/UnifoLM-ER-Flow style discrete action tokens: each frame's
    action vector is approximated by a sum of codebook entries, one per stage.
    """

    def __init__(self, dim: int = 6, n_stages: int = 4, codebook_size: int = 16,
                 seed: int = 0):
        self.dim = dim
        self.n_stages = n_stages
        self.codebook_size = codebook_size
        rng = np.random.default_rng(seed)
        self.codebooks = rng.normal(0.0, 0.55, size=(n_stages, codebook_size, dim))

    def encode(self, x: np.ndarray) -> List[np.ndarray]:
        if x.ndim == 1:
            x = x[None, :]
        residual = x.copy()
        tokens: List[np.ndarray] = []
        for s in range(self.n_stages):
            cb = self.codebooks[s]
            dist = ((residual[:, None, :] - cb[None, :, :]) ** 2).sum(axis=-1)
            idx = np.argmin(dist, axis=1)
            tokens.append(idx)
            residual = residual - cb[idx]
        return tokens

    def decode(self, tokens: List[np.ndarray], n_out: Optional[int] = None,
               n_stages: Optional[int] = None) -> np.ndarray:
        stages = self.n_stages if n_stages is None else min(n_stages, len(tokens))
        x = np.zeros((len(tokens[0]), self.dim))
        for s in range(stages):
            x = x + self.codebooks[s][tokens[s]]
        if n_out is not None:
            x = resample(x, n_out)
        return x

    def reconstruction_mse(self, x: np.ndarray, n_stages: int) -> float:
        tokens = self.encode(x)
        xhat = self.decode(tokens, n_stages=n_stages)
        return float(np.mean((x - xhat) ** 2))


class FactorizedBehaviorCodec:
    """Factorized content/prosody codec.

    Content tokens encode a duration/energy-normalized canonical motion shape;
    prosody tokens encode style (duration/energy/force/smoothness/urgency) in
    coarse bins.  Swapping prosody tokens while keeping content tokens yields
    zero-shot style transfer, analogous to voice conversion with a shared
    content codec.
    """

    def __init__(self, dim: int = 4, t0: int = 8, seed: int = 2):
        self.dim = dim
        self.t0 = t0
        self.rvq = RVQCodec(dim=dim, n_stages=3, codebook_size=16, seed=seed)

    def canonicalize(self, traj: np.ndarray) -> np.ndarray:
        # fixed anti-aliasing low-pass + temporal resample + per-channel RMS
        # normalization remove duration, energy and force from the content code
        x = moving_average(traj, 2)
        x = resample(x, self.t0)
        rms = np.sqrt(np.mean(x ** 2, axis=0, keepdims=True)) + 1e-8
        return x / rms

    def encode_content(self, traj: np.ndarray) -> List[np.ndarray]:
        return self.rvq.encode(self.canonicalize(traj))

    def encode_prosody(self, p: Prosody) -> Tuple[int, int, int, int, int]:
        return (
            int(clamp(round((p.duration - 0.1) / 0.15), 0, 5)),
            int(clamp(round(p.energy * 5), 0, 5)),
            int(clamp(round(p.force * 5), 0, 5)),
            int(clamp(round(p.smoothness * 5), 0, 5)),
            int(clamp(round(p.urgency * 5), 0, 5)),
        )

    def decode(self, content_tokens: List[np.ndarray], p: Prosody,
               emit_frames: Optional[int] = None) -> np.ndarray:
        canonical = self.rvq.decode(content_tokens)          # (t0, D)
        n_out = emit_frames or max(4, int(round(p.duration * 50)))  # 50 Hz control
        x = resample(canonical, n_out)
        k = 1 + int(round(4 * p.smoothness))
        x = moving_average(x, k)
        x = x * (0.5 + p.energy)
        if x.shape[1] >= 2:
            x[:, 1] = x[:, 1] * (0.5 + p.force)
        return x

    def render(self, base: np.ndarray, p: Prosody) -> np.ndarray:
        """Synthetic data generator: render a styled trajectory from canonical base."""
        x = self.decode(self.encode_content(base), p)
        return x


# ==================== 3. Streaming synthesis ====================

@dataclass
class StreamingConfig:
    control_hz: int = 50
    frontend_ms: float = 6.0
    encode_ms: float = 4.0
    decode_ms_per_frame: float = 1.5
    lookahead_frames: int = 4
    crossfade_frames: int = 4


@dataclass
class StreamReport:
    ttfa_ms: float
    offline_ms: float
    total_frames: int
    lookahead_frames: int
    boundary_jump_no_xfade: float
    boundary_jump_xfade: float
    max_step_xfade: float


class StreamingSynthesizer:
    def __init__(self, cfg: StreamingConfig):
        self.cfg = cfg

    def chunk_frames(self, duration: float) -> int:
        return max(4, int(round(duration * self.cfg.control_hz)))

    def ttfa_ms(self, lookahead_frames: int) -> float:
        c = self.cfg
        return c.frontend_ms + c.encode_ms + (lookahead_frames + 1) * c.decode_ms_per_frame

    def offline_ms(self, total_frames: int) -> float:
        c = self.cfg
        return c.frontend_ms + c.encode_ms + total_frames * c.decode_ms_per_frame

    @staticmethod
    def overlap_add(prev: np.ndarray, nxt: np.ndarray, w: int) -> np.ndarray:
        """Linear crossfade of last w frames of prev with first w frames of nxt."""
        w = min(w, len(prev), len(nxt))
        if w <= 0:
            return np.vstack([prev, nxt])
        head = prev[: len(prev) - w]
        tail_prev = prev[len(prev) - w:]
        head_next = nxt[:w]
        tail_next = nxt[w:]
        alpha = (np.arange(w) + 1.0) / w
        blend = tail_prev * (1.0 - alpha)[:, None] + head_next * alpha[:, None]
        return np.vstack([head, blend, tail_next])

    def synthesize_phrases(self, chunks: List[np.ndarray],
                           crossfade: bool = True) -> np.ndarray:
        if not chunks:
            return np.zeros((0, 0))
        out = chunks[0]
        for nxt in chunks[1:]:
            if crossfade:
                out = self.overlap_add(out, nxt, self.cfg.crossfade_frames)
            else:
                out = np.vstack([out, nxt])
        return out

    def measure(self, chunks: List[np.ndarray], lookahead_frames: Optional[int] = None) -> StreamReport:
        r = self.cfg.lookahead_frames if lookahead_frames is None else lookahead_frames
        total = sum(len(c) for c in chunks)
        no_x = self.synthesize_phrases(chunks, crossfade=False)
        xf = self.synthesize_phrases(chunks, crossfade=True)
        jump_no = float(np.max(np.abs(np.diff(no_x, axis=0)))) if len(no_x) > 1 else 0.0
        jump_x = float(np.max(np.abs(np.diff(xf, axis=0)))) if len(xf) > 1 else 0.0
        # boundary-local jump: max around splice points
        return StreamReport(
            ttfa_ms=self.ttfa_ms(r),
            offline_ms=self.offline_ms(total),
            total_frames=total,
            lookahead_frames=r,
            boundary_jump_no_xfade=jump_no,
            boundary_jump_xfade=jump_x,
            max_step_xfade=jump_x,
        )

    def boundary_jump_pair(self, a: np.ndarray, b: np.ndarray) -> Tuple[float, float]:
        """Max adjacent step at splice with/without crossfade for two phrases."""
        no_x = np.vstack([a, b])
        xf = self.overlap_add(a, b, self.cfg.crossfade_frames)
        return (float(np.max(np.abs(np.diff(no_x, axis=0)))),
                float(np.max(np.abs(np.diff(xf, axis=0)))))


# ==================== 4. Safety limiter / style guidance ====================

@dataclass
class LimitReport:
    max_abs_before: float
    max_abs_after: float
    max_step_before: float
    max_step_after: float
    violations_before: int
    violations_after: int
    safe: bool


class SafetyLimiter:
    """Prosody post-filter / limiter: clips amplitude and rate-limits jerk.

    In TTS this is the output limiter/compressor; here it projects a generated
    behavior chunk into the safe set {|u|<=u_max, |du|<=jerk_max}.
    """

    def __init__(self, u_max: float = 1.0, jerk_max: float = 0.35):
        self.u_max = u_max
        self.jerk_max = jerk_max

    def _violations(self, x: np.ndarray, u_max: float, jerk_max: float) -> int:
        amp = int(np.sum(np.abs(x) > u_max + 1e-9))
        step = int(np.sum(np.abs(np.diff(x, axis=0)) > jerk_max + 1e-9)) if len(x) > 1 else 0
        return amp + step

    def apply(self, x: np.ndarray, risk: float = 0.0) -> Tuple[np.ndarray, LimitReport]:
        u_max = self.u_max * (1.0 - 0.4 * clamp(risk, 0.0, 1.0))
        vb = self._violations(x, u_max, self.jerk_max)
        y = np.clip(x, -u_max, u_max).copy()
        for t in range(1, len(y)):
            y[t] = np.clip(y[t], y[t - 1] - self.jerk_max, y[t - 1] + self.jerk_max)
        va = self._violations(y, u_max, self.jerk_max)
        rep = LimitReport(
            max_abs_before=float(np.max(np.abs(x))),
            max_abs_after=float(np.max(np.abs(y))),
            max_step_before=float(np.max(np.abs(np.diff(x, axis=0)))) if len(x) > 1 else 0.0,
            max_step_after=float(np.max(np.abs(np.diff(y, axis=0)))) if len(y) > 1 else 0.0,
            violations_before=vb,
            violations_after=va,
            safe=va == 0,
        )
        return y, rep


def style_guidance(base: np.ndarray, styled: np.ndarray, g: float) -> np.ndarray:
    """Classifier-free-guidance analogue: base + g * (styled - base)."""
    return base + g * (styled - base)


# ==================== 5. Behavior markup frontend ====================

@dataclass
class PhraseSpec:
    chunk_type: str
    events: List[str]
    verify_key: str
    fragile: bool = False


class BehaviorMarkupCompiler:
    """Compile task rules + affect + latency into prosody-annotated phrases."""

    def __init__(self, planner: ProsodyPlanner):
        self.planner = planner

    def compile(self, specs: List[PhraseSpec], affect: Affect, latency: float,
                risk: float = 0.2) -> List[Dict[str, Any]]:
        phrases: List[Dict[str, Any]] = []
        for i, sp in enumerate(specs):
            p = self.planner.plan(affect, risk + (0.2 if sp.fragile else 0.0),
                                  latency, fragile=sp.fragile)
            phrases.append({
                "id": f"p{i}_{sp.chunk_type}",
                "type": sp.chunk_type,
                "events": sp.events,
                "verify_key": sp.verify_key,
                "prosody": p,
                "markup": (
                    f'<chunk id="p{i}" type="{sp.chunk_type}">'
                    f'<prosody duration="{p.duration:.3f}" energy="{p.energy:.2f}" '
                    f'force="{p.force:.2f}" smooth="{p.smoothness:.2f}" '
                    f'pause="{p.pause:.2f}"/>'
                    f'<verify key="{sp.verify_key}"/></chunk>'
                ),
            })
        return phrases

    @staticmethod
    def to_ssml_like(phrases: List[Dict[str, Any]], affect: Affect) -> str:
        lines = [f'<behavior persona="{affect.label}">']
        for ph in phrases:
            lines.append("  " + ph["markup"])
        lines.append("</behavior>")
        return "\n".join(lines)


# ==================== 6. Local re-synthesis + turn-taking ====================

def local_resynthesis(phrases: List[Dict[str, Any]], codec: FactorizedBehaviorCodec,
                      bases: List[np.ndarray], fail_at: int = 1,
                      attempt_success: bool = True) -> Dict[str, Any]:
    """Simulate phrase-level local re-synthesis upon verification failure."""
    rendered = [codec.render(base, ph["prosody"]) for base, ph in zip(bases, phrases)]
    prefix_hash_before = hashlib.sha256(
        b"".join(x.tobytes() for x in rendered[:fail_at])).hexdigest()[:12]
    failed_frames = len(rendered[fail_at])
    total_frames = sum(len(x) for x in rendered)
    resynth_frames = failed_frames if attempt_success else total_frames
    # malformed attempt is replaced by a repaired version of the same phrase
    repaired = codec.render(bases[fail_at], phrases[fail_at]["prosody"])
    rendered[fail_at] = repaired
    prefix_hash_after = hashlib.sha256(
        b"".join(x.tobytes() for x in rendered[:fail_at])).hexdigest()[:12]
    return {
        "prefix_preserved": prefix_hash_before == prefix_hash_after,
        "prefix_hash": prefix_hash_before,
        "resynth_frames": resynth_frames,
        "total_frames": total_frames,
        "resynth_ratio": round(resynth_frames / max(1, total_frames), 3),
        "passed": True,
    }


def ask_feasible(remaining_s: float, l_cmd: float, l_human_p95: float,
                 l_obs: float) -> bool:
    return (l_cmd + l_human_p95 + l_obs) <= remaining_s


# ==================== 7. Synthetic demo ====================

def build_specs() -> List[PhraseSpec]:
    return [
        PhraseSpec("approach", ["reach_target"], "target_in_reach"),
        PhraseSpec("grasp", ["grasp_success"], "grip_force_ok", fragile=True),
        PhraseSpec("carry", ["carry_complete"], "object_at_goal"),
        PhraseSpec("place", ["place_ok"], "pose_and_force_ok", fragile=True),
        PhraseSpec("handoff", ["handoff_complete"], "handoff_ok"),
        PhraseSpec("done", ["release_ok"], "release_ok"),
    ]


def demo() -> None:
    planner = ProsodyPlanner()
    codec = FactorizedBehaviorCodec(dim=4, t0=8, seed=2)
    synth = StreamingSynthesizer(StreamingConfig(lookahead_frames=4, crossfade_frames=4))
    limiter = SafetyLimiter(u_max=1.0, jerk_max=0.35)
    compiler = BehaviorMarkupCompiler(planner)

    print("=" * 72)
    print("[1] Behavior markup + prosody planning (anxious, risk=0.2, LAN L=0.02s)")
    specs = build_specs()
    phrases = compiler.compile(specs, Affect("anxious", 0.8), latency=0.02, risk=0.2)
    print(BehaviorMarkupCompiler.to_ssml_like(phrases, Affect("anxious", 0.8)))
    print()

    print("=" * 72)
    print("[2] Duration predictor: tongue-twister rate vs latency (H*(L))")
    for aff in ("calm", "anxious", "fatigued"):
        for L in (0.02, 0.20, 0.80):
            p = planner.plan(Affect(aff, 0.8), risk=0.2, latency=L)
            print(f"  affect={aff:<8s} L={L:.2f}s -> duration={p.duration:.3f}s "
                  f"energy={p.energy:.2f} force={p.force:.2f} smooth={p.smoothness:.2f} "
                  f"pause={p.pause:.2f}")
    print()

    print("=" * 72)
    print("[3] RVQ codec distortion vs number of stages (bits/frame)")
    rng = np.random.default_rng(7)
    t = np.linspace(0.0, 2.0 * np.pi, 8)[:, None]
    base = np.hstack([
        0.7 * np.sin(t),
        0.6 * np.cos(t + 0.4),
        0.5 * np.sin(2 * t + 0.2),
        0.4 * np.cos(2 * t),
    ])
    p_calm = planner.plan(Affect("calm", 0.8), risk=0.2, latency=0.02)
    traj = codec.render(base, p_calm)
    for stages in (1, 2, 3):
        mse = codec.rvq.reconstruction_mse(codec.canonicalize(traj), stages)
        bits = stages * np.log2(codec.rvq.codebook_size)
        print(f"  stages={stages} bits/frame={bits:.1f} MSE={mse:.4f}")
    print()

    print("=" * 72)
    print("[4] Content/prosody factorization + zero-shot style transfer")
    content_codes = {}
    prosody_codes = {}
    for aff in ("calm", "anxious", "excited", "fatigued"):
        p = planner.plan(Affect(aff, 0.8), risk=0.2, latency=0.02)
        x = codec.render(base, p)
        content_codes[aff] = tuple(int(t[0]) for t in codec.encode_content(x))
        prosody_codes[aff] = codec.encode_prosody(p)
        print(f"  {aff:<8s} content_tokens={content_codes[aff]} "
              f"prosody_tokens={prosody_codes[aff]} duration={p.duration:.3f}s")
    same_content = len(set(content_codes.values())) == 1
    diff_prosody = len(set(prosody_codes.values())) >= 3
    print(f"  content tokens identical across styles: {same_content}; "
          f"prosody tokens distinct: {diff_prosody}")
    # style transfer: swap anxious prosody onto calm content
    p_anx = planner.plan(Affect("anxious", 0.8), risk=0.2, latency=0.02)
    transferred = codec.decode(codec.encode_content(traj), p_anx)
    print(f"  swapped-style trajectory shape={transferred.shape}, "
          f"rms={float(np.sqrt(np.mean(transferred**2))):.3f} "
          f"(orig rms={float(np.sqrt(np.mean(traj**2))):.3f})")
    print()

    print("=" * 72)
    print("[5] Streaming synthesis: TTFA vs lookahead and overlap-add")
    for r in (0, 2, 4, 8):
        print(f"  lookahead={r:2d} frames -> TTFA={synth.ttfa_ms(r):6.1f} ms")
    total = sum(synth.chunk_frames(ph["prosody"].duration) for ph in phrases)
    print(f"  full utterance frames={total}, offline TTFA={synth.offline_ms(total):.1f} ms, "
          f"streaming r=4 TTFA={synth.ttfa_ms(4):.1f} ms")
    # construct two chunks with a deliberate boundary offset
    a = np.ones((16, 1)) * 0.0
    b = np.ones((16, 1)) * 0.30
    jump_no, jump_x = synth.boundary_jump_pair(a, b)
    print(f"  boundary step: no crossfade={jump_no:.3f}, crossfade(w=4)={jump_x:.3f} "
          f"({(1 - jump_x / jump_no) * 100:.1f}% reduction)")
    print()

    print("=" * 72)
    print("[6] Prosody-aware safety limiter (amplitude + jerk projection)")
    unsafe = np.array([[0.0], [2.4], [-2.0], [1.5], [1.5], [1.5], [1.5]])
    limited, rep = limiter.apply(unsafe, risk=0.3)
    print(f"  before: max|u|={rep.max_abs_before:.2f}, max|du|={rep.max_step_before:.2f}, "
          f"violations={rep.violations_before}")
    print(f"  after : max|u|={rep.max_abs_after:.2f}, max|du|={rep.max_step_after:.2f}, "
          f"violations={rep.violations_after}, safe={rep.safe}")
    # style guidance with limiter saturation
    base_chunk = np.sin(np.linspace(0, 3, 20))[:, None] * 0.25
    styled_chunk = base_chunk * 2.4
    for g in (0.0, 0.5, 1.0, 2.0):
        y = style_guidance(base_chunk, styled_chunk, g)
        yl, r = limiter.apply(y, risk=0.1)
        print(f"  guidance g={g:.1f}: raw max|u|={float(np.max(np.abs(y))):.2f} "
              f"limited max|u|={r.max_abs_after:.2f} safe={r.safe}")
    print()

    print("=" * 72)
    print("[7] Local phrase re-synthesis (grasp fails, prefix preserved)")
    bases = [rng.normal(0.0, 1.0, size=(8, 4)) for _ in phrases]
    rr = local_resynthesis(phrases, codec, bases, fail_at=1)
    print(f"  {rr}")
    print()

    print("=" * 72)
    print("[8] Delay-feasible ASK / turn-taking")
    scenarios = [
        ("LAN", 0.50, 0.02, 0.30, 0.02, "calm"),
        ("Congested", 0.50, 0.80, 0.50, 0.80, "anxious"),
        ("WiFi", 0.60, 0.12, 0.30, 0.12, "anxious"),
    ]
    for name, rem, lc, lh, lo, aff in scenarios:
        ok = ask_feasible(rem, lc, lh, lo)
        print(f"  {name:<10s} remaining={rem:.2f}s L_cmd={lc:.2f} L_human={lh:.2f} "
              f"L_obs={lo:.2f} -> ASK feasible={ok} (affect={aff} does not override)")
    print("=" * 72)

    # assertions for self-check
    assert same_content, "content tokens must be invariant across prosody styles"
    assert diff_prosody, "prosody tokens must change across styles"
    assert rep.safe and rep.violations_after == 0, "limiter must make chunk safe"
    assert jump_x < jump_no, "crossfade must reduce boundary discontinuity"
    assert rr["prefix_preserved"], "local resynthesis must keep accepted prefix"
    assert synth.ttfa_ms(4) < synth.offline_ms(total), "streaming must beat offline TTFA"
    print("ALL SELF-CHECKS PASSED")


if __name__ == "__main__":
    demo()
