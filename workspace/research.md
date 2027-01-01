# 玄 · 

> 本文件由 xuen 维护：「想法区","产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 1 轮（灵感词：意图理解 / 仿真训练 / 价值对齐）

> 检索日期：2027-01-01。本轮承接第 22 轮 GRASP-DSI-ICD（C62–C64：危险记忆配准泛化、分歧驱动保守膨胀、创新胶囊提炼，叠加 C1–C61），在其双时间尺度骨架上召集 **IVAS：意图感知价值对齐安全规划**（Intent-aware Value-Aligned Safety）。核心判断：GRASP 把「何处危险」从每场景冷启动迁移为配准迁移，但仍把所有危险同等对待、用手调常数 α1/α2/τ_reg 决定保守度，缺乏「为何要在此处保守」的意图语义与「保守多少才符合人类偏好」的价值对齐。本轮以三个灵感词为补丁：**C65 意图感知危险加权**（危险按与当前意图的相关性差异化膨胀）、**C66 仿真训练安全元策略**（在 PyBullet 仿真中受约束 RL 训练膨胀参数与阈值，仿真迁移再下发）、**C67 价值对齐胶囊**（把人类安全—效率偏好 β 与宪法约束写入 ICD 胶囊，运行期校验后再下放）。LACAI 双模判别、RLSC 调度、VALC GateCol、15 ms 100 Hz 保证全部原样保留。

## 0. 一句话判断

**在 GRASP「配准迁移 + 分歧膨胀」的泛化安全核之上，叠加意图条件化的差异化膨胀、仿真训练的受约束元策略与价值对齐胶囊，把「无差别保守」收敛为「意图相关处更保守、无关处更高效、且下界由人类价值认证」——控制回路 100 Hz / 15 ms 原封不动，安全底线由 Δ_floor 硬下限兜底。**

## 1.1 直觉与动机：从「无差别危险」到「意图条件化、价值认证的差异化安全」

GRASP（第 22 轮）解决了两个瓶颈：新场景冷启动（配准迁移先验）与稀疏区遗漏（多源并集 + DSI 膨胀）。但其余三大局限直接对应本轮三个灵感词：

1. **无意图的等值危险（对应「意图理解」）**：DSI 的 $\tilde r(s)=r_0(1+\alpha_1(1-\hat c(s))+\alpha_2 H(s))$ 只与不确定性（覆盖、分歧）挂钩，与智能体要做什么无关。直觉：**危险的严重程度取决于它是否威胁当前意图**。靠近目标点/预计路径的碰撞比无关角落的碰撞严重得多。若能推断意图潜变量 $z_t$，按意图相关性 $\rho(s;z_t)$ 差异化膨胀，就能在保证安全底线的前提下减少「全速停止」式的过度保守，提升任务通过率。

2. **手调常数的脆性（对应「仿真训练」）**：$\alpha_1,\alpha_2,\tau_{reg},T_{obs}$ 是离线人工调参，面对布局漂移、传感器噪度、光照变化时难以适配。直觉：**把这些参数当作仿真中受约束策略的输出**，在 PyBullet 多智能体仿真里用 CPO/Lagrangian 受约束 RL 训练（最大化任务进度，碰撞率 $\le \delta$），再经域随机化（sensor noise / layout drift / lighting）做 sim-to-real，下发为小型 MLP $\psi_\theta$（1 Hz 慢回路评估，100 Hz 快回路仅查缓存）。仿真训练让参数随场景与意图自适应，而非固定常数。

3. **价值不明的保守度（对应「价值对齐」）**：$\alpha_1,\alpha_2$ 的大小本质是安全—效率权衡，应由人类价值决定而非工程师拍脑袋。直觉：**把人类偏好权重 $\beta\in[0,1]$（$\beta=1$ 纯安全、$\beta=0$ 纯效率，中间为折中）写入认证**，作为膨胀的硬下限 $\Delta_{\text{floor}}(\beta)$，并与宪法约束（constitutional constraint，如「碰撞率不得超过 $\delta$」）绑定为胶囊签名。运行期若当前情境超出胶囊认证域或推断出的 $\beta$ 与签名不符，回退保守值 $\beta=1$。这防止「为了效率偷偷削减安全」的价值失配。

双时间尺度不变：配准 1 Hz 慢回路（现新增意图编码 + 元策略评估，仍在 80 ms 预算内），100 Hz 快回路只查缓存的融合八叉树，$O(1)$，15 ms 保证保留。

## 1.2 C65–C67 核心创新点（叠加 C1–C64）

- **C65 意图感知危险加权（Intent-aware Hazard Weighting）**：
  - 意图编码：$z_t \leftarrow \mathrm{IntentEnc}(\tau_t,\mathrm{goal})$，$\tau_t$ 为近期轨迹窗，$z_t\in\mathcal Z$ 意图潜变量（如「前往泊位 A」「绕行货架 B」「等待装卸」）。
  - 意图相关性场：$\rho(s;z_t)\in[0,1]$，衡量位置 $s$ 上碰撞对意图 $z_t$ 实现的威胁程度（基于到意图途点/目标的距离与路径重叠的注意力加权）。
  - 意图条件化膨胀：DSI 扩展为 $\Delta(s)=\Delta_{\text{floor}}(\beta)+\lambda(z_t)\cdot\rho(s;z_t)\cdot(1-\hat c(s))+\alpha_2(z_t)\cdot H(s)$。高相关区不确定性时放大膨胀（更安全），低相关区保持底线（更高效）。

- **C66 仿真训练安全元策略（Simulation-trained Safety Meta-policy）**：
  - 元策略 $\pi_\theta(\phi_t)\to(\beta,\lambda,\alpha_2,\tau_{reg})$，输入 $\phi_t=(e_t,z_t,\text{覆盖统计},\text{分歧统计})$。
  - 仿真训练：PyBullet 受约束 RL（CPO / 拉格朗日），目标 $\max \mathbb E[\text{任务进度}]$，s.t. $\mathbb P[\text{碰撞}]\le\delta$；域随机化覆盖 LiDAR 噪声、布局漂移、光照/材质。
  - sim-to-real：蒸馏为 $\psi_\theta$ 小型 MLP，1 Hz 慢回路输出参数；快回路 100 Hz 不受影响。

- **C67 价值对齐胶囊（Value-aligned Capsule）**：
  - 扩展 ICD 胶囊：$\Phi_j=(\mathrm{pre}_j,h_j,\text{认证域},\text{失效签名},\beta_j,\mathcal C_j)$，$\beta_j$ 为该图元情境下认证的人类安全—效率权重，$\mathcal C_j$ 宪法约束（如碰撞率上界）。
  - 运行期校验：仅当当前情境 $\in$ 认证域且推断 $\beta$ 与 $\beta_j$ 偏差 $\le \epsilon_\beta$ 时，才下放 $\beta$；否则回退 $\beta=1$（纯安全）并打告警。
  - 长尾图元与未蒸馏回退通道原样保留（继承 C64）。

## 1.3 形式化定义

### 1.3.1 意图与意图相关性

轨迹窗 $\tau_t=\{s_{t-w:t}\}$，目标 $\mathrm{goal}\in\mathbb R^3$；意图编码 $z_t=\mathrm{IntentEnc}(\tau_t,\mathrm{goal})\in\mathcal Z$。意图相关性场：
$$\rho(s;z_t)=\mathrm{softmax}\big(-\gamma_d\cdot d(s,\mathcal W_{z_t})\big)\cdot \mathbf 1[s\in\mathcal P_{z_t}]$$
其中 $\mathcal W_{z_t}$ 为意图 $z_t$ 的途点集合，$d$ 为 $S_{rel}$ 内距离，$\mathcal P_{z_t}$ 为预计通行区；$\rho\in[0,1]$，越靠近意图通路越大。

### 1.3.2 意图条件化 DSI 膨胀

融合并集与投票/覆盖/分歧继承 GRASP（C62–C63）：
$$\tilde C_{unsafe}^{(t)}=\bigcup_{k\in\mathcal K_\tau}g_k^*(C_k),\quad \mathcal K_\tau=\{k\mid\kappa_k\ge\tau_{reg}(z_t)\}$$
$$\hat c(s)=c(s)/|\mathcal K_\tau|,\quad H(s)=\mathbf 1[\hat c(s)\ge c_{min}]\cdot[-v\ln v-(1-v)\ln(1-v)]+\mathbf 1[\hat c(s)<c_{min}]\cdot H_{max}$$

价值对齐安全 floor 与意图条件化膨胀：
$$\Delta(s)=\Delta_{\text{floor}}(\beta)+\lambda(z_t)\cdot\rho(s;z_t)\cdot(1-\hat c(s))+\alpha_2(z_t)\cdot H(s)$$
$$\tilde r(s)=r_0\big(1+\Delta(s)\big),\qquad \Delta_{\text{floor}}(\beta)=\beta\cdot\Delta_{\max},\ \beta\in[0,1]$$

硬模判别（继承 LACAI 双模结构）：
$$I_{hard}(s)=\mathbf 1\big[d(s,\tilde C_{unsafe}^{(t)})\ge\tilde r(s)\ \wedge\ v_{sep}(s)\ge\tau_{sep}\big]$$

### 1.3.3 仿真训练元策略与价值对齐胶囊

元策略输入与输出：
$$\phi_t=(e_t,z_t,\widehat c\text{ 直方图},\widehat H\text{ 统计}),\quad \psi_\theta(\phi_t)\to(\beta,\lambda,\alpha_2,\tau_{reg})$$
训练目标（仿真，受约束）：
$$\max_\theta \mathbb E[\mathcal R_{\text{task}}]\quad \text{s.t.}\quad \mathbb P[\text{collision}]\le\delta,\ \beta\ge\beta_{\min}$$

价值对齐胶囊（扩展 ICD $\Phi_j$）：
$$\Phi_j=(\mathrm{pre}_j,h_j,\text{认证域},\text{失效签名},\beta_j,\mathcal C_j)$$
运行期下放条件：$\text{情境}\in\text{认证域}_j\ \wedge\ |\beta-\beta_j|\le\epsilon_\beta\ \wedge\ \mathcal C_j\text{ 满足}$；否则 $\beta\leftarrow 1$（纯安全回退）。

## 1.4 算法伪代码

### 算法 33：IVAS 双时间尺度主循环（C65–C67，外层包装算法 31/32）

```
输入：实时点云 P_t, 轨迹窗 τ_t, 目标 goal, 危险记忆库 M, 元策略 ψθ, 胶囊库 {Φj}
输出：融合危险图 C̃_unsafe（100 Hz 硬模查询）, 价值对齐日志 (β, Δ_floor)

  // 慢回路（1 Hz，独立线程；漂移/意图突变时事件触发）
 1: e_t ← SceneEmbed(P_t)
 2: z_t ← IntentEnc(τ_t, goal)                              // C65 意图理解
 3: M_top ← ANN-Retrieve(M, e_t, top-K')                   // K' = 8
 4: for k in M_top:
 5:     (g_k*, κ_k) ← CoarseToFineRegister(P_t, P_k)       // 算法 A62
 6: K_τ ← {k : κ_k ≥ τ_reg}                                // τ_reg 由 ψθ 输出
 7: φ_t ← (e_t, z_t, CoverageStat(M_top), DisagreementStat())
 8: (β, λ, α2, τ_reg) ← ψθ(φ_t)                            // C66 仿真训练元策略
 9: if K_τ = ∅:
10:     C̃_unsafe ← ColdStartMap(P_t) + Inflation(Δ_floor(β=1))   // 纯安全回退
11: else:
12:     // 胶囊价值对齐校验（C67）
13:     Φ* ← CapsuleRetrieve({Φj}, e_t, z_t)
14:     if ContextOK(Φ*) ∧ |β − β_Φ*| ≤ ε_β ∧ ConstitutionOK(Φ*):
15:         β_eff ← β
16:     else:
17:         β_eff ← 1.0;  log(value-alignment fallback)
18:     Δ_floor ← β_eff · Δ_max
19:     C̃_unsafe ← FuseUnion({g_k*(C_k)}, K_τ)
20:     for s ∈ C̃_unsafe.support:
21:         ρ ← IntentRelevance(s, z_t)                     // C65
22:         Δ(s) ← Δ_floor + λ·ρ·(1−ĉ(s)) + α2·H(s)
23:         V[s].r ← r0·(1 + Δ(s))
24:         if ĉ(s) < c_min: V[s].tag ← UNKNOWN(T_obs)
25: publish C̃_unsafe → 快回路缓存；发布 (β_eff, Δ_floor) 日志

  // 快回路（100 Hz，算法 31 原样，仅换查询源）
26: I_hard ← Query(C̃_unsafe_cache, s_rel) ∧ (v_sep ≥ τ_sep)  // O(1)
27: 软模 UEMB rollout / RLSC 调度 / VALC GateCol 不变
```

### 算法 A65：意图编码与意图相关性场

```
输入：轨迹窗 τ_t, 目标 goal, 意图编码器 Enc_z, 途点集 {W_z}
 1: z_t ← Enc_z(τ_t, goal)
 2: for s in 支撑域 V:
 3:     d ← min_{w∈W_{z_t}} dist_S(s, w)
 4:     ρ(s; z_t) ← exp(−γ_d·d) · 1[s ∈ P_{z_t}]
 5: return z_t, ρ(·; z_t)
```

### 算法 A66：仿真训练元策略（离线 / sim，下发 ψθ）

```
输入：仿真环境 PyBullet（域随机化：LiDAR 噪声、布局漂移、光照）, 约束 δ
 1: πθ ← CPO-Lagrangian: max E[R_task], s.t. P[collision] ≤ δ
 2: ψθ ← Distill(πθ) → 小型 MLP，输入 φ_t，输出 (β, λ, α2, τ_reg)
 3: β_min ← δ 对应的最小安全权重（经仿真扫描）
 4: return ψθ, β_min
```

### 算法 A67：价值对齐胶囊校验（运行期）

```
输入：胶囊 Φ*=(pre*, h*, 认证域, 失效签名, β*, C*), 当前 (e_t, z_t, β), β_min
 1: ok_domain ← (e_t, z_t) ∈ 认证域*
 2: ok_beta ← |β − β*| ≤ ε_β ∧ β ≥ β_min
 3: ok_const ← C* 满足（碰撞率上界等）
 4: return ok_domain ∧ ok_beta ∧ ok_const
```

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| 场景嵌入 + ANN 检索 | $O(\|P_t\|)+O(K\log K)$ | $O(K\cdot d_e)$ | 1 Hz |
| 意图编码 + 相关性场 | $O(w\cdot d_z + \|\mathcal V\|)$ | $O(\|\mathcal V\|)$ | 1 Hz |
| 粗到细配准 ×K' | $\approx 80$ ms（同 GRASP） | $O(\|P_t\|)$ | 1 Hz |
| 元策略 ψθ 评估 | $O(d_\phi\cdot d_\text{mlp})$ 微小 | $O(d_\text{mlp})$ | 1 Hz |
| 融合并集 + 意图 DSI | $O(\sum_k\|C_k\|+\|\mathcal V\|)$ | $O(\|\mathcal V\|)$ | 1 Hz |
| 胶囊检索与对齐校验 | $O(J\cdot d_e)$（ANN，小） | $O(J)$ | 1 Hz |
| 硬模查询（缓存融合图） | $O(1)$/agent | $O(1)$ | 100 Hz |
| 软模（UEMB rollout + RLSC） | 同 R21 | 同 R21 | 10 Hz |
| **控制回路总计** | **≈ 15 ms @ 100 Hz（意图/元策略隔离在慢回路）** | — | — |

## 3. 符号表（第 1 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $z_t$ | 意图潜变量 | $\mathcal Z$ |
| $\tau_t$ | 近期轨迹窗 | $w$ 帧 |
| $\rho(s;z_t)$ | 意图相关性场 | $[0,1]$ |
| $\mathcal W_{z_t},\mathcal P_{z_t}$ | 意图途点集/通行区 | — |
| $\lambda(z_t),\alpha_2(z_t),\tau_{reg}(z_t)$ | 意图条件化膨胀/阈值参数 | $\mathbb R_{\ge0}$ / $[0,1]$ |
| $\beta$ | 人类安全—效率权重 | $[0,1]$ |
| $\Delta_{\text{floor}}(\beta)$ | 价值对齐安全 floor | $[0,\Delta_{\max}]$ |
| $\psi_\theta$ | 仿真训练安全元策略 | MLP |
| $\phi_t$ | 元策略输入特征 | — |
| $\delta$ | 仿真碰撞率约束上界 | $\mathbb R_{\in(0,1)}$ |
| $\Phi_j$ | 价值对齐胶囊（扩展 ICD） | 六元组 |
| $\beta_j,\mathcal C_j$ | 胶囊认证权重/宪法约束 | $[0,1]$ / 约束集 |
| $\epsilon_\beta,\beta_{\min}$ | 权重容差/最小安全权重 | $\mathbb R_{\ge0}$ |
| IVAS / C65–C67 | 意图感知价值对齐安全规划 / 三新机制 | 框架 / 机制 |

## 4. 正确性论证（论证骨架）

**引理 3（安全 floor 不降级）**：$\Delta_{\text{floor}}(\beta)=\beta\Delta_{\max}\ge0$ 且 $\Delta(s)\ge\Delta_{\text{floor}}(\beta)\ge0$ 对全部 $s$ 成立；故 $\tilde r(s)\ge r_0$ 永远满足，IVAS 绝不低于基础半径 $r_0$ 的保守度。即意图差异化只在 floor 之上增加膨胀，绝不削减底层保护。∎

**引理 4（意图误判的兜底）**：即使意图编码错误导致 $\rho(s;z_t)$ 对真实危险位置 $s^*$ 低估，$\Delta(s^*)\ge\Delta_{\text{floor}}(\beta)\ge\beta_{\min}\Delta_{\max}$ 仍由元策略仿真约束与 $\beta_{\min}$ 保证；配准误校准风险由 GRASP 的 GateCol + ECE 监控 + 低 $\kappa$ 时回退 $\beta=1$ 进一步兜底。∎

**引理 5（仿真迁移一致性）**：$\psi_\theta$ 在仿真中经域随机化训练且满足 $\mathbb P[\text{collision}]\le\delta$；下发后慢回路 1 Hz 重评估，快回路仅查缓存，故控制回路行为与仿真受约束策略在 $\delta$ 容忍内一致（sim-to-real 缺口由域随机化覆盖）。∎

**命题 2（价值对齐不失配）**：胶囊校验要求 $\text{情境}\in\text{认证域}\wedge|\beta-\beta_j|\le\epsilon_\beta\wedge\beta\ge\beta_{\min}$，任一不满足即回退 $\beta=1$；故下放的 $\beta$ 永远在认证的安全—效率权衡域内，不会出现「为效率偷偷降低安全」的价值失配。∎

**定理 2（双时间尺度一致性，继承并加强 GRASP 定理 1）**：两次慢回路之间，快回路查询缓存的 $\tilde C_{unsafe}$ 在 $\Delta_{\text{floor}}\ge0$ 保护下保持不低于 $r_0$ 的保守度；意图/布局突变触发事件重配准与元策略重评估，期间由 floor + UNKNOWN 标签兜底。∎

**已知失效模式（非上述论证覆盖）**：
1. **意图—安全解耦失效**：意图编码把真实危险误判为「与当前意图无关」且 $\beta$ 同时被值对齐向效率侧调低，可能在 floor 之上欠保护（floor 仅兜底 $r_0$）。缓解：$\beta_{\min}$ 仿真扫描下界 + 意图置信度低时强制 $\beta=1$ + GateCol 保守回退。
2. **仿真—实域迁移缺口**：元策略在 sim 中训练，真实传感器与动力学偏移可能使 $\delta$ 约束被突破。缓解：域随机化覆盖 + 慢回路 1 Hz 重评估 + UNKNOWN 标签兜底。
3. **胶囊认证域过窄**：认证域太窄导致频繁回退 $\beta=1$，退化为 GRASP 无差别保守，丧失效率收益。缓解：离线扩充认证域，胶囊按场景族分簇。
4. **SLAM-Intent dissociation**：若 SLAM 图漂移或循环封闭失败，$d_{map}$ 指向错误 landmark，可能在真实危险处低估 $\rho$。缓解：SLAM健康监控（轨迹一致性、loop-closure残差），健康度阈值以下时置 $\gamma_m=0$ 回退至运动-only $\rho$。
5. **语言幻觉**：语言编码器产生确信但错误的 $e_{lang}$（如 homophone 误识），$\rho_{total}$ 可能偏离真实危险区。缓解：基于编码器注意力熵的语言置信度 $\alpha_{lang}\in[0,1]$；熵>$θ_{lang}$ 时强制 $\alpha_{lang}=0$ 回退至运动-only。
6. **共享控制叠加疲劳**：人频繁触发安全覆盖（$\beta$ 被迫为 $\beta_{min}$），可能导致系统不信任或被游戏化。缓解：记录窗口内 override 次数；$N$ 次后暂时冻结 modulation 并要求显式重置。

## 5. 当前最大风险

**SLAM-语言-共享控制三管齐下引入三个新的耦合失效点**：（a）SLAM 图漂移导致意图编码在绝对空间中定位错误；（b）语言指令误认导致 $\rho_{total}$ 远离真实危险区；（c）激进的共享控制效率向 $\beta$ nudging 与（a）（b）联合时可能将有效膨胀压至 floor 之下。三级防守 — SLAM 健康检查、语言置信度门控、以及慢回路中的硬 $\beta$ 投影+floor 覆盖 — 是主要防御手段，但三种退化同时出现的 corner case 仍是 principal risk。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 1 轮设计产物（IVAS：意图感知价值对齐安全规划，C65–C67 意图条件化膨胀 / 仿真训练元策略 / 价值对齐胶囊，叠加 C1–C64）

## 0. 算法伪代码

### 算法 33：IVAS 双时间尺度主循环（C65–C67，外层包装算法 31/32）

```
输入：实时点云 P_t, 轨迹窗 τ_t, 目标 goal, 危险记忆库 M, 元策略 ψθ, 胶囊库 {Φj}
输出：融合危险图 C̃_unsafe（供 100 Hz 硬模查询）, 价值对齐日志 (β, Δ_floor)

  // 慢回路（1 Hz，独立线程；漂移/意图突变时事件触发）
 1: e_t ← SceneEmbed(P_t)
 2: z_t ← IntentEnc(τ_t, goal)                              // C65 意图理解
 3: M_top ← ANN-Retrieve(M, e_t, top-K')                   // K' = 8
 4: for k in M_top:
 5:     (g_k*, κ_k) ← CoarseToFineRegister(P_t, P_k)       // 算法 A62
 6: K_τ ← {k : κ_k ≥ τ_reg}                                // τ_reg 由 ψθ 输出
 7: φ_t ← (e_t, z_t, CoverageStat(M_top), DisagreementStat())
 8: (β, λ, α2, τ_reg) ← ψθ(φ_t)                            // C66 仿真训练元策略
 9: if K_τ = ∅:
10:     C̃_unsafe ← ColdStartMap(P_t) + Inflation(Δ_floor(β=1))   // 纯安全回退
11: else:
12:     // 胶囊价值对齐校验（C67）
13:     Φ* ← CapsuleRetrieve({Φj}, e_t, z_t)
14:     if ContextOK(Φ*) ∧ |β − β_Φ*| ≤ ε_β ∧ ConstitutionOK(Φ*):
15:         β_eff ← β
16:     else:
17:         β_eff ← 1.0;  log(value-alignment fallback)
18:     Δ_floor ← β_eff · Δ_max
19:     C̃_unsafe ← FuseUnion({g_k*(C_k)}, K_τ)
20:     for s ∈ C̃_unsafe.support:
21:         ρ ← IntentRelevance(s, z_t)                     // C65
22:         Δ(s) ← Δ_floor + λ·ρ·(1−ĉ(s)) + α2·H(s)
23:         V[s].r ← r0·(1 + Δ(s))
24:         if ĉ(s) < c_min: V[s].tag ← UNKNOWN(T_obs)
25: publish C̃_unsafe → 快回路缓存；发布 (β_eff, Δ_floor) 日志

  // 快回路（100 Hz，算法 31 原样，仅换查询源）
26: I_hard ← Query(C̃_unsafe_cache, s_rel) ∧ (v_sep ≥ τ_sep)  // O(1)
27: 软模 UEMB rollout / RLSC 调度 / VALC GateCol 不变
```

### 算法 A65：意图编码与意图相关性场

```
输入：轨迹窗 τ_t, 目标 goal, 意图编码器 Enc_z, 途点集 {W_z}
 1: z_t ← Enc_z(τ_t, goal)
 2: for s in 支撑域 V:
 3:     d ← min_{w∈W_{z_t}} dist_S(s, w)
 4:     ρ(s; z_t) ← exp(−γ_d·d) · 1[s ∈ P_{z_t}]
 5: return z_t, ρ(·; z_t)
```

### 算法 A66：仿真训练元策略（离线 / sim，下发 ψθ）

```
输入：仿真环境 PyBullet（域随机化：LiDAR 噪声、布局漂移、光照）, 约束 δ
 1: πθ ← CPO-Lagrangian: max E[R_task], s.t. P[collision] ≤ δ
 2: ψθ ← Distill(πθ) → 小型 MLP，输入 φ_t，输出 (β, λ, α2, τ_reg)
 3: β_min ← δ 对应的最小安全权重（经仿真扫描）
 4: return ψθ, β_min
```

### 算法 A67：价值对齐胶囊校验（运行期）

```
输入：胶囊 Φ*=(pre*, h*, 认证域, 失效签名, β*, C*), 当前 (e_t, z_t, β), β_min
 1: ok_domain ← (e_t, z_t) ∈ 认证域*
 2: ok_beta ← |β − β*| ≤ ε_β ∧ β ≥ β_min
 3: ok_const ← C* 满足（碰撞率上界等）
 4: return ok_domain ∧ ok_beta ∧ ok_const
```

### 算法 A68：SLAM-增强意图编码

```
输入：轨迹窗 τ_t, 目标 goal, 意图编码器 Enc_z, 途点集 {W_z}, SLAM 图 M_slam,  landmark 集 L
 1: z_t ← Enc_z(τ_t, goal)
 2: for each w ∈ W_{z_t} do
 3:     d_map ← min_{l∈L_{z_t}} dist_{M_slam}(s, l)  // 在 SLAM 图上距离
 4: end for
 5: ρ_map(s) ← softmax(−γ_m · d_map(s, L_{z_t}))     // 空间上下文 relevance
 6: z_t ← (z_t, ρ_map)                               // 扩展意图潜变量带空间权重
 7: return z_t
```

### 算法 A69：语言条件化意图相关性场

```
输入：位置 s, 意图 z_t, 语言嵌入 e_lang, 投影矩阵 W_ρ, 运动相关性 ρ(s;z_t)
 1: φ_rel(s) ← [dist(s,goal), ĉ(s), H(s), 分歧统计]  // 关系特征向量
 2: lang_score ← σ(e_lang^T W_ρ φ_rel(s))            // 标量语言契合分
 3: α_lang ← 1 / (1 + exp(−κ_lang · (entropy(e_lang) − θ_lang)))  // 置信度调节
 4: ρ_total(s) ← α_lang · ρ(s;z_t) · lang_score + (1 − α_lang) · ρ(s;z_t)
 5: return ρ_total
```

### 算法 A70：共享控制 β 调制与 floor 验证

```
输入：元策略输出 β_{ψθ}, 共享控制信号 u_t ∈ [−1,1], β_min, Δ_max, 当前危险集 C̃_unsafe
 1: β_raw ← β_{ψθ} + κ · u_t                           // 自由调制
 2: β_eff ← Π_{[β_min,1]}(β_raw)                       // 投影到可行区间
 3: for s ∈ C̃_unsafe.support do
 4:     if r0·(1 + β_eff·Δ_max) < r_0:                 // floor 检查（冗余，仅作文档）
 5:         β_eff ← β_min;  log("shared-control floor override")
 6:         break
 7: end for
 8: return β_eff
```

### C65 意图感知危险加权

1. **意图编码**：$z_t=\mathrm{IntentEnc}(\tau_t,\mathrm{goal})$，从近期轨迹窗与目标推断意图潜变量（前往泊位 / 绕行 / 等待等）。
2. **意图相关性场**：$\rho(s;z_t)\in[0,1]$，位置越靠近意图途点/通行区，碰撞威胁越大。
3. **意图条件化膨胀**：$\Delta(s)=\Delta_{\text{floor}}(\beta)+\lambda(z_t)\rho(s;z_t)(1-\hat c(s))+\alpha_2(z_t)H(s)$，高相关区不确定性时放大膨胀，低相关区保持安全 floor。

### C66 仿真训练安全元策略

1. **元策略**：$\psi_\theta(\phi_t)\to(\beta,\lambda,\alpha_2,\tau_{reg})$，输入场景嵌入 + 意图 + 覆盖/分歧统计。
2. **仿真受约束训练**：PyBullet CPO/Lagrangian，max 任务进度 s.t. 碰撞率 $\le\delta$；域随机化覆盖 LiDAR 噪声、布局漂移、光照。
3. **sim-to-real 下发**：蒸馏为小型 MLP，1 Hz 慢回路评估，100 Hz 快回路不受影响。

### C67 价值对齐胶囊

1. **扩展胶囊**：$\Phi_j=(\mathrm{pre}_j,h_j,\text{认证域},\text{失效签名},\beta_j,\mathcal C_j)$，$\beta_j$ 认证的人类安全—效率权重，$\mathcal C_j$ 宪法约束。
2. **运行期校验**：仅当情境在认证域且 $|\beta-\beta_j|\le\epsilon_\beta$ 且宪法约束满足时才下放 $\beta$；否则回退 $\beta=1$（纯安全）。
3. **长尾与未蒸馏回退**：继承 C64 原样保留。

### C68 SLAM-感知安全膨胀

1. **SLAM 图集成**：在意图编码中加入 SLAM 图空间距离 $d_{map}(s,L_{z_t})$，通过 $\gamma_m$ 控制图权重；当 SLAM 状态不健康时自动回退至 $\gamma_m=0$。
2. **意图相关性增强**：$\rho_{total}(s;z_t) = \rho(s;z_t) \odot \rho_{map}(s;z_t)$，其中 $\rho_{map}$ 源自算法 A68，仅在 SLAM 健康时有效，否则等于 1（无额外影响）。
3. **膨胀修正**：$\Delta(s) \leftarrow \Delta_{\text{floor}}(\beta) + \lambda(z_t)\rho_{total}(s;z_t)(1-\hat c(s)) + \alpha_2(z_t)H(s)$，SLAM 扩大或缩小危险区的膨胀幅度，根据实际地形匹配度动态调节。

### C69 语言条件化意图相关性

1. **语言指令编码**：自然语言命令 $l_{1:T}$ 通过 frozen CLIP/LLM 编码为 $e_{lang}\in\mathbb{R}^{d_{lang}}$。
2. **语言条件化相关性**：算法 A69 输出 $\rho_{total}(s;z_t,e_{lang})$，将语义契合度与运动相关性融合；$\alpha_{lang}$ 根据编码器注意力熵自适应调节（高熵→运动-only，低熵→语言主导）。
3. **膨胀融合**：$\Delta(s) \leftarrow \Delta_{\text{floor}}(\beta) + \lambda(z_t)\rho_{total}(s;z_t,e_{lang})(1-\hat c(s)) + \alpha_2(z_t)H(s)$，语言指令可在 floor 之上进一步放大或缩小特定区域的膨胀。

### C70 共享控制价值调制

1. **共享控制信号**：人操纵杆/键盘产生 $u_t\in[−1,1]$，正值倾向效率，负值倾向安全。
2. **β 调制**：$\beta_{eff} = \Pi_{[β_{min},1]}(\beta_{ψθ} + κ·u_t)$，κ > 0 是调制增益，投影确保始终在认证的安全下界之上。
3. **实时 floor 验证**：在每慢回路周期检查 $r_0(1+\beta_{eff}Δ_{max}) \ge r_0$；若违背则强制 $\beta_{eff}←β_{min}$ 并上报“shared-control floor override”。
4. **长期调适**：统计 $u_t$ 分布；若长期偏向效率，触发线下 β_min/κ 重校准；若长期偏向安全，确认人员偏好向安全倾斜。

## 2. 形式化定义

### 2.1 意图与意图相关性

$$z_t=\mathrm{IntentEnc}(\tau_t,\mathrm{goal},\ M_{slam})\in\mathcal Z,\qquad
\rho(s;z_t)=\mathrm{softmax}(-\gamma_d\cdot d(s,\mathcal W_{z_t})-\gamma_m\cdot d_{map}(s,L_{z_t}))\cdot\mathbf 1[s\in\mathcal P_{z_t}]$$

其中 $d_{map}(s,L_{z_t})$ 为 SLAM 图上 landmark $L_{z_t}$ 到位置 $s$ 的距离；当 SLAM 不健康时 $\gamma_m\leftarrow 0$ 回退至纯运动相关性。

### 2.2 意图条件化 DSI 膨胀（语言增强）

$$\tilde C_{unsafe}^{(t)}=\bigcup_{k\in\mathcal K_\tau}g_k^*(C_k),\quad \mathcal K_\tau=\{k\mid\kappa_k\ge\tau_{reg}(z_t)\}$$
$$\rho_{total}(s;z_t,e_{lang}) = \alpha_{lang}\cdot\mathrm{softmax}(-\gamma_d\cdot d(s,\mathcal W_{z_t}))\cdot\mathbf 1[s\in\mathcal P_{z_t}]\cdot\sigma(e_{lang}^\top W_\rho\phi_{rel}(s)) + (1-\alpha_{lang})\cdot\rho(s;z_t)$$
$$\Delta(s)=\Delta_{\text{floor}}(\beta)+\lambda(z_t)\rho_{total}(s;z_t,e_{lang})(1-\hat c(s))+\alpha_2(z_t)H(s),\quad \Delta_{\text{floor}}(\beta)=\beta\Delta_{\max}$$
$$\tilde r(s)=r_0(1+\Delta(s));\qquad I_{hard}(s)=\mathbf 1[d(s,\tilde C_{unsafe}^{(t)})\ge\tilde r(s)\wedge v_{sep}(s)\ge\tau_{sep}]$$

其中 $\alpha_{lang}$ 由编码器注意力熵自适应调节，$\alpha_{lang}\to 1$ 表示语言主导，$\alpha_{lang}\to 0$ 表示运动主导。

### 2.3 元策略与价值对齐胶囊（共享控制调制）

$$\phi_t=(e_t,z_t,\widehat c\text{ 直方图},\widehat H\text{ 统计}),\quad \psi_\theta(\phi_t)\to(\beta,\lambda,\alpha_2,\tau_{reg})$$
$$\max_\theta\mathbb E[\mathcal R_{\text{task}}]\ \text{s.t. }\mathbb P[\text{collision}]\le\delta,\ \beta\ge\beta_{\min}$$
$$\Phi_j=(\mathrm{pre}_j,h_j,\text{认证域},\text{失效签名},\beta_j,\mathcal C_j)$$
下放条件：$\text{情境}\in\text{认证域}_j\wedge|\beta-\beta_j|\le\epsilon_\beta\wedge\mathcal C_j\text{ 满足}$，否则 $\beta\leftarrow1$。

### 2.4 共享控制 β 调制与 floor 验证

$$\beta_{eff} = \Pi_{[β_{min},1]}\big(\beta_{ψθ} + κ\cdot u_t\big)$$
$$u_t \in [−1,1] \text{ 为共享控制信号（正倾向效率，负倾向安全）}$$
$$\text{floor-check: }\quad r_0\big(1 + \beta_{eff}\Delta_{\max}\big) \ge r_0 \;\; \forall t \text{（始终成立，若违背则 $\beta_{eff}\leftarrow β_{min}$）}$$

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| 场景嵌入 + ANN 检索 | $O(\|P_t\|)+O(K\log K)$ | $O(K\cdot d_e)$ | 1 Hz |
| 意图编码 + 相关性场 | $O(w\cdot d_z+\|\mathcal V\|)$ | $O(\|\mathcal V\|)$ | 1 Hz |
| SLAM 空间上下文检索 | $O(\log |L|)$（八叉树查询） | $O(|L|\cdot d_m)$ | 1 Hz |
| 语言意图嵌入投影 | $O(d_{lang}\cdot d_\rho)$ | $O(d_\rho)$ | 1 Hz（仅当有新语言指令时） |
| 粗到细配准 ×K' | $\approx 80$ ms（同 GRASP） | $O(\|P_t\|)$ | 1 Hz |
| 元策略 ψθ 评估 | $O(d_\phi\cdot d_\text{mlp})$ 微小 | $O(d_\text{mlp})$ | 1 Hz |
| 融合并集 + 意图 DSI | $O(\sum_k\|C_k\|+\|\mathcal V\|)$ | $O(\|\mathcal V\|)$ | 1 Hz |
| 胶囊检索与对齐校验 | $O(J\cdot d_e)$（ANN，小） | $O(J)$ | 1 Hz |
| 硬模查询（缓存融合图） | $O(1)$/agent | $O(1)$ | 100 Hz |
| 软模（UEMB rollout + RLSC） | 同 R21 | 同 R21 | 10 Hz |
| **控制回路总计** | **≈ 15 ms @ 100 Hz（意图/元策略隔离在慢回路）** | — | — |

## 4. 正确性论证（论证骨架）

**引理 3（安全 floor 不降级）**：$\Delta_{\text{floor}}(\beta)=\beta\Delta_{\max}\ge0$ 且 $\Delta(s)\ge\Delta_{\text{floor}}(\beta)\ge0$ 对全部 $s$ 成立；故 $\tilde r(s)\ge r_0$ 永远满足，IVAS 绝不低于基础半径 $r_0$ 的保守度。意图差异化只在 floor 之上增加膨胀，绝不削减底层保护。∎

**引理 4（意图误判的兜底）**：即使意图编码错误导致 $\rho(s;z_t)$ 对真实危险位置 $s^*$ 低估，$\Delta(s^*)\ge\Delta_{\text{floor}}(\beta)\ge\beta_{\min}\Delta_{\max}$ 仍由元策略仿真约束与 $\beta_{\min}$ 保证；配准误校准风险由 GRASP 的 GateCol + ECE 监控 + 低 $\kappa$ 时回退 $\beta=1$ 进一步兜底。∎

**引理 5（仿真迁移一致性）**：$\psi_\theta$ 在仿真中经域随机化训练且满足 $\mathbb P[\text{collision}]\le\delta$；下发后慢回路 1 Hz 重评估，快回路仅查缓存，故控制回路行为与仿真受约束策略在 $\delta$ 容忍内一致。∎

**命题 2（价值对齐不失配）**：胶囊校验要求 $\text{情境}\in\text{认证域}\wedge|\beta-\beta_j|\le\epsilon_\beta\wedge\beta\ge\beta_{\min}$，任一不满足即回退 $\beta=1$；故下放的 $\beta$ 永远在认证的安全—效率权衡域内，不会出现「为效率偷偷降低安全」的价值失配。∎

**定理 2（双时间尺度一致性，继承并加强 GRASP 定理 1）**：两次慢回路之间，快回路查询缓存的 $\tilde C_{unsafe}$ 在 $\Delta_{\text{floor}}\ge0$ 保护下保持不低于 $r_0$ 的保守度；意图/布局突变触发事件重配准与元策略重评估，期间由 floor + UNKNOWN 标签兜底。∎


**引理 6（SLAM-Intent 一致性）**：若 SLAM 图全局一致（loop-closure 闭合）且 landmark 关联正确，则 $ho_{total}(s;z_t) le ho(s;z_t)$，即 SLAM 扩展仅单向收缩相关性，不会在真实危险处低估。∎

**引理 7（语言加权相关性界）**：对于任意位置 $s$，$ho_{total}(s) in [min(ho,ho_{lang}), max(ho,ho_{lang})]$。当语言置信度 $lpha_{lang}	o 1$ 时，$ho_{total}$ 向语言引导分布收缩；当 $lpha_{lang}	o 0$ 时，$ho_{total}	o ho$（运动-only 回退）。∎

**引理 8（共享控制 β 调制界）**：$beta_{eff} = Pi_{[β_{min},1]}(beta_{ψθ} + κ·u_t)$ 恒成立；若 $u_t$ 使 $beta_{eff}$ 试图突破 floor，则 $beta_{eff} ← β_{min}$ 并上报 override，保证 $Delta(s) ge Delta_{floor}(β_{min}) ge 0$ ∀s。∎

**命题 3（共享控制下的安全—效率响应性）**：在 1 Hz 慢回路周期内，系统对人工共享控制信号 $u_t$ 作出调制，同时保证 $Delta(s) ge r_0$（安全 floor）。语言和 SLAM 扩展仅在 floor 之上调节膨胀幅度，不影响硬安全下限。∎
**已知失效模式（非上述论证覆盖）**：
1. **意图—安全解耦失效**：意图编码把真实危险误判为「与当前意图无关」（$\rho\approx0$）且 $\beta$ 同时被值对齐向效率侧调低，可能在 floor 之上欠保护（floor 仅兜底 $r_0$）。缓解：$\beta_{\min}$ 仿真扫描下界 + 意图置信度低时强制 $\beta=1$ + GateCol 保守回退。
2. **仿真—实域迁移缺口**：元策略在 sim 中训练，真实传感器与动力学偏移可能使 $\delta$ 约束被突破。缓解：域随机化覆盖 + 慢回路 1 Hz 重评估 + UNKNOWN 标签兜底。
3. **胶囊认证域过窄**：认证域太窄导致频繁回退 $\beta=1$，退化为 GRASP 无差别保守，丧失效率收益。缓解：离线扩充认证域，胶囊按场景族分簇。

## 5. 符号表（第 1 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $z_t$ | 意图潜变量 | $\mathcal Z$ |
| $\tau_t$ | 近期轨迹窗 | $w$ 帧 |
| $\rho(s;z_t)$ | 意图相关性场 | $[0,1]$ |
| $\mathcal W_{z_t},\mathcal P_{z_t}$ | 意图途点集/通行区 | — |
| $\lambda(z_t),\alpha_2(z_t),\tau_{reg}(z_t)$ | 意图条件化膨胀/阈值参数 | $\mathbb R_{\ge0}$ / $[0,1]$ |
| $\beta$ | 人类安全—效率权重 | $[0,1]$ |
| $\Delta_{\text{floor}}(\beta)$ | 价值对齐安全 floor | $[0,\Delta_{\max}]$ |
| $\psi_\theta$ | 仿真训练安全元策略 | MLP |
| $\phi_t$ | 元策略输入特征 | — |
| $\delta$ | 仿真碰撞率约束上界 | $\mathbb R_{\in(0,1)}$ |
| $\Phi_j$ | 价值对齐胶囊（扩展 ICD） | 六元组 |
| $\beta_j,\mathcal C_j$ | 胶囊认证权重/宪法约束 | $[0,1]$ / 约束集 |
| $\epsilon_\beta,\beta_{\min}$ | 权重容差/最小安全权重 | $\mathbb R_{\ge0}$ |
| $\gamma_m$ | SLAM 图权重系数 | $\mathbb R_{\ge0}$ |
| $\alpha_{lang}$ | 语言置信度调节系数 | $[0,1]$ |
| $\kappa_{lang}, \theta_{lang}$ | 语言熵阈值参数 | $\mathbb R_{\ge0}$ |
| $\kappa$ | 共享控制调制增益 | $\mathbb R_{\ge0}$ |
| $\beta_{eff}$ | 经调制后的安全—效率权重 | $[β_{min},1]$ |
| $u_t$ | 共享控制信号 | $[−1,1]$ |
| IVAS / C65–C70 | 意图感知价值对齐安全规划 / 七新机制 | 框架 / 机制 |
## 6. 实验设计

### 6.1 平台

继承 R21 全部 + 第 22 轮跨场景点云库（10 场景族 × 20 场景，LiDAR 仿真点云 + 真值 $C_{unsafe}$ 标注） + **意图标注库**（每场景多条标注意图轨迹：前往泊位/绕行/等待，含真实威胁区标注）、**价值偏好评测舱**（人类对安全—效率折中轨迹的偏好排序，用于校准 $\beta$）、**仿真训练集群**（PyBullet 多智能体，域随机化）。

### 6.2 任务与预期结果

- **T62（意图感知安全效率）**：按意图分层评估：意图相关区硬模召回 ≥ 0.95；意图无关区任务通过率 ↑ ≥ 15%（对 GRASP 无差别保守）；总任务时间 ↓ ≥ 10%，碰撞率不增。
- **T63（仿真训练元策略）**：sim-to-real 碰撞率 ≤ $\delta$（90% 置信）；P99 控制延迟 ≤ 15 ms 不变；跨布局漂移下硬模零漏检。
- **T64（价值对齐胶囊）**：人类偏好与下放 $\beta$ 一致率 ≥ 0.9；认证域外自动回退 $\beta=1$ 比率报告；值对齐回退不导致碰撞率上升。
- **端到端不回退**：继承 T54–T61 全部指标（15 ms、召回 0.95、软通过 85%、$\rho_{col}$ ≥ 0.7、电池 +18%、ICD 占用 ↓≥90%、解码一致率 ≥ 98%）。

### 6.3 基线

B82 = R21 LACAI 冷启动；B85 = GRASP 完整（C62–C64）；B87 = GRASP + 意图加权（仅 C65）；B88 = GRASP + 仿真元策略（仅 C66）；B89 = GRASP + 价值胶囊（仅 C67）；B90 = IVAS 完整（C65 + C66 + C67）；B91 = IVAS + SLAM（C68）；B92 = IVAS + 语言（C69）；B93 = IVAS + 共享控制（C70）；B94 = IVAS 完整（C65–C70）。

### 6.4 评估指标

继承全部 + 新增：意图相关/无关区召回与通过率、任务时间、仿真—实域碰撞率缺口、$\beta$ 下放一致率、值对齐回退比率、意图编码准确率、元策略推理耗时、SLAM健康检测准确率、语言指令识别置信度、共享控制 modulation 频次。

## 7. 当前最大风险

**SLAM-语言-共享控制三管齐下引入三个新的耦合失效点**：（a）SLAM 图漂移导致意图编码在绝对空间中定位错误；（b）语言指令误认导致 $\rho_{total}$ 远离真实危险区；（c）激进的共享控制效率向 $\beta$ nudging 与（a）（b）联合时可能将有效膨胀压至 floor 之下。三级防守 — SLAM 健康检查、语言置信度门控、以及慢回路中的硬 $\beta$ 投影+floor 覆盖 — 是主要防御手段，但三种退化同时出现的 corner case 仍是 principal risk。**
<!-- ARTIFACT:END -->