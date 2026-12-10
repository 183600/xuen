# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 玄 · 

## R17 轮思考过程

### 直觉层

**思考者人类视角下：**

我站在实验室里，面对着一堆失败的记录。在R16我们解决了"为什么会失败"和"失败后怎么办"，现在R17要面对最后一个问题：**当机器人连到目标附近时，如何做到那最后 5 分钟的精准？**

这 5 分钟就是 5 分米——从"大致摆在这儿"到"顺利插进 USB-C 小孔"，从"把瓶子放在桌子上"到"瓶子稳稳卡进盒子里"。

我想到三个词：**视觉伺服**、**常识推理**、**演示数据**。

首先，**演示数据**是我们的宝藏。32k 条视频里，肯定藏着"终端操作"的精髓。我们需要从里面挖出：1) 终止帧当参考帧，2) 纠正动作的微调动作，3) 质量信号，4) 阶段难度。

其次，**视觉伺服**是把宝藏变成行动的手段。当我们知道"该往哪儿"时，怎么往？用视觉几何模型做 PBVS，用特征误差做反应式伺服，关键是要在亚毫米级。

最后，**常识推理**是填补盲区的先验。在演示数据里，我觉得我能看出"这个物体是脆的不可以再压了"、"这个容器可以放进去"、"这个角度能放得下"。这些不用标价钱都能猜到的东西，就是常识。

### 直觉动机

**R17 的核心洞察：**

32k 演示不是要让模型"学会"，而是要我们从中"提炼"出可以直接跑的闭环控制。

1. **闭环伺服不是全程**：从点A到点B，开环的 chunk 就够了。但从点B附近到点B，这 5 分米需要闭环。我们不需要训练一个新的大模型，只需要从现成的演示中"学点本事"。

2. **参考帧来自演示**：不必标定，目标终止帧就是我们的参考。这不就是"把现在的姿态吻合到理想状态"吗？

3. **常识是边界**：在"不确定"的地方，常识给出先验。在"知道"的地方，常识别管。

### 形式化思考

我们需要三个新工具：

**I-38 VSD (Visual Servo Distillation)**：从演示中蒸馏出闭环伺服策略。核心是把"目标终止帧"当参考，用几何模型做 PBVS，或用特征做反应式控制。关键是"场景特定度量自适应"——不用额外标定。

**I-39 CSR (Common-sense Prior Layer)**：把演示里的"常识模式"抽出来。物体的属性（脆/坚/能变形）、容纳关系、支撑关系、意图推断。输出不是控制指令，而是"先验/约束"。

**I-40 DQC (Demonstration Quality Curation)**：把演示数据"整理"成好用的东西。质量加权微调、事件边界再标注、微校正行为挖掘、参考帧库构建、覆盖图绘制。这样，同一个演示数据既是训练燃料，还是伺服的参考，还是常识的语料。

### 关键问题

**问题 1：闭环的触发时机？**
- 当伺服坐标误差 < 阈值τ 时交还给 VLA？
- 当检测到 CONTACT 时启动螺旋搜索？
- 这样的切换会不会导致"抖动"或"步数膨胀"？

**问题 2：参考帧的匹配问题？**
- 演示中的目标终止帧是否等同于当前 episode 的目标？
- 如果位置轴有偏差，怎么办？
- 解决方案：用"相对几何"而非"绝对坐标"，参考 F138 的 "目标相对对应"。

**问题 3：常识的可靠性？**
- 先验会不会在特定场景下误导？
- 解决方案：π 阈值 + log-odds 融合 + advisory-only 设计。

### 风险与退路

1. **参考帧失匹配**：如果演示的目标位置与当前 episode 差别太大，VSD 会"跑错方向"。退路：VSD 只在 DTM 修复回合介入。
2. **特征不稳**：UniBot 场景比实验室装配台更杂。退路：双相机冗余 + 置信度回退。
3. **常识幻觉**：VLM 可能给出错误的"常识"。退路：π 闸门+advisory-only+log-odds 三重防线。
4. **数据权重过陡**：QDW-BC 若权重选得不好，导致过拟合。退路：N_eff 闸门 + 退回均匀 SFT。

### 结论

R17 的方案是：**把演示数据当作三重资产**——燃料、参考帧库、常识语料——并通过 VSD、CSR、DQC 三个算法层，将"闭环精修"从"开环盲区"变成"可收敛的闭环"。

**最大风险仍是参考帧位置轴的失匹配**：在不知道当前 episode 目标具体位置的情况下，用演示中的目标帧当参考，可能导致伺服收敛到错误位置。必须依赖 F138 的目标相对几何机制，确保伺服坐标的相对性，或者设计fallback策略。

---

## 方案要点总结

1. **VSD (I-38)**：闭环伺服精修——从 32k 演示蒸馏参考帧与纠正动作，实现亚毫米闭环收敛
2. **CSR (I-39)**：常识先验层——把"物体属性/容纳/支撑/意图"抽结构化输出，advisory-only+π 闸门
3. **DQC (I-40)**：数据统一加工层——QDW-BC 加权+事件再标注+微校正挖掘+参考帧库+覆盖图

**核心公式**：
- 伺服收敛：‖εₜ‖ < τ_{precise} = 5cm 时交还 VLA
- 常识置信：π_k = σ(logit(P_k) + logit(P_k^{base})) ≥ 0.7 启用
- 权重机制：w_t ∝ exp(p(s,t)/τ_w) × (1 + β × difficulty)
- 风险控制：N_eff ≥ 0.5N 防止权重过陡

**最大风险**：参考帧失匹配——演示目标构型 ≠ 当前 episode 目标位置，伺服坐标须用物体相对几何而非绝对像素(F138 的目标相对对应是正解)

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL17 参赛产物(灵感循环 R17 · 视觉伺服 / 常识推理 / 演示数据)· session v3 · 第 17 轮

## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F131–F142 为本轮(检索日期 **2026-12-09**)新文献核查;F143 为官方页/仓库/数据集同日复核;F1–F130 继承 R1–R16,本轮只复核不重复展开。
- **内部事实**:F77–F80 为内部探针/模拟结果,非官方公开数据;引用时标注「内部」。
- **工作假设**:「榜首成功率<30%」与「头部未系统利用闭环精修/常识先验/数据质量分层」仍无法从官方榜单核实——leaderboard 与 runs 均「Coming Soon」。本轮继续用 HandsOn(29.1%)、MolmoSpaces(−50%干扰物)、RoboDojo(12.8%)等相邻基准间接支持。
- **轮次**:R16 活跃 26 项;本轮吸收 I-1 入 I-40、新增 I-38/I-39/I-40 → 活跃 **28 项**(P0 9,P1 19),冻结 2 项(I-22/I-27)。

## 1. 核心事实库 v17

| ID | 事实 | 来源 |
|---|---|---|
| **F131** | **VGM-VS**:预训练前馈视觉几何模型做闭环 PBVS;USB-C/RAM 插入亚毫米@30Hz;参考帧来自演示目标终态 | https://arxiv.org/abs/2609.28312 |
| **F132** | **Residual RL VS**:逆雅可比 PI+SAC 残差策略;延迟补偿卡尔曼滤波;误差 1.1-1.4mm→0.3-0.7mm | https://arxiv.org/abs/2611.19318 |
| **F133** | **Active Observation**:双臂一臂作观察者;94%抓取 vs 64%固定相机 | https://arxiv.org/abs/2611.30658 |
| **F134** | **RodForesight**:伺服粗逼近+世界模型预测选块;成功率 88.9%→96.7% | https://arxiv.org/abs/2609.12103 |
| **F135** | **ProgressFlip**:QDW-BC 加权 BC;RoboDojo +11.6%,vanilla BC 6.7%→90% | https://arxiv.org/abs/2611.38804 |
| **F136** | **VAGA**:运动信号+VLM 双通道定位事件边界 | https://arxiv.org/abs/2612.13611 |
| **F137** | **MolmoSpaces**:常识分类法;杂乱场景成功率掉 >50%、错抓 30% | https://arxiv.org/abs/2610.41377 |
| **F138** | **WM-VS**:4D 伺服坐标+反应式策略;RGB-only;30/30 试次 RMSE≤初值 10% | https://arxiv.org/abs/2609.20892 |
| **F139** | **Knowing Where to Look**:log-odds 贝叶斯融合 3D 体素信念场 | https://arxiv.org/abs/2611.00499 |
| **F140** | **OrganizeIt**:VLM 关系+MPT 度量;幻觉被结构隔离 | https://arxiv.org/abs/2612.04581 |
| **F141** | **CMAR-search**:功能性场景先验 (次要) | https://arxiv.org/abs/2610.30606 |
| **F142** | **Embedded S2R**:习得到达+力导螺旋搜索;70%/74% 真机完成率 | https://arxiv.org/abs/2611.15658 |
| **F143** | **官方复核维持**:challenges 32/32,000/169h;handboard/runs「Coming Soon」;仓库 2 commits;HF 32 数据集 | https://unibot.unitree.com |

## 2. 痛点 v17(P-59~P-61)

| 痛点 | 核心 |
|---|---|
| **P-59 精修段闭环真空** | 接触建立是头号失败模式;VLA 开环在亚毫米盲区失效 |
| **P-60 语义先验缺失** | 干扰物/未见物品成功率↓>50%、错抓 30% |
| **P-61 演示数据平用** | 33,276 段均匀消费,45% 训练资源浪费 |

## 3. 核心算法设计

### 3.1 I-38 VSD:Visual-Servo Distillation 演示蒸馏视觉伺服精修原语【P1】

**直觉**:从 32k 演示中提取"终段动作"作为闭环控制的"肌肉记忆"。

**形式化定义**:
- 参考帧库: $\mathcal{R} = \{(c_i, f_i^{target})\}$，$c_i$ 为物体类别
- 伺服坐标: $\epsilon_t = \phi_W(o_t, f^{ref}) \in \mathbb{R}^6$ (DINOv2 目标区域 + PBVS)
- 闭环策略: $\pi_{VSD}(e_t, h_t) \rightarrow \delta_{t+1} \in \mathfrak{se}(3)$
- 收敛阈值: $\|\epsilon_t\| < \tau_{precise}=5cm$ 即可交还 VLA

**算法步骤**:
```
def precise_step(obs, srv):
    tgt  = oaa.locate(obs, srv.slot.target)       # CSR 条件化
    ref  = srv.ref_bank.nearest(tgt.cls)          # DQC 参考帧库
    e_t  = kalman(servo_coord(obs, ref, tgt))     # 4D 伺服坐标 + 延迟补偿
    if norm(e_t) < TAU_ENGAGE:     return handover()
    if srv.conf(e_t) < RHO_MIN:    return base_chunk(obs)
    v = srv.policy(e_t, prop_hist(obs))
    if gcs.signature(obs) == CONTACT:
        v = spiral(v, gcs.residual_dir(obs))     # 螺旋搜索
    return ee_delta_to_joint(v, obs)
```

**复杂度**: $O(T_{precise})$，$T_{precise}=10-15$ 步；特征 $O(1)$，增益 $O(36)$

**正确性**: PBVS 收敛性 + 参考帧场景自适应 + π 闸门控制

**风险**: 参考帧位置轴失匹配；特征不稳定；PSV 开关抖动

---

### 3.2 I-39 CSR:Common-sense Prior Layer 常识先验层【P1】

**直觉**:把演示中的"常识规律"抽成结构化先验，在不确定时指明方向。

**形式化定义**:
- 常识查询: $Q_{cs} = \{q_1,...,q_k \mid q_i \in \{\text{attr}, \text{nest}, \text{support}, \text{intent}\} \}$
- 先验置信: $\pi_k = \sigma(\logit(P_k) + \logit(P_k^{base}))$，π ≥ 0.7 启用
- 软约束: $\phi_{cs} = \sum_k w_k \cdot \max(0, \pi_k - \theta_k)$
- π 闸门: $U_{cs} = \mathbb{1}[\pi_k \geq L_k/(G_k+L_k)]$

**算法步骤**:
1. AIC 门触发 → VLM 结构化查询
2. log-odds 融合几何证据
3. π 阈值筛选 → 输出到 M3D、OAA、GCS、HIT

**复杂度**: $O(|Q_{cs}| \cdot L_{VLM})$，实际 < 50ms

**正确性**: MolmoSpaces 量化印证；log-odds 防止先验污染

**风险**: 32 任务模板未覆盖 all cases；VLM 与模型时序不同步

---

### 3.3 I-40 DQC:Demonstration Quality Curation 数据统一加工层【P1 · 吸收 I-1】

**直觉**:32k 演示是"矿藏"，DQC 负责"挖掘、筛选、加工、储存"。

**机制六通道**:
1. **质量评分**: $q = w_1 \cdot \text{smoothness} + w_2 \cdot \text{efficiency} + w_3 \cdot \text{terminal\_slack}$
2. **子任务再标注(VAGA 式)**:吸收 I-1，运动信号+VLM 双通道
3. **帧级进度(QDW-BC)**:QDW-BC 权重微调
4. **微校正挖掘**:≥5k 伺服对 → I-38 训练
5. **参考帧库**:终态帧按物体构型索引
6. **覆盖图**:薄格指路 sim 注入

**伪代码**:
```
for seg in 33276 段:
    stages = vaga_relabel(seg)            # 子任务边界
    prog   = progress_model(seg)           # 帧级进度
    q      = quality_score(seg)
    if seg.terminal:
        servo_pairs += extract_pairs(seg)
        ref_bank   += terminal_frame(seg)
    weights = qdw(prog, stage_diff)
base_finetune(base, weights, gate=N_eff>=0.5N)
```

**复杂度**: 1 GPU·天离线处理

**正确性**: QDW-BC 提升 RoboDojo +11.6%；VAGA 85% 人工一致率

**风险**: 权重过陡→N_eff 塌缩；边界误检

---

## 4. 验证与风险

### 4.1 验证协议 v17

| 实验 | 目标 | 成功判据 |
|---|---|---|
| **E54-VSD×DQC** | 闭环精修 | 精修族 +≥3pt；收敛率 ≥85%；延迟 ≤ API 预算 1/2 |
| **E55-CSR** | 常识先验 | 未见物品轴 +≥2pt；干扰物误抓率降 ≥20%；π ≥ 0.7 启用 |
| **E56-联调** | 全栈 | BL-43 held-out；AIC/CSR 调用 ≤3 次/episode；延迟 p99 可接受 |

### 4.2 退路策略

- **VSD 退路**:仅作 DTM 修复原语；关闭 PRECISE 段，回开环多候选
- **CSR 退路**:只做日志分析；π 闸门关闭单类先验
- **DQC 退路**:只留去重+质量过滤；权重回均匀 SFT
<!-- ARTIFACT:END -->
