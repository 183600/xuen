#!/usr/bin/env python3
"""UG-DIM (User-Testing Guided, Generalization-aware DIM) — R7 minimal simulation.

Zero third-party dependencies. Run: python utg_dim_r7.py
Compares:
  B0 = DIM-MW (R6): static demo prior + static likelihood
  B1 = scenario experts (domain randomization) without active user tests
  B2 = UG-DIM full: scenario-conditioned experts + active user-test coverage
       + middleware intention fusion + online scenario adaptation
"""
import math
import random
from collections import defaultdict

K = 4
LOGS = lambda x: math.log(max(x, 1e-12))


def softmax(xs):
    m = max(xs)
    e = [math.exp(x - m) for x in xs]
    s = sum(e)
    return [v / s for v in e]


def gauss_pdf(o, mu, var=1.0):
    d2 = (o[0] - mu[0]) ** 2 + (o[1] - mu[1]) ** 2
    return math.exp(-0.5 * d2 / var) / (2 * math.pi * var)


def ent(b):
    return -sum(p * LOGS(p) for p in b)


def kl(p, q):
    return sum(pi * (LOGS(pi) - LOGS(qi)) for pi, qi in zip(p, q))


def js(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


base_angles = [0.0, math.pi / 2, math.pi, 1.5 * math.pi]


def theta_of(z):
    return 1.6 * (z[0] - 0.5) + 1.2 * (z[1] - 0.5)


def mu_of(z):
    # Scenario rotates and shifts the four intent signatures.
    th = theta_of(z)
    c, s = math.cos(th), math.sin(th)
    shift = ((z[0] - 0.5) * 2.0, (z[1] - 0.5) * 2.0)
    out = []
    for a in base_angles:
        x, y = 1.0 * math.cos(a + th), 1.0 * math.sin(a + th)
        out.append((x + shift[0], y + shift[1]))
    return out


def true_prior(z):
    # Intent priors depend smoothly on scenario factors; shifted scenarios
    # sit outside the nominal training grid.
    logits = []
    th = theta_of(z)
    for k, a in enumerate(base_angles):
        logits.append(1.5 * math.cos(a + th - 0.4) + 2.5 * z[0] * math.cos(a)
                      + 1.8 * z[1] * math.sin(a))
    return softmax(logits)


def sample_cat(rng, p):
    r, acc = rng.random(), 0.0
    for i, pi in enumerate(p):
        acc += pi
        if r <= acc:
            return i
    return len(p) - 1


def sample_obs(rng, mu, sigma=1.0):
    return (rng.gauss(mu[0], sigma), rng.gauss(mu[1], sigma))


def scenario_kernel(z, experts, h=0.35):
    ws = []
    for zs, _, _ in experts:
        d2 = (z[0] - zs[0]) ** 2 + (z[1] - zs[1]) ** 2
        ws.append(math.exp(-0.5 * d2 / (h * h)) + 1e-9)
    s = sum(ws)
    return [w / s for w in ws]


class StaticDIM:
    """R6 DIM-MW: one static prior and one static Gaussian likelihood."""

    def __init__(self, rng, train_scenarios, n_demo=40):
        counts = [0.0] * K
        means = [[0.0, 0.0] for _ in range(K)]
        for z in train_scenarios:
            native_mu = mu_of(z)
            pz = true_prior(z)
            for _ in range(n_demo):
                k = sample_cat(rng, pz)
                o = sample_obs(rng, native_mu[k])
                counts[k] += 1
                means[k][0] += o[0]
                means[k][1] += o[1]
        total = sum(counts)
        self.prior = [c / total for c in counts]
        self.mu = [(means[k][0] / max(counts[k], 1),
                    means[k][1] / max(counts[k], 1)) for k in range(K)]
        # Slightly inflated variance to average source-scenario variation.
        self.var = 1.35

    def predict(self, z):
        return self.prior[:], self.mu, self.var


class ScenarioExperts:
    """Scenario-conditioned experts (demo + optional active user tests)."""

    def __init__(self, rng, train_scenarios, n_demo=40, label_noise=0.08):
        self.experts = []  # (z, prior, mus)
        for z in train_scenarios:
            self._add_expert_from_samples(rng, z, n_demo, label_noise)
        self.h = 0.35

    def _add_expert_from_samples(self, rng, z, n, label_noise):
        native_mu = mu_of(z)
        pz = true_prior(z)
        counts = [1.0] * K  # Laplace smoothing
        ssum = [[0.0, 0.0] for _ in range(K)]
        for _ in range(n):
            k = sample_cat(rng, pz)
            o = sample_obs(rng, native_mu[k])
            lab = k if rng.random() > label_noise else rng.randrange(K)
            counts[lab] += 1
            ssum[lab][0] += o[0]
            ssum[lab][1] += o[1]
        tot = sum(counts)
        prior = [c / tot for c in counts]
        mus = []
        for k in range(K):
            if counts[k] > 1:
                mus.append((ssum[k][0] / counts[k], ssum[k][1] / counts[k]))
            else:
                mus.append(native_mu[k])
        self.experts.append((z, prior, mus))

    def active_user_tests(self, rng, test_scenarios, n_queries=25, label_noise=0.05):
        """Failure-driven/coverage user testing: add experts at the least
        covered test scenarios until budget is spent."""
        coverage = [min(math.hypot(z[0] - zs[0], z[1] - zs[1])
                        for zs, _, _ in self.experts)
                    for z in test_scenarios]
        order = sorted(range(len(test_scenarios)), key=lambda i: -coverage[i])
        spent = 0
        added = []
        idx = 0
        while spent < n_queries and idx < len(order):
            z = test_scenarios[order[idx]]
            q = min(n_queries - spent, 8)
            self._add_expert_from_samples(rng, z, q, label_noise)
            spent += q
            added.append(z)
            idx += 1
        return spent, added

    def predict(self, z):
        ws = scenario_kernel(z, self.experts, self.h)
        prior = [0.0] * K
        mus = [[0.0, 0.0] for _ in range(K)]
        for w, (_, pz, mz) in zip(ws, self.experts):
            for k in range(K):
                prior[k] += w * pz[k]
                mus[k][0] += w * mz[k][0]
                mus[k][1] += w * mz[k][1]
        s = sum(prior)
        prior = [max(v / s, 1e-9) for v in prior]
        return prior, [tuple(m) for m in mus], 1.0


class Agent:
    def __init__(self, prior, mus, var):
        self.prior, self.mus, self.var = prior, mus, var
        self.belief = prior[:]

    def observe(self, o):
        b = [self.belief[k] * gauss_pdf(o, self.mus[k], self.var)
             for k in range(K)]
        s = sum(b)
        self.belief = [v / s for v in b] if s > 0 else self.prior[:]
        return self.belief


def fuse_middleware(beliefs):
    # Log-linear pooling (covariance-intersection surrogate), equal trust.
    w = 1.0 / len(beliefs)
    logb = [0.0] * K
    for b in beliefs:
        for k in range(K):
            logb[k] += w * LOGS(b[k])
    return softmax(logb)


def run_episode(rng, model, z, n_agents=3, steps=10):
    prior, mus, var = model.predict(z)
    true_phi = sample_cat(rng, true_prior(z))
    true_mu = mu_of(z)[true_phi]
    agents = [Agent(prior, mus, var) for _ in range(n_agents)]
    fused = prior[:]
    hist = []
    for t in range(steps):
        local = []
        for a in agents:
            o = sample_obs(rng, true_mu)
            local.append(a.observe(o))
        fused = fuse_middleware(local)
        hist.append(fused)
    acc = int(max(range(K), key=lambda k: fused[k]) == true_phi)
    conf = max(fused)
    e = ent(fused)
    # lead time proxy: first step when fused belief entropy < 0.5
    lead = steps
    for t, b in enumerate(hist):
        if ent(b) < 0.5:
            lead = t + 1
            break
    return acc, e, conf, lead


def ece(samples, bins=5):
    # samples: (confidence, correct)
    total = len(samples)
    err = 0.0
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        bucket = [(c, a) for c, a in samples if lo <= c < hi or (i == bins - 1 and c == 1.0)]
        if not bucket:
            continue
        avg_conf = sum(c for c, _ in bucket) / len(bucket)
        acc = sum(a for _, a in bucket) / len(bucket)
        err += len(bucket) / total * abs(avg_conf - acc)
    return err


def evaluate(rng, model, heldout, episodes=60, steps=10):
    accs, ents, leads, calib = [], [], [], []
    for z in heldout:
        for _ in range(episodes):
            a, e, c, l = run_episode(rng, model, z, steps=steps)
            accs.append(a)
            ents.append(e)
            leads.append(l)
            calib.append((c, a))
    return (sum(accs) / len(accs), sum(ents) / len(ents),
            sum(leads) / len(leads), ece(calib))


def main():
    rng = random.Random(20261230)
    train = [(0.2, 0.2), (0.2, 0.5), (0.2, 0.8), (0.5, 0.2),
             (0.5, 0.5), (0.5, 0.8), (0.8, 0.5)]
    test_pool = [(0.85, 0.15), (0.15, 0.85), (0.85, 0.85), (0.9, 0.5), (0.5, 0.9)]
    heldout = [(0.9, 0.15), (0.2, 0.9), (0.9, 0.9)]

    dim = StaticDIM(rng, train)
    experts = ScenarioExperts(rng, train)
    # Ablation: scenario experts, no active user testing.
    res_b0 = evaluate(rng, dim, heldout)
    res_b1 = evaluate(rng, experts, heldout)
    spent, added = experts.active_user_tests(rng, test_pool, n_queries=30)
    res_b2 = evaluate(rng, experts, heldout)

    print("=== UG-DIM R7 simulation ===")
    print("train scenarios:", len(train), "| held-out shifted:", heldout)
    print("active user tests: budget=%d spent=%d | added experts near: %s"
          % (30, spent, [(round(z[0], 2), round(z[1], 2)) for z in added]))
    print()
    hdr = "%-34s %8s %8s %8s %8s" % (
        "method", "acc", "H(b)", "lead", "ECE")
    print(hdr)
    print("-" * len(hdr))
    rows = [
        ("B0 DIM-MW (R6, static)", res_b0),
        ("B1 scenario experts, no user test", res_b1),
        ("B2 UG-DIM (experts+user tests)", res_b2),
    ]
    for name, (a, e, l, c) in rows:
        print("%-34s %8.3f %8.3f %8.2f %8.3f" % (name, a, e, l, c))

    # Prior adaptation diagnostic: expected prior shift across held-out.
    print()
    for z in heldout:
        p_static = dim.prior
        pt = true_prior(z)
        p_pred, _, _ = experts.predict(z)
        print("z=(%.2f,%.2f) KL(true||static)=%.3f  KL(true||UG-DIM)=%.3f"
              % (z[0], z[1], kl(pt, p_static), kl(pt, p_pred)))
    print()
    print("scenario generalization gap (acc drop source->heldout):")
    res_src = evaluate(rng, experts, [(0.5, 0.5)], episodes=40)
    print("source (0.5,0.5) acc=%.3f vs held-out acc=%.3f (drop=%.3f)"
          % (res_src[0], res_b2[0], res_src[0] - res_b2[0]))
    print("max risk: active user tests can overfit the finite test pool and "
          "miss unseen failure modes; coverage guarantee depends on test-suite ε-net quality.")


if __name__ == "__main__":
    main()
