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
# 想法区 · U43 OpenCasting × ProsodyMotion × SeamDrive（灵感词：开源软件 / 情感语音 / 谐波减速器）

> 灵感驱动研究循环 · 新循环第 7 轮（2026-12-16）· 承接 U42 ConsisRole × DexEndgame × OmniSelf（本轮身份：参赛策略研究员；任务提示标「第 1 轮」，按状态文件顺延编号为 U43 / 第 7 轮）

## 一、本轮先核事实：官方开源「母语基座」现身、动作目录双控制空间实锤、评测端无音频通道、数据集是 LeRobot v3.0

**F55 · 榜单/runs 连续六轮 Coming Soon。** leaderboard.html 与 runs.html 表体仍「即将发布 Coming Soon」，「按平均成功率与步骤分综合排序」文案不变（2026-12-16，webfetch）⇒ 「榜首 <30%」连续六轮不可核实，头部瓶颈维持演绎；押注继续与该数字无关。

**F56（本轮接口面最重要）· 动作目录双控制空间实锤，pivot 是共享必填键。** README §3 + example_env.py:30–48、150–168：control_space∈{joint, ee} 互斥；joint 必返 action.left_arm/right_arm (7,)（目标关节位置），ee 必返 action.left/right_ee_pose_gripper_base (6,)（基座系目标位姿 xyz+rpy）；两模式都必返共享键 action.left/right_gripper (1,)（目标夹爪指令）与 **action.pivot (7,)（"Lower-body / pivot target"）**；全部 float32、形状恰 (T_a, *spec)、meta.token 每步校验；README §3 明写「index 0 is executed first, then the rest in order, until the evaluator calls get_action again」（2026-12-16，curl raw）⇒ F46 整块串行消费三度证实；C23 整形对象=位置/位姿目标序列（导数=逐步差分），gripper 离散指令保守免整形。

**F57 · 评测 obs 无任何音频/麦克风通道。** OBSERVATION_SPEC 全目录 12 键（4 相机 + 7 本体键 + language）无 audio（example_env.py:14–27）⇒ 「情感语音」的直接感知在接口层判死；该灵感词的全部价值转译为①动作韵律（C22）②语音技术迁移（SpecAugment/CFG）③无音频前提下的视觉副语言（C14 维持视觉通道）。

**F58 · 挑战数据集=LeRobot v3.0 格式，双系状态+54 维动作族。** PlugCharger meta/info.json：codebase_version v3.0、robot_type unitree_g1、fps 30、1022 ep；目录 data/meta/videos；特征含双系 EE（base+torso）、waist_state_joint、state_d435、action.left_arm/right_arm/gripper/pivot/lower_body/base_command/gripper_controls 等 54 维族；相机名映射假设：dataset head_stereo_left/right + wrist_left/right ↔ eval cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist（harness 首日逐相机差分核验）（2026-12-16，curl）⇒ 试镜 harness 零格式工程，LeRobot 训练/回放栈直接可吃。

**F59 · 任务 JSON 探测：pour_out_medicine/conveyor_sorting/plug_in_ethernet 仍不可用（HTTP 567）。** 公开 JSON 维持 7/32，slug 索引缺失不改（2026-12-16，curl）。

**F60（本轮全局最重要）· 官方开源「母语基座」现身：UnifoLM-WLA-1.0-Base（Apache-2.0，6B，挑战同源数据预训练，LoRA 代码齐备）。** github unitreerobotics/unifolm-wla（Apache-2.0，295★，pushed 2026-09-29）：**6B 参数、约 2500 小时真机数据、单模型协调 64 个桌面+全身操作任务**，支持二指夹爪与多型五指手；开源计划已交付：ER-1/ER-Flow 权重（2026-09-11，均 Apache-2.0、qwen3_vl）、WLA-1.0-Base 权重（2026-09-28）与 action expert 训练/评测/model server/微调/**LoRA 微调**全套代码；**数据集清单明确含 UniBot-V1 Challenge Dataset**；仓内 config.yaml：action_dim=54、action_horizon=30、DiT-L 动作头（QwenMMDiT 主干、cross_attn 2560、4 步扩散）、embodiment=unitree；dataset_statistics.json 键名 **UnifoLM_G1_Dex1**——与挑战数据集 G1_Dex1_* 同族；权重 model.safetensors 11.9 GB。对照与警示：WMA-0-Base Apache-2.0 但 gated、UnifoLM-VLA-0 为 CC BY-NC-SA 4.0（商用限制）、unifolm-world-model-action 仓库许可 NOASSERTION。WLA 规范文档（docs/robot_action_state_processing_en.md）：54 维统一动作 / 60 维状态+60 维有效性 mask=120 维投影（与 config input_dim 120 吻合）、EE/基座动作为**相对当前状态的 SE(3) 变换**、EE 相对量 z-score / 普通量 1–99 分位归一、target_fps 30 / chunk_size 30（2026-12-16，curl raw + GitHub API + HF API）⇒ 基座选择从「猜」变「测」，且出现重量级默认项：官方母语者。

**F61 · 第三方覆盖仍为零。** Bing 中文改词查询再次返回无关噪音（词典条目）⇒ 社区方案分析通道维持零，头部瓶颈继续演绎（2026-12-16，curl）。

**文献锚（本轮新增全部在线核验）**：RTC=arXiv:2506.07339（NeurIPS 2025，Black/Galliker/Levine：chunk 边界「pauses or out-of-distribution jerky movements」为系统性劣化，补救=异步生成+freeze/inpaint 执行中替换，精确任务如点火柴最敏感）；SpecAugment=arXiv:1904.08779（Interspeech 2019，Park et al.）；CFG=arXiv:2207.12598（Ho & Salimans 2022）；RDT-1B=arXiv:2410.07864（repo MIT）；SmolVLA=arXiv:2506.01844（其 async 推理栈亦在执行端，F46 下死）；eGeMAPS=Eyben et al.，IEEE Trans. Affective Computing 2016（Crossref 核验题名/期刊/年份）；minimum-jerk=Flash & Hogan 1985，J. Neurosci（Crossref 核验）；开源锚：openpi Apache-2.0（15006★）、LeRobot Apache-2.0（29517★）、Isaac-GR00T Apache-2.0（8498★，已至 N1.7）。

**旧账复核（2026-12-16）**：submission 仓库 pushed_at 仍 2026-08-21（API）⇒ F23–F26/F39/F46–F53 免重取维持；32 数据集 collection 不变（F51）；HF 8 模型名单本轮实名录入（F60）；官网 curl 仍 JS 挑战（F34）。

---

**直觉驱动**：三个词都指着一件事——「连接质量」。开源软件是人与算力的连接（别人训练好的权重接进来就是先验）；情感语音是人与人之间除词语外的第二通道（语速、停顿、重音——韵律）；谐波减速器是电机与负载之间的连接（零回差、无齿隙、传动平稳）。本届考场里，32 个任务的「连接质量」被拆成三段：①基座与任务的连接（母语 or 翻译腔）→ C21；②动作与时间的连接（同一句台词的念法）→ C22；③策略与机器人的连接（大脑指令传到关节的过程）→ C23。

- **开源软件**：F60 改写棋盘——官方把「通才基座（WLA-1.0-Base，Apache-2.0）+ 挑战数据集语料 + LoRA 微调代码 + 部署文档」整条链开源了，dataset_statistics.json 的 UnifoLM_G1_Dex1 键名说明它在挑战同族数据上预训练过——这是「本国语母语者」。开源试镜（C21）不再是大海捞针，而是「以母语者为锚的竞争性标定」：任何外部基座必须显著超过 WLA 才值得换；开源的真正回报是把社区与官方的训练算力变成我们的先验，我们回馈的 harness（C8 开源）换取可信度背书。
- **情感语音**：F57 判死音频通道，但韵律不会消失——它转移到动作里。话的韵律=语速/停顿/重音；动作的韵律=速率/停顿谱/强度带（结构同构，eGeMAPS 的副语言参数表是对照）。U42 的二值相位减速升格为连续韵律轮廓；同时把语音域两件套鲁棒训练（SpecAugment 掩码、语言 dropout/CFG）搬进动作域。人为干扰闯入时，先乱的不是动作内容而是韵律——带外事件是免费的干扰先兆。
- **谐波减速器**：它的天才在「零回差」——输入与输出之间没有齿隙。策略与机器人之间的传动链里最大的齿隙是块缝：每 T_a/30 秒一次的重置点。RTC（NeurIPS 2025）证明这是系统性劣化源，但它的补救（执行中替换未执行动作）被 F46 的整块串行消费判死——于是把连续性约束移到生成端：首段以 30Hz 实测导数 C¹ 拼接、尾段接力减速、全程加加速度受限、缝谱监测。给策略装一台「谐波减速器」（C23）。

**核心洞察（三点）**：

**其一（I178 · 母语基座与试镜经济学）**：官方开源链（F60）把基座问题从「选谁」变成「凭什么换」。WLA-1.0-Base 是默认锚；试镜矩阵（E345）用统一考场（32 任务留出演示、LeRobot v3.0 直读）给所有候选打三分量分（拟合度 F / 事件匹配 V / 不变性 N——孪生算子第四次复用），换基座的门槛=行分超 WLA ≥5 分。「开源」从口号变成可复算的选型机制。

**其二（I179 · 韵律=动作的第二自由度）**：F46 锁死重规划频率后，路径确定的前提下「怎么说」是仅剩的表达空间。连续韵律轮廓 Π=(速率, 停顿谱, 强度带) 全部出自演示统计（B7 出处合规），消除 U42 二值相位门的硬边界振荡；训练端 SpecAugment 式 chunk 掩码（时间=帧、通道=动作维、接触段豁免）与语言 dropout/CFG 与 C18 一致性正则同管线——一次训练吃三样鲁棒性；推理端带外事件接 C14/C16。评测端无音频（F57），但「人为干扰」的破坏先体现在韵律带外。

**其三（I180 · 无回差=跨块连续性）**：块缝是策略传动链的齿隙，精确任务（40 分里程碑）对它最敏感（RTC 实锤）。执行端补救非法（F46），生成端三件套全部合法：C¹ 拼接（信实测不信预测——F49 的 30Hz 历史第二次付账）、接力减速（尾段给下一块干净起点）、加加速度受限（演示分位限幅）。缝能量在 f_rep=30/T_a 处的谱线=C9 第五异常源。harmonic drive 的隐喻落成一周可验的工程。

**联系 U42（只深化与修剪，不推倒重来）**：
- C19 DexEndgame → 升格为 C22 的相位特例：二值相位门→连续韵律轮廓；E342/E343/E344 资产全保留，重定时成为韵律引擎的执行层。
- C18 ConsisRole → 一致性正则与 SpecAugment/CFG 并管训练（E346/E347 联合消融）；孪生算子第四复用=试镜不变性分量 N（E345）。
- C20 OmniSelf → 三方投票维持；CFG 语言 dropout 使指令依从可测（E347）；任务识别头主干候选换成官方 ER-1（qwen3_vl，Apache-2.0）。
- C9 AnomalySpec → 第五异常源=缝谱线（f_rep 谐波能量）；「合法∧可行」双门维持。
- C15 RewardForge → 谓词仅真机/评测端可用（R291：数据集无 goal 标注）；试镜改用事件匹配+进度代理。
- C13 ProtoChain → +P10（试镜矩阵）、P11（韵律/CFG 消融）；时间盒与击杀条件沿 U40。
- C11 FleetTwin → 第 6 表=块缝能量表（缝时刻/Δv/谱线）；T_a-时延曲线入表。
- B7 AntiGaming → +2 条：①生成端整形只允许改写尚未执行的动作，禁止任何延迟/吞步/重排；②韵律与整形参数必须记录演示统计出处。
- C8 OpenKit-Twin → +1 开源件：试镜 harness（Apache-2.0）。
- 新增 C21 OpenCasting、C22 ProsodyMotion、C23 SeamDrive；定义 91–93；洞察 I178–I180。

**剪枝**：
①RTC/SmolVLA 式执行端异步重叠（F46 判死——执行端无替换时机；只取其证据与生成端启示）；②音频/情感语音直接感知与 TTS 播报（F57 无通道；§6 无关）；③从零训练/全参续训 6B 级基座（WLA-1.0 已开源+LoRA 代码齐备，重复造轮子无收益）；④谐波减速器硬件改装/关节更换（平台锁定，只取「零回差」隐喻）；⑤用 reward_pack 谓词离线给数据集回放打分（R291：无 goal 标注→改事件匹配+进度代理）；⑥WMA-0-Base/VLA-0 直接依赖（gated / CC BY-NC-SA 许可风险）；⑦沿旧禁项（变长 chunk、在线双系差分、表情识别本体、统计化妆、gated 资产依赖、蒸馏他人评测内容、非 potential-based 塑形）。

**问题归纳（全部锚定本轮事实）**：
1. 基座选择无证据（F60 改写棋盘）⇒ E345 试镜矩阵，WLA 为锚，换基座设门槛。
2. 块缝系统性劣化（I180/RTC）⇒ C23 三件套+E349/E350/E351，一周离线可验。
3. 二值相位门振荡残留（R285）⇒ C22 连续韵律+E348。
4. 无关轴鲁棒与指令依从缺训练级手段 ⇒ SpecAugment/CFG（E346/E347），与 C18 并管。
5. WLA 54 维统一动作与评测键的语义差（相对 SE(3) vs 绝对位姿，F60/F56）⇒ 适配器规格+首日核验。
6. 榜单仍空（F55）⇒ 继续押与数字无关的接口/数据/训练面工程。

**最值得押注（一句话）**：**C23 SeamDrive 的块缝三件套**——把 RTC 证实的「chunk 边界停顿与 OOD 痉挛」这一系统性劣化源的补救从被 F46 判死的执行端移到完全合法的生成端（首段 30Hz 实测导数 C¹ 拼接 + 尾段接力减速 + 演示分位加加速度限幅），零训练、一周内 example_env 离线可验（E349/E351），与 §6 可信度审查同向，与 C22 韵律、C21 母语基座零成本搭车。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 23. UniBot-V1 参赛创新点清单（U43 OpenCasting × ProsodyMotion × SeamDrive · 开源软件 × 情感语音 × 谐波减速器）

**轮次定位**：U43 = 新循环第 7 轮（2026-12-16）。U42 把末段经济学与自知工程立起来；本轮一个官方事实改写基座棋盘（**WLA-1.0-Base：Apache-2.0 × 挑战同源数据 × LoRA 代码齐备**，F60），两个接口事实拓宽工程面（动作目录双控制空间 F56、obs 无音频 F57）。总纲一句话：**基座用母语者、动作带韵律、传动无回差。**

---

### 23.0 事实核验台账（本轮检索日期均为 2026-12-16）

| # | 核实事实 | 来源 | 对方案的影响 |
|---|---|---|---|
| **F55** | 排行榜/运行记录仍 Coming Soon（第六轮复核，文案不变） | https://unibot.unitree.com/leaderboard.html ；/runs.html（webfetch） | 「榜首 <30%」不可核实；瓶颈维持演绎 |
| **F56** | 动作目录双控制空间：joint 必返 left/right_arm (7,)（目标关节位置），ee 必返 left/right_ee_pose_gripper_base (6,)（基座系目标位姿）；共享必返 left/right_gripper (1,) 与 **pivot (7,)（Lower-body / pivot target）**；全 float32、形状恰 (T_a,*spec)、token 每步校验；「index 0 先执行、顺序执行直到下次 get_action」 | README §3 + example_env.py:30–48、150–168（curl raw） | F46 三度证实；C23 整形对象=位置/位姿目标序列；ee 模式与 WLA 相对 SE(3) 语义差需适配（见 23.1） |
| **F57** | OBSERVATION_SPEC 12 键（4 相机+7 本体+language）无 audio | example_env.py:14–27（curl raw） | 情感语音直接感知判死；转译为韵律（C22）/语音技术迁移/视觉副语言 |
| **F58** | 挑战数据集=LeRobot v3.0（codebase_version v3.0、unitree_g1、fps 30、PlugCharger 1022 ep；data/meta/videos）；双系 EE+waist+d435 状态、54 维动作族；相机映射假设 head_stereo_*↔cam_*_high、wrist_*↔cam_*_wrist | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json （curl） | 试镜 harness 零格式工程；映射假设 E345 首日核验 |
| **F59** | pour_out_medicine/conveyor_sorting/plug_in_ethernet 任务 JSON 仍不可用（HTTP 567） | tasks_v2 同域探测（curl） | 公开 JSON 维持 7/32；slug 索引缺失不改 |
| **F60** | **官方母语基座**：UnifoLM-WLA-1.0-Base（Apache-2.0、6B、~2500h 真机数据、单模型 64 任务、二指夹爪+五指手）；语料清单含 UniBot-V1 Challenge Dataset；config.yaml：action_dim 54、horizon 30、DiT-L（QwenMMDiT、cross_attn 2560、4 步扩散）；dataset_statistics 键名 UnifoLM_G1_Dex1；权重 11.9 GB；LoRA/微调/model server 代码齐备；ER-1/ER-Flow 亦 Apache-2.0（qwen3_vl）；WMA-0 gated、VLA-0 CC BY-NC-SA 4.0、world-model-action 仓库 NOASSERTION；spec：60 维状态+60 维 mask=120 维投影、EE/基座动作为相对当前状态的 SE(3) 变换、相对量 z-score/普通量 1–99 分位归一 | github unitreerobotics/unifolm-wla（README + docs/robot_action_state_processing_en.md，curl raw）；HF API/raw config.yaml、dataset_statistics.json、tree（curl）；GitHub API（curl） | C21 的锚与集成规格来源；基座选择变「测」；R290 许可分层 |
| **F61** | Bing 改词查询仍全无关噪音 | bing.com/search 实测（curl） | 第三方覆盖为零；瓶颈继续演绎 |
| **文献锚** | RTC=arXiv:2506.07339（NeurIPS 2025：chunk 边界 pauses/OOD jerky movements 系统性劣化；补救=异步+freeze/inpaint 执行中替换）；SpecAugment=arXiv:1904.08779（Interspeech 2019）；CFG=arXiv:2207.12598（2022）；RDT-1B=arXiv:2410.07864（MIT）；SmolVLA=arXiv:2506.01844（async 栈在执行端）；eGeMAPS=IEEE TAC 2016（Crossref 核验）；minimum-jerk=J. Neurosci 1985（Crossref 核验）；openpi/LeRobot/Isaac-GR00T 均 Apache-2.0（15006/29517/8498★，GR00T 已至 N1.7） | arXiv abs 页 ×5（webfetch）；api.crossref.org ×2；GitHub API ×4（curl） | C23/C22/C21 的证据与候选池；全部在线核验 |
| 旧账 | submission 仓库 pushed_at 仍 2026-08-21（API）⇒ F23–F26/F39/F46–F53 免重取；32 数据集 collection 不变（F51）；官网 curl 仍 JS 挑战（F34） | GitHub API、HF API（curl） | 旧账维持 |

> **头部方案瓶颈演绎（仍无榜单可依，明确标注为推断）**：三瓶颈假设不变——①接触末段完成率；②干扰剧本连锁失败；③N 端口服务事故。本轮 C23 直攻①的块缝来源，C22 给①②供韵律鲁棒性，C21 保证①③的基座与部署证据化。

---

### 23.1 C21 OpenCasting：开源试镜与母语基座（I178 / 定义 91）

**定义 91（试镜矩阵）**：行=候选基座（**WLA-1.0-Base 为锚**；外部候选 π0-small/RDT-1B/SmolVLA/GR00T N1.7；UnifoLM-VLA-0 仅记录不入池），列=32 任务；单元格三元组——拟合度 F（留出演示上的开环复算动作相似度：端点位移+余弦）、事件匹配 V（夹爪事件序列与演示的编辑距离匹配率，零 goal 标注替代谓词，R291）、不变性 N（C10 孪生无关轴编辑下的动作散度，孪生算子第四次复用）；行分=0.5F+0.3V+0.2N（权重敏感性入报告）。**换基座门槛：外部候选行分须超 WLA ≥5 分。**

**WLA-1.0-Base 集成规格（官方件，全部有据，F60/F56/F58）**：

| 环节 | 规范来源 | 落地 |
|---|---|---|
| 54 维统一动作 → 评测键 | WLA spec（54 维统一动作）+ README §3 | joint 模式 23 维子集（arm 7×2 + gripper 1×2 + pivot 7）；ee 模式 21 维（pose 6×2 + gripper 1×2 + pivot 7）；其余维内部消费（评测端拒未知键，适配发生在 get_action 返回前） |
| 相对/绝对位姿 | spec：EE/基座动作为相对当前状态的 SE(3) 变换；评测 ee 键=基座系**绝对**位姿目标（README §3） | 适配器组合 T^B_E ∘ ΔT；语义差异单测必过 |
| 状态输入 | spec：60 维状态 + 60 维 mask = 120 维投影（config input_dim 120 吻合） | obs 声明键→统一状态编码；mask 按 eval 目录填 |
| 相机 | dataset head_stereo_left/right + wrist_left/right ↔ eval cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist | harness 首日逐相机差分核验（映射假设） |
| chunk | spec：target_fps 30、chunk_size 30 | T_a ≤30 起步（E344/E351 扫描后定，外插不启用） |
| 部署 | 官方 model server 文档 + F23–F26 | N 端口多进程模板；权重 11.9 GB/副本的显存预算入 C5 |

- **动机**：F60 母语基座 + F58 零格式工程 ⇒ 基座选择的证据成本≈0；榜单空（F55）使社区经验为零，自己的考场是唯一证据源；试镜同时回答「换基座的门槛值」，防两种失败（盲信官方 / 盲信外部新模型）。
- **与现有方案的差异**：相对 U41/U42「开源权重微调」的隐含假设——显式竞标+默认锚；相对各模型自报榜单——统一考场统一口径；相对「官方给什么用什么」——WLA 也要过不变性 N 与事件匹配 V 两道试，短板任务列显式暴露并对接 C12。
- **技术可行性**：高（LeRobot v3.0 直读；官方适配 spec 完整；孪生算子第四复用）。
- **所需资源**：1×A100×0.5 天/候选 ×5；CPU 渲染；无真机。
- **落地步骤**：①留出切分冻结+相机映射核验→②harness 实现+Apache-2.0 开源（C8）→③首批 5 候选试镜→④权重敏感性分析→⑤短板任务列对接 C12 NeedsMatrix。
- **风险**：R289 开环复算≠闭环成功率（只做相对排序与短板诊断，最终裁决=真机金丝雀）；R290 许可冲突（WLA Apache ✓；VLA-0 CC BY-NC-SA 仅记录；WMA gated 不依赖）。

### 23.2 C22 ProsodyMotion：动作韵律学（I179 / 定义 92）

**定义 92（动作韵律）**：对轨迹速度幅值 |v|(s) 提取三元组 Π=(r 速率, p 停顿谱, i 强度带)：r=自由段中位速度；p=夹爪事件前后速度谷的中心/宽度序列；i=接触段 [q10,q90] 分位带。演示语料按任务聚 Π 分布；推理=路径不变的时间重参数化（U42 C19 的连续化）；带外事件=执行 |v| 连续越带（k 窗口）。

- **动机**：F46 锁死 T_a 后密度只能来自 v；U42 二值相位门的硬边界振荡（R285 残留）由连续轮廓消除；F57 无音频 ⇒「情感语音」在本届考场的唯一物理载体是动作韵律（语速↔速率、停顿↔事件前减速、重音↔接触段强度带，与 eGeMAPS 副语言参数结构同构，Eyben et al. 2016 IEEE TAC，Crossref 核验）；人为干扰的破坏先体现在韵律带外——被打乱的不是台词而是念法。
- **与现有方案的差异**：相对 C19 二值相位——连续、无阈值跳变、参数全部出自演示统计（B7 出处合规）；相对手工速度剖面——出处可审计；相对通用鲁棒增广——SpecAugment 式掩码（时间=chunk 帧、通道=动作维）有 ASR 成熟背书（arXiv:1904.08779）且接触段帧豁免防破坏接触学习；CFG 语言 dropout（arXiv:2207.12598）同时是 C20 指令依从性的标定仪（E347）。
- **技术可行性**：高（拟合 CPU；增广训练一行配置；重定时离线可验）。
- **所需资源**：CPU（韵律谱）；训练并入 P2（+0.2 天）。
- **落地步骤**：①E348 韵律拟合与分位带→②E346 掩码消融→③E347 CFG 标定→④推理重定时 v2 上线替换二值门→⑤带外事件接 C14/C16 既有通道。
- **风险**：R292 带过紧僵化（分位带+自适应宽度+多解任务单列）；R293 CFG 引导过强（引导系数小步扫描+条件性能监控）；掩码破坏接触段（豁免机制+E346 验证）。

### 23.3 C23 SeamDrive：无回差传动工程（I180 / 定义 93）

**定义 93（块缝与无回差度）**：块缝=相邻两次 get_action 返回序列的交界（周期 T_a/30 s，F46 三度证实）；无回差度 S=交界处执行侧速度跳变 ‖Δv‖ 与加加速度峰值 ‖j‖ 的综合倒数。目标：整形后 S 提升 ≥3×，里程碑谓词判定 0 变化（E349）。

- **动机**：RTC（arXiv:2506.07339，NeurIPS 2025）实锤 chunk 边界「pauses or OOD jerky movements」为系统性劣化源且精确任务最敏感——恰是 40 分里程碑所在；其补救（异步生成+执行中 freeze/inpaint）在 F46「整块串行消费」下非法；生成端三件套全部合法且零训练：①首段 C¹ 拼接（起始导数=30Hz 历史实测，F49 第二次付账——不信上块预测信实测）；②尾段接力减速（给下一块干净起点）；③全程加加速度受限（minimum-jerk 型权重，Flash & Hogan 1985，Crossref 核验；限幅=演示分位，B7 出处合规）。
- **与现有方案的差异**：相对 RTC/SmolVLA async——连续性约束从执行端移到生成端（唯一合法位置）；相对训练平滑损失——零训练、即插即用、与任何基座组合；相对 C22——韵律改时间轴、整形改边界导数，正交可叠加；整形使动作「well-formed、少异常尖峰」，与 §6 可信度审查同向。
- **技术可行性**：高（纯推理端；example_env 本地即可回放验证）。
- **所需资源**：CPU；无训练；验证期无真机。
- **落地步骤**：①E351 缝能量-T_a 曲线（与 E344 合并决策）→②三件套实现→③E349 回放验证→④E350 缝谱异常源 PR-AUC→⑤真机金丝雀对账（C6 ledger 记录缝时刻/抖动）。
- **风险**：R294 拼接与策略修正冲突（只匹配导数不动终点；首 k 步 ≤0.1·T_a；冲突度入 ledger）；R295 整形跟踪滞后（演示分位限幅+金丝雀 A/B）；gripper 离散指令免整形、pivot 保守整形。

### 23.4 继承机制（U42 → U43 逐条）

| 机制 | U43 决定 | 关键变更 |
|---|---|---|
| C1 TwinStack | 维持四层两轴 | 孪生算子第四复用=试镜不变性分量 N（C21） |
| C2 SkillVocab | +韵律子词 | 技能词条附 Π 三元组标注（C22） |
| C3 SkillSeq FSM | +1 挂点 | 块缝事件（缝时刻=重规划点）进入 FSM |
| C4 SkillFactor | +增广两件套 | SpecAugment 掩码、语言 dropout 入训练配置（C22） |
| C5 EvalBudget | +试镜门 | 基座更换必须过 E345 矩阵；WLA 显存预算入账 |
| C6 TwinLedger | +缝记录 | 真机记录缝时刻/Δv/抖动（E349 金丝雀对账） |
| C7 RealForensics | 维持 | 仅自家数据；剧本命中统计照旧 |
| C8 OpenKit-Twin | +1 开源件 | 试镜 harness（Apache-2.0） |
| C9 AnomalySpec | 异常源+1 | 缝谱线（f_rep 谐波能量）为第五源；「合法∧可行」双门维持 |
| C10 AnomalyTwin | 第四复用 | 评测（U39）→奖励（U41）→一致性正则（U42）→试镜不变性（C21） |
| C11 FleetTwin | 第 6 表 | 块缝能量表；T_a-时延曲线入表 |
| B7 AntiGaming | +2 条 | ①整形只允许改写尚未执行的动作，禁延迟/吞步/重排；②韵律与整形参数记录演示统计出处 |
| C12 NeedsMatrix | +短板列 | 试镜短板任务列并入得分点形态学分析 |
| C13 ProtoChain | +P10/P11 | P10=试镜矩阵、P11=韵律/CFG 消融；时间盒/击杀条件沿 U40 |
| C14 IntentFace | 维持 | 韵律带外事件并入既有视觉通道（无音频，F57） |
| C15 RewardForge | 用途注记 | 谓词仅真机/评测端；离线试镜改事件匹配+进度代理（R291） |
| C16 KinemoGuard | 合流 | 在线速度门与韵律带合流（C22 执行层） |
| C17 PostureReach | 维持 | lower_body[15] 信号、E332/E333 前置不变 |
| C18 ConsisRole | 并管 | 一致性正则与 SpecAugment/CFG 同管线联合消融（E346/E347） |
| C19 DexEndgame | 升格 | 二值相位→连续韵律（C22）；E342/E343/E344 资产保留 |
| C20 OmniSelf | +CFG 标定 | 语言 dropout 使指令依从可测（E347）；任务头主干候选=ER-1（Apache-2.0，qwen3_vl） |
| 新增 | C21 OpenCasting、C22 ProsodyMotion、C23 SeamDrive | 定义 91–93、洞察 I178–I180 |

### 23.5 创新点清单（C1–C23 按四维度归位）

- **数据维度**：32 任务 LeRobot v3.0 公开演示=试镜考场（F58/C21）；韵律统计语料（C22）；SpecAugment 式 chunk 掩码增广（C22）。
- **模型架构维度**：WLA-1.0-Base 锚+外部竞标（C21）+LoRA（P2）+小头（进度/相位/任务，ER-1 主干候选）+检索（P1/末段库）——混合路线不变；π0/RDT/SmolVLA/GR00T 为候选池（文献锚全核）。
- **训练策略维度**：一致性正则（C18）+SpecAugment 掩码+语言 dropout/CFG（C22）+演示质量加权（C15-T0）——同管线联合消融。
- **接口工程维度**：块缝三件套+缝谱监测（C23）、T_a-缝能量联合扫描（E344/E351）、54 维→评测键适配与相对→绝对位姿组合（C21/WLA spec）、声明式历史栈（E338）、image_resize、N 端口多进程（F23–F26）。

### 23.6 关键伪代码

**C21 试镜 harness（统一考场，开环复算+孪生不变性）**

```text
candidates = [WLA-1.0-Base(锚), RDT-1B, SmolVLA, GR00T-N1.7, pi0-small]  # VLA-0 仅记录（R290）
for ckpt in candidates:
    for task in tasks32:                     # LeRobot v3.0 直读（F58）；相机映射首日核验
        eps = heldout(task, n=32)            # 留出切分冻结
        for ep in eps:
            a_hat = rollout_openloop(ckpt, ep.obs_history)   # 开环复算（R289：只测拟合不测闭环）
            F = 1 - mean_endpoint_shift(a_hat, ep.actions)   # 拟合度
            V = event_seq_match(gripper(a_hat), gripper(ep.actions))  # 事件匹配（R291 零 goal 代理）
        N = twin_invariance(ckpt, eps, ops=[distractor, background])  # 孪生第四复用
        M[ckpt, task] = (F, V, N)
row_score = 0.5*F + 0.3*V + 0.2*N            # 权重敏感性入报告
adopt(external) iff row_score >= row_score[WLA] + 5          # 换基座门槛（定义 91）
```

**C22 韵律拟合+增广两件套+重定时 v2**

```text
# 离线：演示韵律拟合（每任务）
Pi[task] = { r: median(|v|, free_seg),               # 速率
             p: pause_centers_and_widths(gripper_events),
             i: [q10, q90](|v|, contact_seg) }       # 强度带（分位带，R292）

# 训练：语音两件套并入 P2 LoRA（与 C18 同管线）
for batch in loader:
    a    = spec_mask(batch.actions, t_masks=2, ch_masks=1,
                     exempt=contact_frames)           # arXiv:1904.08779 式；接触段豁免
    lang = drop_out(batch.language, p=0.1)            # arXiv:2207.12598 条件 dropout
    loss = bc_loss(pi(o, lang), a) + lam * L_cons(o1, o2)   # C18 一致性正则并管

# 推理：韵律重定时 v2（替换 U42 二值相位门）
v_cmd = prosody_profile(path, Pi[tau], obs_hist_30hz) # 连续轮廓：无阈值跳变
chunk = resample(path, v_cmd)
assert within_bands(chunk.speed, Pi[tau])             # B7：出处=演示统计
if executed |v| outside band for k consecutive windows:
    prosody_out_of_band.raise()                       # 接 C14/C16 既有通道（干扰先兆）
```

**C23 块缝三件套（纯生成端，合法免费）**

```text
# 服务端常驻：v_meas=F49 30Hz 历史实测导数；v_prev_tail=上块尾步差分
new = policy(obs_hist, lang)                          # 原始 chunk（含 pivot/gripper）
v0  = v_meas(obs_hist)                                # 无回差起点：以实测为准，不信上块预测
k   = max(2, int(0.1 * T_a))
for i in range(k):                                    # ①首段 C¹ 拼接：只调导数，不动终点目标
    w = smoothstep((i+1)/k)                           #   minimum-jerk 型权重（Flash & Hogan 1985）
    new[i] += (1 - w) * (v0_delta - first_delta(new))
new[-m:] = relay_decel(new[-m:], v_neutral)           # ②尾段接力减速（m≈6 步=0.2s），给下一块干净起点
new      = jerk_limit(new, jmax=Pi[tau].i.q90)        # ③全程加加速度受限（出处=演示分位，B7）
seam_ledger.log(seam_energy(v_prev_tail, v0, f_rep))  # ④f_rep 谐波谱线=C9 第五异常源
# gripper 键免整形；pivot 保守整形；整形仅改写尚未执行的动作（B7 新条①）
```

### 23.7 实验设计（E345–E351；E317–E344 沿 U39–U42 口径）

| 门 | 指标 | 阈值（初值，真机校准后修订） |
|---|---|---|
| E345 试镜矩阵 | 5 候选×32 任务×32 ep 留出；F/V/N 三分量+行分；相机映射核验 | 行分排序显著（候选间差 >5 分才采信）；WLA 短板列清单产出；映射假设全对齐 |
| E346 SpecAugment 消融 | 干扰剧本回放的无关轴散度与事件匹配变化 | 散度 ↓≥15%；无扰动行分降幅 ≤1 分 |
| E347 CFG 标定 | 指令置换测试（错指令→动作散度倍数）+无条件分支性能损失 | 错指令散度 ≥2× 正确指令；条件性能损失 ≤2 分 |
| E348 韵律拟合 | 接触段速度落入演示分位带比例；轮廓拟合残差 | 带内 ≥95%；重定时回放谓词判定 0 变化 |
| E349 缝整形回放 | 交界 ‖Δv‖ 与 jerk 峰值降幅；谓词判定变化 | 无回差度 S 提升 ≥3×；谓词判定 0 变化 |
| E350 缝谱异常源 | 注入振荡回放的检出 PR-AUC | ≥0.8；未达 ⇒ 仅监测不作门 |
| E351 缝能量-T_a 曲线 | 本地扫 T_a∈{4,8,16,30} 的缝能量+调用次数+墙钟 | 产出 T_a 联合建议（与 E344 合并决策） |

### 23.8 风险登记（R289–R295）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R289 开环复算≠闭环成功率 | 试镜排序失真 | 中 | 只做相对排序与短板诊断；真机金丝雀为最终裁决 |
| R290 许可/gated 冲突 | 合规风险 | 低 | WLA Apache ✓；VLA-0（CC BY-NC-SA）仅记录；WMA gated 不依赖；台账记 SPDX |
| R291 数据集无 goal 标注 | 谓词离线不可复算 | 已知（F52） | 试镜用事件匹配+进度代理；谓词仅真机/评测端 |
| R292 韵律带过紧 | 执行僵化 | 中 | 分位带+自适应宽度；多解任务单列监控 |
| R293 CFG 引导过强 | 条件性能损失 | 低-中 | 引导系数小步扫描；条件性能监控（E347） |
| R294 拼接与策略修正冲突 | 首段失真 | 中 | 只匹配导数不动终点；首 k 步 ≤0.1·T_a；冲突度入 ledger |
| R295 整形跟踪滞后 | 末端精度损失 | 中 | 演示分位限幅；金丝雀 A/B |
| （残留歧义）顺序消费 vs 逐步调用 | 时间模型失真 | 低 | C6 ledger 真机记录调用间隔判别（沿 U42/E344） |

### 23.9 本轮可复算的实测结果（E-P4，2026-12-16）

| 编号 | 探针 | 结果 | 判定 |
|---|---|---|---|
| E-P4-1 | leaderboard/runs 复核 | 仍 Coming Soon | F55；F31/F32/F37/F45 维持 |
| E-P4-2 | README §3 + example_env ACTION 全目录 | 双控制空间；pivot 共享必填；整块串行执行 | F56；F46 三度证实 |
| E-P4-3 | OBSERVATION_SPEC 12 键逐项 | 无 audio/mic 键 | F57 |
| E-P4-4 | PlugCharger meta/info.json | LeRobot v3.0；unitree_g1；fps 30；data/meta/videos | F58 |
| E-P4-5 | slug 探测 ×3 | pour_out_medicine/conveyor_sorting/plug_in_ethernet 全 567 | F59（公开 JSON 仍 7/32） |
| E-P4-6 | HF models API | 8 模型全名录（UnifoLM-WMA-0-Base/Dual、VLM-Base、VLA-Base、VLA-Libero、ER-1、ER-Flow、WLA-1.0-Base） | F35 名单本轮实名录入 |
| E-P4-7 | WLA-1.0-Base config.yaml + dataset_statistics.json | action_dim 54、horizon 30、DiT-L/QwenMMDiT、键名 UnifoLM_G1_Dex1、权重 11.9 GB | F60 |
| E-P4-8 | unifolm-wla README + spec 文档 | 6B、~2500h、64 任务、LoRA/微调/model server 代码、语料含 UniBot-V1 Challenge Dataset；SE(3) 相对动作+120 维状态投影 | F60 |
| E-P4-9 | GitHub API ×4 + org 扫描 | openpi/LeRobot/Isaac-GR00T 均 Apache-2.0；RDT MIT；unifolm-wla Apache-2.0；unifolm-world-model-action NOASSERTION | F60 许可分层 |
| E-P4-10 | arXiv abs ×5 | 2506.07339 / 1904.08779 / 2207.12598 / 2410.07864 / 2506.01844 全部题名作者正确 | 文献锚可用 |
| E-P4-11 | Crossref ×2 | eGeMAPS=IEEE TAC 2016 ✓；Flash & Hogan=J. Neurosci 1985 ✓ | 经典锚核验通过 |
| E-P4-12 | Bing ×1 + Semantic Scholar/PubMed | Bing 仍噪音（F61）；Semantic Scholar 429、PubMed 反爬 → 改走 Crossref 成功 | 核验通道记录 |

### 23.10 资源与里程碑（修订 4 周计划：母语基座试镜与无回差传动插入）

| 阶段 | 周 | 主要产出 | 算力（估） |
|---|---|---|---|
| W0 资产与地板 | 0–0.75 | slug 探测推进（E331）；P0 48h 门+P1a（E330）；E338 声明栈；留出切分冻结+相机映射核验；harness 骨架 | CPU |
| W0.5 试镜与接口 | 0.75–1 | E345 首批 5 候选试镜（WLA 锚）；WLA 适配器（54→评测键、相对→绝对位姿）；E344+E351 曲线 | 1×A100×0.5 天×5 |
| W1 奖励与自知 | 1–2 | reward_pack 32/32（E331）；E342 相位签名；E341 三方投票（沿 U42）；ER-1 主干评估 | 1×A100×0.5 天 |
| W2 训练与韵律 | 2–2.75 | P2 LoRA（WLA 之上）+C18+C22 增广（E339/E346/E347 联合）；E348 韵律拟合 | 4×A100×1 天 |
| W3 缝与整合 | 2.75–3.25 | C23 三件套+回放（E349/E350）；三方投票+韵律重定时+缝整形全链路；P4 双端口；P5 | 4×A100 |
| W4 真机轮 | 3.25–4 | T_a 金丝雀；缝对账（C6 ledger）；语义探针（E337）；配对消融（E-T5/T6） | 真机时段 |

- **存储**：状态 14.89 GB（F29 沿用）+ WLA 权重 11.9 GB + 末段库/韵律谱/漂移表/试镜产物（<2 GB）。
- **人力**：算法 1 人（试镜/韵律/小头）+ 工程 1 人（P0/双门/缝整形/适配器）+ 兼职 0.5 人（资产冻结/时段运营/官方问答）。

### 23.11 本轮明确「不做」的事（剪枝记录）

1. **RTC/SmolVLA 式执行端异步重叠**：F46 判死（整块串行消费，执行端无替换时机）；只取「接缝有害」的证据，把连续性约束移到生成端（C23）。
2. **音频/情感语音直接感知与 TTS 播报**：F57 无通道；§6 无关；只取「韵律」映射（C22）与视觉副语言（C14）。
3. **从零训练/全参续训 6B 级基座**：WLA-1.0-Base 已开源且附 LoRA/微调代码（F60），重复造轮子无收益；坚持试镜+LoRA+小头+检索。
4. **谐波减速器硬件改装/关节更换**：平台锁定，伪命题；只取「零回差」隐喻（C23）。
5. **用 reward_pack 谓词离线给数据集回放打分**：R291（数据集无 goal 标注）；改事件匹配+进度代理。
6. **WMA-0-Base/VLA-0 直接依赖**：gated / CC BY-NC-SA 许可风险；仅记录，不入候选池。
7. **沿旧禁项**：变长 chunk（F46）、在线双系差分（F48）、表情识别本体、统计化妆、gated 资产依赖、模仿/蒸馏他人评测内容、非 potential-based 奖励塑形。

### 23.12 来源与检索记录（全部 2026-12-16）

| 信息 | 来源链接 | 用途 |
|---|---|---|
| 排行榜/运行记录仍 Coming Soon | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html（webfetch） | F55 |
| README 接口全文（双控制空间/pivot/串行执行/N 端口/§6） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（curl） | F56 |
| example_env.py / run_client.py | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/{example_env,run_client}.py（curl） | F56/F57；F46/F47 维持 |
| PlugCharger meta/info.json | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json（curl） | F58 |
| 任务 slug 探测 ×3 | https://unibot.unitree.com/tasks_v2/{pour_out_medicine,conveyor_sorting,plug_in_ethernet}/info.json（curl） | F59 |
| HF 模型 API（8 模型名录+许可 tags） | https://huggingface.co/api/models?author=unitreerobotics ；/api/models/unitreerobotics/{UnifoLM-WLA-1.0-Base,UnifoLM-ER-1,…}（curl） | F60/R290 |
| WLA-1.0-Base 权重仓文件 | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/{README.md,config.yaml,dataset_statistics.json} ；/api/models/.../tree/main（curl） | F60 |
| unifolm-wla 仓库 README+规范文档 | https://raw.githubusercontent.com/unitreerobotics/unifolm-wla/main/README.md ；…/docs/robot_action_state_processing_en.md（curl） | F60 |
| GitHub API（仓库许可/活跃度/org 扫描） | https://api.github.com/repos/{unitreerobotics/unibot_submission,physical-intelligence/openpi,huggingface/lerobot,thu-ml/RoboticsDiffusionTransformer,NVIDIA/Isaac-GR00T} ；/orgs/unitreerobotics/repos（curl） | 旧账+F60 |
| RTC 论文 | https://arxiv.org/abs/2506.07339（webfetch，NeurIPS 2025） | C23/I180 证据锚 |
| SpecAugment / CFG | https://arxiv.org/abs/1904.08779 ；https://arxiv.org/abs/2207.12598（webfetch） | C22 训练两件套锚 |
| RDT-1B / SmolVLA | https://arxiv.org/abs/2410.07864 ；https://arxiv.org/abs/2506.01844（webfetch） | C21 候选池锚 |
| eGeMAPS / minimum-jerk 经典锚 | https://api.crossref.org/works?query.bibliographic=…（curl ×2，题名/期刊/年份核验） | C22 韵律对照；C23 整形权重 |
| Bing 检索（中文改词） | bing.com/search 实测（curl，结果为词典噪音） | F61 |
| Semantic Scholar 429 / PubMed 反爬 | api.semanticscholar.org（429）；pubmed.ncbi.nlm.nih.gov（JS 挑战） | 核验通道记录：Crossref 为经典文献 fallback |

---

**最值得押注（一句话）**：**C23 SeamDrive 的块缝三件套**——在 T_a 锁死、整块串行消费的接口现实下，把 RTC（NeurIPS 2025）证实的「chunk 边界停顿与 OOD 痉挛」这一系统性劣化源的补救从被 F46 判死的执行端移到完全合法的生成端（首段 30Hz 实测导数 C¹ 拼接 + 尾段接力减速 + 演示分位加加速度限幅），零训练、一周内 example_env 离线可验（E349/E351），与 §6 可信度审查同向，并与 C22 动作韵律、C21 母语基座（WLA-1.0-Base）零成本搭车。
<!-- ARTIFACT:END -->


