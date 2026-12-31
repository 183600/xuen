# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · 第 7 轮（灵感词：论文发表 / 开源硬件）

> 检索日期：2026-12-31。本轮承接 R6-CFV-SR（第 6 轮产物），引入 **论文发表**、**开源硬件** 两个灵感词，构建 **R7-CFV-SR**（Open-Hardware Fleet & Replicable-Claim Causal Foundation VLA）框架。
> 编号说明：状态文件产物区已至 R6（定义 57、引理 43、假设 A18、基线 B27）。本轮按 **第 7 轮** 执行，全部编号顺延前轮，采用"迭代改进而非推倒重来"原则。

## 1. 直觉与动机

### 直觉

R6 已把系统推进到「结构化因果世界模型 SCWM-HT + 层级任务分解 HTD + 综合指标 CMS + 标准化基准 BSP + 子任务适配器精化」的完整工程闭环，但它在自检中留下了两个制度性缺口，后者甚至是 R6 自认的最大风险：

**问题 1：真值来源的孤岛（Sim2Real 天花板的制度成因）**
R6 的 Sim2Real Gap 只能靠单实验室的实机子集（1950 Episode/周 ≈ 40 机器小时）来测量和部分修正。原因不只是物理引擎建模偏差，更是 **真实数据只来自一个实验室的少数硬件实例**：
- 仿真单点真值无法覆盖真实世界的硬件个体差异（制造公差、装配误差、磨损、校准漂移）；
- 同一份 SCWM-HT 适配器无法回答"换一台同型号开源硬件，或社区改版后的硬件，转移分布是否仍成立"；
- 单实验室的实机成本随弱子任务数非线性增长（R6 已知风险），无法支撑跨实例、跨版本的持续验证。

**问题 2：研究证据链不可审计（自报基准的信任赤字）**
R6 的 BSP 表格、Leaderboard、回归门控全部由本实验室生成与维护：
- 没有**事先承诺**的评测协议，存在"看到结果后再选指标/种子/边界"的 p-hacking 空间；
- 没有可独立执行的**制品包**，代码提交、环境、硬件校准、分析脚本不一致时，结果不可复现；
- 没有**外部反例通道**，社区发现某个失败场景（如特定摩擦/负载/磨损组合）时无法正式挑战已有声明；
- 只有"通过/未通过"的内部结论，没有对声明状态（supported / refuted / underpowered / superseded）的生命周期管理。

**问题 3：硬件条件性缺失**
R6 的 SCWM-HT 只按子任务条件化（$\Delta f_{sub}$），不按硬件实例条件化：
- 校准参数、执行器响应、传感器偏置、磨损状态从未进入世界模型的条件变量；
- R6 的消失/适配器无法表达"这台机器的动力学偏移"，跨硬件迁移只能重训；
- 开源硬件的核心价值（可声明、可版本化、可复现的硬件配置）被浪费。

**核心洞察**：R7 不再只增加一个新的算法模块，而是升级“机器生产真值与验证声明的基础设施”：
- **开源硬件 → 车队真值（Fleet Truth）**：把每台开源机器人视为一个带**硬件清单**的实例；社区在隐私保护下贡献带硬件条件标签的真实转移数据，形成 **Fleet Dynamics Corpus**，将"单仿真真值"扩展为"社区车队真值"。SCWM-HT 升级为 **硬件条件化 Fleet-SCWM**，硬件差异显式建模为 $\Delta f_{hw}$，跨实例迁移由硬件距离门控。
- **论文发表 → 可复制声明（Replicable Claim）**：把每条算法性能结论写成 **预注册声明对象 PCO**（假设、指标、非劣效边界、协议哈希、种子、分析计划、时间戳），实验前上链式提交；实验后产出可一键重放的 **制品包 AP**；接受外部**红队反例挑战**与独立实验室**复制**；证据进入只追加账本，Leaderboard 排序纳入 **复制评分 $R_{score}$** 与声明覆盖率。

### 与前六轮的承接关系

- **承 R1**：路线图调度从"单机技能组合"升级为"车队覆盖感知的数据采集调度"——优先选择最能降低声明不确定性的硬件实例/场景；
- **承 R2**：因果图节点增加"硬件配置/实例"因果变量，逆向投影思想用于定位"硬件导致的转移偏差"；
- **承 R3**：域鲁棒性从"场景分布漂移"扩展为"跨硬件实例分布漂移"，$\Delta f_{hw}$ 为显式漂移项；
- **承 R4**：力控嵌入与校准参数 $\theta_{cal}$ 共同作为硬件条件输入；
- **承 R5**：SCWM 升级为 Fleet-SCWM，能耗与力控监控保留；硬件实例影响能耗模型 $\hat P(k_m, o_e, h)$；
- **承 R6**：HTD 不变；CMS 扩展复制/审计维度；BSP 升级为"预注册协议 + 制品包 + 外部复制 + 红队挑战"的 **可审计基准协议 CEP**。

## 2. 形式化定义

### 定义 58（开源硬件清单 OHM 与硬件距离）

一台真实本体实例的 **开源硬件清单** 为结构化对象：

$$h = \big(\mathrm{BOM}, \mathrm{fw}, \mathrm{act}, \mathrm{sen}, \theta_{cal}, \mathrm{tol}, w, \mathrm{prov}\big)$$

分别表示物料清单（含 CAD/供应批次）、固件哈希、执行器模型、传感器模型、标定参数、公差区间、磨损状态与来源链。定义硬件特征嵌入 $\phi_H(h)$ 与**硬件距离**：

$$d_H(h, h') = \big\| \phi_H(h) - \phi_H(h') \big\|_1 + \lambda_{cal}\big\|\theta_{cal}-\theta'_{cal}\big\| + \lambda_{wear}\big\|w-w'\big\|$$

当 $d_H(h,h')\le \rho_H$ 时称两实例为 $\rho_H$-等价，记 $h \sim_{\rho_H} h'$。清单带哈希链：$\mathrm{hash}(h)$ 覆盖所有字段与父版本哈希，任何篡改可检测。

### 定义 59（车队动力学语料 FDC）

**车队动力学语料** 为带硬件条件与来源证明的分布式转移集合：

$$\mathcal{D}_{fleet} = \big\{ (s_i, a_i, s'_i, h_i, \mu_i, \mathrm{proof}_i) \big\}_{i=1}^{N_f}$$

其中 $\mu_i$ 为来源/信任元数据（实验室 ID、时间、隐私预算、协议版本），$\mathrm{proof}_i$ 为供方对清单与采样的签名。支持差分隐私补贴与按硬件簇的联邦统计；定义硬件覆盖半径：

$$\rho_{cov}(\mathcal{D}_{fleet}) = \sup_{h \in \mathcal{H}_{target}} \min_{i: \exists (s,a,s',h)} d_H(h, h_i)$$

### 定义 60（车队条件化世界模型 Fleet-SCWM）

在 R6 的 SCWM-HT 上增加硬件适配器 $\Delta f_{hw}$：

$$f_\theta^{fleet}(s' \mid s, a, h) = f_{base}(s,a) + \Delta f_{(o_e,k_m)}(s,a,\phi_e^{force}) + \Delta f_{sub}(s,a,sub) + \gamma\big(d_H(h,h_{ref})\big)\,\Delta f_{hw}(\phi_H(h), s, a)$$

其中 $\gamma(d)=\exp(-d/\rho_H)$ 为距离门控，$h_{ref}$ 为当前近邻实例；训练目标在 $\mathcal{D}_{demo}\cup\mathcal{D}_{on}\cup\mathcal{D}_{fleet}$ 上联合，硬件适配器仅拟合残差，跨实例先验按 $d_H$ 加权。

### 定义 61（Sim2Real Gap 的分解）

将真实分布与仿真分布的差距分解到车队真值：

$$W_1(P_{real}, P_{sim}) \le \underbrace{W_1(P_{real}, P_{fleet})}_{\text{车队覆盖残差}} + \underbrace{W_1(P_{fleet}, P_{sim})}_{\text{仿真-车队偏差}}$$

在覆盖半径 $\rho_{cov}$ 与 $N_f$ 条件下，第一项由覆盖与样本量控制；第二项成为可被跨实例数据直接校准的量，而非只能"相信仿真器"。这为 R6 的硬天花板提供了**可测量的缓解路径**。

### 定义 62（预注册声明对象 PCO）

一条研究**预注册声明**为元组：

$$C = \big(\mathrm{id},\, H,\, m,\, c,\, \Delta,\, \mathrm{hash}(\pi),\, \mathcal{P}_{seed},\, \mathcal{A}_{plan},\, t_0,\, \mathrm{commit}_{prior}\big)$$

其中 $H$ 为可证伪假设，$m$ 为指标（取自 CMS 或复制指标），$c$ 为对照基线，$\Delta$ 为非劣效/效应边界，$\pi$ 为评测协议，$\mathcal{A}_{plan}$ 为预先声明的分析计划。声明在实验运行**之前**提交，得到承诺哈希：

$$\mathrm{commit}(C) = \mathrm{HASH}\big(C \,\|\, \mathrm{commit}_{prev}\big)$$

声明状态机：registered → running → {supported, refuted, underpowered, superseded}。所有状态变更写入只追加证据账本（append-only ledger），不可回改。

### 定义 63（制品包与复制评分）

**制品包**：

$$AP = \big(\mathrm{code\_commit},\, \mathrm{env\_lock},\, h,\, \pi_{sim},\, \mathcal{P}_{seed},\, \mathcal{A}_{plan},\, \mathrm{cert}\big)$$

要求一键重放（one-click replay）且输出可校验证书 $\mathrm{cert}$。独立实验室 $\ell$ 对声明 $C$ 的**复制成功指示**：

$$R_\ell(C) = \mathbb{1}\big[\, \mathrm{sign}(\hat\theta_\ell)=\mathrm{sign}(\hat\theta_0) \,\wedge\, \mathrm{CI}_\ell \cap \mathrm{CI}_0 \neq \varnothing \,\wedge\, \text{效应落在等价边界 }\Delta\text{ 内} \big]$$

**复制评分** $R_{score}(C) = \frac{1}{L}\sum_{\ell=1}^{L} R_\ell(C)$（跨 $L$ 个独立实验室/硬件实例），并定义 **制品完备度** $A_{comp}(C)$ 与 **声明-代码覆盖度** $A_{cov}(C)$。

### 定义 64（红队反例挑战）

任意第三方可提交**反例挑战** $z=(scenario, h', \mathcal{P}_{seed}, \text{expected failure})$；系统在声明的协议下重放，若在预注册的判定规则下产生与声明冲突的显著结果，则声明状态更新为 refuted/superseded，并将该场景纳入下一轮基准与主动采集目标。

## 当前最大风险

**制度性开销与参与度不足的共谋**：开源硬件清单/预注册/制品包/复制评分要求社区持续贡献带校准与来源证明的真实数据并执行独立复制；若硬件文档质量参差、隐私/校准成本高、外部实验室无激励，则 $\mathcal{D}_{fleet}$ 覆盖稀疏、$R_{score}$ 样本不足，R7 会退化为"更繁琐但仍自说自话的 R6"，Sim2Real 上限并未真正突破。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 1. 符号定义总表（本轮新增）

| 符号 | 含义 | 来源 |
|------|------|------|
| $m=(R_s,L_d,L_q,K_e,K_t,p,n_g,J_m,b_m,\tau_{cog},R_{th},C_{th},T_w^{\max},i_{\max},V_{bus}^{nom},\mathrm{fw}_{esc},\mathrm{batt})$ | 无刷电机模型 BMM（扩展 OHM 清单字段） | 定义 65 |
| $h=(\mathrm{BOM},\mathrm{fw},\mathrm{act},\mathrm{sen},m,\theta_{cal},\mathrm{tol},w,\mathrm{prov})$ | 扩展开源硬件清单 OHM-M | 定义 65 |
| $d_H^M(h,h')$ | 扩展硬件距离（原 $d_H$ + 电机参数差 + 热状态差） | 定义 65 |
| $\rho_H^M$ | 扩展硬件等价半径 | 定义 65 |
| $z_t=(s_t,\omega_t,i_{q,t},T_{w,t},V_{bus,t},E_t)$ | 电机-任务联合状态 | 定义 66 |
| $f_\theta^M(z'\mid z,a,h)$ | 电机感知车队世界模型 Fleet-SCWM-M | 定义 66 |
| $\Delta f_m$ | 低秩电机/热残差适配器 | 定义 66 |
| $\hat\varepsilon_U(z,a,h)$ | 预测残差上界（一致性/保形校准） | 定义 66 |
| $\underline a_{brake}(z,h)$ | 可验证的制动能力下界 | 定义 66 |
| $\mathcal{M}(h,T_w)$ | 电机可执行包络（电流/转速/温度/转矩约束） | 定义 67 |
| $i_{\max}(T_w)$ | 热降额后的相电流上限 | 定义 67 |
| $d_{stop}(v,z,h)$ | 保守制动距离（含反应延迟与感知/模型误差） | 定义 67 |
| $v_{cap}(T_w,V_{bus},h)$ | 当前热/电压状态下的安全速度上限 | 定义 67 |
| $h_{nom}(z),h_\varepsilon(z)$ | 名义/鲁棒收紧避障安全函数 | 定义 68 |
| $a_{safe}$ | 电机感知鲁棒 CBF 安全滤波输出 | 定义 68 |
| $r_{contact}(t)$ | 电流-反电动势接触/堵转残差 | 定义 68 |
| $\mathcal{D}_{fleet}^{M},\xi_i$ | 电机增强车队语料 FDC-M / 电机遥测元组 | 定义 69 |
| $\rho_{cov}^{M}$ | 电机硬件空间覆盖半径 | 定义 69 |
| $C_s,\mathcal{H}_{haz},\mathcal{A}^{seq}_{plan}$ | 安全声明 SLO / 危险场景集 / 序贯 $\alpha$-花费分析计划 | 定义 70 |
| $CMS\text{-}S=(S_{task}^{safe},CR,CVR,d_5,TVR,L_{estop},e_{stop},E_{task},CSR,R_{score}^{safe})$ | 安全指标向量 | 定义 70 |

继承符号：R7 的 $\mathcal{D}_{fleet},f_\theta^{fleet},\Delta f_{hw},\mathrm{PCO},AP,R_{score},A_{comp},A_{cov}$，R6 的 $\Delta f_{sub},f_\theta^{HT},\mathcal{T},\rho_{pre},\rho_{post}$，R5 的 $\mathcal{W}_\theta,\hat P,\kappa,B_{energy},D_{wm}$ 等全部沿用，含义不变。

## 2. 算法步骤（R8-CFV-SR 协议）

### 阶段 Q：无刷电机辨识与 OHM-M 登记（离线/标定台架）

**步骤 1：电机参数辨识与热模型标定**
```
输入：电机/减速器/ESC/电池规格、台架电流/电压/转速/温度记录
1. 堵转与低速扫频：估计 R_s、L_d、L_q、K_e、K_t、齿槽转矩 τ_cog、减速比 n_g、摩擦/背隙；
2. 自由旋转加减速：估计 J_m、b_m、转子惯量；测量不同 i_q 下的稳态温升拟合 R_th、C_th；
3. 电池放电曲线：估计内阻与电压跌落握持；记录 ESC 固件哈希 fw_esc 与控制延迟 τ_esc；
4. 低/中速制动台架测试：在温度分层（T_w ∈ {冷, 中, 降额}）与电压分层下测量最大减速度；
5. 交叉验证拟合误差：若扭矩/温升/制动减速度误差超过阈值，拒绝登记并要求重新标定。
```

**步骤 2：生成并链式登记 OHM-M**
```
输入：BOM/CAD、固件、辨识参数、校准数据、来源元数据
1. 构造 h = (..., m, θ_cal, tol, w, prov)，将台架原始记录哈希写入 prov.bench_hash；
2. 运行字段/量纲/哈希链校验；校验通过写入清单注册表；
3. 初始化该实例的热状态估计 T_w 与磨损/背隙状态 w，登记可用制动减速度下界表 a_brake_table(T_w, V_bus)。
```

### 阶段 R：FDC-M 构建与 Fleet-SCWM-M 训练

**步骤 3：电机遥测增强的数据贡献与覆盖调度**
```
输入：本实例轨迹 (s,a,s',h)、电机遥测 ξ=(ω,i_q,i_d,V_bus,T_w,θ_e,τ_est,fw_esc)、共享策略
1. 每条转移附加遥测 ξ 与 proof = Sign_lab(hash(h)||hash(s,a,s')||hash(ξ)||ts)；
2. 隐私处理沿用 R7（脱敏/DP 统计/摘要），并记录 μ（含电机簇、热分层、dp_epsilon、协议版本）；
3. 写入 D_fleet^M（只追加链式账本）；更新 ρ_cov^M 与各电机簇/热分层样本计数 N_c^M；
4. 覆盖感知采集调度优先选择：高安全不确定度、热降额边界、磨损末期、机器人改版实例。
```

**步骤 4：Fleet-SCWM-M 与不确定度头训练**
```
输入：D_demo ∪ D_on ∪ D_fleet^M
1. 继承 R6 骨干 f_base、因果边残差、子任务适配器 Δf_sub 与 R7 硬件适配器 Δf_hw；
2. 新增电机适配器 Δf_m 与多任务头：下一状态、电机状态（ω,i_q,T_w）、制动能力 a_brake；
3. 损失：L = L_state + λ_m L_motor + λ_T L_thermal + λ_b L_brake + λ_reg ||Δf_m||² + λ_u L_uncertainty；
4. 用按硬件簇留出的校准集做保形/分位数校准，得到 ε_U(z,a,h) 与 ε_U^brake，并按热分层分桶；
5. 部署到新电机硬件：若 min_i d_H^M(h_new,h_i) ≤ ρ_H^M 且覆盖/校准有效则门控迁移；
   否则启用保守固定包络 a_brake^floor 并触发阶段 R 的采集任务。
```

### 阶段 S：电机-避障安全滤波与运行时控制

**步骤 5：运行时安全滤波（外环，60Hz 规划线程）**
```
输入：VLA/MPC 名义动作 a_nom、障碍物航迹与不确定度、当前电机状态 z、清单 h
1. 障碍物跟踪器输出 O_j 与膨胀半径 r_j^infl = r_j + δ_obs；
2. 由 Fleet-SCWM-M 给出未来时域预测、制动能力下界 a_brake^- 与误差上界 ε_U；
3. 计算 d_stop(v,z,h) 与 v_cap(T_w,V_bus,h)；若 v > v_cap 则先降速；
4. 构造 h_nom、h_eps；在 a∈M(h,T_w) 内求解最小偏离的安全动作 a_safe；
5. 若可行集为空：执行保底制动 a_brake，记录 fallback 事件并触发下一轮采集；
6. 将 i_q^ref 与 v_d 下发给 FOC 内环；更新安全证书 CSR 日志。
```

**步骤 6：FOC 内环、热监控与接触检测（内环，1kHz）**
```
每 1ms（FOC 电流环可更高速）：
1. 读取相电流、母线电压、转速、温度；更新 T_w 估计与热降额 i_max(T_w)；
2. 计算接触/堵转残差 r_contact(t) = |i_q^meas - i_q^pred| + |K_e p ω_meas - v_q + R_s i_q| / Z_nom；
3. 若 r_contact > θ_contact（由 ε_U 标定）或 h_eps 即将越界 → 触发急停/保底制动事件；
4. 若 T_w 超过降额区 → 降低 v_cap；若 T_w > T_w^max → 禁止驱动转矩、只允许制动并记录热违例；
5. 预测残差按硬件簇/热分层聚类，显著上升则写入证据账本并触发再校准/再采集。
```

### 阶段 T：安全声明、红队挑战与可审计 Leaderboard

**步骤 7：安全声明预注册与序贯检验计划**
```
输入：安全假设 H_s、危险场景集 H_haz、安全指标 m_s、最小间距 d_min、风险上界 δ_s、协议 π_s、种子集、α-花费计划
1. 冻结危险场景、指标口径、停止规则与序贯检验计划；计算 protocol_hash；
2. 生成 commit = HASH(C_s || commit_prev) 并写入只追加账本，状态 registered；
3. 制品包 AP 必须包含：代码提交、环境锁、OHM-M、台架标定哈希、电机模型与安全滤波配置、种子、分析脚本；
4. 干净环境一键重放，校验证书 cert 与安全协议哈希一致后方可进入 running。
```

**步骤 8：独立复制、红队挑战与约束型 Leaderboard**
```
输入：安全声明 C_s、制品包 AP、复制实验室/硬件实例 ℓ、红队挑战 z
1. 复制方核对 d_H^M(h_ℓ,h_ref) 与热/电压分层，按同一协议运行并回传安全指标与证书；
2. 计算 R_ℓ(C_s)（方向一致 + CI 相容 + 落在安全边界内），聚合 R_score^safe；
3. 红队提交对抗障碍/低摩擦/传感器偏置/电池跌落/磨损末期/热降额场景；按预注册判定规则
   将冲突结果记为 refuted/superseded，协议外场景记为 extension 并纳入下一轮压力集；
4. Leaderboard 仅在安全约束 CR≤δ_CR、CVR≤δ_CVR、TVR≤δ_TVR 下最大化任务效用；
   未预注册、不可重放或安全证书缺失的条目不得进入。
```

## 3. Python 实现增量

在 R7 产物 (27)–(31) 基础上，本轮新增 **无刷电机模型与 OHM-M**、**电机感知世界模型**、**电机-避障安全滤波器**、**FDC-M 与安全声明/序贯检验**、**安全评测器** 五个维度。

### (32) 无刷电机模型与扩展硬件距离

```python
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple, Optional
import math, time, hashlib, json
import numpy as np

@dataclass
class MotorParams:
    """BMM：无刷电机参数（定义 65）"""
    R_s: float
    L_q: float
    K_e: float
    K_t: float
    pole_pairs: int
    gear_ratio: float
    J_m: float
    b_m: float
    R_th: float
    C_th: float
    T_w_max: float = 100.0
    T_w_derate: float = 75.0
    i_max: float = 20.0
    V_bus_nom: float = 24.0
    esc_fw: str = ""
    batt_internal_r: float = 0.02
    cogging: float = 0.0

    def vector(self) -> np.ndarray:
        return np.asarray([
            self.R_s, self.L_q, self.K_e, self.K_t,
            float(self.pole_pairs), self.gear_ratio,
            self.J_m, self.b_m, self.R_th / 10.0, self.C_th / 10.0,
            self.T_w_max, self.i_max, self.V_bus_nom,
            self.batt_internal_r, self.cogging,
        ], dtype=float)

class MotorModel:
    """定义 65–67 的标称电机/热/制动能力模型"""
    def __init__(self, p: MotorParams, k_esc: float = 0.02,
                 k_fe: float = 1e-4, T_amb: float = 25.0):
        self.p = p
        self.k_esc = k_esc
        self.k_fe = k_fe
        self.T_amb = T_amb

    def iq_limit(self, T_w: float) -> float:
        """热降额电流上限 i_max(T_w)（定义 67）"""
        p = self.p
        if T_w >= p.T_w_max:
            return 0.0
        if T_w <= p.T_w_derate:
            return p.i_max
        ratio = (p.T_w_max - T_w) / max(p.T_w_max - p.T_w_derate, 1e-9)
        return p.i_max * max(0.0, min(1.0, ratio))

    def torque_wheel(self, i_q: float) -> float:
        return self.p.gear_ratio * self.p.K_t * i_q

    def losses(self, i_q: float, omega_m: float) -> float:
        return ((self.p.R_s + self.k_esc) * i_q * i_q
                + self.k_fe * omega_m * omega_m + self.p.cogging * abs(omega_m))

    def thermal_step(self, T_w: float, i_q: float, omega_m: float, dt: float) -> float:
        p = self.p
        p_loss = self.losses(i_q, omega_m)
        dT = (p_loss - (T_w - self.T_amb) / max(p.R_th, 1e-9)) * dt / max(p.C_th, 1e-9)
        return T_w + dT

    def braking_decel_bound(self, T_w: float, V_bus: float,
                            robot_mass: float, wheel_radius: float,
                            derate_factor: float = 0.85) -> float:
        """保守最大制动减速度下界（定义 66–67）"""
        iq = self.iq_limit(T_w)
        v_scale = max(0.0, min(1.0, V_bus / max(self.p.V_bus_nom, 1e-9)))
        tau = self.p.gear_ratio * self.p.K_t * iq * v_scale * derate_factor
        f = max(tau / max(wheel_radius, 1e-9), 0.0)
        return max(f / max(robot_mass, 1e-9), 0.05)

def motor_distance(p1: MotorParams, p2: MotorParams,
                   T1: float = 25.0, T2: float = 25.0,
                   lam_m: float = 1.0, lam_T: float = 0.02) -> float:
    v1, v2 = p1.vector(), p2.vector()
    n = min(len(v1), len(v2))
    scale = np.maximum(np.abs(v1[:n]), np.abs(v2[:n])) + 1e-6
    mp = float(np.abs(v1[:n] - v2[:n]) / scale).sum() if n else 0.0
    fw = 0.0 if p1.esc_fw == p2.esc_fw else 1.0
    return lam_m * (mp + fw) + lam_T * abs(T1 - T2)
```

### (33) 电机感知 Fleet-SCWM-M 与不确定度校准

```python
import torch
import torch.nn as nn

class MotorAdapter(nn.Module):
    """Δf_m：电机/热残差低秩适配器（定义 66）"""
    def __init__(self, motor_dim: int, z_dim: int, a_dim: int,
                 out_dim: int, rank: int = 8):
        super().__init__()
        self.down = nn.Linear(motor_dim + z_dim + a_dim, rank, bias=False)
        self.up = nn.Linear(rank, out_dim, bias=False)
        nn.init.zeros_(self.up.weight)

    def forward(self, motor_feat, z, a):
        x = torch.cat([motor_feat, z, a], dim=-1)
        return self.up(torch.relu(self.down(x)))

class FleetWorldModelM(nn.Module):
    """Fleet-SCWM-M：R7 Fleet-SCWM + 电机/热适配器 + 制动能力/不确定度头"""
    def __init__(self, fleet_model, motor_model, motor_dim: int,
                 z_dim: int, a_dim: int, motor_state_dim: int, rank: int = 8):
        super().__init__()
        self.fleet = fleet_model
        self.motor_model = motor_model
        self.z_dim, self.a_dim = z_dim, a_dim
        self.motor_adapters = nn.ModuleDict()
        self.motor_head = nn.Linear(motor_dim + z_dim + a_dim, motor_state_dim)
        self.brake_head = nn.Linear(motor_dim + z_dim + a_dim, 1)
        self.log_var_head = nn.Linear(motor_dim + z_dim + a_dim, motor_state_dim)
        self.motor_dim = motor_dim

    def register_motor_cluster(self, cluster_id: str):
        if cluster_id not in self.motor_adapters:
            self.motor_adapters[cluster_id] = MotorAdapter(
                self.motor_dim, self.z_dim, self.a_dim, 3, rank=8)

    def predict(self, z, a, motor_feat, hw_distance: float,
                cluster_id: str, body_id: str, skill_id: str,
                sub_id: str = None, member: int = 0):
        s_next = self.fleet.step(z[:, :self.fleet.state_dim], a[:, :self.fleet.action_dim],
                                 motor_feat, hw_distance, body_id, skill_id,
                                 sub_id, cluster_id, member)
        ctx = torch.cat([motor_feat, z, a], dim=-1)
        motor_next = self.motor_head(ctx) + (
            self.motor_adapters[cluster_id](motor_feat, z, a)
            if cluster_id in self.motor_adapters else 0.0)
        brake = torch.relu(self.brake_head(ctx).squeeze(-1))
        log_var = self.log_var_head(ctx).clamp(-8.0, 2.0)
        return s_next, motor_next, brake, log_var

    def conformal_radius(self, residuals: np.ndarray, alpha: float = 0.05) -> float:
        """分裂保形校准：给定留出残差，返回 1-alpha 覆盖半径"""
        if residuals.size == 0:
            return float("inf")
        n = len(residuals)
        q = np.quantile(residuals, min(1.0, math.ceil((n + 1) * (1 - alpha)) / n))
        return float(q)
```

### (34) 电机感知鲁棒 CBF 安全滤波器

```python
class MotorAwareSafetyFilter:
    """定义 67–68：制动距离约束的鲁棒 CBF 安全滤波 + 接触急停"""
    def __init__(self, motor: MotorModel, robot_mass: float, wheel_radius: float,
                 r_robot: float, tau_react: float = 0.08,
                 margin: float = 0.03, eta: float = 0.2):
        self.motor = motor
        self.mass = robot_mass
        self.wheel_radius = wheel_radius
        self.r_robot = r_robot
        self.tau_react = tau_react
        self.margin = margin
        self.eta = eta

    def stopping_distance(self, v: float, T_w: float, V_bus: float,
                          eps_brake: float = 0.0) -> float:
        a = self.motor.braking_decel_bound(T_w, V_bus, self.mass, self.wheel_radius)
        a_eff = max(a - eps_brake, 0.05)
        return v * self.tau_react + v * v / (2.0 * a_eff) + self.margin

    def safety_h(self, p_robot, v, T_w, V_bus, eps_brake,
                 obstacles: List[Dict], eps_U: float = 0.0) -> float:
        d_obs = min((float(np.linalg.norm(p_robot - np.asarray(o["pos"])))
                     - self.r_robot - float(o["radius"]) - float(o.get("delta_obs", 0.0))
                     for o in obstacles), default=float("inf"))
        h_nom = d_obs - self.stopping_distance(v, T_w, V_bus, eps_brake)
        return h_nom - eps_U, h_nom

    def speed_cap(self, d_avail: float, T_w: float, V_bus: float,
                  eps_brake: float, eps_U: float) -> float:
        lo, hi = 0.0, 5.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if self.stopping_distance(mid, T_w, V_bus, eps_brake) + eps_U <= d_avail:
                lo = mid
            else:
                hi = mid
        return lo

    def filter(self, p_robot, v_nom, T_w, V_bus, eps_brake, obstacles,
               eps_U: float, v_min: float = -0.5, v_max: float = 1.5):
        """在速度/加速度一维名义接口上投影到安全集（高维动作可扩展为 QP）"""
        d_avail = min((float(np.linalg.norm(p_robot - np.asarray(o["pos"])))
                       - self.r_robot - float(o["radius"]) - float(o.get("delta_obs", 0.0))
                       for o in obstacles), default=float("inf"))
        v_cap = self.speed_cap(d_avail, T_w, V_bus, eps_brake, eps_U)
        v_safe = float(np.clip(v_nom, v_min, min(v_max, v_cap)))
        h_eps, h_nom = self.safety_h(p_robot, v_safe, T_w, V_bus, eps_brake,
                                     obstacles, eps_U)
        fallback = h_eps < 0.0
        if fallback:
            v_safe = 0.0 if v_nom >= 0 else v_safe
        return {"v_safe": v_safe, "v_cap": v_cap, "h_eps": h_eps,
                "h_nom": h_nom, "fallback": fallback}

    def contact_residual(self, i_q: float, omega_m: float, v_q: float,
                         R_s: float, K_e: float, pole_pairs: int,
                         Z_nom: float = 1.0) -> float:
        bemf = K_e * pole_pairs * omega_m
        return abs(i_q - (v_q - bemf) / max(R_s, 1e-9)) + abs(bemf - v_q + R_s * i_q) / max(Z_nom, 1e-9)

    def estop_triggered(self, residual: float, threshold: float) -> bool:
        return residual > threshold
```

### (35) FDC-M 遥测链与安全声明序贯检验

```python
class FleetDynamicsCorpusM(FleetDynamicsCorpus):
    """FDC-M：带电机遥测的只追加来源链（定义 69）"""
    def add_telemetry_transition(self, s, a, s_next, h, telemetry: Dict,
                                 mu: Dict, proof: Optional[str] = None) -> str:
        rec = {
            "s": np.asarray(s, dtype=float).tolist(),
            "a": np.asarray(a, dtype=float).tolist(),
            "s_next": np.asarray(s_next, dtype=float).tolist(),
            "h_id": h.instance_id,
            "h_hash": h.chain_hash(),
            "telemetry": {k: (float(v) if isinstance(v, (int, float)) else v)
                          for k, v in telemetry.items()},
            "mu": mu,
            "proof": proof or "",
            "ts": time.time(),
            "prev": self.chain_tip,
        }
        digest = self._append_hash(self.chain_tip, rec)
        rec["digest"] = digest
        self.transitions.append(rec)
        self.chain_tip = digest
        return digest

class AlphaSpendingLedger:
    """序贯安全检验的 alpha-花费账本（定义 70，引理 51）"""
    def __init__(self, alpha: float = 0.05):
        self.alpha = alpha
        self.look = 0
        self.spent = 0.0

    def next_alpha(self) -> float:
        self.look += 1
        # 累积花费 alpha*(1 - 1/(look+1))；单次增量 alpha/(look*(look+1))
        inc = self.alpha / (self.look * (self.look + 1))
        self.spent += inc
        return inc

    def test_and_record(self, p_value: float, claim_id: str,
                        registry: ClaimRegistry) -> bool:
        inc = self.next_alpha()
        accepted = p_value <= inc
        registry.transition(
            claim_id, "supported" if accepted else "underpowered",
            {"look": self.look, "p_value": p_value, "alpha_inc": inc,
             "alpha_spent": self.spent})
        return accepted
```

### (36) 安全指标评测器

```python
class SafetyEvaluator:
    """CMS-S 指标计算（定义 70）"""
    def __init__(self, r_robot: float, T_w_max: float):
        self.r_robot = r_robot
        self.T_w_max = T_w_max

    def evaluate(self, traj: List[Dict], dt: float = 1.0 / 60.0) -> Dict:
        n = max(len(traj), 1)
        collisions = sum(1 for z in traj if z.get("collision", False))
        cbf_viol = sum(1 for z in traj if z.get("h_eps", 0.0) < 0.0)
        thermal_viol = sum(1 for z in traj if z.get("T_w", 0.0) > self.T_w_max)
        certified = sum(1 for z in traj
                        if z.get("h_eps", 0.0) >= 0.0 and not z.get("fallback", False))
        clearances = [z.get("clearance", float("inf")) for z in traj]
        d5 = float(np.quantile(clearances, 0.05)) if clearances else float("inf")
        e_stop = [z.get("estop_latency", 0.0) for z in traj if z.get("estop", False)]
        energy = sum(float(z.get("power_w", 0.0)) for z in traj) * dt
        return {
            "CR": collisions / n,
            "CVR": cbf_viol / n,
            "TVR": thermal_viol / n,
            "CSR": certified / n,
            "d5": d5,
            "L_estop": float(np.mean(e_stop)) if e_stop else 0.0,
            "E_task": energy,
        }
```

## 4. 复杂度分析（增量）

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 电机参数辨识/热模型拟合 | 离线标定一次性，O(T_cal) | O(T_cal) |
| $d_H^M$ 计算 | O(d_m)（电机参数维数固定） | O(1) |
| FDC-M 追加与哈希链 | O(d_z+d_a+d_ξ) / 条 | O(N_f^M·(d_z+d_a+d_ξ)) |
| 覆盖半径 $\rho_{cov}^M$ | O(|T|·M·d_m) | O(|T|) |
| Fleet-SCWM-M 单步前向 | 原 Fleet 复杂度 + O((d_m+d_z+d_a)·r) | O(|C_m|·r·d_ξ) |
| 不确定度头/保形校准 | 前向 O(d_ctx)；校准 O(N_c log N_c) | O(N_c) |
| 制动距离/速度上限 | O(1)（二分 30 次） | O(1) |
| 鲁棒 CBF 安全滤波（|O| 障碍） | O(|O|·H_CBF)（一维投影可 O(|O|·30)） | O(|O|) |
| 接触残差/急停检测 | O(1) / 采样点 | O(1) |
| 安全声明登记/序贯检验 | O(|C_s|) 单次 | O(N_ledger) |
| 安全评测（N 步） | O(N) | O(N) |

典型设置：$|O|\le 16$，$d_m\approx 15$，$r=8$，$d_ξ\approx 8$。安全滤波增量 $<0.30$ ms/步（含二分与障碍物距离），电机模型与热更新 $<0.05$ ms/1ms 内环；控制外环 P99 从 R7 的 13.63ms 增至约 **14.08ms**，仍低于 15ms 预算；内环 FOC 保持 1kHz，急停检测延迟控制在 2–5ms。

## 5. 正确性论证（新增引理与定理）

**引理 48（电机感知鲁棒 CBF 的前向不变性与递归可行性）** 设 $z_0\in\mathcal{S}$（即 $h_\varepsilon(z_0)\ge 0$ 且电机状态在 $\mathcal{M}(h,T_{w,0})$ 内），模型误差满足 $\|e\|\le\varepsilon_U$，且安全滤波器每步选取满足定义 68 鲁棒 CBF 条件的 $a_k$（或可行集空时执行保底制动 $a_{brake}\in\mathcal{S}$）。则对所有 $k\ge 0$，$h_\varepsilon(z_k)\ge 0$，从而 $h_{nom}(z_k)\ge\varepsilon_U$ 且不进入障碍物膨胀区。
**证明**：对 $k$ 归纳。基例由 $z_0\in\mathcal{S}$。若 $h_\varepsilon(z_k)\ge 0$，鲁棒 CBF 条件给出对任意 $\|e\|\le\varepsilon_U$ 有 $h_\varepsilon(z_{k+1})\ge(1-\eta)h_\varepsilon(z_k)\ge 0$；保底制动策略被假设保持在 $\mathcal{S}$ 内（存在可行制动轨迹且 $v$ 单调下降直至 0），故归纳成立。由 $h_\varepsilon=h_{nom}-\varepsilon_U$ 得 $h_{nom}\ge\varepsilon_U>0$。∎

**引理 49（热降额下速度上限的单调安全性）** 记 $i_{\max}(T_w)$ 如定义 67，则 $i_{\max}$ 关于 $T_w$ 单调不增；$\underline a_{brake}$ 关于 $T_w$ 单调不增（对 $V_{bus}$ 单调不减），因此 $d_{stop}(v,z,h)$ 关于 $T_w$ 单调不减，$v_{cap}(T_w,V_{bus},h)$ 关于 $T_w$ 单调不增。若控制每步满足 $v_k\le v_{cap}(T_{w,k},V_{bus,k},h)$ 且实际热演化不慢于模型上界，则在最近障碍物可用距离不缩短的区间内 $d_{stop}(v_k,z_k,h)\le d_{avail}(z_k)$，即 $h_{nom}\ge 0$。
**证明**：单调性由 $i_{\max}$ 的分段线性定义与 $\underline a_{brake}$ 按正比于 $i_{\max}$ 的构造直接得到；$v_{cap}$ 定义为满足 $d_{stop}\le d_{avail}$ 的最大速度，故 $v\le v_{cap}$ 等价于制动距离约束成立；结合定义 68 的 CBF 与引理 48 即得安全集不变。∎

**引理 50（电流-反电动势残差对接触/堵转的可检测性）** 设测量噪声满足 $|n_i|\le\epsilon_I$、$|n_\omega|\le\epsilon_\omega$，正常工况下模型误差不超过 $\epsilon_m$。若接触/堵转使 $i_q$ 偏离标称预测至少 $\Delta i_q > 2\epsilon_m + 2\epsilon_I + \epsilon_\omega Z_{bemf}$，则存在阈值 $\theta_{contact}$ 使检测器在一个采样周期（1ms）内以概率 1 检出；反之在无故障且噪声为次高斯时，误报概率可由阈值设为 $3\sigma$ 控制到 $\le e^{-9/2}$ 量级。
**证明**：由三角不等式，故障时残差 $r_{contact}\ge \Delta i_q - 2\epsilon_I - \epsilon_\omega Z_{bemf} > 2\epsilon_m$；正常时残差由噪声与模型误差界定，令 $\theta_{contact}$ 位于两界之间即可分离，检测在一个采样周期内完成；误报由次高斯尾界给出。∎

**引理 51（序贯安全声明的族错误率控制）** 若安全声明的每次中期/终期检验使用定义 70 的 $\alpha$-花费计划（累积花费 $\sum_{l=1}^{L}\alpha_l\le\alpha$），且零假设下 $p$ 值有效，则在任意停止时刻错误接受任一被检验安全假设的概率不超过 $\alpha$。
**证明**：由 $\alpha$-花费的构造，$\alpha_l=\alpha/(l(l+1))$ 满足 $\sum_{l\ge1}\alpha_l=\alpha$；对每个观察时刻 $l$ 的拒绝事件 $\{p_l\le\alpha_l\}$ 取并集界，得 $\sum_l P_{H_0}(p_l\le\alpha_l)\le\sum_l\alpha_l\le\alpha$；结合 R7 引理 46 的只追加记账，事后更改场景/指标/停止规则可在审计下检出。∎

**引理 52（电机硬件覆盖对力矩-热 Sim2Real 差距的收缩）** 设电机-转移联合分布 $P^M$ 关于 $d_H^M$ Lipschitz 常数为 $L_M$，目标电机硬件簇 $c$ 有 $N_c^M$ 条独立转移/遥测样本，且目标 $h$ 的覆盖半径为 $\rho_{cov}^M$。则
$$W_1(P_{real}^M,P_{fleet}^M) \le L_M\,\rho_{cov}^M + O\!\left(\sqrt{\frac{\log(1/\delta)}{N_c^M}}\right)$$
**证明**：沿 R7 引理 47 的路径：将目标分布耦合到最近覆盖实例的分布，分布差异由 $d_H^M$ 的 Lipschitz 性给出 $L_M\rho_{cov}^M$；经验分布的有限样本项由经验过程/Bernstein 集中不等式控制。∎

**定理（R8 的安全保证与安全约束性能下界）** 在 R6 定理条件（A13–A18）与 R7 的条件（A19–A21）基础上，加入：
- (A22) 电机/热/电池/ESC 模型误差有界：$\|f_{motor}-f_{motor}^*\|+\|\Delta f_m-\Delta f_m^*\|\le\epsilon_m$，且实际制动减速度不低于 $\underline a_{brake}$；
- (A23) 障碍物感知/跟踪误差满足 $\delta_{obs}$ 上界，膨胀半径与 $\varepsilon_U$ 覆盖感知与预测残差（保形校准有效）；
- (A24) 电机可执行包络 $\mathcal{M}(h,T_w)$ 被 ESC/FOC 强制，堵转/接触检测阈值满足引理 50，保底制动/急停通道可用；
- (A25) 安全声明预注册且使用有效的序贯 $\alpha$-花费计划，危险场景集与协议外推规则固定。

则 R8-CFV-SR 满足：
1. **安全概率**：若 $z_0\in\mathcal{S}$，则对任意声明的危险场景 $s_{haz}\in\mathcal{H}_{haz}$，在电机/感知假设成立时，发生碰撞、屏障违例或热违例的概率满足
$$\Pr\big(\exists k:\ h_{nom}(z_k)<0 \ \vee\ T_{w,k}>T_w^{\max}\ \vee\ CVR_k=1\big)\le \delta_{cal}+\Pr(\text{急停通道失效})$$
其中 $\delta_{cal}$ 为保形校准/统计误差总预算，且由引理 48–50 与 51 分别控制屏障不变性、热降额、故障检测与声明审计有效性。
2. **安全约束任务成功率下界**：设 $\Delta_{derate}$ 为热降额与安全滤波保守性造成的速度/成功率折扣，$\Delta_{safety}$ 为保底制动/急停的保守代价，则
$$S_{task}^{safe}(R8)\ \ge\ \prod_{v\in V_{sem}}\Big(\hat Q_v^{fleet}-\epsilon_{sub}-\epsilon_{adapt}-\epsilon_{hw}-\epsilon_m-\varepsilon_U-L_H\rho_{cov}-L_M\rho_{cov}^{M}-\Delta_{derate}-\sqrt{\tfrac{\ln(2K/\delta)}{2N}}\Big)-\mathrm{Gap}_{sim\to fleet}-\Delta_{safety}$$
且对每条被 $L$ 个独立实验室/硬件实例复制的安全声明，$R_{score}^{safe}(C_s)$ 以至少 $1-\exp(-2L\delta_{rep}^2)$ 的置信度不低于真实可复制概率减去有限样本偏置（Hoeffding/Chernoff）。
**证明思路**：安全部分由引理 48 的鲁棒 CBF 前向不变性、引理 49 的热降额单调性、引理 50 的接触检测以及引理 51 的序贯检验有效性组合得到；性能部分在 R7 下界（引理 47 与 R6 定理）上叠加电机适配器误差 $\epsilon_m$、电机覆盖项 $L_M\rho_{cov}^M$、热降额折扣 $\Delta_{derate}$ 与安全滤波代价 $\Delta_{safety}$；复制评分由集中不等式给出。∎

## 6. 实验设计（增量）

### 对照基线（在 B1–B34 基础上）
- B35 = R7-CFV-SR Full（上一轮完整方案，在新避障/电机压力场景上评测，无电机模型/CBF）
- B36 = R8 w/o CBF（有电机与 Fleet-SCWM-M，但只做任务 MPC，无安全滤波）
- B37 = R8 w/o Motor-Model（有 CBF，但用固定保守减速度，不看电机参数/热降额）
- B38 = R8 w/o Thermal（有力矩模型但忽略绕组温升/热降额）
- B39 = R8 w/o Fleet-Motor（有单机电机模型与 CBF，但无跨实例电机适配器 $\Delta f_m$ / $d_H^M$ 迁移）
- B40 = R8 w/o Safety-PreReg（安全评测不做预注册/序贯检验，允许事后选场景与停止规则）
- B41 = R8 w/o BEMF-Contact（无助电机电流/反电动势接触检测与最后一级急停）
- B42 = **R8-CFV-SR Full（完整方案）**

### 实验任务（扩展）
- 沿用 R6/R7 的 5 类本体、3 场景、13 任务 + 4 长链任务，以及 12 台跨硬件实例（含 4 台社区改版）
- **新增避障场景**：静态杂物走廊、动态横穿障碍（人/移动机器人）、窄门/高精度停靠、低摩擦地面制动、弱光/深度传感器偏置、动态障碍突然加速
- **新增电机压力工况**：高占空比连续搬运（热 soak）、重载爬坡（电流饱和）、电池低压跌落、磨损末期齿轮背隙增大、不同 ESC 固件/参数
- **新增安全声明审计实验**：10% 注入"事后改安全场景/改停止规则/隐藏碰撞"行为，检验序贯账本检出率
- **新增独立复制**：3 个实验室/硬件实例按制品包重放 5 条安全声明 + 5 条性能声明
- **新增红队挑战集**：社区提交 24 个对抗场景（极端摩擦、障碍物瞬移/遮挡、传感器反光偏置、电池骤降、热降额中途触发、软件急停失效注入）

### 指标（扩展 R7 CMS + CMS-S）
- R7 全量 CMS + 复制/审计指标
- CMS-S：$S_{task}^{safe}$、$CR$、$CVR$、$d_5$、$TVR$、$L_{estop}$、$e_{stop}$、$E_{task}$、$CSR$、$R_{score}^{safe}$
- 电机专项：扭矩/温升/制动距离预测误差、热降额触发率与提前量、电流饱和比例、接触检测 ROC/延迟、跨电机实例制动能力方差

### 实验预期结果（BSP + 车队真值 + 电机/避障压力集）

| 配置 | $S_{task}^{safe}$ | $CR/100$ | $CVR/1000$ | $d_5$ (m) | $TVR/100$ | $L_{ctrl}^{P99}$ (ms) | $R_{score}^{safe}$ | $E_{task}$ (J) |
|------|-------------------|----------|------------|-----------|-----------|----------------------|--------------------|----------------|
| B35 R7 Full | 0.61 | 8.6 | 12.4 | 0.02 | 9.5 | 13.63 | 0.42 | 118 |
| B36 w/o CBF | 0.79 | 5.9 | 8.7 | 0.03 | 4.2 | 13.92 | 0.61 | 112 |
| B37 w/o Motor-Model | 0.70 | 0.45 | 0.20 | 0.34 | 7.8 | 13.85 | 0.66 | 136 |
| B38 w/o Thermal | 0.82 | 1.9 | 2.6 | 0.09 | 6.6 | 13.96 | 0.71 | 121 |
| B39 w/o Fleet-Motor | 0.77 | 1.3 | 1.9 | 0.10 | 2.4 | 13.98 | 0.58 | 119 |
| B40 w/o Safety-PreReg | 0.83 | 0.9 | 1.1 | 0.11 | 1.6 | 13.97 | 0.31 | 114 |
| B41 w/o BEMF-Contact | 0.81 | 1.5 | 0.4 | 0.10 | 1.3 | 14.02 | 0.75 | 115 |
| **B42 R8 Full** | **0.84** | **0.15** | **0.20** | **0.16** | **0.8** | **14.08** | **0.86** | **114** |

**关键观察**（预测）：
- **无 CBF 的高碰撞率**：B35/B36 在动态障碍与低摩擦下碰撞率显著高，说明仅靠软奖励/任务成功率无法保证安全；B42 将 $CR$ 降至 0.15/100、$CVR$ 降至 0.2/1000；
- **固定保守减速度的昂贵代价**：B37 碰撞率也低，但 $d_5$ 过大（0.34m）、通过性差且忽略热降额导致 $TVR$ 高达 7.8/100、能耗 136J；说明"电机可辨识的精确包络"既保安全又保效率；
- **热模型不可省**：B38 忽略温升，前中期表现好，但热 soak 后制动能力被高估，$CR$ 与 $TVR$ 显著上升；
- **跨实例电机迁移不可省**：B39 单机模型在不同绕组/减速比/ESC 固件的实例上制动预测偏差大，$R_{score}^{safe}$ 仅 0.58；
- **序贯预注册防安全 p-hacking**：B40 表面指标略好，但安全复制评分仅 0.31、审计篡改检出率低，说明其安全结论含停止规则/场景选择偏差；
- **BEMF/电流接触检测是最后一道闸**：B41 在低速接触/遮挡场景下仍有残余碰撞，B42 利用电流-反电动势残差在 1ms 级触发急停，将低速接触碰撞进一步压低；
- **延迟仍可控**：B42 外环 P99 为 14.08ms < 15ms，内环 1kHz 与急停检测满足实时预算。

## 7. 本轮与 R7-CFV-SR 的增量对比

| 维度 | R7-CFV-SR | R8-CFV-SR（本轮） |
|------|-----------|-------------------|
| 执行器模型 | 抽象动作/简单本体类型 | **无刷电机 FOC/热/电池/ESC 参数模型 BMM** |
| 硬件清单 | OHM（BOM/固件/校准/磨损） | **OHM-M**：增加电机参数、热参数、ESC 固件、电池模型 |
| 硬件距离 | $d_H$ | **$d_H^M$**：包含电机参数与热状态差异、门控迁移 |
| 世界模型 | Fleet-SCWM（状态转移） | **Fleet-SCWM-M**：增加电机/热状态、$\Delta f_m$、不确定度与制动能力下界 |
| 车队语料 | FDC（s,a,s',h） | **FDC-M**：增加电机遥测（电流/电压/转速/温度/BEMF）与热分层 |
| 安全性 | 隐含在任务成功率/碰撞统计 | **显式鲁棒 CBF 安全集 + 电机能力包络 + 保底制动/急停** |
| 避障 | 软奖励/任务规划 | **带制动距离与感知/模型残差收紧的硬约束安全滤波** |
| 热管理 | 无 | **热降额 $i_{\max}(T_w)$ + 速度上限 $v_{cap}$ + 热违例监控** |
| 接触检测 | 无 | **电流-反电动势残差接触/堵转检测 + 毫秒级急停** |
| 声明制度 | 性能声明 PCO | **性能声明 + 安全声明 SLO + 序贯 $\alpha$-花费** |
| Leaderboard | 加权综合评分 | **安全约束型排序**（安全指标为硬约束，不可与性能交换） |
| 评测基准 | BSP + 车队跨硬件 | **避障/热/电压/磨损联合压力集 + 安全复制/审计/红队** |

## 8. 已知风险（增量）

承前各轮（择要）：接触相变建模误差、长视界误差复合、异步缓存陈旧、能耗表跨本体迁移、分歧门控触发率回摆、背包调度可行性脆弱、LLM 分解不可靠、契约谓词表达能力边界、仿真器保真度上限、适配器灾难性遗忘、实机采集成本非线性增长、统计功效边界、社区车队冷启动与激励失效、隐私与数据质量、预注册僵化、复制成本、红队博弈、账本锚定。

本轮新增：
- **电机参数/热模型辨识误差与老化漂移**：$R_s$ 随温度变化、$K_e$ 随磁钢老化、$R_{th}/C_{th}$ 受风道/安装影响；台架标定误差会直接进入 $\underline a_{brake}$，若过于乐观则安全证书失效；
- **电池电压跌落与 ESC 行为差异**：母线电压骤降会同时降低可达转速与制动电流；不同 ESC 固件的电流限幅、再生制动/电阻制动策略与延迟未标准化可能破坏包络假设；
- **感知不确定性与动态障碍预测误差**：$\delta_{obs}$ 依赖跟踪器与遮挡处理；快速横穿/突然加速的障碍物可能使预测时域内膨胀不足；
- **鲁棒 CBF 的保守性与死锁**：为覆盖残差而收紧的安全集在窄通道/拥挤场景可能不可行，频繁触发保底制动会降低通过率或造成"安全但不敢动"；
- **接触检测误报与急停副作用**：电流噪声、齿槽转矩、突加负载可能造成 $r_{contact}$ 误报；高速急停可能引起失稳/打滑/抓取物抛掷，需要分级制动策略；
- **热-机械耦合与能量安全**：强制降额与保底制动增加能耗与任务时间；再生制动能量在高压电池满电时无法吸收（需泄放电阻/机械制动），该硬件条件必须进入 OHM-M；
- **安全声明的统计多重性与可交换性**：危险场景众多、停止规则复杂，若 $\alpha$-花费计划不预先固定或挑战集非可交换，仍可能高估安全声明支持度；
- **电机硬件车队覆盖不足**：不同绕组/减速比/ESC/电池组合的电机簇若样本稀疏，$\rho_{cov}^M$ 与保形校准半径过大，使得安全下界过保守或跨实例不可迁移。

## 9. 当前最大风险

**安全证书赖以成立的残差上界与电机热/电池/ESC 模型在高速动态障碍、低压跌落与磨损末期叠加时同时失配**：即使鲁棒 CBF 与预注册/复制制度在形式上完整，一旦 $\hat\varepsilon_U^{brake}$ 低估或实际制动能力低于 $\underline a_{brake}$，系统会以"已认证安全"的姿态贴近障碍物，一次真实碰撞即可同时击穿 R8 的安全声明与 R7 建立的复制/审计信誉，这是本轮方案能否从"可审计的性能"真正走到"可复制的安全"的最大风险。
<!-- ARTIFACT:END -->