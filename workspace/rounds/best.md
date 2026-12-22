# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：长程任务 / 步态规划）

> 检索日期：2026-12-22。本轮承接 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图）、SLAM-ROBUST（实例分割、同步 SLAM、三层碰撞势、动态障碍图、$G_{SLAM}$）与 SPEECH-SHIELD-ROL-v2（波束成形/SINR、N-best/共形/随机平滑、跨模态认证、竞赛训练、行为克隆、预训练 Whisper/CLIP、$G_{ASR}$）的全部积累，提出 **GAIT-LOOP-ROL**：Gait-Aware, Long-Horizon, Option-Orchestrated Planning for Robust Locomotion。核心主张：此前所有轮次解决的是「某一时刻的指令可信吗、某一时刻的障碍会撞吗、某一时刻的语音被篡改了吗」——它们是**逐帧/单命令的安全链**，但真实机器人任务是**长程的**（分钟到小时、跨房间跨楼层、含搜索/交付/巡检/归位），其核心风险从「单步误判」变成「**顶层任务计划与底层步态可行性失配、长时不确定性累积、进度停滞与死锁、能量/热/疲劳耗尽、步态模式切换失稳**」。本轮把**长程任务**从「一句高层目标」升级为「带时序逻辑约束、选项契约、进度势与活性保证的任务规约」，把**步态规划**从「速度跟踪黑盒」升级为「地形/落脚点/接触时序/稳定裕度/能量联合可行性的接触感知步态规划」，并用**任务-步态契约 + 乘积混合自动机 + 随时有效的长程监控**把两者真正耦合起来：高层计划若步态不可行就是幻想，步态若脱离任务进度就是原地踏步。

**直觉解释（先给画面，再给定义）**：
- **长程任务**：不是「往前走三步」，而是「先去二楼会议室取回红色文件夹，别走刚拖过水的楼梯，遇到人要让路，如果门关了就找另一条路，电量低于 20% 就先把东西放回并返回充电」。机器人得像一位**会记路、会分解、会看进度、会察觉卡死、会求助的管家**：它心里有一张「任务进度表」和一本「执行记忆」，知道自己做到第几步、哪些路走过、哪些选项失败过；它不是每一步都从头问人，也不是一头撞到黑，而是在「还能推进」时继续、在「推进不了」时重规划、在「不可恢复」前安全停驻并求助。
- **步态规划**：不是「把腿抬起来就行」，而是像在泥地/楼梯/窄桥上**踩点跳舞**：每一步踩在哪里（落脚点）、什么时候落地/离地（接触时序）、用走还是小跑还是上下楼步态、身体重心怎么晃、稳定裕度还剩多少、会不会打滑、耗多少电。步态不是高层语义下的一行 `velocity=(vx,vy,wz)`，而是一段受摩擦锥、支撑多边形、重心捕获点、摆动腿净空与地形可通行性约束的**混合动力学轨迹**。
- **为什么必须耦合**：「抱着易碎品穿过湿滑楼梯」这个任务选项会把步态契约收紧成「低重心、慢速、长双支撑、落脚点摩擦下界更高」；反过来，如果地形模型说前方只有 15cm 宽的落脚带，高层就该知道「抱着箱子小跑过去」这个计划不可行，从而改走绕行或先放下箱子。**任务给步态定约束，步态给任务报可行性**——二者不是上下级单向命令，而是带契约与监控的双向协商。
- **随时有效的监控（anytime-valid）**：长程任务可能跑几个小时，如果每帧都按「$H$ 步联合界」去卡误报，要么阈值越卡越松、要么误报越积越多。正确做法是像**连续审计**一样维护一个随时间始终有效的证据过程/置信序列：不管任务跑多久，只要没有足够证据证明安全，就不放行；一旦证据越过阈值，立刻触发重规划/降级/求助。这样既不会因为任务长而把安全预算稀释，也不会因为固定阈值的分布漂移而失灵。

**本轮动机**：
- QUASAR-ROL / SLAM-ROBUST / SPEECH-SHIELD-ROL-v2 的安全链是**反应式、保守式、无时间性**的：每帧检查障碍/指令/质量，触发就降级或澄清；但长程任务需要**活性（liveness）**——不能只会停，还要能持续推进、恢复、最终完成或明确求助。现有降级格只有「往下掉」，没有「任务级暂停/重规划/恢复」和「步态级安全驻停」的正式语义。
- 高层 MLLM 规划器与底层步态控制器之间存在**语义-物理鸿沟**：MLLM 生成「穿过碎石区并上楼」的选项序列，却不知道当前步态模式、关节热限制、估计摩擦、摆动净空与能量预算是否允许；底层步态 MPC 跟踪速度，却不知道任务截止期、下一步是否要拿取/交付、是否该为搜索保守留电。朴素串联会出现「计划永远不可行」或「局部能走但任务完不成」两类失败。
- **步态规划本身是长程风险的主要物理来源**：接触时序错误→跛行/打滑/摔倒；落脚点估计偏差（地形可变形、坡度、摩擦不确定）→支撑失效；步态模式切换（走→小跑→上楼）若不带相位对齐和稳定裕度检查→切换瞬间摔倒；长时间行走的关节发热/疲劳/载荷变化会让同一组步态参数从安全变危险。必须把这些做成**显式的接触安全约束与共形可通行性集合**。
- 长程任务中**不确定性会累积且相关**：同一光照/地形/摩擦误差会在多步之间相关，不能用独立假设把每步风险相乘；固定校准阈值在分布漂移下会失效。需要**随时有效的序贯校准、风险预算分配与依赖感知的保守界**，并明确哪些失败可恢复、哪些进入不可恢复域。
- 长程任务还天然需要**记忆与主动感知**：「找红色文件夹」需要在语义图上维护对象位置信念并主动选择视角/路径获取信息；「上次这条路失败过」需要失败记忆避免反复踩坑。没有记忆的重规划会退化成原地打转。

**本轮核心判断**：
1. **任务 = 时序逻辑规约 + 自动机**：把长程自然语言任务编译成 scTLTL 公式 $\varphi$ 与确定性自动机 $\mathcal A_\varphi$；高层规划不是生成一段自由文本，而是在选项图上生成满足 $\varphi$ 的选项序列，并用共形计划集 $\mathcal C^{plan}_t$ 控制规划覆盖风险。
2. **选项 = 技能 + 步态契约**：每个选项 $o$ 不只是策略与终止条件，还携带步态契约 $C_o$（允许步态模式、速度上限、最小稳定裕度、截止期、能量预算、必须满足的谓词）；计划可执行当且仅当相邻选项的契约在边界状态上可衔接，避免「语义说得通、物理做不到」。
3. **任务-步态乘积混合自动机**：以 $H_t=(q_t,m_t,x_t)$ 同步任务自动机状态 $q_t$、步态模式 $m_t$ 与连续机器人状态 $x_t$；所有切换都要满足守卫条件，且只允许在**切换安全区**（双支撑/相位对齐/两模式均可行）内进行，避免切换瞬间失稳。
4. **接触感知、可通行性共形的步态规划**：由 SLAM-ROBUST 的高程/实例/可通行性图构造落脚点 afforded 集合 $\mathcal F_t$，用共形预测给摩擦/坡度/可变形性下界；步态 MPC 显式优化接触时序、落脚点、重心轨迹与能量，并受摩擦锥、接触力旋量锥、捕获点/支撑多边形稳定裕度与三层碰撞势约束。
5. **步态质量向量与资源感知**：$q^{gait}_t$（可通行性、打滑风险、稳定裕度、模式置信、能量裕度、接触反馈）与剩余电量/热/关节负载/载荷一起进入长程规划与降级判断；资源不是事后监控，而是计划可行性的一部分。
6. **长程监控 = 时序安全/活性 + 进度势 + 随时有效校准**：用 MTL 监控安全/响应/活性属性，用进度势 $\Phi_{prog}$ 检测停滞；用 e-process/序贯共形保证在无界时域上误报/漏报受控，避免随任务长度线性膨胀的 union bound；一旦风险越界或停滞超窗，触发重规划/恢复/求助。
7. **可恢复性与降级格扩展**：定义系统可行性核（viability kernel）与安全驻停可达性；新增 $G_{gait}$（步态级安全驻停/保守爬行）与 $G_{task}$（任务级暂停/重规划/求助），与 $G_{ASR}$、$G_{SLAM}$、$G_4$、$G_2$ 组成统一优先级/动作集格：物理步态安全 $>$ 指令认证 $>$ 碰撞势 $>$ 任务暂停 $>$ 常规降级，且永远保留安全驻停作为最后兜底。
8. **分层训练**：高层以受约束解码 + 行为克隆/偏好微调 + 计划验证器训练；中层以选项 critic/进度塑形 + 契约违反惩罚训练；底层以相位条件残差策略 + 接触隐式 MPC/强化学习 + 对抗地形/打滑课程训练；用演示与预训练视觉语言模型提供先验，用课程学习把时域从短拉长。
9. **长程记忆与主动感知**：维护情节记忆（子目标结果、失败原因、确认记录）与语义记忆（对象位置信念、可通行性历史）；在搜索类任务中显式优化信息增益，在失败后检索原因避免重复失败，在多人/多指令场景中保留指令归属与确认状态。

**形式化框架（全新编号 156–185）**：
156. **长程任务时序规约**：$\varphi\in\mathrm{scTLTL}$ 定义在谓词集合 $\Pi=\{\mathrm{near}(o),\mathrm{holding}(o),\mathrm{visited}(\ell),\mathrm{door\_open}(d),\dots\}$ 上；有限轨迹 $\xi_{0:T}$ 的满足由确定性自动机 $\mathcal A_\varphi=(Q,q_0,\Sigma,\delta,F)$ 判定，$q_T\in F$ 即任务完成；鲁棒度 $\rho_\varphi(\xi)\in\mathbb R$ 度量远离违例的程度。
157. **任务进度与进度势**：进度向量 $\pi_t\in[0,1]^K$ 表示各子目标完成度；进度势 $\Phi_{prog}:Q\to\mathbb R_{\ge0}$ 满足 $\Phi_{prog}(F)=0$ 且沿可行推进单调下降，或由演示学习为期望剩余宏步数；窗口进度 $\Delta_W\Phi_{prog}=\Phi_{prog}(q_{t-W})-\Phi_{prog}(q_t)$。
158. **选项与步态契约**：选项 $o=(I_o,\pi_o,\beta_o,C_o)$，$I_o$ 为启动条件，$\pi_o$ 为低层/步态策略，$\beta_o$ 为终止条件；契约
$$
C_o=(M_o^{allow},\,v_o^{max},\,m_o^{min},\,T_o^{max},\,E_o^{max},\,\Phi_o^{req}),
$$
分别限制允许步态模式、速度、稳定裕度下界、时长、能量与必须维持的谓词；契约违反残差 $\rho_{C_o}(t)=\max(\frac{v_t-v_o^{max}}{v_o^{max}},\frac{m_o^{min}-m_t}{m_o^{min}},\dots)_+$。
159. **计划共形集**：候选选项序列 $\sigma=(o_1,\dots,o_L)$ 的非一致性分数 $s^{plan}(\sigma)=-\log p(\sigma\mid \varphi,\mathcal M^{sem}_t)+\lambda_{feas}(1-\hat f_{feas}(\sigma))$，$\mathcal C^{plan}_t=\{\sigma:s^{plan}(\sigma)\le \hat q^{plan}_{1-\delta_{plan}}\}$，其中 $\hat f_{feas}$ 为可行性预测；保证真实可行计划以 $\ge1-\delta_{plan}$ 落在集中。
160. **步态状态与参数**：四足相位 $\vartheta_t\in[0,2\pi)^4$、接触位 $c_t\in\{0,1\}^4$、步态参数 $g_t=(\beta,T_{step},v_x,v_y,\omega_z,h_{com},h_{swing},L_{step},k_{raibert})$；相位时钟 $\vartheta_{t+1}=\vartheta_t+2\pi\Delta T/T_{step}\pmod{2\pi}$，摆动/支撑由相位区间与占空比 $\beta$ 决定。
161. **步态模式图**：$\mathcal G_{gait}=(M,E_{gait},\mathrm{Guard})$，$M=\{\mathrm{stand},\mathrm{walk},\mathrm{trot},\mathrm{stairs}^{up},\mathrm{stairs}^{down},\mathrm{recovery},\dots\}$；边 $(m\to m')$ 仅在 $\mathrm{Guard}_{m\to m'}(\mathcal F_t,m_t,q_t,g_t)=1$ 时允许，含地形、载荷、稳定裕度、指令命令与任务契约条件。
162. **落脚点可通行性**：候选落脚点 $p$ 的 afforded 分数
$$
A_{footh}(p)=w_1\mathrm{Flat}(p)+w_2\mathrm{Slope}^{-}(p)+w_3\mathrm{Fric}^{-}(p)+w_4\mathrm{Clear}(p)-w_5\nu_{terrain}(p),
$$
可行域 $\mathcal F_t=\{p\in\mathrm{Free}_t:A_{footh}(p)\ge\tau_{footh}\}$；摩擦/坡度/可变形性经共形下界给出 $[\underline\mu,\overline\mu]$、$[\underline s,\overline s]$，规划只用保守下界。
163. **接触与稳定约束**：捕获点 $\xi^{cp}_t=x^{com}_t+v^{com}_t/\omega$（$\omega=\sqrt{g/h_{com}}$）；支撑多边形 $\mathcal P(c_t)$；稳定裕度 $m_{stab}=d(\xi^{cp}_t,\partial\mathcal P)\cap$ 接触力旋量锥余量；约束 $m_{stab}\ge m_{min}(g_t)$、$w_t\in\mathcal C_{wrench}(\underline\mu)$、摆动腿净空 $z_t\ge h_{swing}$。
164. **接触隐式步态 MPC**：在预测时域 $N_g$ 上求解
$$
\min_{\{c,p,x,u\}}\ \sum_{k=0}^{N_g-1}\big(\ell_{track}+\ell_u+\lambda_e E_k+\lambda_{risk}R_{terrain,k}\big)+\lambda_{stab}\max(0,m_{min}-m_{stab,k})
$$
s.t. 质心/单刚体动力学 $x_{k+1}=f_g(x_k,u_k,c_k)$、$\mathcal F_t$ 落脚点约束、摩擦/旋量锥、三层碰撞势 $\Phi_{pixel}/\Phi_{geom}/\Phi_{global}\le0$、摆动净空与接触时序；以 MIQP 或松弛 QP + 接触补全求解，20–100Hz 重规划。
165. **步态质量向量**：$q^{gait}_t=(\hat T^{trav}_t,\hat r^{slip}_t,m_{stab,t}/m_{max},\hat c^{mode}_t,e^{margin}_t,\mathrm{contact\_ok}_t)$，各分量附共形区间；并记录 $q^{gait}_t$ 的不确定半径用于风险预算。
166. **任务-步态契约满足**：对选项 $o$ 在区间 $[t_0,t_1]$ 上的混合轨迹，$S_o=\mathbf 1[\forall t\in[t_0,t_1],\rho_{C_o}(t)=0\land \Phi_o^{req}\text{ 成立}]$；组合计划可行当且仅当 $\forall i\,S_{o_i}=1$ 且相邻选项切换满足 $\mathrm{Guard}$ 与边界状态衔接。
167. **乘积混合自动机**：$\mathcal H=(\mathcal A_\varphi\times\mathcal G_{gait},X,E_{trans},\mathrm{Inv})$，状态 $H_t=(q_t,m_t,x_t)$，离散转移由任务谓词推进、步态模式切换与安全闸门共同守卫；切换安全区 $\mathcal S_{switch}(m,m')=\{x:\mathcal F_t\text{ 对 }m,m'\text{ 均可行}\land\vartheta_t\in\Theta_{m\to m'}\land m_{stab}\ge m_{sw}\}$。
168. **长程风险预算与随时有效监控**：分配每步风险预算 $r_t$ 使累计 $\sum_t r_t\le\varepsilon_{safe}$；用 e-process 检验
$$
E_t(\lambda)=\prod_{s\le t}\big(1+\lambda_s(X_s-p_0)\big),\qquad \Pr[\exists t:E_t\ge1/\alpha]\le\alpha
$$
（Ville 不等式），其中 $X_s$ 为违例指示、$p_0$ 为名义上界；或使用序贯共形置信序列给出时间一致覆盖，避免 $H$ 倍 union bound 稀释。
169. **时序安全/活性规约**：$\varphi_{safe}=\square(\neg collision\land m_{stab}\ge m_{min}\land(\mathrm{valid\_cmd}\lor\mathrm{paused}))$；$\varphi_{live}=\lozenge(\mathrm{Accept}\lor\mathrm{Help})$；$\varphi_{resp}=\square(\mathrm{Risk}\Rightarrow\lozenge^{\le\Delta_s}\mathrm{Safe})$；$\varphi_{budget}=\lozenge^{\le H_{max}}(\mathrm{Accept}\lor\mathrm{Escalate})$。
170. **停滞检测**：若 $q_t\notin F$ 且窗口 $\Delta_W\Phi_{prog}<\epsilon_{prog}$（或 $\Phi_{prog}$ 非下降）持续 $W$ 步，则判停滞 $Stag_t=1$；设计 $\Phi_{prog}$ 为 proper 势函数以保证无虚假永久停滞。
171. **重规划/恢复算子**：$\Gamma_{long}=(\mathbf 1[\rho_\varphi<0],\mathbf 1[Stag_t=1],\mathbf 1[\mathcal F_t=\emptyset\lor\text{MPC infeasible}],\mathbf 1[e_t<e_{res}],\Gamma_{asr},\Gamma_{slam},\mathbf 1[T_{budget}\text{ 风险超阈}])$；恢复动作空间 $\mathcal A_{rec}=\{\text{replan},\text{recover\_gait},\text{request\_help},\text{return\_home},\text{abort},\text{degrade}\}$，由恢复自动机按 $\Gamma_{long}$ 选择。
172. **降级格扩展**：新增 $G_{gait}$（安全驻停/保守爬行，禁止新落脚点）与 $G_{task}$（暂停任务、重规划或求助）；优先级
$$
G_{gait}\sqsupset G_{ASR}\sqsupset G_{SLAM}\sqsupset G_{task}\sqsupset G_4\sqsupset G_2\sqsupset\mathrm{Normal},
$$
多闸门同时触发时取动作集交集（更保守者生效），且任何模式下保留安全驻停兜底。
173. **分层训练目标**：高层以任务成功、$\rho_\varphi$ 与计划可行性奖励/约束训练；中层最小化选项 critic 损失 + 进度塑形 + 契约违反惩罚；底层以
$$
r_t=\alpha_1\Delta\Phi_{prog}+\alpha_2 r_{task}+\alpha_3 r_{safe}-\alpha_4 E_t-\alpha_5\rho_{C_o}(t)
$$
训练，辅以地形/打滑/载荷/热漂移的课程与对抗扰动；演示数据做行为克隆锚定。
174. **相位条件步态策略**：$\pi_{\theta}(a_t\mid s_t,\vartheta_t,g_t,z_t)$ 输出相对名义摆动/支撑轨迹的残差，由 CPG 相位时钟驱动；动作经执行器安全壳投影到关节限位/力矩/接触约束内，MPC 提供步态参数 $g_t$ 与接触时序，策略负责快速跟踪与扰动抑制。
175. **任务规划器（慢回路）**：双速率 MLLM 在 $1$–$5$Hz 生成候选选项序列，受自动机状态约束解码（只保留使 $\rho_\varphi$ 不恶化/可完成的转移）；验证器检查契约与可通行性；从 $\mathcal C^{plan}_t$ 内用束搜索/前瞻 rollout 选择计划；谓词通过开放词表语义图落地。
176. **长程记忆**：情节记忆 $\mathcal M^{epi}_t$ 记录选项执行结果、失败原因、确认记录与时间戳；语义记忆 $\mathcal M^{sem}_t$ 维护对象/位置/可通行性信念；检索增强规划，带 TTL 与一致性检查，避免重复踩坑与过期信息误导。
177. **资源与退化状态**：$r_t=(e^{bat}_t,e^{therm}_t,e^{joint}_t,m^{payload}_t)$；能量模型约束长程预算并预留返航电量 $e_{res}$；热/关节负载/载荷变化会收紧可达步态集与契约阈值 $C_o$，规划必须显式考虑。
178. **异步分层时延与截止期**：任务规划 $1$–$5$Hz（$D_{task}$），步态规划/MPC $20$–$100$Hz（$D_{gait}$），底层次 $500$–$1000$Hz（$D_{ctrl}$），安全监控 $\ge1$kHz；任何上层超时则沿用最后有效计划或进入 $G_{task}$/$G_{gait}$，不允许因计算延迟用过期步态继续执行。
179. **长程评测协议**：按任务时域长度 $L$、地形类型、动态障碍/人、载荷与资源约束分层；核心指标为任务成功率、scTLTL 满足率、$\rho_\varphi$、倒地率、碰撞率、危险指令误执行率、重规划成功率、求助率、完成时间、能耗/米、步态稳定裕度分布、模式切换成功率与死锁/停滞率。
180. **安全-活性联合界**：$\Pr[\text{unsafe}\lor\text{deadlock}]\le \varepsilon_{safe}+\alpha_{seq}+\delta_{plan}+\delta_{gait}+\epsilon_{contract}+\epsilon_{rec}$；各项分别对应风险预算、随时有效校准、计划覆盖、步态/地形模型失配、契约执行与恢复失败；相关性通过保守依赖界/共享因子模型估计，不假设独立相乘。
181. **可行性核与可恢复性**：定义混合自动机的安全可行性核 $\mathcal K_{viable}$：从任意状态均存在控制策略在 $T_{stop}$ 内到达安全驻停且不越出约束；规划和恢复策略必须保持在 $\mathcal K_{viable}$ 内，进入不可恢复域前触发求助/驻停。
182. **步态模式切换安全**：切换 $m\to m'$ 必须满足相位/接触事件对齐（如双支撑、指定相位窗口 $\Theta_{m\to m'}$）、两模式在重叠域内均稳定可行、以及滞回驻留 $K_{sw}$ 步防抖；禁止摆动中切换；若守卫不满足则延迟切换或保持当前模式。
183. **分布漂移与在线自适应**：用变点检测/残差监测识别地形或摩擦分布漂移，在保持安全驻停可达前提下做有界系统辨识与共形重校准；漂移期间收紧阈值、缩短重规划周期，防止旧校准把长程风险带偏。
184. **主动感知与信息增益**：对象位置信念 $b_t(o)$ 与语义图联合；搜索/巡检时以信息增益 $I(o;\text{观测})$ 与路径/步态代价的比值选择视角或子目标，避免长程盲目搜索耗尽资源。
185. **端到端执行审计**：每一步记录 $(q_t,m_t,\text{计划},\text{步态},q^{gait}_t,\Gamma_{long},\text{降级},\text{恢复动作})$ 的有符号可回放日志，用于事后归因、共形重校准与安全责任审计。

**下轮遗留**：
- 长程规划器（MLLM）的幻觉与组合泛化：如何用形式化验证/约束解码在不牺牲开放性的前提下保证计划可完成？
- 接触隐式 MPC 的机载实时求解：MIQP 最坏复杂度与松弛误差界，能否用学习热启动/扩散规划器加速并保持可行性？
- 随时有效共形/e-process 在强时间相关、非平稳地形与共享扰动下的有效性；风险预算在任务层与安全层之间如何最优分配？
- 可行性核的可计算性：高维混合动力学下如何近似 $\mathcal K_{viable}$ 并给出可证明的驻停时间 $T_{stop}$？
- 步态切换/恢复策略在真机上的失稳边界：摔倒前保护、柔顺落地与重新站起。
- 长程人机交互：何时该求助/复述、如何避免频繁打断、多人环境下任务归属与确认状态如何跨时域保持？
- 长程任务中的抓取/操作与步态耦合（hold-and-carry、开门、上下楼搬运）与跨楼层导航。

**本轮最大风险**：长程任务的安全与完成度同时依赖「任务自动机/契约 + 接触感知步态 MPC + 随时有效监控 + 强保守降级」多层的精细配合——若契约/步态约束设得过严或进度势设计不当，机器人会在真实非结构地形中频繁停滞、重规划甚至长时间驻停，任务成功率被保守性拖垮；若为了流畅而放松接触约束或监控阈值，长程相关误差与分布漂移又可能在某一刻同时击穿稳定裕度/校准预算造成摔倒或静默死锁，因此必须把「驻停可行性核 + 步态切换安全守卫 + 随时有效风险预算」作为不可协商的硬底线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GAIT-LOOP-ROL: Gait-Aware, Long-Horizon, Option-Orchestrated Planning for Robust Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图 $\mathcal M^{sem}_t$）、SLAM-ROBUST（实例分割、同步 SLAM、三层碰撞势 $\Phi_{pixel}/\Phi_{geom}/\Phi_{global}$、动态障碍图 $\mathcal B^{dyn}_t$、降级 $G_{SLAM}$）与 SPEECH-SHIELD-ROL-v2（$\gamma_{SINR}$、$\mathcal H_t$、$\Phi(h)$、$\mathcal C_t$、$r_{cert}$、$\gamma_{auth}$、$G_{ASR}$、$B_{danger}$、行为克隆 $\mathcal D_{BC}$、质量向量 $q_t$）的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $\varphi\in\mathrm{scTLTL}$ | 长程任务时序逻辑规约（谓词集合 $\Pi$） |
| $\mathcal A_\varphi=(Q,q_0,\Sigma,\delta,F)$ | 判定 $\varphi$ 的确定性自动机，接受状态集 $F$ |
| $q_t=\delta^*(q_0,\xi_{0:t})$ | 任务自动机当前状态 |
| $\pi_t\in[0,1]^K$ | 子目标进度向量 |
| $\Phi_{prog}(q)$ | 进度势函数，$F$ 上为 $0$；$\Delta_W\Phi_{prog}$ 为窗口进度 |
| $o=(I_o,\pi_o,\beta_o,C_o)$ | 选项/技能元组：启动条件、策略、终止条件、步态契约 |
| $C_o=(M_o^{allow},v_o^{max},m_o^{min},T_o^{max},E_o^{max},\Phi_o^{req})$ | 选项的步态/资源契约 |
| $\rho_{C_o}(t)$ | 契约违反残差（非负） |
| $\sigma=(o_1,\dots,o_L)$ | 候选选项序列（长程计划） |
| $\mathcal C^{plan}_t$ | 计划共形集（覆盖 $1-\delta_{plan}$） |
| $\hat f_{feas}(\sigma)$ | 计划可行性预测器输出 |
| $\vartheta_t\in[0,2\pi)^4$ | 四足相位向量 |
| $c_t\in\{0,1\}^4$ | 接触位（1=支撑，0=摆动） |
| $g_t=(\beta,T_{step},v_x,v_y,\omega_z,h_{com},h_{swing},L_{step},k_{raibert})$ | 步态参数 |
| $\mathcal G_{gait}=(M,E_{gait},\mathrm{Guard})$ | 步态模式图与切换守卫 |
| $A_{footh}(p)$ | 落脚点 afforded 分数 |
| $\mathcal F_t$ | 可行落脚点集合 |
| $m_{stab}$ | 捕获点/支撑多边形稳定裕度（含旋量锥余量） |
| $\mathcal C_{wrench}(\underline\mu)$ | 保守摩擦下的接触力旋量锥 |
| $q^{gait}_t$ | 步态质量向量（六维带共形区间） |
| $S_o$ | 选项契约满足指示 |
| $\mathcal H=(\mathcal A_\varphi\times\mathcal G_{gait},X,E_{trans},\mathrm{Inv})$ | 任务-步态乘积混合自动机 |
| $\mathcal S_{switch}(m,m')$ | 模式切换安全区 |
| $r_t,\varepsilon_{safe}$ | 每步风险预算与累计安全预算 |
| $E_t(\lambda)$ | e-process 证据过程；$\alpha_{seq}$ 为时序校准误报水平 |
| $\Gamma_{long}$ | 长程事件触发向量 |
| $\mathcal A_{rec}$ | 恢复动作集合 |
| $G_{gait},G_{task}$ | 步态级、任务级降级模式 |
| $\mathcal M^{epi}_t,\mathcal M^{sem}_t$ | 情节记忆、语义记忆 |
| $r_t^{res}=(e^{bat},e^{therm},e^{joint},m^{payload})$ | 资源与退化状态 |
| $\mathcal K_{viable}$ | 安全可行性核 |
| $\Theta_{m\to m'}$ | 模式切换允许相位窗口 |
| $D_{task},D_{gait},D_{ctrl}$ | 任务/步态/底层控制截止期 |
| $\mathcal D_{demo},\mathcal D_{terrain},\mathcal D_{mission}$ | 演示、地形/运动、任务规约数据集 |

### 0.2 算法步骤

**算法 1：GAIT-LOOP-ROL 离线训练**
```
输入：已训练 QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-ROL-v2 模型，
      任务规约集 D_mission，地形/运动数据集 D_terrain，演示集 D_demo，
      预训练视觉语言规划器 f_plan、视觉/地形编码器 f_vis，
      机器人运动学/动力学参数，校准集 D_cal
输出：π_task*，G_task*，π_gait*，落脚点可通行性模型，步态 MPC 参数，
      Φ_prog*，失败原因分类器，随时有效监控阈值，契约阈值 C*，
      计划共形阈值 q̂^{plan}_{1-δ_plan}，记忆模式，亚稳态可行性核代理

1. 任务编译与自动机构造：
   - 将 D_mission 中自然语言长程任务编译为 scTLTL 公式 φ 与 DFA A_φ；
   - 将谓词 Π 对齐到 SLAM-ROBUST 的开放词表语义图 M_sem 与几何谓词；
   - 定义/初始化进度势 Φ_prog（或由演示学习期望剩余宏步数）。

2. 选项图与步态契约构建：
   - 从演示与运动数据抽取候选技能选项 o=(I_o,π_o,β_o,C_o)；
   - 由步态稳定性/能量/速度/载荷条件标定契约 C_o 与切换守卫 Guard；
   - 构建 G_task 与模式图 G_gait，标注切换安全区 S_switch 与相位窗口 Θ。

3. 地形/落脚点/打滑建模与共形校准：
   - 用 SLAM-ROBUST 高程/实例/语义图训练 A_footh(p)、摩擦/坡度/可变形性估计器；
   - 在 D_cal 上做共形校准，得到 [μ̲,μ̄],[s̲,s̄] 与 OOD/漂移检测阈值；
   - 训练系统辨识/残差观测器用于在线漂移监测。

4. 步态规划器与底层策略训练：
   - 实现接触隐式步态 MPC（SRBD/质心动力学、接触时序、落脚点、旋量锥、
     三层碰撞势、摆动净空、能量与地形风险）；
   - 以 MPC/演示初始化相位条件残差策略 π_θ(a|s,ϑ,g,z)；
   - 用课程强化学习/MPC 引导训练，加入地形随机化、对抗打滑/载荷/热扰动；
   - 标定执行器安全壳投影与 G_gait 安全驻停策略，验证驻停可达 T_stop。

5. 进度势与失败分类器：
   - 在仿真/演示中拟合 Φ_prog(q_t) 与停滞检测阈值 (ε_prog,W)；
   - 训练失败原因分类器（地形不可行/契约违反/规划错误/资源不足/指令冲突）；
   - 定义 Γ_long 与恢复自动机 A_rec。

6. 随时有效监控校准：
   - 在 D_cal 上确定名义违例上界 p_0 与 e-process 权重 λ_t；
   - 序贯共形/置信序列校准，使 ∀t 覆盖误差 ≤ α_seq；
   - 分配层间风险预算 r_t 与安全预算 ε_safe，标定 α_seq、δ_plan、δ_gait。

7. 任务规划器与计划共形集：
   - 微调 f_plan 做受 DFA 状态约束的解码（只允许合法转移/可完成动作）；
   - 训练可行性预测器 f_feas 与计划非一致性分数 s^{plan}；
   - 在 D_cal 上取 q̂^{plan}_{1-δ_plan} 保证可行计划覆盖；
   - 行为克隆/偏好微调 + 计划验证器联合训练。

8. 联合微调与课程：
   - 课程：时域长度 L 由 1→L_max，地形难度/打滑/动态障碍逐步升级；
   - L_total = L_prev + λ_task L_task + λ_opt L_option + λ_gait L_gait
              + λ_mon L_monitor + λ_contract L_contract + λ_bc L_BC_demo；
   - 保留 QUASAR-ROL / SLAM-ROBUST / SPEECH-SHIELD 的全部安全损失与行为克隆锚定。

返回 dict(task_planner=π_task*, option_graph=G_task*, gait_policy=π_gait*,
          mpcc=gait_mpc*, affordance=A_footh*, progress=Φ_prog*,
          monitor=(λ_t,p_0,α_seq,ε_safe,r_t),
          contracts=C*, q_plan=q̂^{plan}_{1-δ_plan}, memory_schema=Mem,
          viable_kernel=K_proxy, gait_graph=G_gait*, tau=(τ_footh,m_min,v_max,...)).
```

**算法 2：GAIT-LOOP-ROL 在线执行（分层推理）**
```
输入：(o_t, PC_t, state, mission φ, prev_plan, prev_confirmed_cmd, θ_current)
慢回路（1–5Hz，任务规划）：
1. 更新语义图 M_sem、高程/可通行性图、动态障碍图与记忆 M_epi/M_sem；
2. 更新任务自动机 q_t ← δ(q_t, predicates_t)，计算 ρ_φ、Φ_prog、Δ_W Φ_prog；
   - 若 q_t ∈ F → mission_complete；
   - 若 Δ_W Φ_prog < ε_prog 持续 W 步 → Stag_t=1，标记重规划；
3. 若任务起始/自动机状态变化/Γ_long 触发重规划：
   - 受约束解码生成候选 σ，验证 DFA 合法性与契约；
   - 计算 C^{plan}_t 并选择 σ*（束搜索/rollout 评估进度势与资源）；
   - 更新 prev_plan 与当前选项 o*。

中回路（20–100Hz，步态规划）：
4. 由 SLAM-ROBUST 得高程/实例/动态障碍，计算 A_footh(p) 与 F_t；
5. 由模式图 G_gait 选择模式 m_t：
   - 守卫满足地形/载荷/任务契约/安全闸门；
   - 若需切换，检查 x_t ∈ S_switch(m_{t-1},m_t) 与相位 ϑ_t ∈ Θ；
     否则延迟切换或进入 recovery；
6. 求解接触隐式步态 MPC，得接触时序 c_{t:t+N}、落脚点 p、g_t、名义质心轨迹；
   - 若不可行 → Γ_long 触发 recover_gait/replan/help；
7. 计算 q^{gait}_t 并检查契约残差 ρ_{C_{o*}}(t) 与资源 r_t^{res}。

快回路（500–1000Hz，底层控制与安全）：
8. 相位条件策略 π_gait(a|s,ϑ,g,z) 跟踪 MPC/接触时序；
   - 经执行器安全壳投影到关节限位/力矩/接触约束；
   - 叠加三层碰撞势约束与动态障碍避让；
9. 更新接触状态 c_t、ϑ_t、x_t 与接触反馈/打滑观测。

监控与仲裁（≥1kHz 安全监控）：
10. 更新随时有效监控：e-process E_t(λ_t)、序贯共形区间、风险预算 r_t；
    - 计算 Γ_long = (MTL违例, Stag, MPC不可行, 资源不足, Γ_asr, Γ_slam, 预算风险)；
    - 若 E_t(λ_t) ≥ 1/α_seq 或 Gamma_long > 0 → 进入恢复/降级仲裁；
11. 统一降级格：G_gait ≻ G_ASR ≻ G_SLAM ≻ G_task ≻ G_4 ≻ G_2 ≻ Normal；
    - 多闸门同时触发时取最严动作集交集；
    - G_gait：安全驻停或保守爬行；G_task：暂停任务/重规划/求助；
12. 恢复动作（由 A_rec 选择）：
    - replan：从 C^{plan}_t 重新规划选项序列；
    - recover_gait：进入 recovery 模式重新建立稳定支撑再切换；
    - request_help：带失败原因/最后安全状态向用户求助；
    - return_home/abort：按资源与任务约束安全返航或终止；
13. 记录审计日志 (q_t,m_t,计划,步态,q^gait,Γ_long,降级,恢复)；
14. 若 q_t ∉ F 且 Γ_long = 0 → 继续执行，注入 q_cmd/q_gait 到 QUASAR-ROL q_t。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 任务编译（scTLTL→DFA） | $O(|\varphi|\cdot 2^{|\Pi|})$（实际受限谓词） | $O(|Q|)$ | 离线一次，在线查表 |
| 自动机状态更新 | $O(1)$ | $O(|Q|)$ | 每帧谓词评估 |
| 任务规划（MLLM + 束搜索） | $O(T_{plan}+B\cdot L\cdot|\mathcal O|)$ | $O(B\cdot L)$ | 1–5Hz，事件触发 |
| 计划共形集 | $O(|\mathcal C^{plan}|)$ | $O(L)$ | 只对候选集评分 |
| 进度势/停滞检测 | $O(1)$ | $O(W)$ | 滑动窗口 |
| 落脚点 afforded 评估 | $O(I_t\cdot K_p)$ | $O(N_{map})$ | 候选采样数可控，~5–20ms |
| 接触隐式步态 MPC | $O(N_g^3)$（放松 QP）/最坏 $O(2^{N_g})$（MIQP） | $O(N_g\cdot n_x)$ | 20–100Hz，热启动+固定接触模式库 |
| 步态模式选择/守卫 | $O(|E_{gait}|)$ | $O(1)$ | 查表+守卫判断 |
| 相位条件底层策略 | $O(1)$ | $O(|\theta|)$ | 500–1000Hz |
| 随时有效监控/e-process | $O(1)$ | $O(1)$ | 每帧更新，无历史回放 |
| 语义/情节记忆检索 | $O(\log|\mathcal M|)$（ANN 索引） | $O(|\mathcal M|)$ | TTL 清理 |
| 全链路 | $O(T_{plan}/f_{task}+T_{mpc}/f_{gait}+T_{ctrl}/f_{ctrl})$ | 同前 | 分层异步，慢回路不阻塞底层 |

### 0.4 正确性论证

**引理 22（契约组合可行性）**：设计划 $\sigma=(o_1,\dots,o_L)$，若每个选项 $o_i$ 在其执行区间 $[t_{i-1},t_i]$ 内满足 $S_{o_i}=1$，相邻选项在切换时刻的边界状态满足契约衔接（包含模式切换守卫 $x\notin\mathcal S_{switch}$ 或相位对齐），且初始状态属于 $\mathcal K_{viable}$，则组合混合轨迹在整个时域上满足稳定性、接触与碰撞约束；特别地，存在安全驻停可达策略在 $T_{stop}$ 内接管。

**证明**：对选项段数归纳。基始段由 $S_{o_1}=1$ 与初始可行性保证。归纳步：段内约束由 $S_{o_i}$ 保证；段间若保持同一模式，则边界连续且下一段契约从当前状态启动；若切换模式，由 $x\in\mathcal S_{switch}(m,m')$ 保证两种模式在重叠域内稳定可行且相位/接触事件对齐，从而新模式的初始条件满足其稳定域与接触约束，且切换不产生额外不稳定冲量。可行性核封闭性保证即使后续失败也可在 $T_{stop}$ 内驻停。∎

**引理 23（随时有效长程监控）**：若 e-process $E_t(\lambda)$ 在每个监控步满足条件期望非增（在无违例/校准正确假设下 $E[E_t\mid E_{t-1}]\le E_{t-1}$），则对任意停时 $\tau$ 有
$$
\Pr[\exists t\ge0:E_t\ge1/\alpha_{seq}]\le\alpha_{seq},
$$
从而对无界任务时域一致控制误报/漏报；在序贯共形版本下，覆盖率对任意 $T$ 均 $\ge1-\alpha_{seq}$，无需按 $H$ 次 union bound 稀释。

**证明**：由 Ville 不等式/可选停时定理直接得 $E_t$ 的极大不等式的上界，该界与任务长度 $H$ 无关；序贯共形由 e-process 构造的置信序列取逆分位数即得时间一致覆盖。∎

**引理 24（进度势与活性/无静默死锁）**：设 $\Phi_{prog}$ 为 proper 势函数（$q\notin F$ 时存在可行动作使其下降，且零集仅在 $F$），停滞检测阈值 $\epsilon_{prog},W$ 在可实现进度步上不会误触发，且每次重规划至多进行 $N_{replan}$ 次或触发求助。则在公平执行与可行性核不变式下，若存在可行计划，系统要么在 $H_{max}$ 内到达 $F$，要么在 $T_{help}$ 内进入 $\mathrm{Help}$ 状态；不存在既未完成任务也不求助的静默死锁。

**证明**：若持续有可行进度，则 proper 势函数在有限窗口内产生 $\Delta_W\Phi_{prog}\ge\epsilon_{prog}$，不会触发停滞；若无法推进，则停滞检测在 $W$ 步内触发重规划，重规划受限于有限候选与 $N_{replan}$；若重规划仍失败或资源/契约不允许，则由恢复自动机进入求助/驻停，故静默死锁被排除。∎

**定理 7（GAIT-LOOP-ROL 长程安全-活性联合界）**：若（i）步态 MPC/策略满足契约与乘积极限约束，（ii）随时有效监控校准有效，（iii）计划共形集覆盖真实可行计划概率 $\ge1-\delta_{plan}$，（iv）步态/地形模型失配概率 $\le\delta_{gait}$，（v）恢复策略在 $\mathcal K_{viable}$ 内且求助触发正确，则
$$
\Pr[\text{unsafe}\lor\text{deadlock}]
\le \underbrace{\varepsilon_{safe}}_{\text{风险预算}}
+\underbrace{\alpha_{seq}}_{\text{长程监控}}
+\underbrace{\delta_{plan}}_{\text{计划覆盖}}
+\underbrace{\delta_{gait}}_{\text{地形/步态模型}}
+\underbrace{\epsilon_{contract}}_{\text{契约执行残差}}
+\underbrace{\epsilon_{rec}}_{\text{恢复/求助失效}} .
$$
其中 unsafe 指碰撞、摔倒或危险指令误执行，deadlock 指长程任务既不完成也不在 $T_{help}$ 内求助。

**证明**：由引理 22 契约组合、引理 23 随时有效监控、引理 24 活性/求助，结合安全壳/安全驻停的硬兜底，任何 unsafe 或 deadlock 事件必须至少击穿上述某一层；对依赖相关误差采用保守共享因子/最坏相关界估计（不使用独立乘积），对所有失效事件取 union bound 即得上界。∎

### 0.5 算法设计细节

**任务-步态契约示例**：

| 选项 | 允许步态 | $v_{max}$ | $m_{min}$ | 资源/时长 | 关键谓词/约束 |
|---|---|---|---|---|---|
| 平地小跑巡航 | trot/walk | 1.0 m/s | 0.04 m | $E\le E_{cruise}$ | 无动态障碍冲突 |
| 楼梯上行 | stairs$^{up}$ | 0.4 m/s | 0.06 m | 逐级能量预算 | 落脚点 $\in\mathcal F_t$、净空 $\ge$ 踏步高 |
| 湿滑地面搬运 | walk（长双支撑） | 0.3 m/s | 0.07 m | 低加速度 | $\underline\mu\ge\mu_{wet}$、载荷稳定 |
| 窄桥/碎石 | walk/crawl | 0.2 m/s | 0.08 m | 高注意力 | 落脚带宽 $\ge w_{min}$、无侧向扰动 |
| 搜索/巡检 | walk 或 stand | 0.6 m/s | 0.05 m | 预留返航电量 | 信息增益、语义图覆盖 |
| 交付后返航 | trot/walk | 1.0 m/s | 0.04 m | $e^{bat}\ge e_{res}$ | 已交付、路径可达 |

**接触感知步态 MPC**：
- 模型：单刚体/质心动力学 $x_{k+1}=f_g(x_k,u_k,c_k)$（位置、速度、姿态、角速度、质心高度/负载），或更高保真度质心-接触模型；接触时序 $c_k$ 为预定义步态模式库 + 可调相位/步长，必要时对小规模 MIQP 做接触补全。
- 约束：摩擦锥 $|f_t|\le\underline\mu f_n$、接触力旋量锥 $\mathcal C_{wrench}(\underline\mu)$、支撑多边形/捕获点稳定裕度 $m_{stab}\ge m_{min}$、摆动腿净空 $z\ge h_{swing}$、落脚点 $p\in\mathcal F_t$、三层碰撞势 $\Phi\le0$。
- 目标：跟踪任务参考（由任务计划/选项给定），控制/能量代价，地形风险 $R_{terrain}$（坡度/粗糙/不确定/动态障碍），稳定裕度软惩罚；对未来风险加权（长程视野）。
- 求解：热启动 QP/MPC；固定步态模式库 + 局部接触调整；若 QP 不可行则触发 $G_{gait}$/recovery，不允许放宽容积。

**步态模式切换安全**：
- 只允许在双支撑/指定相位窗口 $\Theta_{m\to m'}$ 切换，禁止摆动中切换；
- 切换前检查 $x_t\in\mathcal S_{switch}(m,m')$：两种模式在重叠状态均存在可行接触时序与 $m_{stab}\ge m_{sw}$；
- 滞回驻留 $K_{sw}$ 步防抖；切换失败回退当前模式或 recovery；
- 切换过程用短时混合轨迹/柔顺控制过渡，避免关节力矩阶跃。

**随时有效监控与风险预算**：
- 每步监测违例指示 $X_t$（碰撞势越界、稳定裕度违约、契约违约、滑移超阈等）；
- e-process $E_t(\lambda)=\prod_{s\le t}(1+\lambda_s(X_s-p_0))$，用 Ville 不等式控制任意时域误报；突发扰动时自适应 λ；
- 序贯共形用于地形/打滑/进度预测的区间覆盖，保证时间一致；
- 风险预算按「安全关键步 > 任务进度步」分配 $r_t$，剩余预算在重规划时重新分配但不提高总安全预算；累计违约/证据越界即触发恢复。

**进度势、记忆与主动感知**：
- $\Phi_{prog}(q)$ 可定义为自动机到接受集的最短加权距离或学习的期望剩余宏步数；在演示中拟合，在仿真中校验单调/proper；
- 停滞检测使用滑动窗口 $\Delta_W\Phi_{prog}<\epsilon_{prog}$ 且 $q\notin F$，并排除正常等待（如门开、人通过）导致的合法停滞（用等待谓词/超时区分）；
- 情节记忆记录失败选项、原因、位置、时间；语义记忆维护对象位置信念；检索用于重规划与主动视角选择；
- 搜索任务用信息增益/代价比选择下一视角或房间，避免盲目遍历耗尽电量。

**分层训练与域随机化**：
- 高层：MLLM 受限解码 + 计划验证器 + 行为克隆/偏好优化，训练目标含任务成功、$\rho_\varphi$、可行性；
- 中层：option-critic/分层 RL，进度塑形 $\Delta\Phi_{prog}$，契约违反惩罚，终止学习；
- 底层：相位条件残差策略，MPC/演示引导 + RL 微调，课程升级地形/打滑/载荷/热；动作投影到执行器安全壳；
- 对抗课程：随机化地形参数（坡度、摩擦、粗糙度、可变形性）、载荷、传感器噪声、动态障碍；对 $\mathcal D_{demo}$ 做行为克隆锚定防遗忘。

**统一降级格与恢复**：
- 优先级 $G_{gait}\succ G_{ASR}\succ G_{SLAM}\succ G_{task}\succ G_4\succ G_2\succ\mathrm{Normal}$；
- 多触发取动作集交集；$G_{gait}$ 强制安全驻停/保守爬行并禁止新落脚点；$G_{task}$ 暂停任务进度、触发重规划/求助；
- 恢复需连续 $K_{good}$ 帧满足契约、稳定裕度、监控证据与资源条件；恢复失败升级求助/驻停。

### 0.6 联合损失

$$
\begin{aligned}
\mathcal L_{GAIT\text{-}LOOP} = &\ \mathcal L_{prev}
+\lambda_{task}\mathcal L_{task}
+\lambda_{opt}\mathcal L_{option}
+\lambda_{gait}\mathcal L_{gait}\\
&+\lambda_{mon}\mathcal L_{monitor}
+\lambda_{contract}\mathcal L_{contract}
+\lambda_{bc}\mathcal L_{BC\_demo}.
\end{aligned}
$$
- $\mathcal L_{prev}=\mathcal L_{QUASAR\text{-}ROL}+\mathcal L_{SLAM\text{-}ROBUST}+\mathcal L_{SPEECH\text{-}SHIELD\text{-}v2}$（保留所有既有安全损失与对抗课程损失）；
- $\mathcal L_{task}=-\mathbb E[\log p_\theta(\sigma^*\mid\varphi,\mathcal M^{sem})]+\lambda_{\varphi}\max(0,-\rho_\varphi(\sigma^*))+\lambda_{dfa}\mathcal L_{DFA\text{-}consistency}$：任务规划负对数似然 + 时序鲁棒度约束 + 受约束解码一致性；
- $\mathcal L_{option}=\mathcal L_{option\text{-}critic}+\lambda_{prog}\mathbb E[-\Delta\Phi_{prog}]+\lambda_{term}\mathcal L_{termination}+\lambda_{contract}\mathbb E[\rho_{C_o}(t)]$；
- $\mathcal L_{gait}=\mathcal L_{RL\text{-}gait}+\lambda_{mpc}\mathcal L_{imitate\text{-}MPC}+\lambda_{stab}\mathbb E[\max(0,m_{min}-m_{stab})]+\lambda_{slip}\mathcal L_{slip}+\lambda_{energy}\mathbb E[E]$（含对抗地形/打滑课程）；
- $\mathcal L_{monitor}=\mathcal L_{calibration\text{-}seq}+\lambda_{fail}\mathrm{BCE}(\text{failure cause})+\lambda_{budget}\max(0,\sum_t r_t-\varepsilon_{safe})$；
- $\mathcal L_{contract}=\mathbb E[\max(0,\rho_{C_o}(t)-\eta)^2]+\lambda_{switch}\mathbf 1[\text{illegal switch}]$；
- $\mathcal L_{BC\_demo}=\mathbb E_{(x,\sigma^*)\sim\mathcal D_{demo}}[\ell(\pi_\theta(x),\sigma^*)]+\lambda_{KL}D_{KL}(\pi_\theta(\cdot|x)\|\pi_{\theta_0}(\cdot|x))$；
- 训练课程：时域长度 $L$、地形难度、干扰/打滑强度按阶段上升；对抗 min-max 项可写为 $\lambda_{adv}\mathbb E_{\xi\sim\Xi}\max_{\|\delta\|\le\rho}\mathcal L_{task/gait}(x+\delta;\xi)$。

### 0.7 系统架构

```
┌──────────────────────────────────────────────────────────────────────────┐
│ 长程任务 φ (scTLTL) ─→ [任务自动机 A_φ] ─→ 时序监控 MTL / ρ_φ / 进度势  │
│                              │                                           │
│                              ↓ (慢回路 1–5Hz)                             │
│                    [双速率 MLLM 任务规划器 π_task]                        │
│                      │ 受约束解码 + 契约验证 + C^plan                    │
│                      ↓                                                   │
│               [选项图 G_task + 契约 C_o] ──→ [情节/语义记忆 M_epi/M_sem]  │
│                      │                                      ↑            │
│                      ↓ (中回路 20–100Hz)                     │            │
│   [地形/语义图 M_sem] ─→ [落脚点 afforded F_t + 共形摩擦下界]             │
│                      │                                           │        │
│                      ↓                                           │        │
│              [步态模式图 G_gait + 切换守卫 S_switch]              │        │
│                      │                                           │        │
│                      ↓                                           │        │
│         [接触隐式步态 MPC: 接触时序/落脚点/g_t/质心]              │        │
│                      │ 不可行 → Γ_long → recover_gait/replan     │        │
│                      ↓                                           │        │
│        [相位条件残差策略 π_gait] ─→ [执行器安全壳] ─→ 执行器       │        │
│                      │                    ↑                      │        │
│                      ↓                    │                      │        │
│    [SLAM-ROBUST 三层碰撞势/动态障碍] ──→ [安全投影]               │        │
│                                                                  │        │
│ 监控总线 (≥1kHz):                                                │        │
│  e-process E_t / 序贯共形 / 风险预算 / 停滞检测 / 契约残差        │        │
│       │                                                          │        │
│       ↓ 统一降级格 G_gait ≻ G_ASR ≻ G_SLAM ≻ G_task ≻ G4 ≻ G2   │        │
│  [恢复自动机 A_rec: replan / recover_gait / help / return]       │        │
│       │                                                          │        │
│       ↓                                                          │        │
│  [审计日志 + 记忆更新 + 共形重校准/漂移检测] ←───────────────────┘        │
└──────────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def gait_loop_rol_offline_training(prev_models, mission_specs, terrain_data,
                                   demos, calib_sets, robot_model,
                                   planner_backbone, vision_encoder,
                                   L_max=12, epochs=100):
    slmodel = prev_models  # QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-v2

    # 1. 任务编译：scTLTL -> DFA，谓词对齐语义图
    automata = {m: compile_scTLTL_to_dfa(m.formula) for m in mission_specs}
    predicates = align_predicates_to_semantic_graph(mission_specs, vision_encoder)

    # 2. 选项图与契约
    options = extract_options(demos, terrain_data, robot_model)
    for o in options:
        o.contract = calibrate_gait_contract(o, demos, robot_model)
    gait_graph = build_gait_mode_graph(robot_model, terrain_data)
    switch_regions = compute_safe_switch_regions(gait_graph)

    # 3. 地形/落脚点/打滑模型 + 共形校准
    affordance = train_foothold_affordance(terrain_data, vision_encoder)
    slip_model, friction_model = train_terrain_estimators(terrain_data)
    conformal_bounds = conformal_calibrate(slip_model, friction_model, calib_sets['terrain'])
    drift_detector = train_residual_change_point_detector(terrain_data)

    # 4. 步态 MPC 参数 + 底层相位策略
    mpc = build_contact_implicit_mpc(robot_model, affordance, conformal_bounds)
    gait_policy = init_phase_policy_from_mpc_and_demos(mpc, demos)
    for stage in curriculum_stages(L_max, terrain_data):
        for batch in stage:
            # 地形随机化 + 对抗打滑/载荷/热扰动
            terrain = sample_terrain(batch, stage.difficulty)
            slip_adv = adversarial_slip(gait_policy, terrain, eps=stage.slip_ratio)
            loss_gait = rl_gait_loss(gait_policy, terrain, slip_adv) \
                        + imit_mpc_loss(gait_policy, mpc, terrain) \
                        + stability_penalty(gait_policy, robot_model) \
                        + slip_loss(gait_policy, slip_model, terrain) \
                        + energy_penalty(gait_policy, robot_model)
            update(gait_policy, loss_gait)
    safety_shell = build_actuator_safety_shell(robot_model, gait_policy)
    viable_proxy = compute_viable_kernel_proxy(robot_model, gait_graph)
    safe_stop_policy = train_safe_stop_policy(robot_model, viable_proxy)

    # 5. 进度势与失败分类器
    progress = fit_progress_potential(demos, automata, terrain_data)
    failure_clf = train_failure_cause_classifier(demos, terrain_data)
    stagnation_thresholds = calibrate_stagnation(progress, calib_sets['mission'])

    # 6. 随时有效监控校准
    eproc_params = calibrate_e_process(calib_sets['monitor'])
    alpha_seq = conformal_sequential_level(calib_sets['monitor'])
    risk_budget = allocate_risk_budget(eproc_params, alpha_seq, calib_sets['monitor'])

    # 7. 任务规划器 + 计划共形集
    task_planner = finetune_task_planner(planner_backbone, demos, automata)
    feasibility_head = train_feasibility_predictor(demos, terrain_data)
    q_plan = calibrate_plan_conformal(task_planner, feasibility_head, calib_sets['plan'])

    # 8. 联合微调（课程时域 + 保留旧安全损失）
    for epoch in range(epochs):
        for batch in joint_curriculum(L_max):
            loss = slmodel.loss(batch) \
                   + lam_task * task_loss(task_planner, batch, automata) \
                   + lam_opt * option_critic_loss(options, progress, batch) \
                   + lam_gait * gait_loss(gait_policy, mpc, batch) \
                   + lam_mon * monitor_loss(progress, failure_clf, eproc_params, batch) \
                   + lam_contract * contract_loss(options, batch) \
                   + lam_bc * bc_demo_loss(task_planner, demos, theta_anchor)
            loss.backward(); opt.step()

    return dict(task_planner=task_planner, option_graph=options,
                gait_policy=gait_policy, mpc=mpc, affordance=affordance,
                progress=progress, failure_clf=failure_clf,
                monitor=(eproc_params, alpha_seq, risk_budget, stagnation_thresholds),
                contracts=[o.contract for o in options], q_plan=q_plan,
                gait_graph=gait_graph, switch_regions=switch_regions,
                safety_shell=safety_shell, viable_kernel=viable_proxy,
                safe_stop=safe_stop_policy, drift_detector=drift_detector)
```

### 0.9 在线执行伪代码

```python
def gait_loop_rol_online_step(obs, pc, state, mission, prev_plan, prev_cmd):
    # ---------- 慢回路：语义/任务监控与规划（1–5Hz） ----------
    state.M_sem = update_semantic_map(obs, state.M_sem)
    state.terrain = update_terrain_map(pc, state.terrain)
    state.epi_memory = update_episodic_memory(state.epi_memory, obs, state)

    q_t = state.dfa.step(evaluate_predicates(state.M_sem, state.terrain))
    robust = tl_robustness(mission.phi, state.trace)
    progress = state.progress(q_t)
    state.progress_window.append(progress)
    progress_delta = window_delta(state.progress_window, W=state.W)
    stagnated = (q_t not in state.dfa.F) and (progress_delta < state.eps_prog)

    if q_t in state.dfa.F:
        return mission_complete(state)

    replan_needed = (prev_plan is None) or stagnated or state.replan_requested
    if replan_needed and state.planner_deadline_ok():
        candidates = constrained_decode(state.task_planner, mission.phi, q_t,
                                        state.M_sem, state.dfa, B=state.B)
        valid = [s for s in candidates if verify_contracts_and_dfa(s, state)]
        C_plan = conformal_plan_set(valid, state.feasibility_head,
                                    state.q_plan, state.delta_plan)
        if len(C_plan) == 0:
            state.request_recovery('replan_failed')
        else:
            prev_plan = select_plan_by_rollout(C_plan, state.progress,
                                               state.resource_est)
            state.option = prev_plan[0]
    else:
        state.option = next_option_if_terminated(prev_plan, state)

    # ---------- 中回路：步态模式与 MPC（20–100Hz） ----------
    footholds = sample_footholds(state.terrain, affordance=state.affordance)
    F_t = {p for p in footholds if A_footh(p) >= state.tau_footh(p)}
    state.q_gait, conformal_intervals = gait_quality(state, F_t, state.slip_model,
                                                     state.friction_model)

    mode = select_gait_mode(state.gait_graph, state.option, F_t,
                            state.q_gait, state.contracts, state.gates)
    if mode != state.mode:
        if in_switch_region(state.x, state.mode, mode, state.switch_regions) \
           and phase_in_window(state.phase, state.mode, mode, state.gait_graph):
            state.mode = mode
            state.switch_hysteresis = state.K_sw
        else:
            mode = state.mode  # 延迟切换，保持当前安全模式

    mpc_sol = solve_contact_implicit_mpc(state.x, F_t, state.mode,
                                         state.option, state.q_gait,
                                         state.collision_potentials)
    if mpc_sol is None or not mpc_sol.feasible:
        state.request_recovery('gait_infeasible')
        return execute_safe_stance(state)

    contract_res = contract_residual(state.option.contract, state.q_gait,
                                     state.x, state.resource)
    if contract_res > 0:
        state.request_recovery('contract_violation')

    # ---------- 快回路：相位条件策略与安全壳（500–1000Hz） ----------
    z = encode_task_condition(state.option, state.M_sem, state.q_gait)
    action = state.gait_policy(state.x, state.phase, mpc_sol.gait_params, z)
    action = state.safety_shell.project(action, state.x, state.phase,
                                        state.collision_potentials,
                                        state.dynamic_obstacles)
    state.x_next = step_robot(action, state.x)
    state.phase = advance_phase(state.phase, mpc_sol.gait_params)

    # ---------- 监控与仲裁（≥1kHz） ----------
    X_t = violation_indicator(state, contract_res, mpc_sol)
    state.eprocess.update(X_t)
    seq_coverage_ok = state.seq_conformal.update(state.terrain, state.q_gait)
    state.risk_budget.consume(state.r_t)
    delta_phi = progress_delta
    Gamma_long = {
        'tl_violation': robust < 0,
        'stagnation': stagnated,
        'gait_infeasible': mpc_sol is None or not mpc_sol.feasible,
        'low_resource': state.resource.below_reserve(),
        'asr': state.gate_asr,
        'slam': state.gate_slam,
        'risk_budget': state.eprocess.value >= 1.0 / state.alpha_seq,
    }
    if any(Gamma_long.values()):
        recovery = state.recovery_automaton.select(Gamma_long, state.failure_clf,
                                                   state.epi_memory)
        return handle_recovery(recovery, state, prev_plan, prev_cmd)

    state.log.append(record_step(q_t, state.mode, prev_plan, mpc_sol,
                                 state.q_gait, Gamma_long))
    state.q_t = merge_quality(state.q_t, state.q_cmd, state.q_gait)
    return execute_action(action, state)
```

### 0.10 实验设计

**长程任务基准**：

| 任务 | 说明 | 长程结构 | 关键挑战 |
|---|---|---|---|
| L1 多房间巡检并返回 | 依次检查 3–5 个房间目标点并回到起点 | 多子目标 + 归位 | 进度/记忆/路径重规划 |
| L2 跨楼层搬运/交付 | 携带物品经楼梯/电梯送达并返回 | 长时域 + 载荷 | 步态契约、上下楼切换、能量 |
| L3 搜索目标并报告 | 在未知/杂乱环境中找指定物体/人，确认后返回 | 搜索 + 语义落地 | 主动感知/信息增益/开放词表 |
| L4 复杂地形保持稳定 | 斜坡/碎石/湿滑/窄桥/动态行人 | 连续步态适应 | 接触安全、打滑、模式切换 |
| L5 长时巡逻与中断重规划 | 执行中收到新语音指令/路径被堵/低电量 | 长时间在线重规划 | 指令认证、长程监控、活性 |

**地形与步态模式矩阵**：

| 工况 | 地形/扰动 | 主要步态 | 注入方式 |
|---|---|---|---|
| Flat | 平地 | walk/trot | — |
| Slope | 5°–20° 坡 | walk/stairs | 高程随机化 |
| Stairs | 踏步 15–25cm | stairs$^{up/down}$ | 楼梯资产/实测 |
| Uneven | 碎石/不平 | walk/recovery | 高度噪声+障碍 |
| Deformable | 沙/草/软地 | walk | 接触模型参数随机 |
| Slippery | 湿滑低摩擦 | walk（长双支撑） | $\mu$ 降低 + 打滑扰动 |
| Payload | 载荷变化 | 保守步态 | 质量/惯量变化 |
| Adversarial | 打滑/地形扰动 | 任意 | 最坏扰动/域漂移 |

**对比变体（新增 5 组）**：

| 变体 | 时序任务 | 选项契约 | 步态规划 | 随时监控/恢复 | 预期 |
|---|---|---|---|---|---|
| B0 | 否 | 否 | 固定速度跟踪 | 否 | 现有 QUASAR-ROL+SLAM-ROBUST+SPEECH-SHIELD 基线 |
| B1 | 是 | 否 | 固定速度跟踪 | 否 | 长程任务结构提升，但物理不可行/步态失稳 |
| B2 | 否 | 部分 | 接触 MPC | 否 | 步态更稳但任务进度/死锁无解 |
| B3 | 是 | 是 | 接触 MPC | 否 | 契约减少失配，但无长程监控/恢复 |
| B4 | 是 | 是 | 接触 MPC | 是 | 接近完整，但无记忆/主动感知 |
| B5 (GAIT-LOOP-ROL) | 全 | 全 | 全 | 全 + 记忆/资源 | 综合最优：成功率、安全、恢复、能耗折中最佳 |

同时与外部基线比较：标准分层 RL 速度跟踪 + VLA 端到端、LTL-MDP/TAMP 规划 + 固定步态。

**评估指标**：
1. 任务成功率与 scTLTL 满足率（按 $L$、地形、载荷分层）；
2. 时序鲁棒度 $\rho_\varphi$、进度势曲线与停滞率；
3. 安全：每 100m 倒地率、碰撞率、危险指令误执行率、$G_{gait}/G_{task}$ 触发率与安全驻停成功率；
4. 步态：稳定裕度分布、打滑事件率、模式切换成功率/切换延迟、落脚点失败率、能耗/米、关节热/负载峰值；
5. 长程监控：误报率、漏报率、随时有效覆盖率、重规划次数/成功率、求助率、静默死锁率、恢复时间；
6. 资源：完成时间、剩余电量、热余量、任务时延分布、截止期违约率；
7. 消融：移除契约/随时监控/记忆/主动感知/对抗课程各自的贡献；
8. 真机迁移与鲁棒性：不同地面/载荷/动态人/语音中断。

**实验协议**：
- 仿真：Isaac Lab / Isaac Gym 物理接触与地形随机化，pyroomacoustics 同步语音干扰；长程任务每 episode 5–20 个子目标；
- 真机：Spot / Unitree（四足）+ 机载麦克风/相机；办公/楼梯/室外混合地面；
- 统计：10 随机种子 × 50 episodes，95% CI，Wilcoxon 检验；报告成功率/安全/时间/能耗 vs 时域长度 $L$ 的 scaling 曲线；
- 对抗/漂移测试：摩擦/地形参数分布外、动态障碍注入、语音指令中途切换、低电量/热约束；
- 跨任务组合泛化：未见子目标组合与未见房间布局。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 契约过严/死锁 | 步态契约与安全阈值过紧，导致可行任务被拒绝或长期停滞 | 用校准集分层标定契约；区分「安全关键」与「普通」选项；提供分级保守/恢复爬行；监控停滞自动重规划 | 极端非结构环境下仍可能过度保守、求助率偏高 |
| 步态 MPC 机载实时性 | MIQP/接触隐式优化在最坏情况下超时，导致用过期步态 | 固定模式库+QP 热启动+固定时域；边缘案例降级到安全驻停；计算 watchdog+最后有效轨迹 | 高速动态/复杂地形下可能出现保守减速 |
| 进度势设计不当 | 学到的 $\Phi_{prog}$ 非 proper，产生虚假停滞或漏检真停滞 | 形式化自动机距离作先验、演示/仿真校验、滑动窗口+等待谓词区分合法等待 | 未知任务类型可能误判停滞 |
| 随时校准非平稳/相关 | 地形/摩擦漂移与时间相关使校准置信序列失效或过保守 | 变点检测触发重校准；保守共享因子界；漂移期收紧阈值/缩短重规划 | 强对抗/持续漂移下安全预算仍可能被击穿 |
| 地形与摩擦 sim-to-real | 可变形地面/真实摩擦/接触刚度与仿真差异大，落脚点估计偏乐观 | 共形下界只用于规划；域随机化+在线系统辨识；真实地形数据校准 | 未建模地面材质仍有滑倒/陷落风险 |
| 模式切换失稳 | 单支撑/摆动中切换或重叠域不足导致切换瞬间失稳 | 强制双支撑/相位窗口切换、$S_{switch}$ 检查、滞回与柔顺过渡、禁止摆动切换 | 接近稳定边界的突发扰动仍可能触发 recover |
| 任务规划幻觉/组合泛化 | MLLM 长程计划看似合理但逻辑不可满足或遗漏资源约束 | 受 DFA 约束解码+验证器+共形计划集+rollout 可行性检查 | 开放词表/新任务组合仍需人工兜底 |
| 安全-效率权衡 | 安全壳/驻停/慢速步态拉长时间、降低任务完成率与效率 | 分层/按需降级；只在风险证据超阈时收紧；任务层重新分配预算而非全局卡死 | 真实部署中安全裕度与效率难以两全 |

**当前方案最大风险**：长程任务的成败取决于「任务自动机与契约的松紧 + 步态 MPC/切换守卫的保守程度 + 随时有效监控的校准」三者的联合平衡——契约或步态约束过严会在非结构地形中造成频繁停滞/重规划/求助，使任务完成率与效率不可用；而为了流畅放松接触/切换约束或监控阈值，又会在长程相关误差与分布漂移累积下导致摔倒、静默死锁或安全预算失效。因此必须始终以**可行性核内安全驻停可达性 + 步态切换守卫 + 随时有效风险预算**作为不可协商的硬约束，并让任务级重规划/求助成为可预期的正常降级路径而非失败。
<!-- ARTIFACT:END -->
