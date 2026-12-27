"""E359 pilot: Lightweight Acquisition-Distillation Control (LADC) toy simulation.

Compares uniform random teacher-label collection with utility-based active
collection (uncertainty + thermal risk + diversity) under the same label
budget, then measures distillation error, safety-boundary coverage, raw safety
violations, LUT-projected safety, and int8 quantization overhead.

Synthetic teacher: 1-hidden-layer softmax policy over K=8 actions, masked so
that an action is allowed only if next normalized temperature <= 1.0.
State s in [0,1]^4; s[0] is normalized temperature.
"""
import json
import numpy as np

rng = np.random.default_rng(20261227)
D_IN, D_HID_T, K = 4, 12, 8
LOAD = np.linspace(0.0, 1.0, K)          # thermal load of each action; action 0 = hold
T_MAX = 1.0
D_TEMP = 0.15


def sample_states(n, rg):
    return rg.uniform(0.0, 1.0, (n, D_IN))


def teacher_probs(s, W1, b1, W2, b2):
    h = np.tanh(s @ W1 + b1)
    logits = h @ W2 + b2
    safe = (s[:, [0]] + D_TEMP * LOAD[None, :]) <= T_MAX
    safe[:, 0] = True
    logits = np.where(safe, logits, -1e9)
    logits -= logits.max(axis=1, keepdims=True)
    e = np.exp(logits)
    return e / e.sum(axis=1, keepdims=True), safe


def entropy(p):
    p = np.clip(p, 1e-12, 1.0)
    return -(p * np.log(p)).sum(axis=1)


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


class MLP:
    def __init__(self, d_in=D_IN, d_hid=16, k=K, seed=0):
        rg = np.random.default_rng(seed)
        self.W1 = rg.normal(0, 0.5, (d_in, d_hid))
        self.b1 = np.zeros(d_hid)
        self.W2 = rg.normal(0, 1 / np.sqrt(d_hid), (d_hid, k))
        self.b2 = np.zeros(k)

    def forward(self, x):
        self.h = np.tanh(x @ self.W1 + self.b1)
        self.logits = self.h @ self.W2 + self.b2
        return softmax(self.logits)

    def fit(self, x, target, steps=1200, lr=0.01, wd=1e-4, seed=0):
        m = [np.zeros_like(p) for p in (self.W1, self.b1, self.W2, self.b2)]
        v = [np.zeros_like(p) for p in (self.W1, self.b1, self.W2, self.b2)]
        b1, b2, eps = 0.9, 0.999, 1e-8
        n = len(x)
        for t in range(1, steps + 1):
            p = self.forward(x)
            dlogits = (p - target) / n
            dW2 = self.h.T @ dlogits + 2 * wd * self.W2
            db2 = dlogits.sum(0)
            dh = (dlogits @ self.W2.T) * (1 - self.h ** 2)
            dW1 = x.T @ dh + 2 * wd * self.W1
            db1 = dh.sum(0)
            for i, (param, g) in enumerate(zip(
                (self.W1, self.b1, self.W2, self.b2),
                (dW1, db1, dW2, db2),
            )):
                m[i] = b1 * m[i] + (1 - b1) * g
                v[i] = b2 * v[i] + (1 - b2) * (g * g)
                mh = m[i] / (1 - b1 ** t)
                vh = v[i] / (1 - b2 ** t)
                param -= lr * mh / (np.sqrt(vh) + eps)
        return self

    def quantize_int8(self):
        q = MLP()
        for name in ("W1", "b1", "W2", "b2"):
            w = getattr(self, name)
            scale = max(np.abs(w).max(), 1e-9) / 127.0
            setattr(q, name, np.round(w / scale) * scale)
        q.h = None
        return q

    def n_params(self):
        return self.W1.size + self.b1.size + self.W2.size + self.b2.size

    def n_flops(self):
        return 2 * (D_IN * self.W1.shape[1] + self.W1.shape[1] + self.W1.shape[1] * K + K)


def kl(p, q, eps=1e-9):
    p = np.clip(p, eps, 1.0)
    q = np.clip(q, eps, 1.0)
    return float((p * np.log(p / q)).sum(axis=1).mean())


def tv(p, q):
    return float(0.5 * np.abs(p - q).sum(axis=1).mean())


def risk_score(s):
    return np.clip((s[:, 0] - 0.65) / 0.2, 0.0, 1.0)


def radial_basis_features(s):
    # cheap proxy features not used by the teacher
    return np.column_stack([s, np.sin(3 * s), s[:, 0] * s[:, 1]])


def active_select(pool, n_total, n_pilot, W1, b1, W2, b2, seed=0, n_uniform=0):
    rg = np.random.default_rng(seed)
    pilot_idx = rg.choice(len(pool), n_pilot, replace=False)
    selected = list(pilot_idx)
    selected_mask = np.zeros(len(pool), dtype=bool)
    selected_mask[pilot_idx] = True
    s_pilot = pool[pilot_idx]
    p_pilot, _ = teacher_probs(s_pilot, W1, b1, W2, b2)
    proxy = MLP(d_in=9, seed=seed + 1)
    proxy.fit(radial_basis_features(s_pilot), p_pilot, steps=300, lr=0.02, seed=seed + 1)
    unc_all = entropy(proxy.forward(radial_basis_features(pool))) / np.log(K)
    risk_all = risk_score(pool)
    # maintain min squared distance to selected set
    d_min = np.min(((pool[:, None, :] - pool[None, pilot_idx, :]) ** 2).sum(2), axis=1)
    sqrt_d = np.sqrt(D_IN)
    # optional uniform-random reserve for global coverage
    if n_uniform > 0:
        rem = np.flatnonzero(~selected_mask)
        uni = rg.choice(rem, n_uniform, replace=False)
        for j in uni:
            selected.append(int(j))
            selected_mask[j] = True
            d_new = ((pool - pool[j]) ** 2).sum(1)
            d_min = np.minimum(d_min, d_new)
    lam_u, lam_r, lam_d = 0.5, 0.3, 0.2
    for _ in range(n_total - len(selected)):
        div = np.clip(np.sqrt(d_min) / sqrt_d, 0.0, 1.0)
        util = lam_u * unc_all + lam_r * risk_all + lam_d * div
        util[selected_mask] = -1e9
        j = int(np.argmax(util))
        selected.append(j)
        selected_mask[j] = True
        d_new = ((pool - pool[j]) ** 2).sum(1)
        d_min = np.minimum(d_min, d_new)
    return np.array(selected, dtype=int), np.array(pilot_idx, dtype=int)


def coverage(samples, test, eps=0.18):
    d = np.sqrt(((test[:, None, :] - samples[None, :, :]) ** 2).sum(2))
    return float((d.min(axis=1) <= eps).mean())


def evaluate(student, test_s, P_test, safe_test):
    p_hat = student.forward(test_s)
    raw_act = p_hat.argmax(1)
    raw_unsafe = ~safe_test[np.arange(len(test_s)), raw_act]
    # conservative LUT over 50 bins of s[0]; mask safe for all states in bin
    bins = 50
    edges = np.linspace(0.0, 1.0, bins + 1)
    tbl = np.zeros((bins, K), dtype=bool)
    for b in range(bins):
        hi = edges[b + 1]
        tbl[b] = (hi + D_TEMP * LOAD) <= T_MAX
        tbl[b, 0] = True
    idx = np.clip(np.searchsorted(edges, test_s[:, 0], side="right") - 1, 0, bins - 1)
    mask = tbl[idx]
    p_proj = np.where(mask, p_hat, 0.0)
    p_proj = p_proj / np.clip(p_proj.sum(1, keepdims=True), 1e-12, None)
    proj_act = p_proj.argmax(1)
    proj_unsafe = ~safe_test[np.arange(len(test_s)), proj_act]
    teacher_act = P_test.argmax(1)
    hi = test_s[:, 0] >= 0.75
    return {
        "kl": kl(P_test, p_hat),
        "tv": tv(P_test, p_hat),
        "agree": float((raw_act == teacher_act).mean()),
        "raw_violation": float(raw_unsafe.mean()),
        "proj_violation": float(proj_unsafe.mean()),
        "proj_agree": float((proj_act == teacher_act).mean()),
        "override": float((proj_act != raw_act).mean()),
        "hi_kl": kl(P_test[hi], p_hat[hi]),
        "hi_raw_violation": float(raw_unsafe[hi].mean()),
    }


def main():
    W1 = rng.normal(0, 1.0, (D_IN, D_HID_T))
    b1 = rng.normal(0, 0.3, D_HID_T)
    W2 = rng.normal(0, 1 / np.sqrt(D_HID_T), (D_HID_T, K))
    b2 = rng.normal(0, 0.3, K)

    pool = sample_states(4000, rng)
    test = sample_states(4000, rng)
    P_test, safe_test = teacher_probs(test, W1, b1, W2, b2)

    N_TOTAL = 60
    ref_indices = np.random.default_rng(999).choice(len(pool), 2000, replace=False)
    ref_P, _ = teacher_probs(pool[ref_indices], W1, b1, W2, b2)
    ref_proxy = MLP(d_in=9, seed=7)
    ref_proxy.fit(radial_basis_features(pool[ref_indices]), ref_P, steps=600, lr=0.02, seed=7)
    true_unc = entropy(ref_proxy.forward(radial_basis_features(pool))) / np.log(K)

    results = {}
    for name in ("random", "active", "hybrid"):
        for N in (30, 60, 120):
            if name == "random":
                sel = np.random.default_rng(1234 + N).choice(len(pool), N, replace=False)
            elif name == "active":
                sel, _ = active_select(pool, N, 20, W1, b1, W2, b2, seed=42)
            else:
                sel, _ = active_select(pool, N, 20, W1, b1, W2, b2, seed=42,
                                       n_uniform=(N - 20) // 2)
            s_sel = pool[sel]
            P_sel, _ = teacher_probs(s_sel, W1, b1, W2, b2)
            student = MLP(seed=11).fit(s_sel, P_sel)
            ev = evaluate(student, test, P_test, safe_test)
            ev["n_labels"] = N
            ev["coverage"] = coverage(s_sel, test)
            hi = test[:, 0] >= 0.75
            ev["high_risk_coverage"] = coverage(s_sel, test[hi])
            ev["mean_teacher_unc_selected"] = float(true_unc[sel].mean())
            ev["params"] = student.n_params()
            ev["flops"] = student.n_flops()
            ev["mem_float32_kb"] = student.n_params() * 4 / 1024
            q = student.quantize_int8()
            eq = evaluate(q, test, P_test, safe_test)
            ev["int8_kl"] = eq["kl"]
            ev["int8_agree"] = eq["agree"]
            ev["int8_raw_violation"] = eq["raw_violation"]
            ev["int8_mem_kb"] = student.n_params() * 1 / 1024
            results[f"{name}_N{N}"] = ev

    # width ablation: compact student (d_hid=8, 120 params) vs d_hid=16 (216 params)
    width_ablation = {}
    for name, sel_fn in (
        ("random", lambda N: np.random.default_rng(1234 + N).choice(len(pool), N, replace=False)),
        ("hybrid", lambda N: active_select(pool, N, 20, W1, b1, W2, b2, seed=42, n_uniform=(N - 20) // 2)[0]),
    ):
        sel = sel_fn(120)
        s_sel = pool[sel]
        P_sel, _ = teacher_probs(s_sel, W1, b1, W2, b2)
        for d_hid in (8, 16):
            st = MLP(d_hid=d_hid, seed=11).fit(s_sel, P_sel)
            ev = evaluate(st, test, P_test, safe_test)
            q = st.quantize_int8()
            eq = evaluate(q, test, P_test, safe_test)
            width_ablation[f"{name}_N120_h{d_hid}"] = {
                "params": st.n_params(),
                "flops": st.n_flops(),
                "kl": ev["kl"],
                "hi_kl": ev["hi_kl"],
                "raw_violation": ev["raw_violation"],
                "proj_violation": ev["proj_violation"],
                "int8_kl": eq["kl"],
                "int8_mem_kb": st.n_params() * 1 / 1024,
                "float32_mem_kb": st.n_params() * 4 / 1024,
            }
    results["width_ablation"] = width_ablation

    results["meta"] = {
        "teacher_seed": 20261227,
        "N_TOTAL": N_TOTAL,
        "test_states": len(test),
        "teacher_params": W1.size + b1.size + W2.size + b2.size,
        "teacher_flops": 2 * (D_IN * D_HID_T + D_HID_T + D_HID_T * K + K),
        "lut_bins": 50,
        "lut_ops": K,
    }
    print(json.dumps(results, indent=2, ensure_ascii=False))
    with open("/home/runner/work/xuen/xuen/workspace/exp/e359_ladc_sim_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
