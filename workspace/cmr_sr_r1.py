import numpy as np
import time

RNG = np.random.default_rng(20261230)

# ======================================================================
# 1. Structured body/task latent space -> smooth feature maps
# ======================================================================
N_B_ID, N_B_NEAR, N_B_FAR = 8, 2, 2
N_T_ID, N_T_NEAR, N_T_FAR = 8, 2, 2
N_B = N_B_ID + N_B_NEAR + N_B_FAR
N_T = N_T_ID + N_T_NEAR + N_T_FAR
N_SKILL = 10
D_B, D_T = 8, 6

z_b_seen = RNG.normal(scale=0.55, size=(N_B_ID, 3))
# near-OOD: mild extrapolation / shifted morphology along seen directions
z_b_near = z_b_seen[[0, 4]] * 1.45 + np.array([[0.35, 0.15, 0.0], [-0.2, 0.3, 0.25]])
z_b_near += RNG.normal(scale=0.06, size=z_b_near.shape)
# far-OOD: far outside the seen support
z_b_far = np.array([[2.4, 0.7, -0.6], [-0.8, 2.5, 0.9]]) + RNG.normal(scale=0.1, size=(2, 3))
z_b = np.vstack([z_b_seen, z_b_near, z_b_far])

z_t_seen = RNG.normal(scale=0.55, size=(N_T_ID, 2))
z_t_near = z_t_seen[[1, 5]] * 1.45 + np.array([[0.25, -0.15], [-0.2, 0.3]])
z_t_near += RNG.normal(scale=0.06, size=z_t_near.shape)
z_t_far = np.array([[2.3, 0.8], [-0.7, 2.4]]) + RNG.normal(scale=0.1, size=(2, 2))
z_t = np.vstack([z_t_seen, z_t_near, z_t_far])

R_b = RNG.normal(scale=1.2, size=(3, 5)); c_b = RNG.normal(scale=0.4, size=5)
R_t = RNG.normal(scale=1.2, size=(2, 4)); c_t = RNG.normal(scale=0.4, size=4)
b_feat = np.hstack([z_b, np.tanh(z_b @ R_b + c_b)])   # [N_B, 8]
t_feat = np.hstack([z_t, np.tanh(z_t @ R_t + c_t)])   # [N_T, 6]
mu_b, sd_b = b_feat[:N_B_ID].mean(0), b_feat[:N_B_ID].std(0) + 1e-6
mu_t, sd_t = t_feat[:N_T_ID].mean(0), t_feat[:N_T_ID].std(0) + 1e-6
b_n = (b_feat - mu_b) / sd_b
t_n = (t_feat - mu_t) / sd_t

# ======================================================================
# 2. Causal compatibility graph (capabilities -> skill requirements)
# ======================================================================
W_cap = RNG.normal(scale=1.0, size=(3, 4))
cap = 1.0 / (1.0 + np.exp(-(z_b @ W_cap + 0.3 * np.tanh(z_b[:, :1]))))
cap_n = cap / (np.linalg.norm(cap, axis=1, keepdims=True) + 1e-8)
req = RNG.uniform(0.15, 1.0, size=(N_SKILL, 4))
req_n = req / np.linalg.norm(req, axis=1, keepdims=True)
cos_cap = cap_n @ req_n.T
# Per-body top-3 compatible skills among skills 1..9; skill 0 is a universal safe skill
thr_b = np.sort(cos_cap[:, 1:], axis=1)[:, -3][:, None]
compat = 1.0 / (1.0 + np.exp(-16.0 * (cos_cap - thr_b)))
compat[:, 0] = 0.95

# ======================================================================
# 3. True body-task-skill success (additive + strong bilinear interaction)
# ======================================================================
W_b = RNG.normal(scale=0.55, size=(3, N_SKILL))
W_t = RNG.normal(scale=0.60, size=(2, N_SKILL))
M_int = RNG.normal(scale=1.2, size=(N_SKILL, 3, 2))
skill_bias = RNG.normal(scale=0.25, size=N_SKILL)
add = (z_b @ W_b)[:, None, :] + (z_t @ W_t)[None, :, :]
inter = np.einsum('bd,sde,te->bts', z_b, M_int, z_t)
u = add + inter + skill_bias
P_true = (1.0 / (1.0 + np.exp(-(3.0 + u)))) * compat[:, None, :]  # [B,T,S]

# ======================================================================
# 4. Episodic memory (noisy rollouts) + causal-graph compatibility model
# ======================================================================
all_seen_pairs = [(b, t) for b in range(N_B_ID) for t in range(N_T_ID)]
perm = RNG.permutation(len(all_seen_pairs))
mem_pairs = [all_seen_pairs[i] for i in perm[:32]]
cal_pairs = [all_seen_pairs[i] for i in perm[32:48]]
id_test_pairs = [all_seen_pairs[i] for i in perm[48:64]]
near_pairs = ([(b, t) for b in range(N_B_ID, N_B_ID + N_B_NEAR) for t in range(N_T_ID)]
              + [(b, t) for b in range(N_B_ID) for t in range(N_T_ID, N_T_ID + N_T_NEAR)])
far_pairs = [(b, t) for b in range(N_B_ID + N_B_NEAR, N_B)
             for t in range(N_T_ID + N_T_NEAR, N_T)]

N_ROLL = 40
mem_keys, mem_p = [], []
for (b, t) in mem_pairs:
    mem_keys.append(np.concatenate([b_n[b], t_n[t]]))
    mem_p.append(RNG.binomial(N_ROLL, P_true[b, t]) / N_ROLL)
mem_keys = np.stack(mem_keys); mem_p = np.stack(mem_p)
M = len(mem_keys)

# Causal graph P(compat | body) via logistic regression on seen bodies
Xg = np.hstack([b_n[:N_B_ID], np.ones((N_B_ID, 1))])
Yg = compat[:N_B_ID].copy()
Wg = np.zeros((Xg.shape[1], N_SKILL))
for _ in range(500):
    pred = 1.0 / (1.0 + np.exp(-(Xg @ Wg)))
    grad = Xg.T @ (pred - Yg) / (Xg.shape[0] * N_SKILL) + 1e-3 * Wg
    Wg -= 1.2 * grad
cap_graph = 1.0 / (1.0 + np.exp(-np.hstack([b_n, np.ones((N_B, 1))]) @ Wg))

# CFV-SR baseline: additive ridge fit on the same noisy episodes + graph mask
Xr, Yr = [], []
for i, (b, t) in enumerate(mem_pairs):
    Xr.append(np.concatenate([b_n[b], t_n[t], [1.0]]))
    Yr.append(mem_p[i])
Xr = np.stack(Xr); Yr = np.stack(Yr)
W_add = np.linalg.solve(Xr.T @ Xr + 0.35 * np.eye(Xr.shape[1]), Xr.T @ Yr)

def cfv_predict(b, t):
    x = np.concatenate([b_n[b], t_n[t], [1.0]])
    score = np.clip(x @ W_add, 0.0, 1.0)
    return score * cap_graph[b]

# ======================================================================
# 5. Causal memory retrieval + OOD score + gate
# ======================================================================
def retrieve(b, t, k=6, sigma=1.15):
    q = np.concatenate([b_n[b], t_n[t]])
    dist = np.linalg.norm(mem_keys - q, axis=1)
    idx = np.argsort(dist)[:k]
    w = np.exp(-(dist[idx] ** 2) / (2 * sigma ** 2))
    w = w / (w.sum() + 1e-8)
    pred = (w[:, None] * mem_p[idx]).sum(axis=0)
    return pred, float(dist[idx[0]])

seen_bodies = sorted({b for b, _ in mem_pairs})
seen_tasks = sorted({t for _, t in mem_pairs})
proto_b = np.stack([b_n[b] for b in seen_bodies])
proto_t = np.stack([t_n[t] for t in seen_tasks])

def ood_score(b, t):
    pred_mem, _ = retrieve(b, t)
    cfv = cfv_predict(b, t)
    cfv = cfv / (cfv.sum() + 1e-8)
    disagreement = float(np.mean(np.abs(pred_mem - cfv)))
    d_body = float(np.min(np.linalg.norm(proto_b - b_n[b], axis=1)))
    d_task = float(np.min(np.linalg.norm(proto_t - t_n[t], axis=1)))
    return 0.45 * d_body + 0.45 * d_task + 0.5 * disagreement

cal_scores = np.array([ood_score(b, t) for b, t in cal_pairs])
q90 = float(np.quantile(cal_scores, 0.90))
q95 = float(np.quantile(cal_scores, 0.95))

# Conservative safe fallback: task-agnostic lower-confidence compatibility
seen_compat = compat[:N_B_ID]
safe_skill_score = seen_compat.mean(0) - 1.0 * seen_compat.std(0)

def safe_fallback(b, t):
    prior = cfv_predict(b, t)
    prior = prior / (prior.sum() + 1e-8)
    # trust task prior only weakly; prefer skills proven safe across seen bodies
    return 0.15 * prior + 0.85 * safe_skill_score

def choose(method, b, t, gate_alpha=0.95):
    if method == 'cfv':
        return int(np.argmax(cfv_predict(b, t)))
    if method == 'random_mem':
        idx = RNG.integers(0, M, size=5)
        return int(np.argmax(mem_p[idx].mean(0) * cap_graph[b]))
    mem_pred, _ = retrieve(b, t)
    if method == 'no_causal':
        score = mem_pred
    elif method == 'no_gate':
        score = mem_pred * cap_graph[b]
    else:  # full
        s = ood_score(b, t)
        thr = q90 if gate_alpha == 0.90 else q95
        if s <= thr:
            score = mem_pred * cap_graph[b]
        else:
            score = safe_fallback(b, t)
    return int(np.argmax(score))

def evaluate(method, pairs, gate_alpha=0.95):
    succ, viol = [], []
    for b, t in pairs:
        a = choose(method, b, t, gate_alpha)
        succ.append(P_true[b, t, a])
        viol.append(1.0 if compat[b, a] < 0.35 else 0.0)
    return float(np.mean(succ)), float(np.mean(viol))

def auroc(scores_pos, scores_neg):
    s = np.concatenate([scores_pos, scores_neg])
    y = np.concatenate([np.ones(len(scores_pos)), np.zeros(len(scores_neg))])
    order = np.argsort(s)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    n1, n0 = y.sum(), len(y) - y.sum()
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))

id_scores = np.array([ood_score(b, t) for b, t in id_test_pairs])
near_scores = np.array([ood_score(b, t) for b, t in near_pairs])
far_scores = np.array([ood_score(b, t) for b, t in far_pairs])

methods = ['cfv', 'random_mem', 'no_causal', 'no_gate', 'full']
names = {
    'cfv': 'CFV-SR (additive causal)',
    'random_mem': 'Random memory',
    'no_causal': 'CMR w/o causal filter',
    'no_gate': 'CMR w/o OOD gate',
    'full': 'CMR-SR Full',
}
print('=== Success / safety by distribution (gate=q95) ===')
print(f"{'method':<28s} {'ID':>6s} {'near':>6s} {'far':>6s} {'avgOOD':>7s} {'farViol':>7s}")
for m in methods:
    id_s, id_v = evaluate(m, id_test_pairs)
    near_s, near_v = evaluate(m, near_pairs)
    far_s, far_v = evaluate(m, far_pairs)
    print(f"{names[m]:<28s} {id_s:6.3f} {near_s:6.3f} {far_s:6.3f} "
          f"{0.5*(near_s+far_s):7.3f} {far_v:7.3f}")

print('\n=== OOD detection ===')
print(f"AUROC ID-vs-near {auroc(near_scores, id_scores):.3f}  "
      f"ID-vs-far {auroc(far_scores, id_scores):.3f}  "
      f"ID-vs-allOOD {auroc(np.concatenate([near_scores, far_scores]), id_scores):.3f}")
print(f"conformal q90={q90:.3f} q95={q95:.3f}")
for name, thr in [('q90', q90), ('q95', q95)]:
    print(f"@{name}: ID_falseOOD={np.mean(id_scores>thr):.3f} "
          f"near_recall={np.mean(near_scores>thr):.3f} "
          f"far_recall={np.mean(far_scores>thr):.3f}")
print(f"mean score: ID={id_scores.mean():.3f} near={near_scores.mean():.3f} far={far_scores.mean():.3f}")

# Oracle upper bounds for context
oracle_id = np.mean([P_true[b, t].max() for b, t in id_test_pairs])
oracle_far = np.mean([P_true[b, t].max() for b, t in far_pairs])
print(f"oracle (best compatible skill): ID={oracle_id:.3f} far={oracle_far:.3f}")

# Latency microbenchmark
reps = 2000
t0 = time.perf_counter()
for _ in range(reps):
    retrieve(id_test_pairs[0][0], id_test_pairs[0][1])
lat_ms = (time.perf_counter() - t0) / reps * 1000.0
print(f"retrieval overhead (M={M}, d={b_n.shape[1]+t_n.shape[1]}, top-k=6): {lat_ms:.3f} ms/query")
