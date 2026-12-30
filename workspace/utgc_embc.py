from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from math import erf, sqrt, log, pi
import numpy as np


# ==================== 基础模型 ====================

@dataclass
class AffectPrior:
    label: str
    margin_boost: float
    speed_cap: float
    comfort_shift: float


AFFECT_PRIORS: Dict[str, AffectPrior] = {
    "calm": AffectPrior("calm", 0.05, 1.00, 0.0),
    "anxious": AffectPrior("anxious", 0.18, 0.55, -6.0),
    "excited": AffectPrior("excited", 0.08, 1.10, -2.0),
    "fatigued": AffectPrior("fatigued", 0.12, 0.70, -4.0),
}


@dataclass
class ObjectSpec:
    mass: float
    friction: float
    accel: float
    fragile: bool
    damage_force: float

    @property
    def required_normal_force(self) -> float:
        return self.mass * (9.81 + self.accel) / max(self.friction, 0.05)


@dataclass
class GripperConfig:
    force_cap: float = 40.0
    nominal_force: float = 15.0
    margin: float = 1.15
    reflex_gain: float = 4.0
    reflex_allowance: float = 8.0
    slip_reflex: bool = True
    load_feedforward: bool = True


# ==================== 用户测试：分层网格贝叶斯 + 主动选样 ====================

def _phi(z: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.vectorize(erf)(z / sqrt(2.0)))


class ComfortPosterior:
    """对某一情感条件下的用户舒适力阈值 theta 做网格贝叶斯更新。"""

    def __init__(self, grid: np.ndarray, prior_mean: float, prior_sd: float,
                 obs_sd: float = 2.0):
        self.grid = grid
        self.obs_sd = obs_sd
        logp = -0.5 * ((grid - prior_mean) / prior_sd) ** 2
        self.logp = logp - logp.max()
        self.logp -= log(np.exp(self.logp).sum())

    def probs(self) -> np.ndarray:
        p = np.exp(self.logp)
        return p / p.sum()

    def entropy(self) -> float:
        p = self.probs()
        return float(-(p * np.log(p + 1e-12)).sum())

    def mean(self) -> float:
        return float((self.probs() * self.grid).sum())

    def var(self) -> float:
        m = self.mean()
        return float((self.probs() * (self.grid - m) ** 2).sum())

    def predict_ok(self, force: float) -> float:
        p = self.probs()
        return float((p * _phi((self.grid - force) / self.obs_sd)).sum())

    def update(self, force: float, ok: bool) -> None:
        p_ok = _phi((self.grid - force) / self.obs_sd)
        lik = p_ok if ok else (1.0 - p_ok)
        self.logp += np.log(lik + 1e-12)
        self.logp -= self.logp.max()
        self.logp -= log(np.exp(self.logp).sum())

    def clone(self) -> "ComfortPosterior":
        c = ComfortPosterior(self.grid, float(self.grid.mean()), 20.0, self.obs_sd)
        c.logp = self.logp.copy()
        return c

    def expected_info_gain(self, force: float) -> float:
        """I(theta; y | force): 查询该力值带来的期望熵下降。"""
        p_ok = self.predict_ok(force)
        post_ok = self.clone(); post_ok.update(force, True)
        post_fail = self.clone(); post_fail.update(force, False)
        return self.entropy() - (p_ok * post_ok.entropy()
                                 + (1.0 - p_ok) * post_fail.entropy())

    def sample_threshold(self, rng: np.random.Generator) -> float:
        return float(rng.choice(self.grid, p=self.probs()))

    def quantile(self, q: float) -> float:
        p = self.probs()
        c = np.cumsum(p)
        return float(self.grid[np.searchsorted(c, q)])


class UserTestCalibrator:
    """输出每个情感条件下的保守舒适力上界（有限样本分位数 / 共形式下界）。"""

    def __init__(self, affect: AffectPrior, seed: int = 0):
        self.affect = affect
        self.rng = np.random.default_rng(seed)
        self.grid = np.linspace(2.0, 42.0, 81)
        prior_mean = 24.0 + affect.comfort_shift
        self.posterior = ComfortPosterior(self.grid, prior_mean, 6.0, obs_sd=2.0)
        self.observed_thresholds: List[float] = []
        self.user_estimates: List[float] = []
        self.true_thresholds: List[float] = []
        self.queries: List[float] = []

    def query(self, force: float, user_threshold: float) -> bool:
        ok = bool(force <= user_threshold)
        self.posterior.update(force, ok)
        self.queries.append(force)
        if ok:
            self.observed_thresholds.append(force)
        return ok

    def estimate_user_threshold(self, forces: List[float],
                                responses: List[bool]) -> float:
        accepted = [f for f, ok in zip(forces, responses) if ok]
        rejected = [f for f, ok in zip(forces, responses) if not ok]
        lo = max(accepted) if accepted else 2.0
        hi = min(rejected) if rejected else 42.0
        est = 0.5 * (lo + hi)
        self.user_estimates.append(float(est))
        return float(est)

    def choose_query(self, active: bool, force_grid: np.ndarray,
                     risk_weight: Dict[float, float] = None) -> float:
        if not active:
            return float(self.rng.choice(force_grid))
        gains = np.array([self.posterior.expected_info_gain(float(f))
                          for f in force_grid])
        if risk_weight is not None:
            gains = gains * np.array([risk_weight[float(f)] for f in force_grid])
        gains = np.clip(gains, 0.0, None)
        if gains.sum() <= 0:
            return float(self.rng.choice(force_grid))
        return float(self.rng.choice(force_grid, p=gains / gains.sum()))

    def conservative_cap(self, alpha: float = 0.85) -> float:
        if not self.user_estimates:
            est = self.posterior.quantile(1.0 - alpha)
            return float(max(3.0, est))
        ordered = sorted(self.user_estimates)
        n = len(ordered)
        k = max(1, int(np.floor((n + 1) * (1.0 - alpha))) - 1)
        return float(max(3.0, ordered[min(k, n) - 1]))


# ==================== 夹爪控制：阻抗 + 滑移反射 + 截止约束 ====================

class GripperController:
    def __init__(self, config: GripperConfig):
        self.config = config
        self.force = config.nominal_force
        self.slip_events = 0
        self.slip_recovered = 0

    def reset(self, initial_force: Optional[float] = None) -> None:
        self.force = self.config.nominal_force if initial_force is None else initial_force
        self.slip_events = 0
        self.slip_recovered = 0

    def step(self, obj: ObjectSpec, control_cap: float,
             user_comfort_threshold: float, latency: float = 0.0,
             safety_precedence: bool = False) -> Dict[str, Any]:
        req = obj.required_normal_force * (1.0 + 0.35 * latency)
        cfg = self.config
        cap_ctrl = min(cfg.force_cap, max(control_cap, 3.0))
        if obj.fragile:
            cap_ctrl = min(cap_ctrl, obj.damage_force * 0.95)

        if cfg.load_feedforward:
            req_est = req * (1.0 + 0.15 * latency)
            target = req_est * cfg.margin
        else:
            target = cfg.nominal_force

        self.force = min(target, cap_ctrl)
        slip = self.force < req
        if slip:
            self.slip_events += 1
            if cfg.slip_reflex:
                damage_limit = (obj.damage_force * 0.95
                                if obj.fragile else cfg.force_cap)
                if safety_precedence:
                    boost_cap = min(cfg.force_cap, req, damage_limit)
                else:
                    boost_cap = min(cfg.force_cap,
                                    cap_ctrl + cfg.reflex_allowance)
                for _ in range(3):
                    if self.force >= req:
                        break
                    self.force = min(self.force + cfg.reflex_gain, boost_cap)
                if self.force >= req:
                    self.slip_recovered += 1
                    slip = False

        damage = obj.fragile and self.force > obj.damage_force
        comfort_violation = self.force > user_comfort_threshold
        success = (not slip) and (not damage)
        return {
            "force": float(self.force),
            "required": float(req),
            "slip": bool(slip),
            "damage": bool(damage),
            "comfort_violation": bool(comfort_violation),
            "success": bool(success),
            "force_cap_used": float(cap_ctrl),
        }


def simulate_episode(gripper: GripperController, obj: ObjectSpec,
                     control_cap: float, user_threshold: float,
                     latency: float, affect: AffectPrior,
                     safety_precedence: bool = False) -> Dict[str, Any]:
    out = gripper.step(obj, control_cap, user_threshold, latency,
                       safety_precedence=safety_precedence)
    return out


# ==================== 用户测试实验 ====================

def generate_user_threshold(affect: AffectPrior,
                            rng: np.random.Generator) -> float:
    return float(34.0 + affect.comfort_shift + rng.normal(0.0, 3.5))


def calibrate_affect(affect: AffectPrior, n_users: int, queries_per_user: int,
                     active: bool, seed: int = 0) -> UserTestCalibrator:
    rng = np.random.default_rng(seed)
    cal = UserTestCalibrator(affect, seed=seed)
    force_candidates = np.linspace(4.0, 38.0, 18)
    for _ in range(n_users):
        theta = generate_user_threshold(affect, rng)
        cal.true_thresholds.append(theta)
        lo, hi = 2.0, 42.0
        user_forces: List[float] = []
        user_resps: List[bool] = []
        for _ in range(queries_per_user):
            if active:
                f = 0.5 * (lo + hi)
            else:
                f = float(rng.choice(force_candidates))
            ok = cal.query(f, theta)
            user_forces.append(f)
            user_resps.append(ok)
            if ok:
                lo = max(lo, f)
            else:
                hi = min(hi, f)
        cal.estimate_user_threshold(user_forces, user_resps)
    return cal


def evaluate_cap(cal: UserTestCalibrator, affect: AffectPrior,
                 n_heldout: int = 200, alpha: float = 0.85,
                 seed: int = 99) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    cap = cal.conservative_cap(alpha)
    heldout = np.array([generate_user_threshold(affect, rng)
                        for _ in range(n_heldout)])
    coverage = float((heldout >= cap).mean())
    return {"cap": cap, "coverage": coverage}


def run_user_test_ablation(seed: int = 7) -> List[Dict[str, Any]]:
    results = []
    for affect in AFFECT_PRIORS.values():
        for active in (False, True):
            cal = calibrate_affect(affect, n_users=24, queries_per_user=4,
                                   active=active, seed=seed)
            ev = evaluate_cap(cal, affect, n_heldout=1000, seed=seed + 1)
            mae = float(np.mean(np.abs(np.array(cal.user_estimates)
                                       - np.array(cal.true_thresholds))))
            results.append({
                "affect": affect.label,
                "mode": "active" if active else "random",
                "entropy": round(cal.posterior.entropy(), 3),
                "mae": round(mae, 2),
                "queries": len(cal.queries),
                "cap": round(ev["cap"], 2),
                "coverage": round(ev["coverage"], 3),
            })
    return results


# ==================== 完整对比实验 ====================

@dataclass
class EvalConfig:
    n_episodes: int = 600
    latency_profiles: Dict[str, float] = field(default_factory=lambda: {
        "LAN": 0.02, "WiFi": 0.12, "Congested": 0.60
    })
    seed: int = 0


def make_object(rng: np.random.Generator) -> ObjectSpec:
    mass = float(rng.uniform(0.2, 1.2))
    friction = float(rng.uniform(0.28, 0.60))
    accel = float(rng.uniform(0.0, 3.0))
    fragile = bool(rng.random() < 0.35)
    return ObjectSpec(mass, friction, accel, fragile, damage_force=32.0)


def evaluate_strategy(strategy: str, seed: int = 0,
                      n_episodes: int = 600,
                      latency: float = 0.12,
                      calibrated_caps: Dict[str, float] = None) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    cfg = GripperConfig()
    if strategy == "fixed_grip":
        cfg.slip_reflex = False
        cfg.load_feedforward = False
        cfg.nominal_force = 16.0
    elif strategy == "adaptive_grip":
        cfg.slip_reflex = True
        cfg.load_feedforward = True
    elif strategy == "calibrated_only":
        cfg.slip_reflex = False
        cfg.load_feedforward = True
    elif strategy == "utgc":
        cfg.slip_reflex = True
        cfg.load_feedforward = True
        cfg.reflex_allowance = 10.0

    gripper = GripperController(cfg)
    counts = {"success": 0, "slip": 0, "damage": 0,
              "comfort_violation": 0, "slip_recovered": 0}
    forces = []
    for _ in range(n_episodes):
        obj = make_object(rng)
        affect = AFFECT_PRIORS[rng.choice(list(AFFECT_PRIORS.keys()))]
        user_theta = generate_user_threshold(affect, rng)
        if strategy in ("calibrated_only", "utgc") and calibrated_caps:
            cap = calibrated_caps[affect.label]
        elif strategy == "adaptive_grip":
            cap = 40.0
        else:
            cap = 25.0
        if strategy == "fixed_grip":
            cap = 20.0
        safety = (strategy == "utgc")
        out = simulate_episode(gripper, obj, cap, user_theta, latency, affect,
                               safety_precedence=safety)
        counts["success"] += int(out["success"])
        counts["slip"] += int(out["slip"])
        counts["damage"] += int(out["damage"])
        counts["comfort_violation"] += int(out["comfort_violation"])
        counts["slip_recovered"] += int(gripper.slip_recovered > 0)
        forces.append(out["force"])
        gripper.slip_recovered = 0
    return {
        "strategy": strategy,
        "success_rate": round(counts["success"] / n_episodes, 3),
        "slip_rate": round(counts["slip"] / n_episodes, 3),
        "damage_rate": round(counts["damage"] / n_episodes, 3),
        "comfort_violation_rate": round(counts["comfort_violation"] / n_episodes, 3),
        "reflex_rescue_rate": round(counts["slip_recovered"] / n_episodes, 3),
        "mean_force": round(float(np.mean(forces)), 2),
    }


def build_calibrated_caps(seed: int = 123) -> Dict[str, float]:
    caps = {}
    for i, affect in enumerate(AFFECT_PRIORS.values()):
        cal = calibrate_affect(affect, n_users=24, queries_per_user=5,
                               active=True, seed=seed + i)
        caps[affect.label] = cal.conservative_cap(0.85)
    return caps


def demo() -> None:
    print("=" * 78)
    print("[Self-check 1] 网格贝叶斯舒适阈值更新：熵下降、后验均值逼近真值")
    cal = UserTestCalibrator(AFFECT_PRIORS["calm"], seed=1)
    h0 = cal.posterior.entropy()
    true_theta = 25.0
    for f in (16.0, 21.0, 24.5, 27.0):
        cal.query(f, true_theta)
    print(f"  entropy: {h0:.3f} -> {cal.posterior.entropy():.3f}, "
          f"posterior_mean={cal.posterior.mean():.2f} (true={true_theta})")
    print("=" * 78)

    print("[Self-check 2] 主动选样 vs 随机选样（同查询预算）")
    abl = run_user_test_ablation(seed=7)
    for r in abl:
        print(f"  {r['affect']:<9s} {r['mode']:<6s} entropy={r['entropy']:.3f} "
              f"mae={r['mae']:.2f}N cap={r['cap']:.2f} coverage={r['coverage']:.3f}")
    avg = {m: np.mean([r["mae"] for r in abl if r["mode"] == m])
           for m in ("random", "active")}
    print(f"  mean threshold MAE: random={avg['random']:.2f}N, active={avg['active']:.2f}N")
    print("=" * 78)

    print("[Self-check 3] 共形式有限样本舒适上界覆盖率")
    for i, affect in enumerate(AFFECT_PRIORS.values()):
        cal = calibrate_affect(affect, n_users=24, queries_per_user=5,
                               active=True, seed=20 + i)
        ev = evaluate_cap(cal, affect, n_heldout=1000, alpha=0.85, seed=50 + i)
        print(f"  {affect.label:<9s} cap={ev['cap']:.2f}N "
              f"heldout_coverage={ev['coverage']:.3f} (target >= 0.85)")
    print("=" * 78)

    print("[Self-check 4] 滑移反射：固定力 vs 自适应前馈+反射")
    obj = ObjectSpec(mass=0.9, friction=0.32, accel=2.5, fragile=False,
                     damage_force=40.0)
    for name, cfg, safety in (
        ("fixed", GripperConfig(nominal_force=16.0, slip_reflex=False,
                                load_feedforward=False), False),
        ("adaptive", GripperConfig(slip_reflex=True, load_feedforward=True), True),
    ):
        g = GripperController(cfg)
        out = simulate_episode(g, obj, 25.0, 30.0, 0.12,
                               AFFECT_PRIORS["calm"],
                               safety_precedence=safety)
        print(f"  {name:<8s} req={out['required']:.1f}N force={out['force']:.1f}N "
              f"slip={out['slip']} success={out['success']} "
              f"reflex_events={g.slip_events} recovered={g.slip_recovered}")
    print("=" * 78)

    print("[Self-check 5] 四策略对比（600 episodes, WiFi 延迟 0.12s）")
    caps = build_calibrated_caps()
    print("  calibrated caps:", {k: round(v, 2) for k, v in caps.items()})
    header = (f"{'strategy':<16s} {'success':>8s} {'slip':>6s} {'damage':>7s} "
              f"{'comfort':>8s} {'rescue':>7s} {'force':>7s}")
    print(header)
    for strategy in ("fixed_grip", "adaptive_grip", "calibrated_only", "utgc"):
        res = evaluate_strategy(strategy, seed=3, n_episodes=600,
                                latency=0.12, calibrated_caps=caps)
        print(f"{res['strategy']:<16s} {res['success_rate']:>8.3f} "
              f"{res['slip_rate']:>6.3f} {res['damage_rate']:>7.3f} "
              f"{res['comfort_violation_rate']:>8.3f} "
              f"{res['reflex_rescue_rate']:>7.3f} {res['mean_force']:>7.2f}")
    print("=" * 78)

    print("[Self-check 6] 跨延迟档位稳健性（UTGC vs calibrated_only）")
    print(f"{'latency':<10s} {'strategy':<16s} {'success':>8s} {'slip':>6s} {'comfort':>8s}")
    for name, lat in (("LAN", 0.02), ("WiFi", 0.12), ("Congested", 0.60)):
        for strategy in ("calibrated_only", "utgc"):
            res = evaluate_strategy(strategy, seed=11, n_episodes=500,
                                    latency=lat, calibrated_caps=caps)
            print(f"{name:<10s} {strategy:<16s} {res['success_rate']:>8.3f} "
                  f"{res['slip_rate']:>6.3f} {res['comfort_violation_rate']:>8.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
