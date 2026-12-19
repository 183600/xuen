<!-- IDEA:START -->
# 6. 灵感链：鲁棒性 × 数据集构建 × 扩散策略（新循环 · 第 1 轮）

## 6.1 三个灵感词的联想展开

**鲁棒性 → 评测的本质是"对抗性验证"**：UniBot-V1 的五类泛化场景（位置 / 干扰物 / 背景 / 未见物品 / 人为干扰）不是被动测试，而是评测方主动制造协变量偏移与中途扰动。抓取任务卡片 `info.json` 的 `generalization` 字段泄露了人为干扰的具体形态——它们几乎全是**进度回退事件**：
- `fold_towel / human_1`：「将叠完的毛巾翻开」（撤销已完成的折叠）
- `stack_bowls / human_4`：「叠了第二个之后拿下第二个」（撤销堆叠）
- `organize_stationery / human_4`：「笔盒合上之后手动打开」（撤销收尾动作）
- `spell_robot / human_1`：「字母上移动」（目标位置被挪走）
- `plug_in_ethernet / human_1`：「把网线移开」

⇒ 推论：这里的"鲁棒性"不是传统抗噪/抗分布偏移，而是 **回退检测 + 恢复重做**。模型必须意识到"我已完成的东西被破坏了"，然后重新执行。官方数据集（32k 条成功遥操演示）里一条这样的数据都没有——鲁棒性缺口是数据缺口。

**数据集构建 → 让五条泛化轴获得训练分布支撑**：官方 32 tasks × ~1000 eps = 32k episodes / 169h（LeRobot v3.0，4 相机 AV1，Dex1 双夹爪）。全部为成功演示 ⇒ 位置/干扰物/背景/未见物品/人为干扰五条评测轴在训练分布里零支撑，泛化差是结构性必然。数据侧创新 = 把评测分布"对称生成"进训练集：
- 位置 → 物体中心化表示（ee/base/torso 多坐标系数据现成）+ SE(3) 随机化重放；
- 干扰物/背景 → 视频生成模型做受控替换（保持手-物交互区运动一致）；
- 未见物品 → 资产替换渲染 + 少量真机补采；
- 人为干扰 → 按任务卡片 note 脚本化补采"干扰-恢复"片段（每任务 50–100 条），并从成功演示中挖掘可复用的恢复原语（re-grasp / re-position / re-stack）。

**扩散策略 → 创新空间在推理侧而非结构侧**：榜单模型名映射的开源家族（π0.5、GR00T N1.5、MolmoAct 系）几乎清一色 flow matching / diffusion 动作头，结构侧已卷无可卷。扩散头的天然多模态性是未变现的资产：
- **Best-of-N + verifier**：成功率 20–30% 意味着单次采样错误率高；`hang_the_cup` 评分「抓住杯把 50 分」——抓成杯身直接丢一半分，这是典型的"采样选错模式"。采样 N 个候选块、用"步骤分增量预测器"选优，测试时算力直接换成功率，不用重训。
- **软自适应分块**：`action_chunk_size` 在握手时固定 ⇒ 分块自适应只能做"内容自适应"：接触/高精度段前 2 步大位移 + 后 6 步微调（近似高频闭环），转移段匀速 8 步开环省延迟。评分点密集在接触段，这样正好对齐。

## 6.2 榜单定量反直觉（本轮最重要发现）

用公开 `leaderboard_data.json`（8 模型 × 32 任务）算出三个反直觉结论：
1. **步骤分 / 成功率比率全模型稳定在 1.305–1.371** ⇒ 失败 episode 平均仍拿到 ~35% 步骤分 ⇒ "部分分收割"是被低估的杠杆：把每任务 3–5 个评分步做成显式监督信号（官方已公开每步分值！），优化期望步骤分而非二值成功率。
2. **把每个模型最差 5 个任务拉到其自身中位数，平均只 +1.3pp** ⇒ 这不是长尾问题，是**全员普遍性弱**：最强模型单任务最高也只有 42.0%（Place Photo Frames）。⇒ 创新优先投向普适机制（verifier、恢复、数据配比），而非死磕最难任务。
3. **r(任务时长, 成功率) = 0.04** ⇒ 慢不是失败原因，技能与泛化才是；不必为速度牺牲闭环频率。

## 6.3 候选想法快速分诊（影响 × 可行性）

| 想法 | 影响 | 可行性 | 判定 |
|---|---|---|---|
| A 步骤进度监控器 + 回退恢复（SPM） | 高 | 高（官方视频半自动标注） | **P0 收编** |
| B 扩散头 Best-of-N + 步骤分 verifier | 高 | 中高（批采样一次前向） | **P0 收编** |
| C 干扰注入数据引擎（回退事件合成/补采） | 高 | 中（生成式替换真实性存疑） | P1 |
| D 软自适应分块（接触段微调尾） | 中 | 高 | P1 |
| E 低抖动推理服务层（N 端口共享后端） | 中（credibility 免费） | 高 | **P0 收编** |
| F 外源数据共训配比 | 高 | 中低（工程量大） | P2 长线 |
| G 评分点部件级 grounding（抓杯把/网口） | 中高 | 高（与 A 共享标注） | P1 |

## 6.4 交叉组合（三词交汇点）

三词交汇 = **把鲁棒性做成数据问题（C），把选择做成推理问题（B），把官方评分做成监督信号（A/G）**，再由 E 保证线上交付质量。组合成 MVP 系统"SPARC"（Scoring-step Progress-Aware Recovery & best-of-n Chunking VLA），详见产物区。

## 6.5 下轮待验证问题

1. chunk 执行语义：evaluator 是"执行完整个 chunk 再调用 get_action"还是"可提前回调"？用 `run_client.py` 逐行验证（决定 D 的上限与 B 的延迟预算）。
2. N 台评测机器人的并发延迟预算：共享后端 batching 的 P99 上限多少才安全（README §6 只说"记录延迟及波动"）。
3. 人为干扰变体的触发时机与频率（决定 C 的补采规模）；干扰场景是否单独计分。
4. `specialist` 赛道在 JSON 中为空数组 ⇒ 是否值得双线参赛（通才 + 专才）？
5. 榜单 JSON 带 `generated_from: gen_leaderboard.py` 字样，需确认是正式数据还是预览数据（影响对标数值的置信度）。

## 6.6 修剪记录

本循环第 1 轮：清除上一循环 I-20 GMP-VLA 的"44% 目标"设定（与真实榜单榜首 29.7% 脱节）。上一循环中仍有价值的资产：FSM 式异常恢复思想 → 并入 INV-01 的回退-恢复触发逻辑；经验刮取思想 → 并入 INV-03 的失败片段挖掘。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · R1 UniBot-V1 参赛创新点清单 v1 · 第 1 轮（2026-12-19）· 灵感词：**鲁棒性 / 数据集构建 / 扩散策略**

> 目标赛事：宇树 UniBot World Challenge（unibot.unitree.com）UniBot-V1 挑战赛：G1 人形、32 项真机桌面任务、单模型通才赛道、远程 API 评测 · 继承关系：新研究循环第 1 轮，重置基准与目标 · 检索日期：**2026-12-19**

## 0. 结论先行

1. **赛事确认**：用户所指即宇树官方 UniBot-V1（官网/规则/HF/GitHub 均核实，无歧义）。32 任务、32k 演示、169 小时数据；选手本地部署模型，评测方通过标准化 `get_action(obs)` API 远程接入真机评测；按平均成功率 + 步骤分排名。
2. **榜单现状**：公开榜单 JSON 显示 8 个通才模型，榜首 29.7%（MolmoAct2/DexHacker），尾部 20.5%（GR00T N1.5）——与"榜首不到 30%"的题设吻合（注：页面仍挂 Coming Soon 遮罩，JSON 带 `gen_leaderboard.py` 字样，名次数值需保留 20% 置疑度，结构性规律可信）。
3. **三个定量反直觉**：(a) 步骤分/成功率比全模型稳定 1.305–1.371 → 部分分收割是低估的杠杆；(b) 最差 5 任务拉回中位数仅 +1.3pp → 全员普遍弱，别只攻长尾；(c) r(时长, 成功率)=0.04 → 慢不是病根。
4. **本轮主张**：以"官方评分步 = 免费监督信号"为核心，构建 **SPARC**（Scoring-step Progress-Aware Recovery & best-of-n Chunking VLA）。P0 = 步骤进度监控+回退恢复（INV-01）、扩散头 Best-of-N 验证采样（INV-02）、低抖动服务层（INV-05）；P1 = 干扰注入数据引擎（INV-03）、软自适应分块（INV-04）、部件级 grounding（INV-07）；P2 = 外源数据共训（INV-06）。目标：首次提交 ≥ 榜首 29.7%，两个完整迭代周期后 32–35%。

## 1. 赛事情报核实（全部为 2026-12-19 检索）

### 1.1 赛制与接口（github.com/unitreerobotics/unibot_submission README）

- **策略接口**：提交一个 policy 类，三要素：`metadata`（property）、`get_action(obs)`、`reset()`（每 episode 开始调用一次）。
- **metadata**：`control_space`（`joint` 或 `ee`，互斥）、`obs_delta_indices`（**同时决定发送哪些观测键与每个键的时间堆叠**，偏移 ≤0 且严格递增，不足补首帧）、`image_resize`（评测端 cv2.resize）、`action_chunk_size ≥ 1`（每次返回的动作步数 T_a，首步先执行）、`token`。
- **观测目录**：4 路 RGB 480×640 uint8（`cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist`）、双臂关节 `left/right_arm [7]`、末端位姿 `left/right_ee_pose_gripper_base [6]`（xyz+rpy）、夹爪 `left/right_gripper [1]`、下肢 `lower_body [15]`、`observation.language`（整局不变的任务自然语言指令）。
- **动作目录**：共享键 `meta.token`、`action.left/right_gripper [1]`、`action.pivot [7]`（下肢/重心目标）；joint 模式加 `action.left/right_arm [7]`；ee 模式加 `action.left/right_ee_pose_gripper_base [6]`。
- **评测拓扑**：N 台测试机器人随机顺序评测，选手须开放 **N 个连续端口 8765 起**；每端口独立完成整局交互。官方给出两种部署：每端口独立进程/模型副本（最稳），或**多端口共享一个模型后端**（须自行处理并发与 **reset/历史状态隔离**）。
- **可信度评估（§6）**：评测全程记录每步响应延迟及其波动、返回动作的统计规律，**可能与成绩并列展示** ⇒ 延迟稳定性本身就是分数的一部分。
- **流程**：邮件注册 → 提交模型 → 预约时段 → 评测系统自动连真机跑 → 成功率/步骤分实时上榜。

### 1.2 数据集（HF collection unitreerobotics/unibot-v1-challenge-dataset）

- 32 个独立数据集（`G1_Dex1_<Task>` 命名），每个约 0.97k–1.53k episodes；官网口径合计 **32000 episodes / 169 小时**。
- 格式 **LeRobot v3.0 / parquet**，AV1 编码 480×640@30fps，4 路相机：`head_stereo_left/right`（校正后双目）+ `wrist_left/right`。
- 状态/动作空间比评测接口更全（含 base/torso/d435 位姿、`base_command[4]`、`pivot[7]`、`gripper_controls[4]`）；夹爪为 **Dex1，量程 5.5–0.0（开→合）**。例：HangCup 1.04k eps、194,564 行、8.8 GB，apache-2.0。
- 关键缺口：**全部为成功遥操演示，无失败、无干扰、无恢复数据**。

### 1.3 官方榜单（leaderboard_data.json，检索 2026-12-19）

| # | 模型 | 团队 | 平均成功率 | 步骤分 | 比率 |
|---|---|---|---|---|---|
| 1 | MolmoAct2 | DexHacker | 29.7 | 39.0 | 1.313 |
| 2 | WALL-OSS-0.5 | Generalist Robotics | 28.5 | 38.9 | 1.365 |
| 3 | DreamZero | World Model Lab | 27.9 | 37.9 | 1.358 |
| 4 | Spirit-v1.5 | VLAGO | 25.9 | 34.4 | 1.328 |
| 5 | DM0 | Embodied AI Institute | 23.5 | 31.7 | 1.349 |
| 6 | PI-0.5 | RoboReasoner | 22.8 | 30.6 | 1.342 |
| 7 | GigaBrain-0 | xembody | 22.6 | 29.5 | 1.305 |
| 8 | GR00T N1.5 | Humanoid Dynamics | 20.5 | 28.1 | 1.371 |

- 榜单分 `generalist`（上表，全部 `is_multitask: true`）与 `specialist`（**空**）。
- 可信度注记：页面仍显示"即将发布"遮罩；JSON 头部含 `generated_from: gen_leaderboard.py`，不排除预览/测试数据。本清单的分析以**跨模型结构性规律**为主（比率、难度谱、尾部效应），具体名次数值以官方正式公布为准。

### 1.4 任务清单、评分结构与泛化变体

- 32 任务全名单（leaderboard_data.json `tasks` 字段）：Hang the Cup, Fruit Basket Collection, Pack the Doll, Fruit Sorting, Disconnect Ethernet, Color Arrangement, Place Photo Frames, Organize Bookshelf, Toolbox Storage, Plug Charger, Pick Out Battery, Unlock, Arrange Test Tubes, Open Pill Bottle, Organize Tools, Fold Towel, Organize Stationery, Pack Bag, Zip Up, Paper Cup Stacking, Clear Plates, Spell robot, Store Racket, Conveyor Food Sorting, Stack Cups, Plug In Ethernet, Stack Bowls, Store Earphones, Pack Phone, Remove Pinned Note, Organize Pencil Case, Syringe Water Transfer。
- **每任务评分步公开且各步分值已定**（满分 100），例：
  - HangCup：抓杯把 50 + 挂上杯架 50；
  - PlugInEthernet：抓网线 30 + 持网口 30 + 插入 40（双手协调）；
  - FoldTowel：挥正/上对折/左折/右折/放置，5×20（可形变，长程）；
  - OrganizeStationery：摆正盒 + 放 3 件文具 + 盖盖，5×20；
  - StackBowls：30/30/40（颜色顺序堆叠）；SpellRobot：抓板 25 + 逐字母 25×3。
- **泛化变体字段**（tasks_v2/*/info.json `generalization`）：`unseen_object_3`（未见物品：换材质/颜色/网线端口）、`human_1_note` / `human_4_note`（人为干扰：移走物体、翻开叠好的毛巾、拿下叠好的碗、重新打开合上的笔盒），与题设五类泛化场景（位置/干扰物/背景/未见物品/人为干扰）对应。

## 2. 头部方案瓶颈定量分析（基于 leaderboard_data.json 全量 8×32 指标）

### 2.1 部分分杠杆

步骤分/成功率比率 = 1.305–1.371（八模型一致）⇒ 失败 episode 平均仍拿 ~35% 步骤分。榜单排名按"成功率 + 步骤分"综合 ⇒ **最大化期望步骤分**是比二值成功率更细的优化目标：把每任务的评分步序列做成显式监督（哪些步常丢、哪步是断崖），针对性补强"断崖步"前的最后一段执行。

### 2.2 任务难度谱（跨 8 模型平均成功率，升序前 8 与后 2）

| 任务 | 均值 | 最差 | 最好 | 极差 |
|---|---|---|---|---|
| Plug In Ethernet | 17.7 | 9.2 | 27.5 | 18.3 |
| Unlock | 20.1 | 6.3 | 28.2 | 21.9 |
| Spell robot | 21.8 | 14.4 | 34.0 | 19.6 |
| Organize Stationery | 22.5 | 9.1 | 33.1 | 24.0 |
| Open Pill Bottle | 22.7 | 11.7 | 30.1 | 18.4 |
| Hang the Cup | 23.0 | 9.0 | 38.4 | **29.4** |
| Pick Out Battery | 23.3 | 16.2 | 30.0 | 13.9 |
| Zip Up | 23.4 | 13.6 | 33.4 | 19.8 |
| （最易）Conveyor Food Sorting | 29.1 | 17.1 | 37.5 | 20.5 |
| （最易）Stack Cups | 30.3 | 19.9 | 35.5 | 15.6 |

全部 32 任务无一被"解决"（全场单任务最高 42.0，Place Photo Frames）；极差大的任务（HangCup 29.4、RemovePinnedNote 27.0、ColorArrangement 25.9、StackBowls 25.0）说明存在**可迁移的 know-how**——同样的任务有人 38% 有人 9%。

### 2.3 尾部修复上限有限

把每个模型最差 5 任务拉到其自身中位数，平均仅 +1.3pp（MolmoAct2 +0.8，π0.5/GigaBrain 侧 +1.6）。⇒ 头部方案的差距不在个别崩溃任务，而是**全任务均匀的 70% 失败率**。对应策略：普适机制（更好的采样、恢复、数据配比）优先于任务特化。

### 2.4 技术路线推测与共性瓶颈

模型名与开源家族的对应（**推测**，团队实际实现未知）：PI-0.5≈Physical Intelligence π0.5（flow matching + 网络级数据共训）、GR00T N1.5≈NVIDIA（Eagle-2 VLM + DiT flow 动作头 + FLARE）、MolmoAct2≈AllenAI MolmoAct（深度感知 token + thought token + 动作 token）、GigaBrain-0≈GigaAI（网络视频蒸馏 + 域随机化）、DreamZero≈世界模型路线。
共性瓶颈（结合 2.1–2.3 与数据集缺口推断）：
1. **单次采样解码**：flow/diffusion 头多模态能力未被用于推理时选择；
2. **无恢复行为**：官方数据无干扰/失败样本，评测中人为干扰直接触发进度回退；
3. **无步骤级过程监控**：评分步公开却无人显式利用（从行为一致性推断）；
4. **开环 chunk 固定**：接触段与转移段同频开环。

## 3. 创新点清单 v1（持续迭代；每条含动机/差异/可行性/资源/步骤/风险）

### INV-01 · 步骤进度监控器 SPM + 回退检测恢复 【P0｜鲁棒性】

- **动机**：人为干扰变体全是"进度回退事件"（§1.4）；评分步序列天然定义了"进度"。检测到步骤索引回退（如叠好的碗被拿走）即触发恢复原语（re-grasp / re-position / re-stack），把干扰场景从"卡死"拉回"重做"。同时 SPM 输出即步骤分的过程估计，直接服务部分分策略。
- **与现有差异**：榜单头部（按行为推断）无步骤级在线监控；经典做法要么开环到底、要么全 episode 重试。SPM 是评分步粒度 + 在线 + 触发式。
- **可行性**：高。SPM = 轻量视觉-语言对齐头（4 路相机缩略图 + 任务指令 + 评分步文本 → 当前步骤索引/完成度向量），推理 <50ms，与控制解耦（每 chunk 调一次）。标注可半自动：官方 32k episodes 均为成功序列，按状态阈值（物体位姿/夹爪闭合/接触检测）自动切步 + 人工抽检。
- **资源**：官方数据集视频、半自动标注工具、1×A100 级训练、（可选）run 记录里的评测视频。
- **落地步骤**：①评分步切步标注器（每任务一次性配置阈值规则）②SPM 训练（对齐评分步文本，做同义改写增广）③回退触发逻辑：连续 k=3 次观测步骤索引下降才触发，触发后回退到对应步骤的重规划/原语重放 ④用干扰变体录像回放做离线回归。
- **风险**：SPM 误报导致重试风暴（对策：置信度门限 + k 帧确认 + 每 episode 触发次数上限）；评分步文本与实际画面不对齐（对策：视觉-文本对比预训练 + 抽检）。

### INV-02 · 扩散/流匹配动作头 + Best-of-N 步骤分验证采样 【P0｜扩散策略】

- **动机**：20–30% 成功率 ⇒ 单次采样错误率高；抓杯把 vs 抓杯身（50/50）这类"模式选错"直接丢半数评分。扩散头一次前向批量采样 N 个候选块，SPM-价值头预测各候选执行后的步骤分增量，argmax 选择——测试时算力换成功率，零重训。
- **与现有差异**：头部方案均为单样本解码（从响应延迟量级推断）；Best-of-N + 步骤分 verifier 是评测专用、与骨干解耦。
- **可行性**：中高。N=4–8 的候选块可在同一前向内批量生成（共享视觉编码，仅噪声维并行）；价值头与 SPM 共享主干（多任务头）。延迟预算见 INV-05。
- **资源**：推理算力 ×N（服务层 batching 摊薄）；价值头训练数据 = 成功/失败轨迹的步骤分反推标签。
- **落地步骤**：①动作头开放多样本采样接口 ②价值头训练（输入候选块 + 当前观测，输出预测步骤分增量；Spearman ≥0.6 才启用）③自适应 N：低置信/难任务 N=8，简单转移段 N=1–2 ④真机 A/B（N=1 vs 4 vs 8）。
- **风险**：verifier 与真实评分偏差（对策：离线校准曲线 + 回退 N=1 的安全开关）；延迟上升影响 credibility（对策：INV-05 + 自适应 N）。

### INV-03 · 干扰注入数据引擎 【P1｜数据集构建 × 鲁棒性】

- **动机**：五条泛化轴在官方数据里零支撑（§1.2）；没有数据就没有行为。把评测的干扰模式做成**增广算子库**，让训练分布覆盖评测分布。
- **与现有差异**：头部路线是"堆外源数据做预训练"（π0.5/GigaBrain-0 式）；本创新是"针对性合成评测分布"，单位数据收益更高。
- **手段与可行性**：
  a) 位置泛化：物体中心化表示 + SE(3) 随机化重放（数据本身含 base/torso/ee 多坐标系，工程量低）——可行性高；
  b) 干扰物/背景：开源视频生成模型对背景与无关物体做受控替换，保持手-物交互区运动一致——可行性中；
  c) 未见物品：资产替换渲染（几何保持）+ 每任务 20–30 条真机补采——可行性中；
  d) 人为干扰：按任务卡片 note 用第二操作员脚本化扰动，补采"干扰-恢复"片段（每任务 50–100 条，占总数据 5–10%），INV-01 自动定位回退时刻并剪辑——可行性高，成本主要在真机排期。
- **资源**：视频生成模型（开源 10B 级）、1 台 G1 或评测外真机时段、少量标注人力。
- **落地步骤**：①算子库 a→d 逐个上线 ②混合训练（官方:合成 ≈ 4:1，合成低权重）③按泛化轴 holdout 验证（每轴留 3 任务不参与增广）。
- **风险**：生成数据分布偏差造成负迁移（对策：低权重混合 + 按轴消融，无收益即撤）；真机扰动补采的安规与排期。

### INV-04 · 软自适应分块（接触段微调尾） 【P1｜扩散策略 × 接口】

- **动机**：`action_chunk_size` 握手时固定 ⇒ 分块自适应只能做"内容自适应"：接触/高精度段（评分点密集处）前 2 步大位移 + 后 6 步低幅微调（近似提高闭环刷新率），转移段匀速开环 8 步省延迟。
- **与现有差异**：所有队伍大概率固定 chunk 均匀执行（example policy 即全零 8 步）；无人在段内做相位调制。
- **可行性**：高，无额外资源。需用 `run_client.py` 验证 chunk 执行语义（执行完整个 chunk 才回调，还是可提前回调——若可提前回调则升级为真自适应分块，收益更大）。
- **落地步骤**：①SPM 输出步骤类型（转移/接近/接触）②分块相位调制器 ③块边界速度衔接约束（避免抖动被 §6 的动作统计规律记录为异常）④真机延迟与成功率 A/B。
- **风险**：微调尾动作幅度过小被识别为"统计异常"（保持幅度下限）；chunk 语义与假设不符（下轮用 run_client 验证后修订）。

### INV-05 · 低抖动推理服务层 【P0｜接口工程】

- **动机**：README §6 明示记录每步延迟及波动并可能展示 ⇒ 交付质量是白捡的分。N 端口共享后端 + 连续批处理 + 状态隔离同时解决显存成本与延迟稳定性。
- **与现有差异**：官方示例推荐"每端口一进程一副本"；榜单上无队伍展示服务层优势——工程护城河。
- **可行性**：高。端口路由层（每端口独立 reset/历史缓冲 + 故障隔离，单端口崩溃不拖垮他端口）+ 后端动态 batching（N 个候选块与 N 个端口的请求合批）+ P99 延迟监控与降级（batch 超时 → 单样本直通）。
- **资源**：1–2 台 GPU 服务器（如 2×L40S/A100）；无新算法。
- **落地步骤**：①端口 shim 层 ②batch 调度（按端口公平队列 + 优先级）③每端口状态隔离测试（并发 reset 互不串扰）④72h 压测（延迟 P50/P99、零串扰）。
- **风险**：批处理互相阻塞（对策：队列深度上限 + 超时降级）；token 校验路径错误导致整局拒答（对策：run_client 全流程回归）。

### INV-06 · 跨具身外源数据共训配比 【P2｜数据集构建】

- **动机**：32k eps 偏小；π0.5/GR00T 系的泛化都靠外源数据共训。以官方 32k 为微调锚，外源（AgiBot World、RoboMIND、DROID 等双臂桌面数据）按形态相似度加权共训。
- **与现有差异**：不是"多就是好"，而是以评测任务形态（Dex1 双夹爪、桌面、4 相机）为锚的**配比消融驱动**。
- **可行性**：中低（数据清洗与训练工程量大）；时间紧时先做 1–2 个库的 20% 子采样对照。
- **资源**：外源数据带宽/存储、8×A100 级训练数周。
- **落地步骤**：①配比消融 0/20/50% ②两阶段（共训预训 → 官方微调，微调期冻结视觉塔前半）③按泛化轴与难度谱评测。
- **风险**：负迁移（对策：加权采样 + 逐层冻结消融）。

### INV-07 · 评分点部件级 grounding 【P1｜鲁棒性】

- **动机**：评分点=部件级语义（抓**杯把**、抓**网口**、字母 **b** 放拼板）；抓住≠得分。把评分步文本作为训练期辅助语义监督（接触点/部件框），推理期供 SPM 使用。
- **与现有差异**：接口只给一句任务指令；头部方案未显式对齐评分步文本。
- **可行性**：高，与 INV-01 共享标注与主干。
- **资源**：同 INV-01。
- **落地步骤**：①评分步→部件 prompt 模板 ②从成功轨迹反推接触点作弱监督 ③消融（有/无部件对齐的 HangCup、PlugInEthernet 成功率）。
- **风险**：措辞不一致（同义改写增广）；部件太小检测不稳（wrist 相机裁剪增广）。

**优先级汇总**：P0 = INV-01 + INV-02 + INV-05（不依赖大规模重训，首个提交周期即可上线）；P1 = INV-03 + INV-04 + INV-07；P2 = INV-06。

## 4. MVP 系统：SPARC（Scoring-step Progress-Aware Recovery & best-of-n Chunking VLA）

### 4.1 架构

```
评测端(N 机器人 × 端口 8765+k) ──msgpack/websockets──▶ 端口 shim(状态隔离) ──▶ 共享推理后端(GPU×2)
                                                                      │
   观测(4×RGB, 双臂/ee/夹爪/下肢, 指令) ──▶ VLA 骨干(官方 32k 微调) ──▶ 流匹配动作头(批量采样 N 块)
                                                                      │            │
                                                        SPM 步骤进度/价值头 ◀──────┘
                                                              │ 回退检测 → 恢复触发
                                                              ▼
                                        动作块选择(best-of-N) → 软自适应分块调制 → 返回 chunk
```

### 4.2 伪代码

```python
class SPARCPolicy:
    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.backbone   = load_vla_finetuned()      # 官方 32k 微调
        self.flow_head  = FlowActionHead(n_samples=4)  # 流匹配, 批量采样
        self.spm        = StepProgressMonitor()     # INV-01/02 共享主干
        self.scheduler  = ChunkModulator()          # INV-04
        self.recovery   = RecoveryPrimitives()      # re-grasp / re-position / re-stack
        self._step_idx, self._episode_t = 0, 0.0

    @property
    def metadata(self):
        return {
            "control_space": "joint",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high":  [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist":[0],
                "observation.state.left_arm":  [-3, -2, -1, 0],
                "observation.state.right_arm": [-3, -2, -1, 0],
                "observation.state.left_ee_pose_gripper_base":  [0],
                "observation.state.right_ee_pose_gripper_base": [0],
                "observation.state.left_gripper":  [-1, 0],
                "observation.state.right_gripper": [-1, 0],
            },
            "image_resize": {k: [240, 320] for k in IMAGES},   # 省带宽, 后端再超分/裁剪
            "action_chunk_size": 8,
            "token": self.token,
        }

    def reset(self):
        self.spm.reset(); self._step_idx, self._episode_t = 0, 0.0
        self.recovery.reset()

    def get_action(self, obs):
        # 1) 步骤进度估计(与上帧比较, 检测回退)
        step_dist = self.spm.step_distribution(obs)            # [n_steps+1] 概率
        cur = int(np.argmax(step_dist))
        regressed = cur < self._step_idx and step_dist[cur] > 0.7
        if regressed and self.spm.confident() and self.recovery.budget_left():
            plan = self.recovery.resume_from(cur, obs)         # 恢复原语直接接管本块
            return self._pack(plan.actions)

        # 2) Best-of-N 采样 + 步骤分增量验证 (INV-02)
        chunks = self.flow_head.sample(obs, n=self.spm.adaptive_n(cur, obs))  # 单前向批采样
        gains  = self.spm.predict_step_gain(obs, chunks)       # [n, n_steps]
        idx    = int(np.argmax(gains.max(axis=1)))             # 期望步骤分最大者
        chunk  = chunks[idx]

        # 3) 软自适应分块调制 (INV-04): 接触段前2步大位移+后6步微调
        phase  = self.spm.step_phase(cur)                      # transfer/approach/contact
        chunk  = self.scheduler.modulate(chunk, phase)

        self._step_idx = max(self._step_idx, cur)
        return self._pack(chunk)

    def _pack(self, chunk):
        return {
            "meta.token": self.token,
            "action.left_gripper":  chunk.gripper_l, "action.right_gripper": chunk.gripper_r,
            "action.left_arm":  chunk.arm_l, "action.right_arm": chunk.arm_r,
            "action.pivot": chunk.pivot,                          # 下肢保持默认站姿
        }
```

服务层（INV-05）：每端口一个 shim 进程（独立 reset/历史、崩溃隔离），推理后端动态 batching 端口请求与 Best-of-N 候选，batch 超时降级单样本直通；全链路 P50/P99 延迟打点。

### 4.3 目标设定（对齐真实榜单）

| 阶段 | 目标 | 依据 |
|---|---|---|
| 基线提交（P0 上线前，官方数据微调开源骨干） | ≥ 22%（进入前 6 水平） | 榜单中位 ~24.7% |
| P0 上线后（+SPM 恢复 +Best-of-N +服务层） | ≥ 29.7%（追平榜首） | 部分分 + 干扰恢复 + 模式选择三处确定性收益 |
| P1 完成后（+干扰数据 +软分块 +grounding） | 32–35% | 五条泛化轴各 +2–4pp 的可加性假设（需消融验证） |

## 5. 实验设计

### 5.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | SPM 步骤分类准确率（32 任务留出集） | ≥ 85% |
| Offline | 价值头与真实步骤分相关性（Spearman） | ≥ 0.6，否则关闭 BoN |
| Offline | 干扰片段回放：回退检测召回 / 误报 | 召回 ≥ 80%，误报 ≤ 10% |
| Sim/Replay | 评分步切步标注器自动一致率（人工抽检 200 条） | ≥ 90% |
| 真机·基线 | 首次官方提交（骨干 + 固定 chunk） | ≥ 22% |
| 真机·P0 | +SPM 恢复 +BoN +服务层 | ≥ 29.7%；P99 延迟 ≤ 150ms、抖动 ≤ 基线 |
| 真机·P1 | +干扰数据 +软分块 +grounding | ≥ 32% |

### 5.2 消融（P0/P1 关键开关）

| 变体 | 预期 | 目的 |
|---|---|---|
| 基线（无 P0） | ~22–24% | 参照 |
| +SPM 恢复 | +2–3pp（干扰变体主收益） | INV-01 |
| +Best-of-N | +2–4pp（模式选择收益，HangCup 类主收益） | INV-02 |
| +软分块 | +1–2pp（接触段闭环收益） | INV-04 |
| +干扰注入数据 | +2–4pp（五轴 holdout） | INV-03 |
| +部件 grounding | +1–2pp（HangCup/PlugInEthernet） | INV-07 |
| 全量 SPARC | ≥ 32% | 主张 |

### 5.3 风险开关

- SPM 回退误报率 >10% → 关闭触发仅记录；单 episode 恢复次数上限 2。
- BoN 延迟超预算或 Spearman <0.6 → N 降为 1（退化为确定性解码）。
- 服务层 P99 >200ms 或出现跨端口串扰 → 降级每端口独立副本。
- 合成数据消融无收益 → 立即撤出混合（防止负迁移污染正式提交权重）。

## 6. 本轮最大风险

1. **榜单数据真实性**：JSON 带 `gen_leaderboard.py` 且页面遮罩未撤——若为占位数据，对标数值需重新校准，但"比率 1.3、难度谱、尾部效应"等结构性结论由数据内在一致性支撑，仍可指导策略。
2. **chunk 执行语义未验证**：软分块与 BoN 延迟预算都依赖"evaluator 是否提前回调 get_action"；首轮用 `run_client.py` 实测后再冻结 INV-04 设计。
3. **verifier 泛化**：SPM/价值头在 32 任务上训练，未见物品变体可能失准——已设 N=1 安全回退，避免负收益。

## 7. 来源清单（检索日期均为 2026-12-19）

1. UniBot 官网首页/挑战赛/排行榜/运行记录：https://unibot.unitree.com （index/challenges/leaderboard/runs.html）
2. 32 任务评分与泛化变体：https://unibot.unitree.com/tasks_v2/{slug}/info.json （例 hang_the_cup, plug_in_ethernet, fold_towel, spell_robot, organize_stationery, stack_bowls_three）
3. 榜单与任务元数据：https://unibot.unitree.com/leaderboard_data.json
4. 提交接口规范：https://github.com/unitreerobotics/unibot_submission （README §1–§6）
5. 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；样例卡片 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
6. 比赛规则手册（飞书，需登录，未能抓取正文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中）/ ZNHIdaGx0oPOlBxNVxkcswqqnnh（英）
7. 技术路线推测参照（公开模型家族）：π0.5 / GR00T N1.5 / MolmoAct / GigaBrain-0 各自公开技术报告与模型卡（仅作同名家族推测，未逐一复检，下轮核实）。

## 8. 下轮迭代计划

优先深化：INV-01（标注器实现 + SPM 离线指标）、INV-02（价值头校准方法）、INV-05（压测方案）；修剪：删除 2.4 中无法核实的家族推测细节；新增验证项：chunk 执行语义实测、specialist 赛道空置的应对、干扰变体触发频率。
<!-- ARTIFACT:END -->