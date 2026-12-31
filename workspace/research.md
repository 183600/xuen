# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
# 产物 · UniBot 世界挑战赛 · 第 2 轮（最优控制 / 运动学 / 多语言支持）

> 检索日期：2026-12-31。本产物在上一轮 PACE-32 基础上增量更新：新增 U7 KOPT，新增并折叠 U8 LINGO，修订 U1/U2，折叠 U3/U6，保留 U4 为条件性条目。所有外部事实附来源与置信度；无法读取的官方规则正文（Feishu 动态文档）已明确标注。

## 0. 本轮产物概览

本轮输出五类产物：

1. **证据台账增量**：官方提交接口精确字段、G1 运动学与动作空间、数据/语言、评分/榜单/社区审计、§6 可信度约束；
2. **问题形式化**：带可信度约束的 32 任务目标；KOPT 的候选重排/有界投影/时限最优变速；LINGO 的指令规范化；
3. **旗舰架构 PACE-32 + KOPT**：U5 LEDT（先做）→ U1 D-SKILL + LINGO（语言/子任务/进度）→ 基座策略 → U7 KOPT（动作层）→ U2 ENDURE（运行时/端口/时限）；
4. **接口契约与本地门禁**：LEDT 的精确键名、坐标标定、pivot/夹爪/相机映射、8 路并发与 §6 审计清单；
5. **验证与路线图**：离线/回放/单任务真机/全量评测门禁、消融矩阵、分阶段计划、风险登记与下轮问题。

关键修订之一：上一轮把 TabTabTab 的「对外报 16 步、内部复用 32 步」当作可复制工程技巧；读完官方 §6 后改为**明确声明 `action_chunk_size=T_a`，内部允许更长视界规划/缓存但只返回声明的前 `T_a` 步，不能伪报长度、制造延迟波动或异常动作**。

---

## 1. 证据台账

### 1.1 官方提交接口（精确契约）

| 项目 | 事实 | 来源（检索 2026-12-31） | 置信度 |
|---|---|---|---|
| 策略接口 | `metadata`（属性→dict）、`get_action(obs)`、`reset()`；`reset()` 每回合开始调用一次 | https://github.com/unitreerobotics/unibot_submission | 高 |
| metadata 字段 | `control_space`（`joint`/`ee`，互斥）、`obs_delta_indices`（键决定发送哪些观测，值声明时间堆叠偏移）、`image_resize`（`[height,width]`）、`action_chunk_size`（`int ≥1`）、`token` | 同上 | 高 |
| 观测目录 | 4 路图像 `observation.images.cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`，形状 `[480,640,3]`、`uint8`、HWC、RGB；`observation.state.left_arm`/`right_arm` `[7]`；`left_ee_pose_gripper_base`/`right_ee_pose_gripper_base` `[6]`（base 系 `xyz+rpy`）；`left_gripper`/`right_gripper` `[1]`；`lower_body` `[15]`；`observation.language` 单条 `str` | 同上 | 高 |
| 观测发送规则 | 只发送 `obs_delta_indices` 中声明的键；`observation.language` 不参与时间堆叠；未声明/单帧处理按 README 约定 | 同上 | 高 |
| 动作目录 | `meta.token`（scalar `str`，每次返回必填）；`action.left_gripper`/`right_gripper` `[1]` 共享；`action.pivot` `[7]` 共享，描述为 Lower-body / pivot target；joint 模式：`action.left_arm`/`action.right_arm` `[7]`；ee 模式：`action.left_ee_pose_gripper_base`/`action.right_ee_pose_gripper_base` `[6]` | 同上 | 高 |
| 动作数组形状 | 每个动作数组形状 `(T_a, …per-frame shape…)`；`action_chunk_size=T_a`；index 0 先执行，之后的依次执行，直到评测器再次调用 `get_action`；即使返回 1 步也保留长度 1 的时间轴 | 同上 | 高 |
| token 校验 | token 同时放在 `metadata["token"]` 与每次 `get_action` 返回的 `meta.token`；缺失或不匹配直接拒绝 | 同上 | 高 |
| 端口与并发 | 提交必须暴露从 8765 开始的 N 个连续端口 `8765…8765+N-1`，数量必须与评测机器人数 N 完全一致；共享后端时不同端口可同时调用，后端必须并发安全；每个端口对应独立回合/机器人，`reset()` 与历史状态必须隔离 | 同上 | 高 |
| §6 可信度 | 评测记录每步响应延迟及其波动、返回动作的统计规律性；这些指标可能随成绩一起展示；建议保持延迟稳定、动作良构且无异常离群、避免不规则交互 | 同上（§6） | 高 |

### 1.2 G1 运动学与动作语义

| 事实 | 数值/细节 | 来源 | 置信度 |
|---|---|---|---|
| 机器人构型 | G1 29 DOF；双臂各 7 旋转关节（肩×3、肘、腕×3）；`lower_body` 15 维=双腿（髋×3、膝、踝×2）+腰（yaw/roll/pitch）；G1 29dof 与 G1-D 手臂相同 | 数据卡 + 官方 `arm_ik.py` | 高 |
| 官方 IK | `arm_ik.py` 从 URDF `g1_d_with_dex1_1.urdf` 读取 `torso_link → <side>_wrist_yaw_link` 链；FK/Jacobian/阻尼最小二乘 IK；`iters=15`、`rot_weight=0.5`、`damping=0.03`；零空间回拉 `q_rest`、`rest_gain=0.1`；姿态在 torso 系（x 前 y 左 z 上） | https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/tools/arm_ik.py | 高 |
| TCP 与限位 | TCP 偏移 `(0.15, 0.0, 0.0)` m，位于腕部前方、夹爪两指之间；关节限位来自 URDF；`CartesianArms` 位置速率上限 `0.15 m/s` | 同上 | 高 |
| 动作空间细节 | 数据卡：`waist_state_joint`/`waist_action_joint` 3 维存在；`base_command` 4 维=`vx,vy,angle_z,height`；`pivot` 7 维=`vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height`；`gripper_controls` 4 维=`left_trigger,left_squeeze,right_trigger,right_squeeze`；左右末端位姿有 base 系与 torso 系两套 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 高（数据卡）；提交接口只暴露`action.pivot`，不暴露`waist_action_joint`/`base_command`/`gripper_controls` |
| 夹爪 | Dex1 范围 5.5（张开）–0.0（闭合）；提交动作是目标夹爪命令；社区审计发现多个任务持有宽度与实测宽度尺度不匹配 | 数据卡 + 官方 README + palontologist `supervisor-audit-20261222.md` | 高（范围）；单位/标定需 LEDT 复核 |
| 坐标系疑点 | 官方 `arm_ik`/URDF 用 torso 系；提交观测/动作的末端位姿是 base 系；pivot 各维到腰/腿/高度的准确映射未在提交文档中说明；公开提交代码把 pivot 当“neutral waist target”并保持数据集均值（dim 4/6 约 0.15/0.74） | 官方 README + `arm_ik.py` + palontologist `submission_policy.py`/`challenge_data.py` | 中高；必须用公开数据配对字段 + LEDT 标定 |

### 1.3 数据、任务与语言

| 事实 | 数值/细节 | 来源 | 置信度 |
|---|---|---|---|
| 数据规模 | 官方口径 32,000 episodes、169 小时；HF 集合汇总 33,276 episodes；单任务卡如 HangCup 为 1,043 episodes / 194,564 frames；单任务帧数在不同来源有口径差异，使用前以 HF 数据卡为准 | https://unibot.unitree.com/challenges.html ；HF 集合与数据卡 | 中高 |
| 数据格式 | LeRobot v3.0；4 路 AV1 编码 480×640×3、30 fps；Apache-2.0；数据卡相机键为 `head_stereo_left/right`、`wrist_left/right`，与提交接口相机键不同名 | HF 数据卡 | 高 |
| 任务清单 | 32 任务：12 Easy / 12 Medium / 8 Hard（下表按 T01–T32 列出；来自公开 `router_index.json`） | https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/router_index.json | 中高；任务名/难度与赛事页一致 |
| 语言条件 | `meta/tasks.parquet` 每条任务含 5 条英文同义改写（用 `@` 连接）；训练每个 epoch 随机抽样一条；评测器下发自己的句子；`router_index.json` 的 `phrases` 每任务 7–14 条（含别名与步骤名） | palontologist `python/unibot/challenge_data.py` 注释 + `router_index.json` | 中高；5 条改写来自公开代码注释，未逐任务复核全部 32 包 |
| 多语言 | 公开数据与已读接口中未发现中文/多语言评测证据；规则手册 Feishu 动态页当前无法抓取正文 | 官方 README + 抓取限制 | 高（未发现，不等于不存在）；需下轮确认 |

**32 任务表（T01–T32，来自公开 router_index.json）**

| ID | 任务 | 难度 | ID | 任务 | 难度 |
|---|---|---|---|---|---|
| T01 | HangCup | Easy | T17 | OrganizeStationery | Easy |
| T02 | FruitCollection | Easy | T18 | PackBag | Medium |
| T03 | PackDoll | Easy | T19 | ZipUp | Medium |
| T04 | FruitSorting | Easy | T20 | PaperCupStacking | Easy |
| T05 | DisconnectEthernet | Hard | T21 | ArrangePlates | Easy |
| T06 | ColorArrangement | Easy | T22 | SpellRobot | Medium |
| T07 | PlacePhotoFrame | Medium | T23 | StorePaddle | Medium |
| T08 | OrganizeBookshelf | Easy | T24 | ConveyorSorting | Medium |
| T09 | ToolboxStorage | Hard | T25 | StoreCups | Easy |
| T10 | PlugCharger | Hard | T26 | PlugInEthernet | Medium |
| T11 | PickOutBatteries | Medium | T27 | StackBowls | Easy |
| T12 | Unlock | Hard | T28 | StoreEarphones | Hard |
| T13 | ArrangeTestTubes | Easy | T29 | PackPhone | Hard |
| T14 | PourOutMedicine | Hard | T30 | RemovePinnedNote | Medium |
| T15 | OrganizeTools | Medium | T31 | OrganizePencilCase | Medium |
| T16 | FoldTowel | Hard | T32 | SyringeWaterTransfer | Medium |

### 1.4 评分、审计与公开实践

| 事实 | 数值/细节 | 来源 | 置信度 |
|---|---|---|---|
| 评分口径 | ColorArrangement 真机单任务 100 分=红右 30 / 绿中 30 / 黄左 40；PackPhone `scoring.json` 为“托盘入盒 30 / 手机放盘 30 / 合盒 40”；社区 32 个 `scoring.json` 中 22/32 多阶段（含推断），10 个单阶段；其余 30 个任务细则不能当官方口径 | palontologist `PROGRESS.md`、`docs/supervisor-audit-20261222.md`、`scoring.json` | 中高（ColorArrangement 有真机记录）；PackPhone 与其余需复核 |
| 社区审计 | 25/32 任务有飞行数据；10 个任务 supervisor 从未见 close；3 个任务见 close 但 0 次确认持有；6 个任务宽度尺度不匹配；10 个任务用轨迹分位数切阶段（ArrangeTestTubes 99.9%、PaperCupStacking 99.8%、PourOutMedicine 99.8%、SpellRobot 95.8%、ColorArrangement 95.2%、FruitSorting 94.4%、PlacePhotoFrame 94.1%、StoreEarphones 65.2%、ConveyorSorting 63.4%、PlugCharger 55.2%）；13 个任务后两阶段盲跑 | palontologist `docs/supervisor-audit-20261222.md`、`PROGRESS.md`（2026-12-22） | 中高；公开自报 |
| 单任务几何闭环 | ColorArrangement 真机单任务 7 次长跑：2×100/100、4×60/100、1×30/100；修复 supervisor 失效、无接地、接触检测、监控误报四个 bug | palontologist `PROGRESS.md` | 中；单任务、自报，不可当通才成绩 |
| 头部工程证据 | TabTabTab 自报 31.6% 成功率、52.1 步骤分；8 台 G1 并行约 4 小时；动作方向反转率 61–69% vs 人类 0.3–0.7%；四抽头平滑 (0.4,0.3,0.2,0.1)；仿真平滑后关节加速度 979–1582→310–489 deg/s²；同一 checkpoint 重复运行约 17% 场景翻转，冻结基准约需 100 episodes 才能分辨约 12pp 差异；agentic LLM 因思考时间过长被放弃 | https://tabtabtab.ai/blog/unibot-challenge （2026-12-18） | 中高；自报但细节具体 |
| 榜单快照 | 搜索索引摘录：#1 MolmoAct/DexHacker 29.7%（步骤分 39.0）、#2 WALLOSS/Generalist Robotics 28.5%（38.9）、#3 DreamZero/World Model Lab 27.9%、#4 Spirit-v1.5/VLAGO 25.9%；官方实时页当前显示 Coming Soon | https://unibot.unitree.com/leaderboard.html + 搜索索引 | 低–中；需实时复核 |
| 外部趋势/工具 | WAM vs VLA（arXiv:2612.41454）报告 WAM 在扰动下更稳；Ruckig 提供 jerk-limited 在线轨迹生成；pinocchio 可做刚体动力学/IK | https://arxiv.org/abs/2612.41454 ；https://github.com/pantor/ruckig ；https://github.com/stack-of-tasks/pinocchio | 中；背景/实现工具 |

### 1.5 §6 对方案的约束（解读）

- 评测记录的是**每步 `get_action` 的响应延迟及波动**，以及**返回动作的统计规律性**；这些指标可能公开显示。KOPT/ENDURE 不能以“假装短 chunk、内部复用旧计划”的方式制造不一致节奏；延迟/动作异常会带来可信度风险。
- 设计含义：
  1. KOPT 有界投影，首步与上一执行步连续，避免动作离群跳变；默认路径为安全限幅，重排/变速需门禁；
  2. 只返回声明 `action_chunk_size=T_a` 的前 `T_a` 步；长视界规划可以存在，但输出与声明一致；
  3. 推理服务保持并发下延迟稳定（缓存、预计算 URDF、固定线程/批处理上限、延迟监控）；
  4. 8 路端口各自独立 `reset()` 与历史状态，KOPT/ENDURE 的 warm-start 状态不得跨端口泄漏。

---

## 2. 问题形式化（本轮修订）

### 2.1 端到端目标

任务集合 $\mathcal{T}=\{1,\dots,32\}$，每任务 10 次评测（5 类泛化各 2 次）；单次预算 $T_{\max}=180$ s；单通才模型（禁止按任务混用模型）。令 $y_{\tau j}\in\{0,1\}$ 为成功，$r_{\tau j}\in[0,100]$ 为步骤分。排名先按平均成功率、再按平均步骤分，故优化目标可写为带字典序的代理：

$$
\max_{\pi,\;\text{KOPT},\;\text{runtime}}\;
\mathbb{E}\left[\frac{1}{320}\sum_{\tau=1}^{32}\sum_{j=1}^{10}\left(y_{\tau j}+\lambda\,r_{\tau j}\right)\right]
$$

约束：

$$
t_{\text{episode}}\le 180,\quad
\text{单一通才策略},\quad
\text{N 端口状态隔离},\quad
\text{延迟稳定},\quad
\text{动作良构/无异常离群}.
$$

其中 $\lambda$ 是小权重（步骤分作为次级指标），实际实验同时报告 SR 与步骤分，不用加权和掩盖排序规则。§6 的可信度约束作为硬性设计约束而非可交易项。

### 2.2 KOPT：动作块的运动学可行性与时限最优投影

**记号与映射。** 控制周期 $\Delta t$（数据为 30 fps，评测步长需在 LEDT 确认）。策略一次返回 chunks $U_t=\{u_{t+k}\}_{k=0}^{H-1}$，声明 $T_a\le H$，实际先返回前 $T_a$ 步。设测量关节状态 $q_t^{\text{meas}}$ 含左右臂 7 维（14 维）与 `lower_body` 15 维（其中腰部 3 维、双腿 12 维）；设标定后的映射为：

- joint 模式：$(q_k^{\text{arm}}, q_k^{\text{waist}}, p_k^{\text{pivot}})=\mathcal{M}_{\text{joint}}(u_k)$；
- ee 模式：$q_k^{\text{arm}}=\operatorname{IK}_{\text{official}}(p_k^{ee}, R_k^{ee}\mid q_{k-1}^{\text{arm}})$，以官方 `arm_ik.py` 的阻尼最小二乘 + 零空间回拉实现，残差超阈值则拒绝候选；
- base↔torso 变换 $T_{\text{base}\leftarrow\text{torso}}$、TCP 偏置 0.15 m、pivot 各维与夹爪单位均由 U5 LEDT 用公开数据配对字段与 URDF 标定后固定，不能在未标定时假设。

**候选集合。** 若基座策略随机（扩散/流/ensemble），采样 $M\in\{1,2,4\}$ 个候选 chunk；若确定性，则生成单候选 + 少量速度缩放/夹爪时序变体（如 $\alpha\in\{1.0,1.25,0.8\}$，但需满足约束且首步连续），避免因随机扰动造成 §6 异常。

**代价函数。** 对候选 $U$ 的映射轨迹 $Q=\{q_k\}_{k=1}^{H}$ 定义

$$
\begin{aligned}
J(U) = &\sum_{k=1}^{H}\Big[
\lambda_{\lim}\Phi_{\lim}(q_k)
+\lambda_{\text{coll}}\Phi_{\text{coll}}(q_k)
+\lambda_{\text{reach}}\Phi_{\text{reach}}(q_k)
+\lambda_{\text{ee}}\|\operatorname{FK}(q_k)-\hat p_k\|^2
\Big]\\
&+\sum_{k=1}^{H-1}\Big[
\lambda_v\|\Delta q_k\|^2
+\lambda_a\|\Delta^2 q_k\|^2
+\lambda_j\|\Delta^3 q_k\|^2
\Big]
+\lambda_{\text{bi}}\Phi_{\text{bi}}(Q)
+\lambda_{\text{con}}\Phi_{\text{con}}(U),
\end{aligned}
$$

各项目含义：

- $\Phi_{\lim}$：关节限位裕度 hinge 罚，$[\ell+\epsilon-q]_+^2+[q-(u-\epsilon)]_+^2$；
- $\Phi_{\text{coll}}$：简化碰撞/穿桌代理（臂杆胶囊体—躯干、左右臂胶囊体—胶囊体、桌面平面符号距离）；无深度/标定几何时只作软代价，不作硬投影；
- $\Phi_{\text{reach}}$：工作空间/可达性惩罚（超出标定桌面工作空间、TCP 低于桌面安全高度等）；
- $\|\operatorname{FK}(q_k)-\hat p_k\|^2$：与策略意图的偏差（joint 模式用策略预测/当前意图 TCP 轨迹；ee 模式以预测末端位姿为参考）；
- 速度/加速度/急动项：有限差分 $\Delta q_k$、$\Delta^2 q_k$、$\Delta^3 q_k$，直接压动作反转与高频抖动；
- $\Phi_{\text{bi}}$：双臂间距/同步代价（防双臂互撞，惩罚不合理的相对位姿突变）；
- $\Phi_{\text{con}}$：任务无关接触/夹爪门控代价（例如：夹爪闭合且宽度 stall 判为持物时降低允许加速度；释放/放置前限制垂直速度；闭合命令与高 TCP 速度同时出现时加罚）；
- 可选终端进度项：若 U1 critic 能对候选端点给出进度估计 $p_\phi(o,s,\hat q_H)$，则加 $-\lambda_{\text{prog}}p_\phi$；否则不加，避免伪进度。

**硬约束与有界投影。** 候选须满足：

$$
q_k\in[\ell+\epsilon,u-\epsilon],\quad
\|\dot q_k\|_\infty\le\bar v,\quad
\|\ddot q_k\|_\infty\le\bar a,\quad
\|\dddot q_k\|_\infty\le\bar j,
$$

并限制相对策略原动作的修正幅度 $\|q_k-q_k^{\pi}\|_\infty\le\delta_{\max}$ 与首步连续性 $\|q_0-q_{t-1}^{\text{exec}}\|_\infty\le\delta_0$。投影求解可用逐点约束 QP/迭代夹取或轨迹优化；若修正量超限或 IK 残差超阈值，则拒绝该候选；若所有候选失败，退回 KOPT-clip（仅做关节限位/速度/加速度夹取），不输出大幅突变。

**时限最优变速（deadline-aware scaling）。** 令 $B_t=180-t$ 为剩余时间，$\hat R_t$ 为 U1 依据当前子任务进度与历史阶段时长估计的剩余阶段时间，$T_{\text{safe}}$ 为安全收尾余量（如 5–10 s，需真机标定）。当 $\hat R_t>B_t-T_{\text{safe}}$ 时，选择速度缩放 $\alpha_t\ge\alpha_{\min}$：

$$
\alpha_t=\min\left(\alpha_{\max},\frac{\hat R_t}{B_t-T_{\text{safe}}}\right),
\quad \text{s.t. } \dot q/\alpha_t,\ \ddot q/\alpha_t^2,\ \dddot q/\alpha_t^3 \text{ 满足上界},
$$

对轨迹做时间重参数化/按动作步长重采样；若仍无法在剩余预算内完成，则交给 U2 决定：只完成当前可得分阶段并保守收尾，而不是盲跑导致超时。加速/减速需平滑过渡，避免 chunk 边界跳变。

**KOPT 在线伪代码。**

```python
def kopt_step(obs, policy, state):
    U = policy.propose(obs)                  # horizon H >= T_a, joint or ee
    cands = expand_candidates(U, state)      # M samples or speed/gripper variants
    best, best_cost = None, inf
    for u in cands:
        q = map_to_joints(u, state.q_prev, state.calib)
        if q is None:
            continue                         # IK residual too large
        q = bounded_project(q, state.q_prev, state.limits, state.delta_max)
        cost = trajectory_cost(q, u, obs, state)
        if cost < best_cost:
            best, best_cost = (q, u), cost
    if best is None or best_residual(best) > state.r_max:
        return safety_clip(U[:state.T_a]), {"fallback": "clip"}
    q, u = best
    alpha = choose_deadline_scale(q, state.remaining_time, state.stage_time_est)
    q_scaled = resample_speed(q, alpha)
    if not check_limits(q_scaled, state.limits):
        return safety_clip(U[:state.T_a]), {"fallback": "clip"}
    state.q_prev = q_scaled[state.T_a - 1]
    return pack_actions(q_scaled[:state.T_a], u, state.meta_token), {"alpha": alpha}
```

**延迟预算。** 预解析 URDF、缓存关节链；FK/Jacobian 解析计算；IK 暖启动、迭代次数受限；$M\le4$、$H\le32$；目标 P95 增量延迟 $\le 50$ ms，并记录每块内部耗时与回退率。延迟突然升高时自动退回 KOPT-clip。

### 2.3 LINGO：指令规范化与跨语言不变性（折叠进 U1）

设指令 $\ell$，编码器 $f_\phi(\ell)\to z\in\mathbb{R}^d$，任务/技能原型为 $\{e_\tau\}$、$\{e_s\}$（来自 U1 的共享技能词表）。训练数据仅用公开任务字符串（5 条英文改写 + 组织者描述/步骤名）以及规则允许的生成翻译（若生成数据被判定为外部数据则仅保留英文）：

$$
\mathcal{L}_{\text{LINGO}}=
-\log\frac{\exp(\operatorname{sim}(f_\phi(\ell),e_{\tau(\ell)})/\tau)}
{\sum_{\tau'}\exp(\operatorname{sim}(f_\phi(\ell),e_{\tau'})/\tau)}
+\beta\,\operatorname{sim}(f_\phi(\ell_{\text{en}}),f_\phi(\ell_{\text{zh}}))
+\gamma\,\mathcal{L}_{\text{skill}},
$$

其中 $\mathcal{L}_{\text{skill}}$ 对齐到 U1 子技能标签。推理时把任意指令映射为规范化的任务/子技能提示（优先英文规范提示，供基座策略与 U1 使用）；低置信时回退到原始指令，不强行翻译或分类。目标不是宣称评测支持中文，而是对评测器自己的措辞与外文/复述做鲁棒规范化；它仍服务于单一通才模型，不构成按任务专家模型。

### 2.4 U1/U2 与 KOPT 的耦合

- **U1 → KOPT**：U1 提供当前子任务 $s$、进度 $p_t$、剩余阶段时间估计 $\hat R_t$；KOPT 用阶段信息调整接触代价与速度缩放（接触/插入阶段更保守，搬运阶段可加速）。
- **U1 → U2**：进度/critic 触发子任务切换与“完成当前可得分阶段后收尾”。
- **KOPT → U2**：KOPT 返回可行性/修正幅度/回退标志/预计执行时间；U2 决定是否缓存、是否降低重规划频率、是否启用保守模式。
- **U2 → KOPT**：U2 把剩余预算和时限压力传给 KOPT；缓存内容必须是已计算且与声明 `T_a` 一致的动作，不能伪造新动作或制造不一致节奏。
- **U5 → 全部**：LEDT 负责标定、回放与契约测试；任何坐标/pivot/夹爪/相机映射未过门禁时，KOPT 只允许安全限幅模式，U1/U2 不启用依赖未标定量的策略。

---

## 3. 旗舰架构 PACE-32 + KOPT

### 3.1 组件与数据流

```
[评测器 obs]
    │
    ├─► U5 LEDT（离线标定/契约/回放；非在线）
    │      └─ 标定 base↔torso、TCP、pivot、夹爪单位、相机键
    │
    ▼
[U1 D-SKILL + U8 LINGO]
    │  指令 → 规范任务/子任务提示；当前阶段 s; 进度 p_t; 剩余时间估计 R̂_t
    ▼
[基座策略 π（单通才 VLA/WAM，不改底座）]
    │  输出动作块 U（joint 或 ee）+ 夹爪 + pivot
    ▼
[U7 KOPT]
    │  候选展开 → FK/IK → 代价与约束 → 有界投影/重排
    │  → deadline speed scaling → 输出前 T_a 步
    ▼
[U2 ENDURE]
    │  声明 T_a 的 chunk 调度、稳定延迟、端口隔离、临期保守收尾
    ▼
[评测器 action dict（meta.token + action.*）]
```

### 3.2 LEDT 契约检查与标定清单（先做）

1. **字段契约**：按官方 README 逐键实现/校验 metadata、观测键、动作键、`meta.token`、`action_chunk_size`、`obs_delta_indices`、`image_resize`；token 双处校验。
2. **端口与隔离**：从 8765 起暴露 N 个连续端口；共享后端并发压测；`reset()` 清空 per-port 状态（KOPT 的 `q_prev`/warm-start、U1 的进度缓存、U2 的延迟统计/计划缓存）。
3. **坐标标定**：用公开数据集的 `left_ee_pose_gripper_base`/`torso`、`state_torso`、`waist_state_joint`、`lower_body`、`left_arm`/`right_arm` 与官方 URDF/`arm_ik.py` 拟合 base↔torso 变换、TCP 0.15 m、FK 误差；给出残差与适用域。
4. **pivot 标定**：检查 `action.pivot` 7 维在数据中的分布与配对状态（`waist_state_joint`、`base_command`、`state_torso`），拟合到腰/高度/基座运动的映射；未标定前 KOPT 默认保持数据集均值/中立值，不主动用 pivot 辅助可达性。
5. **夹爪标定**：验证夹爪命令单位（数据卡 5.5 开→0 合）与评测器实际命令/宽度尺度；复现社区审计中的 scale mismatch 问题；确定 close/open 阈值。
6. **相机键映射**：验证数据卡 `head_stereo_left/right`、`wrist_left/right` 与提交 `cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist` 的对应、左右顺序与颜色通道；检查 resize `[H,W]` 与 `obs_delta_indices` 堆叠。
7. **控制空间选择**：分别跑 joint 与 ee 模式的契约测试；记录官方 ee 模式内部 IK 行为与自己的 KOPT IK 差异；KOPT 可内部统一在关节空间优化，再按声明的控制空间输出（joint 输出关节；ee 输出标定后的末端位姿）。
8. **§6 审计器**：本地记录每步延迟均值/方差/P95/P99、动作跳变/离群统计、回退率；设立与官方评测一致或更严的阈值。

### 3.3 在线控制循环（含 KOPT 与 U2）

```python
def get_action(self, obs):
    with self.lock_per_port:
        text = obs["observation.language"]
        canon = self.lingo.canonicalize(text) if self.lingo_enabled else text
        state = self.u1.update(obs, canon)        # subtask, progress, R_hat
        U, conf = self.policy.propose(obs, canon, state)
        plan, info = self.kopt.optimize(obs, U, state)
        T_a = self.meta["action_chunk_size"]
        action = self.pack(plan[:T_a], obs)
        self.u2.record(info, state)               # latency/fallback monitors
        return action

def reset(self):
    self.u1.reset()
    self.u2.reset()
    self.kopt.reset()                             # per-port warm-start/episode state
```

### 3.4 失败与回退层级

1. KOPT 重排/投影失败（IK 残差大、修正超限、延迟超预算）→ KOPT-clip（仅限位/速度夹取）→ 仍失败则输出裁剪后的策略 chunk；
2. U1 进度/阶段估计置信度低 → 退回任务级提示与固定阶段时长先验，KOPT 使用保守速度；
3. U2 发现剩余时间不足 → 完成当前可得分阶段 + 安全收尾，不启用激进加速；
4. 端口/服务异常 → 该端口独立 reset 与降级，不能影响其他端口状态。

---

## 4. 创新点卡片（详细版）

| 编号 | 状态 | 定位 | 主要收益 | 成本 | 优先级 |
|---|---|---|---|---|---|
| U5 LEDT | 保留并增强 | 先决设施 | 标定/契约/回放/§6 审计 | 低 | P0（先做） |
| U7 KOPT | **本轮新增** | 动作层旗舰增益 | 可行性/低抖动/时限/接触 | 低–中 | P0 |
| U1 D-SKILL | 保留并修订 | 子任务/进度基本盘 | 步骤分/切换/时间估计 | 低–中 | P0 |
| U2 ENDURE | 保留并修订 | 运行时基本盘 | 超时/延迟稳定/端口隔离 | 低 | P0 |
| U8 LINGO | 新增并折叠 | U1 的语言规范化模块 | 措辞鲁棒/多语言防御 | 低 | P1（折叠） |
| U4 AXIS | 条件性保留 | 泛化审计/增广 | 五轴覆盖 | 中 | P1（条件） |
| U3 RETRO | 折叠 | U1 检索提示扩展 | 少样本/回退提示 | 低 | 折叠 |
| U6 CONTACT | 折叠 | KOPT 接触代价/门控 | 接触密集任务 | 低 | 折叠 |

### U7 KOPT（P0，新增旗舰增益）

- **目标**：在策略动作块与评测器之间增加任务无关的运动学/最优控制层，把动作块变为可执行、低急动、按期完成的轨迹；不训练新底座、不按任务写死。
- **输入**：策略动作块（joint/ee）、夹爪命令、pivot、`obs` 中的关节/末端位姿/`lower_body`/图像（可选）、U1 阶段与剩余时间估计、LEDT 标定参数。
- **输出**：满足约束、首步连续、前 `T_a` 步与声明一致的动作块；附内部诊断（候选数、成本、投影修正、速度因子、回退标志）。
- **实现档位**：
  - **KOPT-clip（默认安全档）**：仅做关节限位、速度/加速度/急动上限与首步连续夹取；成本极低，风险最低；
  - **KOPT-project**：在 clip 基础上做有界轨迹投影（QP/迭代夹取），修正幅度受限；
  - **KOPT-rerank**：仅在基座策略可提供多候选（采样/ensemble）时启用，$M\le4$；确定性策略默认不启用随机重排，避免异常动作。
- **时限控制**：与 U1/U2 联动做速度缩放；剩余时间不足时优先保证当前阶段完成与安全收尾，不盲目加速。
- **评估**：离线回放指标（违规率、急动、反转、投影修正、延迟）+ 代表任务真机配对消融；先证明 KOPT-clip 不降分，再证明 project/rerank 有增益。

### U8 LINGO（P1，折叠进 U1）

- **目标**：把任意指令措辞（英文 5 条改写、组织者描述/步骤名、可选中文）映射到规范任务/子技能提示，稳定 U1 路由与基座策略条件。
- **实现**：小型文本编码器/分类器（可用基座模型 tokenizer/嵌入或轻量 sentence encoder）；对比学习 + 子技能对齐；推理延迟 <10 ms；低置信回退原始指令。
- **边界**：未确认评测多语言前不投入翻译/多语言 UI；仅用公开字符串，生成翻译是否合规需在规则中确认；不把语言条件用于按任务选择专家模型。

### U1 D-SKILL（P0，保留并修订）

- **保留**：事件分段 → 跨任务共享技能词表 → 进度 critic → 子任务提示。
- **修订**：边界特征加入运动学量（TCP/关节速度/加速度、抬升、夹爪 stall/开合）；用物理事件替代分位数切阶段；LINGO 规范提示；critic 输出同时驱动 U2 子任务切换与 KOPT 阶段/接触代价。
- **产出**：`subtask_segments.jsonl`、共享技能词表、片段标签、进度 critic、规范任务/子任务提示集。
- **门禁**：held-out 边界 F1 ≥0.80、进度 ECE 达标、下游代表任务提升 ≥3pp；否则退回人工种子词表。

### U2 ENDURE（P0，保留并修订）

- **保留**：180 秒时限管理、chunk 调度、缓存、8 路并发与端口隔离。
- **修订**：删除对“伪报 16 步/内部缓存 32 步”的依赖；明确 `T_a` 声明与返回一致；U1 剩余时间 + KOPT 速度缩放 + 临期保守收尾；§6 延迟/动作审计纳入发布门禁；推理服务固定线程/批处理与 URDF 预计算，保持延迟稳定。
- **门禁**：P95 延迟与波动在预算内、8 路 4h 无掉线/状态串扰、超时率相对基线下降 ≥30%、成功率不降。

### U5 LEDT（P0，先做）

- **保留**：本地复刻官方接口、端口、msgpack、状态堆叠、resize、动作块、180s 时钟、8 路并发、回放。
- **增强**：坐标/pivot/夹爪/相机键标定；§6 可信度审计；KOPT/U1/U2 的 per-port reset 测试；与官方 validator/example client 对齐。
- **门禁**：契约测试全绿 + 标定残差表通过 + 8 路 4h 压测通过；任何一项不通过，不启用依赖该标定量的在线模块。

### U4 AXIS（P1，条件性保留）

- **保留**：五类泛化轴覆盖审计与视觉增广（背景/干扰物/位置/未见物品/人为干扰模拟）。
- **修订**：规则未确认前不引入额外外部数据；仿真/合成增益需真机验证；不把合成接触数据当主方案前提；不按任务训练专家。

### 折叠项 U3/U6

- **U3 RETRO → U1**：多模态片段检索只作为 U1 子任务提示/失败回退建议，延迟预算 <50 ms；不单独维护复杂检索服务。
- **U6 CONTACT → U7**：夹爪/持物/释放/接触门控作为 KOPT 代价与速度限制的任务无关部分；不按任务写死阈值（阈值由 LEDT 标定与演示统计确定）。

---

## 5. 实验设计与门禁

### 5.1 实验矩阵

| 实验 | 配置 | 目的 | 主要指标 |
|---|---|---|---|
| E0 接口与标定 | LEDT：字段/端口/reset/并发/token；坐标/pivot/夹爪/相机标定 | 排除契约与标定错误 | 契约通过率、FK/TCP/pivot/夹爪残差、8 路稳定性 |
| E1 离线物理审计 | 公开演示回放：基线动作 vs KOPT-clip/project/rerank | 量化运动学收益与风险 | 限位/速度/加速度/急动违规率、反转率、穿桌/自撞代理、修正幅度、延迟 |
| E2 语言规范化 | 英文 5 条改写留出集；可选生成中文；原始 vs LINGO | 验证措辞鲁棒与多语言假设 | 任务识别、跨语言一致性、低置信回退、下游提示/成功率 |
| E3 子任务/进度 | U1 边界与进度 critic；物理事件 vs 分位数切分 | 验证分段与进度 | 边界 F1、进度 ECE、切换时刻误差 |
| E4 代表任务真机/回放消融 | HangCup、ColorArrangement、Unlock 或 PlugInEthernet、FoldTowel；同 checkpoint 配对 | 验证端到端增益 | SR、步骤分、完成时间、KOPT 回退率、延迟分布、动作异常率 |
| E5 端到端全量 | PACE-32 + KOPT 全量 32 任务提交 | 最终验证 | 平均 SR、步骤分、超时率、8 路长稳、§6 审计 |

### 5.2 指标定义

- **运动学可行性**：关节限位违规率（每千步超限关节数）、速度/加速度/急动越界率、IK 残差 >阈值的比例、可达性/工作空间越界率；
- **平滑性**：动作方向反转率、关节加速度/急动分位数（deg/s²、deg/s³）、TCP 路径抖动；
- **安全代理**：胶囊体碰撞/桌面穿透代理违规次数（离线回放 + 可选视觉几何）；
- **KOPT 运行时**：候选数、投影修正均值/P95、拒绝/回退率、增量延迟均值/P95/P99 与方差；
- **任务指标**：成功率、步骤分、超时率、完成时间、每阶段耗时与切换误差；
- **语言**：留出改写识别准确率、跨语言嵌入一致性、回退率；
- **可信度**：延迟分布稳定性（如 P95−P50、跨端口方差）、动作离群率、连续步跳变统计。

### 5.3 分阶段 Go/No-Go

- **G0（LEDT）**：契约测试全部通过；坐标/pivot/夹爪/相机标定残差在阈值内；8 路并发 4h 无状态串扰/掉线；否则不进入在线实验。
- **G1（离线）**：KOPT-clip 在演示回放中不改变任务完成语义且运动学违规率显著下降；KOPT-project/rerank 的急动/加速度下降 ≥30%、违规率下降 ≥50%、意图偏差有界、P95 增量延迟 ≤50 ms；否则只保留 KOPT-clip。
- **G2（代表任务）**：同 checkpoint 配对实验（考虑约 17% 翻转噪声，每个配置足够重复）中，KOPT 在 ≥2 个代表任务上 SR 或步骤分提升 ≥3pp 且无任务明显退化；否则不启用 project/rerank。
- **G3（U1/LINGO）**：U1 边界 F1 ≥0.80 且代表任务提升 ≥3pp；LINGO 留出改写准确率 ≥95% 且英文无退化；否则关掉 LINGO 或退回人工种子词表。
- **G4（全量）**：平均 SR 与步骤分同时提升，8 路长稳与 §6 审计通过，才提交/保留改动。

### 5.4 统计设计

- 公开实践显示同一 checkpoint 重复运行约 17% 场景翻转，约 100 episodes 才能可靠区分约 12pp 差异；官方每任务仅 10 次，因此**本地决策不能依赖单次 32 任务小样本**，要用配对、多重复、分层任务集与置信区间。
- 代表任务应覆盖：长程/多阶段（PackPhone、FoldTowel）、几何放置（ColorArrangement、HangCup）、接触密集（Unlock、PlugInEthernet、ZipUp、SyringeWaterTransfer）、泛化干扰（至少一个位置/背景/人为干扰场景）。
- 官方评测 10 次/任务用于最终确认，本地门禁尽量使用更多重复并报告方差。

---

## 6. 路线图与算力

| 阶段 | 时间（可压缩） | 任务 | 产出/门禁 | 算力 |
|---|---|---|---|---|
| Phase 0 | 1–2 周 | LEDT 契约/标定/回放；KOPT 离线原型（clip/project） | G0、G1；标定残差表；离线指标 | CPU/1 GPU 级（无需重训大模型） |
| Phase 1 | 2–4 周 | KOPT 在线集成 + U1 进度 critic + LINGO 原型；8 路压测 | 在线延迟/回退/§6 审计；E1/E2/E3 | 1 张 GPU 或现有推理服务 CPU/GPU 余量 |
| Phase 2 | 2–4 周 | 代表任务回放/真机配对消融；U2 时限调度与收尾 | G2、G3；选择保留模块 | 现有自托管推理 + 少量真机时段 |
| Phase 3 | 2–4 周 | 全量 32 任务回归与提交准备；风险与回退演练 | G4；稳定长跑与提交包 | 8 路并发推理；按评测需求准备 |

成本控制：KOPT 默认在 CPU 或推理服务同进程/同 GPU 上以低延迟运行；URDF 预解析；LINGO 是小模型或 CPU 编码器；不要求重新预训练 7B 底座。若后续需要基座微调，优先 LoRA/小步数，不作为本轮主线前提。

---

## 7. 风险登记与缓解

| 风险 | 触发条件/表现 | 影响 | 缓解 |
|---|---|---|---|
| 坐标/语义标定错误 | base↔torso/TCP/pivot 映射不符；KOPT 投影方向错 | 动作变坏、成功率降 | LEDT 先用公开数据配对字段标定；未过 G0 只用安全限幅；默认保持 pivot 中立/均值 |
| pivot 误解 | 以为可主动控腰/下肢而实际不是 | 可达性假设失败 | 不主动依赖 pivot；先做 pair 数据回归与真机小样本验证 |
| 无完整场景几何 | 胶囊体/桌面代理漏检真实碰撞 | 碰撞仍发生或过度保守 | 只作软代价；结合视觉/深度（若可得）与回放统计；硬约束仅关节/速度/急动 |
| 投影破坏策略意图 | 修正幅度过大或振荡 | 任务失败/动作异常 | 修正幅度上限、首步连续、暖启动、候选拒绝；默认 KOPT-clip 回退 |
| §6 可信度 | 延迟波动大、动作离群、缓存节奏异常 | 成绩可信度风险/展示不利 | 稳定延迟、并发隔离、动作良构、明确 T_a 不伪报；本地 §6 审计门禁 |
| 官方评测栈差异 | 官方已做平滑/IK/限位，和我们的模型不同 | 离线增益不迁移 | LEDT 对照官方 example/validator；真机小样本验证；保留 clip 而非激进 project |
| 语言假设不成立 | 评测只发英文或不会说中文 | LINGO 投入浪费 | 折叠为低成本模块；以英文改写鲁棒性为主；原始指令回退 |
| 评测噪声 | 17% 翻转、每任务仅 10 次 | 过拟合小样本 | 配对重复实验、分层任务集、置信区间；官方提交后不因单次波动大改 |
| 规则未确认 | 外部数据/生成翻译/per-task 边界不明 | 方案不合规 | 不用外部数据作为前提；KOPT/LINGO 保持任务无关单模型；下轮读规则原文 |
| 接触密集任务信号弱 | 夹爪尺度不匹配、无触觉 | KOPT 接触代价误判 | 先标定夹爪；只用 stall/宽度/视觉代理；不按任务写死；必要时回退为运动学 clip |

---

## 8. 未决问题（下轮补齐）

1. 官方规则原文：一次性模型边界、外部数据/生成翻译是否允许、评测是否可能下发中文、换电/时序、N 与评测时长；Feishu 文档需找组织者/镜像/登录态。
2. LEDT 标定结果：base↔torso、TCP、pivot 各维、夹爪单位、相机键映射的定量残差。
3. 官方评测器是否自带平滑/IK/限位与具体实现；`action.pivot` 在评测器侧如何执行；`ee` 模式的 IK 行为。
4. 32 个数据集 `meta/tasks.parquet` 是否全部为 5 条英文改写；是否存在官方多语言评测材料。
5. KOPT 离线原型与代表任务配对结果：是否达到 G1/G2 阈值；哪种档位（clip/project/rerank）值得保留。
6. 排行榜 4–10 名与头部是否已用动作投影/最优控制；§6 指标是否在公开结果页展示及具体口径。
7. 评分细则：除 ColorArrangement/PackPhone 外，能否从官方任务 wiki/组织者获得各任务阶段分；社区推断的 22/32 多阶段仅用于实验排序，不作为优化硬目标。

---

## 9. 参考来源（检索日期均为 2026-12-31）

1. 官方挑战主页/任务页/排行榜/运行记录：
   - https://unibot.unitree.com/
   - https://unibot.unitree.com/challenges.html
   - https://unibot.unitree.com/leaderboard.html
   - https://unibot.unitree.com/runs.html
2. 官方提交接口与 §6 可信度：https://github.com/unitreerobotics/unibot_submission
3. 官方 G1 双臂运动学/IK：https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/tools/arm_ik.py
4. 官方数据集合与数据卡：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
5. 社区提交、审计与任务索引：
   - https://github.com/palontologist/unibot-muscle-memory
   - https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md
   - https://github.com/palontologist/unibot-muscle-memory/blob/main/docs/supervisor-audit-20261222.md
   - https://github.com/palontologist/unibot-muscle-memory/blob/main/python/unibot/challenge_data.py
   - https://github.com/palontologist/unibot-muscle-memory/blob/main/python/unibot/submission_policy.py
   - https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/router_index.json
   - https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/tasks/G1_Dex1_ColorArrangement/scoring.json
6. 公开团队实践：https://tabtabtab.ai/blog/unibot-challenge （2026-12-18）
7. WAM vs VLA 趋势（背景）：https://arxiv.org/abs/2612.41454
8. 轨迹生成/运动学工具（可选）：https://github.com/pantor/ruckig ；https://github.com/stack-of-tasks/pinocchio
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 2 轮（灵感词：最优控制 / 运动学 / 多语言支持）

> 检索日期：2026-12-31。本轮在上一轮 U1–U6 与 PACE-32 基础上增量推进，不推翻已被证实的基本盘；新增 U7 KOPT 与 U8 LINGO，并把 U3/U6 折叠进主模块。外部事实均附来源与置信度；官方规则正文（Feishu 动态文档）当前抓取链路只能得到脚本壳，相关结论已降置信度标注。

## 0. 一句话判断

上一轮的两条基本盘——**U1 D-SKILL（子任务/进度）** 与 **U2 ENDURE（180 秒运行时）**——仍然成立；本轮最值得新增的一条杠杆是 **U7 KOPT：用 G1 官方运动学与时限最优轨迹投影，在策略动作块执行前做可行性过滤、候选重排与按剩余时间变速**，把「运动学」和「最优控制」落到每一步可执行、低急动、按期完成的动作上。多语言 LINGO 在公开证据里尚未看到评测会下发中文，因此只作为 U1 的低成本同义改写规范化模块，不作为独立押注。旗舰组合由 PACE-32 升级为 **PACE-32 + KOPT**。

## 1. 思考过程（可审计摘要）

1. **先补上一轮未决的接口契约，而不是继续猜字段。** 本轮直接读官方 `unibot_submission` README：观测有 4 路 480×640×3 uint8 图像（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）、左右臂 7 维关节、左右末端 6 维基座系位姿、左右夹爪 1 维开度、`lower_body` 15 维和单条 `observation.language`；动作空间 `joint` 与 `ee` 互斥；`action.pivot` 是 7 维共享下肢/pivot 目标；`action_chunk_size` 是每次返回的动作步数；提交必须暴露从 8765 起的 N 个连续端口，共享后端时必须处理并发并保证每个端口 `reset()` 与历史状态隔离。特别重要的是 §6：评测全程记录每一步响应延迟、延迟波动和返回动作的统计规律性，这些指标可能随成绩一起展示，并明确提醒避免异常离群动作。于是本轮把「稳定、诚实、可审计的运行时」从工程细节提升为方案约束。
2. **运动学不是背景知识，而是当前动作层缺失的可行性约束。** Unitree 官方 `unitree_sim_isaaclab/tools/arm_ik.py` 给出了 G1 双臂的运动学实现：7 个旋转关节、从 `torso_link` 到 `wrist_yaw_link` 的链、URDF `g1_d_with_dex1_1.urdf`、TCP 在腕部前方 0.15 m、带阻尼最小二乘 IK（`damping=0.03`）与 7 自由度零空间姿态回拉（`q_rest`、`rest_gain=0.1`），姿态在 torso 系（x 前、y 左、z 上）。公开数据卡又说明 `lower_body` 15 维包含双腿与腰部三关节，`waist_action_joint` 3 维在数据集中存在，但**提交接口只暴露 `action.pivot`[7]，不暴露 `waist_action_joint`**；数据卡把 pivot 记为 `vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height`，公开提交代码把它当腰部/下肢中立目标并保持数据集均值。因此「用腰/下肢扩大可达空间」不能直接假设，必须先通过本地契约测试标定 pivot 各维到实际腰部/高度/基座运动量的映射。
3. **最优控制落入动作层：不改底座，也能减少抖动、越界、穿桌与超时。** 公开头部实践显示策略动作方向反转率可达 61–69%，人类遥操仅 0.3–0.7%，部署栈需要四抽头平滑，仿真中加平滑后关节加速度从 979–1582 降到 310–489 deg/s²；同时接触密集任务、长程多阶段任务的真实瓶颈经常是「动作不可执行/抖动/撞桌/来不及做完」。这与上一轮审计互相印证：palontologist 的 32 任务审计里 10 个任务 supervisor 从未触发闭合、3 个任务见到闭合但 0 次确认持有、10 个任务用轨迹分位数切阶段、13 个任务后两阶段盲跑；而他们用任务特定的视觉伺服把 ColorArrangement 单任务最好做到 100/100（7 次长跑：2×100、4×60、1×30），说明几何闭环和精细执行确实能大幅改变分数，但规则禁止按任务写死专家模型。KOPT 选择做**任务无关的动作层**：用官方 7 自由度臂运动学、关节限位、速度/加速度/急动约束、可达性/穿桌/自撞代理代价，对策略输出的动作块做有界投影与重排，并在剩余时间不足时做时限最优的速度缩放；它可叠在任意 VLA/WAM 底座上（业界 WAM 趋势，例如 DreamZero 类工作，并不改变这一点）。
4. **多语言支持要先证伪需求，再决定投入。** 上一轮已知公开数据集 `meta/tasks.parquet` 把 5 条英文同义改写用 `@` 连接，评测器下发自己的句子；palontologist 还会把组织者任务描述与评分步骤名混入语言条件，因为其策略只靠 language 条件化。但本轮未找到任何证据表明官方评测会下发中文或其他语言；官方规则正文（Feishu 文档）也无法通过普通抓取而读到内容。因此「多语言支持」若指翻译/跨语言界面，直接收益没有被证实；真正有价值的是**把任意英文/中文/复述指令映射到规范化的任务与子任务提示**，避免策略因措辞漂移而路由错误。它成本低、可离线评估，但不值得单列为旗舰，折叠为 U1 的语言规范化模块 U8 LINGO 即可。
5. **按公开证据做减法，并修订上一轮的工程技巧。** U6 CONTACT 的接触/夹爪信号并入 KOPT 的代价与门控，不再单独维护一层；U3 RETRO 降为 U1 的检索式子任务提示扩展；U4 AXIS 保留为条件性增广，前提是规则允许额外数据或可离线验证；U5 LEDT 仍是第一步，因为坐标变换、pivot 语义、夹爪单位、相机键映射都必须在本地契约测试中先标定。上一轮把 TabTabTab「对外报 16 步、内部复用 32 步」当作可复制技巧；读完 §6 后修订为：**明确声明 `action_chunk_size=T_a`，内部可以做更长视界规划并只返回前 `T_a` 步，但不能伪报长度、制造与声明不一致的延迟或异常动作**；任何缓存都必须保持延迟稳定和动作统计规律性。
6. **收敛。** 保留 U1、U2、U5 为 P0 基本盘，新增 U7 KOPT 为 P0 旗舰增益；U8 LINGO 为 P1 并折叠进 U1；U4 条件性 P1；U3/U6 折叠。KOPT 的优点是模型无关、算力低、可以先用公开演示与回放做离线证伪，再在少数任务真机验证，符合「先做便宜且可证伪实验」的原则。

## 2. 本轮核实的关键事实

| 事实 | 数值/细节 | 来源（检索 2026-12-31） | 置信度/备注 |
|---|---|---|---|
| 观测与动作键 | 4 路图像 480×640×3 uint8；左右臂 7 维；左右末端基座系 6 维 xyz+rpy；左右夹爪 1 维；`lower_body` 15 维；`observation.language` 单条字符串；`action.pivot` 7 维共享；双臂动作在 joint（`action.left_arm/right_arm`[7]）与 ee（`action.*_ee_pose_gripper_base`[6]）之间二选一 | 官方提交仓库 README：https://github.com/unitreerobotics/unibot_submission | 高；官方文档 |
| 交互契约 | `metadata`/`get_action(obs)`/`reset()`；token 同时放在 metadata 与 `meta.token`；`action_chunk_size=T_a≥1`，动作数组形状 `(T_a, …)`；N 个连续端口 `8765…8765+N-1` 且数量与机器人数严格一致；共享后端必须并发安全、每端口 reset 与历史状态隔离 | 同上 | 高；官方文档 |
| §6 可信度 | 评测记录每步延迟及其波动、返回动作的统计规律性；这些指标可能随成绩一起展示；明确建议保持延迟稳定、动作良构且无异常离群、避免不规则交互 | 同上（§6） | 高；官方文档 |
| G1 手臂运动学 | 29 DOF 机体；双臂各 7 旋转关节，G1 29dof 与 G1-D 手臂相同；官方 `arm_ik.py` 用 `g1_d_with_dex1_1.urdf`，链为 `torso_link → <side>_wrist_yaw_link`，TCP 偏移 (0.15,0,0) m，torso 系 x 前 y 左 z 上；DLS IK：`iters=15`、`rot_weight=0.5`、`damping=0.03`、零空间回拉 `q_rest`、`rest_gain=0.1` | https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/tools/arm_ik.py | 高；官方 Apache-2.0 代码 |
| 动作空间细节 | 数据卡：`lower_body` 15 维=双腿（髋×3、膝、踝×2）+腰（yaw/roll/pitch）；`waist_action_joint` 3 维存在于数据集；`pivot` 7 维=`vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height`；Dex1 夹爪范围 5.5（张开）–0.0（闭合）；提交接口只暴露 `action.pivot`，不暴露 `waist_action_joint` | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （数据卡）；官方 README | 高（数据卡+README）；pivot 各维到真实关节的映射未在提交文档说明 |
| 语言与任务文本 | `meta/tasks.parquet` 含 5 条英文同义改写（`@` 连接；训练每个 epoch 随机抽一条）；评测器下发自己的句子；公开 `router_index.json` 的 `phrases` 每任务 7–14 条（含别名与步骤名）；未发现评测下发中文/多语言的证据 | https://github.com/palontologist/unibot-muscle-memory/blob/main/python/unibot/challenge_data.py ；.../artifacts/unibot/brain/router_index.json | 中高；5 条改写来自公开代码注释与数据结构，未逐任务复核全部 32 包 |
| 任务与数据 | 32 任务（12 Easy / 12 Medium / 8 Hard）；官方口径 32,000 episodes、169 小时；HF 集合汇总 33,276 episodes；4 路 480×640×3、30 fps、AV1、LeRobot v3.0、Apache-2.0 | https://unibot.unitree.com/challenges.html ；https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；router_index.json | 中高；帧数/集数口径在不同来源间有差异 |
| 评分与阶段 | ColorArrangement 真机单任务 100 分=红右 30 / 绿中 30 / 黄左 40；PackPhone 的 `scoring.json` 为托盘入盒 30 / 手机放盘 30 / 合盒 40；社区推断的 32 个 `scoring.json` 中 22/32 为多阶段、10 个单阶段，其余 30 个任务的细则不能视为官方口径 | https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md ；.../docs/supervisor-audit-20261222.md ；.../tasks/G1_Dex1_ColorArrangement/scoring.json | 中高（ColorArrangement 有公开真机记录）；PackPhone 与其余任务来源需复核 |
| 社区审计失败模式 | 25/32 任务有飞行数据；10 个任务 supervisor 从未见 close；3 个任务见到 close 但 0 次确认持有；6 个任务持有宽度与实测宽度尺度不匹配；10 个任务用轨迹分位数切阶段（ArrangeTestTubes 99.9%、PaperCupStacking 99.8% 等）；13 个任务后两阶段无视觉 | .../docs/supervisor-audit-20261222.md ；.../PROGRESS.md（2026-12-22） | 中高；公开自报，可作负面证据 |
| 单任务几何闭环效果 | ColorArrangement 真机单任务 7 次长跑：2×100/100、4×60/100、1×30/100；修复了 supervisor 失效、无接地、接触检测和监控误报四个问题 | .../PROGRESS.md | 中；公开自报，仅单任务，不可直接当通才成绩 |
| 头部工程证据 | TabTabTab 自报 31.6% 成功率、52.1 步骤分；8 台 G1 并行约 4 小时；策略指令方向反转率 61–69% vs 人类 0.3–0.7%；四抽头平滑 (0.4,0.3,0.2,0.1)；仿真平滑后关节加速度 979–1582→310–489 deg/s²；同一 checkpoint 重复运行约 17% 场景翻转，冻结基准需约 100 episodes 才能分辨约 12 个百分点差异 | https://tabtabtab.ai/blog/unibot-challenge （2026-12-18） | 中高；自报但细节具体 |
| 榜单快照 | 搜索索引摘录：#1 MolmoAct/DexHacker 29.7%（步骤分 39.0）、#2 WALLOSS/Generalist Robotics 28.5%（38.9）、#3 DreamZero/World Model Lab 27.9%、#4 Spirit-v1.5/VLAGO 25.9%；官方网站实时页当前显示 Coming Soon，需 JS 渲染 | https://unibot.unitree.com/leaderboard.html （实时页）与搜索索引摘录 | 低–中；不能当官方最终确认 |
| WAM 趋势与运动学工具 | 本轮检索到 WAM vs VLA 研究（arXiv:2612.41454）报告 WAM 在扰动下更稳；Ruckig 提供 jerk-limited 在线轨迹生成，pinocchio 可做刚体动力学/IK | https://arxiv.org/abs/2612.41454 ；https://github.com/pantor/ruckig ；https://github.com/stack-of-tasks/pinocchio | 中；作为可选实现工具，不是赛事规则 |

## 3. 瓶颈诊断：证据 → 新机会

| 瓶颈 | 证据 | 机会 |
|---|---|---|
| B1. 动作块缺运动学可行性检查 | 策略输出关节/末端目标，但公开头部动作方向反转率 61–69%，需部署平滑；官方已有精确 7 自由度臂 FK/IK/限位与零空间实现；7 自由度臂有冗余可优化姿态与避障 | **U7 KOPT**：执行前按关节限位、速度/加速度/急动、可达性、穿桌/自撞代理、双臂一致性重排或投影动作块 |
| B2. 固定控制节拍与 180 秒时限 | 每步/每块执行后评测器才再次调用；超时直接失败；多阶段任务 22/32（社区推断）需要按阶段分配时间 | KOPT + **U2 ENDURE**：长视界规划、只返回声明的前 `T_a` 步、根据 U1 剩余阶段时间估计和剩余预算做时间最优速度缩放，临期保守收尾 |
| B3. 坐标/动作语义未标定 | 官方 `arm_ik` 用 torso 系；提交观测/动作的末端位姿是 base 系；`action.pivot` 7 维到腰/下肢的真实映射未在提交文档说明；数据卡相机键与提交相机键不同名；Dex1 命令范围与审计中的尺度不匹配 | **U5 LEDT** 先做：用公开数据配对字段与 URDF 标定 base↔torso、TCP、pivot 各维、夹爪单位、相机键映射；写入契约测试与回放门禁 |
| B4. 语言措辞与子任务提示 | 公开数据只有 5 条英文改写，评测器用自己的句子；头部消融显示子任务提示远胜整任务提示；palontologist 把组织者描述与步骤名混入语言 | **U8 LINGO**（折叠进 U1）：任意英文/中文/复述 → 规范化任务与子任务嵌入/提示；对比不变性训练；不假设评测会发中文 |
| B5. 阶段切分与进度判定 | 社区审计 10 个任务 supervisor 失效、10 个任务用分位数切阶段、13 个任务盲跑；头部编排器选对下一步容易但离开已完成步骤难（早期 17%→最终 90%） | **U1 D-SKILL**：用运动学事件（夹爪开合/ stall、TCP 抬升/速度/姿态、速度/加速度变化）重做物理分段，训练进度 critic，给 KOPT/ENDURE 提供阶段与剩余时间 |
| B6. 接触密集任务失败 | 审计中 6 个任务夹爪宽度尺度不匹配、3 个任务闭合无确认；ColorArrangement 用视觉闭环单任务可达 100/100；规则禁止按任务专家模型 | KOPT 的接触/夹爪代价与门控并入 U6：只在动作层做任务无关的“持物时降加速度/释放时降速/闭合前置条件”，不按任务写死；视觉闭环作为 U1 的可选观测信号 |
| B7. 评测工程与可信度风险 | 头部早期 0% 来自 prompt/相机/归一化配置错误；§6 明确记录延迟波动与动作统计规律性；公开评测波动大（17% 翻转） | LEDT 出站前 conformance；KOPT 投影限制修正幅度与首步连续性，不制造离群动作；所有缓存/调度保持延迟稳定；本地用配对重复实验而非单次分数决策 |

## 4. 本轮创新点清单（含上轮保留项）

### U7（P0，本轮新增旗舰增益）KOPT：运动学可行性与时限最优动作投影

- **核心想法**：在策略（任意 VLA/WAM）输出动作块之后、提交给评测器之前，加一层任务无关的「运动学 + 最优控制」过滤器：
  1. 用官方 `arm_ik.py` 的 7 自由度 FK/Jacobian/DLS IK、关节限位与零空间姿态，把 joint 或 ee 动作块映射为可检查的关节轨迹；
  2. 对候选动作块（多采样策略直接多候选；确定性策略用单候选 + 速度缩放/夹爪时序变体）计算代价：关节限位裕度、速度/加速度/急动、可达性/工作空间、穿桌与双臂/自撞胶囊体代理、双臂协调、夹爪接触门控、与策略意图的偏差；
  3. 在约束内做有界投影或候选重排；若剩余阶段时间估计超过剩余预算，用时间最优路径参数化（或均匀速度缩放）在速度/加速度/急动上限内加速；临期仍不够则交给 U2 做保守收尾；
  4. 只返回声明 `action_chunk_size` 的前 `T_a` 步，下一步用新观测重规划（receding horizon）；投影修正有上限，首步与上一执行步连续，避免 §6 的异常动作/延迟波动。
- **为什么本轮值得押注**：它直接把「运动学」和「最优控制」变成对每一步动作的可验证约束，且不依赖重新训练大底座；公开头部证据显示动作抖动、接触失败、时限和坐标/平滑栈是真实瓶颈；官方已提供运动学代码，实现成本可控；可在公开演示和本地回放上先离线量化，再上真机小样本验证。
- **验证指标**：限位/速度/加速度/急动违规率、穿桌/自撞代理违规率、TCP 跟踪误差、动作方向反转率/急动度、KOPT 投影拒绝率与修正幅度、P95/P99 增量延迟与延迟方差、每任务完成时间/超时率、真机成功率与步骤分。
- **主要风险**：base↔torso/TCP 标定误差；pivot 各维语义不明；无完整场景几何时碰撞代理过于粗糙；投影过度破坏策略意图；官方评测自带平滑/IK 与我们的模型不同；候选重排增加延迟或产生离群动作。缓解：LEDT 先标定；只做软代价+有界投影；单候选默认路径；严格延迟预算与首步连续性；先保留“只做限幅/限速”的保守回退。
- **Go/No-Go**：离线回放中运动学违规率下降 ≥50%、急动/加速度下降 ≥30%、不改变策略意图（回放跟踪误差有界）；P95 增量延迟 ≤50 ms 且延迟方差可接受；在 2–3 个代表任务（如 HangCup、ColorArrangement、Unlock/PlugInEthernet、FoldTowel）小样本上成功率或步骤分相对同 checkpoint 基线提升 ≥3 个百分点；否则只保留 KOPT-clip（安全限幅）不启用重排。

### U8（P1，折叠进 U1）LINGO：多语言/同义改写指令规范化

- **核心想法**：训练一个小文本编码器/分类器，把任意指令（英文 5 条改写、组织者描述、评分步骤名、可选机器翻译的中文）映射到规范化的任务嵌入与子任务提示，供 U1 路由与进度 critic 使用；用对比学习保证同义/跨语言不变性，低置信时回退到原始语言条件或视觉先验。
- **为什么降为 P1**：公开数据是英文，未发现评测下发中文的证据；指令整局不变且只有一条；其最大价值其实是把评测器自己的措辞稳定映射到 U1 的规范子任务提示，而不是“多语言界面”。成本低，但不应占据旗舰位置。
- **验证指标**：留出改写集的任务识别准确率、跨语言一致性（若生成翻译）、低置信回退率、下游子任务提示/成功率是否提升、英文基线上是否退化。
- **风险**：假设评测会发中文而不成立；过度拟合组织者步骤名；翻译/生成数据是否属于规则允许的外部数据需确认；语言条件本身不应变成按任务专家模型（仍是单一通才模型）。

### U1（P0，保留旗舰基本盘）D-SKILL：演示驱动的共享子技能与进度编译器

- **本轮更新**：边界检测加入运动学事件（TCP/关节速度与加速度、夹爪命令/开合 stall、抬升/释放）并与 U7 的 FK/IK 复用；用 LINGO 的规范任务/子任务嵌入代替裸文本条件；以物理事件而非分位数切阶段，直接避免社区审计暴露的标签错误；进度 critic 输出提供给 U2 做剩余时间估计、提供给 KOPT 做阶段/接触门控。
- **验证指标**：held-out 边界 F1、跨任务技能聚类纯度、进度 ECE、子任务切换时刻误差、下游成功率/步骤分。
- **风险/Go/No-Go**：接触密集任务边界信号弱；边界 F1 ≥0.80 且下游小样本提升 ≥3 个百分点再放行，否则用人工种子词表+半自动标注。

### U2（P0，修订）ENDURE：180 秒与在线推理的时限感知运行时

- **本轮更新**：接收 U1 剩余阶段时间估计与 U7 速度缩放结果；明确声明 `action_chunk_size=T_a`，内部可做长视界规划/缓存但返回的前 `T_a` 步必须与规划一致；不伪报长度，不制造与声明不符的动作/延迟；8 路并发下每个端口独立 reset/历史状态；临近 180 秒切换为“完成当前可得分阶段并安全收尾”。
- **验证指标**：超时率、P95/P99 延迟与方差、缓存命中、每任务重规划次数、8 路长稳错误率、成功率/步骤分。
- **风险/Go/No-Go**：缓存遇人为干扰过期；过度保守丢步骤分；§6 可信度指标可能暴露不稳定交互。先保证延迟稳定与动作良构，再追求加速；超时率下降 ≥30% 且成功率不降才保留。

### U5（P0，先做）LEDT：本地评测数字孪生与契约测试

- **本轮更新**：把坐标与语义标定列为硬门禁：用数据集的 base/torso 末端位姿、`state_torso`、`waist_state_joint`、`lower_body`、`pivot` 配对数据与官方 URDF/arm_ik 拟合 base↔torso 变换、TCP 偏置、pivot 各维对应关系与夹爪单位；校验提交相机键（`cam_*`）与数据卡相机键（`head_stereo_*`、`wrist_*`）的映射；覆盖 token、chunk 形状、端口数量/隔离、并发、180 秒时钟、延迟与动作统计记录。
- **验证指标**：契约测试全通过；回放中 FK/末端位姿误差、pivot 标定残差、夹爪尺度残差在阈值内；8 路 4 小时压测；工作负载延迟分布可复现。
- **风险**：官方评测栈平滑/IK 的版本差异；隐藏步骤分与社区推断不一致；标定数据覆盖不足。

### U4（P1，条件性保留）AXIS：五类泛化轴的覆盖审计与定向增广

- **本轮更新**：维持五轴审计与视觉增广，但在规则未确认允许额外外部数据前不引入外部数据集；不把合成接触数据当真机前提；所有增广只作为训练/本地验证，不按任务训练专家。
- **验证指标**：分轴覆盖率与分轴成功率、伪影导致的退化；若增益不稳定则回退为仅审计。

### 已折叠项

- **U3 RETRO → U1 扩展**：检索增强仅用于给 U1 生成子任务提示/先验/失败回退建议，不单独维护多模态索引系统；延迟增量目标 <50 ms。
- **U6 CONTACT → U7 子代价**：夹爪开合/stall、持物时降加速度、释放/放置前减速、闭合前置条件作为 KOPT 的任务无关代价与门控；不按任务写死规则，不单独作为一层。

## 5. 优先级与组合判断

| 创新点 | 预期收益 | 证据强度 | 算力/工程成本 | 风险 | 优先级 |
|---|---|---|---|---|---|
| U5 LEDT | 中–高：先排除契约/坐标错误 | 高（官方接口 + 社区踩坑） | 低 | 中 | **P0（先做）** |
| U7 KOPT | 高：动作可行性/抖动/时限/接触 | 高（运动学工具 + 头部抖动/接触证据） | 低（CPU/小 GPU，可先离线） | 中 | **P0（本轮旗舰增益）** |
| U1 D-SKILL | 高：子任务/步骤分/切换 | 高（头部消融 + 审计） | 低–中 | 中 | **P0（基本盘）** |
| U2 ENDURE | 高：超时/延迟稳定/步骤分 | 高（180s 硬约束 + §6） | 低 | 中 | **P0（基本盘）** |
| U8 LINGO | 低–中：措辞鲁棒/多语言防御 | 低（评测语言未知） | 低 | 低–中 | P1（折叠 U1） |
| U4 AXIS | 中（泛化） | 中 | 中 | 中 | P1（条件性） |
| U3/U6 | 中 | 中 | 低 | 中 | 折叠 |

**最值得押注的一句话**：**把 U7 KOPT 作为 PACE-32 的动作层——用 G1 官方运动学与时限最优投影，把策略动作块变成关节限位内、低急动、无穿桌/自撞且按剩余时间变速的可执行轨迹——并让 U1 的进度 critic 与 U2 的时限调度为它提供阶段/时间信息。** 它不换底座、成本低、可在公开演示与本地回放上离线证伪，且能与现有 U1/U2/U5 形成直接互补。

## 6. 当前最大风险

**最大风险不是模型不够大，而是「运动学标定/动作语义与官方评测栈不一致」导致 KOPT 投影方向错误，或投影过度破坏策略意图/产生异常动作**：`arm_ik` 在 torso 系而提交末端位姿在 base 系，`action.pivot` 7 维到真实腰/下肢的映射未公开说明，夹爪命令尺度与数据存在不匹配，官方评测是否再做平滑/IK 未知；若这些前提未在 LEDT 标定，KOPT 可能把正确动作改坏，甚至触碰 §6 的可信度红线。缓解方式是先做 U5 LEDT 与标定、默认只用保守安全限幅、把重排/变速设为需门禁的开关，并在少数代表任务上做配对重复实验（考虑公开评测约 17% 翻转噪声）。第二风险是语言：若把 LINGO 当主卖点而评测只有英文，会浪费预算，因此已折叠为低成本模块并保留原始英文条件回退。

## 7. 下一轮待验证

1. 通过组织者或其他镜像读取官方规则正文（Feishu 动态文档），确认：一次性模型边界、外部数据/生成翻译是否允许、评测是否可能下发中文、换电/时间安排、N 与评测时长；把置信度从“规则手册”升级为“原文可引用”。
2. 在 LEDT 中用公开数据配对字段 + 官方 `arm_ik.py` 标定：base↔torso 变换、TCP 0.15 m、pivot 7 维映射、夹爪单位、相机键映射；给出 FK/末端位姿/pivot 残差表。
3. 在公开演示上跑 KOPT 离线原型：关节限位/速度/加速度/急动违规率、穿桌/自撞代理、动作反转率、投影修正量、延迟；复现头部报告的四抽头平滑对比。
4. 在 2–3 个代表任务（HangCup、ColorArrangement、Unlock 或 PlugInEthernet、FoldTowel）做回放/真机小样本配对消融：仅 KOPT-clip vs KOPT-project/rerank vs 基线。
5. 验证 LINGO：统计 32 个数据集 `tasks.parquet` 的改写条目；做留出改写任务识别；检查评测/公开日志中是否出现中文或其他语言；若英文已足够稳，则仅保留规范化提示。
6. 复核排行榜 4–10 名与头部公开材料，确认是否已有人使用运动学投影/最优控制动作层，避免重复；同时检查 §6 对缓存/延迟的具体展示方式，审计 ENDURE 的工程技巧。

## 8. 本轮来源（检索日期均为 2026-12-31）

1. 官方挑战主页/任务页/排行榜：https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html ；https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html
2. 官方提交接口与 §6：https://github.com/unitreerobotics/unibot_submission
3. 官方 G1 双臂运动学与 IK：https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/tools/arm_ik.py
4. 官方数据集合与数据卡：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
5. 社区提交与 2026-12-22 审计/进展：https://github.com/palontologist/unibot-muscle-memory （PROGRESS.md、docs/supervisor-audit-20261222.md、python/unibot/challenge_data.py、python/unibot/submission_policy.py、artifacts/unibot/brain/router_index.json、artifacts/unibot/brain/tasks/*/scoring.json、artifacts/unibot/brain/tasks/G1_Dex1_ColorArrangement/scoring.json）
6. 公开团队实践：https://tabtabtab.ai/blog/unibot-challenge （2026-12-18）
7. WAM vs VLA 趋势（背景）：https://arxiv.org/abs/2612.41454
8. 轨迹生成/运动学工具（可选）：https://github.com/pantor/ruckig ；https://github.com/stack-of-tasks/pinocchio
<!-- IDEA:END -->

## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：需求洞察 / 演示方案 / 续航能力）输出四类产物：

1. **证据台账**：规则、接口、数据、榜单快照、公开团队实践与物理续航约束；
2. **问题形式化**：32 任务通才策略在 180 秒、单模型、五类泛化轴、自托管推理下的优化目标；
3. **旗舰方案 PACE-32**：U1 D-SKILL（演示驱动的共享子技能与进度编译器）+ U2 ENDURE（时限感知运行时），配套 U5 LEDT（本地评测数字孪生）；
4. **验证与路线图**：离线/回放/单任务真机/全量评测门禁、消融矩阵、12 周计划与风险登记。

> 说明：本题按新赛道第 1 轮重新立项，不继承旧 R7-CFV-SR 的定义与编号。所有外部信息检索日期均为 2026-12-31；对无法在官方实时页面复核的数字明确标注置信度。

---

## 1. 证据台账

### 1.1 赛制、接口与数据

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 赛题与赛道 | 32 个桌面操作任务；仅多任务通才模型赛道；单一模型完成全部 32 任务，禁止按任务混用多个模型；架构不限；单任务测试通道不计分 | 规则手册（中/英） | 高；官方文档 |
| 评测次数与泛化 | 每任务 10 次；五类泛化各 2 次：位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰 | 规则手册 | 高 |
| 时间与排序 | 单次最大 180 秒，超时失败；按 32 任务平均成功率排序，其次平均步骤分，再按提交时间早者靠前 | 规则手册 | 高 |
| 部署与接口 | 选手自托管推理服务；官方通过远程 API 调用；官方提供 `unibot_submission` 模板与文档；在线推理需稳定 | 规则手册 + 官方提交仓库 | 高 |
| 接口形状 | 提交 policy 类提供 `metadata`、`get_action(obs)`、`reset()`；观测含 4 路相机（head stereo L/R、wrist L/R）与关节/末端状态等；可配置 resize、temporal stacking、action chunk length；评测器从连续端口起服、共享模型后端但状态隔离 | `unibot_submission` README 与公开摘要 | 中高；实现前需以最新模板复核字段名与端口 |
| 数据规模 | 32 任务集合；33,276 episodes；约 18.28M frames；官方口径约 32,000 episodes / 169 小时遥操作 | Hugging Face 集合与数据卡 | 中高；集合汇总口径，单任务卡如 HangCup 为 1043 episodes / 194,564 frames |
| 数据格式 | LeRobot v3.0；4 路相机 640×480×3、30fps、AV1；Apache-2.0 | 数据卡/`meta/info.json` | 高 |
| 任务清单 | HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine | 赛事页/规则 | 高；32 项 |
| 步骤分细则 | 官方称按执行情况计算步骤分并计入排名；每任务细则在任务介绍 wiki | 规则手册 + 任务 wiki | 低–中；本轮未读全 100 分细则，需下轮补齐 |

### 1.2 榜单与公开实践

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 榜单快照 | 搜索索引摘录：#1 MolmoAct/DexHacker 29.7%（步骤分 39.0）；#2 WALLOSS/Generalist Robotics 28.5%；#3 DreamZero/World Model Lab 27.9% | 官方排行榜页（静态页显示 Coming Soon；名次来自搜索索引） | 低–中；实时页需 JS/登录，必须复核 |
| TabTabTab 成绩 | 自报平均成功率 31.6%、平均步骤分 52.1；32 任务中 19 个至少成功一次，其余 13 个展示最佳部分运行 | TabTabTab 博客（2026-12-18） | 中；自报，且博客口径与官方 10 次/任务需区分 |
| 评测规模 | 8 台 G1 并行约 4 小时；每台调用其远程推理；曾用 24 张 H20 服务 8 台（每条 lane：策略 2 张 + 编排器 1 张）；单次策略调用约 1 秒 | TabTabTab 博客 | 中高；自报但细节具体 |
| 模型组合 | FLUX 3 Action（7B WAM，开放权重）+ Qwen3.5-9B LoRA 编排器；编排器每 16 control ticks（约 0.5 秒）看相机并选择下一个子任务 | TabTabTab 博客 | 中高 |
| 训练成本 | FLUX 训练 128k steps；8×H100 约 21 天（508 小时，约 $6,700 spot）；18.3M frames / 约 667GB 视频；提交 81k checkpoint；最终只用真实演示，sim replay 增益未迁移到真机 | TabTabTab 博客 | 中；自报成本与配置 |
| 子任务提示消融 | 32 任务下：整任务提示 0/100 完成 ColorArrangement，子任务提示 31/100；10 任务下整任务 53/109 vs 子任务 16/99（不同 checkpoint，非严格同条件）；32 任务 FLUX+子任务在 ColorArrangement 达 1.00 | TabTabTab 博客 | 中高；注意 10 任务对照不完全对等 |
| 编排器瓶颈 | 选对下一步 93.7%；早期版本仅 17% 会离开已完成步骤（机器人会保持完成姿态超过一分钟），最终版 90%；策略每 32 步规划约 1 秒，但向评测器报 16 步，使机器人每 0.5 秒重问，FLUX 隔次运行、其余用缓存计划 | TabTabTab 博客 | 中高；重要工程技巧 |
| 抖动与平滑 | 策略指令方向反转率 61–69%，人类遥操 0.3–0.7%；真机仍有约 97% 净运动，因 Unitree 遥操/部署栈有四抽头加权移动平均（0.4,0.3,0.2,0.1）与 IK 平滑；仿真加回平滑后关节加速度从 979–1582 降到 310–489 deg/s² | TabTabTab 博客 + `xr_teleoperate` / `unitree_IL_lerobot` 代码 | 中高；代码可查，官方评测栈仍以实际为准 |
| 评测波动 | 相同 checkpoint/场景重复运行约 17% 场景成功/失败翻转；需要约 100 episodes 的冻结基准才能可靠区分约 12 个百分点差异 | TabTabTab 博客 | 中高；统计设计必须考虑 |
| 仿真差距 | 模型视角下真实帧与其同刻仿真回放余弦相似度 0.67，低于两个不同真实 episode 的 0.77；约一半差距来自相机位置 | TabTabTab 博客 | 中；单模型/单任务测量 |
| LLM agent | Agentic LLM 推理/思考时间过长，无法在 180 秒内完成真机任务，被放弃 | TabTabTab 博客 | 中高；定性结论 |
| 低成本基线 | `ezhoureal/lingbot-vla-v2-unibot-lora`：LingBot-VLA 2.0（约 6.3B，Qwen3-VL-4B + action expert MoE），LoRA rank 64（q/v/o），10k steps，单张 RTX 4090，val loss 0.085；约 0.35s/50-step chunk；含 UniBot 提交 wrapper | Hugging Face 模型卡 | 中；需实测复现 |
| 社区失败审计 | `palontologist/unibot-muscle-memory` 首交 `muscle-memory-17t` 为纯本体 17/32 部分完成；32 任务 Brain Router 每任务 3 阶段（approach / grasp&lift / place&release）；审计发现 10 个任务 supervisor 从未触发 close、9 个任务用分位数切阶段导致标签错误、13 个任务后两阶段无视觉；T06 ColorArrangement 7 次长跑 2×100、4×60、1×30 | GitHub `PROGRESS.md`（2026-12-22） | 中高；公开自报，可作负面证据 |
| 公开 live 数据 | 31 条真机飞行记录（frames + telemetry + MCAP + tools）已开源 | Hugging Face `found34-unibot-live-flights` | 中高 |

### 1.3 续航与运行条件

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| G1 电池 | 官方标称约 2 小时；9000mAh 快拆电池；54V 5A 充电 | Unitree G1 官网/支持页 | 中高；具体评测机配置/换电流程未在已读规则中说明 |
| 第三方实测 | 混合使用约 1 小时 49 分，站立约 2 小时 49 分 | 第三方评测（二手来源） | 低–中；仅作量级参考 |
| 执行器热约束 | 社区讨论称连续主动工作约 5–15 分钟后需 10–30 分钟冷却 | 社区来源（二手） | 低；需以真机/官方手册复核 |
| 评测节奏 | 8 台并行约 4 小时；按 32 任务×10 次×最长 180 秒估算，单台累计主动操作时间可达小时级，换电/充电/轮换不可避免 | TabTabTab + 规则推算 | 中；换电细节待核实 |
| 推理能耗 | 头部 8 路并发用 24×H20；若以 8×H100 训 FLUX 约 21 天，算力成本与电力成本必须计入方案可行性 | TabTabTab 博客 | 中；自报成本 |

> **外部数据规则**：规则明确提供官方 33k 演示，但未在已读章节说明是否允许额外外部数据（如 2026-09 Unitree 额外 Dex1 数据、HubEgo-100K、UnifoLM-WLA 预训练权重）。在未确认前，不把外部数据作为主方案前提，只列为 U4 的条件性增强。

---

## 2. 问题形式化

### 2.1 基本对象

- 任务集合 $\mathcal{T}=\{1,\dots,32\}$，每个任务 $\tau$ 的评测场景来自五类泛化 $g\in\{\text{pos},\text{distract},\text{bg},\text{unseen},\text{human}\}$，每类 2 次，共 10 次。
- 一条演示轨迹 $D_i=\{(o_t,a_t)\}_{t=0}^{T_i}$，其中 $o_t=(I^h_L,I^h_R,I^w_L,I^w_R,s_t)$ 为 4 路图像与本体状态（关节、夹爪宽度/命令、末端位姿等），$a_t$ 为动作/动作块。原始演示只有任务标签，没有步骤标签。
- 单任务时间预算 $T_{\max}=180$ 秒；一次运行的成功收益为 $y\in\{0,1\}$，步骤分为 $r_{\text{step}}\in[0,100]$（细则待补）。
- 策略 $\pi_\theta(a_{t:t+K-1}\mid o_{\le t}, c_t)$ 输出长度为 $K$ 的动作块；$c_t$ 为任务/子任务上下文。

### 2.2 D-SKILL 分段与共享技能

对每类任务演示做事件分段：

$$
\mathcal{S}(D_i)=\{(l_{ik},r_{ik},s_{ik})\}_{k=1}^{K_i},\qquad s_{ik}\in\mathcal{V}
$$

其中 $l,r$ 为片段起止，$\mathcal{V}$ 为跨 32 任务共享技能词表（初始种子如 reach、grasp、lift、transport、place、release、turn、insert、pour、fold，可由聚类与 VLM 约束标注扩展）。分段器使用可观测事件特征：

- 夹爪命令/宽度变化与 stall（闭合、持续夹持、释放）；
- 末端速度/高度/姿态变化、抬升事件；
- 双臂协调/物体位移代理（光流或分割变化）；
- 接触代理（夹爪宽度与命令差、位置误差、参考电流若可得）。

对新演示或在线观测，边界检测器给出候选边界；分类器将其映射到 $\mathcal{V}$。目标是在 held-out 演示上最大化边界 F1 与片段标签一致性。

### 2.3 进度 critic 与终止

对当前子任务 $s$，进度 critic 输出

$$
p_t = P_\phi(\text{子任务 }s\text{ 已完成}\mid o_{\le t}, s)\in[0,1]
$$

完成判定为 $\hat{y}_t=\mathbb{1}[p_t\ge \eta_s]$，并以连续多帧确认避免抖动。其监督来自 D-SKILL 片段边界（片段末端为正，起始/中段为负），在 held-out 任务上以 ECE 与完成时刻误差评估。下游使用方式：

- 作为编排器/策略的子任务切换信号（「何时换」），而非只做「下一步选什么」；
- 作为运行时时间预算估计与安全收尾依据。

### 2.4 运行时约束与目标

在线时刻 $t$ 的剩余时间为 $B_t=180-t$。运行时观测延迟历史 $\hat{\ell}$、动作块缓存年龄 $a_{\text{cache}}$、场景变化分数 $d_{\text{scene}}$（检测人为干扰/物体被移动）。优化目标可写为

$$
\max_{\pi,\text{exec}} \; \mathbb{E}\left[\sum_{\tau=1}^{32}\frac{1}{10}\sum_{j=1}^{10}\Big(y_{\tau j}+\lambda\, r_{\text{step},\tau j}\Big)\right]
\quad \text{s.t.}\quad t_{\text{episode}}\le 180,\; \ell_{p95}\le L_{\text{SLA}},\; \text{单通才系统}.
$$

其中 $\lambda$ 由排行榜「先成功率、后步骤分」的字典序近似为小权重；$L_{\text{SLA}}$ 由自托管服务与官方调用超时决定（目标 P95 端到端约 1 秒级，需按实测调整）。

### 2.5 时间预算估计

对当前子任务 $s$ 与进度 $p_t$，用历史片段时长分布估计剩余时间：

$$
\hat{T}_{\text{rem}}(t)=\big(1-p_t\big)\,\hat{\mu}_{s}+\hat{\sigma}_{s}
$$

若 $B_t<\hat{T}_{\text{rem}}(t)+m_{\text{safe}}$，ENDURE 触发：切换到「可完成的最后子步骤/安全收尾」、降低重规划频率或启用更快动作块；若 $d_{\text{scene}}$ 超过阈值或缓存过期，则立即作废缓存并重规划。

---

## 3. 旗舰架构 PACE-32

```
离线：33k 演示
  └─ D-SKILL：事件分段 → 共享技能词表 → 片段标签 → 进度 critic
         ├─ 训练/提示：子任务条件策略（单一通才底座）
         └─ 评测资产：冻结基准 + 失败分类

在线：观测（4 相机 + 本体）
  └─ ENDURE Executive
        ├─ 编排器/缓存：任务→下一共享技能
        ├─ 策略：子任务提示 → action chunk
        ├─ 进度 critic：p_t / 完成确认 → 切换
        ├─ Deadline Scheduler：剩余时间/延迟/缓存/干扰 → continue|replan|switch|fallback|finalize
        └─ 安全门控：夹爪 stall / 场景突变 / 超时前收尾
  └─ 动作 → 真机或 LEDT 回放
```

### 3.1 D-SKILL 算法步骤

```text
输入：32 任务演示 D（4 相机 + 本体状态 + 动作），可选小规模人工种子词表 V0
1. 预处理：统一 30fps、相机键顺序与分辨率；计算夹爪宽度/命令、
   末端速度/高度、关节速度、图像嵌入（降采样）与物体运动代理。
2. 事件检测：对每条轨迹检测夹爪 close/open/stall、抬升、释放、
   运输起止、接触异常候选边界；合并过短片段（<0.4s），去除抖动边界。
3. 片段切分：在每个候选边界处切分，得到片段集合；记录切分置信度。
4. 跨任务聚类：用片段视觉/运动/状态特征聚类；按 V0 种子对齐，
   形成共享技能词表 V（每个技能可有任务相关别名但共享底层提示模板）。
5. 约束标注：用 VLM 对小批代表片段生成候选标签，限制在 V 内；
   人工抽检高置信片段，纠正系统性错误（尤其接触密集任务）。
6. 训练进度 critic：以片段边界构造正负样本；轻量视觉编码器 +
   本体 MLP/时序头，输出完成概率；做温度校准与多帧确认。
7. 下游打包：为每条演示生成子任务提示序列与进度标签；
   产出冻结的 held-out 分段基准与边界/进度评估脚本。
```

**关键实现约束**：

- 不在 32 个任务上各训一个专家策略；共享词表与单一底座策略是满足「通才模型」约束的核心；
- 对比例/位置/背景/未见物品/人为干扰五轴分别留出 held-out 演示，避免 D-SKILL 只在同分布上自嗨；
- 对 palontologist 暴露的失败模式（分位数切阶段导致 99.9% 标签集中）设置审计：每任务片段时长分布、夹爪事件覆盖率、阶段标签熵必须单独打印。

### 3.2 ENDURE 在线运行时

```text
输入：obs, session_state, model_serving_metrics
状态：当前任务 τ、当前技能 s、进度 p、剩余时间 B=180-t、
      缓存动作计划 C（age, chunk_len, 场景快照）、延迟历史
1. 场景变化检测：
   用低维图像嵌入/物体区域变化比较当前帧与缓存快照；
   若 d_scene > θ_scene（疑似人为干扰/物体被移动）→ 清空缓存，置 replan。
2. 子任务选择：
   若尚无技能或 p ≥ η_s 连续 m 帧已确认完成 → 调编排器选下一个技能；
   否则保持当前技能。编排器可每 h 个 control ticks 调用一次，
   其余请求复用当前技能/缓存计划。
3. 策略请求：
   按技能提示生成动作块；若模型一次规划 K 步而评测器期望较小 chunk，
   可向评测器只暴露 h<K 步并在内部缓存 K 步计划，
   仅在缓存未过期且无场景变化时复用（模拟头部 16/32 步技巧）。
4. Deadline 调度：
   计算 T_rem_hat = (1-p)*mu_s + sigma_s；
   若 B < T_rem_hat + m_safe：
     若任务有可独立得分的后续子步骤，切换到最短/最高价值步骤；
     否则进入 finalize（完成当前抓取/放置/释放并安全停止）；
   若预测延迟 p95 > L_SLA 或连续调用超时 → 降低重规划频率/
     启用更快缓存/备用轻量策略（若规则允许且仍为同一系统）。
5. 动作与安全门控：
   输出动作 chunk；监测夹爪命令-宽度差与位置误差，
   检测到 stall（夹住/卡住）时有限次微调/重试，超限则进入下一阶段或结束。
6. 记录：每步动作、p、缓存命中、重规划原因、延迟、
   预估剩余时间、实际结果，用于回放与失败分类。
```

### 3.3 接口与测试清单（LEDT）

以下清单基于官方模板与公开 README，提交前以最新仓库版本为准：

- 模型类：`metadata`（观测/动作空间、图像 resize、temporal stacking、chunk length 等）、`get_action(obs)`、`reset()`；
- 观测键：`head_stereo_left/right`、`wrist_left/right` 相机与关节/末端/夹爪状态；确认键名、顺序、单位与归一化；
- 服务：连续端口起服（公开信息为从 8765 起，具体以模板为准）；共享模型后端、每 session 隔离状态；msgpack 编解码；
- 并发：N 路同时请求、独立 reset、不串状态；超时/重试/健康检查；
- 代码契约：输入 dtype/shape、NULL/缺帧处理、动作裁剪、异常不崩溃；
- 回放：本地录制观测 → 请求 → 记录动作与延迟；8 路并发 4 小时 soak；
- 可信度：记录延迟分布、动作规律性/抖动指标与异常原因，不能通过刷异常请求规避评测。

---

## 4. 创新点卡片（详细版）

### U1 D-SKILL（P0，旗舰）

- **要解决的问题**：整任务提示在 32 任务下退化；步骤切换和终止判定是公开瓶颈；已有分段存在错误标签。
- **可证伪假设**：自动事件分段 + 共享技能词表 + 进度 critic，能比整任务提示/人工粗分段显著提高下游任务步骤分与完成率。
- **实验**：同一底座、同一训练预算下比较 B1 整任务提示、B2 人工固定子任务脚本、B3 D-SKILL 提示、B4 D-SKILL + 进度 critic。
- **成功门槛**：held-out 边界 F1 ≥0.80；片段标签审计通过；下游在固定基准上步骤分提升 ≥3 分或完成率提升 ≥3 个百分点，且不显著增加延迟。
- **失败回退**：保留人工种子词表与规则分段；只把 D-SKILL 用作数据审计工具。

### U2 ENDURE（P0）

- **要解决的问题**：180 秒超时、8 路并发延迟、步骤切换/缓存过期、无效绕路。
- **可证伪假设**：显式时间预算+进度估计+场景变化缓存失效，可降低超时率并提高步骤分，同时保持/提升成功率。
- **实验**：固定策略下开/关 ENDURE；压测 8 路 4h；注入人为干扰与延迟抖动；A/B 缓存策略。
- **成功门槛**：超时率下降 ≥30%；P95 ≤1.2s 或满足官方预算；8 路无状态串扰/崩溃；成功率不降。
- **风险**：过早 finalize 丢步骤分；缓存遇到人为干扰会错；保守调度可能降低探索。

### U3 RETRO（P1）

- **机制**：基于 D-SKILL 片段的检索记忆，为当前观测检索最近/最相似片段，提供子目标、下一步技能建议或失败恢复候选；仅作为提示/重排/回退，不做低层动作硬混合。
- **评估**：top-k 技能纯度、OOD 检索校准、步骤分增益、额外延迟 <50ms。
- **风险与门禁**：OOD 检索自信错误；若检索在 held-out 五轴上无稳定增益或延迟超预算，则不进主路径。

### U4 AXIS（P1）

- **机制**：按五类泛化轴审计演示覆盖，生成定向增广（背景替换、干扰物、颜色/材质/形状扰动、手部遮挡/移动模拟），对缺口任务重采样；不改变评测协议。
- **评估**：分轴成功率、每轴覆盖率、合成伪影检测；与标准训练同预算对比。
- **风险与门禁**：物理不真实的增广可能伤接触任务；先只做视觉增广，接触类增广需真机小样本验证。

### U5 LEDT（P0 先决设施）

- **机制**：本地评测数字孪生 + 接口契约测试 + 冻结回放基准 + 8 路并发压测；把「服务/配置错误」与「模型错误」分离。
- **评估**：契约测试通过率、回放-真机排序相关性、配置错误拦截率、8 路稳定性。
- **风险**：代理指标偏差；需持续用真机 slot 校准。

### U6 CONTACT（P2）

- **机制**：任务无关的接触/夹爪 stall/抬升/滑移监测与释放门控，覆盖 Unlock、PlugInEthernet、SyringeWaterTransfer、ZipUp、PickOutBatteries 等接触密集任务。
- **评估**：接触任务成功率、stall 恢复率、误触发率；全系统仍为单一通才模型+通用运行时。
- **风险与门禁**：G1 无直接力/触觉；需先确认规则接受「通用反射层」；若只能靠任务硬编码则放弃。

---

## 5. 实验设计与门禁

### 5.1 基线与消融

| 编号 | 系统 | 目的 |
|---|---|---|
| B0 | 公开低成本基线（LingBot-VLA LoRA / 可达底座） | 建立可复现基线 |
| B1 | 整任务提示 | 验证指令粒度瓶颈 |
| B2 | 人工/规则固定子任务脚本 | 上界参考与无自动分段对照 |
| B3 | D-SKILL 子任务提示（无进度 critic） | 验证自动分段/共享词表价值 |
| B4 | B3 + 进度 critic | 验证「何时切换」价值 |
| B5 | B4 + ENDURE | 验证时间预算/缓存/并发价值 |
| B6 | B5 + RETRO / AXIS / CONTACT（按失败分类逐个加） | 增益模块消融 |

### 5.2 指标

- **离线**：边界 F1/精度/召回、片段标签一致率、跨任务聚类 NMI/纯度、下一步子任务准确率、进度 ECE/Brier、预计完成时刻误差、每任务事件覆盖率。
- **在线**：平均成功率、平均步骤分、超时率、任务完成时间、时间-进度曲线下面积、重规划次数、缓存命中率、P50/P95/P99 延迟、动作方向反转率/急动度、invalid action 率。
- **系统**：8 路并发 4h 掉线率、超时错误率、session 状态串扰、内存/显存增长、重启恢复。
- **统计**：按 TabTabTab 的 17% flip rate 教训，冻结基准至少 ~100 episodes/配置；配对同场景/多种子；报告置信区间，不用单次跑分下结论。

### 5.3 分阶段 Go/No-Go

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G0 | LEDT 契约与回放 | 官方模板契约测试全过；8 路 4h 稳定；配置错误可拦截 | 先修基础设施，不训模型 |
| G1 | D-SKILL 离线 | held-out 边界 F1 ≥0.80；5 个代表任务进度 ECE 达标；标签审计无系统性错误 | 回退人工词表/规则分段 |
| G2 | 回放/仿真/小样本 | 相对 B1/B2 步骤分 +3 或完成率 +3pp；超时率下降 | 分析失败分类，缩到 5 任务迭代 |
| G3 | 单任务真机 slot | 至少 2 个代表任务（如 HangCup + ColorArrangement/Unlock）复现方向正确；无工程致命 bug | 不放行全量 |
| G4 | 32 任务评测 | 成功率/步骤分相对基线提升且无超时/稳定性回归；消融可解释 | 只提交已验证版本，保留回退 |

---

## 6. 路线图与算力档位

### 6.1 12 周路线图（可按赛程压缩）

| 阶段 | 周 | 任务 | 产物 |
|---|---|---|---|
| P0 | W1–2 | 规则/任务 wiki/模板审计；跑通官方接口；复现低成本基线；搭 LEDT 最小闭环 | 契约测试、回放基准、基线分数 |
| P1 | W3–5 | D-SKILL 事件分段原型（先 5 任务：HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）；审计片段；训练进度 critic | 分段数据、词表、critic、G1 报告 |
| P2 | W6–8 | 子任务提示/策略适配；ENDURE 调度、缓存与 8 路压测；A/B 固定检查点 | B3/B4/B5 对比结果 |
| P3 | W9–10 | 按失败分类决定 RETRO/AXIS/CONTACT；真机单任务 slot 校准 | 选中的增益模块与真机报告 |
| P4 | W11–12 | 全量 32 任务评测、消融、稳定性复测、提交包与回退清单 | 最终提交与复现报告 |

### 6.2 算力与「算力续航」

- **低算力档（推荐先做）**：1–8 张 4090/H20；用于 LoRA 微调、片段编码器、进度 critic、LEDT 并发；重点验证 U1/U2/U5。
- **中算力档**：8×H100 级别才考虑 WAM 全量训练（参考 TabTabTab 21 天/$6.7k）；必须先有离线/回放证据再投入。
- **能耗记录**：每次训练/评测记录 GPU 小时与峰值显存；把推理延迟、并发数与单位任务算力成本纳入「续航」指标，避免只追模型规模。

---

## 7. 风险登记

| 风险 | 概率/影响 | 触发信号 | 缓解 |
|---|---|---|---|
| D-SKILL 边界标签在接触密集任务上不可靠 | 中/高 | 5 任务 F1 <0.75；片段时长/标签熵异常 | 事件阈值按任务校准；仅对高置信段用自动标签；回退人工词表 |
| 进度 critic 过/欠切换 | 中/高 | 完成前切换率或完成后 stall 率高；步骤分低 | 多帧确认、温度校准、按任务设定 η_s 下限/上限；用回放调参 |
| 真机评测波动淹没增益 | 高/中 | 同检查点翻转率约 17%；小样本 CI 过宽 | 冻结基准、配对场景、~100 episodes、预注册阈值；不因单次好运冒进 |
| 缓存被干扰/场景变化污染 | 中/高 | 人为干扰轴成功率掉；场景变化分数上升 | 场景嵌入变化检测 + 缓存立即失效；保守时直接重规划 |
| 接口/服务 bug 造成假 0% | 中/高 | 本地成功、远程失败；动作/相机不匹配 | LEDT 契约测试 + 8 路 soak + 提交前 dry-run |
| 过度保守 finalize 丢步骤分 | 中/中 | 超时少但步骤分下降 | 用步骤分-超时联合目标调阈值；保留探索预算 |
| 规则不接受多组件/外部数据 | 低–中/高 | 官方答复或审核拒绝 | 以单一通才策略为核心；外部数据仅作可选实验；提前向官方确认 |
| 物理续航/热限制影响长测 | 中/中 | 单台 4h 评测中出现降频/掉电/夹爪异常 | 缩短单次空闲/无效动作；监控温度/电量（若接口可见）；准备轮换与冷却计划 |
| 算力成本失控 | 中/中 | 单次训练超过预算仍无离线增益 | 门槛制：G1/G2 未过不跑大训练；优先 LoRA/小模型/缓存 |

---

## 8. 未决问题（下轮补齐）

1. **官方步骤分细则**：每任务 100 分如何拆分？是否存在可独立得分的中间步骤？需读全任务介绍 wiki 与挑战页。
2. **完整榜单与头部方法**：4–10 名是谁？头部是否已自动分段/共享子任务？需登录态/公开技术报告核实。
3. **接口精确字段**：相机键、状态维度、单位、归一化、动作 chunk 语义、端口与超时、metadata 字段；以最新 `unibot_submission` 为准。
4. **规则边界**：外部数据/预训练权重是否允许；通用底座 + 通用编排器 + 通用反射层是否算「单一模型」；多进程/多服务如何计。
5. **评测运行时序**：换电/充电/复位耗时是否计入 180 秒；人为干扰的具体触发方式；任务失败判定与允许重试次数。
6. **物理续航与热数据**：G1 实测电池/热节流/夹爪故障率；官方是否允许模型读取电量/温度并影响策略。

---

## 9. 参考来源

1. 赛事主页：https://unibot.unitree.com/index.html
2. 挑战页（32 任务）：https://unibot.unitree.com/challenges.html
3. 排行榜：https://unibot.unitree.com/leaderboard.html
4. 参赛手册中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. 参赛手册英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. UniBot-V1 任务介绍 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
7. 官方提交模板：https://github.com/unitreerobotics/unibot_submission
8. 数据集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
9. 示例任务数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
10. TabTabTab 参赛复盘：https://tabtabtab.ai/blog/unibot-challenge
11. palontologist 实践与审计：https://github.com/palontologist/unibot-muscle-memory
12. palontologist 公开真机数据：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
13. LingBot-VLA UniBot LoRA 基线：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora
14. Unitree G1 产品页：https://www.unitree.com/g1
15. Unitree G1 开发者支持：https://support.unitree.com/home/en/G1_developer
16. Unitree 遥操作平滑实现：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py
17. Unitree 真机策略运行栈：https://github.com/unitreerobotics/unitree_IL_lerobot
18. MolmoAct：https://github.com/allenai/molmoact
19. WALL-OSS：https://github.com/X-Square-Robot/wall-oss
20. DreamZero：https://dreamzero0.github.io/

## 10. 新产物：Tool Call / End-Effector Pose / Concurrent Inference 实物卡

### 10.1 问题形式化扩展

#### 10.1.1 技能函数契约

每个共享技能 \(v \in \mathcal{V}\) 对应一个函数契约：

$$
\text{SkillFunc}(v) = (\text{name}_v,\; \mathcal{I}_v,\; \mathcal{O}_v,\; T^{\max}_v,\; \mathcal{P}_v)
$$

其中：
- \(\text{name}_v\)：技能名称（如 `grasp_lift`）
- \(\mathcal{I}_v = (o_{\text{init}}, g_{\text{pose}})\)：输入，初始末端位姿 \(o_{\text{init}}\) 与目标抓取位姿 \(g_{\text{pose}} \in SE(3)\)
- \(\mathcal{O}_v = (s_{\text{grasp}}, s_{\text{release}})\)：输出，夹爪闭合状态与释放状态的标志位
- \(T^{\max}_v\)：最大可接受时长（秒），由 D-SKILL 片段时长分布的 p95 估计
- \(\mathcal{P}_v\)：前置条件，如「夹爪当前张开」、「当前高度在 \(h \pm \delta\)」等

在编排器输出时强制使用 JSON 函数调用格式：

```json
{
  "name": "grasp_lift",
  "arguments": {
    "target_pose": [x, y, z, roll, pitch, yaw],
    "max_duration": 8.0
  }
}
```

运行时工具调用成功标记为 \(\mathbb{1}[\text{pose_residual} < \theta_{\text{pose}} \land \text{time} < T^{\max}_v]\)。

#### 10.1.2 末端位姿反射

对当前 skill chunk \(k\) 的最后一帧，使用正向运动学从本体关节状态 \(s_t\) 计算末端位姿 \(p_t = \text{FK}(s_t)\)。与目标位姿 \(g_k\) 比较：

$$
\Delta p_k = \| p_t - g_k \|_{SE(3)} = \sqrt{ \|\mathbf{p}_t - \mathbf{p}_g\|^2 + \lambda_{\text{rot}} \cdot \arccos^2(|\mathbf{R}_t \cdot \mathbf{R}_g^\top|) }
$$

若 \(\Delta p_k > \theta_k\)（任务自适应阈值），则触发反射事件 \(r_k = \text{true}\)，原因分类：
- ** overshoot**：位姿超前，加速减速平滑
- ** undershoot**：位姿滞后，重试或切换至相邻skill
- ** drift**：累计偏差超过阈值，请求编排器重规划

#### 10.1.3 并行技能假设管理

在运行时 \(t\)，为当前子任务 \(s\) 维持 \(K\) 个并行假设 \(H_{t}^{1:K}\)。每个假设独立观测、决策和执行：

- 假设 \(k\) 的状态：\((\pi_k, p_t^{(k)}, a_t^{(k)}, \text{cache}_k, \text{age}_k)\)
- 假设融合：\(p_t^{\text{fused}} = \text{softmax}_k(w_k \cdot p_t^{(k)})\)，权重 \(w_k \propto \exp(-\text{age}_k / \tau)\)
- Any-time 输出：在截止时间 \(B_t\) 前，输出置信度最高的假设的当前动作块；若无假设达标，输出「安全收尾」动作。

### 10.2 算法伪码：集成的 ENDURE + I1–I3

```text
输入：当前观测 obs_t, 当前子任务 s, K 并行假设, 技能函数词典 SkillFuncDict
状态：当前假设集 {H_t^k}_{k=1}^K, 每个假设的进度 p_t^{(k)}, pose残差 Δp^{(k)}

1. // Tool call 输出（I1）
   func_output = Encoder(obs_t, s) → JSON {name, arguments}
   校验：若 func_output.name ∉ SkillFuncDict → 置为 'noop'，返回上一动作块

2. // Pose-Reflect 校验（I2）
   forall k ∈ {1..K} 并行：
     p_k = FK(joint_state_from_obs(obs_t))
     Δp_k = SE3_dist(p_k, func_output.arguments.target_pose)
     if Δp_k > θ_{func_output.name}:
       reflection_k = true; reason_k = classify(Δp_k)
     else:
       reflection_k = false

3. // 假设更新与融合（I3）
   forall k:
     if reflection_k:
       // 当前假设失败，基于残差决定重试/切换
       if reason_k == "overshoot": age_k += 1; w_k *= 0.9
       elif reason_k == "undershoot": 
         if age_k < max_retries: 重试当前技能；else: 标记假设淘汰
       elif reason_k == "drift": 标记假设淘汰
     else:
       // 进度 critic 更新
       p_t^{(k)} = ProgressCritic(obs_t, s)
       age_k = 0; w_k = 1.0 (重置权重)

   w_k ← exp(-age_k/τ) / Σ_j exp(-age_j/τ)  // 融合权重

4. // Any-time 输出决策
   if Σ_k w_k · 𝟙[p_t^{(k)} ≥ η_s] > 0:
     // 至少有一个假设认为当前子任务完成
     选择置信度最高的已完成假设 k* → 输出生动作块 a_t = a_t^{k*}
   else:
     // 无假设完成，进入 deadline scheduler（ENDURE）
     计算 T_rem_hat = (1 - p_t^{fused})·μ_s + σ_s
     若 B_t < T_rem_hat + m_safe: finalize / 安全收尾
     否则: 继续当前 chunk

5. // 动作输出与安全门控
   输出 a_t；监测夹爪 stall / pose drift；若连续 m 帧 reflection 触发 → 请求编排器重规划
```

### 10.3 实验设计：I1–I3 原型验证矩阵

| 编号 | 组合 | 目的 | 指标 |
|---|---|---|---|
| I0 | B4 (D-SKILL+progress critic) | 基线 | 边界 F1、ECE、成功率、步骤分 |
| I1 | B4 + ToolCall-Skill 输出格式 | 验证函数契约可执行性 | 函数调用正确率、Pose 误差 |
| I2 | B4 + Pose-Reflect 校验 | 验证物理反射回路 | Pose残差 p95、反射触发后成功率恢复、额外延迟 |
| I3 | B4 + Concurrent-Skill (K=3) | 验证并行假设 any-time 保证 | P95 延迟、并行覆盖率、相对成功率提升 |
| I12 | I1 + I2 | 工具+反射联合 | 同上，检查契约是否降低反射误触发 |
| I13 | I1 + I3 | 工具+并行联合 | 同上，检查函数契约是否缩短 any-time 收尾 |
| I23 | I2 + I3 | 反射+并行联合 | 同上，检查 pose 校验是否提高并行假设质量 |
| I123 | I1 + I2 + I3 | 完整集成 | 目标：成功率 ≥ 基线 + 5pp，步骤分 + 5，P95 ≤ 1.2s |

> **验证路线图**：
> 1. 在公开 33k 演示的 5 任务原型（HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）上分别跑 I0–I123；
> 2. 量化每个指标的分布；通过 Go/No-Go 门禁（见下文）决定哪些进入旗舰 PACE-32；
> 3. 保留可复用的资产：SkillFuncDict、pose阈值库、并行假设管理器代码，供后续全量 32 任务评测使用。

### 10.4 Go/No-Go 门禁（针对 I1–I3）

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G5 | ToolCall-Skill 契约 | 函数调用正确率 ≥ 95%；5 任务上 Pose 误差 p95 < 解析度阈值（抓取 50mm，置位 30deg） | 回退到纯文本自然语言提示 |
| G6 | Pose-Reflect 校验 | Pose残差 p95 < 任务自适应阈值；反射触发后任务成功率不低于 80% 的情况下保持；额外延迟 < 20ms/步 | 移除 pose 校验，仅依赖策略提示 |
| G7 | Concurrent-Skill any-time | 8路并发 4h 压测中 P95 ≤ 1.2s；任务覆盖率（至少 1 个假设在截止前完成） ≥ 70%；相对 B4 成功率提升 ≥ 2pp | K 缩减至 2，或回退到单假设线性调度 |

> **合规提醒**：三者均在单通才底座下实现，不额外训练 7B/32B 底座；ToolCall 仅通过提示工程强制函数格式；Pose-Reflect 使用已有正向运动学库（Unitree IK 已开源）；Concurrent-Skill 通过状态机复用相同观测，不增加推理轮次。

> **资产产出**：
> - `SkillFuncDict.json`：跨 32 任务的技能函数契约词典
> - `pose_thresholds.json`：任务自适应的 SE(3) 距离阈值
> - `concurrent_hypothesis_manager.py`：并行假设状态机实现
> - `integrated_endure_pseudo.py`：伪码中的集成 ENDURE + I1–I3 实现
> - `i123_experiment_matrix.md`：实验设计与门禁报告