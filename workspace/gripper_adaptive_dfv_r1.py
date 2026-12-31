#!/usr/bin/env python3
"""DFV-GAC (Round 1): Gripper-Aware Adaptive Control for DFV-SR.

承接 DFV-SR（路线图 + 缩放律 + Sparse MoFE），引入灵感词「夹爪控制」与
「自适应控制」，把策略末端的接触执行层补成闭环：
1. SlipBoundaryGripper : 滑移边界自适应夹持力控制（投影自适应律 + 安全包络）
2. FixedGripper        : 固定 μ 先验的基线控制器
3. OracleGripper       : 已知真实 μ 的理想化上界
4. RLSSysID            : 接触刚度递推最小二乘辨识
5. evaluate()          : 蒙特卡洛抓取、摩擦/脆性扫描、刚度辨识、相位/延迟预算

运行:
  PYTHONPATH=.pylibs python3 gripper_adaptive_dfv_r1.py
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
G = 9.81
DT = 0.002          # 500 Hz control loop
T_HORIZON = 1.20    # s
T_CONTACT = 0.15    # s
T_LIFT = 0.75       # s
TAU_ACT = 0.025     # s actuator/force loop
KPROP = 2.0         # force-loop proportional shaping
U_MAX = 100.0       # N actuator / grip-force command limit
PRELOAD = 6.0       # N pre-grasp preload during approach/contact
MU_PRIOR = 0.45
SAFETY_MARGIN = 1.12

# True parameter priors used in Monte Carlo
MU_RANGE = (0.25, 0.65)
MASS_RANGE = (0.25, 1.00)
CRUSH_RANGE = (35.0, 90.0)

# Roadmap contact-phase gates (coupled to DFV-SR milestones)
ROADMAP_CONTACT_GATES = {
    "S0 Simulation": 0.75,
    "S1 Tabletop": 0.85,
    "S2 Clutter": 0.90,
    "S3 Open-world": 0.93,
}


def tangential_load(t: float, m: float, phase: str) -> float:
    """Tangential load profile f_t(t) seen by the gripper."""
    if t < T_CONTACT:
        return 0.0
    if t < T_LIFT:
        u = (t - T_CONTACT) / (T_LIFT - T_CONTACT)
        ramp = min(1.0, (t - T_CONTACT) / 0.08)
        a = 2.5 * math.sin(math.pi * u)
        return m * (G + a) * ramp
    a = 2.0 * math.sin(2.0 * math.pi * 2.0 * (t - T_LIFT))
    return m * (G + max(-3.0, min(3.0, a)))


class BaseGripper:
    def reset(self, rng: np.random.Generator) -> None:
        pass

    def command(self, f_g_meas: float, f_t_meas: float, slip: bool, dt: float) -> float:
        raise NotImplementedError

    def push_command(self, u: float) -> float:
        return float(np.clip(u, 0.0, U_MAX))


class FixedGripper(BaseGripper):
    """固定 μ 先验 + 固定安全裕度，无在线自适应。"""
    def __init__(self, mu_prior: float = MU_PRIOR, margin: float = SAFETY_MARGIN):
        self.b = margin / mu_prior

    def command(self, f_g_meas, f_t_meas, slip, dt):
        f_ref = max(self.b * max(f_t_meas, 0.0), PRELOAD)
        return self.push_command(f_ref + KPROP * (f_ref - f_g_meas))


class OracleGripper(BaseGripper):
    """已知真实摩擦系数的理想化夹持力控制器（理论下界参照）。"""
    def __init__(self, mu_true: float, margin: float = 1.10):
        self.b = margin / mu_true
        self.margin = margin

    def command(self, f_g_meas, f_t_meas, slip, dt):
        f_ref = max(self.b * max(f_t_meas, 0.0), PRELOAD)
        return self.push_command(f_ref + KPROP * (f_ref - f_g_meas))


class AdaptiveGripper(BaseGripper):
    """仅对滑移事件做乘性上调的初级自适应（无向下探测/无安全包络调优）。"""
    def __init__(self, mu_prior: float = MU_PRIOR, margin: float = SAFETY_MARGIN,
                 up: float = 1.35, boost_cool: float = 0.014):
        self.b_hat = margin / mu_prior
        self.up = up
        self.boost_cool = boost_cool
        self.cool = 0.0
        self.adapt_time = None
        self.first_slip_t = None
        self.t = 0.0

    def reset(self, rng):
        self.b_hat = SAFETY_MARGIN / MU_PRIOR
        self.cool = 0.0
        self.adapt_time = None
        self.first_slip_t = None
        self.t = 0.0

    def command(self, f_g_meas, f_t_meas, slip, dt):
        self.t += dt
        if self.cool > 0:
            self.cool = max(0.0, self.cool - dt)
        if slip and f_t_meas > 0.5 and self.cool <= 0:
            if self.first_slip_t is None:
                self.first_slip_t = self.t
            self.b_hat = min(self.b_hat * self.up, 12.0)
            self.cool = self.boost_cool
        if self.first_slip_t is not None and self.adapt_time is None and not slip:
            self.adapt_time = self.t - self.first_slip_t
        f_ref = max(self.b_hat * max(f_t_meas, 0.0), PRELOAD)
        return self.push_command(f_ref + KPROP * (f_ref - f_g_meas))


class SlipBoundaryGripper(BaseGripper):
    """滑移边界自适应夹持力控制（本轮主方案）。

    自适应律（带投影与冷却）：
      slip    : b_hat <- Proj_[bmin,bmax]( b_hat * (1 + gamma_up) )  快速撤离滑移
      no-slip : b_hat <- Proj_[bmin,bmax]( b_hat * (1 - gamma_probe*dt) )
                在持续无滑移时缓慢向下探测，逼近最小安全夹持力
    控制律：f_ref = b_hat * f_t_meas,  u = f_ref + Kp (f_ref - f_g)
    """
    def __init__(self, mu_prior: float = MU_PRIOR, margin: float = SAFETY_MARGIN,
                 gamma_up: float = 0.35, gamma_probe: float = 0.60,
                 cooldown: float = 0.12, boost_cool: float = 0.010,
                 b_min: float = 1.25, b_max: float = 8.0):
        self.b_hat = margin / mu_prior
        self.gamma_up = gamma_up
        self.gamma_probe = gamma_probe
        self.cooldown = cooldown
        self.boost_cool = boost_cool
        self.boost_wait = 0.0
        self.b_min = b_min
        self.b_max = b_max
        self.cool = 0.0
        self.boost_wait = 0.0
        self.updates = 0
        self.probes = 0
        self.first_slip_t = None
        self.adapt_time = None
        self.t = 0.0

    def reset(self, rng):
        self.b_hat = SAFETY_MARGIN / MU_PRIOR
        self.cool = 0.0
        self.boost_wait = 0.0
        self.updates = 0
        self.probes = 0
        self.first_slip_t = None
        self.adapt_time = None
        self.t = 0.0

    def command(self, f_g_meas, f_t_meas, slip, dt):
        self.t += dt
        if self.cool > 0:
            self.cool = max(0.0, self.cool - dt)
        if self.boost_wait > 0:
            self.boost_wait = max(0.0, self.boost_wait - dt)
        if slip and f_t_meas > 0.5 and self.boost_wait <= 0:
            if self.first_slip_t is None:
                self.first_slip_t = self.t
            self.b_hat = min(self.b_max, self.b_hat * (1.0 + self.gamma_up))
            self.cool = self.cooldown
            self.boost_wait = self.boost_cool
            self.updates += 1
        elif self.cool <= 0.0 and self.boost_wait <= 0 and f_t_meas > 0.5:
            self.b_hat = max(self.b_min, self.b_hat * (1.0 - self.gamma_probe * dt))
            self.probes += 1
        if self.first_slip_t is not None and self.adapt_time is None and not slip:
            self.adapt_time = self.t - self.first_slip_t
        f_ref = max(self.b_hat * max(f_t_meas, 0.0), PRELOAD)
        return self.push_command(f_ref + KPROP * (f_ref - f_g_meas))


@dataclass
class EpResult:
    success: bool
    dropped: bool
    crushed: bool
    slip_displacement: float
    slip_events: int
    max_force: float
    mean_force_loaded: float
    force_overhead: float
    adapt_time: float


def simulate_episode(ctrl_factory, m: float, mu: float, f_crush: float,
                     seed: int) -> EpResult:
    rng = np.random.default_rng(seed)
    ctrl = ctrl_factory(mu)
    ctrl.reset(rng)
    f_g = 0.0
    slip_disp = 0.0
    slip_vel = 0.0
    slip_events = 0
    in_slip = False
    max_force = 0.0
    force_loaded: List[float] = []
    oracle_force_loaded: List[float] = []
    steps = int(round(T_HORIZON / DT))
    transfer_tau = 0.02

    for s in range(steps):
        t = s * DT
        f_t_true = tangential_load(t, m, "lift" if t < T_LIFT else "transport")
        f_t_meas = max(0.0, f_t_true + rng.normal(0.0, 0.12))
        f_g_meas = max(0.0, f_g + rng.normal(0.0, 0.10))
        slip_now = (f_t_true > mu * f_g) and (f_t_true > 0.3)
        slip_detect = slip_now or (slip_vel > 0.005)
        u = ctrl.command(f_g_meas, f_t_meas, slip_detect, DT)
        # first-order grip-force actuator
        f_g = f_g + DT * (u - f_g) / TAU_ACT
        f_g = max(0.0, f_g)
        max_force = max(max_force, f_g)
        if t >= T_CONTACT:
            force_loaded.append(f_g)
            oracle_force_loaded.append(1.10 / mu * f_t_true)
        # tangential slip dynamics
        if slip_now:
            if not in_slip:
                slip_events += 1
                in_slip = True
            excess = f_t_true - mu * f_g
            slip_vel += DT * (excess / max(m, 0.05))
            slip_disp += abs(slip_vel) * DT
        else:
            in_slip = False
            slip_vel *= math.exp(-DT / transfer_tau)
            if slip_vel < 1e-4:
                slip_vel = 0.0
        if slip_disp > 0.010:  # 1 cm slip => dropped
            break

    dropped = slip_disp > 0.010
    crushed = max_force > f_crush
    success = (not dropped) and (not crushed)
    mean_force = float(np.mean(force_loaded)) if force_loaded else 0.0
    oracle_mean = float(np.mean(oracle_force_loaded)) if oracle_force_loaded else 1.0
    overhead = mean_force / max(oracle_mean, 1e-6) - 1.0
    return EpResult(
        success=success, dropped=dropped, crushed=crushed,
        slip_displacement=slip_disp, slip_events=slip_events,
        max_force=max_force, mean_force_loaded=mean_force,
        force_overhead=overhead,
        adapt_time=ctrl.adapt_time if hasattr(ctrl, "adapt_time") else 0.0,
    )


def run_monte_carlo(n: int = 240) -> Dict[str, List[EpResult]]:
    rng = np.random.default_rng(SEED)
    params = [
        (rng.uniform(*MASS_RANGE), rng.uniform(*MU_RANGE), rng.uniform(*CRUSH_RANGE), int(rng.integers(1e9)))
        for _ in range(n)
    ]
    factories = {
        "Fixed mu-prior": lambda mu: FixedGripper(),
        "Adaptive (slip-up only)": lambda mu: AdaptiveGripper(),
        "Proposed Slip-Boundary": lambda mu: SlipBoundaryGripper(),
        "Oracle (known mu)": lambda mu: OracleGripper(mu),
    }
    out: Dict[str, List[EpResult]] = {}
    for name, fac in factories.items():
        out[name] = [simulate_episode(fac, m, mu, fc, sd) for m, mu, fc, sd in params]
    return out


def summarize(results: List[EpResult]) -> Dict[str, float]:
    n = len(results)
    return dict(
        success=100.0 * sum(r.success for r in results) / n,
        dropped=100.0 * sum(r.dropped for r in results) / n,
        crushed=100.0 * sum(r.crushed for r in results) / n,
        slip_rate=100.0 * sum(r.slip_events > 0 for r in results) / n,
        gross_slip_rate=100.0 * sum(r.slip_displacement > 0.001 for r in results) / n,
        mean_slip_mm=1e3 * float(np.mean([r.slip_displacement for r in results])),
        max_force=float(np.mean([r.max_force for r in results])),
        overhead=100.0 * float(np.mean([r.force_overhead for r in results])),
        adapt_ms=1e3 * float(np.mean([r.adapt_time for r in results
                                       if r.adapt_time is not None]))
        if any(r.adapt_time is not None for r in results) else 0.0,
    )


def friction_band_table(n_per_band: int = 60) -> List[Tuple[str, Dict[str, Dict[str, float]]]]:
    rng = np.random.default_rng(SEED + 7)
    bands = [("Low mu [0.25,0.35)", 0.25, 0.35),
             ("Mid mu [0.35,0.50)", 0.35, 0.50),
             ("High mu [0.50,0.65]", 0.50, 0.65)]
    rows = []
    for name, lo, hi in bands:
        params = [(rng.uniform(*MASS_RANGE), rng.uniform(lo, hi),
                   rng.uniform(*CRUSH_RANGE), int(rng.integers(1e9)))
                  for _ in range(n_per_band)]
        res = {}
        for cname, fac in [
            ("Fixed mu-prior", lambda mu: FixedGripper()),
            ("Adaptive (slip-up only)", lambda mu: AdaptiveGripper()),
            ("Proposed Slip-Boundary", lambda mu: SlipBoundaryGripper()),
            ("Oracle (known mu)", lambda mu: OracleGripper(mu)),
        ]:
            rr = [simulate_episode(fac, m, mu, fc, sd) for m, mu, fc, sd in params]
            res[cname] = summarize(rr)
        rows.append((name, res))
    return rows


class RLSSysID:
    """带遗忘因子的递推最小二乘接触刚度辨识：f = k * delta + c."""
    def __init__(self, lam: float = 0.98, delta: float = 1e-4):
        self.lam = lam
        self.P = np.eye(2) / delta
        self.theta = np.zeros(2)

    def update(self, phi: np.ndarray, y: float) -> None:
        K = self.P @ phi / (self.lam + phi @ self.P @ phi)
        self.theta = self.theta + K * (y - phi @ self.theta)
        self.P = (self.P - np.outer(K, phi @ self.P)) / self.lam

    @property
    def stiffness(self) -> float:
        return float(max(self.theta[0], 0.0))


def stiffness_identification(trials: int = 30, n_steps: int = 80) -> Tuple[float, float]:
    rng = np.random.default_rng(SEED + 13)
    rel_errs, maes = [], []
    for _ in range(trials):
        k_true = rng.uniform(80.0, 600.0)
        c_true = rng.uniform(0.5, 3.0)
        rls = RLSSysID(lam=0.995)
        for _ in range(n_steps):
            delta = rng.uniform(0.0, 0.012)
            force = k_true * delta + c_true + rng.normal(0.0, 0.25)
            rls.update(np.array([delta, 1.0]), force)
        k_hat = rls.stiffness
        rel_errs.append(abs(k_hat - k_true) / k_true)
        maes.append(abs(k_hat - k_true))
    return float(np.mean(rel_errs)), float(np.mean(maes))


def roadmap_gate_check(mc: Dict[str, List[EpResult]]) -> Dict[str, Dict[str, bool]]:
    out = {}
    for cname, rr in mc.items():
        s = summarize(rr)["success"] / 100.0
        out[cname] = {stage: bool(s >= thr) for stage, thr in ROADMAP_CONTACT_GATES.items()}
    return out


def main() -> None:
    line = "=" * 96
    print(line)
    print("DFV-GAC: Gripper-Aware Adaptive Control for DFV-SR (proxy simulation)")
    print(line)
    print(f"seed={SEED} | dt={DT*1e3:.1f}ms | horizon={T_HORIZON:.2f}s | "
          f"mu_prior={MU_PRIOR} | safety_margin={SAFETY_MARGIN} | u_max={U_MAX}N")
    print(f"mu~U{MU_RANGE}, mass~U{MASS_RANGE}, f_crush~U{CRUSH_RANGE}")

    mc = run_monte_carlo(240)
    print("\n[1] Monte Carlo grasp comparison (n=240 episodes/controller)")
    print(f"{'Controller':<28}{'Success%':>10}{'Drop%':>8}{'Crush%':>8}"
          f"{'Slip%':>7}{'Gross%':>8}{'Slip(mm)':>10}{'Overhead%':>11}{'Recover(ms)':>12}")
    print("-" * 105)
    for cname, rr in mc.items():
        s = summarize(rr)
        print(f"{cname:<28}{s['success']:>9.1f}%{s['dropped']:>7.1f}%{s['crushed']:>7.1f}%"
              f"{s['slip_rate']:>6.1f}%{s['gross_slip_rate']:>7.1f}%{s['mean_slip_mm']:>10.3f}"
              f"{s['overhead']:>10.1f}%{s['adapt_ms']:>11.2f}")

    print("\n[2] Success% by friction band (contact-phase robustness)")
    print(f"{'Band':<22}{'Fixed':>10}{'Adaptive':>11}{'Proposed':>11}{'Oracle':>10}")
    print("-" * 70)
    for band, res in friction_band_table():
        print(f"{band:<22}"
              f"{res['Fixed mu-prior']['success']:>9.1f}%"
              f"{res['Adaptive (slip-up only)']['success']:>10.1f}%"
              f"{res['Proposed Slip-Boundary']['success']:>10.1f}%"
              f"{res['Oracle (known mu)']['success']:>9.1f}%")

    print("\n[3] Roadmap contact gates passed at global success rate")
    gates = roadmap_gate_check(mc)
    stages = list(ROADMAP_CONTACT_GATES.keys())
    print(f"{'Controller':<28}" + "".join(f"{s:>16}" for s in stages))
    print("-" * 96)
    for cname, g in gates.items():
        print(f"{cname:<28}" + "".join(
            f"{(ROADMAP_CONTACT_GATES[s]):>7.2f}:{'Y' if g[s] else 'N':<7}" for s in stages))

    rel, mae = stiffness_identification()
    print("\n[4] Contact stiffness RLS identification (30 trials, lambda=0.995)")
    print(f"  mean relative error = {100*rel:.2f}% | mean absolute error = {mae:.2f} N/m")

    # latency accounting (analytic proxy per control step)
    budget = {
        "slip-boundary adaptive law": 0.04,
        "force PI shaping": 0.01,
        "sensor/IO & safety projection": 0.05,
    }
    total = sum(budget.values())
    print("\n[5] Per-step control budget (analytic proxy, 500 Hz loop = 2.00 ms/step)")
    for k, v in budget.items():
        print(f"  {k:<32}{v:>7.2f} ms")
    print(f"  {'total':<32}{total:>7.2f} ms  (margin {2.0-total:.2f} ms, "
          f"{'OK' if total < 2.0 else 'OVER'} within 2ms step)")

    print("\n[Key takeaways]")
    s_fixed = summarize(mc["Fixed mu-prior"])
    s_ad = summarize(mc["Adaptive (slip-up only)"])
    s_prop = summarize(mc["Proposed Slip-Boundary"])
    s_orc = summarize(mc["Oracle (known mu)"])
    print(f"  - Proposed grasp success {s_prop['success']:.1f}% vs Fixed "
          f"{s_fixed['success']:.1f}% / slip-up-only {s_ad['success']:.1f}% / Oracle {s_orc['success']:.1f}%")
    print(f"  - Proposed force overhead {s_prop['overhead']:.1f}% vs slip-up-only "
          f"{s_ad['overhead']:.1f}% / Oracle {s_orc['overhead']:.1f}% "
          f"(Fixed {s_fixed['overhead']:.1f}% is low only because it under-grips and drops {s_fixed['dropped']:.1f}%)")
    print(f"  - Proposed mean first-slip recovery {s_prop['adapt_ms']:.1f} ms, "
          f"mean slip {s_prop['mean_slip_mm']:.3f} mm (no drop threshold 10 mm)")
    print(f"  - Roadmap contact gates: Fixed passes "
          f"{sum(gates['Fixed mu-prior'].values())}/{len(stages)}, Proposed passes "
          f"{sum(gates['Proposed Slip-Boundary'].values())}/{len(stages)}")


if __name__ == "__main__":
    main()
