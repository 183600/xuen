<!-- IDEA:START -->
# 灵感循环 · 第26轮（新循环第 5 轮；灵感词：虚实迁移 / 传感器融合）

> 检索日期：2026-12-26。承接 FedDHAS-WL（定义 616-630，引理 141-146，定理 53，$\|\mathcal{F}\|=100$，实验 E246-E255）。本轮提出 **S2R-SF-FedDHAS：虚实迁移认证与延迟感知多传感器融合的联邦延迟鲁棒分层动作空间**。核心主张：FedDHAS-WL 把多机延迟鲁棒参数做成联邦共享，但仍有两个隐含假设未兑现：(a) **仿真/标定与真机同分布**——所有 $\tau_{max},\varepsilon_{pred}$、Tube、运营需求标定都在仿真或一次性标定中完成，没有对 sim-to-real gap 的显式概率证书；一旦真机地形、载荷、执行器老化或传感器外参漂移超出仿真覆盖，仿真里通过的安全投影在真机上可能越界；(b) **状态估计来自理想同步观测**——Tube 构造依赖 $\hat s_t$，但真实轮足机器人是多源异步异构延迟传感器系统（IMU、关节编码器、足端力/触觉、LiDAR、视觉），各传感器有不同时间戳、延迟、噪声协方差、外参与故障模式；缺少延迟感知融合与故障传感器隔离时，融合失配会被误当成模型残差，既过度膨胀 Tube 又可能把坏观测送入安全闭环。故需**虚实迁移（sim-to-real）**提供“落差可证”的迁移契约，需**传感器融合**提供“时间对齐、协方差保守、故障可隔离”的状态不确定集。两个灵感词互补：**虚实迁移**保证仿真里得到的安全结论在真机上带有显式、分布无关（在可交换性假设下）的落差证书与迁移门控；**传感器融合**保证送入 Tube/预测器的状态本身带有保守不确定集，且融合退化只会收紧动作。全部融合/迁移/联邦组件仅 planner_input/advisory 权限；20ms 安全通道与停机权仍由 STP-UNA 硬保证，热路径只读 O(1) 融合新鲜标志、迁移门通过标志与参数版本号。

**直觉解释（先给画面，再给定义）**：

- **虚实迁移契约（先量落差，再谈放行）**：像飞行学员从模拟器上真机。模拟器里没摔不等于真机安全；必须先做一组预注册的“模拟器—真机对照飞行”，量出真实误差分布，用保形分位数给出一个“落差保护壳” $\delta_{cert}(\alpha_{gap})$，保证以至少 $1-\alpha_{gap}$ 的概率真机状态落在“仿真预测 + 保护壳”内。真机上再跑一个同指令数字孪生，若观测与孪生的残差超过保护壳、或超过锚点重同步时限、或检测到域外漂移，$G_{s2r}$ 立即关门，只允许保守回退/抓地/停机；绝不允许用仿真成绩去放宽真机参数。

- **延迟感知鲁棒传感器融合（晚到的报点先外推并放大误差）**：像多个侦察员用不同通信延迟报告位置，还有人可能报错。每个人的报告带时间戳和自报误差范围；晚到 $\tau_s$ 秒的报告先用运动模型外推到当前时刻，并按 $\tau_s$ 放大外推协方差；由于不知道各传感器误差是否独立（共享机械振动、共同光照、共同地形），不用朴素卡尔曼假设独立，而用**协方差交集（CI）**在未知互相关下仍给保守上界；创新残差超阈值的传感器本周期隔离，若冗余不足则进入认证降级（只允许更保守动作），全部失效则停。

- **融合膨胀 Tube（保护壳叠保护壳）**：原来的 Tube 只覆盖预测残差与延迟；本轮把融合不确定椭圆 $U_t$ 与虚实落差壳 $B_{gap}$ 用 Minkowski 和叠上去：$Tube_{SF}=Tube_{Fed}\oplus U_t\oplus B_{gap}$。壳越大，可行动作集只会越小，因此融合越差/落差越大在安全方向上是单调的。

- **保守坐标 $\kappa$（统一“越大越保守”）**：上一轮把 $\tau_{max}$、$\varepsilon_{pred}$ 取 min、$N_{hys}$ 取 max，却把延迟裕度 $\Delta_f$ 也取 min，存在方向歧义（$\Delta_f$ 越大越保守，应取 max）。本轮把所有安全参数归一化为“越大越保守”的保守坐标 $\kappa$，安全投影与联邦回折统一为逐分量 max，彻底消除方向混用。

- **联邦融合/迁移标定共享（共享仪表误差，不共享原始记录）**：多机传感器配置异构，各机可共享低维标定统计（各模态协方差上界、延迟上界、外参不确定度、$\delta_{cert}$ 上界），经安全聚合与方向性差分隐私后取保守包络；本地只做 $\max$ 收紧，绝不因共享而更自信。

**本轮动机**（对接 FedDHAS-WL 遗留与新缺口）：

1. **遗留「隐含同分布假设」**：定义 616-624 的 $\varepsilon_{pred}$、Tube、$\tau_{max}$ 都来自仿真或一次性标定；联邦 DP 噪声与参数聚合还会扰动这些标量（上一轮已知风险 3），真机上模型/地形/载荷漂移无显式证书。本轮以保形迁移证书 $\delta_{cert}$、单调迁移映射 $T_{sim\to real}$ 与 $G_{s2r}$ 补齐。
2. **遗留「理想同步观测」**：定义 614/618 的 $\hat s_t$ 与 Tube 构造未建模多源异步延迟、外参失配、传感器故障与未知互相关。本轮以年龄膨胀协方差交集（AI-CI）、创新门与认证降级补齐，输出不确定集 $U_t$ 与有效延迟 $\tau_{fus}$。
3. **遗留「联邦只共享延迟参数」**：上一轮 $\theta_i=(\tau_{max},\Delta_f,N_{hys},\varepsilon_{pred})$ 不含融合协方差/延迟统计/迁移 gap 模型，异构传感器群无法安全共享标定经验；本轮扩展联邦标定向量 $\pi_i$ 并采用方向性 DP，保证隐私噪声不能放宽安全边界。
4. **新故障 f101-f105，$\|\mathcal{F}\|=105$**：f101 融合冲突/欺骗；f102 融合时序失配；f103 虚实迁移契约击穿；f104 联邦迁移标定中毒；f105 传感器黑障。全部不削停机权，f103/f105 触发保守回退/保护性停机。
5. **新四分离指标**：安全 $S$、可用性 $A$、融合质量 $F$、迁移质量 $T$ 分开报告，且仿真 / HIL / 真机结果严格分列，不用仿真替代真机结论。

**本轮核心判断**：

1. **保守坐标**：$\kappa=(\kappa_\tau=-\tau_{max},\ \kappa_\Delta=\Delta_f,\ \kappa_{hys}=N_{hys},\ \kappa_\varepsilon=-\varepsilon_{pred},\ \kappa_R=\text{协方差膨胀标量},\ \kappa_{gap}=\delta_{cert})$，逐分量越大越保守；$\text{ProjectSafe}(\kappa)=\max(\cdot)$ 与联邦回折 $\kappa_i\leftarrow\max(\kappa_i,\kappa^G)$ 只收紧。
2. **AI-CI 融合**：各传感器按时间戳外推至当前时刻，协方差含 $R_s+P_{extrap}(\tau_s)+\Delta_{age}(\tau_s)I$，用 CI 在未知互相关下融合，权重仅用于收紧；输出 $\hat s_t$、$U_t$、$\tau_{fus}$；创新门隔离故障传感器，降级时用保守外接椭球包住上周期 $U_{t-1}$ 保证单调。
3. **融合/落差膨胀 Tube**：$Tube_{SF}=Tube_{Fed}\oplus U_t\oplus B_{gap}$，$Ball_{gap}=\{d:\|d\|_{P_{gap}}\le\delta_{cert}\}$；$U_t$ 或 $\delta_{cert}$ 增大只会使 Tube 增大、动作集缩小。
4. **保形迁移证书**：在预注册、独立、分层校准集上以非一致性分数 $\|d_i\|_{P_{gap}}$ 的有限样本保形分位数给出 $\delta_{cert}(\alpha_{gap})$，在可交换性下 $\Pr(\|d_{new}\|\le\delta_{cert})\ge1-\alpha_{gap}$；在线用同指令数字孪生残差 $r_t$ 与锚点重同步检验。
5. **双新门**：$G_{sf}=G_{age}\land G_{consist}\land G_{red}\land G_{cov}$；$G_{s2r}=G_{gapCert}\land G_{resid}\land G_{anchor}\land G_{ood}$；二者 fail-closed，只收紧不授权。
6. **十三门统一**：$G_{total}^{S2R}=G_{total}^{Fed}\land G_{sf}\land G_{s2r}=G_{total}^{DHAS}\land G_{ad}\land G_{delay}\land G_{fed}\land G_{sf}\land G_{s2r}$；原八门 + 五新/既有附加门 = 十三门，停机权与 20ms 通道不变。
7. **联邦融合/迁移标定**：只共享低维协方差上界、延迟统计、外参不确定度与 $\delta_{cert}$ 上界；安全聚合取保守包络 + 方向性 DP（对称噪声后向保守侧投影，DP 后处理保持），本地 $\max$ 回折，原始数据不出域。

**形式化框架（编号 631-645，延续 616-630）**：

631. **多源异步观测模型与融合缓冲**：
```
传感器集合 S = {IMU, 关节编码器, 足端力/触觉, LiDAR, 视觉, ...}
观测：z_{s,k} = h_s(x(t_{s,k})) + v_s,  v_s ~ N(0, R_s)（真实 R 未知，仅知上界 R_s^+ ≥ R_s）
到达时刻记录 t_{s,k}^{arr}；延迟 τ_{s,k} = t^{arr} − t_{s,k} ≥ 0
缓冲 B_t 保存 (s, z_{s,k}, t_{s,k}, R_s^+, τ_{s,k})，仅保留最近窗口 W_fus
过期剔除：τ_{s,k} > τ_max^s ⇒ 该观测不参与本周期融合（f102）
```
632. **年龄膨胀协方差交集融合（AI-CI）**：
```
对参与传感器 s ∈ S_use：
  外推：x̂_s(t) = f_{τ_s}(x̂_s(t_s)),  P_{extrap,s} = F(τ_s)P(t_s)F(τ_s)ᵀ + Q(τ_s)
  年龄膨胀：Σ_s = R_s^+ + P_{extrap,s} + Δ_age(τ_s)·I,  Δ_age(τ)=a_age τ²（单调非减）
  信息矩阵：Ω_s = Σ_s^{-1}
创新门（f101）：ν_s = z_s − h_s(x̂_pred)，S_s = H_sP_predH_sᵀ + Σ_s
  若 ν_sᵀ S_s^{-1} ν_s > χ²_{m_s,1−α_inn} ⇒ 该传感器本周期 rejected
CI 融合：P_fuse^{-1} = Σ_{s∈S_use} ω_s Ω_s，x̂ = P_fuse Σ_{s∈S_use} ω_s Ω_s x̂_s
  约束 Σω_s=1, ω_s≥0；任一权重均满足 CI 一致性上界，取最小化 tr(P_fuse) 仅为收紧
不确定集：U_t = { x : (x−x̂)ᵀ P_fuse^{-1} (x−x̂) ≤ χ²_{n,1−α_f} }
有效融合延迟：τ_fus = max_{s∈S_use} τ_s；fusion.ok = (S_use ≠ ∅)
降级单调：若拒绝后冗余不足或模态变化，U_t ← Enclose(U_{t−1}, U_t)（保守外接椭球）
无有效传感器：fusion.ok = False ⇒ G_sf = False ⇒ 抓地/停机（f105）
```
633. **融合与迁移落差膨胀的安全管**：
```
Tube_SF(t) = Tube_Fed(t) ⊕ U_t ⊕ B_{gap}
B_{gap} = { d : ||d||_{P_gap} ≤ δ_cert(α_gap) }
落足支撑约束：supp(f) ⊇ proj_support(Tube_SF(t)) 且 Tube_SF 非空
单调性：U_t ↑ 或 δ_cert ↑ ⇒ Tube_SF ↑ ⇒ 可行动作集 Σ_SF ⊆ Σ_Fed ⊆ Σ_DHAS
```
634. **虚实迁移残差与保形证书**：
```
时间对齐、同指令对照：d_i = x_i^{real} − x_i^{sim}
非一致性分数：s_i = ||d_i||_{P_gap}（P_gap 为预注册正值度量矩阵）
预注册校准集 D_cal = {(d_i)}（独立于测试/部署，按地形/载荷/速度分层）
有限样本保形分位数：δ_cert(α_gap) = Quantile_{⌈(n+1)(1−α_gap)⌉/n}({s_i})
在可交换性假设下：Pr(s_new ≤ δ_cert(α_gap)) ≥ 1 − α_gap
在线残差：r_t = || x̂_real(t) − x̂_twin(t) ||_{P_gap}（同指令数字孪生，锚点重同步）
```
635. **虚实迁移契约与单调迁移映射**：
```
T_{sim→real}(θ^{sim}) = InflateConserv(θ^{sim}, δ_cert, U_t)
  对所有保守坐标 j：κ_j^{real} ≥ κ_j^{sim}（只增不减，绝不放宽）
契约 C_s2r := [δ_cert 由预注册校准集产生且版本有效]
              ∧ [r_t ≤ δ_cert(α_gap)]
              ∧ [距最近认证锚点 ≤ T_anchor 且孪生已重同步]
              ∧ [在线 OOD/域漂移检测未触发]
违反契约 ⇒ 禁止授权新动作，回退保守动作/抓地/停机；不得在线自动放宽 δ_cert
```
636. **保守坐标与只收紧投影**：
```
κ_i = (κ_τ=−τ_max^i, κ_Δ=Δ_f^i, κ_hys=N_hys^i, κ_ε=−ε_pred^i, κ_R=s_R^i, κ_gap=δ_cert^i)
约定：κ_j 越大越保守（s_R ≥ 1 为融合协方差标量膨胀因子，δ_cert ≥ 0）
ProjectSafe_i(κ) = 逐分量 max(κ, 0-下界)；本地联邦回折：κ_i ← max(κ_i, ProjectSafe_i(κ^G))
（修正上一轮对 Δ_f 等裕度参数取 min 的方向歧义：裕度越大越保守，应取 max）
```
637. **传感器融合门 $G_{sf}$**：
```
G_sf = G_age ∧ G_consist ∧ G_red ∧ G_cov
  G_age    : ∀s∈S_use, τ_s ≤ τ_max^s 且 τ_fus ≤ τ_max
  G_consist: 保留传感器创新通过；被拒传感器已隔离；剩余模态无持续冲突
  G_red    : 有效独立模态数 ≥ 2 覆盖关键状态量，或进入“认证降级”（只允许更保守动作）
  G_cov    : tr(P_fuse) ≤ P_allow(req) 且 Tube_SF 非空
任一不满足 ⇒ 不授权新动作（fail-closed），不削停机权
```
638. **虚实迁移门 $G_{s2r}$**：
```
G_s2r = G_gapCert ∧ G_resid ∧ G_anchor ∧ G_ood
  G_gapCert: δ_cert 存在、来自预注册校准集且版本匹配当前平台/传感器配置
  G_resid  : r_t ≤ δ_cert(α_gap)
  G_anchor : now − t_anchor ≤ T_anchor，孪生与融合在锚点已重同步
  G_ood    : 在线域漂移/分布外检验未触发（残差趋势、创新统计、地形/载荷特征）
不满足 ⇒ 保守回退/停机，不授权新动作
```
639. **联邦融合/迁移标定参数共享**：
```
每机本地标定向量 π_i = (R_s^{+,i}, τ_max^{s,i}, δ_cert^i, 外参不确定度, s_R^i)（低维上界）
安全方向：R↑、τ_max↓、δ_cert↑、s_R↑（统一为保守坐标后均取 max）
安全聚合：π^G = SecAgg({π_i}) 取保守包络（逐分量 max）+ 方向性 DP
方向性 DP：先加对称 Laplace 噪声（满足 DP），再向已公开的保守侧下界投影（后处理保持 DP）
本地回折：κ_i ← max(κ_i, π^G)，只收紧绝不放宽；原始传感器数据/轨迹/图像不出域
f104 守卫：与上一版本偏离超信任域 ρ 或包络使本地被放宽 ⇒ 拒绝更新并回滚
```
640. **动作块闭合与认证锚点**：
```
ChainValid_S2R(A_i) ⟺ ∀t: Post(a_{i,t}) ⇒ Pre(a_{i,t+1})
  ∧ DelayOK_i(a_{i,t}, τ_max^i) ∧ Tube_SF NonEmpty ∧ G_sf(t) ∧ G_s2r(t)
认证锚点：已知安全静止/低速姿态下，独立冗余测量一致且孪生残差 ≤ δ_anchor 时重同步
锚点间隔 ≤ T_anchor；超时 ⇒ 保守降级（不允许新动作授权），直到重新锚定
```
641. **S2R-SF-FedDHAS 主循环增强**：
```
热路径(20ms)：STP-UNA 安全内核 + 读 D_τ（O(1)）+ 检查 τ 戳/epoch + 检查联邦参数版本号 v^G
              + 读融合新鲜布尔标志 + 读 s2r 通过布尔标志（均 O(1)，不做融合/协方差/孪生）
1Hz/10Hz 后场（每机）：异步观测对齐 → AI-CI 融合 → U_t → 数字孪生残差 r_t
              → Tube_SF → 四层动作选择 → 模式滞回 → G_delay → G_fed → G_sf → G_s2r → 十三门联合
联邦轮次（分钟级）：本地融合/迁移标定 → 加密发送 → SecAgg + 方向性 DP → 保守包络 → 本地 max 回折
离线/上线前：预注册校准集 → 保形 δ_cert；运营需求标定 τ_max^*；
              域随机化/残差学习仅用于训练与模型改进，不授予任何安全信用
```
642. **新故障 f101-f105（$\|\mathcal{F}\|=105$）**：
```
f101 fusion_inconsistency（多模态冲突/传感器欺骗）→ 创新门隔离异常传感器；冗余不足则认证降级/抓地；不削停机权
f102 fusion_desync（时钟漂移/时间戳失配/异步超限）→ 过期观测剔除；τ_fus>τ_max 或时序不可信 ⇒ 保守回退/停机；不削停机权
f103 sim2real_gap_breach（真机残差超 δ_cert 或域漂移）→ G_s2r 关门，禁止新动作授权，保守回退/停机；不削停机权
f104 transfer_calib_poisoning（联邦共享 R/δ_gap 被恶意缩小、外参被篡改）→ 保守包络 + 信任域 + 异常拒绝，回滚上一安全版本；不削停机权
f105 sensor_blackout（关键模态全部失效/传感器黑障）→ fusion.ok=False ⇒ 抓地/停机，升级 STP-UNA 保护性停机；不削停机权
```
643. **安全—可用性—融合—迁移四分离报告**：
```
S^{S2R} = 安全内核违规与严重事故率（安全内核目标 0）
A^{S2R} = Tube_SF 非空率、任务完成率、认证降级/停机率
F^{S2R} = 融合 RMSE、U_t 经验覆盖率、故障检出率/误拒率、冗余率
T^{S2R} = δ_cert 经验覆盖率、r_t/δ_cert、G_s2r 触发率、真机/HIL 相对仿真增益 Δ_real
仿真、HIL、真机结果严格分列；不得用仿真结果替代真机迁移结论
```
644. **正确性（引理 147-153，定理 54）**：
**引理 147（保守坐标与投影单调性）**：在保守坐标 $\kappa$ 下所有安全参数满足“分量越大越保守”；$\text{ProjectSafe}$ 与联邦回折 $\max$ 均为逐分量单调非减映射，故 $\kappa_i^{k+1}\succeq\kappa_i^k\Rightarrow\Sigma_i^{k+1}\subseteq\Sigma_i^k$，且消除上一轮 $\Delta_f$ 取 min 的方向歧义。∎
**引理 148（年龄膨胀 CI 融合的保守性）**：若每个传感器观测模型在其 $R_s^+$ 与年龄/外推膨胀 $\Sigma_s$ 下一致，且互相关未知，则任意 $\omega$ 单纯形权重下的 CI 融合满足 $P_{fuse}$ 为一致协方差的保守上界；故 $U_t$ 以概率 $\ge1-\alpha_f$ 覆盖真实状态。∎
**引理 149（融合/落差膨胀 Tube 只收缩可行集）**：$U_t$ 与 $B_{gap}$ 增大时 $Tube_{SF}=Tube_{Fed}\oplus U_t\oplus B_{gap}$ 单调增大，支撑约束与落足点可达域随之收缩；故 $\Sigma_{SF}\subseteq\Sigma_{Fed}$，安全方向单调且不引入新动作。∎
**引理 150（保形迁移证书的分布无关覆盖）**：在预注册校准集与部署样本可交换、非一致性分数按同一 $P_{gap}$ 度量下，有限样本保形分位数 $\delta_{cert}(\alpha_{gap})$ 满足 $\Pr(s_{new}\le\delta_{cert})\ge1-\alpha_{gap}$；若分布发生未建模漂移，覆盖保证失效，此时只能依赖 $G_{s2r}$ 的在线残差/OOD 关门（见已知风险 1-2）。∎
**引理 151（融合退化单调性）**：拒绝传感器/进入认证降级时，通过 $U_t\leftarrow Enclose(U_{t-1},U_t)$ 与 fail-closed 规则保证有效不确定集不缩小、允许动作集不扩大；全部模态失效时 $G_{sf}=0$ 强制抓地/停机。∎
**引理 152（联邦迁移标定的保守包络与 DP 方向性）**：保守坐标下 SecAgg 取逐分量 max 包络 $\pi^G\succeq\pi_i$；方向性 DP 为“对称 Laplace 后向公开保守下界投影”的后处理，保持 DP 且只可能增大保守度；本地 $\max$ 回折后任何机器人的安全边界都不会因共享而放宽。∎
**引理 153（$G_{sf},G_{s2r}$ 只门控不授权）**：两门与既有门控为合取关系，任一门失败仅导致回退/停机；任一门通过仍须原八门 + $G_{ad}+G_{delay}+G_{fed}$ 全过，故 $G_{total}^{S2R}$ 的可行集是 $G_{total}^{Fed}$ 的子集，STP-UNA 停机权不变。∎
**定理 54（虚实迁移与异步融合下的联邦延迟鲁棒全周期组合保证）**：若十三门全过、动作块满足 ChainValid_S2R、融合满足一致性/年龄/冗余条件、$r_t\le\delta_{cert}$ 且锚点新鲜，则在 $D_{pert}$、$\tau_i\in[0,\tau_{max}^i]$、传感器模型与迁移契约下，以概率 $\ge1-\alpha$（$\alpha=\alpha_f+\alpha_{gap}+\alpha_{other}$ 的并集界）：(i)–(xx) 定理 53 全部结论保持；(xxi) 融合不确定集与虚实落差壳只膨胀 Tube、收缩可行集（引理 148-149）；(xxii) 传感器冲突/时序失配/黑障只触发隔离、认证降级或停机（引理 151）；(xxiii) 迁移契约击穿时禁止授权新动作（引理 150 与 $G_{s2r}$）；(xxiv) 联邦融合/迁移标定不可放宽任何本机安全边界，DP 噪声方向性只增保守度（引理 147、152）；(xxv) 所有结论按仿真/HIL/真机分域报告，真机结论必须带 $\delta_{cert}$ 与实测残差。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

645. **已知风险（诚实声明）**：
1. **保形证书依赖可交换性**：部署分布（新地形、新载荷、传感器老化、温度漂移）一旦偏离校准集，$\delta_{cert}$ 的经验覆盖保证失效，且缓慢漂移可能不触发即时的 OOD 检测；
2. **共模误差盲区**：$G_{s2r}$ 用融合估计与同指令数字孪生比残差，若传感器偏差同时污染融合与孪生输入，或孪生模型与真机共享同一建模错误，残差可能很小但两者都错，形成“自证安全”盲区；
3. **融合/年龄膨胀过度保守**：高延迟、低冗余或低质量传感器使 $\Delta_{age}$ 与 CI 协方差迅速膨胀，$Tube_{SF}$ 变空或支撑约束失败，导致频繁认证降级/停机，群体可用性下降；
4. **故障隔离误判与一致欺骗**：创新门可能误拒好传感器或接受精心构造且彼此一致的欺骗数据；认证降级规则若阈值过松会削弱冗余意义；
5. **HIL/真机校准成本与样本量**：预注册真机校准集规模有限时保形分位数偏保守或不稳定，HIL 代理可能低估真实 gap；
6. **联邦包络随 M 过度收缩**：逐分量 max 包络被最保守机器主导，融合协方差/$\delta_{cert}$ 上界在 M 增大时单调变保守，进一步压缩可用性；
7. **外参与时间同步生命周期漂移**：认证锚点需要已知安全姿态与独立冗余测量，长期任务中锚点可能稀缺，超时后过度降级；
8. **方向性 DP 与收敛效率**：向保守侧投影的 DP 处理虽保证不放宽安全，但可能损失标定精度并拖慢联邦融合/迁移参数的收敛。

**本轮最大风险（一句话）**：保形迁移证书依赖校准集与部署分布的可交换性，而 $G_{s2r}$ 又用同一套融合观测与同源数字孪生比残差，一旦出现未覆盖的域漂移或传感器共模偏差，两者可能同时低估真实 gap，使系统在“证书已覆盖”的假象下继续授权动作。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# S2R-SF-FedDHAS 产物：虚实迁移认证与延迟感知传感器融合

> 对应想法区定义 631-645。在 FedDHAS-WL（定义 616-630）之上叠加 **保形 sim-to-real 迁移契约 + 年龄膨胀协方差交集融合（AI-CI）+ 融合/落差膨胀 Tube + 联邦融合/迁移标定共享 + 十三门联合**。第一原则不变：安全内核不可绕过、20ms 热路径不可阻塞、所有安全参数只收紧不放宽；本轮的“只收紧”统一表示为**保守坐标逐分量 max**。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $S=\{s\}$ | 传感器集合（IMU、关节编码、足端力/触觉、LiDAR、视觉等） |
| $z_{s,k}, t_{s,k}, \tau_{s,k}$ | 传感器 $s$ 第 $k$ 次观测、采样时间戳、到达延迟 |
| $R_s^+$ | 传感器 $s$ 噪声协方差上界（保守） |
| $\Delta_{age}(\tau)=a_{age}\tau^2$ | 年龄膨胀项，随延迟单调非减 |
| $\Omega_s, \Sigma_s$ | 信息矩阵与年龄膨胀协方差 |
| $\omega_s$ | CI 融合权重，$\sum\omega_s=1,\omega_s\ge0$ |
| $U_t$ | 融合不确定椭圆 $\{x:(x-\hat x)^\top P_{fuse}^{-1}(x-\hat x)\le\chi^2_{n,1-\alpha_f}\}$ |
| $\tau_{fus}$ | 有效融合延迟 $\max_{s\in S_{use}}\tau_s$ |
| $d_i,\ s_i$ | 真机—仿真配对残差与非一致性分数 $\|d_i\|_{P_{gap}}$ |
| $\delta_{cert}(\alpha_{gap})$ | 有限样本保形分位数（迁移落差证书） |
| $B_{gap}$ | 迁移落差球 $\{d:\|d\|_{P_{gap}}\le\delta_{cert}\}$ |
| $r_t$ | 在线融合估计与同指令数字孪生的残差 |
| $\kappa$ | 保守坐标（越大越保守） |
| $G_{sf}$ | 传感器融合门（四支） |
| $G_{s2r}$ | 虚实迁移门（四支） |
| $\pi_i$ | 机器 $i$ 的联邦融合/迁移标定向量（低维上界） |
| $G_{total}^{S2R}$ | 十三门：原八门 + $G_{ad}$ + $G_{delay}$ + $G_{fed}$ + $G_{sf}$ + $G_{s2r}$ |

## 2. 数据结构（Python）

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

@dataclass(frozen=True)
class SensorSpec:
    name: str
    tau_max: float                 # 该模态最大允许年龄（秒），超龄剔除（f102）
    cov_upper: np.ndarray          # R_s^+ 噪声协方差上界
    dim: int

@dataclass(frozen=True)
class Measurement:
    name: str
    z: np.ndarray
    t_meas: float
    R_upper: np.ndarray
    valid: bool = True

@dataclass(frozen=True)
class Ellipsoid:
    center: np.ndarray
    P: np.ndarray
    chi2: float

    def radius(self) -> float:
        return float(np.sqrt(self.chi2 * np.linalg.eigvalsh(self.P).max()))

@dataclass(frozen=True)
class FusedState:
    ok: bool
    x_hat: np.ndarray
    P: np.ndarray
    U: Optional[Ellipsoid]
    tau_fus: float
    used: Tuple[str, ...]
    rejected: Tuple[Tuple[str, str], ...]
    degraded: bool
    reason: str = ""

@dataclass(frozen=True)
class ConservCoords:
    # 统一为“越大越保守”
    k_tau: float        # = -tau_max
    k_margin: float     # = Delta_f（裕度，越大越保守）
    k_hys: float        # = N_hys
    k_eps: float        # = -epsilon_pred
    k_R: float          # = s_R >= 1 融合协方差标量膨胀因子
    k_gap: float        # = delta_cert >= 0
    version: int

    def array(self) -> np.ndarray:
        return np.array([self.k_tau, self.k_margin, self.k_hys,
                         self.k_eps, self.k_R, self.k_gap])

    @staticmethod
    def from_array(a: np.ndarray, version: int) -> "ConservCoords":
        return ConservCoords(float(a[0]), float(a[1]), float(a[2]),
                             float(a[3]), max(1.0, float(a[4])),
                             max(0.0, float(a[5])), version)

    def tightest(self, other: "ConservCoords") -> "ConservCoords":
        # 保守坐标逐分量 max：只收紧，不放宽
        a = np.maximum(self.array(), other.array())
        return ConservCoords.from_array(a, max(self.version, other.version))

@dataclass(frozen=True)
class Sim2RealCertificate:
    delta: float
    alpha: float
    n_cal: int
    cal_version: int
    valid: bool

    def covers(self, residual_score: float) -> bool:
        return self.valid and residual_score <= self.delta

@dataclass(frozen=True)
class GateResult:
    ok: bool
    detail: Dict[str, bool] = field(default_factory=dict)
    reason: str = ""
```

## 3. 延迟感知协方差交集融合（后场，1Hz/10Hz）

```python
class AgeInflatedCIFusion:
    def __init__(self, specs: Dict[str, SensorSpec],
                 a_age: float, chi2_gate: Dict[str, float],
                 chi2_state: float, min_modalities: int = 2,
                 trace_allow: float = np.inf):
        self.specs = specs
        self.a_age = a_age
        self.chi2_gate = chi2_gate
        self.chi2_state = chi2_state
        self.min_modalities = min_modalities
        self.trace_allow = trace_allow

    def fuse(self, pred_mean: np.ndarray, pred_cov: np.ndarray,
             t_now: float, measurements: List[Measurement],
             prev_U: Optional[Ellipsoid]) -> FusedState:
        used, rejected, estimates = [], [], []
        for m in measurements:
            spec = self.specs[m.name]
            tau = t_now - m.t_meas
            if (not m.valid) or tau < 0.0 or tau > spec.tau_max:
                rejected.append((m.name, "stale_or_invalid"))   # f102
                continue
            # 外推测量到当前时刻（由调用方提供按模态的状态转移线性化）
            x_s, F_tau, Q_tau, H_s = self._extrapolate(m, tau, pred_mean)
            P_extrap = F_tau @ pred_cov @ F_tau.T + Q_tau
            Sigma_s = m.R_upper + P_extrap + self.a_age * (tau ** 2) * np.eye(pred_mean.size)
            # 创新门（f101：多模态冲突/欺骗）
            nu = m.z - H_s @ pred_mean
            S_s = pred_cov + Sigma_s
            if float(nu @ np.linalg.solve(S_s, nu)) > self.chi2_gate[m.name]:
                rejected.append((m.name, "innovation"))
                continue
            Omega_s = np.linalg.inv(Sigma_s)
            estimates.append((m.name, x_s, Omega_s, tau))
            used.append(m.name)

        if not estimates:
            return FusedState(ok=False, x_hat=pred_mean, P=pred_cov, U=None,
                              tau_fus=float("inf"), used=(), rejected=tuple(rejected),
                              degraded=True, reason="f105_sensor_blackout")

        W = self._ci_weights(estimates)                        # 单纯形上最小化 tr(P)
        P_inv = sum(w * O for w, (_, _, O, _) in zip(W, estimates))
        P_fuse = np.linalg.inv(P_inv)
        x_hat = P_fuse @ sum(w * O @ x
                             for w, (_, x, O, _) in zip(W, estimates))
        U = Ellipsoid(center=x_hat, P=P_fuse, chi2=self.chi2_state)
        tau_fus = max(tau for (_, _, _, tau) in estimates)

        degraded = (len(used) < self.min_modalities) or (len(rejected) > 0)
        if degraded and prev_U is not None:
            # 退化时用保守外接椭球包住上周期 U，保证不确定集不缩小（引理 151）
            U = enlarge_enclose(prev_U, U)
        ok = bool(used) and (np.trace(P_fuse) <= self.trace_allow)
        return FusedState(ok=ok, x_hat=x_hat, P=P_fuse, U=U,
                          tau_fus=tau_fus, used=tuple(used),
                          rejected=tuple(rejected), degraded=degraded,
                          reason="" if ok else "trace_or_redundancy")

    def _ci_weights(self, estimates) -> np.ndarray:
        m = len(estimates)
        if m == 1:
            return np.array([1.0])
        w = np.ones(m) / m
        # 任意单纯形权重都满足 CI 上界；梯度下降只为收紧 tr(P)
        for _ in range(20):
            P_inv = sum(w[i] * estimates[i][2] for i in range(m))
            P = np.linalg.inv(P_inv)
            g = np.array([-np.trace(P @ estimates[i][2] @ P) for i in range(m)])
            w = w - 0.1 * (g - g.mean())
            w = np.clip(w, 0.0, None)
            w = w / (w.sum() + 1e-12)
        return w

    def _extrapolate(self, m: Measurement, tau: float, pred_mean: np.ndarray):
        # 运动模型外推：x_s = f_tau(x_pred), 线性化为 F_tau；Q_tau 为过程噪声
        F_tau = self._transition_jacobian(tau)
        Q_tau = self._process_noise(tau)
        H_s = self._obs_matrix(m.name)
        x_s = F_tau @ pred_mean
        return x_s, F_tau, Q_tau, H_s

def enlarge_enclose(U1: Ellipsoid, U2: Ellipsoid) -> Ellipsoid:
    # 保守外接球（可用 S-过程椭球替换以获得更紧包络）
    r1, r2 = U1.radius(), U2.radius()
    d = float(np.linalg.norm(U1.center - U2.center))
    c = 0.5 * (U1.center + U2.center)
    R = max(r1, r2) + 0.5 * d + 1e-9
    P = (R ** 2 / U1.chi2) * np.eye(U1.center.size)
    return Ellipsoid(center=c, P=P, chi2=U1.chi2)
```

## 4. 虚实迁移保形证书与契约（离线 + 后场在线校验）

```python
def fit_conformal_certificate(paired_residuals: np.ndarray,
                              P_gap: np.ndarray,
                              alpha_gap: float,
                              cal_version: int,
                              min_n: int = 20) -> Sim2RealCertificate:
    # paired_residuals: [d_i = x_real_i - x_sim_i] 时间对齐、同指令、预注册
    scores = np.array([float(np.sqrt(d @ P_gap @ d)) for d in paired_residuals])
    n = scores.size
    if n < min_n:
        return Sim2RealCertificate(delta=float("inf"), alpha=alpha_gap,
                                   n_cal=n, cal_version=cal_version, valid=False)
    level = min(1.0, np.ceil((n + 1) * (1.0 - alpha_gap)) / n)
    delta = float(np.quantile(scores, level, method="higher"))
    return Sim2RealCertificate(delta=delta, alpha=alpha_gap,
                               n_cal=n, cal_version=cal_version, valid=True)

class TransferContract:
    def __init__(self, cert: Sim2RealCertificate, P_gap: np.ndarray,
                 t_anchor_max: float, ood_detector):
        self.cert = cert
        self.P_gap = P_gap
        self.t_anchor_max = t_anchor_max
        self.ood = ood_detector

    def score(self, x_real_hat: np.ndarray, x_twin: np.ndarray) -> float:
        d = x_real_hat - x_twin
        return float(np.sqrt(d @ self.P_gap @ d))

    def check(self, x_real_hat: np.ndarray, x_twin: np.ndarray,
              now: float, last_anchor_t: float) -> GateResult:
        r_t = self.score(x_real_hat, x_twin)
        g_gap = self.cert.valid
        g_resid = self.cert.covers(r_t)
        g_anchor = (now - last_anchor_t) <= self.t_anchor_max
        g_ood = not self.ood.triggered(x_real_hat, r_t, self.cert.delta)
        ok = g_gap and g_resid and g_anchor and g_ood
        return GateResult(ok=ok,
                          detail={"gapCert": g_gap, "resid": g_resid,
                                  "anchor": g_anchor, "ood": g_ood},
                          reason="" if ok else "f103_sim2real_gate_closed")

def inflate_params_to_real(pi_sim: ConservCoords,
                           cert: Sim2RealCertificate,
                           U: Ellipsoid) -> ConservCoords:
    # 单调迁移映射：所有保守坐标只增不减
    arr = pi_sim.array()
    arr[4] = max(arr[4], 1.0 + U.radius())      # 融合不确定导致的协方差膨胀
    arr[5] = max(arr[5], cert.delta)            # 迁移落差证书
    return ConservCoords.from_array(arr, pi_sim.version)
```

## 5. 融合/落差膨胀 Tube 与十三门（后场动作决策）

```python
class S2RSFNode:
    def __init__(self, robot_id: int, shield, mode_guard,
                 aggregator, transfer: TransferContract,
                 fusion: AgeInflatedCIFusion,
                 req_constraints, twin):
        self.robot_id = robot_id
        self.shield = shield
        self.mode_guard = mode_guard
        self.aggregator = aggregator
        self.transfer = transfer
        self.fusion = fusion
        self.req_constraints = req_constraints
        self.twin = twin
        self.kappa_local = ConservCoords(
            k_tau=-1.0, k_margin=0.0, k_hys=3.0, k_eps=-0.1,
            k_R=1.0, k_gap=0.0, version=0)
        self.prev_U: Optional[Ellipsoid] = None
        self.last_anchor_t = -np.inf

    def decide(self, shadow_view, state_manager, gate_margins,
               tau_estimate: float, measurements: List[Measurement],
               t_now: float):
        s_stale = shadow_view.robot_state
        u_hist = shadow_view.cmd_history
        pred = self.shield.predict_raw(s_stale, u_hist, tau_estimate)
        fused = self.fusion.fuse(pred.mean, pred.cov, t_now,
                                 measurements, self.prev_U)
        g_sf = self._gate_sf(fused)
        if not g_sf.ok:
            return Decision(learned_allowed=False, fallback="hold_or_plant",
                            reason=g_sf.reason)

        # 融合不确定集进入预测/Tube
        s_hat = fused.x_hat
        x_twin = self.twin.step_same_commands(u_hist, t_now)
        g_s2r = self.transfer.check(s_hat, x_twin, t_now, self.last_anchor_t)
        if not g_s2r.ok:
            return Decision(learned_allowed=False, fallback="hold_or_plant",
                            reason=g_s2r.reason)

        tube_sf = self._build_tube_sf(s_hat, fused.U,
                                      self.transfer.cert.delta)
        if tube_sf.is_empty():
            return Decision(learned_allowed=False, fallback="hold_or_plant",
                            reason="f95_tube_empty_after_inflation")

        tau_eff = min(tau_estimate, -self.kappa_local.k_tau)
        m = self.mode_guard.decide(s_hat, shadow_view.t, self._entry_cond())
        g = select_gait(m, s_hat, shadow_view.terrain)
        f = select_footstep(g, s_hat, shadow_view, tau_eff,
                            margin=self.kappa_local.k_margin,
                            support_must_contain=tube_sf)
        xi = select_joint_trajectory(f, s_hat, self.shield.tube)
        action = FedDHASAction(m, g, f, xi, tau_stamp=tau_eff,
                               delay_ok=True, robot_id=self.robot_id,
                               fed_params_version=self.kappa_local.version)

        resid_ok = (self.shield.latest_obs is None or
                    np.linalg.norm(s_hat - self.shield.latest_obs)
                    <= -self.kappa_local.k_eps)
        g_delay = self.shield.shield(s_stale, u_hist, tau_eff, action) and resid_ok

        g_agg_safe = self._agg_safe_ok()
        g_param_ver = self._param_ver_ok(state_manager)
        g_req_ok = self._req_ok(fused, tube_sf)
        g_fed = g_agg_safe and g_param_ver and g_req_ok

        g_ad = state_manager.iso_invariant_ok() and \
            state_manager.decision_cells_active_fresh()
        g_total = (ASIR_HVLPA_EIGHT_GATES(gate_margins)
                   and g_ad and g_delay and g_fed
                   and g_sf.ok and g_s2r.ok)

        self.prev_U = fused.U
        return Decision(learned_allowed=g_total, fallback="hold_or_plant",
                        action=action if g_total else None)

    def _build_tube_sf(self, s_hat, U: Ellipsoid, delta_gap: float):
        tube = self.shield.build_tube_ellipsoid(s_hat)
        tube = tube.minkowski_sum_ellipsoid(U)
        ball = Ellipsoid(center=np.zeros_like(s_hat),
                         P=(delta_gap ** 2 / U.chi2) * np.eye(s_hat.size),
                         chi2=U.chi2)
        return tube.minkowski_sum_ellipsoid(ball)

    def _gate_sf(self, fused: FusedState) -> GateResult:
        g_age = fused.tau_fus <= -self.kappa_local.k_tau
        known = {"innovation", "stale_or_invalid"}
        g_consist = all(reason in known for _, reason in fused.rejected)
        g_red = fused.ok and (len(fused.used) >= self.fusion.min_modalities
                              or fused.degraded)
        g_cov = fused.ok and np.trace(fused.P) <= self.fusion.trace_allow
        ok = g_age and g_consist and g_red and g_cov and fused.U is not None
        return GateResult(ok=ok, detail={"age": g_age, "consist": g_consist,
                                         "red": g_red, "cov": g_cov},
                          reason="" if ok else (fused.reason or "f102_fusion_gate"))

    def _req_ok(self, fused: FusedState, tube_sf) -> bool:
        bar_tau, bar_hold, bar_cov = self.req_constraints
        return (-self.kappa_local.k_tau <= bar_tau
                and self.shield.estimated_hold_rate() <= bar_hold
                and self.shield.tube_coverage(tube_sf) >= bar_cov)

    def _agg_safe_ok(self) -> bool:
        if getattr(self, "kappa_global", None) is None:
            return True
        return self.kappa_local.tightest(self.kappa_global) == self.kappa_local

    def _param_ver_ok(self, state_manager) -> bool:
        if getattr(self, "kappa_global", None) is None:
            return True
        return self.kappa_global.version >= state_manager.last_fed_version

    def _entry_cond(self):
        return {m: (lambda s, mm=m: mode_entry_condition(mm, s))
                for m in ("wheel", "leg", "hybrid")}

    # ---------- 认证锚点重同步 ----------
    def try_resync_anchor(self, shadow_view, measurements, t_now) -> bool:
        if not shadow_view.is_safe_stationary_or_low_speed():
            return False
        if not self.shield.independent_redundant_measurements_agree(measurements):
            return False
        fused = self.fusion.fuse(shadow_view.robot_state, shadow_view.cov,
                                 t_now, measurements, self.prev_U)
        if not fused.ok:
            return False
        x_twin = self.twin.state()
        r = self.transfer.score(fused.x_hat, x_twin)
        if r <= self.transfer.cert.delta:
            self.twin.resync(fused.x_hat)
            self.prev_U = fused.U
            self.last_anchor_t = t_now
            return True
        return False
```

## 6. 联邦融合/迁移标定聚合（安全聚合 + 方向性 DP）

```python
class CalibrationAggregator:
    def __init__(self, eps_dp: float, trust_rho: float,
                 anomaly_threshold: float):
        self.eps_dp = eps_dp
        self.trust_rho = trust_rho
        self.anomaly_threshold = anomaly_threshold
        self.kappa_global: Optional[ConservCoords] = None
        self.version = 0

    def aggregate(self, local_kappas: List[ConservCoords],
                  kappa_prev: Optional[ConservCoords]) -> ConservCoords:
        # f96/f104 守卫：异常/中毒更新拒绝（相对上一版偏离过大）
        filtered = [k for k in local_kappas
                    if self._deviation(k, kappa_prev) <= self.anomaly_threshold]
        if not filtered:
            return kappa_prev if kappa_prev is not None else local_kappas[0]

        # 方向性 DP：对称 Laplace 后向公开保守下界投影（后处理保持 DP）
        floor = (kappa_prev.array() if kappa_prev is not None
                 else filtered[0].array())
        noised = []
        for k in filtered:
            noise = np.random.laplace(0.0, 1.0 / self.eps_dp,
                                      size=k.array().size)
            a = np.maximum(k.array() + noise, floor)  # 只可能增大保守度
            noised.append(ConservCoords.from_array(a, k.version))

        # 安全聚合：逐分量 max 保守包络（CI/异常聚合等价）
        a_g = noised[0].array()
        for k in noised[1:]:
            a_g = np.maximum(a_g, k.array())
        kappa_g = ConservCoords.from_array(a_g,
                                           max(k.version for k in noised) + 1)

        # f98 守卫：信任域，漂移过大则回滚
        if kappa_prev is not None and \
                self._deviation(kappa_g, kappa_prev) > self.trust_rho:
            return kappa_prev

        self.kappa_global = kappa_g
        self.version = kappa_g.version
        return kappa_g

    def _deviation(self, a: ConservCoords, b: Optional[ConservCoords]) -> float:
        if b is None:
            return 0.0
        return float(np.linalg.norm(a.array() - b.array(), ord=np.inf))
```

本地回折一律 `kappa_local = kappa_local.tightest(kappa_global)`（保守坐标逐分量 max，绝不放宽）。

## 7. 热路径增量（20ms，O(1)）

```python
def hot_path_kernel_step(cmd, state_manager, tau_now: float):
    if state_manager.delay_latch.get():                          # D_tau
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:                    # f91
        audit("f91_delay_overrun")
        return SAFE_HOLD()
    if cmd.fed_params_version < state_manager.last_fed_version:  # 联邦参数过时
        audit("fed_stale_params_rejected")
        return SAFE_HOLD()
    if not state_manager.fusion_fresh_flag:                      # f102 融合过期
        audit("f102_fusion_stale")
        return SAFE_HOLD()
    if not state_manager.s2r_certified_flag:                     # f103 迁移门关闭
        audit("f103_s2r_gate_closed")
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        audit("f89_stale_token_rejected")
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)
```

`fusion_fresh_flag` 与 `s2r_certified_flag` 由后场在每次融合/校验后写入单个 volatile 布尔，热路径不做矩阵运算、不做融合、不做孪生推演。

## 8. 形式化推导（要点）

### 8.1 保守坐标与投影单调（引理 147）

把每个安全参数映射为“越大越保守”的标量：$\kappa_\tau=-\tau_{max}$、$\kappa_\Delta=\Delta_f$、$\kappa_{hys}=N_{hys}$、$\kappa_\varepsilon=-\varepsilon_{pred}$、$\kappa_R=s_R\ge1$、$\kappa_{gap}=\delta_{cert}\ge0$。`tightest` 与 `ProjectSafe` 为逐分量 max，故 $\kappa^{k+1}\succeq\kappa^k\Rightarrow\Sigma^{k+1}\subseteq\Sigma^k$；同时修正上一轮对 $\Delta_f$ 取 min 的方向歧义（裕度增大才更保守）。∎

### 8.2 年龄膨胀 CI 融合的保守性（引理 148）

对每个保留传感器，$\Sigma_s=R_s^++P_{extrap,s}+\Delta_{age}(\tau_s)I$ 同时覆盖噪声、外推与年龄误差；在互相关未知下，CI 信息矩阵 $P_{fuse}^{-1}=\sum_s\omega_s\Omega_s$（$\sum\omega_s=1$）对所有 $\omega\ge0$ 给出一致协方差上界，故 $U_t=\{x:(x-\hat x)^\top P_{fuse}^{-1}(x-\hat x)\le\chi^2_{n,1-\alpha_f}\}$ 以概率 $\ge1-\alpha_f$ 覆盖真实状态。权重优化只收紧 $tr(P_{fuse})$，不破坏上界性质。∎

### 8.3 融合/落差膨胀 Tube 只收缩可行集（引理 149）

$Tube_{SF}=Tube_{Fed}\oplus U_t\oplus B_{gap}$；任意使 $U_t$ 或 $\delta_{cert}$ 增大的变化都使 Minkowski 和集合增大，支撑约束 $\mathrm{supp}(f)\supseteq\mathrm{proj\_support}(Tube_{SF})$ 更难满足，故 $\Sigma_{SF}\subseteq\Sigma_{Fed}\subseteq\Sigma_{DHAS}$。∎

### 8.4 保形证书覆盖（引理 150）

非一致性分数 $s_i=\|d_i\|_{P_{gap}}$ 在校准集与部署样本可交换时，有限样本保形分位数满足 $\Pr(s_{new}\le\delta_{cert})\ge1-\alpha_{gap}$。该保证是边际覆盖、依赖可交换性；分布漂移时失效，由 $G_{s2r}$ 的残差/OOD 检查作为运行期兜底，但兜底的有效性受共模误差风险限制。∎

### 8.5 融合退化单调（引理 151）

传感器拒绝/冗余不足时，`enlarge_enclose` 返回包含 $U_{t-1}$ 与当前 $U_t$ 的保守外接椭圆，故 $U^{deg}_t\supseteq U_{t-1}$；动作集不扩大。$use=\varnothing$ 时 `fusion.ok=False` 触发 $G_{sf}=0$，强制抓地/停机（f105）。∎

### 8.6 联邦包络与方向性 DP（引理 152）

保守坐标下 SecAgg 包络 $\kappa^G=\max_i\kappa_i$ 满足 $\kappa^G\succeq\kappa_i$。方向性 DP 先加对称 Laplace 噪声保证 $(ε_{DP},\delta_{DP})$-DP，再逐分量向公开保守下界投影（post-processing），故输出只可能更保守、且不破坏 DP。本地 $\max$ 回折使任何机器人的安全边界都不因共享而放宽。∎

### 8.7 两门只门控不授权（引理 153）

$G_{total}^{S2R}=G_{total}^{Fed}\land G_{sf}\land G_{s2r}$ 为合取式；任一门失败仅导致停/回退，任一门通过仍须原八门+$G_{ad}$+$G_{delay}$+$G_{fed}$ 全过，故可行集为 $G_{total}^{Fed}$ 子集，STP-UNA 停机权保持。∎

### 8.8 全周期组合保证（定理 54）

十三门全过、动作块满足 ChainValid_S2R、融合一致性/年龄/冗余成立、$r_t\le\delta_{cert}$ 且锚点新鲜时，在 $D_{pert}$、$\tau_i\in[0,\tau_{max}^i]$、传感器模型与迁移契约下，以概率 $\ge1-\alpha$（$\alpha=\alpha_f+\alpha_{gap}+\alpha_{other}$ 并集界）：(i)–(xx) 定理 53 结论保持；(xxi)–(xxv) 为融合膨胀/迁移契约/退化隔离/联邦不可放宽/分域报告的增量结论。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

## 9. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 仅读两个新鲜/通过布尔标志 + 版本号 + 延迟锁；不分配、不融合、不孪生 |
| 融合 AI-CI | $O(|S|\cdot n^3)$ | $O(|S|\cdot n^2)$ | $n$ 为状态维（典型 20-40），后场 1Hz/10Hz |
| CI 权重优化 | $O(K\cdot|S|\cdot n^3)$ | $O(|S|\cdot n^2)$ | $K=20$ 次梯度，后场；可选预计算查表 |
| 数字孪生残差 | $O(n^2)$ | $O(n^2)$ | 同指令步进，后场 |
| 保形证书拟合 | $O(n_{cal}\log n_{cal})$ | $O(n_{cal})$ | 离线一次性，上线前预注册 |
| Tube 膨胀 | $O(n^3)$ | $O(n^2)$ | 两次 Minkowski 和，后场 |
| 联邦标定聚合 | $O(M\cdot d_\pi)$ | $O(M\cdot d_\pi)$ | $d_\pi$ 极低维，分钟级 |
| 方向性 DP | $O(d_\pi)$ | $O(d_\pi)$ | 后场，对称噪声后保守投影 |
| 后场总预算 | 同 DHAS-WL-CD，融合+孪生+Tube $\le$ 动作决策周期预算 | 有界 | 联邦轮次分钟级，不阻塞动作决策 |

## 10. 新故障 f101-f105 处置表

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f101 融合冲突/欺骗 | 创新残差 $\nu_s^\top S_s^{-1}\nu_s>\chi^2$ | 隔离异常传感器；剩余模态不足则认证降级/抓地 | 不削 |
| f102 融合时序失配 | $\tau_{s,k}>\tau_{max}^s$ 或 $\tau_{fus}>\tau_{max}$ | 剔除过期观测；时序不可信则保守回退/停机 | 不削 |
| f103 虚实迁移击穿 | $r_t>\delta_{cert}$、锚点超时或 OOD 触发 | $G_{s2r}$ 关门，禁止新动作授权，保守回退/停机 | 不削 |
| f104 联邦标定中毒 | 局部 $R/\delta_{gap}$ 被恶意缩小或外参篡改 | 保守包络 + 信任域 + 异常拒绝，回滚上一安全版本 | 不削 |
| f105 传感器黑障 | 关键模态全部失效、$S_{use}=\varnothing$ | 抓地/停机，升级 STP-UNA 保护性停机 | 不削 |

## 11. 实验设计（E256-E265）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E256 基线与真实锚点 | 复现 FedDHAS-WL 基线 E246-E255（相同台账/延迟注入/预注册判据）；建立仿真、HIL、真机三层基线并量化 sim2real gap | 基线复现误差、gap 分布 | 原 E246-E255 记录、纯仿真基线 | 基线复现误差 $\le5\%$；三层结果分列且给出 gap；不允许用仿真替代真机结论 |
| E257 融合一致性与故障注入 | 注入偏置、外参失配、欺骗数据、丢帧、时钟漂移；对比 AI-CI 与朴素 EKF/单传感器 | 故障检出率、误拒率、融合 RMSE、$U_t$ 覆盖率 | 朴素 EKF、最佳单传感器 | 注入故障检出率 $\ge95\%$，误拒率 $\le5\%$，融合 RMSE 较最佳单传感器降 $\ge15\%$，安全内核零违反 |
| E258 年龄膨胀 CI 消融 | 延迟 $[0.05,0.5]$s、时钟漂移、未知互相关场景；对比无年龄膨胀、朴素独立假设 | $U_t$ 经验覆盖率、Tube 膨胀比、可用性、安全违规 | 朴素 EKF、无膨胀 CI | 名义 $1-\alpha_f=0.95$ 时经验覆盖 $\ge0.93$；安全违规零；可用性下降 $\le10\%$ |
| E259 保形迁移证书覆盖 | 按地形/载荷/速度分层预注册校准集与测试集；另设未见地形 OOD 测试 | 经验覆盖率、$\delta_{cert}$ 宽度、OOD 触发率 | 无证书/固定裕度 | 可交换测试集覆盖 $\ge1-\alpha_{gap}$（容差 0.02）；OOD 集必须触发 $G_{s2r}$ 关门且零不安全授权 |
| E260 域随机化/残差学习消融 | 有无 real-to-sim 残差学习、域随机化规模消融；检验 negative transfer | $\Delta_{real}$、迁移失败率、安全信用来源审计 | 无残差学习、纯仿真训练 | $\Delta_{real}$ 优于基线且统计显著；negative transfer 率 $\le5\%$；训练组件不得被记为安全信用 |
| E261 $G_{s2r}$ 时序与可用性 | 阈值/锚点间隔扫描，测 fail-closed 响应时延与触发后行为 | 响应周期数、误触发率、可用性损失、p99 热路径开销 | 无 $G_{s2r}$ | 关门响应 $\le1$ 控制周期；触发后 100% 不授权新动作；热路径增量 $\le$ 预注册预算（如 $0.1$ms） |
| E262 联邦融合/迁移标定共享 | $M=3/5/10$ 异构传感器配置；对比本地单独标定 vs 联邦保守包络 | 标定误差、Tube 非空率、可用性、放宽次数 | 本地单独标定、无 DP | 标定误差下降；任何机器人安全边界被放宽次数 $=0$；报告过保守度与可用性代价 |
| E263 f104 标定中毒 | 注入恶意缩小 $R$ / $\delta_{gap}$、篡改外参、合谋更新 | 拒绝率、回滚轮数、安全内核违规 | 无异常拒绝/无信任域 | 恶意更新拒绝 $\ge99\%$ 或回滚 $\le1$ 轮；安全内核零违反 |
| E264 端到端联合压力 | 多机协同 + 对抗延迟 + 传感器故障/欺骗 + 域漂移 + 联邦轮次；仿真/HIL/真机分别报告 | 严重事件率、任务完成率、抓地率、$\Delta_{real}$、安全内核零违反 | FedDHAS-WL 单机/联邦基线 | 严重事件较 FedDHAS-WL 降 $\ge20\%$；名义任务成功率下降 $\le10\%$；真机/HIL 结论须带证书与实测残差 |
| E265 资源/隐私/方向性 DP | 不同 $\varepsilon_{DP}$、模态数、状态维；测方向性 DP 后保守度膨胀与收敛速度 | 后场融合延迟、联邦轮延迟、保守度增量、收敛轮数 | 对称 DP 无方向投影 | 热路径与后场预算达标；方向性 DP 放宽安全边界次数 $=0$；给出隐私—保守度—收敛权衡曲线 |

## 12. 本轮最大风险

**本轮最大风险（一句话）**：保形迁移证书依赖校准集与部署分布的可交换性，而 $G_{s2r}$ 又用同一套融合观测与同源数字孪生比残差，一旦出现未覆盖的域漂移或传感器共模偏差，两者可能同时低估真实 gap，使系统在“证书已覆盖”的假象下继续授权动作。

**附加风险（新增）**：
1. 融合/年龄膨胀过度保守：高延迟/低冗余使 $U_t$ 迅速膨胀，$Tube_{SF}$ 变空触发 f95/降级，可用性下降；
2. 一致欺骗与故障误判：精心构造且彼此一致的伪观测可能通过创新门，过度松的认证降级门会削弱冗余约束；
3. 认证锚点稀缺：长时间移动任务中缺少安全静止/低速锚点，导致 $G_{anchor}$ 超时后持续保守降级；
4. 联邦包络随 $M$ 单调收缩：逐分量 max 包络被最保守机器主导，融合协方差与 $\delta_{cert}$ 上界单调变保守；
5. 真机校准成本：预注册真机样本不足时保形分位数偏宽/不稳，HIL 代理可能低估真实 gap；
6. 外参与时钟生命周期漂移：长期运行后时间同步/外参退化，缓慢漂移可能先于 OOD 检测触发。
<!-- ARTIFACT:END -->
