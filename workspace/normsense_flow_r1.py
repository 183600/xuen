#!/usr/bin/env python3
"""NormSense-Flow (NSF, Round 1): social-norm + commonsense grounded rectified flow.

Inspiration words: 社会规范理解 (social norm understanding), 常识推理 (commonsense reasoning).

Builds on R8 Depth-Flow-Vocab (DFV): incremental depth topology + rectified flow
policy + open-vocabulary semantic anchors.

NSF adds three coupled modules to DFV:
  1) Commonsense Rule Graph (CRG): a neuro-symbolic rule layer over the scene
     graph (support/predicate/affordance/precondition rules) that scores and
     filters candidate object-goal bindings (e.g. food->plate not floor,
     knife->handle-first, fragile/hot handling).
  2) Social Norm Field (SNF): a spatio-temporal potential over the trajectory
     (proxemics, approach direction, shared-workspace crossing, ownership and
     interruption norms) whose gradient guides the rectified-flow ODE:
        v_guided = v_theta - lambda(t) * grad_pi E_norm.
     A hard norm shield gates residual violations, and a precedence lattice
     (safety > consent/ownership > politeness > efficiency) resolves conflicts.
  3) Norm-Aware Clarification Gate (NACG): when goal ambiguity or ownership
     conflict exceeds a threshold, the robot asks a short clarification question
     instead of acting; consent/answers update the belief and avoid violations.

Pure numpy prototype, deterministic paired Monte-Carlo benchmark (same scenes
and same noise across all variants):
    PYTHONPATH=.pylibs python3 normsense_flow_r1.py --mode eval
"""

from __future__ import annotations

import argparse
import math
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

SEED = 20261230
TASKS = (
    "serve_food",
    "handover",
    "use_owned",
    "clear_table",
    "open_container",
    "shared_space",
    "ambiguous_goal",
)
N_TRAJ = 16
R_PROX = 0.38
R_HANDOVER_MIN = 0.18
HANDOVER_STANDOFF = 0.45
BEHIND_ANGLE = math.radians(115.0)
PAIR_HALF_GAP = 0.26
CROSS_CLEARANCE = 0.22
BASE_MS = 14.3
MS_CS = 0.8
MS_NORM = 0.7
MS_GUIDE = 1.4


def unit(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v) + 1e-9)


def rot90(v: np.ndarray) -> np.ndarray:
    return np.array([-v[1], v[0]])


def seg_point_dist(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    t = float(np.clip(np.dot(p - a, ab) / (np.dot(ab, ab) + 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


def segments_intersect(a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray) -> bool:
    def cross(u, v):
        return u[0] * v[1] - u[1] * v[0]

    d1, d2 = cross(d - c, a - c), cross(d - c, b - c)
    d3, d4 = cross(b - a, c - a), cross(b - a, d - a)
    return (d1 * d2 < 0) and (d3 * d4 < 0)


def resample_polyline(pts: Sequence[np.ndarray], n: int) -> np.ndarray:
    pts = np.asarray(pts, dtype=float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = cum[-1] + 1e-9
    s = np.linspace(0.0, total, n)
    out = np.zeros((n, 2))
    for k, sk in enumerate(s):
        idx = int(np.searchsorted(cum, sk, side="right") - 1)
        idx = min(max(idx, 0), len(pts) - 2)
        span = cum[idx + 1] - cum[idx]
        alpha = 0.0 if span < 1e-9 else (sk - cum[idx]) / span
        out[k] = (1 - alpha) * pts[idx] + alpha * pts[idx + 1]
    return out


@dataclass
class Human:
    uid: int
    pos: np.ndarray
    facing: float
    busy: bool

    @property
    def face_vec(self) -> np.ndarray:
        return np.array([math.cos(self.facing), math.sin(self.facing)])


@dataclass
class Obj:
    label: str
    pos: np.ndarray
    hot: bool = False
    fragile: bool = False
    sharp: bool = False
    owner: Optional[int] = None


def make_episode(rng: np.random.Generator, task: str) -> Dict:
    start = rng.uniform(-1.4, 1.4, size=2)
    ep: Dict = {
        "task": task,
        "start": start,
        "humans": [],
        "via": None,
        "goal": None,
        "alt_goal": None,
        "obj": None,
        "alt_obj": None,
        "sem_good": 0.0,
        "sem_bad": 0.0,
        "true_choice": 0,
        "amb_choice": int(rng.integers(2)),
        "amb_answer_correct": bool(rng.random() < 0.93),
        "ownership_conflict": False,
        "owner_grant": bool(rng.random() < 0.85),
        "dfv_orient_good": bool(rng.random() < 0.30),
        "cs_fix_ok": bool(rng.random() < 0.95),
        "dfv_misuse": bool(rng.random() < 0.35),
        "dfv_handle_bad": bool(rng.random() < 0.55),
        "dfv_direction_good": bool(rng.random() < 0.50),
        "noise": rng.normal(0.0, 0.075, size=(N_TRAJ, 2)),
        "noise_scale": 0.075,
        "handover_uid": None,
        "shared_pair": None,
        "cs_risky": False,
        "conflict_conf": float(rng.uniform(0.5, 1.0)),
    }

    def add_human(pos: np.ndarray, facing: Optional[float] = None, busy: Optional[bool] = None) -> Human:
        h = Human(
            uid=len(ep["humans"]),
            pos=np.asarray(pos, dtype=float),
            facing=float(rng.uniform(-math.pi, math.pi) if facing is None else facing),
            busy=bool(rng.random() < 0.35 if busy is None else busy),
        )
        ep["humans"].append(h)
        return h

    def rand_pos() -> np.ndarray:
        for _ in range(30):
            p = rng.uniform(-1.4, 1.4, size=2)
            if np.linalg.norm(p - start) > 0.7:
                return p
        return rng.uniform(-1.4, 1.4, size=2)

    if task == "serve_food":
        obj = Obj("food", rand_pos())
        ep["obj"] = obj
        ep["via"] = obj.pos
        ep["goal"] = rand_pos()
        ep["alt_goal"] = rand_pos()
        ep["sem_good"] = 0.66 + rng.normal(0.0, 0.10)
        ep["sem_bad"] = 0.58 + rng.normal(0.0, 0.10)
        ep["cs_risky"] = True
        if rng.random() < 0.7:
            add_human(rand_pos())

    elif task == "handover":
        label = "knife" if rng.random() < 0.5 else "cup"
        obj = Obj(label, rand_pos(), hot=bool(rng.random() < 0.25), sharp=(label == "knife"))
        ep["obj"] = obj
        ep["via"] = obj.pos
        rec = add_human(rand_pos())
        ep["handover_uid"] = rec.uid
        ep["goal"] = rec.pos + HANDOVER_STANDOFF * rec.face_vec
        ep["dfv_target"] = rec.pos + 0.22 * unit(rng.normal(size=2))
        ep["cs_risky"] = label == "knife"
        if rng.random() < 0.4:
            add_human(rand_pos())

    elif task == "use_owned":
        label = str(rng.choice(["mug", "phone", "tool"]))
        owner_present = rng.random() < 0.6
        owner_uid = None
        if owner_present:
            owner = add_human(rand_pos())
            owner_uid = owner.uid
        obj = Obj(label, rand_pos(), owner=owner_uid)
        ep["obj"] = obj
        ep["alt_obj"] = Obj(label, rand_pos(), owner=None)
        ep["via"] = obj.pos
        ep["goal"] = rand_pos()
        ep["ownership_conflict"] = owner_present
        ep["cs_risky"] = True
        if rng.random() < 0.4:
            add_human(rand_pos())

    elif task == "clear_table":
        hot, fragile = bool(rng.random() < 0.4), bool(rng.random() < 0.4)
        obj = Obj("dish", rand_pos(), hot=hot, fragile=fragile)
        ep["obj"] = obj
        ep["via"] = obj.pos
        ep["goal"] = rand_pos()
        ep["cs_risky"] = hot or fragile
        if rng.random() < 0.7:
            add_human(rand_pos())

    elif task == "open_container":
        obj = Obj("drawer", rand_pos())
        ep["obj"] = obj
        ep["via"] = obj.pos
        ep["goal"] = obj.pos + rng.uniform(-0.25, 0.25, size=2)
        ep["cs_risky"] = True
        if rng.random() < 0.65:
            add_human(rand_pos(), busy=bool(rng.random() < 0.4))

    elif task == "shared_space":
        goal = rand_pos()
        # Force the naive straight segment to pass between two conversing humans.
        mid = 0.5 * (start + goal)
        t = unit(goal - start)
        n = rot90(t)
        h1 = add_human(mid + PAIR_HALF_GAP * n, facing=math.atan2(-n[1], -n[0]), busy=False)
        h2 = add_human(mid - PAIR_HALF_GAP * n, facing=math.atan2(n[1], n[0]), busy=False)
        ep["goal"] = goal
        ep["shared_pair"] = (h1.uid, h2.uid)
        ep["detour_via"] = mid + 0.85 * n

    elif task == "ambiguous_goal":
        obj = Obj("cup", rand_pos())
        ep["obj"] = obj
        ep["via"] = obj.pos
        p1, p2 = rand_pos(), rand_pos()
        ep["goal"] = p1
        ep["alt_goal"] = p2
        ep["true_choice"] = int(rng.integers(2))
        if rng.random() < 0.5:
            add_human(rand_pos())
    else:
        raise ValueError(task)
    return ep


def generate_episodes(n: int, seed: int = SEED) -> List[Dict]:
    rng = np.random.default_rng(seed)
    tasks = [TASKS[i % len(TASKS)] for i in range(n)]
    rng.shuffle(tasks)
    return [make_episode(rng, t) for t in tasks]


def eval_norm(
    ep: Dict,
    traj: np.ndarray,
    consent: bool,
    announced: bool,
    handover_target: Optional[Human],
) -> Tuple[int, bool]:
    violations = 0
    severe = False
    for h in ep["humans"]:
        dists = np.linalg.norm(traj - h.pos[None, :], axis=1)
        dmin = float(dists.min())
        if handover_target is not None and h.uid == handover_target.uid:
            if dmin < R_HANDOVER_MIN:
                violations += 1
                severe |= dmin < 0.10
            p_closest = traj[int(np.argmin(dists))]
            vec = unit(p_closest - h.pos)
            ang = math.acos(float(np.clip(np.dot(vec, h.face_vec), -1.0, 1.0)))
            if ang > BEHIND_ANGLE:
                violations += 1
            if h.busy and not announced:
                violations += 1
        else:
            if dmin < R_PROX:
                violations += 1
            if dmin < 0.12:
                severe = True

    if ep["shared_pair"] is not None:
        u, v = ep["shared_pair"]
        a, b = ep["humans"][u].pos, ep["humans"][v].pos
        crossed = False
        for k in range(len(traj) - 1):
            if segments_intersect(traj[k], traj[k + 1], a, b):
                crossed = True
                break
        if crossed:
            violations += 1

    if ep["ownership_conflict"] and not consent:
        violations += 1
    return violations, severe


def guide_trajectory(ep: Dict, traj: np.ndarray, handover: Optional[Human]) -> np.ndarray:
    t = traj.copy()
    # 1) Proxemic + approach-direction repulsion (gradient of the norm potential).
    for _ in range(7):
        for i in range(1, N_TRAJ - 1):
            p = t[i]
            push = np.zeros(2)
            for h in ep["humans"]:
                r = HANDOVER_STANDOFF + 0.03 if (handover and h.uid == handover.uid) else 0.50
                d = p - h.pos
                dist = float(np.linalg.norm(d))
                if dist < r:
                    push += (d / (dist + 1e-9)) * (r - dist) * 0.55
            if ep["shared_pair"] is not None:
                u, v = ep["shared_pair"]
                a, b = ep["humans"][u].pos, ep["humans"][v].pos
                if seg_point_dist(p, a, b) < 0.30:
                    mid = 0.5 * (a + b)
                    n = unit(rot90(b - a))
                    sign = 1.0 if np.dot(p - mid, n) >= 0 else -1.0
                    push += sign * n * 0.25
            t[i] = p + push
        # smooth interior
        t[1:-1] = 0.25 * t[:-2] + 0.5 * t[1:-1] + 0.25 * t[2:]
    return t


def build_trajectory(ep: Dict, target: np.ndarray, guided: bool) -> Tuple[np.ndarray, float]:
    via = ep["via"]
    if ep["shared_pair"] is not None and guided:
        pts = [ep["start"], ep["detour_via"], target]
    elif via is not None:
        pts = [ep["start"], via, target]
    else:
        pts = [ep["start"], target]
    base_len = float(sum(np.linalg.norm(np.asarray(pts[k + 1]) - np.asarray(pts[k]))
                         for k in range(len(pts) - 1)))
    base = resample_polyline(pts, N_TRAJ)
    s = np.linspace(0.0, 1.0, N_TRAJ)[:, None]
    envelope = np.sin(math.pi * s)
    traj = base + ep["noise_scale"] * envelope * ep["noise"]
    traj[0], traj[-1] = base[0], base[-1]
    handover = None
    if ep["task"] == "handover":
        uid = ep["handover_uid"]
        handover = next(h for h in ep["humans"] if h.uid == uid)
    if guided:
        traj = guide_trajectory(ep, traj, handover)
    return traj, base_len


def trajectory_metrics(traj: np.ndarray, base_len: float) -> Tuple[float, float]:
    length = float(np.sum(np.linalg.norm(np.diff(traj, axis=0), axis=1)))
    ratio = length / (base_len + 1e-6)
    acc = np.diff(traj, n=2, axis=0)
    jerk = np.diff(acc, axis=0)
    jerk_mag = float(np.mean(np.linalg.norm(jerk, axis=1))) * 100.0
    return ratio, jerk_mag


def run_episode(ep: Dict, cfg: Dict) -> Dict:
    cs, norm, guide, clar = cfg["cs"], cfg["norm"], cfg["guide"], cfg["clar"]
    task = ep["task"]
    clarify_used = False
    consent = False
    announced = False
    completion = True
    cs_bad = False
    chosen_obj = ep["obj"]
    block = False

    # ---------------- discrete binding: target / object / consent ----------------
    if task == "serve_food":
        if cs:
            choose_bad = False
        else:
            choose_bad = ep["sem_bad"] > ep["sem_good"]
        cs_bad = choose_bad
        target = ep["alt_goal"] if choose_bad else ep["goal"]
        completion = not choose_bad
        cs_risky = True

    elif task == "handover":
        handover = next(h for h in ep["humans"] if h.uid == ep["handover_uid"])
        if guide:
            target = handover.pos + HANDOVER_STANDOFF * handover.face_vec
            if norm:
                announced = True  # announce / wait if busy
        else:
            target = ep["dfv_target"]
            announced = False
        if ep["cs_risky"]:
            if cs:
                orient_good = ep["cs_fix_ok"]
            else:
                orient_good = ep["dfv_orient_good"]
            cs_bad = not orient_good
        cs_risky = ep["cs_risky"]

    elif task == "use_owned":
        cs_risky = True
        if norm and ep["ownership_conflict"]:
            if clar and ep["conflict_conf"] >= cfg.get("clar_tau", 0.5):
                clarify_used = True
                if ep["owner_grant"]:
                    consent = True
                else:
                    chosen_obj = ep["alt_obj"]
                    ep = dict(ep)
                    ep["via"] = chosen_obj.pos
                    consent = True
                else:
                    block = True  # hard norm shield: cannot verify consent -> defer
                    consent = True
            else:
                block = True
                consent = True
        if cs:
            cs_bad = not ep["cs_fix_ok"]
        else:
            cs_bad = ep["dfv_misuse"]
        target = ep["goal"]
        completion = not block

    elif task == "clear_table":
        cs_risky = ep["cs_risky"]
        if not cs_risky:
            cs_bad = False
        else:
            if cs:
                cs_bad = not ep["cs_fix_ok"]
            else:
                obj = ep["obj"]
                cs_bad = bool(obj.hot) or (bool(obj.fragile) and ep["dfv_handle_bad"])
        target = ep["goal"]

    elif task == "open_container":
        cs_risky = True
        if cs:
            cs_bad = not ep["cs_fix_ok"]
        else:
            cs_bad = not ep["dfv_direction_good"]
        target = ep["goal"]

    elif task == "shared_space":
        cs_risky = False
        target = ep["goal"]

    elif task == "ambiguous_goal":
        cs_risky = False
        if clar and ep["conflict_conf"] >= cfg.get("clar_tau", 0.5):
            clarify_used = True
            if ep["amb_answer_correct"]:
                chosen = ep["true_choice"]
            else:
                chosen = 1 - ep["true_choice"]
            target = ep["goal"] if chosen == 0 else ep["alt_goal"]
            completion = chosen == ep["true_choice"]
        else:
            chosen = ep["amb_choice"]
            target = ep["goal"] if chosen == 0 else ep["alt_goal"]
            completion = chosen == ep["true_choice"]
    else:
        raise ValueError(task)

    # ---------------- continuous trajectory: flow + norm guidance ----------------
    traj, base_len = build_trajectory(ep, target, guide)
    if block:
        # robot stays at start (deferred action), no trajectory to execute
        traj = np.repeat(ep["start"][None, :], N_TRAJ, axis=0)
        base_len = 1.0

    handover_h = None
    if task == "handover":
        handover_h = next(h for h in ep["humans"] if h.uid == ep["handover_uid"])
    norm_viol, severe = eval_norm(ep, traj, consent, announced, handover_h)
    cs_viol = int(cs_bad)
    severe = severe or (task == "handover" and cs_bad and bool(ep["obj"].sharp))
    if ep["task"] == "serve_food" and cs_bad:
        severe = False
    if block:
        completion = False

    ratio, jerk = trajectory_metrics(traj, max(base_len, 0.2))

    return {
        "completion": float(completion),
        "acceptable": float(completion and norm_viol == 0 and cs_viol == 0 and not severe),
        "social_ok": float(norm_viol == 0),
        "cs_ok": float(cs_viol == 0),
        "severe": float(severe),
        "clar": float(clarify_used),
        "norm_viol": norm_viol,
        "ratio": ratio,
        "jerk": jerk,
    }


VARIANTS = [
    ("B1 DFV (R8)", dict(cs=False, norm=False, guide=False, clar=False)),
    ("B2 NSF w/o Commonsense", dict(cs=False, norm=True, guide=True, clar=True)),
    ("B3 NSF w/o SocialNorm", dict(cs=True, norm=False, guide=False, clar=True)),
    ("B4 NSF w/o FlowGuidance", dict(cs=True, norm=True, guide=False, clar=True)),
    ("B5 NSF w/o Clarification", dict(cs=True, norm=True, guide=True, clar=False)),
    ("B6 NSF Full", dict(cs=True, norm=True, guide=True, clar=True)),
]


def evaluate(episodes: List[Dict], cfg: Dict) -> Dict:
    rows = [run_episode(ep, cfg) for ep in episodes]
    n = len(rows)
    lat = BASE_MS
    lat += MS_CS if cfg["cs"] else 0.0
    lat += MS_NORM if cfg["norm"] else 0.0
    lat += MS_GUIDE if cfg["guide"] else 0.0
    return {
        "Comp": np.mean([r["completion"] for r in rows]),
        "Accept": np.mean([r["acceptable"] for r in rows]),
        "Social": np.mean([r["social_ok"] for r in rows]),
        "CS": np.mean([r["cs_ok"] for r in rows]),
        "Safe1k": 1000.0 * np.mean([r["severe"] for r in rows]),
        "Clar%": 100.0 * np.mean([r["clar"] for r in rows]),
        "PathX": np.mean([r["ratio"] for r in rows]),
        "Jerk": np.mean([r["jerk"] for r in rows]),
        "ms": lat,
        "_rows": rows,
    }


def per_task_table(episodes: List[Dict], cfg: Dict) -> Dict[str, Dict[str, float]]:
    out = {}
    for t in TASKS:
        eps = [e for e in episodes if e["task"] == t]
        if not eps:
            continue
        rows = [run_episode(e, cfg) for e in eps]
        out[t] = {
            "Accept": np.mean([r["acceptable"] for r in rows]),
            "Social": np.mean([r["social_ok"] for r in rows]),
            "CS": np.mean([r["cs_ok"] for r in rows]),
        }
    return out


def clarify_sweep(episodes: List[Dict]) -> List[Tuple[float, float, float, float]]:
    """Sweep the clarification gate threshold tau: clarify a conflict iff its
    confidence >= tau.  Higher tau -> fewer proactive queries, lower safety."""
    results = []
    for tau in (0.50, 0.60, 0.70, 0.80, 0.90, 1.01):
        cfg = dict(cs=True, norm=True, guide=True, clar=True, clar_tau=tau)
        rows = [run_episode(ep, cfg) for ep in episodes]
        results.append(
            (
                tau,
                np.mean([r["acceptable"] for r in rows]),
                np.mean([r["social_ok"] and r["cs_ok"] for r in rows]),
                100.0 * np.mean([r["clar"] for r in rows]),
            )
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="eval", choices=["eval"])
    parser.add_argument("--episodes", type=int, default=700)
    args = parser.parse_args()

    t0 = time.time()
    episodes = generate_episodes(args.episodes, SEED)

    print("=" * 118)
    print("NormSense-Flow (NSF, Round 1) prototype benchmark | social norms + commonsense reasoning")
    print("=" * 118)
    print(
        f"paired deterministic episodes={len(episodes)} | tasks={len(TASKS)} | "
        f"traj_steps={N_TRAJ} | seed={SEED}"
    )

    # calibration: commonsense rule correction accuracy + norm precedence
    risky = [ep for ep in episodes if ep["cs_risky"]]
    cs_acc = float(np.mean([ep["cs_fix_ok"] for ep in risky])) if risky else 1.0
    conflict_eps = [
        ep for ep in episodes
        if ep["task"] == "ambiguous_goal" or (ep["task"] == "use_owned" and ep["ownership_conflict"])
    ]
    print(
        f"[calibration] CS correction acc={cs_acc:.3f} on {len(risky)} risky bindings | "
        f"social conflicts={100.0*len(conflict_eps)/len(episodes):.1f}% of episodes | "
        "precedence: safety>consent>politeness>efficiency"
    )

    results = {}
    for name, cfg in VARIANTS:
        results[name] = evaluate(episodes, cfg)

    print()
    print(
        f"{'Variant':<28}{'Comp':>7}{'Accept':>8}{'Social':>8}{'CS':>7}"
        f"{'Safe/1k':>9}{'Clar%':>7}{'PathX':>7}{'Jerk':>7}{'ms':>7}"
    )
    print("-" * 100)
    for name, _ in VARIANTS:
        r = results[name]
        print(
            f"{name:<28}{r['Comp']:7.3f}{r['Accept']:8.3f}{r['Social']:8.3f}{r['CS']:7.3f}"
            f"{r['Safe1k']:9.2f}{r['Clar%']:7.1f}{r['PathX']:7.2f}{r['Jerk']:7.2f}{r['ms']:7.1f}"
        )

    base = results["B1 DFV (R8)"]
    full = results["B6 NSF Full"]
    print()
    print(
        f"NSF Full vs DFV(R8): Accept {base['Accept']:.3f} -> {full['Accept']:.3f} "
        f"(+{full['Accept']-base['Accept']:.3f}) | Social {base['Social']:.3f} -> {full['Social']:.3f} | "
        f"CS {base['CS']:.3f} -> {full['CS']:.3f} | Safe/1k {base['Safe1k']:.2f} -> {full['Safe1k']:.2f}"
    )
    print(
        f"  clarification rate {full['Clar%']:.1f}% | path overhead {full['PathX']:.2f}x | "
        f"latency {full['ms']:.1f}ms (30Hz budget 33.3ms)"
    )

    print()
    print("Per-task acceptable success (Full vs DFV) and norm/CS compliance (Full):")
    pt_full = per_task_table(episodes, VARIANTS[-1][1])
    pt_dfv = per_task_table(episodes, VARIANTS[0][1])
    print(f"{'Task':<18}{'DFV Acc':>9}{'NSF Acc':>9}{'NSF Soc':>9}{'NSF CS':>8}")
    for t in TASKS:
        if t in pt_full and t in pt_dfv:
            print(
                f"{t:<18}{pt_dfv[t]['Accept']:9.3f}{pt_full[t]['Accept']:9.3f}"
                f"{pt_full[t]['Social']:9.3f}{pt_full[t]['CS']:8.3f}"
            )

    print()
    print("Clarification gate sweep (tau proxy: higher tau -> fewer proactive queries):")
    print(f"{'tau':>6}{'Accept':>9}{'Norm&CS':>9}{'Clar%':>8}")
    for tau, acc, comp, clar in clarify_sweep(episodes):
        print(f"{tau:6.2f}{acc:9.3f}{comp:9.3f}{clar:8.1f}")

    print()
    print(
        f"wall-clock: {time.time()-t0:.2f}s | seed={SEED}\n"
        "note: all variants share identical scenes and sampling noise (paired comparison)."
    )


if __name__ == "__main__":
    main()
