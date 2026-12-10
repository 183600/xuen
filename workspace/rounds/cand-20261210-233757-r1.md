# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL34 参赛创新研究(灵感循环 R34 · 指标体系 / 时空推理 / 可重构机构)· session v3 · 第 34 轮

**本轮随机灵感词**:指标体系、时空推理、可重构机构
**上一轮基础**:UB-V3-RL33(灵感词:虚拟仿真/语义地图/成功率,产出 REM-H 场景证据链:I-74 SMM/I-75 MFR/I-76 SGR)。事实库 F1–F282、痛点 P-1~P-107、清单 I-1~I-76(活跃 64:P0 19/P1 42/P2 3,冻结 2)、假设 A1–A103、协议 E0–E110、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics)三源互证。本轮复核(2026-12-10)九条:①官网首页经 r.jina.ai 本次渲染仅得 SPA 外壳(榜单表空+「即将发布」,与 R32/R33 渲出 8 条 teaser 不同——渲染管线波动;榜单数字以 leaderboard_data.json 为准)(F283);②leaderboard_data.json 经 r.jina.ai 取得真 JSON:8 家庭/specialist 空/Published-Time 2026-10-08 与 R33 逐位一致;**本轮新解剖:step_score=k_m×SR 逐模型精确成立(256 项最大相对偏差≤0.052%,k_m∈[1.3053,1.3707]);pooled corr(SR,dur)=0.003;相邻名次差 7/7 全部<2.42pp 二项噪声(修正 R33 的 6/7:精确算术 2.4<2.42);任务两簇:架构敏感簇(Hang the Cup sd 9.50/Remove Pinned Note 8.15/Place Photo Frames 7.80)vs 协议天花板簇(Toolbox Storage 2.51/Store Earphones 2.51/Fruit Basket Collection 3.14)**(F284);③GitHub repo 仍 2 commits(pushed 2026-08-21;updated 2026-10-11 仅元数据时间戳),README 硬契约逐字不变(F285);④英文手册节选可读,单模型/32 任务/架构不限/自部署/Generalist 唯一计分/tie-break 逐字一致;**关键新明文:「The 10 runs include the following 5 generalization types, each appearing twice」——R33 的「5 轴×2」分解假设升格为手册明文;每轴恰 2/10 trial,单轴≈总评测 10% 权重(干扰+人为干扰两轴合计≈20%)**;单任务测试通道(不计分)明文维持(F287);⑤HF collection 32 项(lastUpdated 2026-09-11)、作者总数据集 409、G1_* 394 与 R33 逐位一致(F286);⑥challenges.html 32000 episodes/169 小时维持;⑦runs.html 本次渲染未提取到 fetch 字面量(渲染波动,维持 F275,低置信复核);⑧任务 wiki 仍登录墙;⑨arXiv 十路检索精读 8 篇(F288–F290)。

**本轮新增判断(核心)**:R33 建立场景证据链 REM-H(地图→预演→校准成功率);本轮三个灵感词拼出**证据之上的决策三问——度·时·构:MTC-H 决策三棱镜(Metric-pyramid × Timing × Configuration)**,四个洞察:

1. **指标体系的正确落点不是「再造分数」,是「官方指标的形式化+开发仪表的高分辨率化」**。F284 把 R33 的 corr≈1.0 升格为精确函数:**step_score=k_m×SR(最大相对偏差≤0.052%)**——步骤分模型内零信息、跨模型只是 k_m 指纹(仅 tie-break 第 2 序有效,且在提交时即被模型身份预定);duration⊥SR(0.003);官方三元组只有 avg SR 一个自由度,且相邻名次差 7/7 全部淹没在 2.42pp 二项噪声里。开发迭代不能靠 320 trial 的噪声导航:PRM-as-a-Judge 1.5(2608.14284)背书「超越二元成功率的密集进程指标(失败侧进度/回撤恢复/成功侧质量)」、2610.32776 背书「VLM 子任务分解+加权动作分」,但两者都是基准组织方/训练侧工具;**参赛方内部的「REB 回放阶段分解→失败首阶段直方图→模块归因分诊矩阵」空着**——任务两簇解剖给出 GPU·天 分配律:协议天花板簇(5 任务 sd≤3.62)换架构不动分,不投入;架构敏感簇(Hang the Cup sd 9.50 等)是推理时栈差异化主战场。
2. **时空推理的正确落点不是「视频级时空推演」,是「轨迹预报×时机决策」**。人为干扰是时间过程,而 8 家庭+现有栈的防御全是空间快照;CRISP(2612.13380)证明 2026-12 前沿范式=「chunk 完整后缀预测×障碍预报×只修正首命令×策略不变」——但它用 FastWAM(学习 WM)+CBF+仿真;Flow2Act(2611.39834)证明运动预期是操作表征关键——但训练级。**零训练解析外推(CV/Kalman,obs_delta_indices 合法多帧输入)+TTC 冲突窗+时机闸门(hold/yield,复用 SGR 的 conformal 机制校准 TTC 阈值)空着**;F287 坐实干扰轴=每任务 2/10 trial,使该空格的期望价值可估。
3. **可重构机构的正确落点不是「硬件重构」,是「attach 后运动学延链+双手构型模式」**。平台固定(G1+二指夹爪),灵巧手族(DexCoRe/ViTacDex/DexMimicAnything)与可重构机构检索命中(微机器人/外骨骼/线驱)全部平台外;RayWrist(2612.14342)证明「几何引导+冻结 VLA」可行但属感知侧学习适配器(需训练+改策略输入);**动作侧解析重构空着:attach 事件→工具尖端坐标系 T_tip→PWA 延链→碰撞代理切换→双手模式库(single/dual-parallel/handoff/hold-assist)→MFR 事件重算**——零训练,URDF+bbox+demo 先验现成(F268/F276),工具类(Organize Tools 37.2/Toolbox Storage)与双手协调(32 任务三维度之二)直接受益。
4. **三词共振 = MTC-H 决策三棱镜**:同一候选动作上的三个正交问题——**值不值得做(度:MTP)、何时做(时:STC)、用什么构型做(构:AOK)**;数据流:MTP(离线)定各单开关启用配额与调参次序→STC 消费 SMM 手部节点速度化+MFR 轨迹→TTC→时机闸+ETS TTC 事件+SGR 特征扩展(ttc_min/hold_count)→AOK 消费 attach 事件→延链 FK→MFR/PWA/SPG 重算;与 REM-H(证据链)正交:REM-H 管「看不见的状态→证据」,MTC-H 管「证据之上的决策三问」。主押注移向 **I-78 STC;新增 I-77 MTP(P1)、I-79 AOK(P1)**。

**重大更新(R34 外部核查,检索日期 2026-12-10,来源见产物区 F283–F291)**:
①四源(官网/榜单 JSON/GitHub/HF)零变化,仅渲染波动与 updated_at 元数据时间戳(F283–F286)。
②手册「5 泛化类型各出现 2 次」明文——轴分解与权重坐实(F287)。
③指标/进程评测族四篇(2026-08~10):PRM-as-a-Judge 1.5(密集进程指标工具,组织方视角)/Robo-Dopamine 2.0(OOD-aware PRM,RL 训练侧)/Predictive Long-Horizon Progress Modeling(VLM 子任务分解+加权动作分)/OGPO(recoverable VLA)——「超越二元 SR 的进程指标」已基准化但全在组织方/训练侧;参赛方内部回放分诊空着(F288)。
④时机/预报族(2026-11~12):CRISP(后缀预览×障碍预报×CBF 首命令修正×策略不变,学习 WM+仿真)/Flow2Act(几何接地运动预期,训练级)/ActField(连续时间动作条件向量场)/M-WAM/DFM-WAM/Spatiotemporal Code WM/Robo3DSG(VLA 空间理解基准)——「学习 WM+CBF」被占,「零训练解析预报+时机闸」空着(F289)。
⑤构型族(2026-11~12):RayWrist(几何引导腕部 token 补全,冻结 VLA,感知侧学习适配器)/DiscoFlow(双手解耦流匹配)/RoboShadow(双手基准+推理速度公平性之问)/灵巧手族(平台外)——「动作侧解析延链+双手模式库」空着(F290)。
⑥榜单家族锚定:Spirit-v1.5 仍无 arXiv 条目;GR00T N1.5/Spirit-v1.5 全名带版本号(F291)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R33;本轮记 **R34**。

## 0. 本轮方法

1. **增量核实**:官网首页+leaderboard_data.json(r.jina.ai 全量解析)+GitHub API(repo/commits)+README raw 逐字+英文手册(节选)+HF(collection/作者总数)+challenges.html+runs.html;arXiv 十路检索(Q1 process reward×manipulation/Q2 benchmark×VLA/Q3 spatiotemporal×manipulation/Q4 motion prediction×manipulation/Q5 tool use×manipulation/Q6 bimanual×VLA/Q7 reactive×human interference/Q8 anticipatory×manipulation/Q9 regrasping/Q10 end-effector×reconfiguration),摘要精读 8 篇(CRISP/Flow2Act/ActField/Robo-Dopamine 2.0/PRM-as-a-Judge 1.5/2610.32776/RayWrist/RoboShadow);榜单新解剖(step 函数形式/方差两簇/名次差×噪声)。全部带来源与检索日期(F283–F291)。
2. **四镜头挖掘(IM-4)**:痛点(P-108 官方指标单自由度+开发无仪表/P-109 干扰是时间过程防御是空间快照/P-110 attach 后构型僵化)×免费资产(REB 回放日志=阶段分解原料;SMM 手部节点+obs_delta_indices 多帧=速度化原料;G1 URDF+双坐标系 EE+demo (action,obs)=延链 FK 原料;SGR conformal 机制=TTC 校准机;榜单 JSON=分诊先验)×接口(reset() 清零=STC episode 内生命周期;action 键集 pivot+gripper=hold 幂等性假设可验;单模型自部署=仲裁合规同 CAC/重逼近)×证据(F284 精确函数关系;CRISP 范式;PRM-as-a-Judge 方向背书;RayWrist 冻结 VLA×几何;RoboShadow 推理速度公平性之问)。四镜头全过:I-77/I-78/I-79;只过一两道被弃:硬件重构、视频级时空 WM、学习式感知补全主通道、PRM 评测期裁判、场景重排清路。
3. **词汇交叉**:
   - **指标体系**:保留 I-77 MTP(官方指标形式化+REB 阶段分解+分诊矩阵)。弃用:再造官方分数、teaser 校准(F264)、步骤分独立目标(step≡k_m×SR)、评测期指标博弈、PRM 学习式探针评测期在线裁判。理由:F284、F288、F267。
   - **时空推理**:保留 I-78 STC(解析轨迹预报+TTC 冲突窗+时机闸门)。弃用:视频级时空世界模型推演(算力+AnyWM/ActField/DFM-WAM 生态位)、学习式运动预期训练管线(Flow2Act 类)、CBF 连续安全滤波(CRISP 生态位,控制级)。理由:F289、F266、算力。
   - **可重构机构**:保留 I-79 AOK(attach 延链+双手模式库)。弃用:硬件级机构重构(平台固定+违规)、灵巧手/in-hand 族(平台无 dex 手)、模块化/蛇形/线驱机构(平台外)、RayWrist 类感知侧学习补全主通道(需训练+改输入)、场景重排清路(任务语义边界+失败风险)。理由:F290、平台约束。
   - **三词共振**:MTC-H=度·时·构决策三棱镜;MTP 纯离线 0 GPU·天,STC/AOK episode 内零训练单开关;主押注 I-78 STC,新品 P1×3。
4. **深化**:新增 I-77/I-78/I-79(见产物区 9.2);I-60 ETS 的 intrusion_predicted 升级为 TTC 版(ttc_conflict);I-62 CIA 增 C23(TTC 预测合理性:速度方差+预测年龄+遮挡时长);I-76 SGR 特征 x 增 ttc_min/hold_count(时机闸=SGR 在 TTC 维的第四实例);I-75 MFR 增延链事件重算与双手模式推演;I-65 SPG 增构型模式先验;I-71 REB 增时机扰动注入(手部轨迹脚本);I-49 增「度-时-构矩阵+八篇差异表」。活跃 64→**67**(P0 19/P1 45/P2 3;冻结 2)。
5. **修剪**:维持 R26–R33 全部弃用;新增弃用 7 条:硬件级机构重构/变体、灵巧手重定向与 in-hand 族、模块化/蛇形/线驱可重构机构、学习式感知侧补全适配器主通道(RayWrist 类)、视频级时空世界模型推演、PRM/进度模型作评测期在线裁判(列对比:PRM-as-a-Judge/Robo-Dopamine 2.0/2610.32776)、场景重排清路作为机构重构;「STC 时机闸合规定位」列待裁定(E82⑧,与 E82④ 同场裁定);冻结 I-22/I-27 维持;「步骤分早退闸」待裁定维持(E82⑥)。

## 1. 榜单复核(R34:数字零变化,函数形式+两簇解剖补刀)

8 家庭数字与 R33 逐位一致;specialist 空;相邻名次差 7/7<2.42pp。**本轮新解剖(F284)**:①**step_score=k_m×SR 逐模型精确成立**(256 项最大相对偏差≤0.052%;k_m:MolmoAct2 1.3131/WALL 1.3649/DreamZero 1.3584/Spirit-v1.5 1.3281/DM0 1.3489/PI-0.5 1.3421/GigaBrain-0 1.3053/GR00T N1.5 1.3707)——步骤分是「模型身份×成功率」的确定像,tie-break 第 2 序在提交时即被 k_m 预定,与行为无关(合成性第八项旁证);②corr(SR,dur)=0.003(pooled,修正 R33 的 0.10 口径)——时长与成功近零相关,无法用时长换分;③任务两簇:架构敏感簇 sd≥6.97(Hang the Cup 9.50/Remove Pinned Note 8.15/Place Photo Frames 7.80/Organize Stationery 7.71/Stack Bowls 7.58/Plug Charger 7.54/Color Arrangement 7.06/Zip Up 6.97)vs 协议天花板簇 sd≤3.62(Pick Out Battery 3.62/Fruit Basket Collection 3.14/Syringe Water Transfer 3.13/Store Earphones 2.51/Toolbox Storage 2.51)——**天花板簇上 8 家庭挤在 [16.2,30.0] 窄带,任何推理时增量都难兑现;架构敏感簇是推理时栈差异化主战场**;④top1 底 5 与 R33 一致(Disconnect Ethernet 21.29/Pick Out Battery 23.46/Unlock 23.52/Place Photo Frames 24.33/Organize Pencil Case 24.95)。五大瓶颈维持+R30–R33 补刀维持;R34 再补一刀:**8 家庭在「开发仪表/时机层/构型层」三格全部空白,且官方指标只有一个自由度——在 2.42pp 噪声里,没有内部高分辨率仪表的迭代就是盲调**。

## 2. 新增痛点(P-108~P-110,接 R33 的 P-1~P-107)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-108 官方指标单自由度,开发迭代无高分辨率仪表** | F284(step≡k_m×SR;dur⊥SR;7/7 名次差<噪声;两簇解剖)、F288(PRM-as-a-Judge「beyond binary success rates」) | 320 trial 平均 SR 的噪声 sd 2.42pp,任何单模块 +1~3pp 的真实增益都无法用官方信号导航;失败原因(感知/可达/夹持/运输/放置/干扰)无分解;GPU·天 分配靠直觉。需要:REB 回放阶段分解→失败首阶段直方图→模块归因分诊矩阵→按期望增益/成本排序的迭代队列+两簇分配律。 |
| **P-109 干扰是时间过程,防御却是空间快照:无时机决策层** | F287(人为干扰轴每任务 2/10)、F289(CRISP:障碍预报×首命令修正×策略不变;Flow2Act:运动预期)、F266(obs_delta_indices 多帧合法) | 人手进入-拂开-挪移是轨迹;现有栈(R33 SMM)能记住手在哪,不能决定「现在该不该动」:夹持临界段恰逢人手横穿→要么盲动被撞、要么全程僵住超时。需要:手部节点速度化→TTC 冲突窗→临界段判定→hold/yield 时机闸(conformal 校准阈值)。 |
| **P-110 attach 之后构型僵化:夹住什么都不会用,双手只有一种并行态** | F276(action 键集+双坐标系 EE)、F268(URDF+demo 先验)、F290(RayWrist 几何×冻结 VLA;RoboShadow 双手基准;灵巧手族平台外) | 工具/长物抓住后 EE 仍是夹爪几何:可达包络、碰撞代理、放置锚点全部错位;双手任务只有「两臂同抓」一态,无 handoff/hold-assist 模式;PWA 包络不随 attach 更新。需要:attach 事件→T_tip 延链→PWA/碰撞/MFR 重算+双手模式库(K≤4)。 |

## 3. 灵感词交叉(保留/弃用与理由)

- **指标体系**:保留 I-77 MTP(官方指标形式化+REB 阶段分解+模块归因分诊+两簇分配律)。弃用:再造官方分数/teaser 校准(F264)/步骤分独立目标(step≡k_m×SR 精确)/评测期指标博弈/PRM 学习式探针评测期在线裁判。理由:F284、F288、F267。
- **时空推理**:保留 I-78 STC(解析轨迹预报+TTC+时机闸门)。弃用:视频级时空 WM 推演、学习式运动预期训练管线(Flow2Act 类)、CBF 连续安全滤波(CRISP 生态位,控制级)。理由:F289、F266、算力。
- **可重构机构**:保留 I-79 AOK(attach 延链+双手模式库)。弃用:硬件级重构(平台固定+违规)、灵巧手/in-hand 族、模块化/蛇形/线驱机构(平台外)、RayWrist 类感知侧学习补全主通道、场景重排清路。理由:F290、平台约束。
- **三词共振**:MTC-H 度·时·构决策三棱镜;MTP 纯离线 0 GPU·天,STC/AOK episode 内零训练单开关;主押注 I-78 STC。

## 4. 新增假设(A104–A106,接 R33 的 A1–A103)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A104** | I-77 MTP:REB 回放日志上阶段分解可归因 ≥90% 失败 episode;按分诊排序的模块开启次序每 GPU·天 REB SR 增益 ≥ 随机次序 1.5×;0 GPU·天;纯离线零评测期行为 | 中(原料现成;但归因表先验需建) | E111 | 退「仅阶段分解不归因」→退「仅人工判读」 |
| **A105** | I-78 STC:REB 人为干扰轴变体上干扰轴 SR 相对升 ≥20%(绝对 ≥3pp);误 hold <5% chunk;非干扰轴 SR 变化 ≤0(无害性);TTC 阈值 conformal 校准覆盖落 [88%,92%];hold 幂等性在 REB 先行验证;关断=逐位一致 | 中(CRISP 范式背书+机制复用 SGR;但 hold 动作语义与外推失效未测) | E112 | 退「仅 TTC 事件不打闸」→退「仅临界段 hold」→关断 |
| **A106** | I-79 AOK:工具/双手任务子集 REB SR +≥1.5pp;延链误差界内保守拒绝不增失败;handoff 可行性一致率 ≥70%;模式数 K≤4 候选膨胀 <20%;关断=逐位一致 | 中(URDF+bbox 原料现成;但抓取偏移先验误差未测) | E113 | 退「仅延链 FK 不改候选」→退「仅 PWA 扩展」→关断 |

> 继承:A1–A103 按 R33 闸门继续;R34 只叠加 A104–A106。

## 5. 下轮计划(E111–E114 新增;E107–E110 与更早实验继续在飞;全部本地/离线/合成,不占真机)

1. **E111 指标金字塔与分诊矩阵(0 GPU·天)**:REB 回放日志→阶段分解(perceive/reach/grasp/transport/place/interference)→失败首阶段直方图→模块归因表→分诊矩阵;两簇任务(架构敏感/天花板)分配律入 I-49;归因-修复回放验证 ≥2 模块。
2. **E112 时机层审计(0.3 GPU·天)**:手部节点速度化(CV/Kalman,遮挡感知);TTC 冲突窗;hold 幂等性验证(pivot/gripper 不变→EE 不动);临界段(夹持/释放 ±ε_c)时机闸回放;干扰轴/非干扰轴/背景轴 SR;TTC conformal 校准(复用 SGR 机制);误 hold 率;延迟;关断差分。
3. **E113 构型层审计(0.2 GPU·天)**:T_tip 延链 FK 实现;误差界(e_tip=δ_obj+ℓ·δ_θ+δ_g)在线估计;PWA 延链+碰撞代理切换;工具/双手子集 REB 增益;双手模式库(single/dual/handoff/assist)可行性一致率;K 上限;关断差分。
4. **E114 度-时-构矩阵(0 GPU·天)**:8 teaser 家庭×{开发仪表/时机层/构型层}空白矩阵;与 CRISP/Flow2Act/ActField/PRM-as-a-Judge/Robo-Dopamine 2.0/2610.32776/RayWrist/RoboShadow 八篇差异表;进 I-49。
5. **E82 扩展**:规则册精读追加「⑧时机闸门 hold/yield 的合规定位:动作仲裁(同 CAC/重逼近)还是策略输出修改?⑨REB 离线分诊与指标仪表使用边界确认(纯离线,预判无争议,备案)」。
6. **继承**:E107–E110(SMM/MFR/SGR/REM 矩阵)与 E103–E106、E86–E102、E78–E85 继续,按原闸门。
7. **资源**:E111–E114 合计 **0.5 GPU·天**;STC/AOK 纯推理侧解析计算(毫秒级);两件默认关断,E112/E113+E82 双门后开;MTP 纯离线无合规面。

## 6. 本轮最大风险

**一句话**:①STC 手部速度外推在遮挡/急动下失效→误 hold 或漏 hold(预测置信门 C23+临界段宁 hold+退路链);②hold 幂等性若不成立(pivot 目标不变≠EE 不动:低层积分漂移),「不动点」前提坍塌(E112 先行验证,退「仅 TTC 事件」);③TTC 校准的 REB 失配与 R-SGR-1 同源(覆盖带监控 C22+τ 保守化+仅事件上报退路);④AOK 抓取偏移先验误差大(细长物抓点变化)→tip 误差超界(保守拒绝+仅平行抓取物体退路);⑤双手模式候选爆炸(K≤4+CAC 预算内);⑥「hold/yield 动作仲裁」若被裁定为策略输出修改,与 OCE 同命运(E82⑧ 统一裁定)。**可观测前兆**:E112 误 hold>5% 或 hold 幂等失败;E113 一致率<70%;E111 归因<90%。**退路链**:STC 退「仅事件」→「仅临界段」→关断;AOK 退「仅延链」→「仅 PWA」→关断;MTP 退「仅分解」→「仅人工」。所有新增单开关,主栈回 R33 原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F282 继承 R1–R33;本轮新增 **F283–F291(检索日期 2026-12-10)**:
  - **F283 官网首页复核**:https://unibot.unitree.com/(经 r.jina.ai)——本次渲染仅得 SPA 外壳:榜单表为空+「即将发布」,未见 8 条 teaser 数字(与 R32/R33 渲染结果不同,记为渲染管线波动);页面结构(赛事愿景 4 条/联系区块/Coming Soon)维持;榜单数字以 F284 leaderboard_data.json 为准。
  - **F284 leaderboard_data.json 全量复核+新解剖**(https://r.jina.ai/https://unibot.unitree.com/leaderboard_data.json;HTTP 头 Published-Time: Thu, 08 Oct 2026 15:35:03 GMT;与 R33 逐位一致:models=8 全部 is_multitask=true、specialist=[]、tasks=32):**本轮新解剖三项**——①**step_score=k_m×SR 逐模型精确成立**:256 个 (model,task) 点上 step/sr 的每模型最大相对偏差≤0.052%,k_m=MolmoAct2 1.3131/WALL-OSS-0.5 1.3649/DreamZero 1.3584/Spirit-v1.5 1.3281/DM0 1.3489/PI-0.5 1.3421/GigaBrain-0 1.3053/GR00T N1.5 1.3707——步骤分是「模型身份×成功率」的确定像(合成性第八项旁证);②pooled corr(SR,step)=0.9977、corr(SR,dur)=**0.003**(修正 R33 的 0.10 口径)——时长与成功近零相关;③相邻名次差(1.2/0.6/2.0/2.4/0.7/0.2/2.1)**7/7 全部<二项噪声 sd≈2.42pp**(修正 R33 的 6/7:精确算术 2.4<2.42);④**任务两簇**:架构敏感簇(模型间 sd)Hang the Cup 9.50/Remove Pinned Note 8.15/Place Photo Frames 7.80/Organize Stationery 7.71/Stack Bowls 7.58/Plug Charger 7.54/Color Arrangement 7.06/Zip Up 6.97 vs 协议天花板簇 Pick Out Battery 3.62/Fruit Basket Collection 3.14/Syringe Water Transfer 3.13/Store Earphones 2.51/Toolbox Storage 2.51(全部 8 家庭挤在 [16.2,30.0] 窄带);⑤top1 底 5/顶 5 与 R33 F274 一致。R33 的 320 总评测/2.42pp/13.7pp 单任务/三元噪声维持。
  - **F285 GitHub 复核**:https://api.github.com/repos/unitreerobotics/unibot_submission——仍 2 commits(2026-07-10 first commit;2026-08-21 "version 2, support observation-based frame-skipping stacking, image scaling at t…"),pushed_at 2026-08-21T14:23:53Z、updated_at 2026-10-11T08:04:12Z(仅元数据)、stars=7;README raw 逐字复核:control_space joint/ee 互斥单选、obs_delta_indices 双职能(键决定发送哪些观测+值声明时间堆叠)、4 相机+language+lower_body[15]+双臂 ee_pose_gripper_base[6]+双 gripper[1]、reset() "Clear per-episode state" 维持——F276 全部维持。
  - **F286 HF 复核**:https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset 32 项(lastUpdated 2026-09-11T08:31:57Z);作者全量数据集 409、G1_* 394——与 R33 F278 逐位一致。
  - **F287 英文手册复核**(https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh,经 r.jina.ai,节选):单模型全 32 任务、混用禁止、架构不限(World Models/VLAs 均可)、自部署("platform only makes remote API calls")、Generalist 唯一计分、tie-break(总平均成功率→步骤分→早提交)逐字一致;**关键新明文:「Each task is executed 10 times independently… The 10 runs include the following 5 generalization types, each appearing twice」——R33 的「5 轴×2」分解假设升格为手册明文;每轴恰 2/10 trial,单轴≈总评测 10% 权重(干扰+人为干扰两轴合计≈20%)**;「An unscored single-task testing channel is also available」明文维持;轴枚举仍在登录墙 wiki(https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg)。
  - **F288 指标/进程评测族(2026-08~10,组织方/训练侧为主)**:①**PRM-as-a-Judge 1.5 https://arxiv.org/abs/2608.14284(2026-08-14)**——「Fine-grained robotic evaluation matters…going beyond binary success rates and rule-based process scores」:rollout 视频→密集进度曲线→多细粒度指标(失败侧进度/回撤后恢复/成功侧执行质量)——**「超越二元 SR 的进程指标」方向背书;其是基准组织方 VLM 工具,MTP 差分:参赛方内部、REB 回放、模块归因分诊、0 GPU·天**;②Robo-Dopamine 2.0 2608.15680(2026-08-16)——history-conditioned+OOD-aware PRM,RL 训练侧奖励,生态位不同;③Predictive Long-Horizon Progress Modeling 2610.32776(2026-10-23)——VLM 子任务分解+加权动作分的统一进度规范——阶段/子任务分解指标方向已基准化(训练/评测组织侧);④OGPO 2610.12914(2026-10-09)——Offline Goal-conditioned PO for Recoverable VLAs(recoverable 概念旁证)。
  - **F289 时机/预报族(2026-11~12)**:①**CRISP(Beyond the Executed Prefix)https://arxiv.org/abs/2612.13380(2026-12-08)**——「controller-conditioned motion predictions over the complete remaining chunk are aligned with **obstacle forecasts** to jointly optimize the chunk against predicted risk. A CBF safety filter processes the **first corrected command**, leaving the **policy unchanged**. With frozen FastWAM **in simulation**」——**「chunk 后缀×障碍预报×首命令修正×策略不变」范式背书;其用学习 WM(FastWAM)+CBF+仿真,STC 差分:零训练解析外推+真机 G1+时机闸(hold/yield 离散决策)+conformal 校准 TTC**;②Flow2Act 2611.39834(2026-11-29)——「Successful manipulation requires…anticipating how scene points will move during interaction」:几何接地运动预期条件化动作生成(learnable future queries+冻结几何教师蒸馏,训练级)——运动预期重要性背书;③ActField 2611.30659(2026-11-23)——连续时间动作条件向量场 JEPA WM(训练);④M-WAM 2611.37674(运动中心 WAM);⑤DFM-WAM 2611.39651(离散流匹配 WAM);⑥Spatiotemporal Code World Model 2612.10326(2026-12-07);⑦Robo3DSG 2612.09378(2026-12-06,VLA 空间理解基准)。
  - **F290 构型/机构族(2026-11~12)**:①**RayWrist https://arxiv.org/abs/2612.14342(2026-12-09)**——「learned adapter that completes missing wrist features while keeping the pretrained visual encoder and policy frozen. **Robot-camera geometry** selects a tool-centered crop…in a **tool-frame grid**」——**「几何引导×冻结 VLA」可行性背书;其是感知侧学习适配器(需训练+改策略输入),AOK 差分:动作侧解析重构、零训练、不碰输入**;②DiscoFlow 2612.10500(2026-12-07,双手解耦流匹配,训练);③**RoboShadow 2612.09980(2026-12-06)**——真实双臂工作台的校准仿真影子基准;点名「are policies with very different inference speeds compared fairly?」——推理速度公平性之问与 R-Grid 延迟台账呼应;④DexCoRe 2612.14623/ViTacDex 2612.12760/DexMimicAnything 2611.39288(灵巧手 in-hand 族,G1 二指夹爪平台外);⑤Q10 检索(end-effector×reconfiguration)命中全在微机器人/外骨骼/线驱平台(2609.25639 等)——**硬件级可重构机构在类人形桌面操作语境无生态位,AOK 是唯一平台内落点**。
  - **F291 榜单家族锚定补充**:榜单全名 Spirit-v1.5/GR00T N1.5 带版本号;Spirit 仍无 arXiv 条目(检索口径 2026-12-10);其余七家庭锚定维持 F282。
- **内部事实**:I-77 MTP 的四层金字塔/归因表/分诊矩阵;I-78 STC 的速度化/TTC 冲突窗/临界段/hold-yield 语义;I-79 AOK 的 T_tip 延链/误差界/双手模式库;C23。均为**内部构造**。**内部初判**:STC 速度化 <0.5ms/chunk+TTC <0.3ms/plan;AOK 延链 <1ms(事件驱动)+模式选择 <0.5ms;MTP 纯离线;STC/AOK 默认关断,E112/E113+E82 双门后开;最终以 E82 规则册人工精读为唯一裁定。
- **工作假设更新**:①官方指标三元组只有 avg SR 一个自由度(step≡k_m×SR 精确、dur⊥SR),开发必须用内部高分辨率仪表;②任务两簇(架构敏感/协议天花板)是 GPU·天 分配的一级先验;③干扰轴的正确防御是「轨迹预报×时机决策」,不是更强的当帧感知;④attach 后的正确几何是「延链 FK」,正确协调是「显式双手模式库」;⑤所有新增零训练、episode 内生命周期、单开关;⑥hold 动作的幂等性(pivot/gripper 不变→EE 不动)是 STC 无害性的前提,必须先在 REB 验证;⑦teaser 合成性证据维持八项旁证,禁止校准(F264 维持)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R33;本轮记 **R34**。
- **计数**:R33 活跃 64(P0 19/P1 42/P2 3);R34 新增 **I-77 MTP(P1)、I-78 STC(P1)、I-79 AOK(P1)**;活跃 **67**(P0 19/P1 45/P2 3);冻结 **2**(I-22/I-27);新增弃用 7 条(硬件级机构重构/变体、灵巧手重定向与 in-hand 族、模块化/蛇形/线驱可重构机构、学习式感知侧补全适配器主通道【RayWrist 类】、视频级时空世界模型推演、PRM/进度模型作评测期在线裁判【列对比:PRM-as-a-Judge/Robo-Dopamine 2.0/2610.32776】、场景重排清路作为机构重构);待裁定 2 条(步骤分早退闸 E82⑥ 维持;时机闸合规定位 E82⑧ 新增)。
- **主线演进**:R17 最难 5 厘米→…→R30 VER-H→R31 WIO-H→R32 ZOM-H→R33 REM-H→R34 **MTC-H 度·时·构决策三棱镜(Metric-pyramid × Timing × Configuration)**(第十八层)。全部正交叠加,单开关可回退。

## 1. 算法名称

**MTC-H:Metric-pyramid × SpatioTemporal-timing × Configuration(度-时-构决策三棱镜)**
- **I-77 MTP(Metric-Target Pyramid & Task Triage,指标金字塔与任务分诊,P1,本轮新增)**:四层指标体系:L0 官方层(avg SR 唯一自由度;step≡k_m×SR 提交时预定;dur⊥SR);L1 轴级(REB 上 Φ[B_axis] 加权分轴 SR,内部高样本数);L2 阶段级(episode→阶段向量 (perceive,reach,grasp,transport,place,interference),失败首阶段 f(e));L3 归因级(失败首阶段→模块集映射→分诊矩阵);输出=按期望增益/成本排序的迭代队列+两簇分配律(架构敏感簇优先/天花板簇冻结)。纯离线,零评测期行为,单开关 `mtp.enabled`(仅影响离线决策)。
- **I-78 STC(SpatioTemporal Conflict forecaster & Timing gate,时空冲突预告与时机闸门,P1,本轮新增)**:SMM 手部节点速度化(CV/Kalman,遮挡感知,C23 合理性门)→EE 计划轨迹(MFR FK)与手部预报的 (x,t) 扫掠相交→TTC 冲突窗→临界段判定(夹持/释放事件 ±ε_c)→时机闸:critical∧TTC<τ_hold→hold(pivot/gripper 保持,不动点假设 D-hold);非 critical∧TTC<τ_yield→yield(回安全位姿,窗口过→重逼近,复用 SGR 机制);τ_hold/τ_yield 由 REB 干扰脚本轴 conformal 校准(1−α=0.90)离线固化。ETS `intrusion_predicted` 升级 `ttc_conflict`;SGR 特征 x+=(ttc_min,hold_count)。单开关 `stc.enabled`。
- **I-79 AOK(Attached-Object Kinematics & bimanual configuration,抓取物构型重构与双手构型,P1,本轮新增)**:①延链:attach 事件→T_tip=T_ee⊕T_obj(p)(抓取偏移由 demo 检索 top-m 先验:物体 bbox 主轴+接近方向,不确定度 δ_g)→PWA 可达包络延链(ℓ 沿抓取轴)+碰撞代理切换(夹爪盒→物体 bbox 随 T_tip)+放置锚点重挂 T_tip;误差界 e_tip=δ_obj+ℓ·δ_θ+δ_g,放置放行门 margin>e_tip(保守方向);②双手模式库 M={single_L,single_R,dual_parallel,handoff,hold_assist},handoff 可行性=双臂可达交集+MFR 时序推演,hold_assist=一臂稳定容器(接触代理)+另一臂操作;模式作为 SPG 候选先验与 φ 特征(K≤4,CAC 预算内)。单开关 `aok.enabled`。
- **升级项(不重复计数)**:I-60 ETS 事件源升级 1(ttc_conflict,替换/增强 intrusion_predicted,合计仍记 +5 口径外升级);I-62 CIA 增 C23(TTC 预测合理性:|v| 上界/预测年龄/遮挡时长三拒绝门);I-76 SGR 特征扩展(ttc_min/hold_count)与时机闸(第四闸门=SGR 在 TTC 维实例);I-75 MFR 增延链事件重算与双手模式推演;I-65 SPG 增构型模式先验;I-71 REB 增时机扰动注入(手部轨迹脚本库);I-49 增「度-时-构矩阵+八篇差异表」。
- **方法 0/1/2 维持**:IM-4 四镜头矩阵;PEV→TCE-2;SRS 维持。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63/I-64/I-65/I-66/I-67/I-68/I-69/I-71/I-72/I-73/I-74/I-75/I-76/I-77/I-78/I-79;P2=I-70;L1 快权重与硬门控仍冻结(E82 唯一放行口);I-78/I-79 默认关断双门后开,I-77 纯离线无合规面。

## 2. 核心思想(十二句)

1. **官方指标只有一个自由度**:step_score=k_m×SR 逐模型精确成立(256 点最大偏差 0.052%),dur⊥SR(0.003)——三元组退化为标量 avg SR,且相邻名次差 7/7 淹没在 2.42pp 二项噪声里;**在噪声里盲调等于掷硬币,开发必须用内部高分辨率仪表**(F284)。
2. **PRM-as-a-Judge 1.5(2608.14284)给了方向背书:超越二元成功率的密集进程指标**(失败侧进度/回撤恢复/成功侧质量),2610.32776 给了子任务分解+加权动作分的规范——但它们是组织方/训练侧工具;**参赛方内部的「REB 回放阶段分解→失败首阶段→模块归因」分诊矩阵空着**,它决定 0.5 GPU·天 花在哪(F288)。
3. **任务两簇是分配律**:天花板簇(5 任务 sd≤3.62)8 家庭挤在窄带,换架构不动分,冻结投入;架构敏感簇(Hang the Cup sd 9.50 等 8 任务)是推理时栈差异化主战场——MTP 把这条先验写进迭代队列(F284)。
4. **干扰是时间过程,防御却是空间快照**:8 家庭+现有栈(含 R33 SMM)只有「手在哪」,没有「现在该不该动」;夹持临界段恰逢人手横穿是干扰轴的核心失败模式,而每任务 2/10 trial 的干扰轴权重已由手册明文坐实(F287)。
5. **CRISP(2612.13380)证明 2026-12 前沿范式=「chunk 后缀预测×障碍预报×只修正首命令×策略不变」**——但它用学习 WM(FastWAM)+CBF+仿真;Flow2Act(2611.39834)证明运动预期是操作关键——但训练级;**零训练解析外推+TTC 冲突窗+离散时机闸(hold/yield)+conformal 校准 TTC 的组合空着**(F289)。
6. **STC 的无害性来自两个不变性**:hold 动作的幂等性(pivot/gripper 不变→EE 不动,不动点假设 D-hold,E112 先行验证)+冲突预报的保守方向(临界段宁 hold;误 hold 代价=步数,漏 hold 代价=失败)——与 SGR 重逼近同族,都是「不动策略权重的动作仲裁」。
7. **可重构机构的唯一平台内落点是动作侧**:G1+二指夹爪固定,灵巧手族与模块机构全部平台外(F290);RayWrist(2612.14342)证明「几何引导×冻结 VLA」可行但属感知侧学习适配器;**attach 后的运动学延链(工具尖端坐标系)是「抓到工具=长出末端」的零训练实现**。
8. **双手协调的构型维度被现有栈忽略**:single/dual-parallel/handoff/hold-assist 是四种机构构型,现有候选生成只有一种隐式并行态;RoboShadow(2612.09980)双手基准与 DiscoFlow 双手训练族都说明该维度已成熟到可基准化,而推理时模式选择空着(F290)。
9. **三词共振 = 决策三棱镜**:同一候选动作上的三个正交问题——值不值得做(度:MTP 分诊)、何时做(时:STC 时机闸)、用什么构型做(构:AOK 模式);数据流:MTP(离线)定开关配额→STC 消费 SMM 速度化手部节点+MFR 轨迹→TTC→时机闸+ETS+SGR 特征;AOK 消费 attach 事件→延链→MFR/PWA/SPG 重算——一条链,不是三个补丁。
10. **与既有层正交**:REM-H 管「看不见的状态→证据」(地图→预演→校准成功率),MTC-H 管「证据之上的决策三问」;ZOM-H 管时间尺度(评测前→episode 内→chunk 级),STC 是它在干扰轴上的决策实例;WIO-H 管动作是什么,AOK 管用什么构型执行。
11. **六层栈合体**:R28 RSM+R29 SPG/CAC+R30 VVS/VIM+R31 TIG/PWA/HIP+R32 ZSE/OCE/MOB+R33 SMM/MFR/SGR+R34 MTP/STC/AOK;全部推理时(除 MTP 离线)、单模型、零训练、L0、可单开关;主押注移至 I-78 STC。
12. **修剪即聚焦**:硬件重构/灵巧手/模块机构/视频级时空 WM/学习式感知补全/PRM 评测期裁判/场景重排——七条弃用,0.5 GPU·天 押在 E112/E113 两个可证伪回放+E111 纯离线分诊上。

## 3. 形式化定义

### 定义 40(I-77:指标金字塔与任务分诊 MTP)

**L0 官方层**:J=(1/32)Σ_t SR_t(唯一自由度);step≡k_m×SR(提交时预定);dur⊥SR——**任何「优化步骤分/时长」的策略都是伪目标**。
**L1 轴级**:REB 上按 Φ[B_axis] 加权分轴 SR(内部高样本数;官方每轴仅 2 trial 三元噪声不可用)。
**L2 阶段级**:episode e→阶段向量 s(e)=(perceive,reach,grasp,transport,place,interference)∈{0,1}^6,各阶段判定:perceive=TIG 接地正确∧目标可见;reach=EE 到达 PWA 内目标邻域;grasp=夹持事件成功∧无滑移(OCE 残差界内);transport=全程无碰撞代理违例∧目标未丢失(SMM);place=释放点在 n_goal 容差内;interference=干扰/人为干扰 trial 的最终成败;失败首阶段 f(e)=min{i:s_i=0}。
**L3 归因级**:映射 M:s→{模块集},perceive→{TIG,SMM};reach→{PWA,HIP};grasp→{OCE,MOB,HIP};transport→{SMM,C21,ETS};place→{AOK,Π_M};interference→{STC,SGR};归因先验由 demo 回放与注入实验(E101/E112/E113)标定 P(m 修复 s)。
**分诊输出**:priority(m)=Σ_s P(f=s)·P(m 修复 s)·P(s 可修)/cost(m);两簇分配律:任务按模型间 σ 分簇,σ≥6.97(架构敏感)优先,σ≤3.62(天花板)冻结投入。
**合规**:纯离线、零评测期行为、零自评上报;单开关 `mtp.enabled`。

### 定义 41(I-78:时空冲突预告与时机闸门 STC)

**速度化**:对 n_hand 轨迹 {(p_i,t_i)}(obs_delta_indices 合法多帧)拟合 CV/Kalman (v̂,Σ_v);遮挡期过程噪声↑;**C23 拒绝门**:|v̂|>v_max 或预测年龄>τ_age 或连续遮挡>τ_occ→冻结预报,退化为位置级 intrusion_predicted(R32 行为)。
**预报**:p̂(t+Δ)=p̂+v̂·Δ,Δ∈[0,H],H=1.0s;EE 计划轨迹 q(t+Δ) 来自 MFR FK(R33)。
**冲突**:C(Δ)=1[‖q(t+Δ)−p̂(t+Δ)‖<ρ_c];冲突窗 W=[t_in,t_out];TTC=min{Δ:C(Δ)=1}(无冲突→TTC=∞)。
**临界段**:W 与 grasp/release 事件时刻 ±ε_c 相交→critical(临界段内被撞=必败;非临界段被撞=可重逼近恢复)。
**时机闸**(离散决策,非连续 CBF):
- hold:critical∧TTC<τ_hold→动作仲裁保持(pivot 目标与夹爪均不变;**不动点假设 D-hold:低层控制器下该输出使 EE 位姿不变**,E112 先行验证);
- yield:非 critical∧TTC<τ_yield→回安全位姿,窗口过后重逼近(复用 SGR 失败闸机制,不动策略权重、不 reset);
- 其余→放行(R33 原行为)。
**校准**:REB 干扰脚本轴(手部轨迹脚本库)上对 (ttc_min,hold/yield 结果) 分轴 split conformal,目标覆盖 1−α=0.90→τ_hold/τ_yield 离线固化,评测期只读。
**接线**:ETS `intrusion_predicted`→`ttc_conflict`(带 TTC 值);SGR 特征 x+=(ttc_min,hold_count);C21 增速度合理性监控。单开关 `stc.enabled`。

### 定义 42(I-79:抓取物构型重构与双手构型 AOK)

**延链**:attach 事件→T_tip=T_ee⊕T_obj(p);T_obj(p) 由 demo 检索 top-m 的抓取偏移先验(物体 bbox 主轴∩接近方向),不确定度 δ_g;误差界 **e_tip=δ_obj+ℓ·δ_θ+δ_g**(ℓ=|T_tip−T_ee|,δ_θ=腕部姿态误差由 SMM 置信与关节噪声界);**放置放行门:margin(place)>e_tip 才放行,否则保守拒绝(候选降权,复用 SGR 候选闸)**。
**重算**:PWA 可达包络延链(沿抓取轴加 ℓ);碰撞代理:夹爪盒→物体 bbox(姿态随 T_tip);MFR 事件集(reach/collide/grasp/place)全部按延链几何重算(R33 定义 38 不变,状态换成延链)。
**双手模式库**:M={single_L,single_R,dual_parallel,handoff,hold_assist};handoff 可行性=双臂可达交集非空∧MFR 时序推演(arm A 持有期间 arm B 逼近:无碰撞∧可达);hold_assist=一臂对容器施加接触代理(法向支撑,力不建模、只几何保持)∧另一臂操作可达;模式作为 SPG 候选生成先验(按任务族先验排序)与 φ 特征 mode_feasible(K≤4,CAC 预算内,候选膨胀 <20%)。
**接线**:SPG 候选先验;I-56 打分 φ 增 mode_feasible(w_aok 有界≤总分 10%);Π_M 目标锚定 T_tip。单开关 `aok.enabled`。

### 定义 19-R34 扩展(I-62 CIA 新检查项)

- **C23 TTC 预测合理性**:|v̂|>v_max(0.8×人手极限)或预测年龄>τ_age 或连续遮挡>τ_occ→冻结预报降级;TTC 事件误报率入 HIL-T 台账;并入 E85 回归与 E112 闸门。

**性质**:C23=「预报不能制造新风险」的必要条件;C21(地图一致性)/C22(校准覆盖)维持。

## 4. 算法步骤

### 离线阶段(增量,接 R33 D32–D35)

```
D36 MTP 金字塔与分诊矩阵(0 GPU·天,E111):
    REB 回放日志→阶段分解→失败首阶段直方图→归因表标定→分诊矩阵+两簇分配律→I-49
D37 STC 时机层构建与审计(0.3 GPU·天,E112):
    手部速度化(CV/Kalman+遮挡感知);TTC 冲突窗;hold 幂等性验证;
    临界段时机闸回放;TTC conformal 校准(τ_hold/τ_yield 离线固化);C23;关断差分
D38 AOK 构型层构建与审计(0.2 GPU·天,E113):
    T_tip 延链 FK;e_tip 在线估计;PWA 延链+碰撞代理切换;
    双手模式库可行性;工具/双手子集 REB 增益;K 上限;关断差分
D39 度-时-构矩阵(0 GPU·天,E114):8 家庭×3 格空白矩阵+八篇差异表→I-49
```

### 在线阶段(t34_reset + 每 chunk t34_step——只在四处增行)

```
def t34_step(obs, srv):
    ... (R33 全部原样:S3D/BCP/CDS/RSM/AOM/R29/R30/R31/R32/R33 全链:
         .../SMM 更新/MFR 预演/map_divergence/SGR 失败闸/…) ...

    # ---- I-78-新1:手部节点速度化(TTC 底座;默认关)----
    if stc.enabled and srv.map.has('n_hand'):
        srv.map.hand_velocity(obs)               # CV/Kalman;<0.5ms;C23 拒绝门
    # ---- I-78-新2:TTC 冲突窗与时机闸(默认关)----
    if stc.enabled and srv.mfr_plan is not None:
        ttc, win = srv.stc.conflict(srv.map, srv.mfr_plan)   # <0.3ms
        if ttc is not None and ttc < INF:
            ets.emit('ttc_conflict', ttc)
            if srv.stc.critical(win) and ttc < srv.sgr.tau_hold:
                srv.arbiter.hold()               # pivot/gripper 保持;不动点 D-hold
            elif ttc < srv.sgr.tau_yield:
                srv.arbiter.yield_()             # 回安全位姿;窗口过→重逼近(SGR 机制)
    # ---- I-79-新3:attach 延链(事件驱动;默认关)----
    if aok.enabled and srv.grasp_event:
        srv.aok.extend(srv.map)                  # T_tip 延链;<1ms;PWA/碰撞/MFR 重算
    # ---- I-79-新4:双手模式选择(bimanual 相位;默认关)----
    if aok.enabled and srv.phase == 'bimanual':
        srv.aok.select_mode(srv.map, srv.cand_top)   # K≤4;<0.5ms;SPG 先验+φ
    # 候选闸扩展:margin(place) ≤ e_tip 的候选降权(保守拒绝,SGR 候选闸复用)
    ... (下游同 R33:I-56 打分(+φ/−候选闸)→Π_M→I-58→CDS/SHD→EFE→执行→
         map_divergence→SGR 失败闸→I-66 VVS 异步→R-Grid 端口) ...
    return chunk
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.stc=None, srv.aok=None(R33 的 map/sgr/Phi/oce/mob 全部保留)
# HIL-T 台账增列:stc_v_ms, ttc_min_hist, ttc_hold_hits, ttc_yield_hits,
#   stc_false_hold, dhold_drift_max, aok_extend_ms, aok_mode_dist,
#   aok_reject_cnt, cand_inflation
# 线程安全:STC/AOK 均主线程同步计算(无新线程);阈值只读
# 离线:MTP 全流程 0 GPU·天,纯日志分析;分诊矩阵版本化入 I-49 报告
```

**叠加次序**:`reset: S3D→TIG→RSM 谓词→Φ 装载→OCE/MOB 清零→SMM 初始化→SGR 阈值只读装载→STC/AOK 状态清零`;`step: S3D→BCP 相位/角色→I-64 谓词→I-70 HIP 读数→I-69 可达检查→I-60 事件调度→I-63 AOM→I-67 VIM(MOB 融合)→SMM 更新(+STC 速度化)→I-65 SPG(ρ_eff+pivot_fix+oce 修正+模式先验)→MFR 预演(延链几何)→CAC→I-56 打分(+φ/−候选闸+保守拒绝)→Π_M 投影→I-58 填充→CDS/SHD→EFE→执行→map_divergence→SGR 失败闸→STC 时机闸→I-66 VVS 异步→R-Grid 端口`

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| STC 速度化 | <0.5ms/chunk | CV/Kalman;obs_delta_indices 多帧合法输入;C23 拒绝门 |
| STC 冲突/TTC | <0.3ms/plan | 扫掠相交解析解;只对当前 top-1 计划 |
| AOK 延链 | <1ms(事件驱动) | attach 触发;FK+包络平移+代理切换 |
| AOK 模式选择 | <0.5ms | K≤4 可行性查表;CAC 预算内 |
| MTP | 0(纯离线) | 日志分析;评测期零参与 |
| E111–E114 | 0.5 GPU·天 | E112 0.3+E113 0.2;E111/E114 为 0 |
| 总延迟增量预算 | 关键路径 ~1.3ms | hold/yield 为离散仲裁零连续开销;HIL-T 验证 p95/超时率不升 |

**实时性证书**:STC/AOK 全部主线程同步小计算;单开关;关断=逐位回到 R33 栈(差分测试保证);评测期零自评、零阈值更新、零跨 episode 状态;hold/yield 是离散动作仲裁,不引入连续控制回路。

## 6. 正确性论证(命题+论证+实测门)

- **命题 93(分诊的增益引导性)**:若阶段事件单调(f(e) 定义良好)且归因表查全率 P(m 修复 s)≥ρ,则按 priority(m) 贪心分配的每 GPU·天 期望 SR 增益 ≥ ρ×(随机次序增益)×(簇加权因子);两簇分配律进一步剔除天花板簇的无效投入。**可证伪形式**:E111 中归因 <90%,或分诊次序增益 <1.5× 随机次序 → 退「仅阶段分解」→「仅人工判读」。**实测门 E111。**
- **命题 94(时机闸门的无害下界)**:若 D-hold 成立(hold 输出是低层不动点),且冲突预报器在非干扰 trial 的误 hold 率 <ε_h(每 episode 步数代价有界),则启用 STC 后非干扰轴期望 SR 变化 ≥−ε_h·c_step≈0;干扰轴期望增益 ≥ r_pred·P(干扰可恢复)−c_miss·P(漏报),其中 r_pred 为预报查全率;τ_hold/τ_yield 的 conformal 校准给出覆盖 ≥1−α−O(1/n)。**可证伪形式**:E112 中 hold 幂等失败(dhold_drift 超界),或误 hold>5%,或干扰轴增益 <3pp,或覆盖越带 → 退「仅 TTC 事件」→「仅临界段 hold」→关断。**实测门 E112。**
- **命题 95(延链误差的保守拒绝)**:若 e_tip=δ_obj+ℓ·δ_θ+δ_g 为工具尖端位姿误差的上界估计,且仅当 margin(place)>e_tip 才放行,则延链误差导致的放置失败率不高于无延链基线(保守方向,以拒绝换安全);模式数 K≤4 且可行性检查先于生成→候选膨胀有界(<20%),CAC 预算不被击穿。**可证伪形式**:E113 中工具/双手子集增益 <+1.5pp,或保守拒绝反而增加失败,或候选膨胀 >20% → 退「仅延链 FK」→「仅 PWA 扩展」→关断。**实测门 E113。**
- **命题 90–92(R33,继承)+命题 79–91 继承**:全部维持;命题 91 的 MFR 延链重算服从同一保守过估假设。

## 7. 实验设计(E111–E114 新增;E107–E110 与 E103–E106、E86–E102、E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E111 | **指标金字塔与分诊矩阵(0 GPU·天)** | REB 回放日志→L2 阶段分解→失败首阶段直方图→L3 归因表(demo 回放+注入标定)→分诊矩阵;两簇分配律;归因-修复回放验证(≥2 模块定向开启 vs 随机次序) | 归因 ≥90%(A104);分诊次序增益 ≥1.5× 随机;失败→仅阶段分解→仅人工判读 |
| E112 | **时机层审计(0.3 GPU·天)** | 手部速度化(遮挡感知);TTC 冲突窗;**hold 幂等性先行验证**(pivot/gripper 不变→EE 漂移 dhold_drift);临界段时机闸回放(REB 干扰脚本轴);干扰/非干扰/背景轴 SR;TTC 分轴 conformal(τ_hold/τ_yield);误 hold 率;延迟;C23;关断差分 | 干扰轴 SR 相对升 ≥20%(A105);误 hold <5%;非干扰轴 ΔSR≤0;覆盖落 [88%,92%];失败→仅事件→仅临界段→关断 |
| E113 | **构型层审计(0.2 GPU·天)** | T_tip 延链 FK;e_tip 在线估计;PWA 延链+碰撞代理切换+MFR 重算;双手模式库可行性一致率;工具/双手子集 REB 增益;K≤4 膨胀;关断差分 | 子集 SR +≥1.5pp(A106);handoff 一致率 ≥70%;候选膨胀 <20%;保守拒绝不增失败;失败→仅延链→仅 PWA→关断 |
| E114 | **度-时-构矩阵(0 GPU·天)** | 8 teaser 家庭×{开发仪表/时机层/构型层}空白矩阵;与 CRISP/Flow2Act/ActField/PRM-as-a-Judge 1.5/Robo-Dopamine 2.0/2610.32776/RayWrist/RoboShadow 八篇差异表;进 I-49 | 识别 ≥2 个有外部锚的系统层空白;明确「组织方 PRM vs 参赛方回放分诊」「学习 WM+CBF vs 零训练解析+时机闸」「感知侧学习补全 vs 动作侧解析延链」三分工;无 GPU |
| E82 扩展 | 规则册人工精读(追加) | 条款⑧时机闸 hold/yield 合规定位(动作仲裁 vs 策略输出修改);⑨REB 离线分诊/指标仪表边界备案;与 R27–R33 清单合并一次读完 | 输出 STC 时机闸 开/关判定;任何禁止表述→对应件退离线或关断 |
| 继承 | E107–E110/E103–E106/E99–E102/E86–E98/E78–E85 | R33 的 SMM/MFR/SGR/REM 矩阵与更早实验继续 | 按原闸门;R34 不重复 |

> E111–E114 合计 **0.5 GPU·天**;与 R27–R33 在飞实验共享基建(REB/手部脚本扰动/HIL-T 台账/差分测试框架);STC/AOK 默认关,各自 E 门+E82 双门后开;MTP 纯离线先行。

## 8. 风险登记簿 v34(增量,继承 R33)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-STC-1 外推失效:遮挡/急动下手部速度漂移** | 误 hold(浪费步数)或漏 hold(失败) | C23 三拒绝门(速度上界/预测年龄/遮挡时长);临界段宁 hold 的保守方向;冻结预报退化位置级;退「仅事件」→「仅临界段」→关断 |
| **R-STC-2 hold 不动点不成立:低层积分漂移** | 「无害下界」前提坍塌 | D-hold 在 E112 先行验证(dhold_drift 界);不成立→退「仅 TTC 事件上报不打闸」 |
| **R-STC-3 REB 失配:TTC 校准分布≠真机干扰分布** | 覆盖保证失效,τ 错触发 | 与 R-SGR-1 同源;分轴校准+C22 覆盖带监控+τ 保守化;退「仅事件上报」 |
| **R-AOK-1 抓取偏移先验误差:细长物抓点变化大** | tip 误差超界,放置错位 | e_tip 在线估计+margin>e_tip 放行门(保守拒绝);退「仅平行抓取物体」→「仅 PWA 扩展」 |
| **R-AOK-2 候选爆炸:双手模式组合** | CAC 预算击穿,延迟上升 | K≤4 硬上限;可行性检查先于生成;候选膨胀 <20% 实测门 |
| **R-MTP-1 REB 失配:分诊矩阵误导迭代** | GPU·天 错配 | 分诊只排序不定量承诺;「回放-真机增益比」入 I-49;纯离线无合规面 |
| **R-RULE-2 时机闸合规:hold/yield 被判策略输出修改** | STC 塌方 | E82⑧ 人工精读唯一裁定;与 CAC/重逼近同类仲裁的论证备案;默认关断 |
| **R-RULE-1 合规性(继承+扩展)** | 在线机制被判违规 | E82 统一裁定;全部默认关;MTP/REB 纯离线可先行 |
| **R-HEAD-1 teaser 指标合成(维持,八项证据)** | 校准失真 | F264/F284 维持;teaser 罚项维持 |
| **R-SMM/MFR/SGR/ZOM/OCE/MOB/ZSE(R32/R33 继承)+更早登记项** | 继承不变 | 继承不变;I-77/I-78/I-79 均整项可关断 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-76**:R1–R33 明细继承;**I-77/I-78/I-79 本轮新增**;I-60/I-62/I-65/I-71/I-75/I-76/I-49 为升级/接线不重复计数。
- **计数**:活跃 **67**(P0 19 / P1 45 / P2 3);冻结 **2**(I-22/I-27);新增弃用 7 条(硬件级机构重构/变体、灵巧手重定向与 in-hand 族、模块化/蛇形/线驱可重构机构、学习式感知侧补全适配器主通道【RayWrist 类】、视频级时空世界模型推演、PRM/进度模型作评测期在线裁判【列对比】、场景重排清路作为机构重构);待裁定 2 条(步骤分早退闸 E82⑥;时机闸合规定位 E82⑧)。
- **已知项当前状态**(一行):I-77 MTP=L0 官方单自由度形式化+L1 轴级+L2 阶段分解+L3 归因分诊+两簇分配律,纯离线;I-78 STC=手部速度化(C23 门)+TTC 冲突窗+临界段+hold/yield 时机闸(TTC 分轴 conformal)+ETS ttc_conflict+SGR 特征扩展,单开关;I-79 AOK=T_tip 延链 FK+e_tip 保守放行门+PWA/碰撞/MFR 重算+双手模式库(K≤4),单开关;I-74 SMM/I-75 MFR/I-76 SGR=R33 原样;I-71 ZSE/I-72 OCE/I-73 MOB=R32 原样;I-68 TIG/I-69 PWA/I-70 HIP=R31 原样;OPT=投影 QP(C17)+CAC 窗口预算+提交停时(R31);I-66 VVS=问题库实例化(与 MFR 分工维持);I-65 SPG=ρ_eff+pivot_fix+oce 修正+模式先验;I-60 ETS=事件源+5(ttc_conflict 为 intrusion_predicted 升级);I-62 CIA=C1–C23;其余维持 R33 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-77 MTP 指标金字塔与任务分诊(P1,本轮新增)**
- **动机**:P-108(官方指标单自由度+开发无仪表;F284 step≡k_m×SR/7-7 名次差<噪声/两簇解剖);F288(PRM-as-a-Judge 方向背书但属组织方)。
- **差异**:相对 PRM-as-a-Judge 1.5(VLM 视频进度工具,组织方视角),MTP 是**参赛方内部、REB 回放、模块归因导向**的分诊器,零 GPU、零训练;相对 2610.32776(训练/数据策展侧进度规范),MTP 面向迭代资源分配;相对「看 leaderboard 调参」的朴素做法,MTP 有失败首阶段直方图与两簇分配律的形式化。
- **可行性**:REB 回放日志与 ETS 事件存量现成;阶段判定器全部复用现有模块读数;纯日志分析。
- **资源**:E111 0 GPU·天;无新模型无新数据。
- **步骤**:D36→E111→I-49 入册→指导 E112/E113 及后续轮次的资源分配;无合规面。
- **风险**:R-MTP-1;退路链:仅阶段分解→仅人工判读。

**I-78 STC 时空冲突预告与时机闸门(P1,本轮新增,主押注)**
- **动机**:P-109(干扰是时间过程防御是空间快照);F287(干扰轴 2/10 明文)、F289(CRISP 范式背书+Flow2Act 运动预期背书)、F266/F276(obs_delta_indices 多帧+reset 语义)。
- **差异**:相对 CRISP(学习 WM+CBF+仿真+连续修正),STC **零训练解析外推+真机 G1+离散时机闸(hold/yield)+conformal 校准 TTC**;相对 Flow2Act/ActField/M-WAM(训练级运动预期/WM),STC 纯推理;相对 R32 位置级 intrusion_predicted,STC 升级为时间维决策;相对 SGR 失败闸(事后差异),STC 是事前时机——四闸门互补不重叠。
- **可行性**:SMM 手部节点存量+CV/Kalman 标准工具;EE 计划轨迹来自 MFR FK(R33);τ 校准复用 SGR conformal 机制;全部解析毫秒级。
- **资源**:E112 0.3 GPU·天;无新模型;评测期 <0.8ms/chunk。
- **步骤**:D37→E112(hold 幂等先行)→E82⑧ 裁定→默认关/双门后开→与 SMM/MFR/SGR 联调→HIL-T。
- **风险**:R-STC-1/2/3;退路链:仅事件→仅临界段→关断。

**I-79 AOK 抓取物构型重构与双手构型(P1,本轮新增)**
- **动机**:P-110(attach 后构型僵化;双手单态);F276/F268(URDF+双坐标系 EE+demo 先验现成)、F290(RayWrist 几何×冻结 VLA 背书;RoboShadow 双手基准;灵巧手族平台外证据)。
- **差异**:相对 RayWrist(感知侧学习适配器,改输入需训练),AOK **动作侧解析重构、零训练、不碰策略输入**;相对 DiscoFlow/双手训练族,AOK 是推理时模式选择;相对硬件可重构机构(平台外),AOK 是「抓到什么就长出什么」的平台内重构;相对 MFR(R33),AOK 为其提供延链几何与模式维度。
- **可行性**:attach 事件与 FK 存量;bbox 主轴+接近方向的偏移先验由 demo 检索;保守放行门只查表。
- **资源**:E113 0.2 GPU·天;纯 CPU;评测期 <1.5ms(事件驱动)。
- **步骤**:D38→E113→E82 裁定→默认关/双门后开→与 MFR/PWA/SPG 联调→HIL-T。
- **风险**:R-AOK-1/2;退路链:仅延链→仅 PWA→关断。

### 9.3 升级/修剪(不占新项)

- **I-60 ETS**:intrusion_predicted 升级 ttc_conflict(带 TTC 值);不重复计数。
- **I-62 CIA**:C1–C22(R30–R33)+C23(TTC 预测合理性);并入 E85 回归;不重复计数。
- **I-76 SGR**:特征 x+=(ttc_min,hold_count);时机闸=第四闸门(TTC 维实例);τ_hold/τ_yield 离线固化;不重复计数。
- **I-75 MFR**:延链事件重算与双手模式推演(AOK 供给几何);不重复计数。
- **I-65 SPG/I-56 打分**:模式先验与 mode_feasible 项(w_aok 有界≤总分 10%);不重复计数。
- **I-71 REB**:增时机扰动注入(手部轨迹脚本库)与 hold 幂等性测试台;不重复计数。
- **I-63 AOM**:存 ttc/hold/mode 统计(episode 内);跨 episode 维持弃用;不重复计数。
- **I-49 报告**:增「度-时-构矩阵+八篇差异表+分诊矩阵版本」节;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用 7 条**:硬件级机构重构/变体(平台固定+违规)、灵巧手重定向与 in-hand 族(DexCoRe/ViTacDex/DexMimicAnything;G1 无 dex 手)、模块化/蛇形/线驱可重构机构(平台外,Q10 检索证据)、学习式感知侧补全适配器主通道(RayWrist 类;需训练+改策略输入;列观察)、视频级时空世界模型推演(算力;AnyWM/ActField/DFM-WAM/M-WAM 生态位列观察)、PRM/进度模型作评测期在线裁判(评测期自评禁+训练;PRM-as-a-Judge 1.5/Robo-Dopamine 2.0/2610.32776 列对比)、场景重排清路作为机构重构(任务语义边界+失败风险不可控);**维持弃用**:R26–R33 全部(字面 IMU/外置传感、VQA 当主策略、chunk 级 critic 主裁判、>7B 验证器、堆 trial、teaser 校准、LLM 规划器、四足运动控制、恒定 N、纯 sim 端到端 RL、评测期 agent 式测试时优化、端到端 WBC/loco-manip RL、力矩级全身 MPC、意图替换动作头、心理理论式人类建模、每帧接地/>3B 接地模型、TTA 梯度类、跨 episode 在线更新、记忆增强跨 episode、meta-learned 预训练、每 chunk 重训、四足 RL 全身控制、高频在线 MPC、多 IMU 校准、AnyWM 式预训 WM 外挂【列观察】、全量物理数字孪生评测、像素级生成式视频仿真评测、跨 episode 长期场景记忆/记忆增强策略、LLM/场景图规划器、每帧全场景图/稠密 3D 建图、学习式失败探针作主裁判、在线 conformal 阈值更新等)。

## 10. 本轮结论

**一句话押注**:R31 WIO-H、R32 ZOM-H、R33 REM-H 全保留,R34 叠加 **MTC-H 度·时·构决策三棱镜(MTP×STC×AOK)**;本轮最值得押注的新增点是 **I-78 STC 时空冲突预告与时机闸门(P1)**——它是三个灵感词中唯一同时拿到三重外部背书与榜单空白格的:CRISP(2612.13380)证明「障碍预报×首命令修正×策略不变」是 2026-12 前沿范式(但其用学习 WM+CBF+仿真)、Flow2Act(2611.39834)证明运动预期是操作关键(但其训练级)、F287 把干扰轴权重坐实为每任务 2/10 trial,而 8 家庭在「时机层」一格全部空白;「零训练解析外推+TTC 冲突窗+hold/yield 离散时机闸+conformal 校准 TTC」是单模型条款下时机智能仅存的合规落位,机制上复用 SGR 校准与 SMM 手部节点,边际成本 0.3 GPU·天。配套 **I-77 MTP(P1,纯离线)** 把 F284 的精确函数关系(step≡k_m×SR、两簇解剖)变成 GPU·天 分配律——在 2.42pp 噪声里,没有内部高分辨率仪表的迭代就是盲调;**I-79 AOK(P1)** 用 attach 延链 FK+双手模式库补上工具类与双手协调的构型维度。本轮 0.5 GPU·天 押在 E112(时机层审计,hold 幂等性先行)+E113(构型层审计)+E111(纯离线分诊矩阵)三个可证伪回放上。
<!-- ARTIFACT:END -->
