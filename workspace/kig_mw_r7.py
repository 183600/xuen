#!/usr/bin/env python3
"""KIG-MW: Kinematic-Invariant Generalization Middleware (Round 7).

Builds on Round 6 DIM-MW (demo intent prior + intent middleware bus + online
Bayesian intent inference) and adds two inspiration words:
  - real-world generalization (sim-to-real domain shift)
  - kinematics (dimensionless, spacetime-scale-invariant motion features)

Core idea: demo-side intent likelihoods should be indexed by kinematic
INVARIANTS (ratios of acceleration, jerk, velocity, turn rate and body-frame
angles) which are unchanged by unknown real-world time/length rescaling, so
intent inference transfers without labels.  Remaining prior shift and OOD
discrepancy are corrected online by unlabeled prior adaptation and a
domain-gap-aware middleware fusion weight.

Pure standard library implementation.  Run: python kig_mw_r7.py
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

K = 5
N_AGENTS = 3
T_STEPS = 8
EPISODES = 500
SEED = 20261230
EPS = 1e-12

# canonical kinematics per intent:
# (v, a, j, omega, theta(v,a), theta(j,v))
PATTERNS = [
    (1.00, 0.20, 0.05, 0.10, 0.10, 0.20),  # 0 slow-cruise
    (2.50, 1.20, 0.40, 0.20, 0.00, 0.00),  # 1 fast-approach
    (1.20, 1.00, 0.20, 1.50, 1.57, 0.50),  # 2 sharp-turn
    (0.30, 0.80, 0.90, 0.05, 3.10, 3.00),  # 3 decel-hold
    (0.80, 0.60, 0.50, 0.90, 0.80, 1.40),  # 4 oscillatory-inspect
]

PRIOR_SIM = [0.30, 0.15, 0.20, 0.20, 0.15]
PRIOR_REAL = [0.05, 0.45, 0.10, 0.15, 0.25]

# sim domain and real domain (time scale tau, length scale L)
SIM_DOMAIN = (1.0, 1.0, 0.08, 0.00, 1.0)   # tau, L, noise, outlier_p, outlier_scale
REAL_DOMAIN = (2.0, 1.0, 0.14, 0.06, 1.8)

TAU_BASE = 0.85
GAMMA_SCT = 0.30


# --------------------------------------------------------------- utilities
def norm(v):
    s = sum(v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b):
    return -sum(p * math.log(p + EPS) for p in b if p > EPS)


def entropy_norm(b):
    return entropy(b) / math.log(len(b))


def js_divergence(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (kl(p, m) + kl(q, m))


def kl(p, q):
    return sum(a * math.log((a + EPS) / (b + EPS)) for a, b in zip(p, q) if a > EPS)


def softmax(logits):
    mx = max(logits)
    ex = [math.exp(x - mx) for x in logits]
    return norm(ex)


def gauss_sample(rng):
    return rng.gauss(0.0, 1.0)


# ---------------------------------------------------- observation synthesis
def sample_obs(rng, phi, domain):
    tau, L, noise, out_p, out_scale = domain
    v, a, j, w, th_va, th_jv = PATTERNS[phi]
    # scale the physical channels (spacetime unit change)
    vs = L / tau * v
    as_ = L / (tau * tau) * a
    js = L / (tau ** 3) * j
    ws = w / tau
    # build 2D body-frame vectors
    vx, vy = vs, 0.0
    ax, ay = as_ * math.cos(th_va), as_ * math.sin(th_va)
    jx, jy = js * math.cos(th_jv), js * math.sin(th_jv)
    # multiplicative sensor noise (relative per channel)
    n = lambda: 1.0 + noise * gauss_sample(rng)
    o = [vx * n(), vy * n(), ax * n(), ay * n(), jx * n(), jy * n(), ws * n()]
    # occasional unmodeled kinematic transient (actuator saturation / slip)
    if rng.random() < out_p:
        ch = rng.randrange(3)
        factor = out_scale if rng.random() < 0.5 else 1.0 / out_scale
        o[2 * ch] *= factor
        o[2 * ch + 1] *= factor
    return tuple(o)


def raw_features(o):
    """DIM-MW style raw observation features (not scale invariant)."""
    vx, vy, ax, ay, jx, jy, w = o
    v = math.hypot(vx, vy)
    a = math.hypot(ax, ay)
    j = math.hypot(jx, jy)
    vhat = (vx / (v + EPS), vy / (v + EPS))
    ahat = (ax / (a + EPS), ay / (a + EPS))
    jhat = (jx / (j + EPS), jy / (j + EPS))
    c_va = vhat[0] * ahat[0] + vhat[1] * ahat[1]
    s_va = vhat[0] * ahat[1] - vhat[1] * ahat[0]
    c_aj = ahat[0] * jhat[0] + ahat[1] * jhat[1]
    s_aj = ahat[0] * jhat[1] - ahat[1] * jhat[0]
    return [math.log(v + EPS), math.log(a + EPS), math.log(j + EPS),
            math.log(abs(w) + EPS), c_va, s_va, c_aj, s_aj]


def inv_features(o):
    """Kinematic invariants under spacetime rescaling:
    a/(v*omega), j*v/a^2, and body-frame direction cosines/sines."""
    vx, vy, ax, ay, jx, jy, w = o
    v = math.hypot(vx, vy)
    a = math.hypot(ax, ay)
    j = math.hypot(jx, jy)
    w = abs(w)
    r1 = math.log((a + EPS) / (v * w + EPS))
    r2 = math.log((j * v + EPS) / (a * a + EPS))
    r1 = max(-8.0, min(8.0, r1))
    r2 = max(-8.0, min(8.0, r2))
    vhat = (vx / (v + EPS), vy / (v + EPS))
    ahat = (ax / (a + EPS), ay / (a + EPS))
    jhat = (jx / (j + EPS), jy / (j + EPS))
    c_va = vhat[0] * ahat[0] + vhat[1] * ahat[1]
    s_va = vhat[0] * ahat[1] - vhat[1] * ahat[0]
    c_aj = ahat[0] * jhat[0] + ahat[1] * jhat[1]
    s_aj = ahat[0] * jhat[1] - ahat[1] * jhat[0]
    return [r1, r2, c_va, s_va, c_aj, s_aj]


# ----------------------------------------------- diagonal Gaussian model
class GaussianBank:
    def __init__(self, n_classes, dim):
        self.n = n_classes
        self.d = dim
        self.mu = [[0.0] * dim for _ in range(n_classes)]
        self.var = [[1.0] * dim for _ in range(n_classes)]
        self.samples = [[] for _ in range(n_classes)]
        self.ready = False

    def fit(self, X_by_class):
        for c in range(self.n):
            X = X_by_class[c]
            m = len(X)
            for d in range(self.d):
                vals = [x[d] for x in X]
                mean = sum(vals) / max(1, m)
                var = sum((v - mean) ** 2 for v in vals) / max(1, m)
                self.mu[c][d] = mean
                self.var[c][d] = max(var, 0.02)
        self.ready = True

    def log_lik(self, x, c):
        s = 0.0
        for d in range(self.d):
            var = self.var[c][d]
            diff = x[d] - self.mu[c][d]
            s += -0.5 * (diff * diff / var + math.log(2.0 * math.pi * var))
        return s

    def loglik_vector(self, x):
        return [self.log_lik(x, c) for c in range(self.n)]


def build_demo_data(rng):
    """Sim demos: labelled trajectories per intent."""
    raw_by_cls = [[] for _ in range(K)]
    inv_by_cls = [[] for _ in range(K)]
    for phi in range(K):
        for _ in range(60):
            for _t in range(T_STEPS):
                o = sample_obs(rng, phi, SIM_DOMAIN)
                raw_by_cls[phi].append(raw_features(o))
                inv_by_cls[phi].append(inv_features(o))
    raw_bank = GaussianBank(K, 8)
    raw_bank.fit(raw_by_cls)
    inv_bank = GaussianBank(K, 6)
    inv_bank.fit(inv_by_cls)
    # sim unlabeled invariant marginal (for domain gap estimate)
    sim_inv = [x for c in inv_by_cls for x in c]
    sim_mean = [sum(x[d] for x in sim_inv) / len(sim_inv) for d in range(6)]
    sim_sd = [
        max(1e-3, math.sqrt(
            sum((x[d] - sim_mean[d]) ** 2 for x in sim_inv) / len(sim_inv)))
        for d in range(6)
    ]
    return raw_bank, inv_bank, sim_mean, sim_sd


# --------------------------------------------- middleware belief fusion
def fuse_beliefs(local_belief, peer_items, local_entropy, local_gap):
    """Log-linear (covariance-intersection style) fusion with weights
    inversely proportional to uncertainty + kinematic domain gap."""
    items = [(local_belief, local_entropy + local_gap)]
    for b, ent, gap in peer_items:
        items.append((b, ent + gap))
    log_fused = [0.0] * K
    total_w = 0.0
    for b, risk in items:
        w = 1.0 / (0.15 + risk)
        total_w += w
        for c in range(K):
            log_fused[c] += w * math.log(b[c] + EPS)
    log_fused = [x / max(total_w, EPS) for x in log_fused]
    return softmax(log_fused)


def domain_gap_score(inv_bank, sim_mean, sim_sd, hist):
    """Mahalanobis-like divergence of recent invariant features from sim."""
    if not hist:
        return 0.0
    d2 = 0.0
    for x in hist:
        d2 += sum(((x[d] - sim_mean[d]) / sim_sd[d]) ** 2 for d in range(6))
    d2 /= max(1, len(hist))
    return min(3.0, math.sqrt(d2 / 6.0)) / 3.0


class AgentState:
    def __init__(self, agent_id):
        self.id = agent_id
        self.prior = list(PRIOR_SIM)
        self.obs_hist = []
        self.belief = list(PRIOR_SIM)
        self.gap = 0.0
        self.entropy = entropy_norm(self.belief)
        self.correct_steps = 0

    def reset_episode(self):
        self.obs_hist = []
        self.gap = 0.0


# ------------------------------------------------------------- baseline run
def run_method(method, rng, raw_bank, inv_bank, sim_mean, sim_sd):
    """Methods:
      'raw'   : DIM-MW baseline, raw features, fixed sim prior, no gap logic
      'inv'   : kinematic invariants only, fixed sim prior
      'full'  : invariants + online prior adaptation + gap-aware fusion
    """
    use_inv = method in ("inv", "full")
    adapt = method == "full"
    gap_aware = method == "full"
    priors = [list(PRIOR_SIM) for _ in range(N_AGENTS)]

    acc_sum = 0.0
    ent_sum = 0.0
    steps_sum = 0.0
    gap_sum = 0.0
    tau_sum = 0.0
    js_sum = 0.0
    cost_sum = 0.0
    n_eval = 0

    for ep in range(EPISODES):
        # one shared team/task intent drawn from shifted real prior
        r = rng.random()
        c = 0.0
        phi_true = K - 1
        for k in range(K):
            c += PRIOR_REAL[k]
            if r <= c:
                phi_true = k
                break
        true_intents = [phi_true] * N_AGENTS

        agents = [AgentState(i) for i in range(N_AGENTS)]
        for i in range(N_AGENTS):
            agents[i].prior = list(priors[i])
            agents[i].belief = list(priors[i])

        local_info = []
        # trajectory observations for each agent
        trajs = [
            [sample_obs(rng, true_intents[i], REAL_DOMAIN) for _ in range(T_STEPS)]
            for i in range(N_AGENTS)
        ]

        # --- online unlabeled prior adaptation from real trajectories
        if adapt and ep < EPISODES - 150:
            # use this unlabeled episode to tilt prior (soft EM)
            for i in range(N_AGENTS):
                logq = [math.log(priors[i][c] + EPS) for c in range(K)]
                for t in range(T_STEPS):
                    x = inv_features(trajs[i][t])
                    ll = inv_bank.loglik_vector(x)
                    for c in range(K):
                        logq[c] += ll[c]
                q = softmax(logq)
                eta = 0.08
                newp = [
                    (1 - eta) * priors[i][c] + eta * q[c] for c in range(K)
                ]
                priors[i] = norm(newp)

        # --- step-by-step inference with middleware
        first_conf_step = float(T_STEPS + 1)
        for t in range(T_STEPS):
            peer_msgs = []
            local_info = []
            for i in range(N_AGENTS):
                o = trajs[i][t]
                x = inv_features(o) if use_inv else raw_features(o)
                bank = inv_bank if use_inv else raw_bank
                ll = bank.loglik_vector(x)
                logb = [math.log(agents[i].prior[c] + EPS) + ll[c]
                        for c in range(K)]
                b_loc = softmax(logb)
                agents[i].obs_hist.append(x)
                gap = domain_gap_score(
                    inv_bank, sim_mean, sim_sd, agents[i].obs_hist[-3:]
                ) if use_inv else 0.0
                agents[i].gap = gap
                agents[i].entropy = entropy_norm(b_loc)
                local_info.append((b_loc, agents[i].entropy, gap))
            for i in range(N_AGENTS):
                if gap_aware:
                    peers = [
                        local_info[j] for j in range(N_AGENTS) if j != i
                    ]
                    agents[i].belief = fuse_beliefs(
                        local_info[i][0], peers,
                        local_info[i][1], local_info[i][2]
                    )
                else:
                    # plain log-linear pooling of local + peer beliefs
                    logf = [0.0] * K
                    for j in range(N_AGENTS):
                        for c in range(K):
                            logf[c] += math.log(local_info[j][0][c] + EPS)
                    agents[i].belief = softmax([x / N_AGENTS for x in logf])
                agents[i].entropy = entropy_norm(agents[i].belief)
                gap_sum += agents[i].gap
                H = agents[i].entropy
                tau = TAU_BASE * (1.0 - GAMMA_SCT * H * (1.0 - 0.5 * agents[i].gap))
                tau_sum += tau
                if first_conf_step > T_STEPS and agents[i].entropy < 0.5:
                    first_conf_step = t + 1

            # middleware publish next-step messages (beliefs) handled via local_info

        # evaluate final beliefs; JS on last local (pre-fusion) beliefs
        for i in range(N_AGENTS):
            bhat = max(range(K), key=lambda c: agents[i].belief[c])
            acc = 1.0 if bhat == true_intents[i] else 0.0
            acc_sum += acc
            ent_sum += agents[i].entropy
            steps_sum += first_conf_step
            js = js_divergence(local_info[0][0], local_info[1][0]) \
                if N_AGENTS > 1 else 0.0
            js_sum += js
            cost_sum += (1.0 - acc) + 0.5 * js
        n_eval += N_AGENTS

    return {
        "acc": acc_sum / n_eval,
        "entropy": ent_sum / n_eval,
        "steps_to_conf": steps_sum / n_eval,
        "gap": gap_sum / max(1, n_eval * T_STEPS),
        "tau": tau_sum / max(1, n_eval * T_STEPS),
        "js": js_sum / (n_eval / N_AGENTS),
        "cost": cost_sum / n_eval,
    }


def main():
    rng = random.Random(SEED)
    raw_bank, inv_bank, sim_mean, sim_sd = build_demo_data(rng)
    print("KIG-MW round 7 — kinematic invariants for real-world generalization")
    print(f"intents={K}, agents={N_AGENTS}, T={T_STEPS}, episodes={EPISODES}")
    print(f"sim prior={PRIOR_SIM}")
    print(f"real prior={PRIOR_REAL}")
    print(f"sim domain (tau,L,noise)={SIM_DOMAIN}")
    print(f"real domain (tau,L,noise)={REAL_DOMAIN}")
    print()
    header = (
        f"{'method':<10} {'acc':>7} {'H(b)':>7} {'t_conf':>7} "
        f"{'gap':>6} {'tau':>6} {'JS':>7} {'cost':>7}"
    )
    print(header)
    print("-" * len(header))
    results = {}
    for method in ("raw", "inv", "full"):
        r = run_method(method, random.Random(SEED + 7), raw_bank,
                       inv_bank, sim_mean, sim_sd)
        results[method] = r
        print(
            f"{method:<10} {r['acc']:7.3f} {r['entropy']:7.3f} "
            f"{r['steps_to_conf']:7.2f} {r['gap']:6.3f} {r['tau']:6.3f} "
            f"{r['js']:7.4f} {r['cost']:7.3f}"
        )
    print()
    # OOD detector sanity: distance of invariant features under both domains
    def mean_gap(domain, n=500):
        g = 0.0
        hist = []
        for _ in range(n):
            o = sample_obs(rng, rng.randrange(K), domain)
            hist.append(inv_features(o))
            g += domain_gap_score(inv_bank, sim_mean, sim_sd, hist[-3:])
        return g / n

    sim_gap = mean_gap(SIM_DOMAIN)
    real_gap = mean_gap(REAL_DOMAIN)
    print(f"domain gap estimate: sim={sim_gap:.3f}  real={real_gap:.3f}")
    print(
        "summary: raw -> full accuracy "
        f"{results['raw']['acc']:.3f} -> {results['full']['acc']:.3f}, "
        "cost "
        f"{results['raw']['cost']:.3f} -> {results['full']['cost']:.3f}"
    )


if __name__ == "__main__":
    main()
