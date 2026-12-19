<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：最优控制、阻抗控制、长期记忆）

> 灵感驱动研究循环 · **I-21 LIMO-VLA**（状态文件继承 I-20；用户模板记第 1 轮，按「优先深化与修剪、不推倒重来」记为第 5 轮）· 目标赛事：**Unitree UniBot World Challenge**（G1 人形 / 32 项桌面任务 / 五类泛化 / 单模型通才 / 远程 API）· **检索日期：2026-12-19**

## 0. 本轮思考过程：先核实事实，再让三个词拼成一条路线

### 0.1 赛事与接口事实复核（2026-12-19）

- **榜单**：第一名 MolmoAct/DexHacker 成功率 29.7%、步分 39.0；其后 WALLOSS/Generalist Robotics 28.5%/38.9、DreamZero/World Model Lab 27.9%/37.9、spirit/VLAGO 25.9%/34.4、DM 23.5%/31.7、PI/RoboReasoner 22.8%/30.6、GigaBrain/xembody 22.6%/29.5、gr00t/Humanoid Dynamics 20.5%/28.1 [R2]。**榜首不到 30%**，但步分普遍高于成功率约 9–10 分：大量运行只完成了部分子目标 [R2,R3]。
- **任务与评分**：32 项桌面任务、每题 2–5 个计分子目标（20/25/30/40/50 分/步），总步分可由部分完成累积；例如 Unlock 抓锁 30/转钥匙 30/翻金属环 40；FoldTowel 五步各 20；OrganizeTools 四步各 25；拉链/插头/药瓶/注射器等为接触密集任务 [R5]。
- **数据**：HF 集合共 32 个单任务数据集、**33,276 条 episode**、约 **169 小时**、30 fps、480×640 AV1，4 路相机（头部左右双目 `head_stereo_left/right`，卡面标注 rectified；腕部 `wrist_left/right`），均为成功演示，无失败恢复与人为干扰数据 [R5]。
- **评测接口**：策略类暴露 `metadata`/`get_action(obs)`/`reset()`；声明 `obs_delta_indices` 后只传所选键；每调用返回形如 `(T_a, …)` 的动作块，评测端从第 0 步向后**整块依次开环执行**，执行完再调下一次 `get_action` [R4]。`control_space` 为 `joint` 或 `ee` 二选一；动作共享 `left_gripper[1]`、`right_gripper[1]`、`pivot[7]`，再按控制空间返回双臂关节 7+7 或 EE pose 6+6；`meta.token` 每步校验 [R4]。
- **观测清单**：4 路 RGB、双臂关节 7+7、双臂 EE 位姿 6+6（xyz+rpy）、双夹爪开度 1+1、`lower_body[15]`、语言指令；**没有**深度、IMU、力矩/触觉、音频，也不含头部外参/躯干位姿（数据集有 `state_torso/state_d435`，评测不下发）[R4,R5]。`cam_left_high/cam_right_high` 是否等同数据集 rectified 双目、评测流是否校正，**README 未明确**，只能列为待验证假设。
- **部署**：N 台测试机器人对应从 8765 起的连续 N 个端口；多端口可共享后端但必须自行做并发与**按端口状态隔离**；README §6 明示会记录每步 `get_action` 的延迟及其波动、动作统计规律，异常模式可能影响成绩可信度 [R4]。飞书参赛手册（中/英文）需登录，本轮未能读取，涉及 N、每任务运行次数、单模型边界、是否允许跨 run 记忆等条款均为未知 [R12]。
- **人为干扰证据**：`tasks_v2/<slug>/info.json` 的 `generalization` 字段不是抽象声明，而是具体脚本 [R5]：如 Unlock 锁被左移/中途拿走；PlugCharger 抓插头前被移动、插头被拔起；PourOutMedicine 拧开盖子后被拧回去；FoldTowel 叠完被翻开；OrganizeStationery 合上笔盒后被手动打开；ZipUp 拉上拉链后被拉开；PackPhone 手机被上移/外壳移开；ConveyorSorting 可乐/薯片快到相机前被放回传送带起点；StackBowls 叠好第二个后被拿下；StoreEarphones 耳机被前移/右移；RemovePinnedNote 工字钉被移动；ToolboxStorage/OrganizeTools/PickOutBattery/PackBag 等也各有移动。**关键发现：相当一部分干扰不是“抓之前把物体挪走”，而是“你完成一个子目标之后，人把它撤销”。**
- **头部模型**：MolmoAct 2（2026-05-05，动作推理+流匹配）[R6]、Wall-OSS-0.5（4B VLA，离散+流匹配联合训练）[R7]、DreamZero（14B 世界动作模型，视频/动作联合预测）[R8] 代表了强先验、强生成、强想象；但它们在 UniBot 上仍 <30%，说明单靠更强表征/更大模型并不能自动解决**长时子目标状态、人为回退、接触执行**。相关工作：RACE 研究动作块的最优执行时序 [R9]，HERM-VLA 用混合 episodic-recurrent 记忆处理长时任务 [R10]，无传感器导纳/阻抗控制已有成熟理论 [R11]。

### 0.2 三个灵感词 → 三层时间尺度（组合即创新）

| 时间尺度 | 灵感词 | 回答的问题 | 对应模块 |
|---|---|---|---|
| 慢环：episode / event | **长期记忆** | 哪个子目标已经完成？人是不是把它撤销了？上次成功抓取/放置的锚点在哪？ | **TSL-MEM**：任务状态账本 TSL + 事件关键帧记忆 EKM + 回退检测 |
| 中环：chunk 边界（约 2–10 Hz） | **最优控制** | 在当前不确定性和延迟预算下，选哪个候选动作块、先恢复还是继续？ | **CH-MPC**：VLA 先验采样 K 个块 + 潜动力学/进度价值 + 机会约束选择 |
| 快环：chunk 内 / 目标流 | **阻抗控制** | 插拔、拉拉链、拧盖、叠放时如何不硬顶、顺着外力、避免损坏？ | **PAI**：接口可行的位置目标准导纳 + 分阶段软接触原语 + 安全限幅 |

三个词不是三件外挂，而是一条**三层时间尺度控制链**：

> **记忆决定“什么应该成立”，最优控制决定“下一步试什么”，阻抗/导纳决定“怎么接触”。**

两两交点：
- 记忆 × 最优控制：TSL 的计分进度与回退事件直接进入奖励/终端价值；回退时把“恢复”作为候选选项进入优化目标。
- 最优控制 × 阻抗：接触阶段提高接触风险权重、降低速度/目标力，把安全约束写成机会约束或拒绝采样规则。
- 记忆 × 阻抗：把接触异常/外力事件写入 EKM，记录何种接触策略在何种物体上有效，用于校准相位与增益。

### 0.3 对既有 I-19/I-20 的保留与修剪（接口硬约束）

| 既有模块 | 处置 | 理由 |
|---|---|---|
| I-20 GMP-Map 的**深度语义几何基元** | **删除核心地位 / 降为可选** | API 无深度；头部双目是否已校正未确认。最多用双目/SGBM 生成稀疏伪 3D 作为可选先验，不把系统建立在深度上。 |
| I-20 的**可重构机构形态 MPC** | **删除** | API 无夹爪/腕部/轮距重构接口，只有固定 G1 + `pivot[7]`+`lower_body[15]`；形态状态空间是虚构动作。保留“按阶段切换控制参数”的自适应增益。 |
| I-20 的**韵律/情感语音意图** | **删除** | 无音频输入；语言只给任务指令。 |
| I-19 的**IMU 意图推断** | **删除** | 评测 obs 不含 IMU，只有 `lower_body[15]` 本体状态。 |
| I-19 的**RGB 语义场景图** | **保留并轻量化** | 4 路 RGB + 本体状态可构物体/锚点/进度记忆；不依赖深度。 |
| I-20 的**不确定性/变分融合** | **保留为校准思想** | 改为对进度/接触/动力学做集成不确定性与门控。 |
| I-20 的**云端-边缘/共享后端** | **保留** | 与 N 端口共享后端的并发/状态隔离要求直接对应。 |
| **新增** | IP-21.1 TSL-MEM、IP-21.2 RRL、IP-21.3 CH-MPC、IP-21.4 PAI、IP-21.5 ABP | 本轮三词与接口约束的产物。 |

### 0.4 可证伪假设（避免“堆模块”）

- **H1（记忆/回退）**：多数任务的失分包含“已完成子目标被撤销后未恢复”或“长时子目标遗忘”；仅加入 TSL-MEM+RRL 即可提升步分多于成功率，尤其 FoldTowel、ZipUp、PencilCase、ToolboxStorage、StackBowls、OrganizeStationery、ConveyorSorting。
- **H2（块级最优控制）**：单次 VLA 先验 + 价值/动力学重排优于单次 argmax，但只有在离线/仿真标定后才有增益；若潜模型无增益，必须能一键退回 VLA 原始块（零等价）。
- **H3（准阻抗/导纳）**：在无 torque/force 接口下，无法实现真正 1 kHz 力矩阻抗；但“位姿跟踪残差 + 位置误差代理 + 分阶段软原语”足以检测接触/卡阻并在 chunk 边界做慢速让位/重对齐，能改善接触密集任务而不增加危险动作。

## 1. 问题定义：带干扰与部分计分的长时 POMDP

把一次 episode 写成：

- 隐藏状态 \(s_t=(q,\dot q,\text{物体位姿/状态/可供性},\text{接触模式},\text{子目标进度})\)，机器人只能在离散观测 \(o_t\) 上行动；
- 任务语言 \(\ell\) 由评测提供，可解析为子目标 DAG \(\mathcal G_\ell=(\mathcal V,\mathcal E)\)，节点 \(j\) 有权重 \(w_j\)（来自公开评分点先验；解析不到时均匀权重），节点有前置关系与“全部完成后追加奖励”（如“收纳 2 个工具 25 分 / 全部工具 25 分”）；
- 策略每次调用输出块 \(a_{1:T_a}\in\mathbb R^{T_a\times d}\)，评测端开环执行完整块后才给下一帧观测（块内无反馈）；
- 人类干扰是隐藏的动态扰动：移动/移除/旋回/拆开/放回传送带起点，可能使已完成节点从 1 变 0；
- 目标同时最大化任务成功率与步骤分（部分完成给分），并保持接口行为稳定（延迟、无动作离群、无越界）。

由接口得到三个硬限制，后续所有设计都必须正面承认：
1. **块内开环**：不能在块内基于新观测改变动作，只能在 `get_action` 边界反馈；
2. **无力/力矩、无深度、无 IMU、无音频**：接触力只能估计；3D 只能来自 RGB 线索/双目不确定重建/本体位姿；
3. **动作是位置目标**（关节或 EE pose）而非力矩：真正意义上的阻抗控制（Torque-level impedance）不可直接下发，只能做**位置目标层的准导纳/软接触**。

## 2. 形式定义

### 2.1 TSL（Task-State Ledger，任务状态账本）

账本状态
\[
L_t=\{(j,\; b_{t,j},\; \hat q_{t,j},\; w_{t,j},\; \kappa_{t,j},\; r_{t,j})\}_{j=1}^{J}
\]
其中 \(b_{t,j}\in\{0,1\}\) 是子目标 \(j\) 当前是否完成，\(\hat q_{t,j}\in[0,1]\) 是验证器概率，\(\kappa_{t,j}\) 是锚点/最近关键帧索引，\(r_{t,j}\) 是连续重试次数。

**双通道验证**：轻量符号/几何通道 \(z^{\rm sym}_{t,j}\)（夹爪开合、EE 到目标距离、物体是否在容器内、计数/顺序、是否被移动）与视觉/语言通道 \(z^{\rm vlm}_{t,j}\)（关键帧上的小 VLM/分类器判断）。合成概率
\[
\hat q_{t,j}=\sigma\!\left(\alpha\, z^{\rm sym}_{t,j}+\beta\, z^{\rm vlm}_{t,j}+\gamma\right)
\]
**滞回**：仅当连续 \(N_{\rm on}\) 个块 \(\hat q_{t,j}>\theta_{\rm on}\)（如 0.8）才置 1；仅当 \(\hat q_{t,j}<\theta_{\rm off}\)（如 0.4）才置 0。防止单帧遮挡/分类抖动导致账本翻烧饼。

**计分估计**：
\[
\hat S_t=\sum_{j=1}^{J} w_j\, b_{t,j}
\]
若存在层级（“2 个工具 25 / 全部工具 25”），用子集完成谓词 \(b^{\rm all}_t=\prod_{j\in\mathcal A} b_{t,j}\) 累加对应权重。

**回退事件**：
\[
\mathrm{Reg}_t=\sum_j w_j\,\mathbf 1[b_{t-1,j}=1\wedge \hat q_{t,j}<\theta_{\rm reg}]
\;+\;\mathbf 1[\text{几何/视觉撤销线索}]
\]
\(\theta_{\rm reg}\) 可取 0.3；当 \(\mathrm{Reg}_t>\theta_R\) 或任一高权重节点被撤销，触发 RRL 并把该节点改回 `regressed`。

### 2.2 EKM（Event-Keyframe Episodic Memory，事件关键帧情景记忆）

记忆条目：
\[
m_i=\left(k_i,\;\tau_i,\;f_i,\;\mathbf x_i,\;\Sigma_i,\;u_i,\;e_i,\;c_i\right)
\]
\(f_i\) 是头/腕 RGB 的轻量视觉描述子（512 维），\(\mathbf x_i\) 是目标物体/EE 的基座系位姿（由 EE pose + 腕部近景/平面先验估计，带协方差 \(\Sigma_i\)），\(u_i\) 是当时的账本快照，\(e_i\) 是事件类型（`grasp`/`release`/`subgoal_done`/`regress`/`anomaly`/`human_motion`/`contact_high`），\(c_i\) 是置信度。

**写入策略**：事件触发为主（抓取、释放、子目标翻转、检测到大幅场景变化、跟踪残差尖峰、每 \(M\) 块的周期备份），环形缓冲上限 \(N_m=256\) 条，避免把上下文拉成无限长。

**工作记忆**：
\[
h_t=\mathrm{GRU}_\theta(h_{t-1},\;\mathrm{Enc}(o_t),\;\mathrm{Proj}(\ell),\;\mathrm{Proj}(L_t))
\]
**检索**：
\[
q_t=W_q[h_t;\mathrm{Proj}(\ell)],\qquad
\alpha_i=\mathrm{softmax}\!\left(\frac{(W_k f_i)^\top q_t}{\sqrt d}+\lambda_{\rm rec}\tau_i-\lambda_\tau(t-\tau_i)\right)
\]
\[
M_t=\sum_{i\in\mathrm{TopK}(\alpha)}\alpha_i\, W_v m_i
\]
**回退检索**：当节点 \(j\) 回退，取该节点最近一次 \(b_j=1\) 的锚点 \(m_{i^*}\) 与之前成功的抓取/放置位姿，作为恢复先验；这也是“人类把物体挪走/拆开后如何找回原状态”的查询入口。

### 2.3 CH-MPC（记忆条件化的块级滚动最优控制）

VLA 先验给出候选动作块：
\[
\{a^{(k)}_{1:T_a}\}_{k=1}^{K}\sim \pi_\theta(\cdot\mid o_t,\ell,M_t,L_t)
\]
潜动力学/进度价值模型 \(f_\phi\) 在块边界之后的 \(H\)（可大于 \(T_a\)）个决策步上预测潜状态 \(\hat z_{t+j}\)、子目标增量 \(\Delta P_{t+j}\)、接触风险 \(\rho_{t+j}\)。目标函数：
\[
J(a_{1:T_a})=\mathbb E_{f_\phi}\!\left[
\sum_{j=0}^{H-1}\gamma^j\left(
\lambda_P\Delta P_{t+j}+\lambda_S\Delta\hat S_{t+j}
-\lambda_F\rho^{\rm contact}_{t+j}
-\lambda_E\|a_j-a_{j-1}\|^2
\right)
+\gamma^H V_\psi(\hat z_{t+H},L_t)
\right]
\]
约束与稳健性：
\[
\Pr\!\left(\max_{j\le H}\rho^{\rm contact}_{t+j}\le 1\right)\ge 1-\alpha,\qquad
\text{动作/EE/关节限幅、工作空间、速度/加速度界}
\]
用 \(Q\) 个集成模型做风险厌恶：
\[
J^{\rm rob}_k=\frac1Q\sum_q J^{(q)}_k-\kappa\sqrt{\frac1Q\sum_q(J^{(q)}_k-\bar J_k)^2}
\]
选择 \(k^*=\arg\max_k J^{\rm rob}_k\)，或在置信允许时做 1–2 轮 CEM/MPPI 残差细化；若集成方差超阈值或延迟预算不足，**退化为 VLA 先验均值/argmax 块（零等价）**。执行 \(T_a\) 步后在下一 `get_action` 重新规划（滚动时域）；由于评测端块内开环，这就是我们能实现的最高频 MPC。接触阶段可将上述“安全约束”变成显式拒绝：接触候选块中速度过高/力代理超界的直接剔除。

### 2.4 PAI（Position-target Admittance/Impedance，接口可行的准阻抗/导纳）

**必须诚实**：动作是位置目标，块内开环，无关节力矩/力传感，底层内环不可见，因此不能声称实现经典 torque-level impedance。我们实现两层接口可行版本：

1. **块内软接触原语（开环、预计算）**：由阶段 \(g_t\in\{\text{free},\text{approach},\text{contact\_search},\text{insert},\text{pull},\text{pour},\text{release}\}\) 选择轨迹模板：自由段用 minimum-jerk 平滑；接近段降速并留接触前余量；插入段用小幅侧向螺旋/抖动 + 低加速度；抓取用夹爪缓慢渐变；拉/拉拉链用小步目标位移 + 低速度（使位置误差代理可见）；倒水/倾倒用平滑倾斜。所有这些只依赖选中块的参考轨迹与阶段，不在块内闭环。
2. **块边界导纳更新（反馈，约 2–10 Hz，取决于 \(T_a\)）**：设选中块的参考末端轨迹为 \(x_{\rm ref}(t)\)，块边界测得实际末端位姿 \(x_{\rm meas}\)（关节空间则用 FK）与上一块指令终点 \(x^{\rm cmd}_{\rm end}\)。

**接触/力代理**（三源融合、保守使用）：
- 位姿跟踪残差代理：
\[
e_t=x^{\rm cmd}_{\rm end}-x_{\rm meas},\qquad
\hat F^{\rm pos}_t=\mathrm{clip}\!\left(\hat K_e e_t+\hat D_e\dot e_t,\,-F_{\rm cap},\,F_{\rm cap}\right)
\]
\(\hat K_e,\hat D_e\) 由仿真/低速自由空间探测标定，在线只做小步 RLS 修正。
- 若底层关节 PD 参数可离线辨识，可加无传感器广义动量观测器（ETM）：
\[
p=M(q)\dot q,\qquad
r=K_O\!\left[p(t)-\int_0^t\!\left(\hat\tau_{\rm cmd}+C^\top\dot q-G+r\right)du\right],\quad
\dot r=K_O(J^\top F_{\rm ext}-r)
\]
从而 \(\hat F^{\rm mom}=J^{-\top}r\)；若 \(\hat\tau_{\rm cmd}\) 不可靠或辨识误差大，则**不使用该项**（只用位姿残差+视觉线索）。
- 视觉/夹爪线索：腕部光流与 EE 运动不一致、夹爪开度停滞、物体随夹爪移动/脱落、VLM 接触事件，输出接触概率 \(c_t\)。

**离散导纳律**（在任务坐标系按阶段选对角增益；半隐式欧拉）：
\[
v_{n+1}=v_n+\Delta t\,M_d^{-1}\!\left[\hat F^{\rm ext}_n+F^{\rm des}(g_t)-D_d v_n-K_d(x_n-x_{{\rm ref},n})\right]
\]
\[
x^{\rm cmd}_{n+1}=\mathrm{clip}\!\left(x_n+\Delta t\,v_{n+1},\;
x_{{\rm ref},n}\pm \delta_{\rm span},\;\mathcal W\right)
\]
阶段相关增益：
- `free`：各轴高刚度、速度平滑，保持轨迹；
- `contact_search/insert`：侧向刚度高、插入轴刚度低（主动柔顺），\(F^{\rm des}\) 沿插入方向取小值，侧向搜索限制在 2–5 mm；
- `pull/zip`：沿拉出方向限力/限速、横向低刚度，允许小偏差避免别劲；
- `release/retreat`：阻尼主导，快速卸力后安全撤回。

**稳定性**：取 \(M_d\) 小、\(\zeta=D_d/(2\sqrt{K_d M_d})\ge 0.7\)，并保证离散更新满足 \(\Delta t\,K_d/D_d<2\)（一阶准静态极限）与速度/位移硬限幅；导纳输出始终经过工作空间/速度/加速度安全滤波。若力代理置信度低或估计溢出，回退到“阶段软原语 + 低速”，不执行激进力跟踪。

**人因让位**：若 \(\|\hat F^{\rm pos}\|\) 突增且方向与任务期望不相关，或视觉检测到人手/场景大幅变位，进入 `yield`：阻尼主导、零目标力、低速保持/退让；事件写入 EKM；下一块依据账本回退情况转 RRL 或重新规划。目标是**不与人对抗**。

### 2.5 RRL（Regression-triggered Recovery Library）与保留部分分

当 TSL 检测到回退或连续失败，RRL 从记忆锚点取回目标物体/容器的历史位姿，选择恢复原语：
- `re-grasp`（带锚点先验的重新抓取）、`re-open`（重新打开盖子/拉链/袋口）、`re-place/re-stack`、`re-orient`、`re-zip`、`re-pull`、`re-insert`、`re-approach`；
- 若库原语置信不足，则以“恢复指令+历史关键帧”条件化 VLA 生成恢复块；
- 每个节点最多 \(R_j\)（如 2）次恢复尝试，失败后按计分权重选择“保已完成项、转向可完成项”或安全停止，避免为了救一个子目标把已得步骤分弄丢；这与部分计分目标一致。

## 3. 算法循环（高层伪代码）

```python
# 每次 get_action（块边界）触发一次；所有慢操作异步/事件触发，避免延迟尖刺
def get_action(obs):
    o = encode_obs_fast(obs)                 # 4 RGB + 本体状态 + 语言
    TSL.update_fast(o)                       # 滞回更新/回退初筛
    EKM.maybe_write_event(o, TSL)            # 抓取/释放/回退/异常
    ctx = EKM.retrieve(o, TSL)               # 返回锚点/最近成功位姿/上下文
    if TSL.has_regression_or_stuck():
        chunk = RRL.recover(o, ctx, TSL)     # 若恢复不可行→回退 VLA
    else:
        cands = VLA.propose(o, ctx, TSL, K)  # K 个候选块（批量/残差采样）
        chunk = CH_MPC.select(cands, o, TSL, ctx)  # 稳健目标+约束；超时/高不确定→先验块
    chunk = PAI.shape(chunk, obs, TSL, ctx)  # 阶段软原语 + 块边界导纳修正
    PAI.safety_filter(chunk)                 # 位姿/速度/工作空间/自碰近似检查
    return pack_with_token(chunk)
```

调度约束：大 VLM 校验、关键帧描述、回退长推理全部放**异步工作线程/缓存**，主路径只做小头推理与查表；`reset()` 清空 h、EKM、TSL、PAI 虚拟状态；不带跨端口共享的 episode 状态。

## 4. 复杂度与延迟预算（主路径）

| 组件 | 频率 | 复杂度/预算 | 备注 |
|---|---|---|---|
| 观测编码 + 账本快更新 | 每块 | O(状态维+图像轻量编码)，<3 ms | 规则/几何+小分类头 |
| EKM 检索/写入 | 每块/事件 | O(N_m d)≈256×512，1–2 ms CPU | 上限 256 条 |
| VLA 主前向 | 每块 | 100–150 ms 级（量化/减 view/蒸馏可降） | 瓶颈；按服务器实测调 |
| 候选生成 + 潜动力学/价值 rollout | 每块（可退化） | K×H 小模型，10–25 ms GPU | 若预算不足→K=1 跳过 |
| PAI 相位选择/导纳更新/安全滤波 | 每块 | <1 ms CPU | 块内原语 O(T_a) |
| VLM 校验/关键帧描述 | 事件触发 | 50–150 ms | **异步**，不阻塞返回；超时用旧值 |
| 记忆/状态 | episode | O(1200 帧) 压缩存储 << 1 MB | reset 清零 |

README 未给出硬延迟数字；若评测实际采用更严的 10 Hz/≤100 ms 类预算（既有调研笔记口径，待手册确认），默认降级顺序：关闭 VLM 同步校验 → K 降到 4/1 跳过 CH-MPC → 只保留 PAI+基础 VLA，确保 p95 稳、无动作离群 [R4 §6]。

## 5. 正确性/可行性论证（要点）

- **账本滞回**：<θ_off 才释放、>θ_on 才置位，任何单帧噪声不导致翻转；验证器准确时，子目标状态在 1 个块内反映真实变化（有界检测延迟）。
- **回退恢复**：若人撤销已完成节点且验证器在下一块检出，TSL 立即置 `regressed`，RRL 在 1 次推理周期内被调度；重试次数上限 \(R_j\) 保证有限时间退出，不会无限循环。
- **滚动最优性**：对任意有限候选集，稳健目标 \(J^{\rm rob}\) 取 max，其得分不低于先验采样均值；若潜模型精确且约束满足，即样本集上的有限时域最优；模型不确定时通过集成方差门控退化为 VLA 先验，保证“不会比基线更差”的工程零等价（无法证明真机全局最优，但可验证开关）。
- **导纳稳定/安全**：二阶导纳在 \(M_d,D_d,K_d\succ0\) 时连续稳定；半隐式离散取 \(\zeta\ge0.7\) 且 \(\Delta t K_d/D_d<2\) 并硬限幅，位移/速度有界；使 \(V=\tfrac12\Delta x^\top K_d\Delta x+\tfrac12 v^\top M_d v\) 在无外力时不增。位置误差代理与真实接触力的关系受底层刚度影响，必须用仿真/低速真机标定，不能主张精确测力。
- **局部最优但流程可恢复**：无法保证 32 题均成功；可保证的是每个模块有 kill switch：验证器不可靠→只保留夹爪/几何事件；力代理不可靠→纯相位软原语；潜模型无增益→退回 VLA；任何情况都不破坏接口与安全。

## 6. 本轮最大风险（先行）与缓解

**最大风险：接口只提供“位置目标动作块、块内开环、无力矩/力反馈”，使阻抗控制与高频接触闭环在物理上不可完全实现；如果把位姿误差代理当作可靠力反馈或做激进导纳，可能误判、抖动或与真实接触对抗。** 缓解：
1. 只把力代理用于**接触检测/暂停/退让/重对齐**，不做大增益力伺服；目标力设小且仅在明确接触阶段启用；
2. 采用阶段化软原语+低速+位移/速度/力代理硬上限；接触密集任务先在仿真与低速真机做安全门；
3. 若无法辨别底层控制器或代理不稳定，自动退化到“视觉相位 + 低速位置控制”，绝不启用激进导纳；
4. 把“跨 run 记忆/单模型边界/延迟 SLA”列为未核实项，先申请手册/邮件确认，不依赖未批准能力。

## 7. 与上一轮/头部方案的关系（一句话）

I-20 GMP-VLA 的深度/机构/语音三假设被接口证伪后，本轮不补丁式保留，而是转向**接口可观测、可验证、可增分**的三层闭环：**TSL-MEM/RRL（长期记忆与回退恢复） + CH-MPC（块级滚动最优控制） + PAI（位置目标准阻抗/导纳）**；它可包裹 MolmoAct 2/Wall-OSS-0.5/DreamZero 等任意 VLA 底座，不与其竞争表征容量，而是补上评测中最缺的测试时决策与接触/记忆闭环。

**一句话押注：本轮最值得押注的单点是 IP-21.1 TSL-MEM（评分细则对齐的任务状态账本 × 事件关键帧记忆 × 回退检测）——它只吃现有 4 路 RGB 与本体状态，把人为干扰造成的“已完成子目标被撤销”和长任务遗忘变成可检测、可检索、可重试的状态，直接同时增厚成功率与步骤分；RRL、CH-MPC、PAI 是它的下游放大器与可关闭增益层。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · I-21 LIMO-VLA 完整设计 · 第 5 轮（2026-12-19）

> 目标赛事：**Unitree UniBot World Challenge**（Unitree G1 人形 / 32 项桌面操作任务 / 五类泛化 / 单模型通才 / 远程 API）· 本轮灵感词：**最优控制、阻抗控制、长期记忆** · 检索日期：**2026-12-19**
> 继承关系：状态文件上一版为 I-20 GMP-VLA。本轮因接口事实（无深度、无音频、无 IMU、无可重构机构接口、动作块开环执行、无力/力矩反馈）**删除 I-20 的深度基元核心、形态 MPC、韵律意图、I-19 的 IMU 意图**；保留 RGB 语义场景图、不确定性/校准、共享后端与状态隔离思想；新增 **TSL-MEM / RRL / CH-MPC / PAI / ABP**，收敛为 **I-21 LIMO-VLA**（Long-term memory · Impedance/Admittance · Model-predictive Optimal VLA）。
> 用户模板记“第 1 轮”；按本循环「优先深化与修剪、不推倒重来」的元规则记为第 5 轮 / I-21。

## 0. 结论先行

1. **三者不是三件外挂，而是三层时间尺度**：慢环 **长期记忆**（episode/event：哪个子目标已完成、人是否把它撤销、上次成功锚点）；中环 **最优控制**（chunk 边界：从 VLA 候选块中按进度/接触风险/延迟预算选一个）；内环 **阻抗/导纳**（chunk 内软接触原语 + chunk 边界位置层导纳修正）。口号：**记忆决定“什么应该成立”，最优控制决定“下一步试什么”，阻抗/导纳决定“怎么接触”。**
2. **首要押注：IP-21.1 TSL-MEM（评分细则对齐的任务状态账本 × 事件关键帧记忆 × 回退检测）**。它只吃现有 4 路 RGB 与本体状态，把人为干扰造成的“已完成子目标被撤销”（拧回瓶盖、翻开毛巾、拉开拉链、拿走叠好的碗、重新打开笔盒…）与长任务遗忘变成可检测、可检索、可重试的状态，直接同时增厚成功率与步骤分；其余模块是它的下游放大器与可关闭增益层。
3. **目标**（外部参照：榜首 29.7% 成功率 / 39.0 步分 [R2]；我方基线需用同一 VLA 底座实测，预期 25–30% / 33–39% 量级）：全量 32 任务 **成功率 ≥ 35%、步分 ≥ 47%**；强目标 **40% / 50%+**。接触密集子集成功率 +5 pp 以上，长时/人为干扰任务步分 +8 pp 以上；主路径 `get_action` p95 延迟稳定在 **≤150 ms**（若手册确认更严的 10 Hz/≤100 ms 预算则按 ≤100 ms 设计），无越界/异常动作离群。
4. **诚实边界**：评测端**整块开环执行**动作，且无深度/力/力矩/IMU/音频；因此“阻抗控制”只能实现为**位置目标层的准导纳/软接触**，不能声称 1 kHz 力矩阻抗；“最优控制”只能实现为 **chunk 边界（约 2–10 Hz）的滚动时域候选选择**；跨 run 记忆、单模型边界、延迟 SLA 等手册条款未核实，主方案不依赖它们。

## 1. 事实底座与约束（检索 2026-12-19）

### 1.1 事实卡

| # | 事实 | 来源 |
|---|---|---|
| F1 | 榜首 MolmoAct/DexHacker 29.7% / 39.0；WALLOSS 28.5/38.9；DreamZero 27.9/37.9；VLAGO 25.9/34.4；DM 23.5/31.7；PI 22.8/30.6；GigaBrain 22.6/29.5；gr00t 20.5/28.1。成功率与步骤分分列，榜首 <30% | [R2] 排行榜 |
| F2 | 32 项桌面任务；每任务 2–5 个计分步骤，单步 20–50 分；部分完成可累积得分（如 Unlock 抓锁30/转钥匙30/翻金属环40；FoldTowel 五步各20；OrganizeTools 四步各25） | [R5] 各任务 `info.json` |
| F3 | HF 集合 32 个单任务数据集，共 **33,276 episodes**、约 **169 h**、30 fps、480×640 AV1；4 路相机 `head_stereo_left/right`（rectified）、`wrist_left/right`；全部为成功演示，无失败恢复/人为干扰数据 | [R5] HF collection + 单数据集 info |
| F4 | 评测观测只有 4 路 RGB（`cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`）+ 双臂 `[7]+[7]` + 双臂 EE pose（`gripper_base` 系 `[6]+[6]`）+ 双夹爪 `[1]+[1]` + `lower_body[15]` + 语言；**无深度、IMU、力矩/触觉、音频**；不含 `state_torso/state_d435`/头外参 | [R4] README；[R5] 数据集结构 |
| F5 | `control_space` 为 `joint`/`ee` 二选一；动作含共享 `left/right_gripper[1]`、`pivot[7]`，再按空间返回 `left/right_arm[7]` 或 `left/right_ee_pose_gripper_base[6]`；`action_chunk_size=T_a` 动作块由评测端**从 0 起整块顺序开环执行**后再调 `get_action` | [R4] README §3 |
| F6 | `obs_delta_indices` 控制**发哪些观测键**与时间堆叠（偏移 ≤0 严格递增）；`image_resize` 由评测端缩放；评测原生 480×640；`metadata.token` 握手 + 每步 `meta.token` 双重校验 | [R4] README §2/§3/§4 |
| F7 | 评测在 N 台机器人上并行，端口 8765…8765+N−1 必须全暴露；可单端口单进程或共享推理后端，但共享后端必须做并发与**按端口状态隔离**；`reset()` 清 per-episode 状态 | [R4] README §5 |
| F8 | README 不规定硬延迟数字，但会记录每步 `get_action` 延迟及其波动、动作统计规律，异常模式可能影响成绩可信度 | [R4] README §6 |
| F9 | `generalization` 字段给出具体干扰：如 T10 抓插头前移动/拔起插头；T14 拧开盖后拧回；T16 叠好后翻开；T17 合上笔盒后手动打开；T19 拉上拉链后拉开；T27 叠好第二个后拿下；T29 手机上移/外壳移开；T24 食物快到了被放回传送带起点；T09 胶带移动；T11 抓前动底座/抓后动绿盒；T12 锁左移/拿走；T28 耳机前移/右移；T30 工字钉移动 | [R5] 各任务 `info.json` |
| F10 | 部分任务（如 T13 ArrangeTestTubes、T31 OrganizePencilCase、T32 SyringeWaterTransfer）`info.json` 未列 `generalization` 字段；不能假设它们不会被干扰 | [R5] |
| F11 | 头部模型：MolmoAct 2（动作推理+流匹配，2026-05-05 博客）[R6]；Wall-OSS-0.5（4B VLA，离散+流匹配联合训练，arXiv:2605.30877）[R7]；DreamZero（World Action Model，视频/动作联合预测，arXiv:2602.15922）[R8] | 文献检索 |
| F12 | 飞书参赛手册（中文 `Uz7OdFBcDoqP1dxgH62cHW1CnMh` / 英文 `ZNHIdaGx0oPOlBxNVxkcswqqnnh`）需登录，本轮未能读取；N、每任务运行次数、单模型定义、跨 run 状态、延迟 SLA 等均待确认 | [R12] |

### 1.2 32 项任务与评分点（`info.json` 摘录；用来说明 TSL 子目标 DAG 与干扰类型）

| 任务 | 计分子目标（分） | 接触/长时/人因要点 |
|---|---|---|
| T01 HangCup 挂杯子 | 抓把手 50；挂到杯架 50 | 放置对位 |
| T02 FruitCollection 水果收集 | 水果1入篮 50；水果2入篮 50 | 两物体顺序、容器 |
| T03 PackDoll 装娃娃 | 全部装入 50；摆正袋子 50 | 多物体+容器姿态 |
| T04 FruitSorting 水果分类 | 3 水果依次 30/30/40 | 颜色/类别分类 |
| T05 DisconnectEthernet 拔网线 | 夹住 50；拔出 50 | 接触拉拔、线缆柔性 |
| T06 ColorArrangement 颜色排列 | 红右 30；绿中 30；黄左 40 | 空间顺序 |
| T07 PlacePhotoFrame 摆放相框 | 抓相框 30；开支架 30；摆正 40 | 小构件+姿态 |
| T08 OrganizeBookshelf 整理书架 | 抓书拿起 50；放上 50 | 放置、干扰：抓后移架/书右移 |
| T09 ToolboxStorage 工具箱收纳 | 2 工具 25；全部工具 25；盖盖 25；上锁 25 | 多步累积、锁扣接触 |
| T10 PlugCharger 插插头 | 抓插排 30；抓插头 30；插入 40 | 柔性插排、插入；干扰：拔起 |
| T11 PickOutBattery 挑电池 | 电池1/2/3 各 30/30/40（不许夹带积木） | 精细抓取、干扰后动绿盒 |
| T12 Unlock 开锁 | 抓锁 30；转钥匙 30；翻金属环 40 | 精密接触、干扰移锁/拿走 |
| T13 ArrangeTestTubes 整理试管 | 试管1/2/3 各 30/30/40 | 放置对位、未见类型 |
| T14 PourOutMedicine 倒出药品 | 开瓶盖 50；倒出 50 | 拧盖+倾倒、干扰拧回/移瓶 |
| T15 OrganizeTools 整理工具 | 工具1–4 各 25 | 长时四步、干扰移动 |
| T16 FoldTowel 叠毛巾 | 5 步各 20（摆正/上下折/左折/右折/放旁边） | 长时柔性体、干扰翻开 |
| T17 OrganizeStationery 整理文具 | 5 步各 20（摆正/放3文/盖盒） | 长时、干扰合上后打开 |
| T18 PackBag 收拾书包 | 4 步各 25（抓盒/抓包/入包/拉链） | 长时+拉链接触 |
| T19 ZipUp 拉上拉链 | 摆正 50；拉拉链 50 | 拉链接触、干扰拉开 |
| T20 PaperCupStacking 纸杯堆叠 | 杯1/2/3 各 30/30/40 | 精细叠放、干扰移动 |
| T21 ArrangePlates 餐盘排列 | 盘1/2/3 各 30/30/40 | 顺序+架子定位 |
| T22 SpellRobot 字母拼写 | 抓板 25；放 b/o/t 各 25 | 多步+未见颜色 |
| T23 StorePaddle 球拍收纳 | 球拍入套 50；拉链 50 | 套入口+拉链 |
| T24 ConveyorSorting 传送带分拣 | 抓食品 50；按类放架 50 | 动态目标、干扰重置物体 |
| T25 StoreCups 整理纸杯 | 杯1/2/3 各 30/30/40 | 干扰移杯/挪底座 |
| T26 PlugInEthernet 插网线 | 抓线 30；扶住网口 30；插入 40 | 线缆+网口对位 |
| T27 StackBowls 碗具堆叠 | 碗1/2/3 各 30/30/40 | 叠放稳定性、干扰拿走碗 |
| T28 StoreEarphones 装耳机 | 4 步各 25（抓舱/左/右/盖+收纳） | 精密多步、干扰移耳机 |
| T29 PackPhone 装手机 | 托盘 30；手机 30；盖盒 40 | 多步对位、干扰移手机/外壳 |
| T30 RemovePinnedNote 移除工字钉 | 拔出全部钉并收纳 50；便签收纳 50 | 细长工具+图钉接触 |
| T31 OrganizePencilCase 整理文具袋 | 拉开 30；装所有文具 30；拉上 40 | 开/关拉链+多物体 |
| T32 SyringeWaterTransfer 针管移液 | 吸取 50；注入 50 | 液体/活塞操作，无直接力反馈 |

> 依据：`https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07`（2026-12-19 逐个抓取 32 项）。T01–T08 与 T12 的 slug/评分摘要在前序核实中取得；其余逐项抓取。表中“长时/接触”为本研究分类，不影响官方评分。

### 1.3 接口硬约束导致的既有方案修剪

| I-20 / I-19 假设 | 本轮处置 | 事实依据 |
|---|---|---|
| 深度相机+SE(3) 语义几何基元 | 删核心，降可选（双目/SGBM 伪 3D 仅作可选先验） | F4 无深度；头部双目是否 rectified 且评测同源未确认 [R4] |
| 可重构机构（夹爪指尖/腕伸缩/轮距） | 删 | API 无重构动作；只有固定 G1 与 `pivot[7]`/`lower_body[15]` |
| 情感语音韵律先验 | 删 | F4 无音频；语言仅任务指令 |
| IMU 运动意图推断 | 删 | F4 无 IMU |
| RGB 语义场景图/云端-边缘/不确定性 | 保留并轻量化 | 4 路 RGB+本体状态可做；共享后端须状态隔离 [R4] |

## 2. 方案总览：I-21 LIMO-VLA

### 2.1 三层时间尺度数据流

```text
                     ┌────────────────────── 慢环（episode / event）─────────────────────┐
 obs (4 RGB + 状态 + 语言) ──► 轻量编码 ──► TSL 账本更新（子目标 DAG + 双通道谓词 + 滞回）
                     │                         │
                     │                         ├─ 回退/卡滞? ──► RRL 恢复库（锚点重抓/重开/重放/重拉）
                     │                         ▼
                     │                    EKM 事件关键帧记忆（抓/放/完成/回退/人因/异常）──► 检索上下文
                     └───────────────────────────┬──────────────────────────────┘
                                                 ▼
                     ┌────────────────────── 中环（chunk 边界，2–10 Hz）───────────────┐
 语言 + 记忆 + 账本 →│ VLA 先验生成候选块（K 个，批量/残差采样）                       │
                     │ CH-MPC：轻量潜动力学 + 进度/价值集成 + 接触风险/约束 → 选块   │
                     │ 不确定/超时 → 退化 VLA 先验块（零等价）                       │
                     └───────────────────────────┬──────────────────────────────┘
                                                 ▼
                     ┌────────────────────── 内环/执行（位置目标层）─────────────────┐
                     │ 阶段 g_t ∈ {free, approach, contact_search, insert, pull,     │
                     │             pour, release}                                    │
                     │ 块内：软接触原语（平滑轨迹/降速/小幅搜索/慢夹爪/限位）        │
                     │ 块边界：PAI 导纳修正 x_cmd ← Φ(跟踪残差 e, 视觉/夹爪线索)     │
                     │ 安全滤波（位姿/速度/加速度/工作空间/夹爪/pivot 限幅）          │
                     └───────────────────────────┬──────────────────────────────┘
                                                 ▼
                                  返回 T_a 步动作块（含 meta.token）
                                  评测端整块开环执行 → 下一次 get_action 重新闭环
```

### 2.2 关键设计决策（为什么这样分层）

1. **为什么记忆先于规划**：评测的步骤分与人为干扰都要求“知道什么已经成立、什么被撤销”。单次 0.27–1 s 的 chunk 先验无法靠输入窗口记住 6–38 s 的 episode，也无法在拉链被拉开/碗被拿走后重新建立子目标状态。TSL+EKM 把 episode 历史压成有界状态与事件，并给回退提供锚点。
2. **为什么最优控制放在 chunk 边界**：F5 决定块内没有反馈；`get_action` 是唯一的决策时刻。将 VLA 视为“选项/候选块先验”，用轻量价值/动力学重排比直接执行单次 argmax 更能利用多模态与进度信号，同时以 K=1/超时退化对齐延迟预算。
3. **为什么阻抗只做接口可行版**：F4/F5 无 torque/force 且动作是位置目标；PAI 用“块内软原语 + 块边界导纳 + 位姿残差/视觉接触代理”，只承担接触检测、降速、退让、重对齐与人不与抗，不承担高精度力伺服。
4. **为什么整体可以零等价回退**：每个模块由规则/置信度门控；任一失败可退回“基础 VLA + 安全限幅”，对应既有强模型（MolmoAct 2/Wall-OSS-0.5/DreamZero 等）的直接使用，不引入不可控风险。

### 2.3 接口映射与运行形态（合规）

- 打包为**一个 policy 类**：`metadata` + `get_action(obs)` + `reset()`；`control_space="ee"` 作为默认（若底座为 joint 检查点则改 `"joint"`，PAI 通过 FK 转 EE 再 damped IK 回关节目标）。观测只声明所需 4 路图像（`image_resize` 如 `[240,320]`）、双臂/EE/夹爪/lower_body 与语言 `[0]`；历史缓存由 policy 内部 deque 维护，减少传输。
- 动作块包含：`meta.token`、`left_gripper`、`right_gripper`、`pivot`（默认 0 或由底座输出）、以及 `ee` 模式下 `left/right_ee_pose_gripper_base`。所有数组 `(T_a, d)`、float32。
- **多端口**：默认每端口独立会话（共享推理后端时用 `(port/session_id)` 隔离 `h/M/L/PAI 虚拟目标/历史缓存`），`reset()` 清空 episode 状态；不做跨端口状态共享、不把某台机器人观测用于另一台。
- **单模型边界**：TSL/PAI/CH-MPC 的轻量头（进度分类器、小动力学/价值网、残差提议头）作为同一 policy 的附属模块，不按任务 ID 选 checkpoint；若主办方把“单模型”解释为单一大权重文件，则将小头蒸馏/合并或关闭 CH-MPC（只保留规则账本+PAI）。该条款待 R12 确认。
- **延迟与可信度**：主路径只包含“轻编码+查表+VLA 前向+可选小头”；VLM 校验/关键帧描述异步化，并做固定节拍/超时旧值；动作做平滑与裁剪；记录 p50/p95 延迟与降级率，避免 RSS 抖动/异常动作统计触发 F8 风险。

## 3. 创新点清单（持续迭代 v5）

> 本清单继承前序“创新点清单”的迭代约定：每点必须含①动机 ②与现有方案差异 ③技术可行性 ④所需资源（数据/算力/接口）⑤落地步骤与风险。优先级与可关闭性是硬要求。

### 3.0 一览表

| 编号 | 名称 | 一句话 | 优先级 | 依赖 | 主要灵感词 | 关键资源 | 预期增益 | 关闭/退化 |
|---|---|---|---|---|---|---|---|---|
| IP-21.1 | **TSL-MEM** | 评分对齐任务状态账本 + 事件关键帧记忆 + 回退检测 | **P0（首要押注）** | 无 | 长期记忆 × 最优控制（奖励） | 32 评分细则、33k 演示伪标注、小 VLM/分类头、≤1 MB/episode | 步分大幅（+4~8pp）、成功率 +2~4pp | 退回夹爪/几何规则账本 |
| IP-21.2 | **RRL** | 回退触发的恢复原语库 + 记忆锚点，保已完成子目标 | **P0** | IP-21.1 | 长期记忆 | 仿真干扰生成、恢复技能库、无新真机数据 | 人为干扰场景 +2~5pp 步分、成功率 +1~3pp | 退回基础 VLA 直接重试 |
| IP-21.3 | **CH-MPC** | VLA 候选块 + 轻量潜动力学/进度价值/风险约束的滚动最优选择 | P1 | IP-21.1 的价值/进度头 | 最优控制 | 1 个 VLA 底座、50–150M 小模型、1 GPU | 成功率 +1~3pp、步分 +1~2pp（需标定） | K=1 直接执行 VLA 块 |
| IP-21.4 | **PAI** | 位置目标层准导纳：阶段软接触原语 + 块边界导纳 + 力代理 | P1 | 阶段/子目标信号 | 阻抗控制 | G1 URDF/仿真、系统辨识、CPU <1ms | 接触密集 +2~4pp 成功率、总体 +1~3pp | 仅慢速软原语/纯位置 |
| IP-21.5 | **ABP** | 高不确定时主动用腕相机近景探测（价值信息） | P2（可选） | IP-21.1 信念/不确定度 | 最优控制（对偶控制） | 目标位姿信念头、仿真、无新接口 | 未见/遮挡物体 +1~2pp | 被动 4 路相机 |

### 3.1 IP-21.1 TSL-MEM（P0，首要押注）

- **动机**：F1/F2 表明成功率与步骤分分离、部分完成普遍计分；F9 表明评测会**撤销已完成的子目标**（拧回盖、翻开毛巾、拉开拉链、拿下叠碗、打开笔盒、重置传送带）；F3/F4 表明演示全是成功轨迹且评测只有 4 路 RGB+本体状态。长时任务（6–38 s、30 fps）靠输入帧堆叠既昂贵又会遗忘；必须把 episode 压缩成可核对的任务状态与锚点。
- **与现有方案差异**：相比长上下文 VLA / HERM-VLA 式“raw+recurrent/episodic 记忆” [R10]，TSL-MEM 的记忆条目直接对齐**评分细则的子目标谓词 DAG**（带权重与累积条件），用“符号/几何 ∧ 视觉”双通道滞回验证，显式检测 1→0 回退并检索当时成功的锚点；相比 I-20 语义地图不依赖深度，能在无深度 4 路 RGB 接口上落地；相比纯 VLM 判断成功，采用双通道只收紧不放松，且轻量路径不阻塞 `get_action`。
- **技术可行性**：高。语言指令与 32 项公开评分细则可离线编译为谓词模板+权重（推理时按指令嵌入检索模板，不硬编码任务 ID）；在线轻量头输入当前多视角特征+EE/夹爪/关节状态，输出每子目标概率；几何通道可由夹爪开合、EE 与目标锚点距离、物体/容器可见性、计数/顺序检查构成；VLM 只在事件关键帧异步复核。接口只使用语言+4 路 RGB+本体状态，无额外传感器。
- **所需资源**：数据——32 项 `info.json` 评分点（公开）+33,276 条成功演示（帧级子目标边界用夹爪事件/物体位移启发式+VLM 伪标注，5% 人工抽检；人为回退正样本由仿真注入生成）；算力——离线标注 1 块 GPU 数小时至 1 天；在线小头 <50M，CPU/GPU 数毫秒，异步 VLM 事件触发；接口——仅 `obs_delta_indices` 声明现有键；存储——每 episode 工作记忆/关键帧压缩 <1 MB。
- **落地步骤与风险**：① 定义通用谓词原语（`grasped/at/inside/on/closed/open/stacked/ordered/counted/clear`）编译 32 评分点为 DAG 并生成改写增强；② 从演示自动挖子目标边界与关键帧（夹爪开合、EE 停顿、物体位移变化）；③ 训练进度/回退轻量头并做温度/分箱校准（ECE≤0.05），用仿真“undo”注入与真实 info 干扰脚本做验证；④ 在线集成滞回与异步复核。

  风险：VLM/分类器误报“完成”导致提前收尾（缓解：双通道 AND/加权+连续 N 块滞回+几何/夹爪硬证据，VLM 仅作辅助）；评分细则过拟合/改写鲁棒性（缓解：模板槽位化+5 改写增强+指令-only 均匀权重回退）；回退误报导致多余重试（缓解：双线索触发+每节点重试上限+高阈值）。**关闭条件**：离线子目标准确率 <85% 或误报回退 >1 次/episode → 退回夹爪/EE 几何事件账本。
- **预期增益**：步分 +4~8 pp（主要来自长时和人为干扰题），成功率 +2~4 pp；验证按类别拆解（长时≥4 步、接触密集、动态传送带）。

### 3.2 IP-21.2 RRL（P0）

- **动机**：F9 显示人因不只“挪走未抓物体”，还会撤销已得分的子目标；F3 显示没有现成恢复数据；只靠基础 VLA 不知道“刚才做到哪、被改了什么、上次怎么成功的”。
- **与现有方案差异**：常规方法是失败后从当前观测重新采样/重试；RRL 是**状态化恢复**：TSL 标出被撤销节点 → EKM 取出该节点最后一次完成时的物体/EE/放置锚点 → 从 ~10 个恢复原语（`re-grasp/re-open/re-place/re-stack/re-orient/re-zip/re-pull/re-insert/re-approach/re-look`）选一个，且以“保已完成子目标、避免为了救一个低权重节点破坏高权重结果”为约束；以分数累积为目标限制重试与切换。
- **技术可行性**：中高。恢复所需底层技能（抓、放、开、关、拉、插）原本就在 32 任务成功演示中存在；无需新真机数据，用仿真（Isaac Lab/MuJoCo G1 + 桌面物体，脚本化人手撤销/移动）生成恢复正例并训练原语选择器/恢复 LoRA；也可直接用带记忆提示的 VLA 作为恢复块生成器。限制是仿真到真机的外观/接触差距，因此先用规则+几何/夹爪事件驱动，VLM 只辅助。
- **所需资源**：仿真 1 GPU；扰动脚本覆盖 info 的 `human_1/human_4` 类型（抓前移动、抓后移动容器、撤销完成态、重置传送带、旋转物体等）+ 未见颜色/物体替换；恢复原语库与选择器轻量；无需新接口；真机仅做低速安全验证。
- **落地步骤与风险**：① 按 F9 建 12 类扰动原型并绑定到 32 任务模板；② 生成/采集带恢复标签的仿真轨迹（成功恢复成功、失败也保留用于价值学习）；③ 训练恢复选择器+2–3 个关键原语的残差策略（如 re-grasp 偏移、re-open 轨迹）；④ 与 TSL 回退状态机联调，设置每节点最多 2 次、每 episode 恢复预算与 timeout 保护。

  风险：仿真到真机偏差、恢复循环、耗时导致超时、救子目标时破坏已完成部分（缓解：保守速度、最多重试与预算、优先高权重/可完成节点、恢复前记录当前已完成状态并在动作前检查会否破坏前置；必要时保留部分分安全停止）。**关闭条件**：仿真恢复成功率无提升或循环率 >5% → 只保留“重新规划提示+一次重试”。
- **预期增益**：人因与长时题步分 +2~5 pp、成功率 +1~3 pp；对“撤销已完成后步骤”的题（T14/T16/T17/T19/T27/T29/T31 等）单独报告恢复成功率。

### 3.3 IP-21.3 CH-MPC（P1）

- **动机**：F5 的块级开环 + F1 的低成功率说明“单次出块直接执行”浪费了候选多样性与结果预判；F2 的步骤分要求朝当前子目标推进而不是盲目完成整个任务脚本；F9 的动态/干扰要求根据记忆与进度重新选块。世界动作模型（DreamZero [R8]）展示了想象的价值，但 14B 闭环在远程 API 延迟预算下不可直接承受；RACE [R9] 关注块的最优执行时序而非任务级候选选择。
- **与现有方案差异**：**模型无关的块级滚动时域选择器**：不重训大 VLA，只在 VLA 先验之上增加低成本候选提议（对 VLA 输出做残差/多噪声采样）+ 轻量潜动力学/进度价值集成，评估 0.5–1 s 潜未来，以“步骤分增量 + 接触风险 + 平滑/能耗 + 终端进度价值”选块；带机会约束与延迟自适应门控。与 DreamZero 的区别：小模型、非视频像素级生成、只做决策层重排；与 RACE 区别：优化任务进度/安全而非时延；与 HERM 区别：记忆显式进入奖励/价值。
- **技术可行性**：中。需要 1 个底座 VLA + 小动力学/价值头；训练数据来自 33k 演示（把未来帧/状态编码当监督）+ 仿真失败/恢复轨迹；只要求候选重排有边际增益，不要求长时像素预测。最大障碍是潜动力学在新场景/接触下的偏移与延迟；用集成不确定度、保守风险项、K=1 退化（u0=先验块）兜底。块边界频率由 T_a 决定（T_a=4/8 → 约 7.5/3.75 Hz @30 fps），低但足以选择块；块内导纳不在本模块。
- **所需资源**：数据——33,276 演示（帧对/进度标签复用 TSL-MEM 伪标注）+ 仿真回退轨迹；算力——底座 VLA 微调 4–8×L40S/A100×2–4 天（LoRA 可 1–2×80GB），小动力学/价值集成 50–150M、1–2 GPU 天；推理 1 张 L40S/A100，候选+rollout 目标 10–25 ms；接口——仅用现有观测/动作；不增加端口。
- **落地步骤与风险**：① 训练轻量潜编码/动力学与进度价值头（损失见 §4.4），做集成与温度校准；② 离线/仿真对比“直接 VLA 块”与“K 候选重排”，测 top-1 相对增益与 ECE；③ 消融 K∈{1,2,4,8}、H∈{4,8,16}、提案方式（全 VLA 批量 vs 单次 VLA+残差头）；④ 延迟压测并接入 auto-disable。

  风险：潜模型分布偏移/价值高估、候选多样性不足、延迟超标；缓解：集成方差门控、CEM 仅 1–2 轮、残差提案替代 K× 大模型前向、仿真保真度检查、离线无收益即关。**关闭条件**：离线/仿真重排无稳定增益，或 p95 超预算 → 固定 K=1 直接输出先验块。
- **预期增益**：成功率 +1~3 pp、步分 +1~2 pp（条件增益，必须由消融实验证明；不把收益计入主目标承诺的必达项）。

### 3.4 IP-21.4 PAI（P1）

- **动机**：F2 中接触密集任务占比高（插入/拉链/拧盖/拔插/叠放/针管）；F4 无 torque/force 传感；F5 动作是位置目标且块内开环。常规位置控制易在接触时硬顶、卡住或把物体推走；经典阻抗/导纳需要力矩控制与力反馈或力估计 [R11]，本接口只能做**位置层近似**。另有 F9 人因（手推/挪物）：需要让位而不是对抗。
- **与现有方案差异**：不是宣称“无传感器 1 kHz 力矩阻抗”；而是**接口约束的准导纳**：块内用阶段化软接触开环原语（平滑/降速/小幅侧向搜索/夹爪缓闭/接近前留余量/限速拉拔/慢倾倒）；块边界用 EE 跟踪残差 \(\hat F^{\rm pos}\)（可加力矩观测器 ETM，仅在底层 PD 可辨识时）与视觉/夹爪线索融合，更新虚拟目标/阶段增益；安全滤波与“力代理只用于检测/暂停/退让/重对齐”的严格限权；人因时进入 yield（低阻退让/保持）；内置纯相位软原语退化路径。
- **技术可行性**：中。位姿跟踪残差可由 F4 的 EE pose 与上块末尾命令直接算；视觉线索由腕相机近景与夹爪开合给出；阶段由 TSL 子目标+接触分类器给出。难点：底层控制器未知、块内开环导致不能对接触瞬态即时反应、位置误差-力关系依赖刚度/摩擦且随姿态变化；因此在仿真与低速真机标定 \(\hat K_e/\hat D_e\) 前不启用导纳项，仅用软原语；若标定不稳定则永久关闭导纳。
- **所需资源**：G1 URDF/质量惯量、MuJoCo/Isaac Lab 接触场景（插头/网口/拉链/瓶盖/叠杯/针管）用于离线调参；无需新增训练数据或传感器；在线计算 <1 ms CPU；接口不变；可选 ETM 需底层 PD 参数（无法获取时不用）。
- **落地步骤与风险**：① 按阶段实现 7 类软接触原语，固定安全上限（接触速度 ≤2–5 cm/s、单块位移限幅、加速度/Jerk 限制）；② 仿真中扫相位增益/搜索幅值，测接触力峰值与完成率；③ 低速真机自由空间+轻接触探针，辨识 \(\hat K_e\)、验证跟踪残差与接触事件 AUROC；④ 默认只启用“软原语 + 力代理触发退让”，导纳更新逐题逐阶段灰度开启；⑤ 人因 yield 状态与 RRL/TSL 回退联通。

  风险：力代理误判/不可观（观测不到某些轴）、导纳振荡、过慢导致超时、把物体推飞；缓解：阶段软原语为先、导纳仅在已标定的轴向启用、严格限幅+死区+低增益、力代理仅触发保守反应、记录每次触发用于复盘；**关闭条件**：仿真接触力峰值高于基线或真机低速探针不稳定 → 关闭导纳，仅保留软原语/纯位置控制。
- **预期增益**：接触密集子集成功率 +2~4 pp、总体 +1~3 pp、步分 +2~4 pp；同时降低“硬顶”导致的物体位移/损坏风险。该增益需按接触/非接触分层报告。

### 3.5 IP-21.5 ABP（P2，可选）

- **动机**：无深度、目标可能被遮挡或被移动，头部相机远距分辨率有限；腕相机接近时可提供高分辨率近景与遮挡解除视角；少数抓取失败来自位姿/可供性不确定。最优控制中的对偶控制/主动感知（信息增益）可把“看一眼”作为显式选项，而不是永远盲抓。
- **与现有方案差异**：不是被动多视角融合；仅在 TSL/EKM 的不确定度（目标位姿协方差、遮挡、最近移动事件）高于阈值时，从 3 个预设观察块（抬腕近景、侧向重定位、稍退避开遮挡）中选择，以“预期信息增益 − 时间成本”门控；与 PAI 的窄域软原语不同，ABP 只做探测动作。
- **技术可行性**：中低。无深度，3D 位姿仍需平面先验/双目（是否 rectified 未确认）；探测动作占用 chunk 且可能遮挡/超时；只应在价值明确时启用。可先做 2D 检测+平面假设的不确定度版本。
- **所需资源**：目标检测/位姿信念头（复用 TSL 视觉特征）、仿真遮挡/未见物体场景、无新接口、CPU/GPU 轻量；T_a 与探测原语模板。
- **落地步骤与风险**：① 用检测置信度/帧间一致性作为不确定度代理；② 在仿真验证 3 个观察块的预期信息增益与耗时；③ 仅当增益超过阈值且剩余时间足够时触发；④ 关闭时退回被动 4 相机。

  风险：探测浪费时间为负收益、双目/SGBM 未校准、遮挡加重；**关闭条件**：仿真无稳定增益 → 永久 P2 不启用。预期仅在未见/遮挡子集 +1~2 pp，不纳入主目标。

## 4. 关键公式与推导

### 4.1 子目标 DAG 与计分进度

- 解析评分细则为有向无环图 \(\mathcal G_\ell=(\mathcal V,\mathcal E)\)：节点 \(j\) 带权重 \(w_j\)、完成谓词 \(z_j(o_{0:t})\in\{0,1\}\)、前置边；累积条件节点（如“全部工具”）用与门谓词 \(z_{\rm all}=\bigwedge_{i\in\mathcal A}z_i\) 表示，权重照官方累加。
- 进度/步分估计 \(\hat S_t=\sum_j w_j b_{t,j}\)；若官方实际给分以“首次达成”为准，则账本记录每个节点首次达成时刻并锁定得分为上界，避免回退后已得分被错误减记（**重要**：人撤销后原已得分是否保留取决于官方判定；账本同时保存 `ever_done` 与 `currently_true` 两个状态；优化目标用“当前成立 + 已锁定得分”双轨，恢复时优先重建 `currently_true`，不因无法恢复而丢掉既得部分分）。落地前用 info 与手册核实这一语义；无论哪种口径，恢复都有益。

### 4.2 双通道验证与回退

\[
\hat q_{t,j}=\sigma\!\big(a\,z^{\rm sym}_{t,j}+b\,z^{\rm vlm/head}_{t,j}+c\big),\quad
z^{\rm sym}_{t,j}\in\{0,1\}
\]
- 进入完成：\(\hat q_{t,j}>\theta_{\rm on}\) 连续 \(N_{\rm on}\) 块，且 \(z^{\rm sym}\) 不反对（或为软分数）；退出：\(\hat q_{t,j}<\theta_{\rm off}\) 连续 \(N_{\rm off}\) 块，或硬几何撤销线索（夹爪空、物体不在目标、拉链开、盖打开、碗堆高度下降）。
- 回退事件 \(\mathrm{Reg}_t=\sum_j w_j\mathbf 1[b_{t-1,j}=1\wedge \hat q_{t,j}<\theta_{\rm reg}]+\mathbf 1[\text{undo cue}]\)；当回退事件触发，账本节点置 `regressed`，记录回退前最近锚点（EKM），并把“恢复该节点”推入待办；`ever_done` 保留用于计分估计。
- 滞回消除抖动：\(\theta_{\rm off}<\theta_{\rm on}\)，且至少连续 \(N\) 块确认；所有状态转换写 EKM 事件。

### 4.3 EKM 检索与工作记忆

\[
h_t=f_h(h_{t-1},\mathrm{Enc}(o_t),\mathrm{Proj}(\ell),L_t),\quad
q_t=W_q[h_t;\mathrm{Proj}(\ell)]
\]
\[
\alpha_i=\mathrm{softmax}_i\!\left(\frac{(W_k f_i)^\top q_t}{\sqrt d}+\beta_r\tau_i-\beta_t(t-\tau_i)\right),\quad
M_t=\sum_{i\in \mathrm{TopK}} \alpha_i W_v m_i
\]
- 事件写策略：抓取/释放/子目标翻转/异常残差/大幅场景改变/人手检测/长间隔备份；环形上限 256；\(f_i\) 为多相机轻量描述子，\(x_i\) 为目标/EE 在基座系的位姿（由 EE pose 与平面先验/可选双目得到），带置信度。
- 回退查询：检索该节点 `ever_done` 成功锚点与成功前最后关键帧；用于 RRL 初始化目标位姿与恢复提示，也用于 CH-MPC 的终端价值输入。

### 4.4 CH-MPC 的目标、稳健选择与训练

**候选生成**：VLA 单次前向输出基准块（或批量 K 个）；轻量残差提议头采样 \(K\) 个末端/关键帧残差 \(\delta^{(k)}\)，构成候选 \(a^{(k)}=\Pi(a^{\rm base}+\delta^{(k)})\)；也可让支持多噪声的 flow 头直接批量采样。这样避免 K× 大模型前向。

**目标**（决策间隔 \(\Delta_d\)，潜预测 H 步，执行 T_a 步）：
\[
J(a_{1:T_a})=\mathbb E_{\phi}\Big[\sum_{j=0}^{H-1}\gamma^j\Big(
\lambda_P\Delta \hat P_{t+j}+\lambda_S\mathbf 1[\text{new subgoal}]
-\lambda_F\hat\rho^{\rm contact}_{t+j}
-\lambda_C\mathbf 1[\text{collision/limit}]
-\lambda_E\|a_{j+1}-a_j\|^2\Big)+\gamma^H V_\psi(\hat z_{t+H},L_t)\Big]
\]
- \(\Delta \hat P\)：进度/计分增量预测；\(V_\psi\)：在账本条件下的终端价值（剩余可获步骤分/成功概率）；接触/碰撞风险由阶段、力代理、工作空间近界、潜预测方差给出。
- 稳健选择：\(J_k^{\rm rob}=\frac1Q\sum_q J_k^{(q)}-\kappa\,\mathrm{std}_q(J_k^{(q)})\)；剔除违反硬约束/机会约束的候选（\( \Pr(\max_j \hat\rho^{\rm contact}>1)>\alpha\)）；在预算内可做 1–2 轮 CEM/MPPI 更新提案均值；否则直接取最大；若集成方差 > 阈值或延迟预测超标 → 输出基准 VLA 块（u0 等价）。
- **训练损失**：
  - 前向动力学（潜空间）：\(\mathcal L_{\rm dyn}=\sum_k\|\hat z_{t+k}-\mathrm{sg}(E(o_{t+k}))\|^2+\mathcal L_{\rm rank/energy}\)（用真实未来帧编码作监督，防塌缩用 stop-grad/EMA 目标）；
  - 进度/价值：\(\mathcal L_{\rm prog}=\mathrm{BCE}(\hat q_{t,j},y_{t,j})+\lambda_{\rm cal}\mathrm{ECE}\) 及 \( \mathcal L_V=\mathrm{Huber}(V_\psi(z_t,L_t),\,G_t)\)，\(G_t\) 为从演示/仿真标注的折扣剩余步骤分（或成功指示）；
  - 风险头：接触/碰撞事件 BCE（仿真真值 + 力代理弱标签）；
  - 校准：温度/保形分箱，报告 ECE 与选择性风险。

### 4.5 位置层导纳、力代理与稳定性

**块边界导纳**（任务系对角；以 EE 为例，关节空间时 \(x=FK(q)\)）：
\[
\hat F^{\rm ext}_t=\mathrm{clip}_{F_{\max}}\!\Big(w_p \hat F^{\rm pos}_t+w_v\hat F^{\rm vis}_t+w_m\hat F^{\rm mom}_t\Big)
\]
\[
\hat F^{\rm pos}_t=\hat K_e(x^{\rm cmd}_{\rm end}-x_{\rm meas})+\hat D_e(\dot x^{\rm cmd}_{\rm end}-\dot x_{\rm meas})
\]
其中 \(w_p\) 默认主导，视觉/夹爪线索给出接触概率并门控，\(w_m\) 仅在 ETM 参数可辨识时非零；各项无量纲校准后融合。ETM：
\[
p=M(q)\dot q,\quad r=K_O\Big[p-\int_0^t(\hat\tau_{\rm cmd}+C^\top(q,\dot q)\dot q-G(q)+r)\,du\Big],\quad \dot r=K_O(J^\top F_{\rm ext}-r)
\]
\(\hat\tau_{\rm cmd}\) 由已辨识的底层关节 PD/位置内环近似；若辨识误差大或不可得 → \(w_m=0\)。

**导纳更新**（半隐式欧拉，块边界 \(\Delta t\)）：
\[
v_{n+1}=v_n+\Delta t\,M_d^{-1}\big(\hat F^{\rm ext}_n+F^{\rm des}(g_t)-D_d v_n-K_d(x_n-x_{{\rm ref},n})\big)
\]
\[
x^{\rm cmd}_{n+1}=\mathrm{clip}\big(x_n+\Delta t\,v_{n+1},\;x_{{\rm ref},n}\pm\delta_{\rm span},\;\mathcal W\big)
\]
阶段增益：`free` 高刚度全轴；`insert/contact_search` 插入轴低刚度+小 \(F^{\rm des}\)、侧向高刚度，侧向搜索幅值 2–5 mm；`pull/zip` 拉方向限力限速、横向柔顺；`release` 阻尼主导快速卸力。\(M_d\) 小（准静态），\(\zeta=D_d/(2\sqrt{K_d M_d})\in[0.7,1.0]\)，\(\Delta t K_d/D_d<2\)；硬限幅 \(|x^{\rm cmd}-x_{\rm ref}|\le\delta_{\max}\)、速度/加速度/Jerk 限，并做工作空间/关节限位/近似自碰检查。力代理仅触发“降速/退让/重对齐/暂停”，不用于高增益力伺服。

**块内软原语**（开环，无块内反馈）：阶段模板生成参考轨迹 \(x_{\rm ref}(t)\)（minimum-jerk、限速限加速）；接近前留余量；插入/搜索用低速+小幅螺旋；夹爪缓开合；拉/拉拉链用低加速度小步；倾倒慢倾；所有模板在安全滤波内。**人因 yield**：力代理/视觉人手/大跟踪误差触发阻尼保持/慢退，写事件，下一块再规划或 RRL。

### 4.6 为什么不会破坏基础策略（零等价与门控）

- 所有模块输出经过同一安全滤波与动作格式校验；若模块关闭（`u0` 模式），等价于直接输出基础 VLA 的动作块（PAI 仅做限幅）。每个模块有自己的置信度门与关闭条件，无跨模块强耦合；任何延迟尖峰/异常动作直接走 fallback，满足 R4 §6 的稳定性要求。

## 5. 参考实现伪代码（结构级）

```python
import os, time
import numpy as np
from collections import deque

class LimoVlaPolicy:
    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.T = 4                                   # action_chunk_size；按延迟/反馈折中调
        self.mem = TaskStateMemory(max_keyframes=256)
        self.tsl = TaskLedger()                      # 子目标 DAG + ever_done/current
        self.ekm = EventKeyframeMemory(cap=256)
        self.pai = PositionAdmittance(urdf="g1")
        self.mpc = ChunkMPC(residual_head, latent_ens, value_head, K=8, H=12)
        self.rrl = RecoveryLibrary()
        self.vla = load_base_vla()                   # 例如 MolmoAct/Wall-OSS/自训底座
        self.hist = deque(maxlen=64)
        self.reset()

    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist": [0],
                "observation.state.left_arm": [0],
                "observation.state.right_arm": [0],
                "observation.state.left_ee_pose_gripper_base": [0],
                "observation.state.right_ee_pose_gripper_base": [0],
                "observation.state.left_gripper": [0],
                "observation.state.right_gripper": [0],
                "observation.state.lower_body": [0],
            },
            "image_resize": {
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [240, 320],
                "observation.images.cam_right_wrist": [240, 320],
            },
            "action_chunk_size": self.T,
            "token": self.token,
        }

    def reset(self):
        self.hist.clear()
        self.tsl.reset()
        self.ekm.reset()
        self.mem.reset()
        self.pai.reset()
        self._pending_vlm = None
        self._t_last = None

    def get_action(self, obs):
        t0 = time.perf_counter()
        frames = unpack_obs(obs)                     # 4 RGB + 本体状态 + 语言
        dt = self._dt(obs)
        self.hist.append(frames)
        # 1) 快路径编码 + 工作记忆
        h = self.mem.update(frames)
        # 2) 账本快更新（几何/夹爪/EE；滞回），VLM 结果只消费上一轮异步值
        vlm_out = self._consume_async_vlm()
        self.tsl.update_fast(frames, h, vlm_out)
        # 3) 回退/异常检测 & 事件写入（含人手/大位移/跟踪残差）
        reg = self.tsl.detect_regression(frames)
        self.ekm.write_events(frames, self.tsl, reg, self.hist)
        self._maybe_schedule_vlm(frames, self.tsl)   # 异步，不阻塞返回
        # 4) 阶段/锚点检索
        anchor = self.ekm.retrieve(frames, self.tsl, h)
        # 5) 恢复优先，否则中环选择候选块
        if self.rrl.needed(self.tsl, reg):
            chunk = self.rrl.recover(frames, h, self.tsl, anchor, self.vla)
            phase = "recover"
        else:
            base = self.vla.propose(frames, h, self.tsl, anchor)   # (T, d)
            if self.mpc.enabled and self._has_budget(t0):
                cands = self.mpc.propose_residuals(base, frames, h, self.tsl, K=8)
                chunk = self.mpc.select(cands, frames, self.tsl, anchor)  # 可退化 base
            else:
                chunk = base
            phase = self.tsl.current_phase(frames)
        # 6) 内环：块边界导纳修正 + 块内软原语 + 安全滤波（动作级）
        chunk = self.pai.shape(chunk, frames, phase, self.tsl, anchor)
        chunk = safety_filter(chunk, frames, self.pai.limits)
        # 7) 统计与记录（延迟/降级/动作离群只记本地，不共享到其他端口）
        self._record(t0, phase)
        return pack_action(chunk, self.token, include_pivot=True)
```

```python
class TaskLedger:
    def update_fast(self, frames, h, vlm_out):
        sym = geometry_predicates(frames, self.dag, self.ekm)        # 夹爪/EE/计数/容器
        vis = self.progress_head(frames, h, self.dag)               # 轻量视觉头
        for j in self.dag.nodes:
            q = sigmoid(a[j]*sym[j] + b[j]*vis[j] + c[j])
            if vlm_out is not None and vlm_out.valid(j):
                q = fuse(q, vlm_out.q[j])                            # 双通道只收紧
            self.state[j].q = q
            self.state[j].count_on = self.state[j].count_on + 1 if q > self.th_on[j] else 0
            self.state[j].count_off = self.state[j].count_off + 1 if q < self.th_off[j] else 0
            if self.state[j].count_on >= self.N_on and not self.state[j].current:
                self.state[j].current = True; self.state[j].ever_done = True
                self.state[j].done_chunk = self.tick; self.ekm_event(j, "done")
            if self.state[j].current and (self.state[j].count_off >= self.N_off
                                          or self.hard_undo(j, frames)):
                self.state[j].current = False; self.state[j].count_off = 0
                self.ekm_event(j, "regress")

    def detect_regression(self, frames):
        return [j for j in self.dag.nodes if self.state[j].ever_done and not self.state[j].current]

class ChunkMPC:
    def select(self, cands, frames, tsl, anchor):
        if self.time_budget_exceeded():
            return cands[0]                                   # base 先验，零等价
        z = self.vla.encode(frames)
        scores = []
        for a in cands:
            if not constraint_ok(a, frames):
                scores.append(-1e9); continue
            js = []
            for model in self.latent_ens:
                r = rollout(model, z, a, tsl, anchor, H=self.H)
                js.append(r.progress - self.lam_f*r.contact_risk - self.lam_e*r.smooth)
            mu, sd = mean(js), std(js)
            j_rob = mu - self.kappa*sd
            if sd > self.sigma_max:
                j_rob = -1e9                                  # 不确定 → 退化
            scores.append(j_rob)
        if max(scores) < self.margin:
            return cands[0]
        return cands[int(np.argmax(scores))]

class PositionAdmittance:
    def shape(self, chunk, frames, phase, tsl, anchor):
        # 1) 块边界：用上一块末尾指令 x_cmd_end 与当前测量 x_meas 估接触代理
        Fhat = self.estimate_contact_proxy(frames)            # 位姿残差+视觉门控(+ETM)
        if phase in ("contact_search", "insert", "pull") and self.admittance_ok(Fhat):
            self.v = self.v + dt*self.Minv @ (Fhat + self.Fdes[phase]
                                               - self.D @ self.v - self.K[phase] @ self.dx)
            self.offset = clip(self.offset + dt*self.v, -self.delta_max, self.delta_max)
        else:
            self.offset *= 0.9; self.v *= 0.5                # 回零/卸力
        # 2) 块内：阶段软原语参考 + 偏移、限速/限位
        ref = soft_primitive(chunk, phase, frames)            # 开环预计算
        cmd = limit_pose(ref + self.offset, velocity=phase_vmax(phase), accel=phase_amax(phase))
        return apply_gripper_ramp_and_pivot(cmd, chunk, phase)
```

**注**：`reset()` 调用于每个 episode 开始；`ever_done`/EKM 等 episode 状态全部清除；后台异步 VLM 结果带 `(session_id, tick)` 校验，拒绝过期/跨端口结果。实际实现中 `get_action` 的超时/调度基于本地 GPU 压测；若某轮异步结果未就绪，使用旧值而非等待。

## 6. 资源、数据与落地路线

### 6.1 工作包与资源表

| 工作包 | 内容 | 数据 | 算力 | 接口/约束 | 预计周期 | 通过门 |
|---|---|---|---|---|---|---|
| WP0 接口与评测 stub | 基于 run_server/run_client 接入；N 端口会话隔离；延迟/动作记账 | 本地 stub | CPU | 只用 F4/F5/F6 键；token | 3–5 天 | 本地闭环 100%；无 token/格式错误 |
| WP1 TSL-MEM | 32 评分细则编译 DAG、演示子目标伪标注、双通道头、EKM、异步 VLM | 33,276 demos + 32 `info.json` + 仿真 undo | ≤1 GPU 天 + 标注 | 无新接口；VLM 异步；状态隔离 | 1.5–2 周 | 子目标 ≥90%、回退召回 ≥85%、ECE≤0.05 |
| WP2 RRL | 12 类扰动原型、恢复原语库/选择器、仿真恢复数据 | 仿真 G1+桌面物体 | 1 GPU + 1–2 周 | 无新真机数据；低速真机验证 | 1.5–2 周 | 仿真撤销恢复成功率 ≥ 基线+20pp，循环率 <5% |
| WP3 PAI | 阶段软原语、力代理/位置残差标定、ETM 可选、安全滤波 | URDF/仿真接触 + 低速探针 | CPU/仿真 | 位置动作；不做力矩指令 | 1.5–2 周 | 仿真接触峰值不增、探针无振荡；否则关闭导纳 |
| WP4 CH-MPC | 潜动力学/价值/风险集成、残差提案、离线重排评估、延迟压测 | 33k 演示 + 仿真失败恢复 | 1–2 GPU 天；推理 L40S/A100 | 候选批量/残差；超时退化 | 1.5–2 周 | 离线/仿真重排有增益且 p95 达标；否则 K=1 |
| WP5 底座 VLA 微调 | 4 视角+状态+语言微调（可选 LoRA/蒸馏/量化）；起点可换 | 33k demos | 4–8×L40S/A100 2–4 天 | 2 个或以下 GPU 服务端口可共享 | 1 周 | 本地公开demo/仿真过基线 |
| WP6 集成与官方评测 | 逐模块开关、风险门、结果分解、失败复盘 | 仿真+官方真机 | 部署 GPU/CPU | 并发/状态隔离/延迟稳定 | 持续 | 主目标 ≥35%/47%；不回归基础底座 |

**总资源估算**：约 4–8 张 L40S/A100 训练数天（底座微调为主）+ 1 张 GPU 在线推理（视 N 端口可共享后端）+ CPU 机器；数据只需公开 HF 集合 + 仿真生成，不依赖未授权真机采集；周期约 5–7 周（可并行缩短到 3–4 周）。若严格预算仅 1 张 L40S：优先 WP0/WP1/WP2/WP3，底座用开源微调权重或轻量 VLA，CH-MPC 降为 P2。

### 6.2 数据与合规边界

- **只用**公开 33,276 演示、公开任务/评分元数据、仿真与本地生成数据；不采集/不使用未授权测试数据；不将某端口观测用于另一端口。
- `reset()` 必须清空 episode 级 `h/TSL/EKM/PAI/历史/异步队列`；`token` 双处携带；`metadata` 与实际返回 shape/dtype 一致；共享后端使用 `session_id` 键控，避免并发串扰（F7）。
- 跨 run 记忆（同一任务多次运行之间）**不纳入主方案**：R12 未确认；若后续确认允许，可另立 P2 且仅存匿名统计先验、不存可识别 episode 数据。单模型边界若被严格解释为单一权重，则关闭外挂小模型，仅保留规则/查表版本的 TSL-MEM 与安全软原语。

### 6.3 阶段计划

1. **第 1 阶段（基础闭环）**：WP0+WP1 的最小版本（规则几何账本+小进度头+异步 VLM）；本地 `run_server/run_client` 复现；确认延迟与动作合法性；准备全量 `get_action` 稳定性日志。
2. **第 2 阶段（记忆/恢复）**：WP2 仿真扰动与 RRL；离线评估 TSL 回退召回/误报；把 `undo` 后恢复成功率作为门；通过后再接入真机/官方评测。
3. **第 3 阶段（接触与最优控制）**：WP3 软原语→低速探针→分阶段开导纳；WP4 先离线/仿真重排评估，再在延迟预算内灰度接入；任何一项不达标即关闭。
4. **第 4 阶段（评测与复盘）**：按官方 32 任务结果与本地日志做按任务/子目标/干扰类型的失败归因；优先修复可迁移的结构性问题（回退漏检、接触原语、延迟尖峰），不针对单题写特例分支。

## 7. 实验设计与指标

### 7.1 阶段一：离线/回放（零真机成本）

| 编号 | 指标 | 目标 | 说明 |
|---|---|---|---|
| O1 | 子目标谓词准确率/召回（留出帧+改写指令） | ≥90% / ≥85% | 32 任务分层；指令-only 回退也报告 |
| O2 | 回退检测：仿真 undo 召回 / 误报 | ≥85% / ≤1 次/episode | 12 类 undo（拧回盖、翻开毛巾、拉开拉链、拿下碗、打开盒、重置传送带、移物…） |
| O3 | 进度/价值校准 | ECE ≤0.05；AUC ≥0.8 | 检查集成不确定度是否可靠（否则关闭 MPC） |
| O4 | 候选重排离线增益 | 相对随机/单先验 top-1 ≥10% | 在留出演示前缀上评估；无增益→关闭 CH-MPC |
| O5 | 接触代理（仿真） | 接触事件 AUROC ≥0.8；力秩相关 Spearman ≥0.6（仅参考） | 位置误差残差+视觉；不要求精确力值 |

离线数据划分：按 episode 分组避免帧泄漏；测试集加入未见颜色/物体替换、指令 5 改写、仿真 undo；人工抽检 5% 伪标签，记录标注一致性。

### 7.2 阶段二：仿真（G1 + 桌面场景）

- 基线：**B0 同底座 VLA**（单次块直接执行）与 B0+安全限幅；消融：+TSL-MEM、+RRL、+PAI（仅软原语）、+PAI（含边界导纳）、+CH-MPC、Full。
- 场景：至少覆盖 12 个代表性任务（接触密集：PlugCharger/PlugInEthernet/Unlock/PourOutMedicine/StorePaddle/OrganizePencilCase/FoldTowel/StackBowls/StackCups/PaperCupStacking/ConveyorSorting/PackPhone）+ 其余任务的参数化替代；扰动按 F9 类型注入（抓前移动、抓后移动容器、撤销完成态、重置传送带、移动底座/架子/人手入画）。
- 指标：成功率、步分、撤销后恢复成功率、每 episode 重试次数、接触力峰值/超限率、位姿越界率、超时率、延迟 p50/p95、模块降级率。
- 预期（假设，需用实验验证；非承诺）：B0 与榜首量级相近；+TSL-MEM 步分 +4~8、成功率 +2~4；+RRL 在 undo 类 +2~5 步分；+PAI 接触类 +2~4 成功率；+CH-MPC 有增益才保留；Full 在仿真上相对 B0 成功率和步分均显著提升且接触/超时指标不劣化。

### 7.3 阶段三：真机与官方评测

- 本地先过 `run_server/run_client` 全链路（多端口、并发、reset、token、metadata schema）；再低速真机探针验证 PAI 的接触检测/退让（不启用高增益导纳）；随后提交官方，记录每步延迟/降级/动作统计；官方结果按 32 任务/步骤分/运行记录做失败归因。
- 外部参照与目标：

| 指标 | 外部参照（榜首，[R2]） | 本轮目标 | 强目标 | 测量方式 |
|---|---|---|---|---|
| 32 任务成功率 | 29.7% | **≥35%** | ≥40% | 官方评测/榜单 |
| 32 任务步骤分 | 39.0 | **≥47%** | ≥50–52% | 官方评测/榜单 |
| 撤销后恢复成功率（仿真/本地） | 基础 VLA 基线 | 相对 +20 pp | +30 pp | 仿真 undo 套件 |
| TSL 回退召回 / 误报 | — | ≥85% / ≤1/episode | ≥90% / ≤0.5 | 离线/回放 |
| get_action p95 延迟 | 未公开 | ≤150 ms（若确认10Hz预算则≤100ms） | ≤100 ms | 本地+服务器监控 |
| 接触/越界/异常动作 | — | 不高于 B0；无异常离群 | 显著低于 B0 | 仿真+本地日志 |

> 注：官方评分是成功率与步骤分并列，本轮同时以两者为目标；若官方每任务多次取平均（既有笔记称 10 次/任务，待 R12 核实），跨 run 不共享 episode 状态，不把某次结果注入其他端口。

### 7.4 消融与归因清单

- **消融**：① 去掉 TSL/EKM（只保留 chunk 内短历史）；② 去掉 RRL（回退后退回基础 VLA）；③ 去掉 PAI 边界导纳（只留块内软原语）；④ 去掉 CH-MPC（K=1 先验块）；⑤ 去掉异步 VLM（只用几何/小头）；⑥ 去掉 EKM 锚点（恢复无记忆提示）。每组报告成功率、步分、回退恢复率、接触峰值、p95、降级率。
- **分层归因**：按难度/任务类型（2 步 vs ≥4 步；接触密集 vs 非接触；动态传送带；有/无 `generalization` 标注）、干扰类型（抓前移动/抓后撤销/移容器/换物体/改写指令）、时间段（前/中/后段）分解；区分“没学会技能”与“会做但被撤销/遗忘/硬顶”，对应不同模块迭代。

## 8. 风险矩阵与开关

| 风险 | 可能性/影响 | 触发信号 | 缓解/开关 |
|---|---|---|---|
| R-1 无 torque/force + 块内开环使准导纳不可观/不安全 | 高/高 | 力代理与视觉矛盾、仿真接触峰值升、真机探针振荡 | 力代理只做退让/暂停/重对齐；低增益/硬限幅；先软原语；`admittance_ok` 门控；不达标永久关闭导纳（仅纯位置软原语） |
| R-2 VLM/进度头幻觉导致误判完成/误报回退 | 高/中 | 离线 ECE/回退误报超阈值；在线重复回退 | 几何硬证据+双通道 AND/加权、滞回、每节点重试上限；异步旧值；关闭仅用夹爪/几何规则 |
| R-3 潜动力学分布偏移/世界模型价值高估 | 中/高 | 集成方差高、离线重排无增益、仿真成功率下降 | 风险厌恶集成、机会约束、离线/仿真门；无稳定增益即 K=1 退回先验 |
| R-4 块内开环无法即时响应接触/人因 | 高/中 | 接触超限率/大跟踪残差事件增加 | 接触前降速留余量、软原语、chunk 边界快速退让；T_a 调小（如 2–4）换反馈频率；预测性差值检测 |
| R-5 延迟尖峰/动作统计异常影响可信度（F8） | 中/高 | p95/p99 升、降级率高、动作离群 | 主路径轻量；VLM/重计算异步；固定节拍/缓存；模型量化/蒸馏；降级优先级明确；压测门 |
| R-6 仿真到真机（接触/外观/人因）迁移失败 | 高/中 | 仿真有用真机无增益、低速探针异常 | 只启用保守软原语/规则；用真实演示技能库；分阶段灰度；保留部分分策略；不冒险大幅动作 |
| R-7 手册条款未知（N/跨run/单模型/延迟/评分语义） | 中/高 | R12 未确认 | 通过邮件向主办方确认；默认保守：单 policy、无跨run、无额外传感器、配置化 N 端口、token/隔离；`ever_done/current` 双轨兼容评分语义 |
| R-8 状态串扰/跨端口信息泄漏 | 中/高 | 并发测试会话混淆 | 每端口独立前缀/会话键；reset 全清；异步结果带 session/tick 校验；共享后端并发测试 |
| R-9 对 32 评分细则/任务 ID 过拟合、改写不鲁棒 | 中/中 | 改写指令/未见物体掉点 | 槽位化模板+指令嵌入检索（不硬编码 ID）；改写增强；指令-only 均匀权重回退；按未见物体测试 |
| R-10 4 路 RGB 视角不足/遮挡导致目标定位错误 | 中/中 | 抓取失败集中遮挡/未见类 | 可选 ABP 主动近景（P2 门控）；平面先验；记忆锚点；不确定时不贸然抓取，退回复位/重观察 |

**本轮最大风险**：**接口只给“位置目标动作块 + 块内开环 + 无力/力矩/深度”，使真正的高频阻抗与精确接触控制不可实现；若把位置残差代理误当可靠力反馈并做激进导纳/力伺服，会造成误判、振荡甚至危险动作。** 缓解主线：PAI 的默认形态是**阶段化软原语 + 安全限幅 + 仅用于退让/停止/重对齐的低增益边界导纳**；任何导纳启用必须通过仿真接触峰值门与低速真机探针；不可靠即退回纯位置软原语，不影响 TSL-MEM/RRL 的记忆增益路径。**整体设计保持“记忆优先、最优控制条件增益、阻抗保守可关”的风险梯度。**

## 9. 引用来源（检索日期 2026-12-19）

- [R1] Unitree UniBot 挑战赛官网/任务页：https://unibot.unitree.com/ （检索 2026-12-19）
- [R2] 官方排行榜：https://unibot.unitree.com/leaderboard.html （检索 2026-12-19；榜单数值见 §1.1 F1）
- [R3] 官方运行记录：https://unibot.unitree.com/runs.html （检索 2026-12-19；分任务运行记录）
- [R4] 提交接口 README：https://github.com/unitreerobotics/unibot_submission （检索 2026-12-19；§1–§6）
- [R5] 数据集与任务评分：
  - 集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （检索 2026-12-19；32 数据集/33,276 episodes）
  - 示例数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （检索 2026-12-19；帧率/相机/状态动作结构）
  - 32 项 `info.json`：https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07 （前缀示例：`hang_the_cup`、`fold_towel`、`unlock`；检索 2026-12-19）
- [R6] MolmoAct 2（Ai2，2026-05-05）：https://allenai.org/blog/molmoact2 （检索 2026-12-19）
- [R7] Wall-OSS-0.5（arXiv:2605.30877）：https://arxiv.org/abs/2605.30877 （检索 2026-12-19）
- [R8] DreamZero（arXiv:2602.15922）：https://arxiv.org/abs/2602.15922 （检索 2026-12-19）
- [R9] RACE（ICLR 2026，time-optimal execution of action chunks）：https://proceedings.iclr.cc/paper_files/paper/2026/hash/fab80bb9d97e9b9ff5c19f91f72838c6-Abstract-Conference.html （检索 2026-12-19）
- [R10] HERM-VLA（arXiv:2612.14495）：https://arxiv.org/abs/2612.14495 （检索 2026-12-19）
- [R11] Sensorless admittance control（DOI 10.1109/TSMC.2019.2920870）：https://doi.org/10.1109/TSMC.2019.2920870 （检索 2026-12-19）
- [R12] 飞书参赛手册（需登录，本轮未读取）：中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （链接来自前序核实；检索 2026-12-19）

> 引文说明：R8 的 arXiv 编号以本轮检索记录 2602.15922 为准；所有外部链接与数值均按 2026-12-19 检索时点保存，后续轮次如赛事更新需重新核实。

**一句话押注：本轮最值得押注的单点是 IP-21.1 TSL-MEM（评分细则对齐的任务状态账本 × 事件关键帧记忆 × 回退检测）——它只吃现有 4 路 RGB 与本体状态，把人为干扰造成的“已完成子目标被撤销”和长任务遗忘变成可检测、可检索、可重试的状态，直接同时增厚成功率与步骤分；RRL、CH-MPC、PAI 是它的下游放大器与可关闭增益层。**
<!-- ARTIFACT:END -->
