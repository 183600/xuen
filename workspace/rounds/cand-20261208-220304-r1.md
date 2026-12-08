# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL6 参赛创新研究(灵感循环 R6 · 泛化能力 / 世界模型 / 遥操作)· session v3 · 第 6 轮

**本轮随机灵感词**:泛化能力、世界模型、遥操作
**上一轮基础**:UB-V3-RL5(灵感词:通用操作/数据增强/动作空间)。事实库 F1–F49、痛点 P-1~P-19、清单 I-1~I-18(I-2→I-14a→I-18、I-9→I-13⑥ 谱系保留)、假设 A1–A12、协议 E0–E15、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化修剪」,不推倒重来。

**轮次编号说明(诚实记录,沿 R4/R5)**:任务模板写「第 1 轮」,状态文件已有 RL1–RL5 完整记录,本轮记 **R6**,以状态文件实际状态为准。

**指向性复核**:外部检索(F56)仍无任何更匹配的其他「UniBot」;官网四页与 F32/F33/F43 一致;榜单/运行记录仍「即将发布」——继续按「宇树科技 UniBot 世界挑战赛」展开。

## 0. 本轮方法

1. **增量核实(六轮中第二轮高收益)**:①**官方世界模型全链首次核实**(F52):UnifoLM-WMA-0-Base 权重 10.44GB(gated=auto)、-Dual 权重 16.72GB(卡片可读)、代码仓库 1.2k★/52 commits 训练+推理+部署全开;官方定义两大功能=**仿真引擎(合成数据)+策略增强(预测未来交互优化决策)**——与 I-8 的两条腿设想逐字对应,I-8 从「等待发布」变为「可执行」;许可标注不一致(HF 标签 apache-2.0、Dual 卡正文 CC BY-NC-SA 4.0)入规则问题清单;②**32 任务完整名单+逐任务 episode 数首次钉死**(F53):HF Collection 恰 32 repo、每任务 969–1530 段、合计≈33.28k,与第三方 33,276 吻合——「32000」系圆整口径;③**遥操作采集坐实**(F54):G1_Dex1_HangCup README 直读,action.gripper_controls[4]=VR 手柄 left/right_trigger/squeeze 原始信号,WBT(Whole Body Teleoperation)命名学+Kinetic Blocks「teleoperated through 32 tabletop tasks」三方一致;④**数据宇宙扩张**(F55):10–12 月新增 60+ 非挑战任务数据集与 13 个 Collection 家族(Dex3/R1/Brainco/WBT-SMPL 等),I-14b 跨任务语料从设想变现成;⑤unibot_submission 第六轮复核零变更(F51),榜单/runs 仍「即将发布」(F50),A2 持续悬置。
2. **词汇交叉**:泛化能力→I-18 升格「轴级记分卡+任务类别×轴映射」(F53 画像支撑),TTA 合规灰区挂起;世界模型→I-8 重构为「双腿+蒸馏+兜底」可执行结构(腿 A 仿真模式合成数据直供 I-18 第六族;腿 B 决策模式 rollout 离线蒸馏轻量后果头供 I-10 s6/A8;E17a 自训前向动力学兜底不依赖 gated 权重);遥操作→**I-19 新条目**(遥操作伪影挖掘与目标精炼:矫正段=恢复行为正样本+BC 降权+阶段边界+风格分层,P-20 新)。
3. **深化**:I-8 升 P1(E17 闸门);I-18(+⑧轴级记分卡、⑨任务类别×轴映射、仿真模式第六族);I-10(s6 后果头来源落地=蒸馏);I-11①(trigger/squeeze 语义坐实);I-1(全名单+7 类画像+矫正边界弱监督);I-16(①社区参赛者信号、②任务级差异化画像)。
4. **修剪**:无退役项;I-14b 重心「跨本体→跨任务」(F55);I-8 升格非新增;活跃清单 **16 项**(+I-19)。

## 1. 核实增量(检索日期 2026-12-08,第六轮核查)

- **F50** leaderboard.html/runs.html 第六轮复核:仍「即将发布」,文案不变;A2(榜首<30%)持续不可核实,头部方案分析连续六轮无对象。来源:[leaderboard](https://unibot.unitree.com/leaderboard.html) / [runs](https://unibot.unitree.com/runs.html)
- **F51** unibot_submission 第六轮复核:页面直读 2 commits/7★/6 fork,README 全文与 F45 逐节一致(§1–§6 复核无变化);无新 issue 可见。来源:[GitHub](https://github.com/unitreerobotics/unibot_submission)
- **F52(本轮最关键增量)** UnifoLM-WMA-0 官方世界模型全链核实:
  - 权重:UnifoLM-WMA-0-Base(unifolm_wma_base.ckpt=**10.44GB**,卡载「Fine-tuned on Open-X」,**gated=auto**——HF 登录接受条款后自动获批,未登录访问受限);UnifoLM-WMA-0-Dual(unifolm_wma_dual.ckpt=**16.72GB**,「在五个宇树开源数据集上以决策与仿真双模式微调」);来源:[HF tree API](https://huggingface.co/api/models/unitreerobotics/UnifoLM-WMA-0-Base/tree/main) + [Dual 卡](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Dual)
  - 官方定义(Dual 卡原文):世界模型两大功能=(a) **Simulation Engine**:交互式仿真器,为机器人学习生成合成数据;(b) **Policy Enhancement**:连接动作头,**通过预测未来交互过程优化决策性能**;
  - 代码:[unifolm-world-model-action](https://github.com/unitreerobotics/unifolm-world-model-action)(1.2k★/152 fork/52 commits;News:2025-09-15 训练/推理/权重开源、09-22 部署代码);训练三步=视频生成模型(DynamiCrafter 系)Open-X 微调→决策模式后训练→仿真模式后训练;决策模式推理=server+robot client(action_horizon 16、control_freq 15);仿真模式=交互可控生成(当前图像+未来动作→视频);代码承继 DynamiCrafter/Diffusion Policy/ACT/HPT;agent_state_dim/agent_action_dim 默认 16 可配;**数据要求=LeRobot V2.1、训练仅支持主视角相机**;[项目页](https://unigen-x.github.io/unifolm-world-model-action.github.io)示长程交互生成能力;
  - 含义:I-8 的两条腿与官方文档逐字对应;接入断层(在线延迟/格式 v2.1 vs v3.0/主视角 vs 4 相机/权重 gated)即 P-21,可工程化解决。
- **F53(32 任务名单钉死)** [HF Collection 页](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)直读=恰好 32 repo(2026-09-11 更新):HangCup(1.04k)/ArrangePlates(1.07k)/ArrangeTestTubes(1.00k)/ZipUp(1.01k)/ColorArrangement(1.53k,最多)/Unlock(0.97k,最少)/DisconnectEthernet(1.03k)/ConveyorSorting(1.05k)/FruitCollection(1.05k)/FoldTowel(1.05k)/OrganizeBookshelf(1.03k)/FruitSorting(1.03k)/SpellRobot(1.02k)/OrganizePencilCase(1.02k)/OrganizeStationery(1.03k)/StackBowls(0.98k)/StoreCups(1.03k)/OrganizeTools(1.03k)/PackDoll(1.06k)/PackBag(1.07k)/PackPhone(1.02k)/StoreEarphones(0.98k)/StorePaddle(1.05k)/PaperCupStacking(0.97k)/PickOutBatteries(0.99k)/ToolboxStorage(1.06k)/PlugCharger(1.02k)/SyringeWaterTransfer(1.03k)/PlugInEthernet(1.01k)/PlacePhotoFrame(1.04k)/RemovePinnedNote(1.03k)/PourOutMedicine(0.98k);**合计≈33.28k,与 Kinetic Blocks 33,276 吻合**(challenges.html「32000」为圆整,F46/F48 口径差解决);类别画像:整理收纳 11(Store×3/Organize×4/Pack×3/ToolboxStorage)、分拣 4(Conveyor/Fruit×2/PickOutBatteries)、排列 4(Arrange×2/Color/Spell)、折叠悬挂 4(FoldTowel/HangCup/ZipUp/RemovePinnedNote)、插接电气 3(PlugCharger/PlugIn/DisconnectEthernet)、叠放 2(StackBowls/PaperCupStacking)、倒注转移 2(PourOutMedicine/Syringe)、放置与解锁 2。
- **F54(遥操作坐实+通道语义)** [G1_Dex1_HangCup README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md) 直读:**action.gripper_controls[4]=left_trigger,left_squeeze,right_trigger,right_squeeze——VR 手柄扳机/握力原始信号=操作员意图通道**;action.pivot[7]=vx,vy,angle_z,pivot_3..5,height(底盘+升降);action_torso/action_d435=躯干/相机位姿目标(**数据含主动相机控制**)、state_d435;EE 双参考系(base+torso)+recomputed_ee_valid 标志;Dex1 夹爪 5.5(open)→0.0(close);LeRobot v3.0、AV1 480×640@30fps、head_stereo_left/right(校正立体对)+双腕;旁证:WBT=Whole Body Teleoperation 命名(G1_WBT_Inspire_*/G1_WBT_SMPL_Brainco_*,SMPL=人体重定向)与 Kinetic Blocks 描述「teleoperated through 32 tabletop tasks」([来源](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge))。
- **F55(数据宇宙扩张)** [HF 数据集 API](https://huggingface.co/api/datasets?author=unitreerobotics) limit=100:2026-10-14→2026-12-08 新增 60+ 非挑战任务数据集(Assembling_Motor/Fold_Clothes/Mix_Drinks/Jigsaw_Puzzle/Beading/Wash_Cherries/Sort_The_Pills 等,含 WBT-Inspire/WBT-SMPL-Brainco 全身遥操作家庭任务),unitree_sim_isaaclab_usds(2026-12-03,IsaacLab USD 场景)、unitree_pingpong_datasets(2026-12-08);Collection 侧栏见 13 个数据 Collection(Dex3/R1/Brainco/Z1 等);→非挑战跨任务语料现成,I-14b 从「设想」变「可选清单」。
- **F56** 外部检索:第三方参赛者日志(Ed-gjd/unibot-challenge 的 Mock 验证记录,含控制空间校验细节)曾入 DDG 索引,**现 404(已删/转私)**——社区有参赛者在工程准备,内容不可复核;其余新闻口径与 F49 一致;World Physical AI Competition 为另一赛事;DDG 文献核检被反爬拦截,本轮学术引用(VPP/TD-MPC2 等)标注待核,不作为决策依据。来源:[DDG](https://html.duckduckgo.com/html/?q=Unitree+UniBot+World+Challenge+leaderboard+registration+2026)

## 2. 新增痛点(P-20~P-21,接 R5 的 P-1~P-19)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-20 遥操作伪影两头无人管:既是 BC 噪声又是唯一的人类干预正样本** | F54/F55 | 33.28k 段全为遥操作;trigger/squeeze=操作员意图原始信号躺在数据里;矫正事件(重抓/回撤/停顿/过冲)现清单仅用了 squeeze→opening 蒸馏映射一角(I-11①)——矫正段作为「扰动→恢复」行为标签可喂治理层(I-11④/I-15/I-18⑤),同时矫正帧作为 BC 目标是噪声应降权;两用途无人处理。 |
| **P-21 官方世界模型资产与参赛管线之间三重断层** | F52 | 官方件明示两大功能恰好对应两个缺口(合成数据→五轴分布缺口;预测未来→测试时验证缺口),但 ①决策模式=视频扩散生成,15Hz 在线不可行;②训练管线 LeRobot V2.1+仅主视角+16DoF 默认,与挑战 v3.0/4 相机/37 维动作不对齐;③权重 gated 须申请——不接入=资产搁置,接入即离线教师。 |

## 3. 灵感词交叉分析(含直读弃用理由)

- **「泛化能力」直读弃用**:性质形容词,不构成方案。有效映射三条:①I-18 已钉死五轴定向增强,本轮升格两件套——**轴级记分卡**(E15 各轴代理→短板诊断→增强/训练预算分配)与**任务类别×轴映射**(F53 画像:插接电气类对位置轴敏感、整理收纳类对干扰/背景轴敏感、分拣类对未见物品轴敏感——假设,待 E15 数据验证);②TTA(测试时适应/reset 期更新权重)=合规灰区(「单模型」口径未明),挂起,列为规则问题,不进活跃清单;③F55 跨任务语料=任务层泛化的现成弹药(并入 I-14b)。
- **「世界模型」直读保留**(I-8 本就是该灵感词的沉淀条目,本轮获得决定性证据):有效映射四条:①官方双功能与 I-8 两腿逐字对应(F52)→腿 A 仿真模式=合成数据直供 I-18 第六族;②腿 B 决策模式=「预测未来交互优化决策」官方语义=I-10 s6 后果头的教师;在线视频扩散不可行→**离线 rollout 打分→蒸馏毫秒级后果头**(A8 的来源落地);③E17a 自训状态级前向动力学兜底(TD-MPC2 类文献支持,待核),不依赖 gated 权重;④WorldVLA/VPP 类联合建模路线(文献,待核)超出参赛周期,记录不展开。
- **「遥操作」直读弃用**:方法名词,不构成方案。有效映射三条:①数据侧=F54 trigger/squeeze 通道→**I-19 新条目**(矫正事件检测→恢复标签/BC 降权/阶段边界/风格分层四消费端);②接口侧=评测 API 本身是「单向遥操作通道」(评估端连你的策略、逐 chunk 拉动作),I-5 延迟治理的类比强化——操作员在环时人类容忍百毫秒级延迟,评测端同理,I-5 预算不变;③人为干扰轴=真人在环,数据中操作员矫正=「人类干预行为」的最接近正样本,为 I-18⑤ 合成手遮挡提供行为标签配对(I-15 闭环)。

## 4. 深化与修剪记录

- **I-8 重构升格(P2→P1)**:双腿+蒸馏+兜底结构(见产物区 I-8);E13 重定义为「WMA-0 接入工程探针」并入 E17;A8(后果头)获得具体来源;合规复核:全部离线工件+在线毫秒级头——通过。
- **新增 I-19 遥操作伪影挖掘(P1)**:E16 闸门;与 I-11①/I-15/I-1/I-18⑤ 五处联动;成本最低(纯离线数据工程,零真机)。
- **微扩**:I-18(+⑧轴级记分卡、⑨任务类别×轴映射、仿真模式第六族挂 E17b 域差审计通过后启用);I-10(s6 来源=蒸馏后果头/E17a);I-11①(trigger/squeeze 语义);I-1(全名单 7 类画像+矫正边界弱监督);I-16(①社区信号监控、②任务画像叙事);I-14b(跨任务语料清单化,backlog 不变)。
- **修剪**:无退役;无合并;活跃清单 16 项(I-1,3,4′,5,6,8,10,11,12,13,14,15,16,17,18,19)。
- **合规复核**:I-8 腿 A/B 均为离线工件(合成数据/蒸馏标签/小模型),单策略类在线仅毫秒级推理——通过;I-19 纯离线数据工程——通过;TTA 挂起(规则未明),不在推理路径;WMA-0 许可(CC BY-NC-SA 标注不一致)用于比赛训练工件的合规面入规则问题清单。

## 5. 下轮计划

1. **E16 遥操作伪影探针(0.5–1 GPU·天)**:3 代表任务(HangCup/PlugCharger/ConveyorSorting)矫正事件率(≥50% episode 可检出→A13)、trigger/squeeze→gripper 映射质量(顺带 E10)、恢复三元组标签 v0+人工抽检 100 段、风格聚类初判;
2. **E17 WMA-0 接入探针(2–4 GPU·天)**:gated 申请→官方 5 数据集跑通→挑战 3 任务域差审计→决策模式 rollout 一致性→(chunk,结局)标签→轻量后果头 AUC(≥0.7→A14);E17a 自训前向动力学兜底臂并行;
3. E10 通道审计(32 repo 逐 repo episodes 核对 F53、squeeze/trigger 分布);E15 轴级记分卡落地(增强预算分配表 v0);
4. 通道:获批账号申请、WMA-0 gated 权重申请(F52)、runs/leaderboard 上线监控(A2)、Google Patents(I-16①)、GitHub/DDG 社区监控(I-16①,F56)。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL6 产物:UniBot-V1 参赛创新点清单 v6(R6 · 泛化能力 / 世界模型 / 遥操作)

## 1. 事实库 v6(F1–F49 继承 R1–R5;F50–F56 本轮新增,检索日期 2026-12-08 第六轮)

- F1–F9 见 RL1;F10–F20 见 R2;F21–F33 见 R3;F34–F41 见 R4;F42–F49 见 R5(F45 评测接口全目录、F48 数据目录与校正立体对最关键)。
- **F50** 榜单/runs 第六轮复核仍「即将发布」,文案不变;A2(榜首<30%)持续不可核实。来源:[leaderboard](https://unibot.unitree.com/leaderboard.html)/[runs](https://unibot.unitree.com/runs.html)
- **F51** unibot_submission 零动态(2 commits/7★/6 fork,README 全文与 F45 逐节一致,无新 issue)。来源:[GitHub](https://github.com/unitreerobotics/unibot_submission)
- **F52(本轮最关键增量)** UnifoLM-WMA-0 官方世界模型全链:Base 权重 **10.44GB**(unifolm_wma_base.ckpt,**gated=auto**——HF 登录接受条款后自动获批,Open-X 微调)、Dual 权重 **16.72GB**(五宇树数据集「决策+仿真」双模式微调,卡片可读);官方定义两大功能=(a) **Simulation Engine** 交互式仿真器生成合成数据、(b) **Policy Enhancement** 连接动作头**预测未来交互过程优化决策**;代码 [unifolm-world-model-action](https://github.com/unitreerobotics/unifolm-world-model-action) 1.2k★/152 fork/52 commits 全链开源(2025-09-15 训练/推理/权重、09-22 部署),训练三步(DynamiCrafter 系视频生成 Open-X 微调→决策模式后训练→仿真模式后训练),决策模式推理=server+client(action_horizon 16/control_freq 15),仿真模式=交互可控生成(当前图像+未来动作→视频);承继 DynamiCrafter/Diffusion Policy/ACT/HPT;agent_state_dim/action_dim 默认 16 可配;**LeRobot V2.1+仅主视角相机**;许可标注不一致(HF 标签 apache-2.0、Dual 卡正文 CC BY-NC-SA 4.0)。来源:[Dual 卡](https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Dual)+[代码](https://github.com/unitreerobotics/unifolm-world-model-action)+[项目页](https://unigen-x.github.io/unifolm-world-model-action.github.io)+[tree API](https://huggingface.co/api/models/unitreerobotics/UnifoLM-WMA-0-Base/tree/main)
- **F53(32 任务名单钉死)** [HF Collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) 恰 32 repo(2026-09-11 更新),逐任务 969–1530 episodes、**合计≈33.28k≈第三方 33,276**(challenges.html「32000」=圆整,F46/F48 口径差解决);完整名单见 I-1;类别画像:整理收纳 11/分拣 4/排列 4/折叠悬挂 4/插接电气 3/叠放 2/倒注转移 2/其他 2。来源:[Collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)+[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)
- **F54(遥操作坐实+通道语义)** [G1_Dex1_HangCup README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md) 直读:**action.gripper_controls[4]=left_trigger,left_squeeze,right_trigger,right_squeeze=VR 手柄扳机/握力原始信号(操作员意图通道)**;action.pivot[7]=vx,vy,angle_z,pivot_3..5,height(底盘+升降);action_torso/action_d435=躯干/相机位姿目标(数据含**主动相机控制**)、state_d435;EE 双参考系(base+torso)+recomputed_ee_valid 标志;Dex1 夹爪 5.5(open)→0.0(close);LeRobot v3.0/AV1 480×640@30fps/head_stereo_left_right(校正立体对)+双腕;旁证:WBT=Whole Body Teleoperation 命名族(G1_WBT_Inspire_*/G1_WBT_SMPL_Brainco_*,SMPL=人体重定向)+Kinetic Blocks「teleoperated through 32 tabletop tasks」。
- **F55(数据宇宙扩张)** [HF 数据集 API](https://huggingface.co/api/datasets?author=unitreerobotics) limit=100:2026-10-14→2026-12-08 新增 60+ **非挑战任务**数据集(Assembling_Motor/Fold_Clothes/Mix_Drinks/Jigsaw_Puzzle/Beading/Wash_Cherries/Sort_The_Pills 等,含 WBT-Inspire/WBT-SMPL-Brainco 全身遥操作家庭任务),unitree_sim_isaaclab_usds(2026-12-03,IsaacLab USD 场景资产)、unitree_pingpong_datasets(2026-12-08);Collection 侧栏见 13 个数据 Collection 家族(Dex3/R1/Brainco/Z1/WBT/WBT-SMPL 等)→I-14b 跨任务语料从「设想」变「可选清单」。
- **F56** 社区与外部:第三方参赛者日志(Ed-gjd/unibot-challenge 的 Mock 验证记录,含控制空间校验细节)曾入 DDG 索引,**现 404(已删/转私)**——社区有参赛者在工程准备,内容不可复核;新闻口径与 F49 一致;World Physical AI Competition 为另一赛事;DDG 文献核检被反爬拦截,本轮学术引用(VPP/TD-MPC2 等)标注待核,不作为决策依据。来源:[DDG](https://html.duckduckgo.com/html/?q=Unitree+UniBot+World+Challenge+leaderboard+registration+2026)

## 2. 假设区 v6(A1–A12 继承;A13–A14 新增)

- A1–A12 同 R5(A2 榜首<30% 仍不可核;A8 后果头本轮获得来源落地;A10 挂 E14;A11 挂 E15;A12 挂 E9)。
- **A13(新,中置信,闸门 E16)**:遥操作矫正事件在 ≥50% episode 中可自动检测(trigger 脉冲/夹爪 reopen/速度符号翻转多信号融合);矫正段作为恢复标签提升治理触发精度,矫正帧 BC 降权提升代理任务成功率且不伤接触段。
- **A14(新,中低置信,闸门 E17)**:WMA-0 决策模式 rollout 与真实结局的一致性足以蒸馏判别后果头(chunk 级 AUC≥0.7),I-10 引入后果头后选块质量优于启发式;E17b 域差审计不达标时,E17a 自训前向动力学兜底臂仍可供给同类标签(独立可达性,不依赖 gated 权重)。

## 3. 基线(继承+新增 BL-7)

BL-1 开源 VLA 在 32 数据集直接微调;BL-2 每端口独立模型;BL-3 抄示例 metadata;BL-4 官方开源件原样使用;BL-5 官方栈全量微调但无视通道不对称;BL-6 = BL-5+通用增强+示例默认动作空间(I-17/I-18 归因对照);**BL-7(新)= BL-6 且遥操作数据原样使用(不清洗矫正段/不降权/不挖掘恢复标签)——I-19 消融归因对照**。

## 4. 创新点清单 v6(活跃 16 项;I-2→I-14a→I-18、I-9→I-13⑥ 谱系保留)

### I-1 阶段化再标注【P1 · 微扩】
32 任务全名单+7 类画像(F53)→阶段词表按类别批量起步;**新增弱监督源:I-19④ 矫正边界=天然阶段分割信号**;机制同 R5。

### I-3 本体接触推断器【P0 · 继承】
不变;滑移标签=I-15;squeeze 先验=I-11①(语义坐实 F54)。

### I-4′ 检查点感知分层(ER-1 规划头)【P1 · 继承】
同 R5(observation.language 坐实;立体深度可选件挂 E14c)。

### I-5 延迟稳定服务【P0 · 继承】
同 R5(§6 延迟/动作统计公示=计分相关资产);本轮接口零变化(F51);遥操作通道类比强化(灵感词交叉②)。

### I-6 观测预算【P0 · 继承】
同 R5(示例默认=消融起点;堆叠首帧 padding 语义训练侧复刻)。

### I-8 官方世界模型离线利用——重构:双腿+蒸馏+兜底【P2→P1 · 重构(灵感情:世界模型)】
- **动机**:P-21。F52 官方双功能与两个缺口逐字对应(仿真引擎→I-18 五轴分布缺口;预测未来→I-10 测试时验证缺口);资产可执行(权重 gated=auto、代码全链开源),不接入=搁置。
- **设计**:
  1. **腿 A 仿真模式合成(E17b 域差审计通过后启用)**:WMA-0 仿真模式(当前图像+动作序列→未来视频)对增强/重定向后的动作序列生成合成观测帧→I-18 第六族(背景/干扰物/未见物品的物理合理生成式增强);输出过 E15 同一一致性断言;域差审计先行(官方训练域=Z1/DiverseManip 低分辨率主视角 vs 挑战 4 相机 480×640)——挑战任务小样本迁移微调后再合成;失败即退回 I-18 纯图形学族;
  2. **腿 B 决策模式蒸馏(E17c)**:WMA-0 决策模式对数据/增强集候选 chunk **离线** rollout→预测未来交互 vs 真实结局对照→(chunk, 结局) 标签→**蒸馏轻量后果头**(输入=trunk 嵌入+chunk 统计,输出=进度/成败/失败模式概率,毫秒级)→I-10 s6 选块与 I-11④ 恢复触发(A8 来源落地);在线零视频生成;
  3. **兜底臂 E17a**:自训状态级前向动力学小模型(EE/gripper/低维状态+chunk→下一状态特征/成败概率),不依赖 gated 权重,1 GPU·天级;
  4. 合规:三者均为离线工件,单策略类在线仅毫秒级头推理。
- **差异**:BL 要么无视世界模型、要么在线跑视频扩散(15Hz 控制下不可行);本点定位官方资产=「离线教师」,在线只留蒸馏产物。
- **资源**:E17 2–4 GPU·天+10.4/16.7GB 下载(HF 账号接受条款);风险:域差、延迟(仅离线规避)、许可(CC BY-NC-SA 标注不一致→规则问题清单)。

### I-10 测试时块搜索+学习验证器【P1 · 微扩】
s6 后果头来源落地=I-8 腿 B 蒸馏产物(或 E17a 兜底);s5 检索一致性(I-12b)同 R5。

### I-11 块级治理层【P0 · 微扩】
①squeeze/trigger 语义坐实(F54:trigger=开合意图、squeeze=握力意图)→4→1 蒸馏映射有原始信号监督;④恢复触发可接 I-19 恢复标签与后果头失败模式概率;⑥pivot[7] 共享键(F54:底盘+升降语义);②③⑤不变。

### I-12 本体锚定检索记忆库【P1 · 继承】
同 R5(指令键/任务指纹;E9 扩指令键对照=A12)。

### I-13 身体图式自洽与本体不变性【P1 · 继承】
同 R5(七机制);F54 双参考系 EE+recomputed_ee_valid 为 FK 交叉校验提供更硬的源。

### I-14 语料协同策略【backlog · 微扩】
重心「跨本体→跨任务」:F55 非挑战任务清单(60+)现成,跨任务迁移(冻结 trunk)供 I-18 未见物品轴与任务层泛化;跨本体配对(WBT-Inspire/Brainco 同任务)降级为可选;WMA 合成=I-8 腿 A。

### I-15 通道不对称蒸馏【P1 · 继承】
同 R5;F54 富通道清单再增 trigger/squeeze/双参考系 EE/action_d435/state_d435/recomputed_ee_valid——训练富/评测贫对照表最终版。

### I-16 情报与差异化布局【P3 · 微扩】
①监控面+1:GitHub 新参赛者仓库/DDG 社区信号(F56:有人在 Mock 验证工程准备,日志现 404);②任务级差异化叙事:F53 32 任务画像+任务类别×轴映射作为「理解赛题」陈述资产;资源≤1 人日,不进推理路径。

### I-17 动作空间工程:规范化表征+零空间增强【P1 · 继承】
同 R5(E14 三臂选型/零空间重定向 FK 一致性/gripper 4→1 蒸馏映射;F54 双参考系与 recomputed_ee_valid 强化 FK 校验)。

### I-18 泛化轴定向增强工具包【P1 · 微扩】
五族+传输对齐(⑥)+动作侧(⑦)同 R5;新增:
- **⑧轴级记分卡**:E15 各轴代理任务→短板诊断→增强族/训练预算分配(每轮训练前重算);
- **⑨任务类别×轴映射**(F53 画像,假设待 E15 验证):插接电气类对位置轴敏感、整理收纳类对干扰物/背景轴敏感、分拣类对未见物品轴敏感→按任务类别条件化增强配比;
- **第六族(挂 I-8 腿 A)**:WMA-0 仿真模式物理合理合成帧,域差审计通过才启用,不设硬依赖。

### I-19 遥操作伪影挖掘与目标精炼【P1 · 新 · 灵感情:遥操作】
- **动机**:P-20。33.28k 段全为遥操作(F54/F55),trigger/squeeze=操作员意图原始信号躺在数据里;矫正事件(重抓/回撤/停顿/过冲)既是 BC 噪声又是唯一的人类干预/恢复行为正样本;现清单仅开发 squeeze→opening 一角(I-11①)。
- **设计(检测器+四消费端)**:
  1. **矫正事件检测器**:多信号融合——夹爪闭合后短时间内 reopen、EE 速度符号翻转、trigger 脉冲与夹爪不同步、低速度长驻留;输出事件时间戳表;
  2. **恢复标签**:矫正段前后窗口标「扰动前→恢复→稳定」三元组→I-11④ 恢复触发训练标签、I-15 扰动检测配对、I-18⑤ 合成干扰的行为对照(人为干扰轴的行为学来源);
  3. **BC 目标精炼**:矫正帧降权(或样条替代)→更平滑动作目标;保护窗=夹爪闭合-接触段(降权不触碰接触动力学);
  4. **阶段边界与风格分层**:矫正=天然阶段边界(I-1 弱监督);速度/停顿分布聚类=操作员风格→采样加权/风格均衡(多操作员与否未知,E16 初判)。
- **差异**:BL-7 原样使用遥操作数据;本点把整条「过程信号」变成免费监督面,零真机。
- **资源**:E16 0.5–1 GPU·天(主要 CPU)+1 人日工程;风险:假阳性(慢速≠矫正)→多信号融合+人工抽检 100 段;矫正与健康变体混淆→保守阈值起步;风格单一数据集则消费端④失效(损失小)。

## 5. 统一部署架构 v6(单模型合规视图)

```
离线(模型工件,一次性):
  32 数据集(33.28k 段, F53) → E10 通道审计(逐 repo episodes 终核; trigger/squeeze 分布)
    → I-1 阶段化再标注(+I-19④ 矫正边界弱监督) → I-13 自洽特征(⑥r̂+⑦重力系)
    → I-19 矫正事件检测 → 恢复三元组标签(I-11④/I-15) ⊕ BC 降权掩码 ⊕ 风格聚类
    → I-15 富通道标签工程(躯干扰动/滑移/头视点)
    → I-17b 零空间重定向 ⊕ I-18 五族增强+传输对齐+指令改写 ⊕ [E17b 通过] I-8 腿A: WMA-0 仿真合成(第六族)
    → [E17c] I-8 腿B: WMA-0 决策模式离线 rollout → (chunk,结局)标签 → 蒸馏轻量后果头(毫秒级, A8 落地)
      └─ 兜底臂 E17a: 自训状态级前向动力学 → 同类标签(不依赖 gated 权重)
    → I-12 检索索引【本体锚定键 ⊕ 指令嵌入(F45 language) → (相位序列, chunk 序列, 统计参数)】

reset()(每 episode 一次):
  instruction(language)+obs₀ → 任务指纹(指令嵌入+首帧场景) → I-12a 计划先验 ⊕ I-4′ ER-1 子目标 → P=[g₁..g_K]

get_action(obs)(每 chunk 一次):
  obs(I-6 预算) → 共享 trunk(单模型)
     ├─ 动作头 ×K(I-10 流匹配 head-only)→ I-17a 内部规范化表征 → 输出适配(声明 control_space)
     ├─ phasê(I-1)/接触滑移头(I-3)/相对位姿头 r̂(I-13⑥)/扰动概率(I-15)
     └─ 后果头 outcome(I-8 腿B 蒸馏 / E17a 兜底)+s5 检索一致性(I-12b)
  验证器选块(I-10) → 治理层(I-11: ①trigger/squeeze 映射 ②速度 ③尾部 ④恢复(I-19 标签) ⑤仲裁 ⑥pivot[7])
  → 返回 chunk(I-5 延迟稳定; §6 延迟/动作统计与成绩一并公示)
```
合规检查:单策略类三成员(metadata/get_action/reset)、单 trunk、K 采样=推理时计算、治理=确定性后处理、检索/蒸馏/增强/世界模型全部=离线工件,在线仅毫秒级头——逐项通过。

## 6. 优先级矩阵 v6

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | I-3 接触+滑移推断 | 高 | 高 | 极低 | E11 |
| P0 | I-11 治理层(六机制) | 高 | 高 | 极低 | E3 |
| P0 | I-5 延迟稳定服务 | 高 | 中高→高 | 低 | E7 |
| P0 | I-6 观测预算 | 高 | 中 | 低 | E10 |
| P1 | I-18 五轴定向增强(+⑧⑨) | 高 | 高(五轴全覆盖) | 低中 | E15 |
| P1 | **I-19 遥操作伪影挖掘(新)** | 高 | 中高(恢复标签+目标精炼) | 极低 | E16 |
| P1 | **I-8 世界模型双腿(升格)** | 中 | 高(合成分布+验证器) | 中高 | E17 |
| P1 | I-17 动作空间工程 | 中 | 高(位置轴+鲁棒) | 中 | E14 |
| P1 | I-15 通道不对称蒸馏 | 中 | 高(人为干扰轴) | 低 | E10/E11 |
| P1 | I-1 阶段化再标注 | 高 | 高 | 低 | — |
| P1 | I-4′ 检查点分层(ER-1) | 中高 | 高 | 中 | E4 |
| P1 | I-12 检索记忆库(+指令键) | 中高 | 高 | 低 | E9 |
| P1 | I-13 身体图式自洽(七机制) | 中高 | 中高 | 低 | E10+E0/E1 |
| P1 | I-10 测试时搜索(+蒸馏后果头) | 高 | 中高 | 中 | E2/E17 |
| P2 | I-14 语料协同(跨任务重心) | 中低 | 未知 | 高 | 规则+探针 |
| P3 | I-16 情报与差异化 | 高 | 中 | ≤1 人日 | — |

变化 vs R5:I-8 升 P1(重构双腿);I-19 新入 P1;I-18/I-10/I-11/I-1/I-16 微扩;I-14b 重心跨任务;其余不变。

## 7. 验证协议 v6(E0–E15 继承;E16/E17 新增)

- E0–E15 同 R5(E13 挂起状态解除,内容并入 E17;E14 动作空间三臂、E15 增强一致性+轴级记分卡不变)。
- **E16 遥操作伪影探针(新,0.5–1 GPU·天)**:HangCup/PlugCharger/ConveyorSorting 三任务矫正事件率(目标 ≥50% episode 检出≥1 事件→A13);trigger/squeeze→gripper 轨迹映射质量(并入 E10);恢复三元组标签 v0+人工抽检 100 段(精确率≥80% 闸门);操作员风格聚类初判;BC 降权 vs 原始(单任务代理对照)。
- **E17 WMA-0 接入与后果蒸馏探针(新,2–4 GPU·天)**:a) gated 权重申请+环境跑通(官方 5 数据集验证);b) 域差审计:挑战 3 任务小样本迁移 vs 零样本(视觉质量+动作跟随度);c) 决策模式 rollout 一致性(预测未来 k 帧与真实帧 LPIPS/状态一致率,阈值定标);d) (chunk, 结局) 标签→轻量后果头 AUC≥0.7→A14;e) E17a 兜底臂并行(状态级前向动力学,1 GPU·天)。

## 8. 风险登记簿 v6(增量,继承项略)

| 风险 | 影响 | 缓解 |
|---|---|---|
| WMA-0 域差(Z1/DiverseManip 低分辨率主视角 vs 挑战 4 相机 480×640) | I-8 腿 A/B | E17b 审计先行;腿 A 失败退 I-18 纯图形学族;腿 B 失败退 E17a 兜底臂 |
| 视频扩散在线延迟不可行(物理常识) | I-8 在线化幻想 | 明确「离线教师」定位;在线仅毫秒级蒸馏头 |
| gated 权重申请时滞/许可标注不一致(CC BY-NC-SA vs apache-2.0) | E17 进度/合规 | 立即申请;比赛训练用途合规面入规则问题清单;E17a 不依赖 |
| 矫正检测假阳性(慢速≠矫正) | I-19 | 多信号融合+人工抽检 100 段;保守阈值 |
| 遥操作风格单一/多操作员未知 | I-19④ | E16 聚类初判;失效仅损失风格分层 |
| ee 模式评测端执行细节未知(继承) | I-17 | E14 代理先行;joint 兜底 |
| 规则正文未读/榜单未上线(继承) | 单模型口径/A2 | 回退臂保留;P0/P1 榜单无关 |
| 评测指令措辞分布未知(继承) | I-12/I-18④ | 改写多样化+模糊匹配 |

## 9. 下轮迭代议程

1. E16 矫正事件统计→A13 闸门;E17 WMA-0 接入+域差审计+后果蒸馏可行性→A14(E13 并入);
2. E10 通道审计(32 repo 逐 repo episodes 终核 F53;trigger/squeeze/gripper_controls 分布);E15 轴级记分卡落地(预算分配表 v0);E9 检索原型(+指令键,A12);
3. 通道:获批账号申请(规则正文+评测时段)、WMA-0 gated 权重申请、runs/leaderboard 上线监控(A2+任务级分数布局 I-16②)、Google Patents(I-16①)、GitHub/DDG 社区监控(F56);
4. 若 E16/E17 出结论:下轮按结果修剪 I-19 消费端与 I-8 腿优先级。

---

**本轮结论(最值得押注的一句话)**:当前最值得押注的创新点是 **I-8 重构后的「官方世界模型双腿接入」**——本轮 F52 把宇树 1.2k★ 世界模型从传闻变成可执行资产,官方定义的两大功能与我们的两个缺口逐字对应:仿真模式合成数据直供 I-18 缺的五轴分布(尤其背景/干扰/未见物品),决策模式 rollout 蒸馏出毫秒级后果头补上 I-10 验证器缺口(E17a 自训前向动力学兜底,不依赖 gated 权重);I-19 遥操作伪影挖掘是并行零成本副注,E16/E17 双探针下轮即可定生死。
<!-- ARTIFACT:END -->