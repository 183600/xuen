#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HECAT-Stack v1 — Harmonic-gear-inspired Elastic Calibration + Competition Allocation.
(UniBot-V1 synthetic mechanism self-check; NOT a real-robot result)

本轮灵感词：竞赛策略 / 谐波减速器
Part 1  弹性传动本体感知：用关节指令-测量残差（无 F/T、无电流）做接触/过载判定与
        传动刚度/回差标定自检（G1 实为两级行星减速器，谐波传动文献提供合规/迟滞/
        运动误差建模先例；行星还多一层回差）。
Part 2  竞赛策略：在有限单任务测试槽预算下，按 VOI + 任务特征分层先验分配验证预算，
        并逐任务决定是否启用新机制（官方指标：平均成功率 > 平均步骤分 > 提交日期）。
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple

# ============================================================================
# Part 1: elastic geared joint residual -> contact detection & calibration
# ============================================================================

# true transmission parameters (radian/torque normalized units)
K_TRUE = 45.0          # effective torsional stiffness (torque per rad)
K_NOM = 60.0           # nominal / nameplate stiffness (33% mismatch, honest)
B_BACKLASH = 0.012     # tanh-smoothed backlash/hysteresis offset (rad)
F_COUL = 0.25          # Coulomb friction torque
F_VISC = 0.06          # viscous friction
G_AMP1 = 2.0           # gravity-like load amplitude
KIN_AMP = 0.006        # periodic kinematic error amplitude (rad)
NOISE_SIG = 0.003      # output-side encoder noise (rad)
DT = 1.0


def gravity_torque(q: float) -> float:
    return G_AMP1 * np.cos(q) + 0.5 * np.sin(q)


def true_residual(u: float, q_prev: float, v: float, extra_tau: float = 0.0,
                  rng: np.random.Generator | None = None,
                  drift: float = 0.0) -> float:
    """r = u - q_meas (what a policy can compute from joint action & state)."""
    tau = (gravity_torque(q_prev) + F_COUL * np.tanh(v / 0.08)
           + F_VISC * v) * (1.0 + drift) + extra_tau
    r = (B_BACKLASH * np.tanh(v / 0.4)
         + tau / K_TRUE
         + KIN_AMP * np.sin(8.0 * u)
         + (0.0 if rng is None else rng.normal(0.0, NOISE_SIG)))
    return float(r)


def features(u: float, q_prev: float, v: float) -> np.ndarray:
    return np.array([
        1.0,
        np.tanh(v / 0.4),
        np.tanh(v / 0.08),
        v,
        gravity_torque(q_prev),
        np.sin(8.0 * u),
        np.cos(8.0 * u),
    ])


def calibrate_residual_model(n_steps: int = 1600, seed: int = 7) -> Tuple[np.ndarray, float, dict]:
    """Free-space excitation sweep: fit free-space residual model; identify 1/K."""
    rng = np.random.default_rng(seed)
    # smooth multi-frequency excitation covering velocity reversals & workspace
    t = np.arange(n_steps + 1)
    freqs = rng.uniform(0.015, 0.09, size=4)
    amps = rng.uniform(0.25, 0.9, size=4)
    u_traj = np.zeros(n_steps + 1)
    for f, a in zip(freqs, amps):
        u_traj += a * np.sin(rng.uniform(0, 6.28) + 2 * np.pi * f * t)
    u_traj = np.clip(u_traj, -1.6, 1.6)
    # add occasional sharper reversals to expose backlash direction
    for k in range(8, n_steps, 137):
        u_traj[k:k + 4] += rng.choice([-0.5, 0.5])

    X, y = [], []
    for i in range(1, n_steps + 1):
        u = u_traj[i]
        q_prev = u_traj[i - 1]
        v = (u - u_traj[i - 1]) / DT
        r = true_residual(u, q_prev, v, rng=rng)
        X.append(features(u, q_prev, v))
        y.append(r)
    X = np.array(X); y = np.array(y)
    # held-out split for conformal/quantile threshold
    n_fit = int(0.7 * len(y))
    beta, *_ = np.linalg.lstsq(X[:n_fit], y[:n_fit], rcond=None)
    pred = X @ beta
    r2 = 1.0 - np.sum((y[n_fit:] - pred[n_fit:]) ** 2) / np.sum(
        (y[n_fit:] - y[n_fit:].mean()) ** 2)
    beta_g = beta[4]
    k_hat = 1.0 / max(beta_g, 1e-9)
    # threshold: Empirical free-space |innovation| quantile (alpha=0.01 per-step)
    inno_cal = np.abs(y[n_fit:] - pred[n_fit:])
    theta = float(np.quantile(inno_cal, 0.99))
    info = {
        "beta": beta,
        "k_hat": float(k_hat),
        "k_nom": K_NOM,
        "k_true": K_TRUE,
        "r2_holdout": float(r2),
        "theta_99": theta,
        "cal_free_std": float(np.std(inno_cal)),
    }
    return beta, theta, info


@dataclass
class DetectorCfg:
    theta: float
    use_residual: bool = True
    use_gripper: bool = True
    confirm: int = 2


def run_residual_episode(beta: np.ndarray, theta: float, kind: str,
                         rng: np.random.Generator, cfg: DetectorCfg,
                         tau_scale: float = 1.0, drift: float = 0.0) -> dict:
    """kind in {insertion, grasp, collision, null}."""
    T = 60
    u_traj = np.zeros(T + 1)
    # small free-space motion before/away contact (most tasks are quasi-static)
    base = rng.uniform(-0.4, 0.4)
    for i in range(T + 1):
        u_traj[i] = base + 0.08 * np.sin(0.12 * i + rng.uniform(0, 6.28))
    t_c = int(rng.integers(16, 34))
    tau_max = float(rng.uniform(1.2, 2.4)) if kind == "insertion" else 1.6
    tau_max *= tau_scale
    tau_ramp = 0.28 * tau_scale
    grip_w = 0.90 if kind != "insertion" else 0.16   # insertion gripper already closed
    grip_open = np.full(T, grip_w)
    if kind == "grasp":
        grip_w = rng.uniform(0.85, 1.0)
        grip_open[:] = grip_w
        grip_open[t_c:] = 0.15
    if kind == "insertion":
        grip_open[:] = 0.16
    if kind == "null":
        grip_open[:] = 0.90

    true_events = []
    e_series = np.zeros(T)
    q_prev = u_traj[0]
    contact_tau = 0.0
    for i in range(T):
        u = u_traj[i]
        v = (u - u_traj[max(0, i - 1)]) / DT
        # contact torque
        if kind == "insertion" and i >= t_c:
            contact_tau = min(tau_max, contact_tau + tau_ramp)
            if i == t_c:
                true_events.append(("CONTACT", i))
        elif kind == "grasp":
            contact_tau = (1.6 * tau_scale) if i >= t_c else 0.0
            if i == t_c:
                true_events.append(("CONTACT", i))
        elif kind == "collision" and t_c <= i < t_c + 5:
            contact_tau = 2.0 * tau_scale
            if i == t_c:
                true_events.append(("CONTACT", i))
        else:
            contact_tau = 0.0
        r = true_residual(u, q_prev, v, extra_tau=contact_tau, rng=rng,
                          drift=drift)
        phi = features(u, q_prev, v)
        e = r - float(beta @ phi)
        e_series[i] = e
        q_prev = u - r
    return {
        "kind": kind, "e": e_series, "grip": grip_open,
        "true_events": true_events, "t_c": t_c if kind != "null" else -1,
        "tau_max": tau_max,
    }


def detect_on_series(ep: dict, theta: float, cfg: DetectorCfg) -> dict:
    T = len(ep["e"])
    det_res = []
    det_grip = []
    det_fused = []
    # residual detector: |innovation| > theta for `confirm` consecutive steps
    cnt = 0
    for i in range(T):
        if abs(ep["e"][i]) > theta:
            cnt += 1
        else:
            cnt = 0
        if cnt >= cfg.confirm:
            det_res.append(i); cnt = -10**9
    # gripper detector: abrupt width change > 0.35 in 2 steps
    for i in range(2, T):
        if abs(ep["grip"][i] - ep["grip"][i - 2]) > 0.35:
            det_grip.append(i)
    # fused: report first of residual/gripper, debounced (>=3 steps apart)
    cand = sorted(set(det_res + det_grip))
    last = -99
    for i in cand:
        if i - last >= 3:
            det_fused.append(i); last = i
    return {"res": det_res, "grip": det_grip, "fused": det_fused}


def eval_part1(n_eps_per_kind: int = 120, seed: int = 11) -> dict:
    beta, theta, cinfo = calibrate_residual_model(seed=seed)
    rng = np.random.default_rng(seed + 1)
    kinds = ["insertion", "grasp", "collision", "null"]
    metrics: Dict[str, Dict[str, float]] = {}
    for det_name, key in [("residual", "res"), ("gripper", "grip"), ("fused", "fused")]:
        tp = fn = fp = 0
        delays = []
        for kind in kinds:
            for _ in range(n_eps_per_kind):
                ep = run_residual_episode(beta, theta, kind, rng,
                                          DetectorCfg(theta=theta))
                dets = detect_on_series(ep, theta, DetectorCfg(theta=theta))[key]
                if kind == "null":
                    fp += len(dets)
                    continue
                t_c = ep["t_c"]
                # true contact window = from t_c onward (for collision, 5 steps)
                hit = [d for d in dets if t_c <= d <= t_c + 10]
                if hit:
                    tp += 1; delays.append(hit[0] - t_c)
                else:
                    fn += 1
                # detections before contact = false positives (after onset not counted FP)
                fp += sum(1 for d in dets if d < t_c)
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        metrics[det_name] = {
            "precision": prec, "recall": rec,
            "fp_per_null_ep": fp / max(1, n_eps_per_kind),
            "mean_delay": float(np.mean(delays)) if delays else float("nan"),
        }
    # insertion-only recall (where gripper carries no signature)
    ins = {}
    for det_name, key in [("residual", "res"), ("gripper", "grip")]:
        hit = 0
        tot = 0
        for _ in range(n_eps_per_kind):
            ep = run_residual_episode(beta, theta, "insertion", rng,
                                      DetectorCfg(theta=theta))
            dets = detect_on_series(ep, theta, DetectorCfg(theta=theta))[key]
            tot += 1
            hit += any(ep["t_c"] <= d <= ep["t_c"] + 10 for d in dets)
        ins[det_name] = hit / max(1, tot)
    # torque proxy error: nominal K vs identified K on sustained insertion contact
    err_nom, err_hat = [], []
    for _ in range(60):
        ep = run_residual_episode(beta, theta, "insertion", rng,
                                  DetectorCfg(theta=theta))
        # truth tau_max approximated as contact torque at end; compare residual increment
        i0 = ep["t_c"] - 1
        i1 = len(ep["e"]) - 1
        inc = float(np.mean(ep["e"][i1 - 2:i1 + 1]))
        tau_true = ep["tau_max"]
        err_nom.append(abs(K_NOM * inc - tau_true) / tau_true)
        err_hat.append(abs(cinfo["k_hat"] * inc - tau_true) / tau_true)
    # stress: light contacts (tau_scale=0.35; ~0.4-0.8 torque units)
    hit = 0
    delays = []
    for _ in range(n_eps_per_kind):
        ep = run_residual_episode(beta, theta, "insertion", rng,
                                  DetectorCfg(theta=theta), tau_scale=0.35)
        dets = detect_on_series(ep, theta, DetectorCfg(theta=theta))["res"]
        ok = [d for d in dets if ep["t_c"] <= d <= ep["t_c"] + 10]
        hit += bool(ok)
        if ok:
            delays.append(ok[0] - ep["t_c"])
    # drift stress: 15% load/stiffness drift after calibration; null episodes
    drift_fp = 0
    drift_detected = 0
    for _ in range(n_eps_per_kind):
        ep = run_residual_episode(beta, theta, "null", rng,
                                  DetectorCfg(theta=theta), drift=0.15)
        dets = detect_on_series(ep, theta, DetectorCfg(theta=theta))["res"]
        drift_fp += len(dets)
        # calibration monitor: window-mean innovation shift > 4*sigma/sqrt(60)
        mon = abs(float(np.mean(ep["e"]))) > 4.0 * cinfo["cal_free_std"] / np.sqrt(60)
        drift_detected += int(mon)
    return {
        "cal": cinfo, "theta": theta, "metrics": metrics,
        "insertion_recall": ins,
        "light_contact_recall": hit / max(1, n_eps_per_kind),
        "light_contact_delay": float(np.mean(delays)) if delays else float("nan"),
        "torque_err_nominal": float(np.mean(err_nom)),
        "torque_err_identified": float(np.mean(err_hat)),
        "drift_fp_per_ep": drift_fp / max(1, n_eps_per_kind),
        "drift_detect_rate": drift_detected / max(1, n_eps_per_kind),
    }


# ============================================================================
# Part 2: competition strategy — active validation budget allocation
# ============================================================================

@dataclass
class CompCfg:
    n_tasks: int = 32
    budget: int = 48
    n_worlds: int = 100
    seed: int = 2026


def make_world(rng: np.random.Generator, n_tasks: int = 32) -> dict:
    # baseline success ~ Beta(2,5): mean 0.286 (premise: top <30%)
    p0 = rng.beta(2.0, 5.0, size=n_tasks)
    # task features: contact-richness prior (known from task semantics)
    c = np.array([
        0.9, 0.8, 0.3, 0.2, 0.85, 0.95, 0.95, 0.95,
        0.9, 0.75, 0.4, 0.35, 0.3, 0.65, 0.55, 0.25,
        0.15, 0.2, 0.9, 0.85, 0.8, 0.1, 0.2, 0.3,
        0.6, 0.5, 0.25, 0.4, 0.7, 0.2, 0.35, 0.15,
    ])[:n_tasks]
    # true per-task effect of elastic-contact layer: contact-rich tasks benefit;
    # small random heterogeneity, occasionally harmful (-)
    delta = 0.32 * c + rng.normal(0.0, 0.18, size=n_tasks) - 0.02
    delta = np.clip(delta, -0.20, 0.55)
    return {"p0": p0, "c": c, "delta": delta}


SIGMA_OBS = 0.20          # one validation batch = 10-run A/B scale (assumed sd)
PRIOR_VAR = 0.15 ** 2


def run_strategy(world: dict, cfg: CompCfg, strategy: str,
                 rng: np.random.Generator, enable_thresh: float = 0.0) -> dict:
    n = cfg.n_tasks
    c = world["c"]; p0 = world["p0"]; delta_true = world["delta"]
    hierarchical = strategy in ("uniform_hier", "voi_hier", "voi_hier_risk", "comp")
    # posterior for delta_i ~ Normal(mu_i, var_i)
    if hierarchical:
        mu = 0.10 * c + 0.0
        var = np.full(n, PRIOR_VAR)
    else:
        mu = np.zeros(n)
        var = np.full(n, 0.25 ** 2)
    n_tested = np.zeros(n, dtype=int)
    obs_y: List[List[float]] = [[] for _ in range(n)]
    slot_history = []
    s2 = SIGMA_OBS ** 2

    def hier_refit():
        # ridge regression of observed task means on [1, c_i]; shrink each task
        # posterior towards the feature prior (partial pooling across 32 tasks)
        X = []; Y = []; W = []
        for i in range(n):
            if obs_y[i]:
                X.append([1.0, c[i]])
                Y.append(float(np.mean(obs_y[i])))
                W.append(float(len(obs_y[i])))
        if len(X) >= 4:
            Xs = np.array(X); Ys = np.array(Y); Ws = np.array(W)
            Xw = Xs * np.sqrt(Ws)[:, None]
            yw = Ys * np.sqrt(Ws)
            ridge = np.diag([1e-2, 1e-2])
            coef = np.linalg.solve(Xw.T @ Xw + ridge, Xw.T @ yw)
            a0, a1 = float(coef[0]), float(coef[1])
        else:
            a0, a1 = 0.0, 0.10
        for i in range(n):
            k = len(obs_y[i])
            prior_mean = a0 + a1 * c[i]
            post_var = 1.0 / (1.0 / PRIOR_VAR + k / s2)
            post_mean = post_var * (prior_mean / PRIOR_VAR
                                    + (sum(obs_y[i]) / s2 if k else 0.0))
            mu[i] = post_mean
            var[i] = post_var

    def flat_update(i: int, y: float):
        # flat prior per task, conjugate Gaussian update
        prior_var = 0.25 ** 2
        post_var = 1.0 / (1.0 / prior_var + 1.0 / s2)
        post_mean = post_var * (mu[i] / prior_var + y / s2)
        mu[i] = post_mean
        var[i] = post_var

    for t in range(cfg.budget):
        if strategy in ("uniform", "uniform_hier"):
            i = t % n
        elif strategy == "random":
            i = int(rng.integers(0, n))
        elif strategy == "comp" and t < n:
            # coverage warm-up: one validation batch per task (official average
            # weights every task equally; avoids blind spots)
            i = t
        elif strategy in ("voi_flat", "voi_hier", "voi_hier_risk", "comp"):
            # Gaussian VOI for binary enable/disable decision:
            # E[max(0, posterior_mean_after)] - max(0, current_mean)
            post_var = var * s2 / (var + s2)
            var_mprime = var - post_var
            sig = np.sqrt(np.maximum(var_mprime, 1e-12))
            z = mu / sig
            from math import erf, sqrt
            Phi = 0.5 * (1.0 + np.vectorize(erf)(z / sqrt(2.0)))
            phi = np.exp(-0.5 * z ** 2) / np.sqrt(2 * np.pi)
            voi = (mu * Phi + sig * phi) - np.maximum(mu, 0.0)
            if strategy == "comp":
                # competition leverage: contact-rich prior + headroom; official
                # metric weights all tasks equally, so leverage is prior signal
                voi = voi * (0.5 + c)
            i = int(np.argmax(voi))
        else:
            raise ValueError(strategy)
        # simulate one paired A/B validation slot on task i (2 arms x 1 run)
        p_i = float(np.clip(p0[i], 0.02, 0.98))
        p_t = float(np.clip(p0[i] + delta_true[i], 0.01, 0.99))
        # each validation slot = paired A/B with n=2 runs per arm
        y = float(np.mean(rng.random(2) < p_t) - np.mean(rng.random(2) < p_i))
        n_tested[i] += 1
        obs_y[i].append(y)
        slot_history.append(i)
        if hierarchical:
            hier_refit()
        else:
            flat_update(i, y)

    # decision: enable new layer on task i if posterior mean exceeds risk threshold
    sigma = np.sqrt(var)
    enable = mu > enable_thresh * sigma + 1e-9
    true_success = float(np.mean(p0 + enable * delta_true))
    p0_mean = float(np.mean(p0))
    q_true = float(np.mean(25.0 + 75.0 * np.clip(p0 + enable * delta_true, 0, 1)))
    q0 = float(np.mean(25.0 + 75.0 * p0))
    bad_enable = int(np.sum(enable & (delta_true < 0)))
    tested_pos = int(np.sum(n_tested > 0))
    slots_on_good = int(np.sum([delta_true[j] > 0.05 for j in slot_history]))
    return {
        "success": true_success, "p0": p0_mean,
        "step_score": q_true, "step_score0": q0,
        "bad_enable": bad_enable, "tested_tasks": tested_pos,
        "slots_on_good": slots_on_good,
        "oracle_success": float(np.mean(p0 + np.maximum(delta_true, 0.0))),
        "mean_tests_per_task": float(np.mean(n_tested)),
    }


def eval_part2(cfg: CompCfg) -> dict:
    strategies = ["uniform", "uniform_hier", "random", "voi_flat",
                  "voi_hier", "voi_hier_risk", "comp"]
    # pre-generate worlds so every strategy sees the same 100 worlds
    rng_w = np.random.default_rng(cfg.seed)
    worlds = [make_world(rng_w, cfg.n_tasks) for _ in range(cfg.n_worlds)]
    agg: Dict[str, List[Dict[str, float]]] = {s: [] for s in strategies}
    for w in range(cfg.n_worlds):
        world = worlds[w]
        for si, s in enumerate(strategies):
            rng = np.random.default_rng(cfg.seed + 1000 * w + 37 * si)
            thresh = 0.5 if s in ("voi_hier_risk", "comp") else 0.0
            r = run_strategy(world, cfg, s, rng, enable_thresh=thresh)
            agg[s].append(r)
    out = {}
    for s in strategies:
        rows = agg[s]
        out[s] = {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}
    oracle_q = []
    p0_q = []
    for world in worlds:
        p_or = world["p0"] + np.maximum(world["delta"], 0.0)
        oracle_q.append(float(np.mean(25.0 + 75.0 * np.clip(p_or, 0, 1))))
        p0_q.append(float(np.mean(25.0 + 75.0 * np.clip(world["p0"], 0, 1))))
    # risk-gate threshold sweep for HECAT (competition strategy ablates bad enables)
    for th in (0.0, 0.5, 1.0):
        vals = []
        for w in range(cfg.n_worlds):
            rng = np.random.default_rng(cfg.seed + 1000 * w + 99)
            vals.append(run_strategy(worlds[w], cfg, "comp", rng,
                                     enable_thresh=th))
        out[f"comp_th_{th}"] = {
            k: float(np.mean([r[k] for r in vals]))
            for k in ("success", "step_score", "bad_enable")
        }
    rows = agg["uniform"]
    out["oracle"] = {
        "success": float(np.mean([r["oracle_success"] for r in rows])),
        "step_score": float(np.mean(oracle_q)),
    }
    out["baseline"] = {
        "success": float(np.mean([r["p0"] for r in rows])),
        "step_score": float(np.mean(p0_q)),
    }
    return out


def main() -> None:
    print("=" * 80)
    print("HECAT-Stack v1 — 谐波/齿轮弹性本体感知 + 竞赛策略 合成机制自检")
    print("=" * 80)
    p1 = eval_part1()
    c = p1["cal"]
    print("\n[Part 1] 关节残差标定（无 F/T、无电流；仅 command - measured）")
    print(f"  真刚度 K_true={c['k_true']:.1f}, 名义 K_nom={c['k_nom']:.1f}, "
          f"标定辨识 K_hat={c['k_hat']:.2f} (相对误差 "
          f"{abs(c['k_hat']-c['k_true'])/c['k_true']:.1%})")
    print(f"  回差系数 b_hat={c['beta'][1]:.4f} (真 {0.012:.4f})")
    print(f"  自由空间残差模型 holdout R^2={c['r2_holdout']:.3f}, "
          f"阈值 θ(99%|innov|)={p1['theta']:.4f} rad")
    print("  接触检测（insertion/grasp/collision 各120回合 + null 120回合）:")
    for k in ("residual", "gripper", "fused"):
        m = p1["metrics"][k]
        print(f"    {k:<9s} P={m['precision']:.2f} R={m['recall']:.2f} "
              f"null_FP/ep={m['fp_per_null_ep']:.2f} "
              f"delay={m['mean_delay']:.2f}步")
    print(f"  insertion-only 召回: residual={p1['insertion_recall']['residual']:.2f}, "
          f"gripper={p1['insertion_recall']['gripper']:.2f}")
    print(f"  轻接触压力测试(0.35x): residual 召回={p1['light_contact_recall']:.2f}, "
          f"平均延迟={p1['light_contact_delay']:.2f}步")
    print(f"  标定漂移压力测试(+15%负载/刚度): null_FP/ep="
          f"{p1['drift_fp_per_ep']:.2f}, 校准监视器检出率="
          f"{p1['drift_detect_rate']:.1%}")
    print(f"  接触力矩代理相对误差: K_nom={p1['torque_err_nominal']:.1%} -> "
          f"K_hat={p1['torque_err_identified']:.1%}")

    cfg = CompCfg()
    p2 = eval_part2(cfg)
    print(f"\n[Part 2] 竞赛策略：32任务 × {cfg.budget} 验证槽预算, "
          f"{cfg.n_worlds} 个模拟世界")
    print("  策略              真平均成功率  步骤分  坏启用数  覆盖任务  好任务槽占比")
    order = ["uniform", "uniform_hier", "random", "voi_flat",
             "voi_hier", "voi_hier_risk", "comp"]
    labels = {
        "uniform": "均匀(无分层)", "uniform_hier": "均匀+分层先验",
        "random": "随机(无分层)", "voi_flat": "VOI(无分层)",
        "voi_hier": "VOI+分层先验", "voi_hier_risk": "VOI+分层+风险门",
        "comp": "HECAT(竞赛策略)",
    }
    base = p2["baseline"]
    for s in order:
        r = p2[s]
        print(f"  {labels[s]:<18s} {r['success']:6.1%}   "
              f"{r['step_score']:5.1f}   {r['bad_enable']:5.2f}   "
              f"{r['tested_tasks']:5.1f}   "
              f"{r['slots_on_good']/max(1,cfg.budget):6.1%}")
    print(f"  基线(不启用)         {base['success']:6.1%}   {base['step_score']:5.1f}")
    print(f"  Oracle(已知Δ)        {p2['oracle']['success']:6.1%}   "
          f"{p2['oracle']['step_score']:5.1f}")
    print("\n[Part 2b] HECAT 风险门阈值消融（κ: 启用需 μ_i > κ σ_i）")
    for th in (0.0, 0.5, 1.0):
        r = p2[f"comp_th_{th}"]
        print(f"  κ={th:.1f}: 成功率={r['success']:.1%}, "
              f"步骤分={r['step_score']:.1f}, 坏启用数={r['bad_enable']:.2f}")
    # capture fraction
    gain = p2["oracle"]["success"] - base["success"]
    for s in order:
        cap = (p2[s]["success"] - base["success"]) / max(gain, 1e-9)
        print(f"    {labels[s]:<18s} 捕获 Oracle 增益 {cap:5.1%}")
    print("=" * 80)


if __name__ == "__main__":
    main()
