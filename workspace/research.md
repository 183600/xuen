# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 5 轮（灵感词：安全交互 / 多模态大模型 / LoRA）

> 检索日期：2026-12-31。本轮承接 CEPH-G-H-S-ST（姿态-意图双向映射 / 跌倒逆向恢复 / 社会规范图 + 时空认知回路 ST-Reasoner / 可解释恢复 ExplainRecovery / 用户需求映射 UDM），在其上叠加「安全交互层 SMLA（Safe Multimodal LoRA Adaptation）」，合称 CEPH-G-H-S-ST-SML。**不推翻 CEPH-G-H-S/VSHI/DTMC/CEPH-G-H-S-X/CEPH-G-H-S-ST，仅在前人基础上叠加新层**。

## 0. 一句话判断

**本轮聚焦：在 CEPH-G-H-S-ST 的时空可解释认知上，叠加「多模态大模型 + LoRA 参数高效适配」产生候选交互动作，再经「安全治理器（控制屏障函数 + 安全集投影）」硬约束输出，构建「可解释推理、参数高效适配、安全硬约束」的机器人安全交互极限。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：从可解释认知到安全交互

**直觉**：CEPH-G-H-S-ST 解决了「为什么」与「怎么做」的可解释推理，但 ST-Reasoner / ExplainRecovery 的输出仍是开环候选，缺乏对人-机交互安全的硬保证。多模态大模型 (MLLM) 能将图像、文本、推理链统一编码，产生更人性化的交互动作；然而全量微调代价高且易灾难性遗忘。LoRA 的低秩适配 $W + \Delta W = W + BA$ 正好提供「轻量、可解、可回滚」的域适配能力。

**动机**：构建「安全交互层」$\mathcal{S}_t$：视觉输入 + 用户查询 + 推理链 $R_t$ $\xrightarrow{\text{MLLM+LoRA}}$ 候选动作 $a_t^{cand}$ $\xrightarrow{\text{Safety Governor}}$ 安全动作 $a_t^{safe}$。将其嵌入 CEPH-G-H-S-ST 的意图空间，形成「可解释的安全交互」与「硬约束恢复执行」。

### 1.2 多模态大模型 - 统一感知与语言

**直觉**：机器人需同时理解「倒地者姿态」「周围障碍」「用户语气指令」。单模态 ViT+LSTM 难以捕获跨模态对齐。MLLM 的统一嵌入空间可让同一张量承载视觉与语义，使「看到 → 理解 → 行动」的推理链 $R_t$ 直接作为条件前缀注入生成。

**动机**：冻结 MLLM 主干 $M_\theta$，仅训练 LoRA 低秩对 $(A, B)$，使 $\Delta W = BA$ 将通用 MLLM 适配到机器人安全交互域，保留常识知识的同时注入领域安全先验。

### 1.3 安全治理 - 从候选到硬约束

**直觉**：LLM/MLLM 输出具有随机性与幻觉风险，直接执行在人机协作中不可接受。需要一个可验证的安全层：控制屏障函数 (CBF) 定义安全集 $\mathcal{C}_{safe}$，安全治理器将候选动作投影至 $\mathcal{C}_{safe}$，保证 forward invariance。

**动机**：采用「生成-校验-投影」三段式：MLLM+LoRA 生成候选，CBF 判断安全性，违约时求最近安全动作。保证 $\forall t, a_t^{safe} \in \mathcal{C}_{safe}$，即安全集前向不变。

---

## 2. 形式化定义（叠加 CEPH-G-H-S-ST 符号）

### 2.1 安全交互层 SMLA

**符号定义**：
- $M_\theta$: 冻结的多模态大模型主干，$\theta$ 不更新
- $A \in \mathbb{R}^{d \times r}, B \in \mathbb{R}^{r \times k}$: LoRA 低秩对，$r \ll \min(d,k)$，$\Delta W = BA$
- $X_t = [I_t; Q_t; R_t; \alpha_t]$: 多模态输入张量（图像、查询、推理链、用户需求权重）
- $a_t^{cand} = M_{\theta + \Delta W}(X_t)$: 候选交互动作
- $\mathcal{C}_{safe} = \{a \mid h(a) \ge 0\}$: 由控制屏障函数 $h$ 定义的安全集
- $a_t^{safe} = \text{Proj}_{\mathcal{C}_{safe}}(a_t^{cand})$: 安全投影后的动作
- $\mathcal{I}_{safe}$: 安全交互意图集 $\subseteq \mathcal{I}$

**模型**：
$$a_t^{cand} = M_\theta(X_t) + \Delta W \cdot f(X_t), \quad \Delta W = BA$$
$$a_t^{safe} = \arg\min_{a \in \mathcal{C}_{safe}} \|a - a_t^{cand}\|^2_2$$
$$\text{s.t. } \dot{h}(a) + \gamma h(a) \ge 0 \quad (\text{CBF 前向不变条件})$$

其中 $\alpha_t$ 来自 UDM，$R_t$ 来自 ST-Reasoner。

### 2.2 LoRA 安全适配

**公式**：
$$\min_{A,B} \mathcal{L}_{safe}(M_\theta(X_t) + BA f(X_t), a_t^{gt}) + \lambda_{lora}(\|A\|_F^2 + \|B\|_F^2)$$
$$\text{s.t. } \text{rank}(\Delta W) \le r, \quad \theta \text{ fixed}$$

### 2.3 安全治理器 Safety Governor

**CBF 条件**：对控制系统 $\dot{x} = f(x) + g(x)a$，安全集 $\mathcal{C}_{safe} = \{x \mid h(x) \ge 0\}$，存在扩展类 $\mathcal{K}$ 函数 $\gamma$ 使得
$$\sup_{a \in \mathcal{U}} [\dot{h}(x,a) + \gamma(h(x))] \ge 0$$

安全治理器求解 QP：
$$a_t^{safe} = \arg\min_a \|a - a_t^{cand}\|^2 \quad \text{s.t. } L_f h(x) + L_g h(x) a + \gamma(h(x)) \ge 0$$

---

## 3. 算法步骤（层叠式）

### 算法 1：ST-Reasoner 时空推理（承接第 4 轮，保留）

```
输入：图像序列 {I_{1:t}}, 用户查询 Q_t
输出：推理链 R_t, 答案 E_t

1: F_t ← ViT(I_t)
2: H_t ← LSTM-Attention({F_{1:t}})
3: R_t ← Chain-of-Thought(Q_t, H_t)
4: E_t ← VQA(I_t, Q_t)
5: return R_t, E_t
```

### 算法 2：SMLA 安全多模态 LoRA 交互（新增）

```
输入：图像 I_t, 查询 Q_t, 推理链 R_t, 需求权重 α_t, 冻结 MLLM M_θ, LoRA 对 (A, B), 安全集 C_safe
输出：安全动作 a_t^safe, 解释文本 ξ_t

1: X_t ← Concat(I_t, Q_t, R_t, α_t)              // 多模态输入拼接
2: a_cand ← M_θ(X_t) + B·A·f(X_t)                // LoRA 适配候选动作
3: ξ_t ← Decode_Explain(M_θ, X_t)                // 生成自然语言解释
4: if CBF_Check(a_cand, C_safe) then             // 控制屏障函数安全判断
5:     a_safe ← a_cand
6: else
7:     a_safe ← QP_Project(a_cand, C_safe)        // 投影到安全集
8: end if
9: return a_safe, ξ_t
```

### 算法 3：ExplainRecovery 可解释恢复（承接第 4 轮，保留）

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

### 算法 4：UDM 用户需求映射（承接第 4 轮，保留）

```
输入：用户目标文本 text_goal, 当前姿态 T
输出：需求权重 α, 调整后的恢复计划

1: α ← UDA(text_goal)
2: w ← softmax(W_dem · α)
3: T_adjusted ← w_safety·T_safety + w_eff·T_eff
4: return α, T_adjusted
```

---

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| ST-Reasoner | O(T·N²) | O(T·d) | Edge |
| SMLA MLLM forward | O(L·d²) (主干冻结) | O(d) | Edge/Cloud |
| SMLA LoRA 适配 | O(r·d) | O(r·(d+k)) | Edge (r ≪ d) |
| Safety Governor QP | O(m³) (m=约束数) | O(m²) | Edge |
| ExplainRecovery QP | O(n³) | O(n²) | Edge |
| UDM | O(d_text) | O(d_text) | Edge |

LoRA 仅新增 $O(r(d+k))$ 可训练参数，远小于全量微调 $O(d^2)$。

---

## 5. 正确性论证

**命题 23（安全集前向不变）**：在 CBF 条件 $\dot{h} + \gamma h \ge 0$ 下，安全治理器输出满足 $\forall t, a_t^{safe} \in \mathcal{C}_{safe}$，即安全交互永不离开安全集。

**命题 24（LoRA 参数高效）**：$\text{rank}(\Delta W) = r \ll \min(d,k)$，可训练参数占比 $\frac{r(d+k)}{d^2} \to 0$，保留 MLLM 主干常识知识，避免灾难性遗忘。

**命题 25（解释一致性）**：$\Phi_{explain} \circ \Psi_{action} = \text{id}$ 仍成立；LoRA 适配不改变逆向映射结构，仅收紧候选动作分布。

**命题 26（最小干扰）**：$a_t^{safe} = \arg\min_{a \in \mathcal{C}_{safe}} \|a - a_t^{cand}\|^2_2$，安全投影对候选动作扰动最小，保留交互自然性。

---

## 6. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| MLLM 幻觉导致不安全候选 | 多模态输入模糊或对抗扰动 | CBF 安全治理器硬投影兜底 |
| LoRA 适配欠拟合 | 安全交互领域数据偏少 | 冻结主干+少量安全标注数据微调 |
| 安全投影过保守 | CBF 安全集过窄 | 自适应 $\gamma(h)$ 与安全-效率 tradeoff 调节 |
| 推理链与动作脱节 | R_t 与 a_cand 语义不一致 | 链路一致性惩罚 $\mathcal{L}_{chain}$ |

---

## 7. 当前最大风险

**MLLM 候选动作的随机性与幻觉可能在安全治理器介入前已影响交互体验，且 CBF 安全集若设计过窄会导致过度保守、交互僵硬，需要在“安全硬约束”与“交互自然性”之间做自适应 tradeoff**。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 5 轮设计产物（CEPH-G-H-S-ST + SMLA 安全多模态 LoRA 交互层，承接 CEPH-G-H-S-ST）

## 0. 算法伪代码

### 算法 1：ST-Reasoner 时空推理（承接第 4 轮）

```
输入：图像序列 {I_{1:t}}, 用户查询 Q_t
输出：推理链 R_t, 答案 E_t

1: F_t ← ViT(I_t)
2: H_t ← LSTM-Attention({F_{1:t}})
3: R_t ← Chain-of-Thought(Q_t, H_t)
4: E_t ← VQA(I_t, Q_t)
5: return R_t, E_t
```

### 算法 2：SMLA 安全多模态 LoRA 交互（本轮新增）

```
输入：图像 I_t, 查询 Q_t, 推理链 R_t, 需求权重 α_t, 冻结 MLLM M_θ, LoRA 对 (A, B), 安全集 C_safe
输出：安全动作 a_t^safe, 解释文本 ξ_t

1: X_t ← Concat(I_t, Q_t, R_t, α_t)
2: a_cand ← M_θ(X_t) + B·A·f(X_t)
3: ξ_t ← Decode_Explain(M_θ, X_t)
4: if CBF_Check(a_cand, C_safe) then
5:     a_safe ← a_cand
6: else
7:     a_safe ← QP_Project(a_cand, C_safe)
8: end if
9: return a_safe, ξ_t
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
输入：用户目标文本 text_goal, 当前姿态 T
输出：需求权重 α, 调整后的恢复计划

1: α ← UDA(text_goal)
2: w ← softmax(W_dem · α)
3: T_adjusted ← w_safety·T_safety + w_eff·T_eff
4: return α, T_adjusted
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
| $M_\theta$ | 冻结多模态大模型主干 | 参数 $\theta$ 不更新 |
| $A, B$ | LoRA 低秩对 | $A \in \mathbb{R}^{d \times r}, B \in \mathbb{R}^{r \times k}$ |
| $\Delta W = BA$ | LoRA 权重增量 | $\text{rank} \le r \ll \min(d,k)$ |
| $X_t$ | 多模态输入张量 | $[I_t; Q_t; R_t; \alpha_t]$ |
| $a_t^{cand}$ | 候选交互动作 | 动作空间 $\mathcal{A}$ |
| $a_t^{safe}$ | 安全投影动作 | $\mathcal{C}_{safe} \subseteq \mathcal{A}$ |
| $\mathcal{C}_{safe}$ | 控制屏障函数安全集 | $\{a \mid h(a) \ge 0\}$ |
| $h$ | 控制屏障函数 | 标量安全函数 |
| $\xi_t$ | 自然语言解释 | 文本 |

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| ST-Reasoner | O(T·N²) | O(T·d) | Edge |
| SMLA MLLM forward | O(L·d²) | O(d) | Edge/Cloud |
| SMLA LoRA 适配 | O(r·d) | O(r·(d+k)) | Edge |
| Safety Governor QP | O(m³) | O(m²) | Edge |
| ExplainRecovery QP | O(n³) | O(n²) | Edge |
| UDM | O(d_text) | O(d_text) | Edge |

## 3. 实验设计

### 3.1 安全交互实验（本轮新增）

- **设置**：构建人机协作安全交互数据集，包含「跌倒求助」「障碍避让」「用户指令遵循」三类场景
- **任务**：给定图像+用户查询+推理链，生成安全交互动作与解释
- **指标**：安全违约率（应为 0）、动作自然性、解释与动作一致性、LoRA 可训练参数占比
- **方法**：全量微调 MLLM vs 冻结主干+LoRA vs 无安全治理器（开环）

### 3.2 CBF 安全治理器实验（本轮新增）

- **设置**：MuJoCo 人机协作仿真，注入对抗性 MLLM 候选动作
- **任务**：验证安全治理器是否将所有不安全候选投影到 $\mathcal{C}_{safe}$
- **指标**：安全集前向不变率、投影扰动 $\|a_{safe} - a_{cand}\|$、响应延迟
- **方法**：有 CBF 治理器 vs 无治理器

### 3.3 承接实验（第 4 轮，保留）

- **时空推理**：EPIC-KITCHENS，跌倒提前 3s VQA，答案-行动一致性 > 85%
- **可解释恢复**：ANYMal C 实机，100 次带解释恢复，KL < 0.05
- **用户需求**：200 条自然语言目标，需求分类准确率 > 90%

## 4. 验证路径

1. **仿真阶段**：PyBullet + MuJoCo，构造 5k Episodes 安全交互场景（含对抗候选动作）
2. **LoRA 适配**：在安全交互数据集上微调 LoRA，验证可训练参数 < 1% 主干参数且安全违约率 = 0（经治理器后）
3. **CBF 治理器**：验证安全集前向不变率 100%，投影扰动在可接受阈值内
4. **端到端**：ANYMal C 实机，完成「跌倒后安全求助并恢复」任务，用户满意度 > 4/5

## 5. 集成流程图

```
┌──────────────────────────────────────────────────────────────────────┐
│                    CEPH-G-H-S-ST-SML 整合图                          │
├──────────────────────────────────────────────────────────────────────┤
│  1. PoseIntentNet → 检测姿态意图                                      │
│  2. FallRecovery → 生成恢复轨迹                                       │
│  3. SocialNormNet → 判断社交约束                                      │
│  4. ST-Reasoner → 时空视觉问答，生成推理链 R_t                        │
│  5. UDM → 解析用户需求权重 α_t                                        │
│  6. SMLA (MLLM+LoRA) → 用 X_t=[I_t;Q_t;R_t;α_t] 生成 a_cand, ξ_t      │
│  7. Safety Governor (CBF) → a_cand → 安全集投影 → a_t^safe            │
│  8. ExplainRecovery → 用 R_t + α_t 约束优化，生成 T_explain            │
│  9. 输出：安全、可解释、需求匹配、因果合理的交互动作与恢复计划        │
└──────────────────────────────────────────────────────────────────────┘
<!-- ARTIFACT:END -->