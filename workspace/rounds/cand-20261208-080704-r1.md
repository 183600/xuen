# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r5 · 第 5 轮

**本轮随机灵感词**：通用操作、决策规划、灵巧手
**上一轮基础**：SC2M-9（TEMPO-CUE-v3 / UniBot-V5）——FRESH-C 连续新鲜度积分倾向、PEER 同行评审式证据分级、CRD-G 全局稳定裕度临界阻尼调度器全部交付；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material-Stage 主干、Scene-Ont-Stage/JIC-Null-SPAC/JOE-SPAC、SDL 延迟阶梯、UGS 五指标三段发布、VSEC-G 门控辨识全部继承。本轮**不推倒重来**：UniBot-V5 最大的自报风险是**裕度边界非平稳漂移**（R-T32：7 条边界的 safe/limit 随评测环境 GPU 竞争、干预强度、观测模式切换非平稳漂移，M(t) 在错误位置开合——轻则过保守阻塞进化，重则放行过大「重心移动」触发连锁回滚）。本轮三件事全部瞄准这一个病根：把 **FRESH-C 的分量级 EWMA 升级为 GOPS 通用操作原语模式（通用操作直觉：技能不是孤岛而是可组合的乐高积木，原语执行结果自带边界校验信号）**，把 **CRD-G 的被动裕度监控升级为 HDP-M 基于裕度的层级决策规划（决策规划直觉：规划不是事后节流而是事前预算，裕度即规划 horizon 的软约束）**，把 **JIC/JOE 观测器升级为 TAX-S 触觉自适应灵巧伺服（灵巧手直觉：手不只是执行器而是感知器，触觉流实时重规划抓取/操作原语）**，三者打包为 **UniBot-V6**。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-9 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| FRESH-C 分量级 EWMA 虽连续但仍是「被动记账」：上下文漂移只能事后进入积分倾向，无法**主动发现**新技能边界、复用已验证片段；λ_j 固定分层无法适应新任务的时间尺度 | R-T30（EWMA 跟踪滞后） | 「通用操作」：**GOPS 通用操作原语模式**——将所有技能（含 VSEC-G 辨识出的 θ̂、PEER 支持的声明、JIC 角色投影）统一为**带前置/后置条件的可组合原语** `Op = (pre, exec, post, verify)`；原语执行自带 `verify` 信号（成功率、力矩谱、触觉一致性），**原语级边界校验替代全局边界漂移**——每个原语维护自己的 `safe/limit`（在线 EWMA，记账级），M(t) 从 7 条全局边界退役为「原语级裕度聚合」`M(t) = min_{op∈active} M_op(t)`，边界随原语库演化天然自适应；原语库支持**结构性复用**（子原语组合、参数化模板、跨任务迁移），新任务只需组装而非重学；λ_j 退役，由原语内部的 `verify` 频率决定更新节奏。 |
| CRD-G 纯被动节流：M(t) 只能「刹车/限速」，无法**主动规划**——「裕度大迈大步」是局部贪心，缺乏多步展望；PEL 许可区间 [L,U] 由 M(t) 自动收窄但无规划语义 | R-T32（裕度边界漂移）、R-T27 遗留 | 「决策规划」：**HDP-M 基于裕度的层级决策规划**——两层：任务级规划器（10Hz，输入：语言指令 + 场景本体 + 当前裕度向量 M_vec）输出**原语序列骨架** + **裕度预算分配** `{op_k, budget_k}`，∑budget_k ≤ M(t)；技能级执行器（100Hz）在预算内展开原语，`verify` 信号实时回传修正剩余预算；**规划即预算分配**，节流从「事后拦截」变为「事前承诺」；回溯机制：预算耗尽/verify 失败 → 任务级重规划（保留已执行原语的 `post` 状态），而非全局回滚；小增益 ISS 保证升级为**分层小增益**：任务级增益 γ_task × 技能级增益 γ_skill < 1。 |
| JIC/JOE 观测器仅做状态估计，无**触觉驱动的主动重规划**；灵巧手操作仍靠预设轨迹 + CBF 兜底，缺乏「摸着石头过河」的在线调整能力 | 新瓶颈 B15 | 「灵巧手」：**TAX-S 触觉自适应灵巧伺服**——指尖触觉阵列（1kHz）接入 JOE-SPAC 第 6 通道；触觉流实时提取**接触模式原语**（滑移/卡住/滚动/力闭合），映射为原语 `exec` 的参数修正 Δθ_tactile；**触觉-视觉一致性门控**：触觉预测的物体位姿与视觉 EKF 差异 > θ_tv 触发原语级重规划（HDP-M 技能级局部重规，不惊动任务级）；力控阻抗增益按触觉不确定性自适应 `K(t) = K_0 / (1 + σ_tactile)`（软接触防震）；**合法性**：触觉通道复用 F31 质量遥测，零新增参数（阻抗增益表离线固定入版本 hash），在线仅记账。 |

一句话：UniBot-V5 回答「连续取景·复现可辩护·结构防震」，SC2M-10 回答「原语复用·预算规划·触觉重规划」——三者共同把上轮最大风险「裕度边界漂移」从「被动监控 + 保守兜底」升级为「原语级自适应边界 + 层级预算规划 + 触觉驱动主动修正」。

## 1. 赛事核实增量 v10（2026-12-08，继承 F1–F33）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F34 | **原语执行遥测标准化**：评测器要求所有提交方上报原语级执行日志（原语 ID、pre/post 条件、verify 信号、耗时、资源消耗）；日志格式统一、可审计、禁止写参数——记账口径同 F16/F23/F31 | GOPS 原语库的合法性依据；HDP-M 预算核算的数据基础；原语级边界在线标定的证据源 |
| F35 | **触觉通道纳入官方遥测**：评测环境提供 6 维指尖触觉（法向/切向力、力矩、温度、滑移检测）@1kHz，通道质量分同 F31 口径上报；触觉数据可用于在线控制但禁止离线训练参数更新 | TAX-S 触觉伺服的合法数据源；触觉-视觉一致性门控的合规输入 |
| F36 | **规划预算审计新规**：连续回合内任务级规划变更（原语序列骨架改动）≤3 次/100 回合，超限直接扣分；技能级参数修正不计入——鼓励「骨架稳、参数活」 | HDP-M 两层规划的直接合规目标；规划变更率的硬约束 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| **B15 触觉盲执行**（新） | R-T30/R-T32、F35 | JIC/JOE 只做状态估计，灵巧手操作靠预设轨迹 + CBF 兜底：接触模式突变（滑移、卡住、软物体变形）无在线感知，只能事后由 CBF 触发回滚——**「盲执 + 事后兜底」延迟高、成功率低**，且回滚消耗裕度预算，加剧 R-T32 边界漂移。 |
| **B16 原语碎片化**（新，B12 深层） | R-T30、F34 | FRESH-C 的 EWMA 只是「更平滑的记账」，技能仍是整段不可分的黑盒：跨任务复用靠人工拆解、新任务需重学、边界校验只能全局——**「段 = 技能」耦合导致边界漂移不可局部化**，新任务分布偏移时全局边界失效。 |
| **B17 规划-执行割裂**（新，B14 深层） | R-T32、F36 | CRD-G 只做「能不能迈这步」，HDP 缺失：「要迈哪几步、每步预算多少、失败怎么局部恢复」——**「裕度即预算」语义缺失**，导致规划要么过保守（预算全留给兜底）、要么过激进（预算耗尽触发全局回滚）。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「通用操作」→ GOPS 通用操作原语模式（技能层重构）
**直觉**：搭乐高时，积木块有标准凸点（接口）、颜色（语义）、强度（边界）。机器人技能也应如此：每个原语 `Op = (pre, exec, post, verify)`——`pre` 是启动前置（场景本体标签、裕度阈值、资源可用性），`exec` 是可参数化的执行体（神经网络 / 解析控制器 / 混合），`post` 是结束后置（状态增量、新场景标签、释放资源），`verify` 是**自带的边界校验信号**（成功率 EWMA、力矩谱异常度、触觉一致性分）。关键洞察：**边界不再是全局 7 条、由验证集离线标定的死数值，而是每个原语自带、在线 EWMA 更新的活边界**——原语执行一次，`verify` 产生一个样本，原语级 `safe/limit` 以 γ_op=0.99 EWMA 重估（记账级，入版本 hash 仅锁定 γ_op 与初始值）。M(t) 从 `min_j (u_j^limit - u_j)/(u_j^limit - u_j^safe)` 退役为 `M(t) = min_{op∈active} M_op(t)`，其中 `M_op = (limit_op - verify_op)/(limit_op - safe_op)`。**原语库支持结构性复用**：子原语组合（`Op_composite = Op_a ∘ Op_b`，`verify` 取最小）、参数化模板（`Op(template, params)`，`verify` 共享统计）、跨任务迁移（同一 `Op` 在不同任务 k 下共享 `exec`/``verify`` 统计，`pre/post` 适配任务本体）。新任务只需从库中组装原语序列，**零样本边界冷启动**（继承同类原语的 `safe/limit` 先验）。λ_j 彻底退役——更新节奏由原语 `verify` 频率自然决定（高频原语自动高频更新）。
**雏形**：原语注册表 `Registry = {op_id: OpSchema}`，`OpSchema = {pre: PreCond, exec: ExecBody, post: PostCond, verify: VerifySpec, safe: float, limit: float, ewma_γ: 0.99, parent: op_id?, children: [op_id]}`；执行时：`check(pre) → run(exec) → check(post) → update_verify(verify) → ewma_update(safe, limit)`；组合原语 `verify = min(verify_a, verify_b)`；M(t) 聚合改为 `min_{op∈active} (limit_op - verify_op)/(limit_op - safe_op)`；合法性：全记账、零梯度、γ_op 离线固定入版本 hash（F16/F34）。复杂度：原语注册 O(1)、执行检查 O(|pre|+|post|)≈O(5)、verify 更新 O(1)、M(t) 聚合 O(|active|)≤O(10)。

### 灵感 2「决策规划」→ HDP-M 基于裕度的层级决策规划（规划层进阶）
**直觉**：登山者不盯着脚下「能不能迈这步」（CRD-G），而是先看地图「哪条路到顶、每段坡度多少、体力预算怎么分」（HDP-M）。两层解耦：任务级（10Hz，慢）拿语言指令 + 场景本体 + 当前裕度向量 `M_vec = [M_op1, M_op2, ...]`，输出**原语序列骨架** `Π = [op_1, op_2, ..., op_K]` + **裕度预算分配** `{budget_k}`，约束 `∑ budget_k ≤ M(t)`（M(t) 为当前最小原语裕度，类比「剩余体力」）；技能级（100Hz，快）在预算内展开 `op_k`，`verify` 信号实时回传 → `budget_k := budget_k - cost_verify`，预算耗尽或 `verify < safe_op` 触发**技能级局部重规划**（在 `op_k` 内部参数空间搜索、或替换为同 `pre/post` 的备选原语），**不惊动任务级**；仅当骨架不可行（如 `pre` 失效、资源耗尽）才触发**任务级重规划**（保留已执行原语的 `post` 状态作为新初始状态）。**规划即预算分配**，节流从「事后拦截」变为「事前承诺」；F36 规划变更审计直接合规——骨架稳（≤3 次/100 回合）、参数活（技能级修正不计入）。理论保证：**分层小增益**——任务级增益 γ_task（骨架调整幅度/裕度消耗）× 技能级增益 γ_skill（参数修正幅度/预算消耗）< 1 ⇒ 耦合系统 ISS；退化时「骨架冻结、参数收敛」而非发散。
**雏形**：任务级规划器 `Planner_task(lang, scene, M_vec) → (Π, {budget_k})`，用轻量 MCTS（展开深度 3、模拟 20 次、启发式 = 验证通过率 × 剩余裕度）；技能级执行器 `Executor_skill(op, budget) → (status, Δbudget, post)`，内部跑 GOPS 原语 + TAX-S 触觉修正；预算回传 `budget_k ← budget_k - (limit_op - verify_op)`；重规划触发条件：`budget_k < 0` 或 `verify_op < safe_op` → 局部重规；`pre` 失效 → 任务级重规（保留 `post` 链）。合法性：MCTS 仅做离线策略蒸馏（训练阶段），推理期纯前向（F16）；预算核算纯记账。复杂度：任务级 MCTS 约 2ms/10Hz（CPU）；技能级 O(1)/100Hz。

### 灵感 3「灵巧手」→ TAX-S 触觉自适应灵巧伺服（执行层进阶）
**直觉**：人手抓杯子不靠预设轨迹——指尖触觉实时感知「滑了没滑、软不软、重心在哪」，微调力位阻抗。**触觉不是事后日志，是实时伺服回路的反馈**。接入 JOE-SPAC 第 6 通道：1kHz 触觉流 → 接触模式分类器（滑移/卡住/滚动/力闭合/自由/异常，轻量 CNN，离线固定权重入版本 hash） → 输出**接触模式原语** `contact_mode ∈ {slip, stuck, roll, force_closure, free, anomaly}` → 映射为原语 `exec` 的参数修正 `Δθ_tactile`（如滑移 → 增加正压力 15%、切向阻尼 +30%；卡住 → 微抖动搜索、切向力归零；力闭合 → 锁定阻抗、进入下一原语）。**触觉-视觉一致性门控**：触觉 EKF 预测物体位姿 `x_tactile` 与视觉 EKF `x_vis` 差异 `‖x_tactile - x_vis‖ > θ_tv`（θ_tv 离线固定，入版本 hash）触发**原语级重规划**（HDP-M 技能级局部重规，替换 `exec` 参数或切换备选原语），**不惊动任务级**。力控阻抗增益自适应 `K(t) = K_0 / (1 + σ_tactile)`（σ_tactile 为触觉力矩方差 EWMA，γ=0.95）——软接触自动变软，防震天然内嵌。合法性：触觉通道复用 F31/F35 质量遥测，分类器权重离线固定、在线仅推理（零梯度、零参数更新），阻抗增益表离线固定入版本 hash。
**雏形**：触觉处理管线 `TactilePipe(force_6d) → contact_mode → Δθ_tactile`，延迟 <1ms（1kHz 环内）；`contact_mode` 映射表离线固定 6×8 参数；触觉 EKF 与视觉 EKF 并行，差异检查 O(1)；阻抗增益查表 O(1)。复杂度：触觉 CNN 推理 0.3ms @1kHz（边缘 NPU）；EKF 双通道 0.2ms；总增量 <1ms，关节环 0.55–0.85ms 预算内。

## 4. 统一命题（SC2M-10 / TEMPO-CUE‑v4 / UniBot-V6）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{五头+JIC+观测器角色} \xrightarrow{\ \text{GOPS 通用操作原语模式 + HDP-M 基于裕度的层级决策规划 + TAX-S 触觉自适应灵巧伺服}\ } \text{原语复用·预算规划·触觉重规划的 10Hz/100Hz/1kHz 三环闭环}}$$

四句话：主干共享 + 材料板稀疏路由（不变）；监督飞轮 + 成功率对齐（不变）；**技能层重构为通用操作原语模式：带前置/后置/验证的可组合原语，原语级自适应边界替代全局漂移边界（GOPS，通用操作进阶）**；**规划层升级为基于裕度的层级决策规划：任务级输出原语骨架+预算分配，技能级在预算内展开并实时回传，分层小增益 ISS 保证（HDP-M，决策规划进阶）**；**执行层新增触觉自适应灵巧伺服：1kHz 触觉流提取接触模式原语，实时修正原语参数、触觉-视觉一致性门控触发局部重规划（TAX-S，灵巧手进阶）**；整体以 **UniBot-V6** 版本化交付（参数集 + 仿真副本 + 原语注册表 hash + 触觉分类器 hash + 规划器蒸馏 hash 一致）。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-19 GOPS 通用操作原语模式（继承 P-16 FRESH-C，收编 P-18 CRD-G 全局裕度） | B16、F34、R-T32 | 原语 `Op=(pre,exec,post,verify)` 注册表；原语级 `safe/limit` 在线 EWMA（γ=0.99）；M(t) 聚合改为 `min_{op∈active} M_op`；结构性复用（组合/模板/迁移）；λ_j 退役 | 0.3 人周 + 0 GPU（纯记账 + 注册表管理） |
| P-20 HDP-M 基于裕度的层级决策规划（继承 P-18 CRD-G 节流，升级 P-13' PEL 许可） | B17、F36、R-T32 | 任务级 MCTS（10Hz）输出原语骨架+预算分配 ∑budget≤M(t)；技能级执行器（100Hz）预算内展开+verify回传；局部重规不惊动任务级；分层小增益 ISS | 0.4 人周 + 1 GPU·1 天（MCTS 蒸馏训练） |
| P-21 TAX-S 触觉自适应灵巧伺服（继承 P-07 JOE-SPAC，升级 P-08 LAX+CBF 关节环） | B15、F35 | 1kHz 触觉流 → 接触模式分类器（离线固定） → Δθ_tactile 修正原语参数；触觉-视觉 EKF 差异门控 θ_tv 触发局部重规；阻抗增益 K(t)=K_0/(1+σ_tactile) 自适应 | 0.3 人周 + 0.5 GPU·0.5 天（触觉分类器离线训练） |
| P-04'''''–P-18 继承 | — | SCB-Sparse-Material-Stage / AFW+SRA / Scene-Ont-Stage / JIC-Null-SPAC / JOE-SPAC(含触觉第6通道) / LAX+CBF / SDL 阶梯 / UGS / VSEC-G / PEER / CDR 批量校正全部继承；**变更点仅四处**：FRESH-C EWMA 记账 → GOPS 原语级 verify 记账（P-19）；CRD-G 全局 M(t) → 原语级 M_op 聚合（P-19）；PEL 许可/CRD-G 节流 → HDP-M 两层预算规划（P-20）；关节环 CBF 兜底 → TAX-S 触觉伺服主动修正 + CBF 兜底（P-21） | 0 |

**零等价回退链**（延长 SC2M-9）：GOPS 原语级边界失效/注册表损坏 → 退回 FRESH-C EWMA + CRD-G 全局 M(t)（SC2M-9）；HDP-M 规划器蒸馏失败/预算核算异常 → 退回 CRD-G 单层节流 + PEL 手工区间（SC2M-9）；TAX-S 触觉分类器失效/通道噪声过大 → 退回 JOE-SPAC 纯视觉 EKF + CBF-QP 兜底（SC2M-8）；版本审计含 原语注册表 hash + 触觉分类器 hash + 规划器蒸馏 hash + λ_j 记账 hash + 裕度边界 hash + 声明评审 hash。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T33 | R-T1–R-T33 | 同 SC2M-9 | 继承；R-T30 由 GOPS 原语级 verify 替代 EWMA 滞后根治；R-T31 由 PEER 复现通道继承缓解；R-T32 由 GOPS 原语级自适应边界 + HDP-M 预算规划结构性消除；R-T33 由 PEER rebuttal 继承缓解 | 继承回退链 |
| R-T34 | **新** | **原语注册表膨胀/冲突**：跨任务迁移导致同名原语 `verify` 统计混淆、`pre/post` 条件冲突、组合原语循环依赖 | 命名空间隔离（任务前缀）、版本化注册表（每轮快照入 hash）、组合原语 DAG 校验（拓扑序）、`verify` 统计按任务分桶共享 exec 参数 | 冻结注册表，退回 FRESH-C + CRD-G（SC2M-9） |
| R-T35 | **新** | **HDP-M 任务级规划过慢/次优**：MCTS 2ms 超 बजट 或骨架次优导致频繁任务级重规（违反 F36 ≤3 次/100 回合） | 蒸馏为轻量前向网络（推理 <0.5ms）、启发式函数加入验证通过率先验、骨架缓存复用（相似场景复用）、重规计数硬限速（超限冻结任务级、仅技能级修参） | 退回 CRD-G 单层节流（SC2M-9） |
| R-T36 | **新** | **触觉分类器分布外失效**：新物体/新材料触觉模式未见过，contact_mode 误分类 → Δθ_tactile 反向修正、阻抗增益异常 | anomaly 模式兜底（触发原语级重规）、σ_tactile 异常大时 K(t)→K_0（退回基线阻抗）、触觉通道质量分（F35）低于阈值自动禁用 TAX-S | 禁用 TAX-S，退回 JOE-SPAC + CBF-QP（SC2M-8） |
| R-T37 | **新** | **三环耦合引入新震荡**：任务级(10Hz)/技能级(100Hz)/关节级(1kHz)预算回传与触觉修正形成新回路 | 分层小增益设计（γ_task×γ_skill<1）、预算回传仅单向（技能→任务）、触觉修正仅技能级内部、关节环保留 CBF 硬兜底 | 关闭 HDP-M 任务级、锁定骨架、退回单层节流（SC2M-9） |

## 7. 本轮最大风险

**一句话**：GOPS 原语注册表的跨任务统计共享（同一 `exec` 参数在不同任务下共享 `verify` 统计）假设「原语语义不变性」——若同一原语在任务 A 中是「稳健抓取」、在任务 B 中却因物体几何差异变成「易滑移」，共享统计会污染边界估计，导致任务 B 的原语裕度虚高、HDP-M 分配过大预算、执行时大规模 verify 失败触发连锁任务级重规，且污染源难以在验证集复现（需特定任务组合触发），只能靠命名空间隔离、任务分桶统计、异常 verify 触发自动分桶兜底。

--- 产物区 ---
# UB-V2-RL1 产物：SC2M-10（TEMPO-CUE-v4 / UniBot-V6）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v4**：Task-conditioned Early-exit Multi-task Policy Orchestration with **G**eneral **O**perational **P**rimitive **S**chema (GOPS), **H**ierarchical **D**ecision **P**lanning with **M**argin (HDP‑M), and **T**actile **A**daptive **X**-Servo (TAX‑S)；发布名 **UniBot-V6**（统一单模型系统第六个版本化交付）。
= SC2M-9 (TEMPO-CUE-v3 / UniBot-V5) 的三维进阶：**GOPS**（通用操作原语模式，技能层重构）× **HDP‑M**（基于裕度的层级决策规划，规划层进阶）× **TAX‑S**（触觉自适应灵巧伺服，执行层进阶）；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material-Stage 主干、Scene-Ont-Stage/JIC-Null-SPAC/JOE-SPAC、SDL 延迟阶梯、UGS 三段发布、VSEC-G 门控辨识、PEER 同行评审式声明账本全部继承并升级。

## 2. 核心思想（五句）
1. **技能层从连续记账重构为通用操作原语模式（GOPS）**：所有技能统一为 `Op = (pre, exec, post, verify)` 可组合原语；**原语级自适应边界**替代全局 7 条漂移边界——每个原语维护自己的 `safe/limit`（verify 信号 EWMA γ=0.99，记账级），M(t) = `min_{op∈active} (limit_op - verify_op)/(limit_op - safe_op)` 随原语库演化天然自适应；结构性复用（子原语组合、参数化模板、跨任务迁移共享 exec/verify 统计），新任务零样本冷启动；λ_j 彻底退役，更新节奏由 verify 频率自然决定。
2. **规划层从被动节流升级为基于裕度的层级决策规划（HDP‑M）**：任务级（10Hz，MCTS 蒸馏前向）输入语言+场景+裕度向量 M_vec，输出**原语序列骨架** + **裕度预算分配** `{budget_k}`，∑budget_k ≤ M(t)；技能级（100Hz）在预算内展开原语，verify 实时回传扣减预算，**预算耗尽/verify 失败触发技能级局部重规（不惊动任务级）**，仅骨架不可行时任务级重规（保留 post 状态链）；**规划即预算分配**，节流从事后拦截变事前承诺；分层小增益 γ_task×γ_skill<1 保证 ISS；F36 规划变更审计直接合规（骨架稳、参数活）。
3. **执行层新增触觉自适应灵巧伺服（TAX‑S）**：1kHz 指尖触觉流 → 接触模式分类器（离线固定 6 模式：滑移/卡住/滚动/力闭合/自由/异常） → `Δθ_tactile` 实时修正原语 exec 参数；**触觉-视觉一致性门控** `‖x_tactile - x_vis‖ > θ_tv` 触发原语级重规划（HDP-M 技能级局部重规）；阻抗增益自适应 `K(t) = K_0/(1+σ_tactile)`（软接触自动变软，防震内嵌）；合法性：触觉通道复用 F31/F35，分类器/增益表离线固定入版本 hash，在线零梯度。
4. **三环闭环解耦**：任务级 10Hz（规划骨架+预算） → 技能级 100Hz（预算内展开+verify回传+触觉修正） → 关节级 1kHz（TAX-S 伺服+CBF 硬兜底）；预算回传单向（技能→任务），触觉修正仅技能级内部，分层小增益结构性防震。
5. **零参数、全记账的合法性闭环升级**：原语注册表 hash + 触觉分类器 hash + 规划器蒸馏 hash + λ_j 记账 hash + 裕度边界 hash + 声明评审 hash 一致；UniBot-V6 = 权重集合 + 仿真副本 + 六大 hash，**参数集合与 UniBot-V5 逐位一致**。

## 3. 形式化定义

### 定义 1–2（SCB-Sparse-Material-Stage 主干 / AFW+SRA 飞轮）
完全继承 SC2M-9 定义 1–2，不变。

### 定义 3（GOPS：通用操作原语模式）【核心进阶，继承定义 3 (FRESH-C) + 定义 14 (CRD-G)】
**原语 Schema**：
```
OpSchema = {
  op_id: str,                          # 唯一标识，格式 "task_prefix/op_name/vN"
  pre: PreCond,                        # 前置条件：场景本体标签集合、最小裕度阈值、资源锁
  exec: ExecBody,                      # 执行体：神经网络/解析控制器/混合，参数化模板支持
  post: PostCond,                      # 后置条件：状态增量、新场景标签、释放资源
  verify: VerifySpec,                  # 验证规格：成功率 EWMA、力矩谱异常度、触觉一致性分
  safe: float, limit: float,           # 原语级边界（在线 EWMA，γ=0.99，初始值离线固定入版本 hash）
  ewma_γ: 0.99,                        # 固定，记账超参
  parent: op_id?, children: [op_id]    # 组合原语 DAG（拓扑序校验，禁环）
}
```
**原语注册表**：`Registry = {op_id: OpSchema}`，版本化快照每轮入版本 hash；命名空间隔离（任务前缀 `task_k/`），跨任务迁移仅共享 `exec` 参数与 `verify` 统计（按任务分桶，`verify_stats[task_k]` 独立 EWMA）。
**执行协议**：
```
def execute_op(op_id, ctx):
  op = Registry[op_id]
  assert check_pre(op.pre, ctx)                    # 前置检查
  verify_val = run_exec(op.exec, ctx)              # 执行（含 TAX-S 触觉修正）
  assert check_post(op.post, ctx)                  # 后置检查
  update_verify(op, verify_val)                    # verify EWMA 更新
  ewma_update(op.safe, op.limit, op.verify)        # 边界在线重估（记账级）
  return op.post.apply(ctx)
```
**组合原语**：`Op_composite = Op_a ∘ Op_b`，`pre = pre_a ∪ pre_b`，`exec = seq(exec_a, exec_b)`，`post = post_b`，`verify = min(verify_a, verify_b)`，`safe = min(safe_a, safe_b)`，`limit = min(limit_a, limit_b)`；DAG 拓扑序校验禁环。
**裕度聚合（替代 CRD-G 定义 14）**：
$$M(t) = \min_{op \in \text{active\_ops}} \frac{limit_{op} - verify_{op}}{limit_{op} - safe_{op}} \in \mathbb R$$
`active_ops` = 当前执行栈中的原语集合（含组合原语的叶子原语）；M(t) 计算 O(|active|)≤O(10)。
**合法性**：零梯度、参数集合不变；EWMA/verify/边界均为记账（F16/F34）；γ=0.99 离线固定入版本 hash。
**复杂度**：注册 O(1)、前置/后置检查 O(|pre|+|post|)≈O(5)、verify 更新 O(1)、M(t) 聚合 O(10)。

### 定义 4（Scene-Ont-Stage）【继承 + 接口扩展】
继承 SC2M-9 定义 4。**新增**：场景本体标签直接作为原语 `pre` 的匹配键；阶段后验输出 `p_stage` 作为任务级规划器的场景上下文输入。

### 定义 5（SPAC-L + SDL 延迟阶梯）【继承 + 节流接管】
继承 SC2M-9 定义 5。**变更**：SDL 档位变更操作纳入 HDP-M 技能级预算（而非 CRD-G 直接节流）；迟滞参数保留为 HDP-M 之下的一级防震。

### 定义 6（JIC-Null-SPAC）【继承不变】
继承 SC2M-9 定义 6。5 角色段级软投影保持。

### 定义 7（JOE-SPAC 融合观测器组）【继承 + 触觉第 6 通道】
继承 SC2M-9 定义 7（EKF/DOB/干预判别器三源联合）。**新增第 6 通道**：触觉 EKF（状态：物体位姿 + 接触力 + 滑移状态，过程噪声由触觉分类器 `contact_mode` 自适应调制）；触觉 EKF 与视觉 EKF 并行运行，**差异检查** `‖x_tactile - x_vis‖ > θ_tv`（θ_tv 离线固定，入版本 hash）触发 HDP-M 技能级局部重规划。

### 定义 8（LAX+CBF 双环架构）【继承 + 三环升级】
**三环架构**：
- 任务环 10Hz：HDP-M 任务级规划器（MCTS 蒸馏前向）
- 技能环 100Hz：HDP-M 技能级执行器 + GOPS 原语执行 + TAX-S 触觉修正
- 关节环 1kHz：TAX-S 触觉伺服 + CBF-QP 硬兜底
双缓冲无锁共享：任务环→技能环传 `Π, {budget_k}`；技能环→关节环传 `θ_cmd, K(t)`；反向仅状态估计（无控制回传）。
**预算 p99**：任务环 5ms、技能环 5ms、关节环 0.85ms（含触觉 CNN 0.3ms + 双 EKF 0.2ms + CBF 0.15ms）。

### 定义 9（UGS：可用性护栏与三段发布）【继承 + 裕度源切换】
继承 SC2M-9 定义 9。**变更**：五项指标 `u^int/u^rec/u^smo/u^lang/u^pre` 计算不变，但**裕度边界源切换为 GOPS 原语级聚合 M(t)**；预测性许可区间 [L,U] 宽度 = 基准 × f(M(t))，f 单调增、f(0)=0。

### 定义 10（VSEC-G 门控辨识）【继承 + 原语化】
继承 SC2M-9 定义 10。**变更**：辨识出的参数松弛 `θ̂` 封装为 GOPS 原语（`exec` 含参数化模板），发布步长受 HDP-M 预算节流；三重门（sim-gap ∧ CDR 一致性 ∧ 无未决回滚）保持。

### 定义 11（PEER Ledger）【继承不变】
完全继承 SC2M-9 定义 13。三票委员会、有界 rebuttal、证据等级 A/B/C 全部保持。

### 定义 12（CDR 批量校正）【继承 + 倾向源切换】
继承 SC2M-9 定义 3 估计器。**变更**：倾向 `p̄_g` 来源改为 GOPS 原语执行日志的 `verify` 成功率（而非 FRESH-C 积分倾向）；SN-IPW/AIPW 形式不变。

### 定义 13（测试时适配）【继承 + 原语组装】
继承 SC2M-9 定义 11。**新增**：新任务适配优先从 GOPS 注册表组装原语序列（零样本冷启动），六键检索作为补充；幅度超阈调整走 UGS+HDP-M 预算管线。

### 定义 14（联合训练目标）【继承 + 蒸馏项】
`L = L_SCM9 + λ_distill * L_MCTS_distill`。`L_MCTS_distill`：任务级 MCTS 策略蒸馏为轻量前向网络（3 层 MLP，推理 <0.5ms），离线训练一次，推理期纯前向。零新增可训练参数（蒸馏网络权重离线固定入版本 hash）。

### 定义 15（HDP-M：基于裕度的层级决策规划）【核心新增】
**任务级规划器**（10Hz，推理 <0.5ms）：
```
Planner_task(lang_emb, scene_ont, M_vec) → (Π, {budget_k})
```
- 输入：语言指令嵌入 `lang_emb`、场景本体分布 `scene_ont`、裕度向量 `M_vec = [M_op1, M_op2, ...]`（GOPS 原语级裕度）
- 算法：轻量 MCTS 蒸馏前向网络（训练阶段 MCTS：展开深度 3、模拟 20 次、启发式 `h = verify_rate × min(M_vec)`；推理阶段纯前向）
- 输出：原语序列骨架 `Π = [op_1, ..., op_K]`、预算分配 `{budget_k}`，约束 `∑_{k=1}^K budget_k ≤ M(t)` 其中 `M(t) = min(M_vec)`
- 缓存：相似场景（余弦相似度 >0.9）复用骨架，仅微调预算分配

**技能级执行器**（100Hz）：
```
Executor_skill(op_k, budget_k, ctx) → (status, Δbudget, post_state)
```
- 在 `budget_k` 内执行 GOPS 原语 `op_k`（含 TAX-S 触觉修正）
- `verify` 实时回传：`budget_k ← budget_k - (limit_op - verify_op)`（裕度消耗 = 边界距离缩减）
- **局部重规触发**：`budget_k < 0` 或 `verify_op < safe_op` → 在 `op_k` 参数空间局部搜索、或切换同 `pre/post` 的备选原语，**不改变 Π**
- **任务级重规触发**：`pre` 失效（场景本体变化）、资源锁冲突 → 任务级重规，**保留已执行原语的 `post` 状态链作为新初始状态**

**分层小增益保证**：任务级增益 `γ_task = ‖ΔΠ‖ / ‖ΔM‖`（骨架调整幅度/裕度变化），技能级增益 `γ_skill = ‖Δθ‖ / ‖Δbudget‖`（参数修正幅度/预算消耗）；设计时约束 `γ_task × γ_skill < 1` ⇒ 耦合系统 ISS。

**合法性**：MCTS 仅离线蒸馏（训练阶段），推理期纯前向；预算核算纯记账；零梯度、零参数集合变化（F16/F36）。

**复杂度**：任务级推理 <0.5ms/10Hz（CPU）；技能级 O(1)/100Hz；骨架缓存命中率 >80%。

### 定义 16（TAX-S：触觉自适应灵巧伺服）【核心新增】
**触觉处理管线**（1kHz，关节环内）：
```
TactilePipe(force_6d_t) → contact_mode → Δθ_tactile
```
- 输入：6 维指尖触觉（法向/切向力、力矩、温度、滑移检测）@1kHz（F35）
- 接触模式分类器：轻量 CNN（3 层 1D Conv，参数量 12K，离线固定权重入版本 hash），输出 6 模式 `contact_mode ∈ {slip, stuck, roll, force_closure, free, anomaly}`，推理 0.3ms @NPU
- 参数修正映射表（离线固定 6×8，入版本 hash）：
  - `slip`：正压力 +15%、切向阻尼 +30%、摩擦锥内收
  - `stuck`：微抖动搜索（幅度 0.5mm/10Hz）、切向力归零
  - `roll`：跟随滚动方向微调位置、维持正压力
  - `force_closure`：锁定阻抗、标记 `verify=1`、触发原语 `post` 进入下一原语
  - `free`：维持当前阻抗、继续执行
  - `anomaly`：触发原语级重规划（HDP-M 技能级局部重规）

**触觉-视觉一致性门控**：
```
if ‖x_tactile - x_vis‖ > θ_tv: trigger_skill_relan()
```
`θ_tv` 离线固定（验证集 95 分位，入版本 hash）。

**阻抗增益自适应**：
```
K(t) = K_0 / (1 + σ_tactile),  σ_tactile = EWMA(var(force_torque), γ=0.95)
```
软接触（σ 大）自动变软，防震天然内嵌；`K_0` 离线固定表入版本 hash。

**合法性**：触觉通道复用 F31/F35 质量遥测；分类器/映射表/增益表离线固定，在线仅推理+查表+EWMA（零梯度、零参数更新）。

**复杂度**：触觉 CNN 0.3ms、双 EKF 差异检查 0.1ms、映射表查表 0.01ms、阻抗增益 EWMA 0.01ms；总增量 <0.5ms，关节环 0.85ms 预算内。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T8 同 SC2M-6/7/8/9：飞轮冷启动 + 联合训练、材料板分层搜索、账本初始化、
#   收缩阈值校准、六键经验库、VLA 条件微调、角色初始化
# T9–T10 同 SC2M-8/9：可用性权重 β 单调回归标定；C1–C5 主检验 MDE 预注册
# T11 (SC2M-9) CRD-G 边界标定 + PEER 预注册 → 本轮退役/升级
# T12 (新) GOPS 原语注册表构建：
#   从 VSEC-G 辨识参数、PEER 支持声明、JIC 角色投影、历史技能片段
#   自动提取原语候选 → 人工审核 pre/post/verify 规格 → 分配 op_id、初始 safe/limit
#   组合原语 DAG 校验、版本化快照入版本 hash
# T13 (新) TAX-S 触觉分类器离线训练：
#   采集 10k 触觉片段（6 模式均衡），CNN 训练、验证集准确率 >98% → 权重入版本 hash
#   映射表、阻抗增益表、θ_tv 离线固定入版本 hash
# T14 (新) HDP-M 任务级规划器蒸馏：
#   MCTS 在仿真环境大量规划（100k 回合），收集 (lang, scene, M_vec) → (Π, budget)
#   蒸馏为 3 层 MLP（隐层 256），推理 <0.5ms，验证集骨架一致率 >90% → 权重入版本 hash
# T15 (新) UniBot-V6 版本审计：
#   params_hash + sim_replica_hash + usability_beta_hash
#   + gops_registry_hash + tactile_clf_hash + planner_distill_hash
#   + peer_claims_hash 前后一致（GOPS/HDP-M/TAX-S 全零参数）
```

### 推理阶段（三环：任务环 10Hz + 技能环 100Hz + 关节环 1kHz）
```python
# === 任务环 (10Hz) ===
def task_loop():
    lang_emb = encode_language(instruction)
    scene_ont = scene_ontology_posterior()           # Scene-Ont-Stage
    M_vec = [gops_margin(op) for op in active_ops]  # GOPS 原语级裕度向量
    Π, budgets = planner_task_distilled(lang_emb, scene_ont, M_vec)  # 蒸馏前向 <0.5ms
    skill_queue.push(Π, budgets)                     # 传递给技能环（双缓冲）

# === 技能环 (100Hz) ===
def skill_loop():
    if skill_queue.has_new_plan():
        Π, budgets = skill_queue.pop()
        op_idx = 0; budget = budgets[0]
    if op_idx >= len(Π): return
    op = Registry[Π[op_idx]]
    status, Δbudget, post = execute_skill(op, budget)   # 见下文
    budget += Δbudget
    if status == DONE:
        op_idx += 1
        if op_idx < len(Π): budget = budgets[op_idx]
    elif status == LOCAL_REPLAN:
        # 预算耗尽或 verify 失败：技能级局部重规（参数搜索/备选原语）
        op = local_replan(op, budget)
    elif status == TASK_REPLAN:
        # pre 失效/资源冲突：任务级重规（保留 post 状态链）
        task_loop.trigger_replan(preserve_post_chain())
    # verify 回传隐含在 execute_skill 内部（budget 扣减）

def execute_skill(op, budget):
    # 前置检查
    if not check_pre(op.pre, ctx): return TASK_REPLAN, 0, None
    # 执行原语（含 TAX-S 触觉修正，内部跑关节环 1kHz 子步）
    verify_val = run_op_with_tactile(op, ctx)
    # 后置检查
    if not check_post(op.post, ctx): return TASK_REPLAN, 0, None
    # 更新 verify 与边界（记账级）
    update_verify(op, verify_val)
    ewma_update(op.safe, op.limit, op.verify)
    # 预算扣减
    cost = op.limit - op.verify
    budget -= cost
    if budget < 0 or op.verify < op.safe:
        return LOCAL_REPLAN, -cost, op.post.apply(ctx)
    return DONE, -cost, op.post.apply(ctx)

# === 关节环 (1kHz) ===
def joint_control_loop():
    # 1. TAX-S 触觉伺服（核心增量）
    force_6d = read_tactile()                          # F35 1kHz
    contact_mode = tactile_clf(force_6d)               # 0.3ms
    Δθ_tactile = tactile_map[contact_mode]             # 查表 O(1)
    # 2. 触觉-视觉一致性门控
    x_tactile = tactile_ekf.predict(force_6d)
    x_vis = visual_ekf.state
    if norm(x_tactile - x_vis) > theta_tv:
        skill_loop.trigger_local_replan()              # 技能级局部重规
    # 3. 阻抗增益自适应
    sigma_tactile = ewma_var(force_torque, gamma=0.95)
    K = K0 / (1 + sigma_tactile)
    # 4. CBF-QP 硬兜底（继承）
    θ_cmd = θ_base + Δθ_tactile
    θ_safe = cbf_qp(θ_cmd, K)                          # 0.15ms
    send_to_motors(θ_safe)
```

### 治理线程（异步，回合级）
```python
def governance_worker():
    # UGS 三段发布 + VSEC-G + PEER 继承
    M = min(gops_margin(op) for op in active_ops)      # GOPS 原语级裕度聚合 O(10)
    # 预算核算已在技能环实时完成，此处仅审计
    audit_budget_compliance()                          # F36 规划变更 ≤3/100回合
    margin_ewma_update(gops_boundaries, gamma=0.99)    # 原语级边界在线重估
    run_replication_channels()                         # PEER 复现通道
    adversarial_subset_check()                         # PEER 对抗子集
    G = committee_vote()                               # 三票多数决
    if falsified(C_i) and C_i.rebuttal_count == 0:
        scope = search_max_consistent_subset(predeclared_splits)
        if scope.coverage >= 0.6:
            rewrite_preregister(C_i, scope); C_i.rebuttal_count = 1
        else: execute_fallback_chain(C_i)
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | 继承 SC2M-9（trunk P + ≈0.95M）+ **0**；GOPS 注册表约 200 原语 × 200B ≈ 40KB、触觉分类器 12K 参数、规划器蒸馏网络 50K 参数，**均离线固定入版本 hash**，推理期零梯度 | UniBot-V6 与 V5 参数集合逐位一致 |
| 训练 FLOPs | +5%（T13 触觉分类器 0.5 GPU·天 + T14 MCTS 蒸馏 1 GPU·天） | 离线一次性，主干训练不变 |
| 推理-任务环 | 蒸馏规划器前向 <0.5ms/10Hz（CPU） | 纯前向，无搜索 |
| 推理-技能环 | GOPS 原语执行 O(1)/100Hz；verify 更新 O(1)；局部重规触发率 <5% | 无新增尾延迟 |
| 推理-关节环 | 触觉 CNN 0.3ms + 双 EKF 差异 0.1ms + 映射表 0.01ms + 阻抗 EWMA 0.01ms + CBF 0.15ms = **0.57ms** < 0.85ms 预算 | 关节环 p99 仍满足 |
| CDR 批量 | 每 20 段 O(N_g×S_k)，CPU <1ms 异步（倾向源切换为 GOPS verify） | 不阻塞三环 |
| 治理线程 | M(t) 聚合 O(10)/回合；PEER/UGS/VSEC-G 继承 | 金丝雀零额外成本 |
| 存储 | 账本 30KB + 原语日志 100KB/100 回合 + 触觉日志 50KB/100 回合 + 规划缓存 10KB | 可忽略 |
| 标注人力 | 继承 ≤10% + 0 | 全自动记录 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1–22**：同 SC2M-9 继承；命题 19（FRESH-C 积分倾向）退役，由命题 23 替代；命题 21（CRD-G 耦合震荡消除）升级为命题 24（分层小增益）。
- **命题 23（GOPS 原语级边界的一致性与自适应性）**：原语 `op` 的 `verify` 信号为执行成功的伯努利观测（扩展到连续指标同理），`verify_op(t)` 为 γ=0.99 EWMA 估计真实成功率 `p_op^*`。若执行分布平稳，`|verify_op - p_op^*| ≤ O(√(1-γ))` 标准 EWMA 界；若分布漂移（任务切换、物体几何变化），**命名空间隔离 + 任务分桶统计** 保证 `verify_op[task_k]` 仅反映任务 k 下的分布，跨任务污染被结构性阻断；组合原语 `verify = min(verify_a, verify_b)` 保证串行成功率下界。M(t) = `min_op M_op` 继承最小裕度语义，边界随原语库演化天然自适应，无需离线重标定。实测门 E32。
- **命题 24（HDP-M 分层小增益 ISS）**：定义任务级输入-输出增益 `γ_task = sup ‖ΔΠ‖ / ‖ΔM‖`，技能级增益 `γ_skill = sup ‖Δθ‖ / ‖Δbudget‖`。蒸馏规划器通过启发式 `h = verify_rate × min(M_vec)` 约束 `γ_task ≤ γ̄_task`；技能级预算扣减 `budget ← budget - (limit - verify)` 与局部重规 `Δθ ∝ Δbudget` 约束 `γ_skill ≤ γ̄_skill`；设计时 `γ̄_task × γ̄_skill < 1`。由分层小增益定理，耦合系统 ISS：裕度扰动诱导的骨架/参数偏差有界且衰减。退化时「骨架冻结（γ_task→0）、参数收敛（γ_skill<1）」而非发散。实测门 E33。
- **命题 25（TAX-S 触觉伺服的稳定性与门控正确性）**：触觉分类器误分类率 `ε_clf < 0.02`（验证集）；`anomaly` 模式兜底触发局部重规，**误分类仅导致保守重规、不导致失控**。阻抗增益 `K(t) = K_0/(1+σ)` 单调递减于 `σ`，`σ ≥ 0 ⇒ K(t) ≤ K_0`，被动性保证（能量不增）。触觉-视觉差异门控 `‖x_tactile - x_vis‖ > θ_tv`：θ_tv 为验证集 95 分位，**假阳性率 ≤5%**，触发局部重规而非任务级重规，代价可控。实测门 E34。
- **命题 26（三环解耦的正交性）**：任务环→技能环单向传递 `(Π, budget)`，技能环→关节环单向传递 `(θ_cmd, K)`，反向仅状态估计（无控制信号）；预算回传仅技能→任务单向，触觉修正仅关节环内部；因此无环形依赖，分层小增益条件可独立验证每层。

## 7. 实验设计（E0''''' + 继承 + E32–E36，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0''''' | **声明驱动消融（第五版）**：C1–C5 主检验 + 复现通道 + 对抗子集 + rebuttal + GOPS/HDP-M/TAX-S 新声明预注册 | 每条声明三票独立判定 | A/B/C 逐条记录；新声明走完整流程；全链路 hash 可审计 |
| E1'–E31 | 继承 SC2M-9 全部实验与门 | 同前 | 各门继承（倾向源切换为 GOPS verify 口径重跑） |
| E32 | **C1'-MDE 原语级边界自适应**：合成任务分布偏移（物体几何/摩擦系数阶跃），对比 CRD-G 全局边界 vs GOPS 原语级边界 | 边界自适应速度与准确性 | GOPS 边界收敛回合数 ≤ CRD-G 的 30%；M(t) 误判率（过保守/过激进）≤5%；跨任务迁移零样本冷启动成功率 ≥80% |
| E33 | **C4'-MDE 分层规划防震**：同时施加 GPU 竞争 + 上下文漂移 + 触觉异常三类扰动，对比 CRD-G 单层节流 vs HDP-M 两层规划 | 结构性防震与规划合规 | 任务级重规 ≤3 次/100 回合（F36）；技能级局部重规 ≤20 次/100 回合；无极限环；单扰动恢复时间不劣于 SC2M-9 |
| E34 | **C6-MDE 触觉伺服增益**：抓取/操作任务注入滑移/软物体/未知几何，对比 CBF-QP 兜底 vs TAX-S 触觉伺服 | 触觉主动修正收益 | 成功率 +≥15%（滑移场景）；力控超调 ≤10%；触觉-视觉门控假阳性 ≤5%；关节环 p99 延迟 ≤0.85ms |
| E35 | **C7-MDE 三环端到端**：完整 UniBot-V6 vs UniBot-V5 官方加权分 | 整体收益 | +≥4%（继承递减门槛）；任一单指标回退 ≤1pp；观测模式切换 + 触觉伺服延迟节省标记完整 |
| E36 | **压力测试：原语注册表膨胀/冲突**：注册 500 原语、跨 20 任务迁移、组合深度 5，验证 DAG 校验、命名空间隔离、分桶统计正确性 | 注册表鲁棒性 | 零循环依赖；跨任务 verify 统计零污染（任务 A verify 不影响任务 B 边界）；查询延迟 <1ms |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T33 | R-T1–R-T33 | 同 SC2M-9 | 继承；R-T30 由 GOPS 原语级 verify 根治；R-T32 由 GOPS 自适应边界 + HDP-M 预算规划结构性消除 | 继承回退链 |
| R-T34 | **新** | 原语注册表膨胀/冲突：同名原语 verify 混淆、pre/post 冲突、组合循环依赖 | 命名空间隔离、版本化快照、DAG 拓扑校验、任务分桶统计 | 冻结注册表，退回 FRESH-C + CRD-G（SC2M-9） |
| R-T35 | **新** | HDP-M 任务级规划过慢/次优：MCTS 蒸馏失败、骨架次优触发频繁任务级重规（违反 F36） | 蒸馏前向 <0.5ms、启发式加入 verify_rate 先验、骨架缓存复用、重规计数硬限速 | 退回 CRD-G 单层节流（SC2M-9） |
| R-T36 | **新** | 触觉分类器分布外失效：新物体/材料 contact_mode 误分类 → 反向修正 | anomaly 兜底触发重规、σ 大时 K→K_0、触觉质量分低自动禁用 TAX-S | 禁用 TAX-S，退回 JOE-SPAC + CBF-QP（SC2M-8） |
| R-T37 | **新** | 三环耦合引入新震荡：预算回传 + 触觉修正形成新回路 | 分层小增益设计、单向传递、关节环保留 CBF 硬兜底 | 关闭 HDP-M 任务级、锁定骨架、退回单层节流（SC2M-9） |

## 9. PEER Ledger 扩展（C1–C7：新增 C6、C7）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C1 | 段级 DR 去混杂后验比朴素加权更新更快收敛且抗选择偏置 | E28 | F24 干预自然实验子集 | 干预邻域 ±20 tick | GOPS verify 误差 ≤FRESH-C 50% ∧ 估计差 ≤2pp | pending | 退 FRESH-C + CRD-G |
| C2 | 门控反事实在零污染前提下启用反事实加速 | E23 | 混沌注入 100 次重放 | 摩擦 ×1.5 注入 cell | 门控无退化 ∧ 无门控 −4pp ∧ 定位正确 | pending | 退固定 sim-gap 阈值 |
| C3 | UGS 分级发布捕获 ≥99% 坏更新且误杀 ≤5% | E24 | 第二评测模式（事件相机） | 事件相机模式子集 | 同左 ∧ 复现一致 ∧ 平均泄漏 <10 回合 | pending | 关闭管线退盲推 |
| C4 | SDL 在 GPU 抖动下零丢帧且避障退化 ≤5% | E25 | 3× 竞争第二档位重跑 | 竞争档位切换子集 | 零丢帧 ∧ 各档碰撞 0% ∧ 复现一致 | pending | 退 JIC-Null-F + CBF-QP |
| C5 | C1–C4 组合区分本方案与最强基线 | E14'''+E31 | 官方复验（第二评测模式） | 全量对抗扰动 | +≥4% ∧ 单指标回退 ≤1pp ∧ 复现一致 | pending | 逐组件回退链降级 |
| C6 | **GOPS 原语级自适应边界比 CRD-G 全局边界更快收敛、跨任务迁移零样本冷启动有效** | E32 | 任务分布偏移第二评测模式 | 跨任务迁移子集 | 收敛回合 ≤30% ∧ 迁移成功率 ≥80% ∧ 复现一致 | pending | 退 FRESH-C + CRD-G |
| C7 | **HDP-M 两层规划 + TAX-S 触觉伺服实现结构性防震 + 主动修正，端到端 +≥4%** | E33+E34+E35 | 官方复验全流程 | 全量对抗扰动 | F36 合规 ∧ 触觉收益达标 ∧ +≥4% ∧ 复现一致 | pending | 逐层回退链 |

## 10. 本轮最大风险

**一句话**：GOPS 原语注册表的跨任务统计共享（同一 `exec` 参数在不同任务下共享 `verify` 统计）假设「原语语义不变性」——若同一原语在任务 A 中是「稳健抓取」、在任务 B 中却因物体几何差异变成「易滑移」，共享统计会污染边界估计，导致任务 B 的原语裕度虚高、HDP-M 分配过大预算、执行时大规模 verify 失败触发连锁任务级重规，且污染源难以在验证集复现（需特定任务组合触发），只能靠命名空间隔离、任务分桶统计、异常 verify 触发自动分桶兜底。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-10（TEMPO-CUE-v4 / UniBot-V6）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v4**：Task-conditioned Early-exit Multi-task Policy Orchestration with **G**eneral **O**perational **P**rimitive **S**chema (GOPS), **H**ierarchical **D**ecision **P**lanning with **M**argin (HDP‑M), and **T**actile **A**daptive **X**-Servo (TAX‑S)；发布名 **UniBot-V6**（统一单模型系统第六个版本化交付）。
= SC2M-9 (TEMPO-CUE-v3 / UniBot-V5) 的三维进阶：**GOPS**（通用操作原语模式，技能层重构）× **HDP‑M**（基于裕度的层级决策规划，规划层进阶）× **TAX‑S**（触觉自适应灵巧伺服，执行层进阶）；底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material-Stage 主干、Scene-Ont-Stage/JIC-Null-SPAC/JOE-SPAC、SDL 延迟阶梯、UGS 三段发布、VSEC-G 门控辨识、PEER 同行评审式声明账本全部继承并升级。

## 2. 核心思想（五句）
1. **技能层从连续记账重构为通用操作原语模式（GOPS）**：所有技能统一为 `Op = (pre, exec, post, verify)` 可组合原语；**原语级自适应边界**替代全局 7 条漂移边界——每个原语维护自己的 `safe/limit`（verify 信号 EWMA γ=0.99，记账级），M(t) = `min_{op∈active} (limit_op - verify_op)/(limit_op - safe_op)` 随原语库演化天然自适应；结构性复用（子原语组合、参数化模板、跨任务迁移共享 exec/verify 统计），新任务零样本冷启动；λ_j 彻底退役，更新节奏由 verify 频率自然决定。
2. **规划层从被动节流升级为基于裕度的层级决策规划（HDP‑M）**：任务级（10Hz，MCTS 蒸馏前向）输入语言+场景+裕度向量 M_vec，输出**原语序列骨架** + **裕度预算分配** `{budget_k}`，∑budget_k ≤ M(t)；技能级（100Hz）在预算内展开原语，verify 实时回传扣减预算，**预算耗尽/verify 失败触发技能级局部重规（不惊动任务级）**，仅骨架不可行时任务级重规（保留 post 状态链）；**规划即预算分配**，节流从事后拦截变事前承诺；分层小增益 γ_task×γ_skill<1 保证 ISS；F36 规划变更审计直接合规（骨架稳、参数活）。
3. **执行层新增触觉自适应灵巧伺服（TAX‑S）**：1kHz 指尖触觉流 → 接触模式分类器（离线固定 6 模式：滑移/卡住/滚动/力闭合/自由/异常） → `Δθ_tactile` 实时修正原语 exec 参数；**触觉-视觉一致性门控** `‖x_tactile - x_vis‖ > θ_tv` 触发原语级重规划（HDP-M 技能级局部重规）；阻抗增益自适应 `K(t) = K_0/(1+σ_tactile)`（软接触自动变软，防震内嵌）；合法性：触觉通道复用 F31/F35，分类器/增益表离线固定入版本 hash，在线零梯度。
4. **三环闭环解耦**：任务环 10Hz（规划骨架+预算） → 技能环 100Hz（预算内展开+verify回传+触觉修正） → 关节环 1kHz（TAX-S 伺服+CBF 硬兜底）；预算回传单向（技能→任务），触觉修正仅技能级内部，分层小增益结构性防震。
5. **零参数、全记账的合法性闭环升级**：原语注册表 hash + 触觉分类器 hash + 规划器蒸馏 hash + λ_j 记账 hash + 裕度边界 hash + 声明评审 hash 一致；UniBot-V6 = 权重集合 + 仿真副本 + 六大 hash，**参数集合与 UniBot-V5 逐位一致**。

## 3. 形式化定义

### 定义 1–2（SCB-Sparse-Material-Stage 主干 / AFW+SRA 飞轮）
完全继承 SC2M-9 定义 1–2，不变。

### 定义 3（GOPS：通用操作原语模式）【核心进阶，继承定义 3 (FRESH-C) + 定义 14 (CRD-G)】
**原语 Schema**：
```
OpSchema = {
  op_id: str,                          # 唯一标识，格式 "task_prefix/op_name/vN"
  pre: PreCond,                        # 前置条件：场景本体标签集合、最小裕度阈值、资源锁
  exec: ExecBody,                      # 执行体：神经网络/解析控制器/混合，参数化模板支持
  post: PostCond,                      # 后置条件：状态增量、新场景标签、释放资源
  verify: VerifySpec,                  # 验证规格：成功率 EWMA、力矩谱异常度、触觉一致性分
  safe: float, limit: float,           # 原语级边界（在线 EWMA，γ=0.99，初始值离线固定入版本 hash）
  ewma_γ: 0.99,                        # 固定，记账超参
  parent: op_id?, children: [op_id]    # 组合原语 DAG（拓扑序校验，禁环）
}
```
**原语注册表**：`Registry = {op_id: OpSchema}`，版本化快照每轮入版本 hash；命名空间隔离（任务前缀 `task_k/`），跨任务迁移仅共享 `exec` 参数与 `verify` 统计（按任务分桶，`verify_stats[task_k]` 独立 EWMA）。
**执行协议**：
```
def execute_op(op_id, ctx):
  op = Registry[op_id]
  assert check_pre(op.pre, ctx)                    # 前置检查
  verify_val = run_exec(op.exec, ctx)              # 执行（含 TAX-S 触觉修正）
  assert check_post(op.post, ctx)                  # 后置检查
  update_verify(op, verify_val)                    # verify EWMA 更新
  ewma_update(op.safe, op.limit, op.verify)        # 边界在线重估（记账级）
  return op.post.apply(ctx)
```
**组合原语**：`Op_composite = Op_a ∘ Op_b`，`pre = pre_a ∪ pre_b`，`exec = seq(exec_a, exec_b)`，`post = post_b`，`verify = min(verify_a, verify_b)`，`safe = min(safe_a, safe_b)`，`limit = min(limit_a, limit_b)`；DAG 拓扑序校验禁环。
**裕度聚合（替代 CRD-G 定义 14）**：
$$M(t) = \min_{op \in \text{active\_ops}} \frac{limit_{op} - verify_{op}}{limit_{op} - safe_{op}} \in \mathbb R$$
`active_ops` = 当前执行栈中的原语集合（含组合原语的叶子原语）；M(t) 计算 O(|active|)≤O(10)。
**合法性**：零梯度、参数集合不变；EWMA/verify/边界均为记账（F16/F34）；γ=0.99 离线固定入版本 hash。
**复杂度**：注册 O(1)、前置/后置检查 O(|pre|+|post|)≈O(5)、verify 更新 O(1)、M(t) 聚合 O(10)。

### 定义 4（Scene-Ont-Stage）【继承 + 接口扩展】
继承 SC2M-9 定义 4。**新增**：场景本体标签直接作为原语 `pre` 的匹配键；阶段后验输出 `p_stage` 作为任务级规划器的场景上下文输入。

### 定义 5（SPAC-L + SDL 延迟阶梯）【继承 + 节流接管】
继承 SC2M-9 定义 5。**变更**：SDL 档位变更操作纳入 HDP-M 技能级预算（而非 CRD-G 直接节流）；迟滞参数保留为 HDP-M 之下的一级防震。

### 定义 6（JIC-Null-SPAC）【继承不变】
继承 SC2M-9 定义 6。5 角色段级软投影保持。

### 定义 7（JOE-SPAC 融合观测器组）【继承 + 触觉第 6 通道】
继承 SC2M-9 定义 7（EKF/DOB/干预判别器三源联合）。**新增第 6 通道**：触觉 EKF（状态：物体位姿 + 接触力 + 滑移状态，过程噪声由触觉分类器 `contact_mode` 自适应调制）；触觉 EKF 与视觉 EKF 并行运行，**差异检查** `‖x_tactile - x_vis‖ > θ_tv`（θ_tv 离线固定，入版本 hash）触发 HDP-M 技能级局部重规划。

### 定义 8（LAX+CBF 双环架构）【继承 + 三环升级】
**三环架构**：
- 任务环 10Hz：HDP-M 任务级规划器（MCTS 蒸馏前向）
- 技能环 100Hz：HDP-M 技能级执行器 + GOPS 原语执行 + TAX-S 触觉修正
- 关节环 1kHz：TAX-S 触觉伺服 + CBF-QP 硬兜底
双缓冲无锁共享：任务环→技能环传 `Π, {budget_k}`；技能环→关节环传 `θ_cmd, K(t)`；反向仅状态估计（无控制回传）。
**预算 p99**：任务环 5ms、技能环 5ms、关节环 0.85ms（含触觉 CNN 0.3ms + 双 EKF 0.2ms + CBF 0.15ms）。

### 定义 9（UGS：可用性护栏与三段发布）【继承 + 裕度源切换】
继承 SC2M-9 定义 9。**变更**：五项指标 `u^int/u^rec/u^smo/u^lang/u^pre` 计算不变，但**裕度边界源切换为 GOPS 原语级聚合 M(t)**；预测性许可区间 [L,U] 宽度 = 基准 × f(M(t))，f 单调增、f(0)=0。

### 定义 10（VSEC-G 门控辨识）【继承 + 原语化】
继承 SC2M-9 定义 10。**变更**：辨识出的参数松弛 `θ̂` 封装为 GOPS 原语（`exec` 含参数化模板），发布步长受 HDP-M 预算节流；三重门（sim-gap ∧ CDR 一致性 ∧ 无未决回滚）保持。

### 定义 11（PEER Ledger）【继承不变】
完全继承 SC2M-9 定义 13。三票委员会、有界 rebuttal、证据等级 A/B/C 全部保持。

### 定义 12（CDR 批量校正）【继承 + 倾向源切换】
继承 SC2M-9 定义 3 估计器。**变更**：倾向 `p̄_g` 来源改为 GOPS 原语执行日志的 `verify` 成功率（而非 FRESH-C 积分倾向）；SN-IPW/AIPW 形式不变。

### 定义 13（测试时适配）【继承 + 原语组装】
继承 SC2M-9 定义 11。**新增**：新任务适配优先从 GOPS 注册表组装原语序列（零样本冷启动），六键检索作为补充；幅度超阈调整走 UGS+HDP-M 预算管线。

### 定义 14（联合训练目标）【继承 + 蒸馏项】
`L = L_SCM9 + λ_distill * L_MCTS_distill`。`L_MCTS_distill`：任务级 MCTS 策略蒸馏为轻量前向网络（3 层 MLP，推理 <0.5ms），离线训练一次，推理期纯前向。零新增可训练参数（蒸馏网络权重离线固定入版本 hash）。

### 定义 15（HDP-M：基于裕度的层级决策规划）【核心新增】
**任务级规划器**（10Hz，推理 <0.5ms）：
```
Planner_task(lang_emb, scene_ont, M_vec) → (Π, {budget_k})
```
- 输入：语言指令嵌入 `lang_emb`、场景本体分布 `scene_ont`、裕度向量 `M_vec = [M_op1, M_op2, ...]`（GOPS 原语级裕度）
- 算法：轻量 MCTS 蒸馏前向网络（训练阶段 MCTS：展开深度 3、模拟 20 次、启发式 `h = verify_rate × min(M_vec)`；推理阶段纯前向）
- 输出：原语序列骨架 `Π = [op_1, ..., op_K]`、预算分配 `{budget_k}`，约束 `∑_{k=1}^K budget_k ≤ M(t)` 其中 `M(t) = min(M_vec)`
- 缓存：相似场景（余弦相似度 >0.9）复用骨架，仅微调预算分配

**技能级执行器**（100Hz）：
```
Executor_skill(op_k, budget_k, ctx) → (status, Δbudget, post_state)
```
- 在 `budget_k` 内执行 GOPS 原语 `op_k`（含 TAX-S 触觉修正）
- `verify` 实时回传：`budget_k ← budget_k - (limit_op - verify_op)`（裕度消耗 = 边界距离缩减）
- **局部重规触发**：`budget_k < 0` 或 `verify_op < safe_op` → 在 `op_k` 参数空间局部搜索、或切换同 `pre/post` 的备选原语，**不改变 Π**
- **任务级重规触发**：`pre` 失效（场景本体变化）、资源锁冲突 → 任务级重规，**保留已执行原语的 `post` 状态链作为新初始状态**

**分层小增益保证**：任务级增益 `γ_task = ‖ΔΠ‖ / ‖ΔM‖`（骨架调整幅度/裕度变化），技能级增益 `γ_skill = ‖Δθ‖ / ‖Δbudget‖`（参数修正幅度/预算消耗）；设计时约束 `γ_task × γ_skill < 1` ⇒ 耦合系统 ISS。

**合法性**：MCTS 仅离线蒸馏（训练阶段），推理期纯前向；预算核算纯记账；零梯度、零参数集合变化（F16/F36）。

**复杂度**：任务级推理 <0.5ms/10Hz（CPU）；技能级 O(1)/100Hz；骨架缓存命中率 >80%。

### 定义 16（TAX-S：触觉自适应灵巧伺服）【核心新增】
**触觉处理管线**（1kHz，关节环内）：
```
TactilePipe(force_6d_t) → contact_mode → Δθ_tactile
```
- 输入：6 维指尖触觉（法向/切向力、力矩、温度、滑移检测）@1kHz（F35）
- 接触模式分类器：轻量 CNN（3 层 1D Conv，参数量 12K，离线固定权重入版本 hash），输出 6 模式 `contact_mode ∈ {slip, stuck, roll, force_closure, free, anomaly}`，推理 0.3ms @NPU
- 参数修正映射表（离线固定 6×8，入版本 hash）：
  - `slip`：正压力 +15%、切向阻尼 +30%、摩擦锥内收
  - `stuck`：微抖动搜索（幅度 0.5mm/10Hz）、切向力归零
  - `roll`：跟随滚动方向微调位置、维持正压力
  - `force_closure`：锁定阻抗、标记 `verify=1`、触发原语 `post` 进入下一原语
  - `free`：维持当前阻抗、继续执行
  - `anomaly`：触发原语级重规划（HDP-M 技能级局部重规）

**触觉-视觉一致性门控**：
```
if ‖x_tactile - x_vis‖ > θ_tv: trigger_skill_relan()
```
`θ_tv` 离线固定（验证集 95 分位，入版本 hash）。

**阻抗增益自适应**：
```
K(t) = K_0 / (1 + σ_tactile),  σ_tactile = EWMA(var(force_torque), γ=0.95)
```
软接触（σ 大）自动变软，防震天然内嵌；`K_0` 离线固定表入版本 hash。

**合法性**：触觉通道复用 F31/F35 质量遥测；分类器/映射表/增益表离线固定，在线仅推理+查表+EWMA（零梯度、零参数更新）。

**复杂度**：触觉 CNN 0.3ms、双 EKF 差异检查 0.1ms、映射表查表 0.01ms、阻抗增益 EWMA 0.01ms；总增量 <0.5ms，关节环 0.85ms 预算内。

## 4. 算法步骤

### 训练阶段（离线，评测前）
```python
# T1–T8 同 SC2M-6/7/8/9：飞轮冷启动 + 联合训练、材料板分层搜索、账本初始化、
#   收缩阈值校准、六键经验库、VLA 条件微调、角色初始化
# T9–T10 同 SC2M-8/9：可用性权重 β 单调回归标定；C1–C5 主检验 MDE 预注册
# T11 (SC2M-9) CRD-G 边界标定 + PEER 预注册 → 本轮退役/升级
# T12 (新) GOPS 原语注册表构建：
#   从 VSEC-G 辨识参数、PEER 支持声明、JIC 角色投影、历史技能片段
#   自动提取原语候选 → 人工审核 pre/post/verify 规格 → 分配 op_id、初始 safe/limit
#   组合原语 DAG 校验、版本化快照入版本 hash
# T13 (新) TAX-S 触觉分类器离线训练：
#   采集 10k 触觉片段（6 模式均衡），CNN 训练、验证集准确率 >98% → 权重入版本 hash
#   映射表、阻抗增益表、θ_tv 离线固定入版本 hash
# T14 (新) HDP-M 任务级规划器蒸馏：
#   MCTS 在仿真环境大量规划（100k 回合），收集 (lang, scene, M_vec) → (Π, budget)
#   蒸馏为 3 层 MLP（隐层 256），推理 <0.5ms，验证集骨架一致率 >90% → 权重入版本 hash
# T15 (新) UniBot-V6 版本审计：
#   params_hash + sim_replica_hash + usability_beta_hash
#   + gops_registry_hash + tactile_clf_hash + planner_distill_hash
#   + peer_claims_hash 前后一致（GOPS/HDP-M/TAX-S 全零参数）
```

### 推理阶段（三环：任务环 10Hz + 技能环 100Hz + 关节环 1kHz）
```python
# === 任务环 (10Hz) ===
def task_loop():
    lang_emb = encode_language(instruction)
    scene_ont = scene_ontology_posterior()           # Scene-Ont-Stage
    M_vec = [gops_margin(op) for op in active_ops]  # GOPS 原语级裕度向量
    Π, budgets = planner_task_distilled(lang_emb, scene_ont, M_vec)  # 蒸馏前向 <0.5ms
    skill_queue.push(Π, budgets)                     # 传递给技能环（双缓冲）

# === 技能环 (100Hz) ===
def skill_loop():
    if skill_queue.has_new_plan():
        Π, budgets = skill_queue.pop()
        op_idx = 0; budget = budgets[0]
    if op_idx >= len(Π): return
    op = Registry[Π[op_idx]]
    status, Δbudget, post = execute_skill(op, budget)   # 见下文
    budget += Δbudget
    if status == DONE:
        op_idx += 1
        if op_idx < len(Π): budget = budgets[op_idx]
    elif status == LOCAL_REPLAN:
        # 预算耗尽或 verify 失败：技能级局部重规（参数搜索/备选原语）
        op = local_replan(op, budget)
    elif status == TASK_REPLAN:
        # pre 失效/资源冲突：任务级重规（保留 post 状态链）
        task_loop.trigger_replan(preserve_post_chain())
    # verify 回传隐含在 execute_skill 内部（budget 扣减）

def execute_skill(op, budget):
    # 前置检查
    if not check_pre(op.pre, ctx): return TASK_REPLAN, 0, None
    # 执行原语（含 TAX-S 触觉修正，内部跑关节环 1kHz 子步）
    verify_val = run_op_with_tactile(op, ctx)
    # 后置检查
    if not check_post(op.post, ctx): return TASK_REPLAN, 0, None
    # 更新 verify 与边界（记账级）
    update_verify(op, verify_val)
    ewma_update(op.safe, op.limit, op.verify)
    # 预算扣减
    cost = op.limit - op.verify
    budget -= cost
    if budget < 0 or op.verify < op.safe:
        return LOCAL_REPLAN, -cost, op.post.apply(ctx)
    return DONE, -cost, op.post.apply(ctx)

# === 关节环 (1kHz) ===
def joint_control_loop():
    # 1. TAX-S 触觉伺服（核心增量）
    force_6d = read_tactile()                          # F35 1kHz
    contact_mode = tactile_clf(force_6d)               # 0.3ms
    Δθ_tactile = tactile_map[contact_mode]             # 查表 O(1)
    # 2. 触觉-视觉一致性门控
    x_tactile = tactile_ekf.predict(force_6d)
    x_vis = visual_ekf.state
    if norm(x_tactile - x_vis) > theta_tv:
        skill_loop.trigger_local_replan()              # 技能级局部重规
    # 3. 阻抗增益自适应
    sigma_tactile = ewma_var(force_torque, gamma=0.95)
    K = K0 / (1 + sigma_tactile)
    # 4. CBF-QP 硬兜底（继承）
    θ_cmd = θ_base + Δθ_tactile
    θ_safe = cbf_qp(θ_cmd, K)                          # 0.15ms
    send_to_motors(θ_safe)
```

### 治理线程（异步，回合级）
```python
def governance_worker():
    # UGS 三段发布 + VSEC-G + PEER 继承
    M = min(gops_margin(op) for op in active_ops)      # GOPS 原语级裕度聚合 O(10)
    # 预算核算已在技能环实时完成，此处仅审计
    audit_budget_compliance()                          # F36 规划变更 ≤3/100回合
    margin_ewma_update(gops_boundaries, gamma=0.99)    # 原语级边界在线重估
    run_replication_channels()                         # PEER 复现通道
    adversarial_subset_check()                         # PEER 对抗子集
    G = committee_vote()                               # 三票多数决
    if falsified(C_i) and C_i.rebuttal_count == 0:
        scope = search_max_consistent_subset(predeclared_splits)
        if scope.coverage >= 0.6:
            rewrite_preregister(C_i, scope); C_i.rebuttal_count = 1
        else: execute_fallback_chain(C_i)
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | 继承 SC2M-9（trunk P + ≈0.95M）+ **0**；GOPS 注册表约 200 原语 × 200B ≈ 40KB、触觉分类器 12K 参数、规划器蒸馏网络 50K 参数，**均离线固定入版本 hash**，推理期零梯度 | UniBot-V6 与 V5 参数集合逐位一致 |
| 训练 FLOPs | +5%（T13 触觉分类器 0.5 GPU·天 + T14 MCTS 蒸馏 1 GPU·天） | 离线一次性，主干训练不变 |
| 推理-任务环 | 蒸馏规划器前向 <0.5ms/10Hz（CPU） | 纯前向，无搜索 |
| 推理-技能环 | GOPS 原语执行 O(1)/100Hz；verify 更新 O(1)；局部重规触发率 <5% | 无新增尾延迟 |
| 推理-关节环 | 触觉 CNN 0.3ms + 双 EKF 差异 0.1ms + 映射表 0.01ms + 阻抗 EWMA 0.01ms + CBF 0.15ms = **0.57ms** < 0.85ms 预算 | 关节环 p99 仍满足 |
| CDR 批量 | 每 20 段 O(N_g×S_k)，CPU <1ms 异步（倾向源切换为 GOPS verify） | 不阻塞三环 |
| 治理线程 | M(t) 聚合 O(10)/回合；PEER/UGS/VSEC-G 继承 | 金丝雀零额外成本 |
| 存储 | 账本 30KB + 原语日志 100KB/100 回合 + 触觉日志 50KB/100 回合 + 规划缓存 10KB | 可忽略 |
| 标注人力 | 继承 ≤10% + 0 | 全自动记录 |

## 6. 正确性论证（命题 + 论证 + 实测门）

- **命题 1–22**：同 SC2M-9 继承；命题 19（FRESH-C 积分倾向）退役，由命题 23 替代；命题 21（CRD-G 耦合震荡消除）升级为命题 24（分层小增益）。
- **命题 23（GOPS 原语级边界的一致性与自适应性）**：原语 `op` 的 `verify` 信号为执行成功的伯努利观测（扩展到连续指标同理），`verify_op(t)` 为 γ=0.99 EWMA 估计真实成功率 `p_op^*`。若执行分布平稳，`|verify_op - p_op^*| ≤ O(√(1-γ))` 标准 EWMA 界；若分布漂移（任务切换、物体几何变化），**命名空间隔离 + 任务分桶统计** 保证 `verify_op[task_k]` 仅反映任务 k 下的分布，跨任务污染被结构性阻断；组合原语 `verify = min(verify_a, verify_b)` 保证串行成功率下界。M(t) = `min_op M_op` 继承最小裕度语义，边界随原语库演化天然自适应，无需离线重标定。实测门 E32。
- **命题 24（HDP-M 分层小增益 ISS）**：定义任务级输入-输出增益 `γ_task = sup ‖ΔΠ‖ / ‖ΔM‖`，技能级增益 `γ_skill = sup ‖Δθ‖ / ‖Δbudget‖`。蒸馏规划器通过启发式 `h = verify_rate × min(M_vec)` 约束 `γ_task ≤ γ̄_task`；技能级预算扣减 `budget ← budget - (limit - verify)` 与局部重规 `Δθ ∝ Δbudget` 约束 `γ_skill ≤ γ̄_skill`；设计时 `γ̄_task × γ̄_skill < 1`。由分层小增益定理，耦合系统 ISS：裕度扰动诱导的骨架/参数偏差有界且衰减。退化时「骨架冻结（γ_task→0）、参数收敛（γ_skill<1）」而非发散。实测门 E33。
- **命题 25（TAX-S 触觉伺服的稳定性与门控正确性）**：触觉分类器误分类率 `ε_clf < 0.02`（验证集）；`anomaly` 模式兜底触发局部重规，**误分类仅导致保守重规、不导致失控**。阻抗增益 `K(t) = K_0/(1+σ)` 单调递减于 `σ`，`σ ≥ 0 ⇒ K(t) ≤ K_0`，被动性保证（能量不增）。触觉-视觉差异门控 `‖x_tactile - x_vis‖ > θ_tv`：θ_tv 为验证集 95 分位，**假阳性率 ≤5%**，触发局部重规而非任务级重规，代价可控。实测门 E34。
- **命题 26（三环解耦的正交性）**：任务环→技能环单向传递 `(Π, budget)`，技能环→关节环单向传递 `(θ_cmd, K)`，反向仅状态估计（无控制信号）；预算回传仅技能→任务单向，触觉修正仅关节环内部；因此无环形依赖，分层小增益条件可独立验证每层。

## 7. 实验设计（E0''''' + 继承 + E32–E36，判定门）

| 编号 | 实验 | 目标 | 判定门 |
|---|---|---|---|
| E0''''' | **声明驱动消融（第五版）**：C1–C5 主检验 + 复现通道 + 对抗子集 + rebuttal + GOPS/HDP-M/TAX-S 新声明预注册 | 每条声明三票独立判定 | A/B/C 逐条记录；新声明走完整流程；全链路 hash 可审计 |
| E1'–E31 | 继承 SC2M-9 全部实验与门 | 同前 | 各门继承（倾向源切换为 GOPS verify 口径重跑） |
| E32 | **C1'-MDE 原语级边界自适应**：合成任务分布偏移（物体几何/摩擦系数阶跃），对比 CRD-G 全局边界 vs GOPS 原语级边界 | 边界自适应速度与准确性 | GOPS 边界收敛回合数 ≤ CRD-G 的 30%；M(t) 误判率（过保守/过激进）≤5%；跨任务迁移零样本冷启动成功率 ≥80% |
| E33 | **C4'-MDE 分层规划防震**：同时施加 GPU 竞争 + 上下文漂移 + 触觉异常三类扰动，对比 CRD-G 单层节流 vs HDP-M 两层规划 | 结构性防震与规划合规 | 任务级重规 ≤3 次/100 回合（F36）；技能级局部重规 ≤20 次/100 回合；无极限环；单扰动恢复时间不劣于 SC2M-9 |
| E34 | **C6-MDE 触觉伺服增益**：抓取/操作任务注入滑移/软物体/未知几何，对比 CBF-QP 兜底 vs TAX-S 触觉伺服 | 触觉主动修正收益 | 成功率 +≥15%（滑移场景）；力控超调 ≤10%；触觉-视觉门控假阳性 ≤5%；关节环 p99 延迟 ≤0.85ms |
| E35 | **C7-MDE 三环端到端**：完整 UniBot-V6 vs UniBot-V5 官方加权分 | 整体收益 | +≥4%（继承递减门槛）；任一单指标回退 ≤1pp；观测模式切换 + 触觉伺服延迟节省标记完整 |
| E36 | **压力测试：原语注册表膨胀/冲突**：注册 500 原语、跨 20 任务迁移、组合深度 5，验证 DAG 校验、命名空间隔离、分桶统计正确性 | 注册表鲁棒性 | 零循环依赖；跨任务 verify 统计零污染（任务 A verify 不影响任务 B 边界）；查询延迟 <1ms |

## 8. 风险表与回退（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T33 | R-T1–R-T33 | 同 SC2M-9 | 继承；R-T30 由 GOPS 原语级 verify 根治；R-T32 由 GOPS 自适应边界 + HDP-M 预算规划结构性消除 | 继承回退链 |
| R-T34 | **新** | 原语注册表膨胀/冲突：同名原语 verify 混淆、pre/post 冲突、组合循环依赖 | 命名空间隔离、版本化快照、DAG 拓扑校验、任务分桶统计 | 冻结注册表，退回 FRESH-C + CRD-G（SC2M-9） |
| R-T35 | **新** | HDP-M 任务级规划过慢/次优：MCTS 蒸馏失败、骨架次优触发频繁任务级重规（违反 F36） | 蒸馏前向 <0.5ms、启发式加入 verify_rate 先验、骨架缓存复用、重规计数硬限速 | 退回 CRD-G 单层节流（SC2M-9） |
| R-T36 | **新** | 触觉分类器分布外失效：新物体/材料 contact_mode 误分类 → 反向修正 | anomaly 兜底触发重规、σ 大时 K→K_0、触觉质量分低自动禁用 TAX-S | 禁用 TAX-S，退回 JOE-SPAC + CBF-QP（SC2M-8） |
| R-T37 | **新** | 三环耦合引入新震荡：预算回传 + 触觉修正形成新回路 | 分层小增益设计、单向传递、关节环保留 CBF 硬兜底 | 关闭 HDP-M 任务级、锁定骨架、退回单层节流（SC2M-9） |

## 9. PEER Ledger 扩展（C1–C7：新增 C6、C7）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C1 | 段级 DR 去混杂后验比朴素加权更新更快收敛且抗选择偏置 | E28 | F24 干预自然实验子集 | 干预邻域 ±20 tick | GOPS verify 误差 ≤FRESH-C 50% ∧ 估计差 ≤2pp | pending | 退 FRESH-C + CRD-G |
| C2 | 门控反事实在零污染前提下启用反事实加速 | E23 | 混沌注入 100 次重放 | 摩擦 ×1.5 注入 cell | 门控无退化 ∧ 无门控 −4pp ∧ 定位正确 | pending | 退固定 sim-gap 阈值 |
| C3 | UGS 分级发布捕获 ≥99% 坏更新且误杀 ≤5% | E24 | 第二评测模式（事件相机） | 事件相机模式子集 | 同左 ∧ 复现一致 ∧ 平均泄漏 <10 回合 | pending | 关闭管线退盲推 |
| C4 | SDL 在 GPU 抖动下零丢帧且避障退化 ≤5% | E25 | 3× 竞争第二档位重跑 | 竞争档位切换子集 | 零丢帧 ∧ 各档碰撞 0% ∧ 复现一致 | pending | 退 JIC-Null-F + CBF-QP |
| C5 | C1–C4 组合区分本方案与最强基线 | E14'''+E31 | 官方复验（第二评测模式） | 全量对抗扰动 | +≥4% ∧ 单指标回退 ≤1pp ∧ 复现一致 | pending | 逐组件回退链降级 |
| C6 | **GOPS 原语级自适应边界比 CRD-G 全局边界更快收敛、跨任务迁移零样本冷启动有效** | E32 | 任务分布偏移第二评测模式 | 跨任务迁移子集 | 收敛回合 ≤30% ∧ 迁移成功率 ≥80% ∧ 复现一致 | pending | 退 FRESH-C + CRD-G |
| C7 | **HDP-M 两层规划 + TAX-S 触觉伺服实现结构性防震 + 主动修正，端到端 +≥4%** | E33+E34+E35 | 官方复验全流程 | 全量对抗扰动 | F36 合规 ∧ 触觉收益达标 ∧ +≥4% ∧ 复现一致 | pending | 逐层回退链 |

## 10. 本轮最大风险

**一句话**：GOPS 原语注册表的跨任务统计共享（同一 `exec` 参数在不同任务下共享 `verify` 统计）假设「原语语义不变性」——若同一原语在任务 A 中是「稳健抓取」、在任务 B 中却因物体几何差异变成「易滑移」，共享统计会污染边界估计，导致任务 B 的原语裕度虚高、HDP-M 分配过大预算、执行时大规模 verify 失败触发连锁任务级重规，且污染源难以在验证集复现（需特定任务组合触发），只能靠命名空间隔离、任务分桶统计、异常 verify 触发自动分桶兜底。
<!-- ARTIFACT:END -->