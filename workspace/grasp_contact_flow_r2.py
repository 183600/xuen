#!/usr/bin/env python3
"""GCF-DFV (Grasp-Contact-Flow DFV, inspiration loop Round 2) -- pure-stdlib prototype.

Inspiration words: 抓取 (grasping), Isaac Sim.
Builds on DFV-R (Round 1): online depth topology + rectified flow + open-vocab
anchoring + domain randomization + morphology + usability.

GCF-DFV adds:
  1) Grasp-affordance head + contact token conditioned on language and geometry.
  2) Contact-phase rectified flow: extended state (trajectory, grip force, compliance).
  3) Force-closure / crush barrier projection onto a safe contact set.
  4) Online contact system identification (friction, compliance) via RLS.
  5) Isaac Sim digital-twin corpus + pre-execution parallel-rollout safety gate.

Runs a deterministic synthetic stress test (no numpy / torch / Isaac runtime):
    python3 grasp_contact_flow_r2.py --mode all
"""
from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

SEED = 20261230
N_EPISODES = 600
K_SIM_ROLLOUTS = 16
BASE_LAT_MS = 14.5
G = 9.81

MODE_EFF = {"pinch": 0.85, "power": 1.15, "envelope": 1.35, "suction": 0.80}
MODES = tuple(MODE_EFF.keys())


@dataclass
class Config:
    name: str
    grasp_head: bool = False
    isaac_corpus: bool = False
    contact_flow: bool = False
    fc_projection: bool = False
    online_id: bool = False
    sim_gate: bool = False


CONFIGS: List[Config] = [
    Config("B1 DFV-R (R1)"),
    Config("B2 DFV-R + GraspHead", grasp_head=True, contact_flow=True),
    Config("B3 DFV-R + IsaacCorpus", grasp_head=True, contact_flow=True, isaac_corpus=True),
    Config("B4 GCF w/o SimGate", grasp_head=True, contact_flow=True, isaac_corpus=True,
           fc_projection=True, online_id=True),
    Config("B5 GCF w/o FC-Projection", grasp_head=True, contact_flow=True, isaac_corpus=True,
           online_id=True, sim_gate=True),
    Config("B6 GCF w/o OnlineID", grasp_head=True, contact_flow=True, isaac_corpus=True,
           fc_projection=True, sim_gate=True),
    Config("B7 GCF Full", grasp_head=True, contact_flow=True, isaac_corpus=True,
           fc_projection=True, online_id=True, sim_gate=True),
]


@dataclass
class Episode:
    idx: int
    mass: float
    mu_true: float
    fmax_true: float
    disturbance: float
    tol: float
    mode_req: str
    fragile: bool
    transparent: bool
    z_pose: float
    z_mu: float
    z_force: float
    u_type: float
    z_slip: float
    z_place: float
    sim_rollouts: List[Tuple[float, float, float, float]]


def make_episodes(n: int, seed: int) -> List[Episode]:
    rng = random.Random(seed)
    eps: List[Episode] = []
    for i in range(n):
        fragile = rng.random() < 0.35
        mass = rng.uniform(0.15, 0.70) if fragile else rng.uniform(0.25, 1.6)
        mu_true = rng.uniform(0.22, 0.85)
        fmax = rng.uniform(4.0, 10.0) if fragile else rng.uniform(18.0, 40.0)
        disturbance = rng.uniform(0.2, 1.2)
        tol = rng.uniform(0.009, 0.022)
        if mass < 0.5:
            mode_req = rng.choice(["pinch", "pinch", "power", "suction"])
        elif mass < 1.1:
            mode_req = rng.choice(["power", "power", "envelope", "pinch"])
        else:
            mode_req = rng.choice(["envelope", "power", "envelope"])
        transparent = rng.random() < 0.20
        z_pose = rng.gauss(0.0, 1.0)
        z_mu = rng.gauss(0.0, 1.0)
        z_force = rng.gauss(0.0, 1.0)
        u_type = rng.random()
        z_slip = rng.gauss(0.0, 1.0)
        z_place = rng.random()
        rollouts = [
            (rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0),
             rng.gauss(0.0, 1.0), rng.random())
            for _ in range(K_SIM_ROLLOUTS)
        ]
        eps.append(Episode(i, mass, mu_true, fmax, disturbance, tol,
                           mode_req, fragile, transparent, z_pose, z_mu,
                           z_force, u_type, z_slip, z_place, rollouts))
    return eps


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


@dataclass
class Decision:
    pose_sigma: float
    mode_ok: bool
    mu_hat: float
    f_nom: float
    fmax_est: float
    eff: float = 1.0
    branch: str = ""
    score: float = 0.0


def choose_type_accuracy(cfg: Config, ep: Episode) -> float:
    acc = 0.78
    if cfg.grasp_head:
        acc = 0.90
    if cfg.isaac_corpus:
        acc += 0.03
    if ep.transparent and not cfg.grasp_head:
        acc -= 0.12
    if ep.transparent and cfg.grasp_head:
        acc -= 0.02
    return clamp(acc, 0.0, 0.97)


def make_decision(ep: Episode, cfg: Config, retry: int) -> Decision:
    pose_sigma = 0.0105
    if cfg.grasp_head:
        pose_sigma *= 0.78
    if cfg.isaac_corpus:
        pose_sigma *= 0.82
    if cfg.contact_flow:
        pose_sigma *= 0.95
    if ep.transparent and not cfg.grasp_head:
        pose_sigma *= 1.50
    pose_sigma *= 0.82 ** retry

    acc = choose_type_accuracy(cfg, ep)
    if retry > 0:
        acc = min(0.97, acc + (1.0 - acc) * 0.70 * (0.85 ** (retry - 1)))
    mode_ok = ep.u_type < acc

    if cfg.online_id:
        mu_hat = ep.mu_true + 0.045 * ep.z_mu
    elif cfg.isaac_corpus:
        mu_hat = ep.mu_true + 0.11 * ep.z_mu
    else:
        mu_hat = 0.50 + 0.18 * ep.z_mu
    mu_hat = clamp(mu_hat, 0.12, 1.25)

    fmax_est = ep.fmax_true * (0.96 + 0.04 * abs(ep.z_force))
    eff = MODE_EFF[ep.mode_req] if mode_ok else MODE_EFF["pinch"] * 0.55
    if retry > 0 and cfg.fc_projection:
        eff = max(eff, MODE_EFF["envelope"]) * (1.0 + 0.08 * retry)
    load = ep.mass * G * (1.0 + ep.disturbance)

    if cfg.fc_projection:
        if cfg.online_id:
            unc = 0.12
            safety = 1.22
        elif cfg.isaac_corpus:
            unc = 0.30
            safety = 1.65
        else:
            unc = 0.25
            safety = 1.50
        mu_lcb = max(0.10, mu_hat - unc * (1.0 - 0.12 * retry))
        f_req = load * safety * (1.0 + 0.08 * retry) / max(1e-3, 3.0 * mu_lcb * eff * 0.90)
        f_nom = max(1.5, f_req + 0.35 * ep.z_force)
        f_nom = min(f_nom, 0.90 * fmax_est)
        branch = "fc_proj"
    elif cfg.contact_flow:
        f_nom = clamp(ep.mass * 18.0 + 2.5 * ep.z_force, 3.0, 35.0)
        if cfg.isaac_corpus:
            f_nom *= 1.05
        branch = "flow_force"
    else:
        f_nom = 13.0 + 1.5 * ep.z_force
        branch = "fixed_force"

    if retry > 0 and not cfg.fc_projection:
        if f_nom > 0.80 * fmax_est:
            f_nom *= 0.88
        else:
            f_nom *= 1.12
        f_nom = min(f_nom, 0.92 * fmax_est)
    f_nom = max(0.5, f_nom)

    return Decision(pose_sigma, mode_ok, mu_hat, f_nom, fmax_est, eff, branch)


def evaluate_contact(ep: Episode, dec: Decision, pose_scale: float = 1.0) -> Dict[str, bool]:
    pose_err = abs(ep.z_pose) * dec.pose_sigma * pose_scale
    pose_ok = pose_err <= ep.tol
    eff = dec.eff
    load = ep.mass * G * (1.0 + ep.disturbance)
    capacity = 3.0 * ep.mu_true * dec.f_nom * eff
    slip = capacity < load * (1.0 + 0.04 * abs(ep.z_slip))
    crush = dec.f_nom > ep.fmax_true
    grasp_ok = pose_ok and dec.mode_ok and (not slip) and (not crush)
    return {
        "pose_ok": pose_ok,
        "mode_ok": dec.mode_ok,
        "slip": slip,
        "crush": crush,
        "grasp_ok": grasp_ok,
    }


def sim_success_probability(ep: Episode, cfg: Config, dec: Decision,
                             bias_scale: float | None = None) -> float:
    if bias_scale is None:
        bias_scale = 0.018 if cfg.isaac_corpus else 0.065
    sim_bias_scale = bias_scale
    sim_bias = (sim_bias_scale
                * (1.0 + 0.35 * math.sin(ep.idx * 0.71))
                + 0.30 * sim_bias_scale * ep.z_mu)
    mu_sim = clamp(ep.mu_true + sim_bias, 0.12, 1.25)
    fmax_sim = ep.fmax_true * (1.0 + 0.08 * math.cos(ep.idx * 0.37))
    eff = dec.eff
    load = ep.mass * G * (1.0 + ep.disturbance)
    succ = 0
    for z_pose_s, z_mu_s, z_force_s, u_type_s in ep.sim_rollouts:
        pose_err = abs(z_pose_s) * dec.pose_sigma * 1.08
        mu_r = clamp(mu_sim + 0.04 * z_mu_s, 0.12, 1.25)
        f_r = max(0.5, dec.f_nom * (1.0 + 0.03 * z_force_s))
        pose_ok = pose_err <= ep.tol
        type_ok = dec.mode_ok
        slip = 3.0 * mu_r * f_r * eff < load
        crush = f_r > fmax_sim
        succ += int(pose_ok and type_ok and (not slip) and (not crush))
    return succ / K_SIM_ROLLOUTS


@dataclass
class Stats:
    episodes: int = 0
    success: int = 0
    grasp_ok: int = 0
    slip: int = 0
    crush: int = 0
    pose_fail: int = 0
    type_fail: int = 0
    gate_reject: int = 0
    gate_abort: int = 0
    retries: int = 0
    lat_ms: float = 0.0
    post_reject_fail: int = 0
    executed: int = 0


GATE_THRESHOLD = 0.625
MAX_RETRIES = 2


def run_config(eps: Sequence[Episode], cfg: Config) -> Stats:
    st = Stats()
    for ep in eps:
        st.episodes += 1
        accepted = False
        dec: Decision | None = None
        rejected = False
        retries_used = 0
        for attempt in range(MAX_RETRIES + 1):
            d = make_decision(ep, cfg, attempt)
            if cfg.sim_gate:
                p_sim = sim_success_probability(ep, cfg, d)
                if p_sim < GATE_THRESHOLD:
                    rejected = True
                    if attempt < MAX_RETRIES:
                        retries_used += 1
                        continue
                    dec = d
                    break
            dec = d
            accepted = True
            break
        assert dec is not None
        if rejected:
            st.gate_reject += 1
        st.retries += retries_used
        if cfg.sim_gate and not accepted:
            st.gate_abort += 1
            continue
        res = evaluate_contact(ep, dec)
        st.executed += 1
        if rejected and not res["grasp_ok"]:
            st.post_reject_fail += 1
        if res["grasp_ok"]:
            st.grasp_ok += 1
            if ep.z_place < 0.95:
                st.success += 1
        if res["slip"]:
            st.slip += 1
        if res["crush"]:
            st.crush += 1
        if not res["pose_ok"]:
            st.pose_fail += 1
        if not res["mode_ok"]:
            st.type_fail += 1
        lat = BASE_LAT_MS
        if cfg.grasp_head:
            lat += 1.1
        if cfg.contact_flow:
            lat += 0.8
        if cfg.isaac_corpus:
            lat += 0.4
        if cfg.fc_projection:
            lat += 0.7
        if cfg.online_id:
            lat += 0.3
        if cfg.sim_gate:
            lat += 2.4 + 0.6 * retries_used
        st.lat_ms += lat
    return st


def print_main_table(eps: Sequence[Episode]) -> Dict[str, Stats]:
    out: Dict[str, Stats] = {}
    print("== GCF-DFV Round-2 deterministic synthetic benchmark ==")
    print(f"Seed={SEED}, episodes/config={len(eps)}, "
          f"K_sim={K_SIM_ROLLOUTS}, gate_tau={GATE_THRESHOLD}")
    print()
    header = (f"{'config':28s} {'Succ':>5s} {'Grasp':>5s} {'Slip':>5s} "
              f"{'Crush':>5s} {'PoseF':>5s} {'TypeF':>5s} {'Rej':>5s} "
              f"{'Abort':>5s} {'Retr':>5s} {'Lat(ms)':>7s}")
    print(header)
    print("-" * len(header))
    for cfg in CONFIGS:
        st = run_config(eps, cfg)
        out[cfg.name] = st
        n = st.episodes
        print(f"{cfg.name:28s} {st.success/n:5.3f} {st.grasp_ok/n:5.3f} "
              f"{st.slip/n:5.3f} {st.crush/n:5.3f} {st.pose_fail/n:5.3f} "
              f"{st.type_fail/n:5.3f} {st.gate_reject/n:5.3f} "
              f"{st.gate_abort/n:5.3f} {st.retries/n:5.2f} "
              f"{st.lat_ms/n:7.1f}")
    return out


def friction_sweep(eps: Sequence[Episode]) -> None:
    bins = [(0.22, 0.40), (0.40, 0.58), (0.58, 0.72), (0.72, 0.86)]
    cfgs = [CONFIGS[0], CONFIGS[4], CONFIGS[6]]
    print()
    print("[B] Contact barrier sweep by true friction bin (slip/crush rate)")
    print(f"{'friction bin':16s} " + " ".join(f"{c.name:>26s}" for c in cfgs))
    for lo, hi in bins:
        sub = [e for e in eps if lo <= e.mu_true < hi]
        cells = []
        for cfg in cfgs:
            st = run_config(sub, cfg)
            n = max(1, st.episodes)
            cells.append(f"slip={st.slip/n:.3f} crush={st.crush/n:.3f}")
        print(f"[{lo:.2f},{hi:.2f})      " + " ".join(f"{c:>26s}" for c in cells))


def gate_risk_coverage(eps: Sequence[Episode]) -> None:
    cfg = CONFIGS[6]
    rows = []
    for tau in (0.35, 0.50, 0.625, 0.75, 0.875):
        accepted = 0
        accepted_fail = 0
        rejected = 0
        for ep in eps:
            dec = make_decision(ep, cfg, 0)
            p_sim = sim_success_probability(ep, cfg, dec)
            if p_sim >= tau:
                accepted += 1
                res = evaluate_contact(ep, dec)
                if not res["grasp_ok"]:
                    accepted_fail += 1
            else:
                rejected += 1
        rows.append((tau, accepted / len(eps), accepted_fail / max(1, accepted), rejected / len(eps)))
    print()
    print("[C] Isaac digital-twin gate risk-coverage (single attempt, no retries)")
    print(f"{'tau':>6s} {'coverage':>9s} {'risk_accepted':>14s} {'reject_rate':>12s}")
    for tau, cov, risk, rej in rows:
        print(f"{tau:6.3f} {cov:9.3f} {risk:14.3f} {rej:12.3f}")


def sim_real_gap(eps: Sequence[Episode]) -> None:
    cfg_real = Config("B4 GCF w/o SimGate", grasp_head=True, contact_flow=True,
                      isaac_corpus=True, fc_projection=True, online_id=True)
    st_real = run_config(eps, cfg_real)
    real = st_real.grasp_ok / st_real.episodes
    print()
    print("[D] Sim-to-real contact gap (same policy; digital-twin bias sweep)")
    print(f"  real executed grasp success = {real:.3f}")
    for label, bs in (("uncalibrated", 0.100), ("isaac-calibrated", 0.018)):
        sim_rates = []
        for ep in eps:
            dec = make_decision(ep, cfg_real, 0)
            sim_rates.append(sim_success_probability(ep, cfg_real, dec, bias_scale=bs))
        mean_sim = sum(sim_rates) / len(sim_rates)
        print(f"  {label:18s} sim_grasp={mean_sim:.3f} gap={abs(mean_sim - real):.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "main"])
    args = ap.parse_args()
    eps = make_episodes(N_EPISODES, SEED)
    if args.mode in ("all", "main"):
        print_main_table(eps)
        if args.mode == "all":
            friction_sweep(eps)
            gate_risk_coverage(eps)
            sim_real_gap(eps)


if __name__ == "__main__":
    main()
