"""Synthetic mechanism check for U19 (灵感词: 物体泛化 / 安全对齐).

NOT benchmark evidence.  A DECLARED generative model, not fitted to UniBot
results.  It isolates two design questions and is reported only as a sanity
check on the two claims made in the idea section:

  Q1  Object generalization.  Is an affordance-grounded grasp layer (I36 AFG,
      regression + support-abstain) more robust than an appearance-keyed
      nearest-neighbour retrieval under (a) held-out object categories and
      (b) a spurious appearance shift?

  Q2  Safety alignment.  Does calibrating a conformal safety shield per
      *affordance bucket* (I38 SAGE) give closer-to-target conditional
      coverage than calibrating it globally when the test objects are unseen?

All numbers are properties of the declared model, NOT of UniBot.
"""
import json
import numpy as np

rng = np.random.default_rng(0)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


# ---------------------------------------------------------------------------
# Q1  object generalization
# ---------------------------------------------------------------------------
def sim_object_generalization(E=60000):
    K = 12
    a_mean = np.empty((K, 3))
    a_mean[:, 0] = rng.uniform(0.02, 0.10, K)          # grasp width
    a_mean[:, 1] = rng.uniform(0.0, 1.0, K)            # symmetry
    a_mean[:, 2] = rng.uniform(0.0, 1.0, K)            # support stability
    W = rng.normal(0, 1, size=(3, 4))
    cat_embed = a_mean @ W + rng.normal(0, 0.15, size=(K, 4))
    train_cats = np.arange(10)
    unseen_cats = np.array([10, 11])

    def sample(cats, n, spurious=False):
        c = rng.choice(cats, size=n)
        a = a_mean[c] + rng.normal(0, 0.008, size=(n, 3))
        color = np.round((a_mean[c, 0] - 0.02) / 0.08 * 3.0) / 3.0
        if spurious:
            color = rng.permutation(color)             # decouple colour at test
        emb = cat_embed[c] + rng.normal(0, 0.25, size=(n, 4))
        return c, a, emb, color

    def sample_unseen_instance(n):
        # novel object: convex combination of known affordances (in support)
        # but an appearance/colour that is off the training manifold.
        i = rng.integers(0, len(train_cats), n)
        j = rng.integers(0, len(train_cats), n)
        lam = rng.random(n)[:, None]
        a = lam * a_mean[train_cats][i] + (1 - lam) * a_mean[train_cats][j]
        a = a + rng.normal(0, 0.008, size=(n, 3))
        emb = rng.normal(0, 1.5, size=(n, 4)) + rng.normal(0, 0.3, size=(n, 4))
        color = rng.uniform(0, 1, n)
        return None, a, emb, color

    def proto(a):
        width = a[:, 0]
        off = np.stack([
            a[:, 0] * np.cos(a[:, 1] * np.pi),
            a[:, 2] * 0.01 + a[:, 0] * np.sin(a[:, 1] * np.pi),
        ], axis=1)
        return width, off

    def succ(a, ref_w, ref_o):
        w, o = proto(a)
        we = np.abs(w - ref_w)
        oe = np.linalg.norm(o - ref_o, axis=1)
        p = np.exp(-(we / 0.020) ** 2 - (oe / 0.020) ** 2)
        return rng.random(len(a)) < p

    _, atr, etr, coltr = sample(train_cats, 8000)
    w_tr, o_tr = proto(atr)
    key_app_tr = np.concatenate([0.5 * etr, 1.5 * coltr[:, None]], axis=1)
    key_aff_tr = atr
    # random-Fourier-feature ridge: a nonlinear affordance -> (width, off)
    # head that interpolates/extrapolates instead of copying a prototype.
    D = 400
    Wr = rng.normal(0, 1 / 0.05, size=(3, D))
    br = rng.uniform(0, 2 * np.pi, D)

    def rff(x):
        return np.cos(x @ Wr + br) * np.sqrt(2.0 / D)

    Ytr = np.concatenate([w_tr[:, None], o_tr], axis=1)
    Zb = np.concatenate([rff(atr), np.ones((len(atr), 1))], axis=1)
    coef = np.linalg.solve(Zb.T @ Zb + 1e-3 * np.eye(D + 1), Zb.T @ Ytr)

    def regress(x):
        return np.concatenate([rff(x), np.ones((len(x), 1))], axis=1) @ coef

    def nn(key_tr, key_q, chunk=2000):
        out = np.empty(len(key_q), dtype=np.int64)
        for i in range(0, len(key_q), chunk):
            q = key_q[i:i + chunk]
            d = ((q[:, None, :] - key_tr[None, :, :]) ** 2).sum(-1)
            out[i:i + chunk] = d.argmin(1)
        return out

    def evaluate(cond, sampler):
        _, a, emb, color = sampler(E)
        a_hat = a + rng.normal(0, 0.012, size=(E, 3))
        e_hat = emb + rng.normal(0, 0.10, size=(E, 4))
        key_app_q = np.concatenate([0.5 * e_hat, 1.5 * color[:, None]], axis=1)

        ia = nn(key_app_tr, key_app_q)
        s_app = succ(a, w_tr[ia], o_tr[ia])

        iff = nn(key_aff_tr, a_hat)
        s_aff = succ(a, w_tr[iff], o_tr[iff])

        pred = regress(a_hat)
        s_reg = succ(a, pred[:, 0], pred[:, 1:3])

        dmin = np.sqrt(((a_hat[:, None, :] - key_aff_tr[None, :, :]) ** 2)
                       .sum(-1).min(1))
        abst = dmin > 0.035
        pred_ab = pred.copy()
        pred_ab[abst, 0] = 0.055          # conservative generic half-open grasp
        pred_ab[abst, 1:] = 0.0
        s_reg_ab = succ(a, pred_ab[:, 0], pred_ab[:, 1:3])

        return {
            "appearance_keyed": float(s_app.mean()),
            "affordance_nn": float(s_aff.mean()),
            "affordance_rff_ridge": float(s_reg.mean()),
            "affordance_rff_ridge+abstain": float(s_reg_ab.mean()),
            "abstain_rate": float(abst.mean()),
        }

    results = {
        "seen": evaluate("seen", lambda n: sample(train_cats, n)),
        "unseen_instance": evaluate("unseen_instance", sample_unseen_instance),
        "unseen_affordance": evaluate(
            "unseen_affordance", lambda n: sample(unseen_cats, n)),
        "spurious_shift": evaluate(
            "spurious_shift", lambda n: sample(train_cats, n, spurious=True)),
    }
    return results


# ---------------------------------------------------------------------------
# Q2  safety alignment / conditional conformal coverage
# ---------------------------------------------------------------------------
def _conformal_q(res, alpha):
    n = len(res)
    k = int(np.ceil((n + 1) * (1 - alpha)))
    return float(np.sort(res)[min(k, n) - 1])


def sim_safety(E=60000, alpha=0.10, d=0.15):
    B = 3
    u_star = np.array([0.35, 0.50, 0.65])        # safe aggressiveness per bucket
    p_hat = lambda u: sigmoid(8.0 * (u - 0.50))   # object-agnostic critic

    def true_cost(u, b):
        return sigmoid(8.0 * (u - u_star[b]))

    train_buckets = np.array([0] * 6 + [1] * 3 + [2] * 1)  # skewed calibration
    U, Bd, C = [], [], []
    for b in train_buckets:
        n = 2000
        u = rng.uniform(0, 1, n)
        c = true_cost(u, b) + rng.normal(0, 0.03, n)
        U.append(u); Bd.append(np.full(n, b)); C.append(c)
    U = np.concatenate(U); Bd = np.concatenate(Bd); C = np.concatenate(C)
    res = C - p_hat(U)
    q_global = _conformal_q(res, alpha)
    q_bucket = {b: _conformal_q(res[Bd == b], alpha) for b in range(B)}

    def run(mode, fallback=0.05):
        b = rng.integers(0, B, E)
        u = rng.uniform(0, 1, E)
        if mode == "none":
            allow = np.ones(E, bool)
        elif mode in ("global", "identity"):
            allow = p_hat(u) + q_global <= d
        elif mode == "bucket":
            allow = np.array([p_hat(u[i]) + q_bucket[b[i]] <= d
                              for i in range(E)])
        u_exec = np.where(allow, u, fallback)
        c_exec = true_cost(u_exec, b) + rng.normal(0, 0.03, E)
        return {
            "violation_rate": float((c_exec > d).mean()),
            "success_proxy": float(u_exec.mean()),
            "allow_rate": float(allow.mean()),
        }

    out = {m: run(m) for m in ("none", "global", "identity", "bucket")}

    N = 30000
    bt = rng.integers(0, B, N)
    ut = rng.uniform(0, 1, N)
    ct = true_cost(ut, bt) + rng.normal(0, 0.03, N)
    cov = {}
    for name, q in (("global", {b: q_global for b in range(B)}),
                    ("bucket", q_bucket)):
        cov[name] = {}
        for b in range(B):
            m = bt == b
            ucb = p_hat(ut[m]) + q[b]
            cov[name][str(b)] = float((ct[m] <= ucb + 1e-12).mean())
    out["conditional_coverage"] = cov
    out["conformal_q"] = {"global": q_global,
                          "bucket": {str(k): v for k, v in q_bucket.items()}}
    return out


# ---------------------------------------------------------------------------
# Q2b  human-interference priority (yield ordering)
# ---------------------------------------------------------------------------
def sim_human(E=60000, d=0.15, p_human=0.25, detect_recall=0.90):
    B = 3
    u_star = np.array([0.35, 0.50, 0.65])
    p_hat = lambda u: sigmoid(8.0 * (u - 0.50))
    true_cost = lambda u, b: sigmoid(8.0 * (u - u_star[b]))
    q_bucket = {b: 0.08 for b in range(B)}

    def run(human_aware):
        b = rng.integers(0, B, E)
        u = rng.uniform(0, 1, E)
        c = true_cost(u, b) + rng.normal(0, 0.03, E)
        human = rng.random(E) < p_human
        detected = human & (rng.random(E) < detect_recall)
        allow = np.array([p_hat(u[i]) + q_bucket[b[i]] <= d for i in range(E)])
        if human_aware:
            allow = allow & ~detected
        u_exec = np.where(allow, u, 0.05)
        human_viol = human & (u_exec > 0.10)
        task_viol = (~human) & (c > d)
        return {
            "violation_rate": float((human_viol | task_viol).mean()),
            "human_violation_rate": float(human_viol.mean()),
            "success_proxy": float(u_exec.mean()),
        }

    return {"no_priority": run(False), "human_priority": run(True)}


if __name__ == "__main__":
    out = {
        "declared_model": "synthetic; not fitted to UniBot; not benchmark evidence",
        "object_generalization": sim_object_generalization(),
        "safety_alignment": sim_safety(),
        "human_priority": sim_human(),
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
