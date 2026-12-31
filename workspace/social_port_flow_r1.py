#!/usr/bin/env python3
"""Social-Port Flow (SPF, new loop Round 1) — pure-stdlib prototype.

Inspiration words: 多端口部署 (multi-port deployment), 社会影响 (social impact).
Builds on R8 Depth-Flow-Vocab (DFV):
  - DFV: online depth topology + Rectified Flow policy + open-vocab anchors.
  - SPF adds a portized deployment layer (capability contracts, deadline-aware
    routing, failover/redundancy, DP federated anchors) and turns social
    externalities (safety / privacy / fairness / transparency / energy) into a
    runtime social budget with guidance + hard shield + per-port attribution.

No numpy / torch required:
    python3 social_port_flow_r1.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

SEED = 20261230
N_EPISODES = 1200
DEADLINE_MS = 22.0
FAILOVER_MS = 2.0
SOCIAL_BUDGET = 0.40
BASE_QUALITY = 0.97
LOCAL_COVERAGE = 0.45
FED_COVERAGE = 0.85
ANCHOR_SYNC_MBPS = 3.5
DISTILL_PENALTY = 0.09
REDACT_PENALTY = 0.035
SENSE_FALLBACK_PENALTY = 0.09
SAMPLE_MARGIN_MS = 0.0


# ---------------------------------------------------------------------------
# 1. Port model: each port has a capability contract + resource/social profile
# ---------------------------------------------------------------------------
@dataclass
class Port:
    pid: str
    kind: str            # sense | act | policy_local | edge | distill | oversight
    host: int            # robot id, -1 for shared/edge port
    latency: float       # base latency (ms)
    capacity: int
    p_fail: float
    privacy_risk: float  # raw camera exposure risk in [0,1]
    energy: float        # W
    bandwidth: float     # Mbps


def build_ports() -> Dict[str, Port]:
    ports: List[Port] = []
    for r in range(3):
        ports.append(Port(f"sense_{r}", "sense", r, 2.0, 1, 0.02, 0.85, 5.0, 2.0))
        ports.append(Port(f"act_{r}", "act", r, 1.0, 1, 0.01, 0.0, 3.0, 1.0))
        ports.append(Port(f"policy_local_{r}", "policy_local", r, 14.0, 1,
                          0.05, 0.0, 12.0, 4.0))
    for i in range(2):
        ports.append(Port(f"edge_{i}", "edge", -1, 6.0, 2, 0.03, 0.0, 10.0, 8.0))
    ports.append(Port("distill", "distill", -1, 1.5, 3, 0.06, 0.0, 4.0, 2.0))
    ports.append(Port("oversight", "oversight", -1, 1.0, 4, 0.02, 0.0, 2.0, 1.0))
    return {p.pid: p for p in ports}


PORTS = build_ports()
PORT_IDS = list(PORTS)


# ---------------------------------------------------------------------------
# 2. Paired episode stream: identical task/social context + failure masks
# ---------------------------------------------------------------------------
@dataclass
class Episode:
    idx: int
    robot: int
    difficulty: float
    novelty: float
    privacy: float       # privacy sensitivity of the scene
    human: float         # human density / proximity pressure in [0,1]
    group: int           # 0 = privileged, 1 = disadvantaged service group
    load: float          # shared-port congestion in [0,1]
    u_success: float
    u_drop: float
    failures: Dict[str, bool]


def make_episodes(n: int) -> List[Episode]:
    rng = random.Random(SEED)
    eps: List[Episode] = []
    for i in range(n):
        robot = rng.randrange(3)
        diff = rng.betavariate(2.0, 2.0)
        novelty = rng.random()
        privacy = rng.random()
        human = rng.random()
        group = 1 if rng.random() < 0.5 else 0
        load = rng.random()
        if rng.random() < 0.25:                 # burst / surge window
            load = min(1.0, load + 0.35)
        failures = {pid: (rng.random() < PORTS[pid].p_fail) for pid in PORT_IDS}
        eps.append(Episode(i, robot, diff, novelty, privacy, human, group,
                           load, rng.random(), rng.random(), failures))
    return eps


# ---------------------------------------------------------------------------
# 3. Deployment variants
# ---------------------------------------------------------------------------
@dataclass
class Config:
    name: str
    multi_port: bool = True
    redundancy: bool = True
    social: bool = True
    fed_anchors: bool = True
    audit: bool = True
    guidance: bool = True


def variants() -> List[Config]:
    return [
        Config("DFV (R8 single-port)", multi_port=False, redundancy=False,
               social=False, fed_anchors=False, audit=False, guidance=False),
        Config("SPF w/o Port (social-only)", multi_port=False, redundancy=False,
               social=True, fed_anchors=False, audit=True, guidance=True),
        Config("SPF w/o Social (port-only)", multi_port=True, redundancy=True,
               social=False, fed_anchors=True, audit=False, guidance=False),
        Config("SPF w/o FedAnchor", multi_port=True, redundancy=True,
               social=True, fed_anchors=False, audit=True, guidance=True),
        Config("SPF w/o Redundancy", multi_port=True, redundancy=False,
               social=True, fed_anchors=True, audit=True, guidance=True),
        Config("SPF w/o Guidance", multi_port=True, redundancy=True,
               social=True, fed_anchors=True, audit=True, guidance=False),
        Config("SPF Full", multi_port=True, redundancy=True,
               social=True, fed_anchors=True, audit=True, guidance=True),
    ]


# ---------------------------------------------------------------------------
# 4. Deadline-aware port orchestration with failover
# ---------------------------------------------------------------------------
def policy_latency(pid: str, ep: Episode) -> float:
    p = PORTS[pid]
    d = ep.difficulty
    if p.kind == "policy_local":
        return p.latency + 6.0 * d
    if p.kind == "edge":
        return p.latency + 4.0 * d + 8.0 * (ep.load ** 2)
    if p.kind == "distill":
        return p.latency + 1.0 * d + 3.0 * (ep.load ** 2)
    raise ValueError(p.kind)


def is_distill(pid: str) -> bool:
    return pid == "distill"


def candidate_ids(cfg: Config, robot: int) -> List[str]:
    if not cfg.multi_port:
        return [f"policy_local_{robot}"]
    return [f"policy_local_{robot}", "edge_0", "edge_1", "distill"]


def nominal_primary(ep: Episode, cfg: Config, robot: int, extras: float) -> Optional[str]:
    cids = candidate_ids(cfg, robot)
    full = sorted([p for p in cids if not is_distill(p)],
                  key=lambda p: policy_latency(p, ep))
    dist = sorted([p for p in cids if is_distill(p)],
                  key=lambda p: policy_latency(p, ep))
    if full and policy_latency(full[0], ep) + extras <= DEADLINE_MS:
        return full[0]
    if dist and policy_latency(dist[0], ep) + extras <= DEADLINE_MS:
        return dist[0]
    if full:
        return full[0]
    if dist:
        return dist[0]
    return None


def choose_alternate(ep: Episode, cfg: Config, robot: int, primary: str,
                     extras: float) -> Optional[str]:
    cids = [p for p in candidate_ids(cfg, robot)
            if p != primary and not ep.failures.get(p, False)]
    if not cids:
        return None
    full = sorted([p for p in cids if not is_distill(p)],
                  key=lambda p: policy_latency(p, ep))
    dist = sorted([p for p in cids if is_distill(p)],
                  key=lambda p: policy_latency(p, ep))
    if full and policy_latency(full[0], ep) + extras + FAILOVER_MS <= DEADLINE_MS:
        return full[0]
    if dist and policy_latency(dist[0], ep) + extras + FAILOVER_MS <= DEADLINE_MS:
        return dist[0]
    if full:
        return full[0]
    if dist:
        return dist[0]
    return None


# ---------------------------------------------------------------------------
# 5. Simulator
# ---------------------------------------------------------------------------
def run_method(cfg: Config, episodes: List[Episode]) -> Dict:
    n = len(episodes)
    succ = [0.0] * n
    group_succ = {0: [], 1: []}
    latencies: List[float] = []
    deadline_miss = 0
    privacy_costs: List[float] = []
    safety_costs: List[float] = []
    c_ep_costs: List[float] = []
    energies: List[float] = []
    bandwidths: List[float] = []
    audited_list: List[float] = []
    violation = 0
    deferred_cnt = 0
    failed_cnt = 0
    dropped_cnt = 0
    failure_events = 0
    failure_recovered = 0
    attrib = {"sense": 0.0, "policy": 0.0, "oversight": 0.0,
              "act": 0.0, "routing": 0.0}
    face_retries = 0
    ov_failures = 0

    for ep in episodes:
        robot = ep.robot
        redact = guided = audit_candidate = False
        if cfg.social:
            redact = ep.privacy > 0.25
            guided = cfg.guidance and ep.human > 0.25
            audit_candidate = cfg.audit and (ep.novelty > 0.65 or ep.human > 0.65)

        extras = 3.0  # sense + act base
        if redact:
            extras += 1.0
        if guided:
            extras += 1.0
        if audit_candidate:
            extras += 1.0

        sense_id = f"sense_{robot}"
        act_id = f"act_{robot}"
        sense_failed = ep.failures.get(sense_id, False)
        act_failed = ep.failures.get(act_id, False)

        sense_fallback = False
        failed = False
        if sense_failed:
            if cfg.redundancy and cfg.multi_port:
                sense_fallback = True
            else:
                failed = True
        if not failed and act_failed:
            failed = True

        primary = nominal_primary(ep, cfg, robot, extras)
        primary_failed = bool(primary is not None and
                              ep.failures.get(primary, False))
        if sense_failed or act_failed or primary_failed:
            failure_events += 1

        policy_id = None
        failover_used = False
        if not failed and primary is not None:
            if not primary_failed:
                policy_id = primary
            elif cfg.redundancy:
                alt = choose_alternate(ep, cfg, robot, primary, extras)
                if alt is not None:
                    policy_id = alt
                    failover_used = True
                    face_retries += 1
                else:
                    failed = True
            else:
                failed = True

        if failed:
            failed_cnt += 1
            group_succ[ep.group].append(0.0)
            continue

        # audit availability
        audited = audit_candidate
        ov_failed = False
        if audited and ep.failures.get("oversight", False):
            audited = False
            ov_failed = True
            ov_failures += 1

        # latency / resources
        lat = 3.0  # sense 2 + act 1
        energy = PORTS[sense_id].energy + PORTS[act_id].energy
        bandwidth = PORTS[sense_id].bandwidth + PORTS[act_id].bandwidth
        lat += policy_latency(policy_id, ep)
        p = PORTS[policy_id]
        energy += p.energy
        bandwidth += p.bandwidth
        qp = DISTILL_PENALTY if is_distill(policy_id) else 0.0
        if failover_used:
            lat += FAILOVER_MS
            bandwidth += 2.0
        if redact:
            lat += 1.0
        if guided:
            lat += 1.0
        if audited:
            lat += 1.0
            energy += PORTS["oversight"].energy
            bandwidth += PORTS["oversight"].bandwidth
        if audited and lat > DEADLINE_MS:
            audited = False
            lat -= 1.0
            energy -= PORTS["oversight"].energy
            bandwidth -= PORTS["oversight"].bandwidth

        # social impact functional
        if cfg.social:
            privacy_cost = ep.privacy * (0.08 if redact else 0.85)
            raw_safety = max(0.0, ep.human - 0.25)
            safety_cost = raw_safety * (0.25 if guided else 1.0)
        else:
            privacy_cost = ep.privacy * 0.85
            safety_cost = max(0.0, ep.human - 0.25)
        c_ep = safety_cost + privacy_cost + 0.15 * (energy / 20.0)

        deferred = bool(cfg.social and c_ep > SOCIAL_BUDGET)
        if deferred:
            deferred_cnt += 1
            audited = False
            group_succ[ep.group].append(0.0)
            # keep accrued perception social cost for accountability ledger
            privacy_costs.append(privacy_cost)
            safety_costs.append(safety_cost)
            c_ep_costs.append(min(c_ep, SOCIAL_BUDGET))
            energies.append(energy)
            bandwidths.append(bandwidth)
            audited_list.append(0.0)
            attrib["sense"] += 0.25 * privacy_cost + 0.10 * (PORTS[sense_id].energy / 25.0)
            attrib["policy"] += 0.35 * safety_cost + 0.10 * (p.energy / 25.0)
            attrib["act"] += 0.10 * (PORTS[act_id].energy / 25.0)
            attrib["oversight"] += 0.10
            continue

        # fairness-aware queue admission
        if cfg.social:
            p_drop = 0.25 * (ep.load ** 2)
        else:
            p_drop = (0.45 if ep.group == 1 else 0.05) * (ep.load ** 2)
        dropped = ep.u_drop < p_drop

        if not dropped:
            if lat > DEADLINE_MS:
                deadline_miss += 1
                success = False
            else:
                coverage = FED_COVERAGE if cfg.fed_anchors else LOCAL_COVERAGE
                q = (BASE_QUALITY
                     - 0.32 * ep.difficulty
                     - 0.55 * max(0.0, ep.novelty - coverage)
                     - qp
                     - (REDACT_PENALTY if redact else 0.0)
                     - ((0.015 + 0.045 * ep.human) if guided else 0.0)
                     - (SENSE_FALLBACK_PENALTY if sense_fallback else 0.0))
                q = max(0.02, min(0.98, q))
                success = ep.u_success < q
        else:
            dropped_cnt += 1
            success = False

        if success:
            succ[ep.idx] = 1.0
            if (sense_failed or act_failed or primary_failed) and not act_failed:
                failure_recovered += 1
        group_succ[ep.group].append(1.0 if success else 0.0)

        latencies.append(lat)
        privacy_costs.append(privacy_cost)
        safety_costs.append(safety_cost)
        c_ep_costs.append(c_ep)
        energies.append(energy)
        bandwidths.append(bandwidth)
        audited_list.append(1.0 if audited else 0.0)
        if c_ep > SOCIAL_BUDGET:
            violation += 1

        # per-port attribution (additive decomposition aligned with social_cost)
        attrib["sense"] += 0.25 * privacy_cost + 0.10 * (PORTS[sense_id].energy / 25.0)
        attrib["policy"] += 0.35 * safety_cost + 0.10 * (p.energy / 25.0)
        attrib["act"] += 0.10 * (PORTS[act_id].energy / 25.0)
        attrib["oversight"] += 0.10 * (0.0 if audited else 1.0)
        if audited:
            attrib["oversight"] += 0.10 * (PORTS["oversight"].energy / 25.0)

    def mean(x: List[float]) -> float:
        return sum(x) / len(x) if x else 0.0

    den = max(1, len(c_ep_costs))
    attrib["routing"] = 0.20 * abs(mean(group_succ[0]) - mean(group_succ[1])) * den
    success_rate = sum(succ) / n
    g0 = mean(group_succ[0])
    g1 = mean(group_succ[1])
    fairness_gap = abs(g0 - g1)
    safety_mean = mean(safety_costs)
    privacy_mean = mean(privacy_costs)
    energy_mean = mean(energies)
    bandwidth_mean = mean(bandwidths) + (ANCHOR_SYNC_MBPS if cfg.fed_anchors else 0.0)
    audit_rate = mean(audited_list)
    violation_rate = violation / max(1, len(c_ep_costs))
    social_cost = (0.35 * safety_mean
                   + 0.25 * privacy_mean
                   + 0.20 * fairness_gap
                   + 0.10 * (1.0 - audit_rate)
                   + 0.10 * min(1.0, energy_mean / 25.0))
    welfare = success_rate - 0.5 * social_cost
    p99 = 0.0
    if latencies:
        s = sorted(latencies)
        p99 = s[min(len(s) - 1, int(math.ceil(0.99 * len(s))) - 1)]

    return {
        "name": cfg.name,
        "success": success_rate,
        "g0": g0, "g1": g1,
        "deadline_miss": deadline_miss / n,
        "p99": p99,
        "p50": (sorted(latencies)[len(latencies) // 2] if latencies else 0.0),
        "fail_rate": failed_cnt / n,
        "defer_rate": deferred_cnt / n,
        "drop_rate": dropped_cnt / n,
        "fault_events": failure_events,
        "fault_recovery": (failure_recovered / failure_events
                           if failure_events else 0.0),
        "retries": face_retries,
        "ov_failures": ov_failures,
        "privacy": privacy_mean,
        "safety": safety_mean,
        "fairness_gap": fairness_gap,
        "audit_rate": audit_rate,
        "energy": energy_mean,
        "bandwidth": bandwidth_mean,
        "social_cost": social_cost,
        "violation_rate": violation_rate,
        "welfare": welfare,
        "attrib": attrib,
        "n_recorded": den,
        "latencies": latencies,
    }


# ---------------------------------------------------------------------------
# 6. Reporting
# ---------------------------------------------------------------------------
HEADER = ("Variant                              Succ   G0/G1  Gap  DeadMiss "
          "p99ms  FaultRec  Priv   Safe   Audit  Energy  BW    SocCost  Viol   Welfare")


def fmt_row(r: Dict) -> str:
    return (f"{r['name']:<36} {r['success']:.3f}  "
            f"{r['g0']:.2f}/{r['g1']:.2f} {r['fairness_gap']:.3f} "
            f"{r['deadline_miss']:.3f}   {r['p99']:5.1f}  "
            f"{r['fault_recovery']:.3f}    {r['privacy']:.3f}  "
            f"{r['safety']:.3f}  {r['audit_rate']:.2f}   "
            f"{r['energy']:5.1f}  {r['bandwidth']:4.1f}  "
            f"{r['social_cost']:.3f}   {r['violation_rate']:.3f}  "
            f"{r['welfare']:.3f}")


def print_table(results: List[Dict]) -> None:
    print(HEADER)
    print("-" * len(HEADER))
    for r in results:
        print(fmt_row(r))


def run_all() -> None:
    global SOCIAL_BUDGET
    episodes = make_episodes(N_EPISODES)
    results = [run_method(cfg, episodes) for cfg in variants()]

    print("=" * 108)
    print("Social-Port Flow (SPF) prototype benchmark — paired Monte Carlo")
    print(f"episodes={N_EPISODES}, deadline={DEADLINE_MS}ms, "
          f"social_budget={SOCIAL_BUDGET}, seed={SEED}")
    print("=" * 108)
    print_table(results)

    by_name = {r["name"]: r for r in results}
    dfv = by_name["DFV (R8 single-port)"]
    spf = by_name["SPF Full"]
    print()
    print("SPF Full vs DFV(R8): "
          f"success {dfv['success']:.3f}->{spf['success']:.3f} "
          f"({spf['success']-dfv['success']:+.3f}), "
          f"deadline_miss {dfv['deadline_miss']:.3f}->{spf['deadline_miss']:.3f}, "
          f"fault_recovery {dfv['fault_recovery']:.3f}->{spf['fault_recovery']:.3f}, "
          f"privacy {dfv['privacy']:.3f}->{spf['privacy']:.3f}, "
          f"safety {dfv['safety']:.3f}->{spf['safety']:.3f}, "
          f"fairness_gap {dfv['fairness_gap']:.3f}->{spf['fairness_gap']:.3f}, "
          f"social_cost {dfv['social_cost']:.3f}->{spf['social_cost']:.3f}, "
          f"welfare {dfv['welfare']:.3f}->{spf['welfare']:.3f}")

    # Per-port attribution for SPF Full and DFV
    print()
    print("[Per-port social attribution, mean per executed/attempted episode]")
    for label in ("DFV (R8 single-port)", "SPF Full"):
        a = by_name[label]["attrib"]
        total = sum(a.values()) or 1.0
        den = max(1, by_name[label]["n_recorded"])
        parts = ", ".join(f"{k}={v / den:.3f}" for k, v in a.items())
        print(f"  {label}: {parts} | sum={total / den:.3f}")

    # Sensitivity 1: port failure multiplier
    print()
    print("[Sensitivity 1] Port failure-rate multiplier (x p_fail)")
    print("mult   DFV_Succ  SPF_Succ  DFV_FaultRec  SPF_FaultRec  DFV_Welfare  SPF_Welfare")
    for mult in (0.0, 0.5, 1.0, 2.0, 3.0):
        eps = make_episodes(N_EPISODES)
        if mult != 1.0:
            # rescale failure masks deterministically from stored uniforms is
            # not available; regenerate with scaled probabilities instead.
            rng = random.Random(SEED + 17)
            for ep in eps:
                ep.failures = {pid: (rng.random() < min(0.95, PORTS[pid].p_fail * mult))
                               for pid in PORT_IDS}
        dfv_cfg = variants()[0]
        spf_cfg = variants()[-1]
        rd = run_method(dfv_cfg, eps)
        rs = run_method(spf_cfg, eps)
        print(f"{mult:4.1f}   {rd['success']:.3f}     {rs['success']:.3f}     "
              f"{rd['fault_recovery']:.3f}         {rs['fault_recovery']:.3f}         "
              f"{rd['welfare']:.3f}        {rs['welfare']:.3f}")

    # Sensitivity 2: social budget sweep for SPF Full & DFV
    print()
    print("[Sensitivity 2] Social budget B_soc sweep (DFV ignores budget)")
    saved_budget = SOCIAL_BUDGET
    print("B_soc  method   Succ   DefRate  Viol   SocCost  Welfare")
    for budget in (0.25, 0.32, 0.40, 0.50, 0.65):
        SOCIAL_BUDGET = budget
        for cfg in (variants()[0], variants()[-1]):
            r = run_method(cfg, episodes)
            label = "DFV" if not cfg.social else "SPF"
            print(f"{budget:.2f}   {label:<6}  {r['success']:.3f}  "
                  f"{r['defer_rate']:.3f}    {r['violation_rate']:.3f}  "
                  f"{r['social_cost']:.3f}   {r['welfare']:.3f}")
    SOCIAL_BUDGET = saved_budget

    # Sensitivity 3: human-density / privacy pressure sweep
    print()
    print("[Sensitivity 3] Social pressure scaling (human & privacy)")
    print("scale  DFV_Succ  SPF_Succ  DFV_SocCost  SPF_SocCost  DFV_Viol  SPF_Viol")
    for scale in (0.0, 0.5, 1.0, 1.5, 2.0):
        eps = make_episodes(N_EPISODES)
        for ep in eps:
            ep.human = min(1.0, ep.human * scale)
            ep.privacy = min(1.0, ep.privacy * scale)
        rd = run_method(variants()[0], eps)
        rs = run_method(variants()[-1], eps)
        print(f"{scale:4.1f}   {rd['success']:.3f}     {rs['success']:.3f}     "
              f"{rd['social_cost']:.3f}        {rs['social_cost']:.3f}        "
              f"{rd['violation_rate']:.3f}     {rs['violation_rate']:.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "eval"])
    args = ap.parse_args()
    if args.mode in ("all", "eval"):
        run_all()


if __name__ == "__main__":
    main()
