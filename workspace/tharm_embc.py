#!/usr/bin/env python3
"""THARM-EMBC: Transfer-learning Harmonic-reducer Aware EMBC 最小可复现实证.

纯标准库实现（无需 numpy）。
1. 谐波减速器模型: 传动误差谐波 + 齿隙/迟滞 play 算子 + 扭转柔度 + 共振动力学 + 磨损.
2. 源域参数库与迁移控制器: 最近源域选择 + 少样本残差适配 + 负迁移门控.
3. 关节空间情感调制 + 谐波感知安全边际/速度降额 + 块级验证.
4. 合成自检与跨减速器/跨磨损/少样本对比实验.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import math
import random


# ==================== 线性代数小工具 ====================

def _dot(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _solve_linear(A: List[List[float]], b: List[float]) -> List[float]:
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[pivot][col]) < 1e-12:
            continue
        M[col], M[pivot] = M[pivot], M[col]
        pv = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            factor = M[r][col]
            if factor == 0.0:
                continue
            for j in range(col, n + 1):
                M[r][j] -= factor * M[col][j]
    return [M[i][n] for i in range(n)]


# ==================== 1. 谐波减速器模型 ====================

@dataclass
class HarmonicSpec:
    name: str
    ratio: float
    stiffness: float          # 输出侧等效扭转刚度 K_e (Nm/rad)
    inertia: float            # 输出侧等效惯量 J (kg m^2)
    damping_ratio: float      # 阻尼比 zeta
    backlash: float           # 齿隙半宽 r (rad, 输出侧)
    te_amp: Tuple[float, ...] # 传动误差各次谐波幅值 (rad)
    te_phase: Tuple[float, ...]
    torque_limit: float
    wear: float = 0.0         # 0=新件, 1=重磨损
    fatigue_rate: float = 2e-6

    @property
    def omega_n(self) -> float:
        return math.sqrt(self.stiffness / self.inertia)

    @property
    def zeta(self) -> float:
        return self.damping_ratio

    def worn(self) -> "HarmonicSpec":
        w = max(0.0, min(1.0, self.wear))
        return HarmonicSpec(
            name=f"{self.name}_w{w:.2f}",
            ratio=self.ratio,
            stiffness=self.stiffness * (1.0 - 0.25 * w),
            inertia=self.inertia,
            damping_ratio=self.damping_ratio * (1.0 - 0.15 * w),
            backlash=self.backlash * (1.0 + 0.8 * w),
            te_amp=tuple(a * (1.0 + 0.5 * w) for a in self.te_amp),
            te_phase=self.te_phase,
            torque_limit=self.torque_limit,
            wear=w,
            fatigue_rate=self.fatigue_rate,
        )


class HarmonicDriveSim:
    """输出等效的二阶谐波减速器时域模型。

    指令 theta_m 经 N 化为 u=theta_m/N; 输出目标为 play(u,r)+e_te(u)-load/K,
    再经过自然频率 omega_n、阻尼比 zeta 的二阶动力学得到实际输出 theta_o。
    """
    def __init__(self, spec: HarmonicSpec):
        self.spec = spec
        self.worn = spec.worn()
        self.reset()

    def reset(self) -> None:
        self.theta_o = 0.0
        self.omega_o = 0.0
        self.play = 0.0
        self.fatigue = 0.0

    def te(self, u: float) -> float:
        total = 0.0
        for h, (amp, ph) in enumerate(zip(self.spec.te_amp, self.spec.te_phase), start=1):
            total += amp * math.cos(h * u + ph)
        return total

    def step(self, theta_motor: float, load_torque: float, dt: float) -> Dict[str, float]:
        w = self.worn
        u = theta_motor / w.ratio
        r = w.backlash / 2.0
        self.play = min(max(self.play, u - r), u + r)
        te_val = 0.0
        for h, (amp, ph) in enumerate(zip(w.te_amp, w.te_phase), start=1):
            te_val += amp * math.cos(h * u + ph)
        target = self.play + te_val - load_torque / w.stiffness
        wn = w.omega_n
        zeta = w.zeta
        acc = wn * wn * (target - self.theta_o) - 2.0 * zeta * wn * self.omega_o
        self.omega_o += acc * dt
        self.theta_o += self.omega_o * dt
        torque = w.stiffness * (target - self.theta_o) + load_torque
        overload = max(0.0, abs(torque) / w.torque_limit - 0.8)
        self.fatigue += w.fatigue_rate * dt * ((abs(torque) / w.torque_limit) ** 2 + 10.0 * overload)
        return {"theta_o": self.theta_o, "torque": torque, "te": te_val,
                "fatigue": self.fatigue, "omega_o": self.omega_o}


# ==================== 2. 轨迹与控制器 ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]


def _frac(x: float) -> float:
    return x - math.floor(x)


def trajectory(t: float, seed: int = 0, scale: float = 1.0) -> Tuple[float, float, float]:
    """多正弦关节参考轨迹, 含频繁换向; 返回 (theta, dtheta, ddtheta)。"""
    f1 = 0.35 + 0.15 * _frac(seed * 0.6180339)
    f2 = 0.90 + 0.30 * _frac(seed * 0.4142135 + 0.3)
    p1 = 2.0 * math.pi * _frac(seed * 0.7320508 + 0.1)
    p2 = 2.0 * math.pi * _frac(seed * 0.2360679 + 0.7)
    a1, a2 = 0.55 * scale, 0.25 * scale
    w1, w2 = 2.0 * math.pi * f1, 2.0 * math.pi * f2
    th = a1 * math.sin(w1 * t + p1) + a2 * math.sin(w2 * t + p2)
    dth = a1 * w1 * math.cos(w1 * t + p1) + a2 * w2 * math.cos(w2 * t + p2)
    ddth = -a1 * w1 * w1 * math.sin(w1 * t + p1) - a2 * w2 * w2 * math.sin(w2 * t + p2)
    return th, dth, ddth


def load_profile(t: float, seed: int = 0) -> float:
    ph = 2.0 * math.pi * _frac(seed * 0.567 + 0.2)
    return 12.0 + 8.0 * math.sin(0.7 * t + ph) + 3.0 * math.sin(2.1 * t)


@dataclass
class ControlConfig:
    use_harmonic_model: bool = True
    use_residual: bool = True
    residual_coef: Optional[List[float]] = None
    transfer_uncertainty: float = 0.0
    fatigue: float = 0.0
    affect: Affect = field(default_factory=Affect)
    rigid_nominal: Optional[HarmonicSpec] = None


def estimate_source_lead(spec: HarmonicSpec, theta: float, dtheta: float, ddtheta: float,
                         load: float, dt: float = 0.001) -> float:
    """源域谐波逆模型: 动力学前馈 + 传动误差逆 + 齿隙逆 + 负载前馈。"""
    wn = spec.omega_n
    zeta = spec.zeta
    y = theta + 2.0 * zeta / wn * dtheta + (1.0 / (wn * wn)) * ddtheta
    u = y + load / spec.stiffness
    for _ in range(2):
        te = 0.0
        for h, (amp, ph) in enumerate(zip(spec.te_amp, spec.te_phase), start=1):
            te += amp * math.cos(h * u + ph)
        u = y + load / spec.stiffness - te
    if abs(dtheta) > 1e-4:
        u += (spec.backlash / 2.0) * (1.0 if dtheta > 0 else -1.0)
    return u


def residual_features(theta: float, dtheta: float, ddtheta: float, load: float) -> List[float]:
    """少样本残差适配的物理基特征 (谐波差/齿隙/柔度/动力学差)。"""
    return [
        math.sin(theta), math.cos(theta),
        math.sin(2.0 * theta), math.cos(2.0 * theta),
        math.sin(3.0 * theta), math.cos(3.0 * theta),
        (1.0 if dtheta > 0 else -1.0) if abs(dtheta) > 1e-4 else 0.0,
        load / 50.0,
        dtheta / 2.0,
        ddtheta / 5.0,
    ]


def controller_command(theta: float, dtheta: float, ddtheta: float, load: float,
                       spec_model: Optional[HarmonicSpec], cfg: ControlConfig) -> float:
    if cfg.use_harmonic_model and spec_model is not None:
        u = estimate_source_lead(spec_model, theta, dtheta, ddtheta, load)
    else:
        u = theta
    if cfg.use_residual and cfg.residual_coef is not None:
        u += _dot(residual_features(theta, dtheta, ddtheta, load), cfg.residual_coef)
    return u


# ==================== 3. 少样本残差适配与源域选择 ====================

def collect_calibration(target: HarmonicDriveSim, source_spec: Optional[HarmonicSpec],
                        n_steps: int = 120, dt: float = 0.001,
                        noise: float = 0.001, seed: int = 1,
                        use_model: bool = True,
                        cal_duration: float = 1.2,
                        scale: float = 1.0) -> Dict[str, Any]:
    """在安全校准轨迹上采样 n_steps 个稀疏样本 (总时长 cal_duration)。"""
    rng = random.Random(seed)
    drive = HarmonicDriveSim(target.spec)
    drive.worn = target.worn
    th_init, _, _ = trajectory(0.0, seed=seed + 7, scale=scale)
    drive.theta_o = th_init
    drive.play = th_init
    total_steps = max(n_steps, int(cal_duration / dt))
    stride = max(1, total_steps // max(1, n_steps))
    X: List[List[float]] = []
    err: List[float] = []
    excitation = 0.0
    for i in range(total_steps):
        t = i * dt
        th, dth, ddth = trajectory(t, seed=seed + 7, scale=scale)
        excitation = max(excitation, abs(dth))
        load = 0.5 * load_profile(t, seed=seed + 3)
        cfg = ControlConfig(use_harmonic_model=use_model)
        u = controller_command(th, dth, ddth, load, source_spec if use_model else None, cfg)
        u_noisy = u + rng.gauss(0.0, noise)
        out = drive.step(u_noisy * drive.worn.ratio, load, dt)
        if i % stride == 0 and len(X) < n_steps:
            X.append(residual_features(th, dth, ddth, load))
            err.append(th - out["theta_o"])
    return {"X": X, "err": err, "excitation": excitation}


def fit_residual(X: List[List[float]], err: List[float], ridge: float = 1e-2) -> List[float]:
    """岭回归闭式解: w = (XᵀX + λI)⁻¹Xᵀe。"""
    d = len(X[0])
    A = [[0.0] * d for _ in range(d)]
    b = [0.0] * d
    for row, y in zip(X, err):
        for i in range(d):
            b[i] += row[i] * y
            for j in range(d):
                A[i][j] += row[i] * row[j]
    for i in range(d):
        A[i][i] += ridge
    return _solve_linear(A, b)


def _rmse(a: List[float]) -> float:
    return math.sqrt(sum(v * v for v in a) / max(1, len(a)))


def estimate_transfer_uncertainty(coef: List[float], X: List[List[float]],
                                  err: List[float]) -> float:
    residuals = [y - _dot(x, coef) for x, y in zip(X, err)]
    return max(0.0, min(1.0, _rmse(residuals) / 0.05))


def fit_transfer_adapter(cal: Dict[str, Any], ridge: float = 0.1,
                         excitation_threshold: float = 0.9,
                         trust_radius: float = 0.025
                         ) -> Tuple[Optional[List[float]], float, float, bool]:
    """带验证集与激励覆盖门控的少样本残差适配。

    返回 (coef_or_None, uncertainty, val_gain, accepted)。
    """
    X, err = cal["X"], cal["err"]
    n = len(X)
    split = max(4, int(0.7 * n))
    coef = fit_residual(X[:split], err[:split], ridge=ridge)
    X_val, err_val = X[split:], err[split:]
    if not X_val:
        X_val, err_val = X, err
    res_corr = _rmse([y - _dot(x, coef) for x, y in zip(X_val, err_val)])
    res_src = _rmse(err_val)
    gain = (res_src - res_corr) / max(res_src, 1e-9)
    low_excitation = cal.get("excitation", 0.0) < excitation_threshold
    coef_norm = math.sqrt(sum(v * v for v in coef))
    too_large = coef_norm > trust_radius
    uncertainty = min(1.0, max(0.0, res_corr / 0.05
                              + (0.5 if low_excitation else 0.0)
                              + (0.5 if too_large else 0.0)))
    accepted = (res_corr < res_src * 0.98) and (gain > 0.02) \
        and not low_excitation and not too_large
    return (coef if accepted else None), uncertainty, gain, accepted


SOURCE_BANK: Dict[str, HarmonicSpec] = {
    "S50_new": HarmonicSpec("S50_new", ratio=50, stiffness=900.0, inertia=0.05,
                            damping_ratio=0.08, backlash=0.006,
                            te_amp=(0.008, 0.003, 0.001),
                            te_phase=(0.2, 1.1, 2.0), torque_limit=120.0),
    "S100_worn": HarmonicSpec("S100_worn", ratio=100, stiffness=520.0, inertia=0.06,
                              damping_ratio=0.06, backlash=0.014,
                              te_amp=(0.014, 0.005, 0.002),
                              te_phase=(1.0, 0.3, 2.4), torque_limit=100.0,
                              wear=0.5),
    "S120_new": HarmonicSpec("S120_new", ratio=120, stiffness=680.0, inertia=0.07,
                             damping_ratio=0.09, backlash=0.010,
                             te_amp=(0.010, 0.004, 0.0015),
                             te_phase=(2.0, 1.7, 0.4), torque_limit=150.0),
}

TARGET_SPECS: Dict[str, HarmonicSpec] = {
    "T80_worn": HarmonicSpec("T80_worn", ratio=80, stiffness=430.0, inertia=0.055,
                             damping_ratio=0.055, backlash=0.020,
                             te_amp=(0.019, 0.007, 0.0025),
                             te_phase=(0.7, 2.3, 1.2), torque_limit=90.0,
                             wear=0.4),
    "T80_new": HarmonicSpec("T80_new", ratio=80, stiffness=560.0, inertia=0.055,
                            damping_ratio=0.075, backlash=0.012,
                            te_amp=(0.012, 0.004, 0.0015),
                            te_phase=(0.7, 2.3, 1.2), torque_limit=110.0,
                            wear=0.0),
}


def select_source(target: HarmonicDriveSim, n_cal: int = 120,
                  seed: int = 1) -> Tuple[str, HarmonicSpec, float]:
    best_name, best_err = "", float("inf")
    for name, spec in SOURCE_BANK.items():
        cal = collect_calibration(target, spec, n_steps=min(n_cal, 60),
                                  seed=seed, use_model=True)
        e = _rmse(cal["err"])
        if e < best_err:
            best_err, best_name = e, name
    return best_name, SOURCE_BANK[best_name], best_err


# ==================== 4. 关节空间情感调制 + 谐波安全 ====================

def harmonic_aware_joint_control(theta: float, dtheta: float, ddtheta: float,
                                 load: float, spec_model: HarmonicSpec,
                                 affect: Affect, transfer_unc: float = 0.0,
                                 fatigue: float = 0.0) -> Dict[str, Any]:
    speed_cap = affect.speed_cap * (1.0 - 0.35 * transfer_unc) * (1.0 - 0.25 * min(1.0, fatigue))
    dtheta_clipped = max(-speed_cap, min(speed_cap, dtheta))
    te_max = sum(abs(a) for a in spec_model.te_amp)
    margin_req = 0.02 + 0.04 * affect.margin_boost / 0.18 + te_max + spec_model.backlash \
                 + 0.03 * transfer_unc
    u = estimate_source_lead(spec_model, theta, dtheta_clipped, ddtheta, load)
    return {"u": u, "speed_cap": speed_cap, "margin_req": margin_req,
            "dtheta_cmd": dtheta_clipped, "derate": 1.0 - 0.35 * transfer_unc}


# ==================== 5. 仿真评估 ====================

def run_trajectory(spec: HarmonicSpec, cfg: ControlConfig, n_steps: int = 2500,
                   dt: float = 0.001, seed: int = 0, scale: float = 1.0
                   ) -> Dict[str, Any]:
    drive = HarmonicDriveSim(spec)
    th0, _, _ = trajectory(0.0, seed=seed, scale=scale)
    drive.theta_o = th0
    drive.play = th0
    errs: List[float] = []
    torques: List[float] = []
    chunk_total = 6
    chunk_len = max(1, n_steps // chunk_total)
    chunk_ok: List[bool] = []
    cur_ok = True
    for i in range(n_steps):
        t = i * dt
        th, dth, ddth = trajectory(t, seed=seed, scale=scale)
        load = load_profile(t, seed=seed)
        u = controller_command(th, dth, ddth, load, cfg.rigid_nominal, cfg)
        out = drive.step(u * drive.worn.ratio, load, dt)
        e = th - out["theta_o"]
        errs.append(e)
        torques.append(out["torque"])
        margin = 0.02 + 0.03 * cfg.transfer_uncertainty + cfg.fatigue * 0.005
        cur_ok = cur_ok and (abs(e) <= margin)
        if (i + 1) % chunk_len == 0:
            chunk_ok.append(cur_ok)
            cur_ok = True
    return {
        "rmse": _rmse(errs),
        "max_abs_err": max(abs(e) for e in errs),
        "chunks_passed": sum(1 for x in chunk_ok if x),
        "chunks_total": chunk_total,
        "fatigue": drive.fatigue,
        "peak_torque": max(abs(x) for x in torques),
        "energy": sum(x * x for x in torques) / len(torques),
    }


def demos() -> None:
    print("=" * 78)
    print("[Demo 1] 谐波减速器模型: 磨损使齿隙增大/刚度下降/传动误差增大")
    spec = TARGET_SPECS["T80_new"]
    for w in (0.0, 0.4, 1.0):
        s = HarmonicSpec(spec.name, spec.ratio, spec.stiffness, spec.inertia,
                         spec.damping_ratio, spec.backlash, spec.te_amp,
                         spec.te_phase, spec.torque_limit, wear=w).worn()
        print(f"  wear={w:.1f}  K_e={s.stiffness:6.1f}  backlash={s.backlash:.4f} "
              f"te_sum={sum(s.te_amp):.4f}  omega_n={s.omega_n:5.1f} rad/s")
    print()

    print("=" * 78)
    print("[Demo 2] 跨减速器少样本迁移: 源域选择 + 残差适配")
    spec = TARGET_SPECS["T80_worn"]
    target_sim = HarmonicDriveSim(spec)
    src_name, src_spec, sel_err = select_source(target_sim, seed=1)
    print(f"  target=T80_worn  selected_source={src_name}  selection_rmse={sel_err:.4f}")
    for n_cal in (12, 30, 80):
        cal_src = collect_calibration(target_sim, src_spec, n_steps=n_cal, seed=2, use_model=True)
        coef_src, unc, gain, accepted = fit_transfer_adapter(cal_src)
        cal_rigid = collect_calibration(target_sim, None, n_steps=n_cal, seed=2, use_model=False)
        coef_rigid = fit_residual(cal_rigid["X"], cal_rigid["err"], ridge=0.1)
        configs = {
            "rigid": ControlConfig(use_harmonic_model=False, use_residual=False),
            "zero_shot": ControlConfig(use_harmonic_model=True, use_residual=False,
                                       rigid_nominal=src_spec),
            "scratch": ControlConfig(use_harmonic_model=False, use_residual=True,
                                     residual_coef=coef_rigid),
            "transfer": ControlConfig(use_harmonic_model=True, use_residual=True,
                                      residual_coef=coef_src, rigid_nominal=src_spec,
                                      transfer_uncertainty=unc),
            "oracle": ControlConfig(use_harmonic_model=True, use_residual=False,
                                    rigid_nominal=spec.worn()),
        }
        rs = {name: run_trajectory(spec, cfg, seed=3)["rmse"] for name, cfg in configs.items()}
        print(f"  n_cal={n_cal:2d} unc={unc:.2f} accept={accepted} | " +
              "  ".join(f"{k}={v:.4f}" for k, v in rs.items()))
    print()

    print("=" * 78)
    print("[Demo 3] 块级验证与情感-谐波安全降额 (target=T80_worn, n_cal=30)")
    spec = TARGET_SPECS["T80_worn"]
    target_sim = HarmonicDriveSim(spec)
    _, src_spec, _ = select_source(target_sim, seed=1)
    cal = collect_calibration(target_sim, src_spec, n_steps=30, seed=2, use_model=True)
    coef, unc, gain, accepted = fit_transfer_adapter(cal)
    cfgs = {
        "rigid": ControlConfig(use_harmonic_model=False, use_residual=False),
        "zero_shot": ControlConfig(use_harmonic_model=True, use_residual=False,
                                   rigid_nominal=src_spec),
        "transfer": ControlConfig(use_harmonic_model=True, use_residual=True,
                                  residual_coef=coef, rigid_nominal=src_spec,
                                  transfer_uncertainty=unc),
        "oracle": ControlConfig(use_harmonic_model=True, use_residual=False,
                                rigid_nominal=spec.worn()),
    }
    for name, cfg in cfgs.items():
        res = run_trajectory(spec, cfg, seed=3)
        print(f"  {name:10s} rmse={res['rmse']:.4f} max|e|={res['max_abs_err']:.4f} "
              f"chunks={res['chunks_passed']}/{res['chunks_total']} "
              f"peak_tau={res['peak_torque']:.1f} fatigue={res['fatigue']:.2e}")
    print()

    print("=" * 78)
    print("[Demo 4] 负迁移门控: 高噪声少样本下抑制过拟合残差")
    spec = TARGET_SPECS["T80_worn"]
    target_sim = HarmonicDriveSim(spec)
    src_name2, src_spec2, sel_err2 = select_source(target_sim, seed=1)
    cal_noisy = collect_calibration(target_sim, src_spec2, n_steps=20, seed=1,
                                    use_model=True, noise=0.01)
    coef_ng = fit_residual(cal_noisy["X"], cal_noisy["err"], ridge=0.1)
    coef_g, unc_g, gain_g, acc_g = fit_transfer_adapter(cal_noisy)
    cfg_noguard = ControlConfig(use_harmonic_model=True, use_residual=True,
                                residual_coef=coef_ng, rigid_nominal=src_spec2,
                                transfer_uncertainty=0.0)
    cfg_gated = ControlConfig(use_harmonic_model=True, use_residual=coef_g is not None,
                              residual_coef=coef_g, rigid_nominal=src_spec2,
                              transfer_uncertainty=unc_g)
    cfg_zero = ControlConfig(use_harmonic_model=True, use_residual=False,
                             rigid_nominal=src_spec2)
    r_ng = run_trajectory(spec, cfg_noguard, seed=3)
    r_g = run_trajectory(spec, cfg_gated, seed=3)
    r_z = run_trajectory(spec, cfg_zero, seed=3)
    coef_norm = math.sqrt(sum(v * v for v in coef_ng))
    print(f"  source={src_name2} adapt_unc={unc_g:.2f} val_gain={gain_g:.2f} "
          f"accepted={acc_g} ||coef||={coef_norm:.3f} (trust_radius=0.025)")
    print(f"  no_guard rmse={r_ng['rmse']:.4f} chunks={r_ng['chunks_passed']}/6")
    print(f"  gated    rmse={r_g['rmse']:.4f} chunks={r_g['chunks_passed']}/6")
    print(f"  zero_shot rmse={r_z['rmse']:.4f} chunks={r_z['chunks_passed']}/6")
    print()

    print("=" * 78)
    print("[Demo 5] 关节空间情感调制: 速度上限与安全边际随人像变化")
    spec = TARGET_SPECS["T80_worn"]
    for label in ("calm", "anxious", "excited", "fatigued"):
        aff = Affect(label, 0.8)
        ctrl = harmonic_aware_joint_control(0.2, 0.9, 0.0, 15.0, spec.worn(), aff,
                                            transfer_unc=0.2, fatigue=0.1)
        print(f"  affect={label:8s} speed_cap={ctrl['speed_cap']:.3f} "
              f"dtheta_cmd={ctrl['dtheta_cmd']:.3f} margin_req={ctrl['margin_req']:.4f} "
              f"u={ctrl['u']:.3f}")
    print("=" * 78)


if __name__ == "__main__":
    demos()
