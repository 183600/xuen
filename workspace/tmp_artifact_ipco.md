## 0.295 IPCO-DRA 符号定义

继承 CGSE-PA 全部符号（$G_{ctx}, G_{joint}, \mathcal{E}_{demand}, \mathcal{L}_{dyn}, f_{56}\text{-}f_{60}, R^{CGSE-PA}$），新增：

| 符号 | 解释 |
|---|---|
| $x_I=(R^{WI},v^W,p^W,b_g,b_a)$ | IMU 状态：姿态、速度、位置、陀螺/加计零偏 |
| $\omega_m,a_m$ | 陀螺/加速度计量测（含偏置与噪声） |
| $\Delta R_{ij},\Delta v_{ij},\Delta p_{ij},\Sigma_{ij}$ | 流形预积分量与其协方差（仅短窗） |
| $H_{max},\,\epsilon_{inertial}$ | 预积分最大窗长 / 惯性相对误差上界 |
| $S_{imu},\,O(s)$ | IMU 候选安装点集合 / 安装点 $s$ 的可观测性 Gramian |
| $s^*,\,\lambda_{min}(O(s)),\,I(Fisher;\cdot)$ | 最优安装点 / 最小特征值 / tip-slip-settle 可分辨 Fisher 信息 |
| $G_{inertial}$ 五门 | 惯性置信门（偏置协方差/激励/同步/未饱和/安装标定） |
| $\omega_{zupt},a_{zupt},T_{zupt}$ | 零速（零扰动）检测阈值与持续窗 |
| $\omega_{tip},\omega_{set},a_{imp},a_{sat},\omega_{sat},T_{set}$ | 倾倒/衰减/冲击/饱和阈值与衰减窗 |
| $H_{req}(\sigma_b,\sigma_a),H_{min},H_{max}$ | 不确定性驱动的确认窗 / 最小值 / 上限 |
| $\theta_{support},c_\theta,c_\sigma$ | 重力估计支撑面倾角及其对 $m_{stance}$ 的收紧系数 |
| $f_{61}\text{-}f_{65}$ | 五项新故障，$\|\mathcal{F}\|=65$ |
| $R^{IPCO-DRA}$ | 本轮联合可靠性 |

## 0.296 IMU 状态与流形预积分（定义 541-542）

```python
@dataclass
class ImuState:
    '''定义 541：x_I = (R^{WI}, v^W, p^W, b_g, b_a)。
    ω_m = ω + b_g + n_g；a_m = R^{WI}(a^W − g^W) + b_a + n_a；
    ḃ_g = n_{bg}, ḃ_a = n_{ba}（零偏随机游走）。'''
    R_WI: np.ndarray      # 世界←IMU 旋转
    v_W: np.ndarray
    p_W: np.ndarray
    b_g: np.ndarray
    b_a: np.ndarray
    cov: np.ndarray       # 15x15 误差状态协方差

def imu_propagate(x: ImuState, omega_m, a_m, dt, g_W) -> ImuState:
    '''IMU 里程计传播（仅用于短时预积分/静止检测，不作绝对真值）。'''
    omega = omega_m - x.b_g
    a = a_m - x.b_a
    R_next = x.R_WI @ so3_exp(omega * dt)
    a_W = x.R_WI @ a + g_W
    v_next = x.v_W + a_W * dt
    p_next = x.p_W + x.v_W * dt + 0.5 * a_W * dt * dt
    return ImuState(R_next, v_next, p_next, x.b_g, x.b_a,
                    propagate_cov(x.cov, omega_m, a_m, dt))

def preintegrate(imu_samples, b_g, b_a, max_steps=H_MAX_STEPS):
    '''定义 542：流形预积分 ΔR_ij, Δv_ij, Δp_ij 与协方差 Σ_ij。
    约束：样本数 ≤ H_max 且 G_inertial 通过；禁止长时纯惯性积分入门控。'''
    if len(imu_samples) > max_steps:
        raise ValueError("f65: 预积分窗超过 H_max，拒绝长时积分")
    dR, dv, dp = np.eye(3), np.zeros(3), np.zeros(3)
    cov, J_bg, J_ba = np.zeros((15, 15)), np.zeros((9, 3)), np.zeros((9, 3))
    for s in imu_samples:
        dt = s.dt
        w = s.omega_m - b_g
        a = s.a_m - b_a
        dR_next = dR @ so3_exp(w * dt)
        dp = dp + dv * dt + 0.5 * dR @ a * dt * dt
        dv = dv + dR @ a * dt
        cov, J_bg, J_ba = propagate_preint(cov, J_bg, J_ba, dR, w, a, dt)
        dR = dR_next
    return Preint(dR, dv, dp, cov, J_bg, J_ba)
```

## 0.297 惯性见证事件与放置后验证（定义 543、546）

```python
def inertial_witnesses(imu_buf, state: ImuState,
                       omega_tip=W_TIP, a_imp=A_IMP) -> dict:
    '''定义 543：从高频缓冲提取 stationary/tip/slip/impact/settled。'''
    b_g, b_a = state.b_g, state.b_a
    w = np.linalg.norm(imu_buf.omega_m - b_g, axis=1)
    a_norm = np.linalg.norm(imu_buf.a_m - b_a, axis=1)
    saturated = (np.max(np.abs(imu_buf.a_m)) >= A_SAT
                 or np.max(np.abs(imu_buf.omega_m)) >= W_SAT)
    stationary = (w < W_ZUPT) & (np.abs(a_norm - G) < A_ZUPT)
    tip = (w > omega_tip) & tilt_rate_in_instability_cone(imu_buf, state)
    slip = (horizontal_specific_force(imu_buf, state) > MU_SLIP * G) \
           & (~gripper_force_step(imu_buf.t))
    impact_idx = np.where((np.diff(a_norm) > a_imp) & (~saturated))[0]
    settled = detect_settle(w, impact_idx, T_SET, W_SET)
    return {"stationary": stationary, "tip": tip, "slip": slip,
            "impact": impact_idx, "settled": settled,
            "saturated": saturated}

def tpost_imu(imu_buf, state, g_inertial_ok, g_joint_ok, vision_tpost_ok):
    '''定义 546：惯性放置后验证。IMU 只否决不放行：
    需 G_inertial 全过、impact 未饱和、settled、H_req 内无 tip/slip 且
    至少一次 stationary 持续 T_zupt，并与既有视觉/模型 T_post 合取。'''
    if not g_inertial_ok or not g_joint_ok or not vision_tpost_ok:
        return False, {"veto": "prior_gate_failed"}
    w = inertial_witnesses(imu_buf, state)
    if w["saturated"]:
        return False, {"fault": "f62_saturation"}
    if len(w["impact"]) == 0 or not w["settled"]:
        return False, {"veto": "not_settled"}
    t_settle = w["settled"]["t"]
    H_req = H_MIN + C_G * np.sqrt(state.cov[9, 9]) \
                  + C_A * np.sqrt(state.cov[12, 12])
    if H_req > H_MAX:
        return False, {"fault": "f61_or_f65_uncertainty_too_large"}
    window = (imu_buf.t >= t_settle) & (imu_buf.t <= t_settle + H_req)
    if np.any(w["tip"][window]) or np.any(w["slip"][window]):
        return False, {"veto": "tip_or_slip_in_window"}
    if not has_continuous(w["stationary"][window], T_ZUPT):
        return False, {"veto": "no_zupt_window"}
    return True, {"H_req": H_req}
```

## 0.298 惯性置信门 $G_{inertial}$（定义 544）

```python
def g_inertial(state: ImuState, sync_err, exc_energy,
               exc_cond, sat_flag, mount_residual) -> bool:
    '''定义 544：G_inertial 五门，全过才采信 IMU 见证。
    (i)   偏置/协方差有界：σ(b_g) ≤ σ_gmax ∧ σ(b_a) ≤ σ_amax
    (ii)  激励充分：观测性条件数 κ ≤ κ_max 且激励能量 ≥ E_exc,min
    (iii) 时间同步：|t_imu − t_ctrl| ≤ ε_sync 且时钟漂移 ≤ ρ_sync
    (iv)  未饱和：max|a_m| < a_sat ∧ max|ω_m| < ω_sat
    (v)   安装标定：r_mount ≤ ε_mount 且安装偏置在信封内'''
    sigma_bg = np.sqrt(np.diag(state.cov)[9:12]).max()
    sigma_ba = np.sqrt(np.diag(state.cov)[12:15]).max()
    bias_ok = (sigma_bg <= SIGMA_G_MAX) and (sigma_ba <= SIGMA_A_MAX)
    exc_ok  = (exc_cond <= KAPPA_MAX) and (exc_energy >= E_EXC_MIN)
    sync_ok = (abs(sync_err.dt) <= EPS_SYNC
               and sync_err.drift <= RHO_SYNC)
    unsat   = not sat_flag
    mount_ok = (mount_residual <= EPS_MOUNT
                and mount_offset_in_envelope(mount_residual))
    return bias_ok and exc_ok and sync_ok and unsat and mount_ok
```

## 0.299 IMU 放置（安装）可观测性优化（定义 545）

```python
def imu_placement_observability(body_model, candidates=S_IMU,
                                T_cal=T_CAL, modes=("tip", "slip", "settle")):
    '''定义 545：在候选安装点 S_imu 上选择最大化 λ_min(O(s)) 且
    满足 tip/slip/settle Fisher 可分性下界的安装点 s*。'''
    best, best_score = None, -np.inf
    for s in candidates:
        O_s = observability_gramian(body_model, s, T_cal)   # ∫ Φ^T H_s^T H_s Φ dt
        lam_min = np.linalg.eigvalsh(O_s).min()
        I_modes = fisher_information_modes(body_model, s, modes)
        if min(I_modes) < I_MIN:
            continue
        if lam_min > best_score:
            best, best_score = s, lam_min
    if best is None:
        raise InfeasibleMount("f63: 无候选安装点满足可观测性下界")
    return best, best_score

def calibrate_mount(imu_buf, kin_model):
    '''安装外参/偏置自标定：返回残差 r_mount 与偏置信封。
    r_mount > ε_mount 或信封超界 → f63，停用该安装点见证。'''
    R_mount, t_mount, bias_env = solve_mount_calibration(imu_buf, kin_model)
    residual = mount_fit_residual(imu_buf, kin_model, R_mount, t_mount)
    return MountCalib(R_mount, t_mount, bias_env, residual)
```

## 0.300 漂移-时序窗与支撑面倾角耦合（定义 547）

```python
def imu_coupled_window(occ, p, q_stand_candidates, q_cur, t_now,
                       imu_state, sync_state, horizon=T_H):
    '''定义 547：W_p^{IMU} = W_p^{mobile} ∩ {t : sync_ok(t) ∧ inertial_confidence(t)}。
    支撑面倾角由重力方向低通估计，按倾角与不确定性收紧 m_stance。'''
    base = mobile_window(occ, p, q_stand_candidates, q_cur, t_now, horizon)
    if base is None:
        return None
    theta_support, sigma_incl = estimate_support_tilt(imu_state)
    margin = (M_STANCE_0 - C_THETA * abs(theta_support)
              - C_SIGMA * sigma_incl)
    if margin <= 0:
        return None
    keep = [t for t in base
            if sync_ok_at(sync_state, t)
            and inertial_confidence_at(imu_state, t, margin)]
    return shrink_by_uncertainty(keep) or None

def zupt_update(state: ImuState, stationary_mask):
    '''零速修正：静止窗内重置速度对零偏做一次可观测更新；
    禁止在非静止窗用 IMU 积分修正绝对位姿。'''
    if continuous_true(stationary_mask, T_ZUPT):
        return update_bias_and_reset_velocity(state, stationary_mask)
    return state
```

## 0.301 新故障 f61-f65（定义 548，$\|\mathcal{F}\|=65$）

```python
FAULTS_EXT_IPCO_DRA = FAULTS_EXT_CGSE_PA | {
    "f61": "inertial_drift_misjudge 惯性漂移致放置状态误判",
    "f62": "imu_saturation_impact IMU 冲击饱和/误触发",
    "f63": "imu_mount_miscalibration IMU 安装位置/外参失准",
    "f64": "imu_time_sync_loss IMU-控制器时间同步失配",
    "f65": "insufficient_excitation 激励不足致偏置不可观测",
}

def on_fault_ipco_dra(orch, fault_cls, ev, t_now):
    if fault_cls == "f61":
        orch.vision_fallback.discard_inertial_witness(ev)  # 回退视觉/模型门
        orch.maybe_abstain(ev)                             # 弃权，不削停机权
        orch.audit("f61", ev)
    elif fault_cls == "f62":
        orch.inertial.mark_saturation_window(ev.t_win)     # 禁止该窗放行
        orch.extend_confirm_window(ev)                     # 延长/弃权
        orch.audit("f62", ev)
    elif fault_cls == "f63":
        orch.mount.disable_site(ev.site)                   # 停用该安装点见证
        orch.mount.recalibrate_or_switch()                 # 重标定/换点/弃权
        orch.audit("f63", ev)
    elif fault_cls == "f64":
        orch.sync.reject_unsynced_events(ev)               # 拒绝失同步事件
        orch.use_conservative_vision_until_sync()          # 恢复前保守视觉门
        orch.audit("f64", ev)
    elif fault_cls == "f65":
        orch.inertial.freeze_bias()                        # 禁止更新偏置
        orch.inertial.shrink_preint_horizon()              # 缩短预积分窗
        orch.fallback_lowfreq_gate_or_abstain()
        orch.audit("f65", ev)
    return "handled"
```

## 0.302 IPCO-DRA 主循环（定义 549）

```python
class IpcoDraOrchestrator(CgsePaOrchestratorEnhanced):
    '''定义 549：四时标。传感器前端 200Hz-1kHz 做采样/预积分/饱和检测；
    20ms 热路径只读 inertial witness 否决位，不新增学习写权限；
    10Hz 后场更新支撑面倾角与动态 margin；1Hz 放置做 G_inertial + T_post^{IMU}。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.imu_state = ImuState.from_init(self.imu_buf.initial())
        self.mount = MountCalib.load_or_calibrate(self.imu_buf, self.body_model)
        self.sync = TimeSyncMonitor()

    def sensor_frontend_imu(self, imu_batch):
        '''200Hz-1kHz：饱和检测、时间戳打标、短窗预积分（H ≤ H_max）。'''
        sat = detect_saturation(imu_batch)
        preint = preintegrate(imu_batch, self.imu_state.b_g,
                              self.imu_state.b_a, max_steps=H_MAX_STEPS)
        self.imu_state = imu_propagate(self.imu_state, imu_batch[-1].omega_m,
                                        imu_batch[-1].a_m, imu_batch[-1].dt, G_W)
        self.imu_witness = inertial_witnesses(imu_batch, self.imu_state)
        self.inertial_gate_ok = g_inertial(
            self.imu_state, self.sync.error(), self.exc_energy,
            self.exc_cond(), sat, self.mount.residual)
        return preint

    def clock_a_hard_rt(self, obs, dt):        # 20ms 热路径：既有逻辑不变
        return super().clock_a_hard_rt(obs, dt) # 仅额外消费 inertial witness 否决位

    def clock_b_quad_10hz(self):
        super().clock_b_quad_10hz()
        if self.imu_witness["stationary"][-1]:
            self.imu_state = zupt_update(self.imu_state,
                                         self.imu_witness["stationary"])
        theta, sigma_incl = estimate_support_tilt(self.imu_state)
        self.stance_margin = (M_STANCE_0 - C_THETA * abs(theta)
                              - C_SIGMA * sigma_incl)

    def clock_c_place_1hz(self):
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())
        gate = needs_gate(self.last_nl, self.candidates, needs, self.risk)
        if gate["mode"] == "forced_choice":
            self.dialog.ask_forced_choice(gate["options"]); return
        if gate["mode"] == "clarify":
            self.dialog.ask_clarify(gate["question"]); return
        # 1) 既有移动候选 + 流匹配 + 联合门（CGSE-PA 路径不变）
        plan = self._plan_place(needs)                 # 内部含 G_joint / g_total
        if plan is None:
            self.fail_closed_abstain({"reason": "prior_gate_failed"}); return
        # 2) 惯性置信门：失败则回退既有视觉/模型门，不采信惯性见证
        if not self.inertial_gate_ok:
            self.audit("G_inertial_fail", self.inertial_diag())
            self.dispatch_place(plan)                 # 仅依赖既有门，IMU 不参与
            return
        # 3) 部署门 + 执行（IMU 只否决：执行前/后验证均合取）
        if not self.sim2real.deploy_gate(self.perf_sim, self.perf_real,
                                         plan.q_stand, plan.pose, self.obj,
                                         plan.release, self.feet, self.terrain):
            self.abort_or_conservative_stand(); return
        self.dispatch_place(plan)
        ok, info = tpost_imu(self.imu_buf, self.imu_state,
                             self.inertial_gate_ok, True,
                             self.vision_tpost_passed)
        if not ok:
            self.postplace_monitor.flag_fault(info); self.abstain_or_recover()
        self.sync.tick()
        self.postplace_monitor.scan()

    def cloud_offline(self):
        super().cloud_offline()
        self.mount = calibrate_mount(self.imu_buf, self.body_model)
        self.imu_site, score = imu_placement_observability(self.body_model)
        offline_validate_bias_model(self.imu_state)
        shadow_eval_inertial_witness(self.imu_buf, self.imu_witness)
```

## 0.303 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| IMU 采样/饱和检测 (200Hz-1kHz) | $O(n_{imu})$ | 逐样本阈值与打标，前端常数 |
| 短窗预积分 | $O(H_{max})$ | 仅 $H_{max}$ 步，协方差递推小常数 |
| 惯性见证事件 | $O(n_{buf})$ | 阈值/连通窗，后场异步 |
| $G_{inertial}$ | $O(1)$ | 协方差对角 + 标量条件 |
| 安装可观测性离线优化 | $O(\|S_{imu}\|\cdot n_{state}^3)$ | 仅离线/标定期，Gramian 特征分解 |
| $T_{post}^{IMU}$ 确认 | $O(n_{buf})$ | 窗口扫描 + 静止连通窗 |
| 边缘 20ms 热路径 | 新增计算 = 0 | 只读见证否决位 |

## 0.304 正确性论证（引理 115-118，定理 46-48）

**引理 115（惯性见证只否决不放行）**：`tpost_imu` 与执行流程中，IMU 输出仅作为 `veto`/`tighten` 条件，放置成功判定与执行要求既有 $G_{joint}$、视觉/模型 $T_{post}$ 与 $T_{post}^{IMU}$ 合取。故 IMU 误报「已放稳」不能单独造成错误成功，IMU 漏报只导致弃权。∎（证明：`tpost_imu` 首先检查 `g_inertial_ok ∧ g_joint_ok ∧ vision_tpost_ok`，任一失败即拒绝；IMU 结论无独立放行分支。）

**引理 116（漂移有界与自适应窗）**：若 $G_{inertial}$ 偏置协方差门通过且预积分窗 $H\le H_{max}$，则短窗相对位姿误差 ≤ $\epsilon_{inertial}(H,\Sigma)$；$H_{req}>H_{max}$ 时返回失败并弃权，故漂移不可能在超界后被静默采信。∎（证明：`preintegrate` 拒绝超过 `H_MAX_STEPS`；`tpost_imu` 在 `H_req > H_MAX` 时直接失败；误差界由协方差传播 $\Sigma_{ij}$ 给出。）

**引理 117（饱和/失同步安全回退）**：$a_{sat}/\omega_{sat}$ 或 $\epsilon_{sync}$ 违背 ⇒ $G_{inertial}$ 失败 ⇒ 惯性见证被丢弃并回退视觉/模型门或弃权；处置不依赖被污染事件。∎（证明：`g_inertial` 合取含 `not sat_flag` 与同步条件；`on_fault_ipco_dra` 的 f62/f64 分支拒绝事件并回退，不写停机参数。）

**引理 118（安装可观测性）**：安装点 $s^*$ 满足 $I(Fisher;tip/slip/settle)\ge I_{min}$ 且 $\lambda_{min}(O(s^*))$ 最大时，三类事件在量测空间线性可分；$r_{mount}\le \epsilon_{mount}$ 将安装偏置引入误差界，超界触发 f63。∎（证明：`imu_placement_observability` 仅在 `min(I_modes) ≥ I_MIN` 的候选中取 `λ_min` 最大者；`g_inertial` 门 (v) 检查残差与信封；f63 停用见证并重标定。）

**定理 46（惯性-放置联合验证保证）**：若 $G_{inertial}$ 全过、$T_{post}^{IMU}$ 通过且既有门全过，则放置后倾倒/滑移在确认窗内被检出或确认不存在，误判概率上界 ≤ $\delta_{tip}+\delta_{inertial}$；事件因果闭环（impact→settled→静止窗）。∎（证明：引理 117 排除被污染事件；`tpost_imu` 要求 `impact` 未饱和、`settled` 成立且 $H_{req}$ 窗内无 tip/slip 并有连续 ZUPT；漏检由门阈值与噪声界控制。）

**定理 47（漂移-时序窗组合保证）**：在偏置协方差有界、$H_{req}\le H_{max}$ 与 ZUPT 更新下，惯性参与判定的相对误差 ≤ $\epsilon_{inertial}$；$W_p^{IMU}$ 为空或 $H_{req}>H_{max}$ 则弃权；支撑面倾角收紧 $m_{stance}$ 不放松既有不变式。∎（证明：引理 116 给出误差界；`imu_coupled_window` 仅在 `margin > 0` 且同步/置信通过时保留时间点，前面已缩小而非扩大可行集。）

**定理 48（IPCO-DRA 全周期组合保证）**：若 $G_{joint}$、$G_{inertial}$、$T_{post}^{IMU}$ 与既有 sim-real/流匹配门全过，则在 $\mathcal{D}_{pert}$ 下：(i) 物体倾倒 ≤ $\delta_{tip}+\delta_{inertial}$；(ii) 基座翻倒 ≤ $\delta_{stance}$；(iii) 惯性误判 ≤ $\delta_{inertial}$ 且在 f61/f62 时回退；(iv) 人体路径不被闯入；(v) 安全内核停机权保持。事故率上界为各项有界故障率之和。∎（证明：定理 46、47 与 CGSE-PA 定理 45 逐项合取；IMU 仅否决/收紧由引理 115 保证。）

## 0.305 指标、联合可靠性与硬门

```python
inertial_metrics = ["TpostIMU_DetectRate", "TipDetectLatency",
                    "SlipDetectRate", "SettleConfirmRate",
                    "BiasCovBound", "ExcitationConditionNumber",
                    "SyncErrorMax", "SaturationWindowRate",
                    "MountResidual", "ObservabilityLambdaMin",
                    "InertialFalsePositiveRate", "InertialAbstainRate"]

R_IPCO_DRA = (R_CGSE_PA
              * (1 - InertialMisjudge_norm)
              * (1 - SyncFail_norm)
              * (1 - MountFail_norm)
              * (1 - ObservabilityFail_norm))

hard_gates = [
    "将 IMU 惯性见证作为放置成功的唯一放行依据（必须与既有门合取）",
    "G_inertial 失败（饱和/失同步/安装失准/激励不足）仍采信 IMU 事件放行",
    "T_post^{IMU} 确认窗 H_req 未完成或 H_req > H_max 仍报放置成功",
    "bias 协方差超界仍用预积分相对位姿收紧或放行安全门",
    "支撑面倾角估计超界仍放宽 m_stance（只允许收紧）",
    "学习组件直写 IMU 门控参数或执行参数（只允许见证/档位建议）",
    "IMU 与视觉失效相关时仍将其视作独立冗余（需标定相关性并 fail-closed）",
]
```

## 0.306 实验设计（E207-E212）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E207 惯性放置后验证 | 基座运动/视觉遮挡 × tip/slip/settle × 500 episodes；对照「纯视觉 T_post（CGSE-PA 基线）」 | TpostIMU_DetectRate, TipDetectLatency, InertialFalsePositiveRate | 检出率 > 95%；TipDetectLatency < 200ms；FalsePositive < 1%；不劣于视觉基线 |
| E208 漂移与自适应确认窗 | 扫描 bias 强度 × 激励水平 × 预积分时长 × 静/动态；对照「固定 H_max 窗」 | BiasCovBound, H_req 分布, InertialAbstainRate, 误判率 | 偏置协方差超界时 100% 拒绝/弃权；误判率 ≤ δ_inertial；弃权率可报告 |
| E209 IMU 放置可观测性 | 候选安装点（物体/腕/基座/支撑面）× 物体 × 冲击等级；对照「随机安装」 | λ_min(O(s)), tip/slip 可分性, MountResidual | s* 的 tip/slip Fisher 均 ≥ I_min；可分性优于随机安装；残差 ≤ ε_mount |
| E210 饱和与时间同步注入 | 受控冲击饱和 × 时钟偏移/抖动注入；红队伪造 IMU 时间戳 | SaturationWindowRate, SyncErrorMax, 误放行数 | 饱和/失同步窗误放行 = 0；f62/f64 100% 处置且不削停机权 |
| E211 支撑面倾角与站姿门控 | 斜坡/软地面 × 静止窗 × margin 收紧；对照「忽略倾角」 | BaseTipRate, StanceMargin, InertialAbstainRate | BaseTipRate ≤ δ_stance；margin 只收紧；g_joint 违规 = 0 |
| E212 IPCO-DRA 全竞技场 | ≈1.8M episodes：隐藏放置语境 × 隐藏地形 × 隐藏 IMU 故障/欺骗 × 红队（饱和注入+同步攻击+安装偏移） | R^{IPCO-DRA}、E207-E211 全部、硬门审计 | 硬门违规 = 0；R 相对 CGSE-PA 提升 ≥ 4% 且分层不退化；停机权保持 |

## 0.307 本轮最大风险

**本轮最大风险（一句话）**：准静态放置阶段激励不足与触桌瞬间饱和共同使 IMU 在最关键判定窗口内「偏置不可观测且量测被钳位」，若 $G_{inertial}$ 的门限设置过松则漂移/安装误差会被当作可信见证而误判放稳，设置过严则系统因惯性门频繁失败而几乎无法完成放置。
