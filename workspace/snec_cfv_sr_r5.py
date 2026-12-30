import math
import random
import json

SEED = 20261230


class SocialNormGraph:
    def __init__(self, norms, cultures):
        self.norms = norms
        self.cultures = cultures
        self.edges = {}
        self.culture_weights = {c: 1.0 for c in cultures}

    def violation_risk(self, scene, embodiment, culture, context, latency_ms):
        base = self.norms[scene]["base_violation"]
        ctx = context.get("crowd", 0.5)
        emb = context.get("embodiment_risk", 0.5)
        latency_factor = max(0.0, (latency_ms - 12.0) / 20.0)
        culture_conflict = self.culture_weights.get(culture, 1.0)
        risk = base * (0.55 + 0.45 * ctx + 0.35 * emb)
        risk *= culture_conflict
        risk += 0.06 * latency_factor
        return min(1.0, risk)

    def federated_update(self, local_weights, alpha=0.25):
        for c, w in local_weights.items():
            self.culture_weights[c] = (1 - alpha) * self.culture_weights.get(c, 1.0) + alpha * w


class EdgeScheduler:
    def __init__(self, deadline_ms=15.0, offload_enabled=True, fallback_enabled=True,
                 local_mean_ms=22.0, fallback_mean_ms=13.8):
        self.deadline_ms = deadline_ms
        self.offload_enabled = offload_enabled
        self.fallback_enabled = fallback_enabled
        self.local_mean_ms = local_mean_ms
        self.fallback_mean_ms = fallback_mean_ms

    def estimate(self, rng, edge_quality):
        local = rng.gauss(self.local_mean_ms, 2.0)
        fallback_local = rng.gauss(self.fallback_mean_ms, 1.5)
        comm = rng.gauss(1.5, 0.4)
        edge = rng.gauss(8.0, 1.0) / max(0.2, edge_quality)
        outage = rng.random() < 0.12
        if outage:
            edge = 60.0 + rng.gauss(0.0, 5.0)
        return local, fallback_local, comm, edge, outage

    def dispatch(self, rng, edge_quality):
        local, fallback_local, comm, edge, outage = self.estimate(rng, edge_quality)
        if not self.offload_enabled:
            return local, 0.0, False, outage
        edge_total = comm + edge
        if outage and self.fallback_enabled:
            return fallback_local, 0.0, True, outage
        if outage and not self.fallback_enabled:
            return edge_total, 1.0, False, outage
        if edge_total <= self.deadline_ms:
            return edge_total, 1.0, False, outage
        if self.fallback_enabled:
            return fallback_local, 0.0, True, outage
        return edge_total, 1.0, False, outage


def simulate(config, episodes=4000, seed=SEED):
    rng = random.Random(seed)
    scenes = {
        "corridor": {"base_violation": 0.34},
        "shared_workspace": {"base_violation": 0.28},
        "elevator": {"base_violation": 0.40},
    }
    embodiments = ["single_arm", "dual_arm", "mobile_base", "soft_hand", "quadruped"]
    cultures = ["cn", "jp", "eu"]
    graph = SocialNormGraph(scenes, cultures)
    scheduler = EdgeScheduler(
        deadline_ms=15.0,
        offload_enabled=config.get("edge", False),
        fallback_enabled=config.get("fallback", False),
        local_mean_ms=config.get("local_latency", 22.0),
    )
    successes, violations, latencies, offloads, cross_culture = [], [], [], [], []

    for ep in range(episodes):
        scene = rng.choice(list(scenes.keys()))
        emb = rng.choice(embodiments)
        culture = rng.choice(cultures)
        context = {
            "crowd": rng.random(),
            "embodiment_risk": 0.35 if emb in ("soft_hand", "quadruped") else 0.5,
            "culture": culture,
        }
        edge_quality = 0.55 + 0.45 * rng.random()
        latency, offloaded, fell_back, outage = scheduler.dispatch(rng, edge_quality)

        norm_model = config.get("norm_graph", False)
        federated = config.get("federated", False)
        local_only = not config.get("edge", False)

        if norm_model:
            risk = graph.violation_risk(scene, emb, culture, context, latency)
        else:
            risk = scenes[scene]["base_violation"] * 0.95
            if latency > 15.0:
                risk += 0.08
        if norm_model and config.get("edge", False):
            risk *= 0.95
        if federated:
            risk *= 0.82
        risk = min(1.0, max(0.0, risk + rng.gauss(0.0, 0.03)))

        violation = rng.random() < risk
        base_success = config.get("base_success", 0.78)
        if norm_model:
            base_success += 0.035
        if config.get("edge", False):
            base_success += 0.02
        if federated:
            base_success += 0.015
        if latency > 15.0:
            base_success -= 0.10
        if violation:
            base_success -= 0.18
        success = rng.random() < min(0.99, max(0.0, base_success))

        cross = 1.0 if (config.get("federated", False) or not norm_model) else 0.0
        cross_culture.append(cross)

        successes.append(1 if success else 0)
        violations.append(1 if violation else 0)
        latencies.append(latency)
        offloads.append(1 if offloaded else 0)

    lat_sorted = sorted(latencies)
    p99 = lat_sorted[int(0.99 * len(lat_sorted)) - 1]
    return {
        "task_success": round(sum(successes) / episodes, 4),
        "norm_violation_rate": round(sum(violations) / episodes, 4),
        "latency_mean_ms": round(sum(latencies) / episodes, 2),
        "latency_p99_ms": round(p99, 2),
        "edge_offload_ratio": round(sum(offloads) / episodes, 4),
        "cross_culture_retention": round(sum(cross_culture) / episodes, 4),
    }


CONFIGS = {
    "B17_R4_CFV_SR": {"base_success": 0.78, "local_latency": 13.8},
    "B18_w_o_Edge": {"base_success": 0.78, "norm_graph": True, "federated": True},
    "B19_w_o_NormGraph": {"base_success": 0.78, "edge": True, "fallback": True},
    "B20_w_o_Fallback": {"base_success": 0.78, "norm_graph": True, "edge": True, "federated": True},
    "B21_w_o_Federated": {"base_success": 0.78, "norm_graph": True, "edge": True, "fallback": True},
    "B22_SNEC_Full": {"base_success": 0.78, "norm_graph": True, "edge": True, "fallback": True, "federated": True},
}


def main():
    results = {}
    for name, cfg in CONFIGS.items():
        results[name] = simulate(cfg)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
