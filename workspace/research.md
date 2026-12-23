# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 新循环 R2（灵感词：遥操作 / 位姿估计）

> 检索日期：2026-12-23。对象确认：「宇树 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，32 项桌面任务，G1+Dex1 遥操作采集）。同站更宽泛的「世界物理 AI 大赛」仍是另一场赛事，本轮继续锁定 UniBot-V1。
> 本轮为跨轮迭代：基线 = 上一循环终版 **U-CAT v1**（C1–C9）。按「深化与修剪」推进，新增 **C10 Tele-Q**（遥操作质量与动作重标定）、**C11 PoseCanon**（坐标帧规范化）、**C12 PoseResidual / StereoPose**（立体度量与目标位姿残差），并据此修剪基线的 pivot 工作域扩展等。新终版命名 **U-TAP v1**（UniBot Teleop & Pose，C1–C12，详见产物区）。

## 0. 本轮检索与数据实证的重大增量

1. **遥操作数据本身第一次被我们直接量化**：对公开 parquet 的 5 个任务共 **1,196 episodes / 308,322 帧（≈2.86 h，约占全量 18.28M 帧的 1.7%）** 做时序分析，发现动作指令相对测量状态**领先 2–3 帧（67–100 ms）**：按姿态误差最优滞后，96.2% 的 episode 朝向最优滞后为 3 帧；综合最优滞后 72.4% 为 3 帧、27.6% 为 2 帧。滞后 0 时平均位姿误差 1.74 cm / 4.72°，取最优滞后降到 1.40 cm / 3.31°。这符合官方 `xr_teleoperate` 的管线语义：XR 腕/手位姿 → IK 目标 → 机器人跟踪，动作是「领先的目标指令」而非完美下一状态。
2. **位姿与坐标系标签大量内置，但评测端不直接给**：32 个赛事数据集的 parquet 还含 `state_torso[6]`、`state_d435[6]`、`left/right_ee_pose_gripper_torso[6]`、`waist_state_joint[3]`、`recomputed_ee_valid`、`action.action_torso/action.action_d435/action.waist_action_joint`；32 个数据集的 `recomputed_ee_valid` 均值全为 **1.0**。同时实测同一段数据下 base 系与 torso 系 EE 位姿平均差 **2.65 cm / 9.67°**（5 任务加权），32 任务 torso 俯仰中位数均值 **0.172 rad ≈9.83°**（范围 7.24°–13.71°）；跨 episode 的 d435 相机位姿极差均值可达 6.6 cm / yaw 17.6°。官方评测观测虽无 torso 位姿、相机外参和深度，但给了 `lower_body` 腰关节与 `ee_pose_gripper_base`，使「由腰关节/URDF 恢复 torso 帧」与「相对 SE(3) 动作」可行。
3. **头部相机很可能是校正双目对，官方有标定工具**：数据集含 rectified `head_stereo_left/right`（480×640×3，30 fps，AV1）及 `wrist_left/right`；提交观测的 `cam_left_high/right_high` 很可能对应头部双目，但**键名映射与评测端 rectify/基线仍未核实**。官方 `unitreerobotics/uni_calib`（UNICALIB v0.2.1，2026-11-27 提交）提供 G1 内参/外参/手眼标定、头部双目与 `reference_link` 结果文件，可作为标定与双目基线依据。
4. **辅助数据继续扩容，且直接补接触富集任务**：HF `unitreerobotics` 下 G1* 462 个、`G1_Dex1*` 162 个，其中 **143 个 `lastModified ≥ 2026-10-14`**；新增大量接触/装配类语料（Assembling_Motor、Install_Screw_Head、Open_Bottle_Cap、Cap_The_Pen、Put_Motor_Rotor_Into_Box 等），与榜单 stuck 类中的 T26/T12/T22/T09/T10/T14 需求匹配（许可细节仍待核）。
5. **榜单与评测信息没有实质更新**：`leaderboard_data.json` 仍 200，8 模型 × 32 任务矩阵与上一轮一致（MolmoAct2 29.7 → GR00T N1.5 20.5）；`runs_data.json` 由 567 变为 **404**；新出现 `runs.html`，但其逻辑只是把 `leaderboard_data.json` 的 256 个 (model, task) 单元复制洗牌后当 run 列表展示，不是新数据源；`leaderboard.html` 仍带 Coming Soon 占位/前端 fetch。飞书规则正文仍未取得。
6. **文献增量形成两条完整证据链**：遥操作数据质量（RINSE、DQAF、VR-DAgger/CR-DAgger、xr_teleoperate、TeleDex、2611.01759 人体姿态 VR 遥操作）与位姿/几何（Metric-VLA、PoseVLA、WACO、GEAR-VLA、ExStereo、StereoVLA、VLA³）。
7. **仍未核实（不得写成事实）**：飞书评分细则/评测次数/N；`cam_left_high/right_high` ↔ `head_stereo_left/right` 映射与评测端是否给出 rectify；评测时标定参数与 URDF 是否公开；完整 32 任务（而非 5 任务抽样）的 lag/质量分布；辅助数据许可条款；32,000 与 33,276 episodes 的差集；隐藏第 5 代场景。

## 1. 灵感词一「遥操作」：从采集背景，变成动作误差与数据质量的可挖掘结构

### 1.1 直觉解释
直觉上，遥操作只是「数据从哪来」的背景信息：G1 由人戴 XR 遥操作采集，数据多、物理真实，但模型在评测端看不到遥操作员，遥操作本身不能当模型输入，也不能从评测端在线调用，所以上一轮只把 169 h 数据当成物理标签来源（C1/C2）和课程/难度来源（C7），没有质疑「动作本身是不是干净的目标」。

### 1.2 检索与实测如何改写直觉
官方 `xr_teleoperate` 的管线把 XR 头显/手柄/手部跟踪映射成腕部位姿和 21 点手姿态，再经 IK/DexPilot 重定向成机械臂关节指令，主循环 30 Hz，默认 `arm_reference_mode="head_yaw"`；因此数据里的 `action` 是**遥操作目标指令**，`observation.state` 是**被控对象实际状态**，两者天然有时延、平滑度/停顿/抖动上的操作员差异。我们的时序实测直接证实了这一点：
- **指令领先 2–3 帧**：把动作与未来状态匹配比与当前状态匹配误差更小；若把动作当下一状态、或做时序平滑/重定时而不保留这段 lead，标签和闭环都会系统性偏 2–3 帧。
- **遥操作质量异质性很大**：同任务内速度 p95 jerk 的 p10→p90 可差约 2.6×（StackBowls 150→391；任务均值 75–264）；stall 帧比例从 PhotoFrame 0.4% 到 ConveyorSorting 12.1%，Conveyor 有约 58% episode 的 stall >10%；夹爪动作切换与 chatter 也随任务/操作员变化。这直接支持 RINSE（SAL/TED 平滑度筛选，1/6 数据 +16% 性能）、DQAF（子任务进度 + LDLJ + 动作饱和 + 夹爪 chatter + stalling 的遥操作质量度量）与 VR-DAgger（按不确定性/误差主动纠偏）一系证据。
- **人姿态估计作为遥操作输入有已知盲区**：TeleDex 用手机 6DoF 腕位姿 + 21 DoF 手态重定向；XR/人体姿态遥操作在腕部轴向旋转上有系统限制（2611.01759 明确做 wrist yaw 限制）。这提示数据里的朝向噪声不仅是控制器滞后，也含操作输入表示误差。

### 1.3 严谨定义（本轮采用的可操作定义）
对一条遥操作轨迹 $\tau$，记时刻 $t$ 的 EE 指令为 $a_t^{ee}\in SE(3)$，观测状态为 $s_t^{ee}\in SE(3)$，定义指令-状态滞后
$$
\ell^*(\tau)=\arg\min_{\ell\in\{0,\dots,6\}}\frac{1}{T}\sum_t\Big[\|p^a_t-p^s_{t+\ell}\|_2^2+\lambda\,\|\log(R^{a\top}_t R^s_{t+\ell})\|_2^2\Big],
$$
并在速度层用互相关校验。本数据抽样结果 $\ell^*\in\{2,3\}$ 帧（30 Hz 下 67–100 ms），朝向尤其稳定在 3 帧（96.2%）。
对数据质量，逐任务内标准化一个片段/轨迹质量分
$$
\tilde q_i=\frac{q_i-\operatorname{median}_{\tau\in\mathcal T}(q_\tau)}{\operatorname{IQR}_{\tau\in\mathcal T}(q_\tau)},\qquad
q_i=w_{\rm sm}\phi_{\rm sm}+w_{\rm st}\phi_{\rm st}+w_{\rm gr}\phi_{\rm gr}+w_{\rm at}\phi_{\rm at},
$$
其中 $\phi_{\rm sm}$ 为平滑度收益（LDLJ/TED/SAL），$\phi_{\rm st}$ 为扣除任务基线的 stall 惩罚，$\phi_{\rm gr}$ 为夹爪 chatter/无效切换，$\phi_{\rm at}$ 为动作饱和/越界；训练权重 $m_i=\operatorname{clip}(\exp(-\eta\max(0,-\tilde q_i)),m_{\min},1)$。
结论：遥操作在本方案中不是「背景」，而是三类可操作资产：**(a) 动作-状态时序校准/重标注**（H1/H3）、**(b) 任务相对质量分数与软重加权/筛选**（H2/H7，C10）、**(c) 观测历史窗设计**（必须包含最近 0.1–0.3 s 的密集帧，而非只有 0.5–1 s 稀疏历史）。同时**不**假设遥操作动作是完美 expert，不在评测端使用任何遥操作或人姿态输入；无硬件采集槽时不把主动 DAgger 当主路径。

## 2. 灵感词二「位姿估计」：从外挂抓取模块，变成坐标系基础设施 + 目标位姿残差闭环

### 2.1 直觉解释
直觉上，「位姿估计」就是给模型加一个 6D 物体位姿检测器，主要服务抓取阶段：先估物体在哪、怎么抓，然后交给策略。上一轮若把位姿估计当外挂模块，会认为它只在抓取任务有用，且需要额外标注/模型，收益不确定。

### 2.2 检索与实测如何改写直觉
本轮检索和自身数据表明位姿估计在 UniBot 里至少有四层，而且第一层的成本最低、覆盖面最广：
1. **坐标系基础设施（覆盖全部 32 任务）**：同一 EE 位姿在 base 与 torso 系平均差 2.65 cm / 9.67°，32 任务 torso 俯仰中位数约 9.83°（7.2°–13.7°），跨 episode 相机位姿 yaw 极差均值 17.6°。若模型在 base 系与 torso/camera 系之间混用标签，误差会直接被策略学进动作。WACO（2611.24360, 2026-11-18）指出 camera-to-base 外参漂移在策略中普遍被忽视，提出用 arm FK + 静态场景锚定的 world-anchored 规范化，在 LIBERO-PoseShift 与真机上分别 +13.2 / +36.7；GEAR-VLA（2606.08530）用相对 EE SE(3) 动作与本体规范化；PoseVLA（2602.19710）用相机中心坐标系的离散 pose token。我们的数据里已有 torso/camera 位姿与 torso 系 EE 标签，可用作辅助监督；官方评测端没有 torso/camera 位姿，但提供 `lower_body` 腰关节与机械臂关节，支持 FK 或轻量位姿预测头。
2. **头部双目即量测几何（需先核实映射/标定）**：官方观测有 4 路 RGB，无深度、无外参；但数据集头部左右相机是 rectify 过的双目对（疑似对应 `cam_left_high/right_high`），带宽 $B$、焦距 $f_x$ 已知时 $Z=f_xB/d$ 直接给度量深度。ExStereo（2610.04805）冻结 Fast-FoundationStereo 产出度量点云 + 多视角渲染 + action-stereo 交叉注意力，在 RoboTwin 双臂 10 任务上把 π0.5 从 51.2% 升到 76.4%；StereoVLA（2512.21970）与 VLA³（2611.40705）分别把交互区深度/相机参数预测与联合度量深度/相机位姿/动作用于鲁棒性。风险是评测端双目是否已 rectify、键映射与标定是否与数据集一致，必须以 E2 先验证。
3. **目标位姿残差闭环（覆盖高精度放置与接触装配）**：Metric-VLA（2611.37830）把任务推理成 3D 物体位姿 token（当前位姿 + 目标位姿残差），用视觉 track 与夹爪运动学 IMM 持续更新，在 π0.5 上把 LIBERO-Pose 17.4→71.3、ROP 24.0→72.7，且 CAD-free；这正对应 UniBot 榜单上高方差放置与 stuck 装配任务（如 T07/T23/T01/T17/T06/T30、T26/T12/T10/T14）。我们不需要真值 CAD：可从头部双目/腕部相机得到当前 object pose，跟踪目标位姿残差 $g_t$，作为动作专家条件与 C1 的步骤判定特征。
4. **姿态估计也给出风险约束**：遥操作侧人体姿态估计误差（尤其腕部轴向角）说明「不要盲目信任单目视觉 pose 或人体 pose」；位姿通道必须带置信度门控与裁剪，且在标定/双目未核实前保持 RGB 回退。

### 2.3 本轮采用的形式化对象
记 base→torso、base→camera 的位姿为 $T_{tb},T_{cb}\in SE(3)$；EE 位姿 $T_{eb}$，其 torso 表示 $T_{et}=T_{tb}^{-1}T_{eb}$；规范化相对动作
$$
\Delta T_t^{\rm can}=T_{e,t}^{{\rm can}\,-1}T_{e,t+\ell}^{{\rm can}},
$$
推理时再用预测的 $T_{tb}$ 把内部 torso/camera 系动作变回官方 base 系 EE 动作（官方 `action.left/right_ee_pose_gripper_base` 为 base 系，最终输出必须遵守接口不变）。双目深度 $Z=f_xB/d$；当前/目标位姿 $T_t,T_G\in SE(3)$，位姿 token $q_t=[p_t,r_6(R_t)]$，目标残差 $g_t=[(p_G-p_t)/\sigma_p,\,r_6(R_GR_t^\top)]$，用于动作专家条件与 C1 的位姿残差步骤判定
$$
e_{\rm pose}(t)=\big\|\log(T_t^{-1}T_G)\big\|_W.
$$
结论：位姿估计不是「加一个检测器」，而是 **C11 坐标系规范化层（先做、覆盖全任务、最低成本）** + **C12 双目度量/位姿残差通道（高收益但需核实映射标定）**；C1 仍做复用枢纽，但它的步骤验证从「图像/接触」升级为「图像+接触+位姿残差」。

## 3. 本轮自己的数据实证（公开 parquet / meta 统计，非二手结论）

**样本**：5 个赛事任务的部分 episode，共 **1,196 eps / 308,322 帧 / ≈2.86 h（1.69% 全量）**：StackBowls 143 eps/40,550 帧、HangCup 324/63,999、PlacePhotoFrame 353/91,349、Unlock 15/4,438、ConveyorSorting 361/107,986。全 32 任务统计来自 HF `meta/stats.json`（33,276 eps / 18,282,246 帧）。

| 指标 | 实测（本轮新） | 解释 / 对方案的作用 | 置信度 |
|---|---|---|---|
| 指令-状态滞后 $\ell^*$ | 全部样本 episode 的最优滞后 ∈{2,3} 帧（67–100 ms）；朝向 96.2% 为 3 帧；综合 72.4% 为 3、27.6% 为 2 | 动作是领先目标；禁止把动作当下一状态做对齐/平滑；观测历史需含最近 0.1–0.3 s 密集帧；做 lag-aware loss/shaper | 高（5 任务 1196 eps）；全 32 任务未复算 |
| 动作-状态位姿失配 | lag=0 时 1.74 cm / 4.72°；最优滞后时 1.40 cm / 3.31°（逐任务 pos 0 1.35–1.81 cm，ori 0 3.83–5.57°） | 时延/跟踪误差量级 ~1.5 cm、~3–5°；与 C8 姿态容差、C1 步骤验证阈值直接相关 | 高（样本），非官方评测统计 |
| base 与 torso 系 EE 差异 | 平均 2.65 cm / 9.67°（逐任务 2.13–3.46 cm / 8.57–10.94°）；32 任务 torso pitch 中位数均值 0.172 rad（7.24°–13.71°） | base 系动作无法直接当 torso 系标签；C11 规范化可消除这一系统性偏差 | 高（32 任务姿态统计 + 5 任务位姿对） |
| torso/相机位姿变化 | torso pitch 跨 episode 极差均值 0.156 rad、最大 0.506 rad（OrganizeTools）；单 episode 内多 <0.01 rad（Conveyor 个别到 0.06）；d435 跨 episode 极差均值 6.6 cm / yaw 17.6°；单 ep 内多数位置变化 4–23 mm、朝向 1.1–3.9° | 位姿在 episode 间变化大、episode 内近似固定 → 支持基于官方腰/臂观测的 per-episode torso/cam 估计与在线校准（WACO 式） | 中高（stats + 样本） |
| EE 标签有效率 | 32 数据集 `recomputed_ee_valid` 均值全 = 1.0（最小=最大=1） | 无需做 EE 位姿缺失过滤；位姿辅助监督在 32 任务上全覆盖 | 高（HF stats 全 32） |
| pivot 可动性 | pivot 0–2（vx/vy/yaw）在抽样帧上 q90−q10≈0、q99 偏差 ≤0.007（少量长尾）；32 任务中 31 个 pivot 3/4 无有效变化（常见固定档 0/0.15），仅 OrganizeTools pivot3/4 极差 1.085/0.627 | 基线「pivot 工作域扩展」应修剪降级为固定姿态/极窄补偿；C8 不再把 pivot 当主动通道 | 高（32 stats + 抽样帧），但少量离群值仍在 |
| 遥操作质量异质性 | 速度 p95 jerk 同任务 p10→p90 约 2.6×（150→391）；跨任务均值 75–264；stall 0.4%–12.1%（Conveyor 58% eps >10%）；夹爪切换 5–25/ep、chatter 3–9 | 证明「质量需按任务内标准化」；支持 C10 软重加权与筛选；stall 不能跨任务直接当坏样本 | 中（部分数据、原始量纲；需全量验证） |
| 榜单/接口 | 8 模型 × 32 矩阵不变；runs_data.json 404；runs.html 仅复制洗牌 leaderboard 单元；规则未公开 | 无新榜单先验；以 C1 自建验证信号为主，不依赖不可得的 run 级数据 | 高（页面与接口实测） |

**由表直接推出的三件事**：（a）「动作标签时序与坐标系」是零标注成本、全任务受益的修正，优先级高于再堆模型；（b）双目/位姿残差值得做，但前提是 E2 核实键映射/标定/rectify，否则不把位姿当硬闭环；（c）遥操作质量可以做软权重/课程，但 stall/jerk 阈值必须按任务标准化，且先做 E13 固定预算消融，避免把 Conveyor 的合法等待误删。

## 4. 本轮战略判断：U-TAP v1（保留 C1–C9，新增 C10–C12）

### 4.1 变化概览
- **保留并小修**：C1（Rubric 信号枢纽，接入 C12 位姿残差验证）、C2（数据引擎，加入 lag/quality/frame 标签与刷新后的辅助语料）、C3（backbone 先行，增加 stereo/pose-aware 配方）、C4（推理编排，加最近密集历史与 lag-aware chunk）、C5（UniBot-OS，加标定注册表、SE(3)/6D 变换与帧编码器）、C6（评分口径，加 teleop 质量与位姿验证指标）、C7（课程采样，加入任务相对质量权重/姿态难度）、C9（RMA + 视觉地形 + 位姿/相机鲁棒化）。
- **改造**：C8 剪掉「pivot 工作域扩展」；保留 space bake-off、接触阶段识别，把 min-jerk 重定时改成 **lag-aware**（必须先对齐 2–3 帧 lead，再平滑，避免人为增加延迟）。
- **新增**：
  - **C10 Tele-Q**：遥操作质量评分、软重加权/筛选、lag 估计与动作重标定、任务内标准化。
  - **C11 PoseCanon**：base/torso/camera 坐标帧规范化、由关节 FK/辅助头估计 torso/camera 位姿、相对 SE(3) 动作、测试时外参校正与相机系 pose token。
  - **C12 PoseResidual / StereoPose**：头部双目度量深度、无 CAD 目标位姿残差 token、C1 位姿残差步骤验证与置信度门控。
- **观察不采用**：主动遥操作/DAgger 采集（VR-DAgger、CR-DAgger，缺评测端硬件槽与数据回传）、额外深度/力觉传感器（接口不给）、全量仿真到真机 RL（评测接入未知）、从零训练、手工 HSV 全局方案、UnifoLM 模型服务替代方案。

### 4.2 一句话押注
**本轮押注从 C1 的验证层，前移到它的几何前置 C11 PoseCanon**：在 base/torso/camera 帧未统一、动作-状态 2–3 帧 lead 未对齐时，C1/C12 的位姿残差都会算在错误坐标与时刻上；先做 C11 成本最低、覆盖 32 任务，并能把 C1 继续作为复用信号枢纽放大。

### 4.3 待核实与下轮首要动作
1. E2 核实 `cam_left_high/right_high` ↔ `head_stereo_left/right`、rectify、UNICALIB 外参与官方评测端相机内参是否一致；
2. E12 在全 32 任务（或更大抽样）上复算 lag 分布与「lead-aware loss/shaper」是否真提分；
3. E14 用 32 数据集已有 torso/camera 标签与 `lower_body` 关节做 FK/辅助位姿头，核对误差与转换回 base 系动作是否一致；
4. E13 用任务内标准化质量分做固定预算/软权重消融，检验是否伤害 Conveyor/动态任务；
5. 继续追官方是否公布评分细则、评测次数与榜单 run 数据。

**本轮最大风险（一句话）**：若把离线抽样的 2–3 帧 lag 与 torso/相机位姿差异当成评测端确定事实，而忽略 `cam_left_high/right_high` 映射/标定/评测闭环差异并过早把位姿残差当硬反馈或把遥操作质量做硬过滤，C11/C12/C10 会把离线修正收益变成实机误报、帧错配与负迁移。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 参赛创新点清单 · 新循环 R1 / U-QI v1（灵感词：数据质量 / 意图理解）

> 赛事对象：宇树 UniBot 世界挑战赛（UniBot-V1，unibot.unitree.com）——Unitree G1 + Dex1 夹爪，32 项真机桌面任务，通才单模型赛道，按平均成功率 + 平均步骤分综合排序。与宇树「世界物理AI大赛」（8 大类目、$10M/年、含 LOCOMOTION 全地形，unitree.com/cn/challenge/World_Physical_AI_Competition）区分，前者为本清单对象。
> 迭代基线：上一循环终版 **U-CAT v1（C1–C9）**。本轮按「深化与修剪」升级为 **U-QI v1**（UniBot-Quality-Intent，C1–C11）。
> 检索日期均为 **2026-12-23**（另注明者除外）。

## 0.1 赛事情报核实（本轮增量）

| # | 事实 | 来源 | 核实状态 |
|---|---|---|---|
| 1 | UniBot 官方榜单数据接口可读：`leaderboard_data.json` 含 8 模型 × 32 任务完整矩阵（与上轮一致）；Top8 = MolmoAct2 / WALL-OSS-0.5 / DreamZero / Spirit-v1.5 / DM0 / PI-0.5 / GigaBrain-0 / GR00T N1.5 | https://unibot.unitree.com/leaderboard_data.json | ✅ 已核实（本轮复抓） |
| 2 | `runs.html` 逐次运行记录仍显示 **Coming Soon**；`runs_data.json` 反爬未解（沿用上轮） | https://unibot.unitree.com/runs.html | ✅ 已核实（本轮直抓） |
| 3 | 赛制口径：32 任务 / 32,000 演示 / 169 小时（挑战页）；HF 32 集合实际 33,276 eps / 169.28h / 811GB；双指标=平均成功率+平均步骤分 | 挑战页 + HF（前轮） | ✅ 沿用 |
| 4 | 五类泛化场景：位置变化 / 干扰物存在 / 桌面背景差异 / 未见物品 / 人为干扰 | 凤凰网 2026-07-10（前轮全文） | ✅ 沿用 |
| 5 | 提交接口（README 339 行）：观测 11 键、`obs_delta_indices` 声明式选键+历史帧栈、`image_resize`、`action_chunk_size≥1`、`control_space` joint/ee **提交级互斥固定**、`pivot[7]` 全程共享、token 双检、N 端口自 8765、§6 动作统计规律可能公开 | unibot_submission README（前轮全文） | ✅ 沿用 |
| 6 | 32 个赛事数据集 `lastModified` 统一为 2026-10-14（批量版本更新），需 diff 校验；另有同本体辅助公开集（Wipe_Table、DiverseManip 双/单臂、DualRobot_Clean_Table、Bag_Insert 等） | HF API（前轮） | ✅ 沿用 |
| 7 | found34（Muscle Memory）审计：10 任务 supervisor 从未发闭合指令、9 任务相位错分、启发式 100/100 误报；`close_cmd_max` 校准失败 | HF 模型 README（前轮） | ✅ 沿用（负样本库） |
| 8 | **数据质量文献（本轮新）**：QoQ（influence functions 定义质量=验证损失贡献，arXiv:2603.09056）；Scizor（无标注 transition 级策展：进度预测+去重，平均 +15.4%，arXiv:2505.22626）；ATHENA（VLA 多任务影响函数，313.4× 加速，50 任务 50%/66.7% 数据达或超全量，但 random/oracle 过滤 66.7% 掉到 50.0%/47.3% vs 全量 60.0%，arXiv:2606.16208）；AXIS-Bench（5,000 次优演示/24 任务/3 VLA，条件化偏好 episode 标签、过滤偏好 chunk 标签，模型相关反转，真机 9.6%→31.7%，arXiv:2610.18869）；ABot-M0（六源 600 万轨迹/9,500h，约 16% 丢弃；列明指令错位/异常动作/帧率错配等，忽视文本对齐退化为 VA 模型，arXiv:2602.11236） | arxiv.org 摘要页 | ✅ 已核实（摘要级） |
| 9 | **意图理解文献（本轮新）**：IntentVLA（历史条件短时意图解决 aliasing/inter-chunk conflict；AliasBench 12 任务，EMNLP 2026）；DIAL（可微分潜在意图瓶颈 + 未来视觉 foresight，两阶段训练；RoboCasa GR1 Tabletop 70.2%、1/10 演示、未见物体零样本，arXiv:2603.29844）；IntentionVLA（显式意图推理课程 + 压缩推理；直接指令 +18%、意图指令 +28%，OOD >2×，arXiv:2510.07778）；HRI 旁证 BALI/HINT-Plan/GUIDER（低权重） | ACL Anthology / arxiv.org | ✅ 已核实（摘要级） |
| 10 | 仍未核实：飞书规则正文（评分公式/N/评测次数）；2026-10-14 diff 内容；辅助数据集许可；官方相机键名 `cam_left_high/right_high/left_wrist/right_wrist` vs HF `head_stereo/wrist` 映射；`c_m` 官方解释 | — | ⚠️ 待核实 |

### 0.1.1 榜单全矩阵关键结论（沿用上轮全量 256 格核验）

| 排名 | 模型 / 队伍 | 平均成功率 | 步骤分 | 平均时长 | c=step/SR |
|---:|---|---:|---:|---:|---:|
| 1 | MolmoAct2 / DexHacker | 29.7 | 39.0 | 44.0s | 1.313 |
| 2 | WALL-OSS-0.5 / Generalist Robotics | 28.5 | 38.9 | 43.7s | 1.365 |
| 3 | DreamZero / World Model Lab | 27.9 | 37.9 | 44.6s | 1.358 |
| 4 | Spirit-v1.5 / VLAGO | 25.9 | 34.4 | 45.2s | 1.328 |
| 5 | DM0 / Embodied AI Institute | 23.5 | 31.7 | 45.1s | 1.349 |
| 6 | PI-0.5 / RoboReasoner | 22.8 | 30.6 | 43.9s | 1.342 |
| 7 | GigaBrain-0 / xembody | 22.6 | 29.5 | 43.8s | 1.305 |
| 8 | GR00T N1.5 / Humanoid Dynamics | 20.5 | 28.1 | 44.7s | 1.371 |

1. 逐任务步骤分 = $c_m\times SR_{task}$（256/256 格匹配）→ 公开矩阵只含逐任务 SR + 每模型标量 c；成功率主导，c 反映失败偏晚程度，区间 [1.305,1.371]（相对上界 ~5%）。
2. 官方难度标签与经验难度脱钩（易/中/难组均值 ≈26.0/24.7/24.6）；排序必须用经验难度。
3. 任务干预分两类：**高方差类**（T01/T30/T06/T27/T07/T17/T12/T03，spread 21.7–29.4）——部分队会做，C11 意图/相位歧义假设主战场；**全员卡壳类**（T26/T12/T22/T14，低均值；T09/T02/T28 spread 7.9–9.0）——接触装配/精密操作瓶颈，C8 塑形/C1 接触验证主战场。
4. 各模型强弱无互补覆盖：没有任何模型同时解决高方差类与卡壳类；avgDur 全部 44±1s，分差在成功率而非速度。

## 0.2 数据与接口要点

### 0.2.1 32 任务资产（沿用上轮表，本轮新增质量/意图列）

| 分组 | 任务（T-ID） | 直觉干预归因 |
|---|---|---|
| 高方差组（spread≥20） | T01 挂杯 29.4 / T30 便签 27.0 / T06 颜色排列 25.9 / T27 碗堆叠 25.0 / T07 相框 24.4 / T17 文具 24.0 / T12 开锁 21.9 / T03 装娃娃 21.7 | 相位/顺序歧义、子目标多 → C11 意图 + C10 对齐审计优先；同一任务多成功策略需保留多样性 |
| 卡壳组（均值低或 spread≤10） | T26 插网线 17.7 / T12 开锁 20.1 / T22 拼写 21.8 / T14 倒药 22.7；T09 工具箱 7.9 / T02 水果 8.8 / T28 耳机 9.0 | 接触装配/精密操作 → C8 塑形 + C1 接触签名；数据质量主要防错标，不靠删数据 |
| 长时程/高风险 | T06 avgDur 59.7s / T24 传送带 58.2s / T19 拉链 59.2s / T32 水转移 59.4s | 意图迟滞与 chunk 冲突风险高；T24 动态任务需避免过度平滑 |

（完整 32 行超人指标、76 score_steps、eps/时长见上一轮产物表，本轮沿用并加质量列。）

### 0.2.2 辅助公开语料（轴 A，沿用）

| 类别 | 数据集 | 本轮用途 |
|---|---|---|
| 清洁/擦拭 | G1_Dex1_Wipe_Table、Erase_Board、DualRobot_Clean_Table | 接触力控预热 + L0 质量清洗样本 |
| 双臂/单臂多样 | G1_Dex1_DiverseManip_DualArm_128/256、_SingleArm_128/256 | 双手协调先验、分辨率/意图条件消融 |
| 装袋/杂项 | Bag_Insert、Prepare_Fruit、Pack_PencilBox、Pack_PingPong | 放置类预热；指令-动作对齐可得性高 |
| 旧版重复 | Fold_Towel / Pour_Medicine / Organize_Tools（2026-01） | 版本 diff 与跨版本质量稳定性检查 |
| 仿真 | PickPlaceCylinder/RedBlock/StackRygBlock _Sim | 仅消融（意图/质量标签可控） |
| 全身 | G1_WBT_Dex1_Put_Clothes_into_Washing_Machine | pivot/躯干通道监督 |

### 0.2.3 接口约束（C4/C8/C10/C11 依赖）

- 观测：4×[480,640,3] RGB + left/right_arm[7] + left/right_ee_pose_gripper_base[6] + left/right_gripper[1] + lower_body[15] + language[str]；`obs_delta_indices` 决定发什么 + 历史栈（C11 的 $o_{t-H:t}$ 与 C9 的 proprio 历史均免费）；`image_resize` 逐相机省带宽。
- 动作：left/right_gripper[1] + pivot[7]（共享全程可发）；joint 模式 left/right_arm[7]；ee 模式 left/right_ee_pose_gripper_base[6]；chunk 长度自定。
- `control_space` 提交级固定；token 双检；N 端口 8765 起 per-port 隔离。
- §6：逐步延迟与动作统计规律可能随成绩公布（C8 塑形与 C6 计分证据源）。

## 0.3 创新点清单 · U-QI v1（C1–C11）

### C1 · Rubric-32：官方 score_steps 驱动的可验证相位/子目标层【保留 · 升级为质量对齐与意图监督双源】

- **动机**：found34 审计（10 任务无闭合指令、9 任务相位错分）；ABot-M0 证明忽视指令/子目标对齐会让 VLA 退化为无语言接地的 VA；IntentVLA 证明相位歧义导致 chunk 冲突；官方 76 score_steps 是现成相位真值。
- **与现有方案差异**：注册表驱动：T01–T32 中英描述 + 76 score_steps 编译为子目标 checklist；接触事件（Dex1 cmd/meas 自举阈值，量程 5.5→0）+ 视觉关系验证器 + 官方权重 → 输出 `step_done/stalled/regressed` 与当前候选子目标 $r_t$、置信度与证据。
- **本轮新增输出**：① 给 C10 的对齐证据（该 episode 的语言/动作/相位是否一致）；② 给 C11 的子目标监督标签 $s_t$；③ 给 C4 的事件门控信号。
- **可行性**：高；76 步仅 2–5 级/任务；33,276 eps 可离线构造正样本，found34 为负样本库。
- **步骤**：① 注册表编译；② 接触事件分段对齐（E1）；③ 逐 step 验证器（规则→学习，VLM fallback）；④ 输出相位/对齐/意图三组标签；⑤ found34 负样本测 FP/FN；⑥ 接入 C4/C6/C7/C8/C10/C11。
- **风险**：误报打断、未见物品规则失效、相位错标污染质量/意图监督。对策：置信度门控、离线阈值校准、学习型验证器优先、低置信样本不进入 C10/C11 监督。

### C2 · Unified-54/60 数据引擎【保留 · 升级为质量标签化数据管线】

- **动机**：169.28h/33,276 eps（811GB）；32 repo 命名/相机键/夹爪范围不统一；2026-10-14 批量更新；ABot-M0 显示异源数据约 16% 应清洗。
- **差异**：注册表 → 54/60 规范化 → C1 重分段 → **C10 质量审计与标签（q 向量）** → C7 课程采样 → Arrow 缓存；兼容辅助语料与增广出口（C9）；所有样本带 `prov`（repo/版本/清洗动作）。
- **步骤**：沿用上轮 ①–⑤；增补：⑥ ABot-M0 清单自动审计；⑦ 2026-10-14 diff 与跨版本质量漂移检查；⑧ 质量标签回填与所有权重/过滤接口；⑨ 辅助语料语义距离过滤。
- **风险**：清洗误删、辅助语料语义漂移污染、存储/IO 成本。对策：L0 才硬删；质量标签化而非直接删；E12 多样性熵监控；配比消融。

### C3 · Backbone-first：开放 4B–14B VLA/WAM 基座 + 动作专家/LoRA【保留 · 增补质量 tag 与意图条件输入】

- **动机**：Top8 全为预训练基座；169h vs 2,500h/37,000h 预训练差距决定微调路线；UnifoLM-WLA-1.0-Base（6B、~2,500h、64 任务、Apache-2.0、原生 G1 Dex1 54/60、单卡 24GB 冻结 VLM 训动作专家）；生态 MolmoAct2 / WALL-OSS-0.5(4B) / Spirit-v1.5(5B) / DM0(~2B)。
- **差异**：基座 bake-off（E3）+ 冻结 VLM/动作专家/LoRA 三档 + 双空间联合训练（C8①）+ **质量条件化 tag（C10）** + **意图状态 $m_t$ 条件化（C11）** + 课程采样调度（C7）。
- **步骤**：① UnifoLM-WLA-1.0-Base 32 任务 smoke test；② 并行 bake-off；③ 三档训练制式对比；④ 接入统一 chunk 接口与 C1/C4/C5/C10/C11 条件输入。
- **风险**：显存/延迟、过拟合/遗忘、许可；条件输入过拟合到质量/意图标签。对策：LoRA 优先、分层留出、标签 dropout、多候选小规模先筛。

### C4 · OS 感知的推理编排与 chunk 调度【保留 · 增补意图迟滞与冲突抑制】

- **动机**：N 端口并发隔离；§6 延迟波动；avgDur 44s；IntentVLA 证明逐 chunk 重采样意图会导致 inter-chunk conflict；C1 事件触发截断若每次都重猜意图会震荡。
- **差异**：权重共享 + per-port 会话/KV/状态隔离 + CPU rubric/GPU 动作专家异构 + **事件触发 chunk 截断** + **意图迟滞：事件需通过 $P(e|m_t,o_t)$ 门控才切换子目标，否则保持 $m_t$** + C8 塑形内联 + p50/p95/p99 与动作直方图监控 + 预热/降级。
- **步骤**：① 运行时与事件总线；② 截断与意图迟滞状态机；③ 并发压测 E5；④ 延迟监控；⑤ 与 C11 联调。
- **风险**：意图迟滞阻碍真实恢复（事件正确但被压住）、并发显存抖动、截断频繁。对策：迟滞阈值自适应、VLM 复核通道、事件合并、置信度阈值、E13 震荡/恢复双指标。

### C5 · UniBot-OS：注册表 + 适配层 + N 端口运行时【保留 · 增补质量/意图事件通道】

- **动机**：资产/协议多处，schema 错配静默失败；`obs_delta_indices` 免费给历史（C11 直接用）；`image_resize` 省带宽；相机键名映射待验证。
- **差异**：四层 OS（注册表/数据动作适配/推理运行时/回放判分）；**新增 quality/intent 事件总线**（C1/C10/C11 共用）；ROS 2/CycloneDDS 可选内部总线。
- **步骤**：① MVP-0 注册表+54/60 适配+N 端口+本地回放；② 相机键映射与量纲校验（含 ee xyz+rpy vs WLA 旋转 6D 转换）；③ 事件总线与指标面板；④ 官方模板回归；⑤ 打包。
- **风险**：过度工程；先零依赖跑通，事件总线保持轻量。

### C6 · Rubric-grounded 计分诚实与分层评测【保留 · 增补质量/意图分层报告】

- **动机**：found34 启发式 100/100 误报前车之鉴；经验难度盯防表（高方差 vs 卡壳）已建；本轮新增质量/意图干预假设需可检验指标。
- **步骤**：① score_step 判分与证据格式；② 正/负样本校准；③ 与官方结果对齐（有槽位时）；④ CI 全量回放 + 分层报告：**难度 × 泛化场景 × 干预类别 × 质量分层（q 分位）× 意图歧义度**；⑤ 报告变换：数据量-性能曲线、多样性熵、chunk 冲突率。
- **风险**：只看总均值掩盖组间反转；对策：预注册分层对比与显著性门槛，不达显著不转正。

### C7 · UniCurriculum：三轴课程【保留 · 增补质量置信度权重】

- **动机**：官方难度脱钩 → 经验难度；辅助语料现成；扰动反向课程；质量低的样本不应与干净样本等权。
- **差异**：三轴 sampler（辅助语料 ρ:0.3→0、经验难度温度退火、扰动幅度 0→ε_max）+ **样本权重乘 $w_i(q_i)$ 或按质量 tag 分层**；不是分阶段重训。
- **步骤**：① CurriculumSampler（含质量权重）；② 均匀 vs 三轴 vs 三轴+质量 2×2 消融（E9）；③ 显著为正才转正；④ stuck 类重采样与过拟合监控。
- **风险**：质量权重与课程权重叠加放大标签噪声、课程负迁移；对策：质量 tag dropout、门控回退均匀、分层评测（E9/E12）。

### C8 · Actuation-Shaping：执行塑形层【保留 · 接入质量门控】

- **动机**：§6 动作统计；榜首 c=1.313 失败偏早；卡壳类集中接触装配；found34 根因在动作-执行交界；最小急动度原语。
- **差异**：① 提交级 joint/ee bake-off（共享 trunk 双头互监督，E10）；② min-jerk 重定时 + jerk 惩罚 + 异常清洗（提交 $\hat a$）；③ 夹爪接触签名模块；④ pivot 工作域扩展；**新增⑤：塑形损失与训练样本按 $q^{util}$ 加权，长期零进度 chunk 不进入动作回归**。
- **可行性**：高；塑形与空间 bake-off 为低成本工程+消融。
- **步骤**：① shaper + 离线回放三指标；② λ 扫描；③ E10 双空间；④ pivot 通道挖掘；⑤ 质量加权动作损失。
- **风险**：过度平滑损伤快速动作（T24 传送带/时间敏感）；ee 接触期漂移；低质量样本过滤减少接触多样性。对策：分相位自适应 λ；接触相位默认 joint；保留稀有高对齐样本。

### C9 · Terrain-Robust：桌面对抗适应栈【保留 · 与 C11 明确正交】

- **动机**：五类泛化场景；RMA 谱系（2107.04034→2312.04670→2610.14833）；接口免费历史；2610.14833 双臂拾放证据与长时程边界。
- **差异**：① RMA 式 $z_t=h(\text{proprio}_{t-H:t},o_t)$ 条件化（动力学/抓持恢复，非全程）；② 视觉地形增广（背景/光照/干扰物）；③ 人为干扰恢复协议（事件触发）；④ 特权蒸馏观察级（视 E11 升降级）。**新增边界**：$z_t$ 只回答"世界/接触怎么变"，不承担子目标语义（交给 C11 的 $m_t$）。
- **步骤**：① 增广管线；② 适应模块与消融；③ 五场景代理套件；④ 干扰恢复端到端；⑤ 与 C11 正交性消融（E13）。
- **风险**：代理分布与官方场景差异（假安全）；$z_t$ 学到任务相位而非动力学；对策：多强度增广、增广外样本验证、与 $m_t$ 互信息监控。

### C10 · QualityGate：数据质量分层审计与条件化【新 · 数据质量】

- **动机**：ABot-M0 约 16% 异源数据需清洗；found34 暴露相位/夹爪标注系统性错位；Scizor 的 transition 级进度/去重 +15.4%；ATHENA 证明迭代质量策展可省 33–50% 数据但**朴素过滤有 10+ 点反例风险**；AXIS-Bench 显示质量条件化/过滤的粒度与模型强相关；2026-10-14 批量更新后必须复核质量。
- **与现有方案差异**：C2 只规范化格式；C10 把质量做成**带置信度的向量信号**并决定「修 / 加权 / 条件化 / 过滤」：L0 完整性（ABot-M0 清单：空/乱码/混语指令、帧-指令错位、缺失 subtask、黑帧/模糊/遮挡、腕部无效视角、异常动作/抖动、帧率错配、动作维度缺失）；L1 对齐度（C1 相位 × 接触签名 × score_steps 核验）；L2 效用与冗余（进度预测 + state-action 去重 + 轻量影响函数代理）；L3 决策（episode 条件化 tag 优先、chunk 级过滤其次、硬删仅限 L0 与长期零进度）。
- **形式化**：$q_i=(q^{int},q^{align},q^{util},q^{red})$；$w_i=\exp(-\lambda_q(1-q_i))$；tag $c_i=\text{bucket}(q_i)$ 拼入 prompt/embedding；chunk 过滤 $f_{ij}=\mathbb{1}[q^{util}_{ij}>\theta_u\vee\text{rare}_{ij}]$；离线验证用影响函数代理 $I_i\approx g_i^\top H^{-1}g_{val}$（不对全量在线算）。
- **可行性**：L0/L1 规则+接触+score_steps 即可上线，成本 CPU 常驻；L2 轻量进度头 <1M 参数；全量影响函数仅离线小规模核验。
- **资源**：现有数据 + CPU/轻 GPU；无需新数据。
- **步骤**：① ABot-M0 清单自动化 + 32 数据集 2026-10-14 diff 报告；② C1 相位对齐核验与 found34 负样本回归；③ 进度预测器与联合 state-action 去重（Scizor 式）；④ 条件化 tag vs chunk 过滤 vs 加权三选一消融（E12）；⑤ 轻量影响函数离线对照（ATHENA 反例为负对照）；⑥ 质量分层指标接入 C6/C7/C8。
- **风险**：**误杀有效但少见的策略导致多样性坍缩/多任务知识流失**（ATHENA 反例）；质量标签继承 rubric 误差；条件化 tag 在训练/推理不一致时掉点（AXIS-Bench 显示需常数 tag 微调）。对策：默认条件化而非删除；保留 rare 正例；tag dropout；E12 以多样性熵、高方差组 SR、OOD 组为硬门槛；标签置信度<阈值不参与监督。
- **验证**：E12。

### C11 · IntentState：历史条件意图状态与一致性门控【新 · 意图理解】

- **动机**：IntentVLA 指出同观测+同语言可对应不同动作 chunk（相位/近期上下文 aliasing），逐 chunk 重采样导致 inter-chunk conflict；DIAL 证明可微分潜在意图 + 未来视觉 foresight 解耦高层意图与低层动作，RoboCasa 70.2% 且 1/10 演示；IntentionVLA 证明压缩意图推理在 OOD 意图上 >2×；ABot-M0 证明指令-动作错位会退化为 VA；found34 的 9 任务相位错分是直接教训。
- **与现有方案差异**：C1 输出离散事件、C9 的 $z_t$ 管动力学，均无持续语义意图状态。C11 三件：① **意图归一化**：32 任务指令 + 76 score_steps 编译成规范子目标图（目标物体/约束/顺序/可接受多策略），对训练语料做指令-动作-相位对齐审计；② **历史条件意图头** $m_t=E_\phi(l,o_{t-H:t},r_t)$（$d_m\approx16$–$64$，$H\approx15$–$30$ 帧来自 `obs_delta_indices`），子目标头 $p_\phi(s_t|m_t)$ 用 C1 的 $r_t$/score_step 监督，一致性正则 $\mathrm{KL}(p_\phi(s_t|m_t)\|p_\phi(s_{t-1}|m_{t-1}))$；可选 DIAL 式 foresight $\|g_\psi(m_t)-\mathrm{ViT}(o_{t+\Delta})\|_2^2$；③ **意图门控与重规划迟滞**：C1 事件需满足 $P(e|m_t,o_t)>\eta$ 才切换子目标，否则保持 $m_t$ 并让 VLM 复核；重规划时保留 $m_t$（除非证据强）。
- **与 C9 正交**：$a_t=\hat\pi_\theta(o_t,z_t,m_t)$；$z_t$=世界/接触动力学适应，$m_t$=当前子目标语义；E13 做互换/置零消融验证不冗余。
- **可行性**：意图头小、冻结 VLM 后加 LoRA/MLP 即可；历史帧接口免费；两阶段训练（先意图头 warmup 后联合，DIAL 经验降低不稳定）。
- **资源**：意图头 ~1–5M 参数；无需新数据（C1 标签 + 指令）。
- **步骤**：① 规范子目标图与指令对齐审计；② 本地 AliasBench 式歧义集构建（相同指令+相似观测→不同下一子目标）；③ 意图头 + 一致性正则 + 迟滞门控（E13 消融）；④ 与 C4 截断/C1 事件联调；⑤ 可选 foresight 监督小规模验证；⑥ 未见物体/人为干扰场景检查 OOD 意图。
- **风险**：意图头过拟合到单任务相位或与 $z_t$ 混叠；意图迟滞压住真实恢复；AliasBench 本地代理不等于官方五场景；标签噪声（C1 错分）被学成意图。对策：低置信标签屏蔽；一致性正则只在相邻同任务 chunk 生效；迟滞带超时/VLM 逃逸阀；E13 分组报告早期相位成功率与震荡率；先小规模消融再上线。
- **验证**：E13。

## 0.4 修剪与观察清单（本轮更新）

| 项 | 上轮处置 | 本轮处置 | 理由 |
|---|---|---|---|
| 全量 influence 函数在线数据策展 | — | **降级为离线验证工具**（C10 L2 代理） | ATHENA 有效但计算高，且随机/Oracle 过滤反例掉 10+ 点；50 任务联合训练风险大 |
| 质量分数直接删 50% 数据 | — | **修剪（反例证伪）** | ATHENA random/oracle 66.7% → 50.0/47.3 vs 全量 60.0；只允 L0 硬删 + chunk 级过滤 |
| 用 VLM 每帧生成长意图推理链 | — | **降级为短意图/子目标标签** | IntentionVLA 证明压缩推理实时；长链成本高且易累积幻觉 |
| 照搬 DIAL 全程潜在世界模型 | — | **观察**（C11 可选 foresight 项） | 与 C9 适应模块可能重叠；先小意图头 + 消融 |
| C1 事件直接切换子目标 | 隐含 | **修剪（改为门控+迟滞）** | IntentVLA inter-chunk conflict；需 $P(e|m_t,o_t)$ 门控与超时逃逸 |
| 课程分阶段大训练 | 降级为采样调度 | 维持 | 课程×VLA 直接文献仍缺；E9 gate |
| P2 世界模型 rollout | 观察 | 维持观察 | DreamZero #3 佐证；与榜首差 1.8pt 在噪声边缘 |
| P6 全任务手工 HSV 伺服 | 轻量辅助 | 维持 | 规则保底 + 置信度门控 |
| P7 直接复用 UnifoLM server | 不采纳 | 维持 | 协议/端口/动作空间不匹配 |
| 特权蒸馏全量版 | 观察 | 维持观察 | 依赖 rubric 标签质量；E11 后升降级 |
| 2610.14833 腕部深度设定 | 观察 | 维持观察 | 接口无深度；wrist RGB 替代待 E11 |

## 0.5 集成架构与伪代码

```
        官方评测器 ×N robots（websocket+msgpack, ports 8765..）
                          │
                          ▼
 ┌─────────────────── UniBot-OS (C5) ────────────────────────┐
 │ ws-adapter: token双检 / reset / per-port 会话隔离           │
 │ obs_delta_indices 声明（历史帧栈→C11 m_t / C9 z_t）         │
 │ latency tap + action histogram + quality/intent 事件总线     │
 │ ┌────────────┐  ┌──────────────────────────────┐            │
 │ │ TaskRegistry│  │ 54/60 Adapter (C2) + Quality │            │
 │ │ T01–T32     │◄─┤ Gate (C10): L0/L1/L2 审计     │            │
 │ │ 76 steps    │  │ ↔ 官方 joint/ee + 相机映射    │            │
 │ │ 子目标图     │  └──────────────────────────────┘            │
 │ └─────┬──────┘                                               │
 │       ▼                                                      │
 │ ┌──────────────────────────────────────────┐                 │
 │ │ C3 Backbone：4B–14B 预训练基座 + LoRA      │                 │
 │ │ 冻结VLM + DiT action expert               │                 │
 │ │ 输入: o_t, z_t(C9), m_t(C11), c_i(C10)    │                 │
 │ │ 双空间联合头(C8①)                          │                 │
 │ └───────┬──────────────────────────────────┘                 │
 │         │ raw chunk                                          │
 │   ┌─────▼────────────┐   ┌───────────────────────┐           │
 │   │ C8 Shaper minjerk│──►│ C4 截断 + 意图迟滞      │           │
 │   │ 限幅/清洗/质量加权 │   │ stall/regress→gate    │           │
 │   └─────┬────────────┘   └───────┬───────────────┘           │
 │         │                        │                           │
 │   ┌─────▼──────────┐   ┌─────────▼──────────┐                │
 │   │ C1 Rubric-32   │   │ C11 IntentState     │                │
 │   │ 接触+视觉+相位  │──►│ m_t=E(l,o_hist,r_t) │                │
 │   │ 输出 r_t/对齐证据│   │ 事件门控+迟滞        │                │
 │   └─────┬──────────┘   └─────────┬──────────┘                │
 │         ▼                        ▼                           │
 │   ┌───────────────────────────────────────────┐              │
 │   │ C6 分层回放判分：难度×场景×质量×意图歧义    │              │
 │   └───────────────────────────────────────────┘              │
 └──────────────────────────────────────────────────────────────┘
        │ 可选内部总线 ROS 2 / CycloneDDS
        ▼
 32×赛事集 + 辅助语料 → C2 规范 + C10 质量审计/tag
   → C7 经验难度课程采样 → 训练（L_BC + C8 塑形 + C11 意图一致性）
```

```python
class UQIPolicy:  # C5 接口零改动: metadata / get_action / reset
    def __init__(self, registry, backbone, rubric, shaper, adapter, quality, intent, port):
        self.task = registry.by_instruction()             # T01–T32 + 子目标图
        self.quality = QualityScorer(quality_rules)        # C10: q_int/q_align/q_util/q_red
        self.intent = IntentHead(lang_dim, d_m=32, H=30)   # C11: m_t
        self.adapt  = AdaptationModule(dim=32, H=30)       # C9: z_t（动力学）
        self.shaper = ActuationShaper(k=5)                 # C8: min-jerk+限幅+清洗
        self.space = "joint"                               # C8①: 提交级固定(E10 定夺)
        self.m_t = None                                    # C11: 意图迟滞状态
        self.rubric = rubric

    @property
    def metadata(self):
        return {
          "control_space": self.space,
          "obs_delta_indices": {
            "observation.language": [0],
            "observation.images.cam_left_high":  [0],
            "observation.images.cam_right_high": [0],
            "observation.images.cam_left_wrist": [0],
            "observation.images.cam_right_wrist":[0],
            "observation.state.left_arm":  [-29, -19, -9, 0],   # 1s 历史 → m_t/z_t
            "observation.state.right_arm": [-29, -19, -9, 0],
            "observation.state.left_gripper":  list(range(-9, 1)),  # 0.3s 接触
            "observation.state.right_gripper": list(range(-9, 1)),
            "observation.state.lower_body": [-19, -9, 0],         # pivot 监督
          },
          "image_resize": {k: [240, 320] for k in IMAGES},
          "action_chunk_size": 30,
          "token": TOKEN,
        }

    def get_action(self, obs):
        obs_u = self.adapter.to_unified(obs, self.task)
        z = self.adapt(obs_u.proprio_hist, obs_u.img_feat)     # C9：世界怎么动
        r = self.rubric.candidate_subgoal(obs_u, self.task)    # C1：候选子目标/概率
        m = self.intent(obs_u.lang, obs_u.obs_hist, r)         # C11：我想干什么
        if self.m_t is None:
            self.m_t = m
        else:
            m = self.intent.hysteresis(self.m_t, m, r)         # C11：意图迟滞
            self.m_t = m
        raw = self.backbone.predict(obs_u, z, m,              # C3
                                    quality_tag=self.quality.tag(obs_u.episode_meta))
        a = self.quality.weighted_shaper(self.shaper, raw)     # C8：质量加权塑形
        k = self.rubric.admit(a, obs_u, self.task, m)          # C1+C11 置信度截断
        return self.adapter.to_official(a[:k])                 # +pivot 工作域扩展

    def on_rubric_event(self, ev):
        if self.m_t is not None and self.intent.event_gate(ev, self.m_t) < ETA:
            return                                             # C11：意图不一致→保持+VLM复核
        if ev.type in ("step_stalled", "step_regressed", "contact_lost"):
            self.backbone.interrupt()
            self.backbone.replan(ev.snapshot, z=self.adapt.now(), m=self.m_t)
        elif ev.type == "unrecoverable":
            self.brain.wake(ev.snapshot, self.task, m=self.m_t)


def quality_gate(sample):
    # C10：L0 硬完整性（ABot-M0 清单），不达标才修/删
    if not schema_ok(sample) or language_garbled(sample) or bad_frames(sample):
        return DROP
    q_int   = integrity_score(sample)
    q_align = rubric_alignment(sample, C1_events)     # 指令-相位-接触一致度
    q_util  = progress_predictor(sample)              # Scizor 式自监督
    q_red   = dedup_score(sample, state_action_bank)
    q = combine(q_int, q_align, q_util, q_red)
    keep = (q_util_chunk > THETA_U) or is_rare(sample, diversity_bank)
    return {"q": q, "weight": exp(-LAMBDA_Q * (1 - q)),
            "tag": bucket(q), "chunk_keep": keep, "prov": provenance(sample)}
```

## 0.6 实验设计（E1–E13；本轮新增 E12/E13）

| 实验 | 说明 | 指标 | 验证对象 |
|---|---|---|---|
| E1 | 注册表解析 + 接触事件重分段对齐 76 score_steps + 输出 r_t/对齐证据 | 映射正确率、标签抽检、found34 错分复现 | C1/C2/C10/C11 |
| E2 | 54/60 引擎一致性 + **ABot-M0 质量清单自动审计** + 相机键映射 + 2026-10-14 diff | 逐维重建误差、L0 缺陷率、版本漂移 | C2/C5/C10 |
| E3 | 基座 bake-off：UnifoLM-WLA-1.0-Base vs MolmoAct2 vs WALL-OSS-0.5 vs Spirit-v1.5（+DM0） | 离线动作误差/SR、显存、p95 延迟 | C3 |
| E4 | Rubric 截断回放：有/无 C1、阈值扫描（含意图门控前后） | FP/FNR、步骤分代理、额外步数 | C1/C4 |
| E5 | N 端口并发隔离压测 | p50/p95/p99、状态污染检测 | C4/C5 |
| E6 | 五类泛化代理评测（notes 驱动）× 难度分层 + OOD 意图子集 | 分场景 SR/步骤分 | C6/C3/C11 |
| E7 | 本地判分 vs 官方实机对齐（有槽位时） | 分步一致率、假阳性率 | C6 |
| E8 | 端到端消融：backbone / +C1 / +C1+C9 / +C4+C5 / +C10+C11 | SR×步骤分×延迟×并发 | 全部 |
| E9 | 课程消融：均匀 vs 三轴 vs 三轴+质量权重 | 总 SR、分层 SR、负迁移检测 | C7/C10 |
| E10 | 空间+塑形：joint vs ee；shaper 开/关 × λ 扫描 × 质量加权 | 两空间 SR、jerk 统计、延迟 | C8/C10 |
| E11 | 地形套件+适应模块：增广阶梯 × z 模块开关（维数/H 扫描） | 增广外 SR、泛化差、恢复率 | C9/C6 |
| **E12** | **质量分层消融（新）**：L0 only / +L1 对齐 / +L2 效用+去重 / +条件化 tag vs chunk 过滤 vs 加权 / 轻量 influence 离线对照；**负对照=随机删 33%/66%**（ATHENA 式反例） | 总 SR、高方差组/卡壳组 SR、数据量-性能曲线、多样性熵、OOD SR、标签噪声敏感度 | C10/C2/C7/C8 |
| **E13** | **意图消融（新）**：本地 AliasBench 式歧义集（同指令+相似观测→不同子目标）；无 m_t / m_t 无一致性正则 / m_t+门控迟滞 / +foresight；$z_t$↔$m_t$ 互换与置零 | 意图分类准确率、chunk 边界冲突率、重规划震荡率、早期相位 SR、总 SR/步骤分、OOD 意图/人为干扰恢复率 | C11/C1/C4/C9 |

## 0.7 下轮迭代指引

- **深化**：C10 L0/L1（最确定、CPU 可跑）；C1 相位标签与对齐证据闭环；C11 意图头 + 歧义集；C8/E10 保持第一优先低成本项。
- **待核实**：飞书评分公式与 N/评测次数；`runs_data.json`；2026-10-14 更新 diff；辅助数据集许可；相机键名映射；`c_m` 官方口径；IntentVLA/DIAL 在 G1 真机上的直接证据。
- **跟踪**：榜单渲染页/`runs.html` 更新；UnifoLM-WLA 训练脚本；第二家公开全流程选手；质量感知 VLA 新文献。

## 0.8 本轮最大风险

**数据质量门控误杀有效但少见的姿态/策略（或质量标签继承 rubric 相位误差），在多任务联合微调下造成多样性坍缩与欠拟合——ATHENA 的 random/oracle 66.7% 过滤掉 10+ 点已给出反例，AXIS-Bench 也表明过滤/条件化效果依赖粒度与模型。** 对策：默认 episode 条件化而非删除、仅 L0 硬删与 chunk 级长期零进度过滤、保留 rare 正例与高方差组策略、E12 以分层 SR + 多样性熵 + OOD 为硬门槛、质量 tag dropout 并在训练/推理采用一致常数 tag。

---

**当前最值得押注（一句话）**：仍押 **C1**——把官方 76 个 score_steps 编译成可验证相位/子目标层；本轮「数据质量」「意图理解」两条证据链（ABot-M0/found34 的指令-动作-相位错位、IntentVLA 的相位歧义与 chunk 冲突）都要求同一份可核验相位真值，C1 一处产出同时充当 C10 对齐判据、C11 意图监督、C7 课程门控、C8 接触标签与 C6 计分证据，复用率仍是全局最高。
<!-- ARTIFACT:END -->
