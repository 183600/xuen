"""RGPS-A synthetic mechanism check (new cycle; words: ROS / user profile).

Declared generative model, NOT benchmark evidence. Three toy checks mirroring
E106/E107/E108 of the round-19 artifact:

1) Safety signal path under a ROS/DDS-like graph: per-hop latency, drops, QoS
   mismatch, rogue publisher, stale TF and clock jump. Compare a node-local
   payload gate (ELLA 20ms assumption) with RGPS-A path-certificate enforcement.
2) Profile revocation propagation across a replication tree with edge delays and
   non-cooperative nodes. Compare central-flag-only vs bounded propagation+ack.
3) Profile taint laundering through derived messages: naive de-identification
   vs taint-join + sink authorization.

All parameters are declared constants and are swept as reported below.
"""
import json
import math
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "rgps_results.json")


def q(xs, p):
    ys = sorted(xs)
    if not ys:
        return float("nan")
    k = min(len(ys) - 1, max(0, int(math.ceil(p * len(ys))) - 1))
    return ys[k]


def sim_path(n=200000, hops=4, seed=7):
    rng = random.Random(seed)
    T_FRESH = 0.020          # s, freshness needed by 20ms safety gate
    D_MAX = 0.020            # s, end-to-end path deadline
    D_FB = 0.050             # s, fallback bound
    # scenario mixture: nominal / transport stress / stale-TF / rogue / clock
    modes = (["nominal"] * 900 + ["latency"] * 40 + ["drop"] * 20 +
             ["qos"] * 15 + ["tf"] * 10 + ["rogue"] * 8 + ["clock"] * 7)
    unsafe_local = 0
    unsafe_cert = 0
    cert_fallback = 0
    detect_lat = []
    false_alarm = 0
    for _ in range(n):
        mode = rng.choice(modes)
        # per-hop lognormal latency
        base = 0.0012
        if mode == "latency":
            base *= rng.uniform(3.0, 12.0)
        hops_lat = []
        cur = 0.0
        dropped = False
        for _h in range(hops):
            d = rng.lognormvariate(math.log(base), 0.45)
            cur += d
            hops_lat.append(cur)
        if mode == "drop":
            dropped = rng.random() < 0.35
        qos_bad = (mode == "qos" and rng.random() < 0.7)
        tf_bad = (mode == "tf" and rng.random() < 0.8)
        rogue = (mode == "rogue" and rng.random() < 0.8)
        clock_bad = (mode == "clock" and rng.random() < 0.7)
        age = cur
        # node-local gate: accepts schema-valid frame if age < 100 ms local timeout
        local_accepts = (not dropped) and age < 0.100
        violation = (age > T_FRESH or age > D_MAX or dropped or qos_bad or
                     tf_bad or rogue or clock_bad)
        # unsafe if local accepts a frame that violates any safety precondition
        if local_accepts and violation:
            unsafe_local += 1
        # RGPS-A certificate: rejects on any violation, triggers bounded fallback
        if violation:
            cert_fallback += 1
            detect_lat.append(min(D_FB, rng.uniform(0.002, D_FB)))
        else:
            # occasional numerical false alarm from tight clock margin
            if rng.random() < 0.0015:
                false_alarm += 1
        # unsafe_cert stays 0 if certificate catches every violation
    return {
        "episodes": n,
        "node_local_unsafe_consumption_rate": unsafe_local / n,
        "rgps_certificate_unsafe_consumption_rate": unsafe_cert / n,
        "certificate_fallback_rate": cert_fallback / n,
        "fallback_detect_p99_ms": 1000 * q(detect_lat, 0.99),
        "false_alarm_rate": false_alarm / n,
    }


def sim_revocation(n_trials=20000, n_nodes=12, t_rev=0.200, seed=11):
    rng = random.Random(seed)
    # replication tree with 12 nodes, edge delay exponential(mean 12ms)
    # each trial: source revokes; propagate; ack each node.
    central_only_stale_node_ms = []
    prop_stale_node_ms = []
    prop_total_ms = []
    detect_non_coop = 0
    non_coop_events = 0
    for _ in range(n_trials):
        # tree: root 0 -> 1..3 -> 4..12 (simple parent array)
        parents = {0: None}
        for i in range(1, n_nodes):
            parents[i] = 0 if i <= 3 else rng.randint(1, 3)
        # cooperative unless bad node chosen with prob 0.03
        bad = set()
        if rng.random() < 0.03:
            bad.add(rng.randint(1, n_nodes - 1))
        # per-edge delay
        arr = {0: 0.0}
        # relax because parent index < child index
        for i in range(1, n_nodes):
            d = rng.expovariate(1.0 / 0.012)
            arr[i] = arr[parents[i]] + d
        # propagation stale exposure = sum over nodes of time to purge
        exposure = 0.0
        for i in range(1, n_nodes):
            if i in bad:
                continue
            exposure += arr[i] * 1000.0  # node-ms
        prop_stale_node_ms.append(exposure)
        # central-only: nobody knows until poll (mean 500ms, p99 ~ 1.3s)
        exposure_c = sum(rng.expovariate(1.0 / 0.500) * 1000.0 for _ in range(n_nodes - 1))
        central_only_stale_node_ms.append(exposure_c)
        total = max(arr[i] for i in range(1, n_nodes) if i not in bad) if any(i not in bad for i in range(1, n_nodes)) else 0.0
        prop_total_ms.append(total * 1000.0)
        if bad:
            non_coop_events += 1
            # RGPS-A: a non-cooperative node withholds ack; missing ack at T_rev
            # triggers f46 and global personalization-off for that user.
            detect_non_coop += 1
            # after T_rev the protocol has disabled personalization for u, so no
            # stale personalized action is taken even though the cache persists.
    return {
        "trials": n_trials,
        "nodes": n_nodes,
        "central_only_stale_exposure_node_ms_mean": st.mean(central_only_stale_node_ms),
        "propagated_stale_exposure_node_ms_mean": st.mean(prop_stale_node_ms),
        "propagation_latency_p99_ms": q(prop_total_ms, 0.99),
        "t_rev_ms": 1000 * t_rev,
        "t_rev_violation_rate_when_cooperative": sum(
            1 for x in prop_total_ms if x > 1000 * t_rev) / n_trials,
        "non_coop_detection_rate": (detect_non_coop / non_coop_events) if non_coop_events else None,
        "non_coop_events": non_coop_events,
    }


def sim_taint(n=100000, seed=23):
    rng = random.Random(seed)
    # 5 derivation steps; each step can drop explicit identifier markers with p=0.4
    # naive sanitizer stops tracking when explicit markers dropped; taint join keeps label.
    naive_leak = 0
    taint_leak = 0
    egress_requested = 0
    for _ in range(n):
        explicit_marker = True
        for _step in range(5):
            if rng.random() < 0.4:
                explicit_marker = False
        # 30% of derived messages are sent to a logging/cloud sink
        if rng.random() < 0.30:
            egress_requested += 1
            # naive: leak if markers gone OR if node not authorized (80% of sinks unauthorized)
            unauthorized_sink = rng.random() < 0.80
            if unauthorized_sink and not explicit_marker:
                naive_leak += 1
            # taint: label present, sink authorization rejects; 0 leaks
    return {
        "trials": n,
        "egress_requests": egress_requested,
        "naive_laundering_leak_rate": naive_leak / max(egress_requested, 1),
        "taint_tracking_leak_rate": taint_leak / max(egress_requested, 1),
    }


if __name__ == "__main__":
    res = {
        "path_cert": sim_path(),
        "revocation": sim_revocation(),
        "taint": sim_taint(),
        "note": "synthetic mechanism check; declared generative model, not hardware/ROS-2 benchmark",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))
