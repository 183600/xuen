# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL5 参赛创新研究(灵感循环 R5 · 通用操作 / 数据增强 / 动作空间)· session v3 · 第 5 轮

**本轮随机灵感词**:通用操作、数据增强、动作空间
**上一轮基础**:UB-V3-RL4(灵感词:专利布局/机器人基础模型/惯性测量单元)。事实库 F1–F41、痛点 P-1~P-16、清单 I-1~I-16(I-2→I-14a、I-9→I-13⑥ 已并入)、假设 A1–A9、协议 E0–E13、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化修剪」,不推倒重来。

**轮次编号说明(诚实记录,沿 R4)**:任务模板写「第 1 轮」,状态文件已有 RL1–RL4 完整记录,本轮记 **R5**,以状态文件实际状态为准。

**指向性复核**:DDG 外部检索(F49)无任何更匹配的其他「UniBot」;官网四页与 F32/F33 一致;榜单/运行记录仍「即将发布」——继续按「宇树科技 UniBot 世界挑战赛」展开。

## 0. 本轮方法

1. **增量核实(五轮以来单轮收益最大——提交模板 README 全文首次直读)**:①unibot-v1-challenge 之谜解开(F42,修订):聚合体=HF Collection,32 任务=32 个公开 repo,此前 401 是「按 dataset 类型查集合」的类型错配而非权限墙;②README 全文+example_policy+web_policy 传输层首读(F45):**observation.language 指令通道、control_space∈{joint,ee} 互斥、action.pivot[7] 共享键、gripper_controls 不在评测动作、图像 JPEG q95 4:4:4 线上压缩、obs 堆叠「历史不足首帧 padding」语义、§6 延迟/动作统计规律与成绩一并公示**;③challenges.html 首读:32000 演示/169 小时(F46);④Kinetic Blocks 第三方目录(F48):33,276 episodes、约 811GB、**头部=校正立体对**、**首批任务名单**;⑤WLA-1.0-Base 卡近乎空(F47),骨干冻结维持。
2. **词汇交叉**:通用操作→指令通道坐实=通才赛道的「任务身份」输入(I-12a 指令键/任务指纹、I-4′ ER-1 输入载体)+任务干扰痛点(P-19 新);数据增强→从「通用增强」改写为「五轴定向族+传输通道对齐+一致性断言」(I-18 新,吸收 I-14a,P-18 新);动作空间→control_space 互斥=接口层一等决策(I-17 新,规范化表征+零空间增强+输出适配,P-17 新)。
3. **深化**:I-18 升 P1;I-17 新入 P1;I-12(+指令键);I-11(①squeeze→opening 蒸馏映射、⑥对接 action.pivot 共享键);I-13(⑥与 I-17a 共享、⑦兼容 ee 绝对目标输出);I-4′(+language 坐实、+立体深度联动可选件);I-5(§6 可信度公示→从工程要求升为计分相关资产);I-6(官方示例默认=消融起点,right_high 冗余获示例侧证)。
4. **修剪**:I-14a→I-18(谱系 I-2→I-14a→I-18,I-14 剩 b/c backlog);I-16③并入 I-16②;I-8 维持 P2(本轮无新证据,E13 挂起);活跃清单 15 项。

## 1. 核实增量(检索日期 2026-12-08,第五轮核查)

- **F42(修订)** 「unibot-v1-challenge」实为 HF **Collection**(页面 HTTP 200 公开):32 任务=32 个公开 repo(Apache 2.0,各约 25GB,合计约 811GB,LeRobot v3.0/AV1/Parquet);按 dataset 类型直查该名返回 401 系类型错配,非权限墙。来源:[HF Collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) + [Kinetic Blocks 目录](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)
- **F43** leaderboard.html/runs.html 第五轮复核:仍「即将发布」;榜单(平均成功率+步骤分、按用户/模型/任务筛选)与 runs(完整评测视频)文案不变。A2(榜首<30%)持续不可核实。来源:[leaderboard](https://unibot.unitree.com/leaderboard.html) / [runs](https://unibot.unitree.com/runs.html)
- **F44** unibot_submission 零动态:7★/6 fork/0 issue,commits 与 F35 一致(最后 push 2026-08-21「version 2」);社区仍安静。来源:[GitHub API](https://api.github.com/repos/unitreerobotics/unibot_submission)
- **F45(本轮最关键增量)** 提交模板 README 全文+example_policy.py+web_policy.py 首读:
  - obs 目录=4 相机(原生 480×640)+arms[7]×2+ee_pose_gripper_base[6]×2(**仅 base 系**)+gripper[1]×2+lower_body[15]+**observation.language(每 episode 一条 str,示例 "move the block to the target position.")**;obs_delta_indices=「键决定传输哪些 obs」+偏移≤0 严格递增+**历史不足用首帧 padding**;image_resize 由评测端 cv2.resize 完成;
  - action 目录:共享=action.left/right_gripper[1]+**action.pivot[7](下躯干/pivot 目标)**;joint 模式=arm[7]×2;ee 模式=ee_pose_gripper_base[6]×2(base 系绝对目标);**control_space 二选一互斥**;gripper_controls(4)/base_command(4) 不在评测动作;
  - 传输层=msgpack+websockets,**图像 JPEG quality=95 + 4:4:4** 有损压缩,其余数组字节级无损;评测时 N 台机器人连接 8765..8765+N-1 连续端口,共享模型方案须自行并发分发+端口间状态隔离;
  - **§6 交互质量与结果可信度:组织方记录每步响应延迟及其波动、返回动作的统计规律,并可能与公开成绩一并展示**;
  - 来源:[README](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md) + [example_policy.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py)
- **F46** challenges.html 首读数字:32 任务/**32000 演示样本/169 数据时长(小时)**;参赛流程=邮件注册获批账号→我的主页提交模型→约评测时段→平台自动连接你的 API→真机测试→成功率与步骤分实时上榜单;规则正文仍藏「参赛手册」(JS 壳,沿 F41)。来源:[challenges.html](https://unibot.unitree.com/challenges.html)
- **F47** UnifoLM-WLA-1.0-Base 模型卡近乎空(仅 license: apache-2.0,227 下载,2026-09-28 最后修改);官方模型总数仍 8,无新增——R4 骨干冻结决定维持。来源:[HF API](https://huggingface.co/api/models?author=unitreerobotics)
- **F48** Kinetic Blocks 第三方目录(发行方元数据派生):episodes=**33,276**(challenges.html 写 32000,口径差约 4%),18,282,246 帧@30fps=169.3h,每 repo≈25GB/总≈811GB;**头部=校正立体对(rectified head stereo pair)+双腕**——评测的 cam_left/right_high 即立体对,深度原则上可构造;**任务名单首次获得(部分)**:hang cup、arrange plates、arrange test tubes、zip up、colour arrangement、unlock、disconnect/plug in Ethernet、plug charger、conveyor sorting、fruit collection、fruit sorting;类别=Pick&place/Tidying/Sorting&packing/Laundry&folding/Assembly/Electrical/+1;官方另有 *_Sim 数据集(StackRygBlock_Sim 等)。来源:[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge) + [HF 检索](https://huggingface.co/api/datasets?author=unitreerobotics&search=G1_Dex1)
- **F49** 外部检索(DDG):无其他同名「UniBot」;宇树 X 官宣与第三方新闻(2026-07-10 上线口径)与已知一致;unitree.com 的「World Physical AI Competition」为另一赛事,非 UniBot。来源:[DDG 检索](https://html.duckduckgo.com/html/?q=Unitree+UniBot+World+Challenge+2026)

## 2. 新增痛点(P-17~P-19,接 R4 的 P-1~P-16)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-17 动作表征与泛化轴错配** | F45/F39 | control_space∈{joint,ee} 互斥是接口层一次性一等决策,示例默认 joint+绝对关节目标;绝对目标把「物体位置变化」变成动作空间 OOD;数据富含双参考系 EE 与 7-DOF×2+下躯干冗余,表征层无人利用——「动作空间」是被当配置项浪费的设计变量。 |
| **P-18 增强错位:轴不对准+通道不对齐** | F46/F45 | 32000 段演示=数据不稀缺,缺的是五泛化轴方向的分布(演示皆规范条件);且训练读 AV1 原帧而评测收 JPEG q95 4:4:4+cv2.resize+首帧 padding 堆叠——传输层分布差无人处理;图像变换若不同步处理标签/多相机一致性,增强即标签中毒。 |
| **P-19 通才训练的任务干扰未处理** | F45/F46 | 32 任务×约 1000 段混训存在梯度冲突与「指令-任务」错配(任务混淆是多任务 VLA 已知失败模式);observation.language 在 reset 期给出任务身份,BL 仅当作 prompt 拼接,未用于检索/路由/验证。 |

## 3. 灵感词交叉分析(含直读弃用理由)

- **「通用操作」直读弃用**:领域目标名词(「一个模型会所有操作」),不构成方案。有效映射三条:①observation.language(F45)=任务身份的接口载体→I-12a 检索键加入指令嵌入、reset 期任务指纹(指令+首帧)路由计划先验与治理参数,单模型内路由合规;②32000 段(F46)量化数据预算:每任务约 1000 段不稀缺,增强价值在「轴向」不在「体量」→支持 I-18 定向化;③WLA-1.0-Base 卡空(F47)→骨干冻结维持,通用底座无更优官方件。
- **「数据增强」直读弃用**:通用 CV 增强是常识,不构成差异化。有效映射三条:①**五轴定向族**(位置=空间抖动;干扰物=跨帧复制粘贴;背景=抠图/重光照;未见物品=大目标粘贴+指令改写;人为干扰=合成手臂遮挡+I-15 标签配对)→I-18;②**传输通道对齐**(JPEG q95 复压缩、cv2 bilinear resize、首帧 padding 语义复刻)=F45 直读出的免费必做项;③动作侧增强(零空间重定向/平滑噪声/chunk 长度抖动)并入 I-17。
- **「动作空间」直读弃用**:名词,不是方案。有效映射四条:①control_space 互斥(F45)→I-17:内部规范化表征(相对 delta EE+重力对齐,当前 EE 由 obs 免费提供)与声明输出空间解耦,ee=delta+当前 EE 绝对化,joint=差分 IK/关节增量;E14 三臂选型;②action.pivot[7] 共享键(F45)=下躯干姿态在评测可控→I-13⑦ 重力规范系的操作载体、I-11⑥ pivot 治理的输出端;③gripper_controls[4]→action.gripper[1] 坍缩(F45)→I-11① squeeze 先验的蒸馏目标精确化(握力意图→开合轨迹模式);④arm 7-DOF+下躯干冗余→零空间重定向增强(同 EE 轨迹不同姿态,FK 一致性用 ee_pose_gripper_base 验证)。

## 4. 深化与修剪记录

- **新增 I-17 动作空间工程(P1)**:E14 三臂(joint/ee/内部规范化+适配);零空间重定向增强;gripper 4→1 蒸馏映射。合规:单策略类内表征选择与输出适配;增强属离线数据工程。
- **新增 I-18 泛化轴定向增强(P1,吸收 I-14a)**:五族+传输对齐+指令改写;一致性断言闸门 E15。
- **微扩**:I-12a(+指令键/任务指纹,A12);I-11(①蒸馏映射、⑥pivot 共享键);I-13(⑥共享、⑦兼容 ee 绝对目标输出);I-4′(+language 坐实,+立体深度联动可选件:头双目校正对→ER-1 3D 检测的免费几何,挂 E14c 探针,不设依赖);I-5(§6 可信度公示→计分相关资产,机制不变);I-6(官方示例默认=消融起点:cam_left_high 240×320/双腕 128×128/状态堆叠[-4,-2,0]/图像堆叠[-10,-5,-2,0]/chunk 8;right_high 冗余获示例侧证——示例只订阅 3 相机)。
- **修剪**:I-14a→I-18;I-16③→I-16②;I-8 维持 P2。活跃清单 15 项(I-1,3,4′,5,6,8,10,11,12,13,14,15,16,17,18)。
- **合规复核**:I-17(单策略类内表征选择+输出适配)、I-18(离线数据工程)、I-12 路由(reset 期一次,单模型内)——全部合规;评测 obs/action 目录(F45)与 F22/F39 完全对上,无合规面变化。

## 5. 下轮计划

1. **E14 动作空间探针(新,1–2 GPU·天)**:control_space 三臂(joint/ee/内部规范化)×位置偏移代理(LIBERO 变体)→A10;零空间重定向 FK 一致性(重定向后与 ee_pose_gripper_base 偏差<1cm 占比);gripper 4→1 蒸馏映射统计(并入 E10);立体深度质量微探针(E14c);
2. **E15 增强一致性+轴转移探针(新,0.5–1 GPU·天)**:五族一致性断言;各轴代理任务前后测;传输对齐消融(JPEG 复压缩前后)→A11;
3. E10 通道审计(继承,F45 全键目录就绪后工作量大降)+E11 扰动/滑移标签(继承);E9 检索原型(+指令键,A12);
4. 通道:获批账号申请(邮件/Discord 催规则正文+评测时段);runs/leaderboard 上线即核 A2+任务级分数布局。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL5 产物:UniBot-V1 参赛创新点清单 v5(R5 · 通用操作 / 数据增强 / 动作空间)

## 1. 事实库 v5(F1–F41 继承 R1–R4;F42 修订、F43–F49 本轮新增,检索日期 2026-12-08 第五轮)

- F1–F9 见 RL1;F10–F20 见 R2;F21–F33 见 R3;F34–F41 见 R4。
- **F42(修订)** unibot-v1-challenge=HF Collection(公开,HTTP 200):32 任务=32 个公开 repo(Apache 2.0、各约 25GB、总约 811GB、LeRobot v3.0/AV1/Parquet);按 dataset 类型直查 401 系类型错配,非权限墙。来源:[HF Collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)+[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)
- **F43** leaderboard/runs 第五轮复核仍「即将发布」,文案不变;A2 持续不可核实。来源:[leaderboard](https://unibot.unitree.com/leaderboard.html)/[runs](https://unibot.unitree.com/runs.html)
- **F44** unibot_submission 零动态(7★/6 fork/0 issue,最后 push 2026-08-21)。来源:[GitHub API](https://api.github.com/repos/unitreerobotics/unibot_submission)
- **F45** 提交模板 README 全文+example_policy+web_policy 首读:obs=4 相机(480×640 原生)+arms[7]×2+ee_pose_gripper_base[6]×2(仅 base 系)+gripper[1]×2+lower_body[15]+**observation.language(每 episode 一条指令)**;obs_delta_indices 决定传输键+堆叠(偏移≤0 严格递增,历史不足首帧 padding);image_resize 评测端 cv2.resize;action=共享 gripper[1]×2+**pivot[7]**,joint=arm[7]×2,ee=ee_pose_gripper_base[6]×2(绝对目标),**control_space 互斥**;传输=msgpack+websockets+图像 JPEG q95 4:4:4;N 连续端口 8765..8765+N-1,共享模型需自行并发+端口间状态隔离;**§6:每步延迟及波动、动作统计规律将被记录并可能与成绩一并公示(结果可信度)**。来源:[README](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md)
- **F46** challenges.html:32 任务/32000 演示/169 小时;流程=邮件注册→提交模型→约时段→平台自动连 API→真机测试→实时榜单。来源:[challenges.html](https://unibot.unitree.com/challenges.html)
- **F47** UnifoLM-WLA-1.0-Base 卡近乎空(仅 license,227 dl);官方模型仍 8;骨干冻结维持。来源:[HF API](https://huggingface.co/api/models?author=unitreerobotics)
- **F48** 第三方目录(发行方元数据):33,276 episodes(官方页 32000,口径差约 4%)、18.28M 帧@30fps=169.3h、约 811GB;**头部=校正立体对**+双腕(评测 cam_left/right_high 即立体对,深度原则上可构造);任务名单(部分):hang cup/arrange plates/arrange test tubes/zip up/colour arrangement/unlock/disconnect+plug in Ethernet/plug charger/conveyor sorting/fruit collection/fruit sorting;类别=Pick&place/Tidying/Sorting/Laundry/Assembly/Electrical/+1;官方另有 *_Sim 数据集。来源:[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)+[HF 检索](https://huggingface.co/api/datasets?author=unitreerobotics&search=G1_Dex1)
- **F49** DDG 外部检索:无其他同名 UniBot;X 官宣+第三方新闻(2026-07-10 上线)与已知一致;World Physical AI Competition 为宇树另一赛事。来源:[DDG](https://html.duckduckgo.com/html/?q=Unitree+UniBot+World+Challenge+2026)

## 2. 假设区 v5(A1–A9 继承;A10–A12 新增)

- A1–A9 同 R4(A2 榜首<30% 仍不可核;A8 挂 E13;A9 挂 E11)。
- **A10(新,中置信,闸门 E14)**:动作表征选择显著影响位置/高度轴表现——内部规范化(相对 delta EE+重力对齐)+输出适配 ≥ 绝对目标直接回归;joint 与 ee 的成功率结构因任务类别而异(插入类 vs 抓放类)。
- **A11(新,中高置信,闸门 E15)**:五轴定向族各自提升对应轴代理成功率且不伤原任务(一致性断言通过为前提);传输对齐增强(JPEG/resize/padding 复刻)消除接口分布差。
- **A12(新,低置信,闸门 E9 扩)**:指令嵌入检索键+任务指纹提升检索命中率并缓解任务混淆(任务身份由 observation.language 免费给出)。

## 3. 基线(继承+新增 BL-6)

BL-1 开源 VLA 在 32 数据集直接微调;BL-2 每端口独立模型;BL-3 抄示例 metadata;BL-4 官方开源件原样使用;BL-5 官方栈全量微调但无视通道不对称与生态件;**BL-6(新)**:BL-5+通用增强(颜色/模糊)+示例默认动作空间(joint+绝对目标)——「勤奋但平庸」的增强版,I-17/I-18 消融归因对照。

## 4. 创新点清单 v5(活跃 15 项;I-2→I-14a→I-18、I-9→I-13⑥ 谱系保留)

### I-1 阶段化再标注【P1 · 继承】
不变;任务名单(F48)使 32 任务阶段词表工程可按类别(Pick&place/插入/分类/折叠)批量起步。

### I-3 本体接触推断器【P0 · 继承】
六态+双臂耦合态不变;滑移标签=I-15;squeeze 先验同 I-11①。

### I-4′ 检查点感知分层(ER-1 规划头)【P1 · 微扩】
- observation.language 坐实(F45)→ER-1 输入载体确认;与 I-18④ 指令改写增强联动;
- **可选件:立体深度联动**——头双目校正对(F48)→视差深度→ER-1 3D 检测/Where2Place 能力的免费几何支撑(质量未知,挂 E14c 探针,不设依赖);
- 其余同 R4(E4 三臂、进度回退、重规划≤1 次/episode)。

### I-5 延迟稳定服务【P0 · 强化】
机制同 R3/R4;**新依据 F45§6**:每步延迟及波动、动作统计规律将被记录并可能与成绩一并公示→延迟稳定性与动作良构性从工程要求升为「计分相关资产」;I-11⑤ 动作异常拦截同此。

### I-6 观测预算【P0 · 微扩】
官方示例默认(3 相机订阅:cam_left_high 240×320+双腕 128×128;状态堆叠[-4,-2,0];图像堆叠[-10,-5,-2,0];chunk 8)=消融起点(F45 example_policy);right_high 冗余假设获示例侧证;堆叠语义「历史不足首帧 padding」须在训练侧复刻。

### I-8 官方世界模型离线利用【P2 · 继承】
不变;E13 挂起;本轮无新证据。

### I-10 测试时块搜索+学习验证器【P1 · 继承】
不变;s5 检索一致性(I-12b)、s6 后果头(I-8②)同 R4。

### I-11 块级治理层【P0 · 微扩】
- ①夹爪状态机参数表+squeeze 先验,**蒸馏映射精确化**:训练 gripper_controls[4]→评测 action.gripper[1](F45 坍缩):遥操作握力意图→开合轨迹模式(早闭/渐进/过压回退);
- ⑥pivot 治理对接 **action.pivot[7] 共享键**(F45):评测端下躯干姿态可控=治理动作的合法输出端;
- ④恢复触发可接 I-15 扰动检测;②③⑤不变。

### I-12 本体锚定检索记忆库【P1 · 深化(灵感情:通用操作)】
- **指令键(新)**:检索键=本体锚定键⊕指令嵌入(observation.language 免费给出,F45);reset 期任务指纹(指令+首帧场景特征)路由计划先验与治理参数邻域;
- 三消费端、E9 双闸门同 R3;E9 扩:指令键命中率对照(A12)。

### I-13 身体图式自洽与本体不变性【P1 · 微扩】
七机制同 R4;⑥相对几何头与 I-17a 内部 delta 表征共享(同一几何量两种消费);⑦重力规范系输出端兼容 ee 绝对目标(规范化后转回 base 系绝对目标,不与 control_space 声明冲突)。

### I-14 语料协同策略【backlog · 重组(I-14a 并入 I-18)】
b) 通用+跨本体语料协同(冻结视觉 trunk;跨本体同任务配对供 E12);c) WMA-0 仿真合成(E13 后)。骨干冻结(F47 维持)。

### I-15 通道不对称蒸馏【P1 · 继承(R4 押注点)】
不变;E10/E11 闸门同 R4。F45 坐实评测侧「贫通道」全键清单,I-15 的训练富/评测贫对照表由此闭环。

### I-16 情报与差异化布局【P3 · 微扩(③并入②)】
①宇树专利/公开资料扫描(Google Patents/邮箱);②任务级分数布局+组合差异化陈述(叙事资产);资源≤1 人日,不进推理路径。

### I-17 动作空间工程:规范化表征+零空间增强【P1 · 新 · 灵感情:动作空间】
- **动机**:P-17。control_space∈{joint,ee} 互斥(F45)=接口层一次性一等决策;BL 用示例默认(joint+绝对目标);绝对目标把物体位置变化变成动作 OOD;双参考系与 7-DOF 冗余(F39)无人用于表征。
- **设计**:
  1. **E14 三臂选型**:joint vs ee vs 内部规范化+输出适配——内部头预测相对 delta EE(基准=当前帧 EE,obs 免费提供)+重力对齐(I-13⑦);输出适配:ee=delta+当前 EE 绝对化,joint=差分 IK/关节增量叠加;纯推理期转换,零训练增量可选;
  2. **零空间重定向增强**:arm 7-DOF×2+下躯干冗余→同 EE 轨迹不同关节姿态的合法重定向;FK 一致性=重定向后 ee_pose_gripper_base 与原轨迹偏差(<1cm 占比闸门);扩大姿态多样性,提「同动作异姿态」鲁棒;
  3. **gripper 4→1 蒸馏映射**(与 I-11① 共享):握力意图→开合轨迹模式。
- **差异**:BL 把动作空间当 metadata 配置;本点把它变成「表征设计变量+免费数据面」。
- **资源**:E14 1–2 GPU·天+重定向工具(G1 URDF FK/IK,0.5–1 人日);风险:ee 模式评测端执行细节(IK 谁做)未知→代理先行,joint 兜底;URDF 与真机偏差→FK 对数据 ee_pose 交叉校验。

### I-18 泛化轴定向增强工具包【P1 · 新(吸收 I-14a) · 灵感情:数据增强】
- **动机**:P-18。32000 段(F46)=体量不稀缺,缺的是五轴方向分布;传输层分布差(AV1 训练 vs JPEG q95+resize+padding 评测,F45)无人处理;通用增强与轴不对齐。
- **设计(五族+一对齐+一指令)**:
  1. 位置轴:多相机物理一致的空间抖动(crop/shift/zoom),机器人系标签(EE/动作)不受图像变换影响=天然一致;
  2. 干扰物轴:跨帧/跨 episode 物体复制粘贴(带阴影/遮挡推理),0–3 个/帧;
  3. 背景轴:抠图替换+重光照;
  4. 未见物品轴:开放目标库大目标粘贴+**LLM 指令改写**(新目标名插入指令模板——指令通道评测存在,F45);
  5. 人为干扰轴:合成手/臂遮挡叠加(egocentric 手部数据/渲染精灵)+与 I-15 扰动标签配对(输入扰动→「保持/恢复」行为由治理层接管);
  6. **传输通道对齐(必做免费项)**:训练侧复刻 JPEG q95 4:4:4 复压缩+cv2.resize(bilinear)链+首帧 padding 堆叠语义(episode 开头 4 同帧);
  7. 动作侧增强与 I-17b 合并(零空间重定向/平滑噪声/chunk 长度抖动)。
- **一致性规则(标签优先)**:任何图像变换要么不触碰机器人系标签、要么与标签同步变换;E15 自动断言(EE-物体投影对齐检查)。
- **差异**:BL-6 的通用增强(颜色/模糊)与轴不定向、无一致性断言、无传输对齐。
- **资源**:离线一次性(1–2 人日工程+1–2 GPU·天吞吐,811GB 全量或按任务抽样);闸门 E15;风险:合成干扰物物理不合理(平面贴图)→粘贴质检;合成手≠真手→低置信样本降权;指令改写与评测真实指令措辞分布未知→改写多样化为默认。

## 5. 统一部署架构 v5(单模型合规视图)

```
离线(模型工件,一次性):
  32 数据集(约 811GB, F42/F48) → E10 通道审计 → I-1 阶段化再标注 → I-13 自洽特征(⑥r̂+⑦重力系)
           → I-15 富通道标签工程(躯干扰动/滑移/头视点)
           → I-17b 零空间重定向增强 ⊕ I-18 五轴增强+传输对齐+指令改写
           → I-12 检索索引【本体锚定键 ⊕ 指令嵌入(F45 language) → (相位序列, chunk 序列, 统计参数)】
           → [E13 后] I-8: WMA-0 微调 → 后果数据 → 轻量后果头蒸馏
           → I-14b 跨本体语料(冻结视觉 trunk)

reset()(每 episode 一次):
  instruction(language, F45)+obs₀ → 任务指纹(指令嵌入+首帧场景) → I-12a 计划先验 ⊕ I-4′ ER-1 子目标 → P=[g₁..g_K]

get_action(obs)(每 chunk 一次;传输语义: 图像 JPEG q95/resize 评测端已完成, 首帧 padding):
  obs(I-6 预算: 3 相机起步, wrist 128²) → 共享 trunk(单模型)
     ├─ 动作头 ×K(I-10 流匹配 head-only)→ 内部规范化表征(I-17a: delta EE+重力系)→ 输出适配(声明 control_space)
     ├─ 进度头 phasê(I-1)/接触滑移头(I-3, 标签=I-15)/相对位姿头 r̂(I-13⑥)/扰动概率(I-15)
     └─ 结果头 outcome(I-10)+[s6 后果头(挂 A8)]
  验证器选块(I-10) → 治理层(I-11: ①squeeze→opening 映射 ②速度 ③尾部 ④恢复 ⑤仲裁 ⑥pivot[7] 共享键)
  → 返回 chunk(I-5 延迟稳定; F45§6 延迟/动作统计与成绩一并公示)
```
合规检查:单策略类三成员(F45§1 复核:metadata/get_action/reset)、单 trunk、K 采样=推理时计算、治理=确定性后处理、检索/蒸馏/增强=离线工件——逐项通过;ER-1 规划头回退=检索先验单臂(E4 对照保留)。

## 6. 优先级矩阵 v5

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | I-3 接触+滑移推断 | 高 | 高 | 极低 | E11 |
| P0 | I-11 治理层(六机制) | 高 | 高 | 极低 | E3 |
| P0 | I-5 延迟稳定服务(§6 强化) | 高 | 中高→高 | 低 | E7 |
| P0 | I-6 观测预算 | 高 | 中 | 低 | E10 |
| P1 | **I-18 五轴定向增强(新)** | 高 | 高(五轴全覆盖) | 低中 | E15 |
| P1 | **I-17 动作空间工程(新)** | 中 | 高(位置轴+鲁棒) | 中 | E14 |
| P1 | I-15 通道不对称蒸馏 | 中 | 高(人为干扰轴) | 低 | E10/E11 |
| P1 | I-1 阶段化再标注 | 高 | 高 | 低 | — |
| P1 | I-4′ 检查点分层(ER-1) | 中高 | 高 | 中 | E4 |
| P1 | I-12 检索记忆库(+指令键) | 中高 | 高 | 低 | E9 |
| P1 | I-13 身体图式自洽(七机制) | 中高 | 中高 | 低 | E10+E0/E1 |
| P1 | I-10 测试时搜索 | 高 | 中高 | 中 | E2 |
| P2 | I-8 官方世界模型离线利用 | 中 | 中 | 中高 | E13 |
| P3 | I-16 情报与差异化 | 高 | 中 | ≤1 人日 | — |
| backlog | I-14b/c 语料协同与 WMA 合成 | 中低 | 未知 | 高 | 规则+探针 |

变化 vs R4:I-17/I-18 新入(P1);I-14a 并入 I-18;I-16③并入②;I-5 升格依据(§6);I-6/I-11/I-12/I-13/I-4′ 微扩;I-15 维持(上轮押注,闸门未动)。

## 7. 验证协议 v5(E0–E13 继承;E14/E15 新增)

- E0–E13 同 R4(E10 通道审计工作量因 F45 全键目录下降;E9 扩指令键对照=A12 闸门)。
1. **E14 动作空间探针(新,1–2 GPU·天)**:a) control_space 三臂(joint/ee/内部规范化+适配)×位置偏移代理(LIBERO 变体)→A10;b) 零空间重定向 FK 一致性(偏差<1cm 占比≥95% 闸门);c) 立体深度质量微探针(头双目视差 vs 数据 ee_pose 三角复核);d) gripper 4→1 映射统计(并入 E10)。
2. **E15 增强一致性+轴转移探针(新,0.5–1 GPU·天)**:五族一致性断言(EE-物体投影对齐);各轴代理任务前后测(增强→对应轴代理成功率,目标 ≥+5pt 且原任务不降);传输对齐消融(JPEG 复压缩前后成功率/特征稳定性)。

## 8. 风险登记簿 v5(增量,继承项略)

| 风险 | 影响 | 缓解 |
|---|---|---|
| ee 模式评测端执行细节未知(目标如何被 IK/执行) | I-17 选型 | E14 代理先行;joint 臂兜底;获批账号后以官方文档/邮件确认 |
| 重定向 URDF 与真机运动学偏差 | I-17b 增强污染 | FK 对数据 ee_pose_gripper_base 交叉校验,偏差超闸门即弃 |
| 立体深度质量未知(小基线/480p/JPEG 后) | I-4′ 可选件 | 挂 E14c 探针,不设依赖;失败即弃 |
| 评测指令措辞分布未知 | I-12 指令键/I-18④ | 指令改写多样化;检索模糊匹配;E9 留出集对照 |
| 32000 vs 33,276 口径差(F46/F48) | 数据盘点 | 以逐 repo meta/info.json 为准(E10) |
| 演示无「人为推撞」正样本(继承) | I-15/I-18⑤ 域差 | 自然扰动外推+合成回放;置信标定 |
| 规则正文未读(继承) | 单模型口径 | 回退臂保留;三通道催 |
| 榜单未上线(继承) | A2 悬置 | P0/P1 为榜单无关配置 |

## 9. 下轮迭代议程

1. E14 动作空间探针(三臂+零空间+立体深度)→A10 闸门;E15 增强一致性+轴转移→A11 闸门;
2. E10 通道审计(F45 目录已就绪,聚焦训练侧键分布/squeeze 统计/32000 vs 33,276 核对);E11 扰动/滑移标签;E9 检索原型(+指令键);
3. 获批账号申请(规则正文+评测时段;unibot-v1-challenge Collection 逐 repo 抽样下载);ER-1 zero-shot 试验;WMA-0-Base 申请;
4. 通道:runs/leaderboard 上线即核 A2+任务级分数布局(I-16②);Google Patents 补 I-16①。

---

**本轮结论(最值得押注的一句话)**:当前最值得押注的创新点是 **I-18 泛化轴定向增强工具包(含传输通道对齐)**——本轮 README 全文直读把「数据增强」的价值空间钉死在两处无人处理的硬事实上:32000 段演示全是规范条件(缺的正是五轴方向的分布)与评测端 JPEG q95/resize/首帧 padding 的传输分布差;零真机、高确定性、E15 即可验证,并与 I-15(扰动标签)、I-17(零空间增强)组成「造分布—规范化—检测恢复」的泛化闭环;I-17 是本轮最锋利的新探针,I-12 检索记忆库仍是组合核心。
<!-- ARTIFACT:END -->