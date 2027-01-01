# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 4 轮（灵感词：仿真到现实迁移 / 创新点 / 小样本学习）

> 检索日期：2027-01-01。本轮承接 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE-VCDFC-D^4RTC，在其上叠加「可辨识域差分解、主动小样本探试辨识、不确定性门控混合部署」，合称 FSTAR。**不推翻 D^4RTC/VCDFC 层，仅叠加迁移适配层，并把适配模块纳入 HRT 调度的第四维预算**。

## 0. 一句话判断

**本轮聚焦：在 D^4RTC 的「数据-方案-调度」闭环之上，解决 sim 训练的 VLA/碰撞/力控模块落到真实机器人时的域差问题——把域差分解为低维可辨识参数与元学习残差两部分，用 K≤20 个主动设计的探试交互在约 30 秒内完成辨识，部署时以不确定性门控在「sim 先验」与「real 适配」之间凸混合，实现小样本、可验证安全的仿真到现实迁移。**

---

## 1. 思考过程（直觉 → 形式化）

### 1.1 直觉与动机：域差不分解，小样本就是无源之水

**直觉**：D^4RTC 层的三大模块（VLA/碰撞/力控）与 IASN/HRT 都默认「训练分布 ≈ 部署分布」。但 sim 到 real 存在三个域差：

1. **动力学域差**：D^4RTC 数据集把材料 $m$ 记为 5 个离散类别，真实材料的摩擦/阻尼/柔顺性是连续且未知的；
2. **视觉域差**：渲染图像与真实传感器图像的光照/纹理/噪声差异，直接污染 VLA 与 IASN 的输入；
3. **语义域差**：sim 中抽取的演示方案 DS 在真实接触条件下可能物理不成立（如 $f_{des}$ 需要重新标定）。

**关键观察**：小样本学习在 sim-to-real 上常失败，不是因为样本太少，而是因为**适配的自由度太多**——微调整个 VLA 需要百万级样本，而 20 个交互样本只够约束十几个自由度。必须先把域差压缩到与样本量匹配的低维子空间。

### 1.2 四个创新点（C1–C4）

- **C1 可辨识分解**：域差 = 「可辨识参数 $\xi \in \Xi \subset \mathbb{R}^p$（$p \le 16$）+ 不可辨识残差 $\delta_{res}$」，小样本只更新 $\xi$ 的后验与 LoRA 式残差适配器，主干全部冻结；
- **C2 主动探试**：小样本不是被动收集，而是主动设计 $K$ 个 D-最优（Fisher 行列式最大化、贪心次模）探试动作，且探试被约束在 PhaseDetect 判定的自由空间相位内执行，不干扰任务；
- **C3 不确定性门控**：维护 $\xi$ 的贝叶斯后验，部署动作 $a_t = \lambda_t \cdot a_t^{adapt} + (1-\lambda_t)\cdot a_t^{sim}$，$\lambda_t$ 随后验不确定性单调递减——不确定性高时自动退回 sim 先验；凸混合与 VCDFC 的 QP 投影复合保持 $\mathcal{C}_{safe}$；
- **C4 调度一体化**：适配/辨识模块作为 HRT 的第四维预算 $\alpha_{cal}$ 纳入调度；漂移检测触发「再探试」被调度到低风险相位执行。

### 1.3 三个子模块

1. **可辨识分解层（ID 分解）**：$\xi$ 覆盖质量/摩擦/阻尼/柔顺/延迟/光照 6 族参数，sim 中解析可微；
2. **元学习残差适配器（RA 适配）**：超网络 $g_\psi$ 以 $\hat\xi$ 与上下文嵌入 $z_t$ 为输入，输出低秩残差修正；meta-train 在 D^4RTC-TaskSuite 的域随机化任务分布上完成，第 3 轮的对抗增强样本恰好充当 meta 分布的尾部覆盖；
3. **门控部署层（GD 部署）**：EKF/集成后验 + 漂移检测 DriftGuard + 凸混合门控。

---

## 2. 形式化定义（叠加 D^4RTC 符号）

### 2.1 域差分解

真实系统：
$$\dot{x} = f_{sim}(x, u; \xi^*) + \delta_{res}(x, u), \quad \xi^* \in \Xi \subset \mathbb{R}^p,\ p \le 16$$

视觉观测：
$$I^{real} = h_{sim}(x; \xi_{vis}^*) + \epsilon_{vis}$$

适配后策略输出：
$$a_t = \pi_{sim}(s_t; \hat\xi) + g_\psi(z_t; W(\hat\xi)), \quad \text{rank}(W) \le r \ll d$$

### 2.2 小样本主动探试

- $\mathcal{D}_K = \{(u_k, y_k)\}_{k=1}^K$：$K$ 个探试交互（位姿/力/图像观测）
- D-最优探试选择：
$$u_k^* = \arg\max_{u \in \mathcal{U}_{exc}} \log\det\big(F_{k-1} + H_u^\top \Sigma_y^{-1} H_u\big) - \log\det(F_{k-1}),\quad H_u = \nabla_\xi f_{sim}$$
- 后验：EKF/集成滤波维护 $p(\xi \mid \mathcal{D}_K) \approx \mathcal{N}(\hat\xi, \Sigma_\xi)$
- 不确定性度量：$U_t = \mathrm{tr}(\Sigma_\xi \cdot \mathrm{diag}(w))$

### 2.3 门控混合与安全

$$\lambda_t = \sigma\big((\tau_U - U_t)/\kappa\big), \quad \tilde a_t = \lambda_t\, a_t^{adapt} + (1-\lambda_t)\, a_t^{sim},\quad \tau_t^{final} = \text{QP\_Project}(\tilde \tau_t, \mathcal{C}_{safe})$$

$\mathcal{C}_{safe}$ 凸（与 VCDFC 的 QP 投影一致），故凸混合保持安全，末次投影为幂等收缩不破坏。

### 2.4 HRT 第四维

$\text{State}_t = (c_t, l_t, r_t) \Rightarrow (c_t, l_t, r_t, d_t)$，$d_t$ 为漂移指数；$\pi^{HRT}$ 输出增加 $\alpha_{cal} \in [0,1]$，fallback 增加 `recal` 一档（降级为「sim 先验 + 请求再探试」）。

---

## 3. 算法步骤（层叠式，算法 11：FSTAR）

```
输入：D^4RTC 全栈（VLA/IASN/HRT/碰撞/力控），FSTAR 元训练产物 (g_ψ, r_ω, p(ξ))，
     探试预算 K_max=20，不确定性阈值 τ_U、τ_U^{init}，门控参数 (κ, τ_U)
输出：τ_t^{final}（接入 VCDFC 下游），(ξ̂_t, Σ_ξ,t)，(α_VLA, α_col, α_hc, α_cal)，λ_t

阶段 0 离线（云侧，一次性）：
  M1: 对 D^4RTC-TaskSuite 每任务采样 ξ ~ p(ξ) 域随机化，rollout 生成 meta 任务
  M2: 交替最小化 meta 损失，训练残差超网络 g_ψ 与辨识编码器 r_ω

阶段 1 会话启动（约 30 s，一次性）：
  S1: (ξ̂_0, Σ_ξ,0) ← r_ω(无动作观察)                  // 零样本热启动
  S2: for k = 1..K（K 由 HRT 在空闲相位分配）:
        u_k ← D-OptimalExcite(ξ̂_{k-1}, F_{k-1}, 自由空间约束)
        执行 u_k，记录 (y_k, f_k)；EKF 更新 (ξ̂_k, Σ_ξ,k)
        若 logdet 增益 < ε_g 则提前终止
  S3: 若 tr(Σ_ξ) > τ_U^{init} 且 K < K_max：返回 S2 追加探试

阶段 2 部署循环（每控制周期）：
  D1: State_t ← EstimateState(·) ⊕ d_t ← DriftGuard(力残差滑窗)
  D2: (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State_t)      // 四维预算
  D3: z_t ← r_ω^{enc}(I_t, Q_t, m_t^*, f̂_ext,t)
  D4: τ_t^{sim} ← D^4RTC 算法 10 输出                              // sim 先验
  D5: τ_t^{adapt} ← τ_t^{sim} + J^T·g_ψ(z_t; W(ξ̂))·s(α_cal)        // 残差修正
  D6: λ_t ← σ((τ_U − U_t)/κ)·s(α_cal)；τ̃_t ← λ·τ^{adapt} + (1−λ)·τ^{sim}
  D7: τ_t^{final} ← QP_Project_{τ,col}(τ̃_t, C_safe)
  D8: 在线 EKF 吸收每周期接触观测；DriftGuard 触发且 fallback=recal 时，
      将再探试（K'≤5）插入下一低风险相位队列
```

（完整伪代码与子算法 A4–A6 见产物区。）

---

## 4. 复杂度分析

| 模块 | 时间 | 空间 | 部署 |
|---|---|---|---|
| FSTAR 元训练 | O(N_task·K·C_rollout) | O(|ψ|+|ω|) | Cloud |
| 先验热启动 r_ω | O(d_z)，一次 | O(d_z) | Edge |
| 主动探试选择 | O(|U_exc|·p²)/步 | O(p²) | Edge |
| EKF 后验更新 | O(p²)，p≤16 | O(p²) | Edge |
| 残差适配器推理 | O(d_z·r)/周期 | O(d_z·r) | Edge |
| 门控与漂移检测 | O(W_drift) 滑窗 | O(W_drift) | Edge |
| D^4RTC/VCDFC 原有 | 不变 | 不变 | Edge |

每周期新增墙钟 O(d_z·r + p² + W_drift) 为常数级，且受 α_cal 进一步压缩，不破坏 HRT 截止。

---

## 5. 正确性论证（概要，详细见产物区）

- **命题 60（可辨识性）**：D-最优探试满足持续激励（PE）⇒ Fisher 信息 $F_K \succ 0$；残差有界时 $\|\hat\xi - \xi^*\|$ 一致有界且随 K 以 O(1/√K) 收敛。
- **命题 61（信息效率）**：logdet 信息增益关于已选集合单调次模，贪心序列给出 $(1-1/e)$-近似最优的 $K$ 步后验熵下降。
- **命题 62（门控安全）**：$\tau^{sim}, \tau^{adapt} \in \mathcal{C}_{safe}$（凸）⇒ 混合动作 ∈ $\mathcal{C}_{safe}$；$\lambda_t$ 对 $U_t$ 严格单调递减 ⇒ 不确定时退回 sim 先验。
- **命题 63（小样本泛化）**：$R_K \le R_{meta} + \tilde O(\sqrt{\mathcal{C}(\Theta)/(n_{task}K)}) + 2\rho R_{max}$——风险支配项是 meta 质量与分布失配 ρ，而非 K 本身。
- **命题 64（漂移再适配活性）**：DriftGuard 用 SPRT 保证误报 ≤ α_s，漏报时在有限平均步数内触发再探试。

---

## 6. 风险表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| 模型偏差（Ξ 不含真实域差主成分） | 结构假设失当 | 残差适配器兜底 + 残差能量监测触发结构审计 |
| 探试干扰任务 | 探试相位误判 | 探试仅限自由空间相位 + 能量/幅值上界 |
| 后验过度自信 | 集成坍缩 | 深度集成 + 协方差膨胀 + ECE 校准 |
| 元训练分布偏移 | p(ξ) 与真实失配 | 域随机化加宽 + 对抗增强样本入 meta 分布 |
| HRT 四维调度失稳 | α_cal 挤占关键预算 | α_cal 仅在低风险相位非零 + 预留池 |

---

## 7. 当前最大风险

**模型偏差风险：若真实域差的主成分不在「可辨识参数 Ξ + 低秩残差」的结构假设之内，小样本辨识会把证据错误归因到 ξ 上并产生过度自信的后验，使不确定性门控系统性失效——它以「高置信度的错误适配」而非随机误差的形式出现，必须在残差能量监测与结构审计上建立可证伪的失效检测闭环。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 4 轮设计产物（FSTAR 小样本主动残差适配的仿真-现实迁移层，承接 D^4RTC）

## 0. 算法伪代码

### 算法 11：FSTAR 部署主循环

```
输入：D^4RTC 全栈（VLA_θ, IASN_ψ, HRT, CollisionCheck, HybridCtrl），
     FSTAR 元训练产物（辨识编码器 r_ω, 残差超网络 g_ψ, 先验 p(ξ)），
     探试预算 K_max=20，阈值 τ_U^{init}、(τ_U, κ)，漂移窗长 W_drift，安全集 C_safe

输出：τ_t^{final}, (ξ̂_t, Σ_ξ,t), (α_VLA, α_col, α_hc, α_cal), λ_t, drift_flag

// ── 阶段 1：会话启动（一次性，预算由 HRT 在空闲相位给出）──
 1: (ξ̂_0, Σ_ξ,0) ← r_ω(I_{0:w}, f̂_{ext,0:w})            // 零样本热启动
 2: F_0 ← Σ_ξ,0^{-1}
 3: for k = 1 to K do                                     // K ≤ K_max，由 HRT 分配
 4:     phase ← PhaseDetect(DS_t, f̂_ext,t, T_ee^{des})
 5:     if phase ≠ free-space then continue               // 探试仅在自由空间
 6:     u_k ← D-OptimalExcite(ξ̂_{k-1}, F_{k-1}, C_exc)    // 算法 A5
 7:     执行 u_k；记录 y_k = (Δq, ΔT_ee, f_ext)
 8:     (ξ̂_k, Σ_ξ,k, F_k) ← EKFUpdate(ξ̂_{k-1}, Σ_ξ,k-1, u_k, y_k; f_sim, H_k)
 9:     if logdet(F_k) − logdet(F_{k-1}) < ε_g then break // 信息增益饱和
10: if tr(Σ_ξ,K) > τ_U^{init} and K < K_max then goto 3    // 追加探试

// ── 阶段 2：部署主循环（每控制周期）──
11: State_t ← EstimateState(q_t, O_env, O_dyn, m_t^*, ·)
12: d_t ← DriftGuard({r_{t-l}}_{l=0}^{W})                  // 算法 A6，力残差滑窗
13: (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State_t ⊕ d_t)   // 四维预算
14: z_t ← r_ω^{enc}(I_t, Q_t, m_t^*, f̂_ext,t, T̂_ee,t)
15: τ_t^{sim} ← D4RTC_Cycle(I_t, Q_t, q_t, T_ee,t, f̂_ext,t; α_VLA, α_col, α_hc)
                                                           // 算法 10 输出 = sim 先验
16: Δa ← g_ψ(z_t; W(ξ̂_t)) · s(α_cal)                       // 低秩残差，幅值受调度
17: τ_t^{adapt} ← τ_t^{sim} + J^T(T̂_ee,t) · Proj_task(Δa)
18: U_t ← tr(Σ_ξ,t · diag(w))
19: λ_t ← σ((τ_U − U_t)/κ) · s(α_cal)
20: τ̃_t ← λ_t·τ_t^{adapt} + (1−λ_t)·τ_t^{sim}
21: τ_t^{final} ← QP_Project_{τ,col}(τ̃_t, C_safe, h_col)
22: 在线 EKF：若本周期有接触观测 (u_t, y_t)，EKFUpdate 吸收（零动作成本）
23: if drift_flag and fallback == recal then
24:     将再探试（阶段 1 的 S2，K' ≤ 5）插入下一低风险相位队列
25: return τ_t^{final}, (ξ̂_t, Σ_ξ,t), (α_VLA, α_col, α_hc, α_cal), λ_t, drift_flag
```

### 算法 A4：FSTAR-MetaTrain（云侧离线）

```
输入：D^4RTC-TaskSuite（10k demo + 10k 对抗），域随机化分布 p(ξ)，
     任务数 N_task=2000，支持集大小 K=5，集成大小 E=5
输出：g_ψ*, r_ω*, 协方差校准系数 c_σ

 1: for task = 1 to N_task do
 2:     ξ* ~ p(ξ)；用 f_sim(·; ξ*) rollout 生成 meta 任务 T(ξ*)
 3:     支持集 D_K ← 在 sim 内用 A5 采 K 步（教师信号为真实 ξ*）
 4: end for
 5: repeat
 6:     采样 meta 批 B；对每个 T(ξ*)：
 7:         (ξ̂_0, Σ_0) ← r_ω(D_K^{obs})
 8:         for k in 1..K: 可微 EKFUpdate((u_k, y_k))
 9:         L_post ← ‖π_sim(·; ξ̂_K) + g_ψ(z; W(ξ̂_K)) − a*‖²
10:     反传：ψ ← ψ − η∇_ψ L_meta；ω ← ω − η∇_ω(L_id + λ_c·L_calib)
11:     Reptile 交替：θ_s ← θ_s + ε(θ_s^{task} − θ_s)，对 E 个集成成员
12: until 验证集适配损失收敛
13: return g_ψ*, r_ω*, c_σ（按验证集 U_t 分位数校准，保证 ECE < 0.1）
```

### 算法 A5：D-OptimalExcite（主动探试）

```
输入：当前 (ξ̂, F)，探试动作库 U_exc，幅值上界 A_max
输出：u*

 1: C ← {}
 2: for u ∈ U_exc do
 3:     if Energy(u) > A_max or 与任务相位冲突 then skip
 4:     H_u ← ∇_ξ f_sim(x, u; ξ̂)                         // 自动微分
 5:     g_u ← log det(F + H_u^T Σ_y^{-1} H_u) − log det(F)
 6:     C ← C ∪ {(g_u, u)}
 7: u* ← argmax_C g_u                                      // 贪心 D-最优
 8: return u*
```

**U_exc 的构造**：任务空间 8 方向小幅力阶跃（0.5–2 N，200 ms）+ 慢速正弦扫掠 + 夹爪刚度开合测试；全部限幅限速，仅限自由空间相位。

### 算法 A6：DriftGuard（漂移检测与再适配触发）

```
输入：力残差滑窗 {r_l = f_ext,l − f̂_sim,l}，误报率 α_s，检出率 1−β_s
输出：drift_flag, d_t

 1: d_t ← w_1·‖r̄‖ + w_2·‖Cov(r) − Cov(r)_ref‖_F + w_3·ECE_t   // 漂移指数
 2: SPRT：Λ_t ← Π p(r_l | H1)/p(r_l | H0)，累积对数似然比
 3: if log Λ_t > log((1−β_s)/α_s) then drift_flag ← True      // Wald 上界
 4: if log Λ_t < log(β_s/(1−α_s)) then 重置滑窗
 5: return drift_flag, d_t
```

---

## 1. 可辨识参数子空间 Ξ 规格

| 参数族 | 符号 | 维度 | 范围 | 影响通路 |
|---|---|---|---|---|
| 连杆/负载质量 | ξ_m | 4 | ±50% | 动力学 f_sim、力控前馈 |
| 关节摩擦（黏性/库仑） | ξ_f | 2 | ±100% | 动力学、力残差 |
| 接触柔顺/阻尼 | ξ_c | 2 | ±80% | 力控 K_f、f_des |
| 传动间隙/延迟 | ξ_d | 2 | 0–15 ms | 控制相位补偿 |
| 视觉光照/色偏 | ξ_v | 3 | 连续 | VLA/IASN 图像归一化 |
| 传感器噪声标度 | ξ_n | 1 | 0.5–3× | Σ_y、门控尺度 |
| **合计** | ξ | **p=16**（可配置） | — | — |

## 2. 元训练损失与协议

$$\mathcal{L}_{meta} = \mathbb{E}_{T(\xi^*) \sim p(\xi)} \mathbb{E}_{\mathcal{D}_K} \big[ \mathcal{L}_{post}(g_\psi, r_\omega; K) + \lambda_{cal}\, \mathcal{L}_{calib} \big]$$

- Reptile 交替式更新（对实时更友好的隐式适配，不做内环梯度）；
- 集成 E=5 个辨识器估计协方差，防止单模型后验坍缩；
- meta 分布必须纳入第 3 轮的对抗增强样本（AdversarialAug 输出），保证尾部覆盖；
- 验证集上校准 c_σ，使 U_t 的经验 ECE < 0.1（门控可信的前提）。

## 3. 与 HRT 的整合（四维预算）

- $\pi^{HRT}$：MLP 输入 4 维 $(c_t, l_t, r_t, d_t)$ → 输出 $(\alpha_{VLA}, \alpha_{col}, \alpha_{hc}, \alpha_{cal})$，softmax 归一；
- fallback 枚举扩展为 {none, soft, hard, **recal**}：recal = 「冻结残差适配（λ←0）+ sim 先验 + 排队再探试」；
- 调度约束：$\alpha_{cal}$ 仅在 PhaseDetect ∈ {free-space, low-risk transition} 相位非零；探试动作进入相位队列，不抢占力控环；
- 资源预留池：探试/辨识墙钟 ≤ 30 s/会话，超时自动放弃并维持 sim 先验（安全侧失效）。

## 4. 门控与安全细节

- $\lambda_t = \sigma((\tau_U - U_t)/\kappa) \cdot s(\alpha_{cal})$：对 $U_t$ 严格单调递减，对调度缩放连续；
- $\tau^{sim} \in \mathcal{C}_{safe}$：由域随机化训练 + 算法 10 的 QP 投影保证；
- $\tau^{adapt}$：$\Delta a$ 经 Proj_task 限幅（‖Δa‖∞ ≤ Δ_max）后叠加，最终再次 QP 投影（幂等收缩）；
- 凸性论证：$\mathcal{C}_{safe}$ 凸 ⇒ 凸组合 ∈ $\mathcal{C}_{safe}$；两次投影复合仍是到 $\mathcal{C}_{safe}$ 的投影。

## 5. 符号表（新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\xi, \Xi$ | 可辨识参数及其子空间 | $\mathbb{R}^{16}$（配置化） |
| $\delta_{res}$ | 不可辨识动力学残差 | 有界函数 |
| $g_\psi$ | 残差超网络（LoRA 式） | 参数 ψ |
| $W(\hat\xi)$ | 由 ξ̂ 生成的低秩权重 | rank ≤ r |
| $r_\omega$ | 辨识/上下文编码器 | 参数 ω |
| $z_t$ | 上下文嵌入 | $\mathbb{R}^{d_z}$ |
| $\mathcal{D}_K$ | K 步探试交互集 | K ≤ 20 |
| $F_K$ | Fisher 信息矩阵 | $\mathbb{S}_{++}^{p}$ |
| $U_t$ | 后验不确定性 | $\mathbb{R}_+$ |
| $\lambda_t$ | 门控混合系数 | [0,1] |
| $\alpha_{cal}$ | 适配预算（HRT 第 4 维） | [0,1] |
| $d_t$ | 漂移指数 | $\mathbb{R}_+$ |
| $\tau_{drift}$ | SPRT 漂移阈值 | Wald 边界 |
| $s(\cdot)$ | 调度缩放函数 | [0,1] |

## 6. 复杂度分析（含每周期延迟预算）

| 模块 | 时间 | 空间 | 部署 |
|---|---|---|---|
| FSTAR-MetaTrain | O(N_task·K·C_rollout) | O(|ψ|+|ω|) | Cloud |
| D-OptimalExcite | O(|U_exc|·p²)/步，p≤16 | O(p²) | Edge |
| EKF 后验更新 | O(p²) | O(p²) | Edge |
| 残差适配器推理 | O(d_z·r)/周期 | O(d_z·r) | Edge |
| DriftGuard | O(W_drift)，W=64 | O(W_drift) | Edge |
| HRT（4 维） | O(d_hrt)，常数 | O(d_hrt) | Edge |

**每周期新增延迟预算（100 Hz 决策环，10 ms 截止）**：DriftGuard 0.1 ms + HRT 0.05 ms + z_t 编码 0.6 ms + g_ψ 0.3 ms + 门控/EKF < 0.1 ms ≈ **1.15 ms < 12% 截止**，剩余留给 D^4RTC 主流程；α_cal 可进一步压缩至 0。

## 7. 实验设计

**平台**：Isaac Lab / MuJoCo 双后端仿真；7-DoF 臂 + 平行夹爪 + 六维 F/T + RGB-D 真机。任务取 D^4RTC-TaskSuite 5×5×3 网格 × 12 种连续材料参数（超出数据集 5 类离散标签，专测域差）。

**K-shot 曲线**：K ∈ {0（零样本热启动）, 5, 10, 20}；适配墙钟记录至收敛。

**基线**：
- B0 无适配（纯 D^4RTC 部署）
- B1 全量微调（上界对照，记录所需样本量）
- B2 被动小样本（同 K，随机收集，无主动探试）
- B3 仅残差适配（无 Ξ 分解）
- B4 仅 ξ 辨识（无残差适配器）
- B5 FSTAR（完整）

**指标**：任务成功率、力跟踪 RMSE、适配墙钟、探试时间/能量、安全违规次数、不确定性校准 ECE、24 h 连续运行漂移曲线（适配保持性）。

**消融**：C1（去 Ξ 分解）、C2（去主动探试）、C3（去门控）、C4（去 HRT 整合）逐项关闭。

**预注册假设**：
- H1：K=10 时 B5 成功率 ≥ B2 + 15 pt；
- H2：会话内探试总时间 ≤ 30 s；
- H3：部署期 ECE < 0.1；
- H4：全程安全违规 = 0（凸混合 + 双重投影的验证目标）；
- H5：K=20 相比 B1 达到 ≥95% 的成功率，但样本量低 3 个数量级。

## 8. 正确性论证（命题 60–64）

**命题 60（可辨识性与一致性）**：若探试序列满足持续激励：存在 α_PE > 0 与窗口 T_PE，使任意窗口内 $\sum_k H_k^\top \Sigma_y^{-1} H_k \succ \alpha_{PE} I$，则 Fisher 信息 $F_K \succ 0$，EKF 误差协方差一致有界；在 $\|\delta_{res}\| \le \epsilon_r$ 下，$\|\hat\xi - \xi^*\| \le c\,\epsilon_r$ 且可辨识子空间内以 O(1/√K) 收敛。D-最优贪心天然倾向满足 PE（它最大化 $\log\det F$ 的增量）。

**命题 61（D-最优信息效率）**：$G(S) = \log\det(F_0 + \sum_{u \in S} H_u^\top \Sigma_y^{-1} H_u)$ 在 PSD 锥上关于 S 单调且次模（logdet 次模性），贪心给出 $G(S_{greedy}) \ge (1 - 1/e)\max_{|S|=K} G(S)$。推论：$K$ 步后验熵下降 ≥ $(1-1/e)$·被动采样的最优值，即同等 K 下信息量被主动放大。

**命题 62（门控混合安全性）**：$\tau^{sim} \in \mathcal{C}_{safe}$ 由算法 10 的 QP 投影保证；$\tau^{adapt}$ 经限幅与投影后 ∈ $\mathcal{C}_{safe}$；$\mathcal{C}_{safe}$ 凸 ⇒ 凸组合 ∈ $\mathcal{C}_{safe}$，末次投影幂等。$\lambda_t$ 对 $U_t$ 严格单调递减 ⇒ $U_t \to \infty$ 时 $\lambda_t \to 0$（退回 sim 先验），构成「不确定性越大越保守」的单向安全阀。

**命题 63（小样本泛化界）**：设 meta 分布与真实分布 TV 距离 ≤ ρ、损失 Lipschitz 常数 L，则 K-shot 适配后 $R_K \le R_{meta} + \tilde O\big(L\sqrt{\mathcal{C}(\Theta)/(n_{task} K)}\big) + 2\rho R_{max}$，其中 $\mathcal{C}(\Theta)$ 为 Reptile 更新的梯度范数复杂度。**解读**：小样本风险的支配项是 meta 训练质量与分布失配 ρ，而不是 K——这正是 C1「压自由度」与 C4「对抗样本入 meta 分布」的理论依据。

**命题 64（漂移再适配活性）**：DriftGuard 的 SPRT 在 H0 下误报率 ≤ α_s、H1 下检出率 ≥ 1−β_s（Wald 近似），H1 成立时平均触发步数 $ARL \le \log((1-\beta_s)/\alpha_s)/KL(p_1\|p_0)$；触发后 recal 动作由 HRT 排入下一低风险相位，等待时间由相位到达率界定，故「漂移 → 再适配」的闭环响应时间有界。

## 9. 风险表（含监控指标）

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| 模型偏差 | 残差能量不随适配下降 | 残差能量曲线斜率 | 触发结构审计：扩 Ξ 维度或换残差结构 |
| 探试干扰任务 | 自由空间误判 | 探试期接触事件计数 | 限幅限速 + 立即中止回退 |
| 后验过度自信 | 集成成员一致性过高 | 集成分歧度、ECE | 协方差膨胀 + 重置集成 |
| 元训练分布偏移 | 热启动偏差大 | ξ̂_0 与事后 ξ̂_K 距离 | 加宽域随机化 + 对抗样本入 meta |
| HRT 调度失稳 | α_cal 饥饿关键模块 | 截止超期率 | α_cal 相位门控 + 预留池 |

## 10. 当前最大风险

**模型偏差风险：若真实域差的主成分不在「可辨识参数 Ξ + 低秩残差」的结构假设之内，小样本辨识会把证据错误归因到 ξ 上并产生过度自信的后验，使不确定性门控以「高置信度的错误适配」方式系统性失效——本方案以残差能量斜率作为可证伪的失效信号，并保留结构审计与回退到 sim 先验的闭环，但该假设本身无法在部署前被完全验证。**
<!-- ARTIFACT:END -->