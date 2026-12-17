# 57. TurnTalk-WB：流式轮次对话式操作 × 端点闸 × 自他归因 × 创新点账本

**——从「操作是开环块生成」到「操作是流式轮次对话」的核心论点收敛：EndpointGate（I568）与 EchoCancel（I569）两个可证伪新机制，其余组件明确降级或合并**

**动机**：U56 的 PACT-WB 已把官方评分卡变成块边界可验证/可恢复的任务树，并沉淀了 I551–I567 共十七项；但这也产生了两个结构性问题：① **创新点通胀**——十七项并列，没有一条能被评审当作"本文主张"的主线，也无法各自给出"只有它能解释"的消融；② **轮次语义缺失**——ScoreTree 在块边界对谓词做单次判定（会**过早提交**），PassCache 只知道"状态变回去了"（不知道**是谁**造成的）。本轮灵感词「语音交互」给出精确的问题结构迁移：语音交互的真正难题（去掉麦克风）是**流式轮次管理**——端点检测、打断与回声消除、修复、指代消解、流式延迟——它们在操作回合里一一同构。本轮灵感词「论文创新点」则要求**收敛**：只保留"迁移后真产出新机制 + 可证伪消融 + 效应签名"的映射，其余降级。于是 U57 的主线收敂为 **T1 流式轮次对话式操作（TurnTalk）**，新机制只有两个：**I568 EndpointGate（端点闸）** 与 **I569 EchoCancel（自他归因）**；并新增 **I570 DialogueLedger**（表示/基础设施）与 **I571 ContributionLedger**（把"论文创新点"制度化的流程主产物）。

**符号继承**：U55 定义 169–177、U56 定义 178–183 全部沿用（块时钟 $t_k$、任务树 $\mathcal T_\tau$、技能库 $\mathcal B$、线索信号 $c_t$、腰部链 $\mathcal K_{WB}$、通过态签名 $\sigma_j$、探针集 $\mathcal P$、门 $G$）。U57 新增：轮次 $\tau$、言语行为 $\alpha$、端点状态 $s^{ep}_\varphi\in\{\text{pending},\text{confirmed},\text{expired}\}$、归因标签 $\beta\in\{\text{self-fail},\text{other-human},\text{noise},\text{unknown}\}$、残差 $e_t$、可识别性见证 $\omega$、创新点条目 $c$。

### 一、本轮检索事实 → 设计决定（语音交互问题结构迁移；研究纪律：非竞赛接口事实）

| 语音/对话领域成熟问题结构（概念来源） | 结构同构的操做问题 | 是否迁移出新机制 | 对应组件 |
|---|---|---|---|
| **端点检测**：VAD 仅给观测，endpointing 是策略；cut-off vs sluggish 权衡，固定阈值两头不讨好（LiveKit/Twilio；Stivers et al. 2009 轮次间隙 ~200ms） | ScoreTree 块边界单次判定 → 谓词瞬时成立即推进（**过早提交**） | **是**：dwell-time/连续块确认 + 代价最优 $m_\varphi,D_\varphi$ | I568 |
| **barge-in / 回声消除**：区分真打断 / backchannel / 对第三人说话 / 背景噪声 / 自身回声；只记对方真听到的内容（FD-Bench v1.5 四分类） | PassCache 只检"变回去了"，不辨**人改的 / 自身失败 / 噪声**；恢复策略无法分派 | **是**：前向模型残差 + 正交见证 → 归因标签改写恢复策略 | I569 |
| **修复 repair / grounding**：misunderstanding vs non-understanding；grounding 状态可撤销（Skantze GALATEA） | CheckTree 三值 unknown + 恢复动作库 | 否（已有）→ 维持为修复动作层 | I554/I564 |
| **指代消解 reference resolution**：代词绑定哪个对象/位置；同视角异阶段叠加歧义 | 线索解耦检索 obj/spa | 否（已有机制）→ 重定位为"指代消解" | I561 |
| **流式延迟**：每 stage 可流式、p95 与 cutoff 权衡 | §6 延迟预算 / 块时钟 | 否（工程基线） | I556 ChunkGuard |
| **grounding 账本**：显式记录"哪些内容已 grounded + 置信度" | 每轮次记录言语行为/指代/端点/归因/延迟 | 表示层（非机制） | I570 |
| 竞赛一手事实（U56 核对，沿用） | `action.pivot`[7] shared 必返；`lower_body`[15] 可声明；§6 记录延迟与动作内容；榜单遮罩 | 约束环境 | 全局 |

**纪律**：UniBot README 无音频/语言接口；本轮**不臆造语音通道**，只迁移"问题结构"。每条映射都要过"是否产出新机制"门槛；不过门槛的归为叙事/支撑，不计入创新点。

### 二、U56 → U57 架构增量与依赖

```
                   ┌──────────── T1 流式轮次对话式操作（核心论点） ────────────┐
支撑/测量（降格）       新机制（本轮主攻）                         表示/流程
I562 WaistChain ──┐   I568 EndpointGate ──┐                   I570 DialogueLedger
（+归因正交见证）  ├──> ScoreTree / tick <─┘（端点状态机）      （轮次记录，校准数据源）
I563 PivotProbe ──┘        ▲                                      │
I561 SkillBank（指代消解）  │ 谓词/块时钟                           │
I565 PassCache（打断检测侧）┘                                      ▼
                 I569 EchoCancel（残差+见证→归因→恢复分派）<── CheckTree(I554)/WBRecovery(I564)
                              │
                              └─(无见证)→ 退回 unknown + reobserve

I567 RoadGate（何时做） ∥ I571 ContributionLedger（凭什么算创新/怎么证伪）
```

依赖规则：I568 只依赖 ScoreTree 谓词与块时钟，可先离线校准；I569 依赖 I570 账本与一个"仅自身"前向模型，且**必须**有正交见证才允许输出非 unknown 归因；I570 无前置依赖、开销常数；I571 是流程产物、不占运行时预算。I561/I562/I563/I564/I565 维持原地位（仅角色重新定位）。

### 三、形式化定义（U57 定义 184–188，继承至 183）

**定义 184（流式轮次）**：将块时钟上的交互建模为轮次序列 $\{(\tau_k,\alpha_k,c_k)\}$。轮次 $\tau_k$ 覆盖块区间 $[b_k,b_{k+1})$；言语行为
$$\alpha_k\in\{\text{assert},\text{query},\text{repair},\text{backchannel}\}$$
其中 assert=执行/推进、query=重观测/主动求信息、repair=重验/修复、backchannel=确认但不推进。"另一端"为环境与人，其行为在观测上体现为与自身命令不可解释的残差（见 Def 187）。指代 $c_k\in\{\text{obj},\text{spa},\bot\}$ 沿用 U56 定义 179。

**定义 185（轮次账本 DialogueLedger）**：每块追加一条记录
$$\ell_t=(t,\ \alpha_t,\ c_t,\ s^{ep}_t,\ \beta_t,\ t_{\text{lat}},\ \text{hit})$$
（时间/块号、言语行为、指代、端点状态、归因标签、$get\_action$ 延迟、检索命中），字段取值与 U56 CertV11-PACT/§6 审计兼容。$\ell_{1:T}$ 作为端点参数与归因规则的**校准与复现数据源**。

**定义 186（端点闸 EndpointGate）**：对谓词 $\varphi$，给定块边界真值序列 $v_\varphi(t)\in\{0,1\}$，提交规则为
$$\mathrm{commit}_\varphi(t)=1 \iff \big(\forall s\in[t-m_\varphi,\,t],\ v_\varphi(s)=1\big)\ \lor\ \big(\tau^{\text{dwell}}_\varphi\ge D_\varphi\big),$$
其中 $(m_\varphi,D_\varphi)$ 为逐谓词参数，由代价最优确定：
$$(m_\varphi^*,D_\varphi^*)=\arg\min_{m,D}\ \lambda_{\text{prem}}\,\mathbb E[\text{premature}(m,D)]+\lambda_{\text{late}}\,\mathbb E[\text{late}(m,D)]+\lambda_{\text{t/o}}\,\mathbb E[\text{timeout}(m,D)],$$
并设超时上限 $D^{\max}_\varphi$ 退化到单块判定（避免永不提交）。与 PassCache(Def 182) 互为时序两侧：PassCache 处理 confirmed→regressed，EndpointGate 处理 pending→confirmed。

**定义 187（自他归因 EchoCancel）**：设状态向量 $x_t$（含 `lower_body`、末端位姿、夹爪开度、对象中心几何摘要），已发命令 $a_t$（由账本给出），"仅自身"前向模型 $\hat x_{t+1}=f(x_t,a_t)$，残差
$$e_{t+1}=x_{t+1}-\hat x_{t+1}.$$
归因映射 $\beta=\mathrm{Attr}(e,\omega)\in\{\text{self-fail},\text{other-human},\text{noise},\text{unknown}\}$，其中正交见证集合 $\omega$ 可含：基座漂移率（I562）、与命令像 $\mathrm{Im}(J_{\text{self}})$ 正交方向的状态变化、画面中人的可见动作线索。恢复策略按归因分派：
$$\pi_{rec}(\beta)=\begin{cases}\text{retry / local-replan}, & \beta=\text{self-fail}\\ \text{replan-from-new-state (不修人做的事)}, & \beta=\text{other-human}\\ \text{reobserve}, & \beta=\text{noise}\\ \text{unknown→reobserve/重验}, & \beta=\text{unknown}\end{cases}$$

**定义 188（可证伪创新点 / ContributionLedger）**：每条创新点
$$c=(\text{claim},\ \text{mech},\ \text{ablate},\ \text{signature},\ \text{demote}),$$
`ablate` 指"移除该机制后，性能下降必须集中在 signature 预测的 regime"的唯一解释性消融；`signature`$=(\mathcal R_{\text{gain}},\mathcal R_{\text{neutral}},\mathcal R_{\text{harm}})$ 为预期增益/中立/可能变差的区间；`demote` 为证伪后降级去向（主线→支撑/度量→附录→删）。U57 账本见第七节。

### 四、正确性论证（命题 57–60）

**命题 57（端点闸的代价最优与单调性）**：设 premature 与 late 的代价为 $\lambda_{\text{prem}},\lambda_{\text{late}}>0$，谓词真值在真实完成前后为含噪过程。则：(i) 期望代价在 $(m,D)$ 的有限网格上可达最小（存在有限最优）；(ii) 最优确认长度 $m^*$ 关于代价比 $\lambda_{\text{prem}}/\lambda_{\text{late}}$ 单调不减；(iii) 当谓词真值在完成前出现"瞬时满足后回归"的概率越高，$m^*$ 越大。直觉：过早提交越贵，越应多等；这与语音端点检测"cut-off 代价越高→静音阈值越长"的经典单调性一致。∎

**命题 58（自他归因的可识别性边界）**：若外部作用在状态上的像与自身命令的像重叠，即存在 $\Delta_{\text{self}},\Delta_{\text{other}}$ 使 $x_{t+1}$ 可由两者分别解释（$\mathrm{Im}(J_{\text{self}})\cap \mathrm{Im}(J_{\text{other}})\neq\emptyset$）且无独立见证 $\omega=\emptyset$，则归因不可识别（存在两个世界产生同分布观测但归因不同）。因此 EchoCancel 输出非 unknown 归因的**必要条件**是 $|\omega|\ge 1$（至少一个正交见证）。推论：无见证时诚实退回 unknown+reobserve 是唯一可辩护策略，而非猜测。∎

**命题 59（创新点的唯一解释性判据）**：对创新点 $c$ 及其消融（移除机制 mech），若性能下降在 $\mathcal R_{\text{gain}}$ 显著、在 $\mathcal R_{\text{neutral}}$ 不显著（在容差内），则机制贡献被唯一识别；若下降在全体 regime 近似均匀，则存在混杂（confound），不能声称 $c$ 是来源。这为"论文创新点"提供可操作的可证伪判据。∎

**命题 60（轮次框架的增益上界——"优雅但正交"风险的形式化）**：设框架只作用于事件集 $\mathcal E=\mathcal E_{\text{prem}}\cup\mathcal E_{\text{interf}}$（过早提交与人为干扰），单事件最大增益为 $\Delta_{\max}$，事件频率为 $p=|\mathcal E|/N_{\text{block}}$。则总期望增益 $\mathbb E[\Delta]\le p\,\Delta_{\max}$。故存在阈值 $p_0$：当 $p<p_0$ 时，框架的分数收益小于评测噪声/实现成本。**这直接把本轮最大风险变成可测的第一道门**：先做事件频率普查，再决定是否投入 I568/I569。∎

### 五、算法伪代码

```python
# ---------- 事件频率普查（第一道门；先于一切建模） ----------
def event_frequency_census(demos, human_notes, task_cards):
    prem, interf = [], []
    for ep in demos:
        v = predicate_truth_sequence(ep, task_cards)         # 每块谓词真值
        for phi in predicates(task_cards):
            # 过早提交候选：瞬时满足后回归
            prem += detect_transient_pass_then_regress(v[phi], window=W)
        interf += attribute_external_change(ep, human_notes) # 人为干扰事件（标注+状态突变）
    freq = {'premature': len(prem)/total_blocks(demos),
            'interference': len(interf)/total_blocks(demos)}
    gate = (freq['premature'] >= p0_prem) or (freq['interference'] >= p0_interf)
    return freq, gate                                    # 命题60: 不达阈则降级为"叙事价值"

# ---------- I568: EndpointGate ----------
def endpoint_commit(v_phi, m_phi, D_phi, t, last_start, D_max):
    if all(v_phi[s] == 1 for s in range(t - m_phi + 1, t + 1)):
        return True, 'confirmed'
    if last_start is not None and (t - last_start) >= D_phi:
        return True, 'confirmed'
    if last_start is not None and (t - last_start) >= D_max:   # 超时退化，避免永不提交
        return True, 'confirmed-timeout'
    return False, 'pending'

def calibrate_endpoint_per_predicate(v_seqs, cost=(lambda_prem, lambda_late, lambda_to)):
    for phi in v_seqs:
        grid = [(m, D) for m in range(1, M+1) for D in range(0, Dmax_phi+1, 1)]
        (m_phi, D_phi) = argmin(grid, obj=cost_over(v_seqs[phi], grid, cost))
    return {(m_phi, D_phi)}                              # 存表；运行时 O(m_phi) 滑动窗口

# ---------- I569: EchoCancel ----------
def self_other_attribution(x_t, a_t, x_t1, ledger, witnesses):
    xhat = f_self(x_t, a_t)                              # 仅自身前向模型
    e = x_t1 - xhat                                      # 残差 = 外部作用候选
    if norm(e) < eps_noise:
        return 'noise'
    if is_in_self_image(e, J_self(x_t)):
        return 'self-fail'                               # 命令可解释的偏差
    if witnesses.has_orthogonal(e) or witnesses.base_drift(ledger):
        return 'other-human'                             # 有正交见证才允许非unknown
    return 'unknown'                                     # 命题58: 无见证不猜

def recovery_dispatch(beta, state):
    return {'self-fail': retry_or_local_replan,
            'other-human': replan_from_new_state,         # 不"修"人做的事
            'noise': reobserve,
            'unknown': reobserve_then_reverify}[beta](state)

# ---------- 运行时 tick（U56 PACT 之上的增量；仅列改动点） ----------
def U57_TurnTalk_tick(obs, ctx):
    x = ctx.adapter.map_obs(obs)
    ctx.pose.update_chain_wb(x.lower_body, ctx.calib_wb)
    verdicts = ctx.tree.evaluate_predicates(ctx.pose, x)
    verdicts = ctx.passcache.apply(verdicts, x)                    # 打断检测侧（回归）
    verdicts = ctx.endpointgate.apply(verdicts, x, ctx.clock.t)    # I568: pending->confirmed

    # 若谓词回归/失效：先归因再分派恢复（I569）
    if any(v == 'unknown' or regressed(v) for v in verdicts.values()):
        beta = self_other_attribution(ctx.prev_x, ctx.prev_a, x,
                                      ctx.ledger, ctx.witnesses(obs))
        ctx.tree.apply_recovery(recovery_dispatch(beta, x))       # 按归因改写恢复策略

    opt = ctx.tree.active_option()
    c = ctx.tree.cue_signal(opt)                                  # 指代消解（I561）
    ex = ctx.bank.retrieve(x, opt.skill, c, k=2)
    A = ctx.policy.generate_chunk(x, opt.skill, ctx.pose.residual(opt),
                                  exemplar_tokens=ex, prev_tail=ctx.prev_tail, T_a=ctx.T_a)
    A = ctx.guard.clip_envelope(A, x, opt)
    A.pivot = ctx.pivot_policy(x, opt, verdicts)
    ctx.ledger.append_dialogue(A, verdicts, alpha=speech_act(opt), endpoint=ctx.endpointgate.state(),
                               attribution=ctx.last_beta, latency=ctx.timer.elapsed())  # I570
    ctx.prev_x, ctx.prev_a, ctx.prev_tail = x, A, A
    return ctx.adapter.to_action_dict(A, token=ctx.token, control_space=ctx.control_space)
```

### 六、复杂度与运行时预算

| 模块 | 复杂度/开销 | 说明 |
|---|---|---|
| EndpointGate | O($m_\varphi$) 滑动窗口 / 块；毫秒级 | 逐谓词计数；超时退化防永不提交 |
| EchoCancel | O(d) 残差 + 前向模型前向；毫秒级 | 仅回归/unknown 时触发，非每块 |
| DialogueLedger | 每块 +7 字段，异步落盘 | 常数开销，不改 p95 |
| ContributionLedger | 离线流程产物 | 零运行时 |
| 沿用的 PACT/I561–I565 | 同 U56 | 主线延迟预算不因 U57 改变 |

`get_action` 热路径增量 ≈ 端点滑动窗口 + 偶发残差计算；p95 延迟预算沿用 U56。

### 七、创新点账本（本轮流程主产物 I571；对应 Def 188）

| 条目 | claim（可被推翻的主张） | mech | unique-explanation ablate | signature（预期） | demote |
|---|---|---|---|---|---|
| **T1** | 把操作建模为流式轮次对话能统一并改进判定-恢复 | 框架 + I568+I569 | 移除轮次层退化为 U56 PACT | 仅在 $\mathcal E_{\text{prem}}\cup\mathcal E_{\text{interf}}$ 高发 regime 增益 | 若命题60 频率低 → 降为"分析视角" |
| **I568** | 阶段提交需要 dwell-time/hysteresis，而非单块判定 | EndpointGate | 只把提交规则换回单块判定 | premature 高发谓词（易晃目标）增益；稳定刚体上中立 | 中性/负 → 并入 ChunkGuard 参数 |
| **I569** | "谁导致的"应作为一等变量进入恢复策略 | EchoCancel | 保留检测但去掉归因（统一走 unknown 重验） | 有人为干扰的回放集上增益；无干扰/无见证上必须中立且不误归因 | 不可识别率高 → 只保留检测 |
| I561 | 线索解耦检索免疫 OPTIC 偏置 | SkillBank | 换回朴素检索（已有 U56 设计） | 未见物品 split 增益 | 保留（支撑：指代消解） |
| I562 | lower_body 可在零动作风险下修正标定并做见证 | WaistChain | 回退固定链 | 腰动帧重投影残差下降；另供 I569 见证 | 度量/使能，非主线卖点 |
| I563 | pivot[7] 语义可被系统化探测并给出安全包络 | PivotProbe | 回退显式零向量 | 调试模式报告 + 默认策略决策 | 测量贡献 |
| I564 | 全身恢复动作可门控启用 | WBRecovery | 关闭恢复库 | 扰动回放集 | 修复动作库（门控不变） |
| I565 | 通过态签名缓存可检测人为撤销 | PassCache | 去掉签名缓存 | 回归检测 P/R | 打断检测侧 |
| I566/I567 | 仿真精修 / 门控路线图 | — | — | — | 附录/流程，沿用 |

**收敛结果**：1 条主线（T1）+ 2 个新机制（I568、I569）+ 2 个支撑机制（I561、I565）+ 2 个度量/使能（I562、I563）+ 修复动作（I564、I570 基础设施）+ 附录/流程（I566、I567）。**不再声称十七项并列贡献**。

### 八、实验设计（第一道门是"事件频率普查"，先于一切建模）

1. **事件频率普查（命题 60 的直接检验）**：在官方 33k 演示 + `human_*` 说明上统计"过早提交"与"人为干扰"两类事件的频率 $p$。若低于阈值 $p_0$ → 立即把 T1 降级为分析视角，停止 I568/I569 算力投入。
2. **EndpointGate 校准与消融**：对谓词真值序列注入"瞬时满足后回归"，扫描 $(m,D)$ 得代价曲线；预言：增益集中在易晃目标，稳定刚体上中立（命题 59 的唯一解释性）。
3. **EchoCancel 归因混淆矩阵**：扰动回放集（人重开盒/翻毛巾/拿走碗）上测 self-fail / other-human / noise / unknown 混淆矩阵；有/无正交见证（如关掉基座漂移见证）的对照；检验"无见证→unknown"的保守性（命题 58）。
4. **恢复分派收益**：有归因 vs 无归因（统一重验）的恢复成功率与步骤分；假归因代价。
5. **DialogueLedger 复现性**：验证账本字段可重建每轮次判定，离线可复算。
6. **沿用 U56 实验**（WaistChain A/B、PivotProbe、SkillBank OPTIC 式、PassCache 回归检测）作为支撑/度量证据，不重复计入新机制贡献。

### 九、风险登记 R559–R566（继承 U56 R551–R558）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R559 过早提交/人为干扰事件稀有 → T1 分数正交 | 算力/时间浪费 | 中高 | 命题 60 第一道门：先普查频率；不到阈值即降级 |
| R560 归因不可识别（无力矩/单视角）→ 误归因错误恢复 | 步骤分反降 | 中高 | 命题 58：无正交见证一律 unknown+reobserve；混淆矩阵门控 |
| R561 端点闸拖慢正常步骤/永不提交 | 成功率下降 | 中 | 逐谓词校准 + 超时上限 $D^{\max}$ 退化单块 |
| R562 "语音类比牵强"的评审风险（叙事创新） | 论文/答辩评价 | 中 | 用"是否产出新机制 + 唯一解释消融"硬门槛；纯类比只作 exposition |
| R563 human_* 标注不全 → 频率普查有偏 | 门控误判 | 中 | 频率普查同时用状态突变/基座漂移等无标注替代量交叉验证 |
| R564 DialogueLedger 记录开销/§6 合规 | 延迟/审计 | 低 | 每块常数字段、异步落盘、不改 p95；审计字段与 §6 口径一致 |
| R565 主线收敛后与既有投入不对齐 → 返工 | 进度 | 中 | 降级而非删除：I561–I567 全部保留为支撑/度量/附录，仍可提交 |
| R566 自训前向模型 $f_{\text{self}}$ 误差大 → 残差全是假信号 | 归因失效 | 中 | 先用刚体/运动学解析前向模型；把模型误差方差并入噪声阈 |

**风险累计链**：U47→…→U54（冻结）→ U55（R550 位姿假确定，仍为最大单点风险）→ U56（R551–R558）→ **U57（R559/R560 为本轮新增；最大风险从"位姿假确定"扩展为"优雅但分数正交 + 归因不可识别"）**。

**与最相关工作/领域的差异定位（本轮新增）**：
- **vs 语音交互/流式对话文献**（endpointing、barge-in、grounding、repair、reference resolution）：它们解决人机对话轮次；U57 把同一**问题结构**迁移到具身操作回合，并**逐条检验是否产出新机制**——只有端点检测与自他归因过关。
- **vs Full-Duplex 基准的 overlap 四分类**：FD-Bench 的 "interruption/backchannel/talking-to-others/background" 对应 U57 的 "other-human/backchannel(assert 的中断)/noise/自身命令可解释残差"；U569 首次把该分类用于**操作恢复策略分派**。
- **vs OnCue（U56 已述）**：OnCue 用因果响应模型扣除命令诱导运动以避免手臂-身体冲突；U57 的 EchoCancel 把"扣除已知自身作用→看残差"用于**观测归因**（谁是扰动源），目的从"避免冲突"变为"正确分派恢复"。
- **vs 既有 U56 PACT-WB**：U57 不是新增更多组件，而是**收敛主线**并把 I568/I569 定为唯一可证伪新机制，其余降级；主动性体现在"先做事件频率普查、不到阈值就降级"。

**一句话押注**：押注「**T1 流式轮次对话式操作，且只押两个可证伪新机制——EndpointGate 治过早提交、EchoCancel 治归因盲区**」：它们是语音交互中"端点检测"与"打断/回声消除"在 UniBot 接口上唯一能落成新算法、且各有唯一解释消融与效应签名的两处；先用事件频率普查（命题 60）决定是否加注，其余组件全部降级为支撑/度量/附录，以治 U56 的创新点通胀。
