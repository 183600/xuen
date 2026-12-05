<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感循环 · 语义地图 / 手眼标定 / 数据规模）· session r1 · 第 1 轮

**本轮随机灵感词**：语义地图、手眼标定、数据规模
**上一轮基础**：无直接继承。状态文件遗留的 UB-G2（轮足机器人 / 推理延迟 / 情感计算）线针对的是另一平台设定（16 执行器轮足、B2-W 型场景），与本轮核实的官方赛事（Unitree G1 人形、32 项桌面操作、泛化评测）不匹配，**本轮起封存 UB-G2 线**，仅将其「异步双通道 + 置信度加权采纳」思想转世到接口工程（见清单 P-07）。本清单为灵感循环新 session 的第 1 版。

## 0. 赛事核实（检索日期：2026-12-05）

| # | 已核实事实 | 来源 |
|---|---|---|
| F1 | UniBot 世界挑战赛为宇树官方赛事：32 项真实世界桌面操作任务（抓取、放置、双手协调），**32,000 演示 episodes、169 小时**；按平均成功率 + 步骤分综合排名；报名-提交-预约测试-真机自动评测的流程 | unibot.unitree.com（首页 / challenges.html） |
| F2 | **官方排行榜页显示「即将发布」，暂无公开成绩**；外部检索（DuckDuckGo，2026-12-05）未见任何公开成绩报道。「榜首成功率 <30%」来自用户给定情报，**未能从官方来源核实**，本轮按其成立处理并持续跟踪 | unibot.unitree.com/leaderboard.html；html.duckduckgo.com 检索结果 |
| F3 | 数据集 = 32 个 `G1_Dex1_*` 数据集（HangCup、PlugCharger、ZipUp、PlugInEthernet、DisconnectEthernet、SpellRobot、ColorArrangement、FoldTowel、PourOutMedicine、SyringeWaterTransfer 等），每个约 1k episodes；LeRobot v3.0；30fps；4 路 640×480 AV1 相机；apache-2.0 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F4 | 数据字段关键点：(a) 头部为**校正立体对** `head_stereo_left/right`；(b) 存在 `state_d435` / `action_d435`——**演示中头部相机位姿被主动控制（主动感知）**；(c) EE 位姿同时给 base 系与 torso 系，另有 `recomputed_ee_valid`（EE 位姿经重算校验）；(d) `pivot[7]`（vx, vy, angle_z, pivot_3..5, height）与 `lower_body[15]`、`waist_action_joint[3]` 并存 | HF unitreerobotics/G1_Dex1_HangCup 数据卡 |
| F5 | 评测接口（unibot_submission）：单 Policy 类暴露 `metadata` / `get_action(obs)` / `reset()`；观测=4 路 RGB（2 头部 + 2 腕部，480×640）+ 双臂 7-DOF + EE pose + 夹爪 + `lower_body[15]` + 语言指令；动作=joint 或 ee 二选一 + 夹爪 + **必返 `action.pivot[7]`**；动作块 `action_chunk_size≥1`；**N 台真机随机评测、需开放 8765 起的 N 个连续端口**（每端口独立进程或共享后端+并发/状态隔离）；**逐步响应延迟及其变异性被记录，可能计入结果可信度展示** | github.com/unitreerobotics/unibot_submission（README，含 §6「Interaction quality」） |
| F6 | 规则手册在飞书（中文/英文两份链接），JS 渲染抓取失败，**五类泛化维度与计分细则未能直接核实**，按任务给定描述（位置/干扰物/背景/未见物品/人为干扰）处理 | unibot.unitree.com/challenges.html → scnhkkqlu12w.feishu.cn/docx/…（2026-12-05 抓取失败） |

**由 F4/F5 得出的三个赛制洞察**（后续所有创新点的地基）：
1. **评测时只有 RGB、没有深度**，但头相机是校正立体对 → 评测端可自行算深度（立体重建），标定模块有物理抓手。
2. **多机评测（N 台、随机顺序）+ 单一模型** → 各台机器的相机外参/安装差异是隐性系统性误差源；谁能让一个模型「感知层面对整机差异不变」，谁就白拿泛化分。
3. **官方演示数据里头相机在动（`action_d435`）** → 赛方认可「主动感知」行为；同时 `pivot` 通道语义未明（pivot_3..5），是接口工程中需向官方确认的高杠杆开关。

## 1. 头部方案画像与瓶颈假设（榜单未公开，以下为推断）

**画像**：竞品大概率是 π0 / OpenVLA-OFT / GR00T N1.5 级 VLA，在 32k episodes 上微调，joint 空间 + 动作块输出，4 路相机原始帧输入。

**瓶颈假设**（对应五类泛化轴）：
- B1（未见物品）：VLA 对训练分布外物品的抓取点泛化弱 → 需要开放词汇感知 + 几何 affordance 先验。
- B2（干扰物）：逐帧 egocentric 特征无时间持续性，干扰物入画即污染特征 → 需要场景级记忆与「注意什么/忽略什么」的显式结构。
- B3（背景/位置）：背景变化破坏低层纹理特征；位置变化叠加多机外参差异，双重放大 → 需要度量统一的典范坐标系。
- B4（精细接触）：PlugCharger / ZipUp / SyringeWaterTransfer / PlugInEthernet 类任务无力觉，纯视觉成功天花板低 → 步骤分主要捞分点，但短期难根治，优先保「接近-对准」质量。
- B5（人为干扰）：评测者拨动物体 → 需要快速重感知与目标重定位，同样指向场景记忆。

**结论**：B1/B2/B3/B5 四条瓶颈都指向同一个缺口——**「稳定的、度量统一的、跨帧持续的场景级感知基座」**。这正是三个灵感词的交汇处。

## 2. 灵感词交叉分析 → 统一命题

三个词不是三个孤立创新点，而是一条感知基座链：

- **手眼标定（词 2）**：机械臂本身就是标定板。episode 开始时双臂处于已知 FK 位姿（obs 直接给出 `*_ee_pose_gripper_base`），在头相机图像里检测夹爪 + 立体深度 → 求头相机外参（AX=XB / PnP 最小二乘）；头↔腕相机特征匹配（LoFTR 类）→ 求腕相机外参。全程无标定板、每台评测机自动完成、秒级。
- **语义地图（词 1）**：在标定出的桌面坐标系里，把头相机双目深度 + 开放词汇检测 + 实例追踪，升维成一张 **metric BEV 语义地图**：每个物品有类别 / 3D 位置 / 外观 embedding / affordance / 不确定度；指令解析出目标槽；被手腕遮挡的物品走遮挡传播（记忆 + 协方差膨胀）。它直接对抗 B2/B5，并把「未见物品」问题拆成「检测任意物品 + 学几何化 affordance」两个更易泛化的子问题。
- **数据规模（词 3）**：有了「标定 + 地图 + 分割掩码」，32k 原始 episodes 可以被 **3D 一致地**增广：换背景（inpainting/重光照）、塞干扰物（贴合透视的 cut-paste）、换物品实例、抖相机位姿（重投影）——每个原始 episode 产出 O(10–100) 个对齐五泛化轴的变体，等效数据放大 1–2 个数量级而零真机时间。同时地图给 VLA 提供稠密辅助监督（图像系抓取/目标关键点头），把「数据规模」同时用于「更多数据」和「更高效用数据」。

**统一命题**：把评测端的「看」重构成 **「自标定 → 典范化 → 语义地图 → 地图条件化策略」** 四级流水线；数据侧用同一套 3D 表示做一致增广。名字：**SC2M（Self-Calibrating Semantic Scene Memory）**。

## 3. 创新点清单（持续迭代 · 第 1 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-01 在线自标定与观测典范化（手眼标定）【本轮新增 · 核心】
- **动机**：F5 的 N 台真机随机评测 + 单模型 ⇒ 单元间相机外参差异是纯亏的系统性误差；官方数据（F4）已提供全部标定所需字段（FK 位姿 + ee pose + 立体对）。
- **差异**：现有 VLA 参赛方案直接吃原始像素，把单元差异当「分布偏移」硬扛；本方案在 `reset()` 里 1–2 秒内完成每机自标定，把所有机器的观测拉齐到同一桌面坐标系。
- **可行性**：高。AX=XB/PnP 均为成熟方法；头相机立体对给深度；腕相机用头↔腕特征匹配。无需任何标定板。
- **资源**：无 GPU 训练需求；实现约 2 人周；标定仅在 episode 开始执行。
- **步骤**：① 表平面 RANSAC + 工作区边界 → 桌面系 W 定义；② 夹爪检测（小 keypoint 网络，用官方数据自监督训练）+ 立体深度 → 多姿态最小二乘解头相机外参；③ LoFTR 头↔腕匹配 → PnP 解腕相机外参；④ 输出典范化算子 K（BEV 单应 + ee pose 坐标变换）。
- **风险**：腕相机与头相机视差过大导致匹配失败（缓解：双臂静置示教位姿态 + 多帧聚合 + 失败时退化为「腕相机不标定、仅作原始视觉上下文」）。
- **状态**：本轮立项，进入深化。

### P-02 桌面 BEV 语义地图记忆（语义地图）【本轮新增 · 核心】
- **动机**：B2/B5（干扰物、人为干扰）是逐帧感知的结构性缺陷；32 任务多为多物体场景（OrganizeBookshelf、SpellRobot、FruitSorting），目标槽必须持久跟踪。
- **差异**：现有 VLA 无显式场景记忆；本方案维护 allocentric 地图：实例（类别/3D 位置/外观/affordance/不确定度）+ 指令解析出的目标槽 + 干扰物集合 + 遮挡传播。
- **可行性**：高。YOLO-World 开放词汇检测 + SGBM/RAFT-Stereo + 匈牙利匹配追踪，均为现成组件；10 Hz 异步线程即可。
- **资源**：单卡推理 ~25–45 ms/帧；训练仅需轻量 keypoint/追踪头。
- **步骤**：① 立体深度管线；② 开放词汇检测 + 掩码（SAM2 Fast）；③ BEV 投影 + 实例追踪 + 目标槽解析（小 LLM 或规则模板）；④ 遮挡传播与不确定度管理。
- **风险**：短基线深度噪声（缓解：平面先验 + 时序滤波）；开放词汇漏检新物品（缓解：腕相机近距二次确认 + 检测器阈值放宽 + 地图侧保守补全）。
- **状态**：本轮立项，进入深化。

### P-03 地图条件化 VLA + 辅助关键点头（架构）【本轮新增】
- **动机**：地图必须「喂给」策略而非仅作外挂；稠密辅助监督提升 32k episodes 的数据利用效率。
- **差异**：现有 VLA 仅吃图像 token；本方案给骨干（π0 类 flow-matching 或 OpenVLA-OFT）追加地图 token（每实例一个 + 目标槽 + 干扰物标记）与 BEV patch token，并加两个辅助头：图像系抓取关键点热图、EE 目标关键点；另加 cycle 一致损失（动作解码的 EE 目标反投影进 BEV 必须落在地图实例上）。
- **可行性**：中高。token 注入在主流 VLA 骨干上都是小改动；辅助头是标准多任务损失。
- **资源**：8×A100/H100 数天微调；LoRA 可省一半。
- **步骤**：① 冻结底座 → 训地图编码器与辅助头；② 全参/LoRA 联训；③ cycle 损失加权调度。
- **风险**：地图-策略信用分配弱（缓解：cycle 损失 + 辅助头 + 课程式注入）；token 挤占视觉容量（缓解：实例 token ≤ 16 个）。
- **状态**：本轮立项，与 P-02 联动。

### P-04 3D 一致数据增广 ×32k（数据规模）【本轮新增】
- **动机**：五泛化轴恰好对应四类可控变化（位置/背景/干扰物/物品）；真机数据不可再采集（无机器人权限），唯一规模化路径是把 169 小时官方数据「结构化放大」。
- **差异**：普通 2D 增广破坏动作-视觉对齐；本方案在「BEV 地图 + 分割掩码 + 标定相机参数」表示上做增广再重渲染，动作轨迹经坐标变换保持 3D 一致。
- **可行性**：中高。透视贴合 cut-paste + 扩散重光照/inpainting + 重投影均为可用工具；一致性由标定保证。
- **资源**：增广管线 GPU 数天；存储 ~1 TB。
- **步骤**：① 每 episode 离线提取地图+掩码+相机参数；② 四类增广算子（背景/干扰物/物品/位姿）；③ 质量过滤（重投影误差 + 检测器一致性）。
- **风险**：增广伪影造成域差距（缓解：增广强度课程 + 真实数据混比 ≥30%）；扩散编辑改变物体身份导致标签漂移（缓解：仅对非任务关键区域做生成式编辑）。
- **状态**：本轮立项。

### P-05 评测槽位数据飞轮（数据规模 · 合规冻结）【本轮新增 · 冻结】
- **动机**：评测接口本身把 obs 推给选手服务器——每次预约评测都在产出真实评测分布上的轨迹；用地图做伪标签（物品是否到达目标槽）可得稀疏奖励，支持拒绝采样微调（RT 式）。
- **差异**：所有方案都在「测」，没人把评测运行变成「训练数据」。
- **可行性**：技术可行性高；**合规性未知**——规则手册（F6）未能核实是否允许留存评测期数据。
- **资源**：复用 P-03 训练栈。
- **步骤**：先向官方确认合规 → 若允许，两轮评测间做拒绝采样微调 + 失败案例 DAgger（地图显示「近失」的回合）。
- **风险**：过拟合评测场景（评测随机化场景，风险可控但需监控）；违反规则则取消资格。
- **状态**：**冻结**，仅保留设计，合规确认前绝不启用。

### P-06 接触精细任务腕相机微策略（backlog）【保留】
- **动机**：B4。PlugCharger/ZipUp 等任务的「最后一厘米」。
- **差异**：主 VLA 输出粗目标 → 腕相机近距微策略（小 CNN + 闭环伺服）接管插入/拉链段；两段式架构。
- **可行性**：中；段切换判据（地图状态：夹爪已闭合+EE 在目标邻域）可定义。
- **状态**：backlog，待 P-01~04 主线见效后启动（避免首轮摊子过大）。

### P-07 推理服务与接口工程：共享后端 + 时间集成 + 量化（接口工程）【本轮新增】
- **动机**：F5 §6：逐步延迟及其变异计入结果可信度；N 端口共享后端需并发与状态隔离；动作块间平滑度影响执行质量。
- **差异**：把 UB-G2 遗产的「异步双通道 + 置信度加权采纳」转世为：感知线程（地图）异步于策略推理；动作块重叠 + 指数时间集成抑制抖动；FP8/INT8 量化 + 连续批处理稳定尾延迟。
- **可行性**：高，纯工程。
- **步骤**：① 每端口轻量 ws worker + 全局 batched 推理服务；② per-port episode 状态隔离（reset/历史）；③ `obs_delta_indices` 最小化（只订 4 相机 + 3 帧状态历史）+ `image_resize` 降载；④ 尾延迟监控。
- **风险**：并发下 GPU 排队导致尾延迟（缓解：保守并发上限 + 每端口软超时回放上一动作块尾部）。
- **状态**：本轮立项，随 P-03 落地。

**修剪记录**：UB-G2 全线（轮足/情感计算）因平台不匹配封存；其可迁移思想仅保留 P-07 一条。

## 4. 形式化骨架

### 定义 1（评测形式化）
评测为部分可观测 MDP：策略 $\pi_\theta(a_t \mid o_{t-k:t}, \ell)$，$\ell$ 为语言指令；泛化轴 $g \in \{\text{位置},\text{干扰物},\text{背景},\text{未见物品},\text{人为干扰}\}$；得分 = 平均成功率 ⊕ 步骤分（分步给分，满分 100）。SC2M 引入内部状态 $M_t$，策略变为 $\pi_\theta(a_t \mid o_{t-k:t}, M_{t'}, \ell)$，$t'$ 为最近一次地图刷新（异步，新鲜度约束见 P-07）。

### 定义 2（自标定与典范化）
桌面系 $W$：原点为桌面中心、$z$ 轴向上、$x$ 轴沿机器人基座朝向。episode 开始时双臂静置于已知位姿 $q^{(j)}$，obs 给出 FK 末端位姿 $p_B^{(j)} \in \mathbb{R}^3$（基座系）；头相机图像中检测夹爪得像素 $u^{(j)}$，立体对校正后深度 $d^{(j)}$ → 相机系 3D 点 $p_C^{(j)}$。头相机外参 $(R_h, t_h)$ 由最小二乘
$$(R_h, t_h) = \arg\min_{R \in SO(3),\, t} \sum_j \| R\, p_C^{(j)} + t - p_B^{(j)} \|^2$$
解出（即在线手眼标定，无标定板）。腕相机外参同理：头↔腕静止场景特征匹配点对 $\{(p_C^{(i)}, p_{Cw}^{(i)})\}$ 代入同式。**典范化算子** $\mathcal{K}$：把头相机图像经桌面平面单应重投为 metric BEV（δ=5mm/px），并把 `*_ee_pose_gripper_base` 表达到 $W$。

### 定义 3（语义地图）
$$M_t = \{(\hat c_i, \hat p_i, \hat b_i, \phi_i, a_i, \Sigma_i)\}_{i=1}^{n_t} \;\cup\; S_{\text{goal}}(\ell) \;\cup\; D_t$$
其中实例 $i$：类别、$W$ 系 3D 位置、bbox、外观 embedding、affordance（抓取点分布）、协方差；$S_{\text{goal}}(\ell)$ 为指令解析出的目标槽集合；$D_t$ 为干扰物集合。更新：匈牙利匹配（BEV IoU + 外观余弦）→ 卡尔曼式位置更新；遮挡时位置 dead-reckoning、$\Sigma$ 膨胀；$\Sigma$ 超限实例仅提供低权重 token。

### 定义 4（地图条件化策略）
$$\pi_\theta(a_t \mid o_{t-k:t},\, \text{Enc}_\phi(M_{t'}),\, \ell), \quad \text{Enc}_\phi(M) = [\,z_{i_1},\dots,z_{i_n},\, z^{S}_{\text{goal}},\, z^{D},\, \text{BEV patches}\,]$$
辅助头：图像系抓取关键点热图 $H_{\text{grasp}}$、EE 目标关键点 $H_{\text{ee}}$；cycle 损失 $L_{\text{cyc}} = \mathrm{Chamfer}(\text{BEV}(\hat p^{\text{ee}}_{\text{decode}}),\, \{\hat p_i\})$。

### 定义 5（3D 一致增广算子）
$\mathcal{A} = \{A_{\text{bg}}, A_{\text{dist}}, A_{\text{obj}}, A_{\text{pose}}\}$，均定义在（原始帧 + 掩码 + 地图 + 标定参数）上：$A_{\text{bg}}$ 换背景（inpainting/重光照）、$A_{\text{dist}}$ 插入干扰物（透视贴合 cut-paste）、$A_{\text{obj}}$ 替换任务无关/任务物品外观（保几何）、$A_{\text{pose}}$ 相机位姿抖动（重投影）。动作与状态经坐标变换保持 3D 一致，故监督信号不漂移。

### 命题 1（标定误差传播与整机不变性）
设自标定后残差为旋转 $\epsilon_R$、平移 $\epsilon_t$，头相机距桌面高 $h$，则 BEV 位置误差
$$\|\Delta p_W\| \le \epsilon_t + \epsilon_R \cdot h + \epsilon_{\text{depth}}$$
取 $\epsilon_R \le 1^\circ,\ \epsilon_t \le 5\,\text{mm},\ h \approx 1.1\,\text{m}$ 得 $\|\Delta p_W\| \lesssim 2.5\,\text{cm}$（与手部抓取容差同量级）。关键性质：典范化把 N 台评测机的观测分布**拉齐到同一 $W$ 系分布**——单元差异从「策略必须吸收的分布偏移」变为「感知模块内部一个有界的、可估计的误差项」。若策略对 $W$ 系输入 $L_p$-Lipschitz，则成功率损失被 $L_p \cdot \|\Delta p_W\|$ 一致地界住，且**与具体哪台机器无关**。

### 命题 2（干扰物抑制的信息论证）
标准 VLA 的输入互信息含非任务变异项 $I(o; \text{背景}, \text{干扰物})$；SC2M 把干扰物身份编码进 $z^D$ 并施加注意力偏置，等效于策略的充分统计量从 $o$ 收缩到 $(o \downarrow M\setminus D_t)$。训练分布经 $A_{\text{dist}}$ 增广后，背景/干扰物边缘分布被随机化，$I$ 项被显式最小化（与 VIB 同型论证）：策略的互信息预算被重定向到「实例位置 × 目标槽」这一任务充分统计量上。这是 B2/B3 轴泛化增益的机制解释。

## 5. 本轮最大风险

**一句话**：整条 SC2M 链条的收益都押在「评测端立体对 + FK 位姿足以支撑 cm 级自标定」这一假设上——若官方头相机基线过短或评测端图像与数据集校正参数不一致（假设 A1 未验证），标定误差将超过抓取容差并连带地图失准；因此下周第一优先级是用官方数据复现标定管线并测残差分布，在拿到真机评测前把 $\epsilon_R, \epsilon_t$ 的可达范围变成实测数字，而不是设计假设。

## 6. 外部信息来源（检索日期 2026-12-05）

1. UniBot 世界挑战赛官网（赛事愿景/任务集/榜单）：https://unibot.unitree.com ；challenges.html；leaderboard.html
2. 参赛规则手册（飞书，未能抓取正文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中文）、https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英文）
3. 提交模板与接口规范：https://github.com/unitreerobotics/unibot_submission
4. 官方数据集合集与数据卡：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
5. 外部检索（榜单/新闻，无公开成绩）：html.duckduckgo.com，关键词「UniBot-V1 challenge Unitree leaderboard」「UniBot Unitree 挑战赛 成功率」
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R1 产物：SC2M——自标定 · 桌面语义地图 · 地图条件化 VLA（Self-Calibrating Semantic Scene Memory）

> **灵感循环**：语义地图 / 手眼标定 / 数据规模（session r1 · 第 1 轮）
> **算法名称**：SC2M-VLA
> **核心思想**：把评测端的「看」重构为四级流水线——**episode 开始在线自标定（无标定板）→ 观测典范化到统一桌面坐标系 → metric BEV 语义地图（跨帧持续 + 目标槽 + 干扰物折扣）→ 地图 token 注入 VLA 并施加稠密辅助监督**；数据侧用同一套 3D 表示对 32k 官方 episodes 做 3D 一致增广，把「数据规模」变成对齐五泛化轴的结构化放大。
> **对接赛事**：Unitree UniBot-V1（G1、32 任务、五泛化轴、N 机随机评测、8765 起 N 端口、延迟计入可信度）——来源与检索日期见想法区 §0/§6。

---

## 0. 系统总览与接口对接

```
评测端（N 台 G1，obs 经网络推给选手服务器，8765..8765+N-1）
   │  obs: cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist (RGB)
   │       left/right_arm[7], *_ee_pose_gripper_base[6], *_gripper[1], lower_body[15], language
   ▼
┌────────────────────────── 选手服务器（共享推理后端） ──────────────────────────┐
│  ws worker ×N（每端口一个，per-episode 状态隔离）                              │
│      │                                                                       │
│      ├── [A] 自标定与典范化（reset() 时执行一次，1–2 s，非评分时段）            │
│      │       头相机外参 (R_h,t_h) ← 夹爪检测 + 立体深度 + FK 最小二乘           │
│      │       腕相机外参 ← 头↔腕特征匹配 + PnP；输出典范化算子 K               │
│      │                                                                       │
│      ├── [B] 语义地图线程（异步 ~10 Hz，不阻塞策略路径）                        │
│      │       立体深度(SGBM/RAFT-Stereo) + YOLO-World 开放词汇 + SAM2 掩码      │
│      │       → BEV 投影 → 匈牙利实例追踪 → M_t（实例+目标槽+干扰物+协方差）     │
│      │                                                                       │
│      └── [C] VLA 策略路径（每 get_action 调用一次）                            │
│              π_θ(a | o_{t-k:t}, Enc_φ(M_{t'}), ℓ)  + 辅助关键点头              │
│              动作块 T_a=16，重叠 + 指数时间集成；FP8 量化 + 连续批处理           │
└──────────────────────────────────────────────────────────────────────────────┘
   │  action: action.left_arm/right_arm[7] (joint 空间) + *_gripper[1] + pivot[7]
   ▼
```

**接口选型**（依据 F5）：
- `control_space = "joint"`（官方数据原生双标注 joint+ee，joint 对标定误差更鲁棒；ee 模式作为第二提交备选）。
- `obs_delta_indices`：4 相机各 `[0]`；`*_arm` `[-3,-2,0]`；`*_ee_pose_gripper_base` `[0]`；`*_gripper` `[-3,0]`；`lower_body` `[0]`；`language` `[0]`——最小订阅降带宽。
- `image_resize`：全部 4 相机 → `[256, 320]`（骨干内再中心裁剪 224）。
- `action_chunk_size = 16`（30 fps ⇒ 单次调用预算 ~533 ms，实际目标 ≤150 ms，留 3× 裕度）。
- `action.pivot[7]`：**未验证字段**。pivot_3..5 语义未知（疑为腰部/头部控制，对应数据集 `waist_action_joint`/`action_d435`）。v1 策略：输出训练数据中该通道的逐任务均值（保守回放），同时向官方渠道确认语义后再启用主动相机/腰部控制（潜在加分项，见清单 P-07 跟进）。

## 1. 模块规格

### 模块 A：在线自标定与典范化（对应灵感词「手眼标定」）
| 项 | 规格 |
|---|---|
| 触发 | `reset()` 调用时执行一次；多帧聚合（双臂 3 个已知静置位姿 × 每位姿 5 帧检测平均） |
| 头相机标定 | 对每个静置位姿 j：FK 得 $p_B^{(j)}$（`*_ee_pose_gripper_base` 直接给出）；夹爪 keypoint 网（4 点：左右指尖+腕心+标记点）检测像素 $u^{(j)}$；校正立体对 SGBM 取深度 $d^{(j)}$；最小二乘解 $(R_h, t_h)$；RANSAC 剔除外点 |
| 腕相机标定 | 头↔腕静止场景 LoFTR 匹配 ≥50 对 → 已知头外参下 PnP 解 $(R_{w}, t_{w})$；匹配不足（<30 对）时**降级**：腕相机不参与度量计算，仅作原始视觉上下文（干净回退，不阻塞） |
| 典范化 K | 桌面平面拟合 → $W$ 系定义（原点=工作区中心）→ 头相机图像经平面单应重投 metric BEV（5 mm/px，覆盖 1.2 m × 0.8 m）；`ee_pose` 与动作在 $W$ 系表达 |
| 自检 | 标定后用「重投影残差中位数」自检：>15 mm 则重采一轮；仍失败则该机回退到「无标定模式」（直接用原始观测喂 VLA，等价于竞品基线，保证可用性） |

### 模块 B：BEV 语义地图（对应灵感词「语义地图」）
| 项 | 规格 |
|---|---|
| 频率 | 异步 10 Hz（观测流 30 Hz 降采样），地图刷新与策略解耦，`t'` 为最近刷新时刻（新鲜度随 P-07 一起管理） |
| 感知 | RAFT-Stereo-small（或 SGBM@320×240）深度；YOLO-World-S 开放词汇检测（词表 = 32 任务物品名 + 「object」兜底类）；SAM2-Fast 实例掩码 |
| 地图状态 | $M_t = \{(\hat c_i, \hat p_i, \hat b_i, \phi_i, a_i, \Sigma_i)\} \cup S_{\text{goal}}(\ell) \cup D_t$；追踪：匈牙利（BEV IoU≥0.3 ∧ 外观余弦≥0.5）；位置卡尔曼平滑 |
| 目标槽 | 指令 → 槽位模板（小解析器 + 兜底 LLM-1B 离线批处理，非实时路径）：「把 X 放到 Y」→ $S_{\text{goal}}=\{\text{src}(X), \text{dst}(Y)\}$；Y 为容器/区域实例时绑定其 $\hat p$ 并随实例移动更新 |
| 遮挡传播 | 实例被腕/手遮挡 → 保持 $\hat p$ 不变、$\Sigma$ 按运动模型膨胀；连续 3 s 未重观测 → 状态降级为 `stale`（token 权重 ×0.3） |
| 干扰物集合 $D_t$ | 不在 $S_{\text{goal}}$ 且与任务无关的实例 → 打 `distractor` 标记，注入策略时施加注意力偏置 |

### 模块 C：地图条件化 VLA（架构）
- 底座：π0 类 flow-matching 3B（首选，官方数据 30fps/块状动作契合）或 OpenVLA-OFT 7B LoRA（备选）。
- 注入：实例 token $z_i = \text{MLP}(\hat c_i, \hat p_i/\text{norm}, \phi_i, \Sigma_i)$（≤16 个）+ 目标槽 token + 干扰物 token + BEV 图（256×160 → ViT patch 8×5=40 token）拼入 cross-attention 层。
- 辅助头（稠密监督，提数据效率）：① 图像系抓取关键点热图（ supervision 来自官方 episodes 的夹爪闭合时刻 ee pose 反投影）；② EE 目标关键点（来自放置时刻）。损失 $\mathcal{L} = \mathcal{L}_{\text{flow}} + \lambda_1 \mathcal{L}_{\text{kp}} + \lambda_2 \mathcal{L}_{\text{cyc}}$，$\mathcal{L}_{\text{cyc}}$ = 解码 EE 目标反投影进 BEV 与地图实例位置的 Chamfer 距离（地图仅作监督时以增广前原地图为准）。
- 训练：阶段① 冻结底座训注入层+辅助头（1 天）；阶段② LoRA 全联训（2–3 天，8×A100）。

### 模块 D：3D 一致增广管线（对应灵感词「数据规模」）
离线一次性处理 32k episodes（~6.1M 帧）：
1. 每 episode 提取（帧 + SAM2 掩码 + 地图 + 标定参数）缓存；
2. 算子：$A_{\text{bg}}$ 背景 inpainting（SDXL-inpaint + 重光照一致化）；$A_{\text{dist}}$ 干扰物 cut-paste（透视贴合 + 阴影合成，物体来自跨数据集物品库）；$A_{\text{obj}}$ 任务物品外观替换（保几何：仅改纹理/颜色，物品身份标签不漂移）；$A_{\text{pose}}$ 相机位姿抖动（±3 cm / ±5°，重投影渲染）；
3. 每 episode 采样 8–32 个变体，动作/状态经 $W$ 系坐标变换保持一致；
4. 质量门：重投影误差 >2 px 或检测器一致性下降 >20% 的变体丢弃；
5. 产出等效 0.3–1M episodes 的训练集，五泛化轴全覆盖（位置轴主要靠 $A_{\text{pose}}$ + 天然多 episode 位置多样性 + 典范化）。

### 模块 E：评测槽位数据飞轮【冻结——合规确认前不启用】
技术设计就绪（评测 obs 落盘 + 地图伪标签「物品是否到达目标槽」+ 拒绝采样微调），启用前置条件：官方书面确认允许留存评测期数据。仅作为清单项保留。

### 模块 F：服务工程（对应 F5 §6 延迟可信度）
- N 端口 = N 个轻量 ws worker + 1 个共享 batched 推理后端（连续批处理，最大并发 = GPU 显存上限的 70%）；per-port 字典隔离 `reset()` 与历史缓冲。
- 稳定性：动作块重叠执行 + 指数时间集成（后块权重大）；软超时 250 ms，超时回放上一动作块尾部（保证输出连续、无异常值——直接服务「结果可信度」条款）。
- 量化：FP8 权重 + INT8 KV；TensorRT-LLM/自定义 CUDA graph；目标 p99 单步延迟 ≤150 ms。

## 2. 伪代码

```python
class SC2MPolicy:                                   # 对接 unibot_submission 接口
    def __init__(self):
        self.vla      = load_vla("pi0_3b_sc2m", fp8=True)
        self.det      = YOLOWorldS(class_names=TASK_OBJECTS + ["object"])
        self.stereo   = RAFTStereoSmall()           # 头相机校正立体对 → 深度
        self.matcher  = LoFTR()                     # 头↔腕匹配（仅标定用）
        self.kpnet    = GripperKeypointNet()        # 夹爪 4 点检测
        self.maps     = {}                          # port_id -> SemanticMap
        self.cals     = {}                          # port_id -> Calibration

    @property
    def metadata(self):
        return dict(control_space="joint",
                    obs_delta_indices={
                        "observation.language": [0],
                        "observation.images.cam_left_high":  [0],
                        "observation.images.cam_right_high": [0],
                        "observation.images.cam_left_wrist": [0],
                        "observation.images.cam_right_wrist":[0],
                        "observation.state.left_arm":  [-3, -2, 0],
                        "observation.state.right_arm": [-3, -2, 0],
                        "observation.state.left_ee_pose_gripper_base":  [0],
                        "observation.state.right_ee_pose_gripper_base": [0],
                        "observation.state.left_gripper":  [-3, 0],
                        "observation.state.right_gripper": [-3, 0],
                        "observation.state.lower_body": [0]},
                    image_resize={k: [256, 320] for k in IMG_KEYS},
                    action_chunk_size=16,
                    token=self.token)

    def reset(self, port_id):                        # 每回合开始：自标定（≈1–2 s）
        frames = collect_static_frames(port_id, n_poses=3, k=5)   # 双臂已知静置位姿
        cal = calibrate(frames, self.kpnet, self.stereo, self.matcher)
        #  cal: (R_h, t_h, R_w, t_w, table_plane, K_bev) + 自检残差
        if cal.reproj_median > 15mm:                 # 自检失败 → 重采一轮
            frames = collect_static_frames(port_id, n_poses=3, k=5)
            cal = calibrate(frames, self.kpnet, self.stereo, self.matcher)
        self.cals[port_id]  = cal                    # 仍失败 → cal.degraded=True（无标定回退）
        self.maps[port_id]  = SemanticMap(table=cal.table_plane, goal_slots=None)

    def get_action(self, obs):                       # 评测主路径
        pid   = current_port()
        cal   = self.cals[pid]; mp = self.maps[pid]
        bev   = cal.canonicalize(obs) if not cal.degraded else None   # metric BEV + W 系 ee
        if mp.needs_refresh():                       # 异步地图线程的结果缓存；策略不等待
            mp.update_async(bev, self.det, self.stereo, obs.language)
        M = mp.latest()                              # M_{t'}：最近一次刷新的地图
        chunk = self.vla.act(obs, M, obs.language,   # 地图 token 注入 + 辅助头仅训练用
                             T_a=16)
        chunk = temporal_ensemble(chunk, self.prev_chunk_tail)        # 重叠+指数集成
        self.prev_chunk_tail = tail(chunk)
        return {                                     # joint 空间 + 必返 pivot
            "meta.token": self.token,
            "action.left_arm":  chunk.left_arm,      # (16, 7)
            "action.right_arm": chunk.right_arm,     # (16, 7)
            "action.left_gripper":  chunk.left_gripper,
            "action.right_gripper": chunk.right_gripper,
            "action.pivot": per_task_mean_pivot(obs.language),   # v1 保守均值；语义待官方确认
        }


def calibrate(frames, kpnet, stereo, matcher):
    # ① 头相机外参：AX=XB 式在线手眼标定（无标定板）
    corr = []
    for pose_j, (img_h, ee_B) in frames:             # ee_B: FK 末端位姿(基座系, obs 给出)
        kps   = kpnet(img_h)                         # 夹爪 4 点像素
        depth = stereo.disparity_depth(img_h)        # 校正立体对 → 深度
        p_C   = backproject(kps, depth)              # 相机系 3D 点
        corr.append((p_C, ee_B.position))
    R_h, t_h = ransac_abs_quat(corr)                 # min Σ||R·p_C + t − p_B||²
    # ② 腕相机外参：头↔腕静止场景匹配 + PnP；失败 → 腕相机降级为纯视觉上下文
    matches = matcher(img_head_static, img_wrist_static)
    R_w, t_w = pnp(matches, R_h, t_h) if len(matches) >= 30 else DEGRADED
    # ③ 桌面系与典范化算子
    plane = ransac_plane(stereo.pointcloud(img_head_static))      # 桌面平面
    K_bev = homography_to_table_top(plane, R_h, t_h, res=5*mm)    # metric BEV 单应
    return Calibration(R_h, t_h, R_w, t_w, plane, K_bev,
                       reproj_median=median_residual(corr, R_h, t_h))

def SemanticMap_update(bev, det, lang):              # 异步 10 Hz
    dets  = det(bev.rgb) + wrist_closeup_dets()      # 开放词汇 + 腕相机近距二次确认
    insts = project_to_bev(dets, depth)              # W 系 3D 实例
    match = hungarian(insts, prev, iou≥0.3, cos≥0.5) # 追踪 + 卡尔曼平滑
    for i in unobserved_3s(match): mark_stale(i)     # 遮挡传播：Σ 膨胀 / stale
    S_goal = parse_goal_slots(lang, match)           # 「把 X 放到 Y」→ src/dst 槽
    D      = {i for i in match if i.cls not in S_goal.objects}    # 干扰物集合
    return MapState(match, S_goal, D)
```

## 3. 形式化要点（完整推导见想法区 §4）

- **命题 1（标定误差传播与整机不变性）**：$\|\Delta p_W\| \le \epsilon_t + \epsilon_R h + \epsilon_{\text{depth}} \approx 2.5\,\text{cm}$（$\epsilon_R\le1^\circ, \epsilon_t\le5\,\text{mm}, h\approx1.1\,\text{m}$）。典范化使 N 台机器的观测分布拉齐到同一 $W$ 系分布；策略 $L_p$-Lipschitz 时成功率损失被 $L_p\|\Delta p_W\|$ 一致界住且与具体机器无关——这是「多机随机评测 + 单模型」赛制下把单元差异从策略侧移到感知侧的结构性收益。
- **命题 2（干扰物抑制的信息论证）**：增广随机化背景/干扰物边缘分布 + $z^D$ 注意力偏置 ⇒ 策略输入互信息中非任务变异项 $I(o;\text{背景},\text{干扰物})$ 被显式最小化（VIB 同型），互信息预算重定向到「实例位置 × 目标槽」任务充分统计量——B2/B3 轴泛化增益的机制解释。
- **延迟预算**（A100 级）：立体深度 10–15 ms、检测 15–25 ms、追踪 <1 ms、地图编码 <2 ms——全部在异步地图线程；策略路径仅「取缓存地图 + VLA 前向」：FP8 π0-3B、chunk 16 ⇒ 目标 80–150 ms/调用，p99 ≤150 ms，满足 533 ms 硬预算且余量 ≥3×；时间集成保证输出连续，直接服务 §6 可信度条款。

## 4. 实验设计

### E1 离线 replay 泛化协议（关键评估台，真机评测前的主战场）
在官方 32k episodes 上构造四个 held-out 轴的验证集：
- **未见物品**：按物品类别分层留出（如整个物品家族不进训练）；
- **背景**：原始帧做扩散背景替换后作为「新场景」验证；
- **干扰物**：重放时在回放轨迹旁注入干扰物实例（$A_{\text{dist}}$ 生成的干净变体做 GT）；
- **位置/整机差异**：对验证集注入合成外参扰动（$\epsilon_R\in[0,2^\circ], \epsilon_t\in[0,2\,\text{cm}]$），比较「有/无典范化」的策略输入分布距离（MMD）与动作误差。
指标：分轴成功率代理（动作终态与 GT 轨迹的 EE 距离阈值判定）、辅助头命中率、MMD。

### E2 消融（2 底座 × 5 消融）
| 配置 | 预期 |
|---|---|
| 底座 VLA（π0-3B / OpenVLA-OFT，纯原始帧） | 基线 |
| + 自标定典范化（P-01） | 位置/整机轴显著增益；外参扰动下 MMD 下降 |
| + 语义地图（P-02，无增广） | 干扰物/人为干扰轴增益 |
| + 3D 增广（P-04） | 背景/未见物品轴增益 |
| + 辅助头 + cycle（P-03） | 数据效率：同等数据下全部轴小幅增益 |
| SC2M 全量 | **预期最佳**；分轴增益可分解归因 |

### E3 真机评测协议（预约测试槽）
- 首测目标：全 32 任务走通 + 分任务成功率/步骤分基线；重点记录 per-task 失败模式（接近失败 vs 抓取失败 vs 放置失败 vs 干扰致失败）。
- 关键指标（SC2M 特有）：**per-unit 成功率方差**（标定价值的直接证据）、p99 单步延迟、动作异常率、重置标定耗时。
- 迭代节奏：每轮评测 → 失败模式归因 → 回到 E1/E2 定位改进轴 → 微调 → 下轮评测。

### E4 服务压测
N=3 端口并发 + 人为延迟抖动注入；验证软超时回放、per-port 状态隔离、p99 延迟稳定性（对照 F5 §6 条款）。

## 5. 资源预算
| 项 | 量 |
|---|---|
| 训练 | 8×A100-80G：阶段① 1 天 + 阶段② 2–3 天；LoRA 备选减半 |
| 增广管线 | 8×A100 数天（一次性）；存储 ~1 TB |
| 推理服务 | 2×A100/H100（评测机本地部署；N=3 共享后端） |
| 人力 | 标定+地图模块 ~2 人周；VLA 训练栈 ~2 人周；服务工程 ~1 人周 |

## 6. 创新点清单状态表（跨轮维护，详单见想法区 §3）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | **立项深化** | 官方数据复现标定管线，实测 $\epsilon_R,\epsilon_t$ 残差分布 |
| P-02 | 桌面 BEV 语义地图 | **立项深化** | 深度/检测/追踪管线在 3 个任务数据上打通 |
| P-03 | 地图条件化 VLA + 辅助头 | 立项 | 阶段① 冻结底座训练 |
| P-04 | 3D 一致增广 ×32k | 立项 | 增广算子原型 + 质量门 |
| P-05 | 评测数据飞轮 | **冻结**（合规未确认） | 向官方确认评测数据留存规则 |
| P-06 | 接触精细任务腕相机微策略 | backlog | 主线见效后启动 |
| P-07 | 服务工程：共享后端+时间集成+量化 | 立项 | 与 P-03 同步落地；确认 pivot_3..5 语义 |

## 7. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V101 | 头相机短基线深度噪声 / 评测端图像校正参数与数据集不一致（假设 A1 未验证） | 标定自检 + 残差门限；平面先验 + 时序滤波 | 无标定回退模式（等价竞品基线） |
| R-V102 | 开放词汇漏检未见物品 | 「object」兜底类 + 腕相机近距二次确认 + 检测阈值放宽 | 地图降级为纯 BEV 点云 |
| R-V103 | 地图-策略信用分配弱，token 注入不涨分 | cycle 损失 + 辅助头 + 课程注入；E2 消融定位 | 地图仅用于干扰物注意力偏置（最小有效形态） |
| R-V104 | 增广伪影造成域差距 | 强度课程 + 真实数据混比 ≥30% + 质量门 | 仅保留 $A_{\text{pose}}$（几何类零伪影增广） |
| R-V105 | pivot_3..5 语义未知导致底座/头部错误动作 | v1 输出数据均值；向官方确认 | 置零 |
| R-V106 | 共享后端并发导致尾延迟尖峰 | 保守并发上限 + 每端口软超时回放 | 每端口独立进程（N 份模型副本，N 小时可承受） |
| R-V107 | LoFTR 头↔腕匹配失败率高 | 双臂静置示教位 + 多帧聚合 | 腕相机不标定，仅作原始视觉上下文 |
| R-V108 | 地图刷新滞后（t' 过旧）误导策略 | 新鲜度阈值 + stale 实例降权（与 P-07 新鲜度管理合并） | 关闭地图注入，退回纯视觉 |

## 8. 本轮最值得押注的创新点

**一句话**：把「手眼标定」从实验室前置工序改造成评测现场每台机器 reset() 时的**在线自标定与观测典范化**（P-01）——它是 SC2M 链条的地基、唯一同时改善「位置/背景/干扰物/未见物品」四轴与「多机一致性」的结构性创新，且完全建立在官方数据已给字段（FK 位姿 + 校正立体对）之上，技术风险最低、证据可最先在离线 replay 中验证。

## 9. 来源（检索日期 2026-12-05）
1. https://unibot.unitree.com （首页 / challenges.html / leaderboard.html——榜单「即将发布」）
2. https://github.com/unitreerobotics/unibot_submission （接口规范、N 端口、§6 延迟可信度）
3. https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （数据格式、state_d435/action_d435、校正立体对、Dex1 夹爪）
4. https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （规则手册，JS 渲染抓取失败，泛化维度按任务给定描述处理）
5. DuckDuckGo HTML 检索（2026-12-05）：无公开榜单成绩报道
<!-- ARTIFACT:END -->