import json
import math
import random
import itertools

random.seed(7)


def solve_linear(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-14:
            raise ValueError("singular")
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= pv
        for r in range(n):
            if r != col and abs(M[r][col]) > 1e-15:
                f = M[r][col]
                for j in range(col, n + 1):
                    M[r][j] -= f * M[col][j]
    return [M[i][n] for i in range(n)]


def invert(A):
    n = len(A)
    cols = []
    for i in range(n):
        e = [0.0] * n
        e[i] = 1.0
        cols.append(solve_linear(A, e))
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def det(A):
    n = len(A)
    M = [row[:] for row in A]
    d = 1.0
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-15:
            return 0.0
        if piv != col:
            M[col], M[piv] = M[piv], M[col]
            d = -d
        pv = M[col][col]
        d *= pv
        for r in range(col + 1, n):
            f = M[r][col] / pv
            for j in range(col, n):
                M[r][j] -= f * M[col][j]
    return d


def logdet(A):
    d = det(A)
    return float("-inf") if d <= 0 else math.log(d)


def lstsq(X, y):
    p = len(X[0])
    XtX = [[0.0] * p for _ in range(p)]
    Xty = [0.0] * p
    for row, yi in zip(X, y):
        for i in range(p):
            Xty[i] += row[i] * yi
            for j in range(p):
                XtX[i][j] += row[i] * row[j]
    return solve_linear(XtX, Xty)


def matvec(A, x):
    return [sum(a * b for a, b in zip(row, x)) for row in A]


def outer_info(s, noise_var):
    return [[s[i] * s[j] / noise_var for j in range(len(s))] for i in range(len(s))]


def add_mat(A, B):
    return [[A[i][j] + B[i][j] for j in range(len(A))] for i in range(len(A))]


def inv_softplus(x):
    return x + math.log1p(math.exp(-x)) if x > 0 else math.log1p(math.exp(x))


# ---------------- 1. FEC identification ----------------
N = 400
Fn = [random.uniform(3.0, 15.0) for _ in range(N)]
qdot = [random.uniform(-1.5, 1.5) for _ in range(N)]
qddot = [random.uniform(-2.0, 2.0) for _ in range(N)]

mu_true = 0.62
rg_true = 0.045
Jeff_true = 0.012
eta_true = 0.78
P0_true = 0.80
kp_true = rg_true / eta_true

Ft_meas = [mu_true * f + random.gauss(0, 0.15) for f in Fn]
tau_meas = [
    rg_true * Fn[i] + Jeff_true * qddot[i] + random.gauss(0, 0.02)
    for i in range(N)
]
P_meas = [
    kp_true * Fn[i] * abs(qdot[i]) + P0_true + random.gauss(0, 0.15)
    for i in range(N)
]

mu_hat = lstsq([[f] for f in Fn], Ft_meas)[0]
rg_hat, Jeff_hat = lstsq([[Fn[i], qddot[i]] for i in range(N)], tau_meas)
kp_hat, P0_hat = lstsq(
    [[Fn[i] * abs(qdot[i]), 1.0] for i in range(N)], P_meas
)

resid_mu = [Ft_meas[i] - mu_hat * Fn[i] for i in range(N)]
resid_F = [tau_meas[i] - rg_hat * Fn[i] - Jeff_hat * qddot[i] for i in range(N)]
resid_E = [
    P_meas[i] - kp_hat * Fn[i] * abs(qdot[i]) - P0_hat for i in range(N)
]


def rms(v):
    return math.sqrt(sum(x * x for x in v) / len(v))


sigma_mu = rms(resid_mu) / math.sqrt(sum(f * f for f in Fn))

ident = {
    "true": {"mu": mu_true, "rg": rg_true, "Jeff": Jeff_true, "kp": kp_true, "P0": P0_true},
    "hat": {
        "mu": round(mu_hat, 4),
        "rg": round(rg_hat, 5),
        "Jeff": round(Jeff_hat, 5),
        "kp": round(kp_hat, 5),
        "P0": round(P0_hat, 4),
        "sigma_mu": round(sigma_mu, 5),
    },
    "relative_error_pct": {
        "mu": round(100 * abs(mu_hat - mu_true) / mu_true, 2),
        "rg": round(100 * abs(rg_hat - rg_true) / rg_true, 2),
        "Jeff": round(100 * abs(Jeff_hat - Jeff_true) / Jeff_true, 2),
        "kp": round(100 * abs(kp_hat - kp_true) / kp_true, 2),
    },
    "rms_residual": {
        "force_tangential_N": round(rms(resid_mu), 4),
        "torque_Nm": round(rms(resid_F), 5),
        "power_W": round(rms(resid_E), 4),
    },
}

mu_samples = {}
for n in [25, 100, 400]:
    fn_n = [random.uniform(3.0, 15.0) for _ in range(n)]
    ft_n = [mu_true * f + random.gauss(0, 0.15) for f in fn_n]
    m = lstsq([[f] for f in fn_n], ft_n)[0]
    s = rms([ft_n[i] - m * fn_n[i] for i in range(n)]) / math.sqrt(sum(f * f for f in fn_n))
    mu_samples[str(n)] = {"mu_hat": round(m, 4), "sigma_mu": round(s, 5)}

# ---------------- 2. Energy-optimal force control ----------------
def z_value(conf):
    lo, hi = 0.0, 6.0
    for _ in range(80):
        mid = (lo + hi) / 2
        cdf = 0.5 * (1 + math.erf(mid / math.sqrt(2)))
        if cdf < conf:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def required_grip(mu_h, s_mu, f_req, s_f, delta):
    z = z_value(1 - delta)
    a = mu_h * mu_h - z * z * s_mu * s_mu
    b = -2 * mu_h * f_req
    c = f_req * f_req - z * z * s_f * s_f
    if a <= 0:
        return None
    disc = b * b - 4 * a * c
    if disc < 0:
        return None
    r1 = (-b + math.sqrt(disc)) / (2 * a)
    r2 = (-b - math.sqrt(disc)) / (2 * a)
    return max(r1, r2)


def phi_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


F_req = 8.0
s_f = 0.4
delta = 0.05
E_retry = 2.0


def attempt_energy(fn):
    return 0.02 * fn * fn + 0.5


def expected_total_energy(fn, p_slip):
    ea = attempt_energy(fn)
    return (ea + p_slip * E_retry) / (1 - p_slip)


def actual_slip(fn, mu_true_val, f_req, s_f_val):
    return phi_cdf((f_req - mu_true_val * fn) / s_f_val)


sigma_mu_before = 0.09
sigma_mu_after = mu_samples["400"]["sigma_mu"]
mu_after = mu_samples["400"]["mu_hat"]

fn_before = required_grip(mu_hat, sigma_mu_before, F_req, s_f, delta)
fn_after = required_grip(mu_after, sigma_mu_after, F_req, s_f, delta)
fn_fixed = 20.0
fn_oracle = required_grip(mu_true, 0.0, F_req, s_f, delta)

strategies = {
    "fixed_20N": fn_fixed,
    "R7_before_id": fn_before,
    "R7_after_id": fn_after,
    "oracle_mu": fn_oracle,
}
force_table = {}
for name, fn in strategies.items():
    p = actual_slip(fn, mu_true, F_req, s_f)
    force_table[name] = {
        "f_n_N": round(fn, 3),
        "slip_prob": round(p, 4),
        "attempt_energy_J": round(attempt_energy(fn), 3),
        "expected_energy_per_success_J": round(expected_total_energy(fn, p), 3),
    }

force_savings_pct = round(
    100 * (force_table["fixed_20N"]["expected_energy_per_success_J"]
           - force_table["R7_after_id"]["expected_energy_per_success_J"])
    / force_table["fixed_20N"]["expected_energy_per_success_J"], 2
)

# ---------------- 3. D-optimal probing ----------------
# 4 contact parameters: [mu, k_c, c_c, payload]
d = 4
noise_var = 0.04
prior_prec = 0.25
probe_candidates = [
    ([1.0, 0.2, 0.1, 0.1], 1.0),
    ([0.8, 0.6, 0.0, 0.2], 1.2),
    ([0.2, 1.0, 0.3, 0.0], 1.5),
    ([0.1, 0.2, 1.0, 0.1], 1.1),
    ([0.0, 0.1, 0.3, 1.0], 0.9),
    ([0.7, 0.0, 0.0, 0.8], 1.4),
    ([0.4, 0.4, 0.4, 0.4], 1.0),
    ([1.0, -0.2, 0.2, 0.1], 1.3),
    ([0.0, 0.9, 0.1, 0.5], 1.6),
    ([0.5, 0.1, 0.9, 0.0], 1.2),
]
budget_probe = 12.0


def identity(n):
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def greedy_probe(cands, budget):
    M = [[prior_prec * identity(d)[i][j] for j in range(d)] for i in range(d)]
    used = []
    used_energy = 0.0
    base_ld = logdet(M)
    while True:
        M_inv = invert(M)
        best = None
        for idx, (s, e) in enumerate(cands):
            if used_energy + e > budget:
                continue
            A = outer_info(s, noise_var)
            M_new = add_mat(M, A)
            gain = logdet(M_new) - base_ld
            ratio = gain / e
            if best is None or ratio > best[0]:
                best = (ratio, idx, e, gain, M_new)
        if best is None:
            break
        _, idx, e, gain, M_new = best
        M = M_new
        base_ld = logdet(M)
        used_energy += e
        used.append(idx)
    post_cov = invert(M)
    trace = sum(post_cov[i][i] for i in range(d))
    return {
        "selected": used,
        "energy_used": round(used_energy, 3),
        "logdet_gain_nats": round(base_ld - logdet([[prior_prec * identity(d)[i][j] for j in range(d)] for i in range(d)]), 4),
        "posterior_trace_cov": round(trace, 4),
    }


def random_probe(cands, budget, seed=3):
    rnd = random.Random(seed)
    order = list(range(len(cands)))
    rnd.shuffle(order)
    M = [[prior_prec * identity(d)[i][j] for j in range(d)] for i in range(d)]
    base_ld = logdet(M)
    used = []
    used_energy = 0.0
    for idx in order:
        s, e = cands[idx]
        if used_energy + e > budget:
            continue
        M = add_mat(M, outer_info(s, noise_var))
        used_energy += e
        used.append(idx)
    post_cov = invert(M)
    return {
        "selected": used,
        "energy_used": round(used_energy, 3),
        "logdet_gain_nats": round(logdet(M) - base_ld, 4),
        "posterior_trace_cov": round(sum(post_cov[i][i] for i in range(d)), 4),
    }


r7_probe = greedy_probe(probe_candidates, budget_probe)
r6_probe = random_probe(probe_candidates, budget_probe)
probe_result = {
    "R7_D_optimal_greedy": r7_probe,
    "R6_random_gated": r6_probe,
    "info_gain_advantage_pct": round(
        100 * (r7_probe["logdet_gain_nats"] - r6_probe["logdet_gain_nats"])
        / r6_probe["logdet_gain_nats"], 2),
    "posterior_trace_reduction_pct": round(
        100 * (r6_probe["posterior_trace_cov"] - r7_probe["posterior_trace_cov"])
        / r6_probe["posterior_trace_cov"], 2),
}

# ---------------- 4. Budgeted submodular scheduling ----------------
skills = [
    {"id": "k1", "p": 0.25, "e": 8.0},
    {"id": "k2", "p": 0.35, "e": 12.0},
    {"id": "k3", "p": 0.40, "e": 15.0},
    {"id": "k4", "p": 0.55, "e": 20.0},
    {"id": "k5", "p": 0.50, "e": 18.0},
    {"id": "k6", "p": 0.30, "e": 10.0},
    {"id": "k7", "p": 0.45, "e": 13.0},
    {"id": "k8", "p": 0.20, "e": 6.0},
]
B_energy = 55.0


def succ(S):
    fail = 1.0
    for i in S:
        fail *= (1 - skills[i]["p"])
    return 1 - fail


def exact_budget():
    best = (0.0, ())
    for r in range(len(skills) + 1):
        for S in itertools.combinations(range(len(skills)), r):
            if sum(skills[i]["e"] for i in S) <= B_energy + 1e-9:
                v = succ(S)
                if v > best[0]:
                    best = (v, S)
    return best


def greedy_ratio(est_e, kappa):
    order = sorted(
        range(len(skills)),
        key=lambda i: -skills[i]["p"] / (kappa * est_e[i]),
    )
    chosen = []
    used = 0.0
    for i in order:
        cost = kappa * est_e[i]
        if used + cost <= B_energy:
            chosen.append(i)
            used += cost
    return succ(chosen), chosen, used


opt_v, opt_S = exact_budget()
def schedule_entry(v, chosen, used):
    return {
        "success": round(v, 4),
        "skills": [skills[i]["id"] for i in chosen],
        "energy_cost_model": round(used, 2),
    }

r6_v, r6_ch, r6_used = greedy_ratio([s["e"] * 0.85 for s in skills], 1.45)
r7_v, r7_ch, r7_used = greedy_ratio([s["e"] for s in skills], 1.12)
schedule = {
    "exact": {"success": round(opt_v, 4), "skills": [skills[i]["id"] for i in opt_S],
              "energy": round(sum(skills[i]["e"] for i in opt_S), 2)},
    "R6_uncalibrated_kappa1.45": schedule_entry(r6_v, r6_ch, r6_used),
    "R7_FEC_calibrated_kappa1.12": schedule_entry(r7_v, r7_ch, r7_used),
    "success_gain_pct": round(100 * (r7_v - r6_v) / r6_v, 2),
}

out = {
    "identification": ident,
    "identification_vs_samples": mu_samples,
    "force_control": {
        "f_req_N": F_req,
        "sigma_f_N": s_f,
        "delta": delta,
        "strategies": force_table,
        "energy_saving_fixed_to_R7_pct": force_savings_pct,
    },
    "probing": probe_result,
    "scheduling": schedule,
}

print(json.dumps(out, indent=2, ensure_ascii=False))
with open("/home/runner/work/xuen/xuen/workspace/fec_cfv_sr_r7_out.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
