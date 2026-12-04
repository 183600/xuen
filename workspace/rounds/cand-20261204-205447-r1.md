# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 并发推理 / 双足机器人 / 仿真到现实） · 迭代轮 4

**本轮随机灵感词**：共情表达、视觉-语言-动作模型、状态估计

## 0. 继承关系：Iter3 留下了什么、缺什么

Iter3 四主线（IP-B1610 干预式因果映射 / IP-B1611 LLM 反馈解析 / IP-B1612 表情感知门控 / IP-B1609 v3 因果记忆蒸馏）本轮全部保留，接口与回退路径不动。自查 Iter3 遗留四个病根：

| # | 病根 | Iter3 的临时缓解 | 为何不彻底 |
|---|---|---|---|
| W5 | 混杂 Z 只有粗糙代理（光照/纹理哈希）：backdoor adjustment 系统性偏差大；u_c 靠「观测/调整事后分歧」才报警，干预预算常花在混杂已暴露之后 | 观测/调整分歧探测器 + do-探针兜底 | 摩擦/坡度/光照是可感知物理量（足底力蠕变、IMU 谱、图像统计），放弃感知=浪费干预预算 |
| W6 | 验证管道输入表达力受限：只收参数级修正（Δc∈R⁴）与参数级因果假设，「机器人不会的技能」（上坡步态/湿滑恢复）无任何入口 | LLM 语言→参数级假设 | 产能瓶颈（Iter3 最大风险）与输入瓶颈叠加 |
| W7 | 单向共情：只读人（FER）不表达自己；管道积压时机器人静默，人不知其在干什么→重复打扰→烦躁→DeferredQuery 积压→假设供给枯竭→管道更积压（正反馈恶化） | 门控降低打扰频率 | 门控只能少问，不能解释静默 |
| W8 | conf 是二值标志，继承哈希代理的粗糙度，读出降权只有 0/1 两档 | exp(−η·conf) | 无法表达「混杂的可能性程度」 |

三个灵感词恰好从三面夹击 Iter3 最大风险（干预预算有限+验证管道瓶颈）：

**状态估计 → W5+W8**（预算供给侧）：Z 代理升级为在线贝叶斯估计 Ẑ（后验均值+协方差），backdoor adjustment 用 Ẑ 后验直接识别大部分因果效应，do-探针只花在 Ẑ 不确定度高处——省预算；conf 从二值升级为 Ẑ 后验加权的混杂概率。**视觉-语言-动作模型 → W6**（输入表达侧）：快慢双系统，VLA 慢系统（异步、事件触发）把语言意图+失败轨迹翻译成技能级提案，仿真 do-预验证（cheap probe）→真机小样本终验证→以技能级条目入库；仿真预筛同时为真机预算节流。**共情表达 → W7**（人类合作侧）：机器人如实播报内部状态（σ、u_c、管道队列、预计等待），打断「烦躁→积压」正反馈；暴露不确定维度引导人类假设更聚焦——假设供给的质量与数量双升。

一句话：Iter3 建了「因果证据链」，本轮给这条链**更便宜的协变量（状态估计）、更宽的入口（VLA 慢系统）、更稳的社会环境（共情表达）**。

## 直觉与动机（基于 Iter3 的迭代思考）

### 1. IP-B1613：环境状态估计器（EnvStateEstimator）

**直觉**：与其花干预预算「试出」摩擦，不如花 1ms「算出」摩擦。足底六维力的滑动前蠕变、IMU 振动谱矩、图像光照/纹理统计，都是隐环境状态 z=(μ, θ, φ_L, I_L, grit) 的充分统计量碎片。关键：估计器输出**后验分布**而非点估计——方差大 = 承认不知道 = 这才是该花干预预算的地方。Ẑ 从两个口子进入因果链：(i) 调整协变量（Ĉ_adj 用 Ẑ 后验采样做 backdoor adjustment）；(ii) 混杂概率（conf_prob 随 s_z 与模式相关性变化）。滤波器带 χ² 一致性自检：残差超界→粒子重置事件（异步兜底多峰）。

**形式化**：z_t∈R⁵，转移 z_t=f(z_{t−1})+w（缓漂随机游走）；观测特征 h(z)（足底力蠕变斜率、IMU 谱矩、图像光照统计）；贝叶斯滤波 p(z_t|o_{1:t})，EKF 主路径 + 事件触发粒子滤波（N=64）兜底；输出 (μ̂_t, Σ_t)，s_z = tr(Σ_t)/d_z 归一化不确定度。u_c 升级：u_c = max_j|Ĉ_obs(ACE_j) − Ĉ_adj(ACE_j)| + λ_s·s_z。

**创新动机**：把混杂探测从「事后分歧」（要等两种估计器打架）升级为「事前不确定度」（滤波器直接告诉你哪里看不清），干预预算的每一次花销都对准真正不可识别处。

### 2. IP-B1614：VLA 慢系统提案器（VLA-SlowProposer）

**直觉**：50ms 快系统是执行者，慢系统（事件触发：意图到达/失败检测/周期巡检，0.3-3s）是参谋。VLA 做三件事：human_intent 语言→技能提案；失败轨迹→结构化归因假设；仿真 do-预验证（N_sim=20 次干跑）→真机小样本终验证（n_v=8）。纪律继承 Iter3 并升级：**提案≠生效**，必须过双闸（仿真预筛 ρ_sim≥ρ_min + 真机 CI 排零）；**原语白名单**——VLA 不发明新动作，只能在安全原语集合 A_safe 内参数化组合（把 Iter3 的「参数空间纪律」推广到「技能空间」）。

**形式化**：提案 Π_v=(a_prim, θ_p, h_v, v_p)：动作原语∈A_safe、参数向量、符号假设、来源置信度。约束解码至类型化 schema；白名单/包络校验失败→拦截记日志；仿真预筛证伪→负样本库；终验证通过→LT_M 入库（lvl=skill）。

**创新动机**：验证管道「产能」不变（B_do 与 n_v 有限），但「输入表达力」从参数级扩到技能级；且仿真预筛是真机预算的节流阀——同样在缓解 Iter3 最大风险。

### 3. IP-B1615：共情表达调节器（EmpatheticExpressionModulator）

**直觉**：Iter3 只读不写。机器人说「我在验证刚度假设，约需 2 分钟，期间先用保守策略」，一句话同时完成：管理期望（防烦躁）、解释静默（减少重复打扰）、暴露不确定维度（人知道机器人在怀疑「刚度」时，给的假设更准）。表达纪律：内容**全部引用真实内部状态**（σ、u_c、n_quar、budget、ETA），禁止表演性自信；限频每回合 ≤1 次——表达本身也是打扰，过度表达反噬（定理 5 给出精确条件，实验直接检验）。

**形式化**：expr_t = Expr(u_t, u_c, n_quar, budget, ρ_t)：何时说（进度节点/状态突变事件触发，烦躁时降频）、说什么（模板槽位填充：不确定什么+在做什么+预计多久+当前策略）、怎么说（模态：ρ_t 低→静默或 LED，正常→语音/表情屏，全异步）。

**创新动机**：补齐 W7 的「表达侧」；共情从单向读取升级为双向通道，且表达对烦躁的因果作用本身也可被消融实验 do-验证——共情也过因果链，方法论自洽。

### 4. IP-B1609 v4：概率混杂记忆蒸馏（CausalMemoryDistillation v4）

**直觉**：conf 从二值→概率：conf_prob = P(混杂 | corr(pattern, Ẑ.μ̂), s_z)，经可靠性图（reliability diagram）监控校准；条目扩展 lvl∈{param, skill}；调度计数按**证据等级加权**：do-证实=1.0，Ẑ 调整识别=0.5·exp(−s_z)——证据强度进入可信度，而非只数条目个数。

**形式化**：m_j = (pattern_j, ĉ_j, CI_j, conf_prob_j, imp_j, lvl_j)；晋升判据继承 v3（CI 排零或 do-证实）+ skill 级需终验证通过；β_t = β_max·Σw_e/(Σw_e + n_quar + κ)；读出 w_j = exp(−η·conf_prob_j)。

**创新动机**：拆掉 W8；Ẑ 在线更新使 conf_prob 随环境漂移即时变化（Iter3 的二值 conf 只能等下次蒸馏刷新），伪因果滞留时间进一步缩短。

### 创新动机（一句话）

把 Iter3 的「干预式因果适应」升级为「感知增强 + 产能扩容 + 社会疏导」的因果适应系统 v2：状态估计给证据链供协变量（省预算），VLA 给证据链开技能级入口（宽输入），共情表达给证据链稳住人类合作（打断正反馈）——三面夹击 Iter3 最大风险。

## 形式化提议（迭代后）

**定义 5（状态估计辅助因果识别）**
```
z_t = (μ, θ, φ_L, I_L, grit) ∈ R⁵；z_t = f(z_{t−1}) + w_t；观测特征 y_t = h(z_t) + v_t
贝叶斯滤波：p(z_t|o_{1:t}) ∝ P(y_t|z_t)·∫p(z_t|z_{t−1})p(z_{t−1}|o_{1:t−1})dz_{t−1}
EKF 主路径；χ² 残差一致性 νᵀS⁻¹ν > χ²_{0.99} → 异步粒子重置（N=64）
Ẑ_t = (μ̂_t, Σ_t)，s_z = tr(Σ_t)/d_z
Ĉ_adj(c) = (1/K)Σ_k E[Y|c, z_k]，z_k ~ N(μ̂, Σ)   # backdoor with Ẑ posterior, K=16
u_c(c) = max_j |Ĉ_obs(ACE_j) − Ĉ_adj(ACE_j)| + λ_s·s_z
j* = argmax_j V(j; s_z) s.t. Cost(j) ≤ b_j   # Neyman 聚焦：残余方差大者优先
```

**定义 6（VLA 提案纪律）**
```
Π_v = (a_prim, θ_p, h_v, v_p)，a_prim ∈ A_safe（原语白名单，约束解码强制）
生效条件：白名单/参数包络校验 ∧ 仿真预筛 ρ_sim ≥ ρ_min ∧ 真机终验证 CI ∌ 0
未生效 Π_v 只以 v_p·η_v 作软先验；慢系统全异步，绝不阻塞 50ms 控制回路
```

**定义 7（表达策略与烦躁动力学）**
```
expr_t = Expr(u_t, u_c, n_quar, budget, ρ_t)，内容仅引用真实内部状态；限频 ≤1/回合
烦躁动力学：x_{t+1} = (1−δ)·x_t + α·D_t − β·E_t，x ≥ 0
D_t∈{0,1} 打扰；E_t∈{0,1} 有效表达；有效表达使下次打扰概率乘 (1−κ_e)
稳态：E[x_∞|表达] = max(0, (α·D̄·(1−κ_e) − β·ē)/δ) < α·D̄/δ ⟺ β·ē > α·D̄·κ_e
条件失效（过度表达挤占任务/触发新打扰）时反噬——e-B1615 直接检验
```

**定义 8（概率混杂与证据加权调度）**
```
m_j = (pattern_j, ĉ_j, CI_j, conf_prob_j, imp_j, lvl_j)，lvl ∈ {param, skill}
conf_prob_j = σ(a·corr(pattern_j, Ẑ.μ̂) + b·s_z)   # 可靠性图监控校准
晋升 ⟺ |ĉ_j| > ε_c ∧ CI_j ∌ 0，或 h 被 do-证实；skill 级另需终验证通过；否则滞留 Q（|Q|≤16）
β_t = β_max·Σ_j w_e(j) / (Σ_j w_e(j) + n_quar + κ)，w_do=1.0，w_adj=0.5·exp(−s_z)
读出：w_j = exp(−η·conf_prob_j)
```

**定理 3（Ẑ 误差下的调整偏差界）** 设 E[Y|c,z] 对 z 为 L-Lipschitz，Y∈[0,Y_max]，滤波后验近似 P̂ 与真实后验的 TV 距离为 ε_tv，则
|E[Y|do(c)] − ∫E[Y|c,z]dP̂(z)| ≤ L·E_{P̂}‖Z − Z*‖ + 2ε_tv·Y_max，其中 Z* 为真实后验。s_z 是第一项的在线可计算代理（Lipschitz 常数以边界工况校准）→ u_c 的 s_z 项不是启发式而是偏差上界代理；s_z→0 且滤波一致时恢复完全识别。∎

**论证要点**：do 项分解 = 真实调整估计（用真实后验）与后验近似误差之和；前者由 Lipschitz 条件控制后验内采样误差，后者由 TV 距离控制。EKF 一致性自检（χ²）恰是 ε_tv 失控的在线报警器。

**定理 4（Neyman 聚焦的干预预算效率）** 各 (状态区域, 维度) 层的混杂残余方差 V(j,·) 互异时，把 B_do 个探针按 Neyman 分配（n_j ∝ √V_j）相对均匀分配的方差降低因子为 (Σ_j√V_j)²/(d·Σ_j V_j) ≥ 1；V_j 差异越大（正对应 s_z 分布越不均）增益越大。∎

**定理 5（表达对烦躁动力学的稳态改善）** |1−δ|<1 时上述线性递推稳态存在；加表达后稳态严格下降 ⟺ β·ē > α·D̄·κ_e。推论：存在最优表达频率 ē*——过度表达使「表达触发新打扰」项 α 增大，条件反转，烦躁反升。∎

**诚实边界**：非线性/非高斯观测模型下 EKF 有偏，粒子滤波兜底但计算异步；Lipschitz 常数校准依赖边界工况覆盖度，覆盖不足时定理 3 的界失效方向未知——此时应放大 λ_s 并增加干预，系统在 s_z 高时自动如此。

## 4. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| EKF 更新+特征增量 | 0.8-1.5ms | CPU | 5 维；特征复用 obs_visual，不重复前向 |
| Ẑ 后验采样调整（K=16） | 0.5-1ms | CPU | 并入因果查表路径 |
| 粒子滤波兜底 | 异步/事件触发 | CPU | N=64，χ² 一致性触发，不进控制回路 |
| VLA 慢系统 | 0.3-3s | 云/本地大模型 | **异步**，事件触发，绝不进控制回路 |
| 表达模板+调度 | <0.5ms | CPU | 语音合成/表情渲染异步 |
| 因果记忆读出 v4 | 1-2ms | CPU | 同 Iter3 + conf_prob 查表 |
| 继承模块（编码/检索/RefineNet/融合） | 33-48ms | GPU+CPU | 同 Iter3 |
| 控制回路总计 | 38-56ms | GPU+CPU | 预算 50ms；超载降级序：Ẑ 降频（每 2 帧）→FER 关闭→干预暂停 |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1613 | Ẑ 滤波误差时序自相关（缓变偏置），调整估计系统性失准且校准失效方向一致 | χ² 一致性自检+粒子重置；协方差老化（Q 膨胀）；可靠性图监控 | 退回 Iter3 哈希代理+分歧探测 |
| R-B1613-b | EKF 挤占 50ms 预算 | 特征复用；超载降级序 | Ẑ 冻结为最后估计 |
| R-B1614 | VLA 提案产能淹没终验证管道（提案率>验证率→积压，重演 Iter3 最大风险） | 仿真预筛节流+优先级队列（imp·v_p·新颖性）+有界提案队列 | 退回纯语言假设通道（Iter3） |
| R-B1615 | 过度表达/表达挤占任务/内容失真 | 限频 ≤1/回合；模板只引用真实内部状态；烦躁时自动降频静默 | 关闭表达通道，等价 Iter3 |
| R-B1609-v4 | conf_prob 校准漂移（Ẑ 误差相关时高估可信度） | 可靠性图监控+定期置换重校准 | 退回二值 conf（Iter3） |
| R-B1610-12 | 继承 Iter3 风险 | 同 Iter3 | 同 Iter3 |

## 6. 实验设计

### e-B1613 状态估计效应
- 数据：G1 Walking × 可测真值场地（摩擦/坡度/光照可控）× 传感消融（力觉+/−、视觉+/−）× B_do∈{0,5,10,15,30}
- 假设：Ẑ 误差 <15% 满量程时，相同 AUC 所需 B_do 从 Iter3 的 30 降至 ≤15；Ĉ_adj 偏差对比哈希代理降 ≥40%；u_c 与真实混杂强度相关性显著提升
- 指标：Ẑ 估计误差、B_do-AUC 曲线、Ĉ_adj 偏差、u_c-混杂相关性、χ² 报警率

### e-B1614 VLA 慢系统效应
- 数据：新技能需求场景（上坡/湿滑/跨越）× 200 轮 × 人类语言级技能建议
- 假设：仿真预筛后真机终验证通过率 ≥70%（对比直接真机 ~50%）；技能入库后相关场景成功率 +15pt；控制回路零超时（VLA 全异步回归证明）；白名单外提案拦截率 100%
- 指标：提案生成率、预筛通过率、终验证通过率、技能增益、控制回路延迟分布、提案队列积压

### e-B1615 共情表达效应
- 数据：会话 × 剧本烦躁轨迹 × 表达{关, 标准, 过度（频率×3）}
- 假设：打扰率相对 Iter3 门控基线再 ↓25%、烦躁恢复时间 ↓30%；**过度表达反噬**（烦躁回升）——直接检验定理 5 条件的单调性边界
- 指标：打扰率、烦躁轨迹、信任分、表达消融、过度表达反噬曲线、表达内容与真实状态的一致率

### e-B1609-v4 概率混杂标志效应
- 数据：300 轮长程多目标搬运 × 注入伪相关（前期光照-失败耦合，后期解除）× Ẑ 传感
- 假设：耦合解除后 10 轮内 success 恢复 ≥95%（Iter3 为 20 轮）；conf_prob 与真实混杂的 AUROC ≥ 0.85 且校准曲线不漂移
- 指标：恢复速度、conf_prob 校准曲线（reliability diagram）、Q 积压 ≤16、证据加权调度曲线

### 消融
去 Ẑ（退哈希代理）/ 去 VLA / 去表达 / 去 Neyman 聚焦 / 去 conf_prob（退二值）——验证五个升级贡献可分离；全关后与 UB-P-CAB 输出逐位一致（回归测试项）。

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1613 EnvStateEstimator | 可感知混杂不该靠干预硬试 | 从「哈希代理+事后分歧」到「在线后验+χ² 自检+预算聚焦」 | 中高 | 1 GPU 6h | ①EKF+特征复用 ②χ² 自检 ③Neyman 聚焦 | R-B1613 | **新增·主线** |
| IP-B1614 VLA-SlowProposer | 技能级提案入口 | 从「参数级假设」到「白名单技能提案+仿真预筛双闸」 | 中 | 2 GPU 10h + API | ①VLA 接入 ②原语白名单 ③仿真预验证 | R-B1614 | **新增·主线** |
| IP-B1615 EmpatheticExpression | 双向共情输出 | 从「只读不写」到「如实状态播报+限频+反噬边界」 | 高 | 0.5 人日 | ①模板槽位 ②限频调度 ③烦躁动力学校准 | R-B1615 | **新增·主线** |
| IP-B1610-v2 预算聚焦干预 | 干预预算花在刀刃 | 从「A-最优」到「Neyman 分层×s_z 聚焦」 | 高 | 0.5 人日 | VarRed→V(j,s_z) | R-B1613 | **升级** |
| IP-B1611-v2 假设通道扩展 | 接纳技能级假设 | H_q 支持 h_v 与 h 并存 | 高 | 0.2 人日 | 队列 schema 扩展 | - | 升级·小改 |
| IP-B1612-v2 门控吸收管道状态 | 门控依据更全 | AffectGate 加入 n_quar/进度/budget | 高 | 0.3 人日 | 门控特征扩展 | R-B1615 | 升级·小改 |
| IP-B1609-v4 CausalMemoryDistillation | 概率混杂+证据强度 | 从「二值 conf+计数调度」到「conf_prob+加权调度」 | 高 | 1 GPU 4h | ①条目扩展 ②校准监控 ③调度替换 | R-B1609-v4 | **升级·主线** |
| MultimodalIntentInterface v2 | 三通道人机接口 | 显式手势/语音 + 隐式读取 + 主动表达 | 高 | 0.3 人日 | 合并 Iter3 接口+表达 | R-B1615 | 升级 |
| DecGraspPlannerV2 / FeedbackBot | 继承 | 同 Iter3 条件化 | 高 | 0.2 人日 | lvl 条件注入 | 继承 | 继承 |

## 8. 来源清单

1. Thrun, Burgard, Fox, *Probabilistic Robotics*（EKF/粒子滤波/一致性检验标准方法）
2. RT-2: Vision-Language-Action Models: https://arxiv.org/abs/2307.15818
3. OpenVLA: An Open-Source Vision-Language-Action Model: https://arxiv.org/abs/2406.09246
4. Octo: An Open-Source Generalist Robot Policy: https://arxiv.org/abs/2405.12213
5. EmpatheticDialogues (Rashkin et al.): https://arxiv.org/abs/1811.00207
6. Neyman 分配/分层抽样（标准统计方法，见 Lachin et al.）
7. 继承 Iter3 来源 1-9（AffectNet / FER2013 / OpenFace / Eureka / Text2Reward / L2R / Causal Confusion / DoWhy / Iter2 来源）

## 9. 本轮最大风险（一句话）

最大风险：状态估计的滤波器动力学使 Ẑ 误差具有时序自相关（缓变偏置而非独立噪声），置换/bootstrap 校准的独立性前提被打破——「已调整」的伪因果将以校准失效的方式批量晋升，且 Neyman 聚焦会主动把干预预算从「Ẑ 看似自信」的区域挪走，形成「最自信处最错」的逆选择，比 Iter3 的「未验证写入」更隐蔽、更难被现有闸门发现。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter4 产物：Causal-State-Empathetic Bipedal Policy (UB-P-CASE)

> 承接 UB-B16-Iter3（UB-P-CAB）。本轮核心升级：IP-B1613 环境状态估计器 / IP-B1614 VLA 慢系统提案器 / IP-B1615 共情表达调节器 / IP-B1610-v2 Neyman 聚焦干预 / IP-B1609 v4 概率混杂记忆蒸馏。Iter3 四主线全部保留：IP-B1611 假设通道扩展（接纳技能级假设）、IP-B1612 门控吸收管道状态、MultimodalIntentInterface 升级为三通道（显式手势/语音 + 隐式表情读取 + 主动表达）。全部升级不改变 Iter3 的接口与回退路径，模块全关时行为与 UB-P-CAB 逐位一致（回归测试项）。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F29 | EKF/粒子滤波是机器人状态估计标准工具；5 维低维状态解析更新在 CPU 上亚毫秒级；χ² 残差一致性检验（Normalized Innovation Squared）是滤波器失准的标准在线报警器 | Thrun/Burgard/Fox, Probabilistic Robotics | 2026-12-04 |
| F30 | RT-2/OpenVLA/Octo 证明 VLA 可将视觉-语言输入映射为动作 token 序列；推理延迟 0.3-3s 量级，不适合 50ms 控制回路，但适合低频慢系统；约束解码可限定输出到指定动作集合 | arXiv:2307.15818, 2406.09246, 2405.12213 | 2026-12-04 |
| F31 | 共情表达（如实状态播报）实证上降低对话方烦躁、提升信任与等待意愿；但过度/虚假表达反噬信任 | EmpatheticDialogues 及后续实证研究, arXiv:1811.00207 | 2026-12-04 |
| F32 | Neyman 分配（n_j ∝ √V_j）是分层实验方差最小化的标准结果，均匀分配的方差损失因子为 (Σ√V_j)²/(d·ΣV_j) ≥ 1 | 分层实验设计标准文献 | 2026-12-04 |
| F25-F28 | 继承 Iter3 事实底座（轻量 FER / Eureka 验证纪律 / Causal Confusion / DoWhy bootstrap CI） | 同 Iter3 | 2026-12-04 |

## 1. 符号总表（本轮新增/变更）

| 符号 | 含义 | 备注 |
|---|---|---|
| z=(μ,θ,φ_L,I_L,grit) | 隐环境状态：摩擦/坡度/光照方向/光强/纹理粒度，R⁵ | Iter3 的 Z 代理升级 |
| μ̂_t, Σ_t, s_z | Z 后验均值/协方差/归一化不确定度 tr(Σ)/d_z | 新增 |
| Ẑ 调整估计 Ĉ_adj | (1/K)Σ_k E[Y\|c,z_k], z_k~N(μ̂,Σ)，K=16 | 替代哈希分层 |
| A_safe | 动作原语白名单（stepping/grasping/recovery/...） | 新增，约束解码强制 |
| Π_v=(a_prim,θ_p,h_v,v_p) | VLA 技能提案：原语/参数/符号假设/来源置信度 | 新增 |
| ρ_sim, n_v | 仿真预筛通过率与干跑次数（N_sim=20）/ 真机终验证样本（8） | 新增 |
| expr_t | 表达输出：模板槽位（不确定什么+在做什么+ETA+当前策略） | 新增 |
| x_t, α, β, δ, κ_e | 烦躁水平动力学参数 | 新增 |
| conf_prob_j | 概率混杂标志 = σ(a·corr+b·s_z) | Iter3 二值 conf 升级 |
| lvl_j ∈ {param, skill} | 记忆条目层级 | 新增 |
| w_e(j) | 证据权重：do-证实=1.0，Ẑ 调整识别=0.5·exp(−s_z) | 调度计数加权 |
| λ_s, τ_s, ρ_min, η_v | u_c 的 s_z 系数 / 聚焦阈值 / 预筛阈值 / 软先验系数 | 新增超参 |

## 2. 核心设计

### 2.1 IP-B1613 EnvStateEstimator（控制回路内，EKF 主路径）

```
Algorithm EnvEstimate(obs, prev=(μ̂,Σ)):
  1. 特征增量提取（复用 obs_visual，不重复前向）：
     f_foot ← 足底六维力滑动前蠕变特征（斜率+方差比）
     f_imu  ← IMU 振动谱矩（2-8Hz / 8-20Hz 能量比）
     f_vis  ← 图像光照方向/强度统计 + 纹理粒度直方图
  2. EKF 预测：μ̂ ← f(μ̂)；Σ ← FΣFᵀ + Q   # f=缓漂随机游走，F≈I；Q 带老化膨胀
  3. EKF 更新：K ← ΣHᵀ(HΣHᵀ+R)⁻¹；μ̂ ← μ̂ + K(z_feat − h(μ̂))；Σ ← (I−KH)Σ
  4. 一致性自检：ν ← z_feat − h(μ̂)；S ← HΣHᵀ+R
     if νᵀS⁻¹ν > χ²_{0.99}(5)：触发粒子重置事件（异步，N=64 粒子）
  5. s_z ← tr(Σ)/d_z；return (μ̂, Σ, s_z)
```

**改进动机**：Iter3 的 Z 代理（光照/纹理哈希）是粗粒度、无不确定度的点值；本版给后验。s_z 直接进入 u_c 与 conf_prob——「看不清的地方」被显式建模，而不是等两种估计器打架才报警。

### 2.2 IP-B1610-v2 CausalConfigMapper（Neyman 聚焦干预）

```
Algorithm CausalCheckFeasibleV2(config, state, Ẑ):
  1. c_hier ← HierarchicalEncode(config)
  2. Ĉ_adj(c) ← (1/K)Σ_k E[Y|c, z_k], z_k ~ N(μ̂, Σ)   # backdoor with Ẑ posterior
  3. (σ, u_e, u_c) ← g_causal(φ_hier(c_hier), Ẑ)
     u_c(c) = max_j |Ĉ_obs(ACE_j) − Ĉ_adj(ACE_j)| + λ_s·s_z
  4. if σ > τ_σ and u_c < τ_c: return π(state, config)
  5. 预算聚焦：j* ← argmax_j V(j; s_z, CI_j)  s.t. Cost(j) ≤ b_j, budget_do > 0
     # V 为混杂残余方差；Neyman：n_j ∝ √V_j（定理 4），s_z 高的 (区域,维度) 优先
  6. if j* 存在 and s_z > τ_s:
       do(C_{j*} = c_{j*}+δ)（固定其余维度与 Ẑ 分层）；更新 ACE/CI；budget_do−1
  7. elif s_z ≤ τ_s and u_e > τ_e:  # Ẑ 调整已识别，仅观测采样补充
       观测采样（不烧 do 预算）
  8. else: action ← FallbackPolicy(state)
  9. return (σ, u_e, u_c, action)
```

**改进动机**：Iter3 干预选择只看 VarRed(ACE_j)；本版加入 s_z 聚焦——Ẑ 后验已识别的区域不烧预算，把 B_do 全部对准「看不清 + 混杂嫌疑重」的层（定理 4 保证严格不劣）。

### 2.3 IP-B1614 VLA-SlowProposer（异步，事件触发）

```
Algorithm SlowPropose(event):   # event ∈ {intent, failure, 周期巡检 N=20 回合}
  1. Π_v ← VLA.constrained_decode(意图/失败轨迹摘要, 原语白名单 A_safe)
     # 约束解码：a_prim 只能取 A_safe 内 token；θ_p 有安全包络
  2. 校验：a_prim ∈ A_safe ∧ ‖θ_p‖ ≤ 包络 ∧ schema 合法；任一失败 → 拦截记日志
  3. 仿真 do-预验证：N_sim=20 次干跑（固定其余维度），统计通过率 ρ_sim
     ρ_sim < ρ_min(=0.7) → 证伪，写入负样本库，h_v 记为 unsupported
  4. else 入真机终验证队列（有界，容量 8；优先级 = imp·v_p·新颖性）
  5. 真机终验证：n_v=8 小样本 → bootstrap CI 排零 → h_v 证实 → LT_M 入库（lvl=skill）
  6. 全程异步；提案队列满时拒新提案并触发 IP-B1615 表达告知等待时间
```

**改进动机**：Iter3 验证管道只收参数级假设（W6）；本版开技能级入口，且仿真预筛使真机预算（B_do/n_v）只花在预筛存活者身上——管道产能不变、有效输入翻倍。原语白名单把 LLM 纪律从参数空间推广到技能空间：VLA 永远不能发明动作，只能组合。

### 2.4 IP-B1615 EmpatheticExpressionModulator（限频，全异步输出）

```
Algorithm Empathize(state, ρ_t):   # 事件触发：进度节点/状态突变；限频 ≤1/回合
  1. if not expr_on: return
  2. if ρ_t < ρ_low and 已表达: return        # 烦躁时降频——表达也是打扰
  3. 模板槽位填充（只引用真实内部状态）：
     「我不确定 {argmax u_c 维度}，正在 {do-探针/等待验证}，
       预计 {ETA(budget, n_quar)}，期间用 {Fallback 策略名}」
  4. 模态选择：ρ_t < ρ_low → LED/静默；否则语音/表情屏（合成异步，不占控制预算）
  5. 内容一致性自检：播报的 n_quar/budget 必须取自当帧内存快照（禁止表演性自信）
```

**设计纪律**：表达只改「何时说、说什么」，绝不改动作选择；限频与烦躁降频是定理 5 反噬条件（β·ē > α·D̄·κ_e 可能反转）的直接工程化。

### 2.5 IP-B1609 v4 CausalMemoryDistillation（每 N=8 轮）

```
Algorithm DistillV4(ST_M, LT_M, H_q, Ẑ):
  1. for m ∈ ST_M 待晋升者（按 imp 排序）:
       if ∃h_v ∈ H_q 覆盖 m.pattern 且终验证通过:
           m̂ ← (pattern, ĉ, CI, conf_prob, imp, lvl=skill) → LT_M
       elif bootstrap |ĉ| > ε_c ∧ CI ∌ 0:
           m̂ ← (pattern, ĉ, CI, conf_prob, imp, lvl=param) → LT_M
       else: Q ← Q ∪ {m}（FIFO，|Q| ≤ 16，满则挤 imp 最低者）
  2. conf_prob ← σ(a·corr(pattern, Ẑ.μ̂) + b·s_z)   # 可靠性图监控，月度置换重校准
  3. H_q 出队已证伪假设 → 负样本库
  4. 证据加权调度：β_t ← β_max·Σ_j w_e(j)/(Σ_j w_e(j) + n_quar + κ)，κ=5
     w_e(do-证实)=1.0；w_e(Ẑ 调整识别)=0.5·exp(−s_z)——证据强度进可信度
  5. 读出降权：w_j ← exp(−η·conf_prob_j)
```

**与 Iter3 的差异**：conf 二值→概率（随 Ẑ 在线更新，不等下次蒸馏）；条目加 lvl；调度从「数条目」改为「加权证据」。回退不变：conf_prob 退二值、lvl 恒 param、w_e 恒 1 时逐位退化为 v3。

### 2.6 集成：CausalStateEmpathyBipedalPolicyWrapper

```python
class CausalStateEmpathyBipedalPolicyWrapper:
    def __init__(self, base_policy, budget_ms=50):
        self.base = base_policy
        self.walk_encoder = EncoderWalk()
        self.grasp_encoder = EncoderGrasp()
        self.risk_encoder = EncoderRisk()

        self.transformer_walk = UncertaintyAwareTransformer()
        self.grasp_planner = DecomposedGraspPlannerV2()      # Iter2/3 保留
        self.transformer_risk = UncertaintyAwareTransformer()

        self.fusion = CrossAttentionFusion()
        self.env_estimator = EnvStateEstimator()              # IP-B1613 新增
        self.causal_planner = CausalConfigMapperV2()          # IP-B1610-v2 升级
        self.feedback_memory = CausalMemoryModuleV4()         # IP-B1609 v4 升级
        self.intent_interface = TrilateralIntentInterface()   # 三通道：显式+读取+表达
        self.llm_queue = AsyncLLMFeedbackQueue()              # Iter3 保留
        self.slow_proposer = VLASlowProposer(whitelist=A_SAFE)  # IP-B1614 新增
        self.expression = EmpatheticExpression()              # IP-B1615 新增

        self.cost_opt = ConcurrentBudget(budget_ms)

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["concurrent_control"] = {
            "mode": "causal_state_empathy_bipedal",
            "budget_ms": self.cost_opt.budget,
            "modules": ["walk", "grasp_uncertainty", "risk",
                        "env_state_estimation", "causal_config",
                        "causal_memory", "trilateral_intent", "vla_slow"],
        }
        m["state_estimate"] = self.env_estimator.summary()   # μ̂ 对角 + s_z
        m["causal_registry"] = self.causal_planner.registry_summary()
        m["memory_status"] = self.feedback_memory.status()   # 含 conf_prob 校准状态
        m["pipeline"] = self.slow_proposer.queue_status()    # 提案/验证队列
        return m

    def get_action(self, obs, human_intent=None, affect_on=True,
                   estimate_on=True, expr_on=True):
        with torch.no_grad():
            h_walk = self.walk_encoder(obs)
            h_grasp, obs_visual = self.grasp_encoder.get_visual(obs)
            h_risk = self.risk_encoder(obs)

            out_walk = self.transformer_walk(h_walk)
            out_grasp = self.grasp_planner(h_grasp, obs_visual)
            out_risk = self.transformer_risk(h_risk)

        # 1) 环境状态估计（控制回路内，特征复用 obs_visual）
        Zhat = self.env_estimator.update(obs, obs_visual) if estimate_on \
               else self.env_estimator.frozen()          # 关闭→冻结哈希代理

        # 2) 隐性情绪门控（Iter3 保留 + 管道状态输入）
        rho, r_aff = self.intent_interface.affect_gate(
            obs_visual, u_t=self.causal_planner.last_u(),
            n_quar=self.feedback_memory.n_quar, active=affect_on)

        # 3) 因果配置检查（查表 O(1) + Ẑ 调整；必要时触发 do-探针，事件级）
        action_cfg = self.causal_planner.check(obs, Zhat, rho)

        # 4) 因果记忆融合（conf_prob 降权读取）
        action = self.feedback_memory.enhanced_fusion(
            out_walk, out_grasp, out_risk, action_cfg,
            human_intent=human_intent)

        # 5) 异步消化：LLM 解析 + VLA 提案终验证结果（不阻塞控制回路）
        self.llm_queue.drain_into(self.causal_planner.hypothesis_queue,
                                  self.feedback_memory)
        self.slow_proposer.drain_verified(self.feedback_memory)

        # 6) 共情表达（事件触发，异步输出，限频）
        if expr_on:
            self.expression.maybe_emit(self.causal_planner.snapshot(),
                                       self.feedback_memory.status(), rho)

        self.cost_opt.check_budget()   # 超载降级序：Ẑ 降频→FER 关→干预暂停
        return action

    def on_feedback(self, feedback, reward, success, utterance=None,
                    human_intent=None, failure_traj=None):
        self.feedback_memory.update(feedback, reward, success)
        if utterance is not None:
            self.llm_queue.submit(utterance, context=self.causal_planner.summary())
        if failure_traj is not None:              # 失败轨迹 → VLA 慢系统提案
            self.slow_proposer.submit(failure_traj,
                                      context=self.causal_planner.summary())
        if human_intent is not None:
            self.intent_interface.update(human_intent)

    def reset(self):
        self.base.reset()
        self.env_estimator.reset()
        self.causal_planner.reset()
        self.feedback_memory.reset()
        self.intent_interface.reset()
        self.llm_queue.reset()
        self.slow_proposer.reset()
        self.expression.reset()
        return {"ok": True}
```

## 3. 形式化与正确性论证

**定义 5（状态估计辅助因果识别）**
```
z_t ∈ R⁵；z_t = f(z_{t−1}) + w_t；y_t = h(z_t) + v_t
贝叶斯滤波 p(z_t|o_{1:t}) ∝ P(y_t|z_t)·∫p(z_t|z_{t−1})p(z_{t−1}|o_{1:t−1})dz_{t−1}
EKF 主路径；χ² 一致性自检 → 异步粒子重置；Ẑ_t = (μ̂_t, Σ_t)，s_z = tr(Σ_t)/d_z
Ĉ_adj(c) = (1/K)Σ_k E[Y|c, z_k], z_k ~ N(μ̂, Σ)
u_c(c) = max_j |Ĉ_obs(ACE_j) − Ĉ_adj(ACE_j)| + λ_s·s_z
j* = argmax_j V(j; s_z) s.t. Cost(j) ≤ b_j（Neyman 聚焦）
```

**定义 6（VLA 提案纪律）**
```
Π_v = (a_prim, θ_p, h_v, v_p)，a_prim ∈ A_safe（约束解码强制）
生效 ⟺ 白名单/包络校验 ∧ ρ_sim ≥ ρ_min ∧ 真机终验证 CI ∌ 0
未生效 Π_v 仅以 v_p·η_v 作软先验；慢系统全异步，绝不进 50ms 控制回路
```

**定义 7（表达策略与烦躁动力学）**
```
expr_t = Expr(u_t, u_c, n_quar, budget, ρ_t)；内容仅引用真实内部状态；限频 ≤1/回合
x_{t+1} = (1−δ)x_t + α·D_t − β·E_t，x ≥ 0；有效表达使下次打扰概率 ×(1−κ_e)
E[x_∞|表达] = max(0, (α·D̄(1−κ_e) − β·ē)/δ) < α·D̄/δ ⟺ β·ē > α·D̄·κ_e
```

**定义 8（概率混杂与证据加权调度）**
```
m_j = (pattern_j, ĉ_j, CI_j, conf_prob_j, imp_j, lvl_j)
conf_prob_j = σ(a·corr(pattern_j, Ẑ.μ̂) + b·s_z)（可靠性图监控）
晋升 ⟺ |ĉ_j| > ε_c ∧ CI ∌ 0，或 do-证实；skill 级另需终验证通过；否则滞留 Q（|Q|≤16）
β_t = β_max·Σw_e/(Σw_e + n_quar + κ)，w_do=1.0，w_adj=0.5·exp(−s_z)
读出：w_j = exp(−η·conf_prob_j)
```

**定理 3（Ẑ 误差下的调整偏差界）** 设 E[Y|c,z] 对 z 为 L-Lipschitz，Y∈[0,Y_max]，后验近似 P̂ 与真实滤波后验的 TV 距离为 ε_tv，则
|E[Y|do(c)] − ∫E[Y|c,z]dP̂(z)| ≤ L·E_{P̂}‖Z−Z*‖ + 2ε_tv·Y_max，Z* 为真实后验。
**论证要点**：把估计量拆为「真实后验下的调整估计」（do-识别目标，误差仅由后验内变差引起，受 Lipschitz 控制）与「后验近似误差」（受 TV 控制）。EKF 的 χ² 一致性检验恰是 ε_tv 失控的在线报警器（NIS 超界→粒子重置）。s_z 是第一项的在线可计算代理→u_c 的 s_z 项不是启发式。s_z→0 且滤波一致时恢复完全识别。∎

**定理 4（Neyman 聚焦的干预预算效率）** 各层混杂残余方差 V(j,·) 互异时，按 n_j ∝ √V_j 分配 B_do 个探针，相对均匀分配的方差降低因子为 (Σ_j√V_j)²/(d·Σ_jV_j) ≥ 1。
**论证要点**：分层估计总方差 Σ V_j²/n_j 在 Neyman 约束下取最小（Lagrange 乘子法），均匀分配是其可行点；V_j 差异越大（正对应 s_z 分布越不均）增益越大，故聚焦「严格不劣、通常严格优」。∎

**定理 5（表达对烦躁动力学的稳态改善）** |1−δ|<1 时线性递推稳态存在且为 (α·D̄(1−κ_e)−β·ē)/δ（截断于 0）；加表达严格降低稳态 ⟺ β·ē > α·D̄·κ_e。推论：存在最优表达频率 ē*；超过后「表达触发新打扰」使有效 α 增大，条件反转，烦躁反升——过度表达反噬的机理。∎

**定理 1/2（继承）**：Iter3 的伪因果记忆界（≤FDR_proc）与干预样本效率界继续成立；v4 的 conf_prob 与 w_e 只改变读出权重与调度速度，不改变「进入 LT_M 的唯一通道是晋升判据」这一结构，故定理 1 的界不被破坏。

**诚实边界**：(i) 非线性/非高斯观测下 EKF 有偏，粒子兜底异步；Lipschitz 常数校准依赖边界工况覆盖度，覆盖不足时定理 3 界失效方向未知——系统以 λ_s 放大与干预增加自动保守化。(ii) Ẑ 误差时序自相关是定理 3 未覆盖的系统性威胁（见风险 R-B1613 与本轮最大风险）。(iii) 定理 5 是线性化模型，人类烦躁动力学实际非线性，条件只作设计指导、由 e-B1615 实证校准。

**正确性论证（模块级回退单调性）**
- estimate_on=False：Ẑ 冻结为哈希代理值、Σ=大常数使 λ_s·s_z 项取 0、Ĉ_adj 用哈希分层——逐步退化为 Iter3 的 CheckFeasible，接口不变。
- expr_on=False：表达通道静默，门控退化为 Iter3 的 AffectGate。
- VLA 关闭：llm_queue 仍工作，技能提案通道空转，行为=Iter3。
- conf_prob 退二值、lvl 恒 param、w_e 恒 1：DistillV4 逐位退化为 v3。
- 全关后 wrapper 与 UB-P-CAB 输出逐位一致（回归测试必须项）。

## 4. 复杂度分析

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| EKF 更新+特征增量（IP-B1613） | 0.8-1.5ms | CPU | 5 维解析更新；特征复用 obs_visual |
| Ẑ 后验采样调整（K=16） | 0.5-1ms | CPU | 并入因果查表路径 |
| 粒子滤波兜底 | 异步/事件触发 | CPU | N=64，χ² 触发，不进控制回路 |
| VLA 慢系统（IP-B1614） | 0.3-3s | 云/本地大模型 | **异步**，事件触发（intent/failure/巡检） |
| 表达模板+调度（IP-B1615） | <0.5ms | CPU | 语音合成/表情渲染全异步 |
| 因果记忆读出 v4 | 1-2ms | CPU | 同 Iter3 + conf_prob 查表 |
| 继承模块（编码/检索/RefineNet/融合） | 33-48ms | GPU+CPU | 同 Iter3 |
| 控制回路总计 | 38-56ms | GPU+CPU | 预算 50ms；超载降级序：Ẑ 降频（每 2 帧）→FER 关→干预暂停 |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1613 | Ẑ 滤波误差时序自相关（缓变偏置），调整估计系统性失准且校准失效方向一致；Neyman 聚焦在「Ẑ 自信处」不设防 | χ² NIS 一致性自检+粒子重置；协方差老化（Q 膨胀）；可靠性图监控；s_z 高时不撤防（保留最小干预配额） | 退回 Iter3 哈希代理+分歧探测 |
| R-B1613-b | EKF 挤占 50ms 预算 | 特征复用不重复前向；超载降级序 | Ẑ 冻结为最后估计 |
| R-B1614 | VLA 提案产能淹没终验证管道（提案率>验证率→积压，重演 Iter3 最大风险） | 仿真预筛节流（ρ_min 淘汰）+优先级队列+有界提案队列（容量 8，满则拒新并表达告知） | 退回纯语言假设通道（Iter3） |
| R-B1615 | 过度表达/表达挤占任务/内容失真 | 限频 ≤1/回合+烦躁降频；模板只引用真实内部状态快照；一致性自检 | 关闭表达通道，等价 Iter3 |
| R-B1609-v4 | conf_prob 校准漂移（Ẑ 误差相关时高估可信度） | 可靠性图监控+定期置换重校准；漂移超阈自动退二值 | 退回二值 conf（Iter3） |
| R-B1610-12 | 继承 Iter3 风险（干预预算/u_c 误判、LLM 幻觉、FER 误读、Q 积压） | 同 Iter3 三道闸等机制 | 同 Iter3 |

## 6. 实验设计

### e-B1613 状态估计效应
- 数据：G1 Walking × 可测真值场地（摩擦/坡度/光照可控）× 传感消融（力觉+/−、视觉+/−）× B_do∈{0,5,10,15,30}
- 假设：Ẑ 误差 <15% 满量程时，相同 AUC 所需 B_do 从 Iter3 的 30 降至 ≤15；Ĉ_adj 偏差对比哈希代理降 ≥40%；u_c 与真实混杂强度相关性提升
- 指标：Ẑ 估计误差、B_do-AUC 曲线、Ĉ_adj 偏差、u_c-混杂相关性、χ² 报警率与重置后恢复时间

### e-B1614 VLA 慢系统效应
- 数据：新技能需求场景（上坡/湿滑/跨越）× 200 轮 × 人类语言级技能建议
- 假设：仿真预筛后真机终验证通过率 ≥70%（直接真机 ~50%）；技能入库后相关场景成功率 +15pt；控制回路零超时（VLA 全异步回归证明）；白名单外提案拦截率 100%
- 指标：提案生成率、预筛通过率、终验证通过率、技能增益、控制回路延迟分布、提案队列积压曲线

### e-B1615 共情表达效应
- 数据：会话 × 剧本烦躁轨迹 × 表达{关, 标准, 过度（频率×3）}
- 假设：打扰率相对 Iter3 门控基线再 ↓25%、烦躁恢复时间 ↓30%；过度表达反噬（烦躁回升）出现——直接检验定理 5 条件边界
- 指标：打扰率、烦躁轨迹、信任分（模拟）、表达消融、过度表达反噬曲线、表达内容与真实状态一致率（须 =100%）

### e-B1609-v4 概率混杂标志效应
- 数据：300 轮长程多目标搬运 × 注入伪相关（前期光照-失败耦合，后期解除）× Ẑ 传感
- 假设：耦合解除后 10 轮内 success 恢复 ≥95%（Iter3 为 20 轮内 95%）；conf_prob 与真实混杂 AUROC ≥ 0.85 且校准曲线不漂移
- 指标：恢复速度、conf_prob 校准曲线（reliability diagram）、Q 积压 ≤16 恒成立、证据加权调度曲线

### 消融
去 Ẑ（退哈希代理）/ 去 VLA / 去表达 / 去 Neyman 聚焦 / 去 conf_prob（退二值）——五个升级贡献可分离；全关后与 UB-P-CAB 输出逐位一致（回归测试项）。

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1613 EnvStateEstimator | 可感知混杂不该靠干预硬试 | 从「哈希代理+事后分歧」到「在线后验+χ² 自检」 | 中高 | 1 GPU 6h | ①EKF+特征复用 ②χ² 自检 ③粒子兜底 | R-B1613 | **新增·主线** |
| IP-B1614 VLA-SlowProposer | 技能级提案入口 | 从「参数级假设」到「白名单技能提案+仿真预筛双闸」 | 中 | 2 GPU 10h + API | ①VLA 接入 ②原语白名单 ③仿真预验证 | R-B1614 | **新增·主线** |
| IP-B1615 EmpatheticExpression | 双向共情输出 | 从「只读不写」到「如实状态播报+限频+反噬边界」 | 高 | 0.5 人日 | ①模板槽位 ②限频调度 ③动力学校准 | R-B1615 | **新增·主线** |
| IP-B1610-v2 聚焦干预 | 干预预算花在刀刃 | 从「A-最优」到「Neyman 分层×s_z 聚焦」 | 高 | 0.5 人日 | VarRed→V(j,s_z) | R-B1613 | **升级** |
| IP-B1611-v2 假设通道扩展 | 接纳技能级假设 | H_q 支持 h_v 与 h 并存 | 高 | 0.2 人日 | 队列 schema 扩展 | - | 升级·小改 |
| IP-B1612-v2 门控吸收管道状态 | 门控依据更全 | AffectGate 加 n_quar/进度/budget | 高 | 0.3 人日 | 门控特征扩展 | R-B1615 | 升级·小改 |
| IP-B1609-v4 CausalMemoryDistillation | 概率混杂+证据强度 | 从「二值 conf+计数调度」到「conf_prob+加权调度」 | 高 | 1 GPU 4h | ①条目扩展 ②校准监控 ③调度替换 | R-B1609-v4 | **升级·主线** |
| TrilateralIntentInterface | 三通道人机接口 | 显式手势/语音 + 隐式读取 + 主动表达 | 高 | 0.3 人日 | 合并 Iter3 接口+表达 | R-B1615 | 升级 |
| DecGraspPlannerV2 / FeedbackBot v4 | 继承 | 同 Iter3 条件化 + lvl 注入 | 高 | 0.2 人日 | lvl 条件注入 | 继承 | 继承·小改 |

## 8. 来源清单

1. Thrun, Burgard, Fox, *Probabilistic Robotics*（EKF/粒子滤波/一致性检验）
2. RT-2: Vision-Language-Action Models: https://arxiv.org/abs/2307.15818
3. OpenVLA: An Open-Source Vision-Language-Action Model: https://arxiv.org/abs/2406.09246
4. Octo: An Open-Source Generalist Robot Policy: https://arxiv.org/abs/2405.12213
5. EmpatheticDialogues (Rashkin et al.): https://arxiv.org/abs/1811.00207
6. Neyman 分配/分层抽样标准结果（分层实验设计文献）
7. 继承 Iter3 来源 1-9（AffectNet / FER2013 / OpenFace 2.0 / Eureka / Text2Reward / L2R / Causal Confusion / DoWhy / Iter2 来源 1-6）

## 9. 本轮最大风险（一句话）

最大风险：状态估计的滤波器动力学使 Ẑ 误差具有时序自相关（缓变偏置而非独立噪声），置换/bootstrap 校准的独立性前提被打破——「已调整」的伪因果将以校准失效的方式批量晋升，且 Neyman 聚焦会主动把干预预算从「Ẑ 看似自信」的区域挪走，形成「最自信处最错」的逆选择，比 Iter3 的「未验证写入」更隐蔽、更难被现有闸门发现。
<!-- ARTIFACT:END -->