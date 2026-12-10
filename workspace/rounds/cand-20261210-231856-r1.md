# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL33 参赛创新研究(灵感循环 R33 · 虚拟仿真 / 语义地图 / 成功率)· session v3 · 第 33 轮

**本轮随机灵感词**:虚拟仿真、语义地图、成功率
**上一轮基础**:UB-V3-RL32(灵感词:零样本泛化/在线学习/四足机器人,产出 ZOM-H 时间尺度自适应层级:I-71 ZSE/I-72 OCE/I-73 MOB)。事实库 F1–F272、痛点 P-1~P-104、清单 I-1~I-73(活跃 61:P0 19/P1 39/P2 3,冻结 2)、假设 A1–A100、协议 E0–E106、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics)三源互证。本轮复核(2026-12-10)八条:①官网首页经 r.jina.ai 可读,8 条 teaser 与 R32 逐位一致(MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit 25.9/34.4、DM 23.5/31.7、PI 22.8/30.6、GigaBrain 22.6/29.5、gr00t 20.5/28.1)(F273);②leaderboard_data.json 直连返回 SPA HTML 外壳,经 r.jina.ai 取得真 JSON:Published-Time 头 2026-10-08、`generated_from: gen_leaderboard.py`、models=8 全部 is_multitask=true、**specialist 数组为空**,合成性六项证据维持,并完成首轮逐任务成功率解剖(F274);③GitHub repo 仅 2 个 commit(2026-07-10 初版/2026-08-21 v2「observation-based frame-skipping stacking」),无新提交;README 硬契约逐字不变,确认 `obs_delta_indices` 允许按键的过去帧堆叠(偏移≤0)(F276);④英文手册节选可读:单模型/32 任务/架构不限/自部署/Generalist 唯一计分/tie-break 逐字一致;**新句式:每任务「evaluated across 10 different generalization scenarios」;且「单任务测试通道(不计分)」明文存在——ZSE 真机预检的合法通道**(F277);⑤HF collection 32 项(lastUpdated 2026-09-11)、作者总数据集 409(R32 记 408,波动在非 G1 的 15 个数据集),G1_* 394(F278);⑥challenges.html 32000 episodes/169 小时维持;⑦runs.html 前端仍仅一处 `fetch("leaderboard_data.json")`,同源换皮维持(F275);⑧任务 wiki 仍登录墙。

**本轮新增判断(核心)**:R32 建立时间尺度链 ZOM-H(评测前→episode 内→chunk 级);本轮三个灵感词拼出**第三条正交轴——场景证据链:地图(SMM)→预演(MFR)→校准成功率(SGR)=REM-H**,四个洞察:

1. **语义地图的正确落点不是「更强的 3D 重建」,是「episode 内的场景持久记忆」**。5 泛化轴中干扰物/背景/人为干扰三轴全是「场景级」变化,而感知-决策全栈(头部 8 家庭与现有栈)的证据全部是 chunk 级独立快照——遮挡即失忆、人手一晃就丢目标。GraphGit(2612.13192)点名病理:「很多操作任务依赖机器人已经看不见的东西……VLA 只看眼前,视野不再讲完整故事时就失败」;Ledger(2609.34554)给出架构判词:「长期物体记忆(持久空间状态、容纳关系、事件史)应放在策略**之外**、成为显式可读的记录」。SMM 据此落位:**episode 级(非跨 episode)、零训练、侧通道(只喂 Π_M/ETS/MFR/SGR,不改策略输入)**——与 Ledger/GraphGit 的「记忆系统/记忆增强策略」生态位切干净;obs_delta_indices(F276)为轻跟踪提供合法多帧输入。
2. **虚拟仿真的正确落点不是「造数字孪生」,是「仿真放到解析层+回放层」**。全量物理仿真(场景资产/网格缺口/工程量)与像素级视频世界模型(算力;AnyWM 生态位被占)都在预算与合规外;虚拟仿真仅有的两个合法出口:①「在语义地图上跑一台解析预演机」(FK+夹持事件+碰撞代理+遮挡预测,零训练 <5ms/候选);②「把 32000 episodes demo 变成回放评测床 REB」(真实演示回放+E101 扰动注入=经验仿真,兼作 SGR 校准床)。Aegis-VLA(2611.33993)背书「预测准≠该修正,必须配可靠性闸门」,但其用训练 WM 面向动态目标——静态桌面+解析预演+侧通道的组合空着(F281)。
3. **成功率的正确落点不是「预测得更准」,是「校准+闸门化」**。本轮榜单解剖给出三组硬数字(F274):①320 次总评测在 p=0.25 处二项噪声 sd≈2.42pp,而 7 个相邻名次差中 6 个小于它——榜单区分度淹没在评测噪声里;②每任务 10 次 sd≈13.7pp,每轴只有 2 次→轴级测量是三元噪声{0,50,100}%;③步骤分与成功率相关系数≈1.0(pooled 0.998)——步骤分不是独立信号,是同一伯努利变量的仿射像。结论:**任何无校准的阈值(失败检测/早退/候选闸)都必然在噪声中错触发**;唯一出路是评测前在 REB 上做分轴 conformal 校准(SGR),把「成功率」从裸分数变成带覆盖保证的决策变量。VLA-Tug(2611.08425)证明「timely, calibrated」是失败监测的公认要件,OCS(2612.10763)提供 conformal shielding 方法锚(其在线更新评测期禁用,退化为离线固化)(F280)。
4. **三词共振 = REM-H(场景证据链)**:SMM 把「看不见的场景状态」持久化,MFR 把它变成「推演得到的候选证据」,SGR 把它变成「校准过的成功率闸门」;与 R30 VER-H(看得见的验证)、R32 ZOM-H(时间尺度)正交:REM-H 管「看不见的场景状态如何变成可校准的决策证据」。数据流:SMM 节点/事件喂 MFR 预演与 ETS;MFR 的 φ 特征(有界权重)进 I-56 打分单出口、执行后地图差异喂 SGR 失败闸;SGR 的 τ 由 ZSE 的 Φ 分轴校准。主押注维持 I-60 ETS;新增 **I-74 SMM(P1)、I-75 MFR(P1)、I-76 SGR(P1)**。

**重大更新(R33 外部核查,检索日期 2026-12-10,来源见产物区 F273–F282)**:
①官网/榜单/GitHub/HF 四源零变化,除 408→409 的非 G1 口径波动(F273/F274/F276/F278)。
②手册新句式「10 different generalization scenarios」与「单任务测试通道(不计分)」明文——后者使 ZSE 剖面可在提交前用真机单任务通道做有限验证(F277)。
③**场景记忆族八篇(2026-09~12):GraphGit(版本化场景图+可检查世界模型)、Ledger(记忆应放策略外的架构判词)、ESM-VLA(事件联结空间记忆,仿真)、LATCH-VLA、OSMa-Bench++(该方向已基准化)、JointGV、FM-3D 场景图、When the Past Shapes Action**——生态位已有人,但全部是系统级/训练级;「episode 级+零训练+侧通道」组合空着(F279)。
④**失败检测/校准族七篇(2026-10~12 爆发):WATCHDOG(物体中心图+自监督失败分)、Backtrack(冻结 VLA+失败预测头+暂停回退)、VLA-Tug(校准隐层探针)、TRACE、P²、CMP(流匹配策略认知不确定性,免再训)、OCS(在线 conformal shielding)**——「运行时失败监测+校准」是 2026 末的主流焦虑,但全部要么训练 probe、要么在线更新;「零训练+离线分轴 conformal+三闸门」组合空着(F280)。
⑤**世界模型×VLA 族:Aegis-VLA(轨迹 WM+可靠性闸门修正,动态目标)、RoboAct-WorldVLA、Skill-Conditioned World Tokens、WB-RSI、AWAM-0、Ψ0.1、AnyWM(R32 维持)**——WM 外挂生态位拥挤;解析级预演无占据(F281)。
⑥榜单家族 arXiv 锚定:MolmoAct 2508.07917/DreamZero 2602.15922(「世界动作模型是零样本策略」)/GigaBrain-0 2510.19430/WALL-OSS 2605.30877/DM0 2602.14974/π0.5 2504.16054;Spirit 未检索到 arXiv 条目(F282)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R32;本轮记 **R33**。

## 0. 本轮方法

1. **增量核实**:官网首页(r.jina.ai)+leaderboard_data.json(直连 SPA 外壳→jina 取真 JSON 全量解析)+GitHub API(repo/commits)+README raw 逐字 grep+英文手册(节选)+HF(collection/总数)+challenges.html+runs.html(X-Return-Format);arXiv 五路检索(语义地图×操作/场景图×操作/物体恒存性/空间记忆;世界模型×VLA;conformal×操作;失败检测×操作;回放×演示),摘要精读 11 篇(GraphGit/Ledger/ESM-VLA/WATCHDOG/Backtrack/VLA-Tug/TRACE/P²/CMP/OCS/Aegis);榜单逐任务解剖(top1 逐任务 SR 分布/相邻名次差×二项噪声/SR-步骤分-时长相关)。全部带来源与检索日期(F273–F282)。
2. **四镜头挖掘(IM-4)**:痛点(P-105 场景失忆/P-106 验证只能看不能推/P-107 成功率是裸分数且噪声主导)×免费资产(32000 episodes demo (action,obs) 对=REB 底座;TIG grounder 存量=SMM 稀疏重检测;G1 URDF+双坐标系 ee_pose=MFR 的 FK 原料;ZSE Φ=SGR 分轴校准先验;单任务测试通道=真机预检,F277)×接口(reset() 清零=SMM episode 生命周期护栏;obs_delta_indices 过去帧堆叠=跟踪的合法多帧输入;action/obs 键集=预演状态全部可算;全部自部署)×证据(Ledger 架构判词;GraphGit 病理点名;Aegis 可靠性闸门;WATCHDOG 物体图失败分;VLA-Tug 校准要件;F274 噪声解剖)。四镜头全过:I-74/I-75/I-76;只过一两道被弃:跨 episode 记忆、全量数字孪生、像素级视频仿真、LLM 场景图规划器、学习式探针主裁判、在线 conformal 更新。
3. **词汇交叉**:
   - **虚拟仿真**:保留 I-75 MFR(解析预演)+I-71 升级 REB(回放评测床)。弃用:全量物理数字孪生、像素级生成式视频仿真、sim-to-real 域随机化训练管线、生成式场景合成。理由:资产缺口+算力+R26 纯 sim 弃用维持;F281(Aegis 生态位)。
   - **语义地图**:保留 I-74 SMM(episode 级侧通道场景记忆)。弃用:跨 episode 长期记忆/记忆增强策略(Ledger/GraphGit 生态位)、LLM/场景图规划器、每帧全场景图/稠密 3D 建图。理由:F279、F266(reset 语义)。
   - **成功率**:保留 I-76 SGR(离线分轴 conformal+三闸门)。弃用:裸阈值、在线阈值更新(OCS 式)、学习式探针作主裁判、把步骤分当独立目标(corr≈1.0)。理由:F274/F280。
   - **三词共振**:REM-H=地图→预演→校准成功率;全部推理时/零训练/侧通道/单开关;主押注维持 I-60 ETS,新品 P1×3。
4. **深化**:新增 I-74/I-75/I-76(见产物区 9.2);I-60 ETS 事件源+2(map_divergence/novel_scene);I-62 CIA 增 C21(地图一致性)/C22(校准覆盖带);I-65 SPG 与 I-56 打分增 MFR 特征项(w_mfr 有界,单出口);I-66 VVS 与 MFR 分工(预演吸收「可达/碰撞/遮挡」类问题,VVS 配额让给「状态语义」类);I-71 ZSE 增 REB 与单任务测试通道桥;I-49 增「场景证据链矩阵+十一篇差异表」。活跃 61→**64**(P0 19/P1 42/P2 3;冻结 2)。
5. **修剪**:维持 R26–R32 全部弃用;新增弃用 7 条:全量物理数字孪生评测、像素级生成式视频仿真评测、跨 episode 长期场景记忆/记忆增强策略、LLM/场景图规划器(明示)、每帧全场景图/稠密 3D 建图、学习式失败探针作主裁判(列对比,Backtrack/VLA-Tug/TRACE/P² 路线记录)、在线 conformal 阈值更新(退化为离线固化);冻结 I-22/I-27 维持;「步骤分早退闸」列**待裁定**(E82 条款⑥核实步骤分语义前只记录不执行)。

## 1. 榜单复核(R33:teaser 零变化,成功率解剖补刀)

8 条 teaser 与 R32 逐位一致;specialist 数组为空——榜单上没有单任务投稿,通才赛道是唯一战场。**本轮新解剖(F274)**:①top1(MolmoAct2)逐任务 SR 21.29–37.32%,中位 28.85%,sd 仅 4.03pp——「最易任务也不到 40%」的窄带结构,证明瓶颈是全局性而非个别任务;②垫底 5 任务:Disconnect Ethernet 21.29/Pick Out Battery 23.46/Unlock 23.52/Place Photo Frames 24.33/Organize Pencil Case 24.95(与 R30 F257「插入/工具类垫底」锚点部分一致;细长/柔性物体是真实硬点);③320 次总评测二项 sd≈2.42pp,7 个相邻名次差中 6 个(1.2/0.6/2.0/0.7/0.2/2.1)小于它——榜单区分度淹没在噪声里(叠加 F264 合成证据,双重不可校准);④corr(SR,step)≈1.0 而 corr(SR,dur)≈0.1——步骤分是成功率的仿射像,不构成独立优化目标;⑤每任务 10 次 sd≈13.7pp、每轴 2 次→轴级测量三元噪声——任何「评测中学习/自适应阈值」在信号论上就是噪声堆 trial(R28 弃用的定量版)。五大瓶颈(通才协议腰斩/全身缺口/开环/接触精度/评测信号缺位)+R30–R32 补刀维持;R33 再补一刀:**8 家庭同样无场景持久层与校准闸门——在干扰物/人为干扰轴上,遮挡即失忆;在 2.4pp 噪声的评测里,无校准的任何在线决策都是掷硬币**(F274/F279/F280)。

## 2. 新增痛点(P-105~P-107,接 R32 的 P-1~P-104)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-105 场景失忆:证据全是 chunk 级,泛化轴却是场景级** | F266(obs 仅当帧+可堆叠过去帧)、F279(GraphGit「视野不再讲完整故事时就失败」;Ledger「无显式记录则 trailing oracle」)、F277(干扰物/人为干扰轴) | 目标被手/干扰物短暂遮挡、人手挪动物品、物体滚出视野——全栈无任何持久状态可回;5 轴中三轴(干扰物/背景/人为干扰)恰是场景级变化。需要:①episode 级节点化场景状态(目标/干扰物/手/放置区);②遮挡记忆+置信衰减;③只进侧通道不改策略输入。 |
| **P-106 验证只能「看」不能「推」:候选选择无前向证据,episode 级失败检测缺位** | F281(Aegis-VLA:预测准≠该修正,需可靠性闸门;但其为训练 WM+动态目标)、F280(WATCHDOG/Backtrack/VLA-Tug:失败检测是公认缺口但依赖训练)、F268(demo (action,obs) 对+双坐标系 EE=FK 原料) | I-56 N 候选打分是「打分器直觉」,VVS 是「看」式验证;没有一台「推」式预演机回答:这个候选推下去,可达吗?碰干扰物吗?夹得住吗?遮挡怎么处理?执行后场景差异也无人检测——失败只能等超时。 |
| **P-107 成功率是裸分数且评测信号噪声主导:无校准的阈值必错触发** | F274(sd≈2.42pp vs 6/7 名次差;每任务 10 次 sd≈13.7pp;每轴 2 次三元噪声;corr(SR,step)≈1.0)、F280(VLA-Tug「timely, calibrated」;OCS conformal shielding)、R28(堆 trial 弃用) | 失败检测/早退/候选闸的每个阈值都该有覆盖保证而非拍脑袋;评测期禁在线更新→校准只能评测前在 REB 上分轴完成;步骤分与成功率同一信号,不构成第二目标。 |

## 3. 灵感词交叉(保留/弃用与理由)

- **虚拟仿真**:保留 I-75 MFR(地图级解析预演:FK+夹持事件+碰撞代理+遮挡预测,零训练 <5ms)+I-71 升级 REB(demo 回放+扰动注入=经验仿真,SGR 校准床)。弃用全量数字孪生、像素级视频仿真、sim-to-real 训练管线、生成式场景合成。理由:资产缺口+算力+R26 纯 sim 弃用维持;F281(Aegis 生态位)。
- **语义地图**:保留 I-74 SMM(episode 级、零训练、侧通道;节点=目标/干扰物/手/放置区;遮挡记忆+置信衰减;稀疏重检测复用 TIG grounder)。弃用跨 episode 长期记忆/记忆增强策略、LLM 场景图规划器、每帧全场景图/稠密 3D 建图。理由:F279(Ledger 判词+GraphGit 生态位)、F266(reset 语义)。
- **成功率**:保留 I-76 SGR(REB 分轴 conformal 校准→τ_lo/τ_hi/τ_fail 离线固化;候选降权闸(有界)/失败闸(map_divergence+P̂ 连续 k chunk→重逼近)/早退闸(待裁定))。弃用裸阈值、在线阈值更新、学习式探针主裁判、步骤分独立目标。理由:F274/F280。
- **三词共振**:REM-H 场景证据链(地图→预演→校准成功率);与 VER-H(看得见的)/ZOM-H(时间尺度)正交;单开关×3,主押注维持 I-60 ETS。

## 4. 新增假设(A101–A103,接 R32 的 A1–A100)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A101** | I-74 SMM:REB 五轴变体上(重点干扰物/背景/人手),带地图侧通道使目标丢失率相对降 ≥30%;地图更新每 chunk 轻跟踪 <2ms+稀疏重检测摊销 <1.5ms;零训练;<1B 外部模型预算;关断=逐位一致 | 中(Ledger/GraphGit 背书方向;但 demo 帧检测质量与真机泛化检测的差距未测) | E107 | 退「仅目标物节点」→退「仅夹持事件前后重检测」→关断 |
| **A102** | I-75 MFR:注入注定失败候选(可达外/碰撞/夹空)时预演识别一致率 ≥70%;φ 特征并入打分使 REB 成功率 +≥1.5pp;单候选 <5ms;执行后地图差异给出 ≥2 chunk 的失败提前量;检索距离与轴级 OOD 相关 | 中(解析方法成熟+Aegis 闸门背书;但解析事件保守过估假设未测) | E108 | 退「仅可达+碰撞」→退「仅事件上报不剪枝」→关断 |
| **A103** | I-76 SGR:REB 分轴 conformal 校准后经验覆盖率落 [88%,92%](目标 90%);闸门启用使失败 trial 浪费步数降 ≥25% 且成功率不降;误警报 <1/episode;早退闸待 E82⑥ 后定 | 中(conformal 理论成熟+VLA-Tug 校准背书;但 REB 分布≠真机评测分布) | E109 | 退「仅失败闸」→退「仅监控上报不动作」→关断 |

> 继承:A1–A100 按 R32 闸门继续;R33 只叠加 A101–A103。

## 5. 下轮计划(E107–E110 新增;E103–E106 与更早实验继续在飞;全部本地/离线/合成,不占真机)

1. **E107 场景记忆层审计(0.3 GPU·天)**:demo 帧检测+轻跟踪管线(<1B,复用 TIG grounder 稀疏重检测);SMM 构建与 C21 一致性监控;五轴变体(REB)目标丢失率;遮挡事件记忆回放;延迟测量;关断差分。
2. **E108 预演层审计(0.2 GPU·天)**:解析前向(FK+夹持事件+碰撞代理+遮挡预测);注入失败候选(可达外/碰撞/夹空/遮挡)识别一致率;φ 特征并入 I-56 打分(w_mfr 有界)的 REB 增益;执行后地图差异→失败提前量;检索距离-OOD 相关;关断差分。
3. **E109 校准层审计(0.2 GPU·天)**:REB(demo 回放+E101 扰动注入)上分轴 split conformal;覆盖带验证;三闸门策略回放(候选降权/失败重逼近/早退记录);误警报率;浪费步数统计;E82 条款⑥(步骤分语义)核实清单。
4. **E110 场景证据链矩阵(0 GPU·天)**:8 teaser 家庭×{场景持久/地图预演/校准闸门}空白矩阵;与 GraphGit/Ledger/ESM-VLA/WATCHDOG/Backtrack/VLA-Tug/TRACE/P²/CMP/OCS/Aegis 十一篇差异表;进 I-49。
5. **E82 扩展**:规则册精读追加「⑥步骤分(step score)的精确定义(是否只计成功 trial/是否计入失败 trial 的步数/早退如何记)——SGR 早退闸唯一放行口;⑦单任务测试通道的使用边界(次数限额/是否可用自有模型)——ZSE 真机预检桥」。
6. **继承**:E103–E106(ZSE/OCE/MOB/ZOM 矩阵)与 E86–E102、E78–E85 继续,按原闸门。
7. **资源**:E107–E110 合计 **0.7 GPU·天**;SMM/MFR/SGR 全部纯推理侧通道(跟踪/解析/查表,毫秒级);三件默认关断,E107/E108/E109+E82 双门后开。

## 6. 本轮最大风险

**一句话**:①SMM 的检测/跟踪在真机泛化轴(未见物品外观/背景)上漂移,地图污染反而放大错误(置信门+节点老化+仅目标物节点退路);②MFR 解析事件过粗(滑移/形变不可推),保守过估假设不成立,剪枝误杀可成功候选(仅事件上报退路);③REB 分布与真实评测分布失配,conformal 覆盖在真机上不成立(覆盖带监控 C22+τ 保守化+仅失败闸退路);④步骤分语义若把失败 trial 也计步,早退才有意义;若语义相反则早退闸作废(E82⑥ 裁定);⑤「episode 内地图状态」若被裁定为测试时优化,与 OCE 同款风险,合规性同命运(E82④ 统一裁定)。**可观测前兆**:E107 目标丢失率不降;E108 识别一致率 <70% 或剪枝误杀 >5%;E109 覆盖越带或误警报 >1/episode。**退路链**:SMM 退「仅目标物节点」→「仅事件重检测」→关断;MFR 退「仅可达+碰撞」→「仅上报」→关断;SGR 退「仅失败闸」→「仅监控」→关断。所有新增单开关,主栈回 R32 原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F272 继承 R1–R32;本轮新增 **F273–F282(检索日期 2026-12-10)**:
  - **F273 官网首页复核**:https://unibot.unitree.com/(经 r.jina.ai)——8 条 teaser 与 R32 逐位一致(MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit 25.9/34.4、DM 23.5/31.7、PI 22.8/30.6、GigaBrain 22.6/29.5、gr00t 20.5/28.1);Coming Soon/愿景/联系区块维持。
  - **F274 leaderboard_data.json 全量解析+成功率解剖**(经 r.jina.ai;HTTP 头 Published-Time: Thu, 08 Oct 2026 15:35:03 GMT;直连返回 SPA HTML 外壳):`generated_from: gen_leaderboard.py`;keys=[generated_from, tasks(32), models(8), generalist(8), **specialist(0,榜单无单任务投稿)**];每模型 task_metrics={success_rate, avg_duration_sec, step_score}。**解剖结果(合成数据结构内有效)**:①top1(MolmoAct2)逐任务 SR 21.29–37.32%,中位 28.85%,sd 4.03pp;垫底 5:Disconnect Ethernet 21.29/Pick Out Battery 23.46/Unlock 23.52/Place Photo Frames 24.33/Organize Pencil Case 24.95;最强 5:Color Arrangement 37.32/Organize Tools 37.20/Pack the Doll 37.01/Paper Cup Stacking 35.28/Remove Pinned Note 33.75;②二项噪声:总体 320 trials 在 p=0.25 处 sd≈2.42pp,7 个相邻名次差(1.2/0.6/2.0/2.4/0.7/0.2/2.1)中 **6 个小于它**;每任务 10 trials sd≈13.69pp;每轴 2 trials→轴级 SR∈{0,50,100}% 三元噪声;③corr(SR,step)=1.000(逐模型)/0.998(8×32 pooled),corr(SR,dur)=0.10,corr(step,dur)=0.10——**步骤分≈成功率的仿射像,时长与两者近零相关**(合成性第七项旁证);六项合成证据(F264)维持。
  - **F275 runs.html 复核**(X-Return-Format: html,经 r.jina.ai):前端仍仅一处 `fetch("leaderboard_data.json")`,无独立数据端点;运行行数由前端渲染(与 R32 F265 的 256/256 口径一致),同源换皮维持。
  - **F276 GitHub 与 README 硬契约复核**:https://api.github.com/repos/unitreerobotics/unibot_submission + https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md——repo 仅 2 commits(2026-07-10 first commit;2026-08-21 "version 2, support observation-based frame-skipping stacking"),无新提交;README 逐字不变:reset() "Clear per-episode state. Called once at the start of each episode.";action 三键(left_gripper[1]/right_gripper[1]/pivot[7] "Lower-body / pivot target");joint/ee 互斥单选;obs:4 相机+language+lower_body[15]+双臂 ee_pose_gripper_base[6];**obs_delta_indices:每键过去帧堆叠合法(偏移≤0,如 [-10,-5,-2,0],缺帧填首帧)——SMM 轻跟踪的多帧输入有合法通道**;无 IMU/里程计/力矩通道维持。
  - **F277 英文手册复核**(https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh,经 r.jina.ai,节选):单模型全 32 任务、混用禁止、架构不限、自部署("platform only makes remote API calls and does not provide computing resources")、Generalist 唯一计分("results from single-model + partial-task submissions will not be ranked")、tie-break(总平均成功率→步骤分→早提交)逐字一致;**新句式:每任务「evaluated across 10 different generalization scenarios」(R32 的「5 轴×2」读法为其分解假设,轴枚举仍在登录墙 wiki https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg);「Single-Task Testing Channel」明文:可单任务隔离测试、不计分——ZSE 真机预检的合法通道,使用边界列 E82⑦**。
  - **F278 HF 复核**:collection https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset 32 项(lastUpdated 2026-09-11);作者全量数据集 **409**(R32 记 408;波动在非 G1 的 15 个:Z1/R1/RoboCup/pingpong/sim_isaaclab 系列),G1_* 394;challenges.html 32000 episodes/169 小时维持。
  - **F279 语义地图/场景记忆族(2026-09~12,系统级/训练级为主)**:①**GraphGit https://arxiv.org/abs/2612.13192(2026-12-08)**——「Many manipulation tasks depend on things the robot can no longer see…VLA policies act on what is currently in view and fail once the view no longer tells the whole story」;版本化场景图(每次变更为 typed commit+致因者归因)+世界模型读图「checkable world modeling」——**场景图记忆×WM 验证的系统级生态位被占;REM-H 差分:episode 级、零训练、侧通道、轴驱动**;②**Ledger https://arxiv.org/abs/2609.34554(2026-09-28)**——架构判词:「short-term perceptual memory belongs inside the policy, while **long-term object memory (persistent spatial state, containment, event history) belongs outside as an explicit, readable record**」——SMM「地图放策略外」的直接背书;其定位跨 episode 长期记忆与基准,REM-H 收窄到 episode 级;③ESM-VLA https://arxiv.org/abs/2612.08651(2026-12-05)——事件联结空间记忆(物体轨迹的「空间版本」+查询解析+几何编译),仿真内;④LATCH-VLA 2612.01416(历史事件绑定闭环动作);⑤OSMa-Bench++ 2605.26831(语义地图×操作的开放式基准——该方向已基准化);⑥JointGV 2611.22543(并行图动力学修正视觉世界模型);⑦Foundation-Model-Driven 3D Scene Graphs 2610.23622(移动操作);⑧When the Past Shapes Action 2610.41688(具身记忆塑造行动的分析)。
  - **F280 失败检测/校准族(2026-10~12 爆发,训练 probe 或在线更新为主)**:①**Robot-WATCHDOG https://arxiv.org/abs/2610.13403(2026-10-09)**——物体中心时空图+自监督(仅名义演示)失败分(Trajectory Projection and Correlation)——「物体图→失败检测」路线背书;需自监督训练,REM-H 的地图差异+conformal 零训练差分;②**Backtrack https://arxiv.org/abs/2610.32941(2026-10-23)**——「lightweight failure detection and recovery for frozen VLAs that needs none of these(recovery demos/retraining/separate model)」:小失败预测头(仅用冻结策略 outcome-labeled rollouts 训练)读策略内部表征,超阈→控制器暂停回退——**「冻结 VLA+外挂失败头+阈值+暂停」架构族背书;其头需训练,SGR 用解析特征+conformal 免训练**;③**VLA-Tug https://arxiv.org/abs/2611.08425(2026-11-05)**——「runtime monitor that is **timely, calibrated**, and informative」:校准隐层探针——「校准」是失败监测公认要件(F274 噪声解剖的文献印证);④TRACE 2612.06941(2026-12-04,chunk 内 action-to-action 注意力失败检测,训练);⑤Progress Probes P² 2610.31613(轻量运行时进度监测,免外部 VLM,训练);⑥**CMP https://arxiv.org/abs/2611.26855(2026-11-19)**——流匹配策略的认知不确定性,推理时可得、免再训——SGR 特征 x 的「策略不确定性」源(与 VIM/VVS 互补);⑦**OCS https://arxiv.org/abs/2612.10763(2026-12-07)**——Online Conformal Shielding:执行前安全框架,从部分安全结果在线更新阈值(处理 safety staleness)——conformal shielding 方法锚;其在线更新评测期禁用,SGR 退化为**离线分轴固化**。
  - **F281 世界模型×VLA 族(2026-11~12)**:①**Aegis-VLA https://arxiv.org/abs/2611.33993(2026-11-25)**——「an accurate forecast does not establish whether modifying an existing action would be beneficial」:Trajectory World Model(kinematic 外推+…)+**可靠性闸门单独决定是否/多大强度施加修正**——「预演必须配闸门」的直接背书;其 WM 为训练模型且面向动态目标,REM-H 为解析零训练+静态桌面+干扰轴;②RoboAct-WorldVLA 2612.12818(潜在动作理解 WM 强化动作生成);③Anticipating Physical Consequences 2612.01845(skill 条件化 world tokens);④WB-RSI 2611.41697(WM 规划的全身递归自改进);⑤AWAM-0 2611.39553(agentic world action model);⑥Ψ0.1 2612.06431(可导向人形 VLA);⑦AnyWM 2612.11135(R32 维持,外挂 WM 监工,列观察)。
  - **F282 榜单家族 arXiv 锚定**:MolmoAct=2508.07917(Action Reasoning Models that can Reason in Space);DreamZero=2602.15922(World Action Models are Zero-shot Policies);GigaBrain-0=2510.19430(World Model-Powered VLA;0.7=2608.15875 三系统架构);WALL-OSS-0.5=2605.30877(Tech Report);DM0=2602.14974(Embodied-Native VLA);π0.5=2504.16054(Open-World Generalization);**Spirit 未检索到 arXiv 条目(检索口径 2026-12-10)**。8 家庭公开摘要均未提及场景持久层/解析预演/校准闸门(E110 空白矩阵口径)。
- **内部事实**:I-74 SMM 的节点模型/更新协议/侧通道消费;I-75 MFR 的解析事件集/φ 特征/检索校准;I-76 SGR 的分轴 conformal 校准/三闸门;C21/C22。均为**内部构造**。**内部初判**:SMM 轻跟踪 <2ms/chunk+重检测摊销 <1.5ms;MFR <5ms/候选(只对 top-N' 预演);SGR 查表 <0.1ms;三件默认关断,E107/E108/E109+E82 双门后开;最终以 E82 规则册人工精读为唯一裁定。
- **工作假设更新**:①场景级泛化轴(干扰物/背景/人为干扰)的正确防御是「episode 级持久状态+遮挡记忆」,不是「更强的当帧感知」;②预演的正确位置是「解析层+回放层」,不是数字孪生/视频 WM;③评测信号噪声主导(2.42pp)⇒一切阈值必须离线校准、评测期固化;④步骤分≈成功率的仿射像,不构成第二目标(除非 E82⑥ 推翻);⑤地图只进侧通道——策略输入键集保持 README 原样,单模型条款天然合规;⑥teaser 合成性证据维持七项旁证,禁止校准(F264 维持);⑦所有新增单开关、默认关,过 HIL-T 台账(R27 维持)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R32;本轮记 **R33**。
- **计数**:R32 活跃 61(P0 19/P1 39/P2 3);R33 新增 **I-74 SMM(P1)、I-75 MFR(P1)、I-76 SGR(P1)**;活跃 **64**(P0 19/P1 42/P2 3);冻结 **2**(I-22/I-27);新增 7 条弃用(全量物理数字孪生评测、像素级生成式视频仿真评测、跨 episode 长期场景记忆/记忆增强策略、LLM/场景图规划器【明示】、每帧全场景图/稠密 3D 建图、学习式失败探针作主裁判【列对比:Backtrack/VLA-Tug/TRACE/P² 路线记录】、在线 conformal 阈值更新【退化为离线固化】);「步骤分早退闸」列待裁定(E82⑥)。
- **主线演进**:R17 最难 5 厘米→…→R28 RSM-H→R29 POS-H→R30 VER-H→R31 WIO-H→R32 ZOM-H→R33 **REM-H 场景证据链(地图×预演×校准成功率)**(第十七层)。全部正交叠加,单开关可回退。

## 1. 算法名称

**REM-H:scene-map Memory × analytic Rehearsal × calibrated success-rate(地图→推演→闸门的场景证据链)**
- **I-74 SMM(Semantic-Map Memory,episode 级语义场景记忆,P1,本轮新增)**:episode 内持久的工作台场景图:节点={n_obj(目标,来自 TIG 接地),n_dist(干扰物实例),n_hand(人手/手臂),n_goal(放置区/容器),n_ee(双臂 EE 历史)};属性={类别,桌面坐标系 pose,bbox,conf,last_seen_t,occluded,grasp_history};更新=chunk 级轻跟踪(图像 IoU/相关滤波,obs_delta_indices 多帧合法输入)+稀疏重检测(每 k=10 chunk 或事件触发:夹持前后/VVS 触发/大位移);遮挡记忆=last_seen pose+置信衰减;**只进侧通道(Π_M/ETS/MFR/SGR),不改策略输入**;reset() 清零。单开关 `smm.enabled`。
- **I-75 MFR(Map-level Forward Rehearsal,地图级解析预演,P1,本轮新增)**:对 top-N' 候选在地图上做解析前向推演:①运动学(关节目标→FK→EE 轨迹,G1 URDF);②夹持事件(gripper 收拢+EE 距 n_obj<ε_g→attached,随 EE 刚体运动;滑移仅由 OCE 残差/MOB r(t) 调制系数,不学物理);③碰撞代理(EE/物体扫掠体 vs 干扰物节点膨胀体);④遮挡预测(轨迹投影 vs n_hand/bbox);⑤可达(PWA 包络)。产出 φ(c)=(reach_ok,collide_free,occlude_handled,grasp_geom,attach_ok)+事件集 Ev(c);φ 以有界权重 w_mfr 进 I-56 打分单出口;**执行后 |M_obs−M'| 差异→`map_divergence` 事件(SGR 失败闸入口);demo 检索距离 d_ret 兼作 OOD 信号(`novel_scene`)**。单开关 `mfr.enabled`。
- **I-76 SGR(conformal Success-rate Gating,校准成功率闸门,P1,本轮新增)**:特征 x=(φ(c),vim_conf,vvs_conf,oce_residual_norm,d_ret,map_div_pre,CMP 式策略不确定性可选);校准=REB(demo 回放+E101 扰动注入)上**分轴**(Φ[B_axis] 加权)split conformal,目标覆盖 1−α=0.90→τ_lo/τ_hi/τ_fail 离线固化;三闸门:①候选闸(P̂<τ_lo 降权,权重上限 w_gate,单出口);②失败闸(map_divergence+P̂(episode) 连续 k=3 chunk<τ_fail→ETS `ep_fail_predicted`→重逼近:回安全位姿→重检测→重规划,不动策略权重);③早退闸(**待裁定**,E82⑥ 核实步骤分语义前只记录不执行)。单开关 `sgr.enabled`。
- **升级项(不重复计数)**:I-60 ETS 事件源+2(map_divergence/novel_scene,R31+R32 已+3 合计+5);I-62 CIA 增 C21(地图一致性:节点数跳变/位姿跳变/跟踪漂移界)/C22(校准覆盖带:REB 经验覆盖率与误警报率入账);I-65 SPG 与 I-56 打分增 MFR 特征项(w_mfr 上限,关断=逐位一致);I-66 VVS 与 MFR 分工(预演吸收可达/碰撞/遮挡类问题,VVS 配额让给状态语义类,配额重分配入 Φ[B_axis]);I-71 ZSE 增 REB(回放评测床=demo 回放+扰动注入)与单任务测试通道桥(F277);I-49 报告增「场景证据链矩阵+十一篇差异表+回放-真机增益比」。
- **方法 0/1/2 维持**:IM-4 四镜头矩阵;PEV→TCE-2;SRS 维持。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63/I-64/I-65/I-66/I-67/I-68/I-69/I-71/I-72/I-73/I-74/I-75/I-76;P2=I-70;L1 快权重与硬门控仍冻结(E82 唯一放行口);I-74/I-75/I-76 默认关断,双门后开。

## 2. 核心思想(十二句)

1. **泛化轴有两类:物品级(未见物品)与场景级(干扰物/背景/人为干扰)——后者的正确防御是「episode 级持久状态」,而全栈(头部 8 家庭+现有栈)的证据全是 chunk 级快照**:遮挡即失忆,GraphGit 点名的病理(F279)。
2. **Ledger 的架构判词是 SMM 的定位书**:长期物体记忆(持久空间状态/容纳关系/事件史)放策略**外**、显式可读——SMM 是它的 episode 级、零训练、轴驱动特例;「记忆增强策略」生态位留给 Ledger/GraphGit,REM-H 不进策略输入(F279)。
3. **虚拟仿真的合法出口只有两个:解析层与回放层**。数字孪生死于资产缺口与工程量,视频 WM 死于算力与 AnyWM 生态位;「地图上的解析预演」(<5ms,零训练)与「demo 回放评测床 REB」(经验仿真)是预算内的全部(F281)。
4. **Aegis-VLA 的教训先行:预测准≠该修正**——预演必须配可靠性闸门;MFR 的 φ 特征只以有界权重进打分,事件冲突候选只在 CAC 预算内被剪枝,保守过估方向优先(F281)。
5. **F274 的三组数字是 SGR 的出生证明**:2.42pp 总体噪声 vs 6/7 名次差、13.7pp 单任务噪声、轴级三元噪声——评测信号本身淹没在二项噪声里,无校准的阈值就是掷硬币;corr(SR,step)≈1.0 宣布步骤分不是第二目标(F274)。
6. **校准的正确时机是评测前、正确粒度是轴级**:OCS 证明 conformal shielding 有效但在线更新评测期禁用;VLA-Tug 证明校准是监测要件;SGR 把 conformal 放到 REB 上分轴完成、评测期只查固化阈值(F280)。
7. **失败检测的外挂头族(Backtrack/VLA-Tug/TRACE/P²)都死于同一处:需要训练 probe**;SGR 用解析特征(地图差异+φ+VIM/VVS/OCE 信号)+conformal 覆盖保证,零训练、不读策略内部、不碰权重——合规与差异双清(F280)。
8. **组件之间是数据流不是并列件**:SMM 喂 MFR 状态与 ETS 事件;MFR 的 φ 进打分单出口、Ev 喂剪枝、执行后差异喂 SGR;SGR 的 τ 由 ZSE Φ 分轴校准——REM-H 是一条链,不是三个补丁。
9. **与既有层正交**:VER-H 管「看得见的验证」(VVS 问题式),REM-H 管「看不见的状态→推演→校准证据」;ZOM-H 管「时间尺度」,REM-H 管「空间尺度」;WIO-H 管「动作是什么」——三层叠加不重叠。
10. **五层栈合体**:R28 RSM+R29 SPG/CAC+R30 VVS/VIM+R31 TIG/PWA/HIP+R32 ZSE/OCE/MOB+R33 SMM/MFR/SGR;全部推理时、单模型、零训练、L0、可单开关;主押注仍是 I-60 ETS。
11. **评测纪律**:地图/预演/校准全部 episode 内生命周期或评测前离线;评测期零自评、零阈值更新、零跨 episode 状态;每件单开关+关断差分(逐位一致)。
12. **修剪即聚焦**:数字孪生/视频 WM/跨 episode 记忆/LLM 规划器/学习式探针主裁判/在线 conformal 更新——七条弃用,0.7 GPU·天全部押在 E107–E109 三个可证伪回放上。

## 3. 形式化定义

### 定义 37(I-74:episode 级语义场景记忆 SMM)

**节点**:N={n_obj(目标物体,由 TIG 接地的指令物品实例化),n_dist(干扰物实例,首帧+重检测发现),n_hand(人手/前臂),n_goal(放置区/容器),n_ee(双臂 EE 历史轨迹)};属性 a(n)={cls,pose∈R³(桌面坐标系,与 ee_pose_gripper_torso 同源),bbox,conf,last_seen_t,occluded,grasp_history};边:空间关系(左右/内外/遮挡)。

**更新协议**:①chunk 级轻跟踪:图像空间 IoU/相关滤波(输入用 obs_delta_indices 合法多帧),<2ms;②稀疏重检测:每 k=10 chunk 或事件触发(夹持前后/VVS 触发/节点大位移),复用 TIG grounder(<1B 预算),摊销 <1.5ms/chunk;③遮挡记忆:occluded=1 时保留 last_seen pose,conf 按 λ_occ 衰减;④人手节点:轻量检测(肤色/运动显著性)或 VIM r(t) 触发。

**消费(只读侧通道)**:Π_M(目标位姿取 map pose)、SPG 候选生成(避碰走廊=n_dist 膨胀)、I-60 ETS(n_hand 轨迹外推→intrusion_predicted 增强)、MFR(预演状态)、SGR(差异检测)。**策略输入键集保持 README 原样**。单开关 `smm.enabled`,默认关。

### 定义 38(I-75:地图级解析预演 MFR)

**事件集**(对候选动作 chunk c 在地图 M 上推演):Ev(c)=
- reach(c):EE 轨迹(关节目标→FK,G1 URDF)是否全程在 PWA(I-69)可达包络内;
- collide(c):EE/被夹持物体扫掠体 vs n_dist 膨胀体(安全半径 ρ_safe)是否相交;
- grasp(c):gripper 收拢时刻 EE 与 n_obj 距离<ε_g→attach;滑移概率 p_slip 由 OCE 残差范数与 MOB r(t) 分位数单调调制(不学物理参数);
- occlude(c):EE/物体轨迹投影像素平面 vs n_hand bbox→遮挡时段预测;
- place(c):释放点与 n_goal 几何关系。

**产出**:预测后验地图 M'(c)+Ev(c)+特征 φ(c)=(reach_ok,collide_free,occlude_handled,grasp_geom,attach_ok)∈[0,1]^5。

**打分接线**:I-56 打分单出口处 `score(c)+=w_mfr·φ̄(c)`,w_mfr 硬上限(缺省使 φ̄ 项 ≤ 总分 10%);Ev 含必然失败事件(reach/collide)的候选仅在 CAC 窗口预算内剪枝。

**检索增强(可选)**:以(任务,场景 signature)从 demo 库检索 top-m 相似 episode 的后续转移,校准事件概率(纯检索零训练);检索距离 d_ret 归一后 <θ_nov→ETS `novel_scene`(OOD 信号)。

**执行后核对**:执行 chunk 后 |M_obs−M'|(目标节点位姿差+事件违例)→`map_divergence` 事件;**MFR 不改策略输出、不写验证通道结论,只供证据**。单开关 `mfr.enabled`,默认关。

### 定义 39(I-76:校准成功率闸门 SGR)

**特征**:x=(φ̄(c),vim_conf,vvs_answer_conf,‖θ̂_oce‖,d_ret,map_div_pre[,u_pol:CMP 式认知不确定性,可选])。

**校准(评测前,离线)**:REB 上分轴(按 Φ[B_axis] 加权采样)split conformal:得分函数 s(x,y∈{0,1});目标覆盖 1−α=0.90;输出 τ_lo/τ_hi(候选闸)/τ_fail(失败闸)/τ_div(差异阈),全部**离线固化、评测期只读**。

**三闸门**:
1. 候选闸:I-56 单出口处 P̂(c)<τ_lo 的候选降权 w_gate(有界);
2. 失败闸(episode 级):map_divergence>τ_div 且 P̂(episode) 连续 k=3 chunk<τ_fail→ETS `ep_fail_predicted`→重逼近(回安全位姿→smm 重检测→重规划;不动策略权重、不 reset episode);
3. 早退闸(**待裁定**):E82⑥ 核实步骤分语义后决定;未核实前只记录 predicted-doomed 事件。

**护栏(C22)**:REB 经验覆盖率落 [88%,92%] 才放行;误警报率 <1/episode;覆盖越带→τ 保守化→仅失败闸→关断。单开关 `sgr.enabled`,默认关。

### 定义 19-R33 扩展(I-62 CIA 新检查项)

- **C21 地图一致性**:节点数跳变/位姿跳变/跟踪漂移界入 HIL-T 台账;单 chunk 位姿跳变 >δ_map 或节点数骤变→冻结更新并告警;关断差分(逐位一致)每 episode 抽检。
- **C22 校准覆盖**:REB 分轴经验覆盖率/误警报率/τ 固化时间戳入账;覆盖越带自动降级「仅失败闸」。

**性质**:C21=「地图不能制造新偏差」的必要条件;C22=「校准不能谎报覆盖」的必要条件;并入 E85 回归与 E107/E108/E109 闸门。

## 4. 算法步骤

### 离线阶段(增量,接 R32 D28–D31)

```
D32 SMM 检测/跟踪管线与地图构建(0.3 GPU·天,E107):
    demo 帧检测(<1B,复用 TIG grounder)+轻跟踪;五轴变体(REB)目标丢失率;C21
D33 MFR 解析预演机构建与审计(0.2 GPU·天,E108):
    FK+事件集实现;注入失败候选识别一致率;φ 并入打分(w_mfr 有限)REB 增益;
    地图差异→失败提前量;d_ret-OOD 相关;关断差分
D34 SGR 校准与闸门审计(0.2 GPU·天,E109):
    REB 分轴 split conformal;覆盖带;三闸门策略回放;误警报/浪费步数;E82⑥ 清单
D35 场景证据链矩阵(0 GPU·天,E110):8 家庭×3 组件空白矩阵+十一篇差异表→I-49
```

### 在线阶段(t33_reset + 每 chunk t33_step——只在四处增行)

```
def t33_reset(obs0, srv):                    # R32 原样 + 两处新增
    ... (R32 reset 全部原样:S3D/TIG/RSM/裕度地图/Φ 装载/OCE/MOB 清零) ...
    if smm.enabled:
        srv.map = SMM()                      # 空 map;n_obj 由 TIG 接地实例化
        srv.map.init_from(obs0, srv.tig_G)   # 首帧稀疏检测
    srv.sgr = SGR(tau_lo, tau_hi, tau_fail)  # 阈值离线固化只读

def t33_step(obs, srv):
    ... (R32 全部原样:S3D/BCP/CDS/RSM/AOM/R29/R30/R31/R32 全链:
         HIP 读数/可达检查/事件调度/pivot-QP/VIM(MOB 融合)/VVS/
         SPG(oce 修正)/CAC/N 候选/打分/Π_M(oce 修正)…) ...

    # ---- I-74-新1:地图更新(轻跟踪每 chunk;稀疏重检测事件触发;默认关)----
    if smm.enabled:
        srv.map.track(obs)                   # <2ms;C21 监控
        if srv.map.stale() or srv.grasp_event or srv.vvs_triggered:
            srv.map.redetect(obs, srv.tig_grounder)   # 稀疏
    # ---- I-75-新2:预演(只对 top-N' 候选,CAC 预算内;默认关)----
    if mfr.enabled:
        for c in srv.cand_top[:Np]:
            M2, Ev, phi = srv.mfr.rollout(srv.map, c)   # <5ms/候选
            srv.score[c] += w_mfr * phi.mean()          # 有界,单出口
            srv.cand_ev[c] = Ev
    # ---- I-75-新3:执行后差异→失败闸入口(默认关)----
    div = srv.map.divergence(obs, srv.mfr_prev) if (smm.enabled and mfr.enabled) else 0
    ets.emit('map_divergence', div)
    if div < theta_nov_ret and srv.dret < theta_nov:
        ets.emit('novel_scene', srv.dret)
    # ---- I-76-新4:SGR 失败闸(重逼近;不动策略权重;默认关)----
    if sgr.enabled and srv.sgr.check_fail(div, srv.vim_conf, k=3):
        srv.arbiter.reapproach()             # 回安全位姿→重检测→重规划
    # 候选闸:在 I-56 打分单出口处对 P̂<τ_lo 降权 w_gate(有界)
    ... (下游:BCP 投影→I-58 填充→CDS/SHD→EFE→VVS→SPG compose→
         CAC→I-56 打分(+w_mfr φ 项,-w_gate 候选闸)→Π_M 投影→
         I-66 VVS 异步→R-Grid 端口(看门狗+HIL-T 采样)) ...
    return chunk
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.map=None, srv.sgr(R32 的 Phi/oce/mob 全部保留)
# HIL-T 台账增列:smm_ms, smm_redetect_ms, map_nodes, map_pose_jumps,
#   mfr_ms, mfr_prune_hits, map_div_p95, sgr_gate_hits, sgr_false_alarm,
#   sgr_coverage_axis(5), wasted_steps
# 线程安全:SMM/MFR/SGR 均主线程同步计算(无新线程);阈值只读
# L1 快权重/硬门控:条件编译,默认关(E82 规则册人工精读为唯一放行口)
```

**叠加次序**:`reset: S3D→TIG(G/实例化)→RSM 谓词→Φ 装载→OCE/MOB 清零→SMM 初始化→SGR 阈值只读装载`;`step: S3D→BCP 相位/角色→I-64 谓词→I-70 HIP 读数→I-69 可达检查→I-60 事件调度(源+5)→I-63 AOM→I-67 VIM(MOB 融合)→SMM 更新→I-65 SPG(ρ_eff+pivot_fix+oce 修正)→MFR 预演(top-N')→CAC→I-56 打分(+φ/−候选闸)→Π_M 投影(含 oce 修正,C17)→I-58 填充→CDS/SHD→EFE→执行→map_divergence→SGR 失败闸→I-66 VVS 异步→R-Grid 端口`

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| SMM 轻跟踪 | <2ms/chunk | 图像 IoU/相关滤波;obs_delta_indices 多帧合法输入 |
| SMM 稀疏重检测 | <1.5ms/chunk 摊销 | k=10 chunk 或事件触发;复用 TIG grounder(<1B) |
| MFR 解析预演 | <5ms/候选 × N'≤4 | FK+事件集;只对 top-N';CAC 窗口预算内 |
| MFR 执行后差异 | <1ms | 节点位姿差+事件违例计数 |
| SGR 查表/闸门 | <0.1ms | 阈值只读;conformal 校准全离线 |
| E107–E110 | 0.7 GPU·天 | E107 0.3+E108 0.2+E109 0.2+E110 0 |
| 总延迟增量预算 | 关键路径:2ms+1.5ms+20ms(预演)+0.1ms | 预演只对 top-N' 且可在 CAC 预算内分摊;HIL-T 验证 p95/超时率不升 |

**实时性证书**:SMM/MFR/SGR 全部主线程同步小计算或查表;所有新增单开关;关断=逐位回到 R32 栈(差分测试保证);评测期零自评、零阈值更新、零跨 episode 状态。

## 6. 正确性论证(命题+论证+实测门)

- **命题 90(地图置信门的不变性)**:若地图节点位姿仅在「新观测置信>记忆置信」时更新,且背景/纹理类扰动不产生高于置信门的目标假设,则背景轴扰动对 n_obj.pose 的影响有界→依赖地图的下游(Π_M/SPG/ETS)行为不变性成立,目标丢失率相对无地图基线单调不升。**可证伪形式**:E107 中三轴(干扰物/背景/人手)变体上目标丢失率降幅 <30%,或 C21 位姿跳变超阈频发 → 退「仅目标物节点」。**实测门 E107。**
- **命题 91(保守预演的剪枝无害性)**:若 MFR 事件集为真机失败的保守过估(解析事件为真失败超集:凡判 collide/reach 失败者真机必败),则剪枝不会移除真机可成功候选(假阳性→0 方向);φ 打分项权重有界→候选排序扰动有界。**可证伪形式**:E108 中注入失败候选识别一致率 <70%,或剪枝误杀 >5%,或 φ 项使候选排序翻转超界 → 退「仅可达+碰撞」→「仅事件上报」。**实测门 E108。**
- **命题 92(校准覆盖与重逼近的下界保护)**:split conformal 在交换性下经验覆盖 ≥1−α−O(1/n);REB 分轴校准若覆盖落带(C22),则失败闸误警报率 ≤α_fail;误警报的代价仅为一次重逼近(策略输入不变、成功率不受损、只耗步数)——下界保护:启用 SGR 后成功率期望变化 ≥0,浪费步数下降。**可证伪形式**:E109 中覆盖越带或误警报 >1/episode,或重逼近后回放成功率下降 → τ 保守化→「仅失败闸」→「仅监控」→关断。**实测门 E109。**
- **命题 87–89(R32,继承)+命题 79–86(R30/R31,继承)**:全部维持;命题 80 的 P_detect 由 E105 融合复测(在飞)。

## 7. 实验设计(E107–E110 新增;E103–E106 与 E86–E102、E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E107 | **场景记忆层审计(0.3 GPU·天)** | demo 帧检测+轻跟踪;SMM 构建;REB 五轴变体(重点干扰物/背景/人手)目标丢失率;遮挡记忆回放;延迟;C21;关断差分 | 目标丢失率相对降 ≥30%(A101);跟踪 <2ms/重检测摊销 <1.5ms;C21 无频发跳变;失败→仅目标物节点→仅事件重检测→关断 |
| E108 | **预演层审计(0.2 GPU·天)** | 解析事件集实现;注入注定失败候选(可达外/碰撞/夹空/遮挡)识别一致率;φ 并入打分(w_mfr 有界)REB 增益;map_divergence→失败提前量 ≥2 chunk;d_ret-OOD 相关;关断差分 | 一致率 ≥70%(A102);REB 成功率 +≥1.5pp;剪枝误杀 ≤5%;单候选 <5ms;失败→仅可达+碰撞→仅上报→关断 |
| E109 | **校准层审计(0.2 GPU·天)** | REB 分轴 split conformal;覆盖带;三闸门策略回放(候选降权/失败重逼近/早退记录);误警报;浪费步数统计;E82⑥ 步骤分语义核实清单 | 覆盖落 [88%,92%](A103);浪费步数降 ≥25% 且成功率不降;误警报 <1/episode;失败→仅失败闸→仅监控→关断 |
| E110 | **场景证据链矩阵(0 GPU·天)** | 8 teaser 家庭×{场景持久/地图预演/校准闸门}空白矩阵;与 GraphGit/Ledger/ESM-VLA/WATCHDOG/Backtrack/VLA-Tug/TRACE/P²/CMP/OCS/Aegis 十一篇差异表;进 I-49 | 识别 ≥2 个有外部锚的系统层空白;明确「记忆系统 vs episode 侧通道」「训练 WM 预演 vs 解析预演」「训练 probe vs 零训练 conformal」三分工;无 GPU |
| E82 扩展 | 规则册人工精读(追加) | 条款⑥步骤分精确定义(成功 trial only?失败 trial 计步?早退如何记?);⑦单任务测试通道使用边界(次数/自有模型);与 R27–R32 清单合并一次读完 | 输出 SGR 早退闸/ZSE 真机预检桥 开/关判定;任何禁止表述→对应件退离线或关断 |
| 继承 | E103–E106/E99–E102/E86–E98/E78–E85 | R32 的 ZSE/OCE/MOB/ZOM 矩阵与更早实验继续 | 按原闸门;R33 不重复 |

> E107–E110 合计 **0.7 GPU·天**;与 R27–R32 在飞实验共享基建(REB=ZSE 变体生成器+回放基建、HIL-T 台账、差分测试框架);三件默认关,各自 E 门+E82 双门后开。

## 8. 风险登记簿 v33(增量,继承 R32)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-SMM-1 检测/跟踪漂移:未见物品外观/背景导致地图污染** | 下游(Π_M/SPG)被错误位姿带偏 | 置信门(新观测置信>记忆置信才更新);节点老化与冻结;C21 跳变监控;退「仅目标物节点」→「仅事件重检测」 |
| **R-SMM-2 合规边界:episode 内地图状态被判测试时优化** | SMM/MFR/SGR 塌方 | 与 OCE 同命运,E82④ 统一裁定;reset() 语义(F276)支持 episode 内生命周期;单开关 |
| **R-MFR-1 解析过粗:滑移/形变/摩擦不可推** | 预演与真机背离,剪枝误杀 | 保守过估方向(命题 91);滑移只调制不建模;退「仅可达+碰撞」→「仅上报」 |
| **R-MFR-2 打分扰动:φ 项权重超界破坏候选排序** | 原有打分退化 | w_mfr 硬上限(≤总分 10%);关断差分逐位一致;候选闸/打分项分离 |
| **R-SGR-1 REB 失配:回放床≠真机评测分布** | 覆盖保证失效,τ 错触发 | 分轴校准+C22 覆盖带监控;τ 保守化;退「仅失败闸」→「仅监控」 |
| **R-SGR-2 步骤分语义未知:早退可能无收益甚至有害** | 早退闸方向性错误 | E82⑥ 先行裁定;未裁定前只记录不执行;失败闸(重逼近)不依赖步骤分语义 |
| **R-RULE-1 合规性(继承+扩展)** | 在线机制被判违规 | E82 人工精读唯一裁定;三件默认关;ZSE/REB 纯离线可先行 |
| **R-HEAD-1 teaser 指标合成(维持,六项证据+本轮第七旁证)** | 校准失真 | F264/F274 维持;teaser 罚项维持 |
| **R-ZOM/OCE/MOB/ZSE(R32 继承)+更早登记项** | 继承不变 | 继承不变;I-74/I-75/I-76 均整项可关断 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-73**:R1–R32 明细继承;**I-74/I-75/I-76 本轮新增**;I-60/I-62/I-63/I-65/I-66/I-67/I-49/I-71 为升级/接线不重复计数。
- **计数**:活跃 **64**(P0 19 / P1 42 / P2 3);冻结 **2**(I-22/I-27);新增弃用 7 条(全量物理数字孪生评测、像素级生成式视频仿真评测、跨 episode 长期场景记忆/记忆增强策略、LLM/场景图规划器【明示】、每帧全场景图/稠密 3D 建图、学习式失败探针作主裁判【列对比】、在线 conformal 阈值更新【退化为离线固化】);待裁定 1 条(步骤分早退闸,E82⑥)。
- **已知项当前状态**(一行):I-74 SMM=五类节点+置信门更新+遮挡记忆+稀疏重检测+侧通道消费+单开关;I-75 MFR=五事件集+φ 五维特征+w_mfr 有界打分+执行后差异+检索 OOD+单开关;I-76 SGR=REB 分轴 conformal+三闸门(候选降权/失败重逼近/早退待裁定)+C22 覆盖带+单开关;I-71 ZSE/I-72 OCE/I-73 MOB=R32 原样;I-68 TIG/I-69 PWA/I-70 HIP=R31 原样;OPT=投影 QP(C17)+CAC 窗口预算+提交停时(R31);I-66 VVS=问题库实例化(吃 G,配额与 MFR 分工);I-65 SPG=ρ_eff+pivot_fix+oce 修正;I-60 ETS=事件源+5(axis_vulnerable/reach_fail/intrusion_predicted/map_divergence/novel_scene);I-62 CIA=C1–C22;其余维持 R32 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-74 SMM episode 级语义场景记忆(P1,本轮新增)**
- **动机**:P-105(证据 chunk 级 vs 泛化轴场景级;遮挡即失忆);F279(GraphGit 病理点名+Ledger「记忆放策略外」判词)、F266(reset 语义+obs_delta_indices 多帧合法)、F277(干扰物/人为干扰轴)。
- **差异**:相对 Ledger(跨 episode 长期记忆+基准),SMM 收窄到 **episode 级**(评测条款 reset 语义天然护栏)且零训练;相对 GraphGit(版本化场景图系统+WM),SMM 是**侧通道状态**不进策略不配 WM,轴驱动设计;相对「记忆增强 VLA」生态位(需训练),SMM 纯推理;相对 ESM-VLA(仿真内层级记忆),SMM 面向真机接口键集。
- **可行性**:轻跟踪+稀疏重检测全在 <1B 预算内;TIG grounder 存量复用;桌面坐标系与 ee_pose_gripper_torso 同源;关断差分框架存量。
- **资源**:E107 0.3 GPU·天;无新模型;评测期跟踪+摊销重检测毫秒级。
- **步骤**:D32→E107→E82 裁定(episode 状态合规)→默认关/双门后开→与 Π_M/ETS 联调→HIL-T。
- **风险**:R-SMM-1/2;退路链:仅目标物节点→仅事件重检测→关断。

**I-75 MFR 地图级解析预演(P1,本轮新增)**
- **动机**:P-106(候选选择无前向证据;episode 级失败检测缺位);F281(Aegis:预测必须配可靠性闸门,但其训练 WM+动态目标)、F268(demo (action,obs) 对+双坐标系 EE=FK 原料现成)、F280(WATCHDOG 物体图失败分背书)。
- **差异**:相对 Aegis-VLA(训练轨迹 WM,动态目标),MFR **解析零训练、静态桌面、干扰轴驱动**;相对 GraphGit 的 checkable WM(系统级、读版本图),MFR 是 episode 内解析事件集+φ 特征,不构建/训练任何模型;相对 VVS(「看」式验证),MFR 是「推」式预演,互补分工;执行后差异检测填补头部 8 家庭与现有栈共同的 episode 级失败检测空白。
- **可行性**:FK 用 G1 URDF(R32 MOB 已建);事件集全解析 <5ms/候选;只对 top-N';剪枝仅在 CAC 预算内。
- **资源**:E108 0.2 GPU·天;纯 CPU。
- **步骤**:D33→E108→E82 裁定→默认关/双门后开→与 I-56 打分/CAC 联调→HIL-T。
- **风险**:R-MFR-1/2;退路链:仅可达+碰撞→仅上报→关断。

**I-76 SGR 校准成功率闸门(P1,本轮新增)**
- **动机**:P-107(评测信号噪声主导:2.42pp vs 6/7 名次差;无校准阈值必错触发);F274(成功率解剖)、F280(VLA-Tug 校准要件+OCS conformal shielding+Backtrack 冻结 VLA 失败头架构族背书)、F267/F277(评测期禁在线更新→校准必须离线)。
- **差异**:相对 Backtrack/VLA-Tug/TRACE/P²(全部训练 probe 或读策略内部),SGR **零训练、解析外部特征、conformal 覆盖保证**;相对 OCS(在线更新阈值),SGR 离线分轴固化(评测期合规);相对裸阈值启发式,SGR 每个阈值有覆盖语义;失败闸的重逼近填补「无 episode 级失败重试」空白且不动策略权重。
- **可行性**:conformal 标准工具;REB 校准数据=ZSE/E101 存量;查表 <0.1ms;CMP 式策略不确定性可选接入。
- **资源**:E109 0.2 GPU·天;无新数据(demo+注入)。
- **步骤**:D34→E109→E82 裁定(⑥步骤分语义/④episode 状态)→默认关/双门后开→与 ETS/重逼近联调→HIL-T。
- **风险**:R-SGR-1/2;退路链:仅失败闸→仅监控→关断。

### 9.3 升级/修剪(不占新项)

- **I-60 ETS**:事件源+2(map_divergence/novel_scene);与 R31+R32 合计 +5;不重复计数。
- **I-62 CIA**:C1–C20(R30–R32)+C21(地图一致性)/C22(校准覆盖);并入 E85 回归;不重复计数。
- **I-65 SPG/I-56 打分**:输入增 MFR φ 项(w_mfr 有界)与候选闸(单出口,关断=逐位一致);不重复计数。
- **I-66 VVS**:与 MFR 分工(预演吸收可达/碰撞/遮挡类问题,配额重分配入 Φ[B_axis]);不重复计数。
- **I-71 ZSE**:增 REB(回放评测床=demo 回放+扰动注入,SGR 校准数据源)与单任务测试通道桥(F277,E82⑦ 裁定);不重复计数。
- **I-63 AOM**:存 map_divergence 序列与 φ 统计(episode 内);跨 episode 维持弃用;不重复计数。
- **I-49 报告**:增「场景证据链矩阵+十一篇差异表+回放-真机增益比」节;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用 7 条**:全量物理数字孪生评测(资产/工程/sim-gap;仿真只留解析层与回放层)、像素级生成式视频仿真评测(域失真+算力;AnyWM 观察维持)、跨 episode 长期场景记忆/记忆增强策略(Ledger/GraphGit 生态位;reset 语义)、LLM/场景图规划器(明示并入)、每帧全场景图/稠密 3D 建图(延迟+>3B 禁令)、学习式失败探针作主裁判(Backtrack/VLA-Tug/TRACE/P² 路线记录为对比;chunk 级 critic 主裁判弃用维持)、在线 conformal 阈值更新(OCS 式;退化为离线固化);**维持弃用**:R26–R32 全部(字面 IMU/外置传感、VQA 当主策略、chunk 级 critic 主裁判、>7B 验证器、堆 trial、teaser 校准、LLM 规划器、四足运动控制、恒定 N、纯 sim 端到端 RL、评测期 agent 式测试时优化、端到端 WBC/loco-manip RL、力矩级全身 MPC、意图替换动作头、心理理论式人类建模、每帧接地/>3B 接地模型、TTA 梯度类、跨 episode 在线更新、记忆增强跨 episode、meta-learned 预训练、每 chunk 重训、四足 RL 全身控制、高频在线 MPC、多 IMU 校准、AnyWM 式预训 WM 外挂【列观察】等)。

## 10. 本轮结论

**一句话押注**:R31 WIO-H、R32 ZOM-H 全保留,R33 叠加 **REM-H 场景证据链(地图→预演→校准成功率)**;本轮最值得押注的新增点是 **I-75 MFR 地图级解析预演(P1,以 I-74 SMM 为底座、I-76 SGR 为出口)**——它是三个灵感词中唯一同时拿到三重外部背书与免费原料的:GraphGit(2612.13192)点名「视野不再讲完整故事时就失败」的病理、Ledger(2609.34554)给出「物体记忆放策略外」的架构判词、Aegis-VLA(2611.33993)证明「预演必须配可靠性闸门」,而官方 demo 的 (action, obs) 成对数据+双坐标系 EE+G1 URDF(F268/F276)使解析预演零数据成本,「episode 级、零训练、侧通道」是单模型条款下场景智能仅存的合规落位;配套 **I-74 SMM(P1)** 补上干扰物/背景/人为干扰三轴的场景持久层,**I-76 SGR(P1)** 用 F274 的噪声解剖(2.42pp vs 6/7 名次差、corr(SR,step)≈1.0)把「成功率」从裸分数变成 conformal 校准过的决策变量。榜单解剖补刀:8 家庭在「场景持久/解析预演/校准闸门」三格全部空白,且场景记忆与失败检测两大生态位 2026-10~12 集中爆发但全部训练级——本轮 0.7 GPU·天 全部押在 E107–E109 三个可证伪回放上。
<!-- ARTIFACT:END -->
