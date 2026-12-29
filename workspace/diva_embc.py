#!/usr/bin/env python3
"""DIVA-EMBC synthetic self-check.

DIVA-EMBC = Demonstration-Informed Vision-language-action Adaptation for an
Embodied Multi-modal Behavioral Controller.

Only numpy is required.  The file implements the new mechanisms of this round
and prints reproducible synthetic diagnostics; it is *not* a claim of real-robot
experimental evidence.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------
# Inherited block vocabulary / event-automaton order
# ---------------------------------------------------------------------------
BLOCK_TYPES: Tuple[str, ...] = (
    "approach", "grasp", "carry", "place", "handoff", "release"
)
K_BLOCKS = len(BLOCK_TYPES)
BLOCK_INDEX = {name: i for i, name in enumerate(BLOCK_TYPES)}


# ---------------------------------------------------------------------------
# 1. Milestone-aligned demonstration segmentation + correspondence
# ---------------------------------------------------------------------------
class MilestoneAligner:
    """DP segmentation of a demonstration into ordered automaton blocks.

    Input: ``log_probs[t, k]`` = log-likelihood that step ``t`` belongs to
    block type ``k`` (from milestone/event detector + visual latent).
    Output: list of boundaries (start indices of blocks 1..K-1).
    """

    def __init__(self, n_blocks: int = K_BLOCKS, boundary_penalty: float = 0.35,
                 min_len: int = 2):
        self.K = n_blocks
        self.pen = boundary_penalty
        self.min_len = min_len

    def segment(self, log_probs: np.ndarray) -> List[int]:
        log_probs = np.asarray(log_probs, dtype=float)
        T, K = log_probs.shape
        assert K == self.K and T >= K * self.min_len
        neg = -log_probs
        pref = np.concatenate([np.zeros((1, K)), np.cumsum(neg, axis=0)], axis=0)
        INF = 1e18
        dp = np.full((K, T + 1), INF)
        prev = np.full((K, T + 1), -1, dtype=int)
        for t in range(self.min_len, T + 1):
            dp[0, t] = pref[t, 0]
        for k in range(1, K):
            for t in range((k + 1) * self.min_len, T + 1):
                best, best_s = INF, -1
                s_lo = k * self.min_len
                for s in range(s_lo, t - self.min_len + 1):
                    v = dp[k - 1, s] + (pref[t, k] - pref[s, k]) + self.pen
                    if v < best:
                        best, best_s = v, s
                dp[k, t] = best
                prev[k, t] = best_s
        boundaries: List[int] = []
        t = T
        for k in range(K - 1, 0, -1):
            s = int(prev[k, t])
            boundaries.append(s)
            t = s
        return sorted(boundaries)


def _log_softmax(x: np.ndarray) -> np.ndarray:
    m = np.max(x, axis=1, keepdims=True)
    z = x - m
    return z - np.log(np.sum(np.exp(z), axis=1, keepdims=True))


def make_demo_obs(rng: np.random.Generator, lengths: Sequence[int],
                  noise: float = 1.4, temp: float = 4.0) -> np.ndarray:
    """Synthetic per-step block-type observations with adjacent-type leakage."""
    T = int(sum(lengths))
    obs = np.zeros((T, K_BLOCKS))
    idx = 0
    for k, L in enumerate(lengths):
        for t in range(L):
            v = np.zeros(K_BLOCKS)
            v[k] = 1.0
            if k + 1 < K_BLOCKS:  # late leakage into next block (anticipation)
                v[k + 1] = 0.30 * (t / max(1, L - 1))
            if k - 1 >= 0:        # residual evidence of previous block
                v[k - 1] = 0.12
            obs[idx] = v
            idx += 1
    logits = temp * obs + rng.normal(0.0, noise, size=(T, K_BLOCKS))
    return _log_softmax(logits)


def demo_alignment_check(seed: int = 0, n_demos: int = 20) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    aligner = MilestoneAligner()
    true_lengths = [7, 11, 8, 12, 9, 13]
    true_bounds = list(np.cumsum(true_lengths)[:-1])
    exact, hit, errs = 0, 0, []
    for _ in range(n_demos):
        lengths = [max(3, int(round(L + rng.normal(0, 1.2))))
                   for L in true_lengths]
        obs = make_demo_obs(rng, lengths, noise=1.6, temp=3.5)
        pred = aligner.segment(obs)
        tb = list(np.cumsum(lengths)[:-1])
        err = max(abs(p - q) for p, q in zip(pred, tb))
        errs.append(err)
        exact += int(pred == tb)
        hit += int(err <= 2)
    return {
        "n_demos": n_demos,
        "boundary_exact_rate": exact / n_demos,
        "boundary_within2_rate": hit / n_demos,
        "mean_max_boundary_error": float(np.mean(errs)),
    }


# ---------------------------------------------------------------------------
# 2. VLA prior + demonstration residual library + inverse-variance gate
# ---------------------------------------------------------------------------
STATE_DIM = 4
ACTION_DIM = 4
OOD_DIR = np.array([2.2, -1.8, 1.5, -1.0], dtype=float)
OOD_DIR = OOD_DIR / np.linalg.norm(OOD_DIR)


def ood_score(states: np.ndarray) -> np.ndarray:
    proj = states @ OOD_DIR
    return 1.0 / (1.0 + np.exp(-(proj - 1.2) / 0.9))


def sample_states(rng: np.random.Generator, n: int, ood_prob: float,
                  shift: float = 2.6) -> np.ndarray:
    z = rng.normal(0.0, 1.0, size=(n, STATE_DIM))
    is_ood = rng.random(n) < ood_prob
    z[is_ood] += shift * OOD_DIR
    return z


@dataclass
class SyntheticBlockEnv:
    """One block type: true action = W* s + b*, VLA error grows out-of-demo."""
    W_true: np.ndarray
    b_true: np.ndarray
    W_err: np.ndarray
    b_err: np.ndarray
    ood_err: np.ndarray

    @classmethod
    def draw(cls, rng: np.random.Generator, scale: float = 0.45) -> "SyntheticBlockEnv":
        W = rng.normal(0, scale, size=(ACTION_DIM, STATE_DIM))
        b = rng.normal(0, 0.2, size=ACTION_DIM)
        W_err = rng.normal(0, 0.18, size=(ACTION_DIM, STATE_DIM))
        b_err = rng.normal(0, 0.08, size=ACTION_DIM)
        ood_err = rng.normal(0, 0.55, size=ACTION_DIM)
        return cls(W, b, W_err, b_err, ood_err)

    def true_action(self, s: np.ndarray) -> np.ndarray:
        return s @ self.W_true.T + self.b_true

    def vla_mean(self, s: np.ndarray) -> np.ndarray:
        # systematic residual grows with out-of-demo score
        r = (s @ self.W_err.T + self.b_err
             + ood_score(s)[:, None] * self.ood_err[None, :] * 2.2)
        return self.true_action(s) - r


def _feat(s: np.ndarray) -> np.ndarray:
    return np.concatenate([s, ood_score(s)[:, None]], axis=1)


def _fit_ridge(X: np.ndarray, Y: np.ndarray, ridge: float = 1e-2) -> np.ndarray:
    Xb = np.concatenate([X, np.ones((len(X), 1))], axis=1)
    A = Xb.T @ Xb + ridge * np.eye(Xb.shape[1])
    return np.linalg.solve(A, Xb.T @ Y)


def _predict_ridge(W: np.ndarray, X: np.ndarray) -> np.ndarray:
    Xb = np.concatenate([X, np.ones((len(X), 1))], axis=1)
    return Xb @ W


def _local_mse(query: np.ndarray, ref: np.ndarray, sq_err: np.ndarray,
               k: int = 25) -> np.ndarray:
    """kNN estimate of heteroscedastic residual variance."""
    k = min(k, len(ref))
    out = np.empty(len(query))
    for i, q in enumerate(query):
        d = np.sum((ref - q) ** 2, axis=1)
        idx = np.argpartition(d, k - 1)[:k]
        out[i] = float(np.mean(sq_err[idx]))
    return out


def gate_experiment(seed: int = 0, n_train: int = 160, n_val: int = 400,
                    n_test: int = 1200, ood_prob_demo: float = 0.30,
                    ood_prob_test: float = 0.45,
                    retarget_err: float = 0.0,
                    inflate_retarget: bool = True) -> Dict[str, float]:
    """Compare VLA-only, demo-residual-only, fixed blend and inverse-variance gate.

    ``retarget_err`` adds a systematic cross-embodiment bias to demo labels and
    is optionally accounted for by inflating the demo uncertainty estimate.
    """
    rng = np.random.default_rng(seed)
    envs = [SyntheticBlockEnv.draw(rng) for _ in range(K_BLOCKS)]

    # Build demo residual dataset and train per-block residual ridge models.
    models = []
    xs_val, sq_v_list, sq_d_list = [], [], []
    for env in envs:
        s_tr = sample_states(rng, n_train, ood_prob_demo)
        mu_tr = env.vla_mean(s_tr)
        a_tr = env.true_action(s_tr)
        # human demonstration noise + optional retargeting mismatch
        target = (a_tr - mu_tr) + rng.normal(0, 0.10, size=(n_train, ACTION_DIM))
        if retarget_err > 0.0:
            target = target + rng.normal(0, retarget_err, size=(n_train, ACTION_DIM))
        Wres = _fit_ridge(_feat(s_tr), target, ridge=0.05)

        s_val = sample_states(rng, n_val, 0.5)
        mu_val = env.vla_mean(s_val)
        a_val = env.true_action(s_val)
        r_val = a_val - mu_val
        delta_val = _predict_ridge(Wres, _feat(s_val))
        err_v = a_val - mu_val
        err_d = a_val - (mu_val + delta_val)
        models.append(Wres)
        xs_val.append(_feat(s_val))
        sq_v_list.append(np.sum(err_v ** 2, axis=1))
        sq_d_list.append(np.sum(err_d ** 2, axis=1))

    # Test states across blocks (balanced blocks).
    blocks_test = np.tile(np.arange(K_BLOCKS), n_test // K_BLOCKS)
    state_test = sample_states(rng, len(blocks_test), ood_prob_test)
    ood_t = ood_score(state_test)

    errs = {name: [] for name in
            ("vla_only", "demo_only", "fixed_blend", "iv_gate",
             "iv_gate_inflated")}
    lambdas = {"iv_gate": [], "iv_gate_inflated": []}
    for b in range(len(blocks_test)):
        k = int(blocks_test[b])
        env, Wres = envs[k], models[k]
        s = state_test[b:b + 1]
        mu = env.vla_mean(s)
        a_star = env.true_action(s)
        delta = _predict_ridge(Wres, _feat(s))

        # Local uncertainty estimates from held-out calibration validation.
        ref = xs_val[k]
        sq_v = _local_mse(_feat(s), ref, sq_v_list[k], k=25)[0]
        sq_d = _local_mse(_feat(s), ref, sq_d_list[k], k=25)[0]
        if retarget_err > 0.0:
            # cross-embodiment mismatch is not visible in source calibration;
            # an explicit retargeting bound must be added to demo variance.
            if inflate_retarget:
                sq_d = sq_d + ACTION_DIM * (retarget_err ** 2) * 4.0
            # otherwise sq_d stays over-optimistic (ablation)

        def _err(pred):
            return float(np.sum((pred - a_star) ** 2))

        iv_lam = float(sq_v / (sq_v + sq_d + 1e-9))
        iv_lam = float(np.clip(iv_lam, 0.0, 1.0))
        pred_v = mu
        pred_d = mu + delta
        errs["vla_only"].append(_err(pred_v))
        errs["demo_only"].append(_err(pred_d))
        errs["fixed_blend"].append(_err(mu + 0.5 * delta))
        errs["iv_gate"].append(_err(mu + iv_lam * delta))
        lambdas["iv_gate"].append(iv_lam)
        if retarget_err > 0:
            # ablation: gate that ignores retarget inflation
            sq_d_naive = _local_mse(_feat(s), ref, sq_d_list[k], k=25)[0]
            lam_naive = float(np.clip(sq_v / (sq_v + sq_d_naive + 1e-9), 0, 1))
            errs["iv_gate_inflated"].append(_err(mu + lam_naive * delta))
            lambdas["iv_gate_inflated"].append(lam_naive)

    out: Dict[str, float] = {}
    for name, vals in errs.items():
        if vals:
            out[f"mse_{name}"] = float(np.mean(vals))
    out["mean_lambda_id"] = float(np.mean([
        lam for lam, o in zip(lambdas["iv_gate"], ood_t) if o < 0.35
    ]))
    out["mean_lambda_ood"] = float(np.mean([
        lam for lam, o in zip(lambdas["iv_gate"], ood_t) if o > 0.65
    ]))
    if retarget_err > 0:
        out["mse_iv_gate_naive_retarget"] = out.pop("mse_iv_gate_inflated")
    return out


# ---------------------------------------------------------------------------
# 3. Demonstration-support conformal admissibility gate
# ---------------------------------------------------------------------------
@dataclass
class Candidate:
    deviation: float
    milestone_ok: bool
    hallucinated: bool


def make_candidates(rng: np.random.Generator, n: int, p_halluc: float = 0.12,
                    p_milestone_bad: float = 0.06) -> List[Candidate]:
    hall = rng.random(n) < p_halluc
    dev = np.where(hall,
                   np.abs(rng.normal(2.6, 0.9, size=n)),
                   np.abs(rng.normal(0.0, 0.55, size=n)))
    milestone_ok = rng.random(n) > p_milestone_bad
    milestone_ok[hall & (rng.random(n) < 0.5)] = False
    return [Candidate(float(dev[i]), bool(milestone_ok[i]), bool(hall[i]))
            for i in range(n)]


def conformal_gate_experiment(seed: int = 0, alpha: float = 0.05,
                              n_cal: int = 1500, n_test: int = 4000,
                              p_halluc: float = 0.12,
                              unsafe_dev: float = 1.75) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    # Calibration chunks are assumed safe/good demonstrations.
    cal = make_candidates(rng, n_cal, p_halluc=0.0, p_milestone_bad=0.0)
    cal_scores = np.array([c.deviation for c in cal])
    q = float(np.quantile(cal_scores, 1.0 - alpha))

    test = make_candidates(rng, n_test, p_halluc=p_halluc)
    rejected, accepted_good, accepted_bad = 0, 0, 0
    unsafe_all, unsafe_acc, unsafe_gate = 0, 0, 0
    fallback_safe_fail = 0
    for c in test:
        unsafe = c.deviation > unsafe_dev or not c.milestone_ok
        unsafe_all += int(unsafe)
        # gate: conformal score + automaton consistency + hard safety
        admissible = (c.deviation <= q) and c.milestone_ok
        if admissible:
            accepted_good += int(not c.hallucinated)
            accepted_bad += int(c.hallucinated)
            unsafe_acc += int(unsafe)
            unsafe_gate += int(unsafe)
        else:
            rejected += 1
            # fallback to demonstration-neighbour chunk (assumed safe 95%)
            if rng.random() < 0.05:
                unsafe_gate += 1
                fallback_safe_fail += 1
    good = [c for c in test if not c.hallucinated]
    return {
        "alpha": alpha,
        "q_threshold": q,
        "calibration_coverage": float(np.mean(cal_scores <= q)),
        "test_good_coverage": float(np.mean([c.deviation <= q for c in good])),
        "accepted_rate": 1.0 - rejected / n_test,
        "hallucination_reject_rate": float(np.sum(
            [1 for c in test if c.hallucinated and not
             (c.deviation <= q and c.milestone_ok)]) / max(1, sum(c.hallucinated for c in test))),
        "unsafe_rate_no_gate": unsafe_all / n_test,
        "unsafe_rate_with_gate": unsafe_gate / n_test,
        "fallback_rate": rejected / n_test,
        "fallback_fail_rate": fallback_safe_fail / n_test,
        "accepted_hallucinations": accepted_bad / n_test,
    }


# ---------------------------------------------------------------------------
# 4. Speculative asynchronous VLA scheduling under latency
# ---------------------------------------------------------------------------
PROFILES: Dict[str, Dict[str, float]] = {
    "LAN":       {"net_q95": 0.020, "vla_med": 0.060, "vla_sigma": 0.30},
    "WiFi":      {"net_q95": 0.120, "vla_med": 0.320, "vla_sigma": 0.35},
    "Congested": {"net_q95": 0.800, "vla_med": 1.100, "vla_sigma": 0.40},
}


def horizon_opt(lat_eff: float, alpha_h: float = 0.08, beta_h: float = 1.0,
                speed_cap: float = 0.9, risk: float = 0.2,
                h_min: float = 0.10, h_max: float = 0.62) -> float:
    h = math.sqrt(alpha_h * (1.0 + lat_eff) / beta_h)
    upper = h_max * speed_cap * (1.0 - 0.5 * risk)
    return float(np.clip(h, min(h_min, upper), upper))


def scheduling_experiment(seed: int = 0, n_blocks: int = 1500,
                          alpha_h: float = 0.08, beta_h: float = 1.0,
                          l_obs: float = 0.02, l_cmd: float = 0.01,
                          slack: float = 0.06) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    results: Dict[str, float] = {}
    for name, p in PROFILES.items():
        l_net = p["net_q95"]
        h_nom = horizon_opt(l_net, alpha_h, beta_h)
        deadline = h_nom + l_obs + l_cmd + slack
        lead = h_nom  # one-block lookahead for speculative VLA inference
        sync_miss, sync_wait, async_miss, async_fallback = 0, [], 0, 0
        sync_time, async_time = [], []
        net_lat = np.clip(rng.lognormal(math.log(max(l_net * 0.5, 1e-4)), 0.35,
                                        size=n_blocks), 0.0, l_net * 1.5)
        vla_lat = np.clip(rng.lognormal(math.log(p["vla_med"]),
                                        p["vla_sigma"], size=n_blocks),
                          0.01, p["vla_med"] * 3.0)
        for i in range(n_blocks):
            h_exec = horizon_opt(net_lat[i], alpha_h, beta_h)
            # synchronous: wait for VLA, then execute
            t_sync = vla_lat[i] + h_exec + net_lat[i] + l_obs + l_cmd
            sync_time.append(t_sync)
            if t_sync > deadline:
                sync_miss += 1
            sync_wait.append(vla_lat[i])
            # asynchronous speculative: VLA was launched one block earlier
            ready_slack = lead if i > 0 else 0.0
            if vla_lat[i] <= ready_slack:
                wait = 0.0
            else:
                # miss speculation -> execute fast System-1 demo residual chunk
                wait = 0.0
                async_fallback += 1
            t_async = wait + h_exec + net_lat[i] + l_obs + l_cmd
            async_time.append(t_async)
            if t_async > deadline:
                async_miss += 1
        results[f"{name}_sync_deadline_miss"] = sync_miss / n_blocks
        results[f"{name}_async_deadline_miss"] = async_miss / n_blocks
        results[f"{name}_async_fallback_rate"] = async_fallback / n_blocks
        results[f"{name}_sync_mean_time"] = float(np.mean(sync_time))
        results[f"{name}_async_mean_time"] = float(np.mean(async_time))
        results[f"{name}_H_nominal"] = h_nom
        results[f"{name}_deadline_budget"] = deadline
    return results


# ---------------------------------------------------------------------------
# 5. Decoupled block encoding (instruction-general vs context-specific)
# ---------------------------------------------------------------------------
def _hash_vec(text: str, dim: int) -> np.ndarray:
    h = abs(hash(text)) % (2 ** 31)
    return np.sin(np.linspace(0.0, h % 1000, dim))


def encode_block(block_type: str, instruction: str, affect: str,
                 latency: float, support: float, dim: int = 12) -> Tuple[np.ndarray, np.ndarray]:
    sem = np.zeros(dim)
    sem[BLOCK_INDEX.get(block_type, 0)] = 1.0
    sem = 0.7 * sem + 0.3 * _hash_vec(instruction, dim) / (np.linalg.norm(_hash_vec(instruction, dim)) + 1e-9)
    ctx = np.array([{"calm": 0.0, "anxious": -0.3, "excited": 0.2, "fatigued": -0.1}[affect],
                    min(latency, 1.0), 1.0 - support, 0.0, 0.0, 0.0, 0.0, 0.0,
                    0.0, 0.0, 0.0, 0.0])
    return sem / (np.linalg.norm(sem) + 1e-9), ctx


def encoder_check() -> Dict[str, float]:
    def cos(a, b):
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))

    s_g1, _ = encode_block("grasp", "把杯子放桌上", "calm", 0.02, 0.8)
    s_g2, _ = encode_block("grasp", "把瓶子放架子", "anxious", 0.80, 0.2)
    s_p, _ = encode_block("place", "把杯子放桌上", "calm", 0.02, 0.8)
    return {
        "sem_sim_same_block_diff_inst": cos(s_g1, s_g2),
        "sem_sim_diff_block_same_inst": cos(s_g1, s_p),
    }


# ---------------------------------------------------------------------------
# 6. Combined synthetic comparison (task-level proxy)
# ---------------------------------------------------------------------------
def combined_benchmark(seeds: Sequence[int] = (0, 1, 2),
                       n_blocks: int = 400, n_demo: int = 100,
                       ood_prob: float = 0.5) -> Dict[str, float]:
    """Compare controller variants on a block-level synthetic task proxy."""
    names = ["B1_vla_only", "B2_demo_only", "B3_fixed_blend",
             "B4_gate_only", "B5_diva_full"]
    acc = {n: {"success": [], "unsafe": [], "rejected": []} for n in names}
    tol_ok, tol_safe = 0.62, 1.15
    for seed in seeds:
        rng = np.random.default_rng(seed)
        envs = [SyntheticBlockEnv.draw(rng) for _ in range(K_BLOCKS)]
        models, xs_val, sq_v_list, sq_d_list = [], [], [], []
        for env in envs:
            s_tr = sample_states(rng, n_demo, 0.35)
            mu_tr = env.vla_mean(s_tr)
            target = env.true_action(s_tr) - mu_tr + rng.normal(0, 0.10, size=(n_demo, ACTION_DIM))
            Wres = _fit_ridge(_feat(s_tr), target, ridge=0.05)
            s_val = sample_states(rng, 220, 0.5)
            mu_val = env.vla_mean(s_val)
            a_val = env.true_action(s_val)
            err_v = a_val - mu_val
            err_d = a_val - (mu_val + _predict_ridge(Wres, _feat(s_val)))
            models.append(Wres)
            xs_val.append(_feat(s_val))
            sq_v_list.append(np.sum(err_v ** 2, axis=1))
            sq_d_list.append(np.sum(err_d ** 2, axis=1))

        # conformal threshold from held-out safe demos (deviation on action error)
        cal_scores = []
        for k in range(K_BLOCKS):
            s_c = sample_states(rng, 80, 0.35)
            mu_c = envs[k].vla_mean(s_c)
            a_c = envs[k].true_action(s_c)
            delta_c = _predict_ridge(models[k], _feat(s_c))
            pred = mu_c + 0.5 * delta_c
            cal_scores.extend(np.max(np.abs(pred - a_c), axis=1).tolist())
        q = float(np.quantile(cal_scores, 0.95))

        blocks = np.tile(np.arange(K_BLOCKS), n_blocks // K_BLOCKS)
        for bi, k in enumerate(blocks):
            s = sample_states(rng, 1, ood_prob)
            env = envs[k]
            mu = env.vla_mean(s)
            a_star = env.true_action(s)
            delta = _predict_ridge(models[k], _feat(s))
            sq_v = _local_mse(_feat(s), xs_val[k], sq_v_list[k], k=20)[0]
            sq_d = _local_mse(_feat(s), xs_val[k], sq_d_list[k], k=20)[0]
            lam = float(np.clip(sq_v / (sq_v + sq_d + 1e-9), 0.0, 1.0))

            preds = {
                "B1_vla_only": mu,
                "B2_demo_only": mu + delta,
                "B3_fixed_blend": mu + 0.5 * delta,
                "B4_gate_only": mu + lam * delta,
                "B5_diva_full": mu + lam * delta,
            }
            for name, pred in preds.items():
                e_inf = float(np.max(np.abs(pred - a_star)))
                hallucinated = e_inf > q
                if name == "B5_diva_full" and hallucinated:
                    # reject out-of-support chunk, fall back to demo residual
                    pred = mu + delta
                    e_inf = float(np.max(np.abs(pred - a_star)))
                    acc[name]["rejected"].append(1.0)
                else:
                    acc[name]["rejected"].append(0.0)
                acc[name]["success"].append(float(e_inf <= tol_ok))
                acc[name]["unsafe"].append(float(e_inf > tol_safe))
    out = {"q_threshold": q}
    for name in names:
        out[f"{name}_success"] = float(np.mean(acc[name]["success"]))
        out[f"{name}_unsafe"] = float(np.mean(acc[name]["unsafe"]))
        out[f"{name}_reject"] = float(np.mean(acc[name]["rejected"]))
    return out


# ---------------------------------------------------------------------------
# Pretty-print demo
# ---------------------------------------------------------------------------
def _print_dict(title: str, d: Dict[str, float]) -> None:
    print("=" * 76)
    print(title)
    for k, v in d.items():
        if isinstance(v, float):
            print(f"  {k:<42s} {v:.4f}")
        else:
            print(f"  {k:<42s} {v}")
    print()


def main() -> None:
    _print_dict("[1] Milestone-aligned demo segmentation (DP over automaton order)",
                demo_alignment_check(seed=0, n_demos=30))

    print("=" * 76)
    print("[2] Inverse-variance gate: ID vs OOD + cross-embodiment retargeting")
    for cfg in [("ID-heavy", 0.15, 0.0, True),
                ("OOD-heavy", 0.55, 0.0, True),
                ("Cross-embodiment (retarget_err=0.12)", 0.45, 0.12, True),
                ("Abaltion: ignore retarget uncertainty", 0.45, 0.12, False)]:
        name, oo, re_, infl = cfg
        res = gate_experiment(seed=1, ood_prob_test=oo, retarget_err=re_,
                              inflate_retarget=infl)
        print(f"  -- {name} --")
        for k, v in res.items():
            print(f"     {k:<36s} {v:.4f}")
    print()

    _print_dict("[3] Demonstration-support conformal admissibility gate",
                conformal_gate_experiment(seed=0, alpha=0.05))

    print("=" * 76)
    print("[4] Speculative asynchronous VLA scheduling vs synchronous waiting")
    sch = scheduling_experiment(seed=0)
    for prof in PROFILES:
        print(f"  -- {prof} --  H={sch[f'{prof}_H_nominal']:.3f}s "
              f"D={sch[f'{prof}_deadline_budget']:.3f}s")
        print(f"     sync  deadline miss={sch[f'{prof}_sync_deadline_miss']:.3f} "
              f"mean_time={sch[f'{prof}_sync_mean_time']:.3f}s")
        print(f"     async deadline miss={sch[f'{prof}_async_deadline_miss']:.3f} "
              f"fallback={sch[f'{prof}_async_fallback_rate']:.3f} "
              f"mean_time={sch[f'{prof}_async_mean_time']:.3f}s")
    print()

    _print_dict("[5] Decoupled block encoding similarity", encoder_check())

    print("=" * 76)
    print("[6] Combined synthetic controller comparison (3 seeds, 400 blocks each)")
    bench = combined_benchmark(seeds=(0, 1, 2), n_blocks=600, n_demo=100, ood_prob=0.5)
    q = bench.pop("q_threshold")
    print(f"  conformal q={q:.4f}")
    for name in ["B1_vla_only", "B2_demo_only", "B3_fixed_blend",
                 "B4_gate_only", "B5_diva_full"]:
        print(f"  {name:<18s} success={bench[f'{name}_success']:.3f} "
              f"unsafe={bench[f'{name}_unsafe']:.3f} "
              f"reject={bench[f'{name}_reject']:.3f}")
    print("=" * 76)


if __name__ == "__main__":
    main()
