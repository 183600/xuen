# 灵感循环 · UniBot 主题 第 4 轮（新循环第 1 轮；灵感词：末端执行器控制 / 本体感知）

> 检索日期：2026-12-24。承接第 3 轮（C1–C15 清单、SceneKeeper-DM、OC-Layer、EvalBandit、E1–E9 计划）。本轮先做一件 r3 没做的事：**把提交仓库的完整接口契约与官方 32 数据集的字段模式逐字段核实**（一手：GitHub raw 文件 + HF datasets-server）。结果发现两个此前未使用的自由度：`control_space ∈ {joint, ee}` 是**参赛方在握手时自选、且全文互斥**的全局动作空间；`action_chunk_size` 与 `obs_delta_indices` 是被写死在 metadata 里的时间/观测结构。官方 32/32 数据集共享同一 37 字段模式，**同时包含 joint 与 EE 两套动作流、43 维本体感知与 `recomputed_ee_valid`**。因此两个灵感词不必"加传感器/加模块"：它们对应契约和语料里已经存在、却未被作为闭环接口来用的两件东西——**动作坐标系**与**本体反馈信道**。

## 一、直觉解释（先于定义）

1. **末端执行器控制**：让人形 VLA 完成 32 种桌面任务，最自然的"发令语言"不是"7 个关节各转多少度"，而是"夹爪相对此刻位置右移 2cm、下移 1cm、转 5°"。EE 位姿是任务空间里的意图，对底座/零点/标定/冗余肘部姿态更不敏感；但它是 7-DoF 关节构型的**商映射**，丢掉 1 维自运动（null-space）姿态——只说"手在哪"会丢"肘在哪"，全臂姿态与碰撞需要关节侧信息（2512.17568 的整臂论点）。所以正解不是二选一，而是**任务空间表达任务、零空间保留姿态、FK/双空间一致性把两者对齐**。官方数据同时给了两套动作流，等于免费给了对齐监督；`control_space` 则是提交时的一次全局声明——选哪种、内部是否换空间，是可以做实验的**接口级变量**，不是实现细节。
2. **本体感知**：人闭眼也知道手到没到——靠传出副本（efference copy）：发给肌肉的命令留一份拷贝，与本体感觉回传的实际状态相减；差大 = 被挡/滑了/被推了/到限位了。r3 的 SceneKeeper-DM 只有视觉绊线（NLU），是"看见异常才知道"；而每次 `get_action` 都收到的 43 维本体状态（双臂关节 7+7、夹爪 1+1、EE 位姿 6+6、lower_body 15）从未拿来做**执行校验**。更关键的是新实证（2509.18644）发现：把绝对本体状态直接喂给视运动策略会过拟合训练轨迹、损伤空间泛化。因此本体感知的正确位置不是"再往主干输入塞 q"，而是**不进入主干、只做执行期校验的轻量自模型**：预测"我发出这段命令后关节/末端应到哪"，把预测-实测残差变成 surprise 信号。
3. **二者耦合**：选了 EE 动作空间后，评测端的低层 IK/控制器就是策略看不见的"身体闭环"。数据集恰好有 (q_t, x_t^target, q_{t+1}) 三元组，可自监督**识别这个隐控制器**：自模型学的是"评测器怎样执行我的指令"。当实际不跟指令走（IK 奇异、限位、碰撞、外力），surprise 抬头。于是：末端执行器控制给**指令坐标系**，本体感知给**对指令执行结果的核对**，两者合成执行层契约；再把 `action_chunk_size` 设为小值（T_a=1/2）并在后台用大视界 H 异步生成，就能把核对频率从"每块一次"提到接近 30Hz 的边界频率，同时不暴露 VLA 的推理延迟。

## 二、严谨定义

**定义 1（接口元数据与双时间尺度）**：一次提交声明 metadata `m = (c, Δ_obs, r, T_a, token)`：`c ∈ {joint, ee}` 在握手时确定、全 episode 不可变（README：「mutually exclusive」）；`Δ_obs` 为每个观测 key 的帧偏移列表（整数 ≤0、严格递增，0=当前帧；`observation.language` 只能 `[0]`），其 key 同时决定**哪些观测被发送**；`r` 为 image_resize 映射；`T_a = action_chunk_size ≥ 1`。评测器每次调用 `get_action` 后顺序执行 `A_j ∈ R^{T_a×d(c)}` 的 T_a 步，再调用下一次。定义**接口步长** = T_a 帧（反馈周期 T_a/30 s），**内部规划视界** H ≥ T_a 为策略内部缓存/异步生成的长度（不暴露）。传统 action chunking 隐含 H = T_a；本方案允许 H ≫ T_a（如 T_a=1, H=24），把"推理延迟隐藏"与"本体反馈频率"解耦。

**定义 2（相对 EE 动作与双空间一致性）**：令 x_t=(p_t,R_t)∈SE(3) 为 obs 的 `*_ee_pose_gripper_base`（6 维 xyz+rpy），q_t∈R^7 为同侧臂关节。相对 EE 动作 Δx_k = x_t^{-1} x_{t+k}（或 se(3) 对数坐标）；在 ee 空间部署时按 x̂_{t+k}=x_t∘Δx̂_k 还原为题面要求的 base 系绝对 pose。数据同一帧同时含 `action.*_arm` 与 `action.*_ee_pose_gripper_base`，故可构造双空间监督：
`L_space = ||FK(q̂) ⊖ x̂||_W + λ ||(I − J⁺(q)J(q)) q̂ − ξ||`，
第一项要求任务空间一致，第二项保留 7−6=1 维零空间姿态（ξ 来自数据 joint target 的零空间投影）。由于 EE 映射非单射，EE-only 丢自运动；joint-only 丢任务空间对齐；双空间二者兼得（命题 P1）。`observation.state.recomputed_ee_valid` 作监督掩码。

**定义 3（本体感知自模型 / 传出副本残差）**：令本体状态包 `z_t = (q_t^L,q_t^R,g_t^L,g_t^R,x_t^L,x_t^R,b_t) ∈ R^{43}`（b_t=lower_body，15 维；评测契约不含 torso 系 EE、相机/躯干位姿）。用 `Δ_obs` 叠帧可得速度 `ż_t`。自模型 f_ψ（小型 GRU/TCN，≤5M）以 `(z_{t−k:t}, 已发动作 a_{t:t+H})` 预测 `ẑ_{t+h}`；在可观测边界计算
`r_t = || z_{t+T_a} − ẑ_{t+T_a} ||_{Σ^{-1}}`，`S_t = r_t − τ_{1−α}`（τ 为按坐标/任务族分桶的 conformal 分位）。
原假设 H0：nominal 下 `P(S_t>0) ≤ α`；扰动（人推、滑落、碰撞、限位、卡死）使残差在特定子空间抬头（H3）。c=ee 时 f_ψ 等价于识别隐低层控制器 Φ(q_t,x_t^target)↦q_{t+1}（推论 3a）；S_t 同时供 C11 NLU、C15 DST 相对特征、C5 执行 override、C14 repair 候选生成（推论 3b）。自模型只吃相对量/速度/残差，**不吃绝对 q 进主干**，以避开 2509.18644 的状态过拟合。

**定义 4（T_a/H 缓冲可行性约束）**：帧周期 τ=1/30s；VLA 单 chunk 时延 C_p99（N 端口共享 GPU 取分位）。若每 T_a 帧调用一次且要求缓冲不空，则持续消费率为 30 帧/s，需 `H ≥ 30·max(C_p99, C_plan) + 安全余量`；每次调用的回包预算为 `R_budget = T_a·τ`（T_a=1 时 33ms；缓冲命中时应 <5ms 才能给序列化/网络留余量）。缓冲饥饿时回退 `ã = hold(last) 或 z 的线性外推`，并记 `starve`（可行性约束见产物 0.011 推导）。另：T_a=1 会把图像叠帧的 JPEG 编码/传输/解码 ×30，故图像栈应稀疏（如 `[0]` 或 `[-2,0]`），本体状态栈可密（`[-4,-2,0]`）。

**定义 5（接口臂，metadata-as-arm）**：把 `m` 的离散选择 c∈{joint,ee}、T_a∈{1,2,4,8}、Δ_obs 栈型、image_resize、内部 H 组成一个小臂集，交给 EvalBandit 离线筛选 + 调试通道定期探针。由于 c/T_a/Δ_obs 在握手时固定，在线不能逐 call 改；它们只能按"提交/调试日"整臂切换（EvalBandit 接口臂 + 提交日历），与 r3 的在线超参臂（θ_cal、c_switch）分层。

**两个可直接检验的命题**：
- **P1（相对 EE 不变性）**：若扰动只等价于世界系→base 的刚体变换（位置泛化/基座偏移），且视觉随之变化，则相对 EE 策略的输出与基座位姿无关；绝对 joint 目标策略需隐式重辨定。代价是零空间姿态不在不变子空间内 → 由双空间项补足。
- **P2（检测延迟-接口步长）**：同一扰动的检测延迟均值 ≈ (T_a/2)·τ + C_detect；T_a=1 相对 T_a=8 快约 4 帧（0.13s），代价是调用数 ×8、回包抖动风险与图像带宽上升 → 最优 T_a 由 E14 压测 + 线上调试通道定。

## 三、本轮一手核实的新事实（细节与证据见产物 0.010 / 0.011）

1. **契约全文拿到（GitHub 2026-12-24；repo 仍 2 commits、pushed 2026-08-21）**：完整树 README/example/run_server/run_client/example_env/example_policy/policy/web_policy；README 明确 control_space 二选一互斥、obs_delta_indices 同时决定"发哪些 key + 每 key 叠帧"、action_chunk_size 是全局固定值、动作数组必须 shape `(T_a, ...)`/float32/无多余 key、token 需在 metadata 与每次 `meta.token` 双处携带。
2. **观测/动作目录精确化**：评测 obs 只有 **4 路 480×640 RGB + 7 个状态 key（双臂关节 7+7、EE 6+6、夹爪 1+1、lower_body 15）+ language**；动作在 joint/ee 中二选一（joint: 7+7；ee: 6+6），但两种空间都必须返回 `action.pivot`（7 维）与夹爪（1+1）。数据集额外有 torso 系 EE、torso/d435 pose、legs/waist 分解、`recomputed_ee_valid`——**评测侧不提供**，只能离线作监督/滤波。
3. **32/32 官方挑战数据集同构**：datasets-server 逐一下载 32 个 `G1_Dex1_*` 的 info，**全部恰好 37 features**（15 个 observation.state 字段 + 17 个 action 字段 + 5 个 meta）。同时含 joint 与 EE 动作流、两种坐标（base/torso）、recomputed_ee_valid、pivot/gripper_controls/base_command 等。LeRobot 元数据：4 相机 AV1 640×480、fps=30、32 集共 33,276 episodes（969–1533/集）；相机键为 head_stereo_left/right + wrist_left/right，**与评测目录 cam_left_high/right_high/cam_left_wrist/right_wrist 命名不同**，映射待 E10 核。
4. **小规模定量探针（3 个数据集各前 100 行，官方 rows API）**：30fps 时间戳；`recomputed_ee_valid` 全 1；动作是"目标"而非下一状态——左臂 action→下一状态 MAE ≈0.0145–0.0157 rad，而持续性 0.0038–0.0071、两帧线性外推仅 0.0014–0.0026；EE 同构（action-target 0.0169–0.0193 vs 线性外推 0.0014–0.0021）。含义：a) 叠帧给的速度外推是强基线；b) 动作-实际之间有不可忽略的控制器动态，正需要自模型识别；c) 3 个数据集一致，支持 H2/H3 先离线测。
5. **语料异质性确认**：G1_WBT 示例仅 10 features（robot_q_current/hand_state → hand/robot_wrist_ref/frame_axis）；DiverseManip DualArm 仅 7 features（observation.state/action）。→ 478 池不可无脑混训，C1 必须做 schema adapter/白名单。
6. **新近文献定位（arXiv 2026-12-22 前后）**：PlanSpan（2612.36206，自适应执行视界 SMDP）、TacFRS（2612.30045，触觉高频动作修正）、Sys0.5（2612.19876，解耦动作生成与物理执行、319k 参数、本体反馈执行器）、PWAM（2612.30207，本体世界动作模型）、PPDPR（2612.36878，本体多接触检测）、StateVLA（2612.34336）、Dream4ACT（2609.40153）、Kinematics-Aware（2512.17568）、State-free（2509.18644，本体状态导致空间过拟合）。→ 我们与 PlanSpan 的差别：接口把 T_a 写死、不能逐决策自适应该值，我们反而解耦 T_a 与 H；与 TacFRS/Sys0.5 的差别：UniBot 无力/触觉且不暴露低层执行器钩子，只能用本体自模型 + T_a 小步接口模拟执行适配；与 2509.18644 的差别：我们把本体感知移出策略主干、只作执行期核对。

## 四、C 清单 v5：深化与修剪（不推倒重来）

- **+C16 相对末端执行器双空间动作接口 ★（新增主推）**：把 `control_space` 选择 + 相对 EE 动作 + 双空间一致性 + 零空间姿态 + 可解释的 FK/IK 可行性作为一层。默认候选：metadata `control_space="ee"`，内部用 (Δx, ξ) 分解，输出按接口还原为 base 系绝对 EE pose；joint 作为可替换臂与降级路由（需 E11/E12 选型）。同时输出必须严格裁剪为契约允许的 key（ee 模式不得多带 arm key，防验证器拒绝/可信度异常）。
- **+C17 本体感知自模型 / 传出副本（PSM）★（新增主推）**：≤5M 的 f_ψ 预测"发出动作后的本体状态"；residual 经 conformal 校准成 S_t → NLU 绊线 / DST 特征 / 执行 override / repair 触发。标签 100% 自监督（32 合集 + E4 扰动变体），离线零真机可 go/no-go。与 C16 耦合：c=ee 时它就是隐低层控制器 Φ 的代理模型。
- **C5 执行环升级 ↑（本轮关键结构发现）**：从"固定 chunk + OptimalStop pad"升级为**双时间尺度**：T_a 取小（1/2）、内部 H 大（24 帧左右）、后台线程异步生成 chunk 写入缓冲；执行环每步只从缓冲取动作，并在边界用 PSM surprise 触发 override/replan。保留 r3 的 λ≈0、180s 预算监视器；新增 starvation 回退（hold/速度外推）与 action 平滑（防统计离群）。这是把 PlanSpan/Sys0.5 的机制"塞进" UniBot 固定接口的正确形态。
- **C15 DST 信念头 ↑**：输入新增 PSM 校准 surprise 向量与自模型预测差（相对量/速度），**不新增绝对 q 直喂主干**；b_t 输出相位/得分点/物体状态/卡死/P_success 不变；surprise 提供无标签的"卡死/滑落"证据。与 r3 的 E9 合并为一套评测。
- **C11 SceneKeeper-DM ↑**：NLU 从视觉绊线扩为"视觉绊线 + 本体 surprise 绊线"双通道；repair 动作由 surprise 子空间定位（夹爪滑落→重抓；EE 朝受限→重定位；下肢偏差→pivot 修正）；对话记忆加入 surprise 历史。
- **C14 候选生成 ↑**：候选筛选增加**物理可行性掩码**（IK/关节限位/零空间姿态/K16 一致性）与 surprise 条件化的 repair 前缀；候选必须同模型内生成（手册单模型约束）；避免离群动作触发可信度条款（平滑/限幅/统计审计）。
- **C13 EvalBandit ↑**：arms 增加"接口臂"（control_space、T_a、Δ_obs 栈型、image_resize、内部 H）；提交日历与多次提交取最优维持；在线探针仍走不计分调试通道；离线 E10–E14 先筛接口臂，真机日只做少量高杠杆校准。
- **C1 语料 ↑**：32 合集同构（37 字段）必下并建统一 schema；478 池按 schema adapter 分级（WBT 10 feat / DiverseManip 7 feat 不可直混）；动作双流与 valid 掩码入库。
- **C10 工程维护 ↑**：按 web_policy.py 一手实现确认——每个端口一个 PolicyService、每个连接内 `get_action` 顺序执行、无内建跨连接状态隔离；共享后端需自做 dispatcher 与 per-episode 状态锁；新增 T_a=1 的 30Hz 回包/延迟稳定守护与日志（p50/p99/starve）。
- **维持**：C2（背景泛化）、C3（RL 残差）、C6（指令/任务家族）、C7（拆并维持）、C9 ↓（世界模型主干不做）、C12（SpellRobot 仿真 spike）；C4/C8 仍归档为 SceneKeeper-DM 组件。**净变化：+2 新增、C5/C15/C11/C14/C13/C1/C10 升级、无删减。**

## 五、主推方案 v4：PAL-UniBot（Proprioceptive Anchor Layer）

一句话：**把"相对 EE 动作（任务空间）＋本体感知自模型（执行核对）＋T_a/H 解耦的异步执行缓冲"做成夹在 VLA 与 UniBot 固定契约之间的 PAL 层**；VLA 仍只做原任务规划（继续 C15/SceneKeeper-DM 的慢思考），PAL 负责把命令翻译成契约允许的 ee 动作、确认身体是否照做、在 surprise 时立即 hold/repair。完整架构图、PolicyService 伪代码、metadata 配置卡见产物 0.013。

## 六、本轮实验（增量：E10–E16；前五个全离线零真机）

E10 契约语义/接口探针（0 GPU·h；run_client mock、offset 单位、pivot、相机键映射）；E11 双空间一致性与 FK/IK 可行性（32 集离线，~CPU）；E12 动作空间三臂离线对照（joint / relative-EE / dual，小规模/仿真）；E13 PSM 自模型可行性（预测误差 vs 线性基线、注入扰动检测 AUC/FA/延迟）；E14 T_a/H 解耦与 N 端口压测（mock 延迟注入、JPEG 带宽、饥饿率、回包 p99）；E15 EvalBandit 接口臂仿真 + 提交日历；E16 集成/红队（conformance CI、状态隔离、动作统计离群审计）。判据与成本见产物 0.014。

## 七、最大风险（一句话）

**把 T_a 调到 1 并把 VLA 放后台缓冲，前提是评测端真的按 30Hz 逐帧同步调用且容忍毫秒级回包与后台推理错峰；若 `obs_delta_indices` 的偏移实际按 chunk 而非帧计、或 N 端口共享 GPU 造成缓冲饥饿/时延抖动，本体感知闭环与 surprise 检测会同时失真。**

## 八、一句话押注

**本轮最值得押注：C16 相对 EE 双空间动作表征 + C17 本体感知自模型 + C5 的 T_a/H 解耦——它们不违反手册/接口、不添传感器、不改模型主干，却把契约里已存在但被忽视的两个自由度（control_space、action_chunk_size）与 43 维本体感知变成可离线验证（E10–E14）的执行闭环；32/32 数据集已验证同时含 joint 与 EE 动作流，`action`→下一状态的非零跟踪差（MAE≈0.015）证明"控制器需要被识别"而非"目标即状态"。**
