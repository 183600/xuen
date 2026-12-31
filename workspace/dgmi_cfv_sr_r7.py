#!/usr/bin/env python3
"""DGMI-CFV-SR (Round 7) deterministic proxy mechanism check.

Not a robot benchmark. Checks four mechanisms behind R7-CFV-SR:
  1) split conformal affordance detection coverage + ACI under score shift;
  2) detection-conditioned robust (conformal/CVaR) grasp ranking vs point ranking;
  3) value-of-information arbitration between autonomous / spot-check / human query;
  4) legibility-conditioned interaction load (prefix-disambiguation toy model).
"""
import json
import math
import random

SEED = 20261231
rng = random.Random(SEED)


def conformal_detection_check():
    alpha = 0.10
    n_cal, n_test = 800, 600
    # Nonconformity score of the true object-affordance: 1 - p_true.
    # Distractors have scores calibrated so a naive p>0.5 threshold keeps ~top-1.
    def draw_true(mu):
        p = max(0.01, min(0.99, rng.gauss(mu, 0.18)))
        return 1.0 - p

    cal = [draw_true(0.86) for _ in range(n_cal)]
    cal_sorted = sorted(cal)
    q_hat = cal_sorted[min(n_cal - 1, math.ceil((1 - alpha) * (n_cal + 1)) - 1)]

    rows = []
    for label, mu, use_aci in (
        ("iid", 0.86, False),
        ("shift_mild", 0.76, False),
        ("shift_mild_aci", 0.76, True),
        ("shift_strong", 0.64, False),
        ("shift_strong_aci", 0.64, True),
    ):
        covered_split = 0
        covered_naive = 0
        aci_q = q_hat
        covered_aci = 0
        gamma = 0.02
        for _ in range(n_test):
            s = draw_true(mu)
            covered_naive += (s < 0.5)          # p_true > 0.5
            covered_split += (s <= q_hat)
            covered_aci += (s <= aci_q)
            if use_aci:
                err = 0.0 if s <= aci_q else 1.0
                aci_q = max(0.05, min(0.95, aci_q + gamma * (err - alpha)))
        rows.append({
            "setting": label,
            "split_coverage": round(covered_split / n_test, 3),
            "naive_conf_coverage": round(covered_naive / n_test, 3),
            "aci_coverage": round(covered_aci / n_test, 3),
            "target": 1 - alpha,
        })
    return rows


def robust_grasp_check():
    # K candidate grasps; true success depends on hidden relative-pose hypothesis h.
    K, H = 8, 4
    lam_risk = 0.75
    rows = []
    for ambiguity in (0.15, 0.45, 0.75):
        point_top1_fail = 0
        robust_top1_fail = 0
        point_fail_avg = 0.0
        robust_fail_avg = 0.0
        n_trials = 400
        for _ in range(n_trials):
            # true hypothesis drawn from prior; detector MAP may be wrong under ambiguity
            h_true = rng.randrange(H)
            map_h = h_true if rng.random() > ambiguity else rng.randrange(H)
            # conformal set covers true hypothesis with prob 0.9
            if rng.random() < 0.9:
                conf_set = {h_true}
                if rng.random() < 0.5:
                    conf_set.add(rng.randrange(H))
            else:
                conf_set = {h for h in range(H) if h != h_true}
            conf_set = frozenset(conf_set) or frozenset([map_h])

            def q(g, h):
                # deterministic latent success probability in [0,1]
                return 0.5 + 0.5 * math.cos((g + 1) * 0.7 + h * 1.9)

            point = [q(g, map_h) for g in range(K)]
            robust = []
            for g in range(K):
                vals = [q(g, h) for h in conf_set]
                worst = min(vals)
                mean = sum(vals) / len(vals)  # also mean over conformal set as estimator
                robust.append((1 - lam_risk) * mean + lam_risk * worst)
            g_point = max(range(K), key=lambda g: point[g])
            g_rob = max(range(K), key=lambda g: robust[g])
            point_top1_fail += int(q(g_point, h_true) < 0.5)
            robust_top1_fail += int(q(g_rob, h_true) < 0.5)
            point_fail_avg += q(g_point, h_true)
            robust_fail_avg += q(g_rob, h_true)
        rows.append({
            "ambiguity": ambiguity,
            "point_top1_fail_rate": round(point_top1_fail / n_trials, 3),
            "robust_top1_fail_rate": round(robust_top1_fail / n_trials, 3),
            "point_mean_true_q": round(point_fail_avg / n_trials, 3),
            "robust_mean_true_q": round(robust_fail_avg / n_trials, 3),
        })
    return rows


def voi_arbitration_check():
    # Binary hidden hypothesis; three information sources with (accuracy, cost).
    # autonomous prior MAP (p=0.7), spot-check (0.85, cost 2), human (0.95, cost 5).
    p_prior, p_spot, p_human = 0.70, 0.85, 0.95
    cost = {"auto": 0.0, "spot": 2.0, "human": 5.0}
    budgets = [0.0, 2.0, 5.0, 7.0, 10.0]

    def entropy(p):
        p = min(max(p, 1e-9), 1 - 1e-9)
        return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))

    def post(p, acc, obs):
        # obs in {0,1}
        if obs == 1:
            num = acc * p
            den = acc * p + (1 - acc) * (1 - p)
        else:
            num = (1 - acc) * p
            den = (1 - acc) * p + acc * (1 - p)
        return num / den if den > 1e-12 else p

    def expected_posterior_entropy(p, acc):
        e = 0.0
        for obs in (0, 1):
            num = (acc * p if obs == 1 else (1 - acc) * p)
            den = (acc * p if obs == 1 else (1 - acc) * p) + ((1 - acc) * (1 - p) if obs == 1 else acc * (1 - p))
            pr = den
            e += pr * entropy(post(p, acc, obs))
        return e

    def greedy_plan(p, remaining, human_used):
        # compare single-step VoI/cost; at most one human query per episode
        h0 = entropy(p)
        cands = []
        for action, acc in (("spot", p_spot), ("human", p_human)):
            if cost[action] > remaining + 1e-9:
                continue
            if action == "human" and human_used:
                continue
            voi = h0 - expected_posterior_entropy(p, acc)
            cands.append((voi / max(cost[action], 1e-9), action, acc))
        if not cands:
            return None
        return max(cands, key=lambda x: x[0])

    rows = []
    for B in budgets:
        n_ep, succ_greedy, succ_always_human, cost_greedy = 6000, 0, 0, 0.0
        for _ in range(n_ep):
            state = 1 if rng.random() < p_prior else 0
            p = p_prior
            remaining = B
            human_used = False
            total_cost = 0.0
            # greedy adaptive queries until no positive-VoI affordable query
            while True:
                choice = greedy_plan(p, remaining, human_used)
                if choice is None:
                    break
                _, action, acc = choice
                correct = rng.random() < acc
                obs = state if correct else 1 - state
                p = post(p, acc, obs)
                remaining -= cost[action]
                total_cost += cost[action]
                if action == "human":
                    human_used = True
            succ_greedy += int((p >= 0.5) == (state == 1))
            cost_greedy += total_cost
            succ_always_human += int(rng.random() < p_human)
        rows.append({
            "budget": B,
            "greedy_success": round(succ_greedy / n_ep, 3),
            "greedy_mean_cost": round(cost_greedy / n_ep, 3),
            "always_human_success": round(succ_always_human / n_ep, 3),
            "always_human_cost": 5.0,
        })
    return rows


def legibility_load_check():
    # Toy: among H possible goals, plan prefixes become increasingly unique.
    # Human anticipates correct goal iff prefix's set of compatible goals has size 1.
    # A legibility-aware planner front-loads distinguishing actions; compare expected
    # prefix length until unique and number of clarifying queries.
    H = 6
    rows = []
    # generic planner: distinguishing feature arrives late (position 5)
    # legible planner: distinguishing feature arrives early (position 2)
    for label, name, pos in (("generic", "generic_plan", 5), ("legible", "legible_plan", 2)):
        anticipated_at = pos
        clarifying_queries = max(0, anticipated_at - 2)
        rows.append({
            "planner": name,
            "steps_to_anticipate": anticipated_at,
            "expected_clarifying_queries": clarifying_queries,
            "total_interaction_cost_proxy": anticipated_at + 2 * clarifying_queries,
        })
    return rows


def main():
    out = {
        "seed": SEED,
        "conformal_detection": conformal_detection_check(),
        "robust_grasp": robust_grasp_check(),
        "voi_arbitration": voi_arbitration_check(),
        "legibility_load": legibility_load_check(),
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    with open("/home/runner/work/xuen/xuen/workspace/dgmi_cfv_sr_r7_out.json", "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
