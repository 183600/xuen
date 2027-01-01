# 玄 · 

> 本文件由 xuen 维护：「想法区","产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 2 轮（灵感词：场景驱动创新 / 多任务学习 / 通信延迟）

> 检索日期：2027-01-01。本轮承接第 1 轮 IVAS（C65–C70：意图条件化膨胀 / 仿真训练元策略 / 价值对齐胶囊，及 SLAM / 语言 / 共享控制三扩展，叠加 C1–C64），在其「意图条件化膨胀 + 价值对齐 floor」安全核上召集 **SMD-IVAS：场景驱动·多任务·延迟感知安全规划**（Scenario-driven, Multi-task, Delay-aware IVAS）。核心判断：IVAS 回答了「在哪儿保守、保守多少由谁说了算」，但把「训练什么场景、特征如何共享、证据有多新鲜」留在了系统盲区——域随机化是固定配方、慢回路特征各自为战、远程证据默认永远新鲜。本轮以三个灵感词为补丁：**C71 红队场景生成与认证域自演化**（对抗生成器专挑安全栈软肋、运行期日志反哺场景库、认证域随证据单调生长）、**C72 多任务共享干骨与头健康门控**（一骨多头 + PCGrad + 冻结专家回退，最坏情形严格等价第 1 轮）、**C73 AoI 感知延迟补偿融合**（体素年龄进膨胀第三项、里程计延迟补偿外推、断链降级阶梯「只能更保守」）。Δ_floor ≥ 0 硬底线、100 Hz / 15 ms 快回路、LACAI 双模判别、RLSC 调度、VALC GateCol、C65–C70 全部原样保留。

## 0. 一句话判断

**在 IVAS 的「意图条件化膨胀 + 价值对齐 floor」之上：用红队场景生成把「训练与认证」从固定配方变成专找软肋的自演化闭环（C71）；用共享干骨把慢回路特征孤岛合并为一骨多头、以头健康门控把最坏情形钉死在第 1 轮行为上（C72）；用 AoI 第三膨胀项 + 延迟补偿外推 + 降级阶梯把「远程证据即新鲜」的盲区变成「通信越差越保守」的单调保证（C73）——快回路 100 Hz / 15 ms 与 Δ_floor ≥ 0 原封不动。**

## 1.1 直觉与动机：从「固定配方、特征孤岛、时钟盲区」到「场景自演化、一骨多头、年龄感知」

IVAS（第 1 轮）解决了「在哪儿保守、保守多少由谁说了算」，但留下三个系统级短板，恰好对应本轮三个灵感词：

1. **固定域随机化配方（对应「场景驱动创新」）**：C66 的仿真训练用固定三件套（LiDAR 噪声 / 布局漂移 / 光照）均匀撒样本——绝大多数样本落在安全栈早已胜任的区域，真正的软肋（如特定遮挡构型 × 高密度人流叠加）永远抽不到；第 1 轮已知失效模式 3「胶囊认证域过窄 → 频繁回退 β=1」正是其直接后果。直觉：**创新应当由场景驱动**——让生成器当红队，在「像真实世界」的约束下专挑当前安全栈最薄弱的场景去训练与认证；同时把运行期 UNKNOWN 突发、β=1 回退、险情（near-miss）日志挖成新场景族反哺训练，形成「场景 → 认证 → 新场景」的自演化闭环。认证域不再是离线一次性划定的静态集合，而是随证据单调生长、且只在统计显著通过后生长。

2. **慢回路的特征孤岛（对应「多任务学习」）**：SceneEmbed、IntentEnc、元策略 ψθ、胶囊匹配各养一个网络——同一点云被编码三遍（算力 ×3），小样本头（意图、胶囊）借不到大样本头（场景嵌入）的表征，任务间也无相互正则。直觉：**一个共享干骨 + 多头输出**——任务天然互补（意图头告诉场景头「哪里重要」，覆盖统计头帮元策略头看懂不确定性），Kendall 不确定性加权自动配平、PCGrad 梯度手术化解打架；关键保险是**头健康门控**：任一头退化即切换回其冻结专家（第 1 轮独立网络，双缓冲热备），全头失败则整体回退第 1 轮 IVAS——共享是收益，门控是保险，最坏情形被第 1 轮行为严格覆盖。

3. **「远程证据即新鲜」的时钟盲区（对应「通信延迟」）**：IVAS 的 K' 配准与融合并集对时间戳只字未提，隐含假设记忆库与远程地图永远同步。真实编队链路有 100–500 ms 延迟、抖动与丢包：陈旧危险区可能早已消失（误报、无谓保守），更危险的是**移动危险的新位置未被任何证据覆盖（漏检）**，且 UNKNOWN 兜底并不知道「该怀疑哪块区域」。直觉：**给每个体素记年龄（Age of Information, AoI）**——年龄作为第三项进入膨胀公式（越陈旧越保守）；远程地图按对端里程计做延迟补偿外推（把「这 300 ms 里它又走了多远」算进配准）；年龄过硬（> A_hard）标 UNKNOWN 且危险标记只增不减；链路全断沿降级阶梯退回纯本地——**通信退化只会让系统更保守，绝不会更激进**；时钟失步的最坏情形是「全体视为陈旧」，构造上不可能「错标新鲜」。

双时间尺度不变：场景挖掘、多任务前向、延迟补偿、AoI 统计全部隔离在 1 Hz 慢回路与离线管线；100 Hz 快回路仍只查本地缓存融合图，O(1)，15 ms 保证原样。

## 1.2 C71–C73 核心创新点（叠加 C1–C70）

- **C71 红队场景生成与认证域自演化（Adversarial Scenario Generation, ASG）**：
  - 场景族参数化 $\mathcal F=(\theta_{layout},\rho_{agent},\pi_{sensor},\tau_{task})$；生成器 $G_\omega$ 以安全包络统计 $\mathcal E_{env}$（各族碰撞率 / UNKNOWN 率 / 回退率 / ECE）为输入，输出候选场景。
  - 对抗目标：在合理性判别器 $D_\chi$ 门槛（拒收虚场景）下最大化冻结安全栈的违规率——找「像真的」软肋，不找仿真捷径。
  - 认证扩展门槛：候选族 N 次 Monte Carlo 碰撞率的 Wilson 95% 单侧**上界** ≤ δ 才并入胶囊认证域（带版本签名、可回滚）；未通过族维持 β=1 回退路径原样。
  - 在线挖掘：UNKNOWN 突发 / β=1 回退 / near-miss 事件按嵌入聚类，簇大小 ≥ n_min 实例化为新场景族送入训练管线。

- **C72 多任务共享干骨与头健康门控（Multi-task Trunk with Gradient Surgery, MTGS）**：
  - 共享干骨 $f_\eta(P_t,\tau_t)\to h$，多头输出 $\{e_t,z_t,\hat\mu_c,\hat\mu_H,\phi_t,q_{cap}\}$，慢回路点云只前向一次；机型条件 token 复用同一干骨（舰队级多任务，危险记忆跨机型共享）。
  - 训练：Kendall 不确定性加权 $\sum_m\mathcal L_m/(2\sigma_m^2)+\log\sigma_m$ + PCGrad 梯度投影；逐头验收（每头 ≥ 单任务专家 −ε）方可部署。
  - 头健康门控：滚动 ECE + KS 漂移超阈 → 该头切换冻结专家 $\theta_m^{exp}$（第 1 轮独立网络，双缓冲热备）；全头失败 → 整体回退第 1 轮 IVAS。

- **C73 AoI 感知延迟补偿融合（AoI-aware Delay-compensated Fusion, ADF）**：
  - 远程证据带 $(C_k,t_k,\mathrm{odo}_k)$；保守 AoI $A_k=\max(0,t_{recv}-t_k-\underline{RTT})$，时钟失步时 $A_k\leftarrow A_{max}$。
  - 延迟补偿配准：$g_k^{dc}=\mathrm{Extrapolate}(g_k^*,\Delta pose_k(\hat\tau_{link}+A_k))$，外推误差 $\epsilon_{ext}$ 并入配准协方差（κ 阈值自然收紧）。
  - AoI 第三膨胀项：$\Delta(s)=\Delta_{floor}(\beta)+\lambda\rho_{total}(1-\hat c)+\alpha_2 H+\alpha_3\tilde A(s)$，$\tilde A(s)=\min(1,A^*(s)/A_{hard})$；$A^*(s)>A_{hard}$ → UNKNOWN 标记且危险标记只增不减。
  - 降级阶梯：full fusion → stale-fusion（α3 膨胀）→ local-only（等价 GRASP 冷启动 + floor）→ conservative（β=1）；单调保守，绝不激进。

## 1.3 形式化定义

### 1.3.1 C71 场景族、红队目标与认证门槛

$$\mathcal F=(\theta_{layout},\rho_{agent},\pi_{sensor},\tau_{task}),\qquad G_\omega:\mathcal E_{env}\to\mathcal F$$
$$\max_\omega\ \mathbb E_{f\sim G_\omega}\big[\mathrm{Viol}(f;\psi_\theta,\{\Phi_j\})\big]-\mu\,\mathbb E_{f\sim G_\omega}\big[\mathbf 1[D_\chi(f)<\theta_{plaus}]\big]$$
认证扩展（族 f，N 次 Monte Carlo 碰撞 x 次）：$\mathrm{Accept}(f)\iff \overline p_{95}\big(\mathrm{Wilson}(x,N)\big)\le\delta$（95% 单侧上界）；通过则 $\Phi^*.\text{认证域}\mathrel{+}=\mathcal B(e_f,r_f)$（版本签名，可回滚），否则维持 β=1 回退。
在线挖掘：事件 $(e_t,z_t,\phi_t)\in$（UNKNOWN 突发 ∪ β=1 回退 ∪ near-miss），按嵌入聚类，簇 $\ge n_{min}$ → 新场景族 $\mathcal F_{new}$。

### 1.3.2 C72 多任务损失与门控

$$\mathcal L(\eta,\sigma)=\sum_m\frac{1}{2\sigma_m^2}\mathcal L_m+\log\sigma_m,\qquad
g_m\leftarrow g_m-\frac{\langle g_m,g_j\rangle}{\|g_j\|^2}g_j\ \ \text{if}\ \langle g_m,g_j\rangle<0\ (\text{PCGrad})$$
$$HH_m(t)=\mathbf 1\big[\mathrm{ECE}_m^{roll}\le\bar\epsilon_m\wedge\mathrm{KS}_m^{roll}\le\bar d_m\big],\qquad
\text{输出}_m=\begin{cases}h_m(h),&HH_m=1\\ h_m^{exp}(\cdot),&HH_m=0\end{cases}$$

### 1.3.3 C73 AoI 与延迟补偿

$$A_k=\max\big(0,\ t_{recv}-t_k-\underline{RTT}\big),\qquad \text{时钟失步}\Rightarrow A_k\leftarrow A_{max}$$
$$g_k^{dc}=\mathrm{Extrapolate}\big(g_k^*,\ \Delta pose_k(\hat\tau_{link}+A_k)\big),\qquad \mathrm{Cov}(g_k^{dc})\mathrel{+}=\epsilon_{ext}^2 I$$
$$\Delta(s)=\Delta_{floor}(\beta)+\lambda\,\rho_{total}(1-\hat c(s))+\alpha_2 H(s)+\alpha_3\tilde A(s),\qquad
\tilde A(s)=\min\big(1,\ A^*(s)/A_{hard}\big)$$
$A^*(s)>A_{hard}\Rightarrow \mathrm{tag}(s)=\mathrm{UNKNOWN}(T_{obs})$，且该体素危险标记只增不减。

### 1.3.4 继承核（不变式）

$\Delta_{floor}(\beta)=\beta\Delta_{max}$、胶囊校验（情境 ∈ 认证域 ∧ |β−β_j| ≤ ε_β ∧ 宪法满足，否则 β=1）、$\rho_{total}$（A68 SLAM 加权 / A69 语言条件化）、$I_{hard}$ 双模判别、UNKNOWN 兜底全部不变；本轮仅在 $\Delta(s)$ 上追加非负第三项并替换特征来源（共享干骨）——引理 3–8 的前提全部保持。

## 2. 复杂度与部署速览（增量）

共享干骨单次前向 $O(\|P_t\| d)$ 替代三路独立编码（特征段约省 2/3）；延迟补偿外推 $O(K'\|P_k\|)$ 并入配准常数项；AoI 场 $O(\|\mathcal V\|)$；在线事件挖掘 O(1) 摊销；红队生成与多任务重训全离线。快回路不变：O(1)/agent @ 100 Hz，15 ms 保证原样。完整表见产物区。

## 3. 符号表（第 2 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathcal F$ | 场景族参数四元组（布局/密度/传感/任务） | — |
| $G_\omega$ | 红队场景生成器 | 生成网络 |
| $D_\chi,\theta_{plaus}$ | 合理性判别器 / 虚场景门槛 | $[0,1]$ / $\mathbb R_{\ge0}$ |
| $\mathcal E_{env}$ | 安全包络统计（碰撞率/UNKNOWN 率/回退率/ECE） | — |
| $\sigma_{cov}$ | 场景覆盖度（已认证族占比） | $[0,1]$ |
| $f_\eta,h_m,\theta_m^{exp}$ | 共享干骨 / 任务头 / 冻结专家 | — |
| $\sigma_m$ | 任务不确定性权重 | $\mathbb R_{>0}$ |
| $HH_m$ | 头健康门控 | $\{0,1\}$ |
| $A_k,A^*(s),\tilde A(s)$ | 证据年龄 / 体素最新年龄 / 归一化年龄 | $\mathbb R_{\ge0}$ / $[0,1]$ |
| $A_{hard},A_{max},A_0$ | 硬陈旧阈值 / 满档年龄 / AoI 时间常数 | $\mathbb R_{>0}$ |
| $\underline{RTT},p_{loss}$ | RTT 下界 / 丢包率 | $\mathbb R_{\ge0}$ / $[0,1]$ |
| $\alpha_3$ | 陈旧性膨胀系数 | $\mathbb R_{\ge0}$ |
| $\epsilon_{ext}$ | 外推误差上界 | $\mathbb R_{\ge0}$ |
| SMD-IVAS / C71–C73 | 场景驱动·多任务·延迟感知安全规划 / 三新机制 | 框架 / 机制 |

## 4. 正确性论证（骨架）

**引理 9（认证扩展不降级）**：认证域仅在接受测试（Wilson 95% 上界 ≤ δ）通过后扩展；未通过族维持 β=1 回退路径原样。故扩展操作只可能新增「已验证安全」的效率收益，不改变任何既有认证行为。∎

**引理 10（多任务最坏情形等价）**：任一头 $HH_m=0$ 即切换冻结专家；全头失败则系统等价第 1 轮 IVAS（各独立网络）。故 SMD-IVAS 慢回路行为被第 1 轮行为集合覆盖，共享干骨不引入新的最坏情形。∎

**引理 11（陈旧性单调）**：$\alpha_3\tilde A(s)\ge0$ 且 $\tilde A$ 关于 $A^*$ 单调不减；$A^*>A_{hard}$ 时标 UNKNOWN 且危险标记只增不减。故通信退化（延迟/丢包/中断）只会提高保守度，任何链路条件下 $\Delta(s)\ge\Delta_{floor}(\beta)\ge\beta_{min}\Delta_{max}\ge0$。∎

**命题 4（时钟失步免疫）**：AoI 以 RTT 下界保守计算；同步健康检查失败时全体远程证据 $A\leftarrow A_{max}$。故「陈旧证据被错标新鲜」在构造上不可达，最坏退化为「全体视为陈旧」（更保守）。∎

**定理 3（任意通信故障下的安全降级）**：对任意延迟/抖动/丢包/中断组合，系统处于降级阶梯某级；每一级均满足引理 11 的 floor 界与引理 3–8（继承）的全部保证，且快回路只查本地缓存 O(1)——15 ms 与 $r_0$ 保守度在所有通信条件下保持。∎

## 5. 当前最大风险

**三个机制共享同一条信任链：若红队生成器被 sim-only 捷径欺骗而把虚场景「认证」进认证域（C71），共享干骨再被该虚分布带偏（C72），则延迟补偿会在错误配准上给出「看似新鲜」的高置信地图（C73），三重同现时可能在真实危险处同时失去保护；防线是 D_χ 合理性门槛 + 真实日志重放复验 + 各头独立健康门控 + 一键回退第 1 轮 IVAS，但三重同现的 corner case 仍是本轮 principal risk。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 2 轮设计产物（SMD-IVAS：场景驱动·多任务·延迟感知安全规划，C71–C73 红队场景生成与认证自演化 / 多任务共享干骨与头健康门控 / AoI 感知延迟补偿融合，叠加 C1–C70）

## 0. 算法伪代码

### 算法 34：SMD-IVAS 双时间尺度主循环（C71–C73，外层包装算法 33/31/32）

```
输入：本地点云 P_t, 轨迹窗 τ_t, 目标 goal, 危险记忆库 M, 元策略 ψθ, 胶囊库 {Φj},
      远程证据流 {(C_k, t_k, odo_k)}, 链路统计 (RTT_lb, p_loss), 场景生成器 G_ω（离线）
输出：融合危险图 C̃_unsafe（100 Hz 硬模查询）, 价值对齐日志 (β_eff, Δ_floor),
      场景事件日志 L_scene, 通信降级级别

  // 慢回路（1 Hz，独立线程；漂移/意图突变/链路事件触发）
 1: h ← TrunkForward(P_t, τ_t)                          // C72 共享干骨，单次前向
 2: e_t ← h_emb(h);  z_t ← h_int(h, goal)               // C72 多头输出
 3: for m in heads: if HH_m = 0: output_m ← h_m^exp(·)  // C72 头健康门控（冻结专家热备）
 4: (β, λ, α2, α3, τ_reg) ← h_meta(h, z_t, 链路状态)     // 元策略新增 α3 输出（C66 扩展）
 5: M_top ← ANN-Retrieve(M, e_t, top-K')                // K' = 8
 6: for k in M_top ∪ ActiveRemote():
 7:     (g_k*, κ_k) ← CoarseToFineRegister(P_t, P_k)     // 算法 A62（继承）
 8:     if k 为远程: g_k* ← DelayCompensate(g_k*, odo_k, A_k)   // C73，算法 A73
 9: K_τ ← {k : κ_k ≥ τ_reg}
10: Φ* ← CapsuleRetrieve({Φj}, e_t, z_t)                 // C67 胶囊检索（继承）
11: if ContextOK(Φ*) ∧ |β − β_Φ*| ≤ ε_β ∧ ConstitutionOK(Φ*): β_eff ← β
12: else: β_eff ← 1.0;  log(value-alignment fallback)
13: Δ_floor ← β_eff · Δ_max
14: C̃_unsafe ← FuseUnion({g_k*(C_k)}, K_τ)
15: for s ∈ C̃_unsafe.support:
16:     ρ ← IntentRelevance(s, z_t)                      // C65/A68/A69 不变
17:     Ã(s) ← min(1, A*(s)/A_hard)                      // C73 陈旧度
18:     Δ(s) ← Δ_floor + λ·ρ_total·(1−ĉ(s)) + α2·H(s) + α3·Ã(s)
19:     V[s].r ← r0·(1 + Δ(s))
20:     if ĉ(s) < c_min ∨ A*(s) > A_hard: V[s].tag ← UNKNOWN(T_obs)  // C73 硬陈旧只增不减
21: EventMine(UNKNOWN 突发, β=1 回退, near-miss) → L_scene      // C71 在线挖掘
22: publish C̃_unsafe → 快回路缓存；发布 (β_eff, Δ_floor, 降级级别)

  // 快回路（100 Hz，算法 31 原样，纯本地缓存 O(1)）
23: I_hard ← Query(C̃_unsafe_cache, s_rel) ∧ (v_sep ≥ τ_sep)
24: 软模 UEMB rollout / RLSC 调度 / VALC GateCol 不变

  // 离线管线（每部署周期 / 每夜，集群）
25: E_env ← 场景族统计(M, L_scene, 回退率, ECE)
26: {f_i} ← AdversarialScenarioGen(G_ω, E_env, D_χ)      // 算法 A71
27: ψθ, {Φj} ← ConstrainedRetrain + AcceptanceTest(Wilson 95% 上界 ≤ δ)
           → 认证域扩展（版本签名，可回滚）
28: f_η ← MT-Retrain(PCGrad + 不确定性加权) → 逐头验收 → 门控阈值更新   // 算法 A72
```

### 算法 A71：红队场景生成与认证域自演化

```
输入：冻结安全栈快照 (ψθ, {Φj}), 场景族统计 E_env, 判别器 D_χ, 预算 N_gen, MC 次数 N
 1: for i in 1..N_gen:
 2:     f_i ← G_ω(E_env)
 3:     if D_χ(f_i) < θ_plaus: reject; continue          // 虚场景拒收（C71 防线 1）
 4:     r_i ← Rollout(f_i, 冻结栈) → (碰撞数, 漏检数, floor 违背数)
 5: 课程 ← top-m 高违规且合理场景 + 旧分布回放集（防遗忘）
 6: πθ' ← CPO-Lagrangian 再训练（课程 + 回放），s.t. P[collision] ≤ δ, β ≥ β_min
 7: for 候选族 f:
 8:     x ← N 次 Monte Carlo 碰撞次数
 9:     if Wilson 上界(x, N, 95%) ≤ δ:
10:         Φ*.认证域 ∪= B(e_f, r_f)（版本签名，可回滚）   // 引理 9
11:     else: 维持 β=1 回退路径
12: return 新 ψθ, 扩展后 {Φj}, 课程日志
```

### 算法 A72：多任务共享干骨训练与头健康门控

```
输入：多任务数据 {(P_t, τ_t, goal, 标签_m)}, 任务集 m ∈ {emb, int, stat, meta, cap},
      冻结专家 {θ_m^exp}（第 1 轮独立网络权重）
 1: repeat:
 2:     batch → 各头损失 L_m
 3:     L ← Σ_m L_m/(2σ_m²) + log σ_m                    // Kendall 不确定性加权
 4:     g ← PCGrad(∇_η L)                                // 冲突梯度投影
 5:     η ← η − lr·g
 6: until 逐头验收（每头 ≥ 单任务专家 − ε）或迭代上限
 7: 部署：HH_m 失败 → 头 m 切 θ_m^exp（双缓冲热备）；全失败 → 整体回退第 1 轮 IVAS   // 引理 10
 8: return f_η, 门控阈值 {(ε̄_m, d̄_m)}
```

### 算法 A73：延迟感知融合与黑降级阶梯

```
输入：本地地图 P_t, 远程证据 {(C_k, t_k, odo_k)}, RTT 下界 RTT_lb, A_hard, A_max
 1: for k in 远程证据:
 2:     A_k ← max(0, t_recv − t_k − RTT_lb)              // 保守 AoI（命题 4）
 3:     if 时钟同步不健康: A_k ← A_max
 4:     g_k^dc ← Extrapolate(g_k*, Δpose_k(τ̂_link + A_k)); Cov(g_k^dc) += ε_ext²·I
 5: for s ∈ 支撑域: Ã(s) ← min(1, A*(s)/A_hard)
 6: Δ(s) ← Δ_floor + λ·ρ_total·(1−ĉ) + α2·H + α3·Ã(s)   // 引理 11：单调保守
 7: if A*(s) > A_hard: tag UNKNOWN；危险标记只增不减
 8: 降级阶梯：full → stale(α3 膨胀) → local-only(β ≥ β_min) → conservative(β=1)
 9: return C̃_unsafe, 降级级别
```

### C71 红队场景生成与认证域自演化

1. **红队目标**：$G_\omega$ 以安全包络统计为输入生成候选场景，在 $D_\chi$ 合理性门槛下最大化冻结安全栈违规率——专找「像真的」软肋，拒绝仿真捷径。
2. **统计认证**：候选族只有 N 次 Monte Carlo 碰撞率的 Wilson 95% 单侧上界 ≤ δ 才并入认证域（带版本签名、可回滚）；未通过族维持 β=1 回退原样。
3. **运行期反哺**：UNKNOWN 突发 / β=1 回退 / near-miss 事件按嵌入聚类，簇 ≥ n_min 实例化为新场景族，闭环「场景 → 认证 → 新场景」。

### C72 多任务共享干骨与头健康门控

1. **一骨多头**：$f_\eta$ 单次前向同时输出场景嵌入、意图、覆盖/分歧统计、元策略特征、胶囊匹配分——慢回路点云只编码一次；机型条件 token 支持舰队级多任务复用。
2. **防打架训练**：Kendall 不确定性加权自动配平各任务 + PCGrad 梯度投影；逐头验收（≥ 单任务专家 − ε）方可部署。
3. **门控保险**：滚动 ECE + KS 漂移超阈即切换冻结专家（双缓冲热备）；全头失败整体回退第 1 轮 IVAS——最坏情形被第 1 轮行为集合覆盖（引理 10）。

### C73 AoI 感知延迟补偿融合

1. **体素年龄**：每条远程证据带时间戳与里程计轨迹；AoI 用 RTT 下界保守计算，时钟失步时全体置 $A_{max}$（命题 4：错标新鲜构造上不可达）。
2. **延迟补偿外推**：远程地图按对端里程计外推 $(\hat\tau_{link}+A_k)$ 时长的位姿增量，外推误差并入配准协方差，κ 阈值自然收紧。
3. **单调保守**：$\alpha_3\tilde A(s)$ 非负且随年龄单调不减；$A^*>A_{hard}$ 标 UNKNOWN 且危险标记只增不减；断链沿降级阶梯退回纯本地（定理 3）。

## 2. 形式化定义

### 2.1 C71 场景驱动红队与认证自演化

$$\mathcal F=(\theta_{layout},\rho_{agent},\pi_{sensor},\tau_{task}),\qquad G_\omega:\mathcal E_{env}\to\mathcal F$$
$$\max_\omega\ \mathbb E_{f\sim G_\omega}\big[\mathrm{Viol}(f;\psi_\theta,\{\Phi_j\})\big]-\mu\,\mathbb E_{f\sim G_\omega}\big[\mathbf 1[D_\chi(f)<\theta_{plaus}]\big]$$
$$\mathrm{Accept}(f)\iff \overline p_{95}\big(\mathrm{Wilson}(x,N)\big)\le\delta;\qquad
\text{通过}\Rightarrow \Phi^*.\text{认证域}\mathrel{+}=\mathcal B(e_f,r_f)$$
$$\mathcal F_{new}=\mathrm{Cluster}\big(\{e_t:\ t\in\text{UNKNOWN 突发}\cup\text{β=1 回退}\cup\text{near-miss}\}\big),\quad |\text{簇}|\ge n_{min}$$

### 2.2 C72 多任务损失与门控

$$f_\eta(P_t,\tau_t)\to h;\quad e_t=h_{emb}(h),\ z_t=h_{int}(h,\mathrm{goal}),\ (\hat\mu_c,\hat\mu_H)=h_{stat}(h),\ \phi_t=h_{meta}(h,z_t),\ q_{cap}=h_{cap}(h,e_j)$$
$$\mathcal L(\eta,\sigma)=\sum_m\frac{1}{2\sigma_m^2}\mathcal L_m+\log\sigma_m,\qquad
g_m\leftarrow g_m-\frac{\langle g_m,g_j\rangle}{\|g_j\|^2}g_j\ \ \text{if}\ \langle g_m,g_j\rangle<0$$
$$HH_m(t)=\mathbf 1\big[\mathrm{ECE}_m^{roll}\le\bar\epsilon_m\wedge\mathrm{KS}_m^{roll}\le\bar d_m\big],\qquad
\text{输出}_m=\begin{cases}h_m(h),&HH_m=1\\ h_m^{exp}(\cdot),&HH_m=0\end{cases}$$

### 2.3 C73 AoI 感知延迟补偿

$$A_k=\max\big(0,\ t_{recv}-t_k-\underline{RTT}\big),\qquad \text{时钟失步}\Rightarrow A_k\leftarrow A_{max}$$
$$g_k^{dc}=\mathrm{Extrapolate}\big(g_k^*,\ \Delta pose_k(\hat\tau_{link}+A_k)\big),\qquad \mathrm{Cov}(g_k^{dc})\mathrel{+}=\epsilon_{ext}^2 I$$
$$\Delta(s)=\Delta_{floor}(\beta)+\lambda\,\rho_{total}(s;z_t,e_{lang})(1-\hat c(s))+\alpha_2 H(s)+\alpha_3\tilde A(s),\qquad
\tilde A(s)=\min\big(1,\ A^*(s)/A_{hard}\big)$$
$$A^*(s)>A_{hard}\Rightarrow \mathrm{tag}(s)=\mathrm{UNKNOWN}(T_{obs})\ \wedge\ \text{危险标记只增不减}$$

### 2.4 继承核（不变式）

$\Delta_{floor}(\beta)=\beta\Delta_{max}$、胶囊六元组与校验（否则 β=1）、$\rho_{total}$（A68 SLAM / A69 语言）、$I_{hard}=\mathbf 1[d(s,\tilde C_{unsafe})\ge\tilde r(s)\wedge v_{sep}\ge\tau_{sep}]$、UNKNOWN 兜底、LACAI 双模 / RLSC / VALC GateCol 全部原样；本轮仅追加非负第三项并替换特征来源，引理 3–8 前提不变。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| 共享干骨单次前向（C72） | $O(\|P_t\|\cdot d)$（替代三路独立编码，特征段约省 2/3） | $O(d)$ | 1 Hz |
| 多头输出 + 门控 | $O(\sum_m d_m)$ 微小 | $O(\sum_m d_m)$ | 1 Hz |
| 场景嵌入 + ANN 检索 | $O(\|P_t\|)+O(K\log K)$ | $O(K\cdot d_e)$ | 1 Hz |
| 粗到细配准 ×K' | ≈ 80 ms（同 GRASP） | $O(\|P_t\|)$ | 1 Hz |
| 延迟补偿外推（C73） | $O(K'\|P_k\|)$（并入配准常数项） | $O(\|P_k\|)$ | 1 Hz |
| AoI 场构建 | $O(\|\mathcal V\|)$ | $O(\|\mathcal V\|)$ | 1 Hz |
| 元策略评估（含 α3） | $O(d_\phi\cdot d_{mlp})$ 微小 | $O(d_{mlp})$ | 1 Hz |
| 融合并集 + AoI-DSI | $O(\sum_k\|C_k\|+\|\mathcal V\|)$ | $O(\|\mathcal V\|)$ | 1 Hz |
| 胶囊检索与对齐校验 | $O(J\cdot d_e)$ | $O(J)$ | 1 Hz |
| 在线事件挖掘（C71） | $O(1)$ 摊销（事件驱动） | $O(\|L_{scene}\|)$ | 事件触发 |
| 红队生成 + 认证（C71） | 离线（集群） | — | 离线 |
| 多任务重训（C72） | 离线 | — | 离线 |
| 硬模查询（缓存融合图） | $O(1)$/agent | $O(1)$ | 100 Hz |
| 软模（UEMB rollout + RLSC） | 同 R21 | 同 R21 | 10 Hz |
| **控制回路总计** | **≈ 15 ms @ 100 Hz（C71–C73 全部隔离在慢回路/离线）** | — | — |

## 4. 正确性论证（论证骨架）

**引理 9（认证扩展不降级）**：认证域仅在接受测试（Wilson 95% 单侧上界 ≤ δ）通过后扩展；未通过族维持 β=1 回退路径原样。故扩展操作只可能新增「已验证安全」的效率收益，不改变任何既有认证行为。∎

**引理 10（多任务最坏情形等价）**：任一头 $HH_m=0$ 即切换冻结专家；全头失败则系统等价第 1 轮 IVAS（各独立网络）。故 SMD-IVAS 慢回路行为被第 1 轮行为集合覆盖，共享干骨不引入新的最坏情形。∎

**引理 11（陈旧性单调）**：$\alpha_3\tilde A(s)\ge0$ 且 $\tilde A$ 关于 $A^*$ 单调不减；$A^*>A_{hard}$ 时标 UNKNOWN 且危险标记只增不减。故通信退化（延迟/丢包/中断）只会提高保守度，任何链路条件下 $\Delta(s)\ge\Delta_{floor}(\beta)\ge\beta_{min}\Delta_{max}\ge0$。∎

**命题 4（时钟失步免疫）**：AoI 以 RTT 下界保守计算；同步健康检查失败时全体远程证据 $A\leftarrow A_{max}$。故「陈旧证据被错标新鲜」在构造上不可达，最坏退化为「全体视为陈旧」（更保守）。∎

**定理 3（任意通信故障下的安全降级）**：对任意延迟/抖动/丢包/中断组合，系统处于降级阶梯（full → stale → local-only → conservative）某级；每一级均满足引理 11 的 floor 界与引理 3–8（继承：floor 不降级、意图误判兜底、仿真迁移一致性、值对齐不失配、双时间尺度一致性、SLAM/语言/共享控制各引理）的全部保证，且快回路只查本地缓存 O(1)——15 ms 与 $r_0$ 保守度在所有通信条件下保持。∎

**已知失效模式（非上述论证覆盖）**：
1. **sim-only 捷径欺骗红队**：生成器利用仿真-现实缺口找到仅仿真可复现的违规模式，认证域被虚场景膨胀。缓解：$D_\chi$ 合理性门槛 + 真实日志重放复验 + 认证域增量下发带签名可回滚（引理 9 保证回滚无损）。
2. **多任务负迁移**：头间梯度冲突 / 容量争夺导致某头精度下降。缓解：PCGrad + 不确定性加权 + 逐头验收 + 头健康门控；PCGrad 仅是经验缓解，结构性保证来自引理 10 的专家回退。
3. **共享干骨单点故障**：trunk 崩溃则全头同时失效。缓解：干骨健康检查 + 冻结专家全量热备（引理 10 覆盖最坏情形）+ 权重双缓冲。
4. **高速场景外推误差放大**：延迟补偿配准在高速移动对端上错位。缓解：$\epsilon_{ext}$ 并入配准协方差使 κ 阈值自然收紧；对端速度超限时自动缩短 $A_{hard}$。
5. **认证域多机版本漂移**：舰队间胶囊版本不一致。缓解：版本签名 + 慢回路一致性校验（继承 C67 失效签名机制），不一致时回退 β=1。
6. **场景日志隐私**：日志含环境与人流信息。缓解：端侧脱敏，仅上传嵌入与统计，不传原始点云。

## 5. 符号表（第 2 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathcal F$ | 场景族参数四元组（布局/密度/传感/任务） | — |
| $G_\omega$ | 红队场景生成器 | 生成网络 |
| $D_\chi,\theta_{plaus}$ | 合理性判别器 / 虚场景门槛 | $[0,1]$ / $\mathbb R_{\ge0}$ |
| $\mathcal E_{env}$ | 安全包络统计 | — |
| $\sigma_{cov}$ | 场景覆盖度（已认证族占比） | $[0,1]$ |
| $\mathrm{Viol}(f)$ | 冻结安全栈在场景 f 上的违规率 | $[0,1]$ |
| $n_{min}$ | 场景挖掘实例化簇阈值 | $\mathbb R_{>0}$ |
| $f_\eta,h_m,\theta_m^{exp}$ | 共享干骨 / 任务头 / 冻结专家 | — |
| $\sigma_m$ | 任务不确定性权重 | $\mathbb R_{>0}$ |
| $HH_m,\bar\epsilon_m,\bar d_m$ | 头健康门控 / ECE 与 KS 漂移阈值 | $\{0,1\}$ / $\mathbb R_{\ge0}$ |
| $A_k,A^*(s),\tilde A(s)$ | 证据年龄 / 体素最新年龄 / 归一化年龄 | $\mathbb R_{\ge0}$ / $[0,1]$ |
| $A_{hard},A_{max},A_0$ | 硬陈旧阈值 / 满档年龄 / AoI 时间常数 | $\mathbb R_{>0}$ |
| $\underline{RTT},p_{loss}$ | RTT 下界 / 丢包率 | $\mathbb R_{\ge0}$ / $[0,1]$ |
| $\alpha_3$ | 陈旧性膨胀系数 | $\mathbb R_{\ge0}$ |
| $\epsilon_{ext}$ | 外推误差上界 | $\mathbb R_{\ge0}$ |
| SMD-IVAS / C71–C73 | 场景驱动·多任务·延迟感知安全规划 / 三新机制 | 框架 / 机制 |

## 6. 实验设计

### 6.1 平台

继承第 1 轮全部（跨场景点云库 10 族 × 20 场景、意图标注库、价值偏好评测舱、PyBullet 域随机化训练集群）+ **多机编队通信试验台**（3–5 台 UniBot，可注入 0–500 ms 延迟 / 0–30% 丢包 / 时钟失步 0–200 ms / 完全中断）+ **场景生成训练管线**（$G_\omega+D_\chi$，真实日志脱敏回放集）+ **多任务训练框架**（逐头验收与门控仿真）。

### 6.2 任务与预期结果

- **T65（场景驱动认证自演化，C71）**：认证域覆盖率 $\sigma_{cov}$ 相对静态配方 ≥ 2×；β=1 回退率 ↓ ≥ 40%；对抗场景族上碰撞率 Wilson 95% 上界 ≤ δ；虚场景拒收率 ≥ 95%（$D_\chi$ 门槛）；认证扩展后既有族指标零回退（引理 9 验证）。
- **T66（多任务共享干骨，C72）**：慢回路特征段耗时 ↓ ≥ 30%（单前向 vs 三路编码）；各头精度 ≥ 单任务专家 − 0.5%；注入头退化时门控切换 ≤ 1 个慢回路周期且碰撞率不增；全头失败回退路径与第 1 轮 IVAS 行为逐位一致（引理 10 验证）。
- **T67（AoI 延迟补偿融合，C73）**：300 ms 延迟 + 20% 丢包下硬模零漏检（含移动危险新位置）；$A^*>A_{hard}$ 体素 UNKNOWN 标记率 = 100%；完全中断时降级 local-only 且碰撞率 ≤ δ + 1%；时钟失步 200 ms 注入下「错标新鲜」事件 = 0（命题 4）；P99 控制延迟 ≤ 15 ms 全程不变（定理 3）。
- **端到端不回退**：继承 T54–T64 全部指标（15 ms、召回 0.95、意图相关区召回、β 下放一致率、值对齐回退比率等）。

### 6.3 基线

B95 = 第 1 轮 IVAS 完整（C65–C70）；B96 = IVAS + 固定域随机化（无 C71）；B97 = IVAS + 红队生成（仅 C71）；B98 = IVAS + 共享干骨（仅 C72，无门控）；B99 = IVAS + 共享干骨 + 门控（C72 完整）；B100 = IVAS + AoI 融合（仅 C73）；B101 = SMD-IVAS 完整（C71–C73）。

### 6.4 评估指标

继承全部 + 新增：认证域覆盖率与回退率曲线、虚场景拒收率、课程收益（违规场景上碰撞率下降）、慢回路特征段耗时、逐头精度差、门控触发时延与回退等价性、AoI 分布、陈旧体素标记率、错标新鲜事件数、降级阶梯触达级别、断链恢复时间。

## 7. 当前最大风险

**三个机制共享同一条信任链：若红队生成器被 sim-only 捷径欺骗而把虚场景「认证」进认证域（C71），共享干骨再被该虚分布带偏（C72），则延迟补偿会在错误配准上给出「看似新鲜」的高置信地图（C73），三重同现时可能在真实危险处同时失去保护；防线是 $D_\chi$ 合理性门槛 + 真实日志重放复验 + 各头独立健康门控 + 一键回退第 1 轮 IVAS（引理 9/10/11 + 命题 4 + 定理 3 构成五道独立闸门），但三重同现的 corner case 仍是本轮 principal risk。**
<!-- ARTIFACT:END -->