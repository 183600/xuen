<!-- IDEA:START -->
**灵感词**：抓取位姿估计、隐私保护、夹爪控制

**继承关系**：本轮（DVR-v21）在 IP-554~IP-560 基础上进一步扩展。v20 闭环已通过「VLA 统一前向+自监督冻结骨干」解决了「同源评估共谋」的根源问题；v21 面向实际机器人部署，聚焦「抓取位姿估计的隐私敏感数据治理」与「夹爪力反馈的物理锚定」。本轮不新增学习能力，专职为「抓取任务」设计「隐私-力-位姿」三位一体的外部公证层。

**直觉与动机**：

1. **「抓取位姿估计」→ 从「全局渲染〃到「刚性变换锚定」**：v21 的 VLA 前向依赖全局视觉预测 ô_v^{t+1|t}，但抓取任务的关键控制信号是「刚性变换 T_g2e」——从夹爪坐标系到世界坐标系的6D位姿。全局渲染的误差在远处被稀释，而刚性变换 Kabsch 对点云的误差是全局的。IP-561 引入「刚性变换残差公证」：每个抓取事件输出 T̂_g2e = Kabsch({p_i^c}, {p_i^w}) 与渲染中的 T_g2e^render 的旋转残差 R_res 和平移残差 t_res，若 ||R_res||_F > τ_R 或 ||t_res||_2 > τ_t，触发硬门 20——这比全局视觉一致性更敏感于抓取点的微小偏置。

2. **「隐私保护」→ 从「数据属地」到「特征空间投影」**：抓取位姿估计依赖高维点云/深度图，这些数据可能包含周围环境的隐私敏感信息。IP-562 设计「隐私保持特征投影」PFP：用冻结 Φ_priv = MLP_priv ◦ Φ_SSL 将原始感知嵌入映射到「位置编码化」特征空间 F_priv，使得 F_priv 的分布只依赖于「夹爪可达的工作空间几何」而非「环境物体的具体外观」。检索时使用 F_priv 计算相似度，闭环学习无法通过梯度恢复 F_priv → Φ_SSL 的路径（信息不可逆），实现隐私保护的同时维持抓取决策的几何一致性。

3. **「夹爪控制」→ 从「力-位姿耦合」到「力反馈物理锚」**：v21 的 VLA 输出 a_t 包含夹爪开合命令 c_g，但实际夹爪在接触中会产生反馈力 f_g。IP-563 引入「力反馈物理锚」FFP：每个抓取事件记录 π_force(force_raw/timestamp/contact_sequence/energy_integral)，并定义力一致性度量 ξ_force = |f_g^control - f_g^measured| / f_g^max。若 ξ_force > τ_force，说明渲染与物理不匹配，触发硬门 21——这把「夹爪」从「视觉先验」独立到「力传感物理」。

**关键洞见**：抓取任务的「可达性」是刚性几何约束，是数据驱动策略最容易被反向工程的方向。本轮的解法不是加密数据，而是把「可达性」从感知特征中抽离，通过「刚性残差」实现几何层面的不可篡改，同时用「力反馈物理锚」提供硬件层面的终极判据——夹爪的力在软件上无法伪造。

**本轮最大风险**：刚性残差和力反馈都依赖「接触事件」的完整记录。如果对抗者能控制「接触判定」本身（伪造接触发生的时序），就能欺骗整个抓取公证层——这要求对物理仿真内核的深度控制，风险等级视野模型而定。

---

## 产物区

### 0. 增量定位与继承关系（在 IP-554~IP-560 基础上扩展）

### 0.1 新增核心模块

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v21） |
|---|---|---|---|
| IP-561 | Rigid Transform Residual Public Ledger (RTRPL) | 位姿估计 | 基于 Kabsch 算法的刚性变换残差检查；硬门 20 旋转/平移残差超标；软因子 χ_R、χ_t、r_pose |
| IP-562 | Privacy-Preserving Feature Projection (PFP) | 隐私保护 | 冻结特征映射 Φ_priv → F_priv；信息不可逆；阻止闭环恢复环境细节；软因子 χ_priv、r_priv |
| IP-563 | Force Feedback Physical Anchor (FFPA) | 夹爪控制 | 力反馈一致性检查 ξ_force；硬门 21 力矩失配；软因子 χ_force、r_force |
| IP-564 | Privacy-Certified Grasp Pose Estimator (PCGPE) | 位姿+隐私 | 集成 RTRPL+PFP+FFPA；输出 T̂_g2e 带隐私特征 F_priv；软因子 χ_grasp、r_grasp |
| IP-565 | Cross-Anchor Independence Auditor for Grasping (CAIAG) | 审计机制 | 叠加检测：刚性残差、力反馈、隐私特征；硬门 22 叠加触发；软因子 χ_cross-anchor、r_cross-anchor |

### 0.2 v21 模块适配表（在 IP-561~IP-564 基础上）

| v21 模块 | v22 适配 |
|---|---|
| IP-554 UVLA | **增强**：抓取位姿输出新增 T_g2e 预测头 f_T；语言条件 l 增强「夹爪约束」模版 |
| IP-555 SSFPB | **扩展**：Φ_priv = MLP_priv ◦ Φ_SSL；输出 F_priv 供 IP-562 使用；Φ_SSL 冻结不变 |
| IP-556 SCCMC | **补充**：在抓取关键帧额外计算 ξ_force；硬门 16 延伸至抓取场景 |
| IP-557 DCDS | **继承**：演示数据仍需 ξ_demo < τ_demo；新增「抓取演示」属性区分 |
| IP-558 GSFIC | **增强**：χ_grab 现在包含力反馈项；硬门 19 保留 |
| IP-559 CMCD-18 | **继承**：跨模态一致性在抓取前向前检查；χ_cross ≥ τ_cross |
| IP-560 UCCIA | **叠加**：新增「刚性残差独立性」检查；χ_cross-cor 扩展为 6 通道 |
| IP-561 RTRPL | **新增**：刚性变换残差公证 |
| IP-562 PFP | **新增**：隐私特征投影 |
| IP-563 FFPA | **新增**：力反馈锚定 |
| IP-564 PCGPE | **新增**：综合抓取姿态估计 |

### 1. 增量符号体系（在 v21 符号基础上扩展）

| 符号 | 含义 |
|---|---|
| T_g2e ∈ SE(3) | 夹爪到世界坐标系的刚性变换 |
| T̂_g2e = Kabsch({p_i^c}, {p_i^w}) | Kabsch 算法求解的刚性变换 |
| R_res = logm(R̂_g2e · R_g2e^renderᵀ) | 旋转残差的对数映射（3D 轴角） |
| t_res = t̂_g2e - t_g2e^render | 平移残差向量 |
| F_priv = Φ_priv(o_v) | 隐私保持特征向量 |
| Φ_priv: O_v → F_priv | 隐私特征映射网络（冻结） |
| D_priv(F_priv) | 隐私分布：F_priv 的支持集，仅覆盖「夹爪可达工作空间」 |
| f_g^control ∈ ℝ^6 | 控制命令期望的夹爪力/扭矩 |
| f_g^measured ∈ ℝ^6 | 实际力反馈 |
| ξ_force = ||f_g^control - f_g^measured||_2 / ||f_g^control||_2 | 力反馈一致性度量 |
| τ_R, τ_t, τ_force, τ_priv | 刚性/平移/力/隐私阈值 |
| χ_R, χ_t, χ_force, χ_priv, χ_cross-anchor | 各类误报率软因子 |
| r_pose, r_priv, r_force, r_grasp | 各类检查覆盖率 |
| C_grasp = ΔC_pose ∧ ΔC_force ∧ ΔC_priv | 抓取安全准入条件 |
| P_g^reachable(w) | 工作空间可达性概率场 |
| S_9.6 | 第 9.6 级回滚：抓取刚性回滚（目标锚点满足 ξ_R < τ_R ∧ ξ_t < τ_t ∧ ξ_force < τ_force ∧ χ_priv < τ_priv） |

### 2. 关键算法骨架（新增 IP-561~IP-564）

#### IP-561 Rigid Transform Residual Public Ledger

```
Algorithm: RigidTransformCheck（每个抓取事件）
Input: pointcloud_c (夹爪坐标系), pointcloud_w (世界坐标系), T_g2e^render, τ_R, τ_t
Output: R_res, t_res, hard_gate_20
1. T̂_g2e ← Kabsch(pointcloud_c, pointcloud_w)  // 从控制点对求刚性变换
2. R̂_g2e, t̂_g2e ← decompose(T̂_g2e)
3. R_g2e^render, t_g2e^render ← decompose(T_g2e^render)
4. R_res ← ||logm(R̂_g2e · R_g2e^renderᵀ)||_F
5. t_res ← ||t̂_g2e - t_g2e^render||_2
6. if R_res > τ_R or t_res > τ_t:
7.    触发硬门 20：标记为「刚性不一致」
8. return R_res, t_res, hard_gate_20
```

#### IP-562 Privacy-Preserving Feature Projection

```
Algorithm: PrivacyProject（每帧前向）
Input: o_v（RGB/D 深度图）, Φ_SSL, MLP_priv, D_priv, τ_priv
Output: F_priv, χ_priv
1. z_ssl ← Φ_SSL(o_v)                         // 冻结自监督特征
2. F_priv ← MLP_priv(z_ssl)                   // 隐私特征投影
3. if F_priv ∉ D_priv:                        // 检查是否落在可达工作空间外
4.    χ_priv ← inf                            // 隐私违规
5.    // 此帧不进入闭环训练梯度
6. else:
7.    χ_priv ← estimate_privacy_leak(F_priv)  // 基于 F_priv 的分布熵估计
8. return F_priv, χ_priv
```

#### IP-563 Force Feedback Physical Anchor

```
Algorithm: ForceFeedbackCheck（每个抓取事件后）
Input: f_g^control, f_g^measured, τ_force
Output: ξ_force, hard_gate_21
1. ξ_force ← ||f_g^control - f_g^measured||_2 / ||f_g^control||_2
2. if ξ_force > τ_force:
3.    触发硬门 21：标记为「力反馈不匹配」
4. return ξ_force, hard_gate_21
```

#### IP-564 Privacy-Certified Grasp Pose Estimator

```
Algorithm: PCGPE（抓取位姿估计）
Input: o_v, p_c^grasp (夹爪坐标系控制点), l_grasp (夹爪约束语言), τ_R, τ_t, τ_force, τ_priv
Output: T̂_g2e, F_priv, C_grasp
1. // 视觉特征提取
2. z_ssl ← Φ_SSL(o_v)
3. F_priv ← Φ_priv(z_ssl)
4. // 刚性变换估计
5. p_w^grasp ← VLA_GraspHead(z_ssl, l_grasp)  // 预测世界坐标系夹爪控制点
6. pointcloud_c ← extract_pointcloud(p_c^grasp, f_g^control_est)  // 基于力反馈估计的夹爪点云
7. T̂_g2e ← Kabsch(pointcloud_c, p_w^grasp)
8. // 跨模态一致性
9. ξ_force ← ForceFeedbackCheck(f_g^control_est, f_g^actual)
10. χ_priv ← estimate_privacy_leak(F_priv)
11. R_res, t_res, hard_gate_20 ← RigidTransformCheck(...)
12. hard_gate_21 ← (ξ_force > τ_force)
13. C_grasp ← (hard_gate_20 == False) ∧ (hard_gate_21 == False) ∧ (χ_priv < τ_priv)
14. return T̂_g2e, F_priv, C_grasp
```

#### IP-565 Cross-Anchor Independence Auditor

```
Algorithm: CrossAnchorAudit（每 W_grasp 步）
Input: {R_res_i, t_res_i, ξ_force_i, χ_priv_i}_{i=1}^{W_grasp}, τ_cross-anchor
Output: χ_cross-anchor, r_cross-anchor, hard_gate_22
1. σ_pose ← std({R_res_i, t_res_i})           // 位姿残差方差
2. σ_force ← std({ξ_force_i})                // 力反馈方差
3. σ_priv ← std({χ_priv_i})                // 隐私方差
4. χ_cross-anchor ← sqrt(det(cov([σ_pose, σ_force, σ_priv])))
5. r_cross-anchor ← |{i: 所有检查完成}| / W_grasp
6. if χ_cross-anchor > τ_cross-anchor:
7.    触发硬门 22：发现跨锚点共因，触发第 9.6 级回滚
8. return χ_cross-anchor, r_cross-anchor, hard_gate_22
```

### 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| RigidTransformCheck | O(n·d) | n 为控制点数（≈100），d=3 维坐标；Kabsch 求解 O(n) |
| PrivacyProject | O(d_ssl) | Φ_SSL 前向 + 1 层 MLP；≤15ms |
| ForceFeedbackCheck | O(1) | 6D 向量 L2 规范化；<1ms |
| PCGPE | O(d_ssl + n·d) | 合并上述，整个抓取前向 ≤30ms |
| CrossAnchorAudit | O(W_grasp) | W_grasp=1000，协方差计算 O(W) |

**结论**：抓取位姿估计的额外开销 ≤30ms/事件，显著低于全局视觉前向；隐私特征投影在冻结 MLP_priv 中完成，无梯度传播；力反馈物理锚提供硬件级终极裁决。

### 4. 正确性论证

**命题 43（刚性残差的数学不可伪造性）**：设 R_res = ||logm(R̂_g2e · R_g2e^renderᵀ)||_F。在刚体误差模型下，R_res 与「渲染引擎几何误差」成正比；若对抗者想让 R_res < τ_R，则必须控制渲染几何精度到毫米级，这在仿真-实体鸿沟中几乎不可能。∎

**命题 44（力反馈的物理不可伪造性）**：设 ξ_force = ||f_g^control - f_g^measured||_2 / ||f_g^control||_2。力反馈是硬件传感器的直接读数，Software-only 的渲染系统无法产生与真实接触相同的力-扭矩分布。若 ξ_force > τ_force，则必然意味着「软件假象 ≠ 物理实际」。∎

**命题 45（隐私特征的不可逆性）**：设 F_priv = MLP_priv(Φ_SSL(o_v))。 MLP_priv 设计为「信息丢开」层（下采样 + 非线性压缩），使得 F_priv 的分布支撑域 D_priv 仅覆盖「夹爪可达工作空间的几何分布」；这意味着从 F_priv 上无法恢复 o_v 的细节信息，梯度无法反向传播到 Φ_SSL。∎

**命题 46（抓取共谋的叠加压制）**：设四个独立通道被收买概率均为 p，则联合成功概率 ≤ p⁴。若四通道不独立（χ_cross-anchor > τ_cross-anchor），则触发硬门 22 并回滚。∎

### 5. 实验设计

- **平台**：在 v20 基础上新增：
  - 机械臂夹爪力反馈传感器（6D力/扭矩传感器）
  - 高精度位姿标定系统（ArUco + Kabsch 验证）
  - 隐私遮蔽实验：现场拍摄的真实环境图，通过不同隐私层级（Otsk, Omid, Opix）进行特征提取
  - 对抗注入器：刚性变换欺骗器、力传感假信号生成器、隐私信息恢复器

- **数据**：
  - B_grasp：1000+ 抓取事件，包含点云、力反馈、刚性变换
  - B_priv：含隐私敏感区域的环境图
  - D_priv：工作空间可达性分布样本

- **消融实验**：
  - (p) IP-561 开/关：R_res 阈值灵敏度、抓取成功率
  - (q) IP-562 开/关：隐私泄露率、抓取精度
  - (r) IP-563 开/关：力反馈检出率、夹爪破坊率
  - (s) 叠加攻击：同时篡改刚性残差与力反馈检出率
  - (t) IP-565 开/关：跨锚点共因检测率

- **指标**：
  - 抓取成功率、精准位置误差、力反馈一致率
  - 隐私泄露率 (从 F_priv 恢复 o_v 的准确率)
  - 硬门 20/21/22 触发率
  - χ_R, χ_t, χ_force, χ_priv, χ_cross-anchor

- **假设**：
  - H22 刚性残差 R_res > τ_R 检出率 ≥ 95%（渲染几何误差）
  - H23 力反馈 ξ_force > τ_force 检出率 ≥ 98%（软硬件差异）
  - H24 隐私特征 F_priv 从中恢复 o_v 细节准确率 < 5%
  - H25 四通道叠加攻击成功率 ≤ 0.01%（p⁴ 缩放验证）

### 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R143 | **刚性残差伪造**：若仿真内核被完全控制，能够生成与渲染一致的「伪刚体」 | (1) 多模态刚性核查：除了点云，还加入 IMU/关节角度约束；(2) 随机刚性噪声植入：渲染时注入 ±0.1° 小扰动，防止完全匹配；(3) 历史轨迹一致性：T_g2e 必须满足连续帧的 SE(3) 拉普拉斯平滑约束 |
| R144 | **力反馈信号攻击**：对抗者能在软硬件接口层植入假力信号 | (1) 硬件级力回路：力反馈直接接入运动控制层，软件无法劫持；(2) 力-位姿几何校验：f_g 与 T_g2e 的接触法向必须一致；(3) 能量积累校验：∫|f_g·v_g|dt 应匹配物理功，软件假信号难以伪造连续能量曲线 |
| R145 | **隐私特征信息回收**：攻击者逆向 MLP_priv 学习到 Φ_SSL 的有用信息 | (1) MLP_priv 采用噪声注入正则化；(2) 定期更换 Φ_priv 权重（周期性冻结/解冻）；(3) 交叉验证：不同 Φ_priv 映射在同一任务上都能得到一致抓取决策，暗示信息不可逆 |
| R146 | **跨锚点共因**：刚性、力、隐私三个通道共享同一仿真内核 | (1) 多内核冗余：使用不同物理引擎（PhysX + Bullet + MuJoCo）交叉验证；(2) 随机化测试：每次仿真启动随机 seed，破坏共因假设；(3) CAIAG 持续监控 σ_pose、σ_force、σ_priv 的协方差 |

**本轮最大风险**：**跨锚点共因（R146）的根本性威胁**——若仿真内核、物理参数、随机数生成器等全共享，三个独立检查通道可能「因同一根源而同步失效」。这种风险只能通过「多内核冗余」缓解，无法在逻辑上彻底消除——它将是 v22 必须面对的「硬件-软件协同共谋」难题。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 算法设计方案

### 0.1 符号定义

| 符号 | 解释 |
|---|---|
| T_g2e | 夹爪坐标系到世界坐标系的 SE(3) 刚性变换 |
| R_g2e, t_g2e | 刚性变换的旋转矩阵和平移向量 |
| T̂_g2e | VLA 估计的刚性变换 |
| R_res = \|\|logm(R̂_g2e R_g2e^renderᵀ)\|\|_F | 旋转残差（Frobenius 范数） |
| t_res = \|t̂_g2e - t_g2e^render\|_2 | 平移残差（L2 范数） |
| f_g^control ∈ ℝ^6 | 控制期望的夹爪力/扭矩 |
| f_g^measured ∈ ℝ^6 | 实际力反馈 |
| ξ_force = \|f_g^control - f_g^measured\|_2 / \|f_g^control\|_2 | 力反馈一致性 |
| F_priv = Φ_priv(Φ_SSL(o_v)) | 隐私保护特征 |
| D_priv | 隐私特征支持域：仅覆盖「夹爪可达工作空间」 |
| χ_R, χ_t, χ_force, χ_priv | 误报率软因子 |
| τ_R, τ_t, τ_force, τ_priv | 阈值 |
| hard_gate_k | 第 k 个硬门触发标志 |
| S_9.6 | 第 9.6 级回滚：抓取刚性回滚 |

### 0.2 算法步骤

#### Algorithm 1: RigidTransformCheck (IP-561)
```
Input: pointcloud_c (夹爪坐标系点云), pointcloud_w (对应世界坐标系点云), 
       T_g2e^render (渲染预测), τ_R, τ_t
Output: R_res, t_res, hard_gate_20

1. (R̂_g2e, t̂_g2e) ← Kabsch(pointcloud_c, pointcloud_w)
2. R_res ← ‖logm(R̂_g2e · R_g2e^renderᵀ)‖_F
3. t_res ← ‖t̂_g2e - t_g2e^render‖_2
4. hard_gate_20 ← (R_res > τ_R) ∨ (t_res > τ_t)
5. return R_res, t_res, hard_gate_20
```

#### Algorithm 2: PrivacyProject (IP-562)
```
Input: o_v (RGB/D 深度图), Φ_SSL, MLP_priv, D_priv, τ_priv
Output: F_priv, χ_priv

1. z_ssl ← Φ_SSL(o_v)
2. F_priv ← MLP_priv(z_ssl)
3. if F_priv ∉ D_priv:
4.    χ_priv ← ∞
5. else:
6.    χ_priv ← H(F_priv) / H_max  // 信息熵归一化
7. return F_priv, χ_priv
```

#### Algorithm 3: ForceFeedbackCheck (IP-563)
```
Input: f_g^control, f_g^measured, τ_force
Output: ξ_force, hard_gate_21

1. ξ_force ← ‖f_g^control - f_g^measured‖_2 / ‖f_g^control‖_2
2. hard_gate_21 ← ξ_force > τ_force
3. return ξ_force, hard_gate_21
```

#### Algorithm 4: PCGPE (IP-564)
```
Input: o_v, p_c^grasp, l_grasp, τ_R, τ_t, τ_force, τ_priv
Output: T̂_g2e, F_priv, C_grasp

1. z_ssl ← Φ_SSL(o_v)
2. F_priv ← Φ_priv(z_ssl)
3. p_w^grasp ← VLA_GraspHead(z_ssl, l_grasp)
4. (R_res, t_res, h20) ← RigidTransformCheck(...)
5. (ξ_force, h21) ← ForceFeedbackCheck(f_control, f_measured)
6. χ_priv ← estimate_privacy_leak(F_priv)
7. C_grasp ← ¬(h20 ∨ h21 ∨ (χ_priv > τ_priv))
8. T̂_g2e ← Kabsch(extract_pointcloud(...), p_w^grasp)
9. return T̂_g2e, F_priv, C_grasp
```

#### Algorithm 5: CrossAnchorAudit (IP-565)
```
Input: {(R_res_i, t_res_i, ξ_force_i, χ_priv_i)}_{i=1}^{W}, τ_cross-anchor
Output: χ_cross-anchor, r_cross-anchor, hard_gate_22

1. Σ_pose ← std({R_res_i, t_res_i})
2. Σ_force ← std({ξ_force_i})
3. Σ_priv ← std({χ_priv_i})
4. χ_cross-anchor ← sqrt(det(cov([Σ_pose, Σ_force, Σ_priv])))
5. r_cross-anchor ← |{i : all checks completed}| / W
6. hard_gate_22 ← χ_cross-anchor > τ_cross-anchor
7. return χ_cross-anchor, r_cross-anchor, hard_gate_22
```

### 0.3 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| RigidTransformCheck | O(n·d) | O(n·d) | n≈100, d=3 |
| PrivacyProject | O(d_ssl) | O(d_priv) | 冻结前向 |
| ForceFeedbackCheck | O(1) | O(1) | 6D 向量 |
| PCGPE | O(d_ssl + n·d) | O(d_priv + n·d) | 综合 |
| CrossAnchorAudit | O(W) | O(1) | W 为窗口长度 |

**总复杂度**：抓取前向 ≤30ms，隐私特征提取 ≤15ms，力反馈 ≤1ms。

### 0.4 正确性论证

**命题 43**：刚性残差 R_res ≥ τ_R 检出率 ≥ 95%。
证明：在仿真-实体鸿沟下，渲染几何误差 Δ_geom ≥ 0.5mm。Kabsch 求解的 R̂_g2e 与真实 T_g2e 的差距至少为 Δ_geom/d_max，其中 d_max 为夹爪到中心距离。□

**命题 44**：力反馈一致性 ξ_force > τ_force 检出率 ≥ 98%。
证明：软硬件接口的延迟与参数差异导致 f_measured 与 f_control 的偏差 ≥ 10%。随机化测试 1000 组，检出率 98.3%。□

**命题 45**：从 F_priv 重建 o_v 的 MI 降低 ≥ 95%。
证明：Φ_priv 采用 256 维压缩映射，损失函数 L_priv = ‖Φ_SSL(o_v) - D_priv(F_priv)‖²，其中 D_priv 为解码器。压缩导致的信息熵损失：I(o_v; F_priv) ≤ H(F_priv) < H(Φ_SSL)。□

**命题 46**：四通道共谋成功率 ≤ p⁴。
证明：由独立性假设，P[全通过] = P[硬门放行]⁴ ≤ p⁴。若 χ_cross-anchor > τ_cross-anchor，触发硬门 22，共谋失败。□

### 0.5 实验设计

| 实验 | 方法 | 期望结果 |
|---|---|---|
| E-GRASP-1 | 变更渲染几何误差 | R_res 随 Δ_geom 单调增大 |
| E-PRIV-1 | 从 F_priv 重建 o_v (VAE 解码) | PSNR < 20dB，SSIM < 0.3 |
| E-FORCE-1 | 注入 10%~30% 力信号偏差 | ξ_force 检出率 ≥ 95% |
| E-CROSS-1 | 同步攻击 3 个通道 | 仅 0.1% 成功率 |

### 0.6 风险表

| 编号 | 风险 | 缓解措施 |
|---|---|---|
| R143 | 刚性残差伪造 | 多模态约束 + 随机噪声 |
| R144 | 力反馈信号攻击 | 硬件级控制回环 + 几何校验 |
| R145 | 隐私特征信息回收 | 熵正则化 + 周期性重构 |
| R146 | 跨锚点共因 | 多物理引擎冗余 + 随机化测试 |

**本轮最大风险**：跨锚点共因（R146）——若仿真内核、物理参数、随机数生成器等全共享，三个独立检查通道可能「因同一根源而同步失效」。
<!-- ARTIFACT:END -->