#!/usr/bin/env python3
"""Round-2 toy sanity check: privacy-preserving twin abstraction + twin fidelity gates.

Pure-stdlib synthetic experiment; NOT empirical UniBot evidence.
It validates metric definitions / experiment code and shows expected failure modes:
  (A) pixel blur is insufficient (background still leaks identity); structured twin
      abstraction removes identity leakage, while de-biased data removes the
      spurious task<->identity shortcut that breaks under background shift.
  (B) a twin-in-the-loop verifier only helps when decision fidelity rho is high;
      if rho is low (a mis-calibrated twin), gating can hurt step score/success.
"""
import math
import random

SEED = 20261230


# ---------- tiny Gaussian naive Bayes (pure Python) ----------
def fit_gnb(X, y, n_classes=2, var_smooth=1e-3):
    d = len(X[0])
    means = [[0.0] * d for _ in range(n_classes)]
    vars_ = [[0.0] * d for _ in range(n_classes)]
    counts = [0] * n_classes
    for x, c in zip(X, y):
        counts[c] += 1
        for j in range(d):
            means[c][j] += x[j]
    for c in range(n_classes):
        if counts[c]:
            for j in range(d):
                means[c][j] /= counts[c]
    for x, c in zip(X, y):
        for j in range(d):
            vars_[c][j] += (x[j] - means[c][j]) ** 2
    for c in range(n_classes):
        if counts[c]:
            for j in range(d):
                vars_[c][j] = vars_[c][j] / counts[c] + var_smooth
    priors = [(c + 1) / (len(y) + n_classes) for c in counts]
    return means, vars_, priors


def predict_gnb(model, X):
    means, vars_, priors = model
    out = []
    for x in X:
        scores = []
        for c in range(len(means)):
            s = math.log(priors[c])
            for j, v in enumerate(x):
                s += -0.5 * (math.log(2 * math.pi * vars_[c][j])
                             + (v - means[c][j]) ** 2 / vars_[c][j])
            scores.append(s)
        out.append(1 if scores[1] >= scores[0] else 0)
    return out


def balanced_acc(y_true, y_pred):
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    pos = sum(1 for t in y_true if t == 1)
    neg = len(y_true) - pos
    return 0.5 * (tp / max(pos, 1) + tn / max(neg, 1))


def acc(y_true, y_pred):
    return sum(1 for t, p in zip(y_true, y_pred) if t == p) / len(y_true)


# ---------- Part A: privacy-utility tradeoff ----------
def make_sample(debiased=False, shift_background=False, rng=random):
    y = rng.randint(0, 1)                        # task predicate (contact/phase)
    if debiased:
        s = rng.randint(0, 1)                    # S independent of y (balanced)
    else:
        s = y if rng.random() < 0.85 else 1 - y  # spurious task<->identity corr.
    if shift_background:
        s = 1 - s                                # different lab/background at test
    n = lambda: rng.gauss(0.0, 1.0)
    t = [y * 0.6 + n() * 0.9, y * 0.6 + n() * 0.9]     # task-relevant (weak) features
    bg = [s * 1.5 + n() * 0.4, s * 1.5 + n() * 0.4]    # background appearance
    fid = [s * 1.6 + n() * 0.35, s * 1.6 + n() * 0.35] # face/identity embedding
    return y, s, t, bg, fid


REPS = {
    "raw": lambda z: z[2] + z[3] + z[4],                 # pixels: task+bg+face
    "blur": lambda z: z[2] + z[3],                       # face blurred, bg kept
    "twin_abstract": lambda z: [round(v * 4) / 4 for v in z[2]],  # geometry only
}


def part_a(regime, n_train=2000, n_test=2000):
    debiased = (regime == "debiased")
    train = [make_sample(debiased=debiased) for _ in range(n_train)]
    test_id = [make_sample(debiased=debiased) for _ in range(n_test)]
    test_shift = [make_sample(debiased=debiased, shift_background=True)
                  for _ in range(n_test)]
    rows = {}
    for name, f in REPS.items():
        Xtr = [f(z) for z in train]
        task_model = fit_gnb(Xtr, [z[0] for z in train])
        privacy_model = fit_gnb(Xtr, [z[1] for z in train])
        rows[name] = dict(
            task_id=acc([z[0] for z in test_id],
                        predict_gnb(task_model, [f(z) for z in test_id])),
            task_shift=acc([z[0] for z in test_shift],
                           predict_gnb(task_model, [f(z) for z in test_shift])),
            priv_adv=balanced_acc(
                [z[1] for z in test_id],
                predict_gnb(privacy_model, [f(z) for z in test_id])),
        )
    return rows


# ---------- Part B: twin decision fidelity vs twin-in-the-loop verifier ----------
def simulate_episode(rho, use_verifier, rng, T=45, m=2,
                     p_fp=0.10, p_tp=0.62):
    weights = [0.30, 0.30, 0.40]  # cf. T06 official 30/30/40 step split
    times = []
    t = rng.randint(6, 13)
    for _ in range(3):
        times.append(t)
        t += rng.randint(7, 15)
    phase = 0
    dwell_ok = 0
    score = 0.0
    truthful = [False] * 3
    for tick in range(T):
        if phase >= 3:
            break
        truth_done = tick >= times[phase]
        raw_ok = (rng.random() < p_tp) if truth_done else (rng.random() < p_fp)
        if use_verifier:
            # symmetric decision fidelity rho: sensitivity=rho, specificity=rho
            twin_ok = (rng.random() < rho) if truth_done else (rng.random() < (1.0 - rho))
            ok = raw_ok and twin_ok
        else:
            ok = raw_ok
        dwell_ok = dwell_ok + 1 if ok else 0
        if dwell_ok >= m:
            if truth_done:
                score += weights[phase]
                truthful[phase] = True
            phase += 1
            dwell_ok = 0
    return score, all(truthful)


def part_b(rhos=(0.55, 0.65, 0.75, 0.85, 0.93), n_ep=4000):
    base_rng = random.Random(SEED)
    base = [simulate_episode(0.0, False, base_rng) for _ in range(n_ep)]
    base_out = (sum(s for s, _ in base) / n_ep,
                sum(k for _, k in base) / n_ep)
    rows = {}
    for i, rho in enumerate(rhos):
        rng = random.Random(SEED + 100 + i)
        eps = [simulate_episode(rho, True, rng) for _ in range(n_ep)]
        rows[rho] = (sum(s for s, _ in eps) / n_ep,
                     sum(k for _, k in eps) / n_ep)
    return base_out, rows


if __name__ == "__main__":
    for regime in ("biased", "debiased"):
        print(f"== Part A [{regime}]: privacy-utility (synthetic, n=2000/2000) ==")
        rows = part_a(regime)
        for name in ("raw", "blur", "twin_abstract"):
            r = rows[name]
            print(f"{name:14s} task_acc_ID={r['task_id']:.3f} "
                  f"task_acc_bg_shift={r['task_shift']:.3f} "
                  f"sensitive_adv_bal_acc={r['priv_adv']:.3f}")
        print()
    print("== Part B: twin decision fidelity rho vs verifier-gated policy (n=4000) ==")
    base, rows_b = part_b()
    print(f"no_verifier      step_score={base[0]:.3f} success={base[1]:.3f}")
    for rho, (sc, su) in rows_b.items():
        print(f"verifier rho={rho:.2f} step_score={sc:.3f} success={su:.3f} "
              f"d_score={sc - base[0]:+.3f} d_success={su - base[1]:+.3f}")
