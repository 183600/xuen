"""CS-SLAM-EMBC: commonsense-reasoning-augmented semantic SLAM for
chunked embodied control. Toy, self-contained reference implementation."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Set
import numpy as np


def wrap(a: float) -> float:
    return (a + np.pi) % (2 * np.pi) - np.pi


# ==================== 1. Commonsense knowledge base ====================

class CommonsenseKB:
    """Soft room priors + hard/soft affordance rules (a tiny KG)."""

    def __init__(self):
        self.priors: Dict[str, Dict[str, float]] = {
            "cup": {"kitchen": 0.98, "living": 0.02},
            "pan": {"kitchen": 0.98, "living": 0.02},
            "sofa": {"living": 0.98, "bedroom": 0.02},
            "tv": {"living": 0.98, "bedroom": 0.02},
            "bed": {"bedroom": 0.98, "living": 0.02},
            "pillow": {"bedroom": 0.98, "living": 0.02},
            "toothbrush": {"bath": 0.98, "bedroom": 0.02},
            "towel": {"bath": 0.98, "bedroom": 0.02},
        }
        self.room_centers = {
            "kitchen": (1.5, 1.5), "living": (4.5, 1.5),
            "bedroom": (1.5, 4.5), "bath": (4.5, 4.5),
        }
        # (action, object, target) -> (allowed, violation)
        self.affordances: Dict[Tuple[str, str, str], Tuple[bool, Optional[str]]] = {
            ("place", "hot_pan", "plastic_table"): (False, "thermal_melt"),
            ("place", "hot_pan", "trivet"): (True, None),
            ("grasp", "knife", "blade_edge"): (False, "self_injury"),
            ("grasp", "knife", "handle"): (True, None),
            ("place", "glass", "table_edge"): (False, "fall_risk"),
            ("place", "glass", "table_center"): (True, None),
            ("carry", "cup", "upright"): (True, None),
            ("carry", "cup", "inverted"): (False, "spill"),
        }

    def room_of(self, x: float, y: float) -> str:
        if y < 3:
            return "living" if x >= 3 else "kitchen"
        return "bath" if x >= 3 else "bedroom"

    def prior(self, cls: str, room: str) -> float:
        return self.priors.get(cls, {}).get(room, 0.0)

    def compatible(self, cls: str, room: str, tau: float = 0.1) -> bool:
        return self.prior(cls, room) >= tau

    def dominant_room(self, cls: str) -> Optional[str]:
        pr = self.priors.get(cls)
        if not pr:
            return None
        return max(pr.items(), key=lambda kv: kv[1])[0]

    def check_affordance(self, action: str, obj: str, target: str) -> Tuple[bool, Optional[str]]:
        return self.affordances.get((action, obj, target), (True, None))

    def contradiction_score(self, cls: str, room: str) -> float:
        p = self.prior(cls, room)
        return float(1.0 - p) if cls in self.priors else 0.0


# ==================== 2. Semantic EKF-SLAM ====================

class SemanticEKFSLAM:
    """2D EKF-SLAM whose association gate optionally uses commonsense room priors."""

    def __init__(self, kb: CommonsenseKB, use_commonsense: bool = True,
                 seed: int = 0):
        self.kb = kb
        self.use_cs = use_commonsense
        self.mu = np.array([1.0, 1.0, 0.0])
        self.P = np.diag([0.01, 0.01, 0.001])
        self.classes: List[str] = []
        self.R = np.diag([0.03 ** 2, 0.02 ** 2])
        self.contradictions = 0
        self.rejected = 0

    @property
    def n_lm(self) -> int:
        return len(self.classes)

    def pose(self) -> np.ndarray:
        return self.mu[:3].copy()

    def room(self) -> str:
        return self.kb.room_of(float(self.mu[0]), float(self.mu[1]))

    def predict(self, v: float, w: float, dt: float,
                q: Tuple[float, float, float] = (0.008, 0.008, 0.003)) -> None:
        th = float(self.mu[2])
        if abs(w) < 1e-9:
            nx = self.mu[0] + v * dt * np.cos(th)
            ny = self.mu[1] + v * dt * np.sin(th)
            nth = th
            dth_dx = -v * dt * np.sin(th)
            dth_dy = v * dt * np.cos(th)
        else:
            nx = self.mu[0] + (v / w) * (np.sin(th + w * dt) - np.sin(th))
            ny = self.mu[1] + (v / w) * (-np.cos(th + w * dt) + np.cos(th))
            nth = th + w * dt
            dth_dx = (v / w) * (np.cos(th + w * dt) - np.cos(th))
            dth_dy = (v / w) * (np.sin(th + w * dt) - np.sin(th))
        n = len(self.mu)
        F = np.eye(n)
        F[0, 2] = dth_dx
        F[1, 2] = dth_dy
        self.mu[:3] = [nx, ny, wrap(nth)]
        self.P = F @ self.P @ F.T
        self.P[:3, :3] += np.diag([q[0] ** 2, q[1] ** 2, q[2] ** 2])
        self.P = 0.5 * (self.P + self.P.T)

    def _augment(self, cls: str, z: np.ndarray) -> None:
        x, y, th = self.mu[:3]
        r, b = float(z[0]), float(z[1])
        gx = x + r * np.cos(th + b)
        gy = y + r * np.sin(th + b)
        Gx = np.array([
            [1.0, 0.0, -r * np.sin(th + b)],
            [0.0, 1.0, r * np.cos(th + b)],
        ])
        Jz = np.array([
            [np.cos(th + b), -r * np.sin(th + b)],
            [np.sin(th + b), r * np.cos(th + b)],
        ])
        n = len(self.mu)
        P_lx = Gx @ self.P[:3, :]
        P_ll = Gx @ self.P[:3, :3] @ Gx.T + Jz @ self.R @ Jz.T
        Pnew = np.zeros((n + 2, n + 2))
        Pnew[:n, :n] = self.P
        Pnew[:n, n:] = P_lx.T
        Pnew[n:, :n] = P_lx
        Pnew[n:, n:] = P_ll
        self.mu = np.concatenate([self.mu, [gx, gy]])
        self.P = 0.5 * (Pnew + Pnew.T)
        self.classes.append(cls)

    def _update(self, j: int, z: np.ndarray) -> None:
        x, y, th = self.mu[:3]
        lx, ly = self.mu[3 + 2 * j], self.mu[4 + 2 * j]
        dx, dy = lx - x, ly - y
        q = dx * dx + dy * dy
        r = np.sqrt(q)
        r_hat = r
        b_hat = wrap(np.arctan2(dy, dx) - th)
        innov = np.array([z[0] - r_hat, wrap(z[1] - b_hat)])
        H = np.zeros((2, len(self.mu)))
        H[0, 0] = -dx / r
        H[0, 1] = -dy / r
        H[1, 0] = dy / q
        H[1, 1] = -dx / q
        H[1, 2] = -1.0
        H[0, 3 + 2 * j] = dx / r
        H[0, 4 + 2 * j] = dy / r
        H[1, 3 + 2 * j] = -dy / q
        H[1, 4 + 2 * j] = dx / q
        S = H @ self.P @ H.T + self.R
        K = self.P @ H.T @ np.linalg.inv(S)
        self.mu = self.mu + K @ innov
        self.mu[2] = wrap(self.mu[2])
        I = np.eye(len(self.mu))
        self.P = (I - K @ H) @ self.P
        self.P = 0.5 * (self.P + self.P.T)

    def observe(self, cls: str, z: np.ndarray) -> Dict[str, object]:
        room = self.room()
        if self.use_cs and not self.kb.compatible(cls, room):
            self.contradictions += 1
            self.rejected += 1
            return {"event": "cs_reject", "cls": cls, "room": room,
                    "score": self.kb.contradiction_score(cls, room)}
        x, y, th = self.mu[:3]
        r, b = float(z[0]), float(z[1])
        gx = x + r * np.cos(th + b)
        gy = y + r * np.sin(th + b)
        best, best_d = None, 1e9
        for j, c in enumerate(self.classes):
            if c != cls:
                continue
            d = float(np.hypot(self.mu[3 + 2 * j] - gx, self.mu[4 + 2 * j] - gy))
            if d < best_d:
                best, best_d = j, d
        if best is not None and best_d < 1.0:
            self._update(best, np.array([r, b]))
            return {"event": "assoc_update", "idx": best, "d": round(best_d, 3)}
        self._augment(cls, np.array([r, b]))
        return {"event": "new_landmark", "cls": cls, "best_d": None if best is None else round(best_d, 3)}

    def semantic_relocalize(self, cls: str, z: np.ndarray) -> bool:
        """Re-anchor pose using a commonsense room prior (toy place recognition)."""
        room = self.kb.dominant_room(cls)
        if room is None:
            return False
        cx, cy = self.kb.room_centers[room]
        th = float(self.mu[2])
        r, b = float(z[0]), float(z[1])
        ox, oy = r * np.cos(th + b), r * np.sin(th + b)
        self.mu[:3] = [cx - ox, cy - oy, th]
        self.P[:3, :3] += np.eye(3) * 0.05
        self.P = 0.5 * (self.P + self.P.T)
        return True

    def landmark_map(self) -> Dict[str, List[Tuple[float, float]]]:
        out: Dict[str, List[Tuple[float, float]]] = {}
        for j, c in enumerate(self.classes):
            out.setdefault(c, []).append((float(self.mu[3 + 2 * j]),
                                          float(self.mu[4 + 2 * j])))
        return out


# ==================== 3. Synthetic SLAM evaluation ====================

TRUE_OBJECTS = [
    ("cup", 2.0, 1.0), ("pan", 1.1, 2.2),
    ("sofa", 5.0, 1.8), ("tv", 4.3, 2.6),
    ("bed", 1.2, 4.0), ("pillow", 2.6, 4.4),
    ("toothbrush", 4.8, 4.7), ("towel", 4.0, 5.0),
]

WAYPOINTS = [
    (1.0, 1.0), (2.3, 1.0), (2.6, 2.3), (1.2, 2.4), (1.0, 1.0),
    (2.5, 2.5), (4.4, 2.6), (5.0, 1.8), (5.0, 2.8), (5.0, 4.6),
    (4.6, 5.0), (3.6, 5.0), (2.6, 4.6), (1.2, 4.2), (1.0, 3.0), (1.0, 1.0),
]


def _interp_waypoints(waypoints, step=0.25):
    pts = []
    for a, b in zip(waypoints[:-1], waypoints[1:]):
        ax, ay = a
        bx, by = b
        d = np.hypot(bx - ax, by - ay)
        n = max(1, int(d / step))
        for k in range(n):
            t = k / n
            pts.append((ax + t * (bx - ax), ay + t * (by - ay)))
    pts.append(waypoints[-1])
    return pts


def simulate_slam(use_commonsense: bool, seed: int = 0, spurious_p: float = 0.08,
                  teleport_at: Optional[int] = None) -> Dict[str, object]:
    rng = np.random.default_rng(seed)
    kb = CommonsenseKB()
    slam = SemanticEKFSLAM(kb, use_commonsense=use_commonsense, seed=seed)
    path = _interp_waypoints(WAYPOINTS)
    path = path + path[1:]  # two laps for loop closure
    dt = 0.2
    v = 0.25 / dt
    gt = np.array([1.0, 1.0, 0.0])
    ate = []
    spurious_created = 0
    updates = 0
    events = {"assoc_update": 0, "new_landmark": 0, "cs_reject": 0}
    last_obs = None
    for i in range(1, len(path)):
        nxt = path[i]
        dx, dy = nxt[0] - gt[0], nxt[1] - gt[1]
        th_des = np.arctan2(dy, dx)
        w_true = wrap(th_des - gt[2]) / dt
        w_true = np.clip(w_true, -3.0, 3.0)
        # ground-truth motion
        gt[2] = wrap(gt[2] + w_true * dt)
        gt[0] += v * dt * np.cos(gt[2])
        gt[1] += v * dt * np.sin(gt[2])
        if teleport_at is not None and i == teleport_at:
            gt[0] += 3.0  # jump from kitchen/bedroom to living/bath side
        # noisy odometry with systematic bias
        v_meas = v * (1 + rng.normal(0, 0.03))
        w_meas = w_true + 0.012 + rng.normal(0, 0.015)
        slam.predict(v_meas, w_meas, dt)
        # observations from ground truth
        for cls, ox, oy in TRUE_OBJECTS:
            d = np.hypot(ox - gt[0], oy - gt[1])
            if d > 1.25:
                continue
            bearing = wrap(np.arctan2(oy - gt[1], ox - gt[0]) - gt[2])
            z = np.array([d + rng.normal(0, 0.03), bearing + rng.normal(0, 0.02)])
            obs_cls = cls
            is_spurious = False
            if rng.random() < spurious_p:
                true_room = kb.room_of(ox, oy)
                bad = [c for c in kb.priors.keys()
                       if not kb.compatible(c, true_room)]
                if bad:
                    obs_cls = str(rng.choice(bad))
                    is_spurious = True
            res = slam.observe(obs_cls, z)
            ev = str(res["event"])
            events[ev] = events.get(ev, 0) + 1
            if ev == "new_landmark" and is_spurious:
                spurious_created += 1
            if ev == "assoc_update":
                updates += 1
        ate.append(float(np.hypot(gt[0] - slam.mu[0], gt[1] - slam.mu[1])))
    lm = slam.landmark_map()
    # map quality: each true object should have a landmark within 0.5m
    correct = 0
    for cls, ox, oy in TRUE_OBJECTS:
        locs = lm.get(cls, [])
        if any(np.hypot(lx - ox, ly - oy) < 0.6 for lx, ly in locs):
            correct += 1
    extra = sum(len(v) for v in lm.values()) - len(TRUE_OBJECTS)
    return {
        "use_commonsense": use_commonsense,
        "n_landmarks": slam.n_lm,
        "true_objects": len(TRUE_OBJECTS),
        "spurious_landmarks": extra,
        "correct_object_locations": correct,
        "ate_mean": round(float(np.mean(ate)), 3),
        "ate_final": round(float(ate[-1]), 3),
        "events": events,
        "rejected_obs": slam.rejected,
    }


# ==================== 4. Chunk-level commonsense guard ====================

@dataclass
class ChunkPlan:
    name: str
    action: str
    obj: str
    target: str
    alt_target: Optional[str] = None


class CommonsenseChunkGuard:
    def __init__(self, kb: CommonsenseKB):
        self.kb = kb
        self.blocked: List[Dict[str, object]] = []

    def check(self, chunk: ChunkPlan) -> Tuple[bool, Optional[str], Optional[ChunkPlan]]:
        ok, reason = self.kb.check_affordance(chunk.action, chunk.obj, chunk.target)
        if ok:
            return True, None, chunk
        self.blocked.append({"name": chunk.name, "reason": reason})
        if chunk.alt_target is not None:
            ok2, _ = self.kb.check_affordance(chunk.action, chunk.obj, chunk.alt_target)
            if ok2:
                repaired = ChunkPlan(chunk.name, chunk.action, chunk.obj,
                                     chunk.alt_target, None)
                return False, reason, repaired
        return False, reason, None


def demo_chunk_guard():
    kb = CommonsenseKB()
    guard = CommonsenseChunkGuard(kb)
    plans = [
        ChunkPlan("place_pan", "place", "hot_pan", "plastic_table", "trivet"),
        ChunkPlan("grasp_knife", "grasp", "knife", "blade_edge", "handle"),
        ChunkPlan("place_glass", "place", "glass", "table_edge", "table_center"),
        ChunkPlan("carry_mug", "carry", "cup", "upright"),
    ]
    out = []
    for p in plans:
        ok, reason, repaired = guard.check(p)
        out.append({
            "chunk": p.name, "allowed": ok, "reason": reason,
            "repaired_target": None if repaired is None else repaired.target,
        })
    return out


# ==================== 5. Active perception / next-best-view ====================

def demo_active_viewpoint():
    """Select a viewpoint maximizing expected info gain + commonsense surprise."""
    kb = CommonsenseKB()
    robot = np.array([1.5, 1.5])
    # Uncertain objects: (class, believed position, sigma, confidence)
    beliefs = [
        ("cup", np.array([2.0, 1.0]), 0.6, 0.5),
        ("sofa", np.array([5.0, 1.8]), 1.2, 0.3),
        ("bed", np.array([1.2, 4.0]), 0.9, 0.4),
    ]
    candidates = [np.array([2.0, 1.0]), np.array([5.0, 1.8]),
                  np.array([1.2, 4.0]), np.array([3.0, 3.0])]
    rows = []
    for c in candidates:
        ig = 0.0
        surprise = 0.0
        for cls, bpos, sigma, conf in beliefs:
            d = float(np.hypot(*(c - bpos)))
            p_detect = float(np.exp(-0.5 * (d / sigma) ** 2))
            ig += p_detect * (1.0 - conf)
            room_at_c = kb.room_of(float(c[0]), float(c[1]))
            surprise += p_detect * kb.contradiction_score(cls, room_at_c)
        cost = 0.1 * float(np.linalg.norm(c - robot))
        utility = 1.0 * ig + 0.5 * surprise - cost
        rows.append({
            "viewpoint": (round(float(c[0]), 2), round(float(c[1]), 2)),
            "info_gain": round(ig, 3), "cs_surprise": round(surprise, 3),
            "travel_cost": round(cost, 3), "utility": round(utility, 3),
        })
    best = max(rows, key=lambda r: r["utility"])
    return {"candidates": rows, "best": best["viewpoint"]}


# ==================== 6. Commonsense contradiction / drift detection ====================

def demo_drift_detection():
    """Robot mapped only in kitchen, then teleported to living-room side."""
    kb = CommonsenseKB()
    slam_cs = SemanticEKFSLAM(kb, use_commonsense=True)
    slam_geo = SemanticEKFSLAM(kb, use_commonsense=False)
    rng = np.random.default_rng(42)
    # Prime pose in kitchen; then a semantic contradiction observation
    # (sees sofa while believing it is in kitchen).
    z = np.array([0.8, 0.1])
    for s in (slam_cs, slam_geo):
        s.mu[:3] = [1.5, 1.5, 0.0]
    res_cs = slam_cs.observe("sofa", z)
    res_geo = slam_geo.observe("sofa", z)
    reloc = slam_cs.semantic_relocalize("sofa", z)
    return {
        "cs_event": res_cs["event"], "cs_score": round(float(res_cs.get("score", 0.0)), 3),
        "geo_event": res_geo["event"],
        "cs_relocalized_to_room": slam_cs.room() if reloc else None,
        "geo_room_after": slam_geo.room(),
    }


def simulate_slam_compare(seeds=range(5)):
    summary = {}
    for use_cs in (False, True):
        runs = [simulate_slam(use_cs, seed=int(s)) for s in seeds]
        summary[use_cs] = {
            "landmarks_mean": round(float(np.mean([r["n_landmarks"] for r in runs])), 2),
            "spurious_mean": round(float(np.mean([r["spurious_landmarks"] for r in runs])), 2),
            "correct_loc_mean": round(float(np.mean([r["correct_object_locations"] for r in runs])), 2),
            "ate_mean": round(float(np.mean([r["ate_mean"] for r in runs])), 3),
            "rejected_mean": round(float(np.mean([r["rejected_obs"] for r in runs])), 2),
        }
    return summary


def demo():
    print("=" * 72)
    print("[Demo 1] semantic EKF-SLAM: commonsense gating vs geometric-only (5 seeds)")
    summary = simulate_slam_compare()
    for use_cs in (False, True):
        s = summary[use_cs]
        print(f"  CS={str(use_cs):5s} landmarks={s['landmarks_mean']:.2f} "
              f"spurious={s['spurious_mean']:.2f} "
              f"correct_loc={s['correct_loc_mean']:.2f}/8 "
              f"ATE_mean={s['ate_mean']:.3f} rejected={s['rejected_mean']:.2f}")
    print()
    print("=" * 72)
    print("[Demo 2] commonsense chunk affordance guard + repair")
    for row in demo_chunk_guard():
        print(f"  {row['chunk']:<12s} allowed={row['allowed']!s:5s} "
              f"reason={row['reason']} repaired_target={row['repaired_target']}")
    print()
    print("=" * 72)
    print("[Demo 3] commonsense-aware active perception (next-best-view)")
    av = demo_active_viewpoint()
    for row in av["candidates"]:
        print(f"  vp={row['viewpoint']} IG={row['info_gain']:.3f} "
              f"surprise={row['cs_surprise']:.3f} cost={row['travel_cost']:.3f} "
              f"U={row['utility']:.3f}")
    print(f"  selected viewpoint={av['best']}")
    print()
    print("=" * 72)
    print("[Demo 4] commonsense drift/contradiction detection + relocalization")
    dd = demo_drift_detection()
    for k, v in dd.items():
        print(f"  {k}: {v}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
