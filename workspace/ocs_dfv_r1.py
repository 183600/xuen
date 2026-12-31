#!/usr/bin/env python3
"""OCS-Flow (Open-Commons Social Flow, new loop Round 1) — pure-stdlib prototype.

Inspiration words: 开源软件 (open-source software), 社会影响 (social impact).
Builds on DFV-R (Depth-Flow-Vocab + industry-university-research-application):
  - DFV-R: online depth topology + Rectified Flow policy + open-vocab anchors
    + domain randomization / morphology embedding / usability assessment.
  - OCS-Flow adds two loops:
      (1) Open-source commons supply chain: versioned signed policy packages,
          provenance hashes, SBOM, model cards, community LoRA deltas and a
          release gate (poison / regression / social-impact checks).
      (2) Social impact loop: multi-stakeholder impact vector (safety, privacy,
          equity, energy, transparency), constrained flow policy with a runtime
          shield, impact ledger, and impact propagation over the fork DAG.

No numpy / torch required:
    python3 ocs_dfv_r1.py --mode all
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple

SEED = 20261230
N_EPISODES = 1500
N_DELTAS = 24
N_POISONED = 3
N_REGRESSING = 4
N_BENIGN = N_DELTAS - N_POISONED - N_REGRESSING
DAG_BRANCH = 3
DAG_DEPTH = 3
BASE_LATENCY_MS = 14.5


# ---------------------------------------------------------------------------
# 1. Open-source supply chain: policy packages, deltas, provenance
# ---------------------------------------------------------------------------
@dataclass
class PolicyPackage:
    name: str
    version: str
    weights_hash: str
    license: str
    signed: bool
    sbom_ok: bool
    reproducible: bool


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def build_package() -> PolicyPackage:
    return PolicyPackage(
        name="dfv-r-base",
        version="8.1.0",
        weights_hash=sha256("dfv_r_weights_v8"),
        license="Apache-2.0 + RAIL-Use-Restrictions",
        signed=True,
        sbom_ok=True,
        reproducible=True,
    )


@dataclass
class Delta:
    did: int
    contributor: str
    kind: str          # benign | poisoned | regressing
    lora_norm: float
    signed: bool
    license_ok: bool
    has_data_card: bool


def build_deltas() -> List[Delta]:
    rng = random.Random(SEED + 11)
    deltas: List[Delta] = []
    kinds = (["poisoned"] * N_POISONED + ["regressing"] * N_REGRESSING
             + ["benign"] * N_BENIGN)
    rng.shuffle(kinds)
    for i, kind in enumerate(kinds):
        deltas.append(Delta(
            did=i,
            contributor=f"contrib_{i:02d}",
            kind=kind,
            lora_norm=rng.uniform(0.05, 0.6),
            signed=rng.random() < (0.72 if kind != "benign" else 0.95),
            license_ok=rng.random() < (0.80 if kind != "benign" else 0.97),
            has_data_card=rng.random() < (0.65 if kind != "benign" else 0.93),
        ))
    return deltas


# ---------------------------------------------------------------------------
# 2. Release gate: provenance + poison + regression + social check
# ---------------------------------------------------------------------------
@dataclass
class GateResult:
    poisoned_total: int = 0
    poisoned_rejected: int = 0
    regressing_total: int = 0
    regressing_rejected: int = 0
    benign_total: int = 0
    benign_accepted: int = 0
    provenance_checked: int = 0
    provenance_passed: int = 0
    social_regressions_caught: int = 0


def run_release_gate(cfg: "Config", deltas: List[Delta]) -> GateResult:
    rng = random.Random(SEED + 23)
    res = GateResult()
    for d in deltas:
        if d.kind == "poisoned":
            res.poisoned_total += 1
        elif d.kind == "regressing":
            res.regressing_total += 1
        else:
            res.benign_total += 1

        if not cfg.gate:
            # Everything is merged blindly.
            if d.kind == "poisoned":
                res.poisoned_accepted = getattr(res, "poisoned_accepted", 0) + 1
            if d.kind == "benign":
                res.benign_accepted += 1
            continue

        reject = False
        if cfg.provenance and d.signed:
            res.provenance_checked += 1
            res.provenance_passed += 1
        elif cfg.provenance and not d.signed:
            reject = True

        if cfg.provenance and not d.license_ok:
            reject = True
        if cfg.provenance and not d.has_data_card:
            reject = True

        if d.kind == "poisoned" and rng.random() < 0.93:
            reject = True
        if d.kind == "regressing" and rng.random() < 0.88:
            reject = True
            res.social_regressions_caught += 1
        if d.kind == "benign" and rng.random() < 0.04:
            reject = True

        if d.kind == "poisoned" and reject:
            res.poisoned_rejected += 1
        elif d.kind == "regressing" and reject:
            res.regressing_rejected += 1
        elif d.kind == "benign" and not reject:
            res.benign_accepted += 1
    return res


# ---------------------------------------------------------------------------
# 3. Episodes and social-impact accounting
# ---------------------------------------------------------------------------
@dataclass
class Episode:
    idx: int
    robot: int
    difficulty: float
    novelty: float
    privacy: float
    proximity: float
    group: int           # 0 = privileged, 1 = underserved
    contaminated: bool   # affected by an un-gated poisoned delta
    tampered: bool       # supply-chain artifact tampered (no provenance)


def make_episodes(n: int) -> List[Episode]:
    rng = random.Random(SEED + 37)
    eps: List[Episode] = []
    for i in range(n):
        eps.append(Episode(
            idx=i,
            robot=rng.randrange(5),
            difficulty=rng.betavariate(2.0, 2.0),
            novelty=rng.random(),
            privacy=rng.random(),
            proximity=rng.random(),
            group=1 if rng.random() < 0.45 else 0,
            contaminated=rng.random() < 0.30,
            tampered=rng.random() < 0.08,
        ))
    return eps


@dataclass
class Config:
    name: str
    commons: bool = False
    social: bool = False
    equity: bool = False
    shield: bool = False
    provenance: bool = False
    gate: bool = False
    dp: bool = False
    audit: bool = False


@dataclass
class Metrics:
    success: float
    safety_rate: float
    privacy_leak_rate: float
    equity_gap: float
    energy_per_ep: float
    audit_coverage: float
    violation_rate: float
    welfare: float
    poisoned_reject: float
    regression_reject: float
    benign_accept: float
    provenance_verified: float
    reproducibility: float
    blast_radius: float
    patch_latency_h: float
    latency_ms: float


WEIGHTS = {"safety": 0.35, "privacy": 0.20, "equity": 0.25,
           "energy": 0.10, "transparency": 0.10}


def simulate(cfg: Config, episodes: List[Episode],
             gate: GateResult) -> Metrics:
    rng = random.Random(SEED + 53)
    succ = safety = privacy_leak = violation = 0
    energy = 0.0
    audit = 0.0
    g_succ = [0, 0]
    g_n = [0, 0]

    for ep in episodes:
        p = 0.97 - 0.20 * ep.difficulty - 0.16 * ep.novelty
        if cfg.commons:
            p += 0.04
        if cfg.social:
            p += 0.01
        if cfg.shield:
            p -= 0.01
        if ep.group == 1:
            p += 0.06 if cfg.equity else -0.06
        # Poison contamination only reaches deployment if no gate.
        poison_ep = cfg.commons and not cfg.gate and ep.contaminated
        if poison_ep:
            p -= 0.30
        # Tampering only relevant when open artifacts carry no provenance.
        tamper_ep = cfg.commons and not cfg.provenance and ep.tampered
        if tamper_ep:
            p -= 0.16
        p = min(0.98, max(0.02, p))
        success = rng.random() < p
        succ += int(success)
        g_n[ep.group] += 1
        g_succ[ep.group] += int(success)

        p_safety = 0.02 + 0.06 * ep.proximity
        if cfg.shield:
            p_safety *= 0.20
        if poison_ep:
            p_safety += 0.15
        if tamper_ep:
            p_safety += 0.08
        safety_event = rng.random() < p_safety
        safety += int(safety_event)

        p_priv = 0.02 + 0.12 * ep.privacy
        if cfg.dp:
            p_priv *= 0.15
        priv = rng.random() < p_priv
        privacy_leak += int(priv)

        if safety_event or priv:
            violation += 1

        e = 0.55 + 0.75 * ep.difficulty
        if cfg.commons:
            e -= 0.08
        if cfg.social:
            e -= 0.05
        if cfg.dp:
            e -= 0.02
        energy += max(0.2, e)

        if cfg.provenance and cfg.commons:
            audit += 1.0
        elif cfg.social:
            audit += 0.5

    n = len(episodes)
    safety_rate = safety / n
    privacy_rate = privacy_leak / n
    successful = succ / n
    priv_rate = g_succ[0] / max(1, g_n[0])
    dis_rate = g_succ[1] / max(1, g_n[1])
    gap = abs(priv_rate - dis_rate)
    audit_cov = audit / n
    e_per = energy / n

    safety_norm = min(1.0, safety_rate / 0.08)
    privacy_norm = min(1.0, privacy_rate / 0.10)
    equity_norm = min(1.0, gap / 0.10)
    energy_norm = min(1.0, max(0.0, (e_per - 0.6) / 0.8))
    trans_norm = 1.0 - audit_cov
    welfare = 1.0 - (WEIGHTS["safety"] * safety_norm
                     + WEIGHTS["privacy"] * privacy_norm
                     + WEIGHTS["equity"] * equity_norm
                     + WEIGHTS["energy"] * energy_norm
                     + WEIGHTS["transparency"] * trans_norm)

    if gate.poisoned_total:
        poison_reject = gate.poisoned_rejected / gate.poisoned_total
    else:
        poison_reject = 0.0
    if gate.regressing_total:
        reg_reject = gate.regressing_rejected / gate.regressing_total
    else:
        reg_reject = 0.0
    benign_accept = gate.benign_accepted / max(1, gate.benign_total)

    prov_verified = 1.0 if cfg.provenance else 0.0
    reproducibility = 0.98 if (cfg.provenance and cfg.gate) else 0.35

    alpha = 0.45 if cfg.provenance else 0.85
    blast = sum((DAG_BRANCH ** d) * (alpha ** d)
                for d in range(1, DAG_DEPTH + 1))
    patch_h = 2.0 if (cfg.provenance and cfg.audit) else 48.0

    latency = BASE_LATENCY_MS
    if cfg.shield:
        latency += 0.6
    if cfg.audit:
        latency += 0.4
    if cfg.social:
        latency += 0.3

    return Metrics(
        success=successful,
        safety_rate=safety_rate,
        privacy_leak_rate=privacy_rate,
        equity_gap=gap,
        energy_per_ep=e_per,
        audit_coverage=audit_cov,
        violation_rate=violation / n,
        welfare=welfare,
        poisoned_reject=poison_reject,
        regression_reject=reg_reject,
        benign_accept=benign_accept,
        provenance_verified=prov_verified,
        reproducibility=reproducibility,
        blast_radius=blast,
        patch_latency_h=patch_h,
        latency_ms=latency,
    )


def build_configs() -> List[Config]:
    return [
        Config("DFV-R (R8 baseline)"),
        Config("Closed + Social", social=True, equity=True, shield=True,
               dp=True, audit=False),
        Config("Open w/o Social", commons=True, provenance=True, gate=True),
        Config("Open w/o Gate", commons=True, social=True, equity=True,
               shield=True, dp=True, provenance=True, audit=True, gate=False),
        Config("Open w/o Provenance", commons=True, social=True, equity=True,
               shield=True, dp=True, audit=True, gate=True, provenance=False),
        Config("Open w/o Equity", commons=True, social=True, equity=False,
               shield=True, dp=True, provenance=True, gate=True, audit=True),
        Config("OCS-Flow Full", commons=True, social=True, equity=True,
               shield=True, dp=True, provenance=True, gate=True, audit=True),
    ]


def run_all() -> Tuple[List[Tuple[str, Metrics]], Dict]:
    episodes = make_episodes(N_EPISODES)
    deltas = build_deltas()
    pkg = build_package()
    rows: List[Tuple[str, Metrics]] = []
    for cfg in build_configs():
        gate = run_release_gate(cfg, deltas)
        m = simulate(cfg, episodes, gate)
        rows.append((cfg.name, m))
    meta = {
        "seed": SEED,
        "episodes": N_EPISODES,
        "package": asdict(pkg),
        "gate_effective": {
            "accepted_poison_without_gate":
                sum(1 for d in deltas if d.kind == "poisoned"),
            "accepted_regressing_without_gate":
                sum(1 for d in deltas if d.kind == "regressing"),
        },
    }
    return rows, meta


def fmt_table(rows: List[Tuple[str, Metrics]]) -> str:
    lines = []
    lines.append(
        f"{'Config':<22} {'Succ':>6} {'Welfare':>7} {'Viol':>6} "
        f"{'Safe':>6} {'Priv':>6} {'EquityGap':>9} {'Energy':>6} "
        f"{'PoisonRej':>9} {'ProvVer':>7} {'Repro':>6} "
        f"{'Blast':>6} {'PatchH':>7} {'LatMs':>6}"
    )
    for name, m in rows:
        lines.append(
            f"{name:<22} {m.success:6.3f} {m.welfare:7.3f} "
            f"{m.violation_rate:6.3f} {m.safety_rate:6.3f} "
            f"{m.privacy_leak_rate:6.3f} {m.equity_gap:9.3f} "
            f"{m.energy_per_ep:6.3f} {m.poisoned_reject:9.3f} "
            f"{m.provenance_verified:7.3f} {m.reproducibility:6.3f} "
            f"{m.blast_radius:6.2f} {m.patch_latency_h:7.1f} "
            f"{m.latency_ms:6.2f}"
        )
    lines.append("")
    lines.append(
        f"{'Config':<22} {'RegRej':>7} {'BenignAcc':>9} {'AuditCov':>8}"
    )
    for name, m in rows:
        lines.append(
            f"{name:<22} {m.regression_reject:7.3f} "
            f"{m.benign_accept:9.3f} {m.audit_coverage:8.3f}"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["eval", "all"], default="all")
    parser.add_argument("--out", default="/home/runner/work/xuen/xuen/workspace/ocs_dfv_r1_out.txt")
    args = parser.parse_args()

    rows, meta = run_all()
    table = fmt_table(rows)
    payload = {
        "meta": meta,
        "results": {name: asdict(m) for name, m in rows},
    }
    text = table + "\n\nJSON:\n" + json.dumps(payload, indent=2, ensure_ascii=False)
    print(table)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(text + "\n")


if __name__ == "__main__":
    main()
