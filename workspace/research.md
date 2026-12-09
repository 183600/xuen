# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL9 参赛创新研究(灵感循环 R9 · 检索增强生成 / 跨任务泛化 / 自适应控制)· session v3 · 第 9 轮

**本轮随机灵感词**:检索增强生成、跨任务泛化、自适应控制
**上一轮基础**:UB-V3-RL8(灵感词:可解释性/腕部相机/电池管理)。事实库 F1–F66、痛点 P-1~P-25、清单 I-1~I-20、假设 A1–A18、协议 E0–E20、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化修剪」,不推倒重来。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 RL1–RL8 完整记录,本轮记 **R9**,以状态文件实际状态为准。

**指向性复核**:第九轮外部检索(DDG 与 Bing 双反爬均零结果,org events API Not Found)仍无其他「UniBot」匹配;官网首页/challenges 直读与 R8 一致(榜单仍「即将发布」)——继续按「宇树科技 UniBot 世界挑战赛」展开。

**本轮重大核实事件(F63 证伪)**:第九轮直读 unibot_submission README(v2)与 G1_Dex1_Wipe_Table 数据集卡片(Codebase v3.0)发现:**评测接口与训练数据集均含腕部相机**——R8 的 F63「实机无腕部相机/Sim2Real 模态缺口」、P-24、I-3②(Sim 弱监督管线)、A17 整体作废;模态缺口反转为「深度/IR 缺口」(F68)。R8 三探针之一(E20 旧版)的实验前提消失,**以事实核实代替实验裁决**——教训:接口 schema 必须直读官方提交仓库,不能从数据集卡片(且是旧卡片)外推。

## 0. 本轮方法

1. **增量核实(第九轮核查,检索日期 2026-12-09)**:
   - ①**评测接口 v2 全文直读(F67)**:unibot_submission 仅 2 个 commit(v1 2026-06-26;v2 2026-08-21「observation-based frame-skipping stacking + image scaling at the test end + 序列化修改」),main 即 v2;观测目录 12 键:cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist(RGB 480×640 uint8)+双臂[7]+双 ee_pose_gripper_base[6]+双 gripper[1]+lower_body[15]+observation.language——**腕部相机在接口存在,经 obs_delta_indices 声明即接收;接口无 depth/IR 键**;metadata 握手时静态固定(声明策略不可逐步切换);
   - ②**深度缺口反转(F68)**:数据集 v3.0(G1_Dex1_Wipe_Table 全卡)视频流 8 路:head_stereo_left/right(raw)+head_stereo_left_rec/right_rec(rectified)+wrist_left/right+wrist_left_ir/right_ir,AV1 480×640×3 30fps——**训练侧富深度/IR,接口侧 RGB-only**;R8 的「Sim wrist-cam 弱监督」失去必要性(真实 wrist 数据已在库);
   - ③**v2 接口工程特性(F69)**:帧跳过堆叠(偏移例 [-10,-5,-2,0],长时程上下文低带宽)、image_resize 评测端缩放(官方带宽优化背书)、msgpack+websockets 序列化、token 双重校验(metadata.token 握手+meta.token 每步,缺失即 ACTION REJECTED)、N 台测试机器人随机顺序+N 连续端口(8765 起)精确匹配、每步返回形状 (T_a,dim) float32;
   - ④**32 任务权威名单+数据规模(F70)**:HF collection「UniBot-V1 Challenge Dataset」(Sep 11 编制)恰好 32 个 G1_Dex1_* 数据集(全部 Oct 14 更新,各 ~1k episodes,合计 ~32.7k);官网 challenges 标称 32 任务/32000 episodes/169 小时;Hand Convention 钉死 Dex1 夹爪 range 5.5–0.0 open→close——全部 32 任务均为 Dex1 夹爪(非五指手);
   - ⑤**数据集族 11-12 月持续更新+仿真数据集上线(F71)**:11-16~11-20 批量更新/新增 G1_Dex1_Assemble_Stool、Fold_Clothes、Wash_Cherries、Toolbox_Storage(带下划线,区别于集合内 ToolboxStorage)、Tie_Sandal_Straps、Take_Out_The_Fan_And_Turn_It_On、Pink_Tool_Storage_Hard + G1_Brainco_Make_Sandwich(五指手)——**跨任务语料池扩大**;12-03 新增 unitree_sim_isaaclab_usds(IsaacLab 仿真,imagefolder,3.01k rows,8.84GB,README 空卡片)——I-8 腿 A 素材候选;12-08 新增 unitree_pingpong_datasets(非挑战);
   - ⑥**官方语义澄清通道堵塞(F72)**:WMA #48(2026-06-05,追问 ee_action 12D 单位/坐标系/左右顺序)**至今零官方回复**;#47 PR(LeRobot v3→WMA 转换脚本 prepare_lerobot_dataset.py、DGX Spark/Blackwell 支持、Brainco Revo2 部署指南)未合并——GitHub 不是有效澄清通道,须走 Discord/微信/邮件;
   - ⑦**搜索通道持续受限+§6 原文钉死(F73)**:Bing 亦反爬(0 结果);org events API Not Found;§6 英文原文直读确认 F65(per-step response latency and its variability + statistical regularity of the returned actions + well-formed/free of anomalous outliers + irregular interaction patterns)——F65 升级为 F65′ 双重钉死;官网五愿景含「跨任务、跨物品、抗干扰的泛化操作」——「跨任务泛化」灵感词与官方愿景逐字对齐。
2. **词汇交叉**:
   - **「检索增强生成」直读启用→I-12 升级为多粒度检索增强策略**:RAG 的粒度分解(任务级→阶段级→chunk 级)与 I-4′(子目标)/I-10(s5 一致性)/I-11(参数)三条消费链一一对应;新增「负检索」(失败案例库→验证器惩罚);检索键升级为复合键=指令嵌入⊕任务指纹⊕(phasê,接触状态)——与 v2 帧跳过堆叠(长时程上下文)天然配合;
   - **「跨任务泛化」直读启用→I-18 新增任务图谱+课程采样**:32 任务×7 画像→技能原语相似图(approach-grasp-lift-transport-place-release 通用相位链为共享骨架);离线梯度冲突统计监控负迁移;F71 新增语料纳入;任务无关中间量(相位/接触/相对位姿)=跨任务共享表征——**同时是 RAG 检索键与自适应控制调度变量的载体,三词共用同一组中间量**;
   - **「自适应控制」直读启用(以增益调度形态)→I-11 升级为增益调度治理层**:调度变量 u_t=(phasê, P(slip), 扰动概率, Δpose 置信度, H 熵, Θ_t 热状态)→被调参数 θ_t=(速度上限系数, K 采样预算, deadline 系数, 双臂同步耦合强度);θ=f(u_t) 确定性查表/插值,无在线学习,合规;理论对齐:gain scheduling(多工况调参)+DOB 扰动观测(I-15 扰动概率)+MRAC 参考模型(验证器残差驱动修正)——R8 的 I-5⑧ 热感知 deadline 被证明只是本框架特例(Θ_t→deadline 系数),碎片获得理论统一。
3. **深化**:I-11(增益调度统一+检索式参数表)、I-12(多粒度 RAG)、I-18(任务图谱+课程+⑩语料配方)、I-6(相机声明与带宽预算,改写)、I-5(④ 良构性官方化:meta.token 每步/Dex1 clamp [0,5.5]/(T_a,7) 形状断言)、I-3(监督源改真实 wrist RGB/IR)、I-13(三方一致性改真机自检)。
4. **修剪**:**I-3② Sim wrist-cam 弱监督管线退役**(真实数据取代,零域差);**I-14 正式并入 I-18⑩**(跨任务语料配方);活跃清单 **17→16 项**(I-1,3,4′,5,6,8,10,11,12,13,15,16,17,18,19,20)。

## 1. 核实增量(检索日期 2026-12-09,第九轮核查)

- **F67(评测接口 v2 全文直读)** ①[unibot_submission commits](https://api.github.com/repos/unitreerobotics/unibot_submission/commits):仅 v1(06-26)/v2(08-21)两提交,7★/6 fork/0 issue 不变;②[README](https://github.com/unitreerobotics/unibot_submission) §1–§6 直读:观测 12 键含 cam_left_wrist/cam_right_wrist(480×640 RGB uint8);obs_delta_indices「仅声明键才传输」+偏移 ≤0 严格递增+首帧 padding;image_resize 评测端 cv2.resize;control_space joint/ee 互斥;action_chunk_size T_a;§5 N 机器人 N 连续端口两种部署方案(Approach 1 每端口独立进程最稳健/Approach 2 共享模型须自行调度与状态隔离);§6 可信度条款与 F61/F65′ 一致;③含义:**接口是最高权威 schema,此前从数据集卡片外推的口径全部作废重对齐**。
- **F68(深度缺口反转)** ①[G1_Dex1_Wipe_Table 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Wipe_Table)(Codebase v3.0):视频流 head_stereo raw/rec+wrist RGB+wrist IR;观测含双参考系 ee_pose(base/torso)、state_torso[6]、state_d435[6]、recomputed_ee_valid、infrared_valid;动作含 left/right_leg[6]、action_torso、action_d435、base_command[4]、pivot[7]、gripper_controls[4];②接口侧仅 base 参考系+RGB——**训练富通道→接口贫通道的通道不对称(I-15)方向坐实且更丰富**;③含义:深度必须「训练侧监督、推理侧重建/回归」,wrist IR 近场深度只存在于训练侧。
- **F69(v2 接口工程特性)** ①帧跳过堆叠:如 `[-10,-5,-2,0]` 长时程上下文;②image_resize 官方支持(例 240×320,字节减 4 倍);③token 双校验;④N 端口精确匹配;⑤含义:延迟工程(带宽)获得官方旋钮,I-5③ 推理工程包新增「传输预算」维度。
- **F70(32 任务权威名单+规模)** ①[官方 collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset):32 个 G1_Dex1_* 全名单(HangCup/ArrangePlates/ArrangeTestTubes/ZipUp/ColorArrangement/Unlock/DisconnectEthernet/ConveyorSorting/FruitCollection/FoldTowel/OrganizeBookshelf/FruitSorting/SpellRobot/OrganizePencilCase/OrganizeStationery/StackBowls/StoreCups/OrganizeTools/PackDoll/PackBag/PackPhone/StoreEarphones/StorePaddle/PaperCupStacking/PickOutBatteries/ToolboxStorage/PlugCharger/SyringeWaterTransfer/PlugInEthernet/PlacePhotoFrame/RemovePinnedNote/PourOutMedicine),全部 Oct 14 更新、各 ~1k episodes;②官网标称 32000 episodes/169 小时;③Hand Convention:Dex1 夹爪 5.5–0.0 open→close——**32 任务全为 Dex1 夹爪**,与 WMA #46 的 Brainco 五指手(5 DOF/臂)变体互斥。
- **F71(数据集族 11-12 月更新+仿真数据集)** ①[HF API](https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000):263 数据集/248 G1_* 计数不变,但 11-16~11-20 批量更新 7 个非集合 G1_Dex1_*+G1_Brainco_Make_Sandwich;②[unitree_sim_isaaclab_usds](https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds)(12-03,3.01k rows/8.84GB,3D+Image,imagefolder,空卡片)——官方仿真数据首次出现在库内;③含义:跨任务泛化语料池持续扩大;I-8 腿 A 素材候选新增。
- **F72(官方响应通道堵塞)** [WMA issues](https://github.com/unitreerobotics/unifolm-world-model-action/issues):#48(ee_action 12D 语义)06-05 至今零回复;#47 PR(LeRobot v3 转换脚本/DGX Spark)未合并;#46(Brainco 五指手部署)2 评论后搁置——**语义澄清须走 Discord(mhbdQpkf9Z)/微信/邮件(challenge_support@unitree.com)**。
- **F73(搜索受限+官网确认)** ①Bing 反爬(页面 137KB 零 h2 结果),DDG 反爬持续(第九轮);②官网 challenges 直读:32 任务/32000 episodes/169h、参赛 7 步(邮件注册→登录→提交模型→预约测试→本地部署 API→自动连接真机→计分实时上板)、得分点区域 JS 动态加载未取到;③五愿景含「跨任务、跨物品、抗干扰」——泛化轴官方口径再确认。

## 2. 痛点登记(P-24 作废;P-25 保留;P-26/P-27 新增)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| ~~P-24~~ | F63(已证伪) | 「实机无腕部相机」不成立,作废;由 P-26 接替其近场感知关切。 |
| P-25(继承) | F64/F61 | 长 episode 热积累→延迟单调漂移→被 §6 判为波动性;热感知 deadline(R8)继续有效,并被 R9 增益调度框架收编。 |
| **P-26 接口 RGB-only 深度/IR 缺口,而精细插拔/接触任务最依赖深度近场感知** | F67/F68 | PlugCharger/PlugInEthernet/SyringeWaterTransfer/RemovePinnedNote 等精细任务需 cm 级近场几何;接口只发 4 路 RGB;数据集有 head_stereo raw/rec(可训立体匹配)与 wrist IR(近场深度)——深度须「训练监督→推理重建」,重建分支的精度/延迟权衡无人显式处理。 |
| **P-27 官方语义澄清通道堵塞,接口/动作语义歧义的部署期代价高** | F72 | ee 模式 pose 的确切约定、pivot[7] 各维语义、gripper 精度、reset 时限/计分等若存在歧义,真机评测期才发现=灾难(ACTION REJECTED/语义错位);GitHub issues 无响应,规则文档在飞书(需登录);须以 example_env 本地逐键验证+官方群聊/邮件双通道提前澄清。 |

## 3. 灵感词交叉分析(三条线交汇于治理层)

- **「检索增强生成」→I-12 多粒度 RAG(P0 升格)**:任务级(检索相似任务→子目标先验,I-4′ 消费)/阶段级(检索相似 phasê 段→chunk 候选,I-10 消费)/chunk 级(检索最近邻动作→验证一致性,I-10 s5);**负检索**:失败案例库(矫正事件 I-19 产物)→验证器惩罚项;复合键=指令嵌入⊕任务指纹⊕(phasê,接触状态);参数检索(RAG×自适应控制交汇):检索相似状态下成功 episode 的治理参数记录→θ_t(兜底保守默认)。
- **「跨任务泛化」→I-18 任务图谱+课程(P0 深化)**:32 任务按技能原语建图(单手抓放 23 项/精细插拔 6 项/软物变形 2-3 项/双手协调 FoldTowel-ZipUp 等),图邻域指导采样权重与增强配对(相似任务互迁移,远端任务防负迁移);任务无关中间量(相位时钟/9 状态接触机/相对位姿)作为跨任务共享表征注入 trunk 多任务头;F71 新增 7 语料+Brainco 语料入⑩配方(语义审计后)。
- **「自适应控制」→I-11 增益调度(P0 升格)**:见「0. 词汇交叉」;**合规要点**:θ=f(u_t) 为静态确定性映射(离线标定),无在线参数更新,不碰「单模型」口径;**安全要点**:u_t 超界/低置信时回落保守默认 θ_safe;调度表本身可由 E21 离线标定+检索增强。
- **三词交汇(本轮核心洞察)**:**「检索增强的自适应治理层」**——RAG 提供参数来源(检索历史成功记录),自适应控制提供参数作用形式(增益调度),跨任务泛化提供中间量载体(相位/接触/相对位姿既是检索键也是调度变量);全部复用既有在线中间量,零训练开销、零在线学习、可审计(日志即决策解释),直接对标 §6 可信度与五轴泛化双计分面。

## 4. 深化与修剪记录

- **I-11 升格(P0)**:八机制→「增益调度治理层」:①–⑦ 保留(R8 版),⑧ 决策日志升级为「调度决策日志」(记录 u_t→θ_t 映射与规则命中);新增⑨ **增益调度器**(u_t→θ_t 查表+线性插值+保守兜底)与⑩ **检索式参数表**(相似 episode 治理记录检索,冷启动默认);E3 闸门扩展+E21 裁决。
- **I-12 升格(P0→多粒度 RAG)**:三粒度+负检索+参数检索;E9 闸门扩展(检索原型补「参数检索」臂)。
- **I-18 深化(P0)**:新增「任务图谱+课程采样」与⑩ 跨任务语料配方(吸收 I-14,F71 语料入池);E15 闸门扩展。
- **I-6 改写(P0)**:从「模态缺口补偿」改为「相机声明与带宽预算」:声明策略(wrist 全程声明与否=全局静态,E20a 裁决)、stack 偏移设计(帧跳过长上下文)、image_resize 目标选择(带宽-精度矩阵)、深度重建分支(立体 RGB 在线重建,head_stereo raw/rec 训练监督,推理 RGB-only)。
- **I-5 深化(P0)**:④ 良构性官方化(meta.token 每步必带/Dex1 clamp [0,5.5]/(T_a,dim) float32 形状断言);⑧ 热感知 deadline 归入 I-11⑨ 调度框架(Θ_t 为 u_t 一维);九件套结构不变。
- **I-3 简化(P0)**:② Sim 弱监督管线退役→监督源=数据集真实 wrist RGB/IR(混合 I-15 滑移标签);9 状态+概率+熵输出不变;wrist 相机成为**可选推理输入**(I-6 声明裁决后定)。
- **I-13 简化(P1)**:第八机制三方一致性改为**真机自检**(head 推导 vs FK vs wrist 观测,推理时可在线计算,无需 λ(t) 衰减设计);E20 改向支持。
- **I-3② 退役;I-14 并入 I-18⑩**;活跃清单 16 项。

## 5. 下轮计划

1. **E21 增益调度回放探针(新,0.5 GPU·天,CPU 为主)**:32 任务数据离线回放,固定参数 vs 增益调度 vs 检索式参数三臂,注入扰动(干扰物/人为干扰模拟)+热漂移曲线→A19/A20 裁决;
2. **E20 改向 wrist/深度探针(0.5 GPU·天)**:a) wrist 声明消融(声明 vs 不声明,代理环境);b) 立体深度重建(SGBM 基线 vs 轻量学习式,推理 RGB-only 精度/延迟);c) resize×相机路数×stack 的带宽-延迟矩阵;
3. **继承闸门继续**:E18 双臂探针(lead-lag 先验表)→A15;E19 可信度探针(热感知联测)→A16/A18;E16 矫正事件→A13;E17 WMA-0 gated 申请+unitree_sim_isaaclab_usds 内容审计(3.01k rows 是何场景);
4. **规则问题清单追加(P-27 驱动)**:飞书规则文档全文获取、ee/pivot 语义澄清(邮件+Discord 双通道)、N 机器人数量、wrist 相机实物确认、reset 时限/计分、可解释性日志是否需提交;
5. **通道**:获批账号、WMA-0 gated 申请、runs/leaderboard 上线监控、GitHub 监控(unibot_submission v3 预警)、Google Patents(检索增强策略/增益调度相关专利)。

---

**本轮核心洞察**:第九轮核实证伪了 R8 的 F63(接口与数据集**均有**腕部相机),模态缺口反转为「深度/IR 缺口」——这再次证明**接口直读优先于一切外推**;三个灵感词(检索增强生成/跨任务泛化/自适应控制)没有新增模块,而是把 I-12(检索)、I-18(泛化)、I-11(治理)三条既有线拧成一股绳:**「检索增强的自适应治理层」——用跨任务共享中间量(相位/接触/相对位姿)作调度变量,用历史成功 episode 检索治理参数,用确定性增益调度作用于每一步推理**;零训练开销、零在线学习、全链路可审计,同时对标 §6 可信度条款与五轴泛化,且把 R8 的热感知 deadline、接触驱动同步、扰动响应等碎片收编为统一框架——这是低成本高确定性下,把「工程稳定性」升级为「理论统一的调度资产」的一步。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL9 产物:UniBot-V1 参赛创新点清单 v9(R9 · 检索增强生成 / 跨任务泛化 / 自适应控制)

## 1. 事实库 v9(F1–F62 继承;**F63 作废**;F64–F66 继承;F67–F73 本轮新增,检索日期 2026-12-09 第九轮)

- F1–F9 见 RL1;F10–F20 见 R2;F21–F33 见 R3;F34–F41 见 R4;F42–F49 见 R5;F50–F56 见 R6;F57–F62 见 R7;F64–F66 见 R8(F61 §6 可信度条款经第九轮英文原文直读升级为 F65′ 双重钉死;F64 热约束继续有效)。
- **F63 作废**:「数据集/实机无腕部相机」被 F67/F68 证伪(R8 引用的三个旧 README 不代表 v3.0 现状);由 F67/F68/P-26 接替。
- **F67(评测接口 v2 全文直读)** ①[commits API](https://api.github.com/repos/unitreerobotics/unibot_submission/commits):v1(2026-06-26)→v2(2026-08-21,frame-skipping stacking+image scaling+序列化修改),此后零提交;②[README](https://github.com/unitreerobotics/unibot_submission) 直读:观测 12 键——`cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist`(480×640 RGB uint8)+`left/right_arm[7]`+`left/right_ee_pose_gripper_base[6]`+`left/right_gripper[1]`+`lower_body[15]`+`observation.language`;**无 depth/IR 键**;obs_delta_indices 决定「发什么+怎么堆叠」(偏移 ≤0 严格递增,首帧 padding),metadata 握手时**静态固定**;image_resize 评测端缩放;control_space joint/ee 互斥;token 双校验(metadata.token+每步 meta.token);§5 N 机器人+N 连续端口(8765 起)精确匹配,Approach 1(每端口独立进程,最稳健)/Approach 2(共享模型+自调度+状态隔离);③含义:接口为最高权威 schema;腕部相机经声明即可用;声明策略全局静态。
- **F68(深度缺口反转)** [G1_Dex1_Wipe_Table 全卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Wipe_Table)(Codebase v3.0):视频流 8 路=head_stereo_left/right(raw)+rec(rectified)+wrist_left/right+wrist_left_ir/right_ir,AV1 480×640×3 30fps;观测另含双参考系 ee_pose(base/torso)、state_torso[6]、state_d435[6]、recomputed_ee_valid、infrared_valid;动作含 leg[6]、action_torso、action_d435、base_command[4]、pivot[7]、gripper_controls[4];**训练富(深度/IR/双参考系)→接口贫(RGB-only/base-only)通道不对称坐实**。
- **F69(v2 接口工程特性)** 帧跳过堆叠(例 `[-10,-5,-2,0]`);image_resize(例 240×320,字节 −4×);msgpack+websockets;每步返回 (T_a,dim) float32——延迟工程新增「传输预算」官方旋钮。
- **F70(32 任务权威名单+规模)** [官方 collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)(Sep 11):恰 32 个 G1_Dex1_*(HangCup,ArrangePlates,ArrangeTestTubes,ZipUp,ColorArrangement,Unlock,DisconnectEthernet,ConveyorSorting,FruitCollection,FoldTowel,OrganizeBookshelf,FruitSorting,SpellRobot,OrganizePencilCase,OrganizeStationery,StackBowls,StoreCups,OrganizeTools,PackDoll,PackBag,PackPhone,StoreEarphones,StorePaddle,PaperCupStacking,PickOutBatteries,ToolboxStorage,PlugCharger,SyringeWaterTransfer,PlugInEthernet,PlacePhotoFrame,RemovePinnedNote,PourOutMedicine),全部 Oct 14 更新、各 ~1k episodes(合计 ~32.7k);官网标称 32000 episodes/169h;**Hand Convention:Dex1 夹爪 5.5–0.0 open→close,32 任务全为 Dex1 夹爪**。
- **F71(数据集族 11-12 月更新+仿真数据集)** ①[HF API](https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000):263/248 计数不变,但 11-16~11-20 批量更新 G1_Dex1_Assemble_Stool/Fold_Clothes/Wash_Cherries/Toolbox_Storage/Tie_Sandal_Straps/Take_Out_The_Fan_And_Turn_It_On/Pink_Tool_Storage_Hard+G1_Brainco_Make_Sandwich;②[unitree_sim_isaaclab_usds](https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds)(12-03,IsaacLab 仿真,3.01k rows/8.84GB,空卡片)——官方仿真数据首次入库,I-8 腿 A 素材候选;③12-08 unitree_pingpong_datasets(非挑战)。
- **F72(官方响应通道堵塞)** [WMA issues](https://github.com/unitreerobotics/unifolm-world-model-action/issues):#48(ee_action 12D 单位/坐标系/左右顺序语义)2026-06-05 至今**零官方回复**;#47 PR(LeRobot v3→WMA 转换脚本/DGX Spark 支持)未合并;#46(Brainco 五指手,5 DOF/臂,无腕部 pitch/yaw)搁置——澄清须走 [Discord](https://discord.gg/mhbdQpkf9Z)/微信/challenge_support@unitree.com。
- **F73(搜索受限+官网确认)** Bing 反爬(0 结果)、DDG 反爬(第九轮)、org events API Not Found;[官网 challenges](https://unibot.unitree.com/challenges.html) 直读:32 任务/32000 episodes/169h、参赛 7 步、得分点 JS 加载未取到、规则文档在[飞书中](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)/[英](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh);五愿景含「跨任务、跨物品、抗干扰」。

## 2. 假设区 v9(A1–A16 继承;A17 作废→A17′;A18 继承;A19–A20 新增)

- A1–A16 同 R8(A2 榜首<30% 连续九轮不可核;A13 挂 E16;A14 挂 E17;A15 挂 E18;A16 挂 E19);A18(热感知)继续挂 E19,且被 I-11⑨ 收编。
- **A17 作废→A17′(新,高置信,闸门 E20)**:wrist 相机(RGB,数据集真实监督+接口真机可用,零域差)使接触/滑移判别 F1 ≥ +5pt(对比头部-only 基线);若声明带宽代价超 deadline 预算则降级为「低分辨率 wrist(≤160×120)仍 +3pt」;E20a 裁决声明与否。
- **A19(新,中高置信,闸门 E21)**:增益调度治理(u_t→θ_t)比固定参数治理在注入扰动(干扰物/人为干扰)+热漂移的离线回放中,平均成功率 +2pt 以上且 p99 波动不劣化。
- **A20(新,中置信,闸门 E21)**:检索式参数表(相似状态成功 episode 治理记录)优于或持平手工设计表,且冷启动保守默认兜底下无退化;若显著优于手工表→参数表维护成本大幅下降(32 任务×5 轴组合爆炸的正解)。

## 3. 基线(继承 BL-1~BL-11;新增 BL-12/BL-13)

BL-1~BL-9 同 R7;BL-10(无可解释性日志)/BL-11(静态 deadline 无热重置)同 R8。
**BL-12(新)= 固定参数治理(θ 常量,不随 u_t 调度)——I-11⑨⑩ 归因对照。**
**BL-13(新)= 接口声明头部双路-only(无 wrist、无长堆叠)——I-6 声明策略与 wrist 增益归因对照。**

## 4. 创新点清单 v9(活跃 16 项;I-3② 退役;I-14 并入 I-18⑩;I-2→I-14a→I-18、I-9→I-13⑥ 谱系保留)

### I-1 阶段化再标注【P1 · 继承】
同 R8(32 任务全名单——F70 权威名单入表;7 类画像;相位时钟 phasê+conf_phase 显式输出;双臂 Δφ)。**微扩**:任务标签对齐 F70 官方名单与 collection 元数据(~1k episodes/任务),画像表补「精细插拔 6 项」类目(PlugCharger/PlugInEthernet/DisconnectEthernet/Unlock/RemovePinnedNote/SyringeWaterTransfer——深度/近场敏感,P-26 主战场)。

### I-3 本体接触推断器【P0 · 简化后更实】
同 R8 骨架(9 状态 L/R×{free,contact,slip} 联合机、概率+熵输出、驱动 I-11⑦ 同步);**关键变化**:监督源=数据集真实 `wrist_left/right`(RGB)+`wrist_left_ir/right_ir`(近场深度,训练侧)+I-15 滑移标签( squeeze/gripper_controls)——**Sim 弱监督管线②退役(零域差替代)**;推理侧 wrist 输入由 I-6 声明裁决(E20a):声明→接触头吃 wrist RGB(近场 cm 级);不声明→头部-only 退化模式(F68 深度重建分支补偿)。
- **差异**:BL-13 头部-only 为对照;现有方案(假设用 WMA)无显式接触机。
- **资源**:标注管线 CPU 为主;E11 闸门。**风险**:wrist 声明带宽代价(E20a/c 矩阵裁决)。

### I-4′ 检查点感知分层(ER-1 规划头)【P1 · 继承】
同 R8(observation.language 坐实);**微扩**:子目标先验接入 I-12 任务级检索(F70 名单+画像键);双臂子目标扩展视 E18a 结果。

### I-5 交互可信度工程【P0 · 继续深化(九件套;⑧ 归入 I-11⑨ 调度框架;④ 官方化)】
- **动机**:F61/F65′ §6 条款(延迟波动性+统计规律性+well-formed)计分面;F64 热漂移;F67 接口工程新旋钮。
- **九件套**:①deadline 调度(静态部分);②降级阶梯(全路径→单 chunk→余段续走/常速外推);③推理工程包+**新增传输预算**(image_resize 官方缩放、4 路×480×640×3≈3.5MB/步的带宽治理、AV1 硬解仅训练侧);④**良构性官方化**:meta.token 每步必带(缺失=ACTION REJECTED)、Dex1 gripper clamp [0,5.5]、(T_a,7/6) float32 形状断言、joint/ee 互斥键校验——全部有 F67/F70 官方依据;⑤reset 期预计算(检索预热/指令嵌入/首块候选);⑥部署并发架构(N 端口:Approach 1 进程隔离为默认臂——最稳健官方推荐;Approach 2 共享后端为重模型备选,自研调度+状态隔离);⑦统计公示(p50/p99/抖动+动作统计);⑧热感知动态 deadline(Θ_t→deadline 系数,归入 I-11⑨);⑨结构化可解释性日志(相位/接触/同步/Δpose/规则命中/调度决策)。
- **差异**:BL-10/BL-11/BL-12 全对照;**资源**:E19 扩展+E21;**风险**:带宽-延迟权衡(E20c 矩阵),token/形状错误=零分事故(本地 example_env 全流程压测兜底)。

### I-6 相机声明与带宽预算【P0 · 改写(灵感词:跨任务泛化→观测层泛化适配)】
- **动机**:F67/F68——接口 RGB-only、声明全局静态、深度缺口 P-26;「跨任务泛化」在观测层的含义=同一套声明/预处理适配全部 32 任务(含近场精细任务)。
- **设计**:①声明策略矩阵:4 路全声明 vs 3 路(缺 wrist×1) vs 2 路(头部-only)×resize 目标(480×640/240×320/192×256)×stack 长度(1/4/帧跳过 [-10,-5,-2,0])→E20c 带宽-延迟-精度矩阵定标(目标:每步传输+推理 ≤ deadline);②wrist 裁决:E20a(A17′);③**深度重建分支**:head_stereo raw/rec 训练轻量立体匹配(SGBM 基线对照),推理 RGB-only 在线重建近场深度→I-3/I-13 消费;④首帧 padding 语义(接口规范)训练侧复刻。
- **差异**:BL-13 对照;**资源**:0.5 GPU·天(E20);**风险**:深度分支延迟(小分辨率+蒸馏);立体标定差异(raw vs rec 用 rec 对齐)。

### I-8 官方世界模型离线利用——双腿+蒸馏+兜底【P1 · 继承+素材扩展】
同 R8(腿 A 仿真合成挂 E17b;腿 B 毫秒级后果头挂 E17c;E17a 自训前向动力学兜底);**素材扩展**:[unitree_sim_isaaclab_usds](https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds)(F71,3.01k rows/8.84GB)入腿 A 审计清单(域差/格式/场景覆盖待查,下轮);DiverseManip「可用于世界模型」表述继续有效。

### I-10 测试时块搜索+学习验证器【P1 · 微扩】
同 R8(K 自适应级联联动 deadline;后果头=I-8 腿 B;检索一致性=I-12b);**微扩**:K 采样预算成为 I-11⑨ 被调参数(接触/扰动高风险→K↑,自由空间→K↓——搜索算力随风险自适应,自适应控制第二落点);负检索惩罚(I-12 失败案例)进验证器打分。E2/E17/E19 闸门。

### I-11 增益调度治理层【P0 · 升格(灵感词:自适应控制主落点)】
- **动机**:F61/F65′ 可信度计分面;五轴泛化(位置/干扰物/背景/未见物品/人为干扰)下固定阈值失配——同一速度上限在自由空间保守浪费、在接触段危险,同一 deadline 在冷机/热机失配(P-25);手工调参随 32 任务×5 轴组合爆炸(P-26 姊妹痛点);自适应控制理论(gain scheduling/DOB/MRAC)提供合规映射。
- **设计(⑩机制)**:①trigger/squeeze 4→1 蒸馏映射 ②速度上限治理 ③尾部治理 ④恢复/I-19 标签 ⑤仲裁 ⑥pivot[7](F68 官方语义:vx,vy,angle_z,…,height) ⑦双臂同步(P(slip)/P(contact) 驱动;lead-lag 相位失配→慢臂等待) ⑧调度决策日志 ⑨**增益调度器**:u_t=(phasê, P(slip), 扰动概率, Δpose 置信度, H 熵, Θ_t)→θ_t=(速度上限系数, K 预算, deadline 系数, 同步耦合强度),静态查表+线性插值,超界回落 θ_safe;⑩**检索式参数表**:相似状态成功 episode 的治理记录检索→θ_t(兜底 θ_safe;冷启动=手工表)。
- **差异**:BL-12 固定参数对照;R8 各碎片(热 deadline/接触同步/扰动响应)收编为 u_t 各维;**合规**:无在线学习,静态确定性映射;**资源**:E21 0.5 GPU·天+手工表初始标定 1 人日;**风险**:调度表过拟合离线分布(保守兜底+边界限制+检索增强),u_t 估计噪声(平滑滤波)。

### I-12 多粒度检索增强记忆库【P0 · 升格(灵感词:检索增强生成主落点)】
- **动机**:RAG 粒度理论与 UniBot 三条消费链同构;32 任务通才模型单靠参数记忆易混淆相似任务(如 OrganizeStationery/OrganizePencilCase/OrganizeTools 三姐妹任务);F69 帧跳过堆叠提供长时程上下文键。
- **设计**:①**任务级**:指令嵌入⊕任务指纹→相似任务→子目标先验(I-4′ 消费);②**阶段级**:⊕phasê→相似阶段段→chunk 候选先验(I-10 粗筛);③**chunk 级**:⊕接触状态→最近邻动作→验证一致性分(I-10 s5);④**负检索**:失败/矫正案例库(I-19 产物)→验证器惩罚;⑤**参数检索**:相似状态→治理参数(I-11⑩);⑥reset 期预热(I-5⑤)。
- **差异**:R8 版仅任务级;BL 对照=无检索;**资源**:索引构建 CPU 为主,E9 扩展;**风险**:检索延迟(ms 级 FAISS 内存库可控);相似任务混淆(复合键消歧,E9 验证)。

### I-13 身体图式自洽与本体不变性【P1 · 简化】
同 R8 七机制+第八机制**改义**:跨模态三方一致性改为**真机在线自检**(head 观测推导手部位姿 vs FK vs wrist 观测——wrist 真机可用后,该自检可在推理时计算,作为 I-5⑨ 日志的诊断量与 I-11 调度变量之一:自检残差大→观测不可信→θ 保守化);**λ(t) 衰减设计退役**(无 Sim 依赖);深度重建分支的立体一致性并入(F68 raw/rec 监督)。E10+E20 闸门。

### I-15 通道不对称蒸馏【P1 · 强化(F68 新实证)】
同 R8 骨架;**主战场更新**:训练富通道清单(F68 实证)=head_stereo raw/rec(立体深度)、wrist IR(近场深度)、torso 参考系 ee_pose、state_d435、recomputed_ee_valid、infrared_valid、gripper_controls[4]→接口贫通道(base 参考系+RGB-only)——蒸馏方向:深度/IR 辅助监督(深度重建分支 I-6③/接触头 I-3)、双参考系一致性(FK 校验 I-17)、squeeze→gripper 4→1 映射(I-11①)。

### I-16 情报与差异化布局【P3 · 继承】
同 R8(社区监控/任务级画像叙事);**微扩**:WMA #48 无回复(F72)→官方响应慢是普遍约束的情报确认;监控 unitree_sim_isaaclab_usds 卡片填充动态。资源≤1 人日。

### I-17 动作空间工程【P1 · 继承】
同 R8(三臂选型/零空间重定向 FK 一致性/gripper 4→1);**微扩**:control_space joint vs ee 的选型实验(E14)新增官方语义约束(F67 互斥+F68 base 参考系)与 WMA #48 语义风险(P-27)——**ee 模式的 pose 语义未经官方确认前,joint 模式为默认臂**(风险最低,joint 目标语义无歧义)。

### I-18 泛化轴定向增强工具包【P0 · 深化(灵感词:跨任务泛化主落点)】
同 R8(五族+⑥传输对齐+⑦动作侧+⑧轴级记分卡+⑨类别×轴映射+第六族挂 I-8);**新增**:
- **⑩任务图谱+课程采样**:F70 名单×I-1 画像→技能原语相似图(approach-grasp-lift-transport-place-release 共享相位链;姐妹任务簇:Organize×3/Store×3/Pack×3/Arrange×3;精细簇:Plug/Disconnect/Unlock/Syringe)——图邻域指导采样权重(近邻互迁移↑)、增强配对(相似任务共享增强参数)、远端防负迁移;离线梯度冲突统计监控;
- **⑪跨任务语料配方(吸收 I-14)**:F55 60+ 非挑战任务清单+F71 新增 7 语料(Assemble_Stool/Fold_Clothes/Wash_Cherries 等)+G1_Brainco_Make_Sandwich(跨末端执行器,语义审计后)——非挑战语料为「泛化储备油料」,全部需语义审计(I-20⑤ 同原则);
- 与 I-12 复合键、I-11 调度变量共用任务无关中间量。E15 闸门扩展。

### I-19 遥操作伪影挖掘与目标精炼【P1 · 继承】
同 R8(矫正事件检测器+四消费端);**微扩**:矫正事件库接入 I-12④ 负检索与 I-11⑩ 参数检索的「失败屏蔽」(检索时排除失败段邻域)。E16 闸门。

### I-20 双臂协调先验包【P1 · 继承】
同 R8 五件套(定标器/相对位姿头/lead-lag 先验/9 状态接触机/镜像门控);**微扩**:F70 确认双手协调任务集中在 FoldTowel/ZipUp(软物)等,双臂先验投放按 F70 名单重标定;Δpose/Δφ 显式输出继续(R8)。E18 闸门。

## 5. 统一部署架构 v9(单模型合规视图 · 增益调度+多粒度 RAG 汇入在线路径)

```
【云侧 · 离线一次性】
  F70 32 数据集(~32.7k episodes) → E10 通道审计(F68 富通道清单标注) 
  → I-1 阶段化再标注(任务图谱构建⑩:7 画像×32 任务→技能原语图) ⊕ I-19 矫正事件库(→I-12④ 负检索+I-11⑩ 失败屏蔽)
  → I-15 富通道蒸馏标签(深度/IR/双参考系) ⊕ I-13 自洽特征(真机三方自检量定义)
  → I-17b 零空间重定向 ⊕ I-18 五族增强+⑩课程采样(图邻域权重)+⑪语料配方(F55+F71,语义审计)
  → [E17b/c] I-8 腿A 仿真合成(usds 审计后)/腿B 离线 rollout→蒸馏毫秒级后果头(└E17a 兜底)
  → I-3 接触头训练(真实 wrist RGB/IR 监督+I-15 滑移标签;9 状态概率输出)
  → I-6③ 立体深度重建分支(head_stereo raw/rec 监督;推理 RGB-only)
  → I-12 多粒度索引(任务级⊕阶段级⊕chunk 级⊕参数记录库) → I-11⑨ 调度表离线标定(E21) → 量化校准[E19b] → 工件打包

【边缘 · 在线】(N 端口;Approach 1 进程隔离默认臂;评估前预热稳态)

reset()(每 episode;时限未知→保守压预算):
  instruction+obs₀ → 指令嵌入缓存[I-5③] → 任务指纹 → I-12 任务级/阶段级检索 → I-4′ 子目标 P=[g₁..g_K]
    ⊕ I-5⑤ 预计算 ⊕ 热重置(Θ_t>τ → sleep(min(cooldown, budget))+降频预热)[I-5⑧]

get_action(obs)(每 chunk):
  u_t ← (phasê[I-1], P(slip)[I-3], 扰动概率[I-15], Δpose 置信[I-20], H 熵[I-3], Θ_t[热])
  θ_t ← I-11⑨ 增益调度(u_t 查表+插值;超界→θ_safe) ← I-11⑩ 参数检索(相似 episode 记录,兜底手工表)
  obs[I-6 声明:头部双路+wrist?(E20a);resize;stack(帧跳过长上下文)] → 共享 trunk(单模型)
     ├─ 动作头×K[K 预算=θ_t.K;I-10 级联:粗筛→分歧才扩采] → I-17a 规范化表征 → 输出适配
     ├─ phasê/Δφ(I-1) ⊕ 接触分布/熵(I-3) ⊕ Δpose/conf(I-20) ⊕ 扰动概率(I-15) ⊕ 后果头(I-8 腿B)+s5 检索一致性(I-12③)
     └─ 深度重建分支(I-6③,RGB-only) → 接触/滑移近场补偿
  验证器选块(I-10,含负检索惩罚) → 治理层(I-11 ①–⑦,θ_t 作用) → I-5④ 良构性守卫
    (meta.token 每步/Dex1 clamp[0,5.5]/(T_a,dim) float32/joint-ee 互斥)
  → 返回 chunk + 结构化日志(I-5⑨:u_t→θ_t 调度决策+phasê/contact/Δpose/规则命中/latency/thermal)
  §6 统计公示:延迟分布+动作统计规律性+调度命中率
```
合规检查:单策略类三成员(metadata/get_action/reset)、单 trunk、K 采样=推理时计算、**增益调度=静态确定性映射(无在线学习)**、检索=离线索引+在线查表、蒸馏/增强/世界模型全部=离线工件——在线仅毫秒级头+查表,逐项通过。

## 6. 优先级矩阵 v9

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | **I-11 增益调度治理层(⑨调度器+⑩参数检索;R8 碎片收编)** | 高(理论成熟+全确定性映射) | 高(可信度+五轴泛化双对标) | 低 | E21 |
| P0 | I-12 多粒度检索记忆库(任务/阶段/chunk+负检索+参数检索) | 高 | 高(相似任务消歧+验证器增益) | 低中 | E9 扩展 |
| P0 | I-18 泛化增强(⑩任务图谱课程+⑪语料配方) | 高 | 高(五轴+跨任务官方愿景) | 低中 | E15 扩展 |
| P0 | I-5 交互可信度工程(九件套;④良构性官方化) | 高(官方 §6/F67 条款) | 高 | 低 | E19/E20c |
| P0 | I-3 接触推断器(真实 wrist 监督;Sim 管线退役) | 高 | 高(近场精细任务) | 低 | E11/E20a |
| P0 | I-6 相机声明与带宽预算(声明矩阵+深度重建) | 高 | 中高(全任务延迟底座) | 低 | E20 |
| P1 | I-15 通道不对称蒸馏(F68 新实证强化) | 中高 | 高 | 低 | E10/E11 |
| P1 | I-13 身体图式自洽(八机制;自检量真机化) | 中高 | 中高 | 低 | E10/E20 |
| P1 | I-20 双臂协调先验包(F70 名单重标定) | 中高 | 高 | 低 | E18 |
| P1 | I-1 阶段化再标注(任务图谱底座) | 高 | 高 | 低 | — |
| P1 | I-10 测试时搜索(K=被调参数+负检索) | 高 | 中高 | 中 | E2/E21 |
| P1 | I-8 世界模型双腿(usds 素材入审计) | 中 | 高 | 中高 | E17 |
| P1 | I-17 动作空间工程(joint 默认臂,P-27 风险规避) | 中 | 高 | 中 | E14 |
| P1 | I-19 遥操作伪影挖掘(负检索联动) | 高 | 中高 | 极低 | E16 |
| P1 | I-4′ 检查点分层(检索消费端) | 中高 | 高 | 中 | E4 |
| P3 | I-16 情报与差异化 | 高 | 中 | ≤1 人日 | — |

变化 vs R8:I-11/I-12 升格 P0(增益调度+多粒度 RAG);I-18 深化(⑩⑪);I-6 改写(声明矩阵+深度重建);I-3 简化(真实数据);I-13 简化(λ 设计退役);I-14 并入 I-18⑪ 退役;活跃 17→16 项。

## 7. 验证协议 v9(E0–E19 继承;E20 改向;E21 新增)

- E0–E19 同 R8(E16→A13;E17→A14;E18→A15;E19→A16/A18)。
- **E20 wrist/深度/带宽探针(改向,0.5 GPU·天)**:a) wrist 声明消融(声明 vs 不声明,代理环境对齐 F67 接口)→A17′/I-6 声明裁决;b) 立体深度重建:head_stereo raw/rec 训练,SGBM 基线 vs 轻量学习式,推理 RGB-only 近场深度精度/延迟→I-6③/I-3;c) **带宽-延迟矩阵**:相机路数(2/3/4)×resize(480×640/240×320/192×256)×stack(1/4/帧跳过)→每步传输字节与端到端延迟实测→I-5③/I-6 定标。
- **E21 增益调度回放探针(新,0.5 GPU·天,CPU 为主)**:a) 32 任务离线回放,三臂对照(固定参数 BL-12/增益调度/检索式参数),注入扰动(干扰物出现/人为拖拽模拟)+热漂移曲线→A19/A20 裁决;b) 调度表灵敏度(u_t 各维消融:去 Θ_t/去 P(slip)/去 phasê);c) θ_safe 兜底正确性(超界注入);d) 检索式参数 vs 手工表的维护成本对比(32×5 组合覆盖率)。

## 8. 风险登记簿 v9(增量,继承项略)

| 风险 | 影响 | 缓解 |
|---|---|---|
| ~~Sim wrist-cam 弱监督域差~~ | ~~I-3②~~ | **风险关闭**(管线退役,真实数据替代) |
| wrist 声明带宽超 deadline(3.5MB→5.2MB/步) | I-6/I-5③ | E20c 矩阵先行;wrist 低分辨率(≤160×120);声明静态不可切换故宁保守 |
| 深度重建分支推理开销 | I-6③ | 小分辨率+蒸馏;失败退 RGB 直接回归接触头 |
| 增益调度表过拟合离线分布 | I-11⑨ | θ_safe 兜底+调度边界限制+检索增强;E21b 灵敏度消融 |
| u_t 估计噪声(相位/接触误判→误调度) | I-11⑨ | u_t 平滑滤波;低置信回落 θ_safe;⑧日志事后审计 |
| ee 模式语义未确认(WMA #48 教训) | I-17 | joint 模式默认臂;ee 仅在官方书面确认后启用;example_env 逐键压测 |
| token/形状错误=ACTION REJECTED 零分事故 | I-5④ | F67 官方规范逐条断言;run_client 全流程日检 |
| 接口 v3 潜在变更(wrist/深度键增删) | I-6/I-3 | unibot_submission 监控预警;声明策略参数化一键切换 |
| 规则文档在飞书需登录(规则全文未核) | 全局 | 邮件申请账号时同步索取规则 PDF;Discord 置顶检索 |
| (继承)榜单未上线、热估计误判、日志开销、镜像手性、蒸馏口径、多端口互阻、DDG/Bing 反爬 | — | 同 R7/R8 缓解 |

## 9. 下轮迭代议程

1. **E21 增益调度回放(新)→A19/A20 定论**;**E20 改向(声明消融+深度重建+带宽矩阵)→A17′ 定论**;**E18/E19 续跑**→A15/A16/A18——总成本 ≤1.5 GPU·天,CPU/GPU 可并行;
2. **继承闸门**:E16→A13;E17 WMA-0 gated 申请+unitree_sim_isaaclab_usds 内容审计(下载 8.84GB 抽样:场景类型/相机配置/与 G1 真机域差)→I-8 腿 A 启用裁决;E10 通道审计(F68 清单);E15 轴级记分卡;E9 检索原型(补参数检索臂);
3. **规则与情报**:飞书规则全文、N 机器人数量、wrist 实物确认、reset 时限/计分、可解释性日志提交要求(P-27 清单,邮件+Discord 双通道);unitree_sim_isaaclab_usds 卡片填充监控;
4. **按探针修剪**:E21 否定→I-11⑩ 退手工表、⑨ 保守化;E20a 否定→I-3/I-6 wrist 臂退役退 BL-13;E20b 否定→深度分支砍掉;E17 通过→I-8 腿 A 启用第六族。

---

**本轮结论(最值得押注的一句话)**:当前最值得押注的创新点是 **I-11「增益调度治理层」(+I-11⑩ 检索式参数表)**——本轮三个灵感词(检索增强生成/跨任务泛化/自适应控制)恰好把它从 R8 的碎片集合(热 deadline/接触同步/扰动响应)拧成理论统一的框架:调度变量 u_t 全部复用既有在线中间量、被调参数 θ_t 覆盖速度/K 预算/deadline/同步耦合、映射全确定性(合规零风险),且「检索式参数表」用 RAG 思路一举化解 32 任务×5 轴的手工调参组合爆炸——E21 回放探针 0.5 GPU·天即可裁决,是当前**确定性×影响×成本比**最优的头寸;I-12 多粒度 RAG 与 I-18 任务图谱课程为并行 P0 头寸,E20 改向(真实 wrist+深度重建+带宽矩阵)下轮定 I-3/I-6 生死。
<!-- ARTIFACT:END -->