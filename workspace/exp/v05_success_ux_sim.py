"""Round-5 toy reliability / power calculations for the UniBot challenge.

NOT robot results.  Pure analytic + Monte-Carlo sanity checks for:
  1) success-rate gain from failure detection + bounded retries;
  2) precision required for a failure detector not to over-trigger;
  3) leaderboard noise for 32 tasks x 10 scenarios = 320 episodes.
"""
import json
import math
import numpy as np

rng = np.random.default_rng(20261228)


def q_with_retries(p, alpha, gamma=1.0, R=0):
    """Pass prob of one checkpoint with <=R retries.
    Failure is detected with prob alpha, recovery/restore succeeds with
    prob gamma, then the checkpoint is re-attempted with pass prob p.
    q_0 = p; q_R = p + (1-p) * alpha * gamma * q_{R-1}.
    """
    q = p
    for _ in range(R):
        q = p + (1.0 - p) * alpha * gamma * q
    return q


def mc_checkpoint(p, alpha, gamma, R, n=200_000):
    """Monte-Carlo check of q_with_retries."""
    r = rng.random((n, R + 1))
    ok = np.zeros(n, dtype=bool)
    alive = np.ones(n, dtype=bool)  # still can continue
    # process attempts; each failed detected attempt consumes a retry
    attempts_left = np.full(n, R)
    # simple loop over at most R+1 attempts
    for k in range(R + 1):
        attempt = r[:, k] < p
        ok |= alive & attempt
        failed = alive & ~attempt
        if k == R:
            break
        # failed & detected & restore succeeds -> alive stays 1 for next attempt
        det = rng.random(n) < alpha
        restore = rng.random(n) < gamma
        alive = failed & det & restore
    return float(ok.mean())


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def main():
    out = {"note": "toy analytic + Monte-Carlo; not robot results", "reliability": [], "precision": [], "power": []}

    # 1) task success with m checkpoints, base per-checkpoint pass p
    for m in (2, 3, 4, 5):
        for p in (0.70, 0.75, 0.80, 0.85):
            base = p ** m
            row = {"m": m, "p": p, "no_recovery": base, "cases": {}}
            for label, alpha, gamma, R in [
                ("a0.7_g0.9_R1", 0.70, 0.90, 1),
                ("a0.7_g0.9_R2", 0.70, 0.90, 2),
                ("a0.9_g1.0_R2", 0.90, 1.00, 2),
            ]:
                q = q_with_retries(p, alpha, gamma, R)
                row["cases"][label] = q ** m
            out["reliability"].append(row)

    # Monte-Carlo sanity-check one case
    mc = mc_checkpoint(0.75, 0.7, 0.9, 2)
    exact = q_with_retries(0.75, 0.7, 0.9, 2)
    out["mc_check"] = {"mc": mc, "exact": exact}

    # 2) detector precision vs false-positive rate
    for p in (0.70, 0.75, 0.80):
        for alpha in (0.7, 0.9):
            for beta in (0.01, 0.05, 0.10):
                fail = 1 - p
                tp = alpha * fail
                fp = beta * p
                prec = tp / (tp + fp) if tp + fp > 0 else 0.0
                out["precision"].append({
                    "p": p, "alpha": alpha, "beta": beta,
                    "precision": prec, "recall": alpha,
                })

    # 3) leaderboard binomial noise at n=320 (32 tasks x 10 scenarios), p~0.30
    for p in (0.20, 0.30, 0.40):
        n = 320
        k = int(round(p * n))
        lo, hi = wilson(k, n)
        out["power"].append({
            "p": p, "n": n, "k": k,
            "se": math.sqrt(p * (1 - p) / n),
            "wilson95": [lo, hi],
            "halfwidth_pts": 50 * (hi - lo),
        })
    for n in (10, 320):
        p = 0.30
        lo, hi = wilson(int(round(p * n)), n)
        out["power"].append({"p": p, "n": n, "k": int(round(p * n)),
                             "se": math.sqrt(p * (1 - p) / n),
                             "wilson95": [lo, hi],
                             "halfwidth_pts": 50 * (hi - lo)})

    # rough two-proportion detectable difference at n=320 each, 80% power, alpha=.05
    p1 = 0.30
    p2 = 0.35
    se = math.sqrt(p1 * (1 - p1) / 320 + p2 * (1 - p2) / 320)
    out["power_note"] = {
        "delta_5pts_z": (p2 - p1) / se,
        "approx_detectable_80pct_pts": 50 * 2.8 * math.sqrt(2 * 0.3 * 0.7 / 320),
    }

    with open("/home/runner/work/xuen/xuen/workspace/exp/v05_success_ux_results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("mc_check", mc, "exact", exact)
    for m in (2, 4, 5):
        for p in (0.70, 0.75, 0.80):
            rows = [r for r in out["reliability"] if r["m"] == m and r["p"] == p][0]
            print(f"m={m} p={p}: no={rows['no_recovery']:.3f} " +
                  " ".join(f"{k}={v:.3f}" for k, v in rows["cases"].items()))
    print("power 320 p=0.3:", [r for r in out["power"] if r["n"] == 320 and r["p"] == 0.3][0])
    print("power 10 p=0.3:", [r for r in out["power"] if r["n"] == 10][0])
    print("power_note", out["power_note"])


if __name__ == "__main__":
    main()
