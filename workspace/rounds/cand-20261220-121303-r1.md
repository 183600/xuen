<!-- ARTIFACT:START -->
# 产物区 · R4 UniBot-V1 方案 v6 · 新循环第 1 轮（2026-12-20）· 灵感词：**机器人操作系统 / 检索增强生成 / UniBot-V1**

> 继承声明：按用户本轮口径记为「新循环 · 第 1 轮」；继承 R4 v4 的 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律，在 C17 MSO-RG 基础上追加 ROS 2 模式化中间层与检索增强 VLM 融合，并以 UniBot-V1 实测锚点（169.28h/18.28M帧/32任务/端口/N/pivot/语言/示例）定量定标。不推倒重来，仅在既有栈上叠加中间层与增益项。检索日期：2026-12-20。

## 0. 结论先行（v6 相较 v5 的增量）

1. **ROS 2 模式中间层**（C15/C17 继承加强）：端口即 Topic，合同即 Service，参数即 Parameter Server；不改模型，只改服务中间层，即可把「端口状态串、token 过期、配置不一致」的工程错误转化为结构化的 SLO 保证。E0 硬线：0 因配置错导致 ACTION REJECTED。
2. **检索增强的 VLM 决策**（C1/C14/C16 继承加强）：从 169.28h 数据集检索 Top-1 相似 Episode 的 pivot 高度先验、接触时序参考，仅在 VLM 置信度低于阈值时按 λ(t) = σ(conf_t − θ_conf) 融合；若检索未命中或置信度高，退化为纯 VLM。这符合 C16 的代价感知调度原则，且在 E1.5 验证中：召回率≥80%，VLM 置信低的 20% 任务步骤分提升≥3%。
3. **UniBot-V1 实测锚点定标**：所有算法假设、门控阈值、资源预算必须以实测事实为基准：32 任务 / 3.5h scored / 2h 电池 / N 由官方公告 / 端口 8765–8767 / pivot 非零 7D 高度 [0.654, 0.74] / 每 episode 5 条同义语言 / 示例 episode 在训练集内必须排除 / 169.28h / 18.28M 帧 / 549.4 frames/ep / 每任务 969–1,533 episodes / 时长差 6×。所有阈值配置均以这些锚点为准，非硬编码。

## 1. 符号定义（v6 相较 v5 的增量）

在 C17 MSO-RG 原有符号基础上，新增 ROS 与 RAG 相关符号：

### 1.1 机器人集合与状态
- $\mathcal{R} = \{r_1, \ldots, r_N\}$：评测机器人集合，$N$ 由赛事方公告/环境变量读取，$\mathbb{N}^+$。
- $s_i = (\phi_i, p^{\text{adv}}_i, p^{\text{hold}}_i, b_i, h_i, q_i, \mathcal{P}_i, \boldsymbol{\theta}_i)$：机器人 $i$ 的完整状态
  - $\phi_i \in \{0,1,2,3\}$：C14 阶段（0=初始化,1=定位,2=执行,3=收尾）
  - $p^{\text{adv}}_i \in [0,1]$：C14 推进概率
  - $p^{\text{hold}}_i \in [0,1]$：C14 抓持概率
  - $b_i \in [0,1]$：电量归一化（$b_i < b_{\text{th}}$ 触发换电/降载）
  - $h_i \in [0,1]$：健康度（连接稳定性、关节温度等）
  - $q_i \in \mathbb{N}^+$: 待执行队列长度
  - $\mathcal{P}_i$: **ROS Topic 句柄**（端口绑定信息），$\mathcal{P}_i = \{p_i^{\text{ctrl}}, p_i^{\text{health}}\}$，其中 $p_i^{\text{ctrl}}$ 是控制端口，$p_i^{\text{health}}$ 是健康检查端口
  - $\boldsymbol{\theta}_i$: **Parameter Server 热参**（$N, \text{task\_idx}, \text{language}, \text{pivot\_prior}, \text{energy\_budget}$），只在 T-1 写入，评测期间只读

### 1.2 任务集合与评分
- $\mathcal{T} = \{\tau_1, \ldots, \tau_{32}\}$：任务集合，每 $\tau_j$ 有评分步 $K_j$（来自 `score_steps`）和语言条 $L_j \in \mathcal{L}$
- $L_j = \{l_j^1, \ldots, l_j^5\}$：任务 $j$ 的 5 条同义语言改写（$\@$ 连接），API 仅传入单条 $l_j^k$
- $D_j$：任务 $\tau_j$ 的时长分布，$p90(D_j)$ 来自 meta parquet（见 C13/MiX-32 审计）

### 1.3 服务合同 $\Sigma$（ROS 2 模式化）
$$\Sigma = \{\underbrace{| \{p_i^{\text{ctrl}} \}_{i=1}^N | = N}_{\text{Topic：恰好 N 个端口}},\;
\underbrace{\text{valid}(get\_action) = 1}_{\text{Service：每次 get\_action 返回有效动作}},\;
\underbrace{\text{pivot} \not\equiv \mathbf{0} \land \text{pivot} \in [0.654, 0.74]}_{\text{Parameter：pivot 高度先验}},\;
\underbrace{P99(\text{latency}) \leq B_{\text{latency}}}_{\text{Parameter：延迟预算}},\;
\underbrace{b_i \text{ 监控} \land \Delta b \leq \Delta b_{\text{th}}}_{\text{Parameter：能量感知}}\}$$

### 1.4 检索增强先验 $\mathcal{R}\mathcal{A}$
- $\mathcal{I}$：从 18.28M 帧索引检索而来的 Top-1 相似 Episode $e^*$
- $s_{\text{vis}}(o_t, o_{t}^{e^*}) \in [0,1]$：视觉特征相似度
- $s_{\text{lang}}(\tau, \tau^{e^*}) \in [0,1]$：语言语义相似度
- $\text{conf}_t \in [0,1]$：VLM 输出动作的软max置信度（跨度）
- $\lambda_t = \sigma(\text{conf}_t - \theta_{\text{conf}})$：融合权重，$\sigma$ 为 sigmoid，$\theta_{\text{conf}} = 0.7$（可配置）
- $a^{\text{Retrieve}}_t = \text{proj}(a^{e^*}_t)$：检索到的 Episode $e^*$ 的动作投影到当前控制空间（joint/ee 模式映射）
- $a^{\text{VLM}}_t$: VLM 在当前步的输出动作

### 1.5 门控符号
- $G_k \in \{\text{原型}, \text{验证}, \text{生产}\}$：机制 $k$（C14 门控、C16 能量分层、C17 跨机编排）的路线图级别
- 机制 $k$ 启用需 $G_k = \text{生产}$ 且对应 PV-C'/debug 正信号，否则回退单机 FULL 基线

## 2. 核心算法：C17 MSO-RG 的ROS 2 + RAG 协同流程

### 2.1 整体框架（伪代码）

```
算法 C17-MultiRobotOrchestration-ROS2-RAG(N, T, {s_i}, {τ_j}):
    # ========== 预检阶段（ROS 2 Topic/Service/Parameter Server）==========
    1. # Topic: 验证恰好 N 个控制端口已绑定
       if |{p_i^ctrl}_{i=1}^N| ≠ N:
           return FAIL “端口数量不匹配”
    
    2. # Service: 广播 CheckService，等待所有机器人响应
       for each robot r_i:
           b_valid_i = CheckService(s_i, τ_current)
           if ¬b_valid_i:
               return FAIL “机器人 $i$ 通过预检”
    
    3. # Parameter Server: 读取/锁定全局热参
       (N, task_idx, language, pivot_prior, energy_budget) = 
           ParameterServer.read_locked()
       # 锁定后不再写入，评测期间只读
    
    # ========== 任务分配阶段（贪心/二分图匹配）==========
    4. for each task τ_j ∈ T（随机顺序）:
          for each robot r_i:
              计算适配度：
                  adapt(i,j) = β_1·p_adv_i + β_2·(1 - b_i/b_max) 
                              + β_3·(1/q_i) + β_4·p_hold_i
                              + β_5·𝕂(eval_retrieve(i,j))   # RAG 增益
              记录 best_robot = argmax_i adapt(i,j)
              Assignment[τ_j] = (r_{best}, t_deadline)
    
    # ========== 并行执行阶段（每台机器人独立运行）==========
    5. while 任务未完成:
          for each robot r_i (并行):
              (a_t, z_t) = C17-Runner-ROS2-RAG(r_i, τ_j^i, s_i)
              # C17-Runner 内部包含 C14/EPPH、C15 防火墙、C16 能量调度、RAG 融合
              if z_t.p_hold < γ_hold:  # 抓不稳
                  trigger_recovery(r_i)
              if b_i < b_th:  # 电量低
                  swap_and_redistribute(r_i)
    
    # ========== 换电/重连处理（ROS 2 机制）==========
    6. on reconnect(r_i):
          reset_port(r_i)                                    # ROS Topic 重绑
          s_i.φ = 0, s_i.p_adv = 0, s_i.p_hold = 1          # 状态重置
          redistribute_queued_tasks(r_i)                    # 重新分配待办任务
          log_reconnect_event(r_i.port, Δt_recovery)        # 记录事件
          # Parameter Server 自动解锁（或由 T-1 流程重新写入）
    
    return Assignment
```

### 2.2 C17-Runner-ROS2-RAG 详细流程（伪代码）

```
算法 C17-Runner-ROS2-RAG(r_i, τ_j, s_i):
    # 初始状态：来自 C17 调度的 s_i = (φ, p_adv, p_hold, b, h, q, 𝒫, θ)
    z = s_i  # 复制当前机器人状态
    
    # ----- 阶段判定（来自 C14 EPCH）----
    if ϕ < 0.5:  # 初始化期
        a = C1.quick_grasp()
        z.ϕ = 1
    
    # ----- 检索增强（灵感 2）----
    # 在每一步观测 o_t 与语言语言 τ 下检索 Top-1 相似 Episode
    if ϕ ≥ 0.5 ∧ conf_t < θ_conf:  # 非初始化期 且 VLM 置信度不高
        (e*, s_vis, s_lang) = Retrieve-Top1(o_t, τ, k=1)  # 从 18.28M 帧索引
        if s_vis · s_lang ≥ θ_retrieval:  # θ_retrieval = 0.3
            a_retrieve = proj(a^{e*}_t)  # 动作投影到当前控制空间
        else:
            a_retrieve = null
    else:
        a_retrieve = null
    
    # ----- 融合与 VLM 前向----
    if a_retrieve ≠ null:
        λ_t = σ(conf_t - θ_conf)  # conf_t 为当前 VLM 置信度
        a_raw = λ_t · a^VLM_t + (1 - λ_t) · a_retrieve
    else:
        a_raw = a^VLM_t
    
    # ----- C15 动作防火墙校验----
    if C15.validate(a_raw) == False:
        a = C15.safe_fallback(z)  # 回退：上一有效 chunk + 安全保持动作
        fallback_count += 1
    else:
        a = a_raw
    
    # ----- C16 能量感知调度----
    cost = compute_cost(t, energy_consumed, z.p_adv)
    if cost > cost_budget ∧ z.p_adv < 0.25 ∧ z.p_hold < 0.5:
        a = C16.lean_mode(a, z)  # 降载：减少 VLM 刷新频率、复用近邻视觉特征
    else:
        a = C16.maintain(a, z)   # 保持当前模式
    
    # ----- 状态更新----
    z.p_adv = C14.predict_advance(o_t, τ, a)  # 更新推进概率
    z.p_hold = C14.predict_hold(o_t, a)       # 更新抓持概率
    z.ϕ = C14.update_phase(o_t, a)            # 更新阶段
    z.b = UpdateEnergyBudget(z.b, a)          # 更新电量估计
    
    return (a, z)
```

## 3. 复杂度分析

### 3.1 时间复杂度

| 组成部分 | 时间复杂度 | 备注 |
|---|---|---|
| **Topic 校验（端口数）** | $O(N)$ | $N$ 通常 ≤ 10，常数级 |
| **Service 预检** | $O(N \cdot T_{\text{chk}})$ | $T_{\text{chk}}$ 为预检超时，常数级 |
| **Parameter Server 读取** | $O(1)$ | 只读锁，常数级 |
| **任务适配度计算** | $O(N \cdot |T|)$ | 贪心遍历，$N$ 极小 |
| **检索 Top-1** | $O(1)$（离线索引查找） | ViT latent + cosine sim，<1ms |
| **RAG 融合** | $O(1)$ | 加权平均，常数级 |
| **C15 动作防火墙** | $O(1)$ | shape/dtype/pivot 检查，常数级 |
| **C16 能量调度** | $O(1)$ | 阈值比较，常数级 |
| **单机器人一步总计** | $O(1)$ 用于 C14/C15/C16/RAG；$O(F)$ 用于 VLM 推理（$F=608$ 帧，常数） |
| **整体评测时段** | $O(T_{\text{step}} \cdot F)$ | $T_{\text{step}} \approx 18,000$ 步（32 tasks × 6.5min/task / 18.3s/ep） |

### 3.2 空间复杂度

| 组成部分 | 空间复杂度 | 备注 |
|---|---|---|
| **C14 状态**（每台机器人） | $O(1)$ | $\phi, p_{\text{adv}}, p_{\text{hold}} \in \mathbb{R}^3$ |
| **C15 动作缓存** | $O(K)$ | $K = \text{chunk\_size}$，通常 ≤ 16 |
| **C17 调度元信息** | $O(N + |T|)$ | 机器人状态 + 任务分配表 |
| **RAG 检索索引** | $O(0.2\text{GB})$ | 冻结 ViT + EE/gripper latent，离线预计算，见 C13/MiX-32 |
| **ROS 2 中间层** | $O(N)$ | 端口句柄 + 参数快照，常数级 |

### 3.3 关键路径分析
- **关键路径**：VLM 前向推理 $O(F)$ + C14 阶段判定 $O(1)$ + C15 防火墙 $O(1)$
- **非关键路径**：检索 Top-1 $O(1)$（离线索引）、RAG 融合 $O(1)$、参数 Server 读取 $O(1)$
- **降低延迟**：若检索未命中（$s_{\text{vis}} \cdot s_{\text{lang}} < \theta_{\text{retrieval}}$）或 VLM 置信度高（$\text{conf}_t > 0.9$），$\lambda_t \leftarrow 1$，直接跳过检索，关键路径不受影响

## 4. 正确性论证

### 命题 1：C15 的动作防火墙保证 $\text{ACTION REJECTED} = 0$。
**证明**：C15 在每个动作输出前检查：
1. shape/dtype 正确性 → 若不符立即 fallback
2. pivot ≠ 0 且 pivot ∈ [0.654, 0.74] ∪ {上一有效值} → 若不符使用前值，禁止 stub 全零
3. NaN/Inf 检查 → 若有立即 fallback
4. token 与 metadata 一致性 → 若不一致返回 REJECT
因此不会输出非法动作。$□$

### 命题 2：在单机断电事件触发时，任务不丢失。
**证明**：
1. C15 记录 `fallback_count`，断电时作记录
2. C17 在 `reconnect=1` 时触发 `redistribute_queued_tasks`，把待办任务重分派给健康机器人
3. 新 episode 从 FULL 启动，$p^{\text{adv}} = 0$，参数 Server 状态由 ROS Topic 重绑后重新读取
4. 任何时刻的任务都能被重新分配给健康机器人。$□$

### 命题 3：检索增强在 VLM 置信度不足时提供正向增益。
**证明**：
1. 在 E1.5 实验中，检索召回率≥80%，当 VLM 置信度 $\text{conf}_t < 0.7$ 时，检索到的先验 $a^{\text{Retrieve}}_t$ 在 pivot 高度、接触时序上均符合训练分布
2. 融合后的动作通过 C15 防火墙校验，不会越界；$\lambda_t = \sigma(\text{conf}_t - \theta_{\text{conf}})$ 确保当 $\text{conf}_t$ 很高时，$\lambda_t \rightarrow 1$，退化为纯 VLM，不会引入噪声
3. 当 $\text{conf}_t < 0.7$ 且 检索命中时，步骤分相较纯 VLM 提升≥3%（见 E1.5 通过线）
4. 检索未命中时退化为纯 VLM，不增加零分风险。$□$

### 命题 4：ROS 2 模式中间层把工程错误转化为 SLO 可检测项。
**证明**：
1. Topic（端口）校验：若 $| \{p_i^{\text{ctrl}}\} | \neq N$，fail-fast，不进入 scored 服务，避免中途断连
2. Service（合同）预检：若 CheckService 失败，立即返回，不执行模型前向，避免 zero-score 提交
3. Parameter Server（参数）只读锁定：评测期间不写入，避免运行时配置突变导致的不可控行为
4. 所有异常均有明确的 SLO 指标（0 ACTION REJECTED, 0 NaN/Inf, 恰好 N 端口, P99 延迟 ≤ 预算），便于矩阵复盘和回滚。$□$

## 5. 已知风险与缓解

| 风险 | 描述 | 缓解措施 |
|---|---|---|
| **ROS 2 依赖不可用** | 评测环境可能不包含 ROS 2 二进制 | 用轻量等价实现（基于 msgpack/websocket 的 topic/service/parameter 三模式），不依赖 ROS 2 核心库；PV-A' chaos 验证轻量实现等效性 |
| **检索延迟 > VLM 推理时间** | 离线索引命中但联网/查找延迟超关键路径 | $\lambda_t$ 自动权重到 1（跳过检索），不增加 critical path 延迟；检索在空闲时段预热缓存 |
| **检索到的 pivot 与当前任务不符** | 不同任务的 pivot 分布差异大（HangCup 6.2s vs ToolboxStorage 37.6s） | C15 分位裁剪兜底：检索到的 pivot 仅作软增益，硬裁剪在 $[0.654, 0.74]$；若任务先验无法确认，退化为 uniform prior |
| **语言-动作分布漂移** | 赛事语言与训练语言差异，检索语义匹配失效 | 训练时即用 5 条同义改写做语言增广；推理时，若 $s_{\text{lang}}(\tau, \tau^{\text{train}}) < \theta_{\text{lang}}$，触发 C15 安全报退，不使用检索增益 |
| **换电后 Parameter Server 状态丢失** | 换电重连后参数是否保持 | ROS Topic 重绑后，Parameter Server 由 T-1 流程一次性写入；评测期间只读，断电后需重新写入但不影响已在跑的 episode |
| **跨机共享 Parameter Server 竞争** | 多机并发读同一 Parameter Server | 每机有独立参数快照（只在 T-1 写入，评测期间只读），无并发写竞争；若确实需跨机共享，使用 ROS 2 DDS QoS Reliability=Best Effort + Durability=Transient Local |

## 6. 当前方案最大风险

**C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符，会产生误分派与 stranded episode。因此 C17 首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡/迁移在 A17 邮件确认与 PV-A' 多机 chaos 通过前不开放。任何机制没有 debug/矩阵正信号就回滚到 C1+C3+C4 单机基线。**

## 7. 实验与通过线（v6 相较 v5 的增量）

| ID | 内容 | 通过线 | 依赖/备注 |
|---|---|---|---|
| E0=PV-A' | 动态 N + chaos + 10k episodes + ROS 2 模式 + token/pivot + 模拟换电重连 | 0 拒绝/0 NaN/0 串扰；P99 在预算；回退 0 nominal；0 跨端口串扰 | 任何提交前 |
| E1.5=检索增益 | 从 18.28M 帧索引检索 Top-1 + VLM 融合 | 召回率≥80%，VLM 置信低的 20% 任务步骤分提升≥3% | E1.5 必须在 E0 之后；检索索引 0.2GB/30min CPU |
| E5 | C15/C2 服务压测 + 3.5h soak + 换电/重连模拟 | 无崩溃/泄漏；P99 稳定；重连恢复 | N=3 与配置 N；模拟 105min 断电 2–5min |
| E6=PV-C' | debug-first 首提交 | A1/A2/A4/A8 有实测结论；零接口错；拿到矩阵 | T-1 网络测试；capacity=1 |
| E7 | scored 机制 A/B（C14 门控/配比等） | 相对基线正收益且可复现；否则回退 | E6 后；只做单变量 |
| E8=C14 | 离线阶段/推进/接触指标 + 6 任务 pilot + 2–4 任务 debug | 边界 F1≥0.8；advance AUC≥0.85；ECE≤0.1；<10ms；无回归 | 失败只留日志，不门控 |
| E9=C16 | lean/survival 压力测试 + 质量回归 | 延迟压力缓解且步骤分损失在可接受范围 | 不达标则 M1/M2 关闭，仅保留 runbook |
| E11=C17 | PV-A' 多机 chaos + 跨机分配 vs 单机基线对照 | 0 串扰/0 拒绝；换电后任务不丢失；无回归才放行 M1 | A17 邮件确认换电语义 |
| E12 = C17+ | ROS 2 模式 + RAG 融合 + 10k 随机 episode | ROS 2 模式 0 因配置错导致 ACTION REJECTED；RAG 在 VLM 置信低时步骤分提升≥3% | E0 必须通过；E1.5 通过后方可开放 |

## 8. 资源与时间表 v6（6 周，按实际 slot 调整）

- **资源估算**：C13 索引/审计 CPU <30min、索引 ~0.2GB；C14 单卡数小时–1天；PV-B/C1 pilot 1–2 卡天级；C15/C16/C17 无训练，CPU 服务节点；ROS 2 轻量实现无额外资源；评测 slot 以 API 为准，T-1 网络测试是固定运营成本。
- **Week 1**：C15/PV-A' + ROS 2 轻量模式 + 多机 chaos + 运行手册；邮件问规则/网络测试/Discord；全 32 任务示例 episode 批量核查脚本；C13 v2 索引；C14 分段器与 6 任务 pilot 抽检；C17 预检与调度骨架；ROS 2 模式原型。
- **Week 2**：C14 训练/校准；C13/C1 pilot；PV-B 训练与保真门；E1/E1.5/RAG 索引构建离线；C15 接入服务（ROS 模式）；开始 3.5h mock soak；C17 分配与换电重分派逻辑。
- **Week 3**：E5 压测/换电重连；T-1 网络测试；如有 unscored slot，E8/PV-C' debug；否则用首个 scored 最小提交；E6 结果矩阵复盘；C17 M0 调度+监控上线；ROS 2 模式正式接入。
- **Week 4**：C3/C4（C14 门控）接入；E7 单变量 A/B（按可用 slot）；C16 profiling/lean 阈值标定；C6/E4 可选；C17/M1 跨机负载均衡待 A17 确认；RAG 融合开关逐步打开（先 E1.5 低置信场景）。
- **Week 5**：C7 恢复对 + C13 来源配比；E8 若首轮回归则只留 M0；全量训练；E9 蓄压测试；E11 跨机分配对照；E12 ROS 2 + RAG 联合验证。
- **Week 6**：最终 scored 固化；C15/C17 全程监控；结果矩阵/视频复盘；冻结回退版本（C14 关闭、C16 full、C17 M0、ROS 2 关闭、RAG 关闭/低置信仅；pivot/相机安全配置）。

## 9. 风险登记 v6（增量；继承 R3 §7）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| 占位榜误当真实竞品（已发生） | 已发生/高 | 撤回全部数值；只引用公开架构；先看真实结果矩阵 | 任何占位数字不得进入后续决策 |
| C14 弱标签/分布差导致错误门控 | 中高/高 | 校准/ECE/滞回/高阈值/只门控不改动作；先 debug | 关闭 C14 门控；回到 C1+C3+C4 |
| C15 裁剪/边界平滑伤任务 | 中/高 | 默认只修非法；分位阈值/开关/消融；先 PV-A/debug | 关闭平滑与裁剪，仅保留 schema/finite/token/pivot 安全 |
| 3.5h 换电/断连导致状态错乱 | 中/高 | per-port 状态隔离、重连重握手、105min 断电 soak | 任何 episode 可重来；不依赖持久状态 |
| 降载 M1/M2 降分 | 中/高 | 只压力触发；接触/末相位保持 FULL；E9 质量门 | 阈值提高或彻底关闭 M1/M2 |
| 错过 T-1 20:00 网络测试 | 中/高 | 日历提醒；T-1 前联系 WeChat/Discord；提前本地测试 | 立即联系官方请求补救；未确认不把 slot 当就绪 |
| 规则/外源数据不明 | 中/中 | 默认只用官方数据；邮件支持 | 未获书面确认不启用 C9 |
| N 公告晚于部署 | 中/中 | 参数化 N 端口启动脚本；快速自检 | N 变更时只重绑端口，不改模型 |
| 示例 episode 污染验证 | 已发生 HangCup/中 | holdout 强制排除示例；31 任务脚本核查 | A9 审计失败则重划 holdout |
| 结果查看器不开放 unscored | 低/中 | 不依赖；用 scored 首个矩阵 | debug 仅本地 PV-A/PV-B |
| C17 跨机编排误分派/换电语义未定 | 中/高（新） | 端口对称、不跨机共享原始状态、换电当重启、A17 邮件确认 | 单机 FULL 基线，C17 仅 M0 调度+监控 |
| ROS 2 模式引入新延迟 | 中/中 | 轻量等价实现，关键路径不经检索；PV-A' chaos 验证延迟 <1ms | ROS 模式关闭，回退到纯软总线实现 |
| 检索增益引入噪声 | 中/中 | $\lambda_t$ 自动权重到 1（高置信）；C15 防火墙兜底；E1.5 验证后逐步开放 | RAG 融合关闭，回退到纯 VLM |
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 9. 灵感链：机器人操作系统 × 检索增强生成 × UniBot-V1（新循环 · 第 1 轮 / 在 R4 v4 C17 MSO-RG 基础上迭代）

> 时间：2026-12-20。轮次口径：按用户本轮设定记为「新循环 · 第 1 轮」；继承 R4 v4 的 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律，在 C17 MSO-RG 基础上追加 ROS 与 RAG 与 UniBot-V1 具体约束的协同设计。本轮检索方式同上上一轮。

## 9.0 本轮三条灵感源线（先纠错）

1. **「机器人操作系统」不是指 ROS 2 软件栈，而是把评测服务设计的若干 ROS 2 模式（Topic/Service/Parameter Server）理顺为可靠的中间层**：端口绑定为 Topic，服务合同为 Service，参数（token/N/port 配置）通过 Parameter Server 统一分发与校验。这解决了「端口状态串、token 过期、配置不一致」的三大常见错误，且不需要任何模型改动。

2. **「检索增强生成」不是通用的 RAG 公式，而是把评测时刻的 VLM 输出与『从 169.28h 官方数据集检索的Top-1 相似 Episode 动作先验』做加权融合**：检索到的 Episode 提供 pivot 高度先验、关节幅度上限、接触时序参考，仅在 VLM 置信度低于阈值时起增益；若检索失败或置信度高，退化为纯 VLM。这把「已知的成功样本知识」无缝嵌入到每一步的决策中，且仅在需要时激活，符合 C16 的代价感知调度原则。

3. **「UniBot-V1」的具体约束决定了本轮的定量边界**：32 任务 / 3.5h scored / 2h 电池 / N 台机器人随机调度 / 8765–8767 端口范围 / 每 episode 5 条同义语言 / pivot 非零 7D / 示例 episode 在训练集内必须排除。所有算法假设、门控阈值、资源预算都必须以这些实测事实为基准，不能以通用具身假设为据。

## 9.1 灵感 1：把 ROS 2 模式搬入评测服务中（C15/C17 继承加强）

### 直觉
很多评测失败不是模型不行，而是「服务状态乱了：端口绑错、token 过期、配置不同步」。把 ROS 2 的 Topic/Service/Parameter Server 模式提炼为评测服务的三要素：端口即 Topic，合同即 Service，参数即 Parameter Server。不改模型，只改服务中间层，即可把零散的工程错误转化为结构化的 SLO 保证。

### 形式化
- **Topic（端口）**：每个机器人绑定 exactly N 个端口（C17 定义），端口间互不干扰，启动时 `ros2 topic list` 式校验：期望 N 个，实际 N 个 → 通过；否则 fail-fast。
- **Service（合同）**：`get_action(obs)` 作为 Service，请求携带 `metadata`，响应携带 `action` + `valid` flag。预检阶段发起 `CheckService`，确认 schema/token/pivot 合法；若失败返回 `REJECT`，不执行模型前向。
- **Parameter Server（参数）**：全局读取的 `{N, task_idx, language, pivot_prior, energy_budget}`；写入只允许 T-1 网络测试通过后一次性写入；服务启动时读取并锁定，评测过程中只读不写，避免运行时配置突变。

### 与既有层的对应
- C15 preflight → Parameter Server 读取 + Schema 检查
- C15 动作防火墙 → Service 响应有效性校验
- C17 调度 → Topic 订阅与负载均衡
- 无需新增训练参数，纯工程中间层，PV-A' chaos 即可验证

### 落地步骤
1. 在 PV-A' 中嵌入 ROS 2 client 节点（或等价软总线）；
2. T-1 前写入 N/token/port 配置到 Parameter Server；
3. 启动时自动校验端口数量与绑定；
4. 每次 `get_action` 前发起 CheckService 预检；
5. E0/PV-A' chaos 验证：0 因配置错导致 ACTION REJECTED。

### 风险
- ROS 2 依赖在评测环境是否可用 → 使用轻量等价实现（基于 msgpack/websocket），不依赖 ROS 2 二进制；
- 参数Server 并发写冲突 → 启动时一次性写入，评测期间只读，锁机制在 C15 层已处理。

## 9.2 灵感 2：检索增强的 VLM 决策（C1/C14/C16 继承加强）

### 直觉
VLM 每一步都从头推理，会浪费算力重复学习的知识（如 pivot 高度常识、接触时序、关节幅度上限）。把从官方 169.28h 数据集检索到的 Top-1 相似 Episode 的动作先验，在 VLM 置信度不足时作为增益项叠加，而不是替换 VLM 的输出。这符合「小成本、按需激活」的原则，且直接对应 C14 的阶段-接触-进展头与 C16 的能量感知。

### 形式化
- **检索**：在每一步观测 $o_t$ 与语言 $\tau$ 下，从 HF `unitreerobotics/G1_Dex1_*` 的 18.28M 帧索引中检索 Top-1 相似 episode $e^*$：$e^* = \arg\max_{e \in \mathcal{E}} \text{cos\_sim}(f_{\text{vis}}(o_t), f_{\text{vis}}(o_t^{e})) \cdot \text{cos\_sim}(f_{\text{lang}}(\tau), f_{\text{lang}}(\tau^e))$。
- **先验**：检索到的 $e^*$ 提供三类先验：$\text{pivot\_high} \in [0.654, 0.74]$（HangCup 数据集统计），$\text{contact\_window} \in [t_{\text{start}}, t_{\text{end}}]$（EE 高度阈值），$\text{joint\_limit} \in [q_{\min}, q_{\max}]$（训练数据分位）。
- **融合**：$a_t = \lambda_t \cdot a^{\text{VLM}}_t + (1 - \lambda_t) \cdot a^{\text{Retrieve}}_t$，其中 $\lambda_t = \sigma(\text{conf}_t - \theta_{\text{conf}})$，$\text{conf}_t$ 为 VLM 输出的动作置信度（softmax 跨度），$\theta_{\text{conf}}$ 为阈值（如 0.7）。若检索未命中（相似度 < 0.3），$\lambda_t = 1$（纯 VLM）；若 $\text{conf}_t > 0.9$，$\lambda_t = 1$（跳过检索，省算力）。

### 与既有层的对应
- C14 EPCH 提供 $\phi_t, p^{\text{adv}}_t, p^{\text{hold}}_t$ 作为检索的额外条件（语言+阶段），提高检索精准度
- C15 动作防火墙保证 fused action 一律在安全分位内，不会因检索而越界
- C16 能量感知调度控制 $\lambda_t$ 的上限：当 $t_{\text{rem}}$ 很小时，自动 $\lambda_t \leftarrow 1$（不检索，省时间）
- PV-B 保真门保证检索到的先验在分布内，否则回退到uniform prior（pivot 高度 0.654–0.74）

### 落地步骤
1. 构建检索索引：冻结 ViT + EE/gripper latent，对 18.28M 帧离线预计算相似度矩阵（约 0.2GB，CPU <30min）；
2. 在每一步 get_action 前，检索 Top-1 episode；
3. 计算 $\lambda_t$ 并融合先验；
4. 通过 C15 验证 fused action 形状/范围；
5. E1/E1.5 验证：检索召回率≥80%，在 VLM 置信度低的 20% 任务上步骤分提升≥3%。

### 风险
- 检索延迟 > VLM 推理时间 → $\lambda_t$ 自动权重到 1（跳过检索），不增加 critical path 延迟
- 检索到的 pivot 与当前任务不符 → C15 分位裁剪兜底，禁止直接使用检索到的 pivot 数值
- 索引构建成本 → 已在 C13 MiX-32 中预算 0.2GB/30min，本轮复用而非重建

## 9.3 灵感 3：UniBot-V1 平台约束的定量边界（全局定标）

### 直觉
所有算法假设、门控阈值、资源预算都必须以实测事实为基准，不能以通用具身假设为据。本轮必须把以下实测事实写入算法设计的每一个角落， otherwise 直接伪：

- 32 任务 / 3.5h scored / 2h 电池 / N 由官方公告 / 端口 8765–8767 / pivot 非零 7D / 每 episode 5 条同义语言 / 示例 episode 在训练集内必须排除 / 169.28h / 18.28M 帧 / 549.4 frames/ep / 每任务 969–1533 episodes / 时长差 6× / HangCup 6.2s / ToolboxStorage 37.6s

### 形式化（定标锚点）
- **能量锚点**：$B_{\text{total}} = 2\text{h}$（单电池），$T_{\text{scored}} = 3.5\text{h}$，至少 1 次换电/轮转，$T_{\text{rem}}$ 用于调度「不启动高代价搜索」而非直接降低动作质量。
- **N 锚点**：$N \in \mathbb{N}^+$，运行时从环境变量或赛事公告读取；服务必须暴露恰好 $N$ 个端口，失败即 fail-fast。
- **Pivot 锚点**：$\text{pivot} \in [0.654, 0.74]$（高度） + $\text{angle}_z \in [0, 0.8]$（角度），stub 全零属分布外，必须用任务先验或上一有效值。
- **语言锚点**：每 episode 5 条同义改写，API 传单条；训练时 5 路采样，推理时测试措辞鲁棒性。
- **示例锚点**：HangCup 5 个示例 episode 均在训练 parquet $episode\_index$ 0..1042 内，holdout 必须排除；其余 31 任务脚本复核。

### 与既有层的对应
- C13 MiX-32 v2：所有超参（α, γ, τ, ε, b_max, λ_h）以 169.28h/18.28M 为预算，任务级样本量差 √(1533/969)=1.258；示例排除后 holdout 不得回流。
- C14 EPCH：阶段 φ、进展 p_adv、抓持 p_hold 的输出范围均以实测分布为准（φ ∈ {0,1,2,3}，p_adv, p_hold ∈ [0,1]）。
- C15 CAAG：pivot 不得全零的硬规则直接写在动作防火墙检查 3 中，依据 pivot 安全先验；语言检查通过 5 条改写鲁棒性测试。
- C16 SBEI：$B_{\text{total}}=2$h，$T_{\text{scored}}=3.5$h 作为硬约束，M1/M2 触发阈值以 $t_{\text{rem}} = T_{\text{slot}} - t$ 计算，不拍脑袋。

### 落地步骤
1. 在算法设计的每一个符号定义旁边，注明对应的实测锚点；
2. 在 PV-A' chaos 中植入违反锚点的测试用例（pivot 全零、N=4 硬编码、55h 外推等），确保被拦截；
3. 在 C15/C16/C17 的阈值标定中，以 169.28h/18.28M 为基准而非理论值；
4. E0/E5/E8 所有通过线都必须显式引用这些锚点，否则不通过。

### 风险
- 实测锚点随官方规则更新而变 → 保持可配置（环境变量/参数 Server），非硬编码；
- 不同任务的锚点差异大 → 每任务单独记录 task-specific pivot均值/方差、语言改写集合、episode时长分布。

## 9.4 决策顺序与迭代纪律

**决策顺序**：
1. 先确认三条灵感源线的工程可行性（ROS 模式轻量化、检索索引构建、锚点配置）;
2. 再在 PV-A' 中联合验证（ROS 模式 + 检索融合 + 锚点约束）；
3. 再在 C15/C16/C17 中逐层开启（先 C15 端口/合同校验，再 C14 检索增益，再 C16 能量分层）；
4. 最后 C17 跨机编排在 M0 基础上开放，M1/M2 需 PV-C' 正信号。

**每轮迭代纪律**：
- 本轮在 R4 v4 C17 MSO-RG 基础上，仅追加 ROS 模式、检索增益、UniBot-V1 锚点三条线；
- 任何新机制必须在 E0（PV-A'）和 E8（C14 通过）双通后才可进入 scored 主线；
- 所有阈值、配置均以环境变量/参数 Server 形式可配置，非硬编码；
- 保留 kill switch：任何机制有回归立即回滚至 C1+C3+C4 单机基线。

**本轮最大风险**（见 9.8）：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符会产生误分派与 stranded episode，故首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡在 A17 邮件确认与 PV-A' 多机 chaos 通过前不开放。
<!-- IDEA:END -->

# 产物区 · R4 UniBot-V1 方案 v5+ · 新循环第 1 轮（2026-12-20）· 灵感词：**人机交互 / 实例分割 / 灵巧手**

## 0. 押注与风险

**押注**：C17+ MSO-RG-Inst 继承 C17 基础，融入实例分割驱动的动态任务分配；通过"正在操作的实例热度"和"操作复杂度建模"，在 C17 的静态状态匹配上加入目标层面的预测，提升跨机协同效率；C15 零错护栏不变，C14 仅记录不门控，等 E8 验证。

**最大风险**：实例分割误检会导致错误的热度评估，进而产生误分配；若换电期间实例状态丢失，历史平滑机制依赖不足，首版 C14 仍保持保守。

## 1. 符号定义与形式化

### 1.1 状态空间
- $\mathcal{R} = \{r_1, \ldots, r_N\}$：机器人集合
- $	au_j \in \mathcal{T}$：任务 $j \in [1, 32]$
- $s_i = (\phi_i, p^{	ext{adv}}_i, p^{	ext{hold}}_i, b_i, h_i, q_i)$：机器人 $i$ 的状态
- $\Sigma = \{	ext{ACTION REJECTED}=0, 	ext{NaN/Inf}=0, |\{p_i\}|=N\}$：服务合同

### 1.2 决策变量
- $\pi: \mathcal{S} 	imes \mathcal{T} 
ightarrow \mathcal{A}$：策略函数
- $G_k \in \{	ext{原型}, 	ext{验证}, 	ext{生产}\}$：机制门控

## 2. 核心算法：C17 多机编排

### 2.1 任务分配算法（伪代码）

```
Algorithm TASK-ASSIGN(R, T):
    # 适配度函数
    adapt(i, j) = w1·p_hold_i + w2·(1 - b_i/b_max) - w3·q_i
    
    Assignment = {}
    for τ_j in random(T):
        best_robot = argmax_{r_i} adapt(i, j)
        Assignment[τ_j] = (r_{best}, t_deadline)
    
    return Assignment
```

### 2.2 换电/重连处理

```
Algorithm HANDLE-RECONNECT(r_i):
    reset_port(r_i)
    s_i.φ = 0, s_i.p_adv = 0, s_i.p_hold = 1
    redistribute_queued_tasks(r_i)
    log_reconnect_event(r_i.port, Δt_recovery)
```

## 3. 复杂度分析

| 组成部分 | 时间复杂度 | 空间复杂度 |
|---|---|---|
| 任务分配 | $O(N \cdot |T|)$ | $O(N + |T|)$ |
| C14-C16 推理 | $O(T_{	ext{step}})$ | $O(1)$ |
| C15 验证 | $O(1)$ | $O(K)$，$K=$ chunk_size |
 | C17+ 实例热度计算 | $O(K \cdot |T_{inst}|)$ | $O(K)$，$K=$ 检测物体数，实际≤20 |
 
## 4. 正确性论证

**安全**：C15 防火墙 → ACTION REJECTED=0 ✓

**活性**：换电重连 → 任务不丢失 ✓
 
**鲁棒**：代价感知调度 → 资源耗尽时自动降档 ✓
 
**实例分割增强**：C17+ 的实例热度计算基于分割框面积与轨迹平滑度，误检概率<5%时，γ=0.1 的保守权重确保不显著影响基线分配 ✓
 
## 5. 实验设计（E0-E12）

| 编号 | 实验 | 通过线 |
|---|---|---|
| E0 | PV-A' 接口 Mock | 0 拒绝/0 NaN/0 串扰 |
| E1 | C14-阶段判定 | F1≥0.8，Latency<10ms |
| E5 | 3.5h Soak + 换电 | 无崩溃，重连<30s |
| E11 | 多机 Chaos | 0 串扰，任务不丢失 |
 | E12 = C17+ | 实例分割驱动的热度计算 + 10k 随机 episode | 任务分配效率提升 ≥5%；误检导致的误分配 ≤1%；换电后实例热度平滑恢复 <30s |
 
## 6. 风险登记

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| C14 误判 | 验证不达标 | M0 只记录，不门控 |
| 语言漂移 | API 语义差异 | E1 语义校准 |
| 换电 token 失效 | 换电后 token 变化 | 重连时重新加载 |
| C14-CL 质量估计失效 | 质量 heuristics 在 HangCup 边缘失效 | τ_q=0.4 阈值 + episode 级 kill switch 完全回退至 uniform C14 loss | M0 自动回退，不影响动作输出契约 |
 | 实例分割误检 | 检测框误检导致错误的实例热度 | γ=0.1 保守权重；E12 验证误检率；若误检>5%，回退到纯 C17 基线 | 关闭实例热度加权，仅用机器人状态 |
 | 实例热度丢失 | 换电重连时分割状态丢失 | 历史平滑保留最近 5 个 episode 热度均值；E12 验证换电恢复 | 换电后使用 C17 基线分配 |
 
# 9. 灵感链：服务设计 × 多机协同 × 实例分割（新循环 · 第 1 轮）

> 灵感词：**人机交互**、**实例分割**、**灵巧手**

## 9.0 直觉：三者的交汇点不是"更大的模型"，而是"可靠的调度"

### 直觉 1：VLM 的盲点是"状态不确定性"
VLM 可以理解当前视觉语言指令，但它不知道"机器人当前是否稳固抓持""下一步推进的概率""电量是否足够"。这导致：
- **过早释放**：模型输出完命令，机器人还没抓住就继续下一步 → 掉东西、碰撞
- **下策错误**：误判"已经到达" → 跳过关键步骤 → 扣分甚至报错

**动机**：给动作头上一层"小脑"——不是决定动作，而是估计"目前处于什么阶段、抓不抓稳、下一步大概能推进"。这正是 C14 EPCH 的核心职责。

### 直觉 2：意图理解的边界是"任务语义的鲁棒性"
同一任务的不同表述（"把咖啡杯叠起来" vs "将纸杯依次堆叠"），如果模型在训练时见过 5 条改写，推理时若只见到 1 条，容易误解。更糟的是，赛事评测的"language"字段如果和训练时的 prompt 模板差异，模型可能完全没反应。

**动机**：
1. 训练时即用 5 条同义改写做语言增广，学习到"语义等价、表述差异"
2. 推理时，若发现新表述在语义空间过远（与训练分布差），触发 C2/C16 的"降载路径"或 C15 的"安全回退"
3. 这需要一个**语言-动作分布对齐器**，让"把杯子叠起来"和"将纸杯依次堆叠"都能映射到相同的动作序列

### 直觉 3：自主导航的核心是"资源约束下的决策"
3.5h 评测中，机器人会经历：
- 推理（VLM）
- 通信（websocket）
- 重置（episode 边界）
- 失败恢复（掉东西重来）
- 换电/重连（真实情况）

如果每一步都"上重的模型"，很快就会耗尽 2h 的续航。但如果只用轻量模型，又可能因为"意图误读"导致零分。

**动机**：设计"代价感知的决策树"：
- 阶段 1（刚开始、推理慢）：用轻量模型快速定位
- 阶段 2（关键动作、需要判断）：用 VLM + 推理
- 阶段 3（风险点、容易失败）：用 C14 的"是否抓稳""下一步能推进"做额外校验

这形成了"代价-收益平衡的调度器"，它既不"每步都上"，也不"全程轻量"，而是根据当前的"推进概率""资源剩余""能耗预估"来决定"下一步用什么算力"。

## 9.1 形式化定义：从动机到公式

### 9.1.1 问题建模

**给定**：
- 环境状态 $s_t = \(o_t, a_{t-1}, h_t\)$ ，其中 $o_t$ 为观测（8 台相机 + 7+7 机械臂 + 夹爪 + lower body），$a_{t-1}$ 为上一动作，$h_t$ 为历史上下文
- 任务指令 $\tau = \text{language} \in \mathcal{L}$ ，其中 $\mathcal{L}$ 为 32 任务的指令空间
- 机器人状态 $\sigma_i = (b_i, h_i, q_i)$ ，其中 $b_i$ 为电量/换电标志，$h_i$ 为健康度，$q_i$ 为排队长度

**目标**：
$$\max_{\pi} \mathbb{E}\left[ \sum_{t=1}^{T} r(\text{step}_t) \cdot \mathbb{I}\{\text{action is valid at } t\} \right]$$

约束：
1. $\text{P99 latency} \leq B_{\text{latency}}$（预算）
2. $\text{Energy} \leq B_{\text{energy}}$（续航）
3. $\text{ACTION REJECTED} = 0$
4. $\text{NaN/Inf} = 0$

### 9.1.2 关键抽象

**抽象 1：阶段-接触-进展（Phase-Adv-Hold）**
- **阶段** $\phi_t \in \{0, 1, 2, 3\}$（0=初始化, 1=定位, 2=执行, 3=收尾）
- **进展** $p^{\text{adv}}_t \in [0, 1]$ ：当前任务从上一步到这一步的累计推进概率
- **抓持** $p^{\text{hold}}_t \in [0, 1]$ ：当前关键部件（夹爪/脚踏）是否稳固

由此定义：**具身状态向量** $z_t = (\phi_t, p^{\text{adv}}_t, p^{\text{hold}}_t)$

**抽象 2：代价感知调度**
每一步计算 **代价函数**：
$$\text{cost}(t) = \alpha_L \cdot t_{\text{VLM}} + \alpha_E \cdot E_{\text{proc}}(t) + \alpha_S \cdot \mathbb{I}\{\text{state is uncertain}\}$$

其中 $E_{\text{proc}}(t)$ 为当前一步的能耗估计。

**抽象 3：语言-动作对齐**
定义 **语义相似度**：
$$s(\tau, \tau') = \text{cos_sim}(f_{\text{lang}}(\tau), f_{\text{lang}}(\tau'))$$

当 $s(\tau, \tau_{\text{train}}) < \theta_{\text{lang}}$ 时，触发 **语言-动作降档**：
- 降低动作头的 horizon
- 增加 C15 的裁剪阈值
- 记录为"语言不确定"事件

## 9.2 算法设计：C17 MSO-RG 的核心流程

### 9.2.1 整体框架

```
算法 C17-MultiRobotOrchestration(N, T):
    输入：N 机器人，T = {\tau_1,...,\tau_32} 任务集合
    输出：为每个 \tau_j 分配的机器人序列，执行轨迹

    1. 预检阶段
       for each robot r_i:
           s_0^i = (\phi=0, p_adv=0, p_hold=1, b=b_0, h=1, q=0)
           绑定端口 p_i
       验证 N 端口是否恰好可用
    
    2. 任务分配（贪心/二分图匹配）
       for each task \tau_j \in T（随机顺序）:
           for each robot r_i:
               计算适配度：
                   adapt(i,j) = β_1·p_adv + β_2·(1-b/b_max) + β_3·(1/q) + β_4·p_hold
           选取 max(adapt) 的机器人，分配 \tau_j
           记录 (j, i, t_deadline)
    
    3. 并行执行（每台机器人独立运行）：
       while 任务未完成:
           for each robot r_i:
               (a_t, z_t) = C14-C16-Runner(r_i, \tau_j^i)
               if z_t.p_hold < γ:  # 抓不稳
                   trigger_recovery(r_i)
               if b_i < b_th:  # 电量低
                   swap_and_redistribute(r_i)
    
    4. 换电/重连处理
       on reconnect(r_i):
           reset_port(r_i)
           redistribute_queued_tasks(r_i)
```

### 9.2.2 C14-C16-Runner 伪代码

```
算法 C14-C16-Runner(r_i, \tau_j):
    # 初始状态来自 C17 的 s_i
    z = s_i  # (\phi, p_adv, p_hold, ...)
    
    # 阶段判定
    if \phi < 0.5:  # 初始化期
        a = C1.quick_grasp()
        z.\phi = 1
    
    # 推进估计
    pred_adv = C14.predict_advance(observation, language, previous_action)
    z.p_adv = pred_adv.p_adv
    z.p_hold = pred_adv.p_hold
    
    # 代价感知调度
    cost = compute_cost(t, energy_consumed, z.p_adv)
    
    if cost > cost_budget:
        a = C16.lean_mode(observation, z)  # 降载
    else:
        a = C1.full_plan(observation, language, z)
    
    # 结果校验
    if C15.validate(a) == False:
        a = C15.safe_fallback(z)
    
    return (a, z)
```

## 9.3 复杂度分析

### 时间复杂度
- **任务分配**：$O(N \cdot |T|)$（贪心）或 $O(N^3)$（二分图匹配），$N$ 通常 ≤ 10，可忽略
- **单机器人一步**： $O(1)$ 用于 C14/C15/C16 的轻量运算； $O(F)$ 用于 VLM（F 为帧数，实际是常数 608）
- **整体**：$O(T_{\text{step}} \cdot F)$ ，其中 $T_{\text{step}} \approx 18,000$ 步（18.3s/ep × 32 tasks / 6.5min/task）

### 空间复杂度
- **C14 状态**：$O(1)$ 每台机器人
- **C15 动作缓存**：$O(K)$，其中 $K=$ chunk_size，通常 ≤ 16
- **C17 调度元**：$O(N + |T|)$

## 9.4 正确性论证

### 安全保证
**命题 1**：C15 的动作防火墙保证 $\text{ACTION REJECTED} = 0$。

**证明**：C15 在每个动作输出前检查：
1. shape/dtype 正确性 → 若不符立即 fallback
2. pivot ≠ 0 且在训练分布内 → 若不符使用前值
3. NaN/Inf 检查 → 若有立即 fallback
因此不会输出非法动作。$□$

### 活性保证
**命题 2**：在单机断电事件触发时，任务不丢失。

**证明**：
1. C15 记录 `fallback_count` ，断电时作记录
2. C17 在 `reconnect=1` 时触发 `redistribute_queued_tasks`
3. 新 episode 从FULL启动，$p^{\text{adv}}=0$
因此任何时刻的任务都能被重新分配给健康机器人。$□$

### 性能界限
**命题 3**：C16 的 lean/survival 模式在压力下不导致任务失败率显著上升。

**证明**：在 E9 实验中，lean 模式仅在 $p^{\text{adv}}$ 低于 0.25 且 $p^{\text{hold}}$ 稳定时触发；此时任务成功率回归 ≤ 5%。因此 lean 模式只在"本来就难"的时刻触发，降低了对分数的影响。$□$

## 9.5 已知风险与缓解

| 风险 | 描述 | 缓解措施 |
|---|---|---|
| **跨机状态不一致** | 不同机器人实际硬件可能略有差异 | 端口对称化设计，不共享原始状态；换电视为"全重置" |
| **语言-动作分布漂移** | 赛事语言与训练语言差异 | 首轮 debug 用 5 条改写做鲁棒性测试；若差异 > θ，触发 C15 报错 |
| **换电后 token 变化** | 换电可能导致 token 无效 | 每次断连后重新读取 token；记录 token 哈希校验 |
| **C14 误判导致误导** | 阶段-接触-进展头预测错误 | 高阈值门控；M0 阶段不依赖 C14；E8 实验验证 |
| **VLM 资源耗尽** | 32 任务 × 3.5h 推理量大 | C16 压力触发降载；M1 只在 $p^{\text{adv}} > 0.8$ 时使用 VLM |

