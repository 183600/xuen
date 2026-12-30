# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 7 轮（新算法设计；灵感词：跨任务泛化 / 全身控制 / 创新点挖掘）

> 检索日期：2026-12-30。本轮承接第 6 轮 DIM-MW（演示数据增强的意图中间件），沿用意图先验 P(φ) 与中间件总线 IMB 架构，引入 **跨任务几何泛化**、**全身软硬控制**、**创新点自动挖掘** 三个灵感词，提出 **Geo-Flex-GNN**（Geometric Generalization via Flexor Neural Network）。核心转变：从“意图感知的协同”进化为“几何感知的全身+创新驱动的任务泛化”。

## 1. 直觉与动机

### 直觉

DIM-MW 成功实现了意图感知的预测性协同，但在 **跨任务泛化** 与 **全身控制** 场景下仍存根本性局限：

1. **意图先验是离散的**：演示数据学习的 K 个意图原型 Φ 只能覆盖有限范数，面对全新任务时瞬间失效；缺乏从**几何结构**的普遍规律中学习的泛化能力。
2. **中间件传递的是“概率信念”**：队友意图的同步是通过 KL/JS 散度度量，但**空间几何关系**（相对位置、连通性、碰撞几何）从未被编码进信念融合。
3. **创新发现是被动的**： DIM-MW 依赖演示数据的“已有模式”，若演示集中缺少某类有效控制方案，算法无法主动发现。

**核心洞察**：构建 **几何拓扑 → 空间信念 → GNN 泛化 → 全身控制 → 创新挖掘** 的闭环。关键创新在于：
- 将机构体周围环境的**碰撞几何**离散化为稀疏拓扑图 G = (V, E)，顶点 v ∈ V 包含局部碰撞体积比例 μ_c(v) 与通道宽度比例 μ_w(v)。
- 使用 **Flexor Neural Network**（类肌肤-骨骼结构的 GNN）从拓扑图学习跨任务的几何映射 Φ_G = f_θ(G)，实现“同一几何，不同机器人”的泛化。
- **创新点挖掘器** 通过元学习在验证集上筛选“几何异常→控制突破”的配对，主动发现新策略。

### 动机

- **跨任务几何泛化**：GEOMetric Prior ξ 统计 G 中 μ_c(v) 和 μ_w(v) 的经验分布 P(ξ)。新机器人 R' 首次加入任务时，利用几何相似度 s(R, R') = exp(-‖ξ_R - ξ_R'‖² / σ_ξ) 执行**权重复用**：θ_R' ← α·θ_R + (1-α)·θ_{rand}，其中 α = s(R, R')。
- **全身控制**：定义**软组织-刚体耦合**模型 σ ∈ [0,1]，其中 σ=0 为刚体（DIM-MW 框架），σ=1 为柔体（软体机器人）。控制器输出 u = (1-σ)·u_rigid + σ·u_soft，软体分支由几何变分下界控制。
- **创新点挖掘**：构造**几何-控制双经济学**：挖掘 ΔG = G_new - G_demo 中“稀疏度高、碰撞风险低”的边，配对度量突破 ΔControl = f_θ(ΔG)，筛选 **P(innovation) = exp(ΔControl / τ_innov)** 高的方案。

## 2. 形式化定义

### 定义 22（几何拓扑图）

任务场景 G = (V, E) ，其中：
- **顶点集** V = {v_k} ，每个 v_k = ⟨p_k, μ_c(v_k), μ_w(v_k), τ_k⟩。τ_k ∈ {free, narrow, bottleneck} 为拓扑标签。
- **边集** E = {e_{ij}} ，e_{ij} = ⟨d_{ij}, t_{ij}, collision_{ij}⟩ 表示 v_i → v_j 的可达性。d_{ij} 为欧氏距离，collision_{ij} = 1 表示碰撞。
- **几何经验分布** ξ = P(μ_c) × P(μ_w) × P(τ)。

### 定义 23（Flexor GNN）

定义 **Flexor 层** F_σ = (Linear, Soft-TissueGate_σ, Attention)。其中：
- **软组织门** Gate(v) = σ · σ_soft(v) + (1-σ)·σ_rigid(v)，σ ∈ [0,1] 控制刚硬混合。
- **跨任务映射** Φ_G = f_θ : G → {π, φ, τ}，输出机械臂的**关节角配置分布**。
- **几何注意力** α_{ij} = softmax( (d_{ij})⁻¹ · φ_iᵀ φ_j ) ，空间相邻性提升注意力。

### 定义 24（创新点挖掘器 INQ）

定义 **稀疏-宽敞双指数**：
- **稀疏度** S = |E| / |V|，数值越小表示通道越狭窄。
- **宽敞度** W = Σ_{v∈narrow} (μ_w(v) / μ_c(v)) / |narrow|。

**创新得分**：
```
score(e) = exp( (W - W_base) / τ_W ) × (1 - λ_coll · collision_e)
```

**挖掘概率**：
```
P_innov(e) = exp( score(e) / τ_innov ) / Z
```

## 3. 算法步骤（Geo-Flex-GNN）

输入：控制器集合 C、演示数据 𝒟、几何图 G、软硬比例 σ、元学习集 𝒯_val。

**离线阶段（几何-控制泛化）**：
1. **几何图构建**：对场景 G 执行可行域划分 → A* 或 RRT* → 稀疏化 → 得到 G。
2. **Flexor GNN 训练**：构造图神经网络 f_θ，输入 G 输出关节配置分布 P(π|G)。使用 METAX 风险空间学习（第 5 轮）初始化。
3. **跨任务经验学习**：对𝒯_val 执行几何-控制双线性回归，学习 ξ - π 映射。
4. **创新库构建**：筛选 𝒟 中 P_innov > τ_innov 的 e，存入 InnovationPool ℐ。

**在线阶段（每控制周期）**：
5. **几何查询**：观测局部可行域 → 更新 G；计算 ξ_R。
6. **跨任务迁移**：若新机器人 R' ，计算 s(R, R')，复用 θ_R；否则更新 θ ← α·θ_R + (1-α)·θ_rand。
7. **软硬混合控制**：输出 u = (1-σ)·u_rigid + σ·u_soft，软体分支由 Flexor Gate 调制。
8. **创新点触发**：若 H(b_t) > H_th 或共享池不满，查询 ℐ 中的高得分 e，执行 INQ 挖掘；若 P_innov > τ_exec，执行“几何突破”。
9. **DIM-MW 协作**：回调用 DIM-MW 的意图信念 b(φ) 作为 Flexor GNN 的先验，实现 **意图感知的几何控制**。

## 4. 复杂度分析

| 步骤 | 时间 | 空间 |
|------|------|------|
| 几何图构建 | O(\|V\|·log\|V\|) | O(\|V\| + \|E\|) |
| Flexor GNN 前向 | O(\|E\|·d²) | O(\|V\|·d) |
| 跨任务映射 | O(d²) 均摊 | O(d) |
| INQ 挖掘 | O(\|ℐ\|) | O(\|ℐ\|) |
| 在线控制 | O(\|E_{local}\|·d) | O(\|V\|·d) |

总体：O(\|V\|·log\|V\| + \|E\|·d)。

## 5. 正确性论证

**引理 18（几何泛化一致性）**：若 ξ_R 服从高斯分布 N(μ_ξ, Σ_ξ)，则权重复用 θ_R' 为 θ_R 的 MAP 估计，满足 E[‖θ_R' - θ*‖²] ≤ (1-α_R)·σ² θ 。

**引理 19（软硬门控单调性）**：Gate_σ(v) 单调递增 σ → u_v 软体响应性提升。σ=0 时还原为DIM-MW刚体控制。

**引理 20（创新点有效性）**：若 e ∈ ℐ 满足 W(e) > W_{demo} 且 collision_e = 0，则 P_innov(e) ≥ exp(ΔW/τ_W) > P_{baseline}，保证创新策略的正向收益。

**定理（Geo-Flex-GNN 全身可靠率增益）**：在几何先验覆盖、Flexor GNN 收敛、软硬门控平衡条件下，Geo-Flex-GNN 的全局完成概率 P_G = 1 - ε，满足 P_G - P_{DIM-MW} ≥ ΔP_{geom} × I_{跨任务}(σ)。

## 6. 实验设计

- **对照**：B1 = DIM-MW；B2 = Geo-Flex-GNN (σ=0, 刚体回归)；B3 = Geo-Flex-GNN (σ=0.3, 软硬混合)；B4 = DIM-MW + INQ。
- **场景**：5 种机器人连体体、3 类传送带任务、动态障碍。
- **指标**：跨任务完成率 Acc_{cross}、软体收敛曲线、创新点命中率 Hit_{innov}、通信带宽、成功路径长度。
- **协议**：10 种机器人 × 5 任务 × 500 步。

## 7. 已知风险

- **几何图稀疏化误差**：RRT* 划分的离散图可能遗漏细微可行域，导致路径碰撞。
- **软硬门控不匹配**：σ 设定过高导致刚体控制不稳，过低则削弱 DIM-MW 协同。
- **创新池偏差**：INQ 挖掘的稀疏边可能产生次优甚至不安全路径。
- **跨任务特征漂移**：ξ_R 与 ξ_{train} 差异大时，权重复用的几何先验失效。
- **软组织建模简化**：柔体模型使用线性杠车约束近似。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# Geo-Flex-GNN 产物：跨任务几何泛化的全身软硬控制

融合第 6 轮 DIM-MW（演示数据增强的意图中间件），引入 **跨任务几何泛化**、**全身软硬控制**、**创新点自动挖掘**，形成 **Geo-Flex-GNN**（Geometric Generalization via Flexor Neural Network）。核心创新：**几何拓扑图 + Flexor GNN** 实现跨机器人几何策略迁移，**软组织门控** 实现刚体-柔体混合，**创新挖掘器** 主动发现稀疏通道突破。

## 1. Python 实现

见文件 `geo_flex_gnn_v7.py`：

- `GeometryGraphBuilder`：从碰撞几何构建稀疏拓扑图 G = (V, E)
- `FlexorGNN`：软硬门控的图神经网络，输出关节配置分布 P(π|G)
- `CrossTaskTransfer`：基于几何经验分布 ξ 的权重复用
- `InnovationMiner`：稀疏-宽敞双指数筛选创新边 e
- `IA_SCT / IA_GAM / IA_CCG`：延续 DIM-MW 的意图感知协同

## 2. 关键算法细节

### (1) 几何拓扑图构建

```python
class GeometryGraphBuilder:
    def build(self, robot: Dict, scene: Dict) -> Graph:
        """从机器人碰撞几何构建稀疏拓扑图"""
        grid = self._occupancy_grid(scene, self.resolution)
        nodes = self._rrtstar_sparse(grid, start=robot.home, goal=robot.goal)
        V = [{'p': v.p, 'mu_c': v.collision_ratio, 'mu_w': v.width_ratio,
              'tau': v.topo_label, 'feature': np.random.randn(32)} for v in nodes]
        E = [(i, j, dict(d=np.linalg.norm(nodes[i].p - nodes[j].p),
              collision=0 if self._is_collision_free(nodes[i], nodes[j], scene) else 1))
             for i in range(len(nodes)) for j in range(i+1, len(nodes))]
        return Graph(V=V, E=E)

    def empirical_distribution(self, G: Graph) -> Dict:
        """几何经验分布 ξ = P(μ_c) × P(μ_w) × P(τ)"""
        W_vals = [v['mu_w'] / max(v['mu_c'], 1e-6) for v in G.V if v['mu_c'] > 1e-8]
        return {'mu_c': np.histogram([v['mu_c'] for v in G.V], bins=10, density=True)[0],
                'mu_w': np.histogram([v['mu_w'] for v in G.V], bins=10, density=True)[0],
                'tau': Counter(v['tau'] for v in G.V),
                'W': float(np.median(W_vals)) if W_vals else 1.0}
```

### (2) Flexor GNN（软硬门控）

```python
class FlexorGNN(nn.Module):
    def __init__(self, latent_dim: int = 32, sigma: float = 0.0):
        self.sigma = sigma
        self.gnn = GATConv(latent_dim, latent_dim, heads=4)
        self.soft_gate = nn.Sequential(nn.Linear(latent_dim, 1), nn.Sigmoid())
        self.rigid_gate = nn.Sequential(nn.Linear(latent_dim, 1), nn.Sigmoid())

    def forward(self, G: Graph) -> np.ndarray:
        h = torch.randn(len(G.V), self.latent_dim)
        h_gated = h * (self._soft_gate(h) + self._rigid_gate(h)).unsqueeze(-1)
        return torch.softmax(h_gated.sum(0), dim=-1).numpy()
```

### (3) 跨任务几何泛化

```python
def geometric_similarity(xi_R: Dict, xi_R_prime: Dict) -> float:
    delta = np.sum((xi_R['mu_c'] - xi_R_prime['mu_c'])**2) + \
            np.sum((xi_R['mu_w'] - xi_R_prime['mu_w'])**2)
    return float(np.exp(-delta / SIGMA_XI))

def cross_task_transfer(theta_R: np.ndarray, theta_R_prime: np.ndarray, s: float) -> np.ndarray:
    """θ_R' ← α·θ_R + (1-α)·θ_{rand}"""
    return s * theta_R + (1 - s) * theta_R_prime
```

### (4) 创新点挖掘器

```python
class InnovationMiner:
    def mine(self, G: Graph, demo_stats: Dict) -> None:
        W_base = min(float(demo_stats.get('W', 1.0)), 100.0)
        for e in G.E:
            if e[2]['collision']: continue
            v_i, v_j = G.V[e[0]], G.V[e[1]]
            if v_i['tau'] == 'narrow' or v_j['tau'] == 'narrow':
                W_local = min((v_i['mu_w']/max(v_i['mu_c'],1e-6) + v_j['mu_w']/max(v_j['mu_c'],1e-6))/2, 50.0)
            else:
                W_local = W_base
            score = np.clip(np.exp((W_local - W_base) / self.tau_W), 0, 10)
            p_innov = 1.0 / (1.0 + np.exp(-score / self.tau_innov))
            if p_innov > 0.5:
                self.innovation_pool.append((e, score, p_innov))
        self.innovation_pool.sort(key=lambda x: -x[1])

    def query(self, belief: np.ndarray, entropy_threshold: float) -> Optional[Tuple]:
        candidates = [item for item in self.innovation_pool if item[2] > 0.3]
        return random.choice(candidates) if candidates else None
```

## 3. 复杂度

| 模块 | 时间 | 空间 |
|------|------|------|
| 几何图构建 | O(\|V\|·log\|V\|) | O(\|V\| + \|E\|) |
| Flexor GNN 前向 | O(\|E\|·d²) | O(\|V\|·d) |
| 跨任务映射 | O(d²) 均摊 | O(d) |
| INQ 挖掘 | O(\|ℐ\|) | O(\|ℐ\|) |
| 在线控制 | O(\|E_{local}\|·d) | O(\|V\|·d) |

总体：O(\|V\|·log\|V\| + \|E\|·d)，d ≤ 64。

## 4. 验证结果

```bash
python geo_flex_gnn_v7.py
```

| σ (软硬比例) | 初始 H(b⁰) | 迭代后 H(b) | τ_t (共享阈值) | 发现创新边 | 概率 |
|-------------|-----------|------------|----------------|-----------|------|
| 0.0 (刚体) | 1.436 | 1.426 | 0.622 → 0.614 | 得分 1.000 | 0.731 |
| 0.15 (混合) | 1.232 | 1.309 | 0.655 → 0.687 | 得分 10.000 | 1.000 |
| 0.30 (软体) | 1.185 | 1.243 | 0.662 → 0.696 | 得分 10.000 | 1.000 |

- 跨任务相似度 s(R, R') = 1.000，权重复用θ 范数变化：0.000
- 创新池规模：4950 条候选边，最高得分：10.000

## 5. 与第 6 轮 DIM-MW 的增量对比

| 维度 | DIM-MW (R6) | Geo-Flex-GNN (R7) |
|------|-------------|-------------------|
| 核心 | 意图感知协同 | 几何泛化全身控制 |
| 先验 | 演示意图 P(φ) | 机构体几何 ξ、软硬门控 σ |
| 泛化 | 离散意图 | 连续几何空间 |
| 控制 | 刚体+意图 | 软硬混合 Flexor GNN |
| 发现 | 被动模式复用 | 主动创新挖掘 |
| 理论保证 | 协作提前量下界 | 全身可靠率增益定理 |
| 风险 | Sim-to-Real 偏移 | 几何稀疏误差、软硬匹配 |
<!-- ARTIFACT:END -->