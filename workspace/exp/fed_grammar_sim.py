"""U24/FedSkill pilot: federated low-rank "action grammar" toy.

Mechanism only, NOT a leaderboard number. Four falsifiable questions:

  Q1. Under heterogeneous tasks (non-IID) with RICH per-task data, is federated
      sharing even worth it for KNOWN tasks? (We suspect: no.)
  Q2. In the SCARCE regime, does a shared low-rank grammar + private residual
      beat pooled-single-model and independent-per-task models?
  Q3. As the shared rank r grows, what is the personalization/generalization
      frontier for known tasks vs few-shot UNSEEN objects?
  Q4. When does the shared-grammar premise break (residual-fraction sweep)?

Generative model = a linearised "one shared action grammar, many readouts":
    a_k = a_bar + U0 b_k + s*eps_k ,  b_k~N(0,diag(lam)), eps~N(0,I)
    y   = x^T a_k + noise,            x~N(0,I_d)
Personalized FL == empirical-Bayes partial pooling of the local readout toward
the shared prior (a_bar, S). Low-rank sharing = share only the top-r
eigen-directions of S ("consensus grammar"); residual stays private.
Few-shot unseen uses min-norm projection into the shared subspace + EB prior.
"""
import json
import numpy as np

D, K, R0 = 24, 32, 6
OBS_SIG = 0.5
RIDGE = 1e-3
LAM = np.array([3.0, 2.2, 1.6, 1.1, 0.8, 0.5])


def build(seed=2401, s_res=0.18):
    rng = np.random.default_rng(seed)
    a_bar = rng.normal(size=D)
    a_bar *= 3.0 / np.linalg.norm(a_bar)
    Q, _ = np.linalg.qr(rng.normal(size=(D, D)))
    U0 = Q[:, :R0]

    def draw_task():
        b = rng.normal(size=R0) * np.sqrt(LAM)
        return a_bar + U0 @ b + s_res * rng.normal(size=D)

    A = np.array([draw_task() for _ in range(K)])
    A_un = np.array([draw_task() for _ in range(60)])
    return rng, a_bar, A, A_un


def ridge(Xk, yk, lam=RIDGE):
    return np.linalg.solve(Xk.T @ Xk + lam * np.eye(Xk.shape[1]), Xk.T @ yk)


def run_regime(median_n, s_res=0.18, seed=2401, label="", shots=5):
    rng, a_bar, A, A_un = build(seed, s_res)
    n_k = np.clip(np.round(np.exp(rng.normal(np.log(median_n), 0.6, size=K))), 12, 1200).astype(int)
    # high score-mass tasks are the scarce/deep steps -> anti-correlated with n_k
    w_k = np.exp(-0.9 * (np.log(n_k) - np.log(n_k).mean()) + 0.15 * rng.normal(size=K))
    w_k /= w_k.sum()

    X = [rng.normal(size=(n, D)) for n in n_k]
    Y = [X[k] @ A[k] + OBS_SIG * rng.normal(size=n_k[k]) for k in range(K)]
    Ahat = np.array([ridge(X[k], Y[k]) for k in range(K)])
    nv = np.array([OBS_SIG ** 2 / n for n in n_k])

    def wmse(pred, target=A):
        return float((w_k * ((pred - target) ** 2).sum(axis=1)).sum())

    def umse(pred, target=A):
        return float(((pred - target) ** 2).sum(axis=1).mean())

    def prior(weights):
        means = (weights[:, None] * Ahat).sum(0) / weights.sum()
        dev = Ahat - means
        S = sum(weights[k] * np.outer(dev[k], dev[k]) for k in range(K)) / weights.sum()
        S -= np.eye(D) * float((weights * nv).sum() / weights.sum())
        ev, evec = np.linalg.eigh(S + np.eye(D) * 1e-9)
        return means, evec @ np.diag(np.clip(ev, 0, None)) @ evec.T

    # FedAvg weight = sample count (== precision, since nv ~ 1/n)
    means_n, S_n = prior(n_k.astype(float))
    # score-mass x precision: emphasise high-score tasks but do not upweight
    # low-data clients (a naive w_k-only prior *does* and it hurts; see ablation)
    w_score_prec = w_k / nv
    means_w, S_w = prior(w_score_prec)
    means_naive, S_naive = prior(w_k)

    def sub_basis(S, r):
        ev, evec = np.linalg.eigh(S)
        return evec[:, np.argsort(ev)[::-1][:r]] if r > 0 else np.zeros((D, 0))

    def known(means, S, r, add_res):
        U = sub_basis(S, r)
        out = []
        for k in range(K):
            dev = Ahat[k] - means
            if r == 0:
                est = means
            else:
                Sr = U.T @ S @ U
                Mr = U @ np.linalg.inv(Sr + nv[k] * np.eye(r)) @ Sr @ U.T
                est = means + Mr @ dev
                if add_res:
                    est = est + (np.eye(D) - U @ U.T) @ dev
            out.append(est)
        return np.array(out)

    def unseen_indep():
        errs = []
        for a_star in A_un:
            Xs = rng.normal(size=(shots, D))
            ys = Xs @ a_star + OBS_SIG * rng.normal(size=shots)
            est = np.linalg.lstsq(Xs, ys, rcond=None)[0]      # min-norm, no prior
            errs.append(((est - a_star) ** 2).sum())
        return float(np.mean(errs))

    def unseen_shared(means, S, r):
        U = sub_basis(S, r)
        Sr = U.T @ S @ U if r > 0 else np.zeros((0, 0))
        errs = []
        for a_star in A_un:
            Xs = rng.normal(size=(shots, D))
            ys = Xs @ a_star + OBS_SIG * rng.normal(size=shots)
            if r == 0:
                est = means
            else:
                Z = Xs @ U                              # shots x r
                res = ys - Xs @ means
                # EB posterior over c: (Z^T Z + sig^2 Sr^{-1}) c = Z^T res
                A_post = Z.T @ Z + (OBS_SIG ** 2) * np.linalg.pinv(Sr)
                c = np.linalg.solve(A_post + 1e-9 * np.eye(r), Z.T @ res)
                est = means + U @ c
            errs.append(((est - a_star) ** 2).sum())
        return float(np.mean(errs))

    Xall, Yall = np.vstack(X), np.concatenate(Y)
    a_pool = ridge(Xall, Yall)

    rows = []

    def add(method, rank, known_w, known_u, unseen5):
        rows.append({"method": method, "rank": rank, "known_w": known_w,
                     "known_u": known_u, "unseen_5shot": unseen5})

    add("independent per-task ridge", D, wmse(Ahat), umse(Ahat), unseen_indep())
    add("prior-mean only (no private, no shots)", 0,
        wmse(np.tile(means_w, (K, 1))), umse(np.tile(means_w, (K, 1))),
        unseen_shared(means_w, S_w, 0))
    add("pooled one-model (no personalization)", 0,
        wmse(np.tile(a_pool, (K, 1))), umse(np.tile(a_pool, (K, 1))),
        float(np.mean([((a_pool - a) ** 2).sum() for a in A_un])))

    sweep = []
    for r in [0, 1, 2, 3, 4, 6, 8, 12, 16, 20, 24]:
        for add_res in (False, True):
            pred = known(means_w, S_w, r, add_res)
            sweep.append({"rank": r, "add_residual": add_res,
                          "known_w": wmse(pred),
                          "unseen_5shot": unseen_shared(means_w, S_w, r)})

    r_star = min((row for row in sweep if not row["add_residual"]),
                 key=lambda row: row["known_w"] + row["unseen_5shot"])["rank"]
    pred_star = known(means_w, S_w, r_star, add_res=True)
    add(f"FedSkill r={r_star} (shared grammar + private residual)", r_star,
        wmse(pred_star), umse(pred_star), unseen_shared(means_w, S_w, r_star))
    add(f"FedSkill r={r_star} (FedAvg weight ablation)", r_star,
        wmse(known(means_n, S_n, r_star, True)),
        umse(known(means_n, S_n, r_star, True)),
        unseen_shared(means_n, S_n, r_star))
    add(f"FedSkill r={r_star} (naive w_k weight, ablation)", r_star,
        wmse(known(means_naive, S_naive, r_star, True)),
        umse(known(means_naive, S_naive, r_star, True)),
        unseen_shared(means_naive, S_naive, r_star))

    return {"label": label, "median_n": median_n, "s_res": s_res,
            "n_k_range": [int(n_k.min()), int(n_k.max())],
            "corr_w_logn": float(np.corrcoef(w_k, np.log(n_k))[0, 1]),
            "rows": rows, "sweep": sweep, "picked_rank": r_star,
            "comm_ratio": r_star / D}


def residual_sweep():
    out = []
    for s_res in [0.0, 0.1, 0.18, 0.3, 0.45, 0.6, 0.9]:
        reg = run_regime(60, s_res=s_res, seed=11, label=f"s={s_res}")
        base = {r["method"].split(" (")[0]: r for r in reg["rows"]}
        out.append({"s_res": s_res, "picked_rank": reg["picked_rank"],
                    "unseen_fed": base[f"FedSkill r={reg['picked_rank']}"]["unseen_5shot"]
                    if f"FedSkill r={reg['picked_rank']}" in base else
                    [r for r in reg["rows"] if r["method"].startswith("FedSkill r=")][0]["unseen_5shot"],
                    "unseen_indep": base["independent per-task ridge"]["unseen_5shot"],
                    "known_w_fed": [r for r in reg["rows"] if r["method"].startswith("FedSkill r=")][0]["known_w"]})
    return out


def main():
    rich = run_regime(180, label="rich")
    scarce = run_regime(28, seed=7, label="scarce")
    res = residual_sweep()
    out = {"rich": rich, "scarce": scarce, "residual_sweep": res}
    with open("fed_grammar_results.json", "w") as f:
        json.dump(out, f, indent=1)

    for regime in (rich, scarce):
        print(f"\n===== {regime['label']} regime (median n={regime['median_n']}, "
              f"n_range={regime['n_k_range']}, s_res={regime['s_res']}) =====")
        print(f"{'method':50s} {'known_w':>8s} {'known_u':>8s} {'unseen5':>8s}")
        for row in regime["rows"]:
            print(f'{row["method"]:50s} {row["known_w"]:8.3f} '
                  f'{row["known_u"]:8.3f} {row["unseen_5shot"]:8.3f}')
        print(f"picked rank r*={regime['picked_rank']}  comm(lowrank/full)="
              f"{regime['comm_ratio']:.2f}  corr(w,log n)={regime['corr_w_logn']:.2f}")
        print("  r  add_res  known_w  unseen5")
        for row in regime["sweep"]:
            print(f'  {row["rank"]:2d} {str(row["add_residual"]):5s} '
                  f'{row["known_w"]:8.3f} {row["unseen_5shot"]:8.3f}')

    print("\n===== residual-fraction sweep (median n=60) =====")
    print(" s_res  r*  known_w_fed  unseen_fed  unseen_indep")
    for row in res:
        print(f' {row["s_res"]:.2f}  {row["picked_rank"]:2d}  '
              f'{row["known_w_fed"]:10.3f}  {row["unseen_fed"]:10.3f}  '
              f'{row["unseen_indep"]:12.3f}')


if __name__ == "__main__":
    main()
