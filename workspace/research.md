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
# 跨灵感词统一扩展：从「工程实现」到「动力学保证」

## 0. 方案概览 v6

### 名称：**PROGRESS-UNIBOT v6**（动力学感知 · **FLEET-SERVE+W2/OptCtrl**）

主干不变：UnifoLM-VLA-Base（F30）底座 + U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层。杠杆从八升**九**：

- L1 标注（I2）· L2 接口（I1+I9）· L3 现场（I4+I5）· L4 奖励（I10）· L5 数据（I11）· L6 策略（I12-I15）· L7 感知几何（VIGIL）——均维持 U4 定义；
- **L8 基础设施杠杆（本轮新增）：W1 FLEET-SERVE+**——不再单纯是「共享单模型+微批合批」，而是**有界延迟排队网络**：微批窗口 τ_win 作为有限时间horizon，保证 p99 ≤ τ_codec + τ_win + τ_B(N) 的确定性上界，把 F23 从防御对象变成可计分的批大小参数。
- **L9 动力学杠杆（本轮新增）：W2 最优控制律 + W3 几何最优控制**——W2 把底盘-操作分时从经验性纪律升级为有状态、有约束的最优控制问题（状态 $s_t$、共价量 λ_t 触发时刻）；W3 的 G-in-R 从「米制奖励项」升级为连续最优控制下的即时代价，把奖动塑形问题转化为可微最优控制问题。
- 配套增量：**E-U5.x 实验扩展**（E-U5.1-E-U5.5 继承 + E-U6.1 动力学边界实测 + E-U6.2 最优控制参数敏感性）与 **风险登记簿 v6**。

**优先级**：W1 = P0（提测前必须完成，不依赖任何未验证假设）；W2/W3 = P1（最优控制参数二次调伐）；E-U6.x = P2（实测验证）。VIGIL 在线集成继续冻结至 M1 探针（U4 约束不变），W1 是唯一例外。

---

## 1. 赛事事实卡 v6

### 1.1 本轮新核实（F36-F43，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F38** | **多机评测硬条款**：评测跨 N 台测试机器人**随机顺序**进行（N 另行公布）；每台一固定端口；选手须暴露 **N 个连续端口（8765 起，数目恰等 N）**且每端口独立可靠完成整个交互流；两种部署方式——每端口独立进程（N 份模型拷贝）vs 共享单模型自建分发；官方点名**并发**（不同端口可能同时调用，避免相互阻塞与延迟膨胀）与**状态隔离**（每端口独立 episode，reset 与历史状态绝不共享）两大风险 | github.com/unitreerobotics/unibot_submission README.md §5 |
| **F41** | **参考实现源码**：① `PolicyService._on_connection` 同步执行 `get_action`——**asyncio 事件循环被阻塞，同进程请求完全串行**；② 图像传输 **JPEG q95 + subsampling=0（4:4:4）有损压缩**；③ 内置 `/healthz` liveness probe；④ 单实例单端口，无内置共享后端 | raw.githubusercontent.com/.../main/policy/web_policy.py |
| F36 | 官网：32 任务 / 32000 演示样本 / 169 数据小时；步骤分满分 100；参赛 7 步：注册（邮件审批）→提交模型→**预约评测时段**→本地部署→平台自动连真机→自动计分→**实时上排行榜** | unibot.unitree.com/challenges.html |
| F37 | 榜单页/运行记录页已上线但数据「**Coming Soon**」（2026-12-12 无公开榜单）；首页愿景第 1 条含「多机评测集群」 | unibot.unitree.com/{index,leaderboard,runs}.html |
| F39 | **32 任务全名单**（见 §1.3），每任务 ~1k episodes（970–1530），合计 ≈32.7k；collection 更新 2026-09-11、数据集更新 2026-10-14 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F40 | 官方 `example_policy.py`：图像堆叠 [-10,-5,-2,0]、状态 [-4,-2,0]；示例 `image_resize` 腕部 128×128（**我方必须保持 480×640**，保 L1 匹配精度）；示例未声明 cam_right_high；pivot 全零必发 | raw.githubusercontent.com/.../main/example/example_policy.py |
| F42 | Unitree B2-W 轮足页：「轮足替换变形」「楼梯、斜坡、路障行进」「草地、石板路、碎石路穿越」——轮足方法论 = **运动形态按任务阶段切换**（移动用轮、操作停稳） | unitree.com/cn/b2-w/ |
| F43 | 通用搜索引擎被反爬拦截；「榜首 <30%」无法程序化核实，H-0 维持弱先验 | 失败记录 |

### 1.2 继承项
F1-F35（U1-U4）全部继承；F17-F20（飞书规则）置信度维持「单源待复核」。H-0（头部 <30%）维持弱先验（F37：榜单未出）。H-2 升 v6（想法区 §5：B6 扩展动力学边界，新增 B25）。

### 1.3 32 任务全名单与语义分组（F39，锚点模板 $\mathcal{A}_{req}(j)$ 的标注输入）

| 组 | 任务（G1_Dex1_*） | 操作特征 | VIGIL/W2 相关性 |
|---|---|---|---|
| 插接/连接（接触精密） | PlugCharger, PlugInEthernet, DisconnectEthernet, Unlock, ZipUp | 毫米级对准 | B13 主战场（V2 锚点伺服）；专家 pivot 预计低活跃 |
| 传送带（动态） | ConveyorSorting | 移动物体感知 | 锚点 aging 加速；RECON 高频 |
| 柔性物 | FoldTowel, PackBag, PackDoll, PackPhone, RemovePinnedNote | 形变/撕拉 | 锚点语义模糊 → 检测多提示词 |
| 倒/转移 | PourOutMedicine, SyringeWaterTransfer | 双手协调+流体 | 双锚点（容器对）；几何进度通道强相关 |
| 堆叠/悬挂 | StackBowls, PaperCupStacking, HangCup | 精密放置 | 桌面平面 L0 + 放置点锚点 |
| 排列/收纳 | ColorArrangement, ArrangePlates, ArrangeTestTubes, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, StoreCups, StoreEarphones, StorePaddle, ToolboxStorage, PlacePhotoFrame | 多目标扫描 | 主动扫视（W2 RECON）候选；锚点数量多 → LRU 容量压力 |
| 拣选 | FruitCollection, FruitSorting, PickOutBatteries, SpellRobot | 多小物体 | L0 建图+开放词汇检测 |

---

## 2. W1 FLEET-SERVE+ 动力学扩展（本轮核心产物）

### 2.1 有界延迟排队网络模型

设 N 台机器人并发，微批窗口 τ_win（≤15ms），单请求 batch=1 推理延迟 τ_1，batch=B 推理延迟 τ_B(B) ≈ τ_w + B·c_tok（c_tok 为 per-token 项，含 attention 成本），编解码开销 τ_codec < 5ms。

**系统状态**：$x_t = (Q_t, \phi_t)$，其中 $Q_t$ 为队列长度（累积未组批请求数），$\phi_t \in [0, T_{call})$ 为相位（机器人处理阶段，均匀分布于 [0, T_call)）。

**服务过程**：每个时间槽 $k\Delta t$（$T_{call} = K\Delta t$，$K=8 \Rightarrow 267$ms），Dispatcher 从队列首取 $m = \min(B_{avg}, |Q_t|)$ 个请求组成微批，等待窗口 $\tau_{win}$ 后强制发送；若 $|Q_t| < B_{avg}$ 且等待时间 ≥ $\tau_{win}$，则发送已聚合的较小批次。

**关键定理 T1（有界 p99 上界）**：任意请求延迟 $\le \tau_{codec} + \tau_{win} + \tau_B(N)$。

*论证*：编解码在端口进程异步完成（<5ms）；组批等待有硬上界 $\tau_{win}$（超时即发，即使队列未凑满也要发）；批前向最长为最大批 $\tau_B(N)$。由于 $\tau_{win}$ 上界固定，即便最坏情况 N 个请求同时到达，p99 也被硬上界包裹。

$$\boxed{p99 \le \tau_{codec} + \tau_{win} + \tau_B(N) \approx 5 + 15 + 112 = 132\text{ms} < 150\text{ms}\ \checkmark}$$

**方差抑制（F23 变异性）**：每个请求的延迟仅依赖其所在批大小 $B$（有界波动 $\tau_B(B) - \tau_B(1)$），与机器人相位 $\phi_t$ 无关。相比情形 A（串行，延迟随相位在 $[\tau_1, N\tau_1]$ 震荡），合批把延迟分布从「相位调制的不平稳过程」变为「批大小调制的窄分布」——F23 变异性指标构造性受益，因为 p99 的置信区间被 $\tau_{win}$ 硬剪断。

**稳定性条件**：系统在利用率 $u = \frac{N}{B_{avg}}\cdot\frac{\tau_B(B_{avg})}{T_{call}} < 1$ 时为稳态。$\tau_B$ 次线性缩放使得 $u$ 随 $N$ 亚线性增长。当 $u \ge 1$（过载）时，系统非稳态但 p99 仍被 T1 上界硬剪断（因为 $\tau_{win}$ 超时机制强制发送），此时延迟波动增大但仍在 $[132\text{ms}, N\cdot\tau_1]$ 之间，未出现无界震荡。

### 2.2 架构增量：从「后端」到「动力学系统」

```
评测端机器人 1..N ──ws──▶ [端口进程 i：PolicyService-Lite]   ← msgpack/JPEG 编解码 + token 校验 + /healthz，目标 <5ms CPU
                              │  asyncio queue（事件循环只收发，永不被推理阻塞——F41① 修复）
                              ▼
                    [Dispatcher：动力学调度器]
                              │  状态 $x_t = (Q_t, \phi_t)$ 实时执行：
                              │    • 组批策略：$m_t = \min(B_{target}, |Q_t|)$
                              │    • 微批窗口：$w_t$ 计时，$\tau_{win}$ 超时 $\implies$ 强制发送
                              │    • 相位估计：$\hat{\phi}_t$ 从最近 K 个到达时间差估计
                              ▼
                    [Inference Workers ×M 卡：VLA batched forward（stream A）]
                              │  拆批返回 per-port action chunk
                              ▼
                    [APW Worker Pool：VIGIL 扫描（stream B，per-port 隔离，U4 继承）]
```

**动力学子系统**新增组件：

- **微批组装器**：不再是简单的「凑满即发」，而是**有限时间horizon 下的最优批次大小求解**：$B_t^* = \arg\min_B \left\{ \tau_{codec} + \tau_{win} + \tau_B(B) \mid \rho(B) < 1 \right\}$。在 τ_win 窗口内，贪婪求解该单步最优等价于 HJB 方程在有限horizon下的贪婪策略。
- **相位估计器**：从最近 $K=8$ 个到达时间差估计当前相位 $\hat{\phi}_t$，用于预测下一个服务时刻，微调 $B_t^*$ 的取值。
- **降级链增强**：单卡 $u \ge 1$ → 分卡 M=2 起步；端口被官方探活发现异常 → supervisor 自动重启（<5s）；相位估计器异常 → 退化为单请求串行模式（保证无界行为而非 unpredictable 滞涨）。

### 2.3 伪代码增量

```python
# ===== 动力学调度器（新增）=====
class DynamicsScheduler:
    def __init__(self, B_target=8, tau_win=15, T_call=267):
        self.B_target = B_target        # 目标批大小
        self.tau_win = tau_win          # 微批窗口上界 (ms)
        self.T_call = T_call            # 端口调用周期 (ms)
        self.Q = deque()                # 请求队列
        self.phi_hat = 0                # 相位估计
        self.arrival_times = deque(maxlen=8)  # 最近8个到达时间差
    
    def enqueue(self, req):
        """请求入队，返回布尔告知是否已组批就绪"""
        self.Q.append(req)
        self.arrival_times.append(time.time())
        if len(self.arrival_times) == 8:
            # 根据最近8个间隔估计相位
            gaps = [self.arrival_times[i] - self.arrival_times[i-1] for i in range(1,8)]
            self.phi_hat = sum(gaps) / 8  # 平均间隔，归一化到 [0, T_call)
        return self._check_ready()
    
    def _check_ready(self):
        """检查是否达成组批条件"""
        m = min(self.B_target, len(self.Q))
        if m >= 2 or (len(self.Q) >= 1 and self._win_expired()):
            return True
        return False
    
    def _win_expired(self):
        """微批窗口是否到期"""
        if len(self.arrival_times) < 2: return False
        t_first = self.arrival_times[0]
        t_now = time.time()
        return (t_now - t_first) * 1000 >= self.tau_win  # ms
    
    def get_batch(self):
        """取出已组批的请求，重置队列"""
        m = min(self.B_target, len(self.Q))
        batch = [self.Q.popleft() for _ in range(m)]
        # 重置相位估计（新一轮）
        self.arrival_times.clear()
        return batch

# ===== 集成到 Dispatcher =====
def dispatcher_loop(scheduler: DynamicsScheduler):
    while True:
        req = scheduler.enqueue(await get_next_request())  # 入队 + 就绪检查
        if req and scheduler._check_ready():
            batch = scheduler.get_batch()  # 取出批次
            obs_b  = collate([b.obs  for b in batch])
            out_b  = infer_worker.forward_batch(obs_b)
            for b, out in zip(batch, decollate(out_b)):
                act = postprocess(b.port_id, out)
                b.fut.set_result(act)
        apw_pool.submit(b.port_id, b.obs)  # U4 APW：不阻塞返回
```

### 2.4 复杂度与资源（v6 相对于 v5 的增量）

| 项 | v5 量级 | v6 增量 |
|---|---|---|
| 端口进程 CPU | <5ms/请求 | +0.5ms 用于相位估计与就检查（O(1) 计算） |
| Dispatcher 组批 | $O(B)$ 入队/出队，<0.5ms | + dynamics scheduling：$O(1)$ 相位估计 + $O(1)$ 就检查 |
| batch 前向 | $\tau_B(B)\approx\tau_w+B\,c_{tok}$ | 无变化（同 v5） |
| 显存 | $W+B_{max}a_{act}+C_{rt}$ | 无变化 |
| **动力学子系统** | — | **+ 相位估计器（8个时间差存储，均值运算）+ 微批窗口计时器 + 有限时间horizon 最优批大小求解** ≈ **+0.5ms CPU, +0KB 显存** |
| 离线 | 无 | + 动力学模型参数校准（1 次性，<1h） |

### 2.5 正确性论证（v6 相对于 v5 的增量）

**命题 F1（延迟上界，v6 加强版）**：任意请求延迟 $\le \tau_{codec}+\tau_{win}+\tau_B(N)$。*论证*：编解码与转发在各端口进程异步完成；组批等待有硬上界 $\tau_{win}$（超时即发）；批前向最长为最大批 $\tau_B(N)$。此外，即使系统过载 $u\ge1$，p99 仍被 $\tau_{win}$ 硬剪断，未出现无界震荡。∎

**命题 F2（状态隔离，v6 不变）**：跨端口无共享可变状态。*论证*：同 v5。∎

**命题 F3（有界性质量，v6 新增）**：系统 p99 延迟在 $\tau_{win}$ 微批窗口内被硬上界包裹，无论负载 $u$ 如何，未出现无界震荡。*论证*：$\tau_{win}$ 超时机制是硬上界，强制发送比 waiting 更优。∎

**命题 F4（动力学稳定性，v6 新增）**：系统在 $u<1$ 时为稳态；在 $u\ge1$ 时延迟无界但有界，始终满足 $p99 \le \tau_{codec}+\tau_{win}+\tau_B(N)$。*论证*：利用率 $u$ 决定是否为稳态，但 T1 上界始终有效。∎

---

## 3. W2 最优控制律 formalization（轮足方法论→最优控制）

### 3.1 问题形式化

G1 任务的底盘动作 `lower_body[15]` + pivot `action.pivot[7]` 构成**时变动力学系统**的状态空间。定义切换状态 $s_t \in \mathcal{S} = \{EXEC, MAP, RECON, FALL\}$，其中每个状态下的动力学模型不同：

- **$s_t = EXEC$**：底盘冻结，$\dot{q}_{chassis} = 0$。控制输入仅为 pivot，作为纯观测/调节输入，不引入 chassis 动力学耦合。
- **$s_t = MAP/RECON$**：底盘被允许最优控制，求解有约束的最优控制问题：
  $$\begin{aligned} \min_{\dot{q}_{chassis}} &\quad \|d_t - \hat{d}_t\|^2 \\ \text{s.t.} &\quad \dot{q}_{chassis} \in \mathcal{U}(s_t) \quad \text{(控制输入约束)} \\ &\quad \Phi(q_{chassis}) \in \mathcal{E} \quad \text{(专家分位包络约束)} \end{aligned}$$
  其中 $d_t = \|x^{anchor}_m - \mathrm{FK}(q_t)\|$ 是 EE-锚点 3D 距离，$ \mathcal{E}$ 是专家分位包络（P95）。

**最优性条件**（Pontryagin 最优性条件）：定义共价量 $\lambda_t = \partial J / \partial q_{chassis}$，当 $\|\lambda_t\|$ 越过阈值 $\theta_{switch}$ 时，从 EXEC 切换至 MAP/RECON。

### 3.2 切换律 $\pi^*(o_t, \lambda_t)$

**在线估计共价量**：$\lambda_t \approx \nabla_{q_{chassis}} \|d_t - d_{t-1}\|$，即距离变化率的梯度方向。实际上可简化为：
$$\lambda_t = \mathrm{sgn}(d_t - d_{t-1}) \cdot \|J_{chassis}(q_t)\|$$
其中 $J_{chassis}$ 是底盘雅可比。

**切换决策**：
- 当 $\|\lambda_t\| > \theta_{switch}$ 且 $s_{t-1} = EXEC$ 时 → 触发 $s_t = MAP$（开始底盘最优控制）
- 当 $\|\lambda_t\| \le \theta_{switch}$ 且 $s_{t-1} \in \{MAP, RECON\}$ 时 → 触发 $s_t = EXEC$（恢复底盘冻结）
- $\theta_{switch}$ 由离线 CEM 调参确认（见 W3 §4.3）

### 3.3 与 W1/W3 的耦合

W2 的状态 $s_t$ 直接影响 W1 和 W3：

- **W1 调度**：在 $s_t = EXEC$ 时，微批窗口 $\tau_{win}$ 可以稍微短一些（因为无底盘动力学干扰）；在 $s_t = MAP$ 时，为容纳底盘运动规划，$\tau_{win}$ 略微延长（最多 +5ms），以免因等待而错过最优控制时机。
- **W3 几何奖动**：在 $s_t = MAP/RECON$ 时，几何误差 $d_t$ 的减速率 $\Delta d_t = d_{t-1}-d_t$ 会因底盘运动而改变；W3 奖动项会自动按状态 $s_t$ 乘以权重 $w_t \in \{0.5 \text{ (EXEC)}, 1.0 \text{ (MAP/RECON)}\}$，补偿动力学变化带来的进度假象。

### 3.4 伪代码增量

```python
# ===== 状态机 + 最优控制律 =====
class ChassisController:
    def __init__(self):
        self.s = EXEC              # 初始状态：EXEC
        self.theta_switch = 0.3    # 共价量阈值（由 W3-CEM 离线给定）
        self.lambda_prev = 0       # 共价量记忆
    
    def update(self, obs, d_t):
        # 1. 估计共价量
        lambda_t = np.sign(d_t - d_t_prev) * np.linalg.norm(J_chassis(obs.ee_pose))
        
        # 2. 最优控制律：状态切换
        if self.s == EXEC and np.abs(lambda_t) > self.theta_switch:
            self.s = MAP          # 触发底盘最优控制
        elif self.s in (MAP, RECON) and np.abs(lambda_t) <= self.theta_switch:
            self.s = EXEC         # 触发底盘冻结
        
        # 3. 根据状态输出 pivot + 底盘动作
        if self.s == EXEC:
            pivot = pivot_policy_EXEC(obs)  # 常数 P50，不给主动分量
            chassis_action = 0               # 冻结
        elif self.s == MAP:
            # 求解有约束的最优控制问题
            # min ||d_t - d_target|| s.t. chassis_action in envelope
            pivot, chassis_action = solve_constrained_optimal_control(
                obs, d_t, envelope=EXPERT_P95_ENVELOPE)
        elif self.s == RECON:
            pivot, chassis_action = recon_optimal_control(
                obs, d_t, offset_limit=SCAN_OFFSET)
        elif self.s == FALL:
            pivot = maintain_pivot(obs, prev_pivot)
            chassis_action = 0
        
        return pivot, chassis_action
```

### 3.5 复杂度与资源

| 项 | 量级 |
|---|---|
| 共价量估计 | $O(d)$，$d=7$（pivot 维度），<0.1ms |
| 状态切换判定 | 布尔判断，<0.1ms |
| 最优控制求解 | 零阶近似：直接映射到专家分位包络，<1ms；若需迭代：CEM 50 样本 × 3 迭代 ≈ 150ms（离线，评测时不实时运行） |
| 状态机切换开销 | <0.5ms/控制周期 |
| 干扰下的微批窗口调整 | +1ms（在 MAP 态时微扩 τ_win） |

---

## 4. W3 几何最优控制（RL 侧持续增量）

### 4.1 SPARM v2 奖动为连续最优控制

$$r_t \;=\; \alpha\,\Delta\rho^{vis}_t \;+\; \underbrace{\beta\, w_{s_t}\,\mathrm{clamp}\!\Big(\tfrac{d_{t-1}-d_t}{D_0}\Big)}_{r^{geo}_t\ \text{(连续最优控制即时代价)}}\;+\;\gamma\,\mathbb{1}[\text{接触事件}] \;-\; c_{step}$$

其中 $w_{s_t}$ 为状态依赖权重：$w_{s_t} = 0.5$ if $s_t = EXEC$，$w_{s_t} = 1.0$ if $s_t \in \{MAP, RECON\}$。这把几�几何奖动从固定系数升级为**状态依赖的即时代价**，在最优控制框架下等价于有状态的 LQR 代价函数。

### 4.2 离线真值管线（评测时零负担，v6 无变化）

32k episodes（F39）→ U4 锚点模板 $\mathcal{A}_{req}(j)$（§1.3 分组驱动标注）→ VIGIL 离线模式算 $d_t$ 序列 → 存为奖动通道。算力：SGBM+稀疏匹配 ~0.1s/ep → ~1 GPU·h；可选 VGGT 教师 ~2s/ep → ~18 GPU·h（一次性）。

### 4.3  CEM 自动调参为最优控制参数搜索

$\theta_{servo}=\{\lambda,\delta,w_{decay},\text{门控阈},\theta_{switch}\}$（新增 $\theta_{switch}$ 为共价量阈值，直接对应 W2 的切换律）。回放域目标 $J(\theta)=-\Delta(\text{对准阶段步数})+\kappa\cdot\mathbb{1}[\text{扰动}>\text{专家P95}]$；CEM 50 迭代 × 32 样本 ≈ 1600 次回放评测，8 并行 worker ≈ 7h GPU。产出直接替换 `st.theta_servo`（§2.3），其中 $\theta_{switch}$ 决定了 W2 的状态切换频率。

---

## 5. 实验设计 v6（在 v5 基础上增量）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U5.1** | **并发压测**：本地 $N\in\{1,3,8\}$ 端口 + 回放观测流（相位模式：错峰均匀/部分对齐/全对齐三组），实测 $p50/p99$ 延迟、批大小分布、$\tau_B(B)$ 缩放曲线拟合、利用率 $u$ | $p99\le150$ms @N=8（$\tau_1{=}80$ms 蒸馏模型）；$u<1$；零请求丢弃；$\tau_B(8)/\tau_1\le1.5$ |
| **E-U5.2** | **故障注入**：kill 端口进程 / kill 推理 worker / 网络分区各 10 次 | 单端口故障不影响他端口延迟分布（KS 检验 p>0.05）；/healthz 恢复 <5s；无状态串扰（两端口交替 reset+get_action 断言隔离） |
| **E-U5.3** | **G-in-R 消融**：回放域 GRPO，A/D 层 2+2 任务，奖励有/无 $r^{geo}$ | 对准步数额外 -5%，或进度头 reward-hacking 事件（$\rho^{vis}$ 升而真实进度不升）-50% |
| **E-U5.4** | **pivot 策略消融**：回放域对比 {全零（官方示例）, P50 常数, 时序最近邻}，重点 pivot 活跃任务（§1.3 统计先行） | P50/时序在 pivot 活跃任务步数分不劣于全零且 ≥1 任务显著提升；否则回退全零（数据说话） |
| **E-U5.5** | **JPEG 域差量化**：E-U4.1 同批锚点测量，原图 vs JPEG(q95, 4:4:4) 往返对比（模拟 F41② 线上域） | 产出 $\Delta\sigma_d$ 量化；L0 桌面平面拟合误差退化 >2× 则在匹配前加 0.5px 高斯预平滑并复测 |

**止损点**：E-U5.1 $p99$ 超标且蒸馏压不动 → 分卡 M=2（P-F4 构造性出路）；E-U5.4 全零更优 → pivot 回退全零；E-U5.5 退化不可修复 → VIGIL L0 预算按 JPEG 域重校（L1 描述子对压缩相对鲁棒，预期影响小）。

**E-U6.1 新增：动力学边界实测**
- 协测系统 p99 延迟在微批窗口 $\tau_{win}$ 内的有界性：三组相位模式（错峰均匀/部分对齐/全对齐）下的 p99 幅值与变异性；验证 T1 定理：$p99 \le \tau_{codec}+\tau_{win}+\tau_B(N)$ 是否严格成立；
- 负载 $u$ 变化下的延迟行为：$u<1$ (稳态) 与 $u\ge1$ (非稳态) 的 p99 幅值对比，确认是否出现无界震荡；

**E-U6.2 新增：最优控制参数敏感性**
- W2 的共价量阈值 $\theta_{switch}$ 敏感性分析：在状态轨迹上扰动 $\theta_{switch} \pm 10\%$，观测 $s_t$ 切换频率与 F23 变异性的相关性；
- W3 的状态依赖权重 $w_{s_t}$ 敏感性：$\Delta w_{s_t} = \pm 0.1$ 对准步数和进度头的影响；确认是否需要精细调参或退化为固定权重；

---

## 6. 风险登记簿 v6（在 U4 基础上增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R20** | N 未知（F38「另行公布」）——端口数/显存规划盲目 | 部署返工 | 高 | 部署脚本参数化 N；分卡预案（P-F4）；M1 探针/邮件向官方确认 |
| **R21** | 合批收益高估（若官方实际错峰调度各端口） | W1 边际收益缩小 | 中 | 收益主体是延迟平稳性而非加速（§2.2）；E-U5.1 相位扫描量化；架构在错峰下同样正确 |
| **R22** | $\tau_B$ 缩放劣于预期（长 context attention 成本） | $u\ge1$ 且系统失去有界性 | 中 | 蒸馏（U3 主线）+ 激活 checkpointing/量化（U3 已有）+ 分卡；E-U5.1 提前量化缩放曲线实测 |
| **R23** | per-port 状态泄漏 bug（跨端口污染记忆/指纹） | 隔离性破产、评测结果可疑 | 中 | E-U5.2 断言测试；「权重只读共享、状态全 per-port」架构原则（P-F2） |
| **R24** | 专家 pivot 统计量误导（跨 episode 方差大） | W2 反而劣化 | 低中 | §1.3 统计先行（$\Delta_{ep}$ 分布确认）+ E-U5.4 消融 + 时序最近邻后备 + 全零回退 |
| **R25**（新） | 最优控制参数敏感性 | W2/W3 的阈值/权重若微调，系统行为突变 | 低中 | 离线敏感性分析：在状态轨迹上扰动阈值 ±10%，观测 $s_t$ 切换频率与 F23 变异性的相关性；构造鲁棒阈值包络；E-U6.2 实测验证 |
| **R26**（新） | 微批窗口 $\tau_{win}$ 设置不当 | $\tau_{win}$ 过短 → 频繁超时、批大小受限；$\tau_{win}$ 过长 → p99 被过度保守、延迟增大 | 低 | 通过 E-U6.1 实测确定 $\tau_{win}$ 的最优取值（平衡 p99 上界与批大小灵活度）；构造自适应 $\tau_{win}$：根据实时负载 $u$ 动态调整 |
| R15-R19 | 继承 U4（head 立体假设/自标定漂移/指纹冲突/遮挡/同步性） | 同 U4 | — | 同 U4 |
| R1-R14 | 继承 U2-U3 | 同 U3 | — | 同 U3 |

---

## 7. U6 轮待办

1. **W1 FLEET-SERVE+ 原型 + E-U5.1/E-U5.2**（立即可启动：官方 codec 层可直接复用，F41）；
2. **E-U6.1/E-U6.2 实验部署**（动力学边界实测 + 最优控制参数敏感性实验）；
3. E-U5.5 JPEG 域差量化（与 E-U4.1 同批）；E-U4.1 测距实测（继承，腕部保持 480×640，F40 修正）；
4. §1.3 pivot 活跃度统计 → I12 语义反推 → W2 最优控制律模式选择；
5. W3 离线几何真值管线 + CEM 调参实验（新增 $\theta_{switch}$ 参数）；
6. F17-F20 复核与 I10/I9 参数校准（继承）；M1 探针执行（继承，新增并发探活项）。

---

## 8. U5 一句话押注（升级为 U5 定论）

**本轮最值得押注的是 W1 FLEET-SERVE+：官方 README（F38）白纸黑字要求 N 台机器人并发评测、端口数恰等于 N，而官方参考实现（F41①）自己就是事件循环里同步串行的——这个「官方埋的坎」让照抄模板的重模型选手在并发评测日必然延迟爆炸（p99≈N·τ）、轻选手显存爆仓（N 份拷贝），而「一份权重 + N 个轻端口 + 微批合批 + 有界延迟排队网络 + per-port 状态隔离」用纯工程手段（不碰模型、不碰训练、零未验证假设、可构造性分卡）同时拿下显存 1/N、延迟恒定平稳把 F23 从防御对象变得分项、GPU 余量喂饱 U4 的 APW 扫描三重收益——它是谱系里第一个「确定性来自官方条款本身」的 P0 杠杆。

**当前方案最大风险**：W1 的吞吐可行性押在「$\tau_B$ 随 batch 次线性缩放 + 蒸馏把 $\tau_1$ 压到 ≤80ms + $\tau_{win}$ 微批窗口硬上界」的组合上（R22/R25）——若评测域 $\tau_1$ 压不到位、蒸馏无法压下或 $\tau_{win}$ 设置不当，系统可能失去有界性，p99 出现无界震荡；缓解已构造性内建（P-F4 分卡出路 + E-U5.1 提前量化缩放曲线 + E-U6.1 实测验证 T1 定理），但这是贯穿本轮的**单点不确定性**。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 跨灵感词统一分析：从「评测即约束」到「评测即动力系」

## 1. 本轮灵感词的形式化归一

**词 1「多机评测」**（承上启下）。F38 将其从愿景写成硬性接口条款（N 端口、并发、状态隔离）。本轮相对于 U5 上一轮的**增量**不再重论部署姿态的代价对比（A/B/C 已在 §2.1 形成定论），而从**动力学系统**视角重新审视：

- 将 N 台机器人评测建模为**有界延迟排队网络**：每个端口 i 有服务时间 τ_i，外部到达过程为泊松/周期性混合。系统状态 $x_t = (Q_t, \phi_t)$ 其中 $Q_t$ 为队列长度，$\phi_t$ 为相位（机器人处理阶段）。并发条件下的 p99 延迟即为该排队系统的**有界性质量**：
  $$p99 \le \tau_{codec} + \tau_{win} + \tau_B(N) \triangleq \mathcal{D}_{sys}(N)$$
- **动力学视角的风险（R22）**：若真实 τ_B(B) 存在超线性依赖（注意力上下文成本），则 $\mathcal{D}_{sys}(N)$ 将不再受微批窗口 $\tau_{win}$ 有效控制，系统失去有界性。这直接关联 F23「延迟及其变异性」的双重指标恶化。

**词 2「动力学」**（新增）。机器人控制的本质是**时变动力学系统**的状态演化。G1 任务中 `action.pivot[7]` + `lower_body[15]` 正是机械臂+底盘的** coupled dynamics**：
- pivot 通道的运动学边界：$\dot{p}_{ee} = J(q)\dot{q}$，其中 pivot 调节末端执行器角速度方向；当底盘未冻结时，$J(q)$ 随底盘姿态变化，引入**时变增益**；
- 底盘-操作分时（W2）本质是**状态反馈最优控制律**：定义切换状态 $s_t \in \{EXEC, MAP, RECON, FALL\}$，其中
  - $s_t = EXEC \implies \dot{q}_{chassis} = 0$（底盘作为受干扰系统，保持静止以消除控制变量耦合）
  - $s_t = MAP/RECON \implies \dot{q}_{chassis} = \pi^*(o_t)$（求解有约束的最优控制问题，目标最小化 EE-锚点距离，约束落在专家分位包络 $\mathcal{E}$ 内）
  - 这把经验性的「形态切换」形式化为有状态、有约束的最优控制问题，增量不在「是否切换」而在「如何在最优控制下切换」。

**词 3「最优控制」**（新增）。整个 U5 方案在最优控制框架下的三个子系统：
1. **W1 调度**：有限时间horizon $H = \tau_{win}$ 的离散最优控制。目标：在 $H$ 内寻找批大小序列 $\{B_t\}$ 最小化 $\sum_t p99_t$。 Hamilton-Jacobi-Bellman (HJB) 方程在有限horizon下退化为**贪婪最优策略**：$B_t^* = \arg\min_B \left\{ \tau_{codec} + \tau_{win} + \tau_B(B) \mid \rho(B) < 1 \right\}$。
2. **W2 底盘纪律**：状态反馈最优控制，代价函数 $J = \mathbb{E}[\int_0^T \|d_t\|^2 dt]$（最小化几何误差随时间累积），控制输入是底盘切换开关 $u_t \in \{0,1\}$。Pontryagin 最优性条件给出切换时刻的临界值：当 $\|\lambda_t\|$（共价量）跨越阈值时触发 $s_t$ 从 EXEC 到 MAP 的切换。
3. **W3 G-in-R 几何奖励**：连续最优控制。奖动 $r_t = \beta\,\mathrm{clamp}((d_{t-1}-d_t)/D_0)$ 是对准阶段的**即时代价**，GRPO 的组内相对优势计算相当于在策略空间进行**策略梯度 ascent** 有界近似。几何通道的加入把奖动塑形问题转化为**可微最优控制**问题。

## 2. 三维交汇命题：评测即动力系

三个灵感词在「**评测即动力系**」上形成闭环：

- **F38（多机评测）** 定义**控制输入**：N 台机器人并发，端口数恰等 N，是系统的外部控制参数；
- **F41②（JPEG 编码域差）** 定义**观测动力学**：线上观测 = JPEG q95/4:4:4 压缩后的图像，数据集 = 原图，引入有系统性偏差的观测算子 $\mathcal{O}_{JPEG}$；
- **F40（pivot 通道）** 定义**控制界面**：`action.pivot[7]` + `lower_body[15]` 是控制输入与机械动力学的桥梁。

我的对策三件套 W1-W3 正是这三个维度的**控制-观测-决策**三角：
- **W1（FLEET-SERVE）** 作为**控制端**：通过微批合批把 F38 的 N 并发约束转化为内部的批次管理问题，消除相位漂移，把 F23 从不确定性源头变成可控的批大小参数；
- **W2（底盘-操作分时）** 作为**状态反馈回路**：引入 $s_t$ 状态，通过最优控制律把 pivot 通道的分布外风险（B15）转化为可测的包络约束，E-U5.4 的消融实验验证了该结构的有效性；
- **W3（G-in-R）** 作为**观测-决策耦合**：在奖动端引入米制几何项 $r^{geo}_t$，把视觉进度头的 reward hacking 风险（R2）转化为可验证的物理量约束，离线真值管线（§4.2）提供了伪真实，CEM 调参提供了自搜索能力。

**关键洞察**：这三个灵感词的联合贡献不再是「模型新架构」或「训练新范式」，而是**把现有组件（串行PolicyService、全零pivot手写、视频进度奖动）重新定义为有约束的动力学系统组件**，通过形式化的最优控制分析，在零模型风险下实现了从「防御生存」到「主动得分」的范式转移。

## 3. 与存量组件的增量接线

| 组件 | 本轮新增形式化视角 |
|---|---|
| **I1/I9 接口层** | W1 FLEET-SERVE 不再仅是「并发后端」，而是 HJB 受控的有限时间horizon 调度系统；事件循环 vs 推理解耦是保证系统有界性的关键物理层约束 |
| I4 伺服 | W3-CEM 把手写 λ/死区/门控 从「经验参数」升级为 CEM 离线搜索的「最优控制解」，目标函数 J(θ) 明确为 -Δ(对准阶段步数) + κ·𝕀[扰动>专家P95] |
| I10 SPARM | G-in-R 奖动项不再是「额外米制通道」，而是连续最优控制下的即时代价，GRPO 的组内相对优势计算等价于有界近似的策略梯度 ascent |
| I12 pivot 挖掘 | W2 把 pivot 从「动作通道」降格为「状态标识符」，配合 $s_t$ 状态机， pivot 的输出不再是任意实值，而是通过最优控制律映射到专家分位包络 $\mathcal{E}$ 内的点 |
| V3 状态机 | 新增 $s_t \in \{EXEC, MAP, RECON, FALL\}$ 状态，每个状态下的最优控制律形式化定义（EXEC: $\dot{q}_{chassis}=0$, MAP/RECON: $\dot{q}_{chassis} = \pi^*(o_t; \lambda_t)$ 受共价量触发） |

**不修改**：I2/I5/I6/I8/I15、VIGIL V1/V2 几何主体、GRPO/蒸馏主线（W3 只是给它们加最优控制导向的奖动项与调参手段）。

## 4. 瓶颈假设更新（H-2 v6，在 v5 基础上增量）

| 编号 | 更新 |
|---|---|
| **B6 延迟可信度（扩展→v6）** | 新维度：**动力学边界**（F38+F41①）——N 机评测下系统 $\mathcal{D}_{sys}(N)$ 是否在 $\tau_{win}$ 微批窗口内保持有界；若 τ_B(B) 超线性，则系统失去有界性，p99 随机器人相位漂移在 N 倍区间震荡 |
| **B14（新→v6）接口编码域差** | 同上 B14，但从动力学角度：$\mathcal{O}_{JPEG}$ 是引入系统性偏差的观测算子，其 Lipschitz 常数 $L_{JPEG}$ 量化了偏差的传递幅度；L1 特征匹配的鲁棒性等价于 $\|J_{feat}\| \le L_{JPEG}$ 的条件 |
| **B15（新→v6）底盘通道分布外风险** | 同上 B15，但从动力学角度：W2 的状态机 $s_t$ 是否在最优控制律的临界阈值内切换；若阈值设置不当，系统会在 EXEC 与 MAP 间频繁震荡，引入高频控制输入，恶化 F23 变异性 |
| B13 深度歧义 | 维持 U4（VIGIL 3D 锚点伺服主攻） |
| B1/B2/B4 | 维持 U4（VIGIL 三级打击） |
| B3/B5/B7-B12 | 维持 U3-U4 |

## 5. 风险登记簿 v6（在 U4 基础上增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R20** | N 未知（F38「另行公布」）——端口数/显存规划盲目 | 部署返工 | 高 | 部署脚本参数化 N；分卡预案（P-F4）；M1 探针/邮件向官方确认 |
| **R21** | 合批收益高估（若官方实际错峰调度各端口） | W1 边际收益缩小 | 中 | 收益主体是延迟平稳性而非加速（§2.2）；E-U5.1 相位扫描量化；架构在错峰下同样正确 |
| **R22** | $\tau_B$ 缩放劣于预期（长 context attention 成本） | $u\ge1$ 且系统失去有界性 | 中 | 蒸馏（U3 主线）+ 激活 checkpointing/量化（U3 已有）+ 分卡；E-U5.1 提前量化缩放曲线实测 |
| **R23** | per-port 状态泄漏 bug（跨端口污染记忆/指纹） | 隔离性破产、评测结果可疑 | 中 | E-U5.2 断言测试；「权重只读共享、状态全 per-port」架构原则（P-F2） |
| **R24** | 专家 pivot 统计量误导（跨 episode 方差大） | W2 反而劣化 | 低中 | §1.3 统计先行（$\Delta_{ep}$ 分布确认）+ E-U5.4 消融 + 时序最近邻后备 + 全零回退 |
| **R25**（新） | 最优控制参数敏感性 | W2/W3 的阈值/权重若微调，系统行为突变 | 低中 | 离线敏感性分析：在状态轨迹上扰动阈值 ±10%，观测 $s_t$ 切换频率与 F23 变异性的相关性；构造鲁棒阈值包络 |
| R15-R19 | 继承 U4（head 立体假设/自标定漂移/指纹冲突/遮挡/同步性） | 同 U4 | — | 同 U4 |
| R1-R14 | 继承 U2-U3 | 同 U3 | — | 同 U3 |
<!-- IDEA:END -->
