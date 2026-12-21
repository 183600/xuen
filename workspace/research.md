# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（灵感词：多机器人协作 / 数据集构建）

> 检索日期：2026-12-21。承接前人 EORL（双模异步感知、自适应数据配比门控、重构代价、安全护盾）与 FIP-ROL（意图条件化、痛点回退、少样本原型适配、表情/BC/模块契约）的积累，本轮首次把「单机」的 FIP-ROL 扩展到「多机协作 + 主动数据集构建」，提出 **CoDA-FIP**（Collaborative Dataset-Aware Few-shot Intent-guided Pain-point Reconfigurable Locomotion）。核心判断是：上一轮的最大风险——单机意图编码器在少样本下把模糊任务提示编码成「过度自信的错误意图」——在单机内几乎无法根治，因为单机只有一个观测视角、无法区分「真的确定」与「共同犯错」；而**多机器人协作恰好提供了同一任务的多视角独立证据**，可把意图从「单点估计」升级为「带分歧度的团队共识」。同时，**数据集构建**不应再是「被动收集成功轨迹」，而应成为闭环中的一等公民：多机在空间上分散、在时间上对齐的观测，能被主动挑选、联邦聚合、溯源校验，从而以更少样本覆盖更广的意图-地形-模式流形，并抑制原型污染。

## 本轮直觉与动机

- **多机器人协作的直觉**：一台轮足机器人过窄缝时，前向相机被遮挡、事件相机在低纹理处退化，单机痛点分数可能因模态分歧而误报或漏报；若同队另一台机器人从侧后方看到缝隙真实宽度，它的意图后验与痛点分数就是一份**独立证据**。协作的第一价值不是「一起搬东西」，而是**分布式证据融合**：把 N 个带噪后验融合成一个方差更小的共识后验，并用「分歧度」显式度量团队是否真的达成一致。协作的第二价值是**共享风险场**：一台机器人踩过的塌陷/打滑，可写入团队空间风险场，提前告警其他机器人。第三价值是**协同重构与角色互补**：避免全队在同一时刻一起切换机构模式导致能力真空或相互碰撞（例如侦察机保持轮式高速、运输机保持腿式稳定）。
- **数据集构建的直觉**：少样本原型网络的成败取决于支撑集 S 的「覆盖度」与「纯净度」。被动收集的成功轨迹往往集中在简单地形（长尾缺失），且失败/噪声片段会污染原型 μ_z。多机器人天然是一个**分布式数据引擎**：可主动选择「高不确定性 / 高新颖性 / 协作缺口」的片段入库，用联邦方式只共享嵌入而非原始数据（隐私 + 带宽），用溯源账本记录每条样本的来源机器人、传感器健康度、信任分与位姿，从而在聚合时做鲁棒加权与去噪。多机时间同步 + 相对位姿还带来一个单机没有的礼物：**多视角对齐数据**，可用跨视角对比学习得到对遮挡/光照更鲁棒的感知与意图表征。

## 本轮核心判断

1. **意图共识（Collaborative Intent Consensus）**：每台机器人 $i$ 先由本地 $e_\kappa^i$ 得到意图后验 $q_t^i(z)$ 与置信 $\rho_t^i$；在通信图 $\mathcal G_t$ 上做带信任权 $w_t^i$ 的对数线性意见池（log-linear opinion pool）融合 $q_t(z)\propto\prod_i q_t^i(z)^{w_t^i}$。分歧度 $d_t=\frac1N\sum_i \mathrm{KL}(q_t^i\Vert q_t)$ 作为**显式的团队不确定度**：分歧低→可自信协同重构；分歧高→触发意图重推与全队保守模式。这把上轮「单机过度自信」问题转化为可观测、可阈值的团队信号。
2. **团队风险场（Shared Pain Field）**：把各机痛点分数 $P_t^i$ 按其位姿投影到二维/三维占据栅格，形成带时间衰减的空间风险场 $\mathcal P_t(x)$；机器人模式决策条件化于「本地痛点 + 所在位置风险场值」。一台机器人发现的高风险状态可被全队复用，等价于把痛点探测的样本效率放大 N 倍。
3. **主动联邦数据集构建（Active Federated Dataset Construction）**：支撑集不再本地被动累积，而是由**样本价值函数** $V(\xi)=\alpha\,\text{uncert}+\beta\,\text{novelty}+\gamma\,\text{coord-gap}+\delta\,\text{success}-\text{redundancy}$ 驱动主动挑选；用单调次模覆盖函数做贪心选择，保证 $(1-1/e)$ 近似。共享时只上传**加噪嵌入与统计量**（差分隐私），中心做**信任加权截断均值**聚合得全局原型 $\mu_z$，抑制少数退化/恶意机器人对原型的污染；每条样本附**溯源账本**（机器人 id、传感器健康度、信任分、时间戳、相对位姿、代码/模型版本）。
4. **多视角对齐与跨视角对比**：利用多机同步帧/事件 + 相对位姿，构造跨视角正样本对，加入跨视角对比损失 $\mathcal L_{xview}$，使 $\phi_t$ 与意图表征对视角、遮挡、光照变化更鲁棒，并用几何一致性校验多机意图是否指向同一目标。
5. **协同重构与角色分配**：机构决策从「各机独立 argmax」升级为「带容量约束的联合分配」：$\sum_i\mathbb 1[m_t^i=m]\le \text{cap}_m$，并分配互补角色（侦察/运输/支援），奖励中加入协作代价 $C_{coord}$（碰撞风险、能力真空、通信开销），在保证「任一时刻至少一台保有稳定高速/稳定支撑模式」的前提下协同切换。
6. **通信感知与降级**：带宽预算、消息量化、丢包/时延均显式建模；通信中断时回退到本地意图后验并对陈旧共识施加惩罚（staleness penalty），避免「基于过期共识的自信决策」。

## 形式化框架

1. 机器人集合 $\mathcal R=\{1,\dots,N\}$，通信图 $\mathcal G_t=(\mathcal R,\mathcal E_t)$，消息预算 $B_{comm}$
2. 每机继承 FIP-ROL 的 $s_t^i=(o_t^i,E_t^i,p_t^i,m_t^i)$、双模编码 $g_\xi^i,h_\phi^i$、门控 $\alpha_t^i$、融合 $\phi_t^i$、痛点 $P_t^i$
3. 本地意图后验 $q_t^i(z)=e_\kappa^i(c_t,\tau_{t-w:t}^i,u^{cmd}_t)$，信任权 $w_t^i=\text{calib}(\rho_t^i,\text{health}_t^i)\in[0,1]$
4. 意图共识 $q_t(z)\propto\prod_{i\in\mathcal N_t}q_t^i(z)^{w_t^i}$，分歧 $d_t=\frac1{|\mathcal N_t|}\sum_i\mathrm{KL}(q_t^i\Vert q_t)$
5. 团队风险场 $\mathcal P_t(x)=\sum_i\kappa(x-x_t^i)\,\gamma_\tau^{\Delta t}\,P_t^i$，$\kappa$ 为空间核，$\gamma_\tau$ 为时间衰减
6. 协作数据集 $\mathcal D_t=\bigcup_i\mathcal D_t^i$，主动选择 $A_t\subseteq\mathcal C_t$（候选池），价值 $V(\xi)$，次模覆盖 $f(A)$
7. 联邦原型 $\mu_z=\mathrm{TrimMean}\big(\{w_t^i\bar\phi_z^i\}\big)+\mathcal N(0,\sigma_{dp}^2)$
8. 联合模式分配 $\{\mu_t^i\}\sim\pi_\theta(\cdot\mid\{p_t^i,\phi_t^i\},q_t,\mathcal P_t)$，约束 $\sum_i\mathbb 1[\mu_t^i=m]\le\text{cap}_m$
9. 协作奖励 $r_t=\sum_i r_t^i-\lambda_{comm}C_{comm}-\lambda_{coord}C_{coord}-\zeta\sum_i P_t^i$
10. 目标 $\max\mathbb E[\sum_t\gamma^t r_t]$，在联邦约束（原始数据不出本地）下联合优化

**下轮遗留**：
- 共识的「误差条件独立」假设在共享场景下失效，如何度量并缓解误差相关性（团队级校准）
- 非 IID 联邦数据（各机地形/传感器分布不同）下全局原型的偏置与个性化权衡
- 通信时延/丢包导致的「陈旧共识」与协同重构的时序安全
- 主动数据选择的探索-利用权衡与隐私预算 $\sigma_{dp}$ 的效用损失
- 协同角色分配的死锁/饥饿与异构机器人能力差异

**本轮最大风险**：意图共识的安全性依赖「各机器人误差条件独立」这一假设，而在共享环境中同一误导性视觉线索会让多机误差高度相关——此时对数池融合会把「共同犯错」放大为高置信度的团队错误意图，配合协同重构可能让整队在同一时刻切换到与真实地形不符的危险模式。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# CoDA-FIP: Collaborative Dataset-Aware Few-shot Intent-guided Pain-point Reconfigurable Locomotion

## 0. 算法正式定义

### 0.1 符号定义

| 符号 | 解释 |
|---|---|
| $\mathcal R=\{1,\dots,N\}$ | 轮足机器人团队（异构：不同传感器/机构配置） |
| $\mathcal G_t=(\mathcal R,\mathcal E_t)$ | 时刻 $t$ 的通信图，$\mathcal E_t$ 为可通信边 |
| $\mathcal N_t(i)=\{j:(i,j)\in\mathcal E_t\}$ | 机器人 $i$ 的邻居集合 |
| $B_{comm}$ | 每步每机通信预算（字节/消息数） |
| $\mathcal M=\{m_1,\dots,m_K\}$ | 机构模式空间（轮/腿/混合/蹲伏） |
| $\mathcal Z=\{z_1,\dots,z_L\}$ | 意图空间（高速巡航/穿越缝隙/负重平地/躲避障碍/缓慢通过） |
| $s_t^i=(o_t^i,E_t^i,p_t^i,m_t^i)$ | 机器人 $i$ 的状态 |
| $\phi_t^i=\alpha_t^i\phi_t^{evt,i}+(1-\alpha_t^i)\phi_t^{frm,i}$ | 融合感知特征（继承 FIP-ROL） |
| $q_t^i(z)\in\Delta(\mathcal Z)$ | 机器人 $i$ 的本地意图后验 |
| $\rho_t^i$ | 本地意图置信度 |
| $w_t^i=\text{calib}(\rho_t^i,\text{health}_t^i)\in[0,1]$ | 信任权（校准置信 × 传感器健康度） |
| $q_t(z)\propto\prod_{i\in\mathcal N_t}q_t^i(z)^{w_t^i}$ | 团队意图共识（对数线性意见池） |
| $d_t=\frac1{|\mathcal N_t|}\sum_i\mathrm{KL}(q_t^i\Vert q_t)$ | 团队意图分歧度 |
| $P_t^i=\text{MLP}_p([\delta_t^i;u_t^i;d^{bdy,i}_t;\iota_t^i])$ | 机器人 $i$ 的痛点分数 |
| $\mathcal P_t(x)=\sum_i\kappa(x-x_t^i)\gamma_\tau^{\Delta t}P_t^i$ | 团队空间风险场（时间衰减核密度） |
| $\mathcal D_t=\bigcup_i\mathcal D_t^i$ | 团队协作数据集（联邦，原始数据不出本地） |
| $\mathcal C_t$ | 候选样本池（待选片段） |
| $A_t\subseteq\mathcal C_t$ | 本轮主动选中的样本子集 |
| $V(\xi)=\alpha U+\beta Novel+\gamma Gap+\delta Succ-Red$ | 样本价值函数 |
| $f(A)=\sum_{u\in\mathcal U}\max_{\xi\in A}\mathrm{sim}(u,\xi)$ | 次模覆盖函数（原型空间覆盖） |
| $\mu_z$ | 全局意图原型（联邦聚合） |
| $\bar\phi_z^i$ | 机器人 $i$ 对意图 $z$ 的本地原型统计量 |
| $\sigma_{dp}$ | 差分隐私噪声尺度 |
| $\text{cap}_m$ | 模式 $m$ 的团队容量上限（协同约束） |
| $\text{role}_t^i\in\{\text{scout},\text{carrier},\text{support}\}$ | 机器人角色 |
| $C_{comm},C_{coord}$ | 通信代价与协作代价（碰撞/能力真空） |
| $r_t=\sum_i r_t^i-\lambda_{comm}C_{comm}-\lambda_{coord}C_{coord}-\zeta\sum_i P_t^i$ | 团队奖励 |
| $\tau_P,\tau_z,\tau_d$ | 痛点、意图置信、团队分歧阈值 |
| $\gamma$ | 折扣因子 |

### 0.2 算法步骤

**算法 1：CoDA-FIP 联邦协作训练**
```
输入：机器人团队 R、通信图序列 {G_t}、模式空间 M、意图空间 Z、
     联邦轮数 R_comm、本地步数 E_local、样本数 K_s、隐私尺度 σ_dp、
     阈值 τ_P, τ_z, τ_d、容量 cap_m
输出：各机 (g_ξ^i, h_φ^i, e_κ^i, π_θ^i, π_ψ^i)、全局原型库 {μ_z}、全局风险场

1. 初始化：各机本地模型；全局原型库 {μ_z}=∅；全局风险场 P(x)=0；溯源账本 L=∅
2. for 联邦轮 r = 1..R_comm do:
     a) 广播：中心下发 {μ_z}、全局意图先验 p(z)、模型版本号 v
     b) for 每个机器人 i ∈ R（并行）:
          - 本地 rollout：按算法 2 执行 E_local 步，收集
            {(s^i, φ^{evt,i}, φ^{frm,i}, α^i, q^i, P^i, μ^i, c^i, r^i, s'^i)}
          - 本地意图后验 q_t^i 与痛点 P_t^i 计算；按位姿把 P_t^i 投影进本地风险场增量
          - 主动样本选择：对候选池 C_t^i 计算 V(ξ)，按次模贪心选 A_t^i ⊆ C_t^i
          - 本地训练：PPO 更新 π_θ^i, π_ψ^i；更新 e_κ^i、MLP_p^i；
            损失 L = L_det + β L_consist + γ_r L_ratio
                   + λ_fs L_fs + λ_int L_intent + λ_p L_pain
                   + λ_bc L_bc + λ_expr L_expr + λ_xview L_xview
          - 计算本地原型统计量 φ̄_z^i 与样本计数 n_z^i
     c) 上行（隐私保护）：各机上传 {w_t^i φ̄_z^i + N(0,σ_dp^2)} 与计数、风险场增量；
        原始观测、原始轨迹、标签一律不出本地
     d) 中心鲁棒聚合：
          - μ_z ← TrimMean_i(w_t^i φ̄_z^i)（截断均值，抗退化/恶意机器人）
          - 全局风险场 P(x) ← 时间衰减累加各机增量
          - 溯源账本 L ← L ∪ {(robot_id, sensor_health, trust, ts, pose, ver, hash)}
     e) 一致性校验：若某机上报的原型与全局 μ_z 的偏差 > 3σ 且信任分低，标记可疑并降权
3. 返回各机模型与 {μ_z}, P(x), L
```

**算法 2：CoDA-FIP 在线协同执行（机器人 i）**
```
输入：本地观测 (o_t^i,E_t^i,p_t^i,m_t^i,c_t,u^cmd)、已训练模型、
     {μ_z}、全局风险场 P(x)、邻居消息、阈值 τ_P,τ_z,τ_d

1. 双模感知：φ^{evt,i}_t=g_ξ^i(Voxel(E_t^i))；φ^{frm,i}_t=RoIPool(h_φ^i(o_t^i))
2. 门控融合：α_t^i=σ(MLP([ψ^{evt,i};ψ^{frm,i}]))；φ_t^i=α_t^i φ^{evt,i}_t+(1-α_t^i)φ^{frm,i}_t
3. 本地意图：q_t^i(z)=e_κ^i(c_t,τ_{t-w:t}^i,u^cmd)；ρ_t^i=max_z q_t^i(z)
4. 通信（受预算 B_comm）：向 N_t(i) 发送量化后验 q_t^i（必要时仅发 top-k 意图与熵）
5. 团队共识：q_t(z)∝∏_{j∈N_t(i)} q_t^j(z)^{w_t^j}；
   分歧 d_t=mean_j KL(q_t^j‖q_t)；
   若消息陈旧（时延>τ_lag）则用本地后验替代并记 staleness 惩罚
6. 痛点：δ_t^i=‖φ^{evt,i}_t−φ^{frm,i}_t‖^2；P_t^i=MLP_p([δ_t^i;u_t^i;d^{bdy,i}_t;ι_t^i])；
   读取所在位置风险 P_t(x_t^i)
7. 安全门控：
   若 P_t^i>τ_P 或 d_t>τ_d 或 ρ_t^i<τ_z：
       冻结本地模式切换；向邻居广播高风险标记；必要时回退蹲伏/低速轮；
       若 d_t>τ_d 触发意图重推（用多视角/团队证据）
8. 协同模式分配（去中心化，基于共享 q_t、P_t(x)、角色）：
   求解带容量约束的联合分配 μ_t^i：
       max Σ_i u_i(m_i; φ_t^i,q_t,P_t(x)) s.t. Σ_i 1[m_i=m]≤cap_m，
       角色互补（scout 保持轮式高速、carrier 保持腿式稳定、support 蹲伏）
   若通信中断：用本地约束松弛 + 保守角色，退化为单机 FIP-ROL
9. 重构：若 μ_t^i≠m_t^i 且通过护盾/冷却/容量检查：m_{t+1}^i←μ_t^i，付 C_reconf
10. 控制：c_t^i=π_ψ^i(s_t^i,μ_t^i,q_t)；执行并观测
11. 本地在线数据记录（供后续主动选择）：写入候选池 C_t^i 与溯源信息
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 双模感知（每机） | $O(C_{evt}+C_{det})$ | $O(d_{det})$ | 与 FIP-ROL 同 |
| 本地意图后验 | $O(C_{int})$ | $O(L)$ | 轻量 GRU/Transformer |
| 后验量化/编码 | $O(L\log L)$ | $O(k)$ | top-k + 熵，受 $B_{comm}$ 限制 |
| 共识融合（每机） | $O(\|\mathcal N_t\|L)$ | $O(L)$ | 对数池 |
| 分歧度计算 | $O(\|\mathcal N_t\|L)$ | $O(L)$ | KL 求和 |
| 风险场查询 | $O(1)$（哈希栅格） | $O(\text{grid})$ | 局部窗口更新 $O(\text{cell})$ |
| 痛点探测 | $O(d_{pain})$ | $O(1)$ | |
| 协同模式分配 | $O(N K\log K)$ | $O(NK)$ | 容量约束可解耦为贪心/匈牙利近似 |
| 主动样本选择 | $O(\|\mathcal C_t\|\cdot K_s\cdot d)$ | $O(\|\mathcal C_t\| d)$ | 次模贪心，可分批 |
| 联邦聚合 | $O(N K_s d)$ | $O(N K_s d)$ | 截断均值 |
| 本地 PPO 更新 | $O(B(d_p+d_{det}+d_z))$ | $O(BT)$ | 与 FIP-ROL 同 |

单步在线总复杂度：$O(C_{evt}+C_{det}+C_{int}+\|\mathcal N_t\|L+NK\log K)$，主要开销仍是双模感知；共识与协同分配在 $N\le 5$、$L\le 8$ 时几乎可忽略，通信量经 top-k 量化后为 $O(k\log L)$。

### 0.4 正确性论证

**引理 1（独立误差下的共识方差缩减）**：设各机对数后验满足 $\log q_t^i(z^*)-\log q_t^i(z)=\Delta+\epsilon_i(z)$，$\epsilon_i$ 零均值、方差 $\sigma^2$、两两独立。则对数池共识的意图判别间隔方差为 $\sigma^2\sum_i w_i^2$；取均匀权 $w_i=1/N$ 时方差降为 $\sigma^2/N$，故共识错误概率随 $N$ 单调下降（Hoeffding 界）。

**证明**：对数池为 $\sum_i w_i\log q_t^i$，判别间隔是 $\epsilon_i$ 的加权和，方差按独立性可加；均匀权最小化 $\sum w_i^2$ 于 $\sum w_i=1$。$\square$

**引理 2（相关误差下的方差地板与分歧预警）**：若 $\epsilon_i$ 两两相关系数为 $\rho>0$，则共识间隔方差为 $\sigma^2(\rho+(1-\rho)/N)$，随 $N\to\infty$ 收敛到地板 $\rho\sigma^2$，**无法靠增加机器人消除**；此时团队分歧 $d_t$ 反而下降（各机一同犯错），因此单看 $d_t$ 会低估风险，必须辅以「跨视角几何一致性」与「模态独立性」校验。

**证明**：相关随机变量和的方差 $=\sum_i w_i^2\sigma^2+\sum_{i\ne j}w_iw_j\rho\sigma^2$，代入均匀权得 $\sigma^2/N+\rho\sigma^2(1-1/N)$。当误差同向，$q_t^i$ 彼此接近故 $d_t$ 小。$\square$

**引理 3（主动选择的次模近似）**：覆盖函数 $f(A)=\sum_{u\in\mathcal U}\max_{\xi\in A}\mathrm{sim}(u,\xi)$ 单调次模，贪心选择满足 $f(A_{\text{greedy}})\ge(1-1/e)f(A^*)$。

**证明**：标准覆盖函数次模性；贪心近似比 $(1-1/e)$。$\square$

**引理 4（鲁棒联邦聚合的原型误差界）**：若 $N$ 个上报中有比例 $\beta<1/2$ 为退化/恶意（原型偏差有界 $\|b_i\|\le B$），则坐标截断均值聚合的原型误差被 $O(B\cdot\beta)$ 约束，且当 $\beta$ 低于截断比例时偏差完全消除（击穿点 $\beta^\*$）。

**证明**：截断均值逐坐标丢弃最大/最小 $\lfloor\beta N\rfloor$ 个值，良性多数下被截断的极端值只可能来自异常机；误差界由剩余项的加权方差与 $B$ 给出。$\square$

**引理 5（协同重构的能力保持）**：若团队能力函数 $\text{Cap}(\{m^i\})$ 对「至少一台处于稳定模式」单调，且容量约束 $\sum_i\mathbb 1[m^i=m]\le\text{cap}_m$ 可行，则协同分配解满足 $\text{Cap}\ge\text{Cap}_{\min}$，避免全队能力真空。

**证明**：约束直接排除「全部切到同一高风险模式」；角色互补项保证 scout/carrier 至少各一。$\square$

**定理 1（联邦训练收敛）**：在本地目标 $L$-光滑、$G$-有界梯度、异构度 $\varepsilon$ 有界、隐私噪声方差有限的条件下，CoDA-FIP 的联邦平均以 $O(1/\sqrt{R_{comm}})$ 收敛到全局驻点邻域，邻域半径随 $\varepsilon$、$\sigma_{dp}$ 增大。

**证明**：FedAvg 标准收敛分析 + 截断均值的有界偏差（引理 4）+ 本地 PPO 无偏优势估计；主动选择只改变样本分布不改变梯度无偏性（重要性重加权）。$\square$

## 1. 算法设计细节

### 1.1 多机双模感知（继承 FIP-ROL）
- 各机事件编码 $g_\xi^i$、帧检测 $h_\phi^i$ 与门控 $\alpha_t^i$ 结构相同，但允许异构（不同相机型号、不同事件传感器），用模块契约的版本号 $v$ 标记。
- 跨机时间对齐：硬件时间戳 + 相对位姿 $T_t^{ij}$，误差 $>\tau_{max}$ 的样本不进入多视角对比，并降低其信任权。

### 1.2 意图共识与团队校准
- 本地后验 $q_t^i$ 经温度校准（temperature scaling）后，信任权 $w_t^i=\rho_t^i\cdot\text{health}_t^i$，health 由传感器退化检测给出。
- 共识用对数线性池，数值上用 log-softmax 加权求和再 softmax，避免下溢。
- 分歧 $d_t$ 用 KL 均值；另设**跨视角几何一致性** $\text{geo}_t$：多机把意图对应的目标点投影到共享地图，若各机指向的目标区域不重叠则判为「伪共识」，直接触发保守。
- 团队校准：在验证集上做 reliability diagram，对 $w_t^i$ 做保序回归，使「共识置信」与「共识正确率」对齐。

### 1.3 团队空间风险场
- 占据栅格 $G$（如 0.1m 分辨率），每次观测把 $P_t^i$ 以高斯核写入 $x_t^i$ 邻域，$\gamma_\tau$ 控制时间衰减。
- 查询时取机器人位置处的风险值 + 前向可达区域最大值，作为模式决策的额外条件；风险场随机器人移动滚动更新，低风险区域缓慢衰减。

### 1.4 主动联邦数据集构建
- 候选池 $\mathcal C_t^i$ 保存近期片段；价值函数四项：
  - 不确定性 $U$：意图后验熵 + 痛点方差；
  - 新颖性 $Novel$：到现有原型 $\mu_z$ 的最小距离；
  - 协作缺口 $Gap$：其他机器人覆盖不足的（意图,地形）格；
  - 成功度 $Succ$：轨迹是否成功（失败样本仅作痛点负样本，不进原型）。
- 次模贪心：每轮选使覆盖增益最大且 $V$ 超阈的片段，直到预算 $K_s$。
- 联邦上传：只传 $\bar\phi_z^i$ 的加噪统计量 + 计数 + 风险场增量；用安全聚合（secure aggregation）进一步防泄露。
- 溯源账本：记录每条样本的来源、版本、健康度、信任分，支持事后审计与「数据召回」（发现某机传感器故障时，可回溯并降权其历史贡献）。

### 1.5 多视角对齐与跨视角对比
- 正样本对：同一时刻、不同机器人、观测重叠区域的 $(\phi_t^i,\phi_t^j)$；
- 负样本：不同意图或不同地形的片段；
- 损失 $\mathcal L_{xview}=-\log\frac{\exp(\mathrm{sim}(\phi^i,\phi^j)/\tau)}{\sum_{k}\exp(\mathrm{sim}(\phi^i,\phi^k)/\tau)}$，仅在几何重叠且时间对齐时启用。

### 1.6 协同重构与角色分配
- 每机基于 $(\phi_t^i,q_t,\mathcal P_t(x))$ 产生模式偏好 $u_i(m)$；
- 集中式（有中心）用容量约束整数规划；去中心化用「拍卖/共识」近似：每机广播偏好，按优先级（风险高者优先）与容量贪心匹配；
- 角色：scout（轮式高速、探路）、carrier（腿式稳定、负重）、support（蹲伏、支援/充电）；
- 死锁避免：优先级 + 随机退避 + 超时强制保守，防止全队互相等待。

### 1.7 通信感知与降级
- 消息量化：后验取 top-k + 熵，或 8-bit 量化；带宽不足时只发「意图 top-1 + 置信 + 高风险标记」。
- 丢包/时延：超过 $\tau_{lag}$ 的共识视为陈旧，按 staleness 增大不确定性惩罚 $\zeta$，并回退到本地后验。
- 通信中断：退化为单机 FIP-ROL + 本地风险场缓存，恢复后做一次共识重同步。

### 1.8 联合损失
$$
\mathcal L=\underbrace{\mathcal L_{det}+\beta\mathcal L_{consist}+\gamma_r\mathcal L_{ratio}}_{\text{FIP-ROL 继承}}
+\lambda_{fs}\mathcal L_{fs}+\lambda_{int}\mathcal L_{intent}+\lambda_p\mathcal L_{pain}
+\lambda_{bc}\mathcal L_{bc}+\lambda_{expr}\mathcal L_{expr}
+\underbrace{\lambda_{xview}\mathcal L_{xview}}_{\text{多视角}}
+\underbrace{\lambda_{con}\mathcal L_{consensus}}_{\text{共识校准}}
$$
- $\mathcal L_{consensus}$：让共识后验与「多视角一致的真实意图」对齐，并对高分歧样本加权，鼓励模型学会「何时不该自信」。

## 2. 应用到轮足机器人多机场景

### 2.1 系统架构

```
机器人 i:
  帧 o_t^i ─→[h_φ^i]─→ φ^{frm,i}_t ┐
  事件 E_t^i ─→[体素化]─→[g_ξ^i]─→ φ^{evt,i}_t ┤
                                    ├─[门控 α_t^i]─→ φ_t^i ─┐
  本体 p_t^i ───────────────────────────────────────────────┤
  任务提示/指令/轨迹 ─→[e_κ^i]─→ q_t^i(z), ρ_t^i ──────────┤
                                                          ↓
  邻居后验 ─→[共识 q_t, 分歧 d_t] ───────────────────────→[协同模式分配]
                                                          ↓
  P_t^i ─→[团队风险场 P_t(x)] ──────────────────────────→[安全门控/护盾]
                                                          ↓
                                                       μ_t^i →[π_ψ^i]→ c_t^i
  本地候选池 C_t^i ─→[主动选择 V(ξ)]─→ A_t^i ─→[加噪统计]─→ 中心联邦聚合 → μ_z
```

### 2.2 在线协同执行伪代码

```python
def coda_fip_execute(robot, neighbors, globals_, tau_P, tau_z, tau_d, B_comm):
    phi_evt = robot.g_xi(voxel(robot.event_window))
    phi_frm = robot.h_phi(robot.frame)
    alpha   = sigmoid(robot.gate([robot.psi_evt, robot.psi_frm]))
    phi     = alpha * phi_evt + (1 - alpha) * phi_frm

    q_local = robot.intent_encoder(robot.task_cue, robot.tau_hist, robot.cmd)
    rho     = q_local.max()
    msg     = quantize(q_local, B_comm)              # top-k + 熵
    robot.broadcast(msg, neighbors)

    posteriors, weights = [q_local], [robot.trust(rho)]
    for j, q_j in robot.recv(neighbors):
        if robot.is_stale(j):                        # 时延 > tau_lag
            robot.add_staleness_penalty(j)
            continue
        posteriors.append(q_j); weights.append(globals_.trust[j])
    q_cons = log_pool(posteriors, weights)           # 对数线性池
    d_t    = mean_kl(posteriors, q_cons)
    geo_ok = robot.cross_view_consistency(q_cons, neighbors)

    delta = norm(phi_evt - phi_frm) ** 2
    P     = robot.pain_detector([delta, robot.u, robot.d_bdy, robot.iota])
    risk  = globals_.risk_field.query(robot.pose)

    if P > tau_P or d_t > tau_d or rho < tau_z or not geo_ok:
        robot.freeze_mode()
        robot.broadcast_risk(robot.pose)
        if P > tau_P and robot.is_risky_mode():
            robot.mode = "crouch"
        if d_t > tau_d:
            q_cons = robot.reinfer_with_team(q_cons)  # 多视角/团队证据重推

    mu = robot.joint_mode_assign(phi, q_cons, risk, neighbors)   # 容量约束+角色
    if mu != robot.mode and robot.shield_ok() and robot.capacity_ok(mu):
        robot.reconfigure(mu)
    c = robot.controller(robot.state, robot.mode, q_cons)
    robot.record_candidate(phi, q_cons, P, robot.mode, c)        # 供主动选择
    return c
```

### 2.3 部署要点
- 中心仅在训练/聚合期存在；在线执行可完全去中心化（ad-hoc 通信）。
- 通信频率与模式决策同频（5–10Hz），控制 $c_t$ 仍 100–1000Hz。
- 每机保留本地风险场缓存，通信中断时以缓存 + 本地后验降级运行。

## 3. 实验设计

### 3.1 消融实验

| 变体 | 协作共识 | 共享风险场 | 主动数据集 | 协同重构 | 多视角对比 | 预期效果 |
|---|---|---|---|---|---|---|
| B0 (单机 FIP-ROL) | 否 | 否 | 否 | 否 | 否 | 单机基线，意图过度自信风险高 |
| B1 + 共识 | 是 | 否 | 否 | 否 | 否 | 歧义意图下准确率提升，但相关误差下可能伪共识 |
| B2 + 风险场 | 否 | 是 | 否 | 否 | 否 | 少样本痛点泛化，摔倒下降 |
| B3 + 主动数据集 | 否 | 否 | 是 | 否 | 否 | 支撑集覆盖度提升，样本效率提升 |
| B4 + 协同重构 | 否 | 否 | 否 | 是 | 否 | 减少全队能力真空与相互碰撞 |
| B5 + 多视角对比 | 否 | 否 | 是 | 否 | 是 | 遮挡/光照下表征更鲁棒 |
| B6 (CoDA-FIP 完整) | 是 | 是 | 是 | 是 | 是 | 最佳：团队意图准确 + 数据高效 + 协同安全 |
| B7 (完整−几何校验) | 是 | 是 | 是 | 是 | 是 | 去掉跨视角几何一致性，验证「伪共识」危害 |

### 3.2 评估指标
1. 团队主指标：团队任务完成率、总能耗（J/m）、机构切换总次数、团队失效/碰撞次数、能力真空时长。
2. 意图指标：团队意图准确率、共识置信校准（ECE）、分歧-错误相关（高分歧是否真对应高错误）、伪共识率（相关误差下错误共识占比）。
3. 数据集指标：覆盖度（原型空间覆盖率）、多样性（有效意图-地形格数）、主动 vs 随机 vs 纯不确定性选择的样本效率、K∈{1,3,5} 下任务成功率、原型污染鲁棒性（注入 β 比例退化/恶意机器人后的原型误差）。
4. 协同指标：碰撞率、死锁次数、角色利用率、通信字节/步、丢包率 20%/40% 下性能保持。
5. 痛点指标：团队风险场 AUC、跨机痛点迁移收益、误报/漏报率。
6. 鲁棒性：运动模糊/强光/暗/遮挡/传感器噪声、异构传感器组合、sim-to-real 迁移损耗。
7. 隐私指标：$\sigma_{dp}$ 增大时的效用损失曲线、溯源召回正确率。

### 3.3 实验协议
- 仿真：Isaac Gym 多轮足平台，$N\in\{2,3,5\}$，$\mathcal M=\{$轮、腿、混合、蹲伏$\}$，$\mathcal Z=\{$高速巡航、穿越缝隙、负重平地、躲避障碍、缓慢通过$\}$。
- 团队任务：协同搬运、编队穿越狭窄通道、侦察-运输分工、塌陷区探索。
- 通信协议：带宽预算 $B_{comm}\in\{32,128,512\}$ B/步，丢包率 $\{0,0.2,0.4\}$，时延 $\{0,50,200\}$ ms。
- 相关误差注入：让多机共享同一误导性视觉线索（如反光造成的假缝隙），专门测试「伪共识」。
- 恶意/退化机器人：β∈{0.1,0.2,0.3} 的机器人上报偏移原型或噪声后验，测截断均值鲁棒性。
- 数据集协议：对比随机选择、纯不确定性、纯新颖性、完整 $V$；报告达到单机全样本性能所需样本数。
- 每设置 5 种子 × 100 episodes，95% bootstrap CI，Wilcoxon 配对检验。
- 真机：3–5 台开源硬件轮足样机，选装事件相机 + 帧相机 + 面部相机，ad-hoc 无线通信，人机指令自然语言/按键。

## 4. 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 相关误差/伪共识 | 共享误导线索使多机同向犯错，对数池放大为高置信团队错误 | 跨视角几何一致性校验、模态独立性检查、团队校准、高分歧/低几何一致时强制保守 | 强同源误导（如全场反光）仍可能骗过几何校验 |
| 陈旧共识 | 时延/丢包导致基于过期后验协同重构 | staleness 惩罚、超时回退本地、通信中断降级为单机 | 长时断连下的协同能力退化 |
| 非 IID 联邦数据 | 各机地形/传感器分布不同，全局原型有偏 | 个性化联邦（本地微调 + 全局先验）、按地形分层原型、EM 重加权 | 极端异构下个性化与共享的权衡 |
| 恶意/退化机器人 | 少数机器人污染原型或后验 | 信任加权截断均值、溯源召回、异常检测降权 | 高比例协同攻击（β 接近击穿点） |
| 协同死锁/饥饿 | 角色分配互相等待或某机长期不被选中 | 优先级 + 随机退避 + 超时强制保守 + 公平性约束 | 极端拥塞场景下的短时停滞 |
| 隐私-效用权衡 | 差分隐私噪声降低原型质量 | 安全聚合、自适应 $\sigma_{dp}$、隐私预算核算 | 强隐私需求下少样本性能下降 |
| 多视角对齐误差 | 时间戳/位姿误差导致错误正样本对 | 硬件同步、误差阈值剔除、鲁棒对比损失 | 高速运动下对齐残差 |
| 溯源账本膨胀 | 数据量增大后账本存储/查询开销 | 哈希链 + 分层索引 + 定期归档 | 长期运行存储成本 |

**当前方案最大风险**：意图共识的安全性依赖「各机器人误差条件独立」，而共享环境中同一误导性视觉线索会让多机误差高度相关——对数池融合会把「共同犯错」放大为高置信度的团队错误意图，配合协同重构可能让整队在同一时刻切换到与真实地形不符的危险模式；此时团队分歧 $d_t$ 反而偏低，唯有跨视角几何一致性与模态独立性校验能部分兜底。
<!-- ARTIFACT:END -->
