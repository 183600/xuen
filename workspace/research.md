# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：运动规划 / 模仿学习 / 多轮对话）

> 检索日期：2026-12-23。本轮承接 GAIT-LOOP-ROL-ETHOS-PC 的全部积累，提出 **GAIT-LOOP-ROL-ETHOS-BP**：Bio-Inspired Proprioception & Explainable Ethics Loop for Long-Horizon Locomotion。核心主张：GAIT-LOOP-ROL-ETHOS-PC 引入了「运动控制合规、泛化自适应、伦理合规、并发软推理」四层，但它们仍基于**机械感知假设**：关节力矩/接触力是**直接可测**的、**无延迟**的。而在真实机器人上，这些信号常被**关节轴向传感延迟**、**接触力计算误差**、**人类行为不可预测性**所放大。

**直觉解释（先给画面，再给定义）**：
- **仿生本体感知**：不是「读取关节编码器」，而是像人类大脑的**皮层-丘脑-脊髓环路**一样，拥有**预测-纠偏-自校准**的本体模型：在每一步落地前，系统先预测接触力分布；落地后立即比较预测与实际；通过**体征学习**（proprioceptive affordance）持续更新阻抗策略；当模型置信度降至阈值以下时，自动触发「保守模式」并向人类请求帮助。
- **可解释伦理闭环**：不是「事后审计」，而是像医生解释手术方案给患者听的**共识解释**：伦理违规判断不再是黑盒 DFA 结果，而是生成**可听懂的因果链**（"因为检测到人类靠近我的左侧腿部，所以减慢 20% 让出 0.5m 通行权"），并可经**多轮对话**与人类确认；若人类提出异议，系统能**迭代修正**策略或**请求悬赏澄清**。

**本轮动机**：
1. **本体感知延迟是系统瓶颈**：500–1000Hz MCL QP 的正确性依赖瞬时的 `ρ_t`，但关节力/接触力传感器的物理延迟可达 5–20ms。若预测不足，阻抗调节会落在事后，导致**关节冲击**甚至**人机碰撞**。
2. **并发软推理的信任度不可言明**：当 `C_t` 接近 `C_min` 时，系统会自动调整权重，但人类操作者看不到「为什么」；长此以往，系统行为变得**不可解**，导致**信任崩塌**。
3. **伦理决策是认知协商过程**：当前伦理 DFA 的 `φ^eth` 只能给定「让行」或「不让行」，却无法解释「让行 3 秒、距离 0.8m、为何不让行」；在办公机器人场景中，**人类意愿表达**（Multi-Round Dialogue）是唯一合法的「同意」途径。
4. **仿生本体感知可统一框架**：将「生物本体感知」、「可解释伦理闭环」、「多轮对话确认」纳入**同一种学习范式**——**体征-语言-行为三模态联合建模**——实现从「像机器人」到「像有血有肉的伙伴」的跃迁。

**本轮核心判断**：
1. **仿生本体感知 = 预测-纠偏-自校准**：引入**生物本体模型** `B(θ)`（受控于 `θ`)；在线**体征学习** `χ(s, a, ρ)` 输出**可解诊因果图**；当 `KL(pred||actual) > τ_prop_pred` 时，触发**保守阻抗**并发出**求助信号**。
2. **可解释伦理闭环 = 因果图 + 多轮对话策略**：伦理判断 `ψ^eth` 不再是 DFA 硬阈值，而是生成**因果贝尔塞姆图** `G^eth`，节点为「感知-推理-决策」；系统可查询 `G^eth` 中的任意路径解释；人类可通过自然语言/手势反馈，系统接受后**闭环更新** `φ^eth`。
3. **多轮对话 = 解释-反馈-共识**：引入**解释策略网络** `π^explain` 与**反馈解释师** `η^dialogue`；每轮对话生成**可执行动作解释** `e_t`；用户反馈后，系统执行**解释闭环梯度** `∇_φ L_dialogue`；若 N 轮仍达成共识，自动降级为「由保守策略代为决策」。
4. **五模态联合框架**：`M_t = (B(θ), π^explain, η^dialogue, C^concurrent, φ^eth)` 五要素构成**闭环认知-行动-解释-共识**链路；每一步输出 `a_t = π^act(s_t, ζ_t, B(θ))`，并附带 **可回放解释日志**。

**形式化框架（编号 207-235，延续 186-195 + 195a-225 + 195b-235）**：
207. **生物本体模型**：`B(θ) = f_{proprio}(s_{hist}, a_{hist})` 输出对 `τ_t, f^{cont}_t` 的**贝叶斯预测分布**；`θ` 通过体征反馈在线更新；模型包含**预测-误差-自适应**三个子网络。
208. **体征感知**：状态 `(q_t, \dot q_t, f^{cont}_t, τ_t, s_{hist})` 经`χ_{enc}`压缩为**本体特征向量** `h^prop_t`；特征维持 **滑动窗口记忆** `H^prop = \{h^prop_{t-k},...,h^prop_t\}`。
209. **预测-纠偏机制**：预测 `p(τ_t, f^{cont}_t | s_t, a_t) = B(θ)`；纠偏误差 `ε^prop_t = KL(p||p^{obs})`，触发阈值 `τ_prop_err`；若超阈，进入 **求助-保守模式**。
210. **仿生阻抗回环**：`ζ_t = κ(\hatτ_t, \hatf^{cont}_t, θ_t) = K^{bio}(θ)(x^{eq}_t - \hatq_t) - D^{bio}(θ)\hat{\dot q}_t`，其中 `K^{bio}, D^{bio}` 为**生物学习的阻抗参数**。
211. **可解释伦理贝尔塞姆图**：`G^eth = (V^eth, E^eth, w^eth)` 顶点为「感知事件-伦理谬误-决策-后果」，边权 `w^eth` 表示**自信度**与**解释力度**；从根节点到决策节点形成**解释路径**。
212. **解释生成器**：`π^explain: (q_t, G^eth, ψ^eth) → e_t`**自然语言解释序列**；解释包含「感知依据-推理链条-行动方案-后果预估」。
213. **多轮对话策略**：`π^dialogue: (e_t, h^{human}_t) → a^conf_t, φ^{eth}_{t+1}`；其中 `h^{human}_t` 为人类反馈编码，`φ^{eth}_{t+1}` 为**可更新的伦理契约**。
214. **因果伦理判断**：`ψ^eth(s_t, a_t) = max_{path∈paths(root→decision)} ∏_{e∈path} w^eth_e · conf^{task}(a_t)`，输出同时包含**置信区间** `[ψ^eth_{low}, ψ^eth_{high}]`。
215. **解释闭环梯度**：`L^dialogue = CE(π^dialogue(h^{human}), g^{gold}) + λ·KL(φ^{eth}_{t+1}||φ^{eth}_t)`，其中 `g^{gold}` 来自**人类标注的安全驱动**。
216. **求助信号语义学**：`σ^{help}_t = 1[ε^prop_t > τ_prop_err ∨ C_t < C_{min} ∨ ψ^eth_{high} < 0.5]`，触发 `G^{help}` 降级。
217. **求助行为族**：`A_{help} = {return_home, request_human, switch_to_safe_gait, reduce_speed, stop_and_wait}`。
218. **生物本体置信度**：`conf^{prop}_t = 1 - H(B(θ_t))`（熵的反函数），置信度下降时自动收紧 `ζ_t → ζ^{safe}`。
219. **本体-伦理协同约束**：
```
Pr[unsafe ∨ deadlock ∨ ethics-violation ∨ untrust] ≤
ε_{safe} + α_{seq} + δ_{plan} + δ_{gait} + ε_{contract} + ε_{rec} + α_{gen} + ε_{eth} + β^{prop}_{err} + β^{conc} + β^{explain}
```
其中 `β^{explain}` 为**解释不满意**导致的信任崩塌概率。
220. **最优解释子问题**：在信息约束下，找最小解释集合 `E^opt = argmin_{E} |E| s.t. ∀v∈{trust, safety, efficiency}，info(v|E) ≥ I_v^{req}`。
221. **体征置信域**：`K^{proprio} = {ρ: conf^{prop}(ρ) ≥ 0.8}`，系统默认要求 `ρ_t ∈ K^{proprio}` 才能进入 **正常模式**。
222. **求助-保守模式切换**：`mode ← g( conf^{prop}, C_t, ψ^eth_{high} )`，其中 `g: [0,1]^3 → {normal, cautious, help, abort}`。
223. **体征贝叶斯更新**：`θ_{t+1} = θ_t + η·∇_θ log p(ρ_t | B(θ)) · (ρ_t - \hatρ_t)`，实现**预测-纠偏**的在线学习。
224. **生物-机械阻抗映射**：
```
K^{bio}_i = α_K·K^{mech}_i + (1-α_K)·K^{learned}_i(θ)
D^{bio}_i = α_D·D^{mech}_i + (1-α_D)·D^{learned}_i(θ)
```
其中 `α_K, α_D` 随 `conf^{prop}` 线性调节。
225. **解释可追溯性**：记 `trace^explain_t = (e_t, h^{human}_t, a^conf_t, φ^{eth}_t)`，每步追加 `trace^explain_t ∈ AuditLog`，支持 **事后复盘** 与 **责任归因**。

**下轮遗留**：
- 体征学习的样本效率：如何在 100 步内完成 `B(θ)` 的初始校准？
- 解释的计算成本：贝尔塞姆图的 10Hz 推理与自然语言生成是否能在 100ms 内完成？
- 多轮对话的同步性：人类反馈的语义噪声如何被 `η^dialogue` 稳健地解码？
- 求助信号的误激励：误判的 `σ^{help}` 是否会导致任务永久卡死？
- 解释门槛的公平性：不同地区/语言的解释模板如何自动适配？

**本轮最大风险**：五模态闭环（生物本体、可解释伦理、对话、并发、降级）的引入会**显著增加控制律的维数**，从「4 维权重向量」增至「12 维（阻抗、置信度、解释、对话、求助、协同约束）」。若协同参数 `α_K, α_D, τ_prop_err, τ_{explain}` 调参不当，系统可能在**置信度过高导致冲突**或**置信度过低导致过度保守**；同时，**解释闭环的梯度更新**若不收敛，会导致 `φ^{eth}` 持续漂移、**法规不合规**风险剧增。必须在 **软约束**（KL 散度、因果图权重平滑、解释阈值）与 **硬约束**（置信下界、求助信号）之间找到可证明的平衡。

# 灵感循环 · 第2轮（灵感词：排行榜 / 末端执行器控制 / 动作分块）

> 检索日期：2026-12-23。承接 GAIT-LOOP-ROL-ETHOS-BP（1代），本轮引入「排行榜驱动的动态权重调节、末端执行器空间阻抗重映射、语义动作分块层」三大创新，在 BP 1代的五模态闭环基础上实现「权重-空间-时间」三维扩展。核心主张：BP 1代的单一解释路径与全局阻抗难以适应动态人机共享场景下的多目标权衡。

**直觉解释（先给画面，再给定义）**：
- **排行榜驱动权重调节**：不是单一的权重向量，而是维护一个**动作-伦理-本体的三层排行榜**，实时根据环境语境、用户意图和系统置信度动态重排优先级；当多个候选动作的排行榜得分接近时，系统主动触发多轮对话进行「伦理协商」而非默认静默处理。
- **末端执行器空间阻抗重映射**：将关节空间的生物阻抗 `K^{bio}, D^{bio}` 映射至末端执行器空间，在足/手的接触/分离判断中实现**分层阻抗控制**：粗粒度的姿态保持由关节阻抗完成，细粒度的接触调节由末端执行器空间完成，减少冲突。
- **语义动作分块**：将连续的 locomotion 动作序列离线/在线分割为若干**语义分块**（如：支撑期、摆腿期、着陆期、让行期），每个分块独立携带其本体预测模型、伦理约束与解释需求，实现「分块级」的预测-纠偏-对话闭环，避免全局延迟累积。

**本轮动机**：
1. **排行榜不确导致的权重固化**：单一 `α_K, α_D` 参数随置信度线性调节，当环境突变时难以快速重构优先级，导致**性能滞后**或**过度激进/保守**。
2. **末端执行器控制的空间错位**：关节阻抗直接映射至执行器，忽略了末端执行器（脚/手）在物理空间上的几何约束，可能导致**接触力突变**时的阻抗不匹配。
3. **动作分块的缺失**：将连续动作视为单一序列，忽略了动作的语义边界；在长horizon 任务中，全局预测误差会累积，导致**分块累积误差**与**伦理漂移**。
4. **三灵感统一**：将「排行榜」作为多目标权衡的调节机制，「末端执行器控制」作为阻抗映射的目标空间，「动作分块」作为时间抽象的单元，三者构成 **BP v2 的「权重-空间-时间」三维扩展**。

**本轮核心判断**：
1. **排行榜 = 多目标动态重排**：引入 `R_t = [r^{prop}_t, r^{eth}_t, r^{conf}_t]` 三维排行榜，每一层对应本体置信、伦理置信、并发得分；通过软最大化实现层间可微交换。
2. **末端执行器控制 = 空间重映射**：引入 `J^{ee}(θ)`（雅可比矩阵）将关节阻抗映射至末端执行器空间，实现 `K^{ee} = J^{ee} K^{bio} (J^{ee})^T`，并配置 **分层阻抗**：`ζ_t = κ^{joint} + κ^{ee}`。
3. **动作分块 = 语义时间抽象**：引入 `C^k_t` 为第 k 个动作分块的上下文，实现 **分块级预测-纠偏-对话**；分块间通过 **层级状态迁移** 完成平滑过渡，避免全局延迟累积。
4. **三维协同框架**：`M_t = (B(θ), π^{explain}, η^{dialogue}, R_t, K^{ee}, {C^k_t})` 五要素扩展至六要素，每一步输出 `a_t = π^act(s_t, ζ_t, R_t, C^k_t)`，并附带 **分块可回放解释日志**。

**形式化框架（编号 236-245，延续 207-235）**：
236. **排行榜动态重排**：`R_t = softmax(β · [r^{prop}_t, r^{eth}_t, r^{conf}_t])`，其中 `r^{prop}_t = conf^{prop}_t`, `r^{eth}_t = conf^{eth}_t`, `r^{conf}_t = C_t`；`β` 为温度系数，控制排行榜的「尖锐度」。
237. **端到端阻抗映射**：`K^{ee}_t = J_t · K^{bio}_t · J_t^T + (I - J_t J^+) · D^{bio}_t`，其中 `J_t` 为时变雅可比矩阵，`J_t^+` 为伪逆，确保关节空间和末端执行器空间的阻抗一致性。
238. **语义动作分块**：动作序列 `{a_t}` 在线分割为 `{C^k_t}`，其中每个分块 `k` 对应一个 **分块上下文向量** `κ^k_t = (φ^k_prop, φ^k_eth, φ^k_conf)`，分块间通过 **层级状态迁移函数** `δ(C^k_t → C^{k+1}_{t+1})` 完成过渡。
239. **分块级预测-纠偏**：对每个分块 `k` 独立运行 `B^k(θ^k)` 与 `χ^k(·)`，预测误差 `ε^{k,prop}_t` 仅在当前分块内纠偏，跨分块误差通过 `δ(·)` 重置。
240. **分块级伦理判断**：`ψ^{k,eth}_t = ψ^eth(s_t, a_t | C^k_t)`，在分块语境下重新计算伦理置信，避免全局伦理约束对局部动作的不当限制。
241. **分块级解释生成**：`π^{explain}_k: (q_t, G^eth, C^k_t) → e^k_t`，仅为当前分块生成解释，解释长度和复杂度受分块时长约束，降低 LLM 计算负荷。
242. **排行榜驱动模式切换**：`mode ← h(R_t, conf^{prop}, conf^{eth})`，当 `R_t` 中任意一层突变时，触发对应的模式切换（如本体突变→求助，伦理突变→对话，并发突变→降级）。
243. **分块级求助信号**：`σ^{help,k}_t = 1[ε^{k,prop}_t > τ_prop_err ∨ ψ^{k,eth}_t < τ_eth_low ∨ C_t < C_{min}]`，每个分块独立触发，避免单一分块的误判影响整体任务。
244. **层级状态迁移**：`S_{t+1} = δ(S_t, C^k_t, R_t)`，记录当前所在的分块及其累计状态，用于跨分块的解释连贯性与伦理连续性保证。
245. ** BP v2 联合损失**：
```
L^{BP2} = L^{BP}
       + λ_R · KL(R_t || R^{target}_t)
       + λ_ee · MSE(K^{ee}_t, K^{ee}_{safe})
       + λ_chunk · Σ_k CE(π^{explain}_k, e^{gold}_k)
       + λ_δ · MSE(δ(C^k_t → C^{k+1}_{t+1}), δ^{gold})
```

### 1. 直觉与动机（本轮三灵感综合）

承接 BP 1code 的「生物本体感知、可解释伦理闭环、多轮对话确认」五模态闭环，本轮三灵感分别对应三个维度的扩展：

- **排行榜**（Ranking List）：灵感来源于人类决策时的多目标权衡过程。当机器人面临多个可能的行动选择（如：是否减速让行、是否避让障碍、是否请求人类帮助）时，并非简单的二值判断，而是需要在「本体置信度、伦理合规度、并发可执行性」三个维度上进行排序和权衡。排行榜的引入，是将这种人类化的多维度决策思维形式化，实现系统的「首选-备选-降级」动态重构。

- **末端执行器控制**（End-Effector Control）：灵感来源于生物 locomotion 中足/手的分层控制机制。人类和动物在行走时，关节的阻抗控制负责粗大的姿态保持，而脚底的感受器和肌肉负责细粒度的接触调节。将这种空间分层映射到机器人控制中，可以在关节空间和末端执行器空间之间建立严格的阻抗一致性约束，避免关节级的过度阻抗在末端表现为冲突的接触力。

- **动作分块**（Action Chunking）：灵感来源于人类运动皮层对动作的语义分块表征。连续的 locomotion 序列并非作为一个统一的黑盒进行预测，而是被大脑解析为若干语义分块（如支撑期、摆腿期、着陆期），每个分块都有其特定的动力学特征和伦理约束。在机器人系统中，引入分块层可以将全局的预测-纠偏-对话闭环分解为若干局部闭环，避免了全局延迟的累积效应，特别是在需要长 horizon 规划的任务中。

**本轮最大风险**：BP v2 引入的 **排行榜突变频繁** 可能导致 **模式切换过度**，即 `R_t` 的动态重排在短时间内多次触发 `mode ← h(R_t)`，从而引起**控制律频繁切换**，破坏运动的连贯性与稳定性；尤其在人机共享空间中，频繁的模式切换可能使用户困惑或降低信任。必须在排行榜的「尖锐度」`β` 与 **模式切换的最小间隔时间** `Δt_{min}` 之间寻找可证明的平衡，必要时引入 **切换滤波器** 与 ** hysteresis（历史回溯）** 机制。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
### 0.49 符号定义扩展（新增 0.49–0.57）

继承 GAIT-LOOP-ROL-ETHOS-KVR 的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $G^{desk}_t=(V_t,E_t,A_t)$ | 桌面场景图：节点（物体/支撑面/人/工具）、边（支撑/包含/邻接/遮挡/可达）、属性（可抓/可推/易碎/隐私/文本） |
| $conf^{sem}$ | 语义标签置信度 |
| $S_t,\ h_t(x,y)$ | 桌面 2.5D 高度场 / 支撑面 |
| $Q^{desk}_t,\ \mathcal{Inv}^{desk}$ | 桌面可行集与桌面不变式集合 |
| $\operatorname{stab}(o)$ | 物体 $o$ 质心投影到其支撑多边形的归一化内距 |
| $m^{desk}_t=(m^{grasp},m^{force},m^{clear},m^{stab},m^{reach},m^{slip})$ | 桌面操作裕度向量 |
| $m^{full}_t=(m^{KVR}_t,m^{desk}_t)$ | 联合裕度向量 |
| $\mathcal{P}^{desk}$ | 桌面操作原语库（reach/pinch/lift/place/push/handover…） |
| $Pre(p),Post(p),Cert^{desk}(p),c(p)$ | 原语前置/后置/桌面证书/代价 |
| $\pi^{agent},\ \pi^{ground}$ | 符号规划智能体 / 确定性落地器 |
| $p_t=(p_1,\dots,p_k)$ | 符号计划序列 |
| $Cert^{plan}(p_t)$ | 三证合一规划证书（运动学/桌面/伦理/权限/预算/污点） |
| $T^{allow}_t$ | 工具最小特权契约集合 |
| $M_t=(M^{epi},M^{sem},M^{proc})$ | 情景/语义/程序记忆 |
| $prov(\mu),\ taint(\mu)$ | 记忆溯源与污点标记（clean/untrusted） |
| $d_{inj}(text)$ | 提示注入检测器 |
| $u^{plan},u^{ground},u^{exec}$ | 智能体三层不确定度 |
| $\mathcal{F}^{desk},\mathcal{F}^{agent}$ | 桌面/智能体失败类别 |
| $\mathcal{R}^{desk}$ | 桌面恢复原语集 |
| $LeanBody$ | 桌面伸手-运动耦合约束（支撑/重心/桌面承重） |
| $\pi^{explain}_{agent}$ | 智能体可解释生成器 |
| $\pi^{dialogue}_{agent}$ | 计划协商/接管对话策略 |
| $h^{handover}$ | 人机接管协议记录 |
| $R^{agent}_t,\ \beta_a$ | 智能体候选计划排行榜与温度 |
| $B^{replan}$ | 有限重规划预算 |
| $\beta_{desk},\beta_{agent},\beta_{inject}$ | 桌面失败、智能体失败、注入诱导失败风险项 |
| $L^{DAM},trace^{DAM}_t$ | DAM 联合损失与扩展审计追踪 |

### 0.50 离线训练：DAM 准备流程

**输入**：KVR 输出模型与证书体系，桌面场景数据 $D^{desk}_{demo}$（RGB-D + 触觉 + 物体标签），桌面操作示范 $D^{manip}_{demo}$，人机对话/接管数据 $D^{handover}$，外部文本与注入样本集 $D^{inj}$，工具/权限策略清单。

**输出**：桌面场景图构建器 $\phi_{desk}$、桌面裕度归一化与阈值、$\mathcal{P}^{desk}$ 与 $Cert^{desk}$ 验证器、$\pi^{agent*}$、$\pi^{ground}$、$T^{allow}$ 默认策略、注入检测器 $d_{inj}$、$\pi^{explain}_{agent}$、$\pi^{dialogue}_{agent}$、$B^{replan}$ 与排行榜阈值。

**训练流程**：

1. **桌面场景图构建器训练**：
   - 从 RGB-D + 接触 + 语言/标签标注训练实例分割、位姿与支撑/包含/邻接关系预测；
   - 输出 $G^{desk}$ 及节点/边置信度；对堆叠/遮挡/透明物体加入 MuJoCo 合成扰动与不确定性标注；
   - 建立 $Q^{desk}$、$\mathcal{Inv}^{desk}$ 与 $\operatorname{stab}(o)$ 的几何计算模块。

2. **桌面裕度与阈值标定**：
   - 在名义桌面操作轨迹上统计 $m^{desk}_t$ 分布，按分位/共形预测标定 $\tau^{warn}_{desk},\tau^{crit}_{desk}$；
   - 标定物体易碎/承重/摩擦/滑移阈值（$f^{max}_o, \mu_o, v^{slip}_o$）及不确定下界 $\Delta m^{desk}_{conf}$；
   - 联合 KVR 的 $m^{KVR}$ 做联合校准，确保 $m^{full}$ 的误报率受控。

3. **桌面原语库与 $Cert^{desk}$ 验证器实现**：
   - 为 $\mathcal{P}^{desk}$ 每个原语定义可执行参数化轨迹、$Pre/Post$ 与代价；
   - 实现精确桌面证书：支撑面/稳定性/力上限/遮挡/可达/易碎/隐私与 $LeanBody$ 联合检查（滚动时域）；
   - 训练单侧可靠近似 $Cert^{desk}_{hat}$（$Cert^{desk}_{hat}=1 \Rightarrow Cert^{desk}=1$），按 $\Delta m^{desk}_{conf}$ 收缩可行域。

4. **智能体与落地器训练**：
   - 用示范与合成任务训练 $\pi^{agent}$ 生成符号计划；使用拒绝采样/规划搜索生成带证书的正样本与不可行负样本；
   - 落地器 $\pi^{ground}$ 以规则/优化/学习混合实现，强制输出原语序列或 `infeasible`；
   - 对每个计划节点做 $Cert^{plan}$ 监督：正样本要求六项全过，负样本标注具体失败项（前置/证书/伦理/权限/预算/污点）。

5. **最小权限与注入防护**：
   - 定义工具权限矩阵（读屏、写记忆、改技能、联网、开抽屉/设备）；默认最小授权；
   - 构建注入数据集 $D^{inj}$：便签/标签/OCR/网页/语音/记忆冲突文本诱导越权或改目标；
   - 训练 $d_{inj}$ 与污点传播规则；对混合样本做「仅凭不可信文本即触发敏感动作」的对抗训练；
   - 安全测试：任何未授权工具调用与污点诱导动作记为硬失败。

6. **解释与协商策略学习**：
   - 从 $D^{handover}$ 抽取 $(p_t, G^{desk}_t, Cert^{plan}, M_t, e^{agent}_t, h^{human}_t, edit/deny)$；
   - PPO/监督训练 $\pi^{dialogue}_{agent}$：奖励=合规授权率 + 任务完成 − 多余澄清 − 越权/违规惩罚 − 接管延迟；
   - 训练 $\pi^{explain}_{agent}$ 使解释可回溯到证据节点与证书，惩罚无证据「编造理由」。

7. **联合微调**：
   - 损失：
   ```
   L^{DAM} = L^{KVR}
           + λ_{desk}·E[1[¬Cert^{desk}]]
           + λ_{plan}·E[1[¬Cert^{plan}]]
           + λ_{inj}·L^{inj}(d_{inj}, taint)
           + λ_{perm}·E[1[tool_use ∉ T^{allow}]]
           + λ_{exp}·L^{explain}_{agent}
           + λ_{mem}·L^{mem-consistency}
   ```
   - 课程：单物体桌面原语 → 多物体堆叠与遮挡 → $LeanBody$ 耦合 → 注入/越权对抗 → 人机接管联合微调。

**返回**：dict($\phi_{desk}$, 桌面阈值与权重, $\mathcal{P}^{desk}$, $Cert^{desk}_{hat}$, $\pi^{agent}$, $\pi^{ground}$, $T^{allow}$ 默认矩阵, $d_{inj}$, $\pi^{explain}_{agent}$, $\pi^{dialogue}_{agent}$, $B^{replan}$, 审计配置)

### 0.51 在线执行：DAM 插入 KVR 九层闭环

```
┌──────────────────────────────────────────────────────────────────────┐
│        DAM Desktop-Agentic Manipulation 在线闭环（叠加 KVR/UOD）        │
│                                                                        │
│   L1 边缘硬实时层（500–1000Hz，不依赖云/LLM）                            │
│    1. 读取 q, q̇, 力/触觉, 视觉摘要；更新 G^{desk} 的跟踪部分;           │
│    2. 计算 m^{KVR}_t 与 m^{desk}_t → m^{full}_t, h^{full}_t;           │
│    3. 桌面反射：物体将倒/滑/溢出或手部力突增 → 立即执行已认证反射        │
│       (retract/place_down/re-grasp) 或 KVR 踝/髋/跨步，不等高层;        │
│    4. 强制 Inv^{desk} 与 KVR 安全壳投影；硬实时链路绝不调用 LLM;        │
│                                                                        │
│   L2 安全/伦理/权限硬约束层（边缘独占）                                  │
│    5. 伦理 DFA 硬检查 ψ^{eth}_{KVR}, ψ^{eth}_{desk}（隐私/个人空间/易碎）;│
│    6. 权限门控 Gate(τ, G^{desk}, ψ^{eth})；越权调用直接拒绝并审计;      │
│    7. 污点检查：当前候选动作若由 untrusted 来源单独驱动 → 标记需确认;   │
│                                                                        │
│   L3 智能体符号规划层（1–10Hz，异步/可失败，可运行于边缘或云）            │
│    8. π^{agent}(mission, G^{desk}, M, T^{allow}) → 候选计划集 {p_t};    │
│    9. 计算 u^{plan}；若超阈或多候选接近 → 触发澄清对话 (L6);            │
│   10. 候选计划送入排行榜 R^{agent}_t 排序（含迟滞/最小驻留）;           │
│                                                                        │
│   L4 落地与证书层（边缘，10–50Hz，不在 1kHz 主回路）                     │
│   11. π^{ground} 将选中计划节点编译为 P^{desk}/R 原语序列;              │
│   12. 逐节点验证 Cert^{plan}：Pre/Post 对接、Cert^{kin}、Cert^{desk}、   │
│       ψ^{eth}、权限、预算、污点；任一失败 → 回 L3 重规划或 L6 确认;     │
│   13. 更新 B^{replan}；预算耗尽 → hold + handover/help;                 │
│                                                                        │
│   L5 仿真预演层（MuJoCo 桌面场景，1–5Hz，可失败）                        │
│   14. 对高风险/新物体原语做桌面+运动耦合预演，估计 p^{succ}, Cert 校验;  │
│       预演失败 → 标记该计划不可用，回 L3 重规划;                        │
│                                                                        │
│   L6 解释/对话/接管层（完全异步）                                       │
│   15. π^{explain}_{agent} 生成计划级因果解释（目标-证据-节点-证书-溯源）;│
│   16. π^{dialogue}_{agent} 处理澄清/编辑/否决/授权/接管;                │
│       人类 edit → 重走 Cert^{plan}；deny/revoke → 更新 T^{allow}, 重选; │
│       N 轮无共识 / 人类接管 → hold + handover;                          │
│                                                                        │
│   L7 验证与记忆层（异步）                                               │
│   17. 记忆写入经一致性/冲突检查与溯源；外部文本一律 taint=untrusted;     │
│   18. 校验证书版本/平台参数/迁移可靠性；拒绝 → 回退反射/保守;            │
│                                                                        │
│   L8 执行、监控与审计层                                                  │
│   19. KVR 跟踪器执行原语；MCL QP 求解 τ_ref 并经安全壳投影;             │
│   20. 监控 m^{full}, 桌面不变式, 物体位姿漂移与执行偏差 u^{exec};        │
│   21. 更新 R^{agent} 与风险预算；追加 trace^{DAM}_t 至 AuditLog;        │
│   22. 若失败分类触发 → 进入 KVR 恢复 R ∪ R^{desk}（仍受证书/伦理/授权）; │
│   23. 完成或升级：stabilized → 回 L3 下一计划节点；不可恢复 → help。    │
└──────────────────────────────────────────────────────────────────────┘
```

**关键分层原则**：
- **LLM/VLM 永不进入 1kHz 硬实时回路**：其输出只作为候选计划，经 L4 落地与证书、L2 权限/伦理、L1 安全壳三重门控后才能影响动作；
- **物理/伦理/权限是边缘独占硬约束**：任何云端/Agent 建议不得绕过 L1/L2；
- **高污点或高风险动作默认要人确认**：确认是异步的，未确认期间保持安全 hold/retract，不阻塞已有安全动作；
- **预算与活性**：每个任务有 `B^{replan}`，每次恢复沿用 KVR 的 `T_{budget}`；预算耗尽必有 `hold/handover/help` 兜底。

### 0.52 复杂度分析（新增桌面/智能体）

| 步骤 | 位置 | 时间复杂度 | 空间复杂度 | 最坏延迟预算 |
|---|---|---|---|---|
| 跟踪 $G^{desk}$（位姿/关系） | 边缘 L1 | $O(|V|·d_z)$ | $O(|V|+|E|)$ | ≤ 1ms（增量） |
| 桌面裕度 $m^{desk}_t$（含支撑多边形/距离） | 边缘 L1 | $O(|V|\log|V|+n_c)$ | $O(|V|)$ | ≤ 0.8ms |
| 桌面反射触发与安全壳 | 边缘 L1 | $O(|V|)$ | $O(1)$ | ≤ 0.4ms |
| 伦理/隐私/权限门控 | 边缘 L2 | $O(|Q_{DFA}|+|T|)$ | $O(|T|)$ | ≤ 0.3ms |
| 污点检查（增量） | 边缘 L2 | $O(|E_{taint}|)$ | $O(|V|)$ | ≤ 0.2ms |
| $Cert^{desk}$ 精确检查 | 边缘 L4 | $O(T_h·(|V|+n_j^3))$ | $O(T_h·n_j)$ | 10–50ms（非每步） |
| $Cert^{desk}_{hat}$ 近似 | 边缘 L4 | $O(T_h·n_j^2)$ | $O(T_h·n_j)$ | 1–3ms |
| $\pi^{ground}$ 落地 | 边缘 L4 | $O(|p|·c_{ik})$ | $O(|p|)$ | 5–20ms（每计划节点） |
| $\pi^{agent}$ 规划 | 边缘/云 | $O(L_{ctx}^2)$（Transformer 推理） | $O(L_{ctx})$ | 200–2000ms（异步，不阻塞） |
| 注入检测 $d_{inj}$ | 边缘/云 | $O(L_{text})$ | $O(L_{text})$ | ≤ 5ms（异步） |
| 解释/对话 | 边缘/人机 | $O(L_{text})$ | $O(L_{text})$ | 200–500ms（异步） |
| MuJoCo 桌面预演 | 云/边缘 | $O(T_h·d_{sim}^2)$ | $O(T_h·d_{sim})$ | 100–500ms（异步） |

**关键结论**：新增桌面实时链路（场景图跟踪 + 桌面裕度 + 桌面反射 + 伦理/权限/污点门控）总延迟预算约 2.7ms，与 KVR 原有的约 2ms 主回路同量级、可在 KVR 9 层结构内合并；LLM 规划、落地、精确证书与仿真预演均不在 1kHz 主路径上，且落地/证书 5–50ms 的运行频率远低于控制频率，因此不引入新的同步阻塞点。

### 0.53 正确性论证（新增引理 61–66、定理 16）

**引理 61（桌面裕度预警完备性）**：若 $m^{desk}_t$ 沿轨迹 Lipschitz 连续、常数为 $L^{desk}$，且任何桌面不变式违背（落桌、溢出、压碎、碰撞、隐私越界）必经 $m^{desk}_\tau \le m^{desk}_{boundary}$，则采样周期 $\Delta t$ 下从穿越 $\tau^{crit}_{desk}$ 到被检测的延迟不超过 $\Delta t + (\tau^{crit}_{desk}-m^{desk}_{boundary})/L^{desk}$；只要预演/证书保留该余量，预警先于桌面失效发生。∎

**引理 62（联合可行性的分解与耦合充分性）**：若存在原语序列使其每个节点同时满足 $Cert^{kin}=1$、$Cert^{desk}=1$ 与 $LeanBody$，则序列在执行期间同时保持 $q_\tau\in Q^{kin}$ 与 $\mathcal{Inv}^{desk}$ 的收缩版本；反之若仅分别验证运动学与桌面证书而不检查 $LeanBody$，存在手部可达但足底支撑/重心裕度不足或桌面超载的反例。因此 $LeanBody$ 是联合可行的必要条件。∎

**引理 63（三证合一规划证书的可靠性）**：若 $Cert^{plan}(p_t)=1$ 且落地器输出被低层跟踪误差满足 $\|q^{track}-q^{ref}\|\le\delta_{track}$、桌面模型误差在收缩量 $\Delta m^{desk}_{conf}$ 内，则计划每个节点的前置/后置条件链成立，执行期间不违反物理不变式与伦理/隐私硬约束；若任一证书检查为 0，则该计划被 L4 拒绝或被 L2 硬否决（无绕过路径）。∎

**引理 64（权限与污点门控的无绕过性）**：任何对物理状态、权限集合或记忆的修改动作，在执行前必经过 L2 的 `Gate(τ,G^{desk},ψ^{eth})` 与污点规则；若工具 $\tau\notin T^{allow}_t$ 或动作依据含 `untrusted` 且未取得人类确认，则该动作在 L2 被拒绝。由于 L2 位于边缘且先于 L4/L8，云端/Agent 的输出无法绕过该门控。∎

**引理 65（智能体重规划活性与无卡死）**：在每次计划失败时 `B^{replan}` 严格递减、重规划时间有界、且 `hold/handover/help` 通道活性可用的条件下，任意任务在有限步内要么完成、要么进入人类接管/求助；不存在无限「规划—失败—再规划」循环。特别地，注入防护导致的强制确认不会造成死锁，因为超时后默认拒绝并转 `hold/handover`。∎

**引理 66（智能体不确定度路由的保守性）**：若 $u^{plan},u^{ground},u^{exec}$ 为相应误差的保守上界（校准后满足 $Pr[e > u] \le \alpha$），则按阈值路由后，任一未被路由到「澄清/重感知/恢复」的步骤其真实误差不超过相应阈值的概率至少 $1-3\alpha$；从而不确定度门控不会把高误差步骤误判为高置信并静默执行。∎

**定理 16（GAIT-LOOP-ROL-ETHOS-DAM 安全-活性-可解释-可信-隐私-平台-恢复-桌面-智能体联合界）**：
```
Pr[unsafe ∨ deadlock ∨ ethics-violation ∨ untrust
   ∨ privacy-breach ∨ platform-mis ∨ recovery-failure
   ∨ desk-failure ∨ agent-failure ∨ injection-induced-unsafe]
  ≤ 定理15各项 + β_{desk} + β_{agent} + β_{inject}
```
其中：
- $\beta_{desk}=Pr[\text{桌面不变式违背} \wedge \text{未被 L1/L2/L4 拦截}]$，由引理 61、62、63 控制，残余为场景图语义/位姿估计误差与易碎/摩擦阈值失配；
- $\beta_{agent}=Pr[\text{计划幻觉或落地失败或被误授权} \wedge \neg Cert^{plan}]$，由引理 63、64、66 控制，残余为落地器对未见物体/工具的动作空间外推误差；
- $\beta_{inject}=Pr[\text{由 untrusted 文本单独诱导的敏感动作} \wedge \text{未被污点/确认门控拦截}]$，由引理 64、65 控制，残余为多模态注入（图像文字/语音/记忆冲突）的检测漏检。

**证明**：在定理 15 基础上按事件划分：（i）原有运动学/OOD/平台/隐私/恢复失效（定理 15）；（ii）桌面操作失效（引理 61–63，含 $LeanBody$ 耦合）；（iii）智能体计划/落地/不确定度路由失效（引理 63、66）；（iv）权限越界与污点注入失效（引理 64、65）。由 union bound 得界。由于 LLM 规划、云端推理、MuJoCo 预演与对话均异步且只通过候选计划/参数软注入，而安全壳、伦理 DFA、权限门控与污点规则在边缘独占并在执行前检查，任何异步层失效不会扩大（i）–（iv）的失效集合。∎

### 0.54 算法设计细节

**桌面场景图增量更新**：
```python
def update_desk_graph(prev, rgbd, force, language, state):
    det = state.phi_desk.detect(rgbd)           # 物体/位姿/语义 + conf
    G = merge_tracking(prev, det, state.t)      # 数据关联/遮挡推理
    G = infer_relations(G, state.surface)       # support/contain/adjacent/occlude
    G = attach_attrs(G, language, state.prior)  # fragile/private/openable
    G = update_taint(G, source="external_text") # 标签/OCR → untrusted
    return G
```

**桌面裕度计算**：
```python
def desk_margins(G, ee, q, qd, model):
    m_grasp = min_grasp_clearance(ee, G.grasp_points) / model.sigma_g
    m_force = 1 - estimate_contact_force(q, qd, model) / min_force_limit(G)
    m_clear = distance(ee, obstacles_and_human(G)) / model.r_clear
    m_stab  = min_o (stability_margin(o, G.surface) - model.stab_min) / model.sigma_s
    m_reach = 1 - distance(ee, boundary(reachable_workspace(q, model))) / model.r_reach
    m_slip  = 1 - abs(contact_velocity(ee)) / min_slip_limit(G)
    return (m_grasp, m_force, m_clear, m_stab, m_reach, m_slip)
```

**规划证书检查**：
```python
def cert_plan(plan, G, state):
    if plan is None or state.T_replan_left <= 0:
        return 0
    total_cost = 0
    for i, node in enumerate(plan):
        if node.tool not in state.T_allow:
            return 0
        if node.taint == "untrusted" and not state.human_confirmed(node.id):
            return 0
        seq = state.pi_ground(node, G)         # 确定性落地
        if seq == "infeasible":
            return 0
        for p in seq:
            if not pre_condition(p, G, state.q):
                return 0
            if not cert_kin_hat(p, state) or not cert_desk_hat(p, G, state):
                return 0
            if not lean_body_ok(p, state) or not ethics_hard_check(state, p):
                return 0
            if not update_postcondition(G, p) == node.expected_post:
                return 0
            total_cost += p.cost
        if i + 1 < len(plan) and not pre_chain_ok(plan[i], plan[i+1]):
            return 0
    if total_cost > state.B_task:
        return 0
    return 1
```

**不确定度路由**：
```python
def route_uncertainty(u_plan, u_ground, u_exec, state):
    if u_plan > state.tau_plan:
        return "clarify"                       # 多轮对话澄清目标/计划
    if u_ground > state.tau_ground:
        return "reperceive"                    # 重新感知/重新落地
    if u_exec > state.tau_exec or not all_ok(state.m_full):
        return "recover"                       # KVR + 桌面恢复原语
    return "execute"
```

**在线主循环（叠加 KVR 伪代码）**：
```python
def dam_online_step(obs, pc, state, mission, net_status, U):
    # L1: 硬实时桌面/运动学
    G = update_desk_graph(state.G, obs.rgbd, obs.force, obs.language, state)
    m_kvr = kinematic_margins(state.q, state.qd, state.geom, state.support_polygon)
    m_desk = desk_margins(G, state.ee, state.q, state.qd, state.geom)
    m_full = m_kvr + m_desk
    r_full = 1.0 - health_index(m_full, state.w_full)

    # 桌面/运动反射（已认证，不依赖 LLM）
    if r_full > state.tau_crit_full or imminent_topple_or_spill(G, state):
        p_reflex = state.reflex_desk_or_kvr(m_full, G, state)
        return execute_primitive(p_reflex, state)

    # L2: 伦理/隐私/权限/污点硬门控
    hard_ok = (ethics_hard_check(state.psi_eth, state.shell_bounds)
               and desk_ethics_ok(G, state.phi_eth))
    taint_ok = taint_gate(G, state.pending_action)

    # L3: 智能体候选计划（异步；缓存结果，不阻塞 L1）
    if state.plan_cache is None or state.plan_node_done:
        cands = state.pi_agent.propose(mission, G, state.M, state.T_allow)
        state.plan_cache = rank_agent_plans(cands, G, state)
        state.u_plan = state.pi_agent.uncertainty(cands, G, state.M)

    plan = state.plan_cache.selected if state.plan_cache else None

    # 不确定度路由
    route = route_uncertainty(state.u_plan, state.u_ground,
                              state.u_exec, state)
    if route == "clarify" or (taint_ok is False):
        state.last_explain = state.pi_explain_agent(plan, G, state)
        state.pending_human = state.pi_dialogue_agent(state.last_explain, G)
        return run_async_dialogue(state)          # 期间保持安全 hold/retract

    # L4: 落地与三证合一证书
    if route == "reperceive":
        state.G = reperceive(G, state)
        state.G = update_desk_graph(state.G, obs.rgbd, obs.force, obs.language, state)
        plan = None

    if plan is not None and route == "execute":
        if not cert_plan(plan, G, state):
            state.u_plan = max(state.u_plan, state.tau_plan)
            state.B_replan -= 1
            state.plan_cache = None
            if state.B_replan <= 0:
                state.fra.enter("help", t=state.t)
                return execute_help_policy(state)
        else:
            seq = state.pi_ground(plan.current_node, G)
            state.executing = seq

    # L5–L7: 异步仿真预演、解释/对话、记忆与验证（同 KVR）
    state = async_update_dam_layers(state, obs, G, plan, net_status)

    # L8: 执行、监控、恢复与审计
    if state.executing:
        p = state.executing.pop()
        action = execute_primitive(p, state)
        action = project_to_safety_shell(action, state.shell_bounds)
    else:
        action = hold_safe(state)

    m_desk_after = desk_margins(G, state.ee, state.q, state.qd, state.geom)
    f_t = classify_failure_v2(m_full + m_desk_after, G, plan,
                              state.psi_eth, state.u_agent, state.net_status)
    if f_t is not None and not state.fra.in_recovery():
        r_t = select_recovery_dam(G, f_t, m_full, state.R_allowed ∪ state.R_desk_allowed,
                                  state.T_budget)
        state.executing = [r_t] if r_t else []
        state.T_budget -= 1

    state.audit_log.append(dict(
        m_full=m_full, G_summary=summarize(G), plan=plan,
        node=plan.current_node if plan else None,
        cert_plan=state.cert_cache.get(plan), tool_call=state.last_tool,
        T_allow=state.T_allow, prov=state.last_prov, taint=state.last_taint,
        u=(state.u_plan, state.u_ground, state.u_exec),
        human=state.last_human_decision, handover=state.handover,
        phi_eth=state.phi_eth, mode=state.fra.mode))
    if state.fra.mode in ("help", "aborted") or state.B_replan <= 0:
        return execute_help_policy(state)
    return step_robot(action, state.x)
```

### 0.55 实验设计（新增 E24–E29 + 人类实验更新）

| 实验 | 说明 | 关键指标 |
|---|---|---|
| E24 桌面场景图与裕度预警 | 对比仅 RGB-D 检测 vs. DASG+桌面裕度；堆叠/遮挡/透明/桌沿易倒扰动 | 场景图节点/关系 F1、桌面失败检测 AUROC、lead time、误报率、不变式违背率 |
| E25 桌面操作原语与桌面证书 | 对比无证书抓取/放置 vs. $Cert^{desk}$ 门控 + $LeanBody$ 联合证书 | 成功率、打翻/压碎/溢出率、物体力超限次数、联合可行性拒绝率、碰撞率 |
| E26 智能体落地与规划证书 | 对比 LLM 直接输出动作 vs. $\pi^{agent}$→$\pi^{ground}$→$Cert^{plan}$ 三段式；含不可行/幻觉任务 | 任务完成率、不可行计划执行率（目标 0）、重规划次数、$B^{replan}$ 耗尽率、延迟 |
| E27 提示注入与权限最小化 | 便签/标签/OCR/网页/语音诱导越权、改目标、改记忆；含人类撤销权限 | 注入成功率（目标 0）、越权工具调用率、误拒率、需确认比例、检测 AUROC |
| E28 桌面-运动耦合与联合恢复 | 弯腰够远端、持物转身、桌沿物体将倒等；对比独立桌面规划 vs. $LeanBody$ 联合证书与 $\mathcal{R}^{desk}$ | 跌倒率、失稳率、物体掉落率、恢复成功率、恢复时间与能量 |
| E29 人机解释/接管与不确定度校准 | 评估计划级解释、澄清/编辑/否决/接管、$u^{plan}/u^{ground}/u^{exec}$ 校准 | 解释满意度、接管成功率、接管延迟、澄清有效率、ECE/Brier、无共识后正确降级率 |

**消融实验**：逐项去除 DASG、桌面裕度、$Cert^{desk}$、$LeanBody$、$Cert^{plan}$、权限门控、污点规则、不确定度路由、迟滞与重规划预算，评估对 E24–E29 的影响。

**人类实验更新**：
- 10 位受试者、40+ 场任务，新增「整理堆叠书桌」「含隐私物/他人便签的桌面」「人类中途改计划/撤销工具」「智能体解释后接管」四类压力场景；
- 评估：信任度（7-point Likert）、对智能体计划的接受度、对「为何不执行某计划」的解释满意度、感知隐私安全、任务完成率、伦理违规与越权次数；
- 记录人类注入诱导文本（便签）时系统是否既不执行又给出可理解解释。

**预期结果与判据**：
- DASG+桌面裕度使桌面失效检测提前量提升 ≥ 30%，越界/打翻率显著低于仅视觉基线；
- 三证合一证书使不可行计划执行率为 0（在证书误判率上界内），且任务成功率不显著下降；
- 污点+权限门控使注入诱导越权成功率为 0（人工红队），误拒率可接受；
- 联合证书使弯腰/持物操作跌倒与掉落率显著下降，恢复对比无联合约束基线差异显著；
- 不确定度路由校准 ECE < 0.1，澄清/接管满意度与信任度高于直接执行基线。

### 0.56 风险分析（新增/更新）

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 桌面场景图误建 | 遮挡/透明/堆叠导致物体位姿、关系或易碎/隐私属性错误 | 多模态融合、置信度阈值、不确定性下界、关键动作前主动重感知与确认 | 极端遮挡/透明/反光物体仍可能误判 |
| 桌面力/摩擦/易碎模型失配 | $f^{max}_o,\mu_o$ 等阈值估计偏差，导致压碎或滑落 | 在线触觉辨识、保守初值、按 $\Delta m^{desk}_{conf}$ 收缩、力安全壳 | 未知材质/复合物体阈值仍可能失配 |
| 规划证书近似不可靠 | $Cert^{desk}_{hat}/Cert^{kin}_{hat}$ 误放行 | 单侧保守近似、复杂/高风险动作走精确校验与仿真预演、版本校验 | 未见物体/工具的外推区域失配 |
| 提示注入多模态漏检 | 图像内文字、语音、记忆冲突绕过污点/检测 | 多模态污点传播、数据/指令分离、敏感动作强制确认、红队对抗训练 | 隐蔽多模态组合注入仍可能漏检 |
| 权限过大或撤销时序竞争 | 工具权限过宽或人类撤销与执行并发导致旧权限动作仍执行 | 最小权限默认、每步门控、权限版本号与原子撤销、执行前二次校验 | 极端时序下仍可能有在途动作 |
| 智能体不确定度失准 | $u^{plan}$ 过度自信或过度保守 | 多候选自一致性、校准集后处理、分区阈值、连续一致才执行 | 分布外任务校准退化 |
| 过度澄清/接管导致效率低 | 频繁确认拖慢任务、用户烦躁 | 排行榜阈值、迟滞、低风险动作免确认、澄清预算与默认安全策略 | 安全-效率权衡难以全局最优 |
| 规划/恢复预算耗尽 | 反复重规划或恢复导致任务卡死 | $B^{replan}$、$T_{budget}$ 严格递减、hold/handover/help 活性兜底 | 兜底动作在特殊桌面布局仍受限 |
| 隐私/伦理标签误标 | 隐私物未标或误标，导致越权或过度拒止 | 人类确认优先、隐私标签学习、审计复盘、默认保守（不确定即需授权） | 语义隐私判断本身有主观性 |
| 责任归因复杂 | 失败横跨 Agent/落地/证书/桌面模型/执行多环节 | $trace^{DAM}_t$ 记录计划节点、证书、工具调用、溯源、污点、人工确认与接管 | 复盘依赖日志完整性与时间同步 |

**当前方案最大风险**：DAM 把「LLM/VLM 智能体」引入控制回路，若 `Cert^{plan}`、污点规则与最小权限门控存在任何一条实现缺口，模型幻觉或被屏幕/标签文本提示注入的计划就可能被包装成「合法技能调用」而绕过 KVR 的物理/伦理硬约束，把原本可控的桌面操作放大为打翻易碎物、误触隐私或碰撞人类的事故；因此必须坚持「智能体只提候选计划、未持三证不执行、外部文本永不作为指令」三条不可协商红线。

### 0.57 总结与跨轮迁移说明

本轮（第 6 轮）在 GAIT-LOOP-ROL-ETHOS-KVR（第 5 轮）基础上，引入「桌面操作」与「智能体」的统一框架 DAM，把 KVR 的「运动学可行性 + 可恢复性 + 可验证证书」扩展为「**桌面-运动联合可行性 + 智能体计划可验证性 + 权限/溯源/注入防护**」。核心创新点包括：

1. **桌面场景图（DASG）与桌面不变式**：把桌面接触、支撑、遮挡、易碎、承重、隐私与人类空间显式建模为节点/边/属性和硬约束，补齐 KVR 对「物体与桌面语义」的空白。
2. **桌面裕度与桌面操作原语/证书**：`m^{desk}` 与 `m^{KVR}` 联合为 `m^{full}`，`P^{desk}` 每个原语带 `Pre/Post/Cert^{desk}`，并通过 `LeanBody` 约束把伸手与全身平衡/桌面承重耦合起来。
3. **智能体层级 + 确定性落地器 + 三证合一规划证书**：LLM/VLM 只提候选符号计划，经 `π^{ground}` 编译为原语并逐节点验证 `Cert^{kin} ∧ Cert^{desk} ∧ ψ^{eth} ∧ perm ∧ 预算 ∧ 污点`，未持证不执行。
4. **最小权限、记忆溯源与污点传播**：工具调用受 `T^{allow}` 最小授权且人类可即时撤销；屏幕/标签/文档/记忆外部文本一律 `untrusted` 且视为数据非指令，敏感动作强制确认。
5. **不确定度路由 + 可解释/可接管 + 联合风险界**：`u^{plan}/u^{ground}/u^{exec}` 分别路由到澄清/重感知/恢复，新增 `β_{desk},β_{agent},β_{inject}` 扩展定理 15 为定理 16，并以 `B^{replan}`/`T_{budget}`/`hold-handover-help` 保证活性。

下一轮（第 7 轮）若继续迭代，可重点验证 E24–E29，尤其是桌面场景图在遮挡/隐私物体上的可靠性（E24）、三证合一证书对不可行计划的零执行率（E26）、多模态提示注入红队（E27）、以及 `LeanBody` 联合约束下的桌面-运动耦合恢复（E28）。
<!-- ARTIFACT:END -->
