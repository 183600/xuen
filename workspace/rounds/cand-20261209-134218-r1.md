# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL14 参赛创新研究(灵感循环 R14 · 机械臂抓取 / 夹爪控制 / 关节空间控制)· session v3 · 第 14 轮

**本轮随机灵感词**:机械臂抓取、夹爪控制、关节空间控制
**上一轮基础**:UB-V3-RL13(灵感词:视觉感知/语音交互/视觉问答)。事实库 F1–F100、痛点 P-1~P-48、清单 I-1~I-30(24 项活跃)、假设 A1–A39、协议 E0–E41、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化修剪」,不推倒重来。
**本轮新增判断**:R12 的 MPT 管「放得准不准」(度量孪生),R13 的 SAVV 管「任务完成没有」(语义孪生);但 32 项任务**全部以「先抓住」开始**,而 API 无力/触觉(F90/F102),抓取成败、运输中滑移、插入卡阻在接口层都没有直接信号。本轮三个灵感词恰好拼出**第三个孪生——执行/接触孪生**:机械臂抓取给出「抓没抓住」的判定对象,夹爪控制给出「夹爪开度 commanded-vs-actual」这条免费信号,关节空间控制给出「关节跟踪误差=外部约束」这条免费信号。接口复核给出两个决定性事实:(1) 观测含 `observation.state.left/right_gripper [1]`(实际开度),且 `obs_delta_indices` 支持本体历史堆叠——官方示例本身就对夹爪/关节声明了 `[-4,-2,0]` 历史(F102/F108);(2) 数据集同时含 `action.*_gripper`(指令)与 `state.*_gripper`(实际)的 30fps 同步对(F104)——**接触签名可以完全离线从 33k 段公开演示上预训练,不需要真机时间**。本轮把它做成 **GCS(Grasp-Contact Sentinel,抓取-接触哨兵)**,附两条支线:I-32 夹爪重定时(GTM)、I-33 控制空间战略选型(JSM)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 RL1–RL13 完整记录,本轮记 **R14**。

**指向性复核**:第十四轮外部检索仍只匹配「宇树科技 UniBot 世界挑战赛」;官网 challenges 仍为 32 任务/32,000 演示/169 小时;leaderboard 仍 Coming Soon;未发现其他 UniBot 赛事。继续按 Unitree G1 平台展开。

## 0. 本轮方法

1. **增量核实(第十四轮外部核查,检索日期 2026-12-09)**:
   - **赛事/榜单**:leaderboard 复核仍「Coming Soon」;challenges 页不变(32 任务/32,000 演示/169 小时;提交流程「成功率与步骤分自动计算,结果实时反映到排行榜」;任务卡带「得分点(满分 100)」占位)。「榜首<30%」继续作为工作假设。
   - **接口(本轮重大增量)**:obs 目录明确 `state.left/right_gripper [1]`=夹爪实际开度、`left/right_arm [7]`、ee_pose xyz+rpy、`lower_body [15]`;`obs_delta_indices` 的键决定发送哪些观测、值声明时间堆叠(非连续偏移如 [-10,-5,-2,0] 合法;language 必须 [0]);action 里 `left/right_gripper [1]`(目标夹爪指令)与 `pivot [7]` 是 **joint/ee 两模式共享通道**;`control_space` 在 metadata 声明、`"joint"`/`"ee"` **互斥且按服务器进程固定**(env `UNIBOT_CONTROL_SPACE`),**不能每步切换**;chunk 形状 (T_a,·),index 0 先执行;§6 明确逐步延迟/波动与**动作统计规律**可能随成绩一起公布(对 GTM 类调制是合规约束)。
   - **数据**:`G1_Dex1_<Task>` 命名确认(HF 上另有 Fold_Towel/Organize_Tools/Pour_Medicine 等变体名与 DiverseManip/DualRobot 等非挑战数据集,挑战集合选 32);HangCup info.json:v3.0、1043 段、194,564 帧、30fps;features 同时含 `observation.state.left/right_gripper [1]`(实际)与 `action.left/right_gripper [1]`(指令)、`action/state.left/right_arm`、`action.gripper_controls [4]`(语义未核)、`recomputed_ee_valid [1] int8`(EE 位姿有效性标志)、base/torso 两套 EE 位姿;相机名 head_stereo_left/right+wrist_left/right(与提交 API 名不同,映射仍待确认)。
   - **文献**:滑移/抓取失败检测以触觉为主(GelSight、事件相机、视触觉、指尖力);最小传感方案(柔顺自传感手、单轴指尖力盲抓 98.3%、力矩差分抓取 100%)都依赖额外传感;**「纯夹爪开度+关节位置+视觉」零触觉方案仍是空位**。动作接口研究证明 joint/ee 执行通路属性在接触密集任务(PegInsert/GearMesh/NutThread)上改变中位成功率 0.645–1.000;VLA+接口适配层(codec/残差)是适配硬件动作空间的主流路径;动量观测器系证明「仅内部传感器做外部接触估计」可行但依赖动力学模型——我们改用数据驱动签名,不建动力学模型。
2. **词汇交叉**:
   - **机械臂抓取**:保留「抓取状态判定+有界重抓+视觉夹持确认」;弃用「独立抓取位姿检测器替代策略抓取」(与基座重复、单模型风险)、「离线最优抓取规划」(延迟、与 chunk 提交冲突)。
   - **夹爪控制**:保留「夹爪相位机+开度签名+chunk 内重定时+预抓开度」;弃用「力控/阻抗控制」(无力传感、evaluator 底层控制器不可改)、「改夹爪硬件/加触觉」(不可行,合规风险)。
   - **关节空间控制**:保留「关节跟踪误差签名(接触/卡阻/碰撞检测)+control_space 战略选型+关节空间微调选项」;弃用「每步模式切换」(接口互斥,F103)、「全身力矩/动量观测器」(无力矩数据、动力学模型不完整)。
   - **三词共振**:机械臂抓取(判定对象)→夹爪控制(宽度通道)→关节空间控制(跟踪误差通道)= **GCS**;GTM 与 JSM 分别是夹爪侧与关节侧的执行器支线。GCS 与 MPT/SAVV 组成「三孪生」:度量(放得准)、语义(做没成)、接触(抓没住/卡没卡)。
3. **深化**:
   - **I-31(新增 P0)——GCS**:三签名(开度 commanded-vs-actual、关节跟踪误差、腕部视觉夹持确认)+校准融合 `q_hold/q_contact/q_block`→PSV 增加 GRASP/LIFT 相位与运输门(`q_hold≥τ_h` 才可运输)、SAVV 的 `holding(obj)` 谓词获得物理证据通道、有界重抓(每 episode≤1 次)、DONE 需「目标处释放事件」(开手事件+位置验证)。
   - **I-32(新增 P1)——GTM**:只调制 chunk 的夹爪维(关闭时机提前/延后、按 MPT 物体尺寸设预抓开度),臂/关节路径不动;安全构造上不碰主轨迹;受 §6 动作统计可信度约束(确定性、平滑)。
   - **I-33(新增 P1,条件)——JSM**:ee/joint 按提交二选一;数据集含双空间动作,action expert 可任选空间微调;插入/铰接族用 E45 对比后定;关节模式附带「跟踪误差签名更直接 + 无 IK 奇异放大」两个接触层收益。
   - **升级**:I-28 PSV 增加 GRASP/LIFT 相位与运输门;I-29 SAVV 的 holding 谓词降级为「GCS 为主、VQA 为辅」;I-11 硬规则加「未观测到目标处释放事件不得宣布 DONE」;I-5 预算梯加入 GCS(<1ms 常开);I-19 负例供给加入「轨迹腐蚀」家族;I-17 动作空间工程由 JSM 具体化;I-6 腕部裁剪预算服务夹持确认。
4. **修剪**:
   - **吸收 I-3(接触推断)**:GCS 是其完全版,合并编号,不保留双份。
   - **不新增「抓取检测器」独立项**(并入 I-31);**不做任何力/触觉相关项**(接口无);**不推翻 MPT/SAVV**(三孪生互补)。
   - 活跃 24→**26 项**(吸收 I-3,新增 I-31/I-32/I-33;核心 P0 9 项)。

## 1. 核实增量(检索日期 2026-12-09,第十四轮)

### F101 榜单仍未发布
- leaderboard 复核仍「Coming Soon」;challenges 页 32 任务/32,000 演示/169 小时不变;提交流程七步(注册→提交模型→提测预约→本地部署→自动连接评测→成功率与步骤分自动计算并实时反映到排行榜);任务卡「得分点(满分 100)」为占位。runs 页沿用 R13(同日)结论。「榜首<30%」仍为工作假设。
- 来源:https://unibot.unitree.com/leaderboard.html ;https://unibot.unitree.com/challenges.html ;检索日期 2026-12-09。

### F102 观测目录(本轮精确化)
- `observation.state.left/right_gripper [1] float32`=**夹爪实际开度**;`left/right_arm [7]`=关节状态;`left/right_ee_pose_gripper_base [6]`=xyz+rpy;`lower_body [15]`;`observation.language` 标量 str。
- `obs_delta_indices`:键=发送哪些观测(未声明不发送),值=时间堆叠偏移(≤0、严格递增、非连续合法;历史不足用首帧填充;language 必须 [0]);`image_resize` 按键缩放(如腕部 128×128)。
- §6:逐步延迟与波动、返回动作的统计规律可能随成绩公布;建议延迟平稳、动作形态规整、避免异常离群。
- 来源:https://github.com/unitreerobotics/unibot_submission ;检索日期 2026-12-09。

### F103 动作目录与控制空间(本轮精确化)
- 共享通道:`meta.token`;`action.left/right_gripper [1]`=目标夹爪指令(**joint/ee 两模式都必须返回**);`action.pivot [7]`=下机身/转位目标。
- joint 模式:`action.left/right_arm [7]`=目标关节位置;ee 模式:`action.left/right_ee_pose_gripper_base [6]`=目标 EE 位姿;`control_space` ∈ {"joint","ee"},**互斥,metadata 声明 + 服务器 env `UNIBOT_CONTROL_SPACE` 固定**;chunk (T_a,·),index 0 先执行。
- 来源:https://github.com/unitreerobotics/unibot_submission ;检索日期 2026-12-09。

### F104 数据集侧的指令/实际同步对
- HF 命名 `unitreerobotics/G1_Dex1_<Task>`(含 Fold_Towel/FoldTowel、Organize_Tools/OrganizeTools、Pour_Medicine/PourOutMedicine 等变体;另有 DiverseManip/DualRobot_Clean_Table/Wipe_Table/Erase_Board 等非挑战集)。
- HangCup info.json:v3.0、1043 段、194,564 帧、30fps、unitree_g1;features 含 `observation.state.left/right_gripper [1]` **与** `action.left/right_gripper [1]`(指令/实际同步)、`action/state.left/right_arm`、`action.gripper_controls [4]`、`action.pivot [7]`、`recomputed_ee_valid [1] int8`、base/torso 两套 EE 位姿;相机 head_stereo_left/right+wrist_left/right 480×640@30 av1。
- 含义:**开度签名与关节跟踪误差签名可完全离线预训练/标定**(33k 段公开演示),不需要真机时间;EE 跟踪签名可用 base 系位姿 + `recomputed_ee_valid` 掩码。
- 来源:https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json ;https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ;检索日期 2026-12-09。

### F105 抓取/滑移检测文献:触觉主导,零触觉是空位
- 触觉系:GelSight 接触力场熵滑移检测 95.61%(2303.00935);事件相机「抓稳无事件、滑移即事件」(2503.04838);视触觉 Transformer 抓取(2112.06374);FruitTouch 视触觉夹爪(2602.18991);分布式接触力物理滑移检测(2109.11504);T-MO 多指滑移检测(2010.01928)。
- 最小传感系(仍需额外传感):柔顺自传感手——弹性传动本体感知接触、无外部传感器(2611.32937);单轴指尖力+关节本体盲抓 98.3%(2602.07326);直接驱动力矩差分 Δτ 观测、仅关节位置+力矩差抓取 100%(2609.29031);Haptic-ACT 抓取失败检测+恢复训练(2506.18212);果实采摘相位依赖传感选择、>90%(2604.24906)。
- 重抓闭环:ShapeGrasp 失败→形状修正→重抓,两指 91%(2605.02347);旋转滑移检测+闭环重抓(GelSight,2108.00301);MAT 触觉闭环重抓(1909.04787)。
- **空位**:以上全部依赖触觉/力/力矩传感;UniBot API 无力/触觉(F102),「纯开度+关节位置+视觉」的抓取状态校验未见现成方案。
- 来源:https://arxiv.org/abs/2303.00935 ;https://arxiv.org/abs/2503.04838 ;https://arxiv.org/abs/2112.06374 ;https://arxiv.org/abs/2602.18991 ;https://arxiv.org/abs/2109.11504 ;https://arxiv.org/abs/2010.01928 ;https://arxiv.org/abs/2611.32937 ;https://arxiv.org/abs/2602.07326 ;https://arxiv.org/abs/2609.29031 ;https://arxiv.org/abs/2506.18212 ;https://arxiv.org/abs/2604.24906 ;https://arxiv.org/abs/2605.02347 ;https://arxiv.org/abs/2108.00301 ;https://arxiv.org/abs/1909.04787 ;检索日期 2026-12-09。

### F106 动作接口研究:通路属性改变成败
- Same Label, Different Interface(2610.38104):joint 空间位置/速度接口的执行通路属性(物理缩放/EMA 滤波/反馈律)在 PegInsert/GearMesh/NutThread 上改变中位成功率 0.645–1.000;结论:动作接口比较必须报告执行通路——直接支持「control_space 选型是战略决策」。
- VLA 后训练适配动作接口:时序手部动作 codec+DAgger+残差 RL,5 任务 100%(2609.19666);CoorDex(G1+WUJI 手):joint 空间 PPO 同预算失败,latent 残差可训(2606.23680);DMAT:joint 空间 chunk 直接建模、单步推理、50N 干预下鲁棒(2610.41643)。
- 来源:https://arxiv.org/abs/2610.38104 ;https://arxiv.org/abs/2609.19666 ;https://arxiv.org/abs/2606.23680 ;https://arxiv.org/abs/2610.41643 ;检索日期 2026-12-09。

### F107 无力矩外部接触估计的可行性边界
- 动量观测器系(MOB-Net,IJRR 2025):仅内部传感器(编码器+IMU)估计外部关节力矩做碰撞检测,但依赖动力学模型且模型不确定性显著劣化估计(2402.11221)。
- 我们的适配:UniBot 无力矩观测、动力学模型不完整;GCS 不建动力学模型,直接从数据学「command-vs-actual 残差签名」(差分去偏置思想与 2609.29031 的 Δτ 观测同源)。
- 来源:https://arxiv.org/abs/2402.11221 ;检索日期 2026-12-09。

### F108 官方示例的本体历史堆叠
- example_policy.py:OBS_DELTA_INDICES 官方示例本身声明 `left/right_gripper: [-4,-2,0]`、`left/right_arm: [-4,-2,0]`、EE 位姿 [-4,-2,0];IMAGE_RESIZE 腕部 128×128、高位 240×320;gripper 命令在两种模式都返回。
- 含义:本体历史堆叠是官方预期用法——GCS 的时序签名窗口可以由接口免费提供,服务端也可自行维护缓冲。
- 来源:https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py ;检索日期 2026-12-09。

## 2. 新增痛点(P-49~P-52,接 R13 的 P-1~P-48)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-49 抓取状态不可观测** | F90/F102/F104/F105 | API 无力/触觉;32 项任务全部以抓取开始;抓取失败级联(浪费步数→步骤分;晚发现→成功率);成功-only 演示隐藏重抓行为;触觉文献方案全部不可用 |
| **P-50 chunk 内夹爪时序错配** | F103/F106 | chunk (T_a,·) 一次性提交;关手时机被 T_a 步提前承诺;对齐误差→空抓/夹偏;人为干扰轴在运输中碰撞持物→滑移无人知晓(无触觉) |
| **P-51 control_space 二选一的战略代价** | F103/F106 | joint/ee 互斥且按提交固定;ee 依赖 evaluator 的 IK/执行通路(2610.38104 证明通路属性在接触密集任务上改变成败);joint 需策略原生输出关节(数据集含双空间动作,可任选微调);选错不可中途换 |
| **P-52 免费接触信号未被利用** | F102/F104/F108 | 开度 commanded-vs-actual、关节跟踪误差、EE 一致性都是接口免费信息,但通才 VLA 的训练目标是模仿 action、不建模 actual-vs-command 残差;榜单头部大概率未系统利用(工作假设) |

## 3. 灵感词交叉分析(含直读与弃用理由)

- **机械臂抓取**:直读「抓取状态五分类(empty/contact/holding/slipping/blocked)+ 有界重抓闭环」;空抓(关到底但无物)、滑移(持物中开度漂移)、卡阻(推进无进展)都有可学习的签名。弃用:独立抓取位姿检测器(与基座重复)、离线最优抓取规划(延迟、与 chunk 冲突)。
- **夹爪控制**:直读「夹爪相位机(APPROACH 预开→CLOSE→LIFT 验持→TRANSPORT 监控→RELEASE 验放)+ 开度签名 + chunk 内重定时」。夹爪指令是共享通道、低维、局部,是 chunk 内唯一可安全调制的自由度。弃用:力控/阻抗(无力传感、底层控制器不可改)、加触觉(不可行)。
- **关节空间控制**:直读「关节跟踪误差=外部约束检测器 + control_space 战略选型 + 关节空间微调选项」。跟踪误差是「免费接触传感器」;奇异附近 EE→关节指令放大(命题 16)让插入族倾向 joint 模式。弃用:每步模式切换(接口互斥)、动量观测器(无力矩、模型不完整)。
- **三词共振**:抓取(判定对象)→夹爪(宽度通道)→关节(跟踪误差通道)= **GCS**;输出 `q_hold/q_contact/q_block` 三个校准概率,喂 PSV(相位与运输门)、SAVV(holding 谓词物理证据)、治理(未释放不得 DONE)、重抓(有界)。GTM/JSM 是其在「修改动作」与「选择动作空间」两个方向的延伸。

## 4. 深化与修剪记录

- **I-31 新增 P0(核心)**:GCS;形式化/命题 14–17 见产物区 §6.1/§8。
- **I-32 新增 P1**:GTM 夹爪重定时;只调制夹爪维;E44 闸门。
- **I-33 新增 P1(条件)**:JSM 控制空间选型;E45 闸门;数据集双空间动作支持任选微调。
- **升级**:I-28 PSV 加 GRASP/LIFT 相位与运输门;I-29 SAVV holding 谓词改为「GCS 主证、VQA 复核」;I-11 硬规则加「目标处释放事件」;I-5 预算梯 GCS 常开(<1ms);I-19 负例加轨迹腐蚀;I-17 由 JSM 具体化;I-6 腕部裁剪服务夹持确认。
- **修剪**:吸收 I-3→I-31;不为力/触觉写任何代码(F102);不为每步模式切换写代码(F103)。活跃 24→**26 项**(P0 9:P0 列表见产物区 §6.4)。

## 5. 下轮计划(先离线、后在线;先 8 任务、后 32)

1. **E42 GCS 离线标定(0.3 GPU·天)**:33k 段演示抽取 (指令,实际) 开度/关节同步对;自动标注 close/hold/release/transport 事件;小 MLP 签名分类器+按族校准;负例=轨迹腐蚀(冻结/延迟/滑移坡道/跨段拼接);测 AUROC/ECE/延迟;闸门:hold-vs-empty AUROC≥0.90、slip AUROC≥0.80、ECE≤0.12、<1ms;失败→只做 episode 末夹持确认。
2. **E43 GCS 在线 A/B(0.5 GPU·天+机时)**:3 臂(BL-27 / +开度签名 / +GCS 全量)×8 抓取密集任务×30 episode;测成功率/步数/重抓成功率/假重抓/漏检滑移/p99;闸门:+3pt(在 BL-27 抓取失败≥15% 的任务上)、假重抓≤5%、无族回退>2pt;失败→关闭重抓,只做 failure detection。
3. **E44 GTM 夹爪重定时(0.3 GPU·天+机时)**:同 8 任务 A/B;测首抓成功率、步数、碰倒率、动作统计平滑度;闸门:首抓+5pt、步数不增>2%、碰倒不升;失败→关闭重定时,只留预抓开度。
4. **E45 JSM 控制空间对比(0.4 GPU·天+机时)**:插入/铰接族(PlugCharger/PlugInEthernet/DisconnectEthernet/ZipUp/Unlock)ee vs joint(同栈、关节模式用 action.left_arm 微调);测成功率/卡阻检测/p99/奇异事件;闸门:插入族+5pt 或卡阻检测显著更优;失败→ee 模式,只保留 EE 跟踪签名。
5. **规则/数据通道**:邮件确认 control_space 是否有官方建议/限制、单模型定义、延迟上限、步骤分公式、相机名映射;下载 8 任务;监控 leaderboard/runs。
6. **基座**:WLA-1.0-Base 优先(Apache-2.0;action expert 可微调;数据集含双空间动作);VLA-0 备选(CC BY-NC-SA);不混两策略。
7. **按闸门修剪**:E42 失败→episode 末确认;E43 失败→关重抓;E44 失败→关重定时;E45 失败→ee+EE 签名;§6 动作统计风险→GTM 确定性平滑。
8. **资源**:E42–E45 合计约 **1.5 GPU·天**(离线)+机时;E42 不占机时,先离线后在线。

---

**本轮核心洞察**:无力/触觉的接口里,「抓没抓住」并非不可观测——夹爪开度的 commanded-vs-actual 差与关节跟踪误差是两条免费、<1ms、可离线预训练(F104 同步对)的接触签名;把它们与腕部视觉夹持确认做校准融合,就是 32 项任务共同的第一阶段(抓取)与共同风险(运输滑移/插入卡阻)的**执行孪生**。它与 MPT(度量)、SAVV(语义)组成三孪生,且 GTM(夹爪重定时)与 JSM(控制空间选型)把接口契约(control_space 互斥固定、chunk 提交、§6 动作统计)变成可利用的工程杠杆。

**本轮最大风险**:可变形物(FoldTowel/PackDoll)开度签名失效、插入推进与卡阻混淆(有意接触≠受阻)、假重抓碰倒目标物;若 E42 AUROC<0.80、E43 假重抓>5% 或族回退、E44 碰倒率上升,立即退化为「episode 末夹持确认+failure detection」;数据集控制器与评测控制器的签名分布差异(R-G-6)用首 episode 在线校准兜底。**可观测前兆**:在线开度/关节残差分布与离线标定明显漂移,或 q_hold 与腕部视觉确认持续冲突。

**一句话押注**:最值得押注的是 **GCS——把「夹爪开度 commanded-vs-actual」与「关节跟踪误差」两条免费接触签名,加上腕部视觉确认,融合成校准的抓取-接触哨兵,喂给 PSV 运输门/SAVV holding 谓词/有界重抓/释放验证;它是无力/触觉接口下唯一的接触感知层,可完全离线预训练,且直接服务成功率与步骤分双指标**。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL14 产物:UniBot-V1 参赛创新点清单 v14(R14 · 机械臂抓取 / 夹爪控制 / 关节空间控制)

## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F101–F108 为本轮(检索日期 2026-12-09)公开来源核查;F1–F100 继承 R1–R13,本轮只做复核,不重复展开。
- **内部事实**:F77–F80 是内部探针/模拟结果,不是官方公开数据;引用时标注「内部」。
- **工作假设**:「榜首成功率<30%」与「头部未系统利用接触签名」均无法从公开榜单核实(leaderboard 仍 Coming Soon,F101),仅作战略假设。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R13;本轮记 **R14**。
- **计数**:R13 活跃 24 项;本轮**吸收 I-3(接触推断)入 I-31**(GCS 是其完全版),新增 I-31(GCS,P0)/I-32(GTM,P1)/I-33(JSM,P1)→ 活跃 **26 项**(P0 9,P1 17)。
- **本轮主线**:R12 MPT=度量孪生(放得准),R13 SAVV=语义孪生(做没成),R14 **GCS=执行/接触孪生(抓没住/卡没卡/滑没滑)**。三孪生共用基座与物体 ID,互相喂证据,不互相替代。

---

## 1. 事实库 v14

### 1.1 本轮新增/复核事实(F101–F108)

| ID | 公开事实 | 来源 |
|---|---|---|
| **F101** | leaderboard 复核仍「Coming Soon」;challenges 页 32 任务/32,000 演示/169 小时不变;提交流程七步,「成功率与步骤分自动计算,结果实时反映到排行榜」;任务卡「得分点(满分 100)」占位 | https://unibot.unitree.com/leaderboard.html ;https://unibot.unitree.com/challenges.html |
| **F102** | 观测目录精确化:`observation.state.left/right_gripper [1] float32`=**夹爪实际开度**;`left/right_arm [7]` 关节;`ee_pose_gripper_base [6]` xyz+rpy;`lower_body [15]`;`obs_delta_indices` 键=发送哪些观测、值=时间堆叠偏移(≤0 严格递增,非连续合法,历史不足首帧填充;language 必须 [0]);`image_resize` 按键缩放;§6 逐步延迟/波动与**动作统计规律**可能随成绩公布 | https://github.com/unitreerobotics/unibot_submission |
| **F103** | 动作目录:`meta.token`;`action.left/right_gripper [1]`=目标夹爪指令(**joint/ee 共享**);`action.pivot [7]` 共享;joint 模式返回 `left/right_arm [7]` 目标关节位置,ee 模式返回 `left/right_ee_pose_gripper_base [6]`;`control_space` ∈ {"joint","ee"} **互斥,metadata 声明+服务器 env `UNIBOT_CONTROL_SPACE` 固定,不能每步切换**;chunk (T_a,·) index 0 先执行 | https://github.com/unitreerobotics/unibot_submission |
| **F104** | 数据集命名 `G1_Dex1_<Task>`(含 Fold_Towel/Organize_Tools/Pour_Medicine 等变体与非挑战集 DiverseManip 等);HangCup info.json:v3.0、1043 段、194,564 帧、30fps;features 同时含 `observation.state.*_gripper [1]`(实际)**与** `action.*_gripper [1]`(指令)30fps 同步对、`action/state.*_arm`、`action.gripper_controls [4]`(语义未核)、`recomputed_ee_valid [1] int8`、base/torso 两套 EE 位姿;相机 head_stereo_left/right+wrist_left/right 480×640@30 av1 → **开度/关节跟踪签名可完全离线预训练** | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json ;https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| **F105** | 抓取/滑移检测文献触觉主导:GelSight 力场熵 95.61%(2303.00935)、事件相机(2503.04838)、视触觉 Transformer(2112.06374)、FruitTouch(2602.18991)、分布式接触力(2109.11504)、T-MO(2010.01928);最小传感系仍需额外传感:柔顺自传感手(2611.32937)、单轴指尖力+关节本体盲抓 98.3%(2602.07326)、力矩差分抓取 100%(2609.29031)、Haptic-ACT 失败检测+恢复(2506.18212)、果实相位依赖传感 >90%(2604.24906);重抓闭环:ShapeGrasp 两指 91%(2605.02347)、旋转滑移+重抓(2108.00301)、MAT(1909.04787)。**零触觉(纯开度+关节+视觉)方案未见** | 上述 arXiv ID |
| **F106** | 动作接口研究:2610.38104 证明 joint 空间接口执行通路属性(缩放/EMA/反馈律)在 PegInsert/GearMesh/NutThread 上改变中位成功率 0.645–1.000;2609.19666 VLA 后训练 codec+残差 RL 适配动作接口、5 任务 100%;CoorDex(G1+WUJI 手)joint 空间 PPO 同预算失败、latent 残差可训(2606.23680);DMAT joint 空间 chunk 单步推理、50N 干预鲁棒(2610.41643) | https://arxiv.org/abs/2610.38104 ;https://arxiv.org/abs/2609.19666 ;https://arxiv.org/abs/2606.23680 ;https://arxiv.org/abs/2610.41643 |
| **F107** | 动量观测器系(MOB-Net,IJRR):仅内部传感器估计外部关节力矩可做碰撞检测,但依赖动力学模型且模型不确定性显著劣化;UniBot 无力矩观测、模型不完整 → GCS 改用数据驱动 command-vs-actual 残差签名(差分去偏置与 2609.29031 的 Δτ 同源) | https://arxiv.org/abs/2402.11221 |
| **F108** | example_policy.py 官方示例本身声明 `left/right_gripper: [-4,-2,0]`、`left/right_arm: [-4,-2,0]`、EE 位姿 [-4,-2,0] 历史堆叠;IMAGE_RESIZE 腕部 128×128、高位 240×320 → 本体历史堆叠是官方预期用法,GCS 签名窗口接口免费提供 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py |

> 检索日期均为 **2026-12-09**。F103 的「control_space 按提交固定」直接否决每步模式切换类想法;F104 的「指令/实际同步对」是本轮核心可行性的数据基础。

### 1.2 继承核心事实(压缩版;F1–F100)

| 项 | 事实 | 来源 |
|---|---|---|
| 任务/规模 | 32 项真实世界桌面操作;32,000 演示;169 小时;成功率+步骤分自动计算、综合排名;约 25/32 涉及放置/入位终局;**32/32 以抓取开始** | https://unibot.unitree.com/challenges.html |
| 观测/动作 | 4 路 RGB、双臂关节/EE/夹爪开度/下机身、语言;动作含共享夹爪/pivot + joint 或 ee 双臂目标;chunk≥1 | F90/F102/F103 |
| 多机/合规 | N 台机器人、连续端口 8765..、端口数=N;token 双校验;逐步延迟/波动/动作统计可能公布 | F90/F102 |
| 数据 | 32 个 HF 数据集约 33,276 段;LeRobot v3;G1+Dex1;Apache-2.0;成功轨迹为主;**指令/实际夹爪与关节同步对** | F91/F104 |
| 基座 | VLA-0(Qwen2.5-VL-7B,CC BY-NC-SA);WLA-1.0(6B,64 任务,Apache-2.0,action expert 可微调) | F92/F93 |
| 双指标 | 成功率+步骤分;重试提成功率拖步骤分;早停省步数假成功扣成功率 | F89/F90 |

---

## 2. 痛点 v14(P-49~P-52,继承 P-1~P-48)

| 痛点 | 证据 | 失败模式 | 本轮对策 |
|---|---|---|---|
| **P-49 抓取状态不可观测** | F90/F102/F104/F105 | 无力/触觉;32/32 任务以抓取开始;空抓/夹偏/运输滑移无直接信号;失败级联浪费步数;成功-only 演示无重抓标签 | I-31 GCS:开度签名+关节跟踪误差+腕部视觉,校准融合;有界重抓 |
| **P-50 chunk 内夹爪时序错配** | F103/F106 | chunk 一次提交 T_a 步;关手时机被提前承诺;人为干扰轴碰撞持物→滑移无人知晓 | I-32 GTM:chunk 内只调夹爪维(重定时/预抓开度);运输中 GCS 监控 |
| **P-51 control_space 战略代价** | F103/F106 | joint/ee 互斥且固定;ee 依赖 evaluator 执行通路(2610.38104:通路属性改变接触任务成败);奇异附近 EE 指令放大(命题 16);选错不可换 | I-33 JSM:E45 按任务族对比;数据集含双空间动作,action expert 任选微调 |
| **P-52 免费接触信号未被利用** | F102/F104/F108 | VLA 训练目标是模仿 action,不建模 actual-vs-command 残差;开度差/跟踪误差/EE 一致性免费存在;头部大概率未系统利用(假设) | GCS 把残差变成校准概率,喂三孪生决策层 |

---

## 3. 假设区 v14(A40–A43,继承 A1–A39)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A40** | 开度+跟踪误差签名可离线校准:hold-vs-empty AUROC≥0.90、slip AUROC≥0.80、ECE≤0.12、<1ms | 中高(F104 同步对直接支持) | E42 | 只做 episode 末夹持确认(VQA) |
| **A41** | GCS 在线提升抓取密集任务:+3pt 成功率(在 BL-27 抓取失败≥15% 任务)、假重抓≤5%、无族回退>2pt、p99 达标 | 中 | E43 | 关闭重抓,只做 failure detection |
| **A42** | GTM 重定时提升首抓:+5pt 首抓、步数不增>2%、碰倒不升、动作统计平滑 | 中 | E44 | 关闭重定时,只留预抓开度 |
| **A43** | 插入/铰接族 joint 模式更优:+5pt 或卡阻检测显著更优 | 中低 | E45 | ee 模式+EE 跟踪签名 |

> 继承:A23–A26 已过;A27–A30 挂 E28–E31;A35–A39(SAVV/LIR)挂 E37–E41;A31–A34(MPT)挂 E32–E36。R14 不重新裁决,只叠加 GCS/GTM/JSM。

---

## 4. 基线 v14(BL-27~BL-31)

| 基线 | 定义 | 用途 |
|---|---|---|
| **BL-27** | R13 完整栈(MPT+SAVV+仲裁/治理/评分),**无 GCS/GTM/JSM** | R14 归因基线 |
| **BL-28** | BL-27 + 仅开度签名(无跟踪误差/无视觉确认) | 隔离宽度通道 |
| **BL-29** | BL-27 + GCS 全量(开度+跟踪误差+腕部视觉+融合+有界重抓) | GCS 全栈 |
| **BL-30** | BL-29 + GTM(重定时+预抓开度) | 隔离夹爪调制 |
| **BL-31** | BL-29 的 joint 模式部署(同栈,action.left_arm 微调) | E45 控制空间对比 |
| 外部参考 | 微调 WLA-1.0-Base / VLA-0;π0.5/GR00T-N1.5 只作文献对照 | 基座选择 |

> 归因设计:E43 跑 3 臂(BL-27/28/29);E44 加 BL-30;E45 用 BL-29(ee) vs BL-31(joint)。BL-27 是「有语义校验但无接触校验」,正好检验 GCS 增量。

---

## 5. 榜单头部方案推断(工作假设,非公开事实)

### 5.1 头部可能做法(R14 视角更新)

1. 大 VLA 基座+全量微调(继承 R13 判断);action chunking、多相机、语言条件。
2. **R14 新观察**:头部 chunk 化推理大概率继承「关手时机错配」失败;无力/触觉下运输滑移在人为干扰轴几乎必被利用;control_space 多半跟随基座原生输出空间,而非战略选择(F106 显示这是有代价的)。
3. 数据工程:成功演示重采样、增强;**指令/实际残差在模仿目标下天然被忽略**(F104)。
4. 测试时:重试、集成;但重抓若无检测信号就是盲目重试,步骤分受损。
5. 工程:共享后端、量化、多端口;延迟看护(§6 动作统计)。

### 5.2 若榜首<30%,瓶颈在哪(R14 增量)

- **抓取阶段失败级联**:所有任务的第一阶段;空抓/夹偏后策略往往继续执行后续阶段,浪费步数且污染场景。
- **运输滑移**:人为干扰轴碰撞持物;无触觉无法察觉,直至放置失败。
- **插入卡阻**:PlugCharger/PlugInEthernet 等推进受阻时继续硬推→失败或损坏。
- 继承 R13:度量放置、语义完成/早停、语言改述、步骤分 Pareto、延迟。

### 5.3 我们的差异化

- **三孪生补全**:MPT(度量)+SAVV(语义)+GCS(接触)——覆盖任务全生命周期:抓(GCS)→运(GCS+MPT)→放(MPT+SAVV)→验(SAVV+GCS 释放事件)。
- **免费信号**:GCS 全部输入来自接口既有字段(F102/F108),<1ms,可离线预训练(F104),不新增策略类。
- **接口杠杆**:GTM 利用「夹爪是 chunk 内低风险自由度」;JSM 利用「数据集双空间动作」把 control_space 变成可对比的战略变量。
- **不赌不存在的自量**:不加触觉、不建动力学模型、不做每步模式切换。

### 5.4 该抄/不该抄

- **抄**:joint 空间原生微调用于接触密集任务(F106)、本体历史堆叠(F108)、残差/适配层思路(2609.19666)、失败触发重抓闭环(2605.02347)、差分去偏置(2609.29031)。
- **不抄**:触觉/力传感方案(F105 全部不可用)、动量观测器(无力矩、模型不完整,F107)、每步控制空间切换(接口禁止,F103)、盲目重试(无检测信号)。
- **观察**:若榜单发布,优先看头部在「抓取失败后的行为」(重抓?重启?卡死?)——这决定 GCS 的恢复原语设计。

---

## 6. 创新点清单 v14

### 6.1 I-31 GCS:Grasp-Contact Sentinel 抓取-接触哨兵【P0 · 新核心】

**动机**:32 项任务全部以抓取开始,而 API 无力/触觉(F102);抓取失败级联浪费步数(步骤分)、运输滑移与插入卡阻直接扣成功率。夹爪开度的 commanded-vs-actual 差与关节跟踪误差是接口里免费、<1ms、可离线预训练(F104 同步对)的接触签名;文献里抓取状态检测全部依赖触觉/力(F105),零触觉方案是空位。GCS 把两条本体签名+腕部视觉夹持确认融合成校准概率,喂给 PSV/SAVV/治理/重抓。

**状态定义**:`s_g ∈ {empty, contact, holding, slipping, blocked}`,输出校准概率 `q_hold`(持稳)、`q_contact`(有接触)、`q_block`(受阻/卡阻)。

**三签名**:

1. **开度签名 σ_g**:`(g_cmd, g_obs, Δg_obs, Δg_cmd, dwell)`。空抓:`g_cmd→closed` 而 `g_obs` 停在低位附近(≈伺服残差);持稳:`g_obs≈w_obj` 平台;滑移:`g_obs` 单调漂移增大;误时:闭合事件相对对齐信号过早/过晚。
2. **跟踪误差签名 σ_q**:窗口内 `‖q_cmd−q_obs‖`(joint)或 `‖x_cmd−x_obs‖`(ee,base 系+`recomputed_ee_valid` 掩码)。持续超噪界→外部约束(接触/卡阻/碰撞);自由运动中尖峰→碰撞;插入推进中零进展+高误差→blocked。阈值由数据集残差分布离线定(命题 14)。
3. **腕部视觉确认**(低频):指间裁剪,「指间有物/指尖遮挡」线索;复用 SAVV grounded VQA(SoM 物体 ID,2 帧),只在抓取/提升边界或低置信时调用。

**融合与决策**:
$$q_{hold}=\sigma\big(b+w_g\,\mathrm{logit}(p_g)+w_q\,\mathrm{logit}(p_q)+w_v\,\mathrm{logit}(p_v)\big)$$
按任务族 temperature/isotonic 校准;可变形物(FoldTowel/PackDoll)开度签名不可靠→按族调权,视觉证据权重上调(命题 15 的适用边界)。

**消费者**:
- **PSV(I-28)**:相位机增加 GRASP/LIFT;**运输门**:仅当 `q_hold≥τ_h` 才进入 TRANSPORT;RELEASE 后验「目标处释放事件」(g_cmd→open 且 g_obs 增大且 MPT 位置验证)。
- **SAVV(I-29)**:`holding(obj)` 谓词改为「GCS 主证、VQA 复核」;`q_stable` 融合 `q_hold`。
- **重抓**:LIFT 时 `q_hold<τ_h` → 有界重抓(每 episode≤1 次,重接近/重抓原语);假重抓率硬闸 α_g≤5%(命题 17)。
- **治理(I-11)**:硬规则——未观测到「目标处释放事件」不得宣布 DONE;插入族 `q_block>τ_b` 连续 W 步→停止推进,触发有界重试。

**算法伪代码**:

```
reset():
  sig_buf ← ∅; grasp_state ← empty; regrasp_budget ← 1

get_action(obs):
  1 sig_buf ← append(g_cmd_prev, g_obs, q_cmd_prev, q_obs, x_obs)   # <0.1ms;接口历史堆叠兜底(F108)
  2 (p_g, p_q) ← SignatureMLP(sig_buf[-W:])                          # <1ms,共享 trunk 可选
  3 if 阶段边界(闭合/提升/插入推进) or 置信低:
       p_v ← WristVQA(指间裁剪, SAVV 物体 ID)                        # 低频,2 帧
  4 (q_hold, q_contact, q_block) ← Fuse(p_g, p_q, p_v)               # 按族校准
  5 PSV 相位机:
     LIFT:    if q_hold<τ_h and regrasp_budget>0 → 重抓原语; budget−=1
     TRANSPORT: 监控 slipping(g_obs 漂移) → 若触发,记录并在目标处走失败分支
     INSERT(插入族): q_block>τ_b 连续 W 步 → 停止推进→有界重试
     VERIFY: DONE 需 q_task≥q_stop ∧ q_stable≥q_s ∧ release_event(目标处)
  6 return chunk + meta.token + (g_cmd 经 GTM 调制,见 I-32) + 结构化日志
```

**离线训练(E42,零真机)**:33k 段演示同步对(F104)→自动标注 close/hold/release/transport(开度导数事件+提升平台+释放事件);正例来自成功演示;负例=轨迹腐蚀(冻结 g_obs/延迟 g_cmd/滑移坡道/跨段拼接)+ 在线压力轮回灌真实负例;输入窗口 ~10 帧,MLP <0.1ms;按族校准,ECE 闸门。

**复杂度/资源**:签名 <1ms/步;视觉确认只在边界/低置信(摊销 p99 目标≤10ms);E42 0.3 GPU·天+E43 0.5;工程 1 周。**模型无关**:不依赖基座隐藏态(WLA/VLA 都可挂)。

**合规/单模型**:签名 MLP 与腕部头挂共享工件;不新增策略类;确定性推理;§6 动作统计——GCS 只观察不修改动作(修改归 GTM,见 R-G-7)。

**风险/退役**:E42 失败→episode 末视觉确认;E43 失败→关重抓只做 detection;可变形物按族降权开度签名;签名分布漂移→首 episode 在线重标定(R-G-6)。

### 6.2 I-32 GTM:Gripper Timing Modulation 夹爪重定时【P1】

**动机**:chunk (T_a,·) 一次提交(F103),关手时机被 T_a 步提前承诺;对齐误差→空抓/夹偏。夹爪指令是共享通道、[1] 维、局部量——是 chunk 内唯一可安全调制的自由度(臂/关节路径不动,不影响主轨迹承诺)。

**机制**:
1. **预抓开度**:由 MPT 物体尺寸估计目标开度 g_pre=obj_width+margin,替换 chunk 内 APPROACH 段的夹爪目标。
2. **重定时**:闭合步临近时若 `q_align` 低(MPT/probe 判物体未到位),把闭合指令在 chunk 内后移 ≤ 剩余步数;若 chunk 末仍不对齐→本 chunk 不闭合,下 chunk 重评(不跨 chunk 强行补)。
3. **安全构造**:只改 `action.*_gripper`,永不改臂/关节/pivot;每次调制记录日志;确定性、平滑(§6 动作统计,命题 15 的执行风险:物体可能移出,重评兜底)。

**闸门/E44**:首抓+5pt、步数不增>2%、碰倒不升、动作统计无异常标记;失败→只留预抓开度,关闭重定时。

**资源**:0.3 GPU·天+机时;实现 2–3 天(纯后处理钩子)。

### 6.3 I-33 JSM:Joint/EE Space Strategy 控制空间战略选型【P1 · 条件】

**动机**:`control_space` 互斥且按提交固定(F103);F106 证明执行通路属性在接触密集任务上改变成败(0.645–1.000);数据集同时含 `action.left_arm` 与 `action.left_ee_pose`(F104),action expert 可任选空间微调——**控制空间是零成本的战略变量**。

**分析**:
- ee 模式:基座原生(多数 VLA 输出 EE);但 evaluator 侧 IK/通路属性不可控;奇异附近所需关节运动被放大(命题 16,σ_min(J)≤ε 时 ‖Δq‖≥‖Δx‖/ε)。
- joint 模式:指令直达关节,无 IK 放大;跟踪误差签名更直接(q_cmd 即我们输出);代价是需关节空间微调(数据支持)与轨迹平滑工程。
- GCS 在两种模式下都可用(ee 模式用 EE 一致性签名,joint 模式用关节签名;观测两套都有)。

**方案**:提交级二选一;E45 在插入/铰接族上对比 BL-29(ee) vs BL-31(joint);闸门:插入族+5pt 或卡阻检测显著更优;失败→ee 模式;若两族分歧→按全 32 总分选,记录不可混合(F103)。

**资源**:0.4 GPU·天+机时(含一次关节空间微调,LoRA 级)。

### 6.4 升级项与活跃清单

| 项 | R14 升级 | 理由/闸门 |
|---|---|---|
| **I-28 PSV** | 加 GRASP/LIFT 相位+运输门(q_hold≥τ_h);RELEASE 验「目标处释放事件」 | 抓取-运输-放置全链;E43 |
| **I-29 SAVV** | holding 谓词改「GCS 主证、VQA 复核」;q_stable 融合 q_hold | VQA 对持物判断弱;E43 |
| **I-11 治理** | 硬规则:未观测到目标处释放事件不得 DONE;插入 q_block 停推 | 防假成功/防硬推;E43/E45 |
| **I-5 预算** | GCS 签名常开(<1ms);视觉确认只在边界/低置信 | 延迟合规;E42/E43 |
| **I-19 负例** | 加轨迹腐蚀负例家族(冻结/延迟/滑移坡道/拼接) | GCS 训练;E42 |
| **I-17 动作空间** | 由 I-33 具体化(control_space 选型) | E45 |
| **I-6 观测预算** | 腕部裁剪服务夹持确认;obs_delta_indices 加本体历史堆叠 | F108;E42 |
| **I-8 三头** | 可选加 hold/contact 小头(或独立签名 MLP,二选一由 E42 定) | 共享 trunk;E42 |
| **吸收 I-3** | 接触推断全部并入 I-31 | 消除重复 |

**活跃清单(26)**:

| 优先级 | 创新点 | 状态 |
|---|---|---|
| P0 | **I-31 GCS** | 新 |
| P0 | I-29 SAVV | 继承 R13(holding 升级) |
| P0 | I-26 M3D | 继承 R12 |
| P0 | I-28 PSV | 升级(GRASP/LIFT/释放事件) |
| P0 | I-21 RAMP-D3 | 继承 |
| P0 | I-22 VACA-3D | 继承/条件 |
| P0 | I-11 治理双轨 | 升级(释放事件硬规则) |
| P0 | I-5 预算/热降级 | 升级(GCS 常开) |
| P0 | I-13 九机制 | 继承 |
| P1 | **I-32 GTM** | 新 |
| P1 | **I-33 JSM** | 新(条件) |
| P1 | I-30 LIR | 继承 R13 |
| P1 | I-27 R2S-PT | 继承 R12 |
| P1 | I-23 V_φ | 继承 |
| P1 | I-24 双臂边 | 继承 |
| P1 | I-12 3D 检索 | 继承 |
| P1 | I-4′ 检查点感知分层 | 继承 |
| P1 | I-10 评分 | 继承(V_task/V_prog) |
| P1 | I-20 双臂先验 | 继承 |
| P1 | I-8 三头 | 继承(可选 hold 头) |
| P1 | I-18 五轴增强 | 继承 |
| P1 | I-19 D-Neg 供给 | 升级(轨迹腐蚀) |
| P1 | I-17 动作空间工程 | 升级(=I-33) |
| P1 | I-15 通道蒸馏 | 继承 |
| P1 | I-1 阶段化再标注 | 继承 |
| P1 | I-6 观测预算 | 升级(本体历史堆叠) |

---

## 7. 统一部署架构 v14(单模型合规视图 · 云边两层)

```
【云侧 · 离线一次性】
  32 数据集(约 33.28k 段;含指令/实际夹爪与关节同步对,F104)
   → GCS:开度/关节残差统计 → 事件自动标注(close/hold/release/transport)
          → 签名 MLP 训练+按族校准(temperature/isotonic)
          → 轨迹腐蚀负例合成;腕部夹持确认 VQA 校准集
   → GTM:预抓开度回归(物体尺寸→g_pre);重定时策略参数
   → JSM:ee/joint 两套 action expert 微调(按需;数据集双空间支持)
   → MPT/SAVV 沿 R12/R13 管线(阶段分割/checklist/三头/校准)
   → 打包:基座 + MPT + SAVV + GCS + GTM 参数 + 校准参数(单工件,规则待确认)

【边缘 · 在线】(共享后端+N 端口;control_space 启动时由 env 固定,F103)
reset():清空 episode state/sig_buf/PSV/checklist/重抓预算;加载任务先验
get_action(obs):
  1 观测:4 路 RGB(高位 240×320、腕部 128×128)+ 本体(含声明的历史堆叠 [-4,-2,0],F108)
  2 GCS 签名:append 缓冲→SignatureMLP→(p_g,p_q)(<1ms);边界/低置信→腕部 VQA 确认
  3 MPT 低频(5–10Hz):物体图/放置场/T*/q_stable
  4 基座策略:动作块 K;隐藏态 h_t;评分 S_plan/S_free(含 V_place/V_task/V_prog)
  5 SAVV(阶段边界/低置信):SoM 2 帧→grounded VQA→q_task/q_subgoal(holding 用 GCS 主证)
  6 PSV 状态机:APPROACH/GRASP/LIFT(运输门 q_hold≥τ_h)/TRANSPORT(滑移监控)/
     INSERT(插入族 q_block 停推)/RELEASE/SETTLE/VERIFY(几何稳定+语义完成+释放事件)
  7 GTM 钩子:chunk 内只调 action.*_gripper(预抓开度/重定时);确定性平滑
  8 治理:硬规则(碰撞/越界/释放空间/释放事件/q_stop)+软规则;先过滤后复检
  9 延迟看护:热降级 GCS 全量→签名 only→仅 PSV→R9
```

**多端口/合规**:同 R13(每端口独立 state、reset 彻底、token 双校验、并发队列);新增——`UNIBOT_CONTROL_SPACE` 每实例一致、GTM 调制确定性、动作统计日志留痕。

---

## 8. 形式化与命题(14–17)

### 命题 14(跟踪误差接触检测的噪声界)

设无外部接触时伺服残差 `e_t = q_obs,t − q_cmd,t` 各分量 sub-Gaussian(σ)(分布可从数据集 `action/state` 同步对离线测量,F104)。窗口 W 内持续报警规则 `‖e_t‖≥κ ∀t∈W` 的误报率
$$P(\mathrm{FP})\le 2\,d\,W\exp\!\Big(-\frac{\kappa^2}{2\sigma^2}\Big),$$
取 `κ = σ√(2 ln(2dW/α))` 即误报 ≤α;若外部约束产生持续偏置 `‖b‖≥κ`,则 W 步内检出概率 ≥1−α。**含义**:卡阻/碰撞检测阈值不需要动力学模型,只需离线残差统计;这把 F107 的动量观测器思想退化成纯数据驱动版本。前提:数据集控制器与评测控制器残差分布近似(R-G-6 监控)。

### 命题 15(开度签名的分离界与适用边界)

设平行夹爪伺服精度 ε_g(持物 |g_obs−w|≤ε_g;空抓 |g_obs|≤ε_g)。若任务族内最小物宽 `w_min ≥ 2ε_g+m`,阈值 `(ε_g+w_min)/2` 的单步错分率 ≤ exp(−m²/2σ_g²)。**边界**:可变形物无稳定 w_min(FoldTowel/PackDoll)、透明物视觉确认失效、双臂任务需分臂建模——这些族必须下调 σ_g 权重、上调视觉证据,由按族校准实现;命题仅在族内刚性物假设下成立。

### 命题 16(奇异附近 EE 指令的误差放大与 joint 替代)

ee 模式下实现笛卡尔增量 Δx 需关节运动 Δq 满足 `J(q)Δq=Δx`;当 Δx 沿最小奇异方向且 `σ_min(J(q))≤ε` 时,任意可行解满足 `‖Δq‖ ≥ ‖Δx‖/ε → ε` 小则关节饱和/不连续。joint 模式直接指令 Δq,幅值受 `q_max` 约束、无放大。σ_min(J(q_t)) 可由关节状态+运动学在线计算(插入门限触发警告)。**含义**:插入族(PlugCharger/PlugInEthernet)选 joint 模式有可计算的几何理由;这是 E45 的理论依据,不是「哪种空间更好」的泛泛之争(F106 的实证与此一致)。

### 命题 17(有界重抓的净收益)

设抓取失败基率 P_fg、GCS 检出率 ρ_g、重抓成功率 r_g、假重抓率 α_g、假重抓碰倒损失 L_k、重抓步数成本 c_g。净收益
$$G=\rho_g r_g P_{fg}-\alpha_g(L_k+c_g).$$
仅当 G>0 才在对应任务族启用重抓;E43 估计各量并按族启停。**含义**:重抓不是默认开——低失败率/高碰倒风险族只做 detection,不做动作干预(与命题 11 的保守早停同风格)。

---

## 9. 验证协议 v14(E0–E41 继承;E42–E45 新增)

> 所有「预期」是设计目标;E32–E41(MPT/SAVV/LIR)结果尚未写入状态文件,继续挂起,不阻塞本轮 E42(GCS 离线部分不依赖它们,可直接在公开数据上跑)。

### E42 GCS 离线标定(0.3 GPU·天)

- **目的**:证明两条本体签名能在公开数据上校准地分类抓取状态。
- **设计**:33k 段(先 8–12 任务,后全量);自动事件标注(开度导数闭合事件、提升平台、释放事件、EE 位移);hold-vs-empty/hold-vs-pre-grasp/slip 三任务;输入窗口 ~10 帧;MLP vs 逻辑回归 vs 融合;按族校准;负例=轨迹腐蚀。
- **指标**:AUROC、balanced acc、ECE、<1ms、跨任务泛化(hold-out 任务)。
- **闸门**:hold-vs-empty AUROC≥0.90;slip AUROC≥0.80;ECE≤0.12;<1ms;hold-out 任务 AUROC 下降≤0.05。
- **失败**:只做 episode 末腕部视觉确认;或只保留开度签名。

### E43 GCS 在线 A/B(0.5 GPU·天+机时)

- **设计**:3 臂(BL-27/28/29)×8 抓取密集任务(HangCup/StoreCups/PaperCupStacking/StackBowls/ArrangePlates/FruitCollection/FruitSorting/OrganizePencilCase)×30 episode。
- **指标**:成功率、步骤分、首抓成功率、重抓成功率、假重抓、漏检滑移、p99、抖动。
- **闸门**:在 BL-27 诊断抓取失败≥15% 的任务上 +3pt 成功率;假重抓≤5%;无族回退>2pt;p99≤150ms。
- **失败**:关重抓,只做 failure detection;或只在 LIFT 边界校验。

### E44 GTM 夹爪重定时(0.3 GPU·天+机时)

- **设计**:同 8 任务,BL-29 vs BL-30;记录每次调制与结果。
- **指标**:首抓成功率、步数、碰倒率、动作统计平滑度(与 §6 对齐)。
- **闸门**:首抓+5pt;步数不增>2%;碰倒不升;无动作统计异常。
- **失败**:只留预抓开度;关闭重定时。

### E45 JSM 控制空间对比(0.4 GPU·天+机时)

- **设计**:插入/铰接族(PlugCharger/PlugInEthernet/DisconnectEthernet/ZipUp/Unlock);BL-29(ee) vs BL-31(joint,action.left_arm LoRA 微调);测 σ_min(J) 分布与奇异事件。
- **指标**:成功率、卡阻检出、p99、饱和事件。
- **闸门**:插入族+5pt 或卡阻检测显著更优。
- **失败**:ee 模式+EE 一致性签名;JSM 降级为「记录性结论」。

### 继承闸门

- E9→A12;E15 轴级记分卡;E16→A13;E28–E31(V_φ/VACA/协同边);E32–E36(MPT);E37–E41(SAVV/LIR)。全部继续挂起,不阻塞 E42。

---

## 10. 优先级矩阵 v14

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | **I-31 GCS** | 中高(离线数据直接支持,在线待验) | 高(抓取+滑移+卡阻;成功率+步骤分) | 低(0.8 GPU·天+1 周) | E42/E43 |
| P0 | I-26 M3D | 中高 | 高(放置精度) | 中 | E32/E33 |
| P0 | I-28 PSV | 高 | 高(全链状态机+运输门) | 低 | E34/E38/E43 |
| P0 | I-29 SAVV | 中 | 高(语义完成/早停) | 中 | E37/E38/E41 |
| P0 | I-21 RAMP-D3 | 中高 | 高 | 低 | E32/E33/E38 |
| P0 | I-22 VACA-3D | 中 | 高(条件) | 中 | E29/E38 |
| P0 | I-11 治理双轨 | 高 | 高(释放事件硬规则) | 低 | E38/E43 |
| P0 | I-5 预算/热降级 | 高 | 高 | 低 | E37/E43 |
| P0 | I-13 九机制 | 高 | 高 | 低 | 继承 |
| P1 | **I-32 GTM** | 中(安全构造好,收益待验) | 中高(首抓) | 低(0.3) | E44 |
| P1 | **I-33 JSM** | 中低(F106 支持但族间可能分歧) | 中高(插入族) | 低(0.4) | E45 |
| P1 | I-30 LIR | 中 | 中高 | 低 | E39 |
| P1 | I-27 R2S-PT | 中 | 高 | 高 | E33/E35 |
| P1 | I-23/I-24/I-12/I-4′/I-10/I-20/I-8/I-18/I-19/I-17/I-15/I-1/I-6 | 高 | 中高 | 低 | 继承/升级 |

**变化 vs R13**:新增 I-31(P0)/I-32(P1)/I-33(P1);吸收 I-3;I-28/I-29/I-11/I-5/I-19/I-17/I-6/I-8 升级;活跃 24→**26**。

---

## 11. 风险登记簿 v14(增量,继承项略)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-G-1 可变形物开度签名失效** | FoldTowel/PackDoll 误判 | 按族调权(σ_g 降、视觉升);命题 15 边界;E42 按族报告 |
| **R-G-2 有意接触 vs 卡阻混淆** | 插入推进被误判停手 | 插入族专用阈值+进度代理(MPT 位移);命题 14 窗口 W 调参;E45 |
| **R-G-3 假重抓碰倒目标物** | 成功率反降 | 预算 1/episode;保守 τ_h(命题 11 风格);命题 17 按族启停;E43 α_g≤5% 硬闸 |
| **R-G-4 GTM 重定时致碰撞/掉落** | 步数/成功率损失 | 只调夹爪维;chunk 内重评;物体移出即放弃本 chunk;E44 碰倒闸门 |
| **R-G-5 单模型/规则口径** | 签名 MLP/腕部头被判第二模型 | 共享工件、无独立策略类;与 SAVV 同一立场(规则邮件确认);失败→probe 化/仅 episode 末 |
| **R-G-6 数据集-评测控制器分布差** | 离线阈值在线失配 | 首 episode 在线重标定;残差分布漂移监控;E42/E43 对照 |
| **R-G-7 §6 动作统计可信度** | GTM 调制/重抓被动作统计标记异常 | 确定性、平滑、有日志;调制频率上限;与官方确认口径 |
| **R-G-8 相机名映射/新字段语义** | gripper_controls[4] 等误用 | 只用已核字段(F102/F104);未核字段仅记录不依赖 |
| (继承)R-V-1..R-V-11、R-3D-1..10 | 同 R13 | 不变 |

---

## 12. 下轮迭代议程

1. **E42(0.3 GPU·天)→ A40**:离线签名标定;先 hold-vs-empty,再 slip;不过闸→episode 末确认。
2. **E43(0.5+机时)→ A41**:3 臂 A/B;假重抓与族回退硬闸;失败→关重抓。
3. **E44(0.3)→ A42**:GTM;失败→只留预抓开度。
4. **E45(0.4)→ A43**:ee vs joint;失败→ee+EE 签名。
5. **规则/数据**:邮件确认 control_space 建议、单模型定义、延迟上限、步骤分公式、相机名映射、gripper_controls 语义;下载 8 任务;监控 leaderboard/runs。
6. **与 E37–E41 协同**:E42 的夹持确认复用 SAVV 的 VQA 管线(同一校准集);E43 与 E38 共用机时段,臂设计对齐,避免机时浪费。
7. **按闸门修剪**:各实验失败退路见 §9;总原则——GCS 不进主路径直到 E42/E43 过闸。
8. **资源**:E42–E45 合计约 **1.5 GPU·天**(离线)+机时;E42 零机时,先行。

---

## 13. 本轮结论

**一句话押注**:最值得押注的是 **GCS——把「夹爪开度 commanded-vs-actual」与「关节跟踪误差」两条免费接触签名,加腕部视觉确认,融合成校准的抓取-接触哨兵,喂给 PSV 运输门/SAVV holding 谓词/有界重抓/释放验证;它是无力/触觉接口下唯一的接触感知层,可完全离线预训练(F104 同步对),<1ms、模型无关,直接服务成功率与步骤分双指标**。

**最大风险**:可变形物签名失效、插入推进与卡阻混淆、假重抓碰倒;若 E42 AUROC<0.80、E43 假重抓>5% 或族回退>2pt、E44 碰倒率上升,立即退化为「episode 末夹持确认+failure detection,不做动作干预」;离线-在线残差分布漂移(R-G-6)用首 episode 在线重标定兜底。**可观测前兆**:在线残差分布与离线标定明显漂移,或 q_hold 与腕部视觉确认持续冲突。

**与前轮的差异**:R12 解决「放得准不准」(度量),R13 解决「任务完成没有」(语义),R14 解决「抓没抓住/卡没卡住」(接触)——三孪生补全任务全生命周期:抓(GCS)→运(GCS+MPT)→放(MPT+SAVV)→验(SAVV+GCS 释放事件)。GTM 与 JSM 把接口契约(chunk 提交、control_space 互斥固定、§6 动作统计)从约束变成杠杆。
<!-- ARTIFACT:END -->