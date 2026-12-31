# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 1 轮（灵感词：多语言支持 / 创新点提炼 / UniBot）

> 检索日期：2026-12-31。本轮承接 CEPH-G-H-S-ST-SML（第 5 轮：姿态-意图双向映射 / 跌倒逆向恢复 / 社会规范图 + 时空认知回路 ST-Reasoner / 可解释恢复 ExplainRecovery / 用户需求映射 UDM / 安全多模态 LoRA 交互层 SMLA），在其上叠加「UniBot 多语言创新层 UMLI（Unified Multilingual Innovation Layer）」，合称 CEPH-G-H-S-ST-SML-UMLI。**不推翻 CEPH-G-H-S/VSHI/DTMC/CEPH-G-H-S-X/CEPH-G-H-S-ST/CEPH-G-H-S-ST-SML，仅在前人基础上叠加新层**。

## 0. 一句话判断

**本轮聚焦：在 CEPH-G-H-S-ST-SML 的安全交互层之上，叠加「统一机器人基座模型 UniBot + 多语言 LoRA 适配 + 创新点提炼器」，构建「跨语言安全交互、可回溯创新溯源、参数高效统一适配」的机器人极限。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：从单语安全交互到多语统一创新

**直觉**：CEPH-G-H-S-ST-SML 已实现可解释安全交互，但仅面向单语言场景，且缺乏对「本轮做了什么新事」的自动提炼与溯源能力。多语言支持要求模型在不同语言下产出一致的安全动作与解释；创新点提炼要求系统能自动识别当前推理链与动作相较于历史分布的偏差；UniBot 要求将感知、语言、规划、安全统一在单一基座模型上，通过轻量 LoRA 头完成任务与语言适配。

**动机**：构建「UniBot 多语言创新层」$\mathcal{U}_t$：多语言输入 $(I_t, Q_t^{(l)}, R_t, \alpha_t, l_t)$ $\xrightarrow{\text{UniBot+MLoRA}}$ 候选动作 $a_t^{cand}$ 与创新点 $\nu_t$ $\xrightarrow{\text{Safety Governor (CBF)}}$ 安全动作 $a_t^{safe}$。将多语言一致性与创新度量嵌入安全交互闭环，实现「一模多语、创新可溯、安全硬约束」。

### 1.2 UniBot 统一基座与多语言 LoRA

**直觉**：为每种语言训练独立 MLLM 成本极高且难以维护。UniBot 冻结共享多模态主干 $M_\theta$，仅为每种语言 $l \in \mathcal{L}$ 训练低秩语言适配器 $(A^{(l)}, B^{(l)})$，使 $\Delta W^{(l)} = B^{(l)}A^{(l)}$ 将共享基座适配到特定语言的安全交互域。跨语言共享视觉-推理表达，仅在语言表头做轻量分化，保证多语言下语义对齐与安全一致。

**动机**：$\Delta W^{(l)}$ 的秩 $r \ll \min(d,k)$，可训练参数占比趋于 0，支持在同一设备上切换语言而无需加载多个完整模型。

### 1.3 创新点提炼器 InnovationPointExtractor

**直觉**：研究者与机器人都需要知道「本轮相较于前轮/历史数据有什么创新」。创新点提炼器将当前推理链 $R_t$、候选动作 $a_t^{cand}$ 与历史分布 $\mathcal{D}_{past}$ 作比较，输出创新分数 $n_t$ 与创新点集 $\nu_t = \{ \text{新姿态约束、新安全边界、新语言表达} \}$。

**动机**：创新点用于（1）自动更新 ST-Reasoner 的 CoT 模板，（2）引导 LoRA 适配器的重点微调，（3）在解释文本 $\xi_t$ 中标注「创新点」，提升可解释性。

### 1.4 安全治理 - 从候选到硬约束（承接第 5 轮）

**直觉**：MLLM/UniBot 输出具有随机性与跨语言漂移风险，直接执行不可接受。保留 CBF 安全治理器，将候选动作投影至 $\mathcal{C}_{safe}$，保证 forward invariance。

**动机**：「生成-校验-创新标注-投影」四段式：UniBot+MLoRA 生成候选，InnovationPointExtractor 标注创新点，CBF 判断安全性，违约时求最近安全动作。

---

## 2. 形式化定义（叠加 CEPH-G-H-S-ST-SML 符号）

### 2.1 UniBot 多语言创新层 UMLI

**符号定义**：
- $M_\theta$: 冻结的 UniBot 共享多模态主干，$\theta$ 不更新
- $l_t \in \mathcal{L}$: 当前输入语言 ID，$\mathcal{L}$ 为语言集合
- $A^{(l)} \in \mathbb{R}^{d \times r}, B^{(l)} \in \mathbb{R}^{r \times k}$: 第 $l$ 语言的 LoRA 低秩对，$\Delta W^{(l)} = B^{(l)}A^{(l)}$
- $X_t = [I_t; Q_t^{(l_t)}; R_t; \alpha_t; \ell(l_t)]$: 多模态多语言输入张量，$\ell(\cdot)$ 为语言嵌入
- $a_t^{cand} = M_{\theta + \Delta W^{(l_t)}}(X_t)$: 候选交互动作
- $\nu_t = \text{InnovationExtract}(R_t, a_t^{cand}, \mathcal{D}_{past})$: 创新点集
- $n_t = \text{NoveltyScore}(R_t, a_t^{cand}, \mathcal{D}_{past}) \in [0,1]$: 创新分数
- $\mathcal{C}_{safe} = \{a \mid h(a) \ge 0\}$: 由控制屏障函数 $h$ 定义的安全集
- $a_t^{safe} = \text{Proj}_{\mathcal{C}_{safe}}(a_t^{cand})$: 安全投影后的动作
- $\xi_t$: 多语言自然语言解释（含创新点标注）

**模型**：
$$a_t^{cand} = M_\theta(X_t) + \Delta W^{(l_t)} \cdot f(X_t), \quad \Delta W^{(l_t)} = B^{(l_t)}A^{(l_t)}$$
$$n_t = \text{KL}\big(p(R_t, a_t^{cand}) \,\|\, p_{\mathcal{D}_{past}}(R, a)\big)$$
$$a_t^{safe} = \arg\min_{a \in \mathcal{C}_{safe}} \|a - a_t^{cand}\|^2_2$$
$$\text{s.t. } \dot{h}(a) + \gamma h(a) \ge 0 \quad (\text{CBF 前向不变条件})$$

其中 $\alpha_t$ 来自 UDM，$R_t$ 来自 ST-Reasoner，$\mathcal{D}_{past}$ 为历史推理-动作分布。

### 2.2 多语言 LoRA 安全适配

**公式**：
$$\min_{\{A^{(l)}, B^{(l)}\}_{l \in \mathcal{L}}} \sum_{l \in \mathcal{L}} \mathcal{L}_{safe}(M_\theta(X_t^{(l)}) + B^{(l)}A^{(l)} f(X_t^{(l)}), a_t^{gt}) + \lambda_{lora}\sum_l (\|A^{(l)}\|_F^2 + \|B^{(l)}\|_F^2) + \lambda_{cross}\mathcal{L}_{cross}(l_i, l_j)$$
$$\text{s.t. } \text{rank}(\Delta W^{(l)}) \le r, \quad \theta \text{ fixed}, \quad \forall l \in \mathcal{L}$$

其中 $\mathcal{L}_{cross}$ 为跨语言一致性损失，强制不同语言下等价语义产出相近的安全动作。

### 2.3 创新点提炼器

**公式**：
$$\nu_t = \{ \delta \mid \delta \in \text{Diff}(R_t, a_t^{cand}, \mathcal{D}_{past}), \; \text{significance}(\delta) > \tau \}$$
$$n_t = \frac{1}{|\mathcal{D}_{past}|} \sum_{(R', a') \in \mathcal{D}_{past}} \mathbb{I}\big[\text{dist}((R_t, a_t^{cand}), (R', a')) > \epsilon\big]$$

### 2.4 安全治理器 Safety Governor（承接第 5 轮）

**CBF 条件**：对控制系统 $\dot{x} = f(x) + g(x)a$，安全集 $\mathcal{C}_{safe} = \{x \mid h(x) \ge 0\}$，存在扩展类 $\mathcal{K}$ 函数 $\gamma$ 使得
$$\sup_{a \in \mathcal{U}} [\dot{h}(x,a) + \gamma(h(x))] \ge 0$$

安全治理器求解 QP：
$$a_t^{safe} = \arg\min_a \|a - a_t^{cand}\|^2 \quad \text{s.t. } L_f h(x) + L_g h(x) a + \gamma(h(x)) \ge 0$$

---

## 3. 算法步骤（层叠式）

### 算法 1：ST-Reasoner 时空推理（承接第 4 轮，保留）

```
输入：图像序列 {I_{1:t}}, 用户查询 Q_t, 语言 ID l_t
输出：推理链 R_t, 答案 E_t

1: F_t ← ViT(I_t)
2: H_t ← LSTM-Attention({F_{1:t}})
3: R_t ← Chain-of-Thought(Q_t, H_t, l_t)          // 多语言 CoT
4: E_t ← VQA(I_t, Q_t, l_t)
5: return R_t, E_t
```

### 算法 2：UMLI UniBot 多语言创新交互（本轮新增）

```
输入：图像 I_t, 查询 Q_t^{(l_t)}, 推理链 R_t, 需求权重 α_t, 语言 ID l_t,
     冻结 UniBot M_θ, 语言 LoRA 对 {(A^(l), B^(l))}, 安全集 C_safe,
     历史分布 D_past
输出：安全动作 a_t^safe, 创新点 ν_t, 创新分数 n_t, 多语言解释 ξ_t

1: X_t ← Concat(I_t, Q_t^{(l_t)}, R_t, α_t, ℓ(l_t))  // 多语言输入拼接
2: ΔW^(l_t) ← B^(l_t)·A^(l_t)                         // 语言低秩增量
3: a_cand ← M_θ(X_t) + ΔW^(l_t)·f(X_t)                // UniBot+MLoRA 候选动作
4: n_t ← NoveltyScore(R_t, a_cand, D_past)            // 创新分数
5: ν_t ← InnovationExtract(R_t, a_cand, D_past)        // 创新点集
6: ξ_t ← Decode_Explain(M_θ, X_t, l_t, ν_t)            // 多语言解释（含创新点）
7: if CBF_Check(a_cand, C_safe) then                  // 控制屏障函数安全判断
8:     a_safe ← a_cand
9: else
10:    a_safe ← QP_Project(a_cand, C_safe)              // 投影到安全集
11: end if
12: return a_safe, ν_t, n_t, ξ_t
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
输入：用户目标文本 text_goal, 当前姿态 T, 语言 ID l_t
输出：需求权重 α, 调整后的恢复计划

1: α ← UDA(text_goal, l_t)                            // 多语言需求解析
2: w ← softmax(W_dem · α)
3: T_adjusted ← w_safety·T_safety + w_eff·T_eff
4: return α, T_adjusted
```

### 算法 5：InnovationPointExtractor 创新点提炼器（本轮新增）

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

---

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| ST-Reasoner | O(T·N²) | O(T·d) | Edge |
| UMLI UniBot forward | O(L·d²) (主干冻结) | O(d) | Edge/Cloud |
| UMLI MLoRA 适配 | O(|L|·r·d) | O(|L|·r·(d+k)) | Edge (r ≪ d) |
| InnovationPointExtractor | O(|D_past|·d) | O(|D_past|·d) | Edge/Cloud |
| Safety Governor QP | O(m³) (m=约束数) | O(m²) | Edge |
| ExplainRecovery QP | O(n³) | O(n²) | Edge |
| UDM | O(d_text) | O(d_text) | Edge |

MLoRA 仅新增 $O(|L|·r(d+k))$ 可训练参数，远小于全量微调 $O(d^2)$，且随语言数 |L| 线性增长而非平方。

---

## 5. 正确性论证

**命题 27（安全集前向不变）**：在 CBF 条件 $\dot{h} + \gamma h \ge 0$ 下，安全治理器输出满足 $\forall t, a_t^{safe} \in \mathcal{C}_{safe}$，即多语言安全交互永不离开安全集。

**命题 28（多语言参数高效）**：$\text{rank}(\Delta W^{(l)}) = r \ll \min(d,k)$，可训练参数占比 $\frac{|L|·r(d+k)}{d^2} \to 0$，保留 UniBot 主干跨语言常识，避免灾难性遗忘。

**命题 29（跨语言一致性）**：对等价语义查询 $Q^{(l_i)} \equiv Q^{(l_j)}$，经 UMLI 后 $\|a^{safe}_{(l_i)} - a^{safe}_{(l_j)}\| \le \eta$（$\eta$ 为跨语言漂移阈值），由跨语言一致性损失 $\mathcal{L}_{cross}$ 保证。

**命题 30（创新点提炼健壮）**：$\nu_t \subseteq \text{Diff}((R_t, a_t^{cand}), \mathcal{D}_{past})$，所有提取的创新点均为相较于历史分布的显著偏差，无虚假创新（$\text{significance} > \tau$）。

**命题 31（解释一致性）**：$\Phi_{explain} \circ \Psi_{action} = \text{id}$ 仍成立；MLoRA 适配与创新点标注不改变逆向映射结构。

**命题 32（最小干扰）**：$a_t^{safe} = \arg\min_{a \in \mathcal{C}_{safe}} \|a - a_t^{cand}\|^2_2$，安全投影对候选动作扰动最小，保留交互自然性。

---

## 6. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| 多语言负迁移 | 高资源语言干扰低资源语言 | 语言隔离 LoRA 头 + 跨语言一致性损失 |
| 创新点误报 | 历史分布 $\mathcal{D}_{past}$ 偏窄 | 动态阈值 $\tau$ 与 $\mathcal{D}_{past}$ 扩充 |
| UniBot 主干容量瓶颈 | 语言数 |L| 过大导致共享表示拥挤 | 分层语言嵌入 + 逐语言扩容 |
| 跨语言安全漂移 | 不同语言下等价指令产出不同安全判定 | CBF 硬投影兜底 + 跨语言安全对齐数据 |
| 创新点与安全冲突 | 提取的创新点建议不安全动作 | 安全治理器对创新引导的动作进行硬约束 |

---

## 7. 当前最大风险

**UniBot 共享主干在多语言切换时可能出现跨语言安全漂移（同一语义在不同语言下被投影至不同安全动作），且创新点提炼若依赖偏窄的历史分布会产生误报，需要在“多语言泛化”与“安全一致性”之间做自适应校准。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 1 轮设计产物（CEPH-G-H-S-ST-SML + UMLI UniBot 多语言创新层，承接 CEPH-G-H-S-ST-SML）

## 0. 算法伪代码

### 算法 1：ST-Reasoner 时空推理（承接第 4 轮）

```
输入：图像序列 {I_{1:t}}, 用户查询 Q_t, 语言 ID l_t
输出：推理链 R_t, 答案 E_t

1: F_t ← ViT(I_t)
2: H_t ← LSTM-Attention({F_{1:t}})
3: R_t ← Chain-of-Thought(Q_t, H_t, l_t)
4: E_t ← VQA(I_t, Q_t, l_t)
5: return R_t, E_t
```

### 算法 2：UMLI UniBot 多语言创新交互（本轮新增）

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

1: α ← UDA(text_goal, l_t)
2: w ← softmax(W_dem · α)
3: T_adjusted ← w_safety·T_safety + w_eff·T_eff
4: return α, T_adjusted
```

### 算法 5：InnovationPointExtractor 创新点提炼器（本轮新增）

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
| $\mathcal{L}_{cross}$ | 跨语言一致性损标 | 标量 |

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署 |
|---|---|---|---|
| ST-Reasoner | O(T·N²) | O(T·d) | Edge |
| UMLI UniBot forward | O(L·d²) | O(d) | Edge/Cloud |
| UMLI MLoRA 适配 | O(|L|·r·d) | O(|L|·r·(d+k)) | Edge |
| InnovationPointExtractor | O(|D_past|·d) | O(|D_past|·d) | Edge/Cloud |
| Safety Governor QP | O(m³) | O(m²) | Edge |
| ExplainRecovery QP | O(n³) | O(n²) | Edge |
| UDM | O(d_text) | O(d_text) | Edge |

## 3. 实验设计

### 3.1 多语言安全交互实验（本轮新增）

- **设置**：构建多语言人机协作安全交互数据集，覆盖中/英/日/西四种语言，「跌倒求助」「障碍避让」「用户指令遵循」三类场景
- **任务**：给定多语言图像+查询+推理链，生成安全交互动作、创新点与多语言解释
- **指标**：安全违约率（应为 0）、跨语言动作一致性（$\eta$）、动作自然性、解释与动作一致性、MLoRA 可训练参数占比、创新点精确率/召回率
- **方法**：单语言独立模型 vs UniBot+MLoRA vs 全量多语言微调 vs 无安全治理器

### 3.2 创新点提炼实验（本轮新增）

- **设置**：在历史推理-动作分布 $\mathcal{D}_{past}$ 上构造含已知创新点的测试集
- **任务**：自动提炼当前轮次的创新点 $\nu_t$ 与分数 $n_t$
- **指标**：创新点精确率、召回率、F1 分数、创新分数与人工标注创新度的相关系数
- **方法**：InnovationPointExtractor vs 规则式差分 vs 基线无提炼

### 3.3 CBF 安全治理器实验（承接第 5 轮，保留）

- **设置**：MuJoCo 人机协作仿真，注入对抗性 MLLM 候选动作
- **任务**：验证安全治理器是否将所有不安全候选投影到 $\mathcal{C}_{safe}$
- **指标**：安全集前向不变率、投影扰动 $\|a_{safe} - a_{cand}\|$、响应延迟
- **方法**：有 CBF 治理器 vs 无治理器

### 3.4 承接实验（第 4 轮，保留）

- **时空推理**：EPIC-KITCHENS，跌倒提前 3s VQA，答案-行动一致性 > 85%
- **可解释恢复**：ANYMal C 实机，100 次带解释恢复，KL < 0.05
- **用户需求**：200 条自然语言目标，需求分类准确率 > 90%

## 4. 验证路径

1. **仿真阶段**：PyBullet + MuJoCo，构造 5k Episodes 多语言安全交互场景（含对抗候选动作与跨语言等价指令）
2. **MLoRA 适配**：在多语言安全交互数据集上微调语言 LoRA 头，验证可训练参数 < 1% 主干参数且安全违约率 = 0（经治理器后）
3. **创新点提炼**：在 $\mathcal{D}_{past}$ 上验证创新点精确率 > 85%、召回率 > 80%
4. **跨语言一致性**：等价多语言指令下安全动作差异 $\|a^{safe}_{(l_i)} - a^{safe}_{(l_j)}\| < \eta$
5. **端到端**：ANYMal C 实机，完成「跌倒后多语言安全求助并恢复」任务，用户满意度 > 4/5

## 5. 集成流程图

```
┌──────────────────────────────────────────────────────────────────────┐
│               CEPH-G-H-S-ST-SML-UMLI 整合图                          │
├──────────────────────────────────────────────────────────────────────┤
│  1. PoseIntentNet → 检测姿态意图                                      │
│  2. FallRecovery → 生成恢复轨迹                                       │
│  3. SocialNormNet → 判断社交约束                                      │
│  4. ST-Reasoner → 时空视觉问答（多语言），生成推理链 R_t              │
│  5. UDM → 解析用户需求权重 α_t（多语言）                              │
│  6. UMLI (UniBot+MLoRA) → 用 X_t=[I_t;Q_t^(l);R_t;α_t;ℓ(l)] 生成 a_cand, ξ_t |
│  7. InnovationPointExtractor → 与 D_past 比较，提炼创新点 ν_t, 分数 n_t |
│  8. Safety Governor (CBF) → a_cand → 安全集投影 → a_t^safe            │
│  9. ExplainRecovery → 用 R_t + α_t 约束优化，生成 T_explain            │
│  10. 输出：安全、多语言、可解释、创新可溯、因果合理的交互动作与恢复计划  │
└──────────────────────────────────────────────────────────────────────┘
<!-- ARTIFACT:END -->