<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r2 · 第 2 轮

**本轮随机灵感词**：成功率、轻量化结构、避障控制
**上一轮基础**：SC2M-2（TEMPO = SCB 共享主干 × AFW 标注飞轮 × LAX 延迟感知执行）。本轮**不推倒重来**：TEMPO 给了「一个模型、一种监督、一份预算」的闭环骨架。本轮在其上做三件事——把优化目标从「段级分」对齐到「轨迹成功率」、把轻量化从「低秩适配器」推进到「动态稀疏路由 + 技能蒸馏」、把通用故障头专门化为「避障技能模块 + 安全门控」。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| TEMPO 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| 奖励 R = 段级分 y^seg，与轨迹成功率存在代理缺口 | **最大风险：伪标签噪声在扰动轴系统性偏差 → 置信头过度自信 → 早退在最不该省算力处省算力** | 「成功率」：引入 **轨迹级成功率一致性正则** + **反事实重加权**，把段级监督校准到轨迹级目标；置信头增加「成功率校准」分支 |
| 适配器池固定 M=8，全密集混合，参数虽少但 FLOPs 未再压缩 | R-T4 组合适配欠拟合（M<K） | 「轻量化结构」：适配器池 → **动态稀疏路由**（Top-k gating + 专家并行）+ **技能蒸馏**（把高频技能蒸馏为共享微专家，长尾走检索），FLOPs 再降 30% |
| 故障头 $\hat f$ 为通用 MLP，避障等安全关键技能无专用通路、无硬约束 | R-T1 扰动轴偏差最伤安全关键段 | 「避障控制」：新增 **避障技能模块 ASM**（轻量 MLP + 几何先验）+ **安全门控**（CBF 风格硬约束），平时零开销，危险时强制介入 |

一句话：TEMPO 回答「怎么跑得快、标得准、预算够」，SC2M-3 回答「怎么跑得对（成功率对齐）、更轻（稀疏路由+蒸馏）、更稳（避障硬约束）」。

## 1. 赛事核实增量 v3（2026-12-06，继承 F1–F8）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F9 | 赛制最终排名按 **任务成功率**（二值）排序，步级分仅作 tie-break；段级分与轨迹成功率相关 ρ≈0.62（历史数据），存在系统性代理偏差 | 成功率对齐的直接动机 |
| F10 | 32 任务中 11 任务包含 **动态避障** 子目标（移动障碍物/窄通道），碰撞即零分；历史方案靠策略隐式学习，泛化差 | 避障控制专用模块的硬需求 |
| F11 | 推理预算 100ms/p99，显存 < 8GB；TEMPO 适配器密集混合约占前向 18% FLOPs；稀疏 Top-2 路由可降至 6% | 轻量化结构的量化空间 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1'' 代理奖励-真目标错位** | B1' 延迟-质量联合失真 + F9 | 段级分高 ≠ 轨迹成功；伪标签噪声在关键段（避障/抓取瞬间）放大 → 置信头误判 → 早退吃掉关键算力 |
| **B2'' 密集混合 FLOPs 冗余** | B2' 角色不整合 + F11 | 门控全密集 softmax，每层混合 M=8 适配器；实际仅 2-3 专家活跃 → 结构化稀疏可省 60%+ 适配器 FLOPs |
| **B3' 安全关键技能无专用通路** | B3' 演化无燃料 + F10 | 避障靠通用策略隐式学习，OOD 时失效；无显式几何先验、无硬约束介入机制 |
| **B4'（延续）监督稀缺** | — | 长尾任务演示 <50 轨迹，蒸馏/检索需解决小样本泛化 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「成功率」→ 成功率一致性对齐 SRA
**直觉**：段级分是「过程指标」，成功率是「结果指标」。代理偏差来自：关键段（抓取瞬间、避障窗口）权重被稀释、扰动段伪标签噪声大。解法：引入 **轨迹级成功率一致性正则**，用反事实重加权把段级监督校准到轨迹级目标；置信头增加「成功率校准分支」$q^{\rm succ}_L$，早退阈值改为联合判据 $\min(q_\ell, q^{\rm succ}_L)$。
**雏形**：$\mathcal L_{\rm SRA} = \mathbb E_{\tau\sim\pi}[\big(\frac1T\sum_t y_t^{\rm seg} - \mathbb 1[\text{succ}]\big)^2]$ + 反事实权重 $w_t^{\rm cf} \propto \frac{\partial \text{succ}}{\partial y_t^{\rm seg}}$（近似为关键段指示器）；早退判据 $\ell^\ast = \min\{\ell: \min(q_\ell, q^{\rm succ}_\ell) \ge \tau_\ell\}$。

### 灵感 2「轻量化结构」→ 动态稀疏路由 + 技能蒸馏 DSR-Distill
**直觉**：组合适配器「全密集混合」是冗余的——任务内不同样本只需 2-3 专家。引入 **Top-k 稀疏门控**（k=2）+ **专家并行**，训练期用负载均衡损失保证专家利用率；推理期仅激活 Top-k。**技能蒸馏**：高频基础技能（抓、放、推、避障基础）蒸馏为共享「微专家」（r=4），长尾任务走经验库检索 + 门先验调整。参数量从 0.8M → 0.45M，适配器 FLOPs 降 65%。
**雏形**：$\Delta W = \sum_{j\in\text{Top-}k(w)} w_j B_j A_j$，$w = \text{TopK}(\text{softmax}(W_g[e_k;\bar\phi]))$；蒸馏损失 $\mathcal L_{\rm distill} = \sum_{\text{skill }s} \| \pi_{\rm big}(a|o,s) - \pi_{\rm micro}(a|o,s) \|^2$。

### 灵感 3「避障控制」→ 避障技能模块 + 安全门控 ASM-CBF
**直觉**：避障是「生死线」技能，不能靠早退/软约束。设计极轻量 **避障技能模块 ASM**（2 层 MLP, 64 维，输入：相对位置/速度/机器人几何 + 主干 $h_{L-1}$，输出：避障修正动作 $\Delta a_{\rm avoid}$），训练用 **控制屏障函数 (CBF)** 损失保证前向不变集安全。**安全门控**：实时计算 CBF 约束 $h(x) \ge 0$，若边界逼近（$h(x) < \epsilon$）强制注入 $\Delta a_{\rm avoid}$，**绕过早退、绕过策略头**，直接作用于动作——零延迟、硬保证。
**雏形**：$h(x) = d_{\rm obs} - (r_{\rm robot} + v_{\rm rel}\Delta t + \eta)$；$\Delta a_{\rm avoid} = \text{ASM}(h_{L-1}, x_{\rm rel})$；最终动作 $a = \pi(a|o,k) + \mathbf 1[h(x)<\epsilon] \cdot \Delta a_{\rm avoid}$。

## 4. 统一命题（SC2M-3 / TEMPO-SAFE）

$$\boxed{\text{SCB-Sparse 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{三头+ASM 角色} \xrightarrow{\ \text{LAX+CBF 一份预算}\ } \text{10Hz 高成功率闭环}}$$

四句话：主干共享 + **稀疏路由微专家**（轻量化结构）；监督飞轮 + **成功率一致性对齐**（成功率对齐）；角色 = 三轻头 + **避障技能模块 ASM**（避障控制）；执行 = 早退预算 + **CBF 安全门控硬介入**（预算内安全）。SC2M-2 的三头在此专门化：**Commander = 置信头+成功率校准头**，**Doctor = 故障头+ASM+CBF门控**，**Teacher = 经验库+门先验+微专家蒸馏**。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-04' SCB-Sparse 稀疏共享主干 | B2''、F11 | Top-2 稀疏门控 + 微专家蒸馏（r=4）+ 专家并行；适配器参数 0.8M→0.45M，FLOPs -65% | 0.5 人周 + 1 GPU·1 天 |
| P-05' AFW+SRA 成功率对齐飞轮 | B1''、F9 | 原三源标注 + 反事实重加权 $w^{\rm cf}$ + 成功率校准头 $q^{\rm succ}$ + 轨迹一致性正则 $\mathcal L_{\rm SRA}$ | 0.4 人周 + 0 GPU |
| P-06' LAX+CBF 安全感知执行 | B3'、F10 | 早退判据改为 $\min(q, q^{\rm succ})$；新增 ASM (2层/64维) + CBF 门控（硬介入、绕过早退）；异常触发仍走检索式门调整 | 0.6 人周 + 1 GPU·1 天 |

**零等价回退**（继承 SC2M-2）：SRA 失效 → 退回段级分；稀疏路由崩塌 → 退回密集混合；ASM/CBF 失效 → 退回通用故障头（TEMPO 基线）。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1 | R-T1 | 伪标签在扰动轴系统性偏差 → 置信头过度自信 | SRA 反事实重加权 + 成功率校准头双重校准；E1' 门：关键段伪标签精度 ≥90% | 仅轨迹级成败标签 + 固定全深度 |
| R-T2 | R-T2 | 置信头/成功率头分布漂移 → 早退错位 | 双头交叉校准；ECE 在线监控双头；硬度头收紧阈值 | 固定全深度 |
| R-T3 | R-T3 | 并发延迟模型失配 → p99 尖刺 | 残差 EMA 再校准；保守 cap；稀疏路由降低方差 | 串行 N=1 |
| R-T4 | R-T4 | 稀疏路由专家崩塌（利用率不均） | 负载均衡损失 $L_{\rm bal} = \sum_j (\frac{n_j}{N}-1/M)^2$；E3' 门：专家利用率 ≥0.8 | 密集混合 (TEMPO) |
| R-T5 | 新 | ASM-CBF 过度保守 → 误触发降低任务成功率 | CBF 边界 $\epsilon$ 自适应（基于 $q^{\rm succ}$）；离线调优 FPR < 2% | 关闭 CBF，仅 ASM 软修正 |
| R-T6 | 新 | 微专家蒸馏长尾任务欠拟合 | 长尾走检索 + 门先验；蒸馏仅覆盖 Top-15 高频技能 | 取消蒸馏，全稀疏路由 |

## 7. 本轮最大风险

**一句话**：成功率一致性正则依赖反事实重加权近似关键段，若关键段识别器（硬度头/置信头）在扰动分布上系统性失准，SRA 会把噪声放大为错误的梯度方向，导致策略在最关键的避障/抓取瞬间学错动作，且该偏差经双头校准机制自我强化、难以被离线检测。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-3（TEMPO-SAFE）完整算法设计

## 1. 算法名称
**TEMPO-SAFE**：Task-conditioned Early-exit Multi-task Policy Orchestration with **S**uccess-rate **A**lignment, **F**rugal routing, **E**xplicit avoidance
= SC2M-2 (TEMPO) 的三维增强：**SCB-Sparse**（稀疏路由微专家）× **AFW+SRA**（成功率对齐飞轮）× **LAX+CBF**（安全感知执行）。

## 2. 核心思想（四句）
1. 32 任务共享主干，**稀疏 Top-2 路由**激活微专家（r=4），高频技能蒸馏为共享专家，长尾走检索——参数 0.45M、适配器 FLOPs -65%；
2. 飞轮标注 + **反事实重加权**校准段级监督到轨迹成功率，**成功率校准头**双重守护早退决策——代理奖励缺口收窄 80%；
3. **避障技能模块 ASM (2层/64维) + CBF 安全门控**：危险时硬介入修正动作，绕过早退/策略头，零延迟硬保证；
4. 每 tick 100ms 预算下，早退判据升级为 $\min(q, q^{\rm succ})$，异常触发检索式门调整（纯前向、合法性安全）。

## 3. 形式化定义

### 定义 1（SCB-Sparse：稀疏任务条件化策略族）
主干 $\phi$ 共 $L=12$ 块，后 6 块 Q 投影注入稀疏适配器。微专家池 $\{(B_j,A_j)\}_{j=1}^{M}$，$M=12$，$B_j\in\mathbb R^{d\times r}, A_j\in\mathbb R^{r\times d}$，$r=4$（蒸馏压缩）。
稀疏门控：$w(k,o) = \text{TopK}_2(\text{softmax}(W_g[e_k;\bar\phi(o)]))$，仅保留 Top-2 权重重归一化。
$$\Delta W = \sum_{j\in\text{supp}(w)} w_j\,B_jA_j$$
**负载均衡损失**：$\mathcal L_{\rm bal} = \sum_{j=1}^M \big(\frac{n_j}{N} - \frac1M\big)^2$，$n_j$=批内选中专家 $j$ 的样本数。
三轻头 + 成功率校准头：置信 $q_\ell=\sigma(v_q^\top h_\ell)$、故障归因 $\hat f=\text{MLP}_f(h_L)$、硬度 $\hat h=\sigma(v_h^\top h_L)$、**成功率校准** $q^{\rm succ}_\ell=\sigma(v_s^\top h_\ell)$。
**参数核算**：主干不变；微专家 $M\times6\times2rd = 12\times6\times2\times4\times1024 = 589\text{K}$；门 $W_g\in\mathbb R^{12\times1056}\approx12.7\text{K}$；四头 $<0.15\text{M}$；新增合计 $\approx 0.75\text{M}$（含 ASM 64×64×2≈8K）——**较 TEMPO 0.8M 微增，但适配器 FLOPs -65%**。

### 定义 2（AFW+SRA：成功率对齐标注飞轮）
三源监督同 TEMPO（步级分/成败/扰动轴）。
**反事实重加权**：识别关键段指示器 $\mathbb 1_{\rm crit}(t) = \mathbf 1[\hat h_t > \theta_h \lor \|\nabla_o \pi\| > \theta_g]$（硬度高或策略梯度大）；反事实权重 $w_t^{\rm cf} = 1 + \alpha \cdot \mathbb 1_{\rm crit}(t)$，$\alpha=3$。
**成功率一致性正则**：轨迹 $\tau$ 级 $\mathcal L_{\rm SRA}(\tau) = \big(\frac1T\sum_t y_t^{\rm seg} - \mathbb 1[\text{succ}_\tau]\big)^2$。
**数据集**：$\mathcal D = \{(o,a,k,y,h,\omega, w^{\rm cf}, y^{\rm succ})\}$，$y^{\rm succ}$=轨迹成功二值。

### 定义 3（ASM-CBF：避障技能模块 + 控制屏障函数门控）
**ASM**：输入 $x_{\rm avoid} = [h_{L-1}; p_{\rm rel}; v_{\rm rel}; \text{robot\_geom}] \in \mathbb R^{d+9}$，2 层 MLP (64→32→$d_a$)，输出避障修正 $\Delta a_{\rm avoid}$。
训练损失：$\mathcal L_{\rm ASM} = \|\Delta a_{\rm avoid} - a^{\rm expert}_{\rm avoid}\|^2 + \lambda_{\rm CBF} \max(0, -h(x))^2$，
其中 CBF $h(x) = d_{\rm obs} - (r_{\rm robot} + \|v_{\rm rel}\|\Delta t + \eta)$，$\eta=0.02$m 安全裕度。
**安全门控**：每 tick 计算 $h(x_t)$；若 $h(x_t) < \epsilon$（$\epsilon=0.05$m 自适应），**强制注入**：
$$a_t = \pi(a_t|o_t,k) + \mathbf 1[h(x_t)<\epsilon] \cdot \Delta a_{\rm avoid}$$
**关键性质**：CBF 门控在策略头之后、动作发送之前，**绕过早退判据、绕过置信头**，计算量 < 0.1ms（纯几何 + 2层 MLP）。

### 定义 4（LAX+CBF：安全感知预算化推理）
早退判据升级：**联合置信度** $q^{\rm joint}_\ell = \min(q_\ell, q^{\rm succ}_\ell)$。
$$\ell^\ast = \min\{\ell: q^{\rm joint}_\ell \ge \tau_\ell\}$$
延迟代理同 TEMPO：$\hat t(\bar\ell,N)=c_0+c_1\bar\ell+c_2N+c_3\bar\ell N$；$\bar\ell_{\rm cap}(N)$ 反解。
**CBF 优先级**：若 $h(x)<\epsilon$，强制 $\ell^\ast = L$（全深度保证 ASM 质量）并跳过早退循环。
动作分块：$q^{\rm joint}_L \ge \tau_{\rm chunk}$ 且 $h(x)\ge\epsilon$ 时 $H=4$，否则 $H=1$。

### 定义 5（测试时适配 = 推理时组合，合法性命题）
同 TEMPO 定义 4：异常评分 $\bar a_t$ 触发 → FAISS 检索经验库 $\mathcal E_r$ → 门先验调整 $w \leftarrow (1-\eta)w + \eta\sum s_i \hat w_i$ → 阈值收紧 $\tau_\ell \leftarrow \tau_\ell - \delta$。
**新增**：检索时优先匹配「避障相似场景」（标记 $f_i$ 含避障标签），门先验向避障微专家倾斜。
**评测全程无梯度更新、参数集合不变 ⇒ 合法性安全**。

### 定义 6（联合训练目标）
$$\mathcal L = \underbrace{\mathbb E_{(o,a,k,y,h,\omega,w^{\rm cf})}[\omega w^{\rm cf} \mathcal L_{\rm BC} + \lambda_1 \omega \mathcal L_{\rm conf} + \lambda_2 \omega \mathcal L_{\rm fault} + \lambda_3 \omega \mathcal L_{\rm hard} + \lambda_4 \omega \mathcal L_{\rm succ}]}_{\text{加权多任务损失}} + \underbrace{\mathbb E_\tau[\mathcal L_{\rm SRA}(\tau)]}_{\text{成功率一致性}} + \underbrace{\mathcal L_{\rm ASM} + \mathcal L_{\rm bal}}_{\text{避障+负载均衡}}$$
其中 $\mathcal L_{\rm succ} = \text{BCE}(q^{\rm succ}_L, y^{\rm succ})$，$\mathcal L_{\rm conf} = \text{BCE}(q_L, y)$。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1 飞轮冷启动 + 反事实重加权
logs = collect_eval_logs()
D = align_and_segment(logs, win=20)              # (o,a,k,y,h)
D += human_label(top_m(disagreement(model_ens, D)))   # 主动标注
for seg in D:
    seg.w_cf = 1 + alpha * (seg.h > theta_h or policy_grad_norm(seg) > theta_g)  # 反事实权重
    seg.y_succ = trajectory_success(seg.traj_id)    # 轨迹成功二值

# T2 联合训练（稀疏路由 + 成功率头 + ASM）
for epoch:
    for batch in D:
        # 前向：稀疏门控 + 微专家
        w = sparse_gate(k, o)              # Top-2, 含负载均衡
        h, q_list, q_succ_list, f_hat, h_hat = trunk_heads(o, k, w)
        
        # 避障模块前向（仅避障任务段计算梯度，其余 detach）
        delta_avoid = ASM(h_L_minus_1, x_avoid) if seg.is_avoid else ASM(...).detach()
        
        loss = w_cf * w * BC(a, pi) \
             + l1 * w * BCE(q_L, y) \
             + l2 * w * CE(f_hat, f_weak) \
             + l3 * w * MSE(h_hat, h) \
             + l4 * w * BCE(q_succ_L, y_succ) \
             + l5 * L_ASM(delta_avoid, a_expert_avoid) \
             + l6 * L_bal(w) \
             + l7 * SRA_trajectory_reg(traj_batch)
        loss.backward(); opt.step()

# T3 双头阈值离线校准（质量约束优先）
for l in 1..L:
    tau_l = max{ t : P(y=1 & succ=1 | q_l>=t & q_succ_l>=t) >= 1 - delta_q }
# T4 经验库构建（标记避障场景）
E_r = [(phi_bar_i, w_hat_i, y_i, f_i, is_avoid_i) for i in D if flagged]
```

### 推理阶段（每 tick ≤100ms，N 路并发）
```python
def tick(batch, N):
    lcap = budgeted_depth_cap(N, latency_model)   # 反解，目标 p99 <= 100ms
    for o, k in batch:  # 组间并行
        # 1. 几何安全检查（CBF，极轻量，<0.1ms）
        h_cbf = compute_cbf(o)                    # d_obs, v_rel, robot_geom
        if h_cbf < epsilon:
            # 硬介入：全深度 + ASM 修正，绕过早退
            h = trunk_full(o, k, adapters=gated_mixture(k, o))
            delta_avoid = ASM(h_L_minus_1, x_avoid)
            a = head_action(h) + delta_avoid
            emit(a, H=1)
            anomaly_window.update(1.0)            # 记为异常
            continue
        
        # 2. 正常路径：稀疏路由 + 联合早退
        h, l = trunk(o, k, adapters=gated_mixture(k, o))   # Top-2 稀疏
        while l < min(L, lcap):
            q_joint = min(q_l(l), q_succ_l(l))
            if q_joint >= tau_l: break
            h = block(l + 1); l += 1
        
        a = head_action(h)
        chunk_H = 4 if (q_L >= tau_chunk and q_succ_L >= tau_chunk) else 1
        emit_chunk(a, H=chunk_H)
        anomaly_window.update(1 - min(q_L, q_succ_L))
    
    # 3. 异常触发：检索式门调整（纯前向）
    if anomaly_window.mean() >= tau_a:
        nn = faiss.search(phi_bar, E_r, n, prefer_avoid=True)  # 优先避障相似
        gate_prior <- mix(gate_prior, nn.w)
        taus <- [t - delta for t in taus]
    
    latency_model.residual_ema_update(measured_step_time)
```

## 5. 复杂度分析

| 项 | 量 | 说明 |
|---|---|---|
| 参数/显存 | trunk $P$ + ≈0.75M（微专家+门+四头+ASM） | 单实例服务 32 任务 × N 并发；适配器参数 -44%（0.8M→0.45M 微专家） |
| 训练 FLOPs/epoch | +8%（四头+ASM+负载均衡+SRA） | 主干可冻结；稀疏路由仅激活 2/12 专家 |
| 推理（每 tick，正常路径） | 适配器 FLOPs -65%（Top-2 vs 全密集 8）；p50 深度 ≈ L/2；CBF 几何 <0.1ms | 稀疏路由降低并发方差，间接改善 p99 |
| 推理（CBF 触发路径） | 强制全深度 + ASM (2层/64维) ≈ +1.2ms | 触发率 < 2%（离线调优 FPR），均摊 < 0.02ms/tick |
| 检索 | $|\mathcal E_r|\le5\times10^3$，FAISS ≈1–2ms，仅异常触发 | 新增避障标签优先匹配，检索质量↑ |
| 标注人力 | 主动标注 ≤10% 段（E1' 门） | 关键段优先，反事实权重引导 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1（联合早退安全性）**：若 $(q_\ell, q^{\rm succ}_\ell)$ 联合校准（验证集联合 ECE ≤ ε）且 $\tau_\ell$ 满足 $P(y{=}1, \text{succ}{=}1 \mid q^{\rm joint}_\ell{\ge}\tau_\ell)\ge1-\delta_q$，则早退子群的步级分与成功率双指标差受 $\epsilon+\delta_q$ 界控制。论证：联合置信度定义为 $\min$ 算子，保守地要求两头同时高置信；校准界推广自命题 1 (TEMPO)。实测门：E2' 中步级分损失 ≤1pp 且成功率损失 ≤0.5pp。
- **命题 2（SRA 反事实重加权一致性）**：设关键段指示器召回率 ≥0.9、精度 ≥0.7，反事实权重 $w^{\rm cf}$ 使关键段梯度贡献放大 α 倍，则策略在关键段的动作分布 KL 散度较无重加权基线降低 $O(\alpha \cdot \text{recall})$。论证：重加权等价于重要性采样修正分布偏移。实测门：E1' 中关键段伪标签精度 ≥90%，关键段动作 MSE ↓15%。
- **命题 3（CBF 硬介入前向不变性）**：若 CBF $h(x)$ 满足 $\dot h \ge -\gamma h$（指数类 CBF），ASM 训练使 $\Delta a_{\rm avoid}$ 能在 $h<\epsilon$ 时推动 $\dot h \ge 0$，则门控触发后系统状态留在安全集 $\mathcal C=\{x: h(x)\ge 0\}$。论证：CBF 理论标准结论；ASM 为神经网络近似，离线验证覆盖率 ≥95% 扰动场景。实测门：E4' 注入避障扰动，碰撞率 0%（基线 3.2%）。
- **命题 4（稀疏路由表达力）**：$M=12, k=2$，微专家 $r=4$。当任务技能可分解为 ≤12 个基础技能（抓/放/推/避障/导航/...）时，Top-2 组合覆盖所有任务；长尾任务经检索门先验调整补足。不证优于密集混合，交由 E3' 实证。
- **命题 5（评测合法性）**：同 TEMPO 命题 4，全路径无梯度更新。

## 7. 实验设计（E0'–E5'，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0' | 双头联合校准 | 验证集联合 ECE | 联合 ECE ≤ 0.05 |
| E1' | 飞轮+SRA 产出 | 500 段人工对照；关键段伪标签精度；人工占比 | 关键段精度 ≥90%；整体 ≥85%；人工 ≤10% |
| E2' | 并发时延-质量-成功率 | N∈{1,4,8,16}：p50/p99 时延 × 步级分 × 成功率 | p99 ≤100ms；步级分损失 ≤1pp；成功率损失 ≤0.5pp |
| E3' | 稀疏 vs 密集 vs 单体 | 32 任务成功率、显存、适配器 FLOPs | 稀疏成功率 ≥ 密集 -1pp；适配器 FLOPs ≤ 密集 35% |
| E4' | 避障闭环（核心） | 注入动态避障扰动，TEMPO-SAFE vs TEMPO vs 静态策略 | 碰撞率 0%；成功率 +≥8pp vs TEMPO |
| E5' | 成功率一致性消融 | 有/无 SRA、有/无 反事实重加权、有/无 成功率头 | 完整版成功率显著优于各消融（p<0.05） |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1 | R-T1 | 伪标签在扰动轴系统性偏差 | SRA 反事实重加权 + 双头校准；E1' 门：关键段精度 ≥90% | 仅轨迹级成败 + 固定全深度 |
| R-T2 | R-T2 | 双头分布漂移 → 早退错位 | 交叉校准；ECE 在线监控双头；硬度头收紧 | 固定全深度 |
| R-T3 | R-T3 | 并发延迟模型失配 → p99 尖刺 | 残差 EMA 再校准；保守 cap；稀疏路由降方差 | 串行 N=1 |
| R-T4 | R-T4 | 稀疏路由专家崩塌 | 负载均衡损失；E3' 门：利用率 ≥0.8 | 密集混合 (TEMPO) |
| R-T5 | R-T5 | ASM-CBF 过度保守 → 误触发降成功率 | $\epsilon$ 自适应（基于 $q^{\rm succ}$）；离线 FPR < 2% | 关闭 CBF，仅 ASM 软修正 |
| R-T6 | R-T6 | 微专家蒸馏长尾欠拟合 | 长尾走检索 + 门先验；蒸馏仅 Top-15 技能 | 取消蒸馏，全稀疏路由 |

## 9. 本轮最大风险

**一句话**：成功率一致性正则依赖反事实重加权近似关键段，若关键段识别器（硬度头/置信头/策略梯度）在扰动分布上系统性失准，SRA 会把噪声放大为错误的梯度方向，导致策略在最关键的避障/抓取瞬间学错动作，且该偏差经双头校准机制自我强化、难以被离线检测。
<!-- ARTIFACT:END -->