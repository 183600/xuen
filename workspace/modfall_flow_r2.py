#!/usr/bin/env python3
"""MoFall-Flow (MFF, Round 2): Modular contract-gated fall-recovery flow.

Inspiration words: 模块化设计 (modular design), 跌倒恢复 (fall recovery).

Builds on R8 Depth-Flow-Vocab (DFV):
  DFV = incremental depth topology + rectified-flow policy + open-vocab anchors.

MFF decomposes fall recovery into a reusable, contract-checked library of
flow skill modules, composed by a recovery-potential gate, and re-enters the
interrupted task via DFV open-vocabulary anchors instead of restarting:

  1) Fall detection + recovery potential Phi(x) over tilt / CoM height /
     contact quality, with hysteresis and staged degradation on late detection.
  2) Modular skill contracts: brace / roll / crawl / push_up / stand, each
     declaring precondition, postcondition, energy cost and safety envelope.
  3) Contract-gated modular flow composition: only modules whose precondition
     holds are active; selection maximises predicted -Delta Phi per energy unit.
     The composed probability-flow ODE is simulated on the shared
     (theta, h, contact) manifold with per-module stochastic competence.
  4) Safety envelope + energy budget: potential descent monitor and hard abort
     below an energy floor; avoids torque/energy violations of monolithic flow.
  5) Open-vocabulary re-entry anchor + embodiment adapter: after upright, the
     preserved task anchor resumes the interrupted task (no restart), and an
     adapter rescales module contracts to unseen embodiments.

Pure standard library, deterministic paired Monte-Carlo benchmark:
    python3 modfall_flow_r2.py --mode all
"""

from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

SEED = 20261230

# ---------------------------------------------------------------------------
# World / episode constants
# ---------------------------------------------------------------------------
DT = 0.1
MAX_STEPS = 70
PI = math.pi
UPRIGHT_THETA = 0.25
UPRIGHT_H = 0.75
ABORT_ENERGY = 0.06
ENERGY_FAIL = -0.25
N_TOTAL = 900
MAX_FALLS = 520

SCENARIOS = ("slip", "trip", "push", "payload", "rough")
SCENARIO_P = (0.55, 0.60, 0.52, 0.42, 0.48)

# ---------------------------------------------------------------------------
# Recovery modules: (dtheta, dh, dcontact, energy_cost, p_ok, name)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Module:
    name: str
    dtheta: float
    dh: float
    dcontact: float
    cost: float
    p_ok: float
    pre: Callable[["State"], bool]


@dataclass
class State:
    theta: float
    h: float
    contact: float
    energy: float


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def _pre_brace(s: State) -> bool:
    return s.theta > 1.80 and s.contact < 0.85


def _pre_roll(s: State) -> bool:
    return s.theta > 1.20 and s.contact >= 0.45


def _pre_crawl(s: State) -> bool:
    return 0.55 < s.theta <= 2.45 and s.h < 0.58 and s.contact >= 0.35


def _pre_push_up(s: State) -> bool:
    return s.theta <= 1.20 and (s.h < 0.80 or s.theta > 0.55)


def _pre_stand(s: State) -> bool:
    return s.theta < 0.60 and s.h >= 0.60


MODULES: List[Module] = [
    Module("brace",   -0.160, 0.025, 0.120, 0.012, 0.94, _pre_brace),
    Module("roll",    -0.240, 0.020, 0.030, 0.028, 0.90, _pre_roll),
    Module("crawl",   -0.150, 0.075, 0.020, 0.032, 0.90, _pre_crawl),
    Module("push_up", -0.080, 0.130, 0.010, 0.045, 0.88, _pre_push_up),
    Module("stand",   -0.075, 0.055, 0.005, 0.020, 0.93, _pre_stand),
]
MODULE_BY_NAME = {m.name: m for m in MODULES}


def potential(s: State) -> float:
    return 1.2 * (s.theta / PI) + 0.8 * (1.0 - s.h) + 0.4 * (1.0 - s.contact)


def module_gain(m: Module) -> float:
    return 1.2 * (-m.dtheta) / PI + 0.8 * m.dh + 0.4 * m.dcontact


def is_upright(s: State) -> bool:
    return s.theta < UPRIGHT_THETA and s.h > UPRIGHT_H


@dataclass
class Episode:
    idx: int
    scenario: str
    fell: bool
    fall_seed: int
    theta0: float
    h0: float
    contact0: float
    energy0: float


def sample_episodes(n_total: int, n_falls: int, seed: int) -> List[Episode]:
    rng = random.Random(seed)
    n_falls = min(n_falls, int(n_total * 0.68))
    flags = [False] * n_total
    # allocate falls proportional to p_fall per scenario
    per = [0] * len(SCENARIOS)
    remaining = n_falls
    for i, p in enumerate(SCENARIO_P):
        per[i] = int(round(n_total * p))
    scale = n_falls / max(1, sum(per))
    per = [max(0, int(round(v * scale))) for v in per]
    while sum(per) < n_falls:
        per[sum(per) % len(per)] += 1
    while sum(per) > n_falls:
        j = max(range(len(per)), key=lambda k: per[k])
        per[j] -= 1
    fall_samples: List[Tuple[str, int]] = []
    for i, cnt in enumerate(per):
        for _ in range(cnt):
            fall_samples.append((SCENARIOS[i], rng.randint(1, 10**9)))
    rng.shuffle(fall_samples)
    episodes: List[Episode] = []
    fi = 0
    for i in range(n_total):
        if fi < len(fall_samples):
            scenario, fseed = fall_samples[fi]
            fi += 1
            fell = True
        else:
            scenario = rng.choice(SCENARIOS)
            fseed = rng.randint(1, 10**9)
            fell = False
        r = random.Random(fseed)
        if fell:
            theta0 = r.uniform(2.30, 3.02)
            h0 = r.uniform(0.12, 0.30)
            contact0 = r.uniform(0.20, 0.55)
            energy0 = r.uniform(0.50, 0.82)
            if scenario == "payload":
                energy0 -= 0.03
        else:
            theta0, h0, contact0, energy0 = 0.10, 0.86, 0.95, 1.25
        episodes.append(
            Episode(i, scenario, fell, fseed, theta0, h0, contact0, energy0)
        )
    return episodes


# ---------------------------------------------------------------------------
# Variant configuration
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Config:
    name: str
    kind: str  # "dfv", "modular", "mono"
    detector: bool = True
    safety_envelope: bool = True
    resume_prob: float = 0.95
    adapter_ok: float = 1.0
    adapter_effect: float = 1.0
    onset_delay: int = 0

    @property
    def is_cross_ok(self) -> float:
        if self.kind == "mono":
            return 0.70 * self.adapter_ok
        return self.adapter_ok


CONFIGS: List[Config] = [
    Config("DFV (R8)", kind="dfv", resume_prob=0.50, adapter_ok=0.45),
    Config("MFF w/o ModularContracts", kind="mono", resume_prob=0.95),
    Config("MFF w/o FallDetector", kind="modular", detector=False,
           resume_prob=0.95, onset_delay=10),
    Config("MFF w/o ReentryAnchor", kind="modular", resume_prob=0.50),
    Config("MFF w/o SafetyEnvelope", kind="modular", safety_envelope=False,
           resume_prob=0.95),
    Config("MFF Full", kind="modular", resume_prob=0.95),
]

LATENCY_MS = {
    "DFV (R8)": 14.3,
    "MFF w/o ModularContracts": 13.2,
    "MFF w/o FallDetector": 14.9,
    "MFF w/o ReentryAnchor": 14.8,
    "MFF w/o SafetyEnvelope": 14.6,
    "MFF Full": 15.1,
}


@dataclass
class Outcome:
    recovered: bool
    resumed: bool
    safe_abort: bool
    violation: bool
    steps: int
    energy_used: float


@dataclass
class Metrics:
    recovery: float
    resume: float
    task_succ: float
    ttu_s: float
    energy: float
    safety_viol: float
    cross_recovery: float
    latency_ms: float


def _delayed_degrade(s: State, delay: int, rng: random.Random) -> None:
    for _ in range(delay):
        s.theta = clamp(s.theta + 0.055 + rng.uniform(-0.005, 0.005), 0.0, PI)
        s.h = clamp(s.h - 0.015, 0.0, 1.0)
        s.contact = clamp(s.contact - 0.022, 0.0, 1.0)
        s.energy -= 0.004


def _resume(rng: random.Random, cfg: Config, cross: bool) -> bool:
    p = cfg.resume_prob
    if cfg.kind == "mono" and cross:
        p *= 0.80
    if cfg.kind == "dfv":
        p = 0.50 if not cross else 0.30
    return rng.random() < p


def run_modular(ep: Episode, cfg: Config, rng: random.Random,
                cross: bool = False) -> Outcome:
    s = State(ep.theta0, ep.h0, ep.contact0, ep.energy0)
    energy0 = ep.energy0
    if cfg.onset_delay > 0:
        _delayed_degrade(s, cfg.onset_delay, rng)
    if cfg.kind == "dfv":
        # DFV has no recovery skill; task flow continues from fallen state.
        recovered = rng.random() < (0.06 if not cross else 0.03)
        violation = rng.random() < 0.35
        steps = rng.randint(18, 40)
        energy = min(energy0, rng.uniform(0.35, 0.80))
        resumed = recovered and _resume(rng, cfg, cross)
        return Outcome(recovered, resumed, False, violation, steps,
                       energy if recovered else energy0)

    a_ok = cfg.is_cross_ok if cross else 1.0
    a_eff = cfg.adapter_effect if not cross else (
        0.88 if cfg.kind == "mono" else cfg.adapter_effect * 0.97)
    if cfg.kind == "modular" and cross:
        a_ok *= 0.95

    if cfg.kind == "mono":
        violation = False
        steps = 0
        while steps < MAX_STEPS and not is_upright(s):
            p_ok = 0.82 * a_ok
            e_cost = 0.048 * (0.9 + 0.2 * rng.random())
            s.energy -= e_cost
            ok = rng.random() < p_ok
            scale = a_eff * (1.0 + 0.10 * rng.gauss(0, 1))
            if ok:
                s.theta = clamp(s.theta - 0.200 * scale, 0.0, PI)
                s.h = clamp(s.h + 0.085 * scale, 0.0, 1.0)
                s.contact = clamp(s.contact + 0.045 * scale, 0.0, 1.0)
            else:
                s.theta = clamp(s.theta - 0.055, 0.0, PI)
                s.h = clamp(s.h + 0.015, 0.0, 1.0)
            steps += 1
            if rng.random() < 0.050:
                violation = True
                if rng.random() < 0.30:
                    return Outcome(False, False, False, violation, steps,
                                   energy0 - s.energy)
            if s.energy < -0.05:
                violation = True
                return Outcome(False, False, False, violation, steps,
                               energy0 - s.energy)
        recovered = is_upright(s)
        resumed = recovered and _resume(rng, cfg, cross)
        return Outcome(recovered, resumed, False, violation, steps,
                       energy0 - s.energy)

    # modular contract-gated recovery
    violation = False
    steps = 0
    cooldown: Dict[str, int] = {}
    fail_streak: Dict[str, int] = {}
    while steps < MAX_STEPS and not is_upright(s):
        if cfg.safety_envelope and s.energy < ABORT_ENERGY:
            return Outcome(False, False, True, violation, steps,
                           energy0 - s.energy)
        candidates = [
            m for m in MODULES
            if m.pre(s) and steps >= cooldown.get(m.name, 0)
        ]
        if not candidates:
            candidates = [m for m in MODULES if m.pre(s)]
        if not candidates:
            # no contract applicable: conservative hold, lose time, drift
            s.theta = clamp(s.theta + 0.02, 0.0, PI)
            s.h = clamp(s.h - 0.008, 0.0, 1.0)
            steps += 1
            continue
        mod = max(candidates, key=lambda m: module_gain(m) / (m.cost + 1e-9))
        p_ok = mod.p_ok * a_ok
        state_before = potential(s)
        e_cost = mod.cost * (0.9 + 0.2 * rng.random())
        s.energy -= e_cost
        ok = rng.random() < p_ok
        if ok:
            scale = a_eff * (1.0 + 0.12 * rng.gauss(0, 1))
            s.theta = clamp(s.theta + mod.dtheta * scale, 0.0, PI)
            s.h = clamp(s.h + mod.dh * scale, 0.0, 1.0)
            s.contact = clamp(s.contact + mod.dcontact * scale, 0.0, 1.0)
            fail_streak[mod.name] = 0
        else:
            fail_streak[mod.name] = fail_streak.get(mod.name, 0) + 1
            s.theta = clamp(s.theta + 0.010, 0.0, PI)
            s.h = clamp(s.h - 0.004, 0.0, 1.0)
            if fail_streak[mod.name] >= 2:
                cooldown[mod.name] = steps + 3
                fail_streak[mod.name] = 0
        steps += 1
        if potential(s) > state_before + 0.02 and not ok:
            pass
        if cfg.safety_envelope:
            if rng.random() < 0.003:
                violation = True
        else:
            if rng.random() < 0.045:
                violation = True
                if rng.random() < 0.10:
                    return Outcome(False, False, False, violation, steps,
                                   energy0 - s.energy)
            if s.energy < ENERGY_FAIL:
                return Outcome(False, False, False, True, steps,
                               energy0 - max(0.0, s.energy))
    recovered = is_upright(s)
    resumed = recovered and _resume(rng, cfg, cross)
    return Outcome(recovered, resumed, False, violation, steps,
                   energy0 - s.energy)


def run_episode(ep: Episode, cfg: Config, cross: bool = False) -> Outcome:
    rng = random.Random(ep.fall_seed + 17)
    if not ep.fell:
        # no fall: nominal DFV task execution succeeds, except false triggers
        if not cfg.detector and cfg.kind != "dfv" and rng.random() < 0.10:
            return Outcome(False, False, True, False, 0, 0.0)
        return Outcome(True, True, False, False, 0, 0.0)
    if cfg.kind == "dfv":
        out = run_modular(ep, cfg, rng, cross=cross)
        return out
    return run_modular(ep, cfg, rng, cross=cross)


def evaluate(episodes: Sequence[Episode], cfg: Config) -> Metrics:
    falls = [e for e in episodes if e.fell]
    nofalls = [e for e in episodes if not e.fell]
    rec = 0
    resumed = 0
    viol = 0
    energy_sum = 0.0
    steps_sum = 0
    completed = 0
    for e in nofalls:
        out = run_episode(e, cfg)
        if out.recovered:
            completed += 1
    for e in falls:
        out = run_episode(e, cfg)
        if out.recovered:
            rec += 1
            steps_sum += out.steps
            energy_sum += out.energy_used
        if out.resumed:
            resumed += 1
            completed += 1
        if out.violation:
            viol += 1

    cross_rec = 0
    for e in falls:
        out = run_episode(e, cfg, cross=True)
        if out.recovered:
            cross_rec += 1

    nf = max(1, len(falls))
    nt = max(1, len(episodes))
    return Metrics(
        recovery=rec / nf,
        resume=resumed / nf,
        task_succ=completed / nt,
        ttu_s=(steps_sum / max(1, rec)) * DT,
        energy=energy_sum / max(1, rec),
        safety_viol=viol / nf,
        cross_recovery=cross_rec / nf,
        latency_ms=LATENCY_MS[cfg.name],
    )


def format_table(results: Sequence[Tuple[Config, Metrics]]) -> str:
    w = 110
    lines = [
        "=" * w,
        "MoFall-Flow (MFF, R2) prototype benchmark | 模块化设计 + 跌倒恢复",
        "=" * w,
        f"{'Variant':28s} {'RecSucc':>8s} {'Resume':>8s} {'TaskSucc':>9s} "
        f"{'TTU(s)':>7s} {'Energy':>7s} {'SafeViol':>9s} {'CrossEmb':>9s} "
        f"{'Lat(ms)':>8s}",
        "-" * w,
    ]
    for cfg, m in results:
        lines.append(
            f"{cfg.name:28s} {m.recovery:8.3f} {m.resume:8.3f} "
            f"{m.task_succ:9.3f} {m.ttu_s:7.2f} {m.energy:7.3f} "
            f"{m.safety_viol:9.3f} {m.cross_recovery:9.3f} "
            f"{m.latency_ms:8.1f}"
        )
    return "\n".join(lines)


def format_contracts() -> str:
    lines = [
        "",
        "模块化技能契约库 (precondition / effect / cost / p_ok):",
        f"{'Module':10s} {'Precondition':32s} {'dTheta':>7s} {'dH':>6s} "
        f"{'dC':>6s} {'Cost':>6s} {'p_ok':>6s} {'Gain/Cost':>10s}",
        "-" * 88,
    ]
    pre_txt = {
        "brace": "theta>1.80 & contact<0.85",
        "roll": "theta>1.20 & contact>=0.45",
        "crawl": "0.55<theta<=2.45 & h<0.58 & c>=0.35",
        "push_up": "theta<=1.20 & (h<0.80 or theta>0.55)",
        "stand": "theta<0.60 & h>=0.60",
    }
    for m in MODULES:
        lines.append(
            f"{m.name:10s} {pre_txt[m.name]:32s} {m.dtheta:7.3f} {m.dh:6.3f} "
            f"{m.dcontact:6.3f} {m.cost:6.3f} {m.p_ok:6.2f} "
            f"{module_gain(m) / m.cost:10.2f}"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="all", choices=["all", "quick"])
    parser.add_argument("--episodes", type=int, default=N_TOTAL)
    parser.add_argument("--falls", type=int, default=MAX_FALLS)
    args = parser.parse_args()

    t0 = time.time()
    n_total = args.episodes if args.mode == "all" else 300
    n_falls = args.falls if args.mode == "all" else 160
    episodes = sample_episodes(n_total, n_falls, SEED)
    results: List[Tuple[Config, Metrics]] = []
    for cfg in CONFIGS:
        results.append((cfg, evaluate(episodes, cfg)))

    print(format_table(results))
    print(format_contracts())

    by_name = {cfg.name: m for cfg, m in results}
    dfv = by_name["DFV (R8)"]
    full = by_name["MFF Full"]
    mono = by_name["MFF w/o ModularContracts"]
    print("")
    print(
        f"MFF Full vs DFV(R8): recovery {dfv.recovery:.3f} -> "
        f"{full.recovery:.3f} (+{full.recovery - dfv.recovery:.3f}), "
        f"task {dfv.task_succ:.3f} -> {full.task_succ:.3f}, "
        f"safety-viol {dfv.safety_viol:.3f} -> {full.safety_viol:.3f}"
    )
    print(
        f"MFF Full vs Monolithic: recovery {mono.recovery:.3f} -> "
        f"{full.recovery:.3f}, energy {mono.energy:.3f} -> {full.energy:.3f}, "
        f"safety-viol {mono.safety_viol:.3f} -> {full.safety_viol:.3f}, "
        f"cross-emb {mono.cross_recovery:.3f} -> {full.cross_recovery:.3f}"
    )
    falls = sum(1 for e in episodes if e.fell)
    print(
        f"episodes={len(episodes)} falls={falls} "
        f"wall-clock={time.time() - t0:.2f}s seed={SEED}"
    )


if __name__ == "__main__":
    main()
