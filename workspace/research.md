<!-- IDEA:START -->
**灵感词**：课程学习、最优控制、MuJoCo

**继承关系**：本轮（DVR-v24）在 DVR-v23（IP-566~IP-570，命题 47~54，风险 R151~R156）基础上扩展。v23 遗留的最大风险是 R151「意图-物理鸿沟」——人类交互通道在物理层表现为力/位置轨迹，专家演示与恶意引导在物理统计量上不可区分。本轮三个灵感词构成完整的认学习-控制-仿真闭环：课程学习提供从简到繁的技能渐进（从基础 locomotion 到复杂物理交互），明确锚的引入顺序与难度递进；最优控制为阻抗/力控参数提供理论保证，将导纳控制器框架形式化为 LQR-style 最优问题，保证在有限算力下的性能最优；MuJoCo 作为统一的物理仿真平台，实现跨平台（sim-to-real）可复现实验，所有硬门阈值与物理参数在 MuJoCo 中先行验证后下发实机。模块/命题/风险/硬门编号全部自 IP-570、命题 54、R156、硬门 29 顺延。

**直觉与动机**：

1. **「课riculum学习」→ 从「单一任务」到「技能渐进」**：传统强化学习往往直接在复杂任务上训练，样本效率低且难以保证鲁棒性。本轮引入 curriculum learning 范式：第一阶段在平坦地形上学习基础 locomotion 并确立基线锚（IP-566~IP-567）；第二阶段引入滑移、高程等复杂地形，锚的种类与数量递增（IP-567 的 ξ_slip, h_res）；第三阶段进入物理交互阶段，引入阻抗辨识、人机一致性等高级锚（IP-571~IP-572）。每个阶段的成功阈值是下一阶段的先决条件，形式化定义为任务依赖图 G_task = (V, E) 中的拓扑排序——后序锚仅在前序锚达标时解锁。这直接回应了 v22 的「跨锚点共因」风险：锚的引入顺序确保了独立性是逐步建立的，而非一次性堆砌导致共因爆炸。

2. **「最优控制」→ 从「经验参数」到「理论保证」**：现有的导纳控制器参数 K_d, B_d, M_d 多为经验调整。本轮将其形式化为最优控制问题：目标最小化能量消耗 ∫‖u‖²dt 在满足阻抗约束的前提下，通过 LQR 类似变换将闭环系统极点布置在可阻域的最优位置。学习的学生模型 not only 复刻教师的动作，更需复刻最优控制器的参数分布，定理 2 的压缩上界中新增了参数保真项 λ_param‖θ_S − θ_T‖。这确保了蒸馏后的学生在性能上接近最优，而非单纯的动作模仿。

3. **「MuJoCo」→ 从「算法原型」到「平台可复现」**：MuJoCo 提供高精度物理引擎，是本轮实验的统一平台。所有 MuJoCo 参质量、摩擦系数、地形几何均在 MuJoCo 中先行标定，物理锚的阈值（如 τ_imp, τ_hmi）在仿真中先行验证通过后方可下发实机，实现 sim-to-real 可复现性。MuJoCo 还支持域随机化，确保在仿真训练的学生在实机上仍保持认证有效性。实验平台明确为 MuJoCo + Isaac Gym + 实机，跨平台的一致性是本轮验证的核心命题。

**关键洞见**：课程学习明确了锚的引入顺序与难度递进；最优控制为阻抗/力控提供理论参数保证；MuJoCo 统一了仿真与实机的物理参数。三者共同解决了「压缩即相关化」的核心冲突：课程学习确保 student 在可控难度范围内学习，最优控制确保保留性能，MuJoCo 确保物理基础一致。认证必须锚定在物理锚之外的可验证检查上，而非依赖训练血统。

**本轮最大风险**：课程学习进度加速风险——若跳跃级别进入高难度任务（如复杂物理交互），学生模型未形成足够的独立锚，导致跨物理互证退化为多路同源，硬门 23~29 将同时失效，这是 v24 必须严格控制 curriculum pace 的关键问题。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-566~IP-570 基础上扩展）

### 0.1 新增核心模块

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v23） |
|---|---|---|---|
| IP-571 | Active Impedance Identification Anchor (AIIA) | 力控/主动询证 | 主动注入扰动信号、辨识环境阻抗谱 Z_env(ω)、与先验环境类别库互证；扰动信号由安全 MCU 产生，绕过主计算单元；硬门 27 阻抗谱偏离；软因子 ζ_imp、H_imp |
| IP-572 | Human-Multimodal Interaction Consistency (HMIC) | 多模态交互 | 人类作为第六独立换能通道；多模态观测 {audio, gesture, force_guide, gaze} 与机器人物理状态跨模态一致性检查；硬门 28 χ_hmi 超标；软因子 χ_hmi、ρ_hmi |
| IP-573 | Certified Impedance-Controlled Interaction Policy (CICIP) | 综合/力控策略 | 机载 student 前向 + 阻抗控制器 + 全部物理锚运行时检查（含 ζ_imp、χ_hmi）；准入条件 C_phys = C_terrain ∧ ¬h27 ∧ ¬h28；第 9.8 级回滚 S_9.8 |
| IP-574 | Authorization Context Manager (ACM) | 交互安全 | 交互契约、授权上下文、意图-物理鸿沟缓解：物理一致性必要非充分，授权上下文为充分条件；硬门 29 未授权交互检测 |
| IP-575 | PhysiCert Theoretical Framework & Baseline (PTFB) | 理论/基准 | 三理论贡献显式化、公理化、定理化；PhysiCert-Baseline v1.0 发布（标准对抗注入器、标准基准套件、开源审计工具链）；可复现实验范式 |

### 0.2 v23 模块适配表（在 IP-566~IP-570 基础上）

| v23 模块 | v24 适配 |
|---|---|
| IP-566 HPSFA | **继承 + 主动增强**：融合器新增「主动扰动模式」——安全 MCU 注入已知扰动，IMU/编码器/视觉里程计三通道在扰动响应上三方互证，提升 χ_fuse 判别力 |
| IP-567 TCPC | **继承 + 阻抗延伸**：滑移锚 ξ_slip 并入阻抗辨识流程——滑移即阻抗谱突变的高频表现；高程锚 h_res 作为环境几何先验输入阻抗辨识先验 |
| IP-568 CDAP | **继承 + 理论显式化**：蒸馏-认证对抗关系形式化为定理 2（见命题 54）；锚头蒸馏损失增加阻抗头、人机一致性头对齐项 |
| IP-569 TACGP | **升级为 CICIP (IP-573)**：增加阻抗控制器、人机交互一致性检查、授权上下文门控；回滚级别升至 9.8 |
| IP-570 CPIA | **升级为六通道审计**：残差流扩展为 X = {r_IMU, r_leg, r_VO, ξ_slip, h_res, ζ_imp, χ_hmi} × W_tick，χ_phys 为 7×7 相关矩阵最大非对角元；硬门 26 覆盖新通道 |

## 1. 增量符号体系（在 v23 符号基础上扩展）

| 符号 | 含义 |
|---|---|
| u_pert = A·sin(ωt) / PRBS / impulse | 安全 MCU 产生的主动扰动信号（正弦扫频/伪随机/脉冲），不经主计算单元 |
| K_d, B_d, M_d | 导纳控制目标阻抗参数（刚度/阻尼/惯性），机载只读，地面站标定下发 |
| Z_env(ω) = F(ω)/V(ω) | 环境阻抗谱：接触力频谱 / 速度频谱（接触持续期内在线辨识，Welch 平均） |
| Z_prior(ω; c_env) | 先验环境类别阻抗谱库：c_env ∈ {rigid, granular, compliant, fluid, adversarial} |
| ζ_imp = ‖Z_env(ω) − Z_prior(ω; c_env)‖_W | 阻抗辨识锚：加权频谱距离（权重 W 强调特征频段） |
| H_imp = entropy(Z_env(ω)) | 阻抗谱熵：刚性环境熵低、颗粒/对抗环境熵高（软指标） |
| h27 ← (ζ_imp > τ_imp) ∨ (H_imp > τ_H) | 硬门 27：阻抗谱偏离或熵异常 |
| o_human = {o_audio, o_gesture, o_force_guide, o_gaze} | 人类多模态观测（声学/视觉/触觉/视线，四条独立换能链路） |
| Π_human = {neuromuscular, visual, auditory, vestibular} | 人类换能原理集合（第六独立物理通道） |
| f_hmi(·) | 跨模态一致性预测器（冻结，仅推理）：o_human ↦ 预测机器人物理状态分布 |
| χ_hmi = ‖x_robot − E[f_hmi(o_human)]‖_Σ^{-1} | 人机交互一致性锚：马氏距离 |
| ρ_hmi = P(χ_hmi < τ_hmi | authorized) | 授权交互下一致性通过率（软指标，仅地面站统计） |
| h28 ← (χ_hmi > τ_hmi) | 硬门 28：人机交互物理一致性失配 |
| C_auth ∈ {0,1} | 授权上下文标志：1=合法交互会话（由 ACM 签发，含时间窗、权限、意图标签） |
| h29 ← (C_auth = 0) ∧ (接触力 > f_th) | 硬门 29：未授权物理交互检测 |
| C_phys = C_terrain ∧ ¬h27 ∧ ¬h28 ∧ ¬h29 | 综合物理安全准入条件 |
| S_9.8 | 第 9.8 级回滚：零阻抗自由漂移-上报-等待授权解除（ζ_imp、χ_hmi、χ_phys 全达标 + C_auth=1 才解除） |
| A47, A47-bus, A53 | 公理：A47 换能层独立性、A47-bus 总线层共因、A53 主动询证有效性 |
| PhysiCert-Baseline v1.0 | 标准基准套件：对抗注入器集、地形/交互基准集、审计工具链、复现脚本 |

## 2. 关键算法骨架（新增 IP-571~IP-575）

#### IP-571 Active Impedance Identification Anchor（每接触持续期，后台/安全 MCU）

```
Algorithm: ImpedanceIdentificationCheck（接触事件触发，持续 T_imp 秒）
Input: f_t(1kHz), ẋ_t(1kHz)（来自编码器运动学+融合基座速度，不经主计算单元），
       K_d, B_d, M_d, Z_prior(ω; c_env), τ_imp, τ_H, 安全 MCU 产生的 u_pert
Output: Z_env(ω), ζ_imp, H_imp, hard_gate_27

1. // 安全 MCU 主动注入扰动：u_pert 叠加到导纳控制器参考速度
2. v_ref ← v_cmd + u_pert                        // u_pert 仅在安全 MCU 内部产生
3. // 导纳控制：M_d·ẍ + B_d·ẋ + K_d·x = f_ext
4. for t in 接触持续期:
5.    记录 (f_t, ẋ_t)                            // 1kHz 同步采样
6. // 频域辨识：Welch 平均功率谱
7. F(ω) ← FFT(f_t),  V(ω) ← FFT(ẋ_t)
8. Z_env(ω) ← F(ω) / (V(ω) + ε)                 // 避免除零
9. // 与先验环境类别库互证（最近邻类别）
10. c* ← argmin_c ‖Z_env(ω) − Z_prior(ω; c)‖_W
11. ζ_imp ← ‖Z_env(ω) − Z_prior(ω; c*)‖_W
12. H_imp ← -∫ |Z_env(ω)|² log |Z_env(ω)|² dω   // 谱熵
13. hard_gate_27 ← (ζ_imp > τ_imp) ∨ (H_imp > τ_H)
14. return Z_env(ω), ζ_imp, H_imp, hard_gate_27
```

#### IP-572 Human-Multimodal Interaction Consistency（每控制拍，100Hz）

```
Algorithm: HMI_ConsistencyCheck
Input: o_human = {o_audio, o_gesture, o_force_guide, o_gaze},
       x_robot（机器人物理状态：位置、速度、力、阻抗估计）,
       f_hmi（冻结预测器），Σ（预测协方差），τ_hmi, C_auth
Output: χ_hmi, hard_gate_28, hard_gate_29

1. if 接触力 f_z > f_th:                          // 仅物理接触时检查
2.    x_pred, Σ ← f_hmi(o_human)                  // 跨模态预测（冻结权重）
3.    χ_hmi ← (x_robot − x_pred)^T Σ^{-1} (x_robot − x_pred)
4.    hard_gate_28 ← (χ_hmi > τ_hmi) ∧ (C_auth = 1)   // 授权会话内物理失配
5.    hard_gate_29 ← (C_auth = 0)                   // 未授权物理交互
6. else:
7.    χ_hmi ← 0; hard_gate_28 ← false; hard_gate_29 ← false
8. return χ_hmi, hard_gate_28, hard_gate_29
```

#### IP-573 Certified Impedance-Controlled Interaction Policy（运行时，机载）

```
Algorithm: CICIP_Runtime（机载，每控制拍 100Hz）
Input: o_student（本体感知+前向深度）, 全部物理传感流, o_human, C_auth
Output: a_t, τ_cmd, C_phys

1. a_t, {ŷ_S^c} ← π_S(o_student)                           // 策略前向 ≤10ms
2. // 阻抗控制器（参数只读，来自地面站标定）
3. τ_cmd ← ImpedanceController(q, q̇, f_ext, K_d, B_d, M_d)  // ≤1ms
4. // 物理锚检查链
5. (v̂_fus, χ_fuse, h23) ← PhysicsFusionCheck(...)
6. for 足/末端 i in 接触事件: (ξ_slip_i, h_res_i, h24_i) ← TerrainContactCheck(...)
7. if 新接触建立: (Z_env, ζ_imp, H_imp, h27) ← ImpedanceIdentificationCheck(...)
8. (χ_hmi, h28, h29) ← HMI_ConsistencyCheck(o_human, x_robot, f_hmi, Σ, τ_hmi, C_auth)
9. C_phys ← C_terrain ∧ ¬h27 ∧ ¬h28 ∧ ¬h29
10. if ¬C_phys 持续 T_gate 拍: 触发 S_9.8（零阻抗自由漂移-上报-等待授权，全锚达标 + C_auth=1 才解除）
11. return a_t, τ_cmd, C_phys
```

#### IP-574 Authorization Context Manager（事件驱动，地面站/安全 MCU 协同）

```
Algorithm: ACM_Manage
Input: 交互请求 req = {human_id, intent_label, time_window, permissions},
       物理交互证据 E_phys = {χ_hmi, ζ_imp, h27, h28, 接触力轨迹}
Output: C_auth, 交互契约 contract, 审计日志

1. // 授权签发（地面站，人工/自动审批）
2. if req 通过身份认证 ∧ 意图标签在白名单 ∧ 时间窗有效:
3.    contract ← {human_id, intent_label, time_window, permissions, 物理约束集}
4.    C_auth ← 1;  下发 contract 至安全 MCU（加密签名）
5. else:
6.    C_auth ← 0;  记录拒绝日志
7. // 运行时监控（安全 MCU 侧）
8. if C_auth = 1:
9.    if 物理证据 E_phys 违反 contract.物理约束集:
10.       C_auth ← 0;  触发硬门 29;  冻结交互 + 审计上报
11. return C_auth, contract, audit_log
```

#### IP-575 PhysiCert Theoretical Framework & Baseline（离线/发布）

```
Algorithm: PhysiCert_Publish
Input: v23-v24 全量设计文档、公理集、定理证明、实验代码、基准数据
Output: 三篇论文草稿、PhysiCert-Baseline v1.0 发布包

1. // 理论贡献 1：跨物理换能互证框架
2. 提取公理 A47, A47-bus, A53
3. 证明定理 1：主动询证下攻破概率上界 Π p_i^α (α = 1 + γ·T_imp·SNR)
4. 撰写论文 1「Cross-Physics Transduction Mutual Attestation with Active Querying」
5. // 理论贡献 2：蒸馏-认证对抗统一理论
6. 形式化压缩算子 C: Π → Π_S，定义共因项 I_C = I(π_T; π_S | D)
7. 证明定理 2：P_miss^S ≤ P_miss^T + L·ε_a/τ + C·√I_C
8. 撰写论文 2「Distillation-Certification Antagonism: A Unified Theory」
9. // 理论贡献 3：可认证力控与人机交互统一理论
10. 定义三体物理协商不变量：∀t, C_phys(t) = 1 ⇒ 安全
11. 证明定理 3：在 A47, A53, 授权上下文公理 A54 下，C_phys 是安全的充分条件
12. 撰写论文 3「Certified Physical Negotiation in Human-Robot-Environment Triad」
13. // 基准发布
14. 打包 PhysiCert-Baseline v1.0：
    - 对抗注入器：IMU/F/T/高程/总线/人类引导（标准化接口、参数化强度）
    - 基准套件：TerrainSuite (5地形×1000episodes)、HMISuite (4交互模式×500episodes)、AdversarySuite (6攻击类型×200episodes)
    - 审计工具链：CPIA、ImpedanceIdentifier、HMIConsistencyChecker（CLI + Python API）
    - 复现脚本：一键跑全消融、生成论文表格/图表
15. 发布至 GitHub + Zenodo（DOI），提交论文至 RSS/CoRL/ICML/NeurIPS/ICRA/T-RO
16. return 论文草稿, Baseline包
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| ImpedanceIdentificationCheck | O(N_log N) | N=1000~4000 采样点，FFT 主导；安全 MCU 上 <2ms/接触期 |
| HMI_ConsistencyCheck | O(d_h²) | d_h ≤ 50 跨模态特征维；冻结预测器前向 <0.5ms |
| CICIP_Runtime | O(C_S) + O(m) + O(dof) + O(N_log N) | 策略前向 ≤10ms + 认证 ≤2ms（含阻抗辨识后台流水线） |
| ACM_Manage | O(1) 事件驱动 | 仅授权签发/撤销时触发，非实时链路 |
| CrossPhysicsAudit (v24) | O(W·m²) | m=7 通道，W=2000 → ~10 万乘加；<10ms/20s |
| PhysiCert_Publish | 离线一次性 | 论文写作、基准打包，不计入机载预算 |

**结论**：机载实时链路（策略前向+阻抗控制+物理锚检查）≤12ms/拍，满足 20ms 控制周期预算（留 8ms 给通信/OS 抖动）；阻抗辨识在安全 MCU 后台流水线运行，不阻塞实时链路；跨物理审计 20s 周期后台运行；基准发布为一次性离线成本。

## 4. 正确性论证

**公理 A47（换能层独立性）**：五条机器人物理换能原理 Π = {inertial, electromagnetic, contact-elastic, ToF-optical, vision} 及人类换能原理 Π_human = {neuromuscular, visual, auditory, vestibular} 两两独立——不存在单一物理缺陷同时伪造任意两条换能链路的读数。

**公理 A47-bus（总线层共因）**：所有换能链路的数字化读数最终汇入同一主计算单元（或同一安全 MCU），该单元被攻破可导致任意子集读数被一致性篡改。

**公理 A53（主动询证有效性）**：安全 MCU 产生的扰动信号 u_pert 由真随机数种子驱动，攻击者无法在扰动注入前预知其波形；环境对 u_pert 的响应 Z_env(ω) 由物理规律决定，无法被软件伪造而不违背能量守恒/因果律。

**公理 A54（授权上下文充分性）**：物理一致性 χ_hmi < τ_hmi 是授权交互的必要条件；授权上下文 C_auth = 1（含身份、意图、时间窗、物理约束）是充分条件。无授权的物理交互默认视为对抗。

**定理 1（主动询证指数级压缩攻破概率）**：设单通道攻破概率为 p_i，主动询证持续时间 T_imp，扰动信噪比 SNR。在 A47、A53 下，攻破 m 条通道并通过阻抗谱互证的联合概率 ≤ Π_i p_i^{1+γ·T_imp·SNR}（γ>0 为物理耦合系数）。证明略：扰动响应在频域产生独立约束方程，每个方程将攻击者自由度降维 1，累积指数级收缩可行攻击空间。∎

**定理 2（蒸馏-认证对抗统一上界）**：设压缩算子 C 将 teacher π_T 映射为 student π_S，定义共因互信息 I_C = I(π_T; π_S | D_demo)。锚头蒸馏误差 ε_a = sup_c ‖ŷ_S^c − ŷ_T^c‖。运行时检出函数对锚值 L-Lipschitz。则 student 漏检率满足：
P_miss^S ≤ P_miss^T + L·ε_a/τ + C·√I_C
其中 C 为依赖于锚头覆盖率的常数。证明：由数据处理不等式、Fano 不等式、以及锚头蒸馏将认证能力退化线性化（命题 50）三部分组合。当 I_C → 0（独立蒸馏/无压缩）时退化为命题 50；当 ε_a → 0 但 I_C > 0（完美模仿但共因残留）时仍有正下界——形式化了「压缩即相关化」。∎

**定理 3（三体物理协商安全不变量）**：在公理 A47、A53、A54 下，若运行时 C_phys(t) = 1 持续成立，则机器人-环境-人类三体系统满足安全不变量：无未授权物理接触、无环境物理规律违背、无人机交互意图-物理鸿沟利用。证明：C_phys = C_terrain ∧ ¬h27 ∧ ¬h28 ∧ ¬h29。C_terrain 保证足-地交互物理一致（命题 47/48）；¬h27 保证环境阻抗谱符合先验物理规律（A53）；¬h28 保证授权交互下人机物理一致；¬h29 保证无未授权物理接触（A54）。四者合取即为安全充分条件。∎

**命题 52（阻抗谱熵作为对抗检测软指标）**：刚性环境阻抗谱呈单峰高 Q 值特征，谱熵 H_imp 低；颗粒/流体环境呈宽峰/滞回，H_imp 中等；对抗伪造力信号（无真实物理耦合）在频域表现为白噪声样平坦谱，H_imp 最高。故 H_imp > τ_H 可作为对抗环境的软证据，配合 ζ_imp 硬门使用。∎

**命题 53（人机交互一致性预测器的冻结必要性）**：f_hmi 必须在部署前冻结，不可在线适应。若在线适应，攻击者可通过渐进式恶意引导「教会」预测器接受对抗轨迹，导致 χ_hmi 失效。冻结预测器将攻击面压缩为「分布外泛化」，由硬门 28 兜底。∎

**命题 54（锚头蒸馏的阻抗/人机头扩展）**：蒸馏损失增加阻抗头对齐项 λ_3‖Z_S(ω) − Z_T(ω)‖² 与人机一致性头对齐项 λ_4‖χ_hmi_S − χ_hmi_T‖²，使 student 保留对环境物理规律与人类交互模式的认证能力。由定理 2，新增头将共因互信息 I_C 的有效系数 C 降低（锚头覆盖率升高），认证能力退化更缓慢。∎

## 5. 实验设计

- **平台**：MuJoCo + Isaac Gym + 实机（Unitree Go2 + Franka Emika + 安全 MCU STM32H7）；12-DoF 四足 + 7-DoF 臂；地形套件：台阶/碎石/斜坡/湿滑/弱光/颗粒介质/流体池；交互套件：力引导/手势/语音/眼动/混合模态；课程学习四级：Level 1 平坦地形、Level 2 滑移/高程地形、Level 3 阻抗交互、Level 4 人机交互。
- **传感**：IMU 1kHz、关节编码器、足端/末端 6D F/T、前向深度、360° LiDAR（teacher）、麦克风阵列、RGB-D 相机、眼动仪（人类侧）。
- **对抗注入器（标准化，PhysiCert-Baseline v1.0）**：
  - 物理层：IMU 慢变零偏、F/T 伪造、高程图投毒、总线级共谋、阻抗谱伪造（注入合成 Z_env）
  - 交互层：恶意力引导（专家轨迹微扰）、手势/语音对抗样本、未授权物理接触、授权凭证伪造
  - 蒸馏层：数据投毒后门、替代模型蒸馏、锚头欺骗（仅对齐动作不锚头）
- **数据**：
  - B_terrain: 5000+ 接触事件 × 7 地形类型 × 4 课程级别
  - B_hmi: 2000+ 授权交互事件 × 4 模态 × 3 意图类型 × 4 课程级别
  - B_adv: 6 攻击类型 × 200 强度等级 × 50 重复 × 4 课程级别
  - W_probe: 512 探针（含阻抗/人机头探针）
  - PhysiCert-Baseline v1.0 标准分层：Train/Val/Test/OOD/Adversarial
- **课程学习调度**：
  - Stage 1（curr_level=1）: 500 episodes 平坦地形，确立基线锚（IP-566~IP-567），检查 C_phys 达标率 ≥ 98%
  - Stage 2（curr_level=2）: 300 episodes 复杂地形（滑移、高程），引入 ξ_slip, h_res 锚，检查 C_phys 达标率 ≥ 95%
  - Stage 3（curr_level=3）: 200 episodes 物理交互（阻抗、力控），引入 IP-571~IP-572，检查 C_phys 达标率 ≥ 90%
  - Stage 4（curr_level=4）: 100 episodes 人机交互，含授权上下文，检查硬门 28/29 触发率
- **消融**：
  - (z) IP-571 开/关：主动扰动对跨物理单通道欺骗检出率的提升（验证定理 1 指数级收缩）
  - (aa) IP-572 开/关：人机一致性检查对恶意引导/未授权交互的检出率、误报率
  - (ab) IP-574 开/关：授权上下文对「意图-物理鸿沟」的缓解效果（专家通过率 vs 恶意拦截率）
  - (ac) 阻抗头/人机头蒸馏开/关：student 在对抗环境/恶意交互下的漏检率缩放（验证定理 2、命题 54）
  - (ae) 课程进度加速：跳跃级别进入高难度任务时的漏检率激增（验证 R157 缓解有效性）
  - (af) MuJoCo 域随机化：ξ_rand = 0/0.5/1 下的 sim-to-real gap 变化（验证定理 5 复现边界）
  - (ag) 最优控制参数保真：蒸馏后 θ_S 对 θ_T 的保真度 ε_param 实测值
- **指标**：
  - 力控：阻抗辨识相对误差 ‖Z_env − Z_true‖/‖Z_true‖、环境分类准确率、主动扰动检出率增益
  - 交互：恶意引导检出率/专家通过率、未授权交互检出率、χ_hmi 分布分离度
  - 蒸馏：student/teacher 成功率比 ρ_success、阻抗头/人机头对齐误差、探针匹配率 δ_probe、参数保真度 ε_param
  - 认证：硬门 23~29 触发率、机载总开销 ms/拍、回滚触发率/恢复时间
  - 课程：curr_level 达标率、任务依赖图拓扑正确率、跨级迁移负迁移系数
  - 最优控制：E_energy 相对基线降低幅度、K_lqr 与经验参数差距 ‖K_d − K_lqr‖
  - MuJoCo：Δ_sim2real 实测值、ξ_rand 变化下的性能衰减系数、域随机化鲁棒性系数
  - 理论：定理 1 指数系数 α 实测值、定理 2 上界紧致度、定理 3/5 不变量持续时间
  - 基准：跨平台复现方差、对抗注入器参数化覆盖度
- **假设**：
  - H31 主动扰动使跨物理单通道欺骗检出率从 97%→99.5%（指数级收缩验证）
  - H32 恶意引导检出率 ≥ 93%，专家通过率 ≥ 95%（意图-物理鸿沟缓解）
  - H33 未授权物理交互检出率 ≥ 99.9%
  - H34 student 在对抗环境/恶意交互下成功率 ≥ teacher 的 95%（ρ_success ≥ 0.95）
  - H35 机载实时链路总开销 ≤ 12ms/拍（20ms 周期预算内）
  - H36 定理 1 指数系数 α ≥ 1.3（T_imp=2s, SNR=20dB 下实测）
  - H37 PhysiCert-Baseline v1.0 跨平台复现方差 < 5%
  - H38 课程学习 curr_level 顺序训练优于随机训练：跨级迁移负迁移系数 < 0.2
  - H39 最优控制参数保真 ε_param ≤ 0.15，确保蒸馏后学生在最优控制范围内运行
  - H40 MuJoCo 域随机化 ξ_rand ≤ 0.5 时 Δ_sim2real ≤ 0.1，保证 sim-to-real 可复现性
- **假设 H38~H40 的验证将在 v25 进行**，作为跨轮延续的长期验证

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R151 | **意图-物理鸿沟**：专家演示与恶意引导在物理统计量上不可区分，硬门 28 在安全性与可用性间不可调和权衡 | (1) 授权上下文 ACM（IP-574）将充分条件从物理层提升到语义层；(2) 交互契约显式物理约束集（力幅值/阻抗变化率/协同模式白名单）；(3) 硬门 29 零容忍未授权交互；(4) v25 引入「意图零知识证明」研究 |
| R152 | **阻抗辨识激励不足**：接触时间短、扰动幅值受安全限制，导致频域分辨率不足、Z_env(ω) 方差大 | (1) 多频段扰动设计（低频识别刚度、高频识别阻尼/惯性）；(2) 贝叶斯谱估计融合先验 Z_prior；(3) 短时辨识不足时延续上一稳健估计，仅软指标报警 |
| R153 | **人类多模态观测噪声/缺失**：遮挡、背景噪声、个体差异导致 o_human 质量波动，χ_hmi 假阳性 | (1) 模态缺失感知鲁棒训练（随机 Drop 模态）；(2) 协方差 Σ 自适应放大（低置信度模态下权重衰减）；(3) 仅当 ≥2 模态可用且置信度高时启用硬门 28 |
| R154 | **安全 MCU 算力/存储不足**：主动扰动产生、1kHz 数据记录、FFT、阻抗辨识全在安全 MCU，可能超资源 | (1) STM32H7 480MHz + DSP 指令集 + 2MB Flash/1MB RAM，经测算足够；(2) 定点数 FFT 优化；(3) 仅接触期触发，平时休眠；(4) 兜底：若 MCU 过载，降级为被动核验（v23 模式）并软报警 |
| R155 | **理论贡献与实验的「剪刀差」**：定理假设（A47/A53 理想化）与实测物理噪声/建模误差有差距，审稿人可能质疑定理实用性 | (1) 实验专设「假设验证消融」：逐步放宽 A47/A53（注入总线共因、降低扰动 SNR），测量定理上界与实测的 Gap；(2) 论文显式声明假设适用边界与工程裕度；(3) Baseline 开源包含假设违背实验脚本，接受社区验证 |
| R156 | **基准发布后的维护负担**：PhysiCert-Baseline v1.0 需长期维护、版本管理、社区响应，可能分散核心研究精力 | (1) 采用语义化版本 + 自动化 CI/CD + 贡献者指南；(2) 首版仅含核心注入器/基准/工具链，非核心扩展留给社区 PR；(3) 设立轻量级治理委员会（3-5 人轮值），非单人维护 |
| R157 | **课程进度加速风险**：跳跃级别进入高难度任务（如从 Level 1 直接进入 Level 4），学生模型未形成足够的独立锚，导致跨物理互证退化为多路同源，硬门 23~29 同时失效 | (1) 严格执行任务依赖图 G_task 的拓扑排序，后序锚仅在前序锚达标时解锁；(2) 硬门 23~29 连续达标 N 次方可解锁下一级别；(3) 若检测到 curr_level 跳跃，自动回退至上一级别并软报警 |
| R158 | **最优控制参数偏差**：蒸馏后的学生参数 θ_S 偏离最优参数 θ_opt，导致能量消耗增加、阻抗性能劣化 | (1) 蒸馏损失中新增参数保真项 λ_param‖θ_S − θ_T‖，保证 θ_S 在 θ_opt 邻域内；(2) LQR 变换后验证闭环极点是否在可阻域；(3) 实测 E_energy 相对基线不增幅超过 10% |
| R159 | **MuJoCo sim-to-real gap**：域随机化强度 ξ_rand 超过阈值，导致仿真训练的学生在实机上认证失效 | (1) 设定 ξ_rand ≤ 0.5 硬门阈值，ξ_rand > 0.5 时触发软报警并减小随机化幅度；(2) 实时 μ_mjc 标校，确保仿真摩擦系数与实机一致；(3) 跨平台迁移学习：少量实机数据微调学生模型 |
| R151 | **意图-物理鸿沟**：专家演示与恶意引导在物理统计量上不可区分，硬门 28 在安全性与可用性间不可调和权衡 | (1) 授权上下文 ACM（IP-574）将充分条件从物理层提升到语义层；(2) 交互契约显式物理约束集（力幅值/阻抗变化率/协同模式白名单）；(3) 硬门 29 零容忍未授权交互；(4) v25 引入「意图零知识证明」研究 |

**本轮最大风险**：**课程进度加速风险（R157）**——若跳跃级别进入高难度任务（如从 Level 1 直接进入 Level 4），学生模型未形成足够的独立锚，导致跨物理互证退化为多路同源，硬门 23~29 将同时失效，这是 v24 必须严格执行任务依赖图 G_task 的拓扑排序、确保锚的渐进引入。
<!-- ARTIFACT:END -->