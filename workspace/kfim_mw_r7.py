#!/usr/bin/env python3
"""KFIM: Kinematic Few-Shot Intent Middleware (Round 7).

Builds on Round 6 DIM-MW (demo intent prior + intent middleware bus + bayesian
intent inference).  Adds two inspiration words: few-shot learning and
kinematics.

Pure standard library implementation.  Run: python kfim_mw_r7.py
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

# ---------------------------------------------------------------- constants
K = 5
N_AGENTS = 3
T_STEPS = 8
EPISODES = 400
SEED = 20261230
EPS = 1e-12

# Canonical body-frame motion patterns per intent:
# (v_mag, a_mag, j_mag, omega, angle(v,a), angle(j,v))
PATTERNS = [
    (1.00, 0.20, 0.05, 0.10, 0.10, 0.20),   # slow-cruise
    (2.50, 1.20, 0.40, 0.20, 0.00, 0.00),   # fast-approach
    (1.20, 1.00, 0.20, 1.50, 1.57, 0.50),   # sharp-turn
    (0.30, 0.80, 0.90, 0.05, 3.10, 3.00),   # decel-hold
    (0.80, 0.60, 0.50, 0.90, 0.80, 1.40),   # oscillatory-inspect
]
PRIOR = [0.22, 0.18, 0.25, 0.20, 0.15]
DT = 1.0

NOISE_RAW = (0.10, 0.12, 0.18, 0.06)  # v, a, j, omega
SIGMA_KID = 0.30
SIGMA_RAW = 1.50


# ---------------------------------------------------------------- vector ops
def norm2(x, y):
    return math.hypot(x, y)


def normalize(v):
    s = sum(v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b):
    h = -sum(p * math.log(p + EPS) for p in b)
    return h


def entropy_norm(b):
    return entropy(b) / math.log(len(b))


def kl(b1, b2):
    return sum(p * math.log((p + EPS) / (q + EPS)) for p, q in zip(b1, b2))


def js_divergence(b1, b2):
    m = [0.5 * (p + q) for p, q in zip(b1, b2)]
    return 0.5 * (kl(b1, m) + kl(b2, m))


def log_pool(beliefs, weights=None):
    if weights is None:
        weights = [1.0 / len(beliefs)] * len(beliefs)
    k = len(beliefs[0])
    out = [0.0] * k
    for b, w in zip(beliefs, weights):
        for i in range(k):
            out[i] += w * math.log(b[i] + EPS)
    m = max(out)
    out = [math.exp(x - m) for x in out]
    return normalize(out)


def softmax(logits):
    m = max(logits)
    e = [math.exp(x - m) for x in logits]
    return normalize(e)


def gauss_loglik(z, mu, sigma):
    k = len(z)
    s2 = sigma * sigma
    d2 = sum((a - b) ** 2 for a, b in zip(z, mu))
    return -0.5 * (d2 / s2 + k * math.log(2.0 * math.pi * s2))


# ------------------------------------------------------------ kinematics KID
def rotate2(x, y, theta):
    c, s = math.cos(theta), math.sin(theta)
    return c * x - s * y, s * x + c * y


def canonical_raw(params):
    """Body-frame raw observation in canonical frame (theta=0, scale=1)."""
    v, a, j, w, ang_va, ang_jv = params
    ax, ay = a * math.cos(ang_va), a * math.sin(ang_va)
    jx, jy = j * math.cos(ang_jv), j * math.sin(ang_jv)
    return [v, 0.0, ax, ay, jx, jy, w]


def raw_to_kid(raw):
    """SE(3)/scale-invariant 6-D kinematic intent descriptor (KID)."""
    vx, vy, ax, ay, jx, jy, w = raw
    vn = norm2(vx, vy)
    an = norm2(ax, ay)
    jn = norm2(jx, jy)
    dot_va = vx * ax + vy * ay
    cross_va = vx * ay - vy * ax
    dot_jv = jx * vx + jy * vy
    return [
        dot_va / (vn * an + EPS),
        cross_va / (vn * an + EPS),
        abs(w) * DT,
        (an * DT) / (vn + EPS),
        (jn * DT * DT) / (vn + EPS),
        dot_jv / (jn * vn + EPS),
    ]


def add_vec(a, b):
    return [x + y for x, y in zip(a, b)]


def sub_vec(a, b):
    return [x - y for x, y in zip(a, b)]


def scale_vec(a, s):
    return [x * s for x in a]


def mean_vecs(vs):
    n = len(vs)
    return [sum(v[d] for v in vs) / n for d in range(len(vs[0]))]


# ----------------------------------------------------------- demo prototypes
def build_demo_prototypes(rng, n_demo=60):
    """Return per-intent raw and KID prototypes + raw per-dim std."""
    kid_mu = []
    raw_mu = []
    for pat in PATTERNS:
        raws, kids = [], []
        for _ in range(n_demo):
            raw = canonical_raw(pat)
            raw = [x + rng.gauss(0.0, 0.05) for x in raw]
            raws.append(raw)
            kids.append(raw_to_kid(raw))
        raw_mu.append(mean_vecs(raws))
        kid_mu.append(mean_vecs(kids))
    raw_sd = []
    for i in range(7):
        vals = []
        for pat in PATTERNS:
            for _ in range(n_demo):
                vals.append(canonical_raw(pat)[i] + rng.gauss(0, 0.05))
        m = sum(vals) / len(vals)
        raw_sd.append(math.sqrt(sum((x - m) ** 2 for x in vals) / len(vals)))
    # raw prototypes in world frame vary with rotation/scale: sigma generous
    return {"raw_mu": raw_mu, "kid_mu": kid_mu, "raw_sd": raw_sd}


# ---------------------------------------------------------- target-domain data
def target_episode_params(rng):
    """Unknown world frame rotation, uniform scale, sensor bias and drift."""
    theta = rng.uniform(0.0, 2.0 * math.pi)
    scale = rng.uniform(0.65, 1.45)
    bias_raw = [rng.gauss(0.0, 0.06) for _ in range(7)]
    kid_bias = [rng.gauss(0.0, 0.34) for _ in range(6)]
    kid_scale = [1.0 + rng.gauss(0.0, 0.05) for _ in range(6)]
    drift = [rng.gauss(0.0, 0.045) for _ in range(6)]
    return {
        "theta": theta,
        "scale": scale,
        "bias_raw": bias_raw,
        "kid_bias": kid_bias,
        "kid_scale": kid_scale,
        "drift": drift,
    }


def observe(rng, intent, dom, t=0, noisy=True):
    """Raw world-frame observation then KID extraction + residual shift."""
    pat = PATTERNS[intent]
    v, a, j, w, ang_va, ang_jv = pat
    ax, ay = a * math.cos(ang_va), a * math.sin(ang_va)
    jx, jy = j * math.cos(ang_jv), j * math.sin(ang_jv)
    vx, vy = rotate2(v, 0.0, dom["theta"])
    ax, ay = rotate2(ax, ay, dom["theta"])
    jx, jy = rotate2(jx, jy, dom["theta"])
    s = dom["scale"]
    raw = [vx * s, vy * s, ax * s, ay * s, jx * s, jy * s, w + dom["bias_raw"][6]]
    if noisy:
        ns = [NOISE_RAW[0], NOISE_RAW[0], NOISE_RAW[1], NOISE_RAW[1],
              NOISE_RAW[2], NOISE_RAW[2], NOISE_RAW[3]]
        raw = [x + rng.gauss(0.0, sd) for x, sd in zip(raw, ns)]
        raw = [x + b for x, b in zip(raw, dom["bias_raw"])]
    kid = raw_to_kid(raw)
    shift = [dom["kid_bias"][i] + dom["drift"][i] * t for i in range(6)]
    kid = [kid_scale_corr(k, dom["kid_scale"][i], shift[i])
           for i, k in enumerate(kid)]
    if noisy:
        kid = [z + rng.gauss(0.0, 0.09) for z in kid]
    return raw, kid


def kid_scale_corr(z, scale, shift):
    return z * scale + shift


# ------------------------------------------------------ KFIM belief machinery
def local_belief(z, prototypes, sigma, prior):
    logp = [math.log(prior[k] + EPS) +
            gauss_loglik(z, prototypes[k], sigma) for k in range(K)]
    return softmax(logp)


def few_shot_adapt(demos, support_kid, K_shot):
    """Labeled K-shot calibration: estimate shared domain bias + shrink to
    per-intent support mean.  Returns adapted KID prototypes and bias estimate."""
    mu = demos["kid_mu"]
    if K_shot <= 0 or not support_kid:
        return [list(m) for m in mu], [0.0] * 6
    support_means = [mean_vecs(support_kid[k]) for k in range(K)]
    diffs = [sub_vec(support_means[k], mu[k]) for k in range(K)]
    bias_hat = mean_vecs(diffs)
    lam = K_shot / (K_shot + 2.0)
    adapted = []
    for k in range(K):
        residual = sub_vec(diffs[k], bias_hat)
        adapted.append(add_vec(add_vec(mu[k], bias_hat),
                               scale_vec(residual, lam)))
    return adapted, bias_hat


def sample_support(rng, dom, K_shot):
    support = []
    for k in range(K):
        samples = [observe(rng, k, dom, t=0, noisy=True)[1]
                   for _ in range(K_shot)]
        support.append(samples)
    return support


def run_intent_experiment():
    """Accuracy / entropy / sample efficiency under sim-to-real shift."""
    rng = random.Random(SEED)
    demos = build_demo_prototypes(rng)

    methods = ["B1_DIM_MW_raw", "B3_KFIM_no_fewshot", "B2_KFIM_K1",
               "B2_KFIM_K3", "B2_KFIM_K5", "B2_KFIM_K3_online"]
    stats = {m: {"acc": 0.0, "ent": 0.0, "n": 0,
                 "first90": [], "support_used": 0} for m in methods}

    for ep in range(EPISODES):
        dom = target_episode_params(rng)
        true_intent = rng.randrange(K)
        true_intents = [true_intent] * N_AGENTS

        support = {kk: sample_support(rng, dom, kk) for kk in (1, 3, 5)}
        adapted = {}
        for kk in (1, 3, 5):
            adapted[kk], _ = few_shot_adapt(demos, support[kk], kk)

        # online adaptation state for K3_online (starts from K=3 calibration)
        prot_online = [list(p) for p in adapted[3]]
        _, b_hat_online = few_shot_adapt(demos, support[3], 3)

        beliefs = {m: [[1.0 / K] * K for _ in range(N_AGENTS)]
                   for m in methods}
        hit90 = {m: None for m in methods}

        for t in range(T_STEPS):
            # each agent observes own noisy sensor stream
            local_by_method = {m: [] for m in methods}
            for i in range(N_AGENTS):
                intent = true_intents[i]
                raw, kid = observe(rng, intent, dom, t=t, noisy=True)

                # B1: DIM-MW with raw (non-kinematic) observation
                b1 = local_belief(raw, demos["raw_mu"], SIGMA_RAW, PRIOR)
                local_by_method["B1_DIM_MW_raw"].append(b1)

                # B3: KID but static demo prototypes (no few-shot)
                b3 = local_belief(kid, demos["kid_mu"], SIGMA_KID, PRIOR)
                local_by_method["B3_KFIM_no_fewshot"].append(b3)

                for kk in (1, 3, 5):
                    b = local_belief(kid, adapted[kk], SIGMA_KID, PRIOR)
                    local_by_method[f"B2_KFIM_K{kk}"].append(b)

                # online: adapt prototypes with confident pseudo-labels
                b_on = local_belief(kid, prot_online, SIGMA_KID, PRIOR)
                local_by_method["B2_KFIM_K3_online"].append(b_on)
                if max(b_on) > 0.75:
                    khat = b_on.index(max(b_on))
                    err = sub_vec(kid, prot_online[khat])
                    # slow shared bias tracking (small lr)
                    b_hat_online = [0.92 * bh + 0.08 * e
                                    for bh, e in zip(b_hat_online, err)]
                    prot_online = [
                        add_vec(add_vec(demos["kid_mu"][k], b_hat_online),
                                scale_vec(sub_vec(adapted[3][k],
                                                  add_vec(demos["kid_mu"][k],
                                                          b_hat_online)),
                                          0.7))
                        for k in range(K)
                    ]

            # middleware fusion (log-linear pool) across agents
            for m in methods:
                fused_agents = []
                for i in range(N_AGENTS):
                    peers = [local_by_method[m][j]
                             for j in range(N_AGENTS) if j != i]
                    fused = log_pool([local_by_method[m][i]] + peers,
                                     [0.5 / N_AGENTS] +
                                     [(0.5 / (N_AGENTS - 1))] * (N_AGENTS - 1))
                    beliefs[m][i] = fused
                    fused_agents.append(fused)

                # evaluate: agent i estimates its own intent
                acc_step = sum(
                    1 for i in range(N_AGENTS)
                    if beliefs[m][i].index(max(beliefs[m][i])) == true_intents[i]
                ) / N_AGENTS
                ent_step = sum(entropy_norm(beliefs[m][i])
                               for i in range(N_AGENTS)) / N_AGENTS
                stats[m]["acc"] += acc_step
                stats[m]["ent"] += ent_step
                stats[m]["n"] += 1
                if hit90[m] is None and acc_step >= 0.9 and ent_step < 0.35:
                    hit90[m] = t
                    stats[m]["first90"].append(t)

        for m in ("B2_KFIM_K1", "B2_KFIM_K3", "B2_KFIM_K5"):
            stats[m]["support_used"] = int(m[-1])

    return stats


# --------------------------------------------------------------- GAM retrieval
def run_gam_experiment():
    """Intent + kinematic conditioned pose-memory retrieval hit rate."""
    rng = random.Random(SEED + 11)
    M = 12
    trials = 3000
    hits = {"B1_pose_only": 0, "B3_pose_intent": 0, "B2_pose_intent_kin": 0}
    for _ in range(trials):
        mem_pos = [(math.cos(2 * math.pi * j / M) * 2.0,
                    math.sin(2 * math.pi * j / M) * 2.0) for j in range(M)]
        mem_tag = [rng.randrange(K) for _ in range(M)]
        mem_kid = [list(PATTERNS[mem_tag[j]])[:0] for j in range(M)]
        # descriptor per memory: intent prototype + executed motion mode
        mem_kid = []
        for j in range(M):
            base = raw_to_kid(canonical_raw(PATTERNS[mem_tag[j]]))
            mode = [rng.choice((-0.6, 0.6)) if d in (2, 3) else 0.0
                    for d in range(6)]
            mem_kid.append([z + mz + rng.gauss(0, 0.12)
                            for z, mz in zip(base, mode)])
        # ensure each intent appears; also create near-pose confusers
        target = rng.randrange(M)
        pose_q = (mem_pos[target][0] + rng.gauss(0, 0.65),
                  mem_pos[target][1] + rng.gauss(0, 0.65))
        intent_q = mem_tag[target]
        kid_q = [z + rng.gauss(0, 0.12) for z in mem_kid[target]]
        # noisy intent belief around true intent
        logits = [0.0] * K
        logits[intent_q] = 2.2
        belief_q = softmax(logits)

        for name in hits:
            best_s, best_j = -1e18, -1
            for j in range(M):
                dp = math.hypot(pose_q[0] - mem_pos[j][0],
                                pose_q[1] - mem_pos[j][1])
                s = -dp * dp / (2 * 0.9 * 0.9)
                if name != "B1_pose_only":
                    onehot = [1.0 if g == mem_tag[j] else EPS
                              for g in range(K)]
                    s -= 0.55 * kl(belief_q, normalize(onehot))
                if name == "B2_pose_intent_kin":
                    dk = sum((a - b) ** 2 for a, b in
                             zip(kid_q, mem_kid[j]))
                    s -= 1.4 * dk
                if s > best_s:
                    best_s, best_j = s, j
            if best_j == target:
                hits[name] += 1
    return {k: v / trials for k, v in hits.items()}


# -------------------------------------------------- kinematic predictive lead
def run_lead_experiment():
    """Collaboration lead time from constant-velocity TTC prediction."""
    rng = random.Random(SEED + 23)
    lead_times = []
    reactive_trigger_steps = []
    predictive_trigger_steps = []
    n = 500
    for _ in range(n):
        d0 = rng.uniform(4.0, 6.0)
        v_rel = rng.uniform(0.35, 0.85)
        horizon = 3.0
        d_safe = 0.6
        # steps until distance threshold (discrete)
        t_react = max(0.0, (d0 - d_safe) / v_rel)
        d_pred = min(d0, v_rel * horizon + d_safe * 0.0)
        t_pred = max(0.0, (d0 - v_rel * horizon) / v_rel)
        lead_times.append(max(0.0, t_react - t_pred))
        reactive_trigger_steps.append(t_react)
        predictive_trigger_steps.append(t_pred)
    return {
        "lead_mean": sum(lead_times) / n,
        "lead_p10": sorted(lead_times)[int(0.1 * n)],
        "react_mean": sum(reactive_trigger_steps) / n,
        "pred_mean": sum(predictive_trigger_steps) / n,
    }


# --------------------------------------------------------------- CCG with kin
def run_ccg_experiment():
    """Kinematic feasibility + intent-consistency cost allocation."""
    rng = random.Random(SEED + 37)
    n_tasks, n_ctrl = 4, 3
    beta = 0.5
    lr = 0.05
    J_base, J_kfim = [], []
    viol_base, viol_kfim = [], []
    for ep in range(EPISODES):
        base_cost = [[rng.uniform(0.8, 2.0) for _ in range(n_ctrl)]
                     for _ in range(n_tasks)]
        # kinematic feasibility score: margin from joint limit / workspace
        feas = [[rng.uniform(0.0, 1.0) for _ in range(n_ctrl)]
                for _ in range(n_tasks)]
        # belief per controller over intent
        beliefs = []
        for i in range(n_ctrl):
            logits = [rng.gauss(0, 1.0) for _ in range(K)]
            beliefs.append(softmax(logits))
        lam = [0.0] * n_ctrl

        # B1 DIM-MW: no kinematic feasibility filter, only JS cost
        assign_b1 = []
        used = set()
        for j in range(n_tasks):
            best = None
            for i in range(n_ctrl):
                c = base_cost[j][i] * (1 + lam[i] + beta *
                                       js_divergence(beliefs[i], beliefs[j % n_ctrl]))
                if best is None or c < best[0]:
                    best = (c, i)
            assign_b1.append(best)
            used.add(best[1])
        # evaluate both policies on the same augmented objective:
        # base*(1+lam+beta*JS) + 3.0 * [kinematically infeasible]
        jb = 0.0
        vb = 0
        for j, (_, i) in enumerate(assign_b1):
            c_aug = (base_cost[j][i] *
                     (1 + lam[i] + beta *
                      js_divergence(beliefs[i], beliefs[j % n_ctrl])))
            if feas[j][i] < 0.25:
                c_aug += 3.0
                vb += 1
            jb += c_aug

        # KFIM: kinematic infeasibility penalty (margin < 0.25) in decision
        assign_k = []
        for j in range(n_tasks):
            best = None
            for i in range(n_ctrl):
                pen = 1.0 if feas[j][i] >= 0.25 else 4.0
                c = (base_cost[j][i] * pen *
                     (1 + lam[i] + beta *
                      js_divergence(beliefs[i], beliefs[j % n_ctrl])))
                if best is None or c < best[0]:
                    best = (c, i)
            assign_k.append(best)
        jk = 0.0
        vk = 0
        for j, (_, i) in enumerate(assign_k):
            c_aug = (base_cost[j][i] *
                     (1 + lam[i] + beta *
                      js_divergence(beliefs[i], beliefs[j % n_ctrl])))
            if feas[j][i] < 0.25:
                c_aug += 3.0
                vk += 1
            jk += c_aug

        J_base.append(jb)
        J_kfim.append(jk)
        viol_base.append(vb)
        viol_kfim.append(vk)

        # lambda update for next episode (dummy reliability gap)
        for i in range(n_ctrl):
            lam[i] = max(0.0, lam[i] + lr * rng.uniform(-0.2, 0.2))

    mb, mk = sum(J_base) / EPISODES, sum(J_kfim) / EPISODES
    return {
        "J_base": mb,
        "J_kfim": mk,
        "J_drop_pct": 100.0 * (mb - mk) / mb,
        "viol_base_pct": 100.0 * sum(viol_base) / (EPISODES * n_tasks),
        "viol_kfim_pct": 100.0 * sum(viol_kfim) / (EPISODES * n_tasks),
    }


# ----------------------------------------------------------- middleware comms
def run_comm_experiment():
    """Adaptive TTL / threshold publishing vs fixed-rate intent broadcast."""
    rng = random.Random(SEED + 51)
    T = 60
    agents = N_AGENTS
    fixed_msgs = agents * T
    adaptive_msgs = 0
    last_b = [[1.0 / K] * K for _ in range(agents)]
    true_intent = 2
    for t in range(T):
        for i in range(agents):
            # repeated observations: evidence concentrates on true intent
            logits = [rng.gauss(0.0, 1.0) for _ in range(K)]
            logits[true_intent] += 0.20 * (t + 1)
            b = softmax(logits)
            delta = sum(abs(x - y) for x, y in zip(b, last_b[i]))
            h = entropy_norm(b)
            # adaptive publish: skip when certain and belief change is tiny
            if h < 0.45 and delta < 0.10:
                continue
            adaptive_msgs += 1
            last_b[i] = b
    bytes_fixed = fixed_msgs * 4 * K
    bytes_adaptive = adaptive_msgs * 4 * K
    return {
        "fixed_msgs": fixed_msgs,
        "adaptive_msgs": adaptive_msgs,
        "drop_pct": 100.0 * (fixed_msgs - adaptive_msgs) / fixed_msgs,
        "bytes_fixed": bytes_fixed,
        "bytes_adaptive": bytes_adaptive,
    }


# -------------------------------------------------------------------- driver
def main():
    intent_stats = run_intent_experiment()
    gam = run_gam_experiment()
    lead = run_lead_experiment()
    ccg = run_ccg_experiment()
    comm = run_comm_experiment()

    print("=== KFIM Round-7 simulation (seed=%d, episodes=%d) ===" %
          (SEED, EPISODES))
    print("\n[1] Few-shot kinematic intent inference under sim-to-real shift")
    for m in ("B1_DIM_MW_raw", "B3_KFIM_no_fewshot",
              "B2_KFIM_K1", "B2_KFIM_K3", "B2_KFIM_K5",
              "B2_KFIM_K3_online"):
        st = intent_stats[m]
        acc = 100.0 * st["acc"] / st["n"]
        ent = st["ent"] / st["n"]
        first = (sum(st["first90"]) / len(st["first90"])
                 if st["first90"] else float("nan"))
        print(f"  {m:24s} acc={acc:5.1f}%  H_norm={ent:4.3f} "
              f"first90={first:4.2f}")

    print("\n[2] GAM pose-memory retrieval hit rate")
    for k, v in gam.items():
        print(f"  {k:22s} hit={100.0 * v:5.1f}%")

    print("\n[3] Kinematic predictive collaboration lead")
    print(f"  reactive trigger mean = {lead['react_mean']:.2f} steps")
    print(f"  predictive trigger mean = {lead['pred_mean']:.2f} steps")
    print(f"  lead mean = {lead['lead_mean']:.2f} steps "
          f"(p10={lead['lead_p10']:.2f})")

    print("\n[4] Kinematic-feasibility CCG allocation")
    print(f"  J_base={ccg['J_base']:.3f}  J_kfim={ccg['J_kfim']:.3f}  "
          f"drop={ccg['J_drop_pct']:.1f}%")
    print(f"  infeasible assignments: base={ccg['viol_base_pct']:.1f}%  "
          f"kfim={ccg['viol_kfim_pct']:.1f}%")

    print("\n[5] Intent middleware communication")
    print(f"  fixed msgs={comm['fixed_msgs']}  adaptive={comm['adaptive_msgs']} "
          f"drop={comm['drop_pct']:.1f}%  "
          f"bytes {comm['bytes_fixed']}->{comm['bytes_adaptive']}")


if __name__ == "__main__":
    main()
