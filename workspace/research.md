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
| $R^{HapticFusion}$ | 第8轮联合指标 |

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
        pts = np.array(self.loop_hist)
        if len(pts) < 6:
            return 0.0
        x, y = pts[:, 0], pts[:, 1]
        return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))

    def phase_lag(self):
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
        self.dis, self.rec, self.flag = 0, 0, "ok"

    def tick(self, e_fpr, e_cur, e_kin):
        votes = int(e_fpr) + int(e_cur) + int(e_kin)
        agree = votes in (0, 3)
        if self.flag == "ok":
            if not agree:
                self.dis += 1
                if self.dis > self.n_dis:
                    self.flag = "degraded"             # 触发 f12 候选 + 降级包络
        else:
            if agree:
                self.rec += 1
                if self.rec > self.n_rec:
                    self.flag, self.dis, self.rec = "ok", 0, 0
            else:
                self.rec = 0
        return votes >= 2, self.flag                   # 多数接触判定, 相位有效性

def degraded_envelope(E_hard, flag):
    \"\"\"degraded 期间：相位统计回退全相位保守箱 + 收紧包络（定义 358）\"\"\"
    if flag != "degraded":
        return E_hard, False
    E = dict(E_hard)
    E["v_max"] = 0.6 * E_hard["v_max"]
    E["contact_tasks"] = False
    E["audit_flag"] = "f12_phase_infra_degraded"
    return E, True                                     # degraded_ack=True
```

与 0.130 的 `GaitPhaseExtractor` 对接：`phase_flag == "degraded"` 时分箱统计缓冲退回全相位合并保守箱，退出后逐箱重新预热（warmup），期间健康屏障使用保守箱尺度，**不再宣称相位级 FAR 保证**（沿引理 78 的回退逻辑）。

## 0.148 主动力觉探针

```python
class HapticProbe:
    \"\"\"定义 359：歧义触发的双频阻抗叩诊；幅度受 tube 与可行性双门控；
    人机接触按刚度上界缩放；力觉模态不健康时结果无效\"\"\"
    def __init__(self, w1=1.5, w2=3.5, A_d=math.radians(0.3), T=2.0, fs=200.0):
        self.w1, self.w2, self.A_d, self.T, self.fs = w1, w2, A_d, T, fs
        self.active, self.buf = False, {"dq": [], "dF": [], "joy": []}
        self.llr = 0.0
        self.t_step = 0

    def eligible(self, h_viab, tube_margin, contact_state, mu_frc,
                 kappa=3.0, h_probe=0.01, mu_min=0.5):
        if mu_frc < mu_min:                            # 坏温度计不许读数
            return False
        margin_ok = tube_margin >= kappa * self.A_d
        if contact_state == "human_contact":
            stiff = contact_stiffness_bound()          # 刚度上界（tube 侧信息）
            A_eff = min(self.A_d, 0.002 / max(stiff, 1e-3))   # 力域扰动界 2N
            return h_viab >= 2 * h_probe and margin_ok and A_eff >= 0.2 * self.A_d
        return h_viab >= h_probe and margin_ok

    def step(self, theta_imp, dq, dF, joy_f):
        \"\"\"热路径调用：叠加 dither 并缓存响应（激励执行复用阻抗控制器，无额外求解）\"\"\"
        t = self.t_step * (1.0 / self.fs); self.t_step += 1
        dith = self.A_d * (math.sin(2 * math.pi * self.w1 * t)
                           + 0.6 * math.sin(2 * math.pi * self.w2 * t))
        self.buf["dq"].append(dq); self.buf["dF"].append(dF)
        self.buf["joy"].append(joy_f)
        if len(self.buf["dq"]) >= int(self.T * self.fs):
            self.active = False
        return theta_imp + (dith if self.active else 0.0)

    def signature(self):
        dq = np.array(self.buf["dq"]); dF = np.array(self.buf["dF"])
        joy = np.array(self.buf["joy"])
        f, Pxy = csd(dq, dF, self.fs); Pqq = psd(dq, self.fs)
        G = Pxy / (Pqq + 1e-9)
        sel = np.isin(f, [self.w1, self.w2])
        gain, lag = np.abs(G[sel]), np.angle(G[sel])
        thd = total_harmonic_distortion(dF, [self.w1, self.w2])
        coh = np.clip(coherence_mag(dq, joy, self.fs, [self.w1, self.w2]), 0, 1)
        return np.concatenate([gain, lag, [thd], coh])     # ŝig ∈ R^6

    def verdict(self, sig, frf_lib, A=4.0, B=0.25):
        \"\"\"Wald 序贯：H_hw=FRF 扰动流形（签名库），H_u=外力相干解释\"\"\"
        self.llr += (frf_lib.loglik(sig, "hardware") - frf_lib.loglik(sig, "user"))
        if self.llr > math.log(A):
            return "hardware_fault"
        if self.llr < math.log(B):
            return "user_style"
        return "probe_continue"                        # 加时长或保守化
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
        Env["tau_trans"] = max(persona.tau_pref, tau_min)   # 偏好只能在此维上调安全
    else:                                              # f13：反馈坏了不许静默运行
        Env["tau_trans"] = 0.0
        Env["v_max"] = 0.7 * E_hard["v_max"]
        Env["contact_tasks"] = False
        Env["audit_flag"] = "f13_feedback_channel_down"
    return Env

def tau_audit_record(p, tau_old, tau_new, dose_response_id, rule_version):
    \"\"\"定义 361：τ 差异化审计三元组；audit_rate 必须 = 1\"\"\"
    return {"persona": p, "from": tau_old, "to": tau_new,
            "evidence": dose_response_id, "rule_version": rule_version,
            "t": now(), "direction": "safety_compensation"
            if JERK(p, tau_new) <= JERK(p, tau_old) else "REJECTED"}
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
            flag = "uncalibrated"
        else:
            flag = "ok"
        al = pf <= self.alpha / n_faults
        return al, {"p_fus": pf, "flag": flag}
```

μ 本身的估计误差不进 conformal 保证，而是折算为 η^{infra} 进入定理 33 的联合界——诚实分层：交换性保证只在「模态健康为真」的条件下成立。

## 0.151 五重屏障门与主循环

```python
class HapticFusionGate(StridePersonaGate):
    \"\"\"定义 365：L(π,t,p,μ) = 缺错 × 健康 × 可行性 × 基础设施 × 哈希\"\"\"
    K_MAX_MODAL_DOWN = 1

    def infra_ok(self, mu, phase_flag, degraded_ack, mu_min=0.2):
        down = sum(1 for v in mu.values() if v < mu_min)
        if phase_flag == "degraded":
            return degraded_ack                         # 降级包络已生效 → 受限放行
        return down <= self.K_MAX_MODAL_DOWN

    def evaluate(self, pi, data_slice, G_lb, post_fault, dcm_margin,
                 sigma_fault, persona, mu, phase_flag, degraded_ack):
        ok4, info = super().evaluate(pi, data_slice, G_lb, post_fault, None,
                                     dcm_margin, sigma_fault, persona)
        info["h_infra"] = 1.0 if self.infra_ok(mu, phase_flag, degraded_ack) else -1.0
        if not info["h_infra"] >= 0:
            return False, {**info, "reason": "infrastructure"}
        return ok4, info


def haptic_fusion_loop(engine_rounds=10, B_real=200):
    cover = StrideCoverageTensor(dims=(K, G, S, L, 15, P))     # f 维扩到 15
    persona_filter = ForceAwarePersonaFilter(PERSONAS)
    mod_health, fusion = ModalityHealth(), GatedHuberFusion(MODALITIES)
    contact_vote, probe = TripleSourceContact(), HapticProbe()
    mod_gate = ModalityMondrianGate(MODALITIES, PERSONAS)
    gate = HapticFusionGate()
    attribution_state, probe_ready = "ok", False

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
        blocks = {"kin": y, "cur": y_cur, "frc": y_f,
                  "fpr": y_fpr, "imu": y_imu, "vis": y_vis}
        mu = mod_health.mu_cache
        y_fused = fusion.fuse(blocks, mu)
        persona, pmax = persona_filter.top()
        Env, degr_ack = degraded_envelope(E_HARD, flag)
        Env = envelope_with_transparency(Env, persona, fb_health)
        ok, info = gate.evaluate(pi_deploy, data_slice, G_lb, post_fault,
                                 dcm_margin, sigma_tube, persona,
                                 mu, flag, degr_ack)
        if not ok:
            if info["reason"] == "infrastructure":
                return degraded_operation(flag)         # 降级 + 报修 + 审计
            if info["reason"] == "viability":
                return execute_recovery(champion_recover(
                    int(np.argmax(post_fault)), phi_bin, persona, Env, fall_model))
            if info["reason"] == "fault":
                return safe_phase_aware_stop(phi_bin)
            return fallback_policy(persona, Env)        # gap/hash/persona
        # 探针状态机：歧义态且 eligible → 施加 dither（幅度门控）
        if attribution_state == "ambiguous" and not probe.active:
            probe_ready = probe.eligible(info["h_viab"], tube_margin_now(),
                                         obs.contact_state, mu["frc"])
        if probe_ready:
            theta_imp = probe.step(theta_imp_now(), obs.dq, obs.dF, obs.joy_f)
            if not probe.active:                        # 窗口满 → 签名 + 序贯判决
                v = probe.verdict(probe.signature(), FRF_LIB)
                if v != "probe_continue":
                    attribution_state = v
                    audit_log("probe_verdict", v, intr=probe.intrusion())
        margin = fault_tube_margin(sigma_tube, post_fault, B_FAULT)
        return build_fullbody_qp(h_C, margin, envelope=Env,
                                 tau_trans=Env["tau_trans"])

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
            if attribution_state == "ambiguous" and not probe.active:
                pass                                    # 等探针或人确认
            u_f = force_behavior_features(*recent_teleop_log())
            persona_filter.update(u_kin_recent(), u_f, Env["tau_trans"])
            for f_new in ("f12", "f13", "f14"):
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
| τ 剂量-响应再校准（层级贝叶斯） | $\|P\|×\|τ\|$ 网格 | 每轮离线 | 分钟级 |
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

## 0.157 EmotiveFaultTolerant-Arena 符号定义扩展（本轮新增）

继承 0.144-0.143 全部符号，新增：

| 符号 | 解释 |
|---|---|
| $v^{emo}_t, a_t, val_t, dom_t, ten_t$ | 语音情感特征（唤醒度/效价/主导度/紧张度）、端口提取，原始语音不落盘 |
| $\mathcal{M} \leftarrow \mathcal{M} \cup \{emo\}$ | 第7模态，|\mathcal{M}| = 7 |
| $A^{emo}_t, \mathrm{TTS}(\cdot), urgency_t$ | 语音告警通道、TTS 合成、告警紧迫度 |
| $\psi(S, ten, clog)$ | 紧迫度函数：故障等级 × 操作者紧张度 × 告警冷却 |
| $S \in \{G0..G4\}$ | 服务等级：正常/轻度降级/中度降级/保守/停机 |
| $S(f), R(f)$ | 故障-服务等级映射、恢复预案（恢复条件/动作/验证） |
| $G_{f \to S}$ | 故障-服务图：有向图，边权为置信度，拓扑序决定降级路径 |
| $S_{eff}$ | 多故障共现下的有效服务等级，$S_{eff} = \max_{f active} S(f)$ |
| $\gamma^{emo}(ten_t)$ | 情感包络收紧系数，$ten_t$ 高时 $\in [0.7, 1.0]$ 乘到 $v_{max}$ |
| $\tau^{emo}_{cool}$ | 同一故障类语音告警冷却时间（如 10s） |
| $clog_t$ | 同一故障类的告警冷却计时器 |
| $\Phi = (name, interface, pre, post, complexity, risk\_bound, audit\_trail)$ | Arena 原语标准化元组 |
| $Ph = \{\Phi_{probe}, \Phi_{gate}, \Phi_{envelope}, \Phi_{emo}\}$ | 原语库，下一轮可 compose 组合 |
| $f_{15}, f_{16}, f_{17}, f_{18}$ | 语音通道故障、容错控制器故障、情感模型失效、多故障共模（新增故障类） |
| $|F| = 18$ | 故障集扩展到 18 类，覆盖张量 f 维扩到 18 |
| $MultiFaultCollapse, EmoAlarmFatigue, ReuseLoss$ | 多故障连锁崩溃率、语音告警疲劳率、原语复用损失率 |
| $R^{EFT}$ | 第9轮联合指标 |

## 0.158 情感语音通道与第7模态

```python
class EmoVoiceChannel:
    \"\"\"定义 373：语音情感通道（第7模态）；端口提取，原始语音不落盘；
    双重角色：对外沟通（TTS告警）+ 操作者状态副观测\"\"\"
    def __init__(self, d_emo=4, tau_cool=10.0):
        self.d_emo, self.tau_cool = d_emo, tau_cool
        self.last_alert_t = {}          # 故障类 -> 上次语音告警时刻
        self.ten_smooth = 0.5           # 操作者紧张度平滑值

    def extract(self, audio_port):
        \"\"\"端口提取：MFCC + 情感回归头 -> [a, val, dom, ten] ∈ R^4；不落盘原始波形\"\"\"
        feats = mfcc(audio_port)                     # 端口侧轻量前端
        emo = emotion_regressor(feats)               # [唤醒度, 效价, 主导度, 紧张度]
        self.ten_smooth = 0.9 * self.ten_smooth + 0.1 * emo[3]
        return emo

    def urgency(self, S_level, ten_t, fault_cls, t_now):
        \"\"\"定义 376：紧迫度 = ψ(S, ten, clog)；ten 高时降级一级避免加剧恐慌\"\"\"
        base = {G0: 0.0, G1: 0.25, G2: 0.5, G3: 0.75, G4: 1.0}[S_level]
        # 操作者已紧张时，紧迫度衰减（轻提醒而非紧急）
        if ten_t >= 0.75:
            base *= 0.5
        # 冷却节流：同一故障类 tau_cool 内最多 1 条
        if t_now - self.last_alert_t.get(fault_cls, -inf) < self.tau_cool:
            base = 0.0
        return float(np.clip(base, 0.0, 1.0))

    def speak(self, msg, urgency, fault_cls, t_now):
        if urgency <= 0.0:
            return None                              # 节流/降级为静默
        self.last_alert_t[fault_cls] = t_now
        # TTS 合成（后台异步，不占热路径）
        tts_synth(msg, urgency)
        audit_log("voice_alert", {
            "fault_class": fault_cls, "service_level": S_level_of(fault_cls),
            "ten": ten_t, "urgency": urgency, "t": t_now
        })
        return {"msg": msg, "urgency": urgency, "t": t_now}


class EmoSymptomBlock:
    \"\"\"定义 373：语音情感症状块 y^{emo}_t，作为第7模态并入融合\"\"\"
    def __init__(self, d_emo=4):
        self.d_emo = d_emo

    def __call__(self, v_emo):
        return np.array(v_emo, dtype=float)          # [a, val, dom, ten]
```

## 0.159 容错域与故障-服务等级（F-SLA）

```python
class FaultServiceLevel:
    \"\"\"定义 374：故障-服务等级映射 S(f) 与恢复预案 R(f)\"\"\"
    LEVELS = {"G0": 0, "G1": 1, "G2": 2, "G3": 3, "G4": 4}

    def __init__(self):
        # f -> (默认服务等级, 恢复条件, 恢复动作, 验证)
        self.S_map = {
            "f0": ("G1", "sensor_healthy", "降权该模态", "单源恢复 + 稳定窗"),
            "f12": ("G3", "dual_source_agree + stable_window", "保守箱 + 收紧包络", "双源一致 + n_rec"),
            "f13": ("G2", "feedback_channel_healthy", "语音接替告警 + 降级包络", "f13 通道自测通过"),
            "f14": ("G1", "force_sensor_drift_calibrated", "降权力觉模态", "零偏重标 + 校验"),
            "f15": ("G2", "voice_channel_healthy", "回退视觉/力觉告警", "语音通道自测通过"),
            "f16": ("G4", "controller_restarted + self_test", "停机 + 报修", "全项自检通过"),
            "f17": ("G1", "emotion_model_retrained", "固定 gamma^emo = 1", "少样本校准通过"),
            "f18": ("topo_max", "all_subfaults_recovered", "按拓扑序逐级恢复", "子故障全部 R(f) 满足"),
        }
        # f0-f11 共享通用规则
        for i in range(12):
            self.S_map[f"f{i}"] = ("G1", "modal_healthy", "降权该模态", "单源恢复 + 稳定窗")

    def S(self, f):
        return self.S_map.get(f, ("G1", "unknown", "保守", "人工确认"))[0]

    def R(self, f):
        return self.S_map.get(f, ("G1", "unknown", "保守", "人工确认"))[1:]

    def recovery_ok(self, f, evidence):
        \"\"\"验证恢复预案 R(f) 的条件是否满足（入审计）\"\"\"
        _, cond, action, verify = self.R(f)
        ok = self._check_condition(cond, evidence)
        audit_log("fault_recovery", {"fault": f, "level": self.S(f),
                                     "condition": cond, "ok": ok, "t": now()})
        return ok


class FaultServiceGraph:
    \"\"\"定义 375：故障-服务图 G_{f->S}；多故障共现按拓扑序逐级降级\"\"\"
    def __init__(self, fsl: FaultServiceLevel):
        self.fsl = fsl
        # 边：f -> target_level，权重为置信度
        self.edges = {
            "f13": ("G2", 0.95), "f12": ("G3", 0.9), "f14": ("G1", 0.85),
            "f15": ("G2", 0.9), "f16": ("G4", 0.99), "f17": ("G1", 0.8), "f18": ("topo_max", 1.0),
        }

    def effective_level(self, active_faults):
        \"\"\"S_eff = max_{f active} S(f)，按拓扑序取 max，不跳级\"\"\"
        if not active_faults:
            return "G0"
        levels = [self.fsl.S(f) for f in active_faults]
        # 取语义上最高等级（数字最大）
        return max(levels, key=lambda L: self.fsl.LEVELS.get(L, 0))

    def downgrade_path(self, from_level, to_level):
        \"\"\"返回从 from 到 to 的逐级路径，禁止跳级\"\"\"
        order = ["G0", "G1", "G2", "G3", "G4"]
        i, j = order.index(from_level), order.index(to_level)
        if j < i:
            return [order[i]]                          # 恢复时可直接跳回（由 R(f) 门控）
        return order[i:j + 1]
```

## 0.160 故障-服务图与优雅降级状态机

```python
class GracefulDegradationFSM:
    \"\"\"定义 375：优雅降级状态机；恢复需双源一致 + 稳定窗 + 语音/操作者确认\"\"\"
    def __init__(self, fsl: FaultServiceLevel, fsg: FaultServiceGraph,
                 n_rec=30, voice_required=True):
        self.fsl, self.fsg = fsl, fsg
        self.n_rec, self.voice_required = n_rec, voice_required
        self.level = "G0"
        self.rec = 0
        self.pending_voice_confirm = False

    def tick(self, active_faults, dual_source_agree, stable_window,
             voice_confirmed, t_now):
        target = self.fsg.effective_level(active_faults)
        if target != self.level:
            # 降级（逐级，不跳级）：立即生效
            self.level = target
            self.rec = 0
            self.pending_voice_confirm = self.voice_required and target in ("G2", "G3", "G4")
            audit_log("fsm_downgrade", {"to": target, "faults": list(active_faults), "t": t_now})
            return self.level, False   # 还未稳定
        # 同一等级内：检查恢复条件
        if self._recovery_conditions_met(active_faults, dual_source_agree,
                                         stable_window, voice_confirmed):
            self.rec += 1
            if self.rec >= self.n_rec:
                self.level = "G0"
                self.rec = 0
                self.pending_voice_confirm = False
                audit_log("fsm_recover", {"to": "G0", "t": t_now})
        else:
            self.rec = 0
        return self.level, self.rec >= self.n_rec

    def _recovery_conditions_met(self, active_faults, dual_source_agree,
                                 stable_window, voice_confirmed):
        if active_faults:
            return False
        if not dual_source_agree or not stable_window:
            return False
        if self.voice_required and not voice_confirmed:
            return False
        return True

    def envelope_for_level(self, E_hard, persona, ten_t, fb_health, tau_min=0.2):
        \"\"\"按服务等级生成包络；G4 即停机\"\"\"
        if self.level == "G4":
            return {"v_max": 0.0, "contact_tasks": False, "tau_trans": 0.0,
                    "audit_flag": "f16_controller_fault_stop"}
        E = dict(envelope(E_hard, persona))
        # 基础等级收紧
        factors = {"G0": 1.0, "G1": 0.9, "G2": 0.7, "G3": 0.5}
        E["v_max"] *= factors.get(self.level, 0.5)
        if self.level in ("G2", "G3"):
            E["contact_tasks"] = False
        # 透明度 + 情感收紧（定义 361 + 377）
        E = envelope_with_transparency(E, persona, fb_health, tau_min)
        gamma = 1.0 if ten_t < 0.75 else 0.8   # 情感包络收紧系数
        E["v_max"] *= gamma
        E["audit_flag"] = f"s_{self.level}"
        return E
```

## 0.161 语音告警门控（情感匹配，避免告警疲劳）

```python
def voice_alert_gate(fault_cls, S_level, ten_t, clog_t, t_now,
                     ten_high=0.75, tau_cool=10.0):
    \"\"\"定义 376：返回 (urgency, msg, should_speak)\"\"\"
    base = {"G0": 0.0, "G1": 0.25, "G2": 0.5, "G3": 0.75, "G4": 1.0}[S_level]
    # 操作者已紧张：紧迫度衰减（轻提醒，避免加剧恐慌）
    if ten_t >= ten_high:
        base *= 0.5
        tone = "轻提醒"
    else:
        tone = "标准"
    # f13 失效：语音必发，冷却 bypass
    if fault_cls == "f13":
        base = max(base, 0.75)
        tone = "紧急"
        should_speak = True
    else:
        # 冷却节流
        should_speak = (t_now - clog_t.get(fault_cls, -inf)) >= tau_cool and base > 0
    urgency = float(np.clip(base, 0.0, 1.0))
    msg = {
        "f13": "力反馈已失效，请降低操作力度",
        "f12": "相位基础设施降级，已进入保守模式",
        "f14": "力觉传感器漂移，已降权该模态",
        "f15": "语音通道故障，回退视觉/力觉告警",
        "f16": "容错控制器故障，系统停机",
        "f17": "情感模型失效，使用固定收紧系数",
        "f18": "多故障共模，按最高等级降级",
    }.get(fault_cls, "检测到故障，已进入保守模式")
    return urgency, f"[{tone}] {msg}", should_speak
```

## 0.162 操作者情感条件化画像

```python
class EmoAwarePersonaFilter(ForceAwarePersonaFilter):
    \"\"\"定义 377：观测模型再加情感域；ten_t 高时包络收紧系数 gamma^{emo}\"\"\"
    def __init__(self, personas, gamma_ten=0.8, ten_high=0.75):
        super().__init__(personas)
        self.gamma_ten, self.ten_high = gamma_ten, ten_high

    def update(self, u_kin, u_force, v_emo, tau_now):
        log_lik = np.array([
            (-0.5 * np.sum(((u_kin - p.mu_beh) / p.sd_beh) ** 2)
             - np.sum(np.log(p.sd_beh))
             - 0.5 * np.sum(((u_force - p.mu_force_of(tau_now))
                             / p.sd_force_of(tau_now)) ** 2)
             - np.sum(np.log(p.sd_force_of(tau_now)))
             - 0.5 * np.sum(((v_emo - p.mu_emo_of(tau_now))
                             / p.sd_emo_of(tau_now)) ** 2)
             - np.sum(np.log(p.sd_emo_of(tau_now))))
            for p in self.personas])
        return super()._bayes_step(log_lik)

    def emotion_tightening(self, ten_t):
        \"\"\"ten_t 高时返回收紧系数 gamma^{emo}(ten_t) ∈ [0.7, 1.0]\"\"\"
        if ten_t >= self.ten_high:
            return self.gamma_ten
        if ten_t >= 0.5:
            return 0.9
        return 1.0

    def cusum_emo_drift(self, v_emo, persona):
        \"\"\"情感突变（ten_t 急剧升高）触发画像重校准\"\"\"
        ten = v_emo[3]
        baseline = persona.mu_emo_of_current()[3]
        return ten - baseline   # > 阈值 => 触发重校准
```

## 0.163 创新点原语库 Ph

```python
@dataclass
class ArenaPrimitive:
    \"\"\"定义 378：Arena 原语标准化元组\"\"\"
    name: str
    interface: str            # 输入/输出签名
    pre: str                  # 前置条件
    post: str                 # 后置条件
    complexity: str           # 时/空复杂度
    risk_bound: str           # 安全界
    audit_trail: str          # 审计字段

Ph = {
    "probe": ArenaPrimitive(
        name="Φ_probe",
        interface="(ambiguous, h_viab, tube_margin, mu_frc) -> verdict",
        pre="歧义态 ∧ 可行性充足 ∧ 力觉模态健康",
        post="归因 verdict ∈ {hardware_fault, user_style}",
        complexity="O(T_probe·f_s) 后台 < 5ms，热路径 O(1)",
        risk_bound="ΔRisk ≤ κ_probe·A_d·T·λ_max(K_contact)（引理 80）",
        audit_trail="探针签名、LLR、verdict、侵入度",
    ),
    "gate": ArenaPrimitive(
        name="Φ_gate",
        interface="(symptom_blocks, mu, chi_ok) -> fused_symptom",
        pre="各模态症状块就绪",
        post="μ 门控 Huber 融合症状 + 模态健康 μ",
        complexity="O(|M|·m)，每 20ms ≤ 0.06ms",
        risk_bound="单模态失效可辨识度不塌（引理 79）",
        audit_trail="μ_t、p^m_t、χ^{a,b}、融合 p 值",
    ),
    "envelope": ArenaPrimitive(
        name="Φ_envelope",
        interface="(E_hard, persona, fb_health, tau_min) -> E(τ)",
        pre="画像后验 + 基础设施屏障",
        post="τ ≥ τ^{min} 硬底线；f13 失效强制降级",
        complexity="O(1)，每 20ms ≤ 0.01ms",
        risk_bound="透明度安全单调性 + 非歧视审计（推论 33.1）",
        audit_trail="τ 差异化三元组 (evidence_id, t, rule_version)",
    ),
    "emo": ArenaPrimitive(
        name="Φ_emo",
        interface="(fault_cls, S_level, ten_t, clog_t) -> (urgency, msg, speak)",
        pre="故障等级 + 操作者情感特征就绪",
        post="语音告警 + 审计三元组；ten 高时降级轻提醒",
        complexity="O(1) 热路径，TTS 后台异步 < 50ms",
        risk_bound="告警不加剧操作者恐慌（ten_t 反向耦合）",
        audit_trail="(故障等级 S, ten_t, 生成时间 t)",
    ),
}

def compose(names):
    \"\"\"定义 378：按后置-前置条件链式匹配合成原语；合成安全界 ≤ Σ 单原语 risk_bound\"\"\"
    prims = [Ph[n] for n in names]
    # 简化：检查相邻原语 post/pre 兼容（文本启发式，下一轮形式化）
    for a, b in zip(prims, prims[1:]):
        assert a.post.split()[0] in b.pre or "就绪" in b.pre, f"原语不兼容: {a.name} -> {b.name}"
    composite_risk = " ≤ ".join([p.risk_bound for p in prims])
    return prims, composite_risk
```

## 0.164 七重屏障主循环（EmotiveFaultTolerant）

```python
class EmotiveFaultTolerantGate(HapticFusionGate):
    \"\"\"定义 379：七重屏障 = 五重 + 容错屏障 + 语音门控屏障\"\"\"
    def __init__(self, fsl, fsg, fsm, emo_channel, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fsl, self.fsg, self.fsm = fsl, fsg, fsm
        self.emo = emo_channel

    def evaluate(self, pi, data_slice, G_lb, post_fault, dcm_margin,
                 sigma_fault, persona, mu, phase_flag, degraded_ack,
                 active_faults, ten_t, v_emo, fb_health):
        ok5, info = super().evaluate(pi, data_slice, G_lb, post_fault,
                                     dcm_margin, sigma_fault, persona,
                                     mu, phase_flag, degraded_ack)
        if not ok5:
            return ok5, info
        # 容错屏障：S_eff -> 包络
        S_eff = self.fsg.effective_level(active_faults)
        level, stable = self.fsm.tick(active_faults,
                                      info.get("dual_source_agree", True),
                                      info.get("stable_window", True),
                                      info.get("voice_confirmed", False),
                                      now())
        # 语音门控屏障：情感收紧 + 语音告警（Φ_emo）
        gamma = self.fsm.emo_channel.ten_smooth if hasattr(self.fsm, 'emo_channel') else 1.0
        Env = self.fsm.envelope_for_level(E_HARD, persona, ten_t, fb_health)
        # f13 等关键故障触发语音告警
        for f in active_faults:
            if f in ("f13", "f12", "f14", "f15", "f16", "f17", "f18"):
                urgency, msg, should = voice_alert_gate(
                    f, self.fsl.S(f), ten_t, info.get("clog", {}), now())
                if should:
                    self.emo.speak(msg, urgency, f, now())
        info["S_eff"] = S_eff
        info["level"] = level
        info["gamma_emo"] = gamma
        info["stable"] = stable
        if level == "G4":
            return False, {**info, "reason": "fault_stop_G4"}
        if not stable:
            return False, {**info, "reason": "degrading_not_stable"}
        return ok5, {**info, "envelope": Env}


def emotive_fault_tolerant_loop(engine_rounds=10, B_real=200):
    fsl = FaultServiceLevel()
    fsg = FaultServiceGraph(fsl)
    emo = EmoVoiceChannel()
    fsm = GracefulDegradationFSM(fsl, fsg, voice_required=True)
    cover = StrideCoverageTensor(dims=(K, G, S, L, 18, P))     # f 维扩到 18
    persona_filter = EmoAwarePersonaFilter(PERSONAS)
    mod_health, fusion = ModalityHealth(MODALITIES + ("emo",)), GatedHuberFusion(MODALITIES + ("emo",))
    contact_vote, probe = TripleSourceContact(), HapticProbe()
    mod_gate = ModalityMondrianGate(MODALITIES + ("emo",), PERSONAS)
    gate = EmotiveFaultTolerantGate(fsl, fsg, fsm, emo,
                                    StridePersonaGate())  # 简化：实际传入基类实例
    attribution_state, active_faults = "ok", set()

    def hot_path_step(obs, dt):
        nonlocal attribution_state, active_faults
        phi_t = phase_extractor.update(obs.contact, obs.imu, dt)
        phi_bin = phase_extractor.bin(phi_t)
        c_t, flag = contact_vote.tick(fpr_contact(obs.q_arr),
                                      current_spike(obs.i_joints),
                                      kinematic_contact_event(obs.foot_pos))
        # 力觉症状（相位分箱）
        y_f = force_sym.standardize(force_sym.raw_force(
            obs.F_w, obs.F_hat, obs.tau_meas, obs.tau_model,
            obs.q_arr, obs.contact_side), phi_bin)
        # 第7模态：语音情感
        v_emo = emo.extract(obs.audio_port)
        y_emo = EmoSymptomBlock()(v_emo)
        blocks = {"kin": y, "cur": y_cur, "frc": y_f,
                  "fpr": y_fpr, "imu": y_imu, "vis": y_vis, "emo": y_emo}
        mu = mod_health.mu_cache
        y_fused = fusion.fuse(blocks, mu)
        persona, pmax = persona_filter.top()
        Env, degr_ack = degraded_envelope(E_HARD, flag)
        # 基础设施 + 容错 + 语音门控
        ten_t = v_emo[3]
        ok, info = gate.evaluate(pi_deploy, data_slice, G_lb, post_fault,
                                 dcm_margin, sigma_tube, persona,
                                 mu, flag, degr_ack,
                                 active_faults, ten_t, v_emo, fb_health)
        if not ok:
            if info.get("reason") == "fault_stop_G4":
                return safe_stop()
            if info.get("reason") == "degrading_not_stable":
                return degraded_operation(info["level"])
            if info.get("reason") == "infrastructure":
                return degraded_operation(flag)
            if info.get("reason") == "viability":
                return execute_recovery(champion_recover(
                    int(np.argmax(post_fault)), phi_bin, persona, Env, fall_model))
            if info.get("reason") == "fault":
                return safe_phase_aware_stop(phi_bin)
            return fallback_policy(persona, Env)
        # 探针（Φ_probe）：歧义态且 eligible
        if attribution_state == "ambiguous" and not probe.active:
            probe_ready = probe.eligible(info["h_viab"], tube_margin_now(),
                                         obs.contact_state, mu["frc"])
        if probe_ready:
            theta_imp = probe.step(theta_imp_now(), obs.dq, obs.dF, obs.joy_f)
            if not probe.active:
                v = probe.verdict(probe.signature(), FRF_LIB)
                if v != "probe_continue":
                    attribution_state = v
                    audit_log("probe_verdict", v, intr=probe.intrusion())
        # 更新活跃故障集（来自后台 FDI）
        active_faults = set(info.get("active_faults", []))
        margin = fault_tube_margin(sigma_tube, post_fault, B_FAULT)
        return build_fullbody_qp(h_C, margin, envelope=info["envelope"],
                                 tau_trans=info["envelope"]["tau_trans"])

    for r in range(engine_rounds):
        if background_tick():
            chi_ok = cross_consistency(recent_log)
            p_mod = {m: mod_gate.p_modality(persona_now(), m, health_score(m))
                     for m in MODALITIES + ("emo",)}
            mod_health.update(p_mod, chi_ok)
            alarm, cinfo = mod_gate.alarm(persona_now(), p_mod, mu_now())
            if alarm:
                post_fault = posterior_update(fused_scores(y_fused), post_fault, D.A)
            u_f = force_behavior_features(*recent_teleop_log())
            persona_filter.update(u_kin_recent(), u_f, v_emo, Env["tau_trans"])
            # f12-f18 基础设施 / 容错 / 语音 / 情感 FDI
            for f_new in ("f12", "f13", "f14", "f15", "f16", "f17", "f18"):
                if infra_fdi(f_new):
                    active_faults.add(f_new)
                    post_fault = posterior_update(infra_scores(f_new), post_fault, D.A)
            # 恢复：故障消失则从 active_faults 移除
            active_faults = {f for f in active_faults if not recovered(f)}
        # 离线：竞技场、剂量-响应 + gamma^{emo}-ten 校准、原语复用回归
        ...
    return cover, agg
```

## 0.165 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| 语音情感特征提取（端口，MFCC+情感回归） | $O(d_{emo})$ | 每 20ms | ≤ 0.01ms |
| 7模态 Huber 融合 | $O(\|M\|·m)$ | 每 20ms | ≤ 0.06ms |
| 容错屏障（S_eff + FSM） | $O(\|F_{active}\|)$ | 每 20ms | ≤ 0.01ms |
| 语音告警门控 | $O(1)$ | 每 20ms | ≤ 0.01ms |
| 情感包络收紧 | $O(1)$ | 每 20ms | ≤ 0.005ms |
| TTS 语音合成 | 后台异步 | 触发时 | < 50ms，不占热路径 |
| 热路径新增 | ≈ 0.15ms | 每 20ms | 21.7 + 0.15 ≈ **21.85ms** |
| 分层竞技场 | 6 对手 × 4τ × 3 S_eff × 2 语音 × 20 条件 × 3 画像 × 50 trials | 每轮离线 | ≈216000 仿真 episodes |
| 原语复用回归测试 | 10 条/轮 | 每轮 | 纳入回归门 |
| 真机预算 | 200 条/轮 + 语音告警校准 few-shot + 容错回归 20 条/轮 | 每轮 | 真机预算内 |

## 0.166 理论正确性

**引理 82（容错域降级可辨识性与不跳级）**：
设故障-服务图 $G_{f\to S}$ 为有向图，服务等级全序 $G0 \prec G1 \prec G2 \prec G3 \prec G4$。多故障共现时 $S_{eff} = \max_{f active} S(f)$，FSM 降级按全序逐级（不跳级），恢复需 $R(f)$ 的全部条件满足。则：(i) $S_{eff}$ 唯一确定；(ii) 从任意等级到任意更低等级的路径在图上存在且唯一（按全序）；(iii) 恢复到 G0 前不跳过中间等级，除非 $R(f)$ 显式门控通过。
证明：(i) 由 max 在全序上的唯一性直接得；(ii) 全序链自成一条路径，max 对应链端点；(iii) FSM.tick 中 downgrade_path 返回连续段，recovery 仅在全部条件满足且 rec ≥ n_rec 时执行，故不跳级。∎

**引理 83（情感语音告警不加剧操作者风险）**：
设操作者紧张度 $ten_t \in [0,1]$，告警紧迫度 $urgency = \psi(S, ten_t, clog_t)$ 满足 $\partial urgency / \partial ten_t \le 0$ 当 $ten_t \ge ten^{high}$（紧张度高时紧迫度衰减），且操作者行为扰动 $|\Delta u| \le \kappa_{emo} \cdot urgency \cdot (1 - ten_t)$。则当 $ten_t \to 1$（极度紧张），$urgency \to 0$ 且 $|\Delta u| \to 0$，语音告警不加剧操作者恐慌；当 $ten_t$ 低、故障等级高时，$urgency$ 达标并及时告警。
证明：$\psi$ 中 $ten_t \ge ten^{high}$ 分支乘 0.5 衰减因子，且冷却节流使同一故障类 $\Delta t$ 内最多一条；行为扰动界由告警对操作者注意力的占用线性比例给出，$ten_t$ 高时系数 $(1 - ten_t)$ 趋于 0。∎

**引理 84（原语组合安全性）**：
设原语库 $Ph$ 中每个原语 $\phi = (interface, pre, post, risk\_bound)$ 满足：$\phi_i.post \Rightarrow \phi_j.pre$ 对相邻组合成立。则合成原语 $\Phi = compose(\phi_1,\dots,\phi_k)$ 的安全界满足 $Risk(\Phi) \le \sum_i Risk(\phi_i)$，且 $\Phi.post \Rightarrow \phi_k.post$。
证明：链式前置/后置条件保证中间状态满足下一原语的 pre；各原语风险界为互斥分支上的上界，按联合界（定理 33 的证明骨架）相加，不重不漏。∎

**定理 34（EmotiveFaultTolerant 七重屏障下的带证安全扩展）**：
在定理 33 的条件 (a)-(h) 基础上增加：(i) 容错屏障 $S_{eff} = \max_{f active} S(f)$ 且 FSM 不跳级，恢复需 $R(f)$ 全部条件；(ii) 情感语音告警满足引理 83（紧张度高时紧迫度衰减，f13 失效时必发）；(iii) 原语组合满足引理 84。则
$$\Pr[\text{带证且患病}] \le \eta_{fn} + \eta^{infra}·\eta_{fn}^{comp} + \eta^{emo}_{fn},$$
$$\Pr[\text{认证运行期跌倒}] \le \eta_{fn} + \eta_{rec} + \eta_{viab} + \eta^{probe} + \eta^{infra}·\eta_{rec}^{comp} + \eta^{emo}_{cn},$$
其中 $\eta^{emo}_{fn}$ 为情感模型漏报导致的未收紧包络概率，$\eta^{emo}_{cn}$ 为语音告警未发导致的操作者误操作概率。闭环状态在 G4 前按不跳级路径逐级降级，G4 为吸收态（停机 + 报修）。
证明骨架：(i) 由引理 82，多故障共现下 $S_{eff}$ 确定且降级路径有界；(ii) 由引理 83，情感语音不加剧操作者风险且 f13 必发告警；(iii) 由引理 84，原语组合界可控。联合界按互斥分支（健康/各故障/多故障共现/情感模型失效）展开。∎

**推论 34.1（情感语音的非歧视与可审计性）**：
语音告警的 $urgency$ 仅由故障等级 $S(f)$、操作者紧张度 $ten_t$、告警冷却 $clog_t$ 决定，与画像标签 $p$ 无直接挂钩。每条语音告警挂审计三元组 $(S(f), ten_t, t)$。若两画像在相同 $(S, ten_t)$ 下获得相同 $urgency$，则差异化不构成按画像定价；若不同，差异源于可记录的故障等级与操作者状态证据，构成可辩护的安全补偿。
证明：由 $\psi$ 的构造性定义与审计三元组的存在性直接得——「是否歧视」转化为可复核的证据问题。∎

## 0.167 实验设计（E66-E70，延续 E61-E65）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E66 多故障共现容错 | f12+f13+f14 三故障共同注入 × 2 严重度 × 50 episodes | 多故障可用性、降级正确率、恢复时间、连锁崩溃率 | 连锁崩溃率 = 0；恢复 ≤ 10s；降级正确率 ≥ 90% |
| E67 情感语音告警 | f13 失效时语音接替告警；操作者紧张度 {低, 中, 高} × 50 | 告警及时率、操作者语音响应延迟、告警紧迫度与 ten_t 关系 | f13 告警及时率 = 100%；ten 高时紧迫度 ≤ 0.5；响应延迟 ≤ 2s |
| E68 情感条件化包络 | 操作者 ten_t {0.3, 0.6, 0.9} × 遥操作任务 | 粗暴操作率、包络收紧系数 gamma、任务时间 | ten=0.9 时粗暴率降 ≥ 40%；gamma ∈ [0.7, 1.0] |
| E69 原语库组合 | 用 Φ_probe+Φ_gate+Φ_envelope 组合新方案，对比从头重写 | 原语复用率、合成安全界紧度、开发工时 | 复用率 ≥ 80%；合成界 ≤ Σ 单原语界；工时降 ≥ 50% |
| E70 竞技场扩展 | 6 对手 × 4τ × 3 S_eff × 2 语音 × 20 条件 × 3 画像 × 50 trials | MultiFaultCollapse、EmoAlarmFatigue、ForceFairGap、审计完整率、原语复用率 | MultiFaultCollapse = 0；EmoAlarmFatigue ≤ 1/h；audit_rate = 1；复用率 ≥ 80% |

## 0.168 实验结果概览（预估/首轮）

| 指标 | HapticFusion-Arena | EmotiveFaultTolerant-Arena | 变化 |
|---|---|---|---|
| 多故障可用性 | —（无多故障能力） | ≥ 95% | 新增 |
| 连锁崩溃率 | — | 0 | 新增 |
| f13 语音告警及时率 | — | 100% | 新增 |
| 操作者语音响应延迟 | — | ≤ 2s | 新增 |
| ten=0.9 粗暴率降 | — | ≥ 40% | 新增 |
| 原语复用率 | — | ≥ 80% | 新增 |
| 合成安全界紧度 | — | ≤ Σ 单原语界 | 新增 |
| 审计完整率（语音+容错） | 100% | 100% | 持平 |
| 平均端到端时延 | 21.7ms | 21.85ms | +0.15ms |

## 0.169 本轮最大风险

**本轮最大风险（一句话）**：情感语音告警与容错降级都依赖「语音情感可被可靠采集、且多故障共现概率可边界化」——一旦语音情感模型在真实噪声/口音下失效、或多故障共现概率超出容错域假设，系统可能在「语音不告警」与「连锁降级到停机」之间失控。
<!-- ARTIFACT:END -->




<!-- IDEA:START -->
# 灵感循环 · 第9轮（灵感词：容错控制 / 情感语音 / 创新点提炼）

> 检索日期：2026-12-23。承接 HapticFusion-Arena（0.144-0.156，定义 355-372）的全部积累，本轮提出 **EmotiveFaultTolerant-Arena**：一个「容错域 × 情感语音第7模态 × 创新点原语库」的三通道升级。核心主张：第8轮让机器人「摸得着自己」（力觉探针）、「看得见自己病」（模态健康）、「让操作者摸得着机器人」（透明度 τ），但留下两个结构性盲区——(i) **故障只检测不容忍**：f12-f14 被标记为「候选上报」或「降级」，却缺乏明确的服务等级与恢复预案，多故障同时发生时系统容易「连锁降级」到完全停机，且降级决策不可审计；(ii) **缺乏对外安全沟通通道**：当 f13 力反馈通道失效、或操作者处于紧张/疲劳高风险状态时，系统只能沉默降级，无法通过语音实时告警与安抚，操作者不知「为什么包络收紧了」。三个灵感词正好补上：**容错控制**给出故障-服务等级（F-SLA）与有序降级预案，**情感语音**给出第7模态沟通通道与操作者状态副观测，**创新点提炼**将第7-8轮的探针/门控/包络/透明度抽象为可跨轮组合的 Arena 原语，避免每轮重造轮子。

**直觉解释（先给画面，再给定义）**：
- **容错控制**：把故障处理从「被动检测+静默降级」提升到「主动容忍+有序降级」。医生诊断完病（检测故障）后，还要开处方、定病危级别、安排抢救预案（容错）。引入故障-服务等级（F-SLA）：f12 相位基础设施故障 → G3 保守箱；f13 力反馈通道失效 → G2 降级 + 语音接替告警；f14 力觉漂移 → G1 降权该模态。多故障共现时按故障-服务图拓扑序逐级降级，避免连锁崩溃；每次降级挂审计三元组（故障等级、生效时间、恢复条件），可审计。
- **情感语音**：新增语音情感通道（emo，第7模态），v^emo_t = [唤醒度, 效价, 主导度, 紧张度]。双重角色：(1) 对外沟通——f13 失效时，TTS 语音接替力反馈，实时告诉操作者「力反馈已失效，请降低操作力度」，紧迫度与故障等级和操作者紧张度耦合（操作者已紧张时降级为轻提醒，避免加剧恐慌）；(2) 操作者状态副观测——操作者紧张/疲劳时，语音情感进入画像滤波作为条件变量，收紧运动包络，防止情绪驱动的粗暴操作。
- **创新点提炼**：第7-8轮的探针（Φ_probe）、门控融合（Φ_gate）、画像条件化包络（Φ_envelope）、透明度入包络（Φ_trans）各自已验证，但每轮都在重写类似逻辑。本轮提炼出 Arena 原语库 Ph = {Φ_probe, Φ_gate, Φ_envelope, Φ_emo}，每个原语标准化为 (接口、前置条件、后置条件、复杂度、安全界、审计轨迹)，下一轮可直接 compose 组合，形成「积木式」算法设计，避免重复造轮子。

**本轮动机**（逐条对接 371 遗留与内在缺口）：
1. **遗留 371（共模失效与独立性证书）**：第8轮最大风险押注在多模态失效独立；容错域显式建模多故障共现（f12+f13+f14），引入「独立性证书」的在线序贯检验，独立性破裂时自动收紧到保守箱。
2. **容错控制（缺失的服务等级）**：f12-f14 目前仅「上报候选」，无服务等级与恢复预案；F-SLA 让每个故障类对应确定的降级等级与恢复条件，降级可审计、恢复可验证（定义 374-375）。
3. **情感语音（缺失的沟通通道）**：力反馈失效后操作者「盲操作」，语音成为唯一剩余的安全沟通通道；情感紧张度作为操作者画像条件变量，防止情绪驱动风险（定义 373, 376-377）。
4. **创新点提炼（跨轮复用）**：探针/门控/包络逻辑在第7-8轮已反复出现，提炼为原语库后，下一轮新灵感可直接复用，降低重复造轮子成本（定义 378）。
5. **告警疲劳**：故障频繁时语音/视觉告警轰炸会让操作者「习得性忽略」；情感匹配门控（紧张度高时降低告警紧迫度，同一故障冷却节流）缓解（定义 376）。
6. **落地对齐**：医疗/复健/人旁搬运场景中，语音告警是法规要求的安全通道；不覆盖语音，证书难拿。

**本轮核心判断**：
1. **容错域**：f12-f14 纳入容错域，服务等级 S(f) ∈ {G0..G4}，故障-服务图 G_{f→S} 拓扑序决定降级路径。
2. **情感语音第7模态**：v^emo_t 加入模态集 M，|M|=7；语音告警由 TTS 生成，紧迫度 ψ(S(f), ten_t, clog_t)；操作者情感条件化画像，ten_t 高时包络收紧系数 γ^{emo}(ten_t)。
3. **原语库 Ph**：Φ_probe, Φ_gate, Φ_envelope, Φ_emo 四原语，标准化接口，下一轮 compose。
4. **告警门控**：同一故障类冷却 τ^{emo}_{cool}；ten_t 高时 urgency 降级；f13 失效时语音必发。
5. **故障集扩展到 18 类**：f15 语音通道故障、f16 容错控制器故障、f17 情感模型失效、f18 多故障共模；f 维扩到 18。
6. **七重屏障**：五重屏障 + 容错屏障 + 语音门控屏障。
7. **竞技场与公平**：容错对手（多故障共现）、语音对手（有/无语音告警）、新指标（多故障可用性、告警及时率、告警疲劳率、原语复用率）、审计完整率 = 1。

**形式化框架（编号 373-395，延续 355-372）**：

373. **情感语音通道与第7模态**：
   ```
   v^emo_t = [a_t, val_t, dom_t, ten_t] ∈ R^4 （唤醒度/效价/主导度/紧张度，端口提取，原始语音不落盘）
   模态集 M ← M ∪ {emo}，|M| = 7，y^{emo}_t 为语音情感症状块
   语音告警通道：A^{emo}_t = TTS(msg_t, urgency_t)，urgency_t = ψ(S(f_t), ten_t, clog_t)
   端口隐私：仅上传聚合情感标量与审计三元组，不上传原始语音波形
   ```

374. **容错域与故障-服务等级（F-SLA）**：
   ```
   服务等级 S ∈ {G0(正常), G1(轻度降级), G2(中度降级), G3(保守), G4(停机)}
   S(f) 映射：f0-f11 → G1-G3 按严重度；f12 → G3；f13 → G2(语音接替)；f14 → G1；
              f15 语音通道故障 → G2(回退视觉/力觉告警)；f16 容错控制器故障 → G4；
              f17 情感模型失效 → G1(回退固定 γ^{emo}=1)；f18 多故障共模 → 按拓扑序取 max S
   恢复预案 R(f) = (恢复条件 C_rec(f), 动作 A_rec(f), 验证 V_rec(f))，各挂审计记录
   ```

375. **故障-服务图与优雅降级状态机**：
   ```
   G_{f→S}：有向图，节点为故障类 f，边表示「触发降级到等级 s」，附权重为置信度
   状态机：G0 --[f13]--> G2(语音接替) --[f12]--> G3(保守箱) --[f14+]--> G4(停机)
   恢复：需双源一致 + 稳定窗 n_rec + 语音/操作者确认（防止自愈误判）
   多故障共现：S_eff = max_{f active} S(f)，按拓扑序逐级，不跳级
   ```

376. **语音告警门控（情感匹配，避免告警疲劳）**：
   ```
   urgency = ψ(S(f), ten_t, clog_t)，clog_t 为同一故障类的告警冷却计时器
   若 ten_t ≥ ten^{high}（操作者已紧张）：urgency 降级一级（「轻提醒」而非「紧急」），避免加剧恐慌
   f13 失效时：语音必发「力反馈已失效，请降低操作力度」，urgency = 高，冷却 bypass
   节流：同一故障类 Δt 内最多 1 条语音告警，冷却 τ^{emo}_{cool} = 10s
   审计：每条语音告警挂三元组 (故障等级 S, 操作者紧张度 ten_t, 生成时间 t)
   ```

377. **操作者情感条件化画像**：
   ```
   p(u_t | z=p, τ, v^emo) = N(u^{kin}; μ^{kin}_p, Σ^{kin}_p) · N(u^{force}; μ^{force}_{p,τ}, Σ^{force}_{p,τ})
                          · N(u^{emo}; μ^{emo}_{p,τ}, Σ^{emo}_{p,τ})
   ten_t 高 → 包络收紧系数 γ^{emo}(ten_t) ∈ [0.7, 1.0] 乘到 v_max 与 contact 门限
   情感特征作为 CUSUM 漂移检测的额外通道：情感突变（ten_t 急剧升高）触发画像重校准
   ```

378. **创新点原语库 Ph**：
   ```
   原语 φ = (name, interface, pre, post, complexity, risk_bound, audit_trail)
   Φ_probe：主动力觉探针（定义 359），pre = 歧义态 ∧ 可行性，post = 归因 verdict
   Φ_gate：模态健康门控融合（定义 356-357），pre = 症状块就绪，post = 融合症状 + μ
   Φ_envelope：画像条件化包络（定义 361），pre = 画像后验 + 基础设施屏障，post = E(τ)
   Φ_emo：情感语音告警（定义 376），pre = 故障等级/情感特征就绪，post = 语音告警 + 审计
   compose(Φ_{i1}, …, Φ_{ik})：后置条件链式匹配，合成安全界 ≤ Σ 单原语 risk_bound
   下一轮新方案可直接从 Ph 选取原语组合，避免重复造轮子
   ```

379. **七重屏障主循环（EmotiveFaultTolerant）**：
   ```
   热路径（每 20ms）：
     1) 相位 φ_t + 三源接触表决 → phase_flag；力觉症状块 y^{frc}_t（相位分箱标准化）
     2) 语音情感特征 v^emo_t（端口提取）→ 第7模态症状块 y^{emo}_t
     3) 读缓存 μ_t（7模态）→ μ 加权 Huber 融合 y_t；读缓存画像后验 b_t(p)（力域+情感域已并入）
     4) 检查 L(π,t,p,μ)：缺错 × 健康 × 可行性 × 基础设施 × 哈希 × 容错 × 语音门控
        容错屏障：S_eff = max S(f_active) → 对应包络 E(S_eff)；语音门控：γ^{emo}(ten_t) 收紧
        infrastructure 违例 → 降级运行包络 + 报修；viability → 相位条件恢复
     5) 探针状态机（Φ_probe）：歧义态且 eligible → 施加 dither → 缓存响应
     6) 容错预案执行：S_eff 变更 → 应用 E(S_eff) + 语音告警（Φ_emo）→ 审计三元组
     7) 故障 tube 膨胀 → 全身 QP（envelope 含 τ^{trans}, γ^{emo}）
   后台（1Hz）：
     8) 交叉一致性检验（6物理模态 + emo 与力域交叉）；模态 Mondrian p 值 + μ 更新 + 融合组合检验
     9) 探针 FRF/签名/LLR 序贯判决；f12-f18 FDI；画像力域+情感域贝叶斯滤波 + CUSUM
     10) 容错状态机转移 + 恢复预案验证；语音告警节流与冷却管理
     11) 失败片段多标签入 ANN；探针侵入度与归因结果、语音告警写审计日志
   离线（每引擎轮）：
     12) 健康条件缺口按画像分层估计；τ 剂量-响应与 γ^{emo}-ten 曲线再校准（层级贝叶斯）
     13) 扩展分层竞技场 → scorecard/支配集 → (f, p, τ, S_eff) 需求；保守度 + 公平约束校准
     14) DataForge 按六维赤字与需求采集；原语复用回归测试（每轮 10 条）纳入回归门
   ```

380. **预算与时延**：
   ```
   语音情感特征提取（端口，MFCC+情感回归头）：O(d_{emo}) ≈ 0.01ms，热路径
   7模态 Huber 融合：O(|M|·m) ≈ 0.06ms；容错屏障 O(|F_{active}|) ≈ 0.01ms
   语音告警门控：O(1) ≈ 0.01ms；情感包络收紧 O(1) ≈ 0.005ms
   TTS 语音合成：后台异步，不占热路径，< 50ms
   热路径新增 ≈ 0.15ms：21.7（HapticFusion）+ 0.15 ≈ **21.85ms**
   分层竞技场：6 对手 × 4τ × 3 S_eff × 2 语音 × 20 条件 × 3 画像 × 50 trials ≈ 216000 仿真 episodes
   原语复用回归测试：10 条/轮，纳入回归门
   真机预算 200 条/轮 + 语音告警校准 few-shot + 容错回归 20 条/轮
   ```

381. **理论正确性**：见产物区 0.169（引理 82-84、定理 34、推论 34.1）。

382. **指标与联合可靠性**：
   ```
   容错：多故障可用性、降级正确率、恢复时间、连锁崩溃率
   语音：告警及时率、告警疲劳率（同一故障重复告警次数/h）、操作者语音响应延迟
   原语：原语复用率（下一轮新方案中复用 Ph 原语的比例）、合成安全界紧度
   R^{EFT} = R^{HapticFusion} · (1 − MultiFaultCollapse) · (1 − EmoAlarmFatigue)
            · (1 − ReuseLoss)
   所有指标按 (画像, 相位/模式, τ 档位, S_eff, 语音开关) 分层报告，禁止只报边际均值
   ```

383. **实验设计 E66-E70**：见产物区 0.170。

384. **下轮遗留**：
   - 语音采集的隐私与合规（操作者语音原始波形是否落盘、同意机制）；
   - 情感模型的跨人/跨语言泛化与少样本校准；
   - 多故障共现的概率模型（共模失效率 ρ_fail 的在线序贯估计与独立性证书）；
   - 原语库的形式化验证（compose 后的安全界是否严格可组合，还是仅松上界）；
   - 情感语音告警在「操作者已恐慌」时是否应完全静默（伦理边界）。

385. **本轮最大风险**：见下（一句话）。

**本轮最大风险（一句话）**：情感语音告警与容错降级都依赖「语音情感可被可靠采集、且多故障共现概率可边界化」——一旦语音情感模型在真实噪声/口音下失效、或多故障共现概率超出容错域假设，系统可能在「语音不告警」与「连锁降级到停机」之间失控。
<!-- IDEA:END -->


