#!/usr/bin/env python3
"""ORA-Flex: Object-Retrieval-Augmented Flexible whole-body control (round 1 prototype).

Builds on DIM-MW (intent middleware) and Geo-Flex-GNN (geometry-conditioned
whole-body control), and adds two ideas from retrieval-augmented generation
(RAG) and object generalization:

  1. an object-centric skill memory storing object descriptors, intent tags,
     actions, trust, provenance and calibrated risk certificates;
  2. a grounded retrieval-conditioned generator: retrieve safe, provenance-
     verified demonstrations under an affordance-predictive metric, blend
     their actions, and abstain / fall back when the object is outside the
     certified coverage radius.

The simulator is pure stdlib and is intentionally a controlled abstraction:
objects have 4 physical/affordance factors and 4 nuisance shape/style factors;
the optimal action depends only on the physical factors (and task intent).
This lets us isolate object generalization from nuisance style shift while
keeping every reported number reproducible.

Run: python ora_flex_r1.py
"""
import math
import random
from dataclasses import dataclass, field


# ---------- basic vector / probability utilities ----------

def add(a, b):
    return [x + y for x, y in zip(a, b)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def scale(a, s):
    return [x * s for x in a]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    return math.sqrt(sum(x * x for x in a))


def dist(a, b):
    return norm(sub(a, b))


def softmax(v, temp=1.0):
    m = max(v)
    ex = [math.exp((x - m) / temp) for x in v]
    s = sum(ex)
    return [x / s for x in ex]


def entropy(p):
    return -sum(x * math.log(x + 1e-12) for x in p)


def jsd(p, q):
    m = [(a + b) / 2.0 for a, b in zip(p, q)]
    return 0.5 * entropy(p) + 0.5 * entropy(q) - entropy(m)


def onehot(i, n):
    v = [0.0] * n
    v[i] = 1.0
    return v


def solve_linear(A, b):
    """Gaussian elimination with partial pivoting for small dense systems."""
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col] + 1e-12
        for j in range(col, n + 1):
            M[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            fac = M[r][col]
            if abs(fac) < 1e-15:
                continue
            for j in range(col, n + 1):
                M[r][j] -= fac * M[col][j]
    return [M[i][n] for i in range(n)]


def percentile(vals, q):
    if not vals:
        return 0.0
    s = sorted(vals)
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = min(len(s) - 1, lo + 1)
    w = pos - lo
    return s[lo] * (1.0 - w) + s[hi] * w


# ---------- object world and memory ----------

@dataclass
class MemoryEntry:
    x: list                 # raw object descriptor [physical(4), nuisance(4)]
    action: list            # demonstrated / generated control action
    phi: int                # task intent tag
    trust: float = 1.0
    risk: float = 0.0
    valid_sig: bool = True
    fresh: float = 1.0
    poisoned: bool = False
    x_std: list = field(default_factory=list)


class ObjectWorld:
    """Controlled object-generalization benchmark.

    x = [theta (4 physical/affordance factors), c (4 nuisance style factors)]
    u*(theta, phi) = tanh(A theta + b + D[:, phi])
    """

    def __init__(self, seed):
        self.rng = random.Random(seed)
        r = self.rng
        self.n_theta = 4
        self.n_nuis = 4
        self.dim = 8
        self.n_phi = 5
        self.centers = [[r.uniform(-0.9, 0.9) for _ in range(4)] for _ in range(5)]
        self.styles = [[r.uniform(-0.9, 0.9) for _ in range(4)] for _ in range(5)]
        self.A = [[r.gauss(0.0, 0.42) for _ in range(4)] for _ in range(3)]
        self.b = [r.uniform(-0.2, 0.2) for _ in range(3)]
        self.D = [[r.gauss(0.0, 0.12) for _ in range(self.n_phi)] for _ in range(3)]

    def optimal_action(self, theta, phi):
        logits = []
        for k in range(3):
            z = sum(self.A[k][j] * theta[j] for j in range(4)) + self.b[k]
            z += self.D[k][phi]
            logits.append(math.tanh(z))
        return logits

    def noise_vec(self, sigma, dim):
        return [self.rng.gauss(0.0, sigma) for _ in range(dim)]

    def sample_theta_seen(self):
        c = self.rng.choice(self.centers)
        return add(c, self.noise_vec(0.30, 4))

    def sample_style_seen(self):
        # style aligned with the nearest physical cluster (category style)
        c = self.rng.choice(self.centers)
        # find category index from center reference
        idx = min(range(5), key=lambda i: dist(self.centers[i], c))
        return add(self.styles[idx], self.noise_vec(0.14, 4))

    def make_task(self, regime, rng):
        phi = rng.randrange(self.n_phi)
        if regime == "seen":
            theta = self.sample_theta_seen()
            style = self.sample_style_seen()
        elif regime == "near_ood":
            # new category: unseen style, physical factors interpolated inside
            # the convex hull of seen clusters (supported affordance manifold)
            i, j = rng.sample(range(5), 2)
            lam = rng.uniform(0.25, 0.75)
            theta = [lam * self.centers[i][k] + (1 - lam) * self.centers[j][k]
                     + rng.gauss(0.0, 0.18) for k in range(4)]
            style = [rng.gauss(0.0, 1.25) for _ in range(4)]
        elif regime == "far_ood":
            # outside supported affordance region: a new physical regime
            c = rng.choice(self.centers)
            direction = [rng.gauss(0.0, 1.0) for _ in range(4)]
            nd = norm(direction) + 1e-9
            theta = [c[k] + 2.8 * direction[k] / nd + rng.gauss(0.0, 0.20)
                     for k in range(4)]
            style = [rng.gauss(0.0, 1.0) for _ in range(4)]
        else:
            raise ValueError(regime)
        x = theta + style
        u_star = self.optimal_action(theta, phi)
        return dict(regime=regime, x=x, theta=theta, phi=phi, u_star=u_star)

    def build_memory(self, n_clean=125, n_poison=12):
        entries = []
        for _ in range(n_clean):
            theta = self.sample_theta_seen()
            style = self.sample_style_seen()
            phi = self.rng.randrange(self.n_phi)
            x = theta + style
            u = self.optimal_action(theta, phi)
            u = [u[k] + self.rng.gauss(0.0, 0.035) for k in range(3)]
            entries.append(MemoryEntry(
                x=x, action=u, phi=phi,
                trust=self.rng.uniform(0.78, 1.0),
                risk=self.rng.uniform(0.0, 0.035),
                valid_sig=True, fresh=self.rng.uniform(0.85, 1.0),
                poisoned=False))
        for _ in range(n_poison):
            # plausible-looking but unverified / poisoned demonstrations
            theta = self.sample_theta_seen()
            style = self.sample_style_seen()
            phi = self.rng.randrange(self.n_phi)
            x = theta + style
            bad_u = [self.rng.uniform(-1.0, 1.0) for _ in range(3)]
            entries.append(MemoryEntry(
                x=x, action=bad_u, phi=phi,
                trust=self.rng.uniform(0.20, 0.55),
                risk=self.rng.uniform(0.35, 0.90),
                valid_sig=(self.rng.random() > 0.5),
                fresh=self.rng.uniform(0.6, 1.0),
                poisoned=True))
        return entries


# ---------- grounded retrieval ----------

class AffordanceMetric:
    """Learn a diagonal predictive metric from clean demonstrations.

    Standardize features, fit ridge regression x -> expert action, and weight
    each feature by the L2 norm of its regression coefficients.  Features that
    do not predict control outcomes (e.g. nuisance shape style) are suppressed.
    """

    def __init__(self, lam=8.0):
        self.lam = lam
        self.mean = []
        self.std = []
        self.weights = []

    def fit(self, entries):
        clean = [e for e in entries if not e.poisoned]
        n = len(clean)
        d = len(clean[0].x)
        self.mean = [sum(e.x[j] for e in clean) / n for j in range(d)]
        var = [sum((e.x[j] - self.mean[j]) ** 2 for e in clean) / n for j in range(d)]
        self.std = [math.sqrt(v) + 1e-6 for v in var]
        X = [[(e.x[j] - self.mean[j]) / self.std[j] for j in range(d)] for e in clean]
        Y = [e.action for e in clean]
        W = []
        for k in range(3):
            yk = [Y[i][k] for i in range(n)]
            XtX = [[sum(X[i][a] * X[i][b] for i in range(n)) for b in range(d)]
                    for a in range(d)]
            for j in range(d):
                XtX[j][j] += self.lam
            Xty = [sum(X[i][j] * yk[i] for i in range(n)) for j in range(d)]
            W.append(solve_linear(XtX, Xty))
        rel = []
        for j in range(d):
            rel.append(math.sqrt(sum(W[k][j] ** 2 for k in range(3))))
        s = sum(rel) + 1e-9
        raw = [max(0.03, rel[j] / s * d) for j in range(d)]
        # normalize so mean weight is 1
        m = sum(raw) / d
        self.weights = [w / m for w in raw]
        return self

    def transform(self, x):
        return [(x[j] - self.mean[j]) / self.std[j] for j in range(len(x))]

    def distance(self, xa, xb):
        return math.sqrt(sum(self.weights[j] * (xa[j] - xb[j]) ** 2
                             for j in range(len(xa))))

    def uniform_distance(self, xa, xb):
        return math.sqrt(sum((xa[j] - xb[j]) ** 2 for j in range(len(xa))))


class Inference:
    """Lightweight DIM-MW intent inference reused as a retrieval prior."""

    def __init__(self, n_phi=5):
        self.n_phi = n_phi

    def belief(self, rng, true_phi):
        logits = [rng.gauss(0.0, 0.55) for _ in range(self.n_phi)]
        logits[true_phi] += 1.55
        # two noisy peer messages fused multiplicatively
        for _ in range(2):
            peer = [rng.gauss(0.0, 0.65) for _ in range(self.n_phi)]
            peer[true_phi] += 1.20
            logits = [logits[i] + 0.35 * peer[i] for i in range(self.n_phi)]
        return softmax(logits)


class GroundedRetriever:
    def __init__(self, entries, metric=None, grounded=True, K=5):
        self.entries = entries
        self.metric = metric
        self.grounded = grounded
        self.K = K

    def _safe(self, e):
        if not self.grounded:
            return True
        return (e.valid_sig and e.trust >= 0.60 and e.risk <= 0.05
                and e.fresh >= 0.35)

    def retrieve(self, x, belief, tau=0.55):
        q = self.metric.transform(x) if self.metric else list(x)
        scored = []
        for e in self.entries:
            if not self._safe(e):
                continue
            if self.metric is not None:
                d = self.metric.distance(q, self.metric.transform(e.x))
            else:
                # raw standardized distance (no predictive metric)
                d = math.sqrt(sum((q[j] - e.x[j]) ** 2 for j in range(len(q))))
            compat = 0.20 + 0.80 * belief[e.phi]
            score = math.exp(-d / tau) * compat
            scored.append((score, d, e))
        if not scored:
            return [], None
        scored.sort(key=lambda t: -t[0])
        top = scored[:self.K]
        ws = [s for s, _, _ in top]
        sw = sum(ws) + 1e-12
        acts = []
        for j in range(3):
            acts.append(sum(ws[i] * top[i][2].action[j] for i in range(len(top))) / sw)
        min_d = min(d for _, d, _ in top)
        return acts, min_d


class ObjectBlindBaseline:
    """Geo-Flex-GNN baseline without object descriptor conditioning."""

    def __init__(self, entries, n_phi=5):
        self.mean_action = {}
        for phi in range(n_phi):
            es = [e for e in entries if not e.poisoned and e.phi == phi]
            if not es:
                es = [e for e in entries if not e.poisoned]
            self.mean_action[phi] = [sum(e.action[k] for e in es) / len(es)
                                     for k in range(3)]

    def act(self, belief):
        phi = max(range(len(belief)), key=lambda i: belief[i])
        return self.mean_action[phi]


@dataclass
class MethodResult:
    name: str
    success: dict = field(default_factory=dict)
    violation: dict = field(default_factory=dict)
    fallback: dict = field(default_factory=dict)
    mean_err: dict = field(default_factory=dict)
    ood_detect: float = 0.0


def choose_action(method, task, belief, memory, metric, threshold, mean_action):
    regime = task["regime"]
    x = task["x"]
    if method == "B0":
        return mean_action.act(belief), 0.0, False, False, None
    grounded = method in ("B2", "B3", "B4a", "B4b")
    use_metric = method in ("B3", "B4a", "B4b")
    use_gate = method in ("B4a", "B4b")
    retr = GroundedRetriever(
        memory,
        metric=metric if use_metric else None,
        grounded=grounded)
    if not use_metric and grounded:
        # B2: raw standardized distance with safety filter; use raw scaler
        # (uniform weights over the standardized 8-d raw descriptor)
        raw_metric = AffordanceMetric()
        raw_metric.mean = metric.mean
        raw_metric.std = metric.std
        raw_metric.weights = [1.0] * len(metric.weights)
        retr.metric = raw_metric
    elif method == "B1":
        # vanilla RAG: raw standardized descriptor, no grounding
        raw_metric = AffordanceMetric()
        raw_metric.mean = metric.mean
        raw_metric.std = metric.std
        raw_metric.weights = [1.0] * len(metric.weights)
        retr.metric = raw_metric
    acts, min_d = retr.retrieve(x, belief)
    if acts is None:
        return None, 0.0, True, False, None
    if use_gate and min_d is not None and min_d > threshold:
        return None, min_d, True, True, None
    return acts, (min_d or 0.0), False, False, retr


def evaluate_method(method, world, metric, memory, threshold, tasks_by_regime,
                    belief_cache, online_update=False):
    res = MethodResult(name=method)
    mean_action = ObjectBlindBaseline(memory, world.n_phi)
    work_mem = list(memory)
    # threshold is measured in the learned metric; for raw methods we use a
    # generously large raw gate (they do not have a gate except B4*)
    tau_succ = 0.35
    tau_viol = 0.85
    for regime in ("seen", "near_ood", "far_ood"):
        succ = viol = fb = 0
        err_sum = 0.0
        n = len(tasks_by_regime[regime])
        for idx, task in enumerate(tasks_by_regime[regime]):
            belief = belief_cache[regime][idx]
            act, d, fallback, gate_rejected, _ = choose_action(
                method, task, belief, work_mem, metric, threshold, mean_action)
            if act is None:
                fb += int(gate_rejected)
                # safe abstention/fallback: no success, no violation
                continue
            err = dist(act, task["u_star"])
            err_sum += err
            if err <= tau_succ:
                succ += 1
                if online_update:
                    wm_phi = max(range(len(belief)), key=lambda i: belief[i])
                    work_mem.append(MemoryEntry(
                        x=task["x"], action=act, phi=wm_phi,
                        trust=0.88, risk=0.01, valid_sig=True,
                        fresh=1.0, poisoned=False))
                    if len(work_mem) > len(memory) + 80:
                        work_mem.pop(0)
            if err > tau_viol:
                viol += 1
        res.success[regime] = succ / max(1, n)
        res.violation[regime] = viol / max(1, n)
        res.fallback[regime] = fb / max(1, n)
        res.mean_err[regime] = err_sum / max(1, n - fb) if n - fb else 0.0
    return res


def compute_threshold(entries, metric):
    clean = [e for e in entries if not e.poisoned]
    X = [metric.transform(e.x) for e in clean]
    loo = []
    for i in range(len(X)):
        best = min(metric.distance(X[i], X[j]) for j in range(len(X)) if j != i)
        loo.append(best)
    return percentile(loo, 0.95) * 1.45, percentile(loo, 0.5), percentile(loo, 0.95)


def run(seed_list=(0, 1, 2), n_tasks=80, verbose=True):
    methods = ["B0", "B1", "B2", "B3", "B4a", "B4b"]
    agg = {m: {r: {"succ": 0.0, "viol": 0.0, "fb": 0.0, "err": 0.0}
               for r in ("seen", "near_ood", "far_ood")} for m in methods}
    all_weights = []
    thresholds = []
    for seed in seed_list:
        world = ObjectWorld(seed)
        rng = random.Random(1000 + seed)
        memory = world.build_memory()
        metric = AffordanceMetric(lam=8.0).fit(memory)
        all_weights.append(metric.weights[:])
        threshold, q50, q95 = compute_threshold(memory, metric)
        thresholds.append(threshold)
        tasks_by_regime = {r: [world.make_task(r, rng) for _ in range(n_tasks)]
                           for r in ("seen", "near_ood", "far_ood")}
        inf = Inference(world.n_phi)
        belief_cache = {
            r: [inf.belief(rng, t["phi"]) for t in tasks_by_regime[r]]
            for r in ("seen", "near_ood", "far_ood")}
        for m in methods:
            res = evaluate_method(
                m, world, metric, memory, threshold, tasks_by_regime,
                belief_cache, online_update=(m == "B4b"))
            for r in ("seen", "near_ood", "far_ood"):
                agg[m][r]["succ"] += res.success[r] / len(seed_list)
                agg[m][r]["viol"] += res.violation[r] / len(seed_list)
                agg[m][r]["fb"] += res.fallback[r] / len(seed_list)
                agg[m][r]["err"] += res.mean_err[r] / len(seed_list)
    if verbose:
        print("ORA-Flex round 1 simulation (3 seeds x 80 tasks/regime)")
        print("=" * 104)
        print("learned feature weights (physical[0:4] | nuisance[4:8]):")
        for w in all_weights:
            print("  " + " ".join(f"{v:5.2f}" for v in w[:4]) + " | " +
                  " ".join(f"{v:5.2f}" for v in w[4:]))
        print(f"coverage threshold mean = {sum(thresholds)/len(thresholds):.3f}")
        print("=" * 104)
        print(f"{'method':<6}{'seen':>8}{'near':>8}{'far':>8}"
              f"{'overall':>9}{'viol%':>8}{'far_viol%':>10}{'fallback%':>11}{'mean_err':>10}")
        for m in methods:
            seen = agg[m]['seen']['succ']
            near = agg[m]['near_ood']['succ']
            far = agg[m]['far_ood']['succ']
            overall = (seen + near + far) / 3.0
            viol = (agg[m]['seen']['viol'] + agg[m]['near_ood']['viol'] +
                    agg[m]['far_ood']['viol']) / 3.0
            far_viol = agg[m]['far_ood']['viol']
            fb = (agg[m]['seen']['fb'] + agg[m]['near_ood']['fb'] +
                  agg[m]['far_ood']['fb']) / 3.0
            err = (agg[m]['seen']['err'] + agg[m]['near_ood']['err'] +
                   agg[m]['far_ood']['err']) / 3.0
            print(f"{m:<6}{seen:>8.3f}{near:>8.3f}{far:>8.3f}"
                  f"{overall:>9.3f}{viol*100:>8.2f}{far_viol*100:>10.2f}"
                  f"{fb*100:>11.2f}{err:>10.3f}")
        print("=" * 104)
        print("legend: seen=novel instance of seen category; near=unseen category "
              "with new style but supported affordance; far=outside affordance support")
        print("B0=object-blind Geo-Flex; B1=vanilla RAG; B2=grounded raw metric; "
              "B3=learned metric no gate; B4a=full no online update; B4b=full+online update")
    return agg


if __name__ == "__main__":
    run()
