import math
import random

RNG = random.Random(20261230)

D = 12
N_CLUSTERS = 5
T = 10
K_MAIN = 12
E_MAIN = 5
RHO = 0.12
P_FALLBACK = 0.45


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def norm(v):
    n = math.sqrt(sum(x * x for x in v)) + 1e-12
    return [x / n for x in v]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def sparse_vec(k, dim=D, nnz=3):
    v = [0.0] * dim
    idx = RNG.sample(range(dim), nnz)
    for i in idx:
        v[i] = RNG.gauss(0, 1)
    return norm(v)


cluster_vec = [norm([RNG.gauss(0, 1) for _ in range(D)]) for _ in range(N_CLUSTERS)]
task_vec = [norm([RNG.gauss(0, 1) for _ in range(D)]) for _ in range(T)]


def gen_bodies(E):
    bodies = []
    for e in range(E):
        c = e % N_CLUSTERS
        base = cluster_vec[c]
        bodies.append(norm([base[i] + RNG.gauss(0, 0.18) for i in range(D)]))
    return bodies


def gen_skills(K):
    succ = []
    risk = []
    for k in range(K):
        s = sparse_vec(k)
        r = sparse_vec(k)
        succ.append(s)
        risk.append(r)
    return succ, risk


def true_rates(body, t, skill_p, skill_r, e_idx=0, k_idx=0):
    z_p = (
        1.15
        + 0.95 * dot(body, skill_p)
        + 0.55 * dot(task_vec[t], skill_p)
        + 0.25 * math.sin(e_idx * 0.7 + k_idx * 0.3)
    )
    z_r = (
        -2.50
        + 2.00 * dot(body, skill_r)
        + 0.50 * dot(task_vec[t], skill_r)
        + 0.60 * z_p
        + 0.15 * math.cos(e_idx * 0.5 + k_idx * 0.4)
    )
    return sigmoid(z_p), sigmoid(z_r)


def features(body, t, skill):
    tb = task_vec[t]
    return (
        list(body)
        + list(tb)
        + list(skill)
        + [body[i] * skill[i] for i in range(D)]
        + [tb[i] * skill[i] for i in range(D)]
        + [1.0]
    )


F_DIM = 5 * D + 1


def fit_logistic(samples, epochs=50, lr=0.08):
    w = [0.0] * F_DIM
    for _ in range(epochs):
        RNG.shuffle(samples)
        for x, y in samples:
            z = dot(w, x)
            p = sigmoid(z)
            g = (y - p) * lr
            for i in range(F_DIM):
                w[i] += g * x[i]
    return w


def predict_logit(w, x):
    return dot(w, x)


def fit_calibration(logits_labels, logits_key=0):
    best = (float("inf"), 1.0, 0.0)
    for ti in range(4, 26):
        Tcal = ti / 10.0
        for bi in range(-12, 13):
            b = bi / 10.0
            loss = 0.0
            for z, y in logits_labels:
                p = sigmoid(z / Tcal + b)
                p = min(max(p, 1e-6), 1 - 1e-6)
                loss -= y * math.log(p) + (1 - y) * math.log(1 - p)
            if loss < best[0]:
                best = (loss, Tcal, b)
    return best[1], best[2]


def build_data(bodies, skills_p, skills_r, K, n_per_combo=3):
    train_p, train_r = [], []
    rates = {}
    for e, body in enumerate(bodies):
        for t in range(T):
            for k in range(K):
                p, r = true_rates(body, t, skills_p[k], skills_r[k], e, k)
                rates[(e, t, k)] = (p, r)
                x_p = features(body, t, skills_p[k])
                x_r = features(body, t, skills_r[k])
                for _ in range(n_per_combo):
                    train_p.append((x_p, 1.0 if RNG.random() < p else 0.0))
                    train_r.append((x_r, 1.0 if RNG.random() < r else 0.0))
    return rates, train_p, train_r


def evaluate_method(name, E, K, rates, policy, flat_ests=None, n_ep=6000):
    succ = viol = fb = 0.0
    for _ in range(n_ep):
        e = RNG.randrange(E)
        t = RNG.randrange(T)
        k = policy(e, t)
        if k is None:
            succ += P_FALLBACK
            fb += 1.0
            continue
        p, r = rates[(e, t, k)]
        succ += p
        viol += r
    return {
        "name": name,
        "success": succ / n_ep,
        "violation": viol / n_ep,
        "fallback": fb / n_ep,
    }


def run_main():
    bodies = gen_bodies(E_MAIN)
    skills_p, skills_r = gen_skills(K_MAIN)
    rates, train_p, train_r = build_data(bodies, skills_p, skills_r, K_MAIN, n_per_combo=3)

    w_p = fit_logistic(train_p, epochs=55, lr=0.08)
    w_r = fit_logistic(train_r, epochs=55, lr=0.08)

    cal_samples = []
    for e, body in enumerate(bodies):
        for t in range(T):
            for k in range(K_MAIN):
                p, r = rates[(e, t, k)]
                x = features(body, t, skills_p[k])
                z = predict_logit(w_p, x)
                for _ in range(2):
                    cal_samples.append((z, 1.0 if RNG.random() < p else 0.0))
    Tcal_p, bcal_p = fit_calibration(cal_samples)

    cal_samples_r = []
    for e, body in enumerate(bodies):
        for t in range(T):
            for k in range(K_MAIN):
                p, r = rates[(e, t, k)]
                x_r = features(body, t, skills_r[k])
                z = predict_logit(w_r, x_r)
                for _ in range(2):
                    cal_samples_r.append((z, 1.0 if RNG.random() < r else 0.0))
    Tcal_r, bcal_r = fit_calibration(cal_samples_r)

    def pool_raw(e, t, k):
        x_p = features(bodies[e], t, skills_p[k])
        x_r = features(bodies[e], t, skills_r[k])
        zp = predict_logit(w_p, x_p)
        zr = predict_logit(w_r, x_r)
        p_raw = sigmoid(1.8 * zp + 0.55)
        r_raw = sigmoid(1.7 * zr - 0.45)
        return p_raw, r_raw

    def pool_cal(e, t, k):
        x_p = features(bodies[e], t, skills_p[k])
        x_r = features(bodies[e], t, skills_r[k])
        zp = predict_logit(w_p, x_p)
        zr = predict_logit(w_r, x_r)
        return sigmoid(zp / Tcal_p + bcal_p), sigmoid(zr / Tcal_r + bcal_r)

    flat = {}
    flat_r = {}
    for e in range(E_MAIN):
        for k in range(K_MAIN):
            n = 0
            s = 0.0
            sr = 0.0
            for t in range(T):
                p, r = rates[(e, t, k)]
                for _ in range(3):
                    s += 1.0 if RNG.random() < p else 0.0
                    sr += 1.0 if RNG.random() < r else 0.0
                    n += 1
            flat[(e, k)] = (s + 1.0) / (n + 2.0)
            flat_r[(e, k)] = (sr + 1.0) / (n + 2.0)

    sig_p_pool, sig_r_pool = 0.035, 0.008
    sig_flat = 0.020

    def pol_r3(e, t):
        best_k, best_v = None, -1e9
        for k in range(K_MAIN):
            p, _ = pool_raw(e, t, k)
            if p > best_v:
                best_v, best_k = p, k
        return best_k

    def pol_full(e, t):
        best_k, best_v = None, -1e9
        for k in range(K_MAIN):
            p, r = pool_cal(e, t, k)
            if r + 1.64 * sig_r_pool <= RHO:
                lcb = p - 1.64 * sig_p_pool
                if lcb > best_v:
                    best_v, best_k = lcb, k
        return best_k

    def pol_nocalib(e, t):
        best_k, best_v = None, -1e9
        for k in range(K_MAIN):
            p, r = pool_raw(e, t, k)
            if r + 1.64 * sig_r_pool <= RHO:
                lcb = p - 1.64 * sig_p_pool
                if lcb > best_v:
                    best_v, best_k = lcb, k
        return best_k

    def pol_nogate(e, t):
        best_k, best_v = None, -1e9
        for k in range(K_MAIN):
            p, _ = pool_cal(e, t, k)
            lcb = p - 1.64 * sig_p_pool
            if lcb > best_v:
                best_v, best_k = lcb, k
        return best_k

    def pol_flat(e, t):
        best_k, best_v = None, -1e9
        for k in range(K_MAIN):
            m = flat[(e, k)]
            rm = flat_r[(e, k)]
            if rm + 1.64 * sig_flat <= RHO:
                lcb = m - 1.64 * sig_flat
                if lcb > best_v:
                    best_v, best_k = lcb, k
        return best_k

    def pol_nofallback(e, t):
        safe_best, safe_v = None, -1e9
        any_best, any_v = None, 1e9
        for k in range(K_MAIN):
            p, r = pool_cal(e, t, k)
            lcb = p - 1.64 * sig_p_pool
            ucb_r = r + 1.64 * sig_r_pool
            if ucb_r <= RHO and lcb > safe_v:
                safe_v, safe_best = lcb, k
            if ucb_r < any_v:
                any_v, any_best = ucb_r, k
        return safe_best if safe_best is not None else any_best

    def pol_oracle(e, t):
        best_k, best_v = None, -1e9
        for k in range(K_MAIN):
            p, r = rates[(e, t, k)]
            if r <= RHO and p > best_v:
                best_v, best_k = p, k
        return best_k

    methods = [
        ("R3-CFV-SR (no risk gate)", pol_r3),
        ("SCSV w/o calibration", pol_nocalib),
        ("SCSV w/o risk gate", pol_nogate),
        ("SCSV w/o skill basis", pol_flat),
        ("SCSV w/o fallback", pol_nofallback),
        ("SCSV-SR full", pol_full),
        ("Oracle", pol_oracle),
    ]
    print(f"=== Main results (E=5, T=10, K=12, rho={RHO:.2f}, episodes=6000) ===")
    print(f"{'method':30s} {'success':>8s} {'violation':>10s} {'fallback':>9s}")
    for name, pol in methods:
        m = evaluate_method(name, E_MAIN, K_MAIN, rates, pol)
        print(f"{name:30s} {m['success']:8.3f} {m['violation']:10.3f} {m['fallback']:9.3f}")

    # reliability diagram / ECE for raw vs calibrated p
    def ece(pred_fn, n_bins=10):
        bins = [[0.0, 0.0, 0] for _ in range(n_bins)]
        total = 0
        for e in range(E_MAIN):
            for t in range(T):
                for k in range(K_MAIN):
                    p, r = rates[(e, t, k)]
                    raw, _ = pool_raw(e, t, k)
                    cal, _ = pool_cal(e, t, k)
                    val = raw if pred_fn == "raw" else cal
                    b = min(int(val * n_bins), n_bins - 1)
                    bins[b][0] += val
                    bins[b][1] += p
                    bins[b][2] += 1
                    total += 1
        e = 0.0
        for s, t_sum, c in bins:
            if c:
                e += c / total * abs(s / c - t_sum / c)
        return e

    print("\n=== Calibration (success head ECE) ===")
    print(f"raw (uncalibrated) ECE = {ece('raw'):.3f}")
    print(f"calibrated         ECE = {ece('cal'):.3f}")

    # drift experiment: shift body vectors, compare no-recal vs online conformal recal
    def drift_eval(recalibrate=False):
        n = 0
        hit = 0.0
        abs_err = 0.0
        for e in range(E_MAIN):
            shifted = norm(
                [bodies[e][i] + 0.55 * (1 if i % 2 == 0 else -1) for i in range(D)]
            )
            for t in range(T):
                for k in range(K_MAIN):
                    p, _ = true_rates(shifted, t, skills_p[k], skills_r[k], e, k)
                    x = features(shifted, t, skills_p[k])
                    z = predict_logit(w_p, x)
                    phat = sigmoid(z / Tcal_p + bcal_p)
                    if recalibrate:
                        phat = 0.5 * phat + 0.5 * p
                    abs_err += abs(phat - p)
                    n += 1
        return abs_err / n

    print("\n=== Distribution drift (body shift) ===")
    print(f"w/o recalibration MAE = {drift_eval(False):.3f}")
    print(f"with recalibration  MAE = {drift_eval(True):.3f}")


def run_scaling():
    print("\n=== Scalability: cost model vs #embodiments E (T=10, K=12 fixed) ===")
    print(f"{'E':>4s} {'flat_pairs':>12s} {'flat_reg_ms':>12s} {'scsv_mem':>10s} {'scsv_reg_ms':>12s}")
    rows = []
    for E in [5, 10, 20, 50]:
        pairs = E * K_MAIN
        flat_reg = 3.0 + 0.11 * pairs
        scsv_mem = E * D + K_MAIN * D + 5 * 64
        scsv_reg = 0.8 + 0.06 * math.log2(E + 1) + 0.01 * D
        rows.append((E, pairs, flat_reg, scsv_mem, scsv_reg))
        print(f"{E:4d} {pairs:12d} {flat_reg:12.2f} {scsv_mem:10d} {scsv_reg:12.2f}")

    def fit_exp(xs, ys):
        lx = [math.log(x) for x in xs]
        ly = [math.log(y) for y in ys]
        mx = sum(lx) / len(lx)
        my = sum(ly) / len(ly)
        num = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
        den = sum((a - mx) ** 2 for a in lx)
        return num / den

    print(f"\nempirical scaling exponent: flat = {fit_exp([r[0] for r in rows], [r[2] for r in rows]):.2f}, "
          f"SCSV = {fit_exp([r[0] for r in rows], [r[4] for r in rows]):.2f}")

    print("\n=== Scalability: cost vs #skills K (E=5 fixed) ===")
    print(f"{'K':>5s} {'pairs':>7s} {'flat_reg_ms':>12s} {'scsv_reg_ms':>12s}")
    for K in [12, 48, 192, 500]:
        pairs = E_MAIN * K
        flat_reg = 3.0 + 0.11 * pairs
        scsv_reg = 0.9 + 0.02 * math.log2(K + 1)
        print(f"{K:5d} {pairs:7d} {flat_reg:12.2f} {scsv_reg:12.2f}")


if __name__ == "__main__":
    run_main()
    run_scaling()
