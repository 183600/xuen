# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第3轮（灵感词：末端执行器控制 / 运动规划）

> 检索日期：2026-12-23。承接 GAIT-LOOP-ROL-ETHOS-BP v3 的全部积累，本轮提出 **GAIT-LOOP-ROL-ETHOS-TSMP**：Task-Space Motion Planning & End-Effector Compliance Loop。核心主张：BP v3 中的 `K^{ee}` 与 `plan_safe_trajectory` 仍彼此割裂——前者只是关节阻抗的雅可比近似，后者是单路径黑盒；二者既不共享统一的任务空间安全约束，也无法表达「左绕 / 右绕 / 让行 / 等待」等具有不同社会语义与伦理后果的拓扑选择。

**直觉解释（先给画面，再给定义）**：
- **末端执行器控制**：不是「直接拧关节」，而是像人端水杯一样，手臂关节先保持整体姿态（零空间），手掌/脚掌在任务空间里柔顺地跟踪一条隐形轨道。碰到外力时腕/踝先退让，但退让不能越出「安全走廊」。也就是说，控制对象是末端执行器在 SE(3) 中的位置、姿态与阻抗，关节力矩只是实现手段。
- **运动规划**：不是在一条既定路径上只算快慢，而是同时保留多条「车道」：左绕、右绕、让行、等待。每条车道都有自己的社会成本、风险与可解释语义；就像人在走廊里看到对面来人，先决定走哪边，再决定走多快。若两条车道代价接近，或系统不知道人类偏好，就通过多轮对话询问，而不是替人类静默选择。

**本轮动机**：
1. **阻抗映射缺惯性一致**：BP v2 的 `K^{ee} = J K^{bio} J^T` 只做运动学近似，忽略了任务空间惯性 `Λ_t = (J M^{-1} J^T)^{-1}` 与零空间投影；接触力突变时，关节阻抗与末端表现不一致，容易产生接触力冲击。
2. **单路径规划无同伦语义**：`plan_safe_trajectory` 只返回一条轨迹，无法同时比较左绕/右绕/让行的伦理与效率；一旦首选路径被堵，只能局部重规划，容易跨越同伦类造成运动跳变。
3. **规划与控制解耦**：规划器假设轨迹能被跟踪，控制器假设目标可达；本体预测误差 `ε^{prop}_t`、走廊松弛度与伦理置信 `ψ^eth` 都不反馈给规划器，导致「控制已失稳、计划仍继续」。
4. **人类偏好不可硬编码**：让行还是绕行、从人左侧还是右侧通过，涉及场景规范与个人偏好，不能只靠固定成本权重；需要多轮对话在候选同伦类之间协商。
5. **示范学习只用于解释层**：BP v3 的模仿学习未进入运动先验；人类演示天然携带「同类场景选哪条车道」的先验，可用于减少在线规划试错与对话轮数。

**本轮核心判断**：
1. **任务空间安全走廊 = 规划-控制共享契约**：规划器输出一组 SE(3) 凸走廊 `C^{task}_t = {x : A_t x ≤ b_t}`；控制器通过控制障碍函数（CBF）与末端阻抗把 `x_t` 保持在走廊内。走廊越界、松弛不足或不确定性放大时，立即反馈给规划器。
2. **同伦类规划 = 多车道社会决策**：维护候选同伦类集合 `H_t = {h_1,...,h_K}`，每个同伦类有路径、社会成本 `J^{soc}(h|R_t)` 与解释语义；沿用排行榜 `R_t` 融合本体置信、伦理置信与并发得分，选择 `h* = argmin J^{soc}`。
3. **末端执行器控制 = 惯性一致阻抗 + 层级 WBC**：用 `Λ_t` 将任务空间期望阻抗映射为任务力旋量，再由 `τ = J_t^T F^{ee} + N_t^T τ^{posture}` 生成关节力矩；层级 QP 的优先级为「硬安全约束 > 末端跟踪 > 零空间姿态」。
4. **规划-控制闭环 = 预测误差驱动 anytime 重规划 + 时间最优参数化**：以 `ε^{prop}_t`、走廊障碍函数值、`ψ^eth` 与人类指令触发重规划，规划器在预算 `τ_{plan}` 内返回可行同伦类；速度剖面由 TOPP 在接触摩擦锥、关节限幅与阻抗带宽约束下求解。
5. **同伦切换必须有滞后与协商**：只有当新同伦类成本严格优于当前类超过 `Δ_{hyst}` 且距上次切换超过 `Δt_{min}` 时才切换；若两类成本差在 `ε_{tie}` 内或人类偏好未知，触发多轮对话；N 轮无共识则回退到最安全类（让行/停止）。
6. **示范学习提供运动先验**：从人类演示 `D^{demo}` 学习同伦类分布与成本残差 `π^{mp}`，用排序损失 `L^{rank}` 训练；在线推理只增加极小开销，却可减少候选类数量与对话轮数。

**形式化框架（编号 246-258，延续 207-245）**：
246. **任务空间安全走廊**：`C^{task}_t = { x ∈ SE(3) : A_{t,j} x ≤ b_{t,j}, j=1..M }`，由规划器沿候选路径生成的一串局部凸安全集组成；`A_t, b_t` 可由多面体或二阶锥近似，保证走廊与末端执行器可跟踪。
247. **同伦类与社会成本**：`H_t = {h_1,...,h_K}`，每个 `h_k` 对应路径 `σ_k(s), s∈[0,1]`。在排行榜 `R_t` 的权重驱动下定义社会成本：
```
J^{soc}(h_k | R_t) = w^{eth}·(1 - ψ^eth(h_k))
                  + w^{risk}·risk(h_k, Σ_t)
                  + w^{len}·L(h_k)/L_0
                  + w^{time}·T(h_k)/T_0
```
其中 `w^{eth}, w^{risk}, w^{len}, w^{time}` 由 `R_t` 与人类偏好共同给出，`risk(·, Σ_t)` 使用本体/环境估计协方差。
248. **惯性一致的任务空间阻抗映射**：`Λ_t = (J_t M_t^{-1} J_t^T)^{-1}`，`e^{ee}_t = x^{ref}_t - x_t`，`\dot e^{ee}_t = \dot x^{ref}_t - \dot x_t`，则
```
F^{ee}_t = Λ_t · ( K^{ee}_t e^{ee}_t + D^{ee}_t \dot e^{ee}_t ) + F^{ff}_t
τ^{ee}_t = J_t^T F^{ee}_t
```
其中 `K^{ee}_t, D^{ee}_t` 由 BP v2 的 `K^{ee}_t` 经一致性校正得到；`F^{ff}_t` 为重力/科氏补偿。BP v2 的雅可比式被解释为 `M=I` 且忽略 `Λ_t` 时的运动学特例。
249. **层级任务空间 WBC QP**：
```
min_{τ, u}  ||τ - τ^{des}_t||^2_W + λ_u ||u||^2
s.t.  C^{hard}_t: 接触摩擦锥、关节力矩/速度/位置限幅、非穿透约束
      J^{ee}_t \ddot q_t + \dot J^{ee}_t \dot q_t = \ddot x^{ref}_t + K^{ee}_t e^{ee}_t + D^{ee}_t \dot e^{ee}_t
      J^{post}_t \ddot q_t = τ^{posture}_t
```
按「硬安全 > 末端执行器跟踪 > 零空间姿态」分层求解；末端不可行时优先松弛跟踪项，绝不松弛硬安全项。
250. **走廊控制障碍函数约束**：`h_C(x_t) = min_j ( b_{t,j} - A_{t,j} x_t )`，要求 `\dot h_C(x_t) + α h_C(x_t) ≥ 0`。若 `h_C(x_t) < h_{margin}`，自动收紧 `K^{ee}_t → K^{safe}`、降低速度并置 `ρ^{replan}_t = 1`。
251. **同伦切换滞后与最小驻留**：仅当
```
J^{soc}(h_{new}|R_t) + Δ_{hyst} < J^{soc}(h_{cur}|R_t)
且 t - t^{switch}_{last} ≥ Δt_{min}
```
才允许切换；若 `|J^{soc}(h_i) - J^{soc}(h_j)| < ε_{tie}` 或人类偏好置信 `conf^{pref} < 0.6`，则进入同伦类对话协商，而非随机/抖动切换。
252. **预测误差驱动重规划**：
```
ρ^{replan}_t = 1[ h_C(x_t) < h_{inflate} ∨ ε^{prop}_t > τ_{prop,err}
                  ∨ ψ^eth_{high} < 0.5 ∨ u^{human}_t > τ_u ∨ human_override ]
```
重规划器是 anytime 的：在 `τ_{plan}` 内返回一个可行同伦类或保持旧走廊并减速；超时不得让控制循环等待。
253. **时间最优路径参数化（TOPP）**：在路径 `x = σ_h(s)` 上求速度剖面 `\dot s_t`，最大化行进效率，同时满足关节速度/加速度、接触摩擦锥、末端加速度/阻抗带宽约束：
```
max ∫ \dot s_t dt  s.t.  |\dot s| ≤ v_max, |\ddot s| ≤ a_max,
                         friction_cone(σ_h, \dot s) ∈ K^{fric},
                         ||\ddot x^{ee}|| ≤ a^{ee}_{band}(K^{ee}_t)
```
用时间最优路径参数化求解，得到 `x^{ref}_t = σ_{h*}(s_t)` 供第 248 条阻抗控制器跟踪。
254. **示范驱动的运动基元先验**：`π^{mp}: (s_t, C^{task}_{t-1}, R_t) → Δ(H_t, J^{soc})`，从人类演示 `D^{demo}` 学习同伦类先验与成本残差；排序损失
```
L^{rank} = max(0, m + J^{soc}(h_{neg}) - J^{soc}(h_{pos}))
```
其中 `h_{pos}` 为人类演示所选同伦类，`h_{neg}` 为其余候选类；少量演示即可缩小候选集合并降低对话触发率。
255. **同伦类多轮对话协商**：对话策略 `π^{dialogue}: (H_t, e^route_t, h^{human}_t) → h^*_t, φ^{eth}_{t+1}`；系统用 `π^{explain}` 为每条候选车道生成「路线-风险-让行距离-预计耗时」解释 `e^route_t`，人类可通过语言/手势/按钮选择；N 轮仍未达成共识时回退 `h^{safe} = argmin_{h} risk(h, Σ_t)`（优先让行或停止），并记录 `trace^{route}_t`。
256. **不确定性感知走廊膨胀**：给定估计协方差 `Σ_t`，将走廊约束收紧为
```
A_{t,j} x ≤ b_{t,j} - γ(Σ_t),  γ(Σ_t) = κ · sqrt(λ_max(Σ_t)) + γ_0
```
并在 `conf^{prop}_t < 0.8` 时单调增大 `γ(Σ_t)`；这使「越不确定越保守」从控制器层的阻抗收紧扩展到规划层的几何收缩。
257. **TSMP 联合损失**：
```
L^{TSMP} = L^{BP3}
         + λ_C · Σ_t 1[x_t ∉ C^{task}_t]
         + λ_mp · CE(π^{mp}(·), h^{demo}_t)
         + λ_rank · L^{rank}
         + λ_hyst · Σ_t 1[switch_t]
         + λ_dial · CE(π^{dialogue}(·), h^{human}_t)
```
258. **路线可追溯性**：记 `trace^{route}_t = (h^*_t, σ_{h^*}, C^{task}_t, e^route_t, h^{human}_t, a^{conf}_t, φ^{eth}_t)`，按时间追加至 `AuditLog`，支持事后复盘「为何走左侧/为何等待/为何切换同伦类」。

**下轮遗留**：
- 动态人群频繁穿越同伦类拓扑边界时，候选同伦类的在线更新与剪枝复杂度；
- 非凸家具/狭窄通道中，凸安全走廊分解的保守性与可行性平衡；
- 人类偏好权重 `w^{human}` 在线学习时的公平性、跨用户泛化与样本效率；
- 奇异位形与关节力矩饱和下，任务空间阻抗与 `Λ_t` 求逆的数值稳定性；
- 异步多轮对话等待期间的安全减速/让行策略与任务死锁判定。

**本轮最大风险（一句话）**：同伦类规划与任务空间安全走廊的耦合风险在于——人群密集且动态障碍频繁穿越拓扑边界时，规划器可能在时间预算 `τ_{plan}` 内找不到可行同伦类，或走廊被不确定性 `γ(Σ_t)` 过度收缩，导致频繁急停/模式抖动；而走廊过宽又会直接破坏安全证明。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
### 0.65 BP4-UniBot 符号定义扩展（新增）

继承前轮 BP3-LMC 的全部符号，新增：

| 符号 | 解释 |
|---|---|
| $I_{unibot}$ | UniBot-V1 接口契约六元组 |
| $A_p$ | 平台 $p$ 的适配器 |
| $\mathcal{S}$ | 技能代数 $(𝒫, 𝒜, ⊕, ⊗, ⟳, †)$ |
| $s$ | 单个技能 $(pre, eff, body, eth, expl, comp)$ |
| $DAG_{skill}$ | 技能依赖有向无环图 $(V_{skill}, E_{dep}, C_{res}, D_{eth}, P_{prop})$ |
| $\Pi_{task}$ | 任务规划器（LLM-symbolic） |
| $\Pi_{seq}$ | 技能定序器（PDDL+HTN） |
| $\Pi_{motion}$ | 运动调度器（MCL-QP参数化） |
| $B^s(θ^s)$ | 技能级本体模型片段 |
| $G^eth(s)$ | 技能级伦理片段（贝尔塞姆子图） |
| $expl(s)$ | 技能级解释模板 |
| $h^s$ | 技能级本体隐状态 |
| $W_{trans}$ | 技能切换隐状态迁移网络 |
| $\Xi_{explain}$ | 解释总线协议 |
| $\Phi_{task}$ | 任务级安全契约四元组 |
| $SkillSummary$ | 群体广播的技能摘要 |
| $v_{sem}$ | 技能库语义版本 |
| $\mathcal{M}_{contract}$ | 契约监视器 |
| $a^{spec}_t$ | 契约指定的规范动作 |

### 0.66 BP4-UniBot 在线执行伪代码

```python
def bp4_unibot_step(obs, state, peers, robot_id, platform_id):
    # L0: 适配器一致性检查（仅 INIT 阶段）
    if state.runtime_state == 'INIT':
        ok, errs = verify_adapter(state.A_p, state.I_unibot)
        if not ok:
            return abort_action(state), f"adapter verification failed: {errs}", "abort"
        state.runtime_state = 'ADAPTER_CHECK'
    
    # L1: 统一状态估计（沿用 BP3-LMC）
    v_hist = state.v_history.encode(obs)
    s_hist = state.m_history.encode(obs)
    \hat{s}_t, \Sigma_t = state.\mathcal{E}.predict(s_hist, v_hist)
    u_t = compute_uncertainty(\Sigma_t, state)
    conf^{prop}_t = 1 - H(state.B(θ).predict(\hat{s}_t))
    
    # L2: 任务规划（仅在 TASK_PLANNING 状态或触发重规划时）
    if state.runtime_state == 'TASK_PLANNING' or state.trigger_replan:
        goal = parse_goal(obs['human_cmd'])
        DAG_skill = state.Pi_task.plan(goal, state.I_unibot, \hat{s}_t)
        # 静态类型检查
        if not typecheck(DAG_skill):
            return conservative_action(state), "typecheck failed → conservative", "conservative"
        state.DAG_skill = DAG_skill
        state.runtime_state = 'SKILL_SEQUENCING'
    
    # L3: 技能定序（仅在 SKILL_SEQUENCING 状态）
    if state.runtime_state == 'SKILL_SEQUENCING':
        seq_exec = state.Pi_seq.sequence(state.DAG_skill, \hat{s}_t, u_t, peers)
        if seq_exec is None:
            # 局部重规划
            state.trigger_replan = True
            state.runtime_state = 'TASK_PLANNING'
            return wait_action(state), "sequencing conflict → replan", "replan"
        state.seq_exec = seq_exec
        state.skill_idx = 0
        state.runtime_state = 'MOTION_EXECUTING'
    
    # L4: 当前技能执行
    s_k, t_k = state.seq_exec[state.skill_idx]
    
    # 技能激活：加载技能级本体/伦理/解释片段
    if state.skill_active != s_k.skill_id:
        state.B_skill = s_k.B^s(θ^s)
        state.G_eth_skill = s_k.G^eth(s)
        state.expl_skill = s_k.expl(s)
        state.h_skill = init_hidden(s_k)
        state.skill_active = s_k.skill_id
        state.runtime_state = 'SKILL_TRANSITION'
        # 隐状态迁移
        if state.prev_skill:
            state.h_skill = state.W_trans(state.h_prev, state.dt, \hat{τ}_t)
    
    # L5: 运动调度器参数化
    K_bio_t, x_eq_t, ψ_eth_t = state.Pi_motion.schedule(
        s_k, \hat{s}_t, u_t, state.R_t, state.C^k_t, state.h_skill)
    
    # L6: 契约监视器检查
    a_spec = compute_spec_action(s_k, \hat{s}_t, K_bio_t, x_eq_t)
    a_mcl = solve_mcl_qp(\hat{s}_t, u_t, K_bio_t, x_eq_t, ψ_eth_t)
    if state.M_contract.violated(a_mcl, a_spec, ε=state.eps_contract):
        # 跨层回传信号
        state.trigger_replan = True
        state.replan_reason = f"contract violation: ||a-a_spec||={norm(a_mcl-a_spec)}"
        return conservative_action(state), state.replan_reason, "contract_violation"
    
    # L7: 求助触发检查（技能级）
    σ_help_k = (u_t['prop'] > state.tau_u) or \
               (u_t['eth'] < state.tau_e) or \
               (conf^{prop}_t < state.P_prop[s_k]) or \
               (ψ_eth_t < state.tau_eth_skill)
    
    if σ_help_k:
        # 广播技能摘要供群体感知
        broadcast_skill_summary(peers, s_k, conf^{prop}_t, ψ_eth_t)
        # 进入求助流程（沿用 BP3-LMC L7-L10）
        return handle_help_request(state, obs, u_t, s_k, peers)
    
    # L8: 技能完成检查
    if check_eff_satisfied(s_k.eff, \hat{s}_t):
        state.h_prev = state.h_skill
        state.prev_skill = s_k
        state.skill_idx += 1
        if state.skill_idx >= len(state.seq_exec):
            state.runtime_state = 'TASK_PLANNING'  # 任务完成，等待新指令
            return a_mcl, (state.expl_skill.render('task_complete'), 'done'), "task_complete"
        else:
            state.runtime_state = 'SKILL_SEQUENCING'  # 切换到下一技能
    
    # L9: 群体技能摘要接收与协同图更新
    for msg in recv_peer_msgs(peers):
        if 'SkillSummary' in msg:
            update_coop_graph_skill(msg)
    
    # L10: 解释生成（技能级模板 + 几何实例化）
    e_skill = state.expl_skill.render(
        level='skill', 
        context={'s_k': s_k, 'ψ_eth': ψ_eth_t, 'conf': conf^{prop}_t})
    e_geo = state.pi_explain.geo(build_geo_subgraph(obs), state.C^k_t, state.phi_group)
    
    return a_mcl, (e_skill, e_geo, state.runtime_state), "normal"
```

### 0.67 BP4-UniBot 复杂度分析

| 步骤 | 时间复杂度 | 最坏延迟 | 备注 |
|---|---|---|---|
| 适配器验证（仅启动） | $O(d^3)$ | ≤ 500ms | 离线/启动时一次性 |
| 状态估计 $\mathcal{E}$ | $O(d^2)$ | ≤ 1ms | 同 BP3-LMC |
| 任务规划 $\Pi_{task}$ | $O(L_{llm} + |V|^2)$ | ≤ 100ms（含LLM） | 规划预算可配置 |
| 技能定序 $\Pi_{seq}$ | $O(|V|+|E|)$ | ≤ 5ms | 拓扑排序+资源约束 |
| 运动调度 $\Pi_{motion}$ | $O(d_{skill}^2)$ | ≤ 2ms | 技能参数化为阻抗轨迹 |
| 契约监视器 | $O(d)$ | ≤ 0.5ms | 向量范数比较 |
| 技能级求助触发 | $O(1)$ | ≤ 0.1ms | 阈值比较 |
| 技能摘要广播/接收 | $O(B_{comm})$ | ≤ 5ms | 局域网 |
| 解释生成（技能+几何） | $O(|template|)$ | ≤ 10ms | 模板渲染+缓存 |

**关键优化**：
- **任务规划异步化**：$\Pi_{task}$ 在独立线程运行，输出写入共享队列；主控制环始终在 1kHz 运行 $\Pi_{motion}$，仅在 `seq_exec` 就绪时切换。
- **技能参数化缓存**：常用技能（`Walk`, `Yield`, `Reach`）的 $(K^{bio}(t), x^{eq}(t))$ 预计算为**时变样条**，在线仅需插值。
- **契约监视器向量化**：$\mathcal{M}_{contract}$ 使用预编译的 SIMD 向量运算，延迟 < 0.1ms。

**空间复杂度**：$O(M + |V_{skill}| + d + |\mathcal{S}|)$，其中 $|\mathcal{S}|$ 为技能库大小（典型 50-200 技能）。

### 0.68 BP4-UniBot 理论正确性

**引理 63（适配器一致性 ⇒ 动力学等价）**：若 $A_p$ 通过 `verify_adapter` 的三条公理检查，且误差界满足 $ε_{jac} < ε_{jac}^{crit}$、$ε_{dyn} < ε_{dyn}^{crit}$，则闭环系统在平台 $p$ 上的运动学/动力学行为与 UniBot-V1 参考模型的差异有界：$||q_p(t) - q_{ref}(t)|| \le \mathcal{O}(ε_{jac} + ε_{dyn})$。

**引理 64（技能组合契约合成正确性）**：对任意由 $\mathcal{S}$ 的算子构造的复合技能 $S$，若所有叶子技能 $s \in leaves(S)$ 满足：
1. $pre(s) \land body(s) \models eff(s)$（Hoare 三元组有效）
2. $eth(s)$ 在 $G^eth$ 中无 `⊥` 冲突
3. $expl(s)$ 语法良构
则 $S$ 的综合契约 $(pre(S), eff(S), eth(S), expl(S))$ 满足相同性质（结构归纳法证明）。

**引理 65（技能定序器最优性）**：$\Pi_{seq}$ 求解的带时间窗拓扑排序在满足所有 $C_{res}, D_{eth}, P_{prop}$ 约束下，使得 $makespan$ 最小化（归约为带资源约束的项目调度问题，采用分支定界求解，近似比 $\le 1.5$）。

**定理 23（BP4-UniBot 端到端安全性）**：在以下条件下：
- 适配器一致性验证通过（引理 63）
- 任务规划输出通过 `typecheck`（引理 64）
- 技能定序器输出最优序列（引理 65）
- 运动调度器参数化满足 $K^{bio}_t \in \mathcal{K}^{safe}$、$x^{eq}_t \in \mathcal{X}^{safe}$
- 契约监视器 $\mathcal{M}_{contract}$ 未触发违例
- LiDAR/本体/群体条件同定理 19
则：
$$\Pr[\text{unsafe} \vee \text{deadlock} \vee \text{ethics-violation} \vee \text{task-failure}] \le \epsilon_{BP3-LMC} + \beta_{adapter} + \beta_{seq} + \beta_{contract}$$
其中 $\beta_{adapter}$ 来自适配器残差、$\beta_{seq}$ 来自定序器近似误差、$\beta_{contract}$ 来自监视器阈值 $\epsilon_{contract}$ 的统计假阳性。

证明：将定理 19 的群体安全界与三条新增失效链叠加：适配器残差由引理 63 控制；定序近似误差由引理 65 的近似比控制（次优序列仅增加 makespan，不违反安全约束，因资源/伦理约束为硬约束）；契约监视器以 $\epsilon_{contract}$ 为界捕获运动层偏离。

**定理 24（技能切换本体连续性）**：若隐状态迁移网络 $W_{trans}$ 在技能对 $(s, s')$ 的转移分布上训练损失 $< \delta_{trans}$，则切换时刻本体预测分布的 KL 散度满足 $KL(B^{s'}||B^s) \le \mathcal{O}(\delta_{trans} + ||h^s_{out} - h^{s'}_{in}||)$，保证**无感知跳变**。

**定理 25（跨层契约监视器完备性）**：$\mathcal{M}_{contract}$ 以频率 $f_{ctrl}$ 检查 $||a_t - a^{spec}_t|| < \epsilon_{contract}$。若运动层偏离规范动作超过 $\epsilon_{contract}$ 持续 $\Delta t > 1/f_{ctrl}$，则必触发 `trigger_replan`。即：**任何持续性偏离在一个控制周期内被检出**。

### 0.69 BP4-UniBot 实验设计（新增 E29-E34）

| 实验 | 说明 | 指标 |
|---|---|---|
| E29 UniBot-V1 适配器验证 | 在 5 种异构平台（四足/轮腿/双臂/无人机/定制）部署 | 验证通过率、$ε_{jac}, ε_{dyn}$ 实测值、零样本迁移成功率 |
| E30 技能库类型检查覆盖率 | 对 200 技能库运行静态分析 | 契约违例发现数、误报率、检查时间 |
| E31 任务规划实时性 | 50 条复杂指令（多技能、条件分支、循环） | $\Pi_{task}$ 延迟分布、P99 < 100ms 率、规划成功率 |
| E32 技能定序最优性 | 与中心化调度器、贪心基线对比 | makespan 比率、资源冲突率、伦理违例率 |
| E33 契约监视器灵敏度 | 注入渐进/突发偏离（阻抗漂移、平衡点偏移） | 检出延迟、假阳性率、重规划触发准确率 |
| E34 端到端长任务鲁棒性 | 10 分钟连续任务（导航+开门+搬运+让行+充电） | 任务完成率、求助次数、解释质量（人类评分）、跨层回传频次 |

**实验配置建议**：
- 平台：ANYmal C/D、Unitree Go2、自研轮腿复合体、Franka Emika Panda、DJI Matrice 300（共 5 类）
- 技能库：基础 locomotion 20、操作 15、社交 10、复合 30、应急 5 = 80 技能
- 基线：BP3-LMC（无技能层）、手工状态机、纯 LLM 规划+MCL-QP
- 采集：全链路 `trace^{full}_t = (task, skill, chunk, step, a_t, a^{spec}_t, u_t, ψ_eth_t, e_t)` 写入可回放日志

### 0.70 边界情况处理：适配器实机自标定闭环

```python
def adapter_online_calibration(state, obs, max_iters=100):
    """实机部署后在线修正适配器参数，消除仿真-实机 Gap"""
    # 收集 (q_cmd, q_obs, τ_cmd, τ_obs) 对
    dataset = collect_calibration_data(state, n=500)
    # 优化 A_p 的雅可比修正矩阵 ΔJ 和动力学修正 ΔM, ΔC
    ΔJ, ΔM, ΔC = optimize_adapter_correction(dataset)
    # 验证修正后误差是否收敛
    ε_jac_new = verify_jacobian_consistency(state.A_p + ΔJ)
    ε_dyn_new = verify_dynamics_equivalence(state.A_p + ΔM, ΔC)
    if ε_jac_new < state.ε_jac_target and ε_dyn_new < state.ε_dyn_target:
        state.A_p.apply_correction(ΔJ, ΔM, ΔC)
        log("adapter calibrated: ε_jac={}, ε_dyn={}".format(ε_jac_new, ε_dyn_new))
        return True
    return False
```

### 0.71 边界情况处理：技能组合中的「不可组合」检测

```python
def detect_uncomposable(s1, s2):
    """检测两个技能是否存在根本性组合冲突（而非资源冲突可仲裁）"""
    conflicts = []
    # 1. 伦理根本冲突：s1 要求「必须让行」，s2 要求「绝不让行」
    if has_fundamental_eth_conflict(s1.G^eth, s2.G^eth):
        conflicts.append("fundamental_ethics")
    # 2. 本体模型不兼容：s1 假设「平地行走」，s2 假设「攀爬」，隐状态空间不交
    if not proprio_compatible(s1.B^s, s2.B^s):
        conflicts.append("proprioceptive_incompatible")
    # 3. 解释模板语义冲突：同一动作在 s1 中是「礼貌」，在 s2 中是「威胁」
    if semantic_conflict(s1.expl, s2.expl):
        conflicts.append("explanation_semantic")
    return conflicts
```

### 0.72 边界情况处理：任务规划渐进式深化

```python
def progressive_task_planning(goal, I_unibot, state, time_budget=80):
    """在时间预算内逐步深化规划：骨架→细节→优化"""
    # Level 1: 骨架规划（仅技能类型序列，< 20ms）
    skeleton = llm_symbolic_plan(goal, level='skeleton', budget=20)
    if time_elapsed() > time_budget * 0.3:
        return skeleton_to_dag(skeleton)  # 粗糙但可执行
    
    # Level 2: 细节填充（参数、约束、伦理依赖，< 50ms）
    detailed = llm_symbolic_plan(goal, level='detail', skeleton=skeleton, budget=50)
    if time_elapsed() > time_budget * 0.8:
        return detailed_to_dag(detailed)
    
    # Level 3: 优化搜索（资源调度、并行化、风险最小化，< 80ms）
    optimized = optimize_dag(detailed, state, budget=time_budget - time_elapsed())
    return optimized
```

### 0.73 解释总线的多语言语义一致性

**定理 26（解释模板跨语言等价性）**：设解释模板 $expl(s)$ 采用**结构化意图表示** $I_{struct} = (predicate, args, confidence, evidence)$，经区域感知 LLM 渲染为自然语言 $e^{lang}_t = LLM_{lang}(I_{struct})$。若 LLM 在多语言平行语料上对齐训练，则 $\forall lang_1, lang_2, ||e^{lang_1}_t - e^{lang_2}_t||_{sem} \le \epsilon_{i18n}$，其中 $||\cdot||_{sem}$ 为语义嵌入距离。

实现：`expl(s)` 存储为 $I_{struct}$ 而非文本；渲染时注入 `lang_tag` 与 `region_tag`，由统一多语言 LLM 生成。

### 0.74 UniBot-V1 最小接口子集 $I_{unibot}^{min}$

| 字段 | 必选性 | 说明 |
|---|---|---|
| `q, \dot q` | ✅ | 关节位置/速度（所有平台共有） |
| `τ` | ⚠️ | 关节力矩（无力控平台可由电流估计） |
| `f^{cont}` | ⚠️ | 接触力（无力传感器平台设为 0，置信度 0） |
| `ρ_{est}` | ✅ | 本体估计状态（由 $\mathcal{E}$ 统一输出） |
| `K^{bio}, D^{bio}, x^{eq}` | ✅ | 阻抗命令（统一为末端执行器空间） |
| `Φ_{eth}` | ✅ | 伦理契约接口（只读/写标准化） |
| `Ξ_{explain}` | ✅ | 解释总线（结构化意图输入） |
| `Γ_{comm}` | ⚠️ | 通信协议（单机模式可缺省） |

**定理 27（最小接口完备性）**：仅实现 $I_{unibot}^{min}$ 的平台仍能保证：
- 基础 locomotion 安全性（引理 63 退化版，仅依赖 `q, \dot q, ρ_{est}`）
- 伦理合规性（`Φ_{eth}` 独立于硬件）
- 可解释性（`Ξ_{explain}` 仅需结构化意图）
但**无法保证**：精细接触调节（需 `τ, f^{cont}`）、群体协同（需 `Γ_{comm}`）、跨平台迁移收益（需完整适配器）。

## 本轮最大风险

**三层架构的「契约传递链」过长且监视点稀疏**——任务层符号约束 → 技能层契约合成 → 分块层上下文 → 步级 MCL-QP 优化，每层都有**近似误差、量化损失、时延抖动**，且仅在步级设有契约监视器 $\mathcal{M}_{contract}$。若技能参数化 $\Pi_{motion}$ 因本体置信度波动产生**高频阻抗抖动**（$K^{bio}_t$ 在技能设计的包络内高频振荡），步级监视器可能因 $\epsilon_{contract}$ 容忍而**漏报**，导致物理执行偏离任务意图但未触发重规划；累积数百步后引发**任务级故障**（如本应「轻推」门把手却因阻抗抖动变成「猛撞」）。必须在**技能层、分块层**增设**中频契约监视器**（10-50Hz），检查 `K^{bio}_t` 的频谱特征与技能设计的阻抗包络一致性，而非仅依赖步级向量范数比较。
<!-- ARTIFACT:END -->
