# 玄 · 任务

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 想法：调度即课程——定时任务流中的跨任务泛化

## 直觉
真实系统里的智能体（或模型）很少只做一件事，而是被 cron 定时器不断触发：每小时做异常巡检、每天生成报表、每周做聚合复盘。这些触发的时间结构里其实藏着两条免费信号：
1. **周期性 = 任务族先验**：小时级常对应监控类，日级常对应汇报类，调度元数据天然是任务路由线索；
2. **交错触发 = 间隔重复课程**：不同任务族被定时器按节奏交错喂给模型，类似 spaced repetition，可缓解跨任务灾难性遗忘。

于是核心猜想是：**调度策略本身是一个可优化的归纳偏置**——不仅决定「何时算」，还决定「跨任务泛化得好不好」。把定时任务从工程细节提升为研究对象，研究「时间表如何影响/可被用来提升跨任务泛化」。

## 严谨定义（预告，详见产物区）
- 任务流 T = {(x_i, y_i, f_i, t_i)}，f_i ∈ F 为任务族，t_i 为到达时间。
- 调度器 S：给每个任务族分配周期 π_f 与相位 φ_f，得到触发流。
- 跨任务泛化度量：在已见任务族 F_seen 上训练/适配方，测未见族 F_unseen 的零样本表现，定义迁移鸿沟（transfer gap）与干扰量（interference）。
- 研究问题：调度器 S 的先验（周期、相位、交错次数）如何预测跨任务泛化？能否学习一个 schedule-aware meta-controller，用调度元数据做路由+课程，提升 F_unseen 表现？

## 本轮开放子问题
1. 调度元数据（π, φ）是否是任务族的充分代理，还是会泄露虚假相关（spurious correlation）？
2. 固定总计算预算下，周期交错（interleaving）与集中训练的最优配比如何随任务族相似度变化？
3. 未见任务族到来时，调度器能否在线重排相位以做主动探测（active probing）？
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物：问题形式化 + 伪代码 + 实验设计

## 1. 形式化
- 任务族集合 F，任务样本 d_i=(x_i,y_i,f_i,t_i)，f_i∈F。
- 调度器给出周期 π_f∈R+ 与相位 φ_f∈[0,π_f)，触发时刻 {φ_f+kπ_f}。
- 总预算 B（调用/训练步数）。调度决定任务流顺序 σ_S。
- 训练阶段仅可见 F_seen；评估阶段零样本评估 F_unseen。
- 指标：
  - 泛化误差 G(S)=E_{f∈F_unseen}[L(f; θ_S(B))]；
  - 迁移鸿沟 TG = G(S) − G_oracle(F_all 联合训练)；
  - 跨任务干扰 I = 平均单族性能下降量（训练前后）；
  - 调度效率 SE(B)=性能/预算曲线下面积。

## 2. 方法与伪代码
### 2.1 调度元数据驱动的路由（schedule-aware routing）
```python
def route(schedule_meta, x, task_embeddings):
    # schedule_meta = (log pi_f, phase_f, kth_trigger)
    m = MLP(schedule_meta)
    score = cosine(m, task_embeddings) + router_prior
    return top_k(score)  # 选择共享底座/适配器
```

### 2.2 交错课程调度器（interleaving curriculum）
```python
def build_schedule(F_seen, budgets, sim_matrix, B):
    # 目标：在预算 B 内分配各族调用数 n_f 与交错顺序
    # 约束：sum_f n_f <= B
    # 课程原则：相似族相邻、相异族交错；周期近似族间冗余
    n_f = allocate_by_difficulty_and_rarity(F_seen, budgets, B)
    order = spaced_interleave(F_seen, n_f, sim_matrix)  # 间隔重复
    return CronTable(entries=[(f, order_positions[f])])
```

### 2.3 主动探测相位（在线更新，可选）
```python
def probe_unseen(stream, F_unseen_candidates, budget_left):
    if budget_left > tau:
        trigger = select_family_by_uncertainty(F_unseen_candidates)
        return reschedule_phase(trigger)  # 提前触发以获取标签
```

## 3. 基线
1. Round-robin 定时（均匀交错）；
2. Sequential（按族集中训练）；
3. Random cron（随机周期/相位）；
4. Schedule-agnostic router（忽略调度元数据）；
5. Oracle 联合训练（上界）。

## 4. 实验设计
- **合成任务流**：生成 K 个可控相似度的任务族（共享隐因子强度 r∈{0.1,0.5,0.9}），周期在 {1h,24h,168h} 中抽取，注入相位噪声。
- **半真实任务流**：用公开多任务基准（如跨域分类/指令集合）按 cron 规则重排成调度流，模拟 hidden family hold-out。
- **消融**：
  - 去掉调度元数据（验证是否真实有效，排除泄露）；
  - 打乱周期与族的对应（破坏先验，测虚假相关风险）；
  - 固定调用次数只改交错顺序（分离「顺序效应」与「样本量效应」）；
  - 改变相似度矩阵与预算 B，画 TG/SE 曲线。
- **假设检验**：
  - H1：schedule-aware 路由相比 schedule-agnostic 显著降低 TG（配对 bootstrap，p<0.05）；
  - H2：间隔重复交错在小预算下优于集中训练，且优势随族相似度降低而增大；
  - H3：周期—族相关性仅在真实数据存在，打乱后 H1/H2 消失（区分真实先验与泄露）。

## 5. 预期贡献与风险控制
贡献：把「定时任务调度」形式化为跨任务泛化的课程/先验来源，给出可检验假设与可复现实验协议。
风险控制：显式做「打乱周期」对照与隐藏族 hold-out，避免把调度元数据当捷径。

## 6. 本轮最大风险（一句话）
最大风险是调度元数据可能只是任务族的虚假捷径，模型学会了「看周期猜族」而非真正跨任务泛化，从而在周期—族关系变化时性能崩塌。
<!-- ARTIFACT:END -->
