# 产物区 · SCORE-GRAPH v1（技能文法 × 得分点进度图 × 可靠性最短路规划）

> 承接 U-B1「ScoreVQA-Reward」。本轮把「得分点」从**奖励**升级为**任务的抽象状态**，把「技能」从数据分段升级为**规划动作**：任务 = 进度图上的程序；跨任务泛化 = 共享技能与转移、任务只提供目标；决策规划 = 在进度图上求「可靠性-延迟」最短路。全部核心假设都可先用公开演示离线证伪，再上真机。

## 0. 赛事约束（沿用 U-B1 §0，全部 2026-12-14 检索）

| # | 约束 | 内容 | 对本轮的含义 |
|---|---|---|---|
| C1 | 任务集 | 32 项真机桌面任务，约 32k 演示 / 169h，每任务约 1k 成功演示（LeRobot v3.0，4 相机） | 成功序列足够学技能与正转移；缺失败/恢复样本 |
| C2 | 排名 | 平均成功率 + 步骤分（每任务得分点满分 100，给部分分） | 进度既是奖励也是可规划状态 |
| C3 | 模型 | 通才单模型多任务 | 共享技能执行器 + 任务只提供目标/接地 |
| C4 | 接口 | websocket+msgpack，`get_action` 逐步，`action_chunk_size` 可配，joint/ee 二选一，`reset()` | chunk 边界适合读进度、重规划 |
| C5 | 延迟 | 每步响应延迟及波动被记录、可能随成绩公布（S6） | 规划必须在抽象小图上，毫秒级 |
| C6 | 泛化 | 5 轴：位置 / 干扰物 / 背景 / 未见物品 / 人为干扰 | 技能级增强 + 重规划/等待 |
| C7 | 合规 | 「单模型」定义、得分点细则在需登录飞书（S10），未核实 | schema 与多组件合规是单向门 |

**任务类型跨度**（来自公开数据集名）：刚性抓放约 2/3；插入类 PlugCharger / PlugInEthernet；柔性 FoldTowel；流体 SyringeWaterTransfer；动态 ConveyorSorting。类型跨度正是「技能字母表」假说最该被检验的地方。

## 1. 形式化：任务 = 进度图上的程序

### 1.1 记号

| 符号 | 含义 |
|---|---|
| $\tau\in\{1,\dots,32\}$ | 任务；$D_\tau$ 为其约 1k 条成功演示 |
| $n_\tau$ | 任务 $\tau$ 的得分点数；$g\in\{0,1\}^{n_\tau}$ 为完成向量 |
| $\Sigma=\{\sigma_1,\dots,\sigma_K\}$ | 技能原语集，$K\approx6\text{–}9$ |
| $\kappa$ | 接地参数（对象引用、目标位姿/关系、左右手） |
| $\phi_\tau=(\sigma_{1},\dots,\sigma_{m_\tau})$ | 任务技能程序（技能语法表） |
| $V_\omega: o\mapsto \hat g$ | 进度观测函数（得分点完成向量） |
| $T_\tau(g'\mid g,\sigma,\kappa)$ | 抽象转移（技能对进度的作用） |
| $p_\sigma(g,\kappa)$ | 技能在当前上下文的条件成功率 |
| $t_\sigma$ | 技能执行时长；$\lambda$ 为延迟权重 |

### 1.2 命题 1（单调进度 ⇒ 可精确规划）

**假设 A1（单调性）**：成功执行使 $g$ 逐分量单调不减；只有掉物/被干扰等失败事件才可能回退。
**推论**：在演示覆盖的抽象状态集 $\mathcal{G}_\tau\subseteq\{0,1\}^{n_\tau}$ 上，正向转移构成 DAG。最优程序 = 从 $g_0$ 到 $G_\tau$ 的最短路，可用 Dijkstra / A* 在 $O(|E|\log|V|)$ 求解，$|E|$ 为演示中实际观测到的转移边数（远小于 $2^{n_\tau}$）。
**意义**：规划不需要在原始动作空间做昂贵搜索，也不需要 RL 在线试错；它只在一张由成功演示撑起的稀疏图上跑。这正是 S6 延迟约束下唯一可行的「测试时规划」。

### 1.3 命题 2（组合成功率分解 ⇒ 可靠性最短路）

设技能在上下文条件独立，程序 $\pi=(\sigma_1,\dots,\sigma_m)$ 的成功率为
$$P(\pi)=\prod_{j=1}^{m}p_{\sigma_j}(g_{j-1},\kappa_j).$$
取对数：$\log P(\pi)=\sum_j\log p_{\sigma_j}$，故最大化 $P$ 等价于
$$\min_{\pi:\ g_0\to G_\tau}\ \sum_{j=1}^{m}\Big(\underbrace{-\log p_{\sigma_j}(g_{j-1},\kappa_j)}_{\text{可靠性边权}}+\underbrace{\lambda\,t_{\sigma_j}}_{\text{延迟成本}}\Big).$$
这就是**可靠性-延迟最短路**：把每条技能边权设为 $-\log p_\sigma+\lambda t_\sigma$，在进度图上求最短路。
**推论**：① 优先用高成功率技能，哪怕它慢一点（$\lambda$ 控制权衡）；② 更短的程序天然更可靠（$m$ 小），规划器会倾向「少而稳」；③ 当 $p_\sigma\to0$ 时边权 $\to\infty$，规划器自动绕开不可用技能——这为失败恢复提供了统一机制。
**注意**：条件独立是近似；若相邻技能强相关（如「抓」失败导致「放」必然失败），规划器可用演示统计的经验联合成功率替换乘积，命题形式不变。

### 1.4 命题 3（跨任务泛化的来源与上界直觉）

若 32 任务共享 $\Sigma$ 与转移结构，则每个任务的样本复杂度取决于「新颖组合数」而非「整条策略的自由度」：共享技能执行器从全部 32 任务汇聚数据（正迁移），任务特化只发生在目标 $G_\tau$ 与接地 $\kappa$（低维、少样本）。
**负迁移上界直觉**：任务相关梯度只流向目标/接地模块与规划器，不流向共享技能权重（或用梯度冲突投影约束共享主干），因此 FoldTowel（柔性）与 PlugCharger（毫米级）不会在同一组技能参数上正面打架。

### 1.5 跨任务泛化的度量

- **迁移量**：$\Delta_i=\mathrm{SR}(\pi_\text{shared},T_i)-\mathrm{SR}(\pi_i^\*,T_i)$；$\mathbb{E}_i[\Delta_i]>0$ 为净正迁移，$\mathrm{Var}_i(\Delta_i)$ 大说明存在被平均掩盖的负迁移任务对。
- **组合泛化**：留出任务 $\tau_*$ 的程序由 $\Sigma$ 中已有技能重排/重接地构成；要求**不更新主干**即可规划执行，测成功率。
- **规划增益**：同一执行器下，有/无规划器的「每 episode 步骤分」与「恢复成功率」之差。

## 2. 方法：SCORE-GRAPH

### 2.1 技能自举（离线一次性）

1. 每条演示按「夹爪开合事件 + 末端速度过零 + 接触代理（夹爪状态跳变/电流若有）」切分为运动片段。
2. 每段提特征：末端速度/加速度、夹爪指令曲线、物体相对位移、腕部相机接触线索。
3. 片段级层次聚类（k-means / agglomerative），以 silhouette + 人工核验选 $K$，给簇命名（可借小 VLM 辅助）。
4. 任务程序 $\phi_\tau$ = 其演示片段簇 ID 的多数投票序列，得到「技能语法表」与观测到的转移边集合。

**证伪门**：若所需 $K$ 接近 32、或片段重建误差高、或人工一致率 <70%，则技能字母表假设不成立，回退到任务级条件化执行器并下调组合泛化预期（见 E1）。

### 2.2 进度自动机与转移模型

- **观测函数** $V_\omega(o)\to\hat g$：复用 U-B1 的得分点 schema 与 MLLM 半自动标注，训练小进度头（2–4B VQA 可先离线用，部署时蒸馏成几十 M 的时序判别头）。
- **转移统计**：对每条成功演示，用 $V_\omega$ 给每个技能段前后的 $g$ 打标签，累计 $T_\tau(g'\mid g,\sigma,\kappa)$。
- **合成失败/恢复边**：对采样到的边施加扰动回放（物体位移、遮挡、注入人手），若进度未前进，则记录「该技能在此上下文不可用」，并挂接恢复原语（退回/张爪/重接近/等待）作为候选边。
- **成功率估计**：$p_\sigma(g,\kappa)=\dfrac{\#\{\text{前进}\}}{\#\{\text{尝试}\}}$，用 Beta 先验平滑，避免零样本边被误判为无穷可靠。

### 2.3 可靠性最短路规划器

- **输入**：当前进度估计 $\hat g$、任务目标 $G_\tau$、转移模型 $T$、成功率 $p$、延迟权重 $\lambda$、当前不可用技能集 $\mathcal{B}$。
- **求解**：在 DAG 上跑 Dijkstra/A*，边权 $w(\sigma)=-\log p_\sigma(g,\kappa)+\lambda t_\sigma$，跳过 $\sigma\in\mathcal{B}$；输出技能程序 $\pi$。
- **再规划（receding horizon）**：每个 chunk 边界读一次 $\hat g$；前进则继续；连续 $K$ 块零进度或检测到异常（场景剧变/人手进入/目标移动）则更新 $\mathcal{B}$ 并重解。
- **等待/观察技能**：把「停半秒观察」显式建模为 $\sigma_\text{wait}$（$p$ 低但 $t$ 短、可避免撞人），在人为干扰轴上由规划器自动选择，而不是硬编码重试。
- **成本**：$|\mathcal{G}|\ll 2^{n_\tau}$、$|\Sigma|\le9$，单次规划 ~亚毫秒到几毫秒，满足 S6。

### 2.4 共享技能执行器

- 每个技能一个快策略（或一组共享主干 + 技能条件化的轻量头），输入视觉 + 本体 + 语言/技能嵌入，输出动作块 $H$。
- **任务只通过接地参数 $\kappa$ 与目标 $G_\tau$ 进入**：执行器本身不知道「这是第几个任务」，因此天然跨任务复用、天然支持未见任务的技能重排。
- 训练目标见 §2.6；与 U-B1 的进度加权 BC、模态 dropout、空桌数据配方兼容。

### 2.5 稀疏语义旁路（可选）

仅在以下情况调用小 VLM：规划器不确定性高、场景剧变、人为干扰、需要解析未见物体属性。VLM 输出目标属性/关系（「这是可抓的杯子」「人手正拿着目标」），回填接地 $\kappa$ 与不可用集 $\mathcal{B}$。替代 U-B1 常驻的 7B System-2，把大模型从「每步」降为「事件触发」。

### 2.6 训练目标

$$\mathcal{L}=\underbrace{\mathcal{L}_{\text{BC}}}_{\text{技能执行}}+\alpha\,\mathcal{L}_{\text{prog}}\big(V_\omega,\hat g\big)+\beta\,\mathcal{L}_{\text{trans}}\big(T_\tau\big)+\gamma\,\mathcal{L}_{\text{conflict}},$$
- $\mathcal{L}_{\text{BC}}$：按技能段加权的动作损失（进度差分权重，沿用 U-B1 I3）。
- $\mathcal{L}_{\text{prog}}$：得分点完成向量的 BCE/序列损失。
- $\mathcal{L}_{\text{trans}}$：转移模型对「技能→进度增量」的交叉熵。
- $\mathcal{L}_{\text{conflict}}$：只作用于共享主干的 PCGrad/Conflict-Averse，抑制负迁移。

## 3. 伪代码

```python
# ================= 离线：技能自举 + 进度图 + 转移模型 =================
segments = segment_demos(all_demos)            # 夹爪事件 + 速度过零 + 接触代理
skills   = cluster_and_name(segments, K_range=(6, 9))   # 人工核验 -> Sigma
programs = label_task_programs(all_demos, skills)        # phi_tau

V = train_progress_head(all_demos, scorepoint_schema)    # o -> g_hat
T, tries, wins = defaultdict(float), defaultdict(int), defaultdict(int)
for demo in all_demos:
    g_prev = zeros(n(demo.task))
    for seg in segments_of(demo):
        g_cur = V(demo.frames_after(seg))
        key = (demo.task, g_prev, seg.skill, seg.grounding)
        T[key] += (g_cur - g_prev)
        tries[key] += 1
        wins[key]  += int(advanced(g_cur, g_prev))
        g_prev = g_cur

# 合成失败/恢复边（扰动回放 + 恢复原语）
for key in sample_edges(T):
    for pert in perturbations(key.task):
        g_after = V(replay_with_perturb(key, pert))
        if not advanced(g_after, key.g_prev):
            T[(key.task, key.g_prev, RECOVER, pert)] += 0      # 恢复边：保持进度
            wins[(key.task, key.g_prev, RECOVER, pert)] += 1

p = beta_smooth(wins, tries)                   # 条件成功率

# ================= 规划：可靠性-延迟最短路 =================
def plan(task, g0, T, p, lam, blocked):
    # 节点 = 进度状态；边 = (sigma, kappa)；权 = -log p + lam * t
    return dijkstra(
        start=g0, goal=G(task),
        neighbors=lambda g: T.out_edges(g),
        weight=lambda e: (-log(p[e]) + lam * t[e]) if e.skill not in blocked else INF,
    )

# ================= 部署：receding-horizon 再规划 =================
g, stall, blocked = zeros(n(task)), 0, set()
pi = plan(task, g, T, p, lam, blocked); idx = 0
while not done:
    sigma, kappa = pi[idx]
    if at_chunk_boundary():                    # 异步、稀疏地读进度
        g_new = V(obs)
        if advanced(g_new, g):
            g, stall = g_new, 0
        else:
            stall += 1
        if stall >= K_stall or anomaly(obs):   # 零进度 / 场景剧变 / 疑似干扰
            blocked |= infer_blocked(sigma, obs)
            if need_semantics(obs):            # 仅事件触发调用小 VLM
                kappa = vlm_reground(obs, task)
            pi = plan(task, g, T, p, lam, blocked)   # 重解（含 wait / RECOVER）
            idx, stall = 0, 0
    send(execute(sigma, kappa, obs))           # 共享执行器，恒定小激活
    idx += 1
```

## 4. 规划器的行为预测（可被实验检验）

| 场景 | 规划器应表现 | 对照（flat BC / 固定重试） |
|---|---|---|
| 正常成功段 | 走演示中最短可靠程序 | 相似 |
| 抓取失败一次 | 重试「抓」，而非从头 | 卡住或乱动 |
| 目标被移走 | 选「重新接近/重接地」边，或 wait 后重规划 | 对空气执行幻象动作 |
| 人手进入工作区 | 选 wait（$p$ 低但安全）而非撞上去重试 | 固定重试可能撞人 |
| 插入类毫米级 | 偏好高 $p$ 的「对准→插入」短程序 | 可能反复抖动 |
| 未见物体 | 靠属性接地到已知技能 | 无对应演示则失效 |

## 5. 实验设计（离线先行，无需真机即可启动）

| 门 | 问题 | 指标 | 通过/证伪阈值 |
|---|---|---|---|
| E1 | 技能字母表成立吗？ | silhouette、所需 $K$、片段重建误差、人工一致率 | 一致率 ≥70% 且 $K\le10$；否则假设证伪 |
| E2 | 进度单调吗？ | 成功演示中 $g$ 单调的比例、回退事件率 | ≥90% 单调；否则启用随机 SSP + 恢复边 |
| E3 | 转移模型准吗？ | 预测下一进度/下一技能 top-1 准确率 | ≥85% |
| E4 | 规划优于基线吗？ | 每 episode 步骤分、成功率、恢复成功率（离线回放 / example_env） | 步骤分 ↑≥15%，恢复率 ↑≥20% |
| E5 | 跨任务有正迁移吗？ | 留一任务 / 留一组合的 $\Delta_i$、$\mathrm{Var}_i(\Delta_i)$ | 平均 $\Delta>0$，方差低于单体 BC |
| E6 | 负迁移被隔离吗？ | 任务对梯度冲突余弦、每任务 SR 分布 | 柔性/插入任务对 SR 不下降 |
| E7 | 干扰鲁棒吗？ | 注入人手/移物后 SR、撞人/无效动作率 | 优于固定重试，无效动作显著下降 |
| E8 | 规划够快吗？ | 单次规划耗时、每 episode 重规划次数、p99 延迟 | 规划 <5ms，p99 稳定 |
| E9 | 消融 | 去规划 / 去进度状态 / 均匀边权 / 去 VLM | 各组件贡献可分离 |

**离线闭环**：优先用官方 `unibot_submission` 的 `example_env` 做回放与轻量闭环；无真机时用「学习到的转移模型 + 进度模型」做 model-based rollout，先验证规划逻辑，再等真机/榜单。

## 6. 与 U-B1 的合并/替换

- **保留**：得分点 schema、进度加权 BC、模态 dropout、空桌数据（U-B1 I1/I3/I6）。
- **升级**：ScorePoint-VQA 从「奖励模型」升级为「状态观测函数」$V_\omega$，同时服务训练/规划/标注。
- **替换**：U-B1 的固定重试 I2 → 本产物 §2.3 的可靠性最短路再规划；U-B1 的常驻 7B System-2 I5 → §2.5 的事件触发小 VLM。
- **新增**：技能自举（§2.1）、转移模型（§2.2）、规划器（§2.3）——这是本轮相对 U-B1 的核心增量。

## 7. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R1 进度不可观测/不单调（A1 失败） | 进度图与最短路失去依据 | 中 | E2 先证伪；非单调时退化为随机 SSP + 恢复边 |
| R2 技能字母表不成立 | 跨任务主线返工 | 中 | E1 先证伪；回退任务级条件化 + 共享主干 |
| R3 得分点 schema 不可得（S10） | $V_\omega$ 目标靠猜 | 中-高 | 立即申请飞书；先用技能段自举临时 schema |
| R4 转移模型误差大 / 规划短视 | 重规划频繁、抖动 | 中 | receding horizon + 保守先验 + E3/E8 压测 |
| R5 人为干扰下 wait 浪费步数 | 步骤分反降 | 中 | $\lambda$ 与 wait 成本调参，E7 A/B |
| R6 多组件是否算「单模型」 | 合规风险 | 中 | 单 checkpoint + 条件计算；报名前书面确认 |
| R7 组合成功率独立近似失真 | 规划选错程序 | 中 | 用经验联合成功率替换乘积；保守下界 |

## 8. 最值得押注

**SCORE-GRAPH 的核心是「得分点 = 抽象状态、技能 = 规划动作、规划 = 可靠性最短路」这一条链**：它把赛事公开的评分结构直接变成可规划的底座，用共享技能与转移实现跨任务组合泛化，用进度观测驱动失败恢复与人为干扰下的等待/重接地；规划只在几十个技能、有限进度状态的小图上跑，毫秒级、天然满足 S6；且所有关键假设（技能字母表、进度单调、转移可学）都能先用公开演示离线证伪。相对 U-B1，它把「奖励」升级为「状态 + 规划」，是把部分分真正兑换成分数的路径。
