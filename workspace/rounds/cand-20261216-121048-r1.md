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
# 想法区 · U42 ConsisRole × DexEndgame × OmniSelf（灵感词：角色一致性 / 通用机器人 / 灵巧操作）

> 灵感驱动研究循环 · 新循环第 6 轮（2026-12-16）· 承接 U41 RewardForge × KinemoGuard × PostureReach（本轮身份：参赛策略研究员；任务提示标「第 1 轮」，按状态文件顺延编号为 U42 / 第 6 轮）

## 一、本轮先核事实：T_a 被接口锁成全局常量、评测端免费送 30Hz 历史、双系差分在线不可得、32 任务词汇表冻结

**F45 · 榜单/runs 连续五轮 Coming Soon。** leaderboard.html 与 runs.html 表体仍「即将发布 Coming Soon」，「按平均成功率与步骤分综合排序」文案不变（2026-12-16，webfetch）。⇒ 「榜首 <30%」连续五轮不可核实，头部瓶颈维持演绎；押注继续与该数字无关。

**F46（本轮最重要）· action_chunk_size 是 metadata 里一次性声明的静态常量。** README §1/§3 复读：T_a（int ≥1）在 metadata 声明，是「every action array returned by get_action」的领先时间轴长度；example_env.py:164 `step()` 强制校验每个动作键形状恰为 `(T_a, *spec)`，不符即 ACTION REJECTED；run_client.py 的循环 = get_action→step 串行，一块消费完才取下一块（2026-12-16，curl raw）。⇒ ①**「变长 chunk」路线被接口判死**（U41 风险 R282 落地为事实，记入剪枝）；②T_a 的全局选择成为真优化问题：重规划频率 f_rep=30/T_a Hz 固定，过大=开环 commitment 太长（T_a=32≈1.07 s），过小=调用次数×每次时延的空转成本；③chunk **内容**仍完全自由——速度剖面塑形合法且不改路径。

**F47 · 评测循环与指令样式可见。** run_client.py:逐块 get_action 并记录每次调用时延（mean/min/max，与 §6 可信度遥测同源）；example_env.py:49 DEFAULT_LANGUAGE=`"move the block to the target position."`——英文祈使句+句号的模板样式；README 明写 `observation.language` 是「current episode's task instruction, unchanged throughout」。⇒ 每回合任务指令是**免费的任务身份锚**，且跨调用不变——解析一次用整回合（C20）。

**F48（修正 U41）· 评测 obs 只有 base 系 EE，数据集才有双系。** README obs 目录与 example_env.py OBSERVATION_SPEC 实锤：EE 仅 left/right_ee_pose_gripper_base；数据集 state 含双系（F38）。⇒ **在线双坐标系差分不可得**：U41 C16-4/C17 的差分信号降级为离线分析工具；在线姿态需求信号改用 lower_body[15]（obs 目录在列）。

**F49（本轮第二重要）· obs_delta_indices = 评测端免费 30Hz 本体历史。** README §2：声明键才传输，值=帧偏移列表（≤0、严格递增），评测端按控制率滚动缓冲、历史不足用首帧填充；任何键（含图像）都可栈；example_env.py:107–112 对「末位偏移≠0」发警告。⇒ **速度/加速度/夹爪事件可在线以 30Hz 免费获得**——客户端跨调用自存历史每 T_a 帧才有 1 个采样点（有洞），声明式栈是唯一无损通道；这是相位检测（C19）与在线速度门（C16）的接口级杠杆，声明即得、零训练。

**F50 · 任务 JSON 新样本 T30 remove_pinned_note；公开 JSON 仅 7/32。** score_steps=拔出所有工字钉入盒 50 分+标签纸入盒 50 分（中等难度）；human_1_note=「把把黄色钉子移到中间」、human_4_note=「把绿色钉子向下移动」——**双剧本皆为部件位移型，且 human_4 也在任务中段**（U41「编号≠阶段」修正再证实，新增类型「部件位移」）；新增 404：hang_cup、pick_out_batteries、arrange_plates、store_cups、stack_bowls。⇒ slug 索引缺失比 U41 更甚，冻结仍需逐个探测。

**F51 · 32 数据集全名单冻结（=32 任务词汇表）。** HF collection API 全量：HangCup / ArrangePlates / ArrangeTestTubes / ZipUp / ColorArrangement / Unlock / DisconnectEthernet / ConveyorSorting / FruitCollection / FoldTowel / OrganizeBookshelf / FruitSorting / SpellRobot / OrganizePencilCase / OrganizeStationery / StackBowls / StoreCups / OrganizeTools / PackDoll / PackBag / PackPhone / StoreEarphones / StorePaddle / PaperCupStacking / PickOutBatteries / ToolboxStorage / PlugCharger / SyringeWaterTransfer / PlugInEthernet / PlacePhotoFrame / RemovePinnedNote / PourOutMedicine；单集 969–1533 ep、30 fps、4×640×480 AV1。⇒ **任务识别头的标签空间=32，零标注**（数据集按任务分仓）；PourOutMedicine / ConveyorSorting 数据集在而站点 JSON 404——站点与数据集命名不完全对齐。

**F52 · PlugCharger parquet 行级特征实锤。** datasets-server first-rows：parquet **无 language 列**，只有 task_index（语言语料需从评测端下发与任务页文案冻结）；**action.pivot 首帧即非零** [0,0,−0,0,0.15,0,0.74] 且 base_command=[0,0,−0,0.74]——pivot[6] 与 base_command[3] 同值 0.74（疑似高度/躯干耦合，语义待 E332/E333）；gripper_controls=[10,0,10,0] 为数据集专用，评测动作是 left/right_gripper 各 [1]。

**F53 · web_policy 库细节。** websocket max_size=None（无消息大小上限）、ping 关闭、每端口在调用线程单 serve（2026-12-16，curl raw）。⇒ 大 obs 载荷（4 相机 native ≈3.7 MB/帧组）不撞库上限；慢推理只阻塞本端口；N 端口并发仍靠多进程（F23–F26 维持）。

**F54 · 外部搜索仍无第三方覆盖。** Bing 中文（「UniBot 宇树 世界挑战赛 G1」）与英文（「UniBot Unitree G1 challenge generalist」）查询实测全部返回无关结果（Microsoft/Shotcut 噪音）；DDG 此前被拦。⇒ 社区方案分析通道为零，头部瓶颈继续演绎。

**旧账复核（2026-12-16）**：submission 仓库 pushed_at 仍 2026-08-21、树 9 文件（README×2 / example×4 / policy×2 / requirements）未变 ⇒ F23–F26/F39 免重取；HF 8 模型不变（F35）；32 数据集 collection 不变（F20）；challenges 页七步参赛流程不变（F36）；curl 官网仍 JS 挑战（F34），raw.githubusercontent / HF API / datasets-server 的 curl 直连畅通。

---

**直觉驱动**：这三个词像从文生视频片场里飘出来的——「角色一致性」管同一角色跨镜头不崩人设，「通用机器人」是片场里什么戏都能接的演员，「灵巧操作」是特写镜头里的手部戏。但把片场换成本届考场就全通了：32 个任务是一部 32 集连续剧，**同一个 G1 要在 32 个片场里演出同一个「角色」**——背景换了（背景泛化轴）、片场闯进路人（干扰物/人为干扰）、道具换了（未见物品），观众（评测器）仍应看到同一个稳定发挥的演员；而特写镜头——接触末段——是全剧最贵的镜头：插入、扣合、拉链、拔钉，得分大头全在这一段。

- **角色一致性**：拆两层。行为层：官方泛化轴里「背景/干扰物」在语义上不该改变正确动作——策略对这些**无关轴的散度**（角色漂移）既是泛化能力的直接度量，也是可显式优化的训练信号（孪生算子造「同角色不同皮」配对样本，动作标签不变）。推理层：同一批 K 采样的离散度就是免费的自一致性信号——LLM 用它选答案（arXiv:2203.11171），我们用它触发保守降级。
- **通用机器人**：通才与专才的差别不在参数量，在**自知**——知道自己是谁（任务 τ）、演到哪一场（阶段 φ）、对手戏在哪只手（分工 β）。评测端每回合下发英文任务指令（F47），任务身份有免费锚；阶段有 score_steps 弱标签；分工可从演示几何提取。三信号一致=按剧本走；分歧=忘词=保守降级。
- **灵巧操作**：G1 是 1-DoF 夹爪，「灵巧」不在手的自由度，在**末段管理**。F46 把 T_a 锁成全局常量——重规划频率固定——唯一自由度是**空间重规划密度**：末段按演示减速，让同样频率的重规划落在更短的空间距离上；自由段全速走不浪费预算。ACT 的老问题（误差随开环复合，arXiv:2304.13705）在固定 T_a 约束下的最优解不是加长 chunk，而是把重规划密度按相位重新分配。

**核心洞察（三点）**：

**其一（I175 · 不变性工程）：泛化轴天然二分——该适应的轴与该不变的轴。** 位置/未见物品要求行为改变；背景/干扰物/人为干扰的语义无关部分要求行为不变。当前 BC 训练对后者零约束，行为漂移直接变成成功率方差。U39 的孪生算子获得第三次复用：评测（U39）→奖励关联（U41）→**一致性正则的配对样本源**（本轮）：同一演示、算子只动无关轴、动作标签不变，表征一致性损失把「同角色」写进梯度。推理端同一次 K 采样前向的离散度（P6 已在算）升级为不确定性信号，驱动保守降级——零额外成本。

**其二（I176 · 自知工程）：通才模型赛道比的不是谁更大，是谁更清楚「我是谁、在哪一步」。** 三方独立信号投票：①obs.language 解析（免费、整回合常量）；②检索最近邻（P1 复用）；③32 类任务识别头（数据集=零标注标签，孪生增广防背景过拟合）。一致→在线选择 reward_pack 谓词（C15 从提交时静态变运行时在线）、切换末段检索库、按任务调效用表；分歧→保守降级并给 C9 当第四异常源。「通才」从口号变成可测量的量：E341 一致率。

**其三（I177 · 末段经济学）：T_a 全局常量的世界里，相位是唯一的自由度。** 重规划频率 f_rep=30/T_a 固定，空间重规划密度 ρ=f_rep/v(s)——v 是当前速度。演示者本来就在接触末段减速（人手插插头也是），所以**按演示分相位速度剖面重定时**（路径不变、纯时间重参数化）既贴合演示分布（B7 合规）又把重规划密度自动集中到 40 分里程碑所在的最脆弱段。配套：末段 chunk 检索库单列索引、P6 重排序只在重规划步∧高价值相位启用。T_a 的全局值用本地 run_client 扫描曲线（E344）定，真机金丝雀校准。

**联系 U41（只深化与修剪，不推倒重来）**：
- C10 AnomalyTwin → 算子第三复用=一致性正则配对样本；剧本类型学+「部件位移」（F50）。
- C9 AnomalySpec → 异常源+1：三方角色分歧（C20）；「合法∧可行」双门维持。
- P6 / E334 进度头 → K 离散度输出复用（C18）；相位签名共享特征（C19）；任务识别头共享 trunk（C20）。
- P1 检索 → 末段 chunk 库专化（C19）；投票信号（C20）。
- C15 RewardForge → 谓词选择从提交时静态变运行时在线（C20 驱动）；R280 金丝雀对账维持。
- C16 KinemoGuard → EE 双系差分降级为离线工具（F48）；在线速度门改用声明式历史（F49）。
- C17 PostureReach → 在线信号改 lower_body[15]（F48）；A/B 案决策维持，E332/E333 前置不变。
- C13 ProtoChain → +P8（T_a 扫描探针）、P9（一致性正则消融），时间盒与击杀条件沿 U40。
- C11 FleetTwin → 第 5 表=角色漂移表；T_a-时延曲线与调用间隔分布入表。
- B7 AntiGaming → +1 条：速度剖面必须出自演示统计并记录出处，禁止与演示无关的人为均匀减速（防「为分而抖」的减速变体）。
- 新增 C18 ConsisRole、C19 DexEndgame、C20 OmniSelf；定义 88–90、洞察 I175–I177。

**剪枝**：①变长/自适应 chunk 长度（F46 接口判死）；②在线双坐标系 EE 差分（F48）；③字面角色一致性=机器人形象/外观一致性（伪命题）；④五指灵巧手/触觉阵列硬件路线（平台 1-DoF 夹爪、接口无通道）；⑤从零训练通才大模型（资源不可行+gated 资产）；⑥自建 language 生成数据（parquet 无 language 列，只做识别不做生成）；⑦沿旧禁项（表情识别本体、统计化妆、gated 依赖、模仿/蒸馏他人评测内容）。

**问题归纳（全部锚定本轮事实）**：
1. T_a 锁死（F46）⇒ 末段经济学 + T_a 扫描（E344），把不可变频率的收益做进密度。
2. 无关轴漂移无约束（I175）⇒ 一致性正则 + 漂移表（E339/E340）。
3. 任务身份免费锚在 obs.language（F47）⇒ 三方投票（E341）。
4. 30Hz 历史免费（F49）⇒ 零标签相位签名（E342）。
5. 得分大头在末段（F40/F50）⇒ 末段库 + 相位门控重排序（E343）。
6. 榜单仍空（F45）⇒ 继续押与数字无关的接口/数据/训练面工程。

**最值得押注（一句话）**：**C19 DexEndgame 的末段空间重规划密度**——在 T_a 被接口锁死的现实下，用演示一致的分相位减速把有限的重规划次数自动集中到 40 分里程碑所在的接触末段，配上零标签相位签名（E342）与末段检索库，一周内可纯离线验证（E343），零真机、零训练、完全贴演示分布。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 22. UniBot-V1 参赛创新点清单（U42 ConsisRole × DexEndgame × OmniSelf · 角色一致性 × 通用机器人 × 灵巧操作）

**轮次定位**：U42 = 新循环第 6 轮（2026-12-16）。U41 把官方明牌奖励编译成资产（C15）、把全身通道当零标签先验（C16/C17）；本轮两个接口硬事实改写了棋盘：**T_a 被锁成全局常量**（F46）、**评测端免费送 30Hz 历史栈**（F49）、**双系 EE 只有离线有**（F48）。总纲一句话：**不变性当正则、自知当路由、末段当经济。**

---

### 22.0 事实核验台账（本轮检索日期均为 2026-12-16）

| # | 核实事实 | 来源 | 对方案的影响 |
|---|---|---|---|
| **F45** | 排行榜/运行记录仍 Coming Soon（第五轮复核，文案不变） | https://unibot.unitree.com/leaderboard.html ；/runs.html（webfetch） | 「榜首 <30%」不可核实；瓶颈维持演绎 |
| **F46** | `action_chunk_size`（T_a）为 metadata 一次性声明的静态 int ≥1；example_env.py:164 强制校验动作键形状恰为 `(T_a, *spec)`；run_client 串行消费整块再调 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md §1/§3 + example/example_env.py（curl raw） | **变长 chunk 判死**（R282 落地）；T_a 全局选择=真优化；chunk 内容（速度剖面）自由 |
| **F47** | run_client 逐块记录调用时延（mean/min/max）；DEFAULT_LANGUAGE=`"move the block to the target position."`；`observation.language` 为整回合任务指令、unchanged throughout | example/run_client.py:38–59、example_env.py:49、README §2（curl raw） | 指令=免费任务身份锚、解析一次用整回合（C20）；调用时延与 §6 遥测同源 |
| **F48** | 评测 obs 目录 EE 仅 left/right_ee_pose_gripper_base；数据集 state 含双系 EE（F38） | README §2 表 + example_env.py:14–27 OBSERVATION_SPEC | **在线双系差分不可得**（修正 U41 C16-4/C17）：降级离线工具；在线姿态信号改 lower_body[15] |
| **F49** | obs_delta_indices：声明键才传输；值=帧偏移列表（≤0、严格递增）；评测端按控制率滚动缓冲、历史不足补首帧；图像也可栈 | README §2 + example_env.py:80–112 | **免费 30Hz 本体历史**（速度/夹爪事件在线可算）；客户端自存历史每 T_a 帧 1 采样点（有洞） |
| **F50** | T30 remove_pinned_note：50/50（拔工字钉入盒+标签纸入盒，中等）；human_1=「把把黄色钉子移到中间」、human_4=「把绿色钉子向下移动」——双剧本皆部件位移型、human_4 在中段；新 404：hang_cup、pick_out_batteries、arrange_plates、store_cups、stack_bowls | https://unibot.unitree.com/tasks_v2/remove_pinned_note/info.json（webfetch）；其余 slug 同域探测 | 剧本类型学+「部件位移」；公开 JSON 仅 7/32，slug 索引缺失更甚（F41 强化） |
| **F51** | 32 数据集全名单（G1_Dex1_*）：HangCup/ArrangePlates/ArrangeTestTubes/ZipUp/ColorArrangement/Unlock/DisconnectEthernet/ConveyorSorting/FruitCollection/FoldTowel/OrganizeBookshelf/FruitSorting/SpellRobot/OrganizePencilCase/OrganizeStationery/StackBowls/StoreCups/OrganizeTools/PackDoll/PackBag/PackPhone/StoreEarphones/StorePaddle/PaperCupStacking/PickOutBatteries/ToolboxStorage/PlugCharger/SyringeWaterTransfer/PlugInEthernet/PlacePhotoFrame/RemovePinnedNote/PourOutMedicine；单集 969–1533 ep、30fps、4×640×480 AV1 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset（curl） | **任务识别头标签空间=32、零标注**；PourOutMedicine/ConveyorSorting 数据集在而站点 JSON 404 |
| **F52** | PlugCharger parquet 行级特征：**无 language 列**（仅 task_index）；action.pivot 首帧即非零 [0,0,−0,0,0.15,0,0.74] 且 base_command=[0,0,−0,0.74]（pivot[6] 与 base_command[3] 同值 0.74，疑似高度耦合）；gripper_controls=[10,0,10,0] 数据集专用 | https://datasets-server.huggingface.co/first-rows?dataset=unitreerobotics%2FG1_Dex1_PlugCharger&config=default&split=train（curl） | 语言语料冻结需走评测端/任务页；pivot 语义探针（E332/E333）继续前置 |
| **F53** | web_policy.py：websocket max_size=None、ping 关闭、每端口调用线程单 serve | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py（curl） | 大 obs 载荷不撞库上限；慢推理只阻塞本端口；N 端口并发靠多进程（F23–F26 维持） |
| **F54** | Bing 中英文查询实测全为无关结果（Microsoft/Shotcut 噪音）；DDG 此前被拦 | bing.com/search 实测（curl，2026-12-16） | 第三方覆盖为零；头部瓶颈继续演绎 |
| **文献锚** | ACT=arXiv:2304.13705（2023-04-23，误差随开环复合）；π0=arXiv:2410.24164（RSS 2025，通才 VLA/flow matching）；Self-Consistency=arXiv:2203.11171（ICLR 2023） | https://arxiv.org/abs/2304.13705 ；/abs/2410.24164 ；/abs/2203.11171（webfetch，全部在线核验） | C19/C20/C18 的文献锚；沿 F44 教训全引必核 |
| 旧账 | submission 仓库 pushed_at 2026-08-21、树 9 文件不变；HF 8 模型不变；collection 32 项不变；challenges 七步参赛流程不变；curl 官网仍 JS 挑战（F34） | GitHub API、HF API（curl）；challenges.html（webfetch） | F23–F26/F39/F35/F20/F36 免重取维持 |

> **头部方案瓶颈演绎（仍无榜单可依，明确标注为推断）**：三瓶颈假设不变——①接触末段完成率；②干扰剧本触发的崩溃式连锁失败；③N 端口服务事故。本轮 C19 主打①，C18/C20 给②提供不变性训练与分歧检测，U40 ProtoChain 主打③。

---

### 22.1 C18 ConsisRole：角色一致性工程（I175 / 定义 88）

**定义 88（角色漂移与自一致性）**：无关轴集 U={背景，干扰物，人为干扰的语义无关子事件}（官方泛化轴中「不应改变正确行为」的轴）。角色漂移 Drift(π)=E_{o, u∼U}[D(a\*(o), a\*(u∘o))]，D=chunk 端点欧氏位移均值；自一致性 Disp(o)=K 采样 chunk 的成对端点位移均值。设计目标：Drift 小，且 Disp 与失败概率显著正相关（E340 验证后才启用降级）。

- **动机**：官方 5 类泛化轴二分——位置/未见物品要求适应，背景/干扰物/人为干扰的无关部分要求不变；BC 对后者零约束，漂移直接变成成功率方差。孪生算子（U39 建）第三次复用：评测→奖励关联→**配对正则样本源**。
- **与现有方案的差异**：相对数据增广（配对样本+一致性损失，信号强于单侧增广，且动作标签天然不变）；相对蒙特卡洛/集成不确定性（Disp 复用 P6 的 K 批量前向，零额外推理成本）；相对外部 VLA 鲁棒性评测（做成在线降级触发器而非事后报告）。
- **技术可行性**：高（一致性正则=标准技术；表征级投影头，与 LoRA 兼容）。
- **所需资源**：训练并入 P2 LoRA 管线（4×A100×1 天）；推理零成本；孪生渲染 CPU/GPU 均可。
- **落地步骤**：①E340 漂移基线（先证有信号）→②E339 正则消融（λ∈{0.02,0.05,0.1}）→③角色漂移表入 FleetTwin（第 5 表）→④Disp 降级规则灰度（先记录后生效，R283 防压平）。
- **风险**：R283 一致性压平动作多模态（小 λ、只对无关轴对施加、多解任务单列监控）；孪生-真机域差（算子参数取自官方剧本库文案，非随手扰动）。

### 22.2 C19 DexEndgame：灵巧末段经济学（I177 / 定义 89）

**定义 89（空间重规划密度）**：重规划频率 f_rep=30/T_a（Hz，接口固定，F46）；空间密度 ρ(s)=f_rep/v(s)。末段经济学=在 v(s) 全程不越演示速度分位带（B7 合规）的前提下，令接触末段（目标物 5 cm 邻域+夹爪事件窗口）的 ρ ≥ 2×自由段。演示者本来就在末段减速——重定时只是把这一统计显式化。

- **动机**：得分大头在末段（F40：插入类 30/30/40、T16 20×5；F50：T30 50/50 双接触段）而末段恰是开环大 chunk 最脆弱处（ACT：误差随开环复合，arXiv:2304.13705）；F46 锁死 T_a 后频率不可变，密度只能靠 v 调。
- **与现有方案的差异**：相对 ACT 固定 chunk——密度视角+分相位剖面来自演示统计而非手工；相对力觉/触觉相位检测——零标签本体签名（F49 的 30Hz 免费历史）；相对「全程小 T_a 高频重规划」——自由段不浪费调用开销；变长 chunk 已被 F46 判死，本组件是该约束下的最优解。
- **技术可行性**：高（重定时=纯时间重参数化，路径不变，离线可验）。
- **所需资源**：演示相位速度统计 CPU；签名头与 E334 进度头共享 trunk（1×A100×0.5 天）；T_a 扫描用本地 run_client。
- **落地步骤**：①E344 T_a-时延曲线+真机调用间隔判别（顺序消费 vs 逐步）→②E342 相位签名（弱标签=score_steps 几何谓词）→③E343 离线重定时回放→④末段检索库建索引→⑤P6 相位门控（仅重规划步∧高价值相位）→真机金丝雀。
- **风险**：R285 相位误判振荡（滞回带+保守回退=演示中位速度）；R287 减速合规性（剖面出处记录、禁均匀减速）；「时间不扣分」假设未证（E337 语义探针补查时间条款）。

### 22.3 C20 OmniSelf：通才的自知（I176 / 定义 90）

**定义 90（角色三元组与三方一致）**：ρ=(τ 任务，φ 阶段，β 分工)。τ 的三源：语言解析 τ_l（obs.language，每回合常量，F47）、视觉任务头 τ_v（32 类，F51 零标注）、检索最近邻 τ_r（P1 复用）；一致度 A(τ)=1[三源同]；β=演示几何聚类（稳定手/操作手）。分歧（尤其 φ∈末段）→保守降级：末段库+重排序+短有效步，并上报 C9 第四异常源。

- **动机**：通才赛道=单 API 服务 32 任务，自知 (τ,φ,β) 是路由/异常/语义探针的公共底座；obs.language 免费且整回合不变（F47）；数据集按任务分仓=零标注标签空间（F51）。
- **与现有方案的差异**：相对把 language 塞进 VLA 黑箱——显式解析成结构化任务 ID，驱动 reward_pack 在线选择（C15 从提交时静态变运行时在线）、末段库切换（C19）、异常第四源（C9）；相对单源不确定性——三源交叉（与 U39 三源阈值框架同构扩展）；τ_v 头与 E334 进度头共享 trunk。
- **技术可行性**：高（英文祈使句模板样式，解析器简单；真指令格式待首时段实录）。
- **所需资源**：CPU+0.5×A100×0.5 天（任务头）；语料冻结=任务页中英文案+首时段评测端记录。
- **落地步骤**：①指令语料冻结→②解析器+任务头训练（孪生增广防背景过拟合）→③E341 一致率评测→④接入 C15/C19/C9 挂点→⑤三源全分歧的未知态保守策略。
- **风险**：R284 指令不可解析/非模板→降级双源（τ_v×τ_r）；R286 任务头背景过拟合→孪生增广+留出评测；指令与实际任务不符（记录进 ledger，不据此计分）。

### 22.4 继承机制（U41 → U42 逐条）

| 机制 | U42 决定 | 关键变更 |
|---|---|---|
| C1 TwinStack | 维持四层两轴 | L_A 评测集新增「部件位移」类型（F50） |
| C2 SkillVocab | 加「末段技能子词表」 | 插入/扣合/拔出段 chunk 单列索引（C19） |
| C3 SkillSeq FSM | +两个挂点 | 相位门控（C19）；三方分歧→保守降级（C20） |
| C4 SkillFactor | +一致性正则入口 | C18 表征损失并入 LoRA 训练目标 |
| C5 EvalBudget | +T_a 扫描门 | 预约时段前 E344 必须绿灯 |
| C6 TwinLedger | +调用间隔分布 | 真机判别「顺序消费 vs 逐步调用」歧义（F46 残留） |
| C7 RealForensics | 维持 | 仅自家数据；剧本命中统计照旧 |
| C8 OpenKit-Twin | +2 开源件 | 末段 chunk 库、角色漂移表（Apache-2.0） |
| C9 AnomalySpec | 异常源+1 | 三方角色分歧为第四源；「合法∧可行」双门维持 |
| C10 AnomalyTwin | 算子第三复用 | 评测（U39）→奖励（U41）→一致性正则配对样本（C18） |
| C11 FleetTwin | 第 5 表 | 角色漂移表；T_a-时延曲线与调用间隔入表 |
| B7 AntiGaming | +1 条 | 速度剖面必须出自演示统计并记录出处；禁人为均匀减速 |
| C12 NeedsMatrix | +T30 | 得分点形态学 8 任务（2/3/5 点；50/50、30/30/40、20×5） |
| C13 ProtoChain | +P8/P9 | P8=T_a 扫描探针、P9=一致性正则消融；时间盒/击杀条件沿 U40 |
| C14 IntentFace | 维持 | 事件检测机制不变；剧本库按类型（含部件位移）重排 |
| C15 RewardForge | 谓词选择在线化 | 提交时静态→运行时按 τ 在线选择（C20 驱动） |
| C16 KinemoGuard | 信号源修正 | EE 双系差分降离线（F48）；在线速度门改声明式历史（F49） |
| C17 PostureReach | 信号源修正 | 在线姿态信号改 lower_body[15]（F48）；E332/E333 前置不变 |

### 22.5 创新点清单（C1–C20 按四维度归位；C18–C20 本轮新增，五字段见 22.1–22.3）

- **数据维度**：孪生配对一致性样本（C18）、32 类零标注任务标签（F51/C20）、score_steps 弱标签相位（E342/C19）、指令语料冻结（F47/C20）。
- **模型架构维度**：坚持「开源权重微调（P2 LoRA）+小头（进度/相位/任务识别共享 trunk）+检索（P1/末段库）」的混合路线，反对从零通才大模型（剪枝⑤）；π0（arXiv:2410.24164）为通才形态的文献锚而非依赖项。
- **训练策略维度**：一致性正则（C18）、演示质量加权沿 C15-T0、孪生增广任务头（C20）。
- **接口工程维度**：T_a 全局扫描与真机调用间隔判别（E344/F46）、声明式历史栈的最小键集与载荷预算（E338/F49）、image_resize 降载（F39 沿用）、N 端口多进程沿 F23–F26。

### 22.6 关键伪代码

**C18 一致性正则训练步（并入 P2 LoRA）**

```text
for (ep, op) in twin_pairs(ops=["distractor", "background", "reposition"]):
    o1, o2 = render(ep, identity), render(ep, op)     # 同角色不同皮：只动无关轴
    a_ref   = demo_action(ep)                          # 动作标签不变
    L_bc   = bc_loss(pi(o1), a_ref)
    L_cons = mse(proj(enc(o1)), proj(enc(o2)))         # 表征级一致性
    loss   = L_bc + lam * L_cons                       # lam≈0.05 起步（R283）
```

**C18 自一致性降级（与 P6 共用同一次 K 前向，零额外成本）**

```text
cands = policy.sample(obs, K=4)                        # P6 同一批
disp  = mean_pairwise_endpoint_dist(cands)
ledger.log(disp)                                       # 先记录（E340 验证期）
if disp > q90 and e340_validated:
    mode  = "cautious"                                 # 末段库+重排序+短有效步
    best  = rerank(cands, factors=[prog, kin, ret])
else:
    best  = cands[0]
```

**C19 分相位速度重定时（路径不变，纯时间重参数化）**

```text
phi = phase_signature(state_hist_30hz)                 # F49 免费历史：夹爪事件+
                                                       # EE-目标距离收缩率+双臂夹角
v_scale = 1.0 if phi in {reach, transport} else demo_speed_band[phi]
chunk   = retime(path, v_scale)                        # 末段减速 ⇒ ρ=f_rep/v 自动升高
assert within_demo_quantiles(chunk.speed)              # B7 合规：剖面出处=演示统计
```

**C20 三方角色投票（每回合一次解析，逐步复用）**

```text
tau_lang = parse_task(obs.language)                    # 整回合常量（F47）
tau_vis  = task_head(obs)                              # 32 类，F51 零标注+孪生增广
tau_ret  = nearest_task(retrieval_db, obs)             # P1 复用
if agree(tau_lang, tau_vis, tau_ret):
    predicates  = reward_pack[tau_lang].predicates     # C15 在线选择
    endgame_db  = endgame_chunks[tau_lang]             # C19 末段库
else:
    conservative_mode(); anomaly_source_4.raise()      # C9 第四源
```

### 22.7 实验设计（E338–E344；E317–E337 沿 U39/U41 口径）

| 门 | 指标 | 阈值（初值，真机校准后修订） |
|---|---|---|
| E338 声明栈探针 | example_env 本地：多键栈、padding 行为、单次 obs 载荷字节（4 相机 native vs [240,320]） | 栈生效；载荷≤自定预算（50 MB） |
| E339 一致性正则消融 | 孪生扰动下动作散度降幅；无扰动性能变化 | 散度 ↓≥30%；无扰动成功率降幅 ≤1 分 |
| E340 漂移-失败相关性 | Disp 与里程碑失败的秩相关（留出回放） | ρ_s≥0.3 显著；无信号 ⇒ 剪自一致性降级 |
| E341 三方一致率 | 留出演示上 A(τ)；分歧样本异常富集 | 一致率 ≥85%；富集 ≥3× |
| E342 相位签名 | 里程碑相位预测 PR-AUC（留出，弱标签=几何谓词） | ≥0.70（同 E334 口径）；未达 ⇒ 退化为夹爪事件+距离阈值 |
| E343 末段重定时回放 | 末段 ρ 提升；重定时速度分位合规率；里程碑谓词判定变化 | ρ≥2×；合规 100%；谓词判定 0 变化 |
| E344 T_a-时延曲线 | 本地扫 T_a∈{4,8,16,32}×L∈{50,100,200}ms 的墙钟增量+重规划频率；真机调用间隔判别消费模式 | 产出 T_a 建议值+每任务 ρ 谱；模式判别入 C6 ledger |

### 22.8 风险登记（R282–R288）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R282 变长 chunk 不可行 | U41 设想失效 | **已证实（F46）** | 方案已剪；全库排查残留依赖 |
| R283 一致性压平多模态 | 多解任务受损 | 中 | 小 λ；只对无关轴对；多解任务单列监控 |
| R284 指令不可解析/非模板 | C20 降级 | 中 | 双源降级（τ_v×τ_r）；语料冻结前置 |
| R285 相位误判振荡 | 速度抖动 | 中 | 滞回带；保守回退=演示中位速度 |
| R286 任务头背景过拟合 | τ_v 失灵 | 中 | 孪生增广训练（与 C18 协同）；E341 留出 |
| R287 减速合规性 | §6 可信度审查风险 | 低-中 | 剖面出自演示统计+出处记录；禁均匀减速 |
| R288 T_a 选择失当 | 开环过长/开销过高 | 中 | E344 曲线+金丝雀双确认；T_a 随版本可重提 |
| （残留歧义）顺序消费 vs 逐步调用 | 时间模型失真 | 低 | C6 ledger 真机记录调用间隔判别（E344） |

### 22.9 本轮可复算的实测结果（E-P3，2026-12-16）

| 编号 | 探针 | 结果 | 判定 |
|---|---|---|---|
| E-P3-1 | leaderboard/runs 复核 | 仍 Coming Soon | F45；F31/F32/F37 维持 |
| E-P3-2 | README+example 全文复读 | T_a 静态声明+step 精确形状校验+串行消费；语言常量；声明栈与 padding | F46/F47/F49 |
| E-P3-3 | OBSERVATION_SPEC | EE 仅 base 系；lower_body[15] 在列 | F48 |
| E-P3-4 | T30 remove_pinned_note JSON | 50/50；双剧本皆部件位移型、human_4 在中段 | F50 |
| E-P3-5 | slug 探测 ×5 | hang_cup/pick_out_batteries/arrange_plates/store_cups/stack_bowls 全 404 | F50（公开 JSON 仅 7/32） |
| E-P3-6 | HF collection API | 32 项全名单冻结（G1_Dex1_*） | F51 |
| E-P3-7 | datasets-server first-rows | 无 language 列；pivot 首帧非零且与 base_command[3] 同值 0.74 | F52 |
| E-P3-8 | web_policy.py | max_size=None；ping 关闭；单线程 serve | F53 |
| E-P3-9 | Bing ×2（中英） | 全无关结果 | F54 |
| E-P3-10 | arXiv 三锚核验 | 2304.13705 / 2410.24164 / 2203.11171 全部正确 | 文献锚可用 |

### 22.10 资源与里程碑（修订 4 周计划：末段经济学与自知工程插入）

| 阶段 | 周 | 主要产出 | 算力（估） |
|---|---|---|---|
| W0 资产与地板 | 0–0.75 | slug 探测推进（E331 前置）；P0 48h 门+P1a 检索地板（E330 沿 U40）；E338 声明栈探针；指令语料冻结 | CPU |
| W0.5 接口与双门 | 0.75–1 | E344 T_a 曲线（本地）；C16 否决门接入（声明栈版）；P3 异常门 | CPU |
| W1 奖励与自知 | 1–2 | reward_pack 32/32（E331）；E342 相位签名；E341 任务头与三方投票 | 1×A100×0.5 天 |
| W2 一致性与末段 | 2–2.75 | P2 LoRA+一致性正则（E339）；E343 离线重定时回放；末段库建索引 | 4×A100×1 天 |
| W3 整合 | 2.75–3.25 | 三方投票+相位门控重排序+漂移表全链路；P4 双端口；P5 IntentFace | 4×A100 |
| W4 真机轮 | 3.25–4 | T_a 金丝雀；调用间隔判别；语义探针（E337）；配对消融（E-T5/T6） | 真机时段 |

- **存储**：状态 14.89 GB（F29 沿用）+ 末段库/漂移表/语料（<1 GB）。
- **人力**：算法 1 人（一致性/相位/任务头）+ 工程 1 人（P0/双门/T_a 扫描）+ 兼职 0.5 人（资产冻结/时段运营/官方问答）。

### 22.11 本轮明确「不做」的事（剪枝记录）

1. **变长/自适应 chunk 长度**：F46 接口判死（T_a 为 metadata 静态声明、step 精确形状校验）——U41 的 R282 落地；改押固定 T_a 下的空间密度。
2. **在线双坐标系 EE 差分**：F48 实锤评测 obs 无 torso 系；降级为离线分析工具。
3. **字面角色一致性**（机器人形象/外观/ID 一致性，文生视频语义）：伪命题，只取「行为不变性」映射。
4. **五指灵巧手/触觉阵列硬件路线**：平台为 1-DoF 夹爪、接口无触觉通道；灵巧性=末段管理。
5. **从零训练通才大模型**：资源不可行+官方 gated（F35）；坚持开源权重微调+小头+检索混合。
6. **自建 language 生成/增广数据**：parquet 无 language 列（F52）；语言只做任务识别，不做生成。
7. **沿 U39–U41 禁项**：表情识别本体、统计化妆、gated 资产依赖、模仿/蒸馏他人评测内容、非 potential-based 奖励塑形。

### 22.12 来源与检索记录（全部 2026-12-16）

| 信息 | 来源链接 | 用途 |
|---|---|---|
| 排行榜/运行记录仍 Coming Soon | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html（webfetch） | F45 |
| README 接口全文（T_a 静态/声明栈/语言常量/obs 目录/端口/§6） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（webfetch+curl） | F46/F47/F48/F49 |
| example_env.py / run_client.py / web_policy.py | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/{example_env,run_client}.py ；…/policy/web_policy.py（curl） | F46/F47/F49/F53 |
| T30 任务 JSON 与 5×404 | https://unibot.unitree.com/tasks_v2/remove_pinned_note/info.json 及同域探测（webfetch） | F50 |
| 32 数据集 collection 全名单 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset（curl） | F51 |
| PlugCharger 行级特征 | https://datasets-server.huggingface.co/first-rows?dataset=unitreerobotics%2FG1_Dex1_PlugCharger&config=default&split=train（curl） | F52 |
| 仓库不变 | https://api.github.com/repos/unitreerobotics/unibot_submission（curl） | 旧账维持 |
| ACT 在线核验 | https://arxiv.org/abs/2304.13705（webfetch） | C19 文献锚 |
| π0 在线核验 | https://arxiv.org/abs/2410.24164（webfetch） | 通用机器人文献锚 |
| Self-Consistency 在线核验 | https://arxiv.org/abs/2203.11171（webfetch） | C18 文献锚 |
| Bing 检索（中英） | bing.com/search 实测（curl，结果为无关噪音） | F54 |
| arXiv API 直连失败教训 | export.arxiv.org curl 返回 0 字节；改用 abs 页 webfetch 核验 | 抓取礼仪：webfetch 优先 |

---

**最值得押注（一句话）**：**C19 DexEndgame 的末段空间重规划密度（ρ=f_rep/v）**——T_a 被接口锁死后，用演示一致的分相位速度重定时把有限重规划次数自动集中到 40 分里程碑所在的接触末段，零训练、零真机即可离线验证（E343/E344 一周内），与 C18 自一致性、C20 三方投票零成本搭车，是当前性价比最高、合规面最小的创新点。
<!-- ARTIFACT:END -->


