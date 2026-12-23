"""Synthetic mechanism check for GAIT-LOOP-ROL-ETHOS-MCP.

NOT benchmark evidence.  A declared generative model used only to isolate the
mechanism claim of the MCP round (inspiration words: multi-robot collaboration
/ pose estimation):

  Common-mode pose nuisance (shared lighting/calibration drift) is invisible to
  inter-robot relative pose (it cancels in differences) but breaks the
  independence assumption of naive multi-robot absolute-pose fusion.

Methods compared on identical episodes:
  local : own local pose belief, honest local covariance, no sharing
  naive : fuse self + ring neighbours assuming independence (textbook)
  ci    : robust cluster gating + covariance intersection (weights sum to 1)
  mcp   : ci + cross-robot innovation-coherence detector that inflates only the
          shared covariance component when a common-mode onset is detected

Safety decisions are absolute-frame (clearance from fixed humans), so an
overconfident shared-biased absolute belief causes collisions; conservative
inflation costs unnecessary waits.
"""
import json
import math
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "mcp_results.json")

N_ROBOTS = 4
N_HUMANS = 3
T = 300
AREA = 10.0
SIGMA_LOCAL = 0.075          # per-axis sensor noise (m)
ANISO = (1.6, 0.6)           # longitudinal / lateral std ratio for local sensors
SIGMA_ODOM = 0.02
SIGMA_REL = 0.035            # inter-robot relative-pose measurement noise
P_SHARED_START = 0.035       # common-mode block onset per step
SHARED_LEN = (6, 26)
SHARED_MAG = 0.24            # common-mode offset magnitude (m)
P_OUTLIER = 0.07             # per-robot-step spoofed single-shot pose spike
OUTLIER_MAG = 0.75
CLEARANCE = 0.45             # planned clearance from a human (m)
PHYS_RADIUS = 0.30           # true collision threshold (m)
CHI2_95_2D = 5.991
SAFE_Z = 3.5
DETECT_HOLD = 30
SHARED_GAIN = 2.0            # conservative inflation of estimated common mode
SHARED_FLOOR = 0.2           # isotropic floor as fraction of shared variance


def mat2_mul(A, B):
    return [[A[0][0] * B[0][0] + A[0][1] * B[1][0],
             A[0][0] * B[0][1] + A[0][1] * B[1][1]],
            [A[1][0] * B[0][0] + A[1][1] * B[1][0],
             A[1][0] * B[0][1] + A[1][1] * B[1][1]]]


def mat2_T(A):
    return [[A[0][0], A[1][0]], [A[0][1], A[1][1]]]


def mat2_inv(A):
    det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    if abs(det) < 1e-12:
        det = 1e-12
    return [[A[1][1] / det, -A[0][1] / det],
            [-A[1][0] / det, A[0][0] / det]]


def mat2_add(A, B):
    return [[A[0][0] + B[0][0], A[0][1] + B[0][1]],
            [A[1][0] + B[1][0], A[1][1] + B[1][1]]]


def mat2_scale(A, s):
    return [[A[0][0] * s, A[0][1] * s], [A[1][0] * s, A[1][1] * s]]


def mat2_vec(A, v):
    return (A[0][0] * v[0] + A[0][1] * v[1],
            A[1][0] * v[0] + A[1][1] * v[1])


def vec_quad(v, A):
    return v[0] * (A[0][0] * v[0] + A[0][1] * v[1]) + \
        v[1] * (A[1][0] * v[0] + A[1][1] * v[1])


def mat2_trace(A):
    return A[0][0] + A[1][1]


def mat2_lmax(A):
    tr = A[0][0] + A[1][1]
    diff = A[0][0] - A[1][1]
    disc = math.sqrt(diff * diff + 4 * A[0][1] * A[1][0])
    return 0.5 * (tr + disc)


def rot_cov(theta, s_long, s_lat):
    c, s = math.cos(theta), math.sin(theta)
    R = [[c, -s], [s, c]]
    D = [[s_long ** 2, 0.0], [0.0, s_lat ** 2]]
    return mat2_mul(mat2_mul(R, D), mat2_T(R))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def fuse_naive(obs):
    """obs: list of (mu, Sigma).  Assumes statistically independent errors."""
    omega = [[0.0, 0.0], [0.0, 0.0]]
    eta = [0.0, 0.0]
    for mu, S in obs:
        O = mat2_inv(S)
        omega = mat2_add(omega, O)
        Ov = mat2_vec(O, mu)
        eta[0] += Ov[0]
        eta[1] += Ov[1]
    S_f = mat2_inv(omega)
    mu_f = mat2_vec(S_f, eta)
    return mu_f, S_f


def fuse_ci(obs):
    """Covariance intersection: weights sum to 1 -> consistent under unknown
    cross-correlation.  Weights proportional to inverse trace (valid CI)."""
    ws = [1.0 / mat2_trace(S) for _, S in obs]
    tot = sum(ws)
    ws = [w / tot for w in ws]
    omega = [[0.0, 0.0], [0.0, 0.0]]
    eta = [0.0, 0.0]
    for (mu, S), w in zip(obs, ws):
        O = mat2_inv(S)
        Ow = mat2_scale(O, w)
        omega = mat2_add(omega, Ow)
        Ov = mat2_vec(Ow, mu)
        eta[0] += Ov[0]
        eta[1] += Ov[1]
    S_f = mat2_inv(omega)
    mu_f = mat2_vec(S_f, eta)
    return mu_f, S_f


def maha_diff(mu_a, S_a, mu_b, S_b):
    d = (mu_a[0] - mu_b[0], mu_a[1] - mu_b[1])
    S = mat2_add(S_a, S_b)
    return vec_quad(d, mat2_inv(S))


def robust_cluster(obs, gate=CHI2_95_2D * 1.3):
    """Largest mutually-compatible cluster of pose measurements (rejects a
    single corrupted/spoofed pose)."""
    n = len(obs)
    adj = [[False] * n for _ in range(n)]
    for i in range(n):
        adj[i][i] = True
        for j in range(i + 1, n):
            ok = maha_diff(obs[i][0], obs[i][1], obs[j][0], obs[j][1]) <= gate
            adj[i][j] = adj[j][i] = ok
    # seed = measurement with most compatible partners (tie: keep self index 0)
    seed = max(range(n), key=lambda i: (sum(adj[i]), i == 0))
    cluster = [obs[i] for i in range(n) if adj[seed][i]]
    return cluster, seed


def simulate(seed):
    rng = random.Random(seed)
    methods = ["local", "naive", "ci", "mcp"]
    acc = {m: {"err2": [], "nees": [], "covered": [], "move": [],
               "collision": 0, "wait": 0, "unnec_wait": 0, "steps": 0,
               "comm": 0} for m in methods}

    # humans static; robot truths walk with AR(1) velocity
    humans = [(rng.uniform(1.5, AREA - 1.5), rng.uniform(1.5, AREA - 1.5))
              for _ in range(N_HUMANS)]
    x = [[rng.uniform(1.5, AREA - 1.5), rng.uniform(1.5, AREA - 1.5)]
         for _ in range(N_ROBOTS)]
    v = [[0.0, 0.0] for _ in range(N_ROBOTS)]
    theta = [rng.uniform(0, math.pi) for _ in range(N_ROBOTS)]
    s_long, s_lat = ANISO[0] * SIGMA_LOCAL, ANISO[1] * SIGMA_LOCAL
    S_local = [rot_cov(theta[i], s_long, s_lat) for i in range(N_ROBOTS)]

    # shared nuisance blocks
    shared = [0.0, 0.0]
    shared_left = 0
    # per-method persistent beliefs
    mu_prev = {m: [list(p) for p in x] for m in methods}
    V_shared = None   # rank-1 vector s_hat whose outer product is added
    shared_timer = 0

    for t in range(T):
        # truth random walk
        for i in range(N_ROBOTS):
            for k in range(2):
                v[i][k] = 0.92 * v[i][k] + rng.gauss(0, 0.035)
                x[i][k] += v[i][k]
                if x[i][k] < 0.8:
                    x[i][k] = 0.8
                    v[i][k] = abs(v[i][k])
                if x[i][k] > AREA - 0.8:
                    x[i][k] = AREA - 0.8
                    v[i][k] = -abs(v[i][k])
        # common-mode block update
        if shared_left <= 0 and rng.random() < P_SHARED_START:
            ang = rng.uniform(0, 2 * math.pi)
            mag = rng.uniform(0.6, 1.25) * SHARED_MAG
            shared = [mag * math.cos(ang), mag * math.sin(ang)]
            shared_left = rng.randint(*SHARED_LEN)
        elif shared_left > 0:
            shared_left -= 1
            if shared_left == 0:
                shared = [0.0, 0.0]

        # measurements y_i = truth + common mode + local noise (+ outlier)
        y = []
        for i in range(N_ROBOTS):
            sx, sy = math.sqrt(S_local[i][0][0]), math.sqrt(S_local[i][1][1])
            # sample from anisotropic covariance (2x2 via eigen decomposition)
            C = S_local[i]
            tr = mat2_trace(C)
            lmax = mat2_lmax(C)
            lmin = max(0.0, tr - lmax)
            # angle of major eigenvector
            if abs(C[0][1]) > 1e-12:
                ang = math.atan2(lmax - C[0][0], C[0][1])
            else:
                ang = 0.0 if C[0][0] >= C[1][1] else math.pi / 2
            u = rng.gauss(0, 1)
            w = rng.gauss(0, 1)
            e_long = math.sqrt(lmax) * u
            e_lat = math.sqrt(lmin) * w
            ex = e_long * math.cos(ang) - e_lat * math.sin(ang)
            ey = e_long * math.sin(ang) + e_lat * math.cos(ang)
            yi = (x[i][0] + shared[0] + ex,
                  x[i][1] + shared[1] + ey)
            if rng.random() < P_OUTLIER:
                oa = rng.uniform(0, 2 * math.pi)
                om = OUTLIER_MAG * rng.uniform(0.7, 1.3)
                yi = (yi[0] + om * math.cos(oa), yi[1] + om * math.sin(oa))
            y.append(yi)

        # odometry increments (noisy truth displacement)
        odom = []
        for i in range(N_ROBOTS):
            odom.append((v[i][0] + rng.gauss(0, SIGMA_ODOM),
                         v[i][1] + rng.gauss(0, SIGMA_ODOM)))

        # shared-mode detector from cross-robot innovations (odometry-predicted)
        innov = []
        for i in range(N_ROBOTS):
            px = mu_prev["mcp"][i][0] + odom[i][0]
            py = mu_prev["mcp"][i][1] + odom[i][1]
            innov.append((y[i][0] - px, y[i][1] - py))
        mi = (sum(p[0] for p in innov) / N_ROBOTS,
              sum(p[1] for p in innov) / N_ROBOTS)
        base_var = (st.mean([mat2_trace(S_local[i]) / 2.0
                             for i in range(N_ROBOTS)])
                    + SIGMA_ODOM ** 2) / N_ROBOTS
        z = math.hypot(mi[0], mi[1]) / math.sqrt(base_var + 1e-12)
        # V_shared is a rank-1 covariance along the estimated common-mode
        # direction; active shared mode is cleared early when the innovation
        # reverses (end of a shared block).
        if z > SAFE_Z:
            nrm = math.hypot(mi[0], mi[1])
            if shared_timer > 0 and V_shared is not None:
                u_prev = V_shared
                dot = mi[0] * u_prev[0] + mi[1] * u_prev[1]
                if dot < -0.5 * nrm * math.hypot(u_prev[0], u_prev[1]):
                    V_shared = None
                    shared_timer = 0
                else:
                    shared_timer = DETECT_HOLD
                    mag2 = max(0.0, SHARED_GAIN * (1.0 - 2.0 * base_var / (nrm * nrm + 1e-12)))
                    V_shared = (mi[0] * mag2, mi[1] * mag2)
            else:
                shared_timer = DETECT_HOLD
                mag2 = max(0.0, SHARED_GAIN * (1.0 - 2.0 * base_var / (nrm * nrm + 1e-12)))
                V_shared = (mi[0] * mag2, mi[1] * mag2)
        elif shared_timer > 0:
            shared_timer -= 1
        else:
            V_shared = None

        # inter-robot relative pose measurements r_{j->i} = x_j - x_i + noise
        rel_noise = [(rng.gauss(0, SIGMA_REL), rng.gauss(0, SIGMA_REL))
                     for _ in range(N_ROBOTS)]
        S_rel = [[SIGMA_REL ** 2, 0.0], [0.0, SIGMA_REL ** 2]]

        for m in methods:
            for i in range(N_ROBOTS):
                own = (y[i], S_local[i])
                # each neighbour j supplies (y_j - r_{j->i}), an estimate of x_i
                # whose covariance is S_j + S_rel; all such estimates share the
                # same common-mode absolute offset s_t -> correlated.
                cand = [own]
                for j in ((i - 1) % N_ROBOTS, (i + 1) % N_ROBOTS):
                    t_ji = (y[j][0] - (x[j][0] - x[i][0] + rel_noise[j][0]),
                            y[j][1] - (x[j][1] - x[i][1] + rel_noise[j][1]))
                    cand.append((t_ji, mat2_add(S_local[j], S_rel)))
                if m == "local":
                    mu, S = own
                elif m == "naive":
                    mu, S = fuse_naive(cand)
                    acc[m]["comm"] += 2  # receives 2 neighbours
                else:
                    cl, _ = robust_cluster(cand)
                    mu, S = fuse_ci(cl)
                    acc[m]["comm"] += 2
                    if m == "mcp" and V_shared is not None:
                        vx, vy = V_shared
                        # rank-1 shared covariance s_hat s_hat^T plus an
                        # isotropic noise floor proportional to its magnitude
                        fl = SHARED_FLOOR * (vx * vx + vy * vy) / 2.0
                        S = mat2_add(S, [[vx * vx + fl, vx * vy],
                                         [vy * vx, vy * vy + fl]])

                mu_prev[m][i] = [mu[0], mu[1]]
                # pose metrics vs set 1 (first robot only to limit dependence?
                # use all robots; errors correlated, still comparable)
                e = (mu[0] - x[i][0], mu[1] - x[i][1])
                err2 = e[0] ** 2 + e[1] ** 2
                nees = vec_quad(e, mat2_inv(S))
                acc[m]["err2"].append(err2)
                acc[m]["nees"].append(nees)
                acc[m]["covered"].append(1.0 if nees <= CHI2_95_2D else 0.0)

                # absolute-frame safety decision against static humans.
                # Directional 95% radius: r(u) = sqrt(chi2 * u^T S u) where u
                # points from the believed pose to the nearest human.
                h_near = min(humans, key=lambda h: dist(mu, h))
                d_est = dist(mu, h_near)
                u = ((h_near[0] - mu[0]) / (d_est + 1e-9),
                     (h_near[1] - mu[1]) / (d_est + 1e-9))
                r = math.sqrt(CHI2_95_2D * vec_quad(u, S))
                d_true = min(dist(x[i], h) for h in humans)
                move = 1 if (d_est - r) >= CLEARANCE else 0
                acc[m]["move"].append(move)
                acc[m]["steps"] += 1
                if move and d_true < PHYS_RADIUS:
                    acc[m]["collision"] += 1
                if not move:
                    acc[m]["wait"] += 1
                    if d_true > 0.75:
                        acc[m]["unnec_wait"] += 1

    out = {}
    for m in methods:
        a = acc[m]
        out[m] = {
            "rmse": round(math.sqrt(st.mean(a["err2"])), 4),
            "mean_nees": round(st.mean(a["nees"]), 3),
            "coverage95": round(st.mean(a["covered"]), 4),
            "collision_per_1k_steps": round(1000.0 * a["collision"] / a["steps"], 3),
            "wait_rate": round(a["wait"] / a["steps"], 4),
            "unnecessary_wait_rate": round(a["unnec_wait"] / a["steps"], 4),
            "comm_msgs_per_robot_step": round(a["comm"] / a["steps"], 3),
        }
    return out


if __name__ == "__main__":
    seeds = list(range(20))
    runs = [simulate(s) for s in seeds]
    agg = {}
    for m in runs[0]:
        agg[m] = {k: round(st.mean(r[m][k] for r in runs), 4)
                  for k in runs[0][m]}
    payload = {
        "model": "synthetic mechanism check (declared generative model, not fit)",
        "n_seeds": len(seeds),
        "steps_per_seed": T,
        "robots": N_ROBOTS,
        "humans": N_HUMANS,
        "params": {
            "sigma_local": SIGMA_LOCAL, "aniso": ANISO,
            "p_shared_start": P_SHARED_START, "shared_mag": SHARED_MAG,
            "p_outlier": P_OUTLIER, "outlier_mag": OUTLIER_MAG, "sigma_rel": SIGMA_REL,
            "clearance": CLEARANCE, "phys_radius": PHYS_RADIUS,
            "safe_z": SAFE_Z, "detect_hold": DETECT_HOLD,
            "shared_gain": SHARED_GAIN, "shared_floor": SHARED_FLOOR,
        },
        "results": agg,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
