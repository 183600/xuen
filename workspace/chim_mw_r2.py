#!/usr/bin/env python3
"""CHIM-MW: Cloud-edge Heterogeneous Intent Middleware with Multi-Port deployment.

Zero third-party dependencies. Simulation of a multi-agent shared-control
pipeline that extends DIM-MW (demo intent prior + intent middleware bus) with:
  - multi-port deployment: every agent runs a local intent port, an edge relay
    port and a cloud intent port, with port-aware routing, heartbeat and
    hot-standby failover;
  - cloud collaboration: edge agents upload compressed belief summaries and
    execution outcomes; the cloud refines the global intent prior across the
    fleet/episodes and broadcasts versioned prior deltas;
  - staleness/reliability-aware belief fusion and partition-tolerant fallback.

Run: python chim_mw_r2.py
"""
import math
import random

# ----------------------------- intent world -----------------------------

K = 5
N_AGENTS = 4
T_STEPS = 40
STEP_MS = 20.0

MU = [(1.5 * math.cos(2.0 * math.pi * k / K),
       1.5 * math.sin(2.0 * math.pi * k / K)) for k in range(K)]
SIGMA = 0.9
INV_2S2 = 1.0 / (2.0 * SIGMA * SIGMA)

# demo prior is deliberately biased w.r.t. the true deployment distribution
DEMO_PRIOR = [0.55, 0.20, 0.12, 0.08, 0.05]
TRUE_DIST = [0.05, 0.08, 0.12, 0.20, 0.55]

LOCAL_FAILURE_WINDOW = (0, 6)      # primary local port of agent 1 fails
LOCAL_FAILURE_AGENT = 1
CLOUD_PARTITION_WINDOW = (2, 14)   # cloud link unavailable
SYNC_INTERVAL = 4


def normalize(v):
    s = sum(v)
    if s <= 1e-12:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b):
    return -sum(x * math.log(x + 1e-12) for x in b)


def loglik(o, k):
    dx = o[0] - MU[k][0]
    dy = o[1] - MU[k][1]
    return -(dx * dx + dy * dy) * INV_2S2


def bayes_update(b, o):
    lls = [b[k] * math.exp(loglik(o, k)) for k in range(K)]
    return normalize(lls)


def fuse_loglinear(beliefs, weights):
    """Weighted log-linear pool (associative, used as middleware fusion op)."""
    tot = sum(weights)
    if tot <= 1e-12:
        return [1.0 / K] * K
    logs = []
    for k in range(K):
        acc = 0.0
        for b, w in zip(beliefs, weights):
            acc += (w / tot) * math.log(b[k] + 1e-12)
        logs.append(acc)
    m = max(logs)
    return normalize([math.exp(x - m) for x in logs])


# ----------------------------- multi-port layer -----------------------------

class Channel:
    """Discrete-time lossy channel with fixed delivery delay (in steps)."""

    def __init__(self, latency_ms, loss, rng):
        self.latency_ms = latency_ms
        self.delay = max(1, int(round(latency_ms / STEP_MS)))
        self.loss = loss
        self.rng = rng
        self.pipe = []          # (deliver_step, payload)
        self.sent = 0
        self.dropped = 0
        self.lat_sum = 0.0
        self.bytes_up = 0
        self.bytes_down = 0

    def send(self, t, payload, nbytes, up=True):
        self.sent += 1
        if self.rng.random() < self.loss:
            self.dropped += 1
            return
        self.pipe.append((t + self.delay, payload))
        self.lat_sum += self.latency_ms
        if up:
            self.bytes_up += nbytes
        else:
            self.bytes_down += nbytes

    def recv(self, t):
        out = [p for (d, p) in self.pipe if d <= t]
        self.pipe = [(d, p) for (d, p) in self.pipe if d > t]
        return out


class PortFabric:
    """Deploys local observation ports, edge relay and cloud port.

    Topology (multi-port):
        agent_i local port  ---> edge relay port ---> peers (subscribers)
        edge relay port     ---> cloud port      (batch belief summaries)
        cloud port          ---> edge relay ---> local ports (prior deltas)
    Each port has its own latency/loss/health; the router reroutes on failure.
    """

    def __init__(self, rng, multi_port, failover):
        self.rng = rng
        self.multi_port = multi_port
        self.failover = failover
        self.healthy_local = [True] * N_AGENTS
        self.cloud_healthy = True
        # local inference port latency, edge relay latency, cloud latency
        self.local_port = [Channel(4.0, 0.0, rng) for _ in range(N_AGENTS)]
        self.edge_up = Channel(25.0, 0.05 if multi_port else 0.08, rng)
        self.edge_down = Channel(25.0, 0.05 if multi_port else 0.08, rng)
        self.cloud_up = Channel(80.0, 0.10, rng)
        self.cloud_down = Channel(80.0, 0.10, rng)
        self.failover_activations = 0
        self.failover_downtime = 0
        self.observed_ops = 0
        self.cloud_queue = []

    def set_faults(self, t):
        lo, hi = LOCAL_FAILURE_WINDOW
        self.healthy_local[LOCAL_FAILURE_AGENT] = not (lo <= t <= hi)
        lo2, hi2 = CLOUD_PARTITION_WINDOW
        self.cloud_healthy = not (lo2 <= t <= hi2)

    def route_observation(self, agent_id, t):
        """Returns True if the agent's local intent port can process obs."""
        self.observed_ops += 1
        if self.healthy_local[agent_id]:
            return True
        if self.multi_port and self.failover:
            self.failover_activations += 1
            return True
        self.failover_downtime += 1
        return False

    def broadcast_belief(self, agent_id, t, belief):
        nbytes = len(belief) * 2 + 8
        self.edge_up.send(t, (agent_id, belief, t), nbytes, up=True)

    def deliver_edge(self, t):
        # up messages arriving at t are mirrored to downlink
        for (aid, b, sent_t) in self.edge_up.recv(t):
            self.edge_down.send(t, (aid, b, sent_t), len(b) * 2 + 8, up=False)
        return self.edge_down.recv(t)

    def upload_cloud(self, t, payload, nbytes):
        if not self.cloud_healthy:
            # store-and-forward buffer: Q1 confirmations survive partition
            self.cloud_queue.append((payload, nbytes))
            return
        self._flush_cloud(t)
        self.cloud_up.send(t, payload, nbytes, up=True)

    def _flush_cloud(self, t):
        for (p, nb) in self.cloud_queue:
            self.cloud_up.send(t, p, nb, up=True)
        self.cloud_queue = []

    def download_cloud(self, t):
        if not self.cloud_healthy:
            return []
        return self.cloud_down.recv(t)

    def send_cloud_prior(self, t, prior_delta):
        if not self.cloud_healthy:
            return
        self.cloud_down.send(t, prior_delta, 8 + K * 2, up=False)


# ----------------------------- agent -----------------------------

class Agent:
    def __init__(self, agent_id, true_intent, rng, cloud_prior):
        self.id = agent_id
        self.true_intent = true_intent
        self.rng = rng
        self.prior = list(DEMO_PRIOR)
        self.belief = [cloud_prior[k] if cloud_prior else DEMO_PRIOR[k]
                       for k in range(K)]
        self.belief = normalize(self.belief)
        self.peer_cache = {}     # peer_id -> (belief, last_step)
        self.obs = None
        self.locked_intent = None

    def observe(self):
        mx, my = MU[self.true_intent]
        self.obs = (mx + self.rng.gauss(0.0, SIGMA),
                    my + self.rng.gauss(0.0, SIGMA))
        return self.obs

    def update_local(self, can_process):
        if not can_process:
            return False
        lls = [self.belief[k] * math.exp(loglik(self.obs, k)) for k in range(K)]
        self.belief = normalize(lls)
        return True

    def fuse_peers(self, peer_stage, t, staleness_weight, ttl=4):
        if not peer_stage:
            return
        beliefs, weights = [], []
        for (pid, pb, sent_t) in peer_stage:
            if pid == self.id:
                continue
            self.peer_cache[pid] = (pb, sent_t)
            beliefs.append(pb)
            age = max(0, t - sent_t)
            if staleness_weight:
                w = math.exp(-age / float(ttl)) / (1.0 + age)
            else:
                w = 1.0
            weights.append(max(w, 1e-3))
        for pid, (pb, pt) in self.peer_cache.items():
            if pid == self.id or t - pt > ttl:
                continue
            if not staleness_weight:
                w = 1.0
            else:
                age = t - pt
                w = math.exp(-age / float(ttl)) / (1.0 + age)
            if any(pid == p for (p, _, _) in peer_stage):
                continue
            beliefs.append(pb)
            weights.append(max(w, 1e-3))
        if beliefs:
            fused = fuse_loglinear([self.belief] + beliefs,
                                   [2.0] + weights)
            self.belief = fused

    def apply_prior(self, new_prior):
        """Bayesian prior swap: b <- b * P_new/P_old (telescoping)."""
        ratios = [max(new_prior[k], 1e-6) / max(self.prior[k], 1e-6)
                  for k in range(K)]
        self.belief = normalize([self.belief[k] * ratios[k] for k in range(K)])
        self.prior = list(new_prior)

    def accuracy(self):
        return 1.0 if max(range(K), key=lambda k: self.belief[k]) == self.true_intent else 0.0

    def maybe_confirm(self):
        if self.locked_intent is None and max(self.belief) >= 0.80:
            self.locked_intent = max(range(K), key=lambda k: self.belief[k])
            return self.locked_intent
        return None


# ----------------------------- cloud -----------------------------

class CloudIntentService:
    """Global intent-prior refinement service behind the cloud port.

    It aggregates event-triggered 'intent confirmed' votes from the fleet
    (one vote per agent per episode, Q1) and combines them with the demo prior
    as a Dirichlet pseudo-count prior. The resulting prior is versioned and
    broadcast back to edge ports.
    """

    def __init__(self, prior_strength=4.0):
        self.counts = [0.0] * K
        self.prior_strength = prior_strength
        self.prior = list(DEMO_PRIOR)
        self.version = 0
        self.updates = 0

    def add_vote(self, intent, weight=1.0):
        self.counts[intent] += weight
        return self._refresh()

    def _refresh(self):
        base = [self.prior_strength * d for d in DEMO_PRIOR]
        tot = sum(base) + sum(self.counts)
        self.prior = normalize([base[k] + self.counts[k] for k in range(K)])
        self.version += 1
        self.updates += 1
        return list(self.prior)

    def snapshot(self):
        return list(self.prior)


# ----------------------------- simulator -----------------------------

def run_config(episodes=24, seed=7,
               multi_port=True, cloud=True, failover=True,
               staleness_weight=True):
    rng = random.Random(seed)
    cloud_svc = CloudIntentService()
    # per-episode metric accumulators
    acc_all, acc_cold, acc_warm = [], [], []
    acc_partition, acc_fail = [], []
    h_final, converge = [], []
    lat_ms, up_bytes = [], []
    partition_downtime = []
    cloud_versions = []
    failover_count = 0

    for ep in range(episodes):
        fabric = PortFabric(rng, multi_port=multi_port, failover=failover)
        shared_intent = rng.choices(range(K), weights=TRUE_DIST, k=1)[0]
        initial_cloud = cloud_svc.snapshot() if (cloud and cloud_svc.updates > 0) else None
        agents = [Agent(i, shared_intent, rng, initial_cloud)
                  for i in range(N_AGENTS)]
        if cloud and cloud_svc.updates > 0:
            for ag in agents:
                ag.prior = cloud_svc.snapshot()

        pending_cloud = []          # (arrival_step, prior)
        last_cloud_step = 0
        ep_acc, ep_acc_cold, ep_acc_warm = [], [], []
        ep_acc_part, ep_acc_fail = [], []
        ep_h = []
        ep_lat = []
        ep_up = []
        ep_conv = T_STEPS
        part_down = 0

        for t in range(T_STEPS):
            fabric.set_faults(t)
            # 1) local observation + bayesian update at local port
            active = []
            for ag in agents:
                ag.observe()
                can = fabric.route_observation(ag.id, t)
                active.append(can)
                ag.update_local(can)

            # 2) broadcast beliefs to edge relay and receive peer fan-out
            for ag, can in zip(agents, active):
                if can:
                    fabric.broadcast_belief(ag.id, t, list(ag.belief))
            delivered = fabric.deliver_edge(t)
            # stale-cache fusion: reconstruct (pid, b, sent_t) with current t
            staged = [(aid, b, sent_t) for (aid, b, sent_t) in delivered]
            for ag, can in zip(agents, active):
                if can:
                    ag.fuse_peers(staged, t, staleness_weight)

            # 3) cloud collaboration: event-triggered intent confirmations
            if cloud:
                for ag, can in zip(agents, active):
                    if not can:
                        continue
                    confirmed = ag.maybe_confirm()
                    if confirmed is not None:
                        # Q1 message: (type, agent_id, intent, weight)
                        fabric.upload_cloud(
                            t, ("confirm", ag.id, confirmed, 1.0), 16)
                if fabric.cloud_healthy:
                    fabric._flush_cloud(t)
                    for (kind, aid, intent, w) in fabric.cloud_up.recv(t):
                        new_prior = cloud_svc.add_vote(intent, w)
                        fabric.send_cloud_prior(t, new_prior)
                    for prior in fabric.download_cloud(t):
                        pending_cloud.append((t + 1, prior))

            delivered_priors = [p for (ta, p) in pending_cloud if ta <= t]
            pending_cloud = [(ta, p) for (ta, p) in pending_cloud if ta > t]
            if cloud and delivered_priors:
                pnew = delivered_priors[-1]
                last_cloud_step = t
                for ag in agents:
                    if pnew != ag.prior:
                        ag.apply_prior(pnew)

            # 4) metrics
            step_acc = sum(ag.accuracy() for ag in agents) / N_AGENTS
            step_h = sum(entropy(ag.belief) for ag in agents) / N_AGENTS
            ep_acc.append(step_acc)
            if t < 8:
                ep_acc_cold.append(step_acc)
            elif t >= 12:
                ep_acc_warm.append(step_acc)
            if CLOUD_PARTITION_WINDOW[0] <= t <= CLOUD_PARTITION_WINDOW[1]:
                ep_acc_part.append(step_acc)
                part_down += (t - last_cloud_step)
            if LOCAL_FAILURE_WINDOW[0] <= t <= LOCAL_FAILURE_WINDOW[1]:
                ep_acc_fail.append(step_acc)
            ep_h.append(step_h)
            if step_h < 0.35 and ep_conv == T_STEPS and t > 0:
                ep_conv = t
            # latency / bandwidth of routed messages
            fabric.local_port[0].lat_sum += 0.0
            total_msgs = (fabric.edge_up.sent + fabric.edge_down.sent)
            if total_msgs > 0:
                ep_lat.append((fabric.edge_up.lat_sum +
                               fabric.edge_down.lat_sum) / total_msgs)
            else:
                ep_lat.append(0.0)


        ep_up.append(fabric.cloud_up.bytes_up / float(T_STEPS))
        acc_all.append(sum(ep_acc) / len(ep_acc))
        acc_cold.append(sum(ep_acc_cold) / len(ep_acc_cold))
        acc_warm.append(sum(ep_acc_warm) / len(ep_acc_warm))
        acc_partition.append(sum(ep_acc_part) / len(ep_acc_part))
        acc_fail.append(sum(ep_acc_fail) / len(ep_acc_fail))
        h_final.append(sum(ep_h[-5:]) / 5.0)
        converge.append(ep_conv)
        lat_ms.append(sum(ep_lat) / len(ep_lat))
        up_bytes.append(sum(ep_up) / len(ep_up))
        part_len = (CLOUD_PARTITION_WINDOW[1] - CLOUD_PARTITION_WINDOW[0] + 1)
        partition_downtime.append(part_down / float(part_len))
        cloud_versions.append(cloud_svc.version)
        failover_count += fabric.failover_activations

    return {
        "acc_all": sum(acc_all) / episodes,
        "acc_cold": sum(acc_cold) / episodes,
        "acc_warm": sum(acc_warm) / episodes,
        "acc_partition": sum(acc_partition) / episodes,
        "acc_failover": sum(acc_fail) / episodes,
        "h_final": sum(h_final) / episodes,
        "converge_step": sum(converge) / episodes,
        "latency_ms": sum(lat_ms) / episodes,
        "uplink_bytes_per_step": sum(up_bytes) / episodes,
        "partition_downtime": sum(partition_downtime) / episodes,
        "failover_activations": failover_count,
        "cloud_versions": cloud_svc.version,
        "cloud_prior": cloud_svc.snapshot(),
    }


def fmt(name, m):
    return ("{:<34} acc={:5.2f} cold={:5.2f} warm={:5.2f} "
            "acc_part={:5.2f} acc_fail={:5.2f} H={:4.2f} conv={:4.1f} "
            "lat={:5.1f}ms up={:5.1f}B/step fo={:3d} cloud_v={:3d}"
            ).format(name, m["acc_all"], m["acc_cold"], m["acc_warm"],
                     m["acc_partition"], m["acc_failover"], m["h_final"],
                     m["converge_step"], m["latency_ms"],
                     m["uplink_bytes_per_step"], m["failover_activations"],
                     m["cloud_versions"])


def main():
    print("=" * 78)
    print("CHIM-MW: Cloud-edge Heterogeneous Intent Middleware (multi-port) — sim")
    print("=" * 78)
    configs = [
        ("B1 DIM-MW (R6 baseline)", dict(multi_port=False, cloud=False,
                                         failover=False, staleness_weight=False)),
        ("B2 CHIM-MW-no-cloud", dict(multi_port=True, cloud=False,
                                     failover=True, staleness_weight=True)),
        ("B3 CHIM-MW-no-failover", dict(multi_port=True, cloud=True,
                                        failover=False, staleness_weight=True)),
        ("B4 CHIM-MW-no-staleness", dict(multi_port=True, cloud=True,
                                         failover=True, staleness_weight=False)),
        ("B5 CHIM-MW (full)", dict(multi_port=True, cloud=True,
                                   failover=True, staleness_weight=True)),
    ]
    results = {}
    for name, kw in configs:
        m = run_config(**kw)
        results[name] = m
        print(fmt(name, m))

    b1, b5 = results["B1 DIM-MW (R6 baseline)"], results["B5 CHIM-MW (full)"]
    print("-" * 78)
    print("Incremental effect (B5 vs B1):")
    print("  cold-start accuracy {:.2f} -> {:.2f} (+{:.2f})".format(
        b1["acc_cold"], b5["acc_cold"], b5["acc_cold"] - b1["acc_cold"]))
    print("  all-step accuracy   {:.2f} -> {:.2f} (+{:.2f})".format(
        b1["acc_all"], b5["acc_all"], b5["acc_all"] - b1["acc_all"]))
    print("  cloud-partition acc {:.2f} -> {:.2f} (avg cloud sync age {:.1f} steps)".format(
        b1["acc_partition"], b5["acc_partition"], b5["partition_downtime"]))
    print("  local-failure acc   {:.2f} -> {:.2f} (failover ops {})".format(
        b1["acc_failover"], b5["acc_failover"], b5["failover_activations"]))
    print("  mean latency        {:.1f}ms -> {:.1f}ms".format(
        b1["latency_ms"], b5["latency_ms"]))
    print("  uplink bandwidth    {:.1f}B/step".format(
        b5["uplink_bytes_per_step"]))
    print("  cloud prior learned  " + " ".join(
        "{:.2f}".format(x) for x in b5["cloud_prior"]))
    print("-" * 78)
    print("Single-episode trace (B5, seed 7):")
    rng = random.Random(7)
    tr = run_config(episodes=1, seed=7, multi_port=True, cloud=True,
                    failover=True, staleness_weight=True)
    print("  accuracy={:.2f} cold={:.2f} H_final={:.2f} conv_step={:.1f}".format(
        tr["acc_all"], tr["acc_cold"], tr["h_final"], tr["converge_step"]))
    print("=" * 78)


if __name__ == "__main__":
    main()
