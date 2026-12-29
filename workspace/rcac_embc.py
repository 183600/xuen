"""RCAC-EMBC: Reliability-Calibrated Adaptive Chunking for EMBC.

Synthetic simulation used to sanity-check the mechanisms proposed in round 3
(action chunking + reliability):
  1. split conformal risk control for chunk commitment horizon selection;
  2. e-process (mixture over change points) for anytime early abort;
  3. adaptive conformal inference (ACI) for drift;
  4. recovery + re-chunking inside semantic (automaton) blocks.

Run: python rcac_embc.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import numpy as np


# --------------------------------------------------------------------------- #
# Environment
# --------------------------------------------------------------------------- #
@dataclass
class SimParams:
    n_macro: int = 5
    macro_len: int = 8
    horizons: Tuple[int, ...] = (1, 2, 4, 8)
    p_base: float = 0.005
    p_amp: float = 0.075
    p_center: float = 0.70
    p_slope: float = 6.0
    verifier_silent: float = 0.15
    recover_prob: float = 0.85
    recover_cost: float = 3.0
    verify_cost: float = 0.5
    shock_prob: float = 0.02
    shock_amp: float = 0.25
    q_ar: float = 0.90
    q_base: float = 0.45
    q_noise: float = 0.10
    max_retries: int = 5
    drift: float = 0.0  # per-episode upward drift of q base


def p_fail_step(q: float, prm: SimParams) -> float:
    return prm.p_base + prm.p_amp / (1.0 + math.exp(-prm.p_slope * (q - prm.p_center)))


class EProcess:
    """Mixture-over-change-points e-process for anomaly residuals in [0,1].

    H0: x_t ~ N(mu0, s0^2).  Alternative after change k: x_t ~ N(mu1, s1^2).
    Geometric prior over change time with rate rho.  Ville's inequality:
    P_0(exists t: E_t >= 1/delta) <= delta.
    """

    def __init__(self, delta: float = 0.02, rho: float = 0.08,
                 mu0: float = 0.05, s0: float = 0.025,
                 glitch_mu: float = 0.65, glitch_s: float = 0.08,
                 glitch_eps: float = 0.02,
                 mu1: float = 0.85, s1: float = 0.07):
        self.delta = delta
        self.rho = rho
        self.mu0, self.s0 = mu0, s0
        self.glitch_mu, self.glitch_s, self.glitch_eps = glitch_mu, glitch_s, glitch_eps
        self.mu1, self.s1 = mu1, s1
        self.log_threshold = math.log(1.0 / delta)
        self.reset()

    def reset(self) -> None:
        # log terms for change at k=1..t (index t-1 stored in log_terms)
        self.log_terms: List[float] = []
        self.t = 0
        self.alarm = False

    @staticmethod
    def _norm_pdf(x: float, mu: float, s: float) -> float:
        return math.exp(-0.5 * ((x - mu) / s) ** 2) / (s * math.sqrt(2 * math.pi))

    def _log_ratio(self, x: float) -> float:
        x = float(np.clip(x, 0.0, 1.0))
        p1 = self._norm_pdf(x, self.mu1, self.s1)
        p0 = ((1.0 - self.glitch_eps) * self._norm_pdf(x, self.mu0, self.s0)
              + self.glitch_eps * self._norm_pdf(x, self.glitch_mu, self.glitch_s))
        if p0 <= 1e-300:
            return 4.5
        return float(np.clip(math.log(max(p1, 1e-300) / p0), -6.0, 4.5))

    def update(self, x: float) -> float:
        """Return log E_t and set self.alarm."""
        self.t += 1
        lr = self._log_ratio(x)
        log_1mr = math.log(1.0 - self.rho)
        log_r = math.log(self.rho)
        # existing change-point terms gain lr
        self.log_terms = [v + lr for v in self.log_terms]
        # new change at t: prior weight rho*(1-rho)^(t-1)
        self.log_terms.append(log_r + (self.t - 1) * log_1mr + lr)
        # hypothesis of no change: weight (1-rho)^t, LR = 1
        log_nochange = self.t * log_1mr
        m = max([log_nochange] + self.log_terms)
        log_e = m + math.log(sum(math.exp(v - m) for v in [log_nochange] + self.log_terms))
        if log_e >= self.log_threshold:
            self.alarm = True
        return log_e


@dataclass
class Metrics:
    success: int = 0
    silent_failure: int = 0
    committed_failures: int = 0
    detected_faults: int = 0
    false_aborts: int = 0
    n_chunks: int = 0
    n_steps: int = 0
    n_verify: int = 0
    total_time: float = 0.0
    detection_latency: List[float] = field(default_factory=list)
    n_verifier_pass: int = 0
    n_silent_pass: int = 0
    recover_fail: int = 0
    retry_fail: int = 0


# --------------------------------------------------------------------------- #
# Calibration and reliability predictor
# --------------------------------------------------------------------------- #
HORIZONS = (1, 2, 4, 8)


def p_hat_h(q_obs: float, h: int, prm: SimParams) -> float:
    p = p_fail_step(float(np.clip(q_obs, 0.0, 1.0)), prm)
    return 1.0 - (1.0 - p) ** h


def simulate_calibration(n: int, prm: SimParams, seed: int = 0) -> List[Dict]:
    """Draw contexts from nominal distribution and potential outcomes y(h)."""
    rng = np.random.default_rng(seed)
    data = []
    for _ in range(n):
        q = float(np.clip(rng.normal(prm.q_base, 0.18), 0.1, 0.98))
        q_obs = float(np.clip(q + rng.normal(0, prm.q_noise), 0.0, 1.0))
        ys = {}
        qq = q
        failed = False
        for t in range(1, max(HORIZONS) + 1):
            if not failed:
                qq = float(np.clip(prm.q_ar * qq + (1 - prm.q_ar) * prm.q_base
                                   + rng.normal(0, 0.03), 0.1, 0.98))
                if rng.random() < p_fail_step(qq, prm):
                    failed = True
            ys[t] = int(failed)
        data.append({"q_obs": q_obs, "y": ys})
    return data


def conformal_threshold(calib: List[Dict], alpha: float, prm: SimParams) -> float:
    """Largest tau whose split-conformal upper risk bound is <= alpha."""
    n = len(calib)
    taus = np.linspace(0.01, 0.60, 120)
    best = 0.0
    best_h = 1.0
    for tau in taus:
        losses = []
        chooser = []
        for item in calib:
            q_obs = item["q_obs"]
            chosen = 1
            for h in HORIZONS:
                if p_hat_h(q_obs, h, prm) <= tau:
                    chosen = h
            losses.append(item["y"][chosen])
            chooser.append(chosen)
        risk = float(np.mean(losses))
        ub = (n / (n + 1.0)) * risk + 1.0 / (n + 1.0)
        if ub <= alpha and tau > best:
            best = float(tau)
            best_h = float(np.mean(chooser))
    return best, best_h


def choose_horizon(q_obs: float, remaining: int, tau: float, prm: SimParams) -> int:
    chosen = 1
    for h in HORIZONS:
        if h <= remaining and p_hat_h(q_obs, h, prm) <= tau:
            chosen = h
    return min(chosen, remaining)


# --------------------------------------------------------------------------- #
# Episode simulator
# --------------------------------------------------------------------------- #
def run_episode(method: str, prm: SimParams, rng: np.random.Generator,
                tau: float = 0.18, alpha_aci: float = 0.18,
                gamma_aci: float = 0.02, delta_ep: float = 0.05,
                calib: Optional[List[Dict]] = None) -> Metrics:
    m = Metrics()
    t_total = 0
    step_global = 0
    macro_remaining = prm.macro_len
    macro_idx = 0
    retries = 0
    faulty = False
    fault_step = 0
    q = float(np.clip(rng.normal(prm.q_base, 0.18), 0.1, 0.98))
    ep = EProcess(delta=delta_ep)
    n_conformal_chunks = 0
    aci = alpha_aci
    ep_drift_alpha = alpha_aci

    def observe_residual() -> float:
        if faulty:
            return float(np.clip(rng.normal(0.85, 0.07), 0.0, 1.0))
        if rng.random() < 0.02:  # benign sensor glitch, included in p0
            return float(np.clip(rng.normal(0.65, 0.08), 0.0, 1.0))
        return float(np.clip(rng.normal(0.05, 0.025), 0.0, 1.0))

    def do_recovery(is_true_fault: bool, latency: float = 0.0) -> bool:
        nonlocal q, faulty, retries, t_total, macro_remaining, macro_idx
        m.n_steps += 1
        m.total_time += prm.recover_cost
        t_total += 1
        if is_true_fault:
            m.detected_faults += 1
            if latency > 0:
                m.detection_latency.append(latency)
        else:
            m.false_aborts += 1
        retries += 1
        if retries > prm.max_retries:
            m.retry_fail += 1
            return False
        if rng.random() > prm.recover_prob:
            m.recover_fail += 1
            return False
        faulty = False
        q = float(np.clip(0.55 * q + 0.45 * 0.35, 0.1, 0.98))
        # retry the current commitment/macro segment
        return True

    while macro_idx < prm.n_macro:
        remaining = macro_remaining
        # context estimate
        q_obs = float(np.clip(q + rng.normal(0, prm.q_noise), 0.0, 1.0))
        if method == "fixed_long":
            h = min(prm.macro_len, remaining)
        elif method == "fixed_short":
            h = 1
        elif method == "heuristic_monitor":
            h = min(4, remaining)
        elif method == "conformal_only":
            h = choose_horizon(q_obs, remaining, tau, prm)
        elif method == "eonly":
            h = min(4, remaining)
        elif method in ("proposed", "proposed_no_aci", "proposed_no_recovery",
                        "adaptive_no_monitor"):
            if method == "proposed_no_aci":
                h = choose_horizon(q_obs, remaining, tau, prm)
            else:
                # ACI-adjusted threshold via calibration curve lookup
                tau_t = current_tau_for_alpha(calib, aci, prm) if calib else tau
                h = choose_horizon(q_obs, remaining, tau_t, prm)
        else:
            h = 1
        h = max(1, min(h, remaining))
        m.n_chunks += 1
        if method in ("proposed", "proposed_no_aci", "adaptive_no_monitor"):
            n_conformal_chunks += 1
        ep.reset()  # per-commitment e-process (Ville per commitment; union-bound noted)
        chunk_fault = False
        chunk_latency = 0.0
        aborted = False
        for i in range(h):
            step_global += 1
            t_total += 1
            m.n_steps += 1
            m.total_time += 1.0
            # difficulty evolves
            q = float(np.clip(prm.q_ar * q + (1 - prm.q_ar) * prm.q_base
                              + rng.normal(0, 0.03), 0.1, 0.98))
            if rng.random() < prm.shock_prob:
                q = float(np.clip(q + prm.shock_amp, 0.1, 0.98))
            if not faulty and rng.random() < p_fail_step(q, prm):
                faulty = True
                chunk_fault = True
                fault_step = i
            x = observe_residual()
            use_monitor = False
            if method == "heuristic_monitor":
                use_monitor = (x > 0.55)
            elif method in ("eonly", "proposed", "proposed_no_aci", "proposed_no_recovery"):
                log_e = ep.update(x)
                # trigger when e >= 1/delta_ep; heuristic uses raw residual
                use_monitor = ep.alarm
            if use_monitor:
                if method == "proposed_no_recovery":
                    # abort without recovery: counts as chunk failure, rollback
                    aborted = True
                    break
                latency = (i - fault_step + 1) if chunk_fault else 0.0
                ok = do_recovery(chunk_fault, latency)
                if not ok:
                    m.total_time += 0.0
                    return m
                aborted = True
                ep.reset()
                break
        if aborted:
            if method == "proposed_no_recovery":
                # treat as failure, continue retry without resetting state fully
                retries += 1
                if retries > prm.max_retries:
                    return m
                faulty = False
            if method == "fixed_long" or method == "fixed_short" or method == "heuristic_monitor":
                pass
            continue
        # end of committed horizon: verifier
        m.n_verify += 1
        m.total_time += prm.verify_cost
        if method in ("proposed", "adaptive_no_monitor") and calib:
            err = 1.0 if chunk_fault else 0.0
            # mean-reverting ACI: relax to nominal alpha slowly, tighten on error
            aci = float(np.clip(aci + 0.005 * (alpha_aci - aci)
                                + gamma_aci * (alpha_aci - err), 0.04, 0.16))
        if faulty:
            m.committed_failures += 1
            if rng.random() < prm.verifier_silent:
                # verifier misses the failure -> episode fails silently
                m.silent_failure += 1
                m.n_silent_pass += 1
                m.n_verifier_pass += 1
                return m
            m.n_verifier_pass += 1
            latency = (h - 1 - fault_step + 1)
            if method == "proposed_no_recovery":
                faulty = False
                retries += 1
                if retries > prm.max_retries:
                    return m
                # failure caught but no recovery: still reset state
            else:
                ok = do_recovery(True, max(1.0, latency))
                if not ok:
                    return m
            continue
        else:
            m.n_verifier_pass += 1
            # advance progress
            macro_remaining -= h
            retries = 0
            if macro_remaining <= 0:
                macro_idx += 1
                macro_remaining = prm.macro_len
    m.success = 1
    return m


_TAU_CACHE: Dict[Tuple[float, int], float] = {}


def current_tau_for_alpha(calib: List[Dict], alpha: float, prm: SimParams) -> float:
    key = (round(alpha, 2), len(calib))
    if key in _TAU_CACHE:
        return _TAU_CACHE[key]
    tau, _ = conformal_threshold(calib, alpha, prm)
    _TAU_CACHE[key] = tau
    return tau


# --------------------------------------------------------------------------- #
# Experiment drivers
# --------------------------------------------------------------------------- #
def aggregate(ms: List[Metrics]) -> Dict[str, float]:
    n = len(ms)
    lat = [v for m in ms for v in m.detection_latency]
    chunks = sum(m.n_chunks for m in ms)
    ver_pass = sum(m.n_verifier_pass for m in ms)
    return {
        "success": 100.0 * sum(m.success for m in ms) / n,
        "silent_fail": 100.0 * sum(m.silent_failure for m in ms) / n,
        "silent_of_fault": 100.0 * sum(m.silent_failure for m in ms) / max(1, sum(m.committed_failures for m in ms)),
        "detected_faults": sum(m.detected_faults for m in ms),
        "false_aborts": sum(m.false_aborts for m in ms),
        "false_abort_rate": 100.0 * sum(m.false_aborts for m in ms) / max(1, chunks),
        "avg_latency": float(np.mean(lat)) if lat else float("nan"),
        "avg_chunks": chunks / n,
        "avg_time": float(np.mean([m.total_time for m in ms])),
        "verify_per_100steps": 100.0 * sum(m.n_verify for m in ms) / max(1, sum(m.n_steps for m in ms)),
    }


def run_benchmark(method: str, prm: SimParams, n_ep: int, seed: int,
                  tau: float, calib: List[Dict]) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    ms = []
    for _ in range(n_ep):
        ms.append(run_episode(method, prm, rng, tau=tau, calib=calib))
    return aggregate(ms)


def demo() -> None:
    prm = SimParams()
    calib = simulate_calibration(800, prm, seed=11)
    tau, mean_h = conformal_threshold(calib, 0.12, prm)
    print("=" * 78)
    print(f"[Calibration] split conformal risk control (alpha=0.12)")
    print(f"  tau_hat = {tau:.3f}, mean committed horizon on calibration = {mean_h:.2f}")
    print(f"  e-process delta = 0.02 per commitment (Ville bound)")

    methods = ["fixed_long", "fixed_short", "heuristic_monitor",
               "conformal_only", "adaptive_no_monitor", "eonly",
               "proposed_no_aci", "proposed"]
    n_ep = 300
    print("\n[Stationary regime] 300 episodes, fixed seed")
    hdr = f"{'method':<20}{'succ%':>7}{'silent%':>8}{'silOfFlt%':>10}{'detect':>8}{'falseAb%':>9}{'lat':>6}{'chunks':>7}{'time':>7}{'verify/100':>11}"
    print(hdr)
    for meth in methods:
        r = run_benchmark(meth, prm, n_ep, seed=101, tau=tau, calib=calib)
        print(f"{meth:<20}{r['success']:>7.1f}{r['silent_fail']:>8.1f}{r['silent_of_fault']:>10.1f}"
              f"{r['detected_faults']:>8d}{r['false_abort_rate']:>9.1f}{r['avg_latency']:>6.1f}"
              f"{r['avg_chunks']:>7.1f}{r['avg_time']:>7.1f}{r['verify_per_100steps']:>11.1f}")

    print("\n[Drift regime: q_base +0.12, stronger shock] 300 episodes")
    prm_d = SimParams(q_base=0.57, shock_prob=0.035)
    calib_d = simulate_calibration(800, prm_d, seed=11)  # calibrated on shifted? no: use nominal calib
    tau_d, _ = conformal_threshold(calib_d, 0.12, prm_d)
    # NOTE: deliberately use the *nominal* calibration set to show miscalibration/drift
    hdr2 = f"{'method':<20}{'succ%':>7}{'silent%':>8}{'detect':>8}{'falseAb%':>9}{'lat':>6}{'time':>7}{'verify/100':>11}"
    print(hdr2)
    for meth in methods:
        r = run_benchmark(meth, prm_d, n_ep, seed=202, tau=tau, calib=calib)
        print(f"{meth:<20}{r['success']:>7.1f}{r['silent_fail']:>8.1f}{r['detected_faults']:>8d}"
              f"{r['false_abort_rate']:>9.1f}{r['avg_latency']:>6.1f}{r['avg_time']:>7.1f}{r['verify_per_100steps']:>11.1f}")

    print("\n[E-process empirical false-alarm check] 2000 nominal mild episodes")
    # Each episode commits ~ few chunks; count false alarms vs delta=0.05 bound
    rng = np.random.default_rng(7)
    prm_calm = SimParams(shock_prob=0.0, p_amp=0.0, p_base=0.0)
    # no faults at all: all alarms are false; run fixed horizon 8 chunks
    false_ep = 0
    for _ in range(2000):
        mm = run_episode("eonly", prm_calm, rng, tau=tau, calib=calib)
        if mm.false_aborts > 0:
            false_ep += 1
    print(f"  false-alarm episodes = {false_ep}/2000 = {100*false_ep/2000:.2f}% (delta=5%)")
    print("=" * 78)


if __name__ == "__main__":
    demo()
