<!-- ARTIFACT:START -->
# 产物区 · R4 UniBot-V1 方案 v4 · 新循环 · 第 1 轮（2026-12-20）· 灵感词：**桌面操作 / ROS2 / 开源生态**

> 继承：上一循环 R3 的 GRACE v3、C0–C13、PV-A/B/C 原型栈。本轮新增 **C13′（长度感知 MiX-32）** 与 **C14–C18**；**作废**基于占位榜单的竞品数值/共享缺口推论；**结案** A13；新增 A14–A18。检索日期：**2026-12-20**。

## 0. 结论先行

1. **榜单/运行页当前是占位，不是真实评测。** 实时页面显示 “Coming Soon”；详情页搜索快照出现 “Placeholder video”；搜索索引的 8 模型 20.5–29.7% 表是预览占位，不能当真实天花板。旧“oracle 33.96% / 共享缺口 / 没人强”结论全部作废，竞品只保留开源系统设计教训。
2. **数据账本（HF 32 个 `G1_Dex1_*` 数据集）：** 33,276 episodes、18,282,246 frames、169.28h @30fps；任务平均时长 6.22–37.57s（6.04×），帧数 194,564–1,199,136（6.16×）。A13 的 55h vs 169h 张力解除。
3. **C13 必须修订：** 任务级不是伪问题；帧级采样下长任务梯度占比是短任务的 6.16×。改为 **episode-uniform 默认 / $q_i\propto F_i^{-\tau}$ / 长度分层 batch / 每任务 loss 归一**；保留 m_t、b_φ、r_rec。
4. **免费监督：** 每任务 5 条同义改写（`@` 连接，训练必须拆分）、校正双目头相机、完整 EE/joint/pivot、Dex1 夹爪统计。**主押注：C15 任务结构引擎 TSE（C15a 相位/抓放点 + C15b 指令/任务 grounding）**；**第二押注 C14 桌面立体几何（A14 门控）**；**先落地 C16 飞行记录器**；C17 运动学盾；C18 Unitree 开源栈底座。
5. **长时域：** `T_a=16`（0.533s）；HangCup 约 12 块、ToolboxStorage 约 70 块；若每块 95% 成功，短/超长任务约 54% vs 2.8%。相位结构、长度条件视域、恢复机制是核心。
6. **两个工程坑：** `task` 字符串是 5 条释义用 `@` 拼接（评测是单句）；挑战数据是 LeRobot v3.0，UnifoLM-VLA 训练栈是旧版 LeRobot 口径，需格式桥接。
7. **接口安全：** `action.pivot` 的 height 不能用 0；安全默认取数据中位（约 0.70）+ 当前/中位 waist；夹爪按数据实际范围（HangCup 最大约 4.5，而非 README 机械范围 5.5）；EE 模式有直接监督，但需 A16 实测。
8. **最大风险：** 占位榜单导致假对标；A14 双目映射未验；外部模型/数据合规未确认；7B 模型延迟/显存；C15a 自动标注在透明/变形物体上失真。所有机制必须在 PV-C 真机日志中验证。
9. **一句话押注：** C15 TSE + C13′；先 C16 RFR 与 C0 安全默认，C18 作底座，C14 待 A14。

## 1. 检索核实（2026-12-20）

### 1.1 赛事、榜单与占位证据

| 检查项 | 结果 | 结论 |
|---|---|---|
| `https://unibot.unitree.com/` / 挑战页 / 排行榜 / 运行记录 | 静态页可读，但实时榜单/运行页显示 **“Coming Soon”**；动态 JSON 被 WAF 拦 | 当前无真实榜单 |
| `https://unibot.unitree.com/leaderboard_data.json`、`tasks_v2/hang_the_cup/info.json` | 直接 curl 返回 **HTTP 567** + 约 7.3KB 人机验证页（Tencent Cloud EdgeOne） | 不能抓取真实任务卡/榜单 |
| 搜索索引快照 | 出现 8 行预览分数：MolmoAct/DexHacker 29.7、WALLOSS 28.5、DreamZero 27.9、spirit 25.9、DM 23.5、PI 22.8、GigaBrain 22.6、gr00t 20.5；详情页有 “Placeholder video, to be replaced with the actual evaluation clip”；任务名 23 个，含 Open Pill Bottle/Stack Cups/Fruit Basket Collection/Pack the Doll，与 HF 32 任务集合不一致 | 预览表为占位，不可用于数值对标 |
| 挑战页说明 | 32 项桌面操作任务、32,000 演示、169 小时；账号申请/手册联系 `challenge_support@unitree.com`；个人页两种模式：计分多任务（32 任务进榜）/不计分单任务调试 | 任务与评测模式明确；规则细节仍待邮件 |
| A7（旧：预览榜为占位） | 当前实时页 Coming Soon + 详情占位视频 + 任务名不一致 | **维持/强化：按占位处理；旧数值结论作废** |

**对竞品的处理：** 不引用任何预览分数作为定量证据；仅保留公开开源系统的设计教训（例如 MolmoAct 的动作/深度 grounding、π0.5 的异构数据共训、GR00T 的快慢双系统），且均降级为“方向提示”。

### 1.2 提交接口（`unitreerobotics/unibot_submission`）

- 仓库 commit：`edd0a1c98630671db3375f9c2483d7870dbe031a`（2026-08-21，version 2，支持 observation-based frame-skipping stacking、test 端 image scaling、图像序列化改动）。
- `PolicyService`：websocket 服务，默认 N 端口；`metadata` 握手后 `reset()` + `get_action(obs)`；服务端主动推 frame-skipping 响应。
- `metadata` 关键字段：`control_space ∈ {joint, ee}`、`obs_delta_indices`（同时决定发送哪些 obs 键与叠帧）、`image_resize`、`action_chunk_size`、`token`。
- `get_action(obs)` 返回完整 `action_chunk_size` 的 chunk；执行端按顺序执行、遇异常/边界提前停止并重请求；**同步全块执行，推理期跨块 temporal ensembling 不可用**（继承 R3 推论）。
- 观测键：`observation.images.cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist`；`observation.state.left_arm / right_arm / left_ee_pose_gripper_base / right_ee_pose_gripper_base / left_gripper / right_gripper / lower_body`；`observation.language`。
- 动作键：
  - joint：左右臂各 7 + 左右夹爪各 1 + `action.pivot` 7；
  - ee：左右 EE pose 各 6（x,y,z,roll,pitch,yaw）+ 左右夹爪各 1 + `action.pivot` 7。
- 示例环境 `example_env.py` 提供 OBSERVATION_SPEC / JOINT_ACTION_SPEC / EE_ACTION_SPEC 与 `DEFAULT_LANGUAGE`；`policy/web_policy.py` 是接口实现参考。
- 图像默认 JPEG q95、subsampling=0；评测端可 resize；延迟/异常记录见 README §6。

### 1.3 数据集核验

- 集合：`https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`，32 个数据集，`lastUpdated=2026-09-11`。
- 每个数据集 `meta/info.json`：`codebase_version=v3.0`（LeRobot v3.0），`fps=30`，4 路相机；示例 HangCup：`total_episodes=1043`、`total_frames=194564`、`total_tasks=1`。
- 汇总 32 个 `info.json`：**33,276 episodes / 18,282,246 frames / 169.28h**。
- `meta/tasks.parquet`：32 个任务各 1 行，`task` 字段是 5 条同义改写用 `@` 连接；`task_index=0`；`total_tasks=1`。训练端需拆分 `@`。
- 相机：`observation.images.head_stereo_left/right`（rectified）、`wrist_left/right`；AV1、480×640×3、30fps。
- 状态/动作：见 §2.6；`observation.state.state_d435` 是固定 D435 位姿，`recomputed_ee_valid=1`；`state_torso`、`waist_state_joint` 也在数据中，但**评测接口不发送** `state_d435`/`state_torso`。
- README 的 Dex1 夹爪约定：机械范围 5.5–0.0（open→close）；HangCup 数据统计的实际命令范围见 §2.6。

### 1.4 开源生态核验

- **UnifoLM-VLA-0**（`unitreerobotics/unifolm-vla`）：7B Qwen2.5-VL；G1 实机数据约 340h、12 类任务；开放权重/训练/推理；强调 2D/3D spatial semantic 与 full dynamics prediction；仓库创建 2026-01-12、发布 2026-01-29。许可证与外部权重合规待核。
- **UnifoLM-WMA-0**（`unitreerobotics/unifolm-world-model-action`）：约 1,173 stars；世界模型/动作架构，Simulation Engine + Policy Enhancement 两种模式；开放 checkpoints；可作为 PV-B 的预训练世界模型候选。
- **UnifoLM-WBT V3.0**（HF blog，2026-12-17）：300+ 小时、25,760 episodes、213 tasks、8 scenes、200+ 物体、4 相机、Dex1、LeRobot v3.0；动作是 SMPL 参考，不是挑战的 joint/EE 动作；仅作表示/世界模型辅助预训练候选，外部数据合规未确认。
- **LeRobot**：v3.0 是挑战数据格式；UnifoLM-VLA 的依赖钉在旧 commit/v2.1 口径，issue #44 反映 v3 不兼容；需写 v3→训练格式桥。
- **感知/立体工具**：SAM2（20,387 stars）、DINOv2（13,645）、GroundingDINO（10,803）、Depth-Anything-V2（9,368）、RAFT-Stereo（1,153）均为开源可用；按需选择，不在线堆叠过多模型。
- **unitree_ros2**：CycloneDDS，DDS 与 ROS2 底层兼容；支持 G1/H1/H1-2；含 G1 低层控制/arm SDK 示例；提交协议仍是 websocket，ROS2 用于日志/运动学/离线回放而非替换接口。

## 2. 数据账本、A13 结案与 C13′

### 2.1 32 任务表（avg = frames / episodes / 30）

| 任务 | episodes | frames | avg (s) | 长度组 |
|---|---:|---:|---:|---|
| HangCup | 1,043 | 194,564 | 6.22 | <12s |
| StackBowls | 979 | 295,609 | 10.06 | <12s |
| OrganizeBookshelf | 1,027 | 316,651 | 10.28 | <12s |
| DisconnectEthernet | 1,025 | 323,878 | 10.53 | <12s |
| FruitSorting | 1,032 | 330,023 | 10.66 | <12s |
| FruitCollection | 1,050 | 340,701 | 10.82 | <12s |
| PlacePhotoFrame | 1,041 | 348,459 | 11.16 | <12s |
| ConveyorSorting | 1,049 | 383,721 | 12.19 | 12–20s |
| ColorArrangement | 1,533 | 625,771 | 13.61 | 12–20s |
| PaperCupStacking | 969 | 402,646 | 13.85 | 12–20s |
| ZipUp | 1,006 | 426,552 | 14.13 | 12–20s |
| Unlock | 970 | 420,522 | 14.45 | 12–20s |
| PackBag | 1,067 | 483,831 | 15.11 | 12–20s |
| PlugCharger | 1,022 | 463,451 | 15.12 | 12–20s |
| SyringeWaterTransfer | 1,034 | 474,353 | 15.29 | 12–20s |
| PickOutBatteries | 993 | 479,925 | 16.11 | 12–20s |
| PlugInEthernet | 1,009 | 496,037 | 16.39 | 12–20s |
| ArrangeTestTubes | 1,004 | 535,169 | 17.77 | 12–20s |
| RemovePinnedNote | 1,026 | 602,619 | 19.58 | 12–20s |
| PackDoll | 1,060 | 624,447 | 19.64 | 12–20s |
| StoreCups | 1,025 | 609,391 | 19.82 | 12–20s |
| OrganizePencilCase | 1,024 | 630,494 | 20.52 | 20–30s |
| ArrangePlates | 1,069 | 683,859 | 21.32 | 20–30s |
| PourOutMedicine | 979 | 640,970 | 21.82 | 20–30s |
| OrganizeStationery | 1,028 | 738,414 | 23.94 | 20–30s |
| StoreEarphones | 982 | 709,077 | 24.07 | 20–30s |
| OrganizeTools | 1,032 | 774,261 | 25.01 | 20–30s |
| FoldTowel | 1,053 | 814,363 | 25.78 | 20–30s |
| PackPhone | 1,016 | 888,914 | 29.16 | 20–30s |
| SpellRobot | 1,018 | 951,972 | 31.17 | >30s |
| StorePaddle | 1,047 | 1,072,466 | 34.14 | >30s |
| ToolboxStorage | 1,064 | 1,199,136 | 37.57 | >30s |
| **合计/范围** | **33,276** | **18,282,246** | **169.28h** | **1.58× eps / 6.16× frames** |

分组汇总：<12s：7 任务 / 7,197 eps / 2,149,885 frames / 19.91h；12–20s：14 / 14,767 / 7,028,435 / 65.08h；20–30s：8 / 8,183 / 5,880,352 / 54.45h；>30s：3 / 3,129 / 3,223,574 / 29.85h。

### 2.2 A13 结案与 C13 修订

- A13：`18,282,246 / 30 / 3600 = 169.28h`，与官方 169h 一致；**结案**。旧“55h vs 169h”张力删除。
- 旧 C13 的任务级权重 $q_i\propto n_i^\tau$ 以 episode 数为基；episode 数只差 1.58×，所以旧结论说“任务级是伪问题”。但帧级采样下实际曝光 $\propto q_i F_i$，而 $F_i$ 差 6.16×；长任务会主导梯度，与 32 任务宏平均指标错位。
- **C13′ 默认：**
  1. **episode-uniform**：$P(i,e)=1/(M n_i)$，$M=32$；episode 内时间均匀。与宏平均目标天然一致，作为默认。
  2. 若需帧级采样：$q_i = F_i^{-\tau}/\sum_j F_j^{-\tau}$；默认 $\tau=1$（任务曝光均匀），可试 $\tau=0.5$ 折中；不再用 $n_i$。
  3. **长度分层 batch**：按任务平均时长四分组，每批至少含短/中/长/超长各 1 个样本（或每 4 批轮转）。
  4. **每任务 loss 归一**：$L=\frac1M\sum_i \frac1{n_i}\sum_e \frac1{T_e}\sum_t \ell_{e,t}$；避免长任务帧数主导。
  5. 保留帧内 $m_t$（运动权重）、$b_\phi$（相位 boost，由 C15a 提供，失败则 1）、$r_{rec}$（C7 来源守门）。
- **长度感知视域**：对长任务增加更长 horizon 的辅助 loss 或使用 phase-conditioned horizon；推理仍用 `T_a=16`，但用 C15a 相位进度决定是否提前重规划。
- **验收**：E8 比较 episode-uniform vs 帧级 $F_i^{-1}$ vs 旧 $n_i^{0.5}$；报告按长度四分位的成功率/步骤分，不只看总体宏平均。

### 2.3 C13′ 伪代码

```python
# Offline index
for i in 1..M:
    F_i = sum_e frames(i,e); n_i = count_episodes(i)
    q_i = F_i**(-tau) / sum_j F_j**(-tau)   # tau=1 default for frame-level
    for e in D_i:
        for t in e:
            u_t = motion_intensity(t)
            m_t = alpha + (1-alpha) * rank_ep(u_t)
            phi_t = phase_from_C15a(t, fallback=1)
            b_t = clip((Tbar_i / phase_len(t))**gamma, 1, b_max)
            w_t = m_t * b_t
    build_alias(q_i, uniform_episode=True)   # default: episode-uniform
    assign_length_bucket(i)                  # short/medium/long/very_long
# Training
for step:
    if recovery_mix and rand() < r_rec: sample C7 recovery pair
    else: sample task by episode-uniform or length-stratified; sample t
    loss = (1/M) * sum_i mean_{e in batch_i} mean_t [weighted multi-horizon loss]
```

### 2.4 A14–A18（新增假设与最便宜证伪）

| ID | 假设 | 最便宜证伪 | 若真 | 若伪 |
|---|---|---|---|---|
| A14 | 评测 `cam_left_high/right_high` = 训练 `head_stereo_left/right`（校正双目） | 对首帧做视差/内参一致性检查 + PV-C 单任务 | C14 启用 | C14 退单目/2D，降 P2 |
| A15 | 评测 language 是训练 5 条释义之一或近义改写 | 任务分类器置信度 + PV-C 日志 | C15b 任务 embedding 可用 | 加 LLM 改写/属性解析，提高鲁棒性 |
| A16 | EE 模式动作语义与数据集 `ee_pose_gripper_base` 一致、评测端 IK 正常 | PV-C EE 单任务调试 | EE 优先 | joint 优先/回退 |
| A17 | 夹爪数据范围（0–4.5）/安全 pivot（height≈0.70）被评测端接受 | PV-A + PV-C 首提交 | 固化默认 | 调整范围/姿态 |
| A18 | UnifoLM 权重/外部数据（VLA-0/WMA-0/WBT V3）被允许且许可证兼容 | 邮件 + 规则文档 | C18 全量 | 只用官方 169h + 开源工具 |

继承 A1–A12；A7 维持“占位/弱先验”；A13 已解决。

### 2.5 接口语义与安全默认

- 夹爪：README 机械范围 5.5–0.0（open→close）；HangCup `stats.json`：`action.left_gripper` max≈4.5、mean≈4.46；`action.right_gripper` max≈4.5、mean≈2.34；`action.gripper_controls` 0–10。**命令范围先按数据（0–4.5）钳制，A17 再核**。
- pivot：7 维 `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`；HangCup：vx/vy/angle_z≈0，waist≈固定，height 0.654–0.740。**安全默认**：vx=vy=angle_z=0；waist 取 `observation.state.lower_body[-3:]` 或数据中位；height≈0.70（数据中位）；**绝不输出全零 pivot**。
- EE：`action.left_ee_pose_gripper_base` / `action.right_ee_pose_gripper_base` 6 维；数据集有监督；推理需校验范围/桌面高度。
- 观测限制：评测不发送 `state_d435`/`state_torso`；C14 的相机外参需从数据的固定/拟合关系估计，不可假设推理可用。
- 训练语言：`tasks.parquet` 的 `task` 是 5 条用 `@` 拼接；必须拆分并随机采样 1 条（或 5 条独立样本），否则训练/评测分布错位。

## 3. 新创新点 C14–C18

### 3.1 C15 · 桌面任务结构引擎 TSE（P0，主押注）

**目标：** 把 32 个任务的“时序相位 + 抓放点 + 指令结构”变成免费监督；不改变动作头与提交协议，作为训练/提示/监控的数据层。

#### C15a 相位/抓放点自动标注

- **输入：** 双路头相机/腕相机视频、EE 位姿、夹爪状态、动作、语言。
- **方法：**
  1. 用 GroundingDINO（语言提示）或 SAM2 首帧提示得到对象 mask，SAM2 视频跟踪；DINOv2 特征做对象身份/重识别。
  2. 由夹爪开合、EE 与对象 3D/2D 距离、对象位移检测事件；用 HMM/change-point 平滑出相位：approach → grasp → transport → place/insert → release → retreat（可按任务扩展）。
  3. 在 grasp/release 事件把 EE 投影到图像，得到抓取点/放置点热图弱标签。
  4. 关键帧（2–5fps）+ 事件边界标注；训练轻量时序头（DINOv2 特征 + EE/gripper）蒸馏到全帧，避免对 18M 帧全量跑 SAM2。
- **输出：** 每帧相位、对象 slot、抓放热图；任务级相位图/长度。
- **用途：** C13′ 的 $b_\phi$；C8 相位 prompt；C7 失败/恢复对（夹爪闭合但对象未动 → 失败 grasp；重试段 → 恢复对）；C4 边界监控进度。
- **验收：** 6 个 pilot 任务（覆盖长短/变形/插入/双手机制）人工抽检相位准确率 ≥85%，抓放点误差 ≤2cm（或按任务基线）；不达标只保留夹爪/EE 启发式标签。
- **风险/回退：** 透明/反光物体（试管、注射器、杯子）、遮挡、手部干扰、变形（毛巾/袋子）→ 多提示/多模型投票，失败回退到事件启发式；不把噪声标签用于硬约束。

#### C15b 指令结构化/任务 grounding

- **输入：** 每任务 5 条释义（拆分 `@`）+ 评测单句语言。
- **解析：** 任务 ID、对象/颜色/数量/顺序/目标/动作类型；用开源 LLM 或规则模板解析，先覆盖 32 个已知任务；训练任务分类器/对比嵌入（5 条释义留一验证）。
- **使用：** 评测时输出 task embedding + 属性 token，与视觉特征做 FiLM/cross-attention；C6 检索按任务过滤；C8 prompt 用属性/顺序；监控评测句是否接近训练释义（A15）。
- **验收：** 留一释义任务分类准确率 ≥95%；属性槽位 F1 ≥0.9（对 32 任务规则可验证）；PV-C 对比 raw language vs structured language。
- **风险/回退：** 过拟合 32 任务/评测出现全新措辞 → 保留 raw language 分支；低置信度时不用任务 embedding，退回语言模型直接编码。

#### C15 伪代码

```python
# Offline C15a
for task in pilot_tasks:
  for episode in task:
    prompts = parse_instruction(episode.language)      # from C15b
    masks = SAM2_track(head_stereo, prompts, keyframes)
    events = detect_gripper_and_ee_events(episode)
    phases = hmm_smooth(events, ee_motion, object_motion)
    grasp_pts = project(ee_at_grasp); place_pts = project(ee_at_release)
    save(phases, masks, grasp_pts, place_pts)

# C15b
paraphrases = split('@')                               # 5 per task
classifier = train_task_classifier(paraphrases)        # leave-one-out
attributes = parse_attributes(paraphrases)             # colors/order/counts

# Training/inference conditioning
task_emb = classifier(eval_language)                   # only if confidence > tau
attrs = parser(eval_language)
policy_input = concat(vlm_tokens, task_emb, attrs, phase_emb)
```

**与现有方案差异：** 不是“再加一个视觉编码器/动作头”，而是把任务结构变成**数据与条件信号**；与 C13′/C8/C7/C4 是同一套相位/任务标签的复用。**可行性最高**，因为 5 条释义与夹爪/EE 信号已在数据中；主要成本是离线标注与验证。

### 3.2 C14 · 桌面立体几何 TSG（P1，A14 门控）

- **动机：** 桌面操作需要度量 3D 位置、桌面平面、遮挡/人扰；训练集有 rectified 双目 + 腕相机 + D435 位姿；单目 2D VLA 对透明/反光/远近尺度弱。
- **方法：**
  1. A14 验证：对 `head_stereo_left/right` 做视差/一致性检查；评测 `cam_left_high/right_high` 若为同一对，直接用；否则用单目深度（Depth-Anything-V2）回退。
  2. RAFT-Stereo/深度网络 → 点云；RANSAC 拟合桌面平面；用 `state_d435` 统计/waist 状态估计相机到 base 的近似外参。
  3. GroundingDINO + SAM2 得到对象 mask，反投影得 3D 中心/尺寸；维护 base-frame 对象 slot 场景记忆（SAM2 跟踪 + 新对象检测）。
  4. 动作头增加 3D token/辅助重建（深度/平面/对象中心）；推理每 K=5 步更新几何，腕相机做近距抓取修正。
- **验收：** 桌面深度误差 <2cm（pilot 范围）；对象 slot 跟踪 ID 稳定；PV-C 消融（2D vs 2D+3D）有正增益才保留。
- **风险/回退：** A14 不成立、视差在透明/反光物体失真、相机运动/外参误差、延迟 → 回退单目/2D；不把几何当硬约束，只做辅助/条件。

### 3.3 C16 · ROS2/MCAP 飞行记录器 RFR（P0 基础设施，先落地）

- **目标：** 把每次远程 `get_action` 变成可回放数据；在榜单不可见时建立自己的评估/失败挖掘环。
- **实现：** 包住 `PolicyService`（不改 websocket 协议）；每次 `reset` 新建 episode 目录；异步写 MCAP（或 rosbag2）：
  - 元数据：时间、port、episode_id、task/language、模型/C15 版本、metadata；
  - 每步：obs 的 JPEG q90/哈希（或仅哈希+可选关键帧）、action chunk 全量、latency、pivot/gripper、C15 相位/置信度、C17 钳制记录；
  - 结果：无官方标签时用 C15 相位进度 + 规则自评（proxy success），有官方结果时回填。
- **验收：** P99 记录开销 <5ms；N=3 并发无串扰；MCAP 可回放；按 episode 可查失败相位。
- **风险：** 磁盘增长/并发写冲突/时钟 → 轮转、异步队列、JPEG 压缩/仅关键帧、统一单调时钟。

### 3.4 C17 · 运动学可行性盾 KFS（P1）

- **目标：** 防零分/灾难动作：关节限位、速度限幅、EE 不可达、桌面穿透、夹爪/pivot 越界。
- **实现：** G1 URDF + Pinocchio（或 ROS2/MuJoCo 离线验证）；对 joint chunk 做限位/限速与简化自碰撞；对 EE chunk 做 IK 可达性/桌面高度检查；pivot 做 height/waist 范围；超出则软投影并记录，必要时回退上一安全块/保持姿态。
- **验收：** PV-A 10k 随机 episode 零越界/零 NaN；pilot 上不误伤接触动作；钳制日志可审计。
- **风险：** URDF 与实际 G1 微差/IK 成本/过钳制 → 只拦硬边界、留 margin、可开关；PV-C 验证。

### 3.5 C18 · Unitree 开源栈杠杆 UOS（P1，合规门控）

- **底座：** UnifoLM-VLA-0（7B Qwen2.5-VL，G1 实机预训练，开放权重）在官方 169h 上 LoRA/全量微调；对比从头/小模型基线。
- **世界模型：** UnifoLM-WMA-0 作为 PV-B/verifier 预训练候选；若保真门不过，回退现有 PV-B 或不做世界模型。
- **辅助数据：** UnifoLM-WBT V3.0（300h，Dex1，4 相机，LeRobot v3）在 A18 允许下用于视觉/世界模型辅助预训练；**不直接把 SMPL 动作当 joint/EE 监督**。
- **格式桥：** 挑战 LeRobot v3.0 → UnifoLM-VLA 训练格式（v2.1/RLDS）转换；验证 AV1 解码、时间戳、相机顺序、state/action 维度、语言 `@` 拆分。
- **合规：** 邮件确认外部模型权重/数据是否允许；许可证是否兼容挑战；不允许则只用官方 169h + 开源工具（SAM2/DINOv2 等预训练权重也需核）。
- **验收：** 1 天内跑通 v3→训练格式；pilot 上 VLA-0 优于基线；延迟在 C2 预算内（N 端口共享模型/批处理）。
- **风险：** 7B 显存/延迟、许可证、数据格式、外部权重规则 → LoRA 优先、1 GPU 先跑；不合规就回退小模型/纯官方数据。

## 4. GRACE v4 架构（接入点）

```text
                  ┌────────────────────────── 离线 ──────────────────────────┐
                  │ C13′ 长度感知采样（episode-uniform / F_i^-τ / 长度分层）    │
                  │ C15a 相位/抓放点标签 → b_φ / C8 prompt / C7 恢复对 / C4 监控 │
                  │ C15b 指令/任务 embedding → C6 检索 / C8 prompt / 动作头条件  │
                  │ C14 立体/对象 slot（A14 门控）→ 3D token / 辅助重建          │
                  │ C18 UnifoLM-VLA-0 微调 + WMA-0 世界模型 + WBT V3（A18 门控）  │
                  └──────────────────────────────────────────────────────────┘
obs → [C0 协议适配 + 安全默认] → [VLM 编码 ×1]
   → [C1 MH-Chunk 动作头] → [C3 verifier（可选 N）] → [C17 KFS 钳制] → action chunk
   → [C4 边界监控：上块预测 vs 新 obs → 恢复] 
   → [C16 RFR：所有 obs/action/latency 异步写 MCAP → 离线 replay/自评]
   ↕ PV-A 接口 mock / PV-B 世界模型排序 / PV-C 真机日志（A14–A18）
```

- 在线推理可保持 C1/C3 主路径；C15/C13′ 主要是训练期；C14 是条件/辅助（推理每 K 步）；C16/C17 增加极小开销（目标 <5ms/步总量，PV-C 实测）。
- C0 安全默认必须在任何提交前完成：pivot 非零 height、夹爪范围、EE/joint 键齐全、观测 resize/JPEG 合规。

## 5. 实验计划 v4

| ID | 内容 | 通过线/产出 | 前置 |
|---|---|---|---|
| E0 | 数据/格式/语言审计：32 个 `info.json`、`tasks.parquet` 拆分 `@`、A14 相机检查、gripper/pivot 统计、LeRobot v3 加载 | 数据卡 + holdout + 安全默认 + A13 结案 | — |
| E0′/E1 | PV-A 接口 mock + chaos（含 N=3/reset/损坏帧/延迟）+ C17 初步 | 零 ACTION REJECTED/零串扰/P99 预算/零 NaN | C0 |
| E2 | C16 RFR 实现与回放；在 PV-A 跑 | <5ms P99 开销；可回放；无串扰 | C0 |
| E3 | C15a 自动标注 pilot（6 任务，长短/变形/插入/双手） | 相位准确率 ≥85%；抓放点误差 ≤2cm；否则回退启发式 | E0 |
| E4 | C15b 任务分类/属性解析 | 留一释义 ≥95%；属性 F1 ≥0.9 | E0 |
| E5 | C14 / A14 验证（视差/深度/对象 slot） | 桌面深度误差 <2cm 才保留；否则 C14 降 P2 | E0 |
| E6 | C17 KFS 在 PV-A/pilot 的钳制与误伤测试 | 零硬越界；不误伤；日志可审计 | E1 |
| E7 | C18 底座 bake-off：VLA-0 LoRA vs 基线；EE vs joint；v3 桥接 | 跑通、延迟可接受、pilot 正增益 | E0/A18 |
| E8 | C13′ 配比 A/B：episode-uniform vs F_i^-1 vs 旧 n_i^0.5 | 长度四分位不退化；宏平均正增益 | E3/E7 |
| E9 | PV-C 最小提交：先单任务调试，再多任务计分 | 零接口错；A14–A17 成实测；保留 N=1 回退 | E1/E6/E7 |
| E10 | 全量集成 A/B：C15/C14 条件 + C13′ + C18 | 宏平均/长短分位/能力分组均不退化 | E3–E9 |

**顺序纪律：** E0/E0′ → E2/E6 → E3/E4/E7 → E8 → E9 → E10；C14（E5）可与 E3 并行但不得阻塞主路径；任何机制在 PV-C 真机无正收益就回滚（A/B 保留 N=1 回退）。

## 6. 资源与时间表（估计；以实际 GPU 为准）

- Week 1：E0 审计/桥接/安全默认；PV-A/E1；C16/E2 开始。
- Week 2：C15b 解析器 + C15a pilot 标注；C18 VLA-0 环境与 LoRA；C14 A14 验证。
- Week 3：C15a 蒸馏/校验；C13′ 索引；E7 底座对比；E5 立体 pilot。
- Week 4：E8 配比 A/B；C17/E6；PV-C 首次提交（E9 单任务）。
- Week 5：E9 多任务计分；C16 日志分析失败相位；修 C15a/C15b 噪声。
- Week 6：E10 全量集成；复现/回滚；最终提交。
- 算力：C15a/C14 需 1×GPU（离线分割/深度）；VLA-0 7B LoRA 至少 1×80GB GPU，全量微调需 4–8×80GB；WMA-0 建议离线/分段使用；C16/C17 纯 CPU。显存/延迟不足时：共享单模型 + 批处理、降分辨率、减少 N、C1/C3 简化。

## 7. 风险登记 v4

| 风险 | 概率/影响 | 缓解 | 回退 |
|---|---|---|---|
| 占位榜单导致错误对标 | 高/高 | 所有竞品数值/共享缺口推论作废；只看开源设计教训 | 真实榜单上线后再重算 |
| A14 双目映射不成立/视差差 | 中/高 | 先用单目 Depth-Anything-V2；C14 只做辅助 | C14 降 P2/2D |
| `@` 拼接语言未拆分 | 中/高 | 数据加载器必检；单句采样；leave-one-out 验证 | 只用 raw language + 增广 |
| LeRobot v3 → UnifoLM 格式不通 | 中/高 | Week 1 写转换/扫描；视频/维度/时间戳校验 | 自写训练管线/更小模型 |
| 外部权重/数据不合规 | 中/高 | 邮件挑战官方；许可证审查；C18 作为可替换件 | 只用官方 169h |
| 7B 模型延迟/显存 | 中/高 | LoRA、共享模型、批处理、N=1 回退、降分辨率 | 小模型/纯 VLA 无世界模型 |
| C15a 标注噪声（透明/变形） | 中/中 | 6 任务人工抽检；事件启发式；置信度阈值 | b≡1，仅保留 EE/夹爪规则 |
| C17 过钳制/误伤接触 | 中/中 | 只拦硬边界；留 margin；可开关；日志 | 关闭软投影只保留硬限位 |
| C16 存储/并发 | 低/中 | 异步写、轮转、JPEG/关键帧、哈希 | 只记录动作/元数据 |
| 过拟合 32 任务/5 释义 | 中/中 | 留一释义、属性改写、raw language 分支 | 降低结构化条件权重 |
| 长任务复合误差 | 高/高 | C15a 相位、长度分层、恢复对、更长视域辅助 | 分段策略/重规划 |

## 8. 来源清单（检索日期 2026-12-20）

- 赛事/挑战页/排行榜/运行页/个人页：`https://unibot.unitree.com/`、`https://unibot.unitree.com/challenges.html`；实时页面显示 Coming Soon；直接 curl `leaderboard_data.json` 与 `tasks_v2/hang_the_cup/info.json` 返回 HTTP 567（约 7.3KB 人机验证页）；详情页搜索快照出现 Placeholder video 与 23 个任务名。
- 提交仓库：`https://github.com/unitreerobotics/unibot_submission`，commit `edd0a1c98630671db3375f9c2483d7870dbe031a`（2026-08-21）；文件 `README.md`、`example/example_env.py`、`policy/web_policy.py`、`example/run_client.py`、`example/run_server.py`。
- HF 集合：`https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`（32 个数据集，lastUpdated 2026-09-11）；各数据集 `meta/info.json`、`meta/tasks.parquet`、`README.md`；示例 `https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup`（HangCup stats）。
- UnifoLM-VLA-0：`https://github.com/unitreerobotics/unifolm-vla`（7B Qwen2.5-VL、G1、约 340h、12 类任务、开放权重/训练/推理；创建 2026-01-12、发布 2026-01-29；许可证/外部权重合规待核；issue #44 反映 LeRobot v3 兼容问题）。
- UnifoLM-WMA-0：`https://github.com/unitreerobotics/unifolm-world-model-action`（约 1,173 stars；世界模型/动作架构、Simulation Engine + Policy Enhancement、开放 checkpoints）。
- UnifoLM-WBT V3.0：`https://huggingface.co/blog/unitreerobotics/unifolm-wbt-smpl-dataset-v30`（2026-12-17；300+ 小时、25,760 episodes、213 tasks、8 scenes、200+ 物体、4 相机、Dex1、LeRobot v3.0；SMPL 动作参考，非挑战动作）。
- 开源感知/工具：`https://github.com/facebookresearch/sam2`（20,387 stars）、`https://github.com/facebookresearch/dinov2`（13,645）、`https://github.com/IDEA-Research/GroundingDINO`（10,803）、`https://github.com/DepthAnything/Depth-Anything-V2`（9,368）、`https://github.com/princeton-vl/RAFT-Stereo`（1,153）、`https://github.com/huggingface/lerobot`（29,576）。
- ROS2/机器人：`https://github.com/unitreerobotics/unitree_ros2`（CycloneDDS、G1/H1/H1-2 低层控制/arm SDK）；`https://github.com/stack-of-tasks/pinocchio`（运动学/动力学）。
- 说明：以上为 2026-12-20 检索/实测；榜单数值因占位/ WAF 不可复核，已全部撤出结论。数据集总量由 32 个 `meta/info.json` 汇总，非单一网页抄录。

## 9. 下轮待验证问题（更新）

1. **A14**：高相机是否=头双目？视差/内参一致？C14 是否值得继续？
2. **语言**：5 条释义拆分后的任务分类器留一准确率；评测语言与训练释义的分布差（A15）。
3. **格式**：LeRobot v3→UnifoLM 训练管线 1 天内跑通？AV1/时间戳/维度/语言有哪些坑？
4. **C15a**：6 任务相位/抓放点人工抽检能否过线？透明/变形任务的失败模式？
5. **C15b**：属性槽位（颜色/顺序/数量）解析是否足够稳？是否需要 LLM 解析器？
6. **C18**：官方是否允许 UnifoLM 权重/外部数据？许可证是否兼容？
7. **C16**：记录器 P99 开销/存储/并发；能否在 PV-C 日志中定位失败相位？
8. **C17**：运动学盾是否误伤接触/插入/变形动作？
9. **C13′**：长度分层与 episode-uniform 在长短任务上的真实差异；是否需要 phase-conditioned horizon？
10. **PV-C**：A1/A2/A5/A6/A8/A16/A17 的实测结果；N=1 回退是否稳定。

## 10. 一句话押注 + 最大风险

**押注：C15 任务结构引擎 TSE（C15a 自动相位/抓放点 + C15b 5 条释义结构化）+ C13′ 长度感知配比——把 32 个桌面任务的“时序相位 + 对象/属性/顺序”变成免费监督与条件信号；先落地 C16 飞行记录器和 C0 安全默认，C18 作为 Unitree 开源底座，C14 立体几何待 A14 验证后跟进。**
**最大风险：榜单占位使外部对标失效，所有判断只能靠自己的 PV-C 真机日志；若 A14/A15/A18 与 C15a 标注在 pilot 中失败，必须按回退路径执行，不把离线代理排序当最终结论。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 新循环 · 第 1 轮：桌面操作 × ROS2 × 开源生态

> 继承声明：本文件已有内容来自上一循环 R3（C0–C13、PV-A/B/C、GRACE v3、MiX-32）。本轮不推倒重来：保留 C0–C12 与 PV 栈，修订 C13，剪掉被新证据推翻的判断，并补两层新地基——**桌面任务结构（C14/C15）** 与 **ROS2 式可观测/安全壳（C16/C17）**；C18 把 Unitree 开源栈作为底座候选。检索日期：**2026-12-20**。

## 0. 本轮先核实：三条会改变结论的事实

1. **榜单/运行记录目前是占位页，不是真实评测。**
   - 实时访问 `unibot.unitree.com` 的榜单/运行/详情页，页面显示 **“Coming Soon”**；详情页的搜索快照还出现 **“Placeholder video, to be replaced with the actual evaluation clip”**，并列出 23 个与 HF 32 任务集合不一致的任务名（如 Open Pill Bottle、Stack Cups、Fruit Basket Collection、Pack the Doll）。
   - 搜索索引里能看到的 8 行预览分数（20.5–29.7%）只是预览/占位表：MolmoAct/DexHacker 29.7、WALLOSS/Generalist Robotics 28.5、DreamZero/World Model Lab 27.9、spirit/VLAGO 25.9、DM/Embodied AI Institute 23.5、PI/RoboReasoner 22.8、GigaBrain/xembody 22.6、gr00t/Humanoid Dynamics 20.5。
   - 直接 `curl` 官网仍返回 **HTTP 567 + 约 7.3KB 人机验证页**（WAF：Tencent Cloud EdgeOne），`leaderboard_data.json` 与 `tasks_v2/hang_the_cup/info.json` 同样被拦。
   - **结论：上一轮基于“oracle 33.96%、高榜首 4.3pp”的共享缺口推论作废；“榜首不到 30%”不能当真实天花板。** 竞品分析只保留开源系统的设计教训，不再做数值对标；本轮把“没人强”改为“没有真实数据，按强手假设备赛”。

2. **数据集真实账本：A13 结案，但 C13 的旧核心判断被推翻。**
   - HF 集合 `unitreerobotics/unibot-v1-challenge-dataset` 共 **32 个** `G1_Dex1_*` 数据集（集合 `lastUpdated=2026-09-11`）；逐个 `meta/info.json` 汇总为 **33,276 episodes、18,282,246 frames、169.28h @30fps**。挑战页写的是 32,000 episodes / 169h，差异是实际打包数量，不影响 169h 对账。
   - 逐任务平均时长从 **HangCup 6.22s** 到 **ToolboxStorage 37.57s**（约 **6.04×**）；帧数从 194,564 到 1,199,136（约 **6.16×**）；episode 数仅 969–1,533（约 **1.58×**）。
   - 旧 C13 依据 episode 数说“任务级配比是伪问题”；但在**帧级采样**下，长任务梯度占比是短任务的 6.16×，而官方指标是 32 任务宏平均。**任务级不是伪问题，只是正确的测度应从 `n_i` 改为 `F_i`（帧数）/episode-uniform。** C13 必须修订为 C13′。
   - 旧 A13 的“55h vs 169h 张力”解除：169.28h 与 18,282,246 帧 @30fps 一致，不需要剔除数据。

3. **数据里藏着三个免费监督，也藏着两个工程坑。**
   - 每个任务 `meta/tasks.parquet` 恰好有 **5 条同义改写指令**，用 `@` 连接；但 `total_tasks=1`，说明 LeRobot 把一个任务的 5 条释义放在同一个 `task` 字符串里。评测只给**单句** `observation.language`。训练端若直接把 `task` 字符串喂给模型，会看到 `@` 拼接的 5 句长文本，与评测分布不一致。**必须按 `@` 拆分并采样单条释义，或把 5 条当作 5 个语言视图。**
   - 数据含**已校正的双目头相机** `head_stereo_left/right`、腕部 `wrist_left/right`、完整 EE 位姿、joint 状态、`action.pivot`、Dex1 夹爪统计与 `state_d435` 相机位姿。这为桌面 3D/相位/抓放点提供免费监督，但评测接口只给 `cam_left_high/right_high` 与 `cam_left_wrist/right_wrist`，不含 `state_d435`。**A14（评测高相机是否就是训练双目）必须先验证。**
   - 挑战数据集是 **LeRobot v3.0**；Unitree 的 UnifoLM-VLA-0 训练栈钉在旧版 LeRobot/v2.1 口径（仓库 issue #44 也反映 v3 不兼容）。**存在格式桥接缺口，不能假设开箱即用。**

## 1. 桌面操作：32 个任务不是 32 个 pick-place

从 HF 集合逐个核对，32 个任务可按能力面分组：

| 能力面 | 任务 |
|---|---|
| 语义属性/顺序 | ColorArrangement、ArrangePlates、StackBowls、FruitSorting、SpellRobot、PaperCupStacking |
| 关节/插入/工具使用 | Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、RemovePinnedNote、PlacePhotoFrame |
| 变形/长时域 | FoldTowel、PackBag、StorePaddle、ToolboxStorage、OrganizePencilCase、OrganizeBookshelf、OrganizeStationery、OrganizeTools |
| 动态/人扰场景 | ConveyorSorting；五类泛化轴中包含背景/光照/物体/扰动等 |
| 纯 pick-place/整理 | HangCup、StoreCups、PickOutBatteries、ArrangeTestTubes、PackDoll、PackPhone、StoreEarphones、FruitCollection、StackBowls 等 |

关键观察：

- **桌面操作的核心不是“看见桌子”，而是“对象–属性–顺序–相位”的结构化绑定。** 例如 ArrangePlates 有红/绿/蓝、右到左；ColorArrangement 有红/绿/黄、顺序；SpellRobot 有字母拼写；ConveyorSorting 有移动中的食物；FoldTowel/PackBag/StorePaddle 有变形与多步。这些都需要语言属性 grounding 与时序相位，而不是单帧抓取。
- **5 条释义是 160 条免费指令。** 这既是语言鲁棒性的训练数据，也是评测语言分布的 proxy：可以做 leave-one-paraphrase-out 测试，也可以在训练时做 paraphrase 一致性正则。它直接支撑 C15b（指令结构化）和 C6/C8。
- **专家阶段与失败恢复是天然可标注的。** 夹爪开合、EE 轨迹、物体位移、语言中的“先/再/左/右”都能给相位与抓放点弱标签。C15a 是把这些弱标签变成训练信号的低成本路径。

## 2. 长度分布：A13 结案，C13 需要修正

按 `meta/info.json` 汇总（30fps）：

| 长度组 | 任务数 | episodes | frames | 小时 | 代表任务（平均时长） |
|---|---:|---:|---:|---:|---|
| 短 <12s | 7 | 7,197 | 2,149,885 | 19.91 | HangCup 6.22s、StackBowls 10.06s、OrganizeBookshelf 10.28s |
| 中 12–20s | 14 | 14,767 | 7,028,435 | 65.08 | ColorArrangement 13.61s、ZipUp 14.13s、StoreCups 19.82s |
| 长 20–30s | 8 | 8,183 | 5,880,352 | 54.45 | ArrangePlates 21.32s、FoldTowel 25.78s、PackPhone 29.16s |
| 超长 >30s | 3 | 3,129 | 3,223,574 | 29.85 | SpellRobot 31.17s、StorePaddle 34.14s、ToolboxStorage 37.57s |
| **合计** | **32** | **33,276** | **18,282,246** | **169.28** | — |

**C13 的修订公式：**

- 设任务 $i$ 的 episode 数 $n_i$、帧数 $F_i$、平均帧长 $\bar T_i=F_i/n_i$。旧式任务权重 $q_i \propto n_i^\tau$ 在帧级采样下实际曝光正比于 $q_i F_i$；若 $\tau=0.5$ 且 $F_i$ 差 6.16×，任务间曝光仍严重偏斜。
- 默认改为 **episode-uniform**：$P(i,e)=1/(32 n_i)$，episode 内时间均匀；这天然对齐“32 任务宏平均”的官方目标。
- 若必须做帧级采样，使用 $q_i \propto F_i^{-\tau}$（$\tau=1$ 时宏观目标均匀），或采用 **长度分层 batch**（每批覆盖短/中/长/超长），并在 loss 上做 **每任务归一化**：先对任务内帧求平均，再对 32 任务求平均。
- 保留旧 C13 的帧内运动权重 $m_t$、相位 boost $b_\phi$、来源混合 $r_{rec}$；但把“任务级不均衡”重新纳入 P0 预算，不再当作伪问题。

**长时域复合误差：** 训练 `action_chunk_size=16`（30fps 下每块 0.533s）。HangCup 6.22s 约 12 块，ToolboxStorage 37.57s 约 70 块。若每块执行成功率 0.95，短任务约 $0.95^{12}\approx 54\%$，超长任务约 $0.95^{70}\approx 2.8\%$。这解释了为什么需要相位/阶段结构（C15a）、长度条件视域和恢复机制，而不是只优化单块 MSE。

## 3. 接口语义：双目、夹爪、pivot 可以落地

- **相机：** 训练数据有 `head_stereo_left/right`（校正双目）与 `wrist_left/right`，四路 AV1、480×640×3、30fps；评测给 `cam_left_high/right_high` 与 `cam_left_wrist/right_wrist`。`state_d435` 的位姿统计几乎固定（x≈0.122, y≈0.021, z≈0.459），但接口不发送该字段。**A14：评测高相机是否=训练头双目（校正）？** 若是，C14 立体几何成立；若否，退化为单目深度/2D，C14 降级为 P2。
- **夹爪：** README 写 Dex1 机械范围 **5.5–0.0（开→关）**；但 HangCup `stats.json` 的 `action.left_gripper` max≈4.5、mean≈4.46，`action.right_gripper` max≈4.5、mean≈2.34；`action.gripper_controls` 为 0–10。**不要把 5.5 当命令归一化上限**；先用数据实际范围，PV-C 测 A17。
- **pivot：** `action.pivot` 7 维为 `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`。HangCup 统计中 vx/vy/angle_z 接近 0，waist 三项基本固定，height 约 0.654–0.740。**全零 pivot 会把 height 置 0，是危险动作**；安全默认应为：base 速度 0、waist 复制 `observation.state.lower_body` 末三维或取中位、height 取数据中位（约 0.70）。
- **EE 动作：** 数据集直接提供 `action.left_ee_pose_gripper_base` / `action.right_ee_pose_gripper_base`（位置+RPY），接口 EE 模式也有对应键。**C5 可以训练 EE 模式**；A8/A16 需 PV-C 验证评测端 IK 与语义是否匹配。默认策略：EE 优先、关节回退，或按 pilot 结果二选一。
- **模型输入：** 接口 obs 键固定（4 路图像、左右臂、EE+gripper、lower_body、language），`metadata.obs_delta_indices` 同时决定发送哪些键与叠帧；`image_resize` 是评测端缩放。**不要把训练集的 `state_d435`/`state_torso` 当推理可用字段。**

## 4. 开源生态：Unitree 自己的栈是最短路径

| 资源 | 事实（2026-12-20 检索） | 用途/限制 |
|---|---|---|
| [UnifoLM-VLA-0](https://github.com/unitreerobotics/unifolm-vla) | 7B Qwen2.5-VL；G1 专用；约 340h 真实机器人数据、12 类任务；开放权重/训练/推理；仓库创建 2026-01-12，发布 2026-01-29 | 最自然的底座候选（C18）；许可证/外部权重合规需核；LeRobot 旧版口径 |
| [UnifoLM-WMA-0](https://github.com/unitreerobotics/unifolm-world-model-action) | 约 1,173 stars；世界模型 + 动作架构；Simulation Engine 与 Policy Enhancement 两种模式；开放 checkpoints | 可替代从零训练的 PV-B 世界模型（C18/PV-B 升级）；需微调到 32 任务 |
| [UnifoLM-WBT V3.0](https://huggingface.co/blog/unitreerobotics/unifolm-wbt-smpl-dataset-v30) | 2026-12-17 发布；300+ 小时、25,760 episodes、213 tasks、8 scenes、200+ 物体、4 相机、Dex1、LeRobot v3.0；动作是 SMPL 参考 | 仅作视觉/世界模型/表示的辅助预训练候选；不能直接当 joint/EE 动作监督；**外部数据合规未确认** |
| [LeRobot](https://github.com/huggingface/lerobot) | 约 29,576 stars；v3.0 是挑战数据格式 | 训练加载器；v3→UnifoLM 旧格式需要桥接 |
| [SAM 2](https://github.com/facebookresearch/sam2) / [DINOv2](https://github.com/facebookresearch/dinov2) / [GroundingDINO](https://github.com/IDEA-Research/GroundingDINO) | 20,387 / 13,645 / 10,803 stars | 对象分割/跟踪、特征、文本 grounding（C14/C15a/C15b） |
| [Depth-Anything-V2](https://github.com/DepthAnything/Depth-Anything-V2) / [RAFT-Stereo](https://github.com/princeton-vl/RAFT-Stereo) | 9,368 / 1,153 stars | 单目深度回退 / 双目匹配（C14） |
| [unitree_ros2](https://github.com/unitreerobotics/unitree_ros2) | CycloneDDS，DDS 与 ROS2 底层兼容；G1/H1/H1-2；low-level motor、G1 arm SDK、hand_sdk 相关 | 不能改变官方 websocket 提交，但可支撑 MCAP 日志、URDF/运动学盾、离线回放 |

**判断：** 在不清楚外部数据/权重是否允许的情况下，最稳的路线是 **官方 169h 微调 UnifoLM-VLA-0**，用 WMA-0 做世界模型/验证器；WBT V3.0 仅作合规允许时的辅助预训练。不要重造一个 7B VLA，也不要把 WBT 的 SMPL 动作直接混进动作损失。

## 5. ROS2：不是把策略塞进 ROS2，而是借用它的工程纪律

- `unitree_ros2` 的 DDS 与 ROS2 底层兼容，支持 G1 低层控制、`/arm_sdk`、`/lowstate`；但挑战提交是 **websocket 远程 policy service**（`get_action` 返回 action chunk）。**不要为了“用 ROS2”改提交协议。**
- ROS2 的真正价值在三个不影响接口的地方：
  1. **MCAP/rosbag2 飞行记录器（C16）**：记录 obs、action chunk、language、latency、模型/相位版本、reset/port，支持离线回放、失败挖掘与自评。
  2. **运动学可行性盾（C17）**：G1 URDF + Pinocchio/ROS2 检查关节/速度/EE 可达性/桌面穿透/夹爪与 pivot 范围，在返回前软钳制。
  3. **确定性延迟与并发（C2）**：N 端口共享同一模型时，用队列/批处理/状态隔离保持 P99 稳定；不是 DDS 必须，但可以用 ROS2 式生命周期/QoS 纪律实现。
- **判断：** 本轮把 ROS2 定位为“可观测性 + 安全壳 + 离线回放”，而不是另一个运行时。C16 是最先该落地的低成本基础设施。

## 6. 本轮新清单（C14–C18 + C13′）

| ID | 名称 | 优先级 | 动机 | 与现有方案的差异 | 可行性/资源 | 风险/回退 |
|---|---|---|---|---|---|---|
| **C13′** | 长度感知 MiX-32 | P0 | 32 任务帧数差 6.16×；旧任务级权重错位 | 用 episode-uniform / $F_i^{-\tau}$ / 长度分层 / 每任务 loss 归一；保留帧内 m_t/b_φ/r_rec | CPU 索引；不改模型 | 若长度分层无增益→回退 episode-uniform |
| **C15** | 任务结构引擎 TSE | **P0 主押注** | 32 任务有免费相位/抓放点/5 条释义；长时域复合误差 | 不是新动作头：把数据变成相位标签 + 指令槽位/任务 embedding，喂给 C13′/C8/C7/C4 | 1 GPU 做离线标注/小模型蒸馏；CPU 可先做启发式 | 标注噪声/变形物体失败→人工抽检 + 回退夹爪/EE 启发式 |
| **C14** | 桌面立体几何 TSG | P1（A14 门控） | 训练有校正双目 + 腕相机；需要 3D 桌面/遮挡/人扰 | 用双目深度 + 桌面平面 + 对象 slot/场景记忆，给动作头 3D token | 1 GPU；推理每 K 步更新；标定/外参估计 | A14 不成立/视差差→单目或 2D 回退；C14 降 P2 |
| **C16** | ROS2/MCAP 飞行记录器 RFR | P0 基础设施 | 每次远程 eval 都是数据；失败不可见 | 包住 PolicyService，异步记录 obs/action/latency/phase；离线 replay/自评 | CPU/磁盘；<5ms/step；MCAP 压缩 | 存储增长/格式问题→轮转+JPEG/哈希 |
| **C17** | 运动学可行性盾 KFS | P1 | 零分风险（pivot/关节/穿透）与异常 chunk | URDF+Pinocchio/ROS2 约束；软投影+fallback；日志记录 | CPU；可离线预计算 | URDF 不匹配/过钳制→仅钳制硬边界，PV-A/PV-C 验证 |
| **C18** | Unitree 开源栈杠杆 UOS | P1（合规门控） | 7B G1 VLA + 世界模型 + 300h 辅助数据是现成最强底座 | 不是新架构：VLA-0 基座 + WMA-0 世界模型 + WBT V3 辅助（gated）+ v3 桥接 | GPU 微调；7B 显存/延迟 | 外部数据/权重不允许→只用官方 169h；WMA-0 保真门不过→回退 PV-B/纯 VLA |

**C15 的两个子模块（分开验收、合并为 TSE）：**

- **C15a 相位/抓放点自动标注：** 用 SAM2/DINOv2/GroundingDINO 做对象掩码与跟踪；由夹爪开合 + EE 轨迹 + 物体位移检测 approach/grasp/transport/place/release/retreat 相位；在 grasp/release 事件把 EE 投影到图像得到抓放点弱标签。输出每帧相位、对象 slot、抓放热图；训练轻量时序头/辅助头。可用于 C13′ 的 phase boost、C8 相位 prompt、C7 失败/恢复对、C4 边界监控。
- **C15b 指令结构化/任务 grounding：** 把 5 条释义拆成任务 ID + 对象/颜色/数量/顺序/目标槽位/动作类型；用开源 LLM 或规则解析，训练任务分类器（5 释义留一验证）。评测时输出 task embedding + 属性 prompt 给动作头/检索；同时检测“评测语言是否接近训练释义”（A15）。**不会把 @ 拼接串直接喂模型。**

**C14 的具体设想（待 A14）：** 用 `head_stereo_left/right` 做视差/深度；用 `state_d435`/waist 状态估计头相机外参（评估接口没有 `state_d435`，需从数据拟合固定外参或由 lower_body 推）；RANSAC 拟合桌面平面；SAM2/GroundingDINO 提对象 mask，反投影得 3D 中心/尺寸，维护 base-frame 对象 slot 场景记忆；给动作头加 3D token/辅助重建损失；推理每 5 步更新一次，腕相机做近距校正。风险是透明/反光物体（试管、注射器、杯子）、相机运动与延迟。

**C16 的接口级落地：** 在 `web_policy.py` 外再加一层 recorder，不改 websocket 协议；每次 `reset` 建 episode 目录，记录 `obs` 的 JPEG/哈希、`action` 全 chunk、`language`、`metadata`、`elapsed_ms`、`port`、模型版本、C15 相位估计；用 MCAP（或 rosbag2）写盘；离线 replay 器可重放并计算“相位进度/自评成功率”。这是本轮最先能写代码的部分。

**C17 的边界：** 对 joint 输出做限位/速度限幅；对 EE 输出做 IK 可达性/桌面高度/夹爪范围检查；对 pivot 做 height/waist 范围钳制；输出越界时软投影并记日志。不要用盾替代学习；先只在硬边界触发。

## 7. 修剪与保留（本轮决策）

**剪掉/降级：**

- 基于占位榜单的 **oracle 33.96%、共享缺口、没人强** 推论 → 作废；竞品数值全部删除，仅保留开源系统设计教训。
- **“任务级配比是伪问题”** → 作废，改 C13′。
- **“55h vs 169h 张力”** → A13 结案，删除。
- **PV-B 从零训练** → 改为优先微调 UnifoLM-WMA-0；从零训练仅作回退。
- **C9 泛泛“外部数据”** → 收敛为 C18 的具体候选清单 + 合规门；不再把“数据越多越好”当默认。
- **“未验证的评测任务名”**（Open Pill Bottle/Stack Cups 等）→ 不进入任务清单；以 HF 32 任务为准。

**保留：**

- C0 协议适配（新增 gripper/pivot/EE 安全默认与范围钳制）、C1 MH-Chunk、C2 延迟/并发、C3 verifier、C4 边界监控、C5 控制空间（升级为 EE/关节双模式）、C6 检索、C7 恢复对、C8 相位 prompt、C9/C10/C12 的 P2 长线、C13 的帧内/相位/来源思想。
- PV-A/B/C 三层原型：PV-A 接口 mock、PV-B 世界模型排序（改用 WMA-0 候选）、PV-C 最小真机提交。A1–A12 继承；**A13 标为已解决**；新增 A14–A18。
- **C0 新增安全默认：** pivot height≈0.70（数据中位）、waist 复制当前/中位、base 速度 0；夹爪按数据范围 0–4.5（再按 PV-C 核实）；EE 模式做范围校验；任何情况下不输出全零 pivot。

## 8. 本轮判断与下轮 8 问

**当前判断：** 真正可押注的不是“某个榜单对手的弱点”，而是 **桌面任务结构 + 真实数据监督 + 可观测的评测迭代**。榜单占位意味着竞争信息为零，反而应该把精力投入到： (a) 先把接口/安全默认做对（C0/C16/C17）； (b) 把 32 任务的结构化监督做出来（C15）； (c) 用 Unitree 自己的 VLA/世界模型底座（C18）； (d) 用长度感知配比纠正 6× 偏斜（C13′）。C14 的立体几何价值高，但被 A14 门控，不能先于验证投入。

**下轮 8 问：**

1. A14：评测 `cam_left_high/right_high` 是否就是训练 `head_stereo_left/right`（校正双目）？视差/内参是否一致？
2. 训练端是否已按 `@` 拆分 5 条释义？评测语言分布与训练释义的重叠率多少（A15）？
3. LeRobot v3.0 → UnifoLM-VLA 训练格式的转换能否在 1 天内跑通？v3 的 AV1 解码/时间戳是否有坑？
4. C15a 在 6 个 pilot 任务上的相位准确率/抓放点误差能否达到人工抽检通过线？
5. C15b 的任务分类器在 5 条释义留一测试上是否 >95%？对未见过的同义改写是否稳健？
6. C18 的外部模型权重/数据（VLA-0、WMA-0、WBT V3.0）是否被挑战规则允许？许可证是否兼容？
7. C16 记录器在 N=3 并发、长 episode 下的 P99 开销/存储是否可控？
8. C17 的运动学盾在 PV-A/PV-C 上是否只拦硬边界、不误伤接触动作？

**一句话押注（本轮）：** 押注 **C15 任务结构引擎**——用开源分割/跟踪 + 夹爪/EE 事件自动标注相位与抓放点，把 5 条释义结构化为任务/属性槽位，直接喂给 C13′、C8、C7、C4；先落地 C16 飞行记录器与 C0 安全默认，C18 作为底座，C14 待 A14 验证后跟进。
<!-- IDEA:END -->
