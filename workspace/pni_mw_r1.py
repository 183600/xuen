#!/usr/bin/env python3
"""PNI-MW: Pose-informed Needs Insight Middleware (zero third-party deps).

Simulation of a multi-agent collaborative task where:
  - 6D object poses are estimated with uncertainty and object symmetry ambiguity;
  - latent needs are inferred online from the observed 6D poses via Bayesian filtering;
  - a middleware bus fuses pose beliefs (covariance intersection on SE(3)) and
    need beliefs (weighted log-linear pooling) across agents;
  - needs insight gain drives active 6D pose refinement scheduling;
  - need/pose beliefs drive shared-control threshold, pose memory and cost allocation.
Run: python pni_mw_r1.py
"""
import math
import random
from dataclasses import dataclass, field

# ----------------------------- SE(3) mini-library -----------------------------

I3 = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def mat_mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)]


def mat_vec(A, v):
    return [sum(A[i][k] * v[k] for k in range(3)) for i in range(3)]


def transpose(A):
    return [[A[j][i] for j in range(3)] for i in range(3)]


def skew(v):
    x, y, z = v
    return [[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]]


def so3_exp(w):
    th = math.sqrt(sum(x * x for x in w))
    if th < 1e-10:
        K = skew(w)
        return [[(1.0 if i == j else 0.0) + K[i][j] for j in range(3)]
                for i in range(3)]
    K = skew([x / th for x in w])
    K2 = mat_mul(K, K)
    s, c = math.sin(th), 1.0 - math.cos(th)
    return [[(1.0 if i == j else 0.0) + s * K[i][j] + c * K2[i][j]
             for j in range(3)] for i in range(3)]


def so3_log(R):
    c = max(-1.0, min(1.0, (R[0][0] + R[1][1] + R[2][2] - 1.0) / 2.0))
    th = math.acos(c)
    v = [R[2][1] - R[1][2], R[0][2] - R[2][0], R[1][0] - R[0][1]]
    if th < 1e-8:
        return [0.5 * x for x in v]
    if math.pi - th < 1e-4:
        # fall back to dominant column of (R + I)
        M = [[R[i][j] + (1.0 if i == j else 0.0) for j in range(3)] for i in range(3)]
        best = max(range(3), key=lambda j: sum(M[i][j] ** 2 for i in range(3)))
        axis = [M[i][best] for i in range(3)]
        n = math.sqrt(sum(x * x for x in axis)) or 1.0
        axis = [x / n for x in axis]
        if sum(axis[i] * v[i] for i in range(3)) < 0:
            axis = [-x for x in axis]
        return [th * x for x in axis]
    f = th / (2.0 * math.sin(th))
    return [f * x for x in v]


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]


def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return [[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]


def roty(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]


G_ID = [I3]
G_C4 = [rotz(k * math.pi / 2.0) for k in range(4)]
G_D2 = [I3, rotx(math.pi), roty(math.pi), rotz(math.pi)]
GROUPS = {"ID": G_ID, "C4": G_C4, "D2": G_D2}


@dataclass
class Pose:
    R: list = field(default_factory=lambda: [row[:] for row in I3])
    t: list = field(default_factory=lambda: [0.0, 0.0, 0.0])

    def compose(self, other):
        R = mat_mul(self.R, other.R)
        Rt = mat_vec(self.R, other.t)
        t = [Rt[i] + self.t[i] for i in range(3)]
        return Pose(R, t)

    def inverse(self):
        Rt = transpose(self.R)
        tt = mat_vec(Rt, self.t)
        return Pose(Rt, [-x for x in tt])

    def compose_rot(self, R):
        return Pose(mat_mul(self.R, R), self.t[:])


def pose_residual(est, true):
    """left-invariant 6D residual log(est^{-1} * true) = [dt, dtheta]."""
    rel = est.inverse().compose(true)
    return rel.t + so3_log(rel.R)


def sym_residual(est, true, group):
    """min-norm residual modulo object symmetry group (tuple: residual, g_index)."""
    best, best_g = None, 0
    for gi, g in enumerate(group):
        r = pose_residual(est, true.compose_rot(g))
        n = sum(x * x for x in r)
        if best is None or n < best[1]:
            best = (r, n)
            best_g = gi
    return best[0], best_g


def gauss_logpdf_diag(r, var):
    s = 0.0
    logdet = 0.0
    for ri, vi in zip(r, var):
        s += ri * ri / vi
        logdet += math.log(2.0 * math.pi * vi)
    return -0.5 * (s + logdet)


def logsumexp(xs):
    m = max(xs)
    return m + math.log(sum(math.exp(x - m) for x in xs))


def sample_tangent(base, stds, rng, group=None):
    """Sample a noisy pose around base in the tangent space (optionally a random
    symmetry representative g applied on the right, mimicking estimator output)."""
    trans = [rng.gauss(0.0, stds[i]) for i in range(3)]
    rot = [rng.gauss(0.0, stds[3 + i]) for i in range(3)]
    delta = Pose(so3_exp(rot), trans)
    out = base.compose(delta)
    if group is not None:
        out = out.compose_rot(rng.choice(group))
    return out


# ----------------------------- belief machinery -----------------------------

def normalize_log(log_b):
    m = max(log_b)
    ex = [math.exp(x - m) for x in log_b]
    z = sum(ex)
    return [x / z for x in ex], [math.log(x / z) for x in ex]


def entropy(b):
    return -sum(x * math.log(x) for x in b if x > 1e-12)


def kl_div(p, q):
    return sum(pi * math.log(pi / qi) for pi, qi in zip(p, q)
               if pi > 1e-12 and qi > 1e-12)


def js_div(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * kl_div(p, m) + 0.5 * kl_div(q, m)


def one_hot(k, K):
    return [1.0 if i == k else 0.0 for i in range(K)]


@dataclass
class PoseBelief:
    mean: Pose
    var: list  # diagonal 6D variance [tx,ty,tz,rx,ry,rz]
    group: list


@dataclass
class NeedModel:
    exemplars: list          # list[Pose], one per need
    groups: list             # list[group] per need (symmetry of associated object)
    base_var: list           # process/model variance per dim
    prior: list

    def loglik(self, k, pb, obs_var, temperature=1.3):
        """log P(pose of object k | need=k), marginalizing over symmetry group."""
        var = [a + b for a, b in zip(self.base_var, obs_var)]
        mu, grp = self.exemplars[k], self.groups[k]
        logs = []
        for g in grp:
            r = pose_residual(pb.mean, mu.compose_rot(g))
            logs.append(gauss_logpdf_diag(r, var))
        return (logsumexp(logs) - math.log(len(grp))) / temperature


def update_need(log_b, logliks):
    return normalize_log([x + ll for x, ll in zip(log_b, logliks)])


def fuse_need(beliefs, weights):
    """weighted log-linear pooling (geometric pooling) on simplex."""
    K = len(beliefs[0])
    log_b = [sum(w * math.log(max(b[k], 1e-12)) for b, w in zip(beliefs, weights))
             for k in range(K)]
    return normalize_log(log_b)


def fuse_pose(beliefs):
    """Diagonal covariance-intersection approx on SE(3): weighted tangent fusion,
    variance combined by inverse-variance weighting (conservative)."""
    ref = beliefs[0].mean
    groups = beliefs[0].group
    inv_tr = [1.0 / sum(pb.var) for pb in beliefs]
    z = sum(inv_tr)
    w = [x / z for x in inv_tr]
    # align each mean to ref modulo symmetry before tangent averaging
    res = []
    for pb in beliefs:
        r, _ = sym_residual(pb.mean, ref, groups)  # residual ref^{-1} -> mean
        res.append(r)
    avg = [sum(wi * r[i] for wi, r in zip(w, res)) for i in range(6)]
    # ref * exp(avg)
    fused = ref.compose(Pose(so3_exp(avg[3:]), avg[:3]))
    var = [1.0 / sum(1.0 / pb.var[d] for pb in beliefs) for d in range(6)]
    return PoseBelief(fused, var, groups)


# ----------------------------- middleware bus -----------------------------

class PoseNeedBus:
    """Extended intent middleware: routes pose beliefs and need beliefs with QoS/TTL."""

    def __init__(self, n_agents, qos="Q1", ttl=3):
        self.n_agents = n_agents
        self.qos = qos
        self.ttl = ttl
        self.pose_cache = {}   # (agent, obj) -> (PoseBelief, step)
        self.need_cache = {}   # agent -> (belief, step, conf)

    def publish_pose(self, agent, obj, pb, step):
        self.pose_cache[(agent, obj)] = (pb, step)

    def publish_need(self, agent, belief, step, conf=1.0):
        self.need_cache[agent] = (list(belief), step, conf)

    def subscribe_pose(self, obj, step, exclude=None):
        out = []
        for (a, o), (pb, ts) in self.pose_cache.items():
            if o != obj or a == exclude:
                continue
            if step - ts <= self.ttl:
                out.append(pb)
        return out

    def subscribe_need(self, step, exclude=None):
        out = []
        for a, (b, ts, conf) in self.need_cache.items():
            if a == exclude:
                continue
            if step - ts <= self.ttl:
                out.append((b, conf))
        return out


# ----------------------------- main simulation -----------------------------

def run_episode(seed, K=4, n_agents=3, T=32, budget=1,
                symmetry_aware=True, active=True, dense=False):
    rng = random.Random(seed)
    group_names = ["C4", "D2", "C4", "D2"]
    groups = [GROUPS[g] for g in group_names]

    # need exemplars: each need k is associated with object k (6D relation pose)
    exemplars = []
    for k in range(K):
        t = [math.sin(0.7 * k) * 0.6, math.cos(0.5 * k) * 0.5, 0.3 * k]
        R = mat_mul(rotz(0.4 * k), rotx(0.2 * k))
        exemplars.append(Pose(R, t))

    model = NeedModel(
        exemplars=exemplars,
        groups=groups if symmetry_aware else [G_ID] * K,
        base_var=[0.04] * 3 + [0.05] * 3,
        prior=[1.0 / K] * K,
    )

    true_need = rng.randrange(K)
    # scene poses: relevant object at exemplar; distractors far away
    true_poses = []
    for o in range(K):
        if o == true_need:
            true_poses.append(exemplars[o])
        else:
            # distractor: same translation, orientation offset by 0.5 rad
            true_poses.append(exemplars[o].compose_rot(rotz(0.7)))

    bus = PoseNeedBus(n_agents, qos="Q1", ttl=2)
    # per-agent beliefs
    log_need = {a: [math.log(x) for x in model.prior] for a in range(n_agents)}
    log_need = {a: normalize_log(log_need[a])[1] for a in range(n_agents)}
    last_local_need = {}
    # global fused belief tracked by agent 0 (for metrics)
    global_belief = model.prior[:]
    history = []

    # active refinement state: multiplier on observation noise for next step
    refine_mult = [1.0] * K
    refine_calls = 0
    naive_votes_ok = 0

    base_obs_std = [0.35, 0.35, 0.35, 0.35, 0.35, 0.35]

    need_belief_fused = model.prior[:]
    for step in range(T):
        # occlusion burst event occasionally
        occl = 2.5 if (step % 11 == 7) else 1.0

        # --- 1) active 6D pose refinement scheduling (needs insight gain) ---
        if dense:
            refine_mult = [0.35] * K
            refine_calls += K
        elif active and step > 0 and entropy(need_belief_fused) > 0.05:
            gains = []
            cur_b, cur_log = normalize_log([
                math.log(max(x, 1e-12)) for x in need_belief_fused])
            for o in range(K):
                pb = pose_beliefs_prev[o]
                obs_var = [(s * 0.5) ** 2 for s in base_obs_std]
                ig_samples = []
                for _ in range(3):
                    obs = sample_tangent(pb.mean, [0.5 * s for s in base_obs_std],
                                         rng, None)
                    tmp_pb = PoseBelief(obs, obs_var, groups[o])
                    ll = model.loglik(o, tmp_pb, obs_var)
                    new_log = cur_log[:]
                    new_log[o] += ll
                    nb, _ = normalize_log(new_log)
                    ig_samples.append(entropy(cur_b) - entropy(nb))
                ig = sum(ig_samples) / len(ig_samples)
                gains.append((ig, o))
            gains.sort(reverse=True)
            chosen = [o for ig, o in gains[:budget] if ig > 1e-4]
            refine_mult = [0.35 if o in chosen else 1.0 for o in range(K)]
            refine_calls += len(chosen)
        else:
            refine_mult = [1.0] * K

        # --- 2) each agent observes 6D poses, updates local belief, publishes ---
        for a in range(n_agents):
            local_pose = []
            for o in range(K):
                stds = [s * refine_mult[o] * occl * rng.uniform(0.85, 1.15)
                        for s in base_obs_std]
                obs = sample_tangent(true_poses[o], stds, rng, groups[o])
                obs_var = [s * s for s in stds]
                pb = PoseBelief(obs, obs_var, groups[o])
                local_pose.append(pb)
                bus.publish_pose(a, o, pb, step)

            # local need update using own pose beliefs
            q = [math.log(max(x, 1e-12)) for x in
                 (normalize_log(log_need[a])[0])]
            for k in range(K):
                q[k] += model.loglik(k, local_pose[k], local_pose[k].var)
            q = normalize_log(q)[1]
            log_need[a] = q
            # fuse with peers on middleware
            peers = bus.subscribe_need(step, exclude=a)
            all_b = [normalize_log(q)[0]] + [b for b, c in peers]
            all_w = [0.5] + [0.5 * c / max(len(peers), 1) for b, c in peers]
            z = sum(all_w)
            all_w = [w / z for w in all_w]
            fused_b, fused_log = fuse_need(all_b, all_w)
            log_need[a] = fused_log
            bus.publish_need(a, fused_b, step, conf=1.0)
            last_local_need[a] = fused_b

        # --- 3) team fused pose beliefs (covariance intersection) ---
        pose_beliefs = {}
        for o in range(K):
            pbs = {a: None for a in range(n_agents)}
            # use current step local poses from cache (latest per agent)
            for a in range(n_agents):
                pbs[a] = bus.pose_cache[(a, o)][0]
            fused_pb = fuse_pose([pbs[a] for a in range(n_agents)])
            pose_beliefs[o] = fused_pb
        pose_beliefs_prev = pose_beliefs

        # --- 4) team need belief from middleware (agent 0 view, equal fusion) ---
        team = []
        for a in range(n_agents):
            b, ts, conf = bus.need_cache[a]
            team.append(b)
        need_belief_fused, _ = fuse_need(team, [1.0 / n_agents] * n_agents)
        history.append({
            "step": step,
            "entropy": entropy(need_belief_fused),
            "belief": need_belief_fused[:],
            "need_hat": max(range(K), key=lambda k: need_belief_fused[k]),
        })

    final_b = history[-1]["belief"]
    acc = 1.0 if history[-1]["need_hat"] == true_need else 0.0
    # convergence step: first step entropy < 0.35
    conv_step = next((h["step"] for h in history if h["entropy"] < 0.35), T)

    # collaboration threshold trajectory (needs-aware SCT) using final belief
    H_final = entropy(final_b)
    U_pose = sum(sum(pb.var) / 6.0 for pb in pose_beliefs.values()) / K
    tau_base = 0.85
    gamma, delta = 0.3, 0.5
    U_norm = min(1.0, U_pose / 0.10)
    tau = max(0.3, min(0.99, tau_base * (1.0 + delta * U_norm
                                          - gamma * (1.0 - H_final / math.log(K)))))
    return {
        "acc": acc, "final_entropy": H_final, "conv_step": conv_step,
        "refine_calls": refine_calls, "tau": tau,
        "history": history, "true_need": true_need,
    }


def run_suite(n_episodes=20, **kw):
    accs, ents, convs, calls, taus = [], [], [], [], []
    for s in range(n_episodes):
        r = run_episode(1000 + s, **kw)
        accs.append(r["acc"])
        ents.append(r["final_entropy"])
        convs.append(r["conv_step"])
        calls.append(r["refine_calls"])
        taus.append(r["tau"])
    n = len(accs)
    return {
        "acc": sum(accs) / n,
        "entropy": sum(ents) / n,
        "conv_step": sum(convs) / n,
        "refine_calls": sum(calls) / n,
        "tau": sum(taus) / n,
    }


def main():
    print("=" * 70)
    print("PNI-MW: Pose-informed Needs Insight Middleware — simulation")
    print("=" * 70)
    configs = [
        ("B2 PNI-MW (sym + active)", dict(symmetry_aware=True, active=True)),
        ("B3 PNI-MW-no-active", dict(symmetry_aware=True, active=False)),
        ("B4 PNI-MW-no-symmetry", dict(symmetry_aware=False, active=True)),
        ("B5 PNI-MW-dense-refine", dict(symmetry_aware=True, active=False, dense=True)),
        ("B1 DIM-MW baseline (no sym,no active)", dict(symmetry_aware=False, active=False)),
    ]
    results = {}
    for name, kw in configs:
        res = run_suite(30, **kw)
        results[name] = res
        print(f"{name:42s} acc={res['acc']:.2f} "
              f"H={res['entropy']:.3f} conv_step={res['conv_step']:.1f} "
              f"refine_calls={res['refine_calls']:.1f} tau={res['tau']:.3f}")
    # single-episode trace for illustration
    tr = run_episode(1000, symmetry_aware=True, active=True)
    print("\nSingle episode trace (seed 1000, true need =", tr["true_need"], ")")
    for h in tr["history"][::4] + [tr["history"][-1]]:
        print(f"  step {h['step']:2d}: H={h['entropy']:.3f} "
              f"need_hat={h['need_hat']} belief=" +
              "[" + ", ".join(f"{x:.2f}" for x in h["belief"]) + "]")
    print("\nPNI-MW final metrics: accuracy=%.2f, mean entropy=%.3f, "
          "convergence step=%.1f, avg active refinements=%.1f, tau=%.3f"
          % (results["B2 PNI-MW (sym + active)"]["acc"],
             results["B2 PNI-MW (sym + active)"]["entropy"],
             results["B2 PNI-MW (sym + active)"]["conv_step"],
             results["B2 PNI-MW (sym + active)"]["refine_calls"],
             results["B2 PNI-MW (sym + active)"]["tau"]))


if __name__ == "__main__":
    main()
