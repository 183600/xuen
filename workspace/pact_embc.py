from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Any
import numpy as np


# ==================== 1. 专利布局：权利要求特征图与设计绕行 ====================

@dataclass
class Patent:
    pid: str
    holder: str
    claims: Set[str]
    jurisdiction: str = "CN"
    active: bool = True
    blocking: bool = True
    license_cost: float = 0.5
    litigation_prob: float = 0.3
    expiry_years: float = 5.0


@dataclass
class Module:
    name: str
    kind: str
    features: Set[str]
    energy: float
    risk: float
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)
    calibration_criticality: float = 0.5
    fto_label: bool = True

    def switch_cost_to(self, other: "Module") -> float:
        if other.name == self.name:
            return 0.0
        return self.switch_cost.get(other.name, 0.5)


class PatentLandscape:
    def __init__(self, patents: List[Patent], jurisdiction: str = "CN"):
        self.patents = patents
        self.jurisdiction = jurisdiction

    def overlapping(self, module: Module) -> List[Patent]:
        out = []
        for p in self.patents:
            if not p.active or p.jurisdiction != self.jurisdiction:
                continue
            if p.claims & module.features:
                out.append(p)
        return out

    def fto_risk(self, module: Module) -> float:
        risk = 0.0
        for p in self.overlapping(module):
            if not p.blocking:
                continue
            overlap = len(p.claims & module.features) / max(1, len(p.claims))
            horizon_weight = 1.0 if p.expiry_years > 2.0 else 0.25
            risk += p.litigation_prob * overlap * horizon_weight
        return float(min(1.0, risk))

    def license_cost(self, module: Module) -> float:
        cost = 0.0
        for p in self.overlapping(module):
            if p.blocking:
                cost += p.license_cost * len(p.claims & module.features) / max(1, len(p.claims))
        return float(cost)

    def patent_penalty(self, module: Module, lambda_risk: float = 2.0,
                       lambda_license: float = 1.0) -> float:
        return lambda_risk * self.fto_risk(module) + lambda_license * self.license_cost(module)

    def design_around(self, module: Module, library: Dict[str, Module]) -> List[Module]:
        blocked = set()
        for p in self.overlapping(module):
            if p.blocking:
                blocked |= p.claims
        alts = []
        for cand in library.values():
            if cand.name == module.name or cand.kind != module.kind:
                continue
            if not (cand.applies_to & module.applies_to):
                continue
            if cand.features & blocked:
                continue
            if self.fto_risk(cand) < self.fto_risk(module):
                alts.append(cand)
        return alts


# ==================== 2. 传感器标定：随机游走偏置与 CUSUM 漂移检测 ====================

@dataclass
class SensorSpec:
    name: str
    dim: int
    noise_std: float
    drift_std: float
    recalib_time: float = 0.25
    criticality: float = 0.6
    feature_tag: str = ""


class CalibrationBelief:
    def __init__(self, spec: SensorSpec, init_std: float = 0.15):
        self.spec = spec
        self.theta = np.zeros(spec.dim)
        self.Sigma = np.eye(spec.dim) * init_std ** 2
        self.init_sigma = self.Sigma.copy()
        self.age = 0.0
        self.cusum = 0.0
        self.alert = False
        self.n_updates = 0

    def predict(self, dt: float) -> None:
        q = (self.spec.drift_std ** 2) * max(dt, 1e-6)
        self.Sigma = self.Sigma + np.eye(self.spec.dim) * q
        self.age += dt

    def update(self, residual: np.ndarray, dt: float = 1.0,
               cusum_k: float = 0.5, cusum_h: float = 8.0) -> float:
        self.predict(dt)
        r = np.asarray(residual, dtype=float)
        S = self.Sigma + np.eye(self.spec.dim) * (self.spec.noise_std ** 2)
        K = self.Sigma @ np.linalg.inv(S)
        self.theta = self.theta + K @ r
        self.Sigma = (np.eye(self.spec.dim) - K) @ self.Sigma
        innov = r - self.theta
        z2 = float(innov @ np.linalg.inv(S) @ innov) / self.spec.dim
        self.cusum = max(0.0, self.cusum + (z2 - 1.0 - cusum_k))
        self.alert = self.cusum > cusum_h
        self.n_updates += 1
        return z2

    def uncertainty(self) -> float:
        return float(np.sqrt(np.trace(self.Sigma) / self.spec.dim))

    def recalibrate(self) -> None:
        self.theta = np.zeros(self.spec.dim)
        self.Sigma = self.init_sigma.copy()
        self.age = 0.0
        self.cusum = 0.0
        self.alert = False


class CalibrationManager:
    def __init__(self, specs: List[SensorSpec], init_std: float = 0.15):
        self.beliefs = {s.name: CalibrationBelief(s, init_std) for s in specs}
        self.total_recalib_time = 0.0
        self.recalib_count = 0

    def observe(self, name: str, residual: np.ndarray, dt: float = 1.0) -> bool:
        return self.beliefs[name].update(residual, dt) > 0 and self.beliefs[name].alert

    def task_uncertainty(self, jacobians: Dict[str, np.ndarray]) -> float:
        total = 0.0
        for name, J in jacobians.items():
            if name not in self.beliefs:
                continue
            b = self.beliefs[name]
            proj = J @ b.Sigma @ J.T
            total += float(np.trace(proj)) * b.spec.criticality
        return float(np.sqrt(max(0.0, total)))

    def needs_calibration(self, threshold: float,
                          jacobians: Dict[str, np.ndarray]) -> List[str]:
        need = []
        for name, b in self.beliefs.items():
            u = b.uncertainty() * b.spec.criticality
            if b.alert or u > threshold:
                need.append(name)
        return need

    def recalibrate(self, name: str) -> float:
        b = self.beliefs[name]
        b.recalibrate()
        self.recalib_count += 1
        self.total_recalib_time += b.spec.recalib_time
        return b.spec.recalib_time

    def worst_uncertainty(self, jacobians: Dict[str, np.ndarray]) -> float:
        return self.task_uncertainty(jacobians)


# ==================== 3. 专利-标定感知选材 ====================

def module_margin(module: Module, state: Dict[str, Any],
                  calib_uncertainty: float) -> float:
    base = 0.95
    pen = 0.0
    pen += 0.10 * state.get("slope_deg", 0.0) / 30.0
    pen += 0.10 * state.get("roughness", 0.1)
    pen += 0.04 * state.get("speed_norm", 0.5)
    pen += 0.10 * module.risk
    pen += 0.35 * calib_uncertainty * module.calibration_criticality
    return float(max(0.0, min(1.0, base - pen)))


class PACTMaterialSelector:
    def __init__(self, library: Dict[str, Module], landscape: PatentLandscape,
                 calibration: CalibrationManager,
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5, lambda_pat: float = 1.5,
                 safety_margin: float = 0.30,
                 jacobians: Optional[Dict[str, np.ndarray]] = None,
                 binary_fto: bool = False):
        self.library = library
        self.landscape = landscape
        self.calibration = calibration
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.lambda_pat = lambda_pat
        self.safety_margin = safety_margin
        self.jacobians = jacobians or {}
        self.binary_fto = binary_fto
        self.last_module: Optional[Module] = None

    def select(self, chunk_type: str, state: Dict[str, Any],
               affect_margin_boost: float = 0.05,
               fto_risk_budget: float = 0.25) -> Tuple[Optional[Module], float, List[Tuple[Module, float]]]:
        calib_u = self.calibration.task_uncertainty(self.jacobians)
        req = self.safety_margin + affect_margin_boost + 0.20 * calib_u
        pool = [m for m in self.library.values()
                if chunk_type in m.applies_to or "any" in m.applies_to]
        candidates = []
        for m in pool:
            if self.binary_fto:
                if not m.fto_label:
                    continue
                pat_cost = 0.0
            else:
                if m.fto_label is False:
                    continue
                risk_pat = self.landscape.fto_risk(m)
                if risk_pat > fto_risk_budget:
                    continue
                pat_cost = self.landscape.patent_penalty(m)
            marg = module_margin(m, state, calib_u)
            if marg < req:
                continue
            sw = self.last_module.switch_cost_to(m) if self.last_module else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw
                    + self.lambda_pat * pat_cost
                    + 0.6 * calib_u * m.calibration_criticality)
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf"), []
        candidates.sort(key=lambda x: x[1])
        best, best_cost = candidates[0]
        self.last_module = best
        return best, best_cost, candidates


# ==================== 4. 集成控制器：标定块插入 + 专利/标定感知执行 ====================

@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: str
    passed: bool = False
    selected_module: Optional[Module] = None


class PACTController:
    def __init__(self, library: Dict[str, Module], landscape: PatentLandscape,
                 calibration: CalibrationManager, selector: PACTMaterialSelector,
                 calib_threshold: float = 0.16,
                 affect_margin_boost: float = 0.05):
        self.library = library
        self.landscape = landscape
        self.calibration = calibration
        self.selector = selector
        self.calib_threshold = calib_threshold
        self.affect_margin_boost = affect_margin_boost
        self.selector.affect_margin_boost = affect_margin_boost
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.calib_blocks: List[Dict[str, Any]] = []
        self.patent_violations = 0
        self.safety_violations = 0
        self.history: List[Dict[str, Any]] = []

    def plan(self, events: List[str]) -> List[Chunk]:
        mapping = {
            "reach_target": "approach", "grasp_success": "grasp",
            "carry_complete": "carry", "place_ok": "place",
            "handoff_complete": "handoff", "release_ok": "release",
        }
        self.chunks = [Chunk(f"chunk_{i}_{mapping.get(e, 'other')}",
                             mapping.get(e, "other"), e)
                       for i, e in enumerate(events)]
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    def maybe_calibrate(self, state: Dict[str, Any]) -> bool:
        need = self.calibration.needs_calibration(self.calib_threshold,
                                                  self.selector.jacobians)
        if not need:
            return False
        for name in need:
            t = self.calibration.recalibrate(name)
            self.calib_blocks.append({
                "chunk": self.chunk_idx,
                "sensor": name,
                "time": t,
                "reason": "cusum_alert_or_uncertainty",
            })
        self.selector.last_module = None
        return True

    def select_and_verify(self, state: Dict[str, Any],
                          verify_ok: bool) -> Dict[str, Any]:
        chunk = self.current_chunk()
        if chunk is None:
            return {"done": True}
        calibrated = self.maybe_calibrate(state)
        m, cost, cands = self.selector.select(chunk.chunk_type, state,
                                              self.affect_margin_boost)
        chunk.selected_module = m
        calib_u = self.calibration.task_uncertainty(self.selector.jacobians)
        pat_ok = m is not None and self.landscape.fto_risk(m) <= 0.25
        if m is not None and not pat_ok:
            self.patent_violations += 1
        calib_ok = calib_u <= 0.35
        ok = bool(verify_ok and m is not None and pat_ok and calib_ok)
        if not ok and m is not None and not calib_ok:
            self.safety_violations += 1
        chunk.passed = ok
        if ok:
            self.chunk_idx += 1
        out = {
            "chunk": chunk.name,
            "chunk_type": chunk.chunk_type,
            "module": m.name if m else None,
            "cost": round(cost, 3),
            "calib_u": round(calib_u, 3),
            "calibrated": calibrated,
            "patent_ok": pat_ok,
            "calib_ok": calib_ok,
            "verified": ok,
        }
        self.history.append(out)
        return out


# ==================== 5. 合成实验与自检 ====================

def build_library() -> Dict[str, Module]:
    return {
        "soft_gripper": Module("soft_gripper", "gripper", {"compliant", "elastomer"},
                               energy=0.4, risk=0.2,
                               applies_to={"grasp", "handoff", "place", "any"},
                               calibration_criticality=0.4),
        "hard_gripper": Module("hard_gripper", "gripper", {"rigid_gripper", "metal"},
                               energy=0.6, risk=0.4,
                               applies_to={"grasp", "carry", "place", "any"},
                               switch_cost={"soft_gripper": 0.8, "electrostatic_gripper": 0.6},
                               calibration_criticality=0.5),
        "magnetic_gripper": Module("magnetic_gripper", "gripper",
                                   {"magnetic", "gripper", "electromagnet"},
                                   energy=0.12, risk=0.15,
                                   applies_to={"carry", "place"},
                                   switch_cost={"soft_gripper": 0.6, "hard_gripper": 0.5},
                                   calibration_criticality=0.5),
        "electrostatic_gripper": Module("electrostatic_gripper", "gripper",
                                        {"electrostatic", "gripper", "dielectric"},
                                        energy=0.45, risk=0.18,
                                        applies_to={"grasp", "carry", "place", "any"},
                                        switch_cost={"soft_gripper": 0.5},
                                        calibration_criticality=0.35),
        "low_impedance": Module("low_impedance", "impedance", {"compliant", "torque_control"},
                                energy=0.3, risk=0.2,
                                applies_to={"grasp", "handoff", "place", "any"},
                                calibration_criticality=0.5),
        "wheel": Module("wheel", "locomotion", {"wheeled", "traction"},
                        energy=0.2, risk=0.1, applies_to={"navigate", "carry"},
                        calibration_criticality=0.3),
        "leg": Module("leg", "locomotion", {"legged", "joint_torque"},
                      energy=0.7, risk=0.3, applies_to={"navigate", "carry"},
                      calibration_criticality=0.6),
    }


def build_patents() -> List[Patent]:
    return [
        Patent("P1", "A公司", {"magnetic", "electromagnet"}, active=True, blocking=True,
               license_cost=0.9, litigation_prob=0.55, expiry_years=8.0),
        Patent("P2", "B公司", {"electrostatic", "dielectric"}, active=True, blocking=False,
               license_cost=0.2, litigation_prob=0.15, expiry_years=4.0),
        Patent("P3", "C公司", {"rigid_gripper", "force_torque"}, active=True, blocking=True,
               license_cost=0.5, litigation_prob=0.40, expiry_years=3.0),
        Patent("P4", "D公司", {"optical_tactile"}, active=True, blocking=True,
               license_cost=0.7, litigation_prob=0.50, expiry_years=1.0),
        Patent("P5", "E公司", {"wheeled", "traction"}, active=False, blocking=True,
               license_cost=0.3, litigation_prob=0.20, expiry_years=12.0),
    ]


def demo_patent_landscape() -> None:
    print("=" * 72)
    print("[Demo 1] 专利布局：FTO 风险、专利许可成本与设计绕行")
    lib = build_library()
    land = PatentLandscape(build_patents())
    for name in ("magnetic_gripper", "hard_gripper", "electrostatic_gripper",
                 "soft_gripper", "wheel"):
        m = lib[name]
        alts = [a.name for a in land.design_around(m, lib)]
        print(f"  {name:<22s} risk={land.fto_risk(m):.3f} "
              f"license={land.license_cost(m):.3f} "
              f"penalty={land.patent_penalty(m):.3f} alts={alts}")
    print()


def _simulate_calibration(mode: str, drift_step: float, steps: int = 150,
                          onset: int = 40, fixed_period: int = 30) -> Dict[str, Any]:
    spec = SensorSpec("force_torque", dim=2, noise_std=0.02,
                      drift_std=0.001, recalib_time=0.3,
                      criticality=0.8)
    cal = CalibrationManager([spec], init_std=0.05)
    rng = np.random.default_rng(7)
    true_bias = np.zeros(2)
    detect_step = None
    bias_sq = []
    max_bias = 0.0
    for k in range(steps):
        if k >= onset:
            true_bias = true_bias + np.array([drift_step, drift_step * 0.5])
        y = true_bias + rng.normal(0.0, spec.noise_std, size=2)
        cal.observe("force_torque", y)
        b = cal.beliefs["force_torque"]
        if b.alert and detect_step is None and k >= onset:
            detect_step = k
        if mode == "cusum" and b.alert:
            cal.recalibrate("force_torque")
            true_bias = np.zeros(2)
        elif mode == "fixed" and k > 0 and k % fixed_period == 0:
            cal.recalibrate("force_torque")
            true_bias = np.zeros(2)
        bias_sq.append(float(np.linalg.norm(true_bias) ** 2))
        max_bias = max(max_bias, float(np.linalg.norm(true_bias)))
    return {
        "detect_step": detect_step,
        "detect_latency": None if detect_step is None else detect_step - onset,
        "recalib_count": cal.recalib_count,
        "recalib_time": round(cal.total_recalib_time, 3),
        "max_bias": round(max_bias, 4),
        "bias_rmse": round(float(np.sqrt(np.mean(bias_sq))), 4),
    }


def run_calibration_demo(drift_step: float = 0.06, steps: int = 150) -> Dict[str, Any]:
    cusum = _simulate_calibration("cusum", drift_step, steps)
    fixed = _simulate_calibration("fixed", drift_step, steps)
    return {"cusum": cusum, "fixed": fixed}


def run_episode(mode: str = "pact", drift_step: float = 0.015) -> Dict[str, Any]:
    lib = build_library()
    land = PatentLandscape(build_patents())
    spec = SensorSpec("vision_pose", dim=2, noise_std=0.02,
                      drift_std=0.001, recalib_time=0.25,
                      criticality=0.7)
    cal = CalibrationManager([spec], init_std=0.05)
    J = {"vision_pose": np.eye(2)}
    selector = PACTMaterialSelector(lib, land, cal, jacobians=J,
                                    binary_fto=(mode == "baseline"))
    ctrl = PACTController(lib, land, cal, selector,
                          calib_threshold=0.16 if mode == "pact" else 1e9)
    events = ["reach_target", "grasp_success", "carry_complete", "place_ok"]
    ctrl.plan(events)
    rng = np.random.default_rng(11)
    true_bias = np.zeros(2)
    base_state = {"slope_deg": 3.0, "roughness": 0.15, "speed_norm": 0.4}
    results = []
    for i in range(len(events)):
        chunk = ctrl.current_chunk()
        if chunk is None:
            break
        for s in range(20):
            if s >= 5:
                true_bias = true_bias + np.array([drift_step, drift_step * 0.4])
            y = true_bias + rng.normal(0.0, spec.noise_std, size=2)
            cal.observe("vision_pose", y)
            if mode == "baseline" and s == 19 and i % 2 == 1:
                cal.recalibrate("vision_pose")
                true_bias = np.zeros(2)
        verify_ok = float(np.linalg.norm(true_bias)) <= 0.35
        out = ctrl.select_and_verify(base_state, verify_ok=verify_ok)
        out["true_bias_norm"] = round(float(np.linalg.norm(true_bias)), 4)
        if out.get("calibrated"):
            true_bias = np.zeros(2)
        results.append(out)
    return {
        "mode": mode,
        "chunks_passed": sum(1 for r in results if r["verified"]),
        "chunks_total": len(events),
        "modules": [r["module"] for r in results],
        "patent_violations": ctrl.patent_violations,
        "safety_violations": ctrl.safety_violations,
        "calib_blocks": len(ctrl.calib_blocks),
        "calib_time": round(cal.total_recalib_time, 3),
        "results": results,
    }


def demo_integration() -> None:
    print("=" * 72)
    print("[Demo 2] 传感器标定：CUSUM 漂移检测 vs 固定周期标定")
    for drift in (0.02, 0.06, 0.10):
        r = run_calibration_demo(drift_step=drift)
        c, f = r["cusum"], r["fixed"]
        print(f"  drift={drift:.2f}: CUSUM detect_latency={c['detect_latency']} "
              f"recalib={c['recalib_count']} time={c['recalib_time']:.2f}s "
              f"max_bias={c['max_bias']:.3f} rmse={c['bias_rmse']:.3f}")
        print(f"             FIXED every 30 steps recalib={f['recalib_count']} "
              f"time={f['recalib_time']:.2f}s max_bias={f['max_bias']:.3f} "
              f"rmse={f['bias_rmse']:.3f}")
    print()
    print("=" * 72)
    print("[Demo 3] 集成回合：基线（固定周期标定+二元FTO）vs PACT")
    for mode in ("baseline", "pact"):
        r = run_episode(mode)
        print(f"  {mode:<8s}: passed={r['chunks_passed']}/{r['chunks_total']} "
              f"patent_viol={r['patent_violations']} "
              f"safety_viol={r['safety_violations']} "
              f"calib_blocks={r['calib_blocks']} "
              f"calib_time={r['calib_time']:.2f}s")
        print(f"            modules={r['modules']}")
    print("=" * 72)


def main() -> None:
    demo_patent_landscape()
    demo_integration()


if __name__ == "__main__":
    main()
