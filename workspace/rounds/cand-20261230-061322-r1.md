# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环（UniBot 篇）· 新循环 R1（总第 4 轮；灵感词：痛点分析 / 低成本方案 / 场景落地）

> 检索日期：2026-12-30（本轮全部外链为该日检索）。**承接说明**：磁盘 `research.md` 为 v1.4「HUGO + TRACE」（A.1–A.19，上一轮：数字孪生/仿真到现实迁移/文化适应性），本轮用户消息与磁盘一致。按循环纪律**不推倒重来**：本轮标为**新循环 R1（总第 4 轮）**，以 v1.4 为基线产出 **v1.5（LEAN-TRACE）**。三个灵感词各自操作化为可测问题：**「痛点分析」→ 失败质量分解与分配律**（74.8% 失败质量摊到哪里、哪个杠杆 ≥MDE）；**「低成本方案」→ A.20 LEAN 推理经济学**（省钱 = 统计功效 + 官方 §6 可信度轴，不是"用小模型凑合"）；**「场景落地」→ A.6 扩为 Watchtower + 落地 Runbook**（N 端口部署、JPEG 传输域、金丝雀/回滚/事件分诊），并把落地从"最后一周的事"改为"第 0 周的事"。新增 A.20，**合并关闭 A.8/A.9/A.10**（修剪），深化 A.6/A.13/A.15/A.18。

## 0. 本轮事实核对（每轮先核实，再推进）

1. **榜单零变化**：`leaderboard_data.json`（published 2026-10-08 15:35 GMT）经 `r.jina.ai` 抓取后与上一轮保存副本**逐字节一致**（`identical: True`，脚本 `workspace/unibot_lean_pain_stats_2026-12-30.py` 复核 8 模型 × 32 任务）。上一轮全部榜单统计（步骤分 R²=0.9955、时长 44.38s、交互残差 60.2%、Top1−Top2 CI 跨 0、MDE 表）**原样有效**，本轮不重复引用为"新证据"。来源：https://unibot.unitree.com/leaderboard_data.json 、https://unibot.unitree.com/leaderboard.html 。
2. **英文规则文档本轮抓取成功**（上一轮引用，本轮直接验证）：单一模型完成全部 32 任务；每任务 **10 个泛化场景**（5 类 × 2）；架构不限（"World Models, VLAs, and other approaches are all eligible"）；含人为干扰。来源：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh 。
3. **官方提交模板 §6 是上一轮未入清单的计分相关资产**：「评测全程逐步调用策略，**每步响应延迟及其波动、返回动作的统计规律**都会被记录，主办方可能将其与成绩一并公示」；并建议保持延迟平滑、动作合规、避免不规则交互模式。→ 延迟稳定性不是良好实践，是**可能上榜的指标**。来源：https://github.com/unitreerobotics/unibot_submission （README §6，2026-12-30 抓取）。
4. **部署经济学是官方明文**：评测在 N 台测试机器人上随机顺序进行（N 另行公布），选手须暴露 **8765 起连续 N 个端口且端口数恰等于 N**；Approach 1（每端口独立进程，官方称 most robust）要付 **N 份模型显存**，"expensive for heavy models"；Approach 2（共享模型）须自证并发与状态隔离。`example/run_server.py` / `policy/web_policy.py` 证实：websocket 双侧 **关闭 keepalive ping**（单请求可长时间占用 handler）、每 episode 调 `policy.reset()`、**观测图像经 JPEG 编码传输（quality=95, subsampling=0 即 4:4:4）**，状态/动作数组无损原始字节。→ 三个具体工程锚点：N×显存、JPEG 传输域、无 keepalive 的长请求。来源同上（2026-12-30 抓取源码）。
5. **控制语义源码确认**：TabTabTab 定位到的官方 `WeightedMovingFilter` 源码核实——权重 `[0.4, 0.3, 0.2, 0.1]` **最新优先**、窗口 4、`data_size=14`、**跳过重复帧**（相同数据不推进队列）。来源：https://raw.githubusercontent.com/unitreerobotics/xr_teleoperate/main/teleop/utils/weighted_moving_filter.py （2026-12-30）。A.18 的控制通道孪生从此有逐行可复现的规范。
6. **TabTabTab 博客复核 + 新挖一个低成本技巧**：31.6%/52.1 自测（32 run，CI 宽）、VLM 余弦 0.67/0.77、滤波器缺失、方向反转 61–69% 等与上轮一致；**新增细节**：FLUX 一次规划 32 步（约 1s 动作），但"告诉机器人服务端只出 16 步"，机器人每 ~0.5s 回来一次给 orchestrator 新观察，而 **FLUX 隔次才真跑、其余从缓存计划供给**——规划-执行解耦的省钱范式（≈2× 真实推理吞吐）。他们还公开承认失败教训：整任务 prompt 0 成功、orchestrator 终止检测早期只 17%（机器人**会保持完成姿态超过 1 分钟**——这正是 180s 超时的真实触发器，而不是匀速推理慢）。来源：https://tabtabtab.ai/blog/unibot-challenge （2026-12-30 经 r.jina.ai 复核）。
7. **数据集集合复核**：32 个 `G1_Dex1_*` repo 各约 0.97k–1.53k episodes（2026-10-14 更新），试点任务 ColorArrangement 1.53k / PlugCharger 1.02k / HangCup 1.04k 确认存在。来源：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 。
8. **参赛活跃度旁证**：搜索命中第三方参赛者仓库 `Ed-gjd/unibot-challenge`（自述"赛制拆解/32任务总表/训练路线/提交接口验证"，含 2026-10-20 Mock 验证记录），但**抓取时已 404**（API 与网页均确认，2026-12-30）——仅作"其他队伍也在做接口 Mock 验证"的旁证，不引用其内容。中文检索被 DDG 人机验证拦截；未发现榜单 8 个模型（WALL-OSS-0.5/DreamZero/Spirit-v1.5/DM0/GigaBrain-0 等）的公开技术报告，**不臆造其做法**。

## 1. 直觉解释（先说人话）

### 1.1 痛点分析：把 74.8% 的失败质量摊开，只发现一个 ≥MDE 的大杠杆

本轮统计（脚本 `workspace/unibot_lean_pain_stats_2026-12-30.py`，输出 `/tmp/opencode/lean_pain_stats.out`）给出四个事实：
- **失败均匀**：8 模型 × 32 任务全部单元平均成功率 25.17%，失败质量占 74.8%；逐任务跨模型均值 17.7%（Plug In Ethernet）~30.3%（Stack Cups），**31/32 个任务均值 <30%**——不存在"先拿下几个简单任务"的速赢族。
- **任务条件化上限有限但存在**：逐任务 oracle（8 取 1）平均 33.96% vs Top1 29.70%（+4.26pp）；逐任务 oracle−Top1 差距 top：Place Photo Frames +17.7pp（最佳是 DreamZero 42.0%）、Disconnect Ethernet +12.2pp、Hang the Cup +11.1pp、Plug Charger +7.7pp，中位数 4.5pp。→ 交互残差（60.2%）有面孔：**精度放置类、插拔类任务**上不同模型差异巨大，值得研究"赢家做对了什么"，但换模型不是答案（单模型赛制）。
- **情境杠杆公式**：每任务 10 run 中 8 个是 4 类情境偏移 run（干扰物/背景/未见物品/人为干扰），位置泛化只占 2。若 nominal 成功率 f0、情境 run 比 nominal 低 g pp，则 `overall = f0 − 0.8·g`。f0=35% 时把 g 从 15pp 收到 5pp ⇒ overall 23%→31%（**+8pp**）；收到 0 ⇒ +12pp。→ 这是唯一**单一机制就能达到 MDE 可见量级（≥5–10pp）**的杠杆，直指 A.17/A.19/A.7。
- **第二个隐藏痛点：验证成本**。320 配对 run（ρ=0.4）的 MDE≈7.6pp——比 Top1−Top2 差距还大。**你做了改进却测不出来，等于没做**。这解释了为什么头部 1–2pp 的"微创新"永远无法自证：不是没效果，是买不起统计功效。

### 1.2 低成本方案：省钱不是目的，省钱是"买统计功效 + 买官方可信度"的手段

三条硬等式把「低成本」从口号变成设计约束：
1. **C(run)↓ ⇒ n↑ ⇒ MDE↓**：配对 MDE = 2.8016·√(2p(1−p)(1−ρ)/n)；n 从 320→640→1280，MDE（ρ=0.4）从 7.6→5.4→3.8pp。推理成本减半 = 同预算下配对 run 翻倍 = MDE 缩至 1/√2。
2. **显存 × N 端口**：Approach 1 最稳但付 N 份显存；fp8-4B 策略 × 3 端口 ≈ 12GB（单 4090 有余量），fp16-8B × 3 ≈ 48GB（要 A100 或 3 卡）。**小模型/量化不是妥协，是让"每端口独立进程"这个最稳架构变得可负担**。
3. **§6 可信度轴**：官方记录每步延迟与波动、动作统计规律，可能随成绩公示。缓存命中调用延迟≈0、真跑调用 ~1s——混用会产生**双峰延迟**，必须有意管理（节奏平滑/预取），否则省了钱丢了可信度。

TabTabTab 已示范其中两招：plan-cache（32 步计划按 16 步服务、隔次真跑）与"把推理搬到评测地同区域云"。本轮把它升级为**干扰门控的计划缓存**：无扰动信号（A.2 检测器）时复用缓存计划，检测到人为干扰/物体位移立即丢弃缓存重新推理——把 TabTabTab 的纯节流升级为"安全感知节流"。另一个接口约束下的巧思：`action_chunk_size` 在握手期定死，自适应 chunk 长度不可行，但可以用**内容实现"语义早停"**——检测到扰动时把 chunk 尾段替换为减速/安全保持轨迹，等效于提前回到反应模式。

### 1.3 场景落地：三道鸿沟，而且都是"第 0 周的事"

- **通道鸿沟**（A.18）：本轮新增两个精确锚点——官方服务路径用 **JPEG q95/4:4:4** 传输观测，而训练数据是 AV1 解码帧；官方滤波器参数逐行可得（0.4/0.3/0.2/0.1 最新优先、跳过重复帧）。训练-服务的"传输域一致性"从猜测变成 checklist。
- **工程鸿沟**（A.6 扩为 Runbook）：N 连续端口、无 keepalive、每 episode reset、token 每步校验——落地手册五阶段：预检（标定/通道/带宽）→ 金丝雀（`run_client.py` 全绿 + 单任务冒烟）→ 监控（A.6）→ 回滚（冻结模型 + wrapper 开关）→ 事件分诊（flight log → 配对回放 → 单机制迭代）。Ed-gjd 仓库（已 404）的存在说明别的队伍也在补这一课，但没人公开交付。
- **现场鸿沟**（A.19）：站点/操作员/措辞差异轮换，维持 v1.4 设计不变，优先级排在 A.17/A.18 之后。

**一句话直觉**：痛点分析告诉我们钱该花在哪（情境 gap + 通道对齐），低成本方案告诉我们怎么让花出去的钱**可被测出效果**（LEAN→n→MDE + §6 可信度），场景落地告诉我们这些必须发生在第 0 周而不是最后一周。

## 2. 严谨定义

### 定义 4（痛点矩阵与分配律）
痛点 = 五元组 `(证据, 归属项, 预期 pp 区间, 成本, 证伪条件)`。**分配律**：工程资源按 `预期pp/成本 × 证伪速度` 降序分配；预期收益 < 当前评测 MDE 的项不得立项（除非它是其他 P 级项的依赖）。痛点矩阵见产物区 B.1。

### 定义 5（LEAN 推理经济学）
- 成本函数 `C(run) = GPU秒/run + 带宽成本 + 显存×端口数`；
- 功效约束 `MDE(n, ρ) = 2.8016·√(2p(1−p)(1−ρ)/n) ≤ MDE*`（目标 5pp ⇒ ρ=0.4 时 n≈740 配对 run）；
- 可信度约束 `Q = (p99 延迟, 延迟方差, 动作统计异常率)` 达官方 §6 展示口径；
- **LEAN 优化**：在 `p99 ≤ grace`、`Q` 达标、任务语义不变的约束下 `min C(run)`，且省出的预算**显式记账**为新增配对 run 数（进 A.13 的功效账本）。合法手段：fp8/int8 量化（过配对 A/B 门）、orchestrator 蒸馏（9B→1–2B，选择正确率 ≥90% 且终止检测 ≥85% 才替换）、干扰门控计划缓存、obs 瘦身（`image_resize` 240×320 + 最小 `obs_delta_indices` 键集，但必须与训练配置一致——A.18 边界）、双级推理（常速小策略 + 不确定性触发大模型）。

### 定义 6（落地 Runbook 状态机）
五阶段：`PRECHECK`（四相机标定/重投影、JPEG 传输域核对、滤波器/IK/gain 语义、带宽预算、token 环境变量、N 端口进程守护）→ `CANARY`（官方 `run_client.py` 全绿 + 单任务测试通道冒烟 ≥10 run）→ `MONITOR`（A.6 指标 + §6 口径快照）→ `ROLLBACK`（冻结上一版模型 + wrapper 特性开关，5 分钟内可回退）→ `TRIAGE`（失败 episode 分诊：通道问题→A.18；恢复问题→A.1/A.2；泛化问题→A.17；服务问题→A.6）。任何模型/机制上线必须走完全部五阶段；跳过即违规。

## 3. 结构性瓶颈（承接 B10–B12，新增两个）

- **B13 验证成本瓶颈（新）**：MDE(320, ρ=0.4)≈7.6pp > Top1−Top2 差距。任何机制创新如果没有配套的**低成本高吞吐评测**，其效果在统计上不可见。→ A.20 与 A.13 的耦合是本轮最重要的新结构。
- **B14 可信度轴（新）**：官方 §6 把延迟稳定性与动作规律性变为潜在公示指标；省钱的方案若制造双峰延迟/异常动作，会在可信度维度倒扣。→ LEAN 必须内建节奏管理，不是无脑缓存。
- B10（榜单噪声/早得分陷阱）、B11（sim-real 通道错配）、B12（情境偏移与负迁移）维持 v1.4 结论不变。

## 4. 本轮设计与深化包

### L · A.20 LEAN 推理经济学（灵感：低成本方案；P1，首步"成本审计"为 P0 级便宜）
- **核心**：①1 天成本审计：实测当前基线的 `C(run)`（每次 get_action 的 GPU 秒、带宽、p50/p99、显存×端口）与可负担配对 run 数 n，输出功效账本；②量化：policy fp8（必要时 int8+w）过 A.13 配对门（点估计 ≥ −1pp 且 CI 含 0 才收）；③orchestrator 蒸馏 9B→1–2B（保留 TabTabTab 的 93.7% 选择率口径，自测 ≥90% + 终止 ≥85%）；④**干扰门控计划缓存**：A.2 检测器判定稳态时复用缓存计划（隔次真跑 ≈2× 吞吐），扰动即弃缓存；⑤obs 瘦身与 JPEG 域对齐；⑥双级推理（可选，P2）。
- **差异**：现有榜单方案无公开的推理经济学分析；TabTabTab 的 24 GPU/8 机器人是反例，其 plan-cache 是孤例技巧；本项把成本-功效-可信度三者写成约束优化，并规定"省出的钱必须变成 run 数"。
- **风险/止损**：量化掉点、缓存陈旧导致扰动下失败、双峰延迟伤 §6。止损：配对 A/B 不达门→回退 fp16；缓存触发后 5 步内失败率上升→收紧门控或关闭缓存只留量化。

### 深化包（不新增编号，并入既有项）
- **A.6 → Watchtower + 落地 Runbook**：并入定义 6 五阶段；新增 §6 口径快照（每步延迟 p50/p99/方差、动作统计异常率的自动报告）；无 keepalive 长请求下的超时与重连策略。
- **A.18 → +传输域锚点**：JPEG q95/4:4:4 传输域（训练侧叠加同域重编码或以服务域微调）；滤波器逐行规范（含"跳过重复帧"语义）；带宽-延迟预算表（resize 240×320 后 4 视角 ≈0.06MB/次）。
- **A.15 → +接口约束与 plan-cache**：`action_chunk_size` 握手期定死 → 自适应 chunk 只能通过 chunk 内容实现（扰动时尾段安全保持/减速 = 语义早停）；plan-cache 与子任务文法共享"步边界"定义。
- **A.13 → +功效账本**：每轮实验报告必须附"本轮花费 GPU 时 → 换得配对 run 数 → 当前 MDE"，防止在不可分辨区间下结论。
- **A.17 → +数据锚点**：试点任务 episode 数确认（ColorArrangement 1.53k/PlugCharger 1.02k/HangCup 1.04k）。

## 5. 与工作区清单的关系（v1.4 → v1.5）

- **新增**：A.20 LEAN（P1）。
- **修剪（合并关闭）**：A.8（共享底座+任务头+路由回退）→ 并入 A.15 UOG 与 A.6 回退概念，关闭独立项；A.9（失败数据飞轮）→ 并入 A.13 配对回放工作流与 A.17 失败样本管线，关闭独立项；A.10（多样性视觉预训练）→ 已并入 A.17，本轮正式关闭。A.11 维持修剪。**清单从 19 项收敛到 17 项（A.1–A.7、A.13–A.20 减去关闭项），这是三轮以来第一次净缩减。**
- **优先级总览（v1.5）**：
  - P0：A.1 A.2 A.3 A.6（+Runbook）
  - P0*（本轮起默认按 P0 排期）：**A.18 CST**——自部署链路与官方完全一致的先验概率低，且通道体检 1 周内可证伪；A.16 AAG 维持条件（待真机热/力辨识）
  - P1：A.17 A.20 A.15 A.13 A.14 A.7 A.19 A.4 A.5
  - P2：双级推理（A.20 子模块）
  - 关闭：A.8 A.9 A.10 A.11

## 6. 本轮最大风险（一句话）

**若 LEAN 的省的钱没有纪律地换成配对 run（记账失效），或量化/缓存在扰动场景悄悄掉点而 §6 双峰延迟又伤可信度，则"低成本"退化为"低质量"；同时情境杠杆公式（+8~12pp）依赖一个未验证的前提——情境 run 确实比 nominal 低 10pp 以上，这只能靠下一轮拿到分泛化类型的自测数据来证实。**

## 7. 下轮灵感接口

- **功效账本模板（A.13/A.20）**：C(run) 实测表、n-MDE 对照、每机制的门通过记录。
- **通道体检报告（A.18）**：JPEG 域、滤波器、方向反转、p99 延迟 vs TabTabTab 基线（0.67/0.77、61–69% 反转）。
- **分泛化类型自测表（A.19/A.17 前置）**：每任务 5 类 × ≥2 run 的自测矩阵，验证 `overall = f0 − 0.8g` 的 g 实际值——这是当前清单最大未验证前提。
- **任务条件化研究单（A.17/A.7）**：Place Photo Frames / Disconnect Ethernet / Hang the Cup 三个 oracle gap 最大的任务，研究赢家（DreamZero/Spirit-v1.5）与输家的行为差异（只能从公开数据推断，不臆测榜单内部信息）。

## 8. 一句话押注

**本轮最值得押注的是「A.18 通道对齐 × A.20 LEAN」组合拳：A.18 是唯一有外部证据（TabTabTab 0.67/0.77、方向反转 61–69%、Grounding Sim2Real +3~13pp）支撑、单任务一周可证伪的 ≥5–10pp 机制杠杆；A.20 把省下的算力显式兑换成配对评测的统计功效（320→1280 run 使 MDE 7.6→3.8pp）并满足官方 §6 可信度轴——没有 A.20，A.17/A.18 的效果根本测不出来。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# LEAN-TRACE 产物：创新点清单 v1.5（痛点矩阵 × 推理经济学 × 落地 Runbook）

> 检索日期：2026-12-30。承接磁盘 v1.4「HUGO + TRACE」（A.1–A.19）。本轮=**新循环 R1（总第 4 轮）**，灵感词：痛点分析 / 低成本方案 / 场景落地。**不推倒重来**：新增 **A.20 LEAN**（推理经济学），**合并关闭 A.8/A.9/A.10**（清单首次净缩减：19→17 项），深化 A.6/A.13/A.15/A.18，产出 **v1.5（LEAN-TRACE）**。本轮产物 = ①创新点清单 v1.5 ②痛点矩阵与新增统计（脚本 `workspace/unibot_lean_pain_stats_2026-12-30.py`，输出 `/tmp/opencode/lean_pain_stats.out`）③实验设计 v5 ④来源列表。

## 0. v1.4 → v1.5 关键修正（先改事实，再改方案）

1. **榜单零变化**：`leaderboard_data.json`（published 2026-10-08 15:35 GMT）与上轮副本逐字节一致；上轮全部榜单统计原样有效，不重复计为"新证据"。来源：https://unibot.unitree.com/leaderboard_data.json 。
2. **官方 §6「交互质量与结果可信度」入清单（新计分相关资产）**：每步 `get_action` 延迟及波动、动作统计规律被记录，可能随成绩一并公示。来源：https://github.com/unitreerobotics/unibot_submission （2026-12-30）。
3. **N 端口部署经济学**：N 台机器人随机顺序评测，须暴露 8765 起连续 N 端口、端口数恰为 N；Approach 1（每端口独立进程，most robust）付 N 份显存；Approach 2 须自证并发+状态隔离。`web_policy.py`：**观测图像 JPEG 编码（quality=95, subsampling=0/4:4:4）**、双侧无 keepalive ping、每 episode `reset()`、token 握手+每步双校验。来源同上（源码 2026-12-30 抓取）。
4. **滤波器逐行规范**：`WeightedMovingFilter` 权重 [0.4,0.3,0.2,0.1] 最新优先、窗口 4、`data_size=14`、跳过重复帧。来源：https://raw.githubusercontent.com/unitreerobotics/xr_teleoperate/main/teleop/utils/weighted_moving_filter.py 。
5. **TabTabTab plan-cache 技巧（新挖）**：FLUX 32 步计划按 16 步服务、机器人每 ~0.5s 回查、**FLUX 隔次真跑其余走缓存**（≈2× 真实推理吞吐）；终止检测早期 17% → 机器人保持姿态 >1 分钟（180s 超时的真实触发器）。其余数字（31.6% 自测/0.67 余弦/61–69% 反转/24 GPU）与上轮一致。来源：https://tabtabtab.ai/blog/unibot-challenge （2026-12-30 复核）。
6. **英文规则验证成功**：单模型 32 任务、每任务 10 泛化场景、架构不限（World Models/VLA 均可）、含人为干扰。来源：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh 。
7. **数据集锚点**：HF 集合 32 repo（各 0.97k–1.53k episodes，2026-10-14 更新）；试点 ColorArrangement 1.53k / PlugCharger 1.02k / HangCup 1.04k。来源：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 。
8. **旁证**：第三方参赛者仓库 `Ed-gjd/unibot-challenge`（赛制拆解/Mock 验证）在搜索索引可见但抓取时 404（2026-12-30）——仅作活跃度旁证。榜单 8 模型无公开技术报告，不臆造。

## A. 创新点清单（跨轮维护 · v1.5）

### A.1–A.16 继承与更新（详细定义见 v1.3/v1.4 沿用摘要）

| 项 | 优先级 | v1.5 状态与增量 |
|---|---|---|
| A.1 相位机 + 块验证/回滚 + 接触事件重切分 | P0 | 保持；早得分 bank 维持同分 tie-break |
| A.2 扰动事件检测器 + 恢复子自动机 | P0 | **深化**：检测信号同时是 A.20 干扰门控缓存的门（稳态→可缓存，扰动→弃缓存重推理）+ A.15 语义早停的触发器 |
| A.3 人形姿态稳定门控 | P0 | 保持；与 A.18 共享回放/状态基线 |
| A.4 分层跌倒恢复宏 | P1 | 保持 |
| A.5 接触质量验证器 + best-of-N | P1 | 保持；正/负接触对来自 A.17 |
| A.6 Watchtower **+ 落地 Runbook** | P0 | **深化为定义 6 五阶段状态机**（预检→金丝雀→监控→回滚→事件分诊）；新增官方 §6 口径快照（每步延迟 p50/p99/方差、动作统计异常率自动报告）；无 keepalive 长请求的超时/重连策略；N 端口进程守护 |
| A.7 开放词汇接地泛化 | P1 | 保持；未见物风格替换 + 措辞不变性 |
| A.8 共享底座+任务头+路由回退 | — | **关闭（并入 A.15/A.6）**：UOG 已具体化共享结构，回退概念归 A.6 Runbook |
| A.9 失败数据飞轮 | — | **关闭（并入 A.13/A.17）**：flight log→配对回放已是 A.13 工作流步骤；失败样本生成归 A.17 筛选管线 |
| A.10 多样性视觉预训练 | — | **关闭（已并入 A.17）** |
| A.11 情感人像/材料 FTO/轮腿选材 | — | 维持修剪 |
| A.13 评测统计学 PairStat **+ 功效账本** | P1 | **深化**：每轮实验附"C(run)→n→MDE"记账；门通过记录强制留痕；继续提供所有项的配对验收 |
| A.14 恢复相位图结构验证 Liveness | P1 | 保持；覆盖 twin acceptance / CST parity / adaptation gate / LEAN 缓存门 |
| A.15 通用操作文法 UOG **+ 接口约束** | P1 | **深化**：`action_chunk_size` 握手定死 → 自适应 chunk 靠内容实现（扰动时尾段安全保持/减速 = 语义早停）；plan-cache 与子任务步边界共享定义；TabTabTab 子任务证据维持（整任务 0 vs 子任务 0.76 progress/31%） |
| A.16 执行器感知动作门控 AAG | P0*（条件） | 保持；待真机热/力辨识；与 A.18 共享辨识/回放数据 |

### A.17【P1】R2T-Twin 真实帧数字孪生数据引擎（v1.4 设立，保持）
对官方演示做"动作标签不变"的反事实重渲染（背景/干扰物/同类异形物/人手干扰/相机 pose-FOV-台高逐帧扰动），四视角一致性 + 接触/可供性 + 动作有效性三重筛选；真实:孪生 ≥1:1 混合（纯生成仅消融）；twin→real 验收门：单任务配对 A/B 显著或至少不降且目标泛化类型提升，孪生-真机排序 Spearman ≥0.7。先例：ReShoot（混合 96.5% vs 纯真实 96.9%，纯生成 77.0%；真机换色 0→42.9/47.5%）、SimFoundry（Pearson 0.911）。试点 T06/PlugCharger/HangCup（episode 数已确认）。止损：筛选通过率 <30%、真机配对无提升、排序相关性不足 → 仅保留低风险背景/相机扰动。**v1.5 增量**：试点任务数据锚点确认；与 A.20 共享"生成-训练-服务同域"要求（JPEG 传输域）。

### A.18【P0*，本轮起默认按 P0 排期】CST 传感-动作通道孪生（v1.4 设立，本轮加锚点）
三通道 parity：①**相机**（内/外参/FOV/分辨率；视角规范化按需）②**控制**（官方 IK + WeightedMovingFilter 逐行复现——含跳过重复帧语义；同轨迹真机-仿真回放测轨迹偏差/jerk/方向反转；chunk 边界平滑）③**服务**（延迟/chunk 节奏/token/丢步）。**v1.5 新锚点**：传输域一致性——官方服务路径 JPEG q95/4:4:4 vs 训练数据 AV1 解码帧，训练侧必须叠加同域重编码；带宽预算（4 视角原始 3.69MB/次 → resize 240×320+JPEG ≈0.06MB/次）；双侧无 keepalive 的长请求行为。外部证据维持：TabTabTab VLM 余弦 0.67 vs 0.77、相机位置约半 gap、方向反转 61–69% vs 遥操作 <1%、真实 gain 80/40 vs sim 300/400；Grounding Sim2Real 相机位姿/台高逐帧 DR 真机 +3.4~12.9pp。止损：parity 已达遥操作基线 → 子模块降级为标定建议；配对 A/B 无提升或延迟超预算 → 只留标定与 chunk 混合。

### A.19【P1】C3 情境-文化校准与受门控适应（v1.4 设立，保持）
"文化"操作化为情境/站点偏移：Context Matrix（官方 5 类泛化 × 站点因素）、子任务措辞协议（与 A.15 共用）、人为干扰类型学（与 A.2 共用）、受门控浅层适应（视觉归一化/提示集成/未执行 chunk 自监督，验证代理门控、可回退；TTA-VLA +16%、SALT 0.49→0.61 为先例，漂移风险必须门控）。在线 TTA 部分为 P2 条件项。**v1.5 增量**：分泛化类型自测矩阵（每任务 5 类 × ≥2 run）成为验证 `overall = f0 − 0.8g` 中 g 实际值的**头号未验证前提**，优先级提前。

### A.20【新增 · P1，首步成本审计 P0 级便宜】LEAN 推理经济学（灵感：低成本方案）
- **动机**：B13 验证成本瓶颈——MDE(320 配对 run, ρ=0.4)≈7.6pp，比 Top1−Top2 差距还大；改进测不出=没做。B14 可信度轴——官方 §6 记录并可能公示延迟稳定性与动作规律。部署经济学——Approach 1 最稳但付 N 份显存（fp16-8B×3=48GB vs fp8-4B×3=12GB 单 4090）。TabTabTab 24 GPU/8 机器人是反例，其 plan-cache 是正面孤例。
- **核心六件套**：①**成本审计**（1 天）：实测基线 C(run)（GPU 秒/run、带宽、p50/p99、显存×端口）与可负担 n，建立功效账本（MDE 目标 5pp ⇒ ρ=0.4 时 n≈740）；②**量化**：policy fp8（必要时 int8+w），配对 A/B 门 = 点估计 ≥−1pp 且 CI 含 0；③**orchestrator 蒸馏** 9B→1–2B：选择正确率 ≥90% 且终止检测 ≥85% 才替换（TabTabTab 口径 93.7%/90%）；④**干扰门控计划缓存**：A.2 判稳态→复用缓存计划（隔次真跑 ≈2× 吞吐，TabTabTab 先例），扰动→弃缓存重推理；⑤**obs 瘦身**：`image_resize` 240×320 + 最小 `obs_delta_indices` 键集（必须与训练配置一致，A.18 边界）；⑥**节奏管理**：缓存命中≈0ms 与真跑 ~1s 的双峰延迟须平滑（预取/交错），守住 §6 口径。可选 P2：双级推理（常速小策略 + 不确定性触发大模型重规划）。
- **差异**：现有方案无公开推理经济学分析；把"省钱"写成约束优化 `min C(run) s.t. p99≤grace, Q 达标, 语义不变`，且省出预算**强制记账**为配对 run 数（A.13 账本）——成本工程第一次与评测统计学闭环。
- **资源**：无训练需求（量化/缓存/瘦身是工程）；蒸馏需 1 GPU + LoRA；全部单任务通道可验。
- **步骤**：①成本审计表；②fp8 量化 + 配对 A/B（3 任务）；③干扰门控缓存 + 配对 A/B（重点看扰动 run 的 5 步内失败率不升）；④obs 瘦身 + JPEG 域核对（并入 A.18 体检）；⑤蒸馏 orchestrator + 离线评测门；⑥功效账本并入实验设计 v5 全流程。
- **风险/止损**：量化掉点→回退 fp16 只留缓存/瘦身；缓存陈旧致扰动失败→收紧门控或关闭缓存；双峰延迟伤 §6→预取平滑，不行则放弃隔次真跑只留量化；蒸馏不及格→保留 9B。

### A.12 优先级总览（v1.5）

| 优先级 | 项 | 一句话理由 |
|---|---|---|
| P0 | A.1 A.2 A.3 A.6(+Runbook) | 失分主通道 + 人/服务资产；A.6 吸收 §6 可信度轴与五阶段落地 |
| P0* | A.18（默认排期）A.16（条件） | A.18 通道体检 1 周可证伪、外部证据最强；A.16 待真机辨识 |
| P1 | A.17 **A.20** A.15 A.13 A.14 A.7 A.19 A.4 A.5 | A.17 供给 8/10 情境 run 的数据；A.20 供给统计功效与可信度；其余依赖门 |
| P2 | 双级推理（A.20 子模块）、A.19 在线 TTA | 高不确定/高成本条件项 |
| 关闭 | A.8 A.9 A.10 A.11 | 分别并入 A.15/A.6、A.13/A.17、A.17、修剪 |

## B. 痛点矩阵与本轮统计

### B.1 痛点矩阵 P1–P10（分配律：预期pp/成本 × 证伪速度）

| # | 痛点 | 量化证据 | 归属项 | 预期 pp | 成本 | 证伪条件 |
|---|---|---|---|---|---|---|
| P1 | 情境泛化失血（8/10 run 为情境 run） | `overall = f0 − 0.8g`；g: 15→5pp ⇒ +8pp | A.17/A.19/A.7 | +5~12 | 中 | 孪生/协议配对无提升 |
| P2 | 通道错配（相机/滤波/反转） | 0.67 vs 0.77；反转 61–69% vs <1%；gain 80/40 vs 300/400 | A.18 | +2~8（受影响任务 +3~13） | 低（体检 1 周） | parity 达标仍无提升 |
| P3 | 干扰后恢复缺失 | 交互残差 60.2%；终止检测差致 >1min 停滞 | A.1/A.2 | +1~4 | 中 | 恢复子不触发/触发即败 |
| P4 | 无速赢任务族 | 31/32 任务跨模型均值 <30% | 分配律 | — | — | 单任务攻坚一律不立项（除 oracle gap top8 的任务条件化研究） |
| P5 | 头部差异在噪声内 | Top1−Top2 1.20pp CI[−5.84,8.24] | A.13 | 0（纪律） | 0 | — |
| P6 | 验证成本 | MDE(320,ρ0.4)=7.6pp；n=1280→3.8pp | **A.20** | 使能（间接 +全部） | 低-中 | LEAN 扭曲分布/双峰延迟 |
| P7 | 服务可靠性/接口工程 | §6 可信度轴；JPEG 域；无 keepalive；token 每步 | A.6/A.18/A.20 | 防守型 | 低 | — |
| P8 | 数据成本 | 官方 811GB/33k eps 免费；自采昂贵 | A.17 | 支撑 P1 | 低-中 | — |
| P9 | 站点/操作员差异 | 官方多机器人随机评测 | A.19 | 支撑 P1 | 低 | Context Matrix 显示已覆盖 |
| P10 | 早得分/步骤分无独立杠杆 | step=0.09+1.337·success（R²=0.9955） | 不投入 | 0 | 0 | — |

### B.2 本轮新统计（脚本 `workspace/unibot_lean_pain_stats_2026-12-30.py`；输出 `/tmp/opencode/lean_pain_stats.out`；上轮数字全部复现通过）

1. **失败质量**：8×32 单元平均 25.17%，失败占 74.8%；逐任务跨模型均值 17.73%（Plug In Ethernet）~30.32%（Stack Cups），31/32 <30%，仅 1/32 <20%。
2. **oracle−Top1 gap top8**：Place Photo Frames +17.67（最佳 DreamZero 42.0）、Disconnect Ethernet +12.15（Spirit-v1.5）、Hang the Cup +11.14（DreamZero）、Plug Charger +7.66（WALL-OSS-0.5）、Stack Bowls +7.00、Pick Out Battery +6.57、Remove Pinned Note +6.53、Store Racket +5.74；中位 4.50pp、合计 136.3pp。→ 精度放置/插拔类是交互残差的重灾区，也是 A.17/A.7 的重点靶区。
3. **情境杠杆算术**：f0=35% 时 g=15/10/5/0pp ⇒ overall 23.0/27.0/31.0/35.0%；f0=40% ⇒ 28.0/32.0/36.0/40.0%。
4. **成本-功效表**（p=0.27，MDE=2.8016√(2p(1−p)(1−ρ)/n)）：

| n（配对 run） | ρ=0 | ρ=0.4 | ρ=0.7 |
|---|---|---|---|
| 320 | 9.8pp | 7.6pp | 5.4pp |
| 640 | 7.0pp | 5.4pp | 3.8pp |
| 1280 | 4.9pp | 3.8pp | 2.7pp |
| 2560 | 3.5pp | 2.7pp | 1.9pp |

5. **部署经济学常数**：单帧 0.92MB、4 视角/次 3.69MB（2 次/s≈7.4MB/s）；resize 240×320+JPEG q95 ≈0.06MB/次；显存 fp16/fp8 ≈ 2/1 GB每 B 参数（8B→16/8GB、4B→8/4GB）；N=3 端口 Approach 1：fp8-4B×3=12GB（单 4090）vs fp16-8B×3=48GB。

### B.3 证据映射增量（本轮新增/更新，均为 2026-12-30 检索）

| 证据 | 内容 | 用途 |
|---|---|---|
| 官方 README §6 | 延迟/波动/动作规律记录并可能公示 | A.6 §6 快照；A.20 节奏管理（B14） |
| 官方 README §5 | N 连续端口/Approach 1 vs 2/显存代价 | A.20 部署经济学 |
| web_policy.py | JPEG q95/4:4:4、无 keepalive、per-episode reset | A.18 传输域锚点 |
| weighted_moving_filter.py | 0.4/0.3/0.2/0.1 最新优先、跳过重复帧、data_size=14 | A.18 控制通道逐行规范 |
| TabTabTab plan-cache | 32 步计划按 16 步服务、隔次真跑 | A.20 干扰门控缓存先例 |
| TabTabTab 终止检测 | 早期 17%→机器人停滞 >1min | 180s 超时真实触发器 → A.15/A.2 |
| 英文规则文档 | 10 泛化场景/任务、架构不限 | B.3 杠杆算术的规则依据 |
| HF 集合 | 32 repo、各 ~1k eps（10-14 更新） | A.17 试点锚点 |
| Ed-gjd 仓库 404 | 参赛者接口 Mock 活动的旁证 | 场景落地需求佐证（不引内容） |

（上轮文献证据表——ReShoot/SimFoundry/Grounding Sim2Real/Homeward/TTA-VLA/SALT/RTC/SEAM/Legato 等——继续有效，见 v1.4 §B.4 与工作区脚本存档。）

## C. 实验设计 v5（在 v4 上增加 R0 成本审计与 LEAN 开关）

| 阶段 | 通道 | 内容（v5 增改加粗） | 指标 | 判停/推进 |
|---|---|---|---|---|
| **R0 成本审计（1 天，新）** | 本地 | **实测基线 C(run)：GPU 秒/run、显存×端口、带宽、p50/p99；fp8 量化候选；n-MDE 账本立账** | C(run)、可负担 n、MDE 现值 | 账本建立即通过；无 GPU 实测条件则用 B.2 常数估计并标注 |
| 0 校准体检 + CST parity | 本地 | v4 内容 + **JPEG 传输域核对（q95/4:4:4 对齐）+ 滤波器逐行复现（含跳过重复帧）+ 带宽/延迟预算** | 重投影误差、VLM/DINO 余弦、轨迹偏差、jerk、方向反转率、p99 | parity 与遥操作基线差距<门限才继续 |
| 0.5 Watchtower + Runbook 演练 + AAG + twin sanity | 本地 | v4 内容 + **Runbook 五阶段干跑：kill/重启/断连/回滚 drill；§6 口径快照脚本** | 兜底率、p99、恢复时间、§6 指标 | 回滚 <5 分钟、零拒收、p99<grace |
| 1 单任务配对 A/B | 测试通道 | T06+PlugCharger+HangCup；开关 A.1–A.3/A.6/A.16/A.18 + **A.20（量化/缓存门控/obs 瘦身分别开关）** | 成功率/步骤分 + **延迟方差、§6 异常率、扰动 run 5 步内失败率（缓存门控专项）** | 每模块过 MDE 才保留；量化门：点估计≥−1pp 且 CI 含 0 |
| 1.5 A.17 孪生验收 | 离线→单任务 | v4 内容不变 | v4 指标 | v4 判停不变 |
| 1.8 A.19 Context Matrix **+ 分泛化类型自测矩阵** | 离线+单任务 | v4 内容 + **每任务 5 类 × ≥2 run 自测，实测 g 值验证 `f0−0.8g`** | R(c)、**g 实测值**、prompt 敏感性 | g<5pp ⇒ P1 杠杆缩水，重排 A.17/A.19 优先级 |
| 2 通才首轮 | 通才赛道 | 全 32 任务 × 10 run；启用全部过门机制；**Runbook 全程值守（监控+回滚就位）** | 官方口径 + §6 快照 | 外推差 >15pp 定位短板 |
| 3 增量迭代 | 交替 | v4 内容 + **每轮报告附功效账本（花费 GPU 时→n→MDE）** | 配对差 + CI | 配对差为正且 CI 不含 0 才上真机 |

**数据/算力**：官方 32 数据集 + A.17 生成（真实:孪生 ≥1:1）；训练 1×A100/4090；服务目标 **fp8-4B×3 端口 ≤1×4090（12GB）+ p99 达标**；蒸馏 1 GPU；A.16 保留单任务辨识槽。

## D. 来源（本轮新检索均为 2026-12-30）

**A. 官方与赛事**
1. 榜单 JSON（published 2026-10-08 15:35 GMT；本轮 identical 复核）：https://unibot.unitree.com/leaderboard_data.json
2. 排行榜/运行页：https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html
3. 提交模板 README（§5 N 端口/Approach、§6 可信度轴）：https://github.com/unitreerobotics/unibot_submission
4. 服务源码（JPEG q95/4:4:4、无 keepalive、reset）：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py 、…/example/run_server.py
5. 控制滤波器源码：https://raw.githubusercontent.com/unitreerobotics/xr_teleoperate/main/teleop/utils/weighted_moving_filter.py
6. 中文手册/英文规则：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 、https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
7. HF 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
8. 挑战页：https://unibot.unitree.com/challenges.html

**B. 第三方与社区**
9. TabTabTab 博客（2026-12-18 发布，本轮经 r.jina.ai 复核并新挖 plan-cache/终止检测细节）：https://tabtabtab.ai/blog/unibot-challenge
10. Ed-gjd/unibot-challenge（搜索索引可见、抓取时 404，仅旁证）：https://github.com/Ed-gjd/unibot-challenge
11. 数据集第三方汇总：http://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge 、https://superdata-robotai.com/datasets/unibot-v1-challenge/

**C. 沿用（文献与上轮，检索日期见 v1.3/v1.4）**
12. ReShoot（arXiv:2609.19661）、SimFoundry（2606.28276）、Grounding Sim2Real（2603.22876）、Homeward（2611.24455）、AnyCamVLA（2603.05868）、TTA-VLA（IEEE 11802942）、SALT（2610.07946）、RTC（NeurIPS 2025）、SEAM（2607.04609）、Legato（RSS 2026）、ACDC（2410.07408）、Real2Worlds2Real（2611.31098）、Cross-View Consistency（2611.17751）、3DGS 综述（engrxiv 2026-12-15）等——完整链接见 v1.4 §D/B.4。
13. G1 硬件/拆解与 found34 方案等 v1.3 来源沿用。

## E. 本轮结论一句话

**最值得押注「A.18 通道对齐 × A.20 LEAN」组合：A.18 是唯一有外部证据、单任务一周可证伪的 ≥5–10pp 机制杠杆；A.20 把省下的算力显式兑换成配对评测统计功效（n 320→1280 ⇒ MDE 7.6→3.8pp）并满足官方 §6 可信度轴——没有 A.20，A.17/A.18 的效果在统计上不可见；没有 A.18，省下的算力也买不到分数。**
<!-- ARTIFACT:END -->
