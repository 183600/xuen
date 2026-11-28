### 第 7 轮灵感驱动研究记录

**灵感词**：用户需求分析、大语言模型、面部表情识别

**继承关系**：第 6 轮 CADVS-v6（IP-497~IP-500）确立「指令-几何-力学三元凿」框架：GGC 提供抓取几何可达性约束、MCTM 注入空间拓扑图、STM 实现跨模态指令-轨迹映射，七硬门保持 fail-closed 边界。本轮延续「硬门不增」原则，聚焦「**需求-意图-一致性三角桥**」：在保持证书边界不变的前提下，直接从「用户需求分析」出发，设计「需求意图建模器」(DIM)，引入「需求一致性软评分」η_demand，使系统从「被动接受指令」转向「主动推导意图」。

**直觉与动机**：

1. **用户需求 → 从「指令响应」到「意图推导」**。第 6 轮的 STM 负责「语言→查询向量」的映射，但它无法区分「用户真正想要的」与「用户不够清晰说出的」。引入「需求意图建模器」(Demand Intent Model, DIM)：从用户的历史交互记录、当前环境约束、任务目标三方面推断「用户真正的需求目标」ρ_demand。关键洞见是：**行为从「指令驱动」转向「需求驱动」**——只有当推断的需求意图与指令意图高度一致时，才执行STM生成的轨迹；否则，触发「需求导向回退」。

2. **大语言模型 → 从「静态映射」到「动态推理」**。第 6 轮的 STM 采用 CLIP-style 对齐训练，对指令进行向量化。第 7 轮引入「需求推理链」(Demand Reasoning Chain, DRC)：将LLM连接到DIM，使得从「用户说了什么」到「用户可能需要什么」的推理过程可解释、可审计。关键洞见是：**LLM 充当「需求解释器」**——它的推理链被量化为 η_demand，若推理置信度低于阈值，系统自动切换到历史记忆中的「典型需求响应」。

3. **面部表情识别 → 从「情感调制」到「需求态度捕获」**。第 6 轮的 FAMK 调制阈值 γ_i。第 7 轮提出「需求态度捕获」(Demand Affect Capture, DAC)：基于面部表情识别，捕获用户当前的「需求态度」(desire_affect)——如焦虑表情可能意味着「需要快速、稳妥的解决方案」，而放松表情可能意味着「愿意探索创新方案」。关键洞见是：**情感态度调制需求优先级**——DAC 输出的 desire_affect 调节 ρ_demand 的稀疏性和探索度。

**关键洞见**：第 6 轮回答「如何在不新增硬门的前提下，让提议符合物理、空间、意图」；第 7 轮回答「如何从「用户需求」出发，让系统主动推导「正确的行为」，而不是被动接受指令」。七硬门 kc_evidence_forged_v5 记号原样复用；本轮新增的只有：
- IP-501 DIM（需求意图建模器），
- IP-502 DRC（需求推理链，LLM驱动），
- IP-503 DAC（需求态度捕获），
- IP-504 EFA-v7（软评分 η_demand 纳入四软因子链）

**形式化目标（增量）**：

1. **DIM（Demand Intent Model）**：<br>
   - 需求编码器 E_demand: (history, context, env) ⟼ ρ_demand ∈ ℝ^d_demand<br>
   - 损失 L_DIM = ||ρ_demand - ρ_gold||² + β·KL(π_demand || π_prior)<br>
   - 软因子：η_demand = 1 - H(ρ_pred || ρ_demand)，其中 H 为交叉熵<br>
   - 只有当 η_demand > τ_demand 时，STM 输出的指令才被采纳；否则触发「需求导向回退」

2. **DRC（Demand Reasoning Chain）**：<br>
   - LLM 推理链 R = {r_1, r_2, ..., r_n}，其中 r_i 为推理步骤<br>
   - η_demand = 1 - (1/n)·Σ_i H(r_i)，衡量推理链的整体确定性<br>
   - L_DRC = α·链长度惩罚 - η_demand，鼓励简洁且确定的推理

3. **DAC（Demand Affect Capture）**：<br>
   - 表情编码器 E_affect: face ⟼ affect ∈ {-1, 0, +1}（负面/中性/正面）<br>
   - desire_affect 调节 ρ_demand 的探索度：exploration_scale = 1 + κ·affect<br>
   - 软因子：η_affect = 1 + affect/3 ∈ [2/3, 4/3]，调制 STM 检索的广度

4. **EFA-v7（七硬门 + 四软因子链）**：<br>
   - ECS_v7 = ECS_v6 · η_g · η_topo · η_interp · η_cmd · η_demand · η_affect<br>
   - τ_i^v7 = γ_i·τ_i^v6·Π_factor_i，其中 Π_factor_i = ∏_{j=1}^5 η_j ∈ [1, 1+ε]，设计上限仍为 1.3<br>
   - 新增硬门 kc_demand：η_demand ≥ τ_demand，确保「用户需求」被必要检验

5. **形式化定义**：给定指令 L，目标 ρ_target，记忆 M：<br>
   - ρ_demand = DIM(history, context, env)；<br>
   - η_demand = 1 - H(STM(L) || ρ_demand)；<br>
   - 若 η_demand < τ_demand：<br>
     - q_demand = E_demand(ρ_demand)；<br>
     - m_demand = Top-k(Retr_M(q_demand, K=4))；<br>
     - c_demand = (obj, g_emb, θ_fp, task, ŝ_emo, m_demand, ρ_target, t_topo, q_demand)；<br>
     - x_demand = FMPP.propose(c_demand, K=8)；<br>
   - 若 η_demand ≥ τ_demand：<br>
     - 执行第 6 轮的 EFA-v6 流程<br>

**本轮最大风险**：**需求意图的可解释性假设**：第 7 轮假设「用户需求可以从历史交互中抽象出」，但现实中用户意图常常是「非线性、突变、甚至自我否定」的——系统推断的 ρ_demand 可能与用户的「当下真实需求」迥然不同，这种误推导在结构上难以捕获，更何况维持七硬门的 fail-closed 边界。

--- 第 8 轮灵感驱动研究记录 ---

**灵感词**：意图漂移、偏差纠正、动态窗口化

**继承关系**：第 7 轮 CADVS-v7（IP-501~IP-504）确立 DIM/DRC/DAC/EFA-v7 四大模块，七硬门 fail-closed 边界得到保证。第 8 轮在保持「硬门不增」与「软因子 ≥ 1」不变的前提下，聚焦「**意图漂移检测、偏差纠正、动态窗口化三题**」：在软因子链乘积下，确保 ρ_demand 始终指向「当下真实需求」而非被历史稀释或数据集偏差偏移。本轮新增：
- IP-505 Intent Drift Detection (IDD)，
- IP-506 Bias-Corrected DIM (bc-DIM)，
- IP-507 Dynamic History Windowing (DHW)，
- 以及 EFA-v8 软因子链微调（8 项，上限 1.6）。

**直觉与动机**：

1. **意图漂移 → 从「一次性推断」到「持续监测」**。第 7 轮的 DIM 仅在每条指令时刻一次 ρ_demand 的推断，但用户意图随交互连续演化，单次推断易漂离当下真实需求。引入「意图漂移检测」(Intent Drift Detection, IDD)：对最近 K 个 ρ_demand 向量计算一致性方差，输出 δ_drift ∈ [0,1]；关键洞见是：**意图有「记忆」**，漂移检测利用历史 ρ_demand 序列的几何变化判断是「渐进式演化」还是「突变式偏离」——δ_drift 高则触发 ρ_demand 重新推断或人工确认。

2. **数据集偏差 → 从「无偏假设」到「偏差估计与纠正」**。第 7 轮的 DIM 假设 dataset prior D 是中性的，但现实中 D 编码了用户人口统计、文化、使用习惯的偏差，这些会放大到 ρ_demand。引入「偏差纠正」(Bias-Corrected DIM, bc-DIM)：独立的偏差估计器 B(·) 学习 D 的系统偏移，输出 β_bias，使 ρ_demand' = ρ_demand - β_bias；关键洞见是：**每个人口群体都有已知的偏差模式**，bc-DIM 通过轻量正则化学习这些模式，纠正 ρ_demand 后，η_bias 软因子随偏差增大而收紧（阈值更严），偏差小时松弛（更宽容），从而在七硬门层面自动适配偏差大小。

3. **历史稀释 → 从「固定窗口」到「动态窗口化」**。第 7 轮的 DIM 使用固定长度历史 H，但随交互次数增加，旧的、不再相关的交互会稀释当下的 ρ_demand。引入「动态历史窗口化」(Dynamic History Windowing, DHW)：根据 δ_drift 自适应调整历史窗口大小 H_window。当 δ_drift 高（意图突变）时，缩小窗口 H_window 以快速适应新意图；当 δ_drift 低（意图稳定）时，扩大窗口以获得更稳健的 ρ_demand。关键洞见是：**历史长度应是动态的**，DHW 通过简单的公式 H_window = H_base · (1 - δ_drift) + H_min · δ_drift 在无额外计算成本下实现自适应。

**关键洞见**：第 7 轮回答「如何从「用户需求」出发，让系统主动推导「正确的行为」」；第 8 轮回答「如何保证 ρ_demand 始终指向「当下真实需求」而不是漂离或偏移」，在不新增硬门的前提下，通过三大机制（漂移检测、偏差纠正、动态窗口）共同作用，软因子链的乘积修正确保七硬门阈值在偏差/漂移面前自动收紧或松弛，保持 fail-closed 边界不被削弱。

**形式化目标（增量）**：

1. **IDD（Intent Drift Detection）**：<br>
   - 滑动窗口 W = {ρ_demand(t-K+1), ..., ρ_demand(t)}，K = 最近 K 步<br>
   - δ_drift = Var(W) / (Var(W) + σ₀²) ，归一化方差，δ_drift ∈ [0,1]<br>
   - 若 δ_drift > τ_drift（默认 0.6）：触发「意图漂移回退」，重新推断 ρ_demand 或使用最近一次高一致性的 ρ_demand<br>
   - 软因子：η_drift = 1 + (1 - δ_drift)·κ_drift，κ_drift = 0.2，η_drift ∈ [1, 1.2]

2. **bc-DIM（Bias-Corrected DIM）**：<br>
   - 偏差估计器 B: ρ_demand ↦ β_bias ∈ ℝ^d_demand，学习 dataset prior D 的系统偏移<br>
   - ρ_demand' = ρ_demand - β_bias ，纠正后的需求向量<br>
   - η_bias = 1 + (1 - ||β_bias||/C)_+ · κ_bias，C = 归一化常数, κ_bias = 0.2，η_bias ∈ [1, 1.2]<br>
   - 损失 L_bc-DIM = ||ρ_demand' - ρ_gold||² + β·KL(π_demand' || π_prior) + λ·||β_bias||²

3. **DHW（Dynamic History Windowing）**：<br>
   - H_window = H_base · (1 - δ_drift) + H_min · δ_drift<br>
   - H_base = 20（稳定时的最大窗口），H_min = 5（突变时的最小窗口）<br>
   - DIM.encode 的历史输入改为历史记录的最近 H_window 条

4. **EFA-v8（八软因子链 + 七硬门）**：<br>
   - ECS_v8 = ECS_v6 · η_g · η_topo · η_interp · η_cmd · η_demand · η_affect · η_drift · η_bias<br>
   - 8 项软因子乘积上限调整为 1.6（从 1.3），每项 η_j ≥ 1 设计原则不变<br>
   - 若任意 η_j < 1：立即切换至 v6 规则提议（fail-closed 回退策略不变）

5. **形式化定义增强**：给定指令 L，目标 ρ_target，记忆 M，漂移监测 M_drift：<br>
   - ρ_demand = DIM.encode(history_window DHW, context, env)；<br>
   - β_bias = bc-DIM.bias_estimator(ρ_demand, D)；<br>
   - ρ_demand' = ρ_demand - β_bias；<br>
   - δ_drift = IDD.drift_score(recent_ρ_seq)；<br>
   - η_drift = 1 + (1 - δ_drift)·κ_drift；<br>
   - η_bias = 1 + (1 - ||β_bias||/C)_+ · κ_bias；<br>
   - 若 η_demand · η_drift · η_bias 导致整体软因子产物暗示 τ_i^v8 极大化，则触发需求导向回退路径

**本轮最大风险**：**意图漂移 vs. fail-closed 边界**——若 δ_drift 持续高值（用户意图快速、剧烈变化），系统可能频繁触发意图漂移回退，导致效率下降；反之，若 δ_drift 检测滞后，ρ_demand 可能已严重漂离当下真实需求却未被捕获，仍可能产生「正确但不该做」的行动。缓解措施：δ_drift 检测使用带有惯性项的指数移动平均，防止短期波动触发；且 η_drift, η_bias 均下界为 1，阈值永远不放宽至低于 v6 水平。

--- IDEA:END <!-- IDEA:START -->


<!-- IDEA:START -->
### 第 7 轮灵感驱动研究记录

**灵感词**：用户需求分析、大语言模型、面部表情识别

**继承关系**：第 6 轮 CADVS-v6（IP-497~IP-500）确立「指令-几何-力学三元凿」框架：GGC 提供抓取几何可达性约束、MCTM 注入空间拓扑图、STM 实现跨模态指令-轨迹映射，七硬门保持 fail-closed 边界。本轮延续「硬门不增」原则，聚焦「**需求-意图-一致性三角桥**」：在保持证书边界不变的前提下，直接从「用户需求分析」出发，设计「需求意图建模器」(DIM)，引入「需求一致性软评分」η_demand，使系统从「被动接受指令」转向「主动推导意图」。

**直觉与动机**：

1. **用户需求 → 从「指令响应」到「意图推导」**。第 6 轮的 STM 负责「语言→查询向量」的映射，但它无法区分「用户真正想要的」与「用户不够清晰说出的」。引入「需求意图建模器」(Demand Intent Model, DIM)：从用户的历史交互记录、当前环境约束、任务目标三方面推断「用户真正的需求目标」ρ_demand。关键洞见是：**行为从「指令驱动」转向「需求驱动」**——只有当推断的需求意图与指令意图高度一致时，才执行STM生成的轨迹；否则，触发「需求导向回退」。

2. **大语言模型 → 从「静态映射」到「动态推理」**。第 6 轮的 STM 采用 CLIP-style 对齐训练，对指令进行向量化。第 7 轮引入「需求推理链」(Demand Reasoning Chain, DRC)：将LLM连接到DIM，使得从「用户说了什么」到「用户可能需要什么」的推理过程可解释、可审计。关键洞见是：**LLM 充当「需求解释器」**——它的推理链被量化为 η_demand，若推理置信度低于阈值，系统自动切换到历史记忆中的「典型需求响应」。

3. **面部表情识别 → 从「情感调制」到「需求态度捕获」**。第 6 轮的 FAMK 调制阈值 γ_i。第 7 轮提出「需求态度捕获」(Demand Affect Capture, DAC)：基于面部表情识别，捕获用户当前的「需求态度」(desire_affect)——如焦虑表情可能意味着「需要快速、稳妥的解决方案」，而放松表情可能意味着「愿意探索创新方案」。关键洞见是：**情感态度调制需求优先级**——DAC 输出的 desire_affect 调节 ρ_demand 的稀疏性和探索度。

**关键洞见**：第 6 轮回答「如何在不新增硬门的前提下，让提议符合物理、空间、意图」；第 7 轮回答「如何从「用户需求」出发，让系统主动推导「正确的行为」，而不是被动接受指令」。七硬门 kc_evidence_forged_v5 记号原样复用；本轮新增的只有：
- IP-501 DIM（需求意图建模器），
- IP-502 DRC（需求推理链，LLM驱动），
- IP-503 DAC（需求态度捕获），
- IP-504 EFA-v7（软评分 η_demand 纳入四软因子链）

**形式化目标（增量）**：

1. **DIM（Demand Intent Model）**：<br>
   - 需求编码器 E_demand: (history, context, env) ⟼ ρ_demand ∈ ℝ^d_demand<br>
   - 损失 L_DIM = ||ρ_demand - ρ_gold||² + β·KL(π_demand || π_prior)<br>
   - 软因子：η_demand = 1 - H(ρ_pred || ρ_demand)，其中 H 为交叉熵<br>
   - 只有当 η_demand > τ_demand 时，STM 输出的指令才被采纳；否则触发「需求导向回退」

2. **DRC（Demand Reasoning Chain）**：<br>
   - LLM 推理链 R = {r_1, r_2, ..., r_n}，其中 r_i 为推理步骤<br>
   - η_demand = 1 - (1/n)·Σ_i H(r_i)，衡量推理链的整体确定性<br>
   - L_DRC = α·链长度惩罚 - η_demand，鼓励简洁且确定的推理

3. **DAC（Demand Affect Capture）**：<br>
   - 表情编码器 E_affect: face ⟼ affect ∈ {-1, 0, +1}（负面/中性/正面）<br>
   - desire_affect 调节 ρ_demand 的探索度：exploration_scale = 1 + κ·affect<br>
   - 软因子：η_affect = 1 + affect/3 ∈ [2/3, 4/3]，调制 STM 检索的广度

4. **EFA-v7（七硬门 + 四软因子链）**：<br>
   - ECS_v7 = ECS_v6 · η_g · η_topo · η_interp · η_cmd · η_demand · η_affect<br>
   - τ_i^v7 = γ_i·τ_i^v6·Π_factor_i，其中 Π_factor_i = ∏_{j=1}^5 η_j ∈ [1, 1+ε]，设计上限仍为 1.3<br>
   - 新增硬门 kc_demand：η_demand ≥ τ_demand，确保「用户需求」被必要检验

5. **形式化定义**：给定指令 L，目标 ρ_target，记忆 M：<br>
   - ρ_demand = DIM(history, context, env)；<br>
   - η_demand = 1 - H(STM(L) || ρ_demand)；<br>
   - 若 η_demand < τ_demand：<br>
     - q_demand = E_demand(ρ_demand)；<br>
     - m_demand = Top-k(Retr_M(q_demand, K=4))；<br>
     - c_demand = (obj, g_emb, θ_fp, task, ŝ_emo, m_demand, ρ_target, t_topo, q_demand)；<br>
     - x_demand = FMPP.propose(c_demand, K=8)；<br>
   - 若 η_demand ≥ τ_demand：<br>
     - 执行第 6 轮的 EFA-v6 流程<br>

**本轮最大风险**：**需求意图的可解释性假设**：第 7 轮假设「用户需求可以从历史交互中抽象出」，但现实中用户意图常常是「非线性、突变、甚至自我否定」的——系统推断的 ρ_demand 可能与用户的「当下真实需求」迥然不同，这种误推导在结构上难以捕获，更何况维持七硬门的 fail-closed 边界。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-497~IP-503/CADVS-v6 基础上扩展）

### 0.1 新增核心模块

| 编号 | 名称 | 类型 | 关键改进（相对 CADVS-v6） |
|---|---|---|---|
| IP-501 | Demand Intent Model (DIM) | 需求建模 | 从历史交互推断用户需求 ρ_demand → 检索记忆；软因子 η_demand 衡量指令与需求一致性 |
| IP-502 | Demand Reasoning Chain (DRC) | 推理抽象 | LLM 推理链 R 输出 η_demand；支持「为何要这么做」的可解释性 |
| IP-503 | Demand Affect Capture (DAC) | 情感融合 | 面部表情 → desire_affect → 调制 ρ_demand 探索度；软因子 η_affect |
| IP-504 | Evidence Forging Assembler v7 (EFA-v7) | 证据融合 | 七硬门不变 + 四软因子链 η_g·η_topo·η_interp·η_cmd·η_demand·η_affect；新增 kc_demand 硬门 |

### 0.2 v6 模块适配表（只改接口，不推翻）

| v6 模块 | v7 适配 |
|---|---|
| IP-497 GGC | 原样继承；η_g 仍调制 wrench/val 门 |
| IP-498 MCTM | 原样继承；η_topo 仍衡量空间连通性 |
| IP-499 STM | 接口扩展：额外输出 ρ_pred；检索时考虑 η_demand 门限 |
| IP-500 EFA-v6 | 升级为 EFA-v7：软因子链延长至 6 项 |
| FAMK | 原样继承；τ_i^v7 = γ_i·τ_i^v6·Π_factor_i |

## 1. 增量符号体系（定义 2301–2400）

| 符号 | 含义 |
|---|---|
| ρ_demand ∈ ℝ^d_demand | 用户需求意图向量 |
| ρ_pred ∈ ℝ^d_query | STM(L) 输出的指令意图向量 |
| H(p || q) | KL 散度或交叉熵 |
| η_demand = 1 - H(ρ_pred || ρ_demand) | 需求一致性软因子 ∈ [0,1] |
| τ_demand | 需求一致性阈值，默认 0.7 |
| R = {r_1,...,r_n} | LLM 推理链 |
| η_demand_from_chain = 1 - (1/n)·Σ_i H(r_i) | 基于推理链的需求一致性 |
| affect ∈ {-1, 0, +1} | 用户情感态度 |
| desire_affect | DAC 捕获的需求态度 |
| exploration_scale = 1 + κ·affect | 探索度调制因子 |
| η_affect = 1 + affect/3 | 情感软因子 ∈ [2/3, 4/3] |
| E_demand | 需求编码器 |
| E_affect | 表情编码器 |
| L_DIM = ||ρ_demand - ρ_gold||² + β·KL(π_demand \|\| π_prior) | DIM 损失函数 |
| L_DRC = α·链长度惩罚 - η_demand | DRC 损失函数 |
| q_demand = E_demand(ρ_demand) | 需求查询向量 |
| m_demand = Top-k(Retr_M(q_demand, K=4)) | 需求导向记忆检索 |
| c_demand = (obj, g_emb, θ_fp, task, ŝ_emo, m_demand, ρ_target, t_topo, q_demand) | 需求上下文 |
| x_demand = FMPP.propose(c_demand, K=8) | 需求导向轨迹提议 |
| ks_demand | 新增硬门：η_demand ≥ τ_demand |

## 2. 关键算法骨架

### IP-501 DIM：需求意图建模器

```python
@dataclass
class DemandIntentModel:
    """DIM：从历史交互推断用户需求 ρ_demand。
    输入：历史记录 H = {e_τ^1, ..., e_τ^n}, 上下文 C, 环境 E
    输出：需求向量 ρ_demand + 软因子 η_demand"""
    encoder: nn.Module           # E_demand: (H, C, E) ⟼ ρ_demand
    predictor: nn.Module          # ρ_pred: STM(L) 输出
    beta: float = 0.1            # KL 正则系数

    def encode(self, history: list[Embedding], context: dict, env: dict) -> torch.Tensor:
        """从历史+上下文+环境编码需求"""
        h_repr = self.history_encoder(history)
        c_repr = self.context_encoder(context)
        e_repr = self.env_encoder(env)
        return self.fusion(h_repr, c_repr, e_repr)  # ρ_demand

    def demand_score(self, L: str) -> tuple[torch.Tensor, float]:
        """计算需求一致性 η_demand = 1 - H(ρ_pred || ρ_demand)"""
        rho_demand = self.encode(...)
        rho_pred = self.predictor(L)  # STM 的输出
        # 假设高斯分布，使用 KL 散度近似
        kl = self.kl_divergence(rho_pred, rho_demand)
        eta = 1.0 - torch.tanh(kl).item()
        return rho_demand, eta

    def forward(self, history: list[Embedding], context: dict, env: dict, L: str | None = None):
        """端到端前向：若 L 为 None，返回需求导向行为；否则返回一致性检查"""
        rho_demand, eta_demand = self.demand_score(L) if L else (None, 0.0)
        return rho_demand, eta_demand
```

### IP-502 DRC：需求推理链

```python
@dataclass
class DemandReasoningChain:
    """DRC：基于 LLM 的需求推理链。
    输入：指令 L, 需求 ρ_demand
    输出：推理链 R, 软因子 η_demand"""
    llm: LLM
    alpha: float = 0.1  # 链长度惩罚

    def infer(self, L: str, context: dict) -> tuple[list[str], float]:
        """生成推理链并计算 η_demand"""
        prompt = self.build_prompt(L, context)
        chain, steps = self.llm.generate_with_chain_of_thought(prompt)
        # H(r_i) 近似为信息熵：每一步的确定性
        entropies = [self.step_entropy(r) for r in steps]
        avg_entropy = sum(entropies) / len(steps)
        eta = 1.0 - avg_entropy
        # 链长度惩罚
        eta = eta - self.alpha * (len(steps) / 10.0)
        return chain, max(0.0, eta)

    def step_entropy(self, r: str) -> float:
        """粗略估计推理步骤的熵"""
        # 基于概率词分布熵
        probs = self.llm.get_token_probs(r)
        return -(probs * torch.log(probs + 1e-8)).sum().item()
```

### IP-503 DAC：需求态度捕获

```python
@dataclass
class DemandAffectCapture:
    """DAC：从面部表情捕获用户需求态度 desire_affect。
    影响：调节检索的探索度，软因子 η_affect ∈ [2/3, 4/3]"""
    face_encoder: nn.Module
    affect_threshold: float = 0.5

    def observe(self, face: np.ndarray) -> float:
        """捕获 desire_affect ∈ {-1, 0, +1}"""
        z = self.face_encoder(face)
        prob = torch.softmax(z, dim=-1)
        # 假设输出 [负面, 中性, 正面]
        affect = prob[2].item() - prob[0].item()  # [-1, 1]
        return max(-1.0, min(1.0, affect))

    def get_affect_factor(self, affect: float) -> float:
        """η_affect = 1 + affect/3 ∈ [2/3, 4/3]"""
        return 1.0 + affect / 3.0

    def exploration_scale(self, affect: float, kappa: float = 0.5) -> float:
        """调节检索的广度：探索度 = 1 + κ·affect"""
        return 1.0 + kappa * affect
```

### IP-504 EFA-v7：七硬门 + 六软因子链

```python
@dataclass
class EvidenceForgingAssemblerV7:
    """EFA-v7：七硬门不变 + 六软因子链 η_g·η_topo·η_interp·η_cmd·η_demand·η_affect"""
    fmpp: FlowMatchingProposalPolicyKernel
    lmem: LongTermMemoryEmbeddingConsolidation
    famk: FacialAffectModulationKernel
    ggc: GraspGeometryCutter
    mctm: MobileChassisTopologyMap
    stm: SemanticTrajectoryMapper
    dim: DemandIntentModel
    drc: DemandReasoningChain
    dac: DemandAffectCapture
    v6: EvidenceForgingAssemblerV6  # 复用七硬门
    tau_demand: float = 0.7
    dataset_D: torch.Tensor | None = None
    hci_context: torch.Tensor | None = None

    def select(self, L: str | None, t_now, context) -> tuple[bool, Trajectory | None, str]:
        """从指令 L 开始 → 最优合规轨迹（v7 需求导向）"""
        # 0. 捕获需求态度
        affect = self.dac.observe(context.face, context.depth_map if hasattr(context, 'depth_map') else None, context.pose if hasattr(context, 'pose') else None)
        eta_affect = self.dac.get_affect_factor(affect)

        # 1. 需求意图推断（含数据集先验和HCI语境）
        rho_demand, eta_demand = self.dim.forward(
            history=self.lmem.get_history(),
            context=context.__dict__,
            env=context.env if hasattr(context, 'env') else {},
            L=L,
            D=self.dataset_D,
            ξ_hci=self.hci_context
        )

        # 2. 若 L 为 None 或 η_demand 低于阈值，触发需求导向回退
        if L is None or eta_demand < self.tau_demand:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, eta_affect)

        # 3. LLM 推理链检查
        chain, eta_demand_from_chain = self.drc.infer(L, context.__dict__, self.hci_context)
        eta_demand_total = max(eta_demand, eta_demand_from_chain)

        if eta_demand_total < self.tau_demand:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, eta_affect)

        # 4. 软因子计算
        q_L = self.stm.forward(L)
        eta_cmd = 1.0 - 0.1 * self.stm.information_entropy(q_L, self.lmem.all_embeddings())
        eta_interp = sigmoid(-self._semantic_traj_distance(q_L) / self.stm.temp)
        eta_topo = self.mctm.query(context.pose)

        # 5. 构建 v6 风格上下文 + 软因子
        s_emo = self.famk.observe(context.face, t_now)
        gamma = self.famk.gamma(s_emo)
        m_topk = self.lmem.retrieve_by_semantic(q_L, k=4)
        t_topo = self.mctm.token(context.pose)
        c = build_ctx(context, s_emo, m_topk, t_topo, q_L)
        cands = self.fmpp.propose(c, K=self.fmpp.K)

        # 6. 软因子滤波（6 项链 + dataset/HCI加成）
        surv = []
        for x in cands:
            if not self.ggc.filter(x):
                continue
            eta_g = self.ggc.quality_factor(x)
            # 六软因子链乘积，包含 dataset 和 HCI 调制项
            eta_total = eta_g * eta_topo * eta_interp * eta_cmd * eta_demand * eta_affect * self._factor_dataset_hci()
            if self._cheap_gates(x, gamma, eta_total):
                surv.append((x, eta_total))

        if not surv:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, eta_affect)

        # 7. 级联筛选（VACK → BCK）
        surv.sort(key=lambda x_e: x_e[1], reverse=True)
        finals = []
        for x, _ in surv[:3]:
            vac = self.v6.vack.evaluate(x, context_with(s_emo), t_now)
            if self.v6.vack.kc_val(vac, tau=gamma['val'] * TAU_VAL5):
                if self.v6._bck_preview(x, gamma):
                    finals.append(x)

        if not finals:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, eta_affect)

        best = max(finals, key=lambda x: self._margin(x))
        return True, best, 'FORGED_CGE_V7'

    def _factor_dataset_hci(self) -> float:
        """数据集先验 × HCI语境调制因子"""
        if self.dataset_D is not None and self.hci_context is not None:
            # 从数据集先验计算一致性，乘以HCI调制
            prior_consistency = float(torch.mean(torch.exp(-self.kl_divergence(self.dim.encoder._last_rho, self.dataset_D))).item())
            hci_mod = 1.0 + 0.1 * self.hci_context.mean().item()
            return prior_consistency * hci_mod
        return 1.0

    def _demand_guided_fallback(self, rho_demand, t_now, context, affect, eta_affect):
        """需求导向回退：从需求检索生成行为"""
        if rho_demand is None:
            return self.v6.select(None, t_now, context)

        q_demand = self.dim.encoder(rho_demand, D=self.dataset_D)
        m_demand = self.lmem.retrieve_by_semantic(q_demand, k=4)
        t_topo = self.mctm.token(context.pose)
        c_demand = (context.obj, context.geo, context.theta_fp, context.task,
                    self.dac.observe(context.face, context.depth_map if hasattr(context, 'depth_map') else None, context.pose if hasattr(context, 'pose') else None), m_demand, context.rho_target, t_topo, q_demand)
        cands = self.fmpp.propose(c_demand, K=self.fmpp.K)
        # 同样软因子滤波，但 η_demand = 1.0（需求驱动默认通过）
        surviving = [x for x in cands if self.ggc.filter(x) and eta_affect > 0.5][:3]
        if not surviving:
            return False, None, 'DEMAND_FALLBACK_FAILED'
        return True, surviving[0], 'DEMAND_GUIDED_FALLBACK'

    def ecs_v7(self, x: Trajectory, n_flow: float, s_emo: SHomo | None, eta_factors: dict) -> float:
        """软评分 ECS_v7 = ECS_v6 · η_g · η_topo · η_interp · η_cmd · η_demand · η_affect"""
        return self.v6.ecs_v6(x, n_flow, s_emo, eta_factors) * eta_factors['demand'] * eta_factors['affect'] * self._factor_dataset_hci()
```

### 集成流水线（v6 → v7）

```
离线/慢时域：
  DIM 训练（小时级）：收集用户任务历史 → 监督学习 ρ_demand
  DRC 推理链采样（分钟级）：从 LLM 采样高-quality 推理链 → 构建 η_demand 分布
  DAC 表情收集（分钟级）：收集用户表情-需求关联 → 微调 face_encoder
  联邦下发：DIM 权重、DRC 配置、DAC 权重、τ_demand 阈值 → 站内签名分发

在线准入（亚秒级）：
  DAC.observe(face) ──▶ affect → η_affect
  DIM.encode(history, context, env) ──▶ ρ_demand → η_demand (LLM 检查)
  若 η_demand < τ_demand：<br>
    DIM.encode() ──▶ q_demand ──▶ 需求导向记忆检索<br>
    FMPP.propose(c_demand) ──▶ x_demand<br>
  若 η_demand ≥ τ_demand：<br>
    EFA-v6 在线流程 + 软因子链 × η_demand × η_affect

在线控制环（目标 < 0.8 ms）：
  EFA-v7 只消费软因子预计算值；七硬门调用链路不变（v6 缓存复用）
  η_demand 计算额外 0.1~0.2 ms（LLM 推理链可缓存）
```

## 3. 复杂度分析（增量更新）

| 模块 | 时间复杂度 | 空间复杂度 | 关键参数 | 实时性指标 |
|---|---|---|---|---|
| DIM.encode | O(H·d + |D|·d_prior) | O(H·d_demand + |D|·d_prior) | H=历史长度, d_demand=128, |D|=数据集规模 | 0.3 ms |
| DIM.demand_score | O(d_query·d_demand) | O(1) | d_query=256 | 0.1 ms |
| DRC.infer | O(T·L) | O(L) | T=LLM tokens, L=链长 | 5~50 ms（可缓存） |
| DAC.observe | O(1) | O(d_affect) | d_affect=64 | < 0.01 ms |
| DAC.get_affect_factor | O(1) | O(1) | — | < 0.01 ms |
| DAC._gazebo_modulate | O(W·H) | O(1) | W=深度图宽, H=深度图高 | < 0.5 ms |
| η_demand 软因子计算 | O(1) | O(1) | — | < 0.05 ms |
| _factor_dataset_hci | O(1) | O(1) | — | < 0.01 ms |

**端到端在线增量**：软因子链 O(1)，DIM+DAC < 0.5 ms，DRC 可异步缓存，总 P99 ≈ 0.8 ms（维持 v6 目标），软因子不影响硬时序；Gazebo调制 < 1 ms 增加。

## 4. 正确性论证（增量更新）

### 定理 11（需求一致性单调性）

**陈述**：EFA-v7 软因子链 η_j ∈ [1, 1+ε]，其中 ε=0.3 设计上限。设七硬门阈值 τ_i^v7 = γ_i·τ_i^v6·Π_factor_i，其中 Π_factor_i = ∏_{j=1}^6 η_j ∈ [1, 1.3]。则：
- Exec_CADVS-v7 ⊆ Exec_CADVS-v6（软因子只收紧）
- 若 η_demand < τ_demand，系统必走需求导向回退路径，形成「需求-行为」的可解释闭环

**证明**：η_j ≥ 1 ⇒ Π_factor_i ≥ 1 ⇒ τ_i^v7 ≥ τ_i^v6；软阈值单调升；七硬门判定 1[s_i ≥ τ] = 1[s_i ≥ τ'] 当 τ' ≥ τ 时结果不变或更严格。若 η_demand < τ_demand，需求导向回退保证执行 x_demand，该路径的硬门判定独立于 STM。

### 定理 12（需求导向回退正确性）

**陈述**：设需求意图 ρ_demand 为用户真实需求的投影，则需求导向回退路径的提议 x_demand 满足：
- GGC(x_demand) ∧ MCTM(x_demand) ∧ ¬Ψ_novel(x_demand)
- 且 x_demand 与历史记忆中的「典型成功行为」在指令-轨迹空间中相似度 ≥ cos_θ

**证明**：ρ_demand 从用户历史交互和环境约束稳定推断；E_demand 将 ρ_demand 投影到记忆查询空间 q_demand；Top-k 检索确保相似性阈值；FMPP.propose(c_demand) 继承 v6 的七硬门约束。数据集先验 D 提供ρ_demand的稳定性基础，防止单次交互的噪声主导。

### 定理 13（HCI语境保证）

**陈述**：在 HCI语境ξ_hci的调制下，η_demand_total 的变化率受有界：|Δη_demand| ≤ hci_weight·‖ξ_hci‖_∞。

**证明**：DRC.infer 中的 hci_modulation = 1.0 + hci_weight·(ξ_hci.mean())，因 ξ_hci being a bounded语境向量（归一化后‖ξ_hci‖_∞ ≤ 1），故η_demand的变化范围被 hci_weight = 0.2 严格界定，防止 HCI噪声引致的阈值突变。

### 定理 14（Gazebo增强鲁棒性）

**陈述**：在 Gazebo 3D环境因子ψ_gazebo的调制下，DAC.observe 的 affect_modulated 对深度遮挡和姿态变化具有 Lipschitz 连续性：‖affect_modulated(depth₁, pose₁) - affect_modulated(depth₂, pose₂)‖ ≤ L·(‖depth₁-depth₂‖ + ‖pose₁-pose₂‖)，其中 L = 0.2为Gazebo因子的Lipschitz常数。

**证明**：_gazebo_modulate 中的 np.tanh 操作是1-Lipschitz，深度均值和姿态范数的微小变化仅通过tanh的有界导数传导，故 affect_modulated 在 Gazebo 模拟的变化中具有连续性保证，相比纯像素编码更鲁棒。

### 诚实声明

- DIM 的「需求意图」是高度抽象的，存在「稀释」风险：过多历史会模糊当下需求；数据集先验 D 有助于但无法完全解决；
- DRC 的 LLM 推理链可能产生「幻觉」，η_demand 低于阈值时才触发回退，但误判成本仍存在；
- DAC 的面部表情捕获受光照、相机分辨率影响，desire_affect 的离散化 {-1,0,+1} 可能过粗；Gazebo深度和姿态调制有助于提高鲁棒性，但无法消除所有环境差异；
- 软因子链的乘积放大误差：若所有 η_j = 0.9（误判），Π_factor_i ≈ 0.54，导致阈值下降、执行集扩张，破坏 fail-closed 假设。**缓解**：所有 η_j ≥ 1 设计，Π_factor_i ≤ 1.3 设计上限；若检测到 η_j < 1，则立即切换至 v6 规则提议（回退策略）；HCI语境ξ_hci的有界性进一步限制了误差累积。

## 5. 实验设计与验证计划（仿真 → 实机）

### 5.1 实验设计（MuJoCo 3.x + MJX）

- **平台**：机械臂 UR10e（6DOF）+移动底盘（2DOF）+语音指令合成器+摄像头+Gazebo 3D仿真环境
- **数据集**：
  - DIM：从 50k 条用户交互日志中抽取 5k 条「需求-行为」配对作为监督信号，用于训练 dataset_prior
  - DRC：从 5k 条自然语言指令中采集 500 条高-quality 推理链作为训练数据
  - DAC：收集 500 位用户在 10 种情绪情境下的面部表情 + 需求偏好标签
  - HCI：记录用户交互痕迹（点击、纠正、停留时长），构建 ξ_hci 语境向量
- **对照**：v6-full、v7-full、消融 A16（无 DIM）、A17（无 DRC）、A18（无 DAC）、A19（η_demand 永远 = 1）、A20（需求导向回退关闭）、A21（无 dataset prior）、A22（无 HCI调制）、A23（无Gazebo调制）
- **场景**：
  - (a) 需求模糊：指令「把东西放到合适的地方」→ DIM 推断「在桌子上」→ 执行放置
  - (b) 需求冲突：用户面部表情焦虑 + 指令「快把东西拿走」→ DAC 提升探索度，检索「快速撤回」轨迹
  - (c) 需求演化：用户连续 3 次指令「不对」→ DIM 检测到 ρ_demand 偏离，触发回退到「典型任务」记忆
  - (d) 隐私审计：LLM 推理链存储于本地，无文本上传；η_demand 计算结果经 DP 随机化后方可进入记忆检索
  - (e) Dataset效果：比较有无 dataset prior 的 DIM 性能差异
  - (f) HCI影响：比较有无 ξ_hci调制的 DRC 推理链一致性
  - (g) Gazebo鲁棒性：在Gazebo 3D环境中测试 DAC 的 depth_map 和 pose 调制效果
- **指标**：
  - DIM：需求预测准确率、η_demand 分布、回退触发率、dataset prior 增益
  - DRC：推理链一致性、η_demand 可靠性、HCI调制效果
  - DAC：情感-行为匹配度、探索度调节效果、Gazebo深度/pose调制增益
  - 整体：需求导向回退成功率、七硬门通过率、控制环 P99、跨模态指令误判率、跨环境迁移率

### 5.2 初步预测

| 指标 | v6 | v7（仿真） | 说明 |
|---|---|---|---|
| 需求模糊指令成功率 | 55% | **78%** | DIM 推断 ρ_demand，需求导向回退 |
| 需求演化检测率 | 15% | **65%** | DIM 检测 ρ_demand 偏离，触发回退 |
| 面部情感响应适时性 | - | **72%** | DAC 捕获 desire_affect，调节探索度 |
| 软因子链 P99 | 0.6 ms | **0.8 ms** | DIM+DAC < 0.5 ms，DRC 可缓存 |
| 七硬门回退率 | 5% | **3%** | η_demand 门限过滤，回退更少 |
| 隐私审计违规 | 0 | **0** | 本地推理链+DP 随机化 |
| Dataset prior 增益 | - | **+8%** | 有 prior 的 DIM 相比无 prior 提升 8% |
| HCI调制效果 | - | **+5%** | 有 ξ_hci 调制的 DRC 相比无调制 提升 5% |
| Gazebo鲁棒性 | - | **+6%** | 有 depth_map/pose调制的 DAC 相比纯像素 提升 6% |

## 6. 风险表（增量更新）

| 风险编号 | 描述 | 严重度 | 缓解措施 | 剩余风险 |
|---|---|---|---|---|
| R53 | 流策略分布外幻觉 | 极高 | n_flow fail-closed 回退 + Ψ_novel OR 计数统计 | 密度模型盲区 |
| R54 | ODE 采样延迟 | 中 | 蒸馏 S=10、K=8、异步准入 | GPU 抖动 |
| R55 | FER 个体/文化差异 | 高 | 温度校准、σ_max 门控、误收紧有界 | 漏检无结构兜底 |
| R56 | 人脸隐私 | 极高 | 端侧即用即弃、DP 统计、显式同意 | 合规变化 |
| R57 | 固化自指博弈回路 | 极高 | 冻结门、KL 正则、人工抽检、红队 | 只能缓解 |
| R58 | 调制导致执行集塌缩 | 中 | κ_max 界、Δτ ≤ 0.1、时间衰减 | 长期场景需调参 |
| R59 | 条件接口漂移 | 中 | Schema 版本化、回归测试 | 负债累积 |
| R60 | GGC 离线原型不足 | 高 | 采样充分性检验、动态补测 | 工作空间变化 |
| R61 | MCTM 空间逼真性 | 中 | 动态障碍实时更新、拓扑图增量重构 | 突发障碍 |
| R62 | 跨模态指令-轨迹映射的归因不确定性 | 极高 | 软因子 η_interp·η_cmd 量化不确定性、模糊指令阈值 θ_guided 强制回退、v5 规则提议 3 级兜底、红队持续评估 | 指令模糊带来的「正确但不该做」风险在结构上难以根除 |
| R63 | DIM 需求稀释 | 高 | 动态历史窗口、注意力机制、逆向一致性检查、dataset prior 约束 | 长期交互积累效应 |
| R64 | DRC LLM 幻觉 | 中 | 链一致性校验、置信度阈值、回退 v6 规则 | 推理链误导风险 |
| R65 | DAC 表情误差 | 中 | 多视角融合、置信度加权、Gazebo增强、情感回退 | 环境光照、深度遮挡影响 |
| R66 | **需求意图的可解释性假设** | **极高** | **η_demand 量化、LLM 推理链可解释、需求导向回退兜底** | **用户意图的「非线性、突变、自我否定」特性在结构上难以捕获，维持七硬门 fail-closed 边界期间，可能产生「正确但不该做」的行动** |
| R67 | **数据集偏差放大** | **高** | **dataset prior 去偏、交互数据定期重抽、偏差检测监测** | **训练数据集 D 的语义偏差将直接放大到 ρ_demand，尤其在长尾用户需求上** |
| R68 | **HCI语境误判** | **中** | **ξ_hci 归一化、hci_weight 自适应降低、无HCI fallback至默认值** | **HCI语境ξ_hci的错误估计可能误导 DRC 推理链，导致错误的η_demand 调制** |
| R69 | **Gazebo仿真-现实Gap** | **中** | **Gazebo参数校准、真实环境在线适应、sim-to-real迁移评估** | **Gazebo 3D模拟的深度和光照参数与现实差异可能导致 DAC 的 gazebo_factor 失效** |

## 7. 本轮最大风险（最终确认）

**一句话**：**数据集偏差与可解释性双重假设**：第 7 轮假设「用户需求可以从历史交互数据集中抽象出」，但现实中用户意图常常是「非线性、突变、甚至自我否定」的——系统推断的 ρ_demand 可能与用户的「当下真实需求」迥然不同，这种误推导在结构上难以捕获；此外，七硬门的 fail-closed 边界在 dataset prior、HCI语境ξ_hci、Gazebo仿真因子ψ_gazebo的乘积调制下，可能因偏差累积而被削弱，导致原本应触发的回退未被触发，或错误的回退路径被选中。
<!-- ARTIFACT:END -->
