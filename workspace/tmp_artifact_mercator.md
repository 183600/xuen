# MERCATOR v1: Marginal-value Economic Rubric-Conditioned Adaptive Trade-off Orchestrator for UniBot-V1

> 对应灵感词：**商业模式 / 云边协同**。沿用上一轮已核验的 UniBot-V1 官方事实（32 项任务、32k 演示/169h、5 类泛化、rubric 步骤分、human 回滚干扰、4 相机+本体状态、8765 起一机一端口、远程 policy server 与延迟/一致性监控）。所有分数与延迟目标均为**待验证假设**，不引用随机占位榜单。

## 0. 直觉与形式化

### 0.1 直觉先行

1. **评分是双币种收入表**：步骤分是经常性收入（拿到子目标即入账），成功率是完成奖金/转化；人类干扰是退款/流失；延迟与 GPU 秒是营业成本。策略应先保护已入账资产，再按“边际分数 / 边际成本”决定投资。
2. **云边是按价值密度成交的服务市场**：云（远程 policy server 上的大 VLA）贵、慢、强语义且多端口共享；边（机器人控制回路/低延迟 per-port 进程）便宜、快、弱语义。云只在预期分数增量除以成本足够高、且结果能在死线内到达时才值得调用；过期结果必须丢弃或做陈旧度补偿。
3. **回滚是有 ROI 的挽回动作**：不是所有被破坏的子目标都值得无限重做；应先止血（YIELD/保护），再比较挽回期望收益与机会成本/再破坏风险，失败上限后转保分（SECURE）。

### 0.2 任务、rubric 与双币种目标

任务集 $\mathcal T=\{\tau_i\}_{i=1}^{32}$，任务 $i$ 的官方 rubric

$$
\mathcal G_i=\{(g_{i,k},w_{i,k})\}_{k=1}^{K_i},\qquad \sum_{k=1}^{K_i}w_{i,k}=100.
$$

评测报告平均步骤分与平均成功率：

$$
\bar S_{step}=\frac{1}{|\mathcal T|}\sum_i \sum_k w_{i,k}\,\mathbf 1[g_{i,k}\ \text{achieved}],\qquad
\bar S_{succ}=\frac{1}{|\mathcal T|}\sum_i \prod_k \mathbf 1[g_{i,k}\ \text{achieved}].
$$

官方不公开二者合成权重，因此本方案采用**约束式 Pareto 目标**：

$$
\max_{\pi}\ \mathbb E[\bar S_{step}]\quad \text{s.t.}\quad \mathbb E[\bar S_{succ}]\ge \bar S_{succ}^{base},\qquad \mathbb E[\text{cost/episode}]\le B.
$$

即“先不牺牲成功率地提升步骤分与单位算力效率”，而非假设某个未知加权系数。

### 0.3 观测、动作与回滚

观测 $o_t=(I^{hl}_t,I^{hr}_t,I^{wl}_t,I^{wr}_t,s_t,l)$：4 路相机、本体状态 $s_t$（双臂 7+7、夹爪、下肢 15、腿部 6+6、EE 位姿）、指令句 $l$（不假设 task id）。动作向量 $a_t\in\mathbb R^{d_a}$，动作块 $A_{t:t+H}$。

人类干扰是回滚算子

$$
\mathcal H:(s_t,\rho_t)\mapsto(s'_t,\rho'_t),\qquad \rho'_t\le\rho_t,
$$

包含移动/拿走物体、破坏已完成子目标（拧回瓶盖、拉开拉链、拿走叠好的碗/第二个、拔插头、拿走锁）与遮挡。

### 0.4 云边成本与延迟模型

- 边单步时延 $T_e$（目标 $\le 20$ms，对应 30–50Hz 局部闭环）；边调用成本 $c_e$。
- 云调用端到端时延 $T_c=T_{queue}+T_{infer}+T_{net}$，按分布而非均值评估，p95 记 $T_c^{95}$；云成本 $c_c$（GPU 秒 + 占用）。
- 请求 $i$ 在时刻 $t$ 发起，结果到达时刻 $t+T_c$；动作执行时结果陈旧度 $\Delta_i=t_{exec}-(t+T_c)\ge0$。
- 死线 $D_i$：超过死线才到的云结果价值按陈旧度衰减或直接作废。

### 0.5 假设（规则可访问后核验）

1. 允许公开预训练权重（UnifoLM-WLA-1.0、MolmoAct 等）与官方 32k 数据。
2. 允许策略服务内多模块协作；若不允许机器人侧代码，则“边”=与策略同机的低延迟 per-port 进程；若要求单一网络，则把边控制器/primitive 蒸馏进快网络并保留同一 `get_action`。
3. 允许仿真恢复数据；若禁止则切换真机扰动飞轮。
4. 不依赖 task id，只使用指令句、观测与状态。

## 1. MERCATOR 总体架构

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ 边（低延迟 / 可自治）                                                         │
│  4 相机 + 本体状态 + 指令                                                     │
│    → 测试时校准 + 开放词表 grounding（可缓存）                                 │
│    → 进度 critic q_φ(k|o_t,l) + 风险 r_φ,k                                    │
│    → RVL 价值账本：V_t, V^c_t, R_t, 每候选子目标 λ_k                           │
│    → VDS 调度决策（λ_k vs 影子价格 μ_t；死线；陈旧度；端口优先级）              │
│         ├─ 边快速路径：视觉伺服/接触 primitive（30–50Hz）                      │
│         ├─ 边缓存路径：ESC 技能先验/小策略                                     │
│         └─ 云请求：带收益估计/死线/账本版本                                     │
│    → RAR 留存控制：YIELD / RECOVER / SECURE                                   │
│    → 执行 + 账本更新 + 回滚检测 + 失败片段记录                                 │
├──────────────────────────────────────────────────────────────────────────────┤
│ 云（强语义 / 共享 GPU / 批量）                                                │
│  慢 VLA：动作块 + phase + 置信度 + 发布时刻 + 过期时刻                         │
│  → 回传边；ESC 蒸馏/更新技能缓存；版本化账本合并                               │
└──────────────────────────────────────────────────────────────────────────────┘
```

## 2. Rubric Value Ledger（RVL，价值账本）

### 2.1 子目标状态与风险

进度 critic 沿用轻量视觉骨干（SigLIP/DINOv2）+ 时序 Transformer，输出子目标完成概率

$$
q_\phi(k\mid o_t,l)=\sigma(f_\phi(o_t,l))_k,\qquad k=1,\dots,K_i.
$$

用留出演示共形校准阈值 $\hat q_{1-\alpha}$ 二值化得 $\hat y_{t,k}=\mathbf 1[q_\phi(k\mid o_t,l)\ge \hat q_{1-\alpha}]$。再训练/估计一个轻量风险头 $r_{\phi,k}\in[0,1]$，输入：观测 OOD 分数、人手/遮挡检测、进度时间导数（停滞/倒退）、接触电流/力异常、干预计数器。风险头用“后续窗口内该子目标被官方 human 注记式干扰破坏”的监督目标训练（仿真扰动 + 真机 live-flight + 启发式冷启动）。

定义账本三量：

$$
V_t=\sum_{k=1}^{K_i} w_{i,k}\,q_{\phi,k}(1-r_{\phi,k})\quad\text{(风险调整后的期望步骤分)},
$$

$$
V^{c}_t=\sum_{k=1}^{K_i} w_{i,k}\,\hat y_{t,k}\quad\text{(已确认落袋分)},
\qquad
R_t=\sum_{k=1}^{K_i} w_{i,k}\,\hat y_{t,k}\,r_{\phi,k}\quad\text{(已得分风险敞口)}.
$$

其中已完成指 $\hat y_{t,k}=1$ 且尚未产生回滚确认；账本区分三态：committed（落袋）、provisional（单帧完成待确认）、lost（确认回滚）。阶段路由沿用滞回：

$$
k_t^{route}=
\begin{cases}
k_t, & k_t\ge k_{t-1}^{route},\\
k_t, & k_t<k_{t-1}^{route}\ \text{且连续 }N_{roll}\text{ 帧确认回滚},\\
k_{t-1}^{route}, & \text{otherwise},
\end{cases}
\quad k_t=\max\{k:\hat y_{t,k}=1\}.
$$

### 2.2 候选子目标的边际价值密度

对每个可执行候选（继续当前子目标 / 挽回某子目标 $k$ / 重规划 / 保分）$i$，估计：

- 执行后账本增量 $\hat{\Delta V_i}$（含成功概率与对后续子目标的解锁增益 $U_i$）；
- 预期成本 $c_i$：边成本 $c_e$ + 若走云则 $\hat T_c^{p95}$ 与 GPU 成本折算，加机会成本（占用控制带宽导致的进度损失）。

$$
\lambda_i=\frac{\hat{\Delta V_i}+U_i}{c_i},\qquad
U_i=\sum_{j>k_i}\beta^{\,j-k_i}\,w_{i,j}\,\Delta q_j\quad(\text{解锁后续子目标的前瞻价值}).
$$

$\lambda_i$ 是 VDS 调度与 RAR 挽回比较的统一货币单位（分/成本）。

### 2.3 校准与自检

- 共形覆盖：在演示与仿真/holdout 上报告每个子目标完成集的覆盖率，OOD 时提高 $a_t$ 并降低对账本信任；
- 单调/时间不回退正则 + 滞回 + 二次验证，防止单帧噪声造成账本跳变；
- 评测自检：在线记录 $V_t,V^c_t$ 轨迹并与人工/自动最终评分对比，差异大则标记“账本失准”并回放分析（不改变官方分数）。

## 3. Value-Density Edge-Cloud Scheduler（VDS）

### 3.1 在线准入：影子价格

设当前系统影子价格 $\mu_t$（分/成本单位，离线回放 + 在线对偶更新校准）。对候选请求 $i$：

$$
\text{admit}_i = \mathbf 1\big[\lambda_i > \mu_t\big]\ \wedge\ \mathbf 1\big[\text{预计到达时刻}+T_{margin}\le \text{deadline}_i\big]\ \wedge\ \mathbf 1\big[\text{云队列未超载}\big].
$$

不满足则走边快速路径或缓存路径；若所有候选 $\lambda_i\le\mu_t$ 且无高风险，直接边执行，省下云预算给后续高价值时刻。

对偶更新（在线队列/预算控制）：

$$
\mu_{t+1}=\Big[\mu_t+\eta\big(q_{cloud}(t)-Q_{max}\big)\Big]^+,
$$

$q_{cloud}$ 为云队列长度/利用率，$Q_{max}$ 为目标水位；校准 $\eta$ 使 p95 延迟受控。

### 3.2 多端口批量与公平

多端口共享云 GPU 时，按 $\lambda_i$ 分组批处理，带最小服务保底与年龄上限防饥饿：

$$
\text{batch} = \operatorname{TopB}\{\,i:\ \lambda_i>\mu_t\,\},\qquad
\text{priority}_i=\lambda_i\cdot g(\text{age}_i)\cdot \mathbf 1[\text{deadline 可行}],
$$

其中 $g(\text{age})$ 随等待时间递增（防低价值请求永久饥饿）。每端口状态隔离（沿用一机一端口、per-port 策略状态）；返回结果携带版本号防止串状态。

### 3.3 云结果契约与陈旧度补偿

云返回

$$
\big(A^{S}_{t:t+H},\;p_t(k),\;u_t,\;t_{pub},\;t_{exp},\;\text{ledger\_version}\big).
$$

边在接受时检查：

1. **时效**：若 $t_{now}>t_{exp}$ 或预计执行时陈旧度 $\Delta_i$ 使动作块前 $m$ 步已过期，则截掉过期段，只执行仍有效的尾段或整块作废；
2. **一致性**：若账本版本冲突或观测特征偏移超过阈值，触发 REPLAN/重新请求；
3. **融合**：用边上前向模型 $\hat s_{t+\Delta}=f_{fwd}(s_t,A_{t:t+\Delta})$ 对齐到当前状态，误差大则提高 arousal、缩短动作块。

### 3.4 边侧技能缓存（ESC）

云把慢模型输出的 phase/技能参数蒸馏为边候选缓存项

$$
\text{key}=(l_{\text{emb}}, \text{affordance/物体特征}, \text{phase}),\qquad
\text{value}=(\pi_{\text{edge}}, \text{primitive params}, \text{validity features}).
$$

- 命中判定：特征距离 $\le\tau_{cache}$ 且账本无回滚冲突；
- 命中则免云调用，仅用边策略/primitive 执行并由 critic 验证；
- 失效：OOD、物体被替换（未见物体设置）、连续失败、账本版本冲突；
- 缓存更新走版本化账本协议；云不可达时边进入降级自治，记录待补账事件，恢复后合并。

### 3.5 降级与故障语义

| 状态 | 触发 | 行为 |
|---|---|---|
| 正常云边 | 云可达、$\lambda_i>\mu_t$、死线可行 | 云规划 + 边执行/缓存 |
| 云拥塞 | 队列超水位或 p95 超阈 | 提高 $\mu_t$，更多走边/缓存，缩短块长 |
| 云超时/断连 | 无响应或过期 | 边自治：缓存/primitive/保守保分，记录事件 |
| 陈旧结果 | $t_{now}>t_{exp}$ | 丢弃过期段，验证后重规划 |
| 账本冲突 | 版本/特征不一致 | 以保护已落袋子目标优先，保守合并并复核 |

## 4. Retention-Aware Recovery（RAR）

### 4.1 挽回 ROI 决策

当确认已得子目标 $k$ 被破坏/拿走/遮挡（连续 $N_{roll}$ 帧），先执行 YIELD（停止末端运动、保持夹爪/姿态，防继续丢分），重估账本；比较：

$$
\text{ROI}_{rec}(k)=\frac{p_{rec}(k)\,w_{i,k}-C_{lost}(k)}{C_{exec}(k)+C_{risk}(k)},
$$

其中 $p_{rec}(k)$ 由历史恢复成功率与 critic 置信度估计；$C_{lost}(k)$ 为恢复期间错过的更高价值进度机会；$C_{exec}$ 为预期延迟/算力；$C_{risk}$ 为恢复动作可能破坏其已完成资产的风险加权。仅当 $\text{ROI}_{rec}>\tau_{ROI}$ 且剩余挽回次数 $<M_{rec}$ 时进入 RECOVER，否则转 SECURE。

### 4.2 元动作表

| 元动作 | 触发（经济/风险解释） | 行为 |
|---|---|---|
| CONTINUE | $\lambda_{\text{continue}}>\mu_t$、$R_t$ 低 | 当前动作块 + 边快控 |
| YIELD | 人手进入/遮挡/移动物体/拿走目标 | 冻结防流失，等待并重估账本 |
| RECOVER | 确认回滚且 $\text{ROI}_{rec}>\tau_{ROI}$ | 条件生成“恢复子目标 $k$”动作块，边/primitive 执行，critic 复验 |
| REPLAN | 云结果过期/低置信/OOD/高 $R_t$ | 提高 $\mu_t$ 允许云调用或加候选 $M$，重估 $\lambda$ |
| SECURE | 剩余子目标 $\lambda$ 低或挽回失败超限 | 锁定已落袋资产，只做低风险最高价值剩余子目标 |

### 4.3 保分（SECURE）的明确规则

当继续探索的边际期望 $\mathbb E[\Delta V-\text{risk}]$ 低于保守执行：

1. 选当前可完成且分值最高、风险最低的子目标；
2. 用保守 primitive/边策略完成并验证；
3. 若都不可行，保持姿态/终止动作，避免破坏已落袋子目标（如 T06 已有红 30 + 绿 30、黄 40 风险极高时优先保住 60 分）。

### 4.4 人类干扰留存率指标

定义留存率（retention）与挽回 ROI：

$$
\text{Retain}=\frac{\sum_{k\in\mathcal R_{roll}}\mathbf 1[k\ \text{最终完成}]}{|\mathcal R_{roll}|},\qquad
\text{RecoverROI}=\frac{\Delta S_{step}^{rec}}{\text{额外延迟或算力}}.
$$

## 5. Unit-Economics Training Allocation（UEA）

离线用账本回放估计各任务/子目标/数据类型的边际收益：

- 对每个任务 $i$、子目标 $k$、数据类型 $d$（官方 BC、仿真恢复、真机扰动、primitive 蒸馏），估计单位训练/标注成本带来的 $\Delta V$；
- 按价值密度分配预算，同时保留最低覆盖比例（防长尾遗忘）与安全检查（硬任务保底）；
- 高接触/变形体（毛巾、针管、耳机小物、拉链、插头、瓶盖）优先真机/primitive；低 gap 刚性任务用仿真扩恢复数据；
- 用仿真 gap 权重 $w_{sim}=e^{-\lambda d_{gap}}$（沿用上一轮 RDE 思路：视觉/动力学/接触差）。

UEA 是“投资组合”而非硬性替换，输出每轮数据配比与模型容量预算。

## 6. 在线推理伪代码

```python
def mercator_step(obs, instruction, state):
    # ---- 边：感知与账本 ----
    obs = calibrate_visual(obs, state.demo_stats)
    target = ground_target(instruction, obs)  # 可命中边缓存
    state.update_target(target)

    q, r = progress_and_risk(obs, instruction)  # 子目标完成概率与风险
    y_hat = conformal_threshold(q, state.tau_q)
    ledger = update_ledger(q, r, y_hat, state.rubric_weights, state.prev_ledger)
    state.prev_ledger = ledger  # V_t, V^c_t, R_t, 三态

    # ---- 回滚确认与先止血 ----
    if human_interference(obs) or target_taken(obs, target):
        state.record_intervention()
        return yield_hold_position(state)  # 冻结；下轮重估

    if confirmed_rollback(ledger, state, N_roll=5):
        k_star = last_confirmed_subgoal(ledger)
        roi = estimate_recover_roi(k_star, ledger, state)
        if roi > state.tau_roi and state.rec_tries < state.M_rec:
            state.rec_tries += 1
            return recover_subgoal(k_star, obs, state)  # 慢模型条件/边 primitive
        else:
            return secure_partial_credit(obs, q, ledger, state)

    # ---- VDS：候选动作/子目标价值密度 ----
    candidates = build_candidates(obs, q, ledger, state)  # 继续/缓存/云/恢复
    for c in candidates:
        lam[c] = estimate_delta_value(c, ledger, state) / estimate_cost(c, state)

    meta = vamc_economic_decision(ledger, candidates, lam, state)
    if meta == "SECURE":
        return secure_partial_credit(obs, q, ledger, state)
    if meta == "REPLAN":
        state.mu *= state.mu_up_factor  # 提高云准入/放宽候选
        state.need_new_chunk = True

    # ---- 边缓存优先 ----
    if cache_hit(obs, instruction, state) and not state.need_new_chunk:
        action = edge_cache_controller(obs, state, state.cached_primitive)
        state.record_action(action)
        return action

    # ---- 云调度与陈旧度处理 ----
    req = select_cloud_request(candidates, lam, state.mu, state.deadlines)
    if req is not None and cloud_ready(state):
        chunk, conf, t_pub, t_exp, ver = cloud_request_async(req, obs, instruction)
        if not stale(chunk, t_pub, t_exp, ver, state):
            state.chunk = compensate_staleness(chunk, obs, state)
        else:
            state.need_new_chunk = True  # 过期则回边保守执行

    # ---- 边快控制器执行 + 验证 ----
    H_t = adaptive_horizon(ledger, state)
    action = edge_fast_controller(obs, state.chunk, target,
                                  state.primitive, H_t, ledger, state)
    state.record_action(action)
    if progress_stalled(state) or progress_regressed(state):
        state.need_new_chunk = True
    return action
```

## 7. 训练流程与损失

| 阶段 | 内容 | 产出 |
|---|---|---|
| S0 | 加载 UnifoLM-WLA-1.0，官方数据复现/微调 | $\pi_S^0$ |
| S1 | rubric 解析、子目标伪标注、critic + 风险头、共形校准 | $q_\phi,r_\phi,\tau_q$ |
| S2 | 边快控制器/primitive 蒸馏、缓存技能 | $\pi_F$、ESC 缓存 |
| S3 | 扰动/恢复数据（仿真 gap 加权或真机）+ 挽回策略 | 恢复策略、ROI 阈值 |
| S4 | VDS 影子价格回放校准、多端口压测、UEA 配比 | MERCATOR 完整系统 |

总损失：

$$
\mathcal L=\mathcal L_{BC}
+\lambda_1\mathcal L_{RPD}
+\lambda_2\mathcal L_{risk}
+\lambda_3\mathcal L_{rec}
+\lambda_4\mathcal L_{lat}
+\lambda_5\mathcal L_{cal}
+\lambda_6\mathcal L_{reg}.
$$

- $\mathcal L_{BC}$：官方演示行为克隆（可按 $w_k$ 做 progress-weighted）；
- $\mathcal L_{RPD}$：进度 critic BCE + 保序 + 时间不回退 + 单调；
- $\mathcal L_{risk}$：子目标被回滚的二元/时序预测（focal/BCE）；
- $\mathcal L_{rec}$：恢复轨迹 BC + 恢复后 critic 复验；
- $\mathcal L_{lat}$：随机延迟/陈旧度下的动作对齐（时间条件输入 + 前向状态预测）；
- $\mathcal L_{cal}$：共形校准/分位数回归；
- $\mathcal L_{reg}$：EMA/权重衰减/对基线的 KL。

## 8. 实验设计

### 8.1 基线

UnifoLM-WLA-1.0（同源最强基线）、MolmoAct 7B、WALL-OSS-0.5 4B、DreamZero 14B、GR00T N1.5 3B、BC-only、手写 phase/HSV 基线、上一轮 RAPID-OP（作为强消融）。

### 8.2 消融（经济与云边各一组）

| 变体 | RVL | VDS | RAR | ESC | UEA | 目的 |
|---|---|---|---|---|---|---|
| A0 | × | × | × | × | × | 纯 BC / 基线 |
| A1 | ✓ | × | × | × | × | 价值账本收益 |
| A2 | ✓ | ✓ | × | × | × | 价值密度调度收益 |
| A3 | ✓ | ✓ | ✓ | × | × | 留存/挽回收益 |
| A4 | ✓ | ✓ | ✓ | ✓ | × | 边缓存/降级收益 |
| A5 | ✓ | ✓ | ✓ | ✓ | ✓ | 完整 MERCATOR |

补充单变量：固定 30Hz 云调用 vs VDS；固定恢复重试 vs RAR；无陈旧度处理 vs 陈旧度补偿；按 task 均匀预算 vs UEA。

### 8.3 指标

**官方口径**：平均成功率、平均步骤分（0–100）。

**经济/云边口径**：
1. 每 GPU 秒步骤分（score per GPU-second）与每云调用步骤分（score per cloud call）；
2. 云调用频率、边自治比例（cloud-free execution ratio）、缓存命中率与命中后成功率；
3. 陈旧结果比例、deadline miss 率、p50/p95/p99 端到端延迟、有效控制频率（是否稳定 30Hz）；
4. 多端口并发下各端口公平性（min/mean 步骤分、饥饿率、状态串扰=0 校验）。

**恢复/风险口径**：
5. 被回滚子目标的留存率 Retain、RecoverROI、误恢复率（把正常波动当回滚触发恢复的比例）、SECURE 触发后的保分效果；
6. 未见物体/背景差异/人类干扰各设置下的步骤分与成功率；
7. 账本校准：critic 共形覆盖率、风险头 AUROC、$V^c_T$ 与官方评分的一致性误差。

### 8.4 协议与压力测试

- 32 任务 × 5 设置 × 10 episodes/方法；3 seeds；均值 ± 95% CI；配对 Wilcoxon $p<0.05$。
- 先跑 8 个 hard 任务（T05/T09/T10/T12/T14/T16/T28/T29）快速迭代。
- 云边压力：人为注入 0–300ms 网络抖动、云排队突发、单端口断连、多端口并发（2/4/8 ports 共享 GPU），报告 p95 与降级行为；用自己的调度器对比固定云调用。
- 恢复数据抽检：仿真样本真机抽检 10%，任务失败率 >20% 回退真机；规则禁止仿真时走真机扰动 fallback。

### 8.5 预期结果（目标，非保证）

| 指标 | 基线假设 | MERCATOR 目标 |
|---|---|---|
| 平均步骤分 | 25–40 | +15–25 分 |
| 平均成功率 | 10–20% | 不下降，目标 +5–10 个百分点 |
| 每 GPU 秒步骤分 | 基线 | +30–60% |
| 被回滚子目标留存率 | 无显式恢复 | 50–70% |
| p95 边控制反应 | 受云延迟拖累 | <100ms 稳定边路径 |
| 多端口状态串扰 | — | 0（版本化账本+端口隔离） |

## 9. 风险、缓解与诚实边界

| 风险 | 描述 | 缓解 | 残余风险 |
|---|---|---|---|
| 规则未知 | 边侧代码/缓存/多模型/仿真是否允许 | 手册可访问后立即核验；边=同机 per-port 进程；单网络则蒸馏 | 规则收紧导致架构简化 |
| 账本失准 | $q_\phi,r_\phi$ 偏差放大到调度/恢复 | 共形校准、滞回、二次验证、可撤销动作、日志回放 | 变形体/遮挡边界仍可能错 |
| 调度近视 | 贪心 $\lambda$ 忽略长程解锁 | 前瞻项 $U_i$、保底调用预算、离线回放校准 $\mu$ | 极长程任务仍难估 |
| 影子价格震荡 | 在线对偶更新不稳 | 低学习率、限幅、离线回放初始化 | 突发负载下 p95 波动 |
| 云排队/多租户 | 共享 GPU 使 p95 爆炸 | 批处理、死线、公平年龄项、降级自治 | 极端并发仍可能超时 |
| 陈旧动作 | 云返回过时导致接触失败 | 过期截断/作废、前向模型补偿、特征一致性检查 | 快速动态物体 |
| 缓存陈旧 | OOD 物体误用缓存技能 | 特征门控、置信阈值、连续失败失效 | 未见物体语义相近时 |
| 挽回过度 | 反复恢复破坏已得资产 | ROI 门槛、$M_{rec}$ 上限、SECURE 兜底 | 高价值子目标可能多耗时间 |
| 榜单不可信 | 页面为随机生成占位 | 不引用榜单数字；以官方 rubric/接口/真机复现为准 | 无法提前预知对手水平 |
| 单一网络约束 | 规则要求单一模型 | 蒸馏 primitive/缓存进快网络，保持 `get_action` | 蒸馏损失与容量限制 |

**本轮最大风险**：账本质量与影子价格估计共同决定“省钱/花钱”和“恢复/保分”的时机；一旦失准，会在错误时机调用云或放弃子目标，反而丢失本可拿到的步骤分。

## 10. 来源

1. UniBot World Challenge, Challenges：https://unibot.unitree.com/challenges.html
2. 官方逐任务 rubric（T01–T32 均核验），如 T06：https://unibot.unitree.com/tasks_v2/color_arrangement/info.json ；T01：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json ；T16：https://unibot.unitree.com/tasks_v2/fold_towel/info.json
3. 排行榜页（“coming soon”遮罩，源码注释为随机生成，故不引用具体分数）：https://unibot.unitree.com/leaderboard.html
4. 提交模板与策略接口：https://github.com/unitreerobotics/unibot_submission
5. 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. UnifoLM-WLA：https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
7. MolmoAct：https://arxiv.org/abs/2508.07917
8. WALL-OSS-0.5：https://arxiv.org/abs/2605.30877
9. DreamZero：https://arxiv.org/abs/2602.15922
10. GigaBrain-0：https://arxiv.org/abs/2510.19430
11. GR00T N1.5：https://github.com/NVIDIA/Isaac-GR00T
12. 参赛者证据：https://github.com/palontologist/unibot-muscle-memory ；https://huggingface.co/palontologist/found34-muscle-memory ；https://huggingface.co/datasets/21givenchy/found34-unibot-live-flights
13. 参赛手册（当前不可访问，待核验）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中）；https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英）

## 11. 结论与一句话下注

MERCATOR 把官方 rubric 变成双币种价值账本，把云 GPU 变成按步骤分边际收益交易的服务，把人类回滚变成带 ROI 的留存挽回问题；通过 RVL + VDS + RAR + ESC 的协同，在有限延迟与算力预算下优先保住并抬升步骤分，再竞争整任务成功率。

**一句话下注：先算清“每一分从哪里来、每一毫秒花到哪里去”，再用价值账本驱动云边调度与留存挽回；如果只能先做一个模块，仍先做可审计、可校准的 RVL 价值账本。**
