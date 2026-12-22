# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：语音交互 / ROS2）

> 检索日期：2026-12-21。本轮承接 DIR-ROL / MADR-ROL / DIVA-ROL / CASA-ROL / ARENA-ROL / GRACE-ROL 的积累（双模事件-帧感知、意图潜变量、痛点失效风险、动态避障、工具调用、分层实时预算、安全护盾、多轮澄清、语义安全与共形认证、移动底盘-抓取联合规划），提出 **VERSA-ROL（Voice-Enabled ROS2-contracted Safety-Aware Reconfigurable Locomotion）**。核心主张：把**语音交互**从「一次性字符串指令」提升为**带时间戳、置信度、指代、优先级与 TTL 的流式意图证据和可协商事务**；把 **ROS2** 从「进程间通信中间件」提升为**带 QoS/deadline/lifecycle/取消语义的可认证分布式契约层**；使语音请求、感知证据、痛点护盾与模式重构/抓取操作在同一套可审计、可降级的闭环中运行。

**直觉解释（先给画面，再给定义）**：
- **语音交互**：机器人站在杂乱房间里，用户说「绕过那个正在动的东西，慢一点，去抓左边的杯子」。这不是一条可以直接执行的字符串，而是一个异步、可修正的证据流：这句话包含半句时的临时假设、可能被后续纠正的指代（「那个」到底是哪个？）、空间参考系（「左边」是机器人左边还是用户左边？）、程度词（「慢一点」对应哪个速度上界？）、说话人身份与权限（是不是授权用户？）、韵律/紧迫度，以及可能中途被打断（「停！」）。语音的价值是**高带宽意图输入与人机协商**；语音的风险是**误解、指代错误、过期指令、重放/注入、以及语言覆盖物理安全**。因此语音必须被建模为概率 belief 与时序事务，而非确定性 symbol。
- **ROS2**：语音到动作是一条跨域链路：始终在线的关键词/安全词旁路、流式 ASR、意图/指代接地、对话管理、语义/风险防火墙、工具调用、实时控制器，可能分别运行在 MCU、实时边缘计算盒、companion 计算单元或云端。ROS2 的 topic/service/action、QoS（reliability/durability/deadline/liveliness/history）、lifecycle 节点、callback group 与 executor 优先级、TF2 坐标变换、rosbag2 回放，使这些差异可被显式声明与监控。关键不是「用了 ROS2」，而是**每一条语音相关边都带有契约**：一个 500 ms 的 ASR 结果不应阻塞 20 ms 的安全停靠；云 LLM 断连时机器人不应傻等；过期或乱序的语音指令必须被丢弃而不是补执行。
- **二者耦合**：语音决定「想做什么、如何澄清/协商」，ROS2 契约决定「在何时、以何种可靠性、由哪个节点、能否取消地把它变成动作」。核心抽象是**语音-感知-动作事务**：自然语言请求经接地与安全防火墙后封装为带 `id / utterance_id / priority / TTL / preconditions / cancel_token / safety_class` 的 ROS2 action 或工具调用；物理安全护盾拥有最终否决权，语言永远不能覆盖护盾。

**本轮动机（承接前序积累）**：
- DIR-ROL 已有「语音双通路」和语音-感知冲突 $\kappa_t$ 的雏形，但语音仍被编码为单次指令，未建模流式 ASR 假设、部分结果/最终结果、说话人授权、声源方向、韵律紧迫度、指代落地、多轮澄清、指令 TTL、取消/抢占与过期消息。
- GRACE-ROL 的慢环停靠/抓取与快环运动分离，天然需要语音作为慢环任务目标与操作级指令（「停」「换个手」「抓左边」「把它放下」）的入口，但缺少「语音事务如何安全驱动底盘-模式-抓取联合决策」的契约与取消语义。
- DIVA-ROL 的多轮对话适合澄清，但未把**澄清的价值（VOI）**与等待代价、误执行风险、打断成本联合建模；也未与 ROS2 action 的可取消反馈结合。
- CASA-ROL 的常识命题与共形认证、ARENA-ROL 的慢环 VLM 语义裁判可提供语义安全判据，但语音指令是外部不可信输入，需要显式**授权模型 + 语义防火墙 + 物理可行性检查**，而不是直接传给工具调用。
- MADR-ROL/ARENA-ROL 把实时预算与 Simplex 最小风险控制引入，但实际 ROS2 部署还面临 DDS 延迟抖动、best-effort 丢包、QoS 不兼容、回调阻塞/优先级反转、节点生命周期切换、跨机时钟偏差与网络分区；这些必须进入系统级时间契约与故障降级模型。
- 前序工作的少样本原型机制可用于少量说话人/口音/噪声样本下的声学-意图原型与安全校准，但需要「仅在高置信安全交互后更新」的防污染门控。

**本轮核心判断**：
1. **语音是流式概率意图证据 + 时间价值**：维护意图 belief $b_t(z)$（由部分/最终 ASR 假设、说话人、DOA、韵律、对话状态、轨迹上下文与感知共同更新），置信度 $\rho_t$；每条语音请求带 TTL 与年龄，过期/被取消/被新话语覆盖的事务不得执行。
2. **指代必须落到场景图与 ROS2 坐标系**：把话语中的 entity mention 与空间/动作语义对齐到跟踪对象、TF2 frame 与可操作 affordance；接地失败/多义产生歧义痛点 $a^{gnd}_t$，优先触发澄清或安全子集执行，而非盲动。
3. **风险感知澄清（VOI）**：澄清问句本身有打扰成本、等待成本和任务延迟；仅当「澄清带来的风险/误执行下降」超过等待与打扰成本时发问；等待期间保持当前安全动作或最小风险停靠，并设澄清超时与默认保守策略。
4. **双通路语音安全**：永远在线、确定性的 KWS/受限语法旁路（停/慢/过来/撤销/紧急）拥有最高优先级，可打断主通路并取消正在执行的 ROS2 action；主通路流式 ASR+NLU+（慢环）LLM 提供开放语义能力，但超时/低置信时只能建议或澄清，不能越过旁路与护盾。
5. **语音安全防火墙 + 授权**：$\mathrm{SF}$ 综合说话人授权（声纹/设备令牌/口令/许可等级）、物理可行性、语义安全（CASA-ROL 命题 + 共形认证）、语音-感知冲突、痛点风险，输出 accept / modify / clarify / reject；语言不可覆盖物理安全护盾（$P_t>\tau_P$ 或 $\|\eta_t\|>\tau_\eta$ 仍强制保守/最小风险）。
6. **ROS2 契约化**：为语音相关节点声明 QoS profile、deadline、liveliness、lifecycle 状态、callback group/executor 优先级与消息年龄上限；contract monitor 持续检查端到端延迟、队列积压、QoS 失配与节点活性；违约触发显式降级阶梯而非无限等待。
7. **事务化执行与抢占/取消**：语音请求形成 ROS2 action 事务 $X_t$，具备幂等 ID、优先级、TTL、前置条件、取消令牌与反馈/结果；新安全语音可抢占并取消旧 goal；长动作通过 action feedback 监控；过期/乱序/重复 goal 被拒绝。
8. **分层边缘-云部署**：KWS、安全停靠与 `ros2_control`/micro-ROS 留在实时域；流式 ASR/接地/防火墙在本机或边缘域；LLM/VLM 慢环任务规划在 companion/cloud 异步运行；跨域消息用 ROS2 时间戳/时钟同步与 staleness check，慢环不可用时可退回已验证的保守策略。
9. **语音驱动可重构运动与操作**：语音意图 belief 和解析出的语义 frame 作为附加条件进入 $\mathcal T_{voice}$、模式策略 $\pi_\theta$、GRACE-ROL 停靠/抓取规划；参数落到速度上限、步态、抓持力上限、停靠位姿约束；语音-痛点/感知冲突时执行「安全子集」或澄清。
10. **可解释、可审计、可回放**：记录流式假设、belief、接地图谱、澄清对话、防火墙裁决、事务状态机、QoS/延迟指标到 rosbag2；支持反事实回放与事故归因，并可用于离线学习与回归测试。
11. **少样本个性化与安全校准**：以少量说话人/口音/噪声样本建立语音意图与声学原型，温度/共形校准置信度；仅在高置信且任务成功的交互后更新原型，防止错误语音污染记忆。

**形式化框架（续 1–50，新增 51–67）**：

51. **流式语音观测流**：$\mathcal H_t=\{(u^{\ell},c^{\ell},t^{\ell},f^{\ell})\}_{\ell=1}^{L_t}$，其中 $u^\ell$ 为 ASR 第 $\ell$ 条假设文本（可为 partial 或 final），$c^\ell\in[0,1]$ 置信度，$t^\ell$ 时间戳，$f^\ell\in\{0,1\}$ 是否 final；语音上下文还包括 $e^{spk}_t$（说话人嵌入）、$\alpha^{auth}_t\in\{\text{none},\text{guest},\text{user},\text{admin}\}$（授权等级）、$\theta^{doa}_t$ 声源方向、韵律/紧迫度 $q_t=(\text{pitch},\text{energy},\text{rate})\to \upsilon_t\in[0,1]$。

52. **语音意图 belief**：$b_t(z)=P(z\mid\mathcal H_t,d_{t-1},\tau_{t-w:t},\phi_t)\propto b_{t-1}(z)^{\lambda_{decay}}\cdot \ell_{\kappa}(z\mid\mathcal H_t,d_{t-1},\tau_{t-w:t},\phi_t)\cdot \ell_{perc}(\phi_t\mid z)$，归一化于 $\Delta(\mathcal Z)$；$\rho_t=1-\mathcal H(b_t)/\log|\mathcal Z|$（或 max-prob）为置信度，$\lambda_{decay}\in(0,1]$ 为时序遗忘因子；部分假设可更新 belief 但需满足 $\rho_t\ge\tau^{partial}$ 才能触发预备行为。

53. **指代接地映射**：语义解析得到提及集合 $\mathcal E_t$（对象/位置/动作/程度）；接地映射 $\Gamma_t:\mathcal E_t\to\mathcal O_t\times\mathcal F^{TF}_t\times\mathcal A_t$，其中 $\mathcal O_t$ 为场景跟踪对象、$\mathcal F^{TF}_t$ 为 TF2 坐标系（机器人基座/相机/地图/用户朝向）、$\mathcal A_t$ 为可操作 affordance；接地置信度 $\gamma_t(e)\in[0,1]$，接地歧义 $a^{gnd}_t=1-\frac{1}{\max(1,|\mathcal E_t|)}\sum_{e\in\mathcal E_t}\gamma_t(e)$；未接地提及集合 $\mathcal E^{unk}_t=\{e:\gamma_t(e)<\tau_\gamma\}$。

54. **对话状态与澄清价值**：对话状态 $d_t=(\text{last\_speaker},\text{pending\_question},\text{commitments},n_{clarify},\text{deadline}_{clarify})$，承诺集合记录已确认但未完成/未取消的事务；澄清问句 $Q$ 的价值
$$
V_{clar}(Q\mid b_t,d_t)=\mathbb E_{y\sim P(y\mid Q)}[\Delta \text{Risk}_{Q,y}]-\lambda_{time}\mathbb E[\Delta t_{clar}]-\lambda_{nui}C_{nui}(Q)-\lambda_{delay}C_{miss},
$$
仅当 $V_{clar}>\tau_{VOI}$ 且 $n_{clarify}<n_{max}$ 时发问；否则在安全子集、当前安全动作或保守模式中选风险最小者，并在超时后执行默认保守策略。

55. **语音安全防火墙**：$\mathrm{SF}(q_t,s_t,b_t,\Gamma_t,P_t,\eta_t,\kappa_t)\to\{\text{accept},\text{modify},\text{clarify},\text{reject}\}$。令请求 $q_t=(\hat z_t,\hat m_t,\hat\pi_t)$，接受条件包含：
   - 授权：$\alpha^{auth}_t\ge\alpha^{req}(\hat z_t,\hat\pi_t)$；
   - 物理可行与语义安全：$\mathrm{Feasible}(\hat m_t,\hat\pi_t\mid s_t,\ell_t)=1$ 且语义命题证书 $\mathrm{Cert}(q_t\mid\mathcal K_t)=1$（CASA-ROL/共形认证，风险上界 $\le\epsilon_{sem}$）；
   - 风险与冲突：$P_t\le\tau_P$ 且 $\|\eta_t\|\le\tau_\eta$ 或仅允许安全子集，且 $c_t^{vp}\le\tau_{conf}$；
   - 若需修改则 $\mathrm{modify}$ 输出同语义但满足约束的安全参数子集 $\hat\pi^{safe}_t$（如降低速度、限抓持力、改为停靠）；若无法给出语义等价的安全子集则转 clarify/reject。

56. **语音-感知冲突与权威度**：融合意图 $b^{fused}_t(z)\propto b_t(z)\cdot \ell_{perc}(\phi_t\mid z)$；冲突 $c^{vp}_t=\mathrm{JS}(b_t\,\|\,b^{perc}_t)$ 或对解析动作的物理不可行度；语音权威度 $\omega_t=\sigma(w^\top[\alpha^{auth}_t,\rho_t,\gamma_t,1-c^{vp}_t,1-P_t])$ 调制语音请求对模式决策的影响权重；低权威只允许澄清/建议，高权威仍需护盾。

57. **语音动作事务**：ROS2 action 级事务 $X_t=(\mathrm{id},\mathrm{utt\_id},\mathrm{seq},\mathrm{priority},\mathrm{ttl},\mathrm{deadline},q_t,\Gamma_t,\mathrm{precond},\mathrm{cancel\_token},\mathrm{safety\_class},\mathrm{state})$，优先级 $\mathrm{priority}\in\{P_0^{stop},P_1^{safety},P_2^{user},P_3^{clarify},P_4^{bg}\}$；状态机 `created → validated → committed → executing → done | cancelled | expired | rejected | failed`；接受条件 $t-\mathrm{ts}(X_t)\le\mathrm{ttl}$、`seq` 单调、前置条件仍成立、未取消；同一请求重复到达按 `id` 幂等处理。

58. **ROS2 契约图**：节点图 $\mathcal G_t=(\mathcal V_t,\mathcal E_t)$，每节点 $v$ 有生命周期状态 $l_v\in\{\text{unconfigured},\text{inactive},\text{active},\text{finalized},\text{failed}\}$、回调组/执行器优先级与 WCET 上界；每条边 $e$ 有 QoS 契约 $q_e=(\text{reliability},\text{durability},\text{deadline},\text{liveliness},\text{history},\text{depth})$；消息年龄 $\varsigma_t^m=t-\mathrm{stamp}(m)$，契约健康 $h_t=\bigwedge_{e\in\mathcal E_t}\mathbb 1[\text{deadline/liveliness/QoS satisfied}]$；超龄消息按策略丢弃（安全词除外）。

59. **端到端语音时间预算**：对优先级路径 $p\in\{\text{safety\_kws},\text{user\_cmd},\text{clarify},\text{slow\_plan}\}$，端到端延迟
$$
L_p=\sum_{v\in p}(t^{queue}_v+t^{compute}_v)+\sum_{e\in p}t^{transport}_e
$$
需满足 $L_p\le D_p$，其中安全旁路 $D_{stop}$ 最小（如 50–150 ms 量级，按硬件与平台校准），普通用户指令 $D_{user}$ 约 300–800 ms，慢环 LLM 规划 $D_{plan}$ 约 1–3 s 且不阻塞安全/控制路径；违约惩罚 $\mathcal L_{voice}=\max(0,L_p-D_p)\cdot\kappa_p$。

60. **ROS2 回调/执行器调度假设**：安全旁路 KWS、安全停靠、`ros2_control` 使用独立互斥回调组与高优先级实时执行器（PREEMPT_RT/CPU 隔离，或明确标注为软实时）；慢环 ASR/LLM/抓取规划在低优先级/后台执行器；零拷贝或进程内通信用于高频路径；任何回调不得持锁阻塞控制循环；看门狗周期 $\tau_{wd}$ 内未收到心跳/新状态即触发降级。

61. **语音条件化工具调用与模式选择**：工具调用扩展为
$$
\mathcal T_{voice}:(b_t,\Gamma_t,X_t,P_t,\eta_t,\phi_t,\ell_t)\to(m_t,\pi_t,\mathrm{act}_t),
$$
其中 $\mathrm{act}_t\in\{\text{execute},\text{clarify},\text{confirm},\text{hold},\text{cancel}\}$；语音语义 frame 约束 $m_t$ 与 $\pi_t$ 的可行域（速度/步态/抓持力/停靠位姿），GRACE-ROL 的 $A_{grasp}$ 与联合优化在语音目标/指代对象上条件化；物理护盾与共形安全证书对所有 $\mathrm{act}_t$ 结果保持最终约束。

62. **即时奖励与语音代价**：
$$
r_t=r_{task}-\lambda C_{reconf}-\eta u_t-\zeta P_t-\chi\mathcal L_{real}
-\lambda_{mis}C_{mis}(X_t)-\lambda_{clar}C_{clar}Q_t-\lambda_{wait}\Delta t_{wait}
-\lambda_{stale}\mathbb 1[\text{stale/cancelled executed}]
-\lambda_{voice}\mathcal L_{voice},
$$
其中 $C_{mis}$ 为误解/重说/人工纠偏代价，$Q_t$ 为澄清次数，$\Delta t_{wait}$ 为等待澄清时长；过期/已取消事务被执行设高代价；语音事务取消/抢占成功给予安全奖励（或避免重构代价）。

63. **ROS2 故障与降级阶梯**：节点/链路故障模式 $F_t=(\text{node\_failed},\text{topic\_stale},\text{qos\_incompat},\text{queue\_overflow},\text{clock\_skew},\text{network\_partition})$；降级策略 $\pi_{deg}$ 按严重度执行：正常 → 慢环降级（禁用 LLM/VLM 新规划）→ 冻结新语音事务（仅旁路安全词）→ 维持当前/最后安全模式 → 最小风险停靠/蹲伏/停止；故障恢复需经 lifecycle 重新激活 + 契约健康确认 + 重新验证后恢复。

64. **语音少样本原型与安全更新**：支撑集 $S_{voice}=\{( \mathcal H^{i},e^{spk,i},z^{i},\Gamma^{i},r^{i})\}_{i=1}^{K}$ 建立意图/声学原型 $\mu^{voice}_{z,s}$；内环适配意图编码器与声学校准温度；仅当 $\rho_t\ge\tau_{upd}$、任务成功、未发生误执行/澄清纠正且授权为 `user/admin` 时允许原型增量更新，并保留最近 $N$ 条可回滚记忆。

65. **审计与回放**：rosbag2 以统一时间基准记录 `/voice/hypotheses`、`/voice/intent_belief`、`/voice/grounding`、`/dialogue/state`、`/safety/firewall_decision`、`/safety/pain_state`、`/locomotion/transaction`、`/locomotion/mode`、`/control/cmd`、`/sys/contract_health` 与 TF；支持确定性回放决策链与反事实「若当时拒绝/澄清/降速」评估，形成回归测试集与事故归因报告。

66. **联合损失**：
$$
\mathcal L=\mathcal L_{det}+\beta\mathcal L_{consist}+\gamma_r\mathcal L_{ratio}
+\lambda_{fs}\mathcal L_{fs}+\lambda_{int}\mathcal L_{intent}
+\lambda_p\mathcal L_{pain}+\lambda_\eta\mathcal L_\eta
+\lambda_G\mathcal L_{grasp}+\lambda_{asr}\mathcal L_{asr}
+\lambda_{gnd}\mathcal L_{ground}+\lambda_{dlg}\mathcal L_{dialogue}
+\lambda_{sf}\mathcal L_{firewall}+\lambda_{aud}\mathcal L_{audit}
+\chi\mathcal L_{real}+\lambda_{voice}\mathcal L_{voice}
$$
其中 $\mathcal L_{firewall}$ 为授权/接受-拒绝/安全子集与共形校准损失，$\mathcal L_{dialogue}$ 为澄清策略 imitation/RL 与 VOI 校准损失，$\mathcal L_{ground}$ 为提及-对象-TF 对齐监督，$\mathcal L_{audit}$ 为回放/SLA 一致性回归损失。

67. **学习目标**：$\max_{\xi,\phi,\theta,\psi,\kappa,\dots}\mathbb E[\sum_t\gamma^t r_t]$，约束包括：安全护盾优先于语言、$L_p\le D_p$（软惩罚+运行时降级）、授权/语义证书条件、事务 TTL/取消不变量、以及少样本原型安全更新门控。

**下轮遗留**：
- 流式 ASR 的幻觉/否定词/谐音/多说话人鸡尾酒会场景下的高置信错误与共形校准；
- 声纹认证的抗重放/抗合成语音（deepfake）与隐私（常开麦克风、云端传输、最小化留存）；
- 多轮承诺、条件指令、指代消解与「刚才说的不算」的会话记忆管理；
- ROS2 异构网络/多机器人下的 DDS QoS 协商、时钟同步、跨机 action 取消与分布式一致性；
- 语音与 GRACE-ROL 抓取/负载动力学的安全协商（「抓高点/放下/递给我」）的力与倾覆约束；
- 澄清提问的语用自然度、跨文化韵律/情绪解释与过度澄清导致的交互疲劳；
- 慢环 LLM/VLM 非确定性输出的安全证书与可复现性；
- 真实嵌入式平台上的实时调度验证（PREEMPT_RT vs 非实时、MCU/micro-ROS、零拷贝）；
- 多语言/方言/代码切换与领域术语少样本适配；
- 语音事务与动态避障/痛点阈值在极端并发下的优先级/抢占抖动。

**本轮最大风险**：噪声、多说话人、口音或对抗音频下的流式 ASR 产生高置信错转写（尤其否定/方向/程度词），叠加指代接地错误与 ROS2 链路超时、乱序或队列积压，导致机器人执行错误或过期的语音事务（例如把「绕过移动障碍」听成「冲过去」或延迟执行「停」），在物理护盾来得及响应前造成碰撞、倾覆或抓取损坏；必须依靠旁路安全词、授权/语义防火墙、TTL 与取消不变量、契约监控及最坏情形降级缓解。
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
