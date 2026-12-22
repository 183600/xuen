# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：末端执行器控制 / 遥操作）· UniBot 迭代轮（接续状态文件 v3 LIFELINE）

> 检索日期：2026-12-22。状态文件 v3 的主轴是 H1 LIFELINE（官方 94 步进度账本+恢复式编排）与 H2 MOTION/CONTACT 编译器。本轮不换题：两个新词把“恢复/接触”统一到标定后的 SE(3) 末端位姿坐标（**H4 EE-NATIVE**），并把遥操作变成恢复数据引擎与 demo-to-deploy gap 的校准源（**H5 TELEOP-SEED / TELECAL**）。先给直觉解释，再给严谨定义，最后做碰撞、修剪与验证清单。

## 1. 直觉解释 → 严谨定义

### 1.1 末端执行器控制（End-Effector Control）

- **直觉**：关节控制像分别指挥每个关节“转多少度”；EE 控制像直接告诉手“到桌面这个点、朝这个方向”。恢复动作“退 2cm 再插”“横向微搜索 5mm”“松手重抓”在 EE 坐标里是局部小增量，在关节空间里则要解 IK、担心构型跳变和限幅。代价是评测端 IK/滤波变成黑盒，帧定义、RPY 约定和奇异点不可见。
- **严谨定义**：双臂动作在协议里二选一（`control_space` 在 metadata 握手时声明且互斥）：
  - 关节模式 $a^J_t=(q^L_t,q^R_t\in\mathbb R^7,\ g_t\in\mathbb R^2,\ p_t\in\mathbb R^7)$；
  - EE 模式 $a^E_t=(T^L_t,T^R_t\in SE(3),\ g_t\in\mathbb R^2,\ p_t\in\mathbb R^7)$，其中每个 $T$ 在 base frame 下由 `[6]=xyz+rpy` 表示；$p_t$ 是共享的 `action.pivot[7]`。
  - 观测同时给 $q_t$（双 7 关节）与 $T^{obs}_t$（`left/right_ee_pose_gripper_base`）、$g_t$、`lower_body[15]`、4 路相机和语言。评测端存在未知映射 $F:(T^{cmd}_t,q_t)\mapsto q^{cmd}_t$（IK+可能的滤波/限速）；EE 策略不直接控制 $q^{cmd}$。
  - 动作 chunk 是长度 $T_a$ 的绝对目标序列，每帧 shape 固定（EE 为 `[6]`/臂）。若基座模型按 delta 训练，wrapper 必须在内部把 $\Delta T_t$ 积分成绝对目标 $T^{cmd}_t=T^{obs}_0\exp(\sum_{s\le t}\xi_s)$ 再输出，协议上不改键、不改 shape、不改 dtype。
  - 表示不是欧氏向量：对 $T$ 的平滑/插值应以 $SE(3)$ 李代数 $\xi=\log(T_i^{-1}T_j)$ 测地线进行；RPY 需按评测约定 wrap/unwrap，禁止对 RPY 直接长距离线性插值；sim 与评测中的 rpy 顺序、单位、左/右手帧必须用配对观测实测。
  - 与遥操作/URDF 的接口需要帧标定：求刚体 $X$ 使 $T^{official}_t=T^{FK}_{link}(q_t)\,X$；开源 `xr_teleoperate` 的 `L_ee` 定义在 wrist_yaw 外偏 `[0.05,0,0]`，官方“gripper base frame”不一定相同，必须标定残差（mm/deg）作为门禁。

### 1.2 遥操作（Teleoperation）

- **直觉**：人戴 XR/手柄直接带机器人做动作。它既是官方 33k 演示的来源，也是最便宜的恢复演示采集器（故意从撤销/卡滞/掉落状态教机器人怎么救）；但人在环路里有延迟、减速、停顿、反复修正与滤波滞后，且这些“人类闭环痕迹”会进入训练数据，而自主策略是在 chunk 内盲执行的。
- **严谨定义**：
  - 遥操作管线（开源参考）：`xr_teleoperate` 默认 30Hz；XR 腕部位姿经每臂 CasADi/IPOPT IK 求解（目标函数 `50*trans + rot + 0.02*reg + 0.1*smooth`，有界、warm start、`max_iter=30`，失败回退当前 $q$），再经 `WeightedMovingFilter([0.4,0.3,0.2,0.1])` 平滑关节目标；底层 `robot_arm.py` 为 250Hz、30rad/s 关节限速的 PD+RNEA 前馈伺服。
  - 记录数据：`data.json` 的 `actions` 是滤波后的关节目标 $\hat q_t$，`states` 是实测 $q_t$（及夹爪/手关节），默认 30Hz，四路相机与语言描述；`unitree_IL_lerobot` 转 LeRobot 时 `state/action` 仍是关节/夹爪 qpos，不是笛卡尔 EE 位姿。官方 32k 演示的字段与频率需再核对，但来自遥操作、以关节目标为主是高置信的。
  - **Teleop gap（演示—部署差）**：遥操作演示的条件分布 $p_D(A_t\mid o_t)$（人闭环、带延迟补偿、偏慢、有停顿/回退）与自主策略 $p_\pi(A_t\mid o_t)$（chunk 内盲执行）之间的可测差异；可用速度比、停顿比例、反向修正率、滞后互相关、jerk/路径效率等特征量化，并用于数据重定时与 H2 超前补偿。
  - **Recovery teleop corpus**：$\mathcal D_{rec}=\{(s_k^{fail}, \tau_k^{human}, y_k)\}$，从失败/被撤销/卡滞状态出发由遥操作示范恢复过程及结果标签；仅离线采集/调试通道使用，**计分评测中不允许人接管**（规则需 W1 确认）。
  - 滤波的严谨推论：$W(z)=0.4+0.3z^{-1}+0.2z^{-2}+0.1z^{-3}$ 的群延迟为 1 个采样（30Hz 下 33.3ms），Nyquist 增益 0.2；这既解释了遥操作轨迹的相位滞后，也与 v3 由 TabTabTab“16 步/0.5s”反推的 $T_a\approx16,\tau_{ctrl}\approx33ms$（F28）相互印证。

### 1.3 三个灵感词/证据的碰撞

- **公共坐标**：EE 位姿是 H1 恢复原语、H2 接触原语、遥操作演示与基座策略共同的自然语言。H4 把控制空间决策、EE 帧标定、SE(3) seam/安全壳/delta 积分做成第一层；H2 的 withdraw/reprobe、micro-search、closure probe 都变成 SE(3) 局部增量，不再依赖关节空间构型。
- **恢复数据与演示差**：H5 用遥操作补 H1 最缺的恢复数据，并量化/校正遥操作延迟与慢速修正对策略训练的影响；不把遥操作当作仅用于模仿的“静态数据”。
- **动作空间证据是混合的**：ICML 2026 大规模真实实验（13k+ rollouts/500+ 模型）显示 delta 一致更好、joint 偏控制稳定、task-space 偏泛化；VLA scaling 研究显示 EEF-relative 最优（冻结 VLM 下预训练 vs scratch 平均 66.9→75.1）；SPACE 的 Cartesian delta+Action Adapter 对控制频率/增益漂移稳健；Bhat 等的观测-动作对齐实验显示不匹配会让成功率从 72.6% 跌到 11.4%。结论：**控制空间是需预注册 A/B 的设计变量，不假设 EE 一定胜出；但 EE 是恢复/接触/遥操作统一坐标的最优候选。**

## 2. 本轮核实（增量事实，除标注外均于 2026-12-22 检索；来源见产物区 §0）

- **遥操作实际管线（F29）**：`xr_teleoperate`（commit `7e5026e`，2026-11-17）默认 30Hz；IK 成本/约束/失败回退如上；平滑滤波权重 `[0.4,0.3,0.2,0.1]`（重复样本跳过），群延迟 1 采样≈33ms；底层 250Hz、30rad/s 限速、kp/kd 与 RNEA 前馈；v1.6（2026-07-29）默认 `head_yaw` 相对臂参考；G1_29/G1_23 IK 中 `scale_arms`（人臂 0.60m→机器人 0.75m）调用被注释。评测端是否复用同一套实现未知，必须实测。
- **遥操作数据与协议错位（F30）**：录制默认 30Hz；`actions` 为滤波后关节目标、`states` 为实测关节/夹爪；`unitree_IL_lerobot` 的 G1 配置 state/action 名称全是 arm qpos + ee qpos（夹爪/手关节），不含 `left/right_ee_pose_gripper_base`。选 `control_space=ee` 时必须用标定后的 FK 把演示转成 EE 目标，且会与评测端隐藏 IK 形成双重转换误差。官方 33k 演示是否同源遥操作、是否 30Hz、是否含失败/纠正段需查 Hugging Face 元数据。
- **Teleop gap 与数据质量证据（F31）**：Hidden Variables（arXiv 2611.22388）显示额外延迟 0→200ms 使平均完成时间约 13s→26s、800ms→约 62s，引发 overshoot/等待/回退修正；并行身体部位控制缩短任务 43–53%，接触任务受益于顺应控制。Realtime-VLA V2（2603.26360）指出遥操作演示因硬件限制/延迟反馈而显著慢于部署、产生训练-推理动态错配，需时间对齐/轨迹整形/闭环控制。DQAF（2605.26349）发现新手回合虽成功但低效/反复修正/贴近关节限位。ISR（2606.22907）用信息距离重采样比 3× 均匀下采样成功率约 +25% 且跨操作者稳健；SAL/TED 平滑度筛选分别以 1/6 数据 +16%、半数据 +20%（2604.23000）。SoloXR（2612.21978）把单成功回合采集时间 45.7→21.5s、收尾尾段 11.9→2.3s、存储 295→90MB、失败回合显式标记、近满行程比例 70.2%→0%，并给出无碰撞复位；OmniClone（2603.14327）用 FIFO/零阶保持做到约 80ms 端到端遥操作延迟。
- **动作空间证据（F32）**：Feng 等 ICML 2026（PMLR v306）13k+ 真机 rollout、500+ 模型：正确设计 delta 动作持续提升；joint 与 task-space 互补（joint 偏控制稳定、task-space 偏泛化）。Wang 等（2602.09722）EEF-relative 表示一致最优，冻结 VLM 时预训练相对 scratch 平均 66.9→75.1。SPACE（2606.24049）用 Cartesian state delta + Action Adapter 处理跨机器人/控制频率/控制增益漂移，并指出 leader-follower 遥操作常只录 leader 关节命令、没有现成笛卡尔 delta。Bhat 等（mlresearch v318, 2026）在等维 9D 关节/笛卡尔观测-动作配对实验里，关节观测配笛卡尔速度控制成功率仅 11.4±7.6%，对齐的 EE 观测可达 72.6±4.1%。
- **遥操作恢复语料可行性（F33）**：`xr_teleoperate` 提供 `--record`、`--ipc`（外部程序控制 start/record/stop 状态机），`unitree_IL_lerobot` 的 data editor 可裁剪/删除失败回合；SoloXR 已做失败标记与无碰撞复位。配合 ROVE（v3 F24）的人类干预 RL 思路，可从“基线策略失败状态/人为撤销状态”出发采集少量恢复遥操作片段。**前提是能拿到真机/调试通道或公开带失败段数据；计分评测中不能人接管。** 若无法取得真机，H5 先把官方数据上的 teleop gap 分析/数据精选做出来，恢复语料采集作为需外部资源的分支。
- **协议与合法性边界（F34）**：`control_space` 二选一且握手锁定，服务器需 `UNIBOT_CONTROL_SPACE` 与 metadata 一致；EE 动作是绝对目标 `[6]`（xyz+rpy），没有 delta 键，内部积分后输出绝对目标合法；`action.pivot[7]` 与 `lower_body[15]` 仍共享/未知；无 IMU/基座姿态、无力/力矩；可信度会记录时延/波动/动作统计。EE 控制下 wrapper 不做 IK，恢复/接触原语直接在 SE(3) 上叠加；joint 控制下若自做 IK 再交给评测端会引入双重 IK 不一致，因此“EE 原生”对原语更干净，但需先证明评测端 EE IK 不拖后腿。

## 3. v3→v4 的深化与修剪

- **保留主押注**：**H1 LIFELINE**（94 官方步骤账本 + 子任务编排 + 倒退/停滞/故障检测 + 回滚重试 + 180s 预算）仍是任务级主轴；变化是恢复原语统一为 SE(3) 局部增量，并可从 H5 恢复遥操作语料中提取/校验原语。
- **H2 升级为 EE 原生接触/运动编译器**：seam 混合、限幅、安全壳、跟踪误差力代理、withdraw/micro-search/closure probe 都在标定后的 EE 坐标下定义，默认配 H4；若 W1 A/B 选 joint，则保留关节版 seam 与用 FK 监控退路。
- **新增 H4 EE-NATIVE**：控制空间决策（预注册 A/B）、官方 EE 帧/URDF 标定（$X$ 与残差门禁）、SE(3) 表示/测地线插值/wrap、内部 delta→绝对积分、EE 原生安全壳与恢复接口。它不单列提分，而是 H1/H2 的可信度与可迁移性使能层。
- **新增 H5 TELEOP-SEED / TELECAL**：① 遥操作恢复语料采集与标注（失败族：undo/接触卡滞/掉落移位/夹爪不跟随）；② demo-to-deploy transducer（去除长停顿、按信息距离重采样、平滑度/阶段质量筛选、关节→标定 EE 转换、保留接触慢段）；③ teleop-gap 指标与 H2 超前/重定时校准；④ 为 G6 产出干净的子任务/恢复数据，为 H6 可选小恢复头供数据。
- **G 系列修剪**：G1 GHOST 保留（新增遥操作 30Hz/滤波与策略时延对比）；G2 安全层并入 H4 的 EE 工作空间盒/速度限幅/人手 yield；G3 视觉前瞻保留为 H1 异步验证器；G4 sim gym 仅做接触/滤波/IK/原语机理与参数，不采信视觉策略 sim→real；G5 资产库冻结；G6 升格为“遥操作数据标准化 + EE-delta/关节 A/B + 恢复语料/小恢复头”；G7 升格为“100 集基准 + EE 标定残差/teleop-gap/动作统计/夹爪偏差监控 + checkpoint 闭环选择”；H3 FALL-GUARD 仍条件性低优先。
- **反直觉决策**：① 先花 1 周做“控制空间 shootout + 帧标定”，不先冲模型；若 EE 相对 joint 总体差距在噪声内但接触/恢复子集更好，选 EE（其余用工程护栏）；若 EE 明显更差，退回 joint 并停用依赖 EE 原语的分支。② 不使用评测中的人接管；遥操作只作离线数据与调试。③ 不把“把演示加速到部署速度”当无条件好事；接触相位需保护，先测量 teleop gap 再只对非接触段重定时。

## 4. 新增待验证问题（进入下轮遗留）

- **EE 语义/标定**：`left/right_ee_pose_gripper_base` 的原点/轴与 URDF/开源 IK `L_ee`（wrist_yaw+0.05m）差多少？RPY 的欧拉顺序/单位/范围是什么？base frame 随 `pivot`/`lower_body` 是否移动（先把 pivot 固定再测）？用 `(q, ee_pose)` 配对拟合 $T^{official}=T^{FK}(q)X$ 的残差能否 <5mm/<2°？
- **评测端 EE 控制器**：是自研 IPOPT IK + 平滑滤波，还是解析 IK？求解耗时/失败回退/关节限速/是否使用 warm start？EE 与 joint 在相同 `T_a` 下的跟踪滞后/超调差多少？`action.pivot[7]` 是否影响 EE base frame 或手臂可达性？
- **控制空间决策**：100 集基准上 joint vs ee 的总成功率/进度/接触子集/undo 恢复/动作统计/时延；obs-action 对齐（是否同时喂 q 与 EE pose）对两模式的影响；delta 内部表示 vs 绝对目标训练哪个更稳；EE RPY 跳变/奇异性是否触发可信度异常。
- **官方 33k 数据**：字段是否确为滤波后关节目标、采样是否 30Hz、是否包含失败/纠正/人为操作段？可否直接得到 HF 元数据？能否从公开数据采到足够“类恢复”片段，还是必须自采恢复遥操作？
- **H5 数据与语料**：遥操作恢复语料需要多少任务/每族多少条才能让 H1 原语或小恢复头显著优于规则恢复？恢复语料与评分任务分布差是否导致负迁移？ISR/SAL/TED/DQAF 在 32 任务子集上是否有增益（阈值、是否伤接触慢段）？teleop-gap 指标与下游成功率/恢复率是否相关？
- **H2/物理**：EE 下无 F/T 的跟踪误差代理/局部微搜索是否有效？EE 原始 RPY 限幅与评测端滤波叠加后的实际末端响应如何？虚拟增刚是否仍会因位置接口被吃掉？夹爪不跟随在 EE 模式下是否更容易检测（命令 gripper vs obs gripper）？
- **规则/资源**：计分评测是否禁止任何遥操作/人接管；调试通道是否允许 `--ipc`/遥操作采集恢复数据；能否申请真机或提供自采数据的环境；H3 的“底座”语义与跌倒规则仍未确认。
- **统计与审计**：EE 动作的“统计规律”门限未知，SE(3) seam/微搜索/重试的局部抖动是否会被判异常；重试/暂停与遥操作慢段的平衡；新增的标定/数据审计如何纳入 100 集基准。

## 5. 本轮最大风险

**EE 接口的隐藏语义与帧标定风险**：若官方 `ee_pose_gripper_base` 的帧/RPY 约定、base frame 随 pivot 的行为或评测端 IK 的滞后/限幅与我们的假设不一致，H4 的 SE(3) seam/恢复原语与遥操作 FK 转换会系统性偏置，而 `control_space` 握手后不可中途切换；因此 W1 必须先用 `(q, ee_pose)` 配对拟合标定并做预注册的 joint/ee 调试通道 A/B，达不到残差与胜率门禁就退回 joint 基线。

## 6. 结论（一句话）

**本轮最值得押注 H4「EE-NATIVE：标定后的 SE(3) 末端位姿公共坐标」与 H5「TELEOP-SEED：遥操作恢复语料 + teleop-gap 校准」叠加在 H1 LIFELINE 上**——EE 控制把恢复/接触/遥操作统一到一个可计算、可组合的坐标，遥操作既补 H1 最缺的恢复示范又量化演示与自主执行的延迟-慢速错配；用 W1 的控制空间 shootout、帧标定与 100 集基准验证，H2 退为 EE 原生的物理使能层，H3 仍条件性低优先。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 参赛创新方案 v4 — LIFELINE × 意图雷达 × Real2Sim 验证孪生 × 消融操作系统

> 检索日期：2026-12-22（同日第二轮迭代）。v4 是 v3 的**演化**而非重写：事实基座 F1–F28 保留，新增 F29–F33；主轴 H1（LIFELINE，仍为押注）、H2（MOTION/CONTACT 编译器）、H3（FALL-GUARD，条件性）不变；**新增 H4（SOCIAL-RADAR 意图雷达）**；G4 升格为 G4′（Real2Sim 验证孪生），G7 升格为 G7′（Ablation OS），G3 降为可选，G2 并入 H4/H2，G5 维持冻结；**情感语音字面义判死入档**。核心增量：① 数据集真身 = 33 个按任务 LeRobot 数据集（~1000 回合/任务、≈15s/回合），长程鸿沟与按任务路由成为新支点；② `action.pivot[7]` 语义破解（底盘速度+身高），接口层潜在免费升级；③ 消融从"实验步骤"升格为"操作系统"。所有预期收益仍是工程估计，以调试通道/100 集基准实测为准。

## 0. 事实基座 v4（F1–F28 保留自 v3；F29–F33 为本轮新增，除标注外均于 2026-12-22 检索）

| # | 事实 | 来源 |
|---|---|---|
| F1–F9 | 同 v1/v3：32 任务 / 32000 演示 / 169h；5 类泛化 ×2 次计分、180s/次；排名 = 成功率 > 步骤分 > 提交时间、每日计分时段 + 不计分调试通道；N 台 G1、8765 起 N 连续端口、共享后端须并发 + 状态隔离；观测/动作目录与 metadata 字段；WebSocket+msgpack、图像 JPEG(95, 4:4:4)；数据 LeRobot v3.0；宇树参照 UnifoLM-WMA-0/VLA-0 | v1/v3 产物区 §0 所列来源（官网/手册/GitHub/HF），本轮主体未变 |
| F10 | `action_chunk_size = T_a`（int ≥ 1）在 metadata 握手时一次性声明；每次 `get_action` 返回的每个动作数组 shape 必须精确 `(T_a, *per_frame_shape)`、dtype float32；变长 chunk 被协议硬禁 | GitHub `unitreerobotics/unibot_submission` README §3 + `example/example_env.py` https://github.com/unitreerobotics/unibot_submission |
| F11 | chunk 的 T_a 步按序执行完，评测器才再次调用 `get_action` → chunk 内盲执行是协议内定，重查询最小粒度 = T_a 步 | 同上 README §3 |
| F12 | 可信度评估采集：每步响应时延及波动、返回动作的统计规律；建议时延平滑稳定、动作良构无离群、避免不规则交互模式 | 同上 README §6 |
| F13 | `obs_delta_indices` 支持任意非正偏移历史堆叠；`image_resize` 由评测端先缩放再传输；`observation.language` 是标量字符串且偏移必须 `[0]` | 同上 README §2 + `example_env.py` |
| F14 | 评测端按 `get_action` 调用粒度计时；本地 stub 不步进 T_a 次循环，τ_ctrl 无公开数值 | 同上 `run_client.py`；F28 推断补先验 |
| F15（修订） | 排行榜/runs 公网长期"Coming Soon"；挑战赛页确认 32 任务/32000/169h；每任务 scoring steps 可由公开 `info.json` 获取（94 步），但评测现场打分容差/时序仍需规则确认 | https://unibot.unitree.com/challenges.html ；`tasks_v2/<slug>/info.json` |
| F16 | 文献锚点：RTC（arXiv 2506.07339）chunk 生成期执行/冻结前缀 inpainting；Diffusion Forcing（arXiv 2407.01392）per-token 噪声/变长时域 | https://arxiv.org/abs/2506.07339 ；https://arxiv.org/abs/2407.01392 |
| **F17** | **官方 32 任务结构**：12 Easy / 12 Medium / 8 Hard；共 **94 个 score steps**（2 步 11、3 步 14、4 步 5、5 步 2），每步中文谓词与分值（30/30/40、25×4、50/50 等）；30/32 有人为干扰笔记（human_1/human_4），23/32 有 unseen_object_3；T31/T32 无 human/unseen 笔记。**≥8 任务 10 条 human 笔记为"完成后撤销/移除"**：T16（×2）、T17、T14、T10、T24（×2）、T27、T19、T12；容器/支撑移动：T08、T11(h4)、T25(h4)、T29。T11(h1)/T25(h4)"动底座"语义待核实 | 32 个 `info.json`（示例 https://unibot.unitree.com/tasks_v2/pick_out_battery/info.json?v=2026-07 ；本地归档 `/tmp/opencode/tasks/`） |
| **F18** | **真实公开评测结果（TabTabTab）**：23 Oct 杭州 8 台 G1 并行 4h，每任务 10 次 ×180s、5 类泛化；**平均进度 52.1 / 成功率 31.6%**；19/32 任务至少成功一次，13 个只有部分进度；官方 32,000 演示/169h，TabTabTab 记 33,000（2–11h/任务） | TabTabTab 团队博客（2026-12-18）https://tabtabtab.ai/blog/unibot-challenge （本轮复核：页面 JS 渲染，curl 仅壳） |
| **F19** | **TabTabTab 方法**：FLUX 3 Action WAM + 子任务提示 + Qwen3.5-9B LoRA orchestrator；orchestrator 选对下一步 **93.7%**、判步骤完成 **90%**（早期仅 17%，曾保持完成姿态 >1 分钟）；Pi0.5 32 任务：整任务 0.19/0 of 100 vs 子任务 0.76/31 of 100；FLUX 3k 步 ColorArrangement 0.08→子任务 0.50，最终该任务 1.00。**仅真机数据**：sim replay 仿真 ~80% 真机不迁移，放弃 sim/RL；128k 步训练、81k 提交、21 天/8 卡；100 集分辨 ~12pt（6pt 需 400 集）；17% 单场景翻转 | 同上 |
| **F20** | **TabTabTab 服务/监控**：FLUX 规划 32 步≈1s，只下发 16 步，机器人每 0.5s 再请求；实时监控发现右夹爪不跟随命令（SyringeWaterTransfer），报官方修复后重跑；最终提交 81k/128k 步 | 同上 |
| **F21** | **排行榜数据是占位（caveat）**：`leaderboard_data.json` 含 8 模型（MolmoAct2/DexHacker 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit-v1.5 25.9/34.4、DM0 23.5、PI-0.5 22.8、GigaBrain-0 22.6、GR00T N1.5 20.5），但逐任务 `step_score ≈ success_rate × 每模型常数`（精确 0.01）、`generated_from: gen_leaderboard.py`。**不得当真实榜单/调参目标**；只保留模型家族路线参考 | https://unibot.unitree.com/leaderboard_data.json ；https://unibot.unitree.com/leaderboard.html |
| **F22** | **官方 obs/action catalog（本轮逐条复核无变化）**：obs 4 路 480×640（左右高位 + 左右腕）、`left/right_arm` 7+7、`left/right_ee_pose_gripper_base` 6+6、gripper 1+1、`lower_body` 15、language 标量；action 控制空间互斥 joint=臂 7+7+gripper 1+1+`pivot` 7 / ee=EE 6+6+gripper 1+1+`pivot` 7。**无 IMU/基座姿态、无 F/T、无任何音频键**；`token` 双重校验（metadata + 每次 `meta.token`） | README §1–§4（2026-12-22 复核） |
| **F23** | **宇树底层运动控制**：`unitree_IL_lerobot/robot_arm_ik.py` G1_29/G1_23 ArmIK（CasADi + smooth cost）、`WeightedMovingFilter([0.4,0.3,0.2,0.1], length=14/10)`；`xr_teleoperate` 同款滤波；TabTabTab 作为平滑控制器参考。低通滞后/接触滑移是 H2 的物理依据，也是 G4′ plant-ID 的对象 | GitHub `unitreerobotics/unitree_IL_lerobot`（2026-12-21 存档） |
| **F24** | **恢复文献**：RePO-VLA（arXiv 2605.09410，恢复感知训练，对抗成功 20→75%）；Backtrack（arXiv 2610.32941，冻结 VLA + <1% 参数失败头，LIBERO-Long 失败率 −19~48%）；Harness VLA（arXiv 2607.08448，冻结 VLA+原语+记忆，LIBERO-Pro +38.6pp）；ROVE（arXiv 2606.17011，人类干预 RL，真实人形重试/纠正） | 对应 arXiv（2026-12-22 核实） |
| **F25** | **运动/接触文献**：SEAM（arXiv 2607.04609，免训练，chunk 边界 jerk −28%、不连续 −27%）；Boundary Fragility（arXiv 2611.35684，接触边界失败机理，回撤探测使异步完成 41.4→90.6%、jam 恢复 35.0→88.3%）；Intent-guided Adaptive Stiffening（arXiv 2610.18386，无力传感用指令-实现偏差识别阻力，52→90%、偏轴力 −61%） | 对应 arXiv（2026-12-22 核实） |
| **F26** | **开源基座锚点**：MolmoAct2（arXiv 2605.02881，全开放）；WALL-OSS-0.5（arXiv 2605.30877，4B，15 真实任务 60.5% avg progress）；DreamZero（arXiv 2602.15922，14B 视频扩散 WAM，7Hz）；TabTabTab 实战用 FLUX WAM + Pi0.5 子任务消融 | 对应 arXiv/项目页（2026-12-22 核实） |
| **F27** | **字面跌倒恢复文献**：VIGOR（arXiv 2602.16511）、ROOF（arXiv 2610.42097，G1 真实 95/150）、RecoverFormer（arXiv 2604.22911）——均需深度/全身控制/IMU，UniBot 公开接口不具备 | 对应 arXiv（2026-12-22 核实） |
| **F28（推断，非官方）** | 由 F20 与 30fps 反推：TabTabTab 实际 **T_a≈16、τ_ctrl≈33ms**；必须用调试通道实测（get_action 间隔 EMA） | 推断，依据 F20/F1–F14 |
| **F29（新增）** | **数据集真身**：`unibot-v1-challenge` 是 HF **collection**（`unitreerobotics/unibot-v1-challenge-dataset`；同名单数据集 401/404）；内含 **33 个按任务数据集** `G1_Dex1_<Task>`（含不在评测清单的 PourOutMedicine）。抽查 PlugCharger：LeRobot v3.0、**1022 回合 / 463,451 帧 / 30fps（≈15.1s/回合）**、AV1 480×640、has_audio:false、apache-2.0、非 gated、lastMod 2026-10-14；相机为 head_stereo_left/right + wrist_left/right（对应评测 4 路，命名不同、双目已整流）；**数据集通道远多于评测协议**——obs 另有 left/right_leg[6]、waist_state_joint[3]、state_torso[6]、state_d435[6]、torso 系 EE[6+6]、recomputed_ee_valid[1]；action 另有 base_command[4]、action_torso[6]、action_d435[6]、waist_action_joint[3]、gripper_controls[4]（VR trigger/squeeze）；**`pivot[7] = (vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height)`**（移动底盘速度 + 身高；pivot_3/4/5 未明） | collection https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；PlugCharger README/info.json https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger （2026-12-22） |
| **F30（新增）** | **官方仿真资产**：`unitreerobotics/unitree_sim_isaaclab_usds`（lastMod 2026-12-03）：3,005 行 imagefolder 图像、8.84GB、apache-2.0、README 空、下载 5.3k/月——Isaac Lab USD 场景渲染数据，内容未下样核实 | https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds |
| **F31（新增）** | **社区 G1 仿真模型**：mujoco_menagerie `unitree_g1` MJCF（简化官方描述，MuJoCo ≥2.3.4）可用于 Real2Sim 孪生底座 | https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1 |
| **F32（复核）** | `leaderboard_data.json` 仍为 `gen_leaderboard.py` 占位（8 模型数值与 v3 完全一致，未见更新）；leaderboard.html/runs.html 的 curl 被 Tencent EdgeOne WAF 拦截（页面文本不可复核）；真实结果仍未发布 | https://unibot.unitree.com/leaderboard_data.json （2026-12-22 复核） |
| **F33（复核）** | 挑战赛页无变化（32 任务/32,000/169h；Feishu 中文/英文规则链接）；提交流程：注册→提交模型→预约测试→平台自动连真机评测→成功率/步骤分实时上榜；GitHub README 协议逐条复核无变化 | https://unibot.unitree.com/challenges.html ；https://github.com/unitreerobotics/unibot_submission （2026-12-22 复核） |

记忆引用（未在本轮重新核实，低风险）：ACT（arXiv 2304.13705）、pi0（arXiv 2410.24164）、vLLM/PagedAttention（arXiv 2309.06180）、Diffusion Forcing（2407.01392）、RTC（2506.07339）、FLUX 3 Action（BFL，2026-10）；**本轮新增记忆引用**：Dragan et al.《Legibility: Generating legible motion》（HRI 2013，可读运动）、shared autonomy/意图预测经典（Dragan & Srinivasa 2013）、SPRT（Wald 1945）。

## 1. 三个灵感词 → 三条设计判决（v4 核心论证）

### 1.1 仿真到现实迁移：从"训练数据"改判为"验证基建"（G4′）

- **证据**：F19——TabTabTab 把 sim replay 混入训练，仿真 ~80%、真机不迁移，最终放弃 sim/RL。教训的准确读法不是"sim 无用"，而是"**sim 产生的策略数据/策略权重不迁移**"。
- **改判**：sim 的正确用法是三类**不经过策略权重**的用途：
  1. **Plant-ID（系统辨识）**：实装 F23 的 ArmIK + WeightedMovingFilter 到 menagerie G1（F31）MuJoCo，注入阶跃/正弦/接触冲击探针 chunk，测指令-实现滞后、超调、稳态偏差 → 标定 H2 seam 混合步数与 lead 补偿参数。迁移的是**滤波器/控制器模型**（代码开源、参数已知），不是策略，置信度高；产出带"logic/ranking only"标签，真机调试通道复核。
  2. **账本/恢复 FSM 压测**：状态级桌面场景（不追像素真实）+ 脚本化事件（人为撤销、容器移位、夹爪卡死、连续干扰、遮挡），对 H1 的 ledger/orchestrator/budget 跑 1000+ 回合回归，量化误触发率/漏检率/预算占用分布；谓词像素级精度用真机日志离线评测（§1.3 反事实），不用 sim 像素。
  3. **接触原语参数排序**：withdraw 深度/微搜索半径/seam 混合步数只做**相对排序**（哪个参数域更好），绝对阈值一律真机标定——承认接触参数不迁移（F19/F25 的边界脆弱性）。
- **顺带**：F30 官方 usds 图像（8.8GB）W2 下样检查一次；若为任务场景渲染，可作谓词/检测器的预适配域，优先级低。

### 1.2 情感语音：字面判死，比喻拆三层（H4 + 可读动作 + 运维播报）

- **判死证据**：协议侧 F22——obs 目录无音频键、action 无发声通道、language 是评测方固定指令串；数据侧 F29——`has_audio:false`。任何"机器人说话/听"都不在评测回路内。
- **比喻①（主用）→ H4 SOCIAL-RADAR 意图雷达**："情绪"不可测，但"意图"可测：人手轨迹（2–3s 外推）、预抓取前兆（张开/减速对准）、烦躁代理（重复快速伸拿、敲击、拔物后停留）→ 按物体输出干扰概率 `p_undo(obj)`。驱动 H1 两件事：**预判式等待**（`p_undo` 高且工作件被人手邻域覆盖时，推迟开始长接触步骤 0.5–2s）；**重排重做时序**（已 undone 的步骤等手离开再重做，避免与人拉锯）。30/32 任务有人为干扰（F17），这是 H1 恢复预算的前置节流阀。
- **比喻②（辅用）→ 可读恢复动作**：恢复/重试时执行刻板化的"小撤退-停顿-再接近"（Dragan 可读运动思想的工程化，记忆引用），不确定时可见减速。目的：让现场人员与干扰者可预测机器人意图，可能降低干扰频率、改善可信度观感；实现只是 H2 编译器的运动参数，零协议风险；用调试通道 A/B 测干扰频率变化。
- **比喻③（记录）→ 运维播报**：调试通道跑批后 TTS 摘要失败矩阵（不计分，团队效率工具，一行代码量级）。

### 1.3 消融实验：升格为 G7′ Ablation OS（详见 §6）

- **证据**：F19/F21/F32——17% 单场景翻转、100 集分辨 ~12pt（6pt 需 400 集）、公开榜单是占位生成器；参赛者的最大风险不是组件弱，而是**在噪声里做出错误迭代决策**。
- **判决**：把消融从"实验步骤"升格为"操作系统"：预注册登记表（防事后挑数字）、分层基准（难度 × 泛化型）、**离线反事实消融**（日志重放决策逻辑，免真机调参）、**组件台账 + 按任务路由**（消融产出 = 部署配置表）、SPRT 序贯检验（大效应提前停）。核心主张：在高噪声评测中，谁少犯错谁排名高。

## 2. 失败分类 v4（A–G 同 v3，新增 B′）

| 类别 | 证据 | 主模块 |
|---|---|---|
| A. 最后一步接触/插入/对齐失败 | 8 个 Hard 任务；F25；F18 13/32 只有部分进度 | H2（+H1 触发） |
| B. 人为撤销/容器移位（事后） | F17：10 条 undo 笔记/8 任务 | H1 回归检测 + 重做 |
| **B′. 预期型人为干扰（事前可察觉）** | F17 30/32 任务有人为干扰；B 类的全部代价是"做完被打断再重做"的时间与方差 | **H4 预判式等待/重排（新增）** |
| C. 静默停滞/完成判定失败/保持姿态 | F19 早期 17% 判完成 | H1 账本 + 停滞检测 |
| D. Chunk 边界不连续/低通滞后/接触振荡 | F23；F25 | H2 seam 编译 + 滞后补偿（G4′ 标定） |
| E. 硬件静默故障（夹爪不跟随） | F20 右夹爪事故 | H1 检测 + G7 监控 |
| F. 机器人底座受扰/字面跌倒 | F17"底座"疑点；F22 无 IMU/深度；F27 需全身控制 | H3 条件性；**新增：pivot 倒车脱离（待接口确认）** |
| G. 评测方差/噪声/选点错误 | F19；F21/F32 占位榜单 | G7′ Ablation OS |

## 3. 创新点清单 v4

> 变化标记：G1/G6 保留；G2 并入 H4/H2；G3 降为可选；G4→G4′、G7→G7′ 升格；G5 冻结；H1/H2/H3 保留（增量见 §3.4）；H4 新增。预期收益为工程估计。

| ID | 名称 | 变化 | 核心依据 | 预期收益 | 资源 |
|---|---|---|---|---|---|
| G1 | GHOST 推测执行/缓存栈 | 保留（执行底座） | F10/F11/F12/F20/F28 | p50 时延/步速率；+1~2pt 稳定性 | 2 卡推理，1–2 人周 |
| G2 | 人手 yield + 安全过滤 | 并入 H4（预判）+H2（安全壳） | F17；F12 | 防撞飞/掉物；+1~2pt | 1 人周 |
| G3 | WAM 视觉前瞻 | 降为可选 | F26；谓词+反事实已覆盖大半价值 | +0~2pt | 1 人周 + 1 卡 |
| G4′ | **Real2Sim 验证孪生** | **升格重定义** | F19（不训策略）；F23/F31/F30 | H1/H2 调参提速 3–10×、FSM 回归免真机 | 1 人 × 1–2 周，少量 GPU |
| G5 | 类别级资产库 | 冻结 | F18 真机数据足够 | 0 | 0 |
| G6 | 子任务/恢复感知训练 | 保留（可选 8 卡微调） | F17 94 步；F19 Pi0.5 0.19→0.76；F24 | +2~5pt | 可选 8 卡 |
| G7′ | **Ablation OS** | **升格** | F19/F21/F32；§1.3 | 迭代决策质量；防错杀/错用组件；复利 | 1–2 人 × 2 周 + 日志管线 |
| **H1** | **LIFELINE 进度账本 + 恢复式编排** | **保留，主押注** | F17；F18 20.5 进度差；F19；**F29 长程鸿沟（新）** | 成功率 +2~7pp、步骤分 +3~12pt | 2–3 人 × 3–4 周，1 卡 |
| **H2** | **MOTION/CONTACT 编译器** | 保留（+身高补偿/可读动作候选） | F23；F25；F20；F29 pivot 语义 | 接触子集 +2~5pt、总体 +1~3pt | 1–2 人 × 3 周 |
| **H3** | **FALL-GUARD** | 条件性（+倒车脱离候选） | F22/F27；F29 pivot | 尾部风险 | 1 周 spike |
| **H4** | **SOCIAL-RADAR 意图雷达** | **新增** | F17 30/32 人为干扰；F19；§1.2 | 减少无效重做、省 180s 预算；+1~3pp | 1–2 人 × 2 周，1 卡 |

### 3.1 G4′ REAL2SIM TWIN（详细设计）

- **构成**：menagerie G1 MJCF（F31）+ MuJoCo；实装 `unitree_IL_lerobot` 的 ArmIK 与 WeightedMovingFilter（F23）；状态级桌面场景（盒子/杯/毛巾/插头等近似几何体）；脚本化事件注入器（undo、移位、卡死、遮挡、连续干扰）。
- **三个产出物**：① `plant_id_report`（滞后/超调/稳态误差 vs chunk 形态）→ H2 seam/lead 参数候选表；② `fsm_regression`（H1 决策逻辑在 1000+ 注入回合的误触发/漏检/预算分布）→ H1 阈值候选；③ `primitive_ranking`（接触原语参数域排序）→ 真机 A/B 的先验。
- **红线**：不训策略、不产像素指标、不把 sim 绝对分数写进任何预期收益；所有产出物强制标注 `logic/ranking only`。
- **步骤**：W1 搭环境 + 实装 IK/滤波；W2 探针注入与 plant_id_report；W2–W3 fsm_regression 随 H1 v0 同步跑；W6 primitive_ranking 随 H2 原语同步跑。
- **风险**：menagerie 模型与真机 G1-29 关节/滤波链不完全一致 → 只用于排序与回归，不用于绝对数值；场景几何近似 → FSM 压测不依赖几何精度。

### 3.2 G7′ ABLATION OS（详细设计见 §6）

- **动机/差异**：别人把消融当论文步骤；我们把它当**部署管线**——产出物是路由表与组件台账，直接决定线上每个任务用哪些组件。
- **四件套**：预注册登记表 / 分层基准 / 离线反事实 / 路由表。统计纪律见 §6.5。

### 3.3 H4 SOCIAL-RADAR（详细设计）

- **输入**：左右高位相机的 2D 手/人检测与跟踪（轻量检测器 + BYTETrack 级跟踪，CPU/单卡可跑）；物体框（与 H1 谓词共享检测）。
- **状态**：手轨迹（2–3s）、速度/加速度、指向目标（轨迹外推 ∩ 物体邻域）、烦躁计数（滑动窗口内快速重复伸拿次数）、手-工作件覆盖关系。
- **输出**：`p_undo(obj) ∈ [0,1]`（逻辑回归/GBDT，特征即上者；训练数据来自调试通道回放 + G4′ 注入 + 真机评测日志）。
- **动作接口（进 H1）**：`HOLD_UNTIL_CLEAR(step, max_s=2)`（预判式等待）；`DELAY_REDO(step)`（等手离开再重做 undone 步骤）；`PRIORITY_SWAP`（人手正逼近的步骤先做完再走人）。全部受 H1 预算约束（预判等待合计 ≤8s/回合）。
- **可行性**：高。纯视觉、免训练起步（规则阈值 v0 → 数据驱动 v1）；与 H1 谓词共享检测栈。
- **风险**：误报 → 过度等待浪费时间（硬上限 + A/B）；漏报 → 退化为 v3 的被动回归检测（无损回退）。

### 3.4 H1/H2/H3 v4 增量（正文同 v3，此处只列 delta）

- **H1**：① 输入端接 H4 的 `p_undo`（预判式等待/重排）；② 阈值（K_ON/K_OFF/T_STALL/重试预算）由 G7′ 离线反事实标定，不再手调；③ 执行参数从 G7′ 路由表读取（按任务类开关重试/原语）；④ 新证据：F29 长程鸿沟（演示 15s vs 评测 180s）说明基座天然缺"分步记账"能力，H1 补的正是这个。
- **H2**：① `pivot` 身高补偿候选（低位插入/高柜取放时 height 微调；W1 调试通道确认可写性后启用）；② 可读恢复动作参数（§1.2 比喻②）作为恢复原语的默认运动形态；③ seam/lead 参数由 G4′ `plant_id_report` 提供候选；④ `pivot_3/4/5` 未破解前不动。
- **H3**：① 新增"倒车脱离"原语候选（pivot vx/vy 后退离开碰撞/受扰区，待接口确认）；② 其余条件不变（规则确认底座语义后才 spike）。

## 4. 系统总架构 v4（增量标注 ⊕）

```
评测器 (N 台 G1, 8765..8765+N-1; 每 T_a 步调用一次)
   │ obs（4 相机 + 本体 + 语言；无 IMU/力/音频）            ▲ action chunk（固定 T_a）
   ▼                                                        │
[端口层 ×N：会话/状态隔离 + G1 GHOST 缓存/推测底座]──────────┘
   │
   ▼
[H1 LIFELINE]
   ├─ ProgressLedger（94 官方步骤 → 谓词/权重/提示；异步 VLM 复核）
   ├─ Orchestrator（推进/回滚/重选择；内部 prompt_override）
   ├─ RecoveryController（重抓/重放/退避/换臂/重定位/重新提示；预算 ≤3 次/≤35s）
   ├─ 异常检测：regressed / stalled / hardware_fault
   ├─ ⊕ H4 SOCIAL-RADAR 输入：p_undo → 预判式等待 / 重排重做 / 优先级交换
   └─ ⊕ 180s BudgetScheduler：读 G7′ 路由表（按任务类配置）
   ▼
[基座策略（模型无关；G6 可选微调）]  MolmoAct2 / WALL-OSS-0.5 / FLUX 3 Action / π0.5 / UniFoLM
   │ action chunk（固定 T_a，shape/dtype 合规）
   ▼
[H2 MOTION/CONTACT 编译器]
   ├─ SeamCompiler（seam 混合/限幅/超前补偿 ⊕ 参数来自 G4′ plant_id_report）
   ├─ TrackingError 力代理（指令 vs 实测 EE/关节/夹爪）
   ├─ 接触微原语（withdraw/reprobe、micro-search、press-settle、closure probe、re-grasp）
   ├─ ⊕ pivot 身高补偿（待接口确认）+ 可读恢复动作（撤退-停顿-再接近）
   ├─ 夹爪/硬件异常监测 + 安全壳（工作空间/障碍/人手 yield 兜底）
   └─ 输出合法 (T_a,*) float32
   ▼
[G7′ 评测/消融闭环]
   ├─ 分层基准（12E/12M/8H × 5 泛化型）+ 调试通道全 32 任务抽检
   ├─ 全量日志 → ⊕ 离线反事实消融 → 组件台账 → 按任务路由表
   └─ SPRT 序贯检验 + bootstrap CI
离线侧：
[G4′ Real2Sim 验证孪生 ⊕]：plant-ID（IK+滤波实装）/ FSM 压测（undo 注入）/ 原语参数排序 —— logic/ranking only
[G6 真机数据 + 94 步子任务词表微调 + 可选恢复头]
[G3 可选 WAM 前瞻] [H3 条件性 FALL-GUARD ⊕ + pivot 倒车脱离候选]
```

## 5. 关键伪代码 v4（P1–P4 同 v3，不重复；新增 P5–P7）

### P5 离线反事实消融（G7′ 核心）

```python
# 全量日志: episodes = [{task, gen_type, obs_seq, chunk_seq, ledger_trace, outcome, ground_truth_steps}]
def counterfactual_ablation(episodes, registry):
    report, route = {}, DEFAULT_ROUTE
    for comp, cfgs in registry.items():                 # H1: K_ON/K_OFF/T_STALL/budget; H2: blend/J_MAX/...
        for cfg in cfgs:
            st = StratifiedStats(("difficulty", "gen_type"))
            for ep in episodes:
                sim = DecisionReplay(ep.ledger_trace, comp, cfg)   # 只重放决策逻辑，不重执行动作
                st.add(ep.task, ep.gen_type, sim.metrics)
                # 可判定量：回归/停滞/故障检测的误触发率、漏检率、触发时刻、预算占用
                # 部分可判定量：编译后 chunk 在下一帧日志上的跟踪误差（seam/限幅）
            report[(comp, cfg)] = st.bootstrap_ci(n=10000)
    route = build_route(report, ADOPT_RULE)             # 见 §6.4：CI 显著且跨层一致才进路由
    return report, route
```

### P6 意图雷达与预判式编排（H4 → H1）

```python
class HumanIntentRadar:
    def update(self, obs, tracks, ledger):
        f = features(tracks, OBJECT_BOXES)              # 轨迹/速度/外推目标/烦躁计数/覆盖关系
        p_undo = self.model(f)                          # v0 规则阈值；v1 调试通道数据训练
        plan = None
        for step in ledger.active_steps():
            if p_undo[step.obj] > TH_HI and hand_covers(step.obj):
                plan = HOLD_UNTIL_CLEAR(step, max_s=2)  # 预判式等待：别在手的下方开工
            elif ledger.done[step] and p_undo[step.obj] > TH_LO:
                plan = DELAY_REDO(step, until_hand_clear=True)  # 等手走再重做，不与人拉锯
            if plan and self.budget.radar_allow(plan):  # 雷达等待合计 ≤8s/回合
                ledger.mark_anticipatory(plan); return plan
        return None

# H1 主循环中：st = ledger.update(obs); radar_plan = radar.update(...); 优先级 radar > recovery > nominal
```

### P7 Plant-ID 标定（G4′ 用法 1）

```python
# MuJoCo + menagerie G1 + Unitree ArmIK + WeightedMovingFilter（F23 代码实装）
def calibrate_seam_lead(grid):
    ranked = []
    for lead_ms, blend_steps in grid:
        lag, overshoot = [], []
        for probe in PROBE_CHUNKS:                      # 阶跃/正弦/接触冲击三类探针
            cmd = MOTION.compile(probe, lead_ms, blend_steps)
            real = sim_chain.run(cmd)                   # 实装 IK+加权滤波链
            lag.append(xcorr_lag_ms(cmd, real)); overshoot.append(peak_overshoot_pct(real))
        ranked.append(((lead_ms, blend_steps), -mean(lag) - W * mean(overshoot)))
    return sort_desc(ranked)                            # 只出排序；真机调试通道复核后进 H2
```

## 6. 评测与实验设计 v4 = G7′ Ablation OS 完整规程

### 6.1 预注册假设登记表（每条组件改动开工前填写）

| 字段 | 内容 |
|---|---|
| hypothesis | 一句话（如"K_ON=3 比 2 降低误触发且不漏真回归"） |
| strata | 主要分层（难度档 / 泛化型 / 任务类） |
| metric | 主指标（成功率/进度/undo 挽回率）+ 守卫指标（时延 p99、动作异常率、预算占用） |
| sample_size | 最小集数（≥100/比较，SPRT 可提前停） |
| adopt/reject | 采纳与淘汰标准（§6.4 门控） |
| date/owner | 日期与负责人（防事后挑数字） |

### 6.2 分层基准

- 层：难度 12E/12M/8H × 5 泛化型（位置/干扰物/背景/未见物品/人为干扰）；过采样层：8 Hard + 10 条 undo 笔记任务 + 接触密集任务。
- 每比较 ≥100 集（分辨 ~12pt；F19）；大效应允许 SPRT 提前停（α=0.05, power=0.8）；小效应不结论（<6pt 需 400 集，通常不投入）。
- 顺序：同任务内随机交叉 A/B（对冲日内漂移）；配对 bootstrap CI（n=10000）。

### 6.3 离线反事实消融（免真机调参，P5）

- 每次调试通道/评测跑批后全量入库（obs 抽帧 + 全部命令 + ledger 轨迹 + 官方/自评结果 + 谓词 ground truth 小样本人工标注）。
- 三层可判定：① H1 检测质量（误触发/漏检/触发时刻）完全可反事实；② H1 编排决策（回滚目标选择、预算分配）以"若按 cfg 走"的模拟结果近似；③ H2 编译（seam/限幅/原语）以"编译后 chunk 在下一帧日志上的跟踪误差"部分可反事实。
- 产出：阈值候选表 → 只把候选表送往真机 A/B，真机只验终选值。

### 6.4 组件台账与按任务路由

- 台账字段：组件 × 配置 × 分层指标 × CI × 成本（时延/预算/显存）× 风险 × 状态（adopted/rejected/testing）。
- 路由规则：组件仅在满足 [主指标 CI 下界 > 0 且 ≥+2pp] 且 [守卫指标不劣化] 且 [跨 ≥2 分层方向一致] 时进入路由表；否则保持全局默认。路由表按任务类（如 undo 类/插入类/堆叠类）而非逐任务 32 行起步，逐任务特化需 ≥200 集/任务证据。
- 回退：任何路由项可一键关闭回全局默认（协议 reset() 即清状态）。

### 6.5 统计纪律

- 只信：自建分层基准 + 调试通道实测 + TabTabTab 复盘锚点；不信：占位榜单（F21/F32）、<20 集比较、无配对的跨日比较。
- 报告必须含 CI 与分层切片；预注册变更需记录原因。

### 6.6 消融阶梯（v3 B0–B7 保留，追加路由）

B0 基座 → B1 +G6 子任务提示 → B2 +H1 编排（无回滚）→ B3 +H1 回归/重试/预算 → B4 +H2 seam/监测 → B5 +H2 接触原语 → B6 +G1 缓存/推测 → B7 +H4 雷达（新增）→ B8 +H3（若规则允许）→ R 路由表上线（每任务类最优组合）。

## 7. 路线图 v4（8 周）

| 周 | 目标 | 关键产出（⊕ 为 v4 新增） |
|---|---|---|
| W1 | 规则/接口/数据普查 | pivot 语义调试通道验证（⊕）；33 数据集普查：指令串/回合数/失败回合检测/长度分布（⊕）；规则咨询（底座/评分容差）；backbone 选型 + 8 并发吞吐；G4′ 环境搭建（menagerie+IK+滤波实装）（⊕）；G7′ 日志管线与登记表模板（⊕） |
| W2 | H1 账本 v0 + 雷达基线 | 快速谓词 + ledger + hysteresis；⊕ G4′ plant_id_report（探针注入）；⊕ H4 检测/跟踪 + p_undo v0 规则版；⊕ P5 反事实管线跑通首批日志 |
| W3 | H1 编排/恢复 v0 + G7′ v1 | orchestrator + 回滚/重试 + 预算；⊕ G4′ fsm_regression（undo 注入 1000 回合）；⊕ 分层基准 v1（Hard+undo 子集 100 集）；⊕ H4 → H1 预判式等待接入 |
| W4 | undo/fault + G6 | 人为撤销/容器移位/夹爪故障场景；真机子任务微调（若算力）；B0–B3 消融 + ⊕ 反事实阈值标定回灌 |
| W5 | H2 seam/监测 | seam/限幅/⊕plant-id 参数回灌；夹爪监测；EE vs joint A/B；⊕ 可读恢复动作 A/B（干扰频率指标） |
| W6 | H2 原语 + 雷达调参 | tracking-error 代理 + withdraw/micro-search/closure probe；8 Hard 调试；⊕ H4 p_undo 数据驱动 v1 + 胆怯门控 A/B；⊕ G4′ primitive_ranking |
| W7 | 整合 + 路由 | G1 GHOST + H1/H2 压测；N 端口并发/隔离；全组件动作统计审计；⊕ 路由表 v0（任务类级）+ 台账评审 |
| W8 | 全量回归/提测 | 32 任务协议回归全绿；⊕ 分层终评 + SPRT 终报告；调试通道抽检；⊕ 路由表 v1 随提交上线 |

## 8. 风险登记表 v4（v3 条目保留；新增/修订）

| 风险 | 概率 | 影响 | 缓解 | 残余 |
|---|---|---|---|---|
| ⊕ sim 结论被误当真机预期（F19 老坑复发） | 中 | 高 | G4′ 产出强制 `logic/ranking only`；绝对值只出自真机 | 文化纪律依赖 |
| ⊕ H4 误报 → 过度胆怯浪费 180s | 中 | 中 | 等待硬上限（单次 2s/合计 8s）+ A/B + 无损回退被动模式 | 漏报时退化为 v3 行为 |
| ⊕ 按任务路由对本地基准过拟合 | 中 | 中 | CI 门控 + 跨层一致 + 任务类级起步 + 一键回退 | 特化收益缩水 |
| ⊕ 评测端 pivot 与数据集语义不符/拒绝非零值 | 中 | 中 | W1 调试通道先验证；不启用则 H2/H3 无该原语（无损） | 接口不可见 |
| ⊕ 数据集指令串与评测 language 不一致 | 低-中 | 中 | W1 普查；提示词/训练以评测指令为准 | 逐任务核对成本 |
| ⊕ WAF/页面不可读导致规则盲区持续 | 中 | 中 | 官方渠道咨询；只依赖 JSON/README 事实 | 规则变更风险 |
| H1 误判/重试开销、F12 可信度、预算耗尽、sim 参数不迁移等 v3 条目 | — | — | 同 v3 缓解 | 同 v3 |

## 9. 结论（一句话）

**当前最值得押注的创新点仍是 H1「LIFELINE：带官方 94 步进度账本的恢复式子任务编排与回滚/重试层」，本轮为其补上两台引擎——H4 意图雷达（把 30/32 任务的人为干扰从事后回滚升级为事前预判避让）与 G7′ 消融操作系统（在 17% 翻转、占位榜单的高噪声评测里用预注册+分层+离线反事实+按任务路由锁住迭代质量），并把 G4′ Real2Sim 验证孪生严格限定在"标定/压测/排序"三用（F19 负结果是红线）；第一优先验证动作：调试通道确认 `action.pivot` 的底盘/身高可写性——这是当前唯一可能"免费"扩大的接口能力。**
<!-- ARTIFACT:END -->
