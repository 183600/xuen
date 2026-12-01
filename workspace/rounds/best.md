<!-- IDEA:START -->
**灵感词**：隐私保护、模型量化、成功率

**继承关系**：状态文件上一轮为第 11 轮（新循环第 1 轮，灵感词：中间件/跌倒恢复/并发推理，新增 IP-U-27/28/29、修剪 IP-U-05、有效 22 项）。本轮为研究进程第 12 轮（新循环第 2 轮），在其上「深化+修剪」：

1. **新增 IP-U-30「任务感知量化推理栈 Q-Stack」（P0，推理系统）**：L_infer 是 stall 与异步引擎吞吐的总闸门（§2.29 杠杆②）、显存是 best-of-K 的 K 上限、边缘层（IP-U-19）可行性取决于量化档位——三个瓶颈同一手段。六篇 2026-10~11 VLA 量化文献（F91）积木齐备：Quantize by Doing 证明**任务成功率可直接指导混合精度分配**（敏感度数据源=IP-U-25 记分卡）；Quantizing in the Loop 证明**静态 demo 校准在部署分布下塌陷**（我们有孪生五轴偏移+真机日志=部署分布校准集，drift-aware 校准是我们的天然优势）；LoopQ 确立**量化 VLA 只能用闭环任务成功率验收**（E46 门）；KV 量化簇（F92）把候选预生成的显存账减半再减半。
2. **新增 IP-U-31「隐私与资产防护层 PrivacyGuard」（P1，合规/资产）**：F90 官方 runs 页明文「所有模型……查看完整评测视频」——**评测产物默认公开**，我方失败模式公开可见（竞争情报双向流动）；我方 API 公网可达（F82 第 5 步）=可被对手探测（模型窃取侧信道，文献零命中 F95=无人防御过）；IP-U-26 联邦出域需 DP 才可部署。设计全部 fail-soft：资产三层分层、统计出域 DP 噪声、反探测 log-only 监测（绝不改变评分路径——合规红线承 OQ39）、行为水印。这是保险型创新点：EV 不在加分而在避损（判别器泄露=best-of-K 验证器优势清零）。
3. **修剪 1 项**：IP-U-20（服务级分层长期记忆）并入 IP-U-26（L1 联邦桶）+ IP-U-21（L2 巩固）——其分层 TTL/检索语义已被两者的桶设计与 MDL 门覆盖。新增 2、修剪 1，有效 **23 项**。

**直觉（先给直觉）**：

1. **「模型量化」——量化是唯一同时松绑三个瓶颈的手段，而且它把"成功率"从模型能力问题变成了预算分配问题。** 异步候选引擎（IP-U-27）上线后，我的 GPU 同时背三样东西：单候选延迟（stall）、K 路候选的显存、验证器的打分开销。量化同时松绑三者：W8A8 把 L_infer 砍三成、KV-INT8 把同显存下的 K 从 4 抬到 8、边缘层只有 W4 才放得下（IP-U-19 解锁）。更妙的是 2026-10~11 这批文献把最难的两件事做完了：怎么按任务成功率分精度（Quantize by Doing）、怎么用部署分布而非静态 demo 校准（Quantizing in the Loop）——后者恰好是我们独有的资产（孪生+真机日志），静态校准集是别人的缺陷、不是我们的。
2. **「隐私保护」——这场比赛里隐私不是合规负担，是资产保卫战。** F90 证实官方将公开所有模型的完整评测视频：我的每一次失败都在给对手上情报课；反过来，对手能构造 obs 序列探测我的 API（模型窃取侧信道），而文献检索确认机器人策略窃取防御是零命中空白（F95）——空白=无人做过、也无人防过。隐私层的三件事全部 fail-soft：判别器与失败签名库永不进公开物、联邦统计出域加 DP 噪声、探测行为 log-only 监测——任何改变评分路径的"防御"都会踩 OQ39 合规雷区，所以防线只在数据侧与监测侧。
3. **「成功率」——榜首 <30% 的成功率，本质是一笔没人认真做账的预算。** 同一份 GPU 预算有两种花法：花在 A=单候选更快（量化/剪枝/投机→stall↓→步分↑）、花在 B=K 路候选搜索（成功率→p_K）。E-TTS（F94）证明具身测试时扩展是成立的研究方向，但它们假设任务内自由调节推理次数；远程步分制协议内「预算-成功率-步分三角」无人做。量化做大总盘子：显存松绑让 K 4→8（oracle 0.959→0.998，验证器后 ~0.92 vs 0.89）、延迟松绑让同墙钟装得下更强验证器。成功率杠杆排序照旧吃最差任务分位，本轮补段级分解（IP-U-25）：成功率=段通过率连乘，归因到 approach/grasp/transport/place。

**严谨定义（再给定义）**：

1. **Q-Stack（任务感知量化推理栈）**：三层——①混合精度分档（视觉塔 W4A8/语言干 W8A8/动作头与验证器 FP16，分档依据=逐层任务成功率敏感度，数据源=IP-U-25 记分卡，Quantize by Doing 语义）；②KV 量化（候选预生成路径 KV-INT8/INT4，SemKV/VecInfer 语义，K 显存账 ×2~4）；③校准分布=孪生五轴偏移+真机日志（drift-aware，Quantizing in the Loop 语义）。验收=闭环任务成功率（LoopQ 语义，E46 门：平均损失 ≤1pt、无单任务塌陷 >3pt）+FP16 热切换回退（EvalBus 承 R-U-51 机制）。
2. **PrivacyGuard（隐私与资产防护层）**：暴露面×对策——①出向（F90 评测视频公开）：资产三层=公开层（仓库/接口文档）｜私有层（判别器权重/失败签名库/回放日志）｜受控层（联邦统计出域）；②入向（API 可探测）：log-only 探测监测（obs 分布外指纹→告警，不改变响应）+行为水印备举证；③联邦出域（IP-U-26）：统计侧 Laplace/Gaussian 噪声（n 大时效用损失 ~1/n 可忽略）、参数侧 DP-SGD+三关承前。
3. **统一预算观（成功率词的落点）**：推理预算 B=(GPU 时/步, 显存)；花法 A=单候选加速→stall↓→步分↑；花法 B=K 候选→成功率 p_K^v；量化做大 B。决策变量=(K, 量化档, 验证器强度) 的联合查表，按任务速度分档（快任务 K=1+激进档、慢/放置任务 K=4~8+保守档），E47 扫描出 (成功率, 步分) Pareto 前沿。

**关键洞见**：第 6~11 轮依次证明「服务架构=模型」「元数据=模型」「训练信号可设计」「协议=可对齐分布」「评测运营=信息资产」「边界内侧的每一毫秒与每一次失败都可经营」；本轮补第七块——**推理预算是可经营的稀缺资源：做大它（量化）、花对它（K×延迟的联合分配）、看住它的产物（隐私）**。量化不是"把模型压小"的运维琐事，而是 best-of-K 杠杆的放大器（K 4→8、oracle 0.959→0.998）与边缘层（IP-U-19）的解锁钥匙；隐私不是文档义务，而是验证器资产（判别器/失败签名库）的保管责任——F90 的评测视频公开政策让这笔资产时刻暴露在对手视线里。

**一句话押注**：押 **IP-U-30（Q-Stack）× IP-U-27（异步候选引擎）的联合预算优化**——量化是唯一同时松绑「延迟、显存、边缘可行性」三瓶颈的手段，且无论 E41 探测出协议允许预提交（收益走 K↑ 与边缘层）还是只许串行（stall 直接 450→330ms，−27%），它都付账；六篇量化文献（F91）+五篇 KV 文献（F92）备齐积木，差的是「成功率指导混合精度×部署分布校准」在步分制协议内的组装。PrivacyGuard（IP-U-31）作为保险随 EvalBus 链上线。

**本轮最大风险（一句话）**：量化在长尾任务的成功率塌陷（≤2bit 已知塌陷、W4 未验证）——必须先过 E46 全 32 任务闭环回归门（LoopQ 语义：用任务成功率而非困惑度验收，单任务塌陷 >3pt 即否决）并保留 FP16 热切换回退，才准上线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 12 轮（新循环第 2 轮；灵感：隐私保护 / 模型量化 / 成功率）

> 轮次说明：上一轮为第 11 轮（新循环第 1 轮，灵感：中间件/跌倒恢复/并发推理，新增 IP-U-27/28/29、修剪 IP-U-05，有效 22 项）。本轮在其上「深化+修剪」：新增 IP-U-30（任务感知量化推理栈 Q-Stack）、IP-U-31（隐私与资产防护层 PrivacyGuard）；修剪 IP-U-20（并入 26/21）；深化 IP-U-01/08/09/19/25/26/27。新增 2、修剪 1，有效 **23 项**。§2.1~2.31、E1~E45、R-U-01~51、开放问题 1~39 承前有效，不再重述。

## 0. 本轮核查更新（新增 F90~F95，检索日 2026-12-01）

| # | 事实 | 来源 |
|---|---|---|
| F90 | **runs.html 复查原文确认公开政策**：「所有模型在 UniBot-V1 挑战赛任务上的运行记录 支持按用户、模型、任务过滤，点击详情查看完整评测视频」——评测产物（含我方完整失败过程）默认对全部参赛者公开；表格仍「Coming Soon」（F83/F78 维持）。竞争情报双刃剑：对手的失败我可见，我的失败对手也可见 | https://unibot.unitree.com/runs.html |
| F91 | **VLA 量化簇（6+1 篇，2026-08~11，OpenAlex 检索）**：Quantizing in the Loop: Drift-Aware Ultra-Low-Bit VLAs（2026-11-23，PTQ 在 ≤2bit 塌陷，根因=静态 offline demo 校准与部署分布错配→drift-aware 校准）；LoopQ: Fair, Closed-Loop Evaluation of Quantized VLAs（2026-11-03，量化 VLA 必须闭环任务成功率评测、PTQ 方法间缺乏公平对比）；Quantization-Aware Buffer Distillation（2026-11-02，存储受限蒸馏）；SACQ: Structure-Aware Codebook Quantization（2026-10-30，超低位宽码本）；**Quantize by Doing: Task-Guided Mixed-Precision Quantization（2026-10-28，任务成功率直接指导混合精度分配）**；TRIAD（2026-10-21，混合精度×算子融合×片上复用联合设计，车载 NPU batch-1）；Product-Quantized Experience Archives（2026-08-09，经验库 PQ 压缩） | api.openalex.org（title.search，2026-12-01） |
| F92 | **KV cache 量化簇（5 篇，2026-05~09）**：KV Cache Quantization Survey（2026-09-01，KV 是输入相关激活、与权重性质不同）；SemKV（2026-08-28，质量悬崖引导混合精度）；WindowQuant（2026-07-24，VLM 窗口级混合精度 KV）；VecInfer（2026-06-03，离群抑制向量量化）；TriAxialKV（2026-05-16，agentic 负载极端低精度 KV） | api.openalex.org（2026-12-01） |
| F93 | **Beyond LLM Serving: Characterizing VLA Workloads for Embodied AI System Design**（ACM，DOI 10.1145/3845814.3850089）：「机器人运行时每个控制周期设定推理 deadline，超时=机器人在 stale obs 上行动，降低任务成功率」；batch-1 边缘执行在 LLM serving 设计点之外——IP-U-27 的 stall/staleness 数学与「VLA 需要专用系统设计」的独立系统侧佐证 | api.openalex.org（2026-12-01） |
| F94 | **E-TTS: A New Embodied Test-Time Scaling Framework for Robotic Manipulation**（2026-09-14）：具身测试时扩展（test-time scaling）在操作任务上成立——但其假设任务内自由调节推理次数/本地部署；远程步分制协议内「预算-成功率-步分三角」仍空白 | api.openalex.org（2026-12-01） |
| F95 | **隐私簇稀薄确认**：LDP-FL 分布式机器人车队（2025-06-08，IoRT/车联域）、FL+DP 抗 DDoS IoRT（2025-04）、FedCGVR 联邦多智能体可信聚合（2026-12~2027-01）、安全生成数字孪生 UAV（2026）；**title.search「model extraction robot policy」零命中**——机器人策略窃取/防御文献空白，竞赛服务语境更空白 | api.openalex.org（2026-12-01） |
| F96 | **复核维持**：官网四页（challenges 32 任务/32000 演示/169h、七步第 5 步「observation→action 的 API 服务」、第 7 步实时上榜、T00 得分点 UI；leaderboard「Ranking · Live」+Coming Soon 无模型——F82/F84/F80 维持，头部 <30% 承 F71 系）；GitHub unibot_submission 最新 commit 仍 edd0a1c9（2026-08-21，F85 维持）；**F86 扩展**：HF unitreerobotics 命名空间 2026-11-16~11-23 新增/更新 G1_Dex1_Fold_Clothes、G1_Brainco_Make_Sandwich、G1_Dex1_Assemble_Stool、G1_Dex1_Wash_Cherries、G1_Dex1_Toolbox_Storage、G1_Dex1_Tie_Sandal_Straps、G1_Dex1_Store_Earphones、G1_Dex1_Storage_For_Emergency_Kit、G1_Dex1_Store_The_Badminton_Balls、G1_Dex1_Take_Out_The_Fan_And_Turn_It_On、G1_Dex1_Pink_Tool_Storage_Hard + unitree_sim_isaaclab_usds（11-23）——收纳/存储/装配主导再获佐证（F75 place-dominant）；`unitreerobotics/unibot-v1-challenge` API 返回鉴权错误（疑似 gated/未公开列出） | 官网四页 / api.github.com / huggingface.co/api（2026-12-01） |

**上轮结论存废**：F82~F89 复核全部维持（F90/F96）；上轮 §2.29~2.31、E41~E45、R-U-49~51、开放问题 37~39 全部保留。新事实不推翻上轮，只扩展（量化簇、KV 簇、隐私空白确认、评测视频公开政策原文、VLA 系统刻画佐证）。

## 1. 三个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 模型量化 | F91 六篇 VLA 量化（成功率指导混合精度/部署分布校准/闭环验收）+ F92 KV 簇 + F93 系统刻画 | 量化不是运维琐事而是 best-of-K 杠杆放大器：L_infer↓（stall/串行 stall）、显存↓（K 上限↑）、边缘层解锁（IP-U-19）；校准分布=我们独有的孪生+真机日志 | IP-U-30 新增（P0）；§2.32 |
| 隐私保护 | F90 评测视频默认公开政策；F95 策略窃取防御文献零命中 | 资产保卫战：失败模式公开=对手情报课；API 可探测=模型窃取侧信道；联邦出域需 DP 才可部署——全部 fail-soft，绝不改变评分路径 | IP-U-31 新增（P1）；§2.34 |
| 成功率 | F94 E-TTS 具身测试时扩展成立（但本地自由调节假设）；F93 deadline 超时→成功率下降 | 成功率=一笔预算：花法 A（单候选加速→步分）×花法 B（K 候选→成功率）；量化做大总盘子；边际增益吃最差任务分位+段级分解 | §2.33；深化 IP-U-25/27/08/01 |

## 2. 定量推导（承前 §2.1~2.31；本轮 §2.32~2.34）

### 2.32 量化账：三瓶颈一手段（IP-U-30）

```text
底座承 F81（官方 UnifoLM 系，先验 7B 级）：FP16 杠重 ≈14GB。

瓶颈① L_infer（云层 stall）：
  W8A8（SmoothQuant/AWQ 类先验）：L_infer 350→230~245ms（−30~45%）
  串行回退模式（若 E41 探测出协议只许串行）：stall 450→330ms（−27%）→ 步分直接受益
  预提交候选模式：stall'=L_verify+L_kv+L_net≈180ms（验证器主导）——
    量化在此模式的收益转移到「同预算承担更强验证器/更大 K」（见 §2.33）
瓶颈② 显存（K 上限）：
  KV 账（7B：32 层×GQA 8 头×head_dim 128，FP16）≈ 2×32×8×128×2B=128KB/token
  候选预生成 K=4×~1k token ≈ 512MB；K=8 ≈ 1GB（云层 80GB 非瓶颈）
  边缘层（24GB 级）：FP16 杠重 14GB 挤占运行时 ⇒ 唯有 W4（3.5GB）可行——
    IP-U-19 边缘层由量化解锁；KV-INT8 后边缘层也可承载 K=2~4 候选
瓶颈③ 校准分布（成功率风险源头）：
  Quantizing in the Loop（F91）：静态 demo 校准在部署分布下塌陷（≤2bit）
  ⇒ 校准集=孪生五轴偏移+真机日志（部署分布，我们的独有资产）
  Quantize by Doing（F91）：混合精度按任务成功率敏感度分配
  ⇒ 敏感度数据源=IP-U-25 记分卡（零额外标注）
分档策略：视觉塔 W4A8（冗余高）｜语言干 W8A8｜动作头+验证器 FP16（保守）
交换曲线先验：W8A8 <0.5pt、W4A16 ~1pt、≤2bit 塌陷（F91）⇒ 激进档只上非关键路径
验收：E46 闭环回归（LoopQ 语义：任务成功率验收，非困惑度代理）
```

### 2.33 成功率×步分的统一预算账（成功率词落点）

```text
资源：推理预算 B=(GPU 时/步, 显存)；花法 A=单候选加速（量化/剪枝/投机→stall↓→步分↑）；
      花法 B=K 路候选搜索（成功率 p_K^v）。量化做大 B 的两个维度。

数字例（承 §2.29 杠杆③，p=0.55）：
  K=4：oracle 1−0.45^4≈0.959 → 验证器后 ≈0.89（承前）
  K=8（KV-INT8 后同显存可承载）：oracle 1−0.45^8≈0.998 → 验证器后 ≈0.92~0.93
  ⇒ +3~4pt 成功率，零权重变更、零新增数据
联合决策变量：(K, 量化档, 验证器强度) 查表 × 任务速度分档：
  快任务（步分主导）：K=1 + 激进量化档 → 墙钟最小化
  慢/放置任务（成功率主导）：K=4~8 + 保守档 → F86 语料 place-dominant 下这是大头
E47 扫描产出 (成功率, 步分) Pareto 前沿；判据=前沿支配串行 FP16 基线
边际排序（承 IP-U-01/08）：平均成功率=Σ w_task·s_task，增益集中最差任务分位；
  本轮深化：s_task=∏_段 (approach/grasp/transport/place) 通过率 → 段级损失归因
  （IP-U-25 记分卡扩展；判别器训练数据按段加权）
空白确认：E-TTS（F94）假设任务内自由调节推理次数；F93 刻画了 deadline-staleness-
  成功率链但停在系统层——「远程步分制协议内的预算-成功率-步分三角」无人做
```

### 2.34 隐私账：暴露面×对策×EV（IP-U-31）

```text
暴露面①（出向）：F90 评测视频默认公开 ⇒ 我方每次失败=对手情报课；
  对策=资产三层：公开层（提交仓库/接口文档）｜私有层（判别器权重、失败签名库、
  回放日志——永不进任何公开物）｜受控层（联邦统计出域）
  EV=避损：判别器泄露 ⇒ best-of-K 验证器优势清零（IP-U-27 杠杆③依赖它）
暴露面②（入向）：我方 API 公网可达（F82 第 5 步）⇒ 对手可构造 obs 序列探测策略
  （模型窃取侧信道）；F95 零命中=无先例可循（防御与攻击皆空白）
  对策=log-only 探测监测：obs 分布外指纹检测→告警记录，绝不改变响应——
  任何评分路径上的区别对待都触碰 OQ39 合规边界（fail-soft 红线）
  附：行为水印（冗余动作模式嵌入）备被窃取后举证
暴露面③（联邦出域）：IP-U-26 统计侧钩子把 episode 级统计送出域
  对策=Laplace/Gaussian 噪声（ε~1/集类型）：n 大时效用损失 ~1/n 可忽略（先验 <1%）；
  参数侧（若共享适配器）DP-SGD + 三关承前（MDL 门+SRS 冻结+ID 回退）
EV 框架：隐私层是保险型创新点——不加分，防清零；上线成本低（1 人周级，宿主 EvalBus）
```

## 3. 研究空白矩阵 v9（新增量化簇/隐私簇；承前结论：无 ≥3 命中）

约束口径承前：**C1** 固定接口 chunk 评测（远程 API）；**C2** 无力/触觉；**C3** 桌面人形+pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。◐=部分相关。

| 论文簇 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| VLA 量化簇（Quantize by Doing / Quantizing in the Loop / LoopQ / SACQ / TRIAD / QA-Distill，F91） | ✗ | ✗ | ◐ | ✗ | ◐ | 全部本地/边缘部署假设、以吞吐-显存为目标；无「任务成功率指导混合精度×部署分布校准×步分制评分」的协议内组装 |
| KV 量化簇（SemKV / WindowQuant / VecInfer / TriAxialKV，F92） | ✗ | ✗ | ✗ | ✗ | ✗ | LLM/VLM 长上下文语境；无「KV 量化×best-of-K 候选显存账」组合 |
| VLA 系统刻画（Beyond LLM Serving，F93）与具身 TTS（E-TTS，F94） | ◐/✗ | ✗ | ◐ | ✗ | ◐ | 系统层/本地部署；无远程评分协议内的预算-成功率-步分三角 |
| 隐私/联邦机器人簇（LDP-FL 车队 2025 / FedCGVR / UAV 安全孪生，F95） | ✗ | ✗ | ✗ | ✗ | ✗ | IoRT/车队/无人机域；「model extraction robot policy」零命中——策略窃取防御与竞赛资产保护双空白 |
| 并发推理簇、跌倒恢复簇、联邦 VLA 簇、TTA 风险簇、失败归因簇等（F87/F88/F76/F79/F69 承前） | ✗/◐ | ✗/◐ | ◐ | ✗ | ◐ | 承前结论不变（空白格⑪⑫维持） |

**矩阵结论 v9**：仍无 ≥3 命中；C1∩C4、C2∩C4 依然为空。空白格更新为十四个（承前①~⑫）：⑬**「任务感知量化×候选搜索×步分制评分的联合推理栈」**——量化簇与 KV 簇全在本地部署/长上下文语境，无人在远程评分协议内把量化当 best-of-K 杠杆放大器（IP-U-30 独占）；⑭**「评测服务资产化语境下的隐私计算」**——评测视频公开政策（F90）下的资产分层、策略窃取防御（F95 零命中）、联邦统计 DP 三件事无人在竞赛服务语境做过（IP-U-31 独占）。

## 4. 创新点清单 v12（23 项有效；★=本轮深化/改写/新增）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v12 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | ★ 量化把集内步数余量再放大（串行模式 stall −27%；§2.33 联合查表） |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 不变 |
| IP-U-03 | 失败挖掘 + 五轴协议对齐增广数据引擎 | P0 | 不变（承上轮 Kintsugi 收据） |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | 不变 |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | ★ 预算分配决策变量扩展为 (K, 量化档, 验证器强度) |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | ★ 速度0 职责新增 E46~E49 演练（量化回归/预算前沿/KV 审计/隐私演练） |
| IP-U-13 | 预测占据动态避障层 | P1 | 不变 |
| IP-U-14 | 官方 UnifoLM 底座栈利用 | P0（门） | 不变（量化对象即此底座；语料承 F96） |
| IP-U-16 | 跨任务操作知识图谱 OG-KG v2 | P1 | 不变 |
| IP-U-17 | 关节空间优先的混合执行层 | P1 | 不变 |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | ★ 矩阵 v9：新增空白格⑬⑭ |
| IP-U-19 | 云边协同双速服务架构 | P0 | ★ 边缘层由 W4 量化（3.5GB）解锁，KV-INT8 后边缘层可承载 K=2~4 |
| IP-U-21 | KG 模式归纳-巩固引擎 SICE | P0 | ★ 承接 IP-U-20 的 L2 巩固语义（MDL 门承前） |
| IP-U-22 | KG 编译的符号运行时监督器 SRS | P1 | 不变 |
| IP-U-23 | 放置闭环原语 PLC | P1 | 不变 |
| IP-U-24 | OOD 感知路由与跨集边际化 | P0 | 不变（router 承 EvalBus） |
| IP-U-25 | 失败归因记分卡与评测日志资产化 | P0 | ★ 段级成功率分解（approach/grasp/transport/place 连乘归因）；记分卡兼任量化敏感度数据源 |
| IP-U-26 | Episode 级联邦聚合 | P1 | ★ 统计出域加 DP 噪声后才可部署（与 31 绑定）；承接 IP-U-20 的 L1 联邦桶 |
| IP-U-27 | 并发推理服务层（异步流水线+预提交候选验证） | P0 | ★ KV 量化放大 K（4→8，验证器后 ~0.92）；决策变量并入联合查表 |
| IP-U-28 | 防跌门与恢复层 | P1 | 不变 |
| IP-U-29 | EvalBus 评测中间件拦截器链 | P0（架构） | ★ 旁路新增 probe_monitor 拦截器（log-only，宿主 IP-U-31） |
| IP-U-30 | ★ 任务感知量化推理栈 Q-Stack（新增） | **P0** | 重写见下 |
| IP-U-31 | ★ 隐私与资产防护层 PrivacyGuard（新增） | **P1** | 重写见下 |
| ~~IP-U-20~~（并入 26/21） / ~~IP-U-05~~（并入 29） / ~~IP-U-07~~（并入 22） / ~~IP-U-12~~（并入 19） / ~~IP-U-10~~（并入 08） | — | — | 承前+本轮退役 |

### IP-U-30 ★ 任务感知量化推理栈 Q-Stack（新增 P0）

- **动机**：F91/F92（六篇 VLA 量化+五篇 KV 量化积木齐备）+ §2.32 三瓶颈账：L_infer 是 stall 总闸门（串行模式直接 −27%）、显存是 best-of-K 的 K 上限（KV-INT8 后 K 4→8，验证器后成功率 +3~4pt）、边缘层唯有 W4 可行（IP-U-19 解锁）。无论 E41 探测出协议允许预提交（收益走 K 与边缘层）还是只许串行（stall 直接受益），量化都付账——鲁棒押注。
- **与现有方案差异**：量化簇以吞吐/显存为目标、静态 demo 校准、本地部署假设；本项把量化当**成功率杠杆放大器**：混合精度由任务成功率敏感度指导（数据源=IP-U-25 记分卡，Quantize by Doing 语义）、校准分布=孪生五轴偏移+真机日志（drift-aware，Quantizing in the Loop 语义——静态校准是别人的缺陷、部署分布校准是我们的独有资产）、验收=闭环任务成功率（LoopQ 语义，E46 门）。
- **技术可行性**：高（PTQ 为主、无需重训；W4A8 视觉塔有 TR IAD/F91 先验）；核心不确定=W4 档在 32 任务长尾上的塌陷幅度。
- **所需资源**：自有 GPU（已部署）；校准集=孪生+历史日志（零新增标注）；离线标定算力少量。
- **落地步骤**：①逐层敏感度分析（记分卡数据）定分档；②W8A8 全栈上线+E46 回归门；③KV-INT8 进异步引擎（E48 审计）+K 4→8；④W4A16/W4A8 边缘档（E46 通过后启用 IP-U-19 边缘层）；⑤量化档入 EvalBus 热切换配置（FP16 回退开关）。
- **风险**：R-U-52（长尾塌陷）；R-U-54（KV 量化噪声污染验证器 argmax）。

### IP-U-31 ★ 隐私与资产防护层 PrivacyGuard（新增 P1）

- **动机**：F90（评测视频默认公开——我方失败模式全程可见）+ F95（策略窃取防御文献零命中）+ IP-U-26 部署前提（联邦出域无 DP 即不可上）。三个暴露面（§2.34）：出向（资产泄露=验证器优势清零）、入向（API 可探测）、联邦出域（统计出域）。
- **与现有方案差异**：隐私文献在 IoRT/车队/无人机域（F95）；本项是**竞赛服务语境**的资产保卫：资产三层分层、log-only 反探测（绝不改变评分路径——与任何「对抗性防御」文献的主动扰动路线相反，主动路线在评分语境=违规风险）、联邦统计 DP（n 大时几乎免费）。
- **技术可行性**：高（全部为成熟组件：DP 噪声、分布外检测、访问控制）；成本 1 人周级，宿主 EvalBus（probe_monitor 旁路拦截器）。
- **所需资源**：无新数据/算力；条款审计需通读参赛手册（登录墙承 F73，OQ40）。
- **落地步骤**：①资产三层清单定稿（判别器/失败签名库/回放日志入私有层）；②联邦统计 DP 噪声上线（E49 效用曲线）；③probe_monitor log-only 上线（E49 假阳率审计）；④行为水印设计（P2）；⑤条款审计（评测视频/他人数据训练许可，OQ40）。
- **风险**：R-U-53（隐私措施触碰合规边界——缓解=全部 fail-soft+OQ40 先行）。

### 其余项 v12 修订摘要

- **IP-U-01**：量化把步数余量再放大——串行模式 stall 450→330ms（−27%）；联合查表 (K, 量化档) 按任务速度分档（快任务激进档+K=1，慢/放置任务保守档+K=4~8）。
- **IP-U-08**：预算分配决策变量扩展为 (K, 量化档, 验证器强度)；E47 Pareto 前沿为其输入。
- **IP-U-09**：速度0 职责新增 E46 量化闭环回归、E47 预算前沿扫描、E48 KV 审计、E49 隐私演练。
- **IP-U-19**：边缘层可行性结论反转——FP16 杠重 14GB 不可行 → W4 3.5GB+KV-INT8 可行，边缘层从「储备」升为「量化门后启用」。
- **IP-U-21/26**：承接 IP-U-20 退役的 L1/L2 语义（L1 联邦桶归 26、L2 巩固归 21）；26 的统计出域与 31 的 DP 噪声绑定后方可部署。
- **IP-U-25**：段级成功率分解——s_task=∏_段(approach/grasp/transport/place)，损失归因到段；记分卡数据兼任 IP-U-30 逐层敏感度分析与 IP-U-27 判别器训练（三消费方一数据源）。
- **IP-U-27**：KV-INT8 后 K 4→8（验证器后 ~0.92 vs 0.89）；异步引擎决策变量并入联合查表；KV 量化噪声经 E48 审计后才启用。
- **IP-U-29**：旁路拦截器新增 probe_monitor（log-only，fail-open）。

## 5. 算法骨架（Policy_Step v12；★=本轮新增/改写）

```text
Algorithm: ★QStack_v12（离线标定+在线分档；承 Quantize by Doing / Quantizing in the Loop 语义）
1.  sens ← layer_sensitivity(IP-U-25 记分卡, 孪生五轴偏移集)   # 逐层任务成功率敏感度
2.  config ← mixed_precision_plan(sens):                        # 分档
      vision_tower→W4A8 | lm_backbone→W8A8 | action_head/verifier→FP16
3.  calib ← deploy_dist_set(孪生偏移, 真机日志)                 # 部署分布校准（非静态 demo）
4.  return apply_quant(config, calib, kv=INT8)
# 热切换：quant_profile ∈ {FP16, W8A8+KV8, W4A16+KV8} ∈ EvalBus 配置，E46 门后才切

Algorithm: ★PrivacyGuard_v12（宿主 EvalBus；全部 fail-soft）
1.  on response_submit: probe_monitor(obs_t, ctx)               # 旁路，log-only
2.      if ood_fingerprint(obs_t): alarm()                     # 不改变响应（合规红线）
3.  on fed_export(stats): stats' ← stats + Laplace(Δf, ε_tier) # IP-U-26 出域加噪
4.  asset_acl: {verifier_w, failure_signatures, replay_logs} → PRIVATE
# 水印（P2）：冗余动作模式嵌入 → 被窃取可举证

Algorithm: AsyncChunkEngine_v11 → v12（仅两处改动）
4'.  scores ← [verifier(c, obs_{t+Δ}; kv_int8) for c in Cands]  # K∈{4→8}, E48 一致率门
5'.  (K, quant_profile) ← joint_lookup(task_speed, E47_frontier) # 联合查表

Algorithm: EvalBus_v11（承前）＋ probe_monitor（旁路第 4 拦截器，fail-open）
Algorithm: FallGuard_ReErect_v11 / FedAggregator（+DP 出域）/ FailureAttributor
           （+段级分解）/ PlacementCloser / OODRouter / EdgeKernel(W4 档, 量化门后) /
           Consolidator(+L2 承 20) —— 承前 v11 契约不变
# metadata 声明模板承前（T_a*、obs 最小键集、image_resize[240,320]）
```

## 6. 实验设计（E1~E45 承前；新增 E46~E49）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E46 量化闭环回归（LoopQ 语义） | IP-U-30/25/09 | 孪生全 32 任务×五轴偏移 × 量化档 {W8A8, W4A16, W4A8+KV8}；校准集 A/B（静态 demo vs 部署分布） | 逐任务成功率、平均成功率、L_infer 实测 | 平均损失 ≤1pt、无单任务塌陷 >3pt、L_infer −30%+；校准 B 优于 A（验证 drift-aware 收益） |
| E47 预算前沿扫描 | IP-U-30/27/08 | K∈{1,2,4,8} × 量化档 {FP16, W8A8, W4A16} × 任务速度档；孪生 | (平均成功率, 步分) Pareto 前沿 | 前沿支配串行 FP16 基线；快/慢任务最优解异构（验证分档必要性） |
| E48 KV 量化审计 | IP-U-30/27 | KV {FP16, INT8, INT4} × Δ staleness 扫描 × 验证器 argmax 一致性 | 候选选择一致率、成功率回退、显存账 | INT8 一致率 ≥98% 且回退 <0.5pt 方可启用；INT4 记录不启用 |
| E49 隐私演练 | IP-U-31/26/29 | DP 噪声效用曲线（ε∈{0.5,1,4} × n∈{10²,10³,10⁴}）；probe_monitor 假阳率审计（孪生+正常流回放） | 联邦统计效用损失、假阳告警率、私有层零泄露核查 | 统计效用损失 <1%（n≥10²）；假阳 <5%/集；私有层内容零出现在公开物 |

## 7. 风险表 v12（R-U-01~51 承前；新增 R-U-52~54）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-52 | **量化长尾塌陷**：W4/激进档在小样本任务上成功率骤降（≤2bit 已知塌陷，F91）；步分收益掩盖个别任务归零 | 中高 | E46 逐任务门限（单任务 >3pt 即否决该档）+动作头/验证器保守 FP16+quant_profile 热切换回退（承 R-U-51 机制）+校准集用部署分布（drift-aware） |
| R-U-53 | **隐私措施触碰合规边界**：反探测若改变响应=对评测输入区别对待；DP 参数误伤联邦效用 | 低中 | 全部 fail-soft/log-only 设计+OQ40 条款审计先行+E49 假阳率门+DP 只上出域统计不上评分路径 |
| R-U-54 | **KV 量化噪声污染验证器 argmax**：INT8 KV 重打分与 FP16 选择不一致→best-of-K 选中次优候选，反噬杠杆③ | 中 | E48 一致率 ≥98% 门+关键段（验证器打分）回退 FP16 KV+选择分歧日志入 IP-U-25 |

## 8. 开放问题（承前 1~39；新增 40~42 按 ROI 排序）

40. **评测运行数据权属与许可**：runs 公开的完整评测视频（F90）能否用于我方训练/归因？他人 episode 数据引用边界？私有层资产在条款下的定义？——手册（登录墙承 F73）通读+必要时主办方确认；先于一切公开数据复用。
41. **API 探测行为的条款定性**：对手探测我方 API 是否违规？我方 log-only 监测是否合规？——与 OQ39（集边界热切换合规）一并确认；确认前监测仅记录不响应。
42. **量化部署与「提交模型」登记的一致性**：登记的模型身份是权重指纹还是模型卡片？quant_profile 热切换（FP16↔W8A8）算「同一模型」吗？——承 OQ39 模型版本语义细化；首测前确认。

## 9. 信息来源汇总（检索日 2026-12-01；★=本轮新增）

- 官网复查（curl+UA）：challenges.html（32/32000/169h、七步第 5 步 API 服务、第 7 步实时上榜、T00 得分点 UI——F82/F80 维持）· runs.html（★「所有模型……完整评测视频」公开政策原文 F90；Coming Soon 维持）· leaderboard.html（Ranking · Live+Coming Soon，F84 维持）
- ★ GitHub API：unibot_submission 最新 commit edd0a1c9（2026-08-21）无变化（F85 维持）
- ★ HF API：unitreerobotics 命名空间 2026-11-16~23 批量更新明细（Fold_Clothes/Make_Sandwich/Assemble_Stool/Wash_Cherries/Toolbox_Storage/Tie_Sandal_Straps/Store_Earphones/Storage_For_Emergency_Kit/Store_The_Badminton_Balls/Take_Out_The_Fan/Pink_Tool_Storage_Hard + unitree_sim_isaaclab_usds 11-23）；unibot-v1-challenge 鉴权错误（疑似 gated）（F96/F86）
- ★ 学术检索（★ 工程备注：arXiv API 全轮 403（IP 限流）、Semantic Scholar 429；本轮文献经 OpenAlex api.openalex.org title.search/full-text 检索）：F91 量化簇（Quantize by Doing 2026-10-28 / Quantizing in the Loop 2026-11-23 / LoopQ 2026-11-03 / SACQ 2026-10-30 / TRIAD 2026-10-21 / QA Buffer Distillation 2026-11-02 / PQ Experience Archives 2026-08-09）；F92 KV 簇（Survey 2026-09-01 / SemKV 2026-08-28 / WindowQuant 2026-07-24 / VecInfer 2026-06-03 / TriAxialKV 2026-05-16）；F93 Beyond LLM Serving（ACM DOI 10.1145/3845814.3850089）；F94 E-TTS 2026-09-14；F95 隐私簇（LDP-FL 2025-06 / FedCGVR / UAV 安全孪生；model extraction robot policy 零命中）
- 承前：F1~F89（官网四页、tasks_v2、WLA config、submission README、arXiv 并发推理/跌倒恢复/记忆/避障/跨具身/神经符号/放置/steering/联邦/失败归因/TTA 簇）

**本轮一句话押注**：押 **IP-U-30（任务感知量化推理栈 Q-Stack）× IP-U-27（异步候选引擎）的联合预算优化**——量化是唯一同时松绑「延迟、显存、边缘可行性」三瓶颈的手段：KV-INT8 把 best-of-K 的 K 从 4 抬到 8（验证器后 ~0.92 vs 0.89，+3~4pt 零权重变更）、串行模式 stall −27%、边缘层（IP-U-19）由 W4 解锁；且无论 E41 探测出预提交可行与否它都付账。六篇 VLA 量化文献（F91，含「任务成功率直接指导混合精度」）+五篇 KV 文献（F92）备齐积木，差的是「成功率指导分档×部署分布校准」在步分制协议内的组装；PrivacyGuard（IP-U-31）作为资产保险随 EvalBus 旁路上线（F90 评测视频公开政策使泄露风险成为现实）。
<!-- ARTIFACT:END -->
