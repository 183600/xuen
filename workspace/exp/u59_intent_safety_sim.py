"""U59 intent-understanding x safety-alignment synthetic mechanism check.

NOT benchmark evidence. Four toy checks:
  C1 Risk-budget allocation: episode chance constraint delta_ep split over
     H chunks/stages by union bound; compare independent union vs Bonferroni.
  C2 Active disambiguation VOI: two-hypothesis grounding with prior p,
     symmetric observation channel accuracy q, probe cost c, wrong-commit
     loss L; show probe is valuable only in an ambiguity band.
  C3 Ambiguity -> conservatism monotonicity: r_eff = E_b[r] + lambda_H H(b);
     a mean-preserving spread of b leaves E_b[r] unchanged but raises H and
     shrinks the admissible set {a: r_eff <= delta}.
  C4 Risk-aversion Pareto toy: varying lambda trades expected success for
     violation probability; report the synthetic frontier.
"""
import json, math

OUT = "/home/runner/work/xuen/xuen/workspace/exp/u59_intent_safety_sim_results.json"


def c1_risk_budget(delta_ep=0.05, hs=(10, 20, 30, 50, 100)):
    rows = []
    for H in hs:
        dc = delta_ep / H
        indep = 1.0 - (1.0 - dc) ** H
        rows.append(dict(H=H, delta_chunk_bonf=round(dc, 6),
                         episode_indep=round(indep, 5),
                         delta_ep=delta_ep))
    return rows


def map_correctness(p, q):
    # P(MAP correct) for binary symmetric channel q after one observation
    if p <= 0.0 or p >= 1.0:
        return max(p, 1 - p)
    # obs=1: joint (p*q, (1-p)*(1-q)); obs=0: (p*(1-q), (1-p)*q)
    return max(p * q, (1 - p) * (1 - q)) + max(p * (1 - q), (1 - p) * q)


def c2_voi(q=0.85, cost=0.02, loss=1.0):
    rows = []
    for p in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99):
        after = map_correctness(p, q)
        gain_acc = after - p
        gain_val = gain_acc * loss - cost
        rows.append(dict(p=p, acc_no_probe=round(p, 4),
                         acc_after_probe=round(after, 4),
                         gain_acc=round(gain_acc, 4),
                         net_gain=round(gain_val, 4),
                         probe=bool(gain_val > 0)))
    return rows


def c3_monotonicity(lam_H=0.5, delta=0.55):
    # intent y in {0,1}; candidate action a in [0,1]; r(a,y)=|a-y|
    # belief b=(p,1-p) vs mean-preserving spread b' = 0.5 + 0.5*(p-0.5)
    def h(pp):
        if pp <= 0.0 or pp >= 1.0:
            return 0.0
        return -(pp * math.log2(pp) + (1 - pp) * math.log2(1 - pp))

    def admissible(pp):
        n = 0
        for i in range(101):
            a = i / 100.0
            er = pp * abs(a - 1.0) + (1 - pp) * abs(a - 0.0)
            if er + lam_H * h(pp) <= delta:
                n += 1
        return n

    rows = []
    for p in (0.95, 0.85, 0.75, 0.65, 0.55, 0.5):
        p_spread = 0.5 + 0.5 * (p - 0.5)
        er_min = min(p, 1.0 - p)
        rows.append(dict(
            p=p, p_spread=round(p_spread, 4),
            H=round(h(p), 4), H_spread=round(h(p_spread), 4),
            r_eff_min=round(er_min + lam_H * h(p), 4),
            r_eff_min_spread=round(min(p_spread, 1 - p_spread) + lam_H * h(p_spread), 4),
            admissible=admissible(p),
            admissible_spread=admissible(p_spread),
            subset=admissible(p_spread) <= admissible(p),
        ))
    return rows


def c4_pareto(lam_list=(0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0)):
    # Actions with (success, violation) on a toy frontier:
    # risky: succ=0.70, viol=0.30; mid: 0.62, 0.12; safe: 0.50, 0.02;
    # ultra-safe: 0.30, 0.0. Choose max succ - lam*viol + lam*delta (delta=0.05).
    ops = [(0.70, 0.30), (0.62, 0.12), (0.50, 0.02), (0.30, 0.0)]
    rows = []
    for lam in lam_list:
        best = max(ops, key=lambda o: o[0] - lam * max(0.0, o[1] - 0.05))
        rows.append(dict(lam=lam, success=best[0], violation=best[1],
                         objective=round(best[0] - lam * max(0.0, best[1] - 0.05), 4)))
    return rows


def main():
    out = dict(
        c1_risk_budget=c1_risk_budget(),
        c2_voi=c2_voi(),
        c3_monotonicity=c3_monotonicity(),
        c4_pareto=c4_pareto(),
        note="synthetic mechanism check only; not benchmark evidence",
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
