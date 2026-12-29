"""UXCS-EMBC: User-eXperience & Competition-Strategy aware Embodied Controller.

A compact, self-contained simulation artifact for the idea chapter:
- UX state / chance-constrained UX debt (Definition 1, 6)
- Competition scoring, rank-sensitive risk attitude (Definitions 2-4)
- Receding-horizon chunk-mode planning with UX recovery (Definitions 4-5)
- Baselines & ablations (score-greedy, fixed modes, UX-only, no scoreboard)
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Dict, List, Optional, Tuple
import math
import numpy as np

# ------------------------- UX state & interaction -------------------------

@dataclass
class UXState:
    engagement: float = 0.70
    patience: float = 0.80
    confusion: float = 0.20
    trust: float = 0.70
    debt: float = 0.0

    def observe_outcome(self, success: bool, latency: float = 0.0) -> None:
        if success:
            self.trust = min(1.0, self.trust + 0.02)
            self.confusion = max(0.0, self.confusion - 0.01)
        else:
            self.trust = max(0.0, self.trust - 0.06)
            self.confusion = min(1.0, self.confusion + 0.05)
        self.patience = max(0.0, self.patience - 0.005 * (1.0 + latency))

    def add_debt(self, d: float) -> None:
        self.debt += d

    def recover(self, r: float) -> None:
        self.debt = max(0.0, self.debt - r)


@dataclass
class InteractionPolicy:
    recover_amount: float = 0.10
    recover_time: float = 1.5
    margin: float = 0.01
    beta_risk: float = 1.0

    def conservative_ux(self, p: float, ux_ok: float, ux_fail: float) -> float:
        mu = p * ux_ok + (1.0 - p) * ux_fail
        var = p * (ux_ok - mu) ** 2 + (1.0 - p) * (ux_fail - mu) ** 2
        return mu + self.beta_risk * math.sqrt(max(var, 0.0))

    def should_recover(self, debt: float, next_ux_est: float, b_max: float,
                       time_left: float, mode_min_time: float) -> bool:
        return (debt + next_ux_est > b_max - self.margin
                and debt > 1e-9
                and time_left >= self.recover_time + mode_min_time)

    def decide(self, ux: UXState, time_left: float, chunk_time: float,
               latency: float, risk: float, b_max: float) -> str:
        if self.should_recover(ux.debt, 0.04, b_max, time_left, chunk_time):
            return "RECOVER_OR_ANNOUNCE"
        if ux.confusion > 0.55 and risk > 0.45 and time_left >= chunk_time + 2.0 + latency:
            return "ASK"
        if ux.trust < 0.45 or latency > 0.5:
            return "ANNOUNCE_THEN_ACT"
        return "ACT"


# ------------------------- Competition modes & model -------------------------

@dataclass
class Mode:
    name: str
    p: float
    mu: float
    sd: float
    fail_score: float
    t_ok: float
    t_fail: float
    ux_ok: float
    ux_fail: float


MODES: Dict[str, Mode] = {
    "safe":     Mode("safe",     0.95, 13.5, 1.5, -1.0, 5.2, 6.0, 0.015, 0.06),
    "standard": Mode("standard", 0.85, 17.5, 3.5, -2.0, 6.2, 7.2, 0.050, 0.14),
    "showy":    Mode("showy",    0.62, 31.0, 9.0, -8.0, 7.2, 9.5, 0.115, 0.30),
}
STAGES: List[str] = ["approach", "grasp", "carry", "place", "handoff"]
DIFF: List[float] = [1.0, 0.98, 0.97, 0.94, 0.90]

T_BUDGET = 50.0
B_MAX = 0.58
W_UX = 12.0
OPP_PRIOR_MU = 66.0
OPP_PRIOR_SD = 14.0
OPP_OBS_SD = 6.0


def ux_bonus(u: float, b_max: float = B_MAX, w: float = W_UX) -> float:
    return w * max(0.0, 1.0 - min(u, b_max) / b_max)


def stage_stats(mode: Mode, stage_idx: int, policy: InteractionPolicy):
    p = max(0.05, min(0.99, mode.p * DIFF[stage_idx]))
    mu = p * mode.mu + (1.0 - p) * mode.fail_score
    var = p * (mode.sd ** 2 + mode.mu ** 2) + (1.0 - p) * (mode.fail_score ** 2) - mu ** 2
    t = p * mode.t_ok + (1.0 - p) * mode.t_fail
    ux = policy.conservative_ux(p, mode.ux_ok, mode.ux_fail)
    return p, mu, max(var, 0.0), t, ux


def eval_sequence(seq: Tuple[str, ...], start_stage: int, time_left: float,
                  ux_debt: float, b_max: float, policy: InteractionPolicy,
                  allow_recover: bool):
    M = V = T = U = 0.0
    for k, mname in enumerate(seq):
        _, mu, var, t, ux = stage_stats(MODES[mname], start_stage + k, policy)
        M += mu; V += var; T += t; U += ux
    n_rec = 0
    final_debt = ux_debt + U
    if allow_recover:
        target = b_max - policy.margin
        if final_debt > target:
            needed = final_debt - target
            n_rec = int(math.ceil(needed / policy.recover_amount))
            T += n_rec * policy.recover_time
            final_debt = max(0.0, final_debt - n_rec * policy.recover_amount)
    return dict(M=M, V=V, T=T, U_total=final_debt, n_rec=n_rec,
                feasible=T <= time_left + 1e-9)


def posterior_opponent(o_hat: float, prior_mu: float = OPP_PRIOR_MU,
                       prior_sd: float = OPP_PRIOR_SD,
                       obs_sd: float = OPP_OBS_SD) -> Tuple[float, float]:
    var = 1.0 / (1.0 / prior_sd ** 2 + 1.0 / obs_sd ** 2)
    mean = var * (prior_mu / prior_sd ** 2 + o_hat / obs_sd ** 2)
    return mean, math.sqrt(var)


def rank_win_prob(mean_score: float, var_score: float,
                  opp_mean: float, opp_sd: float) -> float:
    sd = math.sqrt(max(var_score, 0.0) + opp_sd ** 2 + 1e-12)
    return 0.5 * (1.0 + math.erf((mean_score - opp_mean) / (sd * math.sqrt(2.0))))


def plan(remaining: int, time_left: float, ux_debt: float, score_so_far: float,
         objective: str, opp_mean: float, opp_sd: float,
         policy: InteractionPolicy, allow_recover: bool = True):
    names = list(MODES.keys())
    start_stage = len(STAGES) - remaining
    best = None
    for seq in product(names, repeat=remaining):
        st = eval_sequence(seq, start_stage, time_left, ux_debt, B_MAX,
                           policy, allow_recover)
        if not st["feasible"]:
            continue
        bonus = ux_bonus(st["U_total"])
        official_mean = score_so_far + st["M"] + bonus
        if objective == "expected_task":
            val = st["M"]
        elif objective == "expected_official":
            val = official_mean
        elif objective == "ux_only":
            val = -st["U_total"] - 0.001 * st["T"]
        elif objective == "rank":
            val = rank_win_prob(official_mean, st["V"], opp_mean, opp_sd)
        else:
            raise ValueError(objective)
        if best is None or val > best[0]:
            best = (val, seq, st)
    if best is None:
        seq = tuple(["safe"] * remaining)
        st = eval_sequence(seq, start_stage, time_left, ux_debt, B_MAX,
                           policy, False)
        return 0.0, seq, st
    return best


def run_episode(rng: np.random.Generator, objective: str = "rank",
                recovery: bool = True, fixed_mode: Optional[str] = None,
                use_scoreboard: bool = True, t_budget: float = T_BUDGET,
                policy: Optional[InteractionPolicy] = None) -> Dict[str, float]:
    policy = policy or InteractionPolicy()
    ux = UXState()
    o_true = rng.normal(OPP_PRIOR_MU, OPP_PRIOR_SD)
    o_hat = o_true + rng.normal(0.0, OPP_OBS_SD)
    o_mean, o_sd = (posterior_opponent(o_hat) if use_scoreboard
                    else (OPP_PRIOR_MU, OPP_PRIOR_SD))
    score = 0.0; time_used = 0.0; n_rec = 0; peak_debt = 0.0
    planned: Optional[List[str]] = None
    for si in range(len(STAGES)):
        remaining = len(STAGES) - si
        time_left = t_budget - time_used
        if fixed_mode is not None:
            mname = fixed_mode
        else:
            _, seq, _ = plan(remaining, time_left, ux.debt, score, objective,
                             o_mean, o_sd, policy, allow_recover=recovery)
            planned = list(seq)
            mname = planned[0]
        mode = MODES[mname]
        p, _mu, _var, _t_exp, ux_est = stage_stats(mode, si, policy)
        if recovery:
            while policy.should_recover(ux.debt, ux_est, B_MAX, time_left,
                                        min(mode.t_ok, mode.t_fail)):
                ux.recover(policy.recover_amount)
                time_used += policy.recover_time
                time_left = t_budget - time_used
                n_rec += 1
        if time_used + min(mode.t_ok, mode.t_fail) > t_budget:
            break
        ok = rng.random() < p
        if ok:
            sc = max(0.0, rng.normal(mode.mu, mode.sd))
            dt, dux = mode.t_ok, mode.ux_ok
        else:
            sc, dt, dux = mode.fail_score, mode.t_fail, mode.ux_fail
        score += sc; time_used += dt; ux.add_debt(dux)
        ux.observe_outcome(ok, dt)
        peak_debt = max(peak_debt, ux.debt)
        if planned:
            planned.pop(0)
    official = score + ux_bonus(ux.debt)
    win = 1.0 if official > o_true else 0.0
    return dict(win=win, official=official, score=score, ux_debt=ux.debt,
                peak_debt=peak_debt,
                ux_violation=1.0 if peak_debt > B_MAX + 1e-9 else 0.0,
                final_ux_violation=1.0 if ux.debt > B_MAX + 1e-9 else 0.0,
                n_rec=n_rec, time=time_used)


def simulate(objective: str = "rank", n: int = 2000, seeds: Tuple[int, ...] = (0, 1, 2, 3, 4),
             **kw):
    all_rows = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        all_rows.extend(run_episode(rng, objective=objective, **kw) for _ in range(n))
    keys = ["win", "official", "score", "ux_debt", "peak_debt",
            "ux_violation", "final_ux_violation", "n_rec", "time"]
    return {k: float(np.mean([r[k] for r in all_rows])) for k in keys}, all_rows


EXPERIMENTS = {
    "B1_score_greedy":     dict(objective="expected_task", recovery=False),
    "B2_official_greedy":  dict(objective="expected_official", recovery=False),
    "B3_fixed_safe":       dict(objective="expected_task", recovery=False, fixed_mode="safe"),
    "B4_fixed_standard":   dict(objective="expected_task", recovery=False, fixed_mode="standard"),
    "B5_fixed_showy":      dict(objective="expected_task", recovery=False, fixed_mode="showy"),
    "B6_ux_only":          dict(objective="ux_only", recovery=True),
    "A1_no_ux_recovery":   dict(objective="rank", recovery=False),
    "A2_no_scoreboard":    dict(objective="rank", recovery=True, use_scoreboard=False),
    "B7_UXCS":             dict(objective="rank", recovery=True),
}


def main() -> None:
    print("=" * 78)
    print("UXCS-EMBC ablation / baseline simulation (5 seeds x 1000 episodes)")
    print("=" * 78)
    print(f"{'method':22s} {'win':>6s} {'official':>8s} {'score':>7s} "
          f"{'debt':>6s} {'uxViol':>7s} {'finalViol':>9s} {'rec':>5s}")
    for name, kw in EXPERIMENTS.items():
        s, _ = simulate(n=1000, **kw)
        print(f"{name:22s} {s['win']:6.3f} {s['official']:8.2f} {s['score']:7.2f} "
              f"{s['ux_debt']:6.3f} {s['ux_violation']:7.3f} "
              f"{s['final_ux_violation']:9.3f} {s['n_rec']:5.2f}")
    print("=" * 78)
    ux = UXState(confusion=0.6, trust=0.4, debt=0.50)
    ip = InteractionPolicy()
    print("InteractionPolicy demo:",
          ip.decide(ux, time_left=6.0, chunk_time=3.0, latency=0.6, risk=0.5, b_max=B_MAX))


if __name__ == "__main__":
    main()
