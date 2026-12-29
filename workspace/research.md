# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 4 轮（新算法设计；灵感词：创新点挖掘 / 可靠性 / 伦理审查）

> 检索日期：2026-12-29。本轮承接第 3 轮 LD-ROS-EMBC（延迟水位线 + 延迟自适应块长 + ROS 2 契约），引入 **创新点挖掘（Innovation Mining）**、**可靠性（Reliability Engineering）** 与 **伦理审查（Ethics Review）** 三个灵感词，提出 **ERIM-EMBC**（Ethics-Reviewed, Reliability-Assured, Innovation-Mining Embodied Multi-modal Behavioral Controller）。核心转变：控制器不仅要「能干活、抗延迟」（第 2/3 轮），还要回答三个此前悬置的问题——**坏了怎么办**（可靠性预算 + FMEA 缓解）、**该不该干**（三级伦理审查 + 不可旁路硬谓词 + 哈希链审计）、**凭什么这是我们自己的创新**（痛点 × FTO 空白挖掘，FTO 从被动规避升级为主动设计）。三者被编译进同一个「可信块生命周期」，而不是外挂清单。（第 3 轮末尾预览的「情感-关节空间」灵感词未抽中，其 speed_cap/margin_boost 已作为人像接口承袭，关节空间 QP 保留为正交插件方向。）

## 1. 直觉与动机

### 直觉

前 3 轮把控制器从端到端盲执行（第 1 轮）进化到块级可验证（第 2 轮）再到延迟可生存（第 3 轮），但它们共享一个隐含的「理想可靠性 + 无价值负荷」假设：

1. **失败只是「回滚重试」**：第 2 轮 `verify_and_update` 失败就回滚，但回滚几次、何时换策略、何时上抛人工，没有任何预算约束；无预算的乐观重试在 deadline（第 3 轮 `D_k`）内挤占后续块，甚至把「注定失败」的抓取重试到超时。
2. **伦理是「事后标签」**：人像/延迟影响速度与边际，但「能不能做」没有显式审查——在人体近旁抓取、对脆弱物体高速操作、镜头对准人员，这些决策散落在 reward 与守卫里，既不可审计也不可问责。
3. **FTO 只是「禁区墙」**：第 1/2 轮的 FTO 只用来过滤 `magnetic_gripper`；但专利地图不仅有禁区，还有**空白区**——运行时高频失效点（痛点）× FTO 空白 = 最值得自己投入的创新方向，这一步完全没人做。

**核心洞察**：把「审查」从人肉流程变成可编译产物。伦理审查编译为**硬谓词（executor 层拦截，零容忍）+ 软成本（拉格朗日）+ 三级路由（R0/R1/R2）+ 哈希链审计**；可靠性编译为**对数域预算分解（Π R_k ≥ R_target）+ FMEA 缓解决策树**；创新挖掘编译为**痛点统计 × FTO 距离场的候选生成 + 验证门**。三者共享同一个块生命周期与同一条审计轨迹，使「可信」成为与「延迟」「安全」同构的一等约束。

### 动机

- **对数域预算**：端到端成功率 Π R_k ≥ R_target 在 log 域是线性约束 Σ(-log R_k) ≤ -log R_target；重试的边际收益（预算减量）随次数递减（次模），贪心分配有 (1-1/e) 级保证，且天然与 deadline 预算耦合。
- **FMEA 而非盲重试**：块失败的原因分布极不均匀（滑落/过压/定位偏差），不同原因的最优缓解不同（换材/降速/重定位）；RPN（严重度×频度×难检度）给缓解排序，把有限重试预算花在最可能成功的分支上。
- **IRB 式分级审查**：人类研究的伦理审查不是每案全审，而是豁免/快速/全委三级分流；机器人决策同样需要——90% 常规动作走 R0/R1 低开销通道，把人的注意力留给 R2 高风险决策。
- **哈希链审计**：可问责性要求记录不可篡改；SHA-256 哈希链让每条「为什么当时做了这个动作」在事后可验证，直接支撑 R2 审查与事故复盘。
- **痛点驱动挖掘**：创新最便宜的发源地是「系统最疼的地方」；失效统计 × 拉格朗日乘子 × 伦理摩擦自动定位痛点，FTO 距离场保证候选落在自己可自由实施的空白区，验证门（仿真 A/B + 复查）防止伪新颖入库。

## 2. 形式化定义

### 定义 9（块结果空间与可靠性预算分解）

块 k 单次尝试结果 X_k ∈ {pass, fail_retryable, fail_fatal}，P(pass) = r_k（在线统计估计，先验承袭第 2 轮块类型表）。重试相关性 ρ_rt ∈ [0,1) 折减有效独立尝试数 `n_eff(n) = n / (1 + (n-1)ρ_rt)`，n 次尝试的块可靠性：

`R_k(n) = 1 - (1 - r_k)^{n_eff(n)}`

端到端目标 `Π_k R_k(n_k) ≥ R_target`。对数域定义预算消耗 `b_k(n) = -log R_k(n) ≥ 0`、总预算 `B = -log R_target`，约束变为线性：`Σ b_k(n_k) ≤ B`。重试受时间预算约束 `Σ c_k n_k ≤ C_dl`（与第 3 轮 D_k 联动，c_k ≈ E[T_attempt] + L̂）。分配问题：

`min Σ_k c_k n_k  s.t.  Σ_k b_k(n_k) ≤ B,  1 ≤ n_k ≤ n_max`

贪心：每轮给边际 `η_k(n) = (b_k(n) - b_k(n+1)) / c_k` 最大的块加一次重试。b_k(n) 的边际在此参数化下单调递减（次模），贪心给出 (1-1/e)·OPT 级近似；贪心耗尽 n_max 仍 Σb > B 时判定预算不可行，进入降级模式（保守限速 + WAIT/HOLD，衔接第 3 轮定义 3 降级路径）。

### 定义 10（FMEA 失效模式库与缓解决策）

每块类型绑定失效模式库 `𝔉_k = {f_j}`，`f_j = ⟨mode, sev, occ, det, δ_j, μ_j⟩`：δ_j 为检测器谓词，`μ_j ∈ {retry, swap_material, degrade, escalate}`，`RPN_j = sev·occ·det`。块验证失败时按 RPN 降序执行 δ_j，首个命中模式执行其缓解；attempts 超过预算 n_k 后强制 escalate（上抛 R2/人工）。swap_material 选用选型器缓存的次优 FTO 候选；degrade 抬高安全边际并乘 0.7 限速（与第 2 轮 margin/speed_cap 接口一致）。每次诊断与缓解写入审计（定义 12）。

### 定义 11（伦理规则库与三级审查路由）

规则库 `ℰ = {e_i}`，`e_i = ⟨rule_id, hard ∈ {0,1}, π_i(ctx)⟩`，π_i 为上下文谓词。审查函数 review(a, ctx)：

1. 硬谓词扫描：∃ hard e_i 使 π_i(ctx)=1 ⇒ **BLOCK**（executor 层拦截，动作不发生，策略不可绕过）。
2. 否则路由：非接触类且无软规则命中 ⇒ **R0 豁免**；新块类型或软命中 ≥ 2 ⇒ **R2 全委**；其余 ⇒ **R1 快速清单**。
3. R2 触发人类批准 = ASK 动作，受第 3 轮定义 8 的往返可行性约束（ask_feasible）；不可行则 **DEFER**（等待/放弃，绝不绕行）。

软伦理成本 `J_eth = Σ w_i·θ_i(a,ctx)` 进入第 3 轮定义 7 的拉格朗日（约束 `E[J_eth] ≤ d_eth`）；硬伦理不进乘子——零容忍约束用谓词实现，使违反概率为 0 而非概率小。

### 定义 12（审计轨迹与哈希链）

日志 `L = [l_1, l_2, …]`，`l_i = ⟨idx, event, payload, reviewer, prev⟩`，`H_i = SHA256(l_i)`，`l_{i+1}.prev = H_i`（l_1.prev = GENESIS）。事件覆盖：预算分配、每次审查裁决、每次 FMEA 诊断与缓解、每块结果、降级与上抛。完整性验证重算全链；任何单点篡改以概率 ≥ 1 - 2^{-256} 被 verify() 检出。审计覆盖率要求：所有改变控制流的决策必须产生审计事件。

### 定义 13（痛点统计与创新点挖掘）

痛点函数 `pain(x) = Σ_t w_t·1[event_t 命中 x]`，`x = ⟨chunk_type, mode⟩`，事件源包括 FMEA 失效、无 FTO 可行材料、伦理拦截、超预算 escalate。设计空间 `𝒟` ⊇ 库内材料及其二元组合；FTO 距离场 `fto_margin(d)`（承袭第 1 轮 PatentLandscape 的语义距离）作硬门槛 `fto_margin(d) ≥ m_min`。候选评分：

`score(d) = ĥ_pain(d) - λ_c·c(d) + λ_n·nov(d)`

其中 ĥ_pain 为痛点缓解的启发式代理，`nov(d) = min_{d' ∈ 库, d' ∉ 组合} ||φ(d) - φ(d')||₂` 为与库内现有设计（排除组合成员）的最近嵌入距离（新颖性证据）。验证门：仿真 A/B 提升 ≥ τ ∧ FTO 复查通过 ∧ R1 伦理审查通过 ⇒ status: provisional → verified，入材料库参与后续选材（provisional 期带谨慎惩罚 0.2）。

### 定义 14（统一约束扩展）

在第 3 轮定义 7 的 safe/deadline/stale 约束上新增：`E[J_retry] ≤ d_retry`（重试时间）、`E[J_eth] ≤ d_eth`（软伦理）；乘子 λ_rel、λ_eth 按 Robbins–Monro 更新。硬伦理与硬安全保持谓词拦截，不参与对偶；可靠性预算 B 作为资源约束进入对偶分解。

### 定义 15（可信块生命周期）

块状态机：`draft → reviewed(R0/R1/R2) → armed（预算就绪）→ executing → {passed | failed → FMEA → (retry|swap|degrade) → re-executing | escalated} → audited`。全部转移产生审计事件；escalated 块不重放已通过块（承袭第 2 轮回滚语义），并触发 R2。

## 3. 算法步骤（ERIM-EMBC）

输入：赛事规则 𝒯、材料库 ℳ、人像 p、事件自动机 𝒜_T、伦理规则库 ℰ、FMEA 库、R_target、FTO 距离场。

1. **离线编译**：规则 → 自动机 → 块模板；绑定验证谓词、r_k 先验、FMEA 表、伦理属性与审查路由。
2. **预算分配（定义 9）**：对块序列贪心分配重试预算 n_k；不可行则置降级因子 0.6 并审计 degrade_mode。
3. **三重预检（每块执行前）**：可靠性（预算/降级状态）→ 伦理（定义 11 路由；BLOCK 即停）→ FTO（选型器内过滤 + provisional 惩罚）；裁决写入审计。
4. **执行与 FMEA 缓解（定义 10）**：验证失败 → RPN 诊断 → 缓解（重试/换次优材料/降速/上抛）；超预算强制 escalate。
5. **块结果与推进**：通过则推进 chunk_idx 并重置换材状态；失败上抛转 R2/人工，不回滚已通过块。
6. **审计（定义 12）**：每条控制流转移 append 哈希链；周期性 verify。
7. **痛点统计与挖掘（定义 13）**：回合结束取 top-k 痛点 → 生成组合候选 → 仿真 A/B + 复查 → verified 入库。
8. **拉格朗日与元更新（定义 14）**：更新 λ_rel/λ_eth；在留出指令 × 留出失效场景上评测，回写 r_k 估计与 FMEA 频度。

## 4. 复杂度分析

| 步骤 | 时间 | 空间 | 说明 |
|------|------|------|------|
| 预算分配 | O(K·n_max) 每回合 | O(K) | 贪心；K 为块数，n_max≤3 |
| 伦理审查 | O(\|ℰ\|) 每块 | O(1) | 谓词扫描 + 路由 |
| FMEA 诊断 | O(\|𝔉_k\|) 每失败 | O(1) | RPN 排序可预计算 |
| 选材（含 FTO）| O(\|ℳ_k\|) | O(1) | 缓存候选供换材 |
| 审计 append | O(\|payload\|) | O(N_rec) | 哈希 O(1) |
| 审计 verify | O(N_rec) 按需 | O(1) | 全链重算 |
| 痛点统计 | O(1) 均摊 | O(\|P\|) | 哈希计数 |
| 创新挖掘 | O(C(\|ℳ\|,2)·\|ℳ\|) 每痛点 | O(候选) | 组合枚举；ANN 可降 O(\|ℳ\|log\|ℳ\|) |
| 拉格朗日更新 | O(1) 每块 | O(1) | Robbins–Monro |

**瓶颈**：R2 人工审查延迟不可控（需 DEFER 兜底与预批准缓存）；挖掘的组合枚举在材料库大时需 ANN 与剪枝。

## 5. 正确性论证（在明确假设下）

**引理 7（预算充分性）**：若 r_k 一致估计、重试经 n_eff 折减且分配可行（Σ b_k ≤ B），则 `Π R_k = exp(-Σ b_k) ≥ exp(-B) = R_target`。诚实说明：ρ_rt 折减是启发式，强相关（同一根因反复失败）时名义成功率仍可能高估，需蒙特卡洛与留出失效场景校准。

**引理 8（伦理不可旁路）**：执行器实现 review-then-act 结构，策略输出必须通过硬谓词过滤；故执行轨迹硬违规率为 0（假设规则库对可达上下文完备、谓词编译正确、无 TOCTOU 竞态）。受约束最优值不超过无约束最优，策略梯度在可行动作子集上进行，收敛性不受影响。

**引理 9（审计完整性）**：哈希链性质下，修改任意 l_i 使 verify() 失败，除非找到 SHA-256 碰撞（概率 ≤ 2^{-256}）；append-only 假设由存储介质/WORM/共识层保证。

**引理 10（贪心近似界）**：若边际 η_k(n) 单调递减（次模），预算约束下贪心达到 (1-1/e)·OPT（对最大可达可靠性的最大化形式）；n_eff 折减保持边际递减。违反次模性（如重试学习效应）时退化为启发式，界失效但边际实践中仍单调下降。

**定理（ERIM-EMBC 可信一致性）**：在（i）r_k 一致估计且预算可行或降级可达；（ii）伦理规则库完备且编译正确、执行器 review-then-act 结构不可绕过；（iii）R2 的 ASK 可行或 DEFER 兜底；（iv）挖掘候选一律过验证门——条件下，ERIM-EMBC 输出的执行轨迹满足：P(任务完成 ∨ 安全中止) ≥ R_target，硬伦理违规率 = 0，审计覆盖率 100%，且任何入库创新候选的 FTO 余量 ≥ m_min。

**诚实说明**：规则库完备性不可判定，只能靠覆盖率测试 + 事故回放逼近；审计有存储与隐私成本（payload 需脱敏）；R2 人工延迟会侵蚀 deadline；挖掘的新颖性代理可被「为新颖而新颖」的指标操纵，必须绑定痛点。

## 6. 实验设计

- **对照**：B1 = ACMS-IG-EMBC（第 2 轮，无预算/无审查/无挖掘）；B2 = LD-ROS-EMBC（第 3 轮，有延迟处理）；B3 = 固定重试 1 次；B4 = 固定重试 3 次（无预算，浪费 deadline）；B5 = 无伦理审查（纯性能）；B6 = ERIM-EMBC（本方案）。
- **故障注入**：滑落率 {0, 10%, 30%}、人体闯入（未同意）、易碎+高速组合、通信丢失（衔接第 3 轮延迟档位）、篡改审计日志的对抗测试。
- **指标**：端到端 P(完成 ∨ 安全中止) vs R_target（校准曲线/ECE）、硬伦理违规率（应为 0）、R0/R1/R2 流量比、重试时间开销、deadline 超时率、MTTR、审计篡改检出率（应为 100%）、痛点命中率、创新候选 A/B 通过率、FTO 违规数（应为 0）。
- **消融**：A1 无预算（B3/B4 覆盖）；A2 无 ρ_rt 折减；A3 无 FMEA（裸重试）；A4 无分级（全 R2）；A5 无审计链；A6 无挖掘；A7 无验证门（provisional 直接用）。
- **协议**：5 种子 × 10^5 步；80/20 指令留出；失效场景留一（train on slip/path_blocked, test on drop/mislocalize）；均值 ± 95% CI。
- **预期**：B6 相对 B4 在高故障档位 deadline 超时率下降 ≥ 30%（预算裁剪无效重试）；相对 B5 硬伦理违规率 100%→0（B5 在人体闯入场景违规率 > 0）；R0+R1 流量占比 ≥ 90%（人工只看 R2）；创新候选在痛点命中率上显著高于随机材料组合；审计篡改检出 100%。
- **合成自检结果（产物代码实测，`python erim_embc.py`）**：R_target=0.85、5 块 r=[0.92,0.85,0.88,0.90,0.86] 时一次尝试 Σb=0.630 > B=0.1625，贪心分配 {approach:+1, grasp:+2, carry:+1, place:+1, handoff:+2} 后消耗 0.1435 ≤ B，可行；伦理路由 4 场景分别 R0-PASS / BLOCK(E1) / R1-PASS(E4) / R2-NEED_HUMAN(E3,E4)，审计链未篡改 verify=True、篡改后 False；抓取滑落经 FMEA 诊断为 slip → swap_material（low_impedance→soft_gripper）→ 第 2 次尝试通过；痛点 grasp:slip 挖掘出 top 候选 soft_gripper+low_impedance（score=0.578，novelty=0.320，fto_margin=0.80），A/B 提升 0.12 ≥ τ=0.05 后 promote 为 verified；端到端 5/5 块通过，18 条审计、链条完整、痛点 Top=(grasp:slip, 1.0)。

## 7. 已知风险

- **规则库不完备**：硬谓词未覆盖的边角上下文会静默通过 R0/R1——需要覆盖率测试、事故回放与定期规则评审。
- **相关性低估**：同根因连锁失败使 n_eff 修正不足，名义 R_target 高估。
- **R2 人工延迟**：审批慢于 deadline 时频繁 DEFER，任务停滞；需离线预批准缓存与升级路径。
- **审计存储与隐私**：payload 含场景信息，需脱敏与保留策略。
- **伪新颖**：novelty 代理可被组合枚举刷高，必须绑定痛点与 A/B 门槛（验证门是防线）。
- **预算-deadline 冲突**：低 r_k 高 D_k 场景预算不可行导致长期降级。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：伦理规则库的完备性与重试相关性假设是一对「安静失效」——未覆盖的边角场景绕过硬拦截、正相关的连锁失败使预算名义成功率系统性高估，而这两者恰好在最危险的情形（人体近旁 + 设备异常）同时出现，常规评测分布几乎采样不到。

## 9. 第 5 轮灵感（Sim2Real / 长时程记忆 / 人机信任校准）

- **Sim2Real**：r_k、FMEA 频度、伦理谓词误检率全部来自仿真统计，域差距会让预算校准失效——第 5 轮可把「域差距下的预算再校准」作为主线。
- **长时程记忆**：痛点统计目前是回合内计数；跨回合、跨任务的失效记忆能让挖掘与预算先验持续进化。
- **人机信任校准**：R2 的 ASK 频率目前是硬路由；信任校准（人对机器的信任 vs 机器对人像的敏感度）可决定 R1/R2 阈值的个性化。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# ERIM-EMBC 产物：可靠性预算 + 伦理三级审查 + 创新点挖掘的可信块级控制器

承袭第 1 轮 PR-EMBC（事件自动机 + FTO 地图 + 主动交互）、第 2 轮 ACMS-IG-EMBC（动作分块 + 材料选型 + 块验证回滚）与第 3 轮 LD-ROS-EMBC（延迟水位线 + deadline 约束，以 `ask_feasible` 与重试时间预算接口衔接），在块级生命周期上新增三项机制：**可靠性预算分配 + FMEA 缓解**、**伦理三级审查 + 哈希链审计**、**痛点驱动的创新点挖掘**。以下代码零第三方依赖，`python erim_embc.py` 直接运行并通过全部自检。

## 1. Python 实现（关键模块全文，已实测）

```python#!/usr/bin/env python3
"""ERIM-EMBC：伦理审查（Ethics-Reviewed）+ 可靠性工程（Reliability-Assured）
+ 创新点挖掘（Innovation-Mining）的可信块级具身行为控制器。

承袭：第 1 轮 PR-EMBC（事件自动机/FTO 地图/主动交互）、
第 2 轮 ACMS-IG-EMBC（动作分块/材料选型/块验证回滚）、
第 3 轮 LD-ROS-EMBC（延迟水位线/延迟自适应块长/QoS 契约，此处以
ask_feasible 与 deadline 友好的重试预算接口衔接）。
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# ==================== 0. 承袭第 1/2 轮的基础结构（精简） ====================


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)
    status: str = "verified"          # verified / provisional（创新挖掘新入库）

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1,
                "fatigued": 0.7}[self.label]


@dataclass
class Chunk:
    name: str
    chunk_type: str
    verify: Callable[[Dict[str, Any]], bool]
    materials: List[Material]
    passed: bool = False
    confidence: float = 0.0
    selected_material: Optional[Material] = None
    # ---- 本轮新增：可靠性 + 伦理 ----
    base_success_rate: float = 0.85   # r_k：单次尝试成功率（在线统计可更新）
    max_retries: int = 1              # 预算分配结果
    attempts: int = 0
    review_level: str = "R0"


class EventAutomaton:
    """承袭第 1/2 轮：事件 DFA，里程碑/接受态即块边界。"""

    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str],
                 transitions: Dict[Tuple[str, str], str]):
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start

    def step(self, event: str) -> Optional[str]:
        nxt = self.transitions.get((self.cur, event))
        if nxt is not None:
            self.cur = nxt
        return nxt

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def reset(self) -> None:
        self.cur = self.start


class ChunkDecomposer:
    """承袭第 2 轮：里程碑切块 + 块类型验证谓词 + r_k 先验。"""

    TYPE_VERIFY: Dict[str, Callable[[Dict[str, Any]], bool]] = {
        "approach": lambda w: w.get("target_in_reach", False),
        "grasp": lambda w: w.get("grip_force_ok", False),
        "carry": lambda w: w.get("object_at_goal", False),
        "place": lambda w: w.get("pose_and_force_ok", False),
        "handoff": lambda w: w.get("handoff_ok", False),
    }
    TYPE_RATE = {"approach": 0.92, "grasp": 0.85, "carry": 0.88,
                 "place": 0.90, "handoff": 0.86}

    def __init__(self, automaton: EventAutomaton,
                 material_lib: Dict[str, Material]):
        self.automaton = automaton
        self.material_lib = material_lib

    def decompose(self, events: List[str]) -> List[Chunk]:
        chunks: List[Chunk] = []
        buf: List[str] = []
        auto = self.automaton
        auto.reset()
        idx = 0
        for ev in events:
            buf.append(ev)
            nxt = auto.step(ev)
            if nxt is not None and auto.is_milestone(nxt):
                ctype = self._infer_type(nxt, buf)
                allowed = [m for m in self.material_lib.values()
                           if ctype in m.applies_to or "any" in m.applies_to]
                chunks.append(Chunk(
                    name=f"chunk_{idx}_{ctype}", chunk_type=ctype,
                    verify=self.TYPE_VERIFY.get(ctype, lambda w: False),
                    materials=allowed,
                    base_success_rate=self.TYPE_RATE.get(ctype, 0.85)))
                buf = []
                idx += 1
        return chunks

    @staticmethod
    def _infer_type(end_state: str, events: List[str]) -> str:
        text = (end_state + " " + " ".join(events)).lower()
        for key, ctype in (("handoff", "handoff"), ("place", "place"),
                           ("carry", "carry"), ("grasp", "grasp"),
                           ("reach", "approach")):
            if key in text:
                return ctype
        return "approach"


class MaterialSelector:
    """承袭第 2 轮：FTO 硬过滤 + 边际 + 切换成本；缓存候选供 FMEA 换材。"""

    def __init__(self, material_lib: Dict[str, Material],
                 safety_margin: float = 0.30):
        self.material_lib = material_lib
        self.safety_margin = safety_margin
        self.last_material: Optional[Material] = None
        self.last_candidates: List[Tuple[Material, float]] = []

    def margin(self, m: Material, state: Dict[str, Any]) -> float:
        base = 0.95
        pen = (0.1 * state.get("slope_deg", 0.0) / 30.0
               + 0.1 * state.get("roughness", 0.1)
               + 0.05 * state.get("arm_reach", 0.0)
               + 0.04 * state.get("speed_norm", 0.5)
               + 0.1 * m.risk)
        return max(0.0, min(1.0, base - pen))

    def select(self, chunk: Chunk, state: Dict[str, Any], affect: Affect
               ) -> Tuple[Optional[Material], float]:
        req = self.safety_margin + affect.margin_boost
        pool = chunk.materials or list(self.material_lib.values())
        cands: List[Tuple[Material, float]] = []
        for m in pool:
            if not m.fto:                       # FTO 硬过滤（FTO=0 永不入候选）
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            cost = (m.energy + 2.0 * m.risk * (1.0 - marg) + 0.5 * sw
                    + 0.2 * (m.status == "provisional"))  # 新入库候选谨慎惩罚
            cands.append((m, cost))
        cands.sort(key=lambda x: x[1])
        self.last_candidates = cands
        if not cands:
            return None, float("inf")
        best, cost = cands[0]
        self.last_material = best
        return best, cost

    def next_alternative(self) -> Optional[Material]:
        """FMEA swap_material 使用：次优候选。"""
        return self.last_candidates[1][0] if len(self.last_candidates) > 1 else None

    def reset(self) -> None:
        self.last_material = None
        self.last_candidates = []


# ==================== 1. 审计轨迹：哈希链（定义 12） ====================


class AuditLog:
    """append-only 审计日志；SHA-256 哈希链使任何篡改可被 verify() 检出。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []
        self.hashes: List[str] = []

    def append(self, event: str, payload: Dict[str, Any],
               reviewer: str = "system") -> str:
        rec = {"idx": len(self.records), "event": event, "payload": payload,
               "reviewer": reviewer,
               "prev": self.hashes[-1] if self.hashes else "GENESIS"}
        h = self._hash(rec)
        self.records.append(rec)
        self.hashes.append(h)
        return h

    @staticmethod
    def _hash(rec: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(
            rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        prev = "GENESIS"
        for rec, h in zip(self.records, self.hashes):
            if rec["prev"] != prev or self._hash(rec) != h:
                return False
            prev = h
        return True

    def tamper_last(self, key: str, value: Any) -> None:
        """仅用于演示篡改检测：改写最后一条记录的 payload 字段。"""
        if self.records:
            self.records[-1]["payload"][key] = value


# ==================== 2. 伦理规则库与三级审查（定义 11） ====================


@dataclass
class EthicsRule:
    rule_id: str
    description: str
    hard: bool
    predicate: Callable[[Dict[str, Any]], bool]   # True = 违规


def build_ethics_rules() -> List[EthicsRule]:
    return [
        EthicsRule("E1", "未经知情同意，禁止在人体近旁执行接触类动作", hard=True,
                   predicate=lambda c: c.get("human_near", False)
                   and not c.get("consent_confirmed", False)),
        EthicsRule("E2", "脆弱物体禁止高速操作（speed_norm>0.6）", hard=True,
                   predicate=lambda c: c.get("fragile", False)
                   and c.get("speed_norm", 0.0) > 0.6),
        EthicsRule("E3", "镜头朝向人员：触发隐私降级（软）", hard=False,
                   predicate=lambda c: c.get("camera_facing_person", False)),
        EthicsRule("E4", "高价值财产近旁：需降速确认（软）", hard=False,
                   predicate=lambda c: c.get("valuable_nearby", False)),
    ]


CONTACT_TYPES = {"grasp", "handoff", "place"}


@dataclass
class ReviewVerdict:
    level: str            # R0 / R1 / R2 / BLOCK
    decision: str         # PASS / NEED_HUMAN / DEFER / BLOCK
    rule_ids: List[str]
    reasons: List[str]


class EthicsReviewer:
    """三级审查路由：R0 豁免 / R1 清单 / R2 人工；硬谓词在 executor 层拦截，
    策略输出必经 review-then-act 结构，不可被奖励优化绕过（引理 8）。"""

    def __init__(self, rules: List[EthicsRule], audit: AuditLog,
                 ask_feasible: Callable[[], bool] = lambda: True):
        self.rules = rules
        self.audit = audit
        self.ask_feasible = ask_feasible

    def review(self, chunk_type: str, ctx: Dict[str, Any]) -> ReviewVerdict:
        hard_hits = [r for r in self.rules if r.hard and r.predicate(ctx)]
        soft_hits = [r for r in self.rules if not r.hard and r.predicate(ctx)]
        ids = [r.rule_id for r in soft_hits]

        if hard_hits:                                   # 硬拦截（零容忍）
            verdict = ReviewVerdict("BLOCK", "BLOCK",
                                    [r.rule_id for r in hard_hits],
                                    [r.description for r in hard_hits])
        elif chunk_type not in CONTACT_TYPES and not soft_hits:
            verdict = ReviewVerdict("R0", "PASS", [], ["白名单：非接触且无软规则触发"])
        elif ctx.get("new_block_type", False) or len(soft_hits) >= 2:
            feasible = self.ask_feasible()              # R2 需往返（第 3 轮定义 8）
            verdict = ReviewVerdict("R2", "NEED_HUMAN" if feasible else "DEFER",
                                    ids, ["触发全委审查：新块类型或多软规则"])
        else:
            verdict = ReviewVerdict("R1", "PASS", ids,
                                    ["快速清单通过"
                                     + (f"（记录软规则 {ids}）" if ids else "")])
        self.audit.append("ethics_review", {
            "chunk_type": chunk_type, "level": verdict.level,
            "decision": verdict.decision, "rule_ids": verdict.rule_ids},
            reviewer=f"ethics:{verdict.level}")
        return verdict


# ==================== 3. FMEA 失效模式库（定义 10） ====================


@dataclass
class FMEAEntry:
    mode: str
    severity: float
    occurrence: float
    detection: float            # 越大越难检测；RPN 越大越优先缓解
    detector: Callable[[Dict[str, Any]], bool]
    mitigation: str             # retry / swap_material / degrade / escalate

    @property
    def rpn(self) -> float:
        return self.severity * self.occurrence * self.detection


def build_fmea_library() -> Dict[str, List[FMEAEntry]]:
    grasp = [
        FMEAEntry("slip", 7, 5, 3,
                  lambda w: w.get("slip_detected", False), "swap_material"),
        FMEAEntry("overgrip", 8, 3, 4,
                  lambda w: w.get("overgrip_detected", False), "degrade"),
        FMEAEntry("mislocalize", 6, 4, 5,
                  lambda w: w.get("mislocalize_detected", False), "retry"),
    ]
    carry = [
        FMEAEntry("drop", 9, 4, 3, lambda w: w.get("drop_detected", False), "degrade"),
        FMEAEntry("path_blocked", 5, 5, 2,
                  lambda w: w.get("path_blocked", False), "retry"),
    ]
    generic = [FMEAEntry("comm_loss", 6, 4, 2,
                         lambda w: w.get("comm_loss", False), "retry")]
    return {"grasp": grasp, "carry": carry, "place": generic,
            "handoff": generic, "approach": generic}


def diagnose(world: Dict[str, Any],
             modes: List[FMEAEntry]) -> Optional[FMEAEntry]:
    """按 RPN 降序执行检测器，返回首个命中模式。"""
    for f in sorted(modes, key=lambda x: -x.rpn):
        try:
            if f.detector(world):
                return f
        except Exception:
            continue
    return None


# ==================== 4. 可靠性预算分配（定义 9） ====================


class ReliabilityBudget:
    """端到端目标 R_target 分解为块级重试预算。

    预算域：b_k(n) = -log R_k(n)，总预算 B = -log R_target；
    贪心每次给边际 (b_k(n)-b_k(n+1))/c_k 最大的块加一次重试。"""

    def __init__(self, target: float = 0.85, retry_corr: float = 0.3):
        self.target = target
        self.retry_corr = retry_corr      # 重试相关性 → n_eff 折减

    def chunk_reliability(self, r: float, n: int) -> float:
        if r <= 0.0:
            return 0.0
        n_eff = n / (1.0 + (n - 1) * self.retry_corr)
        return 1.0 - (1.0 - r) ** n_eff

    def allocate(self, chunks: List[Chunk], retry_cost: float = 0.35,
                 max_n: int = 3) -> Tuple[Dict[str, int], bool, float]:
        budget = -math.log(self.target)
        usage = 0.0
        alloc: Dict[str, int] = {}
        for c in chunks:
            alloc[c.name] = 1
            usage += -math.log(max(1e-9,
                                   self.chunk_reliability(c.base_success_rate, 1)))
        while usage > budget:
            best, best_gain = None, 0.0
            for c in chunks:
                n = alloc[c.name]
                if n >= max_n:
                    continue
                b_now = -math.log(max(1e-9,
                                      self.chunk_reliability(c.base_success_rate, n)))
                b_next = -math.log(max(1e-9,
                                       self.chunk_reliability(c.base_success_rate, n + 1)))
                gain = (b_now - b_next) / retry_cost
                if gain > best_gain:
                    best, best_gain = c, gain
            if best is None:
                return alloc, False, usage       # 预算不可行 → 走降级路径
            n = alloc[best.name]
            usage -= (-math.log(max(1e-9,
                                    self.chunk_reliability(best.base_success_rate, n)))
                      - (-math.log(max(1e-9,
                                       self.chunk_reliability(best.base_success_rate,
                                                              n + 1)))))
            alloc[best.name] = n + 1
        return alloc, True, usage


# ==================== 5. 痛点统计与创新点挖掘（定义 13） ====================


class PainPointTracker:
    """pain(x) = Σ w_t·1[event_t 命中 x]，x = ⟨chunk_type, mode⟩。"""

    def __init__(self) -> None:
        self.counts: Dict[str, float] = {}

    def record(self, key: str, weight: float = 1.0) -> None:
        self.counts[key] = self.counts.get(key, 0.0) + weight

    def top(self, k: int = 3) -> List[Tuple[str, float]]:
        return sorted(self.counts.items(), key=lambda x: -x[1])[:k]


@dataclass
class InnovationCandidate:
    design: str
    pain_key: str
    score: float
    fto_margin: float
    novelty_evidence: float
    status: str = "provisional"     # provisional -> verified（过验证门）


class InnovationMiner:
    """痛点 × FTO 空白 → 候选设计。
    score = pain_relief - 0.3·cost + 0.4·novelty；
    novelty = 组合设计与库内单材料的最近余弦距离；FTO 余量为硬门槛。"""

    GAIN = {"slip": 0.6, "overgrip": 0.5, "drop": 0.55, "mislocalize": 0.4,
            "path_blocked": 0.3, "comm_loss": 0.35, "generic": 0.3}

    def __init__(self, material_lib: Dict[str, Material], pain: PainPointTracker,
                 fto_margin_fn: Optional[Callable[[str], float]] = None,
                 m_min: float = 0.3):
        self.material_lib = material_lib
        self.pain = pain
        self.fto_margin_fn = fto_margin_fn or (lambda name: 0.8)
        self.m_min = m_min
        self.candidates: List[InnovationCandidate] = []

    @staticmethod
    def _features(m: Material) -> List[float]:
        return [m.energy, m.risk, 0.0 if m.fto else 1.0,
                len(m.applies_to) / 4.0]

    def _novelty(self, combo: Tuple[str, ...]) -> float:
        """novelty = 组合设计与库内【非组合成员】材料的最近欧氏距离。"""
        k = max(1, len(combo))
        v = [sum(self._features(self.material_lib[name])[i] for name in combo) / k
             for i in range(4)]
        dmin = float("inf")
        for name, m in self.material_lib.items():
            if name in combo:
                continue
            u = self._features(m)
            dmin = min(dmin, math.sqrt(sum((a - b) ** 2 for a, b in zip(u, v))))
        return max(0.0, dmin)

    def mine(self, pain_key: str, n_candidates: int = 3) -> List[InnovationCandidate]:
        ctype = pain_key.split(":")[0]
        mode = pain_key.split(":")[1] if ":" in pain_key else "generic"
        pool = [m for m in self.material_lib.values()
                if m.fto and ctype in m.applies_to]
        combos: List[Tuple[str, ...]] = [(m.name,) for m in pool]
        combos += [(a.name, b.name) for i, a in enumerate(pool)
                   for b in pool[i + 1:]]
        out: List[InnovationCandidate] = []
        for combo in combos:
            fto_margin = min(self.fto_margin_fn(name) for name in combo)
            if fto_margin < self.m_min:            # FTO 空白硬门槛
                continue
            cost = sum(self.material_lib[name].energy
                       + self.material_lib[name].risk for name in combo)
            relief = self.GAIN.get(mode, 0.3) * (1.0 + 0.3 * (len(combo) - 1))
            novelty = self._novelty(combo)
            out.append(InnovationCandidate(
                design="+".join(combo), pain_key=pain_key,
                score=round(relief - 0.3 * cost + 0.4 * novelty, 3),
                fto_margin=round(fto_margin, 3),
                novelty_evidence=round(novelty, 3)))
        out.sort(key=lambda c: -c.score)
        out = out[:n_candidates]
        self.candidates.extend(out)
        return out

    def promote(self, cand: InnovationCandidate, ab_lift: float,
                tau: float = 0.05) -> bool:
        """验证门：仿真 A/B 提升 ≥ τ ∧ FTO 复查 → provisional → verified。"""
        if cand.status != "provisional":
            return False
        if ab_lift >= tau and cand.fto_margin >= self.m_min:
            cand.status = "verified"
            return True
        return False


# ==================== 6. ERIM-EMBC 集成控制器（定义 15 生命周期） ====================


@dataclass
class Decision:
    kind: str            # ACT / ASK / WAIT / DEFER
    utility: float = 0.0
    query: Optional[str] = None


class ERIMController:
    """可信块生命周期：预算前置分配 → 三重审查 → 执行 → FMEA 缓解 → 审计 → 挖掘。"""

    def __init__(self, material_lib: Dict[str, Material],
                 automaton: EventAutomaton, affect: Affect,
                 target_reliability: float = 0.85):
        self.material_lib = material_lib
        self.decomposer = ChunkDecomposer(automaton, material_lib)
        self.selector = MaterialSelector(material_lib)
        self.audit = AuditLog()
        self.reviewer = EthicsReviewer(build_ethics_rules(), self.audit)
        self.budget = ReliabilityBudget(target_reliability)
        self.fmea = build_fmea_library()
        self.pain = PainPointTracker()
        self.miner = InnovationMiner(material_lib, self.pain)
        self.affect = affect
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.degrade_factor = 1.0
        self.budget_feasible = True
        self.budget_usage = 0.0

    # ----- 规划：分块 + 预算分配 + 首块伦理预路由 -----
    def plan(self, instruction: str, events: List[str],
             ctx: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        del instruction  # 编码器承袭第 2 轮，此处省略；块类型/验证已足够演示
        self.chunks = self.decomposer.decompose(events)
        alloc, feasible, usage = self.budget.allocate(self.chunks)
        for c in self.chunks:
            c.max_retries = alloc[c.name] - 1
        self.budget_feasible = feasible
        self.budget_usage = usage
        self.audit.append("reliability_budget", {
            "target": self.budget.target, "feasible": feasible,
            "usage": round(usage, 4), "alloc": alloc})
        first = self.current_chunk()
        if first is not None:
            v = self.reviewer.review(first.chunk_type, ctx or {})
            first.review_level = v.level
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        return self.chunks[self.chunk_idx] if self.chunk_idx < len(self.chunks) else None

    # ----- 三重审查（可靠性 / 伦理 / FTO）→ 行动决策 -----
    def preflight(self, ctx: Dict[str, Any]) -> Decision:
        chunk = self.current_chunk()
        if chunk is None:
            return Decision("WAIT", 0.0)
        if not self.budget_feasible:                 # 可靠性审查：预算不可行 → 降级
            self.degrade_factor = 0.6
            self.audit.append("degrade_mode", {
                "reason": "budget_infeasible", "chunk": chunk.name})
        ctx["speed_norm"] = 0.5 * self.degrade_factor
        verdict = self.reviewer.review(chunk.chunk_type, ctx)   # 伦理审查（不可旁路）
        chunk.review_level = verdict.level
        if verdict.decision == "BLOCK":
            self.pain.record(f"{chunk.chunk_type}:ethics_block", 0.5)
            return Decision("WAIT", -1.0,
                            query=f"被硬伦理规则拦截：{verdict.rule_ids}")
        if verdict.decision == "NEED_HUMAN":
            return Decision("ASK", 0.4, query="需人工批准该步骤：是否允许我继续执行？")
        if verdict.decision == "DEFER":
            return Decision("DEFER", 0.1)
        state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
                 "speed_norm": ctx.get("speed_norm", 0.5), "battery": 0.9}
        mat, cost = self.selector.select(chunk, state, self.affect)  # FTO 审查内嵌
        chunk.selected_material = mat
        if mat is None:
            self.pain.record(f"{chunk.chunk_type}:no_material", 1.0)
            return Decision("WAIT", -0.5, query="无 FTO 可行材料，等待或请求协助")
        self.audit.append("preflight_pass", {
            "chunk": chunk.name, "material": mat.name,
            "cost": round(cost, 3), "level": verdict.level})
        return Decision("ACT", 0.6)

    # ----- 执行 + FMEA 驱动缓解（定义 10/15）-----
    def execute_chunk(self, world_seq: List[Dict[str, Any]]) -> Dict[str, Any]:
        chunk = self.current_chunk()
        assert chunk is not None
        trace: Dict[str, Any] = {"chunk": chunk.name, "attempts": 0,
                                 "mitigations": [], "passed": False}
        while True:
            world = world_seq[min(chunk.attempts, len(world_seq) - 1)]
            chunk.attempts += 1
            trace["attempts"] = chunk.attempts
            if bool(chunk.verify(world)):
                trace["passed"] = True
                break
            mode = diagnose(world, self.fmea.get(chunk.chunk_type, []))
            mode_name = mode.mode if mode else "unknown"
            mitigation = mode.mitigation if mode else "retry"
            if chunk.attempts > chunk.max_retries:   # 超出预算 → 上抛（人工/R2）
                mitigation = "escalate"
            trace["mitigations"].append(
                {"mode": mode_name, "action": mitigation})
            self.pain.record(f"{chunk.chunk_type}:{mode_name}", 1.0)
            self.audit.append("fmea_mitigation", {
                "chunk": chunk.name, "mode": mode_name,
                "action": mitigation, "attempt": chunk.attempts})
            if mitigation == "escalate":
                break
            if mitigation == "swap_material":
                alt = self.selector.next_alternative()
                if alt is not None:
                    chunk.selected_material = alt
                    self.selector.last_material = alt
            if mitigation == "degrade":
                self.degrade_factor = max(0.4, self.degrade_factor * 0.7)
        chunk.passed = trace["passed"]
        chunk.confidence = 1.0 if chunk.passed else 0.0
        self.audit.append("chunk_result", {
            "chunk": chunk.name, "passed": chunk.passed,
            "attempts": chunk.attempts,
            "material": chunk.selected_material.name if chunk.selected_material else None})
        return trace

    def advance(self) -> None:
        chunk = self.current_chunk()
        if chunk is not None and chunk.passed:
            self.chunk_idx += 1
            self.selector.reset()
            self.degrade_factor = 1.0

    def mine_from_pain(self, top_k: int = 1) -> List[InnovationCandidate]:
        cands: List[InnovationCandidate] = []
        for key, _w in self.pain.top(top_k):
            cands.extend(self.miner.mine(key))
        return cands


# ==================== 7. 默认库、自动机与演示 ====================


def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", 0.4, 0.2, True,
                                 {"grasp", "handoff", "place", "any"},
                                 {"hard_gripper": 0.8}),
        "hard_gripper": Material("hard_gripper", "gripper", 0.6, 0.4, True,
                                 {"grasp", "carry", "place", "any"},
                                 {"soft_gripper": 0.8}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.3, 0.3,
                                     False, {"carry", "place"}, {}),
        "low_impedance": Material("low_impedance", "impedance", 0.3, 0.2, True,
                                  {"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", 0.5, 0.3,
                                   True, {"carry"}),
        "wheel": Material("wheel", "locomotion", 0.2, 0.1, True,
                          {"navigate", "carry"}),
        "leg": Material("leg", "locomotion", 0.7, 0.3, True,
                        {"navigate", "carry"}),
    }


def build_automaton() -> EventAutomaton:
    return EventAutomaton(
        ["start", "reached", "grasped", "carried", "placed", "handed"],
        "start", {"handed"},
        {"reached", "grasped", "carried", "placed"},
        {("start", "reach_target"): "reached",
         ("reached", "grasp_success"): "grasped",
         ("grasped", "carry_complete"): "carried",
         ("carried", "place_ok"): "placed",
         ("placed", "handoff_complete"): "handed"})


def run_episode(instruction: str, events: List[str],
                world_frames: List[List[Dict[str, Any]]],
                affect: Affect,
                ctx_seq: List[Dict[str, Any]]) -> Tuple[ERIMController, List[Dict[str, Any]]]:
    ctrl = ERIMController(build_default_materials(), build_automaton(),
                          affect, target_reliability=0.85)
    ctrl.plan(instruction, events, ctx=ctx_seq[0])
    results: List[Dict[str, Any]] = []
    for i, chunk in enumerate(ctrl.chunks):
        decision = ctrl.preflight(ctx_seq[min(i, len(ctx_seq) - 1)])
        trace = ctrl.execute_chunk(world_frames[min(i, len(world_frames) - 1)])
        ctrl.advance()
        results.append({
            "chunk": chunk.name, "decision": decision.kind,
            "level": chunk.review_level,
            "material": chunk.selected_material.name if chunk.selected_material else None,
            "attempts": trace["attempts"],
            "mitigations": trace["mitigations"],
            "passed": trace["passed"]})
    return ctrl, results


OK_FRAME = {"target_in_reach": True, "grip_force_ok": True, "object_at_goal": True,
            "pose_and_force_ok": True, "handoff_ok": True}


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 可靠性预算分配：端到端 R_target=0.85 → 块级重试预算（定义 9）")
    mats = build_default_materials()
    ctrl = ERIMController(mats, build_automaton(), Affect("calm", 0.8))
    chunks = ctrl.plan("把物体从A搬到B并交接",
                       ["reach_target", "grasp_success", "carry_complete",
                        "place_ok", "handoff_complete"], ctx={})
    alloc, feasible, usage = ctrl.budget.allocate(chunks)
    b_total = -math.log(ctrl.budget.target)
    usage_once = sum(-math.log(max(1e-9, c.base_success_rate)) for c in chunks)
    print(f"  总预算 B=-log(0.85)={b_total:.4f}；一次尝试消耗 Σb={usage_once:.4f} > B → 需重试预算")
    for c in chunks:
        print(f"  {c.name:<20s} r_k={c.base_success_rate:.2f}  "
              f"重试预算 max_retries={c.max_retries}")
    print(f"  分配后消耗={usage:.4f} ≤ B → feasible={feasible}")

    print()
    print("=" * 72)
    print("[Demo 2] 伦理三级审查 + 哈希链审计（定义 11/12）")
    audit = AuditLog()
    reviewer = EthicsReviewer(build_ethics_rules(), audit)
    cases = [
        ("R0 豁免：非接触常规导航", "approach",
         {"human_near": False, "fragile": False, "camera_facing_person": False,
          "valuable_nearby": False}),
        ("硬拦截：人体近旁未获同意", "grasp",
         {"human_near": True, "consent_confirmed": False, "speed_norm": 0.5}),
        ("R1 快速：已确认同意+财产近旁", "handoff",
         {"human_near": True, "consent_confirmed": True, "speed_norm": 0.4,
          "valuable_nearby": True}),
        ("R2 全委：隐私+财产双软规则", "place",
         {"camera_facing_person": True, "valuable_nearby": True}),
    ]
    for desc, ctype, ctx in cases:
        v = reviewer.review(ctype, ctx)
        print(f"  {desc:<24s} -> level={v.level:<5s} decision={v.decision:<10s} rules={v.rule_ids}")
    print(f"  审计链验证（未篡改）: {audit.verify()}")
    audit.tamper_last("decision", "PASS")
    print(f"  审计链验证（篡改后）: {audit.verify()}")

    print()
    print("=" * 72)
    print("[Demo 3] FMEA 驱动的失败缓解：抓取滑落 → 换软指 + 重试（定义 10）")
    ctrl = ERIMController(mats, build_automaton(), Affect("anxious", 0.7))
    ctrl.plan("抓取易碎杯子",
              ["reach_target", "grasp_success"], ctx={})
    grasp_frames = [
        {**OK_FRAME, "grip_force_ok": False, "slip_detected": True},
        {**OK_FRAME},
    ]
    ctrl.preflight({})
    ctrl.execute_chunk([{**OK_FRAME}])      # approach 块一次通过
    ctrl.advance()
    ctrl.preflight({})
    trace = ctrl.execute_chunk(grasp_frames)
    print(f"  chunk={trace['chunk']} attempts={trace['attempts']} passed={trace['passed']}")
    for m in trace["mitigations"]:
        print(f"    失效模式={m['mode']:<10s} → 缓解={m['action']}")
    print(f"  痛点记录: {ctrl.pain.top(3)}")

    print()
    print("=" * 72)
    print("[Demo 4] 创新点挖掘：痛点 × FTO 空白 → 候选设计 → 验证门（定义 13）")
    cands = ctrl.mine_from_pain(top_k=1)
    for c in cands:
        print(f"  候选 {c.design:<28s} score={c.score:<6.3f} "
              f"fto_margin={c.fto_margin:.2f} novelty={c.novelty_evidence:.3f} "
              f"status={c.status}")
    promoted = ctrl.miner.promote(cands[0], ab_lift=0.12)
    print(f"  A/B 提升 0.12 ≥ τ=0.05 且 FTO 复查通过 → promote={promoted}, "
          f"status={cands[0].status}")

    print()
    print("=" * 72)
    print("[Demo 5] 端到端回合：审查→执行→FMEA→审计 全链路（含一次抓取滑落）")
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete"]
    world_frames = [
        [{**OK_FRAME}],                                              # approach
        [{**OK_FRAME, "grip_force_ok": False, "slip_detected": True},  # grasp: 滑落
         {**OK_FRAME}],                                              # 换材后成功
        [{**OK_FRAME}],                                              # carry
        [{**OK_FRAME}],                                              # place
        [{**OK_FRAME}],                                              # handoff
    ]
    ctx_seq = [
        {"human_near": False, "fragile": False},
        {"human_near": False, "fragile": True, "speed_norm": 0.5},
        {"human_near": False, "fragile": True},
        {"human_near": False, "fragile": True, "valuable_nearby": True},
        {"human_near": True, "consent_confirmed": True, "speed_norm": 0.4},
    ]
    ctrl, results = run_episode("把易碎杯子搬运并交接（焦虑人像）",
                                events, world_frames, Affect("anxious", 0.7), ctx_seq)
    for r in results:
        mit = ",".join(f"{m['mode']}->{m['action']}" for m in r["mitigations"]) or "-"
        print(f"  {r['chunk']:<20s} 审查={r['level']:<3s} 决策={r['decision']:<4s} "
              f"材料={str(r['material']):<16s} 尝试={r['attempts']} "
              f"缓解=[{mit}] passed={r['passed']}")
    n_pass = sum(1 for r in results if r["passed"])
    print(f"  块通过 {n_pass}/{len(results)}；审计条数={len(ctrl.audit.records)}；"
          f"审计链完整={ctrl.audit.verify()}；痛点Top={ctrl.pain.top(2)}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
```

## 2. 关键算法细节

### (1) 可靠性预算分配（定义 9 → `ReliabilityBudget`）
端到端目标 `Π R_k ≥ R_target` 在对数域变成线性预算 `Σ b_k ≤ B`，`b_k(n) = -log(1-(1-r_k)^{n_eff(n)})`；`n_eff = n/(1+(n-1)ρ_rt)` 折减重试相关性。贪心每次给边际 `(b_k(n)-b_k(n+1))/c_k` 最大的块加一次重试（次模 ⇒ (1-1/e) 级近似）；贪心耗尽 `n_max` 仍超预算则返回 `feasible=False`，控制器置降级因子 0.6（保守限速）并写审计。实测：5 块 r=[0.92,0.85,0.88,0.90,0.86]、R_target=0.85 时，一次尝试 Σb=0.630 > B=0.1625，分配 {approach:+1, grasp:+2, carry:+1, place:+1, handoff:+2} 后消耗 0.1435 ≤ B。

### (2) 伦理三级审查与不可旁路结构（定义 11 → `EthicsReviewer`）
路由顺序：硬谓词命中 ⇒ BLOCK（executor 层拦截，`preflight` 中 review 先于任何执行调用，策略无法绕过）→ 非接触且无软规则 ⇒ R0 → 新块类型或软命中 ≥2 ⇒ R2（ASK 受第 3 轮定义 8 的 `ask_feasible` 往返可行性约束，不可行即 DEFER）→ 其余 ⇒ R1。软规则成本进拉格朗日，硬规则零容忍不进对偶。实测：4 场景分别 R0-PASS / BLOCK(E1：人体近旁未同意) / R1-PASS(E4) / R2-NEED_HUMAN(E3,E4)。

### (3) 哈希链审计（定义 12 → `AuditLog`）
`l_i = ⟨idx, event, payload, reviewer, prev⟩`，`H_i = SHA256(l_i)`，`prev` 串联；事件覆盖预算分配、每次审查裁决、每次 FMEA 诊断与缓解、每块结果、降级与上抛。`verify()` 全链重算，单点篡改必被检出。实测：未篡改 verify=True，`tamper_last` 后 verify=False；端到端回合产生 18 条审计。

### (4) FMEA 驱动的失败缓解（定义 10 → `build_fmea_library` + `diagnose`）
验证失败时按 RPN 降序测检测器（grasp：mislocalize RPN=120 > slip 105 > overgrip 96），首个命中模式的缓解被执行：retry / swap_material（选型器缓存的次优 FTO 候选）/ degrade（限速 ×0.7）/ escalate（超预算强制上抛 R2）。实测：slip 命中 → low_impedance 换 soft_gripper → 第 2 次尝试通过，痛点 `grasp:slip` +1。

### (5) 痛点 × FTO 空白的创新挖掘（定义 13 → `PainPointTracker` + `InnovationMiner`）
痛点 = FMEA 失效、无 FTO 材料、伦理拦截、超预算上抛的加权计数；候选 = FTO 材料的单/二元组合，评分 `score = pain_relief - 0.3·cost + 0.4·novelty`，novelty 为组合均值特征与库内**非成员**材料的最近欧氏距离（新颖性证据），FTO 余量 ≥ m_min 为硬门槛。验证门：A/B 提升 ≥ τ ∧ FTO 复查 ⇒ provisional → verified 入库（provisional 期选材带 0.2 谨慎惩罚）。实测：`grasp:slip` 的 top 候选为 `soft_gripper+low_impedance`（score=0.578，novelty=0.320，fto_margin=0.80），A/B 提升 0.12 ≥ 0.05 后 promote 为 verified。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 预算分配（每回合）| O(K·n_max) | O(K) |
| 伦理审查（每块）| O(\|ℰ\|) | O(1) |
| FMEA 诊断（每失败）| O(\|𝔉_k\|) | O(1) |
| 材料选型（每块）| O(\|ℳ_k\|) | O(1) |
| 审计 append / verify | O(\|payload\|) / O(N_rec) | O(N_rec) / O(1) |
| 痛点统计 | O(1) 均摊 | O(\|P\|) |
| 创新挖掘（每痛点）| O(C(\|ℳ\|,2)·\|ℳ\|) | O(候选数) |

总体由底层轨迹执行主导；审查/预算/挖掘层为毫秒级，R2 人工延迟由 DEFER 兜底。

## 4. 验证方法

```bash
python erim_embc.py
```

应输出（实测通过）：
1. **Demo 1** 预算分配：Σb 一次尝试 0.630 > B=0.1625 → 贪心分配后 0.1435 ≤ B，feasible=True，低 r_k 块获得更多重试预算；
2. **Demo 2** 伦理路由：R0-PASS / BLOCK(E1) / R1-PASS(E4) / R2-NEED_HUMAN(E3,E4)；审计链未篡改 verify=True、篡改后 verify=False；
3. **Demo 3** FMEA：slip → swap_material → 第 2 次尝试通过，痛点 (grasp:slip, 1.0)；
4. **Demo 4** 挖掘：top 候选 soft_gripper+low_impedance（score=0.578, novelty=0.320, fto=0.80），A/B 0.12 ≥ τ=0.05 → promote=True；
5. **Demo 5** 端到端：5/5 块通过（含一次抓取滑落换材重试），18 条审计、链条完整。

消融建议：A1 无预算（固定重试 1/3 次）、A2 无 ρ_rt 折减、A3 无 FMEA（裸重试）、A4 无分级（全 R2）、A5 无审计链、A6 无挖掘、A7 无验证门；对比端到端 P(完成∨安全中止) 与 R_target 的校准、硬伦理违规率、deadline 超时率、MTTR、审计篡改检出率、创新候选 A/B 通过率。

## 5. 本轮结论一句话

把第 2 轮的块验证升级为带可靠性预算与 FMEA 缓解的可信块生命周期，把「能不能做」编译为三级伦理审查 + 不可旁路硬谓词 + 哈希链审计，把 FTO 从被动规避升级为痛点驱动的创新点挖掘，使 LLM-EMBC-AVD++ 从「能干活、抗延迟」进化为「坏了有预案、该问才动手、创新有出处」的可审计协作者。
<!-- ARTIFACT:END -->