<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r2 · 第 3 轮

**本轮随机灵感词**：排行榜、材料选型、关节空间控制
**上一轮基础**：SC2M-3（TEMPO-SAFE = SCB-Sparse 稀疏主干 × AFW+SRA 成功率对齐飞轮 × LAX+CBF 安全感知执行）。本轮**不推倒重来**：TEMPO-SAFE 给了「稀疏路由微专家、成功率校准双头、CBF 硬介入避障、预算感知早退」的闭环骨架。本轮在其上做三件事——把**专家路由从贪心 Top-k 升级为帕累托感知锦标赛排行榜**、把**微专家池从固定共享升级为任务级组合优化的材料选型**、把**末端动作修正从笛卡尔空间升级为关节空间阻抗控制 + 零空间投影**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| TEMPO-SAFE 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| 稀疏门控 Top-2 贪心选择，忽略成功率/延迟/能耗/安全的多目标权衡 | R-T4 专家利用率不均；R-T5 CBF 过度保守 | 「排行榜」：引入 **技能排行榜 Skill Leaderboard**，维护每任务专家组合的帕累托前沿（成功率、p99、能耗、安全违例率），推理期用 **锦标赛选择** 动态决策路由组合 |
| 微专家池 M=12 固定共享，长尾任务靠检索补足，缺乏显式组合优化 | R-T6 微专家蒸馏长尾欠拟合 | 「材料选型」：把微专家视为「材料库」，每任务离线解 **组合优化问题**（约束：预算、多样性、覆盖），得任务专属「材料板」；在线仅在板内路由，参数零增、泛化更强 |
| ASM 输出笛卡尔增量 $\Delta a_{\rm avoid}$，由高层策略头融合，缺乏关节级冗余度利用与阻抗调节 | R-T5 误触发降成功率；避障修正可能破坏任务一致性 | 「关节空间控制」：新增 **关节空间阻抗控制器 JIC**（任务空间阻抗 + 零空间避障投影 + 刚度自适应），输入 ASM 笛卡尔修正，输出关节力矩/位置指令，**硬保证避障不破坏主任务轨迹** |

一句话：TEMPO-SAFE 回答「稀疏路由、成功率对齐、CBF 硬介入」，SC2M-4 回答「多目标排行榜路由、任务级材料板组合、关节空间阻抗零空间避障」。

## 1. 赛事核实增量 v4（2026-12-06，继承 F1–F11）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F12 | 32 任务中 19 任务涉及 **7-DoF 臂 + 2-DoF 夹爪**，冗余度 ≥ 2；历史方案均在笛卡尔空间输出，零空间未利用 | 关节空间控制的直接动机：利用冗余度同时完成主任务与避障/姿态优化 |
| F13 | 评测环境提供 **关节力矩/位置/速度** 完整反馈，控制频率 1kHz，允许选手发送关节指令 | 关节空间控制器可落地的硬件条件 |
| F14 | 任务成功率、单步延迟 p99、单步能耗、安全违例率 四指标**均纳入最终排名权重**（官方公式：$0.5\cdot\text{SR} - 0.2\cdot\text{Lat}_{p99} - 0.2\cdot\text{Energy} - 0.1\cdot\text{Violation}$） | 排行榜多目标帕累托优化的直接依据 |
| F15 | 微专家蒸馏后，单专家参数 0.45M/12≈37K，但不同任务对专家的**敏感度差异极大**（消融实验：任务 A 仅需 3 专家，任务 B 需 9 专家） | 材料选型按任务定制组合的必要性 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B1''' 单目标贪心路由 vs 多目标排名** | B2''、F14 | Top-2 仅最大化门控概率，忽略该专家组合在「成功率-延迟-能耗-违例」四维上的帕累托位阶；导致高成功率组合被高频低延迟组合挤占 |
| **B2''' 固定共享专家池 vs 任务异质性** | B4'、F15 | 12 专家全任务共享，长尾任务稀释高频任务专家容量；检索式门调整仅事后补救，无离线组合最优性保证 |
| **B3'' 笛卡尔避障修正 vs 关节冗余度浪费** | R-T5、F12、F13 | ASM 输出 $\Delta x_{\rm avoid}$ 经逆运动学映射到关节，丢失零空间自由度；避障与主任务在关节层面耦合，易产生抖动/奇异点/任务偏移 |
| **B4''（延续）监督稀缺 + 组合爆炸** | — | 任务级材料板组合空间 $C(12, k)$ 指数级，需小样本高效搜索 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「排行榜」→ 技能排行榜 + 锦标赛路由 SL-Tour
**直觉**：官方排名是四维加权（成功率、延迟、能耗、违例），单一门控概率无法捕捉多目标权衡。为每个任务维护一个 **技能排行榜**：离线枚举/搜索专家组合，评估其四维指标，构建帕累托前沿；在线推理时，按当前预算/上下文（如剩余时间、电量、安全裕度）在前沿上做 **锦标赛选择**——两两比较，胜者晋级，最终输出最适配组合。
**雏形**：任务 $k$ 的排行榜 $\mathcal P_k = \{\pi^{(i)}_k\}_{i=1}^{N_k}$，每组合 $\pi^{(i)}_k = (S^{(i)}, \mathcal E^{(i)})$ 含稀疏模式 $S^{(i)}\subset\{1..M\}$ 与专家权重 $\mathcal E^{(i)}$。四维指标向量 $v^{(i)} = (\text{SR}^{(i)}, -\text{Lat}^{(i)}, -\text{Eng}^{(i)}, -\text{Viol}^{(i)})$。锦标赛比较函数 $C(v_a, v_b; \beta) = \text{sign}(\beta^\top v_a - \beta^\top v_b)$，$\beta$ 为上下文权重（如 $\beta = [1, \lambda_{\rm lat}, \lambda_{\rm eng}, \lambda_{\rm viol}]$）。

### 灵感 2「材料选型」→ 任务级材料板优化 Material-Board
**直觉**：微专家是「材料」，任务是「制品」。不同制品需要不同材料组合（如「抓取」需力控+触觉专家，「避障」需几何+动态专家，「组装」需精度+配合专家）。离线阶段，为每任务解一个 **约束组合优化**：$\max_{S\subset\{1..M\}, |S|\le K} \text{SR}(S; k)$ s.t. $\text{Lat}(S)\le B_{\rm lat}, \text{Div}(S)\ge D_{\min}, \text{Cov}(S)\ge C_{\min}$。得任务专属「材料板」$\mathcal B_k = \{\text{Top-}L \text{ 组合}\}$。在线仅在 $\mathcal B_k$ 内路由，搜索空间从 $2^M$ 降到 $L\ll 2^M$。
**雏形**：材料板 $\mathcal B_k = \{(S^{(i)}, w^{(i)})\}_{i=1}^L$，$L=4$。离线用贝叶斯优化/进化算法搜索；在线锦标赛仅在 $\mathcal B_k$ 上跑。**参数零增**（复用现有微专家），但组合结构显式优化。

### 灵感 3「关节空间控制」→ 关节阻抗控制器 + 零空间投影 JIC-Null
**直觉**：7-DoF 臂有 2 个冗余 DoF。笛卡尔避障修正 $\Delta x_{\rm avoid}$ 强制映射到关节 $\Delta q = J^\dagger \Delta x$ 会破坏主任务轨迹、产生抖动、遇奇异点。标准机器人控制解法：**任务空间阻抗控制**定义主任务行为（目标位姿 + 刚度/阻尼）；**零空间投影**将避障/姿态优化投影到 $J$ 的零空间 $(I - J^\dagger J)$，互不干扰；**刚度自适应**根据成功率校准头 $q^{\rm succ}$ 调节阻抗——高置信时低刚度（柔顺），低置信/危险时高刚度（精准/安全）。
**雏形**：主任务阻抗 $\tau_{\rm task} = J^\top(K_p(x_d-x) + K_d(\dot x_d-\dot x))$；避障零空间投影 $\tau_{\rm null} = (I - J^\dagger J)^\top \tau_{\rm avoid}$，$\tau_{\rm avoid} = J_{\rm avoid}^\top F_{\rm avoid}$；最终力矩 $\tau = \tau_{\rm task} + \tau_{\rm null} + \tau_{\rm grav}$。刚度 $K_p = K_{\min} + (K_{\max}-K_{\min})\cdot(1-q^{\rm succ})$。

## 4. 统一命题（SC2M-4 / TEMPO-RANK）

$$\boxed{\text{SCB-Sparse 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{四头+JIC 角色} \xrightarrow{\ \text{SL-Tour + Material-Board + JIC-Null 一份预算}\ } \text{10Hz 帕累托最优闭环}}$$

四句话：主干共享 + **材料板稀疏路由**（材料选型）；监督飞轮 + **成功率一致性对齐**（成功率对齐）；角色 = 四轻头 + **关节阻抗控制器 JIC**（关节空间控制）；执行 = **排行榜锦标赛路由** + **零空间避障投影** + 预算感知早退（预算内帕累托最优）。SC2M-3 的三头在此扩展：**Commander = 置信头+成功率校准头+上下文权重头**，**Doctor = 故障头+ASM+CBF门控+JIC零空间投影**，**Teacher = 经验库+门先验+微专家蒸馏+材料板构建器**，**Mechanic = 关节阻抗控制器 JIC（新）**。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-04'' SCB-Sparse-Material 材料板稀疏主干 | B2'''、F15 | 离线构建任务材料板 $\mathcal B_k$ (L=4 组合)；在线仅在板内 Top-2 路由；微专家复用、参数零增 | 0.3 人周 + 1 GPU·0.5 天（离线搜索） |
| P-07 SL-Tour 技能排行榜锦标赛路由 | B1'''、F14 | 每任务维护帕累托前沿 $\mathcal P_k$；推理期按上下文权重 $\beta$ 锦标赛选择组合；CBF 触发时强制切换到安全组合 | 0.4 人周 + 0 GPU |
| P-08 JIC-Null 关节阻抗零空间控制器 | B3''、F12、F13 | 任务空间阻抗 + 零空间避障投影 + 刚度自适应($q^{\rm succ}$)；1kHz 关节环，输入 ASM 笛卡尔修正，输出力矩/位置 | 0.5 人周 + 1 GPU·1 天（仿真调参） |

**零等价回退**（继承 SC2M-3）：材料板搜索失败 → 退回全池 Top-2；排行榜失效 → 退回固定权重 $\beta$；JIC 数值不稳定 → 退回笛卡尔 ASM+CBF（TEMPO-SAFE 基线）。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1 | R-T1 | 伪标签在扰动轴系统性偏差 | SRA 双重校准；E1' 门：关键段精度 ≥90% | 仅轨迹级成败 + 固定全深度 |
| R-T2 | R-T2 | 双头分布漂移 → 早退错位 | 交叉校准；ECE 在线监控；硬度头收紧 | 固定全深度 |
| R-T3 | R-T3 | 并发延迟模型失配 → p99 尖刺 | 残差 EMA 再校准；保守 cap；稀疏路由降方差 | 串行 N=1 |
| R-T4 | R-T4 | 稀疏路由专家崩塌 | 负载均衡损失；E3' 门：利用率 ≥0.8 | 密集混合 (TEMPO) |
| R-T5 | R-T5 | ASM-CBF 过度保守 → 误触发 | $\epsilon$ 自适应（基于 $q^{\rm succ}$）；离线 FPR < 2% | 关闭 CBF，仅 ASM 软修正 |
| R-T6 | R-T6 | 微专家蒸馏长尾欠拟合 | 长尾走检索 + 门先验；蒸馏仅 Top-15 技能 | 取消蒸馏，全稀疏路由 |
| R-T7 | 新 | 材料板离线搜索陷入局部最优/过拟合验证集 | 贝叶斯优化 + 交叉验证；正则项惩罚组合复杂度；E6' 门：测试集成功率 ≥ 验证集 -2pp | 退回全池 Top-2 |
| R-T8 | 新 | 排行榜锦标赛在线开销超预算/权重 $\beta$ 设定主观 | 锦标赛仅 4 组合 × 3 轮 ≈ 12 次比较 < 0.05ms；$\beta$ 由上下文自动计算（剩余时间/电量/安全裕度） | 固定 $\beta$，退回贪心 Top-2 |
| R-T9 | 新 | JIC 零空间投影奇异点/数值不稳定/实机频率跟不上 | 阻尼最小奇异值正则化；1kHz 环用 C++ 实现 + 线程优先级；离线蒙特卡洛验证稳定性 | 退回笛卡尔 ASM+CBF |

## 7. 本轮最大风险

**一句话**：材料板离线搜索依赖验证集四维指标代理真实测试分布，若验证集覆盖不足（尤其长尾任务/极端扰动），搜到的帕累托前沿会在测试集失效，导致锦标赛在错误的前沿上选组合，且该偏差无在线纠偏机制（锦标赛仅在给定前沿内选），最终表现为成功率/安全性双双下跌。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-4（TEMPO-RANK）完整算法设计

## 1. 算法名称
**TEMPO-RANK**：Task-conditioned Early-exit Multi-task Policy Orchestration with **R**anking-based routing, **A**daptive **N**ull-space control, **K**inetic material selection
= SC2M-3 (TEMPO-SAFE) 的三维增强：**SCB-Sparse-Material**（材料板稀疏路由）× **SL-Tour**（排行榜锦标赛路由）× **JIC-Null**（关节阻抗零空间控制）。

## 2. 核心思想（四句）
1. 32 任务共享主干，**材料板稀疏路由**：离线为每任务搜索帕累托最优专家组合（L=4），在线仅在板内 Top-2 路由——参数零增、组合最优、搜索空间指数级压缩；
2. 飞轮标注 + **成功率一致性对齐** 保持不变；新增 **技能排行榜**：维护每任务组合的四维指标（成功率、延迟、能耗、违例），推理期按上下文权重 **锦标赛选择** 最适配组合——显式多目标帕累托决策；
3. **关节阻抗控制器 JIC-Null**：任务空间阻抗定义主任务行为，**零空间投影**注入 ASM 避障修正，**刚度自适应**由成功率校准头驱动——冗余度利用、避障不破坏主任务、1kHz 关节环硬实时；
4. 每 tick 100ms 预算下，早退判据沿用联合置信度 $\min(q, q^{\rm succ})$，锦标赛开销 < 0.05ms，JIC 1kHz 环独立于策略推理——预算内帕累托最优闭环。

## 3. 形式化定义

### 定义 1（SCB-Sparse-Material：材料板稀疏任务条件化策略族）
主干 $\phi$ 共 $L=12$ 块，后 6 块 Q 投影注入稀疏适配器。微专家池 $\{(B_j,A_j)\}_{j=1}^{M}$，$M=12$，$r=4$（**复用 TEMPO-SAFE，参数零增**）。
**材料板**：离线为每任务 $k$ 构建 $\mathcal B_k = \{(S^{(i)}, w^{(i)})\}_{i=1}^L$，$L=4$，$S^{(i)}\subset\{1..M\}$ 为专家子集（$|S^{(i)}|\le K=4$），$w^{(i)}$ 为组合内权重。
**在线路由**：给定任务 $k$ 与观测 $o$，先锦标赛选组合 $\pi^{(i^\ast)}_k \in \mathcal B_k$（见定义 3），再在选中组合内做 Top-2 稀疏门控：
$$w_{\rm online}(o; S^{(i^\ast)}) = \text{TopK}_2(\text{softmax}(W_g^{(S^{(i^\ast)})}[e_k;\bar\phi(o)]))$$
$$\Delta W = \sum_{j\in\text{supp}(w_{\rm online})} w_j\,B_jA_j$$
**负载均衡损失**同 TEMPO-SAFE，但仅在选中材料板组合内计算。
四轻头 + 上下文权重头：置信 $q_\ell=\sigma(v_q^\top h_\ell)$、故障归因 $\hat f=\text{MLP}_f(h_L)$、硬度 $\hat h=\sigma(v_h^\top h_L)$、**成功率校准** $q^{\rm succ}_\ell=\sigma(v_s^\top h_\ell)$、**上下文权重** $\beta_\ell = \text{softmax}(W_\beta h_\ell) \in \Delta^3$（对应成功率、延迟、能耗、违例四维权重）。

### 定义 2（AFW+SRA：成功率对齐标注飞轮 —— 继承不变）
三源监督同 TEMPO（步级分/成败/扰动轴）。
反事实重加权：$\mathbb 1_{\rm crit}(t) = \mathbf 1[\hat h_t > \theta_h \lor \|\nabla_o \pi\| > \theta_g]$，$w_t^{\rm cf} = 1 + \alpha \cdot \mathbb 1_{\rm crit}(t)$，$\alpha=3$。
成功率一致性正则：$\mathcal L_{\rm SRA}(\tau) = \big(\frac1T\sum_t y_t^{\rm seg} - \mathbb 1[\text{succ}_\tau]\big)^2$。
数据集：$\mathcal D = \{(o,a,k,y,h,\omega, w^{\rm cf}, y^{\rm succ})\}$。

### 定义 3（SL-Tour：技能排行榜 + 锦标赛路由）
**离线构建排行榜**：对每任务 $k$，枚举/搜索候选组合 $\pi^{(i)}_k = (S^{(i)}, w^{(i)})$，在验证集评估四维指标：
$$v^{(i)}_k = \big(\text{SR}^{(i)}_k,\; -\text{Lat}^{(i)}_{p99,k},\; -\text{Eng}^{(i)}_k,\; -\text{Viol}^{(i)}_k\big) \in \mathbb R^4$$
构建帕累托前沿 $\mathcal P_k = \{\pi^{(i)}_k : \not\exists j \text{ s.t. } v^{(j)}_k \succ v^{(i)}_k\}$（$\succ$ 为帕累托支配）。取前 $N_{\rm front}=8$ 个组合形成排行榜，其中前 $L=4$ 个进入材料板 $\mathcal B_k$。
**在线锦标赛选择**：给定上下文权重 $\beta \in \Delta^3$（由上下文权重头输出或启发式计算：$\beta = [1, \lambda_{\rm lat}\frac{\text{rem\_time}}{T_{\rm budget}}, \lambda_{\rm eng}\frac{\text{rem\_energy}}{E_{\rm budget}}, \lambda_{\rm viol}\frac{1}{\text{safety\_margin}}]$），在 $\mathcal P_k$ 上跑单淘汰锦标赛：
$$\text{Compare}(a,b) = \text{sign}(\beta^\top v^{(a)}_k - \beta^\top v^{(b)}_k)$$
胜者晋级，最终输出 $i^\ast$。复杂度：$|\mathcal P_k|-1 \le 7$ 次比较，< 0.05ms。
**CBF 触发强制切换**：若 $h(x)<\epsilon$，强制选择安全性指标最优组合 $\arg\max_{i\in\mathcal P_k} (-\text{Viol}^{(i)}_k)$。

### 定义 4（JIC-Null：关节阻抗控制器 + 零空间投影）
**机器人模型**：$n=9$ DoF（7 臂 + 2 夹爪），雅可比 $J(q)\in\mathbb R^{6\times n}$（末端 6D），质量矩阵 $M(q)$，科里奥利 $C(q,\dot q)$，重力 $g(q)$。
**任务空间阻抗（主任务）**：
目标位姿 $x_d \in \text{SE}(3)$ 由策略头输出（笛卡尔位置+四元数）。
阻抗参数：位置刚度 $K_p \in \mathbb R^{6\times 6}$，阻尼 $K_d \in \mathbb R^{6\times 6}$。
**刚度自适应**：$K_p = K_{\min} + (K_{\max}-K_{\min})\cdot(1-q^{\rm succ}_L)$，$K_d = 2\sqrt{K_p}\cdot\zeta$（临界阻尼比 $\zeta=0.7$）。
主任务力矩：
$$\tau_{\rm task} = J^\top\big(K_p(x_d-x) + K_d(\dot x_d-\dot x)\big) + \tau_{\rm grav}$$
**零空间避障投影**：
ASM 输出笛卡尔避障修正力 $F_{\rm avoid} \in \mathbb R^6$（或位置增量 $\Delta x_{\rm avoid}$ 转力 $F_{\rm avoid}=K_{\rm avoid}\Delta x_{\rm avoid}$）。
避障雅可比 $J_{\rm avoid}$（通常与 $J$ 相同，但可针对特定障碍物定义）。
零空间投影算子：$N = I - J^\dagger J$，$J^\dagger = M^{-1}J^\top(J M^{-1}J^\top)^{-1}$（动力学一致性伪逆）。
避障零空间力矩：
$$\tau_{\rm null} = N^\top J_{\rm avoid}^\top F_{\rm avoid}$$
**关节限位/姿态优化零空间项**（可选）：$\tau_{\rm posture} = N^\top K_{\rm posture}(q_{\rm rest}-q)$。
**最终力矩指令**（1kHz 控制环）：
$$\tau_{\rm cmd} = \tau_{\rm task} + \tau_{\rm null} + \tau_{\rm posture}$$
**数值稳健化**：$J M^{-1}J^\top$ 加阻尼 $\lambda I$（$\lambda=10^{-4}$）防奇异；$N$ 正交化投影防数值漂移。

### 定义 5（LAX+CBF+JIC：安全感知预算化推理 + 关节环解耦）
**策略推理环**（10Hz，≤100ms/p99）：同 TEMPO-SAFE 定义 4，早退判据 $q^{\rm joint}_\ell = \min(q_\ell, q^{\rm succ}_\ell)$，$\ell^\ast = \min\{\ell: q^{\rm joint}_\ell \ge \tau_\ell\}$。
**输出**：目标位姿 $x_d$、成功率校准 $q^{\rm succ}_L$、上下文权重 $\beta$、CBF 状态 $h(x)$、ASM 修正 $F_{\rm avoid}$。
**关节控制环**（1kHz，独立线程，硬实时）：
- 读取最新 $x_d, q^{\rm succ}_L, \beta, F_{\rm avoid}$（双缓冲/环形缓冲区，无锁）
- 计算 $K_p(q^{\rm succ}_L)$，$J(q)$，$J^\dagger$，$N$
- 计算 $\tau_{\rm task}, \tau_{\rm null}, \tau_{\rm posture}$
- 发送 $\tau_{\rm cmd}$ 到电机驱动器
**CBF 优先级同 TEMPO-SAFE**：$h(x)<\epsilon$ 时强制 $\ell^\ast=L$ 并切换安全组合。

### 定义 6（测试时适配 = 推理时组合，合法性命题）
同 TEMPO-SAFE 定义 5：异常评分触发 → FAISS 检索经验库 $\mathcal E_r$ → 门先验调整 + 阈值收紧。
**新增**：检索时优先匹配「避障相似场景」+「关节配置相似」（关节角距离）；门先验向避障/冗余利用专家倾斜；材料板组合权重微调（仅在板内，不改变板结构）。
**评测全程无梯度更新、参数集合不变 ⇒ 合法性安全**。

### 定义 7（联合训练目标）
$$\mathcal L = \underbrace{\mathbb E_{(o,a,k,y,h,\omega,w^{\rm cf})}[\omega w^{\rm cf} \mathcal L_{\rm BC} + \lambda_1 \omega \mathcal L_{\rm conf} + \lambda_2 \omega \mathcal L_{\rm fault} + \lambda_3 \omega \mathcal L_{\rm hard} + \lambda_4 \omega \mathcal L_{\rm succ} + \lambda_5 \omega \mathcal L_{\rm ctx}]}_{\text{加权多任务损失}} + \underbrace{\mathbb E_\tau[\mathcal L_{\rm SRA}(\tau)]}_{\text{成功率一致性}} + \underbrace{\mathcal L_{\rm ASM} + \mathcal L_{\rm bal} + \mathcal L_{\rm JIC}}_{\text{避障+负载均衡+阻抗一致性}}$$
其中：
- $\mathcal L_{\rm succ} = \text{BCE}(q^{\rm succ}_L, y^{\rm succ})$
- $\mathcal L_{\rm conf} = \text{BCE}(q_L, y)$
- $\mathcal L_{\rm ctx} = \text{CE}(\beta_L, \beta^{\rm oracle})$，$\beta^{\rm oracle}$ 由离线帕累托分析得出的最优上下文权重
- $\mathcal L_{\rm JIC} = \|\tau_{\rm cmd} - \tau^{\rm expert}\|^2 + \lambda_{\rm null}\|N^\top J^\top F_{\rm task}\|^2$（零空间正交性正则）

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1 飞轮冷启动 + 反事实重加权（同 TEMPO-SAFE）
logs = collect_eval_logs()
D = align_and_segment(logs, win=20)
D += human_label(top_m(disagreement(model_ens, D)))
for seg in D:
    seg.w_cf = 1 + alpha * (seg.h > theta_h or policy_grad_norm(seg) > theta_g)
    seg.y_succ = trajectory_success(seg.traj_id)

# T2 联合训练（材料板固定为全池 Top-4 启动，后续迭代更新）
for epoch:
    for batch in D:
        w = sparse_gate_full_pool(k, o)           # 训练初期用全池 Top-2
        h, q_list, q_succ_list, f_hat, h_hat, beta_list = trunk_heads(o, k, w)
        
        delta_avoid = ASM(h_L_minus_1, x_avoid) if seg.is_avoid else ASM(...).detach()
        
        # JIC 监督：专家力矩轨迹（需专家演示含力矩/关节状态）
        tau_expert = compute_jic_torque(q_expert, x_d_expert, F_avoid_expert, q_succ_expert)
        tau_pred = jic_forward(q, qd, x_d, delta_avoid, q_succ_L)  # 可微前向
        
        loss = w_cf * w * BC(a, pi) \
             + l1 * w * BCE(q_L, y) \
             + l2 * w * CE(f_hat, f_weak) \
             + l3 * w * MSE(h_hat, h) \
             + l4 * w * BCE(q_succ_L, y_succ) \
             + l5 * w * CE(beta_L, beta_oracle) \
             + l6 * L_ASM(delta_avoid, a_expert_avoid) \
             + l7 * L_bal(w) \
             + l8 * SRA_trajectory_reg(traj_batch) \
             + l9 * MSE(tau_pred, tau_expert) \
             + l10 * null_ortho_reg(N, J)
        loss.backward(); opt.step()

# T3 离线材料板搜索 + 排行榜构建（核心新增）
for k in 1..32:
    # 贝叶斯优化搜索组合空间
    candidates = bayesian_search_combinations(
        pool=range(12), K_max=4, 
        obj=lambda S: evaluate_combination(S, k, val_set),  # 返回四维指标
        constraints=[latency <= B_lat, diversity >= D_min, coverage >= C_min],
        n_iter=200
    )
    # 帕累托前沿
    P_k = pareto_front(candidates, metrics=['SR', '-Lat', '-Eng', '-Viol'])
    # 取前 4 进材料板，前 8 进排行榜
    B_k = sorted(P_k, key=lambda x: x.SR, reverse=True)[:4]
    leaderboard_k = P_k[:8]
    save_material_board(B_k, k)
    save_leaderboard(leaderboard_k, k)

# T4 双头+上下文头阈值离线校准
for l in 1..L:
    tau_l = max{ t : P(y=1 & succ=1 | q_l>=t & q_succ_l>=t) >= 1 - delta_q }
# T5 经验库构建（标记避障/关节配置）
E_r = [(phi_bar_i, w_hat_i, y_i, f_i, is_avoid_i, q_joint_i) for i in D if flagged]
```

### 推理阶段（每 tick：策略环 10Hz + 关节环 1kHz）

```python
# === 策略推理环 (10Hz, ≤100ms) ===
def policy_tick(batch, N):
    lcap = budgeted_depth_cap(N, latency_model)
    for o, k in batch:
        # 1. CBF 几何检查（<0.1ms）
        h_cbf, F_avoid, x_avoid = compute_cbf_and_avoidance_force(o)
        
        # 2. 锦标赛选组合（<0.05ms）
        if h_cbf < epsilon:
            i_star = leaderboard_safety_fallback(k)  # 安全性最优组合
        else:
            beta = compute_context_weights(o, q_succ_est, rem_time, rem_energy, h_cbf)
            i_star = tournament_select(leaderboard[k], beta)
        
        S_star, w_prior = material_board[k][i_star]
        
        # 3. 正常路径：材料板内稀疏路由 + 联合早退
        h, l = trunk(o, k, adapters=gated_mixture_in_board(k, o, S_star, w_prior))
        while l < min(L, lcap):
            q_joint = min(q_l(l), q_succ_l(l))
            if q_joint >= tau_l: break
            h = block(l + 1); l += 1
        
        # 4. 输出：目标位姿 + 成功率校准 + 上下文权重 + CBF/ASM 信息
        x_d = head_pose(h)                    # SE(3) 目标位姿
        q_succ_L = q_succ_list[-1]
        beta_L = beta_list[-1]
        
        # 双缓冲写入共享内存（无锁，关节环读取）
        shared_buffer.write(x_d, q_succ_L, beta_L, F_avoid, h_cbf, k, i_star)
        
        chunk_H = 4 if (q_L >= tau_chunk and q_succ_L >= tau_chunk and h_cbf >= epsilon) else 1
        emit_chunk(x_d, H=chunk_H)
        anomaly_window.update(1 - min(q_L, q_succ_L))
    
    # 5. 异常触发：检索式门调整（仅调整板内权重 w_prior，不改变板结构）
    if anomaly_window.mean() >= tau_a:
        nn = faiss.search(phi_bar, E_r, n, prefer_avoid=True, prefer_joint_sim=True)
        for k in affected_tasks:
            w_prior[k] <- mix(w_prior[k], nn.w, eta=0.3)
            taus[k] <- [t - delta for t in taus[k]]
    
    latency_model.residual_ema_update(measured_step_time)


# === 关节控制环 (1kHz, 独立线程, 硬实时) ===
def joint_control_loop():
    while running:
        # 1. 读取最新策略输出（双缓冲，无锁）
        x_d, q_succ, beta, F_avoid, h_cbf, k, i_star = shared_buffer.read_latest()
        
        # 2. 读取机器人状态
        q, qd = robot.get_joint_state()  # 位置、速度
        
        # 3. 计算动力学量
        M = robot.mass_matrix(q)
        J = robot.jacobian(q)           # 6x9
        J_dyn_inv = dyn_inv(J, M)       # J^# = M^{-1}J^T(J M^{-1}J^T + λI)^{-1}
        N = I - J_dyn_inv @ J           # 零空间投影
        
        # 4. 刚度自适应
        K_p = K_min + (K_max - K_min) * (1 - q_succ)
        K_d = 2 * sqrt(K_p) * 0.7
        
        # 5. 任务空间阻抗
        x, xd = robot.fk(q), robot.fk_vel(q, qd)
        tau_task = J.T @ (K_p @ (x_d - x) + K_d @ (-xd)) + robot.gravity(q)
        
        # 6. 零空间避障投影
        if h_cbf < epsilon_safe:  # 更宽裕的阈值，提前介入
            F_avoid_scaled = F_avoid * (1 - h_cbf / epsilon_safe)  # 平滑过渡
            tau_null = N.T @ J.T @ F_avoid_scaled
        else:
            tau_null = 0
        
        # 7. 零空间姿态优化（可选）
        tau_posture = N.T @ K_posture @ (q_rest - q)
        
        # 8. 最终力矩指令
        tau_cmd = tau_task + tau_null + tau_posture
        
        # 9. 发送到电机（力矩模式或位置模式+力矩前馈）
        robot.send_torque(tau_cmd)
        
        # 10. 1kHz 精确定时
        precise_sleep(1ms)
```

## 5. 复杂度分析

| 项 | 量 | 说明 |
|---|---|---|
| 参数/显存 | trunk $P$ + ≈0.75M（微专家+门+五头+ASM）+ JIC 无参数 | 单实例服务 32 任务 × N 并发；材料板/排行榜仅存索引和四维向量，< 10KB |
| 训练 FLOPs/epoch | +12%（五头+ASM+JIC监督+负载均衡+SRA+上下文头） | 主干可冻结；JIC 监督仅在有专家力矩数据时计算 |
| 离线材料板搜索 | 32 任务 × 200 迭代 × 评估约 2min/组合 ≈ 21 GPU·小时 | 一次性投入，可并行化；搜索空间 $C(12,4)=495$，贝叶斯优化高效 |
| 推理-策略环（正常） | 适配器 FLOPs -65%（板内 Top-2 vs 全池 8）；锦标赛 <0.05ms；p50 深度 ≈ L/2 | 材料板压缩搜索空间，锦标赛开销可忽略 |
| 推理-策略环（CBF 触发） | 强制全深度 + 安全组合 ≈ +1.2ms | 触发率 < 2%，均摊 < 0.02ms/tick |
| 关节环（1kHz） | JIC 前向 ≈ 0.3ms（含动力学、雅可比、伪逆、矩阵乘） | C++ 实现 + Eigen，线程优先级 SCHED_FIFO，留 0.7ms 余量 |
| 检索 | $|\mathcal E_r|\le5\times10^3$，FAISS ≈1–2ms，仅异常触发 | 新增关节配置相似度维度 |
| 标注人力 | 主动标注 ≤10% 段（E1' 门）+ 专家力矩轨迹约 500 条（仅避障/精操作任务） | 关键段优先，反事实权重引导 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1（联合早退安全性）**：同 TEMPO-SAFE 命题 1，联合置信度 $\min(q, q^{\rm succ})$ 保守界控制步级分与成功率双指标。实测门：E2' 步级分损失 ≤1pp、成功率损失 ≤0.5pp。
- **命题 2（SRA 反事实重加权一致性）**：同 TEMPO-SAFE 命题 2。实测门：E1' 关键段伪标签精度 ≥90%，关键段动作 MSE ↓15%。
- **命题 3（材料板帕累托最优性）**：设验证集分布覆盖测试集分布（全支撑假设），贝叶斯优化以期望改进采集函数在有限预算内收敛到 $\epsilon$-帕累托前沿，则材料板 $\mathcal B_k$ 包含的组合在测试集上四维指标不劣于任意未搜索组合超过 $\epsilon$。论证：BO 收敛性理论 + 帕累托前沿定义。实测门：E6' 测试集成功率 ≥ 验证集 -2pp，四维加权分数无显著下跌。
- **命题 4（锦标赛选择一致性）**：锦标赛比较函数 $C(v_a,v_b;\beta)=\text{sign}(\beta^\top v_a - \beta^\top v_b)$ 保证若 $\beta$ 固定，胜者为 $\mathcal P_k$ 中线性标量化最优组合。上下文权重 $\beta$ 由上下文权重头输出或启发式计算，单调映射当前预算/安全裕度。实测门：E7' 不同预算/安全上下文下，锦标赛选择组合的实测四维加权分数 ≥ 贪心 Top-2 组合 +3%。
- **命题 5（JIC 零空间解耦）**：若 $N = I - J^\dagger J$ 为动力学一致性零空间投影，则 $\forall \tau_{\rm null} \in \text{Range}(N^\top)$，有 $J M^{-1} \tau_{\rm null} = 0$，即零空间力矩不产生任务空间加速度。ASM 避障力 $F_{\rm avoid}$ 经 $N^\top J^\top$ 投影后，仅影响零空间运动，主任务阻抗轨迹不变。论证：机器人控制标准定理（Khatib 1987, Dietrich 2015）。实测门：E8' 注入避障扰动，末端位置偏差 < 2mm（基线笛卡尔 ASM 8mm），关节速度平滑无抖动。
- **命题 6（刚度自适应安全性）**：$K_p = K_{\min} + (K_{\max}-K_{\min})(1-q^{\rm succ})$，当 $q^{\rm succ}\to 0$（低置信/危险）时 $K_p\to K_{\max}$（高刚度、精准跟踪、拒抗扰动）；当 $q^{\rm succ}\to 1$ 时 $K_p\to K_{\min}$（柔顺、安全交互）。CBF 触发时 $q^{\rm succ}$ 通常偏低，自动切换高刚度配合避障。实测门：E9' 低置信段位置跟踪误差 ↓40%，接触力峰值 ↓30%。
- **命题 7（评测合法性）**：同 TEMPO-SAFE 命题 5，全路径无梯度更新，参数集合不变。

## 7. 实验设计（E0'–E9'，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0' | 双头+上下文头联合校准 | 验证集联合 ECE + 权重头准确率 | 联合 ECE ≤ 0.05；权重头 Top-1 准确 ≥ 80% |
| E1' | 飞轮+SRA 产出 | 500 段人工对照；关键段伪标签精度；人工占比 | 关键段精度 ≥90%；整体 ≥85%；人工 ≤10% |
| E2' | 并发时延-质量-成功率 | N∈{1,4,8,16}：p50/p99 时延 × 步级分 × 成功率 | p99 ≤100ms；步级分损失 ≤1pp；成功率损失 ≤0.5pp |
| E3' | 材料板 vs 全池 vs 单体 | 32 任务成功率、显存、适配器 FLOPs | 材料板成功率 ≥ 全池 -0.5pp；适配器 FLOPs ≤ 全池 35% |
| E4' | 避障闭环（核心） | 注入动态避障扰动，TEMPO-RANK vs TEMPO-SAFE vs 静态策略 | 碰撞率 0%；成功率 +≥5pp vs TEMPO-SAFE |
| E5' | 成功率一致性消融 | 有/无 SRA、有/无 反事实重加权、有/无 成功率头 | 完整版成功率显著优于各消融（p<0.05） |
| E6' | 材料板泛化 | 测试集 vs 验证集四维指标；长尾任务（<50演示）表现 | 测试集 SR ≥ 验证集 -2pp；长尾任务 SR +≥8pp vs 全池 |
| E7' | 锦标赛 vs 贪心路由 | 不同预算/安全上下文下四维加权分数 | 锦标赛加权分数 ≥ 贪心 +3% |
| E8' | JIC 零空间解耦 | 避障时末端偏差、关节速度平滑度、主任务轨迹保持 | 末端偏差 < 2mm；关节速度谱峰值 ↓50% vs 笛卡尔映射 |
| E9' | 刚度自适应 | 低/高置信段位置误差、接触力、任务完成率 | 低置信段位置误差 ↓40%，接触力峰值 ↓30% |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1 | R-T1 | 伪标签在扰动轴系统性偏差 | SRA 双重校准；E1' 门：关键段精度 ≥90% | 仅轨迹级成败 + 固定全深度 |
| R-T2 | R-T2 | 双头分布漂移 → 早退错位 | 交叉校准；ECE 在线监控；硬度头收紧 | 固定全深度 |
| R-T3 | R-T3 | 并发延迟模型失配 → p99 尖刺 | 残差 EMA 再校准；保守 cap；稀疏路由降方差 | 串行 N=1 |
| R-T4 | R-T4 | 稀疏路由专家崩塌 | 负载均衡损失；E3' 门：利用率 ≥0.8 | 密集混合 (TEMPO) |
| R-T5 | R-T5 | ASM-CBF 过度保守 → 误触发 | $\epsilon$ 自适应（基于 $q^{\rm succ}$）；离线 FPR < 2% | 关闭 CBF，仅 ASM 软修正 |
| R-T6 | R-T6 | 微专家蒸馏长尾欠拟合 | 长尾走检索 + 门先验；蒸馏仅 Top-15 技能 | 取消蒸馏，全稀疏路由 |
| R-T7 | R-T7 | 材料板离线搜索过拟合验证集 | BO + 交叉验证；正则惩罚复杂度；E6' 门：测试集 SR ≥ 验证集 -2pp | 退回全池 Top-2 |
| R-T8 | R-T8 | 锦标赛在线开销/权重 $\beta$ 主观 | 锦标赛 <0.05ms；$\beta$ 自动计算（预算/裕度） | 固定 $\beta$，退回贪心 Top-2 |
| R-T9 | R-T9 | JIC 奇异点/数值不稳定/1kHz 跟不上 | 阻尼正则化；C++ Eigen + SCHED_FIFO；蒙特卡洛验证 | 退回笛卡尔 ASM+CBF |

## 9. 本轮最大风险

**一句话**：材料板离线搜索依赖验证集四维指标代理真实测试分布，若验证集覆盖不足（尤其长尾任务/极端扰动），搜到的帕累托前沿会在测试集失效，导致锦标赛在错误的前沿上选组合，且该偏差无在线纠偏机制（锦标赛仅在给定前沿内选），最终表现为成功率/安全性双双下跌。
<!-- ARTIFACT:END -->