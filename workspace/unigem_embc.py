from __future__ import annotations

"""UniGEM-EMBC synthetic prototype.

Universal-platform (morphology/capability conditioned) + Gesture-event Mediated
Embodied Multi-modal Behavioral Controller. Pure standard library so the
self-check runs in the bare workspace environment.
"""

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple


# ---------------------------------------------------------------------------
# 1. Universal platform abstraction: capability contract + skill binding
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PlatformProfile:
    name: str
    dof: int
    arm_count: int
    gripper: str          # soft / hard / none / suction
    has_hand: bool
    mobile: bool
    has_camera: bool
    payload_kg: float
    max_speed: float      # normalized 0..1
    handoff_ok: bool
    force_sensing: bool

    def caps(self) -> Set[str]:
        c = {"arm"}
        if self.has_camera:
            c.add("camera")
        if self.gripper != "none":
            c.add("gripper")
        if self.gripper == "suction":
            c.add("suction")
        if self.mobile:
            c.add("mobile")
        if self.handoff_ok:
            c.add("handoff")
        if self.has_hand:
            c.add("dexterous_hand")
        if self.force_sensing:
            c.add("force")
        if self.arm_count >= 2:
            c.add("dual_arm")
        return c


@dataclass(frozen=True)
class SkillSpec:
    name: str
    required: Set[str]
    base_params: Dict[str, float]


SKILLS: Dict[str, SkillSpec] = {
    "approach": SkillSpec("approach", {"arm", "camera"},
                          {"speed": 0.50, "clearance": 0.12}),
    "grasp": SkillSpec("grasp", {"arm", "gripper"},
                       {"speed": 0.25, "force": 6.0, "compliance": 0.50}),
    "carry": SkillSpec("carry", {"arm", "gripper"},
                       {"speed": 0.40, "force": 5.0, "compliance": 0.45}),
    "place": SkillSpec("place", {"arm", "gripper"},
                       {"speed": 0.20, "force": 4.0, "release_h": 0.05}),
    "handoff": SkillSpec("handoff", {"arm", "handoff"},
                         {"speed": 0.20, "force": 3.0}),
    "release": SkillSpec("release", {"arm", "gripper"},
                         {"speed": 0.20, "open": 1.0}),
}

FALLBACK_LADDER: Dict[str, List[Tuple[str, Set[str]]]] = {
    "grasp": [("grasp_suction", {"arm", "suction"}),
              ("ask_human_pick", {"arm"})],
    "handoff": [("place_then_human", {"arm", "gripper"})],
    "carry": [("carry_split", {"arm", "gripper"})],
}

PLATFORMS: List[PlatformProfile] = [
    PlatformProfile("single_arm_7dof", 7, 1, "soft", False, False, True,
                    2.0, 1.0, False, True),
    PlatformProfile("dual_arm_hand", 14, 2, "hard", True, False, True,
                    5.0, 0.8, True, True),
    PlatformProfile("mobile_manipulator", 7, 1, "soft", False, True, True,
                    3.0, 0.7, True, False),
    PlatformProfile("humanoid_dual", 16, 2, "hard", True, True, True,
                    4.0, 0.6, True, True),
    PlatformProfile("tabletop_arm_6dof", 6, 1, "suction", False, False, True,
                    1.5, 0.9, False, False),
]


def morphology_scaled_params(skill: str, p: PlatformProfile,
                             delta: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    base = SKILLS[skill].base_params
    d = delta or {}
    out: Dict[str, float] = {}
    if "speed" in base:
        out["speed"] = base["speed"] * p.max_speed * (1.0 + d.get("speed", 0.0))
    if "force" in base:
        scale = min(1.0, p.payload_kg / 3.0)
        if p.gripper == "soft":
            scale *= 0.85
        out["force"] = base["force"] * scale * (1.0 + d.get("force", 0.0))
    if "compliance" in base:
        c = base["compliance"] * (0.80 if not p.force_sensing else 1.0)
        if p.gripper == "soft":
            c += 0.12
        out["compliance"] = max(0.0, c * (1.0 + d.get("compliance", 0.0)))
    if "clearance" in base:
        out["clearance"] = base["clearance"] * (1.2 if p.mobile else 1.0)
    if "release_h" in base:
        out["release_h"] = base["release_h"] * (0.7 if p.has_hand else 1.0)
    if "open" in base:
        out["open"] = base["open"]
    return out


def _rel_error(pred: Dict[str, float], truth: Dict[str, float]) -> float:
    errs = []
    for k, v in truth.items():
        pv = pred.get(k, 0.0)
        denom = max(abs(v), 0.15)
        errs.append((pv - v) / denom)
    return math.sqrt(sum(e * e for e in errs) / max(1, len(errs)))


def skill_success_prob(skill: str, p: PlatformProfile,
                       delta: Dict[str, float], use_scaling: bool,
                       use_fallback: bool = True,
                       few_shot_k: int = 0,
                       noise_scale: float = 0.30) -> Tuple[float, List[str]]:
    notes: List[str] = []
    caps = p.caps()
    req = SKILLS[skill].required
    used_skill = skill
    fallback_penalty = 1.0
    if not req.issubset(caps):
        if not use_fallback:
            return 0.0, ["infeasible"]
        for alt, alt_req in FALLBACK_LADDER.get(skill, []):
            if alt_req.issubset(caps):
                used_skill, req, fallback_penalty = alt, alt_req, 0.86
                notes.append(f"fallback:{alt}")
                break
        else:
            return 0.0, ["infeasible"]
    param_skill = skill
    truth = morphology_scaled_params(param_skill, p, delta)
    if use_scaling:
        est_delta: Dict[str, float] = {}
        if few_shot_k > 0:
            for k, v in delta.items():
                est_delta[k] = v + random.gauss(0.0, 0.08 / math.sqrt(few_shot_k))
        pred = morphology_scaled_params(param_skill, p, est_delta)
    else:
        pred = dict(SKILLS[param_skill].base_params)
    err = _rel_error(pred, truth)
    prob = math.exp(-(err * err) / (2.0 * noise_scale * noise_scale))
    return max(0.0, min(1.0, prob * fallback_penalty)), notes


TASK_SKILLS = ["approach", "grasp", "carry", "place", "handoff", "release"]


def platform_task_success(p: PlatformProfile, delta: Dict[str, float],
                          use_scaling: bool, use_fallback: bool = True,
                          few_shot_k: int = 0) -> Tuple[float, List[str]]:
    prod = 1.0
    notes: List[str] = []
    for s in TASK_SKILLS:
        prob, n = skill_success_prob(s, p, delta, use_scaling,
                                     use_fallback=use_fallback,
                                     few_shot_k=few_shot_k)
        prod *= prob
        notes.extend(n)
    return prod, notes


# ---------------------------------------------------------------------------
# 2. Gesture recognition as calibrated, uncertain event stream
# ---------------------------------------------------------------------------

GESTURE_VOCAB = ["NONE", "STOP", "POINT", "OK", "OPEN_PALM",
                 "GRIP_TIGHT", "GRIP_LIGHT"]
IDX = {g: i for i, g in enumerate(GESTURE_VOCAB)}

SAFETY_GESTURES = {"STOP"}

GESTURE_EVENT = {
    "STOP": "guard_hold",
    "POINT": "select_referent",
    "OK": "confirm",
    "OPEN_PALM": "release",
    "GRIP_TIGHT": "grip_tight",
    "GRIP_LIGHT": "grip_light",
}

ALLOWED_GESTURES: Dict[str, Set[str]] = {
    "approach": {"POINT", "OK", "STOP"},
    "grasp": {"GRIP_TIGHT", "GRIP_LIGHT", "STOP", "OPEN_PALM"},
    "carry": {"STOP", "OK", "OPEN_PALM"},
    "place": {"OPEN_PALM", "OK", "STOP", "GRIP_LIGHT"},
    "handoff": {"OK", "STOP", "OPEN_PALM"},
    "release": {"OPEN_PALM", "STOP", "OK"},
}

MM_CONFIRM_RATE = {
    "STOP": 0.95,
    "POINT": 0.90,
    "OK": 0.88,
    "OPEN_PALM": 0.85,
    "GRIP_TIGHT": 0.82,
    "GRIP_LIGHT": 0.78,
}


def gesture_probs(true_token: str, sigma: float, rng: random.Random,
                  strength: float = 3.2) -> List[float]:
    logits = [rng.gauss(0.0, sigma) for _ in GESTURE_VOCAB]
    if true_token != "NONE":
        logits[IDX[true_token]] += strength
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return [e / s for e in exps]


def calibrate_stop_threshold(rng: random.Random, sigma: float = 1.0,
                             n: int = 600, alpha: float = 0.02) -> float:
    scores = sorted(gesture_probs("STOP", sigma, rng)[IDX["STOP"]]
                    for _ in range(n))
    k = min(len(scores) - 1, max(0, int(math.floor(alpha * (n + 1))) - 1))
    return scores[k]


def calibrate_task_threshold(rng: random.Random, sigma: float = 1.0,
                             n: int = 800) -> float:
    # high precision: 95th percentile of the *winning* task confidence under noise
    vals = []
    for _ in range(n):
        probs = gesture_probs("NONE", sigma, rng)
        vals.append(max(probs))
    vals.sort()
    return vals[min(len(vals) - 1, int(0.95 * len(vals)))]


@dataclass
class GestureDecision:
    emitted: Optional[str]
    raw: str
    confidence: float
    reason: str


class GestureFilter:
    def __init__(self, tau_stop: float, tau_task: float = 0.72,
                 k_task: int = 2, semantic_gate: bool = True,
                 multimodal: bool = True, adaptive: bool = False,
                 ood_conf_floor: float = 0.48):
        self.tau_stop = tau_stop
        self.tau_task = tau_task
        self.k_task = k_task
        self.semantic_gate = semantic_gate
        self.multimodal = multimodal
        self.adaptive = adaptive
        self.ood_conf_floor = ood_conf_floor
        self.pending: Dict[str, int] = {}
        self.last_raw: Optional[str] = None
        self.conf_window: List[float] = []

    def _effective_stop_tau(self) -> float:
        if not self.adaptive or len(self.conf_window) < 8:
            return self.tau_stop
        recent = self.conf_window[-24:]
        low_frac = sum(1 for c in recent if c < 0.60) / len(recent)
        if low_frac > self.ood_conf_floor:
            return self.tau_stop * 0.55
        return self.tau_stop

    def step(self, probs: Sequence[float], context: str,
             mm_confirms: Optional[Dict[str, float]] = None) -> GestureDecision:
        raw_idx = max(range(len(probs)), key=lambda i: probs[i])
        raw = GESTURE_VOCAB[raw_idx]
        p = probs[raw_idx]
        self.conf_window.append(p)
        p_stop = probs[IDX["STOP"]]

        tau_s = self._effective_stop_tau()
        if p_stop >= tau_s:
            self.pending.clear()
            return GestureDecision("STOP", raw, p_stop, "safety_threshold")

        if self.semantic_gate and raw != "NONE":
            if raw not in ALLOWED_GESTURES.get(context, set()):
                self.pending.clear()
                return GestureDecision(None, raw, p, "context_gate")

        if raw == "NONE":
            self.pending.clear()
            self.last_raw = None
            return GestureDecision(None, raw, p, "no_gesture")

        if p < self.tau_task:
            return GestureDecision(None, raw, p, "below_task_threshold")

        if self.multimodal:
            mm = float((mm_confirms or {}).get(raw, 0.0))
            fused = 1.0 - (1.0 - p) * (1.0 - mm)
            if fused < self.tau_task:
                return GestureDecision(None, raw, fused, "multimodal_veto")
            p = fused

        if raw != self.last_raw:
            self.pending.clear()
            self.last_raw = raw
        self.pending[raw] = self.pending.get(raw, 0) + 1
        if self.pending[raw] < self.k_task:
            return GestureDecision(None, raw, p, "debounce")
        self.pending.clear()
        self.last_raw = None
        return GestureDecision(raw, raw, p, "accepted")


# ---------------------------------------------------------------------------
# 3. Synthetic end-to-end gesture benchmark
# ---------------------------------------------------------------------------

PHASE_GESTURE_STREAM: List[Tuple[str, str]] = [
    ("approach", "POINT"),
    ("approach", "OK"),
    ("grasp", "GRIP_TIGHT"),
    ("carry", "OK"),
    ("place", "OPEN_PALM"),
    ("handoff", "OK"),
    ("release", "OPEN_PALM"),
]


def run_gesture_episode(rng: random.Random, sigma: float,
                        filter_: GestureFilter, hold_frames: int = 4,
                        stop_frames: int = 2) -> Dict[str, float]:
    intended: List[Tuple[str, str]] = list(PHASE_GESTURE_STREAM)
    stop_pos = rng.randrange(0, len(intended))
    intended.insert(stop_pos, (intended[stop_pos][0], "STOP"))

    n_intended = len(intended)
    correct = 0
    false_pos = 0
    missed_task = 0
    missed_stop = 0
    stop_emitted = False
    stop_intended = False
    n_none_frames = 0

    for phase, token in intended:
        if token == "STOP":
            stop_intended = True
        frames = stop_frames if token == "STOP" else hold_frames
        emitted_any = False
        for _ in range(frames):
            probs = gesture_probs(token, sigma, rng)
            mm_conf = (MM_CONFIRM_RATE.get(token, 0.0) if rng.random() < 0.85
                       else 0.0)
            mm = {token: mm_conf} if mm_conf > 0 else {}
            dec = filter_.step(probs, phase, mm)
            if dec.emitted is not None:
                emitted_any = True
                if dec.emitted == token:
                    if token == "STOP":
                        stop_emitted = True
                elif dec.emitted == "STOP":
                    false_pos += 1
                else:
                    false_pos += 1
            elif dec.raw == token and dec.reason == "below_task_threshold":
                pass
        if emitted_any and token != "STOP":
            correct += 1
        elif not emitted_any and token != "STOP":
            missed_task += 1
        # short NONE gap
        for _ in range(2):
            probs = gesture_probs("NONE", sigma, rng)
            n_none_frames += 1
            dec = filter_.step(probs, phase, {})
            if dec.emitted is not None:
                false_pos += 1

    if stop_intended and not stop_emitted:
        missed_stop = 1
    task_total = n_intended - 1
    event_acc = correct / max(1, task_total)
    return {
        "event_acc": event_acc,
        "missed_task_rate": missed_task / max(1, task_total),
        "false_pos_per_frame": false_pos / max(1, n_none_frames + n_intended * hold_frames),
        "missed_stop": float(missed_stop),
        "stop_emitted": float(stop_emitted),
    }


def evaluate_gesture_config(rng: random.Random, sigma: float, n_eps: int,
                            filter_factory) -> Dict[str, float]:
    keys = ["event_acc", "missed_task_rate", "false_pos_per_frame", "missed_stop"]
    acc = {k: 0.0 for k in keys}
    for _ in range(n_eps):
        f = filter_factory()
        r = run_gesture_episode(rng, sigma, f)
        for k in keys:
            acc[k] += r[k]
    return {k: v / n_eps for k, v in acc.items()}


def calibrate_and_eval_gestures() -> Dict[str, Dict[str, float]]:
    rng = random.Random(7)
    tau_stop = calibrate_stop_threshold(rng, sigma=0.6, n=600, alpha=0.02)
    tau_task = calibrate_task_threshold(rng, sigma=0.6, n=800)
    configs = {
        "naive": lambda: GestureFilter(tau_stop=0.90, tau_task=0.80, k_task=1,
                                       semantic_gate=False, multimodal=False),
        "calibrated_fixed": lambda: GestureFilter(tau_stop=tau_stop, tau_task=tau_task,
                                                  k_task=2, semantic_gate=True,
                                                  multimodal=True, adaptive=False),
        "unigem_adaptive": lambda: GestureFilter(tau_stop=tau_stop, tau_task=tau_task,
                                                 k_task=2, semantic_gate=True,
                                                 multimodal=True, adaptive=True,
                                                 ood_conf_floor=0.48),
    }
    results: Dict[str, Dict[str, float]] = {}
    for sigma in (0.3, 0.6, 1.0, 1.4):
        for name, factory in configs.items():
            results[f"{name}@{sigma}"] = evaluate_gesture_config(
                random.Random(100 + int(sigma * 10)), sigma, 120, factory)
    results["_calibration"] = {
        "tau_stop": tau_stop,
        "tau_task": tau_task,
    }
    return results


# ---------------------------------------------------------------------------
# 4. Cross-platform transfer benchmark
# ---------------------------------------------------------------------------

def evaluate_platforms() -> Dict[str, Dict[str, Dict[str, float]]]:
    rng = random.Random(2026)
    random.seed(2026)
    deltas: Dict[str, Dict[str, float]] = {
        p.name: {k: rng.gauss(0.0, 0.14) for k in ("speed", "force", "compliance")}
        for p in PLATFORMS
    }
    schemes = {
        "naive_universal": lambda p: platform_task_success(
            p, deltas[p.name], use_scaling=False, use_fallback=False,
            few_shot_k=0),
        "capability_only": lambda p: platform_task_success(
            p, deltas[p.name], use_scaling=False, use_fallback=True,
            few_shot_k=0),
        "unigem_zero_shot": lambda p: platform_task_success(
            p, deltas[p.name], use_scaling=True, use_fallback=True,
            few_shot_k=0),
        "unigem_few_shot3": lambda p: platform_task_success(
            p, deltas[p.name], use_scaling=True, use_fallback=True,
            few_shot_k=3),
    }
    out: Dict[str, Dict[str, Dict[str, float]]] = {}
    for scheme, fn in schemes.items():
        out[scheme] = {}
        for p in PLATFORMS:
            prob, notes = fn(p)
            out[scheme][p.name] = {"success": prob, "fallbacks": ",".join(notes)}
    return out


# ---------------------------------------------------------------------------
# 5. Demo / self-check
# ---------------------------------------------------------------------------

def demo() -> None:
    print("=" * 78)
    print("[A] 平台能力契约与跨形态技能绑定（隐藏最优参数偏移下的任务成功概率）")
    plat = evaluate_platforms()
    header = f"{'platform':<20s}" + "".join(f"{s:<19s}" for s in plat)
    print(header)
    for p in PLATFORMS:
        row = f"{p.name:<20s}"
        for s in plat:
            row += f"{plat[s][p.name]['success']:<19.3f}"
        print(row)
    print("\n  fallback 记录（unigem_zero_shot）：")
    for p in PLATFORMS:
        notes = plat["unigem_zero_shot"][p.name]["fallbacks"]
        if notes:
            print(f"    {p.name:<20s}: {notes}")

    print("\n" + "=" * 78)
    print("[B] 手势流校准与噪声漂移（阈值来自 sigma=0.6 校准集）")
    gest = calibrate_and_eval_gestures()
    cal = gest["_calibration"]
    print(f"  calib tau_stop={cal['tau_stop']:.3f}  tau_task={cal['tau_task']:.3f}")
    for sigma in (0.3, 0.6, 1.0, 1.4):
        print(f"  sigma={sigma}")
        for name in ("naive", "calibrated_fixed", "unigem_adaptive"):
            r = gest[f"{name}@{sigma}"]
            print(f"    {name:<18s} acc={r['event_acc']:.3f} "
                  f"miss_task={r['missed_task_rate']:.3f} "
                  f"false/frame={r['false_pos_per_frame']:.3f} "
                  f"miss_stop={r['missed_stop']:.3f}")

    print("\n" + "=" * 78)
    print("[C] 关键合成自检结果")
    n = 0.0
    for s in ("naive_universal", "capability_only", "unigem_zero_shot"):
        n += sum(plat[s][p.name]["success"] for p in PLATFORMS) / len(PLATFORMS)
    print(f"  平台平均任务成功率: naive={sum(plat['naive_universal'][p.name]['success'] for p in PLATFORMS)/len(PLATFORMS):.3f} "
          f"capability_only={sum(plat['capability_only'][p.name]['success'] for p in PLATFORMS)/len(PLATFORMS):.3f} "
          f"unigem_zero={sum(plat['unigem_zero_shot'][p.name]['success'] for p in PLATFORMS)/len(PLATFORMS):.3f} "
          f"unigem_few3={sum(plat['unigem_few_shot3'][p.name]['success'] for p in PLATFORMS)/len(PLATFORMS):.3f}")
    a = gest["unigem_adaptive@1.0"]
    b = gest["calibrated_fixed@1.4"]
    print(f"  sigma=1.0 自适应: acc={a['event_acc']:.3f} miss_stop={a['missed_stop']:.3f}; "
          f"sigma=1.4 固定阈值: acc={b['event_acc']:.3f} miss_stop={b['missed_stop']:.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
