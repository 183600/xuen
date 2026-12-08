# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL7 参赛创新研究(灵感循环 R7 · 低延迟推理 / 双臂协作 / 云边协同)· session v3 · 第 7 轮

**本轮随机灵感词**:低延迟推理、双臂协作、云边协同
**上一轮基础**:UB-V3-RL6(灵感词:泛化能力/世界模型/遥操作)。事实库 F1–F56、痛点 P-1~P-21、清单 I-1~I-19(I-2→I-14a→I-18、I-9→I-13⑥ 谱系保留)、假设 A1–A14、协议 E0–E17、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化修剪」,不推倒重来。

**轮次编号说明(诚实记录,沿 R4/R5/R6)**:任务模板写「第 1 轮」,状态文件已有 RL1–RL6 完整记录,本轮记 **R7**,以状态文件实际状态为准。

**指向性复核**:第七轮外部检索(DDG 返回页面但零结果条目,反爬持续,与 F56 同口径)仍无任何更匹配的其他「UniBot」;官网四页与 F32/F33/F43 一致且新增愿景原文佐证(F61);榜单/运行记录仍「即将发布」——继续按「宇树科技 UniBot 世界挑战赛」展开。

## 0. 本轮方法

1. **增量核实(七轮中第三轮高收益)**:
   - ①**§6 交互质量条款逐字钉死(F61,本轮最关键增量)**:unibot_submission README §6 直读——「评测全程逐步调用策略,**每次 get_action 响应的延迟与内容都被记录**;结果可信度评估时主办方可能综合**逐步响应延迟及其波动性**与**返回动作的统计规律性**,这些指标**可能与成绩一同展示**;建议保持每步推理延迟稳定、返回动作良构无异常离群、避免任何导致交互模式不规则的行为」——延迟稳定性从「工程直觉」升格为**官方白纸黑字的可信度/计分面**;§5 Approach 2(多端口共享单模型须自实现并发调度,避免相互阻塞与延迟膨胀;每端口 reset 与历史状态隔离)同轮坐实;
   - ②**双臂第一推动力(F60)**:官方首页愿景原文「赛事围绕抓取、放置、**双手协调**等任务,开展统一、规模化的真实硬件泛化评测」(英文版同:grasping, placement and bimanual coordination)——双手协调=挑战赛三大任务类之一;与 F53 数据画像交叉(折叠悬挂 4/插接电气 3/倒注转移 2 天然双臂);ZipUp/FoldTowel/SyringeWaterTransfer 三 README 直读逐字同构(均 2725 字符同模板):**双臂通道=全任务统一 schema**——左/右臂各 7DoF+左/右夹爪各 1DoF+gripper_controls[4](双 trigger/squeeze)+**左右 EE 各双参考系**;
   - ③**官方双臂多样性语料坐实(F60)**:G1_Dex1_DiverseManip_DualArm_256x256 卡片直读「**Dual-Arm Operation: Yes**」「7-DOF dual-arm G1 robot」「525 episodes/413,538 frames@30Hz」「head binocular」「**可用于视频生成模型、世界模型等应用**」——官方明示其世界模型素材属性;SingleArm 对照族同 repo 家族存在(128/256 两分辨率);
   - ④**WMA-0 零动态(F59)**:unifolm-world-model-action 1171★/152 fork,pushed_at=**2026-03-18**(七个月无新 commit),**19 open issue**——E17 接入计划不受影响,issues 列表入 I-16 监控面;
   - ⑤unibot_submission 第七轮复核零变更(F58:7★/6 fork/pushed 2026-08-21/0 issue);榜单/runs 第七轮复核仍「即将发布」(F57),A2 连续七轮悬置,头部方案分析仍无对象。
2. **词汇交叉**:
   - **低延迟推理→I-5 升格「延迟稳定服务→交互可信度工程」**:工程性质词,但本轮获得官方条款级抓手。有效映射四条:①§6 条款把「延迟波动+动作统计规律」变成可信度评估输入→I-5 从控制质量直觉变为官方背书的计分资产;②I-10 的 K 采样深度是最大延迟弹性项→K 自适应级联(预算内粗筛,分歧才扩采);③推理工程包(指令编码缓存/AV1 硬解/torch.compile/CUDA Graph/weight-only 量化)=**同权重推理优化,合规**;蒸馏换小模型=「单模型」灰区,挂起待规则;④§5 Approach 2 部署并发(多端口共享后端+调度+状态隔离)入 I-5⑥;
   - **双臂协作→I-20 新条目**:直读保留(挑战赛三大任务类,数据通道支撑完备),设计五件套(双臂定标器/相对位姿辅助头/lead-lag 角色先验/9 状态接触机/镜像增强门控),全部从 F60 官方数据通道推导、零额外采集;风险=镜像增强手性破坏(门控默认关);
   - **云边协同→直读弃用**:部署拓扑名词,不构成方案。有效映射两条:①reset() 期预计算(检索预热/指令嵌入/首块候选预滚)并入 I-5⑤——规则问题:reset 时限/是否计分未知,入规则问题清单;②「云侧离线(训练/蒸馏/WMA rollout/索引/量化校准)/边缘在线(毫秒头/治理/降级)」两层预算表=统一部署架构 v7 显式化,不新增条目(现有 I-5/I-8/I-12/I-19 早已是云边形态,本轮只是命名显式化)。
3. **深化**:I-5(P0 升格,七件套);I-10(K 自适应级联,联动 I-5①);I-3(双臂 9 状态接触机);I-11(⑦双臂同步规则);I-1(双臂相位耦合/lead-lag);I-14b(DiverseManip DualArm/SingleArm 对照语料);I-16(+WMA issues、双臂性画像)。
4. **修剪**:无退役项;无合并;活跃清单 **17 项**(+I-20)。

## 1. 核实增量(检索日期 2026-12-08,第七轮核查)

- **F57** leaderboard.html/runs.html 第七轮复核:仍「即将发布」,文案不变;A2(榜首<30%)持续不可核实。来源:[leaderboard](https://unibot.unitree.com/leaderboard.html) / [runs](https://unibot.unitree.com/runs.html)
- **F58** unibot_submission 第七轮复核:7★/6 fork/pushed_at=2026-08-21/0 open issue;README 全文(16,878 字符)与 F45 逐节一致;§5 部署双模式+§6 交互质量条款直读钉死(见 F61)。来源:[GitHub](https://github.com/unitreerobotics/unibot_submission)+[raw README](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md)
- **F59** unifolm-world-model-action:1171★/152 fork,**pushed_at=2026-03-18**(七个月无新提交),19 open issue;E17 接入计划不受影响;issues 入监控面。来源:[GitHub API](https://api.github.com/repos/unitreerobotics/unifolm-world-model-action)
- **F60(双臂通道全坐实)** ①[HF 数据集 API](https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000):263 个数据集、248 个 G1_*;32 挑战任务全部以 G1_Dex1_* 命名;②[ZipUp](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ZipUp/raw/main/README.md)/[FoldTowel](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel/raw/main/README.md)/[SyringeWaterTransfer](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_SyringeWaterTransfer/raw/main/README.md) 三 README 逐字同构(均 2,725 字符同模板):observation/action 双臂对称 schema——left_arm/right_arm 各 7DoF(shoulder×3+elbow+wrist×3)、left_gripper/right_gripper 各 1DoF(Dex1 5.5 open→0.0 close)、gripper_controls[4]=left_trigger,left_squeeze,right_trigger,right_squeeze、**left/right_ee_pose_gripper_base/torso 双参考系各 6DoF**、state/action_torso、state/action_d435、pivot[7];③[DiverseManip_DualArm_256x256 卡片](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DiverseManip_DualArm_256x256):**「Dual-Arm Operation: Yes」「7-DOF dual-arm G1 robot」525 episodes/413,538 frames@30Hz、head binocular、256×256(另有 128×128 与 SingleArm 族)**、「Task Objective: Organize and tidy the items on the table」、「This is a G1 diversity dataset that can be used for video generation models, world models, and other applications」——官方明示世界模型素材属性;④含义:双臂通道=全任务统一 schema(非双臂任务专属),I-20 的相对位姿/角色统计可在任何任务数据上直接计算,零额外采集。
- **F61(本轮最关键增量)** ①官网首页愿景原文:「赛事围绕抓取、放置、**双手协调**等任务,开展统一、规模化的真实硬件泛化评测」(英文:…centering on grasping, placement and bimanual coordination…)——双手协调=三大任务类之一;联系方式 challenge_support@unitree.com/Discord/Weixin;②unibot_submission README §6 逐字:「the latency and content of each `get_action` response are recorded」「the organisers may combine … per-step response latency and its variability, as well as the statistical regularity of the returned actions, and these metrics may be displayed alongside the published result」「keep per-step inference latency stable, to ensure returned actions are well-formed and free of anomalous outliers」;§5 Approach 2:「shared backend must handle requests concurrently, avoiding mutual blocking and inflated latency」「each port's `reset` and history state must be kept mutually isolated」。来源:[首页](https://unibot.unitree.com/)+[raw README](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md)
- **F62** 外部检索:DDG 返回页面(约 15k 字符)但零结果条目(反爬持续,与 F56 同口径);本轮涉及的双臂操作/量化推理文献全部标注「待核」,不作为决策依据。来源:[DDG](https://html.duckduckgo.com/html/?q=%22UniBot%22+unitree+challenge+submission+leaderboard+2026)

## 2. 新增痛点(P-22~P-23,接 R6 的 P-1~P-21)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-22 延迟波动已是官方可信度计分面,而朴素 serving 必然抖动** | F61/F58 | §6 白纸黑字:逐步延迟+波动性+动作统计规律可能随成绩一同展示;朴素 PyTorch serving 在 4 相机 AV1 解码+K 采样+多端口并发下必然出现 p99 尖峰与首块冷启动;官方示例只给零动作骨架,无任何 serving 工程参考——可信度维度无人系统化处理。 |
| **P-23 双手协调=官方三大任务类,但无任何结构先验兜底** | F60/F61 | 挑战赛明列「双手协调」;32 任务中双臂协同子集(语义假设约 8–12 个)无人定标;朴素 BL 把双臂 14DoF+双夹爪当平铺向量回归,协调失配(时序错拍/一手等待/共享物拉扯)无结构约束;官方 DualArm 多样性语料(525 段)躺在数据宇宙里未被利用。 |

## 3. 灵感词交叉分析(含直读弃用理由)

- **「低延迟推理」直读保留为工程维度**(非方案名词,但本轮获得官方条款级抓手):有效映射四条:①§6 可信度条款→I-5 升格七件套(deadline 调度/降级阶梯/推理工程包/动作良构性/reset 预计算/部署并发/统计公示);②I-10 K 自适应级联——验证深度是最大延迟弹性项,预算反推 K 上限,粗筛-扩采两段式;③量化=同权重推理优化(合规:仍是同一模型,仅数值精度差异),蒸馏小模型=「单模型」灰区挂起;④§5 Approach 2 并发调度=多评测机并行时的互阻塞治理(README 明示该风险)。
- **「双臂协作」直读保留**:有效映射五条→I-20(定标器/相对位姿头/lead-lag/状态机/镜像门控)+三处联动(I-1 相位、I-3 状态机、I-11⑦ 同步规则);数据侧零成本(F60 通道完备+官方 DualArm 语料);弃用面:「双手协调」作为「重写动作头输出结构」的理由=过度工程——平铺输出+辅助先验即可,推倒动作头反而破坏 I-17 规范化表征。
- **「云边协同」直读弃用**:部署拓扑名词,不构成方案。有效映射两条:①reset() 期预计算=「云侧算力前置到边缘空闲窗口」——挂 I-5⑤,规则问题(reset 时限/计分)未知前保守设计;②两层预算表(云侧离线:训练/蒸馏/WMA rollout/索引/量化校准 vs 边缘在线:trunk+毫秒头+治理+降级)——统一架构 v7 显式化,不新增条目(现有条目全部已是云边形态,新增只会有名无实)。

## 4. 深化与修剪记录

- **I-5 升格(P0,官方条款加持)**:「延迟稳定服务→交互可信度工程」七件套;E19 新闸门;A16 假设。
- **新增 I-20 双臂协调先验包(P1)**:E18 闸门;与 I-1/I-3/I-11/I-14b/I-16 五处联动;纯离线数据+辅助头,零真机。
- **微扩**:I-10(K 自适应级联,联动 E19);I-3(9 状态接触机,I-20④ 消费);I-11(⑦双臂同步规则);I-1(双臂相位耦合);I-14b(DiverseManip DualArm/SingleArm 对照语料);I-16(+WMA issues、双臂性画像表)。
- **修剪**:无退役;无合并;活跃清单 17 项(I-1,3,4′,5,6,8,10,11,12,13,14,15,16,17,18,19,20)。
- **合规复核**:I-5 推理工程包=同权重优化(量化/编译/缓存)——通过;降级阶梯=确定性后处理——通过;I-20 全部训练侧辅助头/标签/增强——通过;蒸馏小模型与 TTA 仍挂起(规则未明)。

## 5. 下轮计划

1. **E18 双臂协调探针(0.5–1 GPU·天,CPU 为主)**:32 任务双臂并发度统计(双夹爪同闭帧占比/双臂同速帧占比/左右 trigger 相关)→三类画像表(双臂协同占比≥25%→A15 前半);3 双臂任务×50 段失败模式抽检;相对位姿可预测性探针(Δpose 预测 MSE vs 恒定基线);镜像对称性审计(手性任务清单);lead-lag 相位互相关统计;
2. **E19 交互可信度探针(0.5 GPU·天)**:FP16 基线单 chunk 延迟定标(4 相机 480×640);量化臂 W8A16 对照(代理成功率损失≤0.5%?);缓存/编译/硬解收益分解;deadline 模拟+降级阶梯故障注入(响应缺失率=0);reset 期预计算收益(首 chunk 延迟);
3. 继承闸门继续:E16 矫正事件探针、E17 WMA-0 接入探针(gated 申请监控)、E10 通道审计、E15 轴级记分卡、E9 检索原型;
4. 通道:获批账号申请、WMA-0 gated 权重申请、runs/leaderboard 上线监控(A2+I-16② 任务级分数布局)、Google Patents(I-16①)、GitHub(含 WMA issues)监控、规则问题清单追加(reset 时限/计分)。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL7 产物:UniBot-V1 参赛创新点清单 v7(R7 · 低延迟推理 / 双臂协作 / 云边协同)

## 1. 事实库 v7(F1–F56 继承 R1–R6;F57–F62 本轮新增,检索日期 2026-12-08 第七轮)

- F1–F9 见 RL1;F10–F20 见 R2;F21–F33 见 R3;F34–F41 见 R4;F42–F49 见 R5;F50–F56 见 R6(F45 评测接口全目录、F52 世界模型全链、F53 32 任务名单、F54 遥操作通道最关键)。
- **F57** leaderboard/runs 第七轮复核仍「即将发布」,文案不变;A2(榜首<30%)持续不可核实。来源:[leaderboard](https://unibot.unitree.com/leaderboard.html)/[runs](https://unibot.unitree.com/runs.html)
- **F58** unibot_submission 第七轮复核零变更(7★/6 fork/pushed 2026-08-21/0 issue;README 16,878 字符与 F45 逐节一致)。来源:[GitHub](https://github.com/unitreerobotics/unibot_submission)
- **F59** unifolm-world-model-action:1171★/152 fork,pushed_at=**2026-03-18**(七个月无新 commit),**19 open issue**;E17 计划不变,issues 入监控面。来源:[GitHub API](https://api.github.com/repos/unitreerobotics/unifolm-world-model-action)
- **F60(双臂通道全坐实)** ①[HF 数据集 API](https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000):263 数据集/248 个 G1_*,32 挑战任务全 G1_Dex1_*;②ZipUp/FoldTowel/SyringeWaterTransfer 三 [README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ZipUp/raw/main/README.md) 逐字同构(均 2,725 字符):双臂对称 schema——left/right_arm 各 7DoF、left/right_gripper 各 1DoF(Dex1 5.5→0.0)、gripper_controls[4]=双 trigger/squeeze、**left/right_ee_pose_gripper_base/torso 双参考系**、state/action_torso/d435、pivot[7];③[DiverseManip_DualArm_256x256](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DiverseManip_DualArm_256x256) 卡片:**「Dual-Arm Operation: Yes」「7-DOF dual-arm G1 robot」525 episodes/413,538 frames@30Hz**、head binocular、「可用于视频生成模型、世界模型等应用」;SingleArm 对照族同在(128/256)→双臂通道=全任务统一 schema,I-20 零额外采集。
- **F61(本轮最关键增量)** ①官网首页愿景原文「赛事围绕抓取、放置、**双手协调**等任务」(英文 bimanual coordination)——三大任务类之一;②README §6 逐字:每次 get_action「the latency and content … are recorded」;可信度评估「may combine … per-step response latency and its variability, as well as the statistical regularity of the returned actions, and these metrics **may be displayed alongside the published result**」;建议「keep per-step inference latency stable … well-formed and free of anomalous outliers」;§5 Approach 2:共享后端「must handle requests concurrently, avoiding mutual blocking and inflated latency」、每端口「reset and history state must be kept mutually isolated」。来源:[首页](https://unibot.unitree.com/)+[raw README](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md)
- **F62** DDG 返回页面但零结果条目(反爬持续);双臂操作/量化推理文献全部「待核」。来源:[DDG](https://html.duckduckgo.com/html/?q=%22UniBot%22+unitree+challenge+submission+leaderboard+2026)

## 2. 假设区 v7(A1–A14 继承;A15–A16 新增)

- A1–A14 同 R6(A2 榜首<30% 连续七轮不可核;A13 挂 E16;A14 挂 E17;A8 来源=I-8 腿 B 蒸馏)。
- **A15(新,中置信,闸门 E18)**:32 任务中双臂协同类占比≥25%(≥8/32),其失败模式含可自动检出的协调失配(双臂时序错拍/单臂长驻留等待/共享物拉扯);双臂相对位姿辅助头+lead-lag 角色先验提升双臂子集代理成功率≥+2pt 且不伤单臂任务。
- **A16(新,高置信,闸门 E19)**:量化(W8A16)+缓存/编译+deadline 调度可在代理成功率损失≤0.5% 下显著降低 p99 延迟与抖动;降级阶梯使超时无响应率≈0;§6 统计(延迟波动/动作离群率)可自测并作为公示资产。

## 3. 基线(继承+新增 BL-8/BL-9)

BL-1 开源 VLA 在 32 数据集直接微调;BL-2 每端口独立模型;BL-3 抄示例 metadata;BL-4 官方开源件原样使用;BL-5 官方栈全量微调但无视通道不对称;BL-6 = BL-5+通用增强+示例默认动作空间;BL-7 = BL-6 且遥操作数据原样使用(I-19 归因对照);**BL-8(新)= BL-7 且朴素 serving(无 deadline/降级/量化/预热/并发治理)——I-5 归因对照**;**BL-9(新)= BL-8 且双臂无协调先验(14DoF 平铺回归,无相对位姿头/角色/状态机)——I-20 归因对照**。

## 4. 创新点清单 v7(活跃 17 项;I-2→I-14a→I-18、I-9→I-13⑥ 谱系保留)

### I-1 阶段化再标注【P1 · 微扩】
同 R6(32 任务全名单+7 类画像起步;I-19④ 矫正边界弱监督);**新增:双臂相位耦合**——共享相位时钟+per-arm 相位偏移(lead-lag),偏移先验自 E18a 统计;双臂任务阶段词表含「双手交接/共享物保持」阶段。

### I-3 本体接触推断器【P0 · 微扩】
同 R6(滑移标签=I-15;squeeze 先验=I-11①);**新增:双臂 9 状态接触机**——L/R×(free/contact/slip)联合状态,作为 I-20④ 与 I-11⑦ 的消费底座。

### I-4′ 检查点感知分层(ER-1 规划头)【P1 · 继承】
同 R6(observation.language 坐实;立体深度可选件挂 E14c);双臂子目标扩展视 E18a 结果决定。

### I-5 交互可信度工程(原「延迟稳定服务」)【P0 · 升格(灵感情:低延迟推理)】
- **动机**:F61 §6 逐字——每次 get_action 的延迟与内容都被记录;「逐步响应延迟及其波动性+返回动作统计规律性」可能与成绩一同展示;延迟稳定性=官方白纸黑字的可信度/计分面,不再只是控制质量直觉。
- **设计(七件套)**:
  1. **deadline 调度**:每 chunk 预算内优先返回(E19a 定标);超时即走②,**永不缺席响应**;
  2. **降级阶梯**:全路径(trunk+K 采样+验证器)→单 chunk 无搜索→上一 chunk 余段续走/常速外推/保持——确定性规则,合规;
  3. **推理工程包(同权重,合规)**:语言指令 reset 期一次编码并缓存、观测预处理 GPU 化、AV1 硬解(NVDEC)、torch.compile/CUDA Graph、attention 后端选型、(可选)weight-only 量化 W8A16(E19b 守门:代理成功率损失≤0.5%);蒸馏小模型=「单模型」灰区,挂起待规则;
  4. **动作良构性**:输出 clamp/NaN 守卫/形状断言=§6「well-formed、无异常离群」的工程化;
  5. **reset 期预计算**:任务指纹→I-12 索引预热、指令嵌入、首块候选预采样——规则问题(reset 时限/是否计分)未知前保守按计分处理;
  6. **部署并发架构**(§5 Approach 2):多端口共享单后端+请求调度(并发不互阻塞)、每端口 reset/历史状态隔离(README 硬要求)、评估前预热稳态(无 JIT/缓存冷启动尖峰);
  7. **统计公示**:延迟分布(p50/p99/抖动)+动作统计与成绩一并自公示=R5 资产,现直接对标 §6 可信度指标。
- **差异**:BL-8 朴素 serving 无上述任何一件;本点把「单步延迟稳定+交互模式规则性」做成与成功率同级的工程资产。
- **资源**:E19 0.5 GPU·天;风险:量化损伤接触精度(E19b 混合精度回退,失败退 FP16 只做缓存/编译);reset 计分未知(保守)。

### I-6 观测预算【P0 · 继承】
同 R6(示例默认=消融起点;堆叠首帧 padding 语义训练侧复刻);与 I-5③ 缓存工程衔接。

### I-8 官方世界模型离线利用——双腿+蒸馏+兜底【P1 · 继承】
同 R6(腿 A 仿真模式合成挂 E17b;腿 B 决策模式蒸馏毫秒级后果头挂 E17c;E17a 自训前向动力学兜底不依赖 gated);F59 零动态确认计划不变;DiverseManip「可用于世界模型」官方表述(F60)=腿 A 迁移微调语料候选+1。

### I-10 测试时块搜索+学习验证器【P1 · 微扩】
同 R6(s6 后果头=I-8 腿 B 蒸馏产物或 E17a 兜底;s5 检索一致性=I-12b);**新增:K 自适应级联**——时间预算(I-5①)内先轻验证器粗筛全部候选,仅当 top 候选分歧/不确定度超阈值才扩采;K 上限由延迟预算反推;E19 联测(A16)。

### I-11 块级治理层【P0 · 微扩】
①–⑥ 同 R6(①trigger/squeeze 4→1 蒸馏映射 ②速度 ③尾部 ④恢复(I-19 标签) ⑤仲裁 ⑥pivot[7]);**新增⑦双臂同步规则**:共享物双接触+单臂滑移→冻结另一臂;lead-lag 相位失配超阈→慢臂等待/快臂限速(消费 I-20③④)。

### I-12 本体锚定检索记忆库【P1 · 继承】
同 R6(指令键/任务指纹;E9 指令键对照=A12);reset 期预热=I-5⑤。

### I-13 身体图式自洽与本体不变性【P1 · 继承】
同 R6(七机制);F60 双臂对称 schema 为左右一致性校验(镜像 FK 等价)提供更硬的源。

### I-14 语料协同策略【backlog · 微扩】
同 R6(跨任务重心,F55 60+ 非挑战任务清单);**新增语料**:DiverseManip_DualArm(525 段)/SingleArm 对照族(128/256)——同族单/双臂对照=双臂消融的天然对照集(F60)。

### I-15 通道不对称蒸馏【P1 · 继承】
同 R6(F54 富通道清单:trigger/squeeze/双参考系 EE/action_d435/state_d435/recomputed_ee_valid);双臂通道消费已入 I-11①/I-20。

### I-16 情报与差异化布局【P3 · 微扩】
同 R6(①社区监控 ②任务级画像叙事);**新增监控面**:WMA repo issues(19 open,F59)、DiverseManip 家族动态;**双臂性画像表**(E18a 产物)入「理解赛题」叙事资产;资源≤1 人日,不进推理路径。

### I-17 动作空间工程:规范化表征+零空间增强【P1 · 继承】
同 R6(E14 三臂选型/零空间重定向 FK 一致性/gripper 4→1 蒸馏映射;F54 双参考系与 recomputed_ee_valid 强化 FK 校验)。

### I-18 泛化轴定向增强工具包【P1 · 继承】
同 R6(五族+传输对齐⑥+动作侧⑦;⑧轴级记分卡;⑨任务类别×轴映射;第六族挂 I-8 腿 A,域差审计通过才启用);与 I-20⑤ 共享「增强需语义审计」原则。

### I-19 遥操作伪影挖掘与目标精炼【P1 · 继承】
同 R6(矫正事件检测器多信号融合+四消费端:恢复标签/BC 降权/阶段边界/风格分层;E16 闸门,A13)。

### I-20 双臂协调先验包【P1 · 新 · 灵感情:双臂协作】
- **动机**:P-23。F61 官方三大任务类明列「双手协调」;F60 双臂通道=全任务统一 schema(左/右臂 7DoF+双夹爪+双 trigger/squeeze+左右 EE 双参考系),官方 DualArm 多样性语料(525 段)现成;朴素 BL 平铺回归无协调结构。
- **设计(数据→监督→结构→治理)**:
  1. **双臂任务定标器(E18a)**:逐任务统计双臂并发度(双夹爪同时闭合帧占比/双臂速度同时超阈帧占比/左右 trigger 相关性)→单臂主导/双臂协同/双手交接三类画像表;
  2. **双臂相对位姿辅助头**:辅助监督 Δpose=left_ee−right_ee(双参考系数据现成)→共享 trunk 旁路预测头;假设:共享物约束下相对位姿比绝对位姿更可预测(E18c 探针定去留);
  3. **lead-lag 角色先验**:E18a 学习每任务类主导手与相位互相关峰偏移→I-1 相位偏移先验+I-4′ 双臂子目标;
  4. **双臂接触状态机**:I-3 的 9 状态联合输出→I-11⑦ 同步规则输入;
  5. **镜像增强门控**:左右手交换+镜像变换仅对 E18b 判定「左右对称」的任务启用(手性任务如 ZipUp 禁用)——防手性破坏,默认关闭;
  6. 合规:全部训练侧辅助头/标签/增强,单 trunk,在线路径不变。
- **差异**:BL-9 平铺回归;双臂操作文献方案(显式相对坐标系/触觉耦合,待核)多需额外传感或重架构,本点全部从官方数据通道推导,零额外采集、零真机。
- **资源**:E18 0.5–1 GPU·天(CPU 统计为主)+1 人日;风险:双臂分类阈值噪声(保守+抽检)、相对位姿头冗余(E18c 先行)、镜像手性破坏(门控)。

## 5. 统一部署架构 v7(单模型合规视图 · 云边两层显式化,灵感情:云边协同)

```
【云侧 · 离线一次性】(训练/蒸馏/rollout/索引/校准;不进评测在线路径)
  32 数据集(33.28k 段,F53)→ E10 通道审计 → I-1 阶段化再标注(+I-19④ 矫正边界+I-20③ lead-lag 先验)
  → I-19 矫正事件检测(恢复三元组/BC 降权/风格) ⊕ I-15 富通道标签 ⊕ I-13 自洽特征
  → I-17b 零空间重定向 ⊕ I-18 五族增强(+⑧记分卡/⑨类别×轴映射) ⊕ [E17b] I-8 腿A WMA-0 仿真合成(第六族)
  → [E17c] I-8 腿B 离线 rollout → (chunk,结局) → 蒸馏毫秒级后果头(└兜底臂 E17a)
  → I-20: Δpose 标签→相对位姿辅助头;9 状态接触机标签;镜像增强[E18b 门控]
  → I-12 检索索引(本体锚定键 ⊕ 指令嵌入) → 量化校准[E19b] → 工件打包

【边缘 · 在线】(评测机旁推理服务;§5 Approach 2:多端口共享后端+调度+状态隔离,评估前预热稳态)

reset()(每 episode 一次;时限未知→保守压预算):
  instruction+obs₀ → 指令嵌入缓存[I-5③] → 任务指纹 → I-12a 计划先验 ⊕ I-4′ ER-1 子目标 → P=[g₁..g_K]
    ⊕ I-5⑤ 预计算(检索预热/首块候选预滚)

get_action(obs)(每 chunk 一次,deadline 预算 I-5①):
  obs(I-6 预算) → 共享 trunk(单模型)
     ├─ 动作头×K[I-10: 粗筛→分歧才扩采] → I-17a 内部规范化表征 → 输出适配(声明 control_space)
     ├─ phasê(I-1,双臂相位)/接触滑移头(I-3,9 状态)/相对位姿头 Δpose(I-20②)/扰动概率(I-15)
     └─ 后果头 outcome(I-8 腿B 蒸馏/E17a 兜底)+s5 检索一致性(I-12b)
  验证器选块(I-10) → 治理层(I-11 ①–⑦,⑦双臂同步) → I-5④ 良构性守卫(clamp/NaN/形状)
  → 返回 chunk(I-5② 超时降级:全路径→单 chunk→续走/外推/保持,永不缺席)
  §6 统计公示:延迟 p50/p99/抖动+动作统计
```
合规检查:单策略类三成员(metadata/get_action/reset)、单 trunk、K 采样=推理时计算、治理=确定性后处理、量化=同权重推理优化、蒸馏/检索/增强/世界模型/双臂先验全部=离线工件,在线仅毫秒级头——逐项通过。

## 6. 优先级矩阵 v7

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | I-3 接触+滑移推断(+9 状态) | 高 | 高 | 极低 | E11 |
| P0 | **I-5 交互可信度工程(升格)** | 高(官方 §6 条款) | 高(可信度计分面) | 低 | E19 |
| P0 | I-11 治理层(七机制) | 高 | 高 | 极低 | E3 |
| P0 | I-6 观测预算 | 高 | 中 | 低 | E10 |
| P1 | I-18 五轴定向增强(+⑧⑨) | 高 | 高(五轴全覆盖) | 低中 | E15 |
| P1 | I-19 遥操作伪影挖掘 | 高 | 中高 | 极低 | E16 |
| P1 | **I-20 双臂协调先验包(新)** | 中高 | 高(官方三大任务类) | 低 | E18 |
| P1 | I-8 世界模型双腿 | 中 | 高(合成分布+验证器) | 中高 | E17 |
| P1 | I-17 动作空间工程 | 中 | 高 | 中 | E14 |
| P1 | I-15 通道不对称蒸馏 | 中 | 高 | 低 | E10/E11 |
| P1 | I-1 阶段化再标注(+双臂相位) | 高 | 高 | 低 | — |
| P1 | I-4′ 检查点分层(ER-1) | 中高 | 高 | 中 | E4 |
| P1 | I-12 检索记忆库 | 中高 | 高 | 低 | E9 |
| P1 | I-13 身体图式自洽(七机制) | 中高 | 中高 | 低 | E10+E0/E1 |
| P1 | I-10 测试时搜索(+K 级联) | 高 | 中高 | 中 | E2/E17/E19 |
| P2 | I-14 语料协同(+DualArm 对照) | 中低 | 未知 | 高 | 规则+探针 |
| P3 | I-16 情报与差异化 | 高 | 中 | ≤1 人日 | — |

变化 vs R6:I-5 升格(官方 §6 条款加持);I-20 新入 P1;I-10/I-11/I-3/I-1/I-14b/I-16 微扩;其余不变;无退役。

## 7. 验证协议 v7(E0–E17 继承;E18/E19 新增)

- E0–E17 同 R6(E16 遥操作伪影探针→A13;E17 WMA-0 接入与后果蒸馏探针→A14)。
- **E18 双臂协调探针(新,0.5–1 GPU·天,CPU 为主)**:a) 逐任务双臂并发度统计(双夹爪同闭帧占比/双臂同速帧占比/左右 trigger 相关)→三类画像表(双臂协同≥25%→A15 前半);b) 手性审计:左右手交换重标注一致性→镜像增强白名单(E18b);c) Δpose 可预测性:留出集预测 MSE vs 恒定/单调基线(E18c,决定辅助头去留);d) 失败模式抽检:3 双臂任务×50 段协调失配可检出率(→A15 后半);e) lead-lag 相位互相关统计。
- **E19 交互可信度探针(新,0.5 GPU·天)**:a) FP16 基线单 chunk 延迟定标(4 相机 480×640 输入,含 AV1 解码);b) 量化臂 W8A16 对照(代理成功率损失≤0.5%?+延迟收益);c) 缓存/编译/硬解收益分解;d) deadline 模拟+降级阶梯故障注入(超时无响应率≈0→A16);e) reset 期预计算收益(首 chunk 延迟)。

## 8. 风险登记簿 v7(增量,继承项略)

| 风险 | 影响 | 缓解 |
|---|---|---|
| 量化损伤接触段精度 | I-5③ | E19b 守门;混合精度(接触敏感层保 FP16);失败退 FP16 只做缓存/编译 |
| 镜像增强手性破坏 | I-20⑤ | E18b 门控白名单;默认关闭 |
| 双臂分类/lead-lag 统计噪声 | I-20①③ | 保守阈值+人工抽检;失效仅损失先验 |
| reset 时限/计分未知 | I-5⑤ | 规则问题清单;保守按计分处理 |
| 蒸馏小模型 vs 单模型口径 | I-5③ | 挂起;同权重量化为默认臂 |
| 多端口并发互阻塞(README 明示风险) | I-5⑥ | 调度器压测;故障注入 E19d |
| DDG 反爬持续(七轮),文献全部待核 | I-16/I-20 | 引用不作为决策依据;专利/学术核验转 Google Patents 通道 |
| (继承)榜单未上线、ee 模式执行细节、指令措辞分布、WMA 域差/许可 | — | 同 R6 缓解 |

## 9. 下轮迭代议程

1. E18 双臂探针→A15;E19 可信度探针→A16;两探针 CPU 为主低成本,可并行;
2. 继承:E16 矫正事件→A13;E17 WMA-0 接入(gated 申请+域差审计+后果蒸馏)→A14;E10 通道审计、E15 轴级记分卡、E9 检索原型;
3. 通道:获批账号、WMA-0 gated 申请、runs/leaderboard 上线监控、Google Patents、GitHub(含 WMA issues)监控、规则问题清单追加(reset 时限/计分、蒸馏口径);
4. 若 E18/E19 出结论:按结果修剪 I-20 五件套与 I-5③ 量化臂优先级;E17b 通过则 I-8 腿 A 启用第六族。

---

**本轮结论(最值得押注的一句话)**:当前最值得押注的创新点是 **I-5 升格后的「交互可信度工程」**——F61 把它从工程直觉变成官方 §6 白纸黑字的计分面(逐步延迟波动+动作统计规律可能与成绩一同展示),七件套成本最低、确定性最高、与 I-10 的 K 采样深度直接耦合;I-20 双臂协调先验包(官方三大任务类+双臂通道零成本)与 I-8 世界模型双腿为并行中高赔率头寸,E18/E19/E16/E17 四探针下轮定生死。
<!-- ARTIFACT:END -->