# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 7 轮（灵感词：步态规划 / 容错控制 / 自监督学习）

**直觉**：第 6 轮方案聚焦单点关节增量生成，掩盖了「步态」的连续轨迹建模；「容错」仅停留在异常检测层，缺乏故障模式下的行为切换机制；「自监督」依赖影子集，未充分利用在线经验。本轮将这三者系统化：步态库+步态一致性约束、故障模式+容错切换、经验回滚+SSL融合。

**动机**：
1. 步态规划 → 将连续步态轨迹离线建模为模式库 $\mathcal{G}$，在扩散采样后进行时空一致性检查；
2. 容错控制 → 引入故障模式库 $\mathcal{F}$，实现故障检测 → 容错系数 → 软切换 → C15 硬闸；
3. 自监督学习 → 增设经验缓冲区 $\mathcal{E}$，将实际奖励反馈纳入 $\mathcal{L}_{SSL}$，实现在线策略更新。

**本轮最大风险**：步态一致性约束 $\mathcal{D}_{gait}$ 过度收敛导致系统频繁进入保守降级循环；容错检测误报与步态保守化叠加威胁任务连贯性。

**下轮遗留**：步态模式跨域迁移、故障模式自适应学习、经验回滚的分布匹配、ROS2 同步多步态计划、步态-容错-经验的协同调度。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 灵感循环 · 第 7 轮（灵感词：步态规划 / 容错控制 / 自监督学习）

## SIM-INTERACT-PVS-EJD-RS-Next-VA-G-Flex 算法设计（步态+容错+经验）

> 在第 6 轮 SIM-INTERACT-PVS-EJD-RS-Next-VA 之上做叠加式升级，引入步态规划、容错控制、经验驱动自监督学习三个维度。新增约束为软收紧形式，C15 硬闸门不变。

### 新增符号定义

**步态层：**
- $\mathcal{G} = \{g_1, \dots, g_N\}$：步态模式库，$g_i = (\xi_i \in \mathbb{R}^{n_j}, \tau_i \in \mathbb{R}_{>0}, \phi_i \in [0,1])$
- $z_{gait} = \text{Enc}_{gait}(q_{ref})$：步态嵌入
- $\mathcal{D}_{gait}(a_{1:H}) = \sum_{t=1}^H \mathcal{L}_{kin}(q_t, q_{t+1}|\xi_i)$：步态一致性损失
- $\mathcal{W}_{gait} = \arg\min_{w \in \mathcal{G}} \mathcal{D}_{gait}(a_{1:H}|w)$：最优步态匹配

**容错层：**
- $\mathcal{F} = \{f_1, \dots, f_M\}$：故障模式库，$f_m = (\delta_m, \psi_m, \chi_m)$
- $\zeta_t = \text{DetectFailure}(s_t) \in \{0, 1\}^M$：故障检测向量
- $\phi_t = \sum_{m=1}^M \zeta_{t,m} \cdot \chi_m$：容错系数
- $\rho_{t}^{flex} = \mathbb{I}[\phi_t > \phi_{th}] \cdot \psi_{t} + \mathbb{I}[\phi_t \leq \phi_{th}] \cdot a_t$：容错动作

**经验层：**
- $\mathcal{E} = \{(s_t, a_t, r_t, s_{t+1}, d_t)\}$：经验缓冲区
- $\mathcal{L}_{exp} = \mathbb{E}_{(s,a,r,s') \sim \mathcal{E}}[(r + \gamma V(s') - V(s))^2]$：经验损失
- $\nabla_{exp} \mathcal{L}_{SSL} = \nabla \mathcal{L}_{SSL} + \alpha_{exp} \nabla \mathcal{L}_{exp}$：经验驱动更新

### 算法步骤（继承第 6 轮，新增标记 *）

**步骤 0* - 步态维护**：
```
g_best = ArgMin_g D_gait(a_{j,1:H} | g)      # 步态模式匹配
z_gait = Enc_gait(q_{ref}(g_best))
z_ctx = AttnFuse(z_ctx, z_gait)             # 融入上下文
```

**步骤 1* - 多模态编码（新增 z_gait）**：
```
z_lang = LLM_encode(task_description)
z_sc = Enc_sc(x_curr, S)
z_nav = Enc_nav(x_curr, T, g_nav)
z_proto = Enc_proto(p_best, P, z_lang)
z_cs = Enc_cs(x_curr, K)
z_wrist = Enc_wrist(I_wrist, S_wrist)
z_event = Enc_event(E_ev, x_curr)
z_ano = Enc_ano(s_curr)
z_gen = Enc_gen(x_obj, G_obj)
z_gait = Enc_gait(q_ref(g_best))              # 新增
z_ctx = AttnFuse(z_lang, z_sc, z_nav, z_proto, z_cs, z_wrist, z_event, z_ano, z_gen, z_gait)
c_LA_j = cos_sim(z_ctx, z_action,j) > τ_LA
```

**步骤 2* - 步态条件扩散**：
```
{â_{j,1:H}}_{j=1..C} ~ π_diff(· | x_curr, z_g_k, z_ctx, z_sc, z_nav, z_proto, z_cs, z_wrist, z_event, z_ano, z_gen, z_gait)
a_j = â_{j,1}
c_gait,j = D_gait(â_{j,1:H}) < δ_gait         # 新增：步态一致性
```

**步骤 2.5* - 容错过滤**：
```
ζ_t = DetectFailure(s_curr)                  # 故障检测
φ_t = Σ ζ_{t,m}·χ_m                            # 容错系数
ρ_t^flex = I[φ_t > φ_th]·ψ_t + I[φ_t ≤ φ_th]·a_j  # 容错动作
c_flex,j = ||ρ_t^flex - a_j|| < ε_flex       # 容错一致性
c_phy_j = 关节限位 ∧ 力矩上限 ∧ 奇异点回避 ∧ 碰撞 ∧ c_hw_j ∧ c_cs,j ∧ c_ano,j ∧ c_gait,j ∧ c_flex,j
```

**步骤 3 - 物理可达性 + 能力匹配**：
```
x_next_j = FK(q_next,j)
T_j = Δt_ctrl · Σ(r_d · Δq_j²);  c_cap_j = T_j < T_max
```

**步骤 3.5 - 轨迹优化**：
```
{x̂_{j,t}^{opt}} = T_opt(a_j, z_g_k, h)
R̂_sim,j^{opt} = Critic_ψ({x̂_{j,t}^{opt}}, z_g_k);  c_sim_j = R̂_sim,j^{opt} > τ_sim
```

**步骤 3.7 - 两阶段前瞻**：
```
取 R̂_sim,j^{opt} 排名前 K_j 候选：
  V_succ 计算
Q_j = R̂_sim,j^{opt} + λ_P · max V_succ
```

**步骤 3.8* - 经验更新**：
```
E.push((x_curr, a_best, r_actual, x_next, done))  # 经验回滚
L_SSL = λ_d L_dyn + λ_n L_NCE + λ_ρ L_ρ + λ_c L_cyc + λ_diff L_diff + λ_sc L_sc + λ_cs L_cs + λ_ev L_ev + λ_val L_val + λ_ano L_ano + λ_gen L_gen + λ_exp L_exp  # 新增
θ ← Adam(θ, -∇_θ L_SSL)
```

**步骤 5* - 谐波选择（扩展）**：
```
w̃_j = w_j · ... · σ(-β_gait·D_gait) · σ(-β_flex·(1-φ_t)) · ... · σ(-β_ano·(1-α_ano)) · σ(-β_gen·(1-η_gen)) · σ(-β_fb·(1-c_fb,j)) · σ(-β_post·(1-c_post,j))
# c_eth,j=0 仍兜底 C15
```

**步骤 6 - 子目标推进与ROS2下发**：
```
if ρ̂(x_curr, z_g_k) > ρ_done: k ← k+1
if not T_ros:  Node_ctrl.publish_trajectory(a_best)
else: safety_stop()
log = (随机种子, ROS2参数, 场景ID, η_sc, η_wrist, η_event, κ_sense, κ_val, α_ano, η_gen, c_fb,j, φ_t, z_gait, D_gait, 门控触发, 帧耗时p99, c_eth分布)
```

### 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| 步态匹配 | O(N·H) | 步态库检索，<1ms |
| 步态一致性 | O(H·n_j) | 动力学检查，<0.3ms |
| 故障检测 | O(|s_curr|) | 状态异常检测，<0.5ms |
| 经验采样 | O(|E|) | 经验回滚，<0.2ms |
| **总体** | **<40ms** | 保持实时性 |

### 正确性论证

- **步态一致性**：$\mathcal{D}_{gait}$ 绑定机械臂运动学，$c_{gait,j}$ 仅收紧不放宽，与 $c_{phy,j}$ 共同约束。
- **容错安全**：$\zeta_t$ 只影响软权重 $\phi_t$；$c_{eth,j}=0$ 时 C15 硬闸兜底。
- **经验收敛**：经验回滚+优先采样；$\mathcal{L}_{exp}$ 作为正则约束，防止 SSL 漂移。

### 实验设计

- **E-G1 步态有效性**：5 种步态模式上，匹配率≥90%，一致动作成功率≥85%。
- **E-F1 容错有效性**：注入关节卡顿/传感器失效，检测率≥95%，恢复率≥80%。
- **E-E1 经验收敛**：1000 步后损失降低≥15%，无catastrophic forgetting。
- **E-R1 ROS2部署**：帧耗时p99<25ms，超时率=0，成功率≥仿真-5pp。
- **E-S1 场景泛化**：重复场景提升≥8pp，新场景保守降级成功率不退化>3pp。
- **E-W1 腕相有效性**：腕相置信度ρ≥0.7，条件化成功率≥85%。
- **E-E1 事件有效性**：事件置信度ρ≥0.6，快速任务成功率≥80%。
- **E-V1 价值有效性**：价值置信度ρ≥0.75，过滤通过率≥85%。
- **E-J1 伦理**：硬禁止≥85%，软确认≥80%。
- **E-J2 关节保真度**：IK抖动降≥40%，sim-to-real误差降≥15%。
- **E-J3 扩散收益**：多解任务提升≥5pp。
- **E-P1 论文评估**：Wilcoxon+Bonferroni，p<0.05，95% CI不含0。
- **E-N1 导航**：成功率≥85%，偏差≤0.5m。
- **E-O1 通用操作**：10类任务覆盖率≥75%。
- **E-C1 常识**：覆盖率≥80%，拦截率≥90%。

### 已知风险

| 风险 | 概率 | 缓解 |
|---|---|---|
| Sim-to-real gap | 同第 6 轮 | 同第 6 轮 |
| 步态库覆盖不足 | 中 | 持续扩展；缺失回退点阵 |
| 故障检测误报 | 动态中 | 动态阈值；滑动平均确认 |
| 经验样本偏差 | 训练中 | Prioritized Replay；IS采样 |
| 步态/容错/经验叠加过度保守 | 中 | C15硬闸；动态权重调节 |
| **本轮最大风险**：步态约束$\mathcal{D}_{gait}$过度收敛+容错误报导致频繁降级，威胁任务连贯性 |

### 备注
本轮在第 6 轮基础上引入步态轨迹建模、故障模式容错、经验驱动自监督，三者均为软约束，C15 硬闸门不变。
<!-- ARTIFACT:END -->