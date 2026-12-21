# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：痛点分析 / 少样本学习 / 意图理解）

> 检索日期：2026-12-21。本轮基于前人 EORL（双模异步感知、自适应数据配比门控、重构代价、安全护盾）积累，首次引入 FIP-ROL（Few-shot Intent-guided Pain-point Adaptive Reconfigurable Locomotion）：在 EORL 的事件+帧双模感知与检测→重构→控制闭环基础上，痛点分析显式定位高失效风险状态（模态分歧、不确定性峰值、模式边界附近、接触不稳定），意图理解引入隐性意图变量 z 从任务提示/历史轨迹/人机指令中推断并条件化模式选择，少样本学习通过元学习意图编码器与原型式模式策略在 K 条支撑轨迹内快速适应新任务/新环境/新模式，在保留 OSCAR 重构代价与安全护盾框架的同时，把决策主轴从“仅凭当前感知特征选模式”迁移到“基于推断意图与痛点感知的少样本自适应选模式”。

**本轮直觉与动机**：
- **痛点分析**：EORL 的核心痛点是（1）数据配比门控易坍缩至单模态，丧失互补冗余；（2）检测器微调依赖大量成功轨迹，样本效率低，难以快速适应新场景；（3）模式选择隐式编码任务意图，无显式意图建模，导致在同一感知下不同任务（如“穿越狭窄缝隙”vs“平地高速巡航”）可能做出相同模式决策，与真实意图不符；（4）高不确定性/模态分歧时缺乏显式的保守回退与意图重推机制。痛点分析应将这些失效前兆显式化，作为触发意图重推与保守模式的信号。
- **少样本学习**：真机部署下每轮交互代价高，无法承受 EORL 所需的大规模成功轨迹；需在 K 条（通常 K∈{1,3,5}）标注或成功支撑轨迹内，通过原型网络/MAML 风格内环适应，将意图编码器与模式策略快速迁移到新任务、新地形、新传感器噪声分布。
- **意图理解**：引入意图潜变量 z∈Z，由任务提示 c_t、最近窗口轨迹 τ_{t-w:t}、人机指令 u^cmd 经意图编码器 e_κ 推断；模式策略条件化为 π_θ(·|p_t, φ_t, z)，使相同感知下不同意图选择不同机构模式（如 z="穿越障碍"→腿模式，z="负重平地"→轮模式），并由痛点模块在 z 置信度低时触发保守蹲伏/停止。

**本轮核心判断**：
- **痛点感知与保守回退**：新增痛点探测器 MLP_p 持续评估四类痛点（模态分歧 δ_t=‖φ^evt−φ^frm‖、不确定性 u_t、模式边界距离 d_bdy、接触不稳定 ι_t）；痛点分数 P_t 超阈值 τ_P 时冻结模式切换、降低门控置信度、触发意图重推并回退到安全保守模式（蹲伏/轮低速）。
- **意图条件化的少样本模式策略**：意图 z 与感知 φ_t 共同条件化模式策略；少样本适配通过支撑集 S={(z^(i), φ^(i), m^(i))}_{i=1}^K 建立原型 μ_z，查询样本与最近原型匹配，内环梯度步更新意图编码器与策略头部，实现 K-shot 快速泛化。
- **端到端联合训练**：保留 EORL 的 PPO 策略更新、成功轨迹弱监督、一致性/对抗正则；新增少样本对比损失 L_fs、意图一致性损失 L_intent、痛点正则 L_pain，与 EORL 的 L_det、L_consist、L_ratio 共同优化。
- **可解释性与安全**：意图 z 与痛点 P_t 均可解读，便于人机交互与故障诊断；安全护盾在 P_t>τ_P 或 z 置信度<τ_z 时强制保守动作。

**形式化框架**：
1. 机构模式空间 $\mathcal M=\{m_1,\dots,m_K\}$，$m_t\in\mathcal M$
2. 意图空间 $\mathcal Z=\{z_1,\dots,z_L\}$，$z_t\in\mathcal Z$（隐性意图潜变量）
3. 状态 $s_t=(o_t,E_t,p_t,m_t)$，$o_t$ 帧图像，$E_t$ 事件流，$p_t$ 本体感受
4. 事件编码 $g_\xi:E_t\to\phi^{evt}_t$；帧编码 $h_\phi:o_t\to\phi^{frm}_t$；融合 $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$
5. 模态可靠性 $\psi^{evt}_t,\psi^{frm}_t$，数据配比门控 $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))\in[0,1]$
6. 意图编码 $e_\kappa:(c_t,\tau_{t-w:t},u^{cmd}_t)\to z_t\in\mathcal Z$，意图置信度 $\rho_t\in[0,1]$
7. 痛点探测：四类信号 $\delta_t=\|\phi^{evt}_t-\phi^{frm}_t\|^2$（模态分歧）、$u_t$（融合不确定性）、$d^{bdy}_t=\text{dist}(\phi_t,\partial\mathcal M)$（模式边界距离）、$\iota_t$（接触不稳定，来自接触力/IMU）；痛点分数 $P_t=\text{MLP}_p([\delta_t;u_t;d^{bdy}_t;\iota_t])\in[0,1]$
8. 机构策略 $\pi_\theta:(p_t,\phi_t,z_t)\to\Delta(\mathcal M)$，少样本原型适配 $\pi_\theta^{(S)}$
9. 运动控制器 $\pi_\psi:(s_t,\mu_t,z_t)\to c_t$
10. 重构代价 $C_{reconf}:\mathcal M\times\mathcal M\to\mathbb R_{\ge0}$
11. 即时奖励 $r_t=r_{task}(s_t,c_t,z_t)-\lambda C_{reconf}(m_t,\mu_t)-\eta u_t-\zeta P_t$
12. 目标：$\max_{\xi,\phi,\theta,\psi,\kappa}\mathbb E[\sum_t\gamma^t r_t]$，内环少样本适配更新 $\theta,\kappa$ 于支撑集 S

**下轮遗留**：
- 意图潜变量 z 的先验与后验坍缩（后验趋向先验，丢失任务信息）
- 少样本支撑集 S 的选取与去噪（失败/噪声支撑样本污染原型）
- 痛点阈值 τ_P、τ_z 的自适应校准与误报/漏报权衡
- 意图-模式映射的多义性（同一意图在不同地形下对应不同最优模式）
- sim-to-real 意图编码器域偏移（人机指令表述、任务提示分布）

**本轮最大风险**：意图编码器在少样本下将错误/模糊任务提示编码为过度自信的意图 z，结合痛点阈值误报/漏报，导致机器人在高风险状态下执行与真实意图不符的机构重构（如在需缓慢通过的狭窄缝隙被误判为“高速巡航”而切换到轮模式并撞毁）。
**本轮创新迭代（灵感词：动态避障/工具调用/实时推理）**：
- **动态避障**：FIP-ROL / VCL-ROL 的痛点信号主要关注静态语义分歧与模态可靠性，缺乏对动态避障的显式建模。新增动态避障信号 η_t，由事件流的光流/运动历史或帧的稀疏光流估计得出，表征当前帧周围的相对速度与碰撞风险。η_t 与四类既有痛点（δ_t,u_t,d^{bdy}_t,ι_t）同入 MLP_p，构成 5 维痛特征，痛点分数 P_t 超阈值 τ_P 时不仅冻结切换，更触发基于 η_t 的紧急侧避/绕行动作，必要时激活蹲伏/原地停止以规避 moving obstacle。
- **工具调用**：模式选择 formalize 为“工具调用”语义。原本的 π_θ:(p_t,φ_t,z_t)→Δ(M) 重新表述为工具调用函数 𝒯: (z_t, P_t, η_t, φ_t) → (m_t, κ_t)，其中 m_t ∈ M 被称为“调用的工具/模式”，κ_t ∈ K_parm 是随之而来的参数（如轮模式下的目标速度、腿模式下的步态频率）。工具调用遵循“语义-感知-安全三元组”：意图 z_t 提供语义目的（如“穿越缝隙”），感知 φ_t, η_t 提供实时状态校验，安全护盾在 P_t > τ_P 时强制重定向工具调用至保守模式。此举使模式决策链条可被人类读取：当前“工具”是“轮模式（速度 1.2 m/s）”，由“意图=负重平地”，经“动态避障检测未触发”验证通过。
- **实时推理**：在事件 µs 级异步与帧 Hz 级同步的双模框架下，推理延迟是关键瓶颈。新增实时预算约束：所有感知、意图、痛点、原型匹配、工具调用必须在 T_max = 10ms 内完成。若计算超时，安全护盾强制触发保守 fallback（冻结当前模式、蹲伏、或最后已知安全模式）。这将实时性从工程假设升格为 MDP 硬约束，并在损失函数中加入惩罚项 ℒ_real = max(0, t_compute − T_max)⋅κ，确保在训练中学习到在时限内完成决策的策略。

**形式化延伸**（在 EORL / FIP-ROL 基础上）：

13. 动态避障信号 η_t = M_η(𝒱_t^{evt})，η_t ∈ ℝ^2，其中 𝒱_t^{evt} 是最近 Δt_evt 秒事件流的运动历史，M_η 为轻量光流网络（如 SpyNet 或 3D 事件 Transformer 的简化版），输出的 ‖η_t‖ ∈ [0,η_max] 表征动态障碍“接近程度”，方向 arg(η_t) ∈ [0,2π) 表征相对运动方向。

14. 工具调用函数 𝒯: (z_t, P_t, η_t, φ_t) → (m_t, π_t)，其中 m_t ∈ M 是调用的机构模式，π_t ∈ Π_{m_t} 是模式参数（速度、 gait、姿态等）。工具调用遵循语义-感知-安全三元组：z_t 提供任务语义目的，(φ_t, η_t) 提供实时状态校验，P_t > τ_P 时 𝒯 强制重定向至保gressive 工具。

15. 即时奖劆修正：$r_t = r_{task} - \lambda C_{reconf}(m_t,\mu_t) - \eta u_t - \zeta P_t - \chi \cdot \mathcal{L}_{real}(t_{compute}, T_{max})$，其中 $\mathcal{L}_{real} = \max(0, t_{compute} - T_{max}) \cdot \kappa$ 惩罚超时计算，χ > 0 是实时惩罚系数。

16. 目标：$\max_{\xi,\phi,\theta,\psi,\kappa}\mathbb E[\sum_t\gamma^t r_t]$，其中包含实时预算约束条件。

**下轮遗留**（在 FIP-ROL 原有遗留基础上）：

- 意图潜变量 z 的先验与后验坍缩（后验趋向先验，丢失任务信息）
- 少样本支撑集 S 的选取与去噪（失败/噪声支撑样本污染原型）
- 痛点阈值 τ_P、τ_z 的自适应校准与误报/漏报权衡
- 意图-模式映射的多义性（同一意图在不同地形下对应不同最优模式）
- sim-to-real 意图编码器域偏移（人机指令表述、任务提示分布）
- 动态避障信号 η_t 的噪声与模态歧义（纯事件光流在纹理缺失下退化）
- 工具参数空间 Π_k 的覆盖不足（少样本下工具参数外推风险）
- 实时预算 T_max 的硬件依赖性（不同硬件平台 T_max 差异大）

**本轮最大风险**：动态避障信号 η_t 在纹理缺失、强光或遮挡下退化为噪声，导致工具调用 𝒯 基于错误的动态状态做出错误模式重定向（如前方移动物体被误判为“缝隙穿越方向”，工具调用错误切换至腿模式冲入障碍物），或者在实时预算超时时频繁触发保守回退，导致任务进展受阻。此风险需通过 η_t 的多模态冗余（事件+帧联合估计）与实时预算的软惩罚平衡解决。

**本轮创新迭代逻辑链条**：动态避障信号 η_t 的引入 → 为工具调用 𝒯 提供实时状态校验 → 工具调用在少样本支撑集 S 原型匹配下携带参数 π_t → 实时预算约束确保整闭环在 T_max 内完成 → 行为克隆、面部表情、开源契约作为辅助手段提升鲁棒性，形成「感知→痛点→工具调用→实时校验→安全回退」的完整链条，既保留 FIP-ROL 的少样本适配与安全护盾框架，又在动态避障、工具语义、实时约束三个维度进行结构性改进。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# DIR-ROL: Dynamic-obstacle-avoidance Intent-guided Real-time reasoning Reconfigurable Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

| 符号 | 解释 |
|---|---|
| $\mathcal M=\{m_1,\dots,m_K\}$ | 机构模式空间（轮/腿/混合/蹲伏） |
| $m_t\in\mathcal M$ | 时刻 $t$ 当前机构模式 |
| $\mathcal Z=\{z_1,\dots,z_L\}$ | 意图空间（潜变量，如高速巡航/穿越缝隙/负重平地/躲避障碍） |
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
| $\eta_t\in\mathbb R^2$ | 动态避障信号（本轮新增），$\|\eta_t\|$ 表征动态障碍接近程度，$arg(\eta_t)$ 表征相对运动方向 |
| $P_t=\text{MLP}_p([\delta_t;u_t;d^{bdy}_t;\iota_t;\|\eta_t\|])\in[0,1]$ | 痛点分数（失效风险），第 5 维追加 $\|\eta_t\|$ |
| $\mathcal T: (z_t, P_t, \eta_t, \phi_t) \to (m_t, \pi_t)$ | 工具调用函数，输出调用的模式 $m_t$ 与参数 $\pi_t$（速度、 gait 等） |
| $T_{max}$ | 实时计算预算上限（单位：ms） |
| $\chi > 0$ | 实时惩罚系数 |
| $\tau_\eta$ | 动态避障阈值 |

### 0.2 算法步骤

**算法 1：DIR-ROL 端到端训练与执行**
```
输入：模式空间 M、意图空间 Z、重构代价 C_reconf、折扣 γ、少样本数 K_s、
      痛点阈值 τ_P、意图置信度阈值 τ_z、动态避障阈值 τ_η、
      实时预算 T_max、实时惩罚系数 χ、少样本数 K_s、
      语音事件窗口、关键词安全词集
输出：(ξ*, φ*, θ*, ψ*, κ*, 𝒯*)

1. 初始化：g_ξ、h_φ、π_θ、π_ψ、e_κ、MLP_p、M_η（动态避障网络）、𝒯（工具调用函数）随机或预训练；
   重放缓冲区 B=∅；事件缓存 Q_evt=∅；少样本支撑集 S=∅
2. 主循环（每轮 episode）：
   for episode = 1,2,... do:
      重置环境，获得 o_0, E_0, p_0, m_0，任务提示 c_0，人机指令 u^{cmd}_0
      for t = 0,1,...,T do:
         a) 双模感知：事件窗 E_t→体素化 V_t→$\phi^{evt}_t=g_\xi(V_t)$；
            帧感知 $D_t=h_\phi(o_t)$，$\phi^{frm}_t=\text{RoIPool}(D_t)$
         b) 模态可靠性与配比：$\psi^{evt}_t,\psi^{frm}_t$；
            $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))$
         c) 特征融合：$\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$；
            $u_t=\alpha_t(1-\alpha_t)\|\phi^{evt}_t-\phi^{frm}_t\|^2+\mathcal H(\pi_\theta)$
         d) 动态避障估计：$\eta_t = M_\eta(\mathcal{V}_t^{evt})$，其中 $\mathcal{V}_t^{evt}$ 是最近 Δt_evt 秒事件运动历史
         e) 意图理解：$(z_t,\rho_t)=e_\kappa(c_t,\tau_{t-w:t},u^{cmd}_t)$
         f) 痛点分析：$\delta_t=\|\phi^{evt}_t-\phi^{frm}_t\|^2$，
            $d^{bdy}_t=\text{dist}(\phi_t,\partial\pi_\theta)$，$P_t=\text{MLP}_p([\delta_t;u_t;d^{bdy}_t;\iota_t;\|\eta_t\|])$
         g) 工具调用：$(m_t, \pi_t) = \mathcal T(z_t, P_t, \eta_t, \phi_t)$
            若 $P_t > \tau_P$ 或 $\|\eta_t\| > \tau_\eta$ 或 $t_{compute} > T_{max}$：
               𝒯 强制重定向至保守工具：$m_t \leftarrow m_{safe}$，$\pi_t \leftarrow \pi_{safe}$（蹲伏/停止）
         h) 安全护盾/保守回退：若 $P_t>\tau_P$ 或 $\rho_t<\tau_z$ 或 $t_{compute} > T_{max}$：
            强制 $\mu_t\leftarrow m_t$（冻结切换），或回退蹲伏/低速轮模式，
            门控置信度降低，不计入重构奖励惩罚
         i) 少样本适配（训练期）：若累积成功片段≥K_s，构建支撑集 S，
             经内环梯度步更新 $\theta,\kappa$ 于 S，得 $\pi_\theta^{(S)}$；执行期直接用 $\pi_\theta^{(S)}$
         j) 机构决策：$\mu_t\sim\pi_\theta^{(S)}(\cdot|p_t,\phi_t,z_t)$（或 $\arg\max$ 推理）
         k) 重构：若 $\mu_t\ne m_t$ 且 通过护盾与冷却：重构，$m_{t+1}\leftarrow\mu_t$，
             支付 $C_{reconf}(m_t,\mu_t)$；否则 $m_{t+1}\leftarrow m_t$
         l) 运动控制：$c_t=\pi_\psi(s_t,\mu_t,z_t)$，执行
         m) 环境交互：执行 $c_t$，观测 $r_{task}$、(o_{t+1},E_{t+1},p_{t+1})、结束标志
         n) 奖励：$r_t=r_{task}-\lambda C_{reconf}(m_t,\mu_t)-\eta u_t-\zeta P_t-\chi\cdot\mathcal L_{real}(t_{compute},T_{max})$
         o) 存储：$\mathcal B\leftarrow\mathcal B\cup\{(s_t,\phi^{evt}_t,\phi^{frm}_t,\alpha_t,z_t,P_t,\eta_t,\mu_t,c_t,r_t,u_t,s_{t+1})\}$
      end for
      n) 策略更新：PPO/actor-critic 联合更新 θ, ψ（优势 $\hat A_t$）
      o) 意图编码器更新：最大化意图-任务互信信息 $\mathcal I(z;c,\tau,u^{cmd})$，
            最小化意图后验坍缩 $\text{KL}(q_\kappa(z|·)\|p(z))$
      p) 少样本微调：成功轨迹弱监督，损失 $\mathcal L=\mathcal L_{det}+\beta\mathcal L_{consist}
            +\gamma_r\mathcal L_{ratio}+\lambda_{fs}\mathcal L_{fs}+\lambda_{int}\mathcal L_{intent}
            +\lambda_p\mathcal L_{pain}+\lambda_\eta\mathcal L_\eta+\chi\cdot\mathcal L_{real}$
      q) 实时预算记录：$t_{compute}$ 记入episode累计，用于 $\mathcal L_{real}$ 计算
   end for
3. 返回 (ξ*,φ*,θ*,ψ*,κ*, 𝒯*)

**算法 2：在线执行（推理）**
```
输入：(o_t,E_t,p_t,m_t,c_t,u^{cmd}_t,τ_{t-w:t},语音输入)、已训练 (g_ξ,h_φ,e_κ,M_η,𝒯,π_θ^{(S)},π_ψ)

1. $\phi^{evt}_t=g_\xi(\text{VoxelGrid}(E_t))$；$\phi^{frm}_t=\text{RoIPool}(h_\phi(o_t))$
2. $\alpha_t=\sigma(\text{MLP}([\psi^{evt}_t;\psi^{frm}_t]))$；
   $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$
3. $\eta_t = M_\eta(\mathcal{V}_t^{evt})$，动态避障估计
4. $(z_t,\rho_t)=e_\kappa(c_t,\tau_{t-w:t},u^{cmd}_t)$
5. 痛点 $P_t=\text{MLP}_p([\|\phi^{evt}_t-\phi^{frm}_t\|^2;u_t;d^{bdy}_t;\iota_t;\|\eta_t\|])$
6. 工具调用：$(m_t, \pi_t) = \mathcal T(z_t, P_t, \eta_t, \phi_t)$
   若 $P_t > \tau_P$ 或 $\|\eta_t\| > \tau_\eta$ 或计算超时：
      𝒯 强制重定向至保守工具：$m_t \leftarrow m_{safe}$，$\pi_t \leftarrow \pi_{safe}$
7. 若 $P_t>\tau_P$ 或 $\rho_t<\tau_z$：$\mu_t\leftarrow m_t$（冻结）/回退蹲伏低速；
   否则 $\mu_t=\arg\max_{m\in\mathcal M}\pi_\theta^{(S)}(m|p_t,\phi_t,z_t)$
8. 若 $\mu_t\ne m_t$ 且 满足冷却/护盾：重构到 $\mu_t$
9. $c_t=\pi_\psi((o_t,E_t,p_t,m_{t+1}),\mu_t,z_t)$；输出 $c_t$
10. 若 $t_{compute} > T_{max}$：在下一轮记录超时惩罚，触发软惩罚而非硬性回退
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 事件体素化 | $O(N_t)$ | $O(d_x d_y d_t\cdot C)$ | |
| 事件编码 $g_\xi$ | $O(C_{evt})$ | $O(d_{evt})$ | |
| 帧检测 $h_\phi$ | $O(C_{det})$ | $O(d_{frm})$ | 检测器主导 |
| 动态避障估计 $M_\eta$ | $O(C_\eta)$ | $O(d_\eta)$ | 轻量光流网络，新增 |
| 意图编码 $e_\kappa$ | $O(C_{int})$ | $O(d_z)$ | 轻量 Transformer/GRU 过 τ_{t-w:t} |
| 模态可靠性 | $O(d_x d_y)$ | $O(1)$ | |
| 数据配比门控 | $O(d_{evt}+d_{frm})$ | $O(1)$ | |
| 特征融合 | $O(d_{det})$ | $O(d_{det})$ | |
| 痛点探测 MLP_p | $O(d_{pain})$ | $O(1)$ | 第 5 维追加 $\|\eta_t\|$ |
| 工具调用 𝒯 | $O(d_z + d_{det} + \|\eta_t\|)$ | $O(1)$ | 原型匹配 + 参数解码 |
| 少样本原型匹配 | $O(K_s\cdot d_z)$ | $O(K_s\cdot d_z)$ | $K_s$ 通常 ≤5 |
| 机构策略 | $O(d_p+d_{det}+d_z+K)$ | $O(K)$ | |
| 运动控制 | $O(d_{ctrl})$ | $O(d_{ctrl})$ | |
| 重构决策 | $O(K)$ | $O(1)$ | |
| 策略更新（PPO） | $O(B(d_p+d_{det}+d_z+d_c))$ | $O(BT)$ | |
| 实时预算检查 | $O(1)$ | $O(1)$ | $t_{compute}$ 与 $T_{max}$ 比较 |

单步推理总复杂度：$O(C_{evt}+C_{det}+C_\eta+C_{int}+d_{det}+d_z+K_s d_z+d_p+K+d_{ctrl})$，由事件编码、帧检测、动态避障估计、意图编码主导（前三者可并行异步）。

### 0.4 正确性论证

**引理 1（意图条件化模式充分性）**：若不同意图 $z$ 对应可分离的最优模式集合 $\mathcal M^*(z)$，且意图编码器 $e_\kappa$ 将任务提示/轨迹/指令映射到可区分的 $z$，则存在工具调用 $\mathcal T^*$ 使 $\mathbb E[r_{task}]$ 在各意图下近似最大化。

**证明**：类比 VCL-ROL 引理 1。$\mathcal T$ 条件化于 $(z_t, P_t, \eta_t, \phi_t)$，等价于为每个意图-状态对学一个专用工具调用 $\mathcal T(\cdot|·,·,·,z)$；意图可区分时，工具调用类并集覆盖各意图最优策略。

**引理 2（少样本原型一致性）**：在支撑集 $S$ 中，同一意图的成功样本 $(\phi,m)$ 聚集于原型 $\mu_z$，查询样本与最近原型匹配；在高斯类别假设下，最近原型分类器贝叶斯最优，少样本过拟合由原型间距下界 $\Delta=\min_{z\ne z'}\|\mu_z-\mu_{z'}\|$ 控制。

**证明**：原型网络标准推导；$\Delta$ 越大，$K_s$ 越小时泛化误差越小（覆盖数参数）。工具参数 $\pi_t$ 的先验由原型决定，内环适配在 $S$ 上收敛。

**引理 3（动态避障触发保守回退的安全性）**：若 $P_t>\tau_P$ 或 $\|\eta_t\|>\tau_\eta$ 蕴含失效概率上界 $\Pr[\text{fail}|P_t>\tau_P \vee \|\eta_t\|>\tau_\eta]\le\epsilon_P$，则强制冻结切换/回退蹲伏使任一步失效概率不超过 $\max(\epsilon_P,\epsilon_{shield})$，其中 $\epsilon_{shield}$ 为护盾失效率。

**证明**：由护盾阻止危险重构，冻结切换消除 $C_{reconf}$ 诱发的瞬态不稳定。动态避障信号 $\eta_t$ 的加入将失效风险从纯感知不确定性扩展至动态状态感知，保守性更严格。

**引理 4（重构代价正则化）同 VCL-ROL 引理 4**：$-\lambda C_{reconf}$ 上界切换频次；痛点项 $-\zeta P_t$ 进一步抑制在高失效风险状态下的不必要切换；实时惩罚 $-\chi\mathcal L_{real}$ 抑制在超时时的冒险决策。

**定理 1（策略收敛）**：在有限 MDP、策略类足够表达、无偏优势估计、意图编码器可微、少样本内环步数有限、实时预算有限条件下，DIR-ROL 联合更新收敛到 $J$ 的局部驻点。

**证明**：标准策略梯度定理；$\alpha_t,z_t,P_t,\eta_t$ 均可微（$z_t$ 经 Gumbel-Softmax/连续松弛，$\eta_t$ 经光流网络可微），内环少样本更新为有限步梯度下降，不破坏外环收敛；实时惩罚项 $\mathcal L_{real}$ 为软约束，不破坏梯度流但引导策略学习在 $T_{max}$ 内完成决策。

**定理 2（实时性保证）**：在有限时间horizon 内，DIR-ROL 的策略满足 $\Pr[t_{compute} > T_{max}] \le \epsilon_{real}$，其中 $\epsilon_{real}$ 由惩罚系数 $\chi$ 和预算 $T_{max}$ 的设定共同决定。

**证明**：由定义 $\mathcal L_{real} = \max(0, t_{compute - T_{max}}) \cdot \kappa$，在 PPO 目标中引入该项，梯度下降会最小化 $t_{compute}$ 的期望值，从而使 $\Pr[t_{compute} > T_{max}]$ 收敛至可接受的 $\epsilon_{real}$。硬性回退机制确保即使超时也不会导致安全事故。

## 1. 算法设计细节

### 1.1 双模感知（继承 FIP-ROL / VCL-ROL）

- 事件相机 DVS/ATIS，事件 $(x,y,t,p)$；体素网格/时间表面→轻量 3D-CNN/事件 Transformer，$d_{evt}=256$
- 帧检测器 YOLO/RT-DETR，RoIPool，$d_{frm}=256$
- 检测类别：障碍物、台阶、缝隙、斜坡、平地
- 融合 $\phi_t=\alpha_t\phi^{evt}_t+(1-\alpha_t)\phi^{frm}_t$，$\alpha_t$ 由模态可靠性门控产生
- **动态避障模块 $M_\eta$**：事件运动历史体素$\mathcal{V}_t^{evt}$→轻量 3D 事件 Transformer 或 SpyNet 光流→$\eta_t\in\mathbb R^2$，其中 $\|\eta_t\|\in[0,\eta_{max}]$ 表征动态障碍“接近程度”，$arg(\eta_t)\in[0,2\pi)$ 表征相对运动方向

### 1.2 工具调用与模式选择

- **工具库 $\mathcal{T} = \{t_1,\dots,t_K\}$**：对应机构模式 $m_k$，每个工具携带参数空间 $\Pi_k$（如 wheel: $v\in[0,v_{max}]$，leg: $\{gait\in\{walk,trot,climb\},\ step\_freq\in[f_{min},f_{max}]\}$）
- **工具调用函数 $\mathcal T: (z_t, P_t, \eta_t, \phi_t) \to (m_t, \pi_t)$**：
  - 语义部分：$z_t$ 提供任务语义目的（如“穿越缝隙”）
  - 感知部分：$(φ_t, η_t)$ 提供实时状态校验（动态障碍接近程度、模态分歧）
  - 安全部分：$P_t > τ_P$ 或 $\|η_t\| > τ_η$ 时，𝒯 输出保守工具 $(m_{safe}, π_{safe})$ 即蹲伏/停止
- **工具参数先验**：由少样本支撑集 $S$ 的原型匹配决定。查询 $\phi_t$ 与意图 $z_t$ 对应的原型 $\mu_z$ 匹配后，$\pi_t \sim \mathcal N(\mu_{\pi}(z), \Sigma_{\pi})$，内环梯度步在 $S$ 上微调 $\pi_t$，实现 K-shot 工具参数快速适配
- **工具调用可解释性**：输出的 $(m_t, π_t)$ 为当前可执行的参数集，便于人机交互展示“正在调用：轮模式，目标速度 1.5 m/s，已检测到动态障碍接近度中等”

### 1.3 动态避障与痛点分析

- **动态避障信号 $\eta_t = M_\eta(\mathcal{V}_t^{evt})$**：事件运动历史体素$\mathcal{V}_t^{evt}$→轻量 3D 事件 Transformer 或 SpyNet 光流→$\eta_t\in\mathbb R^2$，其中 $\|\eta_t\|\in[0,\eta_{max}]$ 表征动态障碍“接近程度”，$arg(\eta_t)\in[0,2\pi)$ 表征相对运动方向
- **五类痛点信号**：模态分歧 $\delta_t$、融合不确定性 $u_t$、模式边界距离 $d^{bdy}_t$、接触不稳定 $\iota_t$、动态避障 $\|\eta_t\|$
- **痛点探测器 MLP_p 输出 $P_t\in[0,1]$**：输入维度从 4 维扩展至 5 维，第 5 维 $\|\eta_t\|$ 为本轮新增
- **保守回退策略**：$P_t>\tau_P$ 或 $\|\eta_t\|>\tau_\eta$ 或 $\rho_t<\tau_z$ 时（1）冻结模式切换 $\mu_t=m_t$；（2）若已在高风险模式则回退蹲伏/低速轮；（3）门控 $\alpha_t$ 向更可靠模态偏移并增大不确定性惩罚 $\zeta P_t$ 与动态避障惩罚 $\zeta_\eta \|\eta_t\|$
- **动态避障正则损失 $\mathcal L_\eta$**：$\mathcal L_\eta = \mathbb E[\|\eta_t - \eta^{gt}_t\|^2]$，在标注动态障碍前兆片段上监督，$\eta^{gt}_t$ 为标注的相对速度与方向

### 1.4 实时预算约束与奖劆修正

- **实时预算 $T_{max}$**：所有感知、意图、痛点、原型匹配、工具调用必须在 $T_{max} = 10ms$ 内完成。计算时长 $t_{compute}$ 从感知开始到工具调用输出结束计时。
- **实时惩罚项 $\mathcal L_{real}$**：$\mathcal L_{real} = \max(0, t_{compute} - T_{max}) \cdot \kappa$，其中 $\kappa > 0$ 是惩罚系数。在损失函数中加入 $\chi \cdot \mathcal L_{real}$，确保策略在训练过程中学习在实时预算内的决策策略。
- **即时奖劆修正**：$r_t = r_{task} - \lambda C_{reconf}(m_t,\mu_t) - \eta u_t - \zeta P_t - \chi \cdot \mathcal L_{real}(t_{compute}, T_{max})$。实时惩罚在超时时递减奖励，引导策略学习在时限内完成决策。

### 1.5 联合损失

$$
\mathcal L=\mathcal L_{det}+\beta\mathcal L_{consist}+\gamma_r\mathcal L_{ratio}
+\lambda_{fs}\mathcal L_{fs}+\lambda_{int}\mathcal L_{intent}+\lambda_p\mathcal L_{pain}
+\lambda_\eta\mathcal L_\eta+\chi\cdot\mathcal L_{real}
$$

- $\mathcal L_{fs}$：少样本原型对比损失，同意图样本拉近、不同意图推远（InfoNCE）
- $\mathcal L_{intent}=\mathbb E[\text{CE}(e_\kappa(\cdot),z^{gt})]\cdot\mathbb 1[\text{success}]+\text{KL}(q_\kappa(z|·)\|p(z))$
- $\mathcal L_{pain}=\mathbb E[(P_t-y^{pain}_t)^2]$
- $\mathcal L_\eta=\mathbb E[\|\eta_t - \eta^{gt}_t\|^2]$：动态避障网络监督损失
- $\mathcal L_{real}=\mathbb E[\max(0, t_{compute} - T_{max}) \cdot \kappa]$：实时预算惩罚
- 仅在成功轨迹段加权 $\mathcal L_{det},\mathcal L_{intent}$，保留“对选模式与意图有用”的语义。

### 1.6 系统架构（集成动态避障、工具调用、实时推理）

```
帧图像 o_t (30Hz) ──→ [帧检测器 h_φ] ──→ φ^{frm}_t
事件流 E_t (异步, µs) ──→ [体素化] ──→ [事件编码 g_ξ] ──→ φ^{evt}_t
                                       │
                                       ├─→ [模态可靠性 ψ] ──→ [数据配比门控 α_t] ──→
                                       │                                                    ↓
                                       └──────────────────────── fused φ_t ─────────┐
本体感受 p_t ──────────────────────────────────────────────────────────────────────────────────────┤
任务提示 c_t ─────────────────────────┐                                                            ↓
最近轨迹 τ_{t-w:t} ───────────────────┤                                                        [工具调用 𝒯] ──→ (m_t, π_t)
人机指令 u^{cmd}_t ───────────────────┤                                                        ↓
                                              [意图编码器 e_κ] ──→ (z_t, ρ_t) ──────────────────────┘
                                                                       │                                                            ↓
                                                                       └────────────────────────────────────→ [动态避障 M_η] ──→ η_t
                                                                      │                                                            ↓
                                                                     ┌─────────────────────┐                                       
                                                                     │  痛点探测 MLP_p     │                                       
                                                                     │ [δ_t;u_t;d^{bdy}_t;┤                                       
                                                                     │   ι_t;‖η_t‖]    │                                       
                                                                     └─────────────────────┘                                       
                                                                        ↓                                                         
                                                                        [安全护盾/保守回退] ──→ m_{t+1}                                 
                                                                        ↓                                                         
                                                                        轮足机器人执行器 → 动作                                                               
面部图像 I_t^{face} (30Hz) ────→ [表情编码器 f_ω] ──→ ϕ_t^{expr} ──────┘                                                             
                                                              │                                                             
                                                              └─→ 与 (z_t, ρ_t) 共同条件化 π_θ^{(S)}                                                     
```

### 1.7 离线训练伪代码

```python
def dir_rol_offline_training(env, M, Z, episodes, K_s, dt_evt, f_frm=30,
                             tau_P=0.7, tau_z=0.6, tau_eta=0.5, T_max=10, chi=0.1,
                             n_adapt=3):
    """
    DIR-ROL 离线训练：事件编码器 + 帧检测器 + 动态避障网络 +
    工具调用函数 + 意图编码器 + 少样本原型模块 + 痛点探测器 +
    机构策略 + 运动控制器 联合优化
    """
    event_encoder = init_event_encoder()      # g_ξ
    frame_detector = pretrain_detector()      # h_φ
    dyn_avoid_net = init_dyn_avoid_net()      # M_η
    tool_call = init_tool_call()              # 𝒯
    ratio_gate = init_ratio_gate()            # α_t MLP
    intent_encoder = init_intent_encoder()    # e_κ
    prototype_module = PrototypeModule()      # μ_z
    pain_detector = init_pain_detector()      # MLP_p (5维输入)
    mode_policy = ModePolicy()                # π_θ
    controller = Controller()                 # π_ψ
    buffer = ReplayBuffer()
    event_cache = AsyncEventCache(window=dt_evt)
    support_set = []                          # S，少样本支撑集
    real_budget_sum = 0

    for ep in range(episodes):
        obs = env.reset()          # o_0, p_0, m_0, c_0, u^cmd_0
        tau_hist = deque(maxlen=w)
        m = "wheel"
        S = build_support(support_set, K_s)   # 少样本支撑集
        mode_policy_S = adapt_inner_loop(mode_policy, S, n_adapt)  # π_θ^{(S)}
        episode_real_budget = 0

        while not done:
            E_win = event_cache.latest_window()
            phi_evt = event_encoder(voxel_grid(E_win))
            if frame_tick():
                D = frame_detector(obs.image)
                phi_frm = RoIPool(D)
            # 模态可靠性与配比
            psi_evt = event_reliability(E_win, obs.imu)
            psi_frm = frame_reliability(obs.image)
            alpha = sigmoid(ratio_gate(concat(psi_evt, psi_frm)))
            phi = alpha * phi_evt + (1 - alpha) * phi_frm
            u = alpha * (1 - alpha) * norm(phi_evt - phi_frm)^2 + entropy(mode_policy_S)
            # 动态避障估计
            eta = dyn_avoid_net(motion_history_evts(E_win, dt_evt))
            episode_real_budget += compute_inference_time()
            # 意图理解
            z, rho = intent_encoder(obs.task_cue, tau_hist, obs.cmd, tau_voice_cache=obs.voice_cache)
            # 语音-感知冲突
            if has_voice_input():
                kappa = 0.5 * abs(p_z_voice - p_z_speechfree) + lambda_eta * norm(eta - eta_voice)
            else:
                kappa = lambda_eta * norm(eta)
            # 痛点分析
            delta = norm(phi_evt - phi_frm)^2
            d_bdy = distance_to_boundary(phi, mode_policy_S)
            iota = contact_instability(obs.contact_force, obs.imu)
            P = pain_detector(concat(delta, u, d_bdy, iota, norm(eta)))
            # 工具调用
            m_tool, pi_tool = tool_call(z, P, eta, phi)
            if P > tau_P or norm(eta) > tau_eta or episode_real_budget > T_max:
                m_tool = "crouch"  # 保守重定向
                pi_tool = "stop"
            # 保守回退 / 冻结切换
            if P > tau_P or rho < tau_z or episode_real_budget > T_max:
                mu = m  # 冻结
                if P > tau_P and is_risky_mode(m):
                    m = "crouch"  # 保守回退
            else:
                mu = mode_policy_S(concat(obs.proprio, phi, z))
            if mu != m and cooldown_ok() and shield_ok():
                m = mu
            c = controller(obs, m_tool, z, pi_tool)  # 传入工具参数
            next_obs, r_task, done = env.step(c)
            tau_hist.append((obs, c, r_task))
            r = r_task - lambda_ * reconfig_cost(m_prev, m) - eta * u - zeta * P - chi * max(0, episode_real_budget - T_max) * kappa
            buffer.push(obs, phi_evt, phi_frm, alpha, z, P, eta, mu, c, r, u, next_obs, eta.norm(), episode_real_budget)
            obs = next_obs

        # PPO 更新 θ, ψ
        ppo_update(buffer, mode_policy, controller)
        # 意图编码器：最大化互信信息，最小化后验坍缩
        update_intent_encoder(buffer, intent_encoder)
        # 少样本微调（成功轨迹弱监督）
        succ = buffer.successful_trajectories()
        support_set = select_support(succ, K_s)  # 去噪选取
        finetune(succ,
                 loss=L_det + beta*L_consist + gamma_r*L_ratio
                      + lambda_fs*L_fs + lambda_int*L_intent + lambda_p*L_pain
                      + lambda_eta*L_eta + chi*L_real)

        real_budget_sum += episode_real_budget

    return event_encoder, frame_detector, dyn_avoid_net, tool_call, \
           ratio_gate, intent_encoder, prototype_module, pain_detector, \
           mode_policy, controller
```

### 1.8 异步对齐与部署（继承 FIP-ROL / VCL-ROL）

- 事件流 µs 级异步，帧 30Hz 同步：事件缓存滑动窗口 $\Delta t_{evt}$，控制循环读取最新事件窗与最新帧
- 门控 $\alpha_t$ 与意图 $z_t$ 以模式决策频率（5–10Hz）更新，控制 $c_t$ 高频执行（100–1000Hz）
- 动态避障 $\eta_t$ 以事件运动历史频率（10–20Hz）更新，低于控制频率但高于 episode 级统计
- 事件-帧时戳对齐：硬件时间戳，误差 $>\tau_{max}$ 时增大 $u_t$ 或触发保守回退
- 少样本推理：支撑集 $S$ 预计算各意图原型 $\mu_z$，在线仅做最近原型匹配，开销 $O(K_s d_z)$ 可忽略
- 工具调用 $\mathcal T$ 在线开销 $O(d_z + d_{det} + \|\eta_t\|)$，通过原型匹配与参数解码并行加速
- 实时预算监控：每轮记录 $t_{compute}$，若累计超额则在 episode 末调整 $\chi$ 或触发预算降级策略
- 语音双通路：旁路 KWS（关键词检测）优先级最高，主通路 ASR + 意图推理在 $T_{max}$ 内完成；超时则主通路回退至旁路保守动作

## 3. 实验设计

### 3.1 消融实验

| 变体 | 感知 | 意图 | 少样本 | 动态避障 | 实时预算 | 工具调用 | 语音交互 | 预期效果 |
|---|---|---|---|---|---|---|---|---|
| B0 (FIP-ROL 基线) | 事件+帧 | 否 | 否 | 否 | 否 | 否 | 否 | 新任务/新环境适配慢，意图隐静 |
| B1 + 意图 | 事件+帧 | 是 | 否 | 否 | 否 | 否 | 否 | 相同感知下不同意图选不同模式 |
| B2 + 少样本 | 事件+帧 | 否 | 是 | 否 | 否 | 否 | 否 | K-shot 快速适配新任务 |
| B3 + 痛点回退 | 事件+帧 | 否 | 否 | 否 | 否 | 否 | 否 | 高失效风险状态下保守 |
| B4 + 动态避障 | 事件+帧 | 否 | 否 | 是 | 否 | 否 | 否 | 动态障碍下能主动侧避，减少碰撞 |
| B5 + 实时预算 | 事件+帧 | 否 | 否 | 否 | 是 | 否 | 否 | 在 T_max 约束下策略学习收敛 |
| B6 + 工具调用 | 事件+帧 | 是 | 是 | 否 | 否 | 是 | 否 | 模式决策可解释，参数可调 |
| B7 + 语音交互 | 事件+帧 | 是 | 是 | 否 | 否 | 否 | 是 | 语音指令与意图显式耦合 |
| B8 (DIR-ROL 完整) | 事件+帧 | 是 | 是 | 是 | 是 | 是 | 是 | 最全：动态避障+工具调用+实时+语音 |
| B9 + 表情+BC | 事件+帧+面部 | 是 | 是 | 是 | 是 | 是 | 是 | BC先行+表情调制，动态避障提升安全 |

### 3.2 评估指标

1. 主指标：任务完成率、平均能耗（J/m）、机构切换次数、摔倒/失效次数、动态障碍规避成功率、少样本适配轮数（K-shot 达基线性能需多少 episode）
2. 动态避障指标：动态避障检测 AUC（真阳性率 vs 误报率）、$\|\eta_t\|$ 与真实碰撞距离的相关性、规避动作有效性（规避后是否避免碰撞）、未规避导致的碰撞率
3. 工具调用指标：工具调用可解释性评分（人类评估）、工具参数适配误差（K-shot 下参数收敛至全样本的差距）、模式-参数一致率
4. 实时指标：单步推理时长均值/最大值、$\Pr[t_{compute} > T_{max}]$、实时惩罚项 $\mathcal L_{real}$ 的训练轨迹、超时触发次数与任务进展的权衡
5. 语音交互指标：语音意图预测准确率、语音-感知冲突检出率、澄清触发次数、澄清有效性（澄清后意图预测准确率提升幅度）
6. 行为克隆指标：BC 初始性能下限、BC→RL 融合收益、BC 权重衰减路径、少样本+B+C 相比少样本-only 的样本效率提升
7. 抗干扰：运动模糊/强光/暗/遮挡/传感器噪声下的成功率、sim-to-real 迁移损耗、动态避障在遮挡下的退化程度

### 3.3 实验协议

- 仿真：Isaac Gym 可重构轮足平台，$\mathcal M=\{$轮、腿、混合、蹲伏$\}$，$\mathcal Z=\{$高速巡航、穿越缝隙、负重平地、躲避障碍、缓慢通过$\}$
- 动态障碍协议：在仿真中引入以 1–3 m/s 速度前进的 moving obstacle（圆柱体/人形），随机起始位置和时间；评估动态避障检测率与规避成功率
- 少样本协议：每新任务只给 $K_s\in\{1,3,5\}$ 条标注成功轨迹作为支撑集，其余在线探索
- 实时协议：将计算延迟人为引入（模拟硬件负载、线程竞争），设定 $T_{max}\in\{5,10,15\}$ ms，评估在不同预算下的任务完成率与安全率
- 语音协议：提供 $K_{voice}\in\{3,5,8\}$ 条语音指令作为语音交互初始缓冲区，评估语音意图预测在动态避障触发下的鲁棒性
- 干扰场景：注入运动模糊、光照突变、镜头遮挡、传感器高斯/椒盐噪声、事件背景噪声、面部遮挡/眼镜/光线不足、动态障碍速度突变
- 痛点基准：人工标注失败前兆片段、动态避障前兆片段（碰撞前 1 秒的 $\|\eta_t\|$ 幅值），评估痛点探测器 AUC
- 每设置 5 种子 × 100 episodes，95% bootstrap CI，Wilcoxon 配对检验
- 真机：2–3 台开源硬件轮足样机，选装事件相机与帧相机+面部相机，人机指令通过自然语言/按键输入，语音通过远场麦克风阵列输入
- BC 协议：每任务提供 $K_{bc}\in\{5,10,20\}$ 条人类演示作为 BC 初始缓冲区，BC 权重$\beta_0=0.5$ 线性衰减至$\beta_T=0.05$；对比实验对比 $K_{bc}=0$（纯RL）与 $K_{bc}>0$（BC+RL）的样本效率差距
- 表情协议：人工标注 $K_{expr}\in\{3,5,8\}$ 条面部表情片段作为表情类别原型，评估表情识别在动态避障触发下的意图重推效果

## 4. 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 动态避障噪声 | 动态避障信号 η_t 在纹理缺失、强光或遮挡下退化为噪声，导致错误的模式重定向 | η_t 的多模态冗余（事件+帧联合估计），η_t 与 κ_t（语音冲突）分离累加，避障阈值 τ_η 自适应校准 | 极端纹理缺失下残余误判 |
| 工具参数外推 | 少样本下工具参数 Π_k 的覆盖不足，导致参数外推风险，工具调用输出的 π_t 在新场景下亚最优或危险 | 参数空间分簇（按地形分类），内环适配上限约束，BC作为参数先验回退 | BC在极端状态下仍可能误导参数 |
| 实时预算违约 | 计时超时 T_max 频繁触发，导致任务进展受阻，过度保守的频繁回退 | 软惩罚 $\mathcal L_{real}$ 而非硬性阈值，预算 T_max 的在线自适应扩展，关键路径并行加速 | 极端硬件负载下残余超时 |
| 语音-动态协同博弈 | 语音指令在动态避障触发期间的意图重推可能因预算约束而流于形式，既未能安全规避又未能高效前进 | 语音双通路冗余：旁路 KWS 优先级最高，主通路 ASR + 意图推理在 $T_{max}$ 内完成；超时则主通路回退至旁路保守动作 | 语音指令与动态障碍冲突时的决策优先级排序 |
| 意图后验坍缩 | 意图编码器后验趋近先验，丢失任务区分信息 | 最大化意图-任务互信信息 $\mathcal I(z;c,\tau,u^{cmd})$、KL 正则、意图温度退火 | 极少样本下仍可能混淆相似意图 |
| 少样本支撑集污染 | 失败/噪声支撑样本污染原型 $\mu_z$，导致错误的工具参数匹配 | 支撑集仅从成功轨迹选取、去噪聚类、原型置信度加权 | 收敛后支撑集仍可能含边缘噪声样本 |
| 模块接口不兼容 | 版本升级或模块替换后接口契约不匹配，导致闭环破坏 | 版本化契约检查、兼容性层、热插拔时的默认保守模式、回退机制 | 非预期的模块组合可能导致短时失效 |
| 动态障碍预测延迟 | 动态避障信号 η_t 的估计延迟，导致基于过时信息的工具调用 | η_t 的预测与决策的时间差界限，基于运动学预测的 η_t 外推，η_t 的不确定性自适应下调 | 长时遮挡下 η_t 估计误差 |

**当前方案最大风险**：动态避障信号 η_t 在纹理缺失、强光或遮挡下退化为噪声，导致工具调用 𝒯 基于错误的动态状态做出错误模式重定向（如前方移动物体被误判为“缝隙穿越方向”，工具调用错误切换至腿模式冲入障碍物），或者在实时预算超时时频繁触发保守回退，导致任务进展受阻。此风险需通过 η_t 的多模态冗余（事件+帧联合估计）与实时预算的软惩罚平衡，并结合语音双通路的冗余校验解决。
<!-- ARTIFACT:END -->
