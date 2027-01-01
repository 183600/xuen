# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 5 轮（灵感词：仿真到现实 / 鲁棒性 / 自主导航）

> 检索日期：2027-01-01。本轮承接 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE-VCDFC-D^4RTC-FSTAR，在其上叠加「分布鲁棒置信集适配、信任阶梯单调升降级、移动即辨识与自主探试调度」，合称 **ASTRA**（Autonomous & distributionally-robust Sim-to-real Trust-ladder Adaptation）。**不推翻 FSTAR 的「分解-探试-门控」骨架，仅把点估计信任升级为集合信任 + 分级授权，并把辨识范围扩展到移动底盘。**

## 0. 一句话判断

**本轮聚焦：封堵 FSTAR 的「高置信度错误适配」风险——把部署信任从点估计 ξ̂ 升级为 Fisher 置信椭圆 C_α 上的 min-max 分布鲁棒适配，以显式最坏情况性能退化界 Δ_worst 驱动四级信任阶梯（L0 sim 先验 → L1 鲁棒适配 → L2 名义适配 → L3 全量适配）的不对称迟滞升降级；同时借「自主导航」把辨识域扩展到移动底盘（Ξ 16→24 维），用「移动即辨识」的被动巡航数据（经 PE 检验）替代近半主动探试，并把「探试 vs 作业 vs 导航到探试位」交给 lookahead-2 贝叶斯信任域调度器，实现无演示长时程自主作业。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：保险本身也要保险

三个灵感词拼在一起的反应：**FSTAR 解决了「怎么适配」，但它的信任模型是单点赌注；鲁棒性要求把赌注变成保险；自主导航同时提供「更大的风险面」和「免费的辨识数据」。**

1. **鲁棒性视角的缺口**：FSTAR 的门控 λ_t 只看后验方差 U_t = tr(Σ_ξ·diag(w))——这是「参数估计的离散度」，不是「适配后性能的保证」。第 4 轮风险表已预言失败模式：若真实域差不在 Ξ + 低秩残差的结构假设内，后验会自信地收敛到错误 ξ̂，U_t 变小、λ_t→1，系统全速冲向错误适配。**方差小 ≠ 性能好**——必须直接对性能定义最坏情况界。
2. **自主导航的双刃**：无演示自主作业使探索空间不再被演示方案 DS 约束，域差暴露面更大更不可预测，鲁棒层从「可选」变「必需」；但移动底盘每次转向激励地面摩擦、每次加减速激励质量/惯量——巡航轨迹天然满足 PE，是免费探试，可大幅替代 K≤20 的主动探试预算。
3. **调度缺口**：FSTAR 的探试由 HRT 在空闲相位机会主义分配，本质仍是任务驱动的。真正自主的系统要自己回答：何时停下作业去探试？去哪里探试（导航目标即探试位点）？信任到什么程度才允许升级？——这是决策问题，不是估计问题。

### 1.2 三个新创新点（C5–C7，叠加 C1–C4）

- **C5 分布鲁鲁棒适配（DR 门控）**：维护 ξ 的 Fisher 置信椭圆 C_α(K)（含有限样本校正因子 c_χ），残差修正不是针对 ξ̂ 计算而是对 C_α 内最坏 ξ 的 min-max 闭式解（S-lemma）；门控指标从 U_t 升级为最坏情况性能退化界 Δ_worst——「不确定时退回 sim 先验」从启发式变为显式保证。
- **C6 信任阶梯（Trust Ladder）**：L0 sim 先验 / L1 DRO 保守适配 / L2 名义适配 / L3 全量适配；升级需连续 N_stable 周期满足最坏界阈值（迟滞），降级单次触发（不对称迟滞，升级难降级易）；安全不变量：当前级授权的适配幅值 ≤ 该级已证明的最坏情况余量。
- **C7 移动即辨识 + 自主探试调度**：Ξ 扩展至 p=24（+底盘质量/惯量/轮地摩擦/坡度/耦合柔顺 8 维）；巡航期被动数据经滑窗 PE 检验（λ_min 门槛 + 接触事件剔除）计入 Fisher 信息；「continue / probe-here / navigate-to-probe / recal」由 UCB 型信任域调度器（lookahead-2）决策，探试位点 = 最优激励位。

### 1.3 与第 4 轮的衔接

- FSTAR 的 EKF / D-最优探试 / 残差超网络 g_ψ / DriftGuard 全部保留；ASTRA 只改「信任的计算方式」（点→集合）、「授权的方式」（标量门控→分级阶梯）、「数据的来源」（纯主动→主动+被动）。
- 第 3 轮对抗增强样本的角色升级：从 meta 分布的「尾部覆盖」升级为 DRO 内层 max 的「最坏情况 ξ 代理采样」。
- HRT 预算从四维 (α_VLA, α_col, α_hc, α_cal) 扩为五维输入（+信任等级 L_t），fallback 枚举不变（recal 语义由信任阶梯承载）。

---

## 2. 形式化定义（叠加 FSTAR 符号）

### 2.1 分布鲁鲁棒适配

Fisher 置信椭圆（有限样本校正）：
$$\mathcal{C}_\alpha(K) = \{\xi : (\xi-\hat\xi_K)^\top F_K (\xi-\hat\xi_K) \le \rho_\alpha\}, \quad \rho_\alpha = \chi^2_{p,1-\alpha}\cdot c_\chi(K)$$

最坏情况性能退化界与 DRO 修正：
$$(\Delta_{worst},\ \Delta a^{rob}) = \Big[\max_{\xi \in \mathcal{C}_\alpha} L(\xi) - L(\hat\xi)\Big]_+,\quad L(\xi) = \|\pi_{sim}(\cdot;\xi) + g_\psi(z; W(\xi)) - a^*\|^2$$

损失对 ξ 局部二次化后由 S-lemma 得闭式最坏点（见命题 65）：$\xi_w = \hat\xi + \sqrt{\rho_\alpha/\lambda_{max}}\, F_K^{-1/2} v_{max}$。

### 2.2 信任阶梯

$$L_t \in \{0,1,2,3\}：\quad \text{Upgrade: 连续 } N_{stable} \text{ 周期 } \Delta_{worst} \le \tau_\Delta^{(L)} \text{ 且 ECE 达标}；\quad \text{Downgrade: 单次违规信号}$$

门控改为最坏界驱动：$\lambda_t = \sigma\big((\tau_\Delta(L_t) - \Delta_{worst,t})/\kappa\big)\cdot s(\alpha_{cal})$；各级适配幅值授权 $B(L_0) = 0 < B(L_1) < B(L_2) < B(L_3)$。

### 2.3 移动即辨识

底盘参数族 ξ_nav ∈ R^8 并入 Ξ（p: 16→24）；巡航被动观测 (u_t, y_t) 经滑窗 PE 检验后计入 Fisher：
$$\lambda_{min}\Big(\textstyle\sum_{t \in \mathcal{W}} H_t^\top \Sigma_y^{-1} H_t\Big) \ge \alpha_{PE} \Rightarrow \text{EKFUpdate 吸收}；\quad k_{eff} = \frac{\log\det F_{累计} - \log\det F_0}{\Delta_{logdet}^{avg}(\text{主动单步})}$$

### 2.4 自主调度

UCB 型信任域：$Score(s) = \hat g_{info}(s) + c\sqrt{\ln T / n_s} - c_r\, Risk(s) + c_g\, Gain_{task}(s)$，s ∈ {continue, probe-here, navigate(u_best), recal}；navigate 的信息增益用 lookahead-2（到达后单步探试的预期 logdet 增量）；u_best = 最优激励位（λ_min(F) 特征方向）。

---

## 3. 当前最大风险（一句话）

**鲁棒层自身的过度自信：DRO 置信椭圆在小样本（K≤20）与非高斯后验下的真实覆盖率无法先验保证，若有限样本校正 c_χ 仍偏乐观，「最坏情况保证」本身会成为新的单点故障，且 min-max 解的保守性会侵蚀名义性能——该风险的暴露依赖事后覆盖率审计闭环，但其上限由元训练分布决定，部署前无法彻底验证。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 5 轮设计产物（ASTRA：分布鲁棒信任阶梯的自主仿真-现实适配层，承接 FSTAR）

## 0. 算法伪代码

### 算法 12：ASTRA 部署主循环

```
输入：D^4RTC 全栈（VLA_θ, IASN, HRT, CollisionCheck, HybridCtrl），
     FSTAR 产物（辨识编码器 r_ω, 残差超网络 g_ψ, 先验 p(ξ)），
     ASTRA 增量（DR 求解器 A7、信任阶梯 A8、移动即辨识+调度器 A9），
     置信水平 1−α、有限样本校正 c_χ(K)，阈值 {τ_Δ^{(1)}, τ_Δ^{(2)}, τ_Δ^{(3)}}，
     N_stable=200（≈2 s @100 Hz），PE 门槛 α_PE，驻留时间 T_dwell=1 s
输出：τ_t^{final}, (ξ̂_t, Σ_ξ,t), L_t ∈ {0,1,2,3}, Δ_worst,t,
     (α_VLA, α_col, α_hc, α_cal), λ_t, drift_flag

// ── 阶段 1：会话启动（一次性，同算法 11 骨架）──
 1: (ξ̂_0, Σ_ξ,0) ← r_ω(I_{0:w}, f̂_{ext,0:w})              // FSTAR 零样本热启动
 2: F_0 ← Σ_ξ,0^{-1}；K ← 0
 3: for k = 1 to K_max do                                   // 主动探试（复用 A5）
 4:     仅自由空间相位；u_k ← D-OptimalExcite(ξ̂_{k-1}, F_{k-1}, C_exc)
 5:     EKFUpdate → (ξ̂_k, Σ_ξ,k, F_k)；logdet 增益 < ε_g 则 break
 6: ρ_α ← χ²_{p,1−α} · c_χ(K)                               // 命题 69 有限样本校正
 7: C_α ← {ξ : (ξ−ξ̂_K)ᵀ F_K (ξ−ξ̂_K) ≤ ρ_α}
 8: (·, Δ_worst,0) ← WorstCaseResidual(z_0, C_α, F_K, g_ψ)  // 算法 A7
 9: L_0 ← TrustLadder.init(Δ_worst,0, ECE_0)                // 算法 A8，通常落 L0/L1

// ── 阶段 2：部署主循环（每控制周期 100 Hz）──
10: State_t ← EstimateState(·)；d_t ← DriftGuard(力残差滑窗)   // 复用 A6
11: (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State_t ⊕ d_t ⊕ L_t)  // 五维输入
12: τ_t^{sim} ← D4RTC_Cycle(I_t, Q_t, q_t, T_ee,t, f̂_ext,t; α_VLA, α_col, α_hc)
13: 每 0.5 s（慢时标）：z_t ← r_ω^{enc}(·)；
    (Δa^rob, Δ_worst,t) ← WorstCaseResidual(z_t, C_α, F_K, g_ψ)          // A7
14: L_t ← TrustLadder(L_{t−1}, Δ_worst,t, ECE_t, d_t, margin_t)          // A8
15: Δa_t ← 按 L_t 取值：L0→0；L1→Δa^rob；L2/L3→Δa^{nom}=g_ψ(z_t; W(ξ̂))
    并限幅 ‖Δa_t‖∞ ≤ B(L_t)                                              // 等级幅值授权
16: λ_t ← σ((τ_Δ(L_t) − Δ_worst,t)/κ) · s(α_cal)            // 门控由最坏界驱动
17: τ̃_t ← λ_t·(τ_t^{sim} + Jᵀ·Δa_t) + (1−λ_t)·τ_t^{sim}
18: τ_t^{final} ← QP_Project_{τ,col}(τ̃_t, C_safe, h_col)     // 幂等投影（继承命题 62）
19: if 导航相位 and PE-Check(滑窗 H_t) ≥ α_PE then           // 移动即辨识（A9a）
20:     EKFUpdate 吸收巡航被动观测；接触事件窗整窗丢弃
21: (s*, k_eff) ← π_sched(信息增益估计, Risk, 任务进度; lookahead=2)      // A9b
22: if s* ≠ continue and 相位允许 then 将 probe/navigate 动作入相位队列
23: if drift_flag and fallback == recal then 降级至 L_{t}−1 并排队再探试（K'≤5）
24: return τ_t^{final}, (ξ̂_t, Σ_ξ,t), L_t, Δ_worst,t, λ_t, drift_flag
```

### 算法 A7：WorstCaseResidual（DRO 最坏情况求解，慢时标 2 Hz）

```
输入：z_t, (ξ̂, F_K), 椭圆半径 ρ_α, 残差超网络 g_ψ, 保守插值系数 μ=0.5
输出：Δa^rob, Δ_worst

 1: L(ξ) ← ‖π_sim(·;ξ) + g_ψ(z_t; W(ξ)) − a_ref‖²          // 对 ξ 泰勒二次化
 2: g ← ∇_ξ L(ξ̂)；H_ξ ← ∇²_ξ L(ξ̂)                           // 自动微分
 3: // S-lemma：椭圆约束下二次型的 max ⟺ 广义特征值问题
 4: M ← F_K^{-1/2} H_ξ F_K^{-1/2}；v_max, λ_max ← eig_max(M)
 5: ξ_w ← ξ̂ + sqrt(ρ_α/λ_max) · F_K^{-1/2} v_max            // 最坏点在椭圆边界上
 6: Δ_worst ← max(0, L(ξ_w) − L(ξ̂))
 7: W̄ ← μ·W(ξ_w) + (1−μ)·W(ξ̂)；Δa^rob ← g_ψ(z_t; W̄)        // 保守侧插值
 8: return Δa^rob, Δ_worst
```

### 算法 A8：TrustLadder（不对称迟滞升降级）

```
输入：L_{t−1}, Δ_worst,t, ECE_t, d_t, 碰撞裕度 margin_t
输出：L_t

// 升级：需连续 N_stable=200 周期满足（迟滞）
 1: if L=0 and Δ_worst ≤ τ_Δ^{(1)} and ECE < 0.1: 升级计数+1 else 清零
 2: 计数满 → L←1（启用 DRO 保守适配）
 3: if L=1 and 名义残差 ‖r_t‖ 连续达标: L←2（启用名义适配）
 4: if L=2 and 配对验证增益显著（Wilcoxon, p<0.05）: L←3（全量适配）
// 降级：单次触发（不对称）
 5: if margin_t < τ_margin or d_t > τ_drift or ECE > 0.15: L←max(L−1, 0)
 6: if 碰撞/硬停事件: L←0（直接回 sim 先验）
// 最小驻留：距上次切换 < T_dwell 则保持 L_{t−1}（防抖）
 7: return L_t
```

### 算法 A9：IdentifyWhileMoving + 自主探试调度

```
// A9a 移动即辨识（导航相位，每周期摊销）
 1: 滑窗 W=64：F_W ← Σ_{t∈W} H_tᵀ Σ_y^{-1} H_t（H_t 来自底盘动力学 f_sim(·;ξ_nav)）
 2: if λ_min(F_W) ≥ α_PE and 窗内无接触事件: EKFUpdate 吸收；else 整窗丢弃
 3: k_eff ← (logdet F_累计 − logdet F_0) / Δlogdet_avg(主动单步)   // 等效探试数
// A9b UCB 型信任域调度（lookahead=2）
 4: 动作集 S = {continue(作业), probe-here, navigate(u_best), recal}
 5: u_best ← argmax_u 预期 λ_min(F) 增量（探试位点 = 最优激励位）
 6: Score(s) = ĝ_info(s) + c·sqrt(ln T / n_s) − c_r·Risk(s) + c_g·Gain_task(s)
 7: navigate 的 ĝ_info 用 lookahead-2：到达后执行单步探试的预期 logdet 增量
 8: s* ← argmax Score；若 s* ≠ continue 且相位允许 → 入相位队列（不抢力控环）
 9: return s*, k_eff
```

---

## 1. 可辨识参数子空间 Ξ 扩展规格（16 → 24 维）

| 参数族 | 符号 | 维度 | 范围 | 影响通路 |
|---|---|---|---|---|
| （第 4 轮原 16 维：质量/摩擦/柔顺/延迟/光照/噪声） | ξ | 16 | 不变 | 不变 |
| 底盘质量/载荷偏心 | ξ_mb | 3 | ±40% | 底盘动力学、ZMP、基座姿态 |
| 轮地摩擦（纵/横） | ξ_μ | 2 | ±50% | 打滑锥约束、导航速度 |
| 地面坡度/不平度标度 | ξ_t | 2 | 连续 | 足端/轮端接触、IMU 偏置 |
| 底盘-臂耦合柔顺 | ξ_j | 1 | ±30% | 基座振动、力控前馈 |
| **合计** | ξ | **p=24**（配置化） | — | — |

**可辨识性预检**：移动操作强耦合场景下，先算联合 Gram 矩阵条件数；κ(F) > κ_max 时冻结 ξ_nav 分支（参数不动、只用残差适配），避免病态辨识。

---

## 2. 符号表（第 5 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathcal{C}_\alpha(K)$ | Fisher 置信椭圆（有限样本校正） | $\mathbb{R}^{p}$ 内凸集 |
| $\rho_\alpha$ | 椭圆半径 $= \chi^2_{p,1-\alpha}\, c_\chi(K)$ | $\mathbb{R}_+$ |
| $c_\chi(K)$ | 有限样本扩张因子（命题 69） | $[1, 3]$ |
| $\Delta_{worst}$ | 最坏情况性能退化界 | $\mathbb{R}_+$ |
| $\xi_w$ | 椭圆边界最坏点 | $\mathcal{C}_\alpha$ |
| $L_t$ | 信任等级 | {0,1,2,3} |
| $B(L)$ | 等级幅值授权 | $B(0){=}0 < B(1){<}B(2){<}B(3)$ |
| $\tau_\Delta^{(L)}$ | 等级 L 的最坏界阈值 | $\mathbb{R}_+$ |
| $N_{stable}, T_{dwell}$ | 升级迟滞窗 / 最小驻留 | 200 周期 / 1 s |
| $\xi_{nav}$ | 底盘参数族 | $\mathbb{R}^8$ |
| $\alpha_{PE}$ | 滑窗 PE 门槛（λ_min 下界） | $\mathbb{R}_+$ |
| $k_{eff}$ | 被动数据等效探试数 | $\mathbb{R}_+$ |
| $s \in \mathcal{S}$ | 调度动作 | {continue, probe, navigate, recal} |
| $\pi_{sched}$ | UCB 信任域调度器 | lookahead=2 |

---

## 3. 复杂度分析（含每周期延迟预算）

| 模块 | 时间 | 空间 | 部署 |
|---|---|---|---|
| WorstCaseResidual (A7) | O(p³)，p=24，≈1.4e4 flops | O(p²) | Edge，2 Hz 慢时标 |
| TrustLadder (A8) | O(1) | O(1) | Edge |
| PE 检验 (A9a) | O(W·p²)/周期摊销，W=64 | O(W·p²) | Edge |
| 调度器 (A9b) | O(|S|·2·C_est)=O(8·C_est) | O(|S|·T_hist) | Edge，1 Hz |
| EKF（p=24） | O(p²)=O(576) | O(p²) | Edge |
| FSTAR 原有（A4–A6、D^4RTC） | 不变 | 不变 | Edge |

**每周期新增延迟（100 Hz，10 ms 截止）**：PE 检验摊销 < 0.05 ms + TrustLadder < 0.01 ms + 等级混合/限幅 < 0.02 ms ≈ **0.08 ms**；A7 的 O(p³) 在 2 Hz 慢时标执行，折合每周期 < 0.05 ms；调度器 1 Hz。**合计新增 < 0.15 ms/周期**，叠加第 4 轮的 1.15 ms 仍 < 13% 截止，不破坏 HRT 实时性；高负载时 α_cal→0、L→0 可整体旁路 ASTRA。

---

## 4. 正确性论证（命题 65–69）

**命题 65（DRO 最坏情况闭式解）**：设 L 对 ξ 在 ξ̂ 附近二次化：$L(\xi) \approx L(\hat\xi) + g^\top(\xi-\hat\xi) + \frac{1}{2}(\xi-\hat\xi)^\top H_\xi(\xi-\hat\xi)$。约束 $(\xi-\hat\xi)^\top F(\xi-\hat\xi) \le \rho$ 下，由 S-lemma（或 Lagrange 对偶），当 $M = F^{-1/2} H_\xi F^{-1/2}$ 的最大特征对 $(\lambda_{max}, v_{max})$ 满足 $\lambda_{max} > 0$ 时，最坏点为 $\xi_w = \hat\xi + \sqrt{\rho/\lambda_{max}}\, F^{-1/2} v_{max}$（落在椭圆边界），且 $\Delta_{worst} = \frac{\rho\,\lambda_{max}}{2} + \|F^{-1/2}g\|\sqrt{\rho} + o(\cdot)$。二次化误差由信赖域半径控制：椭圆半径 ρ_α 本身随 K 收敛，故局部化误差 O(ρ_α^{3/2}) 可忽略。

**命题 66（信任阶梯安全不变量）**：各级动作集按幅值授权嵌套：$\mathcal{A}(L_0) \subset \mathcal{A}(L_1) \subset \mathcal{A}(L_2) \subset \mathcal{A}(L_3)$，且 B(L) 单调；凸混合 + 幂等投影保持 $\mathcal{C}_{safe}$（继承命题 62）。升降级规则保证任意 t：$\|\Delta a_t\|_\infty \le B(L_t) \le$ 该级已证明的最坏余量，故任意时刻性能下界 ≥ L0 性能 − Δ_worst(L_t)——**每一级授权都有显式最坏界背书，降级路径永远存在且单步可达**。

**命题 67（自主探试调度的信息-遗憾界）**：UCB 型调度在 T 步内的贝叶斯遗憾 $\mathcal{R}_T \le O(\sqrt{|\mathcal{S}| T \ln T})$（标准 UCB 分析）；单步信息增益部分继承 logdet 的单调次模性（命题 61），故每步增益 ≥ (1−1/e)·单步最优；lookahead-2 对 navigate 动作的增益估计偏差由 Lipschitz 假设界定为 O(L_g·d_{nav})。

**命题 68（移动即辨识换算律）**：若巡航轨迹的激励矩阵滑窗满足 PE（λ_min(F_W) ≥ α_PE），则 T 步巡航的 Fisher 增量 $\log\det F_T - \log\det F_0 \ge T_{pe} \cdot \log\det(I + \alpha_{PE} \Sigma_y^{-1}/p)$ 型下界；定义 $k_{eff}$（A9a 第 3 行）后，操作上「巡航 D 米 ≈ 等效 k*(D) 步主动探试」，k* 与轨迹曲率/加减速丰富度成正比。转向与加减速动作天然激励 ξ_μ、ξ_mb——这是几何事实而非附加假设。

**命题 69（有限样本椭圆校正）**：K ≤ 20 时 χ² 渐近半径偏乐观（Wishart 尾部更重）。用贝叶斯自助（B=200）估计 F_K 的不确定性，扩张因子 $c_\chi(K) = 1 + z_{1-\alpha} \cdot \mathrm{CV}(F_K)$（CV 为集成/自助估计的变异系数）；事后覆盖率审计（滚动窗口内真实残差落入椭圆预测带的频率）要求经验覆盖 ≥ 1−α−ε_c，不满足则在线增大 c_χ（保守方向），构成覆盖率的自校正闭环。

---

## 5. 实验设计

**平台**：Isaac Lab / MuJoCo 双后端；7-DoF 臂 + 平行夹爪 + 六维 F/T + RGB-D（继承第 4 轮）+ **差速底盘（移动操作平台）**；真机同构。

**任务**：
- T1（继承）：D^4RTC-TaskSuite 5×5×3 网格 × 12 种连续材料参数；
- T2（新增 OOD）：第 13 种未见材料 + 未建模坡道/地毯，专测 DRO 保命能力；
- T3（新增自主）：8 h 无演示自主巡逻-抓取（目标点集 + 操作任务随机到达）；
- T4（新增移动操作）：边走边抓（底盘-臂强耦合，专测 ξ_nav 联合辨识）。

**K-shot 曲线**：K ∈ {0, 5, 10, 20} × L ∈ {L1, L2, L3}；记录适配墙钟与覆盖率。

**基线**：
- B0–B5：第 4 轮全套（B5 = FSTAR 完整，即本轮 SOTA 对照）；
- B6 = ASTRA 去 DRO（点门控，退回 FSTAR 门控）；
- B7 = ASTRA 去信任阶梯（单级授权）；
- B8 = ASTRA 去移动即辨识（纯主动探试）；
- B9 = ASTRA 完整。

**指标**：任务成功率、OOD 成功率衰减比、力跟踪 RMSE、适配墙钟、探试时间/能量、ECE、**椭圆经验覆盖率**、**信任阶梯误升级率/误降级率**、**k_eff/K_max**（被动替代率）、24 h 无人工干预率。

**消融**：C5（去 DR）、C6（去阶梯）、C7（去移动即辨识）逐项关闭。

**预注册假设**：
- H1'：OOD 材料（T2）上 B9 成功率 ≥ B5 + 10 pt；
- H2'：信任阶梯误升级率 < 5%（事后审计口径）；
- H3'：移动即辨识使同精度下主动探试需求减少 ≥ 40%（k_eff ≥ 0.4·K_max 等效）；
- H4'：全程安全违规 = 0（含 T3/T4）；
- H5'：8 h 自主任务（T3）无人工干预率 ≥ 80%；
- H6'：椭圆经验覆盖率 ≥ 90%（名义 1−α = 0.9）。

---

## 6. 风险表（含监控指标）

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| DRO 椭圆小样本覆盖不足 | K≤20、非高斯后验 | 滚动经验覆盖率 | 命题 69 自助校正 + 在线增大 c_χ + 集成 Wishart |
| min-max 过保守 | 名义性能下降 > x% | L1 vs L2 成功率差 | 双模式阶梯 + 升级迟滞，名义/鲁棒按证据切换 |
| 移动即辨识数据污染 | 巡航期意外接触 | 窗内接触事件计数 | 接触检测整窗剔除 + PE 门槛双保险 |
| 自主调度震荡/死锁 | 信息-风险权衡振荡 | 动作切换频率、任务停滞时长 | 不对称迟滞 + lookahead-2 + 人工介入兜底 |
| 底盘-臂参数耦合不可辨识 | T4 强耦合、κ(F) 病态 | Gram 条件数 | 可辨识性预检 + ξ_nav 分支冻结回退 |
| 等级频繁切换 | 阈值边界抖动 | 切换频率 | 不对称迟滞 + 最小驻留 T_dwell |
| （继承）模型偏差 | 残差能量不降 | 残差能量斜率 | 第 4 轮结构审计闭环保留 |

---

## 7. 当前最大风险

**鲁棒层自身的过度自信：DRO 置信椭圆在小样本（K≤20）与非高斯后验下的真实覆盖率无法先验保证，若命题 69 的有限样本校正仍偏乐观，「最坏情况保证」本身会成为新的单点故障——错误适配不再以「高置信度的点估计」出现，而是以「覆盖不足的置信集」出现，min-max 解在过小的椭圆上照样自信；同时 min-max 的保守性会侵蚀名义性能。该风险依赖事后覆盖率审计闭环来暴露，但校准上限由元训练分布决定，部署前无法彻底验证——本轮把第 4 轮的「点估计过度自信」封堵后，风险下沉到了「集合校准可靠性」这一层，研究即如此逐层剥洋葱。**
<!-- ARTIFACT:END -->