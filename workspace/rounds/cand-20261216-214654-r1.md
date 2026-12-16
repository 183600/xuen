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
# 想法区 · U44 GroundLoc × CaseMem × GroundTokens（灵感词：视觉定位 / 小样本学习 / 视觉-语言-动作模型）

> 灵感驱动研究循环 · 新循环第 8 轮（2026-12-16）· 承接 U43 OpenCasting × ProsodyMotion × SeamDrive（本轮身份：参赛策略研究员；任务提示标「第 1 轮」，按状态文件顺延编号为 U44 / 第 8 轮）

## 一、本轮先核事实：榜单页直接 567、挑战 32 数据集名录首次拿全、任务指令自带改写藏在 tasks.parquet、官方语料一夜可数到 478 个

**F62 · 榜单/runs 页本轮直接 HTTP 567。** leaderboard.html 与 runs.html 连「Coming Soon」文案都不可达（2026-12-16，curl 实测）⇒ 「榜首 <30%」连续第七轮不可核实，官网可达性进一步下降；头部瓶颈维持演绎，押注继续与数字无关。

**F63 · 旧账复核。** submission 仓库 pushed_at 仍 2026-08-21、7★（GitHub API）⇒ F23–F26/F39/F46–F53 免重取维持；unifolm-wla 295★/Apache-2.0/pushed 2026-09-29、world-model-action NOASSERTION/pushed 2026-03-18、HF 模型 8 个不变 ⇒ F60/R290 维持。

**F64（本轮数据面之一）· 挑战赛 32 数据集名录首次拿全。** HF collection「UniBot-V1 Challenge Dataset」（owner=unitreerobotics，lastUpdated 2026-09-11）恰好 32 个数据集：HangCup / ArrangePlates / ArrangeTestTubes / ZipUp / ColorArrangement / Unlock / DisconnectEthernet / ConveyorSorting / FruitCollection / FoldTowel / OrganizeBookshelf / FruitSorting / SpellRobot / OrganizePencilCase / OrganizeStationery / StackBowls / StoreCups / OrganizeTools / PackDoll / PackBag / PackPhone / StoreEarphones / StorePaddle / PaperCupStacking / PickOutBatteries / ToolboxStorage / PlugCharger / SyringeWaterTransfer / PlugInEthernet / PlacePhotoFrame / RemovePinnedNote / PourOutMedicine（2026-12-16，HF collections API）⇒ F51「32 collection」由名录实锤；任务 slug↔数据集一一对应，E331 资产探测与 E345 试镜矩阵有了完整列索引。

**F65（本轮数据面之二）· 官方母语语料大扩张，超出上轮认知。** unitreerobotics 名下数据集总量 478、G1_Dex1 系列 149（含 sim 变体与 128/256 双分辨率 DiverseManip）；collection 口径：UnifoLM_G1_Dex1_Dataset=110 items（2026-11-23 更新）、**UnifoLM_WBT_SMPL_Dataset V3.0=213 datasets（2026-12-12 更新，Brainco/Inspire/Dex1 多末端、全身家务级任务：铺床/洗碗机/超市货架/包裹分拣…）**，另有 G1_Brainco、R1_Dex1、G1_Table-top、Z1_Arm、G1_Dex3 等（2026-12-16，HF API）⇒ WLA-1.0-Base 的「母语」词汇量在持续增长，挑战 32 任务只是其词汇子集；跨任务外借先验（C25）的语料空间比上轮估计大一个量级。

**F66 · 任务 JSON 仍不可用。** tasks_v2 四 slug（pour_out_medicine/conveyor_sorting/plug_in_ethernet/pick_up_banana）全 567 ⇒ F59 维持。

**F67（本轮接口面最重要）· image_resize 条款实锤「客户端侧图像预处理显式合法」。** README §2/§115–129：image_resize 是客户端为每个图像键指定的目标 [height,width]，「未列出的键、或空 image_resize（{}）保持原生分辨率」；OBSERVATION_SPEC 4×(480,640,3)+7 本体键+language，仍无 audio（example_env.py 本轮 diff 复核）⇒ F56/F57 维持；协议层明示客户端持有图像预处理权（缩放）——C24 的定位裁剪与 image_resize 同类（政策上仍须 B7 披露+A/B 验证，见 R300）。

**F68 · 任务指令就在数据集里，且自带多条改写。** LeRobot v3.0 的 meta/tasks.parquet：task_index+task 两列，task 字段以 @ 分隔多条改写指令（HangCup 实读：'Hang the cup on the marked spot on the cup rack.@Hang the cup on the marked position of the cup rack.@Hook the cup onto the marked spot of the cup rack.@…' 共 5 条改写）（2026-12-16，HF resolve + pyarrow 实读）⇒ R291 语言侧补齐：32 任务离线指令/改写全集零成本可得；C20 任务识别与 C24 文本接地的 prompt 来源从「猜」变「读」。

**F69 · 第三方覆盖仍为零。** Bing 检索外链 0（JS 挑战页）⇒ F61 维持；社区方案分析通道继续关闭。

**文献锚（全部经 arXiv API 实时核验；本轮纠正两处记忆编号错误——2501.15868 与 2207.13658 均非目标论文，正确编号如下）**：
- **位置记忆实锤 = arXiv:2612.23524**（2026-12-15 挂出）：LIBERO-Object 微调 VLA 几乎全胜，但目标几乎总在同一桌面坐标——「记住去哪」替代「找到要抓什么」；位置互换后 SimVLA/VLA-Adapter-Pro 400/400 全败、90.8% 试验回放训练位置路线（route replay）；其补救=位置词输入（SAM 2 + depth 从操作员单点标记计算夹爪相对方向词）。
- **DemoShift-Bench = arXiv:2612.08887**（2026-12-05）：上下文模仿策略的五轴偏移评测（视角/执行速度 2x·0.5x/干扰物/规格/跨模态）——与考场五类泛化同构的外部证据。
- **SpatialVLA = arXiv:2501.15830**（2025-01-27）：「spatial understanding is the keypoint in robot manipulation」；Ego3D 位置编码+自适应动作网格——VLA 显式空间表征的代表作。
- **FoundationPose = arXiv:2312.08344**（2023-12-13）：统一 6D 位姿估计与跟踪，**model-free 分支=测试时少量参考图像即可应用到新物体、免微调**——少样本注册的锚；MegaPose = arXiv:2212.06870（CoRL 2022，novel object 6D pose，但推理需 CAD——只取 render&compare 精神）。
- **SaPaVe = arXiv:2603.12193**（2026-03）：VLA 主动感知（语义驱动相机控制与操作解耦联合训练）——本考场 4 相机固定无控制自由度，仅取「感知与操作解耦」思想。
- **检索记忆三连（2026-12 上旬密集出现，方向热度实锤）**：RAEM arXiv:2612.12668（检索感知情景记忆：关键帧+事后信用分配，服务分层 VLA）、DrillMem arXiv:2612.06747（分层记忆渐进检索）、触觉记忆 arXiv:2612.05625（「仅微调 VLA 不足——几十条演示与预训练分布差数量级；以记忆检索供给缺失信息」）。
- **WorldAug = arXiv:2611.40282**（2026-11-30）：Doer+Randomizer 双机器人物理随机化增广（数据维度候选，本轮仅记录不立项）。
- 小样本/上下文线：What to Follow in In-Context Imitation Learning arXiv:2612.16879（2026-12-10：演示中「物体线索 vs 位置线索」的分离问题——I181 的学术版）、Action Tokenizer Matters in ICIL arXiv:2503.01206。
- 工具锚：SAM 2 = arXiv:2408.00714；Grounding DINO = arXiv:2303.05499（1.5 edge 版 = arXiv:2405.10300）；OpenVLA = arXiv:2406.09246；GR00T N1 = arXiv:2503.14734（双系统）；DUSt3R = arXiv:2312.14132（feed-forward 3D，仅取精神不引入）。
- 旧锚维持：RTC 2506.07339、SpecAugment 1904.08779、CFG 2207.12598、eGeMAPS（IEEE TAC 2016）、minimum-jerk（J. Neurosci 1985）。

---

**直觉驱动**：三个词指向同一个词——「接地（grounding）」。视觉定位是语言与空间的接地（指令说的东西在哪）；小样本学习是经验与陌生的接地（没见过的东西怎么认）；VLA 是语言与动作的接地（话怎么变成动作）。考场的五类泛化（位置/干扰物/背景/未见物品/人为干扰）几乎全是接地考题。而 2612.23524 恰好证明：VLA 的泛化失败常常不是「不会做」，而是「没看见/看错」——策略记住了路线，却从未学会定位。U43 修的是时间（韵律/块缝=给传动装「谐波减速器」），本轮修空间：给 VLA 装一副「光学防抖」——目标在画面里被锁定、被放大、被跟踪，场景怎么晃，画面里的「该抓的东西」不动。

**核心洞察（三点）**：

**其一（I181 · 位置记忆假说）**：VLA 泛化失败的主因是「会做但没看见」——LIBERO-Object 微调 VLA 位置互换 400/400 全败、90.8% 路线回放（2612.23524）；DemoShift-Bench 五轴偏移同向（2612.08887）；SpatialVLA 把空间理解称为机器人操作的关键点（2501.15830）。映射到本考场：五类泛化中位置/干扰物/背景/未见物品四类都是「where 失败」，只有人为干扰一半是「where」一半是「when」。⇒ 显式空间接地层是当前杠杆最大的单点，且其证据可以离线构建（E352 孪生 A/B），不必等榜单。

**其二（I182 · 少样本=注册而非重训）**：「小样本学习」在本考场的正确译法不是元学习、更不是评测期在线训练（F46 串行消费、无训练窗口），而是「注册一次、匹配一生」：FoundationPose model-free 证明测试时少量参考图像即可锚定新物体（2312.08344）；tasks.parquet 提供指令改写全集（F68）；检索记忆线（RAEM/DrillMem/触觉记忆，2612.x）证明「微调不足时，检索借先验」是数量级正确的补法（2612.05625）。梯度只花在 P2 的 LoRA（C18/C22/C26 同管线），其余一切陌生性用注册+检索消化。F65 的 478 数据集语料地图让「借」有了海量出借人。

**其三（I183 · 接口合法的三级注入）**：定位结果怎么进策略？三级通道全部合法：①监控级（零风险）——检测/跟踪事件喂 C9（第六异常源：目标框跳变/丢失）、C14（手部入侵检测升级）、C3（相位门确认）、C20（任务识别投票的第四票）；②预处理级——image_resize 条款（F67）证明客户端图像预处理在协议内，围绕目标裁剪放大（zoom≤1.5×，失败回退全幅）是「注意力引导」的接口形态；③训练级——C26 定位 token：loc_embed 投影(box+conf+类别)为 k 个虚拟 token 拼在语言 token 后进 WLA 主干（LoRA+新投影，主干冻结），先例=2612.23524 的位置词输入与 SpatialVLA 的 Ego3D 编码。三级递进，每级独立可验、独立可回退。

**联系 U43（只深化与修剪，不推倒重来）**：
- C21 OpenCasting → 试镜矩阵列索引由 F64 名录补全；候选池+SpatialVLA（2501.15830）作为「显式空间表征」路线代表入池；WLA 锚不变。
- C22 ProsodyMotion / C23 SeamDrive → 维持；C24 的注册模板给 C22 借韵律先验的键（见 C25）。
- C20 OmniSelf → 检测证据作为第四票入三方投票；tasks.parquet 改写全集使其离线可标定（F68）。
- C14 IntentFace → 手部入侵检测升级（检测器对「手」是简单类别）；韵律带外事件通道保留。
- C13 ProtoChain → 原型的新证据通道=注册模板（视觉原型+语言改写原型双键）。
- C9 AnomalySpec → 第六异常源=接地事件（目标框跳变/置信塌陷/跟踪丢失）；「合法∧可行」双门维持。
- C10 AnomalyTwin → 第五复用=E352 接地裁剪 A/B 的扰动算子（干扰物/背景/位置偏移代理）。
- C15 RewardForge → 谓词仅真机/评测端不变；进度代理可借 C25 检索到的末段键。
- C11 FleetTwin → 第 7 表=感知模块时延表（检测 1Hz/跟踪 5Hz/注册事件驱动的 GPU 时延与显存）。
- B7 AntiGaming → +1 条：全部裁剪/预处理参数（zoom 系数、框坐标、回退事件）入 ledger，禁止用预处理伪造或掩盖任务事实（例如不得用裁剪遮挡已检出的手）。
- C8 OpenKit-Twin → +1 开源件：接地-跟踪-注册小件（Apache-2.0，与试镜 harness 同仓）。
- C12 NeedsMatrix → 短板列按五类泛化场景拆分（F64 列索引）。
- C13 ProtoChain 时间盒/击杀条件沿 U40；C5 EvalBudget +感知模块预算（GPU 显存：WLA 11.9GB+检测/跟踪模型）。
- 新增 C24 GroundLoc、C25 CaseMem、C26 GroundTokens；定义 94–96；洞察 I181–I183。

**剪枝**：
①DUSt3R/VGGT 式每帧全场景 3D 重建（时延不可承受，只取 feed-forward 几何的「匹配精神」）；②MAML/元学习与评测期在线训练（F46 串行消费无训练窗口，且不稳定）；③MegaPose/FoundationPose 的 model-based 分支（挑战物体无 CAD，只走 model-free 注册）；④SaPaVe 式主动感知（相机固定，平台锁定）；⑤把 478/213 个新数据集全量拉进 P2（存储/算力爆炸，先按任务相似度选样）；⑥评测期在线 LoRA/测试时适配（同②）；⑦WorldAug 式双机器人数据生成（无硬件预算，仅记录）；⑧沿旧禁项（执行端异步、音频感知、从零训练 6B、硬件改装、reward_pack 离线打分、gated/NC 许可依赖、变长 chunk、在线双系差分等）。

**问题归纳（全部锚定本轮事实）**：
1. VLA 泛化失败来源无本考场直接证据（F62 榜单空）⇒ 演绎+文献（2612.23524/2612.08887）+离线孪生 A/B（E352）自建证据。
2. 定位结果无现成进策略通道 ⇒ 三级注入（I183），监控级先行。
3. 未见物体无 CAD ⇒ FoundationPose model-free 式注册（E357 验证精度与时延）。
4. 语言指令来源 ⇒ tasks.parquet 改写全集（F68）；改写集合≠评测集的残余风险用开放词表兜底（R301）。
5. 检索记忆的键与值 ⇒ C25 用 DINOv2 裁剪嵌入+语言短语双键，值=韵律/末段/开口/方位/参考裁剪（E356 验证检索质量）。
6. 时延预算 ⇒ 异步低频感知通道，动作路径零改动（E354 入 C11 表）。

**最值得押注（一句话）**：**C24 GroundLoc 的监控级先行+裁剪 A/B**——2612.23524 实锤「VLA 记路线不定位」是系统性失败模式（位置互换 400/400 全败、90.8% 路线回放），而本考场五类泛化中四类是 where 失败；GroundingDINO(1Hz)+SAM2(5Hz)+少样本注册的接地层用 F68 的指令改写全集零成本供 prompt、用 F67 的 image_resize 条款合法注入、监控级零风险先行、裁剪级 E352 离线可验——是当前证据最硬、接口最合法、一周可落地的一步。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 24. UniBot-V1 参赛创新点清单（U44 GroundLoc × CaseMem × GroundTokens · 视觉定位 × 小样本学习 × 视觉-语言-动作模型）

**轮次定位**：U44 = 新循环第 8 轮（2026-12-16）。U43 立「母语基座+韵律+块缝」（时间轴工程）；本轮三个灵感词（视觉定位/小样本学习/VLA）共同指向**接地（grounding）**——补上空间轴。总纲一句话：**基座用母语者（C21）、动作带韵律（C22）、传动无回差（C23）、目标有锁定（C24）、经验可检索（C25）、接地可训练（C26）。**

---

### 24.0 事实核验台账（本轮检索日期均为 2026-12-16）

| # | 核实事实 | 来源 | 对方案的影响 |
|---|---|---|---|
| **F62** | leaderboard.html 与 runs.html 本轮直接 HTTP 567（连 Coming Soon 页都不可达） | https://unibot.unitree.com/leaderboard.html ；/runs.html（curl） | 「榜首 <30%」连续第七轮不可核实；瓶颈演绎；押注与数字无关 |
| **F63** | submission 仓库 pushed_at 仍 2026-08-21（7★）；unifolm-wla 295★/Apache-2.0/2026-09-29；world-model-action NOASSERTION；HF 模型 8 个不变 | GitHub API + HF API（curl） | F23–F26/F39/F46–F53、F60/R290 维持 |
| **F64** | **挑战 32 数据集名录首次拿全**：HF collection「UniBot-V1 Challenge Dataset」恰 32 个（HangCup…PourOutMedicine 全列，见 24.9 E-P5-4），lastUpdated 2026-09-11 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 （curl） | F51 实锤；E345 试镜矩阵/E331 资产探测获完整列索引 |
| **F65** | **官方语料大扩张**：数据集总量 478、G1_Dex1 系列 149（含 sim 与 128/256 双分辨率变体）；UnifoLM_G1_Dex1_Dataset=110 items（2026-11-23 更新）；**UnifoLM_WBT_SMPL_Dataset V3.0=213 datasets（2026-12-12 更新，Brainco/Inspire/Dex1 多末端全身任务）**；另有 G1_Brainco/R1_Dex1/Table-top/Z1_Arm/G1_Dex3 collection | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000 ；/api/collections?owner=unitreerobotics（curl） | C25 检索外借的语料空间扩大一个量级；WLA 母语词汇持续增长 |
| **F66** | tasks_v2 四 slug 探测全 567 | unibot.unitree.com/tasks_v2/{…}/info.json（curl） | F59 维持：官网任务页 0/32 可达 |
| **F67** | **image_resize 条款实锤客户端图像预处理显式合法**：客户端按键指定 [height,width]，未列出/空 {} 保持原生分辨率；OBSERVATION_SPEC 4×(480,640,3)+7 本体+language 无 audio（diff 复核） | README §2/§115–129 + example_env.py:14–27（curl raw） | F56/F57 维持；C24 裁剪注入与 image_resize 同类（政策上仍 B7 披露+A/B） |
| **F68** | **任务指令在数据集内且自带改写**：LeRobot v3.0 meta/tasks.parquet，task_index+task 两列，task 以 @ 分隔多条改写（HangCup 实读 5 条：'Hang the cup on the marked spot on the cup rack.@…'）；meta 结构=episodes/+info.json/stats.json/tasks.parquet | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/tasks.parquet （HF resolve + pyarrow 实读） | R291 语言侧补齐：32 任务指令/改写全集离线可得；C20/C24 的 prompt 从「猜」变「读」 |
| **F69** | Bing 检索外链 0（JS 挑战） | bing.com/search 实测（curl） | F61 维持：第三方覆盖为零 |
| **文献锚** | 全部经 arXiv API 实时核验（含两处记忆编号纠错）：2612.23524（位置记忆：位置互换 400/400 全败、90.8% route replay、补救=位置词输入）；2612.08887（DemoShift-Bench 五轴偏移）；2501.15830（SpatialVLA：Ego3D+自适应动作网格）；2312.08344（FoundationPose model-free 少参考图注册）；2212.06870（MegaPose 需 CAD）；2603.12193（SaPaVe 主动感知）；2612.12668（RAEM）/2612.06747（DrillMem）/2612.05625（触觉记忆检索：微调不足数量级）；2611.40282（WorldAug）；2612.16879（ICIL 物体/位置线索分离）；2408.00714（SAM 2）；2303.05499（Grounding DINO；1.5 edge=2405.10300）；2406.09246（OpenVLA）；2503.14734（GR00T N1 双系统）；2312.14132（DUSt3R）；2503.01206（Action Tokenizer in ICIL） | export.arxiv.org/api/query（https，curl ×6 批次） | C24/C25/C26 的证据与先例；编号以 API 返回为准 |
| 旧账 | F55→F62、F58/F59、F34、R291 等复核维持；RTC/SpecAugment/CFG 等旧锚不变 | 见 23.0 | 旧账维持 |

> **头部方案瓶颈演绎（仍无榜单可依，明确标注为推断）**：三瓶颈假设维持——①接触末段完成率；②干扰剧本连锁失败；③N 端口服务事故。本轮新增演绎第四瓶颈：**④泛化场景接地失败**（2612.23524 证明同族失败在外部基准是系统性的：记路线不定位）。C24 直攻④（连带②），C25 给④供未见物品先验，C26 把④的修复训练进策略。

---

### 24.1 C24 GroundLoc：显式空间接地层「光学防抖」（I181 / 定义 94）

**定义 94（接地层）**：服务端常驻的感知旁路（与策略推理进程隔离、异步），三模块——①开放词表检测（GroundingDINO 系，1 Hz，双高机位）：prompt=该任务 tasks.parquet 改写指令的名词短语（离线抽取，F68）+在线整句兜底；②高频跟踪（SAM 2，5–10 Hz，事件触发 wrist 相机）：首次稳定检测初始化 mask，帧间跟踪；③少样本注册（FoundationPose model-free 精神，2312.08344）：首见参考裁剪入册，帧间 2D/6D 对齐，无 CAD。输出三级：监控事件 / 预处理裁剪 / C26 tokens。

- **动机**：I181 位置记忆假说——2612.23524 实锤同族失败（位置互换 400/400 全败、90.8% route replay），考场五类泛化中四类是 where 失败；F67 image_resize 条款给预处理级注入开协议之门；F68 指令改写全集零成本供 prompt。
- **与现有方案的差异**：相对 2612.23524——它靠操作员单点标记，我们靠开放词表检测自动获得目标（考场无操作员标记通道）；相对 SpatialVLA——不改基座、以旁路+注入实现显式空间表征（可与 C21 试镜兼容任何锚）；相对 C14 意图通道——手部入侵检测是其中一路输出而非全部；相对 C20 任务识别——检测证据是其第四票而非独立决策者。
- **技术可行性**：高（检测/跟踪/注册均有开源实现；全部为旁路，动作路径零改动；监控级先行零风险）。
- **所需资源**：1×GPU（检测 ~0.1s/帧@1Hz + SAM2 ~15ms/帧@5Hz；显存预算与 WLA 11.9GB 并账入 C5）；CPU 渲染验证；无真机（监控级）。
- **落地步骤**：①tasks.parquet 32 任务 prompt 抽取脚本→②监控级上线（事件接 C9/C14/C3/C20）→③E353 定位命中率+E354 跟踪时延→④预处理裁剪实现+E352 孪生 A/B（通过才开，默认关）→⑤C26 token 训练（P2 期）。
- **风险**：R296 裁剪分布偏移（保守 zoom≤1.5×+E352 门+真机金丝雀 A/B+回退全幅）；R297 错误接地（检测-跟踪-FSM 三方一致才裁剪，不一致→不裁+告警事件）；R298 时延挤占（异步低频，动作路径零改动，E354 入 C11 表）；R300 预处理披露（B7 新条：全部裁剪参数入 ledger）。

### 24.2 C25 CaseMem：案例记忆与少样本注册（I182 / 定义 95）

**定义 95（案例记忆）**：P1 末段库升格为检索记忆——键=DINOv2 目标裁剪嵌入 × 语言短语（tasks.parquet 改写）× 任务 slug（F64）；值=韵律 Π（C22）、末段轨迹（C19）、夹爪开口统计、抓取方位直方图、首见参考裁剪（C24 注册用）；查询=当前 episode 的注册目标→top-k 案例→借先验（零梯度）。少样本语义：未见物体=用注册裁剪查最近邻案例，借其 Π/开口/方位先验——「注册一次、匹配一生」。

- **动机**：I182——FoundationPose model-free 证明测试时少参考图足以锚定新物体（2312.08344）；2612.05625 证明「微调不足时检索借先验」数量级正确（几十条演示差预训练分布数量级）；RAEM/DrillMem（2612.12668/2612.06747）显示检索记忆是 2026-12 的活跃方向；F65 语料地图（478 数据集/213 WBT_SMPL）提供海量出借人；C19/C22 的产物天然成为可借先验。
- **与现有方案的差异**：相对 P1 末段库——从单一末段轨迹库升级为多值记忆（韵律/开口/方位/参考裁剪一并索引）；相对 RAEM——其为长时程层级 VLA 的关键帧记忆（服务高层决策），我们是跨任务操作先验记忆（服务参数借用），粒度不同；相对微调——零梯度、即时、可审计（每条先验有演示出处，B7 合规）。
- **技术可行性**：高（嵌入+ANN 检索工程；离线建库可验）。
- **所需资源**：CPU/GPU 轻量（DINOv2-S 裁剪嵌入）；存储 <2GB；无真机。
- **落地步骤**：①32 任务嵌入库构建（F64 列索引）→②E356 检索质量→③借先验管线（Π/开口/方位→C22/C3/C16）→④未见物体端到端演练（E356b）→⑤与 C24 注册模板共享存储。
- **风险**：R301 检索错配（借错任务先验→top-k 一致性校验+任务 slug 硬过滤+置信门）；存储与索引膨胀（按任务相似度选样，不全量拉取——F65 剪枝原则）。

### 24.3 C26 GroundTokens：接地条件的训练注入（I183 / 定义 96）

**定义 96（定位 token）**：训练期适配器——loc_embed(MLP) 将 box(x,y,w,h 归一化)+置信度+类别嵌入投影为 k=4 个虚拟 token，拼接在语言 token 之后进入 WLA-1.0-Base 主干（QwenMMDiT，主干冻结+LoRA+新投影，PEFT 自定义模块）；推理时由 C24 实时填充，定位失败→可学习「无目标」token（消融安全）。

- **动机**：I183——2612.23524 用位置词输入、SpatialVLA 用 Ego3D 编码均证明显式空间注入有效；C24 的②预处理级不改权重、表达上限低，③token 级让注意力直接条件于目标位置；与 P2 LoRA、C18 一致性正则、C22 增广同管线（E358 联合消融）。
- **与现有方案的差异**：相对 SpatialVLA——其改基座（Ego3D 进输入编码+动作网格重设计），我们只加旁路 token（兼容 C21 试镜任何锚、退路完整：去 token 即回 C21 基线）；相对 2612.23524——其位置词是文本化方向词，我们是连续几何 token，信息不损失；相对 C18/C22——同一训练管线新增一种条件输入而非新损失。
- **技术可行性**：中-高（PEFT 自定义模块成熟；风险在分布偏移——新 token 从零学起，须 E358 消融把关）。
- **所需资源**：并入 P2 训练（4×A100×1 天，+0.3 天）；WLA config/DiT 主干结构已核（F60）。
- **落地步骤**：①loc_embed 实现+「无目标」token 注册→②E358 消融（+tokens vs +LoRA only，位置互换代理散度+指令依从 E347 口径）→③通过则与 C18/C22 联合训练→④推理接 C24 实时框→⑤真机金丝雀配对 A/B。
- **风险**：注意力稀释（k≤4+门控融合）；训练-推理框分布不一致（训练时框=教师检测器输出并加噪；推理时同一检测器）；过拟合教师框（框 dropout p=0.2，退化为无目标 token）。

### 24.4 继承机制（U43 → U44 逐条）

| 机制 | U44 决定 | 关键变更 |
|---|---|---|
| C1 TwinStack | 维持四层两轴 | 孪生算子第五复用=E352 接地裁剪 A/B 扰动算子 |
| C2 SkillVocab | +接地词条 | 技能词条附目标框统计（尺寸/方位先验，接 C25） |
| C3 SkillSeq FSM | +1 挂点 | 相位门确认事件（C24 监控级：wrist 检出目标才进接触相位） |
| C4 SkillFactor | 维持 | SpecAugment/CFG 增广沿 C22 |
| C5 EvalBudget | +感知预算 | 检测/跟踪模型显存与时延并账；WLA 11.9GB 不变 |
| C6 TwinLedger | +预处理记录 | 裁剪参数/回退事件入 ledger（B7 新条） |
| C7 RealForensics | 维持 | 仅自家数据 |
| C8 OpenKit-Twin | +1 开源件 | 接地-跟踪-注册小件（Apache-2.0） |
| C9 AnomalySpec | 异常源+1 | **第六异常源=接地事件**（框跳变/置信塌陷/跟踪丢失/手入侵）；双门维持 |
| C10 AnomalyTwin | 第五复用 | E352 A/B 扰动算子 |
| C11 FleetTwin | 第 7 表 | 感知模块时延表（检测 1Hz/跟踪 5Hz/注册事件驱动） |
| B7 AntiGaming | +1 条 | 全部裁剪/预处理参数入 ledger；禁止用预处理伪造或掩盖任务事实（不得遮挡已检出的手） |
| C12 NeedsMatrix | 场景拆分 | 短板列按五类泛化场景拆分（F64 列索引） |
| C13 ProtoChain | +证据通道 | 注册模板=视觉+语言双键原型；时间盒/击杀条件沿 U40 |
| C14 IntentFace | 升级 | 手部入侵检测（C24 输出）替代纯视觉副语言推断；韵律带外通道保留 |
| C15 RewardForge | 维持 | 谓词仅真机/评测端；进度代理可借 C25 末段键 |
| C16 KinemoGuard | 维持 | 在线速度门与韵律带合流不变 |
| C17 PostureReach | 维持 | lower_body[15] 信号前置不变 |
| C18 ConsisRole | 并管 | 与 C26 同管线联合消融（E358） |
| C19 DexEndgame | 先验化 | 末段轨迹入 C25 可借先验 |
| C20 OmniSelf | +第四票 | 检测证据入任务识别投票；改写全集离线标定（F68） |
| C21 OpenCasting | 列索引补全 | 候选池+SpatialVLA（显式空间表征代表）；WLA 锚不变 |
| C22 ProsodyMotion | 先验化 | 韵律 Π 入 C25 可借先验 |
| C23 SeamDrive | 维持 | 时间轴工程；与 C24 空间轴正交 |
| 新增 | C24 GroundLoc、C25 CaseMem、C26 GroundTokens | 定义 94–96、洞察 I181–I183 |

### 24.5 创新点清单（C1–C26 按四维度归位）

- **数据维度**：32 任务指令改写全集（F68/C24 prompt 源）；F65 语料地图（478 数据集按任务相似度选样，不全量）；案例记忆嵌入库（C25）；（仅记录：WorldAug 式物理随机化，2611.40282）。
- **模型架构维度**：WLA-1.0-Base 锚+外部竞标（C21，+SpatialVLA 入池）；**VLA+显式接地旁路**（C24 监控级）与**定位 token 条件化**（C26）=「判别小头+生成主干」路线的空间扩展；检索记忆（C25，RAEM 线）；π0/RDT/SmolVLA/GR00T 候选池沿旧锚。
- **训练策略维度**：P2 LoRA+C18 一致性正则+C22 SpecAugment/CFG+C26 定位 token——同管线联合消融（E358/E346/E347）；演示质量加权（C15-T0）。
- **接口工程维度**：image_resize 合法性确认（F67）+三级注入（C24 监控/预处理/训练）；tasks.parquet→prompt 管线（F68）；块缝三件套+缝谱监测（C23）；54 维→评测键适配（C21）；N 端口多进程（F23–F26）。

### 24.6 关键伪代码

**C24 接地旁路（监控级先行，预处理级 A/B 后开）**

```text
# 服务端常驻旁路（与策略进程隔离，异步，动作路径零改动）
prompts[task] = parse_noun_phrases(tasks_parquet[task].rewrites)   # F68：离线抽取
while True:
    img_hi = latest(cam_left_high, cam_right_high)                  # 480x640（F56）
    if now - last_det > 1.0:                                        # ①检测 1Hz
        dets = grounding_dino(img_hi, prompts[task] or lang_instr)  # 整句兜底
        if stable(dets, k=3): target = best(dets); sam2.init(img_hi, target.mask)
        register_reference(target.crop) if target else None         # ③少样本注册
    else:                                                           # ②跟踪 5Hz
        target, iou = sam2.track(latest_hi())
        if iou < tau_low: target=None; event(track_lost)            # C9 第六源
    hands = hand_detect(img_hi)                                     # 手部入侵 → C14
    events = diff(target.box)                                       # 框跳变/置信塌陷 → C9/C14
    vote4(task_id | events | hands)                                 # C20 第四票
    if crop_gate_3way(target, tracker, fsm_phase):                  # R297：三方一致
        imgs = crop_zoom(imgs_all, target.box, zoom<=1.5, margin)   # 预处理级（默认关）
        ledger.log(crop_params)                                     # B7：全程披露
    # else: 原图直通（image_resize 条款同权，F67）
```

**C25 案例记忆（注册→检索→借先验，零梯度）**

```text
# 建库（离线，F64 列索引）
for task in tasks32:
    for ep in demos[task].heldout_unused:
        emb = dino(crop(ep.target))                                 # DINOv2-S
        DB[key=(emb, rewrites[task], task)].append(
            {Pi: prosody(ep), endseg: ep[-6:], grip: open_stats(ep),
             orient: grasp_hist(ep), ref: crop(ep.first_stable)})
# 查询（在线，未见物体）
q = dino(register_reference.crop)
hits = ANN(q, filter=slug_consistent)                               # R301：slug 硬过滤+top-k 一致
Pi_tau, g0, orient0 = hits[0].Pi, hits[0].grip.q50, hits[0].orient.mode   # 借 C22/C3/C16 先验
assert provenance(hits[0]) in ledger                                # B7：出处可审计
```

**C26 定位 token（训练+推理）**

```text
# 训练（P2 管线：主干冻结 + LoRA + 新投影）
loc_tok = loc_embed(MLP)([x,y,w,h,conf] ++ cls_emb)                 # k=4 虚拟 token
tokens = [lang_tokens, loc_tok, noop_tok if target is None]         # noop=可学习「无目标」
loss = bc(pi(o_with_tokens, lang), a) + lam*L_cons(o1,o2)           # C18 同管
     （框 dropout p=0.2 → noop，防过拟合教师框）
# 推理
tok = loc_embed(target.box) if target else noop_tok                 # C24 实时填充
chunk = wla(obs, lang, tok) -> seam_smooth(C23) -> prosody_retiming(C22) -> get_action
```

### 24.7 实验设计（E352–E358；E317–E351 沿 U39–U43 口径）

| 门 | 指标 | 阈值（初值，真机校准后修订） |
|---|---|---|
| E352 接地裁剪 A/B（孪生第五复用） | twin edits（干扰物/背景/2D 位置偏移代理）下开环动作散度，with/without crop；无扰动回放谓词判定 | 有扰动散度 ↓≥20%；无扰动判定 0 变化；不达标⇒预处理级保持关闭 |
| E353 开放词表定位命中率 | 32 任务×tasks.parquet 指令×留出帧；SAM2 伪 GT+人工抽检 50 帧/任务 | top-1 IoU≥0.5 率 ≥80%（top-3 ≥90%）；不达标⇒仅监控级 |
| E354 跟踪稳定性与时延 | 注册后 30s mask-IoU 保持度；检测/跟踪 GPU 时延与显存 | 5Hz 下时延 ≤20ms/帧；mask-IoU 保持 ≥0.7；入 C11 第 7 表 |
| E355 手部入侵检测 | 合成手部叠加+干扰剧本回放的 PR-AUC | ≥0.85；接 C14 事件通道 |
| E356 案例检索质量 | 留出 episode 查询 top-1 同任务率；未见物体借用先验的韵律/开口匹配度 | top-1 ≥90%；借出先验带内率 ≥90%（E348 口径） |
| E357 少样本注册精度 | 合成视角/光照变换下 2D 对齐误差；注册耗时 | 对齐误差 ≤8px 中位；注册 ≤1s（事件驱动可接受） |
| E358 GroundTokens 消融（P2 期） | 位置互换代理下动作散度（+tokens vs +LoRA only vs 纯 WLA）；指令依从（E347 口径）；无条件分支损失 | 散度 ↓≥15% vs LoRA only；条件损失 ≤2 分；不达标⇒去 token 回 C21 基线 |

### 24.8 风险登记（R296–R301）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R296 裁剪分布偏移（WLA 预训练视角失配） | 预处理级反伤性能 | 中-高 | 保守 zoom≤1.5×+保余量；E352 门+真机金丝雀 A/B；默认关、失败回退全幅 |
| R297 错误接地（检测错目标/相似干扰物） | 事件误报/裁剪错焦点 | 中 | 检测-跟踪-FSM 三方一致才裁剪；不一致→不裁+告警事件入 C9 |
| R298 时延挤占 | 动作路径抖动 | 低 | 旁路异步（1Hz/5Hz）；动作路径零改动；E354 时延表入 C11 |
| R299 注册漂移（视角/光照渐变） | 跟踪丢失 | 中 | 置信门控重注册；相位边界 wrist 再捕获；丢失事件免费供给 C9/C14 |
| R300 预处理披露与反作弊 | 合规风险 | 低 | B7 新条：全部裁剪/回退参数入 ledger；禁止用预处理伪造或掩盖任务事实 |
| R301 检索错配/指令集合偏差（改写≠评测集） | 先验借错/接地失灵 | 中 | C25 slug 硬过滤+top-k 一致性；C24 开放词表在线整句兜底 |
| （残留）GrippingDINO/SAM2 显存与 N 端口并发峰值 | 服务事故③复发 | 低 | 模型量化/共享实例；C5 预算并账；E354 峰值压测 |

### 24.9 本轮可复算的实测结果（E-P5，2026-12-16）

| 编号 | 探针 | 结果 | 判定 |
|---|---|---|---|
| E-P5-1 | leaderboard/runs 复核 | 双页 HTTP 567（页面本身不可达） | F62；较上轮「Coming Soon」进一步恶化 |
| E-P5-2 | submission/unifolm-wla/world-model-action GitHub API | pushed_at 2026-08-21 / 2026-09-29(295★,Apache-2.0) / 2026-03-18(NOASSERTION) | F63；F60/R290 维持 |
| E-P5-3 | HF datasets/models API | 数据集 478、G1_Dex1 149、模型 8 个（名录同 F35/F60） | F65 |
| E-P5-4 | challenge collection 详情 | 32 items 全名录（HangCup/ArrangePlates/ArrangeTestTubes/ZipUp/ColorArrangement/Unlock/DisconnectEthernet/ConveyorSorting/FruitCollection/FoldTowel/OrganizeBookshelf/FruitSorting/SpellRobot/OrganizePencilCase/OrganizeStationery/StackBowls/StoreCups/OrganizeTools/PackDoll/PackBag/PackPhone/StoreEarphones/StorePaddle/PaperCupStacking/PickOutBatteries/ToolboxStorage/PlugCharger/SyringeWaterTransfer/PlugInEthernet/PlacePhotoFrame/RemovePinnedNote/PourOutMedicine），upd 2026-09-11 | F64 |
| E-P5-5 | WBT_SMPL V3.0 collection | 213 datasets（Brainco/Inspire/Dex1 多末端全身任务），upd 2026-12-12；G1_Dex1 collection=110 items，upd 2026-11-23 | F65 |
| E-P5-6 | tasks_v2 探测 ×4 | pour_out_medicine/conveyor_sorting/plug_in_ethernet/pick_up_banana 全 567 | F66 |
| E-P5-7 | README/example_env diff 复核 | control_space/pivot/串行执行/image_resize 条款在位；OBSERVATION_SPEC 无 audio；image_resize=客户端预处理显式合法 | F67；F56/F57 维持 |
| E-P5-8 | HangCup meta 结构+tasks.parquet 实读 | meta/{episodes/,info.json,stats.json,tasks.parquet}；task 字段 @ 分隔 5 条改写；HangCup 1043 ep/fps 30 | F68 |
| E-P5-9 | Bing 检索 | 外链 0（JS 挑战） | F69 |
| E-P5-10 | arXiv API ×6 批次 | 全部锚点题名/日期核验；**纠正记忆错误**：SpatialVLA=2501.15830（非 2501.15868）、MegaPose=2212.06870（非 2207.13658）、DUSt3R=2312.14132（非 2312.12132）；GroundingDINO=2303.05499 | 文献锚可用；编号以 API 为准 |
| E-P5-11 | arXiv 摘要精读 ×6 | 2612.23524（400/400 全败、90.8% route replay、位置词补救）；2312.08344（model-free 少参考图）；2612.05625（微调不足数量级、检索补）；2612.08887（五轴偏移）；2612.12668/2611.40282（记忆/增广） | C24/C25/C26 证据落锚 |
| E-P5-12 | DiverseManip sim 数据集抽查 | v3.0/fps 30/525 ep/413k frames/Unitree_G1_Dex1 | F58 家族格式一致 |

### 24.10 资源与里程碑（修订 4 周计划 v2：接地层插入）

| 阶段 | 周 | 主要产出 | 算力（估） |
|---|---|---|---|
| W0 资产与地板 | 0–0.75 | slug↔数据集全索引（F64）；tasks.parquet 32 任务 prompt 抽取；E331/E330 沿旧；harness 骨架 | CPU |
| W0.5 试镜与接口 | 0.75–1 | E345 试镜（WLA 锚，+SpatialVLA 候选）；WLA 适配器；**C24 监控级上线（事件入 C9/C14/C20）** | 1×A100×0.5 天×5 |
| W1 感知验证 | 1–2 | E353/E354/E355/E357（命中率/时延/手部/注册）；E352 裁剪 A/B 决策；C25 建库+E356 | 1×A100×1 天 |
| W2 训练与条件化 | 2–2.75 | P2 LoRA+C18+C22 增广（沿 U43）；**C26 GroundTokens+E358 消融** | 4×A100×1.3 天 |
| W3 缝与整合 | 2.75–3.25 | C23 三件套+回放（沿 U43）；三级注入全链路（监控→裁剪[E352 通过才开]→token[E358 通过才开]）；P4 双端口 | 4×A100 |
| W4 真机轮 | 3.25–4 | 裁剪 on/off 配对金丝雀；token on/off 配对；缝对账（C6）；语义探针（E337） | 真机时段 |

- **存储**：状态 14.89 GB（F29）+WLA 11.9GB+感知模型（检测/跟踪 <2GB）+案例库/试镜产物 <2GB。
- **人力**：算法 1 人（接地/检索/token）+工程 1 人（旁路进程/预处理/适配器）+兼职 0.5 人（prompt 抽取/时段运营）。

### 24.11 本轮明确「不做」的事（剪枝记录）

1. **DUSt3R/VGGT 每帧全场景 3D 重建**：时延不可承受；只取 feed-forward 几何的匹配精神（C24 用检测+跟踪+注册替代）。
2. **MAML/元学习与评测期在线训练/测试时适配**：F46 整块串行消费无训练窗口；不稳定；梯度只留 P2。
3. **MegaPose/FoundationPose model-based 分支（CAD 依赖）**：挑战物体无 CAD；只走 model-free 注册（2312.08344 model-free 分支）。
4. **SaPaVe 式主动感知（相机控制）**：4 相机固定，平台锁定；只取感知-操作解耦思想。
5. **全量拉取 478/213 个新数据集**：存储/算力爆炸；按任务相似度选样（F65 剪枝原则）。
6. **WorldAug 式双机器人物理增广**：无硬件预算；仅记录为数据维度候选（2611.40282）。
7. **沿旧禁项**：执行端异步重叠（F46）、音频感知（F57）、从零训练 6B（F60）、硬件改装、reward_pack 离线打分（R291）、gated/NC 许可依赖（R290）、变长 chunk、在线双系差分（F48）、统计化妆、蒸馏他人评测内容、非 potential-based 塑形。

### 24.12 来源与检索记录（全部 2026-12-16）

| 信息 | 来源链接 | 用途 |
|---|---|---|
| 榜单/runs 567 | https://unibot.unitree.com/leaderboard.html ；/runs.html（curl） | F62 |
| README/example_env 复核（image_resize/OBSERVATION_SPEC） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md ；…/example/example_env.py（curl raw） | F67；F56/F57 |
| challenge collection 32 名录 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 （curl） | F64 |
| 语料地图（478/149/110/213） | https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000 ；https://huggingface.co/api/collections?owner=unitreerobotics ；…/unifolm-wbt-smpl-dataset-v30-…（curl） | F65 |
| tasks.parquet 指令实读 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/tasks.parquet （curl+pyarrow） | F68 |
| 任务 slug 探测 ×4 | https://unibot.unitree.com/tasks_v2/{…}/info.json（curl） | F66 |
| GitHub API ×3 | api.github.com/repos/unitreerobotics/{unibot_submission,unifolm-wla,unifolm-world-model-action}（curl） | F63 |
| 位置记忆/接地证据 | https://arxiv.org/abs/2612.23524 ；https://arxiv.org/abs/2501.15830 ；https://arxiv.org/abs/2603.12193（export.arxiv.org API 核验） | I181/C24/C26 |
| 少样本注册/检索记忆 | https://arxiv.org/abs/2312.08344 ；https://arxiv.org/abs/2212.06870 ；https://arxiv.org/abs/2612.12668 ；https://arxiv.org/abs/2612.06747 ；https://arxiv.org/abs/2612.05625 | I182/C25 |
| 评测轴/增广/ICIL | https://arxiv.org/abs/2612.08887 ；https://arxiv.org/abs/2611.40282 ；https://arxiv.org/abs/2612.16879 ；https://arxiv.org/abs/2503.01206 | I181/C25 |
| 工具锚 | https://arxiv.org/abs/2408.00714 （SAM 2）；https://arxiv.org/abs/2303.05499 （Grounding DINO）；https://arxiv.org/abs/2405.10300 （1.5 edge）；https://arxiv.org/abs/2406.09246 ；https://arxiv.org/abs/2503.14734 ；https://arxiv.org/abs/2312.14132 （DUSt3R，仅记录） | C24 工具链 |
| Bing 检索 | bing.com/search 实测（curl，外链 0） | F69 |
| 检索方法记录 | export.arxiv.org 直连 http 失败，https+curl 成功；HF collections API 须用 owner= 参数；parquet 无 pandas 需 pyarrow 直读 | 核验通道记录 |

---

**最值得押注（一句话）**：**C24 GroundLoc 监控级先行+E352 门控的裁剪 A/B**——arXiv:2612.23524 实锤「VLA 记路线不定位」是系统性失败模式（位置互换 400/400 全败、90.8% route replay），本考场五类泛化中四类正是 where 失败；接地层以 F68 指令改写全集零成本供 prompt、以 F67 image_resize 条款合法注入、监控级零风险先行、预处理级离线可验（孪生第五复用）、训练级（C26）退路完整（去 token 即回 C21 基线）——证据最硬、接口最合法、一周可落地，并与 C25 案例记忆、C22/C23 时间轴工程零成本搭车。
<!-- ARTIFACT:END -->


