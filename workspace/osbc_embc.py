#!/usr/bin/env python3
"""OSBC-EMBC: Open-Source Ecosystem + Behavior Cloning for chunk-level embodied control.

Self-contained synthetic self-check for the round-1 idea:
  - SPDX license / FTO / provenance trust constraints over a skill dependency graph
  - provenance-weighted robust behavior cloning (trimmed IRLS)
  - covariate-shift adaptation with a package prior and uncertainty-gated DAgger
  - constrained skill-chain selection vs. naive max-reward selection
  - fork lineage + license inheritance + canary-gated contribution
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Any
import numpy as np


# ==================== 1. License / provenance graph ====================

LICENSE_OBLIGATIONS: Dict[str, Set[str]] = {
    "MIT": {"attribution"},
    "BSD-3-Clause": {"attribution"},
    "Apache-2.0": {"attribution", "patent_grant"},
    "LGPL-3.0": {"attribution", "weak_copyleft", "source_provision"},
    "GPL-3.0": {"attribution", "strong_copyleft", "source_provision"},
    "AGPL-3.0": {"attribution", "network_copyleft", "source_provision"},
}
ALLOWED_OBLIGATIONS: Set[str] = {"attribution", "patent_grant"}


@dataclass
class SkillPackage:
    id: str
    version: str
    chunk_type: str
    in_state: str
    out_state: str
    license: str
    fto: bool = True
    obs_schema: Set[str] = field(default_factory=lambda: {"proprio", "force"})
    act_schema: Set[str] = field(default_factory=lambda: {"delta_pose"})
    demos: Optional[Dict[str, np.ndarray]] = None
    reward: float = 0.0
    cost: float = 0.0
    latency: float = 0.0
    attestation: float = 0.95
    age_days: float = 10.0
    deps: List[str] = field(default_factory=list)
    parents: List[str] = field(default_factory=list)


class Ecosystem:
    """Typed package graph with recursive trust, license-obligation closure, FTO."""

    def __init__(self, packages: List[SkillPackage]):
        self.packages: Dict[str, SkillPackage] = {p.id: p for p in packages}

    def closure(self, pid: str, _seen: Optional[Set[str]] = None) -> Set[str]:
        seen = set() if _seen is None else _seen
        if pid in seen or pid not in self.packages:
            return seen
        seen.add(pid)
        p = self.packages[pid]
        for nxt in p.deps + p.parents:
            self.closure(nxt, seen)
        return seen

    def obligations(self, pid: str, _seen: Optional[Set[str]] = None) -> Set[str]:
        seen = set() if _seen is None else _seen
        if pid in seen or pid not in self.packages:
            return set()
        seen.add(pid)
        p = self.packages[pid]
        obs = set(LICENSE_OBLIGATIONS.get(p.license, {"unknown_license"}))
        for nxt in p.deps + p.parents:
            obs |= self.obligations(nxt, seen)
        return obs

    def license_ok(self, pid: str) -> bool:
        return self.obligations(pid) <= ALLOWED_OBLIGATIONS

    def fto_ok(self, pid: str) -> bool:
        return all(self.packages[q].fto for q in self.closure(pid))

    def trust(self, pid: str, _stack: Optional[Set[str]] = None) -> float:
        stack = set() if _stack is None else _stack
        if pid not in self.packages:
            return 0.0
        if pid in stack:
            return 0.0
        stack.add(pid)
        p = self.packages[pid]
        links = p.deps + p.parents
        if not links:
            base = 1.0
        else:
            base = float(np.mean([self.trust(q, stack) for q in links]))
        fresh = float(np.exp(-p.age_days / 365.0))
        val = p.attestation * (0.5 + 0.5 * base) * fresh
        stack.remove(pid)
        return float(np.clip(val, 0.0, 1.0))

    def schema_ok(self, pid: str, robot_obs: Set[str], robot_act: Set[str]) -> bool:
        p = self.packages[pid]
        return p.obs_schema <= robot_obs and p.act_schema <= robot_act


# ==================== 2. Behavior cloning ====================

def _augment(X: np.ndarray) -> np.ndarray:
    return np.hstack([X, np.ones((X.shape[0], 1))])


def predict(theta: np.ndarray, X: np.ndarray) -> np.ndarray:
    return _augment(X) @ theta


def fit_weighted_ridge(X: np.ndarray, Y: np.ndarray,
                       w: np.ndarray, lam: float = 1e-2) -> np.ndarray:
    Xb = _augment(X)
    W = np.diag(np.asarray(w, dtype=float))
    A = Xb.T @ W @ Xb + lam * np.eye(Xb.shape[1])
    B = Xb.T @ W @ Y
    return np.linalg.solve(A, B)


def fit_prior_ridge(X: np.ndarray, Y: np.ndarray, w: np.ndarray,
                    theta_prior: np.ndarray, lam_prior: float,
                    lam: float = 1e-3) -> np.ndarray:
    Xb = _augment(X)
    W = np.diag(np.asarray(w, dtype=float))
    A = Xb.T @ W @ Xb + lam_prior * np.eye(Xb.shape[1]) + lam * np.eye(Xb.shape[1])
    B = Xb.T @ W @ Y + lam_prior * theta_prior
    return np.linalg.solve(A, B)


def robust_bc(X: np.ndarray, Y: np.ndarray, w: np.ndarray,
              lam: float = 1e-2, trim: float = 0.2,
              iters: int = 8) -> np.ndarray:
    """Trimmed IRLS: bounded influence of untrusted/poisoned demonstrations."""
    w = np.asarray(w, dtype=float)
    n = X.shape[0]
    keep_k = max(1, int(round((1.0 - trim) * n)))
    theta = fit_weighted_ridge(X, Y, w, lam)
    w_eff = w.copy()
    for _ in range(iters):
        resid = np.linalg.norm(predict(theta, X) - Y, axis=1)
        order = np.argsort(resid)
        keep = np.zeros(n)
        keep[order[:keep_k]] = 1.0
        w_eff = w * keep
        if w_eff.sum() <= 1e-12:
            break
        theta = fit_weighted_ridge(X, Y, w_eff, lam)
    return theta


def mse(theta: np.ndarray, X: np.ndarray, Y: np.ndarray) -> float:
    return float(np.mean((predict(theta, X) - Y) ** 2))


# ==================== 3. Synthetic experiments ====================

def _gen_data(rng: np.random.Generator, n: int, W: np.ndarray, b: np.ndarray,
              loc: float = 0.0, scale: float = 1.0,
              noise: float = 0.12) -> Tuple[np.ndarray, np.ndarray]:
    d = W.shape[0]
    X = rng.normal(loc, scale, size=(n, d))
    Y = X @ W + b + rng.normal(0.0, noise, size=(n, W.shape[1]))
    return X, Y


def experiment_poison_and_provenance() -> Dict[str, float]:
    rng = np.random.default_rng(7)
    d, m = 4, 2
    W = rng.normal(0.0, 1.0, size=(d, m))
    b = rng.normal(0.0, 0.3, size=m)
    X_test, Y_test = _gen_data(rng, 400, W, b)

    X_clean, Y_clean = _gen_data(rng, 120, W, b)
    X_bad, Y_bad = _gen_data(rng, 30, W, b)
    Y_bad = Y_bad + 5.0
    X = np.vstack([X_clean, X_bad])
    Y = np.vstack([Y_clean, Y_bad])
    w = np.ones(len(X))

    naive = fit_weighted_ridge(X, Y, w)
    robust = robust_bc(X, Y, w, trim=0.2)
    mse_naive = mse(naive, X_test, Y_test)
    mse_robust = mse(robust, X_test, Y_test)

    X_hi, Y_hi = _gen_data(rng, 80, W, b)
    X_lo, Y_lo = _gen_data(rng, 60, W, b)
    Y_lo = Y_lo + 0.5
    X2 = np.vstack([X_hi, X_lo])
    Y2 = np.vstack([Y_hi, Y_lo])
    w_prov = np.concatenate([np.ones(80), np.full(60, 0.05)])
    equal = fit_weighted_ridge(X2, Y2, np.ones(len(X2)))
    prov = fit_weighted_ridge(X2, Y2, w_prov)
    rob2 = robust_bc(X2, Y2, np.ones(len(X2)), trim=0.2)
    comb = robust_bc(X2, Y2, w_prov, trim=0.2)

    return {
        "poison_naive_mse": round(mse_naive, 4),
        "poison_robust_mse": round(mse_robust, 4),
        "provenance_equal_mse": round(mse(equal, X_test, Y_test), 4),
        "provenance_weighted_mse": round(mse(prov, X_test, Y_test), 4),
        "provenance_robust_mse": round(mse(rob2, X_test, Y_test), 4),
        "provenance_robust_combined_mse": round(mse(comb, X_test, Y_test), 4),
    }


def experiment_covariate_shift() -> Dict[str, float]:
    rng = np.random.default_rng(11)
    d, m = 6, 2
    W = rng.normal(0.0, 0.6, size=(d, m))
    b = rng.normal(0.0, 0.2, size=m)
    X_src, Y_src = _gen_data(rng, 180, W, b)
    theta_pkg = fit_weighted_ridge(X_src, Y_src, np.ones(len(X_src)), lam=0.05)

    W_dep = W * 1.25
    b_dep = b + 0.15
    X_loc, Y_loc = _gen_data(rng, 8, W_dep, b_dep, loc=0.6, scale=1.0, noise=0.25)
    X_dep, Y_dep = _gen_data(rng, 300, W_dep, b_dep, loc=0.6, scale=1.0, noise=0.18)

    zero_shot = theta_pkg
    local_only = fit_weighted_ridge(X_loc, Y_loc, np.ones(len(X_loc)), lam=0.01)
    osbc = fit_prior_ridge(X_loc, Y_loc, np.ones(len(X_loc)),
                           theta_pkg, lam_prior=0.8)

    X_mix_test, Y_mix_test = _gen_data(rng, 500, W_dep, b_dep, loc=0.6, scale=1.0)
    X_shift, Y_shift = _gen_data(rng, 150, W_dep, b_dep, loc=3.0, scale=0.7)

    D = np.linalg.norm(X_src[:, None, :] - X_src[None, :, :], axis=-1)
    np.fill_diagonal(D, np.inf)
    thresh = float(np.quantile(D.min(axis=1), 0.95))
    dist_test = np.min(
        np.linalg.norm(X_mix_test[:, None, :] - X_src[None, :, :], axis=-1), axis=1
    )
    flagged = dist_test > thresh
    err_flagged = mse(zero_shot, X_mix_test[flagged], Y_mix_test[flagged]) if flagged.any() else 0.0

    X_shift_q, Y_shift_q = _gen_data(rng, 16, W_dep, b_dep, loc=3.0, scale=0.7, noise=0.18)
    X_aug = np.vstack([X_loc, X_shift_q])
    Y_aug = np.vstack([Y_loc, Y_shift_q])
    osbc_dagger = fit_prior_ridge(X_aug, Y_aug, np.ones(len(X_aug)),
                                  theta_pkg, lam_prior=0.8)
    err_before = mse(zero_shot, X_shift, Y_shift)
    err_after = mse(osbc_dagger, X_shift, Y_shift)

    return {
        "zero_shot_mse": round(mse(zero_shot, X_mix_test, Y_mix_test), 4),
        "local_only_mse": round(mse(local_only, X_mix_test, Y_mix_test), 4),
        "osbc_prior_mse": round(mse(osbc, X_mix_test, Y_mix_test), 4),
        "gate_threshold": round(thresh, 3),
        "gate_flagged_rate": round(float(flagged.mean()), 3),
        "gate_flagged_zero_shot_mse": round(err_flagged, 4),
        "shift_before_dagger_mse": round(err_before, 4),
        "shift_after_dagger_mse": round(err_after, 4),
    }


def experiment_fork_and_canary() -> Dict[str, Any]:
    rng = np.random.default_rng(19)
    d, m = 4, 2
    W = rng.normal(0.0, 0.8, size=(d, m))
    b = rng.normal(0.0, 0.2, size=m)
    X_base, Y_base = _gen_data(rng, 120, W, b)
    theta_base = fit_weighted_ridge(X_base, Y_base, np.ones(len(X_base)), lam=0.05)

    X_loc, Y_loc = _gen_data(rng, 60, W, b, loc=0.3, noise=0.10)
    theta_good = fit_prior_ridge(X_loc, Y_loc, np.ones(len(X_loc)),
                                 theta_base, lam_prior=0.3)
    X_poison, Y_poison = _gen_data(rng, 11, W, b)
    Y_poison = Y_poison + 4.0
    X_bad = np.vstack([X_loc, X_poison])
    Y_bad = np.vstack([Y_loc, Y_poison])
    theta_bad = fit_weighted_ridge(X_bad, Y_bad, np.ones(len(X_bad)), lam=0.01)

    X_can, Y_can = _gen_data(rng, 200, W, b)
    score_base = -mse(theta_base, X_can, Y_can)
    score_good = -mse(theta_good, X_can, Y_can)
    score_bad = -mse(theta_bad, X_can, Y_can)
    delta_canary = 0.02
    reject_good = score_good < score_base - delta_canary
    reject_bad = score_bad < score_base - delta_canary

    lib_gpl = SkillPackage("lib_gpl", "1.0.0", "library", "any", "any", "GPL-3.0")
    p_gpl = SkillPackage("pkg_gpl", "1.0.0", "grasp", "at_target", "holding",
                         "GPL-3.0", deps=["lib_gpl"])
    p_mit = SkillPackage("pkg_mit", "1.0.0", "grasp", "at_target", "holding",
                         "MIT")
    fork_good = SkillPackage("pkg_mit_fork", "1.1.0", "grasp", "at_target",
                             "holding", "MIT", parents=["pkg_mit"])
    fork_gpl = SkillPackage("pkg_gpl_fork", "1.1.0", "grasp", "at_target",
                            "holding", "MIT", parents=["pkg_gpl"])
    eco = Ecosystem([lib_gpl, p_gpl, p_mit, fork_good, fork_gpl])

    return {
        "canary_base": round(score_base, 4),
        "canary_good_fork": round(score_good, 4),
        "canary_bad_fork": round(score_bad, 4),
        "good_fork_accepted": not reject_good,
        "bad_fork_rejected": reject_bad,
        "mit_fork_license_ok": eco.license_ok("pkg_mit_fork"),
        "gpl_fork_license_ok": eco.license_ok("pkg_gpl_fork"),
        "gpl_pkg_license_ok": eco.license_ok("pkg_gpl"),
    }


CHUNK_SEQUENCE = ["approach", "grasp", "carry", "place", "handoff", "release"]


def build_ecosystem() -> Ecosystem:
    pkgs = [
        SkillPackage("lib_sensor", "2.1.0", "library", "any", "any",
                     "Apache-2.0", age_days=20),
        SkillPackage("lib_gpl", "0.9.0", "library", "any", "any",
                     "GPL-3.0", age_days=40),
        SkillPackage("appr_oss", "1.2.0", "approach", "start", "at_target",
                     "MIT", reward=0.90, cost=0.20, latency=0.05, age_days=15),
        SkillPackage("appr_gpl", "1.0.0", "approach", "start", "at_target",
                     "MIT", reward=1.20, cost=0.05, latency=0.02,
                     deps=["lib_gpl"], age_days=10),
        SkillPackage("grasp_soft", "1.4.0", "grasp", "at_target", "holding",
                     "Apache-2.0", reward=0.95, cost=0.40, latency=0.08,
                     deps=["lib_sensor"], age_days=10),
        SkillPackage("grasp_risky", "0.8.0", "grasp", "at_target", "holding",
                     "MIT", fto=False, reward=1.30, cost=0.15, latency=0.03,
                     age_days=5),
        SkillPackage("carry_fast", "2.0.0", "carry", "holding", "at_goal",
                     "Apache-2.0", reward=0.98, cost=0.30, latency=0.10,
                     age_days=12),
        SkillPackage("carry_gpl", "1.0.0", "carry", "holding", "at_goal",
                     "MIT", reward=1.25, cost=0.10, latency=0.04,
                     deps=["lib_gpl"], age_days=8),
        SkillPackage("carry_old", "0.5.0", "carry", "holding", "at_goal",
                     "MIT", reward=1.30, cost=0.08, latency=0.03,
                     attestation=0.35, age_days=700),
        SkillPackage("place_precise", "1.1.0", "place", "at_goal", "placed",
                     "MIT", reward=0.97, cost=0.40, latency=0.09, age_days=14),
        SkillPackage("place_noobs", "1.0.0", "place", "at_goal", "placed",
                     "MIT", reward=1.20, cost=0.10, latency=0.03,
                     obs_schema={"proprio", "force", "lidar"}, age_days=9),
        SkillPackage("handoff_soft", "1.3.0", "handoff", "placed", "handed",
                     "BSD-3-Clause", reward=0.94, cost=0.35, latency=0.07,
                     age_days=18),
        SkillPackage("release_clean", "1.0.0", "release", "handed", "done",
                     "MIT", reward=0.80, cost=0.15, latency=0.04, age_days=11),
    ]
    return Ecosystem(pkgs)


def select_chain(eco: Ecosystem, robot_obs: Set[str], robot_act: Set[str],
                 tau_trust: float = 0.5, deadline: float = 0.15,
                 lam_cost: float = 0.4, lam_lat: float = 0.5,
                 lam_dep: float = 0.05) -> Tuple[Optional[List[str]], float]:
    by_type: Dict[str, List[SkillPackage]] = {ct: [] for ct in CHUNK_SEQUENCE}
    for p in eco.packages.values():
        if p.chunk_type in by_type:
            by_type[p.chunk_type].append(p)

    best: Tuple[Optional[List[str]], float] = (None, -1e9)
    chosen: List[str] = []

    def dfs(idx: int, state: str, score: float,
            used: Set[str]) -> None:
        nonlocal best
        if idx == len(CHUNK_SEQUENCE):
            if state == "done" and score > best[1]:
                best = (list(chosen), score)
            return
        ctype = CHUNK_SEQUENCE[idx]
        for p in by_type[ctype]:
            if p.in_state != state:
                continue
            if not eco.license_ok(p.id) or not eco.fto_ok(p.id):
                continue
            if eco.trust(p.id) < tau_trust:
                continue
            if not eco.schema_ok(p.id, robot_obs, robot_act):
                continue
            if p.latency > deadline:
                continue
            closure = eco.closure(p.id)
            new_deps = closure - used - {p.id}
            dep_cost = lam_dep * len(new_deps)
            sc = score + p.reward - lam_cost * p.cost - lam_lat * p.latency - dep_cost
            chosen.append(p.id)
            dfs(idx + 1, p.out_state, sc, used | closure)
            chosen.pop()

    dfs(0, "start", 0.0, set())
    return best


def naive_select(eco: Ecosystem) -> List[str]:
    out: List[str] = []
    for ct in CHUNK_SEQUENCE:
        cands = [p for p in eco.packages.values() if p.chunk_type == ct]
        out.append(max(cands, key=lambda p: p.reward).id)
    return out


def validate_chain(eco: Ecosystem, chain: List[str], robot_obs: Set[str],
                   robot_act: Set[str], tau_trust: float = 0.5) -> Dict[str, Any]:
    license_viol = sum(not eco.license_ok(pid) for pid in chain)
    fto_viol = sum(not eco.fto_ok(pid) for pid in chain)
    trust_viol = sum(eco.trust(pid) < tau_trust for pid in chain)
    schema_viol = sum(not eco.schema_ok(pid, robot_obs, robot_act) for pid in chain)
    state_ok = True
    cur = "start"
    for pid in chain:
        p = eco.packages[pid]
        if p.in_state != cur:
            state_ok = False
        cur = p.out_state
    state_ok = state_ok and cur == "done"
    return {
        "license_violations": license_viol,
        "fto_violations": fto_viol,
        "trust_violations": trust_viol,
        "schema_violations": schema_viol,
        "state_chain_ok": state_ok,
        "deployable": (license_viol == 0 and fto_viol == 0
                       and trust_viol == 0 and schema_viol == 0 and state_ok),
    }


def experiment_selection() -> Dict[str, Any]:
    eco = build_ecosystem()
    robot_obs = {"proprio", "force"}
    robot_act = {"delta_pose"}
    best_chain, best_score = select_chain(eco, robot_obs, robot_act)
    naive_chain = naive_select(eco)
    best_val = validate_chain(eco, best_chain or [], robot_obs, robot_act)
    naive_val = validate_chain(eco, naive_chain, robot_obs, robot_act)
    expected_gain = 0.0
    if best_chain:
        expected_gain = best_score
    return {
        "selected_chain": best_chain,
        "selected_score": round(best_score, 3),
        "selected_valid": best_val,
        "naive_chain": naive_chain,
        "naive_valid": naive_val,
        "expected_gain": round(expected_gain, 3),
    }


def experiment_end_to_end() -> Dict[str, Any]:
    eco = build_ecosystem()
    best_chain, _ = select_chain(eco, {"proprio", "force"}, {"delta_pose"})
    naive_chain = naive_select(eco)

    def run(chain: List[str], constraint_aware: bool) -> Dict[str, Any]:
        verified = 0
        blocked = 0
        rollbacks = 0
        license_viol = 0
        for pid in chain:
            p = eco.packages[pid]
            if not eco.license_ok(pid):
                license_viol += 1
            deployable = (eco.license_ok(pid) and eco.fto_ok(pid)
                          and eco.trust(pid) >= 0.5
                          and eco.schema_ok(pid, {"proprio", "force"},
                                            {"delta_pose"}))
            if not deployable:
                blocked += 1
                continue
            ok = True
            if p.id == "grasp_soft":
                ok = False  # simulated first grasp failure
            if not ok:
                rollbacks += 1
                ok = True  # retry same chunk
            if ok:
                verified += 1
        return {
            "verified": verified,
            "chunks": len(chain),
            "blocked": blocked,
            "rollbacks": rollbacks,
            "license_violations": license_viol,
            "success_rate": round(verified / max(1, len(chain)), 3),
        }

    osbc_run = run(best_chain or [], True)
    naive_run = run(naive_chain, False)
    return {"osbc": osbc_run, "naive": naive_run}


def demo() -> None:
    print("=" * 72)
    res = experiment_poison_and_provenance()
    print("[1] 行为克隆：毒化数据鲁棒性 + 来源权重")
    for k, v in res.items():
        print(f"    {k:28s} = {v}")
    print("=" * 72)
    res = experiment_covariate_shift()
    print("[2] 行为克隆：跨具身协变量偏移 + 先验适配 + 不确定性门控")
    for k, v in res.items():
        print(f"    {k:28s} = {v}")
    print("=" * 72)
    res = experiment_fork_and_canary()
    print("[3] 开源治理：fork 金丝雀 + 许可证继承")
    for k, v in res.items():
        print(f"    {k:28s} = {v}")
    print("=" * 72)
    res = experiment_selection()
    print("[4] 技能链选择：约束感知 vs 贪心最高奖励")
    print(f"    selected_chain = {res['selected_chain']}")
    print(f"    selected_score = {res['selected_score']}")
    print(f"    selected_valid = {res['selected_valid']}")
    print(f"    naive_chain    = {res['naive_chain']}")
    print(f"    naive_valid    = {res['naive_valid']}")
    print("=" * 72)
    res = experiment_end_to_end()
    print("[5] 端到端块执行（含一次抓取失败回滚）")
    print(f"    osbc  = {res['osbc']}")
    print(f"    naive = {res['naive']}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
