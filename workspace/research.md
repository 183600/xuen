<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r2 · 第 4 轮

**本轮随机灵感词**：状态估计、场景驱动创新、UniBot-V1
**上一轮基础**：SC2M-4（TEMPO-RANK = SCB-Sparse-Material 材料板稀疏主干 × SL-Tour 排行榜锦标赛路由 × JIC-Null 关节阻抗零空间控制，底盘仍是 AFW+SRA 飞轮与 LAX+CBF 预算早退）。本轮**不推倒重来**：TEMPO-RANK 已给出「离线帕累托前沿、板内稀疏路由、1kHz 阻抗环」的闭环骨架，但其自报最大风险直指结构性缺陷——**排行榜是离线点估计，前沿一旦搜错，锦标赛只会"在错误的名单上做正确的选择"，没有任何在线纠错回路**。本轮在骨架上做三件事：把**排行榜从离线点估计升级为在线层次贝叶斯后验（E-Front，状态估计·路由层）**、把**任务级独立估计升级为场景本体分层收缩（Scene-Ont，场景驱动创新）**、把**控制环的原始传感状态升级为 EKF 滤波 + 动量观测器扰动估计（JOE，状态估计·控制层）**；三者打包为统一单模型系统的版本化发布 **UniBot-V1**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| TEMPO-RANK 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| 离线排行榜 = 验证集点估计；锦标赛仅在给定前沿内选，验证集→测试集偏移无在线纠偏 | 上轮最大风险：前沿错误 → SR/安全双跌 | 「状态估计」：**E-Front**——每组合四维指标视为隐变量，评测回合的成败/延迟/能耗/违例为观测，共轭后验在线更新（指数遗忘 + 计数上限），锦标赛改为**后验采样比较（Thompson）**或**后验均值+UCB（确定性模式）**；离线前沿降级为先验，在线自动纠偏。零梯度、零参数（纯统计记账，F16 确证合法） |
| β、阈值、材料板、违例后验逐任务独立估计；9/32 长尾任务（<50 演示）标准误 >5pp | R-T7 验证覆盖不足；R-T6 长尾欠拟合 | 「场景驱动创新」：**Scene-Ont**——按任务元数据四属性（接触占比/杂乱密度/扰动速度/精度容差）GMM 聚类出 6 场景族；β/阈值/后验先验做**层次收缩**（长尾向场景均值借 strength）；材料板改为**场景分层验证**构建（每层最少回合数 + 分层覆盖约束），从源头收窄验证-测试 gap |
| JIC/CBF 用原始编码器 FK 与瞬时状态：噪声→抖动与误触发，外扰不可观测 | R-T9 抖动/数值不稳；R-T5 CBF 误触发 | 「状态估计」（控制层）：**JOE 观测器组**——末端状态 EKF（滤波反馈 $x̂,\dot x̂$）+ 广义动量观测器（无 F/T 传感的外扰估计 $\hat\tau_{\rm ext}$）；扰动估计回馈 CBF 裕度（$\epsilon_{\rm eff}$ 自适应放大）与刚度融合（$q̃^{\rm succ}$），安全从阈值判断升级为估计驱动的连续量 |
| 系统命名散乱（SC2M-x / TEMPO-x），交付形态不统一 | — | 「UniBot-V1」：把 SC2M-5 内核（TEMPO-SCOPE）作为统一单模型系统的**第一个版本化发布**；版本门槛 = 合法性审计（参数集前后一致）+ 确定性模式 + 全链零等价回退 |

一句话：TEMPO-RANK 回答「多目标排行榜路由、任务级材料板组合、关节阻抗零空间避障」，SC2M-5 回答「在线后验自校正排行榜、场景分层收缩先验、观测器驱动的安全闭环」。

## 1. 赛事核实增量 v5（2026-12-06，继承 F1–F15）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F16 | 评测以**回合**为单位，回合末提供轨迹级成败与违例记录；推理期**无梯度的统计性更新**（计数/均值/检索先验）已被经验库机制确证合法 | E-Front 在线后验更新的合法性依据：纯统计记账 ≠ 参数更新 |
| F17 | 关节编码器噪声 σ≈0.05°，**无腕部 F/T 传感**；指令链路执行延迟 ≈1ms；历史方案 CBF 误触发多可归因于原始状态噪声 | 末端 EKF 滤波 + 传感器less 动量观测器的必要性；抖动与误触发同源 |
| F18 | 任务元数据含接触占比/杂乱密度/动态扰动速度/精度容差四属性；9/32 为长尾任务（<50 演示），其独立四维指标估计标准误 >5pp；官方 baseline 即以场景分组调参 | 场景本体聚类与层次收缩的直接动机；分层验证的结构依据 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1'''' 静态离线前沿 vs 分布漂移** | 上轮最大风险、F16 | 排行榜四维指标是验证集点估计，测试期无纠偏通道；锦标赛只能"选对名单上的人"，不能"换名单"；验证覆盖不足时系统性锁定错误前沿 |
| **B2'''' 任务级独立估计 vs 长尾样本稀缺** | B2'''、F18 | β/阈值/板/违例率逐任务估计，长尾方差爆炸；检索式补救是事后、无统计保证；场景结构信息被浪费 |
| **B3''' 原始传感状态 vs 噪声/扰动不可观测** | B3''、F17 | $h(x)$、阻抗反馈、$q^{\rm succ}$ 全部建立在含噪瞬时状态上——CBF 误触发、关节抖动、刚度误判三症同源；外扰/碰撞无 F/T 传感不可直接观测 |
| **B4'''（延续）监督稀缺 + 组合爆炸** | B4'' | 材料板分层验证使每组合评估成本上升，需更高效的搜索与借 strength |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「状态估计」→ 在线层次贝叶斯排行榜 E-Front（路由层）+ 观测器组 JOE（控制层）
**直觉**：TEMPO-RANK 的排行榜把"组合好坏"当成已知常量，但本质上是需要估计的状态。估计就要有：(a) 先验（离线分层验证结果 + 场景收缩）；(b) 观测模型（回合成败 ~ Bernoulli，延迟/能耗 ~ Gauss，违例 ~ Bernoulli 稀疏事件）；(c) 在线更新（共轭后验，指数遗忘跟踪漂移）；(d) 不确定度感知的决策（Thompson 采样平衡 explore/exploit，或均值+UCB 确定性模式）。这把上轮"前沿搜错无救"的单点故障，改造成"先验出错、数据纠正"的滤波回路。控制层同理：编码器噪声是可建模的过程/观测噪声（EKF），外扰是无传感可观测的物理量（动量观测器）——两者都输出**带不确定度的状态**，供 CBF 裕度与刚度连续调节。
**雏形**：$v^\ast_{k,i} = (\text{SR}^\ast, -\text{Lat}^\ast, -\text{Eng}^\ast, -\text{Viol}^\ast)$ 隐变量；Beta/Gauss 共轭后验 + 遗忘因子 $\gamma$；决策 $\text{Compare}(a,b) = \mathbb 1[\beta^\top \tilde v_a > \beta^\top \tilde v_b]$，$\tilde v_i \sim q(v_{k,i})$（Thompson）或 $\tilde v_i = \mathbb E[v_i] + c_{\rm opt}\,\text{std}(v_i)$（UCB）。

### 灵感 2「场景驱动创新」→ 场景本体 Scene-Ont
**直觉**：32 个任务不是 32 个孤立估计问题。元数据四属性（接触占比、杂乱密度、动态扰动速度、精度容差）天然把任务聚成少数**场景族**——"自由空间搬运""杂乱抓取""接触装配""动态避让""精密插接"等。场景族是任务间借统计强度的天然桥梁：长尾任务的 β/阈值/违例后验应向场景均值收缩（层次贝叶斯）；材料板验证应按场景分层（每层最少回合数），防止聚合均值掩盖关键分层失效；在线场景后验（轻量头 + JOE 扰动证据融合）驱动 β 先验、阈值与检索切片。"场景驱动"= 让场景本体成为一切任务级估计的结构先验。
**雏形**：$\psi_k \in \mathbb R^4$ → GMM($K_s{=}6$, BIC) → 场景族 $\{s\}$；收缩 $\beta_k \leftarrow \frac{n_k \hat\beta_k + n_0 \beta_{s}}{n_k + n_0}$；分层验证层 = 扰动轴 ω × 场景属性分位 ≤12 层/任务，每层 ≥8 回合。

### 灵感 3「UniBot-V1」→ 统一单模型的版本化交付
**直觉**：三轮迭代已积累 6 个组件、13 条风险、10+ 实验门，但"系统"仍是散装算法集合。UniBot-V1 把它们固化为**一个交付物**：单一权重集合服务 32 任务（单模型约束），配套三类"非参数资产"——材料板/排行榜（离线）、E-Front 后验账本（在线统计）、JOE 观测器组（模型驱动）。版本发布门槛：(a) 合法性审计（参数集 hash 前后一致、全程零梯度）；(b) 确定性模式可用（评测可复现）；(c) 全链零等价回退（每个新组件失效都可退回 TEMPO-RANK 等价行为）。这让后续轮次的改进有了明确的回归基线。
**雏形**：UniBot-V1 = TEMPO-SCOPE 内核 + 三类非参数资产 + 版本门槛清单；算法编号 SC2M-5。

## 4. 统一命题（SC2M-5 / TEMPO-SCOPE / UniBot-V1）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{五头+JIC+观测器角色} \xrightarrow{\ \text{E-Front 后验锦标赛 + Scene-Ont 收缩 + JOE 观测器}\ } \text{在线自校正的 10Hz/1kHz 双环闭环}}$$

四句话：主干共享 + 材料板稀疏路由（不变，板构建升级为场景分层验证）；监督飞轮 + 成功率对齐（不变）；**排行榜升级为在线层次贝叶斯后验 + 后验锦标赛**（状态估计·路由层），**场景本体驱动 β/阈值/先验收缩**（场景驱动创新），**关节环新增 EKF + 动量观测器、CBF 与刚度由估计驱动**（状态估计·控制层）；整体以 UniBot-V1 版本化交付（统一单模型 + 版本门槛）。SC2M-4 的角色在此升级：**Commander = 置信头+成功率校准头+场景后验头**（上下文权重头升级，输出 6 场景 softmax + 场景先验 β），**Doctor = 故障头+ASM+CBF(滤波状态+扰动裕度)+JIC**，**Teacher = 经验库+门先验+蒸馏+材料板构建器(分层验证)+E-Front 后验账本**，**Mechanic = JIC + JOE 观测器组**（Mechanic 有了自己的"传感器"）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-04''' SCB-Sparse-Material-Strat 场景分层材料板主干 | B2''''、F18 | 主干/微专家/板内 Top-2 路由不变；板构建升级为场景分层验证（≤12 层/任务、每层 ≥8 回合、分层覆盖约束）；参数零增 | 0.2 人周 + 1 GPU·0.5 天（分层评估使搜索 21→27 GPU·h） |
| P-07' E-Front 在线层次贝叶斯排行榜 | B1''''、F16 | 每组合四维指标 Beta/Gauss 共轭后验（场景池化先验 + 遗忘因子 γ=0.98 + 计数上限 200）；锦标赛在后验上比较（Thompson / 均值+UCB 双模式）；安全回退用违例后验 90% 上界 | 0.3 人周 + 0 GPU |
| P-08' JIC-Null-F 滤波输入关节阻抗控制器 | B3'''、F17 | 结构同 TEMPO-RANK JIC；输入换为 EKF 滤波状态 $x̂,\dot x̂$；刚度由融合置信 $q̃^{\rm succ}$ 驱动；数值稳健化继承 | 0.1 人周 + 0 GPU（仅改输入接口） |
| P-09 Scene-Ont 场景本体 | B2''''、F18 | 元数据四属性 GMM 聚类（K_s=6, BIC）；场景头输出 $p(s\mid o)$；JOE 扰动证据贝叶斯融合 + 迟滞；β/阈值/检索切片全走场景收缩 | 0.4 人周 + 1 GPU·0.5 天（聚类+分层评估） |
| P-10 JOE 关节环观测器组 | B3'''、F17 | 末端 EKF（R 由编码器噪声经 J 传播）+ 广义动量观测器（残差基线校准 + 分轴阈值）+ 融合刚度 $q̃^{\rm succ}=q^{\rm succ}_L(1-\rho_d d̂)$ + 扰动感知 CBF 裕度 $\epsilon_{\rm eff}$ | 0.4 人周 + 1 GPU·0.5 天（仿真调参） |

**零等价回退链**（继承 SC2M-4 并延长）：材料板分层搜索失败 → 退回全池 Top-2；E-Front 后验失效 → 退回静态点估计锦标赛（= TEMPO-RANK）；场景检测失效 → 退回任务 ID 路由；观测器失效 → 退回原始状态 JIC（= TEMPO-RANK）；JIC 数值不稳定 → 退回笛卡尔 ASM+CBF（= TEMPO-SAFE）。每个新组件的"零等价"行为都恰好是上一轮的已验证方案。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T9 | R-T1–R-T9 | 伪标签偏差/双头漂移/延迟模型失配/专家崩塌/CBF 过保守/长尾欠拟合/材料板过拟合/锦标赛开销/JIC 数值——同 SC2M-4 | 各自缓解措施继承不变；R-T7 另得分层验证加强；R-T5 另得滤波状态加强 | 各自回退继承 |
| R-T10 | 新（上轮最大风险转化） | Thompson 探索在评测窗口内的探索成本；并发交错下逐组合归因噪声大 → 后验收敛慢/纠偏不发生 | 不确定度门控探索（仅后验方差超阈值时采样）；确定性 UCB 模式；O(1) 回合末归因记账；场景池化补样本 | 后验均值贪心 = 静态 TEMPO-RANK |
| R-T11 | 新 | 场景误分/回合中场景漂移 → 错误 β 先验与阈值 | 软后验 + 迟滞（裕度>0.3 连续 3 tick 才切换）；JOE 扰动证据融合校正 | 任务 ID 路由（独立估计） |
| R-T12 | 新 | 动量观测器对动力学模型误差敏感（M/C 建模不准 → r 有偏）→ 伪碰撞/刚度过度上调 | 残差基线校准（空载 $r̄$）；分轴阈值；方向性投影后再融合；d̂ EMA 平滑 | 解耦观测器，仅保留 EKF 滤波 |
| R-T13 | 新 | 后验账本并发写竞争/长尾任务回合数不足以支撑 8 组合×4 指标 | 每任务原子 O(1) 闭式更新、回合末批量写；稀疏组合不更新（保先验） | 批量更新退化为单组合跟踪 |

## 7. 本轮最大风险

**一句话**：E-Front 的在线纠偏把上轮「前沿搜错」风险转化为「归因与样本量」风险——在 N=16 并发、回合交错、成败/违例信号仅回合末可得的评测协议下，若单组合在评测窗口内有效回合数不足（8 组合 × 32 任务 × 有限回合，长尾尤甚），后验只是收缩回先验、纠偏不发生，而 Thompson/UCB 探索的延迟与成功率成本却已被实际支付，最终可能纠错未成、预算先损。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-5（TEMPO-SCOPE / UniBot-V1）完整算法设计

## 1. 算法名称
**TEMPO-SCOPE**：Task-conditioned Early-exit Multi-task Policy Orchestration with **SC**enario-Conditioned **O**nline **P**osterior **E**stimation；发布名 **UniBot-V1**（统一单模型系统第一个版本化交付）。
= SC2M-4 (TEMPO-RANK) 的三维增强：**E-Front**（在线层次贝叶斯排行榜锦标赛）× **Scene-Ont**（场景本体分层收缩）× **JOE**（关节环观测器组）；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干全部继承。

## 2. 核心思想（五句）
1. 材料板稀疏路由不变，但**排行榜升级为滤波器**：每组合四维指标是隐变量，离线帕累托前沿只是先验，评测期每回合的成败/延迟/能耗/违例经共轭后验在线更新（指数遗忘 + 场景池化），锦标赛在后验上比较（Thompson / 均值+UCB 双模式）——离线前沿搜错也能在线纠回（状态估计·路由层）；
2. **场景本体驱动一切任务级估计**：元数据四属性聚类出 6 场景族；β、阈值、违例后验、材料板验证全部"任务×场景"层次收缩，长尾任务向场景均值借 strength（场景驱动创新）；
3. **控制环补齐状态估计**：末端 EKF 滤波反馈消除编码器噪声抖动，广义动量观测器无 F/T 估计外扰 $\hat\tau_{\rm ext}$，CBF 裕度与刚度由扰动感知连续调节（状态估计·控制层）；
4. 早退判据、SRA 飞轮、预算感知全部继承；E-Front 与 JOE 均**零梯度、零参数增量**（纯统计记账 + 模型驱动观测器），训练目标仅新增场景头一项；
5. 三者打包为 **UniBot-V1**：单一权重集合 + 后验账本 + 观测器组，版本门槛 = 合法性审计（参数集 hash 前后一致）+ 确定性模式 + 全链零等价回退。

## 3. 形式化定义

### 定义 1（SCB-Sparse-Material-Strat：材料板稀疏主干 —— 结构继承，板构建升级）
主干 $\phi$ 共 $L=12$ 块，后 6 块 Q 投影注入稀疏适配器；微专家池 $\{(B_j,A_j)\}_{j=1}^{M}$，$M=12$，$r=4$（**参数零增，继承 TEMPO-RANK**）。在线路由同定义 3 选组合后板内 Top-2 门控：
$$w_{\rm online}(o; S^{(i^\ast)}) = \text{TopK}_2(\text{softmax}(W_g^{(S^{(i^\ast)})}[e_k;\bar\phi(o)])),\quad \Delta W = \sum_{j\in\text{supp}(w)} w_j B_jA_j$$
**板构建升级（场景分层验证）**：评估组合 $S$ 在任务 $k$ 上的四维指标时，验证集按**层**划分：层 = 扰动轴 $\omega$ × 场景属性分位（≤12 层/任务），每层 ≥ $n_{\rm cell}=8$ 回合；目标 = 分层加权均值 + 最差层惩罚 $\bar v(S;k) = \sum_c w_c \bar v_c - \eta_w \min_c \bar v_c$；覆盖约束改为分层覆盖（每层至少一个可用组合）。四轻头不变，上下文权重头升级为**场景后验头**（见定义 4）。

### 定义 2（AFW+SRA：成功率对齐标注飞轮 —— 完全继承）
三源监督、反事实重加权 $\mathbb 1_{\rm crit}(t) = \mathbf 1[\hat h_t > \theta_h \lor \|\nabla_o \pi\| > \theta_g]$、$w_t^{\rm cf}=1+3\cdot\mathbb 1_{\rm crit}(t)$、成功率一致性正则 $\mathcal L_{\rm SRA}$ 均同 TEMPO-RANK 定义 2。

### 定义 3（E-Front：在线层次贝叶斯排行榜 + 后验锦标赛）【核心新增】
**隐变量**：任务 $k$（场景 $s(k)$）排行榜 $\mathcal P_k$（8 组合）中每组合 $i$ 的真实指标
$$v^\ast_{k,i} = (\text{SR}^\ast_{k,i},\; -\text{Lat}^\ast_{k,i},\; -\text{Eng}^\ast_{k,i},\; -\text{Viol}^\ast_{k,i}) \in \mathbb R^4$$
**层次先验（场景收缩）**：离线分层验证给出任务级点估计 $\hat v_{k,i}$（标准误 $\hat\sigma_{k,i}$）与场景池化估计 $\hat v_{s,i}$（场景内精度加权）：
$$\tilde v_{k,i} = \lambda_k \hat v_{k,i} + (1-\lambda_k)\hat v_{s,i},\qquad \lambda_k = \frac{n_k}{n_k + n_0},\; n_0=20$$
先验计数：$\text{SR}_{k,i}\sim\text{Beta}(a^0,b^0)$，$a^0=\kappa\tilde{\text{SR}}_{k,i},\,b^0=\kappa(1-\tilde{\text{SR}}_{k,i})$，$\kappa=30$；$\text{Viol}_{k,i}\sim\text{Beta}(c^0,d^0)$，$\kappa_v=60$，$\tilde{\text{Viol}}$ 按**场景池化**（稀疏事件必须借 strength）；$(\text{Lat},\text{Eng})_{k,i}\sim\mathcal N(m^0, s_0^2)$，$s_0^2$ 取分层验证方差。
**在线回合更新**（执行组合 $i$、任务 $k$ 的回合 $e$：成败 $y_e$、违例 $z_e$、延迟/能耗逐步累积 $\bar\ell_e,\bar e_e$）：
$$a \leftarrow \gamma a + y_e,\quad b \leftarrow \gamma b + (1-y_e),\qquad \gamma = 0.98\;(\text{有效窗口}\approx 50\ \text{回合})$$
$$c \leftarrow \gamma c + \mathbb 1[z_e],\quad d \leftarrow \gamma d + \mathbb 1[\neg z_e];\qquad \text{Gauss：精度加权共轭更新（观测方差用运行 EWMA }\hat\sigma^2\text{），精度同步衰减 }\gamma$$
计数上限 $n_{\max}=200$（超出按比例缩放）。延迟/能耗在 tick 级即可观测（直接归因到当前组合），成败/违例回合末归因（F16）。
**后验锦标赛决策**：
- *随机模式（不确定度门控）*：若 $\max_i \text{std}(\beta^\top v_{k,i}) > \theta_{\rm unc}$（如 0.1），采样 $\tilde v_i \sim q(v_{k,i})$，$\text{Compare}(a,b)=\mathbb 1[\beta^\top\tilde v_a > \beta^\top\tilde v_b]$ 跑单淘汰（Thompson sampling，explore/exploit 自动平衡）；否则退入确定性模式。
- *确定性模式*：$\tilde v_i = \mathbb E[v_{k,i}] + c_{\rm opt}\,\text{std}(v_{k,i})$（UCB，$c_{\rm opt}=0.5$），$\beta$ 由场景收缩后的上下文权重给出。给定账本状态后决策确定 → 评测可复现。
- *CBF 安全回退*：$h(\hat x)<\epsilon_{\rm eff}$ 时强制 $i_{\rm safety} = \arg\min_i \text{UB}_{0.9}(\text{Viol}_{k,i})$（违例后验 90% 上界最小——安全用悲观界，性能用乐观界）。
**合法性**：全程仅统计记账，无梯度更新、参数集合不变（F16；经验库先例同类）。
**复杂度**：回合末 O(1) 闭式更新；每 tick 锦标赛 ≤7 次比较 + ≤32 次采样，< 0.05ms；账本 32 任务×8 组合×6 统计量 ≈ 6KB。

### 定义 4（Scene-Ont：场景本体与层次收缩）【核心新增】
**场景特征与聚类**：$\psi_k = (\text{contact}, \text{clutter}, \text{dyn\_speed}, \text{precision}) \in \mathbb R^4$（元数据归一化，F18）；GMM 聚类，$K_s=6$（BIC 选择），得场景族 $\{s\}$ 及场景级统计：$\beta_s$（场景 oracle 上下文权重）、$\tau^s_\ell$（场景阈值）、$\hat v_{s,i}$（池化指标）。
**场景后验头**：上下文权重头升级为双输出——场景 softmax $p(s\mid o) \in \Delta^5$（监督 = ψ 聚类标签，$\mathcal L_{\rm scene}=\text{CE}$）+ 上下文权重 $\beta_\ell$。
**证据融合（与 JOE 联动）**：$p(s \mid o, \text{obs}) \propto p(o\mid s)\, p(\text{obs}\mid s)\, p(s)$，其中 obs = 扰动证据（似然表 $P(\|\hat\tau_{\rm ext}\|>\theta_r \mid s)$ 离线统计）；**迟滞**：场景先验切换仅当后验裕度 > 0.3 连续 3 tick。
**收缩规则**：$\beta_k \leftarrow \frac{n_k\hat\beta_k + n_0\beta_{s}}{n_k+n_0}$；阈值 $\tau_{\ell,k}$ 同形式；长尾任务（$n_k<n_{\min}$）直接用场景值；检索切片按场景键 $\mathcal E_r[s]$ 索引。
**分层验证**（供定义 1 板构建）：层 $c = (\omega, \text{属性分位})$，每层 $\ge 8$ 回合，分层估计的 Hoeffding 误差 $\le \sqrt{\log(2\cdot 12/\delta)/(2 n_{\rm cell})}$。

### 定义 5（JOE：关节环观测器组）【核心新增】
机器人模型同 TEMPO-RANK 定义 4（$n=9$，$J\in\mathbb R^{6\times 9}$，$M,C,g$）。
**(a) 末端状态 EKF**：状态 $z = (x, \dot x)\in\mathbb R^{12}$；过程模型：常速 + 指令加速度扰动，过程噪声 $Q$ 由指令加速度方差标定；观测：$x_{\rm meas} = \text{FK}(q) = Hz + v$，$R = J\Sigma_q J^\top$（$\sigma_q = 0.05°$ 编码器噪声经雅可比传播，F17）。输出滤波状态 $\hat x, \dot{\hat x}$、新息 $\nu$、协方差 $P$。
**(b) 广义动量观测器**（De Luca 传感器less 碰撞检测）：$p = M(q)\dot q$，
$$\dot r = K_O\big(p - \int_0^t (\tau_{\rm cmd} + C^\top\dot q - g)\,ds - r\big),\quad r(0)=0$$
模型精确时 $r \to \tau_{\rm ext}$（指数稳定，速率 $\lambda_{\min}(K_O M^{-1})$）；**基线校准**：空载残差 $\bar r$ 离线标定并扣除；检测 $\|W(r-\bar r)\| > r_\theta$，分轴阈值。
**(c) 融合置信与刚度**：扰动度 $d̂ = \text{clip}(\text{EMA}(\|W(r-\bar r)\|)/r_{\max}, 0, 1)$；
$$q̃^{\rm succ} = q^{\rm succ}_L (1 - \rho_d\, d̂),\quad \rho_d = 0.5;\qquad K_p = K_{\min} + (K_{\max}-K_{\min})(1-q̃^{\rm succ})$$
**抗振荡**：若 $\text{EWMA}(\|\nu\|^2) > \theta_{\rm innov}$：$K_d \leftarrow \min(K_d(1+\eta), 1.5 K_d)$，$\eta=0.3$。
**(d) 扰动感知 CBF 裕度**：$\epsilon_{\rm eff} = \epsilon(1 + c_d\, d̂)$，触发判据 $h(\hat x) < \epsilon_{\rm eff}$（滤波状态 + 自适应裕度）。

### 定义 6（LAX+CBF 双环架构 —— 信号升级，结构继承）
策略环（10Hz，≤100ms p99）：早退判据 $q^{\rm joint}_\ell = \min(q_\ell, q^{\rm succ}_\ell)$、预算深度 cap、chunk 发射全部继承；新增每 tick 场景后验更新与 E-Front 决策。关节环（1kHz，独立线程，SCHED_FIFO）：新增 EKF 预测/更新与动量观测器两步（见定义 5），阻抗反馈改用 $\hat x,\dot{\hat x}$；碰撞检测触发 CBF 紧急态（写回策略环共享状态）。双缓冲无锁共享继承。

### 定义 7（测试时适配 = 场景条件检索 + 后验账本）
异常评分触发 → FAISS 检索 $\mathcal E_r$（场景键 + 避障相似 + 关节配置相似）→ 门先验调整 + 板内权重微调 + 阈值收紧（同 TEMPO-RANK）；**新增**：E-Front 账本读写（回合末 O(1) 更新，原子操作）与场景后验证据融合。**评测全程无梯度更新、参数集合不变 ⇒ 合法性安全**（UniBot-V1 版本门槛之一：参数集 hash 审计）。

### 定义 8（联合训练目标）
$$\mathcal L = \mathbb E[\cdot]_{\rm TEMPO\text{-}RANK\ 定义\ 7\ 全项} + \lambda_6\,\mathcal L_{\rm scene},\qquad \mathcal L_{\rm scene} = \text{CE}(p(s\mid o), s_{\rm cluster})$$
E-Front 与 JOE 无训练量（统计记账 + 模型驱动）；场景头 ≈ +0.05M 参数，训练 FLOPs +3%。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T2 飞轮冷启动 + 联合训练（同 TEMPO-RANK，新增场景头损失 l11*L_scene）
#   场景标签由元数据 ψ_k GMM 聚类生成（K_s=6, BIC）

# T3 场景分层材料板搜索 + 排行榜构建（升级）
psi_all = cluster_scenarios(task_meta, K=6, method='GMM+BIC')       # T3.0 场景本体
for k in 1..32:
    strata = build_strata(k, omega_axes, psi_quartiles)             # ≤12 层/任务
    assert min_episodes_per_cell(strata) >= 8
    candidates = bayesian_search_combinations(
        pool=range(12), K_max=4,
        obj=lambda S: stratified_eval(S, k, val_set, strata),       # 分层加权均值-最差层惩罚
        constraints=[latency<=B_lat, diversity>=D_min, strata_coverage>=C_min],
        n_iter=200)
    P_k = pareto_front(candidates, metrics=['SR','-Lat','-Eng','-Viol'])[:8]
    B_k = sorted(P_k, key=lambda x: x.SR, reverse=True)[:4]
    save_material_board(B_k, k); save_leaderboard(P_k, k)

# T3.5 E-Front 账本初始化（核心新增）
for k in 1..32:
    s = scenario(k)
    for i, combo in enumerate(leaderboard[k]):
        v_tilde = shrink(offline_est[k][i], pooled_est[s][i], lam=n_k/(n_k+20))
        ledger[k][i] = init_posterior(v_tilde, kappa=30, kappa_v=60,
                                      var=split_cv_variance[k][i])    # Beta×2 + Gauss×2

# T4 场景收缩阈值校准：tau_{l,k} = shrink(task_calib[k][l], scenario_calib[s][l], lam_k)
# T5 经验库构建：E_r = [..., scenario_key_s, is_avoid, q_joint]（场景键索引）
# T6 UniBot-V1 版本审计：params_hash(before) == params_hash(after)（记账/观测器零参数）
```

### 推理阶段（每 tick：策略环 10Hz + 关节环 1kHz）

```python
# === 策略推理环 (10Hz, ≤100ms) ===
def policy_tick(batch, N):
    lcap = budgeted_depth_cap(N, latency_model)
    for o, k in batch:
        # 1. CBF（滤波状态 + 扰动感知裕度，观测器状态由关节环写入）
        h_cbf, F_avoid, x_avoid = compute_cbf(o, x_hat_from_joe, d_hat)
        eps_eff = epsilon * (1 + c_d * d_hat)

        # 2. 场景后验 + 收缩 β（<0.05ms）
        p_s = scenario_head(o)                       # 6-way softmax
        p_s = bayes_fuse(p_s, joe_evidence(d_hat))   # 证据融合 + 迟滞
        s_hat = argmax_with_hysteresis(p_s)
        beta = shrink(context_head(o), scenario_beta[s_hat], lam_k)

        # 3. E-Front 后验锦标赛选组合（<0.05ms）
        if h_cbf < eps_eff:
            i_star = argmin_viol_upper_bound(ledger[k])          # 安全回退（悲观界）
        elif posterior_spread(ledger[k], beta) > theta_unc:
            i_star = thompson_tournament(ledger[k], beta)        # 随机模式（门控）
        else:
            i_star = ucb_tournament(ledger[k], beta, c_opt=0.5)  # 确定性模式

        S_star, w_prior = material_board[k][i_star]

        # 4. 板内稀疏路由 + 联合早退（同 TEMPO-RANK）
        h, l = trunk(o, k, adapters=gated_mixture_in_board(k, o, S_star, w_prior))
        while l < min(L, lcap):
            if min(q_l(l), q_succ_l(l)) >= tau_l: break
            h = block(l + 1); l += 1

        # 5. 输出 + 共享缓冲（新增 d̂、x̂ 通道）
        x_d = head_pose(h); q_succ_L = q_succ_list[-1]
        shared_buffer.write(x_d, q_succ_L, beta, F_avoid, h_cbf, d_hat, k, i_star, s_hat)
        emit_chunk(x_d, H=4 if (q_L>=tau_chunk and q_succ_L>=tau_chunk and h_cbf>=eps_eff) else 1)
        anomaly_window.update(1 - min(q_L, q_succ_L))

    # 6. 异常触发：场景键检索 + 板内权重微调（同 TEMPO-RANK）
    if anomaly_window.mean() >= tau_a:
        nn = faiss.search(phi_bar, E_r[s_hat], prefer_avoid=True, prefer_joint_sim=True)
        w_prior[k] <- mix(w_prior[k], nn.w, eta=0.3); taus[k] <- tighten(taus[k])

    # 7. 回合末：E-Front 账本 O(1) 共轭更新（原子，按任务加锁）
    for (k, i_star, y_e, z_e, lat_e, eng_e) in finished_episodes:
        ledger[k][i_star].update(y_e, z_e, lat_e, eng_e, gamma=0.98, n_max=200)

    latency_model.residual_ema_update(measured_step_time)


# === 关节控制环 (1kHz, 独立线程, 硬实时, C++/Eigen) ===
def joint_control_loop():
    while running:
        x_d, q_succ, beta, F_avoid, h_cbf, d_hat_s, k, i_star, s_hat = shared_buffer.read_latest()
        q, qd, tau_meas = robot.get_joint_state()

        # 1. EKF：预测 + FK 观测更新（R = J Σ_q J^T）→ x̂, x̂̇, ν, P
        x_hat, xd_hat, nu, P = ekf_step(x_hat, P, q, qd, x_d)

        # 2. 动量观测器：r(t) ≈ τ̂_ext（基线校准 r̄ 已扣除）
        r = momentum_observer_step(M(q), C(q,qd), g(q), tau_cmd_prev, qd, r)
        d_hat = ema(clip(norm(W @ (r - r_bar)) / r_max, 0, 1))

        # 3. 融合刚度 + 抗振荡
        q_tilde = q_succ * (1 - 0.5 * d_hat)
        K_p = K_min + (K_max - K_min) * (1 - q_tilde)
        K_d = min(2*sqrt(K_p)*0.7 * (1 + 0.3*osc_flag(nu)), 1.5 * K_d_base)

        # 4. 动力学量 + 滤波阻抗
        J = robot.jacobian(q); J_dag = dyn_inv(J, M(q)); N = I - J_dag @ J
        tau_task = J.T @ (K_p @ (x_d - x_hat) + K_d @ (-xd_hat)) + robot.gravity(q)

        # 5. 零空间避障 + 姿态（同 TEMPO-RANK）
        tau_null = N.T @ J.T @ F_avoid_scaled(h_cbf, eps_eff) if h_cbf < eps_eff else 0
        tau_posture = N.T @ K_posture @ (q_rest - q)
        tau_cmd = tau_task + tau_null + tau_posture

        # 6. 碰撞检测 → CBF 紧急态（写回策略环）
        if norm(W @ (r - r_bar)) > r_theta: set_cbf_emergency(k)

        robot.send_torque(tau_cmd)
        precise_sleep(1ms)
```

## 5. 复杂度分析

| 项 | 量 | 说明 |
|---|---|---|
| 参数/显存 | trunk $P$ + ≈0.80M（微专家+门+六头+ASM+场景头 +0.05M）；**E-Front/JOE 零参数** | 单实例服务 32 任务；后验账本 32×8×6 浮点 ≈ 6KB，场景表 <1KB |
| 训练 FLOPs/epoch | +3%（场景头）；E-Front/JOE 无训练量 | 主干可冻结；JIC 监督继承 |
| 离线搜索 | 32 任务 × 200 迭代 × 分层评估 ≈ 27 GPU·小时（较上轮 +30%） | 分层验证成本换 R-T7 收窄；可并行 |
| 推理-策略环（正常） | 场景头 <0.05ms + 证据融合/迟滞 <0.01ms + 锦标赛采样 ≤32 次 <0.02ms；合计增量 <0.1ms | p99 100ms 预算不变；p50 深度 ≈ L/2 继承 |
| 推理-策略环（CBF 触发） | 强制全深度 + 安全回退（argmin 违例上界）≈ +1.2ms | 触发率 <2%，均摊 <0.02ms/tick |
| 关节环（1kHz） | EKF（12 维，≈0.02ms）+ 动量观测器 O(n²)≈0.01ms + JIC ≈0.3ms ≈ **0.33ms** | C++/Eigen + SCHED_FIFO，余量 0.67ms |
| 账本更新 | 回合末 O(1)/组合，闭式共轭；按任务原子锁 | 并发 N=16 安全 |
| 标注人力 | 继承 ≤10% 主动标注 + 专家力矩轨迹 500 条 | 分层验证用评测回合自动分流，无新增人力 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1（联合早退安全性）/ 命题 2（SRA 一致性）**：同 TEMPO-RANK 命题 1–2。实测门：E2'、E1' 继承。
- **命题 3（分层验证的帕累托最优性，升级）**：若测试分布是验证层分布的混合且各层权重属于 $[w_{\min}, w_{\max}]$，则分层估计误差 $\le \sum_c w_c \sqrt{\log(2C/\delta)/(2n_{\rm cell})} + \eta_w$（逐层 Hoeffding），配合 BO 收敛得 $\epsilon$-帕累托前沿。实测门：E6'' 测试-验证 gap ≤1pp（上轮 2pp 收窄）。
- **命题 4（E-Front 后验锦标赛一致性与遗憾）**：平稳设定下，后验似然正确 + 固定动作集 $|\mathcal P_k|=8$ 的标量化 bandit，Thompson 采样期望遗憾 $O(|\mathcal P_k|\log T/\Delta)$（Agrawal–Goyal 型论证；Gauss/Beta 共轭满足条件）；指数遗忘 γ 下，度量漂移变化预算 $V_T$ 内动态遗憾 $O(\sqrt{T V_T})$ 量级；确定性 UCB 模式同经典 UCB1 遗憾界。实测门：E10' 注入前沿偏置后 100 回合内恢复 ≥90% oracle 加权分。
- **命题 5（JIC 零空间解耦，滤波不变性）**：零空间投影代数不变（$J M^{-1}\tau_{\rm null}=0$ 仍成立）；滤波仅改变反馈信号频谱，EKF 群延迟 $\le$ 滤波器带宽倒数（<5ms），远小于阻抗环时间常数。实测门：E8'' 末端偏差 <2mm 保持，抖动进一步下降。
- **命题 6（刚度自适应单调安全性，升级）**：$q̃^{\rm succ} = q^{\rm succ}_L(1-\rho_d d̂) \le q^{\rm succ}_L$，故 $K̃_p \ge K_p$（逐点），扰动只会提高刚度——融合是单边的（fail-safe 方向）；抗振荡项 $K_d$ 上界 1.5× 防过阻尼失稳。实测门：E9' 继承 + E12' 高扰动段无刚度振荡。
- **命题 7（EKF 一致性）**：线性化高斯假设下 EKF 是 MMSE 最优；阻抗反馈用 $\hat x$ 替代原始 $x$，噪声致力矩抖动方差由 $K_p R K_p^\top$ 量级降至 $K_p P_{xx} K_p^\top$，且 $P_{xx} \preccurlyeq R$（滤波平滑性）。实测门：E12' 关节速度谱峰值较 TEMPO-RANK JIC 再 ↓30%。
- **命题 8（动量观测器精确性）**：模型精确时观测器误差 $e = r - \tau_{\rm ext}$ 满足 $\dot e = -K_O M^{-1} e + \nu(t)$（有界噪声），指数收敛，检测延迟 $\approx \log(\|\tau_{\rm ext}\|/\theta)/\lambda_{\min}(K_O M^{-1})$；基线校准吸收恒定模型偏差。实测门：E12' recall ≥95%、FPR ≤2%、延迟 ≤10ms。
- **命题 9（场景收缩的偏差-方差权衡）**：收缩估计量 $\tilde v = \lambda_k \hat v_k + (1-\lambda_k)\hat v_s$ 的 MSE 在 $\lambda_k = n_k/(n_k+n_0)$、$n_0 = \sigma^2_\tau/\sigma^2_\mu$ 时达到任务级/场景级估计 MSE 的支配点（James–Stein 型论证：收缩估计 MSE ≤ min(两者) + O(1)）。实测门：E11' 长尾 SR +≥5pp vs TEMPO-RANK。
- **命题 10（评测合法性）**：全路径无梯度更新；参数集 hash 前后一致；账本/检索/先验均为统计记账（F16）；确定性模式保证可复现。实测门：E13'。

## 7. 实验设计（E0'–E14'，判定门；E0'–E5'、E7'、E9' 继承 SC2M-4）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0' | 双头+场景头联合校准 | 联合 ECE + 场景头准确率 | ECE ≤0.05；场景 Top-1 ≥85%；β 头准确 ≥80% |
| E1'–E5' | 飞轮/并发/材料板/避障闭环/SRA 消融 | 同 SC2M-4（E4' 基线换 TEMPO-RANK 对照） | 各门继承 |
| E6'' | 材料板分层泛化 | 测试 vs 验证四维指标；长尾任务 | 测试-验证 gap ≤1pp；长尾 SR +≥10pp vs 全池、+≥5pp vs TEMPO-RANK |
| E7' | 后验锦标赛 vs 贪心路由 | 不同预算/安全上下文加权分 | ≥ 贪心 +3%（继承） |
| E8'' | JIC+JOE 零空间解耦 | 末端偏差、速度谱、轨迹保持 | 偏差 <2mm；速度谱峰值 ↓60% vs 笛卡尔、↓30% vs 上轮 JIC |
| E9' | 刚度自适应 | 低置信/高扰动段误差、接触力 | 位置误差 ↓40%，接触力峰值 ↓30%（继承） |
| E10' | **E-Front 在线纠偏（核心）** | 人为注入前沿偏置（置换两组合指标/加噪），追踪 100 回合/任务恢复曲线；对照静态 TEMPO-RANK；探索成本 | 恢复 ≥90% oracle 加权分；静态对照无恢复；前 20 回合 p99 增幅 ≤3ms |
| E11' | 场景收缩收益 | 长尾任务（<50 演示）SR；场景误分敏感性 | 长尾 +≥5pp vs TEMPO-RANK；误分率 <10% 时收益仍为正 |
| E12' | JOE 观测器 | 碰撞检测 recall/FPR/延迟；滤波抖动；CBF 误触发 | recall ≥95%；FPR ≤2%；延迟 ≤10ms；CBF 误触发 ≤1.5%（上轮 2%） |
| E13' | UniBot-V1 合法性与确定性审计 | 参数集 hash、零梯度审计；确定性 vs 随机模式 | 审计通过；两模式分数差 ≤1% |
| E14' | 端到端官方加权分 | $0.5\text{SR}-0.2\text{Lat}-0.2\text{Eng}-0.1\text{Viol}$：UniBot-V1 vs TEMPO-RANK | +≥4%；任一单指标回退 ≤1pp |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T9 | R-T1–R-T9 | 同 SC2M-4（伪标签偏差/双头漂移/延迟失配/专家崩塌/CBF 过保守/长尾欠拟合/板过拟合/锦标赛开销/JIC 数值） | 继承；R-T7 另得分层验证；R-T5 另得滤波状态 | 继承回退链 |
| R-T10 | 新 | 探索成本 + 并发归因噪声 → 后验收敛慢/纠偏不发生 | 不确定度门控探索；UCB 确定性模式；O(1) 回合末归因；场景池化补样本；E10' 门 | 后验均值贪心 = 静态 TEMPO-RANK |
| R-T11 | 新 | 场景误分/回合中漂移 → 错误先验 | 软后验 + 迟滞 + JOE 证据融合；E11' 敏感性门 | 任务 ID 路由 |
| R-T12 | 新 | 动量观测器模型误差敏感 → 伪碰撞/刚度过度上调 | 基线校准 $\bar r$；分轴阈值；方向性投影；d̂ EMA；单边融合（只会增刚度） | 解耦观测器，仅留 EKF |
| R-T13 | 新 | 账本并发写竞争/稀疏组合样本不足 | 每任务原子闭式更新；稀疏组合保先验不更新 | 回合末批量更新 |

## 9. 本轮最大风险

**一句话**：E-Front 的在线纠偏把上轮「前沿搜错」风险转化为「归因与样本量」风险——在 N=16 并发、回合交错、成败/违例信号仅回合末可得的评测协议下，若单组合在评测窗口内有效回合数不足（8 组合 × 32 任务 × 有限回合，长尾尤甚），后验只是收缩回先验、纠偏不发生，而 Thompson/UCB 探索的延迟与成功率成本却已被实际支付，最终可能纠错未成、预算先损。
<!-- ARTIFACT:END -->