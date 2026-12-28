"""UX-PILOT synthetic proof-of-concept simulation.

This is a 2-D point-mass shared-autonomy sandbox used only to sanity-check the
algorithm's mechanics and to generate an illustrative table for the research
artifact. It is NOT real UniBot competition data or a human-subject study.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import List, Tuple, Dict

import numpy as np

# ----------------------------- environment -----------------------------
DT = 0.05
VMAX = 1.2
AMAX = 3.0
START = np.array([-2.0, -1.8])
GOAL = np.array([2.0, 1.8])
OBSTACLES = [
    (np.array([0.0, 0.0]), 0.50),
    (np.array([0.95, 1.05]), 0.38),
    (np.array([-0.85, 1.10]), 0.38),
]
MAX_STEPS = 380
SUCCESS_RADIUS = 0.25
CBF_BUFFER = 0.12
CBF_GAMMA = 0.35
CLEAR_ZONE = 0.60

# hidden ground-truth UX weights over (safe, load, pred, resp)
W_TRUE = np.array([0.35, 0.15, 0.35, 0.15])
UX_EPS = np.array([0.62, 0.72, 0.765, 0.90])  # per-dimension UX floors

LATENCY_BASE = {
    "teleop": 1.0,
    "autonomous": 2.0,
    "fixed_shared": 2.5,
    "ux_pilot": 3.5,
    "ux_pilot_nocbf": 3.5,
}


@dataclass
class Config:
    kp: float = 0.65
    kd: float = 1.3
    noise: float = 0.45


@dataclass
class EpisodeResult:
    success: bool
    steps: int
    collision: bool
    min_clearance: float
    safe: float
    load: float
    pred: float
    resp: float
    composite_ux: float
    task_score: float
    mean_alpha: float = 0.0
    floors_met: bool = False


def paper_metrics(r: EpisodeResult) -> dict:
    return {
        "success": r.success,
        "steps": r.steps,
        "collision": r.collision,
        "min_clearance": r.min_clearance,
        "safe": r.safe,
        "load": r.load,
        "pred": r.pred,
        "resp": r.resp,
        "composite_ux": r.composite_ux,
        "task_score": r.task_score,
        "mean_alpha": r.mean_alpha,
        "floors_met": r.floors_met,
    }


def obstacle_repulsion(p: np.ndarray, gain: float, radius_pad: float) -> np.ndarray:
    out = np.zeros(2)
    for c, R in OBSTACLES:
        d = p - c
        dist = np.linalg.norm(d)
        lim = R + radius_pad
        if dist < lim and dist > 1e-9:
            out += gain * (lim - dist) * (d / dist)
    return out


def human_action(p: np.ndarray, v: np.ndarray, rng: np.random.Generator,
                 cfg: Config) -> np.ndarray:
    a = (cfg.kp * (GOAL - p) - cfg.kd * v
         + obstacle_repulsion(p, gain=2.2, radius_pad=0.75)
         + rng.normal(0.0, cfg.noise, size=2))
    return np.clip(a, -AMAX, AMAX)


def robot_action(p: np.ndarray, v: np.ndarray,
                 rng: np.random.Generator | None = None) -> np.ndarray:
    a = 6.0 * (GOAL - p) - 0.5 * v + obstacle_repulsion(p, gain=0.6, radius_pad=0.45)
    if rng is not None:
        a = a + rng.normal(0.0, 0.55, size=2)
    return np.clip(a, -AMAX, AMAX)


def cbf_filter(p: np.ndarray, v_cur: np.ndarray, v_des: np.ndarray,
               use_cbf: bool = True) -> np.ndarray:
    lo = np.maximum(-VMAX, v_cur - AMAX * DT)
    hi = np.minimum(VMAX, v_cur + AMAX * DT)
    if not use_cbf:
        return np.clip(v_des, lo, hi)
    v = np.clip(v_des, lo, hi)
    for _ in range(100):
        changed = False
        for c, R in OBSTACLES:
            d = p - c
            R_safe = R + CBF_BUFFER
            h = float(d @ d - R_safe * R_safe)
            a_row = d
            rhs = -CBF_GAMMA * h / (2.0 * DT)
            val = float(a_row @ v)
            if val < rhs - 1e-9:
                v = v + a_row * ((rhs - val) / (float(a_row @ a_row) + 1e-12))
                changed = True
        v = np.clip(v, lo, hi)
        if not changed:
            break
    # radial guard, re-clipped inside the feasible velocity box
    for _ in range(3):
        for c, R in OBSTACLES:
            d = p + DT * v - c
            dist = np.linalg.norm(d)
            R_safe = R + CBF_BUFFER
            if dist < R_safe and dist > 1e-9:
                v = v + (d / dist) * ((R_safe - dist) / DT)
        v = np.clip(v, lo, hi)
    return v


def trajectory_frac(p: np.ndarray) -> float:
    d0 = np.linalg.norm(GOAL - START)
    return float(np.clip(np.linalg.norm(GOAL - p) / d0, 0.0, 1.0))


def ux_features(p: np.ndarray, v_next: np.ndarray, a: np.ndarray,
                a_h: np.ndarray, alpha: float,
                alpha_prev: float, a_prev: np.ndarray,
                latency_ms: float) -> np.ndarray:
    # 1) perceived safety
    prox = 0.0
    for c, R in OBSTACLES:
        dist = float(np.linalg.norm(p - c))
        prox = max(prox, float(np.clip(1.0 - (dist - R) / CLEAR_ZONE, 0.0, 1.0)))
    dyn = min(float(np.linalg.norm(a)) / AMAX, 1.0)
    e_safe = 1.0 - float(np.clip(0.75 * prox + 0.25 * dyn, 0.0, 1.0))

    # 2) inverse cognitive load
    frac = trajectory_frac(p)
    load = float(np.clip((1.0 - alpha) * frac
                         + 0.20 * min(float(np.linalg.norm(a_h)) / AMAX, 1.0),
                         0.0, 1.0))
    e_load = 1.0 - load

    # 3) predictability: smoothness + alignment with operator intent
    jerk = min(float(np.linalg.norm(a - a_prev)) / AMAX, 1.0)
    intent_diff = min(float(np.linalg.norm(a - a_h)) / AMAX, 1.0)
    alpha_jump = abs(float(alpha) - float(alpha_prev))
    e_pred = float(np.exp(-(0.6 * jerk + 0.30 * intent_diff + 2.0 * alpha_jump)))

    # 4) responsiveness (latency penalty)
    e_resp = 1.0 / (1.0 + latency_ms / 50.0)
    return np.array([e_safe, e_load, e_pred, e_resp], dtype=float)


def run_episode(mode: str, seed: int, theta_hat: np.ndarray,
                lam_init: np.ndarray | None = None,
                theta_true: np.ndarray = W_TRUE,
                cfg: Config | None = None) -> Tuple[EpisodeResult, np.ndarray]:
    rng = np.random.default_rng(seed)
    cfg = cfg or Config()
    p = START.copy()
    v = np.zeros(2)
    a_prev = np.zeros(2)
    alpha_prev = 0.0 if mode != "ux_pilot" and mode != "ux_pilot_nocbf" else 0.5
    lam = (np.zeros(4) if lam_init is None else lam_init.copy())
    min_clear = 1e9
    feats: List[np.ndarray] = []
    alphas_used: List[float] = []
    offsets = np.array([-0.2, -0.1, 0.0, 0.1, 0.2])
    use_cbf = mode != "ux_pilot_nocbf"

    for step in range(MAX_STEPS):
        a_h = human_action(p, v, rng, cfg)
        a_r = robot_action(p, v, rng)

        if mode == "teleop":
            a, alpha, latency = a_h, 0.0, LATENCY_BASE["teleop"]
        elif mode == "autonomous":
            a, alpha, latency = a_r, 1.0, LATENCY_BASE["autonomous"]
        elif mode == "fixed_shared":
            alpha = 0.5
            a = 0.5 * a_h + 0.5 * a_r
            latency = LATENCY_BASE["fixed_shared"]
        elif mode in ("ux_pilot", "ux_pilot_nocbf"):
            alphas = np.clip(alpha_prev + offsets, 0.0, 1.0)
            a_cand = (1.0 - alphas[:, None]) * a_h[None, :] + alphas[:, None] * a_r[None, :]
            g_dir = (GOAL - p) / (np.linalg.norm(GOAL - p) + 1e-9)
            prog = (v[None, :] + DT * a_cand) @ g_dir  # m/s along goal
            task_term = prog / VMAX
            scores = np.empty(len(alphas))
            for k, al in enumerate(alphas):
                f = ux_features(p, v + DT * a_cand[k], a_cand[k], a_h,
                                al, alpha_prev, a_prev, LATENCY_BASE["ux_pilot"])
                scores[k] = task_term[k] + (theta_hat + lam) @ f
            best = int(np.argmax(scores))
            alpha = float(alphas[best])
            a = a_cand[best]
            latency = LATENCY_BASE["ux_pilot"]
        else:
            raise ValueError(mode)

        v_next = cbf_filter(p, v, v + DT * a, use_cbf=use_cbf)
        a_exec = (v_next - v) / DT

        feat = ux_features(p, v_next, a_exec, a_h, alpha, alpha_prev, a_prev, latency)
        feats.append(feat)
        alphas_used.append(alpha)

        p_next = p + DT * v_next
        for c, R in OBSTACLES:
            min_clear = min(min_clear, float(np.linalg.norm(p_next - c) - R))

        # dual online update (windowed) for UX-PILOT
        if mode in ("ux_pilot", "ux_pilot_nocbf") and (step + 1) % 10 == 0:
            win = np.mean(feats[-10:], axis=0)
            lam = np.clip(lam + 1.5 * ((UX_EPS + 0.02) - win), 0.0, 10.0)

        p, v = p_next, v_next
        a_prev, alpha_prev = a_exec, alpha

        if np.linalg.norm(p - GOAL) < SUCCESS_RADIUS:
            break

    success = bool(np.linalg.norm(p - GOAL) < SUCCESS_RADIUS)
    steps = len(feats)
    mean_f = np.mean(feats, axis=0)
    collision = bool(min_clear < 0.0)
    composite = float(theta_true @ mean_f)
    task_score = float((1.0 if success else 0.0)
                       * (1.0 + 0.5 * max(0.0, 1.0 - steps / MAX_STEPS)))
    floors_met = bool(np.all(mean_f >= UX_EPS - 1e-9))
    res = EpisodeResult(
        success=success, steps=steps, collision=collision,
        min_clearance=float(min_clear),
        safe=float(mean_f[0]), load=float(mean_f[1]),
        pred=float(mean_f[2]), resp=float(mean_f[3]),
        composite_ux=composite, task_score=task_score,
        mean_alpha=float(np.mean(alphas_used)), floors_met=floors_met,
    )
    return res, lam


def collect_segments(n_seg: int = 120, seg_len: int = 20, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    segs: List[np.ndarray] = []
    for _ in range(n_seg):
        cfg = Config(kp=float(rng.uniform(0.4, 1.4)),
                     kd=float(rng.uniform(0.6, 1.4)),
                     noise=float(rng.uniform(0.05, 0.7)))
        p, v = START.copy(), np.zeros(2)
        a_prev, alpha_prev = np.zeros(2), 0.0
        ep_feats = []
        alpha_target = float(rng.uniform(0.0, 1.0))
        for step in range(160):
            a_h = human_action(p, v, rng, cfg)
            a_r = robot_action(p, v, rng)
            alpha = float(np.clip(alpha_prev + 0.15 * (alpha_target - alpha_prev), 0.0, 1.0))
            a = (1 - alpha) * a_h + alpha * a_r
            v_next = cbf_filter(p, v, v + DT * a, use_cbf=bool(step % 2 == 0))
            a_exec = (v_next - v) / DT
            f = ux_features(p, v_next, a_exec, a_h, alpha, alpha_prev,
                            a_prev, float(rng.uniform(1.0, 40.0)))
            ep_feats.append(f)
            p = p + DT * v_next
            v = v_next
            a_prev, alpha_prev = a_exec, alpha
            if np.linalg.norm(p - GOAL) < SUCCESS_RADIUS:
                break
        for s in range(0, max(1, len(ep_feats) - seg_len + 1), seg_len):
            chunk = np.array(ep_feats[s:s + seg_len])
            if len(chunk) >= 5:
                segs.append(chunk.mean(axis=0))
    return np.array(segs)


def fit_preference_model(segs: np.ndarray, theta_true: np.ndarray,
                         n_pairs: int = 1200, noise: float = 0.08,
                         seed: int = 1, l2: float = 0.01,
                         iters: int = 600, lr: float = 0.2) -> Tuple[np.ndarray, dict]:
    rng = np.random.default_rng(seed)
    n = len(segs)
    i = rng.integers(0, n, size=n_pairs)
    j = rng.integers(0, n, size=n_pairs)
    X = segs[i] - segs[j]
    u = segs @ theta_true
    labels = (u[i] > u[j]).astype(float)
    flip = rng.random(n_pairs) < noise
    labels = np.where(flip, 1.0 - labels, labels)
    theta = np.ones(4) * 0.25
    for _ in range(iters):
        z = X @ theta
        pred = 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))
        grad = X.T @ (pred - labels) / n_pairs + l2 * theta
        theta -= lr * grad
    theta_pos = np.clip(theta, 0.0, None)
    theta_norm = theta_pos / (theta_pos.sum() + 1e-12)
    corr = float(np.corrcoef(theta_norm, theta_true)[0, 1])
    # held-out pairwise preference accuracy
    trng = np.random.default_rng(seed + 1000)
    n_test = 800
    ti = trng.integers(0, n, size=n_test)
    tj = trng.integers(0, n, size=n_test)
    tu = segs @ theta_true
    y_true = (tu[ti] > tu[tj]).astype(float)
    y_pred = (segs[ti] @ theta_norm > segs[tj] @ theta_norm).astype(float)
    test_acc = float(np.mean(y_true == y_pred))
    return theta_norm, {
        "theta_raw": theta.tolist(),
        "theta_norm": theta_norm.tolist(),
        "pearson_with_true": corr,
        "heldout_pair_accuracy": test_acc,
        "n_pairs": n_pairs,
    }


def summarize(results: List[EpisodeResult]) -> dict:
    return {
        "n": len(results),
        "success_rate": float(np.mean([r.success for r in results])),
        "mean_steps": float(np.mean([r.steps for r in results])),
        "collision_rate": float(np.mean([r.collision for r in results])),
        "min_clearance": float(np.min([r.min_clearance for r in results])),
        "safe": float(np.mean([r.safe for r in results])),
        "load": float(np.mean([r.load for r in results])),
        "pred": float(np.mean([r.pred for r in results])),
        "resp": float(np.mean([r.resp for r in results])),
        "composite_ux": float(np.mean([r.composite_ux for r in results])),
        "task_score": float(np.mean([r.task_score for r in results])),
        "mean_alpha": float(np.mean([r.mean_alpha for r in results])),
        "floor_satisfaction_rate": float(np.mean([r.floors_met for r in results])),
    }


def main() -> None:
    segs = collect_segments(seed=7)
    theta_hat, pref_info = fit_preference_model(segs, W_TRUE, seed=11)

    modes = [
        ("teleop", "B1 Direct teleop"),
        ("autonomous", "B2 Pure autonomous"),
        ("fixed_shared", "B3 Fixed shared (alpha=0.5)"),
        ("ux_pilot", "B4 UX-PILOT"),
        ("ux_pilot_nocbf", "A1 UX-PILOT w/o CBF"),
    ]
    n_total, warmup = 30, 10
    summary: Dict[str, dict] = {}
    all_results: Dict[str, List[EpisodeResult]] = {}
    for mode, _label in modes:
        lam = np.zeros(4)
        results: List[EpisodeResult] = []
        for s in range(n_total):
            r, lam = run_episode(mode, s, theta_hat, lam_init=lam)
            results.append(r)
        all_results[mode] = results
        summary[mode] = summarize(results[warmup:])

    out = {
        "meta": {
            "note": "Synthetic 2-D simulation, not real UniBot competition data.",
            "w_true": W_TRUE.tolist(),
            "ux_eps": UX_EPS.tolist(),
            "n_total": n_total,
            "warmup": warmup,
        },
        "preference_model": pref_info,
        "results": summary,
    }
    with open("/home/runner/work/xuen/xuen/workspace/exp/ux_pilot_results.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("preference model:", pref_info)
    header = (f"{'method':30s} {'succ':>5s} {'steps':>5s} {'coll':>5s} {'safe':>6s} "
              f"{'load':>6s} {'pred':>6s} {'resp':>6s} {'UX':>6s} {'task':>6s} {'alpha':>6s} {'floor':>6s}")
    print(header)
    for mode, label in modes:
        m = summary[mode]
        print(f"{label:30s} {m['success_rate']:5.2f} {m['mean_steps']:5.0f} "
              f"{m['collision_rate']:5.2f} {m['safe']:6.3f} {m['load']:6.3f} "
              f"{m['pred']:6.3f} {m['resp']:6.3f} {m['composite_ux']:6.3f} "
              f"{m['task_score']:6.3f} {m['mean_alpha']:6.3f} {m['floor_satisfaction_rate']:6.2f}")


if __name__ == "__main__":
    main()
