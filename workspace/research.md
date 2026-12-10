# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL32 参赛创新研究(灵感循环 R32 · 零样本泛化 / 在线学习 / 四足机器人)· session v3 · 第 32 轮

**本轮随机灵感词**:零样本泛化、在线学习、四足机器人
**上一轮基础**:UB-V3-RL31(灵感词:全身控制/意图理解/最优控制,产出 WIO-H 意图×身体×轨迹动作层级:I-68 TIG/I-69 PWA/I-70 HIP+方法 OPT)。事实库 F1–F262、痛点 P-1~P-101、清单 I-1~I-70(活跃 58:P0 19/P1 36/P2 3,冻结 2)、假设 A1–A97、协议 E0–E102、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics 数据集群)三源互证。本轮复核(2026-12-10)八条:①官网直连仍 HTTP 567 反爬,经 r.jina.ai 代理可读;首页 8 条 teaser 与 R31 逐位一致(MolmoAct2 29.7/39.0 … GR00T 20.5/28.1)(F263);②`leaderboard_data.json` Published 2026-10-08 不变,`gen_leaderboard.py` 合成源与 R31 六项合成证据逐位维持(F264);③runs.html 仍 256/256 行,前端仍只有 `fetch("leaderboard_data.json")`——同源换皮维持,无独立数据(F265);④**README 硬契约逐字复核:shared 三键 gripper[1]×2+`action.pivot[7]`(原文 "Lower-body / pivot target"),joint 与 ee 互斥单选;obs 侧 lower_body[15]、reset() 每 episode 一次;无 IMU/里程计/力矩通道**(F266);⑤英文手册(飞书 ZNHIdaGx)复核:单模型全 32 任务/架构不限(World Models、VLAs 均可)/自部署远程 API/每任务 10 次=5 泛化×2/排序=总平均成功率→步骤分→早提交,与 R31 逐字一致(F267);⑥challenges.html 32 任务+官方指令+演示视频维持,32000 episodes/169 小时;HF collection 32 个 G1_Dex1_* 维持;HF 全量 408 维持(R31 的 +1 未再复现,记口径波动)(F268);⑦**HangCup info.json 全量键读取(v3.0,1043 episodes/194564 frames,41 特征键):demo 含 `action.lower_body`/`action.pivot`/`action.base_command` 与 `state.lower_body`/`waist_state_joint`/双坐标系 ee_pose(gripper_base 与 gripper_torso)——(commanded action, resulting obs) 完整成对,episode 内执行校准与 pivot 可达建模的原料官方现成**(F268);⑧无新增官方条款与 wiki 突破(任务 wiki 仍登录墙)。

**本轮新增判断(核心)**:R31 建立动作因果链 WIO-H(意图→身体→轨迹);本轮三个灵感词拼出**自适应的时间尺度链——评测前(零样本自评)→episode 内(在线校准)→chunk 级(解析感知)=ZOM-H**,四个洞察:

1. **零样本泛化的正确落点不是「更零样本的模型」,是「赛前知道自己会怎么死」**。UniBot 的 5 泛化轴(位置/干扰物/背景/未见物品/人为干扰)每轴只测 2 次(F267),选手在评测前对自己的轴级脆弱性无任何结构化认知;teaser 被六项合成证据锁死不可校准(F264),官方 demo 是 Seen 分布而评测是 Unseen 分布——**泛化轴=零样本轴**。头部 8 家庭无一有「评测前压力自评」层。把 R31 的合成注入(单点验证 E101)升级为**全栈五轴压力自评 ZSE**:对(策略+VVS+VIM+SPG+OCE)全栈离线注入五轴合成变体,产出轴级脆弱性剖面→驱动预算预分配(哪个轴弱,VVS 问题配额/N 预算/τ 阈值向哪个轴倾斜)。PROOF(2611.18305)在四足感知退化上证明「OOD 检测→分级回退」有效,ZSE 是它的运行前版本:回退表(哪轴→降级哪件)在赛前建好,运行时只查表。
2. **在线学习的合法窄门只有一条缝:episode 内、零训练、修执行不修计划**。评测期条款禁止跨 episode 在线更新与测试时堆 trial(R28 弃用维持);2026-11/12 的 TTA 爆发族全部踩线:Dune(2611.xxxx 零阶梯度)、单层 RL 更新(2611.37735)、M²AdaptVLA 跨 episode 记忆(2611.34560)、SCOUT meta-learned(2609.36107)——全是权重/记忆/预训练级(F269/F270)。但**两篇给出了窄门的精确形状**:①RoboAda(2611.30209):「计划仍然正确,但执行时物理已变——物体看着轻实则重百倍、关节变弱、控制器滞后,图像里无痕迹」;其结论是**冻结计划、适应执行**;②GOALPOST(2611.41101):TTA 的规划增益**主要来自所有候选共享的偏移(shift),对候选间区分几乎无改进**——即:值得在线学的只有「共享执行偏移」。两条合成一个推理时组件:**OCE(episode 内在线执行校准)**——episode 前 k chunk 用 (commanded, observed) 对做 RLS,拟合 ≤6–12 维低维执行残差(EE 偏置+尺度),只修后续 chunk 的执行目标(进 Π_M 投影/SPG compose),永不改策略输出、不跨 episode、episode 终即弃。官方 demo 的 (action, obs) 成对数据(F268)让离线回放验证免费。
3. **四足机器人的遗产不是「做四足」,是「无力传感下的本体感知三件套」**。UniBot 无力/力矩传感、无 IMU/里程计(F266)——这正是四足与无力传感人形的经典处境,50 年的动量观测器遗产(De Luca 广义动量观测器,r(t)=K(q̇−p̂))只用关节位置-速度即可解析估计接触/扰动广义力,**零训练、毫秒级**。直接背书恰好是 Unitree G1 平台:Hold Before You Step(2611.38538)在仿真 G1 上量化了无力传感推扰恢复的信息需求——可保持力的初始损失与摆率约 3.7%/10ms 一致,决策容得起的延迟与噪声都是 10ms 级(F271)。R30 VIM 的 d_t(关节加速度)是统计式单源;**MOB(动量观测器)是解析的第二证据源**,融合提升 P_detect(命题 80),并给出延迟/噪声预算的标定方法。四足文献的其余部分(QLIMB 全身 RL、T2S-MPC 高频在线自适应 MPC、A2I-Calib++ 多 IMU)全部通道不匹配,弃用(F272)。
4. **三词共振 = ZOM-H(时间尺度自适应层级)**:ZSE 管「评测前」(自评→回退表→预算分配),OCE 管「episode 内」(零训练 RLS 共享偏移校准),MOB 管「chunk 级」(解析扰动观测,毫秒级);与 R31 WIO-H 正交(WIO-H 管「动作是什么」,ZOM-H 管「执行如何保真」):OCE 的残差修正喂 Π_M 投影与 SPG compose(I-69 串联),MOB 的 r(t) 与 VIM d_t 融合喂 I-67,QUI 产出的回退表喂 I-60 ETS 新事件源 `axis_vulnerable`;主押注维持 I-60 ETS;新增 **I-71 ZSE(P1)**、**I-72 OCE(P1)**、**I-73 MOB(P1)**。

**重大更新(R32 外部核查,检索日期 2026-12-10,来源见产物区 F263–F272)**:
①官网四页+leaderboard_data.json+runs.html 零变化(F263–F265)。
②README 硬契约与英文手册逐字复核一致(F266/F267)。
③HangCup info.json 41 键全量读取:demo 有 (action.pivot/lower_body, state.lower_body) 与双坐标系 ee_pose——执行校准原料官方现成(F268)。
④**TTA 适应族六篇(2026-11/12 爆发):RoboAda(冻结策略+执行层物理适应)、GOALPOST(TTA 增益=共享偏移的批判性解剖)、Meta-Learned TTA of Latent World Models(2612.03543:已执行 transition 更新不必然改进候选预测)、M²AdaptVLA(记忆增强,跨 episode 风险)、Coordinating(2611.30739 驾驶域)、Dune(零阶梯度)**——全部梯度/记忆/预训练级,UniBot 评测期全部踩线;唯二可迁移的是「执行层适应」与「共享偏移」两个思想(F269)。
⑤**在线操作适应族七篇:SCOUT(action-outcome 反馈,meta-learned)、Online Adaptation to Latent Physical Properties(2611.06118,交互中估计物理属性)、Planning to Learn(2610.14040 待核,GPU 实时自适应控制有未来学习保证)、单层 RL(2611.37735)、RefreshGrad/CaAP/Rho**——训练类为主,零训练 episode 内校准无占据(F270)。
⑥**无力传感扰动族:Hold Before You Step(2611.38538,Unitree G1 仿真推扰信息需求:3.7%/10ms 摆率、10ms 级决策预算)、FORGE(2611.17142)、Modal-Space Momentum Observer(2505.05041)、From Impact to Insight(2604.02023 待核)**——动量观测器在 UniBot 栈无占据(F271)。
⑦四足/OOD 族:PROOF(2611.18305 OOD 回退层级)、T2S-MPC(2612.02023 待核,高频在线自适应 MPC,弃)、QLIMB(2612.03023 待核,四足全身 RL,弃)、A2I-Calib++(多 IMU,平台无关,弃)、Active Reachability(2610.33317,人形可恢复性运行时监控,PWA 稳定性代理外锚)、AnyWM(2612.11135,独立世界模型外挂读任意 VLA 轨迹预测遮挡运动——「VLA 外挂 WM 监工」生态位被占但其目标为遮挡预测且需预训练 WM;与本栈 VVS/VIM 的零训练验证层区分,列 E106 对比)(F272)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R31;本轮记 **R32**。

## 0. 本轮方法

1. **增量核实**:官网四页+leaderboard_data.json+runs.html(源码取证 fetch 链)+英文手册+GitHub README 逐字 grep+HF(collection/总数/HangCup info.json 41 键)+arXiv 五路检索(TTA×6、在线适应×7、动量观测器×4、四足扰动×10、零样本泛化×10,摘要精读 9 篇);全部带来源与检索日期(F263–F272)。
2. **四镜头挖掘(IM-4)**:痛点(P-102 看不见的执行物理:计划对执行偏/P-103 评测前自评缺位/P-104 无力传感扰动感知单源)×免费资产(官方 demo (action,obs) 成对数据+双坐标系 ee_pose=OCE 全部原料;lower_body[15]+arm joint 状态=MOB 全部原料;六项合成证据+官方轴定义=ZSE 变体生成规格;R-Grid/HIL-T/合成注入工具链=E101 存量)×接口(reset() 一次性窗口装载回退表;RLS 每 chunk <1ms 纯 CPU;MOB 解析式无模型文件;全部自部署)×证据(RoboAda 执行层背书;GOALPOST 共享偏移背书;2611.38538 G1 信息需求背书;PROOF 回退层级背书;F268 demo 数据背书)。四镜头全过:I-71 ZSE、I-72 OCE、I-73 MOB;只过一两道被弃:跨 episode 记忆、TTA 梯度类、四足 RL、高频在线 MPC、多 IMU 校准、AnyWM 式预训 WM 外挂。
3. **词汇交叉**:
   - **零样本泛化**:保留 I-71 ZSE(评测前五轴合成压力自评→回退表+预算预分配);保留「验证层零样本化」存量(R30 VVS/R31 TIG 维持);弃用「更大 VLA 换零样本能力」「prompt 工程万能」「teaser 当零样本目标」「零样本动作生成大模型(延迟)」。
   - **在线学习**:保留 I-72 OCE(episode 内零训练 RLS 共享偏移校准,只修执行不修计划);弃用「TTA 梯度类(权重更新)」「跨 episode 在线更新/评测期微调(维持+明示)」「记忆增强跨 episode(M²AdaptVLA 类)」「meta-learned 适应预训练(SCOUT 类)」「每 chunk 在线重训」「评测期 agent 式测试时优化(维持)」。
   - **四足机器人**:保留 I-73 MOB(广义动量观测器,解析、零训练、与 VIM 融合);保留 PROOF 式「OOD→分级回退」思想(并入 ZSE 回退表与 R31 降级链);弃用「四足 RL 全身控制(QLIMB)」「高频在线自适应 MPC(T2S-MPC)」「多 IMU 系统与校准(A2I-Calib++)」「四足数据直接预训练(域不合)」「字面四足运动控制(弃用维持)」。
   - **三词共振**:时间尺度链「评测前→episode 内→chunk 级」全部推理时、单模型、零训练、L0、可单开关 → ZOM-H = I-71+I-72+I-73;与 R31 WIO-H 正交(WIO-H 管动作内容,ZOM-H 管执行保真),主押注维持 I-60 ETS,新品 P1×3。
4. **深化**:新增 **I-71 ZSE(P1)**、**I-72 OCE(P1)**、**I-73 MOB(P1)**;I-60 ETS 事件源+1(`axis_vulnerable`,ZSE 回退表驱动);I-62 CIA 增 C19(残差有界性:‖b̂‖ 增速与修正量分位数)/C20(观测器一致性:MOB 与 VIM 信号冲突时的仲裁记录);I-65 SPG/I-58 BCP 增 OCE 残差修正入口(单出口 compose,关断=逐位一致);I-67 VIM 增 MOB 融合门(两源一致性);I-63 AOM 存残差轨迹与 MOB r(t) 统计(episode 内);I-49 报告增「时间尺度自适应矩阵+与 RoboAda/GOALPOST/SCOUT/PROOF/HoldBeforeYouStep/AnyWM 差异表」。活跃 58→**61**(P0 19/P1 39/P2 3;冻结 2 维持)。
5. **修剪**:维持 R26–R31 全部弃用;新增弃用 9 条:**TTA 梯度类权重更新(Dune/单层 RL)、跨 episode 在线更新与评测期微调(明示并入)、记忆增强跨 episode(M²AdaptVLA 类)、meta-learned 适应预训练(SCOUT 类)、每 chunk 在线重训、四足 RL 全身控制(QLIMB)、高频在线自适应 MPC(T2S-MPC)、多 IMU 系统与校准(A2I-Calib++)、AnyWM 式预训 WM 外挂(预算+生态位被占,列观察)**;冻结 I-22/I-27 维持。

## 1. 榜单复核(R32:teaser 零变化,执行保真视角补刀)

8 条 teaser 与 R31 逐位一致(MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit 25.9/34.4、DM0 23.5/31.7、π0.5 22.8/30.6、GigaBrain 22.6/29.5、GR00T 20.5/28.1);合成性六项证据维持(F264);runs.html 256/256 同源换皮维持(F265)。五大瓶颈(通才协议腰斩/全身缺口/开环/接触精度/评测信号缺位)+R30–R31 补刀(无 episode 级失败检测重试/无任务意图接地)维持;R32 再补一刀:**8 家庭同样无「评测前压力自评」与「episode 内执行校准」——策略冻结在 Seen 分布,评测的 Unseen 轴改变的恰是图像里看不见的执行物理(物品轻重/摩擦/夹爪滑移/控制器滞后),RoboAda 点名的「plan is still right but executed as if nothing had changed」正是零样本评测的失败放大器**(F269)。

## 2. 新增痛点(P-102~P-104,接 R31 的 P-1~P-101)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-102 看不见的执行物理:计划对、执行偏,泛化轴是放大器** | F266(无力/力矩传感、无 IMU)、F269(RoboAda:物体轻重/关节变弱/控制器滞后在图像里无痕迹,计划仍对但执行已变)、F267(5 泛化轴恰改变物理属性与场景) | 头部 VLA 冻结于 Seen 分布 demo;未见物品轴改变质量/摩擦,背景轴改变表面特性,干扰物轴改变接触场景——每一轴都引入执行层残差,而全栈无任何校准层。需要:①episode 内 (commanded, observed) 差的在线低维估计;②只修执行目标不动策略输出;③episode 终即弃的合规边界。 |
| **P-103 评测前自评缺位:五轴脆弱性无结构化认知,预算无法预分配** | F264(teaser 六项合成证据,不可校准)、F267(每轴仅 2 次,方差极大)、F272(PROOF:感知退化下的 OOD 检测→分级回退有效) | 选手面对的评测信号只有聚合分+合成榜单;每轴 2 次的评测方差使任何「评测中学习」都是噪声堆 trial(R28 弃用维持)。唯一出路是把自评放在评测前:五轴合成变体对全栈回放,产出轴级脆弱性剖面→回退表(哪轴弱→哪件降级/预算倾斜)赛前建好,运行时查表。 |
| **P-104 无力传感扰动感知单源:VIM d_t 是统计式唯一证据,解析遗产闲置** | F266(无 IMU/力矩)、F271(Hold Before You Step:G1 无力传感推扰的信息需求已量化,摆率 3.7%/10ms、决策 10ms 级;动量观测器只用关节位置-速度) | R30 VIM 的 d_t/s2/s4 是统计式信号;四足与无力传感人形 50 年遗产——广义动量观测器 r(t)=K(q̇−p̂)——解析、零训练、毫秒级,可直接从 lower_body[15]+arm joint 状态计算,UniBot 栈未用;单源估计的延迟+噪声正是 2611.38538 量化的瓶颈,双源融合是标准解。 |

## 3. 灵感词交叉(保留/弃用与理由)

- **零样本泛化**:保留 I-71 ZSE(五轴合成变体→全栈回放→轴级剖面→回退表+预算预分配;变体生成规格=官方轴定义+challenges.html 素材,E101 注入工具复用)。弃用更大 VLA、prompt 万能、teaser 校准、零样本动作生成大模型。理由:F267/F264/F272;P-103。
- **在线学习**:保留 I-72 OCE(episode 内零训练 RLS;≤6–12 维共享执行残差;只进 Π_M/SPG 单出口;episode 终即弃)。弃用 TTA 梯度类、跨 episode 更新、记忆增强、meta-learned 预训练、每 chunk 重训。理由:F269(RoboAda 执行层+GOALPOST 共享偏移);P-102;R28 弃用维持。
- **四足机器人**:保留 I-73 MOB(广义动量观测器,解析零训练,与 VIM 融合,信息需求按 2611.38538 标定)。弃用四足 RL、高频在线 MPC、多 IMU、四足数据预训练、字面四足控制。理由:F271/F272;P-104。
- **三词共振**:评测前(ZSE)→episode 内(OCE)→chunk 级(MOB)时间尺度链,全部推理时、单模型、零训练、可单开关 → ZOM-H;与 R31 WIO-H 正交;主押注维持 I-60 ETS。

## 4. 新增假设(A98–A100,接 R31 的 A1–A97)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A98** | I-71 ZSE:五轴合成变体回放产出的轴级脆弱性剖面,与已知锚点(插入/工具类垫底 F257、干扰物轴捷径机理 F260)在 ≥3/5 轴上一致;由剖面驱动的预算预分配在回放中使最弱轴成功率相对提升 ≥1.5pp;全流程 ≤0.3 GPU·天/次 | 中(E101 注入工具链已验证;但「剖面→预算」的闭环增益未测) | E103 | 退「仅报告不分配」→退「仅干扰物/未见物品两轴」→关断 |
| **A99** | I-72 OCE:官方 demo 回放上,episode 前 20 chunk RLS 收敛的 ≤6 维残差使后续 EE 轨迹误差降 ≥20%;对注入偏置(5–10mm)修正量 ≥70% 注入量;每 chunk 更新 <1ms;关断=逐位一致 | 中(GOALPOST 共享偏移+RoboAda 执行层双背书;demo 数据现成 F268;但真机执行残差与时变特性未测) | E104 | 退「仅常值偏置」→退「仅检测上报不修正」→关断 |
| **A100** | I-73 MOB:合成接触/扰动注入下,动量观测器 r(t) 的检出 ROC 在低幅值段 AUC ≥ VIM d_t +0.05;延迟 <5ms;双源融合使 P_detect(命题 80)上升;零训练 | 中(解析方法成熟+G1 信息需求已量化 F271;但 UniBot 无关节电流/力矩,仅运动学级动量观测的灵敏度未测) | E105 | 退「仅 VIM 原样」→退「MOB 仅作报告不作融合」→关断 |

> 继承:A1–A97 按 R31 闸门继续;R32 只叠加 A98–A100。

## 5. 下轮计划(E103–E106 新增;E86–E102 继续在飞;全部本地/离线/合成,不占真机)

1. **E103 ZSE 压力自评审计(0.3 GPU·天)**:五轴合成变体生成器(位置抖动 ±5–10cm/干扰物插入/背景纹理替换/未见物品换名+外观变换/人手注入——E101 工具扩展);全栈(R30+R31+R32 组件)回放;轴级脆弱性剖面;剖面→回退表→预算预分配闭环回放;与锚点(插入/工具类垫底、捷径机理)一致性检查。
2. **E104 OCE 残差校准审计(0.2 GPU·天)**:HangCup 等 3–5 任务 demo 的 (action, obs) 对回放;前 20 chunk RLS 收敛曲线;≤6 维残差的 EE 误差下降;偏置注入-修正实验(5–10mm/角度);残差进 Π_M/SPG 的单出口接线;差分测试(关断=逐位一致);时变性(滑窗 RLS vs 全窗)对比。
3. **E105 MOB 观测器审计(0.1 GPU·天,纯 CPU)**:G1 公开 URDF 建名义动力学(demo 标定惯性参数);demo 轨迹回放 r(t) 基线;合成接触/扰动注入;ROC 与 VIM d_t 对比(分幅值段);延迟测量;融合门(两源一致/冲突仲裁)设计;按 2611.38538 标定延迟/噪声预算。
4. **E106 时间尺度自适应矩阵(0 GPU·天)**:8 teaser 家庭×{赛前自评/episode 内校准/chunk 级观测器}空白矩阵;与 RoboAda/GOALPOST/SCOUT/PROOF/HoldBeforeYouStep/AnyWM 差异表;进 I-49。
5. **E82 扩展**:规则册精读追加「④测试时适应/在线机制的允许边界(episode 内状态 vs 跨 episode;残差校准是否被视为多模型或测试时优化);⑤episode 内计算状态的限额」;与 R27–R31 清单合并一次读完。
6. **继承**:E99–E102(TIG/PWA/HIP/OPT)与 E86–E98、E78–E85 继续;全部按原闸门。
7. **资源**:E103–E106 合计 **0.6 GPU·天**;长期成本:OCE 纯 CPU(RLS <1ms/chunk);MOB 纯 CPU(解析式);ZSE 复用回放基建+E101 工具;三件默认关断,E103/E104/E105+E82 双门后开。

## 6. 本轮最大风险

**一句话**:①OCE 的执行残差在真机上时变且非低维(RLS 跟不上或过拟合噪声,修正反而放大误差);②MOB 缺关节电流/力矩输入,运动学级动量观测对接触的灵敏度不足,或名义动力学(URDF 惯性)与真机失配过大;③ZSE 的合成变体分布与真实泛化轴失配,剖面误导预算分配(自评过拟合合成谱);④规则册若把 episode 内状态估计也判为「测试时优化」,OCE/ZSE 合规性塌方。**可观测前兆**:E104 残差修正后误差不降或关断差分不一致;E105 AUC 不升或延迟 >5ms;E103 剖面与锚点一致轴 <3/5;E82 发现适应机制禁止条款。**退路链**:OCE 退「仅常值偏置」→「仅检测上报」→关断;MOB 退「仅报告不融合」→「仅 VIM 原样」→关断;ZSE 退「仅报告不分配」→「仅两轴」→关断。所有新增单开关,主栈回 R31 原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F262 继承 R1–R31;本轮新增 **F263–F272(检索日期 2026-12-10)**:
  - **F263 官网首页复核**:https://unibot.unitree.com/(经 r.jina.ai)——8 条 teaser 与 R31 逐位一致(MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit 25.9/34.4、DM 23.5/31.7、PI 22.8/30.6、GigaBrain 22.6/29.5、gr00t 20.5/28.1);Coming Soon 区块维持。
  - **F264 leaderboard_data.json 维持**:https://unibot.unitree.com/leaderboard_data.json(经 r.jina.ai;Published 2026-10-08 不变)——`generated_from: gen_leaderboard.py`、逐任务 metrics 结构与 R31 六项合成证据(遮罩/比值恒定/跨模型相关 0.098/时长 sd 0.56s/难度带 12.6pp/难度-时长零相关)逐位维持。
  - **F265 runs.html 同源换皮维持**:https://unibot.unitree.com/runs.html(X-Return-Format: html 取源码)——256/256 行;前端仍仅 `fetch("leaderboard_data.json")`,无独立数据端点。
  - **F266 README 硬契约逐字复核**:https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md ——`reset()` "Clear per-episode state. Called once at the start of each episode.";shared 动作三键 `action.left_gripper[1]`/`action.right_gripper[1]`/`action.pivot[7]`("Lower-body / pivot target");joint(`action.left/right_arm[7]`)与 ee(`action.left/right_ee_pose_gripper_base[6]`)**互斥单选**;obs:`state.lower_body[15]`("Lower-body proprioception")+4 相机+`observation.language`;**无 IMU/里程计/关节电流/力矩通道**;`action_chunk_size ≥1`、`meta.token` 必带。
  - **F267 英文手册复核**:https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh(经 r.jina.ai)——单模型全 32 任务、混用禁止、**架构不限("World Models, VLAs, and other approaches are all eligible")**、自部署("platform only makes remote API calls and does not provide computing resources")、每任务 10 次=5 泛化×2、tie-break(总平均成功率→步骤分→早提交);任务 wiki 仍登录墙(https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg)。
  - **F268 任务页与 HF 数据键全量**:challenges.html 32 任务+官方指令+演示视频维持(32000 episodes/169 小时);HF collection https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset 32 项维持;全量 408 维持;**HangCup info.json(https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json)v3.0、1043 episodes、194564 frames、41 特征键全量读取——obs:`images.head_stereo_left/right`、`wrist_left/right`、`state.left_arm/right_arm/left_gripper/right_gripper`、`lower_body`、`left_leg/right_leg`、`ee_pose_gripper_base`、`ee_pose_gripper_torso`(双坐标系)、`state_torso`、`waist_state_joint`、`recomputed_ee_valid`;action:`left_arm/right_arm/left_gripper/right_gripper`、`lower_body`、`pivot`、`base_command`、`left_leg/right_leg`、`ee_pose_gripper_base/torso`、`waist_action_joint`、`action_torso`——(commanded action, resulting obs) 成对、覆盖 pivot/躯干/腿/双坐标系 EE,OCE 校准与 PWA 可达建模的原料官方现成;评测接口仅暴露其中与 README 同名的子集(F266),demo 键集是评测键集的超集**。
  - **F269 TTA 适应族(2026-11/12 爆发,全部梯度/记忆级,唯二思想可迁移)**:①**RoboAda https://arxiv.org/abs/2611.30209(2026-11-23)**——「some of the physics that decides whether their plans succeed is not visible…a weakened joint or a lagging controller leaves no trace in the image…the plan is often still right but is executed as if nothing had changed」;预训策略测试时适应看不见的物理,**方向背书:冻结计划、适应执行**;②**GOALPOST https://arxiv.org/abs/2611.41101(2026-11-30)**——TTA(每次 replan 后对最近预测误差做梯度步)使 latent world model 成功率 +25.4 点,但**「its predictions improve mostly in a shared shift, a change common to all candidates, and barely in how they differ between candidates」——增益来自候选共享偏移,非候选区分**;直接指导 OCE:在线只学共享执行偏移,不做候选重排;③Meta-Learned TTA of Latent World Models https://arxiv.org/abs/2612.03543(2026-12-02)——已执行 transition 的更新不必然改进未执行候选的预测(同向批判);④M²AdaptVLA https://arxiv.org/abs/2611.34560(2026-11-25)——视觉+wrench 记忆+预测性 TTA(跨 episode 记忆,评测期踩线);⑤Coordinating Perception and Planning for TTA https://arxiv.org/abs/2611.30739(2026-11-23,驾驶域);⑥Dune(2611.19 后段检索,R32 未再取 id)——零阶梯度优化器做 VLA TTA(权重更新,踩线)。
  - **F270 在线操作适应族(训练类为主,零训练 episode 内校准无占据)**:①SCOUT/Scouting the Dynamics Gap https://arxiv.org/abs/2609.36107(2026-09-28)——action-outcome 反馈+**dynamics-aware meta-learning**(需预训练,弃);②Online Adaptation to Latent Physical Properties https://arxiv.org/abs/2611.06118(2026-11-04)——LdM 学物理属性潜表征,交互中估计(regrasp/接触点适应;训练类);③Reinforcement Learning for VLAs Requires Updating Only a Single Layer https://arxiv.org/abs/2611.37735(2026-11-27)——在线 RL 只更单层(权重更新,踩线);④RefreshGrad(2026-11-19,扩散视觉运动在线采样,训练类);⑤CaAP(2026-11-30,代码即自适应策略冷启动);⑥Rho(2026-09-29,易适配 VLA 基座);⑦Planning to Learn(2026-10-14,GPU 实时鲁棒自适应控制有未来学习保证——「有保证的在线学习」理论锚,OCE 引用其思想但零训练)。
  - **F271 无力传感扰动/动量观测器族(四足-人形遗产,UniBot 栈无占据)**:①**Hold Before You Step https://arxiv.org/abs/2611.38538(2026-11-28)**——**仿真 Unitree G1** 上无力/力矩传感的原地推扰恢复信息需求:「the initial loss of holdable force agreed with the pendulum rate of about 3.7% per 10ms; actuation delay drew on the same (budget)」——决策容得起的是 10ms 级延迟与有限噪声,单源估计不够;直接给 MOB 的延迟/噪声预算标定方法;②FORGE https://arxiv.org/abs/2611.17142(2026-11-12)——force-aware 多粒度人形 loco-manip(需全身策略训练,弃);③A Modal-Space Formulation for Momentum Observer Contact Estimation https://arxiv.org/abs/2505.05041(2025-05-05)——动量观测器接触估计的模态空间形式化(MOB 的理论锚);④From Impact to Insight: Dynamics-Aware Proprioceptive Terrain Sensing(2026-04-02)——本体冲击感知地形(思想同族)。
  - **F272 四足/OOD 回退族**:①**PROOF https://arxiv.org/abs/2611.18305(2026-11-13)**——腿式运动感知退化时的 OOD 检测→分级回退(「Perceptive Robustness via Out-of-Distribution Fallback」);**ZSE 回退表的四足背书:回退层级与触发器设计**;②T2S-MPC(2026-12-02)——实时在线自适应 MPC(高频回路,弃);③QLIMB(2026-12-03)——四足端到端全身 RL(动力学级,弃);④A2I-Calib++(2026-10-21)——腿式多 IMU 主动校准(平台无 IMU,弃);⑤**Active Reachability Learning for Humanoid Recoverability Monitoring https://arxiv.org/abs/2610.33317(2026-10-24)**——人形可恢复性运行时监控学习随机有限期可恢复包络(PWA 稳定性代理的方法外锚);⑥**AnyWM https://arxiv.org/abs/2612.11135(2026-12-07)**——独立世界模型外挂读任意 VLA 轨迹预测隐藏(遮挡)运动:「a standalone world model that enables any VLA」——「VLA 外挂 WM 监工」生态位被占,但其目标为遮挡目标运动预测且需预训练 WM;与 VVS/VIM(零训练验证层)目标不同,列 E106 对比。
- **内部事实**:I-71 ZSE 的五轴变体生成规格/剖面→回退表→预算分配链;I-72 OCE 的 RLS 形式/低维残差参数化/单出口接线;I-73 MOB 的广义动量观测器形式/融合门;I-62 CIA 的 C19/C20。均为**内部构造**。**内部初判**:OCE 每 chunk RLS <1ms 纯 CPU、episode 内生命周期(reset 装载、episode 终即弃);MOB 解析式无模型文件、<5ms;ZSE 离线批处理(评测前/提交前触发,不在线);三件默认关断,E103/E104/E105+E82 双门后开;最终以 E82 规则册人工精读为唯一裁定。
- **工作假设更新**:①零样本评测的正确防御是「评测前自评+回退表」,不是「评测中适应」(F267 每轴 2 次→评测中学习=噪声);②在线学习的合规窄门=episode 内、零训练、只修执行不修计划(F269 RoboAda/GOALPOST 双背书);③值得在线学的只有共享执行偏移(GOALPOST),≤6–12 维足够;④无力传感扰动感知应双源:统计式(VIM d_t)+解析式(MOB),信息需求按 2611.38538 的 10ms 级预算标定;⑤官方 demo 的 (action, obs) 成对数据+双坐标系 EE(F268)使 OCE/MOB 的离线验证免费;⑥teaser 合成性证据维持六项,继续禁止校准(F264);⑦所有新增单开关、默认关,过 HIL-T 台账(R27 维持)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R31;本轮记 **R32**。
- **计数**:R31 活跃 58(P0 19/P1 36/P2 3);R32 新增 **I-71 ZSE(P1)、I-72 OCE(P1)、I-73 MOB(P1)**;活跃 **61**(P0 19/P1 39/P2 3);冻结 **2**(I-22/I-27);无新增冻结;新增 9 条弃用(TTA 梯度类权重更新、跨 episode 在线更新与评测期微调【明示】、记忆增强跨 episode、meta-learned 适应预训练、每 chunk 在线重训、四足 RL 全身控制、高频在线自适应 MPC、多 IMU 系统与校准、AnyWM 式预训 WM 外挂【列观察】)。
- **主线演进**:R17 最难 5 厘米→…→R28 RSM-H→R29 POS-H→R30 VER-H→R31 WIO-H(动作因果链)→R32 **ZOM-H 时间尺度自适应层级(评测前×episode 内×chunk 级)**(第十六层)。全部正交叠加,单开关可回退。

## 1. 算法名称

**ZOM-H:Zero-shot stress-eval × Online execution-calibration × Momentum-observer(时间尺度自适应层级)**
- **I-71 ZSE(Zero-Shot Stress Evaluation,零样本压力自评,P1,本轮新增)**:评测前/提交前批处理:按官方五轴定义生成合成变体(位置抖动/干扰物插入/背景纹理替换/未见物品换名+外观变换/人手注入,E101 工具扩展),对全栈(R30+R31+R32 组件)离线回放→**轴级脆弱性剖面 V={v_axis(成功率,失败模式,组件归因)}**→**回退表 Φ:axis→{组件降级集,预算重分配(VVS 问题配额/N/τ)}**;Φ 由 reset() 装载,I-60 ETS 新事件源 `axis_vulnerable` 消费。不触真机、不校准 teaser、不在线。
- **I-72 OCE(Online Calibration of Execution,episode 内在线执行校准,P1,本轮新增)**:episode 前 k 个 chunk 收集 (commanded, observed) 对(demo/评测同构键 F268);滑窗 RLS 拟合低维执行残差 **θ=(Δp, ΔR, s)∈R^{≤12}**(EE 位置偏置+姿态偏置+尺度);后续 chunk 的执行目标修正 `ee_cmd' = s·ee_cmd+Δp`(姿态同理),**只进 Π_M 投影与 R29 SPG compose 单出口,永不改策略输出**;episode 终即弃(不跨 episode、零训练、不改权重)。GOALPOST 背书:只学候选共享偏移;RoboAda 背书:计划冻结、执行适应。
- **I-73 MOB(Momentum-OBserver,四足遗产解析扰动观测器,P1,本轮新增)**:广义动量观测器(De Luca 遗产,模态空间形式化 2505.05041):`ṗ = τ+τ_ext−Cᵀq̇−g`;残差 `r = K(q̇ − p̂)`,`p=M(q)q̇`;名义动力学用 G1 公开 URDF+demo 标定;**只用关节位置-速度(lower_body[15]+arm joint),零训练、解析、<5ms**;输出接触/扰动广义力估计 r(t)→与 R30 VIM 的 d_t/s2 双源融合(一致性门,冲突仲裁记录入 C20)→I-67 VIM 的 P_detect 提升(命题 80 复测);延迟/噪声预算按 2611.38538(G1 平台,3.7%/10ms 摆率)标定。
- **升级项(不重复计数)**:I-60 ETS 事件源+1(`axis_vulnerable`,ZSE 回退表);I-62 CIA 增 C19(残差有界性)/C20(观测器一致性仲裁);I-65 SPG 与 I-58 BCP 增 OCE 修正入口(单出口 compose);I-67 VIM 增 MOB 融合门;I-63 AOM 存残差轨迹与 r(t) 统计(episode 内);I-49 报告增「时间尺度自适应矩阵+六篇差异表」。
- **方法 0/1/2 维持**:IM-4 四镜头矩阵;PEV→TCE-2;SRS 维持(R31 OPT 提交停时不变)。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63/I-64/I-65/I-66/I-67/I-68/I-69/I-71/I-72/I-73;P2=I-70;L1 快权重与硬门控仍冻结(E82 唯一放行口);I-71/I-72/I-73 默认关断,双门后开。

## 2. 核心思想(十二句)

1. **泛化评测的时间结构是「赛前看不见→赛中每集隔离→每步毫秒级」——自适应也必须分层匹配**:ZSE 管「评测前」、OCE 管「episode 内」、MOB 管「chunk 级」;头部 8 家庭在三个时间尺度上全部空白(F269/F271)。
2. **零样本泛化的正确落点是「赛前知道自己会怎么死」**:5 轴各只测 2 次(F267),评测中学习=噪声堆 trial(R28 弃用维持);teaser 六项合成证据锁死校准(F264);唯一信息增益来自合成压力自评——把 R31 单点注入升级为全栈五轴剖面。
3. **剖面必须变成决策**:PROOF(2611.18305)证明「OOD 检测→分级回退」有效;ZSE 的产出不是报告而是回退表 Φ(axis→降级集+预算重分配),reset() 装载、ETS 消费——自评与执行之间用表说话。
4. **在线学习只有一条合法窄缝:episode 内、零训练、修执行不修计划**。TTA 族(Dune/单层 RL/M²AdaptVLA/SCOUT)全部权重/记忆/预训练级,评测期踩线(F269/F270);RoboAda 指路:「计划仍对、执行已变」时适应执行层。
5. **GOALPOST 告诉我们学什么**:TTA 增益主要来自「所有候选共享的偏移」——所以 OCE 只学 ≤6–12 维共享执行残差(EE 偏置+尺度),不做候选重排、不碰打分;这同时把 OCE 与 I-56 TVS 的分工切开。
6. **OCE 的原料是免费的**:官方 demo 是 (commanded action, resulting obs) 成对数据,EE 双坐标系齐全(F268);RLS 纯 CPU、每 chunk <1ms;episode 终即弃——「每 episode 重置」条款(R266 reset 语义)反而是合规护栏。
7. **四足的遗产是「传感器更少时怎么活」**:UniBot 无力/力矩/IMU(F266)——四足与无力传感人形的经典处境;广义动量观测器 50 年遗产只用关节位置-速度即可解析估计扰动,零训练、毫秒级(F271)。
8. **背书恰好来自 G1**:Hold Before You Step(2611.38538)在仿真 G1 上量化了无力传感推扰恢复的信息需求(摆率 3.7%/10ms、10ms 级决策预算)——MOB 的延迟/噪声预算直接照此标定;VIM 单源统计估计正是该文指出的瓶颈形态。
9. **双源融合是标准解**:MOB(解析、模型基)与 VIM d_t(统计、数据基)互补,一致性门仲裁(C20),P_detect 上行(命题 80 复测);四足文献里传感器融合冗余是生存本能。
10. **组件之间是数据流不是并列件**:ZSE 的 Φ 喂 ETS/CAC/τ;OCE 的 θ 喂 Π_M/SPG(单出口);MOB 的 r(t) 喂 VIM;与 R31 WIO-H 正交——WIO-H 管「动作是什么」(意图→身体→轨迹),ZOM-H 管「执行如何保真」(自评→校准→感知)。
11. **四层栈合体**:R28 RSM+R29 SPG/CAC+R30 VVS/VIM+R31 TIG/PWA/HIP+R32 ZSE/OCE/MOB;全部推理时、单模型、零训练、L0、可单开关;主押注仍是 I-60 ETS。
12. **修剪即聚焦**:TTA 梯度类、记忆增强、meta-learned、四足 RL、高频在线 MPC、多 IMU、AnyWM 外挂——九条弃用,0.6 GPU·天 全部押在 E103–E105 三个可证伪回放上。

## 3. 形式化定义

### 定义 34(I-71:零样本压力自评 ZSE)

**变体生成**:按官方五轴(位置/干扰物/桌面背景/未见物品/人为干扰,F267)构造算子族 Ω={ω_loc(±5–10cm 抖动), ω_dist(非目标物插入), ω_bg(纹理/光照替换), ω_obj(换名+外观变换), ω_hum(人手轨迹注入——E101 工具)};对每任务 t 生成 N_t 个变体 episode(首帧+指令+噪声动作序列)。

**剖面**:全栈回放得 `v_axis = (SR_axis, fail_modes_axis, C_axis)`,C_axis=组件归因(哪个组件的检查项在该轴失败集中)。

**回退表**:`Φ: axis → {D_axis(降级组件集), B_axis(预算重分配:VVS 问题配额/N/τ_ground/τ_intrusion)}`;构造规则:C_axis 中 p95 失败组件降级,该轴预算上调 α·v 反比。

**装载与消费**:`reset()` 读 Φ[task](只读快照);ETS 在轴事件(如 intrusion/d_t 越界)时查 Φ 调整;Φ 离线固化,**评测期不自评、不在线更新 Φ**。单开关 `zse.enabled`,默认关。

### 定义 35(I-72:episode 内在线执行校准 OCE)

**数据流**:episode 前 k0=20 chunk 收集对 `(u_i, y_i)`:u=策略 chunk 的 EE 目标(经 Π_M 前),y=下一 obs 的 `state.*_ee_pose_gripper_base`。

**模型**:执行残差 `y_i ≈ s·f_K(u_i)+Δp+ε_i`,参数 θ=(Δp∈R³, Δε∈R³(姿态小量), s∈R);**滑窗 RLS**(窗口 W=30,遗忘 λ=0.98):`θ̂_i = θ̂_{i-1} + K_i(y_i − ŷ_i)`,协方差正则防发散。

**修正与单出口**:后续 chunk `u'_i = s·u_i+Δp`(姿态同理)→ 送 Π_M 投影(C17)与 SPG compose(单出口);**永不写策略/打分/验证通道**。

**护栏(C19)**:‖θ̂‖ 增速分位监控;修正量 ‖u'−u‖ p95 ≤ ε_oce(缺省 1.5cm);RLS 条件数劣化或残差方差上升→冻结 θ̂ 并告警;episode 终 θ̂ 丢弃。单开关 `oce.enabled`,默认关。

### 定义 36(I-73:动量观测器 MOB)

**名义动力学**:G1 公开 URDF 的 M(q),C(q,q̇),g(q);惯性参数用 demo 轨迹最小二乘标定(离线,一次)。

**观测器**:`p̂ = M(q)q̇`;`ṗ̂ = τ_nom + r − Cᵀq̇ − g`,`ṙ = −L r + L(τ_nom − Cᵀq̇ − g + M q̈_ref)`(实现为标准广义动量残差 `r = K(q̇ − p̂)` 等价形式,模态空间形式化见 2505.05041);**输入仅 q,q̇(lower_body[15]+left/right_arm[7])**;τ_nom=名义执行器模型(demo 标定)。

**融合门**:r(t) 归一化后与 VIM d_t 双源:两源同号超阈→`disturbance_conf` 上调;冲突→记录 C20 仲裁(取保守:置信取低,触发取晚);r(t) 不直接改动作,只作为 I-67 VIM 的证据源。

**预算**:按 2611.38538 标定:决策延迟 ≤10ms(实测 <5ms)、噪声容限由 demo 静息段 r(t) 分位数标定(τ_mob=静息 p99×k)。单开关 `mob.enabled`,默认关。

### 定义 19-R32 扩展(I-62 CIA 新检查项)

- **C19 残差有界性**:OCE 的 ‖θ̂‖ 及其增速、修正量分位数入 HIL-T 台账;p95 修正 >ε_oce 或 RLS 发散征兆(协方差迹爆炸)→自动冻结并降级「仅常值偏置」;关断差分测试(逐位一致)每 episode 抽检。
- **C20 观测器一致性**:MOB r(t) 与 VIM d_t 的同号率/冲突率入账;冲突时段的仲裁决策(取晚触发)记录;静息段误触发率 <1/episode。

**性质**:C19=「校准不能制造新偏差」的必要条件;C20=「双源不能互相欺骗」的必要条件;并入 E85 回归与 E104/E105 闸门。

## 4. 算法步骤

### 离线阶段(增量,接 R31 D24–D27)

```
D28 ZSE 变体生成器与剖面(0.3 GPU·天,E103):五轴算子 Ω 实现(E101 工具扩展)
    →全栈回放→轴级剖面 v_axis→回退表 Φ 构造规则→与锚点一致性检查
D29 OCE 校准审计(0.2 GPU·天,E104):HangCup 等 3–5 任务 demo (action,obs) 对
    →RLS 收敛/误差下降→偏置注入-修正→Π_M/SPG 单出口接线→差分测试
D30 MOB 观测器构建与审计(0.1 GPU·天,E105):URDF 动力学+demo 标定→r(t) 基线
    →接触/扰动注入→ROC vs VIM d_t→融合门→延迟/噪声预算标定
D31 ZOM 矩阵(0 GPU·天,E106):8 家庭×3 组件空白矩阵+六篇差异表→I-49
```

### 在线阶段(t32_reset + 每 chunk t32_step——只在四处增行)

```
def t32_reset(obs0, srv):                    # R31 原样 + 两处新增
    ... (R31 reset 全部原样:S3D/TIG/RSM/裕度地图) ...
    if zse.enabled:
        srv.Phi = load_fallback_table(task)  # 离线固化的 Φ 快照,只读
        ets.bind_axis(srv.Phi)               # axis_vulnerable 事件源注册
    srv.oce = OCE(k0=20, W=30, lam=0.98)     # 清零状态(episode 内生命周期)
    srv.mob = MOB(K, tau_mob)                # 静息分位数阈值已离线标定

def t32_step(obs, srv):
    ... (S3D/BCP/CDS/RSM/AOM/R29/R30/R31 全部原样:HIP 读数/可达检查/
         事件调度/pivot-QP/VIM/VVS/SPG/CAC/N 候选/打分) ...

    # ---- I-72-新1:OCE RLS 更新(<1ms,纯 CPU;默认关)----
    if oce.enabled and srv.chunk_idx >= 1:
        y = obs.ee_pose_gripper_base         # 实测 EE(双臂分别或拼接)
        srv.oce.update(u_prev, y)            # 滑窗 RLS;C19 监控
    # ---- I-73-新2:MOB 残差(<5ms,解析;默认关)----
    r = srv.mob.step(obs.lower_body, obs.left_arm, obs.right_arm)
    # ---- I-67-新3:VIM 双源融合(一致性门,C20)----
    vim_conf = vim.fuse(d_t, r, gate='conservative')
    # ---- I-71-新4:Φ 查表(ETS 内,axis_vulnerable→降级/预算)----
    ... (下游:BCP 投影(Π_M 前,OCE 修正 ee_cmd'=s·u+Δp,单出口)→
         I-58 填充→CDS/SHD→EFE→VVS→SPG compose(含 oce 修正项)→
         CAC→R-Grid 端口(看门狗+HIL-T 采样)) ...
    return chunk
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.Phi=None, srv.oce, srv.mob( reset 清零含 R31 全部)
# HIL-T 台账增列:oce_ms, oce_residual_p95, oce_frozen, mob_ms, mob_conflict_rate,
#   mob_rest_trigger, zse_axis, phi_hits
# 线程安全:OCE/MOB 均主线程同步计算(无新线程);Φ 只读快照
# L1 快权重/硬门控:条件编译,默认关(E82 规则册人工精读为唯一放行口)
```

**叠加次序**:`reset: S3D→TIG(G/实例化)→RSM 谓词→Φ 装载→OCE/MOB 清零`;`step: S3D→BCP 相位/角色→I-64 谓词→I-70 HIP 读数→I-69 可达检查→I-60 事件调度(源+3)→I-63 AOM→I-67 VIM(MOB 融合)→I-65 SPG(ρ_eff+pivot_fix+oce 修正)→CAC→I-56 N 候选→Π_M 投影(含 oce 修正,C17)→I-58 填充→CDS/SHD→EFE→下游→I-66 VVS 异步→R-Grid 端口`

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| ZSE 剖面 | 离线批处理,≤0.3 GPU·天/次 | 评测前/提交前触发;评测期 0 开销(只查表) |
| OCE RLS 更新 | <1ms/chunk,纯 CPU | 滑窗 W=30,θ 维 ≤12;episode 终即弃 |
| OCE 修正 | 逐元素仿射,<0.01ms | 进 Π_M 前与 SPG compose 单出口 |
| MOB 残差 | <5ms/chunk,解析式 | 15+14 维状态;无模型文件推理 |
| 融合门/Φ 查表 | <0.1ms | 常数时间 |
| E103–E106 | 0.6 GPU·天 | E103 0.3+E104 0.2+E105 0.1+E106 0 |
| 总延迟增量预算 | 关键路径:RLS 1ms+MOB 5ms+查表 0.1ms | HIL-T 台账验证 p95/超时率不升 |

**实时性证书**:ZSE 全部离线(评测期只读);OCE/MOB 每 chunk 同步小计算(RLS 1ms+MOB 5ms,远低于 chunk 周期);所有新增单开关;关断=逐位回到 R31 栈(差分测试保证)。

## 6. 正确性论证(命题+论证+实测门)

- **命题 87(共享偏移主导,校准低维充分)**:若执行残差可分解为 ε=ε_shared(episode 内慢变)+ε_idio(候选特异快变),且 Var(ε_shared)≥ρ·Var(ε)(共享占比),则对 θ̂=(Δp,Δε,s) 的最小二乘估计使期望执行误差下降 ≥ρ·‖ε_shared‖²/‖ε‖²,而候选间排序不变(故 I-56 打分无需感知 θ̂)——这正是 GOALPOST 发现的形式化:TTA 增益来自共享 shift(F269)。**可证伪形式**:E104 中残差修正后 EE 误差不降 ≥20%,或修正破坏候选排序一致性 → 命题不成立,OCE 退「仅常值偏置」。**实测门 E104。**
- **命题 88(双源单调提升可检性)**:设 VIM d_t 与 MOB r 对同一扰动事件的检测统计量条件独立给定事件,则融合(OR/加权)的 ROC 曲线逐点支配单源(Petricoin 组合引理);MOB 的解析性使其在低幅值/低频段(统计法需长窗口)占优(F271 摆率论证),融合 P_detect 单调不降。**可证伪形式**:E105 中融合 AUC 低于单源 VIM,或静息误触发 >1/episode → 退「仅 VIM 原样」。**实测门 E105。**
- **命题 89(自评回退的下界保护)**:Φ 的构造规则保证:任何轴上被降级的组件,其在该轴合成回放中的失败贡献 > 其在其他轴的贡献(归因可分);则启用 Φ 后,非目标轴行为与 R31 栈逐位一致(查表只读+事件门),目标轴期望成功率变化 ≥ −降级组件的独立贡献(下界保护:降级不会使目标轴更糟于「无 Φ 的最差组件」)。**可证伪形式**:E103 中启用 Φ 后非目标轴差分不一致,或目标轴回放下降 → 退「仅报告不分配」。**实测门 E103。**
- **命题 79–86(R30/R31,继承)**:VVS 重试增益/VIM 可检性/噪声地板/重试阈值/接地误检/可达单调/预判窗口/提交停时全部维持;命题 80 的 P_detect 由 E105 融合复测(预期只升不降)。

## 7. 实验设计(E103–E106 新增;E86–E102 与 E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E103 | **ZSE 压力自评审计(0.3 GPU·天)** | 五轴算子 Ω(E101 工具扩展);全栈回放;轴级剖面 v_axis;回退表 Φ 构造;剖面→预算分配闭环回放;与锚点(插入/工具垫底 F257、捷径机理 F260)一致性 | 剖面与锚点 ≥3/5 轴一致(A98);闭环最弱轴 +≥1.5pp;非目标轴差分一致;失败→仅报告→仅两轴→关断 |
| E104 | **OCE 残差校准审计(0.2 GPU·天)** | 3–5 任务 demo (action,obs) 对;RLS 收敛(前 20 chunk);EE 误差下降;偏置注入(5–10mm)-修正 ≥70%;滑窗 vs 全窗;Π_M/SPG 单出口接线;关断差分 | 误差降 ≥20%(A99);每 chunk <1ms;候选排序零扰动;失败→仅常值偏置→仅上报→关断 |
| E105 | **MOB 观测器审计(0.1 GPU·天,纯 CPU)** | URDF 动力学+demo 惯性标定;静息 r(t) 分位数→τ_mob;接触/扰动注入;ROC 分幅值段 vs VIM d_t;融合门;延迟测量;2611.38538 预算对标 | 低幅值 AUC ≥VIM+0.05(A100);延迟 <5ms;静息误触发 <1/episode;失败→仅报告→仅 VIM→关断 |
| E106 | **时间尺度自适应矩阵(0 GPU·天)** | 8 teaser 家庭×{赛前自评/episode 内校准/chunk 级观测器}空白矩阵;与 RoboAda/GOALPOST/SCOUT/PROOF/HoldBeforeYouStep/AnyWM 差异表;进 I-49 | 识别 ≥2 个有外部锚的系统层空白;明确「权重级 TTA vs 零训练 episode 内」「预训 WM 监工 vs 零训练验证层」分工;无 GPU |
| E82 扩展 | 规则册人工精读(追加) | 追加条款:④测试时适应/在线机制允许边界(episode 内状态 vs 跨 episode;残差校准是否被判多模型或测试时优化);⑤episode 内计算状态限额;⑥Φ 离线固化+评测期只读的合规性 | 输出 ZSE/OCE/MOB 开/关判定;任何禁止表述→对应件退离线或关断 |
| 继承 | E99–E102/E86–E98/E78–E85 | R31 的 E99–E102(TIG/PWA/HIP/OPT)与更早实验继续 | 按原闸门;R32 不重复 |

> E103–E106 合计 **0.6 GPU·天**;与 R27–R31 在飞实验共享基建(回放注毒工具=ZSE 生成器底座、HIL-T 台账、差分测试框架);三件默认关,各自 E 门+E82 双门后开。

## 8. 风险登记簿 v32(增量,继承 R31)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-OCE-1 残差时变/非低维:RLS 跟不上或拟合噪声** | 修正放大误差 | 滑窗+遗忘因子;C19 有界性监控+自动冻结;修正量 ε_oce 硬上限;退「仅常值偏置」→「仅上报」 |
| **R-OCE-2 合规边界:episode 内状态被裁定为测试时优化** | OCE/ZSE 塌方 | E82 条款④先行裁定;reset() 语义(R266「clear per-episode state」)支持 episode 内生命周期;单开关随时关断 |
| **R-MOB-1 名义动力学失配:URDF 惯性与真机差异过大** | r(t) 基线污染,误触发 | demo 最小二乘标定;静息分位数阈值自标定;C20 冲突仲裁取保守;退「仅 VIM」 |
| **R-MOB-2 灵敏度不足:运动学级动量观测对轻接触不敏感** | 低幅值扰动漏检 | E105 分幅值段 ROC 如实报告;融合门保证不降(P88);仅作第二源不替代 VIM |
| **R-ZSE-1 合成谱失配:变体分布≠真实泛化轴** | 剖面误导预算 | 变体算子严格按官方轴定义构造(F267);与已知锚点交叉验证(E103);报告不分配的保守退路 |
| **R-ZSE-2 自评过拟合:全栈在合成变体上「应试」** | 真实评测增益虚高 | Φ 只含降级/预算两类保守动作,不改权重不改策略;回放-真机增益比在报告 I-49 单列 |
| **R-RULE-1 合规性(继承+扩展)** | 在线机制被判违规 | E82 人工精读唯一裁定;三件默认关;ZSE 纯离线可先行 |
| **R-HEAD-1 teaser 指标合成(维持,六项证据)** | 校准失真 | F264 维持;teaser 罚项维持 |
| **R-VER/POS/RSM/AOM/ETS/CIA/TIG/PWA/HIP(R26–R31 继承)** | 继承不变 | 继承不变;I-71/I-72/I-73 均整项可关断 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-70**:R1–R31 明细继承;**I-71/I-72/I-73 本轮新增**;I-60/I-62/I-63/I-65/I-67/I-49 为升级/接线不重复计数。
- **计数**:活跃 **61**(P0 19 / P1 39 / P2 3);冻结 **2**(I-22/I-27);新增弃用 9 条(TTA 梯度类权重更新、跨 episode 在线更新与评测期微调【明示并入】、记忆增强跨 episode(M²AdaptVLA 类)、meta-learned 适应预训练(SCOUT 类)、每 chunk 在线重训、四足 RL 全身控制(QLIMB)、高频在线自适应 MPC(T2S-MPC)、多 IMU 系统与校准(A2I-Calib++)、AnyWM 式预训 WM 外挂【列观察,E106 对比】)。
- **已知项当前状态**(一行):I-71 ZSE=五轴变体生成+全栈剖面+回退表 Φ+reset 装载+ETS 消费+单开关;I-72 OCE=(commanded,observed) RLS+≤12 维共享残差+Π_M/SPG 单出口+C19 冻结+episode 终即弃+单开关;I-73 MOB=广义动量观测器(URDF+demo 标定)+τ_mob 静息分位+VIM 融合门(C20)+预算标定(2611.38538)+单开关;I-68 TIG/I-69 PWA/I-70 HIP=R31 原样;OPT=投影 QP(C17)+CAC 窗口预算+提交停时(R31);I-66 VVS=问题库实例化(吃 G);I-65 SPG=ρ_eff+pivot_fix+oce 修正;I-60 ETS=事件源+3(axis_vulnerable/reach_fail/intrusion_predicted);I-62 CIA=C1–C20;其余维持 R31 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-71 ZSE 零样本压力自评(P1,本轮新增)**
- **动机**:P-103(评测前对五轴脆弱性无结构化认知;每轴仅 2 次→评测中学习=噪声;teaser 锁死);F267(五轴官方定义=变体生成规格)、F272(PROOF:OOD→分级回退有效)、F264(六项合成证据)。
- **差异**:相对 PROOF(运行时 OOD 检测+回退),ZSE 是**运行前**版本(回退表赛前固化,评测期只查表,零运行时开销);相对 teaser 校准(弃用),ZSE 用**自生成**变体不依赖官方数字;相对 E101 单点注入(验证 HIP),ZSE 是全栈五轴剖面+预算闭环;相对 M²AdaptVLA 记忆类,**零跨 episode 状态**。
- **可行性**:变体算子全部基于已有工具(E101 注入+贴图+文本变换);全栈回放基建=R-Grid/HIL-T 存量;批处理不在线。
- **资源**:E103 0.3 GPU·天;无新模型;评测期 0 开销。
- **步骤**:D28→E103→E82 裁定(Φ 合规)→默认关/双门后开→与 ETS/CAC 联调→HIL-T。
- **风险**:R-ZSE-1/2;退路链:仅报告→仅两轴→关断。

**I-72 OCE episode 内在线执行校准(P1,本轮新增)**
- **动机**:P-102(计划对执行偏,泛化轴是放大器);F269(RoboAda「计划仍对、执行已变」+GOALPOST「增益=共享偏移」)、F268(demo (action,obs) 成对+双坐标系 EE)、F266(reset 语义支持 episode 内生命周期)。
- **差异**:相对 RoboAda(其适应机制含模型级更新,跨任务泛化叙述),OCE **零训练、episode 内、≤12 维、单出口**——单模型条款天然合规;相对 GOALPOST(诊断 TTA 在 WM 规划上的增益),OCE 把「共享偏移」结论转化为执行层校准的**充分维数论证**;相对 SCOUT(meta-learned 预训练),OCE 无预训练;相对 Π_M 投影(可行性修正),OCE 修正**系统性偏差**(互补不重叠)。
- **可行性**:RLS 纯 CPU <1ms;demo 数据现成;回放验证免费;差分测试框架存量。
- **资源**:E104 0.2 GPU·天;无新数据。
- **步骤**:D29→E104→E82 裁定(条款④)→默认关/双门后开→与 Π_M/SPG 联调→HIL-T。
- **风险**:R-OCE-1/2;退路链:仅常值偏置→仅上报→关断。

**I-73 MOB 动量观测器(P1,本轮新增)**
- **动机**:P-104(扰动感知单源,解析遗产闲置);F271(Hold Before You Step:G1 平台信息需求量化+动量观测器只用关节位置-速度;2505.05041 形式化)、F266(lower_body[15]+arm joint 可用)。
- **差异**:相对 VIM d_t(统计式单源),MOB 是**解析、模型基、零训练**第二源,低幅值/低频段占优(F271 摆率论证);相对 FORGE/力感知 RL(需全身策略训练),MOB 纯推理时;相对 2611.38538(仿真 G1 的信息需求测量),MOB 把其预算结论转化为**实测标定协议**;融合门保证 P_detect 单调不降(命题 88)。
- **可行性**:URDF 公开;解析式无学习;<5ms;demo 静息段自标阈值。
- **资源**:E105 0.1 GPU·天;纯 CPU;无新模型。
- **步骤**:D30→E105→E82 裁定→默认关/双门后开→与 VIM/CIA 联调→HIL-T。
- **风险**:R-MOB-1/2;退路链:仅报告不融合→仅 VIM→关断。

### 9.3 升级/修剪(不占新项)

- **I-60 ETS**:事件源+1(`axis_vulnerable`,Φ 驱动);与 reach_fail/intrusion_predicted 合计 +3(R31+R32);不重复计数。
- **I-62 CIA**:C1–C18(R30/R31)+C19(残差有界性)/C20(观测器一致性);并入 E85 回归;不重复计数。
- **I-65 SPG/I-58 BCP**:输入增 OCE 修正项(单出口 compose,关断=逐位一致);不重复计数。
- **I-67 VIM**:增 MOB 融合门(保守仲裁);P_detect 复测门挂 E105;不重复计数。
- **I-63 AOM**:存 θ̂ 轨迹与 r(t) 统计(episode 内);跨 episode 维持弃用;不重复计数。
- **I-49 报告**:增「时间尺度自适应矩阵+六篇差异表+回放-真机增益比」节;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用 9 条**:TTA 梯度类权重更新(Dune/单层 RL)、跨 episode 在线更新与评测期微调(明示并入)、记忆增强跨 episode(M²AdaptVLA 类)、meta-learned 适应预训练(SCOUT 类)、每 chunk 在线重训、四足 RL 全身控制(QLIMB)、高频在线自适应 MPC(T2S-MPC)、多 IMU 系统与校准(A2I-Calib++)、AnyWM 式预训 WM 外挂(列观察);**维持弃用**:R26–R31 全部(字面 IMU/外置传感、VQA 当主策略、chunk 级 critic 主裁判、>7B 验证器、堆 trial、teaser 校准、LLM 规划器、四足运动控制、恒定 N、纯 sim 端到端 RL、评测期 agent 式测试时优化、端到端 WBC/loco-manip RL、力矩级全身 MPC、意图替换动作头、心理理论式人类建模、每帧接地/>3B 接地模型、HumanCOIN 式自训等)。

## 10. 本轮结论

**一句话押注**:R31 WIO-H 全保留、R32 叠加 **ZOM-H 时间尺度自适应层级**;本轮最值得押注的新增点是 **I-72 OCE episode 内在线执行校准(P1)**——它是三个灵感词中唯一同时拿到双外部背书与免费原料的:RoboAda(2611.30209)点名「计划仍对、执行已变、图像里无痕迹」的病理正是零样本泛化轴的失败放大器,GOALPOST(2611.41101)证明在线增益几乎全部来自候选共享偏移(故 ≤12 维 RLS 足够、无需碰打分),官方 demo 的 (action, obs) 成对数据+双坐标系 EE(F268)使校准审计零数据成本,而「episode 内、零训练、只修执行不修计划」是评测期条款下在线学习仅存的合规窄缝;配套 **I-71 ZSE(P1)** 把零样本泛化从被动挨测变成赛前自评+回退表(PROOF 背书),**I-73 MOB(P1)** 用四足 50 年的动量观测器遗产给无力传感的 UniBot 补上解析第二扰动源(G1 平台信息需求已量化,F271)。榜单解剖补刀:8 家庭在「评测前自评/episode 内校准/chunk 级解析观测」三个时间尺度上全部空白,且 teaser 合成性证据维持六项(F264)——本轮 0.6 GPU·天 全部押在 E103–E105 三个可证伪回放上。
<!-- ARTIFACT:END -->
