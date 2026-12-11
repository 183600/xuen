# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL35 参赛创新研究(灵感循环 R35 · 用户测试 / 评测基准 / 联邦学习)· session v3 · 第 35 轮

**本轮随机灵感词**:用户测试、评测基准、联邦学习
**上一轮基础**:UB-V3-RL34(灵感词:指标体系/时空推理/可重构机构,产出 MTC-H 决策三棱镜:I-77 MTP/I-78 STC/I-79 AOK)。事实库 F1–F291、痛点 P-1~P-110、清单 I-1~I-79(活跃 67:P0 19/P1 45/P2 3,冻结 2)、假设 A1–A106、协议 E0–E114、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics/unibot-v1-challenge-dataset)三源互证。本轮复核(2026-12-11)四条:①官网首页本次**完整渲染**出 8 行榜单表(MolmoAct2/DexHacker 29.7%/39.0 起,与 JSON 逐位一致)——R34 的「空壳」确系渲染管线波动(F292);②leaderboard_data.json(Published-Time 2026-10-08)全量复现:8 家庭/specialist 空/32 任务;**k_m 指纹逐模型复现**(step≡k_m×SR,256 点最大相对偏差 ≤0.051%;k_m=MolmoAct2 1.3131/WALL-OSS-0.5 1.3649/DreamZero 1.3584/Spirit-v1.5 1.328/DM0 1.3489/PI-0.5 1.3421/GigaBrain-0 1.3053/GR00T N1.5 1.3707);相邻名次差 7/7(1.2/0.6/2.0/2.4/0.7/0.2/2.1)全部淹没在二项噪声(sd≈2.3–2.6pp)内;榜首 29.7% 仍<30%(F292);③GitHub repo 仍 2 commits(pushed 2026-08-21,updated_at 2026-10-11 仅元数据,stars 7);HF collection 32 项(lastUpdated 2026-09-11)(F293);④英文手册节选复核:单模型/32 任务/架构不限/自部署/Generalist 唯一计分/tie-break/「The 10 runs include the following 5 generalization types, each appearing twice」/「An unscored single-task testing channel is also available」全部逐字维持;**本轮关键新抄录:「The evaluation process is fully automated and requires models to maintain stable online inference capabilities while operating under uniform constraints to ensure fairness.」与「Participating teams are fully responsible for deploying and maintaining their model inference services.」——交付稳定性是手册明文义务,评测全自动、无人工救场(F294)**。

**本轮新增判断(核心)**:R34 建立证据之上的决策三棱镜 MTC-H(度·时·构);本轮三个灵感词拼出**决策之下、交付之侧的验证三链 UFC-H(User-acceptance × Interference-corpus × Federated-consolidation)**,四个洞察:

1. **「用户测试」的正确落点不是找人类受试者,是把「评测平台与其 API」当作我们模型的唯一用户,做提交前验收(UAT)**。手册把「stable online inference」写成参赛者明文义务、评测全自动无救场(F294);一次评测期崩溃/超时烧掉的 10 trial 与策略差 10pp 在官方数字上不可分;**E[J]=P(交付健康)×J̄——P(H) 是 J̄ 的乘子,是 34 轮推理时资产之外唯一未被管理的失分面**。机器人验收测试有成熟方法论(BDD+知识图谱+仿真,2507.05125),VLA 闭环失效有解剖学教训(2609.23048:离线 0.996 教师比→闭环 0/72,结构化坍塌,四种疗法失败)——**「离线过≠闭环过」要求验收台必须含闭环回放**;8 家庭在「交付护栏」一格全部无证据。
2. **「评测基准」的正确落点不是再造分数,是测量科学:轴分层影子基准×配对差分×可重复性协议**。F284 已证官方三元组只有 avg SR 一个自由度且 7/7 名次差全没在噪声里;2505.08216 把可重复性升格为统计查询评测的一等属性——MTP L1 的轴分层内部评测必须用配对差分+分层 bootstrap,否则 +1~3pp 的模块增益在 2.42pp 噪声里不可见。**基准元分析是免费先验矿**:ProTracer/FailTime(免训练 VLM+本体感觉失败诊断与失败起点定位)、HARP-Bench(主动人类四条件 Cueing/Contribution/Interruption/Co-presence)、RoboCommons(开放演化评测)的失败分类学可导入 MTP L3 归因先验(0 GPU·天)。
3. **「联邦学习」在本赛的真身不是多方隐私训练,是「数据孤岛整合」**:HF 394 个 G1_* 数据集=天然 silo(F286/F293);联邦 VLA 已是 2026-09 活跃簇(2609.22973 实证测试床:联邦范围>聚合算法;Co-VLA 2609.19923;非IID 蒸馏 2609.32239),**而「单队内任务族孤岛×无通信合并」的生态位空着**:LoRA per family+TCR 轨迹校准回归合并(2611.25575:免梯度、跨任务阶段+迭代中间态两时间尺度校准)产出单一合规模型;2609.23048 教训要求任何合并产物过 REB 闭环配对门。I-82 FMM 以 ≤2 GPU·天 特批试探测这一格(P2 期权,默认可整体取消,零训练主线不动)。
4. **「用户测试」的第二落点是「干扰者测试」:τ 校准语料的真人化**。人为干扰轴=每任务 2/10(单轴≈10% 权重,F287),而 STC 的 τ_hold/τ_yield 与 C23 v_max 都校准在 REB 合成脚本上(R-STC-3);**无真机真人语料**(RGB-D+手部关键点→世界系轨迹,2609.04958 MINT/2512.16907 类管线;2609.18650 证明无机器人人类交互数据可转移)是唯一零真机校准迁移路径——I-81 UIC,2 人·天。另:**Tripwire(2611.27182)已把「事件驱动中断×人为扰动×免训练 harness」占住**(agent 自编程 tripwire,紧凑 VLM 定位人+测距,触发即停策略)——STC 独占格收窄为「预报层」(TTC 扫掠预报×临界段语义×conformal 校准×毫秒解析),且 STC 可作 tripwire 类 harness 的条件供给层(组合而非对抗);hold/yield 仲裁的合规论证反而因 Tripwire 发表而增强。

**重大更新(R35 外部核查,检索日期 2026-12-11,来源见产物区 F292–F298)**:
①四源(官网/榜单 JSON/GitHub/HF)数字零变化,首页渲染恢复完整(F292–F294)。
②手册交付稳定性义务明文抄录——「评测全自动+稳定在线推理义务」使交付护栏从工程美德升格为规则义务(F294)。
③验收/评测科学族五篇(2025-05~2026-12):BDD 自动验收测试(2507.05125)/可重复性统计查询(2505.08216)/闭环坍塌因果解剖(2609.23048)/RoboCommons 开放演化评测+26 人用户研究(2612.12064)/ProTracer 失败诊断+FailTime(2609.21369)——「交付验收」与「失败诊断」均已方法论化,参赛方验收台空着(F295)。
④主动人类/干扰族:HARP-Bench 四条件(2611.11123)/**Tripwire(2611.27182,对 STC 既占位又背书)**/DexTacHIL-RL 任务约束人类干预(2612.05756)/VLPSA 全身安全滤波(2609.22462)(F296)。
⑤联邦/合并族:2609.22973/2609.19923/2609.32239/2610.32888/**TCR 2611.25575**/2611.37767/2609.18650 游戏化无机器人数据采集(F297)。
⑥手部语料族:2512.16907 自我中心 3D 手轨迹预测/2609.04958 MINT 世界系手运动估计/2611.23970 TOMAS 手预报(F298)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R34;本轮记 **R35**。

## 0. 本轮方法

1. **增量核实**:官网首页(本次完整渲染 8 行表)+leaderboard_data.json(r.jina.ai 全量解析+k_m 指纹复算)+GitHub API(repo/commits)+HF collection API+英文手册(节选);arXiv 八路检索(Q1 user study×manipulation/Q2 human interference/Q3 acceptance testing×robot/Q4 benchmark×failure analysis/Q5 federated learning×robot/Q6 model merging×robot/Q7 fault tolerance×inference/Q8 hand trajectory×dataset),摘要精读 10 篇(Tripwire/HARP-Bench/BDD 验收/可重复性 SQ/ProTracer/闭环坍塌/TCR/联邦微调测试床/游戏化无机器人采集/RoboCommons)。全部带来源与检索日期(F292–F298)。
2. **四镜头挖掘(IM-4)**:痛点(P-111 交付健康度不可见且是手册明文义务/P-112 校准语料合成性/P-113 数据孤岛未开采)×免费资产(unscored 单任务测试通道=canary 预算;F276/F285 契约事实=mock 契约矩阵原料;REB+ETS+HIL-T=故障注入台;RGB-D+现成手部关键点工具=真人语料管线;394 G1_* 数据集=合并孤岛;公开基准失败分类学=归因先验)×接口(remote API 自部署=我们控制运行时与降级;reset() 清零=契约断言可脚本化;单模型条款=合并产物合规)×证据(F294 明文义务;2507.05125 方法论;2609.23048 教训;2611.25575 合并可行性;2609.22973 范围>聚合;HARP-Bench 分类学)。四镜头全过:I-80/I-81/I-82;只过一两道被弃:终端用户满意度、评测员社交工程、隐私联邦协议、联邦 RL 仿真训练、全量混训默认化、学习式评测代理替代官方评测。
3. **词汇交叉**:
   - **用户测试**:保留 I-80 UAT(平台=用户:契约/故障注入/降级链/canary)+I-81 UIC(干扰者测试:真人语料重锚定)。弃用:终端用户满意度研究(赛事无此维度)、评测员社交工程与 WoZ 意图探测(合规风险+R31 已弃意图建模)、真人受试者可用性研究(评测对象是平台不是人)。理由:F294/F295/F296。
   - **评测基准**:保留 MTP L1.5 统计协议升级(配对差分+分层 bootstrap+重复性协议)与 L3 元分析先验导入(E118,0 GPU·天)、UAT 影子干跑共享同一统计底座。弃用:再造官方分数、teaser 校准(F264)、学习式 PRM 评测期在线裁判(R34 弃)、RoboCommons 式任务生成替代官方评测(列观察)。理由:F284/F295。
   - **联邦学习**:保留 I-82 FMM(孤岛合并,P2 特批硬顶)。弃用:多方隐私联邦协议(单方部署无隐私面)、联邦 RL 仿真训练(算力+纯 sim RL 已弃)、在线联邦更新(跨 episode 更新已弃)、全量混采联合微调作为默认路径(算力失配)、Fleet Experience 式多机经验池(单队单模型,列观察)。理由:F297、算力、E82⑩。
   - **三词共振**:UFC-H 交付验证三链——UAT 管乘子(E[J]=P(H)×J̄)、UIC 管校准(主押注 STC 的头号风险缓解)、FMM 管数据期权(P2);三者都不动 R34 主栈一行代码(UAT 仅包裹)。主押注 **I-80 UAT**。
4. **深化**:新增 I-80/I-81/I-82(见产物区 9.2);I-77 MTP 增 L1.5 统计协议与 L3 元分析导入;I-78 STC 差异表增 Tripwire+R-STC-4、τ 校准源升级待 E116;I-62 CIA 增 C24(语料覆盖检查)、C23 v_max 锚定源改 UIC;I-71 REB 增脚本库 v2;I-49 增「UFC 三链+九篇差异表+语料覆盖表」。活跃 67→**70**(P0 19/P1 47/P2 4;冻结 2)。
5. **修剪**:维持 R26–R34 全部弃用;新增弃用 6 条:终端用户满意度研究/评测员社交工程与 WoZ 意图探测/隐私多方联邦协议/联邦 RL 仿真训练/全量混采联合微调作为默认路径/学习式评测代理替代官方评测;列观察 3 条(RoboCommons 任务生成、Co-VLA 共识训练、Fleet Experience 2609.25736);待裁定 2→4 条(E82⑥ 步骤分早退闸维持、E82⑧ 时机闸合规定位维持、E82⑩ 训练数据来源边界新增、E82⑪ 降级/停止动作计分语义新增)。

## 1. 榜单复核(R35:数字零变化,k_m 指纹复现)

8 家庭数字与 R33/R34 逐位一致(29.7/28.5/27.9/25.9/23.5/22.8/22.6/20.5);specialist 空;榜首仍<30%。本轮复算:step≡k_m×SR 逐模型最大相对偏差 ≤0.051%(与 F284 同量级),k_m 指纹 8/8 复现;名次差 7/7<二项噪声。五大瓶颈维持+R30–R34 补刀维持;R35 再补一刀:**8 家庭在「开发仪表/时机层/构型层/交付护栏/真人校准语料」五格全部无证据——榜单数字对交付崩溃与校准漂移完全失明,2.42pp 噪声里的盲区比想象更大**(F292–F296)。

## 2. 新增痛点(P-111~P-113,接 R34 的 P-1~P-110)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-111 交付健康度不可见:评测期崩溃烧 trial 不可回收,且稳定性是手册明文义务** | F294(「fully automated…maintain stable online inference」+参赛者全责)、F295(2609.23048 离线 0.996 教师比→闭环 0/72;2507.05125 验收测试方法论) | E[J]=P(交付健康)×J̄:一次服务崩溃/超时/OOM 在官方榜上与策略变差不可分;我们控制运行时却无验收台;离线通过≠闭环通过。需要:契约矩阵+故障注入+降级链(safe_action)+影子干跑+计分外通道 canary(≤24 次冒烟)。 |
| **P-112 校准语料合成性:STC 的 τ/C23 阈值建在合成脚本上** | F287(人为干扰轴 2/10)、F296(HARP-Bench 证明「主动人类」已基准化但属组织侧)、R-STC-3(REB 失配) | 真人干扰者的速度分布/急动/犹豫/变向未采样;合成脚本分布若与真人 TV 距离大,conformal 覆盖保证失效。需要:无真机真人语料(RGB-D+手部关键点→世界系轨迹)→脚本库 v2→τ/C23 重锚定+KS 检验+C24 覆盖表。 |
| **P-113 数据孤岛未开采:394 个 G1_* 数据集=天然 silo,联合混训是唯一被默认的整合方式** | F286/F293(HF 32 项 collection/作者 409 数据集)、F297(联邦 VLA 活跃簇+TCR 合并+2609.22973 范围>聚合) | 在「单模型、自部署、算力受限」约束下,按族 LoRA+无通信合并是唯一低预算训练侧路径;8 家庭均为单底座,合并证据缺失;2609.23048 教训:任何合并产物必须过闭环配对门。 |

## 3. 灵感词交叉(保留/弃用与理由)

- **用户测试**:保留 I-80 UAT+I-81 UIC。弃用:终端用户满意度研究、评测员社交工程/WoZ 意图探测、真人受试者可用性研究。理由:F294/F295/F296、R31 意图建模已弃。
- **评测基准**:保留 MTP L1.5/L3 升级(E118)+UAT 影子干跑。弃用:再造官方分数、teaser 校准、PRM 评测期裁判、任务生成替代官方评测。理由:F284/F295。
- **联邦学习**:保留 I-82 FMM(P2 特批)。弃用:隐私联邦协议、联邦 RL 仿真训练、在线联邦更新、全量混训默认路径、多机经验池。理由:F297、算力、E82⑩。
- **三词共振**:UFC-H;主押注 I-80 UAT(P1),I-81 UIC(P1),I-82 FMM(P2 期权)。

## 4. 新增假设(A107–A109,接 R34 的 A1–A106)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A107** | I-80 UAT:mock 契约套件覆盖 obs/action 键矩阵 100%;10 类故障注入检测+正确降级率 ≥95%;降级动作在 REB 上零额外失败;320-trial 影子干跑零未恢复崩溃;canary 首轮 ≤24 次冒烟 | 高(纯工程,原料全现成) | E115 | 退「简化降级(仅 safe_action)」→退「仅审计日志」 |
| **A108** | I-81 UIC:≥6 参与者×6 原型×≥8 次;真人 vs 合成速度分布 KS 检验 p<0.05;UIC 重校准后 E112 配对重跑干扰轴不劣于合成校准且覆盖落 [88%,92%];τ 漂移量化入册 | 中(管线标准;真人≠评测员是残余风险) | E116 | 退「仅 C23 v_max 重锚定」→退「仅统计入册」 |
| **A109** | I-82 FMM:2 架构敏感簇 family 试点,合并模型 REB 闭环配对 ≥ 底座+2pp 且 ≥ joint-LoRA(2 任务)−1pp;无结构化坍塌;合并+校准 ≤2 GPU·天 硬顶 | 低中(合并非单调;闭环坍塌前例) | E117 | 退「仅最佳单 family 适配器」→弃训练侧(回零训练主线) |

> 继承:A1–A106 按 R34 闸门继续;R35 只叠加 A107–A109。

## 5. 下轮计划(E115–E118 新增;E111–E114 与更早实验继续在飞;除 FMM 外全部本地/离线/合成)

1. **E115 UAT 故障注入审计(0.1 GPU·天)**:契约矩阵(obs/action 键集×语义断言,mock server)→10 类故障×n≥20 注入→检测/降级/恢复率→320-trial 影子干跑→canary 预算策略 v1;门:A107。
2. **E116 UIC 采集与校准迁移(2 人·天+0.1 GPU·天)**:6×6×8 语料采集(RGB-D+MediaPipe→世界系)→统计(KS)→REB 脚本库 v2→E112 配对重跑→τ 漂移+C23 v_max 重锚定+C24 覆盖表;门:A108。
3. **E117 FMM 试播(特批,硬顶 2 GPU·天,可整体取消)**:2 family LoRA(r=16,scope 按 2609.22973 教训)→TCR 式合并(TIES/DARE 辅)→REB 闭环配对 vs {底座,单适配,joint};结构化坍塌检测复用 E111 分解器;门:A109。
4. **E118 基准元分析与先验导入(0 GPU·天)**:FailTime/HARP-Bench/LIBERO/ManhattanBench/RoboCommons 失败分类学→MTP L3 P(m 修复 s) 先验 v2;重复性协议(2505.08216)入 L1.5;九篇差异表入 I-49。
5. **E82 扩展**:规则册精读追加「⑩训练数据来源边界(微调数据是否限官方数据集;外部预训练权重已由 8 家庭实践证成)⑪降级/停止动作的计分语义(safe_action=hold 同源论证;连续失败停止是否计失败)」;与①-⑨ 合并一次读完。
6. **继承**:E111–E114(MTC-H 矩阵)与 E107–E110、E103–E106、E86–E102、E78–E85 继续,按原闸门。
7. **资源**:核心轮 E115+E116+E118 合计 **0.2 GPU·天+2 人·天**;FMM 特批 ≤2 GPU·天 独立账本;UAT 包裹层常开(纯自身工程无合规面);UIC/FMM 不触评测期行为。

## 6. 本轮最大风险

**一句话**:①canary 对计分外通道的限速未知→预算保守(≤24 次)+只冒烟不调参;②降级/停止语义未裁定(E82⑪)→safe_action 本质=hold(与 STC 同源)先备案,默认降级不停止;③真人语料≠评测员行为(R-UIC-1)→τ 取两分布保守并集+C22 覆盖带监控维持;④FMM 合并负迁移/闭环坍塌(2609.23048 前例)→闭环配对门+硬顶+退路链;⑤Tripwire 占位使 STC 新颖性收窄(R-STC-4)→重定位「预报层」+组合式供给+E112 增对照回放。**可观测前兆**:E115 检测率<95%;E116 KS 不显著或重跑劣化;E117 闭环<底座+2pp。**退路链**:UAT 退「简化降级」→「仅日志」(纯工程无栈风险);UIC 退「仅 C23 锚定」→「仅统计」;FMM 退「仅最佳单适配器」→弃训练侧。主栈回 R34 原样,UAT 包裹层可选剥除。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F291 继承 R1–R34;本轮新增 **F292–F298(检索日期 2026-12-11)**:
  - **F292 官网首页+榜单 JSON 复核**:https://unibot.unitree.com/ 与 https://r.jina.ai/https://unibot.unitree.com/leaderboard_data.json——首页本次**完整渲染** 8 行榜单表(MolmoAct2/DexHacker 29.7%/39.0、WALLOSS 28.5%/38.9、DreamZero 27.9%/37.9、spirit 25.9%/34.4、DM 23.5%/31.7、PI 22.8%/30.6、GigaBrain 22.6%/29.5、gr00t 20.5%/28.1),与 JSON 逐位一致;R34 空壳系渲染波动;榜单 JSON Published-Time 仍 2026-10-08。**本轮复算**:step≡k_m×SR 逐模型 256 点最大相对偏差 ≤0.051%,k_m 指纹 8/8 复现(MolmoAct2 1.3131/WALL-OSS-0.5 1.3649/DreamZero 1.3584/Spirit-v1.5 1.328/DM0 1.3489/PI-0.5 1.3421/GigaBrain-0 1.3053/GR00T N1.5 1.3707);相邻名次差(1.2/0.6/2.0/2.4/0.7/0.2/2.1)7/7 全部<二项噪声(逐模型 sd 2.26–2.55pp);specialist 空;榜首 29.7% 仍<30%。
  - **F293 GitHub+HF 复核**:https://api.github.com/repos/unitreerobotics/unibot_submission——2 commits(first 2026-07-10;version 2 2026-08-21 "support observation-based frame-skipping stacking, image scaling at the test en…"),pushed_at 2026-08-21T14:23:53Z、updated_at 2026-10-11T08:04:12Z(仅元数据)、stars=7;https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset——32 项、lastUpdated 2026-09-11T08:31:57Z。F285/F286 全部维持。
  - **F294 英文手册复核**(https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh,经 r.jina.ai,节选):单模型全 32 任务、混用禁止、架构不限(World Models/VLAs)、自部署、Generalist 唯一计分、tie-break、「Each task is executed 10 times independently… The 10 runs include the following 5 generalization types, each appearing twice」、「An unscored single-task testing channel is also available for participants to validate model capabilities」逐字维持;**关键新抄录两条:①「The evaluation process is fully automated and requires models to maintain stable online inference capabilities while operating under uniform constraints to ensure fairness.」②「Participating teams are fully responsible for deploying and maintaining their model inference services. The organizers do not execute participants' model code or weights directly.」——交付稳定性=明文义务+全自动无救场;注册须邮件申请(email+Token);中文手册另链(Uz7OdFBc…)。轴枚举仍在登录墙 wiki。**
  - **F295 验收/评测科学族**:①**Automated Behaviour-Driven Acceptance Testing of Robotic Systems https://arxiv.org/abs/2507.05125(2025-07)**——BDD 扩展到机器人验收准则:领域特定语言+知识图谱模型+Isaac Sim 自动生成执行验收测试,pick-and-place 实证——**「机器人验收测试」方法论存在,UAT 差分:对象是模型服务×评测 API 的契约/故障/降级/闭环,不是机构行为**;②Rethink Repeatable Measures of Robot Performance with Statistical Query 2505.08216(2025-05)——可重复性(跨利益相关者/时间/地点同结果)是统计查询评测的一等属性——**MTP L1.5 统计协议外部背书**;③**Anatomy of a Closed-Loop Collapse 2609.23048(2026-09-19)**——8 层蒸馏 Octo-Base 离线 0.996/1.000 教师比→闭环 0/72,结构化坍塌(早期阶段渐退,transport 类 0%),负 late-heavy z 残差签名,四种标准疗法(续训/域内数据/修复分支)失败——**「离线过≠闭环过」的解剖学证据;任何训练侧产物(含 FMM 合并)必须过闭环配对门**;④RoboCommons 2612.12064(2026-12-07)——语言驱动开放演化评测 harness+共享任务仓+26 人用户研究(usability/workload)——**「用户研究」已进入评测工具族,但其对象是任务生成工具而非参赛模型;列观察**;⑤ProTracer 2609.21369(2026-09-18)——免训练 VLM+本体感觉失败分析:二分类/归类/解释/**失败起点定位**,FailTime 基准——**MTP L3「失败首阶段」的组织侧同类物;MTP 差分:参赛方内部、REB 回放、模块归因分诊、0 GPU·天**。
  - **F296 主动人类/干扰族**:①**HARP-Bench https://arxiv.org/abs/2611.11123(2026-11-08)**——「humans actively sharing the workspace」操作基准,四条件 **Cueing/Contribution/Interruption/Co-presence**,配对人前变体——**「主动人类」已基准化(组织侧);UIC 原型分类学命名参考+干扰轴权重旁证**;②**Tripwire https://arxiv.org/abs/2611.27182(2026-11-20,v4)**——「training-free, event-driven harness in which the agent programs its own interrupts…a lightweight, stateful Python program that runs alongside the policy, can query a compact VLM (locate a person and measure their distance), and decides whether the call continues or control returns to the agent. When it fires, the harness halts the policy」——**「免训练事件驱动中断×人为扰动」生态位被占;STC 独占格收窄为「预报层」(TTC 扫掠预报×临界段语义×conformal×毫秒解析 vs Tripwire 的距离快照×秒级 VLM);hold/yield 动作仲裁的合规论证因该范式发表而增强;组合式:STC 的 ttc_conflict 可作 tripwire 条件**;③DexTacHIL-RL 2612.05756(2026-12-03)——任务约束人类干预作触觉 RL 信号(训练侧);④VLPSA 2609.22462(2026-09-18)——泊松安全动作全身安全滤波(控制级,CRISP 族)。
  - **F297 联邦/合并族(2026-09~11 活跃簇)**:①**An Empirical Study and Open Testbed for Federated Fine-Tuning of VLA Models 2609.22973(2026-09-19)**——3 个预训练 VLA×LIBERO40+2 真机站联邦微调系统研究:联邦参数范围×3 种聚合×分布移位评测;**教训:「联邦范围(scope)的选择支配聚合算法的选择」——FMM 的 LoRA scope 依据**;②Co-VLA 2609.19923(2026-09-17)共识联邦训练(多机客户端,列观察);③2609.32239(2026-09-26)联邦子空间引导蒸馏 non-IID 多机(列观察);④2610.32888(2026-10-23)人类纠正的联邦 VLA 适配安全(隐私/安全面,列观察);⑤**Trajectory-Calibrated Regression(TCR)2611.25575(2026-11-19)**——「execution-aware, gradient-free framework that consolidates robot specialists into a single policy」:校准输入取自跨任务阶段的 expert rollout+迭代动作生成的中间态两时间尺度;已合并块的输入重算;两遍校准——**「具身策略合并」可行性直接背书;FMM 差分:孤岛=单队内 32 任务数据集(非多机器人站点)、预算 ≤2 GPU·天、闭环配对门**;⑥2611.37767(2026-11-27)margin-aware spectral LoRA 合并(辅助参考);⑦**From Gameplay to Policy 2609.18650(2026-09-16)**——VR 游戏化**无机器人**人类交互数据采集(Project Kitchen)+Game2Policy 提取具身不变 affordance(接触点/子目标)——**「无真机人类数据可转移」范式背书 UIC**;⑧2609.25736(2026-10-19)96 机器人 Fleet Experience 集体经验学习(多机,列观察)。
  - **F298 手部语料族**:①2512.16907(2025-12-18)Flowing from Reasoning to Motion——自我中心人类交互 3D 手轨迹预测;②MINT 2609.04958(2026-09-04)——世界系相机+手运动统一估计管线(UIC 提取参考);③TOMAS 2611.23970(2026-11-18)——拓扑感知自我中心手预报。三者共同背书「真人手轨迹→世界系→预报/校准」管线成熟度。
- **内部事实**:I-80 UAT 的契约矩阵/故障类/降级链/canary 预算;I-81 UIC 的原型集/提取管线/四用途/C24;I-82 FMM 的孤岛选择/TCR 合并/闭环配对门/预算硬顶;C24。均为**内部构造**。**内部初判**:UAT 契约检查 <0.05ms/chunk(常开,纯自身工程);降级路径 <1ms;UIC 纯离线(2 人·天+0.1 GPU·天);FMM 训练侧特批 ≤2 GPU·天 硬顶、默认关、可整体取消;E82⑩/⑪ 裁定前 FMM 数据面与停止语义不启用。
- **工作假设更新**:①-⑦(R34)维持;新增 **⑧ E[J]=P(交付健康)×J̄——交付健康度是一等优化对象,UAT 是其唯一工具;⑨ 合成校准语料需真人语料迁移修正(分布差异以 KS 检验量化);⑩ 离线通过≠闭环通过(2609.23048)——任何训练侧产物必须过 REB 闭环配对门;⑪ 联邦范围>聚合算法(2609.22973)——FMM 的 LoRA scope 是第一设计变量**。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R34;本轮记 **R35**。
- **计数**:R34 活跃 67(P0 19/P1 45/P2 3);R35 新增 **I-80 UAT(P1)、I-81 UIC(P1)、I-82 FMM(P2 特批期权)**;活跃 **70**(P0 19/P1 47/P2 4);冻结 **2**(I-22/I-27);新增弃用 6 条(终端用户满意度研究、评测员社交工程/WoZ 意图探测、隐私多方联邦协议、联邦 RL 仿真训练、全量混采联合微调作为默认路径、学习式评测代理替代官方评测);列观察 3 条(RoboCommons 任务生成、Co-VLA 共识训练、Fleet Experience 2609.25736);待裁定 4 条(E82⑥ 步骤分早退闸、E82⑧ 时机闸合规定位、E82⑩ 训练数据来源边界、E82⑪ 降级/停止动作计分语义)。
- **主线演进**:R30 VER-H→R31 WIO-H→R32 ZOM-H→R33 REM-H→R34 MTC-H→R35 **UFC-H 交付验证三链(User-acceptance × Interference-corpus × Federated-consolidation)**(第十九层)。全部正交叠加,单开关可回退。

## 1. 算法名称

**UFC-H: User-acceptance-test × Interference-corpus × Federated-consolidation(交付验证三链)**
- **I-80 UAT(User-Acceptance Test harness & Delivery-Guard,提交前验收测试台与交付护栏,P1,本轮新增,主押注)**:四层:L0 契约层(obs/action 键矩阵×语义断言,来源 F276/F285:reset() 清零、obs_delta_indices 双职能、图像缩放、control_space 互斥、数值范围;mock server 逐键生成);L1 故障层(10 类注入:缺键/黑帧/键乱序/延迟尖刺>预算/进程崩溃 kill-9/OOM/动作被拒/重复 reset/连接中断/形状失配或 NaN,每类 n≥20);L2 降级层(exception/黑帧/NaN→safe_action=零增量+夹爪保持,**D-hold 复用**;latency>p99→safe_action(放弃缓存动作,保守);连续 3 次失败→安全停+审计转储;全部写 HIL-T 台账);L3 canary 层(计分外通道,首轮 ≤8 任务×3 trial=24 次**冒烟**(服务活/键合法/动作可解析/延迟 p95<预算),均匀+高方差 family 优先,不调参)。**期望分分解:E[J]=P(ok)·J_ok+P(degraded)·J_deg+P(failed)·0**。常开(纯自身工程,零合规面);剥除=R34 原样。
- **I-81 UIC(User-Interference Corpus,真实人类干扰语料与校准迁移,P1,本轮新增)**:原型集 A={cross 横穿,flick 拂开,displace 挪移,hover 徘徊,snatch 抢夺未遂,dual 双手协同}(命名参考 HARP-Bench 条件学,不混用其数据);采集 ≥6 参与者×6 原型×≥8 次,RGB-D 俯拍+手部关键点(2609.04958 MINT 类管线)→腕+食指尖世界系轨迹,置信门;统计(v/jerk 分位、变向率、犹豫比例、路径长度)+KS 检验 vs REB 合成分布;四用途:①REB 脚本库 v2(真实轨迹+速度重采样×{0.8,1.0,1.25});②τ_hold/τ_yield 以 UIC 分轴 conformal 重校准(**R-STC-3 主缓解**);③C23 v_max←UIC P99×0.8 安全系数(评测期只读不变);④E112 配对重跑。**C24 语料覆盖检查**:原型×速度分位覆盖表,未覆盖区→τ 保守化(取更小 τ)。
- **I-82 FMM(Federated Model Merging over dataset silos,数据孤岛联邦合并,P2 特批期权,本轮新增)**:孤岛集 S=HF collection 32 任务数据集(394 作者数据集为超集);试点=架构敏感簇∩工具/双手族 2 任务;θ_i=LoRA(M0;r=16;**scope 按 2609.22973 教训选后段投影层**);合并 θ*=**TCR(2611.25575)式轨迹校准回归为主**(校准输入=各 expert 闭环 rollout 的任务阶段×迭代中间态),TIES/DARE 修剪为辅;产物=单一模型 M*=M0⊕θ*(单模型条款合规);**闭环配对门**(2609.23048 教训):REB 同种子配对 vs {M0,θ_1,θ_2,joint-LoRA(2 任务混合)},结构化坍塌检测复用 E111 阶段分解器;预算硬顶 ≤2 GPU·天,超顶即停,独立账本,默认可整体取消。
- **升级项(不重复计数)**:I-77 MTP 增 L1.5 统计协议(配对差分+分层 bootstrap+重复性协议 2505.08216 背书)与 L3 元分析先验导入(FailTime/HARP-Bench/LIBERO/ManhattanBench 失败分类学,E118);I-78 STC 差异表增 Tripwire+R-STC-4、τ 校准源升级待 E116;I-62 CIA 增 C24、C23 v_max 锚定源改 UIC;I-71 REB 增脚本库 v2;I-49 增「UFC 三链+九篇差异表+语料覆盖表」节。
- **方法 0/1/2 维持**:IM-4 四镜头矩阵;PEV→TCE-2;SRS 维持。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63/I-64/I-65/I-66/I-67/I-68/I-69/I-71/I-72/I-73/I-74/I-75/I-76/I-77/I-78/I-79/**I-80/I-81**;P2=I-70/**I-82(特批期权)**;I-80 常开纯自身工程;I-81 纯离线先行;I-82 默认关、E117+E82⑩ 双门后开;I-78/I-79 维持 R34 双门后开。

## 2. 核心思想(十二句)

1. **官方榜单对交付崩溃完全失明**:一次评测期服务崩溃/超时烧掉的 10 trial 与策略差 10pp 在 avg SR 上不可分;手册把「maintain stable online inference」写成参赛者明文义务、评测全自动无救场(F294)——**E[J]=P(交付健康)×J̄,P(H) 是 J̄ 的乘子,是 34 轮推理时资产之外唯一未被管理的失分面**(P-111)。
2. **I-80 UAT 填「交付护栏」格**:契约矩阵(reset 语义/键集/delta_indices 双职能/图像缩放/控制空间互斥)×10 类故障注入×降级链(safe_action=hold,复用 D-hold 不动点)×计分外通道 canary(≤24 次冒烟)——它保护的不是某个模块,是**全部 34 轮资产的期望分乘子**。
3. **验收测试在机器人学有方法论、VLA 闭环失效有解剖学**:2507.05125(BDD+知识图谱+Isaac Sim 自动验收)证明该学科成熟;2609.23048(离线 0.996 教师比→闭环 0/72,结构化 transport 类坍塌)证明「离线过≠闭环过」——**UAT 的影子干跑必须含 REB 闭环回放,不能只做单元契约**。
4. **「用户测试」在本赛的唯一合法用户是评测平台与其 API**:remote API 自部署(F276/F285/F294)意味着我们完全控制运行时——降级链、审计转储、健康台账都是自家工程;RoboShadow 的推理速度公平性之问(F290)与「uniform constraints」条款把延迟纪律也纳入验收。
5. **「评测基准」的正确落点是测量科学**:2505.08216 把可重复性升格为统计查询评测的一等属性——MTP L1 的轴分层影子基准必须配对差分+分层 bootstrap(L1.5),否则 +1~3pp 模块增益在 2.42pp 二项噪声里不可见(F284)。
6. **基准元分析是免费先验矿**:ProTracer/FailTime(失败起点定位)、HARP-Bench(主动人类四条件)、LIBERO/ManhattanBench 的失败分类学导入 MTP L3 归因先验 P(m 修复 s)——0 GPU·天,直接提高 E111 分诊矩阵的先验质量。
7. **「联邦学习」在本赛的真身是「数据孤岛整合」**:394 个 G1_* 数据集=天然 silo(F286/F293);联邦 VLA 已是 2026-09 活跃簇(2609.22973/Co-VLA/非IID 蒸馏),教训「联邦范围>聚合算法」;而「单队内任务族孤岛×无通信合并」生态位空着——I-82 FMM 用 LoRA per family+TCR 轨迹校准合并产出**单一合规模型**(单模型条款合规)。
8. **合并的守门是闭环不是离线**:2609.23048 的教训条款化——FMM 任何产物只承认 REB 闭环配对差分,结构化坍塌用 E111 阶段分解器定位;TCR(2611.25575)的「跨任务阶段+迭代中间态两时间尺度校准」正是为闭环保真设计——**低预算训练侧期权,≤2 GPU·天,默认可整体取消,零训练主线不动**。
9. **「用户测试」的第二落点是「干扰者测试」**:人为干扰轴=10% 权重(F287),τ_hold/τ_yield/C23 v_max 都校准在合成脚本上(R-STC-3);无真机真人语料(RGB-D+手部关键点→世界系,2609.18650 证明无机器人人类数据可转移、2609.04958 证明提取管线成熟)是唯一零真机校准迁移路径——I-81 UIC,2 人·天。
10. **Tripwire 占位与背书并存**:2611.27182 已把「免训练事件驱动中断×人为扰动」发表(STC 生态位收窄,R-STC-4);但 Tripwire 用距离快照+秒级紧凑 VLM,STC 的独占格是「预报层」——TTC 扫掠预报×临界段语义×conformal 校准×毫秒解析;**组合式定位:STC 的 ttc_conflict 可作 tripwire 类 harness 的条件供给**;hold/yield 仲裁的合规论证因该范式发表而增强(E82⑧ 素材)。
11. **三词共振 = 交付验证三链 UFC-H**:UAT 管「模型活着」(乘子)、UIC 管「校准不漂」(主押注 STC 的头号风险缓解)、FMM 管「数据不浪费」(P2 期权);三者都不动 R34 主栈一行代码——UAT 仅包裹(t35_step 外壳),UIC 纯离线,FMM 默认关。
12. **修剪即聚焦**:终端用户满意度/评测员社交工程/隐私联邦协议/联邦 RL 仿真训练/全量混训默认化/学习式评测代理替代官方评测——六条弃用;核心预算 0.2 GPU·天+2 人·天 押 E115/E116/E118,FMM 2 GPU·天 期权独立可取消。

## 3. 形式化定义

### 定义 43(I-80:验收测试台与交付护栏 UAT)

**契约矩阵**:K=obs 键集×action 键集×语义断言集 S;S 含:reset() 清零语义、obs_delta_indices 双职能(键决定发送哪些观测+值声明时间堆叠)、图像缩放、control_space joint/ee 互斥、数值范围与频率;mock server 按 K 逐键生成合法/非法样本(原料 F276/F285 逐字契约)。
**故障类集**:F={缺键,黑帧,键乱序,延迟尖刺(>p99 预算),进程崩溃(kill-9),OOM,动作被拒,重复 reset,连接中断,形状失配/NaN},每类注入 n≥20。
**健康态与分解**:H(e)∈{ok,degraded,failed};**E[J]=P(ok)·J_ok+P(degraded)·J_deg+P(failed)·0**,J_deg≥c·J_ok;UAT 目标 P(ok)+P(degraded 正确)≥0.99。
**降级链**:exception/黑帧/NaN→safe_action(Δ=0+夹爪保持,D-hold 复用);latency>p99→safe_action(保守弃用缓存动作);连续 3 次失败→安全停+审计转储(obs/异常栈/episode hash→REB 离线归因);全部写 HIL-T 台账(health_state_hist,contract_rejects,latency_p99,degrade_cnt)。
**canary 预算**:计分外通道(F294 明文允许),首轮 ≤8 任务×3 trial=24 次**冒烟**(服务活/键合法/动作可解析/延迟 p95<预算);均匀+高方差 family 优先;不调参(避免通道滥用争议);限速证据观测后重定。
**合规**:纯自身工程,零评测期自评、零跨 episode 状态;降级动作=hold 同源(与 STC D-hold 共享论证,E82⑪ 备案);剥除=t35_step 外壳移除,R34 逐位原样。

### 定义 44(I-81:真实人类干扰语料与校准迁移 UIC)

**原型集**:A={cross 横穿,flick 拂开,displace 挪移,hover 徘徊,snatch 抢夺未遂,dual 双手协同};命名参考 HARP-Bench 条件学(Interruption≈cross/flick/snatch,Co-presence≈hover,Cueing≈displace 前兆),不混用其数据。
**采集与提取**:≥6 参与者×6 原型×≥8 次;RGB-D 俯拍工作台(棋盘格外参);手部关键点→腕+食指尖世界系轨迹(2609.04958 类管线);置信门 p<0.6 丢弃。
**统计与检验**:速度 v、急动 jerk、变向率、犹豫(零速段)比例、路径长度;KS 检验 vs REB 合成脚本分布(H0:同分布)。
**四用途**:①REB 脚本库 v2=真实轨迹+速度重采样×{0.8,1.0,1.25};②τ_hold/τ_yield 以 UIC 分轴 split conformal 重校准(1−α=0.90),τ 取「合成∪UIC」保守并集;③C23 v_max←UIC P99(|v|)×0.8(评测期只读不变);④E112 配对重跑。
**C24 语料覆盖检查**:原型×速度分位对合成分布的覆盖表;未覆盖区→τ 保守化(取更小 τ);并入 E85 回归与 E116 闸门。
**合规**:纯离线数据准备,无真机,无评测期行为;单开关 `uic.cal_v`(校准版本化)。

### 定义 45(I-82:数据孤岛联邦合并 FMM)

**孤岛集**:S=HF collection 32 任务数据集;试点选架构敏感簇∩工具/双手族 2 任务(Hang the Cup/Plug Charger 级 sd≥7 先验,F284)。
**适配器**:θ_i=LoRA(M0;r=16;scope 按 2609.22973 教训选后段投影层)。
**合并**:θ*=TCR(2611.25575)式轨迹校准回归为主——校准输入=各 expert 闭环 rollout 跨任务阶段样本+迭代动作生成中间态,已合并块输入重算,两遍校准;TIES/DARE 修剪为辅;产物=单一模型 M*=M0⊕θ*(单模型条款合规,无运行时切换)。
**闭环配对门**(2609.23048 教训条款化):REB 同种子配对评估 vs {M0,θ_1,θ_2,joint-LoRA(2 任务混合)};通过门=A109;结构化坍塌检测=E111 阶段分解器(transport 类 0% 即坍塌签名)。
**预算硬顶**:≤2 GPU·天,超顶即停;独立账本;默认整体取消可回零训练主线。
**合规**:架构不限/自部署明文(F294);训练数据来源边界待 E82⑩ 裁定前不启用(备案:官方 HF 数据集为唯一定源)。

### 定义 19-R35 扩展(I-62 CIA 新检查项)

- **C24 语料覆盖检查**:UIC 原型×速度分位对合成脚本分布的覆盖表;未覆盖区→τ/v_max 保守化;误报率入 HIL-T 台账;并入 E85 回归与 E116 闸门。**C23 升级注记**:v_max 锚定源由合成改 UIC(评测期仍只读)。
- **性质**:C24=「校准语料必须覆盖真值分布支撑集」的必要条件;C21/C22/C23 维持。

## 4. 算法步骤

### 离线阶段(增量,接 R34 D36–D39)

```
D40 UAT 契约与故障注入台(0.1 GPU·天,E115):
    契约矩阵 K→mock server→10 类故障×n20 注入→检测/降级/恢复率
    →320-trial 影子干跑(含 REB 闭环)→canary 预算策略 v1→HIL-T 台账
D41 UIC 语料与校准迁移(2 人·天+0.1 GPU·天,E116):
    6×6×8 采集(RGB-D+关键点→世界系)→统计+KS→脚本库 v2
    →τ 重校准(保守并集)+C23 v_max 重锚定+C24 覆盖表→E112 配对重跑
D42 FMM 试播(特批 ≤2 GPU·天,E117):
    2 family LoRA(r16,后段 scope)→TCR 轨迹校准合并(TIES/DARE 辅)
    →REB 闭环配对 vs {M0,单适配,joint}→结构化坍塌检测(E111 分解器)
D43 基准元分析与先验导入(0 GPU·天,E118):
    FailTime/HARP/LIBERO/ManhattanBench/RoboCommons 失败分类学
    →MTP L3 先验 v2;重复性协议入 L1.5;九篇差异表→I-49
```

### 在线阶段(t35_reset + 每 chunk t35_step——唯一运行时改动=包裹层)

```
def t35_reset(env, cfg):
    ... (R34 全部原样:S3D→TIG→RSM 谓词→Φ→OCE/MOB→SMM→SGR→STC/AOK 清零) ...
    srv.uat.selfcheck()          # 契约断言+健康清零+episode hash 记账
    return srv

def t35_step(obs, srv):
    # ---- I-80:交付护栏(常开;正常路径仅检查+计时 <0.05ms)----
    if not srv.uat.contract_check(obs):        # 键集/形状/NaN/黑帧
        srv.health.mark('degraded', 'contract')
        return srv.fallback.safe_action()      # Δ=0+夹爪保持(D-hold 复用)
    try:
        with srv.latency_guard(p99_budget):    # 计时;超时→同降级路径
            chunk = t34_step(obs, srv)         # R34 全链原样:…/SMM/MFR/SGR/STC 时机闸/AOK 延链/…
        srv.health.mark('ok')
        return chunk
    except Exception as e:
        srv.health.mark('degraded', repr(e))
        srv.audit.dump(obs, e)                 # 现场保全→REB 离线归因(E111 原料)
        if srv.health.consecutive_failures >= 3:
            srv.fallback.safe_stop()           # 安全停+告警(E82⑪ 语义裁定前仅备案)
        return srv.fallback.safe_action()
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.uat(常开)、srv.health、srv.audit(R34 的 map/sgr/Phi/oce/mob/stc/aok 全保留)
# HIL-T 台账增列:health_state_hist, contract_rejects, latency_p99, degrade_cnt,
#   canary_results, uic_cal_version, fmm_model_id
# 线程安全:UAT 包裹层主线程同步;UIC 纯离线;FMM 训练不触在线路径
# 离线:E115/E116/E118 均本地;E117 特批独立账本
```

**叠加次序**:`reset: S3D→TIG→RSM→Φ→OCE/MOB→SMM→SGR→STC/AOK 清零→UAT 自检`;`step: contract_check→latency_guard[ S3D→…→R34 全链→执行 ]→health 记账→(异常→审计转储+safe_action)`。

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| UAT 契约检查 | <0.05ms/chunk | 键集/形状/NaN/黑帧;正常路径常开 |
| UAT 降级路径 | <1ms | safe_action=零增量+夹爪保持;审计转储异步 |
| UIC 提取/统计 | 纯离线 | 2 人·天+0.1 GPU·天;评测期零参与 |
| FMM 训练+合并 | ≤2 GPU·天(硬顶) | 特批期权;独立账本;默认可取消 |
| E115/E116/E118 | 0.2 GPU·天+2 人·天 | 核心轮预算 |
| 总延迟增量预算 | 正常路径 <0.1ms | HIL-T 验证 p95/超时率不升;剥除=R34 逐位原样 |

**实时性证书**:UAT 包裹层主线程同步、无新线程、无模型调用;降级动作是合法模型输出(单模型条款);UIC/FMM 纯离线;评测期零自评、零阈值更新、零跨 episode 状态(uic_cal_version/fmm_model_id 只读)。

## 6. 正确性论证(命题+论证+实测门)

- **命题 96(交付健康的期望分乘子)**:E[J]=P(ok)·J_ok+P(degraded)·J_deg+P(failed)·0,J_deg≥c·J_ok;若 UAT 的故障注入审计给出检测+正确降级率下界 p̂,则 P(failed)≤1−p̂,期望分相对损失 ≤(1−p̂)(1−c);canary 以 ≤24 次计分外冒烟在计分前暴露契约回归(检测概率随注入类覆盖单调升);影子干跑含 REB 闭环(2609.23048:离线通过≠闭环通过,故契约测试不充分,必须闭环)。**可证伪形式**:E115 检测率<95%,或降级动作自身引发新失败>0,或影子干跑出现未恢复崩溃 → 退「简化降级(仅 safe_action)」→「仅审计日志」。**实测门 E115。**
- **命题 97(校准迁移的覆盖恢复)**:若真人干扰分布 P_real 与合成 P_syn 在 (v,jerk) 上的 KS 距离显著,则以 P_syn 校准的 τ 在 P_real 上覆盖偏离 1−α 至多 O(δ+1/n);以 UIC 重校准(τ 取保守并集)后覆盖恢复带内,且对「评测员行为介于两分布之间」的混合分布保持保守方向(C22 覆盖带监控维持)。**可证伪形式**:E116 中 KS 不显著(分布实际相同→UIC 仅留作 C23 锚定),或配对重跑干扰轴劣化 → 退「仅 C23 重锚定」→「仅统计入册」。**实测门 E116。**
- **命题 98(合并产物的闭环守门)**:2609.23048 证明离线指标与闭环成功率可完全解离(0.996 教师比↔0/72);故 FMM 任何产物只承认 REB 同种子闭环配对差分,结构化坍塌由 E111 阶段分解器定位(transport 类 0%=签名);通过门=合并 ≥ M0+2pp 且 ≥ joint−1pp(试点族)。**可证伪形式**:E117 闭环<底座+2pp,或结构化坍塌,或预算超顶 → 退「仅最佳单 family 适配器」→弃训练侧。**实测门 E117。**
- **命题 93–95(R34 继承)+命题 79–95 全部维持**:STC/AOK/MTP 按 R34 闸门继续;R-STC-3 的主缓解升级为 UIC(E116)。

## 7. 实验设计(E115–E118 新增;E111–E114 与 E103–E106、E86–E102、E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E115 | **UAT 故障注入审计(0.1 GPU·天)** | 契约矩阵 K→mock server;10 类故障×n≥20;检测/降级/恢复率;320-trial 影子干跑(含 REB 闭环);canary 预算策略 v1;降级动作 REB 零额外失败验证 | 检测+正确降级 ≥95%(A107);影子干跑零未恢复崩溃;失败→简化降级→仅日志 |
| E116 | **UIC 采集与校准迁移(2 人·天+0.1 GPU·天)** | 6 参与者×6 原型×≥8 次;RGB-D+关键点→世界系;统计+KS;脚本库 v2(真实+重采样);E112 配对重跑;τ 漂移量化;C23 v_max 重锚定;C24 覆盖表 | KS p<0.05(A108);重校准后干扰轴不劣于合成校准且覆盖落 [88%,92%];失败→仅 C23 锚定→仅统计 |
| E117 | **FMM 试播(特批 ≤2 GPU·天,可整体取消)** | 2 架构敏感簇 family;LoRA r16 后段 scope;TCR 轨迹校准合并(TIES/DARE 辅);REB 同种子闭环配对 vs {M0,单适配,joint};坍塌检测(E111 分解器) | 合并 ≥ M0+2pp 且 ≥ joint−1pp(A109);无结构化坍塌;超顶即停;失败→仅最佳单适配器→弃训练侧 |
| E118 | **基准元分析与先验导入(0 GPU·天)** | FailTime/HARP-Bench/LIBERO/ManhattanBench/RoboCommons 失败分类学→MTP L3 先验 v2;重复性协议(2505.08216)入 L1.5;与 Tripwire/HARP/TCR/2609.22973/2609.23048/2507.05125/2505.08216/2609.18650/2612.12064 九篇差异表→I-49 | 识别 ≥3 个可导入先验;差异表完成;无 GPU |
| E82 扩展 | 规则册人工精读(追加) | 条款⑩训练数据来源边界(微调数据是否限官方数据集;外部预训练权重已由 8 家庭实践证成);⑪降级/停止动作的计分语义(safe_action=hold 同源论证;连续失败停止是否计失败);与①-⑨ 合并一次读完 | 输出 FMM 数据面与 UAT 停止语义 开/关判定;任何禁止表述→对应件退离线或关断 |
| 继承 | E111–E114(MTC-H)/E107–E110/E103–E106/E86–E102/E78–E85 | R33/R34 全部在飞实验 | 按原闸门;R35 不重复 |

> E115+E116+E118 合计 **0.2 GPU·天+2 人·天**;E117 特批 ≤2 GPU·天 独立账本、默认可整体取消;与 R27–R34 在飞实验共享基建(REB/mock/手部脚本/HIL-T/差分测试/E111 分解器);I-81 纯离线先行,I-80 常开纯自身工程,I-82 双门(E117+E82⑩)后开。

## 8. 风险登记簿 v35(增量,继承 R34)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-UAT-1 计分外通道限速未知** | canary 挤占/触发风控 | 首轮 ≤24 次冒烟;不调参;限速证据观测后重定预算 |
| **R-UAT-2 降级/停止语义未裁定** | safe_action/连续失败停止的计分归属争议 | E82⑪ 统一裁定;safe_action=hold 同源论证备案;裁定前默认降级不停止 |
| **R-UIC-1 真人语料≠评测员行为** | τ 错校准(R-STC-3 变体) | 语料作先验不作真值;τ 取合成∪UIC 保守并集;C22 覆盖带监控维持 |
| **R-UIC-2 提取误差(遮挡/快动)** | 速度统计偏差 | 置信门+低置信丢弃;P99 用稳健上分位 |
| **R-FMM-1 合并负迁移/闭环坍塌** | 烧算力+零增益 | 闭环配对门+结构化坍塌检测(E111 分解器);硬顶;退「仅最佳单适配器」→弃训练侧 |
| **R-FMM-2 预算失控** | 挤占主线 | ≤2 GPU·天 硬顶+独立账本+默认整体取消 |
| **R-STC-4 Tripwire 生态位重叠** | STC 新颖性收窄 | STC 重定位「预报层」(TTC×临界段×conformal×毫秒);组合式供给;E112 增 Tripwire 对照回放 |
| R-STC-1/2/3、R-AOK-1/2、R-MTP-1、R-SMM/MFR/SGR/ZOM/OCE/MOB/ZSE、R-RULE-1/2、R-HEAD-1(R32–R34 继承) | 继承不变 | 继承不变;R-STC-3 主缓解升级=UIC(E116);I-80/81/82 均整项可关断/剥除 |

**可观测前兆**:E115 检测率<95%;E116 KS 不显著或配对重跑劣化;E117 闭环<底座+2pp。**退路链**:UAT 退「简化降级」→「仅日志」(纯工程,无栈风险);UIC 退「仅 C23 锚定」→「仅统计」;FMM 退「仅最佳单适配器」→弃训练侧。所有新增不动 R34 主栈语义;UAT 包裹层可选剥除,剥除后逐位回 R34。

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-79**:R1–R34 明细继承;**I-80/I-81/I-82 本轮新增**;I-77/I-62/I-71/I-78/I-49 为升级/接线不重复计数。
- **计数**:活跃 **70**(P0 19 / P1 47 / P2 4);冻结 **2**(I-22/I-27);新增弃用 6 条(终端用户满意度研究、评测员社交工程/WoZ 意图探测、隐私多方联邦协议、联邦 RL 仿真训练、全量混采联合微调作为默认路径、学习式评测代理替代官方评测);列观察 3 条(RoboCommons 任务生成、Co-VLA 共识训练、Fleet Experience 2609.25736);待裁定 4 条(E82⑥/⑧/⑩/⑪)。
- **已知项当前状态**(一行):I-80 UAT=契约矩阵+10 类故障注入+降级链(safe_action=hold 复用 D-hold)+320-trial 影子干跑(含闭环)+canary ≤24 次冒烟,常开可剥除;I-81 UIC=6×6×8 真人干扰语料+脚本库 v2+τ 保守并集重校准+C23 v_max 重锚定+C24 覆盖表,纯离线;I-82 FMM=2 family LoRA(r16 后段)+TCR 轨迹校准合并+REB 闭环配对门,≤2 GPU·天 硬顶特批期权;I-77 MTP 增 L1.5 统计协议(配对差分+分层 bootstrap)与 L3 元分析先验导入;I-78 STC 差异表增 Tripwire(重定位预报层)+R-STC-4;I-79 AOK/I-74 SMM/I-75 MFR/I-76 SGR=R34 原样;I-71 ZSE/I-72 OCE/I-73 MOB=R32 原样;I-68 TIG/I-69 PWA/I-70 HIP=R31 原样;OPT=投影 QP(C17)+CAC 窗口预算+提交停时;I-66 VVS/I-65 SPG/I-60 ETS/I-62 CIA(C1–C24)=R34 状态;其余维持 R34 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-80 UAT 提交前验收测试台与交付护栏(P1,本轮新增,主押注)**
- **动机**:P-111(E[J]=P(H)×J̄ 乘子失管;F294 手册明文「stable online inference」义务+全自动无救场;F295 闭环坍塌解剖)。
- **差异**:相对 2507.05125(BDD 验收机构行为),UAT 对象是**模型服务×评测 API 的契约/故障/降级/闭环回放**;相对 2609.23048(组织侧案例解剖),UAT 是参赛方自建预防性验收台;相对 8 家庭(无证据),UAT 是唯一作用于期望分乘子的机制;降级 safe_action 与 STC hold 同源(D-hold 复用)。
- **可行性**:契约原料逐字现成(F276/F285);mock server+故障注入纯工程;REB 闭环回放基建现成。
- **资源**:E115 0.1 GPU·天;常开,正常路径 <0.05ms/chunk;零合规面。
- **步骤**:D40→E115→E82⑪ 备案→canary 预算策略入 I-49→与 E111 审计转储联调;剥除开关保证回退。
- **风险**:R-UAT-1/2;退路链:简化降级→仅日志。

**I-81 UIC 真实人类干扰语料与校准迁移(P1,本轮新增)**
- **动机**:P-112(校准语料合成性;F287 干扰轴 10% 权重;R-STC-3 是主押注 STC 的头号校准风险)。
- **差异**:相对 HARP-Bench(组织侧基准),UIC 是**参赛侧真人语料→内部校准迁移**;相对 2609.18650(游戏化大规模采集),UIC 小样本定向原型×校准用途;相对合成脚本(现状),UIC 提供真实速度/犹豫/变向统计;C24 保证覆盖。
- **可行性**:RGB-D+现成手部关键点管线(2609.04958 类);无真机;confocal/重校准复用 SGR 机制。
- **资源**:2 人·天+0.1 GPU·天;纯离线。
- **步骤**:D41→E116(KS→脚本库 v2→E112 配对重跑→τ 漂移入册)→C23/C24 更新→与 STC 联调。
- **风险**:R-UIC-1/2;退路链:仅 C23 锚定→仅统计。

**I-82 FMM 数据孤岛联邦合并(P2 特批期权,本轮新增)**
- **动机**:P-113(394 数据集孤岛未开采;F297 联邦 VLA 活跃簇+TCR 可行性;算力约束排除全量混训)。
- **差异**:相对 2609.22973/Co-VLA(多机器人站点联邦训练),FMM 是**单队内任务族孤岛×无通信合并**;相对朴素 LoRA 切换(多模型,违规),FMM 产物是单一合并模型(合规);相对 TCR 原文(通用方法),FMM 加预算硬顶+闭环配对门+坍塌检测。
- **可行性**:LoRA/合并工具链标准;E111 分解器复用作坍塌检测;试点仅 2 family。
- **资源**:≤2 GPU·天 硬顶(特批,独立账本,默认可整体取消)。
- **步骤**:D42→E117→E82⑩ 裁定→仅当双门通过且 A109 达成才保留。
- **风险**:R-FMM-1/2;退路链:仅最佳单适配器→弃训练侧(零训练主线不动)。

### 9.3 升级/修剪(不占新项)

- **I-77 MTP**:增 L1.5 统计协议(配对差分+分层 bootstrap+重复性协议 2505.08216 背书)+L3 元分析先验导入(FailTime/HARP/LIBERO/ManhattanBench;E118);不重复计数。
- **I-78 STC**:差异表增 Tripwire(2611.27182)与组合式定位(条件供给);R-STC-4 登记;τ 校准源升级待 E116;合规素材增补(E82⑧);不重复计数。
- **I-62 CIA**:C1–C23(R30–R34)+**C24**(语料覆盖检查);C23 v_max 锚定源改 UIC(评测期只读);并入 E85 回归;不重复计数。
- **I-71 REB**:脚本库 v2(真实轨迹+速度重采样);E112 配对重跑;不重复计数。
- **I-60 ETS**:health 事件记 HIL-T 台账不占事件源;不重复计数。
- **I-49 报告**:增「UFC 三链+九篇差异表+语料覆盖表+canary 预算策略」节;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用 6 条**:终端用户满意度研究(赛事无此维度)、评测员社交工程与 WoZ 意图探测(合规风险+R31 意图建模已弃)、隐私多方联邦协议(单方部署无隐私面)、联邦 RL 仿真训练(算力+纯 sim RL 已弃)、全量混采联合微调作为默认路径(算力失配,FMM 期权替代)、学习式评测代理替代官方评测(RoboCommons 类任务生成列观察);**维持弃用**:R26–R34 全部(字面 IMU/外置传感、VQA 当主策略、chunk 级 critic 主裁判、>7B 验证器、堆 trial、teaser 校准、LLM 规划器、四足运动控制、恒定 N、纯 sim 端到端 RL、评测期 agent 式测试时优化、端到端 WBC/loco-manip RL、力矩级全身 MPC、意图替换动作头、心理理论式人类建模、每帧接地/>3B 接地模型、TTA 梯度类、跨 episode 在线更新、记忆增强跨 episode、meta-learned 预训练、每 chunk 重训、高频在线 MPC、多 IMU 校准、AnyWM 式预训 WM 外挂【列观察】、全量物理数字孪生评测、像素级生成式视频仿真评测、跨 episode 长期记忆、LLM/场景图规划器、每帧全场景图、学习式失败探针作主裁判、在线 conformal 阈值更新、硬件级机构重构、灵巧手 in-hand 族、模块化/蛇形/线驱机构、学习式感知侧补全主通道【RayWrist 类】、视频级时空 WM 推演、PRM/进度模型评测期在线裁判、场景重排清路等)。

## 10. 本轮结论

**一句话押注**:R31 WIO-H、R32 ZOM-H、R33 REM-H、R34 MTC-H 全保留,R35 叠加 **UFC-H 交付验证三链(UAT×UIC×FMM)**;本轮最值得押注的新增点是 **I-80 UAT 提交前验收测试台与交付护栏(P1,常开可剥除)**——它是唯一作用于「期望分乘子」的创新点:E[J]=P(交付健康)×J̄,手册明文把 stable online inference 写成参赛者义务且评测全自动无救场(F294),而 8 家庭在交付护栏一格全部无证据;机器人验收测试方法论(2507.05125)与 VLA 闭环坍塌解剖(2609.23048)提供双重外部背书,降级安全动作与主押注 I-78 STC 共享 D-hold 不动点,边际成本 0.1 GPU·天。配套 **I-81 UIC(P1,2 人·天)** 用真人干扰语料修复 STC 头号风险 R-STC-3(HARP-Bench 四条件作分类学、2609.18650/2609.04958 作管线背书),**I-82 FMM(P2 特批 ≤2 GPU·天)** 把 394 数据孤岛的 TCR 联邦合并作为唯一训练侧期权(2609.22973 范围>聚合;闭环配对门防 2609.23048 式坍塌)。Tripwire(2611.27182)的发表使 STC 重定位为可组合的预报层(R-STC-4);本轮核心预算 0.2 GPU·天+2 人·天 押 E115(故障注入审计)+E116(语料校准迁移)+E118(基准元分析),FMM 期权默认可整体取消。
<!-- ARTIFACT:END -->
