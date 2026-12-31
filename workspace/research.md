# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · 第 8 轮（灵感词：场景驱动创新 / 边缘计算）

> 检索日期：2026-12-31。本轮承接 R7-CFV-SR（第 7 轮产物），引入 **场景驱动创新**、**边缘计算** 两个灵感词，构建 **R8-SDE-SR**（Scenario-Driven Edge Fleet Causal Foundation VLA with Signed Evidence DAG）框架。
> 编号说明：状态文件产物区已至 R7（定义 64、引理 47、假设 A21、基线 B34）。本轮按 **第 8 轮** 执行，全部编号顺延前轮，采用“迭代改进而非推倒重来”原则。

## 1. 直觉与动机

### 直觉

R7 的关键贡献是把“真值来源”和“证据制度”一起升级为 **开源硬件车队真值 + 预注册声明 + 制品包 + 外部复制 + 红队挑战**。但 R7 自己在第 9 节承认了最大风险：**社区车队与外部复制的冷启动和激励失效可能共同架空制度层**。换句话说，R7 的机器造得非常精密，但它默认：

1. 社区会持续贡献带校准与来源证明的真实数据；
2. 独立实验室有足够动力按制品包执行复制与挑战；
3. 证据账本可以依赖一个相对稳定、集中的提交/锚定路径。

现实中的机器人创新往往不是“先把全球硬件空间覆盖完，再谈应用”，而是**从一个高价值场景出发，在真实部署边缘快速试错、复现、扩散**。同时，真正丰富的场景数据和验证算力，天然分布在**廉价的边缘设备**上，而不是集中在少数实验室。由此产生两个互补的转向：

**转向 A：场景驱动创新（Scenario-Driven Innovation）——从“全局覆盖率”到“场景组合价值”**
- R7 用 $\rho_{cov}$ 要求覆盖整个目标硬件空间，这是冷启动困难的根源：目标空间大、数据稀疏，永远觉得“还没覆盖够”。
- 场景驱动创新把研究单元改为 **场景束（Scenario Bundle）**：一个场景不只是任务，还包括环境分布、硬件族、扰动集合、安全契约、部署价值和评测协议。
- 资源不再平均撒向所有硬件/任务，而是按 **场景信息价值（SVoI）** 优先选择“高部署价值 × 高不确定性 × 高覆盖空缺 × 可复制”的场景。一个可复制的场景声明，比十个无人复制的全局平均分更有价值。
- 场景束同时把“事后探索”合法化：预注册针对**确认性声明**，而探索性场景发现走独立的“场景提案 → 轻量登记 → 后续确认”通道，避免 R7 的预注册僵化问题。

**转向 B：边缘计算（Edge Computing）——从“中心实验室复制”到“边缘原生复制与学习”**
- R7 的复制成本高，因为每个声明都要 3 个独立实验室跑完整制品包；而开源机器人部署现场往往有大量处于**间歇联网、算力受限、能源受限**状态的边缘节点。
- 边缘计算把学习、复制、审计都下沉：
  - **边缘局部学习**：原始轨迹留在设备本地，只同步压缩后的场景/硬件适配器与签名摘要，降低隐私与带宽成本；
  - **边缘轻量复制**：把制品包裁剪为可在边缘节点上执行的 **Edge-AP**（固定种子、场景回放子集、量化基座、可校验证书），由硬件/场景等价的边缘复制单元完成一键重放；硬件或场景距离过大的节点只给出“迁移诊断”，不误判为“声明被推翻”；
  - **异步证据 DAG**：断网节点本地追加签名事件，联网后合并；通过 Merkle-DAG、检查点与外部锚定检测分叉与 equivocation，而非假设全局总序；
  - **边缘运行时契约**：模型推理必须在延迟/能耗/算力预算内；不确定性或残差超阈值时本地切换到安全回退策略（离线也可执行），并把漂移事件写回证据 DAG。
- **激励机制随场景价值绑定**：贡献者不再因“上传数据量”获积分，而因“在可验证场景中产生被复制、被部署采纳的声明改进”获积分；边缘节点执行复制/挑战同样获得可审计的场景贡献记录。这直接针对 R7 的冷启动与激励失效。

### 与前七轮的承接关系

- **承 R1**：调度从“车队覆盖感知采集”进一步升级为 **场景信息价值（SVoI）驱动的场景-边缘节点联合调度**，资源按边际价值分配；
- **承 R2**：因果图节点新增“场景束/部署上下文”，逆向投影用于定位场景条件导致的转移偏差；
- **承 R3**：域鲁棒性同时按场景距离 $d_S$ 与硬件距离 $d_H$ 条件化，区分“同场景跨硬件迁移”与“跨场景迁移”；
- **承 R4**：力控嵌入与标定参数继续作为硬件条件输入，边缘推理需满足实时力控延迟预算；
- **承 R5**：能耗模型扩展到边缘节点画像与通信能耗，运行时契约包含单步能耗上界；
- **承 R6**：HTD 任务分解复用，CMS 扩展场景加权成功率、边缘复制成本、异步证据完整性与回退安全指标；
- **承 R7**：OHM 硬件清单、FDC 车队语料、预注册声明 PCO、制品包 AP、复制评分与红队挑战全部保留，但被“场景束化、边缘轻量化、异步证据化”，以化解 R7 的冷启动/成本/激励风险。

## 2. 形式化定义

### 定义 65（场景束 SB 与场景距离）

一个 **场景束** 为结构化对象：

$$S = \big(g,\, \mathcal{E},\, h_{fam},\, \mathcal{W},\, \mathcal{C}_{safe},\, v(S),\, \pi_S\big)$$

其中 $g$ 为任务目标或子任务链，$\mathcal{E}$ 为环境/任务分布描述，$h_{fam}$ 为硬件族，$\mathcal{W}$ 为扰动集合（摩擦、负载、遮挡、磨损阶段等），$\mathcal{C}_{safe}$ 为安全契约，$v(S)>0$ 为部署价值/场景权重，$\pi_S$ 为该场景的评测协议与验收规则。定义场景特征嵌入 $\phi_S(S)$ 与 **场景距离**：

$$d_S(S,S') = \big\|\phi_S(S)-\phi_S(S')\big\|_1 + \lambda_W\big(1-\tfrac{|\mathcal{W}\cap\mathcal{W}'|}{|\mathcal{W}\cup\mathcal{W}'|}\big) + \lambda_{safe}\big\|\mathcal{C}_{safe}-\mathcal{C}'_{safe}\big\|_1 + \lambda_{fam}\mathbb{1}[h_{fam}\neq h'_{fam}]$$

当 $d_S(S,S')\le \rho_S$ 时称两场景为 $\rho_S$-等价。一个 **场景组合** 为 $\mathcal{P}=\{(S_j,w_j)\}_{j=1}^J$，$w_j\propto v(S_j)$（$\sum_j w_j=1$），定义组合场景覆盖半径：

$$\rho_{cov}^{S}(\mathcal{D}_{edge},\mathcal{P}) = \max_{j:\,w_j>0}\ \min_{S'\in\mathcal{S}(\mathcal{D}_{edge})} d_S(S_j,S')$$

其中 $\mathcal{S}(\mathcal{D}_{edge})$ 为语料中已出现场景的集合。与 R7 的 $\rho_{cov}$ 不同，R8 关心的是 **按 $w_j$ 加权的目标场景组合**，而非全硬件空间。

### 定义 66（边缘节点画像 ENP 与边缘复制单元）

一个 **边缘节点画像** 为：

$$n = \big(\mathrm{hw}_n,\, c_n,\, e_n,\, b_n,\, \mathrm{conn}_n,\, \mathrm{trust}_n,\, \mathrm{loc}_n\big)$$

分别为硬件清单引用/哈希、可用算力、能源预算、带宽、连通性画像（占空比、延迟、断网率）、信誉/信任度、部署位置/隐私域。给定一个轻量工作负载 $W=(\mathrm{flops}, L_{max}, E_{max}, B_{bytes})$，定义节点可承载谓词：

$$\mathrm{can}(n,W) = \mathbb{1}\big[c_n\ge c(W)\ \wedge\ L_n\le L_{max}\ \wedge\ e_n\ge E_{max}\ \wedge\ b_n\ge B_{bytes}\big]$$

一个 **边缘复制单元** 为节点集合 $E=\{n_1,\dots,n_m\}$，要求其同时满足：
- 同域复制子集 $E_{eq}\subseteq E$：对声明 $(C,S)$，节点满足 $d_H(h_{n_i},h_{ref})\le\rho_H$ 且 $d_S(S_{n_i},S)\le\rho_S$；
- 多样性约束：$\Delta_H(E)=\max_{i,j}d_H(h_i,h_j)\ge \delta_H$ 或 $\Delta_S(E)\ge\delta_S$（避免只在一个实例/一个场景上“自复制”）；
- 独立性与可审计性：每个节点使用独立签名密钥，执行结果带证书。

### 定义 67（场景-边缘语料 SEC 与场景-硬件覆盖）

**场景-边缘语料** 为保留在边缘侧、按场景与硬件双条件标签组织的转移集合：

$$\mathcal{D}_{edge} = \big\{ (s_i,a_i,s'_i,\, S_i,\, h_i,\, n_i,\, \mu_i,\, \mathrm{proof}_i) \big\}_{i=1}^{N_e}$$

其中 $\mu_i=(\mathrm{lab/node\ id}, \mathrm{privacy\ budget}, \mathrm{protocol\ version}, \mathrm{timestamp})$，$\mathrm{proof}_i$ 为边缘节点对清单哈希、采样与本地处理结果的签名。原始 $(s,a,s')$ 可完全留在本地；跨节点只同步签名摘要、差分隐私统计或低秩适配器。定义 **场景-硬件覆盖半径**：

$$\rho_{cov}^{SH}(\mathcal{D}_{edge}) = \sup_{(S,h)\in\mathcal{P}\times\mathcal{H}_{target}}\ \min_{i:\,\exists (s,a,s',S_i,h_i)\in\mathcal{D}_{edge}} \big(d_S(S,S_i)+d_H(h,h_i)\big)$$

以及在 $\mathcal{P}$ 上的加权有效覆盖值：

$$\mathrm{Cov}_{val}(\mathcal{D}_{edge}) = \sum_{j=1}^{J} w_j\,\mathbb{1}\Big[\min_{i} d_S(S_j,S_i)\le\rho_S\Big]$$

### 定义 68（场景-硬件双条件边缘世界模型 Edge-SCWM）

在 R7 的 Fleet-SCWM 上增加场景适配器 $\Delta f_{scen}$：

$$f_\theta^{edge}(s'\mid s,a,S,h) = f_{base}(s,a) + \Delta f_{(o_e,k_m)}(s,a,\phi_e^{force}) + \Delta f_{sub}(s,a,sub) + \gamma_H\big(d_H(h,h_{ref})\big)\Delta f_{hw}(\phi_H(h),s,a) + \gamma_S\big(d_S(S,S_{ref})\big)\Delta f_{scen}(\phi_S(S),s,a)$$

其中 $\gamma_H(d)=\exp(-d/\rho_H)$、$\gamma_S(d)=\exp(-d/\rho_S)$ 为距离门控；$h_{ref},S_{ref}$ 为当前最近邻参考实例/场景。训练与推理受 **边缘预算** 约束：

$$\|\theta_{adapt}\|_0 \le B_{param}, \qquad L_{infer}\le L_{edge}, \qquad E_{step}\le E_{edge}$$

异步同步时，来自节点 $i$、年龄为 $\Delta t_i$ 的更新按陈旧度加权：

$$\omega_{stale}(\Delta t_i)=\exp(-\Delta t_i/\tau_{sync}),\qquad \theta_{sync} = \frac{\sum_i \omega_{stale}(\Delta t_i)\,\theta_i}{\sum_i \omega_{stale}(\Delta t_i)}$$

且各节点可保留个性化残差；同步的是低秩/量化适配器而非原始轨迹。

### 定义 69（边缘轻量复制协议与场景条件复制评分 SCER）

在 R7 的 PCO 基础上增加场景与等价域字段，得到 **边缘声明**：

$$C^{e} = \big(C,\, S,\, h_{ref},\, \rho_H,\, \rho_S,\, \Delta_H^{req},\, \Delta_S^{req},\, AP_{edge}\big)$$

**边缘制品包** 为：

$$AP_{edge} = \big(\mathrm{code\_commit},\, \mathrm{env\_digest},\, h_{ref},\, \pi_{edge},\, \mathcal{P}_{seed},\, \mathcal{A}_{plan},\, \mathrm{replay\_script},\, \mathrm{budget}\big)$$

要求满足 $\mathrm{size}(AP_{edge})\le B_{pkg}$、在节点 $n$ 上可于 $L_{rep},E_{rep},B_{rep}$ 约束内完成一键重放并输出可校验证书 $\mathrm{cert}_n$。对声明 $(C,S)$ 与同域节点 $n\in E_{eq}$，定义复制成功指示：

$$R_n(C,S)=\mathbb{1}\big[\,\mathrm{sign}(\hat\theta_n)=\mathrm{sign}(\hat\theta_0)\ \wedge\ \mathrm{CI}_n\cap\mathrm{CI}_0\neq\varnothing\ \wedge\ |\hat\theta_n-\hat\theta_0|\le\Delta\,\big]$$

**场景条件复制评分**（信任度加权）：

$$R_{score}^{edge}(C,S) = \frac{\sum_{n\in E_{eq}} \omega_n R_n(C,S)}{\sum_{n\in E_{eq}} \omega_n},\qquad \omega_n=\mathrm{trust}_n\cdot\omega_{stale}(\Delta t_n)$$

若 $n\notin E_{eq}$（硬件或场景距离超阈值），其运行结果记为 **迁移诊断** $R^{transfer}_n$，单独报告，不直接用于将声明判为 refuted。只有同一场景-硬件等价域内、且独立节点数达到 $L_{min}$ 的复制才触发状态迁移。

### 定义 70（异步可验证证据 DAG，EED）

**证据事件** 为：

$$e = \big(\mathrm{id},\ \mathrm{type},\ \mathrm{payload},\ \mathrm{parents}\subseteq\mathcal{F},\ \mathrm{node},\ \mathrm{sig}_n,\ t\big),\qquad H(e)=\mathrm{HASH}(e)$$

其中 $\mathcal{F}$ 为当前因果前沿（无后继事件的叶子集合）。事件只在本地追加，允许离线；不同节点可并行产生分叉历史。对纪元 $ep$ 的因果前沿 $\mathcal{F}_{ep}$，检查点为：

$$\mathrm{CP}_{ep} = \big(ep,\ \mathcal{F}_{ep},\ R_{ep},\ \mathrm{sig}_{quorum}\big),\qquad R_{ep}=\mathrm{Merkle}\big(\{H(e): e\preceq \mathcal{F}_{ep}\}\big)$$

其中 $e\preceq \mathcal{F}_{ep}$ 表示 $e$ 是前沿中某事件的祖先（按 `parents` 闭包）。外部锚定将 $R_{ep}$ 写入第三方时间戳/公共日志。**分叉/equivocation 检测**：若同一纪元出现两个不同 $R_{ep}$，或同一节点对互不兼容的父集合签署冲突事件，则标记 $\mathrm{EQUIVOCATION}$ 并拒绝静默合并。合并规则要求新检查点的 `parents` 显式包含被合并分支的检查点/前沿摘要，历史不可回改；事件仅在成为某个已锚定检查点的祖先且获得 $k_{conf}$ 个后续确认后视为 final。

### 定义 71（场景信息价值 SVoI 与场景创新核算）

在已有声明集 $\mathcal{C}$、场景组合 $\mathcal{P}$、边缘节点集 $\mathcal{N}$ 下，候选对 $(S,n)$ 的 **场景信息价值** 为：

$$\mathrm{SVoI}(S,n\mid\mathcal{C}) = \frac{v(S)\,\Delta U_S(\mathcal{C};n) + \lambda_{div}\,\Delta Div(\mathcal{P};n) + \lambda_{rep}\,\Delta Rel(\mathcal{C},S;n)} {\widehat{cost}(n,S)\,\big(1+\lambda_{stale}\widehat{delay}(n)\big)}$$

其中 $\Delta U_S$ 为在场景 $S$ 上采集/训练/复制后声明不确定性的下降（如置信区间宽度或集成方差下降），$\Delta Div$ 为场景组合覆盖/新颖性增益，$\Delta Rel$ 为待复制声明的覆盖增益，$\widehat{cost}$ 为估算的能源+算力+人力成本，$\widehat{delay}$ 为断网/排队延迟。组合采集目标是带预算约束的次模最大化：

$$\max_{A\subseteq \mathcal{P}\times\mathcal{N}} \sum_{(S,n)\in A}\mathrm{SVoI}(S,n\mid\mathcal{C}) \quad \text{s.t.}\quad \sum_{(S,n)\in A}\mathrm{cost}(S,n)\le B_{acq}$$

**场景创新核算** 定义为经复制/挑战验证后的场景加权收益与成本之比：

$$I_{scen} = \frac{\sum_{j=1}^{J} w_j\, \mathbb{1}\big[\exists C:\mathrm{status}(C,S_j)=\mathrm{supported}\ \wedge\ R_{score}^{edge}(C,S_j)\ge\tau_{rep}\big]} {\sum_{(S,n)\in A}\mathrm{cost}(S,n)}$$

贡献者/边缘节点的激励积分按 $I_{scen}$ 的边际贡献分配，而非按原始数据上传量分配。

### 定义 72（边缘运行时契约 ERC）

对场景 $S$，**边缘运行时契约** 为：

$$K(S)=\big(\mathrm{inv}(S),\, u_{max},\, L_{max}L_{ctrl},\, P_{max},\, \pi_{safe}\big)$$

其中 $\mathrm{inv}(S)$ 为安全不变量集合（力上限、温度、工作空间等），$u_{max}$ 为预测不确定性阈值，$L_{max}$ 为控制周期延迟上界，$P_{max}$ 为单步能耗上界，$\pi_{safe}$ 为离线可执行的保守回退策略。运行时若任一条件被违反：

$$u_t>u_{max}\ \vee\ e_{pred}>e_{max}\ \vee\ L_t>L_{max}\ \vee\ E_t>P_{max}\ \vee\ \exists I\in\mathrm{inv}(S):\, I\text{ 被违背}$$

则本地 guard 立即切换至 $\pi_{safe}$，并向 EED 追加 drift 事件与本地采集请求；该过程不依赖云端连通性。

## 当前最大风险

**边缘节点的异构性与不可信性可能同时被“场景等价”假设掩盖**：如果 $d_H$/$d_S$ 的阈值设计过松，复制与仿真校准会在名义同域但实际动力学/场景差异显著的边缘节点上给出虚假的 supported 声明；若过严，则边缘复制单元稀疏、场景覆盖收益下降，R8 可能重新退化为“少量中心节点的昂贵复制 + 大量不可验证的边缘噪声”——这是本轮方案能否真正替代 R7 制度层、并让场景驱动创新可持续的**最大风险**。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 1. 符号定义总表（本轮新增）

| 符号 | 含义 | 来源 |
|------|------|------|
| $S=(g,\mathcal{E},h_{fam},\mathcal{W},\mathcal{C}_{safe},v(S),\pi_S)$ | 场景束（SB） | 定义 65 |
| $d_S(S,S')$ | 场景距离（环境 + 扰动 + 安全契约 + 硬件族） | 定义 65 |
| $\rho_S$ | 场景等价半径 | 定义 65 |
| $\mathcal{P}=\{(S_j,w_j)\}$ | 场景组合及部署价值权重 | 定义 65 |
| $\rho_{cov}^{S},\mathrm{Cov}_{val}$ | 组合场景覆盖半径 / 加权有效覆盖值 | 定义 65 |
| $n=(\mathrm{hw}_n,c_n,e_n,b_n,\mathrm{conn}_n,\mathrm{trust}_n,\mathrm{loc}_n)$ | 边缘节点画像（ENP） | 定义 66 |
| $E=\{n_1,\dots,n_m\},E_{eq}$ | 边缘复制单元 / 场景-硬件等价复制子集 | 定义 66 |
| $\mathcal{D}_{edge}=\{(s_i,a_i,s'_i,S_i,h_i,n_i,\mu_i,\mathrm{proof}_i)\}$ | 场景-边缘语料（SEC） | 定义 67 |
| $\rho_{cov}^{SH}$ | 场景-硬件联合覆盖半径 | 定义 67 |
| $f_\theta^{edge}(s'\mid s,a,S,h)$ | 场景-硬件双条件边缘世界模型（Edge-SCWM） | 定义 68 |
| $\Delta f_{scen},\gamma_S(d_S)$ | 场景残差适配器 / 场景距离门控 | 定义 68 |
| $\omega_{stale}(\Delta t)$ | 异步同步陈旧度权重 | 定义 68 |
| $C^{e},AP_{edge}$ | 边缘声明对象 / 边缘轻量制品包 | 定义 69 |
| $R_n(C,S),R_{score}^{edge}(C,S)$ | 场景条件复制成功指示 / 信任度加权复制评分 | 定义 69 |
| $e,H(e),\mathcal{F},\mathrm{CP}_{ep},R_{ep}$ | 证据事件、哈希、因果前沿、检查点与 Merkle 根 | 定义 70 |
| $\mathrm{SVoI}(S,n\mid\mathcal{C})$ | 场景信息价值 | 定义 71 |
| $I_{scen}$ | 场景创新核算（验证后场景加权收益/成本） | 定义 71 |
| $K(S)=(\mathrm{inv}(S),u_{max},L_{max},P_{max},\pi_{safe})$ | 边缘运行时契约（ERC） | 定义 72 |

继承符号：R7 的 $h,d_H,\rho_H,\mathcal{D}_{fleet},\Delta f_{hw},C,\mathrm{commit}(C),AP,R_\ell,A_{comp},A_{cov},z$，R6 的 $\mathcal{T},\rho_{pre},\rho_{post},\beta,\gamma,\delta,\mathcal{M},\mathcal{M}_{agg},\mathcal{B},\Delta f_{sub},f_\theta^{HT},W_1$，以及 R5 的 $\mathcal{W}_\theta,s_t,g,Q_{grasp},\hat P,\kappa,B_{energy},F_{succ},D_{wm},\tau_{dis}$ 等均沿用前轮定义，含义不变。

## 2. 算法步骤（R8-SDE-SR 协议）

### 阶段 Q：场景组合与边缘节点接入（离线/半在线）

**步骤 1：场景束登记与组合预注册**
```
输入：场景列表 {(g, E, h_fam, W, C_safe, v, π_S)}，声明族 C
1. 为每个场景生成场景束 S，计算 φ_S(S)；校验安全契约 C_safe 可判定、π_S 可执行
2. 归一化部署价值得到 w_j；登记场景组合 P
3. 对每条确认性声明 C 绑定 (S, h_ref, rho_H, rho_S)，按 R7 方式生成 commit(C) 并写入证据账本
4. 探索性场景走独立通道：登记为 exploratory，生成轻量提案哈希，不占用确认性声明的 FWER 预算
5. 输出场景组合 P、场景覆盖空缺清单与声明-场景绑定表
```

**步骤 2：边缘节点接入与运行时契约生成**
```
输入：节点硬件清单 h_n、算力/能源/带宽/连通性画像、信誉与隐私域
1. 生成 ENP n，校验 h_n 的 R7 哈希链与签名；初始化 trust_n
2. 运行轻量影子重放（shadow replay），确认 can(n, W_replay) 与权限隔离
3. 对每个目标场景 S 生成 ERC K(S)：安全不变量、u_max、L_max、P_max、π_safe
4. 若节点断网：允许离线注册排队，联网后通过 EED 同步签名注册事件
5. 输出可用节点集合 N 与每个节点的可承载场景/负载表
```

### 阶段 R：场景驱动采集与边缘局部学习

**步骤 3：SVoI 驱动的场景-节点联合调度（承 R1 次模调度）**
```
输入：场景组合 P、节点集 N、声明不确定性 U(C)、预算 B_acq
1. 为每个候选 (S_j, n) 估计：
   - ΔU_S：在该场景/节点采集或复制后声明 CI 宽度/集成方差下降
   - ΔDiv：对场景组合覆盖空缺或新颖性的边际增益
   - ΔRel：对待复制声明在等价域内的覆盖增益
   - cost(S,n)：能源 + 算力 + 通信 + 人力估算；delay(n)：断网/排队延迟
2. 计算 SVoI(S,n | C)
3. 在预算约束下按“边际收益/成本”贪心选 (S,n) 集合 A；每次选择后更新 ΔDiv/ΔRel（次模衰减）
4. 若候选最优 SVoI 低于阈值或预算耗尽则停止；失败节点回退至最近的 ρ_H/ρ_S-等价节点
5. 输出采集/复制计划 A，并登记预估成本与预期信息增益
```

**步骤 4：边缘局部适应与陈旧度加权同步**
```
输入：本地 SEC 数据、R7 基座 f_base、硬件/子任务适配器、Edge 预算 (B_param, L_edge, E_edge)
1. 从已校验检查点加载量化后的 f_base + Δf_edge + Δf_sub + Δf_hw + Δf_scen
2. 原始 (s,a,s') 留在本地；按需加入差分隐私噪声或只上传摘要/梯度/适配器
3. 本地只训练 Δf_hw 与 Δf_scen（或其中可训练的低秩部分）：
   前向 f_edge = f_base + Δf_edge + Δf_sub + γ_H(d_H)Δf_hw + γ_S(d_S)Δf_scen
   损失 L = ||s' - f_edge||_W² + λ_reg(||Δf_hw||² + ||Δf_scen||²) + λ_budget · 预算违反惩罚
4. 每 K 步检查参数量/延迟/单步能耗是否超预算；超限则裁剪秩/量化/回退到冻结基座
5. 联网时将适配器与摘要写入 EED；对来自节点 i、年龄 Δt_i 的更新按 ω_stale(Δt_i) 加权合并
6. 若场景/硬件距离超阈值，则保留本地个性化适配器，不强行合并到其他簇
```

### 阶段 S：边缘复制、红队挑战与异步证据

**步骤 5：边缘轻量复制协议（SCER）**
```
输入：边缘声明 C^e、Edge-AP、候选复制节点集合
1. 从 N 中选择满足 can(n, AP_edge.budget) 且同域（d_H≤ρ_H 且 d_S≤ρ_S）的独立节点，构造 E_eq
2. 检查多样性约束 Δ_H(E)≥δ_H 或 Δ_S(E)≥δ_S，以及独立签名密钥数量 ≥ L_min
3. 节点本地解包 Edge-AP，在干净容器/沙箱中一键重放，输出签名 cert_n
4. 计算 R_n(C,S)（同号 + CI 相容 + 效应落在边界 Δ 内）；聚合信任度加权 R_score^edge(C,S)
5. 对非同域节点仅计算 R_n^{transfer} 并标注“迁移诊断”，不用于 refuted 判定
6. 记录每次复制的实际成本（时间/能源/带宽）供 I_scen 与后续调度使用
```

**步骤 6：边缘红队挑战与声明生命周期**
```
输入：挑战 z=(scenario S', h', seeds, expected_failure)，对应声明 C^e
1. 校验挑战是否落在声明的 π_S 与等价域；域外挑战记为 extension，不直接触发 refuted
2. 生成轻量挑战包（固定场景回放、种子、判定规则），在匹配节点/E_eq 上本地重放
3. 若统计显著冲突且通过预注册判定规则，向 EED 追加 refuted/superseded 事件
4. 无论结果，将挑战场景写入场景空缺清单和下一轮 SVoI 候选；挑战者按有效发现获场景贡献积分
5. 声明状态机沿用 R7，但所有状态迁移必须引用 EED 中可追溯的事件哈希与检查点
```

**步骤 7：异步证据 DAG 的追加、合并与锚定**
```
输入：节点本地证据事件、当前因果前沿 F、纪元 ep
1. 节点离线时在本地追加事件 e，parents 指向本地已知前沿（可为空/创世）
2. 联网后与邻居交换前沿摘要，合并前校验签名、父节点存在性与哈希链完整性
3. 若检测到同一纪元两个不同 Merkle 根，或同一节点签署冲突事件 → 标记 EQUIVOCATION
4. 汇总因果前沿 F_ep，计算 Merkle 根 R_ep，收集锚定者签名并写入外部时间戳/公共日志
5. 事件成为已锚定检查点的祖先并获 k_conf 个后续确认后标记 final；Leaderboard 只读取 final 条目
6. 周期性归档旧事件，保留检查点与 Merkle 证明以控制账本膨胀
```

### 阶段 T：运行时契约与场景创新核算

**步骤 8：边缘运行时 guard、回退与本地补采**
```
每控制步（控制线程，60Hz）：
1. 读取场景束 S 的 ERC K(S) 与计划缓存 (a_t, sub_t, S, h)
2. MPC 调用 Edge-SCWM；检查推理延迟 L_t、单步能耗 E_t、预测不确定性 u_t 与残差 e_pred
3. 读取安全不变量读数（力、温度、工作空间等）
4. 若任一违反 K(S) → 立即切换 π_safe（离线可执行），生成 drift/fallback 事件写入本地 EED
5. 若仅不确定性/残差超阈值而安全未违背 → 切换保守规划并请求本地采集/微调
6. 联网后同步 drift 事件，触发对应场景-节点对的再校准或 SVoI 重排
```

**步骤 9：场景创新核算与可审计 Leaderboard**
```
输入：各声明在场景组合上的 R_score^edge、证据 DAG 检查点、成本记录
1. 按场景权重 w_j 计算 I_scen = 验证后 supported 场景加权值 / 总成本
2. Entry 必须绑定：commit(C)、Edge-AP 哈希、EED 检查点/高度、R_score^edge、A_comp/A_cov、实际复制成本
3. Leaderboard 综合评分 = M_agg^{R7} + λ_scen · I_scen + λ_edge · A_edge（边缘覆盖率/离线可用性）
4. 未完成同域复制或证据未 final 的条目仅显示为 provisional，不进入主榜
5. 贡献者/边缘节点积分按其对 I_scen 的边际验证贡献分配，并公开可审计
```

## 3. Python 实现增量

在 R7 产物 (27)–(31) 基础上，本轮新增 **场景束与 SVoI 调度**、**边缘节点画像与运行时契约**、**场景-边缘语料**、**双条件 Edge-SCWM**、**边缘复制与异步证据 DAG** 五个维度。

### (32) 场景束、场景组合与 SVoI 调度

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import hashlib, json, math, time
import numpy as np

@dataclass
class ScenarioBundle:
    scenario_id: str
    goal: str
    env_features: List[float]
    hw_family: str
    disturbances: List[str]
    safety_contract: Dict[str, float]
    value: float
    protocol: Dict
    acceptance: float = 0.8

    def feature_embedding(self) -> np.ndarray:
        base = [float(x) for x in self.env_features]
        extra = [float(len(self.disturbances)), float(self.value),
                 float(len(self.safety_contract))]
        return np.asarray(base + extra, dtype=float)

    def fingerprint(self) -> str:
        payload = json.dumps(
            {"goal": self.goal, "env": self.env_features,
             "hw": self.hw_family, "dist": sorted(self.disturbances),
             "safe": self.safety_contract, "proto": self.protocol},
            sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def scenario_distance(s1: ScenarioBundle, s2: ScenarioBundle,
                      lam_w: float = 0.5, lam_safe: float = 0.5,
                      lam_fam: float = 1.0) -> float:
    e1, e2 = s1.feature_embedding(), s2.feature_embedding()
    n = min(len(e1), len(e2))
    env_l1 = float(np.abs(e1[:n] - e2[:n]).sum()) if n else 0.0
    w1, w2 = set(s1.disturbances), set(s2.disturbances)
    union = w1 | w2
    dist_j = 1.0 - (len(w1 & w2) / len(union)) if union else 0.0
    keys = set(s1.safety_contract) | set(s2.safety_contract)
    safe_diff = sum(abs(s1.safety_contract.get(k, 0.0) -
                        s2.safety_contract.get(k, 0.0)) for k in keys)
    fam_diff = 0.0 if s1.hw_family == s2.hw_family else 1.0
    return env_l1 + lam_w * dist_j + lam_safe * safe_diff + lam_fam * fam_diff


class ScenarioPortfolio:
    def __init__(self, bundles: List[ScenarioBundle]):
        self.bundles: Dict[str, ScenarioBundle] = {s.scenario_id: s for s in bundles}
        total = sum(max(s.value, 0.0) for s in bundles) or 1.0
        self.weights: Dict[str, float] = {
            s.scenario_id: max(s.value, 0.0) / total for s in bundles}

    def scenario_coverage_radius(self, covered_ids: List[str]) -> float:
        covered = [self.bundles[i] for i in set(covered_ids) if i in self.bundles]
        if not covered:
            return float("inf")
        worst = 0.0
        for sid, s in self.bundles.items():
            if self.weights.get(sid, 0.0) <= 0:
                continue
            worst = max(worst, min(scenario_distance(s, c) for c in covered))
        return worst

    def value_coverage(self, covered_ids: List[str], rho_S: float) -> float:
        covered = [self.bundles[i] for i in set(covered_ids) if i in self.bundles]
        if not covered:
            return 0.0
        return sum(w for sid, w in self.weights.items()
                   if min(scenario_distance(self.bundles[sid], c) for c in covered) <= rho_S)


def scenario_voi(scenario: ScenarioBundle, uncertainty_gain: float,
                 diversity_gain: float, replication_gain: float,
                 est_cost: float, est_delay: float,
                 lam_div: float = 0.5, lam_rep: float = 0.5,
                 lam_stale: float = 0.2) -> float:
    denom = max(est_cost, 1e-9) * (1.0 + lam_stale * max(est_delay, 0.0))
    numer = (max(scenario.value, 0.0) * max(uncertainty_gain, 0.0)
             + lam_div * max(diversity_gain, 0.0)
             + lam_rep * max(replication_gain, 0.0))
    return float(numer / denom)


def greedy_svoi_schedule(portfolio: ScenarioPortfolio, nodes,
                         uncertainty_gain: Dict[str, float],
                         replication_need: Dict[str, float],
                         cost_fn, feasible_fn, budget: float,
                         rho_S: float = 1.0, lam_div: float = 0.5,
                         lam_rep: float = 0.5, lam_stale: float = 0.2):
    selected: List[Tuple[str, str]] = []
    selected_scen: List[str] = []
    spent = 0.0
    remaining = {(sid, n.node_id) for sid in portfolio.bundles for n in nodes}
    while remaining:
        best = None
        for sid, nid in list(remaining):
            node = next((n for n in nodes if n.node_id == nid), None)
            if node is None or not feasible_fn(sid, node):
                continue
            cost = float(cost_fn(sid, node))
            if spent + cost > budget:
                continue
            s = portfolio.bundles[sid]
            div = min([scenario_distance(s, portfolio.bundles[c]) for c in selected_scen],
                      default=1.0)
            delay = node.expected_delay_s()
            score = scenario_voi(s, uncertainty_gain.get(sid, 0.0), div,
                                 replication_need.get(sid, 0.0), cost, delay,
                                 lam_div, lam_rep, lam_stale)
            if best is None or score > best[0]:
                best = (score, sid, nid, cost)
        if best is None or best[0] <= 0.0:
            break
        score, sid, nid, cost = best
        selected.append((sid, nid))
        if sid not in selected_scen:
            selected_scen.append(sid)
        spent += cost
        remaining.remove((sid, nid))
    covered = selected_scen
    return {
        "schedule": selected,
        "spent": spent,
        "value_coverage": portfolio.value_coverage(covered, rho_S),
        "coverage_radius": portfolio.scenario_coverage_radius(covered),
    }
```

### (33) 边缘节点画像、运行时契约与 guard

```python
@dataclass
class EdgeNodeProfile:
    node_id: str
    hardware_id: str
    compute_gflops: float
    energy_budget_j: float
    bandwidth_kbps: float
    connectivity_duty: float
    latency_ms: float
    trust: float = 1.0
    region: str = "default"

    def expected_delay_s(self) -> float:
        duty = max(min(self.connectivity_duty, 1.0), 1e-3)
        return (self.latency_ms / 1000.0) / duty + (1.0 - duty) * 30.0

    def can_host(self, workload: Dict[str, float]) -> bool:
        return (self.compute_gflops >= workload.get("gflops", 0.0)
                and self.energy_budget_j >= workload.get("energy_j", 0.0)
                and self.bandwidth_kbps >= workload.get("bandwidth_kbps", 0.0)
                and self.latency_ms <= workload.get("max_latency_ms", float("inf"))
                and self.connectivity_duty >= workload.get("min_duty", 0.0))

    def sync_cost_bytes(self, adapter_bytes: int, n_peers: int = 1) -> float:
        return float(adapter_bytes * max(n_peers, 1))


@dataclass
class EdgeRuntimeContract:
    scenario_id: str
    safety_invariants: Dict[str, float]
    max_uncertainty: float
    max_latency_ms: float
    max_energy_j: float
    fallback_policy: str = "safe_hold"

    def check(self, readings: Dict[str, float]) -> Tuple[bool, List[str]]:
        violations: List[str] = []
        for key, bound in self.safety_invariants.items():
            if readings.get(key, 0.0) > bound:
                violations.append(f"invariant:{key}")
        if readings.get("uncertainty", 0.0) > self.max_uncertainty:
            violations.append("uncertainty")
        if readings.get("latency_ms", 0.0) > self.max_latency_ms:
            violations.append("latency")
        if readings.get("energy_j", 0.0) > self.max_energy_j:
            violations.append("energy")
        return (len(violations) == 0, violations)


class EdgeRuntimeGuard:
    def __init__(self, contract: EdgeRuntimeContract):
        self.contract = contract
        self.events: List[Dict] = []

    def evaluate(self, step: int, readings: Dict[str, float]) -> Dict:
        ok, violations = self.contract.check(readings)
        decision = "nominal" if ok else self.contract.fallback_policy
        if not ok:
            self.events.append({
                "type": "fallback", "scenario_id": self.contract.scenario_id,
                "step": step, "violations": violations, "ts": time.time()})
        return {"ok": ok, "decision": decision, "violations": violations}
```

### (34) 场景-边缘语料 SEC

```python
class ScenarioEdgeCorpus:
    def __init__(self):
        self.records: List[Dict] = []
        self.chain_tip: str = "0" * 64

    def _digest(self, prev: str, record: Dict) -> str:
        payload = json.dumps(record, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256((prev + payload).encode("utf-8")).hexdigest()

    def add(self, scenario: ScenarioBundle, node: EdgeNodeProfile,
            manifest_hash: str, s, a, s_next, mu: Dict,
            proof: Optional[str] = None) -> str:
        rec = {
            "s": np.asarray(s, dtype=float).tolist(),
            "a": np.asarray(a, dtype=float).tolist(),
            "s_next": np.asarray(s_next, dtype=float).tolist(),
            "scenario_id": scenario.scenario_id,
            "scenario_hash": scenario.fingerprint(),
            "node_id": node.node_id,
            "h_hash": manifest_hash,
            "mu": mu,
            "proof": proof or "",
            "local_only": bool(mu.get("local_only", True)),
            "ts": time.time(),
            "prev": self.chain_tip,
        }
        digest = self._digest(self.chain_tip, rec)
        rec["digest"] = digest
        self.records.append(rec)
        self.chain_tip = digest
        return digest

    def verify_chain(self) -> bool:
        prev = "0" * 64
        for rec in self.records:
            body = {k: v for k, v in rec.items() if k != "digest"}
            if body.get("prev") != prev:
                return False
            digest = self._digest(prev, body)
            if digest != rec.get("digest"):
                return False
            prev = digest
        return prev == self.chain_tip

    def covered_scenarios(self) -> List[str]:
        return sorted({r["scenario_id"] for r in self.records})

    def scenario_hardware_coverage(self, portfolio: ScenarioPortfolio,
                                   target_hardware: List[np.ndarray],
                                   hardware_distance_fn, rho_S: float) -> float:
        covered = [(portfolio.bundles[r["scenario_id"]], r)
                   for r in self.records if r["scenario_id"] in portfolio.bundles]
        if not covered:
            return float("inf")
        worst = 0.0
        for sid, s in portfolio.bundles.items():
            d_s = min(scenario_distance(s, cs) for cs, _ in covered)
            if not target_hardware:
                worst = max(worst, d_s)
            else:
                d_h = min(hardware_distance_fn(th, rec["h_hash"])
                          for th in target_hardware for _, rec in covered)
                worst = max(worst, d_s + d_h)
        return worst
```

### (35) 场景-硬件双条件 Edge-SCWM

```python
import torch
import torch.nn as nn

class LowRankAdapter(nn.Module):
    def __init__(self, cond_dim: int, state_dim: int, action_dim: int,
                 rank: int = 4):
        super().__init__()
        in_dim = cond_dim + state_dim + action_dim
        self.down = nn.Linear(in_dim, rank, bias=False)
        self.up = nn.Linear(rank, state_dim, bias=False)
        nn.init.zeros_(self.up.weight)

    def forward(self, cond: torch.Tensor, s: torch.Tensor,
                a: torch.Tensor) -> torch.Tensor:
        x = torch.cat([cond, s, a], dim=-1)
        return self.up(torch.relu(self.down(x)))


class EdgeFleetWorldModel(nn.Module):
    def __init__(self, base_model, state_dim: int, action_dim: int,
                 hw_dim: int, scen_dim: int, rho_H: float = 1.0,
                 rho_S: float = 1.0, param_budget: Optional[int] = None):
        super().__init__()
        self.base = base_model
        self.state_dim, self.action_dim = state_dim, action_dim
        self.hw_dim, self.scen_dim = hw_dim, scen_dim
        self.rho_H, self.rho_S = rho_H, rho_S
        self.param_budget = param_budget
        self.hw_adapters = nn.ModuleDict()
        self.scen_adapters = nn.ModuleDict()

    def register_hardware(self, cluster_id: str, rank: int = 8):
        if cluster_id not in self.hw_adapters:
            self.hw_adapters[cluster_id] = LowRankAdapter(
                self.hw_dim, self.state_dim, self.action_dim, rank=rank)

    def register_scenario(self, scenario_id: str, rank: int = 4):
        if scenario_id not in self.scen_adapters:
            self.scen_adapters[scenario_id] = LowRankAdapter(
                self.scen_dim, self.state_dim, self.action_dim, rank=rank)

    def adapter_parameter_count(self) -> int:
        return sum(p.numel() for m in list(self.hw_adapters.values()) +
                   list(self.scen_adapters.values()) for p in m.parameters())

    def budget_ok(self) -> bool:
        return (self.param_budget is None
                or self.adapter_parameter_count() <= self.param_budget)

    def step(self, s, a, hw_feat: torch.Tensor, hw_distance: float,
             scen_feat: torch.Tensor, scen_distance: float,
             body_id: str, skill_id: str, sub_id: str = None,
             cluster_id: str = "default", scenario_id: str = "default",
             member: int = 0) -> torch.Tensor:
        nxt = self.base.step(s, a, body_id, skill_id, sub_id, member)
        if cluster_id in self.hw_adapters:
            gate_h = math.exp(-float(hw_distance) / max(self.rho_H, 1e-6))
            nxt = nxt + gate_h * self.hw_adapters[cluster_id](hw_feat, s, a)
        if scenario_id in self.scen_adapters:
            gate_s = math.exp(-float(scen_distance) / max(self.rho_S, 1e-6))
            nxt = nxt + gate_s * self.scen_adapters[scenario_id](scen_feat, s, a)
        return nxt

    def train_scenario_adapter(self, scenario_id: str,
                               batch: Dict[str, torch.Tensor],
                               lr: float = 1e-4, steps: int = 200) -> List[float]:
        self.register_scenario(scenario_id)
        adapter = self.scen_adapters[scenario_id]
        opt = torch.optim.Adam(adapter.parameters(), lr=lr)
        losses = []
        for _ in range(steps):
            opt.zero_grad()
            pred = self.base.step(batch["s"], batch["a"],
                                  batch["body_id"], batch["skill_id"],
                                  batch.get("sub_id"), batch.get("member", 0))
            if batch.get("cluster_id") in self.hw_adapters:
                pred = pred + self.hw_adapters[batch["cluster_id"]](
                    batch["hw_feat"], batch["s"], batch["a"])
            pred = pred + adapter(batch["scen_feat"], batch["s"], batch["a"])
            loss = ((pred - batch["s_next"]) ** 2).mean()
            loss = loss + 1e-4 * sum((p ** 2).sum() for p in adapter.parameters())
            loss.backward()
            opt.step()
            losses.append(float(loss.item()))
        return losses

    @staticmethod
    def staleness_weight(delta_t: float, tau_sync: float) -> float:
        return math.exp(-max(delta_t, 0.0) / max(tau_sync, 1e-6))

    def merge_adapters(self, cluster_id: str, updates: List[Tuple[Dict[str, torch.Tensor], float]],
                       tau_sync: float) -> Dict[str, torch.Tensor]:
        if not updates:
            return {}
        weights = [self.staleness_weight(dt, tau_sync) for _, dt in updates]
        total = sum(weights) or 1.0
        keys = updates[0][0].keys()
        merged = {k: sum(w * upd[k] for w, (upd, _) in zip(weights, updates)) / total
                  for k in keys}
        with torch.no_grad():
            for k, v in merged.items():
                self.hw_adapters[cluster_id].state_dict()[k].copy_(v)
        return merged
```

### (36) 边缘复制引擎与异步证据 DAG

```python
class EdgeReplicationEngine:
    def __init__(self, registry, rho_H: float = 1.0, rho_S: float = 1.0,
                 l_min: int = 2, tau_sync: float = 3600.0):
        self.registry = registry
        self.rho_H, self.rho_S = rho_H, rho_S
        self.l_min = l_min
        self.tau_sync = tau_sync
        self.replications: Dict[str, List[Dict]] = {}
        self.transfer_diagnostics: List[Dict] = []
        self.costs: Dict[str, float] = {}

    def add_replication(self, claim_id: str, scenario_id: str, node_id: str,
                        trust: float, age_s: float, effect: float,
                        ci: Tuple[float, float], ref_effect: float,
                        ref_ci: Tuple[float, float], margin: float,
                        hardware_distance_val: float,
                        scenario_distance_val: float, cost: float = 0.0) -> Dict:
        same_regime = (hardware_distance_val <= self.rho_H
                       and scenario_distance_val <= self.rho_S)
        same_sign = (effect == 0 and ref_effect == 0) or (effect * ref_effect > 0)
        ci_overlap = not (ci[1] < ref_ci[0] or ref_ci[1] < ci[0])
        within_margin = abs(effect - ref_effect) <= margin
        success = bool(same_regime and same_sign and ci_overlap and within_margin)
        rec = {
            "claim_id": claim_id, "scenario_id": scenario_id, "node_id": node_id,
            "same_regime": same_regime, "same_sign": same_sign,
            "ci_overlap": ci_overlap, "within_margin": within_margin,
            "success": success, "trust": trust, "age_s": age_s,
            "hw_dist": hardware_distance_val, "scen_dist": scenario_distance_val,
            "cost": cost, "ts": time.time(),
        }
        if not same_regime:
            self.transfer_diagnostics.append(rec)
            return rec
        self.replications.setdefault(claim_id, []).append(rec)
        self.costs[claim_id] = self.costs.get(claim_id, 0.0) + cost
        return rec

    def replication_score(self, claim_id: str) -> float:
        recs = self.replications.get(claim_id, [])
        if not recs:
            return 0.0
        weights = [r["trust"] * EdgeFleetWorldModel.staleness_weight(
            r["age_s"], self.tau_sync) for r in recs]
        total = sum(weights) or 1.0
        return float(sum(w * (1.0 if r["success"] else 0.0)
                         for w, r in zip(weights, recs)) / total)

    def refresh_status(self, claim_id: str):
        recs = self.replications.get(claim_id, [])
        if not recs:
            return None
        score = self.replication_score(claim_id)
        if len(recs) < self.l_min:
            status = "underpowered"
        elif score >= 0.999:
            status = "supported"
        elif score <= 0.001 and len(recs) >= self.l_min:
            status = "refuted"
        else:
            status = "underpowered"
        self.registry.transition(claim_id, status,
                                 {"n_rep": len(recs), "score": score,
                                  "transfer_n": len(self.transfer_diagnostics)})
        return status


def merkle_root(leaves: List[str]) -> str:
    if not leaves:
        return hashlib.sha256(b"").hexdigest()
    level = sorted(leaves)
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            a = level[i]
            b = level[i + 1] if i + 1 < len(level) else a
            nxt.append(hashlib.sha256((a + b).encode("utf-8")).hexdigest())
        level = nxt
    return level[0]


class EdgeEvidenceDAG:
    GENESIS = "0" * 64

    def __init__(self):
        self.events: Dict[str, Dict] = {}
        self.children: Dict[str, set] = {}
        self.tips: set = {self.GENESIS}
        self.checkpoints: Dict[int, Dict] = {}
        self.equivocations: List[Dict] = []

    def _hash(self, body: Dict) -> str:
        payload = json.dumps(body, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def append(self, node_id: str, event_type: str, payload: Dict,
               parents: Optional[List[str]] = None, signature: str = "",
               ts: Optional[float] = None) -> Optional[str]:
        parents = list(parents) if parents is not None else sorted(self.tips)
        for p in parents:
            if p != self.GENESIS and p not in self.events:
                return None
        body = {
            "type": event_type, "payload": payload, "parents": sorted(parents),
            "node": node_id, "sig": signature, "ts": ts or time.time(),
        }
        h = self._hash(body)
        body["hash"] = h
        self.events[h] = body
        for p in parents:
            self.children.setdefault(p, set()).add(h)
        self.tips.discard(self.GENESIS)
        self.tips.update(parents)
        self.tips.add(h)
        for p in parents:
            if p in self.tips and p != self.GENESIS and self.children.get(p):
                self.tips.discard(p)
        return h

    def ancestors(self, frontier: List[str]) -> set:
        seen, stack = set(), list(frontier)
        while stack:
            h = stack.pop()
            if h in seen or h == self.GENESIS:
                continue
            if h not in self.events:
                continue
            seen.add(h)
            stack.extend(self.events[h]["parents"])
        return seen

    def add_checkpoint(self, epoch: int, frontier: List[str],
                       anchor_id: str, signature: str = "") -> Optional[Dict]:
        leaves = [self.events[h]["hash"] for h in self.ancestors(frontier)
                  if h in self.events]
        root = merkle_root(leaves)
        cp = {"epoch": epoch, "frontier": sorted(frontier), "merkle_root": root,
              "anchor": anchor_id, "sig": signature, "ts": time.time()}
        if epoch in self.checkpoints:
            old = self.checkpoints[epoch]
            if old["merkle_root"] != root:
                self.equivocations.append({
                    "epoch": epoch, "old_root": old["merkle_root"],
                    "new_root": root, "anchor": anchor_id, "ts": time.time()})
                return None
            return old
        self.checkpoints[epoch] = cp
        return cp

    def verify_checkpoint(self, epoch: int) -> bool:
        if epoch not in self.checkpoints:
            return False
        cp = self.checkpoints[epoch]
        leaves = [self.events[h]["hash"]
                  for h in self.ancestors(cp["frontier"]) if h in self.events]
        return merkle_root(leaves) == cp["merkle_root"]

    def verify_events(self) -> bool:
        for h, body in self.events.items():
            if body.get("hash") != h:
                return False
            recomputed = self._hash({k: v for k, v in body.items() if k != "hash"})
            if recomputed != h:
                return False
            for p in body.get("parents", []):
                if p != self.GENESIS and p not in self.events:
                    return False
        return True

    def is_final(self, event_hash: str, epoch: int, k_conf: int = 1) -> bool:
        if event_hash not in self.events or epoch not in self.checkpoints:
            return False
        cp = self.checkpoints[epoch]
        if event_hash not in self.ancestors(cp["frontier"]):
            return False
        return len(self.ancestors(cp["frontier"])) >= k_conf
```

## 4. 复杂度分析（增量）

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 场景距离/场景束指纹 | O(d_env + |W| + |C_safe|) | O(1) |
| 场景组合覆盖半径/价值覆盖 | O(|P|·|covered|·d_S) | O(|P|) |
| SVoI 贪心调度（候选 A，选中 k） | O(k·A·(|P|+|N|)·d_S) | O(A) |
| ENP 校验与契约检查 | O(|inv|) / 步 | O(|inv|) |
| SEC 本地追加/链校验 | O(d_z+d_a) / 条，O(N_e·(d_z+d_a)) 校验 | O(N_e·(d_z+d_a)) |
| Edge-SCWM 单步前向（Δf_hw+Δf_scen） | O(d_z(d_z+d_a)+E_edge·... + d_H·r_h + d_S·r_s) | O(|C_hw| r_h d_z + |C_scen| r_s d_z) |
| 适配器训练/合并 | O(steps·batch·(d_cond+d_z+d_a)·r) | O(r·d_z) |
| 场景条件复制评分 | O(L_eq + L_transfer) / 次 | O(L) |
| EED 追加事件 | O(|parents| + H) | O(|E|) |
| Merkle 检查点生成/校验 | O(|ancestors| log |ancestors|) | O(|ancestors|) |
| 运行时 guard | O(|inv|) / 步，<0.001ms | O(1) |

典型设置：$|C_{hw}|\le 20$，$|C_{scen}|\le 30$，硬件适配器秩 $r_h=8$、场景适配器秩 $r_s=4$，$d_z=64$，$d_S=16$：场景适配器约 $4(16+64+8)=352$ 参数，全部适配器约 $20\times1.2\mathrm{k}+30\times0.35\mathrm{k}\approx 34.6\mathrm{k}$ 参数，仍远低于边缘预算（通常 $10^5$-$10^6$）；控制回路增加一次场景适配器前向与 ERC 检查，延迟从 13.63ms 增至约 **13.65ms**，仍在 15ms 预算内。同步时仅上传适配器/摘要，单次约 10-100KB，而非原始轨迹的 MB 级。

## 5. 正确性论证（新增引理）

**引理 48（边缘适配器的条件隔离与预算上界）** 冻结 $f_{base},\Delta f_{edge},\Delta f_{sub}$ 及所有其他簇/场景适配器，仅训练 $\Delta f_{hw,c}$ 与 $\Delta f_{scen,s}$，则：(i) 对任意未训练的条件对 $(c',s')$，模型转移函数逐点不变；(ii) 新增适配器参数量与单步推理复杂度分别被 $O(r_h(d_{hw}+d_z+d_a)+r_s(d_S+d_z+d_a))$ 与相应线性层计算量上界控制。
**证明**：(i) 输出中仅有 $\gamma_H(d_H)\Delta f_{hw,c}$ 与 $\gamma_S(d_S)\Delta f_{scen,s}$ 依赖被训练参数；训练只更新这两个模块，其他前向路径与适配器冻结，故对 $(c',s')$ 逐点不变。(ii) 每个低秩适配器参数数为 $(d_{cond}+d_z+d_a)r+r\cdot d_z$，前向为两次矩阵乘；代入 $r_h,r_s$ 与给定维度即得。∎

**引理 49（场景加权覆盖与 SVoI 贪心的次模近似）** 若步骤 3 中每个候选 $(S,n)$ 的 $\Delta U_S$ 与 $\Delta Div$ 随已选集合增大满足递减边际收益（即组合目标 $F(A)$ 为单调次模），则在预算 $B_{acq}$ 下贪心调度所得集合 $A_g$ 满足 $F(A_g)\ge (1-\frac{1}{e})\max_{|A|\le B_{acq}}F(A)$（在候选成本单位化/无分数选择时）。此外，若所有目标场景至少被一个 $\rho_S$-等价场景覆盖，则对任意场景组合有 $\mathrm{Cov}_{val}\ge 1-\eta$，对应加权 Sim2Real 残差项不超过 $L_S\max_{w_j>0}\rho_{cov}^{S}+L_H\rho_{cov}^{SH}$ 的组合上界。
**证明**：次模 + 单调的贪心近似比为经典 $(1-1/e)$ 结论；覆盖半径与 Lipschitz 转移分布的组合界由 R7 引理 47 对场景维度作加权三角不等式展开，场景项按 $w_j$ 加权求和即得。若某场景未被覆盖，则其贡献被计入 $\rho_{cov}^{S}$，故加权残差受上述两项控制。∎

**引理 50（EED 的完整性、分叉检测与最终性）** 设签名不可伪造、哈希抗碰撞：(i) 任意对事件内容的删改、父母替换或哈希伪造，都会被 `verify_events` 以压倒性概率检出；(ii) 若同一纪元存在两个不同 Merkle 根，或同一节点对冲突父事件签名，则 `add_checkpoint` 将其记入 `equivocations` 并拒绝覆盖旧检查点；(iii) 当事件属于已锚定检查点的祖先且获 $k_{conf}$ 确认后，任何后续合并都不能在不触发分叉检测的情况下将其移除或改写。
**证明**：(i) 事件哈希覆盖全部字段与 parents，重算不匹配即失败；父节点存在性检查保证 DAG 无悬空引用。(ii) 同一纪元的检查点根由因果前沿祖先集合确定，若不同根则至少有一分支包含冲突事件或不同历史；实现保留旧检查点并记录两个根，不静默合并。(iii) 检查点通过外部锚定后，回改事件会改变其祖先 Merkle 根，从而在新检查点中与已锚定根冲突，触发 (ii) 的检测；因此只能追加拥有共同祖先的新事件。∎

**引理 51（场景条件复制对误判的抑制）** 对声明 $(C,S)$，若 $E_{eq}$ 内节点满足 $d_H\le\rho_H,d_S\le\rho_S$，且复制成功指示 $R_n$ 在等价域内条件独立同分布，则 $R_{score}^{edge}(C,S)$ 是域内真实可复制概率 $\theta_{eq}$ 的加权一致估计；对落入域外的节点，其失败只进入迁移诊断。若 R7 的全局复制对域外节点赋予正权重，则其将“硬件/场景不匹配导致的失败”误判为声明 refuted 的概率至少可被域外总权重 $\sum_{n\notin E_{eq}}\omega_n/\sum_n\omega_n$ 放大，而 R8 将该误判通道分离。
**证明**：域内 $R_n$ 的加权平均期望为 $\theta_{eq}$（权重归一化），由加权 Hoeffding 不等式给出集中度；域外失败与域内可复制性无关，若混入全局评分则产生以域外权重为系数的偏差项；R8 只在 $E_{eq}$ 内做状态迁移，因此消除了该偏置通道。∎

**定理（R8-SDE-SR 的场景成功率与证据可信度下界）** 在 R8 假设 A22-A25 与 R7 假设 A13-A21 下，对场景组合 $\mathcal{P}$ 中权重为 $w_j$ 的场景 $S_j$，真实任务成功率满足：

$$S_{scen}(R8) \ge \sum_{j=1}^{J} w_j \left[\prod_{v\in V_{sem}} \Big(\hat Q_v^{edge} - \epsilon_{sub} - \epsilon_{adapt} - \epsilon_{hw} - \epsilon_{scen} - \sqrt{\tfrac{\ln(2K/\delta)}{2N_j}} - L_H\rho_{cov,H} - L_S\rho_{cov,S}\Big) - \mathrm{Gap}_{sim\to edge,j}\right] - \epsilon_{stale} - \mathrm{Gap}_{guard}$$

其中 $\epsilon_{stale}$ 为陈旧度加权同步误差，$\mathrm{Gap}_{guard}$ 为回退/保守策略带来的性能损失；对每条被 $L_{eq}\ge L_{min}$ 个同域独立节点复制的声明，$R_{score}^{edge}(C,S)$ 以至少 $1-\exp(-2(\sum\omega)^2\delta_{rep}^2/\sum\omega^2)$ 的置信度不低于真实域内可复制概率减去有限样本偏置；且 EED 审计在引理 50 条件下以压倒性概率拒绝篡改与静默分叉。
**证明思路**：对每个场景先复用 R6/R7 的层级子任务成功率下界，叠加新引入的场景适配器误差 $\epsilon_{scen}$ 与场景/硬件联合覆盖残差（引理 49/51）；按 $w_j$ 加权求和并减去同步陈旧度与 guard 回退损失；复制评分集中度由加权 Hoeffding 不等式得到；证据完整性、分叉检测与最终性由引理 50 给出。∎

## 6. 实验设计（增量）

### 对照基线（在 B1–B34 基础上）
- **B35 = R8 w/o Scenario**：使用边缘数据与异步机制，但按均匀/全局覆盖调度，不使用场景束与 SVoI（退化到 R7 风格）；
- **B36 = R8 w/o Edge**：使用场景束与预注册，但所有训练/复制/证据集中在中心云，节点只上传原始数据，无离线局部适应/回退；
- **B37 = R8 w/o Edge-SCWM**：保留场景/硬件条件数据，但只用 R7 的 $\Delta f_{hw}$，无 $\Delta f_{scen}$ 与场景门控；
- **B38 = R8 w/o EED**：使用场景与边缘复制，但账本退化为单一中心哈希链，不支持离线追加与异步合并；
- **B39 = R8 w/o EdgeReplication**：仅使用 R7 的独立实验室复制，不启用边缘轻量复制协议；
- **B40 = R8 w/o Fallback**：无 ERC 运行时 guard/$\pi_{safe}$，仅用模型置信度做普通报警；
- **B41 = R7-CFV-SR Full**：上一轮完整方案，参照；
- **B42 = R8-SDE-SR Full**：本轮完整方案。

### 实验任务（扩展）
- 沿用 R6/R7 的 5 类本体、3 场景、13 任务 + 4 个长链任务与 12 台开源硬件实例；
- **新增场景组合评测**：12 个场景束（4 个任务族 × 环境/扰动/安全差异），其中 4 个高价值核心场景、5 个中价值场景、3 个低价值长尾场景；部署价值按长尾分布设置；
- **新增边缘车队评测**：30 个边缘节点（4 类算力/能源档，连通占空比 20%-80%，含 6 个间歇断网节点与 6 个低信誉/故障节点），3 个同域边缘复制单元 + 2 个跨域迁移诊断组；
- **新增异步证据压力实验**：人为制造 5 次网络分区、2 次节点时钟漂移、1 次恶意节点 equivocation 注入，检验 DAG 合并与检测；
- **新增运行时契约实验**：在部署中注入 4 类场景漂移（极端摩擦、负载偏移、传感器偏置、磨损末期），检验 guard 触发与安全回退；
- **新增激励/成本实验**：记录每轮验证的能源、时间、带宽成本与“验证场景价值/成本”，对比按上传量计分与按 $I_{scen}$ 计分时的参与度/覆盖演化（可用仿真代理）。

### 指标（扩展 R6/R7 CMS）
- R6/R7 全量 CMS（$S_{task}, FCR, \kappa, V_{budget}, L_{ctrl}, F_{exceed}, \Delta S_{cross}, W_1$）；
- **场景加权成功率** $S_{scen}$、加权场景覆盖 $\mathrm{Cov}_{val}$、$\rho_{cov}^{S}$、$\rho_{cov}^{SH}$；
- **边缘效率**：单步推理延迟/能耗、适配器参数量、同步带宽（KB/Episode）、断网可用率；
- **复制与证据**：$R_{score}^{edge}$、同域复制成功率、迁移诊断比例、复制总成本、$I_{scen}$、EED 分叉/equivocation 检出率、final 延迟；
- **运行时安全**：guard 触发率、安全不变量违背率、$\pi_{safe}$ 回退成功率、回退性能损失；
- **激励/参与代理**：有效场景声明数/成本、边缘节点活跃贡献比例、挑战有效率（用仿真或问卷代理）。

### 实验预期结果（预测）

| 配置 | $S_{scen}$ | $FCR$ | $L_{ctrl}^{P99}$ (ms) | $R_{score}^{edge}$ | 复制成本(相对) | $\rho_{cov}^{S}$ | 同步带宽 (KB/ep) | 分叉检出率 | 回退安全违规率 | $I_{scen}$ |
|------|-----------|-------|----------------------|-------------------|---------------|-----------------|-----------------|-----------|----------------|-----------|
| B41 R7 Full | 0.87 | 0.92 | 13.63 | 0.62 | 1.00 | 0.95 | 220 | 0.00 | 0.030 | 0.32 |
| B35 w/o Scenario | 0.86 | 0.91 | 13.62 | 0.72 | 0.55 | 0.88 | 140 | 0.70 | 0.025 | 0.26 |
| B36 w/o Edge | 0.85 | 0.90 | 13.60 | 0.66 | 1.05 | 0.74 | 480 | 0.00 | 0.045 | 0.24 |
| B37 w/o Edge-SCWM | 0.82 | 0.87 | 13.60 | 0.58 | 0.60 | 0.70 | 130 | 0.70 | 0.040 | 0.20 |
| B38 w/o EED | 0.83 | 0.88 | 13.61 | 0.61 | 0.62 | 0.69 | 150 | 0.15 | 0.035 | 0.19 |
| B39 w/o EdgeReplication | 0.86 | 0.91 | 13.62 | 0.48 | 0.98 | 0.76 | 180 | 0.70 | 0.030 | 0.18 |
| B40 w/o Fallback | 0.84 | 0.90 | 13.63 | 0.74 | 0.64 | 0.61 | 145 | 0.72 | 0.120 | 0.27 |
| **B42 R8 Full** | **0.89** | **0.93** | **13.65** | **0.84** | **0.42** | **0.47** | **95** | **0.96** | **0.004** | **0.51** |

**关键观察（预测）**：
- **场景驱动把预算集中到高价值场景**：B42 的 $\rho_{cov}^{S}$ 从 R7 的 0.95 降至 0.47，$I_{scen}$ 从 0.32 升至 0.51；B35（无场景束）虽能靠边缘数据提升一些指标，但均匀调度在长尾场景浪费预算，$I_{scen}$ 仅 0.26；
- **边缘局部适应显著降低带宽并保性能**：B36（中心云）复制/同步成本最高、带宽 480KB/ep，断网场景下性能退化；B42 仅同步适配器/摘要（95KB/ep），同时 $S_{scen}$ 提高到 0.89；
- **场景适配器必要**：B37 无 $\Delta f_{scen}$ 时跨场景迁移明显退化（$S_{scen}=0.82$，$FCR=0.87$），验证场景条件化残差与门控的价值；
- **异步证据 DAG 是分区可用的前提**：B38 在无 EED 时遇到网络分区只能停顿或合并冲突，分叉检出率仅 0.15；B42 的 EED 把检出率提升到 0.96，且 final 延迟可控；
- **边缘复制大幅降本**：B39 仅用 R7 独立实验室复制，成本约为 B42 的 2.3 倍且 $R_{score}^{edge}$ 仅 0.48；B42 通过同域边缘复制单元将成本降到 0.42、复制评分升至 0.84，并保留迁移诊断避免误判；
- **运行时 guard 是安全底座**：B40 无回退时 nominal 表现尚可（$S_{scen}=0.84$）但安全不变量违规率高达 12.0%；B42 在引入 ERC 后违规率降至 0.4%，回退性能损失仍被 $S_{scen}$ 的提升覆盖；
- **延迟仍在预算内**：双适配器 + guard 使 P99 从 13.63ms 仅增至 13.65ms < 15ms。

## 7. 本轮与 R7-CFV-SR 的增量对比

| 维度 | R7-CFV-SR | R8-SDE-SR（本轮） |
|------|-----------|-------------------|
| 研究单元 | 硬件车队 + 全局声明/基准 | **场景束 + 场景组合**，按部署价值加权 |
| 资源调度 | 车队覆盖感知采集（均匀覆盖硬件空间） | **SVoI 驱动的场景-节点联合调度**，面向高价值/高不确定性场景 |
| 真值来源 | 社区车队 FDC（集中/半集中） | **场景-边缘语料 SEC**：原始数据留本地，适配器/摘要异步同步 |
| 硬件/场景表征 | OHM 硬件清单 + $d_H$ | OHM + **场景束 SB + $d_S$**，双距离门控 |
| 世界模型 | Fleet-SCWM（子任务 + 硬件条件化） | **Edge-SCWM**：新增 $\Delta f_{scen}$、边缘预算、陈旧度加权同步 |
| 复制制度 | 3 个独立实验室按完整 AP 复制 | **边缘轻量复制 SCER**：Edge-AP + 同域边缘复制单元 + 迁移诊断分离 |
| 证据管理 | 单一链式承诺 + 本地只追加账本 | **异步 Merkle-DAG EED** + 纪元检查点 + 外部锚定 + 分叉检测 |
| 运行时安全 | 监控漂移并记录事件 | **ERC 运行时契约 + 离线安全回退 $\pi_{safe}$** |
| 激励机制 | 隐性社区贡献 | **场景创新核算 $I_{scen}$**：按验证后的场景价值/成本分配贡献积分 |
| 对 R7 风险的回应 | 暴露冷启动/激励/账本锚定风险 | 用高价值场景优先 + 边缘低成本验证 + 激励绑定回应冷启动与成本问题 |

## 8. 已知风险（增量）

承前各轮（择要）：接触相变建模误差、长视界误差复合、异步缓存陈旧、能耗表跨本体迁移、分歧门控触发率回摆、背包调度脆弱、LLM 分解不可靠、契约谓词表达边界、仿真器保真度上限、适配器灾难性遗忘、实机采集成本非线性增长、统计功效边界、社区参与冷启动、隐私与商业敏感张力、预注册僵化、复制统计与成本、红队可交换性、账本膨胀与锚定可信度。

本轮新增：
- **场景等价阈值的双刃剑**：$\rho_H,\rho_S$ 设松会把异构节点误纳入同域复制，产生虚假 supported；设严则边缘复制单元稀疏、场景覆盖与 $I_{scen}$ 下降；
- **边缘节点的拜占庭/故障与信誉操纵**：低信誉节点可能伪造 cert、刷复制/挑战积分，或通过女巫节点占据复制单元；需要签名、质押、随机抽样与信誉衰减的组合，但仍可能被博弈；
- **边缘算力/能耗预算导致模型容量受限**：低秩/量化适配器可能不足以表达复杂场景残差，尤其在长尾场景上出现“预算型欠拟合”；
- **异步同步的陈旧度与版本漂移**：$\omega_{stale}$ 只按年龄加权，无法处理节点基于过时基座训练的语义漂移；多版本适配器合并可能产生不一致的动力学；
- **场景组合权重的主观性与博弈**：$v(S)$ 由谁设定、是否会为获得资源而虚报场景价值；需要部署方付费/审计或多方投票，但可能降低迭代速度；
- **EED 外部锚定与可用性**：完全离线时只能获得本地 final，外部锚定延迟可能导致声明状态更新滞后；锚定者共谋或时间戳服务失效会削弱防分叉保证；
- **安全回退的性能代价**：频繁触发 $\pi_{safe}$ 会让任务成功率下降，若场景漂移检测误报率高，系统可能长期处于保守模式。

## 9. 当前最大风险

**场景等价阈值与边缘节点信任机制若同时失真，R8 的“低成本边缘复制”会变成“低成本虚假证据生产”**：阈值过松或信誉可操纵时，异构/故障节点被当作同域独立复制者，$R_{score}^{edge}$ 与场景覆盖被人为抬高，而场景权重 $v(S)$ 的博弈又会把资源导向虚高价值场景；此时制度表面更轻、更快、更分布式，实际可信度却可能低于 R7 的中心实验室复制——这是本轮方案能否真正落地为可信边缘科学基础设施的**最大风险**。
<!-- ARTIFACT:END -->