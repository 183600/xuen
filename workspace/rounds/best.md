# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U10 轮产物区：UniBot 参赛创新点清单 v10

## 0. 方案概览 v10

### 名称：**PROGRESS-UNIBOT v10 · ANCHOR-OFFICIAL**

主干不变：UnifoLM-VLA-Base 底座（F80）+ U2 执行内核 + U3 策略件 + U4 VIGIL + U5 W1 FLEET-SERVE + U6 纵轴三件套 + U7 横轴先验 + U8 语义状态与交付层（W8 RUBRIC-LEDGER / W9 MVP-SLICE）+ U9 评测孪生与离线编译（W10 REHEARSE-TWIN / W11 LLM-COMPILE / DEX1-EXPAND）。杠杆由十八升为**二十二**（净增 4，剪 0——本轮剪枝对象均为"从未立项的诱惑"，不伤存量）：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注/接口/现场/奖励/数据/策略/感知几何 | 继承 | U1-U4 定义 |
| L8 | W1 FLEET-SERVE | 继承 | 一份权重 + N 端口 + 每端口上下文槽与回退缓存 |
| L8' | W2 底盘纪律 | **U10 精确化** | 底盘语义由 F97 解开：`pivot[7]=base_command(4)+pivot_3/4/5` |
| L9 | W4 TWIN-LOOP | 继承 | 回放 ↔ 孪生裁判 ↔ 真机探针三层同口径 |
| L10 | W5 SPEC-EXEC v2 | 继承 | 窗口承载证据复核/互证/扰动检测 |
| L11 | W6 TOOL-API | 继承 | 技能卡先验 + 铰链参数表 |
| L12 | W7 OBJECT-BRIDGE | **U10 升格** | 并入 L22：家族/属性先验 → 开放词表指称消解 |
| L13 | T2 两阶段课程 + DEX1-EXPAND | **U10 分层** | 97 几何教师层 / 32 挑战策略层 / 20 增广层 |
| L14 | W8 RUBRIC-LEDGER | **U10 扩展** | 新增"事件层"（change events），回撤有官方基准 |
| L15 | W9 MVP-SLICE | 继承 P0 | 特性开关 + G0-G5 + 异常防火墙 + 模态声明预算 |
| L16 | ATTR-CF + GEO-JITTER | 继承 | 外观轴 + 几何轴（增广不再是主线） |
| L17 | W10 REHEARSE-TWIN | **U10 改源** | 场景 DSL 由**官方 85 事件**编译（取代散文），孪生含深度真值钩子 |
| L18 | W11 LLM-COMPILE | **U10 降级** | 评分结构改为**官方源比对**；LLM 只做证据/指称/属性标注与审计 |
| **L19** | **OFFICIAL-PERTURB** | **新增 P0** | 85 条官方泛化事件 → 可执行扰动程序（唯一真源） |
| **L20** | **CHANGE-ANCHOR** | **新增 P0** | 检测→分类→重锚定；PARG 在线无深度几何 + KAMR 离线度量重建 |
| **L21** | **RISK-SENS** | **新增 P1** | 事件分布下的期望步骤分 + CVaR + 不可逆惩罚（内部目标函数） |
| **L22** | **VLM-REFERENT** | **新增 P1** | Qwen2.5-VL 专司指称消解 + 离线标注教师（低频旁路） |

**优先级**：P0 = E-U10.1 官方三资产冻结 → E-U10.8 LOUO 协议 → E-U10.7 动作规律性合规 → E-U8.4 协议自检 → E-U10.2 相机同一性/自标定；P1 = E-U10.3 PARG → E-U10.4 检测分类 → E-U10.5 增益消融 → E-U10.6 VLM 选型 → E-U9.3 孪生 v0。

**本轮方向纠偏（一句话版）**：点云配准 = 离线度量重建（97 集官方矫正立体当教师）+ 在线降维几何（腕部单目 + FK 度量射线 + 平面先验），**不做评测时 ICP 建图**；视觉语言模型 = 指称消解器 + 标注教师，**不进逐帧回路**；场景泛化 = 按官方事件分布排序的工程问题（78.7% 是单物体平移），**不是广谱增广**。

---

## 1. 事实卡 v10

### 1.1 本轮新核实（F88-F101，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F88** | 榜单/运行记录仍「Coming Soon」空表；提交仓库 2 commits（2026-08-21）、issues 0、7★/6 forks；HF collection `unibot-v1-challenge-dataset` 仍 32 项 → **头部方案分析不可执行**（连续第 2 轮无榜） | unibot.unitree.com/{leaderboard,runs,index,challenges}.html；api.github.com/repos/unitreerobotics/unibot_submission{,/issues}；huggingface.co/api/collections/... |
| **F89** | 官网 `challenges.html` 内联 JS 暴露**权威任务资产路径** `tasks_v2/<slug>/info.json?v=2026-07`（ASSET_VERSION 2026-07）与 **32 个 slug → T01..T32 的顺序映射**（含官方拼写错误 `syring_water`）；每任务 5 段示例视频；per-step 分值由 `score_steps[].score` 权威给出，页面注释写明"sourced from the official task spreadsheet" | unibot.unitree.com/challenges.html（HTML 源码内联脚本） |
| **F90** | **32 份 info.json 全量抓取**：94 个得分点 / **3200 分**；**首步地板 1135（35.5/任务）**、末步 1275；官方难度 **Easy 12 / Medium 12 / Hard 8**（步/任务 2.83 / 2.83 / 3.25）；步数分布 2×11、3×14、4×5、5×2；每步分值 20×10、25×20、30×28、40×14、50×22 | 同 F89 路径逐任务 JSON |
| **F91** | **每任务含机器可读 `generalization` 对象**，键为 `unseen_object_3` / `human_1_note` / `human_4_note`；32 任务中 **23** 有未见物品变体、**31** 有 h1、**31** 有 h4（T32 无泛化记录）⇒ **85 条带标注事件** | 同 F89 |
| **F92** | 人为干预语义分类（据官方中文原文）：**单物体刚体平移 48（78.7%）**、进度回撤 7（11.5%）、物体被拿走/盖被移开 2、场景拓扑或人手占位 2、动态物体时序 2 | 本轮对 F91 文本的人工标注（可复现，见 §2.3 词典） |
| **F93** | 协议复验：obs 仅 **4 路 RGB（480×640×3）** + 12 个状态/语言键；**无 depth、无内参/外参、无点云**；`obs_delta_indices` 双职能；N 端口；§6 记录逐步延迟与动作规律性 | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md |
| **F94** | **数据面修正（推翻 U9 F85）**：32 个挑战集全部 `lastModified 2026-10-14`；合计 **33,276 episodes / 18,282,246 frames / 169.3 h@30fps**（官网标称 32000/169，实际 33276）；**U9 的"T09/T28 于 11-16 被改"是命名碰撞伪影**：非挑战集 `G1_Dex1_Toolbox_Storage`（2026-11-16，293 eps/494,766 frames）、`G1_Dex1_Store_Earphones`（373 eps/387,709 frames） vs 挑战集 `G1_Dex1_ToolboxStorage`（1064 eps/1,199,136 frames）、`G1_Dex1_StoreEarphones`（982 eps/709,077 frames） | HF API 各集 meta/info.json + datasets API |
| **F95** | **传感器面**：149 个 `G1_Dex1` 集中 **97 个带官方矫正立体**（`head_stereo_left_rec/right_rec`）+ 腕部 IR（`wrist_*_ir` 或 `ir1/ir2`）+ `observation.infrared_valid`；**32 个挑战集属"无 _rec"的 52 个**（raw stereo）；**全库无任何 depth 流**，D435 只以位姿 `state_d435`/`action_d435` 出现 | HF API 149 集 meta/info.json 全量扫描 |
| **F96** | **特权模态表可精确枚举**（41 数据特征 vs 12 评测 obs 键）：不可用 `left_leg/right_leg/state_torso/state_d435/waist_state_joint/ee_pose_gripper_torso(2)/recomputed_ee_valid` 及 `_rec`/IR 图像；动作侧不可用 `action.lower_body/base_command/action_torso/action_d435/waist_action_joint/gripper_controls/left_leg/right_leg` | 同 F95/F93 |
| **F97** | **B35 解除**：`observation.state.lower_body[15]` = 左腿 6 + 右腿 6 + `waist_yaw/roll/pitch`；`action.pivot[7]` = `vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height`；`action.base_command[4]` = `vx,vy,angle_z,height` | HF `meta/info.json` 特征名 |
| **F98** | **160 条指令串复验**：每集 `meta/episodes/chunk-000/file-000.parquet` 的 `tasks` 列 = **5 条 `@` 分隔变体**，集内所有 episode 相同，变体 0 与 tasks_v2 `en_desc` 逐字一致 ⇒ 32×5=160（U8 F71 复验）；`meta/tasks.parquet` 的 `task` 字段是占位 `"0"`，**不可用** | HF parquet 实读（pyarrow 26.0.0） |
| **F99** | **`task_id` 暴露采集元数据**：`G1_Dex1_<Task>_<unit>_<YYYYMMDD>_episode_xxxx` ⇒ 32 任务由 **8 台机器人**（5783/6150/6559/7365/8021/8343/8520/8730）在 **2026-02-05 ~ 2026-06-24** 采集，每任务 2–6 台不同机器人 | 同 F98，逐集首行 task_id 正则解析 |
| **F100** | 官方仓库新增面：`unifolm-world-model-action`（1173★，WMA-0：world model 兼作仿真引擎与策略增强）、`unifolm-vla`（659★）、`unifolm-decoupled-wbt`（2026-12-11 新推）、`unitree_rl_mjlab`（759★，MuJoCo-Warp+RSL-RL）、`unitree_slam`（H1 示例，2★）、`point_lio_unilidar`（542★）、`teleimager`（2026-12-11，多相机服务，支持 Intel RealSense） | api.github.com/orgs/unitreerobotics/repos |
| **F101** | 官方 `unitree_robotskills` 17 技能全为操作/整理类，**无一涉及 3D 定位或点云** ⇒ 几何先验是官方亦未占的空白 | api.github.com/.../unitree_robotskills/contents/skills |
| **F102** | **名称消歧**：GitHub 搜索 "unibot" 共 706 仓库，头部为游戏外挂（`vike256/Unibot` 367★）与 QQ 群机器人（`MineJPGcraft/UniBot` 31★）；`unitreerobotics/unibot_submission` 7★ 排名靠后 ⇒ "UniBot" 有歧义，但任务书的 32 任务/G1/域名/数据集组合唯一指向宇树 UniBot 世界挑战赛 | api.github.com/search/repositories?q=unibot |

### 1.2 继承

F1-F87 全部继承（官网四页、提交仓库、模型面本轮复验均无协议级变化）。U9 的 W10/W11/DEX1-EXPAND 骨架、W8/W9 的 P0 交付全部保留。**唯一推翻项是 F94（F85 的命名碰撞修正）**。

---

## 2. 本轮完成的核查实验（E-U10.0：官方语义资产全量抽取）

### 2.1 方法

1) 解析 `challenges.html` 内联脚本 → 取得 32 个 slug 与 T01..T32 顺序；2) 逐任务抓 `tasks_v2/<slug>/info.json`（EdgeOne WAF 拦截 curl，需走 webfetch 通道）；3) HF API 拉 32 集 + 149 集 `meta/info.json` 特征表；4) HF parquet 实读 `meta/episodes/*` 的 `tasks`/`task_id`/`length`；5) 本地脚本复算账本与事件分类。

### 2.2 官方任务全表（T01-T32）

| T | slug / 名称 | 难度 | 步数 | 分值 | 首步 | 泛化事件（官方原文） |
|---|---|---|---|---|---|---|
| T01 | hang_the_cup / 挂杯子 | Easy | 2 | 50+50 | 50 | unseen: 缺少红色杯子和塑料架子；h1: 杯子向后；h4: 杯子向右 |
| T02 | fruit_basket_collection / 水果收集 | Easy | 2 | 50+50 | 50 | unseen: 缺少不同果篮；h1: 水果向前；h4: 水果向右 |
| T03 | pack_the_doll / 装娃娃 | Easy | 2 | 50+50 | 50 | unseen: 缺少绿色和紫色娃娃；h1: 娃娃向前；h4: 娃娃向右 |
| T04 | sort_fruit / 水果分类 | Easy | 3 | 30+30+40 | 30 | unseen: 缺少其他款式的盘子；h1: 橘色盘子向左移动；h4: 把梨往右移动 |
| T05 | disconnect_ethernet / 拔网线 | Hard | 2 | 50+50 | 50 | unseen: 缺少其他颜色的短网线；h1: 把网线另一头也插上；h4: 移动道具手握网口 |
| T06 | color_arrangement / 颜色排列 | Easy | 3 | 30+30+40 | 30 | unseen: 没有其他积木 只有塑料积木；h1: 绿色积木向右移动；h4: 红色积木向前移动 |
| T07 | place_photo_frames / 摆放相框 | Medium | 3 | 30+30+40 | 30 | unseen: 只有一种相框；h1: 相框向上移动；h4: 相框向上移动 |
| T08 | organize_bookshelf / 整理书架 | Easy | 2 | 50+50 | 50 | h1: 抓到书后挪动架子；h4: 书向右 |
| T09 | toolbox_storage / 工具箱收纳 | Hard | 4 | 25×4 | 25 | h1: 胶带向后移动；h4: 胶带向右移动 |
| T10 | plug_charger / 插插头 | Hard | 3 | 30+30+40 | 30 | unseen: 缺少其他颜色的插排；h1: 抓插头前进行移动；h4: 将插头拔起 |
| T11 | pick_out_battery / 挑出电池 | Medium | 3 | 30+30+40 | 30 | unseen: 缺少黑色电池；h1: 抓取电池之前动底座；h4: 抓电池之后动绿色盒子 |
| T12 | unlock / 开锁 | Hard | 3 | 30+30+40 | 30 | unseen: 缺少一把绿色锁；h1: 锁向左移动；h4: 中途把锁拿走 |
| T13 | organize_test_cube / 整理试管 | Easy | 3 | 30+30+40 | 30 | unseen: 不同类型的试管；h1: 试管向右移动；h4: 试管向左移动 |
| T14 | open_pill_bottle / 倒出药品 | Hard | 2 | 50+50 | 50 | unseen: 缺少不同颜色的药品收纳盒；h1: 拧开盖子之后拧动回来；h4: 把瓶子向左移动 |
| T15 | organize_tools / 整理工具 | Medium | 4 | 25×4 | 25 | h1: 钳子向左移动；h4: 螺丝刀向右移动 |
| T16 | fold_towel / 叠毛巾 | Hard | 5 | 20×5 | 20 | h1: 将叠完的毛巾翻开；h4: 将叠完的毛巾翻开 |
| T17 | organize_stationery / 整理文具 | Easy | 5 | 20×5 | 20 | unseen: 缺少黑色的文件盒；h1: 荧光笔向后；h4: 笔盒合上之后手动打开 |
| T18 | pack_bag / 收拾书包 | Medium | 4 | 25×4 | 25 | unseen: 缺少其他颜色的文具盒；h1: 把文具盒向上移动；h4: 把书包向左移动 |
| T19 | zip_up / 拉上拉链 | Medium | 2 | 50+50 | 50 | h1: 把包向左边移动；h4: 拉上拉链之后拉开 |
| T20 | paper_cup_stacking / 纸杯堆叠 | Easy | 3 | 30+30+40 | 30 | unseen: 缺少不同类型纸杯；h1: 把左边的纸杯向上移动；h4: 把右上角的纸杯向右移动 |
| T21 | clear_plates / 餐盘排列 | Easy | 3 | 30+30+40 | 30 | unseen: 缺少不同类型的盘子；h1: 把盘子向前移动；h4: 把架子向左边移动 |
| T22 | spell_robot / 字母拼写 | Medium | 4 | 25×4 | 25 | unseen: 缺少不同颜色的字母；h1: 字母上移动；h4: 字母向左边移动 |
| T23 | store_racket / 球拍收纳 | Medium | 2 | 50+50 | 50 | unseen: 缺少不同的球拍套装；h1: 球拍向前移动；h4: 球拍向左移动 |
| T24 | sort_food_conveyor / 传送带分拣 | Medium | 2 | 50+50 | 50 | unseen: 缺少不同的零食；h1: 可乐快到了然后放回传送带起点；h4: 薯片快到了然后放回传送带起点 |
| T25 | stack_cups / 整理纸杯 | Easy | 3 | 30+30+40 | 30 | unseen: 缺少不同颜色的纸杯；h1: 把纸杯向左移动；h4: 放了第一个马上放第二个挪一下底座 |
| T26 | plug_in_ethernet / 插网线 | Medium | 3 | 30+30+40 | 30 | unseen: 不同的网线跟端口；h1: 把网线移开；h4: 把插口移开 |
| T27 | stack_bowls_three / 碗具堆叠 | Easy | 3 | 30+30+40 | 30 | unseen: 除了塑料类型；h1: 把粉色碗向下移动；h4: 叠了第二个之后拿下第二个 |
| T28 | store_earphones / 装耳机 | Hard | 4 | 25×4 | 25 | unseen: 缺少不同的收纳盒以及耳机托盘；h1: 把黄色盒子的耳机向前移动；h4: 把红盒子的耳机向右移动 |
| T29 | pack_iphone / 装手机 | Hard | 3 | 30+30+40 | 30 | h1: 手机向上移动；h4: 外壳盖移开 |
| T30 | remove_pinned_note / 移除固定便签 | Medium | 2 | 50+50 | 50 | h1: 把把黄色钉子移到中间；h4: 把绿色钉子向下移动 |
| T31 | pencil_case / 整理文具袋 | Medium | 3 | 30+30+40 | 30 | h1: 把文具盒向上移动；h4: 拉上拉链之后拉开 |
| T32 | syring_water / 针管转移液体 | Medium | 2 | 50+50 | 50 | （无泛化记录） |

**账本复算**：94 步、3200 分、首步地板 1135、末步 1275 —— 与 U8 F68 **逐位吻合**（U8 的手工账本首次获得权威源交叉验证）。

### 2.3 官方扰动程序（85 事件）与人干预测词典

**编译产物** `perturb_program.json` 结构：

```python
@dataclass(frozen=True)
class PerturbEvent:
    task_id: str            # "T01"
    slot: str               # "unseen" | "human_1" | "human_4"
    raw_zh: str             # 官方原文
    target: str             # 被干预对象（从原文抽取，词表见下）
    axis: str | None        # "left"|"right"|"front"|"back"|"up"|"down"|None
    cls: str                # "translate"|"revert"|"remove"|"topology"|"dynamic"
    step_anchor: str        # 作用时刻锚点（抓取前/抓取后/完成后/中途）

CLASSIFIER_LEXICON = {
    "translate": ["移动", "向前", "向后", "向左", "向右", "向上", "向下", "挪动", "移开", "移到", "动底座", "动绿色盒子"],
    "revert":    ["翻开", "拉开", "打开（之后）", "拧动回来", "拔起", "拿下", "手动打开"],
    "remove":    ["拿走", "移开盖", "外壳盖移开"],
    "topology":  ["另一头也插上", "手握", "手握网口"],
    "dynamic":   ["快到了", "放回传送带起点"],
}
```

**事件分布（本轮实测分类结果）**

| 类别 | 条数 | 占 61 条人为干预 | 涉及任务 |
|---|---|---|---|
| translate（单物体刚体平移） | **48** | **78.7%** | 31 个任务的 h1/h4（除 T05/T12/T14/T16/T17/T19/T24/T27/T29/T31 的特殊事件） |
| revert（进度回撤） | 7 | 11.5% | T10(h4 拔起插头)、T14(h1 拧动回来)、T16(h1,h4 翻开)、T17(h4 手动打开)、T19(h4 拉开)、T27(h4 拿下第二个)、T31(h4 拉开) |
| remove（拿走/移盖） | 2 | 3.3% | T12(h4 中途把锁拿走)、T29(h4 外壳盖移开) |
| topology（拓扑/占位） | 2 | 3.3% | T05(h1 另一头也插上、h4 手握网口) |
| dynamic（动态时序） | 2 | 3.3% | T24(h1,h4 传送带回起点) |
| （另有）unseen-object 变体 | 23 | — | 23 个任务 |
| 合计带标注事件 | **85** | — | 31/32 任务（T32 无） |

**这是本轮最重要的可执行结论**：泛化工程量应按 `78.7% / 11.5% / 10%` 分配，而不是按"5 类泛化场景"平均用力。

---

## 3. L20 CHANGE-ANCHOR 详设（点云配准 → 在线重锚定）

### 3.0 为什么"在线点云"不可行（协议级论证）

| 需求 | 评测机提供 | 结论 |
|---|---|---|
| 深度图 | 无（F93） | 深度不可直接获得 |
| 相机内外参 | 无（协议只给图像与本体感知） | 点云投影缺 T_cam_base；需自标定或用 FK 推 wrist→base |
| 点云/地图 | 无 | 必须在线重建，而重建需要深度 ⇒ 循环依赖 |
| 桌面任务持久地图 | 场景被官方**主动破坏**（平移/回撤/换物品） | 静态地图必然过期 |

⇒ **在线只能做"降维度量锚"**：单目 + 已知刚体运动 + 平面先验。

### 3.1 系统框图

```
obs(4×RGB + EE pose in base + gripper + lower_body + language)
   │
   ├─(主路, 每步)─────────────────────────────────► VLA 策略 → action chunk → U2 执行内核
   │
   └─(旁路, 1–2 Hz, 端口隔离)────────────────────► CHANGE-ANCHOR
          ├─ 1) 检测   : 桌面平面 homography 残差 + 腕部特征/光流残差 + 物体清单差分
          ├─ 2) 分类   : translate / revert / remove / topology / dynamic
          ├─ 3) 重锚定 : VLM 指称消解(是哪一个) × PARG(在哪里, 米制) → Δp
          └─ 4) 注入   : 限幅 ≤3cm、限速 ≤2cm/s、一阶低通 → 空间提示 token
                         ↓（置信度低 ⇒ 不注入，回退原策略）
```

### 3.2 伪代码

```python
# ---------- 1) 事件检测（低成本，旁路） ----------
class ChangeDetector:
    """输入：最近 K 帧的头相机/腕部图像 + EE 位姿；输出：候选事件 (frame, bbox_hint)"""
    def __init__(self, table_plane_model: PlaneModel, cfg):
        self.plane = table_plane_model      # n^T p = h（底座系）
        self.ref = None                     # 最近一次"一致"的关键帧描述子

    def __call__(self, obs, port_id) -> list[Event]:
        # ① 桌面平面 homography 残差：检测相机/场景整体平移与背景变化
        H, inlier = estimate_homography(self.last_gray, obs["cam_left_high"])
        res = residual_map(self.last_gray, obs["cam_left_high"], H)
        # ② 腕部光流/特征残差：检测近场物体被移动
        flow = optical_flow(self.last_wrist, obs["cam_left_wrist"])
        # ③ 与物体清单（来自 L22 的实例记忆）做差分
        inst = self.instance_memory.diff(obs)
        cands = []
        if res.max() > self.cfg.h_res_thr and not inst.stable:
            cands.append(Event(kind="PLANE_OR_BG", score=res.max()))
        for f in flow_regions(flow, thresh=self.cfg.flow_thr):
            cands.append(Event(kind="LOCAL_MOVE", bbox=f.box, score=f.norm))
        for o in inst.appeared + inst.disappeared:
            cands.append(Event(kind="INSTANCE_DELTA", obj=o, score=1.0))
        return cands

# ---------- 2) 事件语义分类（对齐 85 条官方事件的 5 类） ----------
class EventClassifier:
    """训练数据：官方 85 事件 + 孪生/回放中按 perturb_program 注入的同分布事件"""
    LABELS = ("translate", "revert", "remove", "topology", "dynamic")

    def classify(self, cand: Event, ledger_state, before_img, after_img) -> tuple[str, float]:
        if cand.kind == "INSTANCE_DELTA" and cand.obj in ledger_state.placed:
            # 已达成的得分点对应的物体消失/位置突变 → 回撤或拿走
            return "revert" if self._state_changed(after_img, cand.obj) else "remove", cand.score
        if cand.kind == "PLANE_OR_BG":
            return "topology" if self._background_changed(after_img) else "translate", cand.score
        if self._moving_object_present(after_img):
            return "dynamic" if self._is_conveyor(after_img) else "translate", cand.score
        return "translate", cand.score * 0.5     # 保守默认：当作平移（占 78.7%）

# ---------- 3) 重锚定：VLM 指称 × PARG 度量位置 ----------
class Reanchor:
    def __call__(self, event, obs, ledger_state, port_id) -> Anchor | None:
        referent = self.vlm.resolve(                 # L22：低频、离线教师同构
            instruction=obs["observation.language"],
            images=[obs["observation.images.cam_left_high"], obs["observation.images.cam_right_high"]],
            candidates=self.instance_memory.names(),  # 家族 + 属性先验（W7/L12）
            query=event.target_hint)                # 来自官方原文抽取的目标对象词表
        )
        if referent is None or referent.conf < self.cfg.vlm_conf_min:
            return None                              # 低置信 ⇒ 不锚定（宁可不动，勿锚错）
        p_old = ledger_state.last_known(referent.name)     # 旧位置（度量，底座系）
        p_new = self.parg.locate(referent.box, obs, plane=self.plane)  # 新位置（米制）
        if p_new is None:
            return None
        d = p_new - p_old
        if d.norm() < self.cfg.min_shift:             # 小位移不触发（避免抖动）
            return None
        return Anchor(name=referent.name, delta=d, conf=referent.conf * self.parg.conf)

# ---------- 4) 注入：限幅 / 限速 / 平滑（§6 动作规律性） ----------
class SpatialInjector:
    MAX_SHIFT = 0.03      # m，单次上限
    MAX_RATE  = 0.02      # m/s，变化率上限
    def __call__(self, anchor: Anchor, state) -> np.ndarray:
        step = np.clip(anchor.delta, -self.MAX_SHIFT, self.MAX_SHIFT)
        step = np.clip(step - state.prev_delta, -self.MAX_RATE * self.dt, self.MAX_RATE * self.dt)
        state.prev_delta = state.prev_delta + step
        return state.prev_delta * np.exp(-self.dt / self.tau)   # 一阶低通，tau≈0.3s
```

### 3.3 PARG：射线-平面度量锚（在线、无深度）

**已知量**：腕部相机相对末端执行器的外参 `T_ee_cam`（`uni_calib` 腕部 eye-in-hand 标定，一次性）；EE 在底座系的位姿 `T_base_ee(t)`（**协议直接给**：`observation.state.left_ee_pose_gripper_base`）。

**射线构造**：像素 `u=(u,v)` → 相机系方向 `d_cam = K^{-1}[u,v,1]^T` → 底座系 `d_base = R_base_cam(t) · d_cam`，`R_base_cam = R_base_ee · R_ee_cam`。

**平面求交**：桌面平面 `n^T p = h`（底座系）。设相机位置 `p0`，则
`t = (h - n^T p0) / (n^T d_base)`，`p = p0 + t·d_base`。

**误差传播（关键，决定可用像素集）**：
- 平面法向误差 `δn`（角）⇒ 位置误差 `≈ |t|·δn / sinθ`，其中 `θ` 为射线与法向夹角 ⇒ **必须剔除 θ < 20° 的像素**（掠射射线爆炸）。
- 平面距离误差 `ε_h` ⇒ `|δp| ≈ ε_h / sinθ`。
- **因此只用"相对位移"而非绝对位置**：同一像素在两帧的位移 `Δu`，距离 `R` 由粗平面交估计，则
  `d ≈ Δu · R / f`（横向），`σ_d/d ≈ σ_u/Δu ⊕ σ_R/R`。
  取 `f≈457px`（640 宽、约 70° HFOV），`R=0.8m`，`d=2cm ⇒ Δu≈11.4px`；`σ_u=1px ⇒ σ_d≈1.8cm`；人工推移通常 5–15cm ⇒ **检出与重瞄都够用**。
- **立体（离线教师）精度**：`z = fB/d`，`σ_z = z²σ_d/(fB)`。取 `B=0.08m`、`f=457px`（`fB=36.6`）、`σ_d=0.5px`：`z=0.8m ⇒ σ_z≈0.9cm`；`z=1.5m ⇒ σ_z≈3.1cm`。**B 未知时误差线性放大 ⇒ 基线必须标定（E-U10.2）**。

**KAMR（离线，度量重建）**：用机器人自身运动当"尺子"——腕相机在底座系的轨迹 `C(t)=T_base_ee(t)·T_ee_cam` 是**精确米制**；一个静态点在两帧腕部图像中的 2D 对应 `(u1,u2)` 给出两视图三角化（两相机位姿已知）⇒ **无需深度即得米制 3D**。再对每帧点云做 ICP 配准到"桌面规范系"（由桌面平面 + 底座系定义），残差即"场景变化"，变换即"相机-规范系对齐"。

```python
def kamr_triangulate(C1, C2, u1, u2, K):
    """C1,C2: 4x4 相机在底座系位姿（米制，来自 FK）；u1,u2: 归一化像点"""
    d1 = np.linalg.inv(K) @ u1; d2 = np.linalg.inv(K) @ u2
    d1 /= np.linalg.norm(d1); d2 /= np.linalg.norm(d2)
    # 中点法（已知位姿，等价于线性三角化的闭式）
    P1 = C1[:3,:3] @ d1; P2 = C2[:3,:3] @ d2
    o1, o2 = C1[:3,3], C2[:3,3]
    A = np.stack([P1, -P2]); b = o2 - o1
    s, *_ = np.linalg.lstsq(A, b, rcond=None)       # 求解 (s1, s2)
    X1 = o1 + s[0]*P1; X2 = o2 + s[1]*P2
    return 0.5*(X1+X2), float(np.linalg.norm(X1-X2))  # 点 + 几何自检残差
```

---

## 4. L22 VLM-REFERENT（视觉语言模型的合法身份）

### 4.1 职责表

| 身份 | 输入 | 输出 | 频率 | 是否进热路径 |
|---|---|---|---|---|
| 指称消解器 | 指令 + 头相机双图 + 候选实例名 | 目标实例 2D 框 + 置信度 | 事件触发，≤2Hz | 否（旁路，输出空间提示） |
| 离线标注教师 | 149 集任意帧 | 得分点边界、实例掩码、属性标签 | 离线批处理 | 否 |
| 审计员 | 锚点日志 + 账本 | 误锚模式报告 | 离线批处理 | 否 |

### 4.2 提示与输出 schema（结构化，避免自由文本）

```python
REFERENT_SCHEMA = {
    "target_name": str,           # "red cup"
    "box_xyxy": [float]*4,       # 头相机左视图坐标（0-1 归一化）
    "view": "left_high",         # 锚定在哪个视图
    "attrs": {"color": str|None, "material": str|None, "shape": str|None, "family": str|None},
    "relation": str|None,        # "leftmost" / "matching_color" / "second" ...
    "confidence": float,          # 0-1，低置信 ⇒ 不锚定
    "evidence": str,              # 简短依据（审计用）
}
PROMPT = """You are a referring-expression resolver for a tabletop robot.
Given the task instruction and the candidate object list, output ONE JSON object
per the schema. If the referent is ambiguous or absent, set confidence < 0.5 and
explain in `evidence`. Do not guess identities."""
```

### 4.3 选型与依据

| 候选 | 依据 | 预期 |
|---|---|---|
| **UnifoLM-VLM-Base（= Qwen2.5-VL，F80）** | 与训练底座同源、官方在训、具备 grounding 能力 | **首选**（视觉提示 + 框输出） |
| CLIP 文本塔 | U8 原案 | 只能做属性判别，不能做指称与关系推理 → 备选 |
| 词袋 / Jaccard | 160 串已知（F98） | 精确层 + 兜底层（保持） |

---

## 5. L21 RISK-SENS：把官方计分方式变成可优化目标

**官方计分**：每任务 100 分，按 94 个得分点给 partial credit；榜单按（平均成功率，步骤分）排序 ⇒
- 全步完成 ⇒ 成功；
- 步骤分 = 已达成得分点分值之和。

**内部目标**（不改榜单口径，只改优化方向）：

```
J(π) = E_{e~p_official}[ S(π, e) ]  -  λ · Irrev(π)
     + β · CVaR_{0.5}^{tasks}( S(π, ·) )
S(π, e) = Σ_k  w_k · 1[step k satisfied | event e]        w_k ∈ {20,25,30,40,50}
Irrev(π) = E[ 不可逆步骤（如合盖/锁上/拉链/插上）之后发生回撤事件的损失 ]
p_official = 官方 85 事件的经验分布（人为干预按 48/7/2/2/2 采样 + 23 unseen 变体）
```

**为什么值得这么改**：
1. 步骤分是**部分给分** ⇒ "多拿早步"的价值被官方计分放大：**首步地板 1135 分（35.5/任务）**，即只完成第一步就能拿到全赛道的 35.5%；
2. 事件分布高度集中（78.7% 平移）⇒ 单点能力（重锚定）可以撬动大部分人为干预场景；
3. CVaR 项避免"只在简单任务上刷分"（Easy 12 / Medium 12 / Hard 8，Hard 任务步数最多）；
4. `Irrev` 项直接对应官方 7 条回撤事件：合盖/上锁/拉链一旦做完再被撤销，损失的是**整条后续链**。

---

## 6. 数据面与泛化验证协议

### 6.1 DEX1-EXPAND 三层分层（F95/F99 修正后）

| 层 | 集合 | 数量 | 用途 |
|---|---|---|---|
| **T-TEACH（几何教师）** | 带 `_rec` 矫正立体 + 腕部 IR 的 G1_Dex1 集 | **97** | 立体深度真值 → 训练/验证 PARG、KAMR、平面估计、检测器 |
| **T-STRAT（策略语料）** | 32 个挑战集（raw stereo） | 32 | 策略与账本训练；含 94 得分点的 5 段官方示例视频 |
| **T-AUG（增广层）** | 无 `_rec` 的其余 G1_Dex1 集，含近名集 `Toolbox_Storage`(293 eps) / `Store_Earphones`(373 eps) | 20 | 残差族（折叠/插装/盖锁/倾倒）扩样；折叠族优先 |

**近名集说明（F94）**：`Toolbox_Storage` / `Store_Earphones` 是 2026-11-16 的**重新采集版**（带 `_rec` + IR 双腕 IR），与挑战集同名任务但**不同机器人/日期/规模**（293 vs 1064 eps；373 vs 982 eps）⇒ 是"同任务、新传感器配置"的天然重采集对，可用于**跨采集配置一致性审计**（域间一致性检查）。

### 6.2 LOUO：留一机器人单元出（本轮新增验证协议）

F99 给出了 32 个任务的采集单元谱系（8 台机器、2026-02-05~06-24）。评测在 **N 台机器人**上随机顺序运行（F93），所以"换机"是真实风险。

```python
def louo_splits(units: dict[str, list[str]]) -> list[tuple[str, list[str]]]:
    """按机器人单元分组做留一单元出；每折的验证集含该单元采集的所有任务 episode。"""
    for u in sorted(units):
        yield u, units[u]

# 评测对比：
#   (a) leave-one-task-out      —— 传统做法，测"换任务"
#   (b) leave-one-UNIT-out      —— 本轮新增，测"换机器人/换相机装配/换场地"
# 报告：步骤分、成功率、CVaR0.5、以及"同任务跨单元"的方差
```

**判据**：LOUO 的步骤分下降应 < 留一任务出的下降；若反之，说明瓶颈在**域间一致性**（相机装配/标定/场景布置）而非任务泛化 ⇒ 资源应转向标定与归一化，而不是继续加任务数据。

### 6.3 跨单元统计（本轮实测摘要）

| 任务 | 采集单元 | episode 长度（帧） | 备注 |
|---|---|---|---|
| HangCup | 6150/8343/8520 | 94–411 | 最短任务（3.1–13.7 s） |
| OrganizeTools | 6150/8021/8520 | 160–**2396** | 最长（80 s） |
| ToolboxStorage | 6150/8343 | 691–2077 | 长程（23–69 s） |
| StorePaddle | 8021/8343/8520/8730 | 498–2290 | 长程 |
| 其余 28 任务 | 2–5 台 | 154–1939 | — |

⇒ **episode 长度极差 25 倍** ⇒ 动作 chunk 长度、时序窗口、步骤判据的时间容差都必须**按任务自适应**（用 `meta/episodes.length` 的统计先验，而不是全局常数）。

---

## 7. 接口与合规（E-U10.8 冻结清单）

| 项 | 内容 | 来源 |
|---|---|---|
| 评测可用 obs | `images.cam_{left,right}_{high,wrist}`（480×640×3）、`state.left/right_arm[7]`、`state.left/right_ee_pose_gripper_base[6]`、`state.left/right_gripper[1]`、`state.lower_body[15]`、`language` | F93 |
| **不可用（特权）** | `left_leg/right_leg`、`state_torso`、`state_d435`、`waist_state_joint`、`ee_pose_gripper_torso`、`recomputed_ee_valid`、`_rec` 图像、IR 图像 | F96 |
| 评测可用 action | `left/right_gripper[1]`、`pivot[7]`、`left/right_arm[7]`（joint）或 `left/right_ee_pose_gripper_base[6]`（ee，二者互斥）、`meta.token` | F93 |
| 不可用 action | `action.lower_body`、`base_command`、`action_torso`、`action_d435`、`waist_action_joint`、`gripper_controls`、`left/right_leg` | F96 |
| 端口 | 必须暴露 **N 个连续端口**（8765…8765+N−1），N 另告；每端口独立完成全流程；共享权重时必须状态隔离 | F93 |
| §6 红线 | 逐步响应延迟及其波动、返回动作的统计规律性会被记录并可能与成绩并列展示 ⇒ 旁路必须异步、修正必须限幅限速平滑 | F93 |

**几何模块的合规边界（本轮新增硬规则）**：
1. 旁路检测与 VLM 消歧**不得阻塞** `get_action`（超时即返回上一帧锚点或无锚点）；
2. 注入修正量 `|Δp|≤3cm`、`|ΔΔp|≤2cm/s`、一阶低通 `τ=0.3s`；
3. 任何使用 `_rec`/IR/深度/外参的**在线**路径一律禁止（只允许离线训练与孪生）；
4. 旁路状态按端口隔离，禁止跨 episode 泄漏（`reset()` 必须清空锚点与实例记忆）。

---

## 8. 实验设计 v10（新增 E-U10.x；E-U1.x–E-U9.x 继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U10.1** | **官方三资产冻结**：32 份 info.json → `rubric.json v1`（94 步/3200 分/难度/证据类型）、`instruction_bank.json`（160 串）、`perturb_program.json`（85 事件），含哈希 + 检索日期 + 源 URL | 与官方源逐字段比对零差异；总分守恒（Σ=3200、每任务=100、步数=94）；hash 入库 |
| **E-U10.2** | **评测侧相机同一性与自标定**：验证 `cam_left_high/cam_right_high` ↔ `head_stereo_left/right` 是否同一物理立体；极线残差、视差直方图、KAMR 反演基线 B | 极线残差中位数 <1px（B 标定后）；B 估计相对误差 <10%；若非立体对 ⇒ 直接放弃在线立体路线，仅保留 PARG |
| **E-U10.3** | **PARG v0 + 教师-学生对照**：97 集 `_rec` 立体深度当教师，检验"无深度学生"的位置误差 | 目标位置误差中位数 ≤3cm；**相对位移**误差中位数 ≤2cm；平面法向误差 ≤3° |
| **E-U10.4** | **变更检测与分类**：按 `perturb_program` 在孪生/回放注入 85 事件 | 检测延迟 ≤0.5s；事件级 F1 ≥0.85；**回撤 vs 平移混淆 ≤5%** |
| **E-U10.5** | **重锚定增益消融**：{基线, +检测, +分类, +重锚定} × 官方事件 mix，各 200 eps × 32 任务 | translate 子集步骤分 **+≥8pp**；全事件 mix 期望步骤分 +≥5pp；**不得降低**无事件基线（≤1pp 回退） |
| **E-U10.6** | **VLM 指称消解选型**：Qwen2.5-VL vs CLIP vs 词袋 × 23 unseen 变体 + 48 平移事件目标 | 目标命中率 ≥90%；**误指率 ≤3%**（误锚比不锚更糟，B40）；置信度门覆盖率 ≥95% |
| **E-U10.7** | **动作规律性合规**：限幅/限速/平滑对 §6 指标的影响 | 逐步延迟 p99 ≤ 评测基线 +10%；动作一阶差分方差不高于无注入组；无超时/无异常值 |
| **E-U10.8** | **LOUO 泛化协议**：8 个单元做留一单元出，与留一任务出对照 | 给出"换机"步骤分曲线；若 LOUO 降幅 > LOTO 降幅 ⇒ 转向域间一致性（标定/归一化）而非加数据 |
| **E-U10.9** | **数据面快照 diff**（修正 F85 后重做）：32 挑战集 + 149 集基线入库 | 快照可复算；近名集被正确标记为"非挑战增广层"；B34/R51 紧迫性重新评级 |

**止损点**：E-U10.2 若证明评测相机非立体对 ⇒ 在线立体路线（及其训练）立即终止，只保留 PARG/KAMR 离线几何；E-U10.6 若误指率 >5% ⇒ 锚点只允许"位置约束"（禁止身份切换），即 VLM 仅确认身份存在而不指定实例。

---

## 9. 风险登记簿 v10（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R52** | 无深度导致在线几何精度不足（B37/B39） | 锚点不准 → 反而伤害 | 中 | 只用相对位移；误差门；低置信不注入；E-U10.3 量化后定阈值 |
| **R53** | 评测相机非立体对或未矫正（B38） | 立体路线整体作废 | 中 | E-U10.2 前置判定；止损点明确 |
| **R54** | 误锚定（B40） | 动作推向错误物体 → 丢分且不可逆 | 中 | 置信度门 + 实例记忆一致性 + 不可逆步骤前禁用锚点 |
| **R55** | 旁路延迟拖累主路（§6） | 延迟被记录展示 | 中 | 异步旁路 + 超时降级 + E-U10.7 验收门 |
| **R56** | 事件分类把 translate 误判为 revert（11.5% 类被放大） | 错误回滚 → 步骤分倒退 | 中 | 以官方 7 条 revert 事件做基准；混淆率门 ≤5% |
| **R57** | 官方资产后续变更（info.json / collection / 数据集） | 编译产物过期 | 中 | 资产哈希 + 检索日期 + 快照 diff（E-U10.9） |
| **R58** | 过度工程化：几何模块吃掉本可用于策略的算力 | 主策略变弱 | 中 | 旁路低频 + 共享权重（W1 FLEET-SERVE）+ 特性开关（W9） |
| R47-R51 | 继承 U9（编译漂移、孪生偏差、扰动语义错配、Isaac 门槛、版本错配） | — | — | 同 U9（其中 R51 因 F94 修正降级） |
| R39-R46 / R25-R37 / R1-R24 | 继承 U8 / U6-U7 / U2-U5 | — | — | 同前 |

---

## 10. U11 轮待办（优先级）

1. **E-U10.1** 官方三资产冻结（rubric / instruction_bank / perturb_program）+ 哈希入库（P0）；
2. **E-U10.9** 数据面快照与近名集分层（F85 修正后的重做，P0）；
3. **E-U8.4** 端到端协议自检（G0/G1/G2 + 10 类故障注入，P0）、**E-U8.2** 官方成功口径（邮件/飞书确认）；
4. **E-U10.2** 评测相机同一性 + 基线自标定（P0，决定几何路线存废）；
5. **E-U10.7** 动作规律性合规验收（P0）；
6. **E-U10.8** LOUO 协议首跑（P0）；
7. **E-U10.3 / E-U10.4 / E-U10.5 / E-U10.6**（P1，几何与 VLM 主线）；
8. **E-U8.3** 步骤头、**E-U8.6** 路由鲁棒性、**E-U8.8/E-U9.8** 双轴消融、**E-U8.9** 回撤检测（官方事件基准）、**E-U9.3** 孪生 v0（官方事件编译版）、**E-U9.5** 三层校准、**E-U9.6** 基线敏感度、W7 记忆库 v0、Stage-A。

---

## 11. U10 一句话押注

**本轮最值得押注的是 L20 CHANGE-ANCHOR（事件检测 → 语义分类 → 几何重锚定）：官方 85 条带标注泛化事件里 78.7% 是"单个物体被刚体平移"，而评测机只给 RGB + 本体感知、不给深度——所以最值钱的能力不是"更通用的策略"，而是"用腕部单目 + FK 度量射线 + 平面先验把被移动的目标重新锚定回机器人坐标系，并用 Qwen2.5-VL 确认是哪一个物体"；这条能力可以在官方 97 个带矫正立体的数据集上以深度为教师训练与验证，零真机依赖、零协议违规。**

**当前方案最大风险**：PARG 的几何精度受"无深度 + 平面先验未知"双重限制（B37/B39），以及误锚定比不锚定更糟（B40）——两者都有机器可判的验收门（E-U10.2/E-U10.3 的误差阈值、E-U10.6 的误指率 ≤3%），且 W8/W9 的 P0 交付（路由表、异常防火墙、协议自检、官方三资产）完全不依赖几何模块成立，可独立提测。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U10 轮想法区：UniBot 参赛创新点 · 灵感循环第 10 轮

**灵感词**：视觉语言模型、点云配准、场景泛化
**谱系定位**：U1 感知地基（SC2M）→ U2 执行内核（I2/I9/I10）→ U3 元层审计与策略件（I12-I15/M1 探针）→ U4 感知几何层（VIGIL）→ U5 基础设施杠杆（W1 FLEET-SERVE / W2 底盘纪律 / W3 几何奖励）→ U6 纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）→ U7 横轴先验层（W7 OBJECT-BRIDGE / T2 两阶段课程）→ U8 语义状态与交付层（W8 RUBRIC-LEDGER / W9 MVP-SLICE / ATTR-CF）→ U9 评测孪生与离线编译（W10 REHEARSE-TWIN / W11 LLM-COMPILE / DEX1-EXPAND）。任务书称"第 1 轮"，但状态文件谱系已到 U9 且留有 U10 待办，按"每轮深化与修剪、不推倒重来"的纪律，本轮记为 **U10 轮**。

**本轮主线一句话**：把官方"泛化场景"从散文还原成**可执行的事件程序**，然后用**几何重锚定**吃掉其中占比最高的那一类（单物体刚体平移，占人为干预的 78.7%）。

---

## 0. 检索纪律、名称消歧与"榜单头部"这一项的可执行性

每轮先搜索核实，本轮检索日期 **2026-12-12**（UTC）。四件事先行：

1. **名称消歧（按任务书要求先做）**：GitHub 全库以 "unibot" 命名的仓库共 706 个，头部是 `vike256/Unibot`（367★，FPS 游戏的 aimbot/colorbot）与 `MineJPGcraft/UniBot`（31★，QQ 群机器人）等；宇树赛事仓库 `unitreerobotics/unibot_submission` 仅 7★。**"UniBot" 确有歧义（游戏外挂/群机器人/交易机器人）**，但任务书给出的三项特征——32 项桌面任务、Unitree G1 + Dex1、`unibot.unitree.com` + `unitreerobotics/unibot-v1-challenge` 数据集——**唯一地**指向「宇树科技 UniBot 世界挑战赛」。故本轮全部结论按该赛事展开，歧义在此一次性澄清。
2. **榜单/头部方案**：官网 Leaderboard 与 Runs 两页均为「即将发布 / Coming Soon」，空表；提交仓库仍是 2 个 commit（pushed 2026-08-21）、issues 0 条、7★/6 forks；HF collection `unibot-v1-challenge-dataset` 仍是 32 项不变。**"榜首成功率不到 30%"这一模板假设目前无榜可证**（连续第 2 轮如此），因此"分析榜单头部方案"仍**不可执行**，本轮继续用**官方资产级替代分析**（把公开资产吃干净、把官方语义变成可执行程序），而不是编造头部打法。
3. **协议**：重读 `unibot_submission` README，与 F72/F86 一致，零变化。
4. **任务语义**：本轮挖到此前九轮都没拿到的**权威任务元数据**（见 §1.1），这是本轮所有结论的地基。

---

## 1. 本轮最贵的一课：三个词各自"最贵的一次误读"

### 1.1 「点云配准」：误读——以为评测机（或数据集）给深度

**事实（F93/F95）**：评测协议 observation 目录只有 **4 路 RGB（480×640×3）+ 12 个状态/语言键**，**没有 depth、没有相机内参/外参、没有点云、没有激光雷达**。数据侧同样：149 个 `G1_Dex1` 数据集**没有任何一条 depth 特征**；机器人确实挂着一台 Intel RealSense D435，但数据里只留下它的**位姿**（`observation.state.state_d435` 6 维），图像流未导出。**唯一与深度相关的官方资产是 97 个数据集里的"矫正立体"**：`observation.images.head_stereo_left_rec` / `head_stereo_right_rec`（官方管线已做极线对齐）+ 腕部近红外 `wrist_left_ir`（部分为 `ir1/ir2` 双路）+ `observation.infrared_valid` 标志。**32 个挑战集恰好属于"没有 _rec"的 52 个之一**（raw stereo）。

⇒ 于是「点云配准」在本赛事的合法身份只剩三种，且必须分清"离线"与"在线"：

- **离线（主力）**：在 97 个 `_rec` 数据集上，用**立体视差 + 机器人自身运动学**恢复度量尺度，重建每帧的度量点云，再把它**配准到"桌面/底座"规范坐标系**——得到任务级的几何先验库与扰动素材。
- **在线（降维版）**：评测机没有深度，所以在线几何必须**降维成"单目射线 + 已知刚体运动 + 平面先验"**：腕部相机是 eye-in-hand，外参已知（官方 `uni_calib` 支持腕部 eye-in-hand 标定），腕部相机位姿由关节角 FK **精确已知**（米制）⇒ 目标点的**度量射线方向**可以算出来；再叠加"桌面是平面"这一极弱先验，射线与平面求交即可得到**米制目标位置**。这叫"射线-平面度量锚（PARG）"，它不需要深度、不需要点云、只需要一次标定。
- **孪生内**：官方 Isaac Lab 平台有深度相机与 USD 场景，可给配准提供**真值**（U9 的 W10 孪生）。

⇒ **"评测时跑 ICP 建点云地图"是本轮第一个被剪掉的错误**：它同时违反协议（无深度）、违反场景性质（桌面任务不需要持久地图）、并触碰 §6 的延迟与动作规律性红线。

### 1.2 「视觉语言模型」：误读——以为 VLM 的任务是"看懂场景"

U9 已剪"在线 LLM 规划器"，本轮 VLM 的合法身份进一步收窄但**变深**：

- **指称消解器（referent binder）**：官方 23 个任务有"未见物品"变体（如 T01「缺少红色杯子和塑料架子」），48 次人为干预是"把**某一个**物体向左/右/前/后移动"。这两种情况共同的难点不是"规划"，而是"**是哪一个物体**"。Qwen2.5-VL（U9 F80 实证：官方 `UnifoLM-VLM-Base` 的主干就是 Qwen2.5-VL）可以承担这个判断：给定首帧多视角 RGB + 指令（"the cup" / "leftmost block" / "the plate with matching color"），输出**目标实例的 2D 框**；再与 PARG 的度量射线求交，得到"这个物体在底座坐标系里的位置"。
- **离线标注教师**：为 33,276 episodes 打"哪一帧完成了第 k 个得分点"的弱监督标签（U8 E-U8.3 的放大版）、为 85 条官方事件标注"被干预物体"的像素掩码。
- **审计员**：离线 LLM-as-judge 复查账本与锚点日志（延续 U9 的离线审计身份）。

⇒ **VLM 不进入逐帧决策回路**（协议无对话通道 + §6 记录逐步延迟 + 动作规律性），只在**低频事件触发时**（1–2 Hz 旁路）运行一次，输出一个"空间提示"交给主策略。

### 1.3 「场景泛化」：误读——以为泛化是"把分布整体变宽"

**这是本轮最重要的纠偏。** 官方在 `tasks_v2/<slug>/info.json` 里给每个任务写了一个**机器可读的 `generalization` 对象**（F91），共 **85 条带标注事件**：23 条"未见物品"变体 + 31 条 `human_1_note` + 31 条 `human_4_note`。把 61 条人为干预按语义归类后（F92）：

| 事件类别 | 次数 | 占人为干预 | 官方原文例 | 正确应对 |
|---|---|---|---|---|
| **单物体刚体平移** | **48** | **78.7%** | 「杯子向右」「把梨往右移动」「试管向左移动」 | **几何重锚定**（这是配准问题，不是规划问题） |
| **进度回撤（撤销机器人已做的一步）** | 7 | 11.5% | 「将叠完的毛巾翻开」「拉上拉链之后拉开」「叠了第二个之后拿下第二个」 | 账本回撤检测 + 重做（U8 的 W8 机制） |
| **物体被拿走 / 盖被移开** | 2 | 3.3% | 「中途把锁拿走」「外壳盖移开」 | 重获取/降级回退（低频） |
| **场景拓扑改变或人手占位** | 2 | 3.3% | 「把网线另一头也插上」「移动道具手握网口」 | 重新评估可抓性（低频） |
| **动态物体时序** | 2 | 3.3% | 「可乐快到了然后放回传送带起点」 | 事件触发式抓取（T24 特例） |

⇒ **"泛化"不是 5 个轴等权展开，而是"一个占近八成的、语义极窄的几何事件 + 一个小头的回撤事件 + 少量长尾"**。这直接决定投入排序：做"域随机化/大规模增广"（盲扫 5 轴）对 78.7% 的事件命中率低；做**"目标被平移后的重新锚定 + 回撤检测"**则直接命中 90.2% 的人为干预。

---

## 2. 本轮的结构性发现（带数字）

1. **官方泛化是程序不是散文**：85 条事件逐任务、逐对象、逐时刻写明（"杯子向后"指明**哪个杯子**、**往哪个方向**、**在第几个时刻**）。U9 的 F70 散文记述被官方结构化数据取代——这是本轮地基级升级。
2. **评分账本复算一致**：32 份 info.json 全量抓取后复算 = **94 个得分点 / 3200 分**，**首步地板 1135 分（35.5/任务）**，末步 1275 分；U8 F68 的账本**逐位吻合**。新增官方难度标签：**Easy 12 / Medium 12 / Hard 8**（Hard 任务步数最多 3.25 步/任务，Easy/Medium 各 2.83），步数分布 2 步×11、3 步×14、4 步×5、5 步×2，每步分值 20×10 / 25×20 / 30×28 / 40×14 / 50×22。
3. **数据面命名碰撞真相（修正 U9 F85）**：32 个挑战集**全部仍是 2026-10-14**；U9 记录的"T09/T28 于 11-16 被改"是**命名碰撞伪影**——另有近名非挑战集 `G1_Dex1_Toolbox_Storage`（2026-11-16，293 eps/494,766 frames）与 `G1_Dex1_Store_Earphones`（373 eps/387,709 frames），而挑战集是 `G1_Dex1_ToolboxStorage`（1064 eps/1,199,136 frames）与 `G1_Dex1_StoreEarphones`（982 eps/709,077 frames）。⇒ B34/R51 的紧迫性下调，但**近名集本身是极好的同任务增广语料**。
4. **官方几何教师存在**：149 个 G1_Dex1 集中 **97 个带官方矫正立体 + 腕部 IR**；32 个挑战集是 raw stereo。⇒ "几何栈"可以**在官方数据上训练并用深度当教师验证**，不必自造数据集。
5. **8 台采集机器人**：`task_id` 字段暴露 `G1_Dex1_<Task>_<unit>_<YYYYMMDD>_episode_xxxx` ⇒ 32 个任务由 **8 台机器人（5783/6150/6559/7365/8021/8343/8520/8730）在 2026-02-05 ~ 2026-06-24 采集**，每任务 2–6 台不同机器人。⇒ 泛化验证协议应从"留一任务出"升级为 **留一机器人出（LOUO）**，这才是"在评测机上跑（N 台机器人，N 另告）"的真实代理。
6. **160 条指令串复验成立**：每集 `meta/episodes/*.parquet` 的 `tasks` 列 = **5 条以 `@` 分隔的指令变体**，集内所有 episode 相同，变体 0 与 tasks_v2 的 `en_desc` 逐字一致 ⇒ 32×5 = 160（U8 F71 复验）。注意 `meta/tasks.parquet` 的 `task` 字段是占位符 `"0"`，**不可用**。
7. **B35 解除**：`observation.state.lower_body[15]` = 左腿 6 + 右腿 6 + `waist_yaw/roll/pitch`；`action.pivot[7]` = `vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height`（与 `action.base_command[4]` 一致）⇒ U9 的头号风险（关节布局语义）已由官方元数据解答。
8. **特权模态表可精确枚举**：数据集 41 特征 vs 评测 12 obs 键 ⇒ 评测不可用 `left_leg/right_leg/state_torso/state_d435/waist_state_joint/ee_pose_gripper_torso/recomputed_ee_valid` 及 `_rec`/IR 图像；动作侧不可用 `action.lower_body/base_command/action_torso/action_d435/waist_action_joint/gripper_controls/left_leg/right_leg`。
9. **官方技能层没有几何**：17 个 `unitree_robotskills` 技能全为操作/整理类，**无一涉及 3D 定位或点云** ⇒ 几何先验是官方也未占的空白区。

---

## 3. 三词的合法身份与交汇命题

### 3.1 四个新杠杆（继承骨架，只做接线）

- **L19 OFFICIAL-PERTURB**：把 85 条官方事件编译成 `perturb_program.json`（任务 → 事件 → 目标对象 → 方向/语义 → 时刻），并作为 (i) 孪生场景 DSL 的**权威来源**（取代 U9 的散文编译）、(ii) 训练扰动采样器、(iii) 评测泛化分布的**先验分布**（评测时按 79/11/10 的事件 mix 采样回归集）。
- **L20 CHANGE-ANCHOR**（点云配准的合法落点）：三段式 `检测 → 分类 → 重锚定`。
  - 检测：低成本场景变化检测（头相机 + 腕相机的特征/光流残差、桌面平面 homography 残差）；
  - 分类：把事件分成 平移 / 回撤 / 拿走 / 拓扑 / 动态（用 85 条官方事件作训练与基准）；
  - 重锚定：平移 → VLM 指称消解 + PARG 度量射线-平面求交 → 得到"目标新位置" → 以**限幅、限速、平滑**的空间提示注入主策略；回撤 → 账本撤销并重做该步；拿走/拓扑/动态 → 降级回退。
- **L21 RISK-SENS**：目标函数从"平均成功率"改为**事件分布下的期望步骤分**（partial credit 是官方计分方式），并对"不可逆步骤"加惩罚、对"最差轴"用 CVaR ⇒ 把 U8 的账本与本轮的事件分布合成一个可优化的标量。
- **L22 VLM-REFERENT**：Qwen2.5-VL 作指称消解器 + 离线标注教师（U9 L18 从"通用嵌入底座"升格为"**指称与证据标注底座**"）。

### 3.2 交汇命题

**「点云配准」负责回答"物体去哪了"，「视觉语言模型」负责回答"是哪一个物体"，「场景泛化」是这两者合起来要过的考试。**

更具体地说，本轮的主命题是：**把 78.7% 的人为干预从"让模型重新思考"降级为"让几何重新对齐"**。一个能可靠重锚定的策略，在 48/61 的人为干预下**不需要重新规划**，只需把"目标"从旧位置搬到新位置；这既省算力（避免长时序重规划）、又省步分（避免错误动作污染后续得分点），还直接命中 §6 的"动作规律性"（修正量小而平滑）。

### 3.3 为什么这条路径对"无真机"友好

- **几何教师来自官方数据**：97 个 `_rec` 数据集提供"立体深度真值"，用来训练/验证 PARG 这类无深度学生；
- **尺度来自机器人自己**：关节角 → FK → 腕相机在底座坐标系的米制位姿，是**免费且精确**的度量参考（KAMR：运动学锚定的度量重建）；
- **标定有官方工具**：`uni_calib` v0.2.1 覆盖头立体 eye-to-hand、腕部 eye-in-hand，且官方明说 G1_D 在支持列表内；
- **验证不需真机**：孪生（W10）可重放官方事件程序并给出真值（Isaac Lab 有深度相机），配合 LOUO 回放给出"换机器人单元"的泛化曲线。

---

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **L19 OFFICIAL-PERTURB（新）** | `perturb_program.json` 成为官方扰动的唯一真源；W10 场景 DSL、训练增广、回归集全部由它派生 |
| **L20 CHANGE-ANCHOR（新）** | 检测/分类/重锚定三段；PARG（在线无深度）+ KAMR（离线度量重建）两个几何实现 |
| **L21 RISK-SENS（新）** | 期望步骤分 + CVaR + 不可逆惩罚；替换"平均成功率"作为内部优化目标（榜单口径不变） |
| **L22 VLM-REFERENT（新）** | Qwen2.5-VL 专司指称消解与离线标注；W11 的 LLM 职责相应收窄 |
| **W10 REHEARSE-TWIN** | 场景 DSL 由散文编译升级为**官方事件编译**；孪生新增"深度相机"真值钩子（Isaac Lab） |
| **W8 RUBRIC-LEDGER** | 账本新增"事件层"：变更事件写入/撤销；回撤检测用官方 7 条回撤事件做基准（E-U8.9 从合成变官方） |
| **W11 LLM-COMPILE** | **职责降级**：得分点与分值不再需要 LLM 猜（官方 `score_steps` 权威），schema 门升级为"与官方源逐字段比对"；LLM 只做证据类型、指称、属性标注与审计 |
| **VIGIL（U4）** | 新增 KAMR 与立体自标定（raw→rec 对齐）；基线未知（B30）从"未知参数"变为"可用 FK 反演" |
| **DEX1-EXPAND** | 149 集分层：**97 几何教师层**（`_rec` 立体 + IR）/ **32 挑战策略层** / **20 其他层**（含近名增广集） |
| **U2 执行内核** | 几何修正注入须**限幅（≤3cm）、限速（≤2cm/s）、平滑（一阶低通）**——§6 动作规律性硬约束 |
| **W1 FLEET-SERVE / N 端口** | 旁路检测与 VLM 消歧按**端口隔离**运行（N 台机器人同时跑，状态不可串） |
| **U4/U8 评测口径** | 新增 **LOUO（留一机器人单元出）** 作为泛化验证协议，替代留一任务出 |

---

## 5. 瓶颈假设更新（H-2 v10）

| 编号 | 更新 |
|---|---|
| **B36（新）** | 泛化收益高度集中在"单物体平移"（78.7%）；若只做广谱增广/域随机化而不做重锚定，期望收益被稀释 → 资源应向 L20 倾斜 |
| **B37（新）** | 评测无深度、无外参 ⇒ 任何"在线点云/ICP"方案在评测机失效；必须单目 + FK + 平面先验的降维几何（PARG），精度上限由平面先验决定 |
| **B38（新）** | 评测侧相机是 **raw stereo**（挑战集无 `_rec`）⇒ 在线立体深度需自标定或只在离线使用；否则视差噪声大、深度不可信 |
| **B39（新）** | 桌面平面先验（桌高/倾角）未知 ⇒ PARG 的绝对位置误差 ≈ 平面法向误差 × 距离；须在线估计平面或用"相对位移"（对平面误差不敏感）而非绝对位置 |
| **B40（新）** | 误锚定比不锚定更糟（会把动作推向错误物体）⇒ 锚点必须带置信度门，低置信时回退到原策略；VLM 消歧错误率必须单独统计 |
| **B30（部分缓解）** | 立体基线与外参可用 FK + 官方 `uni_calib` 反演/标定获得，且 97 集提供官方矫正样本可自标定 |
| **B35（解除）** | 关节/底盘语义由 LeRobot 元数据给出（F97）：`lower_body[15]`=12 腿关节+3 腰关节，`pivot[7]`=base_command(4)+pivot_3/4/5 |
| **B31（降级）** | 得分点/分值已有官方权威源（F90）⇒ LLM 幻觉风险从"评分结构"收缩到"证据类型/指称/属性"三类标签 |
| B1-B34 其余 | 维持 U1-U9（B34 因 F85 修正而下调紧迫性） |

---

## 6. 剪枝与留枝（U10 版）

- **新增剪枝（5 条）**：
  1. **评测时在线点云配准 / ICP 建图** → 剪。理由：无深度（F93/F95）+ 桌面任务无持久地图需求 + §6 延迟/规律性风险。
  2. **自训单目深度网络** → 剪。理由：官方 97 集 `_rec` 立体是更便宜、更对齐的教师；单目深度无绝对尺度，而尺度正是 PARG 需要的。
  3. **把"泛化"等同于域随机化/大规模外观增广** → 剪（ATTR-CF 保留为外观轴，但不再是主线）。理由：官方事件是**对象级、时刻级、语义级**，盲扫命中率低。
  4. **VLM 在线多步规划/反思** → 剪（U9 已剪，本轮重申）。理由：协议无对话通道 + §6 逐步延迟记录 + 动作规律性。
  5. **为 32 任务各训专家策略** → 剪（U8 已剪，本轮重申）。理由：通才赛道，单模型完成全部任务。
- **维持剪枝**：U9 五条（Gazebo/Isaac 全场景物理 RL、仿真渲染训练视觉主干、Inspire 数据族、引擎锁定、WMA-0 生成档）+ U8 五条。
- **新增留枝**：L19 OFFICIAL-PERTURB（P0，成本极低、收益立竿见影）、L20 CHANGE-ANCHOR（P0/P1，主创新）、L21 RISK-SENS（P1，方法论侧）、L22 VLM-REFERENT（P1）、LOUO 验证协议（P0，纯方法论）、97 集几何教师层（P1）。

---

## 7. U11 轮待办（合并 U8/U9/U10 结转）

1. **E-U10.1 官方三资产冻结**（P0）：32 份 `tasks_v2/*/info.json` → `rubric.json v1`（94 步/3200 分/难度/证据类型）、`instruction_bank.json`（160 串）、`perturb_program.json`（85 事件），全部带哈希 + 检索日期 + 源 URL。
2. **E-U10.2 评测侧相机同一性与自标定**（P0）：验证 `cam_left_high/cam_right_high` ↔ `head_stereo_left/right` 是否同一物理立体；极线对齐残差、视差统计、KAMR 反演基线。
3. **E-U10.3 PARG v0 + 教师-学生对照**（P1）：97 集 `_rec` 立体深度当教师，检验"无深度学生"的位置误差；绝对位置 vs 相对位移两种用法分别评。
4. **E-U10.4 变更检测与分类**（P1）：85 事件在孪生/回放中合成 → 检测延迟、F1、分类混淆矩阵（重点看回撤 vs 平移的混淆）。
5. **E-U10.5 重锚定增益消融**（P1）：{基线, +检测, +分类, +重锚定} × 官方事件 mix → 期望步骤分（官方 94 得分点级计分）。
6. **E-U10.6 VLM 指称消解选型**（P1）：Qwen2.5-VL（视觉提示）vs CLIP vs 词袋 × 23 unseen 变体 + 48 平移事件目标。
7. **E-U10.7 动作规律性合规**（P0）：限幅/限速/平滑策略对延迟分位数与动作统计正则性的影响（§6 明示会被展示）。
8. **E-U10.8 LOUO 泛化协议**（P0）：按 8 个机器人单元分组做留一单元出，与留一任务出对照；产出"换机"泛化曲线。
9. **E-U8.4 端到端协议自检**（G0/G1/G2 + 10 类故障注入，P0）、**E-U8.2 官方成功口径**（飞书/邮件确认）。
10. **E-U9.3 孪生 v0**（P1，场景改由官方事件编译）、**E-U9.5 三层校准**、**E-U9.6 基线敏感度**、DEX1-EXPAND 分层筛选、E-U8.3 步骤头、E-U8.6 路由鲁棒性、E-U8.8/E-U9.8 双轴消融、E-U8.9 回撤检测（官方事件基准）、W7 记忆库 v0、Stage-A。

---

## 8. U10 一句话押注

**本轮最值得押注的是 L20 CHANGE-ANCHOR（事件检测 → 语义分类 → 几何重锚定）：官方 85 条带标注泛化事件里 78.7% 是"单个物体被刚体平移"，而评测机只给 RGB + 本体感知、不给深度——所以最值钱的能力不是"更通用的策略"，而是"用腕部单目 + FK 度量射线 + 平面先验把被移动的目标重新锚定回机器人坐标系，并用 Qwen2.5-VL 确认是哪一个物体"；这条能力可以在官方 97 个带矫正立体的数据集上以深度为教师训练与验证，零真机依赖、零协议违规。**
<!-- IDEA:END -->
