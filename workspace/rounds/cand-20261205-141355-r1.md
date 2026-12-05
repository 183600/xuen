<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感循环 · 意图理解 / 中间件 / LoRA）· session r1 · 第 4 轮

**本轮随机灵感词**：意图理解、中间件、LoRA（任务模板标「第 1 轮」，按状态文件实际进度记为第 4 轮）
**上一轮基础**：SC2M-3 全量继承——地基（P-01–P-05 / P-07–P-09 / P-11）与 R3 三新件（P-12 SIG / P-13 AGC / P-14 CAS）规格不变。**灵感词复用规则**：意图理解为重复词（R3 已消费为 SIG）→ 本轮不重立项只深化（绑定置信度 κ 传播）；中间件与 LoRA 为新词 → 分别落地为 **P-15 AMP 动作中间件管线**（执行侧架构化，本轮押注）与 **P-16 LCL LoRA 分层条件化与冲突感知合并**（参数侧安全化），并立项两者与意图/预算的交叉产物 **P-17 SGP 得分贪心子目标调度**。本轮对 R3 的两处审查修正：CAS/AGC 调用次序公理化（安全末位）、P-10 归并为 P-16 组件。UB-G2 维持封存。

## 0. 赛事核实 v4（检索日期：2026-12-05，同日复核；★ = 本轮新增或更新）

| # | 已核实事实 | 来源 |
|---|---|---|
| F1–F12 | 全部承第 3 轮核实（不重复列表）；F2 唯一动态：排行榜/Runs 页仍「Coming Soon」，无公开成绩 | 承想法区 R3 §0 |
| ★F13 | **计分双通道确证**：官网参赛流程第 7 步明示「**成功率与步骤分自动计算，结果实时反映到排行榜**」（中英双语）→ 步骤分（每任务得分点满分 100）是显式、实时、独立于成功率的计分通道 → 「时间-分数权衡」成为合法且可计算的优化对象（P-17 的合法性锚点） | unibot.unitree.com challenges.html（本轮直抓复核） |
| ★F14 | 提交仓库无新 commit（最新 edd0a1c9，v2 @2026-08-21）；unifolm-wla 最新 commit 0a1aa87b @2026-09-29（data path/readme 更新），无新能力披露 | GitHub API（本轮复核） |

## 1. 赛制洞察 v4（洞察 1–6 承第 3 轮；新增）

7. **架构债随脚手架规模增长（本轮最重要洞察）**：R3 后脚手架已 5 层，但全部以「散件」挂接——R3 伪代码里 CAS 与 AGC 的调用次序未经审查（shield→aperture）；每加一层都要重新回答「谁先谁后 / 事件谁消费 / replay 能否复现」。若无形式化次序约束，**脚手架自身会成为失败源**（新中间件破坏旧中间件的安全裕度、仲裁环抖动、不可复现）。中间件灵感词的正确消费 = 把散件固化为带公理的管线，公理的验收标准是「新增层不需要重证明安全性」。
8. **步骤分显式化（F13）**：成功率与步骤分双通道实时计分 → 180s 内「先做哪个子目标、何时放弃」直接决定步骤分期望；多子目标（≈10/32）与长任务（13+ 步）存在分数洼地；这是意图（SIG）与预算（F6c）的天然交叉点。
9. **条件化的参数侧风险被 LoRA 灵感词照亮**：P-03 阶段②（地图/frontier token 注入）隐含「条件化可能伤基线」；合并部署（F6a 单模型）后干扰不可逆。LoRA 分层 + 门控残差条件化（GRC）把该风险变为**构造性为零**：门控关闭 ⟹ 与 stage-1 基线逐 bit 等价——条件化从「可能伤」变成「可证明不伤」。

## 2. 头部方案画像与瓶颈假设 v4

**画像 v4 = v3 + 裸 chunk 执行**：后处理仅有官方规范自带的归一/可选二值化（F9）；无跨块一致性处理、无延迟补偿、无次序化后处理栈；执行顺序由底座隐式决定、无预算感知；「提交→执行」延迟（F5 计入展示）无补偿。

瓶颈新增：
- **B11 chunk 边界不连续与延迟漂移**：自回归解码的 chunk 间首尾跳变 + 提交延迟相位滞后，在接触密集段（插孔/堆叠/悬挂）被放大；PicHungCup/PlugInEthernet 类任务直接受害。
- **B12 无时间-分数调度**：固定顺序执行至超时，尾部得分点整批落空；180s 对长任务是紧预算。
（B1–B10 承第 1–3 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-4）

- **中间件（词 2）→ P-15 AMP**：R3 的 CAS/AGC 已是「服务层确定性变换」，本轮将其与三个新件（CCM 跨块一致、LCM 延迟补偿、BPM 预算整形）统一为**动作中间件管线**：中间件 =（写通道所有权，变换，事件），四公理（A1 通道所有权/可交换、A2 安全末位、A3 事件单向、A4 上下文单调）。公理 A2 使安全证明一次完成：任何新中间件只要不占 arm 末位即可加入而不破坏安全性——这是脚手架可持续扩张的结构保证。同时修正 R3 次序：AGC 置于 CAS 之前（安全末位）。
- **LoRA（词 3）→ P-16 LCL**：参数分层 $\Theta=W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\Delta_c\}$；新增条件路径用**门控残差条件化 GRC**（$g_c$ 由条件存在性导出，条件缺席强制 g=0），既有层适配用条件 LoRA（rank≤16）；合并系数按子空间冲突度 $\kappa_c=\|U_{\rm task}^\top U_c\|_F^2/\min(r_{\rm task},r_c)$ 缩放（$\lambda_c=1-\kappa_c$）。P-10 的「权重合并」由此复兴为 LCL 的合并组件而非独立消融。部署单权重文件（F6a 合规），保留 λ=0/g=0 回退。
- **意图理解（词 1，重复词→深化）→ P-12 κ 传播 + P-17 SGP**：SIG 输出新增绑定置信度 $\kappa_t(v)$（定义 12），传播到三处：SGP 完成概率 $P_v=q_v\kappa_t(v)$、验证器重绑定门槛（κ<θ 不刷新，防干扰物诱骗）、归因日志。SGP（P-17）消费 F13 步骤分结构：每个子目标完成点按「分值×完成率 / p90 耗时」密度贪心装填剩余预算，放不进的子目标发 m9 剪枝事件（保已达成步骤分，跳转可完成得分点）——意图不仅说「做什么」，还说「什么值得做」。
- **统一命题（SC2M-4）**：SC2M-3 五层散件脚手架重组为**两条可组合管线 + 一个参数分层**——前置「意图-预算管线」（SIG+κ → SGP → BPM → GRC 条件化 VLA）与后置「动作中间件管线」（CCM → LCM → AGC → CAS 安全末位），由事件总线 m1–m9 与 VCR 仲裁闭环；参数侧 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$ 单权重合并部署。三灵感词各占一层：意图=前置语义源，中间件=执行形态，LoRA=参数形态。

## 4. 创新点清单（持续迭代 · 第 4 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-15 动作中间件管线 AMP：Action Middleware Pipeline（中间件）【本轮新增 · 本轮押注】
- **动机**：洞察 7 的架构债；B11 的两个新失败面（chunk 跳变、延迟漂移）恰是管线化后免费获得挂载点的中间件；R3 的 CAS/AGC 次序未经审查。
- **差异**：现有 VLA 服务栈对动作块要么裸执行、要么 ad-hoc 后处理（行为树/ROS 中间件作用于决策层而非动作块后处理）；本方案给后处理一个**公理化组合语义**（通道所有权/安全末位/事件单向/上下文单调），并新增 LCM（延迟补偿，直接响应 F5 延迟计入展示）与 CCM（跨块一致 + m8 事件）。
- **可行性**：高。全部确定性代码；CCM/LCM 各 <0.05ms；黄金 replay 回归基建（E11）复用 E8 框架。
- **资源**：0 GPU；1.5 人周（含 E11 基建）。
- **步骤**：① 注册器 + 通道所有权检查 + 事件总线；② CCM/LCM 实现 + m8/ρ8；③ R3 次序迁移（AGC→CAS）+ 黄金 replay 回归；④ E11 次序/开关矩阵。
- **风险**：通道泄漏（如 LCM 外推越出 arm 所有权）与平滑越界 → 注册器静态检查 + A2 幂等审查 + E11 对抗次序测试；回退：关闭非安全中间件退化为 R3 形态。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-16 LoRA 分层条件化与冲突感知合并 LCL（LoRA）【本轮新增】
- **动机**：洞察 9；P-03 阶段②的合并部署风险；P-10 复兴。
- **差异**：常见做法是条件化直接全参微调，或多 LoRA 运行时路由（后者违反 F6a）；本方案 = GRC 门控残差 + 条件 LoRA + 冲突缩放合并，**零门控等价是构造性事实**（命题 8-i），不是统计承诺。
- **可行性**：高。stage-2 冻结基座+task LoRA 只训条件路径，成本 < stage-1；κ 计算离线一次。
- **资源**：4×A100 ×2–3 天（stage-2）；2 人周。
- **步骤**：① stage-1 官方 LoRA 基线（P-03 阶段①产出复用）；② GRC 路径 + 条件 LoRA 训练（条件数据 = 演示自动标注：地图实例→token、抓取/放置事件→frontier）；③ κ 计算 + 合并 + E12 等价门；④ 条件增益 <3pp 则保留 λ=0 部署。
- **风险**：合并后条件增益被 κ 缩放吃掉 → E12 λ 扫描；σ 门控饱和失效 → sigmoid 输入钳制 + 饱和单测（E12-d）。
- **状态**：本轮立项。

### P-17 得分贪心子目标调度 SGP：Score-Greedy Pruning（意图×中间件交叉）【本轮新增】
- **动机**：洞察 8（F13 步骤分显式）+ B12；多子目标/长任务的分数洼地；F6c 180s 紧预算。
- **差异**：头部方案固定顺序执行至超时；本方案把子目标图当**背包**：密度 $\rho_v=w_v P_v/\hat T_v^{p90}$（$P_v=q_v\kappa_t(v)$），贪心装填剩余预算，放不进的子目标发 m9（保已达成步骤，跳转可完成得分点）。
- **可行性**：高。$\hat T_v$ 从 32k 演示统计 + 在线贝叶斯更新（正态共轭）；得分点-子目标映射表人工维护（32 任务，0.5 天双人复核）。
- **资源**：0 GPU；0.5 人周。
- **步骤**：① 得分点映射表 + $\hat T_v$ 统计；② SGP 实现（前置中间件，只改 ctx 不改 chunk）；③ E13 截断 replay；④ 白名单启用（先多子目标 10 任务）。
- **风险**：误剪枝（时间低估）→ p90 保守 + 白名单 + 低密度阈值；映射错误 → 双人复核 + m9 归因核对。
- **状态**：本轮立项。

### P-01…P-14 承接（关键增量摘录；完整规格见 R3 产物区）
- P-01 自标定 / P-02 BEV 地图 / P-04 增广 / P-05 飞轮 / P-07 服务 / P-09 OCG / P-11 运营学：**维持 R3 状态与深化点**（E8–E10/E-pivot 优先级不变）。
- **P-12 SIG（深化）**：输出加 $\kappa_t(v)$（定义 12）；结构/监督不变（<20M、事件切分、零人工）；消费方从 4 个增至 6 个（+SGP 完成概率、+重绑定门槛）。
- **P-13 AGC / P-14 CAS（归并）**：实现并入 P-15 注册表（AGC=grip 通道中间件、CAS=arm 通道安全末位）；规格、E8/E10、R3 押注理由全部维持；R3 的「CAS→AGC」次序经公理审查修正为「AGC→CAS」。
- **P-10（归并）**：不再单列消融，作为 P-16 的合并组件（task LoRA 冻结 + κ 缩放合并）；R3 降级理由仍然成立，但合并本身成为 GRC 部署的必要环节。

**修剪记录（第 4 轮）**：无删除项；P-10 从独立项降为 P-16 组件（记录保留）；P-13/P-14 实现归并 P-15（ID/规格/实验不变，仅次序公理化）；UB-G2 封存维持。本轮为「架构化+参数安全化」增量轮。

## 5. 形式化骨架（新增定义 10–12、命题 7–9；定义 1–9 与命题 1–6 承第 1–3 轮）

### 定义 10（动作中间件与管线公理）
动作块 $a=(\tau_1,\dots,\tau_{T_a})\in\mathcal A$，位形 $\tau=(\tau^{\rm arm},\tau^{\rm grip},\tau^{\rm pivot})$，通道集 $\mathcal D=\{\rm arm,grip,pivot\}$。中间件 $f=(W_f,T_f,E_f)$：写通道所有权 $W_f\subseteq\mathcal D$、变换 $T_f$（只写 $W_f$ 通道）、事件 $E_f$（append-only）。上下文 $C_t$（地图 $M_t$、$(G_s,\beta_t,\kappa_t)$、frontier、预算、前块尾 $\bar\tau_{t-1}$、执行延迟 $\hat d_t$、重试计数）。管线分两段：**前置段**（SGP→BPM，只写 ctx）→ VLA 生成 → **后置段**（CCM→LCM→AGC→CAS，写 chunk）。公理：
- **A1 通道所有权/可交换**：$W_f\cap W_g=\varnothing\Rightarrow f\circ g=g\circ f$；注册器强制同通道中间件构成全序且静态检查无未声明写入。
- **A2 安全末位**：arm 通道最后一个中间件必须是 CAS，其投影 $\Pi_{\mathcal C}$ 幂等（$\Pi\circ\Pi=\Pi$）且非扩张（$\mathrm{dmin}(\Pi(a)_\tau)\ge\mathrm{dmin}(a_\tau),\forall\tau$；截断分支严格成立，方位微偏分支经验成立，E11 验证）。
- **A3 事件单向**：中间件只 append 事件；VCR 仲裁仅在下一决策周期、管线入口之前重入（恢复宏生成新 chunk 再过全管线），不在管线中途改写——无反馈环抖动。
- **A4 上下文单调**：ctx 字段带时间戳/版本，只增不删；同一 $(C_0,\{obs\}_t)$ 重放输出确定——E11/E12 黄金回归的可复现性前提。

### 定义 11（GRC 门控残差条件化与 LoRA 分层合并）
参数分层 $\Theta=W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\Delta_c\}_{c\in\mathcal C}$，$\mathcal C=\{\rm map,frontier,objframe\}$：条件路径 $c$ 对既有层输出 $h$ 注入 $\tilde h=h+g_c\cdot P_{\theta_c}(h,z_c)$，门 $g_c=\sigma(w_c^\top\bar e_c)\in[0,1]$，条件缺席/关闭时**强制 $g_c=0$**；既有层进一步适配用条件 LoRA $\Delta_c$（rank≤16，与 $P_{\theta_c}$ 同训，训练时 $W_0,\Delta_{\rm task}$ 冻结）。部署合并 $\Theta_{\rm dep}=W_0+\Delta_{\rm task}+\sum_c\lambda_c\Delta_c$（$P_{\theta_c}$ 为显式模块原样并入），冲突度 $\kappa_c=\|U_{\rm task}^\top U_c\|_F^2/\min(r_{\rm task},r_c)\in[0,1]$（$U$ 为各 Δ 的 SVD 主子空间），$\lambda_c=1-\kappa_c$。

### 定义 12（绑定置信度与预算传播）
$\kappa_t(v)=p_\beta(\beta_t(v))\cdot\mathbb 1[\text{attributes 一致}(\beta_t(v),r_v)]$；传播：① SGP 完成概率 $P_v=q_v\cdot\kappa_t(v)$；② 验证器重绑定门槛：$\kappa_t(v^*)<\theta_{\rm bind}$ 时不刷新 β（保持旧绑定）；③ 归因日志字段。

### 命题 7（安全末位保持）
在 A1/A2 下 AMP 输出满足 $\forall\tau:\mathrm{FK}(\Phi(a)_\tau^{\rm arm})\cap\mathcal O_\tau=\varnothing$（含裕度）。证：注册器保证 arm 全序且 CAS 末位；后置段 arm 写者链以 Π 结束，grip 写者（AGC）与 arm 写者交换（A1）；Π 幂等 ⇒ 重试重放输出不变；Π 非扩张 ⇒ 截断不降低最小距离。故安全性是管线的**结构性质**，新增中间件（不占 arm 末位）无需重证。∎

### 命题 8（零门控等价与冲突缩放界）
(i) $g_c\equiv0\ \forall c\wedge\lambda_c=0\ \forall c\Rightarrow\Theta_{\rm dep}$ 与 stage-1 基线为同一函数（残差项恒零，构造性等价）。
(ii) $\forall x:\ \|(\sum_c\lambda_c\Delta_c)x\|\le\sum_c(1-\kappa_c)\|\Delta_c\|_2\|x\|$。
(iii) 推论：条件化净增益 > 0 当且仅当条件输入上的改善超过 $(1-\kappa)$-谱界级的无条件扰动；E12 直接实测两端。

### 命题 9（SGP 误剪枝上界）
剪 v 当且仅当 $\hat T_v^{p90}>B_t$ 或密度装填失败；设 $\hat T_v^{p90}$ 真值覆盖率 $\ge1-\alpha_v$，则误剪概率 $\le\alpha_v$，期望步骤分损失 $\le\sum_{v\in\text{剪}}w_v\alpha_v\le w_{\max}\sum_v\alpha_v$。取 $\alpha=0.1$（p90）、白名单启用、$w_{\max}\approx15$：单任务误剪损失上界 ≈1.5 分/子目标，而正确剪枝在截断预算下挽回整批尾部得分点（E13 实测）。

### 命题 1–6（承第 1–3 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益 $p'=p+(1-p)dbq-pf\varepsilon$（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡 $\rho^*=\delta/(q_s+\delta)\approx4.8\%$（P-14）、AGC 接触安全（P-13）。均维持；命题 3 的 $d$ 新增 m8 事件源（CCM），命题 5/6 的实证计划不变。

## 6. 本轮最大风险

**一句话**：AMP 与 LCL 的全部增量押在「组合正确性」这一单点上——若存在未被发现的通道泄漏（如 LCM 速度外推越出 arm 所有权、GRC 门控在 σ 饱和区失效），安全末位与零门控等价同时失效且难以被普通 replay 暴露；因此 E11 必须包含「对抗次序」与「门控饱和」两类针对性破坏测试，所有中间件保持独立开关（逐件回退到 R3 形态），并在拿到 §5 条款原文（F6 闸门）前不启动任何条件数据的训练侧使用。

## 7. 外部信息来源（检索日期：2026-12-05，同日复核）

1. UniBot 官网 challenges.html（本轮直抓复核：32 任务/32k episodes/169h、参赛七步、★成功率+步骤分实时计分）
2. 规则手册 §1–§2.2（承第 2 轮核实；§2.3–§6 仍未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. UnifoLM-WLA-1.0（承前：github.com/unitreerobotics/unifolm-wla + HF UnifoLM-WLA-1.0-Base；★GitHub API 复核最新 commit 0a1aa87b @2026-09-29）
4. UNICALIB（承前）：https://github.com/unitreerobotics/uni_calib
5. 数据集合集/数据卡（承前）：HF collections unibot-v1-challenge-dataset / unifolm-g1-dex1-diversemanip-dataset / unifolm-vla-0
6. ★ unibot_submission GitHub API（最新 commit edd0a1c9 @2026-08-21，无新 commit）
7. 外部检索通道：承 R3 结论（r.jina.ai 401、搜索引擎零命中），本轮未再投入
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R4 产物：SC2M-4 = SC2M-3 ⊕ AMP ⊕ LCL/GRC ⊕ SGP（两条可组合管线 + 参数分层）

> **灵感循环**：意图理解 / 中间件 / LoRA（session r1 · 第 4 轮）
> **算法名称**：SC2M-4（SC2M-3 的架构化增量：地基、SIG/AGC/CAS 规格不变，执行形态公理化重组）
> **核心思想**：把 R3 的五层散件脚手架重组为**两条带公理的可组合管线**——前置「意图-预算管线」（SIG+κ → SGP 得分贪心 → BPM 预算整形 → GRC 条件化 VLA）与后置「动作中间件管线」（CCM → LCM → AGC → CAS 安全末位），事件总线 m1–m9 经 VCR 仲裁闭环；参数侧 LoRA 分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$，GRC 零门控等价使条件化对基线**构造性无伤**，冲突缩放合并保单权重合规。三灵感词各占一层：意图=语义源、中间件=执行形态、LoRA=参数形态。
> **对接赛事**：Unitree UniBot-V1。本轮新核实：F13 成功率+步骤分双通道实时计分（SGP 合法性锚点）；F14 提交仓库无新 commit。来源见想法区 §0/§7。

---

## 0. 赛事事实 → 设计决策映射（第 4 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| ★F13：成功率与步骤分双通道实时计分 | P-17 SGP：子目标背包化、剪枝保步骤分；E13 截断 replay 验证 |
| F5：延迟计入展示；F9：官方后处理仅归一/二值化 | P-15 LCM 延迟补偿 + CCM 跨块一致（B11 靶面；头部画像 = 裸 chunk 执行） |
| F8/F9：官方底座/后处理同源开源（基座同质化承 R3） | 差异化继续压在脚手架层；本轮 = 架构化（AMP）+ 参数安全化（LCL） |
| F6a：单模型 | P-16 单权重合并 + λ=0/g=0 回退；AMP 为确定性服务层，无涉 |
| F6c：180s + F1/F13：得分点结构 | BPM 预算整形 + SGP 剪枝的时间-分数权衡 |
| F10：UNICALIB URDF | CAS FK 复用（承 R3）；LCM 的 EE 速度估计亦用其 FK 链 |

## 1. 系统总览（SC2M-4）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 × 180s）
   │  obs: 4×RGB(头立体+双腕) + 双臂 7-DOF + EE pose + 夹爪(1ch 连续 5.5–0.0) + lower_body[15] + language
   ▼
┌───────────────────── 选手服务器（单基座 + 双管线脚手架 · 单模型合规） ─────────────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                   │
│  [A] 自标定与典范化（reset 1–2s）        [B] 感知闭环 10Hz → M_t(+attributes/obb/宽度/方位) │
│  [I] SIG 意图头 → (G_s, β_t, κ_t, frontier)                           〔R3+R4 κ 扩容〕     │
│  ┌─────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ───────────┐                    │
│  │ [P-f] SGP 得分贪心剪枝(m9) → BPM 预算整形(速度缩放/止损预判)         │   〔本轮新增〕      │
│  └─────────────────────────┬─────────────────────────────────────────┘                    │
│                            ▼                                                               │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径(map/frontier/对象系)         〔R3+R4 GRC 化〕    │
│      → chunk(T_a=16, 相对 EE 位姿)                                                         │
│  ┌─────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ──────────┐                    │
│  │ [P-a] CCM 跨块一致(m8) → LCM 延迟补偿 → AGC 孔径(m7) → CAS 屏蔽(m6) │   〔本轮新增〕      │
│  │       （AGC=P-13、CAS=P-14 原件归并；CAS 强制末位）                  │                    │
│  └─────────────────────────┬─────────────────────────────────────────┘                    │
│                            ▼                                                               │
│  [H] VCR 验证器：m1–m9 → 滞回仲裁 → 恢复宏 ρ1..ρ8（下周期管线入口重入）  〔R2–R4 扩容〕     │
└────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]（E-pivot 辨识前保守均值）
   ▼
```

## 2. 模块规格

### 模块 P（新增）：AMP 管线与中间件注册表
**注册契约**：每个中间件声明（写通道 $W_f$，变换 $T_f$，事件 $E_f$）；注册器静态检查——同通道全序、无未声明写入（A1）、arm 末位必须是 CAS（A2）、事件只 append（A3）、ctx 只增（A4）。违反即拒绝启动（fail-fast）。

**前置段**：
| 中间件 | 写通道 | 作用 | 事件 | 成本 |
|---|---|---|---|---|
| SGP（P-17） | ctx.frontier | 子目标密度贪心装填（F13 步骤分）；放不下→剪枝 | m9（含被剪子目标与理由） | <0.1ms |
| BPM | ctx.speed / 止损 | 剩余预算→速度缩放 + 止损预判（m5 前置化） | — | O(1) |

**后置段**（固定次序 CCM→LCM→AGC→CAS）：
| 中间件 | 写通道 | 作用 | 事件 | 成本 |
|---|---|---|---|---|
| CCM | arm | 跨块首尾一致：gap>θ_smooth 限幅平滑；gap>θ_disc 记 m8 | m8 | <0.05ms |
| LCM | arm | 延迟外推补偿：shift_ee(v̂·d̂)，位移限幅 2cm | — | <0.05ms |
| AGC（P-13） | grip | 宽度→孔径预整形/限速闭合；滑移堵转检出 | m7 | <0.1ms |
| CAS（P-14） | arm(末位) | FK→胶囊 SDF 前向检查；截断/方位微偏投影 | m6 | <1ms |

**与 R3 的关系**：AGC/CAS 规格不变，仅次序公理化（R3 的 shield→aperture 修正为 aperture→shield，安全末位）；CCM/LCM/BPM/SGP 为净新增；E11 黄金 replay 基建复用 E8 框架。

### 模块 L（新增）：LCL/GRC
| 项 | 规格 |
|---|---|
| 参数分层 | $W_0$（冻结）⊕ $\Delta_{\rm task}$（stage-1 官方 LoRA r=64，冻结）⊕ 条件路径 $\{P_{\theta_c}\}$（GRC 新投影小头）⊕ $\{\Delta_c\}$（条件 LoRA r≤16 挂既有 cross-attn Q/K/V） |
| GRC | $\tilde h=h+g_c\cdot P_{\theta_c}(h,z_c)$，$g_c=\sigma(w_c^\top\bar e_c)$；条件缺席强制 g=0（零门控等价，命题 8-i） |
| 训练 | stage-2 只训 $\{P_{\theta_c},\Delta_c\}$（冻结 W0+Δ_task）；条件数据=演示自动标注（地图实例→token、抓取/放置事件→frontier）；4×A100 ×2–3 天 |
| 合并 | $\Theta_{\rm dep}=W_0+\Delta_{\rm task}+\sum_c(1-\kappa_c)\Delta_c$；$\kappa_c$=SVD 子空间重叠（离线一次）；单权重文件部署（F6a 合规） |
| 等价门 | g=0/λ=0 部署 vs stage-1：1k episode 动作 L2<1e-6、success 差=0（E12）；不过门不合并 |
| 回退 | λ=0/g=0 ≡ stage-1 基线（构造性）；条件增益 <3pp → 保留基线部署，GRC 路径存档 |

### 模块 I'：SIG 深化（κ 传播）
输出加 $\kappa_t(v)$（定义 12）；消费方 6 个：VLA frontier token、验证器子目标化、ρ1/ρ4 重定目标、止损粒度、**SGP 完成概率**、**重绑定门槛**。监督与结构不变（<20M、事件切分、零人工）。

### 模块 H'：VCR 扩容
失败库 m1–m9：新增 **m8 chunk 自不一致**（CCM 检出）→ **ρ8 降温度重采样一次**（防抖动上限 1 次/10s）；**m9 剪枝记录**（SGP，非失败，进归因）。m4 重绑定加 κ 门槛；m6/m7 承 R3。滞回仲裁不变；ρ8 受 A3 约束在下周期重入。

### 模块 C'/F'
C：底座与训练承 R3（WLA-Base + 32k LoRA + DiverseManip stage-0），条件化实现改为 GRC（模块 L）。F：180s 计时贯穿；BPM 消费其剩余预算；E-pivot 维持。

## 3. 伪代码（管线执行器 / GRC 训练合并 / SGP / 主策略）

```python
# ===== 后置动作中间件管线（模块 P-a；公理在注册期静态保证）=====
class ActionMiddlewarePipeline:
    def __init__(self, urdf, stats):
        self.stages = [CcmSmoother(theta_smooth=0.02, theta_disc=0.05),   # arm
                       LcmCompensator(v_hist=5, max_shift=0.02),          # arm
                       ApertureCtl.from_stats(stats),                     # grip (P-13)
                       CollisionShield(urdf, margin=0.02)]                # arm, 强制末位 (P-14)
        check_ownership(self.stages)   # fail-fast：A1 通道全序 + A2 arm 末位=CAS

    def run(self, chunk, ctx):
        events = []
        for f in self.stages:
            chunk, ev = f(chunk, ctx)          # A4：ctx 更新带版本，只增不删
            events += ev                       # A3：只 append，不中途仲裁
        return chunk, events                   # 输出已过安全末位（命题 7）

class CcmSmoother:                             # 跨块一致（B11）
    def __call__(self, chunk, ctx):
        gap = norm(chunk[0].arm - ctx.prev_tail.arm)
        ev = ["m8"] if gap > self.theta_disc else []
        if gap > self.theta_smooth:
            chunk.arm = slerp(ctx.prev_tail.arm, chunk.arm, lam=0.5)  # 限幅，arm 通道
        return chunk, ev                       # m8 → ρ8 降温度重采样（≤1 次/10s）

class LcmCompensator:                          # 延迟补偿（F5/B11）
    def __call__(self, chunk, ctx):
        d = ctx.exec_latency.ema               # 提交→执行延迟（在线 EMA）
        v = ee_velocity(ctx.obs_pose_hist)     # FK 链差分估计，限幅
        return shift_ee(chunk, clip(v * d, max=self.max_shift)), []
```

```python
# ===== 前置意图-预算管线（模块 P-f）=====
def plan_front(ctx, sig_out, scores):          # SGP（P-17；F13 步骤分背包）
    B, kept = ctx.budget.remaining(), []
    for v in sorted(sig_out.open_nodes, key=lambda v: -density(v, scores)):
        t = ctx.time_est.p90(v)                # 演示统计 + 在线贝叶斯更新
        if t <= B:
            kept.append(v); B -= t
        else:
            ctx.events.append(("m9", v))       # 剪枝记录（归因）
    ctx.frontier = argmin_depth(kept)
    ctx.speed = speed_scale(B, ctx.time_est)   # BPM：预算→速度参数
    return ctx

# ===== LCL 训练与合并（模块 L，P-16）=====
def train_and_merge_lcl(W0, task_data, cond_data):
    d_task = lora_train(W0, task_data, r=64)                    # stage-1 官方路径
    grc, d_cond = grc_init(W0, d_task, conds=["map", "frontier", "objframe"])
    train_cond_only([grc, d_cond], freeze=[W0, d_task],         # stage-2 只训条件路径
                    data=cond_data, zero_gate_when_absent=True)
    k = {c: subspace_conflict(d_task, d_cond[c]) for c in conds}  # 离线一次
    W_dep = merge(W0, d_task,
                  {c: (1 - k[c]) * d_cond[c] for c in conds}, grc)
    assert zero_gate_equiv(W_dep, baseline(W0, d_task))          # E12 等价门 <1e-6
    return W_dep                                # 单权重文件（F6a 合规）
```

```python
class SC2M4Policy(SC2M3Policy):
    def get_action(self, obs):
        ctx = self.ctx()                                   # 统一上下文（A4 单调）
        M = self.maps[ctx.pid].latest()
        g = self.sig.update(obs.language, M)               # (G_s, β, κ, frontier)
        ctx = plan_front(ctx, g, self.scores[ctx.pid])     # 前置管线：SGP + BPM
        stage, mode, conf = self.verifier(M, obs, ctx)     # m1–m9（含 κ 门槛重绑定）
        if mode != "ok" and self._hyst_ok(stage, mode) \
           and ctx.retries[stage] < 2 and ctx.t_rem > 40:
            ctx.retries[stage] += 1
            chunk = self._recovery_chunk(mode, M, obs, ctx)   # ρ1..ρ8（下周期入口重入）
        else:
            chunk = self.vla.act(obs, M, ctx.frontier_token,
                                 speed=ctx.speed)          # GRC 条件化生成
        chunk, events = self.pipeline.run(chunk, ctx)      # CCM→LCM→AGC→CAS（安全末位）
        self.verifier.register(events)                     # m6/m7/m8 → 下轮仲裁（A3）
        return self._pack(chunk)
```

## 4. 形式化要点（定义 10–12、命题 7–9 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7 证明骨架（安全末位）**：注册器保证 arm 全序且 CAS 末位 → 后置段 arm 写者链以 Π 结束；Π 幂等 ⇒ 重试重放输出不变；Π 非扩张 ⇒ 截断不降低最小距离；AGC（grip）与 arm 写者交换（A1）→ 安全性是结构性质，新增中间件免重证。
- **命题 8（零门控等价）**：g≡0 ∧ λ≡0 → 残差项恒零，前向算子与 stage-1 相同 → 构造性逐 bit 等价；扰动界 $\|(\sum_c\lambda_c\Delta_c)x\|\le\sum_c(1-\kappa_c)\|\Delta_c\|_2\|x\|$。
- **命题 9（SGP）**：误剪期望损失 ≤ $w_{\max}\sum_v\alpha_v$（p90 覆盖率 1−α）；正确剪枝在截断预算下挽回整批尾部得分点。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| CCM / LCM | O(T_a·d_arm) 各 <0.05ms |
| AGC | O(T_a) 查表 <0.1ms |
| CAS | O(T_a·n_capsule·n_obs) <1ms |
| SGP | O(|V| log|V|) <0.1ms |
| GRC 推理 | 残差投影+门控，≤2% FLOPs 增量 |
| κ 冲突计算 | 离线一次 O(Σ_c r_c² d) |
| 管线合计 | <1.3ms/chunk（p99 150ms 预算内余量充足） |

## 5. 实验设计（E1–E7、E8–E10、E-pivot 承前；新增 E11–E13）

### E11 AMP 次序/开关矩阵（本轮第一优先级）
黄金 replay 集：32 任务各抽 ~30 episodes（≈1k）+ A_pose/A_int 扰动回放。矩阵：开关 2^4（CCM/LCM/AGC/CAS）× 次序 {公理序（CAS 末位），对抗序（CAS 置于 CCM/LCM 前）} × SGP 开/关。指标：Δsuccess、事件分布（m6–m9）、误拦截率、**安全违例数**（对抗序预期 >0 以实证公理必要性；公理序必须 =0）。判定门：公理序全组合违例=0 且 success ≥ R3 形态 −1pp 才合入；不过则逐件回退。

### E12 LCL 等价性与条件增益
(a) 等价门：g=0/λ=0 vs stage-1，1k episode 动作 L2<1e-6、success 差=0；(b) 条件增益：map/frontier 开 vs 关，5 任务（多物体 3 + 单物体 2）；(c) λ 扫描 {0, 0.5, 1, 1−κ}；(d) 门控饱和单测（g 输入偏置至 σ 饱和，残差仍受控）。判定门：等价门不过→修实现不合并；条件增益 <3pp→保留 λ=0 部署。

### E13 SGP 截断 replay
把演示/VCR 日志时间轴截到 {60, 90, 120, 150}s 重放：顺序执行 vs SGP 的步骤分期望；$\hat T_v$ p90 覆盖率校准；误剪率。判定门：120s 截断下步骤分优势 ≥5% 且误剪率 <2%；不过则白名单缩至超长任务（StackBowls/ConveyorSorting 等）试点。

### 承接
E8（CAS replay，ρ 分轴）、E9（SIG 绑定/顺序）、E10（AGC 小物体）、E5（m6–m9 事件统计）、E-pivot 不变；E8/E11 共用 replay 基建。

## 6. 资源预算（第 4 轮增量）

| 项 | 量 |
|---|---|
| AMP（CCM/LCM/BPM + 注册器 + 事件总线） | 0 GPU；1.5 人周（含 E11 黄金 replay 基建） |
| LCL/GRC（stage-2 训练 + κ + 合并） | 4×A100 ×2–3 天；2 人周 |
| SGP（映射表 + 统计 + 实现） | 0 GPU；0.5 人周 |
| SIG κ 头（深化） | 并入 P-12 原 1–2 GPU 天 |
| 推理延迟 | 管线 <1.3ms/chunk，p99 预算不变 |

## 7. 创新点状态表（跨轮维护 · 第 4 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | (ε_R,ε_t) 实测 + UNICALIB GT 对照 |
| P-02 | BEV 语义地图 | 深化 | 字段接口冻结 |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 阶段① 基线复现 → stage-2 GRC |
| P-04 | 3D 一致增广（+外部数据） | 立项 | A_int 原型 + DiverseManip 混入 |
| P-05 | 评测数据飞轮 | 条件启用 | §5 条款原文 |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot） | 立项 | E-pivot |
| P-08 | VCR（m1–m9, ρ1–ρ8） | 深化 | E5 + m8 事件统计 |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6 |
| P-10 | 权重合并 | **并入 P-16** | κ 合并即其组件 |
| P-11 | 竞赛运营学 | 立项 | E7 dry-run |
| P-12 | SIG（+κ 传播） | 深化 | 切分脚本 + E9 |
| P-13 | AGC | 深化（归并 P-15） | v0 挖掘 + E10 |
| P-14 | CAS | 深化（归并 P-15） | E8 |
| P-15 | AMP 动作中间件管线 | **本轮立项 · 押注** | 注册器 + E11 |
| P-16 | LCL/GRC LoRA 分层合并 | **本轮立项** | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | **本轮立项** | 映射表 + E13 |

## 8. 风险表（新增 R-V118–R-V120；R-V101–117 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V118 | 中间件通道泄漏/平滑破坏安全裕度（组合正确性失效） | 注册器静态检查 + A2 幂等审查 + E11 对抗次序测试 + 黄金 replay 单测 | 关闭非安全中间件，退化 R3 形态 |
| R-V119 | LCL 合并行为漂移 / 门控 σ 饱和失效 | 零门控构造性等价 + E12 等价门 + λ 保守缩放 + 饱和单测 | 部署 stage-1 基线（λ=0/g=0） |
| R-V120 | SGP 误剪枝或得分点映射错误 | p90 保守估计 + 每任务白名单 + 双人复核 + m9 归因 | 关闭剪枝（BPM 只做速度缩放） |
| （承）R-V114–117、R-V112 | 同 R3（CAS 白名单 / AGC 宽度噪声 / SIG 绑定错误 / 官方内建反噬 / §5 条款未核实） | 同 R3 | 同 R3 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-15 AMP 动作中间件管线**——它把 R3 押中的「脚手架差异化」从散件固化为有公理保证的组合架构（安全末位使新增层免证明、事件单向使仲裁无抖动、上下文单调使 replay 可复现），一次投入（0 GPU、1.5 人周）同时收获两个新失败面的免费修复（CCM 对 B11 跨块跳变、LCM 对 F5 延迟计入展示）和全部后续创新（含 P-16/P-17 及未来轮新层）的挂载点；次级押注 P-16：零门控等价把条件化从「可能伤基线」变成构造性不伤，是脚手架能否无伤叠加的参数侧保险。

## 10. 来源（检索日期 2026-12-05，同日复核）

1. https://unibot.unitree.com challenges.html（★成功率+步骤分实时计分复核）
2. 规则手册 §1–§2.2（承第 2 轮；§2.3–§6 仍未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. UnifoLM-WLA-1.0（承前：github.com/unitreerobotics/unifolm-wla + HF UnifoLM-WLA-1.0-Base；★GitHub API 复核 commit 0a1aa87b @2026-09-29）
4. UNICALIB（承前）：https://github.com/unitreerobotics/uni_calib
5. 数据集合集/数据卡（承前）：HF collections unibot-v1-challenge-dataset / unifolm-g1-dex1-diversemanip-dataset / unifolm-vla-0
6. ★ unibot_submission GitHub API（edd0a1c9 @2026-08-21，无新 commit）
7. 外部检索通道承 R3（失效），本轮未再投入
<!-- ARTIFACT:END -->