# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U8 轮产物区：UniBot 参赛创新点清单 v8

## 0. 方案概览 v8

### 名称：**PROGRESS-UNIBOT v8 · LEDGER-MVP**

主干不变：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层 + U5 W1 FLEET-SERVE + U6 纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）+ U7 W7 OBJECT-BRIDGE / T2 两阶段课程。杠杆由十三升为**十六**（净增 3、剪 1）：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1-U4 定义 |
| L8 | W1 FLEET-SERVE | U5-U7 继承 | 一份权重 + N 端口 + EDF 微批 + **每端口上下文槽与回退缓存** |
| L8' | W2 底盘纪律 | **U8 精修** | 底盘/腰/站姿为常量（F75），全部动作预算投入双臂；angle_z 留作偏航微调 |
| L9 | W4 TWIN-LOOP | **U8 改造** | 回放指标升级为**得分点级部分分**；**生成档剪掉**，新增 ATTR-CF 外观反事实增广 |
| L10 | W5 EMBED-EXEC → **SPEC-EXEC v2** | **U8 改造** | 窗口预算改为承载"证据复核 + 跨模态互证 + 扰动检测"，L0.5 触发源扩展为上下文残差 |
| L11 | W6 TOOL-API | **U8 扩展** | 新增 `place_at_slot` / `open_close` / `revert_check`；夹爪尺度写死 close=0.0、open≈4.5–5.5 |
| L12 | W7 OBJECT-BRIDGE | **U8 双轨** | 家族+属性条件先验；形状用 DINOv2、颜色属性用 CLIP/VLM-Base |
| L13 | T2 两阶段迁移课程 | 继承 | DiverseManip → 32 任务 |
| **L14** | **W8 RUBRIC-LEDGER（上下文理解）** | **新增 P0/P1** | 任务卡路由表 + 得分点程序 + **可撤销证据账本** + 上下文残差 |
| **L15** | **W9 MVP-SLICE（最小可行产品）** | **新增 P0** | 特性开关矩阵 + G0–G5 验收门 + **异常防火墙** + 静态模态声明预算 |
| **L16** | **ATTR-CF 外观反事实增广 + 步骤级弱监督** | **新增 P1** | 对齐官方"颜色/材质替换"扰动分布；用夹爪事件切分 94 类得分点段 |

**优先级**：W8 路由表+步骤程序 = P0（纯离线、零风险、决定其余一切）；W9 MVP-SLICE 与异常防火墙 = P0（纯工程、确定性收益）；证据账本 = P1（依赖 E-U8.3 标签质量）；ATTR-CF = P1；W7 双轨编码器 = P1；W4 生成档 = **已剪**。

**本轮方向纠偏**：上下文理解 = 把官方得分点当作可执行程序（查表 + 证据核对），不是"更大的语言模型"；多模态交互 = 一次性静态声明下的带宽/延迟预算 + 跨模态互证做扰动检测，不是"再加模态"；最小可行产品 = 以"得分地板"（G-only 580 分 / G+P 2270 分）倒推的最小可信切片 + 逐门验收，不是"先把 13 根杠杆做完"。

---

## 1. 事实卡 v8

### 1.1 本轮新核实（F68-F78，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F68** | 官方**逐任务评分细则公开**：`tasks_v2/<slug>/info.json?v=2026-07` 含 `task_id` / `difficulty` / `scoring_points`（逐条含分值）/ `score_steps`（结构化）/ `generalization` / 5 个示例 episode 与视频；站点脚本注明得分点分值"authoritative, sourced from the official task spreadsheet"；32 任务已全部抓取冻结 | unibot.unitree.com/challenges.html（内联 `TASKS` 与 `tasks_v2/` 路径）+ 32 份 `tasks_v2/*/info.json` |
| **F69** | **得分点结构**：2 步×11（50/50）、3 步×14（30/30/40）、4 步×5（25×4）、5 步×2（20×5）；合计 **94 个得分点 / 3200 分**；难度 Easy 12 / Medium 12 / Hard 8；**仅完成首步得分点即 1135 分（35.5/任务）** | 同 F68 的 32 份 info.json |
| **F70** | **每任务泛化注记（官方口径）**：`unseen_object_3` 22 个任务有，内容以"换颜色/款式/材质/品类"为主（"缺少红色杯子和塑料架子""没有其他积木 只有塑料积木""除了塑料类型""不同的网线跟端口"…）；`human_1_note`/`human_4_note` 27 个任务有，内容多为**移动物体**或**撤销已完成动作**（"将叠完的毛巾翻开""笔盒合上之后手动打开""盖上箱子盖移开""叠了第二个之后拿下第二个""中途把锁拿走""把插头拔起""放回传送带起点"）；T31/T32 无 generalization 字段；unseen_1/2、human_2/3 未公开 | 同 F68 |
| **F71** | HF `meta/tasks.parquet` 的 `task` 字段 = **5 条同义改写以 `@` 拼接**；32×5 = **160 条英文指令串**；官网另有 32 条中文简述。指令结构含属性（颜色/大小/类别）、计数（all/each/水果1）、顺序（right to left、red-green-blue）、地标（marked spot）、工具（syringe/key）、多阶段（then） | huggingface.co/datasets/unitreerobotics/G1_Dex1_*/resolve/main/meta/tasks.parquet（实测 14 任务）+ F68 |
| **F72** | **评测接口全量规格**：观测 = 4 路 480×640 RGB + `left_arm[7]/right_arm[7]` + 左右 `ee_pose_gripper_base[6]` + 左右 `gripper[1]` + `lower_body[15]` + `language`；`obs_delta_indices` 同时决定"传哪些键"与"堆叠深度"，offset ≤0 严格递增，历史不足用第一帧补齐；`language` 必须恰 `[0]`；动作 = **23 维**（7+7+1+1+7），shape 恰为 `(T_a, dim)`、dtype `float32`、缺键/多键均报错、`meta.token` 每步校验 | github.com/unitreerobotics/unibot_submission README §2/§3 + example/example_env.py + policy/web_policy.py |
| **F73** | **传输与容错**：websocket+msgpack；图像 **JPEG q=95 4:4:4**（每帧一个 blob），非图像数组走原始 buffer；**服务端异常 → 回传 traceback 文本帧并关闭连接**（端口失联）；N 机器人对应 **N 连续端口 8765…8765+N−1**，共享后端须并发安全 + **每端口状态隔离**；§6 明确"每步响应延迟及其波动、动作统计规律性"会被记录并**可能与成绩并列展示** | policy/web_policy.py（`_DEFAULT_JPEG_QUALITY=95`、`_is_image`、`PolicyService._on_connection` 异常分支）+ README §5/§6 |
| **F74** | **数据侧特权模态清单**：挑战集 37 个 feature 中，评测**不提供**的有 `state_d435`、`state_torso`、`waist_state_joint`、双腿、`recomputed_ee_valid`、EE-pose-in-torso、`action_torso/action_d435/base_command/gripper_controls` 等；相机键需改名：数据集 `head_stereo_left/right`、`wrist_left/right` → 评测 `cam_left_high/right_high`、`cam_left_wrist/right_wrist` | G1_Dex1_HangCup `meta/info.json` + 数据卡 README |
| **F75** | **数据统计常量**：`action.left_gripper ∈ [0.01,4.5]`（mean 4.462, std 0.229）；`action.pivot` mean `[0,0,0,0,0.15,0,0.738]`、std `[0,0,0.0072,0,0.0003,0,0.0064]`、angle_z∈[−0.8,0.8]、height∈[0.654,0.74]；`action.lower_body` 15 维均值 `[-0.39,-0.01,-0.022,0.65,-0.263,0.011, -0.402,-0.069,0.003,0.637,-0.255,0.067, -0.006,-0.009,0.162]`；EE-pose(base) x∈[0.164,0.412], y∈[−0.055,0.375], z∈[0.052,0.303] | G1_Dex1_HangCup `meta/stats.json` |
| **F76** | 榜单/运行记录仍"即将发布 Coming Soon"；首页愿景："单模型多任务"（通才模型赛道）、"跨任务、跨物品、抗干扰" | unibot.unitree.com/{leaderboard,runs,index,challenges}.html |
| **F77** | 数据/模型/提交面无变化：32 个数据集 item `lastModified` 均为 **2026-10-14**（U7 记录的 9-11 是集合首版时间，10-14 有批量更新）；模型仍 8 个；提交仓库 tree sha 仍 `edd0a1c` | huggingface.co/api/collections/...、api/models?author=unitreerobotics、api.github.com/.../trees/main |
| **F78** | 数据卡：**头部相机是已校正立体对**（"Head stereo cameras (rectified)"）；Dex1 夹爪行程 5.5→0.0（开→闭），右夹爪观测 min 到 −0.19（轻微过冲） | G1_Dex1_HangCup README.md + stats.json |

F1-F67 全部继承（本轮复验：官网四页无内容变化、数据集/模型面无新增、提交仓库无更新）。**H-2 升 v8**：B24-B30 新增，B17 修正（特权模态清单具体化），B20 部分收敛（未见物品口径＝颜色/款式/材质替换）。

---

## 2. 本轮已完成的实验（E-U8.0：官方评分细则与泛化注记全量核验）

### 2.1 数据采集路径（可复现）

```bash
# 32 个任务的评分细则与泛化注记（官网静态资产，勿用 curl 直连：边缘 WAF 拦截）
#   https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07
#   slug 清单来自 challenges.html 内联脚本的 TASKS 数组
SLUGS=(hang_the_cup fruit_basket_collection pack_the_doll sort_fruit disconnect_ethernet \
       color_arrangement place_photo_frames organize_bookshelf toolbox_storage plug_charger \
       pick_out_battery unlock organize_test_cube open_pill_bottle organize_tools fold_towel \
       organize_stationery pack_bag zip_up paper_cup_stacking clear_plates spell_robot \
       store_racket sort_food_conveyor stack_cups plug_in_ethernet stack_bowls_three \
       store_earphones pack_iphone remove_pinned_note pencil_case syring_water)

# 160 条指令串（HF LeRobot v3 tasks.parquet，task 字段以 '@' 分隔 5 条改写）
for t in HangCup ArrangePlates OrganizeStationery; do
  curl -sL "https://huggingface.co/datasets/unitreerobotics/G1_Dex1_${t}/resolve/main/meta/tasks.parquet" -o ${t}.parquet
done
```

### 2.2 结果 1：32 任务全量表（官方原始字段 + 本轮能力分解）

「核心分」= 只用通用抓取/放置/语义匹配即可拿到的分；「残差」= 需要铰链闭合/插入/拧转/折叠/倾倒的分。

| ID | 任务(en) | 难度 | 得分点(分) | unseen_object_3 注记 | human_1 / human_4 注记 | 核心分 | 残差 |
|---|---|---|---|---|---|---|---|
| T01 | HangCup | Easy | 50,50 | 缺少红色杯子和塑料架子 | 杯子向后 / 杯子向右 | 100 | 0 |
| T02 | FruitCollection | Easy | 50,50 | 缺少不同果篮 | 水果向前 / 水果向右 | 100 | 0 |
| T03 | PackDoll | Easy | 50,50 | 缺少绿色和紫色娃娃 | 娃娃向前 / 娃娃向右 | 100 | 0 |
| T04 | FruitSorting | Easy | 30,30,40 | 缺少其他款式的盘子 | 橘色盘子向左移动 / 把梨往右移动 | 100 | 0（需色-盘匹配） |
| T05 | DisconnectEthernet | Hard | 50,50 | 缺少其他颜色的短网线 | 把网线另一头也插上 / 移动道具手握网口 | 50 | 50（拔插） |
| T06 | ColorArrangement | Easy | 30,30,40 | 没有其他积木 只有塑料积木 | 绿色积木向右移动 / 红色积木向前移动 | 100 | 0（需色-序匹配） |
| T07 | PlacePhotoFrame | Medium | 30,30,40 | 只有一种相框 | 相框向上移动 / 相框向上移动 | 70 | 30（展开支架） |
| T08 | OrganizeBookshelf | Easy | 50,50 | — | 抓到书后挪动架子 / 书向右 | 100 | 0 |
| T09 | ToolboxStorage | Hard | 25×4 | — | 胶带向后移动 / 胶带向右移动 | 50 | 50（盖+锁） |
| T10 | PlugCharger | Hard | 30,30,40 | 缺少其他颜色的插排 | 抓插头前进行移动 / 将插头拔起 | 60 | 40（插入） |
| T11 | PickOutBatteries | Medium | 30,30,40 | 缺少黑色电池 | 抓取电池之前动底座 / 抓电池之后动绿色盒子 | 100 | 0 |
| T12 | Unlock | Hard | 30,30,40 | 缺少一把绿色锁 | 锁向左移动 / 中途把锁拿走 | 30 | 70（拧钥匙+拨环） |
| T13 | ArrangeTestTubes | Easy | 30,30,40 | 不同类型的试管 | 试管向右移动 / 试管向左移动 | 100 | 0（需身份-槽位匹配） |
| T14 | PourOutMedicine | Hard | 50,50 | 缺少不同颜色的药品收纳盒 | 拧开盖子之后拧动回来 / 把瓶子向左移动 | 0 | 100（开盖+倾倒） |
| T15 | OrganizeTools | Medium | 25×4 | — | 钳子向左移动 / 螺丝刀向右移动 | 100 | 0（需右到左顺序） |
| T16 | FoldTowel | Hard | 20×5 | — | 将叠完的毛巾翻开 / 将叠完的毛巾翻开 | 0 | 100（折叠） |
| T17 | OrganizeStationery | Easy | 20×5 | 缺少黑色的文件盒 | 荧光笔向后 / 笔盒合上之后手动打开 | 60 | 40（摆正+盖） |
| T18 | PackBag | Medium | 25×4 | 缺少其他颜色的文具盒 | 把文具盒向上移动 / 把书包向左移动 | 75 | 25（拉链） |
| T19 | ZipUp | Medium | 50,50 | — | 把包向左边移动 / 拉上拉链之后拉开 | 0 | 100（摆正+拉链） |
| T20 | PaperCupStacking | Easy | 30,30,40 | 缺少不同类型纸杯 | 把左边的纸杯向上移动 / 把右上角的纸杯向右移动 | 100 | 0（需堆叠序） |
| T21 | ArrangePlates | Easy | 30,30,40 | 缺少不同类型的盘子 | 把盘子向前移动 / 把架子向左边移动 | 100 | 0（需右到左顺序） |
| T22 | SpellRobot | Medium | 25×4 | 缺少不同颜色的字母 | 字母上移动 / 字母向左边移动 | 100 | 0（需字母身份） |
| T23 | StorePaddle | Medium | 50,50 | 缺少不同的球拍套装 | 球拍向前移动 / 球拍向左移动 | 50 | 50（拉链） |
| T24 | ConveyorSorting | Medium | 50,50 | 缺少不同的零食 | 可乐快到了然后放回传送带起点 / 薯片快到了然后放回传送带起点 | 100 | 0（动态目标） |
| T25 | StoreCups | Easy | 30,30,40 | 缺少不同颜色的纸杯 | 把纸杯向左移动 / 放了第一个马上放第二个挪一下底座 | 100 | 0 |
| T26 | PlugInEthernet | Medium | 30,30,40 | 不同的网线跟端口 | 把网线移开 / 把插口移开 | 60 | 40（插入） |
| T27 | StackBowls | Easy | 30,30,40 | 除了塑料类型 | 把粉色碗向下移动 / 叠了第二个之后拿下第二个 | 100 | 0（需堆叠序+可回撤） |
| T28 | StoreEarphones | Hard | 25×4 | 缺少不同的收纳盒以及耳机托盘 | 把黄色盒子的耳机向前移动 / 把红盒子的耳机向右移动 | 75 | 25（盖） |
| T29 | PackPhone | Hard | 30,30,40 | — | 手机向上移动 / 外壳盖移开 | 60 | 40（盖） |
| T30 | RemovePinnedNote | Medium | 50,50 | — | 把把黄色钉子移到中间 / 把绿色钉子向下移动 | 100 | 0 |
| T31 | OrganizePencilCase | Medium | 30,30,40 | （无 generalization 字段） | （无） | 30 | 70（拉链×2） |
| T32 | SyringeWaterTransfer | Medium | 50,50 | （无 generalization 字段） | （无） | 0 | 100（吸液+注入） |

**汇总**：核心分 **2270 / 3200 = 70.9%**（平均 70.9/任务）；残差 **930 / 3200 = 29.1%**，集中在 16 个任务的铰链/折叠/倾倒族（其中 Z-I 铰链族 15 个任务 830 分，折叠族 T16 100 分）。

### 2.3 结果 2：得分点结构的三条可执行结论

| 结论 | 数字 | 对方案的含义 |
|---|---|---|
| **首步地板** | 只完成每任务的**第一个**得分点 = 11×50 + 14×30 + 5×25 + 2×20 = **1135 分（35.5/任务）** | "完成第一件事"本身就是可观分数 ⇒ MVP 优先保证"每个任务都能至少完成第一得分点"，而不是平均用力 |
| **纯抓取地板** | 12 个任务存在"仅靠抓/提/挑/夹住"即可计分的得分点（T01 50、T05 50、T07 30、T08 50、T10 60、T11 100、T12 30、T18 50、T22 25、T24 50、T26 60、T28 25）= **580 分（18.1/任务）** | 一个稳定抓取器 + 正确识别"哪个得分点只要抓"就能拿到底分 ⇒ 抓取可靠性是最高杠杆的单点 |
| **核心闭环** | 通用抓放 + 属性/顺序/身份匹配 = **2270 分（70.9/任务）**，16 个任务可满分 | 顺序/颜色/身份匹配是"上下文理解"的**可计价产物**，不是锦上添花 |

### 2.4 结果 3：指令结构分析（上下文理解的可操作化）

实测 14 个任务的 5 条改写，归纳出 7 类语义槽位：

| 槽位类型 | 实例（原文） | 对应得分点 | 需要的上下文能力 |
|---|---|---|---|
| 属性指称 | "red, green, and blue"、"matching color"、"large cup / small cup" | T04/T06/T21/T25/T32 | 颜色/尺寸判别（**不能用 DINOv2**，见 E-U8.7） |
| 序数指称 | "fruit 1/2/3"、"test tube 1/2/3"、"letter b/o/t"、"tool 1..4" | T02/T11/T13/T15/T22 | **步骤进度 + 身份追踪**（第 k 个该拿谁） |
| 顺序约束 | "from right to left in the order of red, green, and blue" | T06/T15/T21 | 槽位序列 + 已完成集合（**可回撤**） |
| 计数/集合 | "all the stationery"、"each fruit"、"all the tools" | T02/T09/T15/T17 | 目标集合规模估计（可从场景数出） |
| 地标 | "the marked spot on the cup rack" | T01 | 地标视觉锚定（非标准类别 → 开放词汇） |
| 工具介导 | "using a syringe"、"with the key"、"by means of the key" | T12/T32 | 工具实例检索 + 双臂分工 |
| 多阶段 | "…then place the bag upright in front of you" | T03/T10 | 子任务序列（"then" ⇒ 顺序不可交换） |

**关键推论**：这 7 类槽位**全部可以由任务卡预先枚举**（因为任务只有 32 个、指令只有 160 条已知串），所以"上下文理解"在本赛事的**可行解不是训练一个更强的语言模型，而是把语言→槽位→场景实例的映射写成可审计的规则 + 检测器**。

---

## 3. W8 RUBRIC-LEDGER 详设（上下文理解主干）

### 3.1 定位：把官方评分细则编译成"可执行程序 + 可撤销证据"

```
离线（一次）                                  在线（每 episode）
┌────────────────────────────┐              ┌──────────────────────────────────────┐
│ tasks_v2/*/info.json (32)   │              │ obs.language ──▶ Router ──▶ TaskCard  │
│   score_steps → Step[]      │──编译──▶    │   StepProgram: [S1..Sn] + 槽位约束    │
│   → StepProgram (94 步模板)  │              │ ObjectRegistry: 实例→属性/位置/状态    │
│ HF tasks.parquet (160 串)   │              │ EvidenceLedger: 每步 achieved/pending  │
│   → InstructionBank         │              │ ContextResidual: 指称/陈旧/扰动 三信号  │
│ meta/info.json (37 feats)   │              │ → 选下一步 → W6 工具调用 → 证据复核     │
│   → FeatureWhitelist(12+4+1)│              │ → 证据失效 ⇒ 回撤并重做（L0.5 重推理）  │
└────────────────────────────┘              └──────────────────────────────────────┘
```

### 3.2 任务卡与路由表（伪代码）

```python
@dataclass(frozen=True)
class Step:
    idx: int
    zh: str
    en: str
    pts: int
    skill: str                 # "G" | "P" | "R" | "ZI" | "F"
    target_slot: dict          # {"attr": "color", "value": "red", "order": "rightmost"}
    evidence_kind: str         # "in_gripper" | "in_container" | "at_slot" | "articulated" | "folded"
    evidence_params: dict

@dataclass(frozen=True)
class TaskCard:
    task_id: str
    en_name: str
    difficulty: str
    steps: tuple[Step, ...]
    core_pts: int
    residual_pts: int

class InstructionBank:
    """160 条官方改写 + 32 条中文简述 → TaskCard；纯查表，无学习成分。"""
    def __init__(self, rubric: dict, tasks_meta: dict):
        self.norm2card = {}
        for tname, meta in tasks_meta.items():
            variants = [v.strip() for v in meta["task"].split("@") if v.strip()]
            card = rubric[tname]["card"]
            for v in variants + [meta.get("zh_desc", "")]:
                self.norm2card[self.normalize(v)] = card

    @staticmethod
    def normalize(s: str) -> str:
        s = s.lower().strip()
        s = re.sub(r"[^a-z0-9\u4e00-\u9fff ]+", " ", s)
        return re.sub(r"\s+", " ", s).strip()

    def route(self, language: str, embedder=None, fallback_card=None):
        key = self.normalize(language)
        if key in self.norm2card:
            return self.norm2card[key], 1.0, "exact"
        cands = self._top_jaccard(key, self.norm2card.keys())
        if cands and cands[0][1] >= 0.75:
            return self.norm2card[cands[0][0]], cands[0][1], "jaccard"
        if embedder is not None:
            hit = embedder.nearest(language)          # CLIP 文本嵌入（离线库）
            if hit is not None and hit.score >= 0.85:
                return hit.card, hit.score, "embed"
        return fallback_card, 0.0, "fallback"        # 通用抓放策略
```

**设计约束（合规）**：路由只切换**行为参数与步骤模板**，**不切换模型权重**——满足"通才模型（单模型完成全部任务）"赛道要求（F76 首页愿景）。

### 3.3 可撤销证据账本（核心创新）

```python
@dataclass
class StepState:
    status: str                # "pending" | "active" | "achieved"
    evidence: dict | None      # {"kind": ..., "refs": [...], "ts": step_idx}
    achieved_at: int | None
    score: int

class EvidenceLedger:
    """每个得分点的完成必须挂'证据'；证据在窗口内被复核；证据失效 ⇒ 进度回撤。"""
    def __init__(self, card: TaskCard, registry: "ObjectRegistry"):
        self.card = card
        self.registry = registry
        self.states = [StepState("pending", None, None, s.pts) for s in card.steps]
        self.active_idx = 0

    def next_step(self) -> Step:
        while self.active_idx < len(self.states) and self.states[self.active_idx].status == "achieved":
            self.active_idx += 1
        return self.card.steps[self.active_idx]

    def attach_evidence(self, idx: int, kind: str, refs: dict):
        self.states[idx].status = "active"
        self.states[idx].evidence = {"kind": kind, "refs": refs, "ts": idx}

    def confirm(self, idx: int):
        self.states[idx].status = "achieved"
        self.states[idx].achieved_at = idx

    def revalidate(self, obs, vigil) -> "RevertReport":
        """窗口内的证据复核：检测'已完成步骤被人为撤销'（F70 的主要干扰形态）。"""
        revoked = []
        for st in self.states:
            if st.status != "achieved" or st.evidence is None:
                continue
            ok = self._evidence_holds(st.evidence, obs, vigil)
            if not ok:
                st.status = "pending"
                st.evidence = None
                st.achieved_at = None
                revoked.append(st.score)
        return RevertReport(revoked=revoked, n_revoked=len(revoked))

    def _evidence_holds(self, ev, obs, vigil) -> bool:
        k = ev["kind"]
        if k == "in_gripper":
            return self.registry.object_in_gripper(ev["refs"]["oid"])
        if k == "in_container":
            return self.registry.object_inside(ev["refs"]["oid"], ev["refs"]["container_oid"])
        if k == "at_slot":
            return vigil.still_at(ev["refs"]["oid"], ev["refs"]["slot"], tol=ev["refs"].get("tol", 0.03))
        if k == "articulated":
            return self.registry.articulation_state(ev["refs"]["oid"]) == ev["refs"]["state"]
        if k == "folded":
            return self.registry.fold_state(ev["refs"]["oid"]) == ev["refs"]["state"]
        return True
```

**为什么"可撤销"是本轮最关键的机制**：官方 27 个任务的人工干扰注记里，**至少 9 条是"撤销已完成动作"**（"将叠完的毛巾翻开""笔盒合上之后手动打开""盖上箱子盖移开""叠了第二个之后拿下第二个""中途把锁拿走""把插头拔起""拧开盖子之后拧动回来""拉上拉链之后拉开""放了第一个马上放第二个挪一下底座"）。单调进度模型在这类干扰下会**永久丢失已得分点**（不可恢复）；可撤销证据账本把它变成**可重做的局部回退**。这是 U2 的 I2（单调进度）与 U6 的"步骤级熔断即终止"思路的直接修正。

### 3.4 上下文残差（Context Residual）三信号

```python
@dataclass
class ContextResidual:
    referent: float        # 指称失配：当前目标槽位找不到匹配实例 / 匹配置信度下降
    staleness: float       # 陈旧：目标锚点相对上一步发生超阈值的位移
    disturbance: float     # 扰动：跨模态不一致（腕图 vs 本体 vs 头图）

    @property
    def score(self): return max(self.referent, self.staleness, self.disturbance)
```

- **referent**：`place_at_slot(color=red)` 要求红色实例；当前场景候选的属性匹配置信度低于阈值 → 残差升高 → 触发重定位（VIGIL 锚点重估 + W7 属性检索）。
- **staleness**：目标锚点相对"计划锚点"的位移 > τ（例如 5 cm）→ 位置场景/人为移动场景 → 残差升高 → 重规划。
- **disturbance**：三个模态互证失败（见 §5.2）→ 人为干扰 → 残差升高 → **优先触发证据复核**（可能只是撤销了某一步，应回撤并重做，而不是整体重规划）。

**调度接口**：残差 > 阈值 ⇒ 该端口的下一请求提前入队（SPEC-EXEC 的 **L0.5**，提前重推理，完整精度，只改时机）；残差高且证据被撤销 ⇒ 跳回对应步骤重做（ledger 内部指针回退），**不是**从头重来。

### 3.5 与 U7 W7 的接线（属性化先验）

U7 的 W7 把"工具参数先验"按 **6 大家族**索引；F70 表明未见物品扰动的主轴是**颜色/材质/款式**，因此记忆条目要加属性分桶：

```python
@dataclass
class MemoryEntry:            # U7 schema 的扩展
    embed_shape: np.ndarray   # DINOv2（实例/几何）
    embed_attr: np.ndarray    # CLIP 或 VLM-Base（颜色/类别属性）
    family: str
    attr: dict                # {"color": "red", "size": "large"}
    tool_stats: dict          # U7 不变：approach_vec / grasp_width / speed_prof / event_gap
```

检索时：形状近邻给"工具参数分布"，属性近邻给"属性一致性检查"。**几何实测永远有否决权**（U7 三原则不变），新增第四原则：**属性先验不得覆盖观测到的颜色**（颜色以观测为准，先验只用于兜底与排序）。

---

## 4. W9 MVP-SLICE 详设（最小可行产品）

### 4.1 交付单元的定义

**MVP-SLICE v0 = 一份权重 + 一张路由表 + 一套技能原语 + 一份证据账本 + 一个永不崩的服务端。** 明确**不含**：世界模型、WMA-0 生成档、跨本体语料、在线 LLM、多帧图像历史。

### 4.2 特性开关矩阵（每个增量可独立验收、独立回滚）

| 开关 | 默认 | 内容 | 验收 |
|---|---|---|---|
| `SKILL_G` | on | 抓/提/挑 原语（含挑出时不夹带杂物的细粒度策略） | G4 地板 580 分 |
| `SKILL_P` | on | 放进容器 / 放到槽位 | G4 核心 2270 分的可达子集 |
| `SKILL_C` | on | 颜色/尺寸/序数/身份匹配（属性嵌入选型后启用） | E-U8.7 + E-U8.8 |
| `SKILL_ZI` | **off** | 拉链/盖/插头/锁 | 单项得分点实验 |
| `SKILL_F` | **off** | 折叠/倾倒 | T16/T14/T32 专项 |
| `LEDGER` | on | 证据账本 + 可回撤 | E-U8.9 |
| `WP_PERCEPT` | off | 窗口感知（检测/嵌入/复核） | E-U7.4（u<1 才开） |
| `OBJ_BRIDGE` | off | W7 检索注入 | E-U7.1/E-U7.6 通过后开 |
| `ATTR_CF` | off | 外观反事实增广训练 | E-U8.8 通过后用于正式权重 |
| `PIVOT_YAW` | off | angle_z 偏航微调（仅目标侧移时） | 单任务 A/B |

### 4.3 异常防火墙（确定性收益，来自 F73）

```python
class PolicyFirewall:
    """任何未捕获异常 ⇒ 返回最近一次合法 chunk，绝不断链（F73: 异常会关闭连接）。"""
    def __init__(self, policy):
        self.policy = policy
        self.last_valid = None
        self.stats = Counter()

    def get_action(self, obs):
        try:
            action = self.policy.get_action(obs)
            action = self.sanitize(action)          # 形状/dtype/NaN/限幅/键完备性
            self.last_valid = action
            self.stats["ok"] += 1
            return action
        except Exception as exc:
            self.stats["fallback"] += 1
            log.exception("policy error, serving fallback chunk")
            return self.fallback_chunk()

    def fallback_chunk(self):
        if self.last_valid is not None:
            return self.last_valid
        return self.hold_chunk()                     # 23 维恒定安全姿态（见 §4.4）

    @staticmethod
    def sanitize(a):
        T = a["action.left_arm"].shape[0]
        for k in ("action.left_arm", "action.right_arm", "action.left_gripper",
                  "action.right_gripper", "action.pivot"):
            v = np.asarray(a[k], dtype=np.float32)
            v = np.nan_to_num(v, nan=0.0, posinf=0.0, neginf=0.0)
            a[k] = np.clip(v, ACTION_RANGE[k][0], ACTION_RANGE[k][1]).astype(np.float32).reshape(T, -1)
        return a
```

**为什么这是 P0**：一次未捕获异常 = 一台机器人的该轮全部 episode 失联（F73）；防火墙把"模型 bug"降级为"动作退化"，代价接近零，且直接服务于 §6 公开的"交互质量"指标。

### 4.4 动作模板（23 维，常量来自 F75）

```python
ACTION_RANGE = {
    "action.left_arm":  (JOINT_LO, JOINT_HI),      # 由 meta/stats.json 标定 + 官方限位核对
    "action.right_arm": (JOINT_LO, JOINT_HI),
    "action.left_gripper":  (0.0, 5.5),             # Dex1: 0=闭, 4.5~5.5=开 (F74/F75)
    "action.right_gripper": (0.0, 5.5),
    "action.pivot":     (-0.8, 0.8),
}
PIVOT_CONST = np.array([0, 0, 0, 0, 0.15, 0, 0.738], dtype=np.float32)   # F75 实测均值
```

`hold_chunk()` = 双臂保持当前观测关节值 + 双夹爪维持开度 + `PIVOT_CONST`；`pivot` 的第 3 维（angle_z）留作"目标被左右移动"时的偏航微调（PIVOT_YAW 开关）。

### 4.5 G0–G5 验收门（每门都有可自动化的判据）

| 门 | 内容 | 判据（可自动化） |
|---|---|---|
| **G0 协议自检** | 跑官方 `example/run_server.py` + `example/run_client.py` | `ExampleEnv.validate_obs_delta_indices/validate_image_resize` 通过；动作 shape=(T_a,dim)、dtype=float32、`meta.token` 每步正确；连续 100 episode 零 "ACTION REJECTED" |
| **G1 多端口隔离** | N 端口并发（按 N=8 压测） | 8 端口 × 100 episode 无串扰（账本/缓存不跨端口）、无端口失联 |
| **G2 韧性** | 注入 10 类故障（NaN / 缺键 / 错 dtype / 超时 / OOM / 端口抖动 / 空图像 / 语言为空 / 极值动作 / 随机异常） | 端口存活率 100%；每次异常均落到 fallback chunk；异常计数与触发点可审计 |
| **G3 交互质量** | 延迟与动作规律性（F73 §6 的公开指标） | per-step 延迟 p99 与抖动在阈值内；动作无跳变离群；异常率 < 1e-3 |
| **G4 得分地板** | 离线回放 + 真机探针 | 步骤分 ≥ 18.1/任务（纯抓取地板）；核心区可达任务 ≥ 16 个；成功任务 ≥ 8 个（E-U8.2 确认口径后修订） |
| **G5 扰动鲁棒** | 位置 / 干扰物 / 颜色 替换三类合成扰动 | 步骤分相对无扰动下降 ≤ 20%；证据回撤后重做成功率 ≥ 80% |

**MVP 的交付节奏**：G0→G1→G2 是"能不能提测"的问题（必须全过）；G3 是"会不会被扣可信度"；G4/G5 是"值不值得提测"。**先过 G0–G2 拿到一个可提测包，再按 G4 逐开关加杠杆**——这是本轮对"最小可行产品"最具体的落地。

---

## 5. 多模态交互：声明预算与跨模态互证

### 5.1 静态声明 = 一次性预算决策

`obs_delta_indices` 与 `image_resize` 在握手时确定（此后不可改，F72）⇒ **配方必须一次选对**。带宽账（图像 JPEG q95 4:4:4，每帧一个 blob，F73）：

| 配方 | 每调用载荷 | 每端口带宽（K=8 → 3.75 call/s） | N=8 合计 | 评价 |
|---|---|---|---|---|
| 4 路 480×640，图像历史 [0] | ≈0.75 MB | ≈2.8 MB/s | ≈22 MB/s | 可用但无冗余 |
| 4 路 240×320，图像历史 [0] | ≈0.20 MB | ≈0.75 MB/s | ≈6 MB/s | **推荐** |
| 4 路 480×640，图像历史 [-2,0]（×3 帧） | ≈2.2 MB | ≈8.3 MB/s | ≈66 MB/s | 剪（图像历史是带宽主项） |
| 2 路头部 480×640 + 2 路腕部 240×320 | ≈0.45 MB | ≈1.7 MB/s | ≈13 MB/s | 备选（若腕部分辨率不重要） |
| 状态历史 16 帧（float） | < 10 KB | < 40 KB/s | < 0.3 MB/s | **免费，留长** |

**推荐声明（v0）**：`images: 4 路 @ 240×320，历史 [0]`；`states: left_arm/right_arm[-15,-10,-5,-2,0]`、`left_ee/right_ee[-1,0]`、`left_gripper/right_gripper[-1,0]`、`lower_body[0]`、`language[0]`。
> 推理侧代价：240×320 会削弱小物体（电池/字母块/推针）的视觉细节——因此 **G4 必须实测**该配方下的颜色/小物体识别率；若不达标，改为"头部 480×640 + 腕部 240×320"（保头部细节，腕部只做在爪互证）。这是"先省带宽还是先保细节"的**唯一真实权衡**，用 E-U8.5 + E-U8.7 决策。

### 5.2 跨模态互证 = 零 GPU 成本的扰动检测器

```python
class CrossModalConsistency:
    """三个已有模态互证；不一致即'上下文被破坏'的证据（F70 的人工干扰多为移动/撤销）。"""
    def check(self, obs, ledger) -> float:
        s = 0.0
        # (1) 在爪一致性：本体夹爪已闭 且 腕部图像仍看到目标 ⇒ 目标在爪中
        grip_closed = obs["observation.state.left_gripper"][-1] < 0.8
        seen_in_wrist = self.wrist_detector.contains(obs, ledger.held_oid)
        s = max(s, 0.0 if grip_closed == seen_in_wrist else 0.6)
        # (2) 放置一致性：头图中目标已离开原锚点 且 不在目标容器内 ⇒ 状态不明
        if ledger.held_oid is not None:
            at_old = vigil.near(ledger.planned_anchor, tol=0.03)
            in_target = ledger.registry.object_inside(ledger.held_oid, ledger.target_container)
            s = max(s, 0.0 if (not at_old or in_target) else 0.5)
        # (3) 容器一致性：目标容器锚点位移超阈值（人或机械扰动）
        s = max(s, 0.0 if vigil.delta(ledger.target_container_anchor) < 0.05 else 0.7)
        return s
```

三条检查全部复用**已有的**头部/腕部图像与本体量，**不需要任何新增模型**；它们把"人为干扰"从"下一帧被动重规划"升级为"**显式事件**"，从而可以精确触发"证据复核 → 回撤 → 重做"。

### 5.3 明确剪掉的多模态想象

- **不引入新模态**（力/触觉/语音）：接口不提供、评测不评分、时延与风险为正；
- **不做在线多模态 LLM 融合**：路由表 + 检测器 + 规则已覆盖指令到动作的映射，在线 LLM 只增加不确定性与延迟；
- **不做对话式澄清**：`observation.language` 是 episode 常量，无交互通道。

---

## 6. 数据与训练增量（U8）

### 6.1 ATTR-CF 外观反事实增广（替代已剪的 WMA-0 生成档）

对齐 F70 的真实扰动分布（颜色/款式/材质替换），在**分割出的目标物体掩码内**做外观变换，保持几何与专家动作不变：

```python
def attr_counterfactual(frames, masks, mode):
    """mode: hue_shift | desat | material_swap | instance_swap(同尺寸近邻)"""
    out = frames.copy()
    for f, m in zip(frames, masks):
        if mode == "hue_shift":
            f[..., 0] = hue_rotate(f[..., 0], delta=np.random.choice([-60, 60, 120]))
        elif mode == "desat":
            f[...] = rgb_to_gray_mix(f, alpha=np.random.uniform(0.3, 0.8))
        elif mode == "material_swap":
            f[m] = apply_material(f[m], rng.choice(MATERIALS))
        elif mode == "instance_swap":
            f[m] = paste_texture(f[m], rng.choice(TEXTURES))
    return out
```

**成本对照**：WMA-0 生成档需要视频扩散 rollout（官方真机节奏 1.07 s/调用，域差未验 B22）；ATTR-CF 是**纯像素级、离线、零 GPU 推理成本**，且扰动方向由官方注记指定。⇒ **剪 WMA-0，留 ATTR-CF**。

### 6.2 步骤级弱监督标签（给证据账本提供先验）

```python
def build_step_labels(episode, card: TaskCard):
    """用夹爪事件 + 物体位姿轨迹 + rubric 语义把 episode 切成得分点段。"""
    segs = []
    grasp_events = detect_gripper_events(episode)          # 开→闭 / 闭→开
    for i, step in enumerate(card.steps):
        seg = slice_between_events(grasp_events, step.skill)
        segs.append((i, step.pts, seg.start, seg.end))
    return segs
```

用途：①训练 `step-progress` 分类头（冻结主干特征，仅训小头）→ 证据账本的先验；②回放层按步骤统计部分分 → 与排行榜第二步同口径的离线指标。

### 6.3 技能均衡采样

按 §2.2 的能力分解统计每个任务在 G/P/C/ZI/F 各族的得分权重，训练时按族做温度采样，避免 32 个任务中 16 个简单抓放任务淹没 16 个难任务（Easy 12 / Medium 12 / Hard 8 的分布本身就偏易）。

---

## 7. 推导与预算汇总

### 7.1 得分点可达性分解（核心账）

```
总分 3200 = 94 个得分点
├─ 抓取类（G）独占/可先拿     : 580  (18.1%)   ← 12 个任务的首步或前两步
├─ 通用抓放 + 语义匹配(G+P)  : 2270 (70.9%)   ← 16 个任务可满分
└─ 铰链/插入/拧转/折叠/倾倒  : 930  (29.1%)   ← 16 个任务的残差
        ├─ Z-I 铰链族(15任务): 830
        └─ F 折叠族(T16)    : 100
```

**MVP 决策规则**：先确保 G+P 闭环（占 70.9%），再按"单技能投入产出比"排残差：先 `open_close`（盖/拉链/瓶盖：T09/T17/T18/T19/T23/T28/T29/T31 ≈ 330 分，且多为 25–50 分的大块），再 `insert_plug`（T05/T10/T26 = 130 分，且 T26/T10 的前两步 60 分可先吃），最后 `fold/pour`（T14/T16/T32 = 300 分但技能最重）。

### 7.2 模态声明预算（见 §5.1 表）

推荐配方 4 路 @240×320 + 状态长历史：每调用 ≈0.2 MB、每端口 ≈0.75 MB/s、N=8 ≈6 MB/s；解码 4×(240×320) ≈ 4–8 ms/次，可移入窗口（U5 W5 的预编码）。

### 7.3 上下文账本的运行时成本（每端口、每 episode）

| 项 | 量 |
|---|---|
| 任务卡 | 1 份（共享只读，~2 KB） |
| 物体登记表 | 目标集 ≤ 8 实例 × (位置 3 + 属性 4 + 状态 1) ≈ 0.5 KB |
| 证据账本 | ≤5 步 × ~0.2 KB = 1 KB |
| 事件日志 | 滚动保留 200 条 × 64 B = 13 KB |
| 合计 | < 20 KB/端口，内存开销可忽略；**难点在隔离与生命周期**（reset 清空、端口不共享） |

### 7.4 训练增量

| 阶段 | 数据 | 相对 Stage-B 增量 | 目的 |
|---|---|---|---|
| Stage-A'（可选） | DiverseManip 1.49M 帧 | +8.2% 帧 | 表征/affordance 先验（U7 保留） |
| Stage-C（新增） | ATTR-CF 增广（对 32 任务目标物体做颜色/材质/实例替换，比例 10–20%） | +10–20% 帧（仅 RGB 侧） | 对齐 F70 的未见物品扰动 |
| 步骤头（新增） | 同上数据 + 步骤段标签 | 0 额外帧（复用） | step-progress 分类头（冻结主干） |

---

## 8. 实验设计 v8（新增 E-U8.x；E-U1.x–E-U7.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U8.1** | **官方资产冻结**：32 份 `info.json` + 160 条指令串 + 32 条中文简述 → `rubric.json` / `instruction_bank.json`（含内容哈希与检索日期），纳入版本库 | 32/32 任务覆盖、160 条指令齐全；JSON 可被 `ExampleEnv` 风格的校验脚本读通 |
| **E-U8.2** | **官方 success 判定口径确认**（飞书参赛手册 / 邮件 `challenge_support@unitree.com`） | 明确"成功=满分?"；据此确定步骤分与成功率的优化权重，更新 G4 阈值 |
| **E-U8.3** | **步骤级弱监督标签 + step-progress 头**：18.28M 帧切段，训小头 | 留出任务上的步骤定位准确率 ≥85%；否则证据账本退化为"纯规则复核"模式 |
| **E-U8.4** | **端到端协议自检**：官方 `run_server.py`+`run_client.py` + 10 类故障注入 | G0/G1/G2 全过：零 ACTION REJECTED、端口存活 100%、每次异常均落 fallback |
| **E-U8.5** | **模态声明预算实测**：分辨率 × 历史深度 × 端口数的字节/解码/端到端 p99 矩阵 | 产出声明配方表；p99 ≤ 247 ms（N=8，劣化 ×3 仍满足） |
| **E-U8.6** | **路由器鲁棒性**：160 条互留一 + 20 条人工扰动改写（换词序/同义词/敬语/繁简） | 精确+词袋召回 ≥95%；兜底率 ≤5%（兜底时仍走通用抓放，不得崩） |
| **E-U8.7** | **属性嵌入选型**：DINOv2 vs CLIP vs VLM-Base 在颜色/尺寸/类别探针集上的判别力（探针集由 22 个 unseen 注记构造） | 颜色判别 F1：DINOv2 预期显著低于 CLIP/VLM-Base（验证"双轨"必要性）；W7 属性轨选型确定 |
| **E-U8.8** | **ATTR-CF 消融**：{不增广 / 色相 / 去饱和 / 材质 / 实例交换} × leave-one-task-out | 未见物品场景步骤分提升 ≥5% 且不损伤原分布；否则只保留色相档 |
| **E-U8.9** | **证据回撤检测**：合成"人类撤销"（移开已放物、重新打开盖、翻开折叠物、拉链拉开）注入回放层 | 检测延迟 ≤ 3 个 chunk；误报率 ≤5%；"回撤后重做"使步骤分净增 ≥ +5 分/任务 |
| **E-U8.10** | **G4/G5 首验**：离线回放 + 真机探针 | 达成 §4.5 的 G4/G5 阈值才算 MVP-SLICE v0 可提测 |
| **E-U8.11** | **跨模态互证单独消融**（去掉 disturbance 信号） | 人为干扰场景步骤分下降 > 10% 即证明互证有效，否则裁掉该模块省算力 |
| E-U7.5 | （WMA-0 生成档）**本轮改为已剪**，其算力转投 E-U8.8 | — |

**止损点**：E-U8.6 召回 <80% ⇒ 放弃精确路由，改为"VLM-Base 零样本分类 32 类 + 通用抓放"；E-U8.7 颜色判别三者都差 ⇒ 颜色相关得分点（T04/T06/T21/T25）单列灰区，不投额外算力；E-U8.9 误报 >15% ⇒ 证据复核降频（每 3 窗口一次），仅在干扰高发任务开启。

---

## 9. 风险登记簿 v8（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R39** | 评测下发的指令串不在 160 条已知集合内（B25）→ 路由失效 | 步骤程序退化为通用抓放，上限从 70.9% 掉到 18.1% | 中 | 归一化 + 词袋 + 嵌入三级兜底；**兜底时也要跑证据账本的通用版**（用场景实体数估计步骤数）；M1 探针回收真实指令串并回灌 |
| **R40** | 官方 success 判定若要求满分，则"纯抓取地板"对成功率零贡献（B24） | 优化权重偏移，可能过度投入残差 | 中 | E-U8.2 尽快确认；在此之前按"步骤分为第一优化目标、成功率为第二"配置训练/采样 |
| **R41** | 证据账本与官方判定不一致（B28）→ 优化错目标 | 账本进度与真实得分脱节 | 中 | 探针回收官方判定做校准；账本只作为"执行顺序管理器"，不作为唯一决策依据 |
| **R42** | 训练脚本默认吃全部 feature（含 `state_d435` 等特权模态）→ 推理缺键崩溃 | 直接 0 分 | **高**（工程上极易犯） | 推理期 FeatureWhitelist + 改名映射 + G0 单测断言"只依赖 17 个评测键" |
| **R43** | 服务端异常导致端口失联（F73） | 单机器人该轮全灭 | 中 | 异常防火墙（§4.3）+ 端口存活探针 + 失联自动重连（`RemotePolicy._RECONNECT_GAP` 已有范式） |
| **R44** | 240×320 声明削弱小物体（电池/字母块/推针）细节 → 核心区分数下降 | 步骤分低于理论地板 | 中 | E-U8.5/E-U8.7 实测后决定配方；必要时"头部 480×640 + 腕部 240×320" |
| **R45** | 人工干扰变体只公开一部分（B26），ATTR-CF 覆盖盲区 | 未见物品场景收益打折 | 中 | 以 E-U8.8 留出任务做保守估计；探针回收实际扰动类型 |
| **R46** | 路由 + 账本被视为"多模型/任务专家"，触碰通才赛道合规性 | 取消资格 | 低 | 单一权重 + 行为参数切换；文档化说明；提交材料显式声明"单模型单权重" |
| R37 | VLA-Base/WMA-0 为 CC BY-NC-SA 4.0 | 对外分发受限 | 低 | 赛事内使用无碍；不对外发布衍生权重 |
| R25-R33 | 继承 U6 | 同前 | — | 同前 |
| R1-R24 | 继承 U2-U5 | 同前 | — | 同前 |

---

## 10. U9 轮待办

1. **E-U8.1** 冻结官方资产快照（rubric.json / instruction_bank.json + 哈希 + 检索日期），入库；
2. **E-U8.4** 端到端协议自检与 10 类故障注入（G0/G1/G2），产出第一份可提测包；
3. **E-U8.2** 官方 success 判定口径（飞书手册 / 邮件）；
4. **E-U8.5 + E-U8.7** 模态声明配方 + 属性嵌入选型（决定 W7 双轨与分辨率先验）；
5. **E-U8.6** 路由器鲁棒性（160 互留一 + 20 扰动）；
6. **E-U8.3** 步骤级弱监督标签 + step-progress 头；**E-U8.9** 证据回撤检测；
7. **E-U8.8** ATTR-CF 消融（替代已剪的 WMA-0 生成档）；
8. **U6/U7 结转**：TWIN-LOOP 骨架（指标改为得分点级）、E-U6.1/E-U6.9 压测与 WCET、TOOL-API v1、E-U6.8 增益跨任务复验、E-U6.3 双侧像素域、E-U7.1/E-U7.2/E-U7.3/E-U7.4/E-U7.6/E-U7.7、W7 记忆库 v0、Stage-A 训练、M1 探针增项（记录真实指令串/官方判定/扰动类型）；
9. **G4/G5 首验**（E-U8.10），形成 MVP-SLICE v0 的验收报告。

---

## 11. U8 一句话押注

**本轮最值得押注的是 W8 RUBRIC-LEDGER 的「得分点即程序 + 证据可回撤」：官方把 32 个任务拆成 94 个带分值得分点并公开了每任务的泛化注记（160 条指令改写让"上下文理解"第一次有了免费的查表式形式化定义），而纯抓取即值 580 分、通用抓放加语义匹配即值 2270 分（70.9%）给出了"最小可行产品"的精确验收线，人为干扰以"撤销已完成动作"为主则要求进度可回撤而非单调，评测协议的一次性静态模态声明与"异常即断链"又把"多模态交互"降维成带宽预算与异常防火墙——这三件事合起来，第一次让上下文理解从学习问题变成工程问题、让 MVP 有可测的得分地板、并在空榜之下形成可辩护的差异化叙事（评分点程序 + 可撤销证据 + 最小可信切片），而所需资产全部公开、免费、今天即可落地。**

**当前方案最大风险**：W8 的收益上界压在 B25/R39（评测指令串是否落在 160 条已知集合内）与 B24/R40（官方 success 是否要求满分）两个未知数上——若指令集合不匹配，路由退化为通用抓放，步骤分上限从 70.9% 掉到 18.1%；缓解已内建（归一化+词袋+嵌入三级兜底 + M1 探针回收真实指令串回灌 + 通用版证据账本），且 W9 MVP-SLICE 的异常防火墙、模态声明预算与 G0–G2 验收门不依赖任何上述未知数，可独立成立。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U8 轮想法区：UniBot 参赛创新点 · 灵感循环第 8 轮

**灵感词**：上下文理解、多模态交互、最小可行产品
**谱系定位**：U1 立感知地基（SC2M）→ U2 立执行内核（I2/I9/I10）→ U3 元层审计与策略件（I12-I15、探针飞轮）→ U4 立感知几何层（VIGIL）→ U5 立基础设施杠杆（W1 FLEET-SERVE / W2 底盘纪律 / W3 几何奖励）→ U6 立纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）→ U7 立横轴先验层（W7 OBJECT-BRIDGE / T2 两阶段课程 / W5 v2 SPEC-EXEC）。本轮三个词合围的，是 U1-U7 **从未正面触碰的一层：episode 内部的语义状态（上下文）**，以及交付它的方式（最小可行切片）与承载它的物理通道（多模态声明）。状态文件谱系已到 U7，故按**第 8 轮深化**处理（延续而非推倒）。

---

## 0. 本轮先做的方向纠偏（避免把预算烧错地方）

**「上下文理解」的误读**：最容易滑向"换更强的 LLM/VLM 去读指令"。纠偏：本赛事的上下文不是语言学意义上的长文理解，而是 **"当前这个 episode 里，场景到底是什么状态、任务做到哪一步、下一步该对谁做什么"** 的**指称解析 + 进度跟踪 + 陈旧性检测**三件套。更关键的是：本轮从官方资产里挖出**评测的评分细则本身是公开的**（`tasks_v2/<slug>/info.json` 的 `score_steps` + 每任务 5 条指令改写）——于是"上下文理解"从"学习问题"**降级为"查表 + 证据核对"问题**：指令 → 任务卡（rubric card）→ 有序得分点 → 每个得分点的可撤销证据 → 下一步动作。这是本轮最重要的结构变化：**把评测的评分点当成可执行程序（rubric-as-program）**。

**「多模态交互」的误读**：最容易滑向"再加一个模态（力/触觉/语音）"或"跟人类对话澄清"。纠偏（两条硬约束来自官方 README）：
1. **协议没有对话通道**——`observation.language` 是 *episode 级常量字符串*，整个 episode 不变（offset 必须恰为 `[0]`），因此"向人类提问"在接口上不存在（剪）。
2. **多模态是"一次静态声明"，不是"运行时可调"**——`obs_delta_indices` / `image_resize` 在握手时声明，**只声明的键才会被传输**，图像还按"每帧一个 JPEG"计费。于是"多模态交互"在本赛事的真实含义是：**模态预算工程（带宽/延迟/历史深度）+ 跨模态不一致作为扰动检测信号**，而不是"多模态融合网络"。

**「最小可行产品」的误读**：最容易滑向"把 U1-U7 的十三根杠杆全做出来再提测"。纠偏：本赛事的排分是 **平均成功率 + 步骤分**，而官方步骤分是**逐得分点累加**（满分 100/任务，共 94 个得分点）。这意味着**部分完成即部分得分**——于是 MVP 不是"能跑通"，而是"**能稳定吃到第一批得分点**"。本轮把 32 个任务的 94 个得分点全部拆解后，量化出三个可验收的地板：只做"抓"就有 580 分（18.1/任务）、做到"通用抓放+顺序/颜色/身份匹配"就有 2270 分（70.9/任务）、剩下 930 分集中在**带铰链/闭合/插入/倾倒/折叠**的 16 个任务。**MVP 的定义随之从"最小系统"变成"最小得分地板"**：先吃掉 70.9 分的核心区，再按残差族排序攻坚。

**纠偏结论**：本轮的「上下文理解」= **得分点驱动的任务卡 + 可撤销证据账本（W8 RUBRIC-LEDGER）**；「多模态交互」= **静态模态声明预算 + 跨模态不一致检测（W9 的模态面）**；「最小可行产品」= **以得分地板倒推的最小可信切片（W9 MVP-SLICE，G0–G5 验收门）**。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 检索日期 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F68** | **官方逐任务评分细则公开**：`unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07` 给出 `task_id`、`difficulty`、`scoring_points`（逐条含分值）、`score_steps`（结构化）、`generalization`（每任务的未见物品/人为干扰注记）、5 个示例 episode 与视频。站点脚本注释明确："Per-step scores come from the task data (authoritative, sourced from the official task spreadsheet)"；旧记录缺 `score` 时才回退均分（3 步 → 30/30/40）。32 个任务全部抓到并已冻结 | unibot.unitree.com/challenges.html（内联脚本含 `TASKS` 与 `tasks_v2/` 路径）+ 32 个 `tasks_v2/*/info.json` |
| **F69** | **得分点结构**：2 步任务 11 个（50/50）、3 步 14 个（30/30/40）、4 步 5 个（25×4）、5 步 2 个（20×5）；合计 **94 个得分点 / 3200 分**；难度 Easy 12 / Medium 12 / Hard 8；**首步即得分点**：仅完成第一个得分点即得 1135 分（平均 **35.5**/任务） | 同 F68 的 32 份 info.json |
| **F70** | **每任务泛化注记（官方口径）**：`unseen_object_3` 22 个任务有注记，内容几乎全是"换颜色/换款式/换材质/换品类"（如"缺少红色杯子和塑料架子""没有其他积木 只有塑料积木""除了塑料类型""不同的网线跟端口"）；`human_1_note`/`human_4_note` 27 个任务有注记，内容多为**移动物体**（前/后/左/右/上/下）或**撤销已完成动作**（"将叠完的毛巾翻开""笔盒合上之后手动打开""盖上箱子盖移开""叠了第二个之后拿下第二个""中途把锁拿走""把插头拔起""放回传送带起点"）；T31/T32 无 generalization 字段；**human_2/human_3 与 unseen_object_1/2 未公开** | 同 F68 |
| **F71** | **指令集实测**：HF `meta/tasks.parquet` 的 `task` 字段 = **5 条同义改写用 `@` 拼接**（如 HangCup 的 5 条）；32×5 = **160 条英文指令串**；官网另有 32 条中文简述。指令含指称属性（颜色/大小/类别）、计数（all/each/水果1）、顺序（right to left、red-green-blue）、地标（marked spot）、工具（syringe/key）、多阶段（"then"） | huggingface.co/datasets/unitreerobotics/G1_Dex1_*/resolve/main/meta/tasks.parquet（实测 14 个任务）+ F68 |
| **F72** | **评测接口全量规格**（本轮逐行读官方 README 与示例代码）：观测键 = 4 路 480×640 RGB（`cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`）+ `left_arm[7]/right_arm[7]` + 左右 `ee_pose_gripper_base[6]` + 左右 `gripper[1]` + `lower_body[15]` + `language`；`obs_delta_indices` **同时决定"传哪些键"与"时间堆叠深度"**，offset 必须 ≤0 且严格递增，历史不足时**用第一帧补齐**；`observation.language` 必须恰为 `[0]`；动作 = `left_arm[7]+right_arm[7]+left_gripper[1]+right_gripper[1]+pivot[7]` = **23 维**，shape 必须恰为 `(action_chunk_size, dim)`、dtype 必须 `float32`、**缺键/多键都报错**、`meta.token` 每步校验 | github.com/unitreerobotics/unibot_submission README.md §2/§3 + example/example_env.py（OBSERVATION_SPEC / JOINT_ACTION_SPEC / validate_*）+ policy/web_policy.py |
| **F73** | **传输与容错规格**：websocket + msgpack；图像按 **JPEG q=95 4:4:4**（每帧一个 blob），非图像数组走原始 buffer（无损）；**服务端任何异常 → 把 traceback 作为文本帧回传并关闭连接**（该端口随后失联）；N 台机器人对应 **N 个连续端口 8765…8765+N−1**，共享后端时必须做**状态隔离与并发**；§6 明确"每步响应延迟及其波动、返回动作的统计规律性"会被记录并**可能与成绩并列展示** | policy/web_policy.py（_DEFAULT_JPEG_QUALITY=95、_is_image、PolicyService._on_connection 异常分支）+ README §5/§6 |
| **F74** | **数据侧特权模态与接口错配的具体形状**：挑战数据集 `meta/info.json` 暴露 37 个 feature，其中 **`state_d435`（D435 相机位姿）、`state_torso`、`waist_state_joint`、双腿、`recomputed_ee_valid`、EE-pose-in-torso、`action_torso/action_d435/base_command/gripper_controls` 等均为评测不提供的"特权模态"**；评测只给 12 个状态键 + 4 图 + 语言。相机键在数据集是 `head_stereo_left/right`、`wrist_left/right`，评测是 `cam_left_high/right_high`、`cam_left_wrist/right_wrist`（**必须改名映射**） | huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/info.json（实测 37 feature）+ 数据卡 README（"Head stereo cameras (rectified)"、"Dex1 Gripper (range 5.5 – 0.0, open → close)"） |
| **F75** | **数据统计常量**（HangCup `meta/stats.json` 实测）：`action.left_gripper ∈ [0.01, 4.5]`（mean 4.462, std 0.229）；`action.pivot` mean = `[0,0,0,0,0.15,0,0.738]`、std = `[0,0,0.0072,0,0.0003,0,0.0064]`、angle_z ∈ [−0.8,0.8]、height ∈ [0.654,0.74]；`action.lower_body` 15 维均值 `[-0.39,-0.01,-0.022,0.65,-0.263,0.011, -0.402,-0.069,0.003,0.637,-0.255,0.067, -0.006,-0.009,0.162]`；EE-pose(base) x∈[0.164,0.412], y∈[−0.055,0.375], z∈[0.052,0.303] | huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/stats.json |
| **F76** | **榜单/运行记录仍为空**：leaderboard 与 runs 页均为"即将发布 Coming Soon"，首页亦同；首页愿景明确"单模型多任务"（通才模型赛道）与"跨任务、跨物品、抗干扰" | unibot.unitree.com/{leaderboard,runs,index,challenges}.html（2026-12-12） |
| **F77** | 数据集与模型面无变化：32 个 `G1_Dex1_*` 数据集 item 的 `lastModified` 均为 **2026-10-14**（U7 记录的"9 月 11 日"是集合创建/首版时间，10-14 有一次批量更新）；模型动物园仍 8 个（VLA-Base 2026-03-06、ER-1/ER-Flow 2026-09-11、WMA-0-Base/Dual 2026-09-13、WLA-1.0-Base 2026-09-28）；提交仓库 tree sha 仍 `edd0a1c`（无新增文件） | huggingface.co/api/collections/...、huggingface.co/api/models?author=unitreerobotics、api.github.com/repos/unitreerobotics/unibot_submission/git/trees/main |
| **F78** | 官方数据卡补充事实：**头部相机是已校正的立体对**（"Head stereo cameras (rectified)"）→ 视差测深在原理上可行（基线未知，B-new）；Dex1 夹爪行程 5.5→0.0（开→闭），观测态 `left_gripper` 均值 4.46、右夹爪 min 到 −0.19（轻微过冲） | G1_Dex1_HangCup README.md + stats.json |

F36-F67 继承（本轮复验：官网四页无内容变化、数据集/模型面无新增、提交仓库无更新）。**本轮最重要的三个事实**：**F68/F69/F70**（官方评分细则 + 每任务泛化注记公开 → 任务可被拆成"得分点程序"，且扰动分布已知）、**F72/F73**（接口是一次性静态声明 + 23 维动作 + 异常即断链 → 存在确定性的"协议正确性红利"）、**F74/F75**（数据侧特权模态与底盘常量 → 训练与执行都有可抄的先验）。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

### 2.1 「上下文理解」：把评分点当成程序

本轮最有价值的发现不是"指令里有名词短语"，而是**官方把每个任务拆成了 2–5 个带分值的得分点**。于是"这个任务是什么"被完全形式化了：

```
指令(常量 str) ──查表──▶ 任务卡 TaskCard {
    task_id, 难度, 得分点序列 [(step_text, pts, 完成判据模板)],
    目标实体槽位（颜色/大小/类别/数量/顺序/地标/工具）,
    技能族（G/P/R/Z-I/F）, 核心分, 残差分
}
```

一旦拿到任务卡，"上下文理解"就被拆成三个可工程化的问题：
1. **指称解析**：本步骤要操作的实体是谁？颜色/大小/类别/序号（水果1/2/3、字母 b/o/t）都要落到场景里的具体实例上。颜色是官方未见物品扰动的**主轴**（F70），所以属性匹配不能靠形状嵌入。
2. **进度跟踪**：多物体任务（T02/T04/T06/T13/T15/T21/T25/T27/T22…）要求"下一个该拿哪个"，这需要知道**已经完成到第几个得分点**——而这个状态**只存在于场景里**（已放好的物体看得见）与**指令里**（顺序约束），必须显式维护。
3. **陈旧性检测**：人类干扰会把"已完成的步骤"**撤销**（F70 里大量"翻开/打开/移开/拿走"）。所以进度**不是单调量**——这是 U1-U7 所有"done 标志"式假设的致命破绽。

**架构后果**：上下文必须活在**我们的服务端**（F72：`obs_delta_indices` 静态、评测只传固定窗口、`reset()` 每 episode 清空 ⇒ 跨 episode 不能记、episode 内必须自己记；F73：N 端口并发 ⇒ 每端口一份、绝不共享）。这恰好与 U5 的 W1 FLEET-SERVE 的"每端口状态隔离"约束重合——**同一份隔离机制，两种用途**。

### 2.2 「多模态交互」：声明是一次性的，所以它是工程题

把 F72/F73 当成约束而不是功能，模态设计立刻变成一个可算的预算问题：

- 图像按 **每帧一个 JPEG q95 4:4:4** 计费；声明历史深度 = 帧数倍计费；
- 调用节奏 = 30/K Hz（K=8 → 3.75 次/秒/端口），单次窗口 ≈ 267 ms；
- 4 路 480×640 单帧 ≈ 0.6–0.8 MB/次（待 E-U8.5 实测），若各路再叠 3 帧历史 → ×3；
- 状态历史几乎免费（float 数组）。

于是有两条硬结论：
1. **状态留长、图像留短**：手臂/夹爪/EE 位姿可以声明 16 帧历史（几百字节），图像只留 `[0]`（必要时腕部留 `[-1,0]`）。这是 U6 的 W5 之外、协议层给的一块"免费时间"——**图像历史才是带宽的真正消费者**。
2. **多模态的第一用途不是融合，而是互证**：腕部图像（物体是否在爪中）+ 头部图像（物体是否还在原位）+ 本体（夹爪开度、EE 位姿）三者**不一致**，就是"上下文被破坏"的直接证据——这正是 F70 里人为干扰（移动、翻转、移开、拿走）的可观测形式。用三个已有的模态做一致性检查，几乎不花 GPU，却把"扰动检测"从"猜"变成"看"。

### 2.3 「最小可行产品」：从"最小系统"到"最小得分地板"

把 94 个得分点按**需要什么能力**归类后（MVP 技能的可行闭包）：

| 能力族 | 定义 | 可解锁分数 | 覆盖任务 |
|---|---|---|---|
| **G（抓/提/挑）** | 把目标物体稳定夹起并离开支撑面 | **580**（18.1/任务） | 12 个任务可直接得分（T01/T05/T07/T08/T10/T11/T12/T18/T22/T24/T26/T28） |
| **G+P（通用抓放 + 顺序/颜色/身份匹配）** | 抓到 + 放进容器/放到指定槽位 + 按指令属性与次序选目标 | **2270**（**70.9/任务**） | 16 个任务可满分，其余为部分分 |
| **Z-I（带铰链/闭合/插入/拧转）** | 拉链、盖、瓶盖、插头、锁、钥匙、箱扣 | +830 | 15 个任务的残差 |
| **F（柔性折叠/倾倒/吸取）** | 叠毛巾、倒药、吸液 | +100（T16） | 残差最后一块 |

结论非常锋利：**这个赛事的"分"绝大部分是通用抓放 + 语义匹配**，铰链类只占 26%，折叠只占 3%。U1-U7 一直在打磨"几何精度/先验/推理延迟/工具闭环"这些**通用能力的底座**，方向没错，但**没有一份"我到底能吃到哪些分"的账**，于是无法排优先级。U8 把这份账补上，并用它反过来定义 MVP：

> **MVP = 一条能把 G+P 核心区跑通的最小可信切片 + 一份按得分点验收的账 + 一层异常防火墙。**

具体到交付单元（这是"最小可行产品"在本赛事的正确形态）：
- **不是**"先做通用大模型再调"；**而是**"一个模型 + 一张路由表 + 一套技能原语 + 一份证据账本 + 一个永不崩的服务端"。
- **不是**"做 32 个任务专家"（违反通才赛道）；**而是**"同一套权重 + 按任务卡切换行为参数"。
- **不是**"先做全部 13 根杠杆"；**而是**"每个杠杆是一个可独立开关、可独立验收的增量（feature flag）"。

### 2.4 交汇命题：**"评分点程序 × 证据账本 × 最小切片" = RUBRIC-LEDGER + MVP-SLICE**

三个词合成一条链，且每一环都落在**已知**的官方事实上：

- **最小可行产品**给出**交付纪律**：先交一个能过 G0–G5 的切片（G0 协议自检、G1 多端口隔离、G2 异常防火墙、G3 交互质量、G4 得分地板、G5 扰动鲁棒），每个增量单独计分；
- **上下文理解**给出**方法论**：官方得分点 → 任务卡 → 步骤程序 → 每个步骤的**可撤销证据** → 上下文残差 → 触发重定位/重做；
- **多模态交互**给出**通道**：静态声明预算（省带宽保延迟）+ 跨模态互证（抓握一致性、场景陈旧性、人为扰动）。

三者缺一：没有 MVP 纪律，账算得再准也交不出去；没有上下文，泛化扰动一来就失忆；没有多模态互证，扰动只能靠"下一帧重规划"被动兜。**这条链的核心资产全是公开且免费的**：32 份 info.json + 160 条指令串 + 一份提交仓库的示例代码。

---

## 3. 本轮关键结构性发现（带数字）

1. **评分是可分解的、且可被"程序化"**：94 个得分点、3200 分；每步分值固定为 50/30/25/20 档，最后一步通常最重（30/30/40、25×4、20×5）。首步可得 1135 分（35.5/任务）。**优化目标应从"任务成功率"改成"得分点覆盖"**。
2. **核心区极厚**：G+P 可覆盖 2270 分（70.9%），纯抓取即可覆盖 580 分（18.1%）；残差 930 分（29.1%）集中在 16 个任务的铰链/折叠/倾倒类。**优先级由此被数据钉死**：先做抓放与语义匹配，再做铰链，最后是折叠。
3. **人为干扰的本质是"撤销"**：F70 的注记里大量是"翻开/打开/移开/拿走/放回起点"——**进度必须可回撤**。这一条同时否定了 U2 的单调进度估计 I2 与 U6 的"步骤级熔断即终止"思路：证据失效时要**重做**，不是**放弃**。
4. **未见物品扰动的主轴是颜色/材质，不是新形状**：22 个任务的 `unseen_object_3` 注记几乎都是"换颜色/款式/材质/品类"。这直接修正 U7 的 W7：**形状检索用 DINOv2，属性（颜色）匹配不能用 DINOv2**（其表征对颜色不敏感），必须用 CLIP 类或官方 VLM-Base 做颜色判别（E-U8.7）。
5. **协议红利是可确定性兑现的**：23 维动作、shape/dtype/token 严校验、异常即断链、`obs_delta_indices` 静态决定传输内容。⇒ **"一次未捕获异常 = 一台机器人本轮全灭"**。异常防火墙（fallback chunk）是零模型成本的确定收益。
6. **底盘/腰部几乎不需要策略**：F75 显示 `action.pivot` 除 angle_z 外全部是常量（0.15、0.738），`action.lower_body` 是固定站姿。⇒ **整条动作预算可以全部投入双臂**；angle_z 是唯一可用的偏航通道（正好服务于"目标被左右移动"的干扰场景）。
7. **特权模态是训练陷阱**：数据里有 `state_d435` / `state_torso` / `waist_state_joint` / `recomputed_ee_valid`，评测一个都不给（F74）。用 `dataset.features` 直接开模型的训练脚本，推理时必然缺键 → 崩 ⇒ **必须做推理期模态白名单 + 改名映射**（`head_stereo_left→cam_left_high` 等）。
8. **头部是已校正立体对**（F78）⇒ 视差测深原理可行；基线未知是唯一缺口 → 这给 VIGIL 一条比"官方标定"更自洽的备选几何来源（记 B-new，优先级 P2）。

---

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **新增 W8 RUBRIC-LEDGER** | ①任务卡路由表（160 条指令串 + 32 条中文简述 → TaskCard）；②得分点程序（有序步骤 + 每步的完成判据模板 + 技能族）；③**可撤销证据账本**（每步 achieved/pending + 证据引用 + 失效即回撤）；④上下文残差（指称失配/陈旧/扰动三类信号） |
| **新增 W9 MVP-SLICE** | 交付纪律层：特性开关矩阵 + G0–G5 验收门 + **异常防火墙**（任何异常 → 最近有效 chunk，永不断链）+ 静态模态声明预算（状态留长/图像留短） |
| **W6 TOOL-API** | 增加三类原语与判据：`place_at_slot(role=color/size/order/slot)`、`open/close(articulation)`、`revert_check`；夹爪尺度写死为 **close=0.0 / open≈4.5–5.5**（F74/F75）并加单测；`action.pivot` 默认常量 `[0,0,0,0,0.15,0,0.738]`，仅 angle_z 可按需微调 |
| **W5 v2 SPEC-EXEC** | 窗口预算的用途从"开放词汇检索/期望验证"升级为"**证据复核 + 跨模态互证 + 扰动检测**"（都便宜、都能被回撤语义驱动）；L0.5 的触发源扩为"上下文残差 > 阈值" |
| **W7 OBJECT-BRIDGE** | 记忆库从"家族级工具参数"扩为"**家族 + 属性条件**"（颜色/大小分桶）；编码器改为**双轨**：形状/实例 → DINOv2；颜色/类别属性 → CLIP 或官方 VLM-Base（E-U8.7 选型） |
| **W4 TWIN-LOOP** | 回放层指标升级为**得分点级部分分**（与排行榜第二步同口径）；**生成档剪掉**，新增 **ATTR-CF 外观反事实增广**（色相/材质/颜色互换，对齐 F70 的真实扰动分布） |
| **W1 FLEET-SERVE** | 每端口隔离的 episode 状态扩展为"**上下文账本槽**"（同机制、同隔离要求）；新增"**每端口回退 chunk 缓存**"供异常防火墙使用 |
| **U1 L5 数据杠杆** | 新增**步骤级弱监督标签**：用夹爪事件 + 物体位姿轨迹 + rubric 语义把 18.28M 帧切成得分点段，训练 step-progress 分类头（冻结主干特征），为证据账本提供先验 |
| **U2 I2 进度估计** | 从单调进度改为**可回撤进度**（证据驱动），并把"证据类型"作为特征（位置证据/在爪证据/容器内证据/顺序证据） |
| **U3 策略件 / M1 探针** | 探针记录新增：每次提测记录**实际评测指令串**（收敛 B25）、每步得分点的官方判定结果（收敛 B28）、人类扰动的实际类型与时刻 |

---

## 5. 瓶颈假设更新（H-2 v8）

| 编号 | 更新 |
|---|---|
| **B24（新）** | 官方"成功率"的判定口径未知（是否要求 100 分、还是允许部分分即算成功）→ 优化目标在"成功率"与"步骤分"之间的权重未定；需查参赛手册/邮件确认（E-U8.2）。若成功=满分，则**纯抓取策略成功率为 0 但步骤分 18.1**，二者的相对权重直接决定是否值得先吃残差 |
| **B25（新）** | 评测实际下发的 `observation.language` 是否就是数据集那 160 条之一（可能另写或含中文）→ 路由命中率风险（R39）；缓解：归一化精确 + Jaccard + 嵌入兜底 + 通用兜底策略 |
| **B26（新）** | 扰动变体语义只公开了一部分（unseen_object_3、human_1、human_4），unseen 1/2、human 2/3 未知 → ATTR-CF 增广的覆盖度存在盲区 |
| **B27（新）** | 上下文只能存服务端：跨 episode 被 `reset()` 清空、评测窗口固定、端口间必须隔离 → 不能依赖"记住上次"；同时**每端口一份账本**的内存/一致性成本需计入 FLEET-SERVE |
| **B28（新）** | 得分点的官方判定是自动的（可能视觉或人工），我方"证据账本"只是代理 → 代理与官方判定不一致时，会优化错目标（缓解：探针回收官方判定做校准） |
| **B29（新）** | 评测机与数据集采集环境可能不同（相机/桌面/标定/光照）→ 像素域与几何域差异仍是未验项（继承 E-U6.3） |
| **B30（新）** | 头部立体对基线未知 → 视差测深能否给出米级精度未验（记为 VIGIL 的 P2 备选几何源） |
| **B17（修正）** | 特权模态清单已具体化（F74）：`state_d435/state_torso/waist_state_joint/*_leg/recomputed_ee_valid/ee_pose_in_torso/action_torso/action_d435/base_command/gripper_controls` 均评测不提供；数据侧相机键需改名映射 |
| **B20（部分收敛）** | "未见物品"口径基本确定为**颜色/款式/材质替换**（F70，22 个任务）→ 检索先验的收益上界从"未知"改为"取决于属性级匹配能力"，可由 E-U8.7/E-U8.8 实测 |
| B16/B18/B19/B14/B13 | 维持 U6/U7（pivot 语义已部分确认为 F75；评测机硬件未知；回放秩相关未验；色度不对称；深度歧义） |
| B1-B12 | 维持 U1-U5 |

---

## 6. 剪枝与留枝（U8 版）

- **新增留枝**：W8 RUBRIC-LEDGER（路由表+步骤程序 P0；可撤销证据账本 P1）；W9 MVP-SLICE（P0，含异常防火墙与模态声明预算）；ATTR-CF 外观反事实增广（P1）；步骤级弱监督标签（P1）；W7 双轨编码器（P1）；SPEC-EXEC 窗口改为承载证据复核/互证（P1）。
- **显式剪枝**（本轮新增 3 条，均有本轮事实支撑）：
  1. **W4 v2 的 WMA-0 生成档** → 剪。理由：域差未验（B22）+ 官方节奏 1.07 s（F65）+ 现在有了**更便宜且更对齐**扰动分布的替代品（ATTR-CF，F70 已知扰动是颜色/材质替换）。视频扩散合成在本轮证据下是纯浪费。
  2. **在线 LLM/VLM 解析指令** → 剪（保留离线版本）。理由：路由表覆盖 160 条已知串（F71）+ 32 条中文（F68），在线大模型引入延迟、确定性与网络依赖，而榜单交互质量指标公开可查（F73）。离线 LLM 只用于生成鲁棒性测试扰动（E-U8.6）。
  3. **向人类提问 / 对话式澄清** → 剪。理由：协议无此接口，`observation.language` 是 episode 常量（F72）。
  4. **图像多帧历史（默认）** → 剪（状态历史保留）。理由：JPEG 按帧计费（F73），图像历史是带宽主项；需要时只给腕部 `[-1,0]`。
  5. **32 个任务专家模型** → 剪。理由：通才模型赛道（首页愿景"单模型多任务"，F76）；路由只切行为参数、不切权重。
- **维持剪枝**：跨本体动作级迁移、自训世界模型、端到端开放词汇 6D 位姿替换 VIGIL、通用物理仿真器、VLA 上本体、50 维动作头、指令精确解析（自然语言理解）、换 RL 算法、模型量化/蒸馏优先路线。

---

## 7. U9 轮待办（合并 U7/U8 结转项）

1. **U6/U7 结转**：TWIN-LOOP 骨架（指标改为得分点级）、E-U6.1/E-U6.9 压测与 WCET、TOOL-API v1、E-U6.8 增益跨任务复验、E-U6.3 双侧像素域、E-U7.1–E-U7.7、W7 记忆库 v0、Stage-A 训练、E-U7.4 SPEC-EXEC 压测、E-U7.5（WMA-0 生成档——**本轮已剪，改为 ATTR-CF 可行性实验**）。
2. **E-U8.1 冻结官方资产快照**：32 份 `info.json` + 160 条指令串 + 32 条中文简述 → `rubric.json` / `instruction_bank.json`（含哈希与检索日期），纳入版本库，保证后续迭代对齐同一份评分口径。
3. **E-U8.4 端到端协议自检**：用官方 `run_server.py` + `run_client.py` 跑通真实模型；断言 metadata 合法（`ExampleEnv.validate_*`）、23 维动作 shape/dtype/token、连续 100 episode 零断链；注入 10 类故障验证异常防火墙。
4. **E-U8.3 步骤级弱监督标签**：18.28M 帧 → 得分点段标注 → step-progress 分类头（冻结主干），作为证据账本先验。
5. **E-U8.6 路由器鲁棒性**：160 条互留一 + 20 条人工扰动改写（换词序/换同义词/加敬语）→ 命中率与兜底率。
6. **E-U8.7 属性嵌入选型**：DINOv2 vs CLIP vs VLM-Base 在颜色/尺寸/类别属性探针集上的判别力。
7. **E-U8.5 模态声明预算实测**：JPEG 字节/解码耗时/端到端 p99 延迟矩阵（分辨率 × 历史深度 × 端口数），产出"声明配方"。
8. **E-U8.8 ATTR-CF 增广消融**、**E-U8.9 证据回撤检测**（合成人类撤销注入）。
9. **E-U8.2 官方成功判定口径**：读飞书参赛手册或邮件 `challenge_support@unitree.com` 确认（影响优化权重）。
10. **G0–G5 首次验收**：MVP-SLICE v0 走完五道门，形成第一份可提测包。

---

## 8. U8 一句话押注

**本轮最值得押注的是 W8 RUBRIC-LEDGER 的「得分点即程序 + 证据可回撤」：官方把 32 个任务拆成 94 个带分值的得分点并逐任务公开了泛化注记（未公开的榜单下，"上下文理解"第一次有了免费的、可查表的形式化定义——160 条指令串 → 任务卡 → 有序步骤程序），而纯抓取即值 580 分、通用抓放加语义匹配即值 2270 分（70.9%）给出了"最小可行产品"的精确验收线，人为干扰以"撤销已完成动作"为主则要求进度**可回撤**而非单调，评测协议的一次性静态模态声明与"异常即断链"又把"多模态交互"降维成带宽预算与异常防火墙——这三件事合起来，第一次让"上下文理解"从学习问题变成工程问题，第一次让 MVP 有可测的得分地板，也第一次在榜单为空的情况下形成可辩护的差异化叙事（评分点程序 + 可撤销证据 + 最小可信切片），而这一切所需资产全部是公开的、免费的、今天就能落地的。**
<!-- IDEA:END -->
