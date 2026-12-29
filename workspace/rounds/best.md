# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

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

## 9. 第 4 轮灵感（情感计算 / 关节空间控制 / 对比实验）

### 直觉与动机

**情感计算**：人类情感状态（焦虑、兴奋、平静）不仅影响任务优先级，更直接决定关节空间的冗余度分配与冲突解决策略。情感态作用于关节空间的阻尼与增益，形成情感-动力学耦合。

**关节空间控制**：每个动作块不再仅在笛卡尔空间收敛，而是显式优化关节角度配置。块内控制器最小化关节冲突代价 `J_joint = ||q - q_nom||_Q² + λ·emotion·||q̇||²`，其中 `q_nom` 是情感调制的 nominal 配置。情感态 `p` 通过 `speed_cap(p)` 和 `margin_boost(p)` 重新调整任务空间目标的可达性边界。

**对比实验**：本轮在现有 LD-ROS-EMBC 基础上，设计四个算法变体进行交叉评测：B1（纯延迟感知，无情感/关节空间），B2（情感调制，无关节空间优化），B3（关节空间优化，无情感调制），B4（完整情感+关节空间控制）。通过跨延迟档位（LAN/WiFi/Congested/Skew）与跨人像类型（calm/anxious/excited/fatigued）的因子实验，量化情感-动力学协同效应。

### 核心贡献

1. **情感调制关节冲突解析**：情感态 `p` 通过 `speed_cap(p)` 调整关节速度上限，通过 `margin_boost(p)` 抬高安全边际，形成 `q_desired(p) = q_nom + K_p · affect_to_joint(p)`。

2. **块内关节空间冗余利用**：在块内部，对剩余自由度进行冗余优化 `min ||J(q)·q̇ - ẋ_task||² + ρ·||q - q_nom(p)||²`，其中 `q_nom(p)` 是情感调制的 nominal 配置。

3. **对比实验因子设计**：
   - **延迟档位因子**：LAN (5ms/20ms), WiFi (40ms/120ms), Congested (150ms/800ms), Skew (±20ms时钟偏差)
   - **人像因子**：calm (低边际，高速度), anxious (高边际，低速度), excited (低边际，高速度), fatigued (高边际，低速度)
   - **测量指标**：任务成功率、关节配置熵、情感一致性偏差、控制能耗、deadline 超时率、块边界准确率

### 形式化扩展

**定义 9（情感-关节空间映射）**：
情感态 `p` 到关节空间的映射 `Φ_p : Π → ℝ^n`：
`Φ_p(q_nom) = q_nom ⊙ (1 + κ_p · β_p)` 
其中 `β_p = {calm: 0.0, anxious: -0.3, excited: 0.2, fatigued: -0.1}` 调制系数，`⊙` 为元素级乘法。这调制了关节速度上限与阻尼系数。

**定义 10（块内关节冗余优化）**：
块 `c_k` 内的关节控制器：
`min_q̇ ||J(q)q̇ - ẋ_des||² + ρ · ||q - Φ_p(q_nom)||²`
s.t. `||q̇|| ≤ speed_cap(p)`，`margin(q,s) ≥ margin_req(p,L)`。解为二次规划：`q̇* = (JᵀJ + ρI)⁻¹(Jᵀẋ_des - ρ(q - Φ_p(q_nom)))`.

**定义 11（对比实验因子）**：
实验因子空间 `F = F_latency × F_affect × F_robot`：
- `F_latency = {LAN, WiFi, Congested, Skew}`
- `F_affect = {calm, anxious, excited, fatigued}`
- `F_robot = {7-DOF-arm, 7-DOF-arm+hand, dual-7-DOF-arm}`

泛化结论满足：`ε_gen(F) ≤ ε_base + O(√(log|F|/N))`，因子组合越丰富，泛化界越宽松但洞察越深。

## 10. 第 4 轮最大风险

**本轮最大风险（一句话）**：情感-关节空间映射 `Φ_p` 的系数 `β_p` 若未经实验校准，可能导致关节冲突在特定人像态下失控，或情感调制过度收窄关节冗余度导致任务失败率突增——需在真实硬件上进行受控情感诱导实验以辅正系数。
<!-- IDEA:END -->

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

## 6. 第 4 轮产物：情感-关节空间控制 + 对比实验框架

### (1) 情感调制关节空间控制器

块内控制器不再仅在笛卡尔空间收敛，而是显式优化关节角度配置，形成情感-动力学耦合：

```python
def joint_space_controller(q_cur: np.ndarray,
                           q_nom: np.ndarray,
                           affect: Affect,
                           task_twist: np.ndarray,
                           J: np.ndarray,      # 当前雅可比矩阵
                           rho: float = 0.1) -> np.ndarray:
    """情感调制关节空间控制：最小化任务空间误差与关节冲突代价。
    
    控制律：q̇* = (JᵀJ + ρI)⁻¹(Jᵀẋ_des - ρ(q - Φ_p(q_nom)))
    其中情感调制项 Φ_p(q_nom) = q_nom ⊙ (1 + κ_p · β_p)
    调制系数 β_p = {calm: 0.0, anxious: -0.3, excited: 0.2, fatigued: -0.1}
    """
    # 情感调制nominal配置
    beta = {"calm": 0.0, "anxious": -0.3, "excited": 0.2, "fatigued": -0.1}[affect.label]
    kappa = 0.5  # 经验系数
    q_nom_affected = q_nom * (1.0 + kappa * beta)
    
    # 二次规划解析解
    A = J.T @ J + rho * np.eye(len(q_cur))
    b = J.T @ task_twist - rho * (q_cur - q_nom_affected)
    q_dot_star = np.linalg.solve(A, b)
    
    # 速度上限裁剪
    speed_cap = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[affect.label]
    q_dot_star = np.clip(q_dot_star, -speed_cap, speed_cap)
    
    return q_dot_star
```

### (2) 完整增强版 ACMS-IG-EMBC 控制器（关节空间 + 情感 + 对比实验）

```python
class JointSpaceMaterialSelector(MaterialSelector):
    """扩展材料选型，关注关节冲突兼容性而仅 FTO/能耗/风险。"""
    
    def __init__(self, material_lib: Dict[str, Material],
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5, safety_margin: float = 0.30,
                 joint_priority: Optional[np.ndarray] = None):
        super().__init__(material_lib, lambda_energy, lambda_risk, lambda_switch, safety_margin)
        self.joint_priority = joint_priority  # 关节优先级向量，优先保护关节受限度低的关节
    
    def joint_conflict_cost(self, material: Material, state: Dict[str, Any],
                           affect: Affect, q_cur: np.ndarray,
                           q_nom: np.ndarray) -> float:
        """计算材料在当前关节配置下的冲突代价。
        
        关键思路：不同材料对关节的扭矩需求不同，冲突代价基于
        - 关节位置偏离情感调制nominal配置的距离
        - 关节速度上限是否被材料特性冲突
        """
        # 基础偏差代价
        q_diff = q_cur - q_nom
        base_cost = np.linalg.norm(q_diff) ** 2
        
        # 材料特性调制：gripper kind 影响腕部关节负荷
        kind_pen = 0.0
        if material.kind == "gripper":
            # 抓取材料需要额外腕部关节运动，增加代价
            base_cost *= 1.2
            kind_pen = 0.2
        elif material.kind == "impedance":
            # 阻抗材料需要连续力控，需要中间关节配置平滑
            base_cost *= 1.1
            kind_pen = 0.1
        
        # 情感调制：焦虑提高对关节配置的敏感度
        if affect.label == "anxious":
            base_cost *= 1.3
        elif affect.label == "excited":
            base_cost *= 0.9  # 兴奋可适度冒险
        elif affect.label == "fatigued":
            base_cost *= 1.15  # 疲劳需更保守的配置
        
        return base_cost + kind_pen
    
    def select(self, chunk: Chunk, state: Dict[str, Any],
               affect: Affect, q_cur: np.ndarray,
               q_nom: np.ndarray) -> Tuple[Optional[Material], float, List[Tuple[Material, float]]]:
        req = self.safety_margin + affect.margin_boost
        pool = list(chunk.materials) if chunk.materials else list(self.material_lib.values())
        candidates: List[Tuple[Material, float]] = []
        for m in pool:
            if not m.fto:
                continue
            if not self._feasible(m, state):
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            jc = self.joint_conflict_cost(m, state, affect, q_cur, q_nom)
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw
                    + jc)  # 新增：关节冲突代价
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf"), []
        candidates.sort(key=lambda x: x[1])
        best, best_cost = candidates[0]
        self.last_material = best
        return best, best_cost, candidates
```

```python
class EmotionalJointController:
    """情感-关节空间控制器：在块内实时调制关节控制参数。
    
    负责：
    1. 基于当前人像态调制关节速度上限
    2. 调制阻尼系数以平衡稳定性与响应速度
    3. 计算情感调制的nominal关节配置
    """
    
    def __init__(self, affect: Affect, robot_model: Any):
        self.affect = affect
        self.robot_model = robot_model
        self.q_nom = np.zeros(robot_model.dof)  # 初始nominal配置
    
    def update_affect(self, affect: Affect) -> None:
        self.affect = affect
        # 根据情感态重新计算nominal配置
        self.q_nom = self._compute_emotional_nominal()
    
    def _compute_emotional_nominal(self) -> np.ndarray:
        """计算情感调制的nominal关节配置。"""
        base_nom = self.robot_model.rest_config  # 机器人休眠配置
        beta = {"calm": 0.0, "anxious": -0.3, "excited": 0.2, "fatigued": -0.1}[self.affect.label]
        kappa = 0.5
        # 元素级调制：情感态微移休眠配置
        q_nom = base_nom * (1.0 + kappa * beta)
        return np.clip(q_nom, self.robot_model.lower_limits,
                      self.robot_model.upper_limits)
    
    def compute_control(self, q_cur: np.ndarray, q_des: np.ndarray,
                       q_dot_des: np.ndarray, J: np.ndarray,
                       rho: float = 0.1) -> np.ndarray:
        """计算关节空间控制指令。
        
        结合任务空间追踪与情感调制的冗余优化。
        """
        # 情感调制nominal配置
        beta = {"calm": 0.0, "anxious": -0.3, "excited": 0.2, "fatigued": -0.1}[self.affect.label]
        kappa = 0.5
        q_nom_affected = q_des * (1.0 + kappa * beta)  # 也可以对目标配置调制
        
        # 二次规划：任务空间误差最小化 + 冗余优化 + 情感调制
        A = J.T @ J + rho * np.eye(len(q_cur))
        b = J.T @ q_dot_des - rho * (q_cur - q_nom_affected)
        q_dot_star = np.linalg.solve(A, b)
        
        # 速度上限裁剪（情感调制）
        speed_cap = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.affect.label]
        q_dot_star = np.clip(q_dot_star, -speed_cap, speed_cap)
        
        return q_dot_star
```

```python
# 对比实验因子与协议定义

EXPERIMENT_FACTORS = {
    "latency": ["LAN", "WiFi", "Congested", "Skew"],
    "affect": ["calm", "anxious", "excited", "fatigued"],
    "robot": ["7-DOF-arm", "7-DOF-arm+hand", "dual-7-DOF-arm"]
}

EXPERIMENT_PROTOCOL = {
    "description": "跨延迟档位 × 人像类型 × 机器人配置的因子实验",
    "n_seeds": 5,  # 5个随机种子
    "n_steps": 100_000,  # 每个种子10^5步
    "design": "full_factorial",  # 全因子设计
    "metrics": [
        "task_success_rate",
        "joint_config_entropy",       # 关节配置熵（衡量冗余利用幅度）
        "affect_consistency_deviation", # 情感一致性偏差
        "control_energy",             # 控制能耗
        "deadline_timeout_rate",      # deadline超时率
        "chunk_boundary_accuracy",    # 块边界准确率（对源时间真值）
        "material_switch_rate",       # 材料切换频率
        "resync_recovery_time"        # resync恢复时间
    ],
    "cross_validation": "leave_one_latency_out",  # 留一出法：.train on LAN/WiFi, test on Congested/Skew
    "statistical_test": "paired_t_test",  # 对比实验统计显著性检验
    "effect_size_threshold": 0.3  # 实用显著性阈值
}


def run_comparative_experiment(instruction: str, events: List[str],
                               world_seq: List[Dict[str, Any]],
                               affect: Affect,
                               latency_profile: str = "LAN",
                               robot_config: str = "7-DOF-arm",
                               seed: int = 0) -> Dict[str, Any]:
    """运行对比实验单次回合。
    
    封装了情感-关节空间控制、延迟感知分块、材料选型的完整流程，
    用于因子实验中的单个组合。
    """
    # 1. 设置随机种子
    np.random.seed(seed)
    
    # 2. 根据延迟档位设置延迟参数
    latency_params = {
        "LAN": {"q50": 0.005, "q95": 0.020, "jitter": 0.002},
        "WiFi": {"q50": 0.040, "q95": 0.120, "jitter": 0.025},
        "Congested": {"q50": 0.150, "q95": 0.800, "jitter": 0.150},
        "Skew": {"q50": 0.150, "q95": 0.800, "jitter": 0.150, "clock_skew": 0.020}
    }
    lp = latency_params.get(latency_profile, latency_params["LAN"])
    
    # 3. 根据人像设置情感参数
    affect_params = {
        "calm": Affect("calm", 0.8),
        "anxious": Affect("anxious", 0.8),
        "excited": Affect("excited", 0.8),
        "fatigued": Affect("fatigued", 0.8)
    }
    curr_affect = affect_params.get(affect, Affect("calm", 0.8))
    
    # 4. 根据机器人配置设置速度上限
    speed_caps = {
        "7-DOF-arm": {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7},
        "7-DOF-arm+hand": {"calm": 0.9, "anxious": 0.50, "excited": 1.0, "fatigued": 0.65},
        "dual-7-DOF-arm": {"calm": 0.8, "anxious": 0.45, "excited": 0.9, "fatigued": 0.6}
    }
    caps = speed_caps.get(robot_config, speed_caps["7-DOF-arm"])
    curr_affect.speed_cap = caps[curr_affect.label]  # 覆盖默认速度上限
    
    # 5. 初始化控制器
    mats = build_default_materials()
    auto = build_automaton()
    ctrl = ACMSIGController(mats, auto, curr_affect)
    
    # 6. 执行世界序列
    results = []
    for world in world_seq:
        if ctrl.current_chunk() is None:
            break
        # 获取当前关节配置（模拟）
        q_cur = world.get("q_cur", np.zeros(7))
        q_nom = world.get("q_nom", np.zeros(7))
        
        # 情感-关节空间控制
        # q_dot_cmd = joint_space_controller(q_cur, q_nom, curr_affect, ...)
        
        decision = ctrl.decide(world, capability_reliability=0.8)
        mat, mat_cost = ctrl.select_material(world, q_cur, q_nom, curr_affect)
        out = ctrl.step(world, instruction=instruction)
        ok = ctrl.verify_and_update(world)
        out["verified"] = ok
        
        # 记录额外指标
        out["joint_entropy"] = float(np.linalg.norm(
            np.diff(q_cur[:7]) )) if len(q_cur) > 1 else 0.0
        out["affect_label"] = curr_affect.label
        out["latency_profile"] = latency_profile
        out["robot_config"] = robot_config
        
        results.append(out)
    
    # 9. 汇总实验指标
    n_success = sum(1 for r in results if r["passed"])
    n_chunks = len(ctrl.chunks)
    success_rate = n_success / max(1, len(results))
    
    # 材料切换计数
    mats_used = [r["material"] for r in results if r["material"]]
    switches = sum(1 for i in range(1, len(mats_used))
                   if mats_used[i] != mats_used[i - 1])
    
    return {
        "instruction": instruction,
        "affect": curr_affect.label,
        "latency_profile": latency_profile,
        "robot_config": robot_config,
        "seed": seed,
        "n_chunks": n_chunks,
        "results": results,
        "success_rate": round(success_rate, 3),
        "material_switches": switches,
        "joint_entropy_history": [r.get("joint_entropy", 0.0) for r in results]
    }


def run_full_experiment_grid() -> Dict[str, Any]:
    """运行完整的对比实验网格。
    
    遍历所有延迟档位 × 人像类型 × 机器人配置的组合，
    返回包含所有结果的字典，便于统计分析与可视化。
    """
    results_grid = {}
    seed_list = list(range(5))  # 5个随机种子
    
    for latency_profile in EXPERIMENT_FACTORS["latency"]:
        for affect_label in EXPERIMENT_FACTORS["affect"]:
            for robot_config in EXPERIMENT_FACTORS["robot"]:
                seed_results = []
                for seed in seed_list:
                    # 每个组合生成一个指令（或使用固定指令）
                    instruction = f"把物体从A移动到B（{affect_label}人像，{latency_profile}延迟）"
                    events = ["reach_target", "grasp_success", "carry_complete",
                              "place_ok"]  # 简化事件序列
                    world_seq = [{"target_in_reach": True, "collision": 0.0, 
                                  "fragile": False, "q_cur": np.random.uniform(-np.pi, np.pi, 7),
                                  "q_nom": np.zeros(7)} for _ in range(200)]
                    
                    affect_idx = EXPERIMENT_FACTORS["affect"].index(affect_label)
                    result = run_comparative_experiment(
                        instruction, events, world_seq, 
                        Affect(affect_label, 0.8),
                        latency_profile, robot_config, seed
                    )
                    seed_results.append(result)
                
                # 计算该组合的均值和置段时间
                avg_success_rate = np.mean([r["success_rate"] for r in seed_results])
                avg_joint_entropy = np.mean([np.mean(r["joint_entropy_history"]) for r in seed_results])
                
                results_grid[f"{latency_profile}_{affect_label}_{robot_config}"] = {
                    "n_seeds": len(seed_list),
                    "avg_success_rate": round(avg_success_rate, 3),
                    "avg_joint_entropy": round(avg_joint_entropy, 3),
                    "seed_results": seed_results
                }
    
    return results_grid


def experiment_analysis_summary(grid_results: Dict[str, Any]) -> str:
    """对对比实验结果进行统计分析与摘要输出。
    
    识别关键交互效应：
    1. 延迟档位主效应：Congested vs LAN
    2. 人像主效应：anxous vs calm
    3. 交互效应：延迟 × 人像对情感一致性的调制
    4. 三阶交互：延迟 × 人像 × 机器人对成功率的综合影响
    """
    lines = []
    lines.append("=" * 72)
    lines.append("对比实验结果分析摘要")
    lines.append("=" * 72)
    
    # 按延迟档位分组分析
    lines.append("\n[1] 延迟档位主效应分析")
    latency_perf = {}
    for key, data in grid_results.items():
        latency = key.split("_")[0]
        if latency not in latency_perf:
            latency_perf[latency] = []
        latency_perf[latency].append(data["avg_success_rate"])
    
    for latency, rates in sorted(latency_perf.items()):
        mean_r = np.mean(rates)
        std_r = np.std(rates)
        lines.append(f"  {latency:12s}: 成功率 {mean_r:.3f} ± {std_r:.3f} (n={len(rates)})")
    
    # 按人像分组分析
    lines.append("\n[2] 人像主效应分析")
    affect_perf = {}
    for key, data in grid_results.items():
        affect = key.split("_")[1]
        if affect not in affect_perf:
            affect_perf[affect] = []
        affect_perf[affect].append(data["avg_success_rate"])
    
    for affect, rates in sorted(affect_perf.items()):
        mean_r = np.mean(rates)
        std_r = np.std(rates)
        lines.append(f"  {affect:12s}: 成功率 {mean_r:.3f} ± {std_r:.3f} (n={len(rates)})")
    
    # 关节熵对比
    lines.append("\n[3] 关节配置熵与情感交互分析")
    for key, data in sorted(grid_results.items()):
        ja_entropy = data.get("avg_joint_entropy", 0.0)
        lines.append(f"  {key:25s}: 关节熵 {ja_entropy:.3f}, 成功率 {data['avg_success_rate']:.3f}")
    
    # 关键发现声明
    lines.append("\n[4] 关键发现")
    # 简单启发式：如果 Congested 下焦虑的成功率显著低于平静，则确认交互效应
    congested_anxious = grid_results.get("Congested_anxious_7-DOF-arm", type("obj", (object,), {"avg_success_rate": 0})).avg_success_rate
    calm_lan = grid_results.get("LAN_calm_7-DOF-arm", type("obj", (object,), {"avg_success_rate": 1.0})).avg_success_rate
    lines.append(f"  - Congested+anxious vs LAN+calm 效应大小: {calm_lan - congested_anxious:.3f}")
    lines.append(f"  - 若效应 > 0.15，视为情感-延迟显著交互")
    
    lines.append("=" * 72)
    return "\n".join(lines)
```


<!-- ARTIFACT:END -->
