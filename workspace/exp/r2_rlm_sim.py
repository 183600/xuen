"""Round R2 (reconfigurable mechanism x multilingual) synthetic mechanism check.

NOT robot benchmark evidence.  Two isolated toy checks:
  S1: utility of a gated reconfiguration operator (REGRASP/HANDOVER/PIVOT vs
      CONTINUE vs REPLAN) under noisy estimate of operator validity.
  S2: closed-set language canonicalization over 32 tasks x 5 paraphrases x
      en/zh prototypes, incl. wrong-instruction margin calibration and
      language-shift sweep.
Run: python3 exp/r2_rlm_sim.py
"""
import json, math, os
import numpy as np

rng = np.random.default_rng(20261223)

# ---------------- S1: reconfiguration operator gate ----------------
LAM_STEP = 0.02
HARM_PEN = 2.0

def s1_op(op, p_good, q_avail=0.90):
    # p_good: P(a valid reconfiguration operator exists and is applicable)
    if op == 'CONTINUE':
        return dict(s=0.12, h=0.02, steps=2.0)
    if op == 'REPLAN':
        return dict(s=0.86*q_avail + 0.08*(1-q_avail), h=0.01, steps=12.0)
    if op == 'RECONFIG':
        s = p_good*0.88 + (1-p_good)*0.06
        h = (1-p_good)*0.06 + 0.005
        return dict(s=s, h=h, steps=4.0)
    raise ValueError(op)

def s1_u(op, p_good):
    r = s1_op(op, p_good)
    return r['s'] - HARM_PEN*r['h'] - LAM_STEP*r['steps']

def s1_curve():
    ps = np.linspace(0.0, 1.0, 41)
    out = []
    for p in ps:
        us = {op: s1_u(op, float(p)) for op in ['CONTINUE','RECONFIG','REPLAN']}
        best = max(us, key=us.get)
        out.append(dict(p_good=round(float(p),3), best=best,
                        u_continue=round(us['CONTINUE'],4),
                        u_reconfig=round(us['RECONFIG'],4),
                        u_replan=round(us['REPLAN'],4)))
    # crossover RECONFIG vs REPLAN (affine in p)
    u0 = s1_u('RECONFIG',0.0) - s1_u('REPLAN',0.0)
    u1 = s1_u('RECONFIG',1.0) - s1_u('REPLAN',1.0)
    cross = float(np.clip(-u0/(u1-u0),0,1))
    return out, cross

def s1_mc(n=20000):
    # true p_good drawn from a broad population
    p = rng.beta(2.6, 1.5, size=n)
    rows = []
    for sigma in [0.05, 0.10, 0.20, 0.35]:
        p_hat = np.clip(p + rng.normal(0, sigma, size=n), 0, 1)
        choose = np.array([max(['CONTINUE','RECONFIG','REPLAN'],
                               key=lambda op: s1_u(op, float(ph))) for ph in p_hat])
        # oracle / fixed policies utility evaluated at true p
        u_oracle = np.array([max(s1_u(op, float(pi)) for op in ['CONTINUE','RECONFIG','REPLAN']) for pi in p])
        u_gate = np.array([s1_u(op, float(pi)) for op, pi in zip(choose, p)])
        u_fixed = {op: np.array([s1_u(op, float(pi)) for pi in p])
                   for op in ['CONTINUE','RECONFIG','REPLAN']}
        rows.append({'sigma': sigma,
                     'gate_mean_utility': round(float(u_gate.mean()),4),
                     'oracle_mean_utility': round(float(u_oracle.mean()),4),
                     'regret': round(float((u_oracle-u_gate).mean()),4),
                     'continue': round(float(u_fixed['CONTINUE'].mean()),4),
                     'reconfig': round(float(u_fixed['RECONFIG'].mean()),4),
                     'replan': round(float(u_fixed['REPLAN'].mean()),4),
                     'switch_rate': round(float((choose=='RECONFIG').mean()),3)})
    return rows

# ---------------- S2: language canonicalization ----------------
TASKS = 32
DIM = 48
N_VAR = 5

def make_embeddings(latdim=3, paraphrase_spread=0.90, seed=7):
    r = np.random.default_rng(seed)
    lat = r.normal(size=(TASKS, latdim))
    lat /= np.linalg.norm(lat, axis=1, keepdims=True)
    W = r.normal(size=(latdim, DIM))
    W /= np.linalg.norm(W, axis=0, keepdims=True)
    base = lat @ W
    base /= np.linalg.norm(base, axis=1, keepdims=True)
    para = np.zeros((N_VAR, TASKS, DIM))
    for t in range(TASKS):
        for v in range(N_VAR):
            e = base[t] + paraphrase_spread*0.5*r.normal(size=DIM)/math.sqrt(DIM)
            para[v, t] = e/np.linalg.norm(e)
    return base, para, r

def s2_eval():
    base, para, r = make_embeddings()
    n_ep = 4000
    task_ids = r.integers(0, TASKS, n_ep)
    variants = r.integers(0, N_VAR, n_ep)
    noise = 0.70
    shifts = [0.0, 0.25, 0.50, 0.75, 1.0]
    rows = []
    for sh in shifts:
        # Chinese / cross-lingual observations: task-specific offset of magnitude sh
        zh = base + sh*0.5*r.normal(size=(TASKS, DIM))/math.sqrt(DIM)
        zh /= np.linalg.norm(zh, axis=1, keepdims=True)
        use_zh = r.random(n_ep) < 0.5
        obs = np.zeros((n_ep, DIM))
        for i in range(n_ep):
            t = task_ids[i]
            if use_zh[i]:
                obs[i] = zh[t]
            else:
                obs[i] = para[variants[i], t]
        obs = obs + noise*r.normal(size=(n_ep, DIM))/math.sqrt(DIM)
        obs /= np.linalg.norm(obs, axis=1, keepdims=True)

        def classify(protos):
            if protos.ndim == 2:
                scores = obs @ protos.T
            else:
                scores = np.einsum('nd,vtd->nvt', obs, protos).max(axis=1)
            order = np.argsort(-scores, axis=1)
            pred = order[:, 0]
            margin = scores[np.arange(n_ep), order[:, 0]] - scores[np.arange(n_ep), order[:, 1]]
            return pred, margin, scores

        pred_raw, margin_raw, _ = classify(base)
        pred_en, margin_en, _ = classify(para)
        pred_both, margin_both, scores_both = classify(
            np.concatenate([para, zh[None, :, :]], axis=0))
        acc_raw = float((pred_raw == task_ids).mean())
        acc_en = float((pred_en == task_ids).mean())
        acc_both = float((pred_both == task_ids).mean())
        # wrong-instruction control: pairwise separation of correct vs wrong task score
        wrong = (task_ids + r.integers(1, TASKS, n_ep)) % TASKS
        sep = float((scores_both[np.arange(n_ep), task_ids] >
                     scores_both[np.arange(n_ep), wrong]).mean())
        thr = np.quantile(margin_both, 0.5)
        acc_set = margin_both >= thr
        cond_err = float((pred_both[acc_set] != task_ids[acc_set]).mean())
        rows.append({'cross_lingual_shift': sh,
                     'raw_english_proto_acc': round(acc_raw, 4),
                     'paraphrase_proto_acc': round(acc_en, 4),
                     'bilingual_proto_acc': round(acc_both, 4),
                     'accept_rate_at_median_margin': round(float(acc_set.mean()), 3),
                     'conditional_error': round(cond_err, 5),
                     'wrong_task_pairwise_separation': round(sep, 4)})
    return rows

curve, cross = s1_curve()
out = {
    'seed': 20261223,
    'S1_reconfig_gate': {
        'config': {'lam_step': LAM_STEP, 'harm_pen': HARM_PEN,
                   'ops': {'CONTINUE': 's=0.12,h=0.02,steps=2',
                           'RECONFIG': 's=p_good*0.88+(1-p)*0.06,h=(1-p)*0.06+0.005,steps=4',
                           'REPLAN': 's=0.86*q+0.08*(1-q),h=0.01,steps=12, q=0.9'}},
        'crossover_reconfig_vs_replan_p_good': round(cross, 4),
        'curve': curve,
        'monte_carlo': s1_mc(),
    },
    'S2_language_canonicalization': {
        'config': {'tasks': TASKS, 'dim': DIM, 'variants': N_VAR,
                   'latent_dim': 3, 'paraphrase_spread': 0.90, 'obs_noise': 0.70},
        'rows': s2_eval(),
    },
    'note': 'synthetic mechanism check only; NOT UniBot benchmark evidence',
}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    'r2_rlm_results.json')
with open(path, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=2))
