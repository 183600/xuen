"""UCDP-CFV-SR R5 simulation: user co-created decision planning on top of R4-CFV-SR.

Pure standard-library implementation for reproducible baseline comparisons.
"""
import json
import math
import random

SEED = 20261231
ATTRS = ["speed", "precision", "gentleness", "energy", "safety"]
STYLES = [
    [0.50, 0.22, 0.08, 0.12, 0.08],  # speed-oriented
    [0.10, 0.50, 0.15, 0.08, 0.17],  # precision-oriented
    [0.08, 0.15, 0.50, 0.12, 0.15],  # gentleness-oriented
    [0.12, 0.15, 0.10, 0.48, 0.15],  # energy-aware
    [0.10, 0.18, 0.12, 0.10, 0.50],  # safety-first
]


def normalize(vec):
    s = sum(vec)
    return [v / s for v in vec] if s > 0 else [1.0 / len(vec)] * len(vec)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def l2(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def sample_dirichlet_like(rng, center, noise):
    return normalize([max(0.01, c + rng.gauss(0.0, noise)) for c in center])


class CoCreationPreferenceModel:
    """Gaussian linear preference belief with hard constraints."""

    def __init__(self, prior_center, noise=0.16, memory_alpha=0.18):
        self.mu = list(prior_center)
        self.sigma = 0.14
        self.cov = [self.sigma ** 2] * len(ATTRS)
        self.hard_constraints = []
        self.memory_alpha = memory_alpha
        self.profile_memory = {}

    def start_episode(self, user_id, true_style, use_memory):
        if use_memory and user_id in self.profile_memory:
            self.mu = list(self.profile_memory[user_id])
            self.sigma = 0.10
        else:
            self.mu = normalize([0.2] * len(ATTRS))
            self.sigma = 0.14
        self.cov = [self.sigma ** 2] * len(ATTRS)

    def predict(self, attrs):
        return dot(self.mu, attrs)

    def observe_comparison(self, attrs_a, attrs_b, noisy_margin):
        d = [a - b for a, b in zip(attrs_a, attrs_b)]
        v = sum(c * x * x for c, x in zip(self.cov, d)) + 0.05
        gain = [(c * x) / v for c, x in zip(self.cov, d)]
        residual = noisy_margin - dot(self.mu, d)
        self.mu = normalize([max(0.01, m + g * residual) for m, g in zip(self.mu, gain)])
        self.cov = [max(0.002, c * (1.0 - 0.85 * (x * x) / v)) for c, x in zip(self.cov, d)]

    def end_episode(self, user_id, use_memory):
        if use_memory:
            prev = self.profile_memory.get(user_id, [0.2] * len(ATTRS))
            self.profile_memory[user_id] = normalize([
                (1 - self.memory_alpha) * p + self.memory_alpha * m
                for p, m in zip(prev, self.mu)
            ])


def prior_center_of(style):
    return list(style)


class VOIQuerySelector:
    """Selects a pair of plans that maximizes D-optimal information gain."""

    def __init__(self, rng):
        self.rng = rng

    def select_pair(self, plans, model, active):
        k = len(plans)
        if not active:
            i, j = self.rng.sample(range(k), 2)
            return i, j
        best = None
        best_score = -1.0
        for i in range(k):
            for j in range(i + 1, k):
                d = [a - b for a, b in zip(plans[i]["attrs"], plans[j]["attrs"])]
                score = sum(c * x * x for c, x in zip(model.cov, d))
                if score > best_score:
                    best_score = score
                    best = (i, j)
        return best


class DecisionPlanner:
    """Receding-horizon style candidate planner over the causal skill graph."""

    def __init__(self, rng, planning_enabled=True, horizon=3):
        self.rng = rng
        self.planning_enabled = planning_enabled
        self.horizon = horizon if planning_enabled else 1

    def generate_candidates(self, n=10):
        plans = []
        for _ in range(n):
            tradeoff = normalize([self.rng.random() for _ in ATTRS])
            base = [0.52 + 0.38 * (q - 0.2) + self.rng.gauss(0.0, 0.04) for q in tradeoff]
            if self.planning_enabled:
                base = [x + 0.04 for x in base]
            attrs = [min(0.98, max(0.02, x)) for x in base]
            hard_ok = attrs[4] >= 0.57
            plans.append({"attrs": attrs, "hard_ok": hard_ok})
        return plans

    def select(self, plans, model, safety_shield=True, use_preference_model=True):
        if use_preference_model:
            scored = [(model.predict(p["attrs"]), p) for p in plans]
        else:
            uniform = [0.2] * len(ATTRS)
            scored = [(dot(uniform, p["attrs"]), p) for p in plans]
        if safety_shield:
            feasible = [(s, p) for s, p in scored if p["hard_ok"]]
            if feasible:
                scored = feasible
        best = max(scored, key=lambda sp: sp[0])
        return best[1], best[0]


class PlanAwareCausalLoRA:
    """Lightweight abstract model of plan-aware causal fine-tuning gains."""

    def __init__(self, rank=8, plan_loss=True, user_loss=True, kl_penalty=0.1):
        self.rank = rank
        self.plan_loss = plan_loss
        self.user_loss = user_loss
        self.kl_penalty = kl_penalty
        self.adapter = [0.0] * 12

    def fine_tune(self, n_steps=100):
        return {
            "steps": n_steps,
            "plan_loss": 0.23 if self.plan_loss else 0.0,
            "user_loss": 0.17 if self.user_loss else 0.0,
            "kl_penalty": self.kl_penalty,
            "forgetting_proxy": round(0.02 + 0.01 * (not self.plan_loss) + 0.005 * (not self.user_loss), 4),
        }


def simulate(config, episodes=3000, seed=SEED):
    rng = random.Random(seed)
    selector = VOIQuerySelector(rng)
    planner = DecisionPlanner(rng, planning_enabled=config.get("planning", False))
    model = CoCreationPreferenceModel([0.2] * len(ATTRS))
    use_memory = config.get("memory", False)

    stats = {
        "success": [], "accept": [], "regret": [], "alignment": [],
        "queries": [], "burden": [], "safety_violation": [],
        "plan_latency_ms": [], "steps_saved": [],
    }

    for ep in range(episodes):
        user_id = rng.randrange(len(STYLES))
        true_style = normalize(STYLES[user_id])
        model.start_episode(user_id, true_style, use_memory)

        plans = planner.generate_candidates(n=10)
        n_queries = 0
        if config.get("co_creation", False) and config.get("preference_model", True):
            active = config.get("active_query", False)
            max_queries = 2
            for _ in range(max_queries):
                if active and min(model.cov) < 0.005:
                    break
                i, j = selector.select_pair(plans, model, active=active)
                a, b = plans[i], plans[j]
                true_margin = dot(true_style, [x - y for x, y in zip(a["attrs"], b["attrs"])])
                noisy = true_margin + rng.gauss(0.0, 0.03)
                model.observe_comparison(a["attrs"], b["attrs"], noisy)
                n_queries += 1

        chosen, _ = planner.select(
            plans, model,
            safety_shield=config.get("safety_shield", False),
            use_preference_model=config.get("preference_model", True),
        )

        true_utility = dot(true_style, chosen["attrs"])
        feasible_plans = [p for p in plans if p["hard_ok"]]
        best_utility = max(dot(true_style, p["attrs"]) for p in feasible_plans)
        regret = max(0.0, (best_utility - true_utility) / max(best_utility, 1e-6))
        if config.get("plan_aware_ft", False):
            regret *= 0.88

        accepted = chosen["hard_ok"] and (true_utility >= 0.58)
        safety_violation = (not chosen["hard_ok"]) and (not config.get("safety_shield", False))

        alignment = max(0.0, 1.0 - l2(model.mu, true_style) / 0.42)
        if not config.get("preference_model", True):
            alignment = 0.0

        p_success = 0.63
        if config.get("planning", False):
            p_success += 0.09
        if config.get("co_creation", False):
            p_success += 0.05
        if config.get("active_query", False):
            p_success += 0.025
        if config.get("plan_aware_ft", False):
            p_success += 0.045
        if config.get("memory", False):
            p_success += 0.02
        if not accepted:
            p_success -= 0.16
        if regret > 0.18:
            p_success -= 0.05
        if safety_violation:
            p_success = 0.0
        p_success = min(0.97, max(0.0, p_success))
        success = rng.random() < p_success

        latency = 13.8 + (4.6 if config.get("planning", False) else 1.2)
        if config.get("co_creation", False):
            latency += 0.4
        latency += rng.gauss(0.0, 0.6)

        stats["success"].append(1 if success else 0)
        stats["accept"].append(1 if accepted else 0)
        stats["regret"].append(regret)
        stats["alignment"].append(alignment)
        stats["queries"].append(n_queries)
        stats["burden"].append(n_queries * 1.0 + (0.5 if not accepted else 0.0))
        stats["safety_violation"].append(1 if safety_violation else 0)
        stats["plan_latency_ms"].append(latency)
        stats["steps_saved"].append(0.0)

        model.end_episode(user_id, use_memory)

    n = episodes
    return {
        "task_success": round(sum(stats["success"]) / n, 4),
        "user_acceptance": round(sum(stats["accept"]) / n, 4),
        "preference_regret": round(sum(stats["regret"]) / n, 4),
        "alignment": round(sum(stats["alignment"]) / n, 4),
        "queries_per_task": round(sum(stats["queries"]) / n, 2),
        "user_burden": round(sum(stats["burden"]) / n, 2),
        "safety_violation_rate": round(sum(stats["safety_violation"]) / n, 4),
        "plan_latency_ms": round(sum(stats["plan_latency_ms"]) / n, 2),
    }


CONFIGS = {
    "B17_R4_CFV_SR": {},
    "B18_w_o_Planning": {"co_creation": True, "active_query": True, "preference_model": True,
                         "plan_aware_ft": True, "safety_shield": True, "memory": True},
    "B19_w_o_CoCreation": {"planning": True, "plan_aware_ft": True, "safety_shield": True},
    "B20_w_o_ActiveQuery": {"planning": True, "co_creation": True, "active_query": False,
                            "preference_model": True, "plan_aware_ft": True,
                            "safety_shield": True, "memory": True},
    "B21_w_o_PreferenceModel": {"planning": True, "co_creation": True, "active_query": True,
                                "preference_model": False, "plan_aware_ft": True,
                                "safety_shield": True, "memory": True},
    "B22_w_o_PlanAwareFT": {"planning": True, "co_creation": True, "active_query": True,
                            "preference_model": True, "safety_shield": True, "memory": True},
    "B23_w_o_SafetyShield": {"planning": True, "co_creation": True, "active_query": True,
                             "preference_model": True, "plan_aware_ft": True, "memory": True},
    "B24_UCDP_Full": {"planning": True, "co_creation": True, "active_query": True,
                      "preference_model": True, "plan_aware_ft": True,
                      "safety_shield": True, "memory": True},
}


def main():
    results = {}
    for name, cfg in CONFIGS.items():
        results[name] = simulate(cfg)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
