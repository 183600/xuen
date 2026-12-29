"""CGA-EMBC: Culture-Grounded Grasp Planning for chunked embodied control.

Synthetic self-check (numpy only):
    PYTHONPATH=.pylibs python cga_embc.py

The experiment uses *synthetic* cultural norm profiles (not real ethnic groups)
to verify the mechanism: geometry-only grasp planning violates profile-specific
norms; belief adaptation lowers violations across an episode; active
clarification lowers them further at a small ask cost; held-out profiles test
compositional/cross-culture generalization.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np

NORMS = [
    "left_hand_food_taboo",
    "two_hand_respect",
    "avoid_top_food_grab",
    "handle_first_sharp",
    "avoid_left_direct_food",
    "support_heavy_base",
]
N_NORM = len(NORMS)


@dataclass
class Obj:
    name: str
    food: bool = False
    sharp: bool = False
    heavy: bool = False
    fragile: bool = False
    has_handle: bool = False
    handover: bool = True


@dataclass
class Grasp:
    gid: int
    hand: str        # left / right / both
    contact: str     # handle / body / top / rim / base
    approach: str    # side / front / top
    q_phys: float

    def violation_vec(self, obj: Obj) -> np.ndarray:
        v = np.zeros(N_NORM)
        if obj.food and self.hand == "left":
            v[0] = 1.0
        if obj.handover and self.hand != "both":
            v[1] = 1.0
        if obj.food and self.contact in ("top", "rim"):
            v[2] = 1.0
        if obj.sharp and self.contact != "handle":
            v[3] = 1.0
        if obj.food and self.hand == "left" and self.approach == "front":
            v[4] = 1.0
        if obj.heavy and self.contact in ("rim", "top", "handle"):
            v[5] = 1.0
        return v


@dataclass
class Profile:
    name: str
    w: np.ndarray
    hard: Tuple[int, ...] = (3,)


def build_grasps(obj: Obj) -> List[Grasp]:
    grasps: List[Grasp] = []
    contacts = ["body", "top", "rim", "base"] + (["handle"] if obj.has_handle else [])
    gid = 0
    for hand in ("right", "left", "both"):
        for contact in contacts:
            for approach in ("side", "front", "top"):
                if contact == "handle" and approach == "top":
                    continue
                if hand == "both" and approach == "top":
                    continue
                q = 0.55
                if contact == "handle":
                    q += 0.35
                elif contact == "base":
                    q -= 0.05
                elif contact == "body":
                    q += 0.15
                elif contact == "top":
                    q -= 0.10
                if hand == "both":
                    q += 0.10 if obj.heavy else -0.15
                if approach == "side":
                    q += 0.08
                elif approach == "front":
                    q += 0.03
                else:
                    q -= 0.05
                if obj.fragile and contact in ("top", "rim"):
                    q -= 0.15
                if obj.sharp and contact != "handle":
                    q -= 0.25
                if obj.heavy and contact in ("handle", "rim"):
                    q -= 0.10
                grasps.append(Grasp(gid, hand, contact, approach, float(np.clip(q, 0.05, 1.0))))
                gid += 1
    return grasps


def default_profiles() -> List[Profile]:
    return [
        Profile("neutral", np.array([0.15, 0.15, 0.20, 1.0, 0.15, 0.20]), (3,)),
        Profile("formal", np.array([0.90, 1.00, 0.80, 1.0, 0.80, 0.60]), (3, 0)),
        Profile("pragmatic", np.array([0.20, 0.10, 0.40, 1.0, 0.20, 0.80]), (3,)),
        Profile("hygiene", np.array([0.80, 0.50, 1.00, 1.0, 0.90, 0.70]), (3, 2)),
        Profile("support", np.array([0.30, 0.70, 0.50, 1.0, 0.30, 1.00]), (3, 5)),
    ]


def held_out_profile() -> Profile:
    # Unseen mixture: never appears in the belief profile library.
    return Profile("unseen_blend", np.array([0.65, 0.90, 0.90, 1.0, 0.75, 0.90]), (3, 0, 2))


def task_objects() -> List[Obj]:
    return [
        Obj("tea_cup", food=True, fragile=True, handover=True),
        Obj("rice_bowl", food=True, heavy=True, handover=True),
        Obj("kitchen_knife", sharp=True, has_handle=True, handover=True),
        Obj("water_bottle", heavy=True, has_handle=True, handover=True),
        Obj("gift_box", fragile=True, handover=True),
        Obj("plate", food=True, fragile=True, handover=True),
        Obj("tool_case", heavy=True, has_handle=True, handover=True),
        Obj("bread", food=True, fragile=True, handover=True),
    ]


def reject_prob(intensity: float, hard: bool) -> float:
    p = 1.0 / (1.0 + np.exp(-5.0 * (intensity - 0.35)))
    if hard:
        p = max(p, 0.92)
    return float(p)


def expected_risk(g: Grasp, obj: Obj, belief: np.ndarray,
                  profiles: Sequence[Profile]) -> Tuple[float, float, float]:
    v = g.violation_vec(obj)
    scores = np.array([float(p.w @ v) for p in profiles])
    hard_mass = 0.0
    for b, p in zip(belief, profiles):
        if any(v[j] > 0.0 for j in p.hard):
            hard_mass += float(b)
    ev = float(belief @ scores)
    k = max(1, int(np.ceil(0.25 * len(scores))))
    cut = np.sort(scores)[-k]
    tail = scores >= cut
    cvar = float(np.sum(belief[tail] * scores[tail]) / max(belief[tail].sum(), 1e-9))
    return ev, cvar, hard_mass


def choose_grasp(obj: Obj, grasps: Sequence[Grasp], belief: np.ndarray,
                 profiles: Sequence[Profile],
                 mode: str = "belief",
                 fixed_profile: Optional[Profile] = None,
                 lam_cult: float = 0.4, lam_hard: float = 1.5) -> Optional[Grasp]:
    best: Optional[Grasp] = None
    best_cost = float("inf")
    for g in grasps:
        if g.q_phys < 0.35:
            continue
        v = g.violation_vec(obj)
        if mode == "geometry":
            risk, hard_mass = 0.0, 0.0
        elif mode == "fixed":
            p = fixed_profile
            assert p is not None
            risk = float(p.w @ v)
            hard_mass = 1.0 if any(v[j] > 0 for j in p.hard) else 0.0
        else:
            ev, cvar, hard_mass = expected_risk(g, obj, belief, profiles)
            risk = 0.9 * ev + 0.1 * cvar
        cost = -1.5 * g.q_phys + lam_cult * risk + lam_hard * hard_mass
        if cost < best_cost:
            best_cost = cost
            best = g
    return best


def update_belief_reject(belief: np.ndarray, g: Grasp, obj: Obj,
                         profiles: Sequence[Profile], accepted: bool) -> np.ndarray:
    v = g.violation_vec(obj)
    lls = np.zeros(len(profiles))
    for k, p in enumerate(profiles):
        s = float(p.w @ v)
        hard = any(v[j] > 0 for j in p.hard)
        pr = reject_prob(s, hard)
        prob = (1.0 - pr) if accepted else pr
        lls[k] = np.log(max(prob, 1e-6))
    logb = np.log(np.maximum(belief, 1e-12)) + lls
    logb -= logb.max()
    b = np.exp(logb)
    return b / b.sum()


def entropy(b: np.ndarray) -> float:
    return float(-np.sum(b * np.log(np.maximum(b, 1e-12))))


def update_belief_hint(belief: np.ndarray, profiles: Sequence[Profile],
                       dim: int, high: bool = True) -> np.ndarray:
    """Explicit user correction: user flags that norm dimension `dim` matters."""
    W = np.stack([p.w for p in profiles], axis=0)
    lik = np.where((W[:, dim] > 0.5) == high, 0.9, 0.1)
    b = belief * lik
    return b / b.sum()


def active_ask(belief: np.ndarray, profiles: Sequence[Profile],
               true_profile: Profile, obj: Obj,
               g: Grasp, rng: np.random.Generator) -> Tuple[np.ndarray, int]:
    """Ask one binary question about the most uncertain relevant norm."""
    W = np.stack([p.w for p in profiles], axis=0)
    w_hat = belief @ W
    var = belief @ ((W - w_hat) ** 2)
    v = g.violation_vec(obj)
    relevant = np.where(v > 0)[0]
    pool = relevant if len(relevant) else np.arange(N_NORM)
    j = int(pool[np.argmax(var[pool])])
    ans = bool(true_profile.w[j] > 0.5)
    lik = np.where((W[:, j] > 0.5) == ans, 0.9, 0.1)
    b = belief * lik
    b = b / b.sum()
    return b, 1


def run_episode(mode: str, true_profile: Profile, seed: int,
                n_tasks: int = 24, max_attempts: int = 3,
                profiles: Optional[Sequence[Profile]] = None) -> Dict[str, float]:
    profiles = list(profiles or default_profiles())
    rng = np.random.default_rng(seed)
    objects = task_objects()
    order = rng.permutation(len(objects))
    # belief over known profiles only; held-out truth is never inserted
    prior = np.array([0.60, 0.10, 0.10, 0.10, 0.10])[:len(profiles)]
    belief = prior / prior.sum()
    neutral = profiles[0]

    violations = 0
    attempts = 0
    first_success = 0
    final_success = 0
    asks = 0
    q_sum = 0.0
    viol_per_task: List[float] = []

    for t in range(n_tasks):
        obj = objects[int(order[t % len(order)])]
        grasps = build_grasps(obj)
        task_viol = 0.0
        task_had_viol = 0
        accepted_any = False
        for a in range(max_attempts):
            if mode == "geometry":
                g = choose_grasp(obj, grasps, belief, profiles, mode="geometry")
            elif mode == "fixed":
                g = choose_grasp(obj, grasps, belief, profiles, mode="fixed",
                                 fixed_profile=neutral)
            elif mode == "oracle":
                g = choose_grasp(obj, grasps, belief, profiles, mode="fixed",
                                 fixed_profile=true_profile, lam_cult=1.2)
            else:
                g = choose_grasp(obj, grasps, belief, profiles, mode="belief")
                if (mode == "full" and g is not None and asks < max(3, n_tasks // 4)
                        and entropy(belief) > 0.55 * np.log(len(profiles))):
                    v = g.violation_vec(obj)
                    worst = max(float(p.w @ v) for p in profiles)
                    if worst > 0.35:
                        belief, n_ask = active_ask(belief, profiles, true_profile, obj, g, rng)
                        asks += n_ask
                        g = choose_grasp(obj, grasps, belief, profiles, mode="belief")
            assert g is not None
            attempts += 1
            v = g.violation_vec(obj)
            intensity = float(true_profile.w @ v)
            hard = any(v[j] > 0 for j in true_profile.hard)
            is_viol = 1 if (hard or intensity > 0.55) else 0
            violations += is_viol
            q_sum += g.q_phys
            task_had_viol = max(task_had_viol, is_viol)
            task_viol = max(task_viol, intensity)
            reject = rng.random() < reject_prob(intensity, hard)
            if mode in ("belief", "full") and mode != "oracle":
                belief = update_belief_reject(belief, g, obj, profiles, accepted=not reject)
            if not reject:
                accepted_any = True
                if a == 0:
                    first_success += 1
                break
        if accepted_any:
            final_success += 1
        viol_per_task.append(float(task_had_viol))

    half = max(1, n_tasks // 5)
    early = float(np.mean(viol_per_task[:half]))
    late = float(np.mean(viol_per_task[-half:]))
    return {
        "violation_rate": violations / max(1, attempts),
        "first_try_success": first_success / n_tasks,
        "final_success": final_success / n_tasks,
        "asks_per_task": asks / n_tasks,
        "early_violation": early,
        "late_violation": late,
        "adaptation_gap": early - late,
        "attempts_per_task": attempts / n_tasks,
        "avg_q_phys": q_sum / max(1, attempts),
    }


def run_experiment(seeds: int = 5, n_tasks: int = 24) -> None:
    profiles = default_profiles()
    held = held_out_profile()
    eval_profiles = profiles + [held]
    modes = ["geometry", "fixed", "belief", "full", "oracle"]
    print("=" * 78)
    print("CGA-EMBC synthetic self-check: seen profiles (5) + held-out profile")
    print("=" * 78)
    all_res: Dict[str, Dict[str, float]] = {}
    for mode in modes:
        agg: Dict[str, List[float]] = {
            "violation_rate": [], "first_try_success": [], "final_success": [],
            "asks_per_task": [], "early_violation": [], "late_violation": [],
            "adaptation_gap": [], "attempts_per_task": [], "avg_q_phys": [],
        }
        for p in eval_profiles:
            for s in range(seeds):
                r = run_episode(mode, p, seed=1000 + s, n_tasks=n_tasks)
                for k in agg:
                    agg[k].append(r[k])
        all_res[mode] = {k: float(np.mean(v)) for k, v in agg.items()}
        m = all_res[mode]
        print(f"{mode:9s} viol={m['violation_rate']:.3f} "
              f"first_ok={m['first_try_success']:.3f} "
              f"final_ok={m['final_success']:.3f} "
              f"asks/task={m['asks_per_task']:.3f} "
              f"adapt_gap={m['adaptation_gap']:+.3f} "
              f"early={m['early_violation']:.3f} late={m['late_violation']:.3f} "
              f"att/task={m['attempts_per_task']:.2f} "
              f"q_phys={m['avg_q_phys']:.3f}")

    print("\n[held-out profile only] unseen_blend (compositional transfer)")
    for mode in modes:
        vals = [run_episode(mode, held, seed=1000 + s, n_tasks=n_tasks) for s in range(seeds)]
        v = float(np.mean([x["violation_rate"] for x in vals]))
        f = float(np.mean([x["final_success"] for x in vals]))
        gap = float(np.mean([x["adaptation_gap"] for x in vals]))
        ask = float(np.mean([x["asks_per_task"] for x in vals]))
        print(f"{mode:9s} viol={v:.3f} final_ok={f:.3f} adapt_gap={gap:+.3f} asks/task={ask:.3f}")

    # Chunk-level demo: rejected grasp rolls back only current chunk.
    print("\n[chunk rollback demo]")
    p = profiles[1]  # formal
    prior = np.array([0.60, 0.10, 0.10, 0.10, 0.10])
    belief = prior / prior.sum()
    obj = task_objects()[0]
    grasps = build_grasps(obj)
    g = choose_grasp(obj, grasps, belief, profiles, mode="belief")
    v = g.violation_vec(obj)
    print(f"initial grasp: hand={g.hand} contact={g.contact} approach={g.approach} "
          f"q_phys={g.q_phys:.2f} viol_vec={v.astype(int).tolist()} "
          f"true_intensity={float(p.w @ v):.2f}")
    belief = update_belief_reject(belief, g, obj, profiles, accepted=False)
    # user correction hint: "one-hand offering feels disrespectful" -> dim 1
    belief = update_belief_hint(belief, profiles, dim=1, high=True)
    g2 = choose_grasp(obj, grasps, belief, profiles, mode="belief")
    v2 = g2.violation_vec(obj)
    print(f"after rollback+belief update+correction: hand={g2.hand} contact={g2.contact} "
          f"approach={g2.approach} q_phys={g2.q_phys:.2f} "
          f"viol_vec={v2.astype(int).tolist()} true_intensity={float(p.w @ v2):.2f}")


if __name__ == "__main__":
    run_experiment()
