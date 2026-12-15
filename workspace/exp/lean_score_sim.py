"""Round U-C1 synthetic mechanism check: USE (Unit-Score Economics) portfolio.

NOT benchmark evidence.  Isolates one question raised by the two inspiration
words (business model x lightweight design):

  Under a hidden leaderboard (no direct score signal), a hard compute budget B
  and a hard p99-latency cap L, does a *portfolio* allocator that
  (a) treats a lightweight enabler as a capacity asset (it discounts the p99
      latency of every other capability) rather than scoring it on its own tiny
      direct gain,
  (b) spends a little compute on value-of-information re-estimation, and
  (c) screens candidates with a lower-confidence bound,
  beat naive per-idea ROI greedy / "do every cheap ablation" / "fund all"?

Generative model (declared, not fit):
  K capabilities.  Normal capability i has latent true score gain mu_i, compute
  cost c_i, own latency dl_i, surrogate noise sigma_i.  An enabler has small
  mu, small own latency, and a multiplier rho<1 applied to the p99 latency of
  ALL other funded capabilities (this is the "lightweight design" externality:
  token pruning / a smaller student makes every downstream chunk cheaper).
  A set S is feasible iff
        sum_{i in S} c_i <= B
    and L0 + rho(S) * sum_{normal in S} dl + sum_{enabler in S} dl <= L,
  where rho(S) = min rho of funded enablers (1.0 if none), L0 = base latency.
  Realized score = sum_{i in S} mu_i (+ tiny execution noise).
  The allocator never sees mu; it sees g_hat_i = mu_i + N(0, sigma_i) and can
  pay C_VOI per re-sample to shrink sigma.  Greedy is *myopic*: it never pays to
  fund a low-direct-value enabler, so it under-uses the latency budget.
"""
import itertools
import json
import math
import os
import random
import statistics

K = 10
N_ENABLER = 2
C_VOI = 3.0
Z_LCB = 1.0
L0 = 150.0


def gen_instance(rng):
    ideas = []
    for i in range(K):
        if i < N_ENABLER:
            ideas.append(dict(mu=rng.uniform(0.2, 1.0), c=rng.uniform(15, 35),
                              dl=rng.uniform(10, 50), rho=rng.uniform(0.45, 0.65),
                              sig=rng.uniform(0.3, 0.8), enabler=True))
        else:
            ideas.append(dict(mu=rng.uniform(1.5, 6.0), c=rng.uniform(10, 40),
                              dl=rng.uniform(80, 200), rho=1.0,
                              sig=rng.uniform(0.4, 1.2), enabler=False))
    return ideas


def estimate(rng, ideas, voi_ids):
    gh, se = [], []
    for i, idea in enumerate(ideas):
        n = 1 + (1 if i in voi_ids else 0)
        s = sum(idea["mu"] + rng.gauss(0.0, idea["sig"]) for _ in range(n)) / n
        gh.append(s)
        se.append(idea["sig"] / math.sqrt(n))
    return gh, se


def latency(ideas, S):
    if not S:
        return L0
    rho = min((ideas[i]["rho"] for i in S if ideas[i]["enabler"]), default=1.0)
    normal = sum(ideas[i]["dl"] for i in S if not ideas[i]["enabler"])
    own = sum(ideas[i]["dl"] for i in S if ideas[i]["enabler"])
    return L0 + rho * normal + own


def feasible(ideas, S, B, L):
    return sum(ideas[i]["c"] for i in S) <= B and latency(ideas, S) <= L


def fill(order, ideas, gh, B, L, seed=()):
    S = list(seed)
    for i in order:
        if i in S:
            continue
        if gh[i] <= 0 and not ideas[i]["enabler"]:
            continue
        if feasible(ideas, S + [i], B, L):
            S.append(i)
    return S


def greedy(rng, ideas, B, L):
    gh, _ = estimate(rng, ideas, set())
    order = sorted(range(K), key=lambda i: gh[i] / ideas[i]["c"], reverse=True)
    return fill(order, ideas, gh, B, L)


def cheap_first(rng, ideas, B, L):
    gh, _ = estimate(rng, ideas, set())
    return fill(sorted(range(K), key=lambda i: ideas[i]["c"]), ideas, gh, B, L)


def fund_all(rng, ideas, B, L):
    gh, _ = estimate(rng, ideas, set())
    return fill(sorted(range(K), key=lambda i: gh[i], reverse=True), ideas, gh, B, L)


def use(rng, ideas, B, L):
    point = [i["mu"] + rng.gauss(0.0, i["sig"]) for i in ideas]
    ranked = sorted(range(K), key=lambda i: point[i] / ideas[i]["c"], reverse=True)
    voi, spent = set(), 0.0
    for i in ranked[: K // 2]:
        if spent + C_VOI <= B:
            voi.add(i)
            spent += C_VOI
    gh, se = estimate(rng, ideas, voi)
    B_eff = B - spent
    pool = [i for i in range(K)
            if ideas[i]["enabler"] or (gh[i] - Z_LCB * se[i]) > 0.0]
    enablers = [i for i in pool if ideas[i]["enabler"]]
    normals = [i for i in pool if not ideas[i]["enabler"]]
    best, best_val = [], -1e18
    for r in range(len(enablers) + 1):
        for combo in itertools.combinations(enablers, r):
            base = list(combo)
            if not feasible(ideas, base, B_eff, L):
                continue
            order = sorted(normals,
                           key=lambda i: gh[i] / ideas[i]["c"], reverse=True)
            S = fill(order, ideas, gh, B_eff, L, seed=base)
            val = sum(gh[i] for i in S)
            if val > best_val + 1e-9:
                best, best_val = S, val
    return best


STRATS = {"greedy": greedy, "cheap_first": cheap_first,
          "fund_all": fund_all, "use": use}


def run(seed=0, trials=400):
    rng = random.Random(seed)
    rows = []
    for noise_scale in (0.5, 1.0, 1.75):
        for tight in (0.5, 0.7, 0.9):
            scores = {k: [] for k in STRATS}
            enf = {k: [] for k in STRATS}
            wins = 0
            for _ in range(trials):
                ideas = gen_instance(rng)
                for idea in ideas:
                    idea["sig"] *= noise_scale
                B = tight * sum(i["c"] for i in ideas)
                L = 900.0
                got = {}
                for name, fn in STRATS.items():
                    S = fn(rng, ideas, B, L)
                    got[name] = sum(ideas[i]["mu"] for i in S) + rng.gauss(0, 0.05)
                    scores[name].append(got[name])
                    enf[name].append(sum(1 for i in S if not ideas[i]["enabler"]))
                if got["use"] > got["greedy"] + 1e-9:
                    wins += 1
            rows.append({
                "noise_scale": noise_scale, "budget_tight": tight,
                "mean": {k: round(statistics.mean(v), 3) for k, v in scores.items()},
                "use_vs_greedy_win": round(wins / trials, 3),
                "funded_normal": {k: round(statistics.mean(v), 2)
                                  for k, v in enf.items()},
            })
    return rows


if __name__ == "__main__":
    rows = run()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "lean_score_results.json")
    json.dump(rows, open(out, "w"), indent=2)
    names = ["greedy", "cheap_first", "fund_all", "use"]
    print(f"{'noise':>5} {'tight':>5} | " +
          " | ".join(f"{n:>11}" for n in names) + " | win(use>greedy)")
    for r in rows:
        print(f"{r['noise_scale']:>5} {r['budget_tight']:>5} | " +
              " | ".join(f"{r['mean'][n]:>11.2f}" for n in names) +
              f" | {r['use_vs_greedy_win']:.2f}")
