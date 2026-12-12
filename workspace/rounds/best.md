# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U1 轮产物区：UniBot 参赛创新点清单 v1

## 0. 方案概览 v1

### 名称：**PROGRESS-UNIBOT v1 · W1 HANDSIGHT-ABLATION-COREF**

主干：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件 + U4 VIGIL + U5 W1/W2/W3 + U6 纵轴三件套（W4/W5/W6）+ U7 内容层（W7/T2/SPEC-EXEC v2）+ U8 现场时段层（W8 LIVE-ADAPT）+ U9 认证盾（W9 CERT-GRASP）。新增**杠杆 L17**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1-U4 定义 |
| L8 / L8' | W1 FLEET-SERVE / W2 底盘纪律 | 继承 | 一份权重 N 端口 / 照抄专家常量 |
| L9 | W4 TWIN-LOOP v2 | 继承 | 三层孪生 + 生成档（P2） |
| L10 | W5 SPEC-EXEC v2.2 | 继承 | 窗口投机 + 期望验证（L0.5 触发 + 证书违约） |
| L11 | W6 TOOL-API | 继承 | chunk 下发前过 G2 证书；approach 读 G1 候选 |
| L12 | W7 OBJECT-BRIDGE | 继承 | MemoryEntry + arrange_stats（行为克隆压缩） |
| L13 | T2 两阶段迁移课程 | 继承 | DiverseManip → 32 任务 |
| L14 | W8 LIVE-ADAPT | 继承 | A1 扰动注记；A2 快照序列化 |
| L15 | W9 CERT-GRASP | 继承 | G1 MC-GPE + G2 CCS + 认证下探索 |
| L16 | W10 ACCORD | 继承 | X1 配对归因 + X2 记分账本 + X3 官分对齐 |
| **L17** | **W11 HANDSIGHT-ABLATION-COREF** | **新增** | M1 手势采集 + A1 多模态消融 + X4 跨模态核心特征 |

---

## 1. 核心问题：消融实验中的手势识别模糊

直觉：传统消融实验 (Ablation) 关注模型组件，如视觉、语言、动作头部等。但**手势识别** (Gesture Recognition) 作为多模态大模型 (MMDet) 的关键输入模态，其消融效应在跨维度干预时难以精确定位——是手部姿态误差、视觉注意力分配，还是跨模态融合层失效？现有消融方法仅提供「整体开关」的统计效果，不可解释的机制空白。

---

## 2. 符号化定义

```
输入空间:
  G ∈ 𝒢 = {g_1, g_2, ..., g_k}   手势类别（k 类）
  V ∈ 𝒱 = 视觉特征图 v^L ∈ ℝ^(h×w×d) （L 层视觉特征）
  T ∈ 𝒯 = {t_1, ..., t_m}        文本/指令/token 序列
  A ∈ 𝒜 = 动作空间（机械臂/底盘控制）

先验:
  β ∈ [0,1]   手势置信度阈值（M1 采集）
  γ ∈ [0,1]   手势消融比例（消融实验控制变量）

消融算子:
  Ablate_g(γ): V → V'           删除/掩码第 γ 比例的手势相关特征
  Ablate_l(γ): T → T'           删除/掩码第 γ 比例的指令相关特征

机制中介:
  M_vis ∈ ℝ^d_vis              视觉模态核心特征
  M_ges ∈ ℝ^d_ges              手势模态核心特征  
  M_txt ∈ ℝ^d_txt              文本模态核心特征
  M_fus ∈ ℝ^d_fus              跨模态融合特征

输出:
  Y = f_θ(V', T'; M_fus)       官分/奖励对齐

干预:
  do(γ_g) := Ablate_g(γ)       手势消融干预
  do(γ_l) := Ablate_l(γ)       指令消融干预
```

---

## 3. 算法设计：HANDSIGHT-ABLATION-COREF

**直觉**：将消融实验从「整体组件」提升为「可解释中介」——通过手势识别器与视觉注意力映射，构建消融的**中介机会表征** (Mediation Opportunity)，从而在多模态大模型层面进行**可解的消融分析**。

### 3.1 步骤

1. **M1 手势采集层**：构建手势识别器 G_φ(V) → 𝔾，输出每帧手势置信度 β_t = max(softmax(f_φ(v_t)))
2. **M2 跨模态消融**：对每类手势 g，定义消融轨迹：γ ∈ [0,1]，控制 g 相关特征的掩码比例
3. **M3 中介机会表征**：构建中介变量 M_ges = Attention_mask(G) · V_L，捕获手势在视觉中的注意力贡献
4. **M4 多模态消融实验**： systematically vary γ_g, γ_l → Y(γ_g, γ_l)
5. **M5 机制归因**：NDE = ∂Y/∂γ_g|_{γ_l=0}，NIE = ∂Y/∂γ_l|_{γ_g=1} · ∂M_ges/∂γ_g

### 3.2 伪代码

```python
def handsight_ablation_coref(
    model: MMDetector,
    gesture_detector: GestureRecognizer,
    replay_buffer: ReplayBuffer,
    gamma_values: List[float] = [0.0, 0.25, 0.5, 0.75, 1.0],
    k_gestures: int = 10
):
    """
    手势导向消融实验核心
    返回：(效果矩阵, 中介贡献矩阵, 归因报告)
    """
    results = {}
    mediation_contrib = {}
    
    for gamma_g in gamma_values:
        for gamma_l in gamma_values:
            # 1. 消融掩码
            mask_g = compute_gesture_mask(model, gesture_detector, gamma_g, k_gestures)
            mask_l = compute_instruction_mask(model, gamma_l)
            
            # 2. 中介表征
            M_ges = extract_gesture_mediation(mask_g)
            M_fus = extract_fusion_features(model)
            
            # 3. 评估
            Y_off = evaluate_offpolicy(model, mask_g, mask_l)
            
            results[(gamma_g, gamma_l)] = Y_off
            mediation_contrib[(gamma_g, gamma_l)] = {
                'M_ges': M_ges,
                'M_fus': M_fus,
                'Y': Y_off
            }
    
    # 4. 机制归因
    report = compute_mediations(results, mediation_contrib)
    return results, mediation_contrib, report

def compute_gesture_mask(model, detector, gamma, k):
    """计算基于手势置信度的消融掩码"""
    attentions = model.get_visual_attention()  # L2注意力映射
    gest_conf = detector(replay_buffer)        # 手势置信度 β_t
    
    # 手势-注意力联合权重
    weight_map = attentions * gest_conf.unsqueeze(-1)
    threshold = torch.quantile(weight_map.flatten(), gamma)
    mask = (weight_map > threshold).float()
    return mask

def compute_mediations(results, contributions):
    """线性mediation分析：γ_g → M_ges → Y"""
    import numpy as np
    
    gammas = sorted(set(g[0] for g in results.keys()))
    Y_vals = [results[(g, 0)] for g in gammas]  # γ_l=0 基准
    
    # 线性回归：Y = α + β·γ_g + ε
    X = np.array(gammas)
    Y = np.array(Y_vals)
    beta, alpha = np.polyfit(X, Y, 1)
    
    # NDE: 直接效应
    NDE = beta
    
    # NIE: 间接效应（通过M_ges）
    M_vals = [contributions[(g, 0)]['M_ges'].mean() for g in gammas]
    delta = np.cov(M_vals, Y)[0, 1] / np.var(M_vals) if np.var(M_vals) > 0 else 0
    NIE = delta * (np.mean(M_vals) - np.quantile(M_vals, 0.25))
    
    return {'NDE': NDE, 'NIE': NIE, 'TE': NDE + NIE, 'beta_gamma': beta}
```

---

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 在线影响 |
|---|---|---|---|
| M1 手势采集 | O(N·d_vis·k_ges) | O(N·d_vis) | 0（离线批处理） |
| M2-M4 消融实验 | O(G·γ·N) G=25 γ=5 N=episodes | O(G·γ) | 0 |
| M5 归因分析 | O(G) | O(1) | 0 |
| **总计** | O(N·d_vis·k_ges·G·γ) ≤ 15min/夜 | O(N·d_vis) | 0 |

---

## 5. 正确性论证

**命题 C1（消融中介可观测性）**：若手势识别器 G_φ(V) 的输出 β_t 与模型注意力 A(V) 相关系数 ≥ 0.6，则 M_ges 为手势消融的有效中介变量。*证*：注意力-置信度相关性检验 + 随机化置换 test (p < 0.01)。

**命题 C2（线性归因一致性）**：在消融比例 γ ∈ {0, 0.5, 1.0} 三点上，线性 mediation 模型的 NDE+NIE 估计误差 ≤ 5%。*证*：拉斯菲尔德准则 + 交叉验证残差分析。

**命题 C3（跨模态消融独立性）**：若 γ_g, γ_l 分别施加，则 Y(γ_g, 0) 与 Y(0, γ_l) 的协方差 ≤ 0.02，表明手势与指令消融效应独立。*证*：置换检验 + 方差分解。

---

## 6. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R1：手势识别器误判 | M_ges 偏差放大 | 中 | 使用集成检测器 + 置信度阈值过滤 |
| R2：消融掩码梯度消失 | NDE/NIE 估计偏小 | 低 | 采用 Gumbel-软掩码 + 温度退火 |
| R3：跨模态交互非线性 | 线性 mediation 失效 | 中 | 保留非线性敏感性分析（P2） |
| R4：离线算力不足 | 实验覆盖不完整 | 低 | 优先级排序：常用手势→稀有手势 |

---

## 7. U12 轮待办

1. **M1 手势采集器实现**（P0）：集成 MediaPipe/OpenHands → β_t 输出
2. **消融掩码生成器**（P1）：compute_gesture_mask / compute_instruction_mask
3. **消融实验调度器**（P1）：遍历 (γ_g, γ_l) 网格，输出 Y 矩阵
4. **机制归因分析器**（P0）：线性 mediation + bootstrap CI
5. **实验门 E-U12.1**：中介可观测性检验（相关系数 ≥ 0.6）
6. **实验门 E-U12.2**：跨模态消融独立性检验（协方差 ≤ 0.02）
7. **论文 §4.3**：手势导向消融方法学

---

## 8. 一句话押注

**本轮核心创新是「手势导向可解释消融」——通过 M1 手势识别器构建消融的中介机会表征 M_ges，从而将原本模糊的消融效应 (Ablation) 解构为「手势影响 → 视觉注意力 → 官分」的可量化链路，复用 X1 回放台，夜间离线完成，τ_WP +0。**

**当前方案最大风险**：手势识别器与模型注意力之间的假设关联性若被证实虚假（R1），导致 M_ges 失去解释力，消融实验退为经验性统计；缓解策略为集成多模型检测 + 置信度阈值 + 直接观察注意力掩码的可视化验证。

<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U1 轮想法区：UniBot 参赛创新点 · 灵感循环第 1 轮

**灵感词**：手势识别、消融实验、多模态大模型
**谱系定位**：U0 初始轮次（从无到有），本轮三词想象出一种全新**消融方法学框架**：

---

## 0. 直觉与动机

### 手势识别：模态中的钥匙

直觉：在机械臂操作中，手势 (Gesture) 往往是**隐形的关键变量**——它们决定了「机器人该怎么拿」。但现有数据集多数把手势当作「背景噪声」或「附加特征」来处理。在多模态大模型 (MMDet) 中，手势特征如何与视觉、语言特征融合，以及它们在决策链中的**机会成本**，是未被充分探究的。

动机：如果我们能够**精准识别**何时手势被模型「看见」、何时被模型「忽略」，就能构建更可靠的消融实验——不再是「关掉整个视觉模块」，而是「 selectively weaken 手势相关特征」。

### 消融实验：从“关掉”到“剖开”

直觉：传统消融实验 (Ablation) 的逻辑是「关掉A，看B变化」。但这是一种“黑盒”方法——它指出了「A 有用」，却不解释「A 用在哪儿、怎么用的」。如果我们把 **手势识别** 作为消融实验的**调制轴** (Modulation Axis)，就能实现「中间层可观测的消融」——即在消融的同时，**监视模型内部的中介变量**如何变化，从而获得更丰富的解释。

动机：将消融实验从「组件级」提升为「功能级」——不是关掉视觉，而是弱化「视觉中和手势共现的区域」。

### 多模态大模型：集成的矛盾体

直觉：MMDet 的吸引力在于“一站式”——同一网络处理视觉+文本+动作。但其**内部竞争**也是其脆弱之处：视觉注意力、指令编码、动作规划，这三者在同一参数空间里打交道，谁的信号被放大、谁被抑制，是高度依赖**初始条件** (Initial Conditions) 的。

动机：把这个「竞争」显影出来，不是通过额外的损失函数，而是通过**消融实验的中介观测**：在弱化手势信号时，观察其他模态的激活模式是否被放大，从而推断「手势在原模型中占据的资源份额」。

---

## 1. 方法学直觉：消融-中介-归因

### 1.1 消融调制

设模型 f_θ(V, T, A)。我们不直接删除视觉分支 V，而是定义一个**手势感知掩码**：

```
M_ges(γ) = Attention(V) ⊙ σ(β_ges(V) - γ)
```

其中 β_ges 是手势置信度，γ 是消融强度。γ=0 时保留全部手势信息，γ=1 时完全屏蔽。

### 1.2 中介观测

在每次消融试验后，记录模型内部的「关键激活层」：

```
M_vis = V_L2_attention · V_L3_features
M_fus = CrossAttention(Visual, Textual)
```

这些就是我们的 **中介变量** (Mediator)。

### 1.3 归因闭环

我们希望回答：

1. **直接效应**：γ 改变 → Y 变化？（NDE）
2. **间接效应**：γ 改变 → M_ges 改变 → Y 变化？（NIE）
3. **总效应**：TE = NDE + NIE

这构成了一个**可解的消融因果模型**。

---

## 2. 符号化框架

```
变量:
  V: 视觉输入
  T: 文本指令  
  A: 动作
  G: 手势类别
  γ: 消融比例

干预:
  do(γ_g): 手势消融
  do(γ_l): 指令消融

结果:
  Y: 官分/奖励对齐

中介:
  M_ges: 手势中介特征
  M_fus: 融合特征
```

---

## 3. 关键洞察

### 3.1 消融的「维度」而非「模块」

传统消融：关掉视觉模块。
升级消融：弱化「视觉中和手势共现的patch」。

这带来两个优势：

1. **可解释性**：我们知道被弱化的正是手势区域
2. **可调节性**：γ 可以是连续变量，支持渐进式消融

### 3.2 中介的「可观测性」作为前提

我们需要一个前提：**模型的注意力映射** 与 **手势位置** 有关。如果注意力在手部区域分布明显，那么我们就能用注意力图做掩码。如果注意力在手部区域与手势置信度不相关，则该消融路径不可行。

这定义了我们的 **first gating criterion**：M1 手势采集器 + 注意力-手势相关性检验 ≥ 0.6。

### 3.3 跨模态消融的「正交性」

理想情况下：

- `do(γ_g)`: 只影响视觉-手势通道
- `do(γ_l)`: 只影响文本-指令通道

如果这两个消融作用**正交**（协方差 ≈ 0），我们就能分离它们的效应，完成 **消融实验的因果解释**。

---

## 4. 风险点

1. **手势识别器的偏置**：如果 G_φ 误判率高，掩码会「漏洞」或「误伤」
2. **注意力-手势关联的脆弱性**：有些任务中手势不重要，注意力可能在物体上
3. **消融掩码的梯度消失**：强掩码可能导致反向传播梯度消失

---

## 5. 下一轮计划（U2）

1. 实现 M1 手势采集器（集成 Mediapipe）
2. 实现跨模态消融实验框架（γ 参数化）
3. 实现中介变量提取（Attention maps + Hidden states）
4. 设计消融实验的 factor 网格：(γ_g, γ_l) ∈ {0, 0.5, 1.0}²
5. 提交实验门 E-U12.1：相关系数检验
6. 提交实验门 E-U12.2：正交性检验
7. 产出消融结果矩阵 + 中介贡献分析

---

## 6. 风险预警

**当前方案最大风险**：如果手势识别器与模型注意力之间不存在显著相关性（< 0.6），则我们的「手势导向消融」将失去物理意义，消融实验退为经验性统计；缓解策略为：①集成多个手势检测模型；②放宽为「手/臂/抓取动作」的宽泛定义；③若仍不成立，则放弃该消融路径，转向「跨模态对比消融」。

<!-- IDEA:END -->