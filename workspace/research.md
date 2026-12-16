# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
# 想法区 · U20（灵感词：持续学习 / LoRA / 跨物体泛化）

> 灵感驱动研究循环 · 第 1 轮（2026-12-14）
>
> **直觉驱动**：想象一位老裁缝：他不为每件新衣服重学手艺，而是掌握一套基本手法；遇到新布料，只在手法上做小幅调整——调整量天然很小（低秩的），且他记得每种布料的脾气（可检索、会过期的记忆库）。机器人操纵系统恰恰相反：每来一个新物体，要么小时级全量微调，要么硬套旧策略而失败。我们的痛点是：**新物体适应慢、旧技能灾难性遗忘、跨物体泛化无结构性先验**。
>
> **核心洞察**：物体千变万化，但「会抓马克杯 A」到「会抓马克杯 B」的参数变化是低维的——技能增量天然低秩。LoRA 的低秩结构正是「技能增量」的载体：把每个物体上学到的调整存成低秩增量 $\delta_k$，用属性检索并凸组合它们，就能用「组合旧技能」代替「重新学习」。持续学习因此不再是「一个大脑不断改写自己」，而是「一座技能库不断生长、合并、淘汰」。

---

**问题归纳**：
1. **适应慢**：新物体首试成功率低；逐物体全量微调成本小时级
2. **遗忘重**：顺序微调导致灾难性遗忘，旧物体技能静默退化
3. **泛化散**：跨物体泛化靠数据增强硬堆，无「技能可组合」的结构先验
4. **库会乱**：技能库无限增长后检索失准、冗余增量互相干扰——U19「记忆误导」风险的参数化版本

**解法构想**：
- **LoRA 元素**：冻结底座 → 低秩技能增量 → 凸组合 → 秩预算按需分配
- **持续学习元素**：Fisher 门控增训 → 回放缓冲抗遗忘 → 周期性 SVD 合并蒸馏 → 技能库生命周期管理
- **跨物体泛化元素**：属性嵌入 → 凸包检索 → 泛化界 → OOD 门控安全回退
- **对 U19 的继承**：时效记忆机制整体升级为「技能库管理」——记忆条目的内容从「轨迹 + 几何约束」升级为「参数增量 + 回放示范」，衰减规则 $\omega_k$ 原样保留；U19 净证书半径中的「记忆误差项」升级为「组合误差项」

---

**形式化定义**：

定义 1（低秩技能增量）：底座策略 $\pi_0(\cdot;\theta_0)$ 全程冻结。技能 $k$ 表为一组低秩增量 $\delta_k = \{(B_k^{(l)} A_k^{(l)})\}_l$，其中 $B_k^{(l)} \in \mathbb{R}^{d_l \times r}$，$A_k^{(l)} \in \mathbb{R}^{r \times k_l}$，秩 $r \ll \min(d_l, k_l)$，执行时 $W_l \leftarrow W_l + B_k^{(l)} A_k^{(l)}$。

定义 2（技能条目，U19 定义 3 的升级）：$m_k = (\phi_k, \delta_k, \mathcal{E}_k, \omega_k, \gamma_k)$：$\phi_k$ 为物体属性嵌入（形状/材质/质量/摩擦），$\delta_k$ 为技能增量（原轨迹槽位），$\mathcal{E}_k$ 为回放示范集，$\omega_k$ 为信任分（沿用 U19 衰减 $\omega_k(t)=\omega_k^0 e^{-\lambda(t-t_k)}$ 与成败增减规则），$\gamma_k$ 为时效因子。

定义 3（凸组合策略）：对查询属性 $\phi^*$，检索 top-K 技能并组合
$$\delta^* = \sum_{j=1}^K \alpha_j \delta_j,\quad \alpha = \mathrm{softmax}(\langle \phi^*, \phi_j \rangle / \tau_{ret}),\quad \text{s.t. } \|\delta^*\|_F \le \rho_{max}$$
其中 $\rho_{max}$ 为组合风险预算（U19 $r_{net}$ 思想的参数空间对应物）。

定义 4（持续学习目标）：面对新物体 $o_T$，仅在增量空间求解
$$\min_{\delta_{new}}\; L_{new}(\delta_{new}) + \lambda_{rep}\, \mathbb{E}_{o \sim \mathcal{E}_{old}} \big\| \pi(\cdot;o;\mathrm{compose}(\delta_{new})) - \pi(\cdot;o;\text{snapshot}) \big\|^2 + \lambda_{reg}\|\delta_{new}\|_F^2$$
底座与已入库技能冻结；回放集 $\mathcal{E}_{old}$ 为各技能示范的分层采样。

定义 5（泛化界，命题式陈述）：设 $\pi$ 对组合权重扰动 $\Delta\alpha$ 的 Lipschitz 常数为 $L_\pi$，$\phi^*$ 落在已见属性 $\{\phi_j\}$ 的凸包内，且每个 $\delta_j$ 相对其邻域「理想增量」$\delta_j^*$ 的适配误差 $\le \epsilon_{fit}$，则组合策略相对最优适配策略的次优性
$$\mathrm{subopt} \;\le\; L_\pi \cdot \mathrm{diam}\big(\mathrm{conv}\{\phi_j\}\big) \cdot \max_j \epsilon_{fit} + O(\epsilon_{fit})$$
它把「库覆盖度（凸包直径）」与「单技能质量（$\epsilon_{fit}$）」统一成一个可优化的泛化权衡。

**算法框架**：
1. 遇新物体 $o^*$ → 属性嵌入 $\phi^*$
2. 技能库检索 top-K → 组合权重 $\alpha$ → 候选 $\delta^*$
3. OOD 门控：凸包距离 $d_{hull}(\phi^*) > \tau_{ood}$ 或 $\|\delta^*\|_F > \rho_{max}$ → 回退底座 + 保守抓取
4. 组合执行首试；成功 → 信任分 $\omega^+$，入库（新条目或并入最近技能）
5. 失败 → 收集少量交互，对失败梯度做 top-r SVD 确定新增量的秩方向，求解定义 4
6. 入库：新技能 $m_{new}$；周期性合并：冗余增量 randomized-SVD 蒸馏，库规模 $O(\log)$ 增长
7. 闭环：检索函数 $g$ 与技能库共同演化，回放集滚动更新

---

**风险**：检索权重失准导致「错误技能组合」在新物体上产生自信但错误的动作——比单技能失败更隐蔽，且组合 OOD 难以在执行前检出。

### U21（灵感词：机器人基础模型 / 微调 / 全身控制）

**直觉驱动**：想象一个通用的机器人基础模型，如同一个精通基础手艺的资深工匠。它不针对特定物体重新学习所有手艺，而是掌握通用的全身控制范式。当面对新物体时，我们只需添加低秩全身控制适配器——这些适配器修改基础模型的特定层，输出全身力/阻抗谱，而非仅执行末端执行器控制。适配器之间可组合，实现「组合全身技能」而非「从头学习」。

**核心洞察**：机器人基础模型提供了广义的感知-动作映射先验。全身控制适配器（FCA）作为低秩增量，在基础模型特定层上微调，输出全身动力学谱。适配器的凸组合即为「组合全身技能」，其秩预算与U20的LoRA增量类似，但控制作用空间从末端执行器延伸至全身关节。

**问题归纳**：
1. **适应慢**：在基础模型上全量微调成本高，且破坏通用能力
2. **遗忘重**：顺序微调破坏基础模型的通用先验
3. **泛化散**：跨物体泛化无全身控制适配器的结构先验
4. **适配器会乱**：全身控制适配器无限增长导致冲突、灾难性干扰

**解法构想**：
- **基础模型元素**：π₀(·;θ₀)冻结或轻度微调，提供感知-动作先验
- **全身控制适配器元素**：低秩矩阵δ_k，在基础模型全身控制层上微调，输出阻抗/力谱
- **凸组合**：同U20的凸组合，但组合后的δ*输出全身控制信号
- **持续学习**：Fisher门控适配器增训 + 回放抗遗忘 + 周期性SVD合并
- **跨物体泛化**：属性嵌入 → 凸包检索 → 全身控制泛化界

**形式化定义**（扩充U20的定义）：

定义 1（机器人基础模型）：π₀(·;θ₀)为冻结的基础策略，输出中间表示而非直接控制信号。

定义 1’（全身控制适配器）：技能k的全身控制增量δ_k = {(B_k^{(l)} A_k^{(l)})}_l，其中B_k^{(l)}∈ℝ^{d_l×r}, A_k^{(l)}∈ℝ^{r×k_l}，秩r≪min(d_l,k_l）。执行时，基础模型的全身控制层W_l←W_l+B_k^{(l)}A_k^{(l)}。δ_k输出全身阻抗谱Z而非单一末端执行器目标。

定义 2（带适配器的技能条目）：m_k = (φ_k, δ_k, ℰ_k, ω_k, γ_k) —— 在U20定义2的基础上，δ_k现在是全身控制增量而非仅轨迹增量。

定义 3（适配器凸组合）：对查询属性φ*，检索top-K适配器并组合
$$\delta^* = \sum_{j=1}^K \alpha_j \delta_j,\quad \alpha = \mathrm{softmax}(\langle \phi^*, \phi_j \rangle / \tau_{ret}),\quad \text{s.t. } \|\delta^*\|_F \le \rho_{max}$$
其中ρ_max为组合风险预算。

定义 4（全身控制下的持续学习目标）：面对新物体o_T，仅在增量空间求解
$$\min_{\delta_{new}}\; L_{new}(\delta_{new}) + \lambda_{rep}\, \mathbb{E}_{o \sim \mathcal{E}_{old}} \big\| \pi(\cdot;o;\mathrm{compose}(\delta_{new})) - \pi(\cdot;o;\text{snapshot}) \big\|^2 + \lambda_{reg}\|\delta_{new}\|_F^2$$
底座与已入库适配器冻结；回放集ℰ_old为各适配器示范的分层采样。

定义 5（全身控制泛化界，命题式陈述）：设π对组合权重扰动Δα的Lipschitz常数为L_π，φ*落在已见属性{φ_j}的凸包内，且每个δ_j相对其邻域「理想增量」δ_j*的适配误差≤ε_fit，则组合策略相对最优适配策略的次优性
$$\mathrm{subopt} \;\le\; L_\pi \cdot \mathrm{diam}\big(\mathrm{conv}\{\phi_j\}\big) \cdot \max_j \epsilon_{fit} + O(\epsilon_{fit})$$
它把「库覆盖度（凸包直径）」与「单适配器质量（ε_fit）」统一成一个可优化的泛化权衡。

**算法框架**：
1. 遇新物体o* → 属性嵌入φ* → 基础模型前向传播获取中间表示
2. 技能库检索top-K → 组合权重α → 候选δ*
3. OOD门控：凸包距离d_hull(φ*)>τ_ood或||δ*||_F>ρ_max→回退基础模型+保守全身控制
4. 组合执行首试；成功→信任分ω+，入库（新条目或并入最近适配器）
5. 失败→收集少量交互，对失败全身梯度做top-r SVD确定新增量的秩方向，求解定义4
6. 入库：新全身控制适配器m_new；周期性合并：冗余适配器randomized-SVD蒸馏，库规模O(log)增长
7. 闭环：检索函数g与技能库共同演化，回放集滚动更新

**风险**：
1. 检索权重失准导致「错误全身控制组合」在新物体上产生自信但错误的动作——可能导致不稳定的全身姿态，比单技能失败更隐蔽，且组合OOD难以在执行前检出
2. 基础模型适配器干扰——低秩适配器可能破坏基础模型的通用先验，导致灾难性遗忘
3. 全身控制OOD难以在执行前检出——组合后的全身阻抗谱可能产生不可预测的动力学行为；比单技能失败更隐蔽

<!-- IDEA:START -->
# 想法区 · U40 NeedsMatrix × ProtoChain × IntentFace（灵感词：用户需求分析 / 快速原型 / 面部表情识别）

> 灵感驱动研究循环 · 新循环第 4 轮（2026-12-16）· 承接 U39 AnomalyTwin × FleetSafe（本轮身份：参赛策略研究员；任务提示标「第 1 轮」，按状态文件顺延编号为 U40 / 第 4 轮）

## 一、本轮先核事实：榜单页上线但仍空、步骤分清单与干扰剧本首次可见、curl 通道被 JS 挑战全接管

**F31（新）· 排行榜页面「有 UI 无数据」。** leaderboard.html 已呈现完整「Ranking · Live」框架：按用户/团队、模型、任务筛选；表列为 排名/模型-用户/平均成功率/步骤分/详情；页面文案明写「按平均成功率与步骤分综合排序」；但表体仍是「即将发布 Coming Soon」（2026-12-16，webfetch 通道）。⇒ ①「平均成功率 × 步骤分」的综合口径被官方文案亲手确认；②任务提示所给「榜首成功率 <30%」连续三轮不可核实——头部瓶颈分析只能继续演绎，我们的方案不押注这个数字。

**F32（新）· 运行记录页承诺「完整评测视频」。** runs.html 同框架，文案承诺「点击详情查看完整评测视频」，同样 Coming Soon（2026-12-16）。⇒ 一旦上线，这是观察基准真实失败分布的第一窗口；合规自限：只用于基准难度统计与瓶颈分析，不模仿特定方案、不做蒸馏。

**F33（新·本轮最重要）· task JSON 把步骤分清单与人为干扰剧本直接交了出来。** `tasks_v2/plug_charger/info.json`（2026-12-16，webfetch）：T10 难度=困难；`score_steps` = [抓住插排 30 分 / 抓住插头 30 分 / 把插头插到插排中 40 分]（challenges 页同口径「得分点（满分 100）Scoring Steps (100 pts)」）；泛化字段带编号剧本：`unseen_object_3`="缺少其他颜色的插排"、**`human_1_note`="抓插头前进行移动"**、**`human_4_note`="将插头拔起"**。⇒ ①**步骤分是里程碑清单，部分进度直接兑现**：T10 只要把两样东西抓住就值 60 分，最难的一步只占 40；②**人为干扰轴是编号剧本库**：抓取前位移（可预测）与**成功后破坏——把插头拔起**（难预测但可瞬时检测+可重做）；「成功之后被人拔了重插」在 169 h 演示（全为不被打断的成功，F29）里几乎不存在，是纯 VLA 路线的结构性盲区；③剧本带数字索引（human_1…human_4、unseen_object_3），提示每任务有可枚举的变体库，应全量冻结。

**F34（新）· curl 全线被 EdgeOne JS 挑战接管，webfetch 通道畅通。** 本轮一手复现：challenges/leaderboard/runs 与 tasks_v2 JSON 经 curl+浏览器 UA 一律返回 7351–7352 字节的 JS 挑战页；webfetch 通道全部正常。⇒ 抓取礼仪升级为「webfetch 优先、curl 兜底」；32 个任务 JSON 的 score_steps + 泛化剧本资产可以低成本全量冻结。

**F35（新）· 官方模型家族添新枝且新枝被门禁。** HF `unitreerobotics` 名下：**UnifoLM-WMA-0-Base / WMA-0-Dual（access restricted，命名暗示世界模型线，未证实）**、UnifoLM-VLM-Base / VLA-Base / VLA-Libero / ER-1 / ER-Flow / WLA-1.0-Base；org 新仓库 `unifolm-decoupled-wbt`（pushed 2026-12-11：G1 29-DoF 解耦全身遥操，RL 控下肢+外接臂部关节指令，集成进板载 FSM 506，服务 WLA 数据采集）。⇒ 官方技术树朝「世界模型 + VLA + ER」演进，但新权重 gated、第三方拿不到；我们的零标签/第一性/回放路线**不依赖任何 gated 资产**——这反过来是稳健性优势。

**F36（新）· 参赛流程与自动计分口径确认。** challenges.html「参赛方式」：邮件注册账号 → 我的主页「提交模型」登记 → 「提交测试」预约评测时段 → 评测系统自动连接模型服务 → **成功率与步骤分自动计算、实时反映到排行榜**（2026-12-16）。

**旧账复核（2026-12-16）**：unibot_submission pushed_at 仍 2026-08-21（edd0a1c9 "version 2"，文件树未变 ⇒ F23–F26 接口事实与 raw 文件无需重取）；F20 的 32 数据集 collection 仍 32 项；F17/F19/F22/F28/F29/F30 全部维持；外部搜索（Bing）无第三方榜单覆盖（DDG 被 anomaly 拦截，Bing 仅官方站命中）；「UniBot」释义维持宇树 UniBot 世界挑战赛（四轮一致）。

---

**直觉驱动**：上一轮我们给「失败」装了检测器（AnomalyTwin）、给并发盖了考场（FleetTwin）。这一轮三个词像产品经理与心理学家的词库，与机器人无关——但拆开看，整场考试处处是「人」：**出题人是人**（规则与得分点写在明面上）、**监考人在读我们的脸色**（时延与动作规律性可能随成绩公布）、**考场上还会走来一个真人动手干扰**（剧本已被 F33 枚举）。

- **用户需求分析**：把规则当需求规格书读。得分点是里程碑清单（F33），部分进度直接兑现；多数队伍优化「模型能力」，而分数长在**得分面**（平均成功率 × 步骤分 × 可信度）上——止损、重做、任务取舍、可信度保全，全是不需要模型升级的分数来源。
- **快速原型**：我们的用户是自己的日程。最贵的假设（服务栈能扛住 N 端口并发）配最便宜的原型：P0 哑策略 48 小时打通官方全流程，P1 检索策略给零训练分数地板并兼任异常校准源，P2–P4 逐级验证；每个原型带时间盒与击杀条件。
- **面部表情识别**：字面映射伪命题，先剪。真映射两条：①干扰剧本上台面后，**头姿/视线/手部轨迹是强证据**——预测意图、提前让位（IntentFace）；②**我们自己的脸色** = 服务遥测，做真稳定（CalmFace），不做化妆（合规红线）。

**核心洞察（三点）**：

**其一（I169 · 得分面）：步骤分结构下，「止损与重做」是免费的分数。** T10 的 30/30/40 表明：两个抓取步合计 60 分，接触末步单点最大（40 分）但失守不清零。一个「抓得稳、放得下、被干扰就安全让位、插头被拔就检测并重插」的策略，与「会插入但脆弱」的策略在模型能力完全相同的条件下拉开差距。得分面工程四杠杆：任务取舍、安全止损、成功后守卫与重恢复（F33 human_4 直击）、可信度保全（F24）。

**其二（I170 · 原型链）：把「提交风险」变成「每周可交付物」。** P0 在 48h 内让官方 run_server+run_client 全流程零拒绝，服务栈风险当场清零；P1 检索策略（观测→最近演示帧→回放其动作块）零训练给出**无扰动轴的分数地板**，其回放残差天然构成「已知好」的在线校准源（喂给 U39 的三源阈值）；P2 LoRA 切片验证数据效率；P3 异常门验证可分性；P4 N=2 集群验证隔离。每个原型预注册击杀条件，防沉没成本。

**其三（I171 · 读脸与稳脸）：人为干扰轴，前瞻胜过反应，检测胜过硬抗。** F33 两类剧本对应两种机制：**抓取前位移**可预测（手—物距离收缩速度、视线锁定）→ 提前让位/重新定位，响应动作由**得分面效用**选择（按当前得分点价值决定加速完成还是退让）；**成功后破坏**难预测 → 瞬时检测（夹爪事件 + 物体位移 + Δq 突变，≤0.3 s）→ 触发重执行。IntentFace 用零样本人体几何线索、5–10 Hz 并行线程、不进 30 Hz 主回路；合规自限：不做身份识别、不做表情分类、不存不传人脸图像。

**联系 U39（只深化与修剪，不推倒重来）**：
- **C9 AnomalySpec** → A1 世界类新增「成功后破坏（A1.6）」条目；人为干扰从泛化轴升级为**剧本化一等公民**（证据源：任务 JSON 冻结资产）。
- **C10 AnomalyTwin** → O1 人为干扰算子从「剪影注入」升级为**剧本驱动**（human_k 剧本作为算子参数），兼作 IntentFace 的评测集。
- **C11 FleetTwin** → 新增第四张验收表 **CalmFace SLO 表**（p99 时延、Δa 正规性、重试计数），并入 E321 表族。
- **C5 EvalBudget** → 原型门禁：每个真机时段预约前，对应离线原型必须绿灯（kill criteria 通过）。
- 新增 **C12 NeedsMatrix、C13 ProtoChain、C14 IntentFace**；定义 82–84、洞察 I169–I171。
- **剪枝**：①表情/情绪识别作为独立模块（弱证据、无任务相关训练数据、不配时延预算）；②「统计化妆」（人为整形时延/动作分布以讨好 §6 指标）——只做真稳定；③「大模型先行、工程靠后」的排序——本轮起原型先行强制化；④任何以 gated 资产（UnifoLM-WMA-0）为前提的路线（F35）。

**问题归纳（全部锚定本轮事实）**：
1. 步骤分=里程碑清单（F33），但我们没有逐任务的得分点结构模型 ⇒ NeedsMatrix 全量冻结 32 任务 JSON（E324）。
2. 干扰剧本可枚举（F33 human_1/4）而演示全无干扰（F29）⇒ 剧本化孪生 + IntentFace（E326/E327）。
3. 服务栈是头号死因（F23/F26）却没人从哑策略起步 ⇒ ProtoChain P0 48h 门（E330）。
4. 零训练分数地板缺失 ⇒ P1 检索策略（E325），兼任阈值校准源。
5. 综合口径确认（F31）、可信度条款在悬（F24）⇒ CalmFace 表（E329）。
6. 「榜首 <30%」不可核实（F31）⇒ 押注「与数字无关的得分面工程」。

**解法构想（C12–C14，I169–I171）**：定义 82–84、伪代码与实验设计见产物区。

**最值得押注（一句话）**：**C13 ProtoChain 的 P0+P1（48 小时端到端哑策略 + 检索分数地板）**——用最便宜的原型清零最大的死因（服务栈），顺手交付零训练分数地板与异常校准源；C14 IntentFace 借 F33 的干扰剧本对人为干扰轴做前瞻式差异化，C12 NeedsMatrix 保证我们优化的始终是评分面而不是模型虚荣心。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 21. UniBot-V1 参赛创新点清单（U41 RewardForge × KinemoGuard × PostureReach · 奖励设计 × 运动学 × 移动操作）

**轮次定位**：U41 = 新循环第 5 轮（2026-12-16）。U40 把规则读成需求矩阵、把干扰读成剧本；本轮三个灵感词把两件「官方递到手上的明牌」变成资产：**score_steps=显式奖励函数**（C15）、**G1 全身运动学=零标签先验**（C16）、**pivot[7]=桌面内的位移自由度**（C17）。总纲一句话：**奖励当资产编译、可行当合法的前提、桌面当受限的移动操作。**

---

### 21.0 事实核验台账（本轮检索日期均为 2026-12-16）

| # | 核实事实 | 来源 | 对方案的影响 |
|---|---|---|---|
| **F37** | 排行榜/运行记录仍 Coming Soon（UI 与文案同 U39/U40） | https://unibot.unitree.com/leaderboard.html ；/runs.html（webfetch） | 「榜首 <30%」连续四轮不可核实；头部瓶颈维持演绎 |
| **F38** | PlugCharger 数据集 meta 实锤全身特征：LeRobot v3.0，30 fps，1022 ep/46.3 万帧；state 含双臂 7+7、夹爪 1+1、lower_body 15、腿 6+6、躯干 6、腰 3、d435 6、**EE 双坐标系（base+torso）6+6**；action 含 **pivot 7、gripper_controls 4、base_command 4**、腿 6+6、EE 双套、torso 6、腰 3 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/resolve/main/meta/info.json（curl） | 数据层=全身遥操记录；C16/C17 的零标签特征面现成 |
| **F39** | README 全文复读：动作目录=meta.token+双夹爪[1]（shared）+**pivot[7]（shared，「Lower-body / pivot target」）**+joint 双臂[7] 或 ee 双 EE[6]（互斥）；观测目录=4 相机（cam_left/right_high、cam_left/right_wrist）+双臂[7]+EE base[6]×2+夹爪+lower_body[15]+language（单 str）；obs 键声明制（只发声明键）；image_resize 评测端执行；get_action 返回 (T_a,…) 且评测端执行完再调（摊销在评测端）；N 连续端口起 8765 且端口数恰为 N；§6 可信度条款原文确认 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（webfetch） | **pivot 通道接口实锤**（C17-A 可行）；状态通道评测↔数据集同构、图像键不同名（P1b 降级）；状态-only 声明=极小观测负载（P1a 背书） |
| **F40** | 任务 JSON 抽样 9/32：T05（50/50，双手；human_1=反向连接「把网线另一头也插上」、human_4=「移动道具手握网口」）、T10（30/30/40）、T16（**20×5**；human_1 与 human_4 同为「将叠完的毛巾翻开」）、T19（50/50；human_4=「拉上拉链之后拉开」）、T20（30/30/40；均为中段位移）、T26（30/30/40，与 T10 同构；human_4=「把插口移开」） | https://unibot.unitree.com/tasks_v2/<slug>/info.json（webfetch） | 得分点形态学（2/3/5 点；插入类共享 30/30/40 模板）；**剧本编号≠阶段**（修正 U40）；「成功后破坏」≥4/9 实证；破坏动作↔其他任务主技能（跨任务技能复用） |
| **F41** | tasks_v2/pour_out_medicine、/conveyor_sorting、/index.json 均 404 | webfetch（2026-12-16） | slug 索引缺失；E331 全量冻结需先建索引 |
| **F42** | challenges 页挂双语规则手册（Feishu），webfetch 返回空壳+追踪像素 | https://unibot.unitree.com/challenges.html → scnhkkqlu12w.feishu.cn/docx/…（webfetch） | **计分语义（终态 vs 事件流）、重做是否回分、可信度细则**悬置；注册后人工核验=最高优先探针；组件双语义稳健 |
| **F43** | org 仓库近周活跃：unitree_sim_isaaclab、unitree_rl_mjlab（12-10）、unitree_rl_lab（12-03）、unitree_robotskills（12-15）、teleimager（12-15）；submission 仍 2026-08-21（edd0a1c9 不变） | https://api.github.com/orgs/unitreerobotics/repos（curl） | 官方 RL/仿真栈现货可借（覆盖范围未知）；F23–F26 免重取维持 |
| **F44** | Mobile ALOHA 在线核验 = **arXiv:2401.02117**（Fu/Zhao/Finn，2024-01-04：全身遥操数据+静态数据 co-training，移动操作成功率最多 +90%）；本轮回前批凭记忆误引 2406.10193（实为超导论文） | https://arxiv.org/abs/2401.02117（webfetch） | C17 文献锚；方法论教训：**所有引用必须在线核验** |
| 旧账 | HF models 8 个不变；collection 32 项不变（G1_Dex1_* 命名）；curl 官网仍被 JS 挑战接管（F34） | HF API、GitHub API（curl） | 接口与数据事实稳定 |

> **头部方案瓶颈演绎（仍无榜单可依，明确标注为推断）**：若「榜首 <30%」为真，结合 F40 的得分点结构与「成功后破坏」≥4/9 的实证，瓶颈大概率在 ①接触末段完成率；②干扰剧本触发的崩溃式连锁失败；③N 端口服务事故——本轮 C15/C16/C17 与 U40 的 ProtoChain/IntentFace 各打一处。

---

### 21.1 C15 RewardForge：把官方奖励函数编译成资产（I172 / 定义 85）

**定义 85（奖励资产化）**：任务 t 的奖励 $r_t(s,a,s')=\sum_j w_{ij}\cdot \mathbf 1[\pi_{ij}(s')]$，$w_{ij}$ 来自 score_steps，$\pi_{ij}$ 为得分点判定谓词（证据源三层：状态通道 EE/关节/夹爪 → 图像检测器（可选）→ 剧本事件）；势函数 $\varphi(s)=\sum_{j\,\text{达成}} w_{ij}$（≤100）。**只允许 potential-based 增量**（$\varphi(s')-\varphi(s)$），禁止非势函数塑形与「为分而抖」（§6 红线）。

**奖励资产（E331）**：`reward_pack/<task>/reward.yaml`——由 task JSON 编译：得分点谓词+分值+剧本关联（human_k 文案解析出的类型标签：前段位移/中段位移/成功后破坏/道具移走/反向连接，见 21.4 C10 行）。谓词**必须可复算**（状态通道几何判定优先；LLM 自然语言判分不进主链路）。

**三层次兑现**：
1. **T1 推理期（旗舰·P6 chunk 重排序）**：`get_action` 内批量采样 K∈{2,4} 个候选 chunk，三因子+合规项打分选优：s_prog（里程碑进度头：状态通道小模型，演示训练，E334）+ s_kin（C16 否决式可行）+ s_cons（检索一致性：与 P1 检索库最近邻 chunk 的距离）+ CalmFace 项（‖Δa‖ 超分位惩罚）。不改权重；只在重规划步启用，轻步单采样；K 降级阶梯 4→2→1（R277）。
2. **T0 训练期**：演示质量分 q(ep)=里程碑覆盖×运动学合规（C16 清洗）×无异常段占比；BC 损失按 q 加权（坏演示降权不删除，保分布）；P2 LoRA 切片复用。
3. **T2 决策期**：得分面效用表——U40 定义 82 的四杠杆（取舍/止损/守卫/重恢复）响应值 ΔJ 由 reward_pack 现算（30 分的抓取值得冒进、0 分的僵持不值得）。

**计分语义双稳健（F42/E337）**：终态语义→守卫+重做直接兑现分；事件语义→守卫仍有「防进一步失分」价值；T1/T0 两层完全不依赖语义。语义探针：①注册后向官方提问/读手册；②自家预约时段内观测「达成→破坏→重做」自然事件的得分反馈（若平台提供逐步分），只记录不故意制造。

**差异**：相对「对着演示练模型」——把官方奖励变成推理期算力（test-time scaling 的奖励版）；相对 U40 C12（得分面用于评测与取舍）——升级到训练与推理层；相对社区 RLVR 路线——不依赖自建奖励模型与真机 rollout 预算。
**技术可行性**：高（T1/T2 纯工程+小头训练；T0 数据管线）。
**所需资源**：进度头训练 1×A100×0.5 天（状态通道 MLP/GRU）；其余 CPU。
**落地步骤**：①slug 索引（E331 前置）→②reward_pack 9/32→32/32→③进度头训练+离线评测（E334）→④P6 重排序离线消融（E335）→⑤真机金丝雀对账（R280）。
**风险**：R274 语义误设、R276 进度头过拟合、R277 超时、R280 分值文案≠真机判定。

### 21.2 C16 KinemoGuard：零标签运动学先验（I173 / 定义 86）

**定义 86（运动学可行域与守卫）**：KinAtlas(T)=对 G1 URDF+桌面几何做网格化 IK 采样得到的可达包络与运动学难度分 κ_T；在线门 veto(a)=¬(限位∧速度包络∧EE 步长∧自碰(胶囊近似)∧IK 余量>0)。

**四个构件**：
1. **离线 KinAtlas**：URDF 取自 unitree_robotskills / unifolm-decoupled-wbt（F35/F43，许可核验后引用）；κ_T 喂 C12 任务取舍（够不着的任务降期望分或放弃彩排投入）。
2. **在线否决门**：与 C9 合法性门合并为「**合法∧可行**」双门；否决→回退链（上一 chunk 尾段→检索 chunk→安全姿态）；阈值取演示 99 分位、灰度放开（R278）；纯几何 <1 ms，不占 30 Hz 预算。
3. **演示清洗**：32000 演示运动学一致性过滤（EE 跳变、关节贴限、速度尖峰）→ 质量分喂 C15-T0；截获率/误杀率是 E336 指标。
4. **EE 双坐标系差分（F38 独有）**：p_gripper_base 与 p_gripper_torso 之差 ≈ 躯干运动贡献 → 姿态调整需求信号（喂 C17-B）与 IK 余量外的新异常信号。

**差异**：相对纯学习护栏——零标签、可解释、毫秒级；相对 U39 C9——从「检测已发生」扩到「事前否决不可行」；相对 U40 得分面——给「止损」提供了物理判据（够不着≠失败，是可预判的确定性损失）。
**技术可行性**：高。**所需资源**：CPU；URDF+IK 库（pinocchio 类）。
**落地步骤**：URDF 冻结→KinAtlas 3 任务试点→否决门接入 P0 骨架→演示清洗全量→E336。
**风险**：R278 URDF 与真机偏差（阈值灰度）、R281 双门叠加误杀（可行门只在硬越界否决）。

### 21.3 C17 PostureReach：桌面=受约束的移动操作（I174 / 定义 87）

**定义 87（姿态慢层）**：$z_t\in$ pivot 空间（action.pivot [7]，语义待 E333），5–10 Hz 低频更新，30 Hz 臂层在其上跟踪；‖Δz‖ 限幅、平滑约束沿 U40 定义 79；chunk 内 pivot 分段常值下发（降维）。

**四路证据**：接口（F39 pivot[7] shared）、数据（F38 全身通道）、文献（F44 Mobile ALOHA co-training +90%）、官方采集线（F35 decoupled-wbt：RL 下肢+遥操手臂）。

**双预案**：
- **E332 全身方差分析（先决探针）**：对 32 数据集统计 pivot/base_command/lower_body/torso/腰通道的方差与使用率；方差近常数 ⇒ 演示者固定站姿 ⇒ A 案降级；使用率 ≥30% 任务 ⇒ A 案立项。纯 CPU，一夜出结果。
- **A 案（姿态慢层）**：慢层由「EE 双坐标系差分（C16）+ 目标物位置误差」驱动，只补姿态可解的部分；与臂层频带分离+优先级表（低于 A1 守卫，R279）。
- **B 案（可达性评分）**：姿态先验并入 KinAtlas；任务取舍用 κ_T；pivot 通道下发自演示回归的安全值。

**差异**：相对 mobile manipulation 文献——反向应用：不是把桌面策略搬到移动底座，而是把移动操作的全身控制压缩成桌面内的 7 维 pivot 慢层；相对社区「只用双臂」——多一路被系统性忽略的自由度，而它恰恰被官方接口与数据同时支持。
**技术可行性**：中（pivot 语义未知是最大不确定；E333 必须先行——example_env 本地实测响应与限位）。
**所需资源**：E332 纯 CPU；A 案接入 1 人周；真机时段验证。
**落地步骤**：E332→E333→A/B 决策→若 A：慢层接入 FSM（C3 挂点）→真机 T1 标定。
**风险**：R275 pivot 语义不明/不生效（B 案兜底）、R279 慢层与臂层打架（频带分离+优先级表）。

### 21.4 继承机制（U40 → U41 逐条）

| 机制 | U41 决定 | 关键变更 |
|---|---|---|
| C1 TwinStack | 维持四层两轴 | L_A 评测集剧本类型学修正（编号→类型标签）；L_F 不变 |
| C2 SkillVocab | 加「跨任务技能映射」 | 破坏动作本身是别的任务的主技能（T10 拔起↔T05 拔网线、T26 移插口↔放置类）：技能词表跨任务复用 |
| C3 SkillSeq FSM | 维持 SUCCESS_GUARD | 加 pivot 慢层挂点（优先级：门禁 > A3 > A1/A2 > 守卫 > 慢层 > 常规） |
| C4 SkillFactor | 加演示质量分入口 | C16 清洗分×C15 里程碑覆盖→BC 采样权重 |
| C5 EvalBudget | 加语义探针门 | 预约时段前：reward_pack+双门绿灯；时段后：回填语义/α/β 探针 |
| C6 TwinLedger | 加得分点时间线 | 沿 U40；加重排序命中统计（K 采样选中非首样比例=模型不确定性收益） |
| C7 RealForensics | 维持 | 剧本命中统计照旧（仅自家数据） |
| C8 OpenKit-Twin | 加 reward_pack/KinAtlas 开源件 | 32 任务奖励资产+可达图谱+slug 索引（Apache-2.0） |
| C9 AnomalySpec | 双门化 | 预检门=「合法∧可行」；异常源三源+IK 余量 |
| C10 AnomalyTwin | 剧本类型学 | **修正 U40**：human_k 编号≠阶段；算子参数改用文案解析的类型标签（前段位移/中段位移/成功后破坏/道具移走/反向连接） |
| C11 FleetTwin | 维持四表 | P6 重规划步时延单列（与轻步分开统计） |
| B7 AntiGaming | +2 条 | 禁非势函数奖励塑形；禁「为分而抖」类钻营（§6 红线具体化） |
| C12 NeedsMatrix | 加 R11 语义探针 | 得分点形态学从 T10 单例升级为 9 任务抽样 |
| C13 ProtoChain | 加 P6/P7 | P6 chunk 重排序、P7 运动学守卫，带时间盒与击杀条件 |
| C14 IntentFace | 剧本类型学修正 | 事件检测机制不变；剧本库按类型重排 |

### 21.5 创新点清单（C1–C17；C15–C17 本轮新增，五字段见 21.1–21.3；C1–C14 变更见 21.4 表，详细原型见 U39/U40 产物区）

- **C15 RewardForge**（动机/差异/可行性/资源/步骤/风险见 21.1）：核心卖点=官方明牌奖励的三层次兑现，旗舰是推理期重排序。
- **C16 KinemoGuard**（见 21.2）：核心卖点=零标签物理先验的「合法∧可行」双门与演示清洗。
- **C17 PostureReach**（见 21.3）：核心卖点=接口+数据+文献+官方采集线四路证据支撑的 pivot 慢层，B 案兜底。
- C1–C14 结构性继承；C9/C10/C13/C14 为上两轮押注主力，本轮分别获得双门化、类型学修正、P6/P7 原型、剧本库重排的深化。

### 21.6 关键伪代码

**奖励编译器（E331）**

```text
for task in tasks_with_slug_index():                     # slug 索引先行（F41）
    j = webfetch(f"tasks_v2/{task.slug}/info.json")      # 抓取礼仪：webfetch 优先（F34）
    rp[task] = RewardPack(
        points  = [(compile_predicate(s.zh), s.score) for s in j.score_steps],
        scripts = [(k, classify_type(v))               # 文案解析类型标签（F40）
                   for k, v in j.generalization.items()],
        potential = lambda s, pts=points: sum(w for (pi, w) in pts if pi(s)))
freeze(rp, schema_check)                                 # E331：32/32 + schema 零失败
```

**P6 chunk 重排序（推理期奖励兑现，仅重规划步启用）**

```text
def get_action(obs):                                     # 轻步走缓存/单采样
    cands = policy.sample(obs, K=4, temperature=tau)     # 一次批量前向（R277 预算内）
    best, best_s = None, -inf
    for c in cands:
        if kinemo_veto(c, obs.state):  continue          # C16 否决：合法∧可行
        s = w1 * prm.progress(obs, c)                    # 里程碑进度头（E334 训练）
          + w2 * (-retrieval_dist(obs, c))               # P1 检索一致性
          + w3 * calmface_penalty(c)                     # ‖Δa‖ 超分位惩罚（§6）
        if s > best_s: best, best_s = c, s
    return best or fallback(obs)                         # 全被否决→检索 chunk→安全姿态
```

**C16 否决门（<1 ms，纯几何）**

```text
def kinemo_veto(c, s):
    q1 = s.arm + extrapolate(c.arm)                      # 简单外推预测轨迹
    return not (within(q1, q_lim) and |dq| <= v_env
                and fk_step(q1) <= ee_step_lim
                and no_self_collision(capsules(q1))
                and ik_margin(target_ee(q1), KinAtlas[task]) > 0)
```

**C17-A 姿态慢层（5–10 Hz 并行线程，30 Hz 臂层不受影响）**

```text
e = ee_err(base)                                         # 目标-当前 EE 误差（base 系）
d = torso_contrib(p_base, p_torso)                       # 双坐标系差分（F38）
z = clip(z + alpha * project_to_pivot(e - d), z_lim)     # 只补姿态可解的部分
fsm.post_pivot(piecewise_constant_per_chunk(z))          # chunk 内分段常值；平滑沿定义 79
```

**ProtoChain 运行器（击杀条件强制，沿 U40 扩展）**

```text
for P in [P0, P1, P2, P3, P4, P5, P6, P7]:
    ok, evidence = run_within_timebox(P, P.tbox)
    ledger.write(P, ok, evidence)
    if not ok and evidence.violates(P.kappa):
        downscore_or_prune(P.upstream_points); continue   # 不许超时间盒续命
```

### 21.7 实验设计（E331–E337；E317–E330 沿 U39/U40 口径）

| 门 | 指标 | 阈值（初值，真机 T1 后校准） |
|---|---|---|
| E331 奖励资产冻结 | slug 索引建立；reward_pack 覆盖；schema 校验 | 32/32；schema 零失败 |
| E332 全身方差分析 | 32 数据集 pivot/base_command/lower_body/torso/腰通道方差与使用率 | 使用率 ≥30% 任务 ⇒ A 案立项；否则 B 案 |
| E333 pivot 语义 | example_env 本地实测 pivot[7] 响应、限位、耦合 | 语义可辨识；不可辨识 ⇒ B 案 |
| E334 进度头 | 离线里程碑预测 PR-AUC（留出 episode） | ≥0.70；未达 ⇒ 退化为纯运动学+检索二因子 |
| E335 重排序消融 | 无扰动轴离线回放：K∈{1,2,4} 步骤分 vs P1 地板 | K=4 相对 K=1 增量 ≥+5 分（百分制） |
| E336 运动学门 | 演示清洗截获率；正常演示误杀率 | 截获 100% 注入越界样本；误杀 <2% |
| E337 语义探针 | 官方答复/自家时段观测：破坏后重做是否回分 | 记录进 ledger；C15-T2 按结果切换；不故意制造破坏 |

### 21.8 风险登记（R274–R281）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| **R274 计分语义误设** | 守卫/重做收益落空 | 中 | 双稳健设计（T1/T0 不依赖语义）+ E337 探针 |
| **R275 pivot 语义不明/不生效** | C17-A 失效 | 中 | B 案兜底（可达性评分进任务取舍） |
| **R276 进度头过拟合演示分布** | 干扰下失灵 | 中 | 特征只用状态+几何；不加剧本标签；E334 留出集 |
| **R277 K 采样超时** | 时延 SLO 破功 | 中 | 批量单前向；只在重规划步；降级阶梯 4→2→1 |
| **R278 URDF/真机偏差** | 运动学门误杀 | 中 | 阈值取演示 99 分位；灰度放开；E336 误杀率门 |
| **R279 慢层与臂层打架** | 动作振荡 | 低-中 | 频带分离（5–10 Hz vs 30 Hz）；优先级表；‖Δz‖ 限幅 |
| **R280 分值文案≠真机判定** | reward_pack 失真 | 中 | 首时段金丝雀对账；谓词保守化（宁少记不虚记） |
| **R281 双门叠加误杀** | 可行门+合法门连坐 | 低 | 可行门只在硬越界否决；不做软惩罚；回退链保底 |

### 21.9 本轮可复算的实测结果（E-P2，2026-12-16）

| 编号 | 探针 | 结果 | 判定 |
|---|---|---|---|
| E-P2-1 | leaderboard/runs 复核 | 仍 Coming Soon | F37；F31/F32 维持 |
| E-P2-2 | G1_Dex1_PlugCharger meta/info.json | 全身特征+双坐标系 EE；30 fps/1022 ep/46.3 万帧；curl 直连可达 | F38 |
| E-P2-3 | README 全文复读 | pivot[7] shared 动作键；joint/ee 互斥；obs 键声明制；chunk 摊销在评测端；N 端口/N 恰配；§6 条款原文 | F39 |
| E-P2-4 | 任务 JSON 抽样 6 新增 | T05/T16/T19/T20/T26 结构与剧本；pour_out_medicine/conveyor_sorting 404 | F40/F41 |
| E-P2-5 | tasks_v2/index.json | 404 | F41 |
| E-P2-6 | Feishu 规则手册 | webfetch 空壳（追踪像素） | F42 |
| E-P2-7 | GitHub org 仓库 | sim_isaaclab/rl_mjlab/rl_lab/robotskills/teleimager 近周活跃；submission 不变（edd0a1c9） | F43 |
| E-P2-8 | arXiv 核验 | Mobile ALOHA=2401.02117 正确；2406.10193 记忆错误入账 | F44 |
| E-P2-9 | HF models/collection | 8 模型不变；collection 32 项（G1_Dex1_* 命名） | 旧账维持 |

### 21.10 资源与里程碑（修订 4 周计划：奖励资产与运动学并行插入）

| 阶段 | 周 | 主要产出 | 算力（估） |
|---|---|---|---|
| W0 资产与地板 | 0–0.75 | slug 索引（E331 前置）；P0 48h 门（E330 沿 U40）；P1a 检索地板；E332 全身方差分析；E333 pivot 语义 | CPU |
| W0.5 双门 | 0.75–1 | C16 否决门接入（E336 试点）；P3 异常门（沿 U39/U40） | CPU |
| W1 奖励与进度头 | 1–2 | reward_pack 32/32（E331）；进度头训练（E334）；P6 离线消融（E335） | 1×A100×0.5 天 |
| W2 姿态与集群 | 2–2.75 | C17 A/B 案决策+慢层试点；P4 双端口（E329 沿 U40）；P2 LoRA 切片 | 推理机 ≥2 GPU；4×A100×3 天 |
| W3 整合 | 2.75–3.25 | 得分面四杠杆+重排序+双门全链路；P5 IntentFace（沿 U40） | 4×A100 |
| W4 真机轮 | 3.25–4 | T0 金丝雀→T1 标定（阈值/效用/α/β/语义探针 E337）→T2 配对消融（E-T5/T6）→T3 彩排 | 真机时段 |

- **存储**：状态 14.89 GB（F29 沿用）+ reward_pack/KinAtlas/slug 索引（<1 GB）。
- **许可**：URDF/仓库引用先核验（robotskills、decoupled-wbt）；Mobile ALOHA 仅引用不依赖。
- **人力**：算法 1 人（奖励/进度头/姿态）+ 工程 1 人（P0/双门/集群）+ 兼职 0.5 人（资产冻结/时段运营/官方问答）。

### 21.11 本轮明确「不做」的事（剪枝记录）

1. **字面移动操作（导航/SLAM/底盘路径规划）**：32 任务全桌面；pivot 是厘米级自由度，不是移动机器人——C17 只做桌面内慢层。
2. **从零自建仿真跑 RL 后训练**：官方 Isaac Lab/RL 仓库现货优先（F43）；自建仅补任务缺口，且排在 P6 之后。
3. **非 potential-based 奖励塑形与「为分而抖」**：势函数形态写死进定义 85；§6 红线沿用 U40 B7。
4. **LLM 生成奖励判定器**：谓词必须可复算（状态通道几何判定优先），自然语言判分不进主链路。
5. **P1b 图像嵌入**：评测↔数据集相机不同名（F39），先做键名/视角对齐研究，状态检索 P1a 先行。
6. **沿 U40 禁项**：表情识别本体、统计化妆、gated 资产依赖、模仿/蒸馏他人评测内容。

### 21.12 来源与检索记录（全部 2026-12-16）

| 信息 | 来源链接 | 用途 |
|---|---|---|
| 排行榜/运行记录仍 Coming Soon | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html（webfetch） | F37 |
| challenges 页：32 任务/32000 演示/169 h/规则手册 Feishu 链接/参赛流程 | https://unibot.unitree.com/challenges.html（webfetch） | F36 维持；F42 |
| 任务 JSON 抽样（T05/T16/T19/T20/T26；T10 复核；2×404） | https://unibot.unitree.com/tasks_v2/{disconnect_ethernet,fold_towel,zip_up,paper_cup_stacking,plug_in_ethernet,plug_charger}/info.json（webfetch） | F40/F41 |
| 数据集全身特征 meta | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/resolve/main/meta/info.json（curl） | F38 |
| README 接口全文（动作目录/pivot/obs 键声明/端口/§6） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（webfetch） | F39；R5/R7 证据 |
| 数据集 collection 32 项与 G1_Dex1_* 命名 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset（curl） | 旧账维持 |
| submission 仓库不变 + org 仿真/RL 仓库活跃 | https://api.github.com/repos/unitreerobotics/unibot_submission ；https://api.github.com/orgs/unitreerobotics/repos（curl） | F43 |
| HF 模型家族 8 个 | https://huggingface.co/api/models?author=unitreerobotics（curl） | F35 维持 |
| Mobile ALOHA 在线核验 | https://arxiv.org/abs/2401.02117（webfetch） | F44；C17 文献锚 |
| 误引教训 | https://arxiv.org/abs/2406.10193（实为超导论文，非 Mobile ALOHA） | F44 方法论 |

---

**最值得押注（一句话）**：**C15 RewardForge 的推理期里程碑重排序（P6）**——把官方明牌的 score_steps 编译成「进度头+运动学可行+检索一致」三因子选优，不改权重、不押计分语义、不碰 30 Hz 预算红线，与 P1 检索地板（U40）和 C16 运动学守卫（本轮）三层叠加，是当前性价比最高、风险面最小的创新点。
<!-- ARTIFACT:END -->


