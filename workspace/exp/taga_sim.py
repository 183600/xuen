#!/usr/bin/env python3
"""Mechanism-level simulation for GFA-FedDHAS 2.9 (TAGA).

This is a toy 4-zone thermal plant used only to validate the coupling between
distribution-shift detection, budgeted teleoperation, delayed residual
transport, and anchored test-time adaptation.  It is not a hardware study.
"""

import json
from pathlib import Path

import numpy as np

M = 4
H = 120
K_AMB = 0.05
COOL_SCALE = 0.24
T_SAFE = 28.7
T_LOW = 20.0
T_SET = 25.0
ACTIONS = np.array([0.0, 1.0, 2.0, 3.0])

SOURCE_DOMAIN = dict(
    eta=1.0, tamb=25.0, load_mean=0.34, load_sd=0.10,
    bias=0.0, sensor_sd=0.10, t_init=(26.0, 27.5),
)
TARGET_DOMAIN = dict(
    eta=0.8, tamb=28.0, load_mean=0.42, load_sd=0.15,
    bias=-3.2, sensor_sd=0.20, t_init=(27.5, 29.0),
)


def operator_continuous_action(temp, load_mean, eta, tamb):
    need = temp + load_mean + K_AMB * (tamb - temp) - T_SET
    return need / (eta * COOL_SCALE)


def train_source_policy(seed=1, n_episodes=80):
    rng = np.random.default_rng(seed)
    p = SOURCE_DOMAIN
    features, targets = [], []
    for _ in range(n_episodes):
        temp = rng.uniform(*p["t_init"], M)
        prev_obs = None
        for _ in range(H):
            load = np.clip(rng.normal(p["load_mean"], p["load_sd"], M), 0.0, None)
            obs = temp + p["bias"] + rng.normal(0.0, p["sensor_sd"], M)
            if prev_obs is None:
                prev_obs = obs.copy()
            action_cont = (
                temp + load + K_AMB * (p["tamb"] - temp) - T_SET
            ) / (p["eta"] * COOL_SCALE)
            for m in range(M):
                features.append([1.0, obs[m] - 25.0, obs[m] - prev_obs[m]])
                targets.append(action_cont[m])
            prev_obs = obs.copy()
            action = np.clip(np.round(action_cont), 0, 3).astype(int)
            temp = (
                temp + load - p["eta"] * COOL_SCALE * ACTIONS[action]
                - K_AMB * (temp - p["tamb"])
                + rng.normal(0.0, 0.06, M)
            )
    features = np.asarray(features)
    targets = np.asarray(targets)
    theta = np.linalg.solve(
        features.T @ features + 1e-3 * np.eye(features.shape[1]),
        features.T @ targets,
    )
    z = features[:, 1:]
    mean = z.mean(axis=0)
    inv_cov = np.linalg.inv(np.cov(z.T) + 1e-4 * np.eye(z.shape[1]))
    dist = np.sqrt(np.einsum("ij,jk,ik->i", z - mean, inv_cov, z - mean))
    return {
        "theta": theta,
        "mean": mean,
        "inv_cov": inv_cov,
        "q95": float(np.quantile(dist, 0.95)),
        "median": float(np.median(dist)),
    }


SOURCE = train_source_policy()


class TagaSim:
    def __init__(self, seed, mode, budget_frac=0.10, max_delay=4,
                 dropout=0.15, lr=0.60, trust_radius=4.5):
        self.rng = np.random.default_rng(seed)
        self.p = TARGET_DOMAIN
        self.temp = self.rng.uniform(*self.p["t_init"], M)
        self.prev_obs = None
        self.mode = mode
        self.theta_0 = SOURCE["theta"].copy()
        self.theta = SOURCE["theta"].copy()
        self.mean = SOURCE["mean"]
        self.inv_cov = SOURCE["inv_cov"]
        self.q95 = SOURCE["q95"]
        self.median = SOURCE["median"]
        self.budget = int(round(budget_frac * H))
        self.requests = 0
        self.n_delivered = 0
        self.queue = []
        self.teleop_steps = 0
        self.max_delay = max_delay
        self.dropout = dropout
        self.lr = lr
        self.trust_radius = trust_radius
        self.ema_residual = 1.0

    def shift_score(self, obs, delta):
        z = np.column_stack([obs - 25.0, delta])
        dist = np.sqrt(
            np.einsum("ij,jk,ik->i", z - self.mean, self.inv_cov, z - self.mean)
        )
        scale = 0.5 * self.median + 1e-6
        return float(np.mean(1.0 / (1.0 + np.exp(-(dist - self.q95) / scale))))

    def step(self, t):
        rng = self.rng
        mode = self.mode
        p = self.p
        load = np.clip(rng.normal(p["load_mean"], p["load_sd"], M), 0.0, None)
        obs = self.temp + p["bias"] + rng.normal(0.0, p["sensor_sd"], M)
        if self.prev_obs is None:
            self.prev_obs = obs.copy()
        delta = obs - self.prev_obs
        x = np.column_stack([np.ones(M), obs - 25.0, delta])
        a_now = np.clip(x @ self.theta, 0.0, 3.0)

        uncertainty = 1.0 / np.sqrt(1.0 + 0.5 * self.n_delivered)
        shift = self.shift_score(obs, delta)
        if mode in ("teleop_raw", "teleop_resid"):
            request = True
        elif mode in ("taga", "taga_noadapt"):
            request = (
                self.requests < self.budget
                and len(self.queue) < 1
                and shift > 0.5
                and uncertainty > 0.30
                and self.ema_residual > 0.15
            )
        else:
            request = False

        if request:
            self.requests += 1
            desired = np.clip(
                operator_continuous_action(
                    self.temp, p["load_mean"], p["eta"], p["tamb"]
                ),
                0.0, 3.0,
            )
            residual = desired - a_now
            delay = int(rng.integers(1, self.max_delay + 1))
            if rng.random() >= self.dropout:
                self.queue.append((t + delay, residual, desired.copy()))

        due = [item for item in self.queue if item[0] <= t]
        self.queue = [item for item in self.queue if item[0] > t]
        aligned = None
        if due:
            _, residual, desired = due[-1]
            self.n_delivered += 1
            if mode == "teleop_raw":
                aligned = desired
            else:
                aligned = np.clip(a_now + residual, 0.0, 3.0)
            if mode == "taga":
                self.ema_residual = (
                    0.7 * self.ema_residual
                    + 0.3 * float(np.mean(np.abs(aligned - a_now)))
                )
                pred = x @ self.theta
                denom = np.sum(x * x, axis=1) + 0.25
                step_w = self.lr * (aligned - pred) / denom
                self.theta = self.theta + (x * step_w[:, None]).mean(axis=0)
                diff = self.theta - self.theta_0
                norm = np.linalg.norm(diff)
                if norm > self.trust_radius:
                    self.theta = self.theta_0 + diff * (self.trust_radius / norm)

        if aligned is not None:
            alpha = 1.0 if mode in ("teleop_raw", "teleop_resid") else 0.8
            action_cont = (1.0 - alpha) * a_now + alpha * aligned
            self.teleop_steps += 1
        else:
            action_cont = a_now
        action = np.clip(np.round(action_cont), 0, 3).astype(int)
        self.prev_obs = obs.copy()
        next_temp = (
            self.temp + load - p["eta"] * COOL_SCALE * ACTIONS[action]
            - K_AMB * (self.temp - p["tamb"])
            + rng.normal(0.0, 0.06, M)
        )
        violation = int(np.sum(next_temp > T_SAFE))
        comfort = int(np.sum((next_temp >= T_LOW) & (next_temp <= T_SAFE)))
        energy = float(np.sum(ACTIONS[action]))
        self.temp = next_temp
        return violation, comfort, energy


def evaluate(mode, seeds, n_episodes, **kwargs):
    rows = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        violation = comfort = 0
        energy = 0.0
        teleop_steps = requests = 0
        total = 0
        for _ in range(n_episodes):
            sim = TagaSim(
                int(rng.integers(0, 2**31 - 1)), mode, **kwargs
            )
            for t in range(H):
                v, c, e = sim.step(t)
                violation += v
                comfort += c
                energy += e
                total += M
            teleop_steps += sim.teleop_steps
            requests += sim.requests
        rows.append([
            violation / total,
            comfort / total,
            energy / total,
            teleop_steps / (n_episodes * H),
            requests / (n_episodes * H),
        ])
    arr = np.asarray(rows)
    names = [
        "violation_rate", "comfort_rate", "energy_per_zone_step",
        "teleop_exec_rate", "teleop_request_rate",
    ]
    return {
        "mean": {n: float(arr[:, i].mean()) for i, n in enumerate(names)},
        "std": {n: float(arr[:, i].std()) for i, n in enumerate(names)},
    }


def main():
    seeds = [11, 23, 37, 51, 73]
    n_episodes = 60
    modes = [
        "source", "teleop_raw", "teleop_resid", "taga_noadapt", "taga",
    ]
    main_results = {
        mode: evaluate(mode, seeds, n_episodes) for mode in modes
    }

    budget_sweep = {}
    for frac in (0.0, 0.05, 0.10, 0.20):
        budget_sweep[f"{frac:.2f}"] = evaluate(
            "taga", seeds, n_episodes, budget_frac=frac
        )

    delay_sweep = {}
    for max_delay in (1, 2, 4, 6):
        delay_sweep[str(max_delay)] = {
            "taga": evaluate(
                "taga", seeds, n_episodes, max_delay=max_delay
            ),
            "teleop_raw": evaluate(
                "teleop_raw", seeds, n_episodes, max_delay=max_delay
            ),
        }

    result = {
        "config": {
            "M": M, "H": H, "seeds": seeds, "n_episodes_per_seed": n_episodes,
            "temperature_safe": T_SAFE,
            "source_domain": SOURCE_DOMAIN,
            "target_domain": TARGET_DOMAIN,
            "budget_fraction_default": 0.10,
            "max_delay_default": 4,
            "dropout": 0.15,
            "lr": 0.60,
            "trust_radius": 4.5,
        },
        "main": main_results,
        "budget_sweep": budget_sweep,
        "delay_sweep": delay_sweep,
    }
    out = Path(__file__).with_name("taga_results.json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["main"], indent=2))


if __name__ == "__main__":
    main()
