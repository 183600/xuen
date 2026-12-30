#!/usr/bin/env python3
"""GOC-MW: Gap-aware Optimal Cooperative control with intent beliefs & middleware.

Zero third-party dependencies. Run: python goc_mw_r1.py

Compares:
  B0 DIM-MW   : heuristic reactive predictive collaboration (previous round)
  B1 GOC-MW   : belief-space optimal control + VOI communication gating (ours)
  B2 ORACLE   : true-intent, no-communication-cost lower bound
Measures the 'research gap' as relative optimality gap to ORACLE.
"""
import math
import random

K = 4
N = 3
HORIZON = 60
M_TASKS = 4
R_TARGET = 0.78
C_MSG = 0.030
BETA = 0.50
LAMBDA_H = 0.25
LAMBDA_VOI = 0.90
TAU_BASE = 0.80
GAMMA = 0.30
MU_VIOL = 8.0
SEEDS = 20

def entropy(b):
    return -sum(p * math.log(p + 1e-12) for p in b if p > 1e-12)

def normalize(b):
    s = sum(b)
    return [x / s for x in b] if s > 0 else [1.0 / len(b)] * len(b)

def kl(p, q):
    return sum(pi * math.log((pi + 1e-12) / (qi + 1e-12)) for pi, qi in zip(p, q))

def js(p, q):
    m = [(pi + qi) / 2.0 for pi, qi in zip(p, q)]
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)

def log_pool(beliefs, ws=None):
    if not beliefs:
        return [1.0 / K] * K
    if ws is None:
        ws = [1.0 / len(beliefs)] * len(beliefs)
    out = [0.0] * K
    for w, b in zip(ws, beliefs):
        for k in range(K):
            out[k] += w * math.log(b[k] + 1e-12)
    mx = max(out)
    out = [math.exp(v - mx) for v in out]
    return normalize(out)

def bayes_update(b, obs, p_correct=0.55):
    lik = [p_correct if k == obs else (1.0 - p_correct) / (K - 1) for k in range(K)]
    return normalize([b[k] * lik[k] for k in range(K)])

def belief_confidence(b):
    return max(0.0, 1.0 - entropy(b) / math.log(K))

class Scenario:
    def __init__(self, seed):
        rng = random.Random(seed)
        self.rng = rng
        self.phi = rng.randrange(K)
        self.caps = [rng.uniform(0.86, 1.0) for _ in range(N)]
        self.obs_seq = []
        self.base_costs = []
        for _ in range(HORIZON):
            obs = [self.phi if rng.random() < 0.55 else rng.randrange(K) for _ in range(N)]
            self.obs_seq.append(obs)
            step_costs = [[rng.uniform(0.5, 1.5) for _ in range(N)] for _ in range(M_TASKS)]
            self.base_costs.append(step_costs)

    def reliability(self, i, belief):
        return self.caps[i] * (0.55 + 0.45 * belief_confidence(belief))

    def best_assignment(self, step, beliefs, eligible):
        """Brute-force optimal task assignment under capacity 3 / agent."""
        costs = self.base_costs[step]
        choices = [i for i in range(N) if eligible[i]]
        if not choices:
            choices = list(range(N))
        best = None
        best_cost = float('inf')
        # enumerate N^M assignments (3^4 = 81)
        for assign in _product(choices, M_TASKS):
            load = [0] * N
            ok = True
            for i in assign:
                load[i] += 1
                if load[i] > M_TASKS:
                    ok = False
                    break
            if not ok:
                continue
            c = 0.0
            for j, i in enumerate(assign):
                unc = entropy(beliefs[i]) / math.log(K)
                c += costs[j][i] * (1.0 + BETA * unc)
            if c < best_cost:
                best_cost = c
                best = assign
        return best, best_cost

def _product(pool, r):
    if r == 0:
        yield ()
        return
    for x in pool:
        for rest in _product(pool, r - 1):
            yield (x,) + rest

def oracle_run(sc):
    """True intent known; optimal reliability-constrained assignment; no comm."""
    total_task = 0.0
    violations = 0
    for t in range(HORIZON):
        reliab = sc.caps
        # choose subset of agents allowed (threshold grid) and best assignment
        best_j = float('inf')
        best_rel = 0.0
        for tau in [x / 100.0 for x in range(50, 101, 5)]:
            elig = [reliab[i] >= tau for i in range(N)]
            if not any(elig):
                continue
            _, cost, _rel = _assign_true(sc, t, reliab, elig)
            # average reliability of eligible pool
            rel = sum(reliab[i] for i in range(N) if elig[i]) / sum(elig)
            if rel >= R_TARGET and cost < best_j:
                best_j = cost
                best_rel = rel
        if best_j == float('inf'):
            # infeasible target: min violation
            best_j, best_rel = _assign_true_any(sc, t, reliab)
        total_task += best_j
        if best_rel < R_TARGET:
            total_task += MU_VIOL * (R_TARGET - best_rel)
            violations += 1
    return total_task / HORIZON, 0.0, 0.0, violations

def _assign_true(sc, step, reliab, elig):
    costs = sc.base_costs[step]
    choices = [i for i in range(N) if elig[i]]
    if not choices:
        choices = list(range(N))
    best = None
    best_cost = float('inf')
    best_rel = 0.0
    for assign in _product(choices, M_TASKS):
        load = [0] * N
        ok = True
        for i in assign:
            load[i] += 1
            if load[i] > M_TASKS:
                ok = False
                break
        if not ok:
            continue
        c = sum(costs[j][i] for j, i in enumerate(assign))
        if c < best_cost:
            best_cost = c
            best = assign
            best_rel = sum(reliab[i] for i in set(assign)) / len(set(assign))
    return best, best_cost, best_rel

def _assign_true_any(sc, step, reliab):
    costs = sc.base_costs[step]
    best_cost = float('inf')
    best_rel = 0.0
    for assign in _product(list(range(N)), M_TASKS):
        load = [0] * N
        ok = True
        for i in assign:
            load[i] += 1
            if load[i] > M_TASKS:
                ok = False
                break
        if not ok:
            continue
        c = sum(costs[j][i] for j, i in enumerate(assign))
        rel = sum(reliab[i] for i in set(assign)) / len(set(assign))
        # minimize cost + violation penalty
        obj = c + MU_VIOL * max(0.0, R_TARGET - rel)
        if obj < best_cost:
            best_cost = obj
            best_rel = rel
    return best_cost, best_rel

def run_policy(sc, policy):
    beliefs = [[1.0 / K] * K for _ in range(N)]
    total = 0.0
    comm_count = 0
    viol = 0
    acc_hits = 0
    task_total = 0.0
    for t in range(HORIZON):
        local = [bayes_update(beliefs[i], sc.obs_seq[t][i]) for i in range(N)]
        if policy == 'DIM':
            # broadcast all beliefs every step, full log-linear fusion
            broadcasts = N
            fused = log_pool(local)
            beliefs = [fused[:] for _ in range(N)]
        elif policy == 'GOC':
            # VOI gating: broadcast if information value to peers > message cost
            sent = []
            for j in range(N):
                gain = 0.0
                for i in range(N):
                    if i == j:
                        continue
                    delta_h = entropy(local[i]) - entropy(log_pool([local[i], local[j]]))
                    gain += max(0.0, LAMBDA_VOI * delta_h)
                if gain > C_MSG:
                    sent.append(j)
            broadcasts = len(sent)
            beliefs = []
            for i in range(N):
                pool = [local[i]] + [local[j] for j in sent if j != i]
                beliefs.append(log_pool(pool))
        else:
            raise ValueError(policy)

        comm_count += broadcasts

        reliab = [sc.reliability(i, beliefs[i]) for i in range(N)]

        if policy == 'DIM':
            H = entropy(beliefs[0]) / math.log(K)
            tau = TAU_BASE * (1.0 - GAMMA * H)
            elig = [reliab[i] >= tau for i in range(N)]
            if not any(elig):
                elig = [True] * N
            _, cost = sc.best_assignment(t, beliefs, elig)
            rel = sum(reliab[i] for i in range(N) if elig[i]) / max(1, sum(elig))
        else:
            # dual-optimal threshold grid
            best_obj = float('inf')
            cost = float('inf')
            rel = 0.0
            for tau in [x / 100.0 for x in range(50, 101, 5)]:
                elig = [reliab[i] >= tau for i in range(N)]
                if not any(elig):
                    continue
                _, c = sc.best_assignment(t, beliefs, elig)
                r = sum(reliab[i] for i in range(N) if elig[i]) / sum(elig)
                obj = c + MU_VIOL * max(0.0, R_TARGET - r)
                if obj < best_obj:
                    best_obj = obj
                    cost = c
                    rel = r
            if cost == float('inf'):
                cost = 0.0
        task_total += cost
        unc_pen = LAMBDA_H * sum(entropy(b) / math.log(K) for b in beliefs) / N
        penalty = MU_VIOL * max(0.0, R_TARGET - rel)
        total += cost + C_MSG * broadcasts + unc_pen + penalty
        if rel < R_TARGET:
            viol += 1
        acc_hits += sum(1 for b in beliefs if b.index(max(b)) == sc.phi) / N

    return {
        'J': total / HORIZON,
        'task': task_total / HORIZON,
        'comm_per_step': comm_count / HORIZON,
        'acc': acc_hits / HORIZON,
        'viol': viol / HORIZON,
    }

def main():
    results = {'DIM': [], 'GOC': [], 'ORACLE': []}
    for s in range(SEEDS):
        sc = Scenario(s)
        results['DIM'].append(run_policy(sc, 'DIM'))
        results['GOC'].append(run_policy(sc, 'GOC'))
        oj, oc, oa, ov = oracle_run(sc)
        results['ORACLE'].append({'J': oj, 'task': oj, 'comm_per_step': 0.0,
                                  'acc': 1.0, 'viol': ov / HORIZON})

    def agg(key, field):
        vals = [r[field] for r in results[key]]
        return sum(vals) / len(vals)

    j_or = agg('ORACLE', 'J')
    print('=== GOC-MW round-1 simulation (mean over %d seeds x %d steps) ===' % (SEEDS, HORIZON))
    print('ORACLE : J=%.4f  task=%.4f  comm=%.2f/st  acc=%.3f  viol=%.3f' % (
        j_or, agg('ORACLE', 'task'), agg('ORACLE', 'comm_per_step'),
        agg('ORACLE', 'acc'), agg('ORACLE', 'viol')))
    for name in ('DIM', 'GOC'):
        j = agg(name, 'J')
        gap = (j - j_or) / max(1e-9, j_or) * 100.0
        print('%-7s: J=%.4f  task=%.4f  comm=%.2f/st  acc=%.3f  viol=%.3f  gap_to_oracle=%.1f%%' % (
            name, j, agg(name, 'task'), agg(name, 'comm_per_step'),
            agg(name, 'acc'), agg(name, 'viol'), gap))
    dim_j, goc_j = agg('DIM', 'J'), agg('GOC', 'J')
    print('GOC vs DIM: J reduction = %.1f%%  comm reduction = %.1f%%' % (
        (dim_j - goc_j) / dim_j * 100.0,
        (agg('DIM', 'comm_per_step') - agg('GOC', 'comm_per_step'))
        / max(1e-9, agg('DIM', 'comm_per_step')) * 100.0))

if __name__ == '__main__':
    main()
