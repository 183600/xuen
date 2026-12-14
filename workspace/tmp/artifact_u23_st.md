# 产物区 · PROGRESS-UNIBOT v24 · SPATIOTEMPORAL-ROLLOUT & STATE-QUARANTINE（创新点清单 v3）

> 本轮主题：**时空推理（4D 信念推演与预算化调度） / 状态隔离（事务化状态内核与矛盾隔离轨道）**
> 检索日期：2026-12-14　|　上轮：v23 · COLLAB-ARBITER-COMPLIANCE（I62–I64 / E79–E88 / R119–R126）

---

## 0. 总体方案与上轮取舍

### 0.1 一句话方案

**在 v23 的「事件仲裁 + 虚拟柔顺 + 干扰自博弈」骨架上，加装两副眼镜与一个内核：I65 时空信念推演（把实例轨道升级为 4D 信念，用 DAG 相位边界门控外推，并在官方 94 步 DAG 与 $T_{cap}$ 上做「等 / 重入 / 放弃 / 换序」的后向 DP 调度，替代 v23 的常数阈值）；I66 事务化状态隔离（$S=(E,Z,M,Q)$ 分区、追加式版本化证据日志、慢速 LLM 只读不可变快照、乐观提交校验、episode/端口硬边界、可复现决策）；I67 矛盾隔离轨道（矛盾只沿依赖边局部传播，杜绝一颗坏轨道让全局 `unknown` 陪葬）——把 v23「后验反应」升级为「前瞻推演 + 隔离中提交」，并明确物理动作不可回滚。**

### 0.2 系统架构（四层 + 两副眼镜 + 一个内核）

```
┌──────────── 离线（一次性）─────────────────────────────────────────────┐
│ I57 需求编译器: 94步DAG + 权重 + 谓词 + Feasible + 【新】相位时长/边界 b̂ │
│ I64 干扰脚本编译器: 10类 → 【新】带时刻分布的可执行脚本（时间化）        │
│ I58 物证重标注: 步骤边界 + 恢复片段 + 【新】4D轨道回放                    │
│ (二期) 力代理蒸馏 / 数据 provenance 标签（Who Moved the Robot 提示）      │
└───────────────────────────────────────────────────────────────────────┘
┌──────────── 部署期（4路RGB+本体+语言，30Hz，N端口）─────────────────────┐
│ 30Hz 动作层:  基座VLA(相对EEF增量,K(c_t)) → I63 guard → yield(4D速度)     │
│ 块间物证层:   I58 4D轨道(p,v,Σ,a,q,ver) → I67 隔离 → I57谓词 → ζ (≤15ms)  │
│ 事件/调度层:  {带跳变, 隔离解除, slack<B, 边界临近} → E_t → I65 调度      │
│               → I62 LLM(读 snap_v(E), ≤1.5s, ≤2次) → veto → commit(v校验) │
│ 提交层:       乐观版本校验；失败→重算≤1次→规则回退；物理动作不可回滚       │
│ I54 恢复技能库(U20 LoRA) → 重入 T_re；R(t)=T_cap−t（65s配置，安全上界）    │
│ N 端口确定性服务（φ_LAT/φ_ISOLATE 继承；新增 φ_ISO/φ_SNAP/φ_QUAR/φ_REPLAY）│
└───────────────────────────────────────────────────────────────────────┘
```

### 0.3 对 v23（及其继承资产）的继承、升级、修正与修剪

| 上轮资产 | 本轮决定 | 理由 |
|---|---|---|
| I57 需求编译器 | **保留，升级** | 新增每步的相位时长 $\hat d_s$ 与模式边界先验 $\hat b$（接触/插入开始时刻）；谓词与 Feasible 不变；新增依赖图 $\text{dep}(s)$ 供 I67 局部传播 |
| I58 实例物证 | **保留，升级为 4D 轨道** | 由「关系带 + 掩码」升级为 $(p,v,\Sigma,a,q,ver)$；版本号进入 I66 快照；轨迹用于 I65 外推与 I63 的 yield 判据 |
| I62 事件仲裁 | **保留，改写输入/提交** | 只读不可变快照 $\text{snap}_v(E)$；提案携带版本号；乐观提交校验；新增触发「slack 告急 / 预测边界临近 / 隔离解除」 |
| I63 虚拟柔顺 | **保留，微调** | guard 不变；yield 的「位移与指令反向」改用 4D 轨道速度，降低误触发；grasp-band 的 `lost` 与 I67 的 $a_i$ 合并 |
| I64 干扰自博弈 | **保留，升级为时间化** | 脚本增加发生时刻分布（更新过程），用于预测边界/隔离的对抗压测；类型仍限官方 10 类 |
| I60 运行时 | **保留，加提交层** | 四层：30Hz / 块间 12–15ms / 事件 ≤1.5s×≤2 / 提交校验 O(1)；`T_cap` 仍 65s 可配置，但降级为**安全上界**，预算告警改用预测工作量 |
| I53/I54 重入与恢复库 | **保留为骨架** | 重入时刻由 I65 的 $T_i^{re}$ 给出；恢复片段增加「对抗注入-恢复」不变 |
| v23「失败吃满预算」 | **修剪（降级为假设）** | 新证据：$\operatorname{corr}(\text{时长},\text{成功率})=0.003$、任务内 $\sigma_{dur}=3.72$s；时长主要是任务结构 |
| v23「unknown 全局布尔」 | **改写** | 全局布尔→按依赖图局部化（I67）；避免单点污染级联 |
| v23「事件=带跳变」 | **扩展** | 增加隔离解除、slack、边界临近；事件定义从「已发生」扩到「将要发生」 |
| U21 I51/I52、pivot 扫视 | **维持** | 与 v23 一致；pivot 作为 $T_i^{re}$ 不可行时的主动对齐兜底 |

---

## 1. I65 Spatio-Temporal Belief Rollout & Scheduler 时空信念推演与调度 ★ 新增（时空推理落点）

**动机**：v23 的事件层是后验的——等关系带跳变才反应；重入时机是「unknown 连续 $n$ 块」的常数阈值；预算告急看「已经过了多久」。但榜单新核算显示时长与成功率几乎不相关（$r=0.003$），且任务内时长极稳定（$\sigma=3.72$s）——**时间流逝本身不是失败信号，预测剩余工作量才是**。同时，官方干扰是**方向性空间位移**（`hang_the_cup`: 杯子向后/向右；`plug_in_ethernet`: 把网线/插口移开），而分数集中在末步（Hang Cup 50/50、Plug Ethernet 30/30/40）——这正好是「知道它大概会停在哪、什么时候可再试」比「看到它动了再重来」更值钱的结构。

**形式化**：
- 4D 轨道：$\tau_i=(\hat p_i,\hat v_i,\Sigma_i,a_i,q_i,ver_i)$（定义同想法区）。
- 门控预测：$\hat p_i(t{+}h)=\hat p_i(t)+\int_t^{\min(t+h,\hat b_i)}\hat v_i$；$\Sigma$ 在跨界时加 $\sigma_b^2$；$q_i=1$ 或事件窗口内**禁止外推**。
- 最早可重试：$T_i^{re}(t)=\min\{t'\ge t:\Pr[\text{pre}(s_i)\mid\tau(t')]\ge1-\alpha,\ t'+\hat d_i\le T_{cap}\}$。
- 调度价值与后向 DP：$V(s)=\max(0,\ w_sP_s+\max_{s'\in succ(s)}V(s'))$；动作 $A_{SCH}=\{\text{wait},\text{reentry},\text{concede},\text{reorder}\}$；`wait` 扣时间成本。仅当 $V(\text{reorder})>V(\text{stuck})+\eta$ 且 φ_ORDER 开启才换序（继承 v23）。
- 预算：$\text{slack}(t)=R(t)-\hat W(t)$，$\hat W=\sum_{s\notin Done}\hat d_s$；$\text{slack}<B_{slack}$ 才告急（**替代**「$R<B_{low}$」）。

**伪代码**：
```
def predict_success(s, t, tracks):          # 门控预测，不外推穿过事件/隔离
    p = 1.0
    for i in dep(s):
        tau = tracks[i]
        if tau.q or tau.event_window: p *= P_pre(s, tau.pos_hold)   # 零阶
        else:                         p *= P_pre(s, forecast(tau, t))
    return p

def schedule(tracks, spec, R):
    for s in reversed(topo(spec)):           # 94 步，O(K·H)
        P = predict_success(s, T_re(s), tracks)
        V[s] = w[s]*P + max([0.0] + [V[j] - wait_cost(s,j) for j in succ(s)])
    return argmax_action(V)

def on_event(snap):
    if zeta.closed: return rule_fallback(snap)
    if snap.slack < B_slack: return rule_fallback(snap)   # 预算保护
    plan = schedule(quarantine_filter(snap.tracks), spec, snap.R)
    a = llm.arbitrate(snap, plan, schema=A_ARB)           # 只读快照
    if not feasible(a): a = plan
    if not commit_ok(a, snap.ver): a = replan_once_or_fallback(snap)
    return execute(a)
```

**与现有方案的差异**：RoboStream（2603.12939）用 STF-token + 因果时空图做持久记忆与遮挡永久性，目标是**感知/规划的记忆**；ESM-VLA（2612.08651）用交互前后空间版本做「回到过去状态」的 query 解析；GraphGit（2612.13192）用版本化场景图预测**下一变化**；TWS（2610.12033）做 provenance 快照与确定性回放。它们都没有把预测接到「官方 94 步 DAG 的分值 + $T_{cap}$ 剩余预算」上做**重入/等待/放弃的调度**。本方案的增量是**调度语义**，不是记忆容量。

**技术可行性**：I65 只在事件/判定窗口跑；14 维状态、10 颗轨道、DP $94\times20$，$<0.2$ms；不进入 `get_action`。
**所需资源**：无新算力；边界 $\hat b$ 与 $\hat d_s$ 从 32 任务元数据 + 33k 演示离线统计（I57 扩展）。
**落地步骤**：(1) 在官方示例视频上标定 $\hat b$、$\hat d_s$、$\sigma_b$；(2) 用 v22 E73 干扰集回放，比较「常数阈值重入」vs「$T_i^{re}$ 调度」；(3) 接入 I62 的触发与提交；(4) feature flag φ_STBR。
**风险**：边界先验错→门控误停/误推（R127）；预测假设被瞬移破坏（R130）。

## 2. I66 Transactional State Isolation Kernel 事务化状态隔离内核 ★ 新增（状态隔离落点）

**动机**：v23 的三速运行时共享可变状态：慢速 LLM 在事件窗口读被 30Hz 改写的证据日志，可能读到撕裂的「半句话」；决策不可复现、不可审计；episode 切换没有模型运行时的硬边界；N 端口「隔离」只是口号。状态隔离把运行态显式分区并给出可检查的隔离级别，使**慢速推理在不可变快照上做决策、在提交前做乐观校验**。注意与数据库事务的关键差别：**物理世界不可回滚**（定义 7），所以隔离是前瞻的提交门，不是回溯的撤销。

**形式化与伪代码**：
```
S = (E, Z, M, Q)
E : append-only versioned evidence log        # 条目不可变，COW 快照 O(1)
Z : supervisor transactional state            # 当前步/预算/计数器
M : model runtime (VLA hidden, chunk queue)   # episode 边界硬重置
Q : quarantine set                            # 由 I67 维护

snap_v = snapshot(E, v)                       # 单写者 + COW
a = llm(snap_v, spec, plan)
if deps_changed(E, v, now) and not commit_ok(a, now):
    a = replan_once(snap_now) or rule_fallback(snap_now)
E.append(decision=a, ver=now, reason=...)     # 决策也入日志，可回放
```
- **φ_ISO**：读者只见单一版本；提交只在依赖未变时成功（乐观并发控制）。
- **φ_SNAP**：LLM 输入 = 不可变 `snap_v(E)`；prompt 附带版本号。
- **φ_EPOCH**：episode 开始重置 $M$、清空 $Q$；不允许跨 episode 的状态复用。
- **φ_PORT**：不同端口不共享可变 $E/Z/M/Q$；LLM 实例每端口独占（继承 I55）。
- **φ_REPLAY**：同种子 + 同日志 → 同决策轨迹；决策日志含版本号、$E_t$ 摘要、提案与否决理由。

**与现有方案的差异**：TWS（2610.12033）已经做 provenance-aware 不可变快照、有序更新、确定性回放与哈希链，并在 G1 轨迹上验证——**我们直接采用它的「快照+回放」思想，不自称首创**。GraphGit（2612.13192）做带因果执行者的 typed commit。本方案的增量是**为慢速 LLM 定义隔离级别与提交语义**（快照读、乐观提交、依赖校验）、把矛盾隔离接入状态分区、并加上 episode/端口硬边界；这些是 TWS/GraphGit 未覆盖的「推理器隔离」问题。
**技术可行性**：快照指针与提交校验 $O(1)$；日志追加 $O(1)$；每块总开销 $<0.1$ms；内存用 episode 末环形回收。
**所需资源**：无新算力；工程改造在 submission server 模板内。
**落地步骤**：(1) 定义 `snap_v`/`commit` 接口与单测（20 个并发写读构造）；(2) 决策日志与同种子回放；(3) episode epoch 重置测试；(4) E92/E95。
**风险**：快照过期导致重算错过时间窗（R129）；实现被误解为物理回滚（R131）。

## 3. I67 Quarantine Belief Tracks 矛盾隔离轨道 ★ 新增（状态隔离的实体层）

**动机**：v23 的 `unknown` 是全局布尔：一颗轨道被干扰者弄矛盾，所有步骤的验证一起停、当前步被虚假重入。跨模型步骤分极差最大的任务（Hang the Cup 40.2、Remove Pinned Note 37.0、Color Arrangement 33.4、Stack Bowls 33.0、Place Photo Frames 33.0）正是「单点状态污染」最可疑的簇。隔离的直觉来自实验室笔记本：一本写错不该让全班重做；但也不能永远不信那本——要么重新确认（重识别），要么超时降级。

**形式化**：
- 矛盾谓词：$\kappa_i=\mathbb 1[\text{双相机分歧}>\varepsilon_c]\lor\mathbb 1[\text{重识别 margin}<\varepsilon_{id}]\lor\mathbb 1[\|\hat v_i\|>v_{max}^{phys}]$。
- 隔离：$\kappa_i\Rightarrow q_i=1,\ \tau_i\to Q$。
- 传播：$\text{GlobalBlock}(s)\iff\forall i\in\text{dep}(s):q_i=1$；否则 $s$ 用悲观 $P_s^-$，其他步照常。
- 解除：重识别成功（外观+空间先验）或 $t-t_\kappa>\tau_q$；解除后版本 +1。
- **禁止**：隔离不触发物理「撤销」，只降低该轨道对 $P_s$ 的贡献并可能触发重入调度。

**伪代码**：
```
def quarantine(tracks, views):
    for i, tau in tracks.items():
        k = disagree(views[i]) > eps_c or reid_margin(i) < eps_id or too_fast(tau)
        if k and not tau.q:
            tau.q = 1; tau.t_kappa = now; Q.add(i)
        elif tau.q and (reid_ok(i) or now - tau.t_kappa > tau_q):
            tau.q = 0; tau.ver += 1; Q.discard(i)
    return tracks

def step_status(s, tracks):
    deps = spec.dep[s]
    blocked = all(tracks[i].q for i in deps)       # 只有全依赖被隔离才全局阻塞
    p = pessimistic_p(s) if any(tracks[i].q for i in deps) else predict_success(s)
    return blocked, p
```

**与现有方案的差异**：TWS/GraphGit 记录变化与版本，但没有「矛盾如何传播」的语义；Ledger/RoboStream/ESM/StateWAM 做记忆与永久性，但不区分「暂时看不见」与「证据自相矛盾」，也不限制污染的传播范围。本方案把「unknown」从全局布尔改成**依赖图上的局部令牌**，并给出解除条件与悲观概率。
**技术可行性**：每块 $O(|\mathcal T|)$、$|\mathcal T|\le10$，$<0.1$ms；依赖图离线从 I57 编译。
**所需资源**：无新算力；$\varepsilon_c,\varepsilon_{id},\tau_q$ 在官方示例上标定。
**落地步骤**：(1) 编译 32 任务依赖图；(2) 在 E73 干扰集注入矛盾轨道，比较全局 unknown vs 隔离；(3) 误隔离率与漏隔离率标定；(4) E91。
**风险**：隔离反应不足（真全局反转被局部化，R128）；依赖图错→误隔离/漏隔离。

## 4. v23 清单修订（逐条改写点）

- **I57**：新增每步 $\hat d_s$、模式边界先验 $\hat b$、依赖图 $\text{dep}(s)$；谓词 12 类与 Feasible 不变。
- **I58**：轨道升级为 $(p,v,\Sigma,a,q,ver)$；输出供 I65/I66/I67；π_v 结论继承，新增 E87' 复测。
- **I60**：四层运行时（动作/物证/事件/提交）；`T_cap` 仍 65s 可配置但降级为安全上界；预算告警改 slack；新增 φ_ISO/φ_SNAP/φ_EPOCH/φ_PORT/φ_REPLAY。
- **I62**：输入改不可变快照；提案带版本；乐观提交；新增触发（隔离解除、slack、边界临近）；≤2 次×≤1.5s 不变。
- **I63**：yield 用 4D 轨道速度；grasp-band 的 `lost` 与 $a_i$ 合并；guard 不变。
- **I64**：脚本时间化（发生时刻分布），仍限官方 10 类；新增「隔离压测」（制造矛盾轨道）。
- **事实修正（v23 → 本轮）**：>60s 计数 16/256 → **19/256（7.4%）**；新增 `corr(时长,成功率)=0.003`、任务内 $\sigma_{dur}=3.72$s；「失败吃满预算」降级为假设。
- **修剪**：v23「全局 unknown」「回滚/事务」两类表述 → 局部隔离 + 前瞻提交 + 物理不可回滚公理。

## 5. 竞品与文献矩阵（2026-12-14 更新）

### 5.1 teaser 8 模型 × 本轮两副眼镜（公开材料可核验的空白）

| 模型（名次/sr） | 时空推演/预算化调度 | 实体级隔离/矛盾传播 | 快照读/可复现决策 |
|---|---|---|---|
| MolmoAct2（1/29.7） | 无公开证据 | 无公开证据 | 无公开证据 |
| WALL-OSS-0.5（2/28.5） | 无公开材料 | 无 | 无 |
| DreamZero（3/27.9） | 世界模型+DiT caching，但无「官方 DAG+预算调度」公开证据 | 无 | 无 |
| Spirit-v1.5（4/25.9） | 无（60 步开环块=陈旧暴露最大） | 无 | 无 |
| DM0（5/23.5） | 无公开材料 | 无 | 无 |
| PI-0.5（6/22.8） | 主干内语言推理，非事件调度 | 无 | 无 |
| GigaBrain-0（7/22.6） | 无公开材料 | 无 | 无 |
| GR00T N1.5（8/20.5） | 双系统 VLM 常驻，非预算化调度 | 无 | 无 |

（依据：U21/v21 对公开 README 的复核 + 本轮 arXiv 检索；性质继承「teaser = 随机生成」判断；空白论证仅限公开材料可核验范围。**注意**：学术文献已有 TWS/GraphGit/RoboStream 等记忆与版本工作，本节只主张 teaser 榜单模型无等价机制。）

### 5.2 新文献诚实差异矩阵（全部 2026-12-14 arXiv API 实抓）

| 工作 | ID/日期 | 核心机制 | 与本方案（I65/I66/I67）的差异 |
|---|---|---|---|
| TWS | 2610.12033 / 10-08 | provenance-aware 不可变快照、有序更新、确定性回放、SHA-256 链；G1 轨迹验证 | **我们采用其快照+回放思想，不自称首创**；增量是慢 LLM 的隔离级别/乐观提交、矛盾隔离传播、预算化调度 |
| GraphGit | 2612.13192 / 12-08 | 版本化场景图，每个变化是带因果执行者的 typed commit；可检查世界模型 | 其 commit 记录变化并预测下一变化；无矛盾隔离、无慢 LLM 快照隔离、无预算调度 |
| Ledger | 2609.34554 / 09-28 | 外置 object ledger + VLM captioner，LLM planner 在步骤边界读 | 其 planner 每步骤边界读；本方案事件触发（≤3s/集）、加隔离与预测调度；不主张记忆架构创新 |
| RoboStream | 2603.12939 / 03-13 | STF-token + 因果时空图，免训练持久记忆/遮挡永久性 | 面向感知与规划记忆；无矛盾隔离、无爆预算调度、无慢 LLM 快照 |
| ESM-VLA | 2612.08651 / 12-05 | 事件链接空间记忆，交互前后空间版本，受限 query resolver | 其版本用于「回到过去状态」查询；本方案用于矛盾隔离与重入调度 |
| StateWAM | 2612.11841 / 12-06 | 3D voxel 持久世界态、可见性线索修订陈旧证据、快照保留 | 模型内部学习态；无系统级隔离/审计/端口边界；无 DAG 调度 |
| SAVE-WAM | 2611.36361 / 11-26 | 异步动作块当推测草案，用新观测校验并重规划 | 其校验动作块与同步轨迹偏差；本方案隔离信念/决策态，且**禁止物理回滚**；可互补 |
| Video2STL | 2609.37519 / 09-29 | 从观测视频接地时序逻辑规格 | 规格来源不同（VLM/视频 vs 官方 score_steps）；我们只取相位边界做预测门控 |
| Physics-Grounded STL | 2611.19688 / 11-15 | 多视图图像学习 STL 谓词物理 margin | 做监控；本方案做调度门控；可复用其 margin 估计 |
| Who Moved the Robot? | 2612.08583 / 12-05 | 重定向保留操作者动力学指纹，身份 97.2% Top-1 可重识别 | 数据侧 provenance 泄漏旁证；本方案训练侧按采集源隔离，不主张解决隐私 |
| GeoAlign-WAM | 2612.16256 / 12-10 | 4D world action model，点图对齐几何与动作 | 需训练的世界模型；本方案免训练几何轨道 + 门控，轻量 |
| v23 已录（ReCaP/CompVLA/VidForce/RoboPRO/AffectiveVLA 等） | 继承 | 事件 LLM / 柔顺 / 力代理 / 扰动基准 | 继承结论：方向被确证；本轮增量在隔离语义与调度，不重复其主张 |

（LabFixer、Agentic Progress Estimation、Lento 等为题名检索命中、ID 未逐条核验，不列入证据。）

## 6. 正确性论证（命题 → 实验映射；含新修剪）

**命题 1'（预测收益与门控，玩具）**：平滑段恒速外推显著优于零阶；跨界必须门控。实验 A 结果（`exp/u23_st_iso_results.json`）：

| 指标（h=8） | 零阶（v23） | 恒速 CV | 相位门控 |
|---|---|---|---|
| 平滑段 RMSE | 0.535 | **0.169** | 0.168 |
| 跨界 RMSE | 0.438 | 0.396 | **0.320** |
| 总体 RMSE | 0.510 | 0.254 | **0.222** |
| r90（总体） | 0.705 | 0.443 | **0.393** |

h=4：平滑 0.268→0.077（3.5×），跨界 CV 0.177 vs 门控 0.161。**负例**：h=2、$\sigma_b=2$ 时门控 0.0692 vs CV 0.0668（门控略差），故需不确定度余量（E94）。→ **E89/E94 验收**。

**命题 2'（隔离价值，玩具）**：全局 unknown vs quarantine + 快照（公共随机数，4000 集）：

| 策略 | 均分 | 虚假重入/集 | 阻塞损失/集 | 撕裂决策/集 |
|---|---|---|---|---|
| v23 全局 unknown + 活日志 | 83.37 | 0.684 | 7.28 | 0.484 |
| 全局 unknown + 快照 | 83.87 | 0.682 | 7.14 | 0 |
| quarantine + 活日志 | 84.46 | 0.157 | 3.45 | 0.484 |
| **quarantine + 快照** | **84.93** | **0.158** | **3.48** | **0** |

quarantine 相对全局：+1.06 分、虚假重入 −77%、阻塞损失 −51%；快照：+0.47–0.50、撕裂清零。**这是离散事件玩具，参数（0.86 基础成功率、0.7/0.35 重入率、8% 撕裂）为示意，绝不外推真机。** → **E91/E92 验收**。

**命题 3'（时长≠失败；v23 修剪）**：本轮 256 单元核算：时长 23.17–66.93s、均值 44.38；`corr(时长, 成功率)=0.003`；任务内 $\sigma_{dur}$ 均值 3.72s（2.56–5.21）；`corr(步骤分, 成功率)=0.998`、平均 gap 8.59。→ 「失败吃满预算」降级为假设；预算告警用 $\text{slack}=R-\hat W$。→ **E88'/E96 验收**。

**命题 4'（隔离的代价与失效条件）**：隔离更优的近似条件 $(1-\rho)\sum_j w_jp_j\tau/T_{cap}>\rho w_*\Delta p$（想法区命题 2）。若 $\rho$ 高（真全局反转）或 $\text{dep}(s)$ 错，隔离会反应不足。→ **E91 需同时测误隔离率/漏隔离率**。

**命题 5'（快照可串行化与预算）**：单写者追加日志 + COW 快照 ⇒ 决策相对日志全序可串行化；乐观提交把过期读转为重算。开销 $O(1)$。I65 仅在事件窗口运行，$O(KH)<0.2$ms；I67 每块 $<0.1$ms。→ **E92/E95/E96 验收**。

**已知假设与局限**：(a) teaser 数值仍为随机生成；(b) 玩具实验只隔离机制，2D 平移、无真实视觉/许可、参数示意；(c) $\hat b,\hat d_s$ 依赖任务元数据与演示统计，手册不可得时以测试时段校准；(d) 仿真/玩具到真机的迁移未证实；(e) 数据 provenance 隔离只作训练侧建议，未实验。

## 7. 复杂度汇总

| 环节 | 复杂度 | 预算（目标） |
|---|---|---|
| I65 轨道预测 | $O(|\mathcal T|H)$，仅在事件/判定窗口 | $<0.5$ms |
| I65 DAG 调度 DP | $O(KH)$，$K\le94,H\le20$ | $<0.2$ms |
| I66 快照 | COW 版本指针 | $O(1)$ |
| I66 乐观提交 | 版本/依赖校验 | $O(1)$ |
| I67 隔离更新 | $O(|\mathcal T|)$，$|\mathcal T|\le10$ | $<0.1$ms/块 |
| I62 LLM | ≤2 次 × ≤1.5s / episode | ≤3s（≈4.6% of 65s） |
| I57/I64 离线编译 | LLM 一次性 + 人工审核 | 1–2 天 + 抽验 20% |
| I59/I64 重标注/对抗训练 | 18.3M 帧 × 11ms + 仿真 | A100 2–3 天（与 v23 共用） |
| N 端口服务（继承 I55） | 进程隔离 | p99 ≤200ms/块 |

## 8. 规格契约（继承 v19–v23；新增 6 条 + 改写 3 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_COMPOSE/φ_TRUST/φ_FORGET/φ_OOD/φ_INST/φ_VERIFY/φ_LAT/φ_ISOLATE/φ_REQ/φ_EVLOG/φ_ARB/φ_EVENT/φ_GUARD/φ_YIELD/φ_ORDER | 继承原文 | v23 §8 全部保留；φ_LAT 仍要求事件层不进 `get_action` |
| φ_STBR（新） | $\square(q_i=0\wedge\neg\text{event\_window}\Rightarrow\text{forecast allowed})$；预测不直接生成指令 | 门控预测，仅用于搜索/调度 |
| φ_ISO（新） | $\square(\text{reader sees one version}\wedge\text{commit only if deps unchanged})$ | 快照隔离 + 乐观提交 |
| φ_SNAP（新） | $\square(\text{LLM input}=\text{snap}_v(E)\text{ immutable})$ | 慢 LLM 不读活状态 |
| φ_QUAR（新） | $\square(\kappa_i\Rightarrow q_i\wedge(\neg\text{GlobalBlock}(s)\text{ unless }\forall i\in dep(s),q_i))$ | 矛盾局部传播 |
| φ_EPOCH（新） | $\square(\text{episode boundary}\Rightarrow M\leftarrow\bot\wedge Q\leftarrow\varnothing)$ | 跨集硬边界 |
| φ_PORT（新） | $\square(\text{port}_a\neq\text{port}_b\Rightarrow E_a/Z_a/M_a/Q_a\text{ disjoint})$ | 端口无共享可变态 |
| φ_REPLAY（新） | $\square(\text{same seed}\wedge\text{same log}\Rightarrow\text{same decisions})$ | 决策可复现 |
| φ_EVENT（改写） | 触发条件加入 $\text{slack}<B_{slack}$、隔离解除、$\hat b$ 临近；仍 $\le2$ 次、$\le3$s、超时 `continue` | 与 I65 对齐 |
| φ_REENTRY（改写） | $\square(V(s_i)=\text{undone}\Rightarrow \text{reenter at }T_i^{re}\lor\text{concede}\lor\text{abort})$，$T_{cap}\in[45,70]$ 可配置 | 重入时刻由调度给出，非固定阈值 |
| φ_IRREV（新） | $\square(\text{physical action is not rollbackable})$；隔离仅前瞻 | 防止「事务=撤销」的错误实现 |

## 9. 实验设计 E-U24（E89–E96；E79–E88 开放项继续有效）

| 门 | 指标 | 阈值 |
|---|---|---|
| E89 | 时空预测（官方示例视频标定）：平滑段搜索半径 vs 零阶；跨界门控 vs CV | RMSE 降 ≥2.5×（h≥4）；跨界不劣于 CV |
| E90 | 预算化调度：常数阈值重入 vs $T_i^{re}$ 调度（E73 干扰集回放） | 步骤分 +3pp；重入等待时间 −20%；abort 不升 |
| E91 | 矛盾隔离：全局 unknown vs quarantine（注入矛盾轨道） | 虚假重入 −60%；分数 +1；阻塞损失 −40%；误隔离率 ≤5% |
| E92 | 快照隔离：同种子回放一致性、撕裂决策、提交拒绝率、p99 开销 | 回放一致 100%；撕裂 0；拒绝率 ≤2%；p99 ≤5ms |
| E93 | 端到端：v24 vs v23（玩具 + 自建真机评测） | 步骤分 +1.5–3；成功率 +2pp |
| E94 | 边界鲁棒性：$\sigma_b\in[0,4]$ 扫描；门控 vs CV | 门控不得劣于 CV 超过 ε；否则自动关 φ_STBR 门控 |
| E95 | 端口/集隔离审计：1000 次 reset、跨集泄漏检测 | 决策/动作统计零跨集漂移 |
| E96 | 预算告警：slack vs elapsed-time 的误报/漏报；$T_{cap}$ 敏感性 | 误报率 −30%；漏报不升；65±5s 一致 |
| E79–E88 | 继承 v23（LLM 仲裁 / guard / yield / 换序 / 对抗 / grasp-band / π_v / T_cap） | 原阈值不变 |

**评测方法学**：继承 U21/v23（自建评测复现官方协议：token/N 端口/分步计分；teaser 仅对照）；E89 先在 5 个官方示例视频上做 2D/单目标定，E93 再上真机；玩具实验只用于机制门控，不作为交付指标。

## 10. 风险登记（R127–R134）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R127 相位边界先验错误 | 门控误停/误推，搜索半径变大 | 中 | $\sigma_b^2$ 进不确定度；噪声大退化为 CV/零阶；E94 扫参，auto-off |
| R128 隔离反应不足（真全局反转被局部化） | 多步一起错，分数下降 | 中 | 依赖图来自 I57；$\rho$ 由证据估计；E91 同时测误隔离/漏隔离 |
| R129 快照过期→重算错过时间窗 | 重入变慢 | 中 | 重算 ≤1 次后回退规则；决策只做低频调度 |
| R130 预测假设被瞬移/拿走破坏 | 外推错误 | 中高 | 事件优先；$q_i=1$ 零外推；φ_STBR 门控 |
| R131 物理不可回滚被误实现 | 灾难性错误设计 | 中 | φ_IRREV 写进契约；代码评审；禁止「执行后撤销」 |
| R132 四层 + 三器官复杂度 | 集成/时延风险 | 中 | feature flag 分阶段；E92/E96 压测 |
| R133 episode 边界重置不彻底 | 跨集污染 | 中 | epoch 标签 + 隐藏态/队列硬重置；E95 |
| R134 继承：teaser/手册/训练无干扰 | 方向误判/参数失准 | 高 | 全部竞品数值标 teaser；参数配置化；测试时段校准 |

## 11. 数据与任务事实底稿（2026-12-14 实抓更新）

### 11.1 32 任务清单（继承 v23，本轮自榜单复核英文名）

Hang the Cup / Fruit Basket Collection / Pack the Doll / Fruit Sorting / Disconnect Ethernet / Color Arrangement / Place Photo Frames / Organize Bookshelf / Toolbox Storage / Plug Charger / Pick Out Battery / Unlock / Arrange Test Tubes / Open Pill Bottle / Organize Tools / Fold Towel / Organize Stationery / Pack Bag / Zip Up / Paper Cup Stacking / Clear Plates / Spell robot / Store Racket / Conveyor Food Sorting / Stack Cups / Plug In Ethernet / Stack Bowls / Store Earphones / Pack Phone / Remove Pinned Note / Organize Pencil Case / Syringe Water Transfer（specialist 榜单仍为空数组）。

### 11.2 榜单任务级统计（本轮手工核算自【S32】；性质=随机生成 teaser）

| 指标 | 数值 | 含义 |
|---|---|---|
| 任务级时长（256 值） | 23.17–66.93s，均值 44.38s | >60s **19/256（7.4%）**、>65s 2 例（65.83/66.93）→ 硬截断 ~67s |
| 时长 vs 成功率 | `corr = 0.003` | **长任务不更低成功**；时长≈任务结构（v23 修剪） |
| 任务内时长 σ | 均值 3.72s（2.56–5.21） | 时长稳定，非失败驱动 |
| 整体成功/步骤分 | 25.17 / 33.76；`corr=0.998`；gap 均值 8.59 | 分数≈整任务成功，部分分小头 |
| 跨模型步骤分极差 Top | Hang Cup 40.2 / Remove Pinned Note 37.0 / Color Arrangement 33.4 / Stack Bowls 33.0 / Place Photo Frames 33.0 / Organize Stationery 32.9 | 单点状态污染优先验证集 |
| 时长×失败率 Top | Zip Up 45.4 / Syringe 44.8 / Color Arrangement 43.5 / Pick Out Battery 43.3 | 长任务失败的时间浪费带 |

### 11.3 接口、数据集与任务元数据（本轮复抓/新核验）

- 提交接口（继承 v23，【S4】复抓未变）：`metadata`（control_space=joint/ee、obs_delta_indices、image_resize、action_chunk_size、token）+ `get_action` + `reset`；N 端口自 8765 起；§6 采集时延/抖动/动作统计。**obs 12 键、action 8 键均无力觉通道**。
- HF collection（继承，【S5】）：LeRobot、Unitree G1、30fps、4 路相机（含 rectified head_stereo_left/right）；G1_Dex1_HangCup 1043 episodes / 194,564 帧；parquet 全列无 effort/current/force。
- 任务元数据（本轮 webfetch 直抓）：
  - `hang_the_cup`：难度「容易」；2 步 **50/50**（抓住杯把 / 挂到杯架标记位置）；generalization：`unseen_object_3=缺少红色杯子和塑料架子`、`human_1_note=杯子向后`、`human_4_note=杯子向右`；5 个示例视频。
  - `plug_in_ethernet`：难度「中等」；3 步 **30/30/40**（抓网线 / 抓网口 / 插入）；`unseen_object_3=不同的网线跟端口`、`human_1_note=把网线移开`、`human_4_note=把插口移开`；5 个示例视频。
- G1 SDK（继承）：`example/g1/{low_level,g1d,dex3,high_level}` 与 idl 的 `LowCmd_/LowState_` 存在（目录级）；tau/kp/kd 逐字段待官方文档核验。
- 参赛手册（【S7】飞书需登录）：计分序无关性、episode 上限、N 值以手册/测试时段实测为准。

## 12. 来源与检索日期（本轮实抓标注通道；继承项见 v23 §12）

| # | 来源 | 链接 | 性质/通道 |
|---|---|---|---|
| S1–S20 | 继承 v23 的官网/榜单/README/HF/SDK/手册/文献（ReCaP、CompVLA、VidForce、RoboPRO、AffectiveVLA 等） | 见 v23 §12 | 混合 |
| S31 | hang_the_cup 任务元数据 | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 | 官方；webfetch 成功 |
| S32 | 榜单全量 JSON（8×32 明细复算） | https://unibot.unitree.com/leaderboard_data.json | 官方 teaser；curl(UA) 成功 |
| S33 | 自建玩具实验 A/B（脚本 + 结果） | `exp/u23_st_iso_sim.py` · `exp/u23_st_iso_results.json` | 本地可复现；参数示意 |
| S34 | TWS | https://arxiv.org/abs/2610.12033 | 学术（含摘要；G1 轨迹验证） |
| S35 | GraphGit | https://arxiv.org/abs/2612.13192 | 学术（含摘要） |
| S36 | Ledger | https://arxiv.org/abs/2609.34554 | 学术（含摘要） |
| S37 | RoboStream | https://arxiv.org/abs/2603.12939 | 学术（含摘要） |
| S38 | ESM-VLA | https://arxiv.org/abs/2612.08651 | 学术（含摘要） |
| S39 | StateWAM | https://arxiv.org/abs/2612.11841 | 学术（含摘要） |
| S40 | SAVE-WAM | https://arxiv.org/abs/2611.36361 | 学术（含摘要） |
| S41 | Video2STL | https://arxiv.org/abs/2609.37519 | 学术（含摘要） |
| S42 | Physics-Grounded STL Monitoring | https://arxiv.org/abs/2611.19688 | 学术（含摘要） |
| S43 | Who Moved the Robot? | https://arxiv.org/abs/2612.08583 | 学术（含摘要；G1/BONES-SEED） |
| S44 | GeoAlign-WAM | https://arxiv.org/abs/2612.16256 | 学术（含摘要） |
| S45 | arXiv 检索记录（spatiotemporal / state isolation / snapshot / temporal logic / speculative / occlusion） | https://export.arxiv.org/api/query | 检索记录（2026-12-14） |

## 13. 最值得押注

**I66 事务化状态隔离内核 + I67 矛盾隔离轨道（而非 I65 的预测本身）**：预测的收益依赖「运动平滑 + 边界先验正确」，是条件收益；而**状态隔离是正确性收益**——它把 v23 的「一颗轨道坏了全局陪葬、慢 LLM 读撕裂日志」这两个结构性缺陷，变成可检查的契约与可复现的决策。玩具实验里它单独贡献 +0.5（快照）到 +1.06（隔离），且与 I65 正交叠加；文献侧 TWS/GraphGit 已证明「版本化 + 回放」在 G1 上可行，但都还没有定义慢推理器的隔离级别与矛盾传播语义——这是本轮最窄、也最可辩护的空白。**先隔离后预测：I66/I67 是地基，I65 是在地基上盖的可拆卸预测层。**

**最大风险**：相位边界与依赖图都是从并不完美的轨道与元数据推断出来的，一旦推错，系统会「干净、可复现、且自信地提交一个错误信念」——隔离越高，错误越难被外部噪声纠正。
