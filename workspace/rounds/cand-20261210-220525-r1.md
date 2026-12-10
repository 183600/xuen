# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL30 参赛创新研究(灵感循环 R30 · 成功率 / 视觉问答 / 惯性测量单元)· session v3 · 第 30 轮

**本轮随机灵感词**:成功率、视觉问答、惯性测量单元
**上一轮基础**:UB-V3-RL29(灵感词:平衡控制/机器人操作系统/商业模式)。事实库 F1–F242、痛点 P-1~P-95、清单 I-1~I-65(53 项活跃、P0 19/P1 32/P2 2、冻结 2)、假设 A1–A91、协议 E0–E94、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics 数据集群)三源互证。本轮复核(2026-12-10):①官网直连首次返回 HTTP 567 反爬页(新),经 r.jina.ai 代理可读,页面内容与 R29 一致——榜单仍 8 条 teaser、runs.html 仍 Coming Soon;②`leaderboard_data.json` 重解析:仍 `gen_leaderboard.py` 合成,step/success 比值每模型恒定(±1e-4)、跨模型逐任务相关均值 0.098(max 0.353/min −0.208)、`specialist` 空;**新增第 4 项合成证据:8 模型平均时长 44.02–45.19s(均值 44.4s、sd 仅 0.56s),真实评测不可能如此齐整**;③飞书中文规则册逐字重读,四条硬规则不变(32 任务/单模型/10 次=5 泛化×2/180 秒超时记失败;按总平均成功率排序,同分看总平均步骤分,再同分早提交优先);④GitHub 最后 commit 仍 `edd0a1c9`(2026-08-21),仓库树未变(README/example/policy);⑤HF `unibot-v1-challenge` 数据集**不存在**(HTTP 401/404);unitreerobotics 名下 407 数据集、221 个 WBT、149 个 G1_Dex1;⑥**README 完整读取:官方观测目录=4 相机(左右高位+左右腕)+语言+7 组状态(双臂 7×2、EE 位姿 6×2、夹爪 1×2、lower_body 15)——无 IMU、无基座里程计、无 pivot 回传**。

**本轮新增判断(核心)**:R29 建立「POS-H 姿势操作系统×成功/算力经济学」;本轮三个灵感词共同指向**验证-感知-统计闭环**——成功率给出目标函数的统计结构,视觉问答给出失败的语义检测,惯性测量单元给出扰动的物理检测。四个洞察:

1. **成功率是被噪声统治的指标,而「重试」是最大的未开发杠杆**。官方协议=32 任务×10 次=320 次二项试验:单任务 95% CI 达 ±31pp(p=0.5),总均值 std≈2.4pp(p̄=0.25)——榜单上 <5pp 的差距统计上不可分辨;而单次 180 秒内一旦失败(掉落/未抓中/被干扰移走),剩余时间全部浪费。把「一次性赌博」改成「检测→恢复」能把失败边际直接转化为成功率——不换模型、不加数据就能拿 pp 的地方,也是 TCE 从未定价的一项(P-96)。
2. **视觉问答的正确落点是「episode 级语义验证哨兵」,不是 chunk 级打分器,更不是规划器**。测试时验证已是 2026 年热点:VeriVLA(2610.21985)用 JEPA 潜在世界模型做 chunk 级验证、VeriSpace(2606.10568)做空间接地动作验证、Pass-Critic(2612.05317)做相位语义 critic——chunk 级「选哪个候选」已经拥挤;但 **episode 级「任务状态是否还成立」**(夹爪还拿着吗/放到位了吗/东西掉了吗/有人来干扰了吗)配合 180 秒预算的重试经济学,在 UniBot 语境仍是空白;且无需训练 critic——零训练 VQA(≤3B)+RSM 相位触发即可。差异:VeriVLA/VeriSpace 回答「哪个动作好」,I-66 回答「世界是否已偏离任务」;前者 R26–R28 的 N 候选打分已在做,后者是新增件(F249–F251)。
3. **惯性测量单元的正确落点是「虚拟 IMU」,因为 obs 目录里根本没有 IMU**。README 观测目录是硬契约:无 IMU/陀螺仪/加速度计/基座里程计(F243/F248),字面 IMU 不可行。但「感到扰动」仍可实现:相机自运动(帧差)+`lower_body` 关节加速度+指令-观测失配+EE 位姿跳变,四信号融合成扰动分数 d_t,喂给 R29 SPG 的 ρ_t(升级为 ρ_eff)并发 `disturbance` 事件——**人为干扰轴(规则专设 2 次/任务)第一次有了体感通道**(F243/F252)。
4. **三词共振 = VER-H(验证×估计×重试)**:检测(VIM:d_t 越界)→确认(VVS:语义问答二连否定)→恢复(RSM 重进 approach,预算内 ≤2 次)。全部推理时、单模型、L0、可单开关;与 R29 SPG(ρ_eff 输入)、CAC(deadline 感知重试)、RSM(恢复相位)、ETS(事件源+3)、AOM(恢复结果入册)全部接线。主押注维持 I-60 ETS;新增 **I-66 VVS(P1)** 与 **I-67 VIM(P1)**。

**重大更新(R30 外部核查,检索日期 2026-12-10,来源见产物区 F243–F253)**:
①官网直连 567 反爬;r.jina.ai 可读;榜单/runs 与 R29 完全一致,仍 teaser(F246)。
②`leaderboard_data.json` 含 `avg_duration_sec`:8 模型 44.0–45.2s、sd 0.56s;model1 逐任务时长 24.6–63.4s——第 4 项合成证据(F245)。
③规则册逐字复核不变(F244);`unibot-v1-challenge` 数据集不存在(F247);HF 407 数据集/221 WBT/149 G1_Dex1(F247)。
④**README 观测目录完整读取:无 IMU/无基座状态/无 pivot 回传**;`obs_delta_indices` 的键集决定「送哪些观测」,示例配置=3 相机+语言+6 组状态(F243)。
⑤HF info.json 全字段核验:无 imu/gyro/accel/quat 通道;state_torso[6]/state_d435[6] 为位姿而非惯性测量(F248)。
⑥测试时验证证据族:SuccessVQA(2303.07280)、VeriVLA(2610.21985)、VeriSpace(2606.10568)、Pass-Critic(2612.05317)、Causal-History TTS(2609.18016)——方向强背书+竞争拥挤,差异化必须落在「episode 级+重试经济+零训练」(F249–F251)。
⑦IMU 证据族:PULSE/RoboCap-10k/Tactus 等均需外加传感,不可用;ForPC(2611.08664)力感知全身控制仅方向背书(F252/F253)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R29;本轮记 **R30**。

## 0. 本轮方法

1. **增量核实**:官网四页(经 r.jina.ai;直连已 567)+`leaderboard_data.json` 重解析+飞书中文规则册重读+GitHub API/README/example_policy.py 原文+HF API(数据集总量/分类计数/unibot-v1-challenge 存在性/G1_Dex1 info.json 全字段)+arXiv(测试时验证×5、IMU×8、扰动×2);全部带来源与检索日期(F243–F253)。
2. **四镜头挖掘(IM-4)**:痛点(P-96 无失败检测的单次执行/P-97 基座状态零观测/P-98 评测统计被忽略)×免费资产(语言指令+4 相机+夹爪开度=VQA 全部原料;180 秒=重试预算;`lower_body`/EE 位姿=虚拟 IMU 原料;320 次试验=统计结构)×接口(obs 目录硬契约、无新增 API 面;VQA/VIM 全部跑在我们自己部署的策略服务器内)×证据(SuccessVQA→VeriVLA/VeriSpace/Pass-Critic 证据族;ForPC 方向背书;规则 5 泛化×2 的协议结构)。四镜头全过:I-66 VVS、I-67 VIM;只过一两道被弃:字面 IMU/外置传感、IMU 导航、VQA 主策略、每帧查询、>7B 验证器、真 critic 训练。
3. **词汇交叉**:
   - **成功率**:保留「SRS 统计层(二项噪声地板+bootstrap 验收门)+重试价值入 TCE 分子+重试预算最优策略」;弃用「堆 trial/过拟合 10 次评测」「步骤分当主目标(维持)」「用 teaser 时长/分数当真实基准」。
   - **视觉问答**:保留 I-66 VVS(episode 级语义验证哨兵+异步线程+二连否定+重试触发);弃用「VQA 当主策略/LLM executive(继承 R29)」「自研 chunk 级 critic 打分器(VeriVLA/VeriSpace 已占,只吸收其零训练双轴触发进 I-56)」「每帧查询/>7B 验证器(延迟超预算)」。
   - **惯性测量单元**:保留 I-67 VIM(四信号虚拟 IMU→ρ_eff+干扰事件);弃用「真 IMU/外置传感(规则+obs 目录不允许)」「IMU 导航/SLAM(桌面任务无移动)」「学习式全身平衡恢复(维持 R29 弃用)」。
   - **三词共振**:成功率=目标函数的统计结构,视觉问答=失败的语义检测,IMU=扰动的物理检测;三者拼成「检测→确认→恢复」闭环 = VER-H;全部推理时、单模型、L0、可单开关。
4. **深化**:新增 **I-66 VVS(P1)**、**I-67 VIM(P1)**;方法件 **SRS**(不占计数,TCE 升级为 TCE-2);I-60 事件源+3(verify_fail/disturbance/task_stall);I-62 CIA 增 C15(验证器预算)/C16(估计器健全性);I-64 RSM 恢复相位与 VVS 接线;I-65 SPG 的 ρ_t 升级为 ρ_eff;I-56 TVS 可选吸收 VeriVLA 式双轴触发;I-63 AOM 存验证-恢复结果(episode 内,跨 episode 仍冻结);I-49 报告增「验证-感知-统计矩阵」。活跃 53→**55**(P0 19,P1 34,P2 2;冻结 2 维持)。
5. **修剪**:维持 R26–R29 全部弃用;新增弃用:**字面 IMU/外置传感、IMU 导航/SLAM、VQA 当主策略、自研 chunk 级 critic 主裁判、每帧 VQA 查询、>7B 验证器、为单任务训练专用 critic、堆 trial 数/过拟合评测噪声**;冻结 I-22/I-27 维持。

## 1. 榜单复核(R30:内容零变化,合成性再加一锤)

8 条 teaser 与 R29 完全一致(MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit 25.9/34.4、DM0 23.5/31.7、π0.5 22.8/30.6、GigaBrain 22.6/29.5、GR00T 20.5/28.1)。合成性证据现有四项:①遮罩+HTML 注释+占位视频(F227);②step/success 比值每模型恒定 ±1e-4(F228,本轮复算精确成立);③跨模型逐任务相关 0.098(F228,本轮复算 0.098,max 0.353,min −0.208);④**新增:平均时长 44.02–45.19s(均值 44.4s、sd 0.56s)——8 个真实团队在 32 个难度迥异任务上的时长不可能挤在 ±1.3% 内**(F245)。头部方案的路线-瓶颈解剖维持 R29 §1(F236–F242):通才协议腰斩(DM0 62.0→37.3、π0.5 42.7→17.7)、人形全身缺口、运行时开环(MolmoAct2 10–30 步批次)、接触精度、评测信号缺位五大瓶颈不变。R30 新补的一刀:**全部 8 家庭都无 episode 级失败检测/重试机制**——Pass-Critic(2612.05317)刚在 12 月提出相位语义 critic,证明头部玩家也刚意识到这块空白;UniBot 的 180 秒+人为干扰轴把这块空白的回报放大(F244/F250/F251)。

## 2. 新增痛点(P-96~P-98,接 R29 的 P-1~P-95)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-96 单次执行无失败检测:中途失败不可发现,180 秒剩余预算全部浪费** | F240(MolmoAct2 批次 10–30 步开环)、F244(单次 180 秒、超时记失败、人为干扰轴 2 次/任务)、F249–F251(测试时验证证据族) | 掉落/滑脱/未抓中/被干扰移走后,开环策略继续执行无效动作;人为干扰轴是失败重灾区却无恢复通道。需要:①episode 级状态验证(语义);②扰动检测(体感);③预算内重试(RSM 重进 approach);④重试价值定价(TCE 分子)。 |
| **P-97 基座状态零观测:SPG 稳定性代理只有运动学,人为干扰在体感上不可见** | F243(README 观测目录无 IMU/里程计/pivot 回传)、F248(HF 全字段无惯性通道)、F252(力感知控制需力传感,不可用) | R29 SPG 的 ρ_t 是纯运动学代理;推挤/移物等人为干扰只能靠未被系统化的视觉变化感知。需要:①相机自运动+lower_body 加速度+指令失配+EE 跳变的四信号融合;②扰动分数 d_t 与事件;③与 ρ_t 融合为 ρ_eff;④误报预算(<5%/分钟)。 |
| **P-98 评测统计被忽略:二项噪声地板+重试价值无定价** | F244(10 次/任务)、F245/F227/F228(teaser 不可校准)、A94 | 单任务 95% CI ±31pp(p=0.5)、总均值 std≈2.4pp;<5pp 的榜单差距不可分辨;本地消融 ±1pp 的门在 10 次评测下无法验证;重试的期望增益从未进入资源排序。需要:①SRS 统计层;②验收门改「期望 ≥3pp 或 bootstrap CI 不含 0」;③方差收缩纳入偏好;④重试价值入 TCE-2。 |

## 3. 灵感词交叉(保留/弃用与理由)

- **成功率**:保留 SRS+重试经济学(EV_retry 入 TCE 分子;重试 iff 剩余时间 ≥ t_min_recover 且次数 <B_max)。弃用堆 trial/过拟合噪声、步骤分主目标、teaser 校准。理由:F244/F245;P-98。
- **视觉问答**:保留 I-66 VVS(≤3B 零训练 VQA;问题库 holding/placed/dropped/stall/interfere/done;异步线程+事件阻塞查询;二连否定才触发;verifier 永不直接改动作)。弃用 VQA 主策略、chunk 级 critic 主裁判(只吸收双轴触发进 I-56)、每帧查询、>7B。理由:F249–F251;P-96。
- **惯性测量单元**:保留 I-67 VIM(四信号融合 d_t;ρ_eff;disturbance 事件)。弃用字面 IMU/外置传感、IMU 导航/SLAM、学习式全身平衡。理由:F243/F248/F252/F253;P-97。
- **三词共振**:检测(VIM)→确认(VVS)→恢复(RSM/CAC);成功率是三者共同的回报币种;全部推理时、单模型、L0、可单开关 → VER-H = I-66 + I-67 + SRS;主押注仍是 I-60 ETS,新品只做 P1。

## 4. 新增假设(A92–A94,接 R29 的 A1–A91)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A92** | I-66 VVS:≤3B 零训练 VQA 在 holding/placed/dropped 四类问题的离线准确率 ≥85%(holding 类有夹爪开度+EE 位姿自动真值);verifier 门控重试在 3 轴回放 +≥2pp;异步模式关键路径 0ms、事件阻塞查询 p95 ≤250ms;误触发重试造成的成功率损失 ≤0.5pp | 中(F249 成功检测即 VQA 已验证可泛化;F250/F251 同族;但 UniBot 场景域偏移未知) | E95/E97 | 退「仅 holding 类问题(真值可校准)」→退「仅事件触发查询」→整层关断 |
| **A93** | I-67 VIM:合成扰动回放中检出延迟 <150ms、误报 <5%/分钟;四信号融合支配任一单信号;接入 ρ_eff 后三轴回放 +≥1pp、零摔倒 | 中(信号物理来源明确;但真实人为扰动的谱型未知) | E96 | 退「仅相机帧差」→退「仅 lower_body+指令失配」→保留 R29 运动学 ρ_t |
| **A94** | SRS/TCE-2:重试价值定价改变 top-10 队列 ≥2 项排序;320 次二项地板下验收门改为「期望 ≥3pp 或 bootstrap CI 不含 0」后,4 周 pp/GPU·天 校准误差收缩 | 中高(数学结构确定;EV 估计自证偏差仍在) | E95(统计部分)/E93 | 退回 TCE v1;SRS 降级为登记工具 |

> 继承:A1–A91 按 R29 闸门继续;R30 只叠加 A92–A94。

## 5. 下轮计划(E95–E98 新增,E86–E94 继续在飞;全部本地/离线/合成,不占真机)

1. **E95 VQA 验证器离线审计(0.3 GPU·天)**:G1_Dex1 回放构造问题库;holding 类用夹爪开度+EE 位姿自动标注真值;测零-shot ≤3B VLM(Qwen2.5-VL-3B/SmolVLM 类)与 LoRA 微调两档;测 ROI 裁剪/分辨率对 p95 延迟的影响;查询频率消融 {0.2,0.5,1,2}/s;产出问题库 v1+延迟-精度曲线。
2. **E96 虚拟 IMU 审计(0.15 GPU·天)**:回放注入合成扰动(基座平移/旋转脉冲、EE 处外力代理);四信号(lower_body 加速度/EE 跳变/相机帧差/指令失配)各自+融合的检出率/延迟/误报;与 R29 ρ_t 对比;零摔倒检查;产出 ρ_eff 公式 v1。
3. **E97 重试闭环回放(0.15 GPU·天)**:注入失败(掉落/未命中/干扰移物);VVS 触发→RSM 重进 approach;统计 180 秒内重试次数×成功率增益;B_max∈{0,1,2,3} 与 t_min_recover 阈值扫描;TCE-2 重试价值入账、队列重排。
4. **E98 验证-感知-统计矩阵(0 GPU·天)**:8 teaser 家庭×3 新组件(episode 级验证/扰动感知/重试)空白矩阵;与 VeriVLA/VeriSpace/Pass-Critic 的差异表;进 I-49 报告。
5. **E82 扩展**:规则册精读清单追加「episode 内重试/重复抓取是否被允许或计分」「验证器/观测器等『策略内部组件』在单一模型条款下的边界」;与 R27–R29 清单合并一次读完。
6. **继承**:E86–E94(I-63 AOM/HIL-T/I-64 RSM/WBT 迁移/TCE/E91 SPG/E92 CAC/E93 账本/E94 矩阵)继续;E78–E85 继续。
7. **资源**:E95–E98 合计 **0.6 GPU·天**;长期成本 +≤3B 验证器共驻自部署 GPU(TCE GPU·天 计价);VVS 全量在 E95+E82 双门后开;VIM 全量在 E96+E82 双门后开。

## 6. 本轮最大风险

**一句话**:①VQA 在 UniBot 域(头部/腕部相机、夹爪视角)的准确率可能 <85%,误检引发无谓重试反而丢分;②虚拟 IMU 的合成扰动谱型与真实人为推挤不符,ρ_eff 误报触发中性回退打断正常执行;③重试逻辑与 180 秒 deadline/步骤分交互复杂,恢复失败可能比不重试更差;④SRS 的 EV 估计自证偏差。**可观测前兆**:E95 holding 类准确率 <80% 或 p95 >400ms;E96 误报 >5%/分钟或融合不优于单信号;E97 B_max=1 时成功率增益 ≤0 或恢复中摔倒 >0;E93 校准误差不收缩。**退路链**:VVS 退「仅 holding 问题」→「仅事件触发」→关断;VIM 退「仅帧差」→「仅运动学」→保留 R29 ρ_t;重试退「B_max=0(只检测不重试,事件仅记日志)」→关断。所有新增单开关,主栈回 R29 原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F242 继承 R1–R29;本轮新增 **F243–F253(检索日期 2026-12-10)**:
  - **F243 官方观测目录完整读取(硬契约)**:https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md ——obs 目录共 12 键:图像 4(`observation.images.cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist`,均 `[480,640,3]` uint8)+状态 7(`left_arm[7]`/`right_arm[7]`/`left_ee_pose_gripper_base[6]=xyz+rpy`/`right_ee_pose_gripper_base[6]`/`left_gripper[1]`/`right_gripper[1]`/`lower_body[15]`)+`observation.language`(str)。**无 IMU/陀螺仪/加速度计、无基座里程计、无 pivot/base_command 回传**。metadata 三旋钮语义:`obs_delta_indices` 的**键集决定送哪些观测**(只送声明的键),值为时间堆叠偏移(≤0,严格递减,首帧 pad);`image_resize` 用 `cv2.resize` 按键缩放;`action_chunk_size` ≥1。example_policy.py 示例配置:3 相机 `[-10,-5,-2,0]`+语言 `[0]`+6 组状态 `[-4,-2,0]`、`cam_left_high` resize `[240,320]`、腕相机 `[128,128]`、`ACTION_CHUNK_SIZE=8`。传输层(policy/web_policy.py,325 行):图像 JPEG q95/4:4:4 有损,状态 ndarray 无损;请求仅 `get_action`/`policy_reset` 两路;`/healthz` 探活。
  - **F244 规则册逐字复核(不变)**:https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh(经 r.jina.ai)。关键条款与 R29 F226 一致:①32 任务抓取/放置/双手协作;②仅多任务通才赛道,同一模型全任务,不得混用多模型,模型类型不限;③每任务 10 次独立运行=5 类泛化各 2 次(位置/干扰物/桌面背景/未见物品/人为干扰);④单次最大 180 秒,超时记失败,按执行情况算步骤分;⑤实时榜单按 32 任务**总平均成功率**排序,同分按**总平均步骤分**,再同分**早提交者**靠前;⑥单任务测试通道不计分;⑦「模型在线接收观测并输出动作,直至任务成功、失败或超时」——episode 内行为未细述(E82 追加精读)。
  - **F245 榜单数据重解析(合成性第 3、4 项证据精确复现+新增)**:https://unibot.unitree.com/leaderboard_data.json(经 r.jina.ai;Published 2026-10-08)。结构:`generated_from:"gen_leaderboard.py"`、32 tasks、8 models、`generalist` 8 条、`specialist` 空;每模型含 `avg_success_rate/avg_duration_sec/avg_step_score/task_metrics[32]{task,success_rate,avg_duration_sec,step_score}`。复核:①step/success 比值每模型恒定(MolmoAct2 1.3131±0.00011 … GR00T 1.3707±0.00019,与 F228 逐位一致);②跨模型逐任务成功率相关均值 0.098(中位 0.109,max 0.353,min −0.208);③**新增:8 模型平均时长 44.02/43.74/44.59/45.19/45.11/43.88/43.76/44.71s(均值 44.4s、sd 0.56s)——真实团队×32 任务不可能如此齐整;model1 逐任务时长 24.6–63.4s**。结论:teaser 不可校准,维持 F227/F228 判定。
  - **F246 官网可达性变化**:直连 https://unibot.unitree.com/ 现返回 HTTP 567+反爬校验页(本轮新观察);经 r.jina.ai 代理可读,leaderboard.html(8 条 teaser,副题「按平均成功率与步骤分综合排序」)与 runs.html(Coming Soon)内容与 R29 一致,无新增真实数据。
  - **F247 HF 数据集群计数与 unibot-v1-challenge 不存在**:https://huggingface.co/api/datasets?author=unitreerobotics ——全量 407 个;其中 WBT 221 个、G1_Dex1 149 个(R29 记 406/161,以本轮 API 全量计数为准,口径差异不再深究);`unibot-v1-challenge` 数据集查询返回 HTTP 401/404,**公开渠道不存在**(任务提示中的该数据集名未获证实)。
  - **F248 G1_Dex1_FruitCollection info.json 全字段核验**:https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FruitCollection/raw/main/meta/info.json ——1050 episodes/340,701 frames/30fps;特征键全集:图像 4(head_stereo_left/right、wrist_left/right)+观测状态 13(left_arm/right_arm[7]、left/right_gripper[1]、lower_body[15]、left_leg/right_leg[6]、left/right_ee_pose_gripper_base 与 _torso[6]、state_torso[6]、state_d435[6]、waist_state_joint[3]、recomputed_ee_valid[1] int8)+动作 16(left/right_arm[7]、gripper[1]、lower_body[15]、**pivot[7]**、gripper_controls[4]、left/right_leg[6]、base_command[4]、EE pose×4、action_torso[6]、action_d435[6]、waist_action_joint[3])。**全字段无 imu/gyro/accel/quaternion 通道;state_torso/state_d435 为 6 维位姿,不是惯性测量**。
  - **F249 SuccessVQA(成功检测=VQA 的开山与背书)**:https://arxiv.org/abs/2303.07280(2023-03-13)——把成功检测形式化为视觉问答(SuccessVQA),用 Flamingo 类 VLM+人类奖励标注训练,在模拟家务语言条件 agent、真实机器人操作、第一人称视频三个域验证,可泛化到未见语言与视觉变化。**背书「VQA 做成功/失败检测」路线;其检测器需训练,我们走零训练小模型+自动真值校准**。
  - **F250 VeriVLA(chunk 级测试时验证)**:https://arxiv.org/abs/2610.21985(2026-10-15)——flow-based VLA 天然随机,同一观测不同噪声种子产出质量不一的 chunk;提出免训练双轴触发(块内时间变化+跨样本方差)检测关键状态,触发后用 JEPA 潜在世界模型对候选 chunk 验证再执行。**与 R26–R28 的 N 候选打分同族;其双轴触发可被 I-56 吸收;但它管「选哪个 chunk」,不管「任务状态是否已坏」**。
  - **F251 验证/恢复证据族(2026 下半年密集出现,方向背书+竞争拥挤)**:①VeriSpace https://arxiv.org/abs/2606.10568(2026-06-09)——空间接地的动作验证,区分候选间细小几何差异并评估任务进展;②Pass-Critic https://arxiv.org/abs/2612.05317(2026-12-03)——相位语义 critic+在线到离线记忆,判断候选该延迟/跳过/重采样,判据跨 episode 复用;③Causal-History TTS https://arxiv.org/abs/2609.18016(2026-09-16)——WAM 只见过成功轨迹,执行偏离后错误进入因果史持续污染预测,把失败恢复重构为对因果史的测试时缩放。**共同指向:episode 级失败检测+恢复是公认空白;但三者的检测器都要训练/世界模型,UniBot 语境的「零训练 VQA+重试经济学」组合未被占据**。
  - **F252 ForPC(力感知全身控制,方向背书)**:https://arxiv.org/abs/2611.08664(2026-11-05)——人形推车任务中力感知显著提升全身控制精度。**依赖力传感,本 API 无;仅背书「扰动感知对 humanoid 操作重要」**。
  - **F253 IMU 证据族检索(全部不可直接用)**:arXiv 检索 IMU×manipulation(cs.RO,2026 降序):PULSE(五模态数据集)、RoboCap-10k/RoboCap(自我中心采集平台)、Tactus(触觉+姿态手套)、Flexibility-Aware(分布式 IMU 估计形变)、SomaAlign、MotorSense(EMG)——**全部依赖外加传感/穿戴设备,UniBot 规则与 obs 目录均不允许;「IMU」一词只能落为软件估计器**。
- **内部事实**:I-66 VVS 的问题库/触发规则/异步线程/预算门;I-67 VIM 的四信号定义与融合公式;SRS 的二项地板与重试价值公式;TCE-2 的重试项。均为**内部构造**。**内部初判**:VQA/虚拟 IMU 全部运行在选手自部署的策略服务器内,不新增官方 API 面、不改变 obs/action 契约;`holding` 类问题可用官方 `left/right_gripper` 开度+EE 位姿构建自动真值;`placied/dropped/interfere` 类无真值,只能零-shot+一致性投票;两件默认关断,E95/E96+E82 双门后开;最终以 E82 规则册人工精读为唯一裁定。
- **工作假设更新**:①官方 obs 目录无 IMU/基座状态(F243/F248),「惯性感知」唯一合法路径是软件估计器;②成功率评测=320 次二项试验,本地验收门改为「期望 ≥3pp 或 1k 次 bootstrap CI 不含 0」;③测试时验证的 chunk 级已拥挤(F250/F251),我们卡位 **episode 级状态验证+重试经济学**;④teaser 合成性证据增至 4 项(F245),继续禁止校准;⑤重试价值进入 TCE 分子,重试预算受 deadline 约束(命题 82);⑥所有新增单开关、默认关,过 HIL-T 台账(R27 维持)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R29;本轮记 **R30**。
- **计数**:R29 活跃 53(P0 19/P1 32/P2 2);R30 新增 **I-66 VVS(P1)、I-67 VIM(P1)**;活跃 **55**(P0 19/P1 34/P2 2);冻结 **2**(I-22/I-27);无新增冻结;新增 8 条弃用方向(字面 IMU/外置传感、IMU 导航/SLAM、VQA 当主策略、自研 chunk 级 critic 主裁判、每帧 VQA 查询、>7B 验证器、单任务专用 critic、堆 trial/过拟合评测噪声)。
- **主线演进**:R17 最难 5 厘米→R18 CBF→R19 MPC→R20 VAST→R21 韧性→R22 能量经济→R23 接触智能→R24 C3-H→R25 TIC-H→R26 EHP-H→R27 SOL-H→R28 RSM-H→R29 POS-H→R30 **VER-H 验证×估计×重试超层**(第十四层)。全部正交叠加,单开关可回退。

## 1. 算法名称

**VER-H:Verification × Estimation × Retry(验证×估计×重试超层)**
- **I-66 VVS(VQA Verification Sentinel,语义验证哨兵,P1,本轮新增)**:episode 级任务状态验证器——零训练 ≤3B VQA 模型,问题库 {holding_L/R, placed, dropped, stalled, intruded, done};触发=RSM 相位边界+活跃相位内每 T_v=2s+事件(VIM 扰动/夹爪异常);v0 异步线程跑在 get_action 间隙(关键路径 0ms),关键事件阻塞查询 p95 ≤250ms;二连否定才发 `verify_fail` 事件;verifier 永不直接改动作,决策权在 RSM/ETS。
- **I-67 VIM(Virtual-IMU Disturbance Observer,虚拟惯性观测器,P1,本轮新增)**:四信号扰动估计器——s1 相机自运动(cam_left_high 下采样帧差/稀疏光流幅度)、s2 `lower_body` 关节加速度(obs 堆叠差分)、s3 指令-观测失配(我方发出的 base/pivot 增量 vs 场景/EE 实际变化)、s4 EE 位姿跳变(|Δee| 超阈值且夹爪闭合);融合 `d_t=max(ŝ1,ŝ2,ŝ3,ŝ4)`;连续 2 拍越界发 `disturbance{magnitude}` 事件;`ρ_eff = ρ_kin × (1−κ·d_t)` 喂 I-65 SPG;纯算术 <1ms。
- **方法 2 SRS(Success-Rate Statistics,不占计数)**:成功率统计层——单任务 `Var=p(1−p)/10`、总均值 `std=sqrt(p̄(1−p̄)/320)`;重试价值 `EV_retry = P_fail_mid × P_detect × P_recover(剩余时间)`;重试 iff `剩余时间 ≥ t_min_recover(task)`(演示分位数)且 `attempts < B_max≤2`;验收门「期望 ≥3pp 或 bootstrap CI 不含 0」;TCE 升级 TCE-2。
- **升级项(不重复计数)**:I-60 ETS 事件源+3(`verify_fail`/`disturbance`/`task_stall`);I-62 CIA 扩为 C1–C16(+C15 验证器预算/+C16 估计器健全性);I-64 RSM 恢复子相位与 VVS 接线(verify_fail→re-approach);I-65 SPG 的 ρ_t 升级为 ρ_eff(可选输入,缺省退化为 R29 原样);I-56 TVS 可选吸收 VeriVLA 式双轴触发(块内变化+跨样本方差分配 N,零训练);I-63 AOM 存「验证问题-答案-结局」(episode 内复用,跨 episode 仍冻结);I-49 报告增「验证-感知-统计矩阵+与 VeriVLA/Pass-Critic 差异表」;TCE→TCE-2。
- **方法 0/1 维持**:IM-4 四镜头矩阵继续;PEV→TCE(R29)→TCE-2(R30,加重试项与统计门),不重复计数。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63/I-64/I-65/I-66/I-67;L1 快权重与硬门控仍冻结(E82 为唯一放行口);I-66/I-67 默认关断,E95/E96+E82 双门后开。

## 2. 核心思想(十二句)

1. **成功率是 320 次二项试验的均值**:单任务 10 次(p=0.5 时 95% CI ±31pp)、总均值 std≈2.4pp(p̄=0.25)——榜单 <5pp 差距不可分辨;策略目标应是「期望成功率的真实提升」,验收靠回放 bootstrap,不靠 10 次评测(F244;P-98)。
2. **180 秒内失败=剩下的时间全部作废**:头部方案批次开环(F240),掉落/滑脱/被移走后继续演;人为干扰轴(规则专设 2 次/任务,F244)无恢复通道——**失败边际是成功率最大的未开发金矿**(P-96)。
3. **测试时验证已成 2026 热点但挤在 chunk 级**:VeriVLA(双轴触发+JEPA 验证)、VeriSpace(空间接地)、Pass-Critic(相位语义 critic+记忆)都在回答「哪个候选好」(F250/F251);**「任务状态是否已坏」的 episode 级验证+重试经济学仍是空白**。
4. **VQA 是 episode 级验证的正确形态**:SuccessVQA 证明成功检测可形式化为 VQA 且可泛化(F249);我们用零训练 ≤3B 模型+官方 obs 原料(语言指令+4 相机+夹爪开度)构建问题库,不需要训练 critic、不碰策略权重(F243)。
5. **verifier 只发事件,不做决策**:VVS 的输出是 `verify_fail/dropped/intruded` 等事件进 I-60 ETS,由 RSM 决定 re-approach、由 CAC 决定预算——重演 R29「调节器不碰手臂」的失败半径纪律。
6. **obs 目录里没有 IMU 是硬事实**:12 键目录无任何惯性/基座通道(F243/F248),字面 IMU、IMU 导航、外置传感全部非法(F253);但「感到扰动」可用软件合成。
7. **虚拟 IMU=四信号融合**:相机自运动+lower_body 加速度+指令失配+EE 跳变;外部推挤必然同时打在「场景相对运动」与「本体谐调」上,双通道冗余压误报(F243/F252;P-97)。
8. **ρ_eff 把 R29 SPG 升级为「有体感的姿势调节器」**:d_t 越界→立即回中性+冻结 lean,把「人为干扰」从视觉后知后觉变成毫秒级反射;ρ_kin 缺失时自动退化为 R29 原样(正交可关断)。
9. **重试是门控马尔可夫链,阈值策略最优**:仅当 `剩余时间 ≥ t_min_recover(演示分位)` 且 `attempts < B_max` 才重试;恢复失败不得比不重试更差(恢复动作走已验证的 approach/grasp 原语,不用新策略)(命题 82)。
10. **TCE-2 把重试价值入账**:`EV_retry = P_fail_mid × P_detect × P_recover` 进分子;人为干扰轴的 P_fail_mid 最高,重试价值也最高——资源排序第一次对齐「规则最难的部分」(F244;P-98)。
11. **四层栈合体**:R28 RSM(状态)+R29 SPG/CAC(身体/算力)+R30 VVS/VIM(语义验证/体感)+TCE-2(统计经济学);全部推理时、单模型、L0、可单开关;主押注仍是 I-60 ETS,新品只做 P1。
12. **修剪即聚焦**:字面 IMU、IMU 导航、VQA 主策略、chunk 级 critic 主裁判、每帧查询、>7B 验证器、单任务专用 critic、堆 trial 过拟合——八条全部弃用,把 0.6 GPU·天 集中在 VVS/VIM 两个可证伪的运行时件上。

## 3. 形式化定义

### 定义 26(I-66:VQA 语义验证哨兵 VVS)

**问题库**:`Q = {q_hold^L, q_hold^R, q_placed, q_dropped, q_stalled, q_intruded, q_done}`,每问题绑定图像源(高位相机全帧或 EE 投影 ROI 裁剪)+语言锚(官方 `observation.language` 的目标物/目标位描述)+判定阈值。**真值可得性**:q_hold 可由 `left/right_gripper` 开度+EE 位姿稳定性自动标注(离线校准);q_placed/q_dropped/q_intruded 无真值,依赖零-shot+跨问题一致性。

**触发**:`T = 相位边界(RSM enter/exit) ∪ {活跃相位内每 T_v=2s} ∪ {VIM disturbance 事件} ∪ {夹爪开度异常(闭合但 EE 无载荷位移模式)}`;典型 episode 查询 3–8 次。

**执行**:v0 异步线程——策略服务器在两次 `get_action` 间隙对最新帧缓存跑 VQA,`get_action` 读最近答案(新鲜度 ≤1 观测周期,过期视为未知);关键事件(疑似掉落/干扰)升级为阻塞查询,预算 p95 ≤250ms,超时返回 unknown。

**裁决**:`verify_fail` 事件需**二连否定**(同一问题连续两次否答或两个一致问题同时否答);单次否答只记日志与降低 `conf_prev`。事件→I-60 ETS→I-64 RSM:`verify_fail ∧ 剩余时间 ≥ t_min_recover ∧ attempts<B_max → re-approach`;否则→记录并继续/保守收尾。

**护栏**:VVS 永不直接修改动作;unknown/超时一律放行原策略;误触发率由 E95/E97 标定;单开关 `vvs.enabled`,默认关。

### 定义 27(I-67:虚拟惯性观测器 VIM)

**信号**(全部来自官方 obs 与我方历史动作):
- `s1 相机自运动`:`cam_left_high` 降采样(如 80×60)灰度帧差/稀疏光流幅度,分块取上四分位以抗物体自身运动;
- `s2 本体加速度`:`lower_body[15]` 堆叠帧二阶差分的 L2 范数(经 obs_delta_indices 的 `[-4,-2,0]` 可得);
- `s3 指令失配`:|我方发出的 pivot/base 增量| 与 |EE pose 在 base 系的相应变化| 的残差(宿主低层未跟踪指令=受扰);
- `s4 EE 跳变`:夹爪闭合时 `|Δee_pose| > θ_ee`。

**融合与事件**:`ŝ_i = clip(|s_i|/θ_i, 0, 1)`,`d_t = max_i ŝ_i`;`d_t > θ_d` 连续 2 拍(≥50ms)→ `disturbance{magnitude=d_t}` 事件(ETS+RSM+SPG 共享);恢复期(回中性后)`d_t` 持续高位 >W_d → 升级为疑似干扰事件供 VVS 确认。

**与 SPG 融合**:`ρ_eff = ρ_kin × (1−κ·d_t)`,κ∈[0,1) 缺省 0.5;ρ_eff < ρ_min → 回中性(继承 R29 回退协议);VIM 关断时 ρ_eff≡ρ_kin(R29 原样)。

**复杂度与护栏**:纯数组算术 <1ms;无学习、无新传感;单开关 `vim.enabled`,默认关。

### 定义 28(方法 2:SRS 统计层与 TCE-2)

**统计地板**:单任务 `p̂ ~ Binomial(10,p)/10`,`sd=sqrt(p(1−p)/10)`(p=0.5 时 15.8pp,95% CI ±31pp);总均值 `sd=sqrt(p̄(1−p̄)/320)`(p̄=0.25 时 2.4pp,95% CI ±4.7pp)。**推论**:①本地消融结论必须来自回放 bootstrap(≥1k 次)而非「10 次评测」;②两个提交的总平均成功率差距 <4.7pp 不构成显著排序证据;③同分(1/320 粒度)非罕见,步骤分 tie-break 有小而正的 EV(TCE 的 λ_step 保留但微小)。

**重试价值**:`EV_retry(task) = P_fail_mid(task) × P_detect × P_recover(剩余时间分布)`;`P_fail_mid` 由 E97 注入回放估计(预期人为干扰轴最高);`P_recover` 为「从重进 approach 到完成」在剩余时间内的成功概率(演示分位数外推)。

**TCE-2**:`EV_i = [(ΔP_succ_i + EV_retry_i) × P(gate)_i + λ_step × Δstep_i × 1[tie]] / [GPU·day_i + λ_ms × Δms/chunk_i + λ_time × t_submit_i] − penalty_teaser_i`;新增偏好:同 EV 下取方差收缩更大者(确定性解码/一致相位)。

### 定义 29(重试门控最优性,命题 82 的形式化)

episode 为二值状态链 `{executing, failed_detected, recovered}`;动作 `{continue, retry}`;约束 `t + t_min_recover ≤ 180 ∧ attempts < B_max≤2`;单步收益:成功=1、失败=0、重试成本=消耗时间×机会成本。**贪心阈值策略**(条件满足即重试、恢复走已验证原语)是该链的最优策略(标准最优停时论证);`B_max>2` 因 t_min_recover 分位数与人为干扰频率联合受限,E97 扫描确认。

### 定义 19-R30 扩展(I-62 CIA 新检查项)

- **C15 验证器预算**:VVS 查询次数 ≤10 次/episode;异步模式关键路径增量 0ms;阻塞查询 p95 ≤250ms;unknown 放行率 100%;误触发重试造成的成功率损失 ≤0.5pp(E97 标定)。
- **C16 估计器健全性**:VIM 输入仅为官方 obs+我方动作史;ρ_eff 单调、有界 [0,ρ_kin];误报 <5%/分钟;VIM 关断时输出与 R29 完全一致(差分测试);无 NaN/Inf 注入路径。

**性质**:C15=「验证器不能比不验证更差」的必要条件;C16=「估计器不能污染 R29 栈」的必要条件;并入 E85 回归与 E95/E96 闸门。

## 4. 算法步骤

### 离线阶段(增量,接 R29 D18–D20)

```
D21 VVS 问题库与校准(0.3 GPU·天,E95):问题库 v1→holding 类自动真值
    (夹爪开度+EE 位姿)→零-shot ≤3B VLM 基线→LoRA 可选→ROI/分辨率-延迟曲线
    →触发参数(T_v, 二连否定, B_max)标定
D22 VIM 信号标定(0.15 GPU·天,E96):四信号归一化阈值→合成扰动注入
    →ROC(检出率 vs 误报)→ρ_eff 公式 v1→差分测试(关断=R29)
D23 SRS/TCE-2 账本(0 GPU·天,E97 统计部分):重试价值公式入账→队列重排
    →验收门切换(期望 ≥3pp 或 bootstrap CI)→4 周校准
```

### 在线阶段(每 chunk;接 R29 t29_step,升级为 t30_step——只在三处增行)

```
def t30_step(obs, srv):
    ... (S3D/BCP/CDS/RSM/AOM/R29 全部原样) ...

    # ---- I-67-新1:虚拟 IMU(确定性,<1ms;默认关)----
    if vim.enabled:
        d_t = vim.update(obs, srv.prev_chunk, srv.prev_obs)     # 四信号融合
        if d_t > vim.theta_d: srv.events.push('disturbance', d_t)
        rho = srv.rho_kin * (1 - vim.kappa * d_t)                # ρ_eff
    else:
        rho = srv.rho_kin                                        # R29 原样

    # ---- I-66-新2:VVS 读数(异步,关键路径 0ms;默认关)----
    v = vvs.latest(srv)                                          # 异步线程产物
    if v.stale: v = vvs.blocking_query(srv, timeout=0.25)        # 仅关键事件
    if v.fail_streak >= 2:
        srv.events.push('verify_fail', v.question)

    # ---- I-60/ETS:事件调度(R29 原样 + 3 新事件源)----
    phi, reg = rsm.dispatch(srv.events, srv.phi)                 # verify_fail/
                                                                 # disturbance →
                                                                 # 可能 re-approach
    # ---- R29 原样:SPG(ρ 换成 rho)→CAC→N 候选→打分→投影→填充----
    posture = spg.update(obs, srv.prev_chunk, srv.phi, srv.posture, rho=rho)
    K = cac.chunk_for_phase(srv.phi, posture.mode, srv.deadline_left)
    if cac.deadline_risk(srv): obs_cfg, N = cac.degrade(srv)
    ctx = [language, coord_token(...), rsm.tokens(srv.phi, srv.reg)]
    cands = cot.sample_n(obs, ctx, N=N)
    S = [lik(c) + β·llr(c) + γ·Q̂(c) for c in cands]
    chunk = cands[argmax(S)]
    ... (BCP 投影/I-58 填充/SHD/E3H/R-Grid 原样) ...
    chunk.pivot = spg.compose(posture, srv.prev_chunk.pivot)
    chunk = cac.truncate(chunk, K)
    # ---- I-66-新3:相位边界排program异步查询(不阻塞)----
    if rsm.phase_changed(srv) or vvs.budget_left(srv):
        vvs.schedule_async(srv, phi, obs_cache)                  # T_v 节流
    return chunk
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.vim={d_t:0, streak:0}, srv.vvs={fail_streak:0, q_budget:10,
#   last_answer:None}, srv.attempts=0, srv.recover_log=[];reset 清零
# HIL-T 台账增列:vim_ms, d_t_max, disturb_events, vvs_queries, vvs_block_ms,
#   fail_streak_max, retries, retry_success
# 线程安全:vvs 异步线程只写 srv.vvs 快照(RLock);obs 缓存为不可变副本
# L1 快权重/硬门控:条件编译,默认关(E82 规则册人工精读为唯一放行口)
```

**叠加次序**:`S3D→BCP 相位/角色→I-64 谓词/寄存器→I-67 VIM(d_t/ρ_eff)→I-60 事件调度(事件源+3)→I-63 AOM→I-65 SPG(ρ_eff)→CAC 相位 chunk/降级→I-56 N 候选(上下文=语言+coord+RSM token+可选 posture token+mem)→BCP 投影→I-58 保守填充→CDS/SHD→EFE→下游控制链→I-66 VVS 异步调度→R-Grid 端口(看门狗+HIL-T 采样)`

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| VIM 四信号 | O(15+6+80×60),<1ms | 纯数组算术;帧差用降采样灰度 |
| VVS 异步查询 | 关键路径 0ms | ≤3B 模型在自部署 GPU 的闲时线程;每查询 100–300ms |
| VVS 阻塞查询 | p95 ≤250ms | 仅关键事件;每 episode ≤2 次(C15) |
| VVS 共驻显存 | +≤3B(约 6–8GB int4) | TCE GPU·天 计价;不进关键路径 |
| E95–E98 | 0.6 GPU·天 | E95 0.3+E96 0.15+E97 0.15+E98 0 |
| 总延迟增量预算 | VIM <1ms + VVS 异步 0ms(阻塞 ≤250ms 限事件) | HIL-T 台账验证 p95/超时率不升 |

**实时性证书**:VIM 全确定性(差分+阈值);VVS 在闲时线程,不占用 get_action 关键路径(v0);两件均无新增学习前向进入控制回路;所有新增单开关;关断=逐位回到 R29 栈(差分测试保证)。

## 6. 正确性论证(命题+论证+实测门)

- **命题 79(VVS 重试增益下界)**:若验证器对失败状态的查全/查准 ≥85%(E95 标定)、恢复原语成功率 ρ_rec>0、且误触发率 ε 受 C15 约束,则期望成功率增益 ≥ P_fail_mid×P_detect×ρ_rec − ε×P_false_retry_cost > 0;增益上界为 B_max 次重试的几何和。**可证伪形式**:E97 中 B_max=1 的成功率增益 ≤0 或恢复过程摔倒 >0 → 命题不成立。**实测门 E97。**
- **命题 80(虚拟 IMU 可检性)**:外部扰动必同时改变「世界系场景在相机中的投影」(s1)与「本体谐调状态」(s2/s4)至少二者;四信号 max-融合在固定误报率下召回不低于任一单信号(单调性)。**可证伪形式**:E96 中融合不优于最优单信号、或对真实扰动谱型(若有录回)失配 → 退单信号或关断。**实测门 E96。**
- **命题 81(统计噪声地板)**:320 次二项试验的总均值 std ≤2.6pp(p̄∈[0.2,0.4]);因此任何 <5pp 的提交间差距不构成 95% 显著排序证据;本地验收必须用回放 bootstrap。**可证伪形式**:官方若公布单任务次数 >10 或重复评测,重算地板;若实测地板显著小于理论值 → 协议另有方差控制。**实测门:真实榜单(当前不可得)。**
- **命题 82(重试阈值最优)**:在定义 29 的门控马尔可夫链下,「条件满足即重试」的贪心阈值策略最优(最优停时:等待的价值随剩余时间单调递减,条件满足时立即行动支配任何延迟)。**可证伪形式**:E97 中任意非阈值策略(如无条件重试/永不重试)在回放网格上严格优于阈值策略 → 命题不成立。**实测门 E97。**
- **命题 75–78(R29,继承)**:SPG 有界安全/CAC deadline 占优/TCE 成功优先/通才落差先验不变;命题 75 的 ρ_t 由 ρ_eff 替换后,单调性与回中性论证不变(VIM 仅使 ρ 更保守)。

## 7. 实验设计(E95–E98 新增;E86–E94 与 E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E95 | **VQA 验证器离线审计(0.3 GPU·天)** | G1_Dex1 回放构造问题库;holding 类自动真值(夹爪开度+EE 位姿);零-shot ≤3B VLM 两档+LoRA 可选;ROI/分辨率-延迟曲线;查询频率 {0.2,0.5,1,2}/s 消融 | 四类问题准确率 ≥85%(A92);p95 ≤250ms;holding 类 ≥90%;失败→仅 holding 问题→仅事件触发→关断 |
| E96 | **虚拟 IMU 审计(0.15 GPU·天)** | 合成扰动注入回放(基座平移/旋转脉冲、EE 外力代理);四信号 ROC;融合 vs 单信号;ρ_eff 差分测试(关断=R29 逐位一致);零摔倒 | 检出延迟 <150ms;误报 <5%/分钟;融合支配单信号(A93);三轴回放 +≥1pp;失败→仅帧差→仅运动学 |
| E97 | **重试闭环回放(0.15 GPU·天)** | 注入失败(掉落/未命中/干扰移物);VVS 触发→RSM re-approach;B_max∈{0,1,2,3}×t_min_recover 阈值网格;TCE-2 重试价值入账、top-10 队列重排 | B_max=1 增益 >0 且恢复零摔倒(命题 79/82);误触发损失 ≤0.5pp;队列重排 ≥2 项(A94);失败→B_max=0 只记日志→关断 |
| E98 | **验证-感知-统计矩阵(0 GPU·天)** | 8 teaser 家庭×3 新组件(episode 验证/扰动感知/重试)空白矩阵;与 VeriVLA/VeriSpace/Pass-Critic 差异表;进 I-49 报告节 | 识别 ≥2 个有外部锚的系统层空白;差异表明确「episode 级 vs chunk 级」分工;无 GPU |
| E82 扩展 | 规则册人工精读(追加) | 追加条款:episode 内重试/重复抓取的允许性与计分;策略内部组件(VQA/观测器)在单一模型条款下的边界;180 秒计时与恢复交互 | 输出 VVS/VIM/重试开/关判定;任何禁止表述→对应件退离线或关断 |
| 继承 | E86–E94/E78–E85 | I-63 AOM/HIL-T/I-64 RSM/WBT 迁移/TCE/E91 SPG/E92 CAC/E93 账本/E94 矩阵继续 | 按原闸门;R30 不重复 |

> E95–E98 合计 **0.6 GPU·天**;与 R27–R29 在飞实验共享基建;VVS 全量在 E95+E82 双门后;VIM 全量在 E96+E82 双门后;重试逻辑在 E97+E82 双门后。

## 8. 风险登记簿 v30(增量,继承 R29)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-VVS-1 域偏移:VQA 在头/腕相机视角准确率不足** | 误检/漏检;误触发重试丢分 | ROI 裁剪+问题分解;二连否定;holding 类真值校准;E95 双门;退「仅 holding」→关断 |
| **R-VVS-2 异步竞态/新鲜度** | 读到过期答案做错决策 | 答案带时间戳,过期=unknown=放行;RLock 快照;E85 回归 |
| **R-VIM-1 合成扰动谱型失配** | 真实推挤漏检或误报打断执行 | 保守 θ_d;连续 2 拍;max-融合冗余;E96 门;退单信号→关断 |
| **R-VIM-2 ρ_eff 与 SPG 交互** | 过度保守回中性,lean 增益被吃掉 | κ 可调+消融;ρ_eff 只降不升;关断=R29 逐位一致(差分测试) |
| **R-RT-1 重试比不重试更差** | 恢复失败浪费剩余时间甚至摔倒 | 重试走已验证 approach/grasp 原语;阈值门(命题 82);B_max≤2;E97 网格;退 B_max=0 |
| **R-SRS-1 EV 自证偏差** | 队列失真 | 4 周预测-实测校准(R29 R-TCE-1 维持);SRS 降级为登记工具 |
| **R-RULE-1 重试合规性未知** | 重试被判违规或计分不利 | E82 人工精读为唯一裁定;重试默认关;只检测不重试模式可先行 |
| **R-HEAD-1 teaser 指标合成(维持)** | 校准失真 | F245 四项证据;teaser 罚项维持 |
| **R-RSM/AOM/ETS/CIA/SPG/CAC(R26–R29 继承)** | 继承不变 | 继承不变;I-66/I-67 均整项可关断 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-65**:R1–R29 明细继承;**I-66/I-67 本轮新增**;I-63/I-62/I-60/I-59/I-57/I-56/I-52/I-49/I-44/I-65 为升级/接线不重复计数;**方法 2 SRS / TCE-2** 为方法件,不占清单计数。
- **计数**:活跃 **55**(P0 19 / P1 34 / P2 2);冻结 **2**(I-22/I-27);新增弃用 8 条(字面 IMU/外置传感、IMU 导航/SLAM、VQA 当主策略、自研 chunk 级 critic 主裁判、每帧 VQA 查询、>7B 验证器、单任务专用 critic、堆 trial/过拟合评测噪声)。
- **已知项当前状态**(一行):I-66 VVS=问题库+异步验证+二连否定+事件发射+单开关;I-67 VIM=四信号融合 d_t+ρ_eff+disturbance 事件+单开关;SRS=二项地板+重试价值+bootstrap 验收门;I-60 ETS=事件源+3;I-62 CIA=C1–C16;I-64 RSM=re-approach 接线;I-65 SPG=ρ_eff 可选输入;I-56 TVS=可选吸收 VeriVLA 双轴触发;I-63 AOM=验证-恢复结果入册(episode 内);I-49 报告=+验证-感知-统计矩阵;其余维持 R29 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-66 VVS 语义验证哨兵(P1,本轮新增)**
- **动机**:P-96(单次执行无失败检测,180 秒剩余预算浪费;人为干扰轴无恢复通道);F240(头部批次开环)、F244(180 秒/10 次/人为干扰轴)、F249–F251(SuccessVQA 证明 VQA 检测可泛化;VeriVLA/VeriSpace/Pass-Critic 证明方向热但挤在 chunk 级)。
- **差异**:相对 VeriVLA/VeriSpace(F250/F251:chunk 级候选验证,需世界模型/空间接地头),VVS 是 **episode 级状态验证**,零训练、事件驱动、只发事件不做决策;相对 Pass-Critic(F251:训练相位 critic+跨 episode 记忆),VVS 用零训练 VQA+RSM 相位先验,且 UniBot 单模型条款下跨 episode 学习受限;相对 ANCHOR 式 LLM executive(R29 已弃),VVS 不做规划、延迟受 C15 硬约束;相对 R28 RSM(任务状态机),VVS 是其「眼睛」——RSM 管状态转移,VVS 提供状态证据。
- **可行性**:原料全部官方自带(语言指令+4 相机+夹爪开度,F243);≤3B VQA 在自部署 GPU 闲时线程;holding 类有自动真值可校准;与 I-60/I-64/I-44 共享基建;单开关。
- **资源**:E95 0.3 GPU·天+E97 0.15;长期 +≤3B 共驻显存(TCE 计价);无新数据。
- **步骤**:D21 问题库/真值/延迟标定→E95 审计→E97 重试闭环→E82 裁定→默认关/双门后开→与 RSM/ETS 联调→HIL-T 压测。
- **风险**:R-VVS-1/2;R-RULE-1;退路链:仅 holding→仅事件触发→整层关断(回 R29 栈)。

**I-67 VIM 虚拟惯性观测器(P1,本轮新增)**
- **动机**:P-97(obs 目录零惯性/零基座通道,F243/F248;R29 SPG 的 ρ_t 只有运动学;人为干扰在体感上不可见);F252(力感知对 humanoid 重要但需传感);F253(IMU 族全部需外加设备,非法)。
- **差异**:相对真 IMU/外置传感(规则+obs 目录禁止),VIM 是纯软件估计器;相对 SLAM/视觉里程计(F253 弃),不做定位、只输出扰动分数;相对 R29 SPG 的 ρ_kin(运动学代理),ρ_eff 引入「世界系证据」(相机自运动)与「本体谐调证据」(关节/EE),双通道冗余;相对 VLA-HIL 类平台评测(F235 背书),VIM 是在线观测器而非离线评测。
- **可行性**:四信号全部来自官方 obs+我方动作史;纯算术 <1ms;与 I-65/I-60/I-44 共享基建;关断=逐位回 R29(差分测试);单开关。
- **资源**:E96 0.15 GPU·天;无新数据;无新模型。
- **步骤**:D22 信号标定→E96 ROC/差分→ρ_eff 公式 v1→E82 裁定→默认关/双门后开→与 SPG/ETS 联调→HIL-T。
- **风险**:R-VIM-1/2;退路链:仅帧差→仅运动学→关断。

**方法 2:SRS 统计层/TCE-2(不占计数)**
- **动机**:P-98(二项噪声地板 ±31pp/任务、±4.7pp/总榜;重试价值未定价;本地 ±1pp 门不可验证);F244(10 次/任务)、F245(teaser 不可校准,本地校准更无意义)。
- **差异**:相对 R29 TCE(成功优先双币种),TCE-2 加重试价值项、方差偏好与 bootstrap 验收门;相对「看 10 次评测调参」,SRS 明确 10 次评测无统计效力;相对排行榜对手,率先把「评测统计结构」当第一性约束。
- **可行性**:纯数学+账本;0 GPU;与 E93/E97 共享表格。
- **资源**:E97 统计部分 0 GPU·天。
- **步骤**:D23 账本→重试项→验收门切换→队列重排→4 周校准。
- **风险**:R-SRS-1;退路:TCE v1→登记工具。

### 9.3 升级/修剪(不占新项)

- **I-60 ETS**:事件源+3(`verify_fail`/`disturbance`/`task_stall`);verify_fail→RSM 重进 approach(阈值门);disturbance→SPG 回中性+VVS 确认;不重复计数。
- **I-62 CIA**:C1–C14(R29)+C15(验证器预算)/C16(估计器健全性);并入 E85 回归;不重复计数。
- **I-64 RSM**:恢复子相位与 VVS 接线(re-approach 走已验证原语);恢复结果写 AOM;不重复计数。
- **I-65 SPG**:ρ_t 输入升级为 ρ_eff(可选;VIM 关断时≡R29);不重复计数。
- **I-56 TVS**:可选吸收 VeriVLA 式双轴触发(块内变化+跨样本方差→分配 N),零训练;默认关;不重复计数。
- **I-63 AOM**:存「验证问题-答案-结局」三元组,episode 内复用;跨 episode 在线更新维持弃用;不重复计数。
- **I-49 报告**:增「验证-感知-统计矩阵+与 VeriVLA/VeriSpace/Pass-Critic 差异表+四项合成证据」节;不重复计数。
- **I-57 RCRL/I-44 R-Grid**:R-Grid 增 vim/vvs/attempts 槽位与 HIL-T 列;I-57 维持;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用**:字面 IMU/外置传感、IMU 导航/SLAM、VQA 当主策略、自研 chunk 级 critic 主裁判、每帧 VQA 查询、>7B 验证器、单任务专用 critic、堆 trial/过拟合评测噪声;**维持弃用**:字面 ROS 2、FAME 力矩反推、学习式全身平衡/MPC 主动支撑、ANCHOR LLM executive、桌面全基底导航、更大 VLA/新基座、单任务微调、步骤分过度优化、teaser 校准、LLM 规划器、四足运动控制、恒定 N、纯 sim 端到端 RL、跨 episode 在线更新、评测期 agent 式测试时优化、骨干级自监督再预训、裸 2D 数据增广、边缘模型全套重训、评测期规划器调用。

## 10. 本轮结论

**一句话押注**:R29 POS-H 全保留、R30 叠加 **VER-H 验证×估计×重试超层**;主押注**维持 I-60 ETS**,本轮最值得押注的新增点是 **I-66 VVS 语义验证哨兵(P1)**——它是三个灵感词中唯一直接把「成功率」变成可操作杠杆的:零训练 ≤3B VQA 在官方 obs 原料(语言+4 相机+夹爪开度,F243)上回答「任务状态是否还成立」,二连否定经 I-60 ETS 触发 RSM 预算内重试,把 180 秒一次性赌博变成有恢复的执行(F244/F249/F251);配套 **I-67 VIM 虚拟惯性观测器(P1)** 用四信号融合补上 obs 目录无 IMU 的硬缺口(F243/F248)给人为干扰轴毫秒级体感,**SRS/TCE-2** 把 320 次二项试验的统计地板与重试价值写进资源排序。头部解剖补刀:8 家庭无一有 episode 级失败检测/重试,Pass-Critic(2612.05317)刚在 12 月卡位 chunk 级——episode 级+重试经济学的窗口还开着,本轮 0.6 GPU·天 全部押在 E95–E97 三个可证伪回放上。
<!-- ARTIFACT:END -->
