# U8 轮产物区：UniBot 参赛创新点清单 v8

## 0. 方案概览 v8

### 名称：**PROGRESS-UNIBOT v8 · MILESTONE-FIRMWARE**

主干不变：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层 + U5 W1 FLEET-SERVE + U6 纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）+ U7 内容层（W7 OBJECT-BRIDGE / W5 v2 SPEC-EXEC / T2 两阶段课程）。**本轮新增一个纵轴：语义纵轴 W8 MILESTONE-FIRMWARE——架构颗粒度对齐官方"得分点"**。杠杆由十三升为**十六**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1–L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1–U4 定义 |
| L8 | W1 FLEET-SERVE | U5 继承 + U8 修正 | 一份权重 + N 端口 + EDF 微批；**并发上限须计入 JPEG 解码 CPU（B24）** |
| L8' | W2 底盘纪律 | U6 继承 | 照抄专家常量 + 主动 look_at（U8：勘景阶段的底座支撑） |
| L9 | W4 TWIN-LOOP v2 | U7 继承 + U8 增项 | 三层孪生 + 生成档；**新增"里程碑回放评分"（E-U8.6 主离线指标）** |
| L10 | W5 EMBED-EXEC → SPEC-EXEC v2 | U7 继承 + U8 增项 | 截止期执行栈 + 窗口投机感知 + 期望验证；**新增"语义事件触发"（里程碑状态变化→提前重推理）** |
| L11 | W6 TOOL-API | U6 继承 + U8 增项 | 6 个带完成判据的动作原语；**里程碑→原语的映射由编译器显式给出** |
| L12 | W7 OBJECT-BRIDGE | U7 继承 | 物体记忆库 + 家族级工具参数先验（**U8：注入到"抓取姿态分档"与属性先验**） |
| L13 | T2 两阶段迁移课程 | U7 继承 + U8 增项 | DiverseManip → 32 任务；**Stage-B 增里程碑标注版** |
| **L14** | **W8-A/B/C 编译器 + 接地 + 验收（TAC / BIND / VERIFY）** | **新增 P0** | 官方得分点 → 类型化里程碑程序 → 场景指称绑定 → 每里程碑验收判据 |
| **L15** | **W8-D/E 看门狗 + 嵌入式固件（WATCH / FW）** | **新增 P0/P1** | 扰动检测与里程碑回退；语义状态机常驻无 GPU 进程，GPU 只做里程碑内运动 |
| **L16** | **W8-G 步骤分调度（SCORE-SCHED）+ 观测契约（OBS）** | **新增 P1 / P0** | 期望分-时间调度；`image_resize` + `obs_delta_indices` 一次性定档（B24 预算） |

**优先级**：W8-A 编译器 + 里程碑标注管线 + 观测契约实验 = P0（纯离线、零风险、直接决定架构）；W8-C 验收器 = P0（决定"得分点→判据"能否自动化）；W8-B 接地 = P0（最小实现：属性 + 序数 + 初始布局快照）；W8-E 固件骨架 = P0；W8-D 看门狗 = P1；W8-G 调度 = P1（待 B25 澄清）；W4 v2 生成档 = P2（带 kill criteria）。

**本轮方向纠偏**：意图识别 = 封闭集编译（32 条）+ 指称接地，不是通用 NLU；桌面操作 = 2–5 个可验证里程碑的有序序列，不是"再抓一次"；嵌入式系统 = 语义进固件、运动留 GPU + 算清 JPEG 解码/线上字节，不是"把模型做小"。

---

## 1. 事实卡 v8

### 1.1 本轮新核实（F68–F82，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F68** | 官方**逐任务规格 JSON**：`https://unibot.unitree.com/tasks_v2/<slug>/info.json`，字段 = `task_id`(T01–T32)、`slug`、`difficulty_zh/en`、`zh/en_name`、`zh/en_desc`、`robot`、`scoring_points`/`score_steps`（逐得分点+分值，满分 100）、`generalization{unseen_object_3, human_1_note, human_4_note}`、`episodes`（5 个示例视频，含 `episode_XXXX` 录制号） | unibot.unitree.com/tasks_v2/*/info.json；unibot.unitree.com/challenges.html |
| **F69** | **权威 join key**：`info.json.en_name` == HF 数据集后缀；slug↔数据集名 15 处不一致（详见 §2.2 表），**修正 U5-F45 映射表** | 同上 |
| **F70** | **得分点结构**：每任务 2–5 个得分点，合计 100；形态：2×50（11 任务）、3×(30,30,40)（9）、4×25（4）、5×20（3）等；得分点是可验证原子里程碑 | 32× info.json |
| **F71** | 难度：Easy 12 / Medium 12 / Hard 8；Hard 8 = DisconnectEthernet, ToolboxStorage, PlugCharger, Unlock, PourOutMedicine, FoldTowel, StoreEarphones, PackPhone | 同上 |
| **F72** | **评测指令 = 官方 `en_desc`**：与 HF `meta/tasks.parquet` 第 1 条改写 **31/32 逐字相同**，T21 相似度 0.976 → **输入分布封闭为 32 条** | 32× tasks.parquet × 32× info.json 实测 |
| **F73** | `meta/tasks.parquet` = `task_index` + `task`（5 条 "@" 分隔改写）；`meta/info.json` 为 LeRobot v3.0，相机键 `head_stereo_left/right`、`wrist_left/right`，480×640@30fps，av1/yuv420p；动作侧含 `action.pivot`(7)、`action.gripper_controls`(4)、`action.base_command`(4) 等 API 未暴露键 | HF datasets API |
| **F74** | 数据体量复核：33,276 eps / 18,282,246 帧 / 169.3 h；单任务 969–1533 eps；**每 episode 186–1127 帧（6.2–37.6 s）**，中位 ~450 帧；实际仓库 ≈8.8 GB/任务 → **32 任务 ≈280 GB（修正旧 1.2 TB 估计）** | 32× info.json + HF API blobs |
| **F75** | **同录制号多次实现**：HangCup `task_id`=`G1_Dex1_HangCup_8520_20260506_episode_0052`；episodes.parquet 中 `episode_0052`→episode_index 36/323/516，长度 161/190/163 帧、动作与图像统计各异 → 326 唯一录制号 → 1043 eps（≈3.2 次/号），**同场景多实现/受扰重录** | meta/episodes/chunk-000/file-000.parquet 实测 |
| **F76** | 提交协议复验（tree sha `edd0a1c` 未变）：`observation.language` 标量 str、episode 内不变、offset 必须 `[0]`；`obs_delta_indices` 同时决定"发什么/堆几帧"；**`image_resize` 由评测端执行**（cv2.resize），未列键保持 480×640；动作键含 `action.pivot`(7)+双夹爪；`control_space` joint/ee 互斥；`action_chunk_size`=T_a≥1，**评测端执行完整 chunk 后才回调** | github.com/unitreerobotics/unibot_submission README.md |
| **F77** | 传输实现：WebSocket + msgpack；**uint8 图像按帧 JPEG(q95, 4:4:4)**；其余 ndarray raw buffer；**JPEG 解码在我们服务端**（Pillow）；`websockets.asyncio.server` ≥13.0 | 同仓库 `policy/web_policy.py` |
| **F78** | 官方 `unitree_robotskills`（Apache-2.0，建仓 2026-10-28，2026-12-12 仍在更新，139★）：官方技能库范式（Agent + `SKILL.md` + 工具 + 标定 + 离线测试），17 技能覆盖 G1-D/R1-D/R1-7a（含 g1d-chess / g1d-fold-cloth / r17a-marker-sort 等桌面任务），**无需数据采集与模型训练** | github.com/unitreerobotics/unitree_robotskills |
| **F79** | `r17a-marker-sort` 实战细节：①开局多视角定位+建格点+**记录初始布局**；②**重投影残差不能当验收**（错半格残差仍 1.6 px）→ 看 overlay 图确认；③抓取姿态按朝向分档（侧卧=直抓；指向机器人=绕竖直 ±10–30° + 抓点移 30–45 mm；无解=restage）；④Dex1-1 夹爪位置控制，抓力矩 ≈26 Nm×(开度被挡−闭合指令)，0.08→1.5–1.9 Nm；⑤**开口反馈判持物**（0.144–0.150 持 / 0.089–0.137 空）；⑥插孔容差 ±3 mm，靠"松爪成笼+抖动"自定心；⑦**约 1/3 正确插入仍倾斜**→ 每件预算 1 次恢复；⑧**未在看下图确认不算成功** | 同仓库 `skills/r17a-marker-sort/SKILL.md`、`docs/perception_and_control.md` |
| **F80** | `g1d-fold-cloth` 嵌入式服务范式：机器人侧本地 HTTP 服务 `GET /state`、`GET /observe`（落三张 JPEG）、`POST /act`、`GET /status/{id}`；动作分阶段 approach→grasp→land→verify；**请求状态常驻 + `--request-id` 幂等**；头图像 u/v 归一化 + 单应→基座 XY；**接触以"被顶起的高度"判定**（跟踪误差变化会误报） | 同仓库 `skills/g1d-fold-cloth/references/API.md` |
| **F81** | 官方流程：注册→登录→提交模型→预约测试→本地部署 observation→action API 服务→**评测系统自动连接你的服务在真机测试**→成功率与步骤分自动计算上榜；规则手册在飞书（JS 渲染，webfetch 仅得空壳 → 细节暂不可解析） | unibot.unitree.com/challenges.html |
| **F82** | 榜单/运行记录仍"即将发布 Coming Soon"（复查 index/leaderboard/runs）→ H-0 维持弱先验；GitHub 全网搜 "unibot" 无相关第三方仓库 | 同上三页 + GitHub search API |

### 1.2 继承与修正

F1–F67 全部继承（本轮复验：官网三页内容、提交仓库 tree、HF collection 32 数据集、模型动物园 8 项均无变化）。**H-2 升 v8**：新增 B24（传输解码一阶瓶颈）/ B25（步骤分语义未知）/ B26（"单模型"约束边界未知）/ B27（得分点≠完整程序）/ B28（扰动库规模 ~90 条描述）；**B20 修正**（未见物品口径由猜测变为逐任务可枚举）；**B17 微调**（challenge 语料同样存在接口摩擦：`action.pivot`/`gripper_controls`/`base_command` 等非 API 键须显式丢弃）；F74 修正旧 1.2 TB 体积估计。

---

## 2. 本轮已完成的实验（E-U8.0：事实核验实验）

### 2.1 数据采集路径（可复现）

```bash
# 官方逐任务规格（注意：/tasks_v2/* 会被 WAF 拦截 curl，需浏览器 UA 或 webfetch）
https://unibot.unitree.com/tasks_v2/<slug>/info.json          # 32 个 slug 见 §2.2
# 任务清单与滑块名（challenges.html 内联脚本 TASK_ROOT="tasks_v2/"）
curl -sL -A "Mozilla/5.0 ... Chrome/131.0" https://unibot.unitree.com/challenges.html
# 每任务语言与体量
for t in HangCup ArrangePlates ... PourOutMedicine; do
  curl -sL "https://huggingface.co/datasets/unitreerobotics/G1_Dex1_$t/resolve/main/meta/tasks.parquet"
  curl -sL "https://huggingface.co/datasets/unitreerobotics/G1_Dex1_$t/resolve/main/meta/info.json"
done
# 录制号→多次实现的证据
curl -sL "https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/episodes/chunk-000/file-000.parquet"
# 协议与传输
curl -sL https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
curl -sL https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py
```

### 2.2 结果 1：官方 32 任务规格总表（F68/F70/F71/F69 —— 本轮核心新资产）

| task_id | slug | en_name(HF 后缀) | 难度 | 得分点（分值） | unseen_object_3 | human_1_note | human_4_note |
|---|---|---|---|---|---|---|---|
| T01 | hang_the_cup | HangCup | Easy | 抓杯把(50)；挂到标记位置(50) | 缺红杯和塑料架 | 杯子向后 | 杯子向右 |
| T02 | fruit_basket_collection | FruitCollection | Easy | 水果1入篮(50)；水果2入篮(50) | 缺不同果篮 | 水果向前 | 水果向右 |
| T03 | pack_the_doll | PackDoll | Easy | 娃娃全入包(50)；包立在你前面(50) | 缺绿/紫娃娃 | 娃娃向前 | 娃娃向右 |
| T04 | sort_fruit | FruitSorting | Easy | 水果1→同色盘(30)；水果2(30)；水果3(40) | 缺其他款式盘子 | 橘色盘左移 | 梨右移 |
| T05 | disconnect_ethernet | DisconnectEthernet | Hard | 固定网口+抓网线(50)；拔出(50) | 缺其他颜色短网线 | 网线另一头也插上 | 移动道具、手握网口 |
| T06 | color_arrangement | ColorArrangement | Easy | 红块最右(30)；绿块中间(30)；黄块最左(40) | 无其他积木，只有塑料积木 | 绿块右移 | 红块前移 |
| T07 | place_photo_frames | PlacePhotoFrame | Medium | 抓相框(30)；展开支架(30)；摆正(40) | 只有一种相框 | 相框上移 | 相框上移 |
| T08 | organize_bookshelf | OrganizeBookshelf | Easy | 抓起书(50)；放到书架(50) | — | 抓书后挪动架子 | 书向右 |
| T09 | toolbox_storage | ToolboxStorage | Hard | 放两个工具(25)；放其余(25)；合盖(25)；上锁(25) | — | 胶带后移 | 胶带右移 |
| T10 | plug_charger | PlugCharger | Hard | 抓插排(30)；抓插头(30)；插入第一孔(40) | 缺其他颜色插排 | 抓插头前移动 | 将插头拔起 |
| T11 | pick_out_battery | PickOutBatteries | Medium | 取出电池1(30)；电池2(30)；电池3(40) | 缺黑色电池 | 抓取前动底座 | 抓后动绿盒 |
| T12 | unlock | Unlock | Hard | 拿锁(30)；转动钥匙(30)；翻金属环(40) | 缺一把绿锁 | 锁左移 | 中途把锁拿走 |
| T13 | organize_test_cube | ArrangeTestTubes | Easy | 试管1回指定位(30)；2(30)；3(40) | 不同类型试管 | 试管右移 | 试管左移 |
| T14 | open_pill_bottle | PourOutMedicine | Hard | 拧开瓶盖(50)；倒出药品(50) | 缺不同颜色收纳盒 | 开盖后拧回 | 瓶子左移 |
| T15 | organize_tools | OrganizeTools | Medium | 工具1上架(25)；2(25)；3(25)；4(25) | — | 钳子左移 | 螺丝刀右移 |
| T16 | fold_towel | FoldTowel | Hard | 拉平(20)；上下对折(20)；折左(20)；折右(20)；折好放旁边(20) | — | 折完把毛巾翻开 | 折完把毛巾翻开 |
| T17 | organize_stationery | OrganizeStationery | Easy | 摆正笔盒(20)；文具1(20)；文具2(20)；文具3(20)；关笔盒(20) | 缺黑色文件盒 | 荧光笔后移 | 笔盒合上后手动打开 |
| T18 | pack_bag | PackBag | Medium | 抓笔盒(25)；抓包拉起(25)；笔盒入包(25)；拉上拉链(25) | 缺其他颜色文具盒 | 文具盒上移 | 书包左移 |
| T19 | zip_up | ZipUp | Medium | 摆平袋子(50)；拉上拉链(50) | — | 包向左移 | 拉上后拉开 |
| T20 | paper_cup_stacking | PaperCupStacking | Easy | 杯1放中间(30)；杯2放旁边(30)；杯3放其上(40) | 缺不同类型纸杯 | 左杯上移 | 右上角杯右移 |
| T21 | clear_plates | ArrangePlates | Easy | 盘1入架(30)；盘2(30)；盘3(40) | 缺不同类型盘子 | 盘前移 | 架左移 |
| T22 | spell_robot | SpellRobot | Medium | 抓拼写板(25)；放字母 b(25)；o(25)；t(25) | 缺不同颜色字母 | 字母上移 | 字母左移 |
| T23 | store_racket | StorePaddle | Medium | 球拍入套(50)；拉上拉链(50) | 缺不同球拍套装 | 球拍前移 | 球拍左移 |
| T24 | sort_food_conveyor | ConveyorSorting | Medium | 抓传送带食物(50)；按类放到右侧架(50) | 缺不同零食 | 可乐快到了放回起点 | 薯片快到了放回起点 |
| T25 | stack_cups | StoreCups | Easy | 杯1入架(30)；杯2(30)；杯3(40) | 缺不同颜色纸杯 | 杯左移 | 放第一个后马上放第二个并挪底座 |
| T26 | plug_in_ethernet | PlugInEthernet | Medium | 抓网线(30)；固定网口(30)；插入(40) | 不同网线与端口 | 网线移开 | 插口移开 |
| T27 | stack_bowls_three | StackBowls | Easy | 碗1放中间(30)；碗2叠碗1(30)；碗3叠碗2(40) | 除塑料类型 | 粉碗下移 | 叠第二个后拿下第二个 |
| T28 | store_earphones | StoreEarphones | Hard | 抓耳机盒(25)；左耳机入盒(25)；右耳机入盒(25)；合盖并入收纳盒(25) | 缺不同收纳盒及耳机托盘 | 黄盒耳机前移 | 红盒耳机右移 |
| T29 | pack_iphone | PackPhone | Hard | 托盘入盒(30)；手机放托盘(30)；合盖(40) | — | 手机上移 | 外壳盖移开 |
| T30 | remove_pinned_note | RemovePinnedNote | Medium | 拔下所有图钉放入收纳盒(50)；便条放入收纳盒(50) | — | 黄钉移到中间 | 绿钉下移 |
| T31 | pencil_case | OrganizePencilCase | Medium | 拉开链(30)；所有文具入盒(30)；拉上链(40) | — | — | — |
| T32 | syring_water | SyringeWaterTransfer | Medium | 用注射器从大杯取水(50)；注入小杯(50) | — | — | — |

**派生结论**：(a) 得分点是**有序、可单独验收、合计 100** 的原子里程碑 → 可直接做程序骨架；(b) 扰动库 = 每任务 ≤3 条描述，合计 ~90 条，形态归为 位移/拿走/状态回退/序列干扰 四类（B28）；(c) T22「拼 robot」却只列 b/o/t → 得分点不完整（B27）；(d) 难度分层 12/12/8 → 8 个 Hard 是优先攻坚对象。

### 2.3 结果 2：意图输入分布封闭性验证（F72）

对 32 个任务，把官方 `en_desc` 与 HF `meta/tasks.parquet` 的 5 条改写逐条比对：

| 指标 | 结果 |
|---|---|
| `en_desc` == 改写[0]（逐字） | **31 / 32** |
| `en_desc` == 任意改写（逐字） | 31 / 32 |
| 唯一例外 T21 ArrangePlates | 与改写[0] 的相似度 **0.9759**（仅差一个 "and"："red, green, and blue" vs "red, green, blue"） |
| 结论 | **评测指令 ≈ 官方描述 = 数据集第 1 条改写；输入分布封闭为 32 条**（另有每任务 4 条同义改写可用于训练增强） |

**推论**：意图识别不再是"开放式理解"问题，而是 ①32 模板精确/模糊匹配 ②参数抽取（颜色序/方向/计数/类别/工具）③指称接地（场景里哪个是"碗1"）。三者都可离线测量（E-U8.1/E-U8.7），错误率是硬指标而非感觉。

### 2.4 结果 3：数据体量与时长复核（F74）

| 任务 | eps | frames | frames/ep | 时长 | 任务 | eps | frames | frames/ep | 时长 |
|---|---|---|---|---|---|---|---|---|---|
| HangCup | 1043 | 194,564 | 186 | 6.5s | OrganizeTools | 1032 | 774,261 | 750 | 25.0s |
| ArrangePlates | 1069 | 683,859 | 640 | 21.3s | PackDoll | 1060 | 624,447 | 589 | 19.6s |
| ArrangeTestTubes | 1004 | 535,169 | 533 | 17.8s | PackBag | 1067 | 483,831 | 453 | 15.1s |
| ZipUp | 1006 | 426,552 | 424 | 14.2s | PackPhone | 1016 | 888,914 | 875 | 29.1s |
| ColorArrangement | 1533 | 625,771 | 408 | 13.6s | StoreEarphones | 982 | 709,077 | 722 | 24.0s |
| Unlock | 970 | 420,522 | 434 | 14.5s | StorePaddle | 1047 | 1,072,466 | 1024 | 34.1s |
| DisconnectEthernet | 1025 | 323,878 | 316 | 10.5s | PaperCupStacking | 969 | 402,646 | 416 | 13.9s |
| ConveyorSorting | 1049 | 383,721 | 366 | 12.2s | PickOutBatteries | 993 | 479,925 | 483 | 16.1s |
| FruitCollection | 1050 | 340,701 | 325 | 10.8s | ToolboxStorage | 1064 | 1,199,136 | 1127 | 37.6s |
| FoldTowel | 1053 | 814,363 | 773 | 25.8s | PlugCharger | 1022 | 463,451 | 454 | 15.1s |
| OrganizeBookshelf | 1027 | 316,651 | 308 | 10.3s | SyringeWaterTransfer | 1034 | 474,353 | 459 | 15.3s |
| FruitSorting | 1032 | 330,023 | 320 | 10.7s | PlugInEthernet | 1009 | 496,037 | 492 | 16.4s |
| SpellRobot | 1018 | 951,972 | 935 | 31.1s | PlacePhotoFrame | 1041 | 348,459 | 335 | 11.2s |
| OrganizePencilCase | 1024 | 630,494 | 616 | 20.5s | RemovePinnedNote | 1026 | 602,619 | 587 | 19.6s |
| OrganizeStationery | 1028 | 738,414 | 718 | 23.9s | PourOutMedicine | 979 | 640,970 | 655 | 21.8s |
| StackBowls | 979 | 295,609 | 302 | 10.1s | **合计** | **33,276** | **18,282,246** | ~550 | **169.3h** |

**推论**：①每 episode 6.2–37.6 s，除以 2–5 个里程碑 → **单里程碑 ≈ 1.5–9 s**，语义层调用预算 = 秒级（这是"慢模型可进语义层"的量化依据）；②**长任务（ToolboxStorage 37.6 s / StorePaddle 34.1 s / SpellRobot 31.1 s）是最容易在步骤分上超时失分的位置**，应优先做"里程碑级超时预算"；③实际仓库 ≈280 GB（HangCup 8.8 GB 实测），**按任务抽样下载而非全量**。

### 2.5 结果 4：同录制号多次实现（F75，扰动数据入口）

HangCup `meta/episodes/chunk-000/file-000.parquet` 实测：

| task_id 内嵌号 | episode_index | length | action.right_gripper mean | right_ee_pose mean | 图像 mean(R) |
|---|---|---|---|---|---|
| episode_0052 | 36 | 161 | 2.262 | [0.3300,−0.2546,0.1544] | 0.5427 |
| episode_0052 | 323 | 190 | 1.937 | [0.3124,−0.1919,0.1321] | 0.5543 |
| episode_0052 | 516 | 163 | 1.829 | [0.3210,−0.1984,0.1630] | 0.5272 |
| episode_0173 | 140 / 442 / 627 | 160 / 158 / 157 | 2.400 / 2.323 / 2.357 | 各自不同 | 各自不同 |

**结论**：同一录制号对应**多条长度与轨迹都不同的实现**（326 唯一号 → 1043 eps，≈3.2 次/号）。这是官方自带的"同场景多实现"分布——**扰动检测与恢复训练/评测的天然素材**（E-U8.3）。

### 2.6 结果 5：提交协议与传输实现审读 → 接口工程新账（F76/F77/B24）

协议硬语义（可写进 metadata）：`obs_delta_indices` 的**键**决定发哪些观测、**值**决定堆叠帧数；`image_resize` 由**评测端** `cv2.resize` 后再发（未列键保持 480×640）；`observation.language` offset 必须 `[0]`；`action_chunk_size`=T_a，索引 0 先执行，评测端**执行完整 chunk** 后再回调；`control_space` joint/ee 互斥且决定必须返回哪对臂键。

传输实现：WebSocket + msgpack；uint8 图像**按帧 JPEG(q95, 4:4:4)**，其余 ndarray 走 raw buffer；**解码在我们服务端**。

**带宽/解码账（估算，E-U8.4 实测）**：单帧 480×640 JPEG 估 30–60 KB；官方示例的 4 路相机 × 4 帧堆叠 = **16 帧/步** → 0.5–1.0 MB/步；协议节奏 3.75 步/s（K=8@30Hz）→ **1.9–3.7 MB/s/端口**；服务端解码估 1.5–3 ms/帧 → **24–48 ms/步 ≈ 截止期 247 ms 的 10–20%**；N=8 并发 → CPU 需求 **0.8–1.4 s/s → 饱和**（B24）。

**杠杆排序**：堆叠帧数 4→1（字节 ÷4、解码 ÷4）> 分辨率 480×640→240×320（像素 ÷4、字节 ≈÷3.5、解码 ≈÷3）> 相机路数 4→3/2 > 多进程并行解码。

### 2.7 结果 6：官方机器人技能库的工程细节提炼（F78–F80）

| 可迁移要点 | 出处 | 对我方的用途 |
|---|---|---|
| 开局多视角勘景 + 建格点 + **记录初始布局** | marker-sort 步骤 1–2 | W8-B 的"初始布局快照"，支撑 "designated spot / the top book" 类指称 |
| **重投影残差不作为验收**（错半格残差仍 1.6 px），必须看 overlay 图确认 | marker-sort 步骤 1 | W8-C 验收器必须用视觉判据而非纯几何残差 |
| 抓取姿态按物体朝向分档 | marker-sort 步骤 3 | W7 家族先验的"姿态分档"参数化 |
| Dex1-1 夹爪位置控制：抓力矩 ≈26 Nm×(开度被挡−闭合指令) | marker-sort 夹爪表 | W8-C 的 GRASP_HELD 判据用**开口反馈**（持 0.144–0.150 / 空 0.089–0.137） |
| 插装容差 ±3 mm 靠"松爪成笼 + 抖动"自定心；**约 1/3 插入仍倾斜** → 预算 1 次恢复 | marker-sort 步骤 6–9 | W8-D 的恢复策略族（reseat/restage）与"每里程碑恢复预算" |
| **未在看下图确认的不算成功** | marker-sort 报告规范 | W8-C 的验收哲学：保守验收（不确定=未完成） |
| 机器人侧本地服务：/state /observe /act /status/{id}；请求状态常驻 + request-id 幂等 | fold-cloth API.md | W8-E 固件的接口哲学（状态常驻、幂等请求、可查回执） |
| 阶段化语义动作 approach→grasp→land→verify；接触以"被顶起高度"判定 | fold-cloth API.md | 里程碑动作的阶段结构与接触判据 |

---

## 3. W8 MILESTONE-FIRMWARE 详设

### 3.1 总体结构

```
┌──────────────────────── 评测端（组织方）─────────────────────────┐
│  机器人 G1+Dex1 · 4 路相机 · 30Hz · 每次执行完整 chunk(T_a=8)     │
└───────────────┬──────────────────────────────────────────────────┘
                │ WebSocket + msgpack(+JPEG q95)   ← F77
┌───────────────▼──────────────────────────────────────────────────┐
│ W8-E 嵌入式执行固件（无 GPU 常驻进程；语义层）                     │
│  ① 观测缓存与时序对齐   ② 里程碑验收器 VERIFY   ③ 扰动看门狗 WATCH │
│  ④ 里程碑状态机(可回退) ⑤ 运动提案队列(模型异步) ⑥ 降级链 L0~L3  │
└───────────────┬──────────────────────────────────────────────────┘
                │ 仅在"当前里程碑需要新运动"时请求
┌───────────────▼──────────────────────────────────────────────────┐
│ GPU 层：UnifoLM-VLA-Base（单模型，全 32 任务）                   │
│  条件 = (指令文本, 当前里程碑描述, 局部裁剪, 状态历史)             │
└──────────────────────────────────────────────────────────────────┘
```

### 3.2 程序 schema（类型化）

```python
from dataclasses import dataclass, field
from typing import Literal, Optional, Sequence

Op = Literal["TRANSFER","ORDER","MULTI","CHAIN","TOOL","DEFORM","DYNAMIC","SPELL"]

@dataclass(frozen=True)
class Milestone:
    mid: str                    # "M2"
    op: Op
    args: dict                  # 类型化参数: {"obj":"bowl2","dst":"bowl1","dst_kind":"support"}
    points: int                 # 官方分值 (F70)
    pre: tuple[str, ...]        # 前置谓词 id, 如 ("held(bowl2)",)
    verify: str                 # 验收判据 id, 如 "SUPPORTED(bowl2 on bowl1)"
    deadline_s: float           # 时间预算（由 E-U8.2 的时长分布定）
    recovery: str               # 恢复策略 id, 如 "reseat|basket"
    depends: tuple[str, ...]    # 依赖的里程碑 id

@dataclass(frozen=True)
class TaskProgram:
    task_id: str                # "T27"
    op_chain: tuple[Op, ...]
    milestones: tuple[Milestone, ...]
    referents: tuple[str, ...]  # 待绑定指称: ("bowl1","bowl2","bowl3","center")
    binding_rules: dict[str, dict]   # 指称 → 解析规则（属性/序数/几何）
    source: str                 # "official_score_steps" | "fallback_llm"
    ambiguities: tuple[str, ...]=()
```

### 3.3 W8-A 编译器 TAC（确定性，32 模板，不属于"模型"）

```python
NORMALIZE = lambda s: " ".join(s.lower().replace(",", " ").replace(".", " ").split())

# 官方得分点直接转写为模板（32 个，来源 F70；示例见 §2.2）
TEMPLATES: dict[str, TaskProgram] = {
 "T27": TaskProgram(
   task_id="T27", op_chain=("ORDER",),
   milestones=(
     Milestone("M1","TRANSFER",{"obj":"bowl1","dst":"center"},30,
               ("free(bowl1)",), "SUPPORTED(bowl1 on table@center)", 8.0, "regrasp", ()),
     Milestone("M2","ORDER",{"obj":"bowl2","dst":"bowl1"},30,
               ("free(bowl2)","done(M1)"), "STACKED(bowl2 on bowl1)", 8.0, "reseat", ("M1",)),
     Milestone("M3","ORDER",{"obj":"bowl3","dst":"bowl2"},40,
               ("free(bowl3)","done(M2)"), "STACKED(bowl3 on bowl2)", 10.0, "reseat", ("M2",)),
   ),
   referents=("bowl1","bowl2","bowl3","center"),
   binding_rules={"bowl1":{"kind":"color_seq","seq":["red","green","blue"],"idx":0},
                  "bowl2":{"kind":"color_seq","seq":["red","green","blue"],"idx":1},
                  "bowl3":{"kind":"color_seq","seq":["red","green","blue"],"idx":2},
                  "center":{"kind":"spatial","where":"table_center"}},
 ),
 # ... 其余 31 个
}

class TaskCompiler:
    def __init__(self, templates=TEMPLATES, llm_fallback=None):
        self.exact = {NORMALIZE(p.instruction): p.task_id for p in templates.values()}
        self.soft  = SoftIndex([NORMALIZE(p.instruction) for p in templates.values()])  # 32 条内可线性扫
        self.llm   = llm_fallback

    def compile(self, instruction: str) -> TaskProgram:
        k = NORMALIZE(instruction)
        tid = self.exact.get(k)
        if tid is None:
            tid = self.soft.nearest(k, threshold=0.93)      # 只在 32 条内检索
        if tid is None:
            cand = self.llm(instruction) if self.llm else None   # 兜底：LLM + 回验
            tid = cand.task_id if cand and self.verify_llm(cand, instruction) else None
        if tid is None:
            raise UnknownInstruction(instruction)
        tpl = TEMPLATES[tid]
        params = extract_params(tpl, instruction)          # 颜色序/方向/计数/类别
        return tpl.bind(params)
```

**要点**：编译器是**代码**不是模型（规避 B26 的"单模型"解释风险）；32 条模板来自官方得分点；参数抽取对 5 条改写鲁棒（"Set plates on rack right to left as red, green, blue" 与 "Lay plates on the shelf rightward to leftward in red green blue order" 抽出的参数完全相同）。

### 3.4 W8-B 指称接地与绑定（BIND）

**九类指称算子**（覆盖 F70/F68 里出现的全部指称）：

| 算子 | 例子（任务） | 解析依据 |
|---|---|---|
| COLOR_SEQ 序 | 碗1=红/碗2=绿/碗3=蓝（T27/T21/T06） | 指令中的颜色序 + 检出颜色 |
| ATTR_MATCH 属性匹配 | "与水果同色的盘子"（T04） | 盘子颜色集合 × 水果颜色 |
| QUANT_ALL 计数 | "all the fruits"（T02） | 类别集合 + 剩余计数 |
| SIZE_REL 相对尺寸 | "large cup → small cup"（T32） | 体积/高度排序（相对，不需绝对尺度） |
| POS_ORDINAL 位置序 | "first socket"（T10） | 沿容器主轴的枚举序 |
| HEIGHT_TOP 高度序 | "the top book"（T08） | 书堆高度序（需初始快照） |
| SPATIAL_DIR 方向序 | "right to left"（T06/T21/T15） | 机器人坐标系 x 轴序（须固定参考约定） |
| MARKED 标记点 | "the marked spot on the cup rack"（T01） | 标记视觉特征 + 架体坐标 |
| CATEGORY 类别 | "by category"（T24） | 类别本体（食物/非食物；传送带工位对应） |
| TOKEN_SEQ 符号序列 | 拼 "robot"（T22） | 字母识别 + 字符串→符号序列（注意 B27：得分点只列 b/o/t，需回场景核对已就位字母） |

```python
class ReferentBinder:
    """把 TaskProgram.referents 绑定到场景实体；输出绑定 + 置信度。"""
    def bind(self, prog: TaskProgram, scene: SceneSnapshot) -> BindResult:
        out, conf = {}, {}
        for ref in prog.referents:
            rule = prog.binding_rules[ref]
            cands = self.candidates(rule["kind"], scene)        # 候选实体集合
            scored = [(self.score(rule, c, scene), c) for c in cands]
            scored.sort(reverse=True, key=lambda x: x[0])
            if not scored or scored[0][0] < self.tau:            # τ 置信门
                out[ref], conf[ref] = None, 0.0
                continue
            out[ref], conf[ref] = scored[0][1].id, scored[0][0]
        return BindResult(bindings=out, conf=conf)

    def score(self, rule, ent, scene) -> float:
        if rule["kind"] == "COLOR_SEQ":
            seq = rule["seq"]; idx = rule["idx"]
            return 1.0 if ent.color == seq[idx] else 0.0
        if rule["kind"] == "HEIGHT_TOP":          # 依赖初始快照 scene.snapshot0
            return 1.0 if ent.id == scene.snapshot0["height_top_book"] else 0.0
        if rule["kind"] == "SIZE_REL":
            rank = scene.volume_rank(ent)         # 相对排序即可
            return 1.0 if rank == rule["rank"] else 0.0
        if rule["kind"] == "SPATIAL_DIR":
            return 1.0 if ent.base_x_rank == rule["rank"] else 0.0
        # ... 其余算子
```

**关键机制**：绑定需要**初始布局快照**（`scene.snapshot0`）——对应 F79 的"开局多视角勘景 + 记录初始布局"。因此策略在 episode 开头必须先做**勘景阶段**（多视角 look-down + 快照），这是纯反应式 VLA 结构上做不到的。

**失败回退**：置信度低于 τ_fam（复用 U7 的门控思想）时，**不做符号选择**，改为把候选集合交给 VLA（"在这些候选里抓最像 {desc} 的那个"），并记录一次 BIND 失败供离线复盘。

### 3.5 W8-C 里程碑验收器 VERIFY（判据族 + 保守语义）

| 判据 id | 语义 | 输入 | 备注 |
|---|---|---|---|
| `GRASP_HELD(o)` | 物体确实被夹住 | 夹爪开口反馈 + 腕部视觉 | F79：持 0.144–0.150 / 空 0.089–0.137；**不信任位置命令** |
| `SUPPORTED(o on s)` | o 在 s 上 | 高度/支撑关系 + 视觉 | |
| `STACKED(o on o')` | o 叠在 o' 上 | 高度差 + 轮廓 | 允许 1 次 reseat 恢复 |
| `INSIDE(o in c)` | o 在容器内 | 开口可见性 + 容器占据 | |
| `HUNG(o at p)` | o 挂在标记点 | 标记点邻域出现物体 + 悬垂轮廓 | T01 |
| `LID_CLOSED(c)` | 盖/拉链已闭合 | 视觉闭合特征（拉链齿/盖角） | T17/T18/T19/T23/T31 |
| `OPENED(o)` | 支架/盖已打开 | 几何张角 | T07/T14 |
| `TOOL_ENGAGED(t in p)` | 插头/钥匙/注射器已就位 | 接触+插入深度视觉 | T05/T10/T12/T26/T32 |
| `REMOVED(o from s)` | 已从原位取下 | 原位空 + o 在夹爪/他处 | T08/T30 |
| `COUNT_COMPLETE(cls, n)` | 类别内全部完成 | 剩余计数为 0 | T02/T09/T17 |
| `SPELLED(word)` | 字母序列正确 | 板上字母序列 | T22 |
| `FOLDED(shape)` | 折叠形态达成 | 轮廓/层数 | T16 |

```python
class Verifier:
    """保守验收：不确定 == 未完成（宁可重做，不跳步）。"""
    def check(self, m: Milestone, scene: SceneSnapshot, grip: GripFeedback) -> Verdict:
        fn = getattr(self, "v_" + m.verify.split("(")[0])
        try:
            ok, detail = fn(m, scene, grip)
        except Exception:
            return Verdict(False, "exception")
        # 三态：True / False / UNKNOWN(视为 False，但记录 reason)
        return Verdict(bool(ok), detail)

    def v_GRASP_HELD(self, m, scene, grip):
        # F79: 开口反馈阈值 + 腕部视觉双证据；位置命令不算证据
        held = grip.opening_in(0.140, 0.165) and self.wrist_sees_object(scene)
        return held, f"opening={grip.opening:.3f}"

    def v_SUPPORTED(self, m, scene, grip):
        obj, sup = parse_args(m)
        d = scene.height_gap(obj, sup)
        return (-0.005 <= d <= 0.035) and self.visually_supported(scene, obj, sup), f"gap={d:.3f}"
```

### 3.6 W8-D 扰动看门狗 WATCH（回退而非重来）

```python
class Watchdog:
    """持续复核"已完成里程碑的不变量"；被破坏则回退到对应里程碑重做。"""
    def __init__(self, program: TaskProgram, verifier: Verifier):
        self.prog, self.ver = program, verifier
        self.done: set[str] = set()
        self.last_scene = None

    def observe(self, scene: SceneSnapshot, grip: GripFeedback) -> WatchEvent | None:
        # 1) 已完成里程碑是否仍成立？（例：拉链被拉开 → M3 不变量失效）
        for mid in list(self.done):
            if not self.ver.check(self.prog.milestone(mid), scene, grip).ok:
                self.done.discard(mid)
                return WatchEvent(kind="UNDONE", milestone=mid,
                                  action="revert_to", target=mid)   # 回退到该里程碑
        # 2) 当前里程碑的物体是否被人移走/位移过大？（例：锁被拿走）
        cur = self.prog.current_milestone(self.done)
        if cur and scene.entity_moved(cur.obj, tol=0.02):         # 位移检测
            return WatchEvent(kind="MOVED", milestone=cur.mid,
                              action="rebind_and_redo", target=cur.mid)
        # 3) 序列类干扰（例：传送带物品被放回起点）→ 重新规划当前 milestone 参数
        if cur and cur.op == "DYNAMIC" and scene.dynamic_target_invalid(cur.obj):
            return WatchEvent(kind="DYNAMIC_RESET", milestone=cur.mid,
                              action="wait_and_rebind", target=cur.mid)
        return None
```

**扰动库（来自 F68 官方描述，B28）**：位移（前/后/左/右/上）、拿走、状态回退（拉链重新打开 / 插头被拔起 / 锁被中途拿走 / 笔盒合上后被手动打开 / 折好的毛巾被翻开）、序列干扰（传送带物品被放回起点 / 放下第一个后底座被挪动 / 网线另一头被插上）。**每类都有对应的 WATCH 分支与恢复动作**，且"每里程碑恢复预算"参考 F79 的经验值（正确插入仍约 1/3 倾斜 → 每件预算 1 次恢复，超过则换策略或放弃该里程碑，保住其他得分）。

### 3.7 W8-E 嵌入式执行固件 FW（无 GPU 主循环）

```python
class MilestoneFirmware:
    """语义层：状态机 + 验收 + 看门狗；GPU 只在需要新运动提案时被打扰。"""
    def __init__(self, compiler, binder, verifier, watchdog, model, scheduler):
        ...
        self.prog = None; self.plan_q = deque(); self.last_motion = None

    # —— 评测回调（30Hz 协议节奏下的同步入口）——
    def get_action(self, obs) -> dict:
        scene = self.scene_store.update(obs)              # CPU：时序对齐 + 快照缓存
        if self.prog is None:                              # episode 首次
            self.prog = self.compiler.compile(obs["observation.language"])
            self.bind = self.binder.bind(self.prog, scene)
            self.prog = self.prog.apply(self.bind)         # 绑定结果写回参数
            self.watch = Watchdog(self.prog, self.verifier)
            self.survey()                                 # 勘景：多视角 look + 初始快照

        # 1) 验收与看门狗（纯 CPU，每步可跑）
        cur = self.prog.current_milestone(self.watch.done)
        verdict = self.verifier.check(cur, scene, grip=scene.grip)
        if verdict.ok:
            self.watch.done.add(cur.mid)
            self.prog.advance()
        ev = self.watch.observe(scene, grip=scene.grip)
        if ev: self.handle_watch_event(ev)                # 回退/重绑/等待

        # 2) 运动提案：仅在"当前里程碑无有效计划"时请求 GPU（异步）
        if not self.plan_q and self.prog.current_milestone(self.watch.done):
            self.request_motion(scene)                   # 非阻塞：提交给 GPU 线程
        chunk = self.next_chunk()                        # 计划队列 → 8 步动作

        # 3) 降级（L0 正常 / L0.5 语义事件提前重推理 / L1 复用续段 / L2 reflex / L3 保持）
        if self.deadline_at_risk(): chunk = self.degrade(chunk)
        return chunk

    def next_chunk(self) -> dict:
        if self.plan_q:
            return self.pack(self.plan_q.popleft(), T=8)      # 正常：按计划执行
        return self.pack(self.safe_continuation(), T=8)       # 兜底：末段续接 + 减速
```

**时间尺度分离（核心命题 T1）**：运动层受 267 ms/调用约束；语义层（验收/看门狗/重规划）每步只做毫秒级 CPU 检查，重规划（可能调用慢模型）发生在**里程碑边界**（≈1.5–9 s，见 §4.2）。**推论 T1**：**1.07 s/调用的官方世界模型（WMA-0, F65）在里程碑规划层是可接受的**（前提：只用于"选哪个 referent / 怎么恢复"这类语义决策，不用于逐帧运动）；这反转 U7 的 F65 结论，但必须经 E-U8.5 验证并设 kill criteria。

### 3.8 W8-G 步骤分调度 SCORE-SCHED（期望分-时间）

```python
def schedule(program: TaskProgram, p: dict[str,float], t: dict[str,float],
             budget_s: float, disturb_rate: float) -> list[str]:
    """在扰动预算有限时，最大化期望得分。p[m]=里程碑达成概率，t[m]=耗时。
       扰动会使"当前里程碑"作废（重做成本 t[m] 的一部分）。"""
    order, spent = [], 0.0
    remaining = list(program.milestones)
    while remaining and spent < budget_s:
        # 期望净收益：得分 − 扰动导致的期望重做损失
        best = max(remaining, key=lambda m:
                   p[m.mid]*m.points
                   - disturb_rate*p[m.mid]*m.points*(t[m.mid]/max(spent+t[m.mid],1e-6))
                   - lambda_cost(m))
        order.append(best.mid); spent += t[best.mid]; remaining.remove(best)
    return order
```

**推导**：设里程碑 i 的先验达成概率 p_i、耗时 t_i、扰动使 i 作废的概率 d（≈1 - p_i 完成率），则"先做 i 再做 j"相对"先做 j 再做 i"的期望分差 ≈ $(p_i w_i - p_j w_j) + d\,(t_j - t_i)$ 的量级——**当 w_i·p_i/t_i（得分率）显著高于 w_j·p_j/t_j 时，应优先做 i**，即使官方顺序相反。`p_i` 可由 E-U8.2 从数据集统计/回放估计（初始估计：同族任务的 p_i 取该任务历史成功率 0.2–0.4，故高分后置步骤的期望损失更大）。

**B25 依赖**：步骤分是否可部分累计、是否按里程碑判定、是否惩罚步数均未公开 → 该调度器**只在 E-U8.6 的离线代理指标上先跑**，真机前必须读飞书手册校正；若规则规定"必须顺序完成"，则退化为按官方顺序 + 只做"是否继续/是否放弃"的门控。

### 3.9 观测契约 OBS（一次性定档，B24）

**候选 metadata 声明**（初版建议，待 E-U8.4 定档）：

```python
OBS_DELTA_INDICES = {
  "observation.language":                          [0],
  "observation.images.cam_left_high":              [0],      # 由 [-10,-5,-2,0] 降为 1 帧
  "observation.images.cam_right_high":             [0],
  "observation.images.cam_left_wrist":             [-2, 0],  # 腕部保留短堆叠（速度感知）
  "observation.images.cam_right_wrist":            [-2, 0],
  "observation.state.left_arm":                    [-4,-2,0],
  "observation.state.right_arm":                   [-4,-2,0],
  "observation.state.left_gripper":                [0],      # GRASP_HELD 判据必需
  "observation.state.right_gripper":               [0],
  "observation.state.left_ee_pose_gripper_base":   [-2, 0],
  "observation.state.right_ee_pose_gripper_base":  [-2, 0],
  "observation.state.lower_body":                  [0],      # 底盘/pivot 纪律
}
IMAGE_RESIZE = {
  "observation.images.cam_left_high":  [240, 320],
  "observation.images.cam_right_high": [240, 320],
  "observation.images.cam_left_wrist": [240, 320],
  "observation.images.cam_right_wrist":[240, 320],
}
```

**不可行项（协议限制，剪枝记录）**：**不能运行期切换分辨率或相机组合**——`image_resize`/`obs_delta_indices` 是握手期静态声明。因此"低分辨率粗档 + 高分辨率精档"的双档策略**在当前协议下不可实现**，只能：(a) 全局降分辨率并接受精度损失；或 (b) 保持原生分辨率、靠减少堆叠帧数省字节。**决策依据只能是离线实验（E-U8.4）**。

---

## 4. 推导与预算汇总

### 4.1 传输与解码账（B24，估算待实测）

| 项 | 官方示例配置（4 cam × 4 帧） | U8 建议配置（4 cam × 1–2 帧，240×320） | 倍率 |
|---|---|---|---|
| 图像帧/步 | 16 | 6 | ÷2.7 |
| 线上字节/步（估） | 0.5–1.0 MB | 0.05–0.12 MB | ÷8 |
| 线上带宽（3.75 步/s，1 端口） | 1.9–3.7 MB/s | 0.2–0.45 MB/s | ÷8 |
| 服务端 JPEG 解码/步（估 1.5–3 ms/帧） | 24–48 ms | 9–18 ms | ÷2.7 |
| 截止期占比（247 ms） | 10–20% | 4–7% | — |
| N=8 并发 CPU 需求 | 0.8–1.4 s/s（饱和） | 0.3–0.55 s/s（可行） | — |

**命题 T2**：在 N 端口并发下，**吞吐上限由 JPEG 解码 CPU 而非 GPU 决定**，故 FLEET-SERVE 的利用率公式必须把解码计入：$u_{\text{total}} = N(\bar\tau_B + \bar\tau_{\text{decode}}) / T_{\text{call}}$。E-U8.4 实测前，观测契约按"保守档"（4 cam × ≤2 帧 + 240×320）先行。

### 4.2 里程碑时间尺度与语义层延迟账

- 单 episode 6.2–37.6 s（§2.4），里程碑 2–5 个 → **里程碑 ≈ 1.5–9 s（中位 ≈ 4–6 s）**。
- 语义层每次重规划的预算 ≈ 0.2–1.0 s（含一次慢模型调用 1.07 s 也可容忍，因为下一个里程碑平均还有数秒）→ **1.07 s 的 WMA-0 在里程碑层可容纳**（T1）；但运动层仍需 ≤247 ms。
- **队列深度账**：若模型每次产出 8 步（267 ms 覆盖）且调用耗时 1.07 s，则模型覆盖率 = 267/1070 = 25% → 运动层必须由固件的"续接策略"补 75% 的时间（续接 = 末段减速保持 + 安全停靠），这在精抓阶段不可接受 → **推论**：慢模型只能用于**规划**，运动仍由 VLA 供数。故 E-U8.5 的设计是"WMA-0 做规划器、VLA 做执行器"。

### 4.3 分数账（期望分模型）

设里程碑 i 的先验达成率 p_i、分值 w_i、扰动作废率 d_i：

$$E[\text{step score}] \approx \sum_{i} p_i\, w_i \cdot \prod_{j<i}(1-d_j)$$

**含义**：后置里程碑的期望贡献被前序扰动连乘衰减 → **先做高 p·w 的里程碑**（SCORE-SCHED 的理论依据）。在 p_i ∈ [0.2, 0.4]、d_i ≈ 0.2 的量级下，"3 段任务"的第三步期望贡献会被打掉 ~40%，**这使得"早失败早止损"比"从头再来"更值**——与 U6 的熔断机制一致，但本轮把它升级为**里程碑级的止损与回退**。

### 4.4 里程碑标注数据管线（零标注成本）

```
32 任务数据集
  → ① 夹爪事件检测（action.gripper_controls[2] 0/10 跳变；action.left/right_gripper 开度变化）
  → ② 事件序列与官方得分点数对齐（T17=5 步、T27=3 步…）：取前 k-1 个事件作为候选切点
  → ③ 用 F74 的 episode 时长分布做先验约束（单段中位 ≈ 时长/k）
  → ④ 输出 (episode, frame_range, milestone_id, 判据候选) 四元组
  → ⑤ 人工抽检 3 episode/任务 修正边界（E-U8.2）
```

产出三件套用途：① 里程碑级模型条件（把"当前该做哪一步"显式喂给 VLA，替代隐式意图）；② p_i 的先验（SCORE-SCHED）；③ 里程碑级回放评分（E-U8.6）。

---

## 5. 实验设计 v8（新增 E-U8.1–E-U8.8；E-U1.x–E-U7.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U8.1** | **意图编译基准**：对 32×5=160 条指令（+ 32 条官方描述）编译出 TaskProgram，统计：任务识别准确率、参数抽取 F1（颜色序/方向/计数/类别/工具）、里程碑序列与官方得分点一致率 | 官方描述识别率 = 100%；160 条改写识别率 ≥ 98%；参数 F1 ≥ 0.95；里程碑一致率 = 100%（模板直出） |
| **E-U8.2** | **里程碑切段与时长统计**（32 数据集）：按 §4.4 管线切段，统计每任务里程碑时长分布（p50/p90）、每里程碑动作统计；人工抽检 3 ep/任务 | 切段与人工一致率 ≥ 85%；得到 p_i 先验表与 deadline 表 |
| **E-U8.3** | **扰动分布量化**（利用 F75）：对每任务抽 20 个录制号，比较其 3 次实现的轨迹差异（时序、末端轨迹、夹爪事件），用首帧/目标颜色差异标注 unseen_object 变体；产出扰动检测与恢复样本 | 变体可分性（同号多实现的差异 > 异号间基线）；产出 ≥500 条扰动对照样本 |
| **E-U8.4** | **观测契约实验**：在目标 GPU/CPU 上实测 ①JPEG q95 各分辨率字节 ②Pillow 解码耗时 ③降分辨率对 VIGIL 检测与 VERIFY 判据（GRASP_HELD/SUPPORTED/STACKED）准确率的影响 ④堆叠帧数对判据的影响 | 定死 `image_resize` 与 `obs_delta_indices`；判据准确率下降 ≤3%（否则保原生分辨率并只减帧数）；N=8 并发解码 CPU ≤ 60% |
| **E-U8.5** | **慢模型入里程碑层可行性**：WMA-0(1.07 s) 做规划器、VLA 做执行器，模拟/实测计划队列深度、过期率、验收重触发率 | 过期动作导致的验收失败率 ≤ 基线 +2%；否则放弃 WM，只留 VLA（kill criteria 先行） |
| **E-U8.6** | **里程碑回放评分（主离线指标）**：TWIN-LOOP 回放层对比 {纯 VLA chunk} vs {MFW 里程碑执行}，指标 = 里程碑达成数/100 分、回退次数、步数 | MFW 步骤分代理 ≥ 纯 VLA +20%；回退后得分不倒退 |
| **E-U8.7** | **指称绑定基准**：每任务抽 3 episode 人工标注 referent 真值（碗1=红…），测 BIND 准确率与置信度校准 | 绑定准确率 ≥ 90% 才允许"符号化选择目标"，否则该任务退回 VLA 选择 |
| **E-U8.8** | **扰动注入回放**：在回放层注入 F68 的四类扰动（位移/拿走/状态回退/序列干扰），测 WATCH 检出率、误报率、**保分率**（已完成里程碑被破坏后的恢复成功率） | 检出率 ≥ 80%，误报率 ≤ 10%，保分率 ≥ 60% |
| **E-U8.9** | **规则手册人工阅读**（飞书，登录后人工读"参赛手册"） | 必须明确：步骤分定义/部分分规则/单模型边界/评测 episode 数与时限 → 关闭 B25/B26 |

**止损点**：E-U8.1 识别率 <95% → 编译器退回"模板硬编码 + 人工映射"（放弃参数抽取）；E-U8.7 绑定 <85% → BIND 只用于"唯一候选"场景（多数任务退回 VLA 选择，W8 降级为纯验收器）；E-U8.6 提升 <10% → W8 退为"只做验收与看门狗，不做程序调度"；E-U8.8 保分率 <40% → WATCH 降级为"只报警不重做"。

---

## 6. 风险登记簿 v8（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R39** | **步骤分语义未知**（是否可部分累计/按里程碑判定/惩罚步数；飞书手册 JS 渲染不可解析） | SCORE-SCHED 可能建立在错误假设上 | 高 | 离线一律双报（成功率代理 + 步骤分代理）；E-U8.9 人工读手册；架构上不依赖具体公式即可运行（里程碑达成即记分） |
| **R40** | **"单模型"边界未知**（语义固件/32 模板是否被视作 per-task 特化） | 可能被判违规 | 中 | 编译器为确定性代码 + 单一模型权重 + 共享执行内核；保留"纯 VLA 无编译器"回退配置；E-U8.9 确认 |
| **R41** | 指称绑定错 → 选错物体 → 0 分且浪费步数 | 任务直接失败 | 中 | 置信门控 τ；低于阈值退回 VLA 选择；E-U8.7 先行；M1 探针回灌真实绑定结果 |
| **R42** | 验收判据假阳性（未完成却判完成 → 跳步丢分） | 丢分且不可恢复 | 中 | **保守验收**（不确定=未完成）；双证据（几何+视觉，如 F79 的"残差不算验收"）；VERIFY 只用于"是否进入下一步"，最终对分由评测端判 |
| **R43** | 固件复杂度↑ → 集成/调试成本高 | 进度风险 | 中 | 先做 4 任务垂直切片（T27/T31/T14/T10）；固件保持薄（状态机+判据+看门狗）；VLA 仍负责 90% 运动；每新增判据必须有离线单测 |
| **R44** | 降分辨率损害几何验收（`image_resize` 静态、不可分档） | 判据失效 | 中 | E-U8.4 先测；若下降 >3% 则保原生分辨率、以减帧数为主杠杆；BIND 用粗档、VERIFY 用原生（但协议不支持 → 只能全局取原生） |
| **R45** | 竞争者采用官方 `unitree_robotskills` 式"LLM+技能"范式 | 差异化被稀释 | 中 | 差异化必须落在"单模型 + 得分点对齐 + 扰动恢复 + 步骤分调度"，而非"我们也用技能库"；官方范式反而验证了语义层分层 |
| **R46** | B24：JPEG 解码在 N 端口下饱和 | 并发吞吐塌陷 | 中 | §4.1 保守档 + 多进程解码 + FLEET-SERVE 计入解码；E-U8.4 实测 |
| **R47** | 规则/任务集/官方资产变更（飞书手册、tasks_v2 资产、HF collection 更新） | 设计过期 | 中 | 每次提测前重跑 §2.1 采集路径（30 分钟）；模板与资产分离存储，可热更 |
| **R48** | 得分点不完整（B27，T22 只列 b/o/t） | 程序与任务不符 | 低 | 编译后必须做"程序-场景一致性检查"（初始快照里已就位的字母要吸收进程序）；不一致则回退到 LLM 合成程序并标记 |
| R25–R38 | 继承 U6–U7（评测机腰 DOF / 回放秩相关 / 像素域 / 工具熔断 / 降级占比 / N 未公布 / 步分语义 / 体积估计 / 指令改写 / 未见物品口径 / 窗口争抢 / 许可 NC 等） | 同前 | — | R29（体积 1.2 TB）**已由 F74 修正为 ≈280 GB** |
| R1–R24 | 继承 U2–U5 | 同前 | — | 同前 |

---

## 7. U9 轮待办

1. **U6/U7 结转**：TWIN-LOOP 骨架（像素/协议/回放三层）、E-U6.1/E-U6.9 压测与 WCET、TOOL-API v1、E-U6.8 增益复验、E-U6.3 双侧像素域、F17-F20 复核、W1+W5 合并实现；
2. **U8 垂直切片 4 任务**：T27（ORDER）、T31（CHAIN）、T14（TOOL+CHAIN）、T10（TOOL+序数），跑通"编译→勘景→绑定→执行→验收→扰动回退"；
3. **E-U8.1 / E-U8.7**：意图编译基准 + 指称绑定基准（含人工标注流程）；
4. **E-U8.2**：里程碑切段与时长统计 → 里程碑标注集 + p_i 先验；
5. **E-U8.4**：观测契约实验 → 定死 `image_resize` / `obs_delta_indices`（B24 预算）；
6. **E-U8.3**：扰动分布量化（同录制号多实现）；
7. **E-U8.6**：里程碑回放评分（本轮主离线指标）；
8. **E-U8.5**：WMA-0 规划层可行性（kill criteria 先行）；
9. **E-U8.9**：飞书参赛手册人工阅读（关闭 B25/B26）；
10. **M1 探针增项**：记录每次提测的里程碑事件流（编译结果/绑定/验收判定/扰动检出/回退），回灌离线指标。

---

## 8. U8 一句话押注

**本轮最值得押注的是 W8 MILESTONE-FIRMWARE：官方把 32 个任务的"得分点"逐条公开（每任务 2–5 个可验证原子里程碑、分值合计 100），评测指令又是封闭的 32 条官方描述，于是"意图识别"可以编译成类型化里程碑程序、"桌面操作"可以按里程碑逐个验收并保住已得分、"嵌入式系统"可以把这套语义状态机放进无 GPU 固件、让 GPU 只在秒级里程碑内做运动提案——同时第一次把架构的颗粒度对齐到评分函数，这是谱系中唯一同时攻击成功率与步骤分两条排序轴、还能在"人把锁拿走 / 拉链被拉开 / 底座被挪动"之后保住已完成里程碑的方案。**

**当前方案最大风险**：B25——步骤分的判定语义从未公开（飞书手册不可解析），若"得分点不可部分累计"或"必须按官方顺序完成"，SCORE-SCHED 的价值将大幅缩水（但验收器、看门狗、固件分层、独立成立）；缓解已内建（E-U8.9 人工读手册 + 离线双指标 + 架构不依赖具体公式），同时 B26（"单模型"边界）需在提测前以纯 VLA 回退配置兜底。
