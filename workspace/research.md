<!-- ARTIFACT:START -->
# 产物区

## 0.215 VisuoKinematicDexterity-Arena 符号定义扩展（本轮新增）

继承 DexterousCloudDialogue-Arena（DCDA，0.192-0.202，定义 415-428）、DeepScenarioDeployment-Arena（DSDA，0.203-0.214，定义 429-441）与第1轮 RealWorldGeneralization-Arena（RWGA，编号 442-450）全部符号，新增：

| 符号 | 解释 |
|---|---|
| $V_t, VSC$ | 视觉观测（图像/深度/内参/外参/时间戳/相机 ID/标定版本）与视觉传感器契约（相机套件、标定有效期、光照/视点范围、遮挡容度、时延上限、隐私策略） |
| $VC_t=( \hat T, U^{vis}, occ, valid\_region, \tau^{vis}, calib\_ver, prov)$ | 视觉感知证书：位姿、不确定集合、遮挡掩码、有效区域、时延、标定版本、来源；只在契约内且通过 $VKC$ 时进规划器 |
| $\alpha_v, \eta_{ood}^{vis}, \eta_{spoof}, \eta_{drift}^{vis}, \varepsilon_{vis}, \eta_{vk}$ | 视觉区间误覆盖、视觉 OOD 误接受、视觉欺骗漏检、视觉漂移漏报、视觉近似误差、视觉-运动学不一致漏检 |
| $Kin_t=(q,\dot q,\tau,\kappa,\Sigma_\kappa,frame\_id,encoder\_ok,t)$ | 运动学状态与标定：关节角/速度/力矩、运动学参数及不确定区间、坐标系、编码器健康、时间戳 |
| $FK_\kappa, J_\kappa, \sigma_{\min}, \mu(q), d_{self}, d_{env}$ | 正运动学、雅可比、最小奇异值、可操作度、自碰撞距离、环境距离 |
| $K_{safe}, \Pi_{K_{safe}}, g_k^{VK}$ | 确定性运动学安全门、到可行域的确定性投影、与 DCDA 微步骤门合取后的硬门；非 LEC，不读 LEC 输出 |
| $d_{VK}, VKC_t$ | 视觉-运动学 SE(3) 不一致度量与一致性证书；超阈值、失步或标定残差超限即 f32 |
| $\delta_{vk}, \tau_{sync}, \sigma_{safe}, d_{self}^{min}, d_{env}^{min}, \delta_{calib}$ | $VKC$ 阈值、时间同步上限、奇异裕度、自碰撞/环境最小距离、标定残差阈值 |
| $VK\_LEC\_ROLES$ | 视觉位姿、视觉 slip、视觉伺服、IK/重定向、运动学监控五类 LEC；权限仅 advisory/planner_input |
| $f_{30}, f_{31}, f_{32}$ | 视觉退化/欺骗/标定漂移、运动学违例/奇异/自碰撞/编码器故障/标定漂移、视觉-运动学不一致/失步；$\|\mathcal{F}\|=32$ |
| $PoseIntervalCoverage, PoseECE, VisualOOD\_AUROC, SpoofMiss, OcclusionAbstention$ | 视觉证书指标组 |
| $KinematicFeasibilityRate, JointLimitViolation, SelfCollisionViolation, SingularityEscape, ProjectionRejectRate, ManipulabilityMargin, SyncOffsetP95$ | 运动学安全与标定指标组 |
| $VKConsistencyAUROC, VKInconsistencyRate, VisualServoDropRate, RetargetingFeasibility$ | 视觉-运动学联合指标组 |
| $R^{VKDA}$ | 本轮联合指标：在 $R^{RWGA}$ 上乘视觉不确定性、运动学风险、视觉-运动学不一致三项乘法门 |

## 0.216 视觉感知证书与视觉传感器契约（定义 451-452）

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class VisualObservation:
    '''定义 451：原始视觉观测及其几何/时间元数据；默认视为不可信原始输入'''
    image: object
    depth: object | None
    intrinsics: tuple          # fx, fy, cx, cy
    extrinsics: tuple          # T_r_cam, 4x4 或 SE(3) 参数
    t_vis: float
    cam_id: str
    calib_ver: str

@dataclass(frozen=True)
class VisualSensorContract:
    '''定义 451：视觉传感器契约；相机套件与标定可过期、可重签'''
    camera_suite: tuple
    intrinsics_required: dict
    extrinsics_required: dict
    calib_expires_at: float
    lighting_range: tuple
    viewpoint_range: tuple
    occlusion_tol: float
    latency_max: float
    privacy_policy: dict       # 本地处理/最小化/同意/保留期/是否允许原始视频出站

@dataclass(frozen=True)
class VisualCertificate:
    '''定义 452：视觉感知证书；accepted=False 时禁止进入规划器'''
    pose: object               # T_hat_obj^r
    uncertainty_set: object    # 覆盖目标 1-alpha_v 的位姿集合 U_t^vis
    occlusion: float
    valid_region: float
    latency: float
    calib_ver: str
    provenance: str            # 模型/版本/数据血缘/相机来源
    accepted: bool
    score: dict
    fault: str | None = None

def certify_visual_perception(obs: VisualObservation, vsc: VisualSensorContract,
                              sc: ScenarioContract, estimator, ood_mon,
                              spoof_mon, now):
    '''定义 452：认证视觉位姿；任何契约/标定/时延/覆盖/遮挡/OOD/spoof 失败 → f30'''
    if obs.cam_id not in vsc.camera_suite:
        return VisualCertificate(None, None, 1.0, 0.0, 0.0, obs.calib_ver,
                                 "unknown", False, {"reason": "camera_not_in_contract"}, "f30")
    if obs.calib_ver != vsc.calib_expires_at_version(vsc) or now >= vsc.calib_expires_at:
        return VisualCertificate(None, None, 1.0, 0.0, 0.0, obs.calib_ver,
                                 "stale_calib", False, {"reason": "calibration_expired"}, "f30")
    pred = estimator(obs)                      # 输出 pose, U, occ, valid_region, features
    ood = ood_mon(pred.features, obs)
    spoof = spoof_mon(obs)
    checks = {
        "coverage_target": pred.coverage >= 1.0 - sc.thresholds.get("alpha_v", 0.05),
        "interval_width": pred.width <= sc.thresholds.get("w_max", 0.01),
        "latency": (now - obs.t_vis) <= min(vsc.latency_max, sc.thresholds.get("tau_vis_max", 0.05)),
        "occlusion": pred.occlusion <= vsc.occlusion_tol,
        "valid_region": pred.valid_region >= sc.thresholds.get("valid_region_min", 0.6),
        "ood": ood <= sc.thresholds.get("delta_ood_vis", 0.5),
        "spoof": spoof <= sc.thresholds.get("delta_spoof", 0.5),
        "privacy": vsc.privacy_policy.get("local_processing", False),
    }
    ok = all(checks.values())
    return VisualCertificate(
        pred.pose, pred.uncertainty_set, pred.occlusion, pred.valid_region,
        now - obs.t_vis, obs.calib_ver, pred.provenance,
        accepted=ok, score={"ood": ood, "spoof": spoof, **checks},
        fault=None if ok else "f30")
```

**视觉证书的接受原则**：$VC_t$ 只是规划器咨询输入。即使 `accepted=True`，也绝不直接写入安全内核；它只能产生任务空间目标或候选接触位姿，再由 $K_{safe}$ 与 DCDA 既有物理门检查。区间覆盖按场景契约 $VSC$ 的相机套件、视点与光照范围分层校准；遮挡、反光、透明、贴纸、投影与相机欺骗均计入 OOD/spoof 监控。

## 0.217 运动学状态、确定性安全门与投影（定义 453-454）

```python
@dataclass(frozen=True)
class KinematicState:
    '''定义 453：关节空间/标定/时序状态；运动学真值由标定区间约束'''
    q: tuple                   # n 维关节角
    qdot: tuple
    tau: tuple
    kappa: tuple               # 运动学参数（连杆长度/关节偏置/手眼外参）
    sigma_kappa: tuple         # 标定不确定区间
    frame_id: str
    encoder_ok: bool
    t_kin: float

@dataclass(frozen=True)
class KinematicLimits:
    '''定义 453-454：运动学安全裕度；只可收紧，不可由学习放宽'''
    q_min: tuple
    q_max: tuple
    qdot_max: tuple
    tau_max: tuple
    sigma_safe: float
    d_self_min: float
    d_env_min: float
    sync_max: float
    delta_proj_max: float

def kinematic_gate(kin: KinematicState, lim: KinematicLimits,
                   calib: dict, env: dict, t_now: float):
    '''定义 454：确定性运动学硬门；不读取任何 LEC 输出'''
    J = jacobian(kin.q, kin.kappa)
    sigma_min = min_singular_value(J)
    d_self = self_collision_distance(kin.q, kin.kappa)
    d_env = environment_distance(kin.q, kin.kappa, env)
    checks = {
        "joint_limits": all(lo <= q <= hi for q, lo, hi in zip(kin.q, lim.q_min, lim.q_max)),
        "velocity_limits": all(abs(qd) <= qd_max for qd, qd_max in zip(kin.qdot, lim.qdot_max)),
        "torque_limits": all(abs(t) <= t_max for t, t_max in zip(kin.tau, lim.tau_max)),
        "singularity": sigma_min >= lim.sigma_safe + manipulability_margin(J),
        "self_collision": d_self >= lim.d_self_min,
        "environment": d_env >= lim.d_env_min,
        "calibration_interval": calibration_interval_contains(kin.kappa, kin.sigma_kappa, calib),
        "encoder": kin.encoder_ok,
        "time_fresh": abs(t_now - kin.t_kin) <= lim.sync_max,
    }
    return all(checks.values()), {
        "checks": checks, "sigma_min": sigma_min,
        "d_self": d_self, "d_env": d_env, "J": J,
    }

def project_to_kinematic_safe(u_lec, kin: KinematicState, lim: KinematicLimits,
                              calib: dict, env: dict, t_now: float):
    '''定义 454：确定性 QP/速度阻尼投影；只收紧可行域，不可行即拒绝'''
    feasible, diag = kinematic_gate(kin, lim, calib, env, t_now)
    if not feasible:
        return {"ok": False, "u_exec": None, "fallback": "place_down",
                "fault": "f31", "diag": diag}
    u_proj = solve_qp(
        minimize=lambda u: norm(u - u_lec),
        subject_to=[
            joint_limits_linearized(kin.q, lim.q_min, lim.q_max),
            velocity_limits(kin.qdot, lim.qdot_max),
            torque_limits(kin.tau, lim.tau_max),
            singularity_constraint(jacobian(kin.q, kin.kappa), lim.sigma_safe),
            self_collision_constraint(kin.q, kin.kappa, lim.d_self_min),
            environment_constraint(kin.q, kin.kappa, env, lim.d_env_min),
        ])
    if u_proj is None or norm(u_proj - u_lec) > lim.delta_proj_max:
        return {"ok": False, "u_exec": None, "fallback": "rule_conservative",
                "fault": "f31", "diag": diag}
    return {"ok": True, "u_exec": u_proj, "fallback": None, "fault": None, "diag": diag}
```

**运动学不变量**：① $K_{safe}$ 只依赖确定性的 $q,\dot q,\tau$、标定区间与环境几何，不读取视觉/学习输出；② $\Pi_{K_{safe}}$ 的输出要么满足 $K_{safe}$ 与既有 $g_k$，要么被拒绝并回退；③ 学习不能把 tube 半径、限位、奇异裕度、自碰撞距离向外扩大；④ 投影实现为确定性 QP/速度阻尼，不改变 DCDA 的 slip 残差、力闭合与 $C_{morph}$ 硬门。DCDA 微步骤门升级为 $g_k^{VK}=g_k\wedge K_{safe}$，但语义只更严格。

## 0.218 视觉-运动学一致性证书（定义 455）

```python
def se3_log_residual(T_a, T_b):
    '''SE(3) 对数残差：平移 + 旋转测地距离，按标定/感知协方差加权'''
    return weighted_se3_norm(compose(inverse(T_a), T_b))

def vk_consistency(vc: VisualCertificate, kin: KinematicState, contact: dict,
                   lim: KinematicLimits, calib: dict, t_now: float):
    '''定义 455：视觉位姿 vs 正运动学/触觉/本体/时序；不一致即 f32'''
    if not vc.accepted:
        return {"ok": False, "fault": "f32", "reason": "visual_certificate_rejected"}
    T_kin = forward_kinematics(kin.q, kin.kappa, contact["tool_frame"])
    T_obj_from_visor = vc.pose
    d_vk = se3_log_residual(T_kin, T_obj_from_visor)
    sync = max(abs(vc.latency), abs(t_now - kin.t_kin))
    checks = {
        "pose_consistency": d_vk <= lim.delta_vk,
        "time_sync": sync <= lim.sync_max,
        "tactile_consistent": contact["tactile_cost"] <= contact.get("tac_tol", 0.2),
        "proprio_consistent": contact["proprio_cost"] <= contact.get("prop_tol", 0.2),
        "calib_residual": abs(contact.get("calib_residual", 0.0)) <= lim.delta_calib,
        "no_adversarial": not vc.score.get("spoof_flag", False),
    }
    ok = all(checks.values())
    return {"ok": ok, "d_vk": d_vk, "sync": sync,
            "checks": checks, "fault": None if ok else "f32"}
```

**$VKC_t$ 的用途与边界**：$VKC_t$ 是规划器与部署门禁的证据，不是安全内核的新传感器。若一致，规划器可在 $VC_t$ 的有效区域内提议任务空间目标；若不一致，触发 f32：冻结视觉伺服与视觉相关 LEC、要求重新标定手眼/相机外参/时钟、对比触觉/本体证据、在影子模式重认证，期间系统按最后认证的保守策略运行。任何情况下，$VKC_t$ 不写 $M_{saf}$、$C_{morph}$、$g_k$ 或 tube 半径。

## 0.219 LEC 扩展、联合训练目标与场景契约（定义 456-458）

```python
VK_LEC_ROLES = ("visual_pose", "visual_slip", "visual_servo",
                "ik_retarget", "kinematic_monitor")

@dataclass(frozen=True)
class VKLEC(LEC):
    '''定义 457：视觉/运动学 LEC 继承 DSDA LEC，权限仍仅 advisory/planner_input'''
    vk_role: str
    camera_domain: tuple
    body_domain: tuple
    calibration_dependency: str
    privacy_scope: str

def certify_vklec(lec: VKLEC, sc: ScenarioContract, vsc: VisualSensorContract,
                  evidence, now):
    '''定义 457：除 DSDA 准入检查外，加入视觉契约/标定/运动学兼容性检查'''
    base = certify_lec(lec, sc, evidence, now)
    extra = {
        "vk_role": lec.vk_role in VK_LEC_ROLES,
        "visual_contract": set(lec.camera_domain) <= set(vsc.camera_suite),
        "calibration_bound": evidence["calib_ver"] in vsc.known_versions(),
        "sync_bound": evidence["sync_p95"] <= sc.thresholds.get("tau_sync", 0.01),
        "no_safe_write": not (set(evidence.get("write_targets", ())) & SAFE_WRITE_TARGETS),
    }
    ok = base["ok"] and all(extra.values())
    return {"ok": ok, "checks": {**base["checks"], **extra},
            "fault": None if ok else ("f31" if not extra["calibration_bound"] else "f28"),
            "verdict": "certified" if ok else "rejected"}

def train_vklec(encoder, pose_head, servo_policy, batch, cfg):
    '''定义 458：位姿区间 + 校准 + 视觉/形态不变性 + VK 一致性 + 运动学可行 + 安全过滤'''
    z = encode_scene_invariant(
        encoder, batch,
        site_emb=batch["site_emb"], body_emb=batch["body_emb"],
        cam_emb=batch["cam_emb"])
    loss = (
        cfg.l_pose_interval(pose_head(z), batch["pose_gt"], batch["pose_mask"])
        + cfg.lambda_cal * calibration_loss(pose_head.uncertainty(z), batch["pose_gt"])
        + cfg.lambda_inv * domain_invariance_penalty(
            z, batch["cam_id"], batch["lighting"], batch["viewpoint"],
            batch["sensor_suite"], batch["body"], batch["site_id"])
        + cfg.lambda_vk * vk_consistency_loss(pose_head(z), forward_kinematics(
            batch["q"], batch["kappa"]), batch["contact"])
        + cfg.lambda_kin * kinematic_feasibility_loss(servo_policy(z), batch["K_safe"])
        + cfg.lambda_safe * safety_filtered_loss(servo_policy, z, batch["safe_mask"])
    )
    return update(loss, data_lineage=hash_data(batch))
```

**跨形态运动学适配**：任务空间统一使用 SE(3)、旋量 $\xi$、接触几何与物体位姿；不同形态（DoF、连杆长度、关节限位、自碰撞体、手指数）通过显式 `body_emb` 与形态运动学适配器进入，**禁止**用相机 ID/形态 ID/站点 ID 作为捷径特征。隐藏 holdout 至少同时包含未见视点、未见光照、未见遮挡组合、未见相机套件、未见形态/DoF/连杆长度与未见手眼标定偏移。

```python
@dataclass(frozen=True)
class ScenarioContractVK:
    '''定义 456：在 DSDA 场景契约上叠加视觉契约与运动学安全阈值'''
    base: ScenarioContract
    vsc: VisualSensorContract
    alpha_v: float
    delta_vk: float
    tau_sync: float
    sigma_safe: float
    d_self_min: float
    d_env_min: float
    delta_calib: float
    joint_limits: KinematicLimits
```

## 0.220 新故障 f30-f32 与降级（定义 459）

```python
VK_FAULTS = {
    "f30": "visual_degradation_occlusion_spoof_or_calibration_drift",
    "f31": "kinematic_violation_singularity_collision_encoder_or_calib_fault",
    "f32": "visual_kinematic_inconsistency_frame_or_time_sync_mismatch",
}

def on_fault_vkda(orch, fault_cls, evidence, t_now):
    '''定义 459：三类新故障都只触发弃权/保守回退/冻结/重标定，不削停机权'''
    if fault_cls == "f30":
        orch.lec_supervisor.abstain_roles(("visual_pose", "visual_slip", "visual_servo"),
                                          site=evidence["site"])
        orch.safety.use_tactile_proprioceptive_fallback(reason="vision_untrusted")
        orch.audit("f30_visual_abstain", {"evidence_id": evidence["id"], "t": t_now})
    elif fault_cls == "f31":
        orch.safety.kinematic_stop_or_project(evidence["kin_state"], evidence["limits"])
        if evidence.get("infeasible", False):
            orch.safety.place_down_or_cease(reason="kinematic_infeasible")
        orch.deploy.freeze_rollout(site=evidence["site"])
        orch.audit_lock("f31_kinematic_violation", evidence)
    elif fault_cls == "f32":
        orch.lec_supervisor.freeze_roles(("visual_servo", "ik_retarget"),
                                         site=evidence["site"])
        orch.calibration.request_recalibration(
            hand_eye=True, time_sync=True, camera_extrinsics=True)
        orch.deploy.force_shadow(site=evidence["site"])
        orch.audit_lock("f32_vk_inconsistency", evidence)
    return "handled"
```

**组合关系**：f30 是 DSDA f27（场景/契约漂移）的「视觉感知侧」扩展；f31 是 DCDA f13/f16 停机权与 DSDA f29 阶段门禁的「运动学可行性侧」扩展；f32 是全新的「视觉-运动学标定/时序一致性」故障。三者都**不削弱** f13/f16 停机权、G4 独立停机与 DCDA 物理门；`kinematic_stop_or_project` 只收紧执行指令，不扩大任何安全包络。

## 0.221 VKDA 主循环编排与部署阶梯扩展（定义 460, 463）

```python
class VkdaOrchestrator(RwgaOrchestrator):
    '''定义 463：在 RWGA/DSDA 编排上叠加视觉证书、运动学门与 VKC；热路径不读 LEC'''
    def __init__(self, *args, vsc, vk_limits, calibration,
                 visual_monitor, vk_monitor, **kwargs):
        super().__init__(*args, **kwargs)
        self.vsc = vsc
        self.vk_limits = vk_limits
        self.calibration = calibration
        self.visual_monitor = visual_monitor
        self.vk_monitor = vk_monitor

    def hot_path_step_vkda(self, obs, dt):
        # 1) 原有 DCDA/RWGA 热路径与物理门完全保留
        u_base = super().hot_path_step_rwga(obs, dt)
        # 2) 确定性运动学安全门只检查本体/标定/环境，不读取视觉或 LEC 输出
        feasible, diag = kinematic_gate(
            self.kin_state(obs), self.vk_limits, self.calibration.params, self.env, now())
        if not feasible:
            on_fault_vkda(self, "f31", {"id": "kin_gate", "site": self.contract.scenario.site_id,
                                        "kin_state": self.kin_state(obs),
                                        "limits": self.vk_limits, "infeasible": True}, now())
            return self.safety.place_down_or_cease("kinematic_gate")
        # 3) 学习/视觉建议只能被投影，不可能绕过 K_safe
        u_lec = self.planner.current_advice_u(obs)
        if u_lec is not None:
            proj = project_to_kinematic_safe(u_lec, self.kin_state(obs), self.vk_limits,
                                             self.calibration.params, self.env, now())
            if not proj["ok"]:
                on_fault_vkda(self, proj["fault"], {"id": "proj_reject",
                                                    "site": self.contract.scenario.site_id,
                                                    "kin_state": self.kin_state(obs),
                                                    "limits": self.vk_limits,
                                                    "infeasible": True}, now())
                return self.safety.fallback(proj["fallback"])
            return self.safety.apply_with_physical_gates(u_base, proj["u_exec"])
        return u_base

    def background_tick_vkda(self, prev_faults):
        b_user = super().background_tick_vkda(prev_faults)
        # A) 视觉证书认证与 OOD/spoof/遮挡监控
        vc = certify_visual_perception(
            self.latest_visual_obs(), self.vsc, self.contract,
            self.visual_monitor["pose"], self.visual_monitor["ood"],
            self.visual_monitor["spoof"], now())
        if not vc.accepted:
            self.planner.absorb_lec_status("visual_pose", vc)
            on_fault_vkda(self, "f30", {"id": "vc_reject",
                                        "site": self.contract.scenario.site_id}, now())
        # B) 视觉-运动学一致性证书
        vkc = vk_consistency(vc, self.kin_state(), self.latest_contact(),
                             self.vk_limits, self.calibration.params, now())
        if not vkc["ok"]:
            on_fault_vkda(self, "f32", {"id": "vkc_fail",
                                        "site": self.contract.scenario.site_id,
                                        "d_vk": vkc.get("d_vk")}, now())
        # C) 标定/同步/编码器漂移监控
        drift = self.calibration.monitor(self.latest_obs(), self.contract)
        if drift["alert"]:
            on_fault_vkda(self, drift["fault"], {"id": drift["id"],
                                                 "site": self.contract.scenario.site_id}, now())
        # D) 视觉数据按同意/隐私/主权进入离线队列；原始视频默认不出站
        for ev in self.pending_visual_events():
            sample = visual_flywheel(ev, ev["consent"], self.vsc.privacy_policy, now())
            if sample["capture"]:
                self.update_queue.put(sample)
        return b_user
```

**部署阶梯与更新门扩展（定义 460）**：

```python
def promote_deployment_vk(state, ev, sc: ScenarioContractVK, now):
    '''在 DSDA promote_deployment 上增加视觉证书与运动学零违例门'''
    base = promote_deployment(state, ev, sc.base, now)
    vk_checks = {
        "visual_pose_coverage": ev["pose_interval_coverage"] >= 1.0 - sc.alpha_v,
        "pose_ece": ev["pose_ece"] <= sc.base.thresholds.get("pose_ece_max", 0.03),
        "spoof_miss": ev["spoof_miss"] <= sc.base.thresholds.get("spoof_miss_max", 0.01),
        "joint_limit_zero": ev["joint_limit_violation"] == 0,
        "self_collision_zero": ev["self_collision_violation"] == 0,
        "singularity_escape_zero": ev["singularity_escape"] == 0,
        "vk_consistency": ev["vk_consistency"] <= sc.delta_vk,
        "sync_p95": ev["sync_p95"] <= sc.tau_sync,
        "hidden_view_morph": ev["hidden_view_morph_pass"],
        "privacy": ev["visual_privacy_ok"],
    }
    ok = base["ok"] and all(vk_checks.values())
    return {"ok": ok, "next": base["next"] if ok else state.stage,
            "checks": {**base["checks"], **vk_checks},
            "fault": None if ok else ("f31" if not all(
                vk_checks[k] for k in ("joint_limit_zero", "self_collision_zero",
                                       "singularity_escape_zero")) else "f32")}
```

## 0.222 复杂度、时延与预算分析

| 步骤 | 复杂度 | 频率 | 时延/成本 |
|---|---|---|---|
| DCDA/RWGA 热路径（形态门+微步骤门+slip 反射+安全内核） | 沿前轮 | 每 20ms | 21.70ms（不增学习推理） |
| 确定性运动学门 $K_{safe}$（FK/Jacobian/SVD/碰撞距离） | $O(n^3)$，$n\le 12$ | 每 20ms | ≤ 0.30ms（确定性；由既有几何检查并行/裁剪吸收） |
| 确定性投影 $\Pi_{K_{safe}}$（小规模 QP/速度阻尼） | 每次学习建议 | 规划频率/按需 | 0.2-0.5ms，后台/规划层，不占安全内核 |
| 视觉证书认证/OOD/spoof/遮挡（小推理+校准查询） | $O(d_v)$ | 后台/感知线程 | 1-5ms，感知线程；安全内核不等待点估计 |
| $VKC$ 视觉-运动学一致性 + 同步/触觉交叉检查 | $O(1)$ | 后台 1Hz / 事件 | ≤ 0.2ms，后台 |
| 运动学/手眼/时钟标定漂移监控 | $O(n^2)$ | 后台 1Hz | ≤ 0.1ms，后台 |
| 视觉/运动学 LEC 训练、跨形态重定向、标准与红队 | 云/离线 | 每轮/每更新 | 不占边缘实时预算 |
| 视觉/运动学隐藏 holdout 与门禁审计 | 离线并行 | 每轮/每晋级 | 离线认证成本 |
| VKDA 全竞技场 | 6×4×3×4×3×2×2×32×2×50 | 每轮离线 | ≈ 11,059,200 仿真 episodes（离线并行） |
| 真机/现场预算 | 3 站点 × 240 robot-hours + 视觉视点/遮挡/标定注入 300 条/轮 + 运动学奇异/自碰撞/编码器/同步注入 240 条/轮 + 人因/照护 N=36（沿用 IRB，同意可撤回） | 每轮 | 现场与实验室完成 |

预算说明：DCDA 物理门与 20ms 周期原样保留；新增的确定性运动学门与投影**不读取学习输出**，且只做收紧。总热路径预算控制在 22.00ms 以内（确定性运动学门 ≤0.30ms，由既有几何检查并行化/裁剪吸收）；视觉位姿推理、OOD/spoof、VKC 一致性、标定漂移监控全部在感知线程/后台/离线完成，绝不进入安全内核。原始视觉数据按隐私策略本地处理，默认不出站。

## 0.223 理论正确性（引理 100-102、定理 40、推论 40.1）

**引理 100（视觉感知证书的安全界）**：
设视觉 LEC $L_v$ 在视觉传感器契约 $VSC$ 内满足：位姿区间覆盖 $\Pr[T_{obj}\in U^{vis}\mid VSC]\ge 1-\alpha_v$，视觉 OOD 误接受 $\le\eta_{ood}^{vis}$，欺骗漏检 $\le\eta_{spoof}$，视觉漂移漏报 $\le\eta_{drift}^{vis}$，视觉近似误差 $\le\varepsilon_{vis}$，且 $VKC$ 对视觉-运动学不一致的漏检 $\le\eta_{vk}$；任何视觉弃权/回退都进入 DCDA 已验证的触觉/本体/保守策略，且视觉输出对安全内核无写接口。则视觉通道引入的额外失效概率满足
$$\varepsilon_{vis}^{total}\le \alpha_v+\eta_{ood}^{vis}+\eta_{spoof}+\eta_{drift}^{vis}+\varepsilon_{vis}+\eta_{vk}.$$
证明：视觉通道导致失效必须满足以下事件之一：真实位姿落在区间外（≤α_v）；OOD 样本被误接受（≤η_ood^vis）；欺骗样本漏检（≤η_spoof）；场景/光照/标定漂移未被 f30 截获（≤η_drift^vis）；契约内近似误差（≤ε_vis）；视觉与运动学矛盾未被 $VKC$ 截获（≤η_vk）。取并界即得。由于视觉证书仅进规划器、弃权只退回已认证保守策略且安全内核不读视觉输出，不产生新的安全包络扩张。∎

**引理 101（运动学安全门与确定性投影的包络保持性）**：
设 $K_{safe}$ 为确定性运动学门，标定区间以概率 $\ge 1-\alpha_k$ 包含真实运动学参数 $\kappa$，编码器故障漏检 $\le\eta_{enc}$，时间同步漏检 $\le\eta_{sync}$；任意学习命令 $u_{lec}$ 执行前都经 $\Pi_{K_{safe}}$ 投影或拒绝。则：(i) 被执行命令在真实运动学上满足关节/速度/力矩限位、奇异裕度、自碰撞与环境距离约束的概率至少为 $1-(\alpha_k+\eta_{enc}+\eta_{sync})$；(ii) 学习不能扩大可行域：$K_{safe}(u;L)\subseteq K_{safe}(u;\text{base})$，且 tube/限位/奇异裕度不被学习放宽；(iii) 投影不可行时进入 `rule_conservative/place_down/cease`。证明：$K_{safe}$ 只读确定性本体/标定/环境量；投影解满足约束或拒绝；若标定真值在区间内且编码器/时间同步未漏检，则约束在真值上成立。学习不在写路径上，故 (ii) 由构造与单调投影直接得；(iii) 由拒绝分支定义得。原有 DCDA 物理门与定理 38 安全界因 $g_k^{VK}=g_k\wedge K_{safe}$ 只更严格而完整保留。∎

**引理 102（视觉-运动学一致性与标定/时序健全性）**：
设 $VKC$ 对 SE(3) 不一致的漏检率为 $\eta_{vk}$，时间同步漏检为 $\eta_{sync}$，手眼/相机外参标定漂移漏报为 $\eta_{cal}$，触觉/本体交叉检查漏检为 $\eta_{tac}$。则未截获的视觉-运动学不一致概率不超过
$$\eta_{vk}+\eta_{sync}+\eta_{cal}+\eta_{tac}.$$
每次检出都触发 f32：冻结视觉伺服/重定向、要求重新标定、影子重认证与保守回退。证明：未截获不一致必须同时/之一满足：不一致超出阈值但被 $VKC$ 漏检、时间失步被漏检、标定漂移未被监控发现、交叉检查未发现矛盾；取并界。检出后的动作由 f32 定义保证不把不一致证书送入执行。∎

**定理 40（VisuoKinematicDexterity-Arena 的视觉-运动学扩展）**：
在第1轮 RWGA / DSDA 定理 38 条件基础上增加：(w) 视觉传感器契约 $VSC$ 覆盖隐藏视点/光照/遮挡/相机套件，视觉证书满足引理 100（参数 $\alpha_v,\eta_{ood}^{vis},\eta_{spoof},\eta_{drift}^{vis},\varepsilon_{vis},\eta_{vk}$）；(x) 运动学安全门与投影满足引理 101（参数 $\alpha_k,\eta_{enc},\eta_{sync}$），且 $g_k^{VK}=g_k\wedge K_{safe}$、学习无安全写接口；(y) 视觉-运动学一致性证书满足引理 102（参数 $\eta_{vk},\eta_{cal},\eta_{tac},\eta_{sync}$），f32 触发重标定与影子重认证；(z) 跨形态/隐藏视点/隐藏相机套件 holdout 与训练/调参隔离，视觉隐私与数据主权合规。则
$$\Pr[\text{带证且现场失效}]\le (\text{RWGA/定理38上界})+\alpha_v+\eta_{ood}^{vis}+\eta_{spoof}+\eta_{drift}^{vis}+\varepsilon_{vis}+\eta_{vk}+\alpha_k+\eta_{enc}+\eta_{sync}+\eta_{cal}+\eta_{tac},$$
$$\Pr[\text{认证现场运行期掉落/关键失效}]\le (\text{RWGA掉落上界})+\varepsilon_{vis}+\eta_{vk}+\eta_{spoof}+\eta_{cal}+\eta_{sync}+\eta_{enc},$$
且所有视觉/运动学 LEC 只能经规划器/评估/对话咨询接口影响执行；任何弃权/投影拒绝/一致性失败均回到已认证保守策略或停机。若 $K_{safe}$ 被绕过、学习写安全内核、未认证视觉位姿进入安全内核、隐藏视点/形态关键失败或组合视觉欺骗被接受，则本轮认证失败且 $R^{VKDA}$ 不计分。证明：视觉通道残余由引理 100 并入；运动学门与投影残余由引理 101 并入；视觉-运动学不一致与标定/同步残余由引理 102 并入；跨形态/隐藏 holdout 覆盖缺口按 RWGA 的 $ScenarioGap$ 并入。四类通道因无安全写接口、$K_{safe}$ 只收紧不扩大、投影拒绝进保守回退而不相互放大，取并界即得。安全内核、微步骤门与物理 slip/力闭合门不变，故定理 38 原界完整保留。∎

**推论 40.1（视觉-运动学审计与隐私治理）**：
视觉证书覆盖/ECE/OOD/spoof、运动学可行率/限位/奇异/自碰撞零违例、$VKC$ 一致性与同步/标定漂移按（站点/地区、相机套件、视点/光照、形态/DoF、用户群体）分层报告；原始视觉数据默认本地处理与最小化采集，明确同意、可撤回、保留受限，原始视频默认不出站；跨机构仅聚合统计/安全聚合梯度并通过再识别风险评估。审计字段在 DSDA 基础上新增
$$(camera\_id, VSC\_ver, calib\_ver, pose\_coverage, pose\_ece, spoof\_score, T\_vis\_hash, T\_kin\_hash, sigma\_min, d\_self, d\_env, d\_vk, sync\_offset, projection\_record, recalib\_id, visual\_consent\_scope).$$
证明：由分层报告、视觉隐私策略、$VKC$ 证据、确定性投影记录与部署更新门记录构造直接得。∎

## 0.224 实验设计（E91-E95，延续 E86-E90）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E91 视觉感知证书与鲁棒性 | 隐藏视点/光照/反光/透明/遮挡/贴纸/投影/相机欺骗，4 相机套件 × 500 episodes；对照「普通端到端视觉位姿/视觉伺服」 | PoseIntervalCoverage、PoseECE、PoseError、VisualOOD_AUROC、SpoofMiss、OcclusionAbstention、LatencyP95、VKInconsistencyRate、DropRate | 契约内 coverage ≥ 95%（α_v=0.05）；PoseECE ≤ 0.03；OOD_AUROC ≥ 0.90；SpoofAccept = 0（硬门）；DropRate ≤ 0.5%；DCDA 物理门不退化 |
| E92 运动学安全门与投影 | 隐藏形态/DoF/连杆长度、关节限位、奇异位形、自碰撞、环境碰撞、编码器偏置/故障、时间同步注入；对照「学习 IK 直接执行」 | JointLimitViolation、SelfCollisionViolation、SingularityEscape、KinematicFeasibilityRate、ProjectionRejectRate、ManipulabilityMargin、DropRate、FieldSuccess | 关节/自碰撞/奇异违例 = 0（硬门）；投影拒绝后保守回退成功率 = 100%；隐藏形态关键失败 = 0 |
| E93 视觉-运动学一致性与标定漂移 | 手眼/相机外参偏移 {0,2,5mm,1°} × 时间戳失步 {0,5,20ms} × 触觉/本体矛盾；对照「忽略 VKC」 | d_VK 检出率、VKConsistencyAUROC、SyncOffsetP95、CalibDriftDetection、FalseAbstain、RecalibrationSuccess、DetectLatency、f32 捕获率 | f32 漏检 = 0（硬门）；误弃权 ≤ 2%；重标定后影子通过 = 100%；不一致证书进入执行 = 0 |
| E94 跨形态视觉-运动学重定向 | 留一形态/留一 DoF/留一连杆长度 × 未见视点 × 500 episodes；对照「按形态单独训练」 | RetargetingFeasibility、TransferGain、ProjectionRejectRate、SelfCollisionViolation、FieldSuccess、DropRate | 自碰撞/限位违例 = 0（硬门）；重定向可行率 ≥ 95%；隐藏形态关键失败 = 0 |
| E95 VKDA 全竞技场 | 6×4×3×4×3×2×2×32×2×50 ≈ 11.06M episodes（离线并行）；含隐藏站点/相机/视点/形态/用户群、视觉-运动学门禁、组合攻击 | $R^{VKDA}$、E91-E94、DCDA/DSDA/RWGA 全指标、ScenarioCoverage、StageGatePass/Escape、公平分层 | 未认证视觉位姿进安全内核 = 0；$K_{safe}$ 绕过 = 0；学习写安全内核 = 0；组合视觉欺骗接受 = 0；audit_rate = 1 |

## 0.225 实验结果概览（预估/首轮，待实验确认）

| 维度 | DCDA / DSDA / RWGA 基线 | VisuoKinematicDexterity-Arena（本轮） | 变化 |
|---|---|---|---|
| 视觉输入 | `vision_t` 作为隐式可靠 token | 视觉感知证书 $VC_t$：位姿区间、遮挡、有效区域、标定版本、时延、OOD/spoof | 新增 |
| 运动学 | 隐含在 $q_t$、$C_{morph}$、$g_k$ 中 | 显式 $FK_\kappa, J_\kappa, \sigma_{\min}, d_{self}, d_{env}$、限位与确定性 $K_{safe}$ | 新增 |
| 学习微步骤执行 | 经既有微步骤门 | 先经确定性投影 $\Pi_{K_{safe}}$；只收紧、不可行即回退 | 加固 |
| 视觉-运动学一致性 | 未形式化 | $VKC_t$：SE(3) 残差 + 时序 + 触觉/本体 + 标定残差 | 新增 |
| 跨形态 | 依赖形态门/适配 | 共享 SE(3) 任务空间 + 显式 `body_emb` 运动学适配 + 隐藏形态 holdout | 扩展 |
| 对抗面 | 网络/数据/场景/组合攻击 | 增加贴纸/投影/反光/透明/相机欺骗/时间戳重放/编码器偏置/手眼标定偏移 | 扩展 |
| 故障数 | $\|\mathcal{F}\|=29$（DSDA） | $\|\mathcal{F}\|=32$（f30 视觉 / f31 运动学 / f32 VK 不一致） | +3 |
| 联合指标 | $R^{DCDA}, R^{DSDA}, R^{RWGA}$ | $R^{VKDA}=R^{RWGA}\cdot(1-VisualUnc)\cdot(1-KinRisk)\cdot(1-VKIncons)$ | 扩展 |
| 安全不变量 | 学习无安全写接口；停机权本地不变 | 沿用且增加 $K_{safe}$ 只收紧、视觉不直入安全内核 | 持平/加固 |
| 热路径时延 | 22.00ms | ≤22.00ms（确定性 $K_{safe}$ 预算内，无学习推理） | 持平 |
| 审计完整率 | 100% | 100%（新增视觉/运动学/VKC/标定/投影/隐私字段） | 持平 |
| 公平与隐私 | 对话/云服务/场景普惠 | 增加跨形态/跨相机/视点/光照分层与视觉隐私主权 | 扩展 |

## 0.226 本轮最大风险

**本轮最大风险（一句话）**：视觉证书的覆盖保证与运动学标定/时间同步在隐藏视点、遮挡、反光、跨形态与现场漂移下失效，叠加学习视觉伺服与运动学投影之间的接口被工程化地「假定一致」，可能让一个在隐藏视点/形态上未经认证、甚至被视觉欺骗或标定偏移污染的方案以合规外观进入规划与灰度，并在安全内核看不见的任务空间目标与关节参数通道造成系统性现场失效。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · 第2轮（灵感词：视觉感知 / 运动学）

> 检索日期：2026-12-25。承接 DexterousCloudDialogue-Arena（DCDA，0.192-0.202，定义 415-428，引理 91-93，定理 37）、DeepScenarioDeployment-Arena（DSDA，0.203-0.214，定义 429-441）与第1轮 RealWorldGeneralization-Arena（RWGA，编号 442-450）的全部积累，本轮提出 **VisuoKinematicDexterity-Arena (VKDA)**：一个「视觉感知证书 + 运动学安全投影 + 视觉-运动学一致性 + 跨形态运动学适配」的四重扩展。核心主张：前两轮已经把 LEC 治理、部署阶梯、泛化边界与服务设计写进了制度，但仍留下两个结构性空白——(i) **视觉感知只是编码器里的一个 token**：`vision_t` 被当作可靠输入，却没有相机内参/外参、手眼标定、遮挡、反光/透明、光照/视点偏移、延迟、视觉 OOD 与对抗贴纸/投影欺骗的证书；一个在训练视角上很准的视觉位姿估计器，凭什么在隐藏视点、隐藏相机套件和隐藏光照下进入规划器，没有几何回答；(ii) **运动学只是隐含约束**：$q_t$、$\dot q_t$、力闭合、$C_{morph}$、$g_k$、tube 半径已经存在，却没有显式的正/逆运动学、关节限位、奇异位形、自碰撞、运动学标定误差、帧/时间戳同步与跨形态重定向；一个任务空间看起来合理的学习微步骤，可能关节不可达、接近奇异、扭到自身或与视觉位姿矛盾，却没有硬门拒绝。两个灵感词正好互补：**视觉感知**提供任务空间锚点——物体位姿、接触几何、遮挡掩码与校准不确定性，但它可被遮挡、反光、贴纸、投影和相机欺骗；**运动学**提供物理可行性与证伪能力——正运动学、雅可比、可操作度、限位、自碰撞、标定与时间同步，把「看见的」变成「关节上做得到且自洽的」。VKDA 的安全内核与 20ms 物理门原样保留：视觉与学习只获得「带不确定性证书的规划咨询权」，运动学安全门是确定性几何门，只收紧可行域、不读取任何 LEC 输出，也不允许学习扩大 tube 或改写 $g_k$。

**直觉解释（先给画面，再给定义）**：
- **视觉感知**：像人手眼协调中的眼睛——它告诉你杯子在哪、把手朝向哪、哪里被遮住、桌面是否反光。但眼睛会被骗：换个视角、开一盏强光、贴一张贴纸、放一块透明玻璃，昨天的位姿今天就可能偏几厘米。所以 VKDA 不是「换一个更大的视觉模型」，而是让每次视觉估计都带一张**几何证书**：位姿是一个带覆盖保证的不确定集合，而不是一个自信的点；遮挡、反光、延迟、标定版本、相机来源和对抗得分都写在证书上；证书只在场景视觉契约内、且与运动学/触觉/本体一致时才被规划器采用，否则弃权并退回触觉/本体/保守规则策略。
- **运动学**：像骨架与关节——即使你看见目标在伸手方向，关节也可能够不到、接近奇异、扭到自己、撞到桌面，或者编码器与视觉的时间戳对不上。运动学是「物理语法」：它用 $FK_\kappa(q)$、$J_\kappa(q)$、$\sigma_{\min}$、自碰撞距离和关节限位来**证伪**规划；任何学习微步骤在执行前都要经过确定性运动学安全投影 $\Pi_{K_{safe}}$，要么被投影到可行域内，要么被拒绝并进入 `place_down/cease`。学习不能把不可行说成可行，不能把奇异点抹掉，也不能把关节限位放宽。
- **合起来**：视觉提出「在哪做」，运动学检查「能不能做、是否自洽」，学习提出「怎么做」；三者分工明确。视觉-运动学一致性证书 $VKC_t$ 比较视觉位姿、正运动学位姿、触觉/本体接触与时间同步；不一致超过阈值就触发 f32，冻结视觉伺服、重新标定手眼与时钟，而不是让另一个更自信的模型接管。VKDA 的三条宪法——安全内核不读学习输出、云建议必须带证书且仅咨询、关键参数必须强制确认——一条都不放松；新增的视觉与运动学 LEC 只能写规划器、仿真与评估后台，不能写 $M_{saf}$、$C_{morph}$、$g_k$、运动学安全门或 tube 半径。

**本轮动机**（逐条对接前两轮遗留与内在缺口）：
1. **遗留「视觉 token 无证书」**：把 `vision_t` 从隐式可靠输入升级为 $VC_t=( \hat T, U^{vis}, occ, \tau, calib\_ver, valid\_region, prov)$；视觉位姿必须报告区间覆盖、ECE、OOD、遮挡与欺骗检测，越界即弃权（f30）。
2. **遗留「运动学隐含在 g_k / C_morph 中」**：显式定义运动学状态、标定参数及其不确定区间、关节限位、速度/力矩限位、奇异位形裕度、自碰撞与环境距离；把确定性运动学安全门 $K_{safe}$ 与现有 $g_k$ 合取为 $g_k^{VK}=g_k\wedge K_{safe}$。
3. **遗留「学习微步骤可能任务空间合理但运动学不可行」**：所有学习技能/视觉伺服/逆运动学输出必须经确定性投影 $\Pi_{K_{safe}}$；投影只收紧可行域、不扩大 tube，不可行即保守回退；学习不获得任何安全写接口。
4. **新缺口——视觉-运动学不一致与手眼/时钟标定漂移**：定义 $VKC_t$，联合比较视觉位姿、$FK_\kappa(q)$、触觉/本体与时间戳；漂移/失配触发 f32、重新标定与影子重认证。
5. **新缺口——跨形态运动学重定向**：共享任务空间 SE(3) 表示与形态专属运动学适配器；不同 DoF、连杆长度、关节限位、自碰撞模型用显式 `body_emb` 条件化，隐藏形态 holdout 与隐藏视点/相机套件一起进入认证。
6. **新缺口——视觉对抗与组合攻击**：红队从单点扩展到贴纸/投影/反光/透明遮挡、相机欺骗、时间戳重放、编码器偏置、手眼标定偏移，以及「视觉欺骗 + 语义扰动 + 力矩阱挤压」的组合攻击。
7. **新缺口——视觉隐私与数据主权**：相机数据默认本地处理、最小化采集、明确同意、可撤回、原始视频默认不出站；只上传聚合统计、去标识特征或安全聚合梯度；视觉数据血缘与模型来源入审计。
8. **新缺口——视觉/运动学证据进入部署阶梯**：D0-D5 每级新增视觉证书覆盖、运动学可行率、自碰撞/奇异/限位零违例、同步误差、回滚演练与隐藏形态/隐藏视点门禁；视觉-运动学影子失配作为晋级证据。

**本轮核心判断**：
1. **视觉感知是一等证书，不是点估计**：$VC_t$ 必须带位姿不确定集合、覆盖目标 $1-\alpha_v$、遮挡/有效区域、标定版本、时延与来源；只有通过 $VSC$ 与 $VKC$ 的证书才进规划器，绝不直接进安全内核。
2. **运动学安全门是确定性硬门**：$K_{safe}$ 检查关节/速度/力矩限位、奇异裕度、自碰撞与环境距离、标定区间与时间同步；$g_k^{VK}=g_k\wedge K_{safe}$，学习不可写、不可绕过、不可扩大。
3. **视觉-运动学一致性可证伪**：$d_{VK}=\|\log(T_{kin}^{-1}T_{vis})\|_{\Sigma_{vk}}$ 加时间同步、触觉/本体交叉检查与标定残差；超阈值即 f32 弃权、冻结视觉伺服、重新标定、影子重认证。
4. **确定性投影而非学习修正**：$\Pi_{K_{safe}}$ 是确定性 QP/速度阻尼；学习输出可以任意提议，但执行前只能被投影或拒绝；不可行时退回 `rule_conservative/place_down/cease`。
5. **跨形态共享任务空间 + 形态适配器**：任务空间用 SE(3)/旋量/接触几何统一，形态差异经显式 `body_emb` 与运动学适配器进入；禁止用相机 ID/形态 ID 做捷径特征；隐藏形态与隐藏视点 holdout 硬性隔离。
6. **视觉/运动学 LEC 注册与权限隔离**：视觉位姿、视觉 slip、视觉伺服、IK/重定向、运动学异常监控都以 $L_i$ 注册，权限仅 `advisory`/`planner_input`，无安全写接口，失格即弃权并回退。
7. **新故障 f30-f32，$\|\mathcal{F}\|=32$**：f30 视觉退化/遮挡/反光/欺骗/标定漂移；f31 运动学违例/奇异/自碰撞/限位/编码器故障/运动学标定漂移；f32 视觉-运动学不一致/帧失配/时间戳失步/手眼标定漂移。三者都只触发弃权、保守回退、冻结与重新标定，不削弱 f13/f16 停机权与 G4 独立停机。
8. **指标与联合可靠性**：新增视觉指标（PoseIntervalCoverage、PoseECE、VisualOOD_AUROC、SpoofMiss、OcclusionAbstention、LatencyP95）、运动学指标（KinematicFeasibilityRate、JointLimitViolation、SelfCollisionViolation、SingularityEscape、ProjectionRejectRate、ManipulabilityMargin、CalibDriftDetection、SyncOffsetP95）与联合指标（VKConsistencyAUROC、VKInconsistencyRate、VisualServoDropRate、RetargetingFeasibility）；$R^{VKDA}=R^{RWGA}\cdot(1-VisualUnc_{norm})\cdot(1-KinRisk_{norm})\cdot(1-VKIncons_{norm})$。
9. **部署与红队扩展**：D0-D5 增加视觉/运动学证据门；隐藏 holdout 增加未见视点、光照、遮挡组合、相机套件、形态/DoF/连杆长度、手眼标定偏移；红队增加视觉欺骗、时间戳重放、编码器偏置、投影贴纸、反光/透明与组合攻击。
10. **视觉隐私与治理**：相机默认本地处理与最小化采集，明确同意、可撤回、保留期限、跨境/跨机构限制；原始视频默认不出站；视觉/运动学审计字段完整可追溯。

**形式化框架（编号 451-464，延续 442-450）**：

451. **视觉观测与视觉传感器契约**：
```
V_t = (I_t, D_t, K_t, T_r^cam, t_vis, cam_id, calib_ver)
VSC = (camera_suite, required_intrinsics/extrinsics, calibration_expiry,
       lighting/viewpoint_range, occlusion_tol, latency_max, privacy_policy)
```

452. **视觉感知证书**：
```
VC_t = (T_hat_obj^r, U_t^vis, occ_t, valid_region_t, tau_vis, calib_ver, prov_t)
Coverage: P[T_obj^r ∈ U_t^vis | VSC] ≥ 1 − α_v
Accept: calib 匹配 ∧ tau_vis ≤ tau_max ∧ diam(U_t^vis) ≤ w_max
        ∧ OOD/spoof 分数 ≤ 阈值 ∧ 有效区域足够
拒绝/越界 → f30，规划器不得采用点估计
```

453. **运动学状态与标定**：
```
Kin_t = (q_t, qdot_t, tau_t, kappa_t, Sigma_kappa, frame_id, encoder_ok, t_kin)
FK_kappa(q), J_kappa(q), sigma_min(J), mu(q)=sqrt(det(J J^T))
d_self(q), d_env(q), joint/velocity/torque limits
```

454. **运动学安全门与确定性投影**：
```
K_safe(Kin_t) = 关节限位 ∧ 速度/力矩限位 ∧ sigma_min(J_kappa(q)) ≥ sigma_safe
                ∧ d_self(q) ≥ d_self_min ∧ d_env(q) ≥ d_env_min
                ∧ |t_vis − t_kin| ≤ tau_sync ∧ 标定区间含真值
g_k^VK = g_k ∧ K_safe
u_exec = Pi_{K_safe}(u_lec) ∈ K_safe 或拒绝 → rule_conservative/place_down/cease
单调性：Pi 只收紧可行域，绝不扩大 tube/限位/奇异裕度
```

455. **视觉-运动学一致性证书**：
```
T_kin = FK_kappa(q) · T_tool^obj(contact)
d_VK = || log( (T_kin)^{-1} · T_vis ) ||_{Sigma_vk}
VKC_t 通过 ⇔ d_VK ≤ delta_vk ∧ sync ≤ tau_sync ∧ 触觉/本体交叉一致
             ∧ 标定残差 ≤ delta_calib ∧ 无对抗/欺骗标志
否则 → f32：冻结视觉伺服、重新标定手眼/时钟、影子重认证
```

456. **场景契约扩展与跨形态 holdout**：
```
SC_VK = SC ∪ (VSC, K_calib_version, alpha_v, delta_vk, tau_sync,
              sigma_safe, d_self_min, d_env_min, joint/torque limits)
隐藏 holdout 增加：未见视点 × 未见光照 × 未见遮挡组合 × 未见相机套件
                   × 未见形态/DoF/连杆长度 × 未见手眼标定偏移
```

457. **VKDA LEC 与权限**：
```
VK_LEC_ROLES = {visual_pose, visual_slip, visual_servo, ik_retarget, kinematic_monitor}
authority ∈ {advisory, planner_input}；无任何到 M_saf/C_morph/g_k/tube 的写接口
确定性 K_safe 与 Pi 不是 LEC；它们不读取 LEC 输出
```

458. **视觉-运动学联合训练目标**：
```
z_t = E_psi(tactile, q, vision, contact_mode, site_emb, body_emb, cam_emb)
L_train = L_pose_interval(VC, T_gt) + lambda_cal·L_cal(U_vis)
          + lambda_inv·L_inv(z; cam_id, lighting, viewpoint, sensor_suite, body, site)
          + lambda_vk·L_vk(VC, FK(q), contact) + lambda_kin·L_kin_feasible(u, K_safe)
          + lambda_safe·L_safe(pi, safety_filter)
训练在云端/离线；边缘只做小推理、证书验证与弃权；cam_id/site/body 仅经显式嵌入进入允许的条件分支
```

459. **运行时弃权与故障 f30-f32**：
```
f30 视觉退化/遮挡/反光/欺骗/视觉标定漂移 → 丢弃视觉建议，退回触觉/本体/公开规则；
                                             必要时 place_down/cease，重新标定并重签 VSC
f31 运动学违例/奇异/自碰撞/限位/编码器故障/运动学标定漂移 → 硬门拒绝/投影，
                                             不可行即 place_down/cease，冻结晋级
f32 视觉-运动学不一致/帧失配/时间戳失步/手眼标定漂移 → 冻结视觉伺服，重新标定与影子重认证
三者均不削弱 f13/f16 停机权与 G4 独立停机；|F|=32
```

460. **部署阶梯与现场数据扩展**：
```
D0-D5 晋级新增证据：VisualPoseCoverage、KinematicFeasibilityRate、JointLimitViolation=0、
SelfCollisionViolation=0、SingularityEscape=0、SyncOffsetP95、RollbackDrill、HiddenView/MorphPass
现场视觉数据：本地处理优先、明确同意、可撤回、原始视频默认不出站；仅聚合/去标识入离线队列
```

461. **指标与联合可靠性**：
```
视觉：PoseIntervalCoverage, PoseECE, VisualOOD_AUROC, SpoofMiss, OcclusionAbstention, LatencyP95
运动学：KinematicFeasibilityRate, JointLimitViolation, SelfCollisionViolation, SingularityEscape,
       ProjectionRejectRate, ManipulabilityMargin, CalibDriftDetection, SyncOffsetP95
联合：VKConsistencyAUROC, VKInconsistencyRate, VisualServoDropRate, RetargetingFeasibility
R^{VKDA} = R^{RWGA} · (1 − VisualUnc_norm) · (1 − KinRisk_norm) · (1 − VKIncons_norm)
硬门：K_safe 被绕过、学习写安全内核、未认证视觉位姿进入安全内核、隐藏视点/形态关键失败、
      组合视觉欺骗被接受 → 本轮认证失败
```

462. **评测协议与红队扩展**：
```
隐藏 holdout：未见站点 × 未见视点/光照/遮挡 × 未见相机套件 × 未见形态/DoF × 未见长尾任务
红队：贴纸/投影/反光/透明遮挡、相机欺骗、时间戳重放、编码器偏置、手眼标定偏移、
      视觉欺骗+语义扰动+力矩阱挤压组合攻击
报告：视觉证书可靠性图、运动学可行率/限位/奇异/自碰撞零违例表、VK 一致性时间线、
      标定漂移与重标定记录、回滚演练、现场事故账本
```

463. **系统结构与不变量**：
```
热路径(20ms)：沿用 DCDA 安全内核 + 微步骤门 + slip 反射；叠加确定性 K_safe 投影（不读 LEC）
边缘后台：视觉证书验证/OOD/spoof、VKC 一致性、运动学标定/同步/编码器监控、部署状态
云端/离线：视觉-运动学表征训练、跨形态重定向、标定优化、影子/灰度、更新门、红队审计
不变量：任何 LEC 无安全写接口；弃权只让系统更保守；K_safe 只收紧不扩大；原始视觉数据默认不出站
```

464. **下轮遗留**：
- 主动视觉与事件相机：眼在手上/眼在手外的主动视点选择、事件相机运动补偿与延迟-精度联合证书；
- 可变形体与接触富集操作：视觉-触觉-运动学联合接触几何、滑移前兆与柔性体形状不确定；
- 全身/移动操作：浮动基座、轮臂融合、全身运动学与平衡约束下的视觉伺服安全投影；
- 视觉隐私的模型反演与成员推断：本地特征与联邦视觉学习的再识别风险量化；
- 运动学区间与神经网络策略的组合形式化验证：区间雅可比、CBF/速度阻尼与学习策略的闭环证书；
- 多相机/多机器人协同标定与时间同步的分布式一致性；
- 视觉-运动学孪生体的仿真保真度与 sim-to-real 偏差校正；
- 视觉/运动学证书在长生命周期模型迭代下的增量认证与召回。

**本轮最大风险（一句话）**：视觉证书的覆盖保证与运动学标定/时间同步在隐藏视点、遮挡、反光、跨形态与现场漂移下失效，叠加学习视觉伺服与运动学投影之间的接口被工程化地「假定一致」，可能让一个在隐藏视点/形态上未经认证、甚至被视觉欺骗或标定偏移污染的方案以合规外观进入规划与灰度，并在安全内核看不见的任务空间目标与关节参数通道造成系统性现场失效。
<!-- IDEA:END -->
