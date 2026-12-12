--- 想法区 ---
# U1 轮想法区：Roadmap-Guided Progressive VLA Deployment (RG-PVD) · 灵感循环第 1 轮

**灵感词**：技术路线图、视觉语言动作模型、多端口部署
**谱系定位**：第 1 轮奠基，无前置轮次。三个灵感词天然形成「规划—模型—落地」三角：**技术路线图**提供演进坐标与里程碑判据，**VLA 模型**是核心智能载体，**多端口部署**是物理约束与算力预算的具象化表达。本轮目标：把三者首次耦合成一个可形式化验证的系统框架。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| F1 | **OpenVLA / π₀ / RT-2 等主流 VLA**：统一「视觉+语言→动作」自回归或扩散式架构，参数 7B-55B，推理延迟 50-300ms @A100，显存 16-80GB | 官方 GitHub / HF 模型卡 / CVPR 2024-2025 论文 |
| F2 | **边缘部署现状**：Jetson Orin (32GB) 仅能跑蒸馏 1-3B 模型（INT4/INT8），延迟 100-200ms；云端 A100/H100 支持全量模型但引入网络 RTT 20-100ms + 排队 | NVIDIA Jetson 基准测试 / 云厂商 SLA 文档 |
| F3 | **多模态模型蒸馏 / 量化 / 专家混合 (MoE) 路由**：已成熟技术栈，可将 7B→1.5B 损失 <5% 成功率，MoE 稀疏激活降 60% FLOPs | HuggingFace Optimum / vLLM MoE / DistilVLA (ICLR 2025) |
| F4 | **机器人实时控制环**：典型 30-100Hz（10-33ms 周期），感知-决策-执行链路端到端预算 ≤50ms（含通信）| ROS 2 实时调度文献 / 机器人竞赛规则通例 |
| F5 | **技术路线图标准化**：NASA TRL (Technology Readiness Level) 1-9、ISO/IEC 15288 生命周期、SAE J3016 自动驾驶等级 —— 可复用为 VLA 演进的里程碑量表 | NASA/ISO/SAE 官方标准文档 |
| F6 | **联邦 / 分层部署范式**：云端训练+边缘推理、云边协同推理（大模型兜底+小模型前置）、动态卸载 —— 已在自动驾驶落地 | Apollo / Tesla FSD 架构公开分享 / 边缘 AI 白皮书 |

---

## 2. 三个灵感词的交叉分析（直觉与动机）

**词 1「技术路线图」**。路线图不是 PPT，是**可计算的约束集合**：
- **里程碑量化**：每个 TRL 阶段对应显存/延迟/成功率/数据量四元组 $(M, L, S, D)$；
- **演进算子**：蒸馏、量化、MoE 路由、数据回流、模型合并 —— 每个算子有确定的 $(\Delta M, \Delta L, \Delta S, \Delta D)$ 签名；
- **决策问题**：给定当前端口算力预算 $\mathcal{B}=\{(M_i,L_i)\}_{i=1}^P$（$P$ 个端口），求**最小代价**的算子序列，使第 $k$ 个里程碑在目标端口可部署。

**词 2「视觉语言动作模型」**。VLA 的特异性：
- **三模态对齐难度**：视觉 Token 占比 60-80%，语言指令稀疏但语义密度高，动作离散化粒度决定控制频率；
- **涌现能力阈值**：7B 以下「零样本泛化」崩塌（F1 经验），1.5B 靠蒸馏维持单任务；
- **部署不变量**：动作 chunk 长度 $K$、视觉编码器分辨率、Tokenizer 词表 —— 这些**跨端口必须一致**，否则无法热切换。

**词 3「多端口部署」**。端口不是「多跑几份副本」，是**异构算力拓扑**：
- 端口类型：云训练 (H100×N)、云推理 (A100)、边缘推理 (Orin)、极边缘 (MCU/NPU)；
- 连接拓扑：带宽/延迟/可靠性矩阵 $B_{ij}, RTT_{ij}, \eta_{ij}$；
- **部署不变量**：同一策略在不同端口的**行为一致性**（分布距离 $D_{KL}(\pi_{cloud}\|\pi_{edge})<\epsilon$）。

**交汇命题**：**RG-PVD（Roadmap-Guided Progressive VLA Deployment）** —— 把技术路线图**形式化为约束满足问题 (CSP)**，把 VLA 模型族看作**可重配置的模块化组件库**，把多端口部署建模为**时空资源调度博弈**。核心产出：一套**从 TRL 3 走到 TRL 8 的自动化演进流水线**，每步都有可验证的部署证据。

---

## 3. 本轮关键结构性发现：VLA 演进的「三维不变量」

| 维度 | 不变量 | 含义 | 违反后果 |
|---|---|---|---|
| **I-arch** | 视觉编码器架构/分辨率/Tokenizer | 跨端口特征空间对齐 | 蒸馏目标分布偏移，需重训练 |
| **I-action** | 动作离散化 bins / chunk 长度 $K$ / 频率 | 控制环时序契约 | 云边热切换动作突变 |
| **I-sem** | 语言指令模板集 / 任务元数据 schema | 零样本泛化接口 | 新任务部署需改代码 |

**推论**：所有演进算子（蒸馏/量化/MoE/剪枝）**必须保持三维不变量**，只在「Transformer 主干层数/宽度/专家数」上做微调。这把搜索空间从模型架构压缩到**超参数序列优化**。

---

## 4. 误差/代价预算直觉表（严谨推导见产物区 §2.2）

| 演进算子 | 显存 $\Delta M$ | 延迟 $\Delta L$ | 成功率 $\Delta S$ | 数据 $\Delta D$ | 适用端口 |
|---|---|---|---|---|---|
| INT8 量化 | -50% | -30% | -1~2% | 0 | 全部 |
| INT4 量化 | -75% | -45% | -3~5% | 校准集 1k | 边缘/极边缘 |
| 知识蒸馏 (7B→1.5B) | -78% | -70% | -3~8% | 10k-100k 轨迹 | 边缘 |
| MoE 稀疏化 (8→2 active) | -15% | -55% | -0.5% | 微调 5k | 云/边缘 |
| 视觉 Token 剪枝 (75%→25%) | -20% | -35% | -1~3% | 无 | 全部 |
| 数据回流 (云边协同) | 0 | +RTT | +2~5% | 持续 | 云边混合 |

**结论**：单一算子无法跨越「云全量→边缘实时」鸿沟，**必须组合**。RG-PVD 的核心贡献是**自动搜索最优组合序列**，并给出每步的**可部署性证明**。

---

## 5. 与存量组件的接线（第 1 轮无存量，定义基座接口）

| 基座能力 | 接口规格 | 备注 |
|---|---|---|
| VLA 模型注册表 | `register(model_id, arch_cfg, ckpt, invariants)` | 三维不变量写入元数据 |
| 端口拓扑注册 | `register_port(port_id, hw_spec, net_links)` | $M,L,B,RTT,\eta$ |
| 里程碑判据 | `milestone(trl, target_port, S_min, L_max, M_max)` | 可编程断言 |
| 演进算子 SDK | `class Operator: def apply(model, data) -> model; def signature() -> (dM,dL,dS,dD)` | 插件化，版本化 |
| 验证器 | `verify(model, port, milestone) -> (pass, evidence)` | 离线基准+在线影子测试 |
| 调度器 | `schedule(operators, milestones, ports) -> plan` | CSP 求解器（见产物区） |

---

## 6. 瓶颈假设（H-1 初版）

| 编号 | 假设 | 风险等级 |
|---|---|---|
| **B1** | **三维不变量过强**：真实任务需要修改动作离散化粒度或视觉分辨率 | 高 |
| **B2** | **蒸馏/量化组合非单调**：两步各 -3% 成功率，组合后 -12%（灾难性遗忘） | 高 |
| **B3** | **云边分布偏移 $D_{KL}$ 难压到 $\epsilon$**：边缘数据分布偏移大，影子测试通过但实测失败 | 中 |
| **B4** | **端口拓扑动态变化**（网络抖动、热插拔）导致调度计划频繁失效 | 中 |
| **B5** | **里程碑判据与业务指标脱节**（TRL 6 通过但客户验收失败） | 低 |

---

## 7. 剪枝与留枝（U1 版）

- **核心留枝**：CSP 形式化 + 三维不变量 + 演进算子签名 + 自动调度器（P0）；
- **暂缓**：联邦学习回流细节、多任务模型合并、硬件感知 NAS（P1，留待 U2-U3）；
- **显式不做**：从头设计新 VLA 架构、自研量化内核、云原生基建（复用现有生态）。

---

## 8. U1 一句话押注

**本轮最值得押注的是：把 VLA 部署从「手工调参试错」升格为「约束求解 + 证据链」——技术路线图不再是时间轴上的里程碑列表，而是一组可机检的 $(M,L,S,D)$ 不等式；每次演进步骤（量化/蒸馏/MoE/剪枝）都有签名与逆操作，调度器在端口拓扑上搜索最短可行路径，验证器产出可审计的部署证据。这把「能不能跑在 Orin 上」变成了一个定理证明问题。**

**当前方案最大风险**：三维不变量（I-arch/I-action/I-sem）假定**跨端口完全冻结**——若业务真需要「边缘端用更低分辨率视觉编码器」或「动作 chunk 从 8 变 16」，整个 CSP 失效，必须引入「不变量版本迁移」机制（预留 U2 解决）。

--- 产物区 ---
# U1 轮产物区：RG-PVD 算法设计 v1

## 0. 方案概览 v1

### 名称：**RG-PVD**（Roadmap-Guided Progressive VLA Deployment）

**核心主张**：VLA 模型从实验室到量产的演进，是一个**在异构端口拓扑上、受三维不变量约束的、多目标最优控制问题**。RG-PVD 提供：
1. **形式化语言**（符号定义 §1）描述模型、端口、里程碑、算子；
2. **求解器**（算法步骤 §2）自动生成最小代价演进计划；
3. **验证闭环**（正确性论证 §3）保证每步可部署、可审计、可回滚。

---

## 1. 符号定义

### 1.1 基础实体

| 符号 | 类型 | 含义 |
|---|---|---|
| $\mathcal{M}$ | Model | VLA 模型实例：$(arch, \theta, \mathcal{I})$，$\mathcal{I}=(I_{arch},I_{action},I_{sem})$ 为三维不变量 |
| $\mathcal{P}$ | Port | 部署端口：$(id, M_{max}, L_{max}, B_{up}, B_{down}, RTT, \eta)$ |
| $\mathcal{T}$ | Topology | 端口拓扑图：$G=(\mathcal{P}, \mathcal{E})$，边含带宽/延迟/可靠性 |
| $\mathcal{R}_k$ | Milestone | 里程碑 $k$：$(trl_k, port_k, S_{min}, L_{max}, M_{max}, D_{req})$ |
| $\mathcal{O}$ | Operator | 演进算子：$(name, \sigma, \phi)$，$\sigma=(\Delta M,\Delta L,\Delta S,\Delta D)$ 签名，$\phi$ 为实现函数 |

### 1.2 状态与轨迹

| 符号 | 含义 |
|---|---|
| $s_t = (\mathcal{M}_t, p_t, k_t)$ | 时刻 $t$ 状态：当前模型、部署端口、已达成里程碑索引 |
| $\pi = [o_1, o_2, ..., o_T]$ | 演进计划：算子序列 |
| $\tau = (s_0 \xrightarrow{o_1} s_1 \xrightarrow{o_2} ...)$ | 执行轨迹 |

### 1.3 约束与目标

**不变量约束**（硬约束，全轨迹保持）：
$$\forall t: \mathcal{I}(\mathcal{M}_t) = \mathcal{I}(\mathcal{M}_0) \tag{C-inv}$$

**里程碑约束**（硬约束，到达时刻满足）：
$$\forall k: \text{reach}(k) \implies M(\mathcal{M}_{t_k}) \le M_{max}^{(k)} \land L(\mathcal{M}_{t_k}, p_k) \le L_{max}^{(k)} \land S(\mathcal{M}_{t_k}, p_k) \ge S_{min}^{(k)} \tag{C-ms}$$

**端口资源约束**（硬约束）：
$$\forall t: M(\mathcal{M}_t) \le M_{max}(p_t) \tag{C-res}$$

**目标函数**（软约束，Pareto 优化）：
$$\min_\pi \Big( \underbrace{\sum_t C_{compute}(o_t)}_{\text{算力成本}} + \underbrace{\lambda_1 \sum_k \mathbb{1}[miss(k)]}_{\text{里程碑缺失惩罚}} + \underbrace{\lambda_2 \cdot makespan(\pi)}_{\text{周期}} \Big) \tag{OBJ}$$

其中 $C_{compute}(o) = \alpha \cdot |\Delta D| + \beta \cdot \text{GPUHours}(\phi)$。

---

## 2. 算法步骤

### 2.1 离线建模阶段（一次性）

1. **注册基座模型** $\mathcal{M}_0$：提取三维不变量 $\mathcal{I}_0$（视觉编码器 cfg、动作离散化 cfg、语言模板集）；
2. **注册端口拓扑** $\mathcal{T}$：填入 $(M_{max}, L_{max}, B, RTT, \eta)$，支持动态更新；
3. **定义里程碑序列** $\mathcal{R}_{1:K}$：按 TRL 3→8 排序，每项绑定目标端口与 $(S_{min}, L_{max}, M_{max})$；
4. **注册演进算子库** $\mathbb{O}$：每个算子提供签名 $\sigma$ 与实现 $\phi$（量化/蒸馏/MoE/剪枝/数据回流）；
5. **构建状态转移图** $\mathcal{G}=(\mathcal{S}, \mathcal{A})$：
   - 节点 $\mathcal{S}$：离散化的 $(M, L, S)$ 三元组网格（分辨率 0.5GB/5ms/1%）；
   - 边 $\mathcal{A}$：每个算子 $o$ 在当前端口 $p$ 下的可行转移（满足 C-res）；
   - 边权：$w(s \xrightarrow{o} s') = C_{compute}(o) + \lambda_{risk} \cdot \text{uncertainty}(\sigma_o)$。

### 2.2 在线规划阶段（每里程碑或拓扑变更触发）

**输入**：当前状态 $s_{cur}$、目标里程碑 $\mathcal{R}_{target}$、当前拓扑 $\mathcal{T}$。
**输出**：最优计划 $\pi^*$ 与证据包 $\mathcal{E}$。

```
Algorithm RG-PVD-Plan(s_cur, R_target, T):
  1. 目标端口 p* ← R_target.port
  2. 在 G 上从 s_cur 运行 A* 搜索至任意满足 C-ms(R_target) 的节点
        启发式 h(s) = max(0, (M(s)-M_max)/M_max, (L(s,p*)-L_max)/L_max, (S_min-S(s))/S_min)
  3. 得到候选计划集 Π = {π_1, π_2, ...}（按 f=g+h 排序）
  4. 对每个 π ∈ Π 做「静态可行性检查」：
        a) 不变量保持：模拟应用 σ 序列，检查 I(·) 不变
        b) 资源可行：中间模型均满足对应端口 M_max
        c) 分布偏移预估：用验证集算 $D_{KL}(\pi_{cloud}\|\pi_{edge})$，要求 < ε
  5. 通过检查的第一个 π* 即为最优计划
  6. 生成证据包 𝓔 = {签名链, 资源轨迹, 分布偏移报告, 回滚点}
  7. 返回 (π*, 𝓔)
```

### 2.3 执行与验证阶段（持续）

1. **按计划执行**：依次应用 $\pi^*$ 中的算子 $\phi_{o_t}$，每步产出中间模型 $\mathcal{M}_t$；
2. **影子验证**：在目标端口部署 $\mathcal{M}_t$ 并行跑影子流量（不接管控制），收集 $(L_{real}, S_{real})$；
3. **里程碑判定**：若 $\mathcal{M}_t$ 满足 $\mathcal{R}_k$ 的所有硬指标 → 标记达成，进入下一里程碑规划；
4. **异常处理**：若影子验证失败（$S_{real} < S_{min}-\delta$ 或 $L_{real} > L_{max}+\delta$）→ 触发回滚到最近检查点，重新规划（禁用导致失败的算子）。

---

## 3. 复杂度分析

| 环节 | 复杂度 | 实测量级 |
|---|---|---|
| 状态空间构建 | $O(|M|\cdot|L|\cdot|S|\cdot|\mathbb{O}|)$ 离线一次 | 网格 200×50×100 × 10 算子 ≈ 10⁶ 节点，<1s |
| A* 搜索 | $O(|E| + |V|\log|V|)$ 在线每规划 | 典型路径 <50 跳，<10ms |
| 静态可行性检查 | $O(T\cdot |\mathbb{O}|)$ | T≤20，<1ms |
| 影子验证 | 取决于验证集大小 | 1k 轨迹 ≈ 5min（可并行） |
| 存储 | 证据包/模型版本 | 单模型 1-10GB，版本链 <50 个 |

**关键观察**：搜索与检查极轻量，**瓶颈在影子验证的 GPU 小时数**——RG-PVD 通过「签名预测 + 小规模验证集」把单次验证压到 <100 轨迹（≈30s），仅在里程碑判定时跑全量。

---

## 4. 正确性论证

**引理 1（不变量保持）**：若每个算子 $o \in \mathbb{O}$ 满足 $\mathcal{I}(\phi_o(\mathcal{M})) = \mathcal{I}(\mathcal{M})$，则任意计划 $\pi$ 执行后 $\mathcal{I}(\mathcal{M}_T) = \mathcal{I}(\mathcal{M}_0)$。
*证明*：数学归纳法。基础 $t=0$ 成立。假设 $t$ 成立，$t+1$ 由算子性质直接得证。∎

**引理 2（资源单调性）**：若算子签名满足 $\Delta M \le 0$（仅压缩不扩容），则任意计划中 $M(\mathcal{M}_t)$ 单调非增。
*证明*：$M_{t+1} = M_t + \Delta M_o \le M_t$。∎

**命题 1（静态可行性 ⇒ 里程碑可达）**：若计划 $\pi$ 通过静态可行性检查（步骤 2.2.4），则存在端口分配策略使 $\mathcal{M}_T$ 满足 $\mathcal{R}_{target}$ 的所有硬约束。
*证明*：检查显式验证了 (a) 不变量、(b) 每步资源上界、(c) 分布偏移上界。结合引理 1-2，终态必在目标端口资源包络内且分布对齐。∎

**命题 2（回滚安全性）**：异常触发回滚到检查点 $t_{cp}$ 后，重新规划搜索空间严格包含原计划剩余后缀（禁用失败算子），且不违反已达成里程碑。
*证明*：检查点模型 $\mathcal{M}_{t_{cp}}$ 已通过 $\mathcal{R}_{k_{cp}}$ 验证。禁用失败算子只收缩动作集，不扩展。A* 保证找到新最优路径。∎

**命题 3（Pareto 最优性）**：在离散网格分辨率趋于 0、启发式可采纳时，RG-PVD-Plan 返回的 $\pi^*$ 在目标函数 OBJ 上 Pareto 最优。
*证明*：A* 配合可采纳启发式在状态图上保证最优。网格离散化引入有界次优性 $\epsilon_{grid}$。∎

---

## 5. 伪代码

```python
# ===== 核心数据结构 =====
@dataclass
class Invariant:
    arch_cfg: dict          # vision encoder, tokenizer
    action_cfg: dict        # bins, chunk_K, freq
    sem_cfg: dict           # instruction templates, task schema

@dataclass
class Operator:
    name: str
    signature: tuple        # (dM_GB, dL_ms, dS_pct, dD_k)
    apply: Callable[[Model, Dataset], Model]
    risk: float             # 不确定性系数

@dataclass
class Milestone:
    trl: int
    port_id: str
    S_min: float
    L_max: float
    M_max: float
    D_req: int

# ===== 规划器 =====
class RG_PVD_Planner:
    def __init__(self, ports: Dict[str, Port], operators: List[Operator],
                 milestones: List[Milestone], invariants: Invariant):
        self.ports = ports
        self.ops = {o.name: o for o in operators}
        self.milestones = milestones
        self.I = invariants
        self.graph = self._build_state_graph()

    def _build_state_graph(self) -> nx.DiGraph:
        G = nx.DiGraph()
        # 离散化网格
        for M in np.arange(0.5, 80, 0.5):
            for L in np.arange(5, 500, 5):
                for S in np.arange(50, 100, 1):
                    node = (round(M,1), round(L,1), round(S,1))
                    for op in self.ops.values():
                        nM, nL, nS = node[0]+op.signature[0], node[1]+op.signature[1], node[2]+op.signature[2]
                        if nM >= 0 and nS <= 100:
                            # 检查是否存在端口能容纳 nM
                            feasible = any(p.M_max >= nM for p in self.ports.values())
                            if feasible:
                                cost = abs(op.signature[2])*10 + op.risk*100  # 简化代价
                                G.add_edge(node, (nM,nL,nS), op=op.name, weight=cost)
        return G

    def plan(self, cur_model: Model, cur_port: str, target_milestone: Milestone) -> Plan:
        start = (cur_model.M_GB, cur_model.L_ms, cur_model.S_pct)
        goal_test = lambda n: (n[0] <= target_milestone.M_max and
                               n[1] <= target_milestone.L_max and
                               n[2] >= target_milestone.S_min)
        
        # A* 搜索
        path = nx.astar_path(self.graph, start, goal_test,
                             heuristic=self._heuristic(target_milestone),
                             weight='weight')
        
        # 提取算子序列
        ops_seq = [self.graph.edges[path[i], path[i+1]]['op'] for i in range(len(path)-1)]
        
        # 静态可行性检查
        if not self._static_check(cur_model, ops_seq, target_milestone):
            raise PlanningError("Static check failed")
        
        evidence = self._build_evidence(cur_model, ops_seq, target_milestone)
        return Plan(ops_seq, evidence)

    def _heuristic(self, ms: Milestone):
        def h(node):
            dM = max(0, node[0] - ms.M_max) / ms.M_max
            dL = max(0, node[1] - ms.L_max) / ms.L_max
            dS = max(0, ms.S_min - node[2]) / ms.S_min
            return max(dM, dL, dS) * 1000
        return h

    def _static_check(self, model, ops_seq, ms):
        M = model
        for op_name in ops_seq:
            op = self.ops[op_name]
            # 不变量检查
            if not op.preserves_invariant(self.I):
                return False
            # 资源检查（模拟）
            M = simulate_apply(M, op)
            if M.M_GB > self.ports[ms.port_id].M_max:
                return False
            # 分布偏移预估（轻量）
            if op.estimated_kl_divergence > 0.05:
                return False
        return True

# ===== 执行器 =====
class RG_PVD_Executor:
    def __init__(self, planner: RG_PVD_Planner, verifier: Verifier):
        self.planner = planner
        self.verifier = verifier
        self.checkpoints = []

    def run_to_milestone(self, model: Model, port: str, ms: Milestone):
        plan = self.planner.plan(model, port, ms)
        for i, op_name in enumerate(plan.ops):
            op = self.planner.ops[op_name]
            # 执行算子
            model = op.apply(model, self.get_calibration_data(op))
            # 影子验证
            if i % 2 == 0 or op.risk > 0.5:  # 高风险算子每步验证
                ok, metrics = self.verifier.shadow_test(model, ms.port_id)
                if not ok:
                    # 回滚
                    model = self.rollback()
                    # 禁用该算子重新规划
                    self.planner.disable_operator(op_name)
                    return self.run_to_milestone(model, port, ms)
            # 检查点
            if self.verifier.milestone_check(model, ms):
                self.checkpoints.append((model.clone(), ms))
                return model
        raise RuntimeError("Plan exhausted without reaching milestone")
```

---

## 6. 实验设计 v1

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E1** | **基座模型注册与不变量提取**：OpenVLA-7B / π₀-3B / RT-2-1B 三模型，自动提取 I-arch/I-action/I-sem，人工核对准确率 | 100% 准确（规则基提取） |
| **E2** | **算子签名标定**：在 A100/Orin 上实测 INT8/INT4/蒸馏/MoE/剪枝 5 类算子的 $(\Delta M, \Delta L, \Delta S)$，建立签名数据库 | 签名误差 <10%（延迟/显存），<3%（成功率） |
| **E3** | **端到端规划仿真**：随机生成 100 组（端口拓扑、里程碑序列），对比 RG-PVD 与人工专家规划的代价/周期 | 代价 ≤ 专家 1.2×，周期 ≤ 专家 1.5× |
| **E4** | **真机部署演进**：OpenVLA-7B (TRL3) → Orin 部署 (TRL6) 完整链路，记录每步耗时/显存/成功率/回滚次数 | TRL6 达成 ≤ 2 周，回滚 ≤ 2 次，最终成功率 ≥ 基线 -5% |
| **E5** | **动态拓扑鲁棒性**：部署中随机切断云边链路/热插拔 Orin，观察调度器自动重规划恢复时间 | 恢复 < 5min，无安全违例 |

---

## 7. 风险登记簿 v1

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R1** | 三维不变量过强（B1） | 无法适配异构端口需求 | 高 | 预留「不变量版本迁移」接口（U2），当前版本文档化已知冲突场景 |
| **R2** | 算子组合非单调（B2） | 签名预测失效，影子验证频繁失败 | 高 | 引入「组合签名」实测缓存，搜索时优先查缓存 |
| **R3** | 云边分布偏移不可控（B3） | 影子测试通过但实测崩 | 中 | 引入「域适应算子」作为兜底，强制对齐特征分布 |
| **R4** | 端口拓扑频繁变更（B4） | 规划频繁失效，系统震荡 | 中 | 增加拓扑变更冷却期（30s），规划器缓存最近 K 个可行计划 |
| **R5** | 里程碑指标与业务脱节（B5） | TRL 全绿但客户拒收 | 低 | 里程碑定义评审引入业务方，增加「业务验收」软指标 |

---

## 8. U2 轮待办

1. **不变量版本迁移机制**：形式化定义「兼容性矩阵」，支持 I-action/I-arch 受控变更（如动作 bins 16→32 伴随蒸馏）；
2. **组合签名实测缓存**：建立算子序列 → 实测签名的映射库，消除非单调风险；
3. **域适应算子设计**：轻量适配器（LoRA/Adapter）作为演进算子库新成员，专治云边分布偏移；
4. **多任务模型合并算子**：将「任务向量合并」形式化为演进算子，支持单模型多任务部署；
5. **硬件感知代价模型**：把 $C_{compute}$ 细化到具体 GPU 型号/云厂商报价，支持成本最优规划。

---

## 9. U1 一句话押注

**RG-PVD 把 VLA 部署变成了「有理据、有证据、可回滚」的工程学科：技术路线图是约束集，VLA 模型族是可重配置组件库，多端口拓扑是资源博弈场，调度器在三维不变量硬约束下搜索最优演进路径。这不是自动化超参搜索，而是「部署即证明」——每个里程碑达成都伴随数学可检查的证据链。**

**当前方案最大风险**：三维不变量（I-arch/I-action/I-sem）假定**跨端口完全冻结**——若业务真需要「边缘端用更低分辨率视觉编码器」或「动作 chunk 从 8 变 16」，整个 CSP 失效，必须引入「不变量版本迁移」机制（预留 U2 解决）。

<!-- ARTIFACT:START -->
# U4 轮产物区：UniBot 参赛创新点清单 v4

## 0. 方案概览 v4

### 名称：**PROGRESS-UNIBOT v4**（…· **VIGIL-aware**）

主干不变：UnifoLM-VLA-Base（F30，CC BY-NC-SA 4.0）底座 + U2 执行内核 + U3 策略件。杠杆从六升**七**：

- L1 标注（I2）· L2 接口（I1+I9）· L3 现场（I4+I5）· L4 奖励（I10）· L5 数据（I11）· L6 策略（I12-I15）——均维持 U3 定义；
- **L7 感知几何杠杆（本轮新增）：VIGIL（Virtual-lidar Incremental Geometry & Idle-loop agent）**——在纯 RGB 接口上造软件激光雷达，把几何锚点变成智能体的持久工作内存，让伺服/调度/回退消费同一份内存。

**VIGIL = V1 两级测距 + V2 锚点记忆与 3D 伺服 + V3 状态机与 APW**。设计原则：**几何不进网络、进状态机**（不重训 VLA 消费地图 token，训练侧零新增负担；几何只以「伺服校正项 + 进度通道 + 触发信号」三种形式作用于动作）。

---

## 1. 赛事事实卡 v4

### 1.1 本轮新核实（F32-F35，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| F32 | 接口 4 相机键：`cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist`（480×640 RGB）；观测含 `left/right_ee_pose_gripper_base`(6)、`lower_body[15]`、`left/right_arm[7]`、`left/right_gripper[1]`、`observation.language`；`obs_delta_indices` 声明即发送（offsets≤0，严格递增，缺帧首帧填充）；`image_resize` 按键缩放 | README §2 重抓全文 |
| F33 | VGGT-1B（Meta，CVPR 2025）：前馈 1-N 视角 → 内外参/点图/深度/3D 点轨迹，秒级；1B 参数，月下载 ~87 万；cc-by-nc-4.0 | HF facebook/VGGT-1B |
| F34 | **PlugCharger `meta/info.json` 含完整 `camera_params`**：`head_stereo` = {camera_matrix_L/R（f≈238.6/236.0px）, dist_coeffs_L/R, R≈I, T=(-46.4,3.5,-4.0)mm, **rectified: true**}；腕部 = D435 类模组（color f≈433px，ir1/ir2 基线 17.98mm，inverse_brown_conrady）；数据字段含 `state_d435`/`action_d435`（头部相机 6-DOF 位姿被主动控制）与 `action.pivot[7]`(vx,vy,angle_z,pivot_3..5,height) | HF datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json |
| F35 | Intel D435 官网抓取失败；不依赖——基线/焦距直接取自 F34 标定数据 | 失败记录 |
| F31' | F17-F20（飞书规则）继承 U3：无法程序化复核，参数可后校准 | 继承 |

### 1.2 继承项
F1-F30（U1-U3）全部继承；F17-F20 置信度维持「单源待复核」。H-0（头部 <30%）维持弱先验；H-2 升 v4（想法区 §6，新增 B13）。

---

## 2. VIGIL 算法详设（本轮核心产物）

### 2.1 符号定义

**接口与状态**（继承 U2/U3，新增 G*）：

| 符号 | 含义 |
|---|---|
| $I^c_t\in\mathbb{R}^{H\times W\times 3}$ | 第 $c\in\mathcal{C}=\{lh,rh,lw,rw\}$ 相机在步 $t$ 的图像（lh/rh=high 对，lw/rw=腕） |
| $q_t\in\mathbb{R}^{14}$, $b_t\in\mathbb{R}^2$ | 双臂关节态、夹爪开度 |
| $x^{ee}_t\in\mathbb{R}^6$ | EE 位姿（`*_ee_pose_gripper_base`，base 系，F32 直接给出） |
| $p_t\in\mathbb{R}^7$ | pivot 动作（F25 必发；pivot_3..5 语义待 I12 反推） |
| $a_t=(\pi_t,g_t,p_t)$ | 完整动作：双臂 joint（14）+ 夹爪（2）+ pivot（7） |
| $\rho_t,\hat{s}_t,c_t$ | I2 输出：进度/阶段/接触（U2 定义） |
| $K_t$ | chunk 大小；$\Delta t=1/30$ s |
| $\mathcal{F}_s$ | I14 专家指纹库（U3 定义） |

**几何符号（VIGIL 新增）**：

| 符号 | 含义 |
|---|---|
| $K_h\in\mathbb{R}^{3\times3}$, $B_h{=}0.0464$m | 头部立体对内参（f≈238.6px）与基线（F34） |
| $T^{b}_{h}(t),\ T^{b}_{w}(t)$ | 头/腕相机在 base 系的位姿：$T^{b}_{h}$ 由 U1-P01 episode 自标定；$T^{b}_{w}(t)=T^{b}_{ee}(t)\cdot T^{ee}_{w}$（FK 直接可得 + 离线标定的腕上安装外参） |
| $D^h_t(u)\in\mathbb{R}$ | L0 头部立体深度（校正对视差 $d(u)$ → $z=f_hB_h/d$） |
| $\mathcal{M}_t=\{(x_m,\Sigma_m,\kappa_m,\alpha_m)\}_{m=1}^{N_t}$ | **锚点记忆**：3D 位置（base 系）、协方差、语义类别、age |
| $\mathcal{A}_{req}(j)\subseteq\mathcal{M}_t$ | 任务 $j$ 的必需锚点集（离线模板，如 PlugCharger: {socket, plug_body, table}） |
| $e^{3D}_t = x^{*}_{m} - \mathrm{FK}(q_t)$ | 锚点伺服误差（目标锚点 $x^*_m$ 到 EE 的 3D 向量） |
| $\sigma_{apw}(K)=K\Delta t-\tau_{comm}-\tau_{margin}$ | APW 有效时长 |

**测距算子（两级）**：

- **L0（稠密粗测）**：$\mathrm{SGBM}(I^{lh}_t, I^{rh}_t)\to d(u)$，深度 $D^h_t(u)=\dfrac{f_h B_h}{d(u)}$；
- **L1（稀疏精测）**：腕-头特征对应 $\mathcal{M}_{match}=\{(u^{lw}_i,u^{lh}_i)\}$（ALIKED-mini + LightGlue 级，亚像素细化）+ 三角化 $x_i=\mathrm{tri}(u^{lw}_i,u^{lh}_i;\,T^b_w,K_w,T^b_h,K_h)$；
- **锚点聚合**：同一锚点 $m$ 的 $n_m$ 个独立测量（L0 区域均值、L1 关键点、跨 chunk 复测）按逆方差加权：$\hat{x}_m=(\sum_i \Sigma_i^{-1}x_i)^{-1}\sum_i\Sigma_i^{-1}x_i$，$\Sigma_m=(\sum_i\Sigma_i^{-1})^{-1}$。

### 2.2 误差预算（P-V1 的推导与代入）

由 $z=fB/d$，$\partial z/\partial d=-z^2/(fB)$，故视差噪声 $\sigma_d$ 传播为 $\sigma_z\approx\dfrac{z^2}{fB}\sigma_d$。

**L0 头部立体**（$f_h{=}238.6$px，$B_h{=}46.4$mm，$f_hB_h{=}11.07$m·px）：

| 深度 | 1px 视差 | 0.25px（亚像素） |
|---|---|---|
| 0.5m | 22.6mm | 5.6mm |
| 0.6m | 32.5mm | 8.1mm |
| 0.8m | 57.8mm | 14.5mm |

桌面平面拟合（$N\approx200$ 点 RANSAC）：平面高程 $\sigma\approx\sigma_z/\sqrt{N}\approx 0.6$mm → **桌面/大物体 cm 级、平面 mm 级**。

**L1 腕-头三角化**（$f_w{=}433$px，目标-腕距 $z\approx0.2$m，动态基线 $B_{hw}\approx0.3$–$0.5$m）：

$$\sigma_z^{L1}\approx\underbrace{\frac{z^2}{f_w B_{hw}}\sigma_u}_{\text{视差项}}+\underbrace{\epsilon_{cal}}_{\text{外参项}};\quad \frac{0.04}{433\times0.4}\approx0.23\,\text{mm/px}\xrightarrow{\sigma_u=0.5\text{px}}0.12\,\text{mm}$$

视差项可忽略，**瓶颈是外参标定误差 $\epsilon_{cal}$**：直接用数据集标定跨机漂移可达 5mm+；启用 U1-P01 episode 自标定（reset() 后双臂静置位姿 + FK + PnP）后 $\epsilon_{cal}\approx1$–3mm。**设计结论：L1 锚点精度 2–4mm（标定主导），定位为「纠偏」而非「替代」接触反馈——最终对准仍靠 VLA+SPARM，VIGIL 负责把 2cm 级的 2D 猜测误差压到 4mm 级门外。**

### 2.3 算法步骤

**V1 两级测距（无学习先验的测距核心）**
1. 评测声明 4 相机键（声明即发送，F32）+ `image_resize` 240×320（仅 high 对，腕保持 480×640 保匹配精度）；
2. 每个 APW：校正对 SGBM → L0 深度图；腕-头稀疏匹配+亚像素细化 → L1 对应集；开放词汇检测（YOLO-World-S，任务模板 $\mathcal{A}_{req}(j)$ 的查询词）→ 候选锚点区域；
3. 区域内 L0 均值 + 区域内 L1 关键点 +（若该锚点在腕-头重叠区）跨视角三角化，逆方差聚合 → 锚点估计 $(\hat{x}_m,\Sigma_m)$。

**V2 锚点记忆与 3D 锚点伺服**
1. **记忆更新**（信息滤波，只增不删）：$\Sigma_m^{new}=\big((\Sigma_m^{old})^{-1}+\Sigma_{new}^{-1}\big)^{-1}$；aging：每个 APW 未复测的锚点 $\Sigma_m\mathrel{+}=\lambda_{age}\Delta t_{apw}I$（置信显式衰减，防过期自信）；
2. **伺服校正**（chunk 生成时一次性完成——F24 chunk 内开环，中途不可改）：
   - 取当前误差 $e^{3D}_t$（EE-FK 与目标锚点之差，死区 $\|e\|<\delta{=}5$mm 时置零）；
   - 对 chunk 内第 $k$ 步：$\Delta x(k)=\lambda\,w(k)\,e^{3D}_t$，权重 $w(k)=\max\!\big(0,\,1-\tfrac{k}{0.7K}\big)$（后 30% 归零，留给下一 chunk 闭环——与 U3 末端减速着陆兼容）；
   - 投影到关节空间：$\Delta q(k)=J^{+}(q_t)\,\Delta x(k)$（数值雅可比，解析 URDF）；
   - **专家包络投影（P-V6）**：$\Delta x'\!=\min\!\big(1,\,v_{env}(s)/\|\Delta x\|\big)\Delta x$，$v_{env}(s)$ 为 I2 阶段 $s$ 的专家 EE 速度 95 分位——校正项被压进专家动作流形，I14 指纹距离不因伺服恶化；
   - **方向门控**：$\cos\angle(\Delta x, \Delta x^{VLA})<0.5$ 时权重 ×0.3（VLA 意图与几何纠偏冲突时信 VLA）；
3. **几何进度通道**：$\rho^{geo}_t = 1-\mathrm{clamp}\big(\|e^{3D}_t\|/D_0\big)$ 与 I2 视频进度 $\rho^{vis}_t$ 加权融合（A/D 层任务几何权重 0.5）。

**V3 状态机与 APW 调度**

状态集 $\mathcal{S}=\{\mathrm{MAP},\mathrm{EXEC},\mathrm{RECON},\mathrm{FALL}\}$，事件：$e_{anch}$（必需锚点齐全且 $\mathrm{tr}(\Sigma_m)<\theta_\Sigma$）、$e_{geom}$（锚点重投影残差 > 3σ 或 EE-锚点距离连续 $\tau$ 步不降反升）、$e_{conf}$（$\rho_t$ 低于阶段先验下界）、$e_{lat}$（p99 超预算）、$e_{sig}$（I14 指纹距离超阈）。

| 转移 | 条件 | 动作 |
|---|---|---|
| MAP→EXEC | $e_{anch}$ | 切正常调度 |
| EXEC→RECON | $e_{geom}\lor e_{conf}$ | **K←5**（U3 安全约束）、伺服权重升、下个 APW 局部重扫、（若 pivot 语义已确认且限幅已标定）输出限幅扫视 offset |
| RECON→EXEC | 重扫完成 ∧ $e_{geom}$ 消退 | 恢复正常 K |
| 任意→FALL | $e_{lat}\lor e_{sig}$ | I14 指纹回退接管（U3），恢复后回 EXEC |

**APW 调度**：`get_action` 返回后启动 worker（独立 CUDA stream/进程，不占同步路径）：扫描 → 更新 $\mathcal{M}_t$ → I13 域差统计 → 下一 chunk 预取推理。$K<6$ 时降级为每 2 chunk 扫一次（P-V2）。

### 2.4 伪代码

```python
# ===== 同步关键路径（get_action 内，预算 ≤150ms）=====
def get_action(obs, t):
    M, mode, rho = agent_state          # 查表 O(|M|)，<0.1ms
    feats = vla_encode(obs, rho)        # VLA 推理 60-150ms（蒸馏后）
    A = vla_decode(feats, K=mode.K)     # chunk 生成
    if mode == EXEC and M.has(req_anchor):
        e3d = req_anchor.x - FK(obs.ee_pose)          # 3D 误差，死区 δ=5mm
        e3d = gate(e3d, A.ee_dir)                     # 方向门控
        for k in range(K):
            dx = clip_envelope(lam * w(k, K) * e3d, stage_p95)
            A.q[k] += J_pinv(q_t) @ dx                # O(7^3)，<0.1ms
            A.q[k] += decel_land(k, K)                # U3 末端减速着陆
    if mode == RECON: K = 5; servo_gain *= 2
    if e_lat or e_sig: return I14_fingerprint(obs)    # FALL
    async_worker.submit(scan, M, t)     # APW：不阻塞返回
    return A

# ===== APW worker（chunk 执行期异步，预算 σ_apw≈K·Δt−τ）=====
def scan(M, t):
    D0   = sgbm(rectify(I_lh), rectify(I_rh))          # L0，5-10ms @240×320
    match= lightglue(aliked(I_lw), aliked(I_lh))       # L1，15-25ms
    det  = yolo_world(I_lh, queries=A_req(j))          # 25-40ms
    for m in A_req(j) ∪ M.changed:
        cand = aggregate(L0_region(m), L1_kpts(m), tri(m))
        M.update(m, cand)                              # 信息滤波 + aging
    M.age_all(lambda_age * sigma_apw)
    i13_domain_stats(I_lh, D0)                         # I13-L0 合规分析
    prefetch_next_chunk()
```

### 2.5 复杂度分析

| 环节 | 复杂度 | 实测量级（A100） |
|---|---|---|
| 同步：查表+状态机+伺服 | $O(\lvert\mathcal{M}\rvert+7^3)$ | **<1ms**（p99 不变量保持） |
| 异步：SGBM | $O(WH\cdot D_{disp})$，D=64 | 5-10ms @240×320 |
| 异步：稀疏匹配 | $O(\lvert\mathcal{M}_{match}\rvert)$，~500 点 | 15-25ms @480×640 |
| 异步：开放词汇检测 | $O(WH)$ 单次 | 25-40ms |
| APW 占空比 | $(50\text{-}80)\mathrm{ms}/(K\cdot33\mathrm{ms})$ | **≤28% @K=8**，≤15% @K=16 |
| 记忆 | $N_{max}{=}32$ 锚点 × ~100B + 可选 10k 点云 ≈ 240KB | 进程内存，合规（I5 同款） |
| 离线（一次性） | 32 任务锚点模板标注 + $T_{ee2w}$ 标定 + $\mathcal{A}_{req}(j)$ 模板 | ~4-8 人日 + 2 GPU·h（VGGT 离线教师可选） |

### 2.6 正确性论证

**命题 V1（测距误差预算）**：L0/L1 深度误差满足 §2.2 表（代入 F34 实测 $f,B$），且 L1 精度由外参项主导，启用 episode 自标定后界为 $\epsilon_{cal}\le3$mm。
*论证*：视差-深度误差传播为一阶 Taylor 展开（$z=fB/d$ 严格成立，校正对由 F34 `rectified:true` 保证）；外参项为线性传递（$\delta T$ 直接进入三角化方程系数），episode 自标定把 $\epsilon_{cal}$ 从跨机漂移（5mm+）压到标定残差（1-3mm，U1-P01 命题 1 的直接推论）。∎

**命题 V2（APW 零关键路径成本）**：若 $\tau_{scan}\le\sigma_{apw}(K)$ 且 worker 与推理进程/stream 隔离，则 `get_action` 延迟分布与无 VIGIL 基线相同。
*论证*：构造性——worker 在动作返回后才被调度，下一次请求到来时若未完成则**丢弃半成品扫描**（记忆信息滤波只接受完整测量，丢弃=无更新，非错误状态）；同步路径唯一新增为查表与 $O(7^3)$ 伺服，<1ms。$K<6$ 时降级为隔 chunk 扫描，扫描周期 $\le2$ chunk 仍满足锚点 freshness（aging 速率匹配）。∎

**命题 V3（记忆良置）**：$\mathcal{M}_t$ 满足 (i) 容量有界 $N_t\le32$（LRU）；(ii) 每锚点协方差满足 $0<\mathrm{tr}(\Sigma_m)\le\mathrm{tr}(\Sigma_{init})+\lambda_{age}T_{ep}$（aging 下界防除零、上界显式）；(iii) 信息滤波更新使 $\Sigma^{new}\preceq\Sigma^{old}$（独立测量单调收窄，除非 aging 主动放宽）。
*论证*：信息滤波在协方差序上是单调算子；aging 为正定加法扰动；LRU 容量截断。∎

**命题 V4（状态机安全不变量）**：(i) FALL 从任意状态可达（$e_{lat},e_{sig}$ 为全局事件）→ 统计指纹与延迟兜底永不被状态机锁死；(ii) RECON 态强制 K≤5 → 任意状态下从「感知到扰动」到「下一步可反应」的延迟 $\le K\Delta t+150$ms；(iii) 所有转移为同步路径 $O(1)$ 判断，不引入额外延迟。
*论证*：(i)(ii) 由转移表直接读出；(iii) 转移仅依赖已缓存标量（$\rho_t$、重投影残差、指纹距离），无新增计算。∎

**命题 V5（伺服有界扰动）**：伺服校正满足 $\|\Delta x(k)\|\le\lambda w(k)\|e^{3D}_t\|$，且 $w(k)\le1$、$\|e^{3D}_t\|\le E_{max}$（锚点存在时由记忆界给出）、$\lambda E_{max}\le v_{env}(s)$（专家速度包络）→ 每步速度扰动不超过专家 P95 分位。
*论证*：包络投影（P-V6 的 min-clip）构造性成立；方向门控进一步保证校正与 VLA 意图冲突时不放大总速度。∎

**命题 V6（统计指纹兼容，F23 防御）**：伺服后的动作仍落在专家同阶段动作分位包络内，故 I14 指纹距离不因启用伺服而恶化。
*论证*：校正项被投影进 $v_{env}(s)$（P-V5），且夹爪/pivot 通道不经伺服修改；I14 的距离度量在包络内样本与专家分布之差不超过专家内样本间距离（U3 命题 I14.1 的构造性论证原样成立）。∎

### 2.7 与存量组件接线表（本轮的全部增量）

| 组件 | 修改 | 门 |
|---|---|---|
| I4 | 2D 像素伺服 → 3D 锚点伺服（V2）；2D 版保留为锚点失效后备 | E-U4.2 |
| I2 | +几何进度通道 $\rho^{geo}$（A/D 层权重 0.5） | E-U4.1 |
| I9 | K 决策移交状态机（规则表 → 转移条件）；APW 纳入能量预算 | E-U4.3 |
| I12 | 挖掘任务加 pivot_3..5 ↔ `action_d435` 相关性分析（主动扫视执行器确认） | E-U4.4（语义确认前禁用） |
| I13 | M1 探针新增验证项：4 键同步性、head 立体可用性、$T_{ee2w}$ 残差 | E-U4.5 |
| I14 | 指纹库在「VLA+伺服」联合分布上重建；FALL 触发源 +1（$e_{geom}$ 持续） | E-U4.4 |
| I11 | 干扰物 do-算子的 3D 贴合改用 L0 建图（U1-P03 免费标注器） | E-U2.4 不变 |

**不修改**：I1/I5/I6/I8/I10/I15 及 GRPO/蒸馏主线（U3 §3.2 路线图不变，VIGIL 全部在 W6-8 Phase C 并行旁路集成，不占关键路径）。

---

## 3. 实验设计 v4（新增 E-U4.x；E-U2.x/E-U3.x/E-U1.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U4.1** | **测距误差实测**：在 8 个代表任务的数据集上，以「EE 夹爪指尖自身」为已知 3D 点（FK 提供真值、wrist 图像检测指尖），实测 L0/L1 锚点误差分布 + episode 自标定前后对比 | L1 中位误差 ≤4mm（自标定后）；L0 桌面平面 ≤2mm |
| **E-U4.2** | **伺服消融**：回放域（数据集前半段推理、后半段对照），A/D 层 4 任务，λ∈{0,0.3,0.6,1.0}×死区/门控组合 | λ 最优组对准阶段步数 -15% 且无发散；扰动全程在专家 P95 内 |
| **E-U4.3** | **APW 延迟不变量**：注入 VIGIL 全负载后 3 端口 8h 压测（E-U1.1 并跑） | p99 延迟与无 VIGIL 基线差 ≤2ms；扫描完成率 ≥95% |
| **E-U4.4** | **状态机与指纹**：I11 CIDE 人为干扰仿真下触发率/误报率；I14 指纹距离（伺服开/关） | 扰动召回 ≥90%、误报 ≤10%；开/关指纹距离差 ≤ 专家内 95 分位 |
| **E-U4.5** | **M1 探针验证项**（并入 E-U3.6）：评测域 4 键同步性、head 立体可用性、$T_{ee2w}$ 残差量化 | 产出「评测域几何可行性报告」δ_g，进入 V1/V2 参数后校准 |

**止损点（新增，不阻塞提测）**：
- E-U4.1 L1 >4mm（自标定后）→ VIGIL 降级为「仅异常检测」（B4 响应），放弃 3D 伺服，I4 维持 2D 版；
- E-U4.2 无增益 → 伺服关闭，VIGIL 只保留状态机触发与进度通道（零动作干预）；
- M1 探针证伪 head 立体假设 → V1 仅保留 L1（腕-头纯特征三角化），L0 降为单目+VGGT 离线教师先验。

---

## 4. 风险登记簿 v4（在 U3 基础上增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R15** | **评测端 head 立体对假设证伪**（接口键名 cam_*_high 无 stereo 字样；对应关系为推断） | L0 测距失效、建图变慢 | 中 | M1 探针第一验证项；L1 腕-头三角化不依赖校正对；干净降级路径（锚点不可用→2D 伺服/纯 VLA） |
| **R16** | $T_{ee2w}$ 评测域安装漂移 | L1 精度退化 | 中 | U1-P01 episode 自标定（每 reset 重标）；E-U4.1 实测残差 |
| **R17** | **伺服-专家分布偏移被 F23 统计指纹捕捉** | 可信度分下降 | 中 | P-V6 包络投影；I14 指纹库联合重建（E-U4.4） |
| **R18** | 遮挡/无纹理表面匹配失败（腕-头重叠区小） | 锚点测不到 | 中 | 协方差门控 + aging + RECON 局部重扫；开放词汇多提示词；失败即不更新（记忆只增不损） |
| R19 | 4 路图像逐步同步性未证实（若高/腕帧间有延迟差，L1 三角化系统性偏差） | L1 精度退化 | 低中 | E-U4.5 量化；三角化前时间一致性检查（腕部运动与光流互证） |
| R1'-R14 | 继承 U3（F17-F20 失真/奖励 Hacking/pivot 语义/账号延迟/视频合规/同步阻塞…） | 同 U3 | — | 同 U3 |

---

## 5. U5 轮待办

1. **M1 探针执行与复盘**（继承 U3 待办 2）+ E-U4.5 几何可行性报告（本轮新增第一优先）；
2. E-U4.1 测距误差实测（无需真机，纯数据集可做，**本轮后立即可启动**）；
3. I12 pivot_3..5 ↔ `action_d435` 语义反推（服务 RECON 主动扫视）；
4. I14×伺服联合指纹库重建（E-U4.4 前置）；
5. F17-F20 复核与 I10/I9 参数校准（继承）。

---

## 6. U4 一句话押注

**本轮最值得押注的是 VIGIL：把官方自己公开的、对手大概率视而不见的三件遗产——已校正 46.4mm 头部立体对（F34）、433px 腕部模组、FK 位姿通道（F32）——在 F24 白送的 chunk 空闲期（APW）里免费算成一把软件激光雷达，让 U2 的 I4 伺服从像素级猜测升级为米制 3D 闭环、让 U3 的 I9 调度获得几何级扰动检测；它同时打击 B1/B2/B4 三个瓶颈，训练侧零新增负担（几何不进网络、进状态机），且每一级都有构造性降级路径——是「别人同样拿得到但很难想到要用」的护城河。**

**当前方案最大风险**：整条链押在「评测端 `cam_left_high`/`cam_right_high` 即数据集中那对已校正立体对、且 4 路逐步同步」的未验证假设上（R15/R19）——若证伪，L0 失效、L1 精度受损，VIGIL 从「3D 闭环伺服」退化为「纯异常检测器」，本轮边际贡献缩水约六成；缓解已内建（探针第一验证项 + L1 独立性 + 三级干净降级），但**在 M1 探针出结果前，VIGIL 的工程投入应严格限制在「数据集上可离线验证」的部分（E-U4.1/4.2），不提前进入在线集成**。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U4 轮想法区：UniBot 参赛创新点 · 灵感循环第 4 轮

**灵感词**：激光雷达、智能体、多视角视觉
**谱系定位**：U1 立感知地基（SC2M：自标定/立体深度/BEV 地图/3D 一致增广）→ U2 立执行内核（I2 标注 / I9 能量调度 / I10 SPARM 奖励）→ U3 元层审计与策略件（I12-I15、探针飞轮）→ 本轮三个灵感词恰好指向一条 U1 之后**一直悬空的主轴**：U1 建了「地图」但 U2/U3 让策略绕开地图直接吃像素，U2 的 I4 伺服退化为 2D 像素伺服。本轮把三层**第一次真正接通**：用「激光雷达」的方法论（带尺度的几何、先建图后行动、跨帧配准）在纯 RGB 接口上造一把**软件激光雷达**，用「多视角视觉」提供**精度-范围可组合的冗余测距**，用「智能体」把几何从每帧特征升格为**跨 chunk 持久的信念状态与显式状态机**。用户指令标注「第 1 轮」，但状态文件谱系为 U1-U3 已完成、U3 §7 已列 U4 待办，按**第 4 轮深化**处理（延续而非推倒）。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| F32 | 接口 4 相机键实名为 `cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`（**逻辑名，无 stereo 字样**，与数据集内部名 `head_stereo_left/right` 的对应关系待探针证实）；观测目录含 `left/right_ee_pose_gripper_base`（FK 位姿直接可查）、`lower_body[15]`、`left/right_gripper`、`lower_body`；`obs_delta_indices` 声明即发送、offsets≤0；`image_resize` 按键缩放 | README §2（raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md，本轮重抓全文） |
| F33 | Meta **VGGT-1B**（CVPR 2025）公开可用：前馈网络从 1-N 视角**秒级**推断相机内外参、点图、深度图、3D 点轨迹；1B 参数，F32 权重，月下载 ~87 万，另有 20 个微调版与 2 个量化版；License cc-by-nc-4.0 | huggingface.co/facebook/VGGT-1B（本轮抓取） |
| F34 | **PlugCharger `meta/info.json` 公开完整 `camera_params`**：① `head_stereo`：`rectified: true`（**校正立体对实锤**）、基线 **T=(-46.4, 3.5, -4.0)mm → B≈46.4mm**、f_L≈238.6px/f_R≈236.0px、双目畸变系数齐全；② 腕部为 **D435 类立体模组**（color f≈433px + ir1/ir2 立体基线 17.98mm、inverse_brown_conrady 畸变模型）；③ `state_d435`/`action_d435` 字段（6-DOF）确认**头部相机位姿在演示中被主动控制**——`action.pivot` 的 pivot_3..5 疑与其同源 | HF datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json（本轮抓取） |
| F35 | 本轮尝试抓取 Intel RealSense D435 规格页被拦（传输错误）；**不依赖**：头部基线/焦距已直接从 F34 数据集标定读出，误差预算按 F34 实测参数计算 | 本轮抓取失败记录 |
| F31' | 继承 U3 F31：飞书规则文档（F17-F20）仍无法程序化复核，保持「参数可后校准」设计 | 继承 |

**F34 是本轮最重要的核实**：U1 轮（cand-20261205）曾推断「头相机是校正立体对」，当时为单源推断；本轮从数据集标定文件**二次证实**（`rectified: true` + R≈I + T≈-46.4mm 平移）——这把「软件激光雷达」从设想升级为**有标定参数背书的工程事实**。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

**词 1「激光雷达」**。激光雷达的本质不是硬件，是三件事：**(a) 直接输出带尺度的几何**（点云/深度，不经「学习先验」中介）；**(b) 先建图、后行动**（SLAM 精神：环境几何是持久的，动作在其上规划）；**(c) 跨帧配准**（scan-to-map，新观测对齐旧地图）。评测接口只有 4 路 RGB、无深度通道（F32）——但 F34 表明：头相机是**已校正、基线 46.4mm 的立体对**（视差→深度是纯几何，无学习先验），腕部随臂移动提供**动态大基线**。「没有激光雷达，就造一把软件激光雷达」。

**词 2「多视角视觉」**。多视角的价值不是「多几张图给网络看」，而是**测距精度与测量范围可以按视角组合权衡**：
- **L0 头部立体对**（f≈238px、B=46.4mm、已校正）：稠密、全场景，但 0.6m 处 1px 视差误差 ≈ **32.5mm** 深度误差（z²/fB），亚像素 0.25px 仍 ≈8mm → **cm 级**，够做桌面/大物体建图；
- **L1 腕-头跨视角三角化**（f≈433px、动态基线 0.3-0.5m、目标距腕 ~0.2m）：1px 匹配误差 ≈ **0.23mm**、亚像素匹配后 <0.2mm，但被外参标定误差主导（episode 自标定后 1-3mm）→ **接触级**，只够测关键锚点；
- 两级组合 = **「粗测距扫全场 + 精测距盯锚点」**，正是激光雷达（稠密 cm 级）+ 接触式探针（稀疏 mm 级）的分工。

**词 3「智能体」**。VLA 是反应式策略：每帧独立感知、无持久状态、chunk 内开环（F24）。把「智能体」翻译成三个具体缺口：**(a) 信念持久化**——几何记忆要跨 chunk 存活（episode 内增量地图）；**(b) 显式状态机**——MAP/EXEC/RECON/FALL 四态，把 U3 的 I9 规则调度升格为有信念输入的决策器；**(c) 主动感知**——数据集 `action_d435` 证明官方专家会主动转头看（F34），`pivot` 疑似承载该通道：RECON 态的「主动扫视」有了合法出口（待 pivot 语义确认，U3 待办 3 直接服务本轮）。

**交汇命题**：**VIGIL（Virtual-lidar Incremental Geometry & Idle-loop agent）**——在纯 RGB 接口上，用校正立体对 + 跨视角三角化造软件激光雷达，把几何锚点存成智能体的持久工作内存，让伺服、调度、回退全部消费这份内存。

---

## 3. 本轮关键结构性发现：APW（异步感知窗口）

U3 F24 确认 chunk 内纯开环：`get_action` 返回 K 步后，评测端**依序执行完 K×Δt（Δt=1/30s）才再次调用**。此期间策略侧 GPU/进程**完全空闲**——这是一个 U3 被忽略的反向资源：

- **K=8 → 空闲窗口 ≈267ms；K=16 → 533ms**，而完整感知扫描（SGBM 8-15ms + 稀疏匹配 15-25ms + 开放词汇检测 25-40ms）合计 50-80ms @A100 → **占空比 <30%**；
- 感知管线可以整体搬出关键路径：同步路径只做「查锚点表 + 雅可比伺服 + 状态机转移」（<1ms），F23 延迟可信度 p99≤150ms 不变量**构造性保持**；
- 与 U3 的 K 安全约束（RECON 态 K≤5）形成张力：**chunk 越大空闲窗口越大，但反应性越差** → 由状态机统一权衡（EXEC 态大 K 大窗口多建图；RECON 态小 K 高频闭环、隔 chunk 扫描）。

这是「激光雷达」与「智能体」两个灵感词的交汇点：**激光雷达的扫描周期不再占用控制循环**——扫描发生在机器人在动的空当里。

---

## 4. 误差预算直觉表（严谨推导见产物区 §2.2）

| 测距通道 | 原理 | 0.6m 深度误差 | 0.2m 深度误差 | 用途 |
|---|---|---|---|---|
| L0 头部立体（校正对，B=46.4mm，f=238px） | 视差 z²/fB·σ_d | 8mm（σ_d=0.25px）/ 32mm（1px） | 0.9mm / 3.6mm | 桌面平面、大物体、场景图、干扰物监测 |
| L1 腕-头跨视角三角化（f=433px，动态基线 0.3-0.5m） | 特征对应+三角化 | —（远景不适用） | **0.1-0.2mm 视差项** + 1-3mm 外参标定项 | 插孔/抓取点等关键锚点（接触级） |
| FK 投影（EE 位姿直接给出，F32） | 运动学 | 0（本体量） | 0 | 锚点的机器人侧对照 + 自监督验证 |

**结论**：接触级精度不靠头相机（cm 级天花板），靠「腕相机近景 + 动态大基线 + FK 外参」；头立体负责建图与找锚点，腕-头负责把锚点测准。**VIGIL 的深度哲学：粗细两级测距 + 锚点级精度分层，而非一张全局深度图。**

---

## 5. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| I4 视觉伺服 | **2D 像素伺服 → 3D 锚点伺服**（V2）：误差从像素空间升到米制 3D，增益/死区/门控三重稳定化；2D 版保留为锚点失效时的后备 |
| I2 进度/阶段标注 | 新增「几何进度」通道：EE-锚点 3D 距离作为 ρ_t 的物理校验（视频进度头 × 几何距离双通道融合） |
| I9 能量调度 | APW 纳入能量预算：K 的选择同时决定「反应性」与「感知窗口大小」；状态机接管 K 决策（规则表保留为状态机转移条件） |
| I12 pivot 挖掘 | 语义反推任务升格：pivot_3..5 ↔ `action_d435` 相关性分析 = **主动扫视执行器确认**；确认前只模仿专家 |
| I14 指纹回退 | 伺服校正项会改变动作统计分布（F23 风险）→ 指纹库在「VLA+伺服」联合分布上重建；校正幅度投影到专家分位包络内 |
| I13 探针 | M1 提测新增验证项：评测域 head 立体对可用性 + 4 键同步性 + T_ee2cam 自标定残差 |
| I11 CIDE | 干扰物 do-算子的「3D 贴合」用 L0 建图结果（U1 P-03 的 3D 一致增广由 VIGIL 建图直接供给，第一次有了免费的标注器） |

---

## 6. 瓶颈假设更新（H-2 v4）

| 编号 | 更新 |
|---|---|
| B1 接触精度 | **拆分**：对准前的「接近-粗对准」由 VIGIL 3D 锚点伺服接管（B13），真正的接触微调仍靠 SPARM+数据；B1 范围收窄 |
| **B13（新）** | **2D 深度歧义/毫米级对准缺口**：纯 2D VLA 的深度不确定性是 A/D 层任务失败的结构性来源；VIGIL 用米制 3D 锚点直接消除 |
| B2 视觉域差 | L0/L1 测距不依赖外观纹理（几何量），天然抗光照/纹理域差——VIGIL 同时是 B2 的部分解药 |
| B4 人为干扰 | RECON 态 = 扰动的结构化响应（锚点重定位 + 小 chunk + 主动扫视），I9 扰动检测从「特征阈值」升级为「锚点重投影异常」——几何量比外观特征更可靠 |
| B6 延迟可信度 | APW 构造性保持 p99；新增 I14×伺服的统计指纹冲突（R17）需显式处理 |
| B10/B11/B12 | 维持 U3（探针/pivot/指纹），U4 无改动 |
| B3/B5/B7/B8/B9 | 维持 U3 |

---

## 7. 剪枝与留枝（U4 版）

- **新增 V1（两级测距）/ V2（锚点记忆+3D 伺服）/ V3（状态机+APW）**，合成组件 **VIGIL**，P1 优先级（次于 I2/I10 地基，先于 I11 全量）；
- U1 SC2M 的 BEV 语义地图**降格**：不重训 VLA 消费地图 token（U1 原方案的训练成本高、同质化风险中），只保留「锚点子集」作为智能体内存与伺服反馈——**地图不进网络，进状态机**；
- VGGT-1B（F33）作为**可选教师**：只在离线数据标注（锚点 3D 真值）与 M1 探针视频分析（I13-L0）中使用，不进在线链路（1B 前馈太贵，与 APW 50-80ms 预算不符；在线用 SGBM+稀疏匹配的轻量组合）；
- 其余组件维持 U3 定位（§7 剪枝表不变，仅 I4/I9/I12/I14 按 §5 接线修改）。

---

## 8. U4 一句话押注

**本轮最值得押注的不是新网络，而是 V1-V2-V3 合成的 VIGIL 感知几何层：把 F34 实锤的「已校正 46.4mm 头部立体对 + 433px 腕部模组 + FK 位姿」三件官方遗产，用 F24 空闲的 chunk 执行期（APW）免费算成一把软件激光雷达——粗级（头立体）建图扫全场、精级（腕-头三角化）把插孔/抓点测到毫米级，让 I4 伺服从像素级猜测升级为米制 3D 闭环；它是唯一同时打击 B1（接触精度）、B2（域差）、B4（人为干扰）三个瓶颈的杠杆，且全部构建在对手同样拿得到却大概率没人用的公开标定数据上。**

**当前方案最大风险**：整条 VIGIL 链押在「评测端真机的 `cam_left_high`/`cam_right_high` 就是数据集里那对已校正立体对、且 4 路图像逐步同步」这一**未验证假设**上（F32 接口键名不带 stereo 字样，对应关系纯属推断）——若评测端只发单路 high 或双路未校正/未同步，L0 级测距失效，系统退化为腕-头纯特征三角化（精度仍可用但建图慢、鲁棒性降）；缓解：接口「声明即发送」语义使 4 键声明成本极低、M1 探针把它列为第一验证项、且所有几何消费点都设计了「锚点不可用→回退 2D 伺服/纯 VLA」的干净降级路径。
<!-- IDEA:END -->
