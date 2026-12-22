# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：群体智能 / 同步定位与建图）

> 检索日期：2026-12-22。本轮承接 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图）、SLAM-ROBUST（实例分割、同步 SLAM、三层碰撞势）与 SPEECH-SHIELD-ROL（抗干扰语音识别、多假设共形、随机平滑认证、跨模态认证）的全部积累，提出 **SWARM-ROL**：Stigmergic, Byzantine-Resilient, Communication-Aware Multi-Robot Semantic SLAM for Robust Locomotion。核心主张：此前所有轮次默认「单机器人独立建图与决策」，但真实部署是 $N$ 台机器人组成的群体——单机 SLAM-ROBUST 的地图、动态障碍图与三层碰撞势无法共享，SPEECH-SHIELD 的语音指令也缺少群体授权与信任；一旦个别机器人被俘获、故障或通信中断，错误地图、伪回环或错误指令会经共享通道传播并污染整个群体。本轮把**群体智能**的自组织机制（信息素沉积-挥发、局部邻域协同、分布式共识、分工与法定人数）与**同步定位与建图**的协同后端（多机器人位姿图、机器人间回环、语义地图融合）结合，形成「信息素可共享 → 回环可验证 → 共识可容错 → 降级可自治」的群体安全 SLAM 与运动闭环。

## 直觉解释（先给画面，再给定义）

- **群体智能**：像蚁群与鸟群，没有中央服务器。蚂蚁沿路留下会挥发的信息素，好路径越用越浓，错误信息随时间淡去；鸟群每只鸟只看附近几只邻居，却能保持队形、互不碰撞并整体转向。
- **同步定位与建图（多机器人版）**：每台机器人像在黑暗中摸着一块拼图，必须靠「相对位姿/回环」把各自的碎片拼成一张大地图。协同 SLAM 的命门是三条：拼图能不能对齐、错误拼图能不能被识破、通信时断时续时能不能各自为战并在重连后无缝合图。
- **合起来（SWARM-ROL 的画面）**：机器人群体共同维护一张「会蒸发、可投票、可验证」的语义地图——每台机器人把看到的路面/障碍/危险写成带时效的信息素，别人的信息只有经过几何与语义核验、并且在多方交叉验证与信誉加权后才被吸收；飞行/行走时靠局部邻域的三层碰撞势与安全屏障保持无碰撞队形；少数机器人被劫持时，鲁棒聚合与质询机制把它的错误主张压下去；断网时切入 $G_{COMM}$ 各自退回 SLAM-ROBUST，重连后只合并经过验证的增量。

## 本轮动机

1. **单机假设的系统性缺口**：QUASAR-ROL 与 SLAM-ROBUST 的质量向量 $q_t$、三层碰撞势 $\Phi_{pixel}/\Phi_{geom}/\Phi_{global}$ 与降级 $G_{SLAM}$ 都是单机量；多机部署时若简单平均地图，会把某一台机器人的错误占据/语义标签直接摊薄成全局共识，且无法利用「别的机器人已经看过这里」来降低不确定性与探索代价。
2. **分布式系统的脆弱性**：机器人间回环依赖开放词表语义地点识别，在长走廊、仓库货架等感知混淆（perceptual aliasing）场景容易产生高置信错误回环；更严重的是被俘获节点可主动伪造观测、伪回环与分裂视图（equivocation），而一个错误互回环会把整个群体的位姿图拉偏，形成「一致但整体错误」的共模失效。
3. **群体智能提供的是可计算的机制**：信息素的沉积-挥发对应「地图证据的新鲜度与遗忘」；鸟群局部邻域对应「无需全局坐标的分布式队形与避碰」；蚁群/鸟群的群体决策对应「法定人数、分布式拍卖、鲁棒共识」——它们不是隐喻，而是可写成更新方程、收敛条件与失效边界的算法组件。
4. **与前期安全链的闭环**：SLAM-ROBUST 需要群共享地图提供更早的碰撞势与动态障碍预测；SPEECH-SHIELD 的校级安全需要「谁有权向群体下令」——语音意图在群体内传播时应附带来源认证与跨机器人场景一致性校验，危险群体动作需可信节点法定人数确认；而群体占据/危险信息素反过来为 $\gamma_{auth}$ 提供跨机器人证据。
5. **评测与部署现实**：多机系统必须给出通信字节数、断连恢复时间、Byzantine 比例容忍度与 $N$ 的可扩展性；否则「群体协同」只是收益无法验证、风险无法定界的口号。

## 本轮核心判断

1. **信息素化共享语义地图**：每台机器人对每个体素/栅格沉积带可信度的占据与语义信息素，信息素按速率 $\lambda_f,\lambda_l,\lambda_d$ 挥发，动态障碍以危险信息素 $d_t(c)$ 短时效沉积；旧证据自然衰减，避免一次性错误永久污染地图。
2. **回环不是「匹配上就信」**：机器人间回环必须同时通过开放词表语义签名相似度、几何内点率/ICP 残差与鲁棒核检验，参数参数化为可切换约束权重 $s_{ij,e}$；接受前由 $k$ 个互异邻居做交叉验证，未过门槛一律降级为候选。
3. **拜占庭鲁棒聚合替代简单平均**：对邻居的占据/语义对数几率与对齐量做坐标级中位数/截尾均值聚合，要求邻域规模 $n_i\ge 2f+1$；结合 Bethe/Beta 信誉（带遗忘与上限）、随机质询-重算与 Sybil 身份证书，限制单节点刷屏与「先养信誉后作恶」。
4. **队形安全用势能 + CBF 双保险**：把三层碰撞势扩展到机器人间项 $\Phi^{robot}_{ij}$，并在名义群体控制上求解 CBF-QP 安全滤波；通信延迟时用可达速度膨胀安全距离 $d_{min}^{eff}=d_{min}+2v_{max}\tau_{delay}$，保证有界延迟下的不碰撞。
5. **事件触发通信与通信感知降级**：只在地图不确定度增量、位姿图增量或链路质量变化超阈时发送压缩增量（top-$K$ 最不确定栅格 + 位姿图边增量）；链路中断时不确定性膨胀，触发 $G_{COMM}$ 本地自治，恢复后按验证协议合并增量。
6. **群体任务分配用信息素 + 信息增益 + 危险场**：前沿/目标评分综合探索信息素、信息增益、危险信息素排斥、路程代价与邻机重复惩罚；用分布式拍卖/次模贪心选目标，硬禁止高危险区。
7. **统一降级格与跨轮接口**：新增 $G_{SWARM}$（拜占庭/一致性破坏：收缩队形、提高安全距离、仅用多方验证信息、必要时返航或停止）与 $G_{COMM}$（断连自治）；与 $G_{ASR},G_{SLAM},G_4,G_2$ 构成优先级格；群体质量向量 $q^{swarm}_t$ 注入 QUASAR-ROL 的 $q_t$，语音群体命令接入 SPEECH-SHIELD 的来源认证 + 跨机器人场景一致性 + 法定人数。

## 形式化框架（全新编号 156–180）

156. **群体与通信图**：$\mathcal V=\{1,\dots,N\}$ 为机器人集合；$G_t=(\mathcal V,E_t,A_t)$ 为通信图，$A_t$ 对称非负权重，$L_t=D_t-A_t$ 为拉普拉斯，代数连通度 $\lambda_2(L_t)$；$\mathcal N_i(t)=\{j:(i,j)\in E_t\}$，$n_i=|\mathcal N_i(t)|$。
157. **机器人局部状态与观测**：机器人 $i$ 在 $t$ 的位姿 $x_{i,t}\in SE(3)$（或 $SE(2)$），观测 $z_{i,t}=(o_{i,t},PC_{i,t},a_{i,t})$，局部语义子图 $\mathcal M^{sem}_{i,t}$ 与局部鲁棒位姿图 $\mathcal G^{pose}_{i,t}=(\mathcal V_i,\mathcal E_i)$。
158. **共享语义信息素场**：对每个单元 $c\in\mathcal C$ 维护占据对数几率 $l_t(c)$、语义后验 $P_t(y\mid c)$ 与探索信息素 $f_t(c)$。更新为
    $$f_{t+1}(c)=\lambda_f f_t(c)+\sum_{i=1}^N \beta_{i,t}\,\mathbf 1[c\in\mathcal O_{i,t}],\qquad l_{t+1}(c)=\lambda_l l_t(c)+\sum_{i=1}^N \beta_{i,t}\,\log\frac{P(z_{i,t}\mid c)}{P(\neg z_{i,t}\mid c)},$$
    其中 $\lambda_f,\lambda_l\in(0,1)$ 为挥发率，$\mathcal O_{i,t}$ 为机器人 $i$ 本步覆盖的传感器单元，$\beta_{i,t}=\beta_0\tau_{i,t}$ 为信誉加权沉积幅度。
159. **危险信息素场**：$\displaystyle d_{t+1}(c)=\lambda_d d_t(c)+\sum_{i=1}^N \gamma_{i,t}\,\mathbf 1[c\in\mathcal B^{dyn}_{i,t}\cup\mathcal O^{hit}_{i,t}]$，$\lambda_d\in(0,1)$；$d_t(c)$ 既作为规划软排斥（权重 $w_d$），超过 $d_{max}$ 时作为硬禁止，直接并入 SLAM-ROBUST 的动态障碍图 $\mathcal B^{dyn}_t$ 与全局碰撞势。
160. **机器人间相对位姿与互回环**：$z^{rel}_{ij,t}=(\hat T_{ij,t},\Sigma^{rel}_{ij,t},s^{sem}_{ij,t})$ 由开放词表语义地点识别、几何验证（RANSAC/PnP/ICP 内点率 $\rho^{in}_{ij,t}$）与描述子匹配给出；仅在 $s^{sem}_{ij,t}\ge\tau_{sem}^{loop}$ 且 $\rho^{in}_{ij,t}\ge\tau_{in}$ 时进入候选池。
161. **分布式鲁棒位姿图目标**：
    $$\min_{\{X_i\}}\ \sum_i\sum_{e\in\mathcal E_i}\rho_\kappa\!\left(\|r_e(X_i)\|^2_{\Sigma_e}\right)+\sum_{(i,j)\in E_t}\sum_{e\in\mathcal E_{ij}}s_{ij,e}\,\rho_\kappa\!\left(\|r_e(X_i,X_j)\|^2_{\Sigma_e}\right),$$
    其中 $X_i$ 为机器人 $i$ 的轨迹位姿块集合，$\rho_\kappa$ 为 Huber/Cauchy/Geman-McClure 鲁棒核，$s_{ij,e}\in[0,1]$ 为可切换约束（switchable constraint）权重。
162. **拜占庭威胁模型**：存在被俘获或故障节点集合 $\mathcal B_t\subset\mathcal V$，$|\mathcal B_t|\le f$；拜占庭节点可任意发送伪造观测、伪回环与不一致消息（含 equivocation，对不同邻居声称不同地图/位姿）；诚实节点遵守协议。安全保证假设通信图在每个诚实节点邻域有足够冗余（如 $n_i\ge 2f+1$ 且至少 $2f+1$ 条互异身份通道）。
163. **鲁棒聚合算子**：对邻居对某标量/向量量的估计 $\{v_{j,t}\}_{j\in\mathcal N_i}$，逐坐标取
    $$\mathrm{Agg}_{rob}(\{v_j\})_d=\operatorname{median}_{j\in\mathcal N_i}(v_{j,t})_d,$$
    或删除每端 $f$ 个极值后的截尾均值；要求 $n_i\ge 2f+1$ 使诚实邻居数严格过半，保证聚合结果落在诚实估计的凸包内。
164. **机器人信誉与遗忘**：$\tau_{i,t}=\frac{\alpha_{i,t}}{\alpha_{i,t}+\beta^{\tau}_{i,t}}\in(0,1)$；每次被验证一致则 $\alpha_{i,t+1}=\gamma_\tau\alpha_{i,t}+1$，不一致则 $\beta^\tau_{i,t+1}=\gamma_\tau\beta^\tau_{i,t}+1$（$\gamma_\tau\in(0,1)$ 为遗忘因子），并对 $\tau$ 设上下限与单节点沉积权重上限 $\beta_i\le\beta_{max}$ 防刷屏。
165. **一致性残差与质询-验证**：一致性残差 $\varepsilon_{i,t}=\langle|v_{i,t}-\mathrm{Agg}_{rob}(\{v_{j,t}\}_{j\in\mathcal N_i\setminus\{i\}})|\rangle$；以概率 $p_{ch}$ 对随机邻居发起质询，要求其提交原始观测摘要或几何内点支持，由 $k_{ver}\ge 2f+1$ 个互异节点交叉重算；未通过者降信誉并丢弃其主张。
166. **多方交叉验证的互回环接受规则**：候选回环 $e=(i,j)$ 需被至少 $k_{loop}$ 个互异见证节点独立验证通过（几何一致性 + 语义签名），且提供者与见证者信誉均过阈；否则只作为不确定候选暂存，不进入位姿图优化。
167. **通信感知的不确定性传播与事件触发**：链路质量 $\ell_{ij,t}\in[0,1]$（丢包、延迟 $\Delta t_{ij}$、带宽综合），未收到邻居更新时按过程噪声膨胀其协方差 $\Sigma\leftarrow\Sigma+Q(\Delta t_{ij})$；事件触发条件
    $$\Gamma^{comm}_{i\to j}=\mathbf 1[\operatorname{tr}(\Sigma_{i,t}-\Sigma^{last}_{i,t})>\tau_\Sigma]+\mathbf 1[\|\Delta\mathcal M_{i,t}\|>\tau_M]+\mathbf 1[\ell_{ij,t}<\tau_\ell],$$
    仅发送语义地图增量、top-$K$ 不确定栅格与位姿图边增量。
168. **群体质量向量**：$q^{swarm}_t=\big(\lambda_2(L_t),\ \bar\ell_t,\ \bar\tau_t,\ 1-\bar\varepsilon_t,\ \mathrm{cov}^{map}_t\big)$，其中 $\bar\ell_t$ 为平均链路质量，$\bar\tau_t$ 为可信节点权重占比，$\bar\varepsilon_t$ 为归一化一致性残差，$\mathrm{cov}^{map}_t$ 为语义地图共形覆盖率（定义 173）。
169. **群体扩展三层碰撞势**：
    $$\Phi^{swarm}_{i,t}=\Phi_{pixel}+\Phi_{geom}+\Phi_{global}\big|_{\mathcal M_t^{sem},d_t}+\sum_{j\neq i}\Phi^{robot}_{ij}(x_i,x_j),$$
    其中 $\Phi^{robot}_{ij}=\phi_{rep}(\|x_i-x_j\|-\bar d_{ij})+\phi_{form}(\|x_i-x_j\|-d^{des}_{ij})$，$\bar d_{ij}$ 为安全间距，$d^{des}_{ij}$ 为期望队形间距；共享危险场以 $w_d d_t(c)$ 并入 $\Phi_{global}$。
170. **队形安全屏障（CBF-QP）**：对每对 $(i,j)$ 定义安全集 $\mathcal S_{ij}=\{x:\|x_i-x_j\|^2-d_{min}^2\ge0\}$、屏障函数 $h_{ij}(x)=\|x_i-x_j\|^2-d_{min}^2$；名义控制 $u^{nom}_i$ 经 QP 安全滤波：
    $$\min_{u_i}\|u_i-u^{nom}_i\|^2\quad\text{s.t.}\quad \dot h_{ij}+\alpha(h_{ij})\ge0,\ \forall j\in\mathcal N_i,$$
    通信延迟上界 $\tau_{delay}$ 时以 $d_{min}^{eff}=d_{min}+2v_{max}\tau_{delay}$ 替代 $d_{min}$。
171. **群体任务/前沿分配**：候选目标 $g\in\mathcal F_t$ 对机器人 $i$ 的效用
    $$U_i(g)=w_f f_t(g)+w_{ig}\mathrm{IG}(g\mid\mathcal M_t)-w_d d_t(g)-w_c\,\mathrm{cost}(i,g)-w_{ov}\!\!\sum_{j\neq i}\frac{\mathbf 1[j\text{ 已选}]}{\|x_j-g\|^2+\epsilon},$$
    通过分布式拍卖或次模覆盖贪心选目标（次模情形有 $(1-1/e)$ 近似）；$d_t(g)>d_{max}$ 或使 $\Phi^{swarm}_{i,t}$ 超阈的目标硬禁止。
172. **群体降级模式与优先级格**：$G_{SWARM}$：检测到拜占庭/地图一致性破坏时收缩队形、增大 $d_{min}^{eff}$、只接受多方验证信息、必要时返航或安全停止；$G_{COMM}$：通信中断/严重退化时各机退回本地 SLAM-ROBUST、缓存增量并停止依赖邻居的协同动作。统一优先级格为
    $$G_{stop}\succ G_{SWARM}\succ G_{ASR}\succ G_{SLAM}\succ G_4\succ G_{COMM}\succ G_2\succ\text{正常},$$
    安全停止始终可被任一节点单方面触发（fail-safe）。
173. **群体事件触发升级**：$\Gamma_{swarm}=\mathbf 1[\bar\tau_t<\tau_{trust}]+\mathbf 1[\bar\varepsilon_t>\tau_{\varepsilon}]+\mathbf 1[\lambda_2(L_t)<\tau_{\lambda}]+\mathbf 1[\exists i:\tau_{i,t}<\tau_{min}]\ \ge0$；$\Gamma_{swarm}>0$ 触发 $G_{SWARM}$ 或先收缩队形/增加交叉验证，$\Gamma_{swarm}\ge2$ 或持续 $K_{swarm}$ 步则强制 $G_{SWARM}$。
174. **跨机器人语义地图共形校准**：对语义栅格查询 $(c,y)$ 定义非一致性分数 $s^{map}_t(c,y)$（综合多机器人一致性、分割不确定性与量化误差），在分布式校准集上取 $(1-\delta_{map})$ 分位数 $\hat q^{map}$，构造 $\mathcal C^{map}_t(c)=\{y:s^{map}_t(c,y)\le\hat q^{map}\}$，在交换性假设下 $\Pr[y^*_c\in\mathcal C^{map}_t(c)]\ge1-\delta_{map}$；集合大小进入保守度与 $q^{swarm}_t$。
175. **群体联合损失**：
    $$\mathcal L_{SWARM}=\mathcal L_{SPEECH-SHIELD}+\lambda_{pg}\mathcal L_{pg}+\lambda_{rob}\mathcal L_{rob}+\lambda_{trust}\mathcal L_{trust}+\lambda_{map}\mathcal L_{map}+\lambda_{alloc}\mathcal L_{alloc},$$
    其中 $\mathcal L_{pg}$ 为鲁棒位姿图残差/可切换权重正则，$\mathcal L_{rob}$ 为鲁棒聚合一致性，$\mathcal L_{trust}$ 为信誉-一致性校准 BCE/排序损失，$\mathcal L_{map}$ 为语义地图覆盖率/校准惩罚，$\mathcal L_{alloc}$ 为覆盖增益奖励；$\mathcal L_{SPEECH-SHIELD}$ 已含前两轮全部损失。
176. **复杂性与时延模型**：局部位姿图求解 $O(n_i)$ 通信/轮；信息素地图更新 $O(|\mathcal O_{i,t}|)$；鲁棒聚合 $O(n_i\log n_i)$；事件触发传输 $O(K)$ 栅格 + $O(|\Delta\mathcal E|)$ 位姿图边；分布式共识收敛 $O(\log(1/\epsilon)/\lambda_2(L_t))$ 轮；总延迟 $T_{swarm}=T_{comm}+T_{pg}+T_{CBF}$，其中 CBF-QP 每步 $O(|\mathcal N_i|)$。
177. **Byzantine 鲁棒地图/位姿一致性定理（条件）**：若 $|\mathcal B_t|\le f$、每个诚实节点 $n_i\ge 2f+1$ 且对互回环执行 $k_{loop}\ge 2f+1$ 交叉验证，则：(a) 每个诚实节点的坐标中位数聚合结果位于其诚实邻居估计的凸包内，单个拜占庭偏差不改变聚合符号当诚实分布有严格多数；(b) 任一伪回环被接受须至少 $f+1$ 个互异见证节点误判，若单节点误判概率上界为 $\delta_{loop}$ 且验证互相独立，则误接受概率 $\le \delta_{loop}^{k_{loop}-f}$；(c) 在鲁棒核与可切换约束下，位姿图目标对至多 $f$ 条大残差边局部鲁棒。
178. **分布式共识收敛与误差界（条件）**：在同步或延迟上界 $\tau_{max}$ 的有界延迟下，若通信图保持 $(2f+1)$-连通且步长满足均值共识收敛条件（如 $0<\eta<1/\Delta_{max}$），诚实节点对共享标量的估计收敛到诚实初值凸包内某不动点，稳态误差随 $\lambda_2(L_t)$ 减小而增大（$O(\sigma_{noise}/(1-\rho)+\text{delay 项})$）；信息素挥发因子 $\lambda_f,\lambda_l,\lambda_d<1$ 使陈旧的错误证据按 $\lambda^k$ 指数遗忘。
179. **群体碰撞安全概率界**：若每个机器人位置由共形/不确定集以概率 $\ge1-\delta_{pose}$ 覆盖，CBF-QP 使用延迟膨胀安全距离 $d_{min}^{eff}$ 且实际延迟 $\le\tau_{delay}$、速度 $\le v_{max}$，则群内任意一对碰撞事件概率满足 $\Pr[\text{任一碰撞}]\le\binom{N}{2}\delta_{pose}$（union bound），且名义控制满足 $\dot h+\alpha h\ge0$ 时连续时间不碰撞。
180. **群体联合失效风险界**：群体安全执行失败事件必属于至少一条防线失效：$\{\text{伪回环被接收}\}\cup\{\text{拜占庭聚合失效}\}\cup\{\text{通信延迟超界}\}\cup\{\text{语义地图不覆盖}\}\cup\{\text{单机 SLAM/语音闸门失效}\}$；故
    $$\Pr[\text{unsafe swarm}] \le \Pr[\text{false loop}]+\Pr[\text{Byz agg fail}]+\Pr[\text{delay}>\tau_{delay}]+\Pr[\text{map miss}]+\Pr[\text{SINGLE fail}],$$
    当拜占庭比例超 $f$、网络破坏 $(2f+1)$-连通或攻击者同时伪造多机语义/几何证据时上界失效，系统须退化为 $G_{SWARM}$/本地 $G_{SLAM}$ 的保守返航或停止。

## 下轮遗留

- 非平稳/动态环境中信息素挥发率 $\lambda_f,\lambda_l,\lambda_d$ 与地图新鲜度、任务成功率之间的定量权衡，能否在线自适应？
- 大规模 $N$ 下 $(2f+1)$-连通/交叉验证的通信与计算代价，如何用分层社团/簇头+局部法定人数降低到亚线性？
- 感知混淆与对抗伪装下的语义地点识别：开放词表语义签名可被「语义一致但几何错误」的场景欺骗时，如何增加几何/时序指纹与多模态交叉验证？
- 分布式共形校准的交换性会被异步通信、时钟偏差与幽灵观测破坏，如何做无交换性依赖的在线校准或加权共形？
- 异构群体（无人机+地面车+机械臂）的跨视角地图对齐、3D 三层碰撞势与互操作协议。
- 群体语音指令授权：人类对谁说话、确认归属、最小法定人数与紧急指令（急停）的权限旁路如何安全设计？
- 通信欺骗（Sybil、GPS/时间同步欺骗、中继篡改）与物理俘获的联合威胁模型及可证明防御。

**本轮最大风险**：群体协同会把单机错误放大为系统性共模失效——若重复场景（长走廊、仓库货架）中产生「语义一致但几何错误」的互回环，或拜占庭比例/网络连通性突破假设，所有机器人可能「意见一致地错」，导致共享地图整体漂移与群体碰撞；因此必须把「几何内点率 + 语义签名 + 多机交叉验证」作为回环硬门槛，并保留可证明的本地 SLAM-ROBUST 与安全停止底线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SWARM-ROL: Stigmergic, Byzantine-Resilient, Communication-Aware Multi-Robot Semantic SLAM for Robust Locomotion

> **一句话直觉**：让 $N$ 台机器人像蚁群/鸟群一样共享一张「会挥发、需投票、可验证」的语义地图，用局部邻域队形与安全屏障避碰，用鲁棒共识抵御少数被俘获机器人，断网时各自退回单机 SLAM-ROBUST、重连后按验证协议合图。

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图）、SLAM-ROBUST（实例分割、同步 SLAM、三层碰撞势 $\Phi_{pixel}/\Phi_{geom}/\Phi_{global}$、动态障碍图 $\mathcal B^{dyn}_t$、降级 $G_{SLAM}$）与 SPEECH-SHIELD-ROL（抗干扰前端、多假设共形、随机平滑认证、跨模态认证、降级 $G_{ASR}$）的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $\mathcal V=\{1,\dots,N\}$ | 机器人群体集合 |
| $G_t=(\mathcal V,E_t,A_t),L_t$ | 通信图、权重邻接矩阵与拉普拉斯，$\lambda_2(L_t)$ 为代数连通度 |
| $\mathcal N_i(t),n_i$ | 机器人 $i$ 的邻居集合与邻居数 |
| $x_{i,t}\in SE(3)$ | 机器人 $i$ 的位姿（平面情形退化到 $SE(2)$） |
| $\mathcal G^{pose}_{i,t}$ | 机器人 $i$ 的局部鲁棒位姿图（节点位姿、边约束） |
| $l_t(c),P_t(y\mid c)$ | 共享语义栅格 $c$ 的占据对数几率与语义标签后验 |
| $f_t(c),d_t(c)$ | 探索信息素场与动态危险信息素场 |
| $\lambda_f,\lambda_l,\lambda_d$ | 探索/占据/危险信息素的挥发因子 $\in(0,1)$ |
| $z^{rel}_{ij,t},s^{sem}_{ij,t}$ | 机器人间相对位姿观测与语义签名相似度 |
| $s_{ij,e}$ | 位姿图可切换约束权重（switchable constraint） |
| $\mathcal B_t,f$ | 拜占庭/故障节点集合与上界 $|\mathcal B_t|\le f$ |
| $\mathrm{Agg}_{rob}$ | 坐标级中位数/截尾均值鲁棒聚合算子 |
| $\tau_{i,t},\varepsilon_{i,t}$ | 机器人信誉与一致性残差 |
| $p_{ch},k_{loop}$ | 质询概率与互回环交叉验证见证节点数 |
| $\ell_{ij,t},\Delta t_{ij}$ | 链路质量与通信延迟 |
| $q^{swarm}_t$ | 群体质量向量 |
| $\Phi^{swarm}_{i,t},\Phi^{robot}_{ij}$ | 群体扩展三层碰撞势与机器人间势能项 |
| $h_{ij},\alpha(\cdot)$ | 机器人间安全屏障函数与 class-$\mathcal K$ 函数 |
| $U_i(g)$ | 机器人 $i$ 对任务目标 $g$ 的分配效用 |
| $G_{SWARM},G_{COMM}$ | 群体一致性降级模式与通信降级模式 |
| $\Gamma_{swarm},\Gamma^{comm}_{i\to j}$ | 群体事件触发计数与通信事件触发位 |
| $\mathcal C^{map}_t(c)$ | 语义栅格共形预测集 |

### 0.2 算法步骤

**算法 1：SWARM-ROL 离线标定与联合训练**
```
输入：已训练 QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-ROL 模型、
      多机器人语义 SLAM 数据 D_swarm（含 N 机轨迹、观测、相对位姿、语义标签）、
      通信/攻击仿真器、校准集 D_cal、容忍拜占庭上界 f、通信延迟上界 τ_delay
输出：语义地点识别器 f_place、鲁棒位姿图求解器配置、信誉/聚合超参、
      信息素挥发率 (λ_f, λ_l, λ_d)、阈值(τ_sem, τ_in, τ_trust, τ_ε, τ_λ, τ_σ,
      τ_M, τ_ℓ, d_max)、地图共形阈值 q̂^map、通信预算 K
1. 语义地点识别与几何验证标定：
   - 用开放词表语义签名 + 几何内点率标定 τ_sem, τ_in；
   - 在重复场景/对抗伪装子集上统计单节点伪回环率 δ_loop，确定 k_loop ≥ 2f+1。
2. 信息素参数标定：
   - 在 D_swarm 上标注静态/动态/一次性错误证据，拟合 λ_f, λ_l, λ_d；
   - 标定 d_max（硬禁止危险阈值）与信息素上下限防饱和。
3. 鲁棒位姿图配置：
   - 选择鲁棒核 ρ_κ（Huber/Cauchy/Geman-McClure）与 GNC 退火参数；
   - 标定可切换约束阈值与分布式 Gauss-Seidel/ADMM 步长、收敛判据。
4. 拜占庭防御标定：
   - 模拟 f 个拜占庭节点（伪造观测/伪回环/equivocation/潜伏攻击）；
   - 标定信誉遗忘因子 γ_τ、上下限、β_max、质询概率 p_ch、交叉验证人数 k_loop；
   - 为每台机器人签发身份证书，建立消息签名与 equivocation 检测流程。
5. 通信与 CBF 参数标定：
   - 标定事件触发阈值 τ_σ, τ_M, τ_ℓ 与 top-K 预算；
   - 由最大速度 v_max 与延迟上界 τ_delay 计算 d_min^eff = d_min + 2 v_max τ_delay。
6. 语义地图共形校准：
   - 在分布式校准集上计算 s^map_t(c,y)，取 (1-δ_map) 分位数为 q̂^map；
   - 检查交换性偏差（异步/时钟偏差），必要时采用滑动窗局部重校准。
7. 联合训练：
   - L_SWARM = L_SPEECH-SHIELD + λ_pg L_pg + λ_rob L_rob + λ_trust L_trust
              + λ_map L_map + λ_alloc L_alloc；
   - 交替优化：位姿图/地图融合监督 + 信誉校准 + 任务分配覆盖奖励。
```

**算法 2：SWARM-ROL 在线分布式执行（每台机器人 $i$ 的单个控制步）**
```
输入：本地观测 z_{i,t}=(o,PC,a)、状态、目标 goal_t、邻居消息缓冲区、上一确认指令
1. 本地感知与单机链路（继承 SLAM-ROBUST / SPEECH-SHIELD-ROL）：
   - 实例分割/同步 SLAM → 局部语义子图 M_i,sem、三层碰撞势基项、G_SLAM 判定；
   - 若收到语音指令：执行 SPEECH-SHIELD-ROL 前端/多假设/平滑/跨模态闸门。
2. 信息素地图更新：
   - 对覆盖单元 O_i 沉积占据/语义/探索信息素，权重 β_i = β_0 τ_i；
   - 动态障碍/碰撞风险单元沉积危险信息素 d_t(c)；
   - 按 λ_f, λ_l, λ_d 挥发并 clamp。
3. 机器人间回环与验证：
   - 语义地点识别 + 几何验证（内点率、ICP 残差）→ 候选互回环；
   - 随机抽 k_loop 个互异见证节点交叉验证（至少 2f+1，全票通过）；
   - 通过者加入候选位姿图边，未通过者仅入候选池并记录见证意见。
4. 鲁棒分布式位姿图优化：
   - 集合本地边 + 已验证互回环，用鲁棒核 ρ_κ 与可切换约束 s_ij,e 做 GNC；
   - 与邻居交换压缩位姿图增量，运行若干轮分布式 Gauss-Seidel/ADMM；
   - 计算一致性残差 ε_i，更新信誉 τ_i（Beta 遗忘）与质询结果。
5. 信息素/地图融合：
   - 收到邻居增量后，仅对可信且经交叉验证的栅格做坐标级中位数聚合；
   - 不确定项不覆盖本地高置信证据，记录差异供下一轮质询。
6. 群体质量与升级判定：
   - q_swarm = (λ_2(L), ℓ̄, τ̄, 1-ε̄, cov^map)；
   - Γ_swarm = 1[τ̄<τ_trust] + 1[ε̄>τ_ε] + 1[λ_2<τ_λ] + 1[∃i: τ_i<τ_min]；
   - Γ_swarm 超阈 → 收缩队形/增加验证；持续或 ≥2 → 进入 G_SWARM。
7. 群体任务分配与规划：
   - 计算前沿/目标效用 U_i(g)（探索信息素 + 信息增益 - 危险信息素 - 代价 - 重复惩罚）；
   - 分布式拍卖/次模贪心选目标，硬排除 d_t(g)>d_max 或 Φ_swarm 超阈目标；
   - 生成名义控制 u_i^nom（接 QUASAR-ROL 双速率规划与 SLAM-ROBUST 碰撞势）。
8. CBF 安全滤波：
   - 以延迟膨胀距离 d_min^eff 解 CBF-QP 得安全控制 u_i；
   - 若 QP 不可行 → 紧急制动/安全停止，并广播冲突信息。
9. 通信与降级：
   - 若 Γ^comm_{i→j} 触发 → 发送 top-K 不确定栅格 + 位姿图增量 + 危险信息素；
   - 链路中断/严重退化 → G_COMM：本地 SLAM-ROBUST 自治并缓存增量；
   - 恢复到连续 K_verify 步信誉与链路达标 → 按验证协议合图并解除 G_COMM；
   - 分级优先级：G_stop ≻ G_SWARM ≻ G_ASR ≻ G_SLAM ≻ G_4 ≻ G_COMM ≻ G_2 ≻ 正常。
10. 跨轮接口：
   - 将 q_swarm 注入 QUASAR-ROL 的 q_t；
   - 语音群体指令在接收端做跨机器人场景一致性校验，危险群体动作需经
     Q_trust 个可信节点法定人数确认；冲突时触发 SPEECH-SHIELD 的 Q_clar。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 信息素地图更新 | $O(|\mathcal O_{i,t}|)$ | $O(|\mathcal C|)$（稀疏哈希/八叉树） | 仅更新被观测单元，挥发按需惰性计算 |
| 语义地点识别与几何验证 | $O(|\mathcal M_i^{sem}|\cdot d + I_{iter} n_{in})$ | $O(K_{key})$ | 检索 + RANSAC/ICP；可异步离线候选 |
| 多方交叉验证 | $O(k_{loop}\cdot I_{iter} n_{in})$ | $O(k_{loop})$ | $k_{loop}\ge 2f+1$；仅对新候选执行 |
| 鲁棒聚合 | $O(n_i\log n_i)$ | $O(n_i)$ | 中位数排序；可用线性选择降为期望 $O(n_i)$ |
| 分布式位姿图优化 | 每轮 $O(|\mathcal E_i|+n_i)$ 通信 | $O(|\mathcal E_i|)$ | 收敛轮数 $O(\log(1/\epsilon)/\lambda_2(L_t))$ |
| 群体任务分配（拍卖/贪心） | $O(|\mathcal F|\cdot n_i\cdot I_{auc})$ | $O(|\mathcal F|)$ | 次模贪心有 $(1-1/e)$ 近似 |
| CBF-QP | 一般 $O(n_i^3)$，小邻域近似 $O(n_i)$ | $O(n_i)$ | $n_i$ 通常为个位数到十位数 |
| 事件触发通信 | $O(K+|\Delta\mathcal E|)$ 传输 | $O(K)$ | 压缩增量 + 时间戳 + 签名 |
| 全链路 | $O(T_{comm}+T_{pg}+T_{CBF}+T_{SLAM})$ | 同前 | 感知/位姿图/通信可流水并行 |

### 0.4 正确性论证

**引理 19（鲁棒聚合的诚实凸包性）**：设机器人 $i$ 有 $n_i\ge 2f+1$ 个邻居，其中至多 $f$ 个拜占庭节点，采用逐坐标中位数聚合。则对任一坐标 $d$，$\mathrm{Agg}_{rob}(\{v_j\})_d$ 落在诚实邻居该坐标取值的 $[\min_{j\in\mathcal H_i}v_{j,d},\ \max_{j\in\mathcal H_i}v_{j,d}]$ 内。

**证明**：诚实邻居数 $h\ge n_i-f\ge f+1>n_i/2$，严格过半。将 $n_i$ 个标量排序。无论拜占庭值全部取极小还是极大，中位数秩 $\lceil n_i/2\rceil$ 都不可能低于全部诚实值或高于全部诚实值（否则一侧诚实值少于半数，矛盾）；故中位数必被至少一个诚实值从两侧夹住，即位于诚实值的 min–max 区间内。逐坐标应用即得。$\square$

**引理 20（多方交叉验证的伪回环误接受界）**：对候选互回环随机抽取 $k_{loop}\ge 2f+1$ 个互异见证节点并要求全部通过；若其中至多 $f$ 个拜占庭节点，且各诚实节点独立地以概率 $\le\delta_{loop}$ 误判伪回环通过，则误接受概率 $\Pr[\text{false loop accepted}]\le\delta_{loop}^{k_{loop}-f}\le\delta_{loop}^{f+1}$。

**证明**：全票通过要求至少 $k_{loop}-f$ 个诚实见证节点全部误判（拜占庭节点可任意投通过票，最多覆盖 $f$ 个）。由诚实节点判定条件独立，该事件概率至多 $\delta_{loop}^{k_{loop}-f}$；因 $k_{loop}\ge 2f+1$ 得 $k_{loop}-f\ge f+1$。$\square$（注：独立性在共谋/共享场景下可能减弱，故需身份证书、随机抽取见证与质询机制抑制共谋，见风险分析。）

**引理 21（信息素的有界性与指数遗忘）**：对更新 $f_{t+1}(c)=\lambda_f f_t(c)+u_t(c)$，若 $0<\lambda_f<1$ 且 $0\le u_t(c)\le u_{max}$，则 $f_t(c)\le \lambda_f^t f_0(c)+\frac{u_{max}}{1-\lambda_f}$；特别地，时刻 $s$ 的单次沉积在 $t>s$ 时的残余贡献为 $\lambda_f^{t-s}u_s(c)\to0$。对 $l_t,d_t$ 同理（无界对数几率可通过 clamp 满足条件）。

**证明**：展开递推得几何级数 $f_t=\lambda_f^t f_0+\sum_{s=1}^t\lambda_f^{t-s}u_s\le\lambda_f^t f_0+u_{max}\sum_{k=0}^{t-1}\lambda_f^k\le\lambda_f^t f_0+u_{max}/(1-\lambda_f)$；单次贡献随 $\lambda_f^{t-s}$ 指数衰减。$\square$

**引理 22（有界延迟下的 CBF 安全距离）**：设每台机器人速度 $\|v_i\|\le v_{max}$，通信延迟 $\le\tau_{delay}$，使用邻居最后已知位置代入 CBF-QP 且安全距离取 $d_{min}^{eff}=d_{min}+2v_{max}\tau_{delay}$。则当安全屏障约束可行并满足 $\dot h_{ij}+\alpha(h_{ij})\ge0$（以最后已知位置构造的 $h$）时，实际最小机器人间距不小于 $d_{min}$。

**证明**：在延迟 $\Delta t\le\tau_{delay}$ 内，机器人 $i$ 与邻居 $j$ 各自最多移动 $v_{max}\Delta t$，相对位置估计误差至多 $2v_{max}\Delta t\le2v_{max}\tau_{delay}$。由三角不等式，若基于最后已知位置的距离 $\ge d_{min}^{eff}$，实际距离 $\ge d_{min}^{eff}-2v_{max}\tau_{delay}=d_{min}$。以膨胀距离作为 CBF 目标维持该约束直至新消息到达，归纳得全程保持。$\square$（若 QP 不可行，执行紧急制动并触发安全停止，作为下一层 fail-safe。）

**引理 23（语义地图共形覆盖）**：若非一致性分数 $s^{map}_t(c,y)$ 在可交换的校准/测试样本上计算，$\hat q^{map}$ 为校准分数的 $\lceil(1-\delta_{map})(n_{cal}+1)\rceil/n_{cal}$ 分位数，则对真实语义 $y^*_c$ 有 $\Pr[y^*_c\in\mathcal C^{map}_t(c)]\ge1-\delta_{map}$。

**证明**：标准 split conformal 覆盖定理直接应用于每个栅格查询的固定候选标签集合；分数构造无关性保证覆盖不依赖模型校准质量。$\square$（异步通信/时钟偏差会破坏可交换性，故采用滑动窗局部重校准，并在实验中报告经验覆盖率偏移。）

**定理 6（Byzantine 鲁棒共享地图与位姿一致性）**：假设：(i) $|\mathcal B_t|\le f$；(ii) 每个诚实节点 $n_i\ge 2f+1$ 且身份不可伪造（无 Sybil）；(iii) 互回环按引理 20 执行 $k_{loop}\ge2f+1$ 全票交叉验证；(iv) 每个连通的位姿图分量至少含一个诚实锚点/诚实互回环，且经鲁棒核 $\rho_\kappa$ 与 GNC 剔除外点；(v) 诚实观测噪声有界。则每个被接受的共享栅格估计与每个诚实节点位姿位于诚实估计的凸包内或由有界残差约束；GNC 最终保留的互回环中包含伪回环的概率不超过 $\delta_{loop}^{f+1}\cdot|\mathcal E_t^{inter}|$（union bound）；任一被丢弃的真实边造成的误差由鲁棒核有界重加权项控制。

**证明**：(1) 地图聚合：由引理 19，每个可信邻居集合的逐坐标中位数位于诚实估计凸包内；恶意节点权重受 $\beta_i\le\beta_{max}$ 与信誉 $\tau_i$ 双重限制，不能通过刷屏改变凸包边界；经多轮挥发（引理 21）历史错误按 $\lambda^k\to0$ 衰减。(2) 位姿图：伪回环通过全票验证的概率由引理 20 界住，对所有候选边取 union bound 即得；鲁棒核使大残差边权重饱和/趋零，GNC 逐步收紧阈值将外点推向 $s_{ij,e}\to0$，诚实内点主导局部最优；分布式求解在给定步长下收敛到带鲁棒权重的目标不动点，故误差由诚实边残差与噪声界决定。$\square$（若假设被突破，如 $f$ 被超出或网络不满足冗余，定理失效并触发 $G_{SWARM}$。）

**定理 7（群体碰撞概率界）**：在引理 22 条件下，若每个机器人的位置置信集以概率 $\ge1-\delta_{pose}$ 覆盖真实位置（来自 SLAM-ROBUST/共形校准）且名义控制由 CBF-QP 安全滤波，则 $\Pr[\text{群体内发生任一碰撞}]\le\binom{N}{2}\delta_{pose}$。

**证明**：对所有无序机器人对 $(i,j)$ 定义碰撞事件 $E_{ij}$；若位置估计均准确（概率至少 $1-\delta_{pose}$，按单机事件做 union bound），引理 22 给出实际间距 $\ge d_{min}>0$，故 $E_{ij}$ 不发生。于是 $\Pr[\cup_{i<j}E_{ij}]\le\Pr[\exists i:\text{位置估计失准}]\le N\delta_{pose}$，与题述界之间可用保守的 $\binom{N}{2}\delta_{pose}$（或更紧的 $N\delta_{pose}$）统一表述；在独立事件下可按 $\binom{N}{2}$ 计。$\square$

**定理 8（SWARM-ROL 的联合安全与降级界）**：若系统在每步执行算法 2 的闸门与安全滤波，则「发生不安全群体执行（共享地图导致碰撞/危险动作/被伪造地图误导）」事件必包含以下至少一项失效：伪回环被接收、拜占庭聚合失效、通信延迟超界、语义地图不覆盖、单机 SLAM-ROBUST 失效、语音侧 SPEECH-SHIELD 闸门失效。因此
$$\Pr[\text{unsafe swarm}]\le\Pr[\text{false loop}]+\Pr[\text{Byz agg fail}]+\Pr[\text{delay}>\tau_{delay}]+\Pr[\text{map miss}]+\Pr[\text{SINGLE fail}]+\Pr[\text{SPEECH fail}],$$
且任一诚实机器人可在感知到 $\Gamma_{swarm}$ 超阈、$\Phi^{swarm}$ 超阈或 CBF-QP 不可行时单方面触发 $G_{SWARM}$ 或 $G_{stop}$，将影响限制在安全停止/返航集合内。

**证明**：按算法 2 的执行路径做事件分解：正常协同执行需同时满足（a）所有进入位姿图/地图融合的互回环为真且通过交叉验证；（b）鲁棒聚合不被拜占庭劫持；（c）CBF 所用延迟在标定上界内与（d）地图/位姿共形集覆盖真实值；（e）单机感知与语音闸门通过。任一失败即由相应降级模式接管，故不安全事件是这些失败事件的并集，应用 union bound 即得。降级模式的本地可触发性与 $G_{stop}$ 的最高优先级保证 fail-safe 不依赖共识可达。$\square$

### 0.5 算法设计细节

**（1）信息素化共享语义地图**
- 表示：稀疏体素/栅格，占据用 log-odds $l_t(c)$ 并 clamp 到 $[-l_{max},l_{max}]$；语义用开放词表标签（继承 QUASAR-ROL 语义图）的 Beta 置信 $(\alpha,\beta)$；探索信息素 $f_t(c)\ge0$；危险信息素 $d_t(c)\ge0$。挥发可用惰性时间戳：$f(c)\leftarrow f(c)\lambda^{\Delta t}$，避免每步扫全图。
- 沉积：仅观测覆盖单元 $\mathcal O_{i,t}$ 以 $\beta_i=\beta_0\tau_i$ 加权；禁止单节点沉积超过 $\beta_{max}$；未知区域不产生虚假信息素。
- 危险场：动态障碍/近距离碰撞风险/高动态人群短时效沉积，$\lambda_d$ 较大（半衰期短）；$d_t(c)>d_{max}$ 作为硬禁止区，直接作为障碍注入三层碰撞势的 $\Phi_{global}$ 与动态障碍图 $\mathcal B^{dyn}_t$。
- 融合：同一单元多机证据按坐标中位数/截尾均值聚合；高不确定项不覆盖本地高置信证据（保留差异并触发质询）。

**（2）语义地点识别与互回环验证**
- 语义签名：用开放词表语义图生成关键帧的语义直方图/文本嵌入 + 几何描述子（扫描上下文/描述子），先在时间/里程计约束的候选窗内检索。
- 几何验证：3D-3D/2D-3D RANSAC 求相对位姿，ICP 精化；同时检查内点率 $\rho^{in}$、残差、里程计一致性（时间一致性门）与可视重叠度。
- 可切换约束与鲁棒核：候选边带 $s_{ij,e}\in[0,1]$；用 Geman-McClure/Cauchy 核并做 GNC 退火，外点边权自动趋零。
- 多方交叉验证：随机选 $k_{loop}=2f+1$ 个互异见证节点（与提供者不同），要求全部通过几何+语义复核且信誉达标；实现上可用「几何内点集哈希 + 相对位姿摘要」做轻量复核，避免传输原始点云。
- 反感知混淆：同一机器人多次经过相似场景时检查拓扑/时序一致性；对「语义一致但几何不符」或「几何一致但语义冲突」的候选一律降级为不确定候选。

**（3）分布式鲁棒位姿图**
- 每台机器人维护局部轨迹块 $X_i$ 与跨机边 $\mathcal E_{ij}$；采用分布式 Gauss-Seidel 或 ADMM（每轮仅交换边界位姿/拉格朗日乘子与压缩边增量），步长按 $\lambda_2(L_t)$ 调参。
- 锚定：每台机器人保留本地里程计锚；全局对齐通过跨机边与共享语义地标（地标位置用鲁棒聚合）。
- 收敛监测：监测残差下降、边权变化与一致性残差 $\varepsilon_i$；若长期不收敛或残差上升，提高鲁棒核阈值/触发质询而非继续融合。

**（4）拜占庭防御与信誉**
- 身份：每台机器人持公私钥证书；消息带签名与逻辑时钟；对同一时刻不同邻居收到不同内容者可检测 equivocation 并广播证据。
- 聚合：坐标级中位数（$n_i\ge2f+1$）抵抗至多 $f$ 个任意偏差；截尾均值在诚实估计集中时方差更小，但必须删去每端 $f$ 个极值。
- 信誉：Beta 后验 + 指数遗忘 $\gamma_\tau$ 防「先养信誉后作恶」；信誉下限触发 $G_{SWARM}$；上限与 $\beta_{max}$ 防刷屏。
- 质询：以概率 $p_{ch}$ 要求提交原始观测摘要/几何内点证据，由 $k_{ver}\ge2f+1$ 个互异节点复算；连续不一致者隔离并广播。
- 法定人数：危险群体动作、地图大范围重写、全局重定位需 $Q_{trust}$ 个可信节点确认；单个急停/安全停止无需法定人数。

**（5）安全队形与 CBF 滤波**
- 群体扩展三层碰撞势：$\Phi^{swarm}_{i,t}$ 在原有 pixel/geom/global 三层上增加机器人间排斥/队形吸引项与共享危险场；用于规划层产生名义控制。
- CBF-QP：对邻居对使用延迟膨胀 $d_{min}^{eff}=d_{min}+2v_{max}\tau_{delay}$；采用 class-$\mathcal K$ 函数 $\alpha(h)=\alpha_0 h$；若 QP 不可行，按最近障碍/邻居方向执行紧急制动并广播，触发安全停止。
- 队形切换：正常队形、收缩队形（$G_{SWARM}$ 或高密度人群）、单列/跟驰（窄通道）、分散探索（大空地）；切换需满足最小间距与连通性约束。
- 异构扩展：无人机/地面车用各自安全半径与速度界，CBF 使用统一世界坐标系下的膨胀障碍。

**（6）事件触发通信与 $G_{COMM}$**
- 触发：图像/地图不确定度迹增量超 $\tau_\Sigma$、地图变化范数超 $\tau_M$、链路质量低于 $\tau_\ell$；心跳消息仅带位姿与信誉摘要。
- 内容：top-$K$ 最不确定栅格增量 + 位姿图边增量 + 危险场摘要 + 签名时间戳；按链路带宽自适应 $K$。
- 延迟补偿：收到消息时间戳过旧者按 $Q(\Delta t)$ 膨胀协方差并在融合时降权；超 $\tau_{delay}$ 的消息不用于 CBF，只作参考。
- 断连：连续掉包/超时触发 $G_{COMM}$：退回本地 SLAM-ROBUST，停止依赖邻居的协同动作（如编队穿行），缓存增量；重连后走验证合图，连续 $K_{verify}$ 步信誉与链路达标再恢复。

**（7）群体任务分配**
- 效用 $U_i(g)$ 综合探索信息素 $f_t(g)$、信息增益 $\mathrm{IG}$、危险信息素 $d_t(g)$ 排斥、路程代价与邻机重复惩罚；目标集合为前沿与高不确定语义区。
- 分布式拍卖：机器人广播候选目标出价（效用），邻居按冲突集调整；或次模覆盖贪心（若 $\mathrm{IG}$ 近似次模则给出 $(1-1/e)$ 保证）。
- 硬约束：$d_t(g)>d_{max}$、进入 $G_{SWARM}$ 收缩区、或使任何机器人 $\Phi^{swarm}$ 超阈的目标被禁止；目标若在通信死区内需邻居中继/放弃。

**（8）统一降级格与解除**
- 优先级（高→低）：$G_{stop}\succ G_{SWARM}\succ G_{ASR}\succ G_{SLAM}\succ G_4\succ G_{COMM}\succ G_2\succ$ 正常。
- $G_{SWARM}$：收缩队形（增大 $d_{min}^{eff}$、降低速度上限）、仅采纳多方验证信息、隔离低信誉节点、必要时返航/停止；解除需连续 $K_{swarm}^{rec}$ 步信誉、残差、连通度均恢复且完成一轮全图一致性复核。
- $G_{COMM}$：本地自治；解除需链路恢复 + 验证合图 + 连续 $K_{verify}$ 步无冲突。
- $G_{ASR}$（继承 SPEECH-SHIELD-ROL）：在群体中，语音群体指令需来源认证（说话人/签名）与跨机器人场景一致性；与本地地图冲突时进入澄清 $Q^{clar}$；急停关键词仍走低延迟旁路且可单机触发 $G_{stop}$。

**（9）跨轮闭环接口**
- $q^{swarm}_t$ 注入 QUASAR-ROL 的 $q_t$：连通度低/语义地图覆盖差 → 提高保守度与 MLLM 复核频率。
- 共享危险信息素与占据地图为 SPEECH-SHIELD-ROL 的 $\gamma_{auth}$ 提供「实体存在性 + 危险区」证据：例如「向前走」若前方 $d_t>d_{max}$ 则 $\gamma_{auth}$ 降低并要求确认/拒绝。
- 语音指令在群体内传播时附带来源签名、意图槽位与确认记录；接收机器人用本地 $\mathcal M^{sem}_{i,t}$ 复核，冲突者上报；危险群体动作需可信节点法定人数；与 $G_{SWARM}$ 冲突时以更高优先级降级。

### 0.6 联合损失

$$
\mathcal L_{SWARM}=\mathcal L_{SPEECH-SHIELD}+\lambda_{pg}\mathcal L_{pg}+\lambda_{rob}\mathcal L_{rob}+\lambda_{trust}\mathcal L_{trust}+\lambda_{map}\mathcal L_{map}+\lambda_{alloc}\mathcal L_{alloc}
$$
- $\mathcal L_{SPEECH-SHIELD}$：前两轮全部损失（含 $\mathcal L_{SLAM-ROBUST}$、$\mathcal L_{asr}$、$\mathcal L_{auth}$、$\mathcal L_{conformal}$）
- $\mathcal L_{pg}=\sum_e \rho_\kappa(\|r_e\|^2_\Sigma)+\lambda_s\sum_{i,j,e}\mathrm{BCE}(s_{ij,e}, y^{inlier}_{ij,e})$（鲁棒位姿图残差 + 可切换权重监督）
- $\mathcal L_{rob}=\sum_c\|\mathrm{Agg}_{rob}(\{\hat l_i(c)\})-\hat l_{ref}(c)\|^2$（聚合一致性/抗拜占庭正则，参考由可信子集给出）
- $\mathcal L_{trust}=\mathrm{BCE}(\tau_{i,t}, y^{honest}_i)+\lambda_{rank}\mathcal L_{rank}$（信誉校准与恶意排序）
- $\mathcal L_{map}$：语义地图共形校准的覆盖率惩罚/分位数正则（对 $\delta_{map}$ 校准集）
- $\mathcal L_{alloc}$：探索覆盖奖励/重叠惩罚（用于可学习的注意力/效用权重，不改变硬危险约束）

### 0.7 系统架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     SWARM-ROL（每台机器人 i 的本地栈 + 群体总线）             │
│                                                                             │
│  [多机观测 z_i=(o,PC,a)]                                                    │
│        │                                                                    │
│        ├─→ [本地 SLAM-ROBUST: 实例分割/同步SLAM/三层碰撞势] ──→ M_i^sem     │
│        │                                                                    │
│        ├─→ [语音 SPEECH-SHIELD-ROL: 抗干扰/多假设共形/平滑/跨模态] ─→ 意图    │
│        │                                                                    │
│        ↓                                                                    │
│  [信息素沉积/挥发: f_t,l_t,P_t(y|c), d_t]  ←──(签名增量/危险场/位姿图边)──┐  │
│        │                                                              │  │  │
│        ↓                                                              │  │  │
│  [语义地点识别 + 几何验证] → 候选互回环 → [多机交叉验证 k_loop≥2f+1]      │  │  │
│        │                                          │ 通过/拒绝          │  │  │
│        ↓                                          ↓                    │  │  │
│  [分布式鲁棒位姿图: 鲁棒核 ρ_κ + 可切换约束 + GNC] ←─ [信誉/质询/共识]  │  │  │
│        │                                                              │  │  │
│        ↓                                                              │  │  │
│  [鲁棒聚合地图融合: 坐标中位数/截尾均值] ←── 事件触发通信 (top-K+增量) ─┘  │  │
│        │                                                              │  │  │
│        ↓                                                              │  │  │
│  [群体质量 q_swarm=(λ2, ℓ̄, τ̄, 1-ε̄, cov^map)] → Γ_swarm ─→ G_SWARM/G_COMM│  │
│        │                                                              │  │  │
│        ↓                                                              │  │  │
│  [群体任务分配 U_i(g): 信息素+IG-危险-代价-重复] → 名义控制 u_i^nom     │  │  │
│        │                                                              │  │  │
│        ↓                                                              │  │  │
│  [扩展三层碰撞势 Φ_swarm + CBF-QP 安全滤波(延迟膨胀 d_min^eff)] ─→ u_i │  │  │
│        │                                                              │  │  │
│        ├─→ 不可行 → 紧急制动/广播 → G_stop                             │  │  │
│        ↓                                                              │  │  │
│  [QUASAR-ROL 双速率规划/扩散去噪/共形验证] ─→ 执行器                   │  │  │
│                                                                       │  │  │
│  [G_优先级格: G_stop ≻ G_SWARM ≻ G_ASR ≻ G_SLAM ≻ G_4 ≻ G_COMM ≻ G_2]  │  │  │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练/标定伪代码

```python
def swarm_rol_offline_training(prev_models, swarm_dataset, calib_sets,
                               f_budget=1, tau_delay=0.2, v_max=1.5):
    models = prev_models  # QUASAR-ROL + SLAM-ROBUST + SPEECH-SHIELD-ROL

    # 1. 语义地点识别与几何验证
    place = train_semantic_place_recognizer(swarm_dataset)
    tau_sem, tau_in = calibrate_loop_thresholds(calib_sets['loops'])
    delta_loop = estimate_false_loop_rate(place, calib_sets['aliasing'])
    k_loop = 2 * f_budget + 1                    # 全票交叉验证
    tau_ver = calibrate_open_vocab_signatures(swarm_dataset)

    # 2. 信息素挥发/危险阈值
    lam_f, lam_l, lam_d = fit_pheromone_decay(swarm_dataset.dynamics)
    d_max = calibrate_danger_threshold(calib_sets['danger'])
    beta_max = calibrate_deposit_cap(calib_sets['byzantine'])

    # 3. 鲁棒位姿图配置
    rho_kappa = select_robust_kernel(calib_sets['pose_graph'])
    gnc_schedule = calibrate_gnc(calib_sets['pose_graph'])
    ds_step = calibrate_distributed_solver(swarm_dataset, f_budget)

    # 4. 拜占庭防御超参
    gamma_tau, tau_lo, tau_hi = calibrate_trust_forgetting(calib_sets['byzantine'])
    p_ch, k_ver = calibrate_challenge_rate(calib_sets['byzantine'])
    certs = issue_robot_identity_certificates(swarm_dataset.robots)
    equivocation_detector = build_equivocation_detector()

    # 5. 通信与 CBF
    tau_sigma, tau_M, tau_l = calibrate_event_triggers(calib_sets['comm'])
    K_top = select_topk_budget(calib_sets['comm'])
    d_min_eff = d_min + 2.0 * v_max * tau_delay
    tau_trust, tau_eps, tau_lam, tau_min = calibrate_swarm_triggers(calib_sets)

    # 6. 语义地图共形
    tau_q_map = {}
    for delta_map in [0.01, 0.05]:
        scores = compute_map_nonconformity(calib_sets['map'])
        tau_q_map[delta_map] = conformal_quantile(scores, delta_map)

    # 7. 联合训练（交替）
    for epoch in range(num_epochs):
        for batch in joint_swarm_loader(swarm_dataset):
            loss = models.loss(batch) \
                 + lam_pg * pose_graph_loss(batch, rho_kappa, gnc_schedule) \
                 + lam_rob * robust_aggregation_loss(batch, beta_max) \
                 + lam_trust * trust_calibration_loss(batch, gamma_tau) \
                 + lam_map * map_conformal_loss(batch, tau_q_map) \
                 + lam_alloc * allocation_coverage_loss(batch)
            loss.backward(); opt_joint.step()

    return dict(
        place=place, tau_sem=tau_sem, tau_in=tau_in, k_loop=k_loop,
        delta_loop=delta_loop, lam_f=lam_f, lam_l=lam_l, lam_d=lam_d,
        d_max=d_max, beta_max=beta_max, rho_kappa=rho_kappa,
        gnc=gnc_schedule, ds_step=ds_step, gamma_tau=gamma_tau,
        tau_bounds=(tau_lo, tau_hi), p_ch=p_ch, k_ver=k_ver, certs=certs,
        equivocation=equivocation_detector, comm=(tau_sigma, tau_M, tau_l, K_top),
        d_min_eff=d_min_eff,
        triggers=(tau_trust, tau_eps, tau_lam, tau_min),
        tau_q_map=tau_q_map)
```

### 0.9 在线分布式执行伪代码

```python
def swarm_rol_online_step(i, local_obs, state, inbox, prev_cmd):
    # 1. 本地 SLAM-ROBUST + 语音 SPEECH-SHIELD-ROL（继承）
    local_map, Phi_base, g_slam = slam_robust_local_step(local_obs, state)
    if local_obs.has_audio:
        cmd_result = speech_shield_step(local_obs.audio, local_map, prev_cmd, state)
        if cmd_result.needs_clarification:
            state.request_clarification(cmd_result.C, cmd_result.hyps)

    # 2. 信息素沉积与挥发
    deposit_pheromones(state, local_map.o_cells, weight=beta0 * state.tau[i])
    deposit_danger(state, local_map.dynamic_hits)
    evaporate_and_clamp(state, state.lam, state.dt)

    # 3. 互回环候选 + 多机交叉验证
    candidates = semantic_place_recognition(local_obs, state.local_map, state.place)
    verified_loops = []
    for cand in candidates:
        if geom_verify(cand, tau_in=state.tau_in, tau_sem=state.tau_sem):
            witnesses = sample_distinct_witnesses(state.G, k=state.k_loop,
                                                  exclude={i, cand.peer})
            votes = broadcast_verify_request(cand, witnesses, state.certs)
            if all(v.ok and state.tau[v.id] >= state.tau_trust for v in votes):
                verified_loops.append(cand)
            else:
                state.candidate_pool.add(cand, votes)

    # 4. 鲁棒分布式位姿图与信誉
    state.pose_graph.add_edges(verified_loops, switchable=True)
    poses = distributed_robust_pose_graph(
        state.pose_graph, inbox.pose_edges, state.rho_kappa, state.gnc, state.ds_step)
    state.pose = poses[i]
    eps_i = consistency_residual(state, inbox.map_summaries)
    state.tau[i] = update_trust_beta(state.tau[i], eps_i, state.gamma_tau,
                                     state.tau_bounds)
    maybe_challenge_random_neighbors(i, inbox, state.p_ch, state.k_ver, state.tau)

    # 5. 鲁棒地图融合（只聚合可信且交叉验证的增量）
    for j, msg in inbox.verified_map_deltas:
        if state.tau[j] >= state.tau_trust and not equivocation_detected(j, msg):
            state.map = robust_merge_cells(state.map, msg.cells, op='median')
            state.danger = robust_merge_cells(state.danger, msg.danger, op='median')

    # 6. 群体质量与降级
    lam2 = algebraic_connectivity(state.G)
    q_swarm = (lam2, mean_link_quality(state.G), trusted_weight_ratio(state.tau),
               1 - normalized_residual(eps_i), conformal_map_coverage(state))
    Gamma_swarm = (int(trusted_weight_ratio(state.tau) < state.tau_trust)
                   + int(normalized_residual(eps_i) > state.tau_eps)
                   + int(lam2 < state.tau_lam)
                   + int(any(state.tau[j] < state.tau_min for j in range(state.N))))
    if Gamma_swarm >= 2 or state.swarm_untrusted_steps >= state.K_swarm:
        state.degrade("G_SWARM")
    elif Gamma_swarm == 1:
        state.shrink_formation()

    # 7. 任务分配
    frontiers = extract_frontiers(state.map, state.danger)
    target = distributed_auction_or_greedy(state, frontiers, U_i, state.d_max)
    u_nom = quasar_rol_plan(state, target, local_obs, goal=state.goal)

    # 8. CBF 安全滤波（延迟膨胀）
    u_safe, feasible = cbf_qp_filter(u_nom, state, state.d_min_eff)
    if not feasible:
        state.broadcast_emergency_stop()
        return emergency_brake(), state.degrade("G_stop")

    # 9. 通信事件触发与降级
    for j in neighbors(state):
        if event_trigger(state, j, state.tau_sigma, state.tau_M, state.tau_l):
            send_signed_delta(j, topk_uncertain_cells(state, state.K_top),
                              state.pose_graph.delta, state.danger, state.tau)
        if state.link[j].lost_or_stale(state.tau_l):
            state.degrade("G_COMM")
    if state.g == "G_COMM":
        u_safe = slam_robust_local_fallback(local_obs, state, u_safe)
        if state.comm_recovered(k_verify=state.K_verify):
            state.merge_verified_deltas()
            state.clear_degradation("G_COMM")

    # 10. 跨轮接口
    state.q_t = merge_quality(state.q_t, q_swarm)
    if state.g in ("G_ASR", "G_SLAM", "G_SWARM", "G_stop"):
        u_safe = apply_highest_priority_degradation(u_safe, state, prev_cmd)
    return u_safe, state
```

### 0.10 实验设计

**场景与攻击矩阵**

| 场景/攻击 | 说明 | 注入方式 |
|---|---|---|
| Clean | 结构化室内/园区 | — |
| Perceptual Aliasing | 长走廊、仓库货架等重复外观 | 重复场景地图/回放 |
| Dynamic Crowd | 动态人群与移动障碍 | 行人智能体 |
| Comm Loss | 丢包 10–60%、带宽受限 | 网络仿真/iptables tc |
| Comm Delay | 延迟 50–500 ms、抖动、分区再重连 | 网络仿真 |
| Byzantine: Fake Map | 恶意节点注入虚假占据/语义 | 篡改消息 |
| Byzantine: False Loop | 伪造高置信互回环/equivocation | 篡改消息 |
| Byzantine: Sleeper/Sybil | 先合作养信誉后攻击；伪造身份 | 攻击脚本（Sybil 由证书检验） |
| Sensor Degradation | 遮挡、暗光、分割失败、语义漂移 | 继承 SLAM-ROBUST 退化集 |
| Compound | Byzantine + 断连 + 动态人群 + 语音干扰 | 组合注入 |

**对比变体**

| 变体 | 信息素共享 | 回环几何/语义验证 | 拜占庭防御 | 群体 CBF | 事件触发通信/降级 | 语音群体接口 | 预期 |
|---|---|---|---|---|---|---|---|
| B0 (单机基线) | 否 | 否 | 否 | 否 | 否 | 单机 SPEECH-SHIELD | 单机 SLAM-ROBUST 性能；多机无协同 |
| B1 (朴素协同) | 简单平均 | 直接接受 | 否 | 否 | 周期性全量广播 | 同上 | 干净场景小幅提升；攻击/别名场景崩溃 |
| B2 | 挥发信息素 | 直接接受 | 否 | 否 | 周期性广播 | 同上 | 动态/陈旧地图改善 |
| B3 | 信息素 | 是（几何+语义+鲁棒核） | 否 | 否 | 周期性广播 | 同上 | 伪回环大幅减少，ATE 改善 |
| B4 | 信息素 | 是 | 是（聚合+信誉+质询） | 否 | 周期性广播 | 同上 | 拜占庭下漂移受控 |
| B5 | 信息素 | 是 | 是 | 是 | 周期性广播 | 同上 | 碰撞率降低，队形安全 |
| B6 (SWARM-ROL) | 全 | 全 | 全 | 全 | 全（事件触发+$G_{COMM}$） | 全（群体认证/法定人数） | 综合最优：安全、通信、可扩展性均衡 |

**评估指标**

1. **定位与回环**：绝对轨迹误差 ATE、相对位姿误差 RPE、地图对齐误差；互回环精确率/召回率、伪回环接受率。
2. **地图质量**：语义 mIoU/F1、占据 IoU、机器人间地图分歧度（共享一致性）、动态区域更新时延/陈旧度。
3. **安全（核心）**：每百公里碰撞次数、最小机器人间距违规率、危险动作执行率、拜占庭诱导地图漂移（攻击下 ATE 增量）、$G_{stop}$ 误触发率。
4. **通信与可扩展性**：每步通信字节数、端到端时延、分布式优化收敛轮数、$N\in\{3,5,10,20\}$ 下的扩展曲线。
5. **任务可用性**：覆盖面积/时间、探索完成率、任务成功率、$G_{SWARM}/G_{COMM}$ 触发率与恢复时间、澄清/确认率。
6. **校准**：语义地图经验覆盖率 vs $1-\delta_{map}$、信誉 ECE/区分度。

**实验协议**

- 仿真：Isaac Gym / Gazebo + ROS 2 多机器人语义 SLAM 仿真，$N\in\{3,5,10,20\}$，带网络仿真（丢包/延迟/分区）；
- 真机：4–6 台 TurtleBot4 / Spot，LiDAR+相机，WiFi 上注入丢包/延迟，办公室/仓库走廊重复场景；
- 统计：10 个随机种子 × 50 episodes，报告均值与 95% CI；对关键对比用 Wilcoxon 符号秩检验；对拜占庭比例 $f/N$、丢包率、延迟、$N$ 做扫描曲线；
- 消融：B0–B6 逐组件消融；另测「无交叉验证」「无信誉遗忘」「无 CBF」「无事件触发」等针对性消融；
- 结果呈现约定：上述对比表中的「预期」为待检验假设，不预设具体数值；最终以配对实验与置信区间给出结论。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 共模错误回环 | 重复场景「语义一致但几何错误」导致群体一致漂移 | 几何内点率 + 语义签名 + 时序/拓扑一致性 + $k_{loop}\ge2f+1$ 全票交叉验证 + 鲁棒核/GNC | 几何也高度相似的对抗场景或多数见证被俘获 |
| 拜占庭超界/共谋/Sybil | 超过 $f$ 或伪造身份、潜伏养信誉后攻击 | 证书身份、信誉遗忘与上限、随机质询、equivocation 检测、$G_{SWARM}$ 回退 | 大规模共谋或物理俘获+密钥泄露 |
| 通信/计算可扩展性 | $(2f+1)$ 交叉验证与事件触发在 $N$ 大时拥塞 | 层次化簇/局部法定人数、top-$K$ 压缩、异步流水、带宽自适应 | 低带宽/高动态大规模场景 |
| 过度保守/降级频繁 | 信誉/残差阈值误报导致频繁 $G_{SWARM}$、探索下降 | 阈值校准、滞回与分级响应、滑动窗信誉、任务级恢复 | 强对抗下任务完成率下降 |
| 信息素陈旧/动态变化 | 挥发慢导致旧障碍/旧危险误导规划 | 动态危险场快速挥发、时戳惰性更新、覆盖率/时效进入 $q^{swarm}$ | 突变环境的滞后 |
| CBF 不可行/死锁 | 高密度人群或窄通道中多约束不可行 | 优先级/让行规则、收缩队形、紧急制动/安全停止 | 极端拥堵与通信延迟叠加 |
| 分布式共形失配 | 异步/时钟偏差破坏交换性，覆盖率低于 $1-\delta$ | 滑动窗局部重校准、时间戳对齐、保守 $\delta$ 余量 | 非平稳分布与拜占庭校准污染 |
| 语音群体授权歧义 | 多人/多机环境下确认归属与法定人数延迟 | 来源认证 + 本地场景复核 + 急停旁路 + 最低法定人数 | 紧急场景下授权延迟或误拒 |

**当前方案最大风险**：群体协同会把单机错误放大为系统性共模失效——若重复场景（长走廊、仓库货架）中产生「语义一致但几何错误」的互回环，或拜占庭比例/网络连通性突破假设，所有机器人可能「意见一致地错」，导致共享地图整体漂移与群体碰撞；因此必须把「几何内点率 + 语义签名 + 多机交叉验证」作为回环硬门槛，并保留可证明的本地 SLAM-ROBUST 与安全停止底线。
<!-- ARTIFACT:END -->
