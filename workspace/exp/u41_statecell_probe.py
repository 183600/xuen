#!/usr/bin/env python3
"""U41 offline probe: interleaving non-interference of shared-backend policy state.

This is a toy method-validation probe (not an official benchmark result). It
implements the four state-leak bug classes we expect when N ports share one
model/backend, then checks whether an episode-generation StateCell removes them
under random interleavings.

Run: python3 u41_statecell_probe.py
"""
import json
import os
import random
from dataclasses import dataclass, field

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "u41_statecell_probe_results.json")
BUG_CLASSES = ["B1_shared_history", "B2_global_reset",
               "B3_shared_rng", "B4_stale_worker", "ALL"]
N_PORTS = [2, 4, 8]
EPISODES = 2
STEPS = 16
TRIALS = 12


@dataclass
class Cell:
    gen: int = 0
    history: list = field(default_factory=list)
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(0))
    stale_pending: float = 0.0
    stale_due: int = -1


class SharedPolicy:
    """Toy policy shared across ports; flags choose which isolation bugs exist.

    With all flags False (fixed StateCell mode), mutable state is keyed by
    (port, generation), reset increments only the target port generation, RNG
    is per-cell, and stale-generation writes are dropped.
    """
    def __init__(self, bug: str, port_ids, seed: int = 20261216):
        self.bug = bug
        self.fixed = bug == "FIXED"
        self.port_ids = list(port_ids)
        self._gen = {p: 0 for p in port_ids}
        self._cells = {(p, 0): Cell(gen=0, rng=np.random.default_rng(seed + 1009 * hash(p) % 100000)) for p in port_ids}
        self._global_hist = []
        self._global_rng = np.random.default_rng(seed)
        self._pending = []  # B4: global delayed stale writes (port, value, due_tick)
        self._tick = 0

    def _cell(self, port):
        g = self._gen[port]
        key = (port, g)
        if key not in self._cells:
            # deterministic per-(port,gen) seed for reproducible episodes
            s = (hash(port) & 0xFFFF) * 131 + g * 17 + 20261216
            self._cells[key] = Cell(gen=g, rng=np.random.default_rng(s))
        return self._cells[key]

    def reset(self, port):
        if self.fixed:
            self._gen[port] += 1
            self._cell(port)
            return
        if self.bug in ("B2_global_reset", "ALL"):
            for p in self.port_ids:
                self._gen[p] += 1
                self._cell(p)
        else:
            self._gen[port] += 1
            self._cell(port)

    def get_action(self, port, obs_vec):
        # observation is a simple state-independent vector, action depends on
        # mutable episode state so leakage is observable.
        cell = self._cell(port)
        if self.fixed or self.bug not in ("B1_shared_history", "ALL"):
            hist = cell.history
        else:
            hist = self._global_hist  # B1: history shared by all ports
            cell.history = hist

        # B4: drain delayed writes from the shared background worker. In the
        # buggy system a write scheduled in an old episode/generation is applied
        # to whatever cell the port is in now (even after reset), and scheduling
        # is on the shared global tick so concurrent ports perturb each other.
        if (not self.fixed) and self.bug in ("B4_stale_worker", "ALL"):
            still = []
            for q, val, due in self._pending:
                if due <= self._tick:
                    hist.append([val, 0.0, 0.0])
                else:
                    still.append((q, val, due))
            self._pending = still

        hist.append([float(obs_vec[0]), float(obs_vec[1]), float(obs_vec[2])])
        if len(hist) > 4:
            del hist[:len(hist) - 4]
        mean = np.mean(np.asarray(hist[-4:], dtype=np.float64), axis=0)

        if self.fixed or self.bug not in ("B3_shared_rng", "ALL"):
            noise = cell.rng.normal(0.0, 0.01, size=3)
        else:
            noise = self._global_rng.normal(0.0, 0.01, size=3)

        action = np.round(mean + noise, 6)
        if (not self.fixed) and self.bug in ("B4_stale_worker", "ALL"):
            self._pending.append((port, 999.0, self._tick + 2))
        self._tick += 1
        return action


def solo_actions(port, episodes):
    rng = np.random.default_rng(7000 + port)
    policy = SharedPolicy("FIXED", [port])
    but_noise_rng = None  # use policy's own fixed mode for baseline structure
    # For solo baselines we use the *same* implementation as the tested system,
    # so each bug class is evaluated against its own solo behavior. A leak means
    # concurrency changed a port's action relative to that port running alone.
    return [policy]


def run_case(bug, port_ids, seed):
    """Return mean fraction of steps whose action differs from solo baseline."""
    # Build deterministic schedules of (port, gen, step, obs)
    rng = np.random.default_rng(seed)
    obs = {}
    for p in port_ids:
        for g in range(EPISODES):
            for t in range(STEPS):
                # port/gen unique signal, stable across schedules
                obs[(p, g, t)] = np.array([
                    (p + 1) * 10.0 + g,
                    np.sin(0.3 * t + 0.2 * p + g),
                    np.cos(0.17 * t + 0.1 * p + 0.7 * g),
                ])

    # Golden baseline: the same port run alone with the clean FIXED contract.
    # Any divergence under concurrency (or from a bug that also leaks solo) is
    # counted as a state-isolation violation.
    solo = {}
    for p in port_ids:
        pol = SharedPolicy("FIXED", [p])
        for g in range(EPISODES):
            pol.reset(p)
            for t in range(STEPS):
                solo[(p, g, t)] = pol.get_action(p, obs[(p, g, t)])

    # Concurrent run: random interleaving preserving per-port event order.
    pol = SharedPolicy(bug, port_ids) if bug != "FIXED" else SharedPolicy("FIXED", port_ids)
    events = []
    for p in port_ids:
        ev = []
        for g in range(EPISODES):
            ev.append(("reset", p, g, -1))
            for t in range(STEPS):
                ev.append(("act", p, g, t))
        events.append(ev)
    idx = [0] * len(port_ids)
    order = rng.permutation(len(port_ids) * EPISODES * (STEPS + 1))
    # simpler: repeatedly pick a random port with remaining events
    remain = {p: list(ev) for p, ev in zip(port_ids, events)}
    conc = {}
    ptr = [0] * len(port_ids)
    while any(remain[p] for p in port_ids):
        active = [p for p in port_ids if remain[p]]
        p = active[int(rng.integers(0, len(active)))]
        kind, pp, g, t = remain[p].pop(0)
        if kind == "reset":
            pol.reset(pp)
        else:
            conc[(pp, g, t)] = pol.get_action(pp, obs[(pp, g, t)])

    def different(a, b):
        return not np.array_equal(a, b)

    mismatches = 0
    total = 0
    per_port = {}
    for p in port_ids:
        m = 0
        n = 0
        for g in range(EPISODES):
            for t in range(STEPS):
                n += 1
                if different(solo[(p, g, t)], conc[(p, g, t)]):
                    m += 1
        per_port[p] = m / n
        mismatches += m
        total += n
    return mismatches / total, per_port


def main():
    results = {}
    for n in N_PORTS:
        ports = [8765 + i for i in range(n)]
        results[f"N={n}"] = {}
        for bug in ["FIXED"] + BUG_CLASSES:
            rates = []
            for k in range(TRIALS):
                rate, _ = run_case(bug, ports, seed=1000 * n + k)
                rates.append(rate)
            results[f"N={n}"][bug] = {
                "mean_leak_rate": round(float(np.mean(rates)), 4),
                "max_leak_rate": round(float(np.max(rates)), 4),
                "min_leak_rate": round(float(np.min(rates)), 4),
                "trials": TRIALS,
            }
    payload = {
        "probe": "U41 StateCell toy interleaving non-interference",
        "date": "2026-12-16",
        "toy_model": {
            "N_ports": N_PORTS, "episodes_per_port": EPISODES,
            "steps_per_episode": STEPS, "trials": TRIALS,
            "note": "Synthetic method-validation probe, not an official benchmark result.",
        },
        "results": results,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
