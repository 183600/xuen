# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：真机评测 / 自主导航 / 数据质量）

> 检索日期：2026-12-21。本轮承接 DIR-ROL / VERSA-ROL / MADR-ROL / DIVA-ROL / CASA-ROL / ARENA-ROL / GRACE-ROL 的积累（双模事件-帧感知、意图潜变量、痛点失效风险、动态避障、工具调用、分层实时预算、安全护盾、多轮澄清、语义安全与共形认证、移动底盘-抓取联合规划、语音流式意图与 ROS2 契约层），提出 **QNAV-ROL（Quality-aware Autonomous Navigable Reconfigurable Locomotion Online Verification）**。核心主张：把**数据质量**从「事后日志」提升为**每传感器源在线估计、熔断/降级与少样本更新门控的一等公民**；把**自主导航**从「仿真路径点跟踪」提升为**语音意图条件化、受护盾与 TTL 约束、可取消的全局/局部规划与机构重构联合闭环**；把**真机评测**从「一次性部署验证」提升为**以 rosbag2 统一时间基准的在线监控、离线反事实回放、sim-to-real 差距量化与真机回归测试闭环**。

**直觉解释（先给画面，再给定义）**：
- **数据质量**：机器人在真实客厅自主导航去抓杯子，事件相机在强光下退化为噪声、帧相机在运动模糊下丢特征、远场语音在电视噪声下误转写「冲过去」而非「绕过去」、TF2 因 Wi-Fi 抖动超时导致坐标变换失效。系统不盲目相信任何单一传感器，而是在线为每个源估计质量分数 $q_t^{(s)}\in[0,1]$（缺失率、延迟抖动、时钟偏差、遮挡、ASR 置信、TF 可用性）；单源质量低时退回多模冗余，多源同时低时触发保守停靠/蹲伏，脏数据被隔离不进入决策与少样本原型更新。
- **自主导航**：导航目标可来自语音事务（「去厨房拿水杯」）或导航栈目标点，统一封装为带 id/TTL/优先级/取消令牌的 ROS2 action 事务；全局规划器给出可行路径，局部规划器与 DIR-ROL 的机构模式选择（轮/腿/混合/蹲伏）联合优化速度、步态与抓持力；动态障碍（行人、宠物）触发痛点护盾与机构重构；语音可抢占并取消旧导航目标。
- **真机评测**：rosbag2 以统一时间戳记录所有传感器源、质量分数、护盾裁决、事务状态机、QoS 健康与控制指令；支持在线质量看板与离线反事实回放（「若当时事件相机质量熔断，是否会避免碰撞？」）；通过仿真-真机同场景对比量化 sim-to-real 差距，并将高质量真机片段构成回归测试集。

**本轮动机（承接前序积累）**：
- DIR-ROL 主攻仿真双模感知与动态避障，缺少真机部署下的数据质量闭环与传感器退化降级策略；实时预算未与数据质量协同。
- VERSA-ROL 建立了语音流式意图与 ROS2 契约，但未将契约扩展到自主导航的全局/局部规划、TF2 时钟同步与跨机数据质量，也未与真机评测回放结合。
- 自主导航在真机上面临传感器噪声、时钟漂移、网络分区、计算超时；需以数据质量感知的自适应降级保证安全，并以真机评测闭环量化 sim-to-real 差距。
- 少样本原型在脏数据（低置信 ASR、遮挡视觉、失效 TF）上更新会导致记忆污染，需「仅在高数据质量段更新」的防污染门控。

**本轮核心判断**：
1. **数据质量是一等公民**：对事件、帧、IMU、里程计、TF2、语音/ASR、KWS 各源在线估计 $q_t^{(s)}$，合成质量向量 $\mathbf q_t$；$q_t^{(s)}<\tau_q^{(s)}$ 触发该源熔断，多源熔断触发保守模式。
2. **质量驱动降级阶梯**：正常 → 单源降级（退回冗余模态或保守参数） → 多源降级（仅 KWS 旁路 + 最后已知安全动作） → 冻结新事务 → 最小风险停靠/蹲伏；恢复需契约健康 + 质量回升确认。
3. **自主导航闭环**：导航目标与语音意图统一为可取消 ROS2 action 事务 $X_t^{nav}$，受 $P_t\le\tau_P$、$\|\eta_t\|\le\tau_\eta$、TTL 与取消令牌约束；新导航目标或安全语音可抢占旧目标。
4. **导航-机构联合**：全局规划器输出路径 $\rho^g$，局部规划器与 DIR-ROL 工具调用 $\mathcal T$ 联合输出 $(m_t,\pi_t)$（机构模式+速度/步态/抓持力），语义 frame 与动态避障 $\eta_t$ 条件化。
5. **真机评测闭环**：rosbag2 统一时间基准记录源数据、质量分数、熔断/降级事件、护盾裁决、事务状态；支持离线确定性回放与反事实评估；定义 sim-to-real 差距 $\Delta_{sr}$ 与真机失效率-数据质量相关性。
6. **ROS2 契约扩展**：每条边 QoS 契约追加数据质量字段（丢包率、延迟抖动 $\sigma_{delay}$、时钟偏差 $\Delta_{clk}$、TF 可用率）；契约健康 $h_t$ 纳入质量分数。
7. **少样本原型安全更新**：仅当 $\mathbf q_t\ge\boldsymbol\tau_q$、$\rho_t\ge\tau_{upd}$、任务成功、未发生误执行/澄清纠正时允许原型增量更新；保留最近 $N$ 条可回滚记忆。
8. **实时预算与质量协同**：数据质量低时，感知可跳过非必要重传/重采样，放宽局部预算但保持安全路径硬实时；$T_{max}$ 与质量分数联动。
9. **审计与回放**：记录质量分数、熔断决策、降级动作、导航事务状态到 rosbag2；支持反事故归因（是数据质量差导致误执行，还是护盾失效？）。
10. **多源时钟与 TF 对齐**：跨源消息按 ROS2 时间戳与时钟同步（PTP/chrony）对齐，误差 $>\tau_{clk}$ 时标记该源质量为 0 并熔断。

**形式化框架（续 1–67，新增 68–86）**：

68. **多源数据质量流**：$\mathcal Q_t=\{(s,q_t^{(s)},\varsigma_t^{(s)},\Delta^{clk}_t^{(s)})\}_{s\in\mathcal S}$，$\mathcal S=\{\text{evt},\text{frm},\text{imu},\text{odom},\text{tf},\text{asr},\text{kws}\}$，$q_t^{(s)}\in[0,1]$ 为源 $s$ 在时刻 $t$ 的质量分数，$\varsigma_t^{(s)}=t-\mathrm{stamp}_t^{(s)}$ 消息年龄，$\Delta^{clk}_t^{(s)}$ 时钟偏差；质量向量 $\mathbf q_t=[q_t^{(s)}]_{s\in\mathcal S}$。
69. **源质量估计**：$q_t^{(s)}=f_q(\text{miss}_t^{(s)},\text{jitter}_t^{(s)},\text{skew}_t^{(s)},\text{occl}_t^{(s)},\text{conf}_t^{(s)})$，其中 $\text{miss}$ 缺失率、$\text{jitter}$ 延迟抖动、$\text{skew}$ 时钟偏差、$\text{occl}$ 遮挡/强光/运动模糊、$\text{conf}$ ASR/接地置信度；$q_t^{(s)}<\tau_q^{(s)}$ 触发源熔断 $\mathrm{mute}_t^{(s)}=1$。
70. **数据质量熔断与降级**：降级状态 $g_t\in\{G_0^{norm},G_1^{single},G_2^{multi},G_3^{conserv},G_4^{minrisk}\}$；$G_1$ 单源熔断→退回冗余模态（evt↔frm）或保守参数；$G_2$ 多源熔断→仅 KWS 旁路 + 最后安全动作；$G_3$ 冻结新事务；$G_4$ 最小风险停靠/蹲伏；恢复需连续 $N_{rec}$ 步 $\mathbf q_t\ge\boldsymbol\tau_q$ 且契约健康 $h_t=1$。
71. **自主导航事务**：ROS2 action 导航事务 $X_t^{nav}=(\mathrm{id},\mathrm{goal},\mathrm{priority},\mathrm{ttl},\mathrm{deadline},\rho^g,\mathrm{precond},\mathrm{cancel\_token},\mathrm{safety\_class},\mathrm{state})$；目标 $\mathrm{goal}$ 可来自语音事务或导航栈；接受条件含 TTL、前置条件（局部成本图可用、TF2 基座到地图变换有效）、未取消；新安全语音/导航目标可抢占并取消旧 goal。
72. **导航-机构联合工具调用**：$\mathcal T^{nav}:(z_t,\mathbf q_t,P_t,\eta_t,\phi_t,\rho^g,\ell_t)\to(m_t,\pi_t,\mathrm{act}_t)$，其中 $\rho^g$ 为全局路径，$\ell_t$ 局部成本图；$\mathrm{act}_t\in\{\text{execute},\text{replan},\text{hold},\text{cancel}\}$；质量低时 $\pi_t$ 取保守子集（降速、蹲伏、原地等待）。
73. **全局/局部规划器**：全局规划器 $\pi^{g}:\ell_t,\text{start},\text{goal}\to\rho^g$（A*/Dijkstra/NAV2 全局规划器，布尔/代价地图）；局部规划器 $\pi^{l}:\rho^g,\eta_t,\mathbf q_t,P_t\to c_t^{l}$（局部 DWA/TEB，动态窗口与避障）；局部输出与机构参数 $\pi_t$ 联合。
74. **数据质量驱动护盾**：痛点分数扩展为 $P_t=\text{MLP}_p([\delta_t;u_t;d^{bdy}_t;\iota_t;\|\eta_t\|;\bar q_t])$，$\bar q_t=\min_s q_t^{(s)}$ 或加权平均；$\bar q_t<\tau_q^{shield}$ 时提高护盾敏感度（$\tau_P,\tau_\eta$ 下调），强制保守子集。
75. **真机评测记录**：rosbag2 话题集 $\mathcal B^{rt}=\{\text{/sensors/*},\text{/voice/*},\text{/tf},\text{/odom},\text{/quality/*},\text{/safety/shield},\text{/nav/transaction},\text{/control/cmd},\text{/sys/contract_health}\}$，统一时间基准 $t^{ros}$；离线回放 $\mathcal R$ 支持确定性决策链重建与反事实评估。
76. **sim-to-real 差距量化**：$\Delta_{sr}=\mathbb E[\text{TaskFail}_{real}-\text{TaskFail}_{sim}\mid \text{相同场景配置}]$；真机失效率与数据质量相关性 $\mathrm{Corr}(\text{Fail}_t,\bar q_t)$；质量分低于 $\tau_q$ 时的条件失效率 $\Pr[\text{fail}\mid \bar q_t<\tau_q]$。
77. **ROS2 契约质量扩展**：边契约 $q_e=(\text{reliability},\text{durability},\text{deadline},\text{liveliness},\text{history},\text{depth},\text{miss}_{max},\text{jitter}_{max},\text{skew}_{max})$；契约健康 $h_t=\bigwedge_e\mathbb 1[\text{QoS及质量字段满足}]$。
78. **少样本原型质量门控更新**：支撑集 $S^{nav}=\{(\mathcal H^i,\mathbf q^i,z^i,\Gamma^i,r^i)\}_{i=1}^{K}$；仅当 $\min_s q_t^{(s)}\ge\tau_q^{upd}$、$\rho_t\ge\tau_{upd}$、任务成功、无误执行时允许增量更新；保留最近 $N$ 条可回滚。
79. **实时预算与质量联动**：$T_{max}^{(s)}=T_{max}\cdot(1+\lambda_q(1-q_t^{(s)}))$ 对非安全路径放宽，但安全旁路 $D_{stop}$ 保持硬实时；超时惩罚 $\mathcal L_{real}$ 与质量分联动。
80. **审计与反事实回放**：记录质量分数、熔断/降级事件、护盾裁决、导航事务状态；反事实问题「若将低质量源熔断提前 $k$ 步，碰撞概率如何变化？」形成回归测试集。
81. **联合损失扩展**：$\mathcal L=\mathcal L_{det}+\beta\mathcal L_{consist}+\gamma_r\mathcal L_{ratio}+\lambda_{fs}\mathcal L_{fs}+\lambda_{int}\mathcal L_{intent}+\lambda_p\mathcal L_{pain}+\lambda_\eta\mathcal L_\eta+\lambda_G\mathcal L_{grasp}+\lambda_{asr}\mathcal L_{asr}+\lambda_{gnd}\mathcal L_{ground}+\lambda_{dlg}\mathcal L_{dialogue}+\lambda_{sf}\mathcal L_{firewall}+\lambda_{aud}\mathcal L_{audit}+\lambda_q\mathcal L_{q}+\chi\mathcal L_{real}+\lambda_{voice}\mathcal L_{voice}+\lambda_{nav}\mathcal L_{nav}$，其中 $\mathcal L_q=\mathbb E[(q_t^{(s)}-\hat q_t^{(s)})^2]$ 质量估计监督，$\mathcal L_{nav}$ 导航任务完成与规划一致性损失。
82. **学习目标**：$\max_{\xi,\phi,\theta,\psi,\kappa,\dots}\mathbb E[\sum_t\gamma^t r_t]$，约束：安全护盾优先于语言与导航、$L_p\le D_p$、数据质量熔断不变量、事务 TTL/取消不变量、少样本原型质量门控。

**下轮遗留**：
- 跨机器人/多源时钟同步（PTP vs NTP 精度）与分布式数据质量一致性；
- 对抗性传感器干扰（强光遮蔽事件相机、超声波干扰麦克风、GPS 欺骗）下的质量估计鲁棒性；
- 语音与导航目标冲突时的优先级仲裁（「去厨房」vs 突发动态障碍）；
- 真机电池/热约束与长时间自主导航的质量衰减；
- 少样本原型在真机长尾场景（罕见地形、罕见口音）下的漂移与回滚触发条件；
- 反事实回放的因果识别假设（无未观测混淆）在真机系统中的可验证性；
- 多语言/方言语音与跨文化导航手势的数据质量基准。

**本轮最大风险**：数据质量估计自身存在延迟与误报（例如在遮挡刚开始时质量分仍为高，或轻微抖动被误判为熔断导致过度保守频繁降级），若质量熔断与护盾降级不同步，机器人可能基于已退化但未被及时标记的传感器数据执行导航/抓取事务，在护盾来得及响应前造成碰撞或倾覆；需通过多源交叉验证、质量分平滑与保守的熔断滞后缓解。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# QNAV-ROL: Quality-aware Autonomous Navigable Reconfigurable Locomotion Online Verification

## 0. 算法正式定义

### 0.1 符号定义扩展

| 符号 | 解释 |
|---|---|
| $\mathcal M=\{m_1,\dots,m_K\}$ | 机构模式空间（轮/腿/混合/蹲伏） |
| $m_t\in\mathcal M$ | 时刻 $t$ 当前机构模式 |
| $\mathcal Z=\{z_1,\dots,z_L\}$ | 意图空间（高速巡航/穿越缝隙/负重平地/躲避障碍/目标点导航/回充） |
| $z_t\in\mathcal Z$ | 时刻 $t$ 推断的任务意图 |
| $o_t\in\mathcal I$ | 帧相机图像观测（固定帧率，如 30Hz） |
| $E_t=\{(x_i,y_i,t_i,p_i)\}_{i=1}^{N_t}$ | 事件相机异步事件流 |
| $p_t\in\mathbb R^{d_p}$ | 本体感受（关节/IMU/接触力） |
| $s_t=(o_t,E_t,p_t,m_t)$ | 状态 |
| $c_t$ | 任务提示（目标位置、任务类型标签） |
| $u^{cmd}_t$ | 人机指令（自然语言/按键/手势编码） |
| $\tau_{t-w:t}$ | 最近 $w$ 步轨迹上下文 |
| $g_\xi:E_t\to\phi^{evt}_t\in\mathbb R^{d_{evt}}$ | 事件编码器 |
| $h_\phi:o_t\to\phi^{frm}_t\in\mathbb R^{d_{frm}}$ | 帧检测器（RoIPool 语义特征） |
| $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))\in[0,1]$ | 数据配比门控（事件权重） |
| $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t\in\mathbb R^{d_{det}}$ | 融合语义特征 |
| $e_\kappa:(c_t,\tau_{t-w:t},u^{cmd}_t)\to z_t,\rho_t$ | 意图编码器，输出意图与置信度 $\rho_t\in[0,1]$ |
| $\delta_t=\|\phi^{evt}_t-\phi^{frm}_t\|^2$ | 模态分歧（事件-帧特征距离） |
| $u_t$ | 融合特征不确定性 |
| $d^{bdy}_t$ | 到模式决策边界的距离 |
| $\iota_t$ | 接触不稳定信号 |
| $\eta_t\in\mathbb R^2$ | 动态避障信号，$\|\eta_t\|$ 表征动态障碍接近程度，$arg(\eta_t)$ 表征相对运动方向 |
| $\bar q_t=\min_{s\in\mathcal S}q_t^{(s)}$ | 最小源数据质量分数 |
| $P_t=\text{MLP}_p([\delta_t;u_t;d^{bdy}_t;\iota_t;\|\eta_t\|;\bar q_t])\in[0,1]$ | 痛点分数（失效风险），追加数据质量维度 |
| $\mathcal T^{nav}:(z_t,\mathbf q_t,P_t,\eta_t,\phi_t,\rho^g,\ell_t)\to(m_t,\pi_t,\mathrm{act}_t)$ | 导航-机构联合工具调用函数 |
| $\rho^g$ | 全局规划器输出的可行路径 |
| $\ell_t$ | 局部成本图 |
| $X_t^{nav}$ | 导航 ROS2 action 事务 |
| $g_t\in\{G_0^{norm},G_1^{single},G_2^{multi},G_3^{conserv},G_4^{minrisk}\}$ | 数据质量降级状态 |
| $T_{max}$ | 实时计算预算上限（ms） |
| $\chi>0$ | 实时惩罚系数 |
| $\tau_q,\tau_q^{(s)},\tau_q^{shield},\tau_q^{upd}$ | 数据质量熔断/护盾/更新阈值 |

### 0.2 算法步骤

**算法 1：QNAV-ROL 端到端训练与执行**
```
输入：模式空间 M、意图空间 Z（含导航意图）、重构代价 C_reconf、折扣 γ、
      少样本数 K_s、痛点阈值 τ_P、意图置信度阈值 τ_z、动态避障阈值 τ_η、
      数据质量阈值 τ_q、实时预算 T_max、实时惩罚系数 χ、
      导航事务 TTL 与取消令牌
输出：(ξ*, φ*, θ*, ψ*, κ*, 𝒯^{nav}*)

1. 初始化：g_ξ、h_φ、π_θ、π_ψ、e_κ、MLP_p、M_η、𝒯^{nav}、全局规划器 π^g、
   局部规划器 π^l、质量估计器 f_q 随机或预训练；
   重放缓冲区 B=∅；事件缓存 Q_evt=∅；少样本支撑集 S^{nav}=∅；
   降级状态 g_t=G_0^{norm}
2. 主循环（每轮 episode）：
   for episode = 1,2,... do:
      重置环境，获得 o_0, E_0, p_0, m_0，任务提示 c_0，人机指令 u^{cmd}_0，
      导航目标 goal_0（来自语音事务或导航栈）
      for t = 0,1,...,T do:
         a) 双模感知：事件窗 E_t→体素化 V_t→$\phi^{evt}_t=g_\xi(V_t)$；
            帧感知 $D_t=h_\phi(o_t)$，$\phi^{frm}_t=\text{RoIPool}(D_t)$
         b) 模态可靠性与配比：$\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))$；
            $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$；
            $u_t=\alpha_t(1-\alpha_t)\|\phi^{evt}_t-\phi^{frm}_t\|^2+\mathcal H(\pi_\theta)$
         c) 动态避障估计：$\eta_t = M_\eta(\mathcal{V}_t^{evt})$
         d) 多源数据质量估计：对 $s\in\mathcal S$ 估计 $q_t^{(s)}=f_q(\cdot)$，
            合成 $\mathbf q_t$ 与 $\bar q_t=\min_s q_t^{(s)}$；$q_t^{(s)}<\tau_q^{(s)}$ 置 $\mathrm{mute}_t^{(s)}=1$
         e) 意图理解：$(z_t,\rho_t)=e_\kappa(c_t,\tau_{t-w:t},u^{cmd}_t,goal_t)$
         f) 痛点分析：$\delta_t=\|\phi^{evt}_t-\phi^{frm}_t\|^2$，
            $d^{bdy}_t=\text{dist}(\phi_t,\partial\pi_\theta)$，
            $P_t=\text{MLP}_p([\delta_t;u_t;d^{bdy}_t;\iota_t;\|\eta_t\|;\bar q_t])$
         g) 数据质量降级：根据熔断源数与 $\bar q_t$ 设定 $g_t$；
            $G_1$→退回冗余模态或保守参数；$G_2$→仅 KWS 旁路+最后安全动作；
            $G_3$→冻结新导航/语音事务；$G_4$→最小风险停靠/蹲伏
         h) 全局/局部规划：$\rho^g=\pi^g(\ell_t,\text{start},\text{goal}_t)$；
            $c_t^{l}=\pi^l(\rho^g,\eta_t,\mathbf q_t,P_t)$
         i) 工具调用：$(m_t,\pi_t,\mathrm{act}_t)=\mathcal T^{nav}(z_t,\mathbf q_t,P_t,\eta_t,\phi_t,\rho^g,\ell_t)$
            若 $P_t>\tau_P$ 或 $\|\eta_t\|>\tau_\eta$ 或 $\bar q_t<\tau_q^{shield}$ 或 $t_{compute}>T_{max}$：
               𝒯^{nav} 强制重定向至保守工具：$m_t\leftarrow m_{safe}$，$\pi_t\leftarrow\pi_{safe}$，
               $\mathrm{act}_t\leftarrow\text{hold}$ 或 $\text{cancel}$
         j) 安全护盾/保守回退：若 $P_t>\tau_P$ 或 $\rho_t<\tau_z$ 或 $g_t\in\{G_3,G_4\}$：
            冻结模式切换 $\mu_t=m_t$，或回退蹲伏/低速轮；门控置信度降低
            否则 $\mu_t=\arg\max_{m\in\mathcal M}\pi_\theta^{(S)}(m|p_t,\phi_t,z_t)$
         k) 少样本适配（训练期）：若累积高质量成功片段≥K_s 且 $\bar q_t\ge\tau_q^{upd}$，
             构建支撑集 S^{nav}，经内环梯度步更新 $\theta,\kappa$ 于 S^{nav}，得 $\pi_\theta^{(S)}$
         l) 机构重构：若 $\mu_t\ne m_t$ 且 通过护盾与冷却：重构，$m_{t+1}\leftarrow\mu_t$，
             支付 $C_{reconf}(m_t,\mu_t)$；否则 $m_{t+1}\leftarrow m_t$
         m) 运动控制：$c_t=\pi_\psi(s_t,\mu_t,z_t,c_t^{l},\pi_t)$，执行（受导航事务 TTL/取消令牌约束）
         n) 环境交互：执行 $c_t$，观测 $r_{task}$、(o_{t+1},E_{t+1},p_{t+1})、结束标志
         o) 奖励：$r_t=r_{task}-\lambda C_{reconf}(m_t,\mu_t)-\eta u_t-\zeta P_t-\chi\cdot\mathcal L_{real}(t_{compute},T_{max})
             -\lambda_q(1-\bar q_t)-\lambda_{stale}\mathbb 1[\text{stale/cancelled executed}]$
         p) 存储：$\mathcal B\leftarrow\mathcal B\cup\{(s_t,\phi^{evt}_t,\phi^{frm}_t,\alpha_t,z_t,P_t,\eta_t,\bar q_t,\mu_t,c_t,r_t,u_t,s_{t+1},g_t)\}$
      end for
      q) 策略更新：PPO/actor-critic 联合更新 θ, ψ
      r) 意图编码器更新：最大化意图-任务互信信息，最小化后验坍缩
      s) 少样本微调：仅高质量成功轨迹弱监督，损失 $\mathcal L=...+\lambda_q\mathcal L_q+\lambda_{nav}\mathcal L_{nav}+\chi\mathcal L_{real}$
      t) 实时预算记录：$t_{compute}$ 记入 episode 累计
   end for
3. 返回 (ξ*,φ*,θ*,ψ*,κ*, 𝒯^{nav}*)

**算法 2：在线执行（推理）**
```
输入：(o_t,E_t,p_t,m_t,c_t,u^{cmd}_t,goal_t,τ_{t-w:t})、已训练 (g_ξ,h_φ,e_κ,M_η,f_q,𝒯^{nav},π_θ^{(S)},π_ψ)

1. $\phi^{evt}_t=g_\xi(\text{VoxelGrid}(E_t))$；$\phi^{frm}_t=\text{RoIPool}(h_\phi(o_t))$
2. $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))$；
   $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$
3. $\eta_t=M_\eta(\mathcal{V}_t^{evt})$；多源质量 $q_t^{(s)}=f_q(\cdot)$，$\bar q_t=\min_s q_t^{(s)}$
4. $(z_t,\rho_t)=e_\kappa(c_t,\tau_{t-w:t},u^{cmd}_t,goal_t)$
5. 痛点 $P_t=\text{MLP}_p([\|\phi^{evt}_t-\phi^{frm}_t\|^2;u_t;d^{bdy}_t;\iota_t;\|\eta_t\|;\bar q_t])$
6. 质量降级设定 $g_t$；若 $g_t\in\{G_3,G_4\}$ 冻结新事务/保守停靠
7. 全局/局部规划：$\rho^g=\pi^g(\cdot)$，$c_t^{l}=\pi^l(\cdot)$
8. 工具调用：$(m_t,\pi_t,\mathrm{act}_t)=\mathcal T^{nav}(z_t,\mathbf q_t,P_t,\eta_t,\phi_t,\rho^g,\ell_t)$
   若 $P_t>\tau_P$ 或 $\|\eta_t\|>\tau_\eta$ 或 $\bar q_t<\tau_q^{shield}$ 或 计算超时：
      强制重定向至保守工具：$m_t\leftarrow m_{safe}$，$\pi_t\leftarrow\pi_{safe}$，$\mathrm{act}_t\leftarrow\text{hold}$
9. 若 $P_t>\tau_P$ 或 $\rho_t<\tau_z$：$\mu_t\leftarrow m_t$（冻结）/回退蹲伏低速；
   否则 $\mu_t=\arg\max_{m\in\mathcal M}\pi_\theta^{(S)}(m|p_t,\phi_t,z_t)$
10. 若 $\mu_t\ne m_t$ 且 满足冷却/护盾：重构到 $\mu_t$
11. $c_t=\pi_\psi((o_t,E_t,p_t,m_{t+1}),\mu_t,z_t,c_t^{l},\pi_t)$；输出 $c_t$
12. 若 $t_{compute}>T_{max}$：记录超时惩罚，触发软惩罚而非硬性回退
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 事件体素化 | $O(N_t)$ | $O(d_x d_y d_t\cdot C)$ | |
| 事件编码 $g_\xi$ | $O(C_{evt})$ | $O(d_{evt})$ | |
| 帧检测 $h_\phi$ | $O(C_{det})$ | $O(d_{frm})$ | 检测器主导 |
| 动态避障 $M_\eta$ | $O(C_\eta)$ | $O(d_\eta)$ | 轻量光流网络 |
| 意图编码 $e_\kappa$ | $O(C_{int})$ | $O(d_z)$ | Transformer/GRU |
| 多源质量估计 $f_q$ | $O(|\mathcal S|)$ | $O(|\mathcal S|)$ | 每源常时量统计 |
| 模态可靠性 | $O(d_x d_y)$ | $O(1)$ | |
| 数据配比门控 | $O(d_{evt}+d_{frm})$ | $O(1)$ | |
| 特征融合 | $O(d_{det})$ | $O(d_{det})$ | |
| 痛点探测 MLP_p | $O(d_{pain})$ | $O(1)$ | 追加 $\bar q_t$ 维度 |
| 全局规划 $\pi^g$ | $O(V+E\log V)$ | $O(V+E)$ | A*/Dijkstra，V 为栅格节点 |
| 局部规划 $\pi^l$ | $O(C_{l})$ | $O(d_{l})$ | DWA/TEB 动态窗口 |
| 工具调用 $\mathcal T^{nav}$ | $O(d_z+d_{det}+\|\eta_t\|+|\mathcal S|)$ | $O(1)$ | 原型匹配 + 参数解码 |
| 少样本原型匹配 | $O(K_s\cdot d_z)$ | $O(K_s\cdot d_z)$ | $K_s\le5$ |
| 机构策略 | $O(d_p+d_{det}+d_z+K)$ | $O(K)$ | |
| 运动控制 | $O(d_{ctrl})$ | $O(d_{ctrl})$ | |
| 重构决策 | $O(K)$ | $O(1)$ | |
| 策略更新（PPO） | $O(B(d_p+d_{det}+d_z+d_c))$ | $O(BT)$ | |

单步推理总复杂度：$O(C_{evt}+C_{det}+C_\eta+C_{int}+|\mathcal S|+d_{det}+d_z+K_s d_z+(V+E\log V)+C_l+d_p+K+d_{ctrl})$，由事件编码、帧检测、动态避障、意图编码、全局规划主导（前四者可并行异步，全局规划在慢环运行）。

### 0.4 正确性论证

**引理 1（意图-导航条件化模式充分性）**：若不同意图 $z$（含导航意图）对应可分离的最优机构-参数集合 $\mathcal M^*(z)$，且意图编码器 $e_\kappa$ 将任务提示/轨迹/指令/导航目标映射到可区分的 $z$，则存在工具调用 $\mathcal T^{nav*}$ 使 $\mathbb E[r_{task}]$ 在各意图下近似最大化。

**证明**：$\mathcal T^{nav}$ 条件化于 $(z_t,\mathbf q_t,P_t,\eta_t,\phi_t,\rho^g,\ell_t)$，等价于为每个意图-状态对学一个专用工具调用；意图可区分时，工具调用类并集覆盖各意图最优策略。

**引理 2（数据质量熔断的安全性）**：若 $q_t^{(s)}<\tau_q^{(s)}$ 蕴含源 $s$ 的观测失效概率上界 $\Pr[\text{fail}_s|q_t^{(s)}<\tau_q^{(s)}]\le\epsilon_q$，且多源熔断触发保守模式 $G_2$~$G_4$，则任一步基于脏数据的决策概率不超过 $\max(\epsilon_q,\epsilon_{shield})$，其中 $\epsilon_{shield}$ 为护盾失效率。

**证明**：熔断将失效源从感知管线剔除，退回冗余模态或保守动作；$G_3$ 冻结新事务防止脏数据形成新导航/语义指令；$G_4$ 最小风险停靠消除剩余执行风险。

**引理 3（导航-机构联合一致性）**：全局路径 $\rho^g$ 与局部输出 $c_t^{l}$ 在动态窗口内一致，且机构模式 $m_t$ 与参数 $\pi_t$ 由同一工具调用 $\mathcal T^{nav}$ 输出，则局部控制不会与全局路径产生冲突；若 $\|\eta_t\|>\tau_\eta$ 或 $P_t>\tau_P$，强制保守子集使路径偏差不超过安全缓冲。

**证明**：局部规划器在动态窗口内截取全局路径并考虑动态障碍 $\eta_t$；工具调用将机构重构与局部控制耦合，保证 $m_t,\pi_t$ 可在当前路径段上执行。

**引理 4（重构代价正则化）**：同 VERSA-ROL/DIR-ROL，$-\lambda C_{reconf}$ 上界切换频次；痛点项 $-\zeta P_t$ 与质量项 $-\lambda_q(1-\bar q_t)$ 进一步抑制在高失效风险/低数据质量状态下的不必要切换。

**定理 1（策略收敛）**：在有限 MDP、策略类足够表达、无偏优势估计、意图编码器可微、少样本内环步数有限、实时预算有限条件下，QNAV-ROL 联合更新收敛到 $J$ 的局部驻点。

**证明**：标准策略梯度定理；$\alpha_t,z_t,P_t,\eta_t,\bar q_t$ 均可微（$z_t$ 经 Gumbel-Softmax，$\eta_t,\bar q_t$ 经可微网络），内环少样本更新为有限步梯度下降，不破坏外环收敛；实时惩罚与质量项为软约束，不破坏梯度流。

**定理 2（实时性与质量保证）**：在有限时间horizon 内，QNAV-ROL 满足 $\Pr[t_{compute}>T_{max}]\le\epsilon_{real}$ 且 $\Pr[\text{决策基于熔断源}]\le\epsilon_q$。

**证明**：$\mathcal L_{real}$ 最小化超时期望；质量熔断阈值 $\tau_q^{(s)}$ 与降级阶梯确保脏数据不进入决策；硬性保守回退确保超时/低质量时不发生安全事故。

## 1. 算法设计细节

### 1.1 双模感知与数据质量（继承 FIP-ROL / VCL-ROL + 新增）

- 事件相机 DVS/ATIS，事件 $(x,y,t,p)$；体素网格/时间表面→轻量 3D-CNN/事件 Transformer，$d_{evt}=256$
- 帧检测器 YOLO/RT-DETR，RoIPool，$d_{frm}=256$
- 检测类别：障碍物、台阶、缝隙、斜坡、平地、行人、宠物
- 融合 $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$
- **数据质量估计 $f_q$**：对每源 $s$ 维护滑动窗口内的缺失率、延迟抖动、时钟偏差（ROS2 时间戳 vs 本地时钟）、遮挡/强光/运动模糊（帧）、ASR 置信（语音）、TF 可用率；输出 $q_t^{(s)}\in[0,1]$；质量向量 $\mathbf q_t$ 与 $\bar q_t=\min_s q_t^{(s)}$
- **动态避障模块 $M_\eta$**：事件运动历史体素→轻量 3D 事件 Transformer 或 SpyNet 光流→$\eta_t\in\mathbb R^2$

### 1.2 自主导航与导航-机构联合工具调用

- **导航意图空间**：$\mathcal Z$ 扩展为含目标点导航、回充、动态障碍规避等导航意图
- **全局规划器 $\pi^g$**：输入局部成本图 $\ell_t$、起点、目标，输出可行路径 $\rho^g$（NAV2 全局规划器/A*）
- **局部规划器 $\pi^l$**：输入 $\rho^g,\eta_t,\mathbf q_t,P_t$，输出局部控制指令 $c_t^{l}$（DWA/TEB，动态窗口与避障）；质量低时收缩动态窗口、降速
- **工具调用 $\mathcal T^{nav}$**：$(z_t,\mathbf q_t,P_t,\eta_t,\phi_t,\rho^g,\ell_t)\to(m_t,\pi_t,\mathrm{act}_t)$；语义部分由 $z_t,\rho^g$ 提供，感知部分由 $(\phi_t,\eta_t,\ell_t)$ 校验，安全部分由 $P_t,\bar q_t$ 判定；$P_t>\tau_P$ 或 $\|\eta_t\|>\tau_\eta$ 或 $\bar q_t<\tau_q^{shield}$ 时输出保守工具 $(m_{safe},\pi_{safe},\text{hold})$
- **工具参数先验**：由少样本支撑集 $S^{nav}$ 原型匹配决定；仅在 $\bar q_t\ge\tau_q^{upd}$ 的高质量段更新原型

### 1.3 数据质量熔断与降级阶梯

- $G_0^{norm}$：全源正常，常规执行
- $G_1^{single}$：单源熔断，退回冗余模态（evt↔frm）或保守参数（如仅帧、降速）
- $G_2^{multi}$：多源熔断，仅 KWS 旁路 + 最后已知安全动作，不执行新导航/语音事务
- $G_3^{conserv}$：冻结新事务，维持当前/最后安全模式
- $G_4^{minrisk}$：最小风险停靠/蹲伏/停止
- 恢复：连续 $N_{rec}$ 步 $\mathbf q_t\ge\boldsymbol\tau_q$ 且契约健康 $h_t=1$

### 1.4 实时预算约束与奖励修正

- **实时预算 $T_{max}$**：所有感知、质量估计、意图、痛点、规划、工具调用必须在 $T_{max}$ 内完成；全局规划在慢环异步运行，不阻塞控制循环
- **实时惩罚**：$\mathcal L_{real}=\max(0,t_{compute}-T_{max})\cdot\kappa$；损失中加入 $\chi\cdot\mathcal L_{real}$
- **奖励修正**：$r_t=r_{task}-\lambda C_{reconf}(m_t,\mu_t)-\eta u_t-\zeta P_t-\chi\mathcal L_{real}-\lambda_q(1-\bar q_t)-\lambda_{stale}\mathbb 1[\text{stale/cancelled executed}]$
- **质量联动预算**：$T_{max}^{(s)}=T_{max}\cdot(1+\lambda_q(1-q_t^{(s)}))$ 对非安全路径放宽，安全旁路 $D_{stop}$ 保持硬实时

### 1.5 联合损失

$$
\mathcal L=\mathcal L_{det}+\beta\mathcal L_{consist}+\gamma_r\mathcal L_{ratio}
+\lambda_{fs}\mathcal L_{fs}+\lambda_{int}\mathcal L_{intent}+\lambda_p\mathcal L_{pain}
+\lambda_\eta\mathcal L_\eta+\lambda_G\mathcal L_{grasp}+\lambda_{asr}\mathcal L_{asr}
+\lambda_{gnd}\mathcal L_{ground}+\lambda_{dlg}\mathcal L_{dialogue}
+\lambda_{sf}\mathcal L_{firewall}+\lambda_{aud}\mathcal L_{audit}
+\lambda_q\mathcal L_{q}+\chi\mathcal L_{real}+\lambda_{voice}\mathcal L_{voice}+\lambda_{nav}\mathcal L_{nav}
$$

- $\mathcal L_q=\mathbb E[(q_t^{(s)}-\hat q_t^{(s)})^2]$：数据质量估计监督损失
- $\mathcal L_{nav}$：导航任务完成与规划一致性损失（路径偏差、目标达成、动态避障成功率）
- $\mathcal L_{fs},\mathcal L_{intent},\mathcal L_{pain},\mathcal L_\eta,\mathcal L_{real}$ 同 DIR-ROL，$\mathcal L_{real}$ 与质量分联动
- 仅在高质量成功轨迹段加权 $\mathcal L_{det},\mathcal L_{intent},\mathcal L_{q}$

### 1.6 系统架构（集成数据质量、自主导航、真机评测）

```
帧图像 o_t (30Hz) ──→ [帧检测器 h_φ] ──→ φ^{frm}_t
事件流 E_t (异步, µs) ──→ [体素化] ──→ [事件编码 g_ξ] ──→ φ^{evt}_t
                                       │
                                       ├─→ [模态可靠性 ψ] ──→ [数据配比门控 α_t] ──→
                                       │                                                    ↓
                                       └──────────────────────── fused φ_t ─────────┐
本体感受 p_t ──────────────────────────────────────────────────────────────────────────────────────┤
任务提示 c_t ─────────────────────────┐                                                            ↓
最近轨迹 τ_{t-w:t} ───────────────────┤                                                        [工具调用 𝒯^{nav}] ──→ (m_t, π_t, act_t)
人机指令 u^{cmd}_t ───────────────────┤                                                        ↓
导航目标 goal_t ──────────────────────┤                                                        [局部规划 π^l] ──→ c_t^l
                                              [意图编码器 e_κ] ──→ (z_t, ρ_t) ──────────────────────┘
                                                                       │                                                            ↓
                                                                       └────────────────────────────────────→ [动态避障 M_η] ──→ η_t
                                                                       │                                                            ↓
                                                                     ┌─────────────────────┐                                       
                                                                     │  多源质量估计 f_q   │                                       
                                                                     │ [miss,jitter,skew,  │                                       
                                                                     │  occl,conf]→q_t^(s)│                                       
                                                                     └─────────────────────┘                                       
                                                                        ↓                                                         
                                                                        [降级状态机 g_t] ──→ m_{safe}/π_{safe}                                
                                                                        ↓                                                         
                                                                        [痛点探测 MLP_p] ──→ P_t                                 
                                                                        ↓                                                         
                                                                        [安全护盾/保守回退] ──→ m_{t+1}                                 
                                                                        ↓                                                         
                                                                        轮足机器人执行器 → 动作                                                               
[全局规划 π^g] ────────────────────────────────────────────────────────→ ρ^g ─────────────────────────────────────────────────┘
rosbag2 ──────────────────────────────────→ [/sensors/*, /voice/*, /tf, /odom, /quality/*, /safety/shield, /nav/transaction, /control/cmd, /sys/contract_health]
```

### 1.7 离线训练伪代码

```python
def qnav_rol_offline_training(env, M, Z, episodes, K_s, dt_evt, f_frm=30,
                              tau_P=0.7, tau_z=0.6, tau_eta=0.5, tau_q=0.5,
                              T_max=10, chi=0.1, n_adapt=3):
    event_encoder = init_event_encoder()      # g_ξ
    frame_detector = pretrain_detector()      # h_φ
    dyn_avoid_net = init_dyn_avoid_net()      # M_η
    quality_estimator = init_quality_estimator()  # f_q
    global_planner = init_global_planner()    # π^g
    local_planner = init_local_planner()      # π^l
    tool_call = init_tool_call_nav()          # 𝒯^{nav}
    ratio_gate = init_ratio_gate()            # α_t MLP
    intent_encoder = init_intent_encoder()    # e_κ
    prototype_module = PrototypeModule()      # μ_z
    pain_detector = init_pain_detector()      # MLP_p (6维输入，含 q)
    mode_policy = ModePolicy()                # π_θ
    controller = Controller()                 # π_ψ
    buffer = ReplayBuffer()
    event_cache = AsyncEventCache(window=dt_evt)
    support_set = []                          # S^{nav}，少样本支撑集
    real_budget_sum = 0

    for ep in range(episodes):
        obs = env.reset()          # o_0, p_0, m_0, c_0, u^cmd_0, goal_0
        tau_hist = deque(maxlen=w)
        m = "wheel"
        g_t = "G0_norm"
        S = build_support(support_set, K_s)   # 少样本支撑集
        mode_policy_S = adapt_inner_loop(mode_policy, S, n_adapt)  # π_θ^{(S)}
        episode_real_budget = 0

        while not done:
            E_win = event_cache.latest_window()
            phi_evt = event_encoder(voxel_grid(E_win))
            if frame_tick():
                D = frame_detector(obs.image)
                phi_frm = RoIPool(D)
            psi_evt = event_reliability(E_win, obs.imu)
            psi_frm = frame_reliability(obs.image)
            alpha = sigmoid(ratio_gate(concat(psi_evt, psi_frm)))
            phi = alpha * phi_evt + (1 - alpha) * phi_frm
            u = alpha * (1 - alpha) * norm(phi_evt - phi_frm)^2 + entropy(mode_policy_S)
            eta = dyn_avoid_net(motion_history_evts(E_win, dt_evt))
            # 多源数据质量估计
            q_vec = quality_estimator(obs.sensors)  # q_t^(s) for s in S
            q_bar = min(q_vec.values())
            episode_real_budget += compute_inference_time()
            # 意图理解（含导航目标）
            z, rho = intent_encoder(obs.task_cue, tau_hist, obs.cmd, obs.goal)
            # 痛点分析
            delta = norm(phi_evt - phi_frm)^2
            d_bdy = distance_to_boundary(phi, mode_policy_S)
            iota = contact_instability(obs.contact_force, obs.imu)
            P = pain_detector(concat(delta, u, d_bdy, iota, norm(eta), q_bar))
            # 数据质量降级
            g_t = degradation_state(q_vec, q_bar, tau_q)
            if g_t in ("G3_conserv", "G4_minrisk"):
                mu = m  # 冻结
                if g_t == "G4_minrisk":
                    m = "crouch"  # 最小风险停靠
            else:
                # 全局/局部规划
                rho_g = global_planner(obs.costmap, obs.start, obs.goal)
                c_l = local_planner(rho_g, eta, q_vec, P)
                # 工具调用
                m_tool, pi_tool, act = tool_call(z, q_vec, P, eta, phi, rho_g, obs.costmap)
                if P > tau_P or norm(eta) > tau_eta or q_bar < tau_q or episode_real_budget > T_max:
                    m_tool = "crouch"
                    pi_tool = "stop"
                    act = "hold"
                # 保守回退 / 冻结切换
                if P > tau_P or rho < tau_z or g_t in ("G3_conserv",):
                    mu = m  # 冻结
                    if P > tau_P and is_risky_mode(m):
                        m = "crouch"
                else:
                    mu = mode_policy_S(concat(obs.proprio, phi, z))
            if mu != m and cooldown_ok() and shield_ok():
                m = mu
            c = controller(obs, m_tool, z, c_l, pi_tool, act)
            next_obs, r_task, done = env.step(c)
            tau_hist.append((obs, c, r_task))
            r = (r_task - lambda_ * reconfig_cost(m_prev, m) - eta_ * u
                 - zeta * P - chi * max(0, episode_real_budget - T_max) * kappa
                 - lambda_q * (1 - q_bar)
                 - lambda_stale * int(stale_or_cancelled_executed))
            buffer.push(obs, phi_evt, phi_frm, alpha, z, P, eta, q_bar, mu, c, r,
                        u, next_obs, eta.norm(), episode_real_budget, g_t)
            obs = next_obs

        ppo_update(buffer, mode_policy, controller)
        update_intent_encoder(buffer, intent_encoder)
        succ = buffer.successful_high_quality_trajectories()  # q_bar >= tau_q_upd
        support_set = select_support(succ, K_s)
        finetune(succ,
                 loss=L_det + beta*L_consist + gamma_r*L_ratio
                      + lambda_fs*L_fs + lambda_int*L_intent + lambda_p*L_pain
                      + lambda_eta*L_eta + lambda_q*L_q + chi*L_real
                      + lambda_voice*L_voice + lambda_nav*L_nav)
        real_budget_sum += episode_real_budget

    return event_encoder, frame_detector, dyn_avoid_net, quality_estimator, \
           global_planner, local_planner, tool_call, ratio_gate, \
           intent_encoder, prototype_module, pain_detector, \
           mode_policy, controller
```

### 1.8 异步对齐与部署（继承 FIP-ROL / VCL-ROL + 新增）

- 事件流 µs 级异步，帧 30Hz 同步：事件缓存滑动窗口 $\Delta t_{evt}$，控制循环读取最新事件窗与最新帧
- 门控 $\alpha_t$ 与意图 $z_t$ 以模式决策频率（5–10Hz）更新，控制 $c_t$ 高频执行（100–1000Hz）
- 动态避障 $\eta_t$ 与多源质量 $\mathbf q_t$ 以事件运动历史/传感器频率（10–20Hz）更新，低于控制频率但高于 episode 级统计
- 事件-帧-里程计-TF2 时戳对齐：硬件时间戳 + ROS2 时钟同步（PTP/chrony），误差 $>\tau_{clk}$ 时标记该源质量为 0 并熔断
- 少样本推理：支撑集 $S^{nav}$ 预计算各意图原型 $\mu_z$，在线仅做最近原型匹配，开销 $O(K_s d_z)$ 可忽略
- 工具调用 $\mathcal T^{nav}$ 在线开销 $O(d_z+d_{det}+\|\eta_t\|+|\mathcal S|)$，通过原型匹配与参数解码并行加速
- 实时预算监控：每轮记录 $t_{compute}$，若累计超额则在 episode 末调整 $\chi$ 或触发预算降级策略
- 语音双通路：旁路 KWS 优先级最高，主通路 ASR + 意图推理在 $T_{max}$ 内完成；超时/低质量则主通路回退至旁路保守动作
- 真机评测：rosbag2 统一时间基准记录所有源、质量分数、熔断/降级事件、护盾裁决、导航事务状态、控制指令；支持离线确定性回放与反事实评估

## 3. 实验设计

### 3.1 消融实验

| 变体 | 感知 | 意图 | 少样本 | 动态避障 | 数据质量 | 实时预算 | 工具调用 | 自主导航 | 语音交互 | 预期效果 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 (DIR-ROL 基线) | 事件+帧 | 否 | 否 | 是 | 否 | 否 | 否 | 否 | 否 | 新任务适配慢，无数据质量闭环 |
| B1 + 意图 | 事件+帧 | 是 | 否 | 是 | 否 | 否 | 否 | 否 | 否 | 相同感知下不同意图选不同模式 |
| B2 + 少样本 | 事件+帧 | 否 | 是 | 是 | 否 | 否 | 否 | 否 | 否 | K-shot 快速适配新任务 |
| B3 + 数据质量 | 事件+帧 | 否 | 否 | 是 | 是 | 否 | 否 | 否 | 否 | 传感器退化下自动降级，减少误判 |
| B4 + 实时预算 | 事件+帧 | 否 | 否 | 是 | 否 | 是 | 否 | 否 | 否 | 在 T_max 约束下策略学习收敛 |
| B5 + 工具调用 | 事件+帧 | 是 | 是 | 是 | 否 | 否 | 是 | 否 | 否 | 模式决策可解释，参数可调 |
| B6 + 自主导航 | 事件+帧 | 是 | 是 | 是 | 否 | 否 | 是 | 是 | 否 | 目标点导航与机构重构联合 |
| B7 + 语音交互 | 事件+帧 | 是 | 是 | 是 | 否 | 否 | 是 | 是 | 是 | 语音指令与导航意图显式耦合 |
| B8 (QNAV-ROL 完整) | 事件+帧 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 最全：数据质量+自主导航+实时+语音 |
| B9 + 真机评测 | 事件+帧 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 真机 rosbag2 回放、sim-to-real 差距量化、回归测试 |

### 3.2 评估指标

1. 主指标：任务完成率、平均能耗（J/m）、机构切换次数、摔倒/失效次数、动态障碍规避成功率、少样本适配轮数
2. 数据质量指标：各源质量分数 AUC（真阳性 vs 误报熔断）、熔断与真机失效的相关性 $\mathrm{Corr}(\text{Fail}_t,\bar q_t)$、低质量条件失效率 $\Pr[\text{fail}\mid\bar q_t<\tau_q]$、质量分平滑后的降级抖动次数
3. 自主导航指标：目标达成率、路径偏差、局部规划重规划次数、动态避障成功率、导航事务取消/TTL 过期率、机构-路径一致率
4. 实时指标：单步推理时长均值/最大值、$\Pr[t_{compute}>T_{max}]$、实时惩罚项 $\mathcal L_{real}$ 轨迹、超时触发次数与任务进展权衡
5. 语音交互指标：语音意图预测准确率、语音-感知冲突检出率、澄清触发次数与有效性
6. 真机评测指标：sim-to-real 差距 $\Delta_{sr}$、rosbag2 回放决策链一致率、反事实评估覆盖的事故场景数、真机回归测试通过率
7. 抗干扰：运动模糊/强光/暗/遮挡/传感器噪声下的成功率、sim-to-real 迁移损耗、动态避障在遮挡下的退化程度

### 3.3 实验协议

- 仿真：Isaac Gym 可重构轮足平台，$\mathcal M=\{$轮、腿、混合、蹲伏$\}$，$\mathcal Z=\{$高速巡航、穿越缝隙、负重平地、躲避障碍、目标点导航、回充$\}$
- 动态障碍协议：引入 1–3 m/s 移动障碍（圆柱体/人形），随机起始位置和时间；评估动态避障检测率与规避成功率
- 数据质量协议：注入传感器缺失、延迟抖动、时钟偏差、遮挡、强光、运动模糊、ASR 低置信；评估质量估计 AUC 与降级时机
- 少样本协议：每新任务只给 $K_s\in\{1,3,5\}$ 条标注成功轨迹作为支撑集，其余在线探索；仅在高质量段更新原型
- 实时协议：人为引入计算延迟（模拟硬件负载、线程竞争），设定 $T_{max}\in\{5,10,15\}$ ms，评估不同预算下的任务完成率与安全率
- 语音协议：远场麦克风阵列输入，电视/人声噪声干扰；评估语音意图在动态避障触发下的鲁棒性
- 干扰场景：运动模糊、光照突变、镜头遮挡、传感器高斯/椒盐噪声、事件背景噪声、动态障碍速度突变、Wi-Fi 抖动导致 TF2 超时
- 痛点基准：人工标注失败前兆片段、动态避障前兆片段、低质量前兆片段，评估痛点探测器与质量估计器 AUC
- 每设置 5 种子 × 100 episodes，95% bootstrap CI，Wilcoxon 配对检验
- 真机：2–3 台开源硬件轮足样机，选装事件相机与帧相机，人机指令通过自然语言/按键输入，语音通过远场麦克风阵列；rosbag2 记录全链路；离线回放与反事实评估构成回归测试集

## 4. 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 数据质量估计延迟/误报 | 质量分在遮挡刚开始时仍为高，或轻微抖动被误判熔断导致过度保守频繁降级 | 多源交叉验证、质量分平滑、保守熔断滞后、降级阶梯滞后恢复 | 极端场景下残余误判或过度保守 |
| 单源退化未被及时熔断 | 基于已退化但未标记的传感器数据执行导航/抓取，护盾来不及响应 | 多源交叉验证、$\bar q_t=\min_s q_t^{(s)}$ 最小质量驱动护盾、$G_4$ 最小风险停靠 | 极端并发下残余碰撞/倾覆风险 |
| 导航-机构联合冲突 | 全局路径与局部控制/机构模式不一致，导致路径偏差或撞墙 | 局部规划器在动态窗口内截取全局路径，工具调用耦合机构与控制，超出安全缓冲强制保守 | 复杂窄通道下残余偏差 |
| 实时预算违约 | 计算超时频繁触发，任务进展受阻，过度保守频繁回退 | 软惩罚 $\mathcal L_{real}$、预算自适应、关键路径并行加速、安全旁路硬实时 | 极端硬件负载下残余超时 |
| 语音与导航目标冲突 | 语音指令与导航栈目标冲突（如「去厨房」vs 突发动态障碍），优先级仲裁不明 | 导航事务优先级 $P_0^{stop}>P_1^{safety}>P_2^{user}$，安全语音可抢占旧目标，TTL 过期自动丢弃 | 极端并发下优先级抖动 |
| 少样本支撑集污染 | 脏数据（低置信 ASR、遮挡视觉、失效 TF）污染原型，导致错误工具参数匹配 | 支撑集仅从高质量成功轨迹选取、去噪聚类、原型置信度加权、最近 $N$ 条可回滚 | 收敛后支撑集仍可能含边缘噪声样本 |
| sim-to-real 差距 | 仿真参数与真机传感器噪声、延迟、摩擦不一致，导致仿真成功真机失败 | rosbag2 真机记录与仿真同场景对比量化 $\Delta_{sr}$、域随机化、真机回归测试 | sim-to-real 差距不可完全消除 |
| 模块接口不兼容 | 版本升级或模块替换后接口契约不匹配，导致闭环破坏 | 版本化契约检查、兼容性层、热插拔默认保守模式、回退机制 | 非预期模块组合可能导致短时失效 |
| 多机器人时钟/质量一致性 | 跨机 DDS QoS 协商、时钟同步、分布式数据质量一致性 | PTP/chrony 时钟同步、跨机契约健康聚合、分布式降级 | 跨机网络分区下残余不一致 |

**当前方案最大风险**：数据质量估计自身存在延迟与误报，若质量熔断与护盾降级不同步，机器人可能基于已退化但未被及时标记的传感器数据执行导航/抓取事务，在护盾来得及响应前造成碰撞或倾覆；需通过多源交叉验证、质量分平滑与保守的熔断滞后缓解。
<!-- ARTIFACT:END -->