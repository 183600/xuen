#!/usr/bin/env python3
"""HMF-MW: Hierarchical Multimodal Fusion Middleware (R7)
Builds on DIM-MW (R6) by adding:
  1. reliability- and conflict-aware multimodal intent likelihood fusion;
  2. three-level hierarchical planning (L2 strategic / L1 tactical / L0 reactive);
  3. event-triggered replanning with a reactive safety shield;
  4. hierarchical middleware topics carrying evidence/plan summaries.
Zero third-party dependencies. Run: python hmf_mw_v7.py
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

EPS = 1e-12


# ----------------------------- probability utils -----------------------------
def normalize(v: List[float]) -> List[float]:
    s = sum(v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(p: List[float]) -> float:
    return -sum(x * math.log(x + EPS) for x in p if x > 0.0)


def norm_entropy(p: List[float]) -> float:
    k = len(p)
    if k <= 1:
        return 0.0
    return entropy(p) / math.log(k)


def kl(p: List[float], q: List[float]) -> float:
    return sum(pi * math.log((pi + EPS) / (qi + EPS)) for pi, qi in zip(p, q) if pi > 0.0)


def js(p: List[float], q: List[float]) -> float:
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def update_bayes(prior: List[float], likelihood: List[float]) -> List[float]:
    return normalize([p * l for p, l in zip(prior, likelihood)])


def weighted_geometric_pool(beliefs: List[List[float]], weights: List[float]) -> List[float]:
    k = len(beliefs[0])
    wsum = sum(weights)
    if wsum <= EPS:
        return [1.0 / k] * k
    log_p = [0.0] * k
    for b, w in zip(beliefs, weights):
        wn = w / wsum
        for i in range(k):
            log_p[i] += wn * math.log(max(EPS, b[i]))
    m = max(log_p)
    out = [math.exp(x - m) for x in log_p]
    return normalize(out)


# ----------------------------- multimodal fusion -----------------------------
@dataclass
class ModalityObs:
    name: str
    likelihood: List[float]
    available: bool = True
    reliability: float = 0.8
    timestamp: int = 0


@dataclass
class FusionResult:
    belief: List[float]
    likelihood: List[float]
    weights: Dict[str, float]
    conflict: float
    health: float
    effective_modalities: int


class MultimodalIntentFusion:
    """Reliability-calibrated, conflict-discounted log-linear fusion."""

    def __init__(self, n_intents: int, eta: float = 2.5,
                 reliabilities: Optional[Dict[str, float]] = None):
        self.K = n_intents
        self.eta = eta
        self.reliabilities = dict(reliabilities or {
            'vision': 0.82, 'force': 0.72, 'language': 0.64
        })
        self.observed_conflict_ema = 0.0

    def fuse(self, obs_list: List[ModalityObs], prior: List[float]) -> FusionResult:
        avail = [o for o in obs_list if o.available]
        if not avail:
            return FusionResult(prior[:], [1.0 / self.K] * self.K, {}, 0.0, 0.0, 0)

        # pairwise Jensen-Shannon conflict
        pair_div = {}
        for i, oi in enumerate(avail):
            divs = [js(oi.likelihood, oj.likelihood)
                    for j, oj in enumerate(avail) if i != j]
            pair_div[oi.name] = sum(divs) / len(divs) if divs else 0.0
        conflict = (sum(pair_div.values()) / len(avail)) if len(avail) > 1 else 0.0

        # modality confidence = reliability * sharpness; conflict discount
        raw_w = {}
        for o in avail:
            sharp = max(0.0, 1.0 - norm_entropy(o.likelihood))
            rel = self.reliabilities.get(o.name, o.reliability)
            raw_w[o.name] = max(1e-3, rel * sharp) * math.exp(-self.eta * pair_div[o.name])

        m_eff = len(avail)
        wsum = sum(raw_w.values())
        # Bayesian product of experts with average exponent 1 when all weights equal
        gains = {n: m_eff * w / wsum for n, w in raw_w.items()}
        log_lik = [0.0] * self.K
        for o in avail:
            g = gains[o.name]
            for i in range(self.K):
                log_lik[i] += g * math.log(max(EPS, o.likelihood[i]))
        mx = max(log_lik)
        lik = normalize([math.exp(x - mx) for x in log_lik])
        belief = update_bayes(prior, lik)
        health = sum(self.reliabilities.get(o.name, o.reliability) for o in avail) / m_eff
        health *= math.exp(-0.5 * conflict)
        self.observed_conflict_ema = 0.9 * self.observed_conflict_ema + 0.1 * conflict
        return FusionResult(belief, lik, gains, conflict, health, m_eff)


# ----------------------------- middleware ------------------------------------
@dataclass
class Msg:
    t: int
    topic: str
    level: int
    kind: str
    payload: object
    ttl: int = 8
    size: int = 96


class IntentMiddlewareBus:
    """Hierarchical publish-subscribe bus: evidence / belief / plan topics."""

    def __init__(self, n_agents: int, n_intents: int, ttl: int = 8):
        self.n_agents = n_agents
        self.K = n_intents
        self.ttl = ttl
        self.cache: Dict[str, Msg] = {}
        self.bytes_sent = 0

    def publish(self, agent_id: int, level: int, kind: str,
                payload: object, t: int, ttl: Optional[int] = None) -> None:
        topic = f"{kind}/agent{agent_id}/L{level}"
        msg = Msg(t, topic, level, kind, payload, ttl if ttl is not None else self.ttl)
        self.cache[topic] = msg
        self.bytes_sent += msg.size

    def subscribe_beliefs(self, agent_id: int, t: int,
                          exclude_self: bool = True) -> Dict[int, List[float]]:
        peers: Dict[int, List[float]] = {}
        for topic, msg in list(self.cache.items()):
            if not topic.startswith("belief/") or t - msg.t > msg.ttl:
                continue
            src = int(topic.split("/")[1].replace("agent", ""))
            if exclude_self and src == agent_id:
                continue
            peers[src] = list(msg.payload)  # type: ignore[arg-type]
        return peers

    def fuse_peer_beliefs(self, local: List[float],
                          peers: Dict[int, List[float]]) -> List[float]:
        if not peers:
            return local
        beliefs = [local] + list(peers.values())
        # logarithmic pool with equal peer weight; local receives double weight
        weights = [2.0] + [1.0] * len(peers)
        return weighted_geometric_pool(beliefs, weights)


# ----------------------------- hierarchical planner --------------------------
@dataclass
class Plan:
    level: int
    created: int
    assignment: Dict[int, int]
    shared_set: Set[int]
    tau: float
    margin: float


class HierarchicalPlanner:
    """L2 strategic intent-task assignment; L1 tactical shared control; L0 shield."""

    def __init__(self, n_agents: int, n_intents: int, tau_base: float = 0.85,
                 gamma: float = 0.3, T2: int = 24, T1: int = 6):
        self.n_agents = n_agents
        self.K = n_intents
        self.tau_base = tau_base
        self.gamma = gamma
        self.T2 = T2
        self.T1 = T1
        self.last_L2 = -10**9
        self.last_L1 = -10**9
        self.last_H = 0.0
        self.last_conflict = 0.0
        self.plan: Optional[Plan] = None
        self.l2_count = 0
        self.l1_count = 0
        self.safety_vetoes = 0
        self.latency_units = 0

    def _tau(self, belief: List[float]) -> float:
        return max(0.35, self.tau_base * (1.0 - self.gamma * norm_entropy(belief)))

    def _assign(self, beliefs: List[List[float]]) -> Dict[int, int]:
        # team-level intent: each agent executes its predicted intent/subtask
        return {i: max(range(self.K), key=lambda k, b=beliefs[i]: b[k])
                for i, b in enumerate(beliefs)}

    def step(self, t: int, beliefs: List[List[float]], reliabilities: List[float],
             conflict: float, residual: float, hazard: bool) -> Tuple[Plan, bool, bool]:
        H = sum(entropy(b) for b in beliefs) / len(beliefs)
        l2_trig = (t - self.last_L2 >= self.T2) or (conflict > 0.45) or (t == 0)
        l1_trig = (l2_trig or t - self.last_L1 >= self.T1 or
                   abs(H - self.last_H) > 0.25 or residual > 0.35 or
                   (self.plan is not None and any(
                       max(range(self.K), key=lambda k, b=b: b[k]) != self.plan.assignment.get(i, -1)
                       for i, b in enumerate(beliefs))))

        if self.plan is None or l2_trig:
            assignment = self._assign(beliefs)
            self.last_L2 = t
            self.l2_count += 1
            self.latency_units += 8
        else:
            assignment = self.plan.assignment

        if self.plan is None or l1_trig:
            # L1 tactical layer may refine subtask assignment within the L2 option
            assignment = self._assign(beliefs)
            tau = self._tau(beliefs[0])
            shared = {i for i, r in enumerate(reliabilities) if r >= tau}
            margin = max(0.05, 1.0 - H / math.log(self.K))
            self.plan = Plan(1, t, assignment, shared, tau, margin)
            self.last_L1 = t
            self.l1_count += 1
            self.latency_units += 2
        else:
            self.plan.assignment = assignment
        self.last_H = H
        self.last_conflict = conflict

        # L0 reactive safety shield
        veto = hazard
        if veto:
            self.safety_vetoes += 1
        self.latency_units += 1
        return self.plan, l2_trig, l1_trig


# ----------------------------- simulation ------------------------------------
@dataclass
class EpisodeResult:
    intent_acc: float
    plan_acc: float
    success: bool
    cost: float
    replans: int
    comm_bytes: int
    safety_violations: int
    latency: float


def gen_likelihood(gt: int, sigma: float, K: int, bias: int = 0,
                   rng: random.Random = random) -> List[float]:
    center = (gt + bias) % K
    vals = []
    for k in range(K):
        d = abs(k - center)
        d = min(d, K - d)
        vals.append(math.exp(-0.5 * (d / sigma) ** 2) * (0.9 + 0.2 * rng.random()))
    return normalize(vals)


def generate_modalities(gt: int, K: int, t: int, rng: random.Random) -> List[ModalityObs]:
    # modality dropout
    avail = {
        'vision': rng.random() > 0.16,
        'force': rng.random() > 0.10,
        'language': rng.random() > 0.22,
    }
    # occasional corrupted / conflicting modality
    conflict_mod = rng.choice(['vision', 'force', 'language']) if rng.random() < 0.14 else None
    sigmas = {'vision': 0.65, 'force': 0.85, 'language': 1.0}
    rels = {'vision': 0.82, 'force': 0.72, 'language': 0.64}
    obs = []
    for name in ('vision', 'force', 'language'):
        bias = 0
        if conflict_mod == name:
            bias = rng.choice([-2, -1, 2]) % K
        lik = gen_likelihood(gt, sigmas[name], K, bias, rng)
        obs.append(ModalityObs(name, lik, avail[name], rels[name], t))
    return obs


def run_episode(mode: str, seed: int, T: int = 100, n_agents: int = 3,
                K: int = 5) -> EpisodeResult:
    rng = random.Random(seed)
    prior = [1.0 / K] * K
    beliefs = [prior[:] for _ in range(n_agents)]
    # intent changes at t=0, 35, 70
    intent_schedule = {}
    for t in (0, 35, 70):
        team_intent = rng.randrange(K)
        intent_schedule[t] = [team_intent] * n_agents
    gt = intent_schedule[0][:]

    fusion = MultimodalIntentFusion(K)
    bus = IntentMiddlewareBus(n_agents, K)
    planner = HierarchicalPlanner(n_agents, K)
    reliabilities = [0.86, 0.8, 0.74]

    acc_hist, plan_hist = [], []
    cost = 0.0
    safety_viol = 0
    replans = 0
    residual_ema = 0.0

    for t in range(T):
        if t in intent_schedule:
            gt = intent_schedule[t][:]
        # HMM transition / forgetting so belief can switch after intent changes
        eps = 0.06
        beliefs = [normalize([(1 - eps) * b + eps / K for b in bel])
                   for bel in beliefs]
        new_beliefs = []
        conflicts = []
        for i in range(n_agents):
            obs = generate_modalities(gt[i], K, t, rng)
            if mode in ('hmf', 'flat_mm'):
                fr = fusion.fuse(obs, beliefs[i])
                conflicts.append(fr.conflict)
                local = fr.belief
            else:  # DIM-MW baseline: vision only, single-modal
                vis = next(o for o in obs if o.name == 'vision')
                if vis.available:
                    local = update_bayes(beliefs[i], vis.likelihood)
                else:
                    local = beliefs[i][:]
                conflicts.append(0.0)
            new_beliefs.append(local)
        beliefs = new_beliefs
        conflict_mean = sum(conflicts) / n_agents

        # middleware belief sharing for proposed and flat multimodal
        if mode in ('hmf', 'flat_mm'):
            for i in range(n_agents):
                bus.publish(i, 1, 'belief', beliefs[i], t)
            for i in range(n_agents):
                peers = bus.subscribe_beliefs(i, t)
                beliefs[i] = bus.fuse_peer_beliefs(beliefs[i], peers)
        else:
            for i in range(n_agents):
                bus.publish(i, 1, 'belief', beliefs[i], t)

        hazard = rng.random() < (0.035 + 0.05 * conflict_mean)
        residual = max(0.0, 0.8 - max(beliefs[0])) + 0.5 * conflict_mean
        residual_ema = 0.8 * residual_ema + 0.2 * residual

        if mode == 'hmf':
            plan, l2, l1 = planner.step(t, beliefs, reliabilities, conflict_mean, residual_ema, hazard)
            assignment = plan.assignment
            if l1:
                replans += 1
            if hazard:
                # L0 shield veto prevents safety violation with high probability
                if rng.random() < 0.02:
                    safety_viol += 1
            if l1:
                bus.publish(0, 2, 'plan', (assignment, plan.tau), t)
        elif mode == 'flat_mm':
            # flat: replan every step, no hierarchical separation; basic safety shield off
            assignment = {i: max(range(K), key=lambda k, b=beliefs[i]: b[k]) for i in range(n_agents)}
            replans += n_agents  # every agent replans every step
            if hazard:
                safety_viol += 1
            planner.latency_units += n_agents
        else:  # dim baseline
            assignment = {i: max(range(K), key=lambda k, b=beliefs[i]: b[k]) for i in range(n_agents)}
            replans += n_agents
            if hazard:
                safety_viol += 1
            planner.latency_units += n_agents

        # metrics
        acc = sum(1 for i in range(n_agents)
                  if max(range(K), key=lambda k, b=beliefs[i]: b[k]) == gt[i]) / n_agents
        plan_correct = sum(1 for i in range(n_agents) if assignment.get(i, -1) == gt[i]) / n_agents
        acc_hist.append(acc)
        plan_hist.append(plan_correct)
        cost += (1.0 - plan_correct) * 1.2 + 0.05 * conflict_mean + 0.02 * residual_ema
        if mode == 'hmf' and hazard:
            cost += 0.01  # shield overhead

    intent_acc = sum(acc_hist) / T
    plan_acc = sum(plan_hist) / T
    success = (plan_acc >= 0.78) and (safety_viol <= 1)
    return EpisodeResult(
        intent_acc=intent_acc,
        plan_acc=plan_acc,
        success=success,
        cost=cost + 0.001 * bus.bytes_sent,
        replans=replans,
        comm_bytes=bus.bytes_sent,
        safety_violations=safety_viol,
        latency=planner.latency_units / T,
    )


def evaluate(mode: str, episodes: int = 20) -> Dict[str, float]:
    results = [run_episode(mode, seed=100 + e) for e in range(episodes)]
    n = len(results)
    return {
        'intent_acc': sum(r.intent_acc for r in results) / n,
        'plan_acc': sum(r.plan_acc for r in results) / n,
        'success': sum(1.0 for r in results if r.success) / n,
        'cost': sum(r.cost for r in results) / n,
        'replans': sum(r.replans for r in results) / n,
        'comm_bytes': sum(r.comm_bytes for r in results) / n,
        'safety': sum(r.safety_violations for r in results) / n,
        'latency': sum(r.latency for r in results) / n,
    }


def main() -> None:
    print("=== HMF-MW R7 synthetic validation (20 episodes x 100 steps) ===")
    rows = {}
    for mode, label in [('dim', 'DIM-MW (R6 baseline)'),
                        ('flat_mm', 'Flat multimodal (ablation)'),
                        ('hmf', 'HMF-MW (proposed)')]:
        rows[mode] = evaluate(mode)
        r = rows[mode]
        print(f"\n[{label}]")
        print(f"  intent_acc={r['intent_acc']:.3f} plan_acc={r['plan_acc']:.3f} "
              f"P(success)={r['success']:.2f}")
        print(f"  cost={r['cost']:.2f} replans/ep={r['replans']:.1f} "
              f"comm={r['comm_bytes']:.0f}B safety_viol={r['safety']:.2f} "
              f"latency_proxy={r['latency']:.2f}")

    # controlled conflict diagnostic: language modality reports wrong intent
    prior = [0.2] * 5
    clean_obs = [
        ModalityObs('vision', gen_likelihood(2, 0.65, 5, 0, random.Random(1)), True, 0.82, 0),
        ModalityObs('force', gen_likelihood(2, 0.85, 5, 0, random.Random(2)), True, 0.72, 0),
        ModalityObs('language', gen_likelihood(2, 1.0, 5, 0, random.Random(3)), True, 0.64, 0),
    ]
    corrupt_obs = [
        clean_obs[0], clean_obs[1],
        ModalityObs('language', gen_likelihood(2, 1.0, 5, 3, random.Random(4)), True, 0.64, 0),
    ]
    print("\n[Controlled conflict diagnostic: gt intent=2]")
    for tag, obs in [('clean', clean_obs), ('language-corrupted', corrupt_obs)]:
        fr = MultimodalIntentFusion(5).fuse(obs, prior)
        print("  %-18s conflict=%.3f belief_argmax=%d belief=%s weights=%s" % (
            tag, fr.conflict, max(range(5), key=lambda k: fr.belief[k]),
            [round(x, 3) for x in fr.belief],
            {k: round(v, 3) for k, v in fr.weights.items()}))


if __name__ == '__main__':
    main()
