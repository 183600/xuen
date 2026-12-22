# SLAM-ROBUST: Spatial-Linguistic-Adaptive Multi-modal Mapping with Instance-aware Collision Avoidance for Online Robust Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL 全部符号 ($\mathcal M^{sem}_t, R_\omega, T_t, \gamma_{reg}, \epsilon_{reg}, \mathbf q^{map}_t, \omega_m, \tau_{reg}, \tau_{map}, \Delta_{sim2real}, F_\Theta, \mathbf c^{vla,map}_t, \mathcal L_{QUASAR}, A_t, \epsilon_\psi, W, \Phi_{safe}, \lambda_g, K_d, \epsilon_{\psi'}^{1st}, A^{safe}_t, d_{safe}, \delta, \tau_{xl}, d_{kws}, \pi_t, \mathcal Q_{\theta,\pi_t}, \eta_t, \hat\epsilon_{quant}, \omega_{plan}$ 等不变），新增：

| 符号 | 解释 |
|---|---|
| $\mathcal I_t = \{(\tilde p_{t,k}, m_{t,k}, c_{t,k})\}_{k=1}^{K_t}$ | 实例分割：像素坐标、掩码、类别 |
| $\mathcal T^{inst}$ | 实例类别到 VLA token 空间的映射函数 |
| $\mathcal P_{safe,t} = \{ (p_j, d^{inst}_j, m_j) \}_{j\in\mathcal I}$ | 像素-3D 投影后的安全点云 |
| $\mathcal S^{SLAM}_t=(\mu_t, \Sigma_t)$ | 同步SLAM卡尔曼状态与协方差 |
| $\gamma_{SLAM,t}$ | SLAM置信度 |
| $\chi_t = \mathbf{1}\big[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma\big]$ | 全局一致性检验指示位 |
| $\Phi_{pixel}$ | 像素级碰撞势 |
| $\Phi_{geom}$ | 几何碰撞势 |
| $\Phi_{global}$ | 全局一致碰撞势 |
| $\omega_{pixel}(t), \omega_{geom}(t), \omega_{global}(t)$ | 三层碰撞势权重 |
| $\mathcal B^{dyn}_t = \{ (b_k, v_k, \tau_k) \}$ | 动态障碍物集合 |
| $\mathrm{Verify}_{inst}(A)$ | 实例冲突验证器 |
| $G_{SLAM}$ | SLAM 降级模式 |
| $\mathrm{mAP}_{inst}$ | 实例分割均场平均精度 |
| $\tau_c, \tau_{mAP}$ | 实例置信度阈值、mAP阈值 |
| $\mathcal L_{slam}, \mathcal L_{inst}, \mathcal L_{sync-consist}$ | SLAM损失、实例分割损失、同步一致性损失 |

### 0.2 算法步骤

**算法 1：SLAM-ROBUST 离线训练**
```
输入：已训练 QUASAR-ROL 快系统、实例分割模型 M_{inst}, SLAM 特征提取网络 F_{slam},
      同步数据集 D_{sync}(包含 RGB、LiDAR、里程计、全局 poses), 延迟/内存预算
输出：$\theta_{inst}^*, F_{slam}^*, \mathcal T^{inst}, \lambda_{pixel}, \lambda_{geom}, \lambda_{global}, G_{slam}$

1. 实例分割-语义桥接训练：
   - 在公共语义实例数据集 COCO-LVIS 上训练 M_{inst}；
   - 同步学习 $\mathcal T^{inst}: Y_{inst}\to T_{VLA}$，使实例类别可通过 VLA token 被查询。

2. 同步SLAM特征对齐：
   - 冻结 M_{inst}$ 与 VLA 骨干；
   - 训练 $F_{slam}$ 将里程计轨迹 $\xi_{odo}$ 与 SLAM 位姿 $\mu_{slam}$ 在全局 pose 上对齐；
   - 损失 $\mathcal L_{sync} = \|\mu_{slam} - \hat\mu_{global}\|^2 + \beta Var(\mu)$。

3. 三层碰撞势权重学习：
   - 收集轨迹数据，在每个时间步标记 $\Phi_{pixel}, \Phi_{geom}, \Phi_{global}$；
   - 通过梯度下降学习 $\lambda_p, \lambda_g, \lambda_s$ 使得 $\Phi_{safe}$ 在人类演示的碰撞回避轨迹上尽量小。

4. 降级策略校准：
   - 在 OOD 场景仿真中注入实例漂移、SLAM 抖动；
   - 收集 $\chi_t=1$ 时的正确降级决策，学习 $G_{slam}$ 模式（仅传感器距离 + 低速缓行）。

5. 实例-同步共形校准：
   - 构造 $s_i^{(\pi,inst)} = \ell_{task} + \kappa\epsilon_{quant} + \beta(1-\mathrm{mAP})$；
   - 计算阈值 $\hat q_{1-\delta}^{(\pi,inst)}$ 保证像素级碰撞检测覆盖。
```

**算法 2：SLAM-ROBUST 在线执行（推理）**
```
输入：$(o_t, E_t, p_t, PC_t, \mathcal I_t, \mu_t, \Sigma_t, \mathcal M^{sem}_{t-1}, A_{t-1}, A^{safe}_t, u^{cmd}_t, goal_t)$
1. 实例分割与像素碰撞：
   - $\mathcal I_t = M_{inst}(o_t)$ → 像素/类别/掩码；
   - $\mathcal P_{safe,t} = \mathrm{Project}(\mathcal I_t, PC_t, \mathcal M^{sem}_{t-1})$；
   - $\mathrm{collision}_{pixel} = \mathrm{any}(d^{inst}_j < d_{safe} \land m_j=1)$；
   - 若 $\mathrm{collision}_{pixel}$，局部避让 $\to \text{执行 } A_{avoid} = \text{rotate}_{yaw}(\pm 30^\circ) + \text{forward}(0.2m)$。

2. 同步SLAM 一致性检验：
   - $\gamma_{SLAM,t} = 1 - \mathrm{tr}(\Sigma_t)/\mathrm{tr}(\Sigma_0)$；
   - $\chi_t = \mathbf{1}[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma]$；
   - 若 $\chi_t=1$，进入 $G_{SLAM}$；$\gamma_{SLAM,t}$ 进入 $q_t$。

3. 实例-语义联合写图：
   - 若 $c_{inst}>\tau_c$ 且 $d^{inst}<d_{safe}$：
     - 写入 $\mathcal B^{dyn}_t$；
     - $\mathcal M^{sem}_t$ 标记体素为「动态」；
   - SLAM 置信度低时暂停写入。

4. 质量向量统一：
   - $\omega_{pixel}(t) = \min(\gamma_{SLAM,t}, \gamma_{reg}, 1-\hat\epsilon_{quant})$；
   - $\omega_{geom}(t) = \gamma_{reg}\bar c_{map}$；
   - $\omega_{global}(t) = \gamma_{SLAM,t}$；
   - $\Phi_{safe} = \lambda_p \omega_{pixel}\Phi_{pixel} + \lambda_g \omega_{geom}\Phi_{geom} + \lambda_s \omega_{global}\Phi_{global}$。

5. 事件触发判断（继承 QUASAR-ROL）：
   - $\Gamma = \mathbf{1}[\chi_t=1] + \mathbf{1}[\mathrm{mAP}_{inst}<\tau_{mAP}] + \mathbf{1}[|\gamma_{SLAM}-\gamma_{prev}|>\Delta_\gamma]$；
   - 若 $\Gamma=1$，切换至 $\pi^+$ 或 $G_{SLAM}$。

6. 实例冲突验证（级联延伸）：
   - $Verify_{inst}(A_t^lo)$ 检查计划是否与 $\mathcal P_{safe,t}$ 交叉；
   - 若交叉且 $\omega_{pixel}>\tau_{pixel}$，返回「升级」或「拒绝」。

7. 降级执行：
   - 若 $G_{SLAM}$ 或 $G_{2}$：仅依赖传感器距离 $d_j$；
   - 执行 $A = \arg\min_A \Phi_{safe}$（局部寻优）。

8. 规划-执行闭环：
   - 继承 QUASAR-ROL 的扩散条件 $\mathbf c^{vla,map,plan}_t = F_\Theta(V_t, q_t^{map}, c_t^{plan})$；
   - $\Phi_{safe}$ 注入 $\lambda_p \Phi_{pixel}$ 项；
   - 采样 $A_t$，终端验证，若 $\mathrm{mAP}_{inst}$ 持续下降，切换至 $G_{SLAM}$。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 实例分割 M_{inst} | $O(HW)$ | $O(HWK)$ | YOLOv8 s: ~30ms@640×640 |
| 像素-3D 投影 | $O(N_{pix})$ | $O(N_{pix})$ | $N_{pix}\approx K_t \cdot \mathrm{avg\_mask\_area}$ |
| SLAM 状态更新 | $O(N_{feat}^2)$ | $O(N_{feat}^2)$ | ORB-SLAM3，$N_{feat}\approx 1000$ |
| 全局一致检验 | $O(1)$ | $O(1)$ | 仅协方差矩阵迹计算 |
| 三层碰撞势 | $O(K_{plan} \cdot N_{collision})$ | $O(N_{collision})$ | $N_{collision}$ 为障碍体素数 |
| 全链路 | $O(T_{inst} + T_{SLAM} + T_{QUASAR})$ | 同 QUASAR-ROL | 并行架构：实例+SLAM 可提前计算 |

### 0.4 正确性论证

**引理 12（像素碰撞充分性）**：
若 $\mathrm{collision}_{pixel}=1$，则存在像素 $(\tilde p, m=1)$ 满足 $\|\pi_{depth}^{-1}(\tilde p) - \text{robot}\| < d_{safe}$，其中 $\pi_{depth}^{-1}$ 为深度反投影。

**证明**：像素碰撞定义即为存在掩码像素在其深度估计下落在安全距离内；反投影给出该点 3D 坐标；距离机器人原点即为碰撞判定。

**引理 13（SLAM 一致性保护）**：
若 $\chi_t=0$，则 $\|\mu_t - \hat\mu_{map,t}\| \le \tau_{SLAM}$ 与 $\mathrm{tr}(\Sigma_t) \le \tau_\Sigma$ 同时成立；从而 SLAM 位姿在全局地图上「可信」。

**证明**：$\chi_t$ 为否定形式，直接由定义得到。

**引理 14（时空碰撞势上界）**：
设所有子势 $\Phi_{\cdot}\in[0,1]$，则 $\Phi_{safe} \le \lambda_p + \lambda_g + \lambda_s$。

**证明**：线性组合的上界由系数与单位范围变换得到。

**定理 5（SLAM-ROBUST 安全降级）**：
在 $G_{SLAM}$ 模式下，执行不安全动作概率 $\Pr[\text{unsafe}] \le \Pr[\text{传感器漏测}]$。

**证明**：$G_{SLAM}$ 禁用全局 SLAM/语义图约束，仅保留局部传感器距离 $d_j$；若传感器漏测，理论上无法检测到碰撞；但 $G_{SLAM}$ 启动后速度下降 $\to$ 碰撞惩罚增大，从而 $\Pr[\text{unsafe}]$ 被局部传感器覆盖概率上界控制。

### 0.5 算法设计细节

**实例分割模块**：
- 采用 YOLOv8-s 或 MobileNetV3- segmentation，FP16/INT8 量化；
- 输出 RLE 掩码 → 像素坐标 $\tilde p_{t,k}$ → 投影到 3D；
- 实例类别通过 $\mathcal T^{inst}$ 映射到 VLA token，实现「实例语义桥接」。

**同步SLAM模块**：
- 选用 ORB-SLAM3 或 RTAB-Map，输出 $\mu_t, \Sigma_t$；
- 与 QUASAR-ROL 的点云配准 $T_t$ 进行一致性对齐；
- $\gamma_{SLAM,t}$ 作为「全局置信度」输入 $q_t$。

**三层碰撞检测**：
- $\Phi_{pixel}$：响应最快（30-50ms），权重随 $\min(\gamma_{SLAM}, \gamma_{reg})$ 动态调节；
- $\Phi_{geom}$：继承 SENSE-ROL，依赖点云与语义图，延迟 ~100ms；
- $\Phi_{global}$：最慢（SLAM 10Hz），仅在 $\gamma_{SLAM}$ 较高时发挥主导。

**降级策略**：
- $G_{SLAM}$：SLAM 置信度低 $\lor$ 全局不一致；
- 仅保留 $d_{safe}$ 缓冲 + 低速缓行；
- 缓解器：平滑目标速度 $v_{cmd} = \alpha v_{target} + (1-\alpha) v_{safe}$。

### 0.6 联合损失

$$
\mathcal L_{SLAM-ROBUST} = \mathcal L_{QUASAR} + \lambda_{slam}\mathcal L_{slam} + \lambda_{inst}\mathcal L_{inst} + \lambda_{sync}\mathcal L_{sync-consist} + \lambda_{coll}\mathcal L_{coll-balance}
$$

- $\mathcal L_{QUASAR}$：QUASAR-ROL 全部损失
- $\mathcal L_{slam} = \|\mu_t - \hat\mu_{global}\|^2 + \beta Var(\mu)$：SLAM 位姿对齐
- $\mathcal L_{inst}$：实例分割与 VLA token 对齐的跨模态对齐损失
- $\mathcal L_{sync-consist}$：同步一致性，约束 SLAM 位姿与配准位姿协方差
- $\mathcal L_{coll-balance} = \sum_t (\lambda_p+\lambda_g+\lambda_s - 1)^2$：归一化约束

### 0.7 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│ 多语言语音/指令 u^{cmd} ─→ [KWS 旁路] ─→ 安全旁路（最高优先级）      │
├─────────────────────────────────────────────────────────────────────┤
│ RGB 图像 o_t ─→ [实例分割 M_inst] ─→ ℐ_t ─→ 投影 ℙ_safe,t ─→ 碰撞Φ_pixel│
│    │                      │           │        │                       │
│    │                      ↓          │        ↓                       │
│    │            ┌───── [SLAM F_slam] ── μ_t,Σ_t ── γ_SLAM,t       │
│    │   LiDAR PC_t│                      │                             │
│    └─→ [配准 R_ω] ─→ T_t,γ_reg,ε_reg ───┴───────────────────────────┘
│                       │                                             │
│                       ↓ → [语义图更新 ℳ_sem,t] → [地图查询 q_t_map] │
│ 事件 E_t / 帧 o_t / 本体 p_t ─→ [快系统 VLA+LoRA] ←───────────────┘
│                            │
│          ┌─────────────────┼─────────────────┐
│          │                 ↓                 │
│          │      [慢系统触发调度 Γ] ←─────────┘
│          │                 │
│          ↓                 ↓
│   [量化 MLLM Q_θ,π_t] ─→ ℳ_t^plan 结构化计划
│          │                 │
│          ↓                 ↓
│   [Verify + h_ξ] ─→ 接受/升级/拒绝 ──→ ℳ_t^plan ✓
│          │
│          ↓
│   [实例冲突 Verify_inst] ─→ 拒绝则回退
│          │
│          ↓
│   ω_pixel, ω_geom, ω_global → Φ_safe = λ_p·ω_p·Φ_pixel + λ_g·ω_g·Φ_geom + λ_s·ω_s·Φ_global
│          │
│          ↓
│   [扩散去噪 + 共形验证] ─→ A_t → [双速率执行] → 执行器
│          │
│          ↓
│   G_SLAM/G2/G4/安全旁路 ─→ 降级执行
└─────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def slam_robust_offline_training(quasar_models, inst_model, slam_feature,
                                 sync_dataset, calib_sets,
                                 lambda_bounds=(0.3, 0.5, 0.3)):
    reg_net, vlm, lora, err_head, plan_encoder, verifier = quasar_models
    semantic_head = init_open_vocab_semantic_head()

    # 1. 实例分割-VLA 语义桥接
    inst_model = train_instance_model(inst_model, D_coco_lvis)
    token_map = learn_token_bridge(inst_model, vlm.token_vocab)

    # 2. SLAM 同步一致性
    gamma_slam_history = []
    for batch in sync_dataset:
        mu_slam, Sigma_slam = slam_feature(batch.odometry, batch.lidar)
        mu_global = batch.global_pose
        loss_sl = torch.norm(mu_slam - mu_global)**2 + beta * torch.trace(Sigma_slam)
        loss_sl.backward(); optimizer_sl.step()
        gamma_slam_history.append(1 - torch.trace(Sigma_slam))
    
    # 3. 碰撞势权重学习
    for epoch in range(50):
        for traj, labels in collision_dataset:
            phi_pixel = compute_phi_pixel(traj.instances, traj.depth)
            phi_geom = compute_phi_geom(traj.pc_map)
            phi_global = compute_phi_global(traj.slam_state, traj.map)
            loss_coll = collision_loss(lambda_bounds, phi_pixel, phi_geom, phi_global)
            loss_coll.backward(); optimizer_lambda.step()

    # 4. 降级策略 G_SLAM 训练
    G_slam = train_degradation_policy(verifier, slam_model, collision_dataset)
    
    # 5. 实例-同步共形校准
    tau_q_inst = {}
    for delta in [0.01, 0.05]:
        scores = [compute_task_loss(inst_model(x), y) + kappa_err * err_head(x)
                  for (x, y) in calib_sets['instance']]
        tau_q_inst[delta] = conformal_quantile(scores, delta)

    return (inst_model, token_map, slam_feature, verifier, G_slam,
            lambda_bounds, tau_q_inst, semantic_head)
```

### 0.9 在线执行伪代码

```python
def slam_robust_online_step(obs, pc, u_cmd, goal, state):
    # 1. KWS 安全旁路
    if fuzzy_kws_match(u_cmd, KWS[conservative_lang(ell_hat, conf_lid)]):
        return safety_bypass()
    
    # 2. 实例分割
    instances = inst_model(obs.rgb)
    p_safe = project_instances_to_3d(instances, pc, state.M_sem)
    collision_pixel = any(d < d_safe and m == 1 for (_, d, m) in p_safe)
    if collision_pixel:
        return local_avoidance_action(p_safe)
    
    # 3. SLAM 一致性
    mu_slam, Sigma_slam = slam_feature(obs.odometry, pc)
    gamma_slam = 1 - tr(Sigma_slam) / tr(Sigma_slam_init)
    chi = (norm(mu_slam - estimate_map_pose(state.M_sem)) > tau_SLAM 
           or tr(Sigma_slam) > tau_Sigma)
    if chi:
        state.degrade("G_SLAM")
    state.gamma_slam = gamma_slam
    
    # 4. 动态写图
    if instances.confidence > tau_c:
        for inst in instances:
            if inst.depth < d_safe:
                state.M_sem = update_dynamic_voxel(state.M_sem, inst)
    
    # 5. 质量向量
    omega_pixel = min(gamma_slam, state.gamma_reg, 1 - state.eps_quant)
    omega_geom = state.gamma_reg * state.M_sem.avg_confidence()
    omega_global = gamma_slam
    phi_safe = (lam_p * omega_pixel * phi_pixel(p_safe) +
                lam_g * omega_geom * phi_geom(pc, state.M_sem) +
                lam_s * omega_global * phi_global(mu_slam, Sigma_slam))
    
    # 6. 触发判断
    mAP = compute_mAP(instances)
    Gamma = int(chi) + int(mAP < tau_mAP) + int(abs(gamma_slam - state.gamma_slam) > Delta_gamma)
    if Gamma:
        state.request_precision_escalate()
        if state.consecutive_rejects >= K_ESCALATE:
            state.degrade("G_SLAM")
    
    # 7. 继承 QUASAR-ROL
    q_vec = (state.sensor_quality, state.gamma_reg, state.M_sem.confidence,
             1 - state.eps_quant, state.gamma_slam, omega_pixel)
    q_bar = min(q_vec)
    
    if state.g == "G_SLAM":
        return safe_motion_primitive()  # 缓慢前进 + 保持距离
    
    # 8. 完整 QUASAR-ROL 流程
    return quasar_rol_full_step(obs, pc, u_cmd, goal, state, phi_safe=phi_safe)
```

### 0.10 实验设计

**消融实验**：
| 变体 | 实例分割 | SLAM | 语义图 | QUASAR-ROL | 预期效果 |
|---|---|---|---|---|---|
| S0 | 否 | 否 | 是 | 否 | 仅 QUASAR-ROL 基线 |
| S1 | 是 | 否 | 是 | 否 | 像素碰撞提升动态场景安全 |
| S2 | 否 | 是 | 是 | 否 | SLAM 全局一致性提升 |
| S3 (SLAM-ROBUST) | 全 | 全 | 全 | 全 | 三层合力，仿真/真实最优 |

**评估指标**：
1. 碰撞率：人均行走距离 < 0.5m 碰撞次数
2. 实例mAP：COCO style 评估
3. SLAM 位姿 RMSE：与 Ground Truth 位姿误差
4. 任务成功率：在人员密集/动态物体环境下的指令完成率
5. 延迟分布：$T_{pixel}, T_{SLAM}, T_{total}$
6. 真实部署能耗：Joules/step

**实验协议**：
- 仿真： Isaac Gym + Habitat-Matterport3D 动态场景，注入 5-20 人行走
- 真机：两台 Boston Dynamics Spot，室内办公场所，行人自然活动
- 统计：10 种子 × 50 episodes，95% CI，Wilcoxon 检验

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 实例-帧错位 | 实例分割 30fps，SLAM 10fps，导致过时障碍 | 同步缓冲队列，时延补偿 | 极端场景下仍会漂移 |
| SLAM 假阴性 | 动态物体被 SLAM 当成地面/墙壁 | 动态目标剔除、RANSAC 过滤 | 纹理稀缺场景 |
| 量化误差放大 | 像素深度估计误差 → 误判 | 双目/立体深度校准、保守 d_safe | 单目+深度图噪声 |
| 三层权重不收敛 | 训练不收敛导致 Φ 失衡 | 权重正则化、在线自适应调节 | 部署环境与训练不符 |

**当前方案最大风险**：实例分割与同步SLAM的时序错位（比如实例分割是30fps、SLAM是10fps），可能导致「全局认为安全、局部危险」的误判；若此时量化误差又高，QUASAR-ROL 的精度升级也可能因延迟被迫使用保守的 G4 基元，长此以往削弱任务完成能力；必需在硬件上实现「实例→SLAM→地图」的「零拷贝同步通道」，确保时序一致。