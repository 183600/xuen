#!/usr/bin/env python3
"""DA-BEM (Data-Augmented Battery-Energy Middleware) minimal reproducible prototype.

Zero third-party dependencies (stdlib only).

Parts:
  1. Physics-constrained battery energy data augmentation (PCBA)
     - scarce real trajectories -> mixup + time-warp + physics-consistent labels
     - ridge regression predictor trained on raw vs. augmented data
     - evaluation under temperature/payload distribution shift
  2. Multi-agent energy-aware shared-autonomy simulation
     - battery belief middleware (temporal fusion of noisy SoC broadcasts)
     - energy-aware task allocation with reserve risk + degradation penalty
     - baselines: energy-agnostic, no-augmentation, no-middleware, full DA-BEM
"""
import math
import random
import statistics
from dataclasses import dataclass, field

RNG_SEED = 20261230


# ---------------------------------------------------------------------------
# Battery / energy models
# ---------------------------------------------------------------------------
def true_delta_soc(x):
    """Ground-truth normalized energy consumption for one task segment.

    x = (distance, load, payload, temperature, soc_start)
    """
    d, l, p, temp, soc = x
    base = 0.034 * d * (1.0 + 0.30 * p) + 0.026 * l * (1.0 + 0.40 * l) + 0.013 * p
    temp_factor = (1.0 + 0.02 * max(0.0, temp - 20.0)
                   + 0.0009 * (max(0.0, temp - 32.0) ** 2)
                   + 0.03 * max(0.0, 10.0 - temp))
    soc_factor = 1.0 + 0.25 * (1.0 - soc)
    return base * temp_factor * soc_factor


def approx_delta_soc(x, params):
    """Imperfect, physics-inspired surrogate used to label augmented samples.

    params = (k_d, k_l, k_p, k_l2, noise_scale); systematically biased w.r.t.
    the true model (missing interaction term + perturbed coefficients).
    """
    d, l, p, temp, soc = x
    k_d, k_l, k_p, k_l2, noise_scale = params
    base = k_d * d * (1.0 + 0.28 * p) + k_l * l + k_l2 * l * l + k_p * p
    temp_factor = (1.0 + 0.0205 * max(0.0, temp - 20.0)
                   + 0.0007 * (max(0.0, temp - 32.0) ** 2)
                   + 0.028 * max(0.0, 10.0 - temp))
    soc_factor = 1.0 + 0.23 * (1.0 - soc)
    return base * temp_factor * soc_factor + noise_scale


# ---------------------------------------------------------------------------
# Plain-Python ridge regression on polynomial features
# ---------------------------------------------------------------------------
def _raw_features(x):
    d, l, p, temp, soc = x
    return [1.0, d, l, p, temp, soc,
            d * l, d * p, l * p, d * temp, d * d, l * l,
            temp * temp, (max(0.0, temp - 32.0)) ** 2]


def _standardize_fit(rows):
    n = len(rows)
    m = len(rows[0])
    mean = [0.0] * m
    std = [1.0] * m
    for j in range(1, m):  # index 0 is the unpenalized intercept
        mean[j] = sum(r[j] for r in rows) / n
        var = sum((r[j] - mean[j]) ** 2 for r in rows) / max(1, n)
        std[j] = math.sqrt(var) + 1e-9
    return mean, std


def _standardize_apply(row, mean, std):
    z = [(row[j] - mean[j]) / std[j] for j in range(1, len(row))]
    return [1.0] + z


def _solve_linear(A, b):
    """Gaussian elimination with partial pivoting (small dense systems)."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-14:
            continue
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            factor = M[r][col]
            if factor == 0.0:
                continue
            for j in range(col, n + 1):
                M[r][j] -= factor * M[col][j]
    return [M[i][n] for i in range(n)]


class RidgeEnergyModel:
    def __init__(self, lam=1.5):
        self.lam = lam
        self.mean = None
        self.std = None
        self.w = None

    def fit(self, X, y, sample_weights=None):
        F = [_raw_features(x) for x in X]
        self.mean, self.std = _standardize_fit(F)
        Z = [_standardize_apply(f, self.mean, self.std) for f in F]
        d = len(Z[0])
        A = [[0.0] * d for _ in range(d)]
        b = [0.0] * d
        for i, z in enumerate(Z):
            sw = 1.0 if sample_weights is None else sample_weights[i]
            for r in range(d):
                b[r] += sw * z[r] * y[i]
                for c in range(d):
                    A[r][c] += sw * z[r] * z[c]
        for r in range(1, d):
            A[r][r] += self.lam
        self.w = _solve_linear(A, b)
        return self

    def predict(self, x):
        z = _standardize_apply(_raw_features(x), self.mean, self.std)
        return sum(w * zi for w, zi in zip(self.w, z))


# ---------------------------------------------------------------------------
# Part 1: data generation + physics-constrained augmentation
# ---------------------------------------------------------------------------
def sample_real_x(rng, temp_lo, temp_hi, d_hi=1.2, p_hi=0.5):
    return (rng.uniform(0.2, d_hi), rng.uniform(0.2, 0.9),
            rng.uniform(0.0, p_hi), rng.uniform(temp_lo, temp_hi),
            rng.uniform(0.30, 0.95))


def generate_battery_dataset(seed=RNG_SEED):
    rng = random.Random(seed)
    train = []
    for _ in range(36):
        x = sample_real_x(rng, 15.0, 27.0)
        y = true_delta_soc(x) + rng.gauss(0.0, 0.0018)
        train.append((x, y))
    test = []
    for _ in range(100):
        x = sample_real_x(rng, 28.0, 42.0, d_hi=1.5, p_hi=0.7)
        y = true_delta_soc(x) + rng.gauss(0.0, 0.0018)
        test.append((x, y))
    return train, test


def augment_data(train, n_synth, rng, params=(0.0335, 0.0250, 0.0130, 0.0090, 0.0)):
    """Physics-constrained augmentation (PCBA) on scarce real samples.

    Mixup + jitter in load/context space, then label with a perturbed
    approximate physics model; augmented samples deliberately extend the
    temperature support to cover shifted deployment conditions.
    """
    out = []
    for _ in range(n_synth):
        (x1, _), (x2, _) = rng.sample(train, 2)
        a = rng.uniform(0.2, 0.8)
        base = [a * x1[i] + (1.0 - a) * x2[i] for i in range(5)]
        # support extension under shift (physics-constrained extrapolation)
        base[3] = rng.uniform(15.0, 42.0) if rng.random() < 0.45 else \
            min(42.0, max(10.0, base[3] + rng.gauss(0.0, 2.5)))
        base[0] = min(1.6, max(0.1, base[0] + rng.gauss(0.0, 0.08)))
        base[1] = min(1.1, max(0.1, base[1] + rng.gauss(0.0, 0.06)))
        base[2] = min(0.8, max(0.0, base[2] + rng.gauss(0.0, 0.05)))
        base[4] = min(1.0, max(0.15, base[4] + rng.gauss(0.0, 0.04)))
        x = tuple(base)
        y = approx_delta_soc(x, params) + rng.gauss(0.0, 0.0035)
        out.append((x, y))
    return out


def eval_prediction(train, test, augmented, rng):
    if augmented:
        model = RidgeEnergyModel(lam=2.0)
        X = [x for x, _ in train] + [x for x, _ in augmented]
        y = [y for _, y in train] + [y for _, y in augmented]
        w = [3.0] * len(train) + [1.0] * len(augmented)
        model.fit(X, y, w)
    else:
        model = RidgeEnergyModel(lam=2.0)
        model.fit([x for x, _ in train], [y for _, y in train])
    errs = [abs(model.predict(x) - y) for x, y in test]
    mae = sum(errs) / len(errs)
    rmse = math.sqrt(sum(e * e for e in errs) / len(errs))
    return model, mae, rmse


# ---------------------------------------------------------------------------
# Part 2: multi-agent energy-aware shared autonomy
# ---------------------------------------------------------------------------
RESERVE = 0.18
CHARGE_RATE = 0.050
CHARGE_TARGET = 0.90
SENSOR_SIGMA = 0.050
PROACTIVE_CHARGE = 0.30


@dataclass
class Agent:
    soc: float
    soh: float = 0.97
    charging_left: int = 0
    belief_mean: float = 0.0
    belief_var: float = SENSOR_SIGMA ** 2
    dead: bool = False


@dataclass
class BeliefBus:
    """Battery energy middleware: temporal inverse-variance fusion per agent."""
    mu: dict = field(default_factory=dict)
    var: dict = field(default_factory=dict)
    ttl: int = 8
    stamp: dict = field(default_factory=dict)

    def broadcast(self, agent_id, soc_obs, step):
        obs_var = SENSOR_SIGMA ** 2
        if agent_id not in self.mu or step - self.stamp.get(agent_id, -999) > self.ttl:
            self.mu[agent_id] = soc_obs
            self.var[agent_id] = obs_var
        else:
            prior_var = self.var[agent_id] + 0.00002  # process noise
            prior_mu = self.mu[agent_id]
            post_var = 1.0 / (1.0 / prior_var + 1.0 / obs_var)
            post_mu = post_var * (prior_mu / prior_var + soc_obs / obs_var)
            self.mu[agent_id] = post_mu
            self.var[agent_id] = post_var
        self.stamp[agent_id] = step

    def query(self, agent_id):
        return self.mu.get(agent_id), math.sqrt(self.var.get(agent_id, SENSOR_SIGMA ** 2))

    def fused_team_risk(self):
        if not self.mu:
            return 0.0
        return sum(min(1.0, max(0.0, 0.35 - v)) for v in self.mu.values()) / len(self.mu)


def degradation_increment(delta, soc_after):
    depth = max(0.0, delta * 10.0)
    stress = 1.0 + 2.0 * max(0.0, 0.25 - soc_after)
    return 0.00055 * (depth ** 1.2) * stress


def run_allocation(seed, policy, model, seeds_eval=None):
    """policy in {'energy_agnostic', 'no_aug', 'no_mw', 'dabe'}."""
    rng = random.Random(seed)
    n_agents = 5
    agents = [Agent(soc=rng.uniform(0.62, 0.92),
                    soh=rng.uniform(0.92, 1.0)) for _ in range(n_agents)]
    bus = BeliefBus()
    steps = 120
    tasks_per_step = 2
    completed = 0
    failed = 0
    reserve_violations = 0
    total_delta = 0.0
    dead_count = 0
    initial_soh = sum(a.soh for a in agents)

    # initialize beliefs / middleware with initial noisy observations
    for i, a in enumerate(agents):
        obs = max(0.0, min(1.0, a.soc + rng.gauss(0.0, SENSOR_SIGMA)))
        a.belief_mean, a.belief_var = obs, SENSOR_SIGMA ** 2
        if policy in ("dabe", "no_aug"):
            bus.broadcast(i, obs, 0)
            a.belief_mean, _ = bus.query(i)

    for step in range(1, steps + 1):
        # agent charging / belief maintenance
        for i, a in enumerate(agents):
            if a.dead:
                continue
            if a.charging_left > 0:
                a.charging_left -= 1
                a.soc = min(1.0, a.soc + CHARGE_RATE)
            # noisy own observation
            obs = max(0.0, min(1.0, a.soc + rng.gauss(0.0, SENSOR_SIGMA)))
            a.belief_mean, a.belief_var = obs, SENSOR_SIGMA ** 2
            if policy in ("dabe", "no_aug"):
                bus.broadcast(i, obs, step)
                mu, sd = bus.query(i)
                a.belief_mean, a.belief_var = mu, sd ** 2

        for _ in range(tasks_per_step):
            if rng.random() < 0.20:
                x_task = sample_real_x(rng, 15.0, 42.0, d_hi=1.8, p_hi=0.7)
            else:
                x_task = sample_real_x(rng, 15.0, 38.0, d_hi=1.0, p_hi=0.5)
            task_delta_true = true_delta_soc(x_task)
            candidates = []
            for i, a in enumerate(agents):
                if a.dead or a.charging_left > 0:
                    continue
                pred = model.predict(x_task)
                mu, sd = a.belief_mean, math.sqrt(a.belief_var)
                if policy == "energy_agnostic":
                    score = x_task[0] + rng.uniform(0.0, 0.02)
                    candidates.append((score, i, pred))
                else:
                    est_low = mu - 1.5 * sd - pred
                    feasible = est_low >= RESERVE
                    if not feasible:
                        continue
                    # energy cost + reserve risk + degradation + prefer healthy/full agent
                    risk = max(0.0, RESERVE + 0.05 - est_low)
                    degr = degradation_increment(max(0.0, pred), max(0.0, mu - pred))
                    score = (pred + 1.2 * risk + 0.08 * (1.0 - a.soh)
                             + 0.12 * (1.0 - mu) + 0.05 * sd
                             + 0.01 * x_task[0])
                    candidates.append((score, i, pred))
            if not candidates:
                failed += 1
                continue
            candidates.sort(key=lambda t: t[0])
            _, idx, pred = candidates[0]
            a = agents[idx]
            delta = max(0.005, true_delta_soc(x_task) + rng.gauss(0.0, 0.0025))
            new_soc = a.soc - delta
            a.soc = max(0.0, new_soc)
            a.soh = max(0.0, a.soh - degradation_increment(delta, a.soc))
            total_delta += delta
            if a.soc < RESERVE:
                reserve_violations += 1
            if a.soc <= 0.02:
                a.dead = True
                dead_count += 1
                failed += 1
            else:
                completed += 1
                charge_th = RESERVE + 0.04 if policy == "energy_agnostic" else PROACTIVE_CHARGE
                if a.soc < charge_th and a.charging_left == 0:
                    a.charging_left = int(math.ceil((CHARGE_TARGET - a.soc) / CHARGE_RATE))

    n_tasks = steps * tasks_per_step
    return {
        "completion_rate": completed / n_tasks,
        "violations": reserve_violations,
        "late_dead": dead_count,
        "mean_soh_end": sum(a.soh for a in agents) / n_agents,
        "soh_loss": initial_soh - sum(a.soh for a in agents),
        "mean_final_soc": sum(a.soc for a in agents if not a.dead) / max(1, sum(1 for a in agents if not a.dead)),
        "energy_used": total_delta,
    }


def summarize(values):
    m = sum(values) / len(values)
    sd = statistics.pstdev(values) if len(values) > 1 else 0.0
    return m, sd


def main():
    rng = random.Random(RNG_SEED)
    train, test = generate_battery_dataset(RNG_SEED)
    augmented = augment_data(train, 600, rng)

    model_raw, mae_raw, rmse_raw = eval_prediction(train, test, None, rng)
    model_aug, mae_aug, rmse_aug = eval_prediction(train, test, augmented, rng)

    print("=" * 72)
    print("Part 1  Physics-constrained battery data augmentation (PCBA)")
    print("=" * 72)
    print(f"real train samples: {len(train)}, synthetic: {len(augmented)}, test: {len(test)}")
    print(f"test temp range (shifted): 28-42 C, payload up to 0.7")
    print(f"raw-only predictor : MAE={mae_raw:.5f}  RMSE={rmse_raw:.5f}")
    print(f"augmented predictor: MAE={mae_aug:.5f}  RMSE={rmse_aug:.5f}")
    print(f"MAE reduction      : {(mae_raw - mae_aug) / mae_raw * 100:.1f}%")

    print()
    print("=" * 72)
    print("Part 2  Multi-agent energy-aware shared autonomy (20 seeds x 120 steps)")
    print("=" * 72)
    policies = [
        ("energy_agnostic", "B1 energy-agnostic (no battery model)"),
        ("no_aug", "B2 DA-BEM w/o PCBA (raw predictor + middleware)"),
        ("no_mw", "B3 DA-BEM w/o middleware (aug predictor, local belief)"),
        ("dabe", "B4 DA-BEM full (PCBA + middleware + energy-aware alloc)"),
    ]
    # For no_mw, model is augmented; for others choose per policy
    results = {}
    for pkey, label in policies:
        model = model_aug if pkey in ("no_mw", "dabe") else model_raw
        runs = [run_allocation(1000 + s, pkey, model) for s in range(20)]
        avg = {}
        for k in runs[0]:
            avg[k] = summarize([r[k] for r in runs])
        results[pkey] = avg
        comp_m, comp_sd = avg["completion_rate"]
        viol_m, viol_sd = avg["violations"]
        soh_m, soh_sd = avg["mean_soh_end"]
        dead_m, _ = avg["late_dead"]
        print(f"\n{label}")
        print(f"  completion rate : {comp_m:.3f} +/- {comp_sd:.3f}")
        print(f"  reserve viol.   : {viol_m:.2f} +/- {viol_sd:.2f}")
        print(f"  dead agents     : {dead_m:.2f}")
        print(f"  mean SoH end    : {soh_m:.4f} +/- {soh_sd:.4f}")
        print(f"  mean final SoC  : {avg['mean_final_soc'][0]:.3f}")

    b1 = results["energy_agnostic"]["completion_rate"][0]
    b2 = results["no_aug"]["completion_rate"][0]
    b3 = results["no_mw"]["completion_rate"][0]
    b4 = results["dabe"]["completion_rate"][0]
    v1 = results["energy_agnostic"]["violations"][0]
    v4 = results["dabe"]["violations"][0]
    print()
    print("=" * 72)
    print("Summary")
    print("=" * 72)
    print(f"completion: B1={b1:.3f} -> B2={b2:.3f} -> B3={b3:.3f} -> B4={b4:.3f}")
    print(f"reserve violations: B1={v1:.2f} -> B4={v4:.2f}")
    print(f"PCBA test MAE: {mae_raw:.5f} -> {mae_aug:.5f}")


if __name__ == "__main__":
    main()
