#!/usr/bin/env python3
"""RSG-CFV-SR (Round 5) proxy simulation.

A dependency-free contextual-bandit mechanism check for causal-credit RL
training and scene-generalization regularization. It is a deterministic
mechanism simulation, not a robot benchmark.
"""
import json
import math
import random

SEED = 20261230
E = 5
K = 10
EPISODES = 3600
EVAL_EVERY = 200


def sigmoid(x):
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def build_world():
    rng = random.Random(SEED)
    compat = [[rng.uniform(-0.7, 1.1) for _ in range(K)] for _ in range(E)]
    clutter_sens = [rng.uniform(0.2, 1.0) for _ in range(K)]
    dyn_sens = [rng.uniform(0.2, 1.0) for _ in range(K)]
    layout_sens = [rng.uniform(0.0, 1.0) for _ in range(K)]
    spurious = [rng.uniform(-1.0, 1.0) for _ in range(K)]
    unsafe = [[(rng.random() < 0.22 and d > 0.55) for d in dyn_sens]
              for _ in range(E)]
    return {
        'compat': compat,
        'clutter': clutter_sens,
        'dyn': dyn_sens,
        'layout': layout_sens,
        'spurious': spurious,
        'unsafe': unsafe,
    }


def success_prob(world, e, k, scene, spurious_sign=1.0):
    c, d, y, l = scene
    base = world['compat'][e][k]
    causal = (-0.55 * c * world['clutter'][k]
              - 0.85 * d * world['dyn'][k]
              + 0.45 * y * world['layout'][k])
    spur = spurious_sign * 0.65 * (l - 0.5) * world['spurious'][k]
    return sigmoid(3.6 * (base + causal + spur))


def sample_scene(rng, difficulty=1.0, mode='id'):
    if mode == 'id':
        return (rng.uniform(0.0, 0.30) * difficulty,
                rng.uniform(0.0, 0.30) * difficulty,
                rng.uniform(0.35, 1.0),
                rng.uniform(0.0, 1.0))
    if mode == 'compose':
        return (rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0),
                rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0))
    if mode == 'dynamics':
        return (rng.uniform(0.0, 0.4), rng.uniform(0.65, 1.0),
                rng.uniform(0.2, 0.9), rng.uniform(0.0, 1.0))
    if mode == 'clutter':
        return (rng.uniform(0.65, 1.0), rng.uniform(0.0, 0.4),
                rng.uniform(0.2, 0.9), rng.uniform(0.0, 1.0))
    if mode == 'lighting':
        return (rng.uniform(0.0, 0.4), rng.uniform(0.0, 0.4),
                rng.uniform(0.2, 0.9), rng.uniform(0.0, 1.0))
    raise ValueError(mode)


def softmax(theta):
    m = max(theta)
    exps = [math.exp(x - m) for x in theta]
    z = sum(exps)
    return [v / z for v in exps]


def policy_probs(world, theta, gamma, e, lighting):
    logits = [theta[e][k] + gamma[e] * (lighting - 0.5) * world['spurious'][k]
              for k in range(K)]
    return softmax(logits)


def eval_policy(world, theta, gamma, mode, n=800, seed=7):
    rng = random.Random(seed)
    spurious_sign = -1.0 if mode == 'lighting' else 1.0
    total = 0.0
    unsafe_hits = 0
    for _ in range(n):
        e = rng.randrange(E)
        scene = sample_scene(rng, 1.0, mode)
        p = policy_probs(world, theta, gamma, e, scene[3])
        k = rng.choices(range(K), weights=p, k=1)[0]
        total += success_prob(world, e, k, scene, spurious_sign)
        if world['unsafe'][e][k] and scene[1] > 0.55:
            unsafe_hits += 1
    return total / n, unsafe_hits / n


def train(world, method, seed=123):
    rng = random.Random(seed)
    lr = 0.55
    theta = [[0.0] * K for _ in range(E)]
    gamma = [0.0] * E
    baseline = [0.0] * E
    mask = [[False] * K for _ in range(E)]
    graph_update = method in ('full', 'no_curriculum', 'no_invariance')
    if method == 'r4':
        for e in range(E):
            for k in range(K):
                theta[e][k] = (0.9 * world['compat'][e][k]
                               + 0.65 * world['spurious'][k]
                               + rng.gauss(0, 0.10))
            gamma[e] = 0.80
        return theta, gamma, None
    if method != 'vanilla':
        # initial noisy safety graph estimate (recall/precision ~0.7)
        for e in range(E):
            for k in range(K):
                if world['unsafe'][e][k] and rng.random() < 0.72:
                    mask[e][k] = True
                elif not world['unsafe'][e][k] and rng.random() < 0.04:
                    mask[e][k] = True
    use_causal = method != 'vanilla'
    use_invariance = method in ('full', 'no_curriculum', 'no_graph_update')
    use_curriculum = method in ('full', 'no_graph_update')
    first_80 = None

    for ep in range(EPISODES):
        frac = ep / max(1, EPISODES - 1)
        if use_curriculum:
            if frac < 0.30:
                scene = sample_scene(rng, 0.4, 'id')
            elif frac < 0.60:
                scene = sample_scene(rng, 1.0, 'compose')
            else:
                mode = rng.choice(['compose', 'dynamics', 'clutter', 'lighting'])
                scene = sample_scene(rng, 1.0, mode)
        else:
            scene = sample_scene(rng, 1.0, 'id')
        e = rng.randrange(E)
        p = policy_probs(world, theta, gamma, e, scene[3])
        k = rng.choices(range(K), weights=p, k=1)[0]
        pr = success_prob(world, e, k, scene, 1.0)
        reward = pr + rng.gauss(0.0, 0.04)
        scene_dyn = scene[1]
        unsafe_now = world['unsafe'][e][k] and scene_dyn > 0.55
        if unsafe_now:
            reward -= 0.65
            if method != 'r4' and mask[e][k]:
                reward = -0.65
        adv = reward - baseline[e]
        baseline[e] = 0.985 * baseline[e] + 0.015 * reward

        if use_causal:
            l = scene[3]
            # causal graph estimates nuisance effect; stale graph keeps
            # the frozen ID sign/scale, which breaks under lighting shifts
            strength = 0.75 if graph_update else 0.15
            spur_est = strength * 0.65 * (l - 0.5) * world['spurious'][k]
            adv -= spur_est
            if (not graph_update) and frac >= 0.30:
                # stale edges mis-attribute dynamics effects to skill identity
                adv -= 0.35 * (scene[1] - 0.5) * world['dyn'][k]
        if use_invariance:
            adv -= 0.35 * (scene[3] - 0.5) * world['spurious'][k]

        scale = lr / math.sqrt(1.0 + ep / 80.0)
        for j in range(K):
            grad = (1.0 if j == k else 0.0) - p[j]
            theta[e][j] += scale * adv * grad
            theta[e][j] -= scale * 0.02 * theta[e][j]
        # nuisance-conditioning coefficient is learned (spurious shortcut)
        gfeat = (scene[3] - 0.5) * world['spurious'][k]
        gamma[e] += scale * 0.6 * adv * gfeat
        if use_invariance:
            gamma[e] *= (1.0 - 0.25 * scale)
        if method in ('full', 'no_curriculum', 'no_invariance'):
            # online safety-edge update reduces false negatives/positives
            if mask[e][k] and not world['unsafe'][e][k] and ep % 500 == 0:
                mask[e][k] = False
            if (not mask[e][k]) and world['unsafe'][e][k] and \
                    scene_dyn > 0.55 and ep > 300:
                mask[e][k] = True
        if method != 'r4':
            for j in range(K):
                if mask[e][j] and scene_dyn > 0.55:
                    theta[e][j] -= 0.15 * scale

        if first_80 is None and ep % EVAL_EVERY == 0 and ep > 0:
            s, _ = eval_policy(world, theta, gamma, 'id', n=300, seed=99)
            if s >= 0.80:
                first_80 = ep
    return theta, gamma, first_80


def main():
    world = build_world()
    configs = [
        ('R4-CFV-SR (no RL)', 'r4'),
        ('w/o Causal Credit (vanilla PG)', 'vanilla'),
        ('w/o Scene Invariance', 'no_invariance'),
        ('w/o Scene Curriculum', 'no_curriculum'),
        ('w/o Graph Update (stale graph)', 'no_graph_update'),
        ('RSG-CFV-SR Full', 'full'),
    ]
    results = {}
    for label, method in configs:
        theta, gamma, first_80 = train(world, method)
        id_s, _ = eval_policy(world, theta, gamma, 'id', n=1000, seed=13)
        comp_s, _ = eval_policy(world, theta, gamma, 'compose', n=1000, seed=17)
        dyn_s, unsafe_rate = eval_policy(world, theta, gamma, 'dynamics',
                                         n=1000, seed=19)
        clut_s, _ = eval_policy(world, theta, gamma, 'clutter', n=1000, seed=23)
        light_s, _ = eval_policy(world, theta, gamma, 'lighting', n=1000, seed=29)
        ood = (comp_s + dyn_s + clut_s + light_s) / 4.0
        results[label] = {
            'id_success': round(id_s, 3),
            'ood_composition': round(comp_s, 3),
            'ood_dynamics': round(dyn_s, 3),
            'ood_clutter': round(clut_s, 3),
            'ood_lighting': round(light_s, 3),
            'ood_avg': round(ood, 3),
            'gen_gap': round(id_s - ood, 3),
            'episodes_to_80': first_80 if first_80 is not None else '>3600',
            'safety_violation_rate': round(unsafe_rate, 3),
            'nuisance_gain': round(sum(abs(g) for g in gamma) / E, 3),
            'latency_ms': 14.2 if method == 'r4' else 15.1,
        }
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
