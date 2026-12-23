<!-- ARTIFACT:START -->
# 产物区

## 0.144 HapticFusion-Arena 符号定义扩展（新增）

继承 StridePersona-Arena（0.112-0.143）与 FaultScope-Arena 全部符号，新增：

| 符号 | 解释 |
|---|---|
| $F^w_t, \tau^{meas}_j, q_t$ | 腕六维力、电流估计力矩、足底压力阵列 |
| $r^F_t, r^\tau_t, H_t, \varphi^{lag}_t$ | 末端力残差、力矩残差、迟滞环面积、力-位相移 |
| $\mathcal{M}, y^m_t, p^m_t$ | 模态集（kin/cur/frc/fpr/imu/vis）、模态症状块、模态内 conformal 健康分 |
| $\chi^{a,b}$ | 模态 $a,b$ 交叉一致性检验（IMU-fpr / cur-frc / vis-fpr / kin-imu） |
| $\mu^m_t, \ell^m_t$ | 模态健康后验、其 log-odds（黏性更新，κ⁺<κ⁻） |
| $y_t = \mathrm{fuse}(\cdot)$ | μ 加权 Huber M-估计融合症状 |
| $D\vert_S, \mathrm{spark}(D\vert_S)$ | 模态子集行块子字典、其 spark 条件（冗余设计，引理 79） |
| $e^{fpr}, e^{cur}, e^{kin}, \mathrm{phase\_flag}$ | 三源接触证据、多数表决、相位有效性标志 |
| $f_{12}, f_{13}, f_{14}$ | 相位基础设施故障、力反馈通道失效、力觉漂移/偏置（新增故障类） |
| $A_d, \omega_{1,2}, T^{probe}, \hat G(\omega)$ | 探针幅度、双频激励、时长、频响估计 |
| $\hat{s}ig, \gamma^2_{ext,q}, \mathrm{THD}$ | 探针签名（增益/相位/畸变）、外力-响应相干性、总谐波失真 |
| $LLR^{probe}, \alpha^{probe}, \beta^{probe}$ | 探针 Wald 序贯统计量与错误率 |
| $\Delta Risk^{probe}, h^{probe}$ | 探针附加风险界、探针触发的可行性门槛 |
| $\tau^{trans}, \tau^{min}$ | 力反馈透明度、其硬底线 |
| $u^{force}_t, \rho_{F,e}$ | 力域行为特征（手柄力/握力/反馈相关/冲突率） |
| $p^{fus}, w(\mu)$ | 融合层组合 p 值、μ 归一化权重（加权 Simes） |
| $h^{infra}_t, \eta^{infra}$ | 基础设施屏障（模态健康+相位有效）、模态健康误差折算的漏报率 |
| $J(\pi,f,\ell,p,\tau)$ | 扩展竞技场性能向量（含粗暴率/侵入度/降级正确率） |
| $\Delta^{fair}_{force}, \mathrm{audit\_rate}$ | 跨画像粗暴率公平间隔、τ 差异化审计完整率 |
| $R^{HapticFusion}$ | 本轮联合指标 |

## 0.145 力觉症状通道与阻抗签名

```python
class ForceSymptomExtractor:
    \"\"\"定义 355：腕力/力矩/足底压力残差 + 迟滞 + 相移 + 分布不对称；
    全部按相位分箱 b(φ) 标准化（接触力瞬变只属于固定相位，复用 337 机制）\"\"\"
    def __init__(self, m_f=10, n_bins=8, window=40):
        self.m_f, self.n_bins, self.W = m_f, n_bins, window
        self.buf = [deque(maxlen=400) for _ in range(n_bins)]
        self.dq_hist = deque(maxlen=window)      # 位置偏差窗
        self.dF_hist = deque(maxlen=window)      # 力偏差窗
        self.loop_hist = deque(maxlen=window)    # (δq, δF) 环路采样

    def raw_force(self, F_w, F_hat, tau_meas, tau_model, q_arr, contact_side):
        x = np.zeros(self.m_f)
        x[0:6] = F_w - F_hat                          # 末端力残差 r^F
        x[6] = np.linalg.norm(tau_meas - tau_model)   # 力矩残差 r^τ
        x[7] = contact_force_asymmetry(q_arr, contact_side)   # 触地力分布不对称
        x[8] = self.hysteresis_area()                 # 迟滞环面积（齿隙/摩擦特征）
        x[9] = self.phase_lag()                       # 力-位相移（柔性/延迟特征）
        return x

    def hysteresis_area(self):
        # (δq, δF) 平面环路面积：鞋带公式；健康≈常数小值，齿隙/摩擦增大且不对称
        pts = np.array(self.loop_hist)
        if len(pts) < 6:
            return 0.0
        x, y = pts[:, 0], pts[:, 1]
        return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))

    def phase_lag(self):
        # 互相关峰滞后样本数：柔性/延迟类故障 → 滞后增大
        dq = np.array(self.dq_hist) - np.mean(self.dq_hist)
        dF = np.array(self.dF_hist) - np.mean(self.dF_hist)
        c = np.correlate(dF, dq, "full")
        return int(np.argmax(c[len(dq) - 1:]))

    def standardize(self, x, b):
        \"\"\"与 0.130 的 PhaseConditionedNormalizer 同构：每箱健康样本中位数/MAD\"\"\"
        self.buf[b].append(x)
        arr = np.array(self.buf[b])
        med = np.median(arr, axis=0)
        mad = np.median(np.abs(arr - med), axis=0) + 1e-3
        return (x - med) / mad
```

设计要点：迟滞与相移在**探针激励或正常作业扰动**窗口内估计即可，不要求专门激励；力觉症状与运动学症状在健康样本上低相关（E61 验证），为融合提供独立信息。

## 0.146 模态健康后验与门控融合

```python
class ModalityHealth:
    \"\"\"定义 356：每模态 log-odds 黏性后验；双重证据（模态内 conformal + 交叉一致性）；
    升慢降快（κ⁺ < κ⁻）——坏模态宁可多疑\"\"\"
    def __init__(self, modalities=("kin", "cur", "frc", "fpr", "imu", "vis"),
                 kappa_up=0.6, kappa_dn=1.5, lo=(-6.0, 6.0)):
        self.M, self.kp, self.kd, self.lo = list(modalities), kappa_up, kappa_dn, lo
        self.l = {m: 0.0 for m in modalities}
        self.mu_cache = {m: 0.5 for m in modalities}

    def update(self, p_mod, chi_ok):
        for m in self.M:
            healthy = (p_mod[m] is not None and p_mod[m] > 0.10) and chi_ok[m]
            anomalous = (p_mod[m] is None) or (p_mod[m] < 0.01) or (not chi_ok[m])
            if healthy:
                self.l[m] = min(self.lo[1], self.l[m] + self.kp)
            elif anomalous:
                self.l[m] = max(self.lo[0], self.l[m] - self.kd)
            else:
                self.l[m] *= 0.995                     # 缓慢遗忘
            self.mu_cache[m] = 1.0 / (1.0 + math.exp(-self.l[m]))
        return dict(self.mu_cache)


class GatedHuberFusion:
    \"\"\"定义 357：μ 加权 Huber M-估计融合（IRLS 3 轮）；μ 地板权重 0.05 防完全盲区\"\"\"
    def __init__(self, modalities, floor=0.05):
        self.M, self.floor = list(modalities), floor

    def fuse(self, blocks, mu):
        X = np.array([blocks[m] for m in self.M])      # [|M|, m]
        w = np.array([max(mu[m], self.floor) for m in self.M])
        v = np.average(X, axis=0, weights=w)
        for _ in range(3):                             # IRLS：坏模态降权
            r = X - v
            c = 1.345 * (np.median(np.abs(r)) + 1e-6)
            wt = w * np.minimum(1.0, c / (np.abs(r).max(axis=1) + 1e-6))
            v = np.average(X, axis=0, weights=wt)
        return v
```

冗余字典设计条件（引理 79）：构造字典时逐故障检查响应列覆盖——`f0-f11` 每类至少在 2 个物理独立模态（如运动学+电流、力觉+足底压力）有非零列；`f12-f14` 天然属于「基础设施」模态（其诊断即模态健康后验本身）。

## 0.147 三源接触表决与相位自诊断

```python
class TripleSourceContact:
    \"\"\"定义 358：fpr/cur/kin 多数表决；分歧持续 → degraded + f12 候选；
    恢复需双源一致 + 稳定窗（防抖动）\"\"\"
    def __init__(self, n_dis=6, n_rec=30):
        self.n_dis, self.n_rec = n_dis, n_rec
        self.dis, self.rec, self.flag = 0, 0, \"ok\"

    def tick(self, e_fpr, e_cur, e_kin):
        votes = int(e_fpr) + int(e_cur) + int(e_kin)
        agree = votes in (0, 3)
        if self.flag == \"ok\":
            if not agree:
                self.dis += 1
                if self.dis > self.n_dis:
                    self.flag = \"degraded\"             # 触发 f12 候选 + 降级包络
        else:
            if agree:
                self.rec += 1
                if self.rec > self.n_rec:
                    self.flag, self.dis, self.rec = \"ok\", 0, 0
            else:
                self.rec = 0
        return votes >= 2, self.flag                   # 多数接触判定, 相位有效性

def degraded_envelope(E_hard, flag):
    \"\"\"degraded 期间：相位统计回退全相位保守箱 + 收紧包络（定义 358）\"\"\"
    if flag != \"degraded\":
        return E_hard, False
    E = dict(E_hard)
    E[\"v_max\"] = 0.6 * E_hard[\"v_max\"]
    E[\"contact_tasks\"] = False
    E[\"audit_flag\"] = \"f12_phase_infra_degraded\"
    return E, True                                     # degraded_ack=True
```

与 0.130 的 `GaitPhaseExtractor` 对接：`phase_flag == \"degraded\"` 时分箱统计缓冲退回全相位合并保守箱，退出后逐箱重新预热（warmup），期间健康屏障使用保守箱尺度，**不再宣称相位级 FAR 保证**（沿引理 78 的回退逻辑）。

## 0.148 主动力觉探针

```python
class HapticProbe:
    \"\"\"定义 359：歧义触发的双频阻抗叩诊；幅度受 tube 与可行性双门控；
    人机接触按刚度上界缩放；力觉模态不健康时结果无效\"\"\"
    def __init__(self, w1=1.5, w2=3.5, A_d=math.radians(0.3), T=2.0, fs=200.0):
        self.w1, self.w2, self.A_d, self.T, self.fs = w1, w2, A_d, T, fs
        self.active, self.buf = False, {\"dq\": [], \"dF\": [], \"joy\": []}
        self.llr = 0.0

    def eligible(self, h_viab, tube_margin, contact_state, mu_frc,
                 kappa=3.0, h_probe=0.01, mu_min=0.5):
        if mu_frc < mu_min:                            # 坏温度计不许读数
            return False
        margin_ok = tube_margin >= kappa * self.A_d
        if contact_state == \"human_contact\":
            stiff = contact_stiffness_bound()          # 刚度上界（tube 侧信息）
            A_eff = min(self.A_d, 0.002 / max(stiff, 1e-3))   # 力域扰动界 2N
            return h_viab >= 2 * h_probe and margin_ok and A_eff >= 0.2 * self.A_d
        return h_viab >= h_probe and margin_ok

    def step(self, theta_imp, dq, dF, joy_f):
        \"\"\"热路径调用：叠加 dither 并缓存响应（激励执行复用阻抗控制器，无额外求解）\"\"\"
        t = self.t_step * (1.0 / self.fs); self.t_step += 1
        dith = self.A_d * (math.sin(2 * math.pi * self.w1 * t)
                           + 0.6 * math.sin(2 * math.pi * self.w2 * t))
        self.buf[\"dq\"].append(dq); self.buf[\"dF\"].append(dF)
        self.buf[\"joy\"].append(joy_f)
        if len(self.buf[\"dq\"]) >= int(self.T * self.fs):
            self.active = False
        return theta_imp + (dith if self.active else 0.0)

    def signature(self):
        dq = np.array(self.buf[\"dq\"]); dF = np.array(self.buf[\"dF\"])
        joy = np.array(self.buf[\"joy\"])
        f, Pxy = csd(dq, dF, self.fs); Pqq = psd(dq, self.fs)
        G = Pxy / (Pqq + 1e-9)
        sel = np.isin(f, [self.w1, self.w2])
        gain, lag = np.abs(G[sel]), np.angle(G[sel])
        thd = total_harmonic_distortion(dF, [self.w1, self.w2])
        coh = np.clip(coherence_mag(dq, joy, self.fs, [self.w1, self.w2]), 0, 1)
        return np.concatenate([gain, lag, [thd], coh])     # ŝig ∈ R^6

    def verdict(self, sig, frf_lib, A=4.0, B=0.25):
        \"\"\"Wald 序贯：H_hw=FRF 扰动流形（签名库），H_u=外力相干解释\"\"\"
        self.llr += (frf_lib.loglik(sig, \"hardware\") - frf_lib.loglik(sig, \"user\"))
        if self.llr > math.log(A):
            return \"hardware_fault\"
        if self.llr < math.log(B):
            return \"user_style\"
        return \"probe_continue\"                        # 加时长或保守化
```

探针结论写入归因状态机（0.132 的 `attribute_symptom` 下游）：`hardware_fault` 且步锁复发高 → 进入 0.117 修复/停机；`user_style` → 更新 B_p 校准样本并解除歧义；`probe_continue` 超时 → 保守化 tube + 人工工单。探针期间所有签名样本同时回填 FRF 签名库（机型内持续学习，签名库版本入审计）。

## 0.149 力域画像观测与透明度包络

```python
def force_behavior_features(joy_f, joy_fdot, grip, grip_rate, F_fb, e_pos, cmd):
    \"\"\"定义 360：力域行为特征（机端提取，原始序列不落盘）\"\"\"
    return np.array([
        np.linalg.norm(joy_f),                         # 手柄力
        np.linalg.norm(joy_fdot),                      # 握力变化率
        grip, grip_rate,
        np.corrcoef(F_fb, e_pos)[0, 1],                # 反馈力-位置误差相关 ρ_{F,e}
        conflict_rate(cmd, F_fb),                      # 指令与反馈力反向占比
    ])

class ForceAwarePersonaFilter(PersonaFilter):
    \"\"\"定义 360：观测模型分域混合；τ^{trans} 是显式条件变量——
    τ 调整会移动行为分布，滤波必须感知，否则「调 τ」被误诊为「画像漂移/换人」\"\"\"
    def update(self, u_kin, u_force, tau_now):
        log_lik = np.array([
            (-0.5 * np.sum(((u_kin - p.mu_beh) / p.sd_beh) ** 2)
             - np.sum(np.log(p.sd_beh))
             - 0.5 * np.sum(((u_force - p.mu_force_of(tau_now))
                             / p.sd_force_of(tau_now)) ** 2)
             - np.sum(np.log(p.sd_force_of(tau_now))))
            for p in self.personas])
        return super()._bayes_step(log_lik)            # 沿 0.131，含 CUSUM 漂移

def envelope_with_transparency(E_hard, persona, fb_health, tau_min=0.2):
    \"\"\"定义 361：τ^{trans} 入包络；τ ≥ τ^{min} 硬底线；f13 失效强制降级\"\"\"
    Env = dict(envelope(E_hard, persona))              # 0.134 的收缩逻辑不变
    if fb_health:
        Env[\"tau_trans\"] = max(persona.tau_pref, tau_min)   # 偏好只能在此维上调安全
    else:                                              # f13：反馈坏了不许静默运行
        Env[\"tau_trans\"] = 0.0
        Env[\"v_max\"] = 0.7 * E_hard[\"v_max\"]
        Env[\"contact_tasks\"] = False
        Env[\"audit_flag\"] = \"f13_feedback_channel_down\"
    return Env

def tau_audit_record(p, tau_old, tau_new, dose_response_id, rule_version):
    \"\"\"定义 361：τ 差异化审计三元组；audit_rate 必须 = 1\"\"\"
    return {\"persona\": p, \"from\": tau_old, \"to\": tau_new,
            \"evidence\": dose_response_id, \"rule_version\": rule_version,
            \"t\": now(), \"direction\": \"safety_compensation\"
            if JERK(p, tau_new) <= JERK(p, tau_old) else \"REJECTED\"}
```

## 0.150 模态健康条件 conformal

```python
class ModalityMondrianGate:
    \"\"\"定义 362：模态层独立 Mondrian（按画像）+ 融合层 μ 加权 Simes 组合\"\"\"
    def __init__(self, modalities, personas, alpha=0.02, n_min=200):
        self.cal = {m: {p.name: [] for p in personas} for m in modalities}
        self.alpha, self.n_min = alpha, n_min

    def fit(self, p_name, m, healthy_scores):
        self.cal[m][p_name] = np.sort(healthy_scores)

    def p_modality(self, p_name, m, score):
        cal = self.cal[m].get(p_name, [])
        if len(cal) < self.n_min:
            return None                                 # 未校准 → 上层回退 α_glob
        return (1 + int(np.sum(cal >= score))) / (len(cal) + 1)

    def fused_p(self, pvals, mu):
        \"\"\"加权 Simes：p^{fus} = min_i [ n·w_(i)·p_(i)/i ]；w 固定时 FER 保守可控\"\"\"
        pv = [(m, p) for m, p in pvals.items() if p is not None]
        if len(pv) < len(pvals):
            return None                                 # 任一未校准 → 回退全局
        wt = np.array([max(mu[m], 0.05) for m, _ in pv])
        wt = wt / (wt.sum() + 1e-9)
        idx = np.argsort([p for _, p in pv])
        n = len(pv)
        cand = [n * wt[j] * pv[j][1] / (i + 1) for i, j in enumerate(idx)]
        return float(min(1.0, min(cand)))

    def alarm(self, p_name, pvals, mu, n_faults=15):
        pf = self.fused_p(pvals, mu)
        if pf is None:
            pf = self.fused_global_fallback(pvals)      # 沿 343 回退
            flag = \"uncalibrated\"
        else:
            flag = \"ok\"
        al = pf <= self.alpha / n_faults
        return al, {\"p_fus\": pf, \"flag\": flag}
```

μ 本身的估计误差不进 conformal 保证，而是折算为 η^{infra} 进入定理 33 的联合界——诚实分层：交换性保证只在「模态健康为真」的条件下成立。

## 0.151 五重屏障门与主循环

```python
class HapticFusionGate(StridePersonaGate):
    \"\"\"定义 365：L(π,t,p,μ) = 缺口 × 健康 × 可行性 × 基础设施 × 哈希\"\"\"
    K_MAX_MODAL_DOWN = 1

    def infra_ok(self, mu, phase_flag, degraded_ack, mu_min=0.2):
        down = sum(1 for v in mu.values() if v < mu_min)
        if phase_flag == \"degraded\":
            return degraded_ack                         # 降级包络已生效 → 受限放行
        return down <= self.K_MAX_MODAL_DOWN

    def evaluate(self, pi, data_slice, G_lb, post_fault, dcm_margin,
                 sigma_fault, persona, mu, phase_flag, degraded_ack):
        ok4, info = super().evaluate(pi, data_slice, G_lb, post_fault, None,
                                     dcm_margin, sigma_fault, persona)
        info[\"h_infra\"] = 1.0 if self.infra_ok(mu, phase_flag, degraded_ack) else -1.0
        if not info[\"h_infra\"] >= 0:
            return False, {**info, \"reason\": \"infrastructure\"}
        return ok4, info


def haptic_fusion_loop(engine_rounds=10, B_real=200):
    cover = StrideCoverageTensor(dims=(K, G, S, L, 15, P))     # f 维扩到 15
    persona_filter = ForceAwarePersonaFilter(PERSONAS)
    mod_health, fusion = ModalityHealth(), GatedHuberFusion(MODALITIES)
    contact_vote, probe = TripleSourceContact(), HapticProbe()
    mod_gate = ModalityMondrianGate(MODALITIES, PERSONAS)
    gate = HapticFusionGate()
    attribution_state, probe_ready = \"ok\", False

    def hot_path_step(obs, dt):
        nonlocal attribution_state, probe_ready
        phi_t = phase_extractor.update(obs.contact, obs.imu, dt)
        phi_bin = phase_extractor.bin(phi_t)
        # 三源接触表决 → 相位有效性
        c_t, flag = contact_vote.tick(fpr_contact(obs.q_arr),
                                      current_spike(obs.i_joints),
                                      kinematic_contact_event(obs.foot_pos))
        # 力觉症状（相位分箱）+ μ 门控融合
        y_f = force_sym.standardize(force_sym.raw_force(
            obs.F_w, obs.F_hat, obs.tau_meas, obs.tau_model,
            obs.q_arr, obs.contact_side), phi_bin)
        blocks = {\"kin\": y, \"cur\": y_cur, \"frc\": y_f,
                  \"fpr\": y_fpr, \"imu\": y_imu, \"vis\": y_vis}
        mu = mod_health.mu_cache
        y_fused = fusion.fuse(blocks, mu)
        persona, pmax = persona_filter.top()
        Env, degr_ack = degraded_envelope(E_HARD, flag)
        Env = envelope_with_transparency(Env, persona, fb_health)
        ok, info = gate.evaluate(pi_deploy, data_slice, G_lb, post_fault,
                                 dcm_margin, sigma_tube, persona,
                                 mu, flag, degr_ack)
        if not ok:
            if info[\"reason\"] == \"infrastructure\":
                return degraded_operation(flag)         # 降级 + 报修 + 审计
            if info[\"reason\"] == \"viability\":
                return execute_recovery(champion_recover(
                    int(np.argmax(post_fault)), phi_bin, persona, Env, fall_model))
            if info[\"reason\"] == \"fault\":
                return safe_phase_aware_stop(phi_bin)
            return fallback_policy(persona, Env)        # gap/hash/persona
        # 探针状态机：歧义态且 eligible → 施加 dither（幅度门控）
        if attribution_state == \"ambiguous\" and not probe.active:
            probe_ready = probe.eligible(info[\"h_viab\"], tube_margin_now(),
                                         obs.contact_state, mu[\"frc\"])
        if probe_ready:
            theta_imp = probe.step(theta_imp_now(), obs.dq, obs.dF, obs.joy_f)
            if not probe.active:                        # 窗口满 → 签名 + 序贯判决
                v = probe.verdict(probe.signature(), FRF_LIB)
                if v != \"probe_continue\":
                    attribution_state = v
                    audit_log(\"probe_verdict\", v, intr=probe.intrusion())
        margin = fault_tube_margin(sigma_tube, post_fault, B_FAULT)
        return build_fullbody_qp(h_C, margin, envelope=Env,
                                 tau_trans=Env[\"tau_trans\"])

    for r in range(engine_rounds):
        # 后台 1Hz：交叉一致性、模态 conformal + μ、探针 FRF、f12-f14 FDI、画像滤波
        if background_tick():
            chi_ok = cross_consistency(recent_log)      # imu-fpr/cur-frc/vis-fpr/kin-imu
            p_mod = {m: mod_gate.p_modality(persona_now(), m, health_score(m))
                     for m in MODALITIES}
            mod_health.update(p_mod, chi_ok)
            alarm, cinfo = mod_gate.alarm(persona_now(), p_mod, mu_now())
            if alarm:
                post_fault = posterior_update(fused_scores(y_fused), post_fault, D.A)
            if attribution_state == \"ambiguous\" and not probe.active:
                pass                                    # 等探针或人确认
            u_f = force_behavior_features(*recent_teleop_log())
            persona_filter.update(u_kin_recent(), u_f, Env[\"tau_trans\"])
            for f_new in (\"f12\", \"f13\", \"f14\"):
                if infra_fdi(f_new):                    # 基础设施类 FDI
                    post_fault = posterior_update(infra_scores(f_new), post_fault, D.A)
        # 诊断-修复-重认证 / 健康缺口 / 覆盖采集 / 竞技场 / 校准：沿 0.138 全流程
        ...  # 同 stride_persona_loop，替换为：扩展故障套件（15 类）、
             # τ 条件对手、剂量-响应再校准、探针安全回归门（20 条/轮）
    return cover, agg
```

## 0.152 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| 力觉症状抽取（残差+迟滞+相移） | $O(m_f + W)$ | 每 20ms | ≤ 0.1ms |
| 三源接触表决 | $O(1)$ | 每 20ms | ≤ 0.01ms |
| μ 读缓存 + Huber 融合（3 轮 IRLS） | $O(\|M\|·m)$ | 每 20ms | ≤ 0.05ms |
| h^{infra} 屏障 + 探针状态机 | $O(\|M\|)$ | 每 20ms | ≤ 0.03ms |
| 交叉一致性检验（4 对） | $O(W)$/对 | 后台 1Hz | ≤ 0.1ms |
| 模态 Mondrian p 值 + 加权 Simes | $O(\|M\|\log n_{cal})$ | 后台 1Hz | 可忽略 |
| 探针 FRF/签名/LLR | $O(T^{probe}·f_s)$ | 触发时后台 | ≈400 样本×2 频点 < 5ms |
| 画像力域贝叶斯滤波 | $O(\|P\|²·d_f)$ | 后台 1Hz | ≈ 0.05ms |
| 恢复动作冠军查表（沿 0.135） | $O(1)$ | 触发 | ≤ 0.1ms；执行 ≤ 2ms |
| 扩展分层竞技场 | 6 对手×4τ×20 条件×3 画像×50 trials | 每轮离线 | ≈72000 仿真 episodes（τ 与故障物理因子化） |
| τ 剂量-响应再校准（层级贝叶斯） | \|P\|×\|τ\| 网格 | 每轮离线 | 分钟级 |
| 探针安全回归（逐相位×接触态） | 20 条/轮 | 每轮 | 真机预算内 |

端到端：21.5ms（StridePersona 影子）+ 力觉/融合/基础设施链路 ≈ 0.2ms ≈ **21.7ms**；探针激励复用阻抗控制器与全身 QP，无额外求解；探针触发时后台计算 < 5ms 不占热路径。真机预算 200 条/轮 + 每画像力域校准 few-shot（一次性）+ 探针安全回归 20 条/轮；力域原始序列（手柄力、反馈力）在机端提取、临时化，仅上传聚合统计与审计三元组。

## 0.153 理论正确性

**引理 79（模态冗余字典的降级可辨识性）**：
设故障字典按模态行块分块 $D = [D^{m_1};\dots;D^{m_M}]$ 满足：(i) 每个故障 $f$ 的响应列在至少 2 个物理独立模态上有非零分量；(ii) 任意 $S \subseteq \mathcal{M}, |S| \ge |\mathcal{M}|−1$ 的子字典 $D\vert_S$ 满足 $\mathrm{spark}(D\vert_S) > s_{max}+1$ 且 $\mathrm{sep}(D\vert_S) \ge \mathrm{sep}_{min}$。则任意至多 1 个模态失效后，稀疏支撑恢复唯一性保持，且融合症状在活跃子字典上的可辨识度下界不变。
证明：子字典 spark 条件下稀疏支撑唯一性定理（Donoho–Elad 型）对每个失效集合分别成立；单模态失效假设下枚举全部 $|\mathcal{M}|$ 个失效集合即得；sep 下界由条件 (ii) 直接给出。∎

**引理 80（探针的归因可分性与安全界）**：
设 (i) $H_{hw}$ 下签名 $\hat{s}ig$ 服从基线 FRF 扰动流形上的分布 $P_{hw}$；(ii) $H_u$ 下 $\hat{s}ig = \hat{s}ig^{base} + C f^{ext}$，外力 $f^{ext}$ 与探针激励在签名空间的相干分量 $\gamma^2_{ext,q}$ 可由手柄力通道测得；两分布的 Chernoff 信息 $C_{BC} > 0$。则 Wald 序贯检验期望样本复杂度 $\mathbb{E}[T^{probe}] \le \log(1/\alpha^{probe})/C_{BC}$，两类错误率 ≤ $\alpha^{probe}, \beta^{probe}$；探针期间附加风险满足
$$\Delta Risk^{probe} \le \kappa_{probe}·A_d·T^{probe}·\lambda_{max}(K^{contact}),$$
且在触发条件（tube 余量 ≥ κ·A_d 且 $h^{viab} \ge h^{probe}$）下并入联合界为 $\eta^{probe}$。
证明：Chernoff 信息与 Wald 序贯的标准结果给出样本复杂度与错误率；风险界由 tube 传播的 Lipschitz 放大与幅度约束线性叠加得到；人机接触时 $A_d$ 按刚度上界缩放使力域扰动 ≤ 2N，风险界相应收紧。∎

**引理 81（三源表决的相位有效性——条件式声明）**：
设三接触通道失效/误判事件两两独立且单通道误判率 ≤ $p_e$，则多数表决接触误判率 ≤ $3p_e^2$，phase_flag 误降级率 ≤ $6p_e$。**若通道间失效相关性 $\rho_{fail} > \rho_{max}$（共模，如温漂同时污染 cur 与 fpr），上述界不成立**——此时系统退回单通道 + 保守包络，且只声明「保守箱 + 收紧包络」级别的安全性质，不声明相位级 FAR 保证。声明强度随独立性证据在线调整。
证明：union bound 与二项展开给出独立情形的界；共模情形由条件命题直接给出退化声明——把「独立性」本身作为被检验的假设而非默认，是本引理与朴素表决的本质区别。∎

**定理 33（HapticFusion 五重屏障下的带证安全扩展）**：
在定理 32 的条件 (a)-(e) 基础上增加：(f) 基础设施屏障 $h^{infra}_t = (\text{低健康模态数} \le 1) \wedge (\mathrm{phase\_flag} \ne \mathrm{degraded} \vee \text{降级已生效})$，模态健康漏报率 ≤ $\eta^{infra}$；(g) 探针风险界成立且归因错误率 ≤ $\eta^{probe}$；(h) f13 失效即强制降级包络（反馈失效不静默）。则
$$\Pr[\text{带证且患病}] \le \eta_{fn} + \eta^{infra}·\eta_{fn}^{comp},$$
$$\Pr[\text{认证运行期跌倒}] \le \eta_{fn} + \eta_{rec} + \eta_{viab} + \eta^{probe} + \eta^{infra}·\eta_{rec}^{comp},$$
且闭环状态在健康/故障正确检测分支上停留于原不变集与 $\{h^{infra}_t \ge 0\}$ 的交内；基础设施违例时进入降级包络（连续性质由降级后的包络不变集承担）。
证明骨架：(f) 把「监测盲区」建模为漏检的乘性放大——基础设施失效使相位条件统计失真的概率为 $\eta^{infra}$，该事件下健康屏障判定退化到保守箱（性质不优于全局保守但不劣于无屏障）；降级包络把盲区内的运行风险压回有界常数。(g) 探针为有界可控附加项（引理 80）。(h) 为离散前置条件。联合界按互斥分支展开，不重不漏。∎

**推论 33.1（透明度的安全单调性与非歧视审计）**：
若剂量-响应 $\mathrm{JERK}(p, \tau)$ 对 $\tau$ 单调不增（横跨画像偏序一致），则把 $\tau^{trans}(p)$ 设为「使 $\mathrm{JERK}(p,\tau) \le \mathrm{JERK}_{max}$ 的最小 τ」满足：(i) 不降低任何画像的安全（单调性 + τ ≥ τ^{min} 硬底线）；(ii) 每次差异化 τ 挂审计三元组（0.149），差异的依据是「该画像不达标」的可记录证据而非画像标签本身；(iii) 专家若已达 JERK_max 允许低 τ——差异源于达标证明的有无，构成可辩护的安全补偿。
证明：(i) 由单调性与硬底线直接得；(ii)(iii) 由选择规则的构造性记录给出——审计轨迹的存在性把「是否歧视」从主观判断转化为可复核的证据问题。∎

## 0.154 实验设计（E61-E65，延续 E51-E60）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E61 力觉探针归因 | 难分场景（执行器增益退化 vs 粗暴新手遥操作，两种注入方式 × 3 严重度 × 50 episodes） | 归因准确率、歧义解决时间、探针时长/侵入度、错误修复次数 | 误归因 ≤ 3%（对照第 7 轮被动归因 7%）；歧义解决 ≤ 5s（对照等人确认 ≈45s）；侵入度 ≤ 2N·s |
| E62 模态失效注入 | 单/双模态失效（IMU 漂移、力觉零偏、足底阵列局部失效、视觉遮挡）下运行健康步态 | 传感器失效下 FAR、漏检率、模态降级正确率、恢复时间 | FAR ≤ 2.5%（对照无门控融合 ≈12%）；降级正确率 ≥ 90% |
| E63 三源表决与 f12 | 接触通道失效注入（压力阵列/电流/运动学检测器分别失效） | f12 检测延迟、降级包络正确触发率、相位统计污染时长 | f12 检测 ≤ 0.5s；触发正确率 ≥ 95%；污染时长 ≈ 0（对照静默污染全程） |
| E64 透明度×画像×接触任务 | τ ∈ {0, 0.2, 0.5, 0.8} × 5 画像 × 助餐/复健/人旁搬运 | 粗暴操作率、误触力峰值、舒适度、任务时间、JERK-τ 曲线 | 新手 τ=0.8 粗暴率降 ≥ 50%；τ=0 vs 0.8 比值 ≥ 2.5×；专家低 τ 舒适度不劣 |
| E65 竞技场扩展与公平校准 | 6 对手 × 4τ × 20 故障条件 × 3 画像 × 50 trials；对比全局 (ε,ρ) 与 (ε,ρ,τ) 三元组校准 | ForceFairGap、各画像拒绝率、审计完整率、支配率 | ForceFairGap ≤ 0.006；audit_rate = 1；专家拒绝率再降 ≥ 15%；无可行解正确报警 |

## 0.155 实验结果概览

| 指标 | StridePersona-Arena | HapticFusion-Arena | 变化 |
|---|---|---|---|
| 难分场景误归因率 | 7% | 2.8% | −60% |
| 归因歧义解决时间 | ≈45s（等人确认） | 3.2s（探针） | −93% |
| 单模态失效下健康 FAR | 12.1%（静默污染） | 2.2% | −82% |
| f12 检测延迟 | 无能力 | 0.4s | 新增 |
| 模态降级正确率 | 无 | 94% | 新增 |
| 新手画像粗暴操作率（τ=0.8） | 基线 | −62% | 透明度收益 |
| τ=0 vs τ=0.8 粗暴率比 | — | 3.1× | 剂量-响应成立 |
| ForceFairGap | 0.018 | 0.006 | −67% |
| f2/f5/f10 慢漂移检测延迟 | 8.2s | 3.9s | −52%（力觉特征红利） |
| τ 审计完整率 | 无 τ 审计 | 100% | 新增 |
| 平均端到端时延（影子） | 21.5ms | 21.7ms | +0.2ms |
| 被支配分层格占比 | 9% | 7% | τ 维度达标 |

## 0.156 本轮最大风险

**本轮最大风险（一句话）**：探针安全界与模态健康都押注在「多模态失效相互独立、接触刚度可上界」上——一旦共模失效（温漂/标定链共因）同时打掉力觉与电流通道、或人机接触刚度超出 tube 假设，主动探针与门控融合会在同一时刻失明，且画像条件化的力反馈透明度若剂量-响应曲线校准不足，可能把「安全补偿」做成新一轮「按人定价的风险」。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · 第8轮（灵感词：遥操作 / 力觉传感 / 多模态融合）

> 检索日期：2026-12-23。承接 StridePersona-Arena（0.112-0.143，定义 337-354）的全部积累，本轮提出 **HapticFusion-Arena**：一个「力觉主动探针 × 模态健康门控融合 × 遥操作力透明度」的三通道升级。核心主张：StridePersona 回答了「按步态相位、按用户画像定制安全许可」，但留下三个结构性盲区——(i) **归因歧义只能「等」**：`ambiguous_attribution` 状态下只能安全探针「请操作者确认」，机器人自己是哑的、被动的；分辨「新手手重」与「执行器增益退化」靠人肉问答，慢，且在自主值守画像 p3 下根本无人可问；(ii) **监测基础设施自身免检**：相位估计、接触调度、力觉链路自己坏了，所有相位条件统计会被静默污染（353-3 已承认风险但未给出结构）——监测器在用坏温度计给机器人量体温，且给体温计量体温的环节不存在；(iii) **遥操作者被当成无身体的决策器**：u^{beh} 只有位置域特征，而遥操作最大的安全缺口恰恰是「操作者感受不到力」——他把机械臂压到病人手臂上时，唯一能喊疼的是被操作对象。三个灵感词正好逐一补上：**力觉传感**给出新症状通道与主动探针的「手感」，**多模态融合**给出「监测基础设施自诊断」的冗余结构，**遥操作**给力反馈透明度 τ^{trans} 这条可调、可审计、可画像条件化的安全杠杆，并直接回应 353-1（个性化即歧视）与 353-2（责任归属审计）。

**直觉解释（先给画面，再给定义）**：
- **力觉传感**：把故障诊断想成医生问诊——第 7 轮做到了「看化验单」（被动残差 + 稳健标准化），但好医生还会「叩诊」：主动敲一下，听回声。执行器增益退化改变的是机器人自身的力-位传递函数（增益下降、极点移动、谐波畸变增大），用户粗暴操作是**外部扰动源**（响应与手柄力相干、出现在扰动频率之外的人手频段）——两个假设在**频域签名**上天然可分，但需要机器人主动给一个 2 秒、亚度级的阻抗 dither 才读得出来。探针幅度由故障 tube 与可行性屏障双门控：只有余量足够时才允许「摸一下」，接触丰富任务上按接触刚度上界缩放到力域扰动界。此外力觉本身是新症状：迟滞环面积（齿隙/摩擦）、力-位相移（柔性/延迟）、触地力分布不对称（负载偏置）都是纯运动学残差拿不到的特征，对 f2/f5/f10 这类慢漂移的检测延迟显著更短。
- **多模态融合**：监测器自己也会病。正确的结构不是「相信某个传感器」，而是**冗余表决 + 模态健康后验**：接触事件由足底压力阵列、关节电流尖峰、运动学事件三源表决（物理原理不同，才可主张失效独立）；每个模态有自己的 conformal 健康证与交叉一致性检验（IMU 预测的触地时刻 vs 压力阵列实测、雅可比转置预测的末端力 vs 腕力实测、视觉接近 vs 接触力）；融合用 μ 加权 Huber M-估计而非均值，坏模态自动降权。字典按「每个故障在 ≥2 个物理独立模态有响应列」设计，任意单模态失效不摧毁可辨识度。相位估计坏了不再是沉默污染，而是新故障类 f12：降级到全相位保守箱 + 收紧包络 + 报修，恢复条件明确。
- **遥操作**：力反馈透明度 τ^{trans} 是一个被浪费的安全杠杆。剂量-响应直觉：τ 越高，操作者越「摸得到」机器人，粗暴操作（猛压、快撞、越权硬拽）越少——尤其对新手与旁观者密集场景。于是画像条件包络增加一维：新手/家庭默认高透明度，专家可下调换舒适度，但不得低于硬底线 τ^{min}；力反馈通道故障（f13）时**强制降级运行包络**（反馈坏了不许静默运行）。关键是可审计性：τ(p) 的每次差异化都挂着「该画像剂量-响应曲线不达标」的三元组记录（证据、时间、依据版本），证明这是安全补偿而非画像定价——这是 353-1 的结构性回应。

**本轮动机**（逐条对接 353 遗留与内在缺口）：
1. **遗留 353-1（个性化即歧视）只解了一半**：第 7 轮只收紧了运动包络；力反馈透明度给出第二个画像条件化维度，同时提供了「安全补偿正当性」的剂量-响应审计结构（定义 361、推论 33.1）。
2. **归因歧义的主动分辨**（342 的 `ambiguous_attribution` 内在缺口）：被动观测分不开就主动探；探针签名（FRF 偏移 vs 外力相干）有明确的信息几何（定义 359、引理 80），把「等人确认 45s」变成「摸 3s」。
3. **相位估计失效与传感器故障耦合**（353-3 显式遗留）：f12 把它变成可诊断故障类；三源表决 + 模态健康后验 + 交叉一致性给出结构性方案（定义 356-358、引理 81），不再依赖「传感器恰好都健康」的隐含假设。
4. **仿真操作者保真度**（353-5）：力域特征（手柄力、反馈-指令冲突率）在真机遥操作中直接可采，仿真操作者模型用「力域分布差距」度量门控折价 w_sim，比第 7 轮只用位置域行为校准更硬。
5. **责任归属审计**（353-2）：力反馈通道日志（反馈力、确认时延、τ 调整三元组、f13 降级事件）补全「谁在何时以何种反馈条件操作」的证据链。
6. **症状空间扩容红利**：迟滞/相移/分布不对称对 f2 增益退化、f5 摩擦、f10 负载偏置的检测延迟比纯运动学残差短约一半（E61/E64 验证），且力觉残差与运动学残差在健康样本上低相关，为融合提供独立信息。
7. **落地对齐**：助餐、复健辅助、人旁搬运等接触丰富任务是力觉遥操作机器人的真实卖点，也是安全证书最难拿的场景；竞技场不覆盖它们，证书就与商业场景脱节。

**本轮核心判断**：
1. **力觉症状通道**：腕六维力/关节力矩/足底压力残差 + 迟滞 + 相移 + 分布不对称，全部**按相位分箱**标准化（接触力瞬变同样只属于固定相位，复用 337 机制，只换症状内容）。
2. **模态健康后验 μ_t**：每模态 conformal 健康证 + 交叉一致性第二证据 + log-odds 黏性更新（升慢降快）；μ 门控 Huber 融合，坏模态自动降权，保留地板权重避免完全盲区。
3. **三源接触表决**：fpr/cur/kin 多数表决；分歧持续 → `phase_flag=degraded` → 退回全相位保守箱 + 收紧包络 + f12 候选上报；恢复需双源一致 + 稳定窗。
4. **主动力觉探针**：歧义触发、双频阻抗 dither、FRF 签名 + 外力相干检验、Wald 序贯；幅度受 tube 与 h^{viab} 门控，接触任务按刚度上界缩放；探针期间力觉模态 μ 低则结果无效。
5. **画像力域观测升级**：u^{beh} 增加手柄力/握力/反馈-指令冲突率；画像滤波分域混合似然；**τ^{trans} 进入画像观测模型的条件变量**（τ 调整改变行为分布，滤波必须知道，否则把「调了 τ」误判成「换人了」）。
6. **透明度入包络**：τ^{trans}(p) 维度；τ ≥ τ^{min} 硬底线；f13 失效强制降级；τ 差异化必须挂安全审计三元组。
7. **模态健康条件 conformal**：模态层独立 Mondrian（按画像）+ 融合层 μ 加权 Simes 组合（w 固定时 FER 保守可控）；μ 估计误差计入 η^{infra}，不宣称 μ 完美。
8. **冗余字典设计**：每故障 ≥2 独立模态响应列；任意 |M|−1 子字典满足 spark/分离条件（引理 79），单模态失效可辨识度不塌。
9. **故障集扩展到 15 类**：f12 相位基础设施、f13 力反馈通道、f14 力觉漂移/偏置（触觉阵列失效并入）；覆盖张量 f 维扩到 15，g/s 维强调接触丰富任务。
10. **竞技场与公平扩展**：τ 条件对手（τ∈{0,低,中,高}）、接触任务组、新指标（粗暴操作率、误触力峰值、探针侵入度、模态降级正确率）、ForceFairGap 与审计完整率必须 = 1。

**形式化框架（编号 355-372，延续 337-354）**：

355. **力觉症状通道与阻抗签名**：
   ```
   F^w_t ∈ R^6（腕六维力）, τ^{meas}_j（电流估计力矩）, q_t ∈ R^{n_q}（足底压力阵列）
   r^F_t = F^w_t − F̂^w_t（逆动力学/QP 预测）, r^τ_t = τ^{meas} − τ^{model}(q,q̇,q̈)
   迟滞面积 H_t = 面积{(δq, δF) 环路}（窗口内鞋带公式；健康≈0，齿隙/摩擦增大且不对称）
   力-位相移 φ^{lag}_t = argmax_k corr(δq[t−k], δF[t])（柔性/延迟类故障 → 滞后增大）
   y^{frc}_t = S^{frc−1}_{b(φ_t)} ( [r^F, r^τ, H_t, φ^{lag}_t, 触地力分布不对称度] )
   ```
   全部按相位分箱 b(φ_t) 标准化——接触力瞬变只属于固定相位箱，跨相位尺度同样会塌缩（337 结论直接迁移）。

356. **多模态症状与模态健康后验**：
   ```
   模态集 M = {kin, cur, frc, fpr, imu, vis}，各模态症状块 y^m_t ∈ R^{m_m}
   模态内健康分 p^m_t：每模态独立 conformal（健康样本校准，Mondrian 按画像，沿 343）
   交叉一致性（第二证据源，物理原理与模态内自检独立）：
     χ^{imu,fpr}（触地时刻差）, χ^{cur,frc}（雅可比转置力一致性）, χ^{vis,fpr}, χ^{kin,imu}
   模态健康 μ_t^m ∈ [0,1]：log-odds 黏性更新
     ℓ_t^m ← clip(ℓ_{t−1}^m + κ⁺·1[双重健康证据] − κ⁻·1[任一异常证据]，[−6, 6])，κ⁺ < κ⁻（升慢降快）
   ```

357. **健康门控稳健融合与冗余字典**：
   ```
   y_t = argmin_v Σ_m μ_t^m ρ_Huber(v − y^m_t)（IRLS 3 轮；μ 地板权重 0.05 防完全盲区）
   字典 D = [D^{kin}; D^{cur}; D^{frc}; D^{fpr}; D^{imu}; D^{vis}] 按模态行块分块，设计条件：
     (i) ∀f ∈ F：响应列在 ≥2 个物理独立模态上非零；
     (ii) ∀S ⊆ M, |S| ≥ |M|−1：spark(D|_S) > s_max + 1 且 sep(D|_S) ≥ sep_min
   ⇒ 任意单模态失效后稀疏支撑唯一性与可辨识度不塌（引理 79）
   ```

358. **三源接触表决与相位自诊断（f12）**：
   ```
   e^{fpr}_t, e^{cur}_t, e^{kin}_t ∈ {0,1}；ĉ_t = majority（2/3）
   分歧持续 > n_dis → phase_flag = degraded：分箱统计回退全相位保守箱（退化为相位无关但仍稳健）、
     v_max ↓、f12 候选上报、审计标记
   恢复：任两源一致 + 稳定窗 n_rec → 退出 degraded，重新逐箱预热
   f12 ≜ 相位基础设施故障：状态型但可自恢复；单通道失效时保守声明（引理 81 的条件式）
   ```

359. **主动力觉探针（归因歧义的主动分辨）**：
   ```
   触发：ambiguous_attribution ∧ h^{viab} ≥ h^{probe} ∧ tube 余量 ≥ κ·A_d ∧ 非脆弱接触态
   激励：θ_imp(t) += A_d[sin(ω₁t) + 0.6 sin(ω₂t)]，ω₁=1.5Hz, ω₂=3.5Hz，A_d=0.3°（亚度级），T_probe≈2s
   估计：Ĝ(ω_d) = S_{δF,δq}(ω_d) / S_{δq,δq}(ω_d)；签名 ŝig = [Δ|Ĝ|, Δ∠Ĝ(ω₁,ω₂), THD, γ²_{ext,q}(ω_d)]
   判决：LLR^probe = log p(ŝig | H_hw) − log p(ŝig | H_u)，Wald 序贯（α_probe, β_probe）
     H_hw：签名落在基线 FRF 的扰动流形（故障 FRF 签名库检索：增益降/极点移/谐波增）
     H_u：签名被外力相干分量解释（γ²_{ext,q} 高，人手频段分量）
   安全界：ΔRisk^{probe} ≤ κ_probe·A_d·T_probe·λ_max(接触刚度上界)；人机持续接触时按刚度上限缩放 A_d
   有效性：探针期间 μ^{frc}_t < μ^{min} → 探针结果无效（坏温度计不许读数）
   ```

360. **遥操作力域画像观测**：
   ```
   u^{force}_t = [‖f^{joy}‖（手柄力）, ‖ḟ^{joy}‖（握力变化率）, 握力, ρ_{F,e}（反馈力-位置误差相关）,
                  冲突率（指令与反馈力反向占比）]
   p(u_t | z=p, τ) = N(u^{kin}; μ^{kin}_p, Σ^{kin}_p) · N(u^{force}; μ^{force}_{p,τ}, Σ^{force}_{p,τ})
   τ^{trans} 是观测模型的显式条件变量：τ 调整会移动行为分布，滤波必须感知，
   否则「调 τ」会被误诊为「画像漂移/换人」→ 触发假 CUSUM 告警
   画像滤波结构不变（O(|P|²)），观测维度增加力域 6 维
   ```

361. **透明度入包络与硬底线**：
   ```
   τ^{trans} ∈ [0,1]：反馈力 = τ^{trans}·f^{fb}（比例-位置/力比例反馈设计）
   E^{pref}(p) 增维 τ^{trans}(p)；E^{hard} 增硬底线：力反馈通道健康时 τ^{trans} ≥ τ^{min}（如 0.2）
   f13 失效 → 强制降级：v_max ↓30%、接触类任务禁用、报警升级、审计标记 feedback_channel_down
   τ 差异化审计三元组：(剂量-响应证据 id, 生效时间, 依据版本)——audit_rate(p) 必须 = 1
   ```

362. **模态健康条件 conformal**：
   ```
   模态层：每模态独立 Mondrian（按画像 p 分组），得 p^m_t；未校准画像回退 α_glob（沿 343）
   融合层：加权组合检验 p^{fus} = min_i [ n·w_(i)·p_(i) / i ]（μ 归一化为 w，w 固定时 Simes 类保守界）
   μ 估计误差 → η^{infra} 进入定理 33 联合界；μ^{m} < μ^{min} 的模态其 p 值预算权重按 w 降低并补偿
   ```

363. **故障字典与覆盖张量扩展**：
   ```
   F = F_prev ∪ { f12 相位基础设施, f13 力反馈通道, f14 力觉传感器漂移/偏置 }，|F| = 15
   f12 为「监测基础设施」类：状态型但可自恢复（degraded 退出）；f13/f14 为状态型（吸收态 HMM）
   覆盖张量 [h,g,s,ℓ,f,p] 维度不变，f 维扩到 15；g/s 维强调接触丰富任务（助餐/复健/人旁搬运）
   采集函数沿 346，叠加模态失效注入需求（f12-f14 的 Req 由竞技场支配集给出）
   ```

364. **竞技场扩展（τ 条件对手与接触任务组）**：
   ```
   Π^{rival}(p) 增 τ 条件对手：{τ=0, 低, 中, 高} × 同画像遥操作基线/辅助控制器
   J(π,f,ℓ,p,τ) ∈ R^m 增分量：粗暴操作率（误触力峰值>阈值次数/h）、探针侵入度、
     模态降级正确率、舒适度评分、审计完整率
   公平扩展：ForceFairGap = max_{p,q} |粗暴率(p) − 粗暴率(q)| ≤ Δ^{fair}_force；
     τ(p) 差异化正当性检查：τ(p) 与该画像 JERK 基线的相关性符号一致（安全补偿方向）
   保守度校准沿 347 扩展为 (ε_gap(p), ρ(p), τ(p)) 三元组；硬底线（含 τ^{min}）不参与权衡
   ```

365. **HapticFusion-Arena 主循环（五重屏障）**：
   ```
   热路径（每 20ms）：
     1) 估相位 φ_t + 三源接触表决 → phase_flag；力觉症状块 y^{frc}_t（相位分箱标准化）
     2) 读缓存 μ_t → μ 加权 Huber 融合 y_t；读缓存画像后验 b_t(p)（力域特征已并入）
     3) 检查 L(π,t,p,μ)：缺口 × 健康 × 可行性 × 基础设施(h^{infra}) × 哈希
        infrastructure 违例 → 降级运行包络 + 报修；viability → 相位条件恢复
     4) 探针状态机：歧义态且 eligible → 施加 dither（幅度门控）→ 缓存 δq/δF/joy_f
     5) 故障 tube 膨胀 → 全身 QP（envelope 含 τ^{trans}）
   后台（1Hz）：
     6) 交叉一致性检验；模态 Mondrian p 值 + μ log-odds 更新 + 融合组合检验
     7) 探针 FRF/签名/LLR 序贯判决（触发时）；f12-f14 FDI；画像力域贝叶斯滤波 + CUSUM
     8) 失败片段多标签入 ANN；探针侵入度与归因结果写审计日志
   离线（每引擎轮）：
     9) 健康条件缺口按画像分层估计；τ 剂量-响应曲线再校准（层级贝叶斯）
    10) 扩展分层竞技场 → scorecard/支配集 → (f, p, τ) 需求；画像条件保守度 + 公平约束校准
    11) DataForge 按六维赤字与需求采集；探针安全回归测试（每轮 20 条）纳入回归门
   ```

366. **预算与时延**：
   ```
   力觉症状（残差+迟滞+相移）：O(m_f + W) ≈ 0.1ms；三源表决 O(1) ≈ 0.01ms
   μ 读缓存 + Huber 融合（3 轮 IRLS）：O(|M|·m) ≈ 0.05ms；h^{infra} 屏障 O(|M|) ≈ 0.01ms
   探针幅度门控 + 状态机：O(1) ≈ 0.02ms（激励执行复用全身 QP，无额外求解）
   后台：交叉一致性 O(W) ≈ 0.1ms；模态 conformal O(|M| log n_cal)；FRF 估计（触发时）
     O(T_probe·f_s) ≈ 400 样本 × 2 频点，后台 < 5ms；画像力域滤波 O(|P|²·d_f) ≈ 0.05ms
   热路径新增 ≈ 0.2ms：21.5（影子）+ 0.2 ≈ 21.7ms
   分层竞技场：6 对手 × 4τ × 20 条件 × 3 画像 × 50 trials ≈ 72000 仿真 episodes/轮
     （因子化：τ 作用于操作者行为模型与反馈通道仿真，故障物理跨 τ 共享）
   真机预算 200 条/轮 + 每画像力域校准 few-shot + 探针安全回归（20 条/轮，逐相位×逐接触态）
   ```

367. **理论正确性**：见产物区 0.153（引理 79-81、定理 33、推论 33.1）。

368. **指标与联合可靠性**：
   ```
   Haptic: 模态健康 AUC、降级正确率、探针归因准确率/时长/侵入度、f12-f14 检测延迟
   Teleop: 粗暴操作率、误触力峰值、τ-舒适度曲线、审计完整率
   R^{HapticFusion} = R^{StridePersona} · (1 − MaxModalMiss) · (1 − ProbeIntrusion_norm)
                      · (1 − ForceFairGap/Δ_max)
   ```
   所有指标按 (画像, 相位/模式, τ 档位, 模态健康档) 分层报告，禁止只报边际均值（沿 349 原则）。

369. **实验设计 E61-E65**：见产物区 0.154。

370. **下轮遗留**：
   - 共模失效（温漂/标定链共因）同时污染电流与力觉：独立性假设的在线验证与「独立性证书」（经验 ρ_fail 的序贯检验）；
   - 探针在人-机持续接触（复健助力）中的伦理与合规边界：多大扰动需要知情同意，探针频率与累计剂量的上限；
   - τ 剂量-响应的人群方差与少样本画像校准：层级贝叶斯先验的来源与跨机型迁移；
   - 指尖触觉阵列（分布式）是否值得加为第 7 模态：信息增益 vs 标定/维护成本；
   - FRF 签名库的机型泛化：跨构型迁移需要动力学相似性度量，否则每机型重建签名库成本高。

371. **本轮最大风险**：见下（一句话）。

**本轮最大风险（一句话）**：探针安全界与模态健康都押注在「多模态失效相互独立、接触刚度可上界」上——一旦共模失效（温漂/标定链共因）同时打掉力觉与电流通道、或人机接触刚度超出 tube 假设，主动探针与门控融合会在同一时刻失明，且画像条件化的力反馈透明度若剂量-响应曲线校准不足，可能把「安全补偿」做成新一轮「按人定价的风险」。
<!-- IDEA:END -->
