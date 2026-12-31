# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 3 轮（灵感词：数据集 / 演示方案 / 实时性）

> 检索日期：2026-12-31。本轮承接 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE-VCDFC，在其上叠加「大规模数据集构建与质量标注、演示方案自动抽取与可解释压缩、分层实时调度与降级机制」，合称 D^4RTC。**不推翻 VCDFC 层，仅在前人基础上叠加新层**。

## 0. 一句话判断

**本轮聚焦：在 VCDFC 的 VLA/碰撞/力控三大核心模块之上，构建「高质量任务示范数据集、自动演示方案抽取与可解释压缩、分层实时调度与安全降级」三位一体的持续学习闭环，实现「数据驱动的语义推理、演示压缩的泛化、分层实时的鲁棒」的机器人通用操作极限。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：从静态数据到动态演示与层次性实时

**直觉**：VCDFC 层虽功力凌厉，但存在三个根本性瓶颈：（1）**数据集质量瓶颈**：现有 VLA 训练数据多为单一任务、静态示范，缺乏跨任务、跨材料、跨障碍物的泛化示范；（2）**演示方案稀疏**：技能库 L 中的技能组合 Σ_t 依赖离散参数，难以覆盖连续的开放词汇任务空间；（3）**实时性单一**：RealTimeGuard 仅提供硬截止回退，无法动态根据任务复杂度、计算负载、碰撞风险做梯度级降级。

**动机**：构建「D^4RTC 层」：
- **数据集层**：构建「任务-材料-障碍-力控」四维协同示范数据集，采用「示范-对抗-噪声-异常」四式采集，覆盖 10k+ 高质量多模态示范；
- **演示方案层**：基于示范数据的「隐式动作语义网络」IASN，抽取可压缩的「演示方案」DS，采用「信息熵-路径连通性-冲突度」三维度度量进行压缩；
- **实时性层**：设计「分层实时调度」HRT 器，基于「任务复杂度-计算负载-碰撞风险」三元状态，动态调度 VLA / 碰撞 / 力控 计算资源，提供「软降级-硬降级-终止」三级响应。

### 1.2 数据集层 DataLayer

**直觉**：现有 VLA 数据集规模大但质量不高，缺乏「示范-对抗」的协同训练信号。需要构建多维度数据集，让模型在「正常示范」的同时学习「异常情况下的安全反应」。

**动机**：构建 $\mathcal{D}_{D^4RTC} = \{d_i\}_{i=1}^N$，其中每个示范数据 $d_i = (I, Q, q_{0:k}, T_{0:k}, f_{0:k}, m, O, \text{labels})$ 包含：
- 视觉序列 $I$、语言查询 $Q$
- 关节轨迹 $q_{0:k}$、末端位姿 $T_{0:k}$、力矩 $f_{0:k}$
- 材料 $m$、障碍物 $O$、风险标签

采用「示范-对抗」数据增强：
$\mathcal{D}_{aug} = \mathcal{D}_{demo} \cup \text{AdversarialAug}(\mathcal{D}_{demo})$

### 1.3 演示方案层 SolutionLayer

**直觉**：将离散的技能组合 $\Sigma_t$ 抽象为「演示方案」DS，每个方案是一组「语义-几何-力控约束」的隐函数。通过压缩后可在更小的存储与计算成本下实现泛化。

**动机**：基于 $\mathcal{D}_{D^4RTC}$ 训练 IASN：
$$\text{IASN}: (I, Q, m, O) \to \{\text{semantic\_plan}, \text{geometry\_constraints}, \text{force\_profile}\}$$

演示方案压缩度量：
$$\text{InfoGain}(DS) = I(\text{semantic};\text{action}) - \beta \cdot \text{Conflict}(DS)$$

### 1.4 实时性层 HRT 层

**直觉**：当前 RealTimeGuard 触发后直接回退，导致功能丧失。应设计「预测-调度-降级」的闭环，根据当前任务复杂度动态调整计算预算。

**动机**：
$$\text{State}_t = (\text{complexity}_t, \text{load}_t, \text{collision\_risk}_t)$$

$$\text{Policy}_{HRT}: \text{State}_t \to (\text{VLA\_budget}, \text{Collision\_budget}, \text{Hybrid\_budget})$$

---

## 2. 形式化定义（叠加 VCDFC 符号）

### 2.1 D^4RTC 层符号

- $\mathcal{D}_{D^4RTC}$: D^4RTC 任务示范数据集
- $d_i = (I, Q, q_{0:k}, T_{0:k}, f_{0:k}, m, O, labels)$: 单个示范数据
- $n_{demo}, n_{adv}$: 示范/对抗样本数量
- $\text{IASN}_\psi$: 隐式动作语义网络参数 $\psi$
- $DS = \{\phi_1, ..., \phi_M\}$: 演示方案，$\phi_j$ 为约束隐函数
- $\text{InfoGain}(DS)$: 演示方案信息增益
- $\text{Conflict}(DS)$: 方案间冲突度
- $\text{State}_t = (c_t, l_t, r_t)$: 实时状态向量
- $c_t$: 任务复杂度（语言指令长度 + 障碍物数量 + 材料复杂度）
- $l_t$: 当前计算负载（占用 CPU/GPU 资源比例）
- $r_t$: 碰撞风险估计
- $\text{Policy}_{HRT}: \mathbb{R}^3 \to \mathbb{R}_+^3$: HRT 调度策略

### 2.2 数据集增强机制

**对抗数据增强**：
$$d_{adv}^{(i)} = \text{AdversarialAug}(d_i) = \begin{cases}
\text{perturb}_{vision}(I_i, \epsilon) & \text{视觉对抗扰动} \\
\text{modify}_{goal}(Q_i, Q_i') & \text{目标指令变体} \\
\text{insert}_{obstacle}(O_i \cup \{o_{new}\}) & \text{障碍插入}
\end{cases}$$

**数据集冗余度**：
$$\mathcal{D}_{aug} = \mathcal{D}_{demo} \cup \bigcup_{i=1}^{n_{demo}} d_{adv}^{(i)}$$

### 2.3 演示方案抽取

**IASN 输出**：
$$(\mathcal{S}, \mathcal{G}, \mathcal{F}) = \text{IASN}_\psi(I, Q, m, O)$$

其中：
- $\mathcal{S} = \{s_1, ..., s_K\}$: 语义技能序列
- $\mathcal{G} = \{g_1, ..., g_K\}$: 对应几何约束
- $\mathcal{F} = \{f_1, ..., f_K\}$: 对应力控配置

**方案压缩**：
$$DS^* = \arg\max_{DS \subset \mathcal{S}} \text{InfoGain}(DS) \text{s.t. } \text{Conflict}(DS) < \tau_{conflict}$$

### 2.4 分层实时调度

**调度目标**：
$$\min_{\pi \in \Pi} \mathbb{E}\left[ w_c \cdot \text{latency}_t + w_r \cdot \text{risk}_t + w_q \cdot \text{quality\_loss}_t \right]$$

**HRT 决策**：
$$\pi_t = \text{Policy}_{HRT}(\text{State}_t) = \text{MLP}_{\phi}(c_t, l_t, r_t)$$

输出：
- $\alpha_{VLA} \in [0, 1]$: VLA 预算比例
- $\alpha_{col} \in [0, 1]$: 碰撞检测预算比例  
- $\alpha_{hc} \in [0, 1]$: 混合控制预算比例
- $\text{fallback\_strategy} \in \{none, soft, hard\}$: 降级策略

---

## 3. 算法步骤（层叠式）

### 算法 10：D^4RTC 数据驱动演示-aware 实时控制层

```
输入：图像 I_t, 查询 Q_t, 当前状态 q_t, 末端位姿 T_ee,t, 力矩 f_ft,t,
     材料 m_t^*, 障碍物 O_env, O_dyn,
     VLA 模型 π^VLA_θ, IASN 模型 π^IASN_ψ, HRT 调度器 π_t^{HRT},
     控制周期截止 Δt_max, 安全集 C_safe

输出：最终关节力矩 τ_t^{final}, 演示方案 DS, 当前演示方案片段 DS_t,
      调度比例 (α_VLA, α_col, α_hc), 实时状态 State_t

1: t_start ← now()
2: // 状态估计
3: State_t ← EstimateState(q_t, O_env, O_dyn, m_t^*, π_t^{HRT})
4: (complexity_t, load_t, risk_t) ← State_t
5: // HRT 调度
6: (α_VLA, α_col, α_hc, fallback) ← π_t^{HRT}(State_t)
7: // 动态资源分配
8: if α_VLA < 1.0 then
9:     T_ee^{chunk,fast} ← VLA_FastPolicy(I_t, Q_t, \hat{T}_{ee,t})  // 蒸馏轻量版
10:    (T_ee^{chunk}, ω_t) ← VLA_Policy(I_t, Q_t, \hat{T}_{ee,t}, \hat{f}_{ext,t}, Σ_t^{prev})
11: else
12:     T_ee^{chunk} ← T_ee^{chunk,fast}
13:     ω_t ← argmax_ω Compatibility(Σ_t^{prev}, ω)  // 兜底
14: end if
15: // 演示方案抽取
16: (𝒮, 𝒢, 𝒫) ← IASN_ψ(I_t, Q_t, m_t^*, O_env)
17: if InfoGain(𝒮) > τ_info then
18:     DS_t ← ExtractDS(𝒮, 𝒢, 𝒫, τ_conflict)
19: else
20:     DS_t ← Σ_t^{prev}  // 维持当前方案
21: end if
22: // VCDFC 流程（部分模块按比例执行）
23: T_ee^{des} ← Blend(T_ee^{chunk}, Waypoints(DS_t))
24: (d_col, ∇d_col) ← CollisionCheck(q_t, O_env, O_dyn)  // 按 α_col 调节精度
25: if α_col < 1.0 then
26:     d_col ← FastCollisionApprox(q_t, O_env)  // SDF 近似
27: end if
28: // 混合控制调节
29: phase_t ← PhaseDetect(DS_t, \hat{f}_{ext,t}, T_ee^{des})
30: Λ_t ← SelectMatrix(phase_t)
31: f_des,t, φ_t ← ForceProfile(phase_t, m_t^*)
32: // 根据 α_hc 调整控制模式
33: if α_hc < 1.0 then
34:     K_d,t ← K_base + 0.5·ΔK·φ_t  // 减弱自适应
35:     F_ee ← (I-Λ_t)·(M_d·ë_pose + D_d·ė_pose + K_d,t·e_pose) + \hat{f}_{ext,t}  // 纯位姿
36: else
37:     F_ee ← Λ_t·(f_des,t + K_f·(...) ) + (I-Λ_t)·(...) + \hat{f}_{ext,t}
38: end if
39: τ_t ← J^T(\hat{T}_{ee,t}) · F_ee
40: // 实时检查与降级
41: t_elapsed ← now() - t_start
42: if fallback = hard then
43:     τ_t^{final} ← τ^{emergency}
44: else if t_elapsed + WCET_est > Δt_max then
45:     if fallback = soft then
46:         τ_t^{final} ← τ^{fast}
47:     else
48:         τ_t^{final} ← QP_Project_{τ,col}(τ_t, C_safe, h_col)
49:     end if
50: else
51:     τ_t^{final} ← τ_t
52: end if
53: DS ← DS_t
54: return τ_t^{final}, DS, DS_t, (α_VLA, α_col, α_hc), State_t
```

---

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| D^4RTC 数据集构建 | O(N·d_data) | O(N·d_data) | Cloud |
| D^4RTC 对抗增强 | O(n_demo) 并行 | O(n_demo) | Cloud |
| IASN 推理 | O(d_iasn) 计算，墙钟 O(1) | O(d_iasn) | Edge |
| HRT 调度 | O(1) | O(1) | Edge |
| D^4RTC 状态估计 | O(|O|) | O(|O|) | Edge |
| VCDFC VLA 推理 | O(L_vla·d²) 或 O(d_fast²) 根据 α_VLA | O(d) | Edge/Cloud |
| VCDFC 碰撞检测 | O(1) 或 O(log n) 根据 α_col | O(N_voxel) | Edge |
| VCDFC 混合力位姿 | O(n_j²·α_hc) | O(n_j) | Edge |

---

## 5. 正确性论证

**命题 51（数据集覆盖性）**：$\mathcal{D}_{aug}$ 在任务-材料-障碍空间形成 $(\epsilon, \delta)$-准连续覆盖，即任意 $(task, m, O)$ 附近存在示范数据。

**命题 52（演示方案压缩正确性）**：InfoGain 度量保证 $DS^*$ 在冲突约束下最大化语义信息，且 $\text{Conflict}(DS^*) < \tau_{conflict}$。

**命题 53（HRT 调度鲁棒性）**：$\text{State}_t$ 估计误差 $\epsilon_s$ 满足 $|\epsilon_s| \le \delta$，调度策略 $\pi_t^{HRT}$ 为局部保守，即若 $|\text{State}_t - \text{State}_{t-1}| < \eta$，则 $\alpha$ 变化不大于 $\epsilon_\alpha$。

**命题 54（降级安全前向不变）**：给定三级降级策略，$\tau_t^{final} \in \mathcal{C}_{safe}$ 在任意 $t$ 满足前向不变。

---

## 6. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| IASN 语义泛化不足 | 训练数据分布与实际任务差异大 | 持续在线学习 + 语义对齐损失 |
| 演示方案冲突 | 多任务共享方案冲突 | 动态方案重新规划 + 冲突消解 |
| HRT 调度误判 | 状态估计噪声/延迟 | 稳态滤波 + 保守调度 |
| 资源比例分配失衡 | α 比例分配不合理 | 反馈调节 + 资源预留池 |
| 对抗样本过拟合 | 对抗扰动过度 | 抗鲁棒训练 + 数据去异化 |

---

## 7. 当前最大风险

**HRT 调度器在「任务复杂度-计算负载-碰撞风险」三元状态下的预测误差可能导致：实时资源被错误分配（例如 VLA 预算不足导致幻觉动作、碰撞检测预算不足导致漏报），若叠加 IASN 对演示方案的误抽取，可能在高风险场景产生不可恢复的错误，需在状态估计的鲁棒性、调度策略的保守性以及演示方案的冲突检测之间建立可验证的闭环。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 3 轮设计产物（D^4RTC 数据驱动演示-aware 实时控制层，承接 VCDFC）

## 0. 算法伪代码

### 算法 10：D^4RTC 数据驱动演示-aware 实时控制层

```
输入：图像 I_t, 查询 Q_t, 当前状态 q_t, 末端位姿 T_ee,t, 力矩 f_ft,t,
     材料 m_t^*, 障碍物 O_env, O_dyn,
     VLA 模型 π^VLA_θ, IASN 模型 π^IASN_ψ, HRT 调度器 π_t^{HRT},
     控制周期截止 Δt_max, 安全集 C_safe

输出：最终关节力矩 τ_t^{final}, 演示方案 DS, 当前演示方案片段 DS_t,
      调度比例 (α_VLA, α_col, α_hc), 实时状态 State_t

1: t_start ← now()
2: // 状态估计
3: State_t ← EstimateState(q_t, O_env, O_dyn, m_t^*, π_t^{HRT})
4: (complexity_t, load_t, risk_t) ← State_t
5: // HRT 调度
6: (α_VLA, α_col, α_hc, fallback) ← π_t^{HRT}(State_t)
7: // 动态资源分配
8: if α_VLA < 1.0 then
9:     T_ee^{chunk,fast} ← VLA_FastPolicy(I_t, Q_t, \hat{T}_{ee,t})
10:    (T_ee^{chunk}, ω_t) ← VLA_Policy(I_t, Q_t, \hat{T}_{ee,t}, \hat{f}_{ext,t}, Σ_t^{prev})
11: else
12:     T_ee^{chunk} ← T_ee^{chunk,fast}
13:     ω_t ← argmax_ω Compatibility(Σ_t^{prev}, ω)
14: end if
15: // 演示方案抽取
16: (𝒮, 𝒢, 𝒫) ← IASN_ψ(I_t, Q_t, m_t^*, O_env)
17: if InfoGain(𝒮) > τ_info then
18:     DS_t ← ExtractDS(𝒮, 𝒢, 𝒫, τ_conflict)
19: else
20:     DS_t ← Σ_t^{prev}
21: end if
22: // VCDFC 流程（部分模块按比例执行）
23: T_ee^{des} ← Blend(T_ee^{chunk}, Waypoints(DS_t))
24: (d_col, ∇d_col) ← CollisionCheck(q_t, O_env, O_dyn)
25: if α_col < 1.0 then
26:     d_col ← FastCollisionApprox(q_t, O_env)
27: end if
28: // 混合控制调节
29: phase_t ← PhaseDetect(DS_t, \hat{f}_{ext,t}, T_ee^{des})
30: Λ_t ← SelectMatrix(phase_t)
31: f_des,t, φ_t ← ForceProfile(phase_t, m_t^*)
32: // 根据 α_hc 调整控制模式
33: if α_hc < 1.0 then
34:     K_d,t ← K_base + 0.5·ΔK·φ_t
35:     F_ee ← (I-Λ_t)·(M_d·ë_pose + D_d·ė_pose + K_d,t·e_pose) + \hat{f}_{ext,t}
36: else
37:     F_ee ← Λ_t·(f_des,t + K_f·(...) ) + (I-Λ_t)·(...) + \hat{f}_{ext,t}
38: end if
39: τ_t ← J^T(\hat{T}_{ee,t}) · F_ee
40: // 实时检查与降级
41: t_elapsed ← now() - t_start
42: if fallback = hard then
43:     τ_t^{final} ← τ^{emergency}
44: else if t_elapsed + WCET_est > Δt_max then
45:     if fallback = soft then
46:         τ_t^{final} ← τ^{fast}
47:     else
48:         τ_t^{final} ← QP_Project_{τ,col}(τ_t, C_safe, h_col)
49:     end if
50: else
51:     τ_t^{final} ← τ_t
52: end if
53: DS ← DS_t
54: return τ_t^{final}, DS, DS_t, (α_VLA, α_col, α_hc), State_t
```

---

## 1. 数据集构建：D^4RTC-TaskSuite

### 1.1 数据集规格

| 维度 | 说明 | 取值 |
|---|---|---|
| 任务类型 | 抓取/推动/拼接/插入/松开 | 5 类 |
| 材料类型 | 玻璃/橡胶/金属/塑料/纺织 | 5 类 |
| 障碍密度 | 稀疏/中等/稠密 | 3 类 |
| 示范方式 | 轨迹/姿态/力矩 | 3 类 |

总样本数：$n_{demo} = 10,000$，对抗样本 $n_{adv} = 10,000$

### 1.2 对抗数据增强算法

**算法 A1：AdversarialAug**
```
输入：原始示范 d = (I, Q, q_{0:k}, T_{0:k}, f_{0:k}, m, O)
输出：对抗示范 d_adv

1: // 视觉对抗扰动
2: δ_vision ← FGSM(I, loss_vision(I, Q, π^VLA_θ), ε=0.03)
3: I_adv ← I + δ_vision
4: // 目标指令变体
5: Q_variants ← Paraphrase(Q)  // 用 LLM 生成等价指令
6: // 障碍插入
7: o_new ← GenerateIntruder(O, T_{0:k})  // 预测障碍碰撞位置插入
8: O_adv ← O ∪ {o_new}
9: d_adv ← (I_adv, Q_variants, q_{0:k}, T_{0:k}, f_{0:k}, m, O_adv, labels')
10: return d_adv
```

---

## 2. 演示方案抽取与压缩

### 2.1 隐式动作语义网络 IASN

**网络结构**：
- 视觉编码器：ResNet-50 × 2（共享）
- 语言编码器：RoBERTa-small
- 材料/障碍嵌入：Learnable Embedding
- 跨模态注意力：Multi-head Attention
- 输出头：Semantic Planner / Geometry Constraint / Force Profile

**损失函数**：
$$\mathcal{L}_{IASN} = \lambda_s \mathcal{L}_{semantic} + \lambda_g \mathcal{L}_{geometry} + \lambda_f \mathcal{L}_{force} + \lambda_{align} \mathcal{L}_{align}$$

其中 $\mathcal{L}_{align}$ 为 CLIP 对齐损失，保证语义与动作空间一致。

### 2.2 演示方案压缩算法

**算法 A2：ExtractDS**
```
输入：IASN 输出 (𝒮, 𝒢, 𝒫), 冲突阈值 τ_conflict
输出：压缩后的演示方案 DS

1: DS ← ∅
2: for each s_i ∈ 𝒮 do
3:     g_i ← 𝒢[i], f_i ← 𝒫[i]
4:     info ← InfoGain({s_i})
5:     conflict ← max_{d∈DS} Conflict(s_i, d)
6:     if info > τ_info and conflict < τ_conflict then
7:         DS ← DS ∪ {s_i}
8:     else if info > τ_info · 0.8 then
9:         // 软融合：合并相似动作
10:        s_merge ← MergeSimilar(s_i, DS)
11:        DS ← DS ∪ {s_merge}
12:     end if
13: end for
14: return DS
```

---

## 3. 分层实时调度器 HRT

### 3.1 状态估计

**算法 A3：EstimateState**
```
输入：q_t, O_env, O_dyn, m_t^*, π_t^{HRT}
输出：State_t

1: // 任务复杂度：语言指令 + 障碍物 + 材料
2: complexity ← |tokens(Q_t|·λ_tokens + |O_env|·λ_obst + material_rank(m_t^*)·λ_mat
3: // 计算负载：CPU/GPU 使用率
4: load ← GetResourceUsage()  // 进程级别采样
5: // 碰撞风险：距离场梯度大小
6: risk ← |∇d_col| / d_col if d_col > 0 else d_safe
7: State_t ← (complexity, load, risk)
8: return State_t
```

### 3.2 HRT 调度策略

**网络结构**：MLP (3 → 64 → 64 → 4)，输出 softmax 得到 $(\alpha_VLA, \alpha_col, \alpha_hc, 1-\sum)$，再乘以 $\Delta t_{max}$ 得到每个模块的最高允许时间。

**训练目标**：
$$\mathcal{L}_{HRT} = w_t \mathcal{L}_{deadline} + w_r \mathcal{L}_{risk} + w_c \mathcal{L}_{collateral}$$

其中 $\mathcal{L}_{deadline}$ 鼓励在 $\Delta t_{max}$ 内完成主任务，$\mathcal{L}_{risk}$ 降低高风险场景下的计算不足。

---

## 4. 符号表（新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathcal{D}_{D^4RTC}$ | D^4RTC 任务示范数据集 | $\{(I, Q, q, T, f, m, O, labels)\}$ |
| $n_{demo}, n_{adv}$ | 示范/对抗样本数 | $\mathbb{N}^+$ |
| $\text{IASN}_\psi$ | 隐式动作语义网络 | 参数 $\psi$ |
| $(\mathcal{S}, \mathcal{G}, \mathcal{P})$ | IASN 输出：语义/几何/力控 | 语义序列 / 约束 / 力配置 |
| $DS$ | 演示方案 | $\{\phi_1, ..., \phi_M\}$ |
| $\text{InfoGain}(DS)$ | 信息增益 | $\mathbb{R}^+$ |
| $\text{Conflict}(DS)$ | 冲突度 | $\mathbb{R}^+$ |
| $\text{EstimateState}$ | 状态估计函数 | $\mathbb{R}^3$ |
| $(c_t, l_t, r_t)$ | 复杂度/负载/风险 | 正实数 |
| $\text{Policy}_{HRT}$ | HRT 调度策略 | $\mathbb{R}_+^4$ |
| $(\alpha_{VLA}, \alpha_{col}, \alpha_{hc})$ | 模块资源比例 | 三者和为 1 |
| $\text{fallback} \in \{none, soft, hard\}$ | 降级策略 | 枚举 |
| $\tau_t^{final}$ | D^4RTC 最终力矩输出 | $\mathbb{R}^{n_j}$ |

---

## 5. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| D^4RTC-IASN 推理 | O(d_iasn) 计算，墙钟 O(1) | O(d_iasn) | Edge |
| D^4RTC-InfoGain 计算 | O(|𝒮|²) | O(|𝒮|) | Edge |
| D^4RTC-HRT 推理 | O(d_hrt) | O(d_hrt) | Edge |
| VCDFC-VLA 推理 | O(L_vla·d²) 或 O(d_fast²) | O(d) | Edge/Cloud |
| VCDFC-Collision | O(1) 或 O(log n) | O(N_voxel) | Edge |
| VCDFC-HybridCtrl | O(n_j²·α_hc) | O(n_j) | Edge |

---

## 6. 正确性论证

**命题 55（IASN 语义抽取一致性）**：IASN 经过 CLIP 对齐训练后，$\mathcal{L}_{align} \to 0$ 时，$\mathbb{E}[\|\text{semantic}(IASN(\cdot)) - \pi^VLA(\cdot)\|] \to 0$。

**命题 56（演示方案压缩下界）**：$\text{InfoGain}(DS^*)$ 为 Submodularity 函数，在冲突约束下满足 $(1-1/e)$-近似最优。

**命题 57（HRT 调度充分性）**：$\text{State}_t = (c_t, l_t, r_t)$ 完整描述当前资源-任务-风险三要素，$\pi_t^{HRT}$ 为局部最优调度。

**命题 58（降级安全前向不变）**：$\tau_t^{final} \in \mathcal{C}_{safe}$ 对 hard/soft 降级均成立。

**命题 59（数据集覆盖性）**：$\mathcal{D}_{aug}$ 在 $(\epsilon, \delta)$-准连续覆盖下，保证 $P_{gen}(\text{IASN}(d) \approx \pi^VLA(d)) \ge 1-\delta$。

---

## 7. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| IASN 语义漂移 | 长期在线学习导致特征漂移 | 频繁验证/重置/增量微调 |
| 演示方案冲突 | 多场景共享方案冲突 | 动态方案重新规划 |
| HRT 误判 | 状态估计延迟/噪声 | 稳态滤波 + 保守调度 |
| 资源比例失衡 | α 比例分配不合理 | 反馈调节 + 资源预留池 |

---

## 8. 当前最大风险

**HRT 调度器在「任务复杂度-计算负载-碰撞风险」三元状态下的预测误差可能导致：实时资源被错误分配（例如 VLA 预算不足导致幻觉动作、碰撞检测预算不足导致漏报），若叠加 IASN 对演示方案的误抽取，可能在高风险场景产生不可恢复的错误，需在状态估计的鲁棒性、调度策略的保守性以及演示方案的冲突检测之间建立可验证的闭环。
<!-- ARTIFACT:END -->