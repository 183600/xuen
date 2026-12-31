# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 1 轮（灵感词：并发推理 / 实时控制 / 材料选型）

> 检索日期：2026-12-31。本轮承接 CEPH-G-H-S-ST-SML-UMLI（第 1 轮：统一机器人基座模型 UniBot + 多语言 LoRA 适配 + 创新点提炼器 UMLI），在其上叠加「并发推理 + 实时控制 + 材料选型层 CRTM（Concurrent-RealTime-Material）」，合称 CEPH-G-H-S-ST-SML-UMLI-CRTM。**不推翻 CEPH-G-H-S/VSHI/DTMC/CEPH-G-H-S-X/CEPH-G-H-S-ST/CEPH-G-H-S-ST-SML/CEPH-G-H-S-ST-SML-UMLI，仅在前人基础上叠加新层**。

## 0. 一句话判断

**本轮聚焦：在 CEPH-G-H-S-ST-SML-UMLI 的多语言安全交互层之上，叠加「并发多线程推理、硬实时控制截止、物料感知选型」，构建「多线程并发推理、实时硬约束控制、材料选型感知」的机器人极限。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：从串行单推理到并发多线程实时控制

**直觉**：CEPH-G-H-S-ST-SML-UMLI 已实现多语言安全交互与创新溯源，但推理仍为单条串行链 R_t，控制循环缺乏硬截止期限，且不考虑作业对象材料属性（摩擦、刚度、密度）导致选型失配。三个灵感词指向同一缺口：（1）并发推理：安全、任务、社交、材料四类推理应并行计算并融合，避免单线程阻塞；（2）实时控制：每个控制周期需硬截止 Δt_max，超时时必须降级到预计算安全动作；（3）材料选型：根据作业对象与任务需求，从材料目录中选取匹配材料，决定抓握力、接触模式与工具。

**动机**：构建「CRTM 层」$\mathcal{C}_t$：在 UMLI 候选动作之前，先行并发推理（产出 K 条线程推理 $R_t^{(k)}$ 与候选 $a_t^{cand,(k)}$）、材料选型（产出 $m_t^*$）、融合（产出 $R_t^{fused}, a_t^{cand}$）、实时截止检查（WCET ≤ Δt_max，否则走快速安全兜底 $a^{fast}$）、CBF 安全投影（产出 $a_t^{safe}$）。实现「并发吞吐、实时硬约束、材料感知」的统一闭环。

### 1.2 并发推理模块 ConcurrentReasoner

**直觉**：单条推理链 R_t 易被单一模态或单一任务阻塞，且安全/社交/材料推理互为独立子问题。并行运行 K 条推理线程，每条线程负责一个维度（任务、安全、社交、材料），再经注意力门控融合，既保留各线程专长，又提升吞吐与鲁棒性。

**动机**：$R_t^{fused} = \text{Fuse}(\{R_t^{(k)}\}_{k=1}^K)$，线程间共享 UniBot 冻结主干，仅在线程头部做轻量分化；计算量 O(K·T_reason)，墙钟时间 O(T_reason)（K 核并行），满足边缘部署。

### 1.3 实时控制模块 RealTimeGuard

**直觉**：MLLM 推理耗时不可预测，直接执行可能导致控制周期超时，危及实时性。引入硬截止期限 Δt_max 与 WCET（最坏情况执行时间）分析，设置快速安全兜底动作 $a^{fast} \in \mathcal{C}_{safe}$；预计超时时立即降级，保证控制环不丢帧。

**动机**：实时可行集 $\mathcal{C}_{rt} = \{ \text{schedule} \mid \text{WCET} \le \Delta t_{max} \}$；$\text{rt\_flag} = \text{OK}$ 若 $t_{elapsed} + \text{WCET}(\text{SafetyGov}) \le \Delta t_{max}$，否则 $\text{rt\_flag} = \text{DEADLINE\_RISK}$ 并输出 $a^{fast}$。

### 1.4 材料选型模块 MaterialSelector

**直觉**：抓握力、接触刚度、工具选择都依赖对象材料属性（摩擦系数 μ、杨氏模量 E、密度 ρ）。同一「拿起」指令在玻璃与橡胶上应产生不同动作。建立材料目录 $\mathcal{M} = \{m_1,...,m_K\}$，每种材料附属属性向量 $p(m)$，根据任务与对象选型。

**动机**：$m_t^* = \arg\min_{m \in \mathcal{M}} \text{cost}(\text{task}, \text{obj}, m) \quad \text{s.t. } \mathcal{C}_{mat}(m)$，将材料感知嵌入动作生成，避免材料盲选导致滑落或损坏。

### 1.5 安全治理 - 从候选到硬约束（承接 UMLI）

**直觉**：并发融合后的候选动作仍具有随机性，直接执行不可接受。保留 CBF 安全治理器，将候选投影至 $\mathcal{C}_{safe}$，保证 forward invariance；实时模块若判定超时则绕过 CBF 直接输出 $a^{fast}$。

**动机**：「并发推理-材料选型-融合-实时检查-CBF 投影」五段式，在保证实时性的前提下实现安全硬约束。

---

## 2. 形式化定义（叠加 CEPH-G-H-S-ST-SML-UMLI 符号）

### 2.1 CRTM 层符号

- $M_\theta$: 冻结 UniBot 共享多模态主干（不更新）
- $l_t \in \mathcal{L}$: 当前语言 ID
- $\Delta W^{(l_t)} = B^{(l_t)}A^{(l_t)}$: 语言 LoRA 增量，$\text{rank} \le r \ll \min(d,k)$
- $X_t = [I_t; Q_t^{(l_t)}; R_t; \alpha_t; \ell(l_t)]$: 多模态多语言输入
- $\mathcal{R}_t = \{R_t^{(1)}, ..., R_t^{(K)}\}$: K 条并发推理线程
- $R_t^{(k)} = \text{ReasonThread}_k(X_t, \text{mod}_k)$: 第 k 线程推理，$\text{mod}_k \in \{\text{task, safety, social, material}\}$
- $\text{Fuse}: (\mathbb{R}^d)^K \to \mathbb{R}^d$: 融合算子，$\text{Fuse}(\{v_k\}) = \sum_k g_k v_k, \sum_k g_k = 1, g_k \ge 0$（门控权重）
- $R_t^{fused} = \text{Fuse}(\mathcal{R}_t)$: 融合推理
- $a_t^{cand,(k)} = M_\theta(X_t) + \Delta W^{(l_t)} f(X_t)$: 第 k 线程候选动作
- $a_t^{cand} = \text{Fuse}(\{a_t^{cand,(k)}\})$: 融合候选动作
- $\mathcal{M} = \{m_1, ..., m_K\}$: 材料目录
- $p(m) = (\mu, E, \rho, ...) \in \mathbb{R}^{d_{mat}}$: 材料属性向量
- $m_t^* = \text{SelectMaterial}(\text{task}_t, \text{obj}_t, \mathcal{M})$: 选定材料
- $\mathcal{C}_{mat}(m)$: 材料可行性约束集
- $\Delta t_{max}$: 控制周期硬截止期限
- $\text{WCET}(\text{Alg})$: 算法最坏情况执行时间
- $t_{elapsed}$: 已耗时
- $\mathcal{C}_{rt} = \{ \text{schedule} \mid \text{WCET} \le \Delta t_{max} \}$: 实时可行集
- $a^{fast} \in \mathcal{C}_{safe}$: 快速安全兜底动作（预计算）
- $\text{rt\_flag} \in \{\text{OK}, \text{DEADLINE\_RISK}\}$: 实时标记
- $\mathcal{C}_{safe} = \{a \mid h(a) \ge 0\}$: CBF 安全集
- $a_t^{safe}$: 最终安全动作
- $\xi_t$: 多语言解释（含材料选型与实时标记）

### 2.2 CRTM 模型

**并发推理**：
$$R_t^{fused} = \sum_{k=1}^K g_k R_t^{(k)}, \quad g_k = \text{softmax}_k(\text{score}(R_t^{(k)})), \quad \sum_k g_k = 1$$

**材料选型**：
$$m_t^* = \arg\min_{m \in \mathcal{M}} \text{cost}(\text{task}_t, \text{obj}_t, m) \quad \text{s.t. } m \in \mathcal{C}_{mat}$$

**实时检查**：
$$\text{rt\_flag} = \begin{cases} \text{OK}, & t_{elapsed} + \text{WCET}(\text{SafetyGov}) \le \Delta t_{max} \\ \text{DEADLINE\_RISK}, & \text{otherwise} \end{cases}$$

**安全动作**：
$$a_t^{safe} = \begin{cases} a^{fast}, & \text{rt\_flag} = \text{DEADLINE\_RISK} \\ a_t^{cand}, & \text{CBF\_Check}(a_t^{cand}, \mathcal{C}_{safe}) \\ \text{QP\_Project}(a_t^{cand}, \mathcal{C}_{safe}), & \text{otherwise} \end{cases}$$
$$\text{QP: } \arg\min_{a} \|a - a_t^{cand}\|^2_2 \quad \text{s.t. } L_f h(x) + L_g h(x)a + \gamma(h(x)) \ge 0$$

---

## 3. 算法步骤（层叠式）

### 算法 6：CRTM 并发推理-实时控制-材料选型层（本轮新增）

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

### 算法 7：CRTM-DP-IL 决策规划、示教学习与安全性融合层（本轮新增）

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

### 算法 1~5：承接前轮（保留，同 UMLI 轮）

- 算法 1 ST-Reasoner 时空推理（第 4 轮）
- 算法 2 UMLI UniBot 多语言创新交互（第 1 轮 UMLI）
- 算法 3 ExplainRecovery 可解释恢复（第 4 轮）
- 算法 4 UDM 用户需求映射（第 4 轮）
- 算法 5 InnovationPointExtractor 创新点提炼器（第 1 轮 UMLI）

---

## 4. 复杂度分析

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

CRTM 新增可训练参数：门控权重 $g_k \in \mathbb{R}^K$（可学习）+ 材料选型轻量得分网络，远小于主干。

---

## 5. 正确性论证

**命题 33（并发推理融合完备）**：$R_t^{fused} = \sum_k g_k R_t^{(k)}$ 与 $\sum_k g_k = 1, g_k \ge 0$ 为凸组合，融合推理位于各线程推理的凸壳内，不丢失任一线程信息。

**命题 34（实时硬截止）**：若 $\text{WCET}(\text{SafetyGov}) \le \Delta t_{max} - t_{elapsed}$，则控制周期内必完成；否则立即输出 $a^{fast} \in \mathcal{C}_{safe}$，保证控制环不丢帧、安全集不被离开。

**命题 35（材料选型可行）**：$m_t^* = \arg\min \text{cost} \quad \text{s.t. } m \in \mathcal{C}_{mat}$，选定材料满足材料可行性约束，避免材料盲选导致滑落或损坏。

**命题 36（安全集前向不变）**：在 CBF 条件 $\dot{h} + \gamma h \ge 0$ 下，$a_t^{safe} \in \mathcal{C}_{safe}$；实时降级时 $a^{fast} \in \mathcal{C}_{safe}$，安全恒定成立。

**命题 37（最小干扰）**：$a_t^{safe} = \arg\min_{a \in \mathcal{C}_{safe}} \|a - a_t^{cand}\|^2_2$，安全投影对候选动作扰动最小。

**命题 38（多语言一致性保留）**：承继 UMLI 命题 29，CRTM 共享冻结主干与语言 LoRA，跨语言等价指令下安全动作差异 $\le \eta$。

---

## 6. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| 线程融合非确定性 | 并发线程执行顺序差异导致融合结果抖动 | 固定线程顺序 + 确定性门控权重 + 固定随机种子 |
| 实时截止错过 | WCET 估计偏低或突发负载导致超时 | 保守 WCET + 固定预算 + 快速安全兜底 $a^{fast}$ |
| 材料属性估计误差 | 对象材料属性感知不准导致选型失配 | 材料置信度阈值 + 保守抓握力 + 在线材料校正 |
| 并发与安全冲突 | 融合候选动作不安全且来不及 CBF 投影 | 实时检查优先，超时直接输出 $a^{fast} \in \mathcal{C}_{safe}$ |
| 多线程资源竞争 | K 核并行导致边缘设备 CPU/内存饱和 | K 按设备核心数自适应 + 线程优先级调度 |

---

## 7. 当前最大风险

**并发推理的多线程融合在实时截止期限下可能产生非确定性动作，材料属性估计误差会导致选型失配，决策规划的horizon误设可能导致任务失败，示教学习的演示偏差可能引入安全风险，学习型 CBF 的参数外推可能导致安全边界失效，需在“并发吞吐”与“实时硬约束”之间做自适应降级，并对演示质量与规划horizon进行在线监督与调节。**

## 1.6 新增：决策规划、示教学习与安全性融合

**直觉**：CRTM 解决了并发推理、实时控制和材料感知的基础问题，但在以下三个方面仍有提升空间：（1）决策规划：CRTM 输出单一动作 $a_t^{safe}$，缺乏动作序列的长期规划能力，无法处理需要多步交互的任务；（2）示教学习：未利用人类演示的知识，材料交互动作仍完全由模型前向推理生成，缺乏经验先验；（3）安全性：现有的 CBF 投影是基于线性近似的，对于复杂的非线性系统可能保守或不足。

**动机**：构建「CRTM-DP-IL 层」$\mathcal{C}_t^{DP-IL}$：在 CRTM 熟悉的并发推理-材料选型-融合-实时检查-CBF 投影基础之上，增量地叠加（1）决策规划模块，产出动作序列而非单一动作；（2）示教学习模块，利用有限的人类演示初始化或微调动作生成；（3）安全性增强模块，利用学习型 CBF 与达成安全目标的概率边界，在保证实时性的前提下扩展安全集。

**决策规划模块**：给定融合推理 $R_t^{fused}$、选定材料 $m_t^*$ 与当前 robot 状态 $s_t$，规划动作序列 $\pi_t = [a_t, a_{t+1}, ..., a_{t+H}]$。规划器采用层次化结构：上层为任务规划器，基于任务目标和材料属性生成子目标；下层为动作规划器，利用动力学模型生成连续动作序列。输出的动作序列需满足轨迹级安全约束。

**示教学习模块**：收集有限的 $N$ 条人类演示 $\mathcal{D} = \{(s_i, a_i^{demo})\}_{i=1}^N$，涵盖不同材料-任务配对。演示用于：（a）初始化决策规划器的子目标生成；（b）通过行为复制学习初始策略 $\pi_0(a|s)$；（c）提供安全边界示例，训练基于 CBF 的安全过滤器。 imitation loss: $\mathcal{L}_{IL} = \mathbb{E}_{s\sim\mathcal{D}}[\| \pi(s) - a^{demo} \|^2]$。

**安全性增强**：在 CBF 投影之上，引入学习型安全边界 $h_\phi(s,a) \ge 0$，其中 $\phi$ 为神经网络参数。安全集定义为 $\mathcal{C}_{safe}^{IL} = \{a \mid h_\phi(s,a) \ge 0\}$。实时检查时，若 CBF 满足则使用投影后动作，否则回退至演示导向的安全动作 $a^{demo}_{safe}$。

**形式化定义**（承接 2.1-2.2）:
- $\Pi_t = \text{Plan}(R_t^{fused}, m_t^*, s_t)$: 决策规划器，输出长度为 H 的动作序列
- $\mathcal{D} = \{(s_i, a_i^{demo})\}$: 演示集，规模 $|\mathcal{D}| = N$
- $\pi_{init}(a|s) = \text{BehaviorClone}(\mathcal{D})$: 行为克隆初始策略
- $h_\phi(s,a)$: 学习型控制屏障函数
- $\mathcal{C}_{safe}^{IL} = \{a \mid h_\phi(s,a) \ge 0\}$: 学习型安全集

**融合流程**：
CRTM（并发推理-材料选型-融合-实时检查-CBF）→ 决策规划（生成动作序列）→ 示教学习（初始化/微调）→ 安全增强（学习型 CBF 投影）→ 最终安全动作 $a_t^{safe}$
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 1 轮设计产物（CEPH-G-H-S-ST-SML-UMLI + CRTM 并发推理/实时控制/材料选型层，承接 CEPH-G-H-S-ST-SML-UMLI）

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

### 算法 6：CRTM 并发推理-实时控制-材料选型层（本轮新增）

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

## 3. 实验设计

### 3.1 并发推理与实时控制实验（本轮新增）

- **设置**：构建多任务人机协作数据集，覆盖任务规划/安全检查/社交规范/材料感知四个推理线程，控制周期截止 Δt_max 设为 50ms/20ms/10ms
- **任务**：给定图像+查询，并行运行 K 条推理线程，融合输出安全动作，验证实时截止与安全兜底
- **指标**：控制周期超时率（应为 0）、墙钟推理时间、融合动作与单线程动作的一致性、安全违约率（应为 0）、快速兜底触发率
- **方法**：串行单线程 vs CRTM 并发 vs CRTM 并发+实时兜底

### 3.2 材料选型实验（本轮新增）

- **设置**：构建材料-任务配对数据集，覆盖玻璃/橡胶/金属/织物等材料与抓握/推置/递交等任务
- **任务**：给定任务与对象，自动选型材料并生成相应抓握力与接触模式
- **指标**：选型准确率、抓握成功率、滑落率、对象损伤率
- **方法**：材料盲选基线 vs MaterialSelector 感知选型

### 3.5 CRTM-DP-IL 实验（本轮新增）

- **设置**：构建决策规划与示教学习数据集，涵盖多材料-任务配对下的动作序列演示，控制周期截止 Δt_max 设为 50ms/20ms/10ms
- **任务**：给定图像+查询，运行 CRTM-DP-IL 层，验证动作序列生成、演示迁移效果与实时满足率
- **指标**：规划成功率（任务在 H 步内完成）、演示迁移收益（IL 与纯 RL 的性能差距）、实时满足率（π_t 生成时间 ≤ Δt_max - WCET）、安全违约率（应为 0）、动作序列折扣回报
- **方法**：CRTM-DP-IL vs CRTM 基线 vs CRTM-DP-IL w/o IL vs CRTM-DP-IL w/o Planning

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

1. **仿真阶段**：PyBullet + MuJoCo，构造 5k Episodes 多任务并发推理场景（含对抗候选动作与材料-任务配对）
2. **CRTM 适配**：验证并发推理墙钟时间 ≤ 单线程，实时超时率 = 0，安全违约率 = 0（经治理器后）
3. **材料选型**：在材料-任务数据集上验证选型准确率 > 85%、抓握成功率 > 90%
4. **实时性**：控制周期 Δt_max 下超时率 = 0，快速兜底 $a^{fast} \in \mathcal{C}_{safe}$
5. **CRTM-DP-IL 适配**：验证决策规划成功率 > 80%（H 步任务完成）、示教学习迁移收益显著（p < 0.05 vs 纯 RL）、实时满足率 > 95%（π_t 生成时间满足截止期限）、增强型 CBF 前向不变率 > 98%
6. **端到端**：ANYMal C 实机，完成「并发多任务推理、实时控制、材料选型、决策规划、示教学习安全抓握」任务，用户满意度 > 4/5

## 5. 集成流程图

```
┌──────────────────────────────────────────────────────────────────────┐
│               CEPH-G-H-S-ST-SML-UMLI-CRTM 整合图                      │
├──────────────────────────────────────────────────────────────────────┤
│  1. PoseIntentNet → 检测姿态意图                                      │
│  2. FallRecovery → 生成恢复轨迹                                       │
│  3. SocialNormNet → 判断社交约束                                      │
│  4. ST-Reasoner → 时空视觉问答（多语言），生成推理链 R_t              │
│  5. UDM → 解析用户需求权重 α_t（多语言）                              │
│  6. UMLI (UniBot+MLoRA) → 用 X_t 生成 a_cand, ξ_t, 创新点 ν_t, 分数 n_t |
│  7. CRTM 并发推理 → K 条线程并行（task/safety/social/material）       │
│  8. CRTM 材料选型 → SelectMaterial 产出 m_t^*                          │
│  9. CRTM 融合 → Fuse 产出 R_t^fused, a_cand                           │
│ 10. RealTimeGuard → 截止检查 rt_flag，超时输出 a^fast                 │
│ 11. Safety Governor (CBF) → a_cand → 安全集投影 → a_t^safe            │
│ 12. CRTM-DP-IL 决策规划 → 生成动作序列 π_t                            │
│ 13. CRTM-DP-IL 示教学习 → 演示迁移初始化/微调 π_t                     │
│ 14. ExplainRecovery → 用 R_t + α_t 约束优化，生成 T_explain            │
│ 15. 输出：安全、多语言、可解释、并发、实时、材料感知的交互动作与恢复计划  │
└──────────────────────────────────────────────────────────────────────┘
<!-- ARTIFACT:END -->