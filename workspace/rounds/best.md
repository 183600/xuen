# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 7 轮（灵感词：多任务学习 / 模型蒸馏 / 快速原型）

> 检索日期：2027-01-01，全部来源当日复核。用户提示模板写「第 1 轮」，按状态文件连续轮次处理：本轮为第 7 轮，承接 MCM（第 6 轮），**不推翻、只叠加 + 修剪**。本轮叠加层命名 **PDX**（**P**robe × **D**istill × e**X**press）。歧义复核：官网/GitHub/HF 三渠道本轮检索全部指向 unibot.unitree.com 赛事本体，**无其他 UniBot**。

## 0. 本轮检索核实的关键事实（含来源与日期）

1. 官网四页复核（**新坑：裸 curl 返回 567 WAF 防护页，须带浏览器 UA**）：首页/挑战赛页 200，内容与第 6 轮一致——32 任务 / 32000 episodes / 169h、「得分点（满分 100）」+ 步骤分、注册→提交→预约→评测系统连你的 API 上真机→实时榜单；**排行榜与运行记录正文仍「Coming Soon」**（leaderboard.html 与 runs.html 本次成功抓取，表体均为 Coming Soon）。[https://unibot.unitree.com（index/challenges/leaderboard/runs.html），2027-01-01]
2. 提交模板复核：README 与第 6 轮一致（control_space joint/ee 互斥；obs 双系 EE + state_torso；动作含共享 gripper + pivot[7]；N 个连续端口 8765 起、Approach 2 须并发 + 状态隔离；§6 逐步延迟/方差与动作统计规律被记录并计入可信度）。GitHub API 显示 repo 最后 push 2026-08-21 =「**version 2, support observation-based frame-skipping stacking**」——**模板 v2 的跳帧堆叠是第 6 轮漏记的接口事实**：观测端允许 frame-skipping + 帧堆叠，与 obs_delta_indices/image_resize 同属接口可调项，N2 延迟预算与 N14 影子评测器都必须支持该开关。[https://github.com/unitreerobotics/unibot_submission，2027-01-01]
3. **本轮新发现①（官方模型新增两个）**：UnifoLM-WLA-1.0-Base（2026-09-28 创建、**apache-2.0、非 gated、270 下载**，但 README 仅 license 行 28B、**用途未知**）；UnifoLM-VLA-Libero（2026-01-28、非 gated，卡片即 UnifoLM-VLA-0 技术卡，**官方自己在 LIBERO 多任务基准上微调的示范**）。WMA-0-Base 维持 gated:auto + 许可矛盾；WMA-0-Dual 非 gated apache-2.0。WLA-1.0 的用途列入挂起项（待 UnifoLM 技术报告），**若 WLA 是长程/world 系模型且许可干净，可能替代 WMA-0 成为合成数据 teacher**。[https://huggingface.co/api/models?author=unitreerobotics + /unitreerobotics/UnifoLM-WLA-1.0-Base、/UnifoLM-VLA-Libero，2027-01-01]
4. 头部方案检索：DuckDuckGo 本轮被人机验证拦截（返回选鸭子验证码页，与第 5 轮「受限」结论一致——该渠道按轮实测，不可依赖）；Bing 检索 `"UniBot-V1" challenge solution OR leaderboard OR results` 无任何有效命中（首位命中五金店 Menards）。**头部方案继续零公开信息**，「榜首 <30%」维持用户简报工作假设。第三方仍只有 kineticblocks 数据集转售页，无增量。[Bing/DDG，2027-01-01]
5. 32 任务数据集全集复核：HF API 列出 52 个 unibot 相关数据集，32 任务 + DiverseManip/Sim 系全部在列（apache-2.0）；集合页 episode 分布与第 6 轮一致（969–1.53k）。[https://huggingface.co/api/datasets?author=unitreerobotics，2027-01-01]
6. **本轮新发现②（MTL/蒸馏文献锚点，arXiv API https 通道核实）**：PCGrad「Gradient Surgery for Multi-Task Learning」（arXiv:2001.06782，负迁移的梯度视角）、task affinity 一族（arXiv:2409.xxxx Scalable Multitask… Task Affinity、2026-02 Ensemble Prediction of Task Affinity）、**RLDG（arXiv:2412.09858，通才策略 RL 蒸馏——方向是通才→专家，与我们相反，关键差异化锚点）**、**WAM-OPD（arXiv:2609.34250，world action model on-policy 蒸馏，2026-09）+ Flash-WAM（2026-06）+ ForeTime-VLA（2026-06）——WAM 蒸馏是 2026 年活跃前沿**、**OpenVLA-OFT（arXiv:2502.19645「Fine-Tuning VLA Models: Optimizing Speed and Success」——速度与成功率兼得的微调标准引用，支撑 N4 蒸馏动作头）**、multi-teacher distillation 一族（SigLino 2025-12 等，CV 域成熟、机器人动作域未见）、LIBERO（arXiv:2306.03310，UnifoLM-VLA-Libero 所用基准）。[https://export.arxiv.org/api/query，2027-01-01]
7. 检索渠道说明：官网需浏览器 UA（567 防护页按轮实测）；DDG 验证码拦截、Bing 无效、arXiv 仅 https；规则手册（飞书）仍需注册后读取。

## 1. 思考过程（三个灵感词的碰撞）

### 1.1 「多任务学习」→ N10 管「容量去哪」，本轮补「负迁移在哪」的测量仪

**直觉**：通才赛道（单模型吃 32 任务）本质是 MTL 实战；MTL 文献（PCGrad 2001.06782、task affinity 一族）的核心教训是**任务间既有迁移也有负迁移**，而负迁移必须被测量才能被治理。
- 第 6 轮 N10（MixGov）从**数据配比**角度管容量分配（w_i ∝ n_i^α(1−ŝ_i)^β），但它的代理 ŝ_i 来自回放 + WMA-0 rollout——**回放代理测的是「数据可模仿度」，不是「模型在簇间的相互拖累」**。
- 最便宜的负迁移测量仪：**簇专家探针**——8 簇各训一个 LoRA（共享 VLA-Base 底座，单 GPU <1 天/簇，可并行），簇内任务上的探针成功率 vs 通才模型同任务成功率，gap_c > 0 显著即负迁移证据。这是 task affinity 思想在「簇级 LoRA + 影子评测」下的廉价实例化（32 任务全量探针被修剪——8 簇粒度已够）。
- **探针即原型**（与灵感词 3 交叉）：每个探针同时产出 ①簇上界（负迁移证据）②更贴近成功率的 ŝ_i（反哺 N10，替换低质回放代理）③簇内富集的高质量 rollout 样本（喂 R2P 参数提取）④蒸馏 teacher（见 1.2）——**一物四吃，总成本 ≈ 2–3 GPU·天**。
- 梯度冲突监控（PCGrad 思想）降级为**日志级**：训练时按簇记录梯度余弦相似度，只作 E13 的旁证与 N10 的配比调整信号；PCGrad/CAGrad 全量优化器实现被修剪（LoRA 小参数量场景收益低、工程重）。

### 1.2 「模型蒸馏」→ 三个方向分辨，真正的杠杆是「专家→通才的能力回注」

**直觉**：蒸馏在比赛语境有三种完全不同的用法，必须分辨：
- ①**动作头压缩**（N4 已有）：大 VLA → 小动作头保延迟，OpenVLA-OFT（2502.19645）证明「速度与成功率」可兼得。本轮升级：小动作头的蒸馏目标与 ③ 统一——**多教师 KL**（通才 + 簇专家）一步到位，不再是单纯自蒸馏。
- ②**WAM 蒸馏族**（外部趋势，挂起）：WAM-OPD/Flash-WAM/ForeTime-VLA 显示 2026 年「从 world action model 蒸馏 VLA」很热；若 WLA-1.0-Base 许可干净且是世界系模型，它可能成为比 WMA-0 更好的合成数据/蒸馏 teacher。但在官方用途未明前不动手（挂起项）。
- ③**EXPro：簇专家 → 通才的多教师蒸馏回注（本轮主矿）**：比赛只许单模型（control_space 互斥、单策略类），簇专家**不能上场**——那就把专家当 teacher：对同 batch 的动作 chunk 做 KL（student=通才 LoRA，teacher=该样本所属簇的专家 LoRA + 通才自身自蒸馏项），把 8 簇专家的能力**蒸馏回一个通才模型**，推理时零 MoE、零 adapter 切换、恒定延迟——完全合规。
  - **与 RLDG（2412.09858）的差异化**：RLDG 是通才 teacher → 任务专家 student 的 RL 蒸馏（能力分散方向）；EXPro 是簇专家 teachers → 通才 student 的**监督 KL 回注**（能力聚合方向），无 RL、同底座 LoRA（teacher 几乎免费）、训练期完成、推理单模型。Related Work 可写：「我们反转蒸馏方向，用评测赛制约束（单模型）作为聚合蒸馏的动机」。
  - **与 multi-teacher distillation 一族（CV 域）的差异化**：域不同（机器人动作 chunk vs 图像表征），且我们的 teacher 是「簇专家策略」而非「不同架构/规模的同任务模型」。
  - **合规注意**：蒸馏产物是 CC BY-NC-SA 4.0 底座（VLA-Base）的衍生物——比赛部署（非商业评测）应可用，但**公开权重受限** → Claim C 论文只发方法 + 审计数据，不发蒸馏权重；或整体迁到 apache-2.0 底座（π0 系/OpenVLA 系）后再开源。注册时书面确认。

### 1.3 「快速原型」→ 把「首版锁先发」从口号升级为回路

**直觉**：真机评测要注册→预约→排队（天级），而标准化 API 是唯一接口——**接口标准化本身就是可模拟的**。
- **N14 ShadowBench 影子评测器**：按 README §2/§3 的 obs schema（4 相机、双系 EE、state_torso(6)、lower_body(15)、Dex1 夹爪）从 LeRobot v3.0 数据集回放 32 任务初始状态 → 模型出动作 → 用录制真值帧做伪环境推进（开环 + 容差判定）→ 产出影子成功率、步骤分模拟、§6 延迟记录。支持模板 v2 的 frame-skipping stacking 开关。
- **定位纪律**：影子分是「回归测试 + 排序参考」，不预测真机绝对值（开环漂移 vs 真机闭环有本质差距）；kill-metric 是影子-真机秩相关（E15）。
- **时间盒节奏**：D0–D7 首版（均匀+两段式 LoRA 过影子环后立即预约真机锁先发）；D8–D14 R2P + E13 探针并行；D15–D28 E10 配比网格 + E14 蒸馏回注；此后双周一个可提交版本。**每个改动先过影子环再占真机预约**——把稀缺的真机时段留给已经过回归的候选。
- 「探针即原型」：E13 的 8 个簇探针本身就是影子环上的第一批快速原型负载。

### 1.4 三词交叉产物

- MTL × 蒸馏 = **N13 EXPro**（探针诊断负迁移 → 专家当 teacher → 蒸馏回注单模型）；
- MTL × 快速原型 = **探针即原型**（簇 LoRA 是影子环首批负载，上界/代理/teacher 三用）；
- 蒸馏 × 快速原型 = **多教师蒸馏小动作头**（N4 升级，一次训练同时解决压缩与能力回注）；
- 三词共同指向：**「先测负迁移、再聚合能力、全程影子回归」——训练管线从单向流水线变成「诊断→回注→回归」的闭环；执行次序不变：N9 证伪闸门 > N2 地板 > 一切能力堆叠。**

## 2. 本轮结论

PDX 层 = 「簇专家探针（N13 前半：诊断）+ 多教师蒸馏回注（N13 后半：聚合）+ 影子评测器（N14：回归基建）」，叠加在 MCM 之上；N10 的 ŝ_i 升级为探针级代理；N4 蒸馏目标升级为多教师 KL；N2/N14 纳入 frame-skipping 开关。修剪新增四条（PCGrad 全量、32 任务全量探针、on-policy 蒸馏、多层特征蒸馏）。优先级：**N9 > N2 > N13-E13（探针半步，本轮闸门）> N8（押注池，连续第 3 轮核心）> N4 > N10 > N14 > N7c+N1 > N3 > N12 > N11 > N7b > N5/N6**。一句话押注见产物区结尾。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 7 轮：创新点清单 v7（PDX：簇专家探针 × 蒸馏回注 × 影子原型环）

> 检索日期 2027-01-01，全部当日核验：[官网](https://unibot.unitree.com)（需浏览器 UA，裸 curl 567） · [提交模板](https://github.com/unitreerobotics/unibot_submission)（v2，最后 push 2026-08-21） · [HF 模型列表](https://huggingface.co/api/models?author=unitreerobotics) · [数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) · [UnifoLM-WLA-1.0-Base](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base) · [UnifoLM-VLA-Libero](https://huggingface.co/unitreerobotics/UnifoLM-VLA-Libero) · [UnifoLM-WMA-0-Base](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base) · 文献 arXiv:2001.06782 (PCGrad) / 2412.09858 (RLDG) / 2609.34250 (WAM-OPD) / 2502.19645 (OFT) / 2306.03310 (LIBERO)。承接第 6 轮 MCM（v6 清单）；本轮叠加 N13/N14 + N10/N4 增量 + 模板 v2 接口事实；冻结项维持并新增四条。

## 0. 创新点清单（持续迭代；状态：NEW / DEEPEN / KEEP / PRUNE）

### N1（KEEP）Torso 系动作分解 + 事件触发底盘重定位
- 不变（control_space=ee、torso 系不变量、事件触发 pivot、E2 kill-metric、增广幅度取 N12 实测 σ_i）。

### N2（KEEP，地板）可信度工程：恒定延迟 + 动作良构
- 不变（chunk 摊销 T_a=8、CUDA Graph 固定步时、超时返回上帧×0.98、护栏中间件、端口分桶队列）。
- 本轮增量：**支持模板 v2 的 observation-based frame-skipping stacking**（跳帧堆叠作为延迟预算的合法手段之一，影子评测器 N14 同步实现该开关；跳帧只用于把预算让给推理，不改变恒定节奏）。

### N3（KEEP）步分最大化行为策略
- 不变（永不空转/时间盒/恢复、R2P 按类别重试、N12 热点统计参数化触发阈值）。

### N4（DEEPEN）低成本基座路线：官方数据 + VLA-Base LoRA + WMA-0 增强
- 继承 v6 全部（LeRobot v3.0 管道 → LoRA SFT 均匀+两段式先发 → 合成 ≤25% → 蒸馏动作头保延迟）。
- 本轮增量①：**蒸馏动作头的目标函数升级为多教师 KL**（通才 + 所属簇专家，见 N13），压缩与能力回注一次训练完成；不再用纯自蒸馏。
- 本轮增量②：**许可路径明确**——蒸馏产物为 CC BY-NC-SA 衍生物：比赛部署可用；论文若需开源权重，须书面确认或整体迁 apache-2.0 底座（π0 系/OFT 系）。
- WMA-0-Base 维持 gated 挂起；**WLA-1.0-Base（apache-2.0、非 gated、用途未知）列为潜在替代 teacher，待官方技术报告**。

### N5 / N6 / N7（KEEP）动作护栏层 / 五泛化场景对策 / 软基座补偿三层
- 不变（含 N6 人为干扰重锚定冻结窗口；N7a 审计 E6 / N7b settle guard / N7c chunk 重锚定，E6/E8 闸门不变）。

### N8（KEEP，**连续第 3 轮核心押注池**）R2P 检索执行参数 + 会话内在线标定
- 不变（检索标量执行参数而非数据——与 DARP/检索-IL 一族差异化已锚定；簇级先验由 N12 供给；τ 纳入 N10 推理轴网格；E7 kill-metric 不变）。
- 本轮定位调整：让出「唯一主押注」位置给 N13-E13 闸门——**N8 管「推理期参数调对」，N13 管「训练期能力做上去」，两者互补不竞争**；若 E13 证实负迁移，N13 升主押注，N8 维持次押注。

### N9（KEEP，战略元规则）校准型提交：预注册因子化消融
- 不变（8 因子任务 = 每簇一代表：PlugCharger/StackBowls/PlacePhotoFrame/PackBag/FruitSorting/FoldTowel/PourOutMedicine/Unlock 吃 2³ 组合；H1–H3 不变）。
- 本轮增量：因子矩阵的**每轮迭代先过 N14 影子环**，真机预约只留给影子回归通过的候选。

### N10（DEEPEN）MixGov 四轴配比治理
- 继承 v6 全部（w_i ∝ n_i^α(1−ŝ_i)^β、四来源旋钮、两段式课程、E10 网格 ≤12×3 seeds rank-robust）。
- 本轮增量①：**ŝ_i 代理升级**——E13 簇探针影子成功率（若 E13 完成）> 回放+WMA-0 rollout 代理；配比网格用探针级代理重跑。
- 本轮增量②：**梯度余弦日志**（PCGrad 思想日志化）：按簇记录梯度余弦相似度，作为 E13 负迁移旁证与 β 调整信号；不做梯度手术全量实现（PRUNE）。

### N11（KEEP）Claim 三角 + 反向修剪规则
- Claim A（方法）= 权重冻结适配栈（N8+N7c+会话标定）；Claim B（系统）= 软基座 + 可信度感知服务（N7+N2）；Claim C（基准/数据）= Unibot-v1 审计（E6+E12）+ **32 任务人形 VLA 多任务训练小研究（E10 配比律 + E13 负迁移 + E14 蒸馏回注——本轮扩充，MTL/蒸馏证据全部落入 Claim C）**。
- 反向修剪规则不变；写作时间盒 ≤10% 不变。
- 本轮明确：**蒸馏权重因 CC BY-NC-SA 传染不进 Claim C 的开源包**，只发方法+审计数据。

### N12（KEEP）Mining 管道（成本≈0，全离线）
- 不变（8 簇表 / episode 级热点 / σ_i / 夹爪统计 / E6 残差）；继续为 N13 探针的簇划分与 R2P 先验供给燃料。

### N13（NEW · 本轮主矿）EXPro：簇专家探针 → 多教师蒸馏回注
- **动机**：通才赛道 = MTL 实战，负迁移必须被测量（PCGrad/task affinity 教训）；比赛只许单模型（control_space 互斥），簇专家不能上场——**但可以当 teacher**。榜首 <30%（工作假设）意味着头部空间在「能力缺口」，探针是唯一能同时回答「缺在哪 + 值不值 + 教给通才」的工具。
- **设计两半**：
  - **诊断半（E13 探针）**：8 簇各训一个 LoRA（共享 VLA-Base 底座，单 GPU <1 天/簇、可并行，簇内均匀 + σ_i 抖动增广），在 N14 影子环测簇上界 s_c；gap_c = s_c − 通才影子分（同簇任务）>0 显著 → 负迁移证据 → 聚合半立项；gap 平坦 → 探针降级为 ŝ_i 代理（反哺 N10），蒸馏层不立项。
  - **聚合半（E14 回注）**：多教师蒸馏——L = CE(student, a*) + λ·KL(student_chunk ‖ teacher_chunk)，teacher = 样本所属簇的专家 LoRA + 通才自身（自蒸馏项）；推理仍是单模型，零 MoE、零 adapter 切换、恒定延迟，完全合规。
- **与现有方案差异**：RLDG（arXiv:2412.09858）是通才→专家的 RL 蒸馏（能力分散）；EXPro 是簇专家→通才的监督 KL 回注（能力聚合），同底座 LoRA teacher 近零成本、训练期完成；multi-teacher distillation 一族在 CV 域，未进机器人动作域；WAM-OPD（2609.34250）蒸馏对象是 world action model 本体——三条边界都清晰。
- **所需资源**：8×LoRA 探针 ≈ 2–3 GPU·天（24–48GB 单卡并行/串行）+ 蒸馏 1–2 GPU·天；无真机（影子环先行，E14 终验用 N9 因子任务真机预约）。
- **落地步骤**：影子环就绪（N14）→ E13 探针 → gap 判定 → E14 蒸馏 → 影子回归 → N9 因子任务真机验证 → 结论进 Claim C。
- **kill-metric**：E13 平均 gap < 2pt → 蒸馏层不立项（探针仅作代理）；E14 蒸馏回注在影子+因子任务上无稳定增益 → 保留探针诊断、砍掉蒸馏。
- **风险**：探针过拟合簇内数据分布（与通才同数据同增广，公平比较）；KL 蒸馏把专家的错误先验也教进去（teacher 影子分低于通才的样本不进蒸馏 batch——按样本过滤而非按簇）；CC BY-NC-SA 传染（见 N4）。

### N14（NEW · 快速原型基建）ShadowBench 影子评测器
- **动机**：真机评测天级排队 vs 标准化 API 完全可模拟——把「改动→验证」从天级压到小时级，稀缺真机预约只给回归通过的候选。
- **设计**：按 README §2/§3 obs schema（4 相机、双系 EE、state_torso(6)、lower_body(15)、Dex1 夹爪）从 LeRobot v3.0 数据集回放 32 任务初始状态 → 被测模型出动作 → 录制真值帧做伪环境开环推进 + 容差判定 → 产出影子成功率、步骤分模拟、§6 延迟记录；支持 frame-skipping stacking 开关（与 N2 同步）。
- **定位纪律**：影子分 = 回归测试 + 排序参考，**不预测真机绝对值**（开环漂移 ≠ 真机闭环）。
- **所需资源**：纯本地，≈1 天工程；复用 N12 加载管道。
- **kill-metric**：E15 影子-真机秩相关 < 0.5 → 影子分降级为「接口回归测试」；接口回归（schema/端口/延迟契约）通过率必须 100%，不通过 = 一票否决。
- **风险**：开环漂移导致影子分失真（容差阈值按 E15 校准；影子分只做相对排序）。

### PRUNE（本轮）
- **新增冻结**：PCGrad/CAGrad 全量优化器实现（LoRA 场景收益低，降级为梯度余弦日志）；32 任务全量单任务探针（8 簇粒度已够，全量边际信息低）；on-policy 蒸馏（WAM-OPD 式，需真机/高保真 rollout，不可得）；多层特征蒸馏（动作 chunk KL 已够，特征层匹配工程重收益不确定）。
- **挂起（不冻结）**：WLA-1.0-Base 作为合成数据/蒸馏 teacher（用途待官方报告）；WAM 蒸馏族跟进（趋势观察）。
- 维持冻结：任务条件化 adapter / 双 LoRA 切换、RegMix-D 动态配比、IASN 演示压缩、HRT 独立实时调度、自建 10k 对抗数据集、π_base RL 双实现、WMA-0 物体移植合成。

## 1. 核心伪代码（v6 增量：探针 → 蒸馏回注 → 影子环；推理主循环不变）

```
# ── E13 簇专家探针（N13 诊断半；8 簇，单 GPU 并行，各 <1 天）──
for c in 8簇:                                # C1 插拔/C2 堆叠/C3 收纳/C4 打包/C5 分拣/C6 柔性/C7 液体/C8 锁
    LoRA_c ← SFT(VLA-Base, eps_c, jitter~σ_i)      # 簇内均匀 + 实测抖动，与通才同增广（公平）
    s_c    ← ShadowBench(LoRA_c, tasks_c)          # 簇上界（N14 影子环）
s_gen  ← ShadowBench(通才LoRA, tasks_all)
gap_c  = s_c − s_gen[tasks_c]                        # >0 显著 → 负迁移证据
# 旁证：训练日志按簇记录梯度余弦 cos(g_i, g_j)（PCGrad 日志化，不做手术）

# ── E14 多教师蒸馏回注（N13 聚合半；kill-metric: E13 gap≥2pt 才执行）──
for batch (x, task_i) in 32k eps:
    t      ← cluster(task_i)
    teach  ← LoRA_t.action(x)                    # 簇专家 teacher
    if ShadowBench(LoRA_t) ≤ s_gen[task_i]: skip # 影子分低于通才的样本不进 batch（防错误先验）
    L      = CE(student, a*) + λ·KL(student_chunk ‖ teach_chunk)
student ← 通才LoRA + 回注                            # 推理仍单模型：零 MoE/零切换/恒定延迟
# 小动作头（N4）同一目标函数联合蒸馏（多教师 KL，压缩+回注一步）

# ── N14 ShadowBench（快速原型回路，≈1 天工程）──
def ShadowBench(model, tasks):
    for eps in replay(tasks, obs_schema, frame_skipping=v2开关):
        a   = model(obs)                          # 经护栏中间件
        env ← env.step(真值帧, a, 容差)            # 开环伪环境推进
    return 影子成功率, 步骤分模拟, §6延迟记录       # 回归测试+排序参考，不预测绝对值

# ── 推理主循环：与 v5/v6 完全一致 ──
# on reset: θ_exec ← R2P.retrieve(instr, head_L)；每步: N1 分解 → N7c 重锚定 → N2/N5/N8 护栏 → N1 pivot → N8b 会话标定
```

## 2. 实验设计（E1–E15；E13–E15 本轮新增，影子环先行）

| 实验 | 内容 | 判据 |
|---|---|---|
| E13 簇探针与负迁移（N13 诊断半） | 8 簇 LoRA 影子上界 s_c vs 通才影子分；梯度余弦日志旁证 | 平均 gap ≥2pt → E14 立项；<2pt → 探针降级为 ŝ_i 代理，蒸馏层不立项 |
| E14 多教师蒸馏回注（N13 聚合半） | 通才+回注 vs 通才，影子环 + N9 八因子任务真机 | 影子稳定增益 + 因子任务真机不回退 → 并入 N4 主线；无增益 → 保留诊断、砍蒸馏 |
| E15 影子-真机校准（N14 kill-metric） | 影子分 vs 真机分秩相关（因子任务 8 点） | 秩相关 ≥0.5 → 影子分作排序参考；<0.5 → 降级为接口回归测试 |
| E10 配比网格（N10） | ≤12 配置 × 3 seeds；代理升级为探针级 ŝ_i（E13 完成后重跑） | 同 v6（min-task ≥3pt 立项精调，平坦退回两段式） |
| E11 claim 映射 / E12 审计 / E1–E9 | 继承 v6 | 同 v6 |

## 3. 部署拓扑（推理侧不变；训练侧新增「诊断→回注→回归」闭环）

```
[离线层] 32任务挖掘(N12) → 影子环(N14) ←——回归——┐
              ↓                                  │
        E13 簇探针 ×8 ──gap──> E14 多教师蒸馏回注(N13) → 多教师KL小动作头(N4)
              ↓ (ŝ_i 探针级代理)                  │
        E10 配比网格(N10) → 通才LoRA ──────────────┘
                                ↓
评测器 ──8765/8766/8767──> [端口进程 ×N]（reset/θ_session 隔离，并发队列）
                                ▼
                     [共享推理后端 ×1]（VLA-LoRA，CUDA Graph，恒定节奏，frame-skipping 开关）
                                │
                     [护栏中间件]（限幅/NaN/夹爪守卫/重锚定/pivot 保持）
                                ▲
                     [R2P 索引（FAISS，簇级参数先验）+ 会话标定器]
```

## 4. 风险表（增量；继承 v4–v6 全部条目）

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| 探针与通才不同增广导致 gap 虚高 | E13 | 探针与通才同数据同增广同影子协议，公平比较 |
| 蒸馏把专家错误先验注入通才 | E14 | 按样本过滤：teacher 影子分 ≤ 通才的样本不进蒸馏 batch |
| 影子分与真机脱钩，误导迭代方向 | E15 | 秩相关校准；影子分只做相对排序与回归测试，不做绝对预测 |
| 蒸馏产物 CC BY-NC-SA 传染，公开权重受限 | 论文期 | 比赛部署可用；论文只发方法+审计数据，或迁 apache-2.0 底座后开源；注册时书面确认 |
| WLA-1.0 用途不明，押错 teacher | N4/N13 | 挂起不冻结；默认 teacher 链不依赖 WLA（回放+WMA-0 兜底） |
| 官网 WAF（567）+ DDG 验证码，检索渠道不稳定 | 持续 | 官网带浏览器 UA；渠道按轮实测并记录 |
| 继承：代理-真机脱钩（E10）/ 增广模板过拟合 / 热点噪声 / 检索-IL 撞车 / 论文挤占 / 按任务切配置合规 / WMA-0 gated 矛盾 / 开放词汇错配 / 重锚定震荡 | 同 v4–v6 表 | 同 v4–v6 表 |

## 5. 本轮最大风险 + 一句话押注

**PDX 把训练管线变成「诊断→回注→回归」闭环，最大风险是影子环的开环漂移让所有本地结论失真——所以 E15 校准必须先于影子分被采信，且一切影子结论只做排序不做绝对值；其次最大风险仍是把未验证假设（pivot 接受度、计分规则、晃动量级）当事实堆叠——N9 闸门地位不因本轮任何新点而动摇。**

**一句话押注：本轮最值得押注是 N13-E13「簇专家探针」这个半步——8 个 LoRA、约 2–3 GPU·天的成本，同时回答负迁移是否存在（E13 gap）、给 N10 供给最贴近成功率的 ŝ_i、给 E14 蒸馏回注备好 teacher、给 N14 影子环提供首批负载；gap 成立则蒸馏回注顺理成章，gap 不成立则我们只花了三天买断「均匀配比已够」的安心——N8 押注池地位与 N2 地板、N9 闸门的执行次序不变。**
<!-- ARTIFACT:END -->