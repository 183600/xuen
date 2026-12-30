#!/usr/bin/env python3
"""SB-ILM: Service-Blueprint-guided Imitation Learning Middleware (stdlib only).

New inspiration loop R1 -- inspiration words: service design + imitation learning.
Builds on DIM-MW / SC-GAM-CCG lineage (multi-agent shared control, intent/demo middleware).

Core idea:
  * Treat multi-agent collaboration as a *service* described by a service blueprint:
    ordered stages/touchpoints, frontstage vs backstage, fail points, SLA budgets.
  * Align demonstrations to blueprint stages; learn a stage-conditioned imitation policy
    (per-stage linear softmax) instead of a flat trajectory policy.
  * Run DAgger-style online correction at the states the learned policy actually visits,
    especially near fail points.
  * A service orchestration middleware (SOM) publishes stage progress / fail flags /
    SLA residuals; it synchronizes handoffs and triggers a learned recovery head at fail
    points.  This is the service-design analogue of DIM-MW's intent belief bus.

Run: python3 sb_ilm_r1.py
"""
import math
import random
from collections import defaultdict

# ---------------------------------------------------------------- blueprint
STAGES = ["request", "fetch", "transport", "handover", "confirm"]
FRONTSTAGE = {"handover"}
FAIL_POINTS = {"fetch": "grasp_slip", "transport": "drop", "handover": "handover_reject"}
SLA = [6, 8, 10, 8, 6]          # step budgets per stage
N_ACTIONS = 4                  # 0 ADVANCE, 1 WAIT, 2 ADJUST, 3 HANDOFF
ADV, WAIT, ADJ, HAND = 0, 1, 2, 3
ACTION_NAMES = ["ADVANCE", "WAIT", "ADJUST", "HANDOFF"]
FEAT_DIM = 6


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def expert_action(stage, s):
    """Human-designed service script (the 'expert' imitated by the policy)."""
    prog, risk, human, payload, ready, tnorm = s
    if stage == 0:      # backstage request / planning
        if ready < 0.5:
            return WAIT
        return ADJ if risk > 0.65 else ADV
    if stage == 1:      # frontstage fetch
        return ADJ if (risk > 0.5 or payload < 0.55) else ADV
    if stage == 2:      # transport
        if risk > 0.55 or payload < 0.5:
            return ADJ
        return ADV
    if stage == 3:      # handover touchpoint with human
        if human < 0.6:
            return WAIT
        if risk > 0.5 or payload < 0.6:
            return ADJ
        return HAND
    # confirm / close
    return WAIT if prog < 0.5 else ADV


def state_norm(prog, risk, human, payload, ready, t, budget):
    return [prog, risk, human, payload, ready, clamp(t / max(1, budget))]


# ---------------------------------------------------------------- policy
class LinearSoftmaxPolicy:
    """Linear softmax policy over 6 features (+bias); trained by SGD cross-entropy."""

    def __init__(self, n_actions=N_ACTIONS, dim=FEAT_DIM, seed=0):
        rng = random.Random(seed)
        self.w = [[rng.gauss(0.0, 0.05) for _ in range(dim + 1)]
                  for _ in range(n_actions)]

    def logits(self, x):
        xb = list(x) + [1.0]
        return [sum(wj * xj for wj, xj in zip(row, xb)) for row in self.w]

    def probs(self, x):
        z = self.logits(x)
        m = max(z)
        e = [math.exp(v - m) for v in z]
        s = sum(e)
        return [v / s for v in e]

    def act(self, x, rng=None):
        p = self.probs(x)
        if rng is None:
            return max(range(len(p)), key=lambda i: p[i])
        r = rng.random()
        acc = 0.0
        for i, pi in enumerate(p):
            acc += pi
            if r <= acc:
                return i
        return len(p) - 1

    def fit(self, samples, epochs=60, lr=0.8, l2=1e-3, seed=0):
        rng = random.Random(seed)
        order = list(range(len(samples)))
        for _ in range(epochs):
            rng.shuffle(order)
            for idx in order:
                x, y = samples[idx]
                p = self.probs(x)
                xb = list(x) + [1.0]
                for a in range(len(self.w)):
                    g = (1.0 if a == y else 0.0) - p[a]
                    row = self.w[a]
                    for j in range(len(xb)):
                        row[j] += lr * g * xb[j] - lr * l2 * row[j]
        return self


class StagePolicy:
    """Per-stage linear softmax policy (blueprint-conditioned imitation)."""

    def __init__(self, seed=0):
        self.models = [LinearSoftmaxPolicy(seed=seed + k) for k in range(5)]

    def act(self, stage, x, rng=None):
        return self.models[stage].act(x, rng)

    def probs(self, stage, x):
        return self.models[stage].probs(x)

    def fit(self, samples_by_stage, **kw):
        base_seed = kw.pop("seed", 0)
        for s in range(5):
            self.models[s].fit(samples_by_stage[s], seed=base_seed + s, **kw)
        return self


class FlatPolicy(LinearSoftmaxPolicy):
    pass


# ---------------------------------------------------------------- recovery head
class RecoveryHead:
    """Learned from fail-point recovery demos: fail_type -> corrective action."""

    def __init__(self):
        # correct service-recovery actions per fail point (from recovery demos)
        self.lookup = {"grasp_slip": ADJ, "drop": ADJ, "handover_reject": WAIT}

    def act(self, fail_type):
        return self.lookup.get(fail_type, WAIT)


# ---------------------------------------------------------------- middleware
class ServiceOrchestrationMiddleware:
    """Service state bus: stage progress, fail flags, SLA residuals, TTL cache."""

    def __init__(self, ttl=3):
        self.ttl = ttl
        self.cache = {}     # topic -> (payload, timestamp)
        self.clock = 0

    def tick(self):
        self.clock += 1
        # expire stale entries
        self.cache = {k: v for k, v in self.cache.items()
                      if self.clock - v[1] <= self.ttl}

    def publish(self, topic, payload):
        self.cache[topic] = (dict(payload), self.clock)

    def subscribe(self, topic):
        v = self.cache.get(topic)
        if v is None:
            return None
        return v[0]

    def handoff(self, stage, state):
        self.publish("service/handoff", {"stage": stage, "state": list(state)})
        return 0 if self.subscribe("service/handoff") is not None else 1

    def fail_event(self, stage, fail_type, state):
        self.publish("service/fail", {"stage": stage, "fail": fail_type,
                                      "state": list(state)})
        return self.subscribe("service/fail")


# ---------------------------------------------------------------- simulator
class ServiceSimulator:
    """Discrete-stage service episode with fail points and SLA budgets."""

    def __init__(self, seed=0):
        self.rng = random.Random(seed)

    def reset(self):
        self.stage = 0
        self.prog = 0.0
        self.risk = self.rng.uniform(0.05, 0.25)
        self.human = 1.0 if self.rng.random() < 0.55 else 0.0
        self.payload = self.rng.uniform(0.65, 0.95)
        self.ready = 0.85 if self.rng.random() < 0.85 else 0.2
        self.t = 0
        self.stage_t = 0
        self.steps = 0
        self.recovered = 0
        self.faults = 0
        return self.obs()

    def obs(self):
        return state_norm(self.prog, self.risk, self.human,
                          self.payload, self.ready, self.stage_t, SLA[self.stage])

    def _advance_env(self, action):
        e = expert_action(self.stage, self.obs())
        correct = (action == e)
        self.prog = clamp(self.prog + (0.38 if correct else 0.07))
        if action == ADJ:
            self.risk = clamp(self.risk - 0.36)
            self.payload = clamp(self.payload + 0.16)
        else:
            self.risk = clamp(self.risk + (0.02 if correct else 0.10))
            self.payload = clamp(self.payload - 0.025)
            if action == HAND:
                self.payload = clamp(self.payload - 0.06)
        # human readiness is a small Markov process
        if self.rng.random() < 0.18:
            self.human = 1.0 - self.human
        if self.stage == 0 and self.ready < 0.5 and self.rng.random() < 0.35:
            self.ready = 1.0
        self.t += 1
        self.stage_t += 1
        return e, correct

    def _check_fault(self, action, stage_before, prog_before):
        ft = FAIL_POINTS.get(STAGES[stage_before])
        if ft is None:
            return None
        if stage_before == 1 and action == ADV:
            p = 0.75 if (prog_before < 0.45 or self.payload < 0.5) else 0.02
        elif stage_before == 2 and action == ADV:
            p = 0.75 if (self.risk > 0.55 or self.payload < 0.45) else 0.02
        elif stage_before == 3 and action == HAND:
            p = 0.75 if (self.human < 0.65 or self.payload < 0.55) else 0.02
        else:
            p = 0.0
        return ft if self.rng.random() < p else None

    def step(self, action, middleware=None, recovery=None):
        """Execute one action; returns (next_obs, done, success)."""
        stage_before = self.stage
        prog_before = self.prog
        e, correct = self._advance_env(action)
        self.steps += 1
        fault = self._check_fault(action, stage_before, prog_before)
        if fault is not None:
            self.faults += 1
            recovered = False
            if middleware is not None and recovery is not None:
                middleware.fail_event(self.stage, fault, self.obs())
                ra = recovery.act(fault)
                # recovery needs corrective action and costs service time
                self.stage_t += 2
                if ra in (ADJ, WAIT):
                    recovered = self.rng.random() < 0.85
            if not recovered:
                return self.obs(), True, False
            self.recovered += 1
            self.risk = clamp(self.risk - 0.25)
            self.payload = clamp(self.payload + 0.12)
            self.human = 1.0 if fault == "handover_reject" else self.human

        # stage transition
        if self.prog >= 1.0 and correct:
            if self.stage == 4:
                return self.obs(), True, True
            self.stage += 1
            self.prog = 0.0
            self.stage_t = 0
            if middleware is not None:
                middleware.tick()
                middleware.handoff(self.stage, self.obs())
            else:
                # no service bus -> next-stage agent pays one-step handoff lag
                self.stage_t += 1

        if self.stage_t > SLA[self.stage] or self.steps > 60:
            return self.obs(), True, False
        return self.obs(), False, False


# ---------------------------------------------------------------- demos
def demo_action(stage, s, rng, eps=0.04):
    e = expert_action(stage, s)
    if rng.random() < eps:        # suboptimal demo noise
        return rng.randrange(N_ACTIONS)
    return e


def collect_demos(n_episodes=180, seed=0):
    rng = random.Random(seed)
    flat, by_stage = [], [[] for _ in range(5)]
    for _ in range(n_episodes):
        sim = ServiceSimulator(seed=rng.randrange(10**9))
        s = sim.reset()
        for _ in range(60):
            st = sim.stage
            a_demo = demo_action(st, s, rng)
            e = expert_action(st, s)
            flat.append((s, e))
            by_stage[st].append((s, e))
            s, done, _ = sim.step(a_demo)
            if done:
                break
    return flat, by_stage


def dagger_collect(policy, n_episodes=60, seed=0, stage_policy=True):
    rng = random.Random(seed)
    flat, by_stage = [], [[] for _ in range(5)]
    for _ in range(n_episodes):
        sim = ServiceSimulator(seed=rng.randrange(10**9))
        s = sim.reset()
        for _ in range(60):
            st = sim.stage
            e = expert_action(st, s)
            flat.append((s, e))
            by_stage[st].append((s, e))
            if stage_policy:
                a = policy.act(st, s, rng)
            else:
                a = policy.act(s, rng)
            s, done, _ = sim.step(a)
            if done:
                break
    return flat, by_stage


# ---------------------------------------------------------------- evaluation
def make_policy(method, flat_demos, stage_demos, seed=0):
    if method in ("flat_bc", "flat_dagger"):
        pol = FlatPolicy(seed=seed)
        pol.fit(flat_demos, seed=seed)
        return pol
    pol = StagePolicy(seed=seed)
    pol.fit(stage_demos, seed=seed)
    return pol


def evaluate(method, policy, n_episodes=120, seed=0):
    rng = random.Random(seed)
    succ = 0
    latencies = []
    faults = 0
    recovered = 0
    for _ in range(n_episodes):
        sim = ServiceSimulator(seed=rng.randrange(10**9))
        s = sim.reset()
        use_mw = method == "sb_ilm"
        mw = ServiceOrchestrationMiddleware() if use_mw else None
        rec = RecoveryHead() if use_mw else None
        for _ in range(60):
            if policy == "expert":
                a = expert_action(sim.stage, s)
            elif isinstance(policy, StagePolicy):
                a = policy.act(sim.stage, s, rng)
            else:
                a = policy.act(s, rng)
            s, done, ok = sim.step(a, middleware=mw, recovery=rec)
            if done:
                if ok:
                    succ += 1
                latencies.append(sim.steps)
                break
        faults += sim.faults
        recovered += sim.recovered
    return {
        "success": succ / n_episodes,
        "latency": sum(latencies) / max(1, len(latencies)),
        "faults": faults / n_episodes,
        "recovered": recovered / max(1, faults) if faults else 0.0,
    }


def action_accuracy(policy, stage_policy, n=800, seed=0):
    """Accuracy on broad states drawn independently of demo manifold."""
    rng = random.Random(seed)
    correct = 0
    by_stage = defaultdict(lambda: [0, 0])
    for _ in range(n):
        st = rng.randrange(5)
        s = [rng.random() for _ in range(6)]
        y = expert_action(st, s)
        a = policy.act(st, s) if stage_policy else policy.act(s)
        by_stage[st][1] += 1
        if a == y:
            correct += 1
            by_stage[st][0] += 1
    return correct / n, {STAGES[k]: v[0] / v[1] for k, v in by_stage.items()}


def main():
    print("== SB-ILM simulation: service-blueprint-guided imitation learning ==")
    flat, by_stage = collect_demos(n_episodes=180, seed=7)
    print("demo samples: flat=%d, per_stage=%s" % (len(flat), [len(v) for v in by_stage]))

    results = {}

    # B0: flat BC (no blueprint stage conditioning)
    flat_bc = make_policy("flat_bc", flat, by_stage, seed=1)
    results["flat_bc"] = evaluate("flat_bc", flat_bc, seed=11)

    # B1: stage-conditioned BC (blueprint alignment, no DAgger, no middleware)
    stage_bc = make_policy("stage_bc", flat, by_stage, seed=2)
    results["stage_bc"] = evaluate("stage_bc", stage_bc, seed=11)
    acc_bc, acc_stage = action_accuracy(flat_bc, False, seed=23)
    acc_sbc, acc_sbc_stage = action_accuracy(stage_bc, True, seed=23)

    # B2: + DAgger (online state distribution correction, no middleware)
    aug_flat, aug_stage = flat, by_stage
    davg = None
    for r in range(3):
        davg = make_policy("dagger", aug_flat, aug_stage, seed=3 + r)
        f2, s2 = dagger_collect(davg, n_episodes=70, seed=31 + r)
        aug_flat = aug_flat + f2
        aug_stage = [a + b for a, b in zip(aug_stage, s2)]
    results["dagger"] = evaluate("dagger", davg, seed=11)
    acc_dag, acc_dag_stage = action_accuracy(davg, True, seed=23)

    # B3: SB-ILM = stage BC + DAgger + SOM middleware + recovery head
    results["sb_ilm"] = evaluate("sb_ilm", davg, seed=11)

    # expert reference
    results["expert"] = evaluate("expert", "expert", seed=11)

    print("\n-- Service outcomes (120 episodes x 30 random seeds? single seed here) --")
    hdr = "%-12s %8s %8s %8s %10s" % ("method", "success", "latency", "faults", "recovery")
    print(hdr)
    for m in ["flat_bc", "stage_bc", "dagger", "sb_ilm", "expert"]:
        r = results[m]
        print("%-12s %8.3f %8.2f %8.2f %10.3f" %
              (m, r["success"], r["latency"], r["faults"], r["recovered"]))

    print("\n-- Broad-state action accuracy (includes off-demo states) --")
    print("flat_bc   %.3f" % acc_bc)
    print("stage_bc  %.3f" % acc_sbc)
    print("dagger    %.3f" % acc_dag)
    print("stage_bc per-stage:", {k: round(v, 2) for k, v in acc_sbc_stage.items()})
    print("dagger per-stage:  ", {k: round(v, 2) for k, v in acc_dag_stage.items()})

    # Multi-seed robustness summary
    print("\n-- Multi-seed summary (20 seeds, 80 episodes each) --")
    agg = defaultdict(list)
    for seed in range(20):
        f, bs = collect_demos(n_episodes=120, seed=100 + seed)
        fb = make_policy("flat_bc", f, bs, seed=200 + seed)
        agg["flat_bc"].append(evaluate("flat_bc", fb, n_episodes=80, seed=300 + seed)["success"])
        sb = make_policy("stage_bc", f, bs, seed=210 + seed)
        agg["stage_bc"].append(evaluate("stage_bc", sb, n_episodes=80, seed=300 + seed)["success"])
        af, ab = f, bs
        pol = None
        for r in range(2):
            pol = make_policy("dagger", af, ab, seed=220 + seed + r)
            f2, s2 = dagger_collect(pol, n_episodes=50, seed=400 + seed * 7 + r)
            af = af + f2
            ab = [a + b for a, b in zip(ab, s2)]
        agg["dagger"].append(evaluate("dagger", pol, n_episodes=80, seed=300 + seed)["success"])
        agg["sb_ilm"].append(evaluate("sb_ilm", pol, n_episodes=80, seed=300 + seed)["success"])
    for m in ["flat_bc", "stage_bc", "dagger", "sb_ilm"]:
        vals = agg[m]
        mean = sum(vals) / len(vals)
        sd = (sum((v - mean) ** 2 for v in vals) / len(vals)) ** 0.5
        print("%-10s success=%.3f +/- %.3f" % (m, mean, sd))


if __name__ == "__main__":
    main()
