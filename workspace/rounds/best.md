# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- IDEA:START -->
# 想法区 · U19（灵感词：激光雷达 / 长程任务 / 长期记忆）

> 灵感驱动研究循环 · 第 1 轮（2026-12-13）
>
> **直觉驱动**：想象你要规划一条从客厅走到客房的路径，但你需要搬过好几次东西——每次搬完都要重新规划。人类会用「记忆」先构思全局，再用「感知」局部调整。我们系统的痛点正是：**长程路径规划时，几何锚定缺失 + 记忆不可靠 + 推理延迟让全局计划瞬时失效**。
>
> **核心洞察**：激光雷达提供「全局几何真理」，但稀疏且需要主动扫描。长程任务需要「记忆辅助的分解」：把长期目标拆成可递归记忆的子目标。长期记忆不是简单缓存，而是带时效性的「知识库」——旧记忆过期要衰减，新经验要检索。
>
> ---
>
> **问题归纳**：
> 1. **几何稀疏**：U18 几何管胖大，激光雷达稀疏，窄通道易误判
> 2. **记忆断层**：无跨任务长期记忆，每次都从零规划
> 3. **延迟失效**：证书过期，推理延迟让全局计划时空错位
> 4. **资源紧张**：感知算力、算力抢占、GPU共享后端
>
> **解法构想**：
> - **激光雷达元素**：离线建图 → 在线伪LiDAR → 观测融合 → 稀疏/稠密自适应
> - **长程任务分解**：目标分割 → 记忆索引 → 递进式规划 → 子目标缓存
> - **长期记忆机制**：记忆压缩 → 衰减模型 → 时效约束 → 知识检索
> - **闭环校准**：几何 ↔ 记忆 ↔ 延迟 三角校准
>
> ---
>
> **形式化定义**：
>
> 定义 1（伪激光雷达距离像）：给定相机内外参 $(K, T_{cam}^{world})$ 与单目深度 $D_t$，结合已知 EE 位姿 $T_{ee}^{world}$，构造点云 $\mathcal{P}_t = \{(\hat{p}_i, \Sigma_i^p, c_i)\}_{i=1}^N$，其中 $\hat{p}_i = \pi^{-1}(u_i, v_i, D_t)$，置信 $c_i \in [0,1]$。
>
> 定义 2（记忆增强规划）：目标 $\mathcal{T}$ 通过分解 $\mathcal{T} = \{t_1, t_2, ..., t_M\}$，每个子目标 $t_m$ 关联记忆条目 $M_m$。规划函数 $\Pi(t_m, \mathcal{M}_m)$ 输出局部轨迹 $\tau_m$。
>
> 定义 3（时效记忆）：记忆条目 $m_k = (t_{key}, \phi_k, \delta_k, \gamma_k, \omega_k)$，其中 $\gamma_k$ 为时效因子，$\omega_k$ 为置信度。时效模型 $\omega_k(t) = \omega_k^0 \cdot e^{-\lambda(t-t_{key})}$。
>
> 定义 4（净证书半径）：$r_{net} = r_{geo} + r_{time}(\Delta) + r_{memory}(age)$，其中 $r_{time}$ 随延迟 $\Delta$ 增大，$r_{memory}$ 随记忆年龄 $age$ 增大。
>
> **算法框架**：
> 1. 初始化：离线建图 $\mathcal{M}_0$ → 记忆库初始化
> 2. 目标分解：$\mathcal{T} \rightarrow \{t_1, ..., t_M\}$，索引记忆 $\mathcal{M}$
> 3. 伪LiDAR生成：$\mathcal{P}_t \rightarrow \mathcal{R}_t(\theta)$（距离像）
> 4. 记忆检索：$\mathcal{M} \uplus \{m_{recent}\}$ → 融合几何
> 5. 延迟建模：$\Delta \mapsto H_{eff}$，$r_{net}(\Delta, age)$
> 6. 净管收敛：最小化 $r_{net}$ 在截止期约束下
> 7. 递归规划：$\tau_1, ..., \tau_M$，记忆更新
>
> ---
>
> **风险**：记忆检索误导、伪LiDAR稀疏导致几何盲区、延迟下记忆与感知时钟不同步。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v19 · MEM-LASER-ARCH (创新点清单 v1)

## 0. 算法总览：记忆增强激光架构

**核心思想**：把「激光雷达」、「长程任务」、「长期记忆」三元素统一为「记忆锚定的稀疏几何管线」。激光雷达提供稀疏但高置信的几何锚点；长程任务通过记忆索引实现分解；长期记忆存储、检索并时效衰减。三者协同最小化 **净证书半径** $r_{net}$。

```
任务入口 → 记忆增强分解器 → 伪激光雷达几何引擎 → 时效记忆融合器 → 延迟感知规划器 → 证书生成 → 执行器
     ↑           ↓                    ↓                     ↓                    ↓
  目标库      子目标缓存          稀疏锚点集           衰减记忆           净管收敛
```

## 1. I41 LASER-Geo 伪激光雷达几何引擎 ★ 新增

**动机**：激光雷达提供稀疏但度量准确的几何。系统无激光，唯有 RGB+单目深度。利用 EE 位姿变化产生视角基线，合成「伪激光雷达」。

**形式化**：
- 视图集合 $\mathcal{V} = \{(T_{cam}^{(i)}, c^{(i)})\}_{i=1}^M$
- 三角化距离 $d_{ij} = \frac{b \cdot f}{Z}$，其中 $b$ 为基线
- 稀疏锚点集 $\mathcal{A} = \{a_j \in \mathbb{R}^3 : d(a_j, \mathcal{obstacle}) < \tau\}$
- 置信融合 $c_j = \frac{1}{1 + e^{-\beta(d_{conf} - \mu)}}$

**算法步骤**：
1. 收集 $M$ 次独立视角（EE 位姿变化 ≥ 5° 基线）
2. 对 RGB-D 配对做稀疏三角化 → 稀疏点云 $\mathcal{P}$
3. 点云下采样 + 法向估计 → 锚点集 $\mathcal{A}$
4. 锚点聚类 → 距离像 $\mathcal{R}(\theta) = [\underline{r}(\theta), \overline{r}(\theta)]$
5. 各向异性半径：$r^\parallel = \sigma_\parallel + \epsilon_{pred}$，$r^\perp = \kappa \cdot r^\parallel$

**复杂度**：$O(M \cdot N \log N)$，$M \leq 10$，实时 < 5ms。

## 2. I42 MEM-Decom 记忆增强长程任务分解器 ★ 新增

**动机**：长程任务 (> 20 步) 计算成本高，规划失败率随路径长度指数增长。人类通过记忆把「从厨房到卧室」拆成「厨房→走廊→卧室」。

**形式化**：
- 记忆索引 $\mathcal{M} = \{m_k = (t_{key}, \phi_k, \delta_k, \gamma_k, \omega_k)\}$
- 相似度 $s(m_i, m_j) = \cos(\phi_i, \phi_j) \cdot \omega_i \cdot \omega_j$
- 分解策略：$\arg\max_{\{S_k\}} \sum s(m_k, m_{child})$

**算法步骤**：
1. 构建记忆库：历史轨迹 → 子目标 → 几何约束 → 置信度
2. 目标查询：$\mathcal{T}$ → 最近邻记忆 $\{m_{k_1}, ..., m_{k_n}\}$
3. 分解决策：若 $s(m_{k_1}, \mathcal{T}) > \tau_{split}$，则 $\mathcal{T} = m_{k_1} \oplus \text{local\_plan}$
4. 递归下沉：直至子目标路径 < 10 步

**复杂度**：检索 $O(\log |M|)$，分解 $O(k)$。

## 3. I43 MEM-Fusion 记忆几何融合器 ★ 新增

**动机**：记忆中存储的子目标轨迹可能与当前几何不符（物体搬动、动态障碍）。需要把记忆「解缠」成当前几何。

**形式化**：
- 记忆冲突 $C = \{m_k : \mathrm{dist}(m_k, \mathcal{R}) > \delta_{conflict}\}$
- 融合权重 $w_k = \omega_k \cdot \exp(-\eta \cdot \mathrm{dist}(m_k, \mathcal{R}))$
- 融合轨迹 $\tau = \sum w_k \cdot \tau_k / \sum w_k$

**算法步骤**：
1. 检测冲突：$\mathcal{R}$ 与 $\mathcal{M}$ 的距离 > 阈值
2. 计算权重：距离越远，权重指数衰减
3. 轨迹重写：$\tau_{new} = \mathrm{RH-STP}(\mathcal{R} \cup \mathcal{M}_{safe})$

**复杂度**：$O(H \cdot |C|)$。

## 4. I44 NET-Radius 净证书半径计算器 ★ 新增

**动机**：U18 几何管保守，延迟证书过期。需要统一度量「几何误差 + 延迟误差 + 记忆年龄误差」的总风险。

**形式化**：
$$r_{net} = \underbrace{r_{geo}(\mathcal{R})}_{\text{几何}} + \underbrace{\epsilon_{time}(\Delta)}_{\text{延迟}} + \underbrace{\epsilon_{mem}(age)}_{\text{记忆}}$$

其中：
- $r_{geo} = \max(r^\parallel, r^\perp) \cdot (1 + e_{geo}/\tau_{geo})$
- $\epsilon_{time}(\Delta) = v_{max} \cdot \Delta + \frac{1}{2}a_{max}\Delta^2$
- $\epsilon_{mem}(age) = \lambda_{mem} \cdot age \cdot r_{free}$

**算法步骤**：
1. 测量 $\Delta$，查延迟分桶 → $\epsilon_{time}$
2. 查记忆条目年龄 → $\epsilon_{mem}$
3. 计算 $r_{net}$，若 $r_{net} > r_{threshold}$，缩减 $H$ 或重规划

**复杂度**：$O(1)$，< 0.1ms。

## 5. I45 MEM-Updater 记忆持久化更新器 ★ 新增

**动机**：记忆需要持久化、衰减、版本化。确保记忆随时间衰减，不再误导。

**形式化**：
- 衰减模型：$\omega(t) = \omega_0 \cdot e^{-\lambda(t-t_{create})}$
- 更新规则：若 $\mathrm{success}(m_k)$，则 $\omega_k \leftarrow \min(1, \omega_k + \alpha)$
- 淘汰规则：$\omega_k < \tau_{expire}$ → 移入「历史」档

**算法步骤**：
1. 每 10 帧更新所有记忆置信度
2. 成功规划 → 记忆 $\omega_k \uparrow$
3. 失败/冲突 → 记忆 $\omega_k \downarrow$
4. 周期性压缩：稀疏记忆 → 聚类概要

**复杂度**：$O(|\mathcal{M}|)$，< 1ms。

## 6. 规格契约（继承 U18 + 新增 4 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_GEO_L | $\square(\mathrm{navigable}(\tau) \rightarrow \mathrm{dist}(\tau, \mathcal{R}) < r_{net})$ | 轨迹必须在净管内 |
| φ_SPLIT | $\square(\mathrm{splittable}(\mathcal{T}) \leftrightarrow \exists m_k : s(m_k, \mathcal{T}) > \tau_{split})$ | 长程任务可分解当记忆相似 |
| φ_MEM_AGE | $\square(\mathrm{execute}(m_k) \rightarrow \omega_k(t) > \tau_{active})$ | 只有活跃记忆可用 |
| φ_NET_RAD | $\square(\mathrm{Cert} \rightarrow r_{net} \le r_{max})$ | 证书净半径上限 |
| φ_LAT | 继承 U18 $φ_{LAT_1}, φ_{LAT_2}$ | 延迟门 |
| φ_GUARD | 继承 U18 $φ_{GUARD}$ | 总体安全 |

## 7. 实验设计 E-U19

| 门 | 指标 | 阈值 |
|---|---|---|
| E46 | 伪激光雷达锚点覆盖率（3m 范围内） | ≥ 60% |
| E47 | 记忆检索精准率 @10 步 | ≥ 85% |
| E48 | 记忆冲突检测 F1 分 | ≥ 0.9 |
| E49 | 净管半径收敛率（U18 相对） | ≥ 20% 收紧 |
| E50 | 长程任务（>5m）成功率 | ≥ 80% |
| E51 | 记忆持久化 100 轮后置信衰减 | < 30% |
| E52 | 端到端延迟 p99（含记忆） | ≤ 180ms |
| E53 | 记忆+几何+延迟总算力 | < 15% 额外 |

## 8. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R95 记忆误导 | 规划绕远/撞 obstacle | 中 | φ_MEM_AGE 门控 + 冲突检测 |
| R96 伪LiDAR稀疏 | 几何盲区漏判 | 中-高 | 主动扫描 + 记忆补偿 |
| R97 延迟下记忆失效 | 证书过期 | 中 | 实时 $r_{net}$ 动态收敛 |
| R98 记忆版本冲突 | 轨迹冲突 | 低-中 | I43 融合器 + 冲突标记 |

## 9. 最值得押注

**I41-I45 记忆增强激光架构**：把激光雷达的几何锚定 + 记忆检索 + 延迟感知三元素融合，最小化 $r_{net}$，为长程任务提供可扩展、可持久、可时效校准的几何-记忆闭环。

**最大风险**：记忆检索误导——旧记忆在环境变更后仍被激活，导致规划轨迹冲突；若冲突检测不及时，可能在窄通道产生「记忆假设的障碍」与「当前几何的空隙」之间的错位，既违背记忆又违背几何。

---
<!-- ARTIFACT:END -->


<!-- IDEA:START -->
# 想法区 · U19（灵感词：激光雷达 / 长程任务 / 长期记忆）

> 灵感驱动研究循环 · 第 1 轮（2026-12-13）
>
> **直觉驱动**：想象你要规划一条从客厅走到客房的路径，但你需要搬过好几次东西——每次搬完都要重新规划。人类会用「记忆」先构思全局，再用「感知」局部调整。我们系统的痛点正是：**长程路径规划时，几何锚定缺失 + 记忆不可靠 + 推理延迟让全局计划瞬时失效**。
>
> **核心洞察**：激光雷达提供「全局几何真理」，但稀疏且需要主动扫描。长程任务需要「记忆辅助的分解」：把长期目标拆成可递归记忆的子目标。长期记忆不是简单缓存，而是带时效性的「知识库」——旧记忆过期要衰减，新经验要检索。
>
> ---
>
> **问题归纳**：
> 1. **几何稀疏**：U18 几何管胖大，激光雷达稀疏，窄通道易误判
> 2. **记忆断层**：无跨任务长期记忆，每次都从零规划
> 3. **延迟失效**：证书过期，推理延迟让全局计划时空错位
> 4. **资源紧张**：感知算力、算力抢占、GPU共享后端
>
> **解法构想**：
> - **激光雷达元素**：离线建图 → 在线伪LiDAR → 观测融合 → 稀疏/稠密自适应
> - **长程任务分解**：目标分割 → 记忆索引 → 递进式规划 → 子目标缓存
> - **长期记忆机制**：记忆压缩 → 衰减模型 → 时效约束 → 知识检索
> - **闭环校准**：几何 ↔ 记忆 ↔ 延迟 三角校准
>
> ---
>
> **形式化定义**：
>
> 定义 1（伪激光雷达距离像）：给定相机内外参 $(K, T_{cam}^{world})$ 与单目深度 $D_t$，结合已知 EE 位姿 $T_{ee}^{world}$，构造点云 $\mathcal{P}_t = \{(\hat{p}_i, \Sigma_i^p, c_i)\}_{i=1}^N$，其中 $\hat{p}_i = \pi^{-1}(u_i, v_i, D_t)$，置信 $c_i \in [0,1]$。
>
> 定义 2（记忆增强规划）：目标 $\mathcal{T}$ 通过分解 $\mathcal{T} = \{t_1, t_2, ..., t_M\}$，每个子目标 $t_m$ 关联记忆条目 $M_m$。规划函数 $\Pi(t_m, \mathcal{M}_m)$ 输出局部轨迹 $\tau_m$。
>
> 定义 3（时效记忆）：记忆条目 $m_k = (t_{key}, \phi_k, \delta_k, \gamma_k, \omega_k)$，其中 $\gamma_k$ 为时效因子，$\omega_k$ 为置信度。时效模型 $\omega_k(t) = \omega_k^0 \cdot e^{-\lambda(t-t_{key})}$。
>
> 定义 4（净证书半径）：$r_{net} = r_{geo} + r_{time}(\Delta) + r_{memory}(age)$，其中 $r_{time}$ 随延迟 $\Delta$ 增大，$r_{memory}$ 随记忆年龄 $age$ 增大。
>
> **算法框架**：
> 1. 初始化：离线建图 $\mathcal{M}_0$ → 记忆库初始化
> 2. 目标分解：$\mathcal{T} \rightarrow \{t_1, ..., t_M\}$，索引记忆 $\mathcal{M}$
> 3. 伪激光雷达生成：$\mathcal{P}_t \rightarrow \mathcal{R}_t(\theta)$（距离像）
> 4. 记忆检索：$\mathcal{M} \uplus \{m_{recent}\}$ → 融合几何
> 5. 延迟建模：$\Delta \mapsto H_{eff}$，$r_{net}(\Delta, age)$
> 6. 净管收敛：最小化 $r_{net}$ 在截止期约束下
> 7. 递归规划：$\tau_1, ..., \tau_M$，记忆更新
>
> ---
>
> **风险**：记忆检索误导、伪LiDAR稀疏导致几何盲区、延迟下记忆与感知时钟不同步。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v19 · MEM-LASER-ARCH (创新点清单 v1)

## 0. 算法总览：记忆增强激光架构

**核心思想**：把「激光雷达」、「长程任务」、「长期记忆」三元素统一为「记忆锚定的稀疏几何管线」。激光雷达提供稀疏但高置信的几何锚点；长程任务通过记忆索引实现分解；长期记忆存储、检索并时效衰减。三者协同最小化 **净证书半径** $r_{net}$。

```
任务入口 → 记忆增强分解器 → 伪激光雷达几何引擎 → 时效记忆融合器 → 延迟感知规划器 → 证书生成 → 执行器
     ↑           ↓                    ↓                     ↓                    ↓
  目标库      子目标缓存          稀疏锚点集           衰减记忆           净管收敛
```

## 1. I41 LASER-Geo 伪激光雷达几何引擎 ★ 新增

**动机**：激光雷达提供稀疏但度量准确的几何。系统无激光，唯有 RGB+单目深度。利用 EE 位姿变化产生视角基线，合成「伪激光雷达」。

**形式化**：
- 视图集合 $\mathcal{V} = \{(T_{cam}^{(i)}, c^{(i)})\}_{i=1}^M$
- 三角化距离 $d_{ij} = \frac{b \cdot f}{Z}$，其中 $b$ 为基线
- 稀疏锚点集 $\mathcal{A} = \{a_j \in \mathbb{R}^3 : d(a_j, \mathcal{obstacle}) < \tau\}$
- 置信融合 $c_j = \frac{1}{1 + e^{-\beta(d_{conf} - \mu)}}$

**算法步骤**：
1. 收集 $M$ 次独立视角（EE 位姿变化 ≥ 5° 基线）
2. 对 RGB-D 配对做稀疏三角化 → 稀疏点云 $\mathcal{P}$
3. 点云下采样 + 法向估计 → 锚点集 $\mathcal{A}$
4. 锚点聚类 → 距离像 $\mathcal{R}(\theta) = [\underline{r}(\theta), \overline{r}(\theta)]$
5. 各向异性半径：$r^\parallel = \sigma_\parallel + \epsilon_{pred}$，$r^\perp = \kappa \cdot r^\parallel$

**复杂度**：$O(M \cdot N \log N)$，$M \leq 10$，实时 < 5ms。

## 2. I42 MEM-Decom 记忆增强长程任务分解器 ★ 新增

**动机**：长程任务 (> 20 步) 计算成本高，规划失败率随路径长度指数增长。人类通过记忆把「从厨房到卧室」拆成「厨房→走廊→卧室」。

**形式化**：
- 记忆索引 $\mathcal{M} = \{m_k = (t_{key}, \phi_k, \delta_k, \gamma_k, \omega_k)\}$
- 相似度 $s(m_i, m_j) = \cos(\phi_i, \phi_j) \cdot \omega_i \cdot \omega_j$
- 分解策略：$\arg\max_{\{S_k\}} \sum s(m_k, m_{child})$

**算法步骤**：
1. 构建记忆库：历史轨迹 → 子目标 → 几何约束 → 置信度
2. 目标查询：$\mathcal{T}$ → 最近邻记忆 $\{m_{k_1}, ..., m_{k_n}\}$
3. 分解决策：若 $s(m_{k_1}, \mathcal{T}) > \tau_{split}$，则 $\mathcal{T} = m_{k_1} \oplus \text{local\_plan}$
4. 递归下沉：直至子目标路径 < 10 步

**复杂度**：检索 $O(\log |M|)$，分解 $O(k)$。

## 3. I43 MEM-Fusion 记忆几何融合器 ★ 新增

**动机**：记忆中存储的子目标轨迹可能与当前几何不符（物体搬动、动态障碍）。需要把记忆「解缠」成当前几何。

**形式化**：
- 记忆冲突 $C = \{m_k : \mathrm{dist}(m_k, \mathcal{R}) > \delta_{conflict}\}$
- 融合权重 $w_k = \omega_k \cdot \exp(-\eta \cdot \mathrm{dist}(m_k, \mathcal{R}))$
- 融合轨迹 $\tau = \sum w_k \cdot \tau_k / \sum w_k$

**算法步骤**：
1. 检测冲突：$\mathcal{R}$ 与 $\mathcal{M}$ 的距离 > 阈值
2. 计算权重：距离越远，权重指数衰减
3. 轨迹重写：$\tau_{new} = \mathrm{RH-STP}(\mathcal{R} \cup \mathcal{M}_{safe})$

**复杂度**：$O(H \cdot |C|)$。

## 4. I44 NET-Radius 净证书半径计算器 ★ 新增

**动机**：U18 几何管保守，延迟证书过期。需要统一度量「几何误差 + 延迟误差 + 记忆年龄误差」的总风险。

**形式化**：
$$r_{net} = \underbrace{r_{geo}(\mathcal{R})}_{\text{几何}} + \underbrace{\epsilon_{time}(\Delta)}_{\text{延迟}} + \underbrace{\epsilon_{mem}(age)}_{\text{记忆}}$$

其中：
- $r_{geo} = \max(r^\parallel, r^\perp) \cdot (1 + e_{geo}/\tau_{geo})$
- $\epsilon_{time}(\Delta) = v_{max} \cdot \Delta + \frac{1}{2}a_{max}\Delta^2$
- $\epsilon_{mem}(age) = \lambda_{mem} \cdot age \cdot r_{free}$

**算法步骤**：
1. 测量 $\Delta$，查延迟分桶 → $\epsilon_{time}$
2. 查记忆条目年龄 → $\epsilon_{mem}$
3. 计算 $r_{net}$，若 $r_{net} > r_{threshold}$，缩减 $H$ 或重规划

**复杂度**：$O(1)$，< 0.1ms。

## 5. I45 MEM-Updater 记忆持久化更新器 ★ 新增

**动机**：记忆需要持久化、衰减、版本化。确保记忆随时间衰减，不再误导。

**形式化**：
- 衰减模型：$\omega(t) = \omega_0 \cdot e^{-\lambda(t-t_{create})}$
- 更新规则：若 $\mathrm{success}(m_k)$，则 $\omega_k \leftarrow \min(1, \omega_k + \alpha)$
- 淘汰规则：$\omega_k < \tau_{expire}$ → 移入「历史」档

**算法步骤**：
1. 每 10 帧更新所有记忆置信度
2. 成功规划 → 记忆 $\omega_k \uparrow$
3. 失败/冲突 → 记忆 $\omega_k \downarrow$
4. 周期性压缩：稀疏记忆 → 聚类概要

**复杂度**：$O(|\mathcal{M}|)$，< 1ms。

## 6. 规格契约（继承 U18 + 新增 4 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_GEO_L | $\square(\mathrm{navigable}(\tau) \rightarrow \mathrm{dist}(\tau, \mathcal{R}) < r_{net})$ | 轨迹必须在净管内 |
| φ_SPLIT | $\square(\mathrm{splittable}(\mathcal{T}) \leftrightarrow \exists m_k : s(m_k, \mathcal{T}) > \tau_{split})$ | 长程任务可分解当记忆相似 |
| φ_MEM_AGE | $\square(\mathrm{execute}(m_k) \rightarrow \omega_k(t) > \tau_{active})$ | 只有活跃记忆可用 |
| φ_NET_RAD | $\square(\mathrm{Cert} \rightarrow r_{net} \le r_{max})$ | 证书净半径上限 |
| φ_LAT | 继承 U18 $φ_{LAT_1}, φ_{LAT_2}$ | 延迟门 |
| φ_GUARD | 继承 U18 $φ_{GUARD}$ | 总体安全 |

## 7. 实验设计 E-U19

| 门 | 指标 | 阈值 |
|---|---|---|
| E46 | 伪激光雷达锚点覆盖率（3m 范围内） | ≥ 60% |
| E47 | 记忆检索精准率 @10 步 | ≥ 85% |
| E48 | 记忆冲突检测 F1 分 | ≥ 0.9 |
| E49 | 净管半径收敛率（U18 相对） | ≥ 20% 收紧 |
| E50 | 长程任务（>5m）成功率 | ≥ 80% |
| E51 | 记忆持久化 100 轮后置信衰减 | < 30% |
| E52 | 端到端延迟 p99（含记忆） | ≤ 180ms |
| E53 | 记忆+几何+延迟总算力 | < 15% 额外 |

## 8. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R95 记忆误导 | 规划绕远/撞 obstacle | 中 | φ_MEM_AGE 门控 + 冲突检测 |
| R96 伪LiDAR稀疏 | 几何盲区漏判 | 中-高 | 主动扫描 + 记忆补偿 |
| R97 延迟下记忆失效 | 证书过期 | 中 | 实时 $r_{net}$ 动态收敛 |
| R98 记忆版本冲突 | 轨迹冲突 | 低-中 | I43 融合器 + 冲突标记 |

## 9. 最值得押注

**I41-I45 记忆增强激光架构**：把激光雷达的几何锚定 + 记忆检索 + 延迟感知三元素融合，最小化 $r_{net}$，为长程任务提供可扩展、可持久、可时效校准的几何-记忆闭环。

**最大风险**：记忆检索误导——旧记忆在环境变更后仍被激活，导致规划轨迹冲突；若冲突检测不及时，可能在窄通道产生「记忆假设的障碍」与「当前几何的空隙」之间的错位，既违背记忆又违背几何。

---
<!-- ARTIFACT:END -->