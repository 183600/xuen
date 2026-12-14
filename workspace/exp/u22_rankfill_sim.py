#!/usr/bin/env python3
"""U22 mechanism check: rank allocation for skill-LoRA deltas under a total-rank
budget. Separable bias-variance surrogate. Synthetic mechanism check, NOT benchmark
evidence.

Excess risk of rank r on skill k:
    E_k(r) = sum_{i>r} lambda_{k,i}          (truncation bias)
           + sigma2 * r*(d+1)/n_k            (LoRA estimation variance)
lambda_{k,i} = c_k / i^beta_k  (failure-gradient spectrum).
Greedy marginal allocation == water-filling under equal per-rank cost.
"""
import numpy as np, json

def build(seed=20261214, K=6, d=64, rmax=8):
    rng = np.random.default_rng(seed)
    betas = np.array([1.2, 1.4, 1.7, 1.9, 2.1, 2.3])[:K]
    cs = np.array([8e-3, 6e-3, 1.2e-2, 9e-3, 7e-3, 5e-3])[:K]
    # rare contact skills 0,1 get few demos; others plentiful
    n = np.array([150, 300, 1200, 2000, 3000, 5000])[:K].astype(float)
    lam = np.array([cs[k] / (np.arange(1, d + 1) ** betas[k]) for k in range(K)])
    return lam, n, d, rmax

def risk_table(lam, n, d, rmax, sigma2):
    K = lam.shape[0]
    E = np.zeros((K, rmax + 1))
    for k in range(K):
        for r in range(rmax + 1):
            tail = lam[k, r:].sum()
            var = sigma2 * r * (d + 1) / n[k]
            E[k, r] = tail + var
    return E

def greedy_alloc(E, budget, rmax):
    K = E.shape[0]
    r = np.zeros(K, int)
    for _ in range(budget):
        gains = np.array([(E[k, r[k]] - E[k, r[k] + 1]) if r[k] < rmax else -1e9
                          for k in range(K)])
        k = int(np.argmax(gains))
        if gains[k] <= 0:
            break
        r[k] += 1
    return r

def evaluate(E, r):
    per = E[np.arange(len(r)), r]
    return per, per.sum(), per.max()

def run(lam, n, d, rmax, sigma2, budget):
    E = risk_table(lam, n, d, rmax, sigma2)
    r_uniform = np.full(len(n), min(rmax, budget // len(n)), int)
    r_wf = greedy_alloc(E, budget, rmax)
    pu, su, mu = evaluate(E, r_uniform)
    pw, sw, mw = evaluate(E, r_wf)
    return E, r_uniform, r_wf, (pu, su, mu), (pw, sw, mw)

def main():
    lam, n, d, rmax = build()
    K = len(n); budget = 4 * K; sigma2 = 2e-4
    E, ru, rw, (pu, su, mu), (pw, sw, mw) = run(lam, n, d, rmax, sigma2, budget)
    # data-augmented rare skills (reversal-edit mining ~3x effective samples)
    n2 = n.copy(); n2[:2] *= 3.0
    E2, ru2, rw2, (pu2, su2, mu2), (pw2, sw2, mw2) = run(lam, n2, d, rmax, sigma2, budget)
    out = {
        'note': 'synthetic mechanism check, not benchmark evidence',
        'settings': {'K': K, 'd': d, 'rank_budget': budget, 'sigma2': sigma2,
                     'sample_counts': n.tolist()},
        'waterfill_vs_uniform': {
            'uniform': {'ranks': ru.tolist(), 'per_skill_risk': pu.round(6).tolist(),
                        'total': round(float(su), 6), 'max': round(float(mu), 6)},
            'waterfill': {'ranks': rw.tolist(), 'per_skill_risk': pw.round(6).tolist(),
                          'total': round(float(sw), 6), 'max': round(float(mw), 6)},
            'total_gain_pct': round(float(100 * (su - sw) / su), 2),
            'max_gain_pct': round(float(100 * (mu - mw) / mu), 2),
        },
        'rare_skill_data_augmentation': {
            'sample_counts': n2.tolist(),
            'uniform': {'ranks': ru2.tolist(), 'per_skill_risk': pu2.round(6).tolist(),
                        'total': round(float(su2), 6), 'max': round(float(mu2), 6)},
            'waterfill': {'ranks': rw2.tolist(), 'per_skill_risk': pw2.round(6).tolist(),
                          'total': round(float(sw2), 6), 'max': round(float(mw2), 6)},
            'waterfill_total_gain_pct_vs_noaug': round(float(100 * (sw - sw2) / sw), 2),
            'waterfill_max_gain_pct_vs_noaug': round(float(100 * (mw - mw2) / mw), 2),
        },
    }
    with open('exp/u22_rankfill_results.json', 'w') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))

if __name__ == '__main__':
    main()
