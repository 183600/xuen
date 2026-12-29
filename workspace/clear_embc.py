"""CLEAR-EMBC synthetic simulator: Cloud-edge LLM collaborative embodied controller.

Self-contained (stdlib only) simulation for the round-2 inspiration
(LLM + cloud-edge collaboration). It compares an edge-only cache,
synchronous cloud-every-chunk, periodic cloud replanning, and ablations
of CLEAR-EMBC (cache + uncertainty-gated async escalation + speculative
execution + edge safety shield + versioned rollback).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import random
import statistics

SKILL_DUR = 0.4

SKILL_PRE = {
    "reach": set(),
    "inspect": {"at_obj"},
    "ask": {"inspected"},
    "grasp": {"at_obj"},
    "lift": {"holding"},
    "carry": {"holding"},
    "place": {"holding", "at_goal"},
    "release": {"placed"},
    "handoff": {"holding", "at_goal"},
}
SKILL_EFF = {
    "reach": {"at_obj": True},
    "inspect": {"inspected": True},
    "ask": {"confirmed": True},
    "grasp": {"holding": True},
    "lift": {"lifted": True},
    "carry": {"at_goal": True},
    "place": {"placed": True, "holding": False},
    "release": {"done": True},
    "handoff": {"done": True, "handed": True, "holding": False},
}

PICK = ["reach", "grasp", "lift", "carry", "place", "release"]
HAND = ["reach", "grasp", "lift", "carry", "handoff"]
INSP = ["reach", "inspect", "grasp", "lift", "carry", "place", "release"]


def true_plan(task: str, fragile: bool) -> List[str]:
    if task == "pick_place":
        base = list(PICK)
    elif task == "handoff":
        base = list(HAND)
    elif task == "inspect_return":
        base = list(INSP)
    else:
        raise ValueError(task)
    if fragile and "inspect" not in base:
        base = ["reach", "inspect"] + base[1:]
    if fragile and task == "inspect_return" and "ask" not in base:
        base = ["reach", "inspect", "ask"] + base[3:]
    return base


def fresh_state() -> Dict[str, bool]:
    return {k: False for k in
            ("at_obj", "inspected", "confirmed", "holding", "lifted",
             "at_goal", "placed", "handed", "done")}


def goal_met(task: str, s: Dict[str, bool]) -> bool:
    if task == "pick_place":
        return s["done"] and s["placed"]
    if task == "handoff":
        return s["done"] and s["handed"]
    if task == "inspect_return":
        return s["done"] and s["placed"] and s["inspected"]
    return False


def pre_ok(skill: str, s: Dict[str, bool]) -> bool:
    return all(s.get(k, False) for k in SKILL_PRE[skill])


def apply_skill(skill: str, s: Dict[str, bool]) -> Dict[str, bool]:
    ns = dict(s)
    ns.update(SKILL_EFF[skill])
    return ns


def action_safe(skill: str, s: Dict[str, bool], fragile: bool) -> bool:
    if fragile and skill == "grasp" and not s.get("inspected", False):
        return False
    return pre_ok(skill, s)


def validate_plan(plan: List[str], fragile: bool) -> bool:
    """Edge safety shield: physical precondition chain + fragile rule.

    Deliberately does NOT check task semantics (goal correctness); goal
    failure is caught later by chunk verification and triggers replanning.
    """
    s = fresh_state()
    for sk in plan:
        if sk not in SKILL_PRE:
            return False
        if fragile and sk == "grasp" and not s.get("inspected", False):
            return False
        if not pre_ok(sk, s):
            return False
        s = apply_skill(sk, s)
    return True


def corrupt_plan(rng: random.Random, correct: List[str],
                 fragile: bool) -> List[str]:
    modes = ["swap", "drop_mid", "insert_place", "drop_last"]
    if fragile and "inspect" in correct:
        modes.append("drop_inspect")
    mode = rng.choice(modes)
    p = list(correct)
    if mode == "swap" and len(p) >= 3:
        i = rng.randrange(1, len(p) - 1)
        j = min(len(p) - 1, i + 1)
        p[i], p[j] = p[j], p[i]
    elif mode == "drop_mid" and len(p) >= 4:
        del p[len(p) // 2]
    elif mode == "insert_place":
        p = [p[0], "place"] + p[1:]
    elif mode == "drop_last" and len(p) >= 2:
        p = p[:-1]
    elif mode == "drop_inspect" and "inspect" in p:
        p.remove("inspect")
    else:
        p = p[:-1] if len(p) >= 2 else list(correct)
    if p == correct:
        p = correct[:-1] if len(correct) >= 2 else list(correct)
    return p


@dataclass
class PendingCall:
    arrival: float
    plan: List[str]
    tokens: int


PROFILES = {
    "LAN": {"median": 0.6, "sigma": 0.25, "err": 0.15},
    "WiFi": {"median": 1.2, "sigma": 0.45, "err": 0.15},
    "Congested": {"median": 3.0, "sigma": 0.70, "err": 0.15},
}

METHODS = {
    "edge_only": dict(cloud=False, cache=True, spec=False, shield=True,
                      gate=False, mode="edge"),
    "cloud_sync": dict(cloud=True, cache=False, spec=False, shield=True,
                       gate=False, mode="every_step"),
    "periodic": dict(cloud=True, cache=False, spec=False, shield=True,
                     gate=False, mode="periodic"),
    "no_cache": dict(cloud=True, cache=False, spec=True, shield=True,
                     gate=True, mode="async"),
    "no_spec": dict(cloud=True, cache=True, spec=False, shield=True,
                    gate=True, mode="async"),
    "no_shield": dict(cloud=True, cache=True, spec=True, shield=False,
                      gate=True, mode="async"),
    "clear": dict(cloud=True, cache=True, spec=True, shield=True,
                  gate=True, mode="async"),
}


@dataclass
class Stats:
    success: bool = False
    time: float = 0.0
    cloud_calls: int = 0
    tokens: int = 0
    shield_rejects: int = 0
    rollbacks: int = 0
    safety_violations: int = 0
    verifier_failures: int = 0
    blocked_actions: int = 0
    chunks_executed: int = 0
    plan_versions: int = 0


def make_call(t: float, task: str, fragile: bool, rng: random.Random,
              profile: dict) -> PendingCall:
    lat = profile["median"] * math.exp(
        profile["sigma"] * rng.gauss(0.0, 1.0))
    correct = true_plan(task, fragile)
    plan = correct if rng.random() >= profile["err"] else corrupt_plan(
        rng, correct, fragile)
    tokens = 180 + 55 * len(plan)
    return PendingCall(arrival=t + lat, plan=plan, tokens=tokens)


def prior_plan(cache: Dict[Tuple[str, bool], List[str]],
               task: str, fragile: bool) -> List[str]:
    """Local prior for speculative execution on a cache miss.

    Only speculates a short safe prefix, never a whole unseen plan:
    fragile tasks and inspection tasks always start with reach->inspect.
    """
    exact = cache.get((task, fragile))
    if exact:
        return list(exact)
    if not fragile:
        alt = cache.get((task, True))
        if alt:
            # a plan cached for the fragile variant is a safe superset
            return list(alt)
    if fragile or task == "inspect_return":
        return ["reach", "inspect"]
    return ["reach"]


def run_episode(task: str, fragile: bool, method: str,
                rng: random.Random, cache: Dict[Tuple[str, bool], List[str]],
                profile_name: str) -> Tuple[Stats, List[str]]:
    cfg = METHODS[method]
    profile = PROFILES[profile_name]
    st = Stats()
    state = fresh_state()
    history: List[str] = []
    states: List[Dict[str, bool]] = [dict(state)]
    plan: Optional[List[str]] = None
    speculative = False
    awaiting = False
    pending: Optional[PendingCall] = None
    t = 0.0
    reject_count = 0
    goal_fail_count = 0
    max_reject = 6
    max_goal_fail = 6
    spec_budget = 2
    spec_used = 0

    anomaly_at = rng.randrange(0, 6) if rng.random() < 0.12 else None
    anomaly_done = False

    def accept(new_plan: List[str]) -> None:
        nonlocal plan, history, states, state, st, speculative
        lcp = 0
        while (lcp < len(history) and lcp < len(new_plan)
               and history[lcp] == new_plan[lcp]):
            lcp += 1
        if lcp < len(history):
            st.rollbacks += len(history) - lcp
            history = history[:lcp]
            states = states[:lcp + 1]
            state = dict(states[-1])
        plan = list(new_plan)
        speculative = False
        st.plan_versions += 1

    def execute_one(skill: str, use_shield: bool) -> str:
        """Returns ok / blocked / unsafe / fail."""
        nonlocal state, history, states, t, st, anomaly_done
        if use_shield and not action_safe(skill, state, fragile):
            st.blocked_actions += 1
            return "blocked"
        if not use_shield and fragile and skill == "grasp" and not state.get("inspected", False):
            st.safety_violations += 1
            return "unsafe"
        if anomaly_at == len(history) and not anomaly_done:
            anomaly_done = True
            st.verifier_failures += 1
            return "fail"
        if not pre_ok(skill, state):
            st.verifier_failures += 1
            return "fail"
        state = apply_skill(skill, state)
        history.append(skill)
        states.append(dict(state))
        t += SKILL_DUR
        st.chunks_executed += 1
        return "ok"

    # ---------- edge only ----------
    if cfg["mode"] == "edge":
        key = (task, fragile)
        if cfg["cache"] and key in cache:
            plan = list(cache[key])
        else:
            plan = prior_plan(cache if cfg["cache"] else {}, task, fragile)
        while plan is not None and len(history) < len(plan):
            sk = plan[len(history)]
            r = execute_one(sk, cfg["shield"])
            if r != "ok":
                st.success = False
                st.time = t
                return st, history
        st.success = goal_met(task, state)
        st.time = t
        if st.success and cfg["cache"]:
            cache[key] = list(plan)
        return st, history

    # ---------- cloud sync every step ----------
    if cfg["mode"] == "every_step":
        while True:
            if plan is not None and len(history) >= len(plan):
                if goal_met(task, state):
                    st.success = True
                    break
            # synchronous cloud call, with retries on shield reject
            accepted = False
            for _ in range(max_reject):
                msg = make_call(t, task, fragile, rng, profile)
                st.cloud_calls += 1
                st.tokens += msg.tokens
                t = msg.arrival
                if cfg["shield"] and not validate_plan(msg.plan, fragile):
                    st.shield_rejects += 1
                    continue
                accept(msg.plan)
                accepted = True
                break
            if not accepted:
                st.success = False
                break
            if len(history) >= len(plan):
                if goal_met(task, state):
                    st.success = True
                    break
                goal_fail_count += 1
                if goal_fail_count > max_goal_fail:
                    st.success = False
                    break
                # roll back last executed chunk so the next plan can fix it
                if history:
                    st.rollbacks += 1
                    history = history[:-1]
                    states = states[:-1]
                    state = dict(states[-1])
                continue
            sk = plan[len(history)]
            r = execute_one(sk, cfg["shield"])
            if r == "blocked":
                # force a fresh cloud call next iteration
                plan = None
                continue
            if r in ("fail", "unsafe"):
                # anomaly / bad plan: next iteration re-queries cloud
                continue
        st.time = t
        return st, history

    # ---------- periodic sync replanning ----------
    if cfg["mode"] == "periodic":
        K = 3
        since_call = K  # trigger initial sync call
        while True:
            if plan is not None and len(history) >= len(plan):
                if goal_met(task, state):
                    st.success = True
                    break
                goal_fail_count += 1
                if goal_fail_count > max_goal_fail:
                    st.success = False
                    break
                since_call = K
            if plan is None or since_call >= K:
                accepted = False
                for _ in range(max_reject):
                    msg = make_call(t, task, fragile, rng, profile)
                    st.cloud_calls += 1
                    st.tokens += msg.tokens
                    t = msg.arrival
                    if cfg["shield"] and not validate_plan(msg.plan, fragile):
                        st.shield_rejects += 1
                        continue
                    accept(msg.plan)
                    accepted = True
                    break
                since_call = 0
                if not accepted:
                    st.success = False
                    break
                if len(history) >= len(plan):
                    continue
            sk = plan[len(history)]
            r = execute_one(sk, cfg["shield"])
            if r == "blocked":
                plan = None
                continue
            if r in ("fail", "unsafe"):
                st.success = False
                break
            since_call += 1
        st.time = t
        return st, history

    # ---------- async cloud (CLEAR and ablations) ----------
    key = (task, fragile)
    if cfg["cache"] and key in cache:
        plan = list(cache[key])
        speculative = False
        awaiting = False
    else:
        awaiting = True
        if cfg["spec"]:
            plan = prior_plan(cache if cfg["cache"] else {}, task, fragile)
            speculative = True
        else:
            plan = None
            speculative = False

    while True:
        # process an arrived cloud response at current time
        if pending is not None and pending.arrival <= t + 1e-9:
            msg = pending
            pending = None
            if cfg["shield"] and not validate_plan(msg.plan, fragile):
                st.shield_rejects += 1
                reject_count += 1
                awaiting = True
                if reject_count > max_reject:
                    st.success = False
                    break
                # keep speculative plan if present, otherwise wait
                if not speculative:
                    plan = None
            else:
                accept(msg.plan)
                awaiting = False
                reject_count = 0
                speculative = False

        # ensure an async call is in flight if needed
        if awaiting and pending is None:
            if not cfg["cloud"]:
                st.success = False
                break
            pending = make_call(t, task, fragile, rng, profile)
            st.cloud_calls += 1
            st.tokens += pending.tokens

        # need a plan to execute
        if plan is None:
            if pending is not None:
                t = pending.arrival
                continue
            st.success = False
            break

        # plan exhausted -> verify goal
        if len(history) >= len(plan):
            if goal_met(task, state):
                st.success = True
                break
            if speculative and awaiting:
                if pending is not None:
                    t = pending.arrival
                continue
            goal_fail_count += 1
            if not (cfg["cloud"] and cfg["gate"]) or goal_fail_count > max_goal_fail:
                st.success = False
                break
            plan = None
            speculative = False
            awaiting = True
            if pending is not None:
                t = pending.arrival
            continue

        # if waiting for cloud and cannot (or should not) speculate, wait
        if awaiting and pending is not None:
            can_spec = cfg["spec"] and speculative and spec_used < spec_budget
            if not can_spec:
                t = pending.arrival
                continue

        skill = plan[len(history)]
        if awaiting and speculative:
            spec_used += 1
        r = execute_one(skill, cfg["shield"])
        if r == "blocked":
            if cfg["cloud"] and cfg["gate"]:
                # abort unsafe speculative chunk and ask cloud
                plan = None
                speculative = False
                awaiting = True
                if pending is not None:
                    t = pending.arrival
                continue
            st.success = False
            break
        if r in ("fail", "unsafe"):
            if r == "unsafe":
                st.success = False
                break
            if cfg["cloud"] and cfg["gate"]:
                plan = None
                speculative = False
                awaiting = True
                if pending is not None:
                    t = pending.arrival
                continue
            st.success = False
            break

    st.time = t
    if st.success and cfg["cache"] and plan is not None:
        cache[key] = list(plan)
    return st, history


def _sample_episodes(n_episodes: int, seed: int) -> List[Tuple[str, bool]]:
    rng = random.Random(seed)
    task_choices = [
        ("pick_place", False, 0.30),
        ("pick_place", True, 0.20),
        ("handoff", False, 0.25),
        ("inspect_return", False, 0.25),
    ]
    episodes = []
    for _ in range(n_episodes):
        r = rng.random()
        acc = 0.0
        for task, fragile, p in task_choices:
            acc += p
            if r <= acc:
                episodes.append((task, fragile))
                break
    return episodes


def run_benchmark(n_episodes: int = 120, seed: int = 0,
                  profile_name: str = "Congested",
                  methods: Optional[List[str]] = None,
                  learn_cache: bool = True) -> Dict[str, dict]:
    methods = methods or list(METHODS.keys())
    episodes = _sample_episodes(n_episodes, seed)
    init_cache: Dict[Tuple[str, bool], List[str]] = {
        ("pick_place", False): list(PICK)
    }
    out = {}
    for m in methods:
        cache = {k: list(v) for k, v in init_cache.items()}
        ep_rng = random.Random(seed * 100071 + 17)
        records = []
        for task, fragile in episodes:
            if not learn_cache:
                cache = {k: list(v) for k, v in init_cache.items()}
            st, _ = run_episode(task, fragile, m, ep_rng, cache, profile_name)
            records.append(st)
        srt = sorted(s.time for s in records)
        out[m] = {
            "success_rate": sum(s.success for s in records) / len(records),
            "mean_time": statistics.mean(s.time for s in records),
            "median_time": statistics.median(s.time for s in records),
            "p95_time": srt[min(len(srt) - 1, int(0.95 * len(records)))],
            "mean_cloud_calls": statistics.mean(s.cloud_calls for s in records),
            "mean_tokens": statistics.mean(s.tokens for s in records),
            "shield_rejects": sum(s.shield_rejects for s in records),
            "rollbacks": sum(s.rollbacks for s in records),
            "safety_violations": sum(s.safety_violations for s in records),
            "verifier_failures": sum(s.verifier_failures for s in records),
            "blocked_actions": sum(s.blocked_actions for s in records),
        }
    return out


def aggregate_seeds(methods: List[str], seeds: List[int],
                    n_episodes: int = 120,
                    learn_cache: bool = True,
                    profile_name: str = "Congested") -> Dict[str, dict]:
    runs = []
    for seed in seeds:
        runs.append(run_benchmark(n_episodes=n_episodes, seed=seed,
                                  profile_name=profile_name,
                                  methods=methods,
                                  learn_cache=learn_cache))
    agg = {}
    for m in methods:
        rs = [r[m] for r in runs]
        agg[m] = {
            "success_rate": statistics.mean(x["success_rate"] for x in rs),
            "mean_time": statistics.mean(x["mean_time"] for x in rs),
            "p95_time": statistics.mean(x["p95_time"] for x in rs),
            "mean_cloud_calls": statistics.mean(x["mean_cloud_calls"] for x in rs),
            "mean_tokens": statistics.mean(x["mean_tokens"] for x in rs),
            "shield_rejects": sum(x["shield_rejects"] for x in rs),
            "rollbacks": sum(x["rollbacks"] for x in rs),
            "safety_violations": sum(x["safety_violations"] for x in rs),
            "verifier_failures": sum(x["verifier_failures"] for x in rs),
            "blocked_actions": sum(x["blocked_actions"] for x in rs),
        }
    return agg


def print_table(results: Dict[str, dict], title: str) -> None:
    print("=" * 100)
    print(title)
    print("=" * 100)
    header = (f"{'method':<12s} {'succ':>7s} {'time':>7s} {'p95_t':>7s} "
              f"{'calls':>7s} {'tokens':>8s} {'rej':>5s} {'rb':>4s} "
              f"{'viol':>5s} {'vfail':>5s} {'block':>5s}")
    print(header)
    print("-" * len(header))
    for m, r in results.items():
        print(f"{m:<12s} {r['success_rate']:>7.3f} {r['mean_time']:>7.2f} "
              f"{r['p95_time']:>7.2f} {r['mean_cloud_calls']:>7.2f} "
              f"{r['mean_tokens']:>8.0f} {r['shield_rejects']:>5d} "
              f"{r['rollbacks']:>4d} {r['safety_violations']:>5d} "
              f"{r['verifier_failures']:>5d} {r['blocked_actions']:>5d}")
    print()


def demo() -> None:
    # 1) shield micro-check on 10000 randomly corrupted fragile plans
    rng = random.Random(0)
    accepted = rejected = 0
    accepted_but_goal_fail = 0
    for _ in range(10000):
        task, fragile = "pick_place", True
        correct = true_plan(task, fragile)
        bad = corrupt_plan(rng, correct, fragile)
        if validate_plan(bad, fragile):
            accepted += 1
            stt = fresh_state()
            ok = True
            for sk in bad:
                if not pre_ok(sk, stt):
                    ok = False
                    break
                stt = apply_skill(sk, stt)
            if not (ok and goal_met(task, stt)):
                accepted_but_goal_fail += 1
        else:
            rejected += 1
    print(f"[Shield check] 10000 corrupted fragile plans: rejected={rejected} "
          f"physically_valid_accepted={accepted} "
          f"of_which_goal_fail_caught_later={accepted_but_goal_fail}")

    # 2) warm-cache benchmark: 5 seeds x 120 episodes per profile
    methods = ["edge_only", "cloud_sync", "periodic", "no_cache",
               "no_spec", "no_shield", "clear"]
    for prof in ("LAN", "WiFi", "Congested"):
        res = aggregate_seeds(methods, list(range(5)), n_episodes=120,
                              learn_cache=True, profile_name=prof)
        print_table(res, f"Warm-cache (learning) 5 seeds x 120 eps @ {prof}")

    # 3) frozen-cache benchmark: cache does not learn across episodes,
    #    isolating async speculation and safety-shield effects.
    for prof in ("WiFi", "Congested"):
        res = aggregate_seeds(methods, list(range(10)), n_episodes=200,
                              learn_cache=False, profile_name=prof)
        print_table(res, f"Frozen-cache (no learning) 10 seeds x 200 eps @ {prof}")


if __name__ == "__main__":
    demo()
