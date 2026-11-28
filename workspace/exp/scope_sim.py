#!/usr/bin/env python3
"""SCOPE round-1 synthetic mechanism check (correlated-retry version).

Given the official 32-task checkpoint weights and the public leaderboard's
per-task success rates, hold the *first-attempt* per-node success fixed and
ask: how much does decision planning (retry / diversify / stop / budget
allocation) buy over fixed retry rules when repeated attempts share a failure
mode?

Latent model per node: z ~ Bernoulli(alpha) ("the model can solve this node at
all"); if z=1 each attempt succeeds with prob q; if z=0 it never succeeds.
Thus first-attempt p = alpha*q, and retries decay as the posterior on z falls.
A "diversified" retry re-draws z from the prior at extra cost (new grasp /
approach / viewpoint), which is the decision-planning lever.

Declared generative toy. Not a benchmark result. Run: PYTHONPATH=../.pylibs python scope_sim.py
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [2,2,2,3,2,3,3,2,4,3,3,3,3,2,4,5,5,4,2,3,3,4,2,2,3,3,3,4,3,2,3,2]
WEIGHTS = {2:[50,50],3:[30,30,40],4:[25,25,25,25],5:[20,20,20,20,20]}
LB = json.load(open(os.path.join(HERE, 'unibot_leaderboard_20261102.json')))
S = np.array([np.mean([m['task_metrics'][j]['success_rate'] for m in LB['models']])
              for j in range(32)]) / 100.0
P0 = np.array([S[j] ** (1.0/STEPS[j]) for j in range(32)])
Q = 0.80                       # per-attempt success if solvable
QDIV = 0.60                    # conservative: a fresh approach is weaker
ALPHA = np.clip(P0 / Q, 1e-4, 0.999)
COST = 20.0
COST_DIV = 30.0
BUDGETS = [100, 200, 600]
N_EP = 4000
FMAX = 6


def post_alpha(a0, f):
    num = a0 * (1-Q)**f
    return num / (num + (1-a0))


def build_dp(K, a0, w, T, allow_div):
    nb = int(T // COST) + 1
    V = np.zeros((K+1, nb, FMAX+1))
    for vv in range(K+1):
        V[vv, :, :] = w[:vv].sum()
    V[K, :, :] = 100.0
    for bb in range(1, nb):
        for vv in range(K-1, -1, -1):
            for ff in range(FMAX+1):
                stop = w[:vv].sum()
                a = post_alpha(a0, ff)
                p = a * Q
                same = p * V[vv+1, bb-1, 0] + (1-p) * V[vv, bb-1, min(FMAX, ff+1)]
                best = max(stop, same)
                if allow_div and ff > 0:
                    cd = int(COST_DIV // COST)
                    if bb-1 >= 0:
                        pdiv = a0 * QDIV
                        div = pdiv * V[vv+1, max(0, bb-cd), 0] + (1-pdiv) * V[vv, max(0, bb-cd), 0]
                        best = max(best, div)
                V[vv, bb, ff] = best
    return V


def dp_action(V, v, b, f, K, a0, w, T, allow_div):
    bb = min(V.shape[1]-1, int(b // COST))
    stop = w[:v].sum()
    a = post_alpha(a0, f); p = a * Q
    same = p * V[v+1, max(0, bb-1), 0] + (1-p) * V[v, max(0, bb-1), min(FMAX, f+1)]
    best = max(stop, same); act = 'same' if same >= stop else 'stop'
    if allow_div and f > 0:
        cd = int(COST_DIV // COST)
        pdiv = a0 * QDIV
        div = pdiv * V[v+1, max(0, bb-cd), 0] + (1-pdiv) * V[v, max(0, bb-cd), 0]
        if div > best + 1e-9:
            best, act = div, 'div'
    return act


def simulate(policy, T, V, n_ep=N_EP, seed=0):
    rng = np.random.default_rng(seed)
    succ = np.zeros(32); score = np.zeros(32); steps = np.zeros(32)
    for j in range(32):
        K = STEPS[j]; w = np.array(WEIGHTS[K], float); a0 = ALPHA[j]
        Vj = V[j]
        for _ in range(n_ep):
            v = 0; b = T; f = 0; s = 0.0; qcur = Q
            z = rng.random() < a0          # current latent solvability
            while True:
                if v >= K:
                    s = 100.0; break
                if b < COST:
                    s = w[:v].sum(); break
                if policy == 'no_retry':
                    act = 'same'
                elif policy == 'cap2':
                    act = 'same' if f < 2 else 'stop'
                elif policy == 'greedy':
                    act = 'same'
                elif policy == 'dp':
                    act = dp_action(Vj, v, b, f, K, a0, w, T, False)
                elif policy == 'dp_div':
                    act = dp_action(Vj, v, b, f, K, a0, w, T, True)
                else:
                    raise ValueError(policy)
                if act == 'stop':
                    s = w[:v].sum(); break
                if act == 'div':
                    b -= COST_DIV; z = rng.random() < a0; f = 0; qcur = QDIV
                else:
                    b -= COST
                if rng.random() < (qcur if z else 0.0):
                    v += 1; f = 0; z = rng.random() < a0; qcur = Q
                else:
                    f += 1
                    if policy == 'no_retry':
                        s = w[:v].sum(); break
            succ[j] += (s >= 100.0)
            score[j] += s
            steps[j] += (T - b)
    return {'success': float(succ.mean()/n_ep), 'score': float(score.mean()/n_ep),
            'steps': float(steps.mean()/n_ep)}


def main():
    out = {'meta': {'date': '2026-11-28', 'seed': 20261128, 'n_ep': N_EP,
                    'note': 'declared generative toy; not a benchmark result',
                    'q_if_solvable': Q, 'q_div_if_solvable': QDIV, 'cost': COST, 'cost_div': COST_DIV,
                    'budgets': BUDGETS}}
    for T in BUDGETS:
        Vs = []
        for j in range(32):
            K = STEPS[j]; w = np.array(WEIGHTS[K], float)
            Vs.append((build_dp(K, ALPHA[j], w, T, False),
                       build_dp(K, ALPHA[j], w, T, True)))
        rows = []
        for name, pol, div in [('no_retry','no_retry',False), ('cap2','cap2',False),
                               ('greedy','greedy',False), ('dp','dp',False),
                               ('dp_div','dp_div',True)]:
            V = [x[1 if div else 0] for x in Vs]
            r = simulate(pol, T, V, seed=20261128 + T)
            r['policy'] = name
            rows.append(r)
        out[str(T)] = rows
        print(f'\nT={T}')
        for r in rows:
            print(f"  {r['policy']:10s} succ={r['success']*100:5.2f}%  "
                  f"score={r['score']:5.2f}  steps={r['steps']:6.1f}")
    json.dump(out, open(os.path.join(HERE, 'scope_sim_results.json'), 'w'),
              indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
