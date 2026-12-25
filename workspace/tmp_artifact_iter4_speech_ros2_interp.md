# 产物区 · UniBot 世界挑战赛 · 迭代 4（语音识别 / ROS2 / 可解释性）

> 检索日期：2026-12-25。以下外部链接均于当日检索或复核；本区整体覆盖上一版产物区，保留 B1–B10/C1–C3/D1–D3 编号脉络，新增 E1–E3，形式化编号续 496–502。研究结论用于队内方案筛选，**不是**官方规则解释；赛制、得分点、排行榜与部署约束以官方后续发布为准。

## 0.1 一页事实卡（本轮核实/更新）

| 项 | 已核实内容 | 来源（2026-12-25 检索） |
|---|---|---|
| 赛事 | 宇树 UniBot 世界挑战赛 / UniBot World Challenge；Unitree G1；桌面抓取/放置/双手协调；单模型通才赛道；真实硬件泛化评测 | https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html |
| 任务与数据 | 32 个桌面操作任务；官网 32,000 演示、169 小时；HF collection 32 个任务仓库（每任务抽样约 970–1,053 episodes）；LeRobot v3.0、30fps、AV1 480×640 | https://unibot.unitree.com/challenges.html ；https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json |
| **指令变体**（本轮新增） | `meta/tasks.parquet` 每个任务只有 1 行 task，内含 **5 句以 `@` 拼接的改写指令**；抽样 8/32 任务（PlugCharger、ArrangeTestTubes、SpellRobot、FoldTowel、PourOutMedicine、ConveyorSorting、OrganizeStationery、Unlock）均为 5 段 | 各任务 `meta/tasks.parquet`，例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/resolve/main/meta/tasks.parquet |
| **官方训练口径** | `unifolm-wla` dataloader 第 515 行：`task = random.choice(item.get("task","").split("@"))`；而本地回放示例把 `sample["task"]` 原串直接传给 server，需核对评测口径 | https://github.com/unitreerobotics/unifolm-wla/blob/main/unifolm_wla/dataloader/multi_source_dataset/single_source_dataset.py#L515 ；https://github.com/unitreerobotics/unifolm-wla/blob/main/model_server/eval_local_episode_wbc_msgpack_server_only.py |
| 观测 | 四路 480×640 RGB（`cam_left_high/right_high/left_wrist/right_wrist`）；双臂 7 维、EE pose（base 系 xyz+rpy）、双夹爪开度、`lower_body` 15 维、`observation.language` 单个 `str`（episode 内不变）；D435 不在在线观测目录；**无音频通道** | https://github.com/unitreerobotics/unibot_submission ；数据字段见 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json （视频 `has_audio: false`） |
| 无 F/T | 在线观测与动作无 force/torque、无 tactile、无电流；动作是目标位姿/关节、夹爪与 `pivot`（7 维） | 同上（README §2–§3） |
| 数据标定 | 头部双目已 rectified，`meta/info.json` 提供 K/畸变/R/T；腕相机只有内参、**无 wrist-to-EE 外参**；UNICALIB 支持 G1 系列腕部 eye-in-hand 与头部 eye-to-hand，但 README 明示 G1 eye-to-hand 尚未真机验证 | `meta/info.json`；https://github.com/unitreerobotics/uni_calib （沿用迭代 3 并复核） |
| 动作/接口硬约束 | `control_space` 二选一：`joint`（双臂各 7 维）或 `ee`（双臂 6 维目标位姿）；共享键左右夹爪 `[1]`、`pivot` `[7]`；`action_chunk_size` metadata 固定、执行期间不可观察/撤回；`obs_delta_indices` 同时选键与叠帧；`image_resize` 评测端缩放；每次返回必须带 `meta.token` | https://github.com/unitreerobotics/unibot_submission |
| 部署与并发 | 暴露 N 个连续端口（8765 起，数量须与 N 严格一致）；允许端口分布在一台或多台机器、允许共享推理后端，但须并发安全、逐端口状态隔离、对外可达；每步时延/波动与动作统计规律会被记录并可能展示 | 同上（README §5–§6）；最近提交 2026-08-21，当前依赖仅 `numpy/msgpack/websockets/Pillow` |
| 评测模式（本轮确认） | `profile.html` 可读并确认：①计分多任务——覆盖全部 32 任务、计入排行榜；②不计分单任务调试——只测 1 个任务、不计入排行榜；需管理员确认预约；账号通过邮件申请（challenge_support@unitree.com） | https://unibot.unitree.com/profile.html |
| 排行榜 | **真实榜单仍未发布**：`leaderboard.html` 为「Coming Soon」；搜索快照中的百分比行同时含占位任务 “Open Pill Bottle” 等，为占位数据；本轮 `runs.html` 抓取返回 522，不能据搜索快照当真实成绩 | https://unibot.unitree.com/leaderboard.html ；上一轮核实的 `leaderboard_data.json`/占位脚本证据 |
| 新官方模型 | `UnifoLM-WLA-1.0-Base`：6B、64 任务、约 2,500 小时真机、Apache-2.0，config `action_horizon=30`、`max_delay=10`、`action_dim=54`，单卡 24GB 可微调；`UnifoLM-ER-1`：4B Qwen3-VL、500 万样本、Apache-2.0；新增 `UnifoLM-WMA-0-Base/Dual`（2026-09-13 列入，仅离线候选） | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml ；https://huggingface.co/unitreerobotics/UnifoLM-ER-1 ；https://github.com/unitreerobotics/unifolm-wla |
| 外部代理评测 | 第三方页记录 UnifoLM-WLA-1.0 在 RoboColosseum FT 20 任务 step score 44.1（非本赛、不可横比），仅作「基座强但远未饱和」的侧证 | https://www.withplayground.ai/leaderboard/models/unifolm-wla-1-0 （上一轮检索） |

## 0.2 榜单纠偏、头部方案画像与可证伪瓶颈

- **不能写真实「榜首<30%」**：2026-12-25 官网排行榜仍为 Coming Soon；占位快照里的 29.7%/28.5%/27.9% 行与不存在的任务 “Open Pill Bottle” 混在一起，是前端遮罩数据。真实头部模型、方法说明与成功率均未公开（R7）。
- **可确认的路线画像**：官方基座是 6B VLM+动作专家（ER-1 → ER-Flow/动作专家 → WLA-1.0），训练含约 2,500 小时真机；生态选手很可能以 VLA 或 WMA 为主（占位名字仍只是提示）。不能据此判断真实头部采用什么方法。
- **若把「头部 <30%」当作工作假设，五条可证伪瓶颈与对应工作包如下**：

| 瓶颈假设 | 公开证据（均为代理证据，非本赛成绩） | 本轮对应 |
|---|---|---|
| H1 位置/坐标绑定：运动程序绑绝对坐标，目标偏移即崩 | Not All Features（arXiv:2603.19233）：跨任务激活注入使 π0.5 99.6% 执行源任务轨迹；真机源物体移动 10–15cm 后 50/50 抓空/抓错；Affordance steering（arXiv:2612.35018）在 LIBERO-Pro OOD 上仅 16.6%/34.5% 基线，探针转向 +~10pp | E3a 可供性探针/可选转向；B3 位置增广；D1 角色/部件 grounding |
| H2 指令词面/对象 grounding：同义替换或噪声导致规划分叉 | LIBERO-Para（arXiv:2603.28301）：7 个 VLA 改写掉 22–52pp，对象词替换主因，80–96% 为规划级 Far-GT；LIBERO-MOR（arXiv:2611.28867）：扰动后 39.7–62.7%，干扰指令使 OpenVLA-OFT 0.4%；UniBot 数据每任务仅 5 改写，训练随机抽一句 | E1（数据口径审计+槽位/候选晶格+子目标对齐）；D1′ 指令条件查询 |
| H3 无 F/T 接触/相位缺失：物理属性弱编码且不驱动动作 | Do VLAs Understand...（arXiv:2610.06078）：质量/易碎/形变/摩擦线性可解码性弱于语义属性，几乎不改动作；Phenomenology（arXiv:2610.20840）：接触在 MolmoBot VLM 层 24 可解码 91.3%/AUC 0.954，但相位在停顿下不可靠 | E3a 接触探针 → D2′；D2′ 位置包络/退让；B1′ 进度监控 |
| H4 长程进度漂移、无运行期监控 | Progress Probes P²（arXiv:2610.31613）用线性探针做失败监控，与 VLM 监督器相当且无需失败数据；进度可从预训练主干线性读出（arXiv:2608.13474）；ProbeAct（arXiv:2606.09740）探针恢复 +4.5pt（69.6→74.1） | E3a/B1′ 运行期 stall 检测；E3b/B9 诊断；C1″ 账本 |
| H5 扰动/恢复与服务稳定性：chunk 不可撤回、N 端口并发、时延/动作统计被记录 | README §5–§6；EVA-Client（arXiv:2607.02646）时间戳对齐/best-effort；ROS2 QoS 实验（doi:10.1109/infoteh68759.2026.11477650）尾延迟/jitter 比可靠投递更伤控制 | E2b 服务生命周期/截止期预算；C2″；D2′ chunk 边界恢复 |

> 说明：以上论文多为 LIBERO/π0.5/OpenVLA/MolmoBot 或工业平台实验，**不是 UniBot 结果**；本轮把它们当假设生成器，全部需要 V8–V12 的本地/官方数据验证。

## 0.3 接口给了哪些自由度，哪些是硬约束（含本轮新增）

| 接口项 | 机制 | 对 E1/E2/E3 与主线的影响 |
|---|---|---|
| `control_space` | `joint` 或 `ee` 二选一，metadata 固定 | `ee` 便于跨任务与位置包络（D2′ 直接读 EE 目标-实测残差）；`joint` 更利于关节限位/接触打磨；同一轮不能切换 |
| `observation.language` | 单字符串、episode 内不变、无时间轴、必须 `[0]` | E1 的入口；无法做逐帧语音/VAD；只能做句级规范化、槽位、晶格与子目标对齐；评测实际传哪版句子是 R11 |
| `obs_delta_indices` | 键决定发送哪些观测，值决定叠帧偏移 | D1′ 只需低频关键帧；D2′ 要 `[-2,0]` 以上算速度/残差；E3 探针的离线特征提取必须用与在线一致的叠帧配置 |
| `image_resize` | 评测端预缩放 | 头部/腕部分别降采样；透明小物/插头/试管需保留腕部近景精度；分辨率扫描与 p99/成功率联合选型 |
| `action_chunk_size` | metadata 固定 `T_a`；评测端顺序执行完再调用 | 不能中途撤动作；E3 的接触/进度探针均在 chunk 边界读取；探针触发的测试/退让/重观察写进下一 chunk |
| 共享键 `pivot` / 夹爪 | 双臂模式都必须返回左右夹爪与 7 维 pivot；夹爪开度可读 | 夹爪指令-实测开度差仍是 D2′ 位置代理的一部分；pivot 可配合姿态/撤离，但 base 行为待 R8 |
| 无 F/T / 触觉 / 电流 | 接口无力和触觉通道 | **D2′ 核心约束**；E3a 接触探针只是从模型隐状态读出的代理，不能宣称真实力控 |
| 图像历史/帧偏移 | 叠帧历史不足用第一帧补齐 | E3 探针/进度监控可按 chunk 历史算 Δ；离线数据有 30Hz timestamp，在线无逐帧 timestamp，只能按步偏移 |
| N 端口与多机 | 8765 起连续 N 端口；可多机/共享后端；须逐端口隔离且对外可达 | E2b 生命周期与资源隔离；共享后端要并发安全；N 具体值待官方公布（README 以 N=3 举例） |
| 可信度记录 | 记录每步响应时延、波动、动作统计规律，可能展示 | C2″ 以 p50/p95/p99、抖动、动作离群率为约束；E3 steering/微搜索须平滑、有界 |
| 返回格式/依赖 | policy 类暴露 `metadata`/`get_action`/`reset`；每步返回 `meta.token`；参考依赖仅 `numpy/msgpack/websockets/Pillow` | 不注入 ROS2/DDS 运行时（避免依赖与尾延迟）；E2 只借 tf2/QoS 概念；规则前端与探针不做额外大模型调用 |

## 0.4 真实 32 任务与 8 簇（标注本轮相关性）

| 簇 | 数量 | 任务（HF 仓库名后缀） | 主导技能 | 本轮相关性 |
|---|---:|---|---|---|
| 插入/连接 | 4 | PlugCharger, PlugInEthernet, DisconnectEthernet, Unlock | 6-DoF 对齐、接触、微调 | E3a 接触探针最高优先；E2 腕部近景外参；D2′ 包络/退让 |
| 堆叠 | 2 | StackBowls, PaperCupStacking | 放置稳定、双臂协同、语义次序 | E1 序数/次序子目标；D2′ 缓放/抬离；E3a 进度监控 |
| 排列/整理 | 9 | ArrangePlates, ArrangeTestTubes, ColorArrangement, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, PlacePhotoFrame, SpellRobot | 类别/属性排序、长程规划、细长物体 | E1 数量/属性/约束槽位（如 first socket、by category、spell robot）；E3a 进度/stall；D1′ 多实例角色 |
| 收纳/抓放 | 7 | StoreCups, StoreEarphones, StorePaddle, PickOutBatteries, FruitCollection, FruitSorting, ToolboxStorage | 抓取多样性、容器约束、属性分组 | E1 候选晶格/对象消歧；D1′ 未见物体/缺席；D2′ 轻放 |
| 包装/装填 | 3 | PackDoll, PackBag, PackPhone | 多阶段放置、袋/盒形变、空间关系 | E1 多子目标单调对齐；E2 腕部 3D 用于形变容器；B1′ 阶段谓词 |
| 变形/悬挂 | 3 | FoldTowel, ZipUp, HangCup | 双手形变、拉链接触、挂钩对齐 | E3a 接触探针（拉链/抓握）；D2′ 渐进相对位姿/重夹；E2 腕部局部验证 |
| 倒注/液体 | 2 | PourOutMedicine, SyringeWaterTransfer | 透明/反光、倾倒、双手配合 | E1 子目标（unscrew→pour）；D1′ 透明部件；D2′ 接触/滑脱代理；E3a 接触/进度 |
| 动态/剥离 | 2 | ConveyorSorting, RemovePinnedNote | 传送带时变、剥离、扰动恢复 | E3a 进度监控与 chunk 边界恢复；D2′ 接触/速度突变；D1′ 时变/缺席 |
| 合计 | **32** | 与 HF collection 一致；不含占位 “Open Pill Bottle” | — | — |

来源：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （2026-12-25 检索）。指令变体证据来自抽样 8 任务 `meta/tasks.parquet`；全量 32 任务审计列为 V8 P0。

## 0.5 v4 清单：决策总表

| ID | 决策 | 一句话 | 主要依据 |
|---|---|---|---|
| E1 ★ | 新增·并入 D1′/B1′/C1″ | 指令噪声信道前端：拆 `@` 变体、规则规范化、实体/槽位抽取、候选晶格、子目标单调对齐 | 每任务 5 改写；官方 loader 随机拆句 vs 回放脚本传原串；LIBERO-Para/LIBERO-MOR/Rephrase Before You Act |
| E2 ◐ | 新增·并入 C1″/C2″ | 时序 TFG（带不确定度）+ 腕/头外参离线自标定 + 服务生命周期/截止期预算；不引入 ROS2 运行时 | 数据缺腕外参；UNICALIB G1 eye-to-hand 未验证；EgoRoC/ROS2SmolVLA/EVA-Client/QoS 实验 |
| E3 ★ | 新增·并入 D2′/B1′/D1′/E3b | 共享骨干线性探针（接触/进度/可供性）+ 受控响应性/校准 + 反事实诊断 + 理由账本 + 可选 steering（V12） | 线性 observers ~1% 开销；P² 进度监控；接触 LDA 91.3%/AUC .954；ProbeAct +4.5pt；affordance steering +~10pp OOD（均代理证据） |
| D1 ★ | 保留·升级 D1′ | 角色/可供性/缺席检测：指令槽位驱动查询 + 共享骨干探针/头优先 + ER-1 仅离线教师；输出证据与不确定度给 C1″ | 迭代 3 + E1/E3a；透明/反光/小物痛点未变 |
| D2 ★ | 保留·升级 D2′ | 位置型柔顺包络 + chunk 边界单边退让；接触相优先用 E3a 接触探针，位置残差代理作校准回退/冲突保守 | 迭代 3 最大风险是位置代理误判；E3a 提供内部证据 |
| D3 ○ | 降级·归档待触发 | 云边陈旧语义 token 暂不做；仅当本地 N 端口 p99 不达标且 R1/R10 明确允许跨机时重启 | 规则/隐私/实测均无证据；E2b 先解决本地服务；减少在线分支 |
| C1 ★ | 保留·升级 C1″ | 持久 3D 对象账本：角色槽 + E1 指令候选消歧 + E2 TFG 不确定度 + E3 探针证据 + 冲突门 | POT-VLA + 本赛四相机/本体；腕部证据看标定置信度 |
| B2 ★ | 保留 B2′ | ee 意图 → IK/腰部/限位/速度/碰撞投影；统一承载包络、退让、重抓与探针触发 SafeReobserve | 接口原生 ee；G1 冗余关节；chunk 不可中断 |
| C2 ★ | 保留·升级 C2″ | 反应预算 + 服务生命周期/有界队列/截止期降级顺序 + 探针监控；单机本地优先 | 官方记录时延/波动/动作统计；E2b/E3a；D3 归档 |
| B1 ◐ | 保留·升级 B1′ | 进度头 + 几何谓词 + 子目标单调对齐 + 进度探针运行期监控（chunk 边界恢复触发器） | 迭代 3 B1 + E1/E3a；仍不直接计分 |
| B9 ◐ | 升级·并入 E3b | 符号化失败归因 + 反事实诊断（ISS/NMR、错误指令探针）+ 决策理由账本 | 可解释性工具；与 C3 无帧日志一致 |
| B3 ○ | 保留·修剪 | 只做诊断触发的定向增广（位置/遮挡/干扰物/指令改写/受控接触硬负样本）；不做全场景合成 | E3b 找捷径再增广 |
| B6 ○ | 归档·待触发 | 世界模型仅离线反事实增广；无证据/资源前不投入 | 在线成本高、误差→动作误差；本轮进一步修剪 |
| C3 ⊘ | 保留·合规约束 | 原始帧零留存、不出主机、默认禁外网；理由账本仅符号/匿名槽位；人类只留掩码 | 与 E3b/探针一致；隐私非提分项 |
| B5 ⊘ | 归档·待 R1 | 多 adapter/MoE 合规未知 | 单模型边界未定 |
| B4/B7 | 并入 C1″ | 干扰恢复只在 chunk 边界；角色槽 + 缺席/遮挡证据 | chunk 不可撤回 |
| B8/B10 | 并入 C2″ | 快慢系统与 chunk 长度统一为反应预算 | 官方固定 chunk 与时延记录 |

**v4 活跃项**：E1、E3、D1、D2、C1、B2、C2、B1、B9（9 项）；**工程条件**：E2；**约束**：C3；**离线/归档**：B3、B6、B5、D3；B4/B7 并入 C1″，B8/B10 并入 C2″。相对 v3：新增 3 项且全部并入既有链路；D3 与 B6 归档，B3 降为诊断触发，B5 仍归档。

## 0.6 新增工作包详述

### E1 ★ 指令噪声信道前端与子目标单调对齐（并入 D1′/B1′/C1″）

- **动机与缺口**：
  1. 官方数据每任务 5 个改写以 `@` 拼在 `meta/tasks.parquet` 一行里；官方 `unifolm-wla` dataloader 第 515 行训练时 `random.choice(...split("@"))`，而仓库本地回放示例把 `sample["task"]` 原串直接传给 server。评测端到底给哪一版（五选一、原串还是新改写/typo）未写明（R11）。如果我们的 fine-tune/评测配置与官方口径不一致，会人为制造分布外输入。
  2. VLA 对指令改写极其敏感：LIBERO-Para 7 个模型掉 22–52pp，对象词替换是主因，80–96% 失败发生在规划层（arXiv:2603.28301）；LIBERO-MOR 含 typo/ASR-like corruption、歧义与干扰指令，扰动下掉到 39.7–62.7%，干扰指令让 OpenVLA-OFT 只剩 0.4%（arXiv:2611.28867）。UniBot 的 32 任务指令是唯一 task 文本线索（除场景外），官方只给 5 改写，未见得覆盖评测扰动/未见物品命名。
  3. 指令里包含大量**可结构化**的任务约束：序数（“first socket”）、数量（试管/字母块）、排序/分组（“by category”“right rack”）、动作序列（“unscrew cap”→“pour medicine”）、修饰（“neatly”）。当前端到端 VLA 把这些压缩进一个文本 embedding，浪费了可用于 D1 查询、C1 角色先验和 B1 进度的结构化信号。
- **与现有方案差异**：
  - 不训新 LLM、不在线调外部模型：用**规则+小词典**（32 任务 ×5 变体自动构建同义词/动词表）+ 可选的冻结文本编码，规则解析器不算第二个大模型（对 R1 友好）。
  - 不是只做「改写鲁棒」：还输出槽位（目标/目的地/数量/序数/约束）、候选绑定晶格，并把「不确定」交给 C1 视觉证据消歧，避免一次性错误 grounding。
  - 不是再训一个规划器：子目标只把指令分成有序段（如 unscrew→pour、pick→sort），用回合日志自动标定阶段边界，供 B1′ 的单调对齐与进度监控使用。
  - 参考 Rephrase Before You Act 的「部署时规则改写」思路，但先校验它是否适用于已在 5 改写上训练过的 WLA；若无增益则只保留审计与槽位，不做在线改写。
- **技术路径**：
  1. **数据口径审计（P0）**：全量 32 任务读 `meta/tasks.parquet`，确认每任务 `@` 分段数、是否有空段/重复、句长与动词/对象词分布；读官方 dataloader/回放脚本确认训练随机句 vs 评测传参方式。为本地 fine-tune 写 `split_paraphrases(task)`：训练每个 episode 随机抽样一句（与官方一致），或做多句集成/规范化；**绝不**把 `@` 拼接串当自然语言直接喂采样模型。
  2. **规则前端**：
     - 若 `observation.language` 含 `@`：先拆成候选集合并保留原串；
     - 轻量词法/正则 + 同义词表（由 5 变体对齐得到）抽取：动作类 \(v\in\{\text{pick/place/insert/unscrew/pour/fold/zip/sort/spell/...}\}\)、对象/部件词、目的地（“rack/box/case/container/right side…”）、数量/序数（“first/three/… ”）、约束（“by category/neatly/right/…”）、以及**未登录名词 span 原样保留**（open-vocab，不在词表内就作为待 grounding 的实体查询）；
     - 生成候选任务规范 \(s_m\) 与置信度 \(\pi_m\)；当规则无法唯一解析时保留 top-2 绑定。
  3. **候选晶格 + 视觉消歧**：把候选对象/目的地指称交给 D1′ 做角色/可供性检测（指令条件 query）；用 C1″ 账本已有槽位与检测一致性计算后验 \(P(b\mid\mathcal O_{1:t},\tilde l)\)；仅在置信度和 top1-top2 间隔达标时提交绑定，否则保留多候选并优先安排腕部/头部近景验证；单实例任务可直接用唯一检测锁定。
  4. **规则改写（可选但先测）**：只改动词/模板（如统一为训练集中最常见的动词），**不改未登录对象名词**；输出规范化句 \(l^c\) 或直接保留原句给 WLA（由 V8 在官方 5 变体与合成改写上 A/B 决定策略）。
  5. **子目标单调对齐**：按动词/标点/“and/then”把指令切为有序子目标 \(g_1..g_M\)（通用模板+任务槽位）；用训练回合的夹爪事件、物体位移、阶段弱标签自动标定每段边界；训练轻量单调对齐头（Viterbi/CTC 式状态机）或直接用 B1′ 规则状态机；推理时对齐状态只能前进不能跳级，除非谓词满足。进度探针（E3a）与 E1 对齐结果做一致性检查：探针停滞而状态机认为已完成 → 触发 chunk 边界验证。
  6. **评测与降级**：若 parse 失败或未见语言，回退到原始指令字符串并让 D1′/C1″ 以视觉为主，不因解析失败中断；在线改写若导致冻结/微调 WLA 在官方 5 变体掉点，则关闭改写只保留口径审计、槽位查询与子目标对齐的离线标注。
- **可行性/资源**：纯 CPU、规则与脚本，2–4 人日；不需要额外 GPU 或外部 API。全量任务表、同义词表、槽位 schema 均可离线生成；如 R1 允许，可加一个共享文本编码器/小分类头（优先直接用 WLA 自带文本编码，不加载第二个模型）。
- **落地步骤**：P0 数据口径审计与修复 → P1 槽位/候选解析器 + 单元测试（5 变体可互指同一任务实例、未知物体保留、`@` 兼容）→ P2 合成 ASR-like 噪声/改写评测集 → P3 接入 D1′ 指令条件查询与 C1″ 消歧 → P4 可选改写/V8 A/B → P5 接入 B1′ 单调对齐与 E3 进度监控。
- **风险与止损**：① 官方评测可能恰好使用 5 变体且 WLA 已鲁棒，则规则改写无增益甚至因移出训练分布而掉点；止损：V8 官方 5 变体掉 >1pt 即关闭在线改写，仅留审计/槽位。② 未见物体名或中文/多语言指令解析失败；止损：保留未登录 span 原样、回退原句、不硬改对象词。③ 候选晶格增加检测查询与延迟；止损：默认只用 top-1，只有低置信时保留 top-2，且限制在 chunk 边界。④ 规则覆盖面有限；止损：只用它生成先验，不作为唯一状态源。

### E2 ◐ 时序变换图、外参自标定与服务预算（并入 C1″/C2″）

- **动机与缺口**：
  1. C1″ 的 3D 账本与 D1′ 的腕部局部验证都依赖相机几何。数据 `meta/info.json` 只有头部双目 K/畸变/R/T 与腕相机内参，**没有 wrist-to-EE 外参**；UNICALIB 虽支持 G1 腕部 eye-in-hand，但 G1 eye-to-hand 尚未真机验证。腕相机没有外参，就无法把腕部近景的透明/反光小物证据可靠融合到 base 系。
  2. 官方在线观测没有逐帧时间戳，只有 `obs_delta_indices` 的步偏移；但训练数据有 30Hz `timestamp` 与全量 FK/EE。离线能用丰富数据自标定，在线只需按固定步距传播，这是「离线标定 + 在线图查询」的合适分工。
  3. 提交依赖只有轻量 Python 包；引入 ROS2/DDS 到每步关键路径会增加依赖、调度不确定性、容器复杂度，且不能改变评测端的执行时钟（回合制同步调用）。因此 ROS2 的价值是 **tf2 的时间索引变换树 + 生命周期/QoS 概念**，不是运行时中间件。
- **与现有方案差异**：
  - 不是「装 ROS2 跑策略」；不添加任何运行时依赖，只实现一个轻量 TFG 与校准产物（JSON/NPZ）。
  - 不是假设相机外参已知：把外参作为可从 33k 回合自标定/验证的参数，带协方差；验证不过就降级为 2D 腕部证据。EgoRoC（CVPR 2026）证明腕部图像对+动作可在无 CAD/标定工具下学习手眼校准；这里采用「AX=XB 几何基线 + 学习精修（可选）」而非一上来就训大模块。
  - 服务侧不是把 p99 交给云端或更多副本：像 ROS2 QoS 四足实验与 EVA-Client 所示，先做有界缓冲、时间对齐、best-effort 丢弃、固定降级顺序与逐端口隔离，成本低且直接降低尾延迟/抖动。
- **技术路径**：
  - **E2a TFG（C1″ 用）**：
    1. 列帧：base、torso/pivot、左右臂、左右 EE、左右夹爪、头左/右相机、左右腕相机、对象槽（只存估计，不存原始帧）。
    2. 收集已知边：EE pose 来自状态；头部 stereo 内参/外参来自 `meta/info.json`；臂 FK 用 URDF/数据关节状态；head→base 与 wrist→EE 先用 URDF/UNICALIB 作为初值或标注为未知。
    3. 离线自标定：在训练回合中取腕相机静止背景特征/已知物体角点，结合 EE FK 构造 AX=XB 或多帧重投影优化 \(T^{\mathrm{wrist}}_{\mathrm{EE}}\)；可加 EgoRoC 式动作条件精修；用自助法/留出回合估协方差。head→base 同理用 EE 投影/静态场景匹配验证。
    4. 在线 TFG：按 `obs_delta_indices` 步偏移更新各帧变换，计算对象槽/EE 在 base 系的均值与协方差；C1″ 按协方差加权融合头部 stereo 与腕部 2D 射线/局部深度；若腕外参未过验证，只把腕部裁剪图送 D1′/验证器，不参与 3D 融合。
    5. 冲突门：相机间投影不一致或协方差过大 → 触发 chunk 边界重观察，不直接改动作。
  - **E2b 服务生命周期/截止期预算（C2″ 用）**：
    1. 每端口状态机：init→ready→reset→active→degraded→error；reset 清历史/账本/探针缓存；端口之间不得共享可变状态（共享推理后端也必须按请求携带 port_id/副本状态）。
    2. 请求预算：按 p99 目标设 \(B_{\mathrm{lat}}\)；固定降级顺序（例：策略前向必需 → 安全投影/格式校验必需 → 进度探针 → 接触探针 → D1 检测 → 可选 steering）；每阶段记录耗时进环形缓冲，仅输出聚合指标，不落帧。
    3. 并发与排队：有界队列、只保留最新请求（若出现重试/重复调用）、批处理设上限避免尾延迟；共享后端用线程/进程隔离或按端口分区，禁止全局锁串行化。
    4. 启动预热（模型/探针/检测头）与每端口独立进程或显式状态隔离；mock N=3 并发压测（可用仓库 `PolicyService` 客户端改造）测 p50/p95/p99、抖动、降级率与跨端口泄漏。
    5. 可选离线工具：用 tf2/rviz/rosbag2 或 mcap 做回放可视化只在开发环境，不进入提交依赖。
- **可行性/资源**：离线标定需要相机特征匹配/优化（OpenCV/Scipy 即可，CPU/单卡）；TFG 为轻量数学；服务治理为 Python 工程。约 1–2 人周。需要数据中的 UE/关节历史与腕图；若静态特征不足，标定可能失败（止损为 2D）。
- **落地步骤**：P0 数据几何审计与帧命名映射（R8）→ P1 腕/头外参离线标定与留出验证 → P2 TFG 接入 C1″ 3D 账本（先离线重放）→ P3 服务生命周期/降级/遥测实现 → P4 N=3 mock 并发 p99 与泄漏测试 → P5 与 E3a/D1′ 联调（探针/D1 在预算内按序运行）。
- **风险与止损**：① 训练回合中腕部运动不足/静态背景纹理弱，手眼标定病态；止损：只在验证误差达标时用于 3D，否则腕部只做 2D 局部验证。② head→base 外参也缺失（R8）；止损：先按头部 stereo 相机系做 3D，到 base 的变换标定失败时用立体相对几何+EE 映射兜底，不推到在线关键路径。③ 运行时增加 TFG/探针/检测使 p99 上升；止损：按固定顺序降级，p99 变差优先剪掉低价值可选模块。④ 过度工程设计；止损：TFG 与服务治理各不超过数百行核心代码，先离线验证收益再上线。

### E3 ★ 共享骨干概念探针、反事实诊断与理由账本（并入 D2′/B1′/D1′/E3b）

- **动机与缺口**：
  1. D2′ 的接触相目前靠位置残差、夹爪开度差、速度突变、物体位移等手工代理；上一轮最大风险就是这些代理可能把 VLA 动作误差/夹爪空程/摩擦/重力误判为接触，导致误退让或该退让时不退。
  2. 公开证据表明 VLA 隐状态里有可线性读出的任务相关量：线性 observers 可读状态/动作相关信息并以约 1% 推理开销因果转向（arXiv:2603.05487）；进度信号在预训练主干即可线性解码、可跨任务、可作无标签 OOD 检测（arXiv:2608.13474），线性探针监视器与 VLM 监督器相当或更好且不需失败数据（arXiv:2610.31613）；ProbeAct 用探针引导无训练恢复使 OpenVLA-OFT 在 LIBERO-plus +4.5pt（arXiv:2606.09740）；MolmoBot VLM 第 24 层接触状态 LDA 91.3%/AUC 0.954，但相位在停顿下不可靠（arXiv:2610.20840）；affordance cost 线性探针 R² 0.893/0.916，探针方向激活扰动让 LIBERO-Pro 位置 OOD 成功率 +~10pp（arXiv:2612.35018）。这些都不是 UniBot/WLA-1.0 结果，但足以支持在开放权重的 WLA-1.0 上做同型实验。
  3. WLA-1.0 是 6B 开放权重（Apache-2.0），PyTorch 代码公开，可在不增加独立模型的情况下挂线性探针——对 R1「单模型」边界最友好，且线性头只增加极小的矩阵乘。
  4. 解释性还能反过来指导研究：Not All Features 的跨任务激活注入（99.6%）与绝对坐标绑定、SAE 特征中记忆 vs 通用、物理属性弱编码、自然准确率掩盖受控响应性等，都说明「训练/监控指标好看」不等于「真的按目标/接触行动」。需要反事实诊断来找出模型依赖的捷径，再决定 B3 增广和 E1/E2 投入。
- **与现有方案差异**：
  - 不把 SAE 放在线（高开销、单特征干预粗、强干预可 destabilize 真机；arXiv:2605.17204）；只用低维线性探针（必要时小型 MLP）读取部署模型自己的隐状态。
  - 不额外训练一个「接触检测器」或「进度模型」走独立大模型：探针直接挂在 WLA 内部层（VLM 残差/动作专家），共享已经发生的 forward，不增加第二个网络，最符合单模型与低延迟约束。
  - 不只做离线解释报告：探针输出是 D2′ 接触相、B1′ 进度监控、C1″ 门控的运行时证据；E3b 理由账本用于 B9 失败归因与 C2″ 降级审计。
  - 不做无条件 steering：X12 只作为通过 V10 后的可选高风险分支，先测受控响应性与动作平滑，再决定是否启用。
- **技术路径**：
  - **E3a 探针（V10）**：
    1. **抽取口径**：在训练数据上按 chunk 触发帧（stride=`T_a`，与官方离线回放脚本一致）抽取 WLA-1.0 隐状态；输入配置（图像历史、state、语言版本）必须与在线一致；按任务/场景分层抽样（避免只抽容易任务），episode 级划分 train/val/test 防泄漏。
    2. **扫描站点**：VLM 残差流各层 + 动作专家隐层；小规模先扫层找最佳层，再在留出任务上验证；固定 `T_a` 与调用模式，确保在线可复用。
    3. **探针目标**：
       - **接触 \(c_t\in\{0,1\}\)**：弱标签来自夹爪闭合事件、物体随夹爪运动/插入深度、速度突变等离线轨迹；人工抽审小批关键帧校验；训练 logistic/LDA 线性探针并校准；同时与 D2′ 残差代理比较 AUC/校准/受控响应。
       - **进度 \(\zeta_t\in[0,1]\)**：用 P² 配方 \(\zeta_t=1-t/T\)（成功轨迹）自动标注，无需失败数据；也可用 E1 子目标阶段标签做更语义化的进度；输出给 B1′。
       - **可供性成本 \(q_t\)（可选）**：用 D1/离线几何在 3D 工作区构造 affordance cost 场，在当前 EE 位置查值作标签，拟合线性探针；用于 OOD 位置监控与可选的探针方向 steering（V12）。
       - 角色/可见性（可选）：探针能否读目标是否在视野/左右侧；若线性不可读，不用于控制，只作诊断。
    4. **校准与受控响应性**：温度/等渗校准；不只看 held-out 准确率，还要做受控配对测试（同一机器人姿态/场景下真接触 vs 非接触、目标挪动 vs 未动、正确 vs 错误指令、遮挡目标前后），要求输出方向正确、响应幅度显著；这是对 arXiv:2609.34684 警告的直接回应。若自然轨迹准确率 0.9 但受控响应接近 0，则视为「时间/上下文代理」并否决。
    5. **在线融合与降级**：接触探针、D2′ 位置残差、夹爪/物体代理三者做校准后融合（或晚期投票）；冲突时按保守策略（不硬顶、降速/小退让/重观察）；探针失效/延迟超预算/未过验证则自动回退残差代理；探针输出经门控只用于 chunk 边界决策，不直接替代 VLA 动作。
  - **E3b 反事实诊断与理由账本（V11）**：
    1. 离线对成功/失败回合做：目标区域/背景区域遮挡或替换的 ISS/NMR；正确指令 vs 替换指令的动作差异与成功率差异（错误指令探针）；必要时对接触/进度探针做受控状态干预（用数据中的相似状态配对或离线重渲染，不在真机做侵入实验）。
    2. 输出每簇的「依赖画像」：依赖目标/依赖背景/依赖指令/依赖时间/物理属性弱利用；据此定向增广或改前端（例如若语言依赖极低且未见物体失败高，优先 D1′/C1″ 而非继续改指令；若进度探针在工作但策略不改动作，优先恢复/门控而非 steering）。
    3. 在线**理由账本**：每 chunk 只记符号向量 \(r_t\)（候选绑定后验、接触探针/残差、进度探针/对齐阶段、门控/降级决定、回退原因、token 是否存在——D3 归档后恒为本地）；无原始帧、无视频、无人物图像（C3）；用于事后复盘、把失败归因写入 B9 的符号标签、以及审计 p99/降级是否由高价值模块占用。
  - **E3c 可选 steering（V12，默认关闭）**：
    1. 仅在 V10 通过且 affordance/progress 探针受控响应性达标后尝试；选择使 affordance cost 降低的探针方向，注入幅度做离线扫描（小幅度、单层、chunk 边界一次）。
    2. 离线检查动作平滑/离群率/任务成功不降；在线只在单任务不计分通道验证；若动作统计异常或任一任务掉 >2pt，删除。
    3. 不把进度 steering 当默认：arXiv:2608.13474 报告进度特征不可有意义 steering，说明「可读出 ≠ 可控制」，必须遵守证据。
- **可行性/资源**：WLA-1.0-Base 权重与训练/推理代码开放（Apache-2.0），可在 PyTorch 中前向 hook 取隐状态；单卡 24–48GB 可做推理抽样；离线抽 10–20 万 chunk 触发帧（或分层 1–2k 回合）约需数 GPU 天，线性拟合几分钟；线性探针推理开销极小（约 1% 量级，以实测为准）。标签来自官方数据，无需额外采集；可解释性诊断主要用离线数据与重放，不需要真机。
- **落地步骤**：P0 设计隐状态抽取脚本与输入口径校验 → P1 分层抽样 episode 抽特征与弱标签 → P2 扫层/站点训接触、进度、可供性探针并校准 → P3 受控响应性/跨任务/跨位置切片评估（不达标先修剪）→ P4 接触探针/进度探针接入 D2′/B1′/C2″ 离线 replay → P5 E3b ISS/NMR/错误指令探针与理由账本 → P6 单任务不计分通道 A/B（4 插入 + 2 倒注 + 2 变形/悬挂）→ P7 仅通过全部检验后考虑 V12 steering。
- **主要风险与止损**：① **探针可能只是时间/场景代理**：自然轨迹上准确率高但受控状态不响应（arXiv:2609.34684；MolmoBot 相位在停顿下不稳）；止损：受控响应性不达标或 AUC 未超过残差代理 0.05 则不上线，只保留进度离线监控。② **WLA 架构差异**：现有证据来自 π0.5/OpenVLA/MolmoBot，WLA-1.0 是 Qwen3-VL+MMDiT 动作专家，VLM 层未必编码接触、动作专家可能更相关；止损：层/站点扫描，全部不达标则 E3a 退回仅 E3b 诊断。③ **钩子与优化推理兼容**：TensorRT/FP8 部署可能不方便取隐状态；止损：用未量化/部分层导出，或改在训练/导出图加小头；若延迟超 2% 则不启用。④ **错误门控增加失败**：接触/进度误报触发不必要退让/重观察；止损：阈值保守、最小保持时间、只在 chunk 边界且需要至少两个证据源支持；离线先测误触发/成功率。⑤ **单模型/改模型合规（R1）**：线性探针是同一模型附加头，规则解析器不是学习模型；steering 改变内部激活是否仍算单模型需问清；止损：未确认前只做读探针，不做 steering。⑥ **伪标签偏差**：接触弱标签来自夹爪/轨迹，可能与真接触不一致；止损：人工抽审小批、与 D1/位置代理交叉验证，绝不宣称力控。

## 0.7 保留项升级/压缩

### D1′ 任务条件角色/可供性/缺席检测（并入 E1/E3a）

- **保留核心**：不是再训通用检测器；用回合日志自动生成角色（target/destination/support/distractor）、部件/可供性（grasp/insert/pour/pull/zip/handle/rim）、缺席/遮挡证据；ER-1 做离线教师，端侧小头或共享骨干辅助头在线输出「证据+不确定度」，交 C1″ 时序裁决；缺席与遮挡分离，单帧丢失只降可见度。初版公开证据与指标见迭代 3（AnomNOVIC、OVAL-Grasp、OpenAfford、ER-1 空间能力）。
- **本轮升级**：① 检测查询由 E1 的槽位/候选晶格驱动（对象词、数量、目的地、约束），低置信时同时查询多候选并配合腕部 E2 验证；② 在线形态优先「共享 WLA 视觉骨干上的多任务辅助头/线性探针」以规避 R1，独立小头作为 R1 允许时的备选；③ 接触/进度探针（E3a）作为额外证据输入 C1″，不只依赖 D1 检测；④ 检测目标加入「支持/占据」以服务暂停/恢复和 E2 几何。
- **风险/止损**：角色 F1 <0.7、缺席召回 <0.75 或在线 >30ms/关键帧则退回离线标签/角色先验；腕外参未验证则只用 2D 局部证据；指令解析失败回退原始文本与视觉为主。

### D2′ 位置型柔顺包络 + 接触探针（并入 E3a）

- **保留核心**：无 F/T，动作是绝对目标（EE 或关节）+夹爪+pivot，chunk 固定且不可撤回；柔顺 = chunk 级接触相估计 + 固定 chunk 内预置安全动作管（限速、微搜索/微摆/夹爪斜坡）+ chunk 边界单边退让/换角度/重抓/SafeReobserve；位置包络必须写入整段 chunk；动作平滑有界，避免高频锯齿/离群。
- **本轮升级**：接触相由两路证据组成——**E3a 接触探针（WLA 隐状态，经校准）优先**；位置代理 \(r_t=\|q^{\mathrm{cmd}}_{last}-q^{\mathrm{meas}}_t\|_\Sigma+\lambda_g|g^{\mathrm{cmd}}-g^{\mathrm{meas}}|+\lambda_v\|\Delta v^{ee}\|+\lambda_o\|\Delta p^{obj}\|\) 作离线标定回退；两者冲突时保守（不硬顶，下一 chunk 小退让/降速/重观察）；接触标签/阈值逐任务与逐臂标定；若探针不达标仅保留原代理。D2′ 不修复语义错对象（D1′/C1″ 负责）。
- **风险/止损**：与 E3a 共享风险；若位置代理离线 AUROC <0.75 且探针不达标，退化为「固定降速+安全退出+重抓模板」；退让过深拉脱已插入物 → 限制 \(\delta_{\max}\) 并在退让前用 C1″/进度确认未完成；微搜索触发动作异常 → 离线统计离群率、限制幅度/频率。

### C1″ 跨相机-本体持久 3D 对象账本（并入 E1/E2/E3）

- **保留核心**：按角色索引的持久对象账本 \(\mathcal M_t\)（target/destination/support/distractor），融合头部双目几何、双腕局部证据、本体 FK/EE/夹爪一致性与时序；遮挡/缺失保留槽并降权，不把「看不见」当「已完成」；冲突门在 chunk 边界触发安全重感知；POT-VLA 的 G1 真机证据（8 类任务 39/80→71/80，扰动 4/10→8/10）仍为依据。
- **本轮升级**：① 前端角色证据来自 D1′ 与 E1 候选晶格；候选未确定时保留 top-2 而非硬写角色；② 几何融合用 E2 TFG 的时变变换与协方差，腕相机仅在离线标定/验证通过后参与 3D，否则只做 2D 局部验证；③ 接触/进度探针（E3a）可作为冲突门/恢复触发证据（如指令说已完成但进度探针停滞、或接触探针与包络冲突）；④ 缺席判定仍要求连续多帧或腕部确认，单帧丢失只降可见度；⑤ 账本只存匿名对象槽/几何/置信度，不存原始帧。
- **风险/止损**：3D 中位误差 >5cm 或冲突门误触 >10% → 退化为 2.5D 角色槽+腕部局部验证；D1′ 指标未达 → C1″ 前期不用在线检测，仅用本体/几何；E1 解析不准则回退视觉为主。

### B2′ 解析运动学接地 + D2′ 位置柔顺（与 D2′ 同步）

- **保留核心**：默认 `control_space="ee"`；将策略双臂 6-DoF 目标经 IK/腰部零空间/限位/速度加速度/桌面与盒壁碰撞投影成安全命令；不可达/冲突时输出长度 `T_a` 的安全重观察 chunk（撤离/抬腕/保持/利用腰部）；输出前 NaN/Inf/幅度/连续性检查。
- **本轮升级**：`SafeReobserve` 同时服务接触冲突、进度停滞、候选消歧失败与 E2 几何冲突；安全投影器是唯一的动作出口，D2′ 包络、退让、重抓、探针触发都经过它；不新增并行分支。
- **风险/止损**：URDF/真机零位偏差、IK 局部解、腰部奇异、碰撞假设、控制器跟踪误差、夹爪空程；R8 实测前保守限速限幅；D2′ 失准则回退纯运动学接地。

### C2″ 低延迟反应栈与服务预算（并入 E2b/E3a）

- **保留核心**：最坏反应盲区 \(R_{\mathrm{worst}}=\tau_{\mathrm{infer}}+T_a\Delta t\)（数据 30Hz，`T_a=8/16` 对应 267/533ms + 推理时延；`T_a` 固定，候选 \{4,8,16\} 扫描）；优化观测预算、计算预算（TensorRT/量化/蒸馏/少步动作头/缓存）、服务预算（端口隔离、有界锁、共享后端批处理上限、预热、超时安全 chunk）、可信度检查（有限值、幅度、平滑、离群）。
- **本轮升级**：① 每端口生命周期状态机与逐端口状态隔离，reset 清理；② 截止期预算下的固定降级顺序（策略/安全投影必需 → 进度探针 → 接触探针 → D1 检测 → 可选 steering），每步记录分阶段时延到环形缓冲；③ N=3 并发压测（mock）作为 V9 P4 必做；④ D3 归档后不再预留慢路/token TTL，C2″ 单机本地优先；若本地 p99 实在不达标再看 D3 是否可重启（需 R1/R10 明确允许）。
- **风险/止损**：`T_a` 取舍（太小调用风暴/太大失去反应性）；量化/蒸馏掉点；共享批处理拖尾；降级导致检测/探针缺失 → 必须保证仅用策略/安全投影也能安全运行；动作统计异常 → 检查探针门控与包络幅度。

### B1′ 进度/阶段头 + 子目标单调对齐 + 进度探针监控（并入 E1/E3a）

- **保留核心**：轻量进度头/几何谓词（接近/对齐/接触代理解析/插入深度/抓持/位移/放置稳定/完成概率）只做离线 checkpoint/阈值、失败筛选与 C1″ 冲突门辅助，不做在线 best-of-N（得分点权重未知 R2）。
- **本轮升级**：① E1 提供有序子目标与单调状态机，减少「阶段回退/跳级」误判；② E3a 进度探针提供归一化进度估计与 stall 检测（\(s_t>\delta_\zeta\) 持续 m 个 chunk）；③ 监控结果只在 chunk 边界触发 B2′ SafeReobserve/退让/重抓/重新对准，不改变当前 chunk；④ 离线先测 Spearman/误报，达标才在线。无失败数据也能训练（P² 配方）；语义化进度可由回合事件标签增强。
- **风险/止损**：进度探针可能混入时间/episode 长度偏差；跨任务/跨位置切片差 → 只作监控不作硬门控；阈值保守；若误报 >5% 或 Spearman <0.7，退回仅离线分析。

### D3（归档）、B9/E3b、B3、B6、B5、C3 与合并项

- **D3 归档待触发**：此前条件性云边慢路（陈旧语义 token）本轮降为归档。原因：R1/R10/R9 无公开许可证据；N 端口可多机与共享后端已在本地支持；C2″/E2b 先解决服务端 p99；多机复杂度只应在本地 p99/显存确实不够且官方书面允许时重启。历史定义保留于迭代 3（496 之前的形式化 495 仍可查）。
- **B9 → E3b**：保留符号失败标签（未接触/抓错/滑落/遮挡/超时/IK 不可达/动作超限/人类干扰/检测缺席误判/接触相误判/退让无效/陈旧 token/输入输出异常），新增「探针误报/漏报/受控响应失败/理由账本降级」标签；只记事件不落帧；与理由账本同一数据流。
- **B3（低优先，诊断触发）**：背景/干扰物/光照/位置/遮挡增广保留，但改为按 E3b 的 ISS/NMR/错误指令探针结果定向构造硬负样本（如策略忽略目标只看背景→加强目标遮挡/背景替换配对；指令被忽略→不同指令同场景配对）；真实数据为主，增广约 20–30% 混合；不做全场景合成。
- **B6（归档）**：世界模型只作离线反事实增广（物体被挪动/遮挡/滑动）；无证据/资源前不投入；WMA-0-Dual/Base 虽开放，不进在线关键路径。
- **B5（归档）**：多 adapter/MoE 合规未知；E3a 探针与规则解析器先按「单模型+规则」处理，若 R1 允许再考虑共享 backbone 多任务头。
- **C3（合规约束）**：原始帧零留存、不出主机、默认禁外网；跨进程只传匿名对象槽/探针标量/压缩 token；人在画面只留运动/占据掩码；评测观测不进入训练；每端口 reset 清状态；理由账本仅符号。隐私非排行榜得分项，但 E3b/D3 若做必须先过 C3。
- **B4/B7** 并入 C1″（干扰恢复只在 chunk 边界；角色槽+缺席/遮挡证据）；**B8/B10** 并入 C2″（快慢/反应预算统一）。

## 0.8 形式化补充（496–502）

**496 · 指令噪声信道与候选解析**
\[
V_T=\{l_{T,1},\dots,l_{T,5}\},\quad
l\sim\mathrm{Unif}(V_T),\quad
q_\omega(\tilde l)=\{(s_m,\pi_m)\}_{m=1}^{M},
\]
\[
s_m=(v_m,o_m^{\mathrm{tgt}},o_m^{\mathrm{dst}},n_m,r_m).
\]
其中 \(\tilde l\) 为在线单字符串；若含 `@` 先拆分为候选集合并保留原串；规则规范化 \(C_R\) 只改动词/同义词/模板，**保留未登录名词原样**；\(\pi_m\) 为解析置信度，低置信回退原始串/冻结文本编码。目标是把训练随机句、评测单句、拼接串与未见改写统一到一个可验证口径（R11）。

**497 · 视觉消歧与延迟提交**
\[
P(b\mid\mathcal O_{1:t},\tilde l)\ \propto\ P(b\mid\tilde l)\prod_{k}L_k(b;\mathcal O_{1:t}),\qquad
\text{commit iff }\max_b P>\tau_{\mathrm{commit}}\ \text{and}\ \Delta_{\mathrm{top1,top2}}>\Delta.
\]
\(L_k\) 来自 D1′ 角色/可供性证据、C1″ 账本一致性与腕部局部验证（E2 TFG 仅在标定通过后给 3D 权重）。未提交前保留 top-2 候选，向 D1′ 发多候选查询或安排腕部验证；禁止单凭语言先验写死角色。

**498 · 子目标单调对齐与进度监控**
\[
g_1,\dots,g_M,\quad a_t\in\{1,\dots,M\},\quad a_t-a_{t-1}\in\{0,1\},
\]
\[
s_t=\hat\zeta_t-\Big(1-\frac{t}{\hat T_{g_{a_t},\mathrm{nom}}}\Big),\qquad
\text{stall if } s_t>\delta_\zeta \text{ for } m \text{ chunks}.
\]
对齐状态只在完成谓词 \(P_{g}\) 成立或探针进度越过阈值时前进；回合日志的夹爪事件/物体位移/阶段弱标签监督离线对齐器；stall 只在 chunk 边界触发 B2′ SafeReobserve/退让/重抓，不改当前 chunk。

**499 · 带不确定度的时序变换图（TFG）**
\[
\mathcal F=\{\mathrm{base},\mathrm{torso},\mathrm{arm}_{L/R},\mathrm{EE}_{L/R},\mathrm{grip}_{L/R},\mathrm{head}_{L/R},\mathrm{wrist}_{L/R},\mathrm{obj}_k\},
\]
\[
T_{ab}(t)\in SE(3),\ \Sigma_{ab}(t);\qquad
\hat X=\arg\min_X\sum_{(i,j)}\rho\Big(\big\|\pi\big(K,T^{\mathrm{ext}}_iX^{-1}P_j\big)-u_{j,i}\big\|\Big).
\]
\(X\) 为 wrist-to-EE 外参初值由 AX=XB/多帧重投影+可选学习精修得到；自助法/留出回合估协方差；离线验证不通过时 C1″ 对腕部仅用 2D 局部裁剪，不做 3D 融合。在线无逐帧时间戳，按 `obs_delta_indices` 步偏移传播并保留不确定性。

**500 · 服务生命周期与截止期预算**
\[
q\in\{\mathrm{init},\mathrm{ready},\mathrm{reset},\mathrm{active},\mathrm{degraded},\mathrm{error}\},
\]
\[
\max_{S\subseteq\mathcal S}\ \mathbb E[U(S)]\quad
\text{s.t.}\quad
\operatorname{p99}\big(\tau_{\mathrm{total}}(S)\big)\le B_{\mathrm{lat}},\ 
\text{fixed degradation order, safe fallback chunk always returned}.
\]
\(\mathcal S=\{\text{策略前向},\text{安全投影},\text{进度探针},\text{接触探针},\text{D1 检测},\text{可选 steering}\}\)；端口间状态隔离，队列有界，过期观测只保留最新，遥测只进环形缓冲且不含原始帧。

**501 · 线性概念探针与受控响应性**
\[
\hat y_t=W_{\ell,s}h_t^{(\ell,s)}+b_{\ell,s},\qquad
y\in\{\text{contact }c_t,\ \text{progress }\zeta_t,\ \text{affordance cost }q_t\},
\]
\[
\Delta_{\mathrm{resp}}=\mathbb E\big[\hat y(\mathrm{state}_1)-\hat y(\mathrm{state}_0)\big]
\quad\text{on controlled pairs (contact/no-contact, target moved/not, correct/wrong instruction)}.
\]
探针在 chunk 触发帧的 WLA 隐状态上拟合；层/站点按留出任务选择；温度/等渗校准；自然轨迹准确率必须与受控响应性、校准误差同时过关，否则视为上下文代理并否决；接触探针未过线时 D2′ 退回位置残差代理。

**502 · 反事实诊断与理由账本**
\[
\mathrm{ISS}(R)=\mathbb E\big\|\pi(o)-\pi(o_{\setminus R})\big\|,\qquad
\mathrm{NMR}=\frac{\sum_{R\in\mathrm{nuisance}}\mathrm{ISS}(R)}{\sum_R\mathrm{ISS}(R)},
\]
\[
d_{\mathrm{lang}}=\mathbb E\big\|\pi(o,l_{\mathrm{correct}})-\pi(o,l_{\mathrm{swap}})\big\|,\qquad
r_t=\big(\text{候选后验},\hat c_t,\hat\zeta_t,\hat q_t,\text{门控/降级/回退原因}\big).
\]
ISS/NMR 与错误指令探针用于找出背景/时间/词面捷径并指导 B3 定向增广；理由账本只含符号向量，不落原始帧/视频/人物图像（C3），同步 B9 失败标签与 C2″ 降级审计。

本轮联合目标延续 495 的约束形式（成功率/步骤分、p99、动作离群、接触误退、C3/R1/R2 合规），新增 E3a 受控响应性约束与 E1 口径一致性；主押注 \(\arg\max=\mathrm{E3a}\times\mathrm{D2'}\times\mathrm{E1}\)，单点押 E3a 接触探针。

## 0.9 最小闭环伪代码（v4）

```python
import os
import numpy as np


class UnibotPolicy:
    T = 8  # 候选 4/8/16，结合 V4/R5/R8 实测

    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.frontend = InstructionFrontEnd()          # E1: @拆分/规则解析/槽位/子目标
        self.tfg = TemporalTransformGraph()            # E2a: 时变变换+不确定度（离线标定产物）
        self.ledger = ObjectLedger(tfg=self.tfg)       # C1''
        self.edge = WLAEdgePolicy(return_hidden=True)  # WLA-1.0 策略，暴露隐状态供探针
        self.probes = ConceptProbeBundle(calibrated=True)  # E3a: 线性接触/进度/可供性头
        self.detector = RoleAffordanceHead()           # D1': 共享骨干头优先，独立头备选
        self.contact = ContactPhaseEstimator(probes=self.probes)  # D2': 探针优先+残差回退
        self.kin = KinematicsAndCompliance()           # B2': 安全投影/退让/重观察
        self.governor = ServiceLifecycleGovernor(deadline_ms=...)  # E2b/C2''
        self.rationale = SymbolicRationaleBuffer()     # E3b: 只存符号，无原始帧
        self.port_id = os.environ.get("UNIBOT_PORT_ID", "0")

    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [-2, 0],
                "observation.images.cam_right_high": [-2, 0],
                "observation.images.cam_left_wrist": [-2, 0],
                "observation.images.cam_right_wrist": [-2, 0],
                "observation.state.left_arm": [-2, 0],
                "observation.state.right_arm": [-2, 0],
                "observation.state.left_ee_pose_gripper_base": [-2, 0],
                "observation.state.right_ee_pose_gripper_base": [-2, 0],
                "observation.state.left_gripper": [-2, 0],
                "observation.state.right_gripper": [-2, 0],
                "observation.state.lower_body": [-2, 0],
            },
            "image_resize": {},  # 按 V4/V5 选型；先保持原生分辨率
            "action_chunk_size": self.T,
            "token": self.token,
        }

    def get_action(self, obs):
        plan = self.governor.begin_request(self.port_id)
        spec = self.frontend(obs["observation.language"])  # 候选/槽位/子目标

        # 只有预算允许才运行可选模块；必需模块是策略前向+安全投影
        edge_out = self.edge.predict(obs, spec, return_hidden=plan.use_probes)
        probe_out = self.probes(edge_out.hidden) if plan.use_probes else None

        det = (
            self.detector(obs, spec, prev=self.ledger.prev)
            if plan.use_detector or not spec.is_confident
            else None
        )
        tfg_state = self.tfg.update(obs)  # 外参未过验证时腕部不参与3D
        state = self.ledger.update(obs, det, spec, tfg_state, probe_out)

        contact = self.contact.estimate(obs, probe_out, state, self.kin.last_cmd)
        stall = self.probes.stall(probe_out, state, spec) if probe_out else False
        needs_reobserve = (
            stall
            or self.kin.needs_reobserve(state, contact)
            or self.probes.contact_conflict(probe_out, contact)
        )

        if needs_reobserve:
            traj = self.kin.safe_reobserve(obs, state, self.T)
        else:
            nominal = self.edge.chunk(edge_out, spec, self.T)
            traj = self.kin.compliance_envelope(nominal, obs, state, contact, self.T)
        traj = self.kin.project_and_validate(traj, obs, self.T)

        self.rationale.record(
            port=self.port_id,
            spec_conf=spec.confidence,
            contact_probe=probe_out.contact if probe_out else None,
            progress_probe=probe_out.progress if probe_out else None,
            phase=contact.phase,
            reobserve=needs_reobserve,
            degrade=plan.degraded,
        )
        return self.kin.pack(traj, self.token)

    def reset(self):
        self.frontend.reset_episode()
        self.ledger.reset()
        self.tfg.reset_episode()
        self.contact.reset()
        self.edge.reset_cache()
        self.probes.reset_episode()
        self.governor.reset_port(self.port_id)
        self.rationale.flush(self.port_id)
```

说明：① 每端口独立进程或显式隔离状态，禁止共享账本/隐藏状态/缓存；② `obs_delta_indices` 可按 V4/V5 扫描调整，图像历史与离线探针特征提取口径一致；③ `edge_out.hidden` 只从同一次 forward 取，不增加第二次模型调用；探针未通过 V10 时 `use_probes=False`，`contact` 回退残差代理；④ `D1` 检测在预算不足时只保留低置信/歧义轮次运行，默认用共享头；⑤ `safe_reobserve` 与 `compliance_envelope` 都在 chunk 级塑形，退让只在下一 chunk 生效；⑥ 理由账本只存符号；原始帧在返回后丢弃，不落盘；⑦ 若 E2 腕外参认证失败，`tfg` 只让头部 stereo 参与 3D，腕部仅 2D 裁剪证据；⑧ 任何非有限值/超限/编码失败都返回预置安全 chunk 或保持姿态，且仍带 `meta.token`。

## 0.10 实验与验收

### 上一轮 V1–V7 的保留与更新

| 编号 | 状态 | 本轮更新后的验收/剪枝 |
|---|---|---|
| V1 D1 角色/可供性/缺席 | 保留并升级 D1′ | 角色 F1 ≥0.8、部件 top-1 ≥0.8、缺席召回 ≥0.8 且误报 ≤5%、在线 ≤30ms/关键帧；新增指令条件查询/多候选；若共享主干头可行优先共享头，否则独立小头（看 R1） |
| V2 D1 闭环 | 保留 | 遮挡/挪走/干扰物/透明物切片至少 2 类提升 ≥5pt 或失败率显著降；无任务回退 >2pt；「误判消失」≤5% |
| V3 D2 残差代理离线 | 保留为基线 | 残差/开度/速度阶段弱标签接触 AUROC ≥0.8（若 <0.75 仅作回退）；新增 E3a 探针必须与它对比 |
| V4 D2 闭环 | 保留并升级 | 4 插入 + 2 倒注 + 2 变形/悬挂 A/B；D2′ vs 基线，≥3pt 均值或 ≥10pt 两任务；误退 ≤10%；无动作异常；现在接触相可由探针+残差融合 |
| V5′ 本地服务 p99/并发 | 替代原 D3 云边测试 | 单机 N=3 mock 并发：p50/p95/p99、抖动、降级率、跨端口状态隔离；p99 不劣于基线、无泄漏；阈值待 R5/R8 校准 |
| V6 陈旧 token | 随 D3 归档 | 不再做；若未来重启 D3 再按原设计验证 |
| V7 隐私/规则审计 | 保留 | 原始帧落盘 0、默认外网 0、跨端口泄漏 0；理由账本无原始帧；探针/规则解析器/steering 合规性列入 R1 |

### 本轮新增 V8–V12

| 编号 | 验证问题 | 设计 | 队内通过线（初始，待数据/R5/R8 校准） | 失败时剪枝 |
|---|---|---|---|---|
| V8 | E1 数据口径与指令前端是否有效 | P0 全量 32 任务 `tasks.parquet` 审计 `@` 分段；对比官方 loader（随机单句）与回放脚本（原串）；P1 槽位/候选解析在留出改写与合成 ASR-like 噪声（同义替换、typo、从句重排、干扰指令）测槽位 F1/任务指认；P2 可选规则改写在官方 5 变体上测不改坏；P3 多候选消歧用 C1″ replay 测错绑定率 | 32/32 任务可解析且分段数明确；槽位 F1 ≥0.9、未登录对象名保留率 100%；合成分词类噪声槽位 F1 掉 ≤10pt；规则改写相对原句在官方 5 变体不降 >1pt、留出改写/噪声上 ≥+3pt 或规划分叉减少；候选晶格错绑定/规划分叉显著降 | 改写掉点 → 关闭在线改写，只留审计+槽位/单调对齐；未知词处理差 → 原始句回退；候选查询导致 p99 超 → 默认 top-1，仅低置信 top-2 |
| V9 | E2 TFG/外参标定与服务预算是否成立 | P0 取 URDF/头部双目 R/T；用训练回合静态背景特征+EE FK 做 wrist-to-EE/head-to-base 自标定（AX=XB + 多帧重投影，留出回合）；P1 TFG 接入 C1″ replay 看冲突门误触；P2 N=3 并发 mock p99/隔离；P3 与探针/D1 共用预算的降级顺序 | 留出回合腕部重投影中位误差 <5px 且 3D 误差 <1.5cm（初值，按数据尺度复核）；头部 stereo base 系一致性达标；C1 冲突门误触 ≤10%；p99/抖动不劣化；跨端口状态泄漏 0；标定失败时腕部仅 2D 不影响主线 | 腕标定失败 → C1″ 腕部只作 2D 局部验证/不融合；head→base 也失败 → 立体相对几何兜底；TFG 延迟/复杂度超 → 离线用、在线只保留静态外参；服务治理拖尾 → 剪可选探针/D1 保策略与安全投影 |
| V10 | E3a 接触/进度/可供性探针能否读出具因果/可校准的控制证据 | 按 chunk 触发帧抽取 WLA-1.0 隐状态（分层任务/场景，episode 级划分）；弱标签+人工抽审；扫层/站点训 linear/LDA；温度/等渗校准；受控配对响应性（真实/非接触、目标挪/不挪、正确/错误指令、遮挡），跨任务/位置/物体切片；与 D2′ 残差代理比较 | 接触 AUC ≥0.85 且比残差代理高 ≥0.05；校准 ECE ≤0.05；受控配对方向正确且概率差 ≥0.3；进度 Spearman ≥0.7、stall OOD AUROC ≥0.75；可供性成本 R² ≥0.7（可选）；探针总推理开销 ≤2% p99；跨任务不崩（最差簇仍 >0.75 AUC） | 接触探针不达标 → D2′ 仅用残差代理；进度探针不达标 → B1′ 只离线；可供性不达标 → 不做 V12；所有探针不达标 → E3a 仅保留 E3b 离线诊断；开销超 → 共享层/导出头优化或关闭 |
| V11 | E3b 诊断与理由账本是否有用、探针门控是否改善恢复 | 对 100–200 个成功/失败回合做 ISS/NMR、错误指令探针、接触/进度受控探针；产出每簇依赖画像与定向增广建议；离线 replay 中比较「有/无探针 stall+冲突门控」的恢复成功率/误触发；检查理由账本完整性与隐私 | 诊断能区分至少 2 类失败机制并指导至少 1 项增广/修复；探针门控误触发 ≤5%，在失败切片上带来 ≥3pt 恢复成功率提升（或减少 ≥20% 无效推进）；理由账本 100% 可回溯且 0 原始帧；不拖尾 | 诊断与失败无相关 → 只保留离线报告/理由账本，不做运行期门控；误触发 >5% → 提高阈值/增加证据源或关掉门控；账本开销/隐私风险 → 只记事件计数不上内容 |
| V12 | （可选高风险）探针方向 steering 是否值得 | 仅在 V10 通过后：选 affordance/进度最佳层方向，离线扫描小幅度单层注入，检查动作平滑/离群/成功率；再单任务不计分通道 A/B；不碰进度 steering 除非有反证 | 离线成功不降且动作离群率不升；在线单任务成功率不降、动作统计正常；只作有限幅度、chunk 边界；0 合规风险 | 任何任务掉 >2pt、动作异常/离群、p99 变差、R1 不明确 → 删除 steering，仅保留读取探针 |

观测提示：V8 纯离线；V9 大部分离线+mock 服务；V10/V11 离线+replay；V11 的门控 A/B 与 V4/V12 真机部分依赖 R4 单任务不计分通道；未获真机前所有结论标注外推限制，不得把离线指标当闭环成绩。

## 0.11 信息缺口（R1–R11）

| 编号 | 未知项 | 为什么影响方案 | 取证方式 |
|---|---|---|---|
| R1 | 单模型/多模型边界：提交是否允许额外检测/控制模块、多个检查点、LoRA/adapter、外部/团队外模型；共享骨干线性探针/规则解析器/隐状态 steering 是否都算一个模型；ER-1 离线教师与第三方数据是否允许 | 决定 D1′ 独立头还是共享头、E3a 探针/steering 与 E1 规则前端是否合规、E2 是否可另载标定网络 | 官方规则手册原文+报名/开发者群书面答复留档 |
| R2 | 官方得分点与权重：成功率/步骤分/泛化轴权重/时延与可信度是否计分；任务级 vs 簇级 | 决定 B1′ 是否转正、E1/E3 优化顺序、C2″ p99 预算 | 登录后评测细则、FAQ、challenges 页动态内容 |
| R3 | 数据与模型许可/使用范围：UniBot Apache-2.0；WLA/ER Apache-2.0；WMA 等模型是否允许用于训练/提交；是否允许外部数据集/伪标签 | 决定 ER-1 离线教师、WLA 初始化、额外数据能否合入 | HF 模型卡、GitHub LICENSE、官方咨询 |
| R4 | 单任务不计分 debug 已确认存在；但可预约次数/频率、是否给反馈/视频、是否可重测、并发 N 具体值未知 | 决定 V8–V12 真机 A/B 的样本量与迭代节奏 | `profile.html` 排期表（需账号）+官方通知 |
| R5 | 交互可信度：时延/波动/动作统计的具体计算方式与阈值、是否展示/计分；探针/退让/steering 是否会被视为动作异常 | 决定 C2″ 目标（均值 vs p99）、E3 门控/steering 幅度上限 | README 后续版本+官方说明 |
| R6 | 未见物品/场景清单、5 类泛化操作定义、人为干扰协议、语言指令是否随泛化轴变化 | 决定 D1′ 开放词表/缺席切片、B3 增广、C1″ 先验 | 官方手册/数据卡更新 |
| R7 | 真实排行榜/头部成绩公开时间、是否带方法说明 | 决定竞品判断能否从论文代理升级为真实反馈 | 排行榜页/官网公告 |
| R8 | 控制与标定细节：`cam_*` 与数据集相机映射；评测控制频率、chunk 执行时钟、reset 语义；EE/关节目标是否绝对/增量；底层跟踪控制器与限位；pivot/base 行为；head→base 与 wrist→EE 外参如何提供/是否允许自标定 | 直接决定 C1″ 3D 融合、C2″ T_a 数值、D2′ 残差阈值与退让、E2 标定产物能否用 | 单任务通道实测+官方技术答疑+本地自标定验证 |
| R9 | 隐私/合规：评测观测能否落盘/缓存 token、是否允许外网/第三方 API、官方录像与留存用途、日志审查；理由账本/探针隐状态是否可缓存 | 决定 C3 与 E3b/E2 的边界 | 官方隐私/参赛条款+书面咨询 |
| R10 | 部署网络拓扑：评测端与提交服务的网络位置、是否允许同 LAN/多机/互联网、RTT/抖动/带宽上限、跨机 token 传输；N 端口数量与资源配额 | 决定 D3 是否可重启、共享后端/多机布局与 p99 目标 | 官方 FAQ/README 后续/实测 |
| **R11** | **指令评测口径**：评测 `observation.language` 用 5 个改写中的哪一个、是否可能给 `@` 拼接串、是否按场景/回合随机、是否有未见改写/typo/翻译；训练 episode 如何绑定改写；WLA 微调应如何呈现指令 | 直接决定 E1 的规范化/改写策略与 WLA fine-tune 数据管线；`@` 错配会让训练与评测输入分布不一致 | 官方数据卡/训练代码/评测端实测单任务通道；当前证据：tasks.parquet 5 段拼接、dataloader 随机拆一句、本地回放脚本传原串 |

## 0.12 来源清单（均于 2026-12-25 检索/复核）

**官方赛事与接口**
- https://unibot.unitree.com/
- https://unibot.unitree.com/challenges.html
- https://unibot.unitree.com/profile.html （本轮确认双评测模式与账号申请方式）
- https://unibot.unitree.com/leaderboard.html （Coming Soon）
- https://unibot.unitree.com/runs.html （本轮抓取 522；快照仍为占位）
- https://github.com/unitreerobotics/unibot_submission （README.md / README.zh.md；最近提交 2026-08-21）
- https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py
- https://github.com/unitreerobotics/unibot_submission/blob/main/example/run_server.py

**数据、官方模型与代码**
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/stats.json
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/resolve/main/meta/tasks.parquet （5 段 `@` 改写；抽样的 8 任务同）
- https://github.com/unitreerobotics/unifolm-wla
- https://github.com/unitreerobotics/unifolm-wla/blob/main/unifolm_wla/dataloader/multi_source_dataset/single_source_dataset.py#L515 （`random.choice(...split("@"))`）
- https://github.com/unitreerobotics/unifolm-wla/blob/main/model_server/eval_local_episode_wbc_msgpack_server_only.py （本地回放传原始 task 字段）
- https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml
- https://huggingface.co/unitreerobotics/UnifoLM-ER-1
- https://github.com/unitreerobotics/uni_calib
- https://www.withplayground.ai/leaderboard/models/unifolm-wla-1-0 （第三方代理评测，沿用上一轮）

**指令鲁棒性 / 语言接地**
- https://arxiv.org/abs/2603.28301 （LIBERO-Para）
- https://arxiv.org/abs/2611.28867 （LIBERO-MOR，含 typo/ASR-like corruption、干扰指令）
- https://arxiv.org/abs/2610.10526 （Rephrase Before You Act，部署时规则改写）
- https://arxiv.org/abs/2610.19438 （Paraphrase Consensus Is Not Self-Consistency）
- https://arxiv.org/abs/2608.02497 （Grounded Semantic Re-Binding）

**可解释性 / 探针 / 反事实诊断**
- https://arxiv.org/abs/2603.05487 （Observing and Controlling Features in VLA，线性 observers ~1% 开销）
- https://arxiv.org/abs/2610.31613 （Progress Probes P²，运行期监控）
- https://arxiv.org/abs/2608.13474 （Decoding Task Progress from VLA Representations）
- https://arxiv.org/abs/2606.09740 （ProbeAct，探针引导恢复）
- https://arxiv.org/abs/2612.35018 （Observing and Steering Affordance，位置 OOD）
- https://arxiv.org/abs/2610.20840 （A Phenomenology of Neural Geometry：接触 91.3%/AUC .954、相位不稳）
- https://arxiv.org/abs/2609.34684 （自然预测准确率掩盖弱受控响应性）
- https://arxiv.org/abs/2605.00321 （Embodied Interpretability：ISS/NMR）
- https://arxiv.org/abs/2603.19233 （Not All Features Are Created Equal：视觉通路/坐标绑定）
- https://arxiv.org/abs/2603.19183 （SAE 特征：记忆 vs 通用）
- https://arxiv.org/abs/2605.17204 （Event-Grounded SAE：强干预不稳）
- https://arxiv.org/abs/2610.06078 （物理属性弱编码/不驱动动作）
- https://aclanthology.org/2026.emnlp-main.2076.pdf （VLA-Trace，行为探针/语义跟随有限）

**ROS2 / 部署 / 标定**
- https://docs.ros.org/en/humble/Tutorials/Intermediate/Tf2/Tf2-Main.html （tf2 树/时间旅行概念）
- https://docs.ros.org/en/humble/Concepts/Intermediate/About-Quality-of-Service-Settings.html （QoS 概念）
- https://arxiv.org/abs/2607.02646 （EVA-Client：ROS2 后端、时间戳对齐、陈旧缓冲、推理策略）
- https://arxiv.org/abs/2608.23320 （ROS2SmolVLA：ros2_control、边缘-工作站分离）
- https://arxiv.org/abs/2602.14255 （Latency-Aware Framework：时间戳排程、100–500ms 延迟）
- https://doi.org/10.1109/infoteh68759.2026.11477650 （ROS2 QoS 四足控制：尾延迟/抖动）
- https://doi.org/10.1109/icra57385.2026.11697598 （Stream-to-Act：ROS2 token streaming，仅生态参考）
- https://openaccess.thecvf.com/content/CVPR2026/papers/Feng_EgoRoC_Towards_Egocentric_Robotic_Control_via_Task-Agnostic_Visual_Alignment_CVPR_2026_paper.pdf （EgoRoC：腕部在线手眼校准）
- https://arxiv.org/abs/2608.07553 （ROS2+tf2 时间对齐自监督视觉操作，仅辅助参考）

**上一轮保留的目标检测/柔顺/云边/隐私证据（沿用迭代 3，检索日期 2026-12-25）**
- 检测与缺席/可供性：https://arxiv.org/abs/2606.26829 、https://arxiv.org/abs/2511.20841 、https://arxiv.org/abs/2603.07866 、https://arxiv.org/abs/2603.17647 、https://arxiv.org/abs/2607.18016
- 柔顺与接触：https://arxiv.org/abs/2609.23614 、https://arxiv.org/abs/2601.14874 、https://arxiv.org/abs/2601.15541 、https://arxiv.org/abs/2606.00515 、https://arxiv.org/abs/2609.05832 、https://arxiv.org/abs/2609.18497 、https://arxiv.org/abs/2606.15516 、https://arxiv.org/abs/2512.14689
- 云边（现已归档 D3 参考）：https://arxiv.org/abs/2603.20711 、https://arxiv.org/abs/2603.07949 、https://arxiv.org/abs/2612.00984 、https://arxiv.org/abs/2608.00569 、https://arxiv.org/abs/2609.07838
- 隐私合规：https://arxiv.org/abs/2612.15873 、https://proceedings.mlr.press/v306/fan26k.html 、https://openaccess.thecvf.com/content/ICCV2025/papers/Miao_FedVLA_Federated_Vision-Language-Action_Learning_with_Dual_Gating_Mixture-of-Experts_for_Robotic_ICCV_2025_paper.pdf
- 双目/视角融合（C1″ 参考）：https://roboticsconference.org/2026/program/papers/88/ 、https://arxiv.org/abs/2605.09989 、https://arxiv.org/abs/2608.17453

## 0.13 本轮总结

**一句话押注**：以 **E3a 共享骨干线性概念探针（接触优先、进度次之）** 为主押注，把 **D2′** 从不可靠的位置残差接触代理升级为「探针+残差双通道」，用 **B1′** 的单调子目标对齐与进度监控在 chunk 边界触发恢复；**E1** 作为低成本必做的数据口径审计/指令槽位前端，**E2** 作为腕部几何与 p99 的工程前提，**D3/B6 归档、B3 降为诊断触发**。

**最大风险**：探针可能只学到时间/场景上下文而非因果接触与进度（自然轨迹准确率高但受控响应性弱），若 WLA-1.0 隐状态不满足 V10，主押注会退回残差代理与离线诊断，需严格按剪枝线执行。
