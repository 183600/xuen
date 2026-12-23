# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 新循环 R1（灵感词：课程学习 / 关节驱动 / 地形适应）

> 检索日期：2026-12-23。对象确认：「宇树 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1）。检索中再次确认与宇树同站导航下的「世界物理AI大赛」（unitree.com/cn/challenge/World_Physical_AI_Competition，8 大类目含 LOCOMOTION「全地形·极限地形」、年度投入 $10M）是**另一场更宽泛的赛事**——地形适应在那里是字面意义，在我们这条 32 项桌面任务赛道里是隐喻；本循环按用户口径继续锁定 UniBot-V1。
> 新循环首轮，迭代基线 = 上一循环终版 U-RER v2（C1–C6）。本轮按「深化与修剪」推进，主产物为 **U-CAT v1**（UniBot-Curriculum / Actuation / Terrain，C1–C9，详见产物区）。

## 0. 本轮检索的重大突破（相对上一轮的增量）

1. **官方榜单数据接口本轮直接打通**：`leaderboard_data.json` 返回 200（上轮被反爬替换为挑战页 HTML），拿到 **8 模型 × 32 任务的完整成绩矩阵**（逐任务成功率、步骤分、平均时长，共 256 格）。上轮只有 8 行汇总缓存，本轮起"头部方案分析"有真数据可依；上轮标注"推断"的 8 个模型身份全部转正：MolmoAct2 / WALL-OSS-0.5 / DreamZero / Spirit-v1.5 / DM0 / PI-0.5 / GigaBrain-0 / GR00T N1.5。
2. **提交接口 README 全文核实（339 行）**：观测目录 11 键、`obs_delta_indices`（声明式选键 + 任意历史帧栈）、`image_resize` 逐相机、`action_chunk_size ≥ 1` 任意、`control_space` joint/ee **互斥且为提交级固定选择**、`pivot[7]` 下躯干/枢轴目标全程共享可发、token 双重校验、N 端口自 8765、§6 逐步延迟与"返回动作的统计规律"可能随成绩公布。
3. **数据侧**：32 个赛事数据集 `lastModified` 统一为 2026-10-14（批量更新过版本，需 diff 校验）；同一本体下还有一批**非赛事辅助公开集**（Wipe_Table、DiverseManip 双/单臂、DualRobot_Clean_Table、Erase_Board、Bag_Insert 等）——课程轴 A 的现成燃料。
4. **文献侧**：RMA（Rapid Motor Adaptation）谱系三条证据链：腿足（arXiv:2107.04034, RSS 2021）→ 机械臂（arXiv:2312.04670, 2023-12）→ **双臂协调（arXiv:2610.14833, 2026-10-10）**：观测-动作历史 + 双腕深度图条件化的潜在适应模块在 ManiSkill 双臂拾放中保住特权策略性能、零微调迁移到双 Franka；长时程堆叠仍受限——提示把该模块用在"抓持与恢复"而非"全程"。
5. 仍未核实：飞书规则正文（评分公式/评测次数/N）、`runs_data.json`（仍 HTTP 567）、榜单渲染页仍 Coming Soon、32,000 vs 33,276 差集、辅助数据集许可细节。

## 1. 三个灵感词如何被检索改写

### 1.1 课程学习——从"训练方法学"降级为"调度 + 评测聚焦"，但捡回两块硬核

- 检索前的想象：多任务微调按"易→难"排课是标准涨分 trick。
- 检索后的两刀修正：
  - **官方难度与经验难度几乎脱钩**（本轮 256 格矩阵计算）：官方"容易"组跨模型均值 ≈26.0、"中等" ≈24.7、"困难" ≈24.6——梯度近零；全榜最难的 T26 插网线（17.7）是"中等"，第 4 难的 T17 整理文具（22.5）是"容易"，而"困难"的 T05 拔网线（26.8）反而中游。**课程排序的难度必须来自经验矩阵（榜单 + 自有回放），不是任务 JSON 的标签**。
  - **课程 × VLA 微调的直接公开证据几乎为零**（arXiv 检索 2026-12-23 未命中；RMA/课程经典谱系成立但多在 RL/腿足）→ C7 不做"分阶段大训练"的豪赌，改为**采样调度 + 成功门控 + 评测聚焦**：成本是改 sampler，收益可用 E9 消融证伪。
- 保留下来的硬核：**score_steps 对齐的相位课程**（官方 76 个评分点天然是 2–5 级课程脚手架，与 C1/C2 复用同一资产）；**扰动幅度反向课程**（为第 5 类"人为干扰"合成由小到大的恢复训练分布，Florensa 式反向课程的操作版）。

### 1.2 关节驱动——"chunk 内双空间切换"被接口证伪，换成四件真实杠杆

- 检索前的想象：按相位在 joint 与 ee 之间切换解码。
- 检索后的修正：README 明确 `control_space` 是**提交级互斥、整场评测固定**——原想法被接口直接杀死，进修剪清单。真实的杠杆是四件：
  1. **joint vs ee 的提交级 bake-off**（E10）：数据双空间齐备，共享 trunk 双头联合训练（互为辅助监督），推理只回声明空间——这是一个此前没人公开讨论过的、信息量巨大的一比特决策；
  2. **动作塑形层**：min-jerk 重定时 + 三阶差分（jerk）惩罚 + 异常值清洗。官方 §6 记录并可能公布"返回动作的统计规律"，平滑动作同时服务可信度与物理合理性（Flash & Hogan 1985 的最小急动度轨迹是人体运动的原语）；found34 审计的全部根因都发生在动作-执行交界处，塑形层是廉价保险；
  3. **夹爪是唯一"力觉"通道**：Dex1 量程 5.5→0，cmd/meas 差分签名 = 接触验证器的信号源（C1 的物理层，found34 的 `close_cmd_max` 校准惨案就是这一层的反例）；
  4. **pivot[7] 全程可用**：下躯干/枢轴目标是双模式共享动作键——这是"手臂工作域的地形适应"通道：够远处的物体时重心/躯干先行（与数据中 torso/waist/lower_body 字段闭环）。

### 1.3 地形适应——字面地形属于 LOCOMOTION 赛道，我们的地形是五类泛化场景

- 检索前的担心：桌面赛道用不上地形适应，本词可能浪费。
- 检索后的修正：字面地形属于 World Physical AI Competition 的 LOCOMOTION 类目（已核实）；**UniBot 的"地形"是五类泛化场景**（位置变化/干扰物存在/桌面背景差异/未见物品/人为干扰，凤凰网 2026-07-10 报道核实口径）。腿足地形适应三件套全部有操作对应物：
  - 地形课程 → **扰动幅度反向课程**（轴 C）；
  - 特权教师→学生蒸馏（Lee et al., Science Robotics 2020）→ **rubric/接触标签作特权信号**蒸馏进视觉策略（C1 的标签复用）；
  - **RMA 潜在适应模块** → 接口原生支持 `obs_delta_indices` 栈任意本体历史帧——**评估端免费送历史**，z_t = h(proprio 历史, obs) 条件化动作专家，实现成本极低；2610.14833 给出双臂可行性证据与边界（长时程堆叠仍受限）。
- 另一个画面：**桌面对手臂而言的"地形"是可达集**。位置变化泛化 = 工作域边界的地形，pivot[7] + torso/waist 就是越障机构；这与数据里 `ee_pose_gripper_base`（相对 torso/base 两套）的存留互相印证。

## 2. 本轮榜单矩阵给出的三个战略事实

1. **公开步骤分矩阵是"低信息"的，成功率几乎唯一**：逐任务 step_score 精确等于 `c_m × SR_task`（256/256 格核验通过，c_m = avg_step/avg_SR 每模型恒定），故公开矩阵实际只含逐任务 SR + 每模型一个标量 c∈[1.305,1.371]。c 的含义是**失败偏晚程度**（失败时保留的部分分比例；GR00T 1.371 失败最晚、GigaBrain 1.305 最早）。策略含义：先涨 SR（主导）；"让失败变晚"（C1 截断 + C8 塑形）只有 ~5% 相对上界，但免费。
2. **失败质量偏早期**：榜首 MolmoAct2 的 c=1.313 接近最低——它靠纯 SR 赢，失败者多数倒在早期相位（接近/抓取）；与 found34 "10 任务 supervisor 从未收到闭合指令"同构。**验证/塑形的收益点在早期相位，不在终局**。
3. **任务干预分两类**（本轮新分析框架）：
   - **高方差类**（spread = max−min top：T01 挂杯 29.4 / T30 便签 27.0 / T06 颜色排列 25.9 / T27 碗堆叠 25.0 / T07 相框 24.4 / T17 文具 24.0）——"有的队会做"，逐任务 rubric + 适配可摘，是 C1/C9 的摘果区；
   - **全员卡壳类**（均值最低且 spread 小：T26 插网线 17.7 / T12 开锁 20.1 / T22 拼写 21.8；T09 工具箱 spread 仅 7.9）——系统性瓶颈，集中在接触装配与精密操作，是 C8（执行塑形）与 C9（潜在适应）的主战场。
4. （附）**动态任务** T24 传送带分拣均值 29.1 但 avgDur 58.2s 全榜最长、GigaBrain-0 拿 37.5 全场最高——时间敏感任务可能奖励不同的调度策略，单列观察。

## 3. 本轮核心判断（C7/C8/C9 新增；C1–C6 深化处置）

- **C7 UniCurriculum（课程学习）**：三轴课程——轴 A 辅助语料（G1_Dex1_Wipe_Table / DiverseManip 等同本体公开集）预热；轴 B 经验难度排序（易 + 高方差先，全员卡壳类后期加权重采样）；轴 C 扰动幅度 0→ε 反向课程。实现为 sampler 调度 + C6 回放成功门控，不是分阶段大训练。
- **C8 Actuation-Shaping（关节驱动）**：提交级动作空间 bake-off（joint/ee，共享 trunk 双头联合训练）+ min-jerk/jerk 惩罚塑形层 + 夹爪接触签名模块 + pivot 工作域扩展。
- **C9 Terrain-Robust（地形适应）**：RMA 式潜在适应模块（obs_delta_indices 栈 0.5–1s 本体历史 → z_t 条件化动作专家）+ 视觉地形增广（背景/光照/干扰物粘贴，用泛化 notes 作规格）+ 人为干扰恢复协议（rubric 触发截断重规划）+ 特权蒸馏（rubric/接触标签 → 视觉学生，观察级）。
- C1–C6 保留并深化：C1 升级为 C7 的门控信号源、C9 的特权标签源、C4 的截断调度器与 C6 的计分证据源（**一个资产四处复用，仍是最值得押注的单点**）；C2 增辅助语料混合与增广管线；C5 增补 obs_delta_indices / image_resize 带宽-延迟杠杆与相机键名映射待验证项。

## 4. 形式化（新循环编号 G1–G8）

- G1 经验难度：$d_i = 1-\bar{SR}_i,\ \sigma_i = \max_j SR_{ij}-\min_j SR_{ij}$；干预分类 $\text{class}_i = \text{high-var}[\sigma_i>\sigma_0] \cup \text{stuck}[d_i>d_0 \wedge \sigma_i<\sigma_0]$。
- G2 课程权重：$w_i(t) \propto \exp(d_i/\tau_t)\cdot(1+\lambda\tilde\sigma_i)$，$\tau_t$ 退火；阶段 0 混入辅助语料 $\rho_0\to 0$；阶段 2 加权 stuck 类。
- G3 塑形算子：$\hat a = \mathrm{minjerk}_k(a)$（限幅 + 异常清洗），训练损失 $L = L_{BC} + \lambda_1\|\Delta^3 q\|_2^2 + \lambda_2\|\hat a - a\|_2^2$；**提交的是 $\hat a$**。
- G4 适应模块：$z_t = h_\psi(\text{proprio}_{t-H:t}, o_t)$，$\pi_\theta(a\mid o, z)$；$H\approx 15$–$30$ 帧（0.5–1s），由 obs_delta_indices 免费供给（RMA 谱系：2107.04034 → 2312.04670 → 2610.14833）。
- G5 空间决策：一次提交固定 $s\in\{\text{joint},\text{ee}\}$；训练期双头 $a^{\text{joint}}, a^{\text{ee}}$ 共享 trunk 互为辅助监督，推理只回 $s$（E10 bake-off）。
- G6 pivot 工作域：$p_t = g_\chi(o_t, \hat x^{target})$——远目标先移躯干/重心，再伸手；数据中 torso/waist/lower_body 字段监督。
- G7 评分模型（本轮修订）：公开口径下 $\text{Score}_{pub} \approx (1+c_m)\cdot \overline{SR}$，$c_m\in[1.305,1.371]$ 每模型恒定 → 优化目标 ≈ SR 主导；"让失败变晚"对步骤分的相对上界 ~5%；真综合排序公式待飞书规则核实。
- G8 风险分解：$\text{Risk} = P(\text{课程负迁移})\Delta_A + P(\text{塑形失真})\Delta_B + P(\text{适应模块过拟合 8 队口径})\Delta_C + \text{U-RER v2 原三项（截断误报/量化掉点/跨层不一致）}$。

## 5. 遗留与风险

- 遗留：官方 N 与每任务评测次数（决定方差预算与 c 的置信区间）；runs_data.json 单次运行记录（等反爬解除）；curriculum × VLA 的直接文献（保持弱先验）；2610.14833 的腕部深度图前提能否用 wrist RGB 替代（E11）；32 数据集 2026-10-14 更新内容的 diff；辅助数据集许可。
- 本轮最大风险：**把 8 队快照当真值过拟合**——每格样本量未知，均值差 1–2pt 与 spread 20pt+ 都可能是小样本噪声；若课程排序与任务取舍押在单一快照上会做错功。对策：榜单=先验、自有回放=似然；课程只在 E9 消融显著为正时转正；高方差任务的收益点先在 C1 rubric 本地验证。

## 6. 一句话押注

仍押 **C1（76 个 score_steps 编译的 rubric 验证层）**：本轮三条新证据链——官方难度脱钩（课程需要经验门控）、§6 动作统计公开（塑形需要逐相位真值）、RMA 双臂谱系（适应模块需要特权标签）——全部收敛到这同一资产，它一个资产同时充当 C7 门控、C8/C9 标签、C4 调度与 C6 计分的信号源。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 参赛创新点清单 · 新循环 R1 / U-CAT v1（灵感词：课程学习 / 关节驱动 / 地形适应）

> 赛事对象：宇树 UniBot 世界挑战赛（UniBot-V1，unibot.unitree.com）——Unitree G1 + Dex1 夹爪，32 项真机桌面任务，通才单模型赛道，按平均成功率 + 平均步骤分综合排序。与宇树「世界物理AI大赛」（8 大类目、$10M/年、含 LOCOMOTION 全地形，unitree.com/cn/challenge/World_Physical_AI_Competition）区分，前者为本清单对象（检索日期 2026-12-23 确认并存）。
> 迭代基线：上一循环终版 U-RER v2（C1–C6）。本轮「深化与修剪」，升级为 **U-CAT v1**（C1–C9）。
> 检索日期均为 **2026-12-23**（另注明者除外）。

## 0.1 赛事情报核实（本轮增量）

| # | 事实 | 来源 | 核实状态 |
|---|---|---|---|
| 1 | **官方榜单数据接口打通**：`leaderboard_data.json` 返回 200，含 8 模型 × 32 任务全矩阵（逐任务成功率/步骤分/平均时长，256 格） | https://unibot.unitree.com/leaderboard_data.json | ✅ 已核实（本轮新） |
| 2 | Top8 身份全部转正（上轮为推断）：MolmoAct2、WALL-OSS-0.5、DreamZero、Spirit-v1.5、DM0、PI-0.5、GigaBrain-0、GR00T N1.5 | 同上 | ✅ 已核实（本轮新） |
| 3 | 榜单**渲染页**仍 Coming Soon；`runs_data.json` 仍 HTTP 567（反爬）；页面渲染与数据接口分离 | leaderboard.html / runs_data.json 抓取记录 | ⚠️ 部分核实 |
| 4 | **提交接口 README 全文（339 行）**：观测 11 键目录；`obs_delta_indices`=声明式选键+任意历史帧栈（≤0 严格递增，缺帧用首帧填充，language 必须为 [0]）；`image_resize` 逐相机（cv2，服务端缩放）；`action_chunk_size≥1` 任意；`control_space` joint/ee **互斥且提交级固定**；动作目录：夹爪 1+1 与 `pivot[7]` 为共享键、joint 模式回 `left/right_arm[7]`、ee 模式回 `left/right_ee_pose_gripper_base[6]`（xyz+rpy）；token 于 metadata + 每次 get_action 的 `meta.token` 双检；N 端口自 8765、数量须精确等于机器人数、per-port 状态隔离（官方给出 per-port 进程与共享后端两种方案）；§6：逐步延迟及波动 + 返回动作统计规律可能随成绩公布 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | ✅ 已核实（全文） |
| 5 | 官方观测相机键名：`cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist`（480×640 RGB）——与 HF 数据集视频键 `head_stereo_left/right, wrist_left/right` **命名不一致，映射待验证** | 同上 README §2 vs `G1_Dex1_ColorArrangement` README（前轮） | ⚠️ 待验证（新发现） |
| 6 | 挑战页：32 任务 / 32,000 演示 / 169 小时；注册需邮件申请；提交流程 7 步（注册→登录→登记模型→预约时段→本地部署 API→自动连机评测→实时计分） | https://unibot.unitree.com/challenges.html | ✅ 已核实 |
| 7 | 五类泛化场景口径：位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰；双指标=平均成功率+平均步骤分；DAPTO 2 任务集 | 凤凰网科技 2026-07-10：https://tech.ifeng.com/c/8ueO0H1KMK7 （本轮直抓全文） | ✅ 已核实 |
| 8 | 32 个赛事数据集 `lastModified` 统一为 **2026-10-14**（批量更新过版本，需 diff）；同本体**辅助公开集**存在（见 0.2.2） | https://huggingface.co/api/datasets?author=unitreerobotics&search=G1_Dex1 | ✅ 已核实（本轮新） |
| 9 | found34（Muscle Memory）自 2026-12-22 后无更新；仍无第二家公开全流程 | https://huggingface.co/api/models/palontologist/found34-muscle-memory | ✅ 已核实 |
| 10 | RMA 谱系文献：腿足 arXiv:2107.04034（RSS 2021）；机械臂 arXiv:2312.04670（2023-12）；**双臂协调 arXiv:2610.14833（2026-10-10）**：obs-act 历史 + 双腕深度条件化适应模块在 ManiSkill 双臂拾放保持特权策略性能、零微调 sim-to-real 双 Franka；长时程堆叠受限 | https://arxiv.org/abs/2107.04034 ; https://arxiv.org/abs/2312.04670 ; https://arxiv.org/abs/2610.14833 （摘要本轮已读） | ✅ 已核实 |
| 11 | 课程学习经典谱系：Bengio et al. ICML 2009；Matiisen et al. arXiv:1707.09379；Portelas et al. 综述 arXiv:1912.05683；**"curriculum × VLA 微调"直接证据未检索到**（arXiv 2026-12-23 查询） | arXiv API 检索记录 | ⚠️ 负结果（诚实记录） |
| 12 | 飞书规则正文（评分公式、N、每任务评测次数）仍不可读 | scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | ⚠️ 未能读取 |
| 13 | 前轮已核实、本轮沿用：tasks_v2 32 个 info.json（76 score_steps/难度/泛化 notes）、HF 32 集合 33,276 eps/18.28M frames/169.28h、UnifoLM-WLA-1.0-Base 6B/54-60 规范/单卡 24GB 微调、提交协议 metadata/get_action/reset | 见上轮清单（research.md 上一版）；tasks_v2 JSON 本轮抽验 T05/T06 通过 | ✅ 沿用 |

### 0.1.1 榜单全矩阵分析（本轮核心增量，来源：leaderboard_data.json，2026-12-23）

**Top8 总表**

| 排名 | 模型 / 队伍 | 平均成功率 | 步骤分 | 平均时长 | c=step/SR |
|---:|---|---:|---:|---:|---:|
| 1 | MolmoAct2 / DexHacker | 29.7 | 39.0 | 44.0s | 1.313 |
| 2 | WALL-OSS-0.5 / Generalist Robotics | 28.5 | 38.9 | 43.7s | 1.365 |
| 3 | DreamZero / World Model Lab | 27.9 | 37.9 | 44.6s | 1.358 |
| 4 | Spirit-v1.5 / VLAGO | 25.9 | 34.4 | 45.2s | 1.328 |
| 5 | DM0 / Embodied AI Institute | 23.5 | 31.7 | 45.1s | 1.349 |
| 6 | PI-0.5 / RoboReasoner | 22.8 | 30.6 | 43.9s | 1.342 |
| 7 | GigaBrain-0 / xembody | 22.6 | 29.5 | 43.8s | 1.305 |
| 8 | GR00T N1.5 / Humanoid Dynamics | 20.5 | 28.1 | 44.7s | 1.371 |

**三条解析结论**（均为 256 格全量核验）：

1. **逐任务步骤分 = c_m × SR_task（0/256 失配）**——公开矩阵实际只含逐任务 SR + 每模型标量 c。c∈[1.305,1.371] 度量"失败偏晚程度"（失败时保留的部分分）。含义：① 成功率是几乎唯一的战场；② "让失败变晚"（C1 截断 + C8 塑形）相对上界 ~5%，但近乎免费；③ 榜首 MolmoAct2 的 c=1.313 接近最低——它是靠纯 SR 赢的，失败偏早，说明头部也未解决早期相位可靠性，**留给验证层的空间巨大**。
2. **官方难度与经验难度脱钩**：官方"容易/中等/困难"组跨模型均值 ≈ 26.0 / 24.7 / 24.6（梯度近零）。全榜最难 T26 插网线 17.7 是"中等"；T17 文具 22.5 是"容易"；"困难"的 T05 拔网线 26.8 反而中游。→ C7 课程排序必须用经验难度。
3. **任务干预分两类**：
   - **高方差类**（spread top）：T01 挂杯 29.4（9.0→38.4）、T30 便签 27.0、T06 颜色排列 25.9、T27 碗堆叠 25.0、T07 相框 24.4、T17 文具 24.0、T12 开锁 21.9、T03 装娃娃 21.7——"有的队会做"，逐任务 rubric+适配可摘；
   - **全员卡壳类**（均值最低且 spread 小）：T26 插网线 17.7、T12 开锁 20.1、T22 拼写 21.8、T14 倒药 22.7；T09 工具箱 spread 仅 7.9、T02 水果收集 8.8、T28 耳机 9.0——系统性瓶颈，集中在接触装配与精密操作。

**各模型强弱模式**（对头部方案的拆解）：

- MolmoAct2（榜首）：精密排列/工具类最强（T06 37.3、T15 37.2、T03 37.0）；弱在接触装配与挑拣（T05 21.3、T11 23.5、T12 23.5）。
- WALL-OSS-0.5：接触/便签/插拔类最强（T30 40.3、T10 38.2、T13 34.4、T22 34.0）；弱在工具/电池（T15 20.9、T11 21.4）。
- DreamZero（世界模型）：**视觉锚点放置类最强**（T07 42.0 全榜单任务最高、T01 38.4、T04 35.5）；弱在插网线/试管/开锁。
- Spirit-v1.5：堆叠类强（T27 36.3、T25 35.5、T20 34.0）但 T01 挂杯 9.0 极端离群；T05 拔网线 33.4 反常地好。
- PI-0.5：接触精密类相对强（T12 28.2、T32 29.4）但 T26 插网线 9.2、T27 碗堆叠 11.3 极端差。
- GigaBrain-0：T24 传送带 37.5 全场最高（动态任务）；GR00T：T21 餐盘 34.4。
- **共性**：没有任何模型同时解决"高方差类"与"卡壳类"；全员地板 ~20% 上下，avgDur 全部 44±1s——时长几乎无差异，说明分差不在速度而在成功率。

## 0.2 数据资产与接口要点

### 0.2.1 官方 32 任务 ×（官方难度 | score_steps | episodes | 经验难度矩阵）

经验 SR=8 模型跨任务均值；spread=max−min；dur=跨模型平均时长。来源：leaderboard_data.json（2026-12-23）+ tasks_v2/*.info.json（v=2026-07，本轮抽验）+ HF 32 集合（前轮）。

| T-ID | slug | 难 | score_steps | eps | 经验SR | spread | 最佳(模型) | dur |
|---|---|---|---|---:|---:|---:|---|---:|
| T01 | hang_the_cup | 易 | 50/50 | 1043 | 23.0 | 29.4 | DreamZero 38.4 | 29.3 |
| T02 | fruit_basket_collection | 易 | 50/50 | 1050 | 27.8 | 8.8 | DM0 32.4 | 42.1 |
| T03 | pack_the_doll | 易 | 50/50 | 1060 | 26.1 | 21.7 | MolmoAct2 37.0 | 55.7 |
| T04 | sort_fruit | 易 | 30/30/40 | 1032 | 27.0 | 17.3 | DreamZero 35.5 | 35.0 |
| T05 | disconnect_ethernet | 难 | 50/50 | 1025 | 26.8 | 12.1 | Spirit 33.4 | 47.3 |
| T06 | color_arrangement | 易 | 30/30/40 | 1533 | 27.1 | 25.9 | MolmoAct2 37.3 | 59.7 |
| T07 | place_photo_frames | 中 | 30/30/40 | 1041 | 28.0 | 24.4 | DreamZero 42.0 | 38.6 |
| T08 | organize_bookshelf | 易 | 50/50 | 1027 | 26.6 | 13.2 | MolmoAct2 33.0 | 50.5 |
| T09 | toolbox_storage | 难 | 25×4 | 1064 | 25.8 | **7.9** | MolmoAct2 30.7 | 31.0 |
| T10 | plug_charger | 难 | 30/30/40 | 1022 | 25.6 | 21.7 | WALL-OSS 38.2 | 44.3 |
| T11 | pick_out_battery | 中 | 30/30/40 | 993 | 23.3 | 13.8 | Spirit 30.0 | 56.5 |
| T12 | unlock | 难 | 30/30/40 | 970 | 20.1 | 21.9 | PI-0.5 28.2 | 39.0 |
| T13 | organize_test_cube | 易 | 30/30/40 | 1004 | 24.1 | 19.7 | WALL-OSS 34.4 | 49.7 |
| T14 | open_pill_bottle | 难 | 50/50 | 979 | 22.7 | 18.4 | WALL-OSS 30.1 | 29.9 |
| T15 | organize_tools | 中 | 25×4 | 1032 | 25.9 | 18.1 | MolmoAct2 37.2 | 40.4 |
| T16 | fold_towel | 难 | 20×5 | 1053 | 24.1 | 15.4 | WALL-OSS 32.1 | 54.3 |
| T17 | organize_stationery | 易 | 20×5 | 1028 | 22.5 | 24.0 | WALL-OSS 33.1 | 33.7 |
| T18 | pack_bag | 中 | 25×4 | 1067 | 25.3 | 15.0 | DM0 31.4 | 49.3 |
| T19 | zip_up | 中 | 50/50 | 1006 | 23.4 | 19.8 | MolmoAct2 33.4 | 59.2 |
| T20 | paper_cup_stacking | 易 | 30/30/40 | 969 | 28.0 | 17.3 | MolmoAct2 35.3 | 37.8 |
| T21 | clear_plates | 易 | 30/30/40 | 1069 | 25.9 | 16.3 | GR00T 34.4 | 51.0 |
| T22 | spell_robot | 中 | 25×4 | 1018 | 21.8 | 19.6 | WALL-OSS 34.0 | 31.9 |
| T23 | store_racket | 中 | 50/50 | 1047 | 25.6 | 13.9 | DreamZero 34.2 | 42.9 |
| T24 | sort_food_conveyor | 中 | 50/50 | 1049 | 29.1 | 20.4 | GigaBrain-0 37.5 | 58.2 |
| T25 | stack_cups | 易 | 30/30/40 | 1025 | 30.3 | 15.6 | Spirit 35.5 | 37.0 |
| T26 | plug_in_ethernet | 中 | 30/30/40 | 1009 | **17.7** | 18.3 | MolmoAct2 27.5 | 48.9 |
| T27 | stack_bowls_three | 易 | 30/30/40 | 979 | 24.1 | 25.0 | Spirit 36.3 | 29.7 |
| T28 | store_earphones | 难 | 25×4 | 982 | 27.9 | 9.0 | Spirit 32.3 | 42.4 |
| T29 | pack_iphone | 难 | 30/30/40 | 1016 | 23.9 | 15.0 | DreamZero 31.9 | 55.7 |
| T30 | remove_pinned_note | 中 | 50/50 | 1026 | 27.3 | 27.0 | WALL-OSS 40.3 | 32.6 |
| T31 | pencil_case | 中 | 30/30/40 | 1024 | 24.1 | 17.4 | DreamZero 30.3 | 47.1 |
| T32 | syring_water | 中 | 50/50 | 1034 | 24.6 | 10.4 | PI-0.5 29.4 | 59.4 |

### 0.2.2 辅助公开语料（本轮新发现，轴 A 燃料）

| 类别 | 数据集（lastModified） | 用途 |
|---|---|---|
| 清洁/擦拭 | G1_Dex1_Wipe_Table（2026-10-14, dl 2855）、Erase_Board、DualRobot_Clean_Table（2026-01） | 接触力控/形变交互预热（叠毛巾 T16 近亲） |
| 双臂/单臂多样化 | G1_Dex1_DiverseManip_DualArm_128/256、_SingleArm_128/256（2026-03） | 双手协调先验、分辨率消融 |
| 装袋/杂项 | Bag_Insert、Prepare_Fruit、Pack_PencilBox、Pack_PingPong（2026-01） | 放置类预热 |
| 旧版重复 | Fold_Towel / Pour_Medicine / Organize_Tools（2026-01，与赛事版同名异 repo） | 增补样本（注意口径差异） |
| 仿真 | PickPlaceCylinder/RedBlock/StackRygBlock _Sim（2025） | 仅消融用，慎入主训练 |
| 全身 | G1_WBT_Dex1_Put_Clothes_into_Washing_Machine（2026-10-14） | pivot/下躯干通道监督（C8/G6） |

### 0.2.3 接口要点（C4/C5/C8 依赖，README 2026-12-23 全文核实）

- 观测：4×[480,640,3] RGB + left/right_arm[7] + left/right_ee_pose_gripper_base[6](xyz+rpy) + left/right_gripper[1] + lower_body[15] + language[str]；**obs_delta_indices 决定"发什么+栈多少"**（评估端免费供给本体历史）；image_resize 服务端缩放可省带宽。
- 动作：left/right_gripper[1] + **pivot[7]**（共享、全程可发）；joint 模式：left/right_arm[7]；ee 模式：left/right_ee_pose_gripper_base[6]；chunk 长度 T_a≥1 自定。
- control_space 提交级互斥（整场评测固定）；token 双检；N 端口 8765 起、per-port 状态隔离；§6 逐步延迟及波动 + 动作统计规律可能随成绩公布。

## 0.3 创新点清单 · U-CAT v1（C1–C9）

### C1 · Rubric-32：官方 score_steps 驱动的可验证反射/进度层【保留 · 升级为全局信号源】

- **动机**：本轮三条证据链收敛于此——① 官方难度脱钩→课程需要经验门控；② §6 公布动作统计→塑形需要逐相位真值；③ RMA 谱系→适应模块需要特权标签；④ 榜首 c=1.313 接近最低=失败偏早，全行业未解决早期相位可靠性；⑤ found34 审计（10 任务 supervisor 从未闭合、9 任务相位错分）证明无 rubric 的相位推进系统性失效。
- **与现有方案差异**：found34 是 per-task 手工校准 + T06 单任务 HSV 闭环；Top8 基座多为开环 chunk。我们做任务注册表驱动：T01–T32 zh/en 描述 + 76 score_steps 编译为子目标 checklist，接触事件（Dex1 cmd/meas 自举阈值，量程 5.5→0）+ 视觉关系验证器 + 官方分值权重 → 输出 `step_done/stalled/regressed` 事件；CPU 常驻、跨任务共享接口。
- **可行性**：高。76 步仅 2–5 级/任务；公开 33,276 eps 可离线构造正样本，found34 审计为负样本库。
- **资源**：32 公开数据集回放；CPU + 轻量 GPU 验证器；不改官方接口。
- **步骤**：① 注册表编译；② 接触事件分段对齐评分步骤（E1）；③ 逐 step 验证器（规则→学习，VLM fallback）；④ 接入 C4 截断/C7 门控/C9 蒸馏标签；⑤ found34 负样本回放测 FP/FN。
- **风险**：误报打断（拉高步数/延迟）、未见物品下规则失效。对策：置信度门控、离线阈值校准、学习型验证器优先。

### C2 · Unified-54/60 数据引擎【保留 · 增补辅助语料与增广管线】

- **动机**：169.28h/33,276 eps（811GB）公开起点；32 repo 命名/相机键/夹爪范围不统一；**本轮新发现辅助语料**（0.2.2）与 lastModified=2026-10-14 版本事件；UnifoLM 54/60 规范完整但训练代码等权重采样未生效。
- **差异**：注册表 → 54/60 规范化 → score_steps/接触事件重分段 → **经验难度课程采样（C7）** → Arrow 缓存；兼容辅助语料混合（轴 A）；增广管线（C9 视觉地形）挂在引擎出口。
- **可行性**：高（规范/数据/代码齐备）；风险在 schema 转换细节。
- **步骤**：沿用上轮 ①–⑤，增补：⑥ 辅助语料标签映射与配比实验（E9 轴 A）；⑦ 2026-10-14 版本 diff 校验；⑧ 增广出口（背景/光照/干扰物粘贴）。
- **风险**：辅助任务语义漂移污染主任务（对策：配比消融 + 语义距离过滤）；存储/IO 成本。

### C3 · Backbone-first：开放 4B–14B VLA/WAM 基座 + 动作专家/LoRA【保留 · 首选不变】

- **动机**：Top8 全部为预训练基座（本轮身份转正）；169h vs 2,500h/37,000h 预训练差距决定微调路线；UnifoLM-WLA-1.0-Base（6B、~2,500h、64 任务、Apache-2.0、原生 G1 Dex1 54/60、单卡 24GB 冻结 VLM 训动作专家）与 MolmoAct2（Ai2，官方 LeRobot 集成，榜首同名）、WALL-OSS-0.5（4B，Top2 同名）、Spirit-v1.5（5B，Top4 同名）、DM0（~2B，Top5 同名）等开源生态。
- **差异**：基座 bake-off（E3）+ 冻结 VLM/动作专家/LoRA 三档 + **双空间联合训练**（G5）+ **课程化采样调度**（C7，非分阶段重训）。
- **步骤**：① UnifoLM-WLA-1.0-Base 跑通 32 任务 smoke test；② 并行 bake-off MolmoAct2/WALL-OSS-0.5/Spirit-v1.5（+DM0 小规模）；③ 三档训练制式对比；④ 统一 chunk 接口接入 C1/C4/C5。
- **风险**：显存/延迟、过拟合/遗忘、许可证；对策：LoRA 优先、分层留出、多候选小规模先筛。

### C4 · OS 感知的推理编排与 chunk 调度【保留 · 增补塑形在线化】

- **动机**：N 端口并发隔离（8765 起、状态隔离）；§6 记录延迟波动与动作统计；avgDur 44s 说明官方对时长敏感度未知但延迟平稳明确入考核。
- **差异**：权重共享 + per-port 会话/KV/状态隔离 + CPU rubric/GPU 动作专家异构 + 事件触发 chunk 截断 + **C8 塑形算子内联在输出路径** + p50/p95/p99 与动作直方图监控 + 预热/降级。
- **步骤/风险**：沿用上轮 ①–⑤；风险为并发显存抖动、截断频繁；对策：限活跃会话、事件合并、置信度阈值。

### C5 · UniBot-OS：注册表 + 适配层 + N 端口运行时【保留 · 增补接口新杠杆】

- **动机**：资产/协议分布多处，schema 错配静默失败；**本轮新杠杆**：obs_delta_indices（选键+历史栈=带宽与延迟旋钮，同时是 C9 适应模块的免费输入）、image_resize（省带宽）、chunk 长度自定、**相机键名映射待验证**（接口 cam_left_high/right_high vs 数据 head_stereo_left/right）。
- **差异**：四层 OS（注册表/数据动作适配/推理运行时/回放判分）；ROS 2/CycloneDDS 仍为可选内部总线。
- **步骤**：① MVP-0 注册表+54/60 适配+N 端口包装+本地回放；② **相机键映射与量纲校验（含 ee 的 xyz+rpy vs WLA 旋转 6D 转换）**；③ 指标面板；④ 官方模板回归测试；⑤ 打包。
- **风险**：过度工程；先零依赖跑通。

### C6 · Rubric-grounded 计分诚实与分层评测【保留 · 增补经验难度盯防表】

- **动机**：found34 启发式误报 100/100 前车之鉴；五类泛化口径已核实（凤凰网 2026-07-10）；本轮新增**经验难度盯防表**：高方差类（T01/T30/T06/T27/T07/T17）与卡壳类（T26/T12/T22/T09）分组报告，绝不只看总均值。
- **步骤**：① score_step 判分与证据格式；② 正/负样本校准；③ 与官方结果对齐（有槽位时）；④ CI 化全量回放 + 分层报告（难度 × 泛化场景 × 干预类别）。

### C7 · UniCurriculum：三轴课程【新 · 课程学习】

- **动机**：官方难度脱钩（0.1.1 结论 2）→ 课程需经验难度；辅助语料现成（0.2.2）；"人为干扰/位置变化"泛化需要由易到难的扰动分布；课程×VLA 无直接文献 → **只做调度不做豪赌**。
- **与现有方案差异**：不是"分阶段大训练"，而是同一训练作业内的三轴 sampler 调度：轴 A 辅助语料 ρ: 0.3→0 预热；轴 B 经验难度 softmax 温度退火 w_i(t)∝exp(d_i/τ_t)·(1+λσ̃_i)，后期加权 stuck 类；轴 C 扰动幅度 ε:0→ε_max 反向课程（增广强度与合成扰动递增）。门控信号来自 C6 本地回放（Matiisen 式 teacher-student 课程的成功率门控版）。
- **可行性**：高（纯 sampler/增广调度，零额外算力）；收益不确定 → E9 消融 gate。
- **资源**：无额外数据/算力；1–2 天工程。
- **步骤**：① 实现 CurriculumSampler（G2）；② 基线=等任务均匀（UnifoLM 现状）vs 三轴开/关 2×2 消融（E9）；③ 显著为正才转正为默认配方；④ stuck 类重采样配额与过拟合监控。
- **风险**：课程负迁移（难任务晚学导致欠拟合）、辅助语料分布漂移；对策：门控回退均匀采样、分层评测监控。

### C8 · Actuation-Shaping：执行塑形层【新 · 关节驱动】

- **动机**：§6 公布"返回动作统计规律"；榜首 c=1.313=失败偏早；卡壳类集中在接触装配（T26 17.7/T12 20.1）；found34 全部根因在动作-执行交界；Flash & Hogan 1985 最小急动度是人体运动原语。
- **与现有方案差异**：Top8 公开材料均无动作塑形层。组件：① **提交级空间 bake-off**（G5：joint vs ee，共享 trunk 双头联合训练互为辅助监督，E10 定夺——据 0.1.1 结论 1，这是公开榜单上从未被讨论的一比特决策）；② **min-jerk 重定时 + jerk 惩罚**（G3：提交前平滑，异常值清洗，chunk 内限幅——同时服务成功率与可信度）；③ **夹爪接触签名模块**（Dex1 cmd/meas 自举阈值，C1 物理层）；④ **pivot 工作域扩展**（G6：远目标先移躯干/重心——位置泛化的"地形越障"，用 lower_body/torso 字段监督）。
- **可行性**：高；塑形与空间 bake-off 均为低成本工程+一次消融。
- **资源**：现有训练栈；无新数据。
- **步骤**：① shaper 实现与离线回放（成功率/步数/jerk 统计三指标）；② λ 扫描；③ E10 双空间对比（两次提交或本地 A/B）；④ pivot 通道数据挖掘（T07/T23 远端放置任务中躯干位移模式）。
- **风险**：过度平滑损伤快速动作（T24 传送带 58.2s 时间敏感）；ee 模式在接触期漂移。对策：分相位自适应 λ；接触相位默认 joint。

### C9 · Terrain-Robust：桌面对抗适应栈【新 · 地形适应】

- **动机**：五类泛化场景（已核实口径）中"背景/干扰物/人为干扰/位置"直指鲁棒性；腿足地形适应三件套（课程/特权蒸馏/RMA）有 manipulation 对应物；**接口免费供给本体历史**（obs_delta_indices）；2610.14833 证明双臂潜在适应可行（拾放级）。
- **与现有方案差异**：① **RMA 式适应模块**（G4：z_t=h(proprio_{t-H:t}, o_t) 条件化动作专家，H≈0.5–1s，tune 时混入增广扰动使 z 学到"环境动力学"而非风格）；② **视觉地形增广**（背景替换/光照/色彩/干扰物 copy-paste，规格来自任务 notes——背景差异与干扰物两场景的廉价覆盖）；③ **人为干扰恢复协议**（rubric 检测 stall/regress → 截断重规划；扰动幅度反向课程轴 C 提供训练分布）；④ 特权蒸馏（rubric/接触标签 → 视觉学生，观察级，视 E11 结果升降级）。
- **可行性**：模块①②③高（工程为主）；④中等。深度图前提（2610.14833 用腕部深度）需 E11 验证 wrist RGB 替代。
- **资源**：现有数据 + 增广算力（CPU/轻 GPU）；适应模块 ~1–5M 参数。
- **步骤**：① 增广管线（notes→规格映射）；② 适应模块实现与消融（z 维度、H、扰动混入比例）；③ 五场景代理套件（E11/E6）；④ 干扰恢复端到端演练。
- **风险**：**代理分布 ≠ 官方五场景实现**（假安全）；适应模块过拟合训练分布；对策：多强度多风格增广、实机槽位前全绿门槛、模块收益用"增广外样本"检验。

## 0.4 修剪与观察清单（本轮更新）

| 项 | 上轮处置 | 本轮处置 | 理由 |
|---|---|---|---|
| chunk 内 joint/ee 双空间切换 | 未列 | **修剪（证伪）** | README：control_space 提交级互斥、整场固定；改为提交级 bake-off + 联合训练（C8①） |
| curriculum 分阶段大训练 | 未列 | **降级为采样调度** | 课程×VLA 无直接文献；811GB 多阶段成本高；E9 gate |
| 榜单名次的精细决策依赖 | 隐含 | **降级为先验** | 8 队快照、每格样本量未知；均值差 1–2pt 弱证据 |
| 照搬 2610.14833 深度图设定 | — | **观察** | 腕部深度非接口观测；wrist RGB 替代待 E11 |
| P2 世界模型 rollout | 观察+ | 维持观察 | DreamZero #3（27.9%）佐证方向；但与榜首差 1.8pt 在噪声边缘 |
| P3 复制 found34 per-task engram | 不采纳 | 维持不采纳 | 保留其审计方法论 |
| P4 sim2real RL 域随机化 | 观察 | 维持观察 | 优先真机数据 + 增广；仿真仅消融 |
| P5 从零大模型训练 | 修剪 | 维持修剪 | 预训练规模差距 |
| P6 全任务手工 HSV 伺服 | 轻量辅助 | 维持 | 规则保底 + 置信度门控 |
| P7 直接复用 UnifoLM model server | 不采纳 | 维持不采纳 | 协议/端口/动作空间均不匹配 |
| 特权蒸馏全量版 | — | **观察**（C9④） | 依赖 rubric 标签质量；E11 后升降级 |

## 0.5 集成架构与伪代码

```
            官方评测器 ×N robots（websocket+msgpack, ports 8765..）
                              │
                              ▼
      ┌─────────────────── UniBot-OS (C5) ───────────────────┐
      │ ws-adapter: token双检 / reset / per-port 会话隔离      │
      │ obs_delta_indices 声明（含 0.5–1s 本体历史栈）          │
      │ latency tap + action histogram + rubric events        │
      │                                                       │
      │ ┌─────────────┐   ┌────────────────────────────┐      │
      │ │ TaskRegistry │  │ 54/60 Schema Adapter (C2)   │      │
      │ │ T01–T32     │◄─┤ LeRobot v3 ↔ WLA 54/60      │      │
      │ │ 76 steps    │  │ ↔ 官方 joint/ee + 相机键映射  │      │
      │ │ gen notes   │  └────────────────────────────┘      │
      │ └──────┬──────┘                                      │
      │        ▼                                             │
      │ ┌───────────────────────────────────────────┐        │
      │ │ C3 Backbone：4B–14B 预训练基座              │        │
      │ │ UnifoLM-WLA-1.0-Base / MolmoAct2 / …       │        │
      │ │ 冻结VLM + DiT action expert / LoRA          │        │
      │ │ ← z_t 适应条件（C9）  双空间联合头（C8①）     │        │
      │ └──────────────┬────────────────────────────┘        │
      │                │ raw chunk                           │
      │      ┌─────────▼─────────┐   ┌──────────────────┐    │
      │      │ C8 Shaper minjerk │──►│ C4 截断/重规划     │    │
      │      │ 限幅/异常清洗      │   │ stall/regress     │    │
      │      └─────────┬─────────┘   └────────┬─────────┘    │
      │                │                       │              │
      │      ┌─────────▼─────────┐   ┌─────────▼──────────┐   │
      │      │ C1 Rubric-32(CPU) │   │ VLM Brain 事件触发  │   │
      │      │ contact+visual+step│  │ 子目标/恢复规划      │   │
      │      └─────────┬─────────┘   └────────────────────┘   │
      │                │ step_done/stalled/regressed          │
      │                ▼（事件供 C7 门控 / C9 特权标签 / C6 计分）│
      │      ┌───────────────────────────────────────────┐    │
      │      │ C6 本地回放判分 + 分层报告（高方差/卡壳分组）│    │
      │      └───────────────────────────────────────────┘    │
      └───────────────────────────────────────────────────────┘
                    │ 可选内部总线：ROS 2 / CycloneDDS
                    ▼
   32×赛事集 + 辅助语料 → C2 规范化/重分段/增广 → C7 三轴课程采样 → 训练
```

```python
class UniCatPolicy:  # C5 接口零改动: metadata / get_action / reset
    def __init__(self, registry, backbone, rubric, shaper, adapter, port):
        self.task = registry.by_instruction()          # T01–T32
        self.z = AdaptationModule(dim=32, H=30)        # C9: proprio 历史→z
        self.shaper = ActuationShaper(k=5)             # C8: min-jerk+限幅+清洗
        self.space = "joint"                           # C8①: 提交级固定(E10定夺)

    @property
    def metadata(self):
        return {
          "control_space": self.space,
          "obs_delta_indices": {                       # 选键=带宽旋钮; 负偏移=免费历史
            "observation.language": [0],
            "observation.images.cam_left_high":  [0],  # + resize 240×320
            "observation.images.cam_right_high": [0],
            "observation.images.cam_left_wrist": [0],
            "observation.images.cam_right_wrist":[0],
            "observation.state.left_arm":  [-29,-19,-9,0],   # 1s 历史(C9)
            "observation.state.right_arm": [-29,-19,-9,0],
            "observation.state.left_gripper":  list(range(-9,1)), # 0.3s 接触历史
            "observation.state.right_gripper": list(range(-9,1)),
            "observation.state.lower_body": [-19,-9,0],    # pivot 监督(C8④)
          },
          "image_resize": {k: [240,320] for k in IMAGES},
          "action_chunk_size": 30,
          "token": TOKEN,
        }

    def get_action(self, obs):
        obs_u = self.adapter.to_unified(obs, self.task)     # 相机键映射+量纲校验
        z = self.z(obs_u.proprio_hist, obs_u.img_feat)      # C9
        raw = self.backbone.predict(obs_u, z)               # C3(+C8①双头取 self.space)
        act = self.shaper(raw)                              # C8② 提交的是 â
        k = self.rubric.admit(act, obs_u, self.task)        # C1 置信度截断
        return self.adapter.to_official(act[:k])            # +pivot 工作域扩展(C8④)

    def on_rubric_event(self, ev):
        if ev.type in ("step_stalled", "step_regressed", "contact_lost"):
            self.backbone.interrupt()
            self.backbone.replan(ev.snapshot, z=self.z.now())   # C9 恢复
        elif ev.type == "unrecoverable":
            self.brain.wake(ev.snapshot, self.task)             # VLM 事件触发


def curriculum_sampler(task_stats, t):                       # C7 / G2
    d, sigma = 1 - task_stats.sr/100, task_stats.spread      # G1 经验难度/方差
    w = softmax(d / tau(t)) * (1 + 0.3 * norm(sigma))
    if stage(t) == 0: w = 0.7*w + 0.3*aux_weights            # 轴A 辅助语料
    if stage(t) == 2: w *= stuck_mask(task_stats)            # 轴B 聚焦卡壳类
    eps(t) = eps_max * t / T                                  # 轴C 扰动反向课程
    return normalize(w)
```

## 0.6 实验设计（E1–E11）

| 实验 | 说明 | 指标 | 验证对象 |
|---|---|---|---|
| E1 | 注册表解析 + 接触事件重分段对齐 76 score_steps | 映射正确率、标签抽检、found34 错分复现 | C1/C2/C6 |
| E2 | 54/60 引擎一致性（SE3/6D/夹爪方向/leg 槽位/归一化/均衡采样）+ 相机键映射 + 2026-10-14 diff | 逐维重建误差 | C2/C5 |
| E3 | 基座 bake-off：UnifoLM-WLA-1.0-Base vs MolmoAct2 vs WALL-OSS-0.5 vs Spirit-v1.5（+DM0） | 离线动作误差/成功率、显存、p95 延迟 | C3 |
| E4 | Rubric 截断回放：有/无 C1、阈值扫描 | FP/FNR、步骤分代理、额外步数 | C1/C4 |
| E5 | N 端口并发隔离压测（官方模板金标准） | p50/p95/p99、状态污染检测 | C4/C5 |
| E6 | 五类泛化代理评测（notes 驱动）× 难度分层 | 分场景成功率/步骤分 | C6/C3 |
| E7 | 本地判分 vs 官方实机对齐（有槽位时） | 分步一致率、假阳性率 | C6 |
| E8 | 端到端消融：backbone / +C1 / +C1+C9 / +C4+C5 | SR×步骤分×延迟×并发 | 全部 |
| E9 | **课程消融（新）**：均匀 vs 轴B vs 轴B+轴A vs 全三轴；同数据同预算 | 总 SR、分层 SR（易/难/卡壳）、卡壳类增益、负迁移检测 | C7 |
| E10 | **空间+塑形（新）**：joint vs ee（同 trunk 双头）；shaper 开/关 × λ 扫描 | 两空间成功率、jerk 统计、延迟、§6 口径指标 | C8 |
| E11 | **地形套件+适应模块（新）**：增广强度阶梯 × z 模块开/关（z 维/H 扫描）；高方差组（T01/T30/T06/T27）与卡壳组（T26/T12/T09）分组 | 增广外样本成功率、泛化差、恢复率 | C9/C6 |

## 0.7 下轮迭代指引

- **深化**：C8/E10（空间+塑形，低成本高确定性，最先做）；C1 的 76 步验证器实现；C9/E11 适应模块；C5 相机键映射与 MVP-0。
- **待核实**：飞书评分公式与 N/评测次数；runs_data.json 反爬；32 数据集 2026-10-14 更新 diff；辅助数据集许可；`c_m` 的官方解释（是否公开说明步骤分计算）。
- **跟踪**：榜单渲染页更新（对照数据接口）；UnifoLM-WLA 训练脚本更新；第二家公开全流程选手出现。

## 0.8 本轮最大风险

**代理分布与官方五类场景的实现差异（假安全）**：C7 轴 C 与 C9 的增广/扰动都基于我们自建的合成分布，若官方"位置变化/干扰物/背景/人为干扰"的实现口径不同（幅度、遮挡方式、干扰时机），本地全绿可能仍是实机翻车——found34 的启发式 100/100 就是同构教训。对策：增广强度做多档阶梯而非单点（E11）、rubric 置信度门控、分层报告绝不只看均值、实机槽位前要求"增广外样本"也全绿。

---

**当前最值得押注（一句话）**：仍押 C1——把官方 76 个 score_steps 编译成 rubric 验证层，因为本轮三条新证据链（官方难度脱钩→课程需要经验门控、§6 动作统计公开→塑形需要逐相位真值、RMA 双臂谱系→适应模块需要特权标签）全部收敛到这一个资产，它同时驱动 C7 课程门控、C8 塑形校准、C9 特权标签、C4 截断调度与 C6 诚实计分，是当前榜单证据（榜首失败偏早、c 上界 5%）与可执行算力交汇处复用率最高的单点。
<!-- ARTIFACT:END -->
