# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 6 轮（新循环第 2 轮，承接第 5 轮 DGM-VLA；灵感词：视觉感知 / ROS / 同步定位与建图）

**本轮定位**：第 5 轮 `DGM-VLA` 做了正确的减法：删掉 API 无法兑现的在线组件，把主押注放在「子任务编排 + HealthGuard」。但它在事实层面有两个过度悲观/过度保守的判断：(1) 认为没有官方相机标定，只能做伪深度；(2) 认为 WAM 只能离线。复核官方资料后发现：挑战赛 G1-D 的相机标定文件是公开的，头部双目是已校正的 60.1mm 基线；TabTabTab 也证明 WAM 可以在线跑（代价是算力）。因此本轮把「几何」从伪深度升级为**官方标定双目 + 桌面对象级 SLAM**，把「维护」升级为**基于场景图的完成/干扰/故障诊断**，并新增 **ROS 风格的 TF/时间/回放运行时**。方案名 **SPAR-VLA**（Spatial Perception and Action Runtime），不是推倒 DGM-VLA，而是把它的 G/M 两个字母落到可验证的感知底座上。

## 0. 先看事实（检索日期 2026-12-21）

- **F1 赛制**：32 个桌面任务；仅多任务通才赛道，单模型完成全部任务；每任务 10 次运行、每次 180 秒；5 类泛化（位置、干扰物、背景、未见物品、人为干扰）各 2 次；按平均成功率、再按平均步骤分排序；8 台机器人并行（以组委会通知为准）。[S1][S5][S6]
- **F2 接口**：策略只实现 `metadata` / `get_action(obs)` / `reset()`；`control_space` 为 `joint` 或 `ee`（互斥）；观测仅含 4 路 RGB 640×480（左右高位 + 左右腕部）、双臂关节 7+7、EE 位姿 6+6、夹爪开合 1+1、`lower_body` 15、语言；动作是位置目标 + 夹爪目标 + pivot；**无深度、LiDAR、触觉、力矩、奖励/成功信号，也没有操作员 TTS 通道**；`action_chunk_size` 固定，`get_action` 在 chunk 耗尽后才被调用。[S7]
- **F3 数据**：33,276 episodes、169 小时、18.3M 帧、4 视角、30fps、640×480、LeRobot v3、Apache 2.0；按任务分仓库，约 2–11 小时/任务；Dex1 夹爪范围约 5.5（开）–0.0（闭）。[S8][S9][S10]
- **F4 数据字段**：数据集的四路视频是 `head_stereo_left/right`（**已校正双目**）与 `wrist_left/right`；API 对应 `cam_left_high/right_high` 与 `cam_left_wrist/right_wrist`，名字不同，必须做映射测试；数据集还有 `state_torso`、`state_d435`、`left_leg/right_leg`、`recomputed_ee_valid` 等 API 不暴露的离线字段。[S9][S10]
- **F5 官方标定**：`unitree_sim_isaaclab` 提供 G1-D 的 `uniclib_calibration_g1_d.json`：四路相机内参、头部双目外参（基线 60.1mm，fx≈273）、左右腕 hand-eye、头部安装外参；仿真与真机用同一套参数，`uni_calib` 可现场重标。[S13][S14][S15] 这直接推翻第 5 轮「没有官方标定」的判断。
- **F6 榜单**：官方排行榜页仍显示「即将发布」；`leaderboard_data.json` 是占位数据，MolmoAct2 29.7%、WALL-OSS-0.5 28.5%、DreamZero 27.9% 等只能当分布参考；其 step/success 比值几乎恒为 1.31，说明是合成占位，不能做任务级归因。[S3][S4]
- **F7 最强公开实践**：TabTabTab 2026-10-23 实测 31.6% 成功率 / 52.1 进度分；FLUX WAM + Qwen3.5-9B LoRA orchestrator；真实演示训练；子任务提示在 32 任务设置下把 ColorArrangement 从 0/100 提到 31/100；完成检测 17%→90%；步骤选择 93.7%；16 步服务/32 步规划/缓存；8 机器人、24 张 H20、单次约 1 秒；夹爪故障靠 live monitor 发现。[S12]
- **F8 评测噪声**：同一 checkpoint 同场景成败翻转率约 17%；20 episodes 波动 ±15pp；100 episodes 才能以 80% power 检测约 11.5–12pp；开环视觉指标不预测闭环成功。[S12]
- **F9 任务级评分**：`info.json` 给出 `score_steps` 和人类干扰说明。例如 Unlock：抓起锁 30 / 拧钥匙 30 / 拨铁环 40，人类会「把锁向左移动」或「中途把锁拿走」；PlugInEthernet：抓网线 30 / 抓网口 30 / 插入 40；ColorArrangement：按颜色归位。32 个任务都可通过 `tasks_v2/<slug>/info.json` 获取同类字段。[S17][S18][S19] 这些是完成检测和干扰检测的天然弱标签/测试用例。
- **F10 时间预算**：`get_action` 在 chunk 耗尽后才被调用，推理时间是纯等待；若单次 1 秒、chunk 16 步（0.53 秒），理论占空比只有约 35%，180 秒里约 117 秒在等推理。TabTabTab 的 1 秒调用 + 16 步服务/32 步缓存已经把这个问题暴露出来；这解释了为什么「更快的感知/验证器」可能比「更大的模型」更值钱。[S7][S12]

## 1. 问题重述：三个瓶颈，而不是一个

1. **长时程与完成判断**：32 个任务共享大量「伸手—抓取—抬起—放置」子技能，但整任务提示在 32 任务下几乎失效；更难的是判断「当前子任务是否完成」，否则机器人会在已完成姿态上停超过一分钟（TabTabTab 早期完成检测仅 17%）。
2. **接触与几何不可观测**：挑战赛只给 RGB + 本体 + 1D 夹爪开合。钥匙开锁、网线插入、注射器推液、拉拉链、折毛巾都依赖接触/滑移/相对位姿，但 API 没有触觉、深度或力。需要从「夹爪指令 vs 实际开合」「腕相机」「双目几何」中恢复代理信号。
3. **没有失败信号，也没有第二次机会**：评测不返回 reward/success，180 秒内失败往往不可逆；17% 的场景翻转率又让离线小改进难以验证。需要在线预测失败、尽早恢复，以及严格的离线/闭环评测协议。

第 5 轮的教训：**不要把「感知不到」做成「在线学习一个 critic」；不要把「不能控制」做成「再加一道门控」**。在线梯度更新、操作员确认、真实 LiDAR/触觉、力矩/阻尼控制都不在 UniBot API 契约内，应降级为离线或删除。本轮追加一条：**不要把「有标定」做成「全量 SLAM」**——机器人是固定基座，真正的增量是对象级地图，而不是大范围建图与回环。

## 2. 三个灵感词的翻译

### 2.1 视觉感知 → 从「看 RGB」到「有标定、有置信度的对象观测」

- **不能做**：API 不提供深度图、点云、相机内外参的在线查询；不能控制云台做主动扫描；不能假设评测相机的 FOV/安装与数据集完全一致。
- **能做**：用官方标定把 4 路 RGB 提升为**有几何意义的观测**：头部双目做校正立体匹配，腕部单目用 hand-eye + EE 位姿反投影，所有观测统一到 `base_link` 的 TF 树。每个对象观测带 3D 位置、协方差、置信度、可见性，而不是只有一个 2D bbox。
- **关键限制**：头部双目基线 60.1mm、fx≈273，深度误差 $\sigma_Z \approx Z^2/(f b)\sigma_d$；在 1m 处、0.5px 视差误差就有约 3cm 深度误差，2m 处约 12cm。它适合**对象级粗定位、关系判断、干扰检测**，不适合毫米级插入；精度必须交给腕部 chunk 级对齐。

### 2.2 同步定位与建图 → 桌面对象级 SLAM（TOS），不是全量 SLAM

- **不能做**：没有轮速/IMU 里程计契约、没有大范围回环需求；机器人固定基座，相机随腰部/手臂运动；透明、反光、细长物体（注射器、网线、钥匙）的深度/检测都不稳。
- **能做**：把 SLAM 的「地图 + 定位 + 数据关联 + 回环」缩到桌面尺度：
  1. **地图**：对象节点 $o_i$（位姿、速度、尺寸、类别、外观嵌入、置信度、`held_by`、`last_seen`）+ 关系边（`on`、`in`、`left_of`、`near`、`aligned`、`inserted`）；
  2. **定位**：用 TF 树把观测变换到 `base_link`；用 EE 位姿/FK 校验腕相机外参；用桌平面 RANSAC 固定桌面坐标系；
  3. **数据关联**：3D 距离 + 外观嵌入 + 类别做匈牙利匹配；遮挡时保留并衰减置信度，重现时做对象级回环；
  4. **动态**：人/机器人造成的运动用「因果掩码」区分；人移动物体后更新地图并重规划。
- **为什么是 SLAM 而不是检测**：长时程任务需要「我记得刚才把钥匙放在哪」「这个物体被拿走/移动了」「现在红块是否在绿块右边」；单帧检测给不了跨时间一致性，场景图可以。

### 2.3 ROS → ROS 风格的运行时契约，不是引入 ROS 中间件

- **不能做**：评测器不跑 ROS，提交物是一个 Python 策略服务；不能要求评测器提供 `/tf`、`/clock`、`rosbag`。
- **能做**：把 ROS 的**契约**搬进策略内部：
  1. **TF 树**：`base_link -> waist -> torso -> head -> head_left/right`，`base_link -> arm -> wrist -> wrist_cam`；所有几何查询走同一棵树，禁止各模块各自估外参；
  2. **时间同步**：消息带采集/到达时间戳与序列号；用 `obs_delta_indices` 请求历史；相机帧过期时显式标记 stale，而不是静默用旧帧；
  3. **QoS/优先级**：接触阶段优先腕相机，拥塞时降采样头部帧；图像 resize 与请求键按需；
  4. **回放与诊断**：记录 obs/action/地图快照/延迟/事件到 MCAP 或 Parquet，支持确定性回放；监控夹爪残差、相机冻结、动作饱和、地图置信度、p50/p95 延迟、端口健康；
  5. **多端口**：N 个连续端口共享一个模型实例，每端口独立状态，deadline-aware 批处理与缓存，避免跨机器人污染。
- **为什么值得**：TabTabTab 的 0% 阶段主要死在 setup bug；17% 翻转率又要求可复现。ROS 风格契约把「能跑、可查、可回放」变成一等公民，而不是最后再补。

## 3. SPAR-VLA 最小闭环

```
每 0.5s / 每 16 control ticks：
  观测 x_t（4 RGB + 双臂/夹爪/下身本体 + language）
    -> TF-Bus：标定 + URDF + 关节 -> T_base_cam / T_base_obj / 时间戳
    -> Perception（异步 2-5Hz）：双目深度、检测、分割、跟踪、单目兜底、置信度
    -> TOS：对象地图 + 场景图（held/on/in/ordered/inserted + 人类干扰）
    -> SGV：按 score_steps 谓词计算进度/完成；LLM 只在开始/切换/歧义时介入
    -> Base VLA：生成 action chunk（16/32 步）
    -> CVA：精度阶段用腕相机做 chunk 级视觉对齐（2-4Hz，不是 20Hz）
    -> AWP：目标不可见/置信度低时，做 1-2 次有界「探头」观察
    -> HealthGuard / LatencyGuard：故障、停滞、干扰、超时 -> continue/recover/hold
    -> 返回 chunk；执行 -> 下一观测；只在离线更新模型
```

**部署约束**：
- 基础模型用真实演示微调的多任务 VLA 或 WAM；WAM 可以在线跑（TabTabTab 已证），但资源重，不作为小团队主路径；优先选快而稳的 VLA 基线。
- 编排器只在 episode 开始、子任务切换、SGV 低置信度或 HealthGuard 报警时调用；正常路径由 SGV 毫秒级谓词驱动，不让 LLM 每步思考。
- 感知/地图异步运行，目标 p95 增量延迟 <100ms；任何模块超时都退化为「基础策略 chunk + 安全保持」。
- 不做在线梯度更新；所有阈值/权重来自离线回放与闭环验证。
- 不宣称硬安全：人体干扰只做降速/保持/重规划，不做安全认证。

## 4. 与第 5 轮 DGM-VLA 的关系：继承、升级、修剪

| 第 5 轮组件 | 本轮决策 | 理由 |
|---|---|---|
| I1 接口契约/回放 | **保留并扩展为 TF-Bus** | 增加 TF 树、时间同步、QoS、回放、诊断、多端口 |
| I2 子任务编排 + 完成检测 | **保留，改为 SGV 主导** | 几何谓词比 LLM 更快、更可解释；LLM 只做初始解析/歧义兜底 |
| I3 DexContact 夹爪状态机 | **保留并接入 TOS** | `held_by`/`on` 关系让接触状态有地图上下文 |
| I4 跨本体手部先验 | **降为 parked** | 无 Dex3/Dex5 数据，API 也不支持；不阻塞主路径 |
| I5 GeoLiDAR 伪深度 | **升级为官方标定双目 + 单目兜底** | 官方标定存在，双目已校正；伪深度只在透明/弱纹理时兜底 |
| I6 几何一致性泛化 | **升级为场景图/干扰检测** | 从「分数」变成「对象关系变化」，可直接驱动重规划 |
| I7 HealthGuard-Data | **保留并接入 score-step 弱标签** | 用成功 episode 的首达时间生成进度标签 |
| I8 HealthGuard-Online | **保留，增加地图级故障/干扰** | 夹爪故障、相机冻结、对象消失、人移动物体 |
| I9 LatencyGuard | **升级为 duty-cycle-aware serving** | 把「等推理」当成 180 秒预算的一等敌人 |
| I10 WAM 离线价值引擎 | **修正为「可在线但重」** | TabTabTab 已在线用 FLUX WAM；仍只作为基线选项 |
| 新增 SGV / CVA / AWP / TOS / TF-Bus / SAGE | **本轮主增量** | 见第 5 节与产物区 |

**修剪原则**：任何需要「API 没有的观测」「API 不接受的动作」「在线学习才能获得的标签」「操作员实时回环」「全量大范围 SLAM」的模块，一律不得进入在线主路径；可以作为离线分析或未来工作。

## 5. 本轮创新点（详见产物区）

| ID | 创新点 | 灵感词 | 主要证据 | 预期收益 |
|---|---|---|---|---|
| I1 | TF-Bus：官方标定 + URDF + 时间同步 + 回放 | ROS | 官方 G1-D 标定、4 相机字段、17% 翻转率 | 先保证几何/时间/可复现不出静默错 |
| I2 | TOS 桌面对象级 SLAM 与持久场景图 | SLAM | 固定基座、4 视角、长时程对象状态 | 跨时间对象一致性，支撑完成/干扰/重规划 |
| I3 | SGV：score-step 谓词 + 弱监督完成检测 | 视觉感知 | 17%→90% 完成检测、0/100 vs 31/100 | 毫秒级完成判断，替代每秒 LLM 猜测 |
| I4 | CVA：chunk 级视觉对齐（2-4Hz） | 视觉感知 | 固定 chunk、1s 调用、精密插入 | 提升 last-mile 精度，不违反 API 契约 |
| I5 | AWP：有界主动腕部观察 | 视觉感知/SLAM | 遮挡、透明/细长、未见物体 | 少样本下补观测，1-2 次/子任务 |
| I6 | 人类干扰因果检测与恢复 | SLAM | 5 类泛化中的人为干扰、任务 info | 区分「自己动」与「别人动」，减少误判 |
| I7 | Duty-cycle-aware serving | ROS | 1s 调用、16 步服务、180s 预算 | 提高有效运动时间，可能比换大模型更值钱 |
| I8 | SAGE：score-step 对齐的数据引擎 | 视觉感知 | 33k 成功 episode、5 类泛化 | 生成进度标签与泛化增强，提升训练信噪比 |
| I9 | 几何蒸馏 adapter（可选） | 视觉感知 | VGGT/eVGGT/GeoAlign | 把基础模型几何先验蒸馏到轻量在线编码器 |
| I10 | ROS 风格诊断/回放/多端口 | ROS | 8 机器人并行、setup bug | 降低 0% 事故与跨端口污染 |

## 6. 本轮最大风险

**几何底座可能「看起来很美，但精度不够」**：头部双目在 1m 处约 3cm 深度误差，透明/反光/细长物体可能直接失效；官方标定是名义值，评测机器人可能有个体差异；场景图的数据关联在遮挡、堆叠、人为移动下可能错配；SGV 的谓词若定义错，会把「完成」判成「未完成」或反之；CVA 若过度覆盖基础策略，可能在接触阶段引入振荡。更糟的是，17% 的场景翻转率会让「看起来有效」的小改进只是噪声。缓解只能靠：**先验证标定/极线/重投影、按任务分层报告、100-episode 闭环 benchmark、谓词保守 + 时序稳定 + VLM 复核、CVA 只在精度阶段低增益覆盖、所有增强可关闭**。

**一句话押注**：本轮最值得押注的是 **「官方标定双目 + 桌面对象级 SLAM 场景图」作为完成判定、干扰检测和 last-mile 对齐的共同几何底座**——它把长时程判断从每秒一次的大模型猜测变成毫秒级几何查询，并用 chunk 级视觉对齐补上精度，而不违反固定 chunk 的远程 API 契约。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SPAR-VLA 产物区 · 第 6 轮（新循环第 2 轮，承接第 5 轮 DGM-VLA）

> 灵感词：视觉感知 / ROS / 同步定位与建图。方案名：**SPAR-VLA**（Spatial Perception and Action Runtime）。本产物区把第 5 轮 `DGM-VLA` 从「伪几何 + LLM 编排 + 健康监测」升级为「**官方标定双目 + 桌面对象级 SLAM 场景图 + ROS 风格运行时**」，并给出可验证的创新点、实验设计与风险表。外部信息检索日期：**2026-12-21**。

## 0. 结论摘要

- **主押注**：用官方 G1-D 标定把头部双目变成可用的几何观测，构建**桌面对象级 SLAM（TOS）**与持久场景图；用场景图验证器（SGV）做**完成判定/进度/干扰检测**；用 chunk 级视觉对齐（CVA）补 last-mile 精度。
- **为什么现在能做**：官方标定文件公开（头双目基线 60.1mm、fx≈273、腕部 hand-eye），数据集头部双目已校正；TabTabTab 证明子任务提示与完成检测是最大单点收益（17%→90%），但也暴露 1 秒调用把 180 秒预算吃掉的问题。
- **不做什么**：全量大范围 SLAM、在线 LLM 每步思考、在线梯度更新、真实 LiDAR/触觉/手指控制、20Hz 视觉伺服、硬安全认证。这些要么不在 API 契约内，要么会吹爆延迟。
- **最小可交付**：一个符合 `metadata`/`get_action`/`reset` 契约的多任务策略服务，带 TF 树、标定验证、异步感知、对象地图、SGV、CVA、健康/延迟监控、离线回放与多端口隔离。

## 1. 事实底座与来源

### 1.1 关键事实

| ID | 事实 | 来源 | 可信度/备注 |
|---|---|---|---|
| F1 | 32 个桌面操作任务；约 32,000 demos / 169 小时；单模型全任务；每任务 10 次 × 180 秒；5 类泛化各 2 次；按平均成功率、再按步骤分排序；8 台机器人并行（以组委会通知为准） | [S1][S5][S6] | 官方 + 独立博客互证 |
| F2 | 策略接口仅 `metadata` / `get_action(obs)` / `reset()`；`control_space` 为 `joint` 或 `ee`；观测 4 路 RGB 640×480、双臂 7+7、EE 6+6、夹爪 1+1、`lower_body` 15、语言；动作位置目标 + 夹爪 + pivot；无深度/LiDAR/触觉/力矩/奖励/操作员通道；`action_chunk_size` 固定；需暴露 N 个连续端口 | [S7] | 接口契约，最高可信 |
| F3 | 数据集 33,276 episodes、169 小时、18.3M 帧、4 视角、30fps、640×480、AV1、LeRobot v3、Apache 2.0；约 2–11 小时/任务 | [S8][S9][S10] | 官方数据卡 |
| F4 | 数据集四路视频为 `head_stereo_left/right`（**已校正双目**）与 `wrist_left/right`；API 为 `cam_left_high/right_high`、`cam_left_wrist/right_wrist`；名字不同，必须映射测试 | [S9][S10][S7] | 静默错配会导致 0% |
| F5 | 官方 G1-D 标定 `uniclib_calibration_g1_d.json`：四路相机内参、头双目外参（基线 60.1mm、fx≈273）、左右腕 hand-eye、头部安装外参；仿真/真机同几何；`uni_calib` 可重标 | [S13][S14][S15][S36] | **推翻第 5 轮「无官方标定」** |
| F6 | 官方排行榜页仍显示「即将发布」；`leaderboard_data.json` 为占位数据：MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit-v1.5 25.9/34.4、DM0 23.5/31.7、PI-0.5 22.8/30.6、GigaBrain-0 22.6/29.5、GR00T N1.5 20.5/28.1（成功率/步骤分） | [S3][S4] | HTML 注释称随机生成；step/success 比恒约 1.31，不能做任务级归因 |
| F7 | TabTabTab 2026-10-23 实测 31.6% 成功率 / 52.1 进度分；FLUX WAM + Qwen3.5-9B LoRA orchestrator；真实数据训练；32 任务训练设置下 ColorArrangement 整任务 0/100 vs 子任务 31/100；orchestrator 每 16 tick（约 0.5s）；步骤选择 93.7%，完成检测 17%→90%；FLUX 规划 32 步、服务端下发 16 步并缓存；8 机器人 / 24 H20 / 单次约 1s | [S12] | 独立团队一手复盘；非官方榜单 |
| F8 | 同一 checkpoint 同场景成败翻转率约 17%；20 episodes 波动可达 ±15pp；100 episodes 才能以 80% power 检测约 11.5–12pp 差异；开环视觉指标不预测闭环成功 | [S12] | 评测噪声的定量证据 |
| F9 | 任务 `info.json` 提供 `score_steps` 与人类干扰说明。Unlock：抓起锁 30 / 拧钥匙 30 / 拨铁环 40；人类会「把锁向左移动」或「中途把锁拿走」。PlugInEthernet：抓网线 30 / 抓网口 30 / 插入 40；人类会移开网线/插口。ColorArrangement：按颜色归位 | [S17][S18][S19] | 完成检测/干扰检测的天然弱标签 |
| F10 | `get_action` 在 chunk 耗尽后才被调用，推理是纯等待；若单次 1s、chunk 16 步（0.53s），理论占空比约 35%，180s 里约 117s 在等推理 | [S7][S12] | 延迟是一等约束 |
| F11 | 挑战赛用 G1 + Dex1-1 1D 平行夹爪；G1 可选 Dex3-1 7DOF、Dex5 20DOF、Livox MID-360、深度相机，但均未暴露在挑战 API；数据集中 Dex1 开合约 5.5、闭合 0.0 | [S7][S9][S10][S38] | 区分「硬件可选」与「API 可用」 |
| F12 | 数据集还有 `state_torso`、`state_d435`、`left_leg/right_leg`、`recomputed_ee_valid` 等 API 不暴露的离线字段；可用于离线标定/教师信号，不能在线依赖 | [S10] | 离线特权信息 |
| F13 | 头部双目水平 FOV 由 fx≈273、640px 反推约 100°；1m 处 0.5px 视差误差对应约 3cm 深度误差，2m 处约 12cm | [S14] + 计算 | 适合对象级粗定位，不适合毫米级插入 |
| F14 | ROS 2 的时间同步/`tf2` 语义、端到端延迟分析、主动感知 VLA、对象级/功能 SLAM、VGGT 系列、视觉伺服、测试时适应均有公开参考 | [S20]–[S35] | 用于方案对照，不代表可直接套用 |

### 1.2 来源清单

- [S1] UniBot World Challenge 官方站：https://unibot.unitree.com/
- [S2] 赛事/任务页：https://unibot.unitree.com/challenges.html
- [S3] 排行榜页：https://unibot.unitree.com/leaderboard.html （显示 Coming Soon）
- [S4] 榜单 JSON：https://unibot.unitree.com/leaderboard_data.json （占位）
- [S5] 中文参赛手册（飞书）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- [S6] 英文参赛手册（飞书）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- [S7] 提交模板与接口 README：https://github.com/unitreerobotics/unibot_submission
- [S8] 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S9] HangCup 数据集卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- [S10] HangCup `info.json`：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json
- [S11] Kinetic Blocks 数据摘要：https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge
- [S12] TabTabTab 复盘博客（2026-12-18）：https://tabtabtab.ai/blog/unibot-challenge
- [S13] Unitree sim IsaacLab 相机标定文档：https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/doc/camera_calibration.md
- [S14] G1-D 标定 JSON：https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/calib/uniclib_calibration_g1_d.json
- [S15] `uni_calib` 标定工具：https://github.com/unitreerobotics/uni_calib
- [S16] G1 D435 深度相机文档：https://support.unitree.com/home/en/G1_developer/depth_camera_instruction
- [S17] Unlock 任务信息：https://unibot.unitree.com/tasks_v2/unlock/info.json
- [S18] PlugInEthernet 任务信息：https://unibot.unitree.com/tasks_v2/plug_in_ethernet/info.json
- [S19] ColorArrangement 任务信息：https://unibot.unitree.com/tasks_v2/color_arrangement/info.json
- [S20] VGGT 项目页：https://vgg-t.github.io/
- [S21] VGGT-DP：https://arxiv.org/html/2509.18778v2
- [S22] eVGGT：https://arxiv.org/html/2509.15880v2
- [S23] OmniVGGT：https://arxiv.org/abs/2511.10560 ；https://github.com/Livioni/OmniVGGT-official
- [S24] ROS 2 `message_filters` 时间同步：https://docs.ros.org/en/rolling/p/message_filters/message_filters.time_synchronizer.html
- [S25] ROS 2 `tf2` 概念：https://docs.ros.org/en/humble/Concepts/Intermediate/About-Tf2.html
- [S26] ROS 2 端到端延迟分析：https://arxiv.org/html/2101.02074v3
- [S27] ActiveVLA（CVPR 2026）：https://openaccess.thecvf.com/content/CVPR2026/html/Liu_ActiveVLA_Injecting_Active_Perception_into_Vision-Language-Action_Models_for_Precise_3D_CVPR_2026_paper.html
- [S28] SaPaVe（CVPR 2026）：https://openaccess.thecvf.com/content/CVPR2026/papers/Liu_SaPaVe_Towards_Active_Perception_and_Manipulation_in_Vision-Language_Action_Models_CVPR_2026_paper.pdf
- [S29] OpenSplatGraph：https://arxiv.org/pdf/2610.07569
- [S30] Functional-SLAM：https://arxiv.org/html/2609.07497
- [S31] SuperMap：https://arxiv.org/html/2608.22896
- [S32] G-PSMR 测试时 OOD 恢复：https://pmc.ncbi.nlm.nih.gov/articles/PMC13605168
- [S33] DIRECCT 单目视觉伺服：https://vilama-workshop.github.io/ViLaMA%20CRS/14_DIRECCT.pdf
- [S34] StageCraft：https://arxiv.org/html/2603.20659v3
- [S35] PAIR-VLA：https://arxiv.org/html/2605.13105v1
- [S36] Unitree sim IsaacLab 仓库：https://github.com/unitreerobotics/unitree_sim_isaaclab
- [S37] xr_teleoperate（头部相机/遥操作参考）：https://github.com/unitreerobotics/xr_teleoperate
- [S38] Unitree G1 开发者文档：https://support.unitree.com/home/en/G1_developer

> 检索说明：直接 `curl` 官方站点可能触发 EdgeOne 返回中文挑战页壳；本次通过 `webfetch` / `r.jina.ai` 获取正文与任务 JSON。TabTabTab 页面为 JS SPA，直接抓取仅得壳页，全文通过 `r.jina.ai` 获取。官方榜单尚未正式发布，F6 仅作弱证据；F13 的 FOV/误差是计算值，不是官方声明。

### 1.3 已有公开结果与本轮基线

| 来源 | 设置 | 结果 | 用途 |
|---|---|---|---|
| TabTabTab [S12] | 32 任务真机评测（2026-10-23），8 机器人 / 24 H20 | 31.6% 成功率 / 52.1 进度分；完成检测 17%→90%；步骤选择 93.7%；ColorArrangement 整任务 0/100 vs 子任务 31/100 | 最强公开基线；说明子任务/完成检测与延迟是主要杠杆 |
| TabTabTab 噪声实验 [S12] | 同一 checkpoint、同一场景重复 | 成败翻转率约 17%；20 episodes 波动 ±15pp；100 episodes 可检测约 11.5–12pp | 实验样本量纪律 |
| 占位排行榜 [S3][S4] | 官方榜单未发布，JSON 为占位 | 头部 MolmoAct2 29.7%/39.0、WALL-OSS-0.5 28.5%/38.9、DreamZero 27.9%/37.9（成功率/步骤分） | 只能当分布参考；step/success 比恒约 1.31，不做任务级归因 |
| 本轮 SPAR-VLA | 尚无新真机结果 | 待验证；E1–E9 给出可证伪的验收指标 | 不把未跑的实验写成结论 |

## 2. 对第 5 轮判断的修正

| 第 5 轮判断 | 本轮修正 | 证据 |
|---|---|---|
| 没有官方相机标定，只能自监督/伪深度 | 官方 G1-D 标定公开；头双目已校正，基线 60.1mm；腕部 hand-eye 可用；仿真/真机同几何 | [S13][S14][S15] |
| WAM 只能离线 | TabTabTab 在线用 FLUX WAM（32 步规划/16 步服务/缓存），代价是算力；仍不作为小团队主路径 | [S12] |
| 可做高频视觉伺服 | `action_chunk_size` 固定、`get_action` 按 chunk 调用，真实 20Hz 伺服不可行；改为 chunk 级 2–4Hz 对齐 | [S7] |
| 数据集相机名与 API 相同 | 数据集 `head_stereo_left/right`、`wrist_left/right` vs API `cam_left_high/right_high`、`cam_left_wrist/right_wrist`；必须映射测试 | [S9][S10][S7] |
| 榜单可做任务级归因 | 占位数据 step/success 比恒约 1.31，不能做任务级推断；官方榜单未发布 | [S3][S4] |
| 数据集状态只有 API 那些 | 数据集还有 `state_torso`、`state_d435`、`left_leg/right_leg`、`recomputed_ee_valid`；离线可用，在线不可依赖 | [S10] |
| Dex1 夹爪开合范围未知 | 数据集中约 5.5（开）–0.0（闭）；用于残差阈值，需在线验证 | [S9][S10] |
| I4 跨本体手部先验可作增强 | 降为 parked：无 Dex3/Dex5 数据，API 也不支持；不阻塞主路径 | [S7][S38] |

## 3. SPAR-VLA 架构与 API 映射

### 3.1 组件

1. **TF-Bus**：标定 + URDF + 关节读数 -> 统一 TF 树；负责坐标系、时间戳、外参校验、回放。所有几何查询必须走它。
2. **Perception**：异步 2–5Hz；双目深度、2D/3D 检测、分割、跟踪、单目深度兜底、置信度；输出对象观测。
3. **TOS（Tabletop Object SLAM）**：对象级地图 + 场景图；数据关联、遮挡维护、动态更新、人类干扰因果检测。
4. **SGV（Scene-Graph Verifier）**：把 `score_steps` 解析成谓词；用几何/时序/VLM 复核计算每步完成概率与进度。
5. **Orchestrator**：episode 开始/子任务切换/低置信度时选择下一子任务；正常路径由 SGV 驱动，LLM 不做每步思考。
6. **Base VLA**：多任务真实演示微调；输出 action chunk；支持 `joint` 或 `ee`。
7. **CVA（Chunked Visual Alignment）**：精度阶段用腕相机/地图目标做短程笛卡尔对齐；每个 chunk 修正一次，2–4Hz。
8. **AWP（Active Wrist Perception）**：目标不可见/置信度低时做 1–2 次有界「探头」观察。
9. **HealthGuard / LatencyGuard**：夹爪故障、相机冻结、对象消失、干扰、超时、缓存、降级。
10. **Interface Harness**：metadata 校验、token 双处携带、多端口状态隔离、离线回放与 schema 测试。

### 3.2 数据流

```
                    ┌────────────────────────────────────────────┐
                    │                Eval Harness                │
                    │  N ports · get_action(obs) · 180s/task     │
                    └───────────────┬────────────────────────────┘
                                    │ obs (4 RGB, joints, EE, gripper, language)
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ SPAR-VLA Runtime                                                         │
│                                                                          │
│  TF-Bus (calib + URDF + joints) ──► T_base_cam, T_base_obj, timestamps   │
│         │                                                                │
│         ├──► Perception (async 2-5Hz): stereo depth, detect, segment,    │
│         │        track, monocular fallback, confidence                   │
│         │                                                                │
│         ├──► TOS: object map + scene graph                               │
│         │        nodes/edges, held/on/in/ordered, human interference     │
│         │                                                                │
│         ├──► SGV: score-step predicates, progress, completion,           │
│         │        temporal stability                                      │
│         │                                                                │
│         ├──► Orchestrator: LLM only at start/switch/ambiguous;           │
│         │        otherwise SGV-driven                                    │
│         │                                                                │
│         ├──► Base VLA: action chunk (16/32)                              │
│         │                                                                │
│         ├──► CVA: last-mile pose correction                              │
│         │                                                                │
│         ├──► AWP: bounded peeks                                          │
│         │                                                                │
│         └──► HealthGuard / LatencyGuard / Replay / Diagnostics           │
└──────────────────────────────────────────────────────────────────────────┘
```

### 3.3 TF 树与标定

```
base_link (AGV_link)
├── waist_yaw/roll/pitch (lower_body[12:15])
│   └── torso
│       └── head_link
│           ├── head_left  (T_link_cam)
│           └── head_right (T_link_cam)
├── left_arm_base -> ... -> left_wrist -> left_cam (T_wrist_cam)
└── right_arm_base -> ... -> right_wrist -> right_cam (T_wrist_cam)
```

对任意相机 $C$、父连杆 $P$、关节读数 $q$：

$$T_{B C}(q) = \mathrm{FK}(B \rightarrow P, q) \cdot T_{P C}$$

其中 $T_{P C}$ 来自官方标定（头部 `T_link_cam`，腕部 `T_wrist_cam`），$q$ 是 base 到父连杆之间的腰部/头部/手臂关节。EE 位姿用于交叉校验：

$$\hat{T}_{B,\mathrm{ee}} = \mathrm{FK}(B \rightarrow \mathrm{ee}, q_{\mathrm{arm}})$$

若 $\|\hat{p}_{B,\mathrm{ee}} - p_{B,\mathrm{ee}}^{\mathrm{obs}}\| > 5\mathrm{mm}$ 或旋转误差 $> 2^\circ$，优先使用观测 EE 位姿，并对腕相机外参估计一个修正 $T_{P C}' = T_{P C}\Delta T$；修正量用离线/开局少量样本求解，不进入高频循环。

**标定验证四步**：
1. **极线**：头部双目已校正，ORB/SIFT 匹配的 $|y_l-y_r|$ 应 < 1px；否则用标定参数重新 `undistort + rectify`。
2. **重投影**：把桌角/夹爪/已知标记投影到图像，重投影误差 < 5px。
3. **EE 一致性**：FK EE 与观测 EE 的位置/旋转误差在阈值内；否则用观测 EE + 腕相机修正。
4. **头腕一致性**：同一物体在头部双目与腕部单目中的三角化/反投影位置应一致（< 3cm）；否则检查 hand-eye 或时间同步。

**失败降级**：若标定验证失败，TOS 退化为**相对几何/2D 关系图**（不输出绝对米制位姿），CVA 只用腕部 2D 误差，SGV 只用序关系谓词；同时在日志中标记 `calib_degraded`，不静默使用错误外参。

### 3.4 metadata 与 get_action 伪代码

```python
class SPARPolicy:
    metadata = {
        "control_space": "ee",          # 或 "joint"；按基线选择；CVA 在 ee 下最简单
        "obs_delta_indices": {
            "observation.language": [0],
            "observation.images.cam_left_high": [0],
            "observation.images.cam_right_high": [0],
            "observation.images.cam_left_wrist": [-2, 0],
            "observation.images.cam_right_wrist": [-2, 0],
            "observation.state.left_arm": [-4, -2, 0],
            "observation.state.right_arm": [-4, -2, 0],
            "observation.state.left_gripper": [-4, -2, 0],
            "observation.state.right_gripper": [-4, -2, 0],
            "observation.state.left_ee_pose_gripper_base": [0],
            "observation.state.right_ee_pose_gripper_base": [0],
            "observation.state.lower_body": [0],
        },
        "image_resize": {                # 按基线显存/延迟设置；腕部精度阶段可保留更高分辨率
            "observation.images.cam_left_high": [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist": [240, 320],
            "observation.images.cam_right_wrist": [240, 320],
        },
        "action_chunk_size": 16,         # 服务 16 步；内部可规划 32 步并缓存
        "token": TOKEN,
    }

    def reset(self):
        self.tf = TFBus(calib=G1D_CALIB, urdf=G1_URDF)
        self.perception = PerceptionAsync()
        self.map = TabletopObjectSLAM(task_info=TASK_INFO)
        self.sgv = SceneGraphVerifier(TASK_INFO)
        self.orchestrator = SubtaskOrchestrator()
        self.policy = BaseVLA()
        self.cva = ChunkedVisualAligner()
        self.awp = ActiveWristPerception()
        self.health = HealthGuard()
        self.cache = ChunkCache()
        self.port_state = PortState()

    def get_action(self, obs):
        obs = self.tf.normalize(obs)          # 数据集/API 相机名映射、shape/dtype 校验
        self.tf.update(obs)                   # TF 树、时间戳、stale 标记
        self.health.observe(obs)
        self.map.update_async(obs, self.tf)   # 异步；本调用用最近快照

        if self.orchestrator.need_update(obs, self.map, self.health):
            self.orchestrator.update(obs, self.map, self.sgv)

        chunk = self.cache.get_or_compute(
            obs, self.orchestrator.subtask,
            lambda: self.policy(obs, self.orchestrator.subtask),
        )
        chunk = self.contact.constrain(obs, chunk)       # DexContact 状态机
        chunk = self.map.safety_filter(obs, chunk)       # 地图级碰撞/越界/干扰

        if self.awp.should_peek(obs, self.map, self.orchestrator.subtask):
            self.awp.peek(obs, self.map, self.tf)        # 有界观察，更新地图

        if self.cva.should_align(obs, self.orchestrator.subtask, self.map):
            chunk = self.cva.overlay(obs, chunk, self.map, self.tf)

        done, progress = self.sgv.evaluate(obs, self.map, self.orchestrator.subtask)
        if done:
            self.orchestrator.advance(obs, self.map, progress)

        risk = self.health.predict(obs, chunk, self.map)
        if risk > TAU_RISK:
            chunk = self.health.recover(obs, chunk, self.map, risk)

        chunk["meta.token"] = TOKEN
        self.cache.store(chunk, obs, self.orchestrator.subtask)
        return chunk
```

**接口要点**：
- `metadata.token` 与返回 chunk 的 `meta.token` 双处携带；`reset()` 清空端口状态、地图、缓存、TF 时间戳。
- 观测键名映射表放在 `TFBus.normalize`，并在启动时做一次自检；禁止在策略内部散落硬编码。
- 动作 chunk 的每个元素形状/范围按 README 校验；`pivot` 仅做安全限幅，不做额外语义。
- 多端口：共享模型实例，`port_state` 按端口隔离；批处理按 deadline 调度，超时返回安全 chunk。

### 3.5 多端口与状态隔离

- 每个端口独立：TF 时间戳、对象地图、子任务、缓存、健康状态、随机种子。
- 共享：模型权重、标定、任务 info、感知模型；批处理队列按 deadline 合并请求。
- 端口号连续；启动时逐个 bind 并做一次 `reset()` 自检；任一端口异常不影响其他端口。
- 记录每端口 p50/p95 延迟、超时率、动作饱和率、相机冻结次数、地图置信度；用于赛后复盘。

## 4. 关键算法

### 4.1 标定验证与双目深度

**视差与深度**：

$$d = \frac{f_x b}{Z}, \qquad \sigma_Z \approx \frac{Z^2}{f_x b}\sigma_d$$

取 $f_x \approx 273$ px、$b = 0.0601$ m、$\sigma_d = 0.5$ px：

| $Z$ | 视差 $d$（px） | $\sigma_Z$（0.5px） |
|---|---|---|
| 0.5 m | 32.8 | 0.76 cm |
| 1.0 m | 16.4 | 3.04 cm |
| 2.0 m | 8.2 | 12.19 cm |

**结论**：头部双目适合「对象在哪、谁在谁左边、是否被拿走、是否在容器附近」，不适合「插头是否对准孔」。后者交给 CVA 的腕部 2D/局部几何。

**实现**：
- 输入用已校正的 `head_stereo_left/right`；若评测图像未校正，按标定做 `undistort + rectify`，并重新计算校正后的内参。
- 匹配器：SGBM（快、可解释）或 RAFT-Stereo/Fast-FoundationStereo（稳、需 GPU）；输出视差 + 置信度。
- 后处理：左右一致性检查、置信度阈值、5×5 中值滤波、多帧融合（对象级而非像素级）。
- 兜底：弱纹理/透明/反光时，用单目深度基础模型（Depth Anything V2 / UniDepth / VGGT）给相对深度，用桌平面/已知物体尺寸恢复尺度；只在 TOS 中作为低置信度观测，不用于硬判定。
- 透明/细长物体（注射器、网线、钥匙）单列评测；SGV 对这些对象优先用腕部 2D + 夹爪状态 + 时序，而不是头部深度。

### 4.2 TOS：桌面对象级 SLAM

**对象状态**：

$$x_i = [p_i, v_i, q_i, s_i, c_i, e_i, \mathrm{conf}_i, \mathrm{held}_i, t_i^{\mathrm{seen}}]$$

其中 $p_i$ 位置、$v_i$ 速度、$q_i$ 姿态、$s_i$ 尺寸、$c_i$ 类别、$e_i$ 外观嵌入、$\mathrm{conf}_i$ 置信度、$\mathrm{held}_i$ 夹持关系、$t_i^{\mathrm{seen}}$ 最近可见时间。

**预测/更新**（匀速 + 卡尔曼/EMA）：

$$p_i^- = p_i + v_i \Delta t, \qquad P_i^- = F P_i F^\top + Q$$

$$K = P_i^- H^\top (H P_i^- H^\top + R)^{-1}, \qquad p_i = p_i^- + K(z_i - H p_i^-)$$

**数据关联**（匈牙利）：

$$c_{ij} = \lambda_1 \|p_i - z_j\|_{\Sigma} + \lambda_2 \cos(e_i, e_j) + \lambda_3 \mathbf{1}[c_i \neq c_j] + \lambda_4 \mathbf{1}[\text{inconsistent relation}]$$

- 3D 距离用马氏距离；外观用 DINO/CLIP 嵌入；类别用检测器标签；关系一致性用「是否同时在桌上/容器内」。
- 遮挡：未观测时 `conf ← γ conf`，低于阈值删除；重现时用外观 + 位置做对象级回环。
- 堆叠：用点云高度/遮挡顺序建立 `on` 边；不确定时保留多假设，SGV 用概率。

**场景图**：

$$G_t = (V_t, E_t)$$

- 节点：对象、左右夹爪、桌平面、容器、人/手（若检测到）。
- 边：`on(obj, table)`、`in(obj, container)`、`left_of(a,b)`、`near(a,b)`、`held_by(obj, gripper)`、`aligned(obj, target)`、`inserted(plug, port)`、`moved_since(obj, t0)`。
- 属性：位姿、bbox3D、置信度、状态（开/闭、折/未折、插入/未插入）、颜色、材质、可见性。
- 查询 API：`get(label, side)`、`relation(a,b)`、`objects_in(region)`、`predicate(step)`。

**关键关系判定**：
- `held(obj, gripper)`：夹爪闭合 + 对象中心到夹爪距离 < ε + 对象随 EE 运动；夹爪开合范围用 Dex1 的 5.5–0.0 校准。
- `on(obj, table)`：$|z - z_{\mathrm{table}}| < \epsilon$ 且 xy 在桌面多边形内。
- `in(obj, container)`：点/bbox 在容器体积内；容器可变形时用开口平面 + 深度。
- `ordered([a,b,c], axis)`：坐标排序；用于 ColorArrangement。
- `inserted(plug, port)`：相对位姿在容差内 + 短时稳定 + 夹爪释放；用于 PlugInEthernet。
- `turned(key, angle)`：姿态变化超过阈值；用于 Unlock。
- `folded(towel, k)`：角点/折痕几何；不确定时用 VLM 复核。

**人类干扰因果检测**：
- 因果掩码：被夹持/接触的物体、机器人指令可解释的运动。
- 外部运动：$\|v_i\| > v_{\mathrm{thr}}$ 且不在因果掩码内；连续 3 帧确认。
- 人检测：头部视角的人/手检测 + 与对象距离；只作为软证据。
- 响应：更新地图 -> 冻结当前子任务 -> 重新定位 -> 重规划；目标消失则搜索/恢复/放弃；人靠近则降速/保持。不宣称硬安全。

### 4.3 SGV：场景图验证器与 score-step 弱监督

**score_steps 解析**：把任务 info 的步骤转成谓词 DSL：

```yaml
task: unlock
steps:
  - id: grasp_lock
    weight: 30
    predicate: held(lock, gripper) and lift(lock, 0.05)
  - id: turn_key
    weight: 30
    predicate: turned(key, 45deg)
  - id: flip_ring
    weight: 40
    predicate: flipped(ring)
```

**完成判定**：

$$\mathrm{done}_k(t) = \mathbf{1}\left[\bigwedge_{\tau=t-W}^{t} \mathrm{pred}_k(\tau)\right]$$

$W$ 取 0.5s（15 帧）抑制抖动；可加迟滞（进入阈值高、退出阈值低）。

**弱监督进度标签**：公开数据以成功演示为主（先用 I7 数据健康分过滤异常/失败片段），因此对每个 episode 计算每个谓词首次持续为真的时间 $t_k$；若 $t_1 \le t_2 \le \dots \le t_K$，则帧 $t$ 的进度标签为

$$\mathrm{prog}(t) = \sum_{k:\, t_k \le t} w_k \Big/ \sum_k w_k$$

若首达时间不单调（检测噪声/回退），用 DTW 对齐到规范序列，或拟合单调 HMM；只保留高置信片段训练。

**验证器**：
- 输入：TOS 场景图特征（对象位姿、关系、置信度、可见性）+ 夹爪状态 + 动作历史 + 少量视觉 token。
- 输出：每步完成概率 $\hat{p}_k$ 与进度 $\hat{\mathrm{prog}}$。
- 损失：BCE（每步）+ 进度回归/排序；几何谓词作为强特征，VLM 只在歧义样本上做教师。
- 推理：毫秒级；正常路径不调用 LLM。只有 $\max_k \hat{p}_k$ 在阈值附近或谓词冲突时，才用 VLM 复核（带超时）。

**为什么值得**：TabTabTab 的完成检测从 17% 到 90% 是最大单点收益之一；若每步正确率 0.9，5 步全对约 $0.9^5 \approx 59\%$，提升到 0.97 则约 $0.97^5 \approx 86\%$（示意，非精确任务模型）。SGV 把「每秒一次大模型猜测」变成「毫秒级几何查询 + 低置信度才复核」，既提准确率又省时间。

### 4.4 CVA：chunk 级视觉对齐

**适用阶段**：插入、拧钥匙、拨铁环、拉拉链、注射器对准、堆叠最后几厘米。**不适用**：大范围搬运、抓取接近、需要基础策略语义的阶段。

**误差与轨迹**：设目标位姿 $T_{\mathrm{target}}$、当前 EE 位姿 $T_{\mathrm{ee}}$：

$$e = \log\left(T_{\mathrm{target}}^{-1} T_{\mathrm{ee}}\right) \in \mathfrak{se}(3)$$

$$T_{\mathrm{ee}}(k+1) = T_{\mathrm{ee}}(k)\exp\left(\alpha e_k \Delta t\right)$$

对线速度/角速度限幅，并对工作空间/桌面上方做约束。动作空间：
- `ee`：直接输出位姿目标；
- `joint`：用解析/学习 IK 转关节目标，保留当前肘部构型。

**与基础策略融合**：

$$a = (1-\beta)a_{\mathrm{base}} + \beta a_{\mathrm{cva}}, \qquad \beta = \beta_0 \cdot \mathrm{conf}_{\mathrm{map}} \cdot \mathrm{gate}_{\mathrm{phase}}$$

- 只在精度阶段、地图置信度高、基础动作未饱和时启用；$\beta_0$ 保守（如 0.3–0.6）。
- 每个 chunk 修正一次，等效 2–4Hz；不是 20Hz IBVS。
- 最多 3–5 次修正；若误差不降/振荡，回退基础策略或 hold。
- 用腕部 2D 误差 + 深度/尺度做观测；透明/细长目标用边缘/关键点，不依赖稠密深度。

### 4.5 AWP：有界主动腕部观察

**触发**：目标未检测到、位姿协方差高、遮挡、透明/细长、插入前置信度低。

**候选视角**：围绕当前腕部位姿的小幅库（±5cm、±15°），做碰撞/工作空间检查；对每个候选估计：

$$U(v) = \mathbb{E}[\mathrm{IG}(v)] - \lambda T(v) - \mu R(v)$$

信息增益用分割熵/目标可见性/预期检测置信度近似；$T(v)$ 为运动时间，$R(v)$ 为碰撞/干扰风险。

**执行**：选 $U$ 最大且超过阈值的视角，移动 3–5 帧，更新 TOS，回到原轨迹或继续；每个子任务最多 1–2 次，单次 1–2s；若无增益立即放弃。主动感知是「有界探头」，不是持续搜索。

### 4.6 人类干扰检测与恢复

- **因果掩码**：被夹持/接触的物体、机器人指令可解释的运动；其余对象的速度异常视为外部干扰。
- **检测**：$\|v_i\| > v_{\mathrm{thr}}$ 且连续 3 帧；结合人/手检测与对象距离，降低误报。
- **恢复**：更新地图 -> 冻结子任务 -> 重新定位目标 -> 重规划；目标被拿走则搜索/切换/放弃；人靠近则降速/保持。
- **测试集**：按任务 info 的人为干扰说明构造 2 个变体/任务（如 Unlock 的「锁左移」「拿走锁」，PlugInEthernet 的「移开网线」「移开插口」）；报告检测 AUROC、恢复成功率、误报率。
- **边界**：不宣称硬安全；只做软降速/保持/重规划。

### 4.7 Duty-cycle-aware serving

设 chunk 大小 $C$、控制频率 $f=30$Hz、单次推理 $T_{\mathrm{inf}}$，则 chunk 时长 $T_{\mathrm{chunk}} = C/f$，无重叠时占空比

$$D = \frac{T_{\mathrm{chunk}}}{T_{\mathrm{chunk}} + T_{\mathrm{inf}}}$$

180 秒内有效运动时间约 $180D$：

| $T_{\mathrm{inf}}$ | $C$ | $T_{\mathrm{chunk}}$ | $D$ | 180s 内运动 |
|---|---|---|---|---|
| 0.3s | 16 | 0.53s | 64% | 115s |
| 0.5s | 16 | 0.53s | 52% | 93s |
| 1.0s | 16 | 0.53s | 35% | 63s |
| 0.3s | 32 | 1.07s | 78% | 140s |
| 1.0s | 32 | 1.07s | 52% | 93s |

**含义**：
- 推理是纯等待，不能靠「多卡并行」在同一端口内隐藏；只能靠更快的模型/验证器、缓存、批处理、蒸馏/量化/TensorRT。
- SGV 毫秒级、感知异步，不会像每秒 LLM 那样吃掉占空比；这是「几何验证器」相对「LLM 编排器」的隐性优势。
- chunk 越大占空比越高，但反应越慢；接触/精度阶段用 16，运输阶段可内部规划 32 并分两次服务。
- 缓存必须校验观测一致性（EE/夹爪/场景图变化），否则回退重算；超时返回安全 chunk。

### 4.8 SAGE：score-step 对齐的数据引擎

1. **进度标签**：用 4.3 的首达时间/DTW 给 33k 成功 episode 打帧级进度；按任务分层抽检 5%。
2. **泛化增强**：
   - 背景替换：分割对象/桌面，替换背景纹理，保持几何/光照一致；VLM/几何一致性过滤。
   - 干扰物插入：从其他任务粘贴物体到合理位置，确保不遮挡目标；带 2D/3D 标签。
   - 未见物体替换：同类别不同外观的 3D 资产/图像合成；训练「按功能/关系选物」而不是「记颜色」。
   - 人手叠加：MANO/真实手部图像合成，模拟伸取/移动；用于干扰检测与安全降速。
   - 相机抖动：小幅外参/FOV 扰动，模拟标定个体差异；评测相机固定，扰动不宜过大。
3. **硬负例**：DINO/CLIP 相似但功能不同的物体；同功能不同外观；训练策略忽略干扰物、关注目标关系。
4. **质量控制**：几何一致性（双目/分割）、VLM 过滤、少量真机验证；增强数据不替代真实数据，只做加权补充。
5. **训练**：多任务 VLA + 辅助 SGV 头；数据权重按任务/质量/增强类型；离线完成，不进入在线循环。

### 4.9 可选：几何蒸馏 adapter

- 教师：VGGT/OmniVGGT/MASt3R 离线提取几何 token/深度/位姿；学生：eVGGT/GeoAlign 或轻量点云编码器。
- 蒸馏损失：几何 token 对齐 + 相对位姿/深度辅助损失；与 VLA 动作损失联合训练。
- 在线只跑学生（目标 <20ms/帧，2–5Hz）；教师不进在线路径。
- 资源：1–2 张 GPU、2–4 周；若 TOS 的解析几何已够用，先砍掉。

## 5. 创新点清单（持续迭代 · 第 6 版）

> 每条包含：动机 / 与现有方案差异 / 技术可行性 / 资源 / 落地步骤 / 风险。I9 为可选；资源不足时先砍 I9，保 I1–I4。

### I1 TF-Bus：官方标定 + URDF + 时间同步 + 回放

- **动机**：4 路相机、双臂、腰部、EE 的坐标/时间错配是静默 0% 的主因；官方标定公开但需要验证。
- **差异**：不是再训模型，而是把几何/时间/回放做成契约；所有模块共享一棵 TF 树，禁止各自估外参。
- **可行性**：纯工程 + 标定文件；离线回放即可验证。
- **资源**：1 名工程师 1–2 周；CPU/单卡。
- **步骤**：S1 解析标定/URDF；S2 相机名映射与自检；S3 极线/重投影/EE 一致性；S4 时间戳/stale；S5 MCAP/Parquet 回放；S6 8 端口隔离测试。
- **风险**：评测机器人个体差异；标定退化时必须显式降级，不能静默。

### I2 TOS：桌面对象级 SLAM 与持久场景图

- **动机**：长时程需要跨时间对象状态；单帧检测无法回答「钥匙在哪」「谁被移动了」。
- **差异**：固定基座，不做全量 SLAM/回环；做对象级地图 + 关系图 + 动态更新。
- **可行性**：标定双目 + 检测/分割/跟踪已成熟；2–5Hz 异步足够。
- **资源**：1–2 张 GPU 训练检测/关联；在线 CPU/单卡；3–4 周。
- **步骤**：S1 对象观测 schema；S2 数据关联/卡尔曼；S3 遮挡/回环；S4 场景图谓词；S5 人类干扰因果；S6 离线地图精度评测。
- **风险**：透明/反光/细长失效；遮挡/堆叠错配；地图漂移。缓解：置信度、多假设、腕部复核、相对几何降级。

### I3 SGV：score-step 谓词 + 弱监督完成检测

- **动机**：完成检测 17%→90% 是最大单点收益；LLM 每秒调用太慢。
- **差异**：用几何谓词 + 弱监督验证器替代每步 LLM；LLM 只做初始解析/歧义复核。
- **可行性**：32 任务 info 有 score_steps；成功 episode 可生成首达标签；毫秒级推理。
- **资源**：1 张 GPU 训练验证器；2–3 周；需人工抽检谓词。
- **步骤**：S1 解析 score_steps；S2 首达/DTW 标签；S3 训练验证器；S4 时序稳定/迟滞；S5 接入编排；S6 100-episode A/B。
- **风险**：谓词定义错/任务特定捷径；完成误判导致提前切步。缓解：保守阈值、VLM 复核、可回退。

### I4 CVA：chunk 级视觉对齐

- **动机**：固定 chunk + 1s 调用使 20Hz 伺服不可行；但精密任务需要 last-mile 反馈。
- **差异**：每个 chunk 修正一次（2–4Hz），低增益融合基础策略，只在精度阶段启用。
- **可行性**：腕相机 + 标定 + IK/EE 控制；无需额外硬件。
- **资源**：1 名工程师 2–3 周；在线 <10ms。
- **步骤**：S1 目标位姿/2D 误差；S2 误差 twist/限幅；S3 IK/EE 映射；S4 融合/门控；S5 插入/拧钥匙 A/B；S6 振荡/回退测试。
- **风险**：透明/细长目标检测不稳；过度覆盖导致振荡。缓解：低增益、最多 3–5 次、误差不降即回退。

### I5 AWP：有界主动腕部观察

- **动机**：遮挡、透明、未见物体下，固定视角可能看不到关键几何。
- **差异**：不是持续搜索，而是 1–2 次有界探头；用信息增益/时间/风险选择视角。
- **可行性**：腕部小幅运动 + 碰撞检查；1–2s/次。
- **资源**：复用 TOS/感知；1–2 周。
- **步骤**：S1 候选视角库；S2 效用函数；S3 碰撞/工作空间检查；S4 探头/回退；S5 遮挡任务评测。
- **风险**：探头浪费时间/碰撞；信息增益估计不准。缓解：严格预算、无增益即放弃、只在低置信度触发。

### I6 人类干扰因果检测与恢复

- **动机**：5 类泛化含人为干扰；任务 info 明确给出干扰方式；误把「人移动」当「自己失败」会触发错误恢复。
- **差异**：用机器人因果掩码 + 对象速度 + 人/手检测，区分外部干扰与自身运动。
- **可行性**：TOS 已有对象速度/夹持关系；人检测可用轻量模型。
- **资源**：1 张 GPU；2 周；需构造干扰测试集。
- **步骤**：S1 因果掩码；S2 外部运动检测；S3 人/手检测；S4 重定位/重规划；S5 干扰测试集评测。
- **风险**：误报/漏报；无硬安全认证。缓解：软降速/保持、保守阈值、只做日志/重规划。

### I7 Duty-cycle-aware serving

- **动机**：1s 调用 + 16 步 chunk 可能让 180s 里一半以上在等推理；这是被忽视的胜负手。
- **差异**：把占空比作为一等指标；快验证器、异步感知、缓存、批处理、蒸馏/量化；不把重 LLM 放进每步。
- **可行性**：服务端工程 + 模型加速；TabTabTab 已验证 16/32 缓存模式。
- **资源**：1 名工程师 1–2 周；需 8 端口压测。
- **步骤**：S1 埋点 p50/p95/占空比；S2 缓存/一致性校验；S3 批处理/deadline；S4 超时降级；S5 8 端口压测。
- **风险**：缓存过期导致动作错位；批处理尾延迟。缓解：观测一致性校验、deadline 优先、超时安全 chunk。

### I8 SAGE：score-step 对齐的数据引擎

- **动机**：33k 成功 episode 没有帧级进度标签；5 类泛化需要针对性增强。
- **差异**：用首达/DTW 生成进度标签；背景/干扰物/未见物体/人手增强；硬负例挖掘。
- **可行性**：离线处理；LeRobot 数据 + 合成；无需真机。
- **资源**：2–3 张 GPU；3–4 周；存储/带宽。
- **步骤**：S1 进度标签；S2 增强管线；S3 硬负例；S4 质量过滤；S5 训练对比；S6 泛化评测。
- **风险**：合成不真实/标签噪声；增强过拟合。缓解：几何/VLM 过滤、真实数据权重更高、少量真机验证。

### I9 几何蒸馏 adapter（可选）

- **动机**：基础 VLA 的几何先验不足；VGGT 系列强但重。
- **差异**：离线教师蒸馏到轻量学生；在线只跑学生，2–5Hz。
- **可行性**：eVGGT/GeoAlign/OmniVGGT 已有开源；需 GPU。
- **资源**：1–2 张 GPU；2–4 周。
- **步骤**：S1 教师特征；S2 学生蒸馏；S3 与 VLA 融合；S4 消融。
- **风险**：蒸馏损失不迁移；在线收益不抵复杂度。缓解：先做小任务消融，无收益即砍。

### I10 ROS 风格诊断/回放/多端口

- **动机**：8 机器人并行、setup bug、17% 翻转率要求可复现与可诊断。
- **差异**：把 TF/时间/QoS/回放/诊断/端口隔离做成运行时契约，而不是赛后补日志。
- **可行性**：纯工程；MCAP/Parquet + 结构化日志。
- **资源**：1 名工程师 1–2 周。
- **步骤**：S1 事件 schema；S2 回放工具；S3 诊断面板；S4 多端口压测；S5 CI 门禁。
- **风险**：日志开销/隐私；回放与在线不一致。缓解：采样、脱敏、固定版本。

## 6. 实验设计与验收指标

> 评测纪律：TabTabTab 测得 17% 场景翻转率，100 episodes 才能检测约 12pp 差异。小规模实验只做方向性筛选；任何「提升」必须报告样本数、置信区间和闭环结果，不能拿开环 loss 代替。32 任务 × 100 episodes 成本高，迭代期用 5–8 个代表任务 + 20–30 episodes，最终版再扩到全量。

| 实验 | 目的 | 最小设计 | 验收指标 |
|---|---|---|---|
| E1 接口/TF/回放 | 保证能跑、可复现 | `example_env` + 100 episodes 回放 + 8 端口并发 | schema/token 100%；相机名映射 100%；状态隔离 0 串扰；回放可重复 |
| E2 标定/双目 | 验证 I1 | 极线/重投影/EE 一致性；0.5/1/2m 深度误差 | 极线 <1px；重投影 <5px；FK EE <5mm/2°；1m 深度误差 <3cm（0.5px） |
| E3 TOS/场景图 | 验证 I2 | 100 episodes 对象关联/位姿；遮挡/堆叠子集 | 关联 F1 ≥0.9；0.5–1m 位置误差 <3cm；遮挡恢复率 ≥80% |
| E4 SGV | 验证 I3 | 32 任务谓词抽检；100 episodes 闭环；对比整任务提示 | 完成检测 F1 ≥0.85；进度 MAE <10%；步骤选择 ≥90%；闭环成功率/进度 ≥ +10pp |
| E5 CVA | 验证 I4 | 插入/拧钥匙/拨环子集；100 episodes A/B | 精密子任务成功率 ≥ +10pp；修正延迟 <100ms；无持续振荡 |
| E6 AWP | 验证 I5 | 遮挡/透明/细长子集；探头预算 1–2 次 | 检测/位姿提升 ≥10pp；单次 <2s；误触发 <10% |
| E7 人类干扰 | 验证 I6 | 按 info 构造 2 变体/任务；100 episodes | 干扰检测 AUROC ≥0.85；恢复成功率提升；误报 <10% |
| E8 Duty-cycle/serving | 验证 I7 | 8 端口并发；16/32 chunk；缓存 | p95 <1.2s；占空比 >50%；超时率 <1%；缓存不一致 0 |
| E9 32 任务总评 | 验证整体 | 全任务 100 episodes（或分层抽样 + 置信区间） | 报告成功率/进度/5 类泛化分解；目标 >35% 成功率或较基线 +10pp |

**消融顺序**：Base → +I1 → +I3 → +I4 → +I2 → +I6 → +I5 → +I7 → +I8 → +I9。每一步只加一个变量；保留失败日志；若 I3/I4 已吃掉主要收益，I2/I5/I9 降级为可选。

**证伪条件**：
- 标定验证后 0.5m 深度误差仍 >3cm 或位姿误差 >5°，TOS 退化为相对几何，CVA 只用 2D。
- SGV 在留出任务上完成 F1 <0.7，则不用于编排，只做日志/提示。
- CVA 在 100 episodes 上精密子任务提升 <10pp 或振荡率 >10%，则关闭。
- 人类干扰误报 >20%，则只记录不控制。
- 地图更新 p95 >100ms，则降采样/降频。

## 7. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| 官方标定是名义值，评测机器人个体差异 | 中高 | 外参/尺度误差 | 开局极线/重投影/EE 校验；腕部自标定；失败降级为相对几何 |
| 透明/反光/细长物体双目失效 | 高 | TOS/CVA 噪声 | 单目兜底、腕部 2D/关键点、时序/夹爪状态；单列评测；不用于硬判定 |
| 对象关联/遮挡/堆叠错配 | 中高 | 场景图错误 | 3D+外观+关系多特征；多假设；置信度衰减；重检测回环 |
| SGV 谓词定义错/任务捷径 | 中 | 提前/延迟切步 | score_steps 弱监督 + 人工抽检；时序稳定；VLM 复核；可回退 |
| CVA 过度覆盖/振荡 | 中 | 接触失败 | 低增益、精度阶段门控、最多 3–5 次、误差不降即回退 |
| 人类干扰误报/漏报 | 中 | 错误恢复/安全 | 因果掩码 + 3 帧确认 + 人检测；软降速/保持；不宣称硬安全 |
| 1s 调用/8 端口并发 | 中高 | 超时、占空比低 | 快验证器、异步感知、缓存/一致性校验、批处理、蒸馏/量化、8 端口压测 |
| 17% 翻转率使小改进不可信 | 高 | 错误结论 | 100-episode benchmark；固定种子/版本；置信区间；分层报告 |
| 合成数据不真实/标签噪声 | 中 | 训练负迁移 | 几何/VLM 过滤；真实数据权重更高；少量真机验证 |
| 在线模块过多/延迟叠加 | 中高 | 180s 预算被吃掉 | 只保留 I1–I4 主路径；I5/I6/I9 可关闭；所有模块有超时/降级 |
| 评测器/相机名/端口 setup bug | 中 | 直接 0% | I1 自检；回放；多端口隔离；启动日志；shadow 校验 |

**最大风险**：几何底座「看起来很美，但精度不够」——头部双目约 3cm@1m，透明/细长物体可能直接失效；场景图关联在遮挡/堆叠/人为移动下可能错配；SGV 谓词错误会把完成判反；CVA 过度覆盖会引入振荡。缓解的核心不是再加模块，而是**分层降级**：标定失败 -> 相对几何；深度失败 -> 腕部 2D/单目；SGV 低置信 -> VLM/LLM 复核；CVA 不降误差 -> 回退基础策略。任何增强都必须可关闭。

## 8. 落地里程碑

- **第 1 周**：TF-Bus、标定解析/验证、相机名映射、离线回放、8 端口骨架；跑通 `example_env`。
- **第 2 周**：双目深度、检测/分割/跟踪、TOS 对象地图与场景图；离线地图精度评测。
- **第 3 周**：SGV 谓词/弱监督标签/验证器；接入编排；完成检测 F1 评测。
- **第 4 周**：CVA、AWP；在插入/拧钥匙/拨环/堆叠子集做闭环 A/B；振荡/回退测试。
- **第 5 周**：人类干扰检测/恢复；SAGE 数据引擎；duty-cycle serving/缓存/压测。
- **第 6 周**：32 任务全量/分层评测；消融；失败复盘；确定比赛版本（只保留有正收益的模块）。

## 9. 一句话最值得押注

**本轮最值得押注：用官方标定双目构建桌面对象级 SLAM 场景图，把它作为完成判定、干扰检测和 last-mile 对齐的共同几何底座——它把长时程判断从每秒一次的大模型猜测变成毫秒级几何查询，并用 chunk 级视觉对齐补上精度，同时不违反固定 chunk 的远程 API 契约。**
<!-- ARTIFACT:END -->