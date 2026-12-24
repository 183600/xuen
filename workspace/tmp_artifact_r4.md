# 产物区（UniBot 主题 · 第 4 轮迭代 · 编号 0.010+；本轮检索日期均为 2026-12-24）

> 承接 r3（C1–C15、SceneKeeper-DM、OC-Layer、EvalBandit、E1–E9）。本轮产物只做增量替换：0.010 一手契约/数据核实、0.011 定义与推导、0.012 C 清单 v5、0.013 主推方案 v4（PAL-UniBot）、0.014 实验计划（E10–E16）、0.015 风险、0.016 检索日志。证据默认一手抓取（GitHub raw / HF datasets-server / arXiv API），无法核实的推断均标"待核"。

## 0.010 本轮一手核实：提交契约 v2 与官方数据模式

### 0.010.1 仓库与文件（GitHub API + raw，2026-12-24）

- 仓库：`unitreerobotics/unibot_submission`，默认分支 `main`；`pushed_at=2026-08-21T14:23:53Z`、`updated_at=2026-10-11T08:04:12Z`、7 stars、1 open issue、7 forks；commits 仍 2 条（`edd0a1c9` 2026-08-21 "version 2, support observation-based frame-skipping stacking, image scaling at the test end, and modifies the serialization method before image transmission"；`caa0f384` 2026-06-26 first commit）。r3 的"GitHub 零变化"在元数据层成立；**但本轮首次读取了仓库全文（此前只读了元数据）**。
- 仓库文件树（Git trees API）：`README.md`、`README.zh.md`、`example/example_policy.py`、`example/example_env.py`、`example/run_client.py`、`example/run_server.py`、`policy/__init__.py`、`policy/web_policy.py`、`requirements.txt`。
- 结论：r3 关于"接口只有 obs→action、参数只在 metadata 与返回 dict"的判断被原文确认；同时发现 r3 未利用的三个结构变量：`control_space`（整次提交二选一）、`action_chunk_size T_a`（全局写死）、`obs_delta_indices`（决定发送哪些观测 + 每 key 叠帧）。

### 0.010.2 观测目录（评测端实际发送的 key；README §2 + example_env.OBSERVATION_SPEC）

| key | 单帧形状 | dtype | 含义 |
|---|---|---|---|
| `observation.images.cam_left_high` | [480,640,3] | uint8 | 高位左相机，RGB |
| `observation.images.cam_right_high` | [480,640,3] | uint8 | 高位右相机，RGB |
| `observation.images.cam_left_wrist` | [480,640,3] | uint8 | 左腕相机，RGB |
| `observation.images.cam_right_wrist` | [480,640,3] | uint8 | 右腕相机，RGB |
| `observation.state.left_arm` | [7] | float32 | 左臂关节位置 |
| `observation.state.right_arm` | [7] | float32 | 右臂关节位置 |
| `observation.state.left_ee_pose_gripper_base` | [6] | float32 | 左夹爪末端在 **base 系**位姿：xyz(3)+rpy(3) |
| `observation.state.right_ee_pose_gripper_base` | [6] | float32 | 右夹爪末端在 **base 系**位姿：xyz(3)+rpy(3) |
| `observation.state.left_gripper` | [1] | float32 | 左夹爪开度 |
| `observation.state.right_gripper` | [1] | float32 | 右夹爪开度 |
| `observation.state.lower_body` | [15] | float32 | 下身本体感知 |
| `observation.language` | scalar | str | episode 级自然语言指令（无时间轴） |

- 观测状态总维度：7+7+6+6+1+1+15 = **43 维**。评测端**不提供** `*_ee_pose_gripper_torso`、`state_torso`、`state_d435`、`waist_state_joint`、`left_leg/right_leg`、`recomputed_ee_valid`（这些只在数据集里）。
- 叠帧语义（README §2）：`obs_delta_indices[key] = [offset...]`，偏移为 ≤0 整数、严格递增，0=当前步，列表最早→最新；缺失历史用第一帧填充；每 key 返回数组形状 = `(len(offsets), *单帧形状)`；`observation.language` 必须 `[0]`。示例：`["-4","-2","0"]` → 形状 `(3,7)`。**这些 key 同时决定发送哪些观测**：未声明 key 不传输。
- 图像缩放（README §2）：`image_resize[key]=[height,width]`，key 必须同时出现在 `obs_delta_indices`；评测端用 `cv2.resize(frame,(w,h))` 预缩放；未列出/空表示保持原生 480×640。
- **未决（E10 待核）**：frame offset 的"帧"是评测端 30Hz 原始帧，还是策略调用次数（chunk 步）？README 只说 "frame offsets from the current step"，`run_client` 的桩观测不给真实时间序列，无法离线判定。两种语义下叠帧得到的历史跨度相差 T_a 倍，直接影响速度估计与 PSM 预测窗。

### 0.010.3 动作目录（README §3 + example_env 的 JOINT/EE_ACTION_SPEC）

| key | 单帧形状 | 控制空间 | 含义 |
|---|---|---|---|
| `meta.token` | scalar str | 共用 | 每次返回都必须带；与握手 metadata.token 一致，否则拒绝 |
| `action.left_gripper` / `action.right_gripper` | [1] | 共用 | 夹爪目标命令 |
| `action.pivot` | [7] | 共用 | 下身 / pivot 目标（**两种空间都必须返回**） |
| `action.left_arm` / `action.right_arm` | [7] | `joint` | 双臂关节目标位置 |
| `action.left_ee_pose_gripper_base` / `action.right_ee_pose_gripper_base` | [6] | `ee` | 夹爪末端在 base 系的目标位姿：xyz(3)+rpy(3) |

- `metadata` 字段（README §1）：`control_space ∈ {"joint","ee"}`（**互斥**，握手时固定）、`obs_delta_indices`、`image_resize`、`action_chunk_size`（int ≥1）、`token`。
- 校验（example_env.py）：返回 dict 必须**恰好**包含该空间允许的 key（未知 key 报 ActionError）；数组必须 `np.float32`、形状 `(T_a, *per_frame)`；每步 `meta.token` 校验；`get_action` 第 0 步先执行，直到评测端再次调用。**因此 ee 模式不能额外携带 arm key / joint 模式不能携带 ee key**（内部可以双头，出口必须裁剪）。
- 参考实现（example_policy.py）：`ACTION_CHUNK_SIZE=8`；默认 `obs_delta_indices`：language [0]；3 路图像 `[-10,-5,-2,0]`；状态 key `[-4,-2,0]`；`IMAGE_RESIZE` 只给 cam_left_high [240,320] 与 cam_left_wrist [128,128]（其余原生）。这只是示例配置，不是强制。
- 服务架构（policy/web_policy.py）：`PolicyService` 每端口一个 websocket server；握手先发 metadata；每个连接 `async for frame` **顺序**处理请求，`route(request)` 在事件循环线程内同步调用 policy.get_action；无内建跨连接隔离/并发调度。共享模型后端需参赛者自己实现 dispatcher、线程/进程与 per-episode 状态隔离。图像经 msgpack 时用 JPEG 编码（quality=95, subsampling=0），状态/动作 ndarray 逐字节无损；即评测端看到的图像是 JPEG 解码后的（与数据集的 AV1 视频又有一次压缩差异）。
- 运行约束（README §5/§6）：N 台真机、N 未公开（README 以 "For N = 3，暴露 8765–8767" 作示例，并明言 "exact N is announced separately"）；N 个连续端口从 8765 起、端口数必须恰好等于 N；每端口独立完成交互。**评测全程记录每步响应时延及其波动，并可能把"返回动作的统计规律性"与成绩一同展示/用于可信度评估**：要求时延稳定、动作格式规范、无异常离群、避免不规律交互模式。→ 这直接约束我们的 surprise override/repair/切换动作，必须平滑、限幅、可解释。

### 0.010.4 官方 32 挑战数据集模式（HF datasets-server，逐集 info）

- 32/32 个 `unitreerobotics/G1_Dex1_*` 的 `info.features` **全部恰好 37 项**，且都包含所需字段（脚本逐一核对 32 个 URL，Counter={(37,True):32}）。三例（HangCup / ZipUp / PourOutMedicine）人工比对字段完全一致。
- 37 字段 = **15 个 observation.state + 17 个 action + 5 个 meta**：

| 类别 | 字段（长度） |
|---|---|
| obs.state（15） | `left_arm`(7)、`right_arm`(7)、`left_gripper`(1)、`right_gripper`(1)、`lower_body`(15)、`left_leg`(6)、`right_leg`(6)、`left_ee_pose_gripper_base`(6)、`right_ee_pose_gripper_base`(6)、`state_torso`(6)、`state_d435`(6)、`left_ee_pose_gripper_torso`(6)、`right_ee_pose_gripper_torso`(6)、`waist_state_joint`(3)、`recomputed_ee_valid`(1) |
| action（17） | `left_arm`(7)、`right_arm`(7)、`left_gripper`(1)、`right_gripper`(1)、`lower_body`(15)、`pivot`(7)、`gripper_controls`(4)、`left_leg`(6)、`right_leg`(6)、`base_command`(4)、`left_ee_pose_gripper_base`(6)、`right_ee_pose_gripper_base`(6)、`action_torso`(6)、`action_d435`(6)、`left_ee_pose_gripper_torso`(6)、`right_ee_pose_gripper_torso`(6)、`waist_action_joint`(3) |
| meta（5） | `timestamp`、`frame_index`、`episode_index`、`index`、`task_index` |

- 结构发现：`observation.state.lower_body`(15) 在样本行上等于 `left_leg`(6)+`right_leg`(6)+`waist_state_joint`(3) 的拼接；评测 obs 的 `lower_body`(15) 即此合并体。数据集同时给出 **joint 动作流（`action.left_arm/right_arm`）与 EE 动作流（`action.*_ee_pose_gripper_base`/`_torso`）以及 base/torso 两坐标系 EE 状态**；评测契约只暴露 base 系 EE + 合并本体状态。→ 我们能用官方数据做**双空间监督**、离线学习/校验 FK，而在部署时只消费契约允许的 key。
- LeRobot 元数据（HF collection items 的 `lerobot` 字段）：32 集各 4 相机（`observation.images.head_stereo_left/right`、`wrist_left/right`，640×480，**AV1** 编码）、fps=30、`totalEpisodes` 合计 **33,276**（969–1533/集，页面上 "32000 episodes" 是约数）；datasets-server 显示行数 194,564–1,199,136（如 HangCup 1,043 episodes / 194,564 行；ZipUp 426,552 行；PourOutMedicine 640,970 行）。**相机键名与评测目录（cam_left_high/right_high/cam_left_wrist/cam_right_wrist）不同，需映射表（E10/E1）**。
- `recomputed_ee_valid`：HangCup 的 `/statistics` min=max=mean=1（无 0 样本）；三集前 100 行均全 1。含义待核（"recomputed EE 是否有效"），但至少可作为离线过滤/一致性检查的候选掩码；若评测端不提供此 key，部署时只能由自模型/FK 自检替代。

### 0.010.5 小规模定量探针（官方 rows API，前 100 行 × 3 集；非普适，仅作假设生成）

单位：原始向量平均 L1 差（臂关节≈rad；EE 是 xyz 米 + rpy 弧度混合）。定义：`persistence = mean|z_t − z_{t+1}|`；`action-target = mean|a_t − z_{t+1}|`；`linear = mean|2z_t − z_{t−1} − z_{t+1}|`（两帧速度外推）。

| 数据集（episode 0，前 100 行） | 左臂 persistence | 左臂 action→next | 左臂 linear | 左EE persistence | 左EE action→next | 左EE linear | valid |
|---|---|---|---|---|---|---|---|
| G1_Dex1_HangCup | 0.0045 | 0.0145 | 0.0014 | 0.0051 | 0.0193 | 0.0014 | 全1 |
| G1_Dex1_ZipUp | 0.0038 | 0.0157 | 0.0026 | 0.0027 | 0.0180 | 0.0020 | 全1 |
| G1_Dex1_PourOutMedicine | 0.0071 | 0.0155 | 0.0024 | 0.0048 | 0.0169 | 0.0020 | 全1 |

- 读数：a) 时间戳 0, 0.0333…, 1.3666… → 30fps 确认；b) 记录的 action 是**目标**，不是下一状态（action→next 误差约为 persistence 的 2–4 倍）；c) 两帧线性外推很强（0.0014–0.0026）→ 叠帧速度是 PSM 的强零参数基线；d) action 与状态之间存在稳定的控制器跟踪动态/延迟 → 需要学习 f_ψ（控制器代理）；e) 一个小样本上 `recomputed_ee_valid` 全 1，无法据此判断坏 EE 比例。

### 0.010.6 语料异质性核对（478 池抽样）

- `G1_WBT_SMPL_Brainco_Supermarket_Shelf_Organizing`：仅 **10 features**：`observation.state.robot_q_current`、`observation.state.hand_state`；动作 `action.hand`、`action.robot_wrist_ref`、`action.frame_axis`；258,607 行。
- `G1_Dex1_DiverseManip_DualArm_256x256`：仅 **7 features**：`observation.state`、`action`；413,538 行。
- → 与 32 合集的 37 字段 schema 不兼容；C1 的 478 池分级侦察必须以 schema adapter/字段映射白名单为前提，不能直接混成统一张量。32 合集内部同构是"免费的双空间监督"前提（已核实）。

## 0.011 本轮定义、推导与检验命题

### 0.011.1 定义 2 的零空间推导（为什么 EE-only 不够）

7-DoF 臂在非奇异构型下任务空间为 6 维，微分逆 `J⁺(q)` 给出最小范数解；通解为
`q̇ = J⁺(q) ẋ + (I − J⁺(q)J(q)) ξ`，`dim ker J = 7 − rank J ≈ 1`（奇异点处更大）。
- EE-only 监督只约束第一项，`ξ` 不可观 → 策略可在自运动流形上任意漂移（肘部姿态/碰撞/关节限位风险）；
- joint-only 监督把任务空间与零空间混在一起，模型需从有限演示中隐式学非线性运动学，空间泛化差（2512.17568 的论点）；
- 双空间损失 `L_space` 同时约束 `FK(q̂)=x̂`（任务空间）与投影 `(I−J⁺J)q̂=ξ*`（零空间姿态，来自数据的 joint 目标）。离线可直接从 37 字段数据构造；部署时用 metadata 的 `control_space` 只输出契约允许的一套 key。
- FK/J 来源（E11 待核）：Unitree G1 公开 URDF 或有；若无/版本不符，可用数据的 (q_t, x_t) 对拟合 FK：`φ*(q) ≈ x`，再以 `recomputed_ee_valid` 与留出集校验。评测端低层控制器是否与数据采集时同一套 IK/PD 也需 E11/E12 验证。

### 0.011.2 定义 3 的 PSM 残差与校准

- 观测包 `z_t ∈ R^{43}`（见 0.010.2）；叠帧 `z_{t−k:t}` 得 `Δz/Δτ`（速度），并可按需得加速度。
- 自模型 `f_ψ: (z_{t−k:t}, a_{t:t+H−1}, task_embed?) → ẑ_{t+h}`，h∈{1,2,4,8}。任务/语言可作为弱条件（同一本体在不同任务下动力学相同，但接触物不同；为避免任务过拟合，主版本只用本体+动作，任务条件消融放 E13）。
- 预测步长与观测粒度：若 `obs_delta_indices` 按 30Hz 帧计，一次调用即可取到块内历史帧（用于事后核对）；若按调用次数计，只能拿到 chunk 边界状态（预测窗 = T_a）。两种都训练/兼容，E10 先判定。
- 残差：`r_t = (z_{t+h} − ẑ_{t+h})^T Σ_b^{-1} (·)`（按坐标/关节分桶的协方差 Σ_b，分位数 τ_{1−α} 用 conformal 在留出 episode 上校准；α=1% 或 0.5%）。`S_t = r_t − τ_{1−α}`。
- 检测 H3：在留出集注入扰动（E13：状态扰动/动作丢失/关节冻结/外力脉冲/物体滑落的仿真或 E4 变体），测 AUC、检测延迟（帧）、nominal FA。**注意**：当前数据 nominal 全干净；扰动/人手干扰段在挑战数据中也可能有（5 类泛化里有人为干扰泛化），E1 需先探测数据里是否已有干扰 episode 可作真实负/正例。
- 假说 H2（FK/valid）：自监督 FK 拟合残差与 `recomputed_ee_valid`、q/x 分布是否相关；若 valid 恒为 1，则该掩码无信息量（降级为仅离线一致性检查）。

### 0.011.3 定义 4 的缓冲/时延推导

设 30Hz 帧周期 τ=1/30s；规划线程完成一个 H 帧 chunk 的时延分布为 C（含排队；N 端口共享后端取板级 p99）。消费端每调用一次消耗 T_a 帧，调用周期 T_a·τ（由评测端节拍决定）。
- 不饥饿必要条件（稳态）：`H / max(C, H·τ?)` 其实按帧生产率 = H / C 帧/s，消费率 = T_a / (T_a·τ) = 30 帧/s → `H / C ≥ 30` → `H ≥ 30·C`（帧）。若 C_p99=0.5s，需 H≥15；若 C=1s，需 H≥30；若 C 波动大，需按 p99 + 余量/多缓冲（双缓冲 B=2H）。
- 回包预算：每次 `get_action` 的时延记为 R（服务器收到请求→发回动作）。若缓冲命中，R ≈ 解析 obs + 查缓冲 + 打包动作（目标 <5ms）；若缓冲空，只能回退 hold/速度外推，并记录 starve。评测端每帧预算 = T_a·τ：T_a=1 → 33ms（R 最好 <5ms 留网络/评测端开销）；T_a=2 → 66ms；T_a=4 → 133ms。
- 带宽/图像成本（T_a=1 的隐藏税）：每调用一次，评测端都会按 `obs_delta_indices` 发送并 JPEG 编码所有声明 key。若图像每 key 叠 4 帧 × 4 相机 × 30Hz = 480 帧/s 的 JPEG 编解码；示例 `example_policy` 在 T_a=8 时仅 3.75 次/s。因此 T_a=1 方案必须把图像叠帧降到稀疏（如每相机 `[0]` 或仅高位的 `[-2,0]`），把本体状态叠密（`[-4,-2,0]`，无 JPEG 成本，msgpack 无损小向量）；或选 T_a=2/4。具体由 E14 以 mock server + run_client 实测 p50/p99/吞吐与 starve。
- 与 r3 的 C5 关系：r3 的 OptimalStop 在固定 T_a 内选 k* 并 pad；v4 把 `T_a` 与内部 `H` 解耦后，"提前停止/重规划"发生在缓冲层的 override/replan，不再依赖 pad 到 T_a 尾部；λ≈0、180s 预算监视器保留（T_a 变小后 180s 上限内可做更多修复步）。

### 0.011.4 命题 P1 的形式条件

若观测与动作满足：存在未知刚体变换 G（世界系→base 系）使世界系目标 x^w 映射为 base 系 `x^b = G x^w`；视觉观测的相机外参亦随 G 变换（或相对视觉足够）；策略输出相对 `Δx = x_t^{-1} x_target` 与 G 无关（左乘 G 消去）；则相对 EE 策略的输出对 G 不变。绝对 joint 目标 q* 随基座位姿/零点变化，需从像素/语言重新辨识。**限制**：视觉变换/相机标定噪声不严格满足，且零空间姿态与 base 系无关项（pivot/lower_body）不在此不变子空间内 → P1 只解释 EE 动作的泛化优势，不保证全身一致性（双空间项/PSM 补）。

### 0.011.5 自查与可反驳点

- 若 E13 显示线性外推已足够好、加入动作/状态后几乎无增益 → PSM 可退化为"解析跟踪误差 + 阈值"（零参数），仍可做 surprise；C17 降级实现。
- 若 E12 显示相对 EE 无明显优势或评测端控制器与数据不一致 → C16 降级为"内部双空间监督但部署 joint"；C17 仍有效。
- 若 E10 显示 offset 按调用步而非 30Hz 帧计 → PSM 历史窗变粗，需把 T_a 设小或只做边界预测（此时 T_a 解耦仍成立，且更依赖 T_a=1/2）。

## 0.012 创新点清单 v5（★主推 / ○候选 / ↓降权；变化：+2 新增、7 项升级）

**基线继承（r3，压缩）**：C1 语料池 478 分级侦察；C2 背景泛化（桌布颜色/纹理）；C3 RL 残差（收益上修）；C4/C8 已归档为 SceneKeeper-DM 组件；C5 chunk 与延迟工程（λ≈0、180s 预算）；C6 任务家族条件化/指令 paraphrase；C7 双臂先验（拆并入 C1/C15）；C9 世界模型主干（↓不做）；C10 服务守护/conformance CI；C11 SceneKeeper-DM（TOD 五层）；C12 SpellRobot 仿真 spike；C13 EvalBandit（含提交日历）；C14 候选生成/选择（同模型内）；C15 DST 信念头。r3 的关键事实（手册 180s、步骤分=关键步骤、5 泛化类型各 2 次、多次提交取最优、单模型约束、specialist 不存在、合集 32 闭环、478 池）继续作为约束。

**+C16 相对末端执行器双空间动作接口 ★（新增，本轮主推）**
- 动机：提交契约允许参赛方在握手时自选 `control_space ∈ {joint, ee}` 且互斥；数据 32/32 同构且同时含 joint 与 EE 动作流（0.010.4）；EE-only 丢零空间（7−6=1 维），joint-only 丢任务空间对齐（2512.17568）；2509.18644 证明相对 EE 动作空间 + 视觉（state-free）空间泛化更强。r3 从未做动作空间选型。
- 机制：内部规范表示 = (相对 EE 增量 Δx ∈ se(3)6, 零空间姿态 ξ ∈ R^1++)；训练用双空间损失（FK(q̂)≈x̂ 与零空间投影）；部署声明 `control_space="ee"` 时按 `x̂_{t+k}=x_t∘Δx̂_k` 还原为 base 系绝对 pose（接口要求）；声明 joint 时用 IK 还原并保留 ξ。出口严格裁剪为契约允许 key + 夹爪 + pivot + token，不许多带。
- 差异：不是"换一个动作头"，而是把动作空间当**接口级实验臂**（metadata 固定、需离线选型）；并用数据两套动作流做一致性与可行性监督；与 Dream4ACT 的"视觉动作接口"不同，我们保留可执行性（FK/IK/零空间），且不引入渲染/虚拟相机。
- 训练/资源：无需新数据；FK/IK 拟合 CPU；离线三臂对照 E12 小规模（复用 r3 的 E2 选型卡底座，小步数）。
- 落地：E10（契约语义）→ E11（FK/IK 与双空间一致性）→ E12（三臂离线对照）→ 选 c 写入提交 metadata；joint 作为降级臂。
- 风险：评测端低层控制器/URDF 与数据不一致；EE 奇异/限位；`recomputed_ee_valid` 恒 1 无信息量；metadata 一旦握手不可改（需赛前选型 + 提交日历管理）。

**+C17 本体感知自模型 / 传出副本（PSM）★（新增，本轮主推）**
- 动机：评测每步提供 43 维本体状态，但 r3 只把 q 当 DST 特征；2509.18644 警告绝对本体状态入主干会损伤空间泛化；而执行期没有任何"身体是否照做"的校验。数据的 action→next-state 跟踪差（MAE 0.0145–0.0193 vs 线性外推 0.0014–0.0026）证明控制器动态非平凡、需被识别。
- 机制：≤5M 的 f_ψ（GRU/TCN/小型 transformer），输入叠帧本体（相对量/速度）+ 已发动作（或目标序列），预测 h 步后本体；残差经分桶协方差 + conformal 校准为 S_t；四下游（NLU 绊线 / DST 相对特征 / 执行 override / repair 候选）。c=ee 时 f_ψ 是隐低层控制器 Φ 的代理。
- 差异：不需要触觉/力传感器（TacFRS 需要触觉；Sys0.5 是外部 319k 执行器且假设可直接高频接入）；不是世界模型（不预测像素/物体，只预测自己的身体）；标签完全自监督。PlanSpan 用视觉/运动启发式来自适应视界，我们反过来用本体 surprise 触发重规划，并受接口 T_a 固定约束。
- 资源：训练 ~10–15 GPU·h（32 集×30Hz 状态序列，轻量头）；推理 <1ms/step（CPU 可跑，不抢 GPU）；E13 离线 ~10 GPU·h。
- 落地：E13 先离线测（AUC/FA/延迟/校准），go 后接入 C5/C11/C15/C14；失败降级为解析跟踪误差阈值。
- 风险：nominal 数据干净、扰动样本少（需 E4 注入/真实干扰段）；分布漂移（clean 训练 vs 受扰评测）；若 offset 语义是调用步，短窗预测退化；不能把 surprise 变成频繁 add-on/离群动作（触发可信度条款）。

**C5 执行环升级 ↑（双时间尺度 + 异步锚定）**
- 变化：`T_a`（接口步长）与 `H`（内部规划视界）解耦；`action_chunk_size` 取小（候选 1/2/4），后台规划线程按 `H≥30·C_p99` 生成绝对目标缓冲；`get_action` 每步从缓冲取动作，缓冲空回退 hold/速度外推并记 starve；PSM surprise 超阈 → override（hold/回退/repair）并触发异步重规划；保留 λ≈0、180s 预算监视器、首步连续性投影、异步感知；新增动作限幅/平滑/统计离群审计（对应评测端可信度条款）。
- 资源：无新增模型（复用 VLA），工程改动 ~服务线程/缓冲/锁；E14 压测。
- 风险：见 0.015-1（延迟/饥饿/可信度/带宽）。

**C15 DST 信念头 ↑**
- 变化：特征增加 PSM 校准 surprise 向量（按坐标/子空间）+ 自模型预测差 + 速度；**不把绝对 q 作为主干输入**（消融验证 2509.18644 的过拟合风险）；标签/输出不变（相位、得分点完成度、目标物体状态、卡死分、P_success）。r3 的 E9 与本轮 E13 联合评测。

**C11 SceneKeeper-DM ↑**
- 变化：NLU 双通道（视觉绊线 + 本体 surprise 绊线，后者高频无标签）；Response-SMDP 状态加入 surprise 子空间与 PSM 校准置信；动作集补充"缓冲 override（hold/回退）"与"surprise 定位的 repair（重抓/重定位/pivot 修偏）"；对话记忆加入 surprise 时间线。维持 TOD 五层与代价尾部化。

**C14 候选生成/选择 ↑**
- 变化：候选生成加物理可行性掩码（IK 收敛、关节限位、零空间姿态、双空间一致性、PSM 预测代价）；surprise 时 repair 前缀进候选；所有候选仍在同一模型内（单模型约束）；对最终动作做平滑/限幅以保证统计规律性（防离群被可信度审查）。

**C13 EvalBandit ↑**
- 变化：arms 分层 = 接口臂（c、T_a、Δ_obs 栈型、resize、H；离线 E10–E14 先筛，握手后不可在线改）+ 行为臂（r3 的 θ_cal、c_switch、K/λ/模板等）。保留"多次提交取最优"的提交日历（checkpoint × 计分日）；在线探针仍走不计分单任务调试通道；每个接口臂记录完整配置可追溯，以应对规则修订重算。

**C1 语料 ↑**：32 合集（37 字段同构）必下并建统一 schema；478 池按 schema adapter 分级（G1_WBT 10 feat、DiverseManip 7 feat 不直混）；抽取 joint/EE 双流、valid 掩码、30fps 时序；建立相机键映射候选表（head_stereo_left/right → cam_left_high/right_high? 待 E10 核）。

**C10 工程 ↑**：按 web_policy.py 一手实现确认 per-port 单 PolicyService、连接内顺序处理、无内建并发/隔离；共享后端自做 dispatcher + 每 episode 状态锁；T_a 小步模式加 30Hz 回包守护、p99/starve/JPEG 吞吐日志、systemd 守护、断线重连、conformance CI（GitHub issue #1 套件仍 0 回复，维持自建）。

**维持**：C2、C3、C6、C7（拆并）、C9↓、C12；C4/C8 归档。**净变化：+C16/+C17 两项新增，C1/C5/C10/C11/C13/C14/C15 七项升级；无删减。**

## 0.013 主推方案 v4：PAL-UniBot（本体感知锚定层）

### 0.013.1 架构图

```
                    ┌──────────────────── PolicyService（每端口一实例；websocket）────────────────────┐
 obs(dict: 4cam JPEG解码后 + 7 state,             │ 0. 契约层（metadata 固定）: m=(control_space=ee, T_a=1|2, Δ_obs, resize)
       按 Δ_obs 叠帧) ─────────────────────────▶│    · 解析 z_t ∈ R^43（双臂7+7/夹爪1+1/EE6+6/lower15）+ 速度 ż_t
                                                 │    · 图像按 key 映射/缩放（只消费声明子集）
                                                 │ 1. 异步规划线程（慢，H=24帧 / 可调；CUDA 独立流）
                                                 │    SceneKeeper-DM(C15 DST b_t) + VLA(相对EE/零空间双头) + 候选(C14)
                                                 │    → 产出绝对 EE 目标序列（base 系）写入 ChunkBuffer B（双缓冲）
                                                 │ 2. PAL 执行环（快，get_action 每次调用执行，O(1)）
                                                 │    · 从 B 弹出下一帧 a_t；B 空 → hold/速度外推，记 starve
                                                 │    · PSM(C17): ẑ_{t+h}=fψ(z_{t−k:t}, B); r_t,S_t（分桶conformal）
                                                 │    · S_t>τ → override(B): hold/回退/repair + 触发重规划 + 记事件
                                                 │    · 更新 b_t（DST，只吃相对/速度/surprise，不吃绝对q进主干）
                                                 │    · 可行性门（C16）: IK/限位/零空间/一致性检查；不合法→joint/回退
                                                 │    · 输出打包：仅 ee 模式允许 key（EE pose×2+gripper×2+pivot+meta.token）
                                                 │ 3. 观测记录：latency p50/p99、starve、surprise 分布、动作差分平滑审计
                                                 └──────────────────────────────────────────────────────────┘
   训练侧：32合集(37字段同构) ──► ① FK/IK 自监督/校验(q,x,valid) ──► 双空间标签(Δx, ξ)
             + 478池 schema adapter ─► ② VLA: 图像+语言+相对/速度状态 → (Δx, ξ) 双头（部署只出 ee 绝对 pose）
                                      ③ PSM: fψ(本体历史+动作)→本体未来（自监督，全 32 集 + E4 扰动变体）
                                      ④ 可选 RL-Spice/失败课程（沿用 r3）
   评测侧：离线 E10–E14 选接口臂 m* ──► 握手 metadata 固定 ──► 每日时段提交日历 + 调试通道 10eps 探针
```

### 0.013.2 PolicyService 伪代码 v4（接口契约对齐版）

```python
class PALPolicy:
    # metadata 必须逐字符合 README §1；control_space 与 action_chunk_size 握手后不可变
    METADATA = {
        "control_space": "ee",              # 候选；由 E12 定；joint 为降级臂
        "obs_delta_indices": {              # 只声明模型消费的 key；状态叠密、图像叠疏
            "observation.language": [0],
            "observation.images.cam_left_high":  [-2, 0] if T_A <= 2 else [-10, -5, -2, 0],
            "observation.images.cam_right_high": [-2, 0] if T_A <= 2 else [-10, -5, -2, 0],
            "observation.images.cam_left_wrist": [-2, 0] if T_A <= 2 else [-10, -5, -2, 0],
            "observation.images.cam_right_wrist":[-2, 0] if T_A <= 2 else [-10, -5, -2, 0],
            "observation.state.left_arm":  [-4, -2, 0],
            "observation.state.right_arm": [-4, -2, 0],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.left_gripper":  [-4, -2, 0],
            "observation.state.right_gripper": [-4, -2, 0],
            "observation.state.lower_body":    [-4, -2, 0],
        },
        "image_resize": {...},              # 仅列为控成本；E14 定
        "action_chunk_size": T_A,           # 候选 1/2/4；由 E14 定
        "token": TOKEN,
    }

    def __init__(self, vla, dst, psm, buffer_cap=24):
        self.vla, self.dst, self.psm = vla, dst, psm
        self.buf = ChunkBuffer(cap=buffer_cap)      # 存绝对 EE pose 目标（base 系）+ pivot/gripper
        self.planner = AsyncPlanner(vla, dst)       # 后台线程/进程；每端口独立实例或带锁共享后端
        self.b_prev = None
        self.last_cmd = self.last_z = None
        self.starve = self.events = 0

    def get_action(self, obs):
        # 0) 契约解析：只读 metadata 声明的 key；输出 (T_a,·) float32
        z, z_dot = parse_proprio(obs)               # 43 维 + 叠帧速度
        # 1) 若缓冲低于水位，非阻塞触发规划（VLA 慢；不阻塞本次回包）
        if self.buf.needs_fill():
            if not self.planner.inflight():
                self.planner.submit(obs, z, z_dot, self.b_prev)   # 返回未来 H 帧目标
        # 2) 取执行帧；缓冲空则安全回退（hold 或线性外推）
        if self.buf.empty():
            self.starve += 1
            a_t = fallback_zoh_or_extrapolate(z, z_dot, self.last_cmd)
        else:
            a_t = self.buf.pop()
        # 3) 本体传出副本核对：我上一条命令身体照做了吗？（O(1)，CPU）
        r, S = self.psm.residual(z, self.last_cmd, self.last_z)   # 分桶 Σ + conformal τ
        if S > 0:
            self.events += 1
            a_t = safe_override(a_t, z, self.last_cmd, mode=self.policy.repair_mode(S, z))
            self.buf.override_prefix(safe_override(...))         # 截断旧计划，进入 hold/repair
            self.planner.trigger_replan(reason="proprio_surprise", severity=S)
        # 4) 慢信念：供规划线程；只传相对量/速度/残差
        self.b_prev = self.dst.update(z, z_dot, S, self.b_prev)
        # 5) 契约打包：严格仅允许 key；ee 模式禁带 arm；token 每次携带
        out = pack_ee(a_t, token=TOKEN, T_a=T_A)   # 形状 (T_A,·) float32；含 gripper×2 + pivot×1
        self.last_cmd, self.last_z = a_t, z
        return out
```

要点：`get_action` 的**快路径不调用 VLA**（只在后台线程）；缓冲命中时耗时仅为 obs 解析 + 查缓冲 + 打包（目标 <5ms）。`safe_override` 与 `repair` 必须平滑/限幅/速率受限，避免触发"动作统计规律性/离群"可信度审查。

### 0.013.3 接口配置卡（metadata 候选与选型依据）

| 字段 | 候选 | 选型依据/备注 |
|---|---|---|
| control_space | `ee`（主）/ `joint`（降级） | E12 离线对照；数据双流均可用；metadata 握手固定 |
| action_chunk_size T_a | 1 / 2 / 4 | E14：回包 p99、JPEG 开销、starve；T_a=1 反馈 30Hz 但图像栈要稀疏 |
| obs_delta_indices（state） | `[-4,-2,0]` 或 `[-6,-3,0]` | 速度/加速度估计；无 JPEG 成本；小向量 |
| obs_delta_indices（image） | `[0]`/`[-2,0]`（T_a 小）或 `[-10,-5,-2,0]`（T_a=8） | 图像是 JPEG 带宽/算力主要来源；只在需要视觉历史时叠 |
| image_resize | 高位 240×320 / 腕 128×128（示例）；E14/E2 调 | 影响带宽与视觉精度；key 必须在 obs_delta_indices |
| 内部 H | ≥ 30·C_p99 + 余量（如 24–32 帧） | 防缓冲饥饿；E14 实测 |
| 输出 key 集 | ee: 2×6 EE + 2×1 gripper + 1×7 pivot + token | 绝不多带（验证器拒 unknown key） |

### 0.013.4 与 r3 主推方案 v3 的差异（不推倒）

- v3 的主线（GenAnchor + SceneKeeper-DM + OC-Layer + EvalBandit、C15 DST、C11 TOD、C13 提交日历、E1–E9）全部保留；
- v4 新增 **PAL 执行层**（C16 相对 EE 双空间、C17 PSM、C5 的 T_a/H 解耦），把 v3 的"每 chunk pad/select"升级为"逐帧缓冲锚定 + surprise override"；
- 所有新增均遵守一手契约：只改 example_policy.py / 自己的 policy 类、只声明允许的 metadata、只返回允许 key、单模型、每端口状态隔离、180s 内；不添加评测期传感器。

## 0.014 实验计划（本轮增量 E10–E16；E10–E15 全部可离线/零真机）

| 编号 | 实验 | 协议/产出 | go / no-go 判据 | 成本 |
|---|---|---|---|---|
| E10 | **契约语义与接口探针 v2** | 本地起 run_server/run_client（mock policy）；核对 T_a=1/2/4 调用节拍、回包 p50/p99、动作验证器；用构造的 obs 验证叠帧形状/缺失填充/语言 [0]；核对 pivot 语义（数据 action.pivot 7 与 lower_body/base_command 关系）、相机键映射、`recomputed_ee_valid` 含义；确认 offset 单位（帧 vs 调用）——若无法从代码判定，列出需向组委会邮件确认的问题清单 | 本地 mock 通过；T_a=1 时缓冲命中回包 p99 <5ms；所有歧义有明确书面确认/保守设计；否则回退 T_a=2/4 或 joint | 0 GPU·h（CPU） |
| E11 | **双空间一致性 & FK/IK 可行性** | 32 集合集抽取 (q_t, x_t, action q, action x)；用公开 URDF（若无则数据拟合 FK）验证 FK(q)≈x、`recomputed_ee_valid` 分布、零空间投影；统计动作可达性/IK 成功率/奇异点；估算 joint↔EE 转换误差 | FK 误差 <1cm/1°（或 fitted FK 留出误差满足）；数据动作目标 IK 成功率 >99%（非奇异）；双空间监督可构造；否则 C16 降级为 joint 输出 + 内部一致性验证 | CPU/少量 GPU（~10 GPU·h） |
| E12 | **动作空间三臂离线对照** | 用 r3-E2 的选型卡底座（小规模/冻结主干探针）在 32 任务（或 8 任务子集）上训练/评测：A joint 绝对、B 相对 EE（state-free 视觉）、C 双空间(Δx+零空间)。测试集分层：位置扰动（对象位移）、未见物体、背景；另测试双臂/全身一致性 | B 或 C 在空间扰动分层 ≥ A +2pp 且无肢体碰撞/限位恶化；C 在零空间姿态误差显著优于 B；否则选 A | ~60–80 GPU·h（可复用小规模） |
| E13 | **PSM 自模型可行性** | 32 集合集状态序列（30Hz）；训练 f_ψ（GRU/TCN ≤5M）预测 h=1,2,4,8 步；对比零参数（持续性/线性外推/动作=下一状态）；按坐标分桶 conformal 校准；注入扰动（状态脉冲、动作冻结、随机关节、E4 手工干扰变体；若数据含真实人为干扰段则做真负/正例）；测 AUC、检测延迟、nominal FA | h=1–2 相对线性外推显著降低误差；扰动检测 AUC >0.85 且 nominal FA <1%（α 校准后）；否则降级为解析跟踪误差阈值 | ~10–15 GPU·h |
| E14 | **T_a/H 解耦与 N 端口压测** | mock 服务（同一 PolicyService 模式）+ 延迟注入（模拟 VLA C=0.2/0.5/1.0s、N=3 共享 GPU 排队）；测 T_a∈{1,2,4,8} × 图像栈 3 种配置：回包 p99、starve 率、吞吐、JPEG 编解码开销、1000 步稳定性；验证跨端口状态隔离与并发 | T_a=1 或 2 下回包 p99 <T_a·τ/3、starve <0.1%、无跨端口串扰；否则选 T_a=4 + 稀疏图像栈 | ~5 GPU·h（或纯 CPU mock） |
| E15 | **EvalBandit 接口臂仿真 + 提交日历** | 把 m（c/T_a/Δ_obs/resize/H）作为静态臂、行为超参作为在线臂；离线仿真"每次提交取最优"的方差收益曲线；定义调试日（10eps 单任务）与计分日（32×10）日程；每个臂配置可追溯 | 接口臂离线筛选胜出者明确；提交日历期望收益 >+0.5pp（沿用 r3 判据）；所有臂可重算（应对规则修订） | 0 GPU（CPU 仿真） |
| E16 | **集成/红队（依赖 E2/E12/E13/E14）** | conformance CI（GitHub issue #1 套件自建）；N 端口并发+状态隔离+断线重连；surprise override/repair 的动作统计审计（与常规动作分布对比、离群率）；180s 预算监视；policy 异常回退 | 全流程无验证器拒绝；override 动作不触发异常离群/不规则检查；断线自动恢复；状态零串扰 | 工程 + 少量 GPU |

**r3 既有实验的回填**：E1 增加 0.010 的 32 集 schema 抽取、相机映射、valid 分布、pivot 语义、478 池 schema adapter 白名单；E9 与 E13 合并（同一 DST 头评测，增加 surprise 特征消融）；E4 扰动变体同时生成 PSM 正例（E13）；E5/E7 的 Response-SMDP/OptimalStop 用 surprise 增强；E8A/E8B 候选选择加入 C16 物理可行性掩码；E2 底座选型卡新增动作空间臂（joint/EE/双空间）与 T_a 配置；E6 合并入 E15。

## 0.015 风险与开放问题（按优先级；更新自 r3）

1. **T_a=1 异步缓冲的契约/工程风险（本轮首要）**：依赖评测端按 30Hz 逐帧同步调用、且接受"缓存回包"模式；每步回包时延若因线程/GIL/共享 GPU 抖动，或 N 端口并发导致缓冲饥饿（starve），则闭环失效；图像 30Hz 叠帧的 JPEG 编解码/带宽是大规模隐性成本；评测端明确会看"每步时延与波动/动作统计规律性"。缓解：E14 先压测；默认候选 T_a=2（15Hz）；T_a=1 需 p99<5ms 才启用；图像栈降为 `[0]`/`[-2,0]`；缓冲双缓冲+看门狗；override/repair 做平滑/限幅/限速；向组委会确认内部异步实现的合规性。
2. **`obs_delta_indices` 偏移语义未一手确认（帧 vs 调用）**：README 说 "frame offsets from current step"，但桩环境无法验证；若按调用次数、T_a 大时历史跨度粗，PSM 预测窗/速度估计失真；图像与状态 union 选择可能泄露不需要的 key？缓解：E10 核对；设计对两种语义都兼容（按 T_a 缩放训练；先只依赖边界状态与速度保守估计）；必要时保守取 T_a 小。
3. **本体感知入模型的过拟合风险（2509.18644）**：若 C15 或 PSM 把绝对 q 当特征，可能损伤空间泛化（尤其位置、未见物体）。缓解：主干只吃图像+语言+相对/速度/surprise；绝对 q 仅用于 FK/IK 与 PSM 输入（PSM 输出为校准残差）；E12/E13 做特征消融对照；若 PSM 无增益，降级为解析跟踪误差。
4. **控制空间固定 + 隐控制器不匹配**：`control_space` 握手后不可改；若评测端低层 IK/PD 与数据采集控制器不同（如增益/限位/坐标系差异），相对 EE 目标会被不同地执行，C16/C17 的离线训练-部署 gap 变大；EE 奇异/关节限位可造成动作不可达；`recomputed_ee_valid` 在样本中全 1，无法提供坏 EE 负例。缓解：E11/E12 尽早验证；保留 joint 降级臂；PSM 用在线残差校准（分桶阈值）适应控制器差异；提交日前的调试通道做真机小步探针。
5. **PSM 扰动样本不足/漂移**：官方数据可能几乎干净（人工干扰泛化只有 2/10 且强度未知）；纯合成扰动（脉冲/冻结）与真实接触/人手推差异大；conformal 覆盖在分布漂移时失效。缓解：E4 生成更真实扰动变体；E1 扫描真实干扰 episode；用近似无分布/自适应阈值 + 在线校准；保守 α（0.5–1%）；把 surprise 仅作特征而非硬切换（可配置门控）。
6. **pivot/lower_body 语义与评测侧缺字段**：评测强制 `action.pivot`(7) 但目录未给 torso/d435 状态；数据有 torso 位姿/相机位姿，maybe 可离线反推 pivot 语义；若语义弄错，下肢/平衡动作可能错。缓解：E10 用数据统计+fk/控制说明书核对；pivot 头单独监督（数据 action.pivot 直接可用）；必要时 conservatively 沿用数据典型值/慢变平滑。
7. **评测可信度条款 vs repair/override/candidate switching**：评测端可看动作统计规律性、离群、不规律交互；surprise 触发的突变（急停/回退）可能被误判为异常或导致任务失败；r3 的候选切换也有同样风险。缓解：E16 动作分布审计；override 采用带宽受限/平滑轨迹而非跳变；限幅/裁剪到数据分位内；记录并最小化 override 频率。
8. **N 端口/并发与状态隔离**：web_policy.py 每个连接顺序处理、无跨连接并发/隔离；共享 GPU 后端需自做 dispatcher/批处理/锁；端口数必须等于未公开的 N；systemd 守护、断线重连、liveness /healthz 仍为硬指标。缓解：C10/E14/E16；per-port 进程 + 模型副本若显存允许；否则共享后端带 per-episode 状态字典 + episode_id 隔离。
9. **数据/语料风险（r3 维持并更新）**：478 池异质（WBT 10 feat、DiverseManip 7 feat）不可无脑混训；相机键映射/AV1 vs JPEG 压缩差；32 合集约 33,276 episodes 而非页面 32k 整；`recomputed_ee_valid` 分布待全量统计。缓解：C1 schema adapter、E1、E10。
10. **规则/评审开放问题**：规则修订权（可重算成绩，需配置可追溯）；N 未公开；得分点明细表仍登录墙后（r3 首要风险，维持）；"多次提交取最优"与每日单时段、不计分调试通道的约束（r3 已落地的 EvalBandit 日历）。已解除/降级：specialist 赛道不存在（r3）；prompt 改写合规（进程内自由度，r3）；control_space 参赛方自选（README 一手确认，本轮新增解除）。

## 0.016 本轮检索日志（全部一手，检索日期 2026-12-24）

**GitHub（api.github.com / raw.githubusercontent.com）**
- `https://api.github.com/repos/unitreerobotics/unibot_submission` → 200：pushed_at 2026-08-21T14:23:53Z、updated_at 2026-10-11T08:04:12Z、7 stars、1 open issue、7 forks；commits 2 条。
- `https://api.github.com/repos/unitreerobotics/unibot_submission/git/trees/main?recursive=1` → 9 blobs（README/README.zh/example×4/policy×2/requirements）。
- raw 全文：`README.md`（§1 metadata、§2 obs catalog/obs_delta_indices/image_resize、§3 action catalog/control_space/T_a、§4 token、§5 workflow/N 端口并发隔离、§6 延迟/动作统计可信度）；`README.zh.md`；`example/example_policy.py`（ACTION_CHUNK_SIZE=8、默认 obs delta、image resize、零动作）；`example/example_env.py`（OBSERVATION_SPEC、JOINT/EE_ACTION_SPEC、校验规则）；`example/run_client.py`；`example/run_server.py`；`policy/web_policy.py`（websocket、msgpack+JPEG q95、PolicyService 每连接顺序处理、/healthz、无内建并发隔离）。

**HuggingFace（datasets-server / hf api）**
- `https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset` → 32 items（全 G1_Dex1_* 名单，同 r3）；每项 lerobot 元数据：4 相机（head_stereo_left/right、wrist_left/right，640×480，av1）、fps=30、totalEpisodes 合计 33,276（969–1533 区间）；datasetsServerInfo numRows 区间 194,564–1,199,136。
- `https://datasets-server.huggingface.co/info?dataset=unitreerobotics/<32 集逐一>` → **32/32 均为 37 features**，全部包含所需 10 个关键字段（脚本核对）；三集（HangCup/ZipUp/PourOutMedicine）字段逐项一致；37 字段清单见 0.010.4。
- `.../info?dataset=...G1_Dex1_HangCup` → 15 obs.state + 17 action + 5 meta；`.../first-rows?dataset=...HangCup` → 42 行样本，30fps 时间戳，recomputed_ee_valid=1。
- `.../rows?dataset=...HangCup|ZipUp|PourOutMedicine&config=default&split=train&offset=0&length=100` → 前 100 行探针（0.010.5 表）。
- `.../statistics?dataset=...HangCup&config=default&split=train` → 仅标量特征可查；`recomputed_ee_valid` min=max=mean=1；列表特征统计未返回（局限）。
- 语料抽样：`G1_WBT_SMPL_Brainco_Supermarket_Shelf_Organizing` info → 10 features；`G1_Dex1_DiverseManip_DualArm_256x256` info → 7 features；`G1_WBT` 搜索前 5 条、`DiverseManip` 4 条官方仓库名单确认。

**arXiv（export.arxiv.org API，https）**
- 查询 `abs:"end-effector" AND abs:"vision-language-action"`、`abs:"proprioception" AND abs:"vision-language-action"`、`abs:"joint space" AND abs:"end-effector" AND cat:cs.RO`、`abs:"proprioceptive" AND abs:"manipulation" AND cat:cs.RO`、`abs:"efference copy" AND cat:cs.RO`、`abs:"forward model" AND abs:"proprioceptive" AND cat:cs.RO`、`abs:"action space" AND abs:"end-effector" AND abs:"imitation learning"`、`abs:"chunk" AND abs:"proprioception" AND cat:cs.RO`。
- 本轮命中并精读摘要（ids）：
  - 2612.36206 PlanSpan（Learning Adaptive Execution Horizons for VLA；SMDP 选执行视界，2026-12-22）
  - 2612.34336 StateVLA（持久 3D 状态学习，2026-12-21）
  - 2612.30045 TacFRS（触觉流反转高频修正冻结 VLA，2026-12-18）
  - 2612.30207 PWAM（灵巧手本体世界动作模型，2026-12-18）
  - 2612.36878 PPDPR（本体多接触检测与估计，2026-12-22）
  - 2612.19876 Sys0.5（动作生成与物理执行解耦，319k 参数本体反馈执行器，2026-12-12）
  - 2612.37085 ForceSteer（力引导噪声/柔顺 VLA RL，2026-12-22）
  - 2609.40153 Dream4ACT（共享视觉动作接口的多本体视频-动作建模，2026-09-30）
  - 2512.17568 Kinematics-Aware Diffusion Policy（整臂 3D 一致表示；EE-only 不足，2025-12-19）
  - 2509.18644 Do You Need Proprioceptive States in Visuomotor Policies?（绝对本体状态致空间过拟合；state-free 相对 EE 更强，2025-09-23）
- r3 记录的 32 任务/手册/榜单/语料池事实继续有效；本轮未重抓官网榜单与手册正文（无变化预期，留给下一轮/登录后 E1）。

**失败/受限尝试（记录方法论）**
- datasets-server `/statistics` 对列表特征只返回标量统计（列表列无 min/mean/std），无法离线直接得全量 `recomputed_ee_valid` 分布 → 需抽样/下载 parquet（E1 做）。
- `example_env.py`/`run_client` 的桩观测为全零、`get_observation` 仅按形状构造，不提供真实 30Hz 状态序列 → 无法离线判定 `obs_delta_indices` 的"帧"是原始帧还是调用步（列 E10 + 向组委会确认）。
- 评测端真实客户端/服务端未公开（只有本地 stub），N 未公开（README 示例 N=3 只是例子），无法验证生产评测的调用节拍与并发模型。
- 未改写/未调用任何登录态接口；未注册账号（r3 已将其列为 E1 前置待办）。

## 0.017 一句话押注（与想法区一致）

**押注 C16（相对 EE 双空间动作表征）+ C17（本体感知自模型/传出副本）+ C5 升级（T_a/H 解耦的异步执行缓冲）**：它们把 UniBot 契约里已存在却被忽视的三个自由度（control_space 二选一、action_chunk_size 全局可调、obs_delta_indices 叠帧）与 43 维本体感知组织成一个可离线验证的执行闭环；32/32 数据集已验证同时含 joint 与 EE 动作流与 30fps 本体序列，`action`→下一状态的非零跟踪差（MAE≈0.015）支持"识别控制器"而非"目标即状态"。
