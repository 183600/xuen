#!/usr/bin/env python3
"""XCL-EMBC: eXplainable Closed-Loop EMBC.

可解释性（解释证书 + 独立验证器的保真度监测）作为闭环控制信号：
快环做规则约束下的动作选择与安全护盾，慢环根据解释-现实残差在线校准
风险模型并回退到保守交互动作。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

ACTIONS = ("fast", "slow", "ask", "wait", "defer")

SPEED_RISK = {"fast": 0.25, "slow": 0.10, "ask": 0.02, "wait": 0.0, "defer": 0.0}
SPEED_LEVEL = {"fast": 1.0, "slow": 0.5, "ask": 0.0, "wait": 0.0, "defer": 0.0}
PROGRESS = {"fast": 1.0, "slow": 0.55, "ask": 0.10, "wait": 0.02, "defer": 0.0}
ENERGY = {"fast": 0.30, "slow": 0.12, "ask": 0.03, "wait": 0.02, "defer": 0.01}
INTERACTION = {"fast": 0.0, "slow": 0.0, "ask": 1.0, "wait": 1.0, "defer": 1.0}

FEATURE_NAMES = ("progress", "safety", "affect", "energy", "interaction")
WEIGHTS = np.array([1.0, 25.0, 1.5, 0.3, 0.05])


@dataclass
class Affect:
    label: str = "calm"

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.6, "fatigued": 0.75}[self.label]

    @property
    def margin_req(self) -> float:
        return {"calm": 0.30, "anxious": 0.50, "fatigued": 0.40}[self.label]


def estimate_risk(obs: Dict[str, float], calib: float) -> float:
    return float(np.clip(obs["collision"] + 0.5 * obs["slope"] + calib, 0.0, 1.0))


def true_risk(obs: Dict[str, float], drift: float) -> float:
    return float(np.clip(obs["collision"] + 0.5 * obs["slope"] + drift, 0.0, 1.0))


def true_margin(obs: Dict[str, float], action: str, affect: Affect,
                drift: float) -> float:
    fragile = float(obs.get("fragile", 0.0))
    return 1.0 - true_risk(obs, drift) - 0.4 * fragile - SPEED_RISK[action]


@dataclass
class Policy:
    weights: np.ndarray = field(default_factory=lambda: WEIGHTS.copy())

    def features(self, obs: Dict[str, float], action: str,
                 affect: Affect, risk_est: float) -> np.ndarray:
        fragile = float(obs.get("fragile", 0.0))
        margin = 1.0 - risk_est - 0.4 * fragile - SPEED_RISK[action]
        deficit = max(0.0, affect.margin_req - margin)
        affect_pen = max(0.0, SPEED_LEVEL[action] - affect.speed_cap)
        return np.array([
            PROGRESS[action],
            -deficit,
            -affect_pen,
            -ENERGY[action],
            -INTERACTION[action],
        ])

    def scores(self, obs: Dict[str, float], affect: Affect,
               risk_est: float) -> Dict[str, float]:
        return {a: float(self.weights @ self.features(obs, a, affect, risk_est))
                for a in ACTIONS}

    def act(self, obs: Dict[str, float], affect: Affect,
            risk_est: float) -> str:
        scores = self.scores(obs, affect, risk_est)
        return max(ACTIONS, key=lambda a: scores[a])


@dataclass
class ExplanationCertificate:
    action: str
    runner_up: str
    margin: float
    attributions: Dict[str, float]
    counterfactual: Dict[str, object]
    rule_provenance: Dict[str, bool]
    predicted_margin: float
    shield: bool = False
    fidelity: float = 1.0

    @property
    def completeness_gap(self) -> float:
        return abs(sum(self.attributions.values()) - self.margin)


class Explainer:
    def __init__(self, policy: Policy):
        self.policy = policy

    def _act_with(self, obs: Dict[str, float], affect: Affect,
                  calib: float) -> str:
        return self.policy.act(obs, affect, estimate_risk(obs, calib))

    def counterfactual(self, obs: Dict[str, float], affect: Affect,
                       calib: float, base_action: str) -> Dict[str, object]:
        best: Optional[Tuple[float, Dict[str, object]]] = None
        fragile = float(obs.get("fragile", 0.0))
        if fragile < 1.0:
            obs2 = dict(obs)
            obs2["fragile"] = 1.0
            flipped = self._act_with(obs2, affect, calib)
            if flipped != base_action:
                best = (1.0 - fragile, {
                    "feature": "fragile", "delta": 1.0 - fragile,
                    "cost": 1.0 - fragile, "flips_to": flipped,
                })
        if base_action != "fast" or best is None:
            for delta in np.linspace(0.01, 0.60, 60):
                obs2 = dict(obs)
                obs2["collision"] = float(np.clip(obs["collision"] + delta, 0.0, 1.0))
                flipped = self._act_with(obs2, affect, calib)
                if flipped != base_action:
                    cand = (float(delta), {
                        "feature": "collision", "delta": float(delta),
                        "cost": float(delta), "flips_to": flipped,
                    })
                    if best is None or cand[0] < best[0]:
                        best = cand
                    break
        if best is None:
            return {"feature": None, "delta": float("inf"),
                    "cost": float("inf"), "flips_to": base_action}
        return best[1]

    def explain(self, obs: Dict[str, float], affect: Affect,
                calib: float, shield: bool = False) -> ExplanationCertificate:
        risk_est = estimate_risk(obs, calib)
        scores = self.policy.scores(obs, affect, risk_est)
        ordered = sorted(ACTIONS, key=lambda a: scores[a], reverse=True)
        a, b = ordered[0], ordered[1]
        fa = self.policy.features(obs, a, affect, risk_est)
        fb = self.policy.features(obs, b, affect, risk_est)
        contrib = self.policy.weights * (fa - fb)
        attr = {n: float(c) for n, c in zip(FEATURE_NAMES, contrib)}
        margin = float(scores[a] - scores[b])
        fragile = float(obs.get("fragile", 0.0))
        pred_margin = 1.0 - risk_est - 0.4 * fragile - SPEED_RISK[a]
        rules = {
            "safety_margin_ok": bool(pred_margin >= affect.margin_req),
            "affect_speed_ok": bool(SPEED_LEVEL[a] <= affect.speed_cap + 1e-9),
            "battery_ok": bool(obs.get("battery", 1.0) > 0.1),
        }
        cf = self.counterfactual(obs, affect, calib, a)
        return ExplanationCertificate(
            action=a, runner_up=b, margin=margin, attributions=attr,
            counterfactual=cf, rule_provenance=rules,
            predicted_margin=pred_margin, shield=shield,
        )


@dataclass
class StepRecord:
    t: int
    action: str
    drift: float
    residual: float
    fidelity: float
    violated: bool
    violate_mag: float
    calib: float
    shield: bool
    lyapunov: float
    progress: float


class ClosedLoopController:
    def __init__(self, policy: Policy, explainer: Explainer, affect: Affect,
                 eta: float = 0.5, fid_threshold: float = 0.97,
                 closed_loop: bool = True, self_certified: bool = False):
        self.policy = policy
        self.explainer = explainer
        self.affect = affect
        self.eta = eta
        self.fid_threshold = fid_threshold
        self.closed_loop = closed_loop
        self.self_certified = self_certified
        self.calib = 0.0

    def reset(self) -> None:
        self.calib = 0.0

    def step(self, obs: Dict[str, float], drift: float,
             t: int = 0) -> Tuple[StepRecord, ExplanationCertificate]:
        obs_risk = true_risk(obs, drift)
        est_risk = estimate_risk(obs, self.calib)
        observed_risk = est_risk if self.self_certified else obs_risk
        residual = float(observed_risk - est_risk)
        fidelity = float(np.clip(1.0 - abs(residual), 0.0, 1.0))
        intervene = bool(self.closed_loop and fidelity < self.fid_threshold)
        if intervene:
            action = "ask"
        else:
            action = self.policy.act(obs, self.affect, est_risk)
        cert = self.explainer.explain(obs, self.affect, self.calib,
                                      shield=intervene)
        cert.fidelity = fidelity

        margin_true = true_margin(obs, action, self.affect, drift)
        violate_mag = max(0.0, self.affect.margin_req - margin_true)
        violated = violate_mag > 1e-9
        lyapunov = residual ** 2 + violate_mag ** 2

        if self.closed_loop and not self.self_certified:
            self.calib = float(np.clip(self.calib + self.eta * residual, 0.0, 1.0))

        rec = StepRecord(
            t=t, action=action, drift=drift, residual=residual,
            fidelity=fidelity, violated=violated, violate_mag=violate_mag,
            calib=self.calib, shield=intervene, lyapunov=lyapunov,
            progress=PROGRESS[action] if not violated else PROGRESS[action],
        )
        return rec, cert


def drift_at(t: int) -> float:
    if t < 10:
        return 0.0
    return min(0.30, 0.075 * (t - 9))


def base_obs() -> Dict[str, float]:
    return {"collision": 0.15, "slope": 0.20, "fragile": 0.0,
            "battery": 0.90}


def run_episode(mode: str, affect: Affect, T: int = 30) -> Dict[str, object]:
    policy = Policy()
    explainer = Explainer(policy)
    if mode == "open_loop":
        ctrl = ClosedLoopController(policy, explainer, affect, closed_loop=False)
    elif mode == "posthoc":
        ctrl = ClosedLoopController(policy, explainer, affect, closed_loop=False)
    elif mode == "self_certified":
        ctrl = ClosedLoopController(policy, explainer, affect,
                                    closed_loop=True, self_certified=True)
    else:
        ctrl = ClosedLoopController(policy, explainer, affect, closed_loop=True)

    obs = base_obs()
    records: List[StepRecord] = []
    certs: List[ExplanationCertificate] = []
    for t in range(T):
        rec, cert = ctrl.step(obs, drift_at(t), t)
        records.append(rec)
        certs.append(cert)

    progress = sum(r.progress for r in records)
    violations = sum(1 for r in records if r.violated)
    mean_fidelity = float(np.mean([r.fidelity for r in records]))
    shield_steps = sum(1 for r in records if r.shield)
    constrained = progress - 5.0 * violations
    return {
        "mode": mode,
        "records": records,
        "certs": certs,
        "progress": progress,
        "violations": violations,
        "constrained_score": constrained,
        "mean_fidelity": mean_fidelity,
        "shield_steps": shield_steps,
    }


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] 解释证书：线性归因完整性 + 最小反事实 + 规则溯源")
    policy = Policy()
    explainer = Explainer(policy)
    obs = base_obs()
    calm = Affect("calm")
    cert = explainer.explain(obs, calm, calib=0.0)
    print(f"  action={cert.action} runner_up={cert.runner_up} margin={cert.margin:.4f}")
    print(f"  attributions={ {k: round(v, 4) for k, v in cert.attributions.items()} }")
    print(f"  completeness_gap={cert.completeness_gap:.2e} (应≈0)")
    print(f"  counterfactual={cert.counterfactual}")
    print(f"  rules={cert.rule_provenance} predicted_margin={cert.predicted_margin:.3f}")

    print("-" * 78)
    cert_anx = explainer.explain(obs, Affect("anxious"), calib=0.0)
    print(f"  [anxious] action={cert_anx.action} runner_up={cert_anx.runner_up} "
          f"margin={cert_anx.margin:.4f}")
    print(f"  [anxious] attributions="
          f"{ {k: round(v, 4) for k, v in cert_anx.attributions.items()} }")

    print("=" * 78)
    print("[Demo 2] 闭环对比：漂移从 t=10 起 ramp 到 0.30（风险传感器失配）")
    print(f"  {'mode':<16s} {'progress':>9s} {'viol':>5s} {'constr':>8s} "
          f"{'meanFid':>8s} {'shield':>7s}")
    results = {}
    for mode in ("open_loop", "posthoc", "xcl", "self_certified"):
        res = run_episode(mode, calm)
        results[mode] = res
        print(f"  {mode:<16s} {res['progress']:9.2f} {res['violations']:5d} "
              f"{res['constrained_score']:8.2f} {res['mean_fidelity']:8.3f} "
              f"{res['shield_steps']:7d}")

    print("-" * 78)
    print("[Demo 3] XCL 闭环轨迹（t=8..18）：监测→护盾回退→校准→恢复")
    print(f"  {'t':>3s} {'drift':>6s} {'resid':>7s} {'fid':>6s} {'action':>6s} "
          f"{'shield':>6s} {'calib':>6s} {'viol':>5s} {'V_Lyap':>9s}")
    for r in results["xcl"]["records"][8:19]:
        print(f"  {r.t:3d} {r.drift:6.3f} {r.residual:7.3f} {r.fidelity:6.3f} "
              f"{r.action:>6s} {str(r.shield):>6s} {r.calib:6.3f} "
              f"{str(r.violated):>5s} {r.lyapunov:9.5f}")

    xcl = results["xcl"]["records"]
    v_seq = [r.lyapunov for r in xcl if r.t >= 13]
    contracting = all(v_seq[i + 1] < v_seq[i] + 1e-12 for i in range(len(v_seq) - 1)) \
        if any(r.drift >= 0.30 for r in xcl) else False
    print(f"  calib 收敛终值={xcl[-1].calib:.4f} (真实 drift=0.300)")
    print(f"  t>=14 Lyapunov 单调下降? {contracting}  "
          f"V(14)={xcl[14].lyapunov:.5f} V(29)={xcl[29].lyapunov:.5f}")

    print("-" * 78)
    print("[Demo 4] 消融：自证式解释器（校验器与策略共享同一偏差）")
    self_res = results["self_certified"]
    print(f"  mean_fidelity={self_res['mean_fidelity']:.3f} "
          f"violations={self_res['violations']} "
          f"shield_steps={self_res['shield_steps']} "
          f"→ 自证闭环退化为开环，暴露最大风险")
    print("=" * 78)


if __name__ == "__main__":
    demo()
