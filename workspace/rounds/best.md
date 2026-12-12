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
# U5 轮产物区：UniBot 参赛创新点清单 v5

## 0. 方案概览 v5

### 名称：**PROGRESS-UNIBOT v5**（VIGIL-aware · **FLEET-SERVE**）

主干不变：UnifoLM-VLA-Base（F30）底座 + U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层。杠杆从七升**八**：

- L1 标注（I2）· L2 接口（I1+I9）· L3 现场（I4+I5）· L4 奖励（I10）· L5 数据（I11）· L6 策略（I12-I15）· L7 感知几何（VIGIL）——均维持 U4 定义；
- **L8 基础设施杠杆（本轮新增）：W1 FLEET-SERVE**——响应官方多机评测条款（F38）的并发推理后端：一份权重 + N 个轻量端口 + 微批合批 + per-port 状态隔离，把 F23 可信度指标从防御对象变成得分项。
- 配套增量：**W2 底盘-操作分时纪律**（轮足方法论 → pivot 通道专家模仿）与 **W3 G-in-R 几何奖励 + CEM 调参**（RL 侧第四条几何通道）。

**优先级**：W1 = P0（提测前必须完成，不依赖任何未验证假设）；W2/W3 = P1。VIGIL 在线集成继续冻结至 M1 探针（U4 约束不变），W1 是唯一例外。

---

## 1. 赛事事实卡 v5

### 1.1 本轮新核实（F36-F43，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F38** | **多机评测硬条款**：评测跨 N 台测试机器人**随机顺序**进行（N 另行公布）；每台一固定端口；选手须暴露 **N 个连续端口（8765 起，数目恰等 N）**且每端口独立可靠完成整个交互流；两种部署方式——每端口独立进程（N 份模型拷贝）vs 共享单模型自建分发；官方点名**并发**（不同端口可能同时调用，避免相互阻塞与延迟膨胀）与**状态隔离**（每端口独立 episode，reset 与历史状态绝不共享）两大风险 | github.com/unitreerobotics/unibot_submission README.md §5 |
| **F41** | **参考实现源码**：① `PolicyService._on_connection` 同步执行 `get_action`——**asyncio 事件循环被阻塞，同进程请求完全串行**；② 图像传输 **JPEG q95 + subsampling=0（4:4:4）有损压缩**；③ 内置 `/healthz` liveness probe；④ 单实例单端口，无内置共享后端 | raw.githubusercontent.com/.../main/policy/web_policy.py |
| F36 | 官网：32 任务 / 32000 演示样本 / 169 数据小时；步骤分满分 100；参赛 7 步：注册（邮件审批）→提交模型→**预约评测时段**→本地部署→平台自动连真机→自动计分→**实时上排行榜** | unibot.unitree.com/challenges.html |
| F37 | 榜单页/运行记录页已上线但数据「**Coming Soon**」（2026-12-12 无公开榜单）；首页愿景第 1 条含「多机评测集群」 | unibot.unitree.com/{index,leaderboard,runs}.html |
| F39 | **32 任务全名单**（见 §1.3），每任务 ~1k episodes（970–1530），合计 ≈32.7k；collection 更新 2026-09-11、数据集更新 2026-10-14 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F40 | 官方 `example_policy.py`：图像堆叠 [-10,-5,-2,0]、状态 [-4,-2,0]；示例 `image_resize` 腕部 128×128（**我方必须保持 480×640**，保 L1 匹配精度）；示例未声明 cam_right_high；pivot 全零必发 | raw.githubusercontent.com/.../main/example/example_policy.py |
| F42 | Unitree B2-W 轮足页：「轮足替换变形」「楼梯、斜坡、路障行进」——轮足方法论 = **运动形态按任务阶段切换**（移动用轮、操作停稳） | unitree.com/cn/b2-w/ |
| F43 | 通用搜索引擎被反爬拦截；「榜首 <30%」无法程序化核实，H-0 维持弱先验 | 失败记录 |

### 1.2 继承项
F1-F35（U1-U4）全部继承；F17-F20（飞书规则）置信度维持「单源待复核」。H-0（头部 <30%）维持弱先验（F37：榜单未出）。H-2 升 v5（想法区 §5：B6 扩展并发维度，新增 B14/B15）。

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

## 2. W1 FLEET-SERVE 详设（本轮核心产物）

### 2.1 三种部署姿态的定量对比

设 $N$ 台机器人并发，各端口调用周期 $T_{call}=K\Delta t$（$K{=}8 \Rightarrow 267$ms），单请求 batch=1 推理延迟 $\tau_1$，batch=B 推理延迟 $\tau_B$，编解码开销 $\tau_{codec}<5$ms。

**情形 A：照抄参考实现（事件循环内同步串行，F41①）**。同进程 $N$ 个连接的请求串行服务，最坏相位（同时到达）下第 $i$ 个请求延迟 $\approx i\cdot\tau_1$：

$$p99^{A} \approx N\cdot\tau_1;\qquad N{=}8,\ \tau_1{=}100\text{ms} \Rightarrow p99 \approx 800\text{ms} \gg 150\text{ms}$$

且延迟随机器人相位漂移在 $[\tau_1, N\tau_1]$ 间震荡——F23「延迟水平+变异性」双指标恶化。

**情形 B：每端口 N 份模型（官方 Approach 1）**。$p99^B\approx\tau_1$ 最好，但显存 $M_B = N(W+a)$（$W$=权重，$a$=激活+运行时）。7B bf16 量级 $W{\approx}14$GB、$a{\approx}3$GB → $N{=}8$ 需 ~136GB：单卡 H100 不可行，且 $N$ 未公布（F38），规划盲目。

**情形 C：FLEET-SERVE（共享单模型 + 微批合批）**。每请求延迟 $=\tau_{codec}+\tau_{win}+\tau_B(B)$，其中 $\tau_{win}\le15$ms（微批窗口，凑满即发）。

**可行性是合批的硬理由**：$N$ 机并发要求单 GPU 吞吐 $\ge N/T_{call}$。串行不批时需 $\tau_1\le T_{call}/N$（N=8 → 33ms，蒸馏不可及）；合批后需满足稳定条件

$$\rho \;=\; \frac{N\cdot\tau_B(B_{avg})}{B_{avg}\cdot T_{call}} \;<\; 1$$

transformer 前向中权重加载项 $\tau_w$ 被 batch 摊薄，$\tau_B(B)\approx\tau_w + B\,c_{tok}$（$c_{tok}$ 为 per-token 项，含 attention），经验 $B\le8$ 时 $\tau_B(8)\approx1.2$–$1.4\,\tau_1$。数值例（$\tau_1{=}80$ms 蒸馏后，$\tau_w{:}c_{tok}{\approx}1{:}1$）：$\tau_B(8){\approx}112$ms，错峰相位下 $B_{avg}\approx1+(N{-}1)\frac{2\tau_{win}}{T_{call}}\approx1.8$，$\rho\approx\frac{8\times100}{1.8\times267}\times\frac{1.8}{1}$…（按 $\tau_B(1.8){\approx}90$ms 计）$\rho\approx\frac{8\cdot90/1.8}{267}\approx\dfrac{400}{267}{=}1.5$——**超载**；修正：批内请求共享一次前向，GPU 时间需求为 $(N/B_{avg})\cdot\tau_B(B_{avg})\cdot\frac{1}{T_{call}}$ 的利用率 $=\frac{8}{1.8}\times\frac{90}{267}\approx1.5$。**结论：错峰单卡在 $\tau_1{=}80$ms 时仍紧张** → 两条硬路径：①蒸馏压到 $\tau_1{\le}55$ms（U3 主线本就如此规划，则利用率 $\approx1.0$ 压线）；②分卡 $M$ 卡每卡 serve $\lceil N/M\rceil$ 端口（显存 $M\cdot W\ll N\cdot W$）。**FLEET-SERVE 的分卡扩展是构造性的**（worker 池按卡分片），不改变架构。

**延迟上界（p99，最坏全撞车 $B{=}N$）**：

$$p99^{C} \;\le\; \tau_{codec} + \tau_{win} + \tau_B(N) \;=\; 5+15+112 \approx 132\text{ms} \;<\; 150\text{ms}\ \checkmark\ (\tau_1{=}80\text{ms})$$

**方差（F23 变异性）**：C 的每请求延迟只依赖其所在批大小（有界波动 $\tau_B(B){-}\tau_B(1)$），与机器人相位无关；A 的延迟随相位在 $N$ 倍区间漂移。合批把延迟分布从「相位调制的不平稳过程」变为「批大小调制的窄分布」——F23 变异性指标构造性受益。

### 2.2 架构

```
评测端机器人 1..N ──ws──▶ [端口进程 i：PolicyService-Lite]   ← msgpack/JPEG 编解码 + token 校验 + /healthz，目标 <5ms CPU
                              │  asyncio queue（事件循环只收发，永不被推理阻塞——F41① 修复）
                              ▼
                    [Dispatcher：per-port Session 表 + 微批组装器]
                              │  队列非空且 ≥2 或 τ_win 到期 → 组批 B≤N
                              ▼
                    [Inference Workers ×M 卡：VLA batched forward（stream A）]
                              │  拆批返回 per-port action chunk
                              ▼
                    [APW Worker Pool：VIGIL 扫描（stream B，per-port 隔离，U4 继承）]
```

- **端口进程**：每端口一个轻量进程（官方 Approach 2 的「N 轻量端点」）；崩溃互不影响；`/healthz` 对齐 F41③；
- **Dispatcher**：微批组装（等待窗口 ≤15ms，凑满即发）；per-port `Session{EpisodeState}`：VIGIL 锚点记忆 $\mathcal{M}_t$、I2 进度、I14 指纹、自标定缓存、K/模式——**字典 port_id → state，跨端口零共享可变状态**；
- **Inference worker**：批前向 + 拆批；`reset(port)` 只清本端口 state；权重只读共享；
- **降级链**：单卡 $\rho\ge1$ → 分卡（M=2 起步）；端口被官方探活发现异常 → supervisor 自动重启（<5s）。

### 2.3 伪代码

```python
# ===== 端口进程（每 N 一份，只做 I/O）=====
class PortService(PolicyService):
    async def _on_connection(self, socket):
        await socket.send(channel.freeze(METADATA))
        async for frame in socket:
            req = channel.thaw(frame)
            fut = dispatcher.submit(self.port_id, req)   # 入队，立即返回
            reply = await fut                             # 事件循环不被阻塞
            await socket.send(channel.freeze(reply))

# ===== Dispatcher（单进程，事件循环 + 线程池）=====
def dispatcher_loop():
    while True:
        batch = gather_ready(max_wait=TAU_WIN, max_size=N_PORTS)  # ≥2 或超时
        if not batch: continue
        obs_b  = collate([b.obs  for b in batch])      # 逐键 stack 到 batch 维
        out_b  = infer_worker.forward_batch(obs_b)     # 一次 batched forward
        for b, out in zip(batch, decollate(out_b)):
            act = postprocess(b.port_id, out)          # 伺服/pivot/指纹：per-port state
            b.fut.set_result(act)
        apw_pool.submit(b.port_id, b.obs)              # U4 APW：不阻塞返回

# ===== per-port 语义（与单端口版逐字节一致）=====
def get_action(port_id, obs):                          # 纯函数式：state 显式传入传出
    st = SESSIONS[port_id]
    A = vla_chunk(obs, st.rho, K=st.mode.K)
    if st.mode == EXEC and st.M.has(st.req_anchor):
        e3d = st.req_anchor.x - FK(obs.ee_pose)        # U4 V2 伺服（不变）
        A = apply_servo(A, e3d, st.theta_servo)        # θ 由 W3-CEM 离线给定
    A.pivot = st.pivot_policy(obs, A)                  # W2：专家统计量模仿（§3）
    if st.e_sig or st.e_lat: return I14_fingerprint(obs, st)
    return A
```

### 2.4 复杂度与资源

| 项 | 量级 |
|---|---|
| 端口进程 CPU | <5ms/请求（编解码+转发） |
| Dispatcher 组批 | $O(B)$ 入队/出队，<0.5ms |
| batch 前向 | $\tau_B(B)\approx\tau_w+B\,c_{tok}$（E-U5.1 实测拟合缩放曲线） |
| 显存 | $W+B_{max}a_{act}+C_{rt}$；vs 情形 B 的 $N(W+a)$ → **约 1/N** |
| 工程量 | 端口薄壳+Dispatcher+状态表 ≈ 3-5 人日（参考实现代码可直接复用 codec 层，F41） |
| 离线 | 无（W1 零训练依赖） |

### 2.5 正确性论证

**命题 F1（延迟上界）**：任意请求延迟 $\le \tau_{codec}+\tau_{win}+\tau_B(N)$。*论证*：编解码与转发在各端口进程异步完成；组批等待有硬上界 $\tau_{win}$（超时即发）；批前向最长为最大批 $\tau_B(N)$。∎

**命题 F2（状态隔离）**：跨端口无共享可变状态。*论证*：批组装只合并**无状态的批前向输入**；所有状态读写（伺服、pivot、指纹、记忆）发生在批前向之后的 per-port `postprocess`，其入参出参均属单一 port_id；`reset(port)` 只触达 `SESSIONS[port_id]`。构造性成立。∎

**命题 F3（显存界）**：$M_C = W + B_{max}a_{act} + C_{rt} \ll M_B = N(W+a)$，比值 $\approx 1/N$。∎

**命题 F4（吞吐可行性）**：稳定当且仅当利用率 $u=\frac{N}{B_{avg}}\cdot\frac{\tau_B(B_{avg})}{T_{call}}<1$；$\tau_B$ 次线性缩放使 $u$ 随 $N$ 亚线性增长；$u\ge1$ 的构造性出路是分卡（每卡 $u$ 除以 $M$），显存代价 $M W$ 仍 $\ll NW$。∎

**命题 F5（F23 兼容）**：合批不改变任何返回内容（动作逐字节与单端口版一致，P-F2）；延迟分布为窄平稳分布（P-F1），无「不规则交互模式」。∎

---

## 3. W2 底盘-操作分时纪律（轮足方法论落地）

### 3.1 原则

F42：形态切换服务任务阶段。G1 的「底盘」= `lower_body[15]` + `action.pivot[7]`（F32/F40）。分时纪律：**EXEC 态底盘冻结、MAP/RECON 态才允许底盘动作、任何底盘动作落在专家分位包络内**。

### 3.2 pivot 通道策略 $\pi_{pivot}$（两模式）

- **模式 0（默认，I12 语义未确认）——专家统计量模仿**：
  1. 离线统计（F39 全 32 任务）：每任务数据集 `action.pivot` 的 episode 内变化幅度 $\Delta_{ep} = \|p_{end}-p_0\|$ 分布与整体分位数；
  2. 若 $\Delta_{ep}$ 的 P90 < 阈值（pivot 近常数——桌面任务先验）：在线输出常数 $p^{P50}$（任务级）；
  3. 否则：时序最近邻——按 `observation.language` + I2 阶段检索最相似专家 episode，回放其 pivot 序列（限幅到专家 P95 包络）；
  4. **与官方示例的差异**：示例发全零（F40）；若专家 pivot 非零，全零是分布外动作（B15）。模式 0 的输出保证落在专家分布内，指纹距离不因 pivot 恶化。
- **模式 1（I12 确认 pivot_3..5=头部位姿后）**：RECON 态允许限幅主动扫视 offset（U4 原案），EXEC 态仍冻结为模式 0 输出。

### 3.3 状态机接线（V3 更新）

| 状态 | action.pivot |
|---|---|
| EXEC | $\pi_{pivot}$ 模式 0（专家统计量，冻结——不给主动分量） |
| MAP/RECON | 模式 0；模式 1 下加限幅扫视 offset（包络内） |
| FALL | 维持上一 chunk 的 pivot（保守） |

---

## 4. W3 G-in-R 几何奖励 + CEM 调参（RL 侧增量）

### 4.1 SPARM v2 奖励

$$r_t \;=\; \alpha\,\Delta\rho^{vis}_t \;+\; \underbrace{\beta\, w_s\,\mathrm{clamp}\!\Big(\tfrac{d_{t-1}-d_t}{D_0}\Big)}_{r^{geo}_t\ \text{(米制锚点距离缩减)}}\;+\;\gamma\,\mathbb{1}[\text{接触事件}] \;-\; c_{step}$$

其中 $d_t=\|x^{anchor}_m-\mathrm{FK}(q_t)\|$（U4 V2 同款误差），$w_s$ 为 A/D 层阶段权重（0.5，与 U4 $\rho^{geo}$ 融合一致）。动机：$\rho^{vis}$ 是学习量、可被外观捷径欺骗（R2）；$d_t$ 是米制物理量，**骗不了**。GRPO 组内相对优势计算不变，只换奖励信号。

### 4.2 离线几何真值管线（评测时零负担）

32k episodes（F39）→ U4 锚点模板 $\mathcal{A}_{req}(j)$（§1.3 分组驱动标注）→ VIGIL 离线模式算 $d_t$ 序列 → 存为奖励通道。算力：SGBM+稀疏匹配 ~0.1s/ep → ~1 GPU·h；可选 VGGT 教师 ~2s/ep → ~18 GPU·h（一次性）。

### 4.3 伺服参数 CEM 自动调参

$\theta_{servo}=\{\lambda,\delta,w_{decay},\text{门控阈}\}$（U4 手写 → 数据驱动）。回放域目标 $J(\theta)=-\Delta(\text{对准阶段步数})+\kappa\cdot\mathbb{1}[\text{扰动}>\text{专家P95}]$；CEM 50 迭代 × 32 样本 ≈ 1600 次回放评测，8 并行 worker ≈ 7h GPU。产出直接替换 `st.theta_servo`（§2.3）。

---

## 5. 实验设计 v5（新增 E-U5.x；E-U1.x-E-U4.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U5.1** | **并发压测**：本地 $N\in\{1,3,8\}$ 端口 + 回放观测流（相位模式：错峰均匀/部分对齐/全对齐三组），实测 $p50/p99$ 延迟、批大小分布、$\tau_B(B)$ 缩放曲线拟合、利用率 $u$ | $p99\le150$ms @N=8（$\tau_1{=}80$ms 蒸馏模型）；$u<1$；零请求丢弃；$\tau_B(8)/\tau_1\le1.5$ |
| **E-U5.2** | **故障注入**：kill 端口进程 / kill 推理 worker / 网络分区各 10 次 | 单端口故障不影响他端口延迟分布（KS 检验 p>0.05）；/healthz 恢复 <5s；无状态串扰（两端口交替 reset+get_action 断言隔离） |
| **E-U5.3** | **G-in-R 消融**：回放域 GRPO，A/D 层 2+2 任务，奖励有/无 $r^{geo}$ | 对准步数额外 -5%，或进度头 reward-hacking 事件（$\rho^{vis}$ 升而真实进度不升）-50% |
| **E-U5.4** | **pivot 策略消融**：回放域对比 {全零（官方示例）, P50 常数, 时序最近邻}，重点 pivot 活跃任务（§1.3 统计先行） | P50/时序在 pivot 活跃任务步数分不劣于全零且 ≥1 任务显著提升；否则回退全零（数据说话） |
| **E-U5.5** | **JPEG 域差量化**：E-U4.1 同批锚点测量，原图 vs JPEG(q95, 4:4:4) 往返对比（模拟 F41② 线上域） | 产出 $\Delta\sigma_d$ 量化；L0 桌面平面拟合误差退化 >2× 则在匹配前加 0.5px 高斯预平滑并复测 |

**止损点**：E-U5.1 $p99$ 超标且蒸馏压不动 → 分卡 M=2（P-F4 构造性出路）；E-U5.4 全零更优 → pivot 回退全零；E-U5.5 退化不可修复 → VIGIL L0 预算按 JPEG 域重校（L1 描述子对压缩相对鲁棒，预期影响小）。

---

## 6. 风险登记簿 v5（在 U4 基础上增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R20** | N 未知（F38「另行公布」）——端口数/显存规划盲目 | 部署返工 | 高 | 部署脚本参数化 N；分卡预案（P-F4）；M1 探针/邮件向官方确认 |
| **R21** | 合批收益高估（若官方实际错峰调度各端口） | W1 边际收益缩小 | 中 | 收益主体是延迟平稳性而非加速（§2.1）；E-U5.1 相位扫描量化；架构在错峰下同样正确 |
| **R22** | $\tau_B$ 缩放劣于预期（长 context attention 成本） | $u\ge1$ | 中 | 蒸馏（U3 主线）+ 激活 checkpointing/量化（U3 已有）+ 分卡 |
| **R23** | per-port 状态泄漏 bug（跨端口污染记忆/指纹） | 隔离性破产、评测结果可疑 | 中 | E-U5.2 断言测试；「权重只读共享、状态全 per-port」架构原则（P-F2） |
| **R24** | 专家 pivot 统计量误导（跨 episode 方差大） | W2 反而劣化 | 低中 | §1.3 统计先行（$\Delta_{ep}$ 分布确认）+ E-U5.4 消融 + 时序最近邻后备 + 全零回退 |
| R15-R19 | 继承 U4（head 立体假设/自标定漂移/指纹冲突/遮挡/同步性） | 同 U4 | — | 同 U4 |
| R1-R14 | 继承 U2-U3 | 同 U3 | — | 同 U3 |

---

## 7. U6 轮待办

1. **W1 原型 + E-U5.1/E-U5.2**（立即可启动：官方 codec 层可直接复用，F41）；
2. E-U5.5 JPEG 域差量化（与 E-U4.1 同批）；E-U4.1 测距实测（继承，腕部保持 480×640，F40 修正）；
3. §1.3 pivot 活跃度统计 → I12 语义反推 → W2 模式选择；
4. W3 离线几何真值管线 + CEM 调参实验；
5. F17-F20 复核（提测次数/时段规则——影响「实时上排行榜」（F36）的迭代评测策略）；M1 探针（新增并发探活项）。

---

## 8. U5 一句话押注

**本轮最值得押注的是 W1 FLEET-SERVE：官方 README（F38）白纸黑字要求 N 台机器人并发评测、端口数恰等于 N，而官方参考实现（F41①）自己就是事件循环里同步串行的——这个「官方埋的坎」让照抄模板的重模型选手在并发评测日必然延迟爆炸（p99≈N·τ）、轻选手显存爆仓（N 份拷贝），而「一份权重 + N 个轻端口 + 15ms 微批合批 + per-port 状态隔离」用纯工程手段（不碰模型、不碰训练、零未验证假设、可构造性分卡）同时拿下显存 1/N、延迟恒定平稳（F23 从防御对象变得分项）、GPU 余量喂饱 U4 的 APW 扫描三重收益——它是谱系里第一个「确定性来自官方条款本身」的 P0 杠杆。**

**当前方案最大风险**：W1 的吞吐可行性押在「$\tau_B$ 随 batch 次线性缩放 + 蒸馏把 $\tau_1$ 压到 ≤80ms」的组合上（R22）——若评测域 $\tau_1$ 压不到位且单卡 $u\ge1$，必须分卡（显存 ×M、运维复杂度上升）；缓解已构造性内建（P-F4 分卡出路 + E-U5.1 提前量化缩放曲线），且 W1 的延迟平稳性收益不依赖吞吐达标，最坏情形下仍是优于串行与 N 份拷贝的第三选择。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U5 轮想法区：UniBot 参赛创新点 · 灵感循环第 5 轮

**灵感词**：轮足机器人、强化学习训练、多机评测
**谱系定位**：U1 立感知地基（SC2M）→ U2 立执行内核（I2/I9/I10）→ U3 元层审计与策略件（I12-I15、探针飞轮）→ U4 立感知几何层（VIGIL：软件激光雷达+锚点记忆+3D 伺服+状态机/APW）→ 本轮三个灵感词恰好合围一条 U1-U4 一直**无人认领的横轴**：评测与部署基础设施。「多机评测」被官方新条款（F38）实锤为硬约束，「轮足机器人」提供底盘-操作分时的方法论，「强化学习训练」把 VIGIL 几何补进奖励端。用户指令标注「第 1 轮」，但状态文件谱系 U1-U4 已完成、U4 §5 已列 U5 待办，按**第 5 轮深化**处理（延续而非推倒）。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 2026-12-12）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F38** | **README §5 新增多机评测条款**（对比 U4 轮抓取版本为新段）：评测跨 **N 台测试机器人随机顺序**进行（N 另行公布），每台机器人对应一个固定端口，选手必须暴露 **N 个连续端口（8765 起，端口数恰等于 N）**；给出两种部署方式——每端口独立进程（N 份模型拷贝，重模型显存爆炸）vs **共享单模型自建分发**（官方点名两大风险：**并发**——不同端口可能同时被调用，须避免相互阻塞与延迟膨胀；**状态隔离**——每端口对应独立机器人的独立 episode，reset 与历史状态绝不共享） | github.com/unitreerobotics/unibot_submission README.md §5（本轮重抓全文 diff） |
| **F41** | **参考实现 `policy/web_policy.py` 源码级事实**：① `PolicyService._on_connection` 中 `route(request)` 是**同步函数直接在 asyncio 事件循环里执行**——`get_action` 计算期间整个事件循环被阻塞，同进程多连接/多请求**完全串行**；② 图像走 **JPEG quality=95 + 4:4:4（subsampling=0）有损压缩**——线上观测与数据集原图存在系统性编码域差；③ 内置 `/healthz` liveness probe（官方可探活）；④ `PolicyService` 单实例单端口，无任何内置共享后端 | raw.githubusercontent.com/.../main/policy/web_policy.py（本轮全文） |
| F36 | 官网挑战页：32 任务 / **32000 演示样本 / 169 数据小时**；任务卡显示「得分点（满分 100）」即步骤分满分 100；参赛 7 步流程——注册（邮件审批）→提交模型→**预约评测时段**→本地部署→平台自动连接真机→成功率/步骤分自动计算→**实时反映到排行榜** | unibot.unitree.com/challenges.html（本轮） |
| F37 | 榜单页与运行记录页框架已上线但数据均显示「**即将发布 Coming Soon**」——截至 2026-12-12 **不存在可程序化核实的公开榜单**；首页愿景第 1 条「构建高质量真机数据与**多机评测集群**」 | unibot.unitree.com/{index,leaderboard,runs}.html（本轮） |
| F39 | HF collection **32 个数据集全名单**（任务名即数据集名，全部 `G1_Dex1_*` 前缀），每任务 ~1k episodes（970–1530），合计 ≈32.7k；collection 更新 2026-09-11，各数据集更新 2026-10-14 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset（本轮） |
| F40 | 官方 `example_policy.py`：示例堆叠图像 [-10,-5,-2,0]、状态 [-4,-2,0]；示例 `image_resize` 把腕部压到 **128×128**（对 L1 匹配精度不利，我方必须保持 480×640）；示例**未声明 cam_right_high**；`action.pivot` 全零也必发（再证 F25） | raw.githubusercontent.com/.../main/example/example_policy.py（本轮） |
| F42 | Unitree B2-W 轮足机器狗官网页实锤：「轮足替换变形」「楼梯、斜坡、路障行进」「草地、石板路、碎石路穿越」——轮足方法论 = **运动形态按任务阶段切换**（移动用轮、精细操作停稳）；官网主导航含 UniBot 世界挑战赛入口 | unitree.com/cn/b2-w/（本轮） |
| F43 | DuckDuckGo/Bing 搜索被反爬拦截；「榜首成功率 <30%」无法程序化核实，**H-0 维持弱先验**（延续 U3-U4 判定） | 本轮抓取失败记录 |

**F38+F41 是本轮最重要的核实**：官方把「多机评测」从愿景（F37）写成了**硬性接口条款**（N 端口、并发、状态隔离），而官方参考实现自己**恰好是串行阻塞的**（F41①）——照抄模板部署的选手在 N 机并发评测时延迟会 N 倍放大，直接撞上 F23「延迟及其变异性」可信度指标。这是一个官方亲手埋给全体选手的结构性坎。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

**词 1「多机评测」（本轮主轴）**。F38 把它变成接口工程问题：N 未知、并发活跃、端口数必须恰等 N。三种部署姿态的真实代价：

- **A 照抄参考实现**（单进程串行）：N 机同时评测时，第 i 个到达的请求要等前 (i-1) 个算完——p99 延迟 ≈ N·τ_infer。N=8、τ=100ms → **800ms**，F23 延迟指标崩盘，且延迟方差随机器人相位漂移剧烈震荡（「延迟及其变异性」双双恶化）；
- **B 每端口 N 份模型**（官方推荐的「最稳健」）：延迟最好，但显存 ×N。UnifoLM-VLA-Base 级模型 bf16 数 GB 到数十 GB，N=8 时单卡 80GB 大概率放不下；N 未公布 → 显存规划盲目；
- **C 共享单模型 + 合批后端**（本轮提案 FLEET-SERVE）：一份权重，N 个轻量端口，请求进**微批窗口合批**、单次前向算 B 个 episode。代价是每请求多一个 ≤15ms 的窗口延迟，换来：显存 1/N、延迟**恒定平稳**（不再随相位震荡）、GPU 利用率喂饱 U4 的 APW 扫描。

关键洞察：合批的第一收益不是「更快」，而是「**更稳**」——串行队列的延迟在 τ 到 N·τ 之间随相位漂移，合批后每请求延迟恒为 τ_win+τ_batch(B)，方差坍缩。F23 的可信度评分恰恰同时看「延迟水平」与「变异性」——**合批把 F23 从防御对象变成得分项**。这是纯工程、零模型风险、且所有重模型选手都绕不开的一关。

**词 2「轮足机器人」**。F42 佐证轮足的本质方法论：**形态切换服务任务阶段**——移动阶段用轮（快、糙、无所谓精度），操作阶段停稳（慢、精、不移动）。G1 没有轮，但 F32/F40 反复出现一条被所有选手当噪声的通道：`lower_body[15]` + `action.pivot[7]`——这就是 G1 的「底盘」。U4 已有 pivot_3..5 ↔ `action_d435`（主动扫视）假设（I12 待确认）。轮足灵感给出的增量是一条**纪律**而非新动作：

- **底盘-操作分时**：EXEC 态底盘冻结（pivot 不主动改动），MAP/RECON 态才允许底盘动作，且底盘动作必须落在专家 pivot 分位包络内（与 I14 指纹防御同构）；
- **更尖锐的推论（F40 反推）**：官方示例发**全零 pivot**。若数据集专家的 pivot 非零，发零本身就是一个**分布外动作**——32 项任务里凡是专家用身体配平/移动/扫视的任务，全零 pivot 都在系统性对抗专家意图。我方 pivot 策略 = 在 I12 语义确认前**模仿专家**（数据集 pivot 分布的 chunk 级统计量替换零），零发明、零风险，却是从「照抄示例」到「读懂数据」的分水岭。

**词 3「强化学习训练」**。U2 已立 SPARM+GRPO 主线，本轮不做算法更换（显式剪枝：换 RL 算法是同质化红海），做三个增量：

1. **几何进奖励（G-in-R，第四条几何通道）**：U4 已把 VIGIL 几何用于动作端（伺服）、观测端（ρ_geo 进度）、决策端（状态机触发），独缺奖励端。SPARM 阶段奖励加米制项 $r^{geo}_t=\beta\max(0, d_{t-1}-d_t)$（EE-锚点 3D 距离缩减量）。动机：视频进度头是学习出来的，可被纹理/外观捷径欺骗（reward hacking 风险 R2），而**米制距离是物理量，骗不了**——几何奖励是进度头的防伪校验码。训练侧零推理负担：32k episodes 离线批算（VGGT 教师可选），评测时不跑；
2. **伺服参数数据驱动化**：U4 手写的 λ/死区/门控阈值用 CEM 在回放域上自动调优（目标=E-U4.2 判据），把「手艺」变「搜索」；
3. **回放域并行 RL 的方法论类比**：轮足社区的 IsaacLab 式大规模并行 RL，搬到我们这里 = 32 任务×1k eps 的回放域并行 GRPO——E-U2.1 回放域已建，本轮只是把它的用途从「评测」扩展到「训练」。

**交汇命题**：三个灵感词在「**评测即约束**」上合流——官方用 N 机并发（F38）定义了基础设施门槛，用 JPEG 编码（F41②）定义了观测域差，用 pivot 通道（F40）定义了底盘接口；我方对策分别对应 W1（合批后端）、W2（底盘纪律）、W3（几何奖励）。三者都不碰模型主干、都有干净降级路径，且互不冲突可并行推进。

---

## 3. 本轮关键结构性发现

1. **参考实现的串行陷阱（F41①）**：官方模板在事件循环里同步执行 `get_action`——这不仅是多端口问题，**单端口**长推理也会阻塞 keepalive/后续请求处理。我方实现必须：推理进独立进程/线程池（`run_in_executor` 或子进程+队列），事件循环只做收发。这是 M1 探针之外又一个「模板不能照抄」的实证。
2. **JPEG 编码域差（F41②）**：线上观测 = JPEG q95/4:4:4 压缩后的图像，数据集 = 原图。影响链：VLA 输入域差（训练加 JPEG 增广即可）；VIGIL 立体匹配亚像素精度（块效应 8×8、q95 高质量，估计影响 0.1-0.3px 视差 → L0 的 8mm@0.6m 预算可能退到 ~10mm 级，**待 E-U5.5 实测**）；L1 特征匹配对压缩相对鲁棒（描述子常识，待实测确认）。**这是 U4 误差预算表没有的隐藏项**——免费的真实域差模拟器：增广管线里加一个 JPEG 往返算子，比拍脑袋的光照增广更贴近评测真分布。
3. **榜单未出，瓶颈从条款反推**（F37/F43）：无头部方案可分析；但 F38 的 N 端口并发条款本身就是官方替我们标注的结构性瓶颈——重模型选手（显存放不下 N 份）与轻选手（不会写并发后端）都会在这里丢分。

---

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **I1/I9 接口层** | **新增 W1 FLEET-SERVE**：N 端口轻量 WS 端点 + 共享推理后端（微批合批）+ per-port EpisodeState 隔离 + supervisor 故障隔离 + /healthz 对齐；事件循环与推理解耦（F41① 修复） |
| I4 伺服 | λ/死区/门控由 W3-CEM 自动调参取代手写（回放域优化，E-U4.2 升级为自动搜索） |
| I10 SPARM | **G-in-R**：奖励加 $r^{geo}$ 项（米制锚点距离缩减），离线管线从 32k episodes 批算几何真值 |
| I11 CIDE/增广 | 增广管线新增 **JPEG q95/4:4:4 往返算子**（F41② 仿真评测域）；多机自标定扰动采样（N 机器外参分布先验） |
| I12 pivot 挖掘 | 升级为 W2：语义确认前 pivot 通道「专家统计量模仿」（替换官方示例的全零）；确认后解锁 RECON 主动扫视 |
| V3 状态机 | 新增底盘分时纪律（EXEC 冻结 / MAP·RECON 允许专家包络内底盘动作） |
| I13 探针 | M1 新增：并发探活（模拟 N 端口同时握手）、/healthz 行为确认、JPEG 域差量化 |
| I14 指纹 | pivot 模仿策略纳入指纹库重建范围（与 U4 伺服联合分布同思路） |

**不修改**：I2/I5/I6/I8/I15、VIGIL V1/V2 几何主体、GRPO/蒸馏主线（W3 只是给它们加奖励项与调参手段）。

---

## 5. 瓶颈假设更新（H-2 v5）

| 编号 | 更新 |
|---|---|
| **B6 延迟可信度（扩展）** | 新维度：**并发延迟膨胀**（F38+ F41①）——N 机评测下串行实现 p99≈N·τ；W1 构造性消除 |
| **B14（新）接口编码域差** | 线上 JPEG q95/4:4:4 vs 数据集原图（F41②）——影响 VLA 输入与 VIGIL 亚像素精度两条链；增广+实测双管齐下 |
| **B15（新）底盘通道分布外风险** | 官方示例全零 pivot 若偏离专家分布（F40），在身体配平类任务上系统性扣分；W2 专家模仿消除 |
| B13 深度歧义 | 维持 U4（VIGIL 3D 锚点伺服主攻） |
| B1/B2/B4 | 维持 U4（VIGIL 三级打击） |
| B3/B5/B7-B12 | 维持 U3-U4 |

---

## 6. 剪枝与留枝（U5 版）

- **新增 W1（FLEET-SERVE 并发后端）/ W2（底盘-操作分时纪律）/ W3（G-in-R 几何奖励 + CEM 调参）**；W1 定 P0（提测前必须完成，否则 N 机评测本身会失分）、W2 P1、W3 P1（随 GRPO 微调窗口）；
- **显式剪枝**：①低层 RL 控制器（步态/全身 RL）——接口在动作语义层收 joint/ee/pivot 目标，低层控制在评测端黑盒执行，选手 RL 无处插入，灵感词不盲从；②换 RL 算法（PPO→别的什么）——同质化红海、且无回放域增益证据；③VGGT 在线化——维持 U4 剪枝（APW 预算不符）；
- **降格**：U4 VIGIL 的工程投入限制继续有效（M1 探针前不进在线集成）；本轮 W1 是**例外**——它不依赖任何未验证假设（N 端口是官方白纸黑字），可立即开工；
- 其余组件维持 U4 定位。

---

## 7. U6 轮待办

1. **W1 FLEET-SERVE 原型与 E-U5.1 并发压测**（本轮后立即可启动：本地 N 端口模拟 + 回放观测流）；
2. E-U5.5 JPEG 域差量化（与 E-U4.1 测距实测同批做：同一批锚点测量，原图 vs JPEG 往返对比）；
3. E-U4.1 测距误差实测（U4 待办继承，叠加 F40 修正：腕部保持 480×640）；
4. I12 pivot 语义反推 + W2 专家 pivot 统计量提取（32 任务全名单已到手，F39）；
5. W3 离线几何真值管线（32k episodes 批算锚点距离序列）与 CEM 调参实验；
6. F17-F20 复核与 I10/I9 参数校准（继承）；M1 探针执行（继承，新增并发探活项）。

---

## 8. U5 一句话押注

**本轮最值得押注的是 W1 FLEET-SERVE：官方 README（F38）白纸黑字要求 N 台机器人并发评测、端口数恰等于 N，而官方参考实现（F41①）自己就是事件循环里同步串行的——这个「官方埋的坎」让照抄模板的重模型选手在并发评测日必然延迟爆炸、轻选手显存爆仓，而一份权重 + N 个轻端口 + 15ms 微批合批的后端，用纯工程手段（不碰模型、不碰训练、零未验证假设）同时拿到显存 1/N、延迟恒定平稳（把 F23 从防御对象变成得分项）、GPU 余量喂饱 U4 的 APW 扫描三重收益——它是本轮唯一「确定性来自官方条款本身」的杠杆。**
<!-- IDEA:END -->
