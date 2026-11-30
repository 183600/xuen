# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 第 2 轮（UniBot 参赛创新研究循环）｜灵感词：指令泛化 · 在线学习 · 失败恢复

**继承关系**：本轮沿用上一会话 v2 清单（UB-01~11，灵感词 力觉传感·分层规划·LoRA）与已核实事实 F1~F16，按循环规则「深化与修剪、不推倒重来」演进为 v3：新增 UB-12~14（对应本轮三个灵感词）；UB-05 的检测器与 UB-12 合并为统一感知栈（修剪重复件）；UB-03 的仿真降级路线降级为可选项（被 UB-13 真机会话日志部分替代）；UB-08 维持暂缓。与安全控制研究线（Franka 双臂 CBF）仍无继承关系。

**赛前情报核实（检索日期 2026-11-30）**：官网四页 + GitHub 仓库元数据/历史 README + HF collection API + 数据集 meta 文件全部实抓（详见产物区§0 F17~F25）。五个要点：① 榜单/runs 连续第三次抓取仍「Coming Soon」，「榜首<30%」依旧无法公开核实；② 提交仓库自 2026-08-21（"version 2"）后零提交——接口冻结，工程投入不因接口变动报废；③ README §6「交互质量与结果可信度」进入情报底座（v2 摘要遗漏、自首版即存在的条款）：官方记录每步 get_action 时延与动作统计规律，评估可信度时可能综合并随成绩公示；④ **决定性新事实：每个任务的 task 字段含 5 条以 @ 分隔的同义改写指令**（ColorArrangement/PlugCharger/FoldTowel 三仓 meta/tasks.parquet 验证）——评测语言输入是变措辞的，v2 里「reset() 按指令精确匹配 slug」的假设错了，必须语义路由；⑤ 32 任务全名单、Dex1 夹爪约定（5.5=全开→0.0=闭合）、三份新 info.json（fold_towel/zip_up/color_arrangement）实抓到手。

**直觉与动机（本轮三个灵感词的思考链）**：

1. **「指令泛化」→ 指令不是句子，是「路由键 + 槽位绑定」**。决定性证据是 ④：每任务 5 路改写（如 PlugCharger："Position the power strip properly and plug the plug into the first socket.@Straighten the power strip and insert the plug into the first jack.@Adjust the power strip well…"）。推论一：slug 路由必须改写不变——但改写集合是**封闭已知**的（32×5=160 条，全在公开数据集里），一个句向量最近邻索引就覆盖分布内 100%，成本近零，held-out 改写由 VQA 开放解析兜底。推论二：真正的泛化压力在 unseen 注记上，实抓三例（plug_charger「缺少其他颜色的插排」、color_arrangement「没有其他积木 只有塑料积木」）显示 unseen 多是**场景组合/材质变化**而非全新实例——纯 VLA 的视觉记忆会过拟合到训练场景构成。解法：指令槽位（颜色词/物品词）→开放词表 grounding 绑定到实例（喂抓取先验与仲裁，不改观测接口）+ 分割引导的场景组合增广（擦干扰物/换材质），把泛化压力从模型记忆转移到检索与检测这两个成熟组件上。

2. **「在线学习」→ 评测时段内无梯度可学，会话之间全是金矿**。先把约束想透：评测中没有 reward 信号、失败无标注，且官方明确记录每步时延与动作统计规律（③）——时段内做梯度更新既无信号又有「交互模式异常」风险。但换视角：**官方评测时段是全场唯一能观测「官方评测分布」的窗口**——评测系统作为 ws 客户端把 obs 发给我们、get_action 的 action 由我们返回，每一帧都经过我们的代码，异步旁路落盘即免费收集真机 on-policy 数据（含 unseen 场景配置、真实执行后效）。再叠加免梯度会话记忆：policy 实例跨 episode 存活（reset() 只清 per-episode 状态），可维护每物体的成功夹爪宽度、UB-09 阈值自校准、per-task 分阶段通过率 p̂ 统计、块长 bandit——全部查表/标量更新，µs 级、零时延负担。会话之间用 UB-11d 簇 LoRA 补丁回路做批量学习，端口间异构权重还能在线 A/B。这才是这场比赛里「在线学习」的正确形态：**时段内记、时段间学**。

3. **「失败恢复」→ 从「检测+重试」升级为「期望步分预算下的恢复 MDP」**。v2 已有触发器（UB-09 力觉 + UB-10 哨兵）和恢复数据（UB-03），缺的是**决策层**：检测到异常后该 retry、回退节点、重定位、还是硬着头皮 continue？§3.1 的期望步分公式直接给出答案——每个候选恢复动作按 ΔE[step score]−λ·时间 打分。实抓证据支撑其必要性：zip_up 得分 50/50，摆正即锁 50 分，拉链失败且时间紧时「保 50 的 continue」可能优于「贪 100 而两头空」；fold_towel 的 human_1 与 human_4 双回退点（执行中与完成后都可被翻开）；color_arrangement 的 human 注记直接移动目标积木。进度回退（外部强加的失败）与自生失败（滑移/卡滞）共用同一 MDP 框架，只是触发源不同。

**本轮关键洞见**：三个灵感词拼出一条闭环——**UB-12 让系统知道「该做什么」（改写不变路由+槽位绑定），UB-14 让系统知道「出错了怎么办」（期望步分仲裁），UB-13 让系统越赛越强（时段内记、时段间学）**。全部建立在实抓证据上：160 条已知指令、unseen 注记的实抓语义（场景组合变化）、50/50 的得分结构、官方记录交互质量的明确条款。本轮还修正了 v2 的一个错误假设（slug 精确匹配）——这正是循环的价值。

**本轮最大风险**（更新）：榜单仍未上线（第三次）；新增 R12（跨 episode 记忆/日志合规性——README §6 未禁止，手册待核）、R13（恢复动作抖动可能被 §6 交互统计扣可信度分，恢复动作需限幅平滑）、R14（评测指令若为 held-out 改写，检索索引失效→VQA 解析兜底）。UB-13 设计为三级退化：跨会话记忆→单 episode 记忆→纯策略。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 参赛创新点清单 · v3（第 2 轮迭代：指令泛化 · 在线学习 · 失败恢复）

> 演进记录：v1（灵感词 VLM/VQA/嵌入式，UB-01~08、F1~F11）→ v2（灵感词 力觉传感/分层规划/LoRA，新增 UB-09~11、F12~F16，UB-07 并入 UB-04，UB-08 暂缓）→ **v3（本轮，新增 UB-12~14、F17~F25；感知栈合并、UB-03 仿真路线降级、UB-08 维持暂缓）**。检索日期：F1~F16 为 2026-11-29，F17~F25 为 2026-11-30。

## 0. 赛事情报底座（本轮补充 F17~F25；F1~F16 承 v2，仅列修订）

| # | 事实 | 来源 |
|---|---|---|
| F17 | 榜单与运行记录页连续第三次抓取（2026-11-29 两轮 + 本轮）仍为「Coming Soon」；「榜首<30%」连续三轮无法公开核实 | [leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html)（检索 2026-11-30） |
| F18 | 提交仓库最后推送 2026-08-21（"version 2, support observation-based frame-skipping stacking, image scaling"），此后零提交；7 stars。接口自 8 月冻结——工程投入不因接口变动报废 | GitHub API repos/commits（检索 2026-11-30） |
| F19 | **README §6「交互质量与结果可信度」（v2 情报摘要遗漏；经首版 commit caa0f38 比对，自 2026-07-10 即存在、当时编号 §7，version 2 重构后为 §6）**：评测全程记录每步 get_action 的时延与内容；官方评估结果可信度时可能综合「每步响应时延及其波动、返回动作的统计规律」并可能随成绩公示；建议保持时延稳定、动作格式良好无异常离群、避免不规则交互模式 | [README](https://github.com/unitreerobotics/unibot_submission) §6 实抓 + 首 commit raw README 比对（检索 2026-11-30） |
| F20 | **32 任务全名单**（HF collection API 实测 items=32）：HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine | [HF collection API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset)（检索 2026-11-30） |
| F21 | **决定性新事实（指令泛化）**：各数据集 meta/tasks.parquet 的 task 字段含 **5 条以 @ 分隔的同义改写**。PlugCharger 实抓："Position the power strip properly and plug the plug into the first socket.@Straighten the power strip and insert the plug into the first jack.@Adjust the power strip well and put the plug in the first socket.@Align the power strip correctly and plug into the first outlet.@Set the power strip straight and insert plug into first socket."；FoldTowel 为 "Fold the towel neatly and place it aside." 等 5 条同义句 → **评测语言输入为变措辞；v2 UB-10c「slug 精确匹配」假设作废，需语义路由** | meta/tasks.parquet（G1_Dex1_ColorArrangement / G1_Dex1_PlugCharger / G1_Dex1_FoldTowel 三仓实抓，检索 2026-11-30） |
| F22 | Dex1 夹爪约定（数据集 README「Hand Convention」）：left_gripper/right_gripper 各 1 通道，**5.5=全开 → 0.0=闭合**；首行实测 left_gripper=4.48 / 命令 4.5（中段开度） | 数据集 README.md 实抓（检索 2026-11-30） |
| F23 | 三份新 info.json 实抓：**fold_towel=T16/Hard，5×20 分**，human_1_note 与 human_4_note 均为「将叠完的毛巾翻开」（执行中与完成后都可回退）；**zip_up=T19/Medium，50/50**（摆正=单步 50 分大头），human_1=把包向左边移动、human_4=拉上拉链之后拉开；**color_arrangement=T06/Easy，30/30/40**，unseen_object_3=「没有其他积木 只有塑料积木」、human_1=绿色积木向右移动、human_4=红色积木向前移动 → **unseen 注记实抓语义=场景组合/材质变化（去干扰物、换材质），非全新实例；human_N 的 N 对应得分步序号** | [tasks_v2/fold_towel](https://unibot.unitree.com/tasks_v2/fold_towel/info.json)、[zip_up](https://unibot.unitree.com/tasks_v2/zip_up/info.json)、[color_arrangement](https://unibot.unitree.com/tasks_v2/color_arrangement/info.json)（webfetch 实抓 2026-11-30；curl 直抓仍被 WAF 拦 567） |
| F24 | 数据集行结构（first-rows API）：LeRobot v3 全量含 action.pivot[7]、gripper_controls[4]、lower_body[15]、base_command[4]、action_d435 等；提交接口 12 键观测是其子集；任务字符串存于 meta/tasks.parquet（非 tasks.jsonl） | datasets-server first-rows（检索 2026-11-30） |
| F25 | DDG 检索发现第三方备赛仓库 Ed-gjd/unibot-challenge（自述「赛制拆解/32任务总表/训练路线/提交接口验证」），现已 404（转私/删除）——旁证有选手在积极备赛，内容不可核实 | DDG 快照（检索 2026-11-30） |

**F3 修订**：v2 的 plug_charger unseen=「缺少其他颜色的插排」与本轮 color_arrangement 证据合并——unseen 轴主形态是**训练场景组成之外的配置**（移除干扰物/材质替代），指令文本不随 unseen 变体改变（同一 slug 的 5 条改写共享任务语义）。
**瓶颈假设**：B1~B7 承 v2；**B8（新）：全员都把评测时段当纯考试而非数据来源**——无任何公开方案提及会话日志/跨集记忆，开源生态亦无此实践先例（F11 的 33k 数据集是唯一公开数据源）。

## 1. 创新点清单 v3（UB-01~14；〔新增〕〔深化〕〔保留〕〔修剪〕〔暂缓〕标注本轮变化）

### UB-01 「VQA 双脑架构」〔保留；= UB-10 的大脑〕
- 同 v2（否决制+置信度门限+纯策略回退；输出收窄为状态机是非题）。**v3 追加职责**：UB-12a 的 held-out 指令兜底解析（路由失败时开放解析任务语义）。

### UB-02 「步骤分对齐训练」〔保留〕
- 同 v2（阶段条件化+得分点感知损失+自适应课程，详见 v2 §3.1）。**v3 变化**：p̂ 的在线来源新增 UB-13b 会话统计（跨集成败按节点计数），离线 33k 统计作冷启动。

### UB-03 「官方协议驱动的干扰恢复数据引擎」〔保留；数据来源重组〕
- 同 v2（60 条 human 注记→≤9 个扰动原语；resume-from-anywhere）。
- **v3 变化**：真机采集主通道升级为 **UB-13 评测会话日志**（免费 + 官方分布 + unseen 场景天然覆盖）；「仿真降级路线」降级为可选项——若会话日志充足，仿真只保留 UB-09c 蒸馏用途。恢复的执行决策移交 UB-14。

### UB-04 「嵌入式级实时推理服务」〔保留；新增 §6 合规维度〕
- 同 v2（FP8+TensorRT+CUDA Graph、N 端口共享后端+状态隔离、推测执行为调度选项、自适应块长=力觉采样前提）。
- **v3 新增**：F19 把时延稳定性与动作统计规律列为可信度评估项 → ① 一切新增 I/O（日志/记忆）必须异步缓冲零阻塞（E15 压测）；② 恢复动作限幅平滑（R13）；③ 推测执行否决路径保持低频不变。

### UB-05 「几何先验混合：抓取先验 + 插入伺服微例程」〔保留；感知栈合并〕
- 同 v2（relative EEF 转换（F15）、事件驱动伺服终止）。
- **v3 变化**：AnyGrasp 检测器与 UB-12b 开放词表检测合并为**统一感知栈**：一次前向同时产出目标实例框/掩码 + 抓取点 + 干扰物掩码，服务 UB-05 抓取先验、UB-12 绑定、UB-10 哨兵、UB-14 重定位——避免双检测器时延叠加。

### UB-06 「数据引擎：去伪影重标注 + 失败挖掘」〔保留〕
- 同 v2（空闲过滤、33k 全量重标注、AWR 阶段推进加权、失败挖掘回路）。**v3 变化**：失败数据来源新增 UB-13a 会话日志（官方分布）。

### UB-08 「短时程世界模型校验」〔维持暂缓〕
- 修剪规则不变：UB-03 恢复数据到位后困难任务成功率仍 <40% 才重启评估。

### UB-09 「软件力觉：无传感接触状态估计」〔保留〕
- 同 v2（夹爪滑移 CUSUM、关节接触/卡滞窗口检验、蒸馏接触三头；只发否决不发指令）。**v3 标定更新**：开度标尺按 F22 修正为 5.5→0.0（§3.2 容限重标）；阈值自校准移交 UB-13b 会话记忆。

### UB-10 「任务状态机编译器 + 分层技能库」〔保留；路由接口修正〕
- 同 v2（info.json→stage DAG+恢复边+干扰哨兵；6 个参数化技能；大脑两是非题）。
- **v3 修正**：slug 载入由精确匹配改为 UB-12a 语义路由（F21 证明输入为 5 路改写）；编译器输入补 F20 全名单（32/32 覆盖有据可查）+ F23 三份新样本（fold_towel 的双回退点、zip_up 的 50/50 结构）。

### UB-11 「MoLoRA 分治训练 + 合并交付」〔保留〕
- 同 v2（K=4 技能簇 LoRA、TIES/加权合并交付、失败补丁回路）。**v3 变化**：失败补丁回路（11d）正式挂接 UB-13c 成为「时段间学习」的学习端；A/B 验证利用端口异构权重（见 UB-13c）。

### UB-12 「指令路由 + 开放词表绑定 + 场景组合增广」〔新增｜灵感词：指令泛化〕【针对 B1、F21/F23】
- **动机**：F21 证明评测输入是 5 路改写（封闭已知集合，32×5=160 条全在公开数据集）；F23 证明 unseen 轴是场景组合/材质变化；纯 VLA 把指令当条件文本，路由与绑定都靠隐式泛化——头部方案大概率没有显式处理这两件事。
- **方法**（三级，成本递增）：
  a) **改写不变 slug 路由**：160 条已知指令建句向量索引（bge-small/Qwen3-Embedding 级，CPU 可跑），reset() 最近邻匹配→(slug, 置信度)；margin 低于阈值→VQA 开放解析（UB-01 兜底）。KB 级、零训练、仅 reset 时一次（§3.4）。
  b) **槽位-实例绑定**：解析指令槽位（颜色词/物品词/序数词）→统一感知栈（UB-05 合并版）开放词表 grounding（GroundingDINO+SAM2 或 Qwen3-VL grounding）→目标实例框/掩码；绑定结果供 UB-05 抓取先验、UB-10 哨兵（监测该实例）、UB-14 重定位；**不改观测接口**（策略仍吃原图，绑定只做仲裁——规则无关）。
  c) **场景组合增广**：分割引导训练增广——干扰物擦除（inpainting）/目标材质纹理替换/颜色重映射，直接对应 unseen 注记形态（F23），把「场景组成」从伪相关特征中剥离。
- **与现有方案差异**：头部=指令进 prompt 就完事；本方案把「语言→slug→槽位→实例」做成显式编译管线，语言理解失败从每步风险压成 reset 时一次性风险（§3.4）。
- **技术可行性**：高。a 纯工程；b 组件开源成熟；c 需 33k 分割掩码（SAM2 批处理 ~1 GPU 日）。
- **所需资源**：a 半天；b 2~3 天接入统一感知栈；c 增广管线 2 天 + 1 GPU 日；推理侧 a 在 reset()、b 低频异步，不占 get_action 关键路径。
- **落地步骤**：① 160 模板索引 + top-1 准确率（目标 100%）；② LLM 再生成 320 条 held-out 改写测鲁棒（目标 ≥95%）；③ color_arrangement 首选接入绑定（指令直接含颜色槽位）；④ 增广消融：unseen 形态合成集上 纯微调 vs +增广。
- **风险**：held-out 改写分布外（R14，两级路由兜底）；grounding 误绑（置信度门控+VQA 二次确认）。

### UB-13 「评测会话数据飞轮 + 免梯度会话记忆」〔新增｜灵感词：在线学习〕【战略级：全场唯一复利点】
- **动机**：官方评测时段是唯一能观测「官方评测分布」（unseen 场景配置、真机执行后效）的窗口；obs/action 全帧经我方代码（msgpack over ws，F7/F14），异步旁路落盘即免费数据；README §6（F19）只约束交互质量、未禁止本地日志。时段内梯度学习无 reward 信号且涉统计规律风险——**在线学习的正确形态是「时段内记、时段间学」**（B8）。
- **方法**（三层，全部零梯度）：
  a) **会话日志引擎**：PolicyService 内挂异步旁路 logger（每帧 obs 摘要+动作+时延→本地 ring buffer，episode 边界 flush），run_client 压测验证零时延影响（E15）。产出：官方分布真机 episodes（成功/失败全程、unseen 场景）。
  b) **免梯度会话记忆**（跨 episode 状态，reset() 不清）：指令 slug→成败统计与分阶段通过率 p̂（喂 UB-02 课程与 UB-14 决策）；物体→最近成功夹爪宽度/接近高度（UB-05 参数，按 F22 标尺记录）；UB-09 阈值自校准（误报/漏报计数在线调 h/τ）；块长 T_a bandit（成功率-时延折衷）。全部查表/标量更新，µs 级。
  c) **会话间补训回路**：日志→UB-06 失败挖掘→UB-11d 簇 LoRA 补丁→下次会话验证；**在线 A/B**：N 端口异构权重（端口 i 用 v(n)、端口 j 用 v(n+1)），N 台真机随机任务顺序=天然在线评估。
- **与现有方案差异**：没有任何公开方案把评测时段当数据源；头部方案每次评测=纯消耗，我们每次评测=复利。飞轮（a）+记忆（b）+补训（c）三者咬合，天然聚合 UB-06/09/11/14。
- **技术可行性**：高。a/b 纯工程（无新模型）；c 依赖 UB-11 已验证的 LoRA 通路。
- **所需资源**：a/b 合计 2~3 天工程；存储每 episode <1GB（图像可只存腕相机或下采样）；b 零训练成本；c 沿用 UB-11 预算。
- **落地步骤**：① logger 接入 + E15 压测（目标 p99 增幅 <5ms）；② 会话记忆三项回放收敛验证（E13）；③ 首次预约会话当「数据会话」用：全任务日志 + 端口异构 A/B 设计先行；④ 会话后 48h 内完成补丁训练与回放回归。
- **风险**：R12 合规（手册若禁跨集状态→退化为单 episode 记忆；日志仅本地）；日志 I/O 抖动（异步缓冲+E15）；评测时段稀缺（每次预约前先把 A/B 设计好，会话价值最大化）。

### UB-14 「恢复 MDP：期望步分预算下的恢复仲裁」〔新增｜灵感词：失败恢复〕【决策层收口】
- **动机**：v2 有触发器（UB-09/10）与数据（UB-03），缺决策层——检测到异常后「做什么」是期望收益问题不是反射。实抓证据：zip_up 50/50（保住摆正=50 分，是否值得赌拉链）、fold_towel human_1&4 双回退点、color_arrangement human 注记移动目标积木（外部强加失败与自生失败同框架）。
- **方法**：
  a) **恢复动作集** A_r={retry_skill(当前节点), back_to(n′), relocalize(重绑定目标实例, UB-12b), continue(冻结当前分值, 就地安全停), safe_exit(防连锁损坏)}；
  b) **决策规则**：ΔE(a) − λ·T(a) 最大者，ΔE 为期望步分差分（§3.3，由 §3.1 公式差分而来）；p̂ 冷启动=33k 离线分阶段通过率+保守先验，在线由 UB-13b 更新；**continue 是一等公民**——时间紧或 p̂_retry 低时锁住已有分值（恢复激进度应随进度递减，§3.3 特例②）。
  c) **resume-from-anywhere 训练**（深化 UB-03）：以 FSM 节点前置条件为锚、任意截断点恢复；恢复成功率按 (节点×失败模式) 统计回填 p̂。
  d) **失败模式×恢复映射表**：滑移→重抓；卡滞→wiggle/退针再进；脱落→relocalize+重接近；目标被移（human）→relocalize；进度回退（human）→back_to 对应节点。触发=UB-09 力觉+视觉哨兵，参数=UB-13b 会话记忆校准。
- **与现有方案差异**：头部方案无恢复行为（B3）；文献 recovery 多为固定技能重试；本方案把恢复做成带时间预算的期望步分 MDP，与计分结构（§3.1）和干扰协议（F4/F23）对齐——赛事特有。
- **技术可行性**：中高。a/d 规则可上线；b 需 p̂ 估计（冷启动有保守先验兜底）；c 是数据工程（UB-03/UB-13 已有方案）。
- **所需资源**：a/b/d 约 3~4 天；c 依托 UB-03/UB-13 数据；无新模型；决策在事件触发时才跑，µs 级查表。
- **落地步骤**：① 映射表+动作集实现，3 试点任务接 UB-10 状态机；② p̂ 冷启动（离线统计）；③ 扰动套件三臂对照（E14：恢复 MDP vs 固定重试 vs 不恢复，指标=期望步分）；④ λ 标定（与官方单 episode 时限对齐——手册 R1）。
- **风险**：p̂ 噪声误决策（保守先验+continue 兜底）；恢复动作自身失败浪费时间（T(a) 计入决策）；单 episode 时限未知（R1）。

**优先级与依赖（v3）**：UB-13（战略复利）→ UB-11d 补训 ← UB-06 挖掘；UB-14 ← UB-09 触发 + UB-10 节点 + UB-12 绑定 + UB-13b p̂；UB-12a → UB-10 slug 载入（修正）；UB-02 课程 ← UB-13b 统计；UB-04 工程线并行（新增 §6 合规维度）；UB-08 暂缓不变。

## 2. 总体方案骨架 v3（伪代码；◆=本轮增改）

```python
class UniBotPolicy:                          # 每端口一个实例；实例跨 episode 存活(UB-13)
    metadata = dict(control_space="ee",      # relative EEF：路点注入转相对增量(F15)
        obs_delta_indices={...}, image_resize={...: [240,320]},
        action_chunk_size=16, token=TOKEN)

    def reset(self, obs):
        instr = obs["observation.language"]
        self.slug, conf = INSTR_ROUTER.match(instr)      # ◆ UB-12a: 160 模板向量检索(F21)
        if conf < TH: self.slug = self.brain.parse_task(instr)  # held-out 兜底
        self.fsm = FSM_COMPILER.load(self.slug)          # UB-10
        self.node = self.fsm.entry
        self.hist = ActionHistory()
        self.mem = self.session_mem.load(self.slug)      # ◆ UB-13b: 跨集记忆(宽度/阈值/p̂)
        self.ep_log = LOGGER.open_episode(self.slug)     # ◆ UB-13a: 异步旁路日志
        self.adapters = self.merge or self.route(self.slug)  # UB-11

    def get_action(self, obs):
        st = self.state.update(obs)
        self.ep_log.async_write(st)                      # ◆ 零阻塞(F19 合规)
        residual = self.hist.residual(st)
        contact = self.force_proxy(residual, calib=self.mem)  # UB-09, 阈值=会话记忆校准
        if self.brain.due(st):
            self.verdict = self.brain.ask(st, node=self.node)  # 两是非题(UB-10)
        if self.verdict.sentinel or contact.slip or contact.jam:
            return self.recovery.plan(st, mdp=True)      # ◆ UB-14: 外部干扰与自生失败
                                                         #    同一期望步分仲裁(含 continue)
        if self.buffer.empty:
            skill = self.fsm.skill(self.node)
            T_a = 8 if skill.near_contact or contact.active else 16
            target = self.ground.bind(skill.slots, st)   # ◆ UB-12b: 槽位→实例(统一感知栈)
            chunk = self.policy.infer(st, stage=self.node,
                                      adapter=self.adapters[skill.cluster], T_a=T_a)
            chunk = self.geom.inject(skill, st, target, rel_ee=True,   # UB-05+F15
                                     grasp_width=self.mem.width(target)) # ◆ UB-13b 记忆参数
            chunk = self.smooth(chunk)                   # ◆ F19/R13: 限幅平滑
            self.hist.push(chunk)
        return chunk

    def on_episode_end(self):                            # ◆ reset 前捕获结局
        self.mem.update(self.slug, self.ep_log.outcome)  # UB-13b: p̂/宽度/阈值在线更新
```

## 3. 关键推导（3.1/3.2 承 v2 压缩重述；3.3/3.4 新增）

### 3.1 步骤分对齐目标（承 v2）
E[step score]=Σ_j w_j·Π_{i≤j} p_i，∂E/∂p_j=w_j·Π_{i<j} p_i。v3 用法扩展：UB-14 的 ΔE 即此式差分；UB-13b 会话统计是 p̂ 的在线来源（冷启动=33k 离线通过率）。zip_up 实抓（50/50）佐证「可靠性前移」策略：摆正=单步 50 分大头。

### 3.2 软件力觉检测量（承 v2；标定更新）
按 F22，g∈[0,5.5]（5.5=开，0=闭）。滑移 CUSUM：S_k=max(0, S_{k−1}+Δg_k−b)，S_k>h 触发；关节通道窗口统计量 T=|mean(e)|·√w/σ0；插入停滞=|Δz|<ε 且切向振荡。块边界采样率=1/T_a 控制步——自适应块长仍是力觉采样前提。v3 变化：b/h/τ 标定基准按 5.5 全行程重标，且阈值交 UB-13b 在线自校准。

### 3.3 恢复 MDP 的期望步分差分（新增，UB-14 决策基础）
异常检测于节点 j 执行中、j−1 已锁定。恢复动作 a 改变后续通过率向量 p(a)：

ΔE(a) = Σ_{k≥j} w_k·[Π_{i<j} p_i]·[Π_{j≤i≤k} p_i(a) − Π_{j≤i≤k} p_i(基线)]

决策 argmax_a ΔE(a) − λ·T(a)，预算约束 T(a) ≤ T_budget − t_elapsed；λ·T 为时间机会成本（后续干扰暴露风险∝时长）。三特例：① p̂_retry 低 → continue（ΔE≈0 但零风险、零额外暴露）；② 已锁定分值占大头（如 zip_up 摆正 50/100）→ 恢复激进度随进度递减：早期节点未锁定分数多、值得 retry；后期失败偏向 continue 锁分离场；③ relocalize 的 p̂ 依赖 UB-12b 绑定置信度（绑定失败→只剩 safe_exit）。

### 3.4 改写不变路由的最优性（新增，UB-12a）
指令空间=160 个已知点（32 任务×5 模板，F21）+未知改写分布。第一级：句向量最近邻——分布内同义改写是同一语义中心的近邻，可 100% 召回，零训练、reset 时一次；第二级：margin 低于阈值才落 VQA 开放解析（~1s，仍仅 reset 时一次）。两级结构期望路由误差 ≈ P(held-out)·ε_VQA ≤ 5%·ε_VQA；而端到端语言条件 VLA 的语言理解失败作用于**每一步**。结构化路由把语言风险从「每步」压到「reset 一次」。

## 4. 实验设计 v3（阶段 A~E 承 v2；E12~E15 新增）

- **E12 指令路由**：160 模板内 top-1=100% / held-out（LLM 再生成 320 条）≥95% / VQA 兜底链路端到端测试。
- **E13 会话记忆收敛**：33k 回放+合成扰动上模拟 p̂/宽度/阈值更新，报告收敛步数与最终偏差。
- **E14 恢复仲裁三臂对照**：6 扰动原语 × 3 试点任务：恢复 MDP vs 固定重试 vs 不恢复；指标=期望步分（§3.1）与完成率。
- **E15 会话日志压测**：run_client N=3 端口 ×30min，logger 开/关 p99 差 <5ms；跨集记忆读写 <1ms；日志完整性校验。
- **H7**：UB-12（路由+绑定+增广）使含 unseen 注记任务成功率 ≥+5pt；**H8**：UB-14 在扰动套件上期望步分 ≥+8pt（对照不恢复）。

## 5. 风险汇总 v3（R1~R14）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R1~R11 | 承 v2（手册未知/幻觉传播/采集成本/量化掉精度/端口隔离/榜单校准/VLM 杂乱/时延 SLO/力觉 sim2real/多 adapter 合规/score_steps 顺序） | 同 v2 |
| **R12** | 跨 episode 会话记忆/日志的合规性（README §6 未禁止但手册待核） | 三级退化：跨集记忆→单集记忆→纯策略；日志仅本地、不注回官方系统 |
| **R13** | 恢复动作的统计突变被 §6 可信度评估扣分 | 恢复动作限幅平滑+频率上限；continue 优先级提升（UB-14 一等公民） |
| **R14** | 评测指令为 held-out 改写（超出 160 模板） | 两级路由（§3.4）：向量检索→VQA 开放解析兜底 |

## 6. 下一轮迭代计划

1. **落地 UB-13 骨架**：logger + 会话记忆 v0（宽度/阈值/p̂ 三项）+ E15 压测——战略点最先动工；
2. **UB-12a 160 模板索引**与 E12 验证（半天级，先解决 UB-10 路由修正）；
3. **UB-14 映射表 v0**：3 试点任务接入 + E14 三臂对照的离线模拟版；
4. **情报更新**：注册拿手册（R1/R10/R11/R12 一次清）；第四次盯榜单（若上线，校准头部画像并核对 §3.1 计分假设）；
5. **修剪候补**：UB-03 仿真路线若 UB-13 日志数据充足则正式裁剪；UB-08 维持暂缓。

**本轮最值得押注的创新点**：UB-13「评测会话数据飞轮 + 免梯度会话记忆」——全场唯一随参赛进程复利增值的创新点：别人每次评测都是纯消耗，我们每次评测都在免费收集官方分布真机数据、自校准力觉/抓取参数、并用簇 LoRA 补丁把上周的失败变成下周的分数；它零梯度、零时延负担、有单 episode 退化路径，且天然聚合 UB-06/09/11/14 成为整个方案的学习中枢。
<!-- ARTIFACT:END -->
