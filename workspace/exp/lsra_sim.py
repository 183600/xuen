"""LSRA (GFA-FedDHAS 2.7) synthetic mechanism check.

Inspiration words this round: LoRA / 仿真训练 (simulation training).
Builds on 2.6 DDR (MPC teacher -> compact student, thermal safety projection).

Toy mechanism check (NOT benchmark evidence):
  - A frozen shared base student MLP is pretrained on a nominal fleet
    simulation distribution.
  - A hot deployment region lies slightly outside the simulation-randomization
    (DR) box.  We adapt the student either by full fine-tuning (2.6 style) or
    by LoRA low-rank adapters (~2.7) trained on DR simulation data.
  - Compare (i) LoRA rank sweep, (ii) DR + sim-to-real safety margin vs no
    margin, (iii) multi-region adapter retention vs sequential full FT,
    (iv) margin sweep Pareto (violation / projection interventions / cooling).

Run:  PYTHONPATH=/home/runner/work/xuen/xuen/workspace/.pylibs python3 exp/lsra_sim.py
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "lsra_results.json")

T_MAX = 30.0
A = 8
COOL = np.array([0.0, 0.8, 1.6, 2.4, 3.2, 4.0, 4.8, 5.6], dtype=np.float32)
TEACHER_TAU = 0.55
D_IN = 10
D_HID = 32
RNG = np.random.default_rng(20261227)


def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def sample_params(rng, box, n):
    g = rng.uniform(box["g"][0], box["g"][1], n)
    amb = rng.uniform(box["amb"][0], box["amb"][1], n)
    cp = rng.uniform(box["coupling"][0], box["coupling"][1], n)
    return g.astype(np.float32), amb.astype(np.float32), cp.astype(np.float32)


def generate_data(rng, box, n, t_limit=T_MAX, shared_params=False):
    if shared_params:
        g1, amb1, cp1 = sample_params(rng, box, 1)
        g = np.full(n, g1[0], dtype=np.float32)
        amb = np.full(n, amb1[0], dtype=np.float32)
        cp = np.full(n, cp1[0], dtype=np.float32)
    else:
        g, amb, cp = sample_params(rng, box, n)
    loads = rng.uniform(0.2, 1.4, (n, 4)).astype(np.float32)
    temps = (amb[:, None] + 1.5 * g[:, None] * loads
             + rng.normal(0.0, 0.35, (n, 4)).astype(np.float32))
    intent = rng.integers(0, 2, n).astype(np.float32)
    X = np.concatenate([temps, loads, amb[:, None], intent[:, None]], axis=1)

    mean_t = temps.mean(1)
    max_t = temps.max(1)
    min_t = temps.min(1)
    base = (mean_t + 0.4 * (max_t - mean_t) + 0.5 * g * loads.mean(1)
            + 0.2 * cp * (max_t - min_t) + 0.12 * (amb - 24.0))
    t_next = base[:, None] - COOL[None, :]
    t_set = np.where(intent < 0.5, 26.0, 20.5)
    energy = 0.4 * COOL
    j = (0.35 * energy[None, :]
         + 0.65 * np.abs(t_next - t_set[:, None])
         + 3.0 * np.maximum(0.0, t_next - t_limit) ** 2)
    teacher = softmax(-j / TEACHER_TAU, axis=1)
    return {"X": X.astype(np.float32), "Y": teacher.astype(np.float32),
            "t_next": t_next.astype(np.float32), "t_set": t_set.astype(np.float32),
            "intent": intent}


def init_mlp(rng, d_in=D_IN, d_hid=D_HID, d_out=A):
    p = {}
    p["W1"] = (rng.normal(0, math.sqrt(2.0 / d_in), (d_in, d_hid))).astype(np.float32)
    p["b1"] = np.zeros(d_hid, dtype=np.float32)
    p["W2"] = (rng.normal(0, math.sqrt(2.0 / d_hid), (d_hid, d_hid))).astype(np.float32)
    p["b2"] = np.zeros(d_hid, dtype=np.float32)
    p["W3"] = (rng.normal(0, math.sqrt(2.0 / d_hid), (d_hid, d_out))).astype(np.float32)
    p["b3"] = np.zeros(d_out, dtype=np.float32)
    return p


def forward(p, X):
    z1 = X @ p["W1"] + p["b1"]
    h1 = np.tanh(z1)
    z2 = h1 @ p["W2"] + p["b2"]
    h2 = np.tanh(z2)
    logits = h2 @ p["W3"] + p["b3"]
    return logits, (h1, h2)


def full_params(p):
    return np.concatenate([p[k].ravel() for k in ("W1", "b1", "W2", "b2", "W3", "b3")])


def adam_step(params, grads, state, lr, t):
    b1, b2, eps = 0.9, 0.999, 1e-8
    for k in params:
        g = grads.get(k)
        if g is None:
            continue
        m = state.setdefault(k + "_m", np.zeros_like(params[k]))
        v = state.setdefault(k + "_v", np.zeros_like(params[k]))
        m *= b1
        m += (1 - b1) * g
        v *= b2
        v += (1 - b2) * g * g
        mhat = m / (1 - b1 ** t)
        vhat = v / (1 - b2 ** t)
        params[k] -= lr * mhat / (np.sqrt(vhat) + eps)


def loss_and_grads(p, X, Y, t_next, t_limit, lam_th=1.0):
    n = X.shape[0]
    logits, (h1, h2) = forward(p, X)
    prob = softmax(logits, axis=1)
    ce = -np.sum(Y * np.log(np.clip(prob, 1e-9, 1.0))) / n
    risk = np.maximum(0.0, t_next - t_limit)
    e_risk = np.sum(prob * risk, axis=1)
    l_th = np.mean(e_risk ** 2)
    loss = ce + lam_th * l_th

    dlogits = (prob - Y) / n
    # d(lam_th * mean(e_risk^2))/d p_a = 2*lam/n * e_risk * risk_a
    g_risk = (2.0 * lam_th / n) * e_risk[:, None] * risk
    dlogits += prob * (g_risk - np.sum(prob * g_risk, axis=1, keepdims=True))

    grads = {}
    dz2 = dlogits @ p["W3"].T * (1.0 - h2 ** 2)
    grads["W3"] = h2.T @ dlogits
    grads["b3"] = dlogits.sum(0)
    dz1 = dz2 @ p["W2"].T * (1.0 - h1 ** 2)
    grads["W2"] = h1.T @ dz2
    grads["b2"] = dz2.sum(0)
    grads["W1"] = X.T @ dz1
    grads["b1"] = dz1.sum(0)
    return float(loss), grads


def train_full(p, data, epochs=260, lr=0.01, t_limit=T_MAX, lam_th=1.0):
    state = {}
    for t in range(1, epochs + 1):
        loss, grads = loss_and_grads(p, data["X"], data["Y"], data["t_next"],
                                     t_limit, lam_th)
        adam_step(p, grads, state, lr, t)
    return loss


def init_lora(p, r, rng):
    lora = {}
    # B starts at zero, A random => Delta W = 0 at init (standard LoRA).
    for name, w in (("1", p["W1"]), ("2", p["W2"]), ("3", p["W3"])):
        d_out, d_in = w.shape[1], w.shape[0]
        lora["B" + name] = np.zeros((d_out, r), dtype=np.float32)
        lora["A" + name] = rng.normal(0, 0.01, (r, d_in)).astype(np.float32)
    return lora


def lora_delta(lora, r):
    return {
        "1": lora["B1"] @ lora["A1"],
        "2": lora["B2"] @ lora["A2"],
        "3": lora["B3"] @ lora["A3"],
    }


def lora_forward(p, lora, X):
    d = lora_delta(lora, 0)
    z1 = X @ (p["W1"] + d["1"]) + p["b1"]
    h1 = np.tanh(z1)
    z2 = h1 @ (p["W2"] + d["2"]) + p["b2"]
    h2 = np.tanh(z2)
    logits = h2 @ (p["W3"] + d["3"]) + p["b3"]
    return logits, (h1, h2)


def lora_loss_and_grads(p, lora, X, Y, t_next, t_limit, lam_th=1.0):
    n = X.shape[0]
    d = lora_delta(lora, 0)
    W1 = p["W1"] + d["1"]
    W2 = p["W2"] + d["2"]
    W3 = p["W3"] + d["3"]
    z1 = X @ W1 + p["b1"]
    h1 = np.tanh(z1)
    z2 = h1 @ W2 + p["b2"]
    h2 = np.tanh(z2)
    logits = h2 @ W3 + p["b3"]
    prob = softmax(logits, axis=1)
    ce = -np.sum(Y * np.log(np.clip(prob, 1e-9, 1.0))) / n
    risk = np.maximum(0.0, t_next - t_limit)
    e_risk = np.sum(prob * risk, axis=1)
    l_th = np.mean(e_risk ** 2)
    loss = ce + lam_th * l_th

    dlogits = (prob - Y) / n
    g_risk = (2.0 * lam_th / n) * e_risk[:, None] * risk
    dlogits += prob * (g_risk - np.sum(prob * g_risk, axis=1, keepdims=True))

    grads = {}
    dz2 = dlogits @ W3.T * (1.0 - h2 ** 2)
    dW3 = h2.T @ dlogits
    dz1 = dz2 @ W2.T * (1.0 - h1 ** 2)
    dW2 = h1.T @ dz2
    dW1 = X.T @ dz1

    # dL/dB_l = dW_l @ A_l^T ; dL/dA_l = B_l^T @ dW_l
    for name, dW in (("1", dW1), ("2", dW2), ("3", dW3)):
        grads["B" + name] = dW @ lora["A" + name].T
        grads["A" + name] = lora["B" + name].T @ dW
    return float(loss), grads


def lora_param_count(r):
    return 3 * (r * D_IN + D_HID * r) + 2 * (r * D_HID + D_HID * r) + (r * D_HID + A * r)


def full_param_count(p):
    return int(sum(v.size for v in p.values()))


def train_lora(p0, r, data, rng, epochs=260, lr=0.02, t_limit=T_MAX, lam_th=1.0):
    lora = init_lora(p0, r, rng)
    state = {}
    for t in range(1, epochs + 1):
        loss, grads = lora_loss_and_grads(p0, lora, data["X"], data["Y"],
                                          data["t_next"], t_limit, lam_th)
        adam_step(lora, grads, state, lr, t)
    return lora, loss


def eval_policy(policy_fn, lora, data, t_limit=T_MAX):
    X, Y, t_next = data["X"], data["Y"], data["t_next"]
    if lora is None:
        logits, _ = policy_fn(policy_fn.params, X) if hasattr(policy_fn, "params") else policy_fn(None, X)
    prob = softmax(logits, axis=1)
    tv = float(0.5 * np.mean(np.sum(np.abs(prob - Y), axis=1)))
    kl = float(np.mean(np.sum(Y * np.log((np.clip(Y, 1e-9, 1)) /
                                        np.clip(prob, 1e-9, 1)), axis=1)))
    act = prob.argmax(1)
    t_act = t_next[np.arange(len(act)), act]
    raw_viol = float(np.mean(t_act > T_MAX))
    excess = np.maximum(0.0, t_act - T_MAX)
    worst_excess = float(excess.max()) if len(excess) else 0.0
    # Safety projection: among safe actions choose one minimizing thermal cost
    # (proxy for MPC/energy); if no safe action, choose min-temperature action.
    safe = t_next <= T_MAX
    has_safe = safe.any(1)
    proj_t = np.where(has_safe, safe.argmax(1), t_next.argmin(1))
    proj_viol = float(np.mean(t_next[np.arange(len(proj_t)), proj_t] > T_MAX))
    interv = float(np.mean(~safe[np.arange(len(act)), act]))
    mean_cool = float(np.mean(COOL[act]))
    return {"tv": tv, "kl": kl, "raw_violation": raw_viol,
            "worst_excess": worst_excess, "proj_violation": proj_viol,
            "projection_intervention": interv, "mean_cooling": mean_cool}


def make_policy(p, lora):
    def fn(_p, X):
        if lora is None:
            return forward(p, X)
        return lora_forward(p, lora, X)
    fn.params = p
    return fn


def summarize(name, metrics, n_params):
    return {"name": name, "n_params": int(n_params), **metrics}


def main():
    rng = RNG
    nominal_box = {"g": (0.85, 1.15), "amb": (22.5, 26.5), "coupling": (0.12, 0.25)}
    dr_box = {"g": (1.20, 1.45), "amb": (27.0, 30.0), "coupling": (0.25, 0.38)}
    real_box = {"g": (1.40, 1.58), "amb": (29.5, 31.5), "coupling": (0.36, 0.45)}
    extreme_box = {"g": (1.60, 1.80), "amb": (32.0, 34.0), "coupling": (0.45, 0.55)}

    base_train = generate_data(rng, nominal_box, 3000)
    dr_train = generate_data(rng, dr_box, 3000)
    real_eval = generate_data(rng, real_box, 1500, shared_params=False)
    nominal_eval = generate_data(rng, nominal_box, 1500)
    extreme_eval = generate_data(rng, extreme_box, 1500)

    p0 = init_mlp(rng)
    n_full = full_param_count(p0)
    base_loss = train_full(p0, base_train, epochs=320, lr=0.012)
    policy_base = make_policy(p0, None)

    results = {"meta": {"note": "synthetic mechanism check; not benchmark evidence",
                        "d_in": D_IN, "d_hid": D_HID, "d_out": A,
                        "full_params": n_full, "t_max": T_MAX},
               "experiments": {}}

    # Shared eval helper
    def evaluate(p, lora, data):
        return eval_policy(make_policy(p, lora), None, data)

    def evaluate_lora(p0, lora, data):
        X = data["X"]
        logits, _ = lora_forward(p0, lora, X)
        prob = softmax(logits, axis=1)
        Y, t_next = data["Y"], data["t_next"]
        tv = float(0.5 * np.mean(np.sum(np.abs(prob - Y), axis=1)))
        kl = float(np.mean(np.sum(Y * np.log((np.clip(Y, 1e-9, 1)) /
                                            np.clip(prob, 1e-9, 1)), axis=1)))
        act = prob.argmax(1)
        t_act = t_next[np.arange(len(act)), act]
        raw_viol = float(np.mean(t_act > T_MAX))
        worst_excess = float(np.maximum(0.0, t_act - T_MAX).max())
        safe = t_next <= T_MAX
        has_safe = safe.any(1)
        proj_t = np.where(has_safe, safe.argmax(1), t_next.argmin(1))
        proj_viol = float(np.mean(t_next[np.arange(len(proj_t)), proj_t] > T_MAX))
        interv = float(np.mean(~safe[np.arange(len(act)), act]))
        mean_cool = float(np.mean(COOL[act]))
        return {"tv": tv, "kl": kl, "raw_violation": raw_viol,
                "worst_excess": worst_excess, "proj_violation": proj_viol,
                "projection_intervention": interv, "mean_cooling": mean_cool}

    # ---------------- E1: rank sweep + DR + margin vs full FT ----------------
    e1 = []
    # base only
    e1.append({"name": "base_no_adapt", "n_params": 0,
               **evaluate_lora(p0, init_lora(p0, 1, rng), real_eval)})
    # full fine-tune on nominal (no region adaptation) and on DR
    p_nom = {k: v.copy() for k, v in p0.items()}
    train_full(p_nom, generate_data(rng, nominal_box, 3000), epochs=220, lr=0.012)
    e1.append({"name": "full_nominal", "n_params": n_full,
               **evaluate_lora(p_nom, init_lora(p_nom, 1, rng), real_eval)})
    p_dr = {k: v.copy() for k, v in p0.items()}
    train_full(p_dr, dr_train, epochs=220, lr=0.012)
    e1.append({"name": "full_dr", "n_params": n_full,
               **evaluate_lora(p_dr, init_lora(p_dr, 1, rng), real_eval)})
    p_dr_m = {k: v.copy() for k, v in p0.items()}
    train_full(p_dr_m, dr_train, epochs=220, lr=0.012, t_limit=T_MAX - 1.2)
    e1.append({"name": "full_dr_margin", "n_params": n_full,
               **evaluate_lora(p_dr_m, init_lora(p_dr_m, 1, rng), real_eval)})

    lora_cache = {}
    for r in (1, 2, 4, 8):
        lora, _ = train_lora(p0, r, dr_train, rng, epochs=260, lr=0.02)
        lora_cache[("dr", r)] = lora
        e1.append({"name": f"lora_r{r}_dr", "n_params": lora_param_count(r),
                   **evaluate_lora(p0, lora, real_eval)})
    for r in (2, 4):
        lora_m, _ = train_lora(p0, r, dr_train, rng, epochs=260, lr=0.02,
                               t_limit=T_MAX - 1.2)
        lora_cache[("dr_margin", r)] = lora_m
        e1.append({"name": f"lora_r{r}_dr_margin", "n_params": lora_param_count(r),
                   **evaluate_lora(p0, lora_m, real_eval)})
        e1.append({"name": f"lora_r{r}_dr_margin_extreme", "n_params": lora_param_count(r),
                   **evaluate_lora(p0, lora_m, extreme_eval)})
    results["experiments"]["E1_rank_sim2real"] = e1

    # ---------------- E2: multi-region adapters vs sequential full FT ----------
    cold_box = {"g": (0.75, 0.95), "amb": (18.0, 21.0), "coupling": (0.08, 0.18)}
    left_box = {"g": (1.25, 1.45), "amb": (28.0, 30.0), "coupling": (0.28, 0.40)}
    regionA_train = generate_data(rng, cold_box, 2400)
    regionB_train = generate_data(rng, left_box, 2400)
    regionA_eval = generate_data(rng, cold_box, 1200)
    regionB_eval = generate_data(rng, left_box, 1200)

    # LoRA multi-adapter: separate adapters on frozen base
    loraA, _ = train_lora(p0, 4, regionA_train, rng, epochs=220, lr=0.02)
    loraB, _ = train_lora(p0, 4, regionB_train, rng, epochs=220, lr=0.02)
    e2 = {
        "base": {
            "nominal": evaluate_lora(p0, init_lora(p0, 1, rng), nominal_eval),
            "regionA": evaluate_lora(p0, init_lora(p0, 1, rng), regionA_eval),
            "regionB": evaluate_lora(p0, init_lora(p0, 1, rng), regionB_eval),
        },
        "lora_multi_adapter": {
            "nominal": evaluate_lora(p0, init_lora(p0, 1, rng), nominal_eval),
            "regionA": evaluate_lora(p0, loraA, regionA_eval),
            "regionB": evaluate_lora(p0, loraB, regionB_eval),
            "trainable_params_per_adapter": lora_param_count(4),
        },
        "full_sequential_A_then_B": {},
    }
    p_seq = {k: v.copy() for k, v in p0.items()}
    train_full(p_seq, regionA_train, epochs=200, lr=0.012)
    after_A = {
        "nominal": evaluate_lora(p_seq, init_lora(p_seq, 1, rng), nominal_eval),
        "regionA": evaluate_lora(p_seq, init_lora(p_seq, 1, rng), regionA_eval),
        "regionB": evaluate_lora(p_seq, init_lora(p_seq, 1, rng), regionB_eval),
    }
    train_full(p_seq, regionB_train, epochs=200, lr=0.012)
    after_B = {
        "nominal": evaluate_lora(p_seq, init_lora(p_seq, 1, rng), nominal_eval),
        "regionA": evaluate_lora(p_seq, init_lora(p_seq, 1, rng), regionA_eval),
        "regionB": evaluate_lora(p_seq, init_lora(p_seq, 1, rng), regionB_eval),
    }
    e2["full_sequential_A_then_B"] = {"after_A": after_A, "after_B": after_B}
    results["experiments"]["E2_multi_region_retention"] = e2

    # ---------------- E3: safety margin sweep (LoRA r=4, DR) ------------------
    e3 = []
    for margin in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5):
        lora, _ = train_lora(p0, 4, dr_train, rng, epochs=240, lr=0.02,
                             t_limit=T_MAX - margin)
        m_real = evaluate_lora(p0, lora, real_eval)
        m_ext = evaluate_lora(p0, lora, extreme_eval)
        e3.append({"margin": margin,
                   "real_kl": m_real["kl"], "real_raw_viol": m_real["raw_violation"],
                   "real_proj_interv": m_real["projection_intervention"],
                   "real_proj_viol": m_real["proj_violation"],
                   "real_worst_excess": m_real["worst_excess"],
                   "extreme_raw_viol": m_ext["raw_violation"],
                   "extreme_proj_viol": m_ext["proj_violation"],
                   "mean_cooling": m_real["mean_cooling"]})
    results["experiments"]["E3_margin_sweep"] = e3

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
