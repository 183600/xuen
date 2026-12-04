# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 并发推理 / 双足机器人 / 仿真到现实） · 迭代轮 3

**本轮随机灵感词**：面部表情识别、大语言模型、因果推理

## 0. 继承关系：Iter2 留下了什么、缺什么

Iter2 三主线（IP-B1607 v2 不确定性抓取 / IP-B1608 v2 层次化评分器+主动学习 / IP-B1609 v2 双通道记忆+人机接口）本轮全部保留，只替换其「证据来源」与「调度依据」。自查 Iter2 遗留四个病根：

| # | 病根 | Iter2 的临时缓解 | 为何不彻底 |
|---|---|---|---|
| W1 | 人机通道只有显式信号（手势/语音），人类最自然的隐性情绪信号被浪费 | 无 | 感知通道缺失 |
| W2 | 主动学习是「观测式采样」，混杂因子（光照/摩擦/纹理）下伪相关照样进训练集 | 不确定性阈值触发 | 观测 ≠ 干预：看到的是相关性 |
| W3 | 记忆蒸馏按 K-means 中心晋升，伪相关直接写入 LT_M | 重要性指数衰减 | 衰减只压制旧伪相关，防不住新写入 |
| W4 | α_t/β_t 按时间 tanh 调度，与记忆实际可信度无关 | 平滑过渡防抖动 | 调度依据错位：时间 ≠ 可信度 |

三个灵感词恰好一一击中：**因果推理 → W2+W3**（观测采样升级为 do-干预，蒸馏升级为因果晋升）；**大语言模型 → W2 的先验来源**（稀疏语言反馈 → 结构化因果假设，为干预指路）；**面部表情识别 → W1+W4**（隐性情绪通道，调节「何时求助」并作为调度的辅助信号）。

## 直觉与动机（基于Iter2的迭代思考）

### 1. IP-B1610：干预式因果配置映射（CausalConfigMapper）

**直觉**：Iter2 的评分器在 u 高时「去看一眼」，但看的是观测样本——若光照亮时人类总把物体放左侧，评分器学到「左侧易失败」，真相是光照混杂。把「看一眼」升级为「动手试一下」：固定其余维度、只动目标维度的 do-干预切断混杂路径 C_j ← Z → Y；且只在因果不可识别处花干预预算，预算外区域退回 Iter2 观测式采样。

**形式化**：
- SCM：Z ~ P(Z) 环境混杂（光照/摩擦/纹理，不可观测）；C=(s,p,o,k) 可干预变量；Y∈{0,1} 成败；Y = f_Y(C, Z, ε)
- 因果效应量：ACE_j = E[Y|do(C_j=c_j+δ)] − E[Y|do(C_j=c_j)]
- 评分器输出升级：g(c) → (σ, u_e, u_c)，u_e=认知不确定性（样本稀疏度），u_c=因果不可识别度（混杂敏感度上界）
- 干预选择：j* = argmax_j VarRed(ACE_j) s.t. Cost(j) ≤ b_j，总预算 B_do 内执行 do-探针
- 回写：bootstrap 置信区间 CI_j，供记忆晋升与调度使用

**创新动机**：把「数据采集」从「哪里不确定看哪里」升级为「哪里混杂干预哪里」，主动学习的每一分预算都花在切断混杂上。

### 2. IP-B1611：LLM 语义反馈解析器（LLM-FeedbackParser）

**直觉**：「抓太紧了会滑」一句话含三层信息：维度（k_stiffness）、方向（↓）、后果链（紧→滑→失败）。LLM 把稀疏语言反馈解析为结构化干预提议+符号化因果假设。关键纪律：**LLM 只出假设、不进控制回路**——假设入队，由 IP-B1610 的 do-探针验证后才生效；解析异步执行，不占 50ms 控制预算。

**形式化**：
- Parse(ℓ_t, κ_t) → Π_t = (Δc_t, h_t, p_t, s_t)：Δc_t∈ℝ^4 稀疏修正（通常单维度）、h_t 符号化假设（如 k↑ → slip → fail）、p_t∈[0,1] 解析置信度、s_t∈{local,session,global} 作用域
- 约束解码至类型化 schema；违例或 p_t < p_min → 经表情门控判断时机后请求澄清，或退回数值反馈
- 一致性校验：Δc 支撑维度存在 + 方向满足单调性物理先验 + 安全包络 ‖Δc‖ ≤ ‖Δc‖_max
- h_t 入假设队列 H_q，等 do-探针验证；Δc_t 仅作软先验微调 φ_hier 提议分布，不直接改动作

**创新动机**：把人从「调参员」升格为「假设提供者」，同时用 schema+验证纪律把 LLM 幻觉关在控制回路之外——补齐 Iter2 人机接口只收「结构化 token」所丢失的语言表达力。

### 3. IP-B1612：表情感知协作调节（AffectModulator）

**直觉**：反复打扰会让人类烦躁；烦躁表情是「该闭嘴/该改策略」的免费信号。表情作为隐性满意度代理调节求助时机——不确定时先看人脸：人在烦就进延迟队列，人在耐心就立刻问。纪律：表情只做辅助（shaping 权重 λ_aff≤0.1 + 门控信号），绝不作唯一奖励，设备端推理、可一键关闭。

**形式化**：
- e_t = FER(frame)：8 类情绪概率 + (v_t, a_t)∈[−1,1]² 价效度 + 熵 H(e_t)
- 满意度代理：ρ_t = w_v·v_t − w_a·a_t − w_H·H(e_t)
- 求助门控：ask ⟺ u_t > γ_u ∧ (ρ_t < ρ_low ∨ ∃高置信澄清路径)；否则推入 DeferredQuery 队列
- 辅助奖励：r_t^aff = λ_aff·clip(v_t)，仅 shaping

**创新动机**：补齐 W1 缺失的隐性通道；表情不确定度 H(e_t) 反向进入 ρ_t——模型「看不清脸」时自动降低情绪证据权重，与全局不确定性处理哲学一致。

### 4. IP-B1609 v3：因果记忆蒸馏（CausalMemoryDistillation）

**直觉**：LT_M 条目从「聚类中心」升级为「(模式, 因果效应, 置信区间, 混杂标志)」。晋升必须过因果验证（CI 排零或 do-证实），验证不过者滞留有界隔离区；β_t 不再按时间 tanh，而按「已验证条目占比」调度——记忆可信才敢信记忆。

**形式化**：
- 条目：m_j = (pattern_j, ĉ_j, CI_j, conf_j, imp_j)；未验证者滞留隔离区 Q（FIFO 有界）
- 晋升规则：|ĉ_j| > ε_c ∧ CI_j ∌ 0，或 h∈H_q 被 do-探针证实
- 混杂标志：与 Z 代理（光照/纹理哈希）强相关 → conf_j=1，读出时降权 exp(−η·conf_j)
- 调度：β_t = β_max·n_verified/(n_verified+n_quar+κ)；γ_t（人类意图权重）恒定优先

**创新动机**：直接拆掉 W3+W4 两个病根，定理 1 给出 Iter2 K-means 蒸馏不具备的伪因果占比上界。

### 创新动机（一句话）

把 Iter2 的「观测式适应」整体升级为「干预式因果适应」：反馈→LLM→假设→do-探针→因果记忆→可信度调度，形成一条可审计的因果证据链。

## 形式化提议（迭代后）

**定义 1（干预式因果配置映射）**
```
SCM: Z ~ P(Z)；C_j 可干预；Y = f_Y(C, Z, ε_Y)
ACE_j(c) = E[Y | do(C_j = c_j + δ)] − E[Y | do(C_j = c_j)]
g_causal(c) → (σ, u_e, u_c)，u_c = max_j |Ĉ_obs(ACE_j) − Ĉ_adj(ACE_j)|
j* = argmax_j VarRed(ACE_j) s.t. Cost(j) ≤ b_j, Σ b_j ≤ B_do
```

**定义 2（LLM 反馈解析纪律）**
```
Parse(ℓ, κ) → Π = (Δc, h, p, s)
生效条件：p ≥ p_min ∧ schema 合法 ∧ 一致性校验通过 ∧ h 经 do-探针证实
未生效的 Π 仅以权重 p·η_p 作软先验，不直接修改动作
```

**定义 3（表情门控）**
```
ρ_t = w_v·v_t − w_a·a_t − w_H·H(e_t)
ask ⟺ u_t > γ_u ∧ (ρ_t < ρ_low ∨ ∃澄清路径)；else DeferredQuery
r_aff = λ_aff·clip(v_t), λ_aff ∈ [0, 0.1]
```

**定义 4（因果记忆与可信度调度）**
```
m_j = (pattern_j, ĉ_j, CI_j, conf_j, imp_j)
晋升 ⟺ |ĉ_j| > ε_c ∧ CI_j ∌ 0，或 h ∈ H_q 被 do-证实；否则滞留 Q（|Q| ≤ 16）
β_t = β_max·n_verified/(n_verified + n_quar + κ)，γ_t ≡ 0.2
读出：w_j = exp(−η·conf_j)
```

**定理 1（伪因果记忆界）** 设因果验证程序的错误发现率为 FDR_proc（bootstrap 置换校准），则 T 轮后 LT_M 中伪因果条目占比的期望 ≤ FDR_proc；隔离区 Q 与 conf 标志只延迟/降权、不影响该界。Iter2 的 K-means 蒸馏对混杂相关性无判别力，故无此界。

**定理 2（干预样本效率）** 线性 SEM 近似 Y = θᵀC + γᵀZ + ε 下，按 A-最优设计选择 do-探针，预算 B_do 内 θ̂ 估计误差以高概率 O(√(tr(M⁻¹)/B_do))；均匀随机干预对应 M ∝ I，误差 O(√(d/B_do))。维度间混杂敏感度差异大时 tr(M⁻¹) ≪ d，干预式严格占优。非线性/非高斯下退化为部分识别区间界，此时 u_c 相应放大。

## 4. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| FER + VA 头 | 2-4ms | 设备端 GPU/NPU | <2M 参数；opt-out 后 0ms |
| 因果查表 + u_c 计算 | 0.2-0.5ms | CPU | registry O(1) 查表 |
| LLM 解析 | 300-900ms | 云/本地大模型 | **异步**，不进控制回路 |
| do-探针 | 秒级-分钟级 | 真机/仿真 | 事件级，B_do 限频 |
| 因果记忆读出+conf 降权 | 1-2ms | CPU | 替代 GRU 编码，更省 |
| 继承模块（编码/检索/RefineNet/融合） | 33-48ms | GPU+CPU | 同 Iter2 |
| 控制回路总计 | 37-55ms | GPU+CPU | 预算 50ms 内；FER +2ms 由记忆模块省出抵消 |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1610 | 干预预算有限+混杂不可识别，u_c 误判 | 观测/调整分歧作混杂探测器；部分识别时输出区间界 | 退回 Iter2 观测式主动学习 |
| R-B1611 | LLM 幻觉因果假设 | schema 约束+一致性硬校验+do 验证三道闸，零容忍拦截 | 退回数值反馈通道（Iter2 行为） |
| R-B1612 | FER 误读/隐私/文化差异 | 仅门控不改动作；H(e_t) 降权；设备端+opt-out；λ_aff≤0.1 | 关闭表情通道，等价 Iter2 |
| R-B1609-v3 | 验证管道积压（Q 满导致晋升停滞） | 有界 FIFO；降级晋升；κ 平滑 | 退回 Iter2 tanh 时间调度 |
| R-B1601-06 | 继承风险 | 同 UB-B16 | 同 UB-B16 |

## 6. 实验设计

### e-B1610 干预式因果映射效应
- 数据：G1 Walking × 40 配置 × 注入混杂因子（光照↔位置伪相关强度 3 档）× B_do∈{0,10,30,60}
- 假设：B_do=30 时未见配置 AUC ≥ Iter2+5pt；LT_M 伪因果率 ≤ 5%（Iter2 ~20%+）
- 指标：AUC、ACE 估计误差、伪因果滞留率、u_c 与真实混杂强度的相关性

### e-B1611 LLM 反馈解析效应
- 数据：300 条剧本化反馈 × 6 类（参数修正/后果描述/比喻/否定/歧义/域外）
- 假设：解析准确率 ≥ 85%；应用 Δc 后对应任务成功率 +10pt；幻觉拦截率 100%
- 指标：解析准确率、Δc 应用增益、拦截率、澄清请求率

### e-B1612 表情感知门控效应
- 数据：仿真会话 × 剧本化人类情绪轨迹（耐心/烦躁/中性）× 60 轮
- 假设：打扰率 ↓40% 且成功率不降；烦躁期主动静默 ≥ 80%
- 指标：打扰率、成功率、信任分（模拟）、烦躁恢复时间、FER 关闭消融

### e-B1609-v3 因果记忆蒸馏效应
- 数据：300 轮长程多目标搬运 × 注入伪相关（前期光照与失败耦合，后期解除）
- 假设：耦合解除后 20 轮内 success 恢复 ≥ 95%（Iter2 因伪因果滞留约 70%）；Q 积压 ≤ 16 恒成立
- 指标：success 演变、伪因果滞留时长、n_verified/n_quar 调度曲线、β_t 动态图

### 消融
去 FER / 去 LLM / 相关性蒸馏 vs 因果蒸馏 / u_c 关闭——验证四个升级的贡献可分离。

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1610 CausalConfigMapper | 混杂下的因果可行性映射 | 从「观测采样」到「do-探针+混杂探测」 | 中 | 2 GPU 8h | ①SCM 建模 ②u_c 探测器 ③A-最优干预 | R-B1610 | **新增·主线** |
| IP-B1611 LLM-FeedbackParser | 语言反馈→因果假设 | 从「结构化 token」到「LLM 解析+假设纪律」 | 高 | 0.5 人日 + API | ①schema 约束 ②一致性校验 ③假设队列 | R-B1611 | **新增·主线** |
| IP-B1612 AffectModulator | 隐性情绪通道 | 从「显式意图」到「显式+表情门控」 | 高 | 1 GPU 4h | ①FER 接入 ②门控 ③shaping | R-B1612 | **新增·主线** |
| IP-B1609-v3 CausalMemoryDistillation | 记忆伪因果免疫 | 从「聚类晋升+时间调度」到「因果晋升+可信度调度」 | 高 | 1 GPU 5h | ①条目扩展 ②晋升判据 ③调度替换 | R-B1609-v3 | **升级·主线** |
| MultimodalIntentInterface | 双通道人机接口 | 显式手势/语音 + 隐式表情 | 高 | 0.3 人日 | 合并 Iter2 接口与 AffectGate | R-B1612 | **升级** |
| DecGraspPlannerV2（条件化） | 失败归因细化 RefineNet | RefineNet 以 conf 模式为条件 | 高 | 0.5 人日 | 归因模式 one-hot 注入 | 继承 R-B1607-v2 | **继承·小改** |
| FeedbackBot v3 | 因果记忆 BOT | BOT 集成 v3 记忆 | 高 | 0.2 人日 | 10 行代码 | - | 继承·升级 |

## 8. 来源清单

1. AffectNet 表情数据集: http://mohammadmahoor.com/affectnet/
2. FER2013: https://www.kaggle.com/c/challenges-in-representation-learning-facial-expression-recognition-challenge
3. OpenFace 2.0（AU/VA 检测）: https://github.com/TadasBaltrusaitis/OpenFace
4. Eureka: Human-Level Reward Design via Coding LLMs: https://arxiv.org/abs/2310.12931
5. Text2Reward: https://arxiv.org/abs/2309.11489
6. Language to Rewards for Robotic Skill Synthesis: https://arxiv.org/abs/2306.08647
7. Causal Confusion in Imitation Learning: https://arxiv.org/abs/1905.11979
8. DoWhy: https://github.com/py-why/dowhy
9. 继承 Iter2 来源 1-6（GraspNet / Active Learning / Memory Consolidation / Intent Recognition / FAISS / OSQP）

## 9. 本轮最大风险（一句话）

最大风险：干预预算有限与 LLM 假设先验偏差叠加，低预算下「因果验证管道」本身可能成为新瓶颈，把未充分验证的伪因果以更高置信度写入长期记忆——错误比 Iter2 更隐蔽、更难撤销。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter3 产物：Causal-Affect-Augmented Bipedal Policy (UB-P-CAB)

> 承接 UB-B16-Iter2（UB-P-UMP）。本轮核心升级：IP-B1610 干预式因果配置映射 / IP-B1611 LLM 语义反馈解析器 / IP-B1612 表情感知协作调节 / IP-B1609 v3 因果记忆蒸馏。DecomposedGraspPlannerV2 保留并小幅条件化；HumanIntentInterface → MultimodalIntentInterface（显式手势/语音 + 隐式表情双通道）。全部升级不改变 Iter2 的接口与回退路径，模块全关时行为与 UB-P-UMP 逐位一致（回归测试项）。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F25 | AffectNet/FER2013 上 <2M 参数轻量 FER 可设备端推理 2-4ms，8 类准确率 75-85%，价效度回归可用 | AffectNet / FER2013 / OpenFace 2.0 | 2026-12-04 |
| F26 | Eureka / Text2Reward：LLM 将自然语言映射为结构化奖励/参数，经 ground-truth 验证后用于 RL，幻觉由验证环节拦截 | arXiv:2310.12931, 2309.11489 | 2026-12-04 |
| F27 | Causal Confusion：模仿/RL 中的伪相关导致策略腐化，干预式数据可解除混杂 | arXiv:1905.11979 | 2026-12-04 |
| F28 | DoWhy 提供因果效应估计 + 反驳检验（refute）标准工具链，bootstrap CI 排零为常用显著性判据 | github.com/py-why/dowhy | 2026-12-04 |
| F21-F24 | 继承 Iter2 事实底座（GraspNet 协方差编码 / 主动学习 / 双通道记忆 / 意图识别） | 同 Iter2 | 2026-12-04 |

## 1. 符号总表（本轮新增/变更）

| 符号 | 含义 | 备注 |
|---|---|---|
| C=(C_1..C_4) | 配置维度（尺度 s/位置 p/朝向 o/刚度 k），可干预 | 继承 Iter2 c_hier |
| Z | 环境混杂（光照/摩擦/纹理），不可观测 | 新增 |
| Y∈{0,1} | 任务成败 | 继承 |
| ACE_j | 维度 j 的平均因果效应 E[Y|do(C_j=c_j+δ)]−E[Y|do(C_j=c_j)] | 新增 |
| CI_j | ACE_j 的 bootstrap 置信区间（B=200） | 新增 |
| (σ, u_e, u_c) | 可行概率 / 认知不确定性 / 因果不可识别度 | Iter2 的 u 拆分 |
| j*, b_j, B_do | 干预维度选择 / 单维度预算 / 总预算 | 新增 |
| Π_t=(Δc_t, h_t, p_t, s_t) | LLM 解析产物：修正向量/因果假设/置信度/作用域 | 新增 |
| H_q / Q | 假设队列 / 未验证隔离缓冲（FIFO，|Q|≤16） | 新增 |
| e_t, (v_t,a_t), H(e_t) | 表情嵌入 / 价效度 / 表情熵 | 新增 |
| ρ_t | 人类满意度代理 | 新增 |
| m_j=(pattern_j, ĉ_j, CI_j, conf_j, imp_j) | LT_M 因果条目 | Iter2 条目扩展 |
| n_verified, n_quar | 已验证 / 隔离中条目数 | 调度依据 |
| λ_aff, p_min, ε_c, κ | shaping 上限 / 解析阈值 / 因果阈值 / 调度平滑 | 新增超参 |

## 2. 核心设计

### 2.1 IP-B1610 CausalConfigMapper（迭代自 IP-B1608 v2）

**一句话**：把 Iter2 的「u 高→观测采样」升级为「u_c 高→do-探针干预、u_e 高→观测采样（预算耗尽回退）」，评分器输出三元组并维护各维度因果效应表。

```
Algorithm CausalCheckFeasible(config, state):
  1. c_hier ← HierarchicalEncode(config)
  2. (σ, u_e, u_c) ← g_causal(φ_hier(c_hier))
  3. if σ > τ_σ and u_c < τ_c:
       return π(state, config)
  4. j* ← argmax_j VarRed(ACE_j; CI_j)  s.t. b_j > 0, Cost(j) ≤ b_j
     # VarRed：干预前后 ACE_j 方差降幅；线性近似下由 Fisher 信息 A-最优准则给出
  5. if j* 存在 and budget_do > 0:
       执行 do(C_{j*} = c_{j*} + δ)（固定其余维度与 Z 代理）
       记录 (C, Y) 干预对；ACE_{j*} ← 更新；CI_{j*} ← bootstrap(B=200)
       budget_do ← budget_do − 1
  6. elif u_e > τ_e:   # 干预预算耗尽时的回退（Iter2 行为）
       观测采样
  7. else:
       action ← FallbackPolicy(state)
  8. return (σ, u_e, u_c, action)

u_c 的定义（混杂敏感度上界，不需要知道 Z 的真实结构）：
  u_c(c) = max_j |Ĉ_obs(ACE_j) − Ĉ_adj(ACE_j)|
  其中 Ĉ_obs 用朴素观测差分，Ĉ_adj 用 Z 代理（光照/纹理哈希）分层调整；
  两者分歧越大 → 混杂嫌疑越重 → 越优先干预。
```

**改进动机**：Iter2 主动学习「哪里不确定看哪里」，对混杂盲；本版「哪里混杂干预哪里」，并以观测/调整估计的分歧作为混杂探测器。

### 2.2 IP-B1611 LLM-FeedbackParser（异步，不进控制回路）

```
Algorithm ParseFeedback(ℓ_t, κ_t):   # 事件驱动，延迟 300-900ms 可容忍
  1. prompt ← Schema{Δc: vec4, h: (dim_j, dir, effect), p: float, s: enum}
              + κ_t(压缩任务上下文) + ℓ_t
  2. Π_t ← LLM.constrained_decode(prompt)   # JSON-schema 约束解码
     schema 违例 → p_t ← 0
  3. if p_t < p_min(=0.6):
       经 AffectGate 判断时机后请求澄清；或退回数值反馈通道
  4. 一致性校验（硬拦截，零容忍）：
       a. Δc 支撑维度 ∈ {s, p, o, k}
       b. dir 满足单调性物理先验（如 k↑ → slip↑ 方向声明自洽）
       c. ‖Δc‖ ≤ 安全包络 ‖Δc‖_max
       任一失败 → 丢弃并记入 parse_log（供 e-B1611 幻觉拦截率统计）
  5. H_q ← H_q ∪ {(h_t, p_t, t)}；Δc_t 以软先验方式微调 φ_hier 提议分布：
       φ_hier ← φ_hier + η_p·p_t·Proj(Δc_t)   # 只影响提议，不直接改动作
```

**改进动机**：Iter2 人机接口只接受结构化 token，表达力窄；LLM 补齐语言层，但以「假设纪律」（schema+校验+do 验证）吸收 Eureka 经验：LLM 输出必须经验证才可信赖。

### 2.3 IP-B1612 AffectModulator（隐性人机通道）

```
Algorithm AffectGate(obs_visual, u_t, H_q):
  1. f ← FaceDetect(crop(obs_visual));  e_t ← FER(f)   # on-device CNN <2M 参数
  2. (v_t, a_t) ← VA_head(e_t);  H_e ← entropy(e_t)
  3. ρ_t ← w_v·v_t − w_a·a_t − w_H·H_e    # H_e 大 → 看不清脸 → 情绪证据降权
  4. 求助决策：
     if u_t > γ_u and (ρ_t < ρ_low or ∃ h∈H_q, p_t ≥ p_min):
        立即求助（显式询问或播报已验证修正）
     else:
        DeferredQuery.push((u_t, config))   # 人情绪恢复后批处理
  5. r_t^aff ← λ_aff·clip(v_t), λ_aff ≤ 0.1  # 仅辅助 shaping，可 opt-out
  6. return ρ_t, r_t^aff
```

**设计纪律**：FER 误读的代价被三层限制——(i) 只影响「何时问」，不影响「做什么」；(ii) H(e_t) 高时自动降权；(iii) λ_aff 上限 0.1 且可关闭，关闭后行为等价 Iter2。

### 2.4 IP-B1609 v3 CausalMemoryDistillation（迭代自 IP-B1609 v2）

```
Algorithm Distill(ST_M, LT_M, H_q, Z_proxy):   # 每 N=8 轮
  1. for m ∈ ST_M 中待晋升者（按 imp 排序）:
       if ∃ h∈H_q 覆盖 m.pattern 且 do-探针已证实:
           m̂ ← (pattern, ĉ_h, CI_h, conf=0, imp) → LT_M
       elif bootstrap |ĉ| > ε_c and CI ∌ 0:
           m̂ ← (pattern, ĉ, CI, conf=0, imp) → LT_M
       else:
           Q ← Q ∪ {m}   # FIFO，容量 |Q| ≤ 16；Q 满时挤掉 imp 最低者
  2. conf 标注：corr(m.pattern, Z_proxy) > ρ_z → conf_j ← 1
  3. H_q 中已被 do-证实/证伪的假设出队；证伪者写入负样本库
  4. 调度更新：
     β_t ← β_max · n_verified / (n_verified + n_quar + κ),  κ=5
     α_t ← 1 − β_t − γ_t,  γ_t ≡ 0.2（人类意图恒定优先）
  5. 读出降权：w_j ← exp(−η·conf_j)，π_adapt 融合时乘 w_j
```

**与 Iter2 的差异**：晋升依据从「聚类中心+recency」改为「因果验证」，调度依据从「时间 tanh」改为「验证占比」，读出增加混杂降权。接口与回退不变（conf 全 1 或 Q 空时退化为 Iter2 行为）。

## 3. 集成：CausalAffectFeedbackBipedalPolicyWrapper

```python
class CausalAffectFeedbackBipedalPolicyWrapper:
    def __init__(self, base_policy, budget_ms=50):
        self.base = base_policy
        self.walk_encoder = EncoderWalk()
        self.grasp_encoder = EncoderGrasp()
        self.risk_encoder = EncoderRisk()

        self.transformer_walk = UncertaintyAwareTransformer()
        self.grasp_planner = DecomposedGraspPlannerV2()      # Iter2 保留
        self.transformer_risk = UncertaintyAwareTransformer()

        self.fusion = CrossAttentionFusion()
        self.causal_planner = CausalConfigMapper()            # IP-B1610 新增
        self.feedback_memory = CausalMemoryModuleV3()         # IP-B1609 v3 升级
        self.intent_interface = MultimodalIntentInterface()   # IP-B1612 升级（显式+表情）
        self.llm_queue = AsyncLLMFeedbackQueue()              # IP-B1611 异步通道

        self.cost_opt = ConcurrentBudget(budget_ms)

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["concurrent_control"] = {
            "mode": "causal_affect_augmented_bipedal",
            "budget_ms": self.cost_opt.budget,
            "modules": ["walk", "grasp_uncertainty", "risk",
                        "causal_config", "causal_memory", "multimodal_intent"],
        }
        m["causal_registry"] = self.causal_planner.registry_summary()
        m["memory_status"] = self.feedback_memory.status()
        return m

    def get_action(self, obs, human_intent=None, affect_on=True):
        with torch.no_grad():
            h_walk = self.walk_encoder(obs)
            h_grasp, obs_visual = self.grasp_encoder.get_visual(obs)
            h_risk = self.risk_encoder(obs)

            out_walk = self.transformer_walk(h_walk)
            out_grasp = self.grasp_planner(h_grasp, obs_visual)
            out_risk = self.transformer_risk(h_risk)

        # 1) 隐性情绪门控（控制回路内，仅 FER 轻量推理）
        rho, r_aff = self.intent_interface.affect_gate(
            obs_visual, u_t=self.causal_planner.last_u(), active=affect_on)

        # 2) 因果配置检查（查表 O(1)；必要时触发 do-探针，事件级不占预算）
        action_cfg = self.causal_planner.check(obs, rho)

        # 3) 因果记忆融合（conf 降权读取）
        action = self.feedback_memory.enhanced_fusion(
            out_walk, out_grasp, out_risk, action_cfg,
            human_intent=human_intent)

        # 4) 异步消化 LLM 解析结果（不阻塞控制回路）
        self.llm_queue.drain_into(self.causal_planner.hypothesis_queue,
                                  self.feedback_memory)

        self.cost_opt.check_budget()
        return action

    def on_feedback(self, feedback, reward, success, utterance=None,
                    human_intent=None):
        self.feedback_memory.update(feedback, reward, success)
        if utterance is not None:                 # 语言反馈 → LLM 异步解析
            self.llm_queue.submit(utterance, context=self.causal_planner.summary())
        if human_intent is not None:
            self.intent_interface.update(human_intent)

    def reset(self):
        self.base.reset()
        self.causal_planner.reset()
        self.feedback_memory.reset()
        self.intent_interface.reset()
        self.llm_queue.reset()
        return {"ok": True}
```

## 4. 形式化与正确性论证

**定义 1（干预式因果配置映射）**
```
SCM: Z ~ P(Z)；C_j 可干预；Y = f_Y(C, Z, ε_Y)
ACE_j(c) = E[Y | do(C_j = c_j + δ)] − E[Y | do(C_j = c_j)]
g_causal(c) → (σ, u_e, u_c) ∈ [0,1]³
u_c(c) = max_j |Ĉ_obs(ACE_j) − Ĉ_adj(ACE_j)|   # 观测差分 vs Z 代理分层调整的分歧
j* = argmax_j VarRed(ACE_j) s.t. Cost(j) ≤ b_j, Σ_j b_j ≤ B_do
```

**定义 2（LLM 反馈解析纪律）**
```
Parse(ℓ, κ) → Π = (Δc, h, p, s)
生效条件：p ≥ p_min ∧ schema 合法 ∧ 一致性校验通过 ∧ h 经 do-探针证实
未生效的 Π 仅以权重 p·η_p 作软先验，不直接修改动作
```

**定义 3（表情门控）**
```
ρ_t = w_v·v_t − w_a·a_t − w_H·H(e_t)
ask ⟺ u_t > γ_u ∧ (ρ_t < ρ_low ∨ ∃澄清路径)；else DeferredQuery
r_aff = λ_aff·clip(v_t), λ_aff ∈ [0, 0.1]
```

**定义 4（因果记忆与可信度调度）**
```
m_j = (pattern_j, ĉ_j, CI_j, conf_j, imp_j)
晋升 ⟺ |ĉ_j| > ε_c ∧ CI_j ∌ 0，或 h ∈ H_q 被 do-证实；否则滞留 Q（|Q| ≤ 16）
β_t = β_max·n_verified/(n_verified + n_quar + κ)，γ_t ≡ 0.2
读出：w_j = exp(−η·conf_j)
```

**定理 1（伪因果记忆界）** 设因果验证程序的错误发现率为 FDR_proc（bootstrap CI 排零判据下由 bootstrap 置换分布校准），则 T 轮后 LT_M 中伪因果条目占比的期望 ≤ FDR_proc；隔离区 Q 与 conf 标志只延迟/降权，不影响该界。Iter2 的 K-means 蒸馏对混杂相关性无判别力，故无此界。

**论证要点**：伪因果条目进入 LT_M 的唯一通道是晋升判据。在 H0（无因果效应）下 CI 排零的概率即检验的 FDR，由置换校准；do-证实通道同理——探针在干预下切断混杂路径 C_j←Z→Y，伪效应的条件期望为 0。两条通道均受 FDR_proc 控制。∎

**定理 2（干预样本效率）** 线性 SEM 近似 Y = θᵀC + γᵀZ + ε 下，按 A-最优设计选择 do-探针，预算 B_do 内 θ̂ 的估计误差以高概率 O(√(tr(M⁻¹)/B_do))，M 为设计矩阵的期望信息阵；均匀随机干预对应 M ∝ I，误差 O(√(d/B_do))。当维度间混杂敏感度差异大（M 对角占优）时 tr(M⁻¹) ≪ d，干预式严格优于均匀式。∎

**诚实边界**：非线性/非高斯下仅有部分识别保证（ACE 退化为区间界）；此时 u_c 相应放大，系统自动把预算转移到可识别维度。

**正确性论证（模块级回退单调性）**
- 干预预算为 0 或 Z 代理缺失时，CausalCheckFeasible 逐步退化为 Iter2 的 CheckFeasibleV2（步骤 6→观测采样，步骤 7→Fallback），接口不变。
- FER 关闭（affect_on=False）时 ρ_t 恒取中性值，门控退化为 Iter2 的纯 u 阈值。
- LLM 队列清空时 φ_hier 无软先验项；conf 全 1 时读出等价无降权。
- 四项全关后 wrapper 行为与 UB-P-UMP 逐位一致（回归测试必须项）。

## 5. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| FER + VA 头（IP-B1612） | 2-4ms | 设备端 GPU/NPU | <2M 参数；opt-out 后 0ms |
| 因果查表 + u_c 计算（IP-B1610） | 0.2-0.5ms | CPU | registry O(1) 查表 |
| LLM 解析（IP-B1611） | 300-900ms | 云/本地大模型 | **异步**，不进控制回路 |
| do-探针 | 秒级-分钟级 | 真机/仿真 | 事件级，预算 B_do 限制频率 |
| 因果记忆读出 + conf 降权 | 1-2ms | CPU | 替代 Iter2 的 GRU 编码，省 1-2ms |
| 继承模块（编码/检索/RefineNet/融合） | 33-48ms | GPU+CPU | 同 Iter2 |
| 控制回路总计 | 37-55ms | GPU+CPU | 预算 50ms 内；FER +2ms 由记忆模块省出抵消 |

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1610 | 干预预算有限+混杂不可识别，u_c 误判 | 观测/调整分歧作混杂探测器；部分识别时输出区间界 | 退回 Iter2 观测式主动学习 |
| R-B1611 | LLM 幻觉因果假设 | schema 约束+一致性硬校验+do 验证三道闸，零容忍拦截 | 退回数值反馈通道（Iter2 行为） |
| R-B1612 | FER 误读/隐私/文化差异 | 仅门控不改动作；H(e_t) 降权；设备端+opt-out；λ_aff≤0.1 | 关闭表情通道，等价 Iter2 |
| R-B1609-v3 | 验证管道积压（Q 满导致晋升停滞） | 有界 FIFO；降级晋升（imp 高者优先入 Q 头部）；κ 平滑 | 退回 Iter2 tanh 时间调度 |
| R-B1607-v2 | 继承：协方差估计偏差 | 同 Iter2 | 退回单一最匹配检索 |
| R-B1601-06 | 继承风险 | 同 UB-B16 | 同 UB-B16 |

## 7. 实验设计

### e-B1610 干预式因果映射效应
- 数据：G1 Walking × 40 配置 × 注入混杂因子（光照↔位置伪相关强度 3 档）× B_do∈{0,10,30,60}
- 假设：B_do=30 时未见配置 AUC ≥ Iter2+5pt；LT_M 伪因果率 ≤ 5%（Iter2 ~20%+）
- 指标：AUC、ACE 估计误差、伪因果滞留率、u_c 与真实混杂强度的相关性

### e-B1611 LLM 反馈解析效应
- 数据：300 条剧本化反馈 × 6 类（参数修正/后果描述/比喻/否定/歧义/域外）
- 假设：解析准确率 ≥ 85%；应用 Δc 后对应任务成功率 +10pt；幻觉拦截率 100%（一致性校验兜底后）
- 指标：解析准确率、Δc 应用增益、拦截率、澄清请求率

### e-B1612 表情感知门控效应
- 数据：仿真会话 × 剧本化人类情绪轨迹（耐心/烦躁/中性）× 60 轮
- 假设：打扰率 ↓40% 且成功率不降；烦躁期主动静默 ≥ 80%
- 指标：打扰率、成功率、信任分（模拟）、烦躁恢复时间、FER 关闭消融

### e-B1609-v3 因果记忆蒸馏效应
- 数据：300 轮长程多目标搬运 × 注入伪相关（前期光照与失败耦合，后期解除）
- 假设：耦合解除后 20 轮内 success 恢复 ≥ 95%（Iter2 因伪因果滞留约 70%）；Q 积压 ≤ 16 恒成立
- 指标：success 演变、伪因果滞留时长、n_verified/n_quar 调度曲线、β_t 动态图

### 消融
去 FER / 去 LLM / 相关性蒸馏 vs 因果蒸馏 / u_c 关闭——各自对照，验证四个升级的贡献可分离；并验证模块全关后与 UB-P-UMP 输出逐位一致。

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1610 CausalConfigMapper | 混杂下的因果可行性映射 | 从「观测采样」到「do-探针+混杂探测」 | 中 | 2 GPU 8h | ①SCM 建模 ②u_c 探测器 ③A-最优干预 | R-B1610 | **新增·主线** |
| IP-B1611 LLM-FeedbackParser | 语言反馈→因果假设 | 从「结构化 token」到「LLM 解析+假设纪律」 | 高 | 0.5 人日 + API | ①schema 约束 ②一致性校验 ③假设队列 | R-B1611 | **新增·主线** |
| IP-B1612 AffectModulator | 隐性情绪通道 | 从「显式意图」到「显式+表情门控」 | 高 | 1 GPU 4h | ①FER 接入 ②门控 ③shaping | R-B1612 | **新增·主线** |
| IP-B1609-v3 CausalMemoryDistillation | 记忆伪因果免疫 | 从「聚类晋升+时间调度」到「因果晋升+可信度调度」 | 高 | 1 GPU 5h | ①条目扩展 ②晋升判据 ③调度替换 | R-B1609-v3 | **升级·主线** |
| MultimodalIntentInterface | 双通道人机接口 | 显式手势/语音 + 隐式表情 | 高 | 0.3 人日 | 合并 Iter2 接口与 AffectGate | R-B1612 | **升级** |
| DecGraspPlannerV2（条件化） | 失败归因细化 RefineNet | RefineNet 以 conf 模式为条件 | 高 | 0.5 人日 | 归因模式 one-hot 注入 | 继承 R-B1607-v2 | **继承·小改** |
| FeedbackBot v3 | 因果记忆 BOT | BOT 集成 v3 记忆 | 高 | 0.2 人日 | 10 行代码 | - | 继承·升级 |

## 9. 来源清单

1. AffectNet 表情数据集: http://mohammadmahoor.com/affectnet/
2. FER2013: https://www.kaggle.com/c/challenges-in-representation-learning-facial-expression-recognition-challenge
3. OpenFace 2.0（AU/VA 检测）: https://github.com/TadasBaltrusaitis/OpenFace
4. Eureka: Human-Level Reward Design via Coding LLMs: https://arxiv.org/abs/2310.12931
5. Text2Reward: https://arxiv.org/abs/2309.11489
6. Language to Rewards for Robotic Skill Synthesis: https://arxiv.org/abs/2306.08647
7. Causal Confusion in Imitation Learning: https://arxiv.org/abs/1905.11979
8. DoWhy: https://github.com/py-why/dowhy
9. 继承 Iter2 来源 1-6（GraspNet / Active Learning / Memory Consolidation / Intent Recognition / FAISS / OSQP）

## 10. 本轮最大风险（一句话）

最大风险：干预预算有限与 LLM 假设先验偏差叠加，低预算下「因果验证管道」本身可能成为新瓶颈，把未充分验证的伪因果以更高置信度写入长期记忆——错误比 Iter2 更隐蔽、更难撤销。
<!-- ARTIFACT:END -->