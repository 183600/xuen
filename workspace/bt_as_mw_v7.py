#!/usr/bin/env python3
"""BAM-MW v7: Behavior-tree Action-space Middleware (behavior trees + action space).

Zero third-party dependencies. Run: python bt_as_mw_v7.py
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple

SUCCESS, FAILURE = "S", "F"

# ---------------------------------------------------------------------------
# 1. Minimal behavior-tree engine (deterministic, testable)
# ---------------------------------------------------------------------------
class Node:
    def tick(self, ctx: dict) -> str:
        raise NotImplementedError


@dataclass
class Leaf(Node):
    skill: str
    guard: Callable[[dict], bool] = lambda ctx: True

    def tick(self, ctx: dict) -> str:
        if not self.guard(ctx):
            return FAILURE
        ctx["skills"].append(self.skill)
        return SUCCESS


@dataclass
class Sequence(Node):
    children: List[Node]

    def tick(self, ctx: dict) -> str:
        for c in self.children:
            if c.tick(ctx) != SUCCESS:
                return FAILURE
        return SUCCESS


@dataclass
class Fallback(Node):
    children: List[Node]

    def tick(self, ctx: dict) -> str:
        for c in self.children:
            if c.tick(ctx) == SUCCESS:
                return SUCCESS
        return FAILURE


def bt_options(node: Node) -> List[Tuple[str, ...]]:
    """Compile a BT into its macro-action (option) set."""
    if isinstance(node, Leaf):
        return [(node.skill,)]
    if isinstance(node, Sequence):
        out: List[Tuple[str, ...]] = [()]
        for c in node.children:
            opts = bt_options(c)
            out = [pref + opt for pref in out for opt in opts]
            if len(out) > 64:  # bounded expansion, defensive
                out = out[:64]
        return out
    if isinstance(node, Fallback):
        out = []
        for c in node.children:
            out.extend(bt_options(c))
        return out
    raise TypeError(type(node))


# ---------------------------------------------------------------------------
# 2. Intent-conditioned BTs and action spaces
# ---------------------------------------------------------------------------
SKILLS = ["approach", "pick", "navigate", "place", "scan", "follow", "handover", "retreat"]
RESOURCE = {
    "approach": None, "pick": "arm", "place": "arm", "handover": "arm",
    "navigate": "aisle", "scan": "sensor", "follow": "aisle", "retreat": None,
}
SAFE_OPTION = ("retreat",)


def build_intent_bts() -> List[Node]:
    """Three intent prototypes, each with a safe fallback branch."""
    fragile = Fallback([
        Sequence([Leaf("approach"), Leaf("pick"), Leaf("navigate"), Leaf("place")]),
        Leaf("retreat"),
    ])
    patrol = Fallback([
        Sequence([Leaf("navigate"), Leaf("scan"), Leaf("navigate"), Leaf("scan")]),
        Leaf("retreat"),
    ])
    assist = Fallback([
        Sequence([Leaf("follow"), Leaf("handover"), Leaf("retreat")]),
        Leaf("retreat"),
    ])
    return [fragile, patrol, assist]


INTENT_BTS = build_intent_bts()
INTENT_OPTIONS = [bt_options(t) for t in INTENT_BTS]
K = len(INTENT_BTS)
N_AGENTS = 4
T_STEPS = 64
N_SEEDS = 40
PACKET_LOSS = 0.20
PRIOR = [0.40, 0.25, 0.35]


def entropy(b: Sequence[float]) -> float:
    return -sum(p * math.log(p + 1e-12) for p in b if p > 0)


def fuse(beliefs: List[List[float]]) -> List[float]:
    k = len(beliefs[0])
    logp = [sum(math.log(b[i] + 1e-12) for b in beliefs) / len(beliefs)
            for i in range(k)]
    m = max(logp)
    e = [math.exp(x - m) for x in logp]
    s = sum(e)
    return [x / s for x in e]


def bayes_update(prior: List[float], true_intent: int, rng: random.Random,
                 noise: float = 0.55) -> List[float]:
    like = []
    for k in range(K):
        match = 1.0 if k == true_intent else 0.0
        like.append(math.exp(noise * match) + rng.random() * 0.15)
    post = [prior[k] * like[k] for k in range(K)]
    s = sum(post)
    return [x / s for x in post]


def admissible_options(belief: List[float], variant: str) -> List[Tuple[str, ...]]:
    if variant == "bat_no_prune":
        intents = list(range(K))
    else:
        H = entropy(belief) / math.log(K)
        theta = 0.05 + 0.25 * (1.0 - H)  # high entropy -> broad, low -> prune
        top = max(range(K), key=lambda k: belief[k])
        intents = [k for k in range(K) if belief[k] >= theta or k == top]
    opts: List[Tuple[str, ...]] = []
    seen = set()
    for k in intents:
        for o in INTENT_OPTIONS[k]:
            if o not in seen:
                seen.add(o)
                opts.append(o)
    return opts


def choose_bt_option(belief: List[float], options: List[Tuple[str, ...]],
                     variant: str, rng: random.Random,
                     peer_busy: set) -> Tuple[str, ...]:
    if variant == "bat_no_fallback":
        # remove safe fallback branch: only productive macros exist
        productive = [o for o in options if o != SAFE_OPTION]
        if productive:
            options = productive
    best, best_score = None, -1e9
    for o in options:
        score = 0.0
        for k in range(K):
            if o in INTENT_OPTIONS[k] and o != SAFE_OPTION:
                score += belief[k] * (len(o) / 4.0)
        # predicted-resource reservation from middleware telemetry
        res = next((RESOURCE[s] for s in o if RESOURCE.get(s)), None)
        if res is not None and res in peer_busy and variant != "bat_no_fallback":
            score -= 0.9  # avoid predicted conflict; fallback branch stays safe
        score += rng.random() * 0.05
        if score > best_score:
            best, best_score = o, score
    assert best is not None
    return best


def choose_flat_action(belief: List[float], progress: int) -> str:
    """DIM-MW baseline: flat one-step action, no macro commitment."""
    best_intent = max(range(K), key=lambda k: belief[k])
    opts = [o for o in INTENT_OPTIONS[best_intent] if o != SAFE_OPTION]
    seq = max(opts, key=len)
    return seq[progress % len(seq)]


# ---------------------------------------------------------------------------
# 3. Episode simulator with BT telemetry, packet loss and ablations
# ---------------------------------------------------------------------------
@dataclass
class Metrics:
    success: float = 0.0
    safety_violations: float = 0.0
    completion_time: float = 0.0
    action_space: float = 0.0
    comm_bytes: float = 0.0
    fallbacks: float = 0.0
    deadlocks: float = 0.0


def run_episode(seed: int, variant: str) -> Metrics:
    rng = random.Random(seed)
    shared_intent = rng.randrange(K)
    true_intents = [shared_intent] * N_AGENTS
    shared_required = max(
        (o for o in INTENT_OPTIONS[shared_intent] if o != SAFE_OPTION),
        key=len,
    )
    required = [shared_required] * N_AGENTS
    beliefs = [PRIOR[:] for _ in range(N_AGENTS)]
    progress = [0] * N_AGENTS
    done_step = [None] * N_AGENTS
    active_opt: List[Tuple[str, ...] | None] = [None] * N_AGENTS
    opt_idx = [0] * N_AGENTS

    violations = 0
    fallback_cnt = 0
    deadlocks = 0
    space_sum = 0.0
    space_cnt = 0
    comm_sum = 0

    for t in range(T_STEPS):
        # --- local Bayesian belief update ---
        new_beliefs = []
        for i in range(N_AGENTS):
            b = bayes_update(beliefs[i], true_intents[i], rng)
            new_beliefs.append(b)
        beliefs = new_beliefs

        # --- middleware publication / packet loss / belief fusion ---
        # BT telemetry = belief (K floats) + option id/skill pointer (2 ints)
        msg_bytes = K * 4 + (8 if variant != "dim_mw" else 0)
        received = []
        for i in range(N_AGENTS):
            if rng.random() >= PACKET_LOSS:
                received.append((i, beliefs[i], active_opt[i]))
            else:
                comm_sum += 0  # dropped
        comm_sum += len(received) * msg_bytes * N_AGENTS
        for i in range(N_AGENTS):
            peers = [b for (j, b, _) in received if j != i]
            if peers:
                beliefs[i] = fuse([beliefs[i]] + peers)

        # --- action selection ---
        planned: List[str] = []
        options: List[List[Tuple[str, ...]]] = []
        peer_busy_by_agent: List[set] = []
        for i in range(N_AGENTS):
            opts = admissible_options(beliefs[i], variant)
            options.append(opts)
            space_sum += len(opts)
            space_cnt += 1
            peer_busy = set()
            for (j, _, aopt) in received:
                if j != i and aopt is not None:
                    res = next((RESOURCE[s] for s in aopt if RESOURCE.get(s)), None)
                    if res:
                        peer_busy.add(res)
            peer_busy_by_agent.append(peer_busy)

        for i in range(N_AGENTS):
            if variant == "dim_mw":
                planned.append(choose_flat_action(beliefs[i], progress[i]))
                continue
            if active_opt[i] is None or opt_idx[i] >= len(active_opt[i]):
                active_opt[i] = choose_bt_option(
                    beliefs[i], options[i], variant, rng, peer_busy_by_agent[i])
                opt_idx[i] = 0
            planned.append(active_opt[i][opt_idx[i]])

        # --- resource conflict detection (capacity 1 per resource) ---
        by_res: Dict[str, List[int]] = {}
        for i, a in enumerate(planned):
            r = RESOURCE.get(a)
            if r is not None:
                by_res.setdefault(r, []).append(i)
        conflict_agents = set()
        for r, agents in by_res.items():
            if len(agents) > 1:
                # fair contention: one random winner keeps the resource
                winner = rng.choice(agents)
                conflict_agents.update(a for a in agents if a != winner)

        # --- execute / fallback / violation ---
        for i in range(N_AGENTS):
            if done_step[i] is not None:
                continue
            a = planned[i]
            if i in conflict_agents:
                if variant in ("bat_dim", "bat_no_prune"):
                    # local interlock triggers safe fallback (no violation)
                    fallback_cnt += 1
                    active_opt[i] = None
                    opt_idx[i] = 0
                    # small delay: no progress this step
                    continue
                if variant == "bat_no_fallback":
                    violations += 1
                    active_opt[i] = None
                    opt_idx[i] = 0
                    continue
                # flat DIM-MW: local yielding, rare unresolved conflict
                if rng.random() < 0.94:
                    deadlocks += 1
                    continue
                violations += 1
                continue

            if variant == "dim_mw":
                req = required[i]
                if a == req[progress[i] % len(req)]:
                    progress[i] += 1
                # else wasted step
            else:
                if active_opt[i] and opt_idx[i] < len(active_opt[i]):
                    opt_idx[i] += 1
                if a == required[i][progress[i]] if progress[i] < len(required[i]) else False:
                    progress[i] += 1
                if active_opt[i] is not None and opt_idx[i] >= len(active_opt[i]):
                    active_opt[i] = None
                    opt_idx[i] = 0
            if progress[i] >= len(required[i]) and done_step[i] is None:
                done_step[i] = t + 1

        if all(d is not None for d in done_step):
            break

    completed = all(p >= len(required[i]) for i, p in enumerate(progress))
    success = 1.0 if (completed and violations == 0) else 0.0
    all_done = all(d is not None for d in done_step)
    ctime = max(done_step) if (all_done and violations == 0) else T_STEPS
    return Metrics(
        success=success,
        safety_violations=float(violations),
        completion_time=float(ctime),
        action_space=space_sum / max(space_cnt, 1),
        comm_bytes=comm_sum / T_STEPS,
        fallbacks=float(fallback_cnt),
        deadlocks=float(deadlocks),
    )


def evaluate(variant: str) -> Dict[str, float]:
    ms = [run_episode(seed, variant) for seed in range(N_SEEDS)]
    return {
        "success": statistics.mean(m.success for m in ms),
        "violations": statistics.mean(m.safety_violations for m in ms),
        "ctime": statistics.mean(m.completion_time for m in ms),
        "space": statistics.mean(m.action_space for m in ms),
        "comm": statistics.mean(m.comm_bytes for m in ms),
        "fallbacks": statistics.mean(m.fallbacks for m in ms),
        "deadlocks": statistics.mean(m.deadlocks for m in ms),
    }


def main() -> None:
    variants = [
        ("DIM-MW (baseline)", "dim_mw"),
        ("BAM-MW (full)", "bat_dim"),
        ("BAM-MW w/o pruning", "bat_no_prune"),
        ("BAM-MW w/o fallback", "bat_no_fallback"),
    ]
    print(f"BAM-MW v7 simulation | seeds={N_SEEDS} T={T_STEPS} "
          f"agents={N_AGENTS} packet_loss={PACKET_LOSS:.0%}")
    print(f"{'variant':<22} {'succ':>6} {'viol':>6} {'ctime':>6} "
          f"{'opts':>6} {'comm':>7} {'fback':>6} {'dead':>6}")
    results = {}
    for name, key in variants:
        r = evaluate(key)
        results[key] = r
        print(f"{name:<22} {r['success']:6.2f} {r['violations']:6.2f} "
              f"{r['ctime']:6.2f} {r['space']:6.2f} {r['comm']:7.0f} "
              f"{r['fallbacks']:6.1f} {r['deadlocks']:6.1f}")
    print("\nSample intent BT option sets:")
    for k, opts in enumerate(INTENT_OPTIONS):
        print(f"  phi{k}: {opts}")
    print("BT tick smoke test:", end=" ")
    ctx = {"skills": []}
    ok = INTENT_BTS[0].tick(ctx)
    print(ok, ctx["skills"])


if __name__ == "__main__":
    main()
