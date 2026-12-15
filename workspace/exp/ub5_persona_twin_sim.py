"""Round U-B5 mechanism check: task persona allocation x digital-twin sim2real loop.

Level B (synthetic mechanism check). NOT benchmark / robot-success evidence.
Declared generative models, not fit to the real board.

Two questions raised by the round's inspiration words
"用户画像 (user persona)" and "仿真到现实 (sim-to-real)":

Part A (task persona -> training-task coreset):
  T=32 tasks carry a latent persona p_i in R^4
  (contact demand, deformability, precision, horizon).  A global mixture w over
  a chosen subset S of tasks determines held-out success of task i through a
  transfer kernel K and a far-trainer penalty:
      E_i   = sum_{j in S} w_j * exp(-||p_i-p_j||^2 / (2 h^2))   (coverage)
      neg_i = kappa * sum_{j in S} w_j * relu(d_ij - d0)^2        (far penalty)
      succ_i= sigmoid(base_i + beta*log1p(E_i/eps) - neg_i)
  Compare, at a fixed data budget |S|=k=8 (weight 1/k each):
      full_uniform   : all T tasks (expensive baseline)
      random_subset  : k tasks sampled uniformly at random
      persona_kcenter: farthest-point (k-center) cover of persona space
      persona_medoid : k-means medoids of persona space
  Question: does an *unsupervised* task persona pick a small training subset
  that keeps held-out mean success and protects the worst cluster, i.e. buys
  negative-transfer protection without labels or extra data?

Part B (digital twin -> sim-to-real calibration):
  True plant parameters theta* = [friction, gain, latency].  A digital twin
  predicts success and safety risk for each action.  A scarce "eval slot"
  returns a noisy observation (success, unsafe flag) after deployment.  The
  twin is a particle posterior over a theta grid, updated by likelihood.
  Compare:
      fixed_twin      : wrong prior, never updated
      calibrated      : likelihood update from eval-slot observations
      calibrated_guard: calibrated + posterior-uncertainty safety fallback
  Objective = *safe* success (an unsafe action zeroes the score).  Metrics:
  parameter gap, safe success, unsafe rate, regret vs safe oracle, episodes to
  converge.
  Question: does a wrong twin choose a high-risk action that the true plant
  punishes, and do a few eval-slot observations close the gap enough to recover
  safe success -- and does a guard buy safety before calibration converges?

Run:  PYTHONPATH=<repo>/workspace/.pylibs python3 exp/ub5_persona_twin_sim.py
"""
import json
import os

import numpy as np

SEED = 20261215
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ub5_persona_twin_results.json")


# --------------------------------------------------------------------------
# Part A: task persona -> training-task coreset
# --------------------------------------------------------------------------
CLASSES = ["free", "precision", "deformable", "contact"]
CLASS_CENTERS = np.array([
    [0.10, 0.05, 0.10, 0.20],   # free
    [0.35, 0.05, 0.95, 0.25],   # precision
    [0.40, 0.95, 0.30, 0.45],   # deformable
    [0.95, 0.20, 0.55, 0.70],   # contact-rich
])
PER_CLASS = 8


def make_tasks(rng, noise=0.05):
    personas, labels = [], []
    for ci, c in enumerate(CLASS_CENTERS):
        for _ in range(PER_CLASS):
            personas.append(np.clip(c + rng.normal(0.0, noise, size=4), 0.0, 1.0))
            labels.append(ci)
    return np.array(personas), np.array(labels)


def dist2(personas):
    return ((personas[:, None, :] - personas[None, :, :]) ** 2).sum(-1)


def success(personas, S, base, beta, kappa, eps, h2, d0):
    d2 = dist2(personas)
    w = np.zeros(len(personas))
    w[S] = 1.0 / len(S)
    K = np.exp(-d2 / (2 * h2))
    E = (w[None, :] * K).sum(1)
    neg = kappa * (w[None, :] * np.maximum(np.sqrt(d2) - d0, 0.0) ** 2).sum(1)
    return 1.0 / (1.0 + np.exp(-(base + beta * np.log1p(E / eps) - neg)))


def kcenter(personas, k):
    # farthest-point sampling; start from the medoid of all points
    d2 = dist2(personas)
    start = int(np.argmin(d2.sum(1)))
    S = [start]
    while len(S) < k:
        mind = d2[:, S].min(1)
        S.append(int(np.argmax(mind)))
    return np.array(S)


def kmeans(X, k, rng, iters=100):
    centers = [X[rng.integers(len(X))]]
    for _ in range(1, k):
        d2 = np.min(((X[:, None, :] - np.array(centers)[None]) ** 2).sum(-1), axis=1)
        centers.append(X[rng.choice(len(X), p=d2 / d2.sum())])
    C = np.array(centers)
    for _ in range(iters):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        newC = np.array([X[lab == j].mean(0) if np.any(lab == j) else C[j]
                         for j in range(k)])
        if np.allclose(newC, C):
            break
        C = newC
    lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
    return lab


def medoids(personas, k, rng):
    lab = kmeans(personas, k, rng)
    d2 = dist2(personas)
    S = []
    for c in np.unique(lab):
        idx = np.where(lab == c)[0]
        S.append(int(idx[np.argmin(d2[np.ix_(idx, idx)].sum(1))]))
    return np.array(S)


def coverage_radius(personas, S):
    d2 = dist2(personas)
    return float(np.sqrt(d2[:, S].min(1)).max())


def part_a(rng):
    personas, labels = make_tasks(rng)
    T = len(personas)
    base = np.full(T, -0.5)
    beta, eps, kappa, h2, d0 = 1.2, 0.02, 3.0, 0.06, 0.5
    k = 8
    rows = []
    # random subsets averaged over 20 draws
    rand_means, rand_mins, rand_rads = [], [], []
    for s in range(20):
        S = np.random.default_rng(SEED + s).choice(T, size=k, replace=False)
        sc = success(personas, S, base, beta, kappa, eps, h2, d0)
        rand_means.append(sc.mean()); rand_mins.append(sc.min())
        rand_rads.append(coverage_radius(personas, S))
    rows.append({"alloc": "random_subset", "mean": float(np.mean(rand_means)),
                 "min": float(np.mean(rand_mins)), "std": float(np.std(rand_means)),
                 "coverage_radius": float(np.mean(rand_rads)), "k": k})
    for name, S in [
        ("full_uniform", np.arange(T)),
        ("persona_kcenter", kcenter(personas, k)),
        ("persona_medoid", medoids(personas, k, np.random.default_rng(SEED + 3))),
    ]:
        sc = success(personas, S, base, beta, kappa, eps, h2, d0)
        rows.append({"alloc": name, "mean": float(sc.mean()),
                     "min": float(sc.min()), "std": float(sc.std()),
                     "coverage_radius": coverage_radius(personas, S),
                     "k": int(len(S))})
    # per-cluster min success for the two extremes (diagnostic)
    diag = {}
    for name, S in [("random_subset", np.random.default_rng(SEED).choice(T, size=k, replace=False)),
                    ("persona_kcenter", kcenter(personas, k))]:
        sc = success(personas, S, base, beta, kappa, eps, h2, d0)
        diag[name] = {CLASSES[c]: float(sc[labels == c].min())
                      for c in range(len(CLASSES))}
    return {"tasks": T, "classes": CLASSES, "per_class": PER_CLASS,
            "budget_k": k, "beta": beta, "kappa": kappa, "rows": rows,
            "per_class_min_success": diag}


# --------------------------------------------------------------------------
# Part B: digital twin -> sim-to-real calibration
# --------------------------------------------------------------------------
# theta = [friction, gain, latency]
THETA_STAR = np.array([0.15, 0.85, 0.20])
PRIOR = np.array([0.70, 0.60, 0.50])


def _sig(x):
    return 1.0 / (1.0 + np.exp(-x))


def fast_success(th):
    return _sig(4.0 * (th[..., 1] - 0.5) - 2.0 * (th[..., 2] - 0.3))


def fast_risk(th):
    # high when friction is low
    return _sig(8.0 * (0.35 - th[..., 0]))


def action_stats(th, a):
    fs, fr = fast_success(th), fast_risk(th)
    if a == 0:                      # fast
        return fs, fr
    return fs - 0.12, fr * 0.25     # conservative: slightly lower success, much safer


SAFE = 0.5   # risk > SAFE counts as unsafe


def part_b(rng, n_episodes=80, noise=0.06):
    grid_axes = [np.linspace(0.0, 1.0, 13)] * 3
    G = np.stack(np.meshgrid(*grid_axes, indexing="ij"), -1).reshape(-1, 3)
    success_grid = np.stack([action_stats(G, a)[0] for a in (0, 1)], 1)   # Ng x 2
    risk_grid = np.stack([action_stats(G, a)[1] for a in (0, 1)], 1)

    def init_particles():
        w = np.exp(-((G - PRIOR) ** 2).sum(1) / (2 * 0.16 ** 2))
        return w / w.sum()

    def oracle_safe_action():
        s = success_grid[np.argmin(((G - THETA_STAR) ** 2).sum(1))]
        r = risk_grid[np.argmin(((G - THETA_STAR) ** 2).sum(1))]
        feasible = [a for a in (0, 1) if r[a] <= SAFE]
        if not feasible:
            return 1
        return max(feasible, key=lambda a: s[a])

    def choose(weights, guard):
        ms = weights @ success_grid           # (2,)
        mr = weights @ risk_grid
        mv = weights @ (success_grid ** 2) - ms ** 2
        chosen, forced = 0, False
        best = -1e9
        for a in (0, 1):
            # point risk filter for everyone; the guard additionally uses an
            # optimistic-uncertainty (pessimistic-risk) upper bound
            ub_risk = mr[a] + (1.5 * np.sqrt(max(mv[a], 1e-9)) if guard else 0.0)
            if ub_risk > SAFE:
                score = -1e9 - ub_risk
            else:
                score = ms[a]
            if score > best:
                best, chosen = score, a
        # guard: if nothing is feasible under the pessimistic bound, fall back
        if guard and best < -1e8:
            chosen, forced = 1, True
        return chosen, forced

    def true_stats(a):
        return action_stats(THETA_STAR, a)

    def run(mode):
        weights = init_particles()
        gap, safe_succ, unsafe, regret = [], [], [], []
        oracle_a = oracle_safe_action()
        o_s, o_r = true_stats(oracle_a)
        oracle_safe_succ = o_s if o_r <= SAFE else 0.0
        for t in range(n_episodes):
            guard = (mode == "calibrated_guard")
            a, forced = choose(weights, guard)
            s_true, r_true = true_stats(a)
            unsafe_t = r_true > SAFE
            # eval-slot observation: success + unsafe flag, noisy success
            y_s = float(np.clip(s_true + rng.normal(0, noise), 0, 1))
            y_u = unsafe_t
            gap.append(float(np.sqrt(((weights @ G - THETA_STAR) ** 2).mean())))
            safe_succ.append(0.0 if unsafe_t else s_true)
            unsafe.append(float(unsafe_t))
            regret.append(oracle_safe_succ - (0.0 if unsafe_t else s_true))
            if mode != "fixed_twin":
                lik = (np.exp(-((success_grid[:, a] - y_s) ** 2) / (2 * noise ** 2))
                       * np.where((risk_grid[:, a] > SAFE) == y_u, 1.0, 0.08))
                weights = weights * lik
                if weights.sum() < 1e-12:
                    weights = init_particles()
                weights = weights / weights.sum()
                weights = 0.9 * weights + 0.1 * init_particles()   # temper
        a_final, _ = choose(weights, mode == "calibrated_guard")
        sf, rf = true_stats(a_final)
        final_safe = sf if rf <= SAFE else 0.0
        # episodes until unsafe rate in a trailing window stays <= 0.1
        conv = None
        for t in range(n_episodes):
            if np.mean(unsafe[t:]) <= 0.1:
                conv = t
                break
        return {"mode": mode,
                "gap_initial": gap[0],
                "gap_final": float(np.mean(gap[-5:])),
                "safe_success_mean": float(np.mean(safe_succ)),
                "safe_success_late": float(np.mean(safe_succ[-20:])),
                "unsafe_rate": float(np.mean(unsafe)),
                "unsafe_late": float(np.mean(unsafe[-20:])),
                "regret_mean": float(np.mean(regret)),
                "final_choice": int(a_final),
                "final_choice_safe_success": float(final_safe),
                "converge_episode_unsafe<=0.1": conv}

    return {"theta_star": THETA_STAR.tolist(), "prior": PRIOR.tolist(),
            "safety_threshold": SAFE, "noise": noise, "episodes": n_episodes,
            "runs": [run(m) for m in ("fixed_twin", "calibrated", "calibrated_guard")]}


def main():
    out = {
        "meta": {"seed": SEED, "level": "B mechanism check; not benchmark evidence",
                 "part_a": "task persona -> training-task coreset",
                 "part_b": "digital-twin sim-to-real calibration from eval slots"},
        "A_persona_coreset": part_a(np.random.default_rng(SEED)),
        "B_twin_calibration": part_b(np.random.default_rng(SEED + 7)),
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print("== Part A: held-out success (budget k=8) ==")
    for r in out["A_persona_coreset"]["rows"]:
        print(f"{r['alloc']:>16}: mean={r['mean']:.4f} min={r['min']:.4f} "
              f"radius={r['coverage_radius']:.3f}")
    print("per-class min success:", out["A_persona_coreset"]["per_class_min_success"])
    print("== Part B: twin calibration ==")
    for r in out["B_twin_calibration"]["runs"]:
        print(f"{r['mode']:>17}: gap {r['gap_initial']:.3f}->{r['gap_final']:.3f}  "
              f"safe_succ {r['safe_success_mean']:.3f}  unsafe {r['unsafe_rate']:.3f}  "
              f"regret {r['regret_mean']:.3f}  conv {r['converge_episode_unsafe<=0.1']}")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
