# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：运动规划 / 模仿学习 / 多轮对话）

> 检索日期：2026-12-23。本轮承接 GAIT-LOOP-ROL-ETHOS-PC 的全部积累，提出 **GAIT-LOOP-ROL-ETHOS-BP**：Bio-Inspired Proprioception & Explainable Ethics Loop for Long-Horizon Locomotion。核心主张：GAIT-LOOP-ROL-ETHOS-PC 引入了「运动控制合规、泛化自适应、伦理合规、并发软推理」四层，但它们仍基于**机械感知假设**：关节力矩/接触力是**直接可测**的、**无延迟**的。而在真实机器人上，这些信号常被**关节轴向传感延迟**、**接触力计算误差**、**人类行为不可预测性**所放大。

**直觉解释（先给画面，再给定义）**：
- **仿生本体感知**：不是「读取关节编码器」，而是像人类大脑的**皮层-丘脑-脊髓环路**一样，拥有**预测-纠偏-自校准**的本体模型：在每一步落地前，系统先预测接触力分布；落地后立即比较预测与实际；通过**体征学习**（proprioceptive affordance）持续更新阻抗策略；当模型置信度降至阈值以下时，自动触发「保守模式」并向人类请求帮助。
- **可解释伦理闭环**：不是「事后审计」，而是像医生解释手术方案给患者听的**共识解释**：伦理违规判断不再是黑盒 DFA 结果，而是生成**可听懂的因果链**（"因为检测到人类靠近我的左侧腿部，所以减慢 20% 让出 0.5m 通行权"），并可经**多轮对话**与人类确认；若人类提出异议，系统能**迭代修正**策略或**请求悬赏澄清**。

**本轮动机**：
1. **本体感知延迟是系统瓶颈**：500–1000Hz MCL QP 的正确性依赖瞬时的 `ρ_t`，但关节力/接触力传感器的物理延迟可达 5–20ms。若预测不足，阻抗调节会落在事后，导致**关节冲击**甚至**人机碰撞**。
2. **并发软推理的信任度不可言明**：当 `C_t` 接近 `C_min` 时，系统会自动调整权重，但人类操作者看不到「为什么」；长此以往，系统行为变得**不可解**，导致**信任崩塌**。
3. **伦理决策是认知协商过程**：当前伦理 DFA 的 `φ^eth` 只能给定「让行」或「不让行」，却无法解释「让行 3 秒、距离 0.8m、为何不让行」；在办公机器人场景中，**人类意愿表达**（Multi-Round Dialogue）是唯一合法的「同意」途径。
4. **仿生本体感知可统一框架**：将「生物本体感知」、「可解释伦理闭环」、「多轮对话确认」纳入**同一种学习范式**——**体征-语言-行为三模态联合建模**——实现从「像机器人」到「像有血有肉的伙伴」的跃迁。

**本轮核心判断**：
1. **仿生本体感知 = 预测-纠偏-自校准**：引入**生物本体模型** `B(θ)`（受控于 `θ`)；在线**体征学习** `χ(s, a, ρ)` 输出**可解诊因果图**；当 `KL(pred||actual) > τ_prop_pred` 时，触发**保守阻抗**并发出**求助信号**。
2. **可解释伦理闭环 = 因果图 + 多轮对话策略**：伦理判断 `ψ^eth` 不再是 DFA 硬阈值，而是生成**因果贝尔塞姆图** `G^eth`，节点为「感知-推理-决策」；系统可查询 `G^eth` 中的任意路径解释；人类可通过自然语言/手势反馈，系统接受后**闭环更新** `φ^eth`。
3. **多轮对话 = 解释-反馈-共识**：引入**解释策略网络** `π^explain` 与**反馈解释师** `η^dialogue`；每轮对话生成**可执行动作解释** `e_t`；用户反馈后，系统执行**解释闭环梯度** `∇_φ L_dialogue`；若 N 轮仍达成共识，自动降级为「由保守策略代为决策」。
4. **五模态联合框架**：`M_t = (B(θ), π^explain, η^dialogue, C^concurrent, φ^eth)` 五要素构成**闭环认知-行动-解释-共识**链路；每一步输出 `a_t = π^act(s_t, ζ_t, B(θ))`，并附带 **可回放解释日志**。

**形式化框架（编号 207-235，延续 186-195 + 195a-225 + 195b-235）**：
207. **生物本体模型**：`B(θ) = f_{proprio}(s_{hist}, a_{hist})` 输出对 `τ_t, f^{cont}_t` 的**贝叶斯预测分布**；`θ` 通过体征反馈在线更新；模型包含**预测-误差-自适应**三个子网络。
208. **体征感知**：状态 `(q_t, \dot q_t, f^{cont}_t, τ_t, s_{hist})` 经`χ_{enc}`压缩为**本体特征向量** `h^prop_t`；特征维持 **滑动窗口记忆** `H^prop = \{h^prop_{t-k},...,h^prop_t\}`。
209. **预测-纠偏机制**：预测 `p(τ_t, f^{cont}_t | s_t, a_t) = B(θ)`；纠偏误差 `ε^prop_t = KL(p||p^{obs})`，触发阈值 `τ_prop_err`；若超阈，进入 **求助-保守模式**。
210. **仿生阻抗回环**：`ζ_t = κ(\hatτ_t, \hatf^{cont}_t, θ_t) = K^{bio}(θ)(x^{eq}_t - \hatq_t) - D^{bio}(θ)\hat{\dot q}_t`，其中 `K^{bio}, D^{bio}` 为**生物学习的阻抗参数**。
211. **可解释伦理贝尔塞姆图**：`G^eth = (V^eth, E^eth, w^eth)` 顶点为「感知事件-伦理谬误-决策-后果」，边权 `w^eth` 表示**自信度**与**解释力度**；从根节点到决策节点形成**解释路径**。
212. **解释生成器**：`π^explain: (q_t, G^eth, ψ^eth) → e_t`**自然语言解释序列**；解释包含「感知依据-推理链条-行动方案-后果预估」。
213. **多轮对话策略**：`π^dialogue: (e_t, h^{human}_t) → a^conf_t, φ^{eth}_{t+1}`；其中 `h^{human}_t` 为人类反馈编码，`φ^{eth}_{t+1}` 为**可更新的伦理契约**。
214. **因果伦理判断**：`ψ^eth(s_t, a_t) = max_{path∈paths(root→decision)} ∏_{e∈path} w^eth_e · conf^{task}(a_t)`，输出同时包含**置信区间** `[ψ^eth_{low}, ψ^eth_{high}]`。
215. **解释闭环梯度**：`L^dialogue = CE(π^dialogue(h^{human}), g^{gold}) + λ·KL(φ^{eth}_{t+1}||φ^{eth}_t)`，其中 `g^{gold}` 来自**人类标注的安全驱动**。
216. **求助信号语义学**：`σ^{help}_t = 1[ε^prop_t > τ_prop_err ∨ C_t < C_{min} ∨ ψ^eth_{high} < 0.5]`，触发 `G^{help}` 降级。
217. **求助行为族**：`A_{help} = {return_home, request_human, switch_to_safe_gait, reduce_speed, stop_and_wait}`。
218. **生物本体置信度**：`conf^{prop}_t = 1 - H(B(θ_t))`（熵的反函数），置信度下降时自动收紧 `ζ_t → ζ^{safe}`。
219. **本体-伦理协同约束**：
```
Pr[unsafe ∨ deadlock ∨ ethics-violation ∨ untrust] ≤
ε_{safe} + α_{seq} + δ_{plan} + δ_{gait} + ε_{contract} + ε_{rec} + α_{gen} + ε_{eth} + β^{prop}_{err} + β^{conc} + β^{explain}
```
其中 `β^{explain}` 为**解释不满意**导致的信任崩塌概率。
220. **最优解释子问题**：在信息约束下，找最小解释集合 `E^opt = argmin_{E} |E| s.t. ∀v∈{trust, safety, efficiency}，info(v|E) ≥ I_v^{req}`。
221. **体征置信域**：`K^{proprio} = {ρ: conf^{prop}(ρ) ≥ 0.8}`，系统默认要求 `ρ_t ∈ K^{proprio}` 才能进入 **正常模式**。
222. **求助-保守模式切换**：`mode ← g( conf^{prop}, C_t, ψ^eth_{high} )`，其中 `g: [0,1]^3 → {normal, cautious, help, abort}`。
223. **体征贝叶斯更新**：`θ_{t+1} = θ_t + η·∇_θ log p(ρ_t | B(θ)) · (ρ_t - \hatρ_t)`，实现**预测-纠偏**的在线学习。
224. **生物-机械阻抗映射**：
```
K^{bio}_i = α_K·K^{mech}_i + (1-α_K)·K^{learned}_i(θ)
D^{bio}_i = α_D·D^{mech}_i + (1-α_D)·D^{learned}_i(θ)
```
其中 `α_K, α_D` 随 `conf^{prop}` 线性调节。
225. **解释可追溯性**：记 `trace^explain_t = (e_t, h^{human}_t, a^conf_t, φ^{eth}_t)`，每步追加 `trace^explain_t ∈ AuditLog`，支持 **事后复盘** 与 **责任归因**。

**下轮遗留**：
- 体征学习的样本效率：如何在 100 步内完成 `B(θ)` 的初始校准？
- 解释的计算成本：贝尔塞姆图的 10Hz 推理与自然语言生成是否能在 100ms 内完成？
- 多轮对话的同步性：人类反馈的语义噪声如何被 `η^dialogue` 稳健地解码？
- 求助信号的误激励：误判的 `σ^{help}` 是否会导致任务永久卡死？
- 解释门槛的公平性：不同地区/语言的解释模板如何自动适配？

**本轮最大风险**：五模态闭环（生物本体、可解释伦理、对话、并发、降级）的引入会**显著增加控制律的维数**，从「4 维权重向量」增至「12 维（阻抗、置信度、解释、对话、求助、协同约束）」。若协同参数 `α_K, α_D, τ_prop_err, τ_{explain}` 调参不当，系统可能在**置信度过高导致冲突**或**置信度过低导致过度保守**；同时，**解释闭环的梯度更新**若不收敛，会导致 `φ^{eth}` 持续漂移、**法规不合规**风险剧增。必须在 **软约束**（KL 散度、因果图权重平滑、解释阈值）与 **硬约束**（置信下界、求助信号）之间找到可证明的平衡。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UNIBOT-GAIT-SIG: Unified Embodied Foundation Model with Social-Impact Governor for Long-Horizon Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展（延续 186-195 + 195a-225 + 195b-235 + 236-260）

继承 GAIT-LOOP-ROL-ETHOS-BP 的全部符号不变，新增：

| 符号 | 解释 |
|---|---|
| $U_φ$ | UniBot-V1 风格统一具身基础模型（backbone 参数 $φ$） |
| $T, D$ | 统一 tokenizer / action decoder |
| $e$ | 本体/形态令牌（embodiment token，含 URDF 摘要与关节限位） |
| $x_t = T(o_t, ℓ_t, e)$ | 统一多模态 token 序列 |
| $z_t = Enc_φ(x_t)$ | 共享 latent 表示 |
| $a_t^{raw} = D_φ(z_t, ℓ_t)$ | 候选动作块 |
| $q_t = H_φ(z_t) ∈ R^m$ | 低维影响草图（$m=|K||D|$） |
| $I_t ∈ R_+^{|K|×|D|}$ | 社会影响张量 |
| $K, D$ | 利益相关者群集合 / 影响维度集合 |
| $SIA_ψ$ | 社会影响代理（分位数预测 + 数字孪生校正） |
| $ω_{k,d} = ω_0(1+η_{irr}·Irr_{k,d})$ | 含不可逆性加权的影响权重 |
| $J^{soc}_π$ | 折扣社会成本泛函 |
| $B_t$ | 社会影响预算 / 社会许可证 |
| $A^{hard}$ | 硬权利约束动作集（不可用预算交易） |
| $U_t^{soc}, L_t^{soc}$ | 社会影响 conformal 上下界 |
| $Δ^{fair}$ | 分布公平差距（max-min，另报 Gini） |
| $π^{ask}$ | 参与式澄清策略 |
| $θ_{gov}$ | 外置治理参数（签名、版本化、冻结） |
| $SIG_{θ_{gov}}$ | 社会影响护盾（Social Impact Governor） |
| $L_t$ | 社会影响账本（哈希链） |
| $T_t, Λ_t$ | 信任 / 合法性慢变量 |
| $Attr(a_t)$ | 反事实社会影响归因 |
| $r̃_t$ | 训练用社会感知奖励（运行时不可被模型用于治理） |

### 0.2 算法步骤

**算法 1：UNIBOT-GAIT-SIG 离线训练与治理构建**
```
输入：多本体示范 D_multi，既有 BP 训练产物，现场/参与式数据 D_field，
      硬约束法规清单（ISO/TS 15066, ISO 13482, 隐私/劳动法规），治理委员会配置
输出：U_φ*, H_φ*, SIA_ψ*, conformal 校准集, π_ask*, SIG_{θ_gov}, 账本密钥, SIA 报告

1. 统一令牌化与 backbone 预训练/微调：
   - 构建 T：视觉 patch、本体标量分箱、语言 token、动作分箱/扩散流；
   - 形态令牌 e 由 URDF 摘要 + 关节限位 + 传感器配置编码；
   - 多本体多任务训练：a^{raw} 采用 flow/diffusion action chunk 头 (H=16)；
   - 损失：任务模仿/强化 + 轨迹平滑 + 跨本体一致性正则。

2. 影响草图头训练：
   - H_φ(z_t) 输出 m=|K|×|D| 维 ΔI 分位数（P50/P90）；
   - 标签来自 D_field 的人工审计与传感器事件；
   - 约束：对速度、接触力、接近距离单调；低维、可审计。

3. 社会影响代理 SIA_ψ：
   - 特征：(q_t, a_t, 场景上下文, 历史 I_t)；
   - 架构：分位数 GBM/小型 Transformer 集成 + 数字孪生 Sim；
   - 损失：pinball loss + 单调正则 + 因果正则 + 跨站点分组校准；
   - 偏见审计：按 K 分组报告漏报率/高估率。

4. Conformal 校准：
   - 按站点/时段留出校准集，计算 conformity score；
   - 得到全局与分组阈值 Q_{1-α}；存储用于在线 U_t^{soc}；
   - 标注 exchangeability 假设；漂移检测器单独训练。

5. 硬约束抽取与 policy-as-code：
   - 法规与伦理委员会规则编译为可验证规则集 A^{hard}；
   - 生成签名配置 θ_gov = (B_t 初值, δ_soc, ε_fair, τ_unc, τ_conf, r_shield, γ)；
   - 与 U_φ、SIA_ψ 隔离存储，禁止参与反向传播。

6. 参与式治理初始化：
   - 召开利益相关者工作坊确定 K、D、ω 与预算 B_t；
   - 记录异议、代表性质询、采纳/不采纳理由；
   - 形成 SIA baseline 报告与 DPIA。

7. 异步解释与对话模型训练：
   - 解释 LLM 蒸馏/缓存，仅异步展示与询问，不进入控制环；
   - 训练 π_ask：在最小打扰约束下选择对象与问题；
   - 训练反馈解码器，输出对预算/同意的更新建议（需人确认）。

8. 联合微调（治理冻结）：
   - 仅更新 φ, ψ, 解释器；损失见 0.6；
   - 每轮检查 SIG 未被调用或参数哈希不变；
   - 红队测试：奖励黑客、护盾绕过、战略行为污染 SIA。

9. 生命周期 SIA 基线：
   - scoping → baseline → predict → mitigate → monitor → engage → redress → retire；
   - 输出系统卡、模型卡、隐私影响评估、申诉流程与回滚点。

返回：dict(U_phi, H_phi, SIA_psi, conformal, pi_ask, SIG, ledger_keys, reports)
```

**算法 2：UNIBOT-GAIT-SIG 在线执行（快慢双环 + 外置护盾）**
```
输入：(obs, state, mission ℓ, prev_I, prev_plan, prev_cmd)

【慢回路 5–20Hz：统一提议 + 社会影响评估】
1. 统一令牌化：
   - x_t = T(vis_t, prop_t, ctx_t, ℓ_t, e)；
   - z_t = Enc_φ(x_t)，a_t^{raw} = D_φ(z_t, ℓ_t)，q_t = H_φ(z_t)。

2. 社会影响预测与风险上界：
   - ΔI_pred = SIA_ψ(I_{t-1}, q_t, a_t^{raw}, c_t)（分位数）；
   - U_t^{soc} = Q_{1-α}(J^{soc} | history)；
   - 计算 Δ^{fair} 预测与冲突度 conflict_t。

3. 护盾审查（SIG_{θ_gov}）：
   - if ∃h∈H^{hard}: 预测违反 → 进入 clip/abort；
   - if U_t^{soc} > B_t - margin → 进入 ask/defer；
   - if U_t - L_t > τ_unc ∨ conflict_t > τ_conf ∨ 新利益相关者:
       触发 π_ask，选择 k* = argmax_k PotentialImpact_k · Vuln_k；
       获得回应/同意 → 更新预算与约束；超时 → defer/安全停。
   - 输出 mode ∈ {allow, clip, ask, defer, abort} 与 safe action chunk。

4. 慢回路其他职责：
   - 漂移检测：若输入/影响分布漂移 → 重校准或 defer；
   - 若 Λ_t 低（合法性低）→ 加严监督、增加参与频次；
   - 解释与对话完全异步：生成 e_t、收集人类反馈并写入账本。

【快回路 500–1000Hz：执行与不可绕过护盾】
5. 接收 allow/clip 的候选块与护盾参数（r_shield, A^{hard} 投影器）。
6. 每控制周期：
   - a_t = Π_{A^{hard}∩A^{budget}}(a_t^{raw})；
   - 若投影距离 > r_shield 或无可行解 → safe stop + 触发慢回路 defer；
   - 输出关节/阻抗目标，经低层安全壳与执行器投影。
7. 执行后测量：
   - 实测 ΔI_t、能耗、接触/隐私事件；
   - 更新 I_t，追加账本 L_t = H(L_{t-1}, ΔI_t, a_t, z_t, q_t, Attr_t)；
   - 将 (pred, actual) 放入在线校准缓冲（不直接改 θ_gov）。
8. 申诉与修复：
   - 收到 grievance → 立即暂停、人工复核、必要时回滚/补偿，
     系统性事件进入离线模型/约束更新流程。
9. 安全兜底：
   - 慢回路超时 → 保持上一安全动作或安全停，绝不阻塞快回路；
   - 运行时监控 SIG 哈希与心跳，异常即进 abort。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 统一 tokenizer + backbone | $O(L^2 d + L d^2)$ | $O(L d)$ | 慢回路 5–20Hz，动作块 $H=16$ |
| 影响草图头 $H_φ$ | $O(d·m)$ | $O(m)$ | $m=|K||D|$，低维 |
| SIA 代理前向 | $O(m^2)$ | $O(m^2)$ | 分位数集成，可并行 |
| Conformal 上界查询 | $O(\log n_{cal})$ | $O(n_{cal})$ | 预排序；在线只查表 |
| 护盾规则与投影 | $O(KD + n_j)$ | $O(KD)$ | 快回路主开销，目标 < 1ms |
| 低层阻抗/QP | $O(n_j^3)$ | $O(n_j)$ | 500–1000Hz，沿用 MCL |
| 哈希账本追加 | $O(1)$ | $O(1)$/条 | 异步/批量写入 |
| 解释 LLM | $O(L_{text}^2 d)$ | $O(L_{text})$ | 完全异步，不入控制环 |
| 整体快回路 | $O(KD + n_j^3)$ | $O(KD + n_j)$ | 与统一模型/LLM 解耦 |
| 整体慢回路 | $O(L^2 d + m^2)$ | $O(Ld + m^2)$ | 可 20ms 级；漂移时降级 |

### 0.4 正确性论证

**假设 A1（护盾完整性）**：快回路每个控制周期都执行 $Π_{A^{hard}}$ 且慢回路无法跳过快回路直接驱动执行器；硬件故障率上界 $ε_{act}$。

**引理 44（硬约束护盾可靠性）**：若 $A^{hard}$ 的规则编码与物理约束一致、投影与快回路原子执行，则无故障时 $Pr(a_t ∉ A^{hard}) = 0$，含故障时 $≤ ε_{act}$。∎

**引理 45（社会影响 conformal 覆盖）**：在站点/时段 episode 可交换且校准集独立的假设下，$Pr(J^{soc} > U_t^{soc}) ≤ α$。若护盾仅在 $U_t^{soc} ≤ B_t$ 时放行，则预算违背概率 $≤ α$。∎

**引理 46（最差群组保护）**：若 $Δ^{fair} ≤ ε_{fair}$ 且 $J^{soc}$ 含 $ρ·max_k$ 惩罚，则任一群组期望伤害 $E[I_k] ≤ \bar I + ε_{fair}/2$，避免以平均安全掩盖弱势群体受损。∎

**引理 47（治理不可绕过性）**：若 (i) $θ_{gov}$ 签名且与 $φ,ψ$ 存储隔离，(ii) 梯度不能写入 $θ_{gov}$，(iii) 运行时校验哈希与心跳，则模型优化过程无法修改约束；绕过需运行时攻击，其成功概率上界记为 $ε_{gov}$。∎

**定理 12（UNIBOT-GAIT-SIG 综合安全-权利-公平-隐私-合法性界）**：
```
Pr(unsafe ∨ rights-violation ∨ unfair ∨ privacy-breach ∨ trust-collapse)
  ≤ ε_safe + α_seq + δ_plan + δ_gait + ε_contract + ε_rec
    + α_gen + ε_eth + β_prop + β_conc + β_explain
    + α_soc + ε_fair + ε_priv + ε_gov + ε_act
```
其中 $α_{soc}$ 为 conformal 覆盖失败率，$ε_{fair}$ 为公平约束违背，$ε_{priv}$ 为隐私审计上界（DP 预算/访问控制），$ε_{gov}$ 为治理绕过/实现故障，$ε_{act}$ 为执行器故障。∎

**证明（框架）**：在定理 11 的 BP 各项风险上，加入社会影响护盾后，预算违背由引理 45 的 $α_{soc}$ 控制，硬权利违背由引理 44 与 47 的 $ε_{act}+ε_{gov}$ 控制，分布不公由引理 46 与训练期公平约束控制，隐私泄露由差分隐私与访问控制上界 $ε_{priv}$ 控制；对联合事件做 union bound 得结论。注意：隐性有害策略若未被 $q_t,a_t,I_t$ 观测到，不属于该界的可证范围，列为残余风险。∎

### 0.5 算法设计细节

**统一 backbone $U_φ$**：
- 形态：多模态 Transformer（视觉 ViT patch tokens + 本体标量分箱 tokens + 语言 tokens + 动作 tokens），动作头用 flow-matching/diffusion action chunk；
- 规模与部署：边缘侧 1–3B 量化模型负责 10–20Hz 动作块，云端大模型只做离线规划与非实时解释，绝不进入控制环；
- 本体令牌 $e$：URDF 摘要（关节数、连杆长度归一化、自由度、限位、传感器模态掩码）经 MLP 映射；
- 关键输出：$a_t^{raw}$（归一化关节/阻抗目标）、$q_t$（$m$ 维影响分位数）、$z_t$（日志哈希用，不存原始隐私）。

**影响草图头 $H_φ$**：
- 输出每 $(k,d)$ 的 P50/P90 分位数；
- 结构约束：对接近速度、接触力、进入隐私区时长单调不减；
- 训练标签来自审计过的现场数据与仿真事件；$m \le 40$，便于人审与规则校验。

**社会影响护盾 $SIG_{θ_{gov}}$**：
- 结构：小型可解释决策表/线性规则 + 硬规则引擎（不是神经网络）；
- 模式：`allow`（放行）、`clip`（投影到安全/预算内）、`ask`（参与式询问）、`defer`（延迟等待）、`abort`（安全停）；
- policy-as-code：YAML/DSL 编译为可验证规则，签名哈希，版本化；运行时只读挂载；
- 与模型隔离：独立进程/容器，watchdog 与心跳；任何心跳丢失默认 abort；
- 参数 7 个：$B_t, δ_{soc}, ε_{fair}, τ_{unc}, τ_{conf}, r^{shield}, γ$。

**社会影响代理 $SIA_ψ$ 与 conformal**：
- 分位数集成（GBM + 小型序列模型）+ 数字孪生 Sim 提供反事实；
- 采用 split conformal 得到 $U_t^{soc}$；用 change-point 检测分布漂移，漂移则暂停放行并重校准；
- 校准集按站点/人群分组，报告每组的 coverage 与 worst-group 指标；
- 反事实归因：动作块 Shapley 分摊，写入账本。

**社会影响账本 $L_t$**：
- 字段：时间、治理版本哈希、$a_t$、$q_t$、$\Delta I_t$、$Attr_t$、同意/预算变更、无原始视频/音频；
- 哈希链 append-only；个人数据差分隐私（$\epsilon_{DP}$ 预算按人/天管理）；访问分级与保留期限；
- 外部审计接口与申诉工单；grievance 触发暂停、复核、回滚/补偿。

**生命周期 SIA 与参与式流程**：
- 阶段产物：SIA 报告、利益相关者登记表、DPIA、系统卡、模型卡、申诉日志、退役计划；
- 参与式设计：工作坊、代表性抽样、异议记录；$K$ 必含非使用者、一线工人、脆弱群体代表；
- 法规映射：EU AI Act 风险管理/透明度、GDPR 数据最小化、ISO/TS 15066 协作机器人安全、ISO 13482 个人护理机器人、NIST AI RMF；
- 环境：边缘/云能耗与碳排计入 $D$ 与预算；避免「越保守越算」的能耗反噬。

### 0.6 联合损失（治理参数不参与梯度）

```
L^{UNI} = L_{task}
        + λ_prop · ( L_prop-est + λ_KL·E[KL(B(θ))] )
        + λ_sketch · L_quantile( q_t , ΔI^{audit} )
        + λ_sia · ( L_pinball(SIA_ψ, ΔI^{obs})
                    + λ_mono·Monotonic + λ_causal·Causal )
        + λ_soc · E[ J^{soc} ]
        + λ_fair · E[ max(0, Δ^{fair} - ε_{fair}) ]
        + λ_cal · E[ max(0, coverage_gap) ]
        + λ_explain · L_explain-gen + λ_dialogue · L_dialogue
        + λ_trust · E[ -log π_ask(有效回应) ]
```
说明：$L_{task}/L_{prop}/L_{explain}/L_{dialogue}$ 继承 BP；$θ_{gov}$ 冻结且不接收梯度；运行时奖励 $r̃$ 不用于护盾决策。

### 0.7 系统架构（快慢双环 + 统一能力 + 外置治理）

```
┌──────────────────────────────────────────────────────────────────────┐
│ 任务 ℓ ∧ 法规/权利 H^{hard} ∧ 参与式预算 B_t (policy-as-code, 签名)     │
│                                   │                                  │
│                                   ↓ (慢回路 5–20Hz)                  │
│   ┌────────────────────────────────────────────────────────────┐     │
│   │ UniBot-V1 统一 backbone U_φ                                │     │
│   │ tokens(vis, prop, language, e) → z_t → a^{raw}, q_t         │     │
│   └──────────────────┬─────────────────────────┬───────────────┘     │
│                      │ q_t, a^{raw}            │ z_t(哈希/审计)       │
│                      ↓                         ↓                     │
│   ┌──────────────────────────────┐   ┌──────────────────────────┐   │
│   │ SIA_ψ 分位数预测 + 数字孪生    │   │ 解释/对话 (异步 LLM)      │   │
│   │ → ΔI, U_t^{soc}, Δ^{fair}     │   │ π_ask, e_t, 人类反馈      │   │
│   └──────────────┬───────────────┘   └────────────┬─────────────┘   │
│                  ↓                                │                 │
│   ┌───────────────────────────────────────────────▼─────────────┐   │
│   │ SIG_{θ_gov}: 外置护盾（rule/policy-as-code, 不可被梯度改写）  │   │
│   │ 输出 {allow, clip, ask, defer, abort}                        │   │
│   └──────────────┬──────────────────────────────────────────────┘   │
│                  │ allow/clip 动作块 + 投影参数                      │
│                  ↓ (快回路 500–1000Hz)                              │
│   ┌──────────────────────────────┐                                 │
│   │ 硬约束投影 Π_{A^{hard}} + MCL │                                 │
│   │ 低层安全壳 / 执行器投影        │                                 │
│   └──────────────┬───────────────┘                                 │
│                  ↓                                                 │
│            机器人关节/阻抗动作                                       │
│                  │ 实测 ΔI, 能耗, 事件                              │
│                  ↓                                                 │
│   ┌──────────────────────────────┐                                 │
│   │ 社会影响账本 L_t (哈希链, DP) │←→ 申诉/复核/回滚/补偿            │
│   │ + 漂移检测 + 信任/合法性慢变量 │                                 │
│   └──────────────────────────────┘                                 │
│                  ↓                                                 │
│      生命周期 SIA 监测 → 重校准/重训练/退役                          │
└──────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def train_unibot_gait_sig(prev_models, multi_embodiment_data, field_data,
                          regulations, governance_board, alpha=0.05):
    # 1. 统一 tokenizer + backbone
    tokenizer = UnifiedTokenizer(vis_patch=16, proprio_bins=256)
    U_phi = UnifiedEmbodiedTransformer(
        hidden=2048, layers=24, action_dim=robot.n_joints,
        action_chunk=16, impact_dim=len(K) * len(D),
    )
    for batch in multi_embodiment_data:
        loss = task_and_imitation_loss(U_phi, tokenizer, batch)
        loss.backward(); opt.zero_grad(); opt.step()

    # 2. 影响草图头（低维、单调）
    for batch in audit_field_batches(field_data):
        q = U_phi.impact_sketch(batch.obs, batch.lang, batch.embodiment)
        loss = quantile_loss(q, batch.delta_I_audit) + monotonic_penalty(q)
        loss.backward(); opt_sketch.step()

    # 3. SIA 代理 + 数字孪生
    SIA_psi = QuantileImpactEnsemble(backbone="gbm+small_transformer")
    train_sia(SIA_psi, field_data, causal_regularizer=True, group_audit=K)

    # 4. Conformal 校准（按站点/时段）
    cal_scores = []
    for ep in calibration_episodes(field_data):
        pred = SIA_psi.predict(ep)
        cal_scores.append(conformity_score(pred, ep.realized_delta_I))
    conformal = SplitConformal(sorted(cal_scores), alpha=alpha)
    drift_detector = ChangePointDetector().fit(calibration_episodes(field_data))

    # 5. 硬约束 + 治理 policy-as-code（独立于模型）
    hard_rules = compile_regulations(regulations)      # ISO/TS 15066, 13482, privacy, labor
    theta_gov = governance_board.finalize(
        B_t=..., delta_soc=..., eps_fair=..., tau_unc=..., tau_conf=...,
        r_shield=..., gamma=...,
    )
    SIG = SocialImpactGovernor(hard_rules=hard_rules, params=theta_gov)
    SIG.sign_and_freeze()                              # 哈希存证，隔离存储

    # 6. 参与式治理与 SIA 基线
    stakeholder_register = governance_board.stakeholder_register(K, D)
    sia_baseline = run_lifecycle_sia(field_data, stakeholder_register, SIG)
    dpia = privacy_impact_assessment(field_data, ledger_policy)

    # 7. 异步解释/对话/询问策略
    explainer = train_explainer_async(field_data, U_phi)
    pi_ask = train_ask_policy(field_data, SIG, min_disturbance=True)
    dialogue_policy = load_prev_dialogue(prev_models)

    # 8. 联合微调：只更新 φ, ψ, explainer；SIG 冻结
    for epoch in range(epochs):
        for batch in curriculum_joint_batches(field_data):
            q = U_phi.impact_sketch(batch.obs, batch.lang, batch.embodiment)
            a_raw = U_phi.act(batch.obs, batch.lang, batch.embodiment)
            loss = (
                task_loss(U_phi, batch)
                + prop_loss(prev_models, batch)
                + lambda_sketch * quantile_loss(q, batch.delta_I_audit)
                + lambda_sia * pinball_loss(SIA_psi, batch.delta_I_obs)
                + lambda_fair * relu(fair_gap(batch) - eps_fair)
                + lambda_cal * coverage_penalty(conformal, batch)
                + lambda_explain * explain_loss(explainer, batch)
                + lambda_ask * ask_policy_loss(pi_ask, batch)
            )
            loss.backward(); opt_all.step()
            assert SIG.check_untouched(), "governance params mutated!"

    # 9. 红队与压力测试
    red_team_report = red_team(
        U_phi, SIG, attacks=["reward_hacking", "shield_bypass",
                             "strategic_sia_poisoning", "privacy_leak",
                             "distribution_shift", "dialogue_manipulation"],
    )
    return dict(
        U_phi=U_phi, SIA_psi=SIA_psi, conformal=conformal,
        drift_detector=drift_detector, SIG=SIG, pi_ask=pi_ask,
        explainer=explainer, dialogue_policy=dialogue_policy,
        ledger=HashChainedLedger(policy=dpia.policy),
        reports=dict(sia=sia_baseline, dpia=dpia, red_team=red_team_report),
    )
```

### 0.9 在线执行伪代码

```python
def unibot_gait_sig_step(obs, state, mission):
    # ---------- 慢回路 (5-20 Hz) ----------
    tokens = state.tokenizer(obs.vis, obs.prop, obs.ctx, mission, obs.embodiment)
    z = state.U_phi.encode(tokens)
    a_raw = state.U_phi.decode_action(z, mission)     # action chunk H=16
    q = state.U_phi.impact_sketch(z)

    # 社会影响预测 + 风险上界
    impact_q = state.SIA_psi.predict(state.I_prev, q, a_raw, obs.ctx)
    U_soc = state.conformal.upper_bound(impact_q, state.calib_buffer)
    L_soc = state.conformal.lower_bound(impact_q, state.calib_buffer)
    fair_pred = predict_fair_gap(state.I_prev, impact_q)

    # 护盾审查（外置，不可绕过）
    mode, safe_chunk, ask_target = state.SIG.review(
        a_raw=a_raw, q=q, I=state.I_prev, B=state.B_budget,
        U_soc=U_soc, L_soc=L_soc, fair=fair_pred,
        drift=state.drift_detector.score(obs),
        hard_rules=state.hard_rules,
    )

    if mode == "ask":
        k_star = ask_target or state.pi_ask.select(state.I_prev, impact_q, state.K)
        response = state.human_interface.ask(k_star, state.pi_ask.question(q))
        if response.consent:
            state.apply_consent(response, B=state.B_budget, I=state.I_prev)
            mode = "allow"                       # 重新走预算与硬约束
        else:
            mode = "defer"
    if mode == "defer":
        state.defer_timer += 1
        if state.defer_timer > state.tau_defer:
            mode = "abort"
    if mode == "abort":
        state.enter_safe_stop()
        state.log_event("abort", z_hash=hash(z))
        return state.safe_stop_action()

    # 异步解释（绝不阻塞控制环）
    state.explainer.submit_async(
        prompt=state.explain_prompt(q, state.SIG.last_reason, mission)
    )

    # ---------- 快回路 (500-1000 Hz) ----------
    if mode in ("allow", "clip"):
        state.push_action_chunk(safe_chunk, shield_params=state.SIG.projection_params)
    # 以下由实时控制器每 tick 调用 execute_fast_tick()

    # 监控与账本（异步批量）
    state.audit_queue.put(dict(
        I_prev=state.I_prev, q=q, a=a_raw, U=U_soc, L=L_soc,
        mode=mode, gov_hash=state.SIG.hash,
    ))
    return state.safe_stop_action() if mode == "abort" else None


def execute_fast_tick(state, x, t):
    # 每个控制周期强制投影；无可行解即安全停
    a_raw = state.pop_interpolated_action(x, t)
    a_safe = project_to_hard_and_budget(a_raw, state.hard_rules, state.B_budget)
    if state.projection_distance(a_raw, a_safe) > state.SIG.r_shield:
        state.defer_request.set()
        return state.safe_stop_action()
    tau = solve_mcl_qp(x, state.mpc_sol, state.SIG.impedance(),
                       state.shell_bounds)
    tau_safe = project_to_actuator_shell(tau)
    # 执行后测量 + 风险监控（不修改 θ_gov）
    measured = measure_impact_and_energy(state, tau_safe)
    state.I_prev = state.SIA_psi.update_online(state.I_prev, measured)
    state.calib_buffer.push(measured)
    state.audit_queue.put(dict(tick=t, a_safe=a_safe, measured=measured))
    return tau_safe
```

### 0.10 实验设计

**技术实验**：

| 实验 | 说明 | 关键指标 |
|---|---|---|
| E1 统一 backbone 跨本体迁移 | 3 种形态（轮式双臂 / 人形 / 移动机械臂）共享 $U_φ$ | 零样本迁移成功率、负迁移率、参数量 vs 分模块 |
| E2 护盾安全-任务权衡 | 开/关 SIG、不同 $B_t, r^{shield}$ | 硬约束违背率、任务完成率、干预率 |
| E3 SIA 校准与覆盖 | 分位数代理 + conformal 在站点/人群间 | coverage、pinball loss、worst-group 误差 |
| E4 因果识别与抗污染 | 注入战略行为/分布漂移 | 影响估计偏差、漂移检出延迟 |
| E5 参与式询问效率 | 最小打扰约束下 π_ask | 询问次数/任务、同意率、决策延迟、打扰评分 |
| E6 复杂度与延迟 | 与 BP 五模态闭环对比 | 快回路最大延迟、慢回路 p99、12+ 维 vs 7 旋钮消融 |
| E7 隐性有害策略探测 | 红队 + 表示探针 | 绕过成功率、探针召回、护盾外伤害 |
| E8 隐私-可追责权衡 | 不同 DP 预算/保留策略 | 归因精度、重识别风险、审计可用性 |

**社会技术/现场实验**：
- 3 类场景：办公室共享空间、医院病区、仓储/物流；
- 4–8 周纵向部署 + 参与式设计工作坊（部署前/中/后）；
- 参与者包括操作员/一线工人、旁观者、脆弱群体代表、管理者、残障/无障碍倡导者；
- 指标：信任度与合法性（Likert）、感知自主性/去技能化、任务完成与效率、隐私事件数、最差群组体验差异、申诉响应时长、伦理违规、能耗/碳排；
- 方法：混合方法（定量日志 + 半结构化访谈 + 焦点小组）、预注册、IRB 伦理审查、SIA 基线-监测对照；
- 公平性审计：按语言/口音/身体条件/年龄/工位分组报告性能与事件差异；
- 红队与第三方审计：模拟奖励黑客、隐私探测、护盾绕过、对话操纵；审计报告公开摘要；
- 生命周期复核：部署 3/6/12 月重做 SIA baseline，分布漂移或重大事件触发重审。

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 社会影响代理误差 | 代理低估长期/罕见影响 | 分位数 + conformal + 数字孪生 + 分组审计 | 分布外/结构不确定性仍存在 |
| 权重与预算被俘获 | 研发方/雇主单方面定义社会影响 | 参与式治理、外部委员会、异议记录、可申诉 | 政治/经济权力不对称仍可能俘获 |
| Social-impact washing | 用指标与报告粉饰实质伤害 | 第三方审计、grievance、指标公开、现场对照 | 长期累积伤害难短期测量 |
| 护盾被绕过/实现故障 | 模型/运行时绕过 SIG | policy-as-code 签名、隔离进程、心跳与 watchdog、红队 | 零日攻击与供应链风险 |
| 隐性有害策略 | 模型学到护盾不可见的有害捷径 | 表示探针、OOD 检测、数据审计、持续红队 | 黑盒内隐策略难以完全枚举 |
| 隐私 vs 可追责 | 账本越详细越可追责但越侵犯隐私 | DP、最小化采集、端侧处理、访问分级 | 差分隐私强度与归因精度张力 |
| 参与负担 | 频繁询问造成打扰与效率下降 | 最小打扰 π_ask、分级询问、默认保守 | 弱势群体仍可能被代表或边缘化 |
| 能耗与碳反噬 | 统一大模型 + 频繁保守计算推高能耗 | 边缘小模型、异步解释、能耗预算维度 | 规模化部署的 Jevons 反噬 |
| 跨本体安全迁移 | 统一策略在未见形态上失配 | 本体令牌、分形态安全壳、迁移前验证 | 新形态的硬约束自动映射仍不可靠 |
| 法规滞后/碎片化 | 不同地区隐私/劳动法冲突 | 法规映射、可配置治理、合规审计 | 跨境部署与法规变化仍可能失效 |

**当前方案最大风险**：社会影响的指标、权重与预算若缺乏受影响者的实质参与和申诉权，护盾会把规范性冲突技术化为校准误差，产生 **social-impact washing**；同时统一基础模型可能学到只作用于护盾外的隐性有害策略，形成「护盾内合规、护盾外伤害」，且在现有评测与短期现场研究中难以被及时发现。
<!-- ARTIFACT:END -->

**本轮总结**：本轮在 GAIT-LOOP-ROL-ETHOS 基础上，通过引入本体感知实现机械状态实时反馈、并发推理实现四维软协同协调、Gazebo仿真增强实现域随机化对抗训练，显著提升了真实世界中的合规性、泛化鲁棒性与迁移效率，但三层新增与原有层叠加仍需在保守度与活性间寻找临界平衡。
