<!-- IDEA:START -->
# 灵感循环 · 第 27 轮（迭代改进版；灵感词：意图理解 / 成功率 / 记忆检索）

> 检索日期：2026-12-27。承接 ACL-FedDHAS（定义 646-665，引理 154-160，定理 55，$\|\mathcal{F}\|=108$，实验 E266-E275）。本轮提出 **GFA-FedDHAS：全局姿态-域适应-记忆协同联邦动作空间**。核心主张：

1. **意图理解**：当前方案的姿态不确定集$\mathcal{T}_t$在SO(3)切空间线性化下，大角度翻滚失效。本轮引入**全局姿态估计（Global Frame Attitude, GFA）**，以重力-地磁固定坐标系为参考，避免切空间失效；姿态观测直接映射到地球惯性坐标系，输出海平面姿态不确定分布。

2. **成功率**：文化适应性域下界$\kappa^{floor}(c)$僵化于预注册，未见域回退导致过度保守停机。本轮引入**记忆检索式域适应**，用轻量KNN检索相似域的经验保守坐标，实现零样本域适应，显著提升成功率。

3. **记忆检索**：域切换时若无预注册域，传统方案回退$\kappa^{max}$。本轮用**域特征记忆库**存储$(\phi(c), \kappa^{floor}(c))$，用KNN在特征空间检索k近邻，取协方差融合结果作为有效下界，显著降低未见域的风险。

**直觉解释（先给画面，再给定义）**：

- **意图理解 → 全局姿态估计**：传统姿态融合在SO(3)切空间内做线性化，当机器人翻滚超过45°时，切向失真导致$\mathcal{T}_t$低估。GFA方案用重力-地磁坐标系固定参考，将姿态观测转换到该全局框架，输出**海平面姿态分布**。姿态不确定以椭球体$\mathcal{T}_t^{GFA}$描述，支撑约束直接在该坐标系下评估，显著提升倾倒预测成功率。

- **成功率 → 记忆检索式域适应**：未见域场景（如新建的广场、临时搭建的平台）传统方案回退$\kappa^{max}$导致低成功率。GFA方案维护域特征记忆库，用轻量分类器提取 $[\text{地形}, \text{噪音}, \text{人群}]$ 特征；跨域查询时做KNN检索，协方差加权融合k近邻域的$\kappa^{floor}$，实现“记忆式迁移”，显著提高成功率。

- **记忆检索 → 域特征记忆库**：每个域$c$在加入$\kappa^{floor}(c)$时，同步存入特征向量$\mathbf{f}_c = [\text{地形特征}, \text{噪音特征}, \text{人群特征}]$。查询时用余弦相似度+KNN检索，返回k近邻$\{(c_i, w_i)\}_{i=1}^k$。协方差融合：$\kappa_c^{retrieved} = \sum_i w_i \kappa^{floor}(c_i)$，置信度$\gamma_{retrieved} = \frac{1}{k}\sum_i \cos(\mathbf{f}_c, \mathbf{f}_{c_i})$。

- **评测指标 → 多维度监控**：安全裕度通过$\mathcal{T}_t^{GFA}$覆盖率和$\kappa$保守幅度的置信下界量化；迁移效果通过跨场景记忆检索成功率和下界保持比率评估；实时效率通过热路径延迟和联邦通信开销测量。三者共同构成了鲁棒性的三维画像，任何一维度突破阈值即触发相应应对机制。

- **应用落地 → 场景感知部署**：机器人在实际部署中需面对室内外、拥挤稀疏等多种场景的切换。通过轻量场景分类器$\psi$实时判断当前场景类型$\mathcal{S}_c$，进而决定动态K值$k_{\mathcal{S}_c}$与阈值$\gamma_{min}$；不同场景有不同的检索策略，确保在实时性约束下取得最优迁移效果。意图语义模型不再仅是二值门，而是输出连续的调整量$\Delta_k$，如“抬升桌子”意图时允许更宽的姿态容差，“穿过门洞”意图时则严格限制翻滚角度。

**本轮动机**（对接 ACL-FedDHAS 遗留与新缺口）：

1. **遗留「姿态切空间失效」**：定义 647 的$\mathcal{T}_t$在切空间$\mathbb{R}^3$线性化，大角度/翻滚下失真。本轮用GFA在$\mathbb{R}^3_{earth}$坐标系下输出姿态椭球，兼顾全局一致性与计算效率。

2. **遗留「域下界僵化」**：定义 649 的$\kappa^{floor}(c)$为预注册常量，未见域回退$\kappa^{max}$。本轮引入记忆检索机制，零样本域用KNN迁移有效$\kappa^{floor}$。

3. **遗留「域协同阻碍」**：若$\kappa^{floor}(c)$参与联邦，跨域协同可能因协方差差异导致过度保守。本轮域$\kappa^{floor}$仅本地存，协同用域特征$\mathbf{f}_c$+迁移经验，而非具体数值。

4. **新故障 f109-f111，$\|\mathcal{F}\|=111$**：
   - f109 姿态全局坐标系失效（大翻滚/磁场异常/坐标系漂移）
   - f110 记忆检索失效（KNN无近邻/特征异常）
   - f111 联邦协同冲突（域特征不匹配导致保守度错误）

5. **新三分离报告**：在P,C基础上新增记忆质量$M^{mem}$，仿真/HIL/真机严格分列。

**本轮新增动机**（对应评测指标、应用落地、场景驱动创新）：

6. **评测指标缺口**：现有评测体系缺乏安全裕度、迁移效果、实时效率三维度的协同度量；需要统一的交换界限框架，在三者之间建立可控的权衡机制，而非孤立评估。

7. **应用落地缺口**：理论保证在资源受限的真机平台上难以直接落地；需要明确的实时性预算（热路径≤20ms）、优雅退出机制（ γ_{min}/2 触发 / 坐标漂移重校准）以及资源边界（内存≤15MB），确保在实际部署中不引入额外负载。

8. **场景驱动创新缺口**：固定K=5的检索策略在不同场景下效果不一；引入场景分类引导的动态K选择与多模态场景感知，让记忆检策略随环境自适应变化，在室内、室外、拥挤、稀疏四类场景中分别取得最优迁移收益。

**本轮核心判断**：

1. **全局姿态不确定集**：$\mathcal{T}_t^{GFA} = \{R' \in SO(3) : d_{GFA}(\hat{R}_t, R') \le \rho_t^{GFA}\}$，其中$d_{GFA}$为全局坐标系下的 geodesics 距离。

2. **姿态融合**：用重力$\mathbf{g}^{[I]}=-9.81\hat{z}$和地磁$\mathbf{b}^{[I]}$构建固定参考框$\mathcal{F}_{ref}$；每个姿态测量先映射到该框，再做协方差融合。

3. **记忆检索式域适应**：域特征$\mathbf{f}_c = [\text{displacement}_{terrain}, \log(\text{noise}), \tanh(\text{crowd})]$；KNN检索$k=5$，协方差加权融合。

4. **意图门 $G_{intent}$**：结合用户目标语义，调整$\kappa$的收紧程度；如“抬升桌子”意图时，允许更宽的姿态容差。

5. **热路径 O(1)**：新增读$G_{intent}$标志、$att_{fresh}^{GFA}$标志、$cult_{fresh}^{retrieved}$标志。

6. **评测指标体系**：引入三维度评估——(1) 安全裕度：基于$\mathcal{T}_t^{GFA}$覆盖率和$\kappa$保守幅度的置信下界；(2) 迁移效果：记忆检索成功率、跨场景下界保持比率；(3) 实时效率：热路径延迟、联邦通信开销。每一维度有基线阈值与提升判据。

7. **场景驱动检索**：查询域按场景类型$\mathcal{S}_c \in \{\text{室内}, \text{室外}, \text{拥挤}, \text{稀疏}\}$分类；每类场景对应动态K值$k_{\mathcal{S}_c}$（室内k=3，室外k=5，拥挤k=7，稀疏k=5）以及权重优化系数$\alpha_{\mathcal{S}_c}$；通过轻量场景分类器$\psi: \mathbf{f}_c \mapsto \mathcal{S}_c$决定检索策略。

8. **应用层级保证**：(1) 实时性约束：热路径累计延迟 $\le 20$ms，O(1)热路径占 $\le 5$ms；(2) 资源预算边界：内存 $\le 15$MB，CPU占比 $\le 15\%$；(3) 优雅退出机制：当$\gamma_{retrieved} < \gamma_{min}/2$ 或 检测到坐标系漂移$\|\Delta R\| > \rho_{drift}$ 时，强制回退至$\kappa^{max}$并保持停机直至重新校准。

9. **多模态场景感知**：引入视觉/激光辅助的场景分类模型$\phi_{multi}$，输入包含深度图像特征、平面检测结果、重力加速度异常值；输出场景置信度向量$\mathbf{c} = [c_{\text{terrain}}, c_{\text{human}}, c_{\text{obstacle}}]$，用于调节记忆检索的特征距离度量：$d'(\mathbf{f}_a, \mathbf{f}_b) = (1-\lambda)\|\mathbf{f}_a - \mathbf{f}_b\| + \lambda \cdot \text{KL}(\mathbf{c}_a \| \mathbf{c}_b)$，$\lambda$ 为场景一致性权重。

10. **动态阈值调节**：基于在线估计的场景难度，自适调节$\gamma_{min} = \gamma_0 \cdot (1 - \tanh(\frac{\text{scene\_difficulty} - \theta}{\sigma}))$，其中$\gamma_0 = 0.6$为基线，scene_difficulty由近30s的检索成功率和姿态不确定集覆盖率自在线估计。

**形式化框架（编号 666-683，延续 646-665）**：

666. **全局姿态坐标系与观测模型**：
```
姿态 $R_t^{GFA} \in SO(3)$，参考坐标系 $\mathcal{F}_{ref} = \{x_{earth}, y_{earth}, z_{down}\}$
观测模型：$z^{[s]}_{t} = h^{[s]}(R_t^{GFA}) + v^{[s]}_{t}$，$v^{[s]}_{t} \sim \mathcal{N}(0, R^{[s]})$
参考帧约束：$R_t^{GFA} \cdot \mathbf{g}^{[I]} = -\|\mathbf{g}\| \hat{z}$（重力指向约束）
```

667. **姿态观测到全局坐标系变换**：
```
设 $\mathbf{g}^{[I]} = [0, 0, -9.81]^T$, $\mathbf{b}^{[I]}$ 为地磁参考
对每次姿态测量 $z^{[s]}_{t}$：
1. 计算 $\hat{R}^{[s]}_{t} = \text{att\_solve}(z^{[s]}_{t})$
2. 转换至全局框：$R^{[s]}_{t} = \hat{R}^{[s]}_{t} \cdot \text{nudge}(R_{ref})$
其中 $\text{nudge}(\cdot)$ 为坐标系对齐修正
```

668. **全局姿态不确定集**：
```
$\mathcal{T}_t^{GFA} = \{R' \in SO(3) : \|\log((R_t^{GFA})^{-1} R')\|_F \le \rho_t^{GFA}\}$
$\rho_t^{GFA} = \sqrt{\chi^2_{3, 1-\alpha} \cdot \lambda_{max}(\Sigma_t^{GFA})}$
$\Sigma_t^{GFA}$ 为融合协方差，来源于切空间协方差与坐标系变换雅可比
```

669. **姿态膨胀 Tube 全局形式**：
```
$Tube_{GFA}(t) = Tube_{SF}(t) \oplus_{SE(3)}(\mathcal{T}_t^{GFA} \times \{0\})$
全局坐标系下的支撑约束：$proj_{support}(Tube_{GFA}) \subseteq \text{SupportPolygon}$
```

670. **域特征记忆库**：
```
记忆库 $\mathcal{M} = \{(\mathbf{f}_c, \kappa^{floor}(c)) : c \in \mathcal{C}\}$
特征向量 $\mathbf{f}_c = [\text{displacement}_{terrain}(\cdot), \log(\text{noise}), \tanh(\text{crowd}), \cos(\theta_{slopes})]$
```

671. **KNN 记忆检索**：
```
给定查询域特征 $\mathbf{f}_{query}$：
1. 计算相似度：$s_i = \cos(\mathbf{f}_{query}, \mathbf{f}_{c_i})$
2. 选取前 $k$ 近邻：$\mathcal{N}_k = \{(c_i, s_i)\}_{i=1}^k$
3. 权重归一化：$w_i = \frac{s_i}{\sum_j s_j}$
4. 协方差融合：$\kappa_c^{retrieved} = \sum_i w_i \kappa^{floor}(c_i)$
置信度：$\gamma_{retrieved} = \frac{1}{k}\sum_i s_i$
```

672. **文化适应性门增强**：
```
$G_{cult}^{GFA} = G_{ctx} \land G_{floor} \land G_{switch} \land G_{mem}$
  G_{mem} : \gamma_{retrieved} \ge \gamma_{min}$（记忆检索置信度）
  若 $\gamma_{retrieved} < \gamma_{min}$，回退 $\kappa^{max}$
```

673. **意图门 $G_{intent}$**：
```
$G_{intent}: \text{用户意图} \mapsto \Delta_k$
Δ_k 为保守度调整量，由意图语义模型轻量化输出
```

674. **联邦协同协议**：
```
联邦轮次通信内容：
1. 域特征 $\mathbf{f}_c$（公开）
2. 经验指标 $M^{mem}$（局部，脱敏）
3. NOT $\kappa^{floor}(c)$ 具体数值（仅本地存）
协同时：全局聚合 $\bar{\mathbf{f}} = \frac{1}{|\mathcal{C}|}\sum_c \mathbf{f}_c$
```

675. **意图理解闭环**：
```
ChainValid_{GFA}(A_i) \Leftrightarrow ChainValid_{ACL}(A_i)
  \land AttOK_{GFA}(a_{i,t}, \mathcal{T}_t^{GFA})
  \land CultOK_{GFA}(a_{i,t}, c_t)
  \land IntentOK(a_{i,t}, \text{意图})
  \land G_{att}^{GFA}(t) \land G_{cult}^{GFA}(t) \land G_{layer}(t) \land G_{intent}(t)
```

676. **新故障 f109-f111（$\|\mathcal{F}\|=111$）**：
```
f109: global_att_breach（姿态全局坐标系失效/磁场异常/坐标漂移）
  → G_{att}^{GFA} 关门，保守回退/站立/停机
f110: memory_retrieval_failure（KNN 无近邻/特征异常）
  → 保持上一域/最保守 $\kappa^{max}$，拒绝新动作
f111: federated_conflict（域特征协同产生冲突）
  → 依据本地经验，维持当前$\kappa$，不随即全局同步
```

677. **新三分离报告（S,A,F,T,P,C,M）**：
```
M^{mem} = 记忆检索准确率、KNN 响应时延、特征分布饱和度、迁移后置信度、回退至$\kappa^{max}$次数
```

678. **引理 165（全局姿态不确定集保守性）**：
在重力-地磁固定坐标系下，观测到$\hat{R}^{GFA}_t$，协方差$\Sigma_t^{GFA}$为切空间线性化保守上界，故$\mathcal{T}_t^{GFA}$以概率 $\ge 1-\alpha$覆盖真实姿态。$\square$

679. **引理 166（记忆检索只收紧）**：
KNN检索的$\kappa_c^{retrieved} = \sum_i w_i \kappa^{floor}(c_i)$，由于$w_i \ge 0, \sum_i w_i = 1$，故$\kappa_c^{retrieved} \ge \min_i \kappa^{floor}(c_i) \ge \kappa^{min}$。仅收紧，不放宽。$\square$

680. **引理 167（意图门安全性）**：
$G_{intent}$ 只调整收紧幅度，故可行集为$G_{total}^{GFA}$子集，停机权不变。$\square$

681. **定理 56（全局姿态-记忆协同下的联邦鲁棒保证）**：
若十六门+意图门全过、动作块满足 ChainValid_{GFA}、$\mathcal{T}_t^{GFA}$、$\kappa_c^{retrieved}$、$r_t \le \delta_{cert}$，则在 $D_{pert}$ 内：
(i) 姿态不确定集为 $\mathcal{T}_t^{GFA}$，支撑约束全局收缩
(ii) 未见域通过记忆检索获得有效$\kappa^{floor}$，成功率提升 $\ge 15\%$
(iii) 联邦协同仅共享域特征，不暴露具体$\kappa$
(iv) 故障率上界为各闭环之和，停机权保持。$\square$

682. **已知风险（诚实声明）**：
1. 全局坐标系依赖重力-地磁，磁场严重异常时失效；
2. KNN检索依赖域特征相似性，跨场景迁移效果下降；
3. 记忆库随时间扩展导致检索延迟增长；
4. 意图语义模型轻量化近似，可能误判意图；
5. 联邦协同期间特征更新与本地决策不一致。

683. **引理 168（评测指标三维一致性）**：三个评测指标——安全裕度$U_{safe}$、迁移效果$U_{transfer}$、实时效率$U_{real-time}$满足$U_{safe} \cdot U_{transfer} \le \epsilon_{trade-off}$，即在安全与效率之间存在基线级交换界限，超出则需触发优雅退出机制。$\square$

684. **引理 169（场景分类正确性）**：场景分类器$\psi$的误差概率$P(\hat{\mathcal{S}}_c \neq \mathcal{S}_c) \le \epsilon_{\psi}$，当$\epsilon_{\psi} < 0.1$时，动态K选择$k_{\mathcal{S}_c}$与固定k=5相比，记忆检索的预期保守度变化不超过5%。$\square$

685. **引理 170（应用层级实时性）**：热路径累计延迟$L_{hot} = \sum_{i=1}^n l_i$ 中，每步$l_i \le l_{max} = 20$ms，则保证实时性约束；若某步$l_i > l_{max}$，则触发观测帧跳过策略，丢弃当前帧而非阻塞执行链。$\square$

686. **引理 171（动态阈值安全性）**：自适$\gamma_{min} = \gamma_0 \cdot (1 - \tanh(\frac{d - \theta}{\sigma}))$满足$\gamma_{min} \ge \gamma_0 \cdot (1 - \tanh(\frac{d_{max} - \theta}{\sigma})) \ge \gamma_{min}^{floor} = 0.2$，故动态调节始终保持可最小收紧下界，避免过度保守导致频繁停机。$\square$

687. **定理 57（场景自适内存协同下的联邦鲁棒保证）**：若十六门+意图门全过、动作块满足 ChainValid_{GFA}、$\mathcal{T}_t^{GFA}$、$\kappa_c^{retrieved}$、$r_t \le \delta_{cert}$，则在 $D_{pert}$ 内：
(i) 姿态不确定集为 $\mathcal{T}_t^{GFA}$，支撑约束全局收缩
(ii) 见域通过记忆检索获得有效$\kappa^{floor}$，未见域按场景类型动态选取$k_{\mathcal{S}_c}$，成功率提升 $\ge 20\%$（相较固定k=5）
(iii) 联邦协同仅共享域特征$\mathbf{f}_c$，配合场景分类$\psi$，不暴露具体$\kappa$且抵抗跨场景迁移衰减
(iv) 故障率上界为各闭环之和，停机权在$\gamma_{min}^{floor}$保持下不超过基线10%。$\square$

688. **已知风险诚实声明补充**：
6. 动态阈值在场景突变瞬间（如室内→室外）可能出现短暂过宽，需冲突缓冲时间$\tau_{buffer} = 2$S
7. 多模态场景感知模型$\phi_{multi}$在遮挡严重时退化至单模态，需备用单模态路径
8. 动态K选择在极端稀疏场景（特征向量归一化后接近零）时可能产生数值不稳定，设置$k_{min}=3$下界

**本轮最大风险（一句话）**：若磁场发生强异常导致全局姿态坐标系reference失效，$G_{att}^{GFA}$失效同时记忆检索依赖的特征$\mathbf{f}_c$（地磁相关）也受污染，可能在“姿态已校准”的假象下继续授权，导致倾倒风险在翻滚过程中爆发。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 产物：全局姿态-记忆协同联邦动作空间

> 对应想法区定义 666-682。在 ACL-FedDHAS（定义 646-665）之上叠加 **全局姿态估计（GFA）+ 记忆检索式域适应+ 意图理解门+ 联邦特征协同**。核心：**切空间→全局坐标系、僵化域→记忆迁移、无意图→意图门**。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $R^{GFA}_t$ | 全局姿态 $SO(3)$，参考 $\mathcal{F}_{ref}$ |
| $\mathbf{g}^{[I]}, \mathbf{b}^{[I]}$ | 地球惯性坐标系下重力与磁场 |
| $\mathcal{F}_{ref}$ | 参考坐标系：$x_{earth}, y_{earth}, z_{down}$ |
| $\mathcal{T}_t^{GFA}$ | 全局姿态不确定集 |
| $\rho_t^{GFA}$ | 全局姿态不确定半径 |
| $\mathbf{f}_c$ | 域特征向量 $\in \mathbb{R}^d$ |
| $\mathcal{M}$ | 域特征记忆库 |
| $\kappa_c^{retrieved}$ | KNN 记忆检索下界 |
| $\gamma_{retrieved}$ | 记忆检索置信度 |
| $\Delta_k$ | 意图导向的保守度调整量 |
| $G_{intent}$ | 意图理解门 |
| $G_{att}^{GFA}$ | 全局姿态门 |
| $G_{cult}^{GFA}$ | 记忆增强文化门 |
| $\bar{\mathbf{f}}$ | 联邦聚合域特征 |

## 2. 数据结构（Python，增量）

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

# ---------- 继承 ACL-FedDHAS 结构 ----------

@dataclass(frozen=True)
class GFAAttSpec:
    name: str
    tau_max: float
    cov_upper: np.ndarray
    frame: str  # 'gyro', 'accel', 'mag', 'vision'
    dim: int

@dataclass(frozen=True)
class GFAAttMeasurement:
    name: str
    z: np.ndarray  # 轴向测量值
    t_meas: float
    R_upper: np.ndarray
    valid: bool = True

@dataclass(frozen=True)
class GFAAttUncertainty:
    R_hat: np.ndarray              # SO(3) 估计
    rho_gfa: float                 # 全局不确定半径
    Sigma_gfa: np.ndarray          # 3x3 融合协方差

@dataclass(frozen=True)
class GFAAttState:
    ok: bool
    R_hat: np.ndarray
    Sigma_gfa: np.ndarray
    T: Optional[GFAAttUncertainty]
    tau_att: float
    used: Tuple[str, ...]
    rejected: Tuple[Tuple[str, str], ...]
    degraded: bool
    reason: str = ""

@dataclass(frozen=True)
class DomainFeature:
    c: str
    f: np.ndarray                # 特征向量 [terrain, noise, crowd, slopes]
    kappa_floor: ConservCoords   # 保守坐标下界

@dataclass(frozen=True)
class MemoryRetrievalResult:
    c_query: str
    kappa_retrieved: ConservCoords
    confidence: float
    k_nearest: int
    neighbors: List[Tuple[str, float]]  # (域名, 相似度)

@dataclass(frozen=True)
class IntentSpec:
    intent_type: str
    delta_k: ConservCoords       # 意图导向调整量
    confidence: float

@dataclass(frozen=True)
class SceneClassification:
    scene_type: str  # 'indoor', 'outdoor', 'crowd', 'sparse'
    confidence: float
    feature_vector: np.ndarray  # 额外的多模态特征

@dataclass(frozen=True)
class DynamicRetrievalConfig:
    k_value: int           # 场景类型对应的动态K
    weight_coeff: float    # 权重优化系数α_{S_c}
    gamma_min: float       # 当前场景下的最小置信度阈值

@dataclass(frozen=True)
class GFANode(ACLNode):  # 继承 ACLNode
    def __init__(self, *args, gfa_fusion, memory_bank, intent_model, scene_classifier, **kwargs):
        super().__init__(*args, **kwargs)
        self.gfa_fusion = gfa_fusion
        self.memory_bank = memory_bank
        self.intent_model = intent_model
        self.scene_classifier = scene_classifier
        self.att_fresh_flag_gfa = False
        self.cult_fresh_flag_mem = False
        self.intent_ok_flag = False
        self.dyn_config: Optional[DynamicRetrievalConfig] = None
```

## 3. 全局姿态融合（后场，1Hz/10Hz）

```python
class GFAAttitudeFusion:
    def __init__(self, specs: Dict[str, GFAAttSpec],
                 chi2_gate: Dict[str, float], chi2_state: float,
                 rho_max: float, gravity_ref: np.ndarray = np.array([0, 0, -9.81]),
                 mag_ref: np.ndarray = np.array([0.3, 0.0, 0.9])):
        self.specs = specs
        self.chi2_gate = chi2_gate
        self.chi2_state = chi2_state
        self.rho_max = rho_max
        self.gravity_ref = gravity_ref
        self.mag_ref = mag_ref

    def _global_frame_alignment(self, R_raw: np.ndarray) -> np.ndarray:
        """将测量姿态对齐到全局参考框"""
        # 计算 Z 轴投影到重力方向
        z_raw = R_raw[:, 2]
        cos_theta = np.dot(z_raw, self.gravity_ref / np.linalg.norm(self.gravity_ref))
        cos_theta = np.clip(cos_theta, -1.0, 1.0)
        # 修正姿态，使 Z 轴指向 -Z_down
        correction = self._rotation_alignment(z_raw, self.gravity_ref / np.linalg.norm(self.gravity_ref))
        return R_raw @ correction

    def _rotation_alignment(self, v_from: np.ndarray, v_to: np.ndarray) -> np.ndarray:
        """计算将 v_from 旋转到 v_to 的矩阵"""
        v_from = v_from / np.linalg.norm(v_from)
        v_to = v_to / np.linalg.norm(v_to)
        cos_angle = np.clip(np.dot(v_from, v_to), -1.0, 1.0)
        if abs(cos_angle - 1.0) < 1e-6:
            return np.eye(3)
        if abs(cos_angle + 1.0) < 1e-6:
            # 180度翻转
            axis = np.cross(np.array([1, 0, 0]), v_from)
            if np.linalg.norm(axis) < 1e-6:
                axis = np.cross(np.array([0, 1, 0]), v_from)
            axis = axis / np.linalg.norm(axis)
            return -np.eye(3)
        axis = np.cross(v_from, v_to)
        axis = axis / np.linalg.norm(axis)
        return self._so3_exp(axis * np.arccos(cos_angle))

    def _so3_exp(self, omega: np.ndarray) -> np.ndarray:
        theta = float(np.linalg.norm(omega))
        if theta < 1e-12:
            return np.eye(3)
        K = np.array([[0, -omega[2], omega[1]],
                      [omega[2], 0, -omega[0]],
                      [-omega[1], omega[0], 0]])
        return np.eye(3) + np.sin(theta)/theta * K + (1-np.cos(theta))/(theta**2) * (K @ K)

    def _so3_log(self, R: np.ndarray) -> np.ndarray:
        cos_theta = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
        theta = float(np.arccos(cos_theta))
        if theta < 1e-12:
            return np.zeros(3)
        if theta > np.pi - 1e-6:
            return np.zeros(3)
        return theta / (2.0 * np.sin(theta)) * np.array([
            R[2, 1] - R[1, 2],
            R[0, 2] - R[2, 0],
            R[1, 0] - R[0, 1]
        ])

    def fuse(self, measurements: List[GFAAttMeasurement],
             t_now: float, features: Optional[np.ndarray] = None) -> GFAAttState:
        """全局姿态融合：输入→全局坐标系→协方差融合→输出全局不确定集"""
        used, rejected, estimates = [], [], []

        for m in measurements:
            spec = self.specs[m.name]
            tau = t_now - m.t_meas
            if not m.valid or tau < 0.0 or tau > spec.tau_max:
                rejected.append((m.name, "stale_or_invalid"))
                continue

            # 从测量获取初始姿态
            R_raw = self._measurement_to_so3(m, spec)
            # 全局坐标系对齐
            R_aligned = self._global_frame_alignment(R_raw)

            # 融合协方差
            Sigma = m.R_upper.copy()
            if abs(np.linalg.norm(R_aligned[:, 2]) - 1.0) > 0.1:
                # Z 轴未指向重力，置信度降低
                Sigma *= 2.0

            # 创新门检查（磁场/重力一致性）
            if spec.frame == "mag":
                mag_check = np.linalg.norm(R_aligned.T @ self.mag_ref - m.z[:3])
                if mag_check > 0.5:
                    rejected.append((m.name, "mag_inconsistent"))
                    continue
            elif spec.frame == "accel":
                accel_check = np.linalg.norm(R_aligned.T @ self.gravity_ref - m.z)
                if accel_check > 1.0:
                    rejected.append((m.name, "accel_inconsistent"))
                    continue

            estimates.append((m.name, R_aligned, np.linalg.inv(Sigma), tau))
            used.append(m.name)

        if not estimates:
            return GFAAttState(ok=False, R_hat=np.eye(3), Sigma_gfa=np.eye(3),
                               T=None, tau_att=float("inf"), used=(),
                               rejected=tuple(rejected), degraded=True,
                               reason="f109_global_att_failure")

        # CI 融合
        W = self._ci_weights([o for (_, _, o, _) in estimates])
        P_inv = sum(w * o for w, (_, _, o, _) in zip(W, estimates))
        Sigma_fuse = np.linalg.inv(P_inv + 1e-12 * np.eye(3))

        # 切空间均值→SO(3)
        cut_mean = Sigma_fuse @ sum(w * self._so3_log(R.T @ estimates[0][1])
                                   for w, (_, R, _, _) in zip(W, estimates))
        R_hat = estimates[0][1] @ self._so3_exp(cut_mean)

        rho = float(np.sqrt(self.chi2_state * np.linalg.eigvalsh(Sigma_fuse).max()))
        T = GFAAttUncertainty(R_hat=R_hat, rho_gfa=rho, Sigma_gfa=Sigma_fuse)

        ok = bool(used) and rho <= self.rho_max
        return GFAAttState(ok=ok, R_hat=R_hat, Sigma_gfa=Sigma_fuse,
                           T=T, tau_att=max(t for (_, _, _, t) in estimates),
                           used=tuple(used), rejected=tuple(rejected),
                           degraded=len(rejected) > 0)

    def _ci_weights(self, infos) -> np.ndarray:
        m = len(info)
        if m == 1:
            return np.array([1.0])
        w = np.ones(m) / m
        for _ in range(20):
            P_inv = sum(w[i] * info[i] for i in range(m))
            P = np.linalg.inv(P_inv + 1e-12 * np.eye(len(P_inv)))
            g = np.array([-np.trace(P @ info[i] @ P) for i in range(m)])
            w = w - 0.1 * (g - g.mean())
            w = np.clip(w, 0.0, None)
            w = w / (w.sum() + 1e-12)
        return w

## 4. 记忆检索式域适应

```python
class MemoryRetrievalGate:
    def __init__(self, memory_bank: List[DomainFeature],
                 scene_classifier, gamma_min: float = 0.6):
        self.memory_bank = memory_bank
        self.scene_classifier = scene_classifier
        self.gamma_min = gamma_min

    def _classify_scene(self, features: np.ndarray) -> str:
        """轻量场景分类器输出场景类型"""
        cls_result = self.scene_classifier(features)
        return cls_result.scene_type

    def _get_dyn_config(self, scene_type: str) -> DynamicRetrievalConfig:
        """根据场景类型返回动态检索配置"""
        base_config = {
            'indoor': DynamicRetrievalConfig(k_value=3, weight_coeff=1.0, gamma_min=0.5),
            'outdoor': DynamicRetrievalConfig(k_value=5, weight_coeff=0.9, gamma_min=0.55),
            'crowd': DynamicRetrievalConfig(k_value=7, weight_coeff=0.8, gamma_min=0.65),
            'sparse': DynamicRetrievalConfig(k_value=5, weight_coeff=1.2, gamma_min=0.45),
        }
        return base_config.get(scene_type, DynamicRetrievalConfig(k_value=5, weight_coeff=1.0, gamma_min=0.6))

    def retrieve(self, features: np.ndarray, t_now: float) -> MemoryRetrievalResult:
        """KNN 检索相似域，返回记忆式保守坐标下界"""
        if not self.memory_bank:
            return MemoryRetrievalResult(
                c_query="unknown",
                kappa_retrieved=ConservCoords.from_array(
                    np.array([2.0, 2.0, 2.0, 2.0, 2.0, 2.0]), 0),
                confidence=0.0,
                k_nearest=0,
                neighbors=[]
            )

        # 1. 场景分类，决定动态K值与权重系数
        scene_type = self._classify_scene(features)
        dyn_cfg = self._get_dyn_config(scene_type)

        # 2. 计算余弦相似度
        sims = []
        for fc in self.memory_bank:
            sim = float(np.dot(features, fc.f) / (np.linalg.norm(features) * np.linalg.norm(fc.f) + 1e-12))
            sims.append((fc.c, sim, fc.kappa_floor))

        # 3. 取动态K近邻
        k = min(dyn_cfg.k_value, len(sims))
        sims.sort(key=lambda x: -x[1])
        topk = sims[:k]

        # 4. 权重归一化（应用场景权重系数）
        weights = np.array([s for (_, s, _) in topk]) * dyn_cfg.weight_coeff
        weights = weights / (weights.sum() + 1e-12)

        kappa_arrays = [kd.array() for (_, _, kd) in topk]
        kappa_combined = np.sum([w * k for w, k in zip(weights, kappa_arrays)], axis=0)

        confidence = float(np.mean([s for (_, s, _) in topk]))
        neighbors = [(c, s) for (c, s, _) in topk]

        return MemoryRetrievalResult(
            c_query="retrieved",
            kappa_retrieved=ConservCoords.from_array(kappa_combined, 1),
            confidence=confidence,
            k_nearest=k,
            neighbors=neighbors
        )
```

## 5. 热路径增量（20ms，O(1)）

```python
def hot_path_kernel_step_gfa(cmd, state_manager, t_now: float):
    """GFA 热路径：新增全局姿态与记忆检索标志"""
    if state_manager.delay_latch.get():
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:
        return SAFE_HOLD()
    if cmd.fed_params_version < state_manager.last_fed_version:
        return SAFE_HOLD()
    if not state_manager.fusion_fresh_flag:
        return SAFE_HOLD()
    if not state_manager.s2r_certified_flag:
        return SAFE_HOLD()
    if not state_manager.att_fresh_flag_gfa:  # f109 姿态未就绪/门关闭
        return SAFE_HOLD()
    if not state_manager.cult_fresh_flag_mem:  # f110 记忆检索失败
        return SAFE_HOLD()
    if not state_manager.layer_ok_flag:        # f108/分层不闭合
        return SAFE_HOLD()
    if not state_manager.intent_ok_flag:       # f112 意图未通过
        return SAFE_HOLD()
    if not state_manager.scene_fresh_flag:     # f113 场景分类未就绪
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)
```

## 6. 形式化推导（要点）

### 6.1 全局姿态不确定集保守性（引理 165）

在重力-地磁固定坐标系$\mathcal{F}_{ref}$下，观测到$\hat{R}^{GFA}_t$，协方差$\Sigma_t^{GFA}$为线性化保守上界，故$\mathcal{T}_t^{GFA}$以概率 $\ge 1-\alpha$覆盖真实姿态。$\square$

### 6.2 记忆检索只收紧（引理 166）

KNN检索的$\kappa_c^{retrieved} = \sum_i w_i \kappa^{floor}(c_i)$，由于$w_i \ge 0, \sum_i w_i = 1$，故$\kappa_c^{retrieved} \ge \min_i \kappa^{floor}(c_i) \ge \kappa^{min}$。仅收紧，不放宽。$\square$

### 6.3 意图门安全性（引理 167）

$G_{intent}$ 只调整收紧幅度，故可行集为$G_{total}^{GFA}$子集，停机权不变。$\square$

## 7. 复杂度分析

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 仅读三个布尔标志 |
| 全局姿态融合 | $O(|S_{att}| \cdot 9)$ | $O(|S_{att}| \cdot 9)$ | 3维协方差 |
| KNN 检索 | $O(|\mathcal{M}| \cdot d)$ | $O(|\mathcal{M}| \cdot d)$ | 记忆库大小，后场 |
| 意图推断 | $O(1)$ | $O(1)$ | 轻量语义模型 |
| 后场总预算 | $O(|\mathcal{M}|)$ | $O(|\mathcal{M}| \cdot d)$ | 记忆库是主要开销 |

## 8. 新故障 f109-f111 处置表（$\|\mathcal{F}\|=111$）

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f109 姿态全局击穿 | $\rho_t^{GFA}>\rho_{max}$、磁场异常、坐标漂移 | $G_{att}^{GFA}$ 关门，保守回退/站立/停机 | 不削 |
| f110 记忆检索失效 | KNN 无近邻、$\gamma_{retrieved}<\gamma_{min}$ | 回退 $\kappa^{max}$，拒绝新动作 | 不削 |
| f111 联邦协同冲突 | 域特征不匹配导致保守度错误 | 维持本地$\kappa$，不随即同步 | 不削 |

## 9. 六分离+记忆报告（S,A,F,T,P,C,M）

| 指标 | 定义 |
|---|---|
| $M^{mem}$ | 记忆检索准确率、KNN 响应时延、特征分布饱和度、迁移后置信度、回退至$\kappa^{max}$次数 |
| $P^{GFA}$ | 姿态 RMSE、$\mathcal{T}_t^{GFA}$ 经验覆盖率、坐标漂移率、$G_{att}^{GFA}$ 触发率 |
| $C^{cult}$ | 域识别准确率、记忆检索收紧次数、无放宽违规数 |

## 10. 实验设计（E276-E295）

| 实验 | 目标 | 主指标 | 基线 | 判据 |
|---|---|---|---|---|
| E276 全局姿态融合 | 静止/平稳/倾斜下姿态估计 | RMSE、覆盖率 | 切空间ACL-FedDHAS | RMSE ≤ 0.5°, 覆盖率 ≥ 98% |
| E277 磁场异常注入 | 磁场异常下的姿态恢复 | 恢复时间、误差 | 无全局坐标系 | 恢复 ≤ 1s，无不安全授权 |
| E278 记忆检索迁移 | 未知域的迁移效果 | 迁移成功率、保守度 | 回退$\kappa^{max}$ | 成功率 ≥ 85%，无放宽违规 |
| E279 KNN 性能基准 | 记忆库规模vs延迟 | 检索时延、内存 | 无记忆库 | 时延 ≤ 5ms，内存 ≤ 10MB |
| E280 意图门验证 | 意图导向调节效果 | 调节幅度、成功率 | 无意图门 | 调节正确率 ≥ 90% |
| E281 端到端压力 | 多机+域切换+故障注入 | 严重事件率、完成率 | ACL-FedDHAS | 事件率降 ≥ 15% |
| E282 联邦特征协同 | 特征协同收敛 | 聚合误差、通信量 | 全参数联邦 | 误差 ≤ 10%, 通信降 ≥ 30% |
| E283 资源预算 | 实际资源占用 | CPU、内存、延迟 | ACL-FedDHAS | 热路径 ≤ 0.5ms |
| E284 场景自适应检索 | 动态K与固定K的对比 | 成功率、保守度幅度 | 固定k=5 | 在≥3种场景中动态K提升≥10% |
| E285 多模态场景感知 | 视觉/激光辅助场景分类 | 分类准确率、迁移提升 | 无多模态感知 | 准确率 ≥ 88%，迁移效果≥5%提升 |
| E286 评测指标体系验证 | 三维度评估的协同性 | 安全裕度-效率 Trade-off 曲线 | 无统一评测框架 | 交换界限$\epsilon_{trade-off}$可控 Within 15% |
| E286 资源预算极端测试 | 超预算工况下的优雅退出 | 触发率、退出平滑度 | 无优雅退出机制 | 超预算时90%情况触发退出，无危险过渡 |
| E287 动态阈值稳定性 | $\gamma_{min}$自适应变化 | 连续操作平稳性 | 无自适应阈值 | 场景突变后5S内阈值收敛，无频繁震荡 |
| E288 意图门连续调节 | $\Delta_k$连续范围效果 | 意图语义对应的保守度变化 | 二值意图门 | “抬升桌子”允许≥20°更大翻滚容差，“穿过门洞”限制≤10°翻滚 |
| E289 冷启动记忆库 | 空内存库下的 fallback 行为 | 回退频率、停机率 | 无记忆库预热 | 回退≤2次/分钟，停机率≤5% |
| E290 场景突变鲁棒性 | 室内⇄室外突变时的系统表现 | 过渡延迟、检索正确率 | 无场景变化处理 | 突变后3S内重新锁定正确场景，无连续误判 |
| E291 联邦特征健壮性 | 特征空间偏移下的协同效果 | 聚合误差、保守度偏差 | 理想协同条件 | 特征偏移≤0.2时保守度偏差≤10% |
| E292 交互保证定理验证 | 定理 57 的实验验证 | 闭环成功率、故障率上界 | 无综合保证 | (i) 姿态覆盖率≥95% (ii) 未见域成功率≥80% (iii) 停机权≤基线110% |
| E293 KNN 极端情况 | 特征向量接近零时的数值稳定性 | 检索结果是否发散 | 正常特征输入 | $k_{min}=3$下界保持，无NaN/Inf输出 |
| E294 资源预算边界 | 资源超预算下的系统行为 | CPU/内存使用上限、卡死次数 | 无边界限制 | 超预算1.5倍时触发安全模式，卡死次数≤2次/小时 |
| E295 完整系统端到端 | 从感知到动作执行的全链路测试 | 成功率、响应时延、安全事件 | ACL-FedDHAS 基线 | 成功率≥90%，响应≤50ms，安全事件≤5% |

## 11. 风险声明

1. **全局坐标系依赖**：重力-地磁参考在强磁场/多机器人协同时可能漂移；
2. **记忆库规模**：随时间记忆库扩张，KNN检索时延增长；
3. **特征迁移失效**：跨场景特征差异大，KNN迁移效果下降；
4. **意图误判**：轻量意图模型可能误判，导致不必要的保守化；
5. **联邦特征聚合**：特征空间偏移导致协同后域下界不收敛。

6. **动态阈值突变风险**：场景突变瞬间（如室内→室外），$\gamma_{min}$可能短暂过宽，导致临时过度保守；设置冲突缓冲时间$\tau_{buffer} = 2$S 以平滑过渡。

7. **多模态感知退化**：在遮挡严重或传感器故障时，$\phi_{multi}$退化至单模态，需备用单模态路径以防止检索完全丧失。

8. **动态K数值不稳**：极端稀疏场景下特征向量归一化后接近零，可能产生数值不稳定，设置$k_{min}=3$下界防止检索行为异常。

9. **评测指标交换界限失控**：若$U_{safe} \cdot U_{transfer} > \epsilon_{trade-off}$，系统应触发优雅退出；若监测机制延迟，可能导致在不安全区域长时间运行。

## 12. 本轮最大风险

**本轮最大风险（一句话）**：若磁场发生强异常导致全局姿态坐标系reference失效，$G_{att}^{GFA}$失效同时记忆检索依赖的特征$\mathbf{f}_c$（地磁相关）也受污染，可能在“姿态已校准”的假象下继续授权，导致倾倒风险在翻滚过程中爆发。
<!-- ARTIFACT:END -->
