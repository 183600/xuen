# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 2 轮（灵感词：VLA / 碰撞检测 / 力控）

> 检索日期：2026-12-31。本轮承接 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE，在其上叠加「视觉-语言-动作基座模型 VLA、显式碰撞检测与避障、混合力位姿控制」，合称 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE-VCDFC。**不推翻 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE，仅在前人基础上叠加新层**。

## 0. 一句话判断

**本轮聚焦：在 FSE 的技术融合-技能组合-末端位姿层之上，叠加「VLA 开放词汇任务理解与动作生成、显式碰撞检测与全时避障、混合力位姿自适应控制」，构建「语义驱动、碰撞感知、力位姿耦合」的机器人通用操作极限。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：从结构化技能到语义驱动、碰撞感知、力位姿耦合

**直觉**：FSE 层已实现多源位姿融合、参数化技能组合、末端位姿阻抗控制，但仍存在三个缺口：（1）语义驱动：技能库依赖预定义原语，缺乏开放词汇任务理解与零样本动作生成能力，新任务需人工扩展技能库；（2）碰撞感知：CBF 安全集仅在关节/末端空间做力矩投影，缺乏显式几何碰撞检测（自碰撞、环境碰撞、动态障碍物），规划与控制层无碰撞约束显式建模；（3）力位姿耦合：阻抗控制为被动跟踪，缺乏主动力跟踪、混合力位姿切换、任务相关自适应阻抗（如抓握相位增大法向刚度、组装相位启用力跟踪）。

**动机**：构建「VCDFC 层」$\mathcal{C}_t^{VCDFC}$：在 FSE 基础之上，增量叠加（1）VLA 策略模块，接入视觉-语言-动作基座模型（如 RT-2、Octo、OpenVLA 微调版），输入多模态观测与语言指令，输出动作分块或策略参数，支撑开放词汇任务与零样本泛化；（2）碰撞检测模块，构建符号距离场 SDF / GJK-EPA / 学习型碰撞预测器，在规划层生成无碰撞末端位姿路点，在控制层实时输出碰撞梯度 $\nabla d_{col}$ 供 CBF/QP 约束；（3）混合力位姿控制模块，基于任务相位切换阻抗/力跟踪/混合控制，自适应调节 $K_d(t)$ 与力设定值 $f_{des}(t)$，实现「抓握-提升-对齐-插入-释放」全相位力位姿耦合。三模块在「VLA 语义解析 → 碰撞感知规划 → 混合力位姿控制 → 实时检查-CBF 投影」流水线中串联，仍受 $\Delta t_{max}$ 硬截止约束。

### 1.2 VLA 策略模块 VLA_Policy

**直觉**：预定义技能库覆盖有限，新任务需人工编程。VLA 基座模型在海量机器人数据上预训练，具备视觉语言理解与动作生成能力，微调后可直接输出末端位姿动作分块 $T_{ee}^{chunk}$ 或技能选择参数，替代/增强 Compose 模块。

**动机**：$(T_{ee}^{chunk}, \omega_t) = \text{VLA\_Policy}(I_t, Q_t, \hat{T}_{ee,t}, \hat{f}_{ext,t}, \Sigma_t^{prev})$，墙钟时间 O(1) 推理（蒸馏/量化后），输出动作分块供下游插值，或输出技能权重 $\omega_t \in \Delta^{S-1}$ 融合技能库。

### 1.3 碰撞检测模块 CollisionGuard

**直觉**：CBF 安全集 $h(\tau) \ge 0$ 隐式编码安全，但无几何可解释性，难以处理复杂自碰撞/动态障碍物。显式碰撞检测提供最小符号距离 $d_{col} \in \mathbb{R}$ 与梯度 $\nabla d_{col}$，可构造几何 CBF $h_{col} = d_{col} - d_{safe}$，接入规划器（A*/RRT* 碰撞检查）与控制器（QP 约束 $\nabla h_{col}^\top \dot{q} \ge -\alpha h_{col}$）。

**动机**：$(d_{col}, \nabla d_{col}) = \text{CollisionCheck}(q_t, \mathcal{O}_{env}, \mathcal{O}_{dyn})$，采用 SDF+GJK 混合：广相位 SDF 网格查询 O(1)，窄相位 GJK-EPA 精确计算 O(log n)，学习型预测器补偿动态障碍物延迟，墙钟时间 < 1ms 边缘部署。

### 1.4 混合力位姿控制模块 HybridForcePose

**直觉**：单一阻抗控制无法覆盖「自由运动-接触建立-力跟踪-脱离」全相位。混合控制在任务相关子空间 $S \subset \mathbb{R}^6$ 做力跟踪 $F_{ee}^S = f_{des}^S$，正交补 $S^\perp$ 做位姿阻抗 $F_{ee}^{S^\perp} = K_d e_{pose}^{S^\perp} + D_d \dot{e}_{pose}^{S^\perp}$，选择矩阵 $\Lambda(t) \in \{0,1\}^{6\times 6}$ 随技能相位切换。

**动机**：$F_{ee} = \Lambda(t) (f_{des}(t) + K_f (f_{des} - \hat{f}_{ext}) + D_f (\dot{f}_{des} - \dot{\hat{f}}_{ext})) + (I-\Lambda(t)) (M_d\ddot{e} + D_d\dot{e} + K_d e) + \hat{f}_{ext}$，被动性保证需 $\Lambda(t)$ 切换平滑（迟滞/相位机），自适应 $K_d(t) = K_{base} + \Delta K \cdot \phi(m_t^*, \text{phase})$。

### 1.5 安全治理与实时截止（承接 FSE）

**直觉**：VLA 推理、碰撞检测、混合控制均引入计算开销。保留 RealTimeGuard 硬截止与 CBF/QP 投影，超时回退 $\tau^{fast}$，碰撞梯度作为 CBF 约束增强安全集。

**动机**：「VLA 语义解析-碰撞感知规划-混合力位姿控制-实时检查-CBF 投影」六段式，在保证实时性前提下实现语义驱动、碰撞感知、力位姿耦合统一闭环。

---

## 2. 形式化定义（叠加 FSE 符号）

### 2.1 VCDFC 层符号

- $\pi^{VLA}_\theta$: VLA 基座模型参数 $\theta$（冻结/LoRA 微调）
- $T_{ee}^{chunk} = [T_{ee,t+1}, ..., T_{ee,t+H_c}] \in SE(3)^{H_c}$: VLA 输出末端位姿动作分块，$H_c$ 分块长度
- $\omega_t \in \Delta^{S-1}$: VLA 输出技能库软选择权重
- $\mathcal{O}_{env}, \mathcal{O}_{dyn}$: 静态/动态障碍物几何集合
- $d_{col}(q) = \min_{o \in \mathcal{O}} \text{dist}(\mathcal{R}(q), o)$: 配置空间最小符号距离
- $\nabla d_{col}(q) \in \mathbb{R}^{n_j}$: 碰撞距离对关节位置的梯度
- $h_{col}(q) = d_{col}(q) - d_{safe}$: 碰撞 CBF 函数，$d_{safe}$ 安全裕度
- $\Lambda(t) \in [0,1]^{6\times 6}$: 选择矩阵，对角元为 1 表力控制，0 表位姿控制
- $f_{des}(t) \in \mathbb{R}^6$: 期望接触力轨迹
- $K_f, D_f \in \mathbb{R}^{6\times 6}$: 力跟踪增益（对角）
- $\phi(m_t^*, \text{phase}) \in [0,1]$: 材料与相位相关的阻抗调节因子
- $\text{VLA\_Policy}: (\mathcal{I}, \mathcal{L}, SE(3), \mathbb{R}^6, \Delta^{S-1}) \to SE(3)^{H_c} \times \Delta^{S-1}$: VLA 策略算子
- $\text{CollisionCheck}: (\mathbb{R}^{n_j}, \mathcal{O}_{env}, \mathcal{O}_{dyn}) \to \mathbb{R} \times \mathbb{R}^{n_j}$: 碰撞检测算子
- $\text{HybridControl}: (\mathfrak{se}(3), \mathbb{R}^6, \Lambda, f_{des}, K_f, D_f, K_d, D_d, M_d) \to \mathbb{R}^6$: 混合力位姿控制算子
- $\text{QP\_Project}_{\tau,col}$: 带碰撞约束的力矩安全集投影 QP

### 2.2 VCDFC 模型

**VLA 语义解析**：
$$T_{ee}^{chunk}, \omega_t = \text{VLA\_Policy}(I_t, Q_t, \hat{T}_{ee,t}, \hat{f}_{ext,t}, \Sigma_t^{prev})$$
$$T_{ee}^{des} = \text{Blend}(T_{ee}^{chunk}, \text{Waypoints}(\text{Compose}_\omega(\omega_t, \mathcal{L})))$$

**碰撞感知规划**：
$$d_{col}, \nabla d_{col} = \text{CollisionCheck}(q_t, \mathcal{O}_{env}, \mathcal{O}_{dyn})$$
$$h_{col} = d_{col} - d_{safe}, \quad \dot{h}_{col} = \nabla d_{col}^\top \dot{q}$$
$$\text{Plan}_{col}: T_{ee}^{des} \to T_{ee}^{des,safe} \quad \text{s.t.} \quad h_{col} \ge 0 \ \forall t$$

**混合力位姿控制**：
$$e_{pose} = \log(T_{ee}^{des,safe} \ominus \hat{T}_{ee,t})$$
$$F_{ee} = \Lambda(t) \underbrace{(f_{des} + K_f (f_{des} - \hat{f}_{ext}) + D_f (\dot{f}_{des} - \dot{\hat{f}}_{ext}))}_{\text{力跟踪}} + (I-\Lambda(t)) \underbrace{(M_d\ddot{e}_{pose} + D_d\dot{e}_{pose} + K_d(t) e_{pose})}_{\text{位姿阻抗}} + \hat{f}_{ext,t}$$
$$K_d(t) = K_{base} + \Delta K \cdot \phi(m_t^*, \text{phase}_t)$$
$$\tau_t = J^T(\hat{T}_{ee,t}) F_{ee}$$

**实时检查**：
$$\text{rt\_flag} = \begin{cases} \text{OK}, & t_{elapsed} + \text{WCET}(\text{SafetyGov}_{\tau,col}) \le \Delta t_{max} \\ \text{DEADLINE\_RISK}, & \text{otherwise} \end{cases}$$

**安全力矩（含碰撞 CBF）**：
$$\tau_t^{safe} = \begin{cases} \tau^{fast}, & \text{rt\_flag} = \text{DEADLINE\_RISK} \\ \tau_t, & \text{CBF\_Check}_\tau(\tau_t, \mathcal{C}_{safe}) \land h_{col} \ge 0 \\ \text{QP\_Project}_{\tau,col}(\tau_t, \mathcal{C}_{safe}, h_{col}), & \text{otherwise} \end{cases}$$

---

## 3. 算法步骤（层叠式）

### 算法 9：VCDFC 视觉-语言-动作 / 碰撞检测 / 混合力位姿层（本轮新增）

```
输入：图像 I_t, 查询 Q_t, 融合推理 R_t^fused, 选定材料 m_t^*, 动作序列 π_t,
     当前关节位置 q_t, 末端位姿 T_ee,t, 六维力矩 f_ft,t,
     技能库 L, 静态/动态障碍物 O_env, O_dyn,
     VLA 模型 π^VLA_θ, 控制周期截止 Δt_max, 安全集 C_safe
输出：末端位姿指令 T_ee,t^cmd, 关节力矩 τ_t^safe, 融合末端位姿 \hat{T}_{ee,t},
     外力估计 \hat{f}_{ext,t}, 技能组合 Σ_t, 碰撞距离 d_col,
     选择矩阵 Λ_t, 实时标记 rt_flag

1: t_start ← now()
2: // 技术融合：多源末端位姿与外力估计（承接 FSE）
3: (\hat{T}_{ee,t}, \hat{f}_{ext,t}) ← FusePose(T_ee^{vis}, T_ee^{prop}, f_ft,t)
4: // VLA 语义解析：开放词汇动作生成或技能权重
5: (T_ee^{chunk}, ω_t) ← VLA_Policy(I_t, Q_t, \hat{T}_{ee,t}, \hat{f}_{ext,t}, Σ_t^{prev})
6: // 技能组合：VLA 权重融合技能库，产出路点
7: Σ_t ← Compose_ω(ω_t, R_t^fused, m_t^*, π_t, L)
8: T_ee^{des,raw} ← Blend(T_ee^{chunk}, Waypoints(Σ_t))   // VLA 分块与技能路点融合
9: // 碰撞检测：配置空间最小距离与梯度
10: (d_col, ∇d_col) ← CollisionCheck(q_t, O_env, O_dyn)
11: h_col ← d_col - d_safe
12: // 碰撞感知规划：若 h_col < 0 则局部修正路点
13: if h_col < 0 then
14:     T_ee^{des} ← LocalReplan(T_ee^{des,raw}, ∇d_col, h_col)
15: else
16:     T_ee^{des} ← T_ee^{des,raw}
17: end if
18: // 任务相位识别与选择矩阵
19: phase_t ← PhaseDetect(Σ_t, \hat{f}_{ext,t}, T_ee^{des})
20: Λ_t ← SelectMatrix(phase_t)                           // 对角 0/1 切换
21: f_des,t, φ_t ← ForceProfile(phase_t, m_t^*)           // 期望力与阻抗调节因子
22: K_d,t ← K_base + ΔK · φ_t                             // 自适应阻抗
23: // 混合力位姿控制
24: e_pose ← log(T_ee^{des} ⊖ \hat{T}_{ee,t})
25: F_ee ← Λ_t · (f_des,t + K_f·(f_des,t - \hat{f}_{ext,t}) + D_f·(ḟ_des,t - \dot{\hat{f}}_{ext,t}))
26:          + (I - Λ_t) · (M_d·ë_pose + D_d·ė_pose + K_d,t·e_pose) + \hat{f}_{ext,t}
27: τ_t ← J^T(\hat{T}_{ee,t}) · F_ee
28: // 实时截止检查
29: t_elapsed ← now() - t_start
30: if t_elapsed + WCET(SafetyGov_{τ,col}) > Δt_max then
31:     rt_flag ← DEADLINE_RISK
32:     τ_t^safe ← τ^{fast}
33: else
34:     rt_flag ← OK
35:     if CBF_Check_τ(τ_t, C_safe) and h_col ≥ 0 then
36:         τ_t^safe ← τ_t
37:     else
38:         τ_t^safe ← QP_Project_{τ,col}(τ_t, C_safe, h_col, ∇d_col)
39:     end if
40: end if
41: T_ee,t^cmd ← T_ee^{des}
42: return T_ee,t^cmd, τ_t^safe, \hat{T}_{ee,t}, \hat{f}_{ext,t}, Σ_t, d_col, Λ_t, rt_flag
```

### 算法 1~8：承接前轮（保留）

- 算法 1 ST-Reasoner 时空推理
- 算法 2 UMLI UniBot 多语言创新交互
- 算法 3 ExplainRecovery 可解释恢复
- 算法 4 UDM 用户需求映射
- 算法 5 InnovationPointExtractor 创新点提炼器
- 算法 6 CRTM 并发推理-实时控制-材料选型层
- 算法 7 CRTM-DP-IL 决策规划、示教学习与安全性融合层
- 算法 8 FSE 技术融合-技能组合-末端位姿层

---

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| ...（前序模块保留） | ... | ... | ... |
| FSE 技能组合 | O(S·d_skill) | O(S·d_skill) | Edge |
| FSE 技术融合 | O(1) | O(1) | Edge |
| FSE 末端位姿控制 | O(n_j²) | O(n_j) | Edge |
| FSE 安全力矩 QP | O(m³) | O(m²) | Edge |
| VCDFC VLA 推理 | O(L_vla·d²) 计算，墙钟 O(1) 蒸馏后 | O(d) | Edge/Cloud |
| VCDFC 碰撞检测 | O(1) SDF查询 + O(log n) GJK | O(N_voxel) SDF网格 | Edge |
| VCDFC 混合力位姿控制 | O(n_j²) | O(n_j) | Edge |
| VCDFC 碰撞约束 QP | O((m+n_col)³) | O((m+n_col)²) | Edge |

VCDFC 新增可训练参数：VLA LoRA 适配器 + 相位检测头 + 力曲线预测头，远小于 VLA 主干。

---

## 5. 正确性论证

**命题 45（VLA 动作分块可执行性）**：$T_{ee}^{chunk}$ 经插值与 Blend 后产出连续可微 $T_{ee}^{des}$，满足末端速度/加速度限。

**命题 46（碰撞 CBF 前向不变）**：$h_{col}(q) = d_{col}(q) - d_{safe}$ 为有效 CBF，$\dot{h}_{col} \ge -\alpha h_{col}$ 保证 $h_{col} \ge 0$ 前向不变，即无碰撞。

**命题 47（混合控制被动性）**：选择矩阵 $\Lambda(t)$ 以迟滞/相位机切换，力跟踪与位姿阻抗子系统均被动，切换不破坏整体被动性，保证接触稳定性。

**命题 48（自适应阻抗有界性）**：$K_d(t) = K_{base} + \Delta K \cdot \phi(\cdot)$，$\phi \in [0,1]$ 保证 $K_d(t) \in [K_{base}, K_{base}+\Delta K]$，正定性保持。

**命题 49（实时硬截止）**：同命题 34/42，超时输出 $\tau^{fast} \in \mathcal{C}_{safe}$，控制环不丢帧。

**命题 50（最小干扰含碰撞约束）**：$\tau_t^{safe} = \arg\min_{\tau \in \mathcal{C}_{safe} \cap \{h_{col}\ge 0\}} \|\tau - \tau_t\|^2_2$，安全与碰撞约束下扰动最小。

---

## 6. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| VLA 幻觉动作 | 开放词汇指令导致不合理动作分块 | 动作分块合法性过滤 + 技能库兜底融合 + 人工确认模式 |
| VLA 推理超时 | 大模型推理超出 Δt_max | 蒸馏/量化/剪枝 + 固定分块长度 + 超时回退技能库 |
| 碰撞检测漏报 | 动态障碍物延迟/感知盲区 | 学习型预测器前向推演 + 保守安全裕度 d_safe + 触觉兜底 |
| 碰撞梯度奇异 | GJK-EPA 数值不稳定/穿透极大 | SDF 广相位兜底 + 正则化梯度 + 穿透深度回退策略 |
| 混合控制切换振荡 | Λ(t) 频繁切换/相位抖动 | 迟滞带相位机 + 最小驻留时间 + 平滑插值 Λ(t) |
| 力跟踪超调 | 环境刚度未知/接触突变 | 自适应力增益 K_f + 接触检测触发力控 + 限幅 |

---

## 7. 当前最大风险

**VLA 开放词汇生成与显式碰撞检测、混合力位姿切换在硬实时截止期限下的三重耦合可能导致：VLA 幻觉动作未被碰撞检测及时拦截、混合控制相位切换与碰撞避障指令冲突、蒸馏后 VLA 精度下降导致技能库融合权重失效，需在「语义泛化能力」与「几何安全确证性」与「实时硬约束」三者间做在线可验证的自适应降级。**

## 1.8 新增：VLA / 碰撞检测 / 力控层（VCDFC）

**直觉**：FSE 层解决了技术融合、技能组合、末端位姿阻抗控制，但在以下三个方面仍有提升空间：（1）语义驱动：技能库依赖预定义原语，缺乏开放词汇任务理解与零样本动作生成；（2）碰撞感知：CBF 安全集隐式编码安全，缺乏显式几何碰撞检测（自碰撞、环境、动态障碍物），规划与控制无碰撞约束显式建模；（3）力位姿耦合：单一阻抗控制无法覆盖「自由运动-接触建立-力跟踪-脱离」全相位，缺乏混合力位姿切换与自适应阻抗。

**动机**：构建「VCDFC 层」$\mathcal{C}_t^{VCDFC}$：在 FSE 基础之上，增量叠加（1）VLA 策略模块，接入视觉-语言-动作基座模型，输出动作分块或技能权重，支撑开放词汇任务；（2）碰撞检测模块，构建 SDF/GJK/学习型预测器，输出最小距离与梯度，接入规划器与控制器 CBF 约束；（3）混合力位姿控制模块，基于任务相位切换阻抗/力跟踪/混合控制，自适应调节阻抗与力设定值。实现「语义驱动、碰撞感知、力位姿耦合」统一闭环，仍受 $\Delta t_{max}$ 硬截止约束。

**VLA 策略模块**：蒸馏/量化后的 VLA 基座模型（RT-2/Octo/OpenVLA 微调），输入 $(I_t, Q_t, \hat{T}_{ee,t}, \hat{f}_{ext,t}, \Sigma_t^{prev})$，输出 $(T_{ee}^{chunk}, \omega_t)$，墙钟 O(1)。

**碰撞检测模块**：广相位 SDF 网格 O(1) 查询 + 窄相位 GJK-EPA 精确计算 + 学习型动态障碍物预测，输出 $(d_{col}, \nabla d_{col})$，构造几何 CBF $h_{col} = d_{col} - d_{safe}$。

**混合力位姿控制模块**：选择矩阵 $\Lambda(t)$ 切换力控子空间 $S$ 与位姿控制子空间 $S^\perp$，力跟踪 $f_{des} + K_f(f_{des}-\hat{f}_{ext}) + D_f(\dot{f}_{des}-\dot{\hat{f}}_{ext})$，位姿阻抗 $M_d\ddot{e} + D_d\dot{e} + K_d(t)e$，$K_d(t) = K_{base} + \Delta K \cdot \phi(m_t^*, \text{phase})$ 自适应。

**形式化定义**：同 2.1-2.2。

**融合流程**：
FSE（技术融合-技能组合-末端位姿阻抗）→ VCDFC VLA语义解析（动作分块/技能权重）→ VCDFC 碰撞感知规划（SDF/GJK+局部重规划）→ VCDFC 混合力位姿控制（Λ切换+自适应阻抗）→ 实时检查与碰撞增强 CBF 投影 → 最终安全力矩 $\tau_t^{safe}$
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 2 轮设计产物（CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE-VCDFC 视觉-语言-动作/碰撞检测/混合力位姿层，承接 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE）

## 0. 算法伪代码

### 算法 1：ST-Reasoner 时空推理（承接第 4 轮）

```
输入：图像序列 {I_{1:t}}, 用户查询 Q_t, 语言 ID l_t
输出：推理链 R_t, 答案 E_t

1: F_t ← ViT(I_t)
2: H_t ← LSTM-Attention({F_{1:t}})
3: R_t ← Chain-of-Thought(Q_t, H_t, l_t)          // 多语言 CoT
4: E_t ← VQA(I_t, Q_t, l_t)
5: return R_t, E_t
```

### 算法 2：UMLI UniBot 多语言创新交互（承接第 1 轮 UMLI）

```
输入：图像 I_t, 查询 Q_t^{(l_t)}, 推理链 R_t, 需求权重 α_t, 语言 ID l_t,
     冻结 UniBot M_θ, 语言 LoRA 对 {(A^(l), B^(l))}, 安全集 C_safe,
     历史分布 D_past
输出：安全动作 a_t^safe, 创新点 ν_t, 创新分数 n_t, 多语言解释 ξ_t

1: X_t ← Concat(I_t, Q_t^{(l_t)}, R_t, α_t, ℓ(l_t))
2: ΔW^(l_t) ← B^(l_t)·A^(l_t)
3: a_cand ← M_θ(X_t) + ΔW^(l_t)·f(X_t)
4: n_t ← NoveltyScore(R_t, a_cand, D_past)
5: ν_t ← InnovationExtract(R_t, a_cand, D_past)
6: ξ_t ← Decode_Explain(M_θ, X_t, l_t, ν_t)
7: if CBF_Check(a_cand, C_safe) then
8:     a_safe ← a_cand
9: else
10:    a_safe ← QP_Project(a_cand, C_safe)
11: end if
12: return a_safe, ν_t, n_t, ξ_t
```

### 算法 3：ExplainRecovery 可解释恢复（承接第 4 轮）

```
输入：倒地姿态 T_fallen, 障碍 O, 推理链 R_t
输出：解释恢复姿态 T_explain

1: C ← ExtractConstraints(R_t)
2: T_init ← Π_fall(T_fallen) + C
3: q_opt ← QP_optimize(T_init, O, C)
4: T_explain ← FK_body(q_opt)
5: assert Φ_explain(T_explain) ≈ R_t
6: return T_explain
```

### 算法 4：UDM 用户需求映射（承接第 4 轮）

```
输入：用户目标文本 text_goal, 当前姿态 T, 语言 ID l_t
输出：需求权重 α, 调整后的恢复计划

1: α ← UDA(text_goal, l_t)                            // 多语言需求解析
2: w ← softmax(W_dem · α)
3: T_adjusted ← w_safety·T_safety + w_eff·T_eff
4: return α, T_adjusted
```

### 算法 5：InnovationPointExtractor 创新点提炼器（承接第 1 轮 UMLI）

```
输入：推理链 R_t, 候选动作 a_t^{cand}, 历史分布 D_past, 显著性阈值 τ
输出：创新点集 ν_t, 创新分数 n_t

1: ν_t ← ∅
2: for each (R', a') ∈ D_past do
3:     d ← Dist((R_t, a_t^{cand}), (R', a'))
4:     if d > ε then
5:         δ ← ExtractDiff((R_t, a_t^{cand}), (R', a'))
6:         if Significance(δ) > τ then
7:             ν_t ← ν_t ∪ {δ}
8:         end if
9:     end if
10: end for
11: n_t ← |{ (R',a') ∈ D_past : Dist((R_t,a_t^{cand}),(R',a')) > ε }| / |D_past|
12: return ν_t, n_t
```

### 算法 6：CRTM 并发推理-实时控制-材料选型层（承接 CRTM 轮）

```
输入：图像 I_t, 查询 Q_t^(l_t), 推理链 R_t, 需求权重 α_t, 语言 ID l_t,
     冻结 UniBot M_θ, 语言 LoRA 对 {(A^(l), B^(l))}, 材料目录 M,
     控制周期截止 Δt_max, 安全集 C_safe, 历史分布 D_past
输出：安全动作 a_t^safe, 选定材料 m_t^*, 融合推理 R_t^fused,
     实时标记 rt_flag, 多语言解释 ξ_t

1: t_start ← now()
2: // 并发推理：K 条线程并行
3: 并行 for k = 1..K do
4:     R_t^(k) ← ReasonThread_k(X_t, mod_k)          // task/safety/social/material
5:     a_cand^(k) ← M_θ(X_t) + ΔW^(l_t)·f(X_t)
6: end 并行
7: // 材料选型
8: m_t^* ← SelectMaterial(task(Q_t), obj(I_t), M)     // argmin cost s.t. C_mat
9: // 融合推理与动作
10: R_t^fused ← Fuse({R_t^(k)}_{k=1..K})
11: a_cand ← Fuse({a_cand^(k)}_{k=1..K})
12: // 实时截止检查
13: t_elapsed ← now() - t_start
14: if t_elapsed + WCET(SafetyGov) > Δt_max then
15:     rt_flag ← DEADLINE_RISK
16:     a_safe ← a^fast                                // 快速安全兜底
17: else
18:     rt_flag ← OK
19:     if CBF_Check(a_cand, C_safe) then
20:         a_safe ← a_cand
21:     else
22:         a_safe ← QP_Project(a_cand, C_safe)
23:     end if
24: end if
25: ξ_t ← Decode_Explain(M_θ, X_t, l_t, ν_t, m_t^*, rt_flag)
26: return a_safe, m_t^*, R_t^fused, rt_flag, ξ_t
```

### 算法 7：CRTM-DP-IL 决策规划、示教学习与安全性融合层（承接 CRTM-DP-IL 轮）

```
输入：图像 I_t, 查询 Q_t^(l_t), 推理链 R_t, 需求权重 α_t, 语言 ID l_t,
     冻结 UniBot M_θ, 语言 LoRA 对 {(A^(l), B^(l))}, 材料目录 M,
     决策规划horizon H, 演示集 D，学习型 CBF 参数 φ,
     控制周期截止 Δt_max, 安全集 C_safe, 历史分布 D_past
输出：安全动作 a_t^safe, 选定材料 m_t^*, 融合推理 R_t^fused,
     动作序列 π_t, 实时标记 rt_flag, 多语言解释 ξ_t

1: // CRTM 基础层（同算法 6，步骤 1-26）
2: (a_safe_m, m_t^*, R_t^fused, rt_flag, ξ_t) ← CRTM_Algorithm_6(...)
3: // 决策规划：生成长 H 的动作序列
4: π_t ← Plan(R_t^{fused}, m_t^*, s_t, H)           // 层次化任务+动作规划
5: // 示教学习：利用演示集初始化或微调动作
6: if |D| > 0 then
7:     π_t ← π_t + τ · BC_Refine(π_t, D)            // 有限幅度的行为修正
8: end if
9: // 安全性增强：学习型 CBF 投影
10: if h_φ(s_t, a_cand) ≥ 0 then
11:     a_t^{safe} ← a_safe_m                        // 保留 CRTM 的安全投影结果
12: else
13:     a_t^{safe} ← QP_Project_Learned(a_cand, φ)   // 学习型 CBF 投影
14: end if
15: ξ_t ← Decode_Explain(M_θ, X_t, l_t, ν_t, m_t^*, rt_flag, π_t)
16: return a_safe, m_t^*, R_t^fused, π_t, rt_flag, ξ_t
```

### 算法 8：FSE 技术融合-技能组合-末端位姿层（承接 FSE 轮）

```
输入：融合推理 R_t^fused, 选定材料 m_t^*, 动作序列 π_t,
     当前末端位姿 T_ee,t, 六维力矩反馈 f_ft,t, 技能库 L,
     冻结 UniBot M_θ, 控制周期截止 Δt_max, 安全集 C_safe
输出：末端位姿指令 T_ee,t^cmd, 关节力矩 τ_t^safe, 融合末端位姿 \hat{T}_{ee,t},
     外力估计 \hat{f}_{ext,t}, 技能组合 Σ_t, 实时标记 rt_flag

1: t_start ← now()
2: // 技能组合：从技能库选取并串联技能
3: Σ_t ← Compose(R_t^fused, m_t^*, π_t, L)          // [σ_{i_1}, ..., σ_{i_M}]
4: T_ee^{des} ← Waypoints(Σ_t)                      // 末端位姿路点
5: // 技术融合：多源末端位姿与外力估计
6: (\hat{T}_{ee,t}, \hat{f}_{ext,t}) ← FusePose(T_ee^{vis}, T_ee^{prop}, f_ft,t)
7: // 末端位姿阻抗控制
8: e_pose ← log(T_ee^{des} ⊖ \hat{T}_{ee,t})         // SE(3) 位姿误差
9: F_ee ← M_d·ë_pose + D_d·ė_pose + K_d·e_pose + \hat{f}_{ext,t}
10: τ_t ← J^T(\hat{T}_{ee,t}) · F_ee                // 雅可比转置映射到关节力矩
11: // 实时截止检查
12: t_elapsed ← now() - t_start
13: if t_elapsed + WCET(SafetyGov_τ) > Δt_max then
14:     rt_flag ← DEADLINE_RISK
15:     τ_t^safe ← τ^{fast}                           // 快速安全兜底力矩
16: else
17:     rt_flag ← OK
18:     if CBF_Check_τ(τ_t, C_safe) then
19:         τ_t^safe ← τ_t
20:     else
21:         τ_t^safe ← QP_Project_τ(τ_t, C_safe)
22:     end if
23: end if
24: T_ee,t^cmd ← T_ee^{des}
25: return T_ee,t^cmd, τ_t^safe, \hat{T}_{ee,t}, \hat{f}_{ext,t}, Σ_t, rt_flag
```

### 算法 9：VCDFC 视觉-语言-动作 / 碰撞检测 / 混合力位姿层（本轮新增）

```
输入：图像 I_t, 查询 Q_t, 融合推理 R_t^fused, 选定材料 m_t^*, 动作序列 π_t,
     当前关节位置 q_t, 末端位姿 T_ee,t, 六维力矩 f_ft,t,
     技能库 L, 静态/动态障碍物 O_env, O_dyn,
     VLA 模型 π^VLA_θ, 控制周期截止 Δt_max, 安全集 C_safe
输出：末端位姿指令 T_ee,t^cmd, 关节力矩 τ_t^safe, 融合末端位姿 \hat{T}_{ee,t},
     外力估计 \hat{f}_{ext,t}, 技能组合 Σ_t, 碰撞距离 d_col,
     选择矩阵 Λ_t, 实时标记 rt_flag

1: t_start ← now()
2: // 技术融合：多源末端位姿与外力估计（承接 FSE）
3: (\hat{T}_{ee,t}, \hat{f}_{ext,t}) ← FusePose(T_ee^{vis}, T_ee^{prop}, f_ft,t)
4: // VLA 语义解析：开放词汇动作生成或技能权重
5: (T_ee^{chunk}, ω_t) ← VLA_Policy(I_t, Q_t, \hat{T}_{ee,t}, \hat{f}_{ext,t}, Σ_t^{prev})
6: // 技能组合：VLA 权重融合技能库，产出路点
7: Σ_t ← Compose_ω(ω_t, R_t^fused, m_t^*, π_t, L)
8: T_ee^{des,raw} ← Blend(T_ee^{chunk}, Waypoints(Σ_t))   // VLA 分块与技能路点融合
9: // 碰撞检测：配置空间最小距离与梯度
10: (d_col, ∇d_col) ← CollisionCheck(q_t, O_env, O_dyn)
11: h_col ← d_col - d_safe
12: // 碰撞感知规划：若 h_col < 0 则局部修正路点
13: if h_col < 0 then
14:     T_ee^{des} ← LocalReplan(T_ee^{des,raw}, ∇d_col, h_col)
15: else
16:     T_ee^{des} ← T_ee^{des,raw}
17: end if
18: // 任务相位识别与选择矩阵
19: phase_t ← PhaseDetect(Σ_t, \hat{f}_{ext,t}, T_ee^{des})
20: Λ_t ← SelectMatrix(phase_t)                           // 对角 0/1 切换
21: f_des,t, φ_t ← ForceProfile(phase_t, m_t^*)           // 期望力与阻抗调节因子
22: K_d,t ← K_base + ΔK · φ_t                             // 自适应阻抗
23: // 混合力位姿控制
24: e_pose ← log(T_ee^{des} ⊖ \hat{T}_{ee,t})
25: F_ee ← Λ_t · (f_des,t + K_f·(f_des,t - \hat{f}_{ext,t}) + D_f·(ḟ_des,t - \dot{\hat{f}}_{ext,t}))
26:          + (I - Λ_t) · (M_d·ë_pose + D_d·ė_pose + K_d,t·e_pose) + \hat{f}_{ext,t}
27: τ_t ← J^T(\hat{T}_{ee,t}) · F_ee
28: // 实时截止检查
29: t_elapsed ← now() - t_start
30: if t_elapsed + WCET(SafetyGov_{τ,col}) > Δt_max then
31:     rt_flag ← DEADLINE_RISK
32:     τ_t^safe ← τ^{fast}
33: else
34:     rt_flag ← OK
35:     if CBF_Check_τ(τ_t, C_safe) and h_col ≥ 0 then
36:         τ_t^safe ← τ_t
37:     else
38:         τ_t^safe ← QP_Project_{τ,col}(τ_t, C_safe, h_col, ∇d_col)
39:     end if
40: end if
41: T_ee,t^cmd ← T_ee^{des}
42: return T_ee,t^cmd, τ_t^safe, \hat{T}_{ee,t}, \hat{f}_{ext,t}, Σ_t, d_col, Λ_t, rt_flag
```

## 1. 符号表

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $T_{body}$ | 机器人/人体位姿 | SE(3) |
| $\mathcal{S}$ | 场景人物集合 | $\{s_1,...,s_n\}$ |
| $\mathcal{I}$ | 行为意图集合 | {walk, stand, fall, help} |
| $\Pi_{fall}(T)$ | 跌倒姿态投影 | $\mathcal{T}_{standable}$ |
| $V_t = \{I_t, Q_t\}$ | 时空视觉问答输入 | 图像+文本 |
| $R_t$ | 推理链 | $\{r_1,...,r_k\}$ |
| $E_t$ | VQA 答案 | 离散标签 |
| $\mathcal{R}_{causal}$ | 因果恢复约束 | 凸约束集合 |
| $\Phi_{explain}$ | 解释映射 | $T \rightarrow R$ |
| $\Psi_{action}$ | 动作映射 | $R \rightarrow T$ |
| $\alpha$ | 用户需求权重 | $[0,1]^3$ |
| $w$ | 需求优先级 | softmax 向量 |
| $l_t$ | 当前语言 ID | $\mathcal{L} = \{zh, en, ...\}$ |
| $\ell(l_t)$ | 语言嵌入向量 | $\mathbb{R}^{d_{lang}}$ |
| $M_\theta$ | 冻结 UniBot 共享多模态主干 | 参数 $\theta$ 不更新 |
| $A^{(l)}, B^{(l)}$ | 第 $l$ 语言 LoRA 低秩对 | $A^{(l)} \in \mathbb{R}^{d \times r}, B^{(l)} \in \mathbb{R}^{r \times k}$ |
| $\Delta W^{(l)} = B^{(l)}A^{(l)}$ | 第 $l$ 语言权重增量 | $\text{rank} \le r \ll \min(d,k)$ |
| $X_t$ | 多模态多语言输入张量 | $[I_t; Q_t^{(l_t)}; R_t; \alpha_t; \ell(l_t)]$ |
| $a_t^{cand}$ | 候选交互动作 | 动作空间 $\mathcal{A}$ |
| $a_t^{safe}$ | 安全投影动作 | $\mathcal{C}_{safe} \subseteq \mathcal{A}$ |
| $\mathcal{C}_{safe}$ | 控制屏障函数安全集 | $\{a \mid h(a) \ge 0\}$ |
| $h$ | 控制屏障函数 | 标量安全函数 |
| $\xi_t$ | 多语言自然语言解释（含创新点） | 文本 |
| $\nu_t$ | 创新点集 | $\{\delta_1, ..., \delta_m\}$ |
| $n_t$ | 创新分数 | $[0,1]$ |
| $\mathcal{D}_{past}$ | 历史推理-动作分布 | $\{(R', a')\}$ |
| $\mathcal{L}_{cross}$ | 跨语言一致性损失 | 标量 |
| $\mathcal{R}_t = \{R_t^{(k)}\}_{k=1}^K$ | K 条并发推理线程 | 各线程推理结果 |
| $\text{Fuse}$ | 融合算子 | $(\mathbb{R}^d)^K \to \mathbb{R}^d$ |
| $R_t^{fused}$ | 融合推理 | $\mathbb{R}^d$ |
| $g_k$ | 线程门控权重 | $[0,1], \sum_k g_k = 1$ |
| $\mathcal{M} = \{m_1,...,m_K\}$ | 材料目录 | 材料集合 |
| $p(m) = (\mu, E, \rho, ...)$ | 材料属性向量 | $\mathbb{R}^{d_{mat}}$ |
| $m_t^*$ | 选定材料 | $\mathcal{M}$ |
| $\mathcal{C}_{mat}(m)$ | 材料可行性约束 | 约束集 |
| $\Delta t_{max}$ | 控制周期硬截止期限 | 正实数（秒） |
| $\text{WCET}(\text{Alg})$ | 算法最坏情况执行时间 | 正实数（秒） |
| $t_{elapsed}$ | 已耗时 | 正实数（秒） |
| $\mathcal{C}_{rt}$ | 实时可行集 | $\{\text{schedule} \mid \text{WCET} \le \Delta t_{max}\}$ |
| $a^{fast}$ | 快速安全兜底动作 | $\mathcal{C}_{safe}$ |
| $\text{rt\_flag}$ | 实时标记 | $\{\text{OK}, \text{DEADLINE\_RISK}\}$ |
| $\Pi_t$ | 决策规划输出 | 动作序列 $[a_t, ..., a_{t+H}]$ |
| $H$ | 规划horizon | 正整数 |
| $\mathcal{D}$ | 演示集 | $\{(s_i, a_i^{demo})\}$ |
| $N$ | 演示规模 | $|\mathcal{D}|$ |
| $\pi_{init}(a|s)$ | 行为克隆策略 | 条件分布 |
| $h_\phi(s,a)$ | 学习型 CBF | 神经网络参数化安全函数 |
| $\mathcal{C}_{safe}^{IL}$ | 学习型安全集 | $\{a \mid h_\phi(s,a) \ge 0\}$ |
| $a^{demo}_{safe}$ | 演示导向安全动作 | $\mathcal{C}_{safe}^{IL}$ |
| $\tau$ | IL 修正幅度 | $[0,1]$ |
| $\text{BC}$ | 行为克隆 | 最小化 $\mathcal{L}_{IL}$ |
| $QP_{Learn}$ | 学习型 QP 投影 | 基于 $h_\phi$ 的 QP |
| $T_{ee} \in SE(3)$ | 末端位姿 | SE(3) |
| $T_{ee}^{vis}, T_{ee}^{prop}$ | 视觉/本体感知末端位姿 | SE(3) |
| $f_{ft,t} \in \mathbb{R}^6$ | 六维力-力矩反馈 | $\mathbb{R}^6$ |
| $\hat{T}_{ee,t}$ | 融合末端位姿估计 | SE(3) |
| $\hat{f}_{ext,t} \in \mathbb{R}^6$ | 估计外力 | $\mathbb{R}^6$ |
| $\mathcal{L} = \{\sigma_i\}_{i=1}^S$ | 参数化技能库 | 技能集合 |
| $\sigma_i = (\text{pre}_i, \text{eff}_i, \mathcal{T}_{ee,i}, Z_i)$ | 第 $i$ 个技能 | 元组 |
| $\mathcal{T}_{ee,i} = [T_{ee,1}, ..., T_{ee,L_i}]$ | 技能 $i$ 的末端位姿路点 | SE(3) 序列 |
| $Z_i = (M_d, D_d, K_d)$ | 技能 $i$ 的阻抗参数 | 惯性/阻尼/刚度 |
| $\Sigma_t = [\sigma_{i_1}, ..., \sigma_{i_M}]$ | 技能组合序列 | 技能序列 |
| $T_{ee}^{des} \in SE(3)$ | 期望末端位姿 | SE(3) |
| $e_{pose} \in \mathfrak{se}(3)$ | 末端位姿误差 | 李代数向量 |
| $F_{ee} \in \mathbb{R}^6$ | 末端空间力指令 | $\mathbb{R}^6$ |
| $J(\hat{T}_{ee,t}) \in \mathbb{R}^{6 \times n_j}$ | 末端雅可比矩阵 | $\mathbb{R}^{6 \times n_j}$ |
| $\tau_t \in \mathbb{R}^{n_j}$ | 关节力矩输出 | $\mathbb{R}^{n_j}$ |
| $\tau^{fast} \in \mathcal{C}_{safe}$ | 快速安全兜底力矩 | $\mathcal{C}_{safe}$ |
| $\text{FusePose}$ | 技术融合算子 | $(SE(3))^2 \times \mathbb{R}^6 \to SE(3) \times \mathbb{R}^6$ |
| $\text{Compose}$ | 技能组合算子 | $(\mathbb{R}^d, \mathcal{M}, \pi_t, \mathcal{L}) \to \Sigma_t$ |
| $\text{Impedance}$ | 阻抗控制算子 | $(\mathfrak{se}(3), \mathbb{R}^6, Z_i) \to \mathbb{R}^6$ |
| $\text{QP\_Project}_\tau$ | 末端空间力安全集投影 QP | $\mathbb{R}^6 \to \mathcal{C}_{safe}$ |
| $\pi^{VLA}_\theta$ | VLA 基座模型参数 | 冻结/LoRA 微调 |
| $T_{ee}^{chunk} \in SE(3)^{H_c}$ | VLA 输出末端位姿动作分块 | $H_c$ 分块长度 |
| $\omega_t \in \Delta^{S-1}$ | VLA 输出技能库软选择权重 | 单纯形 |
| $\mathcal{O}_{env}, \mathcal{O}_{dyn}$ | 静态/动态障碍物几何集合 | 网格/基元/点云 |
| $d_{col}(q)$ | 配置空间最小符号距离 | $\mathbb{R}$ |
| $\nabla d_{col}(q) \in \mathbb{R}^{n_j}$ | 碰撞距离对关节位置梯度 | $\mathbb{R}^{n_j}$ |
| $h_{col}(q) = d_{col}(q) - d_{safe}$ | 碰撞 CBF 函数 | $\mathbb{R}$ |
| $\Lambda(t) \in [0,1]^{6\times 6}$ | 选择矩阵，对角 1 力控 0 位姿控 | 对角矩阵 |
| $f_{des}(t) \in \mathbb{R}^6$ | 期望接触力轨迹 | $\mathbb{R}^6$ |
| $K_f, D_f \in \mathbb{R}^{6\times 6}$ | 力跟踪增益 | 对角正定 |
| $\phi(m_t^*, \text{phase}) \in [0,1]$ | 材料与相位相关阻抗调节因子 | $[0,1]$ |
| $\text{VLA\_Policy}$ | VLA 策略算子 | $(\mathcal{I}, \mathcal{L}, SE(3), \mathbb{R}^6, \Delta^{S-1}) \to SE(3)^{H_c} \times \Delta^{S-1}$ |
| $\text{CollisionCheck}$ | 碰撞检测算子 | $(\mathbb{R}^{n_j}, \mathcal{O}_{env}, \mathcal{O}_{dyn}) \to \mathbb{R} \times \mathbb{R}^{n_j}$ |
| $\text{HybridControl}$ | 混合力位姿控制算子 | $(\mathfrak{se}(3), \mathbb{R}^6, \Lambda, f_{des}, K_f, D_f, K_d, D_d, M_d) \to \mathbb{R}^6$ |
| $\text{QP\_Project}_{\tau,col}$ | 带碰撞约束力矩安全集投影 QP | $\mathbb{R}^{n_j} \to \mathcal{C}_{safe} \cap \{h_{col}\ge 0\}$ |
| $\text{Compose}_\omega$ | VLA 权重融合技能组合 | $(\Delta^{S-1}, \mathbb{R}^d, \mathcal{M}, \Pi, \mathcal{L}) \to \Sigma_t$ |
| $\text{Blend}$ | VLA 分块与技能路点融合 | $SE(3)^{H_c} \times SE(3)^* \to SE(3)^*$ |
| $\text{PhaseDetect}$ | 任务相位检测 | $(\Sigma_t, \mathbb{R}^6, SE(3)) \to \text{phase}$ |
| $\text{SelectMatrix}$ | 相位到选择矩阵映射 | $\text{phase} \to \Lambda$ |
| $\text{ForceProfile}$ | 相位与材料到力曲线/调节因子 | $(\text{phase}, \mathcal{M}) \to (f_{des}, \phi)$ |
| $\text{LocalReplan}$ | 碰撞感知局部重规划 | $(SE(3)^*, \mathbb{R}^{n_j}, \mathbb{R}) \to SE(3)^*$ |

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| ST-Reasoner | O(T·N²) | O(T·d) | Edge |
| UMLI UniBot forward | O(L·d²) | O(d) | Edge/Cloud |
| UMLI MLoRA 适配 | O(|L|·r·d) | O(|L|·r·(d+k)) | Edge |
| CRTM 并发推理 | O(K·T_reason) 计算，墙钟 O(T_reason)（K 核） | O(K·d) | Edge |
| CRTM 材料选型 | O(|M|·d_mat) | O(|M|·d_mat) | Edge |
| CRTM 融合 | O(K·d) | O(d) | Edge |
| RealTimeGuard 截止检查 | O(1) | O(1) | Edge |
| InnovationPointExtractor | O(|D_past|·d) | O(|D_past|·d) | Edge/Cloud |
| Safety Governor QP | O(m³) | O(m²) | Edge |
| ExplainRecovery QP | O(n³) | O(n²) | Edge |
| UDM | O(d_text) | O(d_text) | Edge |
| CRTM-DP-IL 决策规划 | O(H·d_plan) | O(d_plan) | Edge |
| CRTM-DP-IL 示教学习 | O(N·d_feat) | O(N·d_feat) | Edge/Cloud |
| CRTM-DP-IL 安全增强 | O(p³) | O(p²) | Edge |
| FSE 技能组合 | O(S·d_skill) | O(S·d_skill) | Edge |
| FSE 技术融合 | O(1) | O(1) | Edge |
| FSE 末端位姿控制 | O(n_j²) | O(n_j) | Edge |
| FSE 安全力矩 QP | O(m³) | O(m²) | Edge |
| VCDFC VLA 推理 | O(L_vla·d²) 计算，墙钟 O(1) 蒸馏后 | O(d) | Edge/Cloud |
| VCDFC 碰撞检测 | O(1) SDF查询 + O(log n) GJK | O(N_voxel) SDF网格 | Edge |
| VCDFC 混合力位姿控制 | O(n_j²) | O(n_j) | Edge |
| VCDFC 碰撞约束 QP | O((m+n_col)³) | O((m+n_col)²) | Edge |

VCDFC 新增可训练参数：VLA LoRA 适配器 + 相位检测头 + 力曲线预测头，远小于 VLA 主干。

## 3. 实验设计

### 3.1 并发推理与实时控制实验（CRTM 轮，保留）

- **设置**：构建多任务人机协作数据集，覆盖任务规划/安全检查/社交规范/材料感知四个推理线程，控制周期截止 Δt_max 设为 50ms/20ms/10ms
- **任务**：给定图像+查询，并行运行 K 条推理线程，融合输出安全动作，验证实时截止与安全兜底
- **指标**：控制周期超时率（应为 0）、墙钟推理时间、融合动作与单线程动作的一致性、安全违约率（应为 0）、快速兜底触发率
- **方法**：串行单线程 vs CRTM 并发 vs CRTM 并发+实时兜底

### 3.2 材料选型实验（CRTM 轮，保留）

- **设置**：构建材料-任务配对数据集，覆盖玻璃/橡胶/金属/织物等材料与抓握/推置/递交等任务
- **任务**：给定任务与对象，自动选型材料并生成相应抓握力与接触模式
- **指标**：选型准确率、抓握成功率、滑落率、对象损伤率
- **方法**：材料盲选基线 vs MaterialSelector 感知选型

### 3.5 CRTM-DP-IL 实验（CRTM-DP-IL 轮，保留）

- **设置**：构建决策规划与示教学习数据集，涵盖多材料-任务配对下的动作序列演示，控制周期截止 Δt_max 设为 50ms/20ms/10ms
- **任务**：给定图像+查询，运行 CRTM-DP-IL 层，验证动作序列生成、演示迁移效果与实时满足率
- **指标**：规划成功率（任务在 H 步内完成）、演示迁移收益（IL 与纯 RL 的性能差距）、实时满足率（π_t 生成时间 ≤ Δt_max - WCET）、安全违约率（应为 0）、动作序列折扣回报
- **方法**：CRTM-DP-IL vs CRTM 基线 vs CRTM-DP-IL w/o IL vs CRTM-DP-IL w/o Planning

### 3.6 FSE 技术融合-技能组合-末端位姿实验（FSE 轮，保留）

- **设置**：构建技能组合与末端位姿控制数据集，覆盖抓握/放置/推动/滑移/交接五种技能与多源感知（视觉/本体感知/六维力矩），控制周期截止 Δt_max 设为 50ms/20ms/10ms
- **任务**：给定图像+查询，运行 FSE 层，验证多源位姿融合精度、技能组合可执行性、末端位姿跟踪误差、实时满足率
- **指标**：末端位姿估计误差（mm/度）、技能组合成功率、末端位姿跟踪 RMSE、接触力超限率、实时满足率（τ_t 生成时间 ≤ Δt_max - WCET）、安全违约率（应为 0）
- **方法**：单源位姿 vs FSE 三源融合 vs FSE+阻抗控制；无技能库 vs FSE 技能组合

### 3.7 VCDFC VLA/碰撞检测/混合力位姿实验（VCDFC 轮，新增）

- **设置**：构建开放词汇操作与碰撞避障数据集，覆盖 50+ 自然语言任务指令、动态障碍物轨迹、抓握-组装-插拔全相位力控，控制周期截止 Δt_max 设为 50ms/20ms/10ms
- **任务**：给定图像+开放词汇指令，运行 VCDFC 层，验证 VLA 零样本泛化、碰撞检测召回率、混合力位姿跟踪精度、实时满足率
- **指标**：VLA 零样本任务成功率、动作分块轨迹平滑度（加速度 RMS）、碰撞检测召回率（> 99.9%）/误报率（< 0.1%）、碰撞避障成功率、力跟踪 RMSE（< 0.5N/0.05Nm）、位姿跟踪 RMSE（< 5mm/2°）、切换相位平滑度（Λ 切换无振荡）、实时满足率（> 95%）、安全违约率（= 0）
- **方法**：FSE 基线 vs FSE+VLA vs FSE+CollisionGuard vs FSE+HybridControl vs 完整 VCDFC；蒸馏 VLA vs 完整 VLA；SDF-only vs SDF+GJK vs 学习型预测器

### 3.3 承接实验（UMLI，保留）

- **多语言安全交互**：跨语言动作一致性、安全违约率、MLoRA 参数占比
- **创新点提炼**：精确率/召回率/F1
- **CBF 安全治理**：安全集前向不变率、投影扰动、响应延迟
- **CRTM-DP-IL 决策规划**：规划成功率、Horizon 有效性、动作序列可达性
- **CRTM-DP-IL 示教学习**：演示迁移收益、策略初始化质量、演示覆盖度

### 3.4 承接实验（第 4 轮，保留）

- **时空推理**：EPIC-KITCHENS，跌倒提前 3s VQA，答案-行动一致性 > 85%
- **可解释恢复**：ANYMal C 实机，100 次带解释恢复，KL < 0.05
- **用户需求**：200 条自然语言目标，需求分类准确率 > 90%

## 4. 验证路径

1. **仿真阶段**：PyBullet + MuJoCo，构造 10k Episodes 开放词汇多任务场景（含动态障碍物、对抗候选动作、材料-任务配对、组装插拔力控）
2. **CRTM 适配**：验证并发推理墙钟时间 ≤ 单线程，实时超时率 = 0，安全违约率 = 0（经治理器后）
3. **材料选型**：在材料-任务数据集上验证选型准确率 > 85%、抓握成功率 > 90%
4. **实时性**：控制周期 Δt_max 下超时率 = 0，快速兜底 $a^{fast} \in \mathcal{C}_{safe}$
5. **CRTM-DP-IL 适配**：验证决策规划成功率 > 80%（H 步任务完成）、示教学习迁移收益显著（p < 0.05 vs 纯 RL）、实时满足率 > 95%（π_t 生成时间满足截止期限）、增强型 CBF 前向不变率 > 98%
6. **FSE 适配**：验证末端位姿估计误差 < 5mm/2°、技能组合成功率 > 85%、末端位姿跟踪 RMSE < 10mm/3°、实时满足率 > 95%、安全违约率 = 0
7. **VCDFC 适配**：验证 VLA 零样本成功率 > 70%（50+ 任务）、碰撞检测召回率 > 99.9%、力跟踪 RMSE < 0.5N/0.05Nm、相位切换无振荡、实时满足率 > 95%、安全违约率 = 0
8. **端到端**：ANYMal C / FR3 实机，完成「开放词汇指令理解、并发多任务推理、实时控制、材料选型、决策规划、示教学习、技能组合、碰撞感知避障、混合力位姿全相位操作」任务，用户满意度 > 4.5/5

## 5. 集成流程图

```
┌────────────────────────────────────────────────────────────────────────────────┐
│    CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE-VCDFC 整合图                       │
├────────────────────────────────────────────────────────────────────────────────┤
│  1. PoseIntentNet → 检测姿态意图                                                │
│  2. FallRecovery → 生成恢复轨迹                                                 │
│  3. SocialNormNet → 判断社交约束                                                │
│  4. ST-Reasoner → 时空视觉问答（多语言），生成推理链 R_t                        │
│  5. UDM → 解析用户需求权重 α_t（多语言）                                        │
│  6. UMLI (UniBot+MLoRA) → 用 X_t 生成 a_cand, ξ_t, 创新点 ν_t, 分数 n_t         │
│  7. CRTM 并发推理 → K 条线程并行（task/safety/social/material）                 │
│  8. CRTM 材料选型 → SelectMaterial 产出 m_t^*                                    │
│  9. CRTM 融合 → Fuse 产出 R_t^fused, a_cand                                     │
│ 10. RealTimeGuard → 截止检查 rt_flag，超时输出 a^fast                            │
│ 11. Safety Governor (CBF) → a_cand → 安全集投影 → a_t^safe                      │
│ 12. CRTM-DP-IL 决策规划 → 生成动作序列 π_t                                      │
│ 13. CRTM-DP-IL 示教学习 → 演示迁移初始化/微调 π_t                               │
│ 14. CRTM-DP-IL 学习型 CBF → 安全增强投影 → a_t^safe                             │
│ 15. FSE 技术融合 → 视觉/本体感知/六维力矩融合 → \hat{T}_{ee,t}, \hat{f}_{ext,t}  │
│ 16. FSE 技能组合 → 从技能库 L 选取 Σ_t，产出末端位姿路点 T_ee^{des}             │
│ 17. FSE 末端位姿控制 → 阻抗控制 F_ee，雅可比映射 → 关节力矩 τ_t                 │
│ 18. FSE 实时检查与 CBF 投影 → τ_t^safe                                          │
│ 19. VCDFC VLA 语义解析 → 蒸馏 VLA 输出动作分块 T_ee^{chunk} 与技能权重 ω_t       │
│ 20. VCDFC 碰撞感知规划 → SDF/GJK 碰撞距离 d_col、梯度 ∇d_col、局部重规划       │
│ 21. VCDFC 混合力位姿控制 → 相位检测 PhaseDetect、选择矩阵 Λ_t、自适应阻抗 K_d,t │
│ 22. VCDFC 实时检查与碰撞增强 CBF 投影 → τ_t^safe                                │
│ 23. 输出：语义驱动、碰撞感知、力位姿耦合、安全、多语言、可解释、并发、实时、    │
│      材料感知、技能组合、开放词汇泛化的交互动作与力矩                             │
└────────────────────────────────────────────────────────────────────────────────┘
<!-- ARTIFACT:END -->