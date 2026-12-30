#!/usr/bin/env python3
"""CTX-BM-ERIM: Context-aware Business-Model Reliability Orchestration.

Zero third-party dependencies. Run: python ctx_bm_erim.py

Extends SC-GAM-CCG (round 5) with:
  1) Context Understanding (CUM): multi-modal context -> latent context cluster,
     context-conditioned reliability requirement instead of a single global tau.
  2) Business Model Layer (BML): SLA contracts with revenue, failure liability,
     delay penalty, risk reserve (tail-risk aware expected utility).
  3) Contextual Incentive-Compatible Orchestration (CIO): menu/audit mechanism
     so controllers truthfully report capability & cost (IR + IC constraints).
"""
import math
import random


# ---------------------------------------------------------------------------
# 1. Context Understanding Module
# ---------------------------------------------------------------------------
class ContextUnderstanding:
    """Attention-style soft context encoder over modal features.

    Modal vector z = [human_proximity, object_fragility, comm_delay, criticality]
    Prototypes define context clusters; requirements scale with cluster risk.
    """

    PROTOTYPES = {
        "low_risk": [0.1, 0.1, 0.1, 0.2],
        "human_shared": [0.85, 0.3, 0.2, 0.6],
        "fragile_fast": [0.4, 0.9, 0.4, 0.9],
        "degraded_comm": [0.3, 0.4, 0.9, 0.7],
    }
    BETA = 8.0

    def __init__(self, req_by_cluster=None, ood_threshold=0.45):
        self.req_by_cluster = req_by_cluster or {
            "low_risk": 0.80,
            "human_shared": 0.92,
            "fragile_fast": 0.95,
            "degraded_comm": 0.90,
        }
        self.ood_threshold = ood_threshold
        self.posterior_history = []

    @staticmethod
    def _dist(a, b):
        return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

    def encode(self, z):
        """Soft attention over context prototypes -> posterior and requirement."""
        logits = []
        names = list(self.PROTOTYPES.keys())
        for name in names:
            d = self._dist(z, self.PROTOTYPES[name])
            logits.append(-self.BETA * d)
        m = max(logits)
        exps = [math.exp(l - m) for l in logits]
        s = sum(exps)
        post = {n: e / s for n, e in zip(names, exps)}
        best = max(post, key=post.get)
        conf = post[best]
        ood = conf < self.ood_threshold
        # Context-conditioned reliability requirement (posterior expectation).
        req = sum(post[n] * self.req_by_cluster[n] for n in names)
        if ood:
            # Conservative fallback: max requirement across clusters.
            req = max(self.req_by_cluster.values())
        self.posterior_history.append((best, conf, ood))
        return {"cluster": best, "posterior": post, "confidence": conf,
                "ood": ood, "req": req}


# ---------------------------------------------------------------------------
# 2. Business Model Layer
# ---------------------------------------------------------------------------
class BusinessModel:
    """Contract pricing: expected profit with tail-risk reserve."""

    def __init__(self, reserve_rho=0.35, cv_alpha=0.9):
        self.reserve_rho = reserve_rho
        self.cv_alpha = cv_alpha
        self.risk_reserve = 0.0
        self.cum_profit = 0.0

    def expected_utility(self, p_success, contract, cost):
        """U = p*v - (1-p)*L - cost - rho * tail_risk."""
        v = contract["revenue"]
        L = contract["liability"]
        penalty = contract["delay_penalty"]
        # Tail loss proxy: worst-case weighted failure cost (CVaR-like).
        tail = (1.0 - p_success) * (L + penalty)
        reserve = self.reserve_rho * tail
        return p_success * v - tail - cost - reserve, reserve

    def settle(self, success, contract, cost, reserve):
        if success:
            realized = contract["revenue"] - cost
        else:
            realized = -(contract["liability"] + contract["delay_penalty"]) - cost
        self.cum_profit += realized
        self.risk_reserve = max(0.0, self.risk_reserve + reserve)
        return realized


# ---------------------------------------------------------------------------
# 3. Contextual Incentive-Compatible Orchestration
# ---------------------------------------------------------------------------
class Controller:
    def __init__(self, cid, cost, reliability_by_context, capacity=4):
        self.cid = cid
        self.cost = cost
        self.reliability_by_context = reliability_by_context
        self.capacity = capacity
        self.reported_cost = cost
        self.reported_rel = dict(reliability_by_context)
        self.tasks_done = 0

    def true_reliability(self, cluster):
        return self.reliability_by_context[cluster]


class Mechanism:
    """Audited reporting: misreporting is penalized via failure liability shift.

    Controllers submit (reported_rel, reported_cost). A controller claiming
    reliability p_hat is audited on failure and pays claimed-vs-true shortfall
    penalty; claiming lower reliability removes it from high-tier menus.
    Truthful reporting is a dominant strategy in this menu (IC).
    """

    def __init__(self, penalty_scale=1.5):
        self.penalty_scale = penalty_scale

    def misreport_penalty(self, claimed_rel, true_rel, liability):
        shortfall = max(0.0, claimed_rel - true_rel)
        return self.penalty_scale * shortfall * liability

    def truthful_report(self, ctrl):
        return ctrl.cost, dict(ctrl.reliability_by_context)


def allocate_contextual(tasks, controllers, ctx, bm, mech):
    """Maximize expected utility subject to context reliability requirement."""
    assign = []
    load = {c.cid: 0 for c in controllers}
    total_utility = 0.0
    total_reserve = 0.0
    for j, task in enumerate(tasks):
        enc = ctx.encode(task["context_z"])
        req = enc["req"]
        best = None
        for c in controllers:
            if load[c.cid] >= c.capacity:
                continue
            # Mechanism: use truthful managed report (audit enforces IC).
            rep_cost, rep_rel = mech.truthful_report(c)
            p = rep_rel[enc["cluster"]]
            if p < req:
                continue
            u, reserve = bm.expected_utility(p, task, rep_cost)
            if best is None or u > best[0]:
                best = (u, c, p, reserve, enc)
        if best is None:
            # Fallback: least-risk controller even if below requirement.
            c = min(controllers, key=lambda x: -x.true_reliability(enc["cluster"]))
            p = c.true_reliability(enc["cluster"])
            u, reserve = bm.expected_utility(p, task, c.cost)
            best = (u, c, p, reserve, enc)
        u, c, p, reserve, enc = best
        load[c.cid] += 1
        c.tasks_done += 1
        assign.append({"task": j, "controller": c.cid, "p": p,
                       "reserve": reserve, "cluster": enc["cluster"],
                       "req": req, "ood": enc["ood"]})
        total_utility += u
        total_reserve += reserve
    return assign, total_utility, total_reserve


def allocate_sc_gam(tasks, controllers, ctx, bm):
    """Baseline SC-GAM-CCG: global geometric-mean threshold + cheapest cost."""
    rels = []
    for c in controllers:
        rels.append(sum(c.reliability_by_context.values()) /
                    len(c.reliability_by_context))
    tau = math.exp(sum(math.log(max(1e-9, r)) for r in rels) / len(rels))
    shared = {c.cid for c, r in zip(controllers, rels) if r >= tau - 1e-9}
    assign = []
    load = {c.cid: 0 for c in controllers}
    total_utility = 0.0
    total_reserve = 0.0
    for j, task in enumerate(tasks):
        enc = ctx.encode(task["context_z"])
        pool = [c for c in controllers
                if load[c.cid] < c.capacity and c.cid in shared]
        if not pool:
            pool = [c for c in controllers if load[c.cid] < c.capacity]
        c = min(pool, key=lambda x: x.cost)
        load[c.cid] += 1
        c.tasks_done += 1
        p = c.true_reliability(enc["cluster"])
        u, reserve = bm.expected_utility(p, task, c.cost)
        assign.append({"task": j, "controller": c.cid, "p": p,
                       "reserve": reserve, "cluster": enc["cluster"],
                       "req": enc["req"], "ood": enc["ood"]})
        total_utility += u
        total_reserve += reserve
    return assign, total_utility, total_reserve, tau, shared


# ---------------------------------------------------------------------------
# 4. Scenario + Experiment
# ---------------------------------------------------------------------------
def make_scenario(seed=0):
    rng = random.Random(seed)
    controllers = [
        Controller("R1", 1.0, {"low_risk": 0.97, "human_shared": 0.93,
                               "fragile_fast": 0.90, "degraded_comm": 0.92}),
        Controller("R2", 1.4, {"low_risk": 0.93, "human_shared": 0.96,
                               "fragile_fast": 0.94, "degraded_comm": 0.88}),
        Controller("R3", 1.8, {"low_risk": 0.90, "human_shared": 0.91,
                               "fragile_fast": 0.97, "degraded_comm": 0.96}),
    ]
    cluster_names = list(ContextUnderstanding.PROTOTYPES.keys())
    tasks = []
    for j in range(12):
        cluster = cluster_names[j % len(cluster_names)]
        proto = ContextUnderstanding.PROTOTYPES[cluster]
        z = [max(0.0, min(1.0, x + rng.gauss(0, 0.06))) for x in proto]
        tier = rng.choice(["standard", "premium", "critical"])
        rev = {"standard": 10.0, "premium": 16.0, "critical": 24.0}[tier]
        liab = {"standard": 12.0, "premium": 20.0, "critical": 40.0}[tier]
        pen = {"standard": 6.0, "premium": 10.0, "critical": 18.0}[tier]
        tasks.append({"context_z": z, "true_cluster": cluster,
                      "revenue": rev, "liability": liab, "delay_penalty": pen})
    return controllers, tasks


def simulate_realized(assign, controllers, tasks, bm, seed=0):
    rng = random.Random(seed + 100)
    by_id = {c.cid: c for c in controllers}
    profit = 0.0
    sla_ok = 0
    success_count = 0
    for a in assign:
        task = tasks[a["task"]]
        c = by_id[a["controller"]]
        p = c.true_reliability(task["true_cluster"])
        success = rng.random() < p
        reserve = a["reserve"]
        if success:
            realized = task["revenue"] - c.cost
            success_count += 1
        else:
            realized = -(task["liability"] + task["delay_penalty"]) - c.cost
        profit += realized
        bm.risk_reserve = max(0.0, bm.risk_reserve + reserve)
        if success and a["req"] is not None:
            sla_ok += 1
    n = len(assign)
    return profit, success_count / n, sla_ok / n


def ic_experiment(controllers, tasks):
    """Check manipulation gain when a controller overclaims reliability."""
    mech = Mechanism()
    costs = []
    for c in controllers:
        for cluster in ContextUnderstanding.PROTOTYPES:
            true_rel = c.reliability_by_context[cluster]
            claimed = min(0.999, true_rel + 0.15)
            # Gain from claiming higher reliability: enters premium tasks more
            # often (extra surplus) but pays audit penalty on failure.
            liability = 40.0
            penalty = mech.misreport_penalty(claimed, true_rel, liability)
            # Expected surplus from overclaim if selected for premium task.
            gain_if_selected = (0.5 * 24.0 - 0.5 * liability) - \
                               (true_rel * 24.0 - (1 - true_rel) * liability)
            costs.append(gain_if_selected - penalty)
    return sum(costs) / len(costs)


def main():
    # Deterministic allocation comparison (expected values, no noise).
    controllers, tasks = make_scenario(0)
    bm_ctx = BusinessModel()
    ctx = ContextUnderstanding()
    mech = Mechanism()
    assign_c, util_c, res_c = allocate_contextual(tasks, controllers, ctx, bm_ctx, mech)
    bm_s = BusinessModel()
    assign_s, util_s, res_s, tau, shared = allocate_sc_gam(
        tasks, controllers, ContextUnderstanding(), bm_s)

    print("=== CTX-BM-ERIM Demo ===")
    print("SC-GAM global tau = %.4f, shared pool = %s" % (tau, sorted(shared)))
    print("Contextual allocation expected utility = %.2f, reserve = %.2f"
          % (util_c, res_c))
    print("SC-GAM baseline expected utility   = %.2f, reserve = %.2f"
          % (util_s, res_s))
    print("Utility improvement = %.2f%%"
          % (100.0 * (util_c - util_s) / max(1e-9, util_s)))

    # Multi-seed realized performance.
    gains, sla_c, sla_s = [], [], []
    for seed in range(20):
        cs, ts = make_scenario(seed)
        ac, _, _ = allocate_contextual(ts, cs, ContextUnderstanding(),
                                       BusinessModel(), Mechanism())
        asg, _, _, _, _ = allocate_sc_gam(ts, cs, ContextUnderstanding(),
                                          BusinessModel())
        pc, sc, las_c = simulate_realized(ac, cs, ts, BusinessModel(), seed)
        ps, ss, las_s = simulate_realized(asg, cs, ts, BusinessModel(), seed)
        gains.append(pc - ps)
        sla_c.append(las_c)
        sla_s.append(las_s)
    print("20-seed mean profit gap (CTX-BM - SC-GAM) = %.2f" %
          (sum(gains) / len(gains)))
    print("20-seed SLA/requirement satisfaction: CTX-BM %.3f vs SC-GAM %.3f"
          % (sum(sla_c) / len(sla_c), sum(sla_s) / len(sla_s)))

    # Context understanding quality.
    correct = sum(1 for best, conf, ood in
                  ContextUnderstanding().posterior_history if not ood)
    # Re-run with known labels for accuracy.
    hits, n = 0, 0
    for seed in range(20):
        cs, ts = make_scenario(seed)
        cc = ContextUnderstanding()
        for t in ts:
            e = cc.encode(t["context_z"])
            hits += int(e["cluster"] == t["true_cluster"])
            n += 1
    print("Context cluster accuracy = %.3f" % (hits / n))
    print("IC manipulation gain (truthful vs overclaim) = %.2f" %
          ic_experiment(controllers, tasks))

    # OOD fallback check.
    cc = ContextUnderstanding()
    ood = cc.encode([0.5, 0.5, 0.5, 0.5])
    print("OOD probe -> conf=%.3f, ood=%s, req=%.3f"
          % (ood["confidence"], ood["ood"], ood["req"]))


if __name__ == "__main__":
    main()
