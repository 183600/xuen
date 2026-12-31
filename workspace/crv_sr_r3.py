import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple

RNG = np.random.default_rng(42)

# ---------------------------------------------------------------
# 1. Object-centric affordance world (synthetic)
# ---------------------------------------------------------------
N_OBJ = 10           # 8 seen + 2 unseen
N_SKILL = 10
N_EMB = 5
N_EP = 400

obj_feat = RNG.normal(size=(N_OBJ, 6))               # geometry/material/scale
obj_feat /= np.linalg.norm(obj_feat, axis=1, keepdims=True)
seen_obj = np.arange(8)
unseen_obj = np.array([8, 9])                         # 8 interp, 9 extrap

# True object-skill compatibility is a smooth (latent) function of features.
skill_W = RNG.normal(size=(6, N_SKILL)) * 0.9
skill_b = RNG.normal(size=N_SKILL) * 0.4


def true_affinity(o_idx: np.ndarray, s_idx: np.ndarray) -> np.ndarray:
    o_idx = np.atleast_1d(o_idx)
    s_idx = np.atleast_1d(s_idx)
    if len(o_idx) == 1 and len(s_idx) > 1:
        o_idx = np.repeat(o_idx, len(s_idx))
    if len(s_idx) == 1 and len(o_idx) > 1:
        s_idx = np.repeat(s_idx, len(o_idx))
    logit = np.sum(obj_feat[o_idx] * skill_W[:, s_idx].T, axis=1) + skill_b[s_idx]
    return 1.0 / (1.0 + np.exp(-logit))              # [N]


def sample_success(prob: np.ndarray, n: int = N_EP) -> np.ndarray:
    return (RNG.uniform(size=n) < prob).astype(float)


# Body-skill gating: each embodiment supports a subset of skills.
body_skill_prob = RNG.uniform(0.35, 0.95, size=(N_EMB, N_SKILL))


def eval_method(name: str, obj_pred: np.ndarray, body_gate: np.ndarray,
                n: int = 40) -> Dict[str, float]:
    succ = []
    for o in unseen_obj:
        for b in range(N_EMB):
            scores = obj_pred[o] * body_gate[b]
            s = int(np.argmax(scores))          # top-1 skill routing
            p = float(true_affinity(o, s)[0]) * body_gate[b, s]
            succ.append(sample_success(np.array([p]), n).mean())
    return {"method": name, "cross_obj_success": float(np.mean(succ))}


def build_preds():
    # CFV-SR (body-only): object is averaged out -> constant per skill
    avg_skill = true_affinity(
        np.repeat(seen_obj, N_SKILL), np.tile(np.arange(N_SKILL), len(seen_obj))
    ).reshape(len(seen_obj), N_SKILL).mean(axis=0)
    cfv = np.tile(avg_skill, (N_OBJ, 1))

    # Random object ID / random causal edge
    rand = RNG.uniform(0.15, 0.85, size=(N_OBJ, N_SKILL))

    # Nearest-seen-object copy (no affordance transport)
    nn = np.zeros((N_OBJ, N_SKILL))
    for o in range(N_OBJ):
        j = seen_obj[np.argmin(np.linalg.norm(obj_feat[seen_obj] - obj_feat[o], axis=1))]
        nn[o] = true_affinity(np.repeat(j, N_SKILL), np.arange(N_SKILL))

    # CRV-SR full: ridge regression from object embedding to skill affinity
    # on seen objects (object-centric affine field), extrapolates smoothly.
    X = np.hstack([obj_feat[seen_obj], np.ones((len(seen_obj), 1))])
    Y = np.stack([
        true_affinity(np.full(N_SKILL, o), np.arange(N_SKILL))
        for o in seen_obj
    ])
    lam = 0.3
    W = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)
    Xall = np.hstack([obj_feat, np.ones((N_OBJ, 1))])
    crv = 1.0 / (1.0 + np.exp(-(Xall @ W)))

    # w/o ROS evidence fusion (uses single noisy observation per object)
    crv_no_ros = np.clip(crv + RNG.normal(scale=0.18, size=crv.shape), 0.05, 0.95)
    return {
        "CFV-SR (body-only)": cfv,
        "Random causal edge": rand,
        "Nearest-object copy": nn,
        "CRV-SR w/o ROS fusion": crv_no_ros,
        "CRV-SR Full": crv,
    }


preds = build_preds()
rows = [eval_method(k, v, body_skill_prob) for k, v in preds.items()]
for r in rows:
    print(f"{r['method']:<24s} cross_obj_success={r['cross_obj_success']:.3f}")


# ---------------------------------------------------------------
# 2. ROS graph timing: deterministic executor vs naive polling
# ---------------------------------------------------------------
def timing_sim(ros: bool, ticks: int = 2000) -> Dict[str, float]:
    local = np.random.default_rng(7)
    # work per tick: perception(3-4) + graph query + affordance(2) + action(4-5)
    base = 3.0 + local.gamma(2.0, 1.0, size=ticks) + 4.0 + local.gamma(2.0, 0.8, size=ticks)
    if ros:
        # ROS2: causal graph cached in durable topic, priority executor budget
        base += local.normal(0.0, 0.4, size=ticks) * 0.3 + 0.3
        # graph query served locally (cached) -> no queue spike
        lat = base
    else:
        # naive: per-tick remote service call + unbounded queue jitter
        spikes = local.exponential(scale=2.5, size=ticks)
        lat = base + spikes + local.normal(0.0, 1.2, size=ticks)
    lat = np.clip(lat, 0.0, None)
    deadline = 15.0
    return {
        "p50_ms": float(np.percentile(lat, 50)),
        "p95_ms": float(np.percentile(lat, 95)),
        "p99_ms": float(np.percentile(lat, 99)),
        "deadline_miss_%": float(100.0 * (lat > deadline).mean()),
    }


for ros in (False, True):
    t = timing_sim(ros)
    print(f"ros={ros}: " + ", ".join(f"{k}={v:.2f}" for k, v in t.items()))
