# PCR-Flex-GNN 产物：点云配准对齐的尺度感知几何全身控制

融合第 7 轮 Geo-Flex-GNN（几何拓扑图 + Flexor GNN + INQ），引入 **点云配准** 与 **数据规模** 两个灵感词，形成 **PCR-Flex-GNN**（Point-Cloud-Registration-aware Flexor GNN）。核心产物：重叠感知截尾 ICP 配准、SE(3)/SE(2) 不变几何描述子、体素 + FPS 尺度自适应核心集、流式分层核心集先验估计。

## 1. Python 实现

见文件 `pcr_flex_gnn_r8.py`（纯标准库，可直接运行）：

```bash
python pcr_flex_gnn_r8.py
```

- `icp_trimmed`：重叠感知截尾 ICP（保留最近邻距离最小的 ⌈ρN⌉ 比例对应，Kabsch/Procrustes 闭式更新）
- `icp_naive`：第 7 轮风格的全量 ICP 对照（不处理非重叠点）
- `voxel_coreset` + `fps`：O(N) 体素哈希 + 最远点采样核心集
- `invariant_descriptor` / `descriptor_similarity`：刚体不变几何描述子与跨机器人相似度
- `kabsch_2d`、`nearest_neighbor_grid`：闭式 SE(2) 配准与网格哈希最近邻
- 数据规模模块：流式分层核心集 vs 随机样本的几何先验估计

## 2. 关键算法细节

### (1) 重叠感知截尾 ICP

```python
def icp_trimmed(src, dst, init, overlap=0.5, iters=25):
    T = init
    for _ in range(iters):
        src_t = apply_se2(src, *T)
        matches = nearest_neighbor_grid(src_t, dst)        # O(1) 期望/查询
        pairs = sorted(range(len(src_t)), key=lambda i: matches[i][1])
        keep = max(6, int(overlap * len(pairs)))           # 截尾：只留最佳 ρ 比例
        kept = pairs[:keep]
        delta = kabsch_2d([src_t[i] for i in kept],
                          [dst[matches[i][0]] for i in kept])
        T = compose_se2(delta, T)
    ...
    return T, r_trim, keep / len(pairs)
```

配准置信度 `c_reg = exp(-r_trim / τ_reg)`，低于阈值时回退随机先验并触发主动采集。

### (2) 刚体不变几何描述子

```python
def invariant_descriptor(pts):
    # 成对距离分位数（SE(3) 不变量）+ 局部最近邻中位数
    dists = pairwise_distances(pts[::step])
    qs = [quantile(dists, f) for f in (0.05, 0.15, 0.3, 0.45,
                                       0.6, 0.75, 0.9, 0.98)]
    qs.append(median_nearest_neighbor_distance(pts))
    return qs

def descriptor_similarity(d1, d2, sigma=2.0):
    return math.exp(-sum((a - b) ** 2 for a, b in zip(d1, d2))
                    / (2 * sigma * sigma))
```

替代第 7 轮依赖坐标系的 ξ = P(μ_c)×P(μ_w)×P(τ)，解决“同一场景被旋转平移后相似度崩塌”的问题。

### (3) 尺度自适应核心集

```python
def voxel_coreset(points, resolution):
    buckets = defaultdict(list)
    for p in points:
        buckets[(floor(p[0] / resolution), floor(p[1] / resolution))].append(p)
    return [centroid(v) for v in buckets.values()]    # O(N)

def fps(points, m, seed=0):
    ...  # 最远点采样得到 M 个 ε-覆盖代表，后续配准每轮只查询 M 个源点
```

### (4) 流式分层核心集先验

```python
pool = sorted(sample_scene_descriptors(4 * n_demo))
core = [pool[int((i + 0.5) * len(pool) / n_demo)] for i in range(n_demo)]
mu_core = mean(core)     # 与随机样本同预算相比误差常数约减半（等效 4× 演示）
```

## 3. 复杂度

| 模块 | 时间 | 空间 |
|------|------|------|
| 体素哈希建表 | O(N) | O(N) |
| 核心集 FPS | O(N·M) | O(M) |
| 截尾 ICP 单轮 | O(N + M)（网格建表 + M 查询） | O(N + M) |
| 不变描述子 | O(M²)，M≤80 | O(M²) |
| 分层核心集先验 | O(N_demo log(4N_demo)) | O(N_demo) 缓冲 |
| Flexor GNN 前向 | O(\|E\|·d²) | O(\|V\|·d) |
| 在线控制 | O(N_inc + M·E_iter + \|E_local\|·d) | O(\|V\|·d + N) |

## 4. 验证结果（`python pcr_flex_gnn_r8.py` 实测）

### [A] 配准误差与数据规模 N（overlap=0.5, noise=0.05, 16 trials）

| N | naive_t | trimmed_t | coreset_t | rot_trim | rot_core | succ_trim | succ_core | trim_ms | core_ms |
|---|---------|-----------|-----------|----------|----------|-----------|-----------|---------|---------|
| 64 | 0.115 | 0.018 | 0.018 | 0.0021 | 0.0022 | 1.00 | 1.00 | 6.99 | 6.95 |
| 128 | 0.061 | 0.017 | 0.018 | 0.0022 | 0.0023 | 1.00 | 1.00 | 14.96 | 11.46 |
| 256 | 0.087 | 0.023 | 0.024 | 0.0021 | 0.0022 | 1.00 | 1.00 | 31.06 | 15.48 |
| 512 | 0.053 | 0.024 | 0.034 | 0.0023 | 0.0055 | 1.00 | 1.00 | 53.09 | 18.63 |

结论：截尾配准把所有规模的平移误差压到朴素 ICP 的 1/3–1/6；体素+FPS 核心集在 N=512 时取得约 **2.85× 加速**（53.09ms → 18.63ms），误差接近全量截尾。

### [B] 重叠率鲁棒性（N=256, noise=0.05）

| overlap | naive_t | trim_t | core_t | succ_naive | succ_trim | succ_core |
|---------|---------|--------|--------|------------|-----------|-----------|
| 0.35 | 0.119 | 0.021 | 0.046 | 0.94 | 1.00 | 1.00 |
| 0.50 | 0.087 | 0.023 | 0.024 | 1.00 | 1.00 | 1.00 |
| 0.65 | 0.061 | 0.022 | 0.035 | 1.00 | 1.00 | 1.00 |
| 0.80 | 0.030 | 0.019 | 0.026 | 1.00 | 1.00 | 1.00 |

结论：低重叠（ρ=0.35）下截尾 ICP 仍保持 0.021 平移误差和 100% 成功率，而朴素 ICP 误差 0.119、成功率 0.94。

### [C] 刚体不变描述子判别能力

| 描述子 | 同场景（刚体移动后）相似度 | 异场景相似度 | 判别 gap |
|--------|--------------------------|--------------|----------|
| 不变描述子（本轮） | 1.0000 | 0.5676 | **+0.4324** |
| 坐标直方图（R7 ξ 风格） | 0.7584 | 0.8453 | −0.0869 |

结论：不变描述子对刚体变换完全不变（gap +0.43），而 R7 坐标系相关描述子连同场景/异场景都分不开（gap 为负）。

### [D] 数据规模律：先验估计误差 vs 演示预算 N_demo

| N_demo | random_MAE | coreset_MAE | 误差降幅 |
|--------|------------|-------------|----------|
| 16 | 0.0974 | 0.0452 | 2.16× |
| 32 | 0.0653 | 0.0313 | 2.08× |
| 64 | 0.0483 | 0.0238 | 2.03× |
| 128 | 0.0335 | 0.0168 | 1.99× |
| 256 | 0.0245 | 0.0120 | 2.04× |

- 随机采样 MAE ~ N_demo^(−0.494)（符合 i.i.d. 理论 −0.500）
- 分层核心集 MAE ~ N_demo^(−0.472)，同预算误差约降低 2×，等效约 **4× 演示数据规模**
- 最终产物对应定理：C_reg 与数据规模联合决定跨任务泛化增益

## 5. 与第 7 轮 Geo-Flex-GNN 的增量对比

| 维度 | Geo-Flex-GNN (R7) | PCR-Flex-GNN (R8) |
|------|-------------------|-------------------|
| 几何前提 | 单一全局坐标系 + RRT* 栅格 | 多机器人局部点云 + 共享配准坐标系 |
| 几何先验 | 坐标相关 ξ（P(μ_c),P(μ_w),P(τ)） | 刚体不变描述子 D(P) + τ |
| 点云处理 | 未处理（假设已有图） | 重叠感知截尾 ICP + 配准置信度 c_reg |
| 尺度策略 | 全量场景/演示 | 体素 + FPS 核心集、流式分层核心集 |
| 数据规模 | 无分析 | 误差 ~N_demo^(−1/2)，核心集等效 4× 规模 |
| 创新挖掘 | 坐标差 ΔG | 配准对齐后 ΔG，且 c_reg 门控防伪创新 |
| 理论保证 | 全身可靠率增益 | 配准不变性 + 截尾误差界 + 分层方差缩减 + 对齐增益定理 |
| 主要风险 | 几何稀疏误差、软硬匹配 | ρ 估计偏差 + 对称场景错误对齐污染先验 |

## 6. 已知风险与局限

- 本轮原型为纯 Python SE(2) 平面配准；SE(3) 需替换 Kabsch 3D 与三维体素哈希，且未覆盖遮挡/动态点云。
- 截尾比例 ρ 来自真实重叠估计误差时性能会退化；对称/长廊场景需 RANSAC 或描述子粗匹配协助。
- 不变描述子会丢失方向与局部拓扑，需与 τ 拓扑标签、局部几何注意力联合使用。
- 流式分层先验假设演示分布平稳，非平稳任务切换需滑动窗口/遗忘因子。

**最大风险**：若重叠率 ρ 估计失准或配准在稀疏/对称点云上陷入错误局部极小却输出高 c_reg，系统会把错位几何当作高置信先验进行跨机器人权重复用，从而放大负迁移。
