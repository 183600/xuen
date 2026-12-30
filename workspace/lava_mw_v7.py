#!/usr/bin/env python3
# LAVA-MW (Round 7): Vision-Language-Action backbone + Data Augmentation + Intent Middleware
# Zero third-party dependencies. Run: python lava_mw_v7.py
import math
import random
from collections import defaultdict

K = 5
D_VIS, D_LANG, D_ACT = 8, 6, 4
D = D_VIS + D_LANG + D_ACT
SLICES = {"vis": (0, D_VIS), "lang": (D_VIS, D_VIS + D_LANG), "act": (D_VIS + D_LANG, D)}

BASE_EPS = 0.28  # observation noise scale in source domain


def l2(v):
    n = math.sqrt(sum(x * x for x in v)) + 1e-12
    return [x / n for x in v]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def softmax(z):
    m = max(z)
    e = [math.exp(v - m) for v in z]
    s = sum(e) + 1e-12
    return [v / s for v in e]


def entropy(p):
    return -sum(v * math.log(v + 1e-12) for v in p)


def kl(p, q):
    return sum(p[i] * math.log((p[i] + 1e-12) / (q[i] + 1e-12)) for i in range(len(p)))


def js(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


class Sim:
    """Synthetic multi-agent VLA world: (vision, language, action) observations per intent."""

    def __init__(self, seed=7):
        rng = random.Random(seed)
        self.m = []
        for k in range(K):
            blocks = []
            for d in (D_VIS, D_LANG, D_ACT):
                base = [math.sin(0.9 * (i + 1) * (k + 1)) + 0.6 * rng.gauss(0, 1) for i in range(d)]
                # make prototypes spread within each modality so bias shifts hurt
                base = [b + (0.5 if i == (k % d) else 0.0) for i, b in enumerate(base)]
                blocks.extend(l2(base))
            self.m.append(blocks)

    def make_bias(self, seed=123, scales=(0.0, 0.0, 0.0)):
        rng = random.Random(seed)
        out = {}
        for m, (lo, hi) in SLICES.items():
            sc = scales[["vis", "lang", "act"].index(m)]
            out[m] = [rng.gauss(0, sc) for _ in range(hi - lo)]
        return out

    def sample(self, k, rng, bias=None, drop=(0.0, 0.0, 0.0)):
        out = list(self.m[k])
        bias = bias or {}
        for m, (lo, hi) in SLICES.items():
            b = bias.get(m, [0.0] * (hi - lo))
            dp = drop[["vis", "lang", "act"].index(m)]
            for idx, i in enumerate(range(lo, hi)):
                if dp > 0 and rng.random() < dp:
                    out[i] = 0.0
                out[i] += rng.gauss(0, BASE_EPS) + b[idx]
        return out


def augment(x, rng, strength, mods=("vis", "lang", "act")):
    """Label-preserving augmentation family A = {A_vis, A_lang, A_act}."""
    y = list(x)
    if "vis" in mods:
        lo, hi = SLICES["vis"]
        scale = rng.uniform(0.8, 1.2)
        bias = [rng.gauss(0, 0.30 * strength) for _ in range(hi - lo)]
        for idx, i in enumerate(range(lo, hi)):
            if rng.random() < 0.15 * strength:
                y[i] = 0.0
            else:
                y[i] = scale * y[i] + bias[idx] + rng.gauss(0, 0.10 * strength)
    if "lang" in mods:
        lo, hi = SLICES["lang"]
        bias = [rng.gauss(0, 0.22 * strength) for _ in range(hi - lo)]
        for idx, i in enumerate(range(lo, hi)):
            if rng.random() < 0.12 * strength:
                y[i] *= 0.3
            else:
                y[i] += bias[idx] + rng.gauss(0, 0.08 * strength)
    if "act" in mods:
        lo, hi = SLICES["act"]
        speed = rng.uniform(0.85, 1.15)
        for i in range(lo, hi):
            y[i] = speed * y[i] + rng.gauss(0, 0.06 * strength)
    return y


class DemoIntentPrior:
    """Round-6 baseline: cluster demo embeddings + diagonal Gaussian likelihood, no augmentation."""

    def __init__(self, demos, seed=0):
        rng = random.Random(seed)
        flat = [x for k in range(K) for traj in demos[k] for x in traj]
        centers = [list(flat[rng.randrange(len(flat))])]
        while len(centers) < K:
            far = max(flat, key=lambda x: min(sum((a - b) ** 2 for a, b in zip(x, c)) for c in centers))
            centers.append(list(far))
        assign = [0] * len(flat)
        for _ in range(10):
            for i, x in enumerate(flat):
                assign[i] = min(range(K), key=lambda c: sum((a - b) ** 2 for a, b in zip(x, centers[c])))
            for c in range(K):
                members = [flat[i] for i in range(len(flat)) if assign[i] == c]
                if members:
                    centers[c] = [sum(m[j] for m in members) / len(members) for j in range(D)]
        self.means, self.vars = [], []
        for c in range(K):
            members = [flat[i] for i in range(len(flat)) if assign[i] == c] or [centers[c]]
            mu = [sum(m[j] for m in members) / len(members) for j in range(D)]
            var = [max(1e-3, sum((m[j] - mu[j]) ** 2 for m in members) / len(members)) for j in range(D)]
            self.means.append(mu)
            self.vars.append(var)
        self.prior = [1.0 / K] * K
        # align unsupervised cluster ids to demo intent labels by majority vote
        label_of = [k for k in range(K) for _ in demos[k] for _ in range(4)]
        self.label_map = list(range(K))
        used = set()
        for c in range(K):
            votes = ""
            counts = [0] * K
            idx = 0
            for k in range(K):
                ntraj = len(demos[k])
                for _ in range(ntraj * 4):
                    if assign[idx] == c:
                        counts[k] += 1
                    idx += 1
            order = sorted(range(K), key=lambda k: -counts[k])
            pick = next((k for k in order if k not in used), order[0])
            used.add(pick)
            self.label_map[c] = pick

    def likelihood(self, x, c):
        s = 0.0
        for j in range(D):
            v = self.vars[c][j]
            s += -0.5 * (math.log(2 * math.pi * v) + (x[j] - self.means[c][j]) ** 2 / v)
        return s

    def posterior(self, x, tta=1, rng=None, strength=0.0, **kw):
        logits = [0.0] * K
        for c in range(K):
            logits[self.label_map[c]] = math.log(self.prior[c] + 1e-12) + self.likelihood(x, c)
        return softmax(logits)


class VLAIntentEncoder:
    """Shared VLA encoder f_theta: (o_vis, l_lang, a_act) -> per-modality logits, trained on augmented demos."""

    def __init__(self, demos, aug_strength=1.0, aug_mods=("vis", "lang", "act"), epochs=25, lr=0.15, seed=0):
        rng = random.Random(seed)
        self.aug_strength = aug_strength
        self.aug_mods = tuple(aug_mods)
        self.W = {m: [[0.0] * (hi - lo) for _ in range(K)] for m, (lo, hi) in SLICES.items()}
        self.b = [0.0] * K
        self.temp = 6.0
        # source prototypes per modality (for shift detection and baseline comparison)
        self.protos = {}
        for m, (lo, hi) in SLICES.items():
            ps = []
            for k in range(K):
                acc = [0.0] * (hi - lo)
                for traj in demos[k]:
                    for x in traj:
                        xb = l2(x[lo:hi])
                        acc = [a + bb for a, bb in zip(acc, xb)]
                ps.append(l2(acc))
            self.protos[m] = ps
        self._train(demos, rng, epochs, lr)

    def _block_logits(self, x, m):
        lo, hi = SLICES[m]
        xb = l2(x[lo:hi])
        return [dot(self.W[m][k], xb) for k in range(K)]

    def _modality_weights(self, x, use_shift=False):
        if not use_shift:
            return {m: 1.0 / len(SLICES) for m in SLICES}
        raw = {}
        for m, (lo, hi) in SLICES.items():
            xb = l2(x[lo:hi])
            best = max(dot(xb, p) for p in self.protos[m])
            shift_m = max(0.0, 1.0 - best)
            raw[m] = math.exp(-3.0 * shift_m)
        s = sum(raw.values()) + 1e-12
        return {m: v / s for m, v in raw.items()}

    def _post_from_weights(self, x, w):
        acc = list(self.b)
        for m in SLICES:
            lg = self._block_logits(x, m)
            for k in range(K):
                acc[k] += w[m] * lg[k]
        return softmax([self.temp * v for v in acc])

    def posterior(self, x, tta=1, rng=None, strength=None, mods=None, use_shift=False):
        rng = rng or random.Random(0)
        strength = self.aug_strength if strength is None else strength
        w = self._modality_weights(x, use_shift)
        if tta <= 1:
            return self._post_from_weights(x, w)
        acc = [0.0] * K
        for _ in range(tta):
            xa = augment(x, rng, 0.6 * strength, mods or self.aug_mods)
            p = self._post_from_weights(xa, w)
            for k in range(K):
                acc[k] += p[k]
        return [v / tta for v in acc]

    def _train(self, demos, rng, epochs, lr):
        samples = [(k, x) for k in range(K) for traj in demos[k] for x in traj]
        for _ in range(epochs):
            rng.shuffle(samples)
            for k, x in samples:
                views = [x]
                if self.aug_strength > 0 and self.aug_mods:
                    views += [augment(x, rng, self.aug_strength, self.aug_mods) for _ in range(2)]
                for xv in views:
                    w = self._modality_weights(xv, False)
                    p = self._post_from_weights(xv, w)
                    for c in range(K):
                        g = p[c] - (1.0 if c == k else 0.0)
                        self.b[c] -= lr * 0.1 * g
                        for m, (lo, hi) in SLICES.items():
                            xb = l2(xv[lo:hi])
                            for j in range(hi - lo):
                                self.W[m][c][j] -= lr * w[m] * g * xb[j] + lr * 1e-3 * self.W[m][c][j]


def fuse_beliefs(beliefs, weights=None):
    weights = weights or [1.0 / len(beliefs)] * len(beliefs)
    logf = [0.0] * K
    for w, b in zip(weights, beliefs):
        for k in range(K):
            logf[k] += w * math.log(max(b[k], 1e-12))
    return softmax(logf)


class IntentMiddleware:
    def __init__(self, n_agents, ttl=4.0, drop=0.0):
        self.cache = {}
        self.ttl = ttl
        self.drop = drop

    def publish(self, aid, belief, t):
        self.cache[aid] = (list(belief), t)

    def subscribe(self, aid, t, rng):
        peers = []
        for j, (b, ts) in self.cache.items():
            if j != aid and t - ts <= self.ttl and rng.random() >= self.drop:
                peers.append(b)
        return peers


class LAVAMW:
    def __init__(self, encoder, n_agents=3, base_tau=0.70, gamma=0.35, beta=0.5,
                 use_tta=True, use_shift=True, tta_views=5, drop=0.0, seed=0):
        self.enc = encoder
        self.n_agents = n_agents
        self.base_tau = base_tau
        self.gamma = gamma
        self.beta = beta
        self.use_tta = use_tta
        self.use_shift = use_shift
        self.tta_views = tta_views
        self.mw = IntentMiddleware(n_agents, drop=drop)
        self.rng = random.Random(seed)
        self.lam = defaultdict(float)

    def step(self, t, beliefs, obs_by_agent):
        new_beliefs = []
        for i in range(self.n_agents):
            x = obs_by_agent[i]
            p = self.enc.posterior(
                x,
                tta=self.tta_views if self.use_tta else 1,
                rng=self.rng,
                use_shift=self.use_shift,
            )
            prev = beliefs[i] if beliefs else p
            b = [prev[k] ** 0.5 * p[k] for k in range(K)]
            s = sum(b) + 1e-12
            b = [v / s for v in b]
            self.mw.publish(i, b, t)
            new_beliefs.append(b)
        fused = []
        for i in range(self.n_agents):
            peers = self.mw.subscribe(i, t, self.rng)
            fused.append(fuse_beliefs([new_beliefs[i]] + peers))
        return new_beliefs, fused

    def shift_score(self, obs_by_agent):
        out = {}
        for m, (lo, hi) in SLICES.items():
            vals = []
            for x in obs_by_agent:
                xb = l2(x[lo:hi])
                vals.append(1.0 - max(dot(xb, p) for p in self.enc.protos[m]))
            out[m] = sum(vals) / len(vals)
        return out

    def threshold(self, belief, shift=0.0):
        H = entropy(belief) / math.log(K)
        tau = self.base_tau * (1.0 - self.gamma * H)
        if self.use_shift:
            tau *= (1.0 + 0.5 * min(1.0, shift))
        return max(0.15, min(0.95, tau))

    def assignment_cost(self, fused):
        c = 0.0
        for i in range(self.n_agents):
            for j in range(i + 1, self.n_agents):
                c += 1.0 + self.lam[i] + self.beta * js(fused[i], fused[j])
        return c / max(1, self.n_agents - 1)


def evaluate(name, make_model, episodes=80, steps=12, bias_scales=(0.0, 0.0, 0.0), drop=(0.0, 0.0, 0.0)):
    rng = random.Random(1234)
    sim = Sim(seed=11)
    bias = sim.make_bias(seed=77, scales=bias_scales)
    accs, ents, convs, costs, success = [], [], [], [], []
    for ep in range(episodes):
        model = make_model(seed=ep)
        k_true = ep % K
        beliefs = None
        agents = 3
        conv = steps + 1
        cost_sum = 0.0
        for t in range(steps):
            obs = [sim.sample(k_true, rng, bias, drop) for _ in range(agents)]
            if hasattr(model, "enc"):
                beliefs, fused = model.step(t, beliefs, obs)
                cost_sum += model.assignment_cost(fused)
            else:
                new_b = []
                for i in range(agents):
                    prev = beliefs[i] if beliefs else model.prior
                    p = model.posterior(obs[i])
                    b = [prev[k] * p[k] for k in range(K)]
                    s = sum(b) + 1e-12
                    b = [v / s for v in b]
                    new_b.append(b)
                beliefs = new_b
                fused = [fuse_beliefs([beliefs[i]]) for i in range(agents)]
            mean_b = [sum(fused[i][k] for i in range(agents)) / agents for k in range(K)]
            if max(range(K), key=lambda k: mean_b[k]) == k_true and entropy(mean_b) < 0.45 and conv == steps + 1:
                conv = t
        mean_b = [sum(beliefs[i][k] for i in range(agents)) / agents for k in range(K)]
        ok = max(range(K), key=lambda k: mean_b[k]) == k_true
        accs.append(1.0 if ok else 0.0)
        ents.append(entropy(mean_b))
        convs.append(conv)
        costs.append(cost_sum / steps if hasattr(model, "assignment_cost") else 0.0)
        success.append(1.0 if ok and conv <= 8 else 0.0)
    print(f"{name:24s} acc={sum(accs)/episodes:.3f} H={sum(ents)/episodes:.3f} "
          f"conv={sum(convs)/episodes:5.2f} succ={sum(success)/episodes:.3f} "
          f"cost={sum(costs)/episodes:.3f}")


def main():
    rng = random.Random(99)
    sim = Sim(seed=11)
    demos = [[[sim.sample(k, rng) for _ in range(4)] for _ in range(6)] for k in range(K)]

    print("== Source domain (no shift) ==")
    dim = DemoIntentPrior(demos)
    evaluate("DIM-MW (R6 baseline)", lambda seed: dim)
    enc_full = VLAIntentEncoder(demos, aug_strength=1.0)
    evaluate("LAVA-MW (full)", lambda seed: LAVAMW(enc_full, seed=seed))

    print("\n== Target domain: vision-dominant shift + occlusion ==")
    bias_scales, drop = (1.2, 0.3, 0.15), (0.20, 0.10, 0.0)
    dim = DemoIntentPrior(demos)
    evaluate("DIM-MW (R6 baseline)", lambda seed: dim, bias_scales=bias_scales, drop=drop)
    evaluate("LAVA-MW (full)", lambda seed: LAVAMW(enc_full, seed=seed), bias_scales=bias_scales, drop=drop)
    evaluate("LAVA-MW no shift-adapt", lambda seed: LAVAMW(enc_full, seed=seed, use_shift=False), bias_scales=bias_scales, drop=drop)
    evaluate("LAVA-MW no TTA", lambda seed: LAVAMW(enc_full, seed=seed, use_tta=False), bias_scales=bias_scales, drop=drop)
    for mod in ("vis", "lang", "act"):
        mods = tuple(m for m in ("vis", "lang", "act") if m != mod)
        enc = VLAIntentEncoder(demos, aug_strength=1.0, aug_mods=mods)
        evaluate(f"LAVA-MW no {mod}-aug", lambda seed, e=enc: LAVAMW(e, seed=seed), bias_scales=bias_scales, drop=drop)
    enc_none = VLAIntentEncoder(demos, aug_strength=0.0, aug_mods=())
    evaluate("LAVA-MW no aug", lambda seed: LAVAMW(enc_none, seed=seed), bias_scales=bias_scales, drop=drop)

    print("\n== Robustness: packet loss 20% ==")
    evaluate("LAVA-MW drop=0.2", lambda seed: LAVAMW(enc_full, seed=seed, drop=0.2), bias_scales=bias_scales, drop=drop)

    print("\n== Shift sweep: vision bias magnitude (episodes=40) ==")
    for sv in (0.0, 0.4, 0.8, 1.2, 1.6):
        print(f"-- vision bias sigma = {sv}")
        evaluate("  DIM-MW", lambda seed: dim, episodes=40, bias_scales=(sv, 0.3, 0.15))
        evaluate("  LAVA-MW", lambda seed: LAVAMW(enc_full, seed=seed), episodes=40, bias_scales=(sv, 0.3, 0.15))

    print("\n== Shift-detection trace (single episode, target) ==")
    rng2 = random.Random(5)
    k_true = 2
    m = LAVAMW(enc_full, seed=1)
    beliefs = None
    bias = sim.make_bias(seed=77, scales=bias_scales)
    for t in range(6):
        obs = [sim.sample(k_true, rng2, bias, drop) for _ in range(3)]
        beliefs, fused = m.step(t, beliefs, obs)
        mb = [sum(fused[i][k] for i in range(3)) / 3 for k in range(K)]
        sh = m.shift_score(obs)
        print(f"t={t} H={entropy(mb):.3f} tau={m.threshold(mb, sum(sh.values())/3):.3f} "
              f"shift(vis={sh['vis']:.2f},lang={sh['lang']:.2f},act={sh['act']:.2f}) "
              f"argmax={max(range(K), key=lambda k: mb[k])}")


if __name__ == "__main__":
    main()
