import numpy as np

RNG = np.random.default_rng(7)

BODIES = [
    {"name": "single_arm", "battery_wh": 26.0, "p_act": 24.0, "affinity": 0.10},
    {"name": "dual_arm", "battery_wh": 28.0, "p_act": 30.0, "affinity": 0.06},
    {"name": "mobile_base", "battery_wh": 30.0, "p_act": 34.0, "affinity": 0.02},
    {"name": "soft_hand", "battery_wh": 20.0, "p_act": 18.0, "affinity": -0.05},
    {"name": "quadruped", "battery_wh": 24.0, "p_act": 38.0, "affinity": 0.00},
]
N_VIEW = 4
STEPS_PER_TASK = 30
P_BASE = 4.5
P_PER_VIEW = 2.8


class EnergyModel:
    def __init__(self, battery_wh, p_act):
        self.capacity_j = battery_wh * 3600.0
        self.p_act = p_act

    def step_power(self, k_views, low_power=False):
        sense = P_BASE + P_PER_VIEW * k_views
        if low_power:
            sense *= 0.55
        return sense + self.p_act

    def task_energy_j(self, k_views, low_power=False):
        return self.step_power(k_views, low_power) * STEPS_PER_TASK


def view_gains(body_idx, task_idx, rng):
    base = 0.42 + 0.05 * np.sin(body_idx + task_idx)
    raw = rng.beta(2.0, 3.2, size=N_VIEW)
    return np.clip(base + 0.65 * raw - 0.18, 0.02, 0.95)


def info_from_views(gains, selected, consistency=0.0):
    if len(selected) == 0:
        return 0.0
    miss = 1.0
    for k in selected:
        g = gains[k] * (1.0 - 0.35 * consistency)
        miss *= (1.0 - np.clip(g, 0.0, 0.98))
    return 1.0 - miss


def select_views(gains, costs, policy, rng, budget=2.4):
    order = np.argsort(-gains)
    if policy == "single":
        return [int(order[0])]
    if policy == "fixed4":
        return [0, 1, 2, 3]
    if policy == "fixed2":
        return [int(order[0]), int(order[1])]
    if policy == "naive":
        return list(range(3))
    if policy == "random":
        k = int(rng.integers(1, N_VIEW + 1))
        return list(rng.choice(N_VIEW, size=k, replace=False))
    if policy == "adaptive":
        selected, spent = [], 0.0
        remaining = list(range(N_VIEW))
        while remaining and len(selected) < 4:
            best, best_score = None, -1.0
            cur = info_from_views(gains, selected)
            for k in remaining:
                cand = info_from_views(gains, selected + [k])
                gain = cand - cur
                score = gain / max(costs[k], 1e-3)
                if score > best_score:
                    best, best_score = k, score
            if best is None:
                break
            if len(selected) > 0 and best_score < 0.055:
                break
            if spent + costs[best] > budget and len(selected) >= 1:
                break
            selected.append(best)
            spent += costs[best]
            remaining.remove(best)
        return selected
    raise ValueError(policy)


CONFIGS = {
    "B0 DFV-SR (R1)": dict(policy="single", causal=0.0, consistency=0.0, energy_aware=False, distill=0.0),
    "B1 CFV-SR (R2)": dict(policy="single", causal=1.0, consistency=0.0, energy_aware=False, distill=1.0),
    "B2 CFV-SR + fixed4": dict(policy="fixed4", causal=1.0, consistency=0.0, energy_aware=False, distill=1.0),
    "B3 energy-unaware sel": dict(policy="naive", causal=1.0, consistency=0.0, energy_aware=False, distill=1.0),
    "B4 EMV w/o energy graph": dict(policy="adaptive", causal=1.0, consistency=1.0, energy_aware=False, distill=1.0),
    "B5 EMV w/o multi-view": dict(policy="adaptive", causal=1.0, consistency=0.0, energy_aware=True, distill=1.0),
    "B6 EMV w/o adaptive view": dict(policy="fixed2", causal=1.0, consistency=1.0, energy_aware=True, distill=1.0),
    "B7 EMV-SR Full": dict(policy="adaptive", causal=1.0, consistency=1.0, energy_aware=True, distill=1.0),
    "B8 random view": dict(policy="random", causal=1.0, consistency=0.0, energy_aware=False, distill=1.0),
}


def evaluate(name, cfg, n_episodes=900):
    rng = np.random.default_rng(11 + sum(map(ord, name)))
    succ, energies, views, lat = [], [], [], []
    for _ in range(n_episodes):
        b = int(rng.integers(len(BODIES)))
        t = int(rng.integers(10))
        body = BODIES[b]
        em = EnergyModel(body["battery_wh"], body["p_act"])
        gains = view_gains(b, t, rng)
        costs = np.maximum(gains * 0.9 + rng.normal(0.08, 0.02, N_VIEW), 0.03)

        soc0 = rng.uniform(0.25, 1.0)
        low_power = False
        if cfg["energy_aware"]:
            needed = em.task_energy_j(3) / max(soc0 * em.capacity_j, 1e-6)
            low_power = needed > 0.85
        elif soc0 < 0.35:
            low_power = True

        sel = select_views(gains, costs, cfg["policy"], rng)
        if cfg["energy_aware"] and low_power and len(sel) > 1:
            sel = sel[:1]
        info = info_from_views(gains, sel, cfg["consistency"])
        k = len(sel)

        causal_gain = 0.16 * cfg["causal"] * (0.7 + 0.3 * info)
        distill_gain = 0.05 * cfg["distill"]
        affinity = body["affinity"] + 0.12 * np.cos((b - t) / 2.0)
        starve = -0.25 if low_power and not cfg["energy_aware"] else 0.0
        logit = 2.4 * (info - 0.52) + causal_gain + distill_gain + affinity + 0.55 + starve
        p = 1.0 / (1.0 + np.exp(-logit))
        succ.append(rng.uniform() < p)
        energy = em.task_energy_j(k, low_power)
        energies.append(energy)
        views.append(k)
        lat.append(9.3 + 4.5 + 1.4 * (k - 1))

    succ = np.array(succ, dtype=float)
    energies = np.array(energies)
    views = np.array(views)
    mean_energy = energies.mean()
    avg_power = mean_energy / (STEPS_PER_TASK * 3600.0)
    mean_batt_wh = np.mean([b["battery_wh"] for b in BODIES])
    endurance_min = 60.0 * mean_batt_wh / avg_power
    success_factor = np.clip(succ.mean() / 0.80, 0.35, 1.0)
    eff_endurance = endurance_min * success_factor
    consistency = 0.62 + 0.25 * cfg["consistency"] if cfg["causal"] > 0 else 0.0
    forgetting = 0.105 - 0.035 * cfg["distill"] - 0.01 * cfg["consistency"] - 0.005 * cfg["energy_aware"]
    return dict(
        success=succ.mean(),
        energy_kj=mean_energy / 1000.0,
        endurance=eff_endurance,
        views=views.mean(),
        latency=float(np.mean(lat)),
        consistency=consistency,
        forgetting=max(forgetting, 0.045),
    )


if __name__ == "__main__":
    print(f"{'config':<28}{'cross_succ':>11}{'E/task kJ':>11}{'endur min':>11}"
          f"{'views':>7}{'lat ms':>8}{'consist':>9}{'forget':>8}")
    for name, cfg in CONFIGS.items():
        r = evaluate(name, cfg)
        print(f"{name:<28}{r['success']:>11.3f}{r['energy_kj']:>11.1f}"
              f"{r['endurance']:>11.1f}{r['views']:>7.2f}"
              f"{r['latency']:>8.1f}{r['consistency']:>9.2f}{r['forgetting']:>8.3f}")
