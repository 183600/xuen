<!-- IDEA:START -->
### 第 1 轮灵感驱动研究记录（UniBot 赛道 · 灵感词：桌面操作 / 长程任务 / 预训练）

**本轮性质**：灵感驱动循环第 1 轮（灵感词与状态文件中上一份记录的「数据配比 / 避障控制 / 步骤分」不同），按要求整体覆盖想法区。产物区**不推倒重来**：继承上一轮 IP-U1~U7 骨架，只做增补、合并与深化。

**0. 本轮先核实的事实（全部 2026-11-28 检索，链接与出处见产物区 §0 与 §12）**

- 榜单页与运行记录页仍为「即将发布」；2026-07 的报道称首批结果原定 Q3 公示 → **榜单已延期，头部方案无一手证据**。
- **本轮最关键的发现**：官网任务页不是静态文案，它的任务数据来自公开静态文件 `tasks_v2/<slug>/info.json`。每个文件里写着**官方难度（容易/中等/困难）、逐项得分点及其分值、以及官方为该任务写明的泛化实例化**（`unseen_object_3`、`human_1_note`、`human_4_note`）。这是第一次拿到「协议级」信息，而不是营销稿。（另：官网静态资源对普通 curl 被 Tencent EdgeOne WAF 拦截，只能用带渲染的抓取通道取；`?v=2026-07` 是缓存版本号。）
- 32 任务全表 → **94 个检查点节点**；难度 12 易 / 12 中 / 8 难；步数分布 2/3/4/5 = 11/14/5/2；3 步任务权重固定 30/30/40。
- 官方同构数据池比想象中大：HF 上 `UnifoLM_G1_Dex1_Dataset` 集合约 **120 个同 embodiment（G1+Dex1）、同传感器、同动作格式**的数据集，其中不少与 32 挑战任务同名或近同名（Toolbox_Storage 293 eps、Store_Earphones 373 eps、Open_Bottle_Cap 300 eps、Connect_The_Network_Port 310 eps、Unzip 200 eps、Cap_The_Pen 290 eps…），而官方 VLA-Base 的 README 只列了 12 个数据集 → **32k 挑战数据对公开基座基本是"新任务"，而 ~120 任务池是尚未被基座吃下的免费预训练语料**。
- 官方部署默认参数（unifolm-world-model-action README）：`action_horizon 16, exe_steps 16, observation_horizon 2, control_freq 15` → 单块开环约 **1.07 s**。
- 二手报道（2026-07）称规则要求「单一策略完成全部 32 任务，**禁止针对单项任务单独调优后组合参赛**」→ 这直接否决了"每任务一个 LoRA 再路由"（BEHAVIOR 亚军风格），暂按最严约束设计。
- 外部独立锚点：**RoboColosseum**（arXiv 2611.02497, 2026-11-02）在 Unitree G1 上，5 个微调策略（每任务 100 demos、25 次尝试）**没有任何一个完成 5 个 G1 任务中的任何一个**，只能靠 partial progress 13.3%–23.2% 区分 → 独立印证了「<30% 成功率」的现实，也印证了「**部分分才是这个量级的唯一区分器**」。

**1. 灵感词一「桌面操作」：先把 32 个任务拆成原语，而不是拆成数据**

读 94 条得分点的原文，会发现它们几乎只用 8 类原子原语拼装：抓起、搬运/放置、有序或约束放置、插入/拔插、旋拧/锁扣、容器开合（盖/盖/拉链）、柔性折叠、倾倒与工具化操作（倒药/针管）；再叠两个正交修饰：双手协同（夹住网口 + 夹网线）、动态拦截（传送带上抓移动物）。→ **32 个任务不是 32 个独立问题，而是约 8 个原语的组合**。模型层面的共性在原语层，因此数据组织、配比、预训练都应按「原语/事件」而非「任务」来做。顺手还得到一条反直觉结论：**官方难度不由步数决定**（2 步的「拧盖倒药」「拔网线」是 Hard，5 步的「整理文具」是 Easy），所以「难度 × 原语」才是配比与算力的正确坐标。

**2. 灵感词二「长程任务」：本赛道的"长程"是 3–5 个检查点 + 一个会"回滚"的对手**

- 只有 2 个任务是 5 步；21/32 任务是 ≥3 步 → 长程 ≠ 长记忆，不需要 Transformer-XL 式历史建模。
- 终局节点最贵：2 步任务终局 50 分，3 步任务终局 40 分，**29/32 任务的最后一击是"接触式精细操作"**（插入/归位/堆叠/闭合/拉链/倾倒）。
- **官方最高档人为干扰（human_4）大量不是"挪一挪"，而是撤销/拿走/占据/复位**：拉开刚拉上的拉链、拿下刚叠好的碗、翻开刚叠好的毛巾、拧回刚拧开的盖子、中途把锁拿走、把插头拔起、把外壳盖移开、把传送带上的物品放回起点。统计：30 个任务里 **9 个（30%）的最高档干扰是语义级破坏**，另有 2 个任务在中档（h1）就出现"回滚"。→ **最难的一档干扰本质是把已完成的检查点回滚**。
- 于是长程的真正难点收敛为三件事：① 终局节点精度；② 状态回滚检测与重做；③ 首节点（抓起）成功率。三件事可以由同一个中间表征统一：**得分点 = 可验证的状态节点**。
- 顺带一个可算的结论：只完成第 1 个检查点，32 任务平均可得 **35.5 分**；完成前 2 个 **70.9 分**；前 3 个 **93.6 分**。且节点权重呈"两端重、中间轻"（终局 39.8 / 首节点 35.5 / 中间 26.3 分）→ 资源应向"最后一击"与"第一抓起"两端倾斜，中间环节相对可让。

**3. 灵感词三「预训练」：预训练"事件与判据"，不是"任务与画面"**

- unseen-item 泛化只可能来自关系/事件（"物体已进容器""盖已合""线已拔出"），不能来自身份（"红杯"）。所以预训练目标必须是与物体身份无关的**物理事件与进度判据**。
- 官方 UnifoLM-VLM-Base 的继续预训练已覆盖 2D 检测/分割、层级任务分解、3D 检测、空间推理、轨迹预测（项目页），但那是**语义空间**；缺的是**接触/事件空间**：接触发生、支撑关系变化、容器开合、进度判据（progress judge）、以及"已完成检查点被回滚"的检测。
- 语料侧的三个真实来源：① 32 个挑战数据集（32k eps，对齐微调）；② HF 上 ~120 个同构 G1+Dex1 任务池（原语/事件/判据预训练，含大量同任务不同实例 → 天然覆盖"位置变化/未见物品"两种泛化轴）；③ `G1_Dex1_DiverseManip_DualArm_128x128/256x256`（视频生成/世界模型预训练）。
- 文献支撑（均已核验，见产物区 §12）：Grana（组合式奖励模型，识别"未完成子任务"）、ReSTEP（阶段标签 + 帧级错误标注的进度监测）、"Not All Actions Contribute Equally"（从粗演示里精确定位进度）、BEHAVIOR-1K 亚军方案（进度条件 + 进度路由 + 动作候选聚合）、DreamCan（稀疏视觉子目标）、RMR-VLA（记忆推理）、PhysPPF/PreWAM/Foresight Forcing（3D/未来表征用于物理感知）、WorldReforge（用仿真失败训练世界模型）。

**4. 三词交汇的统一命题（EPSM, Event-Pretrained Checkpoint State Machine）**

桌面操作给出"原语与物理事件"的词汇表；长程任务给出"状态机与回滚"的骨架；预训练给出"判据与原语先验"的学习方式。三者合成一句话：

> **把 32 个长程桌面任务编译成一张「原语-检查点状态机」，用事件级预训练学到与物体身份无关的判据，推理时用判据做「推进 / 回滚 / 重做」的闭环决策。**

**5. 自我批判（主动否掉更"性感"但更冒险的路子）**

- 否掉「更大的端到端 VLA」：算力不占优、榜单未出、无法证伪。
- 否掉「纯世界模型 rollout 规划」：官方默认已用 16 步开环吃满延迟预算，视频生成 rollout 的 P99 抖动会撞上官方「交互可信度」条款 → 世界模型降级为**数据引擎 + 判据校验器**。
- 否掉「每任务一个 LoRA + 路由」（BEHAVIOR 亚军风格）：二手报道称禁止单任务单独调优组合 → 改成**单权重 + 节点 token 条件**。
- 否掉「纯任务级微调」：五类泛化场景不在 32k 训练分布里，硬扛必然 <30%。
- 保留的最大风险：判据误判（"盖是否合上""折叠是否到位"是软真值）；真机自采数据成本；"单模型"规则的解释权在官方。

**6. 本轮的可证伪验证计划**

- 离线（本周）：节点标注自动对齐 + 判据 held-out 准确率；静态统计（已算，见产物区 §2）。
- 真机（下周）：8 任务 × 4 条件小样 A/B（有/无回滚检测）。
- 判读规则：判据节点 F1 < 0.7 或回滚召回 < 0.6 → EPSM 降级为训练侧加权（回到 U5/U1），不再投入接口工程；否则把 U8 立为主线。

**7. 本轮最大风险与对冲**

榜单未公开 → 头部画像只能由「官方默认部署参数 + 长程赛冠军配方 + RoboColosseum 独立测量」三角推演。对冲纪律：押注**不依赖榜单**的结构化免费监督（官方得分点 / 难度 / 泛化规格 / 同构预训练池），因为即便榜首已做类似结构，我们仍能从"把公开协议变成训练分布与判据"上吃到独立增量。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点清单（第 1 轮 · 桌面操作 / 长程任务 / 预训练版）

> 迭代规则：继承 IP-U1~U7（深化 / 合并 / 降级），新增 IP-U8~IP-U12；不推倒重来。
> 全部外部信息检索日期 **2026-11-28**；榜单公开后下一轮优先修订 §3 瓶颈推断与 §10 修剪记录。

## 0. 事实底座（来源 + 检索日期）

| 事实 | 内容 | 来源 |
|---|---|---|
| 赛事规模 | 32 项真实桌面操作任务（抓取/放置/双手协调）；32,000 episodes / 169 h；单模型完成全部任务 | [unibot.unitree.com/challenges.html](https://unibot.unitree.com/challenges.html)、[index.html](https://unibot.unitree.com/index.html)（2026-11-28） |
| **任务数据源公开** | 官网任务页数据来自静态文件 `https://unibot.unitree.com/tasks_v2/<slug>/info.json`，含 `task_id / difficulty_zh / difficulty_en / zh_desc / en_desc / scoring_points / scoring_points_en / generalization{unseen_object_3, human_1_note, human_4_note} / episodes[5]` | 同上页面内联脚本 `TASK_ROOT="tasks_v2/"`、`ASSET_VERSION="2026-07"`（2026-11-28 抓取 32 份） |
| 官方难度标签 | 32 任务：容易 12 / 中等 12 / 困难 8 | 32 份 info.json（2026-11-28） |
| 得分点分值 | 每任务满分 100，逐项分值公开：2 步=50+50、3 步=30+30+40、4 步=25×4、5 步=20×5 | 同上 `score_steps[]`（2026-11-28） |
| 官方泛化实例化 | 24 任务写明 `unseen_object_3`（多为「缺少/只有某类」= 实例替换）；30 任务写明 `human_1_note` / `human_4_note`；T31、T32 未写 | 同上 `generalization{}`（2026-11-28） |
| 榜单状态 | leaderboard.html 与 runs.html 均「即将发布」；2026-07 报道称首批结果原定 Q3 公示 | [leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html)、[smzdm 2026-07-13](https://post.smzdm.com/p/aom7nmp7/)（2026-11-28） |
| 泛化五维与难度星级 | 位置变化 ⭐⭐ / 干扰物 ⭐⭐⭐ / 背景差异 ⭐⭐⭐ / 未见物品 ⭐⭐⭐⭐ / 人为干扰 ⭐⭐⭐⭐⭐ | smzdm 2026-07-13（转引新浪财经、凤凰网、微信公众号），二手来源（2026-11-28） |
| 接入接口 | 单策略类（`metadata`/`get_action`/`reset`）→ `PolicyService`；`control_space`=joint/ee 二选一；`obs_delta_indices` 自选键+时序堆叠；`image_resize`；`action_chunk_size≥1`；N 台机器人 = N 个连续端口（8765 起），可独立进程或共享后端（须并发 + 状态隔离）；每步 `meta.token`；官方把逐步延迟与波动、动作统计规律纳入「结果可信度」 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（2026-11-28） |
| 观测/动作空间 | 4 相机（头双立体 + 双腕）480×640@30fps；双臂 7 DoF 关节 + 6 维 EE 位姿(base frame)；Dex1 夹爪 5.5→0（开→合）；`lower_body` 15 维；`observation.language` 任务指令（episode 内不变） | README §2/§3 + [HF G1_Dex1_PlugCharger 卡片](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger)（2026-11-28） |
| 官方数据集 | 32 个 HF 数据集（`G1_Dex1_<Task>`），每任务 ~1k episodes（969–1.53k）；LeRobot v3.0，AV1，4 相机；PlugCharger 1.02k eps / 463,451 帧 / 12.9 GB（→ 全量约 400 GB，估算） | [HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)（2026-11-28） |
| **同构预训练池** | `UnifoLM_G1_Dex1_Dataset` 集合约 **120 个** G1+Dex1 同 embodiment、同传感器、同格式的数据集，含大量与 32 挑战任务同名/近同名者（Toolbox_Storage 293 eps、Store_Earphones 373、Open_Bottle_Cap 300、Connect_The_Network_Port 310、Unzip 200、Cap_The_Pen 290、Cover_The_Tool_Box 290、Cup_Storage 300、Fill_Basket 300、Organize_Desk 1.03k、Put_Fruit_On_Plate 490、Collect_Eggs 1k…） | [HF collection](https://huggingface.co/collections/unitreerobotics/unifolm-g1-dex1-dataset)（2026-11-28） |
| 视频/世界模型语料 | `G1_Dex1_DiverseManip_DualArm_128x128 / 256x256`（单/双臂，~30 s/episode） | [unifolm-world-model-action README](https://github.com/unitreerobotics/unifolm-world-model-action)（2026-11-28） |
| 官方 VLA 基座 | UnifoLM-VLA-0 = Qwen2.5-VL-7B 底座；继续预训练覆盖 2D 检测/分割、层级任务分解、3D 检测、空间推理、轨迹预测；离散动作训练仅用约 **340 h** 真机数据；动作分块 + 前向/逆向动力学约束；VLA-Base 只在 README 列出的 **12 个** G1 数据集上微调（Stack_Block / Bag_Insert / Erase_Board / Clean_Table / Pack_PencilBox / Pour_Medicine / Pack_PingPong / Prepare_Fruit / Organize_Tools / Fold_Towel / Wipe_Table / DualRobot_Clean_Table）；LIBERO 均值 98.7（Long 96.2） | [unifolm-vla README](https://github.com/unitreerobotics/unifolm-vla)、[项目页](https://unigen-x.github.io/unifolm-vla.github.io)（2026-11-28） |
| 官方 WM 基座 | UnifoLM-WMA-0（Base: Open-X 预训练；Dual: 5 个宇树数据集后训练），双模式：决策模式出动作 / 仿真模式作交互式合成数据引擎；训练配置含 `dataset_and_weights` 配比接口 | 同上 WMA README（2026-11-28） |
| **官方部署默认** | `robot_client.py --robot_type g1_dex1 --action_horizon 16 --exe_steps 16 --observation_horizon 2 --control_freq 15` → 单块开环 ≈ 16/15 = **1.07 s** | WMA README「Inference and Deployment」节（2026-11-28） |
| 规则约束（二手） | 「要求参赛模型以单一策略完成全部 32 项任务……禁止针对单项任务单独调优后组合参赛」 | smzdm 2026-07-13（转引），二手来源，**待官方手册（飞书，需登录）确认** |
| 外部独立锚点 | RoboColosseum（arXiv 2611.02497, 2026-11-02）：G1 上 5 个微调策略（每任务 100 demos、25 次尝试）**0/5 任务完成**，只能靠 partial progress 13.3%–23.2% 区分；策略排名跨 embodiment 几乎不迁移（Kendall W = 0.24） | [arXiv 2611.02497](https://arxiv.org/abs/2611.02497)、[Embodied Wire 2026-11-08](https://embodiedwire.com/robocolosseum-real-robot-benchmark)（2026-11-28） |
| 赛事时间线 | 2026-07-10 官方发布（[凤凰网/新浪转载](https://news.qq.com/rain/a/20260710A09S2Q00)）；2026-07 报道称首批结果预计 Q3 公示；2026-11-28 榜单仍空 | 同上（2026-11-28） |

> 工程提示：`unibot.unitree.com` 静态资源对普通 `curl` 返回 Tencent EdgeOne WAF 拦截页（HTTP 567），需走带渲染的抓取通道；任务元数据用 `?v=2026-07` 缓存版本号，变更时该串会变。

## 1. 32 任务全表（据官方 info.json 汇总，2026-11-28）

| ID | slug | 难度 | 步数 | 得分结构 | 主原语 | 官方泛化规格（unseen / h1 / h4） |
|---|---|---|---|---|---|---|
| T01 | hang_the_cup | 容易 | 2 | 50+50 | 抓起→挂位 | 缺红杯+塑料架 / 杯向后 / 杯向右 |
| T02 | fruit_basket_collection | 容易 | 2 | 50+50 | 抓起→容器 | 缺不同果篮 / 水果向前 / 水果向右 |
| T03 | pack_the_doll | 容易 | 2 | 50+50 | 填充容器→摆正 | 缺绿紫娃娃 / 娃娃向前 / 娃娃向右 |
| T04 | sort_fruit | 容易 | 3 | 30+30+40 | 抓起→按色放置 | 缺其他款式盘 / 橘盘左移 / 梨右移 |
| T05 | disconnect_ethernet | 困难 | 2 | 50+50 | 双手保持→拔出 | 缺其他色短网线 / 网线另一头也插上 / 人手握网口 |
| T06 | color_arrangement | 容易 | 3 | 30+30+40 | 有序放置 | 只有塑料积木 / 绿块右移 / 红块前移 |
| T07 | place_photo_frames | 中等 | 3 | 30+30+40 | 抓起→开支架→摆正 | 只有一种相框 / 相框上移 / 相框上移 |
| T08 | organize_bookshelf | 容易 | 2 | 50+50 | 抓起→上架 | 未列 / 抓书后挪架子 / 书向右 |
| T09 | toolbox_storage | 困难 | 4 | 25×4 | 收纳→盖→锁 | 未列 / 胶带后移 / 胶带右移 |
| T10 | plug_charger | 困难 | 3 | 30+30+40 | 双手插入 | 缺其他色插排 / 抓插头前移动 / 将插头拔起 |
| T11 | pick_out_battery | 中等 | 3 | 30+30+40 | 选择性挑取（不夹带） | 缺黑电池 / 抓取前动底座 / 抓后动绿盒 |
| T12 | unlock | 困难 | 3 | 30+30+40 | 旋拧→拨动 | 缺绿锁 / 锁左移 / 中途把锁拿走 |
| T13 | organize_test_cube | 容易 | 3 | 30+30+40 | 精确归位 | 不同类型试管 / 试管右移 / 试管左移 |
| T14 | open_pill_bottle | 困难 | 2 | 50+50 | 旋拧→倾倒 | 缺不同色药盒 / 拧开后又拧回 / 瓶左移 |
| T15 | organize_tools | 中等 | 4 | 25×4 | 有序放置×4 | 未列 / 钳子左移 / 螺丝刀右移 |
| T16 | fold_towel | 困难 | 5 | 20×5 | 柔性折叠×5 | 未列 / 叠完把毛巾翻开 / 叠完把毛巾翻开 |
| T17 | organize_stationery | 容易 | 5 | 20×5 | 摆正→填充→盖 | 缺黑文件盒 / 荧光笔后移 / 合上后被手动打开 |
| T18 | pack_bag | 中等 | 4 | 25×4 | 抓起→拖近→放入→拉链 | 缺其他色文具盒 / 文具盒上移 / 书包左移 |
| T19 | zip_up | 中等 | 2 | 50+50 | 摆正→拉链 | 未列 / 包左移 / 拉上后又拉开 |
| T20 | paper_cup_stacking | 容易 | 3 | 30+30+40 | 堆叠 | 缺不同类型纸杯 / 左杯上移 / 右上杯右移 |
| T21 | clear_plates | 容易 | 3 | 30+30+40 | 抓起→上架 | 缺不同类型盘 / 盘前移 / 架左移 |
| T22 | spell_robot | 中等 | 4 | 25×4 | 拼写放置 | 缺不同色字母 / 字母上移 / 字母左移 |
| T23 | store_racket | 中等 | 2 | 50+50 | 放入→拉链 | 缺不同球拍套装 / 球拍前移 / 球拍左移 |
| T24 | sort_food_conveyor | 中等 | 2 | 50+50 | 动态拦截→按类放置 | 缺不同零食 / 快到时放回起点 / 同左 |
| T25 | stack_cups | 容易 | 3 | 30+30+40 | 抓起→入架 | 缺不同色纸杯 / 杯左移 / 放第一个后挪底座 |
| T26 | plug_in_ethernet | 中等 | 3 | 30+30+40 | 双手插入 | 不同网线与端口 / 网线移开 / 插口移开 |
| T27 | stack_bowls_three | 容易 | 3 | 30+30+40 | 堆叠 | 除塑料类型 / 粉碗下移 / 叠第二个后拿下第二个 |
| T28 | store_earphones | 困难 | 4 | 25×4 | 精细双手→盖→入盒 | 缺不同收纳盒/托盘 / 黄盒耳机前移 / 红盒耳机右移 |
| T29 | pack_iphone | 困难 | 3 | 30+30+40 | 托盘→放置→盖 | 未列 / 手机上移 / 外壳盖移开 |
| T30 | remove_pinned_note | 中等 | 2 | 50+50 | 拔出→归位 | 未列 / 黄钉移到中间 / 绿钉下移 |
| T31 | pencil_case | 中等 | 3 | 30+30+40 | 开拉链→填充→拉链 | 官网未列 |
| T32 | syring_water | 中等 | 2 | 50+50 | 工具化取液→注入 | 官网未列 |

## 2. 静态分析结果（可复算；人工语义归并，容差 ±1）

**2.1 检查点规模与权重**
- 节点总数 **94**（11×2 + 14×3 + 5×4 + 2×5）；任务均 2.94 个节点；节点平均权重 **34.0 分**（3200/94）。
- 首节点平均权重 **35.5 分**（1135/32）；终局节点 **39.8 分**（1275/32）；中间节点 **26.3 分**（790/30）。
  → **权重呈"两端重、中间轻"**：资源应向"最后一击"与"第一抓起"两端倾斜，中间环节相对可让。

**2.2 只完成第 k 个检查点的平均分（跨 32 任务）**
| 完成到 | 平均步骤分 | 增量 |
|---|---|---|
| 第 1 节点 | **35.5** | — |
| 第 2 节点 | **70.9** | +35.4 |
| 第 3 节点 | **93.6** | +22.7 |
| 全部 | 100 | +6.4 |
→ 只要抓住首节点就白拿约 1/3 分；前两节点拿约 0.7 分。**步骤分本质是"首节点成功率 + 终局完成率"的加权**，中间节点是噪声区。

**2.3 首节点主导性**
- 17/32 任务（53%）的首节点就是"抓起/夹持/拾起"类（T01,T02,T04,T05,T07,T08,T10,T11,T12,T13,T15,T18,T22,T24,T26,T28,T30）→ **该节点达成即得 25–50 分，与任务是否最终成功无关**。
- 其余 15 个任务首节点是：纯放置/有序放置 6（T06,T20,T21,T25,T27,T29）、填充容器 3（T03,T09,T23）、摆正/开合 5（T14,T16,T17,T19,T31）、工具化取液 1（T32）。

**2.4 终局节点性质**
- 29/32 任务的终局节点是**接触式精细操作**（插入 3、归位/放置 12、堆叠 2、闭合/盖 4、拉链 3、锁扣 1、倾倒/工具 2、拨动 1、摆正 1）；仅 T03（摆正）、T11（挑出）、T12（拨环）属非典型终局。
  → **成功率的天花板在终局节点**，与 RoboColosseum 观测到的「G1 任务 0 完成、只有部分分」一致。

**2.5 官方最高档人为干扰的语义分类（30 个任务有 h4）**
| 语义 | 任务数 | 例子 |
|---|---|---|
| 纯位移 | 21 | 杯向右、胶带右移、试管左移 |
| **语义级破坏（回滚/移除/占据/复位）** | **9（30%）** | 拉上后拉开(T19)、叠第二个后拿下(T27)、合上后被打开(T17)、叠完的毛巾翻开(T16)、中途把锁拿走(T12)、将插头拔起(T10)、外壳盖移开(T29)、放回传送带起点(T24)、人手握网口(T05) |
- 另：T14 的 **h1** 就是"拧开盖子之后拧动回来"（回滚）→ 含回滚干扰的任务合计 **10/30 = 33%**。

**2.6 难度 × 步数交叉（官方标签）**
- 困难 8：T05(2步) T09(4) T10(3) T12(3) T14(2) T16(5) T28(4) T29(3)
- 中等 12：T07(3) T11(3) T15(4) T18(4) T19(2) T22(4) T23(2) T24(2) T26(3) T30(2) T31(3) T32(2)
- 容易 12：T01(2) T02(2) T03(2) T04(3) T06(3) T08(2) T13(3) T17(5) T20(3) T21(3) T25(3) T27(3)
→ **难度由原语决定而非长度**（2 步的拧盖/拔网线是 Hard；5 步的整理文具是 Easy）→ 配比与算力的正确坐标是「原语族 × 节点位置」，不是任务长度。

**2.7 预训练池与任务集的关系**
- 32 挑战任务中至少 **10 个**在同构池里有同名/近同名小规模版（Toolbox_Storage、Store_Earphones、Open_Bottle_Cap、Connect_The_Network_Port、Unzip、Cap_The_Pen、Cover_The_Tool_Box、Cup_Storage、Fill_Basket、Color_Category/Organize_Desk 类）→ 可作**同任务不同实例的额外数据**。
- 池中另有约 110 个任务与 32 挑战任务**原语不同但 embodiment 相同** → 作**原语级预训练**。
- 官方 VLA-Base 的 README 只列 12 个数据集 → 池与挑战集**都未被公开基座充分吃掉**，这是本方案与"直接用基座微调"的差异化空间。

## 3. 瓶颈推断（榜单未公开，证据化）

| # | 推断瓶颈 | 证据/机理 | 对应创新点 |
|---|---|---|---|
| B1 | **动作块开环**：官方默认 16 步开环 ≈ 1.07 s | WMA README `action_horizon 16 / exe_steps 16 / control_freq 15` | IP-U3 / U8 / U10 |
| B2 | **均匀配比 + 无难度先验**：32 数据集各 ~1k，官方基座未按原语/难度加权 | `data_mix` / `dataset_and_weights` 默认均匀；平均分对硬任务短板极敏感 | IP-U1 / U9 |
| B3 | **目标与计分错位**：BC/flow 只看终态，官方按 94 个节点给部分分 | `score_steps[]` 分值公开 | IP-U5（并入 U8） |
| B4 | **无测试时搜索**：接口只约束返回块，不约束内部搜索 | README §3 | IP-U6 / U10 |
| B5（新增） | **无进度/判据机制**：单模型只看当前像素，不知道"我已完成第几步"，遇到回滚型干扰会重复劳动或自毁成果 | 官方 h4 中 30% 为语义级破坏（§2.5） | IP-U8 / U4 |
| B6（新增） | **算力错配**：终局节点 39.8 分、首节点 35.5 分，中间 26.3 分，但训练与评测资源几乎均摊 | §2.1 | IP-U1 / U10 |
| B7（新增） | **预训练语料未被利用**：公开基座只用了 12 个数据集，同构池约 120 任务闲置 | §0、§2.7 | IP-U9 / U10 |

## 4. 创新点清单（继承项已按本轮事实更新）

### IP-U1 检查点难度感知的数据配比（DADM）——继承并**升级坐标**
- **动机（本轮更新）**：难度由原语而非步数决定（§2.6）；首/终节点分值 35.5/39.8 > 中间 26.3（§2.1）。所以配比对象应是「任务 × 节点位置 × 原语族」，且每任务内部按节点位置重加权。
- **与现有方案差异**：官方 `data_mix` / `dataset_and_weights` 仅任务级、默认均匀；公开基座 README 只列 12 数据集；无人利用官方难度标签做先验。
- **技术可行性**：高。官方难度标签是**免费先验**：起步权重 Easy 1.0 / Medium 1.4 / Hard 2.2（归一化后每任务 0.0216 / 0.0293 / 0.0474），再在小规模网格上按"各任务探针成功率"拟合配比-性能关系（LM 侧 Data Mixing Laws, arXiv 2403.16952）。
- **所需资源**：32 数据集 ≈ 400 GB 磁盘；8×A100 × 2–3 周；每任务留 50 episodes 作探针集（与训练严格分离）。
- **落地步骤**：① 复现均匀配比基线；② 每任务探针集测**节点级**失败率（不是任务成功率）；③ 网格 6–8 点 → 拟合 → 外推；④ 全量训练 + 步骤分验证；⑤ 把节点位置权重写进采样器（首/终节点所在片段 ×1.5）。
- **风险**：探针分布与评测分布不一致（官方 5 类泛化场景不在数据里）→ 用 U10 合成的泛化变体做第二组探针。

### IP-U2 世界模型在环的泛化场景增广（WM-Aug）——继承，**用途收窄**
- **动机**：官方 WMA-0 的仿真模式本来就是"交互式合成数据引擎"，但官方后训练只用了 5 个数据集。
- **本轮改动**：不再追求"生成更多视频"，而是**定向生成官方协议里的干扰实例**（位移 / 实例替换 / 回滚），即 IP-U10 的生成后端；WM 只当数据引擎，不当推理器。
- **技术可行性 / 风险**：同上一轮；生成比例 ≤20%，变体只进表征与配比通道。

### IP-U3 反应式安全层（RSW）——继承，**降级为子模块**
- 保留 CBF-QP / 势场过滤（ee 空间 <1 ms），但按本轮结论**降级为 U8 快路径的一个插件**（碰撞规避 ≠ 进度判据，二者别混）。
- 风险不变：滤波与精细接触段打架 → 阶段门控 + 修改幅度上限。

### IP-U4 人为干扰「冻结-重感知-恢复」（FRP）——**并入 IP-U8，保留编号**
- 本轮证据（§2.5）：官方 h4 的 30% 是"回滚/移除/占据"，纯"检测到手→冻结"不足以应对——需要**识别哪个检查点被破坏并重做**。
- 因此 FRP 的正确形态是 U8 的"回归检测 + 重做"子模块；单独实现价值有限 → 本轮起不再单列，只在 U8 内引用 U4。

### IP-U5 步骤分对齐训练与推理（CAP）——**并入 IP-U8（作为 U8-T 训练目标子模块）**
- 本轮把"步骤分"从理念变成**可查表**：94 个节点的语义 + 分值全部公开（§1）。
- 保留其内核：过程奖励 / 节点条件化损失；并新增"按节点位置加权"（首/终节点片段权重 ↑）。
- 与 U8 的分工：U5 是"目标函数对齐"，U8 是"结构与判据"；二者共用同一张节点表。

### IP-U6 测试时世界模型重排（TTR）——继承，**降级为可选校验器**
- 视频扩散 rollout 的 P99 抖动与官方"交互可信度"条款冲突 → 默认关闭；仅在"判据置信度低且预算允许"时用轻量蒸馏模型交叉校验；超时即回退。

### IP-U7 接口与部署工程（DEP）——继承，**升格为一等公民（本轮有硬参数）**
- 新增硬约束推导：控制频率 15 Hz ⇒ 66.7 ms/步；7B 级 VLA 单次推理 80–250 ms ⇒ 至少 2–4 步开环；官方默认 16 步 ≈ 1.07 s 不可接受。
- 由此得到本方案的**双时间尺度部署模板**：慢路（VLA）每 8 步重规划一次（返回 `action_chunk_size=8`），快路（判据 + 回归检测）每步执行（目标 ≤10 ms）。
- 观测瘦身：`obs_delta_indices` 只订阅头左相机（240×320）+ 双腕（240×320）+ 双 EE 位姿（[-4,-2,0]）+ 双夹爪；`observation.language` 固定 [0]。
- N 端口：共享后端 + 端口→会话强隔离（`reset` 清空节点状态与历史），避免 A 机器人的判据状态污染 B。

### IP-U8【本轮旗舰】事件预训练检查点状态机（EPSM, Event-Pretrained Checkpoint State Machine）
- **动机**：三条独立证据指向同一处：① 94 个节点的分值与语义公开（免费监督）；② 最高档干扰 30% 是"回滚已完成检查点"（需要状态记忆与回归检测）；③ unseen-item 泛化只能靠关系/事件而非身份（需要 object-agnostic 判据）。而端到端 VLA 默认无任何进度机制（B5）。
- **与现有方案差异**：
  - 官方基座：无进度/判据模块，16 步开环，单一目标（终态 BC）。
  - BEHAVIOR-1K 亚军（arXiv 2611.13818）：进度条件 + 进度路由 + 动作候选聚合，但依赖**任务/技能专属 LoRA**（本赛疑似违规，见 §0 规则约束）且非桌面接触任务。
  - Grana（2611.24926）：组合式奖励模型识别"未完成子任务"——本方案把它**实例化到官方公开的 94 个节点上**，并加上"回滚检测"这一本赛事特有目标。
  - 差异点：**用官方协议编译节点图 + 事件级预训练判据 + 单权重节点条件化**，三者合一。
- **技术可行性**：中高。节点语义→原语族映射可半自动（人工写映射表 32×1h）；节点标签可由"演示按顺序经过节点"自动对齐（夹爪事件 + EE 速度分段）；判据模型可小（ConvNeXt-T / ViT-S，2 相机 + 状态，≤10 ms）。
- **所需资源**：
  - 数据：32 挑战集（对齐微调）+ ~120 同构池（预训练）+ DiverseManip（视频/WM）；约 500 GB。
  - 算力：判据预训练 4×A100 × 3 天；VLA 微调 8×A100 × 2 周；判据推理 1×4090（每端口独立或共享）。
  - 接口：判据需 ≤10 ms/步；VLA 慢路 ≤ 500 ms/8 步块。
- **落地步骤**：
  1. 编节点表：把 §1 的 94 个节点归入 8 原语族 + 双手/动态两个修饰；产出 `nodes.json`（含分值、类型、典型视觉证据）。
  2. 自动对齐节点标签：夹爪开合事件 + EE 位姿速度/加速度变化点 → 分段 → 与节点序列按类型+顺序匹配；人工抽检 50 episodes/task 校正。
  3. 训练判据（多任务共享编码器 + 5 个头）：接触事件、支撑/容器占据、开合状态、节点完成度、**节点回滚**。
  4. VLA 微调：指令后拼接 `<node:k>` token，训练时按节点标签条件化（单权重、单模型，符合"禁止单任务分别调优"的约束）。
  5. 推理闭环：快路每步判据 → 推进/回滚/重做决策；慢路按节点条件生成动作块。
  6. 消融：见 §7 E3。
- **风险**：
  - 软真值节点（"盖是否合上""折叠是否到位"）判据错 → **缓解**：判据置信度低时退化为"保守推进"（不冒险进入高风险终局节点），并保留 U6 作为可选交叉校验。
  - 节点自动对齐错位 → **缓解**：类型先验 + 人工抽检 + 对齐置信度低的 episode 弃用。
  - 规则风险："单模型"是否允许内部多模块/多 LoRA → **缓解**：全部做成单权重栈 + 条件 token，不做 per-task 参数；提测前向官方书面确认。
  - 回滚误报导致原地打转 → **缓解**：单 episode 内回滚重做次数上限 + 步数预算联动（§6.3）。

### IP-U9 桌面物理事件预训练（Desk-Physics Pretraining, DPP）
- **动机**：官方 VLM-Base 的继续预训练在**语义空间**（检测/分割/3D/空间/轨迹），缺**接触与事件空间**；unseen-item 轴要求判据与身份无关。预训练对象从"任务与画面"下沉到"事件与判据"。
- **与现有方案差异**：官方给的是"机器人数据继续预训练 → 动作头"；本方案是"**先用同构池把事件/判据/原语学出来，再对齐 32 任务**"（两阶段），且判据是**可单独评测的产物**（能离线打分、能跨任务复用）。
- **技术可行性**：中高。DPP 语料 = ~120 同构池 + 32 挑战集 + DiverseManip；目标函数：事件分类、支撑关系变化、容器占据、节点完成度、回归检测；架构：共享视觉编码器（可用官方 VLM 的视觉塔冻结/轻调）+ 轻量状态分支。
- **所需资源**：4×A100 × 3–5 天；编码器可复用 UnifoLM-VLM-Base 权重（省算力）。
- **落地步骤**：① 池数据集统一转 LeRobot→RLDS/特征缓存；② 事件标签自动抽取（夹爪 + EE + 视觉变化点）；③ 训 DPP 编码器与 5 个头；④ 在 32 任务上微调判据；⑤ 判据作为 U8 的快路与 U10 的生成筛选器。
- **风险**：池数据与挑战数据的"风格/场景"不同（池里有些任务在别的桌面布置）→ 缓解：池只用于原语/事件预训练，挑战集用于节点级微调；用域内/域外两组探针分别报告。

### IP-U10 协议逆向的泛化数据合成（Protocol-Reverse Data Synthesis, PRDS）
- **动机**：官方把每个任务的泛化实例化**写在 info.json 里**（"缺少红色杯子和塑料架子""拉上拉链之后拉开""中途把锁拿走"）。这是**同分布**的干扰剧本，可直接当作训练分布来合成——而不是泛泛地做域随机化。
- **与现有方案差异**：域随机化只改背景/纹理；本方案改的是**评测语义**（实例替换 / 目标位移 / 回滚 / 移除 / 占据 / 复位），且剧本来自官方文本 → 分布对齐度最高。
- **技术可行性**：中。位移/替换可用 WMA-0 仿真模式或几何编辑合成；"回滚/移除"需要**时序**编辑（把完成后的状态倒回去）→ 用 WMA-0 的交互式仿真从中间状态续演，或真机自采（更贵但更真）。生成结果必须**只进辅助监督**（表征/一致性/配比），不直接作为动作回归真值（防伪影污染动作头）。
- **所需资源**：1–2×A100 生成；剧本解析器（从 info.json 自动抽 human/unseen 描述 → 结构化三元组）；磁盘 1–2 TB。
- **落地步骤**：① 写 `protocol.json` 解析脚本（30 行，产出每任务的 {unseen_variant, displace, undo, remove, occupy, reset} 标签）；② 每个任务生成 3–5 个变体（位置 / 实例替换 / 回滚）；③ 回滚变体优先（30% 任务官方 h4 就是回滚）；④ 变体作为 U8 判据的"回滚正样本"与 U9 的增广；⑤ 消融验证 §7 E3。
- **风险**：合成伪影 → 缓解：判别器过滤 + 只用于判据/表征 + 生成比例 ≤20%；真机自采优先补最关键的 8 个任务。

### IP-U11 预算感知的检查点调度（Budget-Aware Checkpoint Scheduling, BACS）
- **动机**：步分是部分分，"继续冒险冲终局"与"回头补一个便宜节点"的取舍应由**期望分/步**决定，而不是贪心。
- **与现有方案差异**：常规策略只朝终态走；本方案在节点 DAG 上做一步前瞻 DP，输出 (继续/重试/跳过/收尾) 与期望分增益，并受 episode 步数/时限预算约束。
- **技术可行性**：中。节点 DAG 已知（每任务 2–5 节点，链式为主），转移概率由判据给出；剩余步数上限需向官方确认（手册需登录）。
- **所需资源**：CPU 级 DP（每步 <0.1 ms），无额外模型。
- **落地步骤**：① 向官方确认每 episode 步数/时限；② 以判据置信度为节点成功概率估计；③ 每 k 步做一次 DP 决策；④ 用"期望分/步"做动作门控。
- **风险**：步数上限未知 → 决策退化为"只做保守推进"；DP 概率估计不准 → 用保守下界（悲观估计）避免高风险动作。

### IP-U12 失败驱动数据飞轮 + 评测视频挖掘（Failure-Driven Flywheel, FDF）
- **动机**：RoboColosseum 与 RoboColosseum 式跨站评测都显示：**失败案例比成功案例信息量大**；官方 runs 页将提供"完整评测视频"（提测后可得）。配合 arXiv 2611.34698（失败驱动数据飞轮：按失败率重新分配数据生成配额）。
- **与现有方案差异**：多数队伍把失败案例当废数据；本方案把每次失败自动转成"失败地图（任务 × 条件 × 节点）→ 数据配额 → 再合成/再采集"的闭环。
- **技术可行性**：高（流程工程 + 少量脚本）。
- **所需资源**：真机采集时间（主要成本）；存储；分析脚本（视频→节点判据→失败地图）。
- **落地步骤**：① 自建 8–12 任务小评测台（条件：位置/干扰物/背景/未见物品/人为，含回滚）；② 每次 rollout 自动打节点标签 + 记录失败类型；③ 失败地图驱动 U10 合成与 U9 数据配额；④ 每月复评。
- **风险**：自建条件与官方条件不完全一致 → 缓解：以官方 info.json 的 human/unseen 文本为脚本来源，尽量对齐。

## 5. 旗舰方案 EPSM 的结构与伪代码

### 5.1 系统结构

```
                 ┌──────────────── 慢路（每 replan_every 步一次，~150–400 ms）────────────────┐
obs_t ──► 节点条件化 VLA（单权重，指令 + <node:k> token + 观测堆叠） ──► 动作块 (T_a=8) ──┐
                 ▲                                                                  │
                 │ node_token(k)                                                     │ 执行
                 │                                                                  ▼
┌── 快路（每步一次，目标 ≤10 ms）──┐                                          真机 G1
│ 判据/进度头：p(node k 完成)、p(回滚) │◄──────────── obs_t+1 ───────────────┘
│ 状态机：ADVANCE / REDO / HOLD       │
└────────────────────────────────────┘
```

### 5.2 节点表（编译产物，节选格式）

```json
{
  "task": "T19", "slug": "zip_up", "difficulty": "Medium",
  "nodes": [
    {"i": 0, "type": "ALIGN", "zh": "摆正收纳包", "score": 50,
     "evidence": ["object_pose_delta", "container_axis_alignment"], "reversible": true},
    {"i": 1, "type": "ZIP_CLOSE", "zh": "拉上收纳包拉链", "score": 50,
     "evidence": ["zipper_gap_width", "hand_motion", "gripper_state"], "reversible": true,
     "undo_by": ["human_4: 拉上拉链之后拉开"]}
  ],
  "undo_scripts": ["human_1: 把包向左边移动", "human_4: 拉上拉链之后拉开"],
  "unseen_variant": null
}
```

### 5.3 节点标签自动对齐（离线）

```python
def align_episode(ep, nodes):
    segs = segment_by_events(ep)                      # gripper toggle / EE speed & accel change points
    cands = match_by_type_and_order(segs, nodes)      # type prior + monotonic order
    if len(cands) != len(nodes) or min(c.conf for c in cands) < 0.5:
        return None                                    # 弃用，交人工
    return cands
```

### 5.4 推理封装（符合官方 API）

```python
class EPSMPolicy:
    def __init__(self, vla, judge, token, replan_every=8):
        self.vla, self.judge, self.token = vla, judge, token
        self.replan_every = replan_every

    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [-2, 0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [-1, 0],
                "observation.images.cam_right_wrist": [0],
                "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.left_gripper": [0],
                "observation.state.right_gripper": [0],
            },
            "image_resize": {
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [240, 320],
                "observation.images.cam_right_wrist": [240, 320],
            },
            "action_chunk_size": 8,
            "token": self.token,
        }

    def reset(self):
        self.k, self.confirmed, self.undo_count, self.buf = 0, set(), 0, []

    def get_action(self, obs):
        st = self.judge(obs, self.k)                     # fast path, <=10 ms
        if st.undo is not None and st.p_undo > 0.6 and self.undo_count < 2:
            self.k = st.undo
            self.undo_count += 1
            mode = "REDO"
        elif st.p_done >= 0.75:
            self.confirmed.add(self.k)
            self.k = min(self.k + 1, self.n_nodes - 1)
            mode = "ADVANCE"
        else:
            mode = "HOLD"

        if mode == "REDO" or len(self.buf) == 0 or self.steps % self.replan_every == 0:
            self.buf = self.vla(obs, instruction=obs["observation.language"],
                                node_token=f"<node:{self.k}>")
        out, self.buf = self.buf[:8], self.buf[8:]
        self.steps += 1
        return {"meta.token": self.token,
                "action.left_gripper": out["lg"][:, None],
                "action.right_gripper": out["rg"][:, None],
                "action.pivot": out["pivot"],
                "action.left_ee_pose_gripper_base": out["l_ee"],
                "action.right_ee_pose_gripper_base": out["r_ee"]}
```

### 5.5 判据（DPP）训练头与预训练任务

| 头 | 目标 | 标签来源 | 迁移价值 |
|---|---|---|---|
| h1 接触事件 | grasp / contact / insert / release | 夹爪事件 + EE 速度 | 原语通用 |
| h2 占据关系 | 物体是否进入容器/目标位 | 视觉变化点 + 位姿 | unseen 物品关键（不看身份） |
| h3 开合状态 | 盖/箱/拉链 开↔合 | 几何线索（缝隙宽度、铰链角） | 3 类终局节点 |
| h4 节点完成度 | P(node k 已完成) | §5.3 自动对齐 | 主任务 |
| h5 回滚检测 | P(node k 被破坏) | U10 合成的 undo 变体 + 真机采集 | 本赛事特有 |

## 6. 推导

**6.1 期望步骤分分解**
单任务得分 S = Σ_i w_i·1[node_i 完成]，其中 w_i 取自官方 `score_steps`（Σw_i = 100）。跨任务平均分 = (1/32)Σ_任务 Σ_i w_i·P(node_i 完成)。
在 <30% 成功率的格局下，P(全节点完成) 小，而 Σ w_i·P_i 可以很大 ⇒ **排名函数更接近"节点完成概率的加权平均"而非"全成功概率"**。

**6.2 前 k 节点的期望分（用官方分值直接算）**
E[S_k] = (1/32) Σ_任务 Σ_{i≤k} w_i = 35.5 / 70.9 / 93.6 / 100（k = 1/2/3/全部）（§2.2）。
推论：把 k=1 提到 k=2 的边际收益最大（+35.4 分/任务平均）；k=3→4 只剩 +6.4。**训练与评测资源应优先补齐"前两个节点"的成功率，而不是把末端做到极致**——但末端同时决定成功率（成功率 = 全节点完成），故策略应是"前两节点保底 + 末端攻坚"。

**6.3 边际决策：重试 vs 前进 vs 收尾**
设在节点 k，剩余预算 T_rem 步，重试一次成功概率提升 Δp_k，消耗 c 步；每步的影子价格 v = (剩余可达分)/T_rem。
- 重试节点 k 有益 ⟺ w_k·Δp_k > c·v；
- 放弃当前节点转下一节点（若存在）有益 ⟺ w_{k+1}·p_{k+1} > w_k·(p_k − Δp_k)；
- 收尾（停止操作保分）有益 ⟺ 剩余节点期望分 < c_stop·v。
其中 p_k 由判据给出、v 由步数预算给出（**T_rem 需向官方确认**，手册需登录）。未确认前用悲观下界（p̂ = max(0, p−0.2)）执行，宁可保守。

**6.4 回滚检测的盈亏平衡**
期望收益 = P(真回滚)·w_被破坏节点 − P(误报)·c_false·v。
以 §2.5 的 30% 任务存在回滚型 h4、平均终局权重 39.8 分计，取 w ≈ 40、c_false ≈ 6 步、v ≈ 0.67 分/步（100 分 / 150 步的保守估计，步数上限待确认）：误报成本 ≈ 4 分/次；只要 P(真回滚)·40 > 4，即 P(真回滚) > 10%，检测就划算。→ **回滚检测是高期望值、低门槛的组件**，阈值可放宽（宁多检不漏检）。

**6.5 双时间尺度延迟预算**
控制频率 15 Hz ⇒ 66.7 ms/步。VLA（7B，2–4 相机 240×320，8 步块）单次 ~150–400 ms ⇒ 慢路每 8 步重规划（块内开环 533 ms）比官方 16 步（1.07 s）把"碰撞/干扰后的暴露窗口"减半，同时保留吞吐。快路判据需 ≤10 ms 才能逐步执行（留 3× 余量给网络与序列化）。N=3 端口共享后端时，慢路批处理需排队 → 建议 1 台慢路机 + 2 台快路机，或按端口分配。

## 7. 实验设计（预注册，尚无真机结果）

| 编号 | 目的 | 设定 | 指标 | 通过阈值 | 预算 |
|---|---|---|---|---|---|
| E0 | 数据与基座准备 | 下载 32 集 + 120 池（~500 GB）；跑通官方 `run_server/run_client` 本地联调 | token 校验通过、无 ACTION REJECTED | 100% 通过 | 2 人日 + 0.5 TB 盘 |
| E1 | 节点标注质量 | 32 任务各抽 20 episodes 自动对齐 + 人工校正 | 与人工标注一致率、段边界误差 | ≥85% 一致 | 3 人日 |
| E2 | 判据离线评测 | held-out 50 eps/task（与训练严格分离） | 节点完成 F1；回滚检测 P/R；延迟 P50/P99 | 节点 F1 ≥0.75；回滚召回 ≥0.7；判据 P99 ≤10 ms | 4×A100×2 天 |
| E3 | 训练消融（8 任务子集：T10,T19,T26,T16,T27,T14,T05,T28） | A 均匀配比基线 / B +U1 配比 / C +节点条件(U8-T) / D +判据闭环(U8 全) / E +DPP 预训练(U9) / F +协议合成(U10) | 平均成功率、平均步骤分、节点级 F1 | D/E/F 相对 A：步骤分 +≥5 分且成功率不降 | 8×A100×2 周 |
| E4 | 真机小样 A/B | 8 任务 × 4 条件（clean/位置/干扰物/人为含回滚）× 10 eps × 3 seeds | 成功率、步骤分、回滚恢复率 | 回滚条件下步骤分 +≥8 分 | 真机 3 天 |
| E5 | 可信度与并发 | N=3 端口共享后端，长跑 | 逐步延迟 P50/P99、动作统计异常率、串扰次数 | P99 抖动 ≤20 ms；串扰 0 | 1 天 |
| E6 | 消融判读规则 | 若 E2 节点 F1 <0.7 或回滚召回 <0.6 | — | EPSM 降级为训练侧加权（并回 U1/U5），不再投入接口工程 | — |

## 8. 已完成产出（静态事实分析，非真机实验）

- §1 的 32 任务全表（官方协议逐字段转录）、§2 的 6 组统计（节点规模/前 k 节点曲线/首节点主导性/终局性质/干扰语义分类/难度×步数交叉）、§3 的 B1–B7 瓶颈推断、§5.2 的节点表 JSON schema。
- 上述均为**对官方公开数据的确定性计算或人工语义归并**（归并容差 ±1），可由任何人用同一批 info.json 复算；不含任何虚构的实验数值。

## 9. 优先级与资源

| 编号 | 预期涨幅 | 成本 | 风险 | 依赖 | 建议 |
|---|---|---|---|---|---|
| IP-U7 | 保底（防 0 分） | 低 | 极低 | 无 | 第 1 周 |
| IP-U8 | **高**（旗舰） | 中高 | 中 | U7、节点表 | 主线 A，第 2–4 周 |
| IP-U1 | 高 | 中 | 低 | 基线复现 | 主线 A，与 U8 并行 |
| IP-U9 | 中高 | 中 | 中 | 数据池 | 主线 B，第 3–5 周 |
| IP-U10 | 中高 | 中 | 中 | U9、WMA | 主线 B，第 4–6 周 |
| IP-U3 | 中 | 低中 | 中 | U7 | 并行小改 |
| IP-U11 | 中 | 低中 | 中 | 官方步数上限确认 | 第 5 周 |
| IP-U6 | 低中 | 高 | 高 | U5/U8 | 可选，默认关 |
| IP-U12 | 复利型 | 低中 | 低 | 自建评测台 | 持续 |

资源总览（8×A100、6 周）：数据 1 周；U7 + E0/E1 1 周；U1 网格 2 周；U8/U9 训练 3 周（与 E2 交叠）；U10 合成 2 周（可并行）；真机 E4 3 天；E5 1 天。

## 10. 修剪与继承记录

- **继承**：U1（升级坐标为「任务 × 节点位置 × 原语族」+ 官方难度先验）、U2（用途收窄为 U10 的生成后端）、U3（降级为 U8 快路插件）、U6（降级为可选校验器，默认关）、U7（升格为一等公民，新增双时间尺度部署模板）。
- **合并**：U5 → U8 的训练目标子模块（U8-T）；U4 → U8 的回归检测/重做子模块（U8-R）。两编号保留以便追溯，下轮起不再单列。
- **新增**：U8（旗舰）、U9（DPP 事件预训练）、U10（协议逆向合成）、U11（预算感知调度）、U12（失败驱动飞轮）。
- **被本轮否掉的路子**：① 每任务一个 LoRA + 路由（疑似违反"禁止单任务单独调优组合"，待手册确认）；② 纯世界模型 rollout 规划（延迟/可信度风险）；③ 纯任务级微调（覆盖不了 5 类泛化轴）；④ 更长历史建模（3–5 节点不需要）。
- **下轮必查**：① leaderboard.html / runs.html 是否上线（有分数后重估 B1–B7）；② 官方手册中的 episode 步数/时限、是否允许内部多模块与条件 token、单模型判定口径（可直接问 challenge_support@unitree.com）；③ 是否开放"提交测试"自助评测（本账号可提前拿 run 视频喂 U12）。

## 11. 一句话押注

**当前最值得押注：IP-U8（事件预训练检查点状态机）——它把官方公开的 94 个得分点从"计分细则"变成"可验证的状态机与免费监督"，并且直接瞄准官方最强的一档干扰（30% 任务的人为 h4 是撤销/移除/复位），同时用同构 ~120 任务池预训练出与物体身份无关的判据。**

## 12. 参考文献与来源（2026-11-28 检索核实）

**赛事/官方**
- 任务集与提交说明：[challenges.html](https://unibot.unitree.com/challenges.html)；[index.html](https://unibot.unitree.com/index.html)；[leaderboard.html](https://unibot.unitree.com/leaderboard.html)；[runs.html](https://unibot.unitree.com/runs.html)
- 任务协议（32 份）：`https://unibot.unitree.com/tasks_v2/<slug>/info.json`（slug 清单见官网内联脚本；示例：[plug_charger](https://unibot.unitree.com/tasks_v2/plug_charger/info.json)、[zip_up](https://unibot.unitree.com/tasks_v2/zip_up/info.json)）
- 接入规范：[unibot_submission README](https://github.com/unitreerobotics/unibot_submission)
- 基座：[unifolm-vla](https://github.com/unitreerobotics/unifolm-vla)、[项目页](https://unigen-x.github.io/unifolm-vla.github.io)、[unifolm-world-model-action](https://github.com/unitreerobotics/unifolm-world-model-action)
- 数据：[UniBot-V1 collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[G1_Dex1_PlugCharger](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger)、[UnifoLM_G1_Dex1_Dataset collection](https://huggingface.co/collections/unitreerobotics/unifolm-g1-dex1-dataset)
- 报道（二手）：[凤凰网/新浪 2026-07-10](https://news.qq.com/rain/a/20260710A09S2Q00)、[什么值得买 2026-07-13（泛化五维与规则转述）](https://post.smzdm.com/p/aom7nmp7/)、[MyXmr 2026-07-10](https://myxmr.com/en/news/unitree-launches-unibot-world-challenge)
- 外部锚点：[RoboColosseum arXiv 2611.02497](https://arxiv.org/abs/2611.02497)、[Embodied Wire 报道](https://embodiedwire.com/robocolosseum-real-robot-benchmark)

**学术文献（arXiv API 核实标题/日期/摘要）**
- 2611.24926 Grana：组合式奖励模型做长程进度建模
- 2610.23769 Not All Actions Contribute Equally：从粗演示精确定位进度
- 2610.39125 ReSTEP：阶段标签 + 帧级错误标注的进度监测基准
- 2611.13818 WAM（BEHAVIOR-1K 2026 亚军方案）：进度条件 + 进度路由 + 动作候选聚合
- 2611.30145 RMR-VLA：记忆推理式状态与子目标接地
- 2611.25134 GEMS：子目标引导的长程世界模型规划
- 2610.24981 DreamCan：稀疏视觉子目标规划
- 2611.18298 Objectives as Policies：VLM 代价程序 + 采样式 MPC
- 2611.33925 WorldReforge：用仿真失败训练世界模型
- 2611.34698 失败驱动的 VLA 后训练数据飞轮
- 2611.32017 Agent-State LAM：把智能体状态从潜动作中解耦
- 2611.31901 PreWAM：潜未来预测空间设计
- 2611.30963 Foresight Forcing：3D 特征空间中的空间前瞻
- 2611.28551 PhysPPF：过去/当下/未来物理表征
- 2610.13024 世界动作模型需要什么视觉表征
- 2609.18016 因果历史测试时扩展做失败恢复
- 2603.18091 TokenPB：VLA 动作自验证（token 概率分桶）
- 2403.16952 Data Mixing Laws（上一轮继承）
- 2606.00773 SafeVLA-Bench、2609.13231 ShieldVLA、2512.23703 Robo-Dopamine、2608.15680 Robo-Dopamine 2.0、2505.18719 VLA-RL、2606.23617 RECALL（上一轮继承）
<!-- ARTIFACT:END -->
