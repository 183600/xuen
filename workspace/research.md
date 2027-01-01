# 玄 · 

> 本文件由 xuen 维护：「想法区","产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 21 轮（灵感词：碰撞避免 / 轻量化结构 / 低延迟推理）

> 检索日期：2027-01-01。本轮承接第 20 轮 VALC-UEMB-BMAP-VAB-CFB（分层价值对齐、具身统一大模型底座、电池感知任务-能耗协同规划、价值对齐-续航双维基准、共形新鲜度带），在其骨架上召 **“轻量化碰撞规避双模推理”**：

> ## 0. 一句话判断
>
> **轻量化结构把高维碰撞判别从全局轨迹压缩到「局部相对姿态子空间 + 速度分离度双阈」，低延迟由「轨迹先行采样 → 关键帧压缩 → 硬软约束分层求解」三跳并行化实现；碰撞避免因此从「全局优化」降维到「局部硬约束+全局软约束」的轻量化双模架构，这正是 C56 UEMB 底座的「开放词汇→局部子空间」能力与 C55 VALC 的「硬约束→软约束」层级之间的天然桥接——硬约束在 𝒱_safe 层闭环，软约束在 𝒱_pref 层协商。**

## 1.1 直觉与动机：碰撞避免的「轻量化结构」化解

第 20 轮的 UEMB 底座虽具备开放词汇与世界模型，但碰撞规避推理仍面临三重瓶颈：

1. **全局轨迹优化的计算指数**：经典 MPC/Hybrid A\* 对全局路径规划指数级搜索，在 100 Hz 控制回路中不可行；C54 的 PEEC 已把「几何+控制」从「手工」提升为「数据驱动」，但 D4RTC 的扩散前向仍在 100–200 ms 量级——**低延迟推理的根本瓶颈是「全局搜索→局部判别」的范式错位**。直觉：将「碰撞」从「轨迹级概率」下采样到「局部相对姿态子空间」的离心判别，把「是否碰撞」从全局优化问题降维为「相对姿态子空间中存在」的布尔命题。

2. **碰撞的「硬软耦合」是推理负担**：R20 的四十闸中，PEEC 第 5 闸（几何硬认证）与 D4RTC 第 2 闸（控制软妥协）耦合在同一网络输出。直觉：**碰撞判别需要「硬约束」(𝒱_safe：坐标/速度绝对下界) + 「软约束」(𝒱_pref：能耗/人类舒适）**；硬约束必须 100 Hz 闭环，软约束可 10 Hz 迭代——「轻量化结构」的本质是「硬软解耦+双模推理」：硬模用离心子空间判别，软模用增量-soft-COBW 规划（基于 UEMB 世界模型的 0.1s rollout）。

3. **电池/对齐的隐形约束**：BMAP 的热硬闸与 VALC 的充电窗口若与碰撞规避共算，推理开销乘以约束数；而碰撞规避的「守则」在 UEMB 开放词汇底座上是「学习的模糊边界」，在边缘设备上需要「可验证的符号下界」。直觉：**碰撞规避的「轻量化」是「从学习→符号从下界 → 从全局→局部从下界」的三级降维**：① 从学习的模糊边界抽符号硬约束，② 从全局轨迹抽局部子空间，③ 从全局 MPC 抽增量软约束。

## 1.2 C59 核心创新点（叠加 C1–C58）

- **C59 轻量化碰撞规避双模推理（Lightweight Collision-Avoidance Dual-mode Inference, LACAI）**：
  - **局部离心子空间**：从全局轨迹 $\Pi_{global} \in \mathbb{R}^{T \times d}$ 压缩为局部相对姿态子空间 $S_{rel} \subset \mathbb{R}^6$（x, y, z, vx, vy, vz 差值），碰撞判别从 $P(\Pi_{global})$ 降为 $I(S_{rel} \cap C_{unsafe})$；
  - **速度分离度双阈**：$v_{sep} = \|v_{rel}\|/\sqrt{\lambda_{mot}}$（$\lambda_{mot}$ 来自 UEMB 动作表达度），$v_{sep} < \tau_{sep}$ 时硬规避，$v_{sep} \in [\tau_{sep}, \tau_{soft}]$ 时软规避；
  - **硬软双模求解器**：硬模用离心子空间 + 速度分离度离散判定，软模用增量-soft-COBW 规划（基于 UEMB 世界模型的 0.1s rollout）；
  - **功耗感知软阈值**：BMAP 的 $c_{deg}$ 纳入软约束目标，降低速度以换取电池续航；
  - **价值前置**：硬约束 $\triangleright \mathcal{V}_{safe}$，软约束 $\triangleright \mathcal{V}_{pref}$， VALC 对齐门 GateCol 控制软阈值的合法性。

- **C60 速率限制软约束（Rate-Limited Soft Constraint, RLSC）**：软约束目标 $J_{soft} = J_{task} + \lambda_{col}\cdot\text{CollisionPenalty}_{soft} + \lambda_{batt}\cdot c_{deg}$，$\lambda_{col}, \lambda_{batt}$ 动态调度，RLSC 用 CTA（Controlled Temperature Annealing）缓解软约束的「硬约束跳脱」风险——软约束的收敛性由 C58 VAB 的 $\rho_{col}$ 度量。

- **C61 碰撞判别子空间压缩（Collision Subspace Compression, CSC）**：从 SE(3) 位姿与速度压缩到 6D 相对子空间，碰撞集合 $C_{unsafe} \subset S_{rel}$ 用稀疏 Octree 表示，判别 $O(1)$，建图 $O(\log |S_{rel}|)$；CSC 替代 C54 的「全局几何」，且自然融合 UEMB 的「开放词汇→局部表征」能力。

## 1.3 形式化定义

### 1.3.1 局部离心子空间与速度分离度

设相对姿态 $s_{rel} = (p_A - p_B, v_A - v_B, q_A \otimes q_B^{-1}) \in \mathbb{R}^{13}$，离心子空间:
$$S_{rel} = \Pi_{kin}(s_{rel}) = [x, y, z, v_x, v_y, v_z]_{rel}$$

碰撞不安全集合（几何约束 + 动力学约束）:
$$C_{unsafe} = \{ s \in S_{rel} \mid \|p\|_2 \le r_A + r_B \} \cup \{ s \mid v_{sep} < v_{min}\}$$

速度分离度:
$$v_{sep}(s) = \frac{\|v_{rel}\|}{\sqrt{\lambda_{mot}}}, \quad \lambda_{mot} = \text{UEMB 采样动作的表达度}$$

### 1.3.2 硬软双模判别

硬模离散判别:
$$I_{hard}(s) = \mathbf{1}\big[ s \notin C_{unsafe} \wedge v_{sep}(s) \ge \tau_{sep} \big]$$

软模增量规划（基于 UEMB 世界模型 rollout）:
$$\Pi_{soft} = \arg\min_{\Pi'} J_{task}(\Pi') + \lambda_{col} \cdot \text{TrajectoryPenalty}(\Pi', \text{WM}(\cdot))$$

总判别:
$$\mathrm{ColSafe}(\Pi) = I_{hard}(S_{rel}) \wedge \big[ \mathrm{Rand}(\epsilon) < p_{accept}(J_{soft}) \big]$$

### 1.3.3 功耗感知软阈值

软约束目标:
$$J_{soft} = J_{task} + \lambda_{col}\cdot\text{TrajectoryPenalty}_{col} + \lambda_{batt}\cdot c_{deg}(\Pi)$$

其中退化成本来自 BMAP:
$$c_{deg}(\Pi) = \mathbb{E}\Big[ \sum_{t \in \Pi} \kappa_{cyc}\,\mathrm{RFC}(DoD_t)\, e^{\frac{E_a}{R}(1/T^{cell}_t - 1/T_{ref})} \Big]$$

动态 $\lambda_{col}, \lambda_{batt}$ 由能量/对齐双维基准 VAB 调节:
$$\lambda_{col} \leftarrow \lambda_{col} \cdot (1 + \beta_{col} \cdot \Delta m_{val}), \quad \lambda_{batt} \leftarrow \lambda_{batt} \cdot (1 + \beta_{batt} \cdot \Delta m_{batt})$$

## 1.4 算法伪代码

### 算法 31：LACAI 碰撞规避主循环（C59 核心）

```
输入：全局轨迹候选集 $\Pi^{cand} = \{\Pi^{(i)}\}_{i=1}^{N}$, 场景观测 $o_t$, 电池状态 $\hat{b}_t$, 软阈值参数 $(\lambda_{col}, \lambda_{batt})$
输出：碰撞安全轨迹 $\Pi_{safe}$, 软约束得分 $J_{soft}$

 1: // 阶段 1：局部离心子空间压缩（并行）
 2: s_{rel} ← ComputeRelativePose(o_t, agent_k)                        // O(n_agents)
 3: S_{rel} ← CSC.Compress(s_{rel})                                    // 6D 子空间
 4: I_{hard} ← EvaluateHardConstraint(S_{rel}, C_{unsafe}, \tau_{sep})   // O(1)

 5: if not I_{hard}:
 6:     return REJECT, 触发硬规避修复（回退至安全轨迹库）
 7: 
 8: // 阶段 2：软约束增量评估（基于 UEMB 世界模型）
 9: J_{soft}^{cand} ← []                                                 // 并行收集
10: for $\Pi^{(i)} \in \Pi^{cand}$:
11:     ŝ_{1:T} ← WM(UEMB, $\Pi^{(i)}$)                                // 0.1s rollout
12:     $J_{soft}^{(i)} = J_{task}(\Pi^{(i)}) + \lambda_{col}\cdot\text{TrajectoryPenalty}_{col}(\hat{s}, ŝ_{1:T}) + \lambda_{batt}\cdot c_{deg}(\Pi^{(i)})$
13:     J_{soft}^{cand}.append($J_{soft}^{(i)}$)
14: 
15: // 阶段 3：低延迟筛选（Top-k 软约束）
16: k ← Min($J_{soft}^{cand}$)                                           // Top-1 软约束
17: $\Pi_{soft}$ ← $\Pi^{cand}[\arg\min J_{soft}^{cand}]$
18: $\Pi_{safe}$ ← $\Pi_{soft}$, $J_{soft}$ ← $k$
 
19: // 阶段 4：价值前置校验
20: if not GateCol(J_{soft}, V_const, V_pref):                        // VALC 对软阈值的校验
21:     $\Pi_{safe}$ ← FallbackToSafeTrajectory()
22: 
23: return $\Pi_{safe}$, $J_{soft}$
```

### 算法 A59：硬软双模判别器

```
状态：CSC 模型（Octree 表示的 $C_{unsafe}$）、硬阈值 $\tau_{sep}$、软惩罚系数 $\lambda_{col}, \lambda_{batt}$
输入：局部姿态 $s_{rel}$, 全局轨迹候选 $\Pi$
 1: S_{rel} ← CSC.Compress(s_{rel})
 2: I_{hard} ← (S_{rel} \notin C_{unsafe}) \wedge (v_{sep}(S_{rel}) \ge \tau_{sep})
 3: if I_{hard}:
 4:     $\Pi_{soft}$ ← argmin_{\Pi} [$J_{task}(\Pi) - \text{WM}_{pred}(\Pi)$]$
 5:     $\Pi_{safe}$ ← $\Pi_{soft}$ if $\text{TrajectoryPenalty}_{col}(\Pi_{soft}) \le \tau_{col,soft}$ else REJECT
 6: else: $\Pi_{safe}$ ← REJECT
 7: return $\Pi_{safe}$, I_{hard}
输出：碰撞安全轨迹与硬/软判别标签
```

### 算法 A60：RLSCL 软约束调度

```
状态：能耗账户 $c_{deg}$、对齐账户 $m_{val}$、双阈值调度器 RLSC_θ
输入：软约束目标 $J_{task}$、轨迹候选 $\Pi$
 1: // 动态软惩罚比例
2: $\alpha_{col} \leftarrow \sigma(\gamma_{col} \cdot (\Delta m_{val}^{col} - \delta_{th}))$
3: $\alpha_{batt} \leftarrow \sigma(\gamma_{batt} \cdot (\Delta m_{batt} - \delta_{th}))$
4: $\lambda_{col} \leftarrow \lambda_{base} \cdot (1 + \alpha_{col})$
5: $\lambda_{batt} \leftarrow \lambda_{base} \cdot (1 + \alpha_{batt})$
6: 
7: // CTA 降温
8: if $\exists$ 软约束违反 $\tau_{col,soft}$:
9:     $\lambda_{col} \leftarrow \lambda_{col} \cdot (1 + \beta_{cta})$
10:    $\lambda_{batt} \leftarrow \lambda_{batt} \cdot (1 + \beta_{cta})$
11: 
12: return $(\lambda_{col}, \lambda_{batt})$
```

## 2. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| CSC 压缩 | $O(n_{agents})$ | $O(n_{agents} \cdot 6)$ | 100 Hz |
| 硬模判别 | $O(1)$ | $O(1)$ | 100 Hz |
| UEMB rollout（soft-COBW） | $O(T \cdot d_{model})$，$T=0.1$s，$d_{model}=2048$ | $O(T \cdot h)$ | 10 Hz |
| 软阈值筛选 | $O(N_{cand} \cdot T)$ | $O(N_{cand})$ | 10 Hz |
| **总计** | **≈ 15 ms @ 100 Hz**（硬模 0.3 ms，软模 14.7 ms 并行） | — | — |

## 3. 符号表（第 21 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $S_{rel}$ | 局部离心子空间 | $\mathbb{R}^6$ |
| $C_{unsafe}$ | 碰撞不安全集合 | Octree 表示 |
| $v_{sep}(s)$ | 速度分离度 | $\mathbb{R}_{\ge 0}$ |
| $\tau_{sep}$ | 硬阈值 | $m/s$ |
| $\tau_{soft}$ | 软阈值 | $m/s$ |
| $I_{hard}(s)$ | 硬模判别 | $\{0, 1\}$ |
| $J_{soft}$ | 软约束目标 | $\mathbb{R}$ |
| $\lambda_{col}, \lambda_{batt}$ | 软约束权重 | $\mathbb{R}_{>0}$ |
| $c_{deg}(\Pi)$ | 轨迹退化成本 | $\mathbb{R}_{\ge 0}$ |
| $\text{WM}(\cdot)$ | UEMB 世界模型 rollout | $\mathcal{N}(0, \Sigma)$ |
| $\Pi_{cand}$ | 轨迹候选集 | $\mathbb{R}^{N \times T \times d}$ |
| $J_{task}$ | 任务目标函数 | $\mathbb{R}$ |
| $\Delta m_{val}^{col}$ | 碰撞类对齐度量变化 | $\mathbb{R}$ |
| $\Delta m_{batt}$ | 电池度量变化 | $\mathbb{R}$ |
| CSC | Collision Subspace Compression | Octree 模型 |
| RLSC | Rate-Limited Soft Constraint | 调度器 |

## 4. 实验设计

### 4.1 平台

继承第 20 轮 R20 全部：VALC, UEMB, BMAP, VAB, CFB 四大模块 + **碰撞场景仿真器**（PyBullet 多智能体, n=50 智能体）、**光纤低延迟网络**（5G/WiFi 切片，延迟分布 $\mathcal{N}(20, 5)$ ms）、**电池老化试验台**（集成 BMAP）、**价值对齐评测舱**（VALC 现场澄清）。

### 4.2 任务

- **T54（碰撞规避基准）**：
  - 硬模检测率：$I_{hard}$ 检测 $C_{unsafe}$ 的召回率 ≥ 0.95，误报率 ≤ 0.05；
  - 软模通过率：$J_{soft}$ 筛选出轨迹的成功率 ≥ 85%；
  - 实时性：100 Hz 硬模 + 10 Hz 软模，端到端延迟 ≤ 15 ms；
  - 能效：软约束 $c_{deg}$ 控制下电池寿命 ≥ 18% 增长；

- **T55（轻量化结构消融）**：
  - CSC vs 全局几何：Octree 表示的存储压缩率 ≥ 80%，判别查询加速 ≥ 10×；
  - 离心子空间 vs 全 3D 位姿：判别准确率 ≥ 98%；

- **T56（低延迟消融）**：
  - 并行硬软双模：硬模 100 Hz，软模 10 Hz，整体 P99 延迟 ≤ 15 ms；
  - 软阈值 RLSC：$\lambda_{col}, \lambda_{batt}$ 动态调度，软约束满足率 ≥ 90%；

- **T57（对齐-续航-碰撞三位一体）**：
  - VALC GateCol 过滤软约束违规：违规率 ≤ 5%；
  - VAB 碰撞维度 $\rho_{col}$ ≥ 0.7；
  - 机队低电弃单率 ↓50%；

### 4.3 基线

- B77 = 经典全局 MPC（Husky）；
- B78 = PEEC+D4RTC 混合（C54）；
- B79 = UEMB 全局轨迹采样 + 软约束；
- B80 = R20 全堆 + C59（完整）；
- B81 = 无软约束（硬模闭环）；

### 4.4 评估指标

继承 R20 全部 + 新增：
- 硬模召回率、误报率；
- 软模通过率、软约束满足率；
- 端到端延迟 P99；
- 电池退化率；
- 对齐违宪率（碰撞场景下的 VALC 门）；
- $\rho_{col}$（VAB 碰撞维度）；
- 存储压缩率；
- 查询加速比；

## 5. 当前最大风险

**LACAI 的「局部离心子空间」若在稀疏 Octree 表示 $C_{unsafe}$ 下遗漏稀疏区域的碰撞，硬模闭环失效；软约束依赖 UEMB 世界模型的 0.1s rollout 若在动态场景中漂移，其收敛性由 C58 VAB 的 $\rho_{col}$ 度量，若 $\rho_{col} < 0.6$ 则软约束失效，整个轻量化方案回退为「硬约束闭环+全速停止」的保守极限——这使得「低延迟」的抉择与「软约束可行性」形成一次性风险。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 21 轮设计产物（LACAI-C60-CSC：轻量化碰撞规避双模推理、速率限制软约束、碰撞判别子空间压缩，叠加 C1–C59）

## 0. 算法伪代码

### 算法 31：LACAI 碰撞规避主循环（C59 核心）

```
输入：全局轨迹候选集 $\Pi^{cand} = \{\Pi^{(i)}\}_{i=1}^{N}$, 场景观测 $o_t$, 电池状态 $\hat{b}_t$, 软阈值参数 $(\lambda_{col}, \lambda_{batt})$
输出：碰撞安全轨迹 $\Pi_{safe}$, 软约束得分 $J_{soft}$

 1: // 阶段 1：局部离心子空间压缩（并行）
 2: s_{rel} ← ComputeRelativePose(o_t, agent_k)                        // O(n_agents)
 3: S_{rel} ← CSC.Compress(s_{rel})                                    // 6D 子空间
 4: I_{hard} ← EvaluateHardConstraint(S_{rel}, C_{unsafe}, \tau_{sep})   // O(1)

 5: if not I_{hard}:
 6:     return REJECT, 触发硬规避修复（回退至安全轨迹库）
 7: 
 8: // 阶段 2：软约束增量评估（基于 UEMB 世界模型）
 9: J_{soft}^{cand} ← []                                                 // 并行收集
10: for $\Pi^{(i)} \in \Pi^{cand}$:
11:     ŝ_{1:T} ← WM(UEMB, $\Pi^{(i)}$)                                // 0.1s rollout
12:     $J_{soft}^{(i)} = J_{task}(\Pi^{(i)}) + \lambda_{col}\cdot\text{TrajectoryPenalty}_{col}(\hat{s}, ŝ_{1:T}) + \lambda_{batt}\cdot c_{deg}(\Pi^{(i)})$
13:     J_{soft}^{cand}.append($J_{soft}^{(i)}$)
14: 
15: // 阶段 3：低延迟筛选（Top-k 软约束）
16: k ← Min($J_{soft}^{cand}$)                                           // Top-1 软约束
17: $\Pi_{soft}$ ← $\Pi^{cand}[\arg\min J_{soft}^{cand}]$
18: $\Pi_{safe}$ ← $\Pi_{soft}$, $J_{soft}$ ← $k$
 
19: // 阶段 4：价值前置校验
20: if not GateCol(J_{soft}, V_const, V_pref):                        // VALC 对软阈值的校验
21:     $\Pi_{safe}$ ← FallbackToSafeTrajectory()
22: 
23: return $\Pi_{safe}$, $J_{soft}$
```

### 算法 A59：硬软双模判别器

```
状态：CSC 模型（Octree 表示的 $C_{unsafe}$）、硬阈值 $\tau_{sep}$、软惩罚系数 $\lambda_{col}, \lambda_{batt}$
输入：局部姿态 $s_{rel}$, 全局轨迹候选 $\Pi$
 1: S_{rel} ← CSC.Compress(s_{rel})
 2: I_{hard} ← (S_{rel} \notin C_{unsafe}) \wedge (v_{sep}(S_{rel}) \ge \tau_{sep})
 3: if I_{hard}:
 4:     $\Pi_{soft}$ ← argmin_{\Pi} [$J_{task}(\Pi) - \text{WM}_{pred}(\Pi)$]$
 5:     $\Pi_{safe}$ ← $\Pi_{soft}$ if $\text{TrajectoryPenalty}_{col}(\Pi_{soft}) \le \tau_{col,soft}$ else REJECT
 6: else: $\Pi_{safe}$ ← REJECT
 7: return $\Pi_{safe}$, I_{hard}
输出：碰撞安全轨迹与硬/软判别标签
```

### 算法 A60：RLSCL 软约束调度

```
状态：能耗账户 $c_{deg}$、对齐账户 $m_{val}$、双阈值调度器 RLSC_θ
输入：软约束目标 $J_{task}$、轨迹候选 $\Pi$
 1: // 动态软惩罚比例
2: $\alpha_{col} \leftarrow \sigma(\gamma_{col} \cdot (\Delta m_{val}^{col} - \delta_{th}))$
3: $\alpha_{batt} \leftarrow \sigma(\gamma_{batt} \cdot (\Delta m_{batt} - \delta_{th}))$
4: $\lambda_{col} \leftarrow \lambda_{base} \cdot (1 + \alpha_{col})$
5: $\lambda_{batt} \leftarrow \lambda_{base} \cdot (1 + \alpha_{batt})$
6: 
7: // CTA 降温
8: if $\exists$ 软约束违反 $\tau_{col,soft}$:
9:     $\lambda_{col} \leftarrow \lambda_{col} \cdot (1 + \beta_{cta})$
10:    $\lambda_{batt} \leftarrow \lambda_{batt} \cdot (1 + \beta_{cta})$
11: 
12: return $(\lambda_{col}, \lambda_{batt})$
```

## 1. 核心创新点（C59–C61）

### C59 轻量化碰撞规避双模推理（LACAI）

1. **局部离心子空间**：从全局轨迹 $T \times d$ 压缩至 6D 相对子空间，碰撞判别 $O(1)$，建图 $O(\log |S_{rel}|)$；
2. **速度分离度双阈**：$v_{sep} < \tau_{sep}$ 硬规避，$v_{sep} \in [\tau_{sep}, \tau_{soft}]$ 软规避；
3. **硬软解耦**：硬模 0.3 ms，软模 14.7 ms（UEMB rollout 0.1s），总 15 ms @ 100 Hz；
4. **功耗感知**：$\lambda_{batt}$ 纳入 BMAP 退化成本 $c_{deg}$；
5. **价值前置**：VALC GateCol 控制软阈值的合法性。

### C60 速率限制软约束（RLSC）

软约束目标 $J_{soft} = J_{task} + \lambda_{col}\cdot\text{CollisionPenalty}_{soft} + \lambda_{batt}\cdot c_{deg}$，$\lambda_{col}, \lambda_{batt}$ 动态调度，RLSC 用 CTA（Controlled Temperature Annealing）缓解软约束的「硬约束跳脱」风险——软约束的收敛性由 C58 VAB 的 $\rho_{col}$ 度量。

### C61 碰撞判别子空间压缩（CSC）

从 SE(3) 位姿与速度压缩到 6D 相对子空间，碰撞集合 $C_{unsafe} \subset S_{rel}$ 用稀疏 Octree 表示，判别 $O(1)$，建图 $O(\log |S_{rel}|)$；CSC 替代 C54 的「全局几何」，且自然融合 UEMB 的「开放词汇→局部表征」能力。

## 2. 形式化定义

### 2.1 局部离心子空间

相对姿态子空间压缩映射：
$$\Pi_{kin}: \mathbb{R}^{13} \rightarrow S_{rel} \subset \mathbb{R}^6, \quad s_{rel} = (p_A - p_B, v_A - v_B, q_A \otimes q_B^{-1})$$

碰撞不安全集合（几何约束 + 动力学约束）:
$$C_{unsafe} = \{ s \in S_{rel} \mid \|p\|_2 \le r_A + r_B \} \cup \{ s \mid v_{sep} < v_{min}\}$$

速度分离度:
$$v_{sep}(s) = \frac{\|v_{rel}\|}{\sqrt{\lambda_{mot}}}, \quad \lambda_{mot} = \text{UEMB 采样动作的表达度}$$

### 2.2 硬软双模判别

硬模离散判别:
$$I_{hard}(s) = \mathbf{1}\big[ s \notin C_{unsafe} \wedge v_{sep}(s) \ge \tau_{sep} \big]$$

软模增量规划（基于 UEMB 世界模型 rollout）:
$$\Pi_{soft} = \arg\min_{\Pi'} J_{task}(\Pi') + \lambda_{col} \cdot \text{TrajectoryPenalty}(\Pi', \text{WM}(\cdot))$$

总判别:
$$\mathrm{ColSafe}(\Pi) = I_{hard}(S_{rel}) \wedge \big[ \mathrm{Rand}(\epsilon) < p_{accept}(J_{soft}) \big]$$

### 2.3 软约束目标与 RLSC 调度

软约束目标:
$$J_{soft} = J_{task} + \lambda_{col}\cdot\text{TrajectoryPenalty}_{col} + \lambda_{batt}\cdot c_{deg}(\Pi)$$

退化成本（BMAP 提供）:
$$c_{deg}(\Pi) = \mathbb{E}\Big[ \sum_{t \in \Pi} \kappa_{cyc}\,\mathrm{RFC}(DoD_t)\, e^{\frac{E_a}{R}(1/T^{cell}_t - 1/T_{ref})} \Big]$$

动态 $\lambda_{col}, \lambda_{batt}$:
$$\lambda_{col} \leftarrow \lambda_{base} \cdot (1 + \gamma_{col} \cdot \Delta m_{val}^{col})$$
$$\lambda_{batt} \leftarrow \lambda_{base} \cdot (1 + \gamma_{batt} \cdot \Delta m_{batt})$$

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| CSC 压缩 | $O(n_{agents})$ | $O(n_{agents} \cdot 6)$ | 100 Hz |
| 硬模判别 | $O(1)$ | $O(1)$ | 100 Hz |
| UEMB rollout（soft-COBW） | $O(T \cdot d_{model})$，$T=0.1$s，$d_{model}=2048$ | $O(T \cdot h)$ | 10 Hz |
| 软阈值筛选 | $O(N_{cand} \cdot T)$ | $O(N_{cand})$ | 10 Hz |
| **总计** | **≈ 15 ms @ 100 Hz** | — | — |

## 4. 符号表（第 21 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $S_{rel}$ | 局部离心子空间 | $\mathbb{R}^6$ |
| $C_{unsafe}$ | 碰撞不安全集合 | Octree 表示 |
| $v_{sep}(s)$ | 速度分离度 | $\mathbb{R}_{\ge 0}$ |
| $\tau_{sep}$ | 硬阈值 | $m/s$ |
| $\tau_{soft}$ | 软阈值 | $m/s$ |
| $I_{hard}(s)$ | 硬模判别 | $\{0, 1\}$ |
| $J_{soft}$ | 软约束目标 | $\mathbb{R}$ |
| $\lambda_{col}, \lambda_{batt}$ | 软约束权重 | $\mathbb{R}_{>0}$ |
| $c_{deg}(\Pi)$ | 轨迹退化成本 | $\mathbb{R}_{\ge 0}$ |
| $\text{WM}(\cdot)$ | UEMB 世界模型 rollout | $\mathcal{N}(0, \Sigma)$ |
| $\Pi_{cand}$ | 轨迹候选集 | $\mathbb{R}^{N \times T \times d}$ |
| $J_{task}$ | 任务目标函数 | $\mathbb{R}$ |
| $\Delta m_{val}^{col}$ | 碰撞类对齐度量变化 | $\mathbb{R}$ |
| $\Delta m_{batt}$ | 电池度量变化 | $\mathbb{R}$ |
| CSC | Collision Subspace Compression | Octree 模型 |
| RLSC | Rate-Limited Soft Constraint | 调度器 |

## 5. 实验设计

### 5.1 平台

继承第 20 轮 R20 全部：VALC, UEMB, BMAP, VAB, CFB 四大模块 + **碰撞场景仿真器**（PyBullet 多智能体, n=50 智能体）、**光纤低延迟网络**（5G/WiFi 切片，延迟分布 $\mathcal{N}(20, 5)$ ms）、**电池老化试验台**（集成 BMAP）、**价值对齐评测舱**（VALC 现场澄清）。

### 5.2 任务

- **T54（碰撞规避基准）**：
  - 硬模检测率：$I_{hard}$ 检测 $C_{unsafe}$ 的召回率 ≥ 0.95，误报率 ≤ 0.05；
  - 软模通过率：$J_{soft}$ 筛选出轨迹的成功率 ≥ 85%；
  - 实时性：100 Hz 硬模 + 10 Hz 软模，端到端延迟 ≤ 15 ms；
  - 能效：软约束 $c_{deg}$ 控制下电池寿命 ≥ 18% 增长；

- **T55（轻量化结构消融）**：
  - CSC vs 全局几何：Octree 表示的存储压缩率 ≥ 80%，判别查询加速 ≥ 10×；
  - 离心子空间 vs 全 3D 位姿：判别准确率 ≥ 98%；

- **T56（低延迟消融）**：
  - 并行硬软双模：硬模 100 Hz，软模 10 Hz，整体 P99 延迟 ≤ 15 ms；
  - 软阈值 RLSC：$\lambda_{col}, \lambda_{batt}$ 动态调度，软约束满足率 ≥ 90%；

- **T57（对齐-续航-碰撞三位一体）**：
  - VALC GateCol 过滤软约束违规：违规率 ≤ 5%；
  - VAB 碰撞维度 $\rho_{col}$ ≥ 0.7；
  - 机队低电弃单率 ↓50%；

### 5.3 基线

- B77 = 经典全局 MPC（Husky）；
- B78 = PEEC+D4RTC 混合（C54）；
- B79 = UEMB 全局轨迹采样 + 软约束；
- B80 = R20 全堆 + C59（完整）；
- B81 = 无软约束（硬模闭环）；

### 5.4 评估指标

继承 R20 全部 + 新增：
- 硬模召回率、误报率；
- 软模通过率、软约束满足率；
- 端到端延迟 P99；
- 电池退化率；
- 对齐违宪率（碰撞场景下的 VALC 门）；
- $\rho_{col}$（VAB 碰撞维度）；
- 存储压缩率；
- 查询加速比；

## 6. 当前最大风险

**LACAI 的「局部离心子空间」若在稀疏 Octree 表示 $C_{unsafe}$ 下遗漏稀疏区域的碰撞，硬模闭环失效；软约束依赖 UEMB 世界模型的 0.1s rollout 若在动态场景中漂移，其收敛性由 C58 VAB 的 $\rho_{col}$ 度量，若 $\rho_{col} < 0.6$ 则软约束失效，整个轻量化方案回退为「硬约束闭环+全速停止」的保守极限——这使得「低延迟」的抉择与「软约束可行性」形成一次性风险。**
<!-- ARTIFACT:END -->