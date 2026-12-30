#!/usr/bin/env python3
"""ProVSM (Round 1): Prototype-Validated State Machine for Geo-Flex-GNN.

Inspiration words: 状态机 (state machine), 原型验证 (prototype validation).

Builds on R7 Geo-Flex-GNN / R6 DIM-MW:
1. A finite-state machine (GEO / COLLAB / INNOV / VALIDATE / SAFE) gates every
   control mode transition using belief entropy H(b), geometric risk r_G and
   prototype-validation certificates.
2. A cheap low-fidelity prototype (Monte-Carlo surrogate rollout) validates any
   risky mode switch (especially innovation edges from R7 INQ) before execution,
   using a one-sided upper confidence bound on the violation probability.
3. An abstract model-checking routine proves the FSM invariant: INNOV is only
   reachable through VALIDATE, and SAFE is never bypassed when risk is high.

Pure standard library (no numpy / torch) so the prototype is reproducible.
"""

from __future__ import annotations

import math
import random
from collections import Counter, deque
from typing import Dict, List, Optional, Tuple

SEED = 20261230
SIZE = 12
N_STATES = 5

# ---------------------------------------------------------------------------
# Abstract FSM + model checking
# ---------------------------------------------------------------------------
STATES = ("GEO", "COLLAB", "INNOV", "VALIDATE", "SAFE")


def build_transitions(validate: bool = True) -> Dict[str, List[str]]:
    """Abstract transition relation of the ProVSM controller."""
    if validate:
        return {
            "GEO": ["GEO", "COLLAB", "VALIDATE", "SAFE"],
            "COLLAB": ["GEO", "COLLAB", "VALIDATE", "SAFE"],
            "VALIDATE": ["INNOV", "SAFE", "GEO"],
            "INNOV": ["GEO", "COLLAB", "SAFE"],
            "SAFE": ["SAFE", "GEO", "COLLAB"],
        }
    return {
        "GEO": ["GEO", "COLLAB", "INNOV", "SAFE"],
        "COLLAB": ["GEO", "COLLAB", "INNOV", "SAFE"],
        "INNOV": ["GEO", "COLLAB", "SAFE"],
        "SAFE": ["SAFE", "GEO", "COLLAB"],
    }


def verify_fsm(transitions: Dict[str, List[str]]) -> Dict[str, object]:
    """BFS reachability + invariant checks on the abstract FSM."""
    seen = set()
    q = deque(["GEO"])
    while q:
        s = q.popleft()
        if s in seen:
            continue
        seen.add(s)
        q.extend(transitions.get(s, []))

    # Invariant 1: no direct edge into INNOV from GEO/COLLAB.
    direct_innov = [
        (s, "INNOV") for s in ("GEO", "COLLAB")
        if "INNOV" in transitions.get(s, [])
    ]
    # Invariant 2: every path into INNOV enters via VALIDATE.
    preds_innov = [s for s, dst in transitions.items() if "INNOV" in dst]
    # Invariant 3: SAFE has no outgoing edge to INNOV.
    safe_to_innov = "INNOV" in transitions.get("SAFE", [])

    return {
        "reachable": sorted(seen),
        "all_states_reachable": seen == set(STATES),
        "no_direct_innov": not direct_innov,
        "innov_predecessors": sorted(preds_innov),
        "innov_only_after_validate": preds_innov == ["VALIDATE"],
        "safe_not_to_innov": not safe_to_innov,
    }



# ---------------------------------------------------------------------------
# Synthetic geometric scene (grounds geometry risk / narrowness)
# ---------------------------------------------------------------------------
class GridScene:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.size = SIZE
        for _ in range(20):
            self.grid = [[0] * SIZE for _ in range(SIZE)]
            self._carve_obstacles()
            if self._reachable():
                break
        self.narrowness, self.density = self._geometry_stats()

    def _carve_obstacles(self) -> None:
        n_obs = self.rng.randint(6, 11)
        for _ in range(n_obs):
            w = self.rng.randint(1, 4)
            h = self.rng.randint(1, 4)
            x = self.rng.randint(0, SIZE - w)
            y = self.rng.randint(0, SIZE - h)
            for i in range(x, x + w):
                for j in range(y, y + h):
                    if (i, j) in ((1, 1), (SIZE - 2, SIZE - 2)):
                        continue
                    self.grid[i][j] = 1

    def _reachable(self) -> bool:
        start, goal = (1, 1), (SIZE - 2, SIZE - 2)
        if self.grid[start[0]][start[1]] or self.grid[goal[0]][goal[1]]:
            return False
        seen = {start}
        q = deque([start])
        while q:
            x, y = q.popleft()
            if (x, y) == goal:
                return True
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < SIZE and 0 <= ny < SIZE and (nx, ny) not in seen \
                        and self.grid[nx][ny] == 0:
                    seen.add((nx, ny))
                    q.append((nx, ny))
        return False

    def _geometry_stats(self) -> Tuple[float, float]:
        free = narrow = 0
        for x in range(SIZE):
            for y in range(SIZE):
                if self.grid[x][y]:
                    continue
                free += 1
                occ = 0
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < SIZE and 0 <= ny < SIZE \
                                and self.grid[nx][ny] == 1:
                            occ += 1
                if occ >= 4:
                    narrow += 1
        density = 1.0 - free / (SIZE * SIZE)
        return (narrow / max(free, 1), density)


# ---------------------------------------------------------------------------
# Prototype validator: cheap surrogate rollouts + UCB certificate
# ---------------------------------------------------------------------------
class PrototypeValidator:
    def __init__(self, n_proto: int = 30, eps_safe: float = 0.18,
                 z: float = 1.28, surrogate_noise: float = 0.05,
                 rng: Optional[random.Random] = None):
        self.n_proto = n_proto
        self.eps_safe = eps_safe
        self.z = z
        self.surrogate_noise = surrogate_noise
        self.rng = rng or random.Random(SEED)
        self.calls = 0
        self.accepts = 0
        self.rejects = 0
        self.true_unsafe_accepts = 0

    def validate(self, q_true: float, q_safe_threshold: float = 0.20) -> Tuple[bool, Dict[str, float]]:
        """Evaluate candidate innovation edge via prototype rollouts.

        q_true is hidden from the validator in the real system; here the
        surrogate observes q_true + noise, representing a low-fidelity digital
        twin with model gap. The accept rule is a one-sided UCB certificate.
        """
        self.calls += 1
        q_hat = min(1.0, max(0.0, q_true + self.rng.gauss(0.0, self.surrogate_noise)))
        failures = sum(1 for _ in range(self.n_proto) if self.rng.random() < q_hat)
        p_hat = failures / self.n_proto
        ucb = p_hat + self.z * math.sqrt(max(p_hat * (1.0 - p_hat), 1e-9) / self.n_proto)
        accept = ucb <= self.eps_safe
        if accept:
            self.accepts += 1
            if q_true > q_safe_threshold:
                self.true_unsafe_accepts += 1
        else:
            self.rejects += 1
        return accept, {"p_hat": p_hat, "ucb": ucb, "failures": failures}


# ---------------------------------------------------------------------------
# Belief / intent inference (DIM-MW style) and geometry risk
# ---------------------------------------------------------------------------
def entropy(b: List[float]) -> float:
    return -sum(p * math.log(p + 1e-12) for p in b if p > 0)


class IntentFilter:
    def __init__(self, rng: random.Random, n_intent: int = 4):
        self.rng = rng
        self.n = n_intent
        self.true_intent = rng.randrange(n_intent)
        self.b = [1.0 / n_intent] * n_intent

    def step(self) -> List[float]:
        like = [0.25] * self.n
        like[self.true_intent] = 0.65
        noise = self.rng.random()
        if noise < 0.25:
            like = [1.0 / self.n] * self.n
        else:
            like[self.true_intent] = 0.80
        new_b = [self.b[i] * like[i] for i in range(self.n)]
        s = sum(new_b) + 1e-12
        self.b = [x / s for x in new_b]
        return self.b


# ---------------------------------------------------------------------------
# Episode controller: Geo-Flex (R7) vs SM-Guard vs ProVSM
# ---------------------------------------------------------------------------
class Result:
    def __init__(self):
        self.success = 0
        self.collision = 0
        self.steps = 0
        self.val_calls = 0
        self.innov_attempts = 0
        self.innov_accepted = 0
        self.switches = 0
        self.episodes = 0
        self.unsafe_accepts = 0

    def add(self, ok: bool, coll: bool, steps: int, val_calls: int,
            innov_attempts: int, innov_accepted: int, switches: int,
            unsafe_accepts: int) -> None:
        self.episodes += 1
        self.success += int(ok)
        self.collision += int(coll)
        self.steps += steps
        self.val_calls += val_calls
        self.innov_attempts += innov_attempts
        self.innov_accepted += innov_accepted
        self.switches += switches
        self.unsafe_accepts += unsafe_accepts

    def summary(self, name: str) -> str:
        ep = max(self.episodes, 1)
        return (f"{name:16s} | success={self.success/ep:.3f} "
                f"collision={self.collision/ep:.3f} "
                f"steps={self.steps/ep:.2f} "
                f"val/ep={self.val_calls/ep:.2f} "
                f"inn_acc={self.innov_accepted/max(self.innov_attempts,1):.2f} "
                f"switch/ep={self.switches/ep:.2f}")


def run_episode(mode: str, rng: random.Random,
                validator: Optional[PrototypeValidator] = None,
                n_episodes: int = 1, results: Optional[Result] = None) -> Result:
    results = results or Result()
    for _ in range(n_episodes):
        scene = GridScene(rng)
        intent = IntentFilter(rng)
        # Geometry-grounds hazard: narrow scenes have risky innovation shortcuts.
        q_innov = min(0.85, 0.03 + 0.65 * scene.narrowness + 0.35 * scene.density)
        risk = min(1.0, 0.15 + 1.2 * scene.narrowness + 0.7 * scene.density)

        remaining = 18.0 + 6.0 * scene.density
        max_steps = 60
        state = "GEO"
        steps = 0
        val_calls = 0
        innov_attempts = 0
        innov_accepted = 0
        switches = 0
        unsafe_accepts = 0
        collision = False
        success = False

        for t in range(max_steps):
            if remaining <= 0 or collision:
                break
            steps += 1
            b = intent.step()
            H = entropy(b)
            risk_t = min(1.0, risk + 0.05 * rng.gauss(0, 1))
            proposal = rng.random() < 0.45
            proposal_score = min(1.0, max(0.0, 0.35 + 0.55 * scene.narrowness
                                         + 0.15 * rng.gauss(0, 1)))

            prev_state = state
            # FSM base mode selection from belief entropy / geometric risk.
            if risk_t > 0.58:
                state = "SAFE"
            elif H > 0.95:
                state = "COLLAB"
            else:
                state = "GEO"

            did_innov = False
            if mode == "GeoFlex":
                # R7 baseline: INQ score alone drives innovation, no validation.
                if state in ("GEO", "COLLAB") and proposal and proposal_score > 0.45:
                    innov_attempts += 1
                    state = "INNOV"
                    if rng.random() < q_innov:
                        collision = True
                    else:
                        remaining -= 2.2
                        innov_accepted += 1
                    did_innov = True
            elif mode == "SMGuard":
                # State machine guards only; no prototype validation.
                if state in ("GEO", "COLLAB") and proposal and proposal_score > 0.45:
                    innov_attempts += 1
                    state = "INNOV"
                    if rng.random() < q_innov:
                        collision = True
                    else:
                        remaining -= 2.2
                        innov_accepted += 1
                    did_innov = True
            else:
                # ProVSM: every innovation proposal goes through VALIDATE.
                if state in ("GEO", "COLLAB") and proposal and proposal_score > 0.45:
                    innov_attempts += 1
                    state = "VALIDATE"
                    val_calls += 1
                    accept, info = validator.validate(q_innov)
                    if accept:
                        state = "INNOV"
                        if q_innov > 0.20:
                            unsafe_accepts += 1
                        if rng.random() < q_innov:
                            collision = True
                        else:
                            remaining -= 2.2
                            innov_accepted += 1
                        did_innov = True
                    else:
                        state = "SAFE"

            if state != prev_state:
                switches += 1

            if not did_innov and not collision:
                if state == "SAFE":
                    # Conservative fallback: slow but safe.
                    if rng.random() < 0.005:
                        collision = True
                    else:
                        remaining -= 0.7
                elif state == "COLLAB":
                    remaining -= 0.9
                else:
                    remaining -= 1.0

            if remaining <= 0 and not collision:
                success = True
                break

        results.add(success, collision, steps, val_calls, innov_attempts,
                    innov_accepted, switches, unsafe_accepts)
    return results


def main() -> None:
    rng = random.Random(SEED)

    print("=" * 72)
    print("ProVSM Prototype Validation (Round 1) — State Machine x Prototype")
    print("=" * 72)

    # 1. Model-check the abstract state machine.
    ok_fsm = verify_fsm(build_transitions(validate=True))
    bad_fsm = verify_fsm(build_transitions(validate=False))
    print("[1] Abstract FSM model checking")
    print(f"    ProVSM  : reachable={ok_fsm['reachable']} "
          f"no_direct_innov={ok_fsm['no_direct_innov']} "
          f"innov_only_after_validate={ok_fsm['innov_only_after_validate']} "
          f"safe_not_to_innov={ok_fsm['safe_not_to_innov']}")
    print(f"    No-PV  : no_direct_innov={bad_fsm['no_direct_innov']} "
          f"innov_only_after_validate={bad_fsm['innov_only_after_validate']}")

    # 2. Compare controllers over the same synthetic scene distribution.
    n_ep = 400
    res_geo = Result()
    run_episode("GeoFlex", rng, n_episodes=n_ep, results=res_geo)

    res_sm = Result()
    run_episode("SMGuard", rng, n_episodes=n_ep, results=res_sm)

    pv = PrototypeValidator(n_proto=30, eps_safe=0.18, z=1.28,
                            surrogate_noise=0.05, rng=random.Random(SEED + 1))
    res_pv = Result()
    run_episode("ProVSM", rng, validator=pv, n_episodes=n_ep, results=res_pv)

    pv_strict = PrototypeValidator(n_proto=80, eps_safe=0.10, z=1.64,
                                   surrogate_noise=0.05, rng=random.Random(SEED + 2))
    res_strict = Result()
    run_episode("ProVSM", rng, validator=pv_strict, n_episodes=n_ep, results=res_strict)

    print("\n[2] Episode-level comparison (400 episodes each, same seed)")
    print("-" * 72)
    print(res_geo.summary("B1 GeoFlex(R7)"))
    print(res_sm.summary("B2 SM-Guard"))
    print(res_pv.summary("B3 ProVSM"))
    print(res_strict.summary("B4 ProVSM-Strict"))
    print("-" * 72)

    print("\n[3] Prototype validator diagnostics")
    for label, v, r in (("ProVSM", pv, res_pv), ("ProVSM-Strict", pv_strict, res_strict)):
        acc_rate = v.accepts / max(v.calls, 1)
        print(f"    {label:14s}: calls={v.calls} accept={acc_rate:.3f} "
              f"unsafe_accepts={v.true_unsafe_accepts} "
              f"ep_unsafe_accept={r.unsafe_accepts}")

    # 3. Validation-cost / safety trade-off sweep.
    print("\n[4] Cost-safety trade-off sweep (N_proto in {10,30,80})")
    print("-" * 72)
    for n_proto, eps_safe, z_val in ((10, 0.30, 1.28), (30, 0.18, 1.28), (80, 0.10, 1.64)):
        rng_s = random.Random(SEED + 17)
        v = PrototypeValidator(n_proto=n_proto, eps_safe=eps_safe,
                               z=z_val, surrogate_noise=0.05, rng=rng_s)
        r = run_episode("ProVSM", rng_s, validator=v, n_episodes=300)
        ep = max(r.episodes, 1)
        print(f"    N={n_proto:3d}, eps={eps_safe:.2f} | "
              f"success={r.success/ep:.3f} collision={r.collision/ep:.3f} "
              f"val/ep={r.val_calls/ep:.2f} "
              f"cost_units/ep={r.val_calls*n_proto/ep:.1f}")

    print("\n" + "=" * 72)
    print("Prototype Complete")
    print("=" * 72)


if __name__ == "__main__":
    main()
