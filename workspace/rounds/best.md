<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 多端口部署 / 故障诊断 / 持续学习）· session r1 · 第 8 轮

**本轮随机灵感词**：多端口部署、故障诊断、持续学习（任务模板标「第 1 轮」，按状态文件实际进度记为第 8 轮）
**上一轮基础**：SC2M-7 全量继承——两条公理化管线（前置意图-预算 / 后置动作中间件 CCM→LCM→AGC→CAS 安全末位）、GRC 参数分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$、SGP'/BPM'、免疫层 DRG（P-18）/ 前瞻层 PHM（P-19）/ 恢复层 DRT（P-20）、资源三边界 + 信息三边界层 WBH（P-21，语义探针前置门未决）/ EIE（P-22）/ OAI（P-23，G5 门）/ UAD（P-24）/ SGV（P-25，R7 押注）/ CRM（P-26，G5 门）、零等价回退（命题 22）、地基 P-01–P-14 规格不变。**灵感词复用规则**：三词均新词各立一项；「多端口部署」与 P-11（竞赛运营学 + 部署面）同族但**不重开运营轴**（P-11 是流程学，增量轴立为「并发调度算法」）；「故障诊断」与 P-24 UAD 同族但 UAD 只到「检测」，增量轴立为「归因链」（检测→隔离→归因→路由）；「持续学习」与 P-26 CRM 同族但 CRM 是跨运行先验，增量轴立为「运行内演化」（零参数保守面 + 参数化 G6 封存）。本轮落地：多端口部署→**P-27 MPS 多端口 deadline 批调度**（并发边界层）；故障诊断→**P-28 FDX 贝叶斯故障归因**（因果边界层，**本轮押注**）；持续学习→**P-29 OAL 运行内在线适应**（演化边界层，零参数面先行 / 参数化 G6 封存）。**统一命题：SC2M-6 把空间/时间/数据三个资源边界变成决策变量；SC2M-7 把统计/符号/记忆三个信息边界变成决策变量；SC2M-8 再把并发（部署拓扑）、因果（诊断链深度）、演化（经验→条件延迟）三个系统边界变成决策变量——运行体生命周期的最后一层：部署时、运行中、演化中。** 本轮新增运行时组件依旧零 arm/grip 通道写入（MPS 调度请求不改动作内容、FDX 写归因路由、OAL 写条件 token/校准阈值）——命题 7 连续第四轮零重证。UB-G2 维持封存；新增 **G6 门**（单模型合规 × 运行内参数更新，OAL-c 专用，默认封存）。

## 0. 赛事核实 v8（2026-12-06 检索；F1–F31 承 2026-12-05 第 4–7 轮，不重复列表）

| # | 本轮新增/修正事实 | 来源 |
|---|---|---|
| F32 | **方法锚点三连命中**（cs.RO 近月）：① **Analysis of Multi-Client Inference Techniques for VLA Models（arXiv 2611.26944，2026-11-20）**——首次系统表征 VLA 多客户端服务的技术（batching / co-execution）在 latency/throughput/power/utilization 的权衡，指出 VLA serving 在推理间隙硬件闲置、推理中利用率不足；② 持续学习爆发窗：**PONIX**（pseudo-task-free continual adaptation of VLA，2026-12-01）、**SPARE**（stage-anchored primitive absorption for lifelong VLAs，2026-11-29）、**Compatibility-Conditioned Policy Preservation**（2026-11-28）、**LLM-Guided Compositional Continual Learning with Gated Low-Rank Experts**（2026-11-23）、DexScale（live-editable continual learning framework）；③ 故障诊断先例：**Energy-Based Fault Detection and Isolation（FDI）Framework**（2026-10-24）、**Safe Real-Time Active Fault Diagnosis via Differentiable Reachability**（2026-06-17）、MoE RL for Fault-Tolerant Locomotion（2026-06-24） | arXiv API（HTTPS），检索 2026-12-06 |
| F33 | **F25 修正（测量仪表故障）**：org 公开数据集实际 **262 件**、其中 **G1_Dex1×149**（单次 limit=1000 全量查询，2026-12-06）；**R7 的「100 件 / 58 个」为 API 默认 limit=100 分页截断的测量假象**（R7 检索命令未带全量分页参数）。G1_Dex1 首词去重 104 个任务名（含 DiverseManip/DualRobot/DisconnectEthernet 等非 32 挑战任务——公开库≠挑战 32 任务清单，覆盖对齐需按任务名映射）。新件抽查 G1_Dex1_Wipe_Table：gated=False、30fps、930 集/343,060 帧、4×RGB（head_stereo_l/r + wrist_l/r）+2×IR **schema 与 F26 逐字一致** | HF API（limit=1000 单次全量），检索 2026-12-06 |
| F34 | **第二个实质参赛者实证**：palontologist/unibot-muscle-memory（pushed 2026-10-09）——「UniBot **World** Challenge」submission；**looped-transformer motor policy（800,513 params）**，behavior cloning 于 **17/32 challenge task datasets**；**「served one process per robot port via run_server.py <N>」+ UNIBOT_CONTROL_SPACE=joint + UNIBOT_SUBMISSION_TOKEN=<token>**（官方模板明文接口：多端口分进程部署是提交协议的一部分）；**「proprioception + language only — no vision」「cannot observe where the objects are」**，自述 success near zero，靠**「bank partial step-score credit by replaying trajectory fragments」**拿步级底分；并引用官方任务描述：**「the challenge deliberately perturbs object poses and removes objects（each task's description lists these as generalization axes）」——泛化轴是官方任务描述的明文清单** | GitHub API（repo + README + MODEL.md 原文），检索 2026-12-06 |
| F35 | **owner 归属修正**：unibot_submission 实际为 **unitreerobotics/unibot_submission**（pushed 2026-08-21T14:23 未变——R7 记录的 @edd0a1c9 为 commit 哈希非 owner，沿用其哈希不变性）；uni_calib 实际为 **unitreerobotics/uni_calib**（release 2026-11-27 未变） | GitHub API search，检索 2026-12-06 |
| F36 | 官网 unibot.unitree.com 仍 HTTP 567 / 7.3KB WAF JS 挑战页——榜单无新信号（承 F22/F28：榜首 <30% 维持，榜单不可达） | curl，检索 2026-12-06 |

（无新增动态假设：规则手册 §2.3–§6 仍未获取——G5 合规闸门维持未决（P-05/P-23/P-26 共用）；**新增事实缺口 F-Δ1**：评测端并发时序未核（N 台是否同 tick 并发、每端口是否独立会话）——MPS 以 N(t) 在线观测自适应使其无害化；**新增事实缺口 F-Δ2**：步级部分计分的精确定义未核（F34 只实证其存在）——与规则手册 §3–§4 同批申请；**新增 G6 门**：运行内参数更新与单模型合规的边界未核——OAL-c 默认封存。）

## 1. 赛制洞察 v8（洞察 1–18 承第 6–7 轮；新增）

19. **多端口并发接入是评测协议的明文结构而非假设**：F34 实锤「one process per robot port via run_server.py <N>」——官方模板（unibot_submission Sections 1–6：policy interface / data format / workflow）本身就规定多端口服务，第二参赛者按端口分进程部署。由此推论：**部署拓扑是考纲的一部分**——轻量方案（0.8M）天然并发友好，重量级方案（F23 的 6.3B 单卡）在 N 路并发下有显存/算力挤压；VLA 多客户端 batching/co-execution 已有系统表征（F32①）——并发调度不是工程细节，是成功率等价物（chunk 迟到 = 执行抖动 = 步级分损失）。
20. **「步级部分计分」浮出水面**：F34 的「bank partial step-score credit by replaying trajectory fragments」实证评分含**步级部分分**——这解释了 0.8M 无视觉策略提交的理性（轨迹片段回放拿底分），也把 BPM'（预测止损）与 SGP（预算再分配）的盈亏平衡从「成功率 vs 预算」细化为**「步级边际分 vs 时间预算」**（承 P-14/P-19 框架，F-Δ2 申请精确定义）。轨迹片段回放是头部可见的保守策略；SC2M 的差异化空间仍在真实成功率——但止损数学现在有了实证锚。
21. **泛化轴从推断升级为明文**：F34 引官方任务描述「deliberately perturbs object poses and removes objects…listed as generalization axes」——R7 洞察 16 的「分布偏移考卷」从 5 类泛化的推断升级为**任务描述明文清单**；UAD（P-24）的保形校准对应官方明码考纲，事实强度 +1。
22. **持续学习正处于 VLA 爆发窗口但全部是「训练时终身学习」**：F32② 的四篇（PONIX/SPARE/Compatibility/Gated-LoRA-Experts）全部面向训练侧 lifelong adaptation——**评测时（test-time）的运行内适应是空白**，且评测时参数更新的合法性未明（G6）。SC2M-8 的 OAL 走「运行内经验检索 + 在线校准」零参数路线正好占据空白并绕开合规未明区；Gated Low-Rank Experts 与 GRC 分层（$W_0\oplus\Delta_{\rm task}$）同构——G6 若解封，路线图现成（Δ_task 的运行内热更新）。
23. **测量仪表本身会故障（F33 修正 F25）**：R7 的 100/58 是 API 分页截断假象——**跨轮事实必须连同测量方法一起继承**；本轮起所有计数类事实标注测量窗口（limit/offset/单次全量）。这是「故障诊断」的第一课应用于自身：诊断对象包括自己的测量管线。149 件 G1_Dex1 使 UAD 画像原型集与 SGV 绑定器的统计基础增强约 2.6 倍。

## 2. 头部方案画像与瓶颈假设 v8

**画像 v8 = v7 + 第二参赛者实证**：v7 画像（裸 chunk 执行 + 被动恢复 + 32k 演示原样微调 + metadata 默认 + pivot 恒零 + 6.3B 底座 LoRA 全量微调）新增双极实证：**重量级极**（F23：6.3B + LoRA，单卡 4090）与**轻量级极**（F34：0.8M looped-transformer，无视觉，按端口分进程，轨迹片段回放拿步级底分）。两极共同点：对 OOD/诊断/运行内演化均无显式机制；差异点在部署面——轻量极天然多端口友好，重量级极单卡装不下 N 份。
瓶颈新增：
- **B22 并发裸奔**：评测协议是多端口并发接入（F34），R6 模块 F 只有「per-port 隔离」的工程配置而无调度保证——N 路 10Hz 共享单卡推理时串行排队使第 k 路等待 (k−1)·T_inf，chunk 迟到 → 执行抖动 → 步级分损失（洞察 19/20）；重量级方案还叠加显存挤压。
- **B23 检测-恢复断层**：UAD（P-24）告警只有分值，消费者路由是静态映射（告警→①②③④全发）——同一分值下不同故障（干扰物入画 vs 标定漂移 vs 夹爪空闭合）需要不同恢复，静态路由产生恢复错配烧预算；F32③ 的 FDI 三段（检测→隔离→诊断）是标准结构，SC2M 只有第一段。
- **B24 运行内不演化**：DRT 实例记忆是运行内**结构化字段级**、CRM 是**跨运行**（G5 门后）——run 内 180s 的失败-重试循环中，重试不知道前次失败的嵌入级细节；UAD 阈值 run 内冻结；持续学习的评测时形态（F32② 爆发窗）完全未被利用。
（B1–B21 承第 1–7 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-8）

- **多端口部署（词 1）→ P-27 MPS 多端口 deadline 批调度（并发边界层）**：把「部署拓扑」变成决策变量。端口集 $P=\{p_1..p_N\}$（活跃数 $N(t)$ 在线观测——F-Δ1 无害化）；EDF 批调度：请求按 deadline 排序，批形成规则「最早 deadline 的 $b^*=\lfloor(D_{\rm eff}-T_0)/T_1\rfloor$ 个或等待窗 $w$ 到期」（定义 23）；充分条件 $w+T_{\inf}(\min(N,b^*))\le D_{\rm eff}$ ⟹ 零 miss（命题 23-i）；故障域隔离：单 worker 崩溃只影响其端口（supervisor 重启 + BPM' 溢出头安全 hold，命题 23-iii）；N=1 直通 ⟹ 与 SC2M-7 逐点相等（命题 23-iv）。批处理把 GPU 调用从 N 次/tick 减至 ⌈N/b*⌉ 次/tick——并发本身成为吞吐来源（洞察 19）。
- **故障诊断（词 2）→ P-28 FDX 贝叶斯故障归因（因果边界层，本轮押注）**：把「诊断链深度」变成决策变量。故障模式集 $\mathcal F=\{f_1..f_8,f_?\}$（干扰物/背景变化/标定漂移/夹爪空闭合/碰撞卡阻/掉落/人为干扰/传感器退化/未知占位）；证据向量 $e_t=(a^{\rm obs},a^{\rm act},a^{\rm evt},h^{\rm PHM},o^{\rm OCG},m_t)$ **零新增感知**（全复用 UAD 三通道 + PHM 特征 + OCG 事件 + m-event）；在线贝叶斯滤波 $\Pr(f_t{=}k|e_{1:t})\propto g_k(e_t)\sum_{k'}A_{k'k}\Pr(f_{t-1}{=}k')$（定义 24）；决策 = MAP + 置信门 $\theta_{\rm diag}$ + 未知类拒识 $\theta_{\rm unk}$；路由表 $f_k\to$（掩码提案/重标定/DRT 参数/冻结）。**对角占优启用门**（命题 24-iii）：混淆矩阵实测 $\sum_k\pi_k M_{kk}\ge\sum_k\pi_k\max_{j\ne k}M_{kj}$ 才启用——不占优即退回静态路由，**只增益不倒退**（与 R7 押注 SGV「只收紧不放松」同构）。EIE 的离线 d_t 三段归因与 FDX 在线归因形成交叉审计（不一致率 = 免费质量审计器）。关闭点：归因关闭 ⟹ UAD 静态路由（SC2M-7 行为）。
- **持续学习（词 3）→ P-29 OAL 运行内在线适应（演化边界层）**：把「经验→条件的延迟」从跨运行缩到运行内。零参数保守面：① 运行内经验库 $\mathcal E_r$（嵌入级 (φ(o),χ,ω,κ) 条目，入库门 $\kappa\ge\kappa_{\min}$ 防错误经验反噬），DRT 重试触发时余弦最近邻检索 → 经验提示 token $\psi_{\rm exp}$ 进 VLA 条件路径（承 CRM 检索条件先例通道）；② UAD 分相位阈值在线重校准（Beta 后验更新，在线保形标准结果）。时间尺度谱系补全：**DRT 实例（运行内结构化）→ OAL 经验（运行内嵌入级+条件化）→ CRM 先验（跨运行摘要）**——三层正交互补不重叠。参数化适应（运行内 LoRA 热更新）= OAL-c，G6 门默认封存（F32② 的 Gated Low-Rank Experts 保留为解封路线图）。关闭点：$\mathcal E=\varnothing$ ∧ 校准冻结 ⟹ 零等价。
- **统一命题（SC2M-8）**：SC2M-6 = 主链 + 三层 + 资源三边界（空间/时间/数据）；SC2M-7 = ⊕ 信息三边界（统计/符号/记忆）；SC2M-8 = ⊕ **系统三边界（并发：部署拓扑随 N(t) 自适应；因果：告警→归因→路由的链路深度；演化：经验→条件的延迟尺度）**。全部带零等价回退（N=1 直通 / 归因关闭 / $\mathcal E=\varnothing$∧校准冻结，命题 26 元命题）；新增组件全部零 arm/grip 通道写入（命题 7 连续第四轮零重证）。UB-G2 封存维持；G6 门新立（OAL-c 专用）。

## 3.1 灵感词细化与落地

### 痛点分析 → B22/B23/B24 的正交化解耦
三大瓶颈共享一个根源：运行体的「系统维度」未被形式化——并发只被当作工程配置（B22）、诊断只有第一段（B23）、演化只有跨运行一段（B24）。MPS 把并发形式化为带 deadline 界的调度问题（排队论 + EDF）；FDX 把诊断形式化为故障模式集上的贝叶斯滤波（HMM 标准结果 + 实测启用门）；OAL 把演化形式化为经验库检索与在线重校准（检索门 + 反噬界）。三者分别作用于生命周期三阶段（部署时/运行中/演化中），接口正交：MPS 调度的是推理请求（不改动作内容），FDX 消费的是 UAD 告警（写归因路由），OAL 写的是条件 token 与校准阈值——无共享写对象，无联合推理竞争（承 R-V130 的有序触发协议，本轮仅扩容消费者列表）。

### 价值对齐 → 协议明文与计分结构的正向对应
价值对齐三更新：(1) MPS 直接对应官方模板明文的多端口接口（F34：run_server.py <N> 是提交协议一部分）——并发调度不是「可能的加分项」而是「协议的显式要求」；(2) F34 实证步级部分计分（bank partial step-score credit）——BPM'/SGP 的止损与再分配数学从「成功率 vs 预算」细化为「步级边际分 vs 时间预算」（F-Δ2 申请精确定义后参数化）；(3) F34 引任务描述明文列出泛化轴（扰动位姿/移除物体）——UAD/SGV 的考纲对应从推断升级为明文，E21/E22 的价值强度 +1。三者均保持零等价回退：任何一层信息不足或门不过，SC2M-8 逐点退回 SC2M-7。

### 推理延迟 → 三组件的延迟边界与批调度的反直觉收益
运行时 10Hz 预算（每 tick ≤100ms）是硬约束。本轮延迟核算：(1) MPS 调度本体 O(N log N) <0.5ms/tick（N≤16 堆操作），批等待窗 $w\le$ 数 ms 且 N=1 时直通零开销——**批调度反而降低 per-tick GPU 占用**（N 次前向 → ⌈N/b*⌉ 次），是延迟面的反直觉收益；(2) FDX 仅告警时刻触发，O(K)/告警（K≤9 类向量运算）<0.5ms；(3) OAL 检索仅 DRT 重试时刻触发，M≤128 暴力余弦 <1ms；重校准 O(1) run 内事件触发。关键路径：UAD（≤3ms，承 R7）→ FDX（仅告警，<0.5ms）→ PHM → VCR → 动作选择，仍 <10ms/tick；经验提示 token 与谓词 token 同走条件路径不占常开（承 R7 SGV 先例）。

## 4. 创新点清单（持续迭代 · 第 8 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-27 MPS 多端口 deadline 批调度 MPS：Multi-Port Serving with deadline-aware batching（多端口部署）【本轮立项】
- **动机**：洞察 19；B22；F34 实锤评测协议是多端口分进程接入（run_server.py <N>），F32① 表征了 VLA 多客户端 batching/co-execution 的延迟-吞吐权衡——方法与需求双实证。
- **差异**：头部两极均无并发调度算法——轻量极（F34）按端口复制进程（0.8M 无所谓，6.3B 单卡装不下 N 份），重量极（F23）单卡全吞吐未提并发；R6 模块 F 只有 per-port 隔离的工程配置——MPS 把它升级为**带 deadline 界的形式化调度器**（EDF + 批形成规则 + 充分条件零 miss 证明），并把故障域隔离（worker 崩溃不传播）从运维经验升级为 supervisor 协议。
- **可行性**：高。T_inf(b) 单卡实测拟合（线性近似）；mock N 路回放压测零风险先行；N(t) 在线观测使并发度未知（F-Δ1）无害化。
- **资源**：1 人周 + 0 GPU 额外（复用现有推理服务实测 T_inf(b)）。
- **步骤**：① T_inf(b) 拟合（b∈{1,2,4,8,16} 实测）；② EDF 批调度器实现 + w* 扫描（E25）；③ supervisor 隔离协议（kill 演练）；④ N=1 直通 hash 等价抽查；⑤ 部署面接入 P-11 dry-run（E7 联测）。
- **风险**：评测端并发时序与假设不符（串行分时段 → 增益归零，但 mock 成本已沉没且直通等价无损）；批等待窗挤占 deadline（w* 扫描 + 充分条件门）；GPU 服务单点崩溃（全线降级缓存重放 + 安全 hold）。
- **状态**：本轮立项 · E25 压测先行。

### P-28 FDX 贝叶斯故障归因 FDX：Bayesian Fault Diagnosis & attribution（故障诊断）【本轮立项 · 本轮押注】
- **动机**：洞察 20/21；B23；UAD（P-24）已立项使证据源零成本可得；F32③ 的 FDI/active diagnosis 文献先例；EIE 离线归因（P-22）的特征工程可直接复用到在线。
- **差异**：UAD 回答「有没有问题」（检测），FDX 回答「是什么问题」（隔离+归因）——把 UAD 的静态全发消费者路由升级为**归因条件路由**：同一告警分值下干扰物入画→掩码提案、夹爪空闭合→DRT 差异化重试、标定漂移→P-01 重标定、人为干扰→冻结；**对角占优启用门**（命题 24-iii）使归因路由只在实测优于默认路由时启用——只增益不倒退；EIE（离线轮间归因）与 FDX（在线毫秒归因）交叉审计。
- **可行性**：高。证据向量零新增感知（UAD 三通道 + PHM + OCG + m-event 全现成）；故障段构造 = golden replay 标注 + 注入合成三件套（DRG/WMA-0-Dual 反事实/sim，全现成）；K≤9 类滤波 <0.5ms。
- **资源**：1.5 人周 + ≤0.5 GPU 天（故障段标注/估计/混淆矩阵实测）。
- **步骤**：① 9 类故障段构造与标注（golden replay + 注入合成）；② 似然 g_k / 转移 A / 先验 π 估计 + 后验校准；③ 混淆矩阵实测（对角占优门，E24）；④ 路由表接线（消费者 ①–④ + DRT + P-01 触发）；⑤ 归因路由 vs 静态路由端到端对照；⑥ 与 EIE 离线归因交叉审计（不一致率统计）。
- **风险**：故障模式集覆盖不足（真评测故障超出 9 类原型 → 未知类占位 + θ_unk 拒识退回默认路由）；先验/转移/似然估计偏差（golden replay 与真评测分布差异）；错误归因触发错误恢复（置信门 + 对角占优门 + 逐类回退）。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-29 OAL 运行内在线适应 OAL：Online Adaptation Layer（持续学习）【本轮立项 · 零参数面先行，OAL-c G6 封存】
- **动机**：洞察 22；B24；F32② 持续学习 VLA 爆发窗但全部训练侧——评测时运行内适应是空白；F34 实证步级部分计分使 run 内重试的边际价值可量化；CRM（P-26）先例的检索条件通道直接复用。
- **差异**：CRM 是跨运行先验摘要（G5 门后），DRT 是运行内结构化实例——OAL 补**运行内嵌入级经验**这一档：失败-重试循环的 (obs 嵌入, 动作摘要, 结局, 终审置信) 入库，重试时最近邻检索生成经验提示 token 条件化 VLA（DRT 改重试目标/参数，OAL 改 VLA 输入条件——通道正交）；外加 UAD 阈值在线重校准（Beta 后验，零参数）。**零参数设计绕开 G6 未明区**：不更新模型权重、不加载第二模型（经验 token 是条件输入、重校准只改阈值）。
- **可行性**：高。检索栈 = 嵌入器复用 OAI/UAD 栈 + 暴力余弦（M≤128 <1ms）；入库门用 VCR 终审置信（现成）；重校准数据 = 告警→终审反馈流（现成）。
- **资源**：1 人周 + 0 GPU。
- **步骤**：① 经验库结构与入库门实现（κ_min 校准）；② θ_sim 扫描 + 检索相关性实测（E26）；③ 经验提示 token 通道接线（复用 CRM 先例格式）；④ 在线重校准接线 + null 误报实测；⑤ OAL-c 路线图登记（Gated Low-Rank Experts 式 Δ_task 热更新，G6 解封后评估）。
- **风险**：检索条件化引入 VLA 输入分布偏移（θ_sim 硬门 + 反噬 ≤1pp 门，E26 实测）；错误经验反噬（入库门 κ_min + 终审置信过滤）；重校准过拟合 run 内噪声（Beta 先验收缩 + null 段实测）。
- **状态**：本轮立项 · 零参数面先行；OAL-c 条件封存（G6）。

### P-01…P-26 承接（关键增量摘录；完整规格见 R6/R7 产物区）
- **P-24 UAD（深化）**：分相位阈值 $(\tau_{\alpha,p})$ 由 OAL 在线重校准消费（运行内演化）；告警流成为 FDX 的主证据通道；掩码提案消费者不变。
- **P-19 PHM（深化）**：PHM 特征向量 $h^{\rm PHM}$ 兼作 FDX 证据通道（第 7 消费点：证据供给）；hazard 加权消费不变。
- **P-20 DRT（深化）**：重试触发时消费 OAL 经验提示（条件 token）+ FDX 归因（$f_4/f_5/f_6$ 类归因差异化重试参数）；方位∪位形∪CRM 先验不变。
- **P-22 EIE（深化）**：归因对象 +1——FDX 在线归因与 EIE 离线 d_t 归因的**交叉审计**（同一事件两种归因的不一致率 = FDX 免费质量审计器）；延迟核算 +MPS 调度与 OAL 检索事件。
- **P-11 运营学（深化）**：MPS 是其部署面的算法内核——E7 dry-run 增加多端口压测科目（E25 联测）。
- **P-01（深化）**：FDX 的 $f_3$（标定漂移）归因触发 P-01 在线重标定——诊断-标定闭环。
- **P-14/P-19（澄清）**：F34 实证步级部分计分后，BPM'/SGP 盈亏平衡参数待 F-Δ2（规则手册 §3–§4 精确定义）校准——框架不变，参数来源升级。
- **P-12 SIG（澄清）**：经验提示 token 与谓词 token 同走条件路径，接口正交不重立。
- 其余 P-02/P-03/P-05/P-07/P-08/P-09/P-13/P-15–P-18/P-21/P-23/P-25/P-26 维持 R7 状态（P-25 SGV 承 R7 押注进入 E22；P-26 CRM 承 G5 门 + E23-a 模拟先行）。

**修剪记录（第 8 轮）**：无删除；P-11（+算法内核）、P-19/P-20/P-22/P-24（消费点 +1）均为非破坏性修订（ID 保留，承 R4–R7 先例）。本轮为「系统边界打开」增量轮：并发、因果、演化三个正交边界；MPS/FDX/OAL 全部零动作通道写入。UB-G2 封存维持；G6 门新立（OAL-c 专用，默认封存）。

## 5. 形式化骨架（新增定义 23–25、命题 23–26；定义 1–22 与命题 1–22 承第 1–7 轮）

### 定义 23（多端口服务、EDF 批调度与故障域）
端口集 $P=\{p_1,\dots,p_N\}$（活跃连接数 $N(t)$ 在线观测）；tick 周期 $D=100$ms，中间件余量 $\delta_{\rm mid}$（承 R6 <1.5ms）与调度余量 $\delta_{\rm sched}$ ⟹ 有效推理截止 $D_{\rm eff}=D-\delta_{\rm mid}-\delta_{\rm sched}$；批前向延迟 $T_{\inf}(b)\approx T_0+T_1 b$（单卡实测线性拟合，$T_0$ 固定开销、$T_1$ 单样本增量）。EDF 批调度：请求按 deadline 最小堆排序；批形成规则：最早 deadline 请求的等待超过 $w$ 或堆深达 $b^*=\max(1,\lfloor(D_{\rm eff}-T_0)/T_1\rfloor)$ 即发批；请求 $r$ 完成延迟 $\ell(r)=w_{\rm wait}(r)+T_{\inf}(b)$。故障域：单端口 worker 崩溃由 supervisor 重启（≤5s）并进入安全 hold，不传播至其他端口。关闭点：$N=1$ 或调度关闭 ⟹ 直通单路。

### 定义 24（故障模式集、证据流与贝叶斯归因）
故障模式集 $\mathcal F=\{f_1,\dots,f_8,f_?\}$：$f_1$ 干扰物入画、$f_2$ 背景变化、$f_3$ 标定漂移、$f_4$ 夹爪空闭合、$f_5$ 碰撞/卡阻、$f_6$ 掉落、$f_7$ 人为干扰、$f_8$ 传感器退化（相机模糊/曝光——F30 focus detection 呼应）、$f_?$ 未知占位。证据向量 $e_t=(a^{\rm obs}_t,a^{\rm act}_t,a^{\rm evt}_t,h^{\rm PHM}_t,o^{\rm OCG}_t,m_t)$（UAD 三通道 + PHM 特征 + OCG 检测事件 + m-event，零新增感知）。观测似然 $g_k(e)$ 由 golden replay 标注故障段 + 注入合成估计；在线滤波 $\Pr(f_t{=}k|e_{1:t})\propto g_k(e_t)\sum_{k'}A_{k'k}\Pr(f_{t-1}{=}k')$（转移矩阵 $A$ 含故障持续/自愈/转换）。决策：$\hat f=\arg\max_k\Pr(f_t{=}k|e_{1:t})$，启用条件 = 后验 $\ge\theta_{\rm diag}$ 且 $\hat f\ne f_?$ 且 $\Pr(f_?)\le 1-\theta_{\rm unk}$；否则输出默认路由。路由表 $\rho:\mathcal F\to\{$掩码提案, 重标定, DRT 参数, 冻结重定位, 默认$\}$。关闭点：归因关闭 ⟹ UAD 静态路由。

### 定义 25（运行内经验库与在线重校准）
run 内经验库 $\mathcal E_r=\{(\phi(o_s),\chi_s,\omega_s,\kappa_s)\}_{s\le t}$（obs 嵌入 / 动作 chunk 摘要 / 结局事件 / VCR 终审置信），容量 $M_{\max}$（LRU）；入库门 $\kappa_s\ge\kappa_{\min}$（防错误经验反噬）。检索：DRT 重试触发时，余弦最近邻集 $\mathcal N_{\theta_{\rm sim}}(\phi(o_t))$ 非空 ⟹ 生成经验提示 token $\psi_{\rm exp}$ 进 VLA 条件路径（与 CRM/SGV 条件 token 同通道先例）。在线重校准：UAD 分相位阈值 $(\tau_{\alpha,p})_{p\in{\rm phases}}$ 依「告警→VCR 终审→确认/驳回」反馈做 Beta 后验更新 $\alpha_p$（先验 $\mathrm{Beta}(\alpha_0,\beta_0)$ 收缩防 run 内噪声过拟合）。关闭点：$\mathcal E=\varnothing$ ∧ 校准冻结。合法性：run 内内存对象不涉跨运行持久化（G5 不触）；零参数更新（G6 不触）。

### 命题 23（并发调度的 deadline 界、隔离性与退化等价）
(i) 确定性到达近似（各端口 tick 同步、每 tick 每端口至多一请求）下，充分条件 $w+T_{\inf}(\min(N,b^*))\le D_{\rm eff}$ ⟹ 全部端口零 miss；(ii) 过载（$N>b^*$）时 EDF 优先序下被延迟端口的 miss 比例 ≤ $1-b^*/N$，其 chunk 迟到由 BPM' 溢出头承接为安全 hold（承 P-15 安全末位，不产生不安全动作）；(iii) 故障域隔离：单 worker 崩溃的影响集合 = 其端口（supervisor 重启 ≤5s + 安全 hold），其余端口决策函数不变；(iv) 关闭点 $N=1$ ⟹ 调度器直通 ⟹ SC2M-8 与 SC2M-7 在该端口逐点相等。∎

### 命题 24（贝叶斯归因的保守性与对角占优启用门）
(i) 模型正确（$g,A,\pi$ 与真过程一致）时，MAP 归因错误率随证据长度指数衰减（HMM 滤波标准收敛结果）；(ii) 保守性：置信门保证后验不足即拒识走默认路由——错误归因率由混淆矩阵 $M$（归因 $k$、实际 $j$）实测控制，不作无据断言；(iii) **对角占优启用门**：归因路由的期望恢复成功率 ≥ 默认路由的充分条件为 $\sum_k\pi_k M_{kk}\ge\sum_k\pi_k\max_{j\ne k}M_{kj}$（$\pi$ 为故障先验分布）——E24 实测过门才启用归因路由，不过则静态路由（只增益不倒退）；(iv) 关闭点：归因关闭 ⟹ UAD 告警走 SC2M-7 静态路由 ⟹ 逐点相等。∎

### 命题 25（运行内演化的反噬界、覆盖保持与合法性）
(i) 反噬界：入库门 + 终审置信过滤下，错误经验被检索并影响动作的概率 ≤ $\Pr(\kappa<\kappa_{\min}\text{ 事件被误入库})\cdot\Pr(\text{检索命中}|\mathcal E)$——由 $\kappa_{\min}$ 与 θ_sim 双门直接控制（E26 实测失败增量 ≤1pp）；(ii) 检索相似度硬门 θ_sim 保证提示与当前状态语义相关，VLA 输入分布偏移增量 ≤ 未见物品场景的自然偏移（同尺度实测对照）；(iii) 在线重校准的覆盖保持：Beta 先验收缩下 null 段实测误报 ≤ α+ε（在线保形标准结果）；(iv) 关闭点 $\mathcal E=\varnothing$ ∧ 校准冻结 ⟹ 逐点相等。合法性：run 内内存对象不触 G5；零参数更新不触 G6；OAL-c（运行内梯度更新）默认封存待 G6。∎

### 命题 26（零等价元命题 R8 版）
在关闭集 $u^0=\{N{=}1\text{ 直通};\ \text{归因关闭};\ \mathcal E=\varnothing\wedge\text{校准冻结}\}\cup u^0_{\rm R7}$ 下，SC2M-8 运行时决策函数与 SC2M-7 逐点相等；golden replay 在 $u^0$ 配置下输出 hash 与 R7 版本逐位相等（抽查门）。∎

### 命题 1–22（承第 1–7 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡（P-14）、AGC 接触安全（P-13）、安全末位保持（P-15）、零门控等价与冲突缩放界（P-16）、SGP 误剪上界（P-17）、模糊测试统计界（P-18 验证轨）、hazard 折减稳定性（P-19）、多样化重试优势（P-20）、预测止损盈亏平衡（P-19）、全身微位形（命题 15）、吞吐经济学（命题 16）、供给分层（命题 17）、保形告警误报控制（命题 19）、双通道验证假阳性上界（命题 20）、跨运行先验收敛（命题 21）、零等价元命题（R5–R7 版，由命题 26 接力）。全部维持；**命题 7 连续第四轮零重证**（本轮无新动作通道写者——MPS 调度请求不改动作内容、FDX 写归因路由、OAL 写条件 token/校准阈值）。

## 6. 本轮最大风险

**一句话**：FDX 押在「评测故障可被 9 类原型（含未知占位）覆盖、且混淆矩阵对角占优」这一可实测但未证实的外推上——其先验/转移/似然全部由 golden replay 与合成注入估计，若真评测故障分布超出原型集，诊断层退化为静态路由（零等价不破坏但增益归零，与 R7 的 SGV 指令外推同构）；MPS 的增益悬于并发时序事实 F-Δ1（若评测端串行分时段运行则增益归零，但 N(t) 自适应 + 直通等价使其无害）；OAL 的检索条件化可能引入 VLA 输入分布偏移（θ_sim 硬门 + 反噬 ≤1pp 实测门缓解）；三者的缓解全部是实测启用门 + 零等价关闭点——**赌注被结构性地限制在「增益归零」而非「倒退」**。

## 7. 外部信息来源

1. **本轮新增**（检索日期均为 2026-12-06，全部 HTTPS）：
   - arXiv API：2611.26944（Analysis of Multi-Client Inference Techniques for VLA Models，2026-11-20——batching/co-execution 权衡表征）；PONIX（2026-12-01）/ SPARE（2026-11-29）/ Compatibility-Conditioned（2026-11-28）/ LLM-Guided Gated Low-Rank Experts（2026-11-23）/ DexScale；Energy-Based FDI（2026-10-24）/ Real-Time Active Fault Diagnosis via Differentiable Reachability（2026-06-17）/ MoE RL Fault-Tolerant（2026-06-24）
   - HF API（limit=1000 单次全量）：org 数据集 262 件、G1_Dex1×149（F33 对 R7 F25 分页截断假象的修正）；G1_Dex1_Wipe_Table meta（930 集/343,060 帧/schema 与 F26 一致）
   - GitHub API：palontologist/unibot-muscle-memory（README + MODEL.md 原文：0.8M looped-transformer、17/32 任务 BC、无视觉、run_server.py <N> 多端口分进程、步级部分计分自述、泛化轴明文引用）；unitreerobotics/unibot_submission（pushed 2026-08-21 未变）与 unitreerobotics/uni_calib（2026-11-27 未变）的 owner 归属修正（F35）
   - unibot.unitree.com（HTTP 567 WAF 维持，F36）
2. **承前**：F1–F31 及全部前轮来源（unibot.unitree.com / 规则手册 §1–§2.2 / HF collections / unibot_submission README / uni_calib / unifolm-wla / lingbot-vla-v2 / WMA-0-Dual），检索日期 2026-12-05 同日早前。
3. **理论锚点**（公开文献，仅作方法定位）：EDF 调度与 deadline-aware batching（排队论标准结果）、HMM 贝叶斯滤波与 MAP 归因、FDI 三段结构、在线保形（online conformal）与 Beta-伯努利后验、LRU 最近邻检索、VLA 多客户端推理（2611.26944）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R8 产物：SC2M-8 = SC2M-7 ⊕ MPS ⊕ FDX ⊕ OAL（并发边界 + 因果边界 + 演化边界）

> **灵感循环**：多端口部署 / 故障诊断 / 持续学习（session r1 · 第 8 轮）
> **算法名称**：SC2M-8（SC2M-7 的系统边界打开增量：两条公理化管线、GRC 分层、SGP'/BPM'、PHM/DRT/DRG、WBH/EIE/OAI/UAD/SGV/CRM 规格不变，叠加三个系统边界层——**并发边界 MPS**（多端口 deadline 批调度：EDF + 批形成规则 + 故障域隔离）、**因果边界 FDX**（贝叶斯故障归因：9 类原型 + 在线滤波 + 对角占优启用门）、**演化边界 OAL**（运行内经验检索 + 在线校准重校准，零参数面；OAL-c G6 封存））
> **核心思想**：SC2M-6 打开资源三边界（空间/时间/数据）；SC2M-7 打开信息三边界（分布/规范/时间尺度）；SC2M-8 打开**系统三边界**——**并发**（评测协议明文要求多端口分进程接入，F34 实锤；批调度把 N 路共享推理的 chunk 迟到从裸奔变为有 deadline 界的受控量，且 N 次前向合成 ⌈N/b*⌉ 次反而降低 GPU 占用）、**因果**（UAD 只回答「有没有问题」，FDX 回答「是什么问题」——归因条件路由取代静态全发路由，启用门只增益不倒退）、**演化**（run 内失败-重试循环产生的嵌入级经验被检索条件化，UAD 阈值在线重校准——零参数设计绕开 G6 合规未明区，时间尺度谱系 DRT→OAL→CRM 补全）。全部新组件带零等价回退（命题 26）；零 arm/grip 通道写入（命题 7 连续第四轮零重证）。
> **对接赛事**：Unitree UniBot-V1（World Challenge）。F1–F31 承 2026-12-05；F32–F36 本轮新增（2026-12-06）：F32 方法锚点三连（Multi-Client VLA Inference 2611.26944 / 持续学习四连发 / FDI 先例）、F33 数据集全量修正（262 件、G1_Dex1×149——R7 的 100/58 为分页截断假象）、F34 第二参赛者实证（0.8M 无视觉 + 多端口分进程 + 步级部分计分 + 泛化轴明文）、F35 owner 归属修正、F36 官网 WAF 维持。

> **本轮灵感词落地映射**：
> - 痛点分析 → B22（并发裸奔）/B23（检测-恢复断层）/B24（运行内不演化）正交化解耦：MPS 并发边界、FDX 因果边界、OAL 演化边界 各自承担对应痛点的 Formal 解
> - 价值对齐 → 协议明文（多端口接口是提交协议一部分）/计分结构（步级部分分实证 → 止损数学参数来源升级）/考纲明文（泛化轴列入任务描述 → UAD/SGV 事实强度 +1）的正向对应设计
> - 推理延迟 → 10Hz 票据预算内：MPS 调度 O(N log N) <0.5ms 且批前向降低 GPU 占用、FDX 仅告警触发 <0.5ms、OAL 仅重试触发 <1ms；关键路径仍 <10ms/tick

---

## 0. 赛事事实 → 设计决策映射（第 8 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F34 实锤评测协议多端口分进程接入（run_server.py <N> + UNIBOT_CONTROL_SPACE + UNIBOT_SUBMISSION_TOKEN） | MPS 的需求实证：部署拓扑是考纲一部分；per-port worker + 共享推理服务 + supervisor 隔离的架构定形；N(t) 在线观测应对并发时序未知（F-Δ1） |
| F32① Multi-Client VLA Inference（2611.26944）：batching/co-execution 的 latency/throughput/power 权衡已被系统表征 | MPS 批调度的方法锚：T_inf(b) 线性拟合 + EDF + w* 扫描（E25）——文献先例证明技术路线成立 |
| F34 轻量极（0.8M 无视觉）与重量极（F23 6.3B）双实证；轻量极靠轨迹片段回放拿步级底分 | B22 的现实性（重量极多端口显存挤压）；**BPM'/SGP 止损数学的参数来源升级**（步级边际分，F-Δ2 申请精确定义） |
| F34 引任务描述明文列出泛化轴（扰动位姿/移除物体） | UAD/SGV 考纲对应从推断升级为明文（洞察 21）；E21/E22 价值强度 +1 |
| F33 数据集全量修正：262 件、G1_Dex1×149（R7 100/58 为分页截断假象）；首词去重 104 ≠ 32 挑战任务 | UAD 画像原型集与 SGV 绑定器统计基础 ×2.6；「公开库≠挑战清单」→ 覆盖对齐需按任务名映射；**测量方法随事实继承**（计数类事实标注测量窗口） |
| F32② 持续学习 VLA 爆发窗但全部训练侧（PONIX/SPARE/Compatibility/Gated-LoRA-Experts） | OAL 占据「评测时运行内适应」空白；零参数面绕开 G6 未明区；Gated Low-Rank Experts 与 GRC 分层同构 → OAL-c 解封路线图现成 |
| F32③ FDI 三段（Energy-Based FDI / Active Fault Diagnosis） | FDX 的方法锚：检测→隔离→归因是标准结构，SC2M-7 只有第一段；FDX 补全 |
| F35/F36 owner 修正 + 官网 WAF 维持 | 情报面安静；unibot_submission @edd0a1c9 哈希不变性沿用（owner 归属记录修正） |

## 1. 系统总览（SC2M-8）

```
评测端（N 台 G1+Dex1，多端口并发接入 → 选手服务器，每任务 10 次运行 × 180s）
   │  obs（按 metadata 声明传输）：4×RGB(480×640) + 双臂 7-DOF + EE pose
   │     + 夹爪(1ch) + lower_body[15] + language（F26 格式：改写族采样）
   ▼
┌──────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 + 九边界层 · 单模型合规）────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                        │
│  [X] MPS 端口服务面：PortSupervisor（kill→重启≤5s→安全 hold，故障域隔离）                        │
│      + EdfBatchScheduler（EDF 最小堆；批形成规则 w 到期或堆深 b*；共享 VLA 批前向）〔R8 新增〕    │
│      N=1 直通 ⟹ 与 SC2M-7 逐点相等（命题 23-iv）                                                │
│  [A] 自标定与典范化（reset 1–2s；uni_calib v0.2.1）〔FDX f_3 归因触发在线重标定 R8 闭环〕        │
│  [B] 感知闭环 10Hz → M_t(+attributes/obb/宽度/方位)            [I] SIG → (G_s, β_t, κ_t, frontier) │
│  [G] SGV 谓词编译器（事件触发）〔R7，规格不变〕                                                  │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                          │
│  │ [M] PHM 监视：hazard + 溢出头 + 漂移分 → m10                       │                          │
│  │     〔R7：hazard ← UAD 告警；R8：h^PHM 兼作 FDX 证据（第 7 消费点）〕│                          │
│  │ [P-f] SGP'(hazard 折减 + 前置 DAG 门控) → BPM'(预测止损 θ*；       │                          │
│  │       步级边际分参数化——F34/F-Δ2 参数来源升级)                     │                          │
│  └────────────────────────┬──────────────────────────────────────────┘                          │
│  [X] UAD 异常总线 10Hz ≤3ms：a_t → 保形 τ_α（分相位，OAL 在线重校准）                          │
│      → BH-FDR → {①PHM 加权 ②VCR 挂起 ③人为干扰冻结 ④掩码提案}〔R7；R8 静态路由降为 FDX 拒识回退〕│
│  [D] FDX 贝叶斯归因（仅告警触发 <0.5ms）：e_t=(a^obs,a^act,a^evt,h^PHM,o^OCG,m)                  │
│      → 在线滤波 → MAP + θ_diag/θ_unk 门 → 路由表 ρ(f_k)                                         │
│      {f1/f2→掩码提案 f3→重标定 f4/f5/f6→DRT 差异化参数 f7→冻结 f8→曝光/聚焦 f?→默认}〔R8 新增〕  │
│                           ▼                                                                    │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径 → chunk(T_a*, 相对 EE 位姿)   〔条件 token：SGV+CRM+OAL〕│
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                          │
│  │ [P-a] CCM(m8) → LCM → AGC(m7) → CAS(m6, 安全末位)   〔R4，零变更〕  │                          │
│  └────────────────────────┬──────────────────────────────────────────┘                          │
│  [H''] VCR：m1–m11 → 滞回仲裁 → ρ1–ρ10 + DRT 差异化重试〔R7，规格不变〕                          │
│  [W] WBH 位形规划器〔R6，语义探针前置门〕                                                        │
│  [Y] CRM 跨运行记忆〔R7，G5 门〕                                                                  │
│  [E] OAL 在线适应：经验库 E_r（入库门 κ≥κ_min）→ DRT 触发时检索 θ_sim 门                          │
│      → 经验提示 token ψ_exp → VLA 条件路径；UAD 分相位 α Beta 后验重校准〔R8 新增，零参数〕      │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]（WBH 激活时非零，默认恒 p0）

离线（不占运行时）：
┌─ FDX 离线面（P-28）──────────────────┐ ┌─ MPS 离线面（P-27）────────────────────┐
│ 9 类故障段构造（golden replay+注入合成）│ │ T_inf(b) 单卡拟合（b∈{1,2,4,8,16}）      │
│ 似然 g_k/转移 A/先验 π 估计 + 后验校准  │ │ w* 扫描 + mock N 路压测（E25）           │
│ 混淆矩阵实测（对角占优门 E24）          │ │ kill 演练 + N=1 直通 hash 等价           │
└───────────────────────────────────────┘ └──────────────────────────────────────────┘
┌─ OAL 离线面（P-29）──────────────────┐ ┌─ EIE/OAI 承 R7（EIE 归因对象 +FDX 交叉审计；│
│ κ_min/θ_sim 校准 + 检索相关性实测(E26)│ │ OAI T1 扩容至 149×Dex1 画像材料）          │
│ OAL-c 路线图登记（G6 封存）           │ └──────────────────────────────────────────┘
└───────────────────────────────────────┘
```

## 2. 模块规格

### 模块 P-x（新增）：MPS 多端口 deadline 批调度
| 项 | 规格 |
|---|---|
| 端口面 | 端口集 $P$，活跃数 $N(t)$ 在线观测（F-Δ1 无害化）；每端口独立 worker + 180s 预算计时器（承 R6 模块 F 的工程隔离）；共享单卡 VLA 推理服务（批前向 $T_{\inf}(b)\approx T_0+T_1 b$，单卡拟合） |
| 调度 | EDF 最小堆（deadline 序）；批形成规则：最早 deadline 等待 > $w$ 或堆深达 $b^*=\max(1,\lfloor(D_{\rm eff}-T_0)/T_1\rfloor)$ 即发批；$D_{\rm eff}=D-\delta_{\rm mid}-\delta_{\rm sched}$；充分条件 $w+T_{\inf}(\min(N,b^*))\le D_{\rm eff}$ ⟹ 零 miss（命题 23-i） |
| 隔离 | PortSupervisor：单 worker 崩溃 → 重启 ≤5s + 该端口安全 hold（BPM' 溢出头承接），其余端口决策函数不变（命题 23-iii）；GPU 服务崩溃 → 全线降级缓存重放 + 安全 hold |
| 关闭点 | $N=1$ 或调度关闭 ⟹ 直通单路 ⟹ SC2M-7 逐点相等（hash 抽查） |
| 成本 | 调度 O(N log N) <0.5ms/tick；批前向把 GPU 调用 N 次/tick → ⌈N/b*⌉ 次/tick（延迟面反直觉收益）；零动作通道写入 |

### 模块 P-d（新增）：FDX 贝叶斯故障归因
| 项 | 规格 |
|---|---|
| 模式集 | $\mathcal F=\{f_1..f_8,f_?\}$：干扰物入画/背景变化/标定漂移/夹爪空闭合/碰撞卡阻/掉落/人为干扰/传感器退化/未知占位（9 类） |
| 证据 | $e_t=(a^{\rm obs},a^{\rm act},a^{\rm evt},h^{\rm PHM},o^{\rm OCG},m_t)$——**零新增感知**（UAD 三通道 + PHM 特征 + OCG 事件 + m-event 全复用） |
| 滤波 | 在线贝叶斯 $\Pr(f_t{=}k|e_{1:t})\propto g_k(e_t)\sum_{k'}A_{k'k}\Pr(f_{t-1}{=}k')$（似然/转移/先验由 golden replay 标注故障段 + 注入合成三件套估计；后验校准图核对） |
| 决策 | MAP + 置信门 $\theta_{\rm diag}$ + 未知拒识 $\theta_{\rm unk}$；不过门 ⟹ 默认路由（UAD 静态路由，SC2M-7 行为） |
| 启用门 | **对角占优**（命题 24-iii）：E24 实测混淆矩阵 $\sum_k\pi_k M_{kk}\ge\sum_k\pi_k\max_{j\ne k}M_{kj}$ 才启用归因路由——只增益不倒退 |
| 路由表 | $f_1/f_2$→掩码提案；$f_3$→P-01 在线重标定；$f_4/f_6$→DRT 差异化重试参数；$f_5$→AGC/CAS 复核+DRT 定位；$f_7$→冻结&重定位；$f_8$→曝光/聚焦调整（F30 focus detection 呼应）；$f_?$→默认 |
| 审计 | FDX 在线归因 × EIE 离线 d_t 归因交叉审计（同事件不一致率 = 免费质量审计器，入 E19） |
| 关闭点 | 归因关闭 ⟹ UAD 静态路由 ⟹ SC2M-7 逐点相等 |
| 成本 | 仅告警触发，O(K)/告警 <0.5ms（K≤9 向量运算）；1.5 人周 + ≤0.5 GPU 天；零动作通道写入 |

### 模块 P-e（新增）：OAL 运行内在线适应
| 项 | 规格 |
|---|---|
| 经验库 | $\mathcal E_r=\{(\phi(o_s),\chi_s,\omega_s,\kappa_s)\}$（嵌入/动作摘要/结局/终审置信），$M_{\max}$ LRU；**入库门** $\kappa_s\ge\kappa_{\min}$（VCR 终审置信，防错误经验反噬） |
| 检索 | DRT 重试触发时余弦最近邻 $\mathcal N_{\theta_{\rm sim}}(\phi(o_t))$ → 经验提示 token $\psi_{\rm exp}$ 进 VLA 条件路径（与 CRM/SGV 条件 token 同通道先例；M≤128 暴力 <1ms） |
| 重校准 | UAD 分相位 $\tau_{\alpha,p}$ 的 Beta 后验在线更新（告警→终审→确认/驳回反馈流；$\mathrm{Beta}(\alpha_0,\beta_0)$ 先验收缩防 run 内噪声过拟合） |
| 合法性 | run 内内存对象不触 G5（跨运行）；零参数更新不触 G6（单模型）；**OAL-c**（运行内 LoRA 热更新，Gated Low-Rank Experts 式 Δ_task 演化）默认封存待 G6 |
| 关闭点 | $\mathcal E=\varnothing$ ∧ 校准冻结 ⟹ SC2M-7 逐点相等 |
| 成本 | 检索 <1ms（仅重试触发）+ 重校准 O(1)（run 内事件触发）；1 人周 + 0 GPU；零动作通道写入 |

### 承接模块
A/B/C/F/I'/L/P-a：R7 规格零变更；PHM +证据供给消费点（第 7）；DRT +FDX 归因路由 +OAL 经验提示；UAD 分相位阈值由 OAL 消费、静态路由降为 FDX 拒识回退；SGP'/BPM' 承 R7（BPM' 止损参数来源升级：步级边际分，F-Δ2）；SGV/CRM/WBH/EIE/OAI 承 R7（OAI-T1 材料扩容至 149×Dex1 画像）；P-11 部署面 +MPS 算法内核（E7 联测）。

## 3. 伪代码（MPS / FDX / OAL / 主策略增量）

```python
# ===== 并发边界：MPS 多端口 deadline 批调度（模块 P-x）=====
class EdfBatchScheduler:
    def __init__(self, D_eff, T0, T1, b_max):
        self.heap = []                 # (deadline, pid, req) EDF 最小堆
        self.D_eff, self.T0, self.T1, self.b_max = D_eff, T0, T1, b_max

    def submit(self, pid, req):        # 各端口 worker 到达（10Hz）
        heapq.heappush(self.heap, (req.deadline, pid, req))

    def b_star(self):                  # 批容量上界（命题 23-i 充分条件）
        return max(1, min(self.b_max, int((self.D_eff - self.T0) / self.T1)))

    def dispatch(self, now):
        if not self.heap: return None
        dl, _, _ = self.heap[0]
        if now - dl >= 0 or len(self.heap) >= self.b_star():   # 等待窗到期或批满
            return [heapq.heappop(self.heap)
                    for _ in range(min(self.b_star(), len(self.heap)))]
        return None                    # 一次批前向 T_inf(b)≈T0+T1·b（GPU 调用 ↓）

class PortSupervisor:                  # 故障域隔离（命题 23-iii）
    def on_worker_crash(self, pid):
        self.restart(pid, timeout=5)   # 单端口重启，其余端口决策函数不变
        self.ports[pid].enter_safe_hold()   # BPM' 溢出头承接

# ===== 因果边界：FDX 贝叶斯故障归因（模块 P-d）=====
class FdxDiagnoser:
    def __init__(self, g, A, pi0, routes, theta_diag, theta_unk):
        self.g, self.A, self.belief = g, A, pi0   # 似然/转移/先验（离线估计）
        self.routes, self.th_d, self.th_u = routes, theta_diag, theta_unk

    def update(self, e_t):             # 仅告警时刻触发（<0.5ms，O(K)）
        post = {k: self.g[k](e_t) * sum(self.A[kp][k] * self.belief[kp]
                                       for kp in self.belief)
                for k in self.belief}
        z = sum(post.values())
        self.belief = {k: v / z for k, v in post.items()}
        k_hat = max(self.belief, key=self.belief.get)
        if k_hat != "?" and self.belief[k_hat] >= self.th_d \
           and self.belief["?"] <= 1 - self.th_u:
            return self.routes[k_hat]  # 归因路由（对角占优门启用，E24）
        return DEFAULT_ROUTE           # 拒识 → UAD 静态路由（零等价回退）

# ===== 演化边界：OAL 运行内经验检索 + 在线重校准（模块 P-e）=====
class OalExperience:
    def __init__(self, m_max, kap_min, theta_sim):
        self.buf = deque(maxlen=m_max)            # (φ(o),χ,ω,κ) LRU
    def record(self, obs_emb, chunk_sum, outcome, kappa):
        if kappa >= self.kap_min:                 # 入库门：防错误经验反噬
            self.buf.append((obs_emb, chunk_sum, outcome, kappa))
    def hint(self, obs_emb):                      # DRT 重试触发时检索（<1ms）
        hits = [e for e in self.buf if cos(obs_emb, e[0]) >= self.theta_sim]
        return self.make_token(hits[-1]) if hits else None   # ψ_exp → 条件路径

class OnlineRecalib:                   # UAD 分相位 α 的 Beta 后验更新（零参数）
    def __init__(self, a0, b0):
        self.ab = {p: (a0, b0) for p in PHASES}
    def feedback(self, phase, confirmed):         # 告警→VCR 终审→确认/驳回
        a, b = self.ab[phase]
        self.ab[phase] = (a + (0 if confirmed else 1),
                          b + (1 if confirmed else 0))
    def tau(self, phase):                          # 重校准阈值（在线保形，E26 实测）
        return conformal_quantile(1 - beta_mean(*self.ab[phase]), CAL[phase])

# ===== 主策略增量（SC2M-8，承 SC2M7Policy）=====
class SC2M8Policy(SC2M7Policy):
    def get_action(self, obs):
        ctx = self.uad.tick(self.ctx(), obs)       # R7：UAD 总线（≤3ms）
        if ctx.freeze_requested:
            return self._safe_hold_chunk(ctx)
        if ctx.alarm_fired:                        # ★ FDX：告警→归因→路由
            ctx.route = self.fdx.update(ctx.evidence())   # 拒识→静态路由
            if ctx.route == RECALIBRATE:
                self.calib.relocalize()            # ★ f_3 → P-01 闭环
        M = self.maps[ctx.pid].latest()
        if ctx.in_retry and (h := self.oal.hint(emb(obs))):
            ctx.exp_token = h                      # ★ OAL：经验提示→条件路径
        chunk = super().get_action(obs)            # SC2M-7 主链零变更
        chunk, events = self.pipeline.run(chunk, ctx)   # 后置管线/CAS 不变
        self.verifier.register(events)
        self.oal.record(emb(obs), summarize(chunk), events.outcome,
                        events.vcr_kappa)          # ★ OAL：终审置信入库门
        return chunk
    # 部署面（每端口 worker 内）：scheduler.submit → 共享 VLA 批前向
    # supervisor.on_worker_crash → 重启 + 安全 hold（N=1 直通 ⟹ 命题 23-iv）
```

## 4. 形式化要点（定义 23–25、命题 23–26 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7（安全末位）连续第四轮零重证**：MPS/FDX/OAL 全部只写调度请求/归因路由/条件 token/校准阈值，零动作通道写入；后置管线（CAS 安全末位）不变。
- **命题 23（MPS）**：充分条件 $w+T_{\inf}(\min(N,b^*))\le D_{\rm eff}$ ⟹ 零 miss；过载时 miss 比例 ≤ $1-b^*/N$ 且由 BPM' 溢出头承接为安全 hold；故障域隔离影响集 = 单端口；$N=1$ 直通零等价。
- **命题 24（FDX）**：模型正确时 MAP 错误率随证据长度指数衰减；置信门保证不强行归因；**对角占优启用门**使归因路由只在实测优于默认路由时启用（只增益不倒退）；关闭 ⟹ 静态路由零等价。
- **命题 25（OAL）**：入库门 + 相似度硬门双控反噬（实测 ≤1pp）；Beta 先验收缩保在线重校准覆盖（null 实测 ≤ α+ε）；run 内对象不触 G5、零参数不触 G6；关闭 ⟹ 零等价。
- **命题 26（元命题）**：$u^0$ 下 SC2M-8 ≡ SC2M-7 逐点相等，golden replay hash 抽查（承 R5–R7 抽查门）。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| MPS 调度 | O(N log N) <0.5ms/tick；批前向 GPU 调用 N→⌈N/b*⌉ 次/tick；N=1 直通零开销 |
| FDX 归因 | 仅告警触发 <0.5ms（K≤9 向量运算）；估计/混淆矩阵离线 |
| OAL 检索/重校准 | 检索 <1ms（仅 DRT 重试触发，M≤128 暴力）；重校准 O(1) 事件触发 |
| UAD/SGV/CRM/PHM/DRT/SGP'/BPM'/WBH/EIE/后置管线 | 承 R7：<10ms/tick 关键路径不变 |

## 5. 实验设计（E1–E23 承前；新增 E24–E26）

### E24 FDX 归因混淆矩阵与恢复增益（本轮押注实验）
(a) 故障段构造：golden replay 标注 + 注入合成三件套（DRG 扰动 ∪ WMA-0-Dual 反事实 ∪ F33 sim 渲染——其中传感器退化类用曝光/模糊/失焦合成，呼应 F30 focus detection），9 类 × 各 ≥50 段；(b) 似然 $g_k$ / 转移 $A$ / 先验 $\pi$ 估计 + 后验校准图核对（可靠性图偏离对角 ≤ 0.05）；(c) **混淆矩阵实测**：held-out 故障段上「归因 k / 实际 j」矩阵，**对角占优门**（命题 24-iii）——不过门 ⟹ 归因关闭（静态路由零等价）；(d) 端到端对照：归因路由 vs 静态路由的「恢复成功率 / 预算消耗」——目标恢复成功率 +≥5pp 或预算消耗 -≥20%；(e) 未知类拒识率：θ_diag/θ_unk 扫描（拒识率-错误归因率 ROC，取工作点）；(f) 与 EIE 离线归因交叉审计（同事件不一致率统计入 E19）。判定门：对角占优 + 恢复增益门；不过 → 归因关闭。

### E25 MPS 并发压测（dry-run 先行零风险）
(a) $T_{\inf}(b)$ 单卡实测拟合（b∈{1,2,4,8,16}，线性近似残差核对）；(b) mock N 路回放（N∈{1,2,4,8,16}，golden replay 负载重放）—— w* 扫描 → miss 率曲线（验证命题 23-i 充分条件的经验紧致性）；(c) 隔离性演练：随机 kill 单 worker ×100 次 → 其他端口零影响（100% 隔离）+ 重启 ≤5s 实测；(d) GPU 服务 kill → 全线降级缓存重放演练；(e) N=1 直通 hash 等价（逐位抽查）。判定门：N≤4 零 miss 且隔离 100% 且 N=1 逐位等价；过载路径（N>4）仅登记上界不设门（真并发度未知 F-Δ1）。

### E26 OAL 经验检索与重校准对照
(a) 经验库构建：golden replay run 内失败-重试序列（终审置信入库）；(b) κ_min 校准（入库门 ROC：错误经验入库率 vs 库覆盖）；(c) θ_sim 扫描 + 检索相关性人工抽检（命中率 ≥80% 相关）；(d) 条件化增益：重试成功率对照（经验提示 vs 无提示，目标 +≥3pp——对应 run 内重试循环的边际价值）；(e) 反噬率实测（错误经验导致的失败增量 ≤1pp——命题 25-i 的经验验证）；(f) 在线重校准 null 误报实测 ≤ α+ε（在线保形核对）。判定门：增益 +≥3pp 且反噬 ≤1pp；不过 → 库清空 + 校准冻结（零等价）。

### 承接
E8（CAS replay）、E9（SIG 绑定）、E10（AGC 小物体）、E11/E15（AMP 矩阵 + 模糊测试）、E12（LCL 等价门）、E13（SGP 截断）、E14（DRG 训练轨对照）、E16（PHM 校准）、E17（DRT 多实例 + CRM 先验 + **FDX 归因 + OAL 经验提示联测**）、E18（WBH 语义探针）、E19（EIE 归因，+FDX 交叉审计 + MPS/OAL 延迟核算）、E20（OAI 供给对照，材料扩容至 149×Dex1 画像重跑）、E21（UAD 校准，分相位阈值与 OAL 重校准联测）、E22（SGV 谓词，承 R7 押注）、E23（CRM 跨运行模拟，G5 门）。

## 6. 资源预算（第 8 轮增量）

| 项 | 量 |
|---|---|
| FDX（故障段构造 + 估计 + 混淆矩阵 + 路由接线 + 交叉审计） | 1.5 人周 + ≤0.5 GPU 天；运行时仅告警触发 <0.5ms |
| MPS（T_inf 拟合 + 调度器 + 压测 + 演练） | 1 人周 + 0 GPU 额外（复用现有推理服务）；运行时 <0.5ms/tick |
| OAL（经验库 + 检索 + 重校准 + 对照） | 1 人周 + 0 GPU；运行时 <1ms（事件触发） |
| 运行时延迟增量 | 关键路径 UAD ≤3ms + FDX <0.5ms（仅告警）+ OAL <1ms（仅重试）+ MPS <0.5ms；批前向降低 GPU 占用；总计仍 <10ms/tick，预留 10Hz 票据余量 |
| 本轮合计 | ~3.5 人周 + 0.5 GPU 天（全部零等价回退，风险被结构性限制在「增益归零」） |

## 7. 创新点状态表（跨轮维护 · 第 8 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | +FDX f_3 归因触发闭环（诊断-标定联动）；uni_calib v0.2.1 参考实现（承） |
| P-02 | BEV 语义地图 | 深化 | 字段接口冻结（承） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → DRG/OAI 数据 → stage-2 GRC（承） |
| P-04 | 3D 一致增广 | 已并入 P-18 训练轨 | E14；运行时半边归 UAD 掩码提案（承） |
| P-05 | 评测数据飞轮 | 归并 G5 触发 | §5 条款原文（与 P-23/P-26 同门）（承） |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程 | 立项 | +MPS 部署面接入（E25 联测） |
| P-08 | VCR（m1–m11, ρ1–ρ10） | 深化 | E5 + E22（ρ10 双通道，承 R7 押注） |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6（承） |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学（+部署面） | 深化 | E7 dry-run + **MPS 算法内核**（E25 联测） |
| P-12 | SIG（+κ 传播） | 深化 | 切分脚本 + E9；谓词/经验 token 通道正交（承） |
| P-13 | AGC | 深化 | v0 挖掘 + E10（承） |
| P-14 | CAS | 深化 | E8；止损参数来源升级（F-Δ2） |
| P-15 | AMP 动作中间件管线 | 深化 | E15 模糊测试（承） |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12（承） |
| P-17 | SGP 得分贪心调度 | 深化 | E13 + E16 联测；步级边际分参数化（F-Δ2） |
| P-18 | DRG 域随机化程序 | 深化 | oracle 三件套 + E15/E14（承） |
| P-19 | PHM 在线风险预测 | 深化 | E16/E21；**+证据供给消费点（第 7，FDX）** |
| P-20 | DRT 差异化重试定位 | 深化 | E17；**+FDX 归因路由 + OAL 经验提示** |
| P-21 | WBH 全身微位形 | 立项 · 前置门未决 | URDF/仿真 + 语义探针（E18）（承） |
| P-22 | EIE 吞吐经济学 | 立项 | E19；**+FDX 交叉审计**（离线×在线归因不一致率） |
| P-23 | OAI 资产分级供给 | 条件立项（G5） | E20；T1 材料扩容至 149×Dex1 画像（F33） |
| P-24 | UAD 统一异常总线 | 深化 | E21；分相位阈值交 OAL 重校准；静态路由降为 FDX 拒识回退 |
| P-25 | SGV 符号成功谓词 | 深化（R7 押注） | E22 推进（承） |
| P-26 | CRM 跨运行记忆 | 条件立项（G5） | E23-a 模拟先行（承） |
| P-27 | MPS 多端口 deadline 批调度 | **本轮立项** | T_inf 拟合 + E25 压测 |
| P-28 | FDX 贝叶斯故障归因 | **本轮立项 · 押注** | 故障段构造 + E24（对角占优门） |
| P-29 | OAL 运行内在线适应 | **本轮立项**（零参数面；OAL-c G6 封存） | E26 对照 + G6 条款申请 |

## 8. 风险表（新增 R-V133–R-V136；R-V101–132 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V133 | MPS：评测端并发时序与假设不符（串行分时段 → 增益归零）；批等待窗挤占 deadline；GPU 服务单点崩溃 | N(t) 在线观测自适应（F-Δ1 无害化）+ 充分条件零 miss 门（命题 23-i）+ w* 扫描（E25）+ PortSupervisor 隔离演练 + 降级缓存重放 | $N=1$ 直通 ⟹ SC2M-7 逐点相等（hash 抽查） |
| R-V134 | FDX：故障模式集覆盖不足（真评测故障超出 9 类原型）；先验/转移/似然估计偏差（golden replay ≠ 真评测分布）；错误归因触发错误恢复烧预算 | 未知占位类 $f_?$ + θ_unk 拒识 + θ_diag 置信门 + **对角占优启用门**（E24 实测不过门即静态路由）+ 注入合成三件套扩源 + EIE 交叉审计 | 归因关闭 ⟹ UAD 静态路由（SC2M-7 行为零等价） |
| R-V135 | OAL：检索条件化引入 VLA 输入分布偏移；错误经验反噬；重校准过拟合 run 内噪声 | θ_sim 相似度硬门 + 入库门 κ_min（终审置信）+ 反噬 ≤1pp 实测门（E26）+ Beta 先验收缩 + null 段误报实测 | $\mathcal E=\varnothing$ ∧ 校准冻结 ⟹ 零等价；OAL-c 维持 G6 封存 |
| R-V136 | 痛点/价值/延迟三线联合：MPS 批延迟 × FDX 误路由 × OAL 反噬的复合交互风险 | 消费者列表扩容但有序触发协议承 R-V130（UAD→FDX→PHM→VCR→OAL→CRM，非并行）；每层仅在前层通过时消费；延迟核算承 R-V132（批前向反而降低 GPU 占用） | 分层回退：先关 OAL（库清空）→ 再关 FDX（归因关闭）→ 最后 MPS 直通（N=1），逐层还原 SC2M-7/SC2M-6 |
| （承）R-V127–R-V132 | UAD/SGV/CRM 及三层交互/对齐/延迟 | 同 R7（E21–E23 门） | 同 R7 零等价关闭点 |
| （承）R-V101–126 | DRG/PHM/DRT/pivot 语义/EIE 归因/OAI gated 等 | 同 R5/R6（E14–E20 门） | 同 R5/R6 零等价关闭点 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-28 FDX 贝叶斯故障归因**——UAD（P-24）已把检测段建好，证据向量零新增感知（全复用 UAD 三通道 + PHM + OCG + m-event），FDX 补全 FDI 标准三段的最后一环（检测→隔离→归因→路由），把 UAD 的静态全发消费者路由升级为归因条件路由（干扰物→掩码、夹爪空闭合→DRT 差异化重试、标定漂移→P-01 闭环、人为干扰→冻结）；其**对角占优启用门**（命题 24-iii：混淆矩阵实测不过门即退回静态路由）与 R7 押注 SGV 的「只收紧不放松」同构——**只增益不倒退**，赌注被结构性限制在「增益归零」而非「倒退」；0.5 GPU 天 + 1.5 人周的低成本、<0.5ms 的事件触发延迟、与 EIE 的交叉审计（免费质量审计器）、以及 F32③ 的 FDI 文献先例共同构成押注依据；P-27 MPS 的 mock 压测（E25）与 P-29 OAL 的对照实验（E26）均可零风险先行——三者全部带零等价关闭点，SC2M-8 的任何一层失败都安全退回 SC2M-7（命题 26）。

## 10. 来源（检索日期 2026-12-06；F1–F31 承 2026-12-05 第 4–7 轮）

1. arXiv API（HTTPS）：arXiv 2611.26944——Analysis of Multi-Client Inference Techniques for Vision-Language-Action Models（2026-11-20：batching/co-execution 在 latency/throughput/power/utilization 的权衡表征）
2. arXiv API：PONIX——Pseudo-Task-Free Continual Adaptation of VLA Models（2026-12-01）；SPARE——Stage-Anchored Primitive Absorption for Lifelong VLAs（2026-11-29）；Compatibility-Conditioned Policy Preservation for Continual VLA Learning（2026-11-28）；LLM-Guided Compositional Continual Learning with Gated Low-Rank Experts（2026-11-23）；DexScale（live-editable continual learning framework）
3. arXiv API：Energy-Based Fault Detection and Isolation Framework（2026-10-24）；Safe, Real-Time Active Model Discrimination and Fault Diagnosis via Differentiable Reachability（2026-06-17）；Mixture-of-Experts RL for Fault-Tolerant Legged Locomotion（2026-06-24）
4. HF API（limit=1000 单次全量）：api/datasets?author=unitreerobotics（262 件、G1_Dex1×149、首词去重 104）——F33 对 R7 F25（100/58）分页截断假象的修正；G1_Dex1_Wipe_Table meta/info.json（930 集/343,060 帧/30fps/4×RGB+2×IR，schema 与 F26 一致）
5. GitHub API：palontologist/unibot-muscle-memory（README + MODEL.md：looped-transformer 800,513 params、BC on 17/32 challenge task datasets、proprioception+language only 无视觉、「served one process per robot port via run_server.py <N>」、「bank partial step-score credit by replaying trajectory fragments」、泛化轴明文引用「perturbs object poses and removes objects…listed as generalization axes」）——F34
6. GitHub API：unitreerobotics/unibot_submission（pushed 2026-08-21 未变）、unitreerobotics/uni_calib（2026-11-27 未变）——owner 归属修正（F35）
7. unibot.unitree.com（HTTP 567 / 7.3KB WAF JS 挑战页）——F36，榜单无新信号（承 F22/F28）
8. 承前来源：规则手册 §1–§2.2（feishu）、HF collections、UnifoLM-WLA-1.0-Base、UNICALIB、lingbot-vla-v2、WMA-0-Dual ckpt（承 R1–R7）
9. 理论锚点（公开文献，仅作方法定位）：EDF 调度与 deadline-aware batching、排队论 M/G/1 近似、HMM 贝叶斯滤波与 MAP 归因、FDI 三段结构、在线保形（online conformal）、Beta-伯努利后验收缩、LRU 最近邻检索、VLA 多客户端推理（2611.26944）
<!-- ARTIFACT:END -->