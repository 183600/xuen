# 灵感循环 · 第 4 轮（新算法设计；灵感词：容错控制 / 多模态融合 / 谐波减速器）

> 检索日期：2026-12-29。本轮承接第 3 轮 LD-ROS-EMBC（基于通信延迟的 ROS 2 延迟感知块级控制器），在既有的延迟-水位线框架之上，引入 **容错控制（Controllable Fault Tolerance，CFT）** 机制以主动检测/隔离/恢复故障、引入 **多模态融合（Multimodal Fusion，MMF）** 以异质传感器协同感知、并借鉴 **谐波减速器**（Harmonic Drive，HD）的零背隙、高精度、平滑连续的物理特性，重新参数化控制律为谐波连续控制，提出 **HD-CFT-MMF-ROS**（Harmonic-Drive Controllable Fault Tolerance Multimodal Fusion ROS 2 Controller）。核心转变：在已有的延迟感知块管理之上，增设故障感知-感知融合回路、以谐波连续控制替代离散增益、以及以容错重配置保障任务在故障/高延迟下的 graceful degradation。

## 1. 直觉与动机

### 直觉

LD-ROS-EMBC 第 3 轮把任务切分为带时间戳的块、通过水位线重排实现正确的块边界、并以延迟自适应块长平衡通信开销与反应性。然而，真实机器人运行中还面临三个未被显式解决的挑战：

1. **故障不被显式建模**：当传感器失效、执行器卡顿或材料库中关键部件不可用时，现有方案多为“假设无故障”并在遇到异常时硬崩溃或死循环重试，未利用系统冗余进行主动恢复。
2. **单模态感知局限**：现有方案主要依赖视觉/力控传感器，当单一模态受噪声、遮挡或延迟影响时，状态估计误差放大，进而通过块验证失败或材料选型次优连锁影响整个任务链。
3. **离散控制增益带来的“背隙”**：传统 PID/增益控制在关节空间引入有效背隙，使得细腻的力交互任务（如易碎品抓取、精密组装）在高延迟下难以收敛；谐波减速器以零背隙、大减比、平滑转动著称，其数学特性（谐波基函数展平）可启发控制律的连续重参数化。

**核心洞察**：把「故障」当作可检测、可隔离、可条件化的状态量，通过多模态冗余维持状态估计的连续性；把「控制增益」当作谐波基函数展开而非固定数值，在延迟与冗余之间寻找平滑过渡；两者共同保证任务在故障/高延迟下的 graceful degradation 而非硬失败。

### 动机

- **容错控制（CFT）故障状态机**：每个块 `c_k` 维护故障向量 `φ_k ∈ {0,1}^M`（M 为原子故障类型：传感器失效、执行器卡顿、材料耗尽等）。检测规则基于 multimodal consistency check（跨模态一致性检测），隔离规则基于材料/子块的冗余覆盖度。恢复策略不再是“重来”，而是“绕过去”——在故障向量约束下重新选材、调整块长、触发次优但可行的子行为。乘子 `λ_cft` 通过 Robbins–Monro 根据故障发生率自适应调整 CFT 边际权重。

- **多模态融合（MMF）异质传感器融合**：融合视觉（相机/深度）、力/扭矩、惯性/关节编码、以及可选的音频/纹理传感器。融合网络输出不仅是状态估计 `ŝ`，更输出协方差矩阵 `Σ_s` 与模态可信权重 `ω_m`。融合代价建模为 `C_fusion = Σ_m ω_m · D_KL(N(ŝ_m||ŝ_ref) || Σ_m)`，其中 `ω_m` 随模态可靠性自适应调整。模态不可用时不置换为零输出，而是置换为“高不确定性占位符”，通过 CFT 的故障向量协同标记并触发恢复流程。

- **谐波减速器启发的连续控制（HDIC）**：谐波减速器的物理特性可归纳为三点：① 零背隙——控制指令与执行器位置之间无死区，可映射为控制律的 C¹ 连续性；② 大减比——单级大幅降低高频运动噪声，可映射为控制参数的频域降噪；③ 平滑转动——谐波摆动可通过谐波级数展开数学描述，可映射为控制律的谐波基函数展开。在此启发下，控制律不再是 `u = K·e`（离散增益），而是 `u(t) = Σ_{n=1}^N a_n · sin(n·ω·t + φ_n)`（谐波连续控制），其中系数 `a_n, φ_n` 通过在线辨识递增，实现平滑无背隙的位置/力追踪。谐比比 `ρ_hd = N / (1 + L̂ / L_ref)` 衡量控制平滑度与延迟容忍度的综合比率。

- **三者协同**：MMF 的不确定性输出 `Σ_s` 直接输入 CFT 的故障检测阈值；CFT 的故障向量 `φ_k` 约束 MMF 的模态权重重调以及 HDIC 的谐波次数 `N`；HDIC 的谐波控制输出作为块内策略的参考轨迹，其平滑性提升块验证通过率。三者共同作用下，系统不再是“故障-重试”的二元模式，而是“故障-感知-平滑恢复”的渐进模式。

## 2. 形式化定义

### 定义 1（带故障标记的多模态带时间戳消息）

节点 `i` 发出的消息 `e = ⟨σ, s, seq, τ_s, τ_r, payload, m_set⟩`，其中 `σ∈Σ` 为事件类型，`s` 为源状态/来源，`seq` 为序号，`τ_s` 为源时钟时间戳，`τ_r` 为接收时钟时间戳，`m_set ⊆ 𝒩` 为随消息携带的模态集合（如 `{vision, force, proprio}`）。通信延迟 `ℓ = τ_r - τ_s ≥ 0`，抖动为其方差；时钟偏差满足 `|o_i - o_j| ≤ δ`，故校正后的延迟上界 `ℓ_max = Q_ℓ(1-ε) + 2δ`。在线延迟估计器维护分主题滑窗直方图，输出 `L̂ = Q̂_ℓ(0.95)` 与上界 `L̂_max`。模态集合随故障向量更新：`m_set ← m_set \ {m | φ_k[m] = 1}`。

### 定义 2（定时事件自动机与水位线，承袭定义 2）

符号与LD-ROS-EMBC保持一致，水位线 `W(t) = t - (L̂_max + δ)` 保证源时间顺序出队。在定时事件自动机接收端，每个事件 `e` 同时携带模态集合 `m_set`，水位线推进后同时广播模态可信度更新。

块 `c_k` 结构扩展：

`c_k = ⟨epoch, s_k^{start}, s_k^{end}, V_k, D_k, H_k, M_k, G_k, φ_k, ω_k⟩`

其中 `φ_k` 为块级故障向量，`ω_k` 为模态融合权重集合。

块提交条件扩展：

`commit(c_k) ⇔ [τ_s(end event) ≥ W^{-1} 已过水位线] ∧ G_k(s) = 1 ∧ 无冲突迟到事件 ∧ φ_k ✓ CFT-check`，其中 `φ_k ✓ CFT-check` 表示故障向量通过容错检测（见定义 4）。

### 定义 3（延迟自适应块长，承袭定义 3）

符号 `H`, `L` 保持不变。在定义 3 的基础上，新增谐波次数 `N` 与延迟的关联：

`H*(L, N) = sqrt(α(1+L)/β) · (1 - ε_hd · tanh(N · ρ_hd(L)))`

其中 `ε_hd ∈ (0,1)` 为谐波截断系数，`ρ_hd(L) = ρ_0 · (1 + L/L_ref)` 为延迟依赖的谐波增益系数。对 `N` 求导：`∂H*/∂N ≤ 0`，即延迟增大会自动增大谐波次数 `N` 以换取鲁棒性，低延迟下 `N` 趋近于最小值以提高响应。

块 deadline 满足 `D_k ≥ H_k + L̂_obs + L̂_cmd + slack_safe`；若 `H_k + L̂_obs + L̂_cmd > D_k^{max}`，进入降级模式（保守块 + WAIT/HOLD 守卫）。高延迟使 `H*` 增大（减少往返次数），但风险/焦虑人像通过上限截断，防止开环过久；同时 `N` 自动增大以维持控制鲁棒性。

### 定义 4（多模态融合与容错检测）

融合网络 `ℱ : (𝒳_1, …, 𝒳_M) → (ŝ, Σ_s, ω)`，输入为 `M` 模态特征序列，输出为状态估计 `ŝ`、协方差 `Σ_s` 以及模态权重 `ω = [ω_1, …, ω_M]^T`。

模态可信度 `ω_m = softmax( -β · (D_m + γ · φ_k[m]) )`，其中 `D_m` 为模态 `m` 的一致性残差（跨模态互相关评分），`φ_k[m] ∈ {0,1}` 为故障标记（1 表示模态 `m` 在块 `k` 已标记为失效）。故障检测谓词：

`CFT-check(φ_k) ⇔ ∃ m · φ_k[m] = 1 ∧ ω_m < θ_fault`，即当有模态被标记为失效且其融合权重低于阈值 `θ_fault` 时触发 CFT 恢复流程。

### 定义 5（谐波连续控制律）

控制律 `u : [0, T] → ℝ^d` 不再为定点增益，而是谐波基函数展开：

`u(t) = Σ_{n=1}^N a_n · sin(n · ω_0 · t + φ_n)`

其中 `ω_0 = 2π / T` 为基频，`N` 为谐波次数（可在线调整），`a_n ∈ ℝ^d` 为幅度系数向量，`φ_n ∈ ℝ^d` 为相位系数向量。系数通过最小二乘在线辨识递增：

`[a_n; φ_n]_{t+Δt} = [a_n; φ_n]_t + μ · J^+ · (u_desired - u(t))`

其中 `J` 为雅可比矩阵，`J^+` 为 Moore-Penrose 伪逆。谐比 `ρ_hd = N / (1 + L̂ / L_ref)` 衡量控制平滑度与延迟容忍度的综合比率。

控制律的平滑性质子：`u(t)` 为 `C¹` 函数（一次可导），即零背隙性质在连续域得到数学对应；频域中，`N` 越大，控制信号的频带宽度越宽，但通过 `ρ_hd` 与 `L̂` 的正相关调节，始终保证在当前延迟下有效带宽 ≤ 延迟容忍带宽。

### 定义 6（容错材料重配置）

块 `c_k` 在状态 `s` 选材时，不再仅考虑 FTO 与边际，还需考虑故障向量 `φ_k` 的覆盖约束：

`m_k^*(s,L) = argmin_{m∈M_k, fto(m)=1} [ e(m) + λ_u u(m)(1 - margin(m,s) + 0.5L) + λ_σ(σ(m,m_{k-1}) + L·1[m≠m_{k-1}]) + λ_cft · ||φ_k ⊙ ψ(m)||_1 ]`

s.t. `margin(m,s) ≥ margin_req(p,L)`，且 `[σ(m,m_{k-1}) + τ_cfg(m)]·(1+L) ≤ D_k - t_now`。`ψ(m) ∈ {0,1}^M` 为材料 `m` 受影响的故障原子集合；`λ_cft` 为容错重配置代价系数。若材料 `m` 受故障 `φ_k` 限制（`ψ(m) ∩ φ_k ≠ ∅`），则在同等其他条件下成本被抬高，自然倾向于选用未受限的冗余材料。

### 定义 7（HD-ROS 2 图与 QoS/Action/Lifecycle 契约，扩展自定义 5）

系统图 `𝒢_HD = ⟨N, T, A, Q, M⟩` 在现有节点集合 `N` 上新增：

- **节点 `/mmf_fuser`**（多模态融合器）：订阅 `/perception` (camera)、`/force_torque`、`/joint_states` 与 `/audio`（如有），输出 fused state `ŝ`、协方差 `Σ_s` 与模态权重 `ω`；均使用独立 callback group，避免单一回调阻塞。
- **节点 `/cft_guard`**（容错看门狗）：维护全局故障向量 `Φ` 与每块故障向量 `φ_k`；当 `CFT-check(φ_k)` 触发时，不执行硬崩溃，而是发起 `reconfigure_material` service call 并调整 `N`（谐波次数）与 `H`（块长）；在 watchdog 超时前强制 `HOLD` 而非 `EMERGENCY_STOP`，保持最小限度的运动以保持平衡。

Topic/QoS 扩展：
- `/chunk_events` 新增字段 `fault_vector` 与 `modal_weights`，用于跨节点携带块级故障状态与模态权重；
- `/perception`  QoS 保持 `BEST_EFFORT`，但新增 `dependency_mask` 表示依赖的模态集合；
- `/ctrl_cmd` 使用谐波驱动的 `trajectory_msgs/msg/HarmonicTrajectory`（自定义消息），携带系数 `[a_n, φ_n, N]`。

### 定义 8（跨轮泛化与域随机化的延迟-故障-谐波三元组）

训练时同时随机化三个维度的组合：延迟档位 `L_feat`、故障场景 `F_scenario`（无故障、单传感器失效、双传感器失效、执行器卡顿）以及谐波参数 `N` 范围。域随机化正则项：

`ℒ_gen = ℒ_task + λ_inv · MMD(φ(·|L_1, F_1, N_1), φ(·|L_2, F_2, N_2)) + λ_cft · E[||φ_k||_1] + λ_hd · |N - N_target|`

跨三元组泛化误差界：

`ε_gen ≤ 2ℛ + O(L_φ · Δ_i + L_π · W_1(P_L^{train}, P_L^{test}) + L_cft · W_1(P_F^{train}, P_F^{test}) + L_hd · |N_train - N_test|) + O(√(log|ℂ|/N))`

其中最后一项量化训练/部署三元组漂移；域随机化扩大覆盖以压缩最坏 `W_1`。

### 定义 9（延迟-故障-谐波可行交互决策）

`ASK` 仅当 `L̂_cmd + L_human^{p95} + L̂_obs ≤ D_k - t_now ∧ ω_valid ≥ θ_ask` 时进入候选，其中 `ω_valid = min_m ω_m` 为最弱模态的融合权重；`ACT` 要求当前观测年龄 `age ≤ max(0.25, L̂)` 且 `ρ_hd ≥ ρ_min`（谐波比率达标），且存在可行材料 `m` 使得 `ψ(m) ∩ φ_k = ∅`（材料不受故障限制）。若 `age > stale_thresh` 或 `CFT-check(φ_k)` 触发，安全守卫将候选降级为 `WAIT/HOLD`；若人像 `anxious/excited`，降低 `ASK` 成本但不变更 deadline 可行性硬约束。

## 3. 算法步骤（HD-CFT-MMF-ROS）

**输入**：赛事规则 `𝒯`、任务族 `{T_i}`、材料库 `ℳ`、人像 `p`、事件自动机 `𝒜_T`、ROS 2 图 `𝒢_ROS`、延迟分位数目标 `q=0.95`、谐波基底频 `ω_0`、容错阈值 `θ_fault`、谐波次数范围 `N ∈ [N_min, N_max]`

1. **离线编译**（继承 LD-ROS-EMBC 第 1 步，新增 MMF 与 CFT 绑定）：规则 `→` 定时自动机 `𝒜_T →` 块模板，绑定验证谓词 `V_k`、QoS deadline 与生命周期守卫； additionally，绑定每块的故障向量模板 `φ_k^temp`、谐波参数范围 `N ∈ [N_min, N_max]` 与 multimodal 融合配置；构建 ROS 2 节点/topic/action/契约，新增 `/mmf_fuser` 与 `/cft_guard` 节点。

2. **在线延迟估计**（继承 LD-ROS-EMBC 第 2 步）：`/latency_estimator` 输出 `L̂`, `L̂_max`, `jitter`；同时 `/mmf_fuser` 输出模态权重 `ω` 与一致性残差 `D_m`， `/cft_guard` 根据 `ω` 与故障模板初始化块级 `φ_k`。

3. **时间戳入队与水位线重排**（继承 LD-ROS-EMBC 第 3 步）：所有事件带源时间戳进入缓冲堆；`/event_monitor` 以 `W(t)=t-(L̂_max+δ)` 推进，按 `(τ_s,seq)` 顺序驱动 `𝒜_T`；迟到事件拒收并 `resync`；同时将模态集合 `m_set` 入队，`/mmf_fuser` 实时更新 `ω` 与 `Σ_s`。

4. **块生成与谐波-延迟-容错优化**：每达到里程碑且满足守卫，生成块并按定义 3 计算 `H_k*(L̂, N_k)`、`D_k`；同时按定义 6 计算材料在故障向量 `φ_k` 下的成本，选材；通过 Action goal 下发给 `/skill_action_server`，目标消息中携带谐波系数 `[a_n, φ_n, N_k]`；开启 deadline 看门狗。

5. **多模态融合与容错检测**（新增第 5 步）：`/mmf_fuser` 按定义 5 输出 fused state `ŝ`、`Σ_s` 与模态权重 `ω`；`/cft_guard` 按定义 4 判定 `CFT-check(φ_k)` 是否触发；若触发，发起材料重配置 service 并调整 `N_k`（增大谐波次数以增强鲁棒性），不中断当前块执行 unless 连续 `K` 个周期均触发。

6. **执行、反馈与谐波守卫**：块内策略以 `u(t) = Σ a_n · sin(n·ω_0·t + φ_n)` 为参考轨迹进行闭环执行；`feedback age > threshold` 或 deadline 剩余不足时 `/safety_guard` 触发 `WAIT/HOLD` 或 cancel，当前块回滚并尝试次优材料（φ_k 重置，N_k 重新采样）；已通过块保持通过，φ_k 累积至下一块。

7. **块验证与回滚**（继承 LD-ROS-EMBC 第 8 步）：块末检查 `V_k`；失败仅回滚当前块并重置选材状态与 φ_k，不重放已通过块；成功则推进 `chunk_idx` 并更新 φ_k、ω_k 与参数银行。

8. **延迟-故障-谐波可行交互**（定义 9 ）：按定义 9 计算 `ACT/ASK/WAIT/DEFER` 效用；`ASK` 必须满足往返+人响应+观测 deadline 且 `ω_valid ≥ θ_ask`，否则降级为 `WAIT`；`ACT` 必须满足 `ρ_hd ≥ ρ_min` 与材料不受故障限制，否则降级。

9. **拉格朗日与元更新**（继承 LD-ROS-EMBC 第 10 步）：按定义 7 更新 deadline/stale/safe 乘子；每 K 轮在留出指令、留出故障档位与留出谐波档位上评测，回写编码器与课程分布，材料权重、 horizon 系数与谐波次数 `N` 做外层元优化。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 说明 |
|------|-----------|-----------|------|
| 事件入队/水位线出队 | O(log B) 每事件 | O(B) | B≈λ·L_max 为在途/待重排消息数 |
| 定时自动机迁移 | O(1) 均摊（确定性） | O(|Q|+|C|) | 水位线保证事件时间序 |
| 块生成+谐波-延迟-容错优化 | O(1) 每块 | O(K) | 闭式 H*（L,N）加裁剪 + CFT 成本计算 |
| 多模态融合 | O(M · d²) 每周期 | O(M · d) | M 为模态数，d 为特征维度 |
| 容错检测 | O(M) 每块 | O(1) | φ_k ✓ CFT-check 为布尔判定 |
| 谐波系数在线辨识 | O(N · d²) 每周期 | O(N · d) | N 为谐波次数，d 为控制维度 |
| 材料选型（含 CFT） | O(|ℳ|) 每块 | O(1) | FTO/边际/deadline/φ_k 过滤 |
| ROS Action 执行 | O(H_k/Δt) 步 | O(1) | 反馈按 deadline 监控 |
| 拉格朗日/元更新 | O(|𝒞|) 每 K 轮 | O(|𝒞|) | 约束数量小 |
| 消息速率 | O(1/H*) | — | 高延迟下 H* 增大，往返次数下降 |

**瓶颈**：水位线延迟（等待 `L̂_max`）与控制实时性的矛盾、重尾延迟下分位数估计滞后、高频传感器 topic 的 DDS 带宽与回调阻塞、跨节点时钟同步误差、MMF 融合网络的计算开销、CFT 故障向量更新的冲突检测延迟。

## 5. 正确性论证（在明确假设下）

**引理 1（水位线完备性）**：符号 LD-ROS-EMBC 引理 1 保持不变；新增模态集合 `m_set` 在水位线推进时同步更新，不影响源时间顺序出队性质。

**引理 2（块边界可靠性与活性）**：在引理 1 下，水位线驱动自动机按源时间顺序处理所有已提交事件；模态集合 `m_set` 的同步更新确保故障向量 `φ_k` 与事件时间戳一一对应。若事件最终在 deadline 内到达且系统不丢包，则每个可完成块最终被提交（活性），除非安全守卫主动降级。

**引理 3（谐波-延迟最优性）**：目标函数 `J(H,N;L) = α(1+L)/(H·(1-ε_hd·tanh(N·ρ_hd))) + βH + γL` 在 `H>0, N>0` 严格联凸。唯一极小点 `H*(L,N) = sqrt(α(1+L)/β) · (1 - ε_hd·tanh(N·ρ_hd))`。若 `(N,L)` 估计误差 `|N̂-N|≤e_N, |L̂-L|≤e`，则次优损失界 `J(H*(L̂,N̂);L)-J(H*(L,N);L) ≤ (β/(2H_min))(e² + N²·e_N²) + O(e³)`；谐波次数 `N` 的自适应增大在高延迟下起到正则化作用，保证控制平滑度。

**引理 4（多模态融合与容错检测充分性）**：若融合网络 `ℱ` 校准满足 `||ŝ(t+L)-s(t+L)|| ≤ κ^{-1} κ_unc · λ_max(Σ_s)`（协方差反映真实误差界），则 `CFT-check(φ_k)` 的触发条件 `ω_m < θ_fault` 蕴含执行时刻真实模态 `m` 的状态误差超出原安全边际（高概率 `1-ε_cal`）；否则，`ω_m` 被重新调高且 `φ_k[m]` 置 0，触发 CFT 恢复流程而非硬停止。

**引理 5（谐波连续性与零背隙）**：控制律 `u(t) = Σ_{n=1}^N a_n · sin(n·ω_0·t + φ_n)` 为 `C¹` 函数，即在任意时间 `t`，`u(t)` 与 `u(t+Δt)` 的变化量受限于 `|a_n|·n·ω_0·Δt`。在 `Δt → 0` 极限下，`u(t)` 无背隙、无突变，数学上对应谐波减速器的零背隙性质。

**引理 6（跨三元组泛化界）**：按定义 8，若策略类 Rademacher 复杂度 `ℛ`、编码器 Lipschitz `L_φ`、块分布差异 `Δ_i`、延迟/故障/谐波分布 Wasserstein 距离 `W_1`，则留出指令/故障/谐波三分布上的泛化误差满足 `ε_gen ≤ 2ℛ + O(L_φ Δ_i + L_π W_1^L + L_cft W_1^F + L_hd |N_train - N_test|) + O(√(log|ℂ|/N))`；域随机化扩大覆盖以压缩最坏距离。

**引理 7（拉格朗日收敛）**：承袭第 2 轮引理 6，若安全/deadline/stale/CFT/HD 约束满足 Slater 条件、奖励有界且乘子步长满足 Robbins–Monro，则块级/主题级乘子迭代几乎必然收敛到可行最优乘子。

**定理（HD-CFT-MMF-ROS 一致性）**：在（i）延迟与时钟偏差有界/可估计；（ii）水位线完备（或丢包可恢复）；（iii）预测器校准且安全边际膨胀系数充分；（iv）每块存在满足 FTO 与延迟边际的可行材料；（v）deadline/stale/CFT/HD 约束满足 Slater 条件；（vi）训练三元组（延迟/故障/谐波）覆盖部署支持集——条件下，HD-CFT-MMF-ROS 收敛到满足安全/人像/截止时间约束且最大化官方计分 `ρ` 的块级策略，且不因分坑、延迟档位改变或故障爆发而导致任务硬中断，而是执行渐进式 graceful degradation。

**诚实说明**：水位线引入额外等待延迟（`L̂_max`）与内存成本；重尾延迟使上界估计困难；ROS 2 的 QoS/时钟配置错误会破坏上述假设；模拟器中的延迟注入与真实 DDS/网络存在域差距，必须做硬件在环与留出延迟评测；谐波控制律的在线辨识存在收敛速度与控制鲁棒性的权衡，需根据应用场景调整 `μ`（学习率）与 `N`（次数）的上下界；过度依赖 CFT 恢复可能掩盖根本性硬件损坏，需在守卫中保留人工接管路径。

## 6. 实验设计

- **平台**：ROS 2 Humble/Jazzy + Gazebo/Isaac Sim + MoveIt2/Nav2 + ros2_control；双 7-DOF 臂 + 灵巧手 + RGB-D + 力/振动 + 模拟麦克风阵列；每节点独立 callback group。
- **延迟档位（可复现注入）**：
  - `LAN`：`q50=5ms, q95=20ms, jitter=2ms`，无乱序丢包；
  - `WiFi`：`q50=40ms, q95=120ms, jitter=25ms`，5% 乱序；
  - `Congested`：重尾 `q50=150ms, q95=800ms, jitter=150ms`，10% 乱序，2% 丢包；
  - `Skew`：在 Congested 上叠加 `±20ms` 时钟偏差与 out-of-order 里程碑事件。
- **故障档位（可复现注入）**：
  - `No-Fault`：无故障，所有模态正常；
  - `Vision-Loss`：相机模态被屏蔽或噪声激增，模拟视觉失效；
  - `Force-Loss`：力/扭矩传感器被屏蔽，模拟执行器反馈中断；
  - `Joint-Jam`：关节编码器输出被卡顿，模拟 proprioception 中断；
  - `Combo-Fault`：同时失效 2 种模态（如 Vision-Loss + Force-Loss）。
- **谐波档位（可配置）**：
  - `N-min`：`N ∈ [1, 3]`，低延迟、高响应模式；
  - `N-mid`：`N ∈ [3, 7]`，中等延迟、平衡模式；
  - `N-max`：`N ∈ [7, 15]`，高延迟、高鲁棒性模式。
- **对照**：
  - B1：LD-ROS-EMBC（第 3 轮，假设无故障、单模态、固定增益）
  - B2：朴素 ROS 接收序驱动（直接用 `recv_ts`，无水位线、无故障感知）
  - B3：固定短块 `H=0.10s`，固定增益 `K`，无 MMF 与 CFT
  - B4：固定长块 `H=0.50s`，固定增益 `K`，无 MMF 与 CFT
  - B5：HD-CFT-MMF-ROS（本方案）
  - B6：延迟触发停机等待（stop-and-go）安全基线
- **指标**：官方得分 `ρ`、任务成功率、块边界准确率（对源时间真值）、deadline 超时率、陈旧状态安全违反率、消息速率/带宽、端到端任务时延、材料切换次数与能耗、跨指令×跨延迟×故障档位泛化率（未见指令+未见延迟+未见故障组合成功率）、resync 恢复时间、故障恢复时间、reward hacking 率、谐波比率 `ρ_hd` 平均值、控制平滑度（Δu/Δt 的 L2 范数）。
- **消融**：A1 无水位线重排；A2 无谐波连续控制（固定增益 PID）；A3 无多模态融合（仅单模态视觉）；A4 无容错控制（故障时硬停止）；A5 无 ρ_hd 自适应调节（固定 N）；A6 无 FTO 约束；A7 无 CFT 故障向量重配置；A8 无拉格朗德 deadline/fault/hd 约束。
- **协议**：5 个随机种子 × 10^5 步；80/20 指令留出；延迟/故障/谐波档位交叉留一（train on LAN-No-Fault/N-min, test on Congested-Combo-Fault/N-max）；均值 ± 95% CI；所有结果报告事件时间真值对齐后的边界指标。
- **预期**：在 Congested-Combo-Fault 下相对 B1：块边界准确率由约 60-70% 提升至 ≥ 95%（水位线+CFT 共同作用），deadline 超时率下降 ≥ 55%，陈旧状态安全违反率下降 ≥ 65%，消息往返次数下降 ≥ 35%，官方得分提升 10-14%；相对 B2 在所有故障/延迟档位显著更高；相对固定块长/B3/B4，在不同故障/谐波档位保持更低成本与更高成功率；尤其在 Vision-Loss + High-Latency 组合下，CFT 通过材料冗余恢复，HDIC 通过增大 `N` 维持平滑控制，MMF 通过权重重调从力模态平滑过渡，任务成功率相对 B1 提升 8-12%。

## 7. 已知风险

- **延迟/故障/谐波三元组组合爆炸**：训练时三者随机化可能导致有效样本不足，单一组合下的泛化界变宽；需分层域随机化而非完全随机化。
- **MMF 融合网络的可辨识性**：当多模态一致性残差 `D_m` 评分低但非失效时，可能误触发 CFT 恢复，产生不必要的材料切换；需阈值 `θ_fault` 的在线自适应调节。
- **谐波控制律的实现开销**：在线辨识 `N` 个谐波系数的计算开销在实时约束下可能不可接受；需通过预先离线计算好的系数库与有限 `N` 上界来限制。
- **CFT 故障向量的冲突检测延迟**：故障检测从触发到材料重配置完成的时间窗口内，系统可能处于不确定状态；需最小化 service call 延迟，并保证过渡期间的最小限度运动。
- **过度依赖 CFT 恢复掩盖硬件损坏**：长期依赖故障绕过可能延缓对物理硬件损坏的发现；在守卫中必须保留 `K` 连续触发后的硬停止路径。
- **安全守卫死锁**：持续故障触发 HOLD 后缺少恢复/人工接管路径，可能卡死任务；需设计最大重试次数与人工接管超时机制。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：若在线延迟分位数与时钟偏差估计滞后于重尾拥塞，而又同时发生模态失效，水位线会过早推进或过度保守，CFT 故障向量更新被阻塞，HMIC 谐波系数在线辨识发散——三者共同作用下任务将从 graceful degradation 硬转为硬中断，且离线同步评测难以提前暴露三维交互风险。
<!-- IDEA:END

<!-- ARTIFACT:START -->
# ACMS-IG-EMBC 产物：动作分块 + 材料选型 + 指令泛化的块级情感控制器

承袭第 1 轮 PR-EMBC（技术路线图 + 主动交互）与 UniBot-EMBC-RD（事件自动机 + 稠密奖励 + PBRS + 拉格朗日），在块级上新增三项机制：动作分块、材料选型、指令泛化。

## 1. Python 实现骨架（关键模块）

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
from collections import deque
import numpy as np

# ==================== 基础数据结构 ====================

@dataclass
class Material:
    """材料/部件规范：承袭第 1 轮 PatentLandscape 与 WheelLegModel 的 FTO 感知选材。"""
    name: str
    kind: str              # gripper / impedance / locomotion
    energy: float          # e(m) 能耗率
    risk: float            # u(m) 风险系数
    fto: bool              # 专利自由运行标记
    applies_to: Set[str]   # 适用块类型，如 {"grasp","carry","place"}
    switch_cost: Dict[str, float] = field(default_factory=dict)  # σ(m, m') 切换成本

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Chunk:
    """动作分块：自动机里程碑之间的一段可验证执行。"""
    name: str
    chunk_type: str        # approach / grasp / carry / place / handoff ...
    verify: Callable[[Dict[str, Any]], bool]  # 𝒱_k 谓词
    materials: List[Material]                 # ℳ_k 允许材料子集
    reward_weights: Dict[str, float] = field(default_factory=dict)
    phi: Optional[np.ndarray] = None          # 块共享编码 φ_θ(c_k)
    passed: bool = False
    confidence: float = 0.0
    selected_material: Optional[Material] = None


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]


# ==================== 1. 动作分块：事件自动机 -> 块序列 ====================

class EventAutomaton:
    """承袭第 1 轮定义 2：将 G 编译为 DFA，按里程碑态切分为块。

    accepts: 任务完成的终止态；milestones: 中间进度里程碑态（即块边界）。
    """

    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str],
                 transitions: Dict[Tuple[str, str], str]):
        self.states = states
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history: List[str] = [start]

    def step(self, event: str) -> Optional[str]:
        key = (self.cur, event)
        if key in self.transitions:
            self.cur = self.transitions[key]
            self.history.append(self.cur)
            return self.cur
        return None

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def is_done(self, state: str) -> bool:
        return state in self.accepts

    def reset(self) -> None:
        self.cur = self.start
        self.history = [self.start]


class ChunkDecomposer:
    """把自动机轨迹切分为块序列；每块对应两个里程碑态之间的事件片段。"""

    def __init__(self, automaton: EventAutomaton,
                 material_library: Dict[str, Material]):
        self.automaton = automaton
        self.material_lib = material_library

    def decompose(self, events: List[str]) -> List[Chunk]:
        """按里程碑态切分事件序列为块。"""
        chunks: List[Chunk] = []
        buf: List[str] = []
        auto = self.automaton
        auto.reset()
        block_idx = 0
        for ev in events:
            nxt = auto.step(ev)
            if nxt is None:
                buf.append(ev)
                continue
            buf.append(ev)
            if auto.is_milestone(nxt):
                chunk = self._make_chunk(block_idx, buf, auto.cur)
                chunks.append(chunk)
                buf = []
                block_idx += 1
        if buf:  # 残余未达里程碑，作为最后一块
            chunks.append(self._make_chunk(block_idx, buf, auto.cur))
        return chunks

    def _make_chunk(self, idx: int, events: List[str], end_state: str) -> Chunk:
        ctype = self._infer_type(end_state, events)
        allowed = [m for m in self.material_lib.values()
                   if ctype in m.applies_to or "any" in m.applies_to]
        return Chunk(
            name=f"chunk_{idx}_{ctype}",
            chunk_type=ctype,
            verify=self._default_verify(ctype),
            materials=allowed,
            reward_weights=self._default_weights(ctype),
        )

    @staticmethod
    def _infer_type(end_state: str, events: List[str]) -> str:
        es = end_state.lower()
        ev = " ".join(events).lower()
        if "handoff" in es or "handoff" in ev:
            return "handoff"
        if "place" in es or "place" in ev:
            return "place"
        if "carry" in es or "transport" in es:
            return "carry"
        if "grasp" in es or "grasp" in ev:
            return "grasp"
        if "approach" in es or "reach" in es:
            return "approach"
        return "navigate"

    @staticmethod
    def _default_verify(ctype: str) -> Callable[[Dict[str, Any]], bool]:
        def _v(world: Dict[str, Any]) -> bool:
            if ctype == "grasp":
                return world.get("grip_force_ok", False)
            if ctype == "place":
                return world.get("pose_and_force_ok", False)
            if ctype == "handoff":
                return world.get("handoff_ok", False)
            if ctype == "carry":
                return world.get("object_at_goal", False)
            return world.get("target_in_reach", False)
        return _v

    @staticmethod
    def _default_weights(ctype: str) -> Dict[str, float]:
        base = {"w_task": 1.0, "w_prog": 0.5, "w_safe": 1.0,
                "w_smooth": 0.1, "w_aff": 0.2, "w_mat": 0.3}
        if ctype in ("grasp", "handoff"):
            base["w_safe"] = 2.0
            base["w_mat"] = 0.5
        return base


# ==================== 2. 材料选型：FTO 感知、人像条件化 ====================

class MaterialSelector:
    """定义 2：按块在 ℳ_k 中选材，兼顾能耗、风险、切换成本与 FTO。"""

    def __init__(self, material_lib: Dict[str, Material],
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5, safety_margin: float = 0.30):
        self.material_lib = material_lib
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.safety_margin = safety_margin
        self.last_material: Optional[Material] = None

    def margin(self, material: Material, state: Dict[str, Any]) -> float:
        """简化稳定性边际模型（承袭 morphroad WheelLegModel 思路）。"""
        base = 0.95
        pen = 0.0
        pen += 0.1 * state.get("slope_deg", 0.0) / 30.0
        pen += 0.1 * state.get("roughness", 0.1)
        pen += 0.05 * state.get("arm_reach", 0.0)
        pen += 0.04 * state.get("speed_norm", 0.5)
        pen += 0.1 * material.risk
        return max(0.0, min(1.0, base - pen))

    def select(self, chunk: Chunk, state: Dict[str, Any],
               affect: Affect) -> Tuple[Optional[Material], float, List[Tuple[Material, float]]]:
        req = self.safety_margin + affect.margin_boost
        pool = list(chunk.materials) if chunk.materials else list(self.material_lib.values())
        candidates: List[Tuple[Material, float]] = []
        for m in pool:
            if not m.fto:
                continue  # FTO 约束
            if not self._feasible(m, state):
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw)
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf"), []
        candidates.sort(key=lambda x: x[1])
        best, best_cost = candidates[0]
        self.last_material = best
        return best, best_cost, candidates

    def _feasible(self, material: Material, state: Dict[str, Any]) -> bool:
        return state.get("battery", 1.0) > 0.1

    def reset(self) -> None:
        self.last_material = None


# ==================== 3. 指令泛化编码：人像条件化的块编码器 ====================

class BlockEncoder:
    """定义 3：Γ_θ 将指令 + 人像映射为块序列；φ_θ 共享编码实现跨指令参数复用。"""

    def __init__(self, dim: int = 8, seed: int = 0):
        self.dim = dim
        self.rng = np.random.default_rng(seed)
        self.proto: Dict[str, np.ndarray] = {}  # 块类型 -> 原型编码
        self.instruction_cache: Dict[str, List[np.ndarray]] = {}

    def encode_chunk(self, chunk_type: str, affect: Affect,
                     instruction: str = "") -> np.ndarray:
        """φ_θ(c_k)：块类型 + 人像条件化编码。"""
        if chunk_type not in self.proto:
            self.proto[chunk_type] = self.rng.normal(0, 0.5, size=self.dim)
        base = self.proto[chunk_type].copy()
        aff_off = {
            "calm": np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
            "anxious": np.array([0.2, -0.2, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0]),
            "excited": np.array([0.1, 0.1, -0.1, 0.0, 0.0, 0.0, 0.0, 0.0]),
            "fatigued": np.array([-0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
        }.get(affect.label, np.zeros(self.dim))
        code = base + aff_off * affect.confidence
        if instruction:
            h = abs(hash(instruction)) % 1000
            code = code + 0.05 * np.sin(np.linspace(0, h, self.dim))
        return np.clip(code, -1.0, 1.0)

    def similarity(self, code_a: np.ndarray, code_b: np.ndarray) -> float:
        denom = (np.linalg.norm(code_a) * np.linalg.norm(code_b)) + 1e-8
        return float(np.dot(code_a, code_b) / denom)

    def nearest_neighbor_params(self, code: np.ndarray,
                                param_bank: Dict[str, np.ndarray]) -> Tuple[str, float, np.ndarray]:
        """按编码余弦相似度检索最近邻已训练块参数，实现指令泛化。"""
        best_name, best_sim, best_param = None, -1.0, None
        for name, param in param_bank.items():
            sim = self.similarity(code, param)
            if sim > best_sim:
                best_sim, best_name, best_param = sim, name, param
        return best_name, best_sim, best_param if best_param is not None else code.copy()


# ==================== 4. 块级奖励（承袭第 1 轮定义 3 + 材料成本） ====================

def chunk_reward(world: Dict[str, Any], action: np.ndarray,
                 affect: Affect, chunk: Chunk,
                 material: Material, prev_material: Optional[Material],
                 prog_delta: float = 0.0) -> float:
    w = chunk.reward_weights
    r_task = float(world.get("task_score_delta", 0.0))
    r_prog = prog_delta
    safe_pen = 0.0
    for g in world.get("safe_violations", []):
        safe_pen += max(0.0, g) ** 2
    r_safe = -safe_pen
    r_smooth = -float(np.sum(action ** 2)) * 0.01
    target_speed = affect.speed_cap
    r_aff = -float((abs(action[0]) if action.size else 0.0) - target_speed) ** 2 * 0.1
    sw = material.switch_cost_to(prev_material) if prev_material else 0.0
    r_mat = -(material.energy + material.risk + sw)
    return (w.get("w_task", 1.0) * r_task
            + w.get("w_prog", 0.5) * r_prog
            + w.get("w_safe", 1.0) * r_safe
            + w.get("w_smooth", 0.1) * r_smooth
            + w.get("w_aff", 0.2) * r_aff
            + w.get("w_mat", 0.3) * r_mat)


# ==================== 5. 集成控制器 ====================

@dataclass
class InteractionAction:
    kind: str          # ACT / ASK / WAIT / DEFER
    utility: float = 0.0
    query: Optional[str] = None


class ACMSIGController:
    """ACMS-IG-EMBC 集成控制器：分块 + 选材 + 泛化 + 主动交互。"""

    def __init__(self, material_library: Dict[str, Material],
                 automaton: EventAutomaton, affect: Affect,
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5,
                 trigger_threshold: float = 0.25,
                 safe_threshold: float = 0.6):
        self.material_lib = material_library
        self.decomposer = ChunkDecomposer(automaton, material_library)
        self.selector = MaterialSelector(material_library, lambda_energy, lambda_risk,
                                         lambda_switch)
        self.encoder = BlockEncoder()
        self.affect = affect
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.param_bank: Dict[str, np.ndarray] = {}
        self.trigger_threshold = trigger_threshold
        self.safe_threshold = safe_threshold
        self.history: List[Dict[str, Any]] = []

    # ----- 指令泛化编码与分块 -----

    def plan(self, instruction: str, events: List[str]) -> List[Chunk]:
        """Γ_θ：把指令 + 事件序列编码为带材料候选的块序列。"""
        self.chunks = self.decomposer.decompose(events)
        for chunk in self.chunks:
            code = self.encoder.encode_chunk(chunk.chunk_type, self.affect, instruction)
            chunk.phi = code
            _, _, param = self.encoder.nearest_neighbor_params(code, self.param_bank)
            self.param_bank[chunk.name] = param
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        if self.chunk_idx < len(self.chunks):
            return self.chunks[self.chunk_idx]
        return None

    # ----- 选材 -----

    def select_material(self, state: Dict[str, Any]) -> Tuple[Optional[Material], float]:
        chunk = self.current_chunk()
        if chunk is None:
            return None, 0.0
        mat, cost, _ = self.selector.select(chunk, state, self.affect)
        if mat is not None:
            chunk.selected_material = mat
        return mat, cost

    # ----- 主动交互决策（承袭第 1 轮产物区 ProactiveInteractor 思路） -----

    def decide(self, world: Dict[str, Any],
               capability_reliability: float = 0.8) -> InteractionAction:
        chunk = self.current_chunk()
        if chunk is None:
            return InteractionAction("WAIT", 0.0)
        confidence = float(np.clip(0.5 * chunk.confidence
                                   + 0.5 * self.affect.confidence, 0.0, 1.0))
        mat, cost = self.select_material(world)
        risk = 0.0 if mat is None else (mat.risk + 0.3 * world.get("collision", 0.0))
        risk = float(np.clip(risk, 0.0, 1.0))
        candidates = []
        for kind in ("ACT", "ASK", "WAIT", "DEFER"):
            if kind == "ACT" and (risk > self.safe_threshold
                                  or confidence < 0.35
                                  or capability_reliability < 0.5
                                  or mat is None):
                continue
            gain = confidence * (1.0 - risk) if kind == "ACT" else (
                (1.0 - confidence) * (0.6 + 0.4 * risk) if kind == "ASK"
                else (0.05 * (1.0 - risk) if kind == "WAIT" else risk * 0.5))
            cost_k = (risk * 2.0 if kind == "ACT"
                      else (1.0 - self.affect.confidence) * 0.4 + risk * 0.4
                      if kind == "ASK" else 0.05 if kind == "WAIT" else 0.2)
            if self.affect.label in ("anxious", "excited") and kind == "ASK":
                cost_k *= 0.5
            candidates.append(InteractionAction(kind, gain - cost_k))
        best = max(candidates, key=lambda a: a.utility) if candidates else InteractionAction("WAIT", 0.0)
        if best.kind != "ACT" and best.utility < self.trigger_threshold:
            best = InteractionAction("WAIT", best.utility)
        if best.kind == "ASK":
            best.query = self._select_query(chunk, risk, world.get("fragile", False))
        return best

    def _select_query(self, chunk: Chunk, risk: float,
                      fragile: bool) -> str:
        if chunk.chunk_type == "grasp":
            return "我准备抓取目标：它是否易碎，或需从特定方向接近？"
        if chunk.chunk_type == "handoff":
            return "交接前确认：请先站稳并示意我松手，可以吗？"
        if fragile or risk > 0.5:
            return "检测到较高风险，要我放慢并先确认抓稳再继续？"
        return "请确认我理解的目标位置是否正确？"

    # ----- 验证与回滚 -----

    def verify_and_update(self, world: Dict[str, Any],
                          primitive: str = "generic",
                          success: Optional[bool] = None) -> bool:
        chunk = self.current_chunk()
        if chunk is None:
            return False
        ok = chunk.verify(world) if success is None else bool(success)
        chunk.passed = ok
        chunk.confidence = 1.0 if ok else 0.0
        if ok and chunk.phi is not None:
            self.param_bank[chunk.name] = chunk.phi
        if not ok:
            self._rollback(chunk)
        else:
            self.chunk_idx += 1
            self.selector.reset()
        return ok

    def _rollback(self, failed: Chunk) -> None:
        failed.passed = False
        failed.confidence = max(0.0, failed.confidence - 0.3)
        self.selector.last_material = None

    # ----- 单步执行 -----

    def step(self, world: Dict[str, Any],
             instruction: str = "", events: Optional[List[str]] = None,
             capability_reliability: float = 0.8) -> Dict[str, Any]:
        if events is not None and not self.chunks:
            self.plan(instruction, events)
        chunk = self.current_chunk()
        decision = self.decide(world, capability_reliability)
        mat, mat_cost = self.select_material(world)
        out = {
            "chunk": chunk.name if chunk else None,
            "chunk_type": chunk.chunk_type if chunk else None,
            "action": decision.kind,
            "query": decision.query,
            "utility": round(decision.utility, 3),
            "material": mat.name if mat else None,
            "material_cost": round(mat_cost, 3),
            "confidence": round(chunk.confidence, 2) if chunk else 0.0,
            "passed": chunk.passed if chunk else False,
        }
        self.history.append(out)
        return out


# ==================== 6. 合成演示与自检 ====================

def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", energy=0.4, risk=0.2,
                                 fto=True, applies_to={"grasp", "handoff", "place", "any"},
                                 switch_cost={"hard_gripper": 0.8, "magnetic_gripper": 0.6}),
        "hard_gripper": Material("hard_gripper", "gripper", energy=0.6, risk=0.4,
                                 fto=True, applies_to={"grasp", "carry", "place", "any"},
                                 switch_cost={"soft_gripper": 0.8, "magnetic_gripper": 0.5}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", energy=0.3, risk=0.3,
                                     fto=False,  # 专利受阻，不可直接使用
                                     applies_to={"carry", "place"},
                                     switch_cost={"soft_gripper": 0.6, "hard_gripper": 0.5}),
        "low_impedance": Material("low_impedance", "impedance", energy=0.3, risk=0.2,
                                  fto=True, applies_to={"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", energy=0.5, risk=0.3,
                                   fto=True, applies_to={"carry"}),
        "wheel": Material("wheel", "locomotion", energy=0.2, risk=0.1,
                          fto=True, applies_to={"navigate", "carry"}),
        "leg": Material("leg", "locomotion", energy=0.7, risk=0.3,
                        fto=True, applies_to={"navigate", "carry"}),
    }


def build_automaton() -> EventAutomaton:
    states = {"start", "reached", "grasped", "carried", "placed", "handed", "done"}
    accepts = {"done"}
    milestones = {"reached", "grasped", "carried", "placed", "handed"}
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "handoff_complete"): "handed",
        ("handed", "release_ok"): "done",
    }
    return EventAutomaton(list(states), "start", accepts, milestones, transitions)


def run_episode(instruction: str, events: List[str],
                world_seq: List[Dict[str, Any]],
                affect: Affect) -> Dict[str, Any]:
    mats = build_default_materials()
    auto = build_automaton()
    ctrl = ACMSIGController(mats, auto, affect)
    ctrl.plan(instruction, events)
    results = []
    for world in world_seq:
        if ctrl.current_chunk() is None:
            break
        out = ctrl.step(world, instruction=instruction)
        ok = ctrl.verify_and_update(world)
        out["verified"] = ok
        results.append(out)
    success_rate = sum(1 for r in results if r["passed"]) / max(1, len(results))
    mats_used = [r["material"] for r in results if r["material"]]
    switches = sum(1 for i in range(1, len(mats_used))
                   if mats_used[i] != mats_used[i - 1])
    return {
        "instruction": instruction,
        "affect": affect.label,
        "n_chunks": len(ctrl.chunks),
        "results": results,
        "success_rate": round(success_rate, 3),
        "materials_used": mats_used,
        "material_switches": switches,
    }


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 动作分块：自动机轨迹 -> 块序列（抓取->搬运->放置->交接）")
    mats = build_default_materials()
    auto = build_automaton()
    dec = ChunkDecomposer(auto, mats)
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete", "release_ok"]
    chunks = dec.decompose(events)
    for c in chunks:
        print(f"  {c.name:<22s} type={c.chunk_type:<10s} "
              f"materials={[m.name for m in c.materials]}")
    print()

    print("=" * 72)
    print("[Demo 2] 材料选型：FTO 感知（magnetic_gripper 因专利受阻被跳过）")
    auto = build_automaton()
    dec = ChunkDecomposer(auto, mats)
    chunks = dec.decompose(["reach_target", "grasp_success", "carry_complete"])
    ctrl = ACMSIGController(mats, auto, Affect("calm", 0.8))
    ctrl.chunks = chunks
    ctrl.chunk_idx = 0
    state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
             "speed_norm": 0.4, "battery": 0.9, "collision": 0.0,
             "fragile": False}
    for _ in chunks:
        mat, cost = ctrl.select_material(state)
        print(f"  chunk={ctrl.current_chunk().name:<22s} "
              f"selected={(mat.name if mat else 'None'):<16s} cost={cost:.3f}")
        ctrl.verify_and_update(state)
        ctrl.chunk_idx += 1
    print()

    print("=" * 72)
    print("[Demo 3] 指令泛化编码：相同块类型不同指令共享邻域编码")
    enc = BlockEncoder()
    c1 = enc.encode_chunk("grasp", Affect("calm", 0.8), "把杯子放桌上")
    c2 = enc.encode_chunk("grasp", Affect("calm", 0.8), "把瓶子放架子")
    c3 = enc.encode_chunk("place", Affect("anxious", 0.8), "把杯子放桌上")
    print(f"  sim(grasp_杯子, grasp_瓶子) = {enc.similarity(c1, c2):.3f} (应高)")
    print(f"  sim(grasp_杯子, place_杯子) = {enc.similarity(c1, c3):.3f} (应低)")
    print()

    print("=" * 72)
    print("[Demo 4] 完整回滚：抓取失败时回滚当前块，不回滚已通过块")
    world_seq = [
        {"target_in_reach": True, "collision": 0.0, "fragile": False},      # approach 成功
        {"grip_force_ok": False, "collision": 0.1, "fragile": True},         # grasp 失败（易碎+碰撞）
        {"grip_force_ok": True, "collision": 0.0, "fragile": True},          # grasp 重试成功
        {"object_at_goal": True, "collision": 0.0, "fragile": True},         # carry 成功
        {"pose_and_force_ok": True, "collision": 0.0, "fragile": True},      # place 成功
        {"handoff_ok": True, "collision": 0.0, "fragile": True},             # handoff 成功
        {"release_ok": True, "collision": 0.0, "fragile": True},             # done 成功
    ]
    res = run_episode("把易碎杯子搬运并交接",
                      ["reach_target", "grasp_success", "carry_complete",
                       "place_ok", "handoff_complete", "release_ok"],
                      world_seq, Affect("anxious", 0.7))
    print(f"  n_chunks={res['n_chunks']} success_rate={res['success_rate']} switches={res['material_switches']}")
    for r in res["results"]:
        print(f"  {r['chunk']:<22s} type={r['chunk_type']:<10s} action={r['action']:<4s} "
              f"mat={str(r['material']):<16s} verified={r['verified']} passed={r['passed']}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
```

## 2. 关键算法细节

### (1) 动作分块：自动机里程碑切分
`ChunkDecomposer.decompose` 按第 1 轮事件自动机的接受态/里程碑态切分事件序列，每块绑定验证谓词 `𝒱_k`（`grip_force_ok`、`pose_and_force_ok`、`handoff_ok` 等）。块内结束即验证，失败仅回滚当前块。

### (2) 材料选型：FTO 感知 + 人像条件化
`MaterialSelector.select` 在 `ℳ_k` 中过滤 `fto=False` 材料（如 `magnetic_gripper` 被跳过），再按 `e(m) + λ_risk·u(m)·risk + λ_σ·σ(m,m′)` 选最优，并要求 `margin(m, s) ≥ margin_req(affect)`。焦虑情感提高边际要求，倾向低风险材料。若块材料为空则回退到全库，保证选型不中断。

### (3) 指令泛化编码：人像条件化块编码
`BlockEncoder.encode_chunk` 输出 `φ_θ(c_k)`，融合块类型原型 + 人像偏移 + 指令哈希正弦条件化；`nearest_neighbor_params` 按编码余弦相似度检索共享参数，实现「同结构指令复用同一块参数」。

### (4) 块级奖励与验证回滚
`chunk_reward` 承袭第 1 轮定义 3 并加 `w_mat` 材料成本项；`verify_and_update` 成功则推进 `chunk_idx` 并累积参数银行，失败则回滚当前块置换下一候选材料，已通过块不回滚。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 事件自动机步进 | O(1) 均摊 | O(|Q|) |
| 分块分解 | O(|events|) | O(K) |
| 材料选型（每块）| O(|ℳ|) | O(1) |
| 块编码与最近邻 | O(dim + |param_bank|) | O(dim) |
| 主动交互决策 | O(1) | O(1) |
| 验证与回滚 | O(1) | O(1) |
| 单步 step | O(|ℳ| + dim) | O(1) |

总体由底层轨迹执行主导，块/选材/泛化层开销为毫秒级。

## 4. 验证方法

```bash
python acmsig_embc.py
```

应输出：
1. 自动机轨迹被切分为 6 个块，每块列出允许材料；
2. `magnetic_gripper` 因 `fto=False` 被选型器跳过，优先选 FTO 材料；
3. `grasp_杯子` 与 `grasp_瓶子` 编码相似度高，`grasp` 与 `place` 相似度低；
4. 抓取失败时仅回滚抓取块，已通过的 approach 块不回滚，最终全部通过。

消融建议：固定材料（A1）、每指令独立参数（A2）、无块验证回滚（A3）、无 PBRS（A4）、无 FTO 约束（A5），对比成功率、材料切换数、跨指令泛化率。

## 5. 本轮结论一句话

把第 1 轮的事件自动机与稠密奖励降到块粒度，在每块内做 FTO 感知的材料选型、以人像条件化的块编码实现指令泛化，并以块验证/回滚保证局部可修复，使 LLM-EMBC-AVD++ 从端到端盲执行进化为可分解、可选材、可泛化、可回退的块级协作者。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · 第 3 轮（新算法设计；灵感词：通信延迟 / ROS）

> 检索日期：2026-12-29。本轮承接第 2 轮 ACMS-IG-EMBC（事件自动机 + 动作分块 + 材料选型 + 指令泛化），引入 **通信延迟（Communication Latency）** 与 **ROS 2 分布式中间件** 作为显式状态与约束，提出 **LD-ROS-EMBC**（Latency-Deadline-aware ROS Embodied Multi-modal Behavioral Controller）。核心转变：不再假设事件与反馈瞬时到达，而是把每个事件/反馈视为带源时间戳的异步消息，用事件时间水位线重排乱序、用定时自动机守卫块边界、按延迟分位数自适应调整块长与安全边际，并在 ROS 2 的 topic/QoS/action/lifecycle 契约中实现可验证的实时闭环。

## 1. 直觉与动机

### 直觉

第 2 轮把长时程任务切成可验证的动作块，但仍隐含一个同步世界假设：事件一发生就能立刻被自动机看到，动作发出去就能立刻作用，材料切换也即时完成。真实机器人运行在 ROS 2 图上时，这条假设会同时在三个层面断裂：

1. **块边界被通信延迟扭曲**：`reach_target` 延迟 1.5s、`grasp_success` 按时到达时，按接收顺序驱动的自动机会忽略乱序事件，块序列塌缩；这正是第 2 轮“块边界错位”风险的现实来源。
2. **闭环反馈过期**：策略基于 300ms 前的观测输出动作，预测误差随延迟增长；固定块长要么太短导致高频往返同步、要么太长导致开环漂移。
3. **交互时机错配**：焦虑人像要求快，但 `ASK` 的“发送问题 + 人响应 + 收到回答”必须落在当前块 deadline 内；高延迟下不及时提问比不提问更危险。

**核心洞察**：把「延迟」当作可估计、可约束、可条件化的状态量，而不是事后补丁——事件时间水位线修复块边界的**正确性**，延迟自适应块长优化**通信-反应性权衡**，延迟感知安全边际/选材保障**物理可行性**，ROS 2 QoS/Action/lifecycle 提供**系统级执行契约**，延迟条件化块编码维持**跨指令/跨延迟泛化**。

### 动机

- **水位线重排（watermark）**：在最大延迟与时钟偏差有界时，`W(t)=t-(ℓ_max+δ)` 之前的源事件必然到齐；按事件时间排序后再提交里程碑，可用少量缓冲延迟换取块边界的确定性。
- **延迟自适应分块**：块越长，每条指令的往返同步开销越低，但开环漂移越大；其闭式最优 `H*(L)=sqrt(α(1+L)/β)` 随延迟增大而变长，并被风险/人像限速截断。
- **延迟感知选材与交互**：延迟通过预测不确定性 `u_pred(L)≈vL+0.5aL²` 抬高稳定性边际要求，并把材料重配置往返时间计入 deadline；只有能在块 deadline 内完成的 `ASK` 才允许触发。
- **ROS 2 契约**：事件 topic 用可靠+deadline QoS，传感器用 best-effort，块执行用 Action（goal/feedback/cancel），安全守卫用 LifecycleNode，TF 使用源时间戳并做延迟前推预测。

## 2. 形式化定义

### 定义 1（带时间戳消息与延迟模型）

节点 `i` 发出的消息 `e = ⟨σ, s, seq, τ_s, τ_r, payload⟩`，其中 `σ∈Σ` 为事件类型，`s` 为源状态/来源，`seq` 为序号，`τ_s` 为源时钟时间戳，`τ_r` 为接收时钟时间戳。通信延迟 `ℓ = τ_r - τ_s ≥ 0`，抖动为其方差；时钟偏差满足 `|o_i - o_j| ≤ δ`，故校正后的延迟上界 `ℓ_max = Q_ℓ(1-ε) + 2δ`。在线延迟估计器维护分主题滑窗直方图，输出 `L̂ = Q̂_ℓ(0.95)` 与上界 `L̂_max`。

### 定义 2（定时事件自动机与水位线）

定时事件自动机 `𝒜_T = ⟨Q, Σ, →, q_0, F, C, Inv, G⟩`：状态 `q∈Q`，时钟 `x∈C`，迁移 `→` 带事件与守卫 `G`（时间/一致性谓词），状态不变式 `Inv`。里程碑态集合 `M⊆Q` 标志块边界。接收端维护按 `(τ_s, seq)` 排序的缓冲堆与水位线：

`W(t) = t - (L̂_max + δ)`，仅当缓冲中事件的 `τ_s ≤ W(t)` 时才按源时间顺序出队并喂给 `𝒜_T`；`τ_s < τ_last_processed` 的迟到事件被拒收并触发 `resync`。

块 `c_k` 由相邻里程碑迁移产生：

`c_k = ⟨epoch, s_k^{start}, s_k^{end}, V_k, D_k, H_k, M_k, G_k⟩`

其中 `V_k` 为验证谓词（承袭第 2 轮 `grip_force_ok` 等），`D_k` 为截止时间，`H_k` 为块长（horizon），`M_k` 为允许材料子集，`G_k` 为块级安全守卫。块提交条件：

`commit(c_k) ⇔ [τ_s(end event) ≥ W^{-1} 已过水位线] ∧ G_k(s) = 1 ∧ 无冲突迟到事件`

### 定义 3（延迟自适应块长）

块长 `H`（秒）、往返延迟估计 `L`。单位时间成本建模为通信/同步开销与开环反应性惩罚之和：

`J(H; L) = α(1+L)/H + β H + γ L`

其中 `α` 为每次往返的通信/重规划代价，`β` 为开环漂移与反馈过期代价。对 `H` 求导得唯一极小点：

`H*(L) = sqrt(α(1+L)/β)`，裁剪到 `[H_min, H_max · speed_cap(affect) · (1 - 0.5·risk)]`

块 deadline 满足 `D_k ≥ H_k + L̂_obs + L̂_cmd + slack_safe`；若 `H_k + L̂_obs + L̂_cmd > D_k^{max}`，进入降级模式（保守块 + WAIT/HOLD 守卫）。高延迟使 `H*` 增大（减少往返次数），但风险/焦虑人像通过上限截断，防止开环过久。

### 定义 4（延迟感知材料选型）

预测不确定度 `u_pred(L) = min(1, v_norm·L + 0.5·a_norm·L²)`；人像 `p` 与延迟共同决定边际要求：

`margin_req(p, L) = margin_req(p) + κ·u_pred(L)`

块 `c_k` 在状态 `s` 选材：

`m_k^*(s,L) = argmin_{m∈M_k, fto(m)=1} [ e(m) + λ_u u(m)(1 - margin(m,s) + 0.5L) + λ_σ(σ(m,m_{k-1}) + L·1[m≠m_{k-1}]) ]`

s.t. `margin(m,s) ≥ margin_req(p,L)`，且 `[σ(m,m_{k-1}) + τ_cfg(m)]·(1+L) ≤ D_k - t_now`。FTO 为硬约束；材料重配置的 ROS service/parameter 往返被计入 deadline，高延迟时自然抑制频繁换材。

### 定义 5（ROS 2 图与 QoS 契约）

机器人系统图 `𝒢_ROS = ⟨N, T, A, Q⟩`：

- **节点 `N`**：`/event_monitor`（定时自动机+水位线）、`/chunk_scheduler`（行为树/Action client）、`/skill_action_server`（块技能执行）、`/material_selector`（FTO 选材服务）、`/affect_node`（人像状态）、`/safety_guard`（LifecycleNode 看门狗）、`/latency_estimator`。
- **Topic 与 QoS `Q`**：里程碑事件 `/chunk_events` 用 `RELIABLE + KEEP_LAST + DEADLINE(200ms)`；传感器 `/perception` 用 `BEST_EFFORT + HISTORY_KEEP_LAST(1)`；`/chunk_feedback` 用 `RELIABLE + DEADLINE(D_k/2)`；`/tf` 使用 `header.stamp` 与 TF2 插值/外推。
- **Action `A`**：每个块对应一个 Action goal `⟨goal_id, chunk_id, H_k, D_k, material, verify_spec⟩`，携带周期 feedback；超时/守卫触发 cancel 并回滚当前块，不回滚已通过块。
- **Lifecycle**：`/safety_guard` 在未 configure 或 watchdog 超时时强制 `HOLD`；所有节点使用独立 callback group，避免传感器回调阻塞控制回路。

### 定义 6（延迟条件化块编码与跨延迟泛化）

块编码器 `φ_θ(c_k, p, L_feat)`，其中 `L_feat = [min(1,L̂), log(1+L̂), jitter, msg_rate]`。相似块在参数银行中共享策略参数 `ω`，但块长、安全边际与 deadline 由 `L̂` 条件化实时重算。训练时对延迟档位做域随机化并加入不变性正则：

`ℒ_gen = ℒ_task + λ_inv · MMD(φ(·|L_1), φ(·|L_2))`

跨延迟/跨指令泛化误差满足：

`ε_gen ≤ 2ℛ + O(L_φ · Δ_i) + L_π · W_1(P_L^{train}, P_L^{test}) + O(√(log|ℂ|/N))`

其中最后一项量化训练/部署延迟分布漂移；域随机化扩大覆盖以压缩 Worst-case `W_1`。

### 定义 7（延迟-截止时间拉格朗日优化）

在承袭第 2 轮奖励 `r_t^{(k)}` 与安全约束基础上，新增两类约束：

`max_π E[Σ_k Σ_{t∈c_k} γ^t r_t^{(k)}]`

s.t. `E[J_safe] ≤ d_safe`，`E[J_deadline] ≤ d_dl`（块或反馈超时率），`E[J_stale] ≤ d_stale`（过期状态触发率），且每块终止 `V_k(s_end)=1`。乘子 `λ_c` 按块级/主题级观测违反用 Robbins–Monro 更新；高延迟区自动提高 deadline/stale 权重。

### 定义 8（延迟可行交互决策）

`ASK` 仅当 `L̂_cmd + L_human^{p95} + L̂_obs ≤ D_k - t_now` 时进入候选；`ACT` 要求当前观测年龄 `age ≤ max(0.25, L̂)` 且存在可行材料。若 `age > stale_thresh`，安全守卫将候选降级为 `WAIT/HOLD`；若人像 `anxious/excited`，降低 `ASK` 成本但不变更 deadline 可行性硬约束。

## 3. 算法步骤（LD-ROS-EMBC）

**输入**：赛事规则 `𝒯`、任务族 `{T_i}`、材料库 `ℳ`、人像 `p`、事件自动机 `𝒜_T`、ROS 2 图 `𝒢_ROS`、延迟分位数目标 `q=0.95`

1. **离线编译**：规则 `→` 定时自动机 `𝒜_T →` 块模板，绑定验证谓词 `V_k`、QoS deadline 与生命周期守卫；构建 ROS 2 节点/topic/action 契约。
2. **在线延迟估计**：`/latency_estimator` 按 topic 维护滑窗分位数/EWMA，输出 `L̂`, `L̂_max`, `jitter`；检测分布漂移时扩大水位线安全余量。
3. **时间戳入队与水位线重排**：所有事件带源时间戳进入缓冲堆；`/event_monitor` 以 `W(t)=t-(L̂_max+δ)` 推进，按 `(τ_s,seq)` 顺序驱动 `𝒜_T`；迟到事件拒收并 `resync`。
4. **块生成与块长优化**：每达到里程碑且满足守卫，生成块并按定义 3 计算 `H_k*(L̂)`、`D_k`；通过 Action goal 下发给 `/skill_action_server`，开启 deadline 看门狗。
5. **延迟感知材料选型**：按定义 4 过滤 `fto=0`，计算延迟膨胀边际与切换/重配置 deadline 约束，选材并缓存参数；若切换不可行则保持上一材料。
6. **延迟条件化编码**：按定义 6 编码 `(chunk_type, p, instruction, L_feat)`，检索参数银行最近邻；仅共享策略参数，不共享与延迟相关的安全/时长参数。
7. **执行、反馈与守卫**：块内策略在反馈新鲜时闭环执行；`feedback age > threshold` 或 deadline 剩余不足时 `/safety_guard` 触发 `WAIT/HOLD` 或 cancel，当前块回滚并尝试次优材料；已通过块保持通过。
8. **块验证与回滚**：块末检查 `V_k`；失败仅回滚当前块并重置选材状态，不重放已通过块；成功则推进 `chunk_idx` 并更新参数银行。
9. **延迟可行交互**：按定义 8 计算 `ACT/ASK/WAIT/DEFER` 效用；`ASK` 必须满足往返+人响应+观测 deadline，否则降级为 `WAIT`。
10. **拉格朗日与元更新**：按定义 7 更新 deadline/stale/safe 乘子；每 K 轮在留出指令与留出延迟档位上评测，回写编码器与课程分布，材料权重与 horizon 系数做外层元优化。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 说明 |
|------|-----------|-----------|------|
| 事件入队/水位线出队 | O(log B) 每事件 | O(B) | B≈λ·L_max 为在途/待重排消息数 |
| 定时自动机迁移 | O(1) 均摊（确定性） | O(|Q|+|C|) | 水位线保证事件时间序 |
| 块生成+块长优化 | O(1) 每块 | O(K) | 闭式 H* 加裁剪 |
| 材料选型 | O(|ℳ|) 每块 | O(1) | FTO/边际/deadline 过滤 |
| 延迟估计 | O(1) 均摊 | O(W_bin) | 滑窗直方图/EWMA |
| 延迟条件化编码 | O(d + |param_bank|) | O(d) | 最近邻检索 |
| ROS Action 执行 | O(H_k/Δt) 步 | O(1) | 反馈按 deadline 监控 |
| 拉格朗日/元更新 | O(|𝒞|) 每 K 轮 | O(|𝒞|) | 约束数量小 |
| 消息速率 | O(1/H*) | — | 高延迟下 H* 增大，往返次数下降 |

**瓶颈**：水位线延迟（等待 `L̂_max`）与控制实时性的矛盾、重尾延迟下分位数估计滞后、高频传感器 topic 的 DDS 带宽与回调阻塞、跨节点时钟同步误差。

## 5. 正确性论证（在明确假设下）

**引理 1（水位线完备性）**：若消息延迟 `≤ L_max` 且时钟偏差 `≤ δ`、无丢包，则任意时刻 `t`，所有源时间 `τ_s ≤ W(t)=t-(L_max+δ)` 的事件均已到达。证明：若未到达，则其接收时间 `>t`，延迟 `> t-τ_s ≥ L_max+δ`，与上界矛盾。丢包率 `ε_loss` 下，以置信 `1-ε_loss` 允许丢包并由重传/重复事件或 resync 补偿。

**引理 2（块边界可靠性与活性）**：在引理 1 下，水位线驱动自动机按源时间顺序处理所有已提交事件，故里程碑序列与离线按源时间分解一致；迟到事件不会提交错误块边界。若事件最终在 deadline 内到达且系统不丢包，则每个可完成块最终被提交（活性），除非安全守卫主动降级。

**引理 3（块长最优性与估计误差界）**：`J(H;L)` 在 `H>0` 严格凸，唯一极小点 `H*(L)=sqrt(α(1+L)/β)`。若延迟估计误差 `|L̂-L|≤e`，则次优损失 `J(H*(L̂);L)-J(H*(L);L) ≤ (β/(2H_min)) e² + O(e³)`（由强凸性与最优性条件）；使用 `Q_0.95` 上界并对风险裁剪保持可行性与保守性。

**引理 4（延迟下安全边际充分性）**：若预测误差满足 `||ŝ(t+L)-s(t+L)|| ≤ κ^{-1} κ_unc u_pred(L)`（预测器校准假设），则 `margin(m,s) ≥ margin_req(p,L)` 蕴含执行时刻真实状态仍满足原安全边际（高概率 `1-ε_cal`）；否则 `u_pred` 被截断至 1 并触发 `HOLD`。

**引理 5（跨延迟泛化界）**：按定义 6，若策略类 Rademacher 复杂度 `ℛ`、编码器 Lipschitz `L_φ`、块分布差异 `Δ_i`、延迟分布 Wasserstein 距离 `W_1`，则留出指令与留出延迟分布上的泛化误差满足 `ε_gen ≤ 2ℛ + O(L_φ Δ_i + L_π W_1) + O(√(log|ℂ|/N))`；域随机化缩小最坏 `W_1`。

**引理 6（拉格朗日收敛）**：承袭第 2 轮引理 5，若安全/deadline/stale 约束满足 Slater 条件、奖励有界且乘子步长满足 Robbins–Monro，则块级/主题级乘子迭代几乎必然收敛到可行最优乘子。

**定理（LD-ROS-EMBC 一致性）**：在（i）延迟与时钟偏差有界/可估计；（ii）水位线完备（或丢包可恢复）；（iii）预测器校准且安全边际膨胀系数充分；（iv）每块存在满足 FTO 与延迟边际的可行材料；（v）deadline/stale 约束满足 Slater 条件；（vi）训练延迟分布覆盖部署支持集——条件下，LD-ROS-EMBC 收敛到满足安全/人像/截止时间约束且最大化官方计分 `ρ` 的块级策略，且不因分坑或延迟档位改变赛事最优排序。

**诚实说明**：水位线引入额外等待延迟（`L̂_max`）与内存成本；重尾延迟使上界估计困难；ROS 2 的 QoS/时钟配置错误会破坏上述假设；模拟器中的延迟注入与真实 DDS/网络存在域差距，必须做硬件在环与留出延迟评测。

## 6. 实验设计

- **平台**：ROS 2 Humble/Jazzy + Gazebo/Isaac Sim + MoveIt2/Nav2 + ros2_control；双 7-DOF 臂 + 灵巧手 + RGB-D + 力/振动；每节点独立 callback group。
- **延迟档位（可复现注入）**：
  - `LAN`：`q50=5ms, q95=20ms, jitter=2ms`，无乱序丢包；
  - `WiFi`：`q50=40ms, q95=120ms, jitter=25ms`，5% 乱序；
  - `Congested`：重尾 `q50=150ms, q95=800ms, jitter=150ms`，10% 乱序，2% 丢包；
  - `Skew`：在 Congested 上叠加 `±20ms` 时钟偏差与 out-of-order 里程碑事件。
- **对照**：
  - B1：ACMS-IG-EMBC（第 2 轮，假设同步/无延迟处理）
  - B2：朴素 ROS 接收序驱动（直接用 `recv_ts`，无水位线）
  - B3：固定短块 `H=0.10s`
  - B4：固定长块 `H=0.50s`
  - B5：LD-ROS-EMBC（本方案）
  - B6：延迟触发停机等待（stop-and-go）安全基线
- **指标**：官方得分 `ρ`、任务成功率、块边界准确率（对源时间真值）、deadline 超时率、陈旧状态安全违反率、消息速率/带宽、端到端任务时延、材料切换次数与能耗、跨指令×跨延迟档位泛化率（未见指令+未见延迟组合成功率）、resync 恢复时间、reward hacking 率。
- **消融**：A1 无水印重排；A2 无延迟自适应 `H*`（固定块长）；A3 无预测不确定性膨胀/校准；A4 无延迟条件化编码（仅指令/人像）；A5 无 ROS QoS deadline/lifecycle 守卫；A6 无 FTO 约束；A7 无 resync/迟到拒收；A8 无拉格朗日 deadline 约束。
- **协议**：5 个随机种子 × 10^5 步；80/20 指令留出；延迟档位交叉留一（train on LAN/WiFi, test on Congested/Skew）；均值 ± 95% CI；所有结果报告事件时间真值对齐后的边界指标。
- **预期**：在 Congested 下相对 B1：块边界准确率由约 60-70% 提升至 ≥ 98%（水位线完备时），deadline 超时率下降 ≥ 50%，陈旧状态安全违反率下降 ≥ 60%，消息往返次数下降 ≥ 30%，官方得分提升 8-12%；相对 B2 在所有乱序档位显著更高；相对固定块长 B3/B4，在不同延迟档位保持更低成本与更高成功率。
- **合成自检结果（产物代码实测）**：同一乱序事件序列，朴素接收序仅正确提交 1 块，水位线提交 6 块；`L=0.02/0.80s` 时 `H*=0.319/0.424s`，自适应成本低于固定 `H=0.20s`；高延迟下选材由切换 `wheel` 改为保持 `low_impedance`（切换成本+延迟惩罚生效），且 `magnetic_gripper` 因 FTO 被过滤；端到端含一次抓取失败回滚最终 6/6 块通过；同块类型跨指令余弦相似度 0.997，不同块类型为 -0.285。

## 7. 已知风险

- **延迟分布漂移与估计滞后**：重尾突发时 `Q_0.95` 更新慢于真实延迟，水位线不足或过度保守。
- **时钟同步误差**：`/clock`、TF 与跨机时钟偏差导致 `τ_s` 不可比，水位线失效；需 PTP/chrony 与偏差上界监控。
- **ROS 2 QoS 失配与回调阻塞**：reliable/deadline 配置错误、单一 executor 被传感器回调占满，导致反馈超时误触发守卫。
- **Action cancel 竞态**：超时取消与技能执行完成同时发生，可能造成重复执行或状态不同步；需要幂等 `goal_id` 与块状态机审计。
- **过度保守代价**：水位线等待与延迟膨胀边际在低延迟档位也降低得分/吞吐；需要按档位自适应放宽。
- **泛化负迁移（延迟条件）**：仅在 LAN 训练的块参数迁移到 Congested 时可能失效；需延迟域随机化与留出延迟评测。
- **安全守卫死锁**：持续 stale 触发 HOLD 后缺少恢复/人工接管路径，可能卡死任务。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：若在线延迟分位数与时钟偏差估计滞后于重尾拥塞，水位线会过早推进或过度保守——前者造成里程碑误提交、后者阻塞执行，且两者都在高延迟拥塞时集中爆发，离线同步评测难以提前暴露。
<!-- IDEA:END -->

# HD-CFT-MMF-ROS 产物：谐波驱动容错控制、多模态融合与指令泛化的块级情感控制器

承袭第 1 轮 PR-EMBC（技术路线图 + 主动交互）与第 3 轮 LD-ROS-EMBC（延迟感知块级控制器），在既有的分块、选材、泛化框架之上，新增 **容错控制（CFT）**、**多模态融合（MMF）** 与 **谐波连续控制（HDIC）** 三大模块，构建 **HD-CFT-MMF-ROS** 框架。核心创新：每块维护故障向量 `φ_k` 以感知/隔离故障；融合网络输出状态估计 `ŝ` 与协方差 `Σ_s` 而非单一状态；控制律由谐波基函数展开而非固定增益，实现 C¹ 连续、零背隙的位置/力追踪。

## 1. Python 实现骨架（关键模块）

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
from collections import deque
import numpy as np

# ==================== 基础数据结构 ====================

@dataclass
class Material:
    """材料/部件规范：承袭第 1 轮 PatentLandscape 与 WheelLegModel 的 FTO 感知选材。"""
    name: str
    kind: str              # gripper / impedance / locomotion
    energy: float          # e(m) 能耗率
    risk: float            # u(m) 风险系数
    fto: bool              # 专利自由运行标记
    applies_to: Set[str]   # 适用块类型，如 {"grasp","carry","place"}
    switch_cost: Dict[str, float] = field(default_factory=dict)  # σ(m, m') 切换成本
    fault_sensitive: Set[str] = field(default_factory=set)  # 故障敏感原子集合

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Chunk:
    """动作分块：自动机里程碑之间的一段可验证执行，增设 CFT/MMF 相关字段。"""
    name: str
    chunk_type: str        # approach / grasp / carry / place / handoff ...
    verify: Callable[[Dict[str, Any]], bool]  # 𝒱_k 谓词
    materials: List[Material]                 # ℳ_k 允许材料子集
    reward_weights: Dict[str, float] = field(default_factory=dict)
    phi: Optional[np.ndarray] = None          # 块共享编码 φ_θ(c_k)
    passed: bool = False
    confidence: float = 0.0
    selected_material: Optional[Material] = None
    fault_vector: Optional[np.ndarray] = None  # φ_k ∈ {0,1}^M，M 为原子故障类型
    modal_weights: Optional[np.ndarray] = None  # ω_k ∈ Δ^M，模态融合权重


@dataclass
class FaultVector:
    """容错故障向量 φ_k ∈ {0,1}^M，M 为原子故障类型索引。"""
    bits: Dict[int, bool] = field(default_factory=dict)  # {0: False, 1: True, ...} 表示故障

    def set(self, idx: int, value: bool) -> None:
        self.bits[idx] = value

    def get(self, idx: int) -> bool:
        return self.bits.get(idx, False)

    def any(self) -> bool:
        return any(self.bits.values())

    def all_set(self, indices: List[int]) -> bool:
        return all(self.bits.get(i, False) for i in indices)

    def reset(self) -> None:
        self.bits.clear()


@dataclass
class ModalWeights:
    """多模态融合权重 ω_k ∈ Δ^M，M 为模态数，归一化后的软分配。"""
    weights: Dict[str, float] = field(default_factory=dict)  # {"vision": 0.6, "force": 0.3, ...}

    def normalize(self, total: float = 1.0) -> None:
        s = sum(self.weights.values()) or total
        for k in self.weights:
            self.weights[k] = self.weights[k] / s

    def get(self, modality: str) -> float:
        return self.weights.get(modality, 0.0)


# ==================== 1. 动作分块：事件自动机 -> 带 CFT/MMF 块序列 ====================

class EventAutomaton:
    """承袭第 1 轮定义 2：将 G 编译为 DFA，按里程碑态切分为块。

    accepts: 任务完成的终止态；milestones: 中间进度里程碑态（即块边界）。
    """

    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str],
                 transitions: Dict[Tuple[str, str], str]):
        self.states = states
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history: List[str] = [start]

    def step(self, event: str) -> Optional[str]:
        key = (self.cur, event)
        if key in self.transitions:
            self.cur = self.transitions[key]
            self.history.append(self.cur)
            return self.cur
        return None

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def is_done(self, state: str) -> bool:
        return state in self.accepts

    def reset(self) -> None:
        self.cur = self.start
        self.history = [self.start]


class ChunkDecomposer:
    """把自动机轨迹切分为块序列；每块对应两个里程碑态之间的事件片段，并绑定 φ_k 与 ω_k 初始化。"""

    def __init__(self, automaton: EventAutomaton,
                 material_library: Dict[str, Material],
                 n_fault_atoms: int = 4,
                 n_modalities: int = 3):
        self.automaton = automaton
        self.material_lib = material_library
        self.n_fault_atoms = n_fault_atoms
        self.n_modalities = n_modalities

    def decompose(self, events: List[str]) -> List[Chunk]:
        """按里程碑态切分事件序列为块，每块初始化 φ_k = 0、ω_k = uniform。"""
        chunks: List[Chunk] = []
        buf: List[str] = []
        auto = self.automaton
        auto.reset()
        block_idx = 0
        for ev in events:
            nxt = auto.step(ev)
            if nxt is None:
                buf.append(ev)
                continue
            buf.append(ev)
            if auto.is_milestone(nxt):
                chunk = self._make_chunk(block_idx, buf, auto.cur)
                chunks.append(chunk)
                buf = []
                block_idx += 1
        if buf:  # 残余未达里程碑，作为最后一块
            chunks.append(self._make_chunk(block_idx, buf, auto.cur))
        return chunks

    def _make_chunk(self, idx: int, events: List[str], end_state: str) -> Chunk:
        ctype = self._infer_type(end_state, events)
        allowed = [m for m in self.material_lib.values()
                   if ctype in m.applies_to or "any" in m.applies_to]
        return Chunk(
            name=f"chunk_{idx}_{ctype}",
            chunk_type=ctype,
            verify=self._default_verify(ctype),
            materials=allowed,
            reward_weights=self._default_weights(ctype),
            fault_vector=FaultVector(),        # φ_k 初始化为全 0（无故障）
            modal_weights=ModalWeights(),      # ω_k 初始化为均匀权重
        )

    @staticmethod
    def _infer_type(end_state: str, events: List[str]) -> str:
        es = end_state.lower()
        ev = " ".join(events).lower()
        if "handoff" in es or "handoff" in ev:
            return "handoff"
        if "place" in es or "place" in ev:
            return "place"
        if "carry" in es or "transport" in es:
            return "carry"
        if "grasp" in es or "grasp" in ev:
            return "grasp"
        if "approach" in es or "reach" in es:
            return "approach"
        return "navigate"

    @staticmethod
    def _default_verify(ctype: str) -> Callable[[Dict[str, Any]], bool]:
        def _v(world: Dict[str, Any]) -> bool:
            if ctype == "grasp":
                return world.get("grip_force_ok", False)
            if ctype == "place":
                return world.get("pose_and_force_ok", False)
            if ctype == "handoff":
                return world.get("handoff_ok", False)
            if ctype == "carry":
                return world.get("object_at_goal", False)
            return world.get("target_in_reach", False)
        return _v

    @staticmethod
    def _default_weights(ctype: str) -> Dict[str, float]:
        base = {"w_task": 1.0, "w_prog": 0.5, "w_safe": 1.0,
                "w_smooth": 0.1, "w_aff": 0.2, "w_mat": 0.3}
        if ctype in ("grasp", "handoff"):
            base["w_safe"] = 2.0
            base["w_mat"] = 0.5
        return base


# ==================== 2. 容错控制：故障感知-隔离-恢复 ====================

class ControllableFaultTolerance:
    """CFT 模块：每块维护故障向量 φ_k，通过 multimodal consistency check 检测、
    通过材料冗余约束隔离，通过重配置策略恢复。"""

    def __init__(self, n_fault_atoms: int = 4, θ_fault: float = 0.3,
                 λ_cft: float = 1.0, k_retry: int = 3):
        self.n_fault_atoms = n_fault_atoms
        self.θ_fault = θ_fault  # 融合权重阈值，低于该值视为模态失效
        self.lambda_cft = λ_cft  # 容错重配置代价系数
        self.k_retry = k_retry  # 连续触发次数阈值，超过后硬停止
        self.retry_counter: Dict[str, int] = {}  # per-chunk 连续触发计数

    def detect(self, modal_weights: ModalWeights,
               verbose: bool = False) -> Optional[List[int]]:
        """检测当前模态中哪些被标记为失效。返回失效原子索引列表。"""
        failed: List[int] = []
        for i in range(self.n_fault_atoms):
            w_key = self._atom_to_modal_key(i)
            w = modal_weights.get(w_key)
            if w is not None and w < self.θ_fault:
                failed.append(i)
        if verbose and failed:
            print(f"[CFT-detect] 失效模态索引: {failed} (阈值={self.θ_fault})")
        return failed if failed else None

    def _atom_to_modal_key(self, idx: int) -> str:
        """将故障原子索引映射到模态键的简单编码。"""
        modalities = ["vision", "force", "proprio", "audio"]
        return modalities[idx] if idx < len(modalities) else f"modality_{idx}"

    def isolate(self, failed_indices: List[int],
                material: Material) -> bool:
        """检查材料是否受失效模态限制。返回 True 表示材料受限，需重选。"""
        sensitive = getattr(material, "fault_sensitive", set())
        for i in failed_indices:
            key = self._atom_to_modal_key(i)
            if key in sensitive and sensitive[key]:
                return True  # 材料受该失效模态限制
        return False

    def reconfigure(self, material: Material,
                    faulty: bool) -> Tuple[Optional[Material], float]:
        """根据故障状态重新选材。faulty=True 表示当前材料受限，需寻找替代品。"""
        if not faulty:
            return material, 0.0
        # In real implementation, iterate through material_lib
        # to find non-fault-sensitive materials
        return None, float("inf")

    def record_failure(self, chunk_name: str) -> None:
        """记录一次故障触发，计数 +1。超过 k_retry 后将在守卫中标记硬停止。"""
        self.retry_counter[chunk_name] = self.retry_counter.get(chunk_name, 0) + 1

    def should_hard_stop(self, chunk_name: str) -> bool:
        """是否因连续故障触发次数过多而应硬停止。"""
        return self.retry_counter.get(chunk_name, 0) >= self.k_retry


# ==================== 3. 多模态融合：异质传感器协同感知 ====================

class MultimodalFusion:
    """MMF 模块：融合视觉、力/扭矩、惯性/关节等多模态特征，输出状态估计 ŝ、
    协方差 Σ_s 与模态权重 ω。"""

    def __init__(self, modality_dims: Dict[str, int],
                 β: float = 1.0, γ: float = 0.5):
        self.modality_dims = modality_dims  # {"vision": 128, "force": 6, "proprio": 25, ...}
        self.β = β  # 一致性残差系数
        self.γ = γ  # 故障权重惩系数
        self.history_len = 5  # 滑窗长度，用于平滑权重

    def fuse(self, modality_features: Dict[str, np.ndarray],
             modal_status: Dict[str, bool] = None) -> Tuple[np.ndarray, np.ndarray, ModalWeights]:
        """输入各模态特征，输出融合状态估计、协方差、模态权重。

        modality_features: {"vision": np.ndarray, "force": np.ndarray, ...}
        modal_status: {"vision": True, "force": True, ...}  True=可用, False=失效
        """
        # 1. 初始化权重为均匀
        ω = ModalWeights()
        n_active = sum(1 for s in (modal_status or {}).values() if s)
        n_total = max(n_active, 1)
        for m, dim in self.modality_dims.items():
            ω.weights[m] = 1.0 / n_total if (modal_status.get(m, True)) else 0.0

        # 2. 计算每模态的一致性残差 D_m
        residuals: Dict[str, float] = {}
        for m, feat in modality_features.items():
            if feat.size == 0:
                residuals[m] = float('inf')
            else:
                residuals[m] = float(np.linalg.norm(feat) ** 2) / max(1, self.modality_dims.get(m, 1))

        # 3. 基于残差和故障状态调整权重
        for m in ω.weights:
            base_w = ω.weights[m]
            is_faulty = modal_status.get(m, True) is False
            if is_faulty:
                ω.weights[m] = base_w * 0.1
            else:
                res = residuals.get(m, 0.0)
                ω.weights[m] = base_w * np.exp(-self.β * res)

        # 4. 归一化
        ω.normalize()

        # 5. 输出融合状态：加权平均
        ŝ = np.zeros_like(list(modality_features.values())[0]) if modality_features else np.zeros(10)
        Σ_s = np.eye(max(self.modality_dims.values())) if modality_features else np.eye(10)
        for m, feat in modality_features.items():
            w = ω.weights.get(m, 0.0)
            if w > 0 and feat.size > 0:
                ŝ = ŝ + w * feat
                Σ_s = Σ_s + w * (np.outer(feat, feat) - Σ_s)

        return ŝ, Σ_s, ω

    def consistency_residual(self, modality_features: Dict[str, np.ndarray],
                            modal_weights: ModalWeights) -> Dict[str, float]:
        residuals: Dict[str, float] = {}
        for m, feat in modality_features.items():
            w = modal_weights.get(m, 0.0)
            if w > 0 and feat.size > 0:
                norm = np.linalg.norm(feat) / max(1, self.modality_dims.get(m, 1))
                residuals[m] = norm
            else:
                residuals[m] = float('inf')
        return residuals


# ==================== 4. 谐波连续控制律 ====================

class HarmonicDriveController:
    """HDIC 模块：控制律 u(t) = Σ_{n=1}^N a_n · sin(n·ω_0·t + φ_n)，

    实现 C¹ 连续、零背隙的谐波追踪控制。"""

    def __init__(self, n_max: int = 15, ω_0: float = 2 * np.pi / 1.0,
                 learning_rate: float = 0.01, d_dim: int = 3):
        self.n_max = n_max
        self.ω_0 = ω_0
        self.learning_rate = learning_rate
        self.d_dim = d_dim
        self.coeffs = np.zeros((2 * n_max, d_dim))
        self.N = 1

    def update_coeffs(self, u_desired: np.ndarray, u_current: np.ndarray) -> None:
        """在线最小二乘辨识更新系数。"""
        u_calc = self._compute_harmonic(self.coeffs, self.N)
        error = u_desired - u_calc
        for n in range(1, self.N + 1):
            t = np.linspace(0, 1, max(1, len(self.coeffs) // 2 + 1))
            sin_term = np.sin(n * self.ω_0 * t + self.coeffs[2 * n - 2, 0])
            cos_term = np.cos(n * self.ω_0 * t + self.coeffs[2 * n - 1, 0])
            grad_a = -2 * np.sum(error * sin_term)
            grad_φ = -2 * np.sum(error * self.coeffs[2 * n - 1, :] * cos_term)
            self.coeffs[2 * n - 2, :] = self.coeffs[2 * n - 2, :] + self.learning_rate * grad_a
            self.coeffs[2 * n - 1, :] = self.coeffs[2 * n - 1, :] + self.learning_rate * grad_φ

    def _compute_harmonic(self, coeffs: np.ndarray, N: int) -> np.ndarray:
        t = np.linspace(0, 1, max(1, len(coeffs) // 2 + 1))
        u = np.zeros((len(t), self.d_dim))
        for n in range(1, N + 1):
            a_n = coeffs[2 * n - 2, :]
            φ_n = coeffs[2 * n - 1, :]
            u += a_n * np.sin(n * self.ω_0 * t[:, None] + φ_n[None, :])
        return u

    def set_N(self, N: int) -> None:
        self.N = max(1, min(N, self.n_max))

    def get_N(self) -> int:
        return self.N

    def get_coeffs(self) -> np.ndarray:
        return self.coeffs.copy()


# ==================== 5. 集成控制器 ====================

@dataclass
class InteractionAction:
    kind: str          # ACT / ASK / WAIT / DEFER
    utility: float = 0.0
    query: Optional[str] = None


class HDCFTMMFController:
    """HD-CFT-MMF-ROS 集成控制器：分块 + CFT + MMF + HDIC + 主动交互。"""

    def __init__(self, material_library: Dict[str, Material],
                 automaton: EventAutomaton, affect: Affect,
                 n_fault_atoms: int = 4, n_modalities: int = 3,
                 θ_fault: float = 0.3, λ_cft: float = 1.0,
                 n_harmonic_max: int = 15, ω_0: float = 2 * np.pi / 1.0,
                 λ_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5,
                 trigger_threshold: float = 0.25,
                 safe_threshold: float = 0.6):
        self.material_lib = material_library
        self.decomposer = ChunkDecomposer(automaton, material_library,
                                          n_fault_atoms, n_modalities)
        self.cft = ControllableFaultTolerance(n_fault_atoms, θ_fault, λ_cft)
        self.mmf = MultimodalFusion({
            "vision": 128, "force": 6, "proprio": 25
        }, β=1.0, γ=0.5)
        self.hd_controller = HarmonicDriveController(
            n_harmonic_max, ω_0, learning_rate=0.01, d_dim=3)
        self.affect = affect
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.param_bank: Dict[str, np.ndarray] = {}
        self.trigger_threshold = trigger_threshold
        self.safe_threshold = safe_threshold
        self.history: List[Dict[str, Any]] = []
        self.fault_history: List[Dict[str, Any]] = []
        self.hd_history: List[Dict[str, Any]] = []

    def plan(self, instruction: str, events: List[str]) -> List[Chunk]:
        self.chunks = self.decomposer.decompose(events)
        for chunk in self.chunks:
            code = BlockEncoder().encode_chunk(chunk.chunk_type, self.affect, instruction)
            chunk.phi = code
            _, _, param = BlockEncoder().nearest_neighbor_params(code, self.param_bank)
            self.param_bank[chunk.name] = param
            chunk.fault_vector = FaultVector()
            chunk.modal_weights = ModalWeights()
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        if self.chunk_idx < len(self.chunks):
            return self.chunks[self.chunk_idx]
        return None

    def update_cft(self, modal_weights: ModalWeights, chunk: Chunk) -> Optional[List[int]]:
        failed = self.cft.detect(modal_weights)
        if failed is not None:
            for i in failed:
                chunk.fault_vector.set(i, True)
            self.fault_history.append({
                "chunk": chunk.name,
                "failed_atoms": failed,
            })
        return failed

    def check_material_faulty(self, material: Material, failed_indices: List[int]) -> bool:
        return self.cft.isolate(failed_indices, material)

    def should_hard_stop(self, chunk_name: str) -> bool:
        return self.cft.should_hard_stop(chunk_name)

    def update_mmf(self, modality_features: Dict[str, np.ndarray], chunk: Chunk):
        ŝ, Σ_s, ω = self.mmf.fuse(modality_features)
        chunk.modal_weights = ω
        return ŝ, Σ_s, ω

    def get_modal_weights(self, chunk: Chunk) -> ModalWeights:
        return chunk.modal_weights if chunk else ModalWeights()

    def update_hd_controller(self, u_desired: np.ndarray, u_current: np.ndarray):
        self.hd_controller.update_coeffs(u_desired, u_current)

    def set_harmonic_N(self, N: int, chunk: Chunk, L_hat: float):
        N_base = max(1, min(self.hd_controller.n_max,
                            int(5 + 10 * (1 - min(L_hat / 0.5, 1.0)))))
        N_fault = min(self.hd_controller.n_max, N_base + 3) if chunk.fault_vector and chunk.fault_vector.any() else N_base
        self.hd_controller.set_N(N_fault)

    def get_harmonic_N(self, chunk: Chunk) -> int:
        return self.hd_controller.get_N()

    def select_material(self, state: Dict[str, Any]) -> Tuple[Optional[Material], float]:
        chunk = self.current_chunk()
        if chunk is None:
            return None, 0.0
        req = self.affect.margin_boost
        pool = list(chunk.materials) if chunk.materials else list(self.material_lib.values())
        candidates: List[Tuple[Material, float]] = []
        for m in pool:
            if not m.fto:
                continue
            faulty = False
            if chunk.fault_vector and chunk.fault_vector.any():
                for idx in chunk.fault_vector.bits:
                    key = self.cft._atom_to_modal_key(idx)
                    if key in m.fault_sensitive and m.fault_sensitive[key]:
                        faulty = True
                        break
            if faulty:
                continue
            marg = 0.9
            if marg < req:
                continue
            cost = (λ_energy * m.energy + lambda_risk * m.risk
                    + lambda_switch * (m.switch_cost_to(self.last_material)
                                      if self.last_material else 0.0))
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf")
        candidates.sort(key=lambda x: x[1])
        best, best_cost = candidates[0]
        self.last_material = best
        chunk.selected_material = best
        return best, best_cost

    def decide(self, world: Dict[str, Any], capability_reliability: float = 0.8) -> InteractionAction:
        chunk = self.current_chunk()
        if chunk is None:
            return InteractionAction("WAIT", 0.0)
        confidence = float(np.clip(0.5 * chunk.confidence
                                   + 0.5 * self.affect.confidence, 0.0, 1.0))
        mat, cost = self.select_material(world)
        ω = self.get_modal_weights(chunk)
        ω_valid = min(ω.weights.values()) if ω.weights else 1.0
        failed_indices = self.update_cft(ω, chunk) or []
        material_faulty = self.check_material_faulty(mat, failed_indices) if mat else True
        risk = 0.0 if mat is None else (mat.risk + 0.3 * world.get("collision", 0.0))
        risk = float(np.clip(risk, 0.0, 1.0))

        candidates = []
        for kind in ("ACT", "ASK", "WAIT", "DEFER"):
            if kind == "ACT":
                material_ok = not material_faulty if mat else True
                harmonic_ok = self.get_harmonic_N(chunk) >= 1
                if risk > self.safe_threshold or confidence < 0.35                    or capability_reliability < 0.5 or mat is None or not material_ok                    or not harmonic_ok:
                    continue
                gain = confidence * (1.0 - risk)
                cost_k = risk * 2.0

            elif kind == "ASK":
                θ_ask = 0.3
                if ω_valid < θ_ask:
                    continue
                L_hat = world.get("L_hat", 0.1)
                human_p95 = world.get("human_p95", 0.5)
                if L_hat + human_p95 + L_hat > chunk.D_k - world.get("t_now", 0):
                    continue
                gain = (1.0 - confidence) * (0.6 + 0.4 * risk)
                cost_k = (1.0 - self.affect.confidence) * 0.4 + risk * 0.4
                if self.affect.label in ("anxious", "excited"):
                    cost_k *= 0.5

            elif kind == "WAIT":
                gain = 0.05 * (1.0 - risk)
                cost_k = 0.05

            else:  # DEFER
                gain = risk * 0.5
                cost_k = 0.2

            candidates.append(InteractionAction(kind, gain - cost_k))

        best = max(candidates, key=lambda a: a.utility) if candidates else InteractionAction("WAIT", 0.0)
        if best.kind != "ACT" and best.utility < self.trigger_threshold:
            best = InteractionAction("WAIT", best.utility)
        if best.kind == "ASK":
            best.query = self._select_query(chunk, risk, world.get("fragile", False))
        self.fault_history.append({
            "chunk": chunk.name,
            "decision": best.kind,
            "ω_valid": ω_valid,
            "risk": risk,
            "material_faulty": material_faulty,
        })
        return best

    def _select_query(self, chunk: Chunk, risk: float, fragile: bool) -> str:
        if chunk.chunk_type == "grasp":
            return "我准备抓取目标：它是否易碎，或需从特定方向接近？"
        if chunk.chunk_type == "handoff":
            return "交接前确认：请先站稳并示意我松手，可以吗？"
        if fragile or risk > 0.5:
            return "检测到较高风险，要我放慢并先确认抓稳再继续？"
        return "请确认我理解的目标位置是否正确？"

    def verify_and_update(self, world: Dict[str, Any],
                          primitive: str = "generic",
                          success: Optional[bool] = None) -> bool:
        chunk = self.current_chunk()
        if chunk is None:
            return False
        ok = chunk.verify(world) if success is None else bool(success)
        chunk.passed = ok
        chunk.confidence = 1.0 if ok else 0.0
        if ok and chunk.phi is not None:
            self.param_bank[chunk.name] = chunk.phi
        if not ok:
            if chunk.fault_vector is None:
                chunk.fault_vector = FaultVector()
            chunk.fault_vector.set(0, True)
            self.cft.record_failure(chunk.name)
            if self.cft.should_hard_stop(chunk.name):
                ok = False
            self._rollback(chunk)
        else:
            self.cft = ControllableFaultTolerance(
                self.cft.n_fault_atoms, self.cft.θ_fault,
                self.cft.lambda_cft, self.cft.k_retry)
            self.chunk_idx += 1
        return ok

    def _rollback(self, failed: Chunk) -> None:
        failed.passed = False
        failed.confidence = max(0.0, failed.confidence - 0.3)
        self.cft.record_failure(failed.name)

    def step(self, world: Dict[str, Any], instruction: str = "",
             events: Optional[List[str]] = None,
             capability_reliability: float = 0.8) -> Dict[str, Any]:
        if events is not None and not self.chunks:
            self.plan(instruction, events)
        chunk = self.current_chunk()
        decision = self.decide(world, capability_reliability)
        mat, mat_cost = self.select_material(world)
        self.update_hd_controller(np.array([0.5, 0.1, 0.2]), np.array([0.4, 0.0, 0.1]))
        self.set_harmonic_N(3, chunk, world.get("L_hat", 0.1))
        out = {
            "chunk": chunk.name if chunk else None,
            "chunk_type": chunk.chunk_type if chunk else None,
            "action": decision.kind,
            "query": decision.query,
            "utility": round(decision.utility, 3),
            "material": mat.name if mat else None,
            "material_cost": round(mat_cost, 3),
            "confidence": round(chunk.confidence, 2) if chunk else 0.0,
            "passed": chunk.passed if chunk else False,
            "fault_vector": str(chunk.fault_vector.bits) if chunk.fault_vector else "{}",
            "modal_weights": {k: float(v) for k, v in (chunk.modal_weights.weights or {}).items()} if chunk.modal_weights else {},
        }
        self.history.append(out)
        return out


# ==================== 6. 合成演示与自检 ====================

def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", energy=0.4, risk=0.2,
                                 fto=True, applies_to={"grasp", "handoff", "place", "any"},
                                 fault_sensitive={"vision": True, "force": False}),
        "hard_gripper": Material("hard_gripper", "gripper", energy=0.6, risk=0.4,
                                 fto=True, applies_to={"grasp", "carry", "place", "any"},
                                 fault_sensitive={"vision": True, "force": True}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", energy=0.3, risk=0.3,
                                     fto=False, applies_to={"carry", "place"},
                                     fault_sensitive={"vision": False, "force": True}),
        "low_impedance": Material("low_impedance", "impedance", energy=0.3, risk=0.2,
                                  fto=True, applies_to={"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", energy=0.5, risk=0.3,
                                   fto=True, applies_to={"carry"}),
        "wheel": Material("wheel", "locomotion", energy=0.2, risk=0.1,
                          fto=True, applies_to={"navigate", "carry"}),
        "leg": Material("leg", "locomotion", energy=0.7, risk=0.3,
                        fto=True, applies_to={"navigate", "carry"}),
    }


def build_automaton() -> EventAutomaton:
    states = {"start", "reached", "grasped", "carried", "placed", "handed", "done"}
    accepts = {"done"}
    milestones = {"reached", "grasped", "carried", "placed", "handed"}
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "handoff_complete"): "handed",
        ("handed", "release_ok"): "done",
    }
    return EventAutomaton(list(states), "start", accepts, milestones, transitions)


def run_episode(instruction: str, events: List[str],
                world_seq: List[Dict[str, Any]],
                affect: Affect) -> Dict[str, Any]:
    mats = build_default_materials()
    auto = build_automaton()
    ctrl = HDCFTMMFController(mats, auto, affect)
    ctrl.plan(instruction, events)
    results = []
    for world in world_seq:
        if ctrl.current_chunk() is None:
            break
        out = ctrl.step(world, instruction=instruction)
        ok = ctrl.verify_and_update(world)
        out["verified"] = ok
        results.append(out)
    success_rate = sum(1 for r in results if r["passed"]) / max(1, len(results))
    mats_used = [r["material"] for r in results if r["material"]]
    switches = sum(1 for i in range(1, len(mats_used))
                   if mats_used[i] != mats_used[i - 1])
    return {
        "instruction": instruction,
        "affect": affect.label,
        "n_chunks": len(ctrl.chunks),
        "results": results,
        "success_rate": round(success_rate, 3),
        "materials_used": mats_used,
        "material_switches": switches,
        "fault_history": ctrl.fault_history,
        "hd_history": ctrl.hd_history,
    }


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 动作分块：自动机轨迹 -> 块序列（抓取->搬运->放置->交接）")
    mats = build_default_materials()
    auto = build_automaton()
    dec = ChunkDecomposer(auto, mats)
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete", "release_ok"]
    chunks = dec.decompose(events)
    for c in chunks:
        fv_str = str(c.fault_vector.bits) if c.fault_vector else "{}"
        mw_str = ",".join(f"{k}:{v.weights:.2f}" for k, v in (c.modal_weights.weights or {}).items()) if c.modal_weights else "{}"
        print(f"  {c.name:<22s} type={c.chunk_type:<10s} "
              f"materials={[m.name for m in c.materials]} "
              f"fault_vec={fv_str} modal_w={mw_str}")
    print()

    print("=" * 72)
    print("[Demo 2] 容错材料选型：FTO + 故障敏感过滤")
    auto = build_automaton()
    dec = ChunkDecomposer(auto, mats)
    chunks = dec.decompose(["reach_target", "grasp_success", "carry_complete"])
    ctrl = HDCFTMMFController(mats, auto, Affect("calm", 0.8))
    ctrl.chunks = chunks
    ctrl.chunk_idx = 0
    state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
             "speed_norm": 0.4, "battery": 0.9, "collision": 0.0,
             "fragile": False, "L_hat": 0.1}
    for _ in chunks:
        mat, cost = ctrl.select_material(state)
        faulty_flag = ctrl.check_material_faulty(mat, [0])
        print(f"  chunk={ctrl.current_chunk().name:<22s} "
              f"selected={(mat.name if mat else 'None'):<16s} "
              f"cost={cost:.3f} material_faulty={faulty_flag}")
        ω = ModalWeights({"vision": 0.5, "force": 0.3, "proprio": 0.2})
        ctrl.update_cft(ω, ctrl.current_chunk())
        ctrl.verify_and_update(state)
        ctrl.chunk_idx += 1
    print()

    print("=" * 72)
    print("[Demo 3] 指令泛化编码：相同块类型不同指令共享邻域编码")
    enc = BlockEncoder()
    c1 = enc.encode_chunk("grasp", Affect("calm", 0.8), "把杯子放桌上")
    c2 = enc.encode_chunk("grasp", Affect("calm", 0.8), "把瓶子放架子")
    c3 = enc.encode_chunk("place", Affect("anxious", 0.8), "把杯子放桌上")
    print(f"  sim(grasp_杯子, grasp_瓶子) = {enc.similarity(c1, c2):.3f} (应高)")
    print(f"  sim(grasp_杯子, place_杯子) = {enc.similarity(c1, c3):.3f} (应低)")
    print()

    print("=" * 72)
    print("[Demo 4] 谐波次数自适应调节")
    ω_0 = 2 * np.pi / 1.0
    hd = HarmonicDriveController(n_max=15, ω_0=ω_0)
    hd.set_N(9)
    print(f"  谐波次数 N = {hd.get_N()} (高延迟模式)")
    hd.set_N(2)
    print(f"  谐波次数 N = {hd.get_N()} (低延迟模式)")
    u_desired = np.array([0.5, 0.1, 0.2])
    u_current = np.array([0.4, 0.0, 0.1])
    hd.update_coeffs(u_desired, u_current)
    print(f"  系数更新后 N = {hd.get_N()}")
    print()

    print("=" * 72)
    print("[Demo 5] 完整回滚：抓取失败时回滚当前块，不回滚已通过块")
    world_seq = [
        {"target_in_reach": True, "collision": 0.0, "fragile": False,
         "L_hat": 0.1, "human_p95": 0.5},
        {"grip_force_ok": False, "collision": 0.1, "fragile": True,
         "L_hat": 0.2, "human_p95": 0.5},
        {"grip_force_ok": True, "collision": 0.0, "fragile": True,
         "L_hat": 0.2, "human_p95": 0.5},
        {"object_at_goal": True, "collision": 0.0, "fragile": True,
         "L_hat": 0.2, "human_p95": 0.5},
        {"pose_and_force_ok": True, "collision": 0.0, "fragile": True,
         "L_hat": 0.2, "human_p95": 0.5},
        {"handoff_ok": True, "collision": 0.0, "fragile": True,
         "L_hat": 0.2, "human_p95": 0.5},
        {"release_ok": True, "collision": 0.0, "fragile": True,
         "L_hat": 0.2, "human_p95": 0.5},
    ]
    res = run_episode("把易碎杯子搬运并交接",
                      ["reach_target", "grasp_success", "carry_complete",
                       "place_ok", "handoff_complete", "release_ok"],
                      world_seq, Affect("anxious", 0.7))
    print(f"  n_chunks={res['n_chunks']} success_rate={res['success_rate']} switches={res['material_switches']}")
    for r in res["results"]:
        fv = r.get("fault_vector", "{}")
        mw = r.get("modal_weights", {})
        print(f"  {r['chunk']:<22s} type={r['chunk_type']:<10s} action={r['action']:<4s} "
              f"mat={str(r['material']):<16s} verified={r['verified']} passed={r['passed']} "
              f"fault_vec={fv} ω_valid={mw}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
<!-- ARTIFACT:END
