# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL22 参赛创新研究(灵感循环 R22 · 能耗优化 / 分层规划 / 论文创新点)· session v3 · 第 22 轮

**本轮随机灵感词**:能耗优化、分层规划、论文创新点
**上一轮基础**:UB-V3-RL21(灵感词:ROS/跌倒恢复/价值对齐)。事实库 F1–F152、痛点 P-1~P-71、清单 I-1~I-46(34 项活跃、2 冻结)、假设 A1–A64、协议 E0–E62、风险登记簿全部继承;本轮只做「增量核实→词汇交叉→深化新增」,不推倒重来。

**UniBot 指认**:2026-12-10 检索确认——用户所指=**宇树科技 UniBot 世界挑战赛**(unibot.unitree.com;HF unitreerobotics/unibot-v1-challenge-dataset;GitHub unitreerobotics/unibot_submission 三源互证)。arXiv 同名 "UniBot" 仅一篇以太坊授权安全论文(2611.35851),与本任务无关,排除。

**本轮新增判断(核心)**:R21 补齐了「Episode 生命周期韧性」(服务不挂/身体不跌/决策不赌),但整个 R17–R21 栈仍缺一条**效率轴**:①决策层——高层推理与辅助模块按固定频率全量运行,认知能耗浪费(SEER 实测:98.8% 的 planner 推理重复当前子目标,74% 的子目标切换早于完成,F156);②接口层——观测请求未最小化(官方 example 默认 3 相机×4 帧堆叠 ≈1.3MB/次,F154),直接冲击 F149 可信度条款(延迟与波动是显式评分面);③长程任务——FoldTowel/ZipUp/PackBag/SpellRobot 等多阶段任务无子目标分解与完成判定,步骤分(F144 的 100 分得分点结构)无法转成可兑现的中间检查点。三个新灵感词恰好构成同一条轴的三个面:**分层规划**=结构骨架(谁在什么时候花)、**能耗优化**=目标函数(花多少划算)、**论文创新点**=封装方式(用 EFE 期望自由能 pragmatic−energetic+epistemic 一页纸统一 R17–R21,并以消融实验作为可发表证据链)。统一主题:**能量经济——把每一单位能耗花在得分点上**。

**重大更新:R21 最大风险已解除**——数据集卡披露 `action.pivot[7]=(vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height)`(F153):R21 工作假设「pivot 含躯干高度分量」升级为强事实,SMG 的 L2「降重心」档可直接驱 `pivot[6]=height`,vx/vy 通道可做底盘运动冻结;`pivot_3~5` 语义仍未知(降级为低风险项)。风险登记簿 R-SMG-1 主风险消解,只留「安全量程标定」(并入 E63)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R21 完整记录,本轮记 **R22**。

## 0. 本轮方法

1. **增量核实(R22 外部核查,检索日期 2026-12-10,来源见产物区 F153–F162)**:①榜单页/首页/runs 复核仍「Coming Soon」(F160,维持 F143),注册方式=邮件申请,无公开日程;②HF 集合 32 个任务数据集实锤(与官网 32/32000/169 吻合),逐个数据集~1k episodes/30fps/LeRobot v3.0/AV1 480×640;③**数据集卡披露 pivot/base_command/gripper/全身状态语义**(F153),解除 R21 pivot 未知风险;④submission 仓库 example_env.py 校验规则与 example_policy.py 默认观测配置全文到手(F154/F155),证明「最小 obs 配置+延迟基准」可完全本地复现;⑤文献侧定位 SEER(事件触发,F156)、MIRA(进度预测,F157)、MuscleMan(G1 热/力矩极限与 CBF 滤子,F158)、REPAIR/IROS 演示质量(jerk 度量,F161)、主动推断分层世界模型+SpikeFlowVLA(对标,F162);⑥arXiv 检索 all:"UniBot" 仅 1 条无关论文(F159)→ UniBot 公开技术报告首发空间真实存在;⑦GitHub 组织今日(2026-12-10)新建 unitreerobotics/unifolm-decoupled-wbt(G1 29-DoF 解耦全身遥操 for UnifoLM-WLA),unitree_rl_mjlab 今日仍有提交(F159)——数据采集与仿真的外部杠杆已就位。
2. **词汇交叉**:
   - **能耗优化**:保留「三账户能耗——动作(jerk/幅值/热 pacing)、通信(payload/延迟,最小 obs_delta_indices+按相机 image_resize)、认知(planner 调用/辅助头前向次数),全部计入 I-5 预算账本,由 EFE 的 energetic 项统一调度」;弃用「SpikeFlowVLA 式重训高效架构(需重训 VLA,违反零新增可训练参数红线,仅作论文对标,F162)」「硬件级功耗优化(评测无功率指标,不产生分数)」。理由:三账户都能折算进 F149 可信度条款与成功率/步骤分,且均可推理时/接口层兑现,零训练。
   - **分层规划**:保留「L4 事件触发慢规划器(frozen VLM+封闭技能库+Kalman 目标状态+目标谓词+conformal 误触发控制,SEER 式,F156)+L3 VLA 执行+里程碑检查点(步骤分的落地机制,借 MIRA 进度预测思想,F157)」;弃用「端到端分层重训(Gaia-VLA/RoVLA 类,违反红线)」「行为树硬编码 32 任务(泛化场景下脆弱,与 HIT/VAST 冲突)」。理由:SEER 证明固定频率重规划 98.8% 冗余,事件触发训练无关、与 R21 FRR/PVA 天然共用触发信号。
   - **论文创新点**:保留「以 EFE(期望自由能)统一封装 + UniBot-V1 错误 taxonomy 技术报告(I-49);citable claims=命题 50–53,证据=E66–E68 消融」;弃用「为发论文加不影响分数的模块(一切以榜单为先)」「RLHF/偏好微调(违反红线)」。理由:arXiv 零 UniBot 先例(F159),报告是工程系统转成可辩护贡献的唯一途径,且不占真机预算。
   - **三词共振**:分层规划回答「谁在什么时候花」,能耗优化回答「花多少划算」,论文创新点回答「为什么这样花是对的(EFE 一页纸+消融表)」;三者共用 R21 的触发信号池(FRR/HIT/低置信/位姿突变)与 I-5 预算账本。
3. **深化**:新增 **I-47 HP-RP(P1,本轮主押注)**、**I-48 ECS(P0)**、**I-49 TR-UB(P2)**;**I-46 PVA 升级为 EFE 决策核**(+energetic/−epistemic 项,不计新项);I-45 接口升级(pivot height/vx/vy 通道解禁)、I-44/I-5 遥测扩展(三账户)、I-43 VAST 获 epistemic 用途(锚点信息增益)、I-40 TVS/I-35 HIT 提供事件信号;活跃 34→**37 项**(P0 11,P1 24,P2 2;冻结 2 维持)。
4. **修剪**:维持冻结 I-22/I-27;重训类灵感(SpikeFlowVLA/Gaia-VLA/RoVLA/REPAIR)全部降级为「论文对标/预算开闸后的备选训练策略」,不占本轮实现位;无既有项废弃。

## 1. 新增痛点(P-72~P-74,接 R21 的 P-1~P-71)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-72 认知与通信能耗无度量、无调度** | 官方 example 默认请求 3 相机×4 帧堆叠 ≈1.3MB/次载荷(F154);SEER 分析 98.8% planner 推理冗余、5–11x 可省(F156);F149 把延迟及其波动列为可信度评分面 | 三账户能耗各自浪费但无人记账:planner 固定频率唤醒→延迟离群风险;obs 未最小化→payload 与视觉编码输入 4 倍冗余;辅助头每步全扫→挤占 I-5 预算。没有能量账本,「哪里慢/哪里不稳」无法归因 |
| **P-73 长程任务无显式分层,步骤分无从兑现** | 32 任务含 FoldTowel/ZipUp/PackBag/SpellRobot 等长程多阶段任务(F146);任务卡带「得分点(满分 100)Scoring Steps」结构(F144);MIRA 证明进度预测对长程任务关键(F157) | 无子目标分解→无法把得分点结构转成中间检查点;无完成判定→局部失败无恢复点(与 P-70/FRR 天然耦合);二元成败丢光已得步骤分,头部成功率<30%(工作假设)时步骤分差距被进一步放大 |
| **P-74 动作粗放带来物理能耗代价** | VLA chunk 直接执行,无 jerk/幅值/热 pacing 整形;MuscleMan 证明 G1 类平台持续负载会因关节热极限中途关机(F158);Dex1 夹爪开度 5.5–0 无力度剖面对比(F153);IROS'24 用 jerk/manipulability 刻画演示质量(F161) | 大幅值/高频抖动→打翻、失衡、热疲劳三类失败;热 fatigue 在 UniBot 这种连续评测中直接判死 episode;动作统计规律同时进 F149 可信度面板——粗放动作是三重损失 |

## 2. 灵感词交叉分析(保留/弃用与理由)

- **能耗优化**:保留「三账户能耗账本+I-5 预算统一调度+EFE energetic 项」;弃用「重训高效 VLA 架构」「硬件级省电」。理由:F154/F149 把 payload 与延迟变成显式评审面,纯接口+推理时工程可零风险兑现;SpikeFlowVLA 的 −95% 算术能耗(F162)是论文对标而非本赛道手段。
- **分层规划**:保留「事件触发 L4 规划+Kalman 谓词+里程碑检查点+技能库封闭词表」;弃用「端到端分层重训」「行为树硬编码」。理由:F156 的 98.8%/74%/5–11x 三件套数据直接证明事件触发的价值,训练无关且与 R-Grid/SMG/FRR 共用触发信号池。
- **论文创新点**:保留「EFE 统一封装+错误 taxonomy 报告+citable claims(命题 50–53)+消融证据(E66–E68)」;弃用「无分数贡献的论文模块」。理由:F159 证明首发空间;报告与实现共用同一套实验,边际成本仅为写作。
- **三词共振**:I-47 决定「何时花」(事件),I-48 决定「花多少」(三账户),I-46+ 决定「花得值不值」(EFE),I-49 记录「为什么对」(命题+消融);四者构成「能量经济」闭环,与 R21 韧性栈正交叠加。

## 3. 新增假设(A65–A67,接 R21 的 A1–A64)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A65** | 事件触发分层规划:planner 调用量降 ≥5x(相对每 k 步固定频率基线),长程子任务成功率不降(Δ≤1pt)、步骤分 +≥5%,子目标边界检测延迟 ≤2 个规划间隔,误触发率 ≤ conformal 控标 | 高(SEER 在三基准三规划器六策略上复现 5–11x,F156; Kalman+谓词为成熟技术) | E66 | 退化为 fixed-interval+cooldown(仍保留里程碑检查点);最终退路:关闭 L4,纯 VLA+安全层 |
| **A66** | EFE 决策核相对 PVA:灾难率不升、步骤分 +≥10%、平均认知+通信能耗不增;epistemic 项使 FRR 后重定位次数中位下降 | 中(三项权重失调是主风险;λ_e=β_ig=0 时严格退回 PVA,保证下界) | E67 | 关闭 energetic/epistemic 项退回 PVA(E65 已门控);最终退路:贪心+安全层 |
| **A67** | ECS 能耗调度:动作 jerk ↓≥30%、payload ↓≥5x(相对 example 默认配置)、端到端延迟 p99 ↓≥20%;32 任务离线回放成功率不降(Δ≤0.5pt);F149 面板(延迟 CV/动作离群)改善 | 高(接口+整形均为确定性工程,F153–F155; 主风险是最小 obs 配置丢信息与整形滞后) | E68 | 关掉 min-jerk 整形只留最小 obs 配置;obs 配置按任务门控(精准段提帧);最终退路:回 example 默认配置 |

> 继承:A1–A64 按 R21 闸门继续;R22 只叠加 A65–A67。

## 4. 下轮计划(E66–E68 全部可本地/离线执行,不占真机)

1. **E66 事件触发分层联调(0.8 GPU·天)**:Kalman 目标状态跟踪+目标谓词表+conformal 阈值;用 32 任务数据集离线回放,对比 fixed-interval vs event-triggered(planner 调用数、边界检测延迟、伪成功率、误触发率、死循环检测);L4 规划器=frozen VLM+封闭技能库,输出里程碑序列(内部构造,待手册核读)。
2. **E67 EFE 决策回放(0.5 GPU·天)**:在 E65 回放数据上加 energetic/epistemic 项;λ_e/β_ig 网格敏感性;ECE<0.05;与 PVA-only 的步骤分/灾难率对比。
3. **E68 能耗基准与整形(0.6 GPU·天)**:run_server/run_client 本地矩阵(obs_delta_indices 配置×image_resize×action_chunk_size)测 payload/延迟;min-jerk 整形回放 vs 原始 chunk(jerk↓、ADE/FDE 不劣化);动作离群检测(F149)基线。
4. **规则/数据**:monitor leaderboard/runs(F143/F160 维持);Feishu 手册人工核读(跌倒判死?得分点明细?重试语义?里程碑数?);语言模板/里程碑为内部构造,核读后回填。
5. **资源**:E66–E68 合计约 **1.9 GPU·天**,与 E63–E65(1.8 GPU·天)分周排队;所有实验不依赖真机与官方评测时段。

## 5. 本轮最大风险

**一句话**:①事件谓词检测误触发(检测/Kalman 噪声)会把「节能」反转为「不规则交互模式」——直接撞 F149 可信度条款;②EFE 三项权重失调使决策层同时丢掉鲁棒性与分数(虽 λ_e=β_ig=0 可退回 PVA,但调参期可能污染真机评测);③min-jerk 整形在 PRECISE 段滞后于快速修正,与 R17 VSD/DQC 抢时间窗。**可观测前兆**:E66 中 planner 潮汐(连续 replan)/谓词抖动;E67 中 λ_e 增大时步骤分掉 >5%;E68 中精准段 ADE 劣化 >10% 或最小 obs 配置回放成功率降 >0.5pt。退路:ET-RP 退 fixed-interval+cooldown;ECS 只留最小 obs 配置;EFE 关两项回 PVA;最终共同退路=R21 韧性栈+R17–R20 原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F152 继承 R1–R21;本轮新增 **F153–F162(检索日期 2026-12-10,均为可复现一手来源)**:
  - F153 HF 数据集卡(huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel):`action.pivot[7]=vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height`;`base_command[4]=vx,vy,angle_z,height`;`lower_body[15]`=双腿(hip×3,knee,ankle×2)+腰(yaw,roll,pitch);`left_arm[7]`=shoulder×3(pitch,roll,yaw),elbow,wrist×3(yaw,roll,pitch);Dex1 夹爪开度 5.5→0(开→闭);30fps;LeRobot Codebase v3.0;四相机 AV1 480×640×3;FoldTowel 单任务 814,363 帧/28.8GB。**→ pivot 含 height 通道(第 7 维)与底盘运动指令(vx,vy,angle_z):R21 SMG「降重心」档从工作假设升级为强事实;pivot_3~5 语义仍未知。**
  - F154 submission 仓库 example_policy.py:默认 obs_delta_indices 请求 3 相机×4 帧堆叠(cam_left_high 240×320,wrist 双相机 128×128),按原生 480×640/字节折算≈**1.3MB/次** get_action 载荷(3×4×(240·320·3+128·128·3×2)+状态量, msgpack 前);同时 12 帧图像进入视觉编码。来源 raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py。
  - F155 submission 仓库 example_env.py:obs_delta_indices 校验=键须∈OBSERVATION_SPEC、偏移 ≤0 严格增、`observation.language` 恰为 `[0]`、末位非 0 仅告警;image_resize 键须同时∈obs_delta_indices;action 形状须恰为 `(action_chunk_size, per-frame dim)`、dtype float32、未声明键拒绝、`meta.token` 每步 hmac 校验;stub 观测=zeros(仅接口冒烟,不能模拟策略精度)。来源同仓库 example/example_env.py。
  - F156 SEER(arXiv 2612.09158,2026-12-05):训练无关的状态估计事件触发重规划;对冻结 planner/VLA 的实测分析:**98.8% planner 推理重复当前子目标、74% 子目标切换早于完成**;机制=Kalman 目标状态+谓词变化/预测偏差触发+运行时安全滤子+conformal 安全裕度;三基准上 planner 调用降 **5–11x**。来源 arxiv.org/abs/2612.09158。
  - F157 MIRA(arXiv 2612.08595,2026-12-05):混合主动分层框架,System1 联合预测动作与子目标进度、System2 三模式(计划/执行/总结)维护里程碑级计划;RoboCasa365 45.5% vs 已发布 π0.5 基线 16.9%。来源 arxiv.org/abs/2612.08595。
  - F158 MuscleMan(arXiv 2612.10181,2026-12-07):Unitree G1+Dex3 全身 loco-manipulation;关节力矩与**电机热极限**双约束(持续负载热关机先例);per-step 控制障碍滤子+期望热代价 Lagrangian 界;20.4kg  Barbell 等远超额定负载。来源 arxiv.org/abs/2612.10181。
  - F159 arXiv API `all:"UniBot"` 全库仅 1 条且是以太坊授权安全论文(2611.35851)→**无 UniBot 赛题公开技术论文,报告/taxonomy 具首发空间**;GitHub 组织 2026-12-10 新建 unitreerobotics/unifolm-decoupled-wbt(Apache-2.0,G1 29-DoF 解耦全身遥操 for UnifoLM-WLA),unitree_rl_mjlab 当日仍有提交。来源 export.arxiv.org/api/query;api.github.com/orgs/unitreerobotics/repos。
  - F160 官网三页复核(2026-12-10):challenges/leaderboard/runs 榜单均「Coming Soon」;注册=邮件申请(右上角注册说明);无公开日程/截止;首页定位「Embodied AI · Manipulation · 2026」;计分=**成功率与步骤分,实时反映排行榜**。来源 unibot.unitree.com{,/challenges,/leaderboard}.html。
  - F161 REPAIR(arXiv 2611.02777):RL 专家蒸馏进单一 flow-matching VLA、部署期移除辅助控制器,末端 jerk 低于专家辅助执行——jerk 可作动作能耗的量化指标;IROS'24《Beyond Success》(arXiv 2611.35578):用 manipulability/关节 jerk 特征度量单条演示质量——演示加权先例。
  - F162 理论/架构对标:深度主动推断+时间分层世界模型+VQ 抽象动作(RA-L,arXiv 2512.01924,真机操作任务、抽象动作压缩降选择成本);GenAIF(arXiv 2610.05692:diffusion 控制最强/CVAE 预测最快);SpikeFlowVLA(arXiv 2612.00997:二值 spiking flow matching,算术能耗 −95.15% vs dense,LIBERO 97.2%——**需重训,本栈仅对标**)。
- **内部事实**:F77–F80 内部探针;E66–E68 的回放评分器、里程碑表、语言模板均为**内部构造**(手册未核读),引用时标注「内部」。
- **工作假设更新**:①「pivot[7] 含高度分量」→F153 升级为**强事实**(仅 pivot_3~5 未知);②「跌倒直接判死」「得分点明细/里程碑数量」仍待 Feishu 手册人工核读(F145 维持);③「榜首成功率<30%」维持工作假设(榜单空窗 F160,无法核验);④仿真侧 MuJoCo 资产继承 R1–R16(标注「内部」)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R21;本轮记 **R22**。
- **计数**:R21 活跃 34(P0 10,P1 23,P2 1);本轮新增 **I-47 HP-RP(P1)、I-48 ECS(P0)、I-49 TR-UB(P2)**;I-46 升级 EFE 决策核;接口升级 I-45/I-44/I-5/I-43/I-40/I-35;活跃 **37 项**(P0 11,P1 24,P2 2);冻结 2 项(I-22/I-27)维持。
- **主线演进**:R17「最难的 5 厘米」(VSD/DQC/CSR)→R18 CBF-QP→R19 MPC-DOCA→R20 VAST→R21 R3 韧性栈→R22 **E³-H 能量经济分层**(事件触发规划+三账户能耗+EFE 决策+技术报告)。六层正交叠加。

## 1. 算法名称

**E³-H:Energy-Economical Event-Triggered Hierarchy(能量经济的事件驱动分层架构)**
- **I-47 HP-RP(分层规划,P1)**:L4 事件触发慢规划器(frozen VLM+封闭技能库+Kalman 目标状态+目标谓词+conformal 误触发控制)+里程碑检查点(步骤分的落地机制)。
- **I-48 ECS(能耗优化,P0)**:三账户能耗(动作/通信/认知)的度量与调度——最小 obs 配置、min-jerk chunk 整形、辅助头与 planner 门控。
- **I-46+ EFE 决策核(PVA 升级)**:E[G]=pragmatic(剩余得分点期望)−R_cat·P_cat(词典序∞)−λ_e·Ĉ(能耗)+β_ig·IG(锚点信息增益)。
- **I-49 TR-UB(论文创新点,P2)**:EFE 统一方法论 + UniBot-V1 错误 taxonomy 技术报告与代码发布。

## 2. 核心思想(八句)

1. **分层=骨架(谁在何时花)**:L0 服务层(继承 I-44 R-Grid)→L1 反应 guards(GCS/SMG/FRR/CBF)→L2 安全运动(MPC-DOCA+h_stab+能耗代价)→L3 执行(VLA 开环+R17 精修+ECS 整形)→L4 规划(HP-RP)。层间同步**用事件不用固定频率**:F156 实测固定频率规划 98.8% 冗余、事件触发省 5–11x。
2. **事件定义(四源合一)**:子目标谓词变化(达成/失败)、Kalman 预测残差越界(conformal 阈值)、外部扰动标志(HIT/R20)、FRR 位姿突变(继承 R21);任一触发→L4 重规划+EFE 重决策,cooldown 防潮汐。
3. **能耗三账户(花多少)**:动作(jerk/幅值/热 pacing,F158)、通信(payload/延迟,F154)、认知(planner 调用/辅助头前向)。每控制步计入 I-5 预算账本,超预算热降级。
4. **EFE=值不值(I-46+ 决策核)**:pragmatic 项兑现步骤分(剩余得分点/里程碑),energetic 项付三账户账单,epistemic 项量化「看一眼锚点值多少」(VAST 后验熵降);三项与三个灵感词一一对应。
5. **里程碑=步骤分的落地机制**:L4 把任务指令分解为里程碑序列(内部构造,待手册核读),达成即固化步骤分并写入检查点——与 R21 FRR 的「最近安全位姿续跑点」共用同一数据结构,局部失败不再清零。
6. **最小通信(F154 的直接兑现)**:obs_delta_indices 只声明模型真正需要的键与帧数(单帧优先),image_resize 按相机定标;训练时就按此配置采样,接口与模型自洽;example_env(F155)验证此配置受全部硬校验保护。
7. **动作整形只在受益段**:min-jerk chunk 边界融合+幅值钳制仅 TRANSPORT/自由空间段;PRECISE 段保持 R17 VSD/DQC 精修;SMG L2 现可直接驱 `pivot[6]=height` 降重心(F153 解禁),`pivot[0:3]=vx,vy,angle_z` 可冻结底盘漂移。
8. **论文封装(I-49)**:citable claims=命题 50–53,证据=E66–E68 消融表;arXiv 零 UniBot 先例(F159),「32 任务×5 场景错误 taxonomy+EFE 方法论报告」是首个可占位点,写作不占真机预算。

## 3. 形式化定义

### 定义 4(三账户能耗,I-48)

| 账户 | 度量 | 分数通道 | 调度对象 |
|---|---|---|---|
| `C_act` | α₁·J_chunk(三阶差分能量)+α₂·A_max(chunk 幅值)+α₃·τ_high(高力矩持续步数,F158 热预算) | 成功率/稳定性(打翻、失衡、热关机);F149 动作离群 | 动作整形、SMG 档位、热 pacing |
| `C_com` | payload_bytes+latency_p99 | F149 可信度(延迟及波动);I-5 预算 | obs 最小配置、image_resize、chunk 长度 |
| `C_cog` | N_planner(VLM 调用)+N_head(辅助头前向) | 延迟 p99;不规则交互模式风险 | 事件门控(定义 5)、PVA/EFE 触发条件 |

**账本不变式**:每控制步 `ledger.append((C_act,C_com,C_cog,r_step))`;滚动窗口超 I-5 预算→告警+热降级(关辅助头→关 planner→保守动作)。

### 定义 5(事件触发重规划,I-47)

| 符号 | 含义 | 备注 |
|---|---|---|
| `x̂_t,Σ_t` | Kalman 目标状态后验 | 4 视图观测更新;增量式 |
| `g_τ(x̂)∈{IDLE,RUN,DONE,FAIL}` | 子目标 τ 的状态度量谓词 | 来自技能库的封闭谓词表 |
| `r_t` | 预测残差(观测 vs 预测) | 过滤噪声 |
| `κ_conf(δ)` | conformal 越界阈值 | 误触发率 ≤δ |
| `e_t` | 事件标志 | 见下 |

**事件函数**:`e_t = 1[∃τ: g_τ(x̂_t) 改变] ∨ 1[‖r_t‖_Σ > κ_conf(δ)] ∨ 1[Perturb_flag(HIT)] ∨ 1[FRR_trigger]`。
**触发后动作**:若 `e_t=1 ∧ t−t_last ≥ cooldown` → L4 重规划(产出新里程碑序列)+EFE 重决策;否则沿用当前计划。
**无语义保障**(命题 50):谓词变化的必要条件是后验更新越界;conformal 校准给出误触发率上界 δ;cooldown 给出频率上界 `1/cooldown`。

### 定义 6(EFE 分层决策,I-46+ 在 PVA 上扩展)

| 项 | 公式 | 估计来源 | 对应灵感词 |
|---|---|---|---|
| pragmatic | `Σ_j P̂(k_j)·w_j`(剩余得分点/里程碑期望) | E65 校准 logistics 头 | (R21 继承) |
| risk | `P̂_cat·R_cat,R_cat=词典序∞` | 同一分类头多标签 | (R21 继承) |
| energetic | `λ_e·Σ_accounts Ĉ` | 可**预测**:chunk 长度/payload/planner 计划 | **能耗优化** |
| epistemic | `β_ig·Σ_m IG(â_m)`,IG=锚点后验熵降 | VAST 锚点匹配分/KF 后验 | (R20 资产的新用途) |

**决策规则**:`a* = argmax_{a∈A_safe} E[G](a)`,其中 `E[G]=pragmatic−risk−energetic+epistemic`,`A_safe`=DOCA/CBF/GCS/SMG 可行集(词典序优先于 E[G])。
**退化相容性**:λ_e=β_ig=0 ⇒ 严格退回 R21 PVA(下界保持,命题 51)。

### 层级总表(E³-H 运行时剖面)

| 层 | 模块 | 频率 | 预算来源 |
|---|---|---|---|
| L0 | R-Grid(I-44) 服务/三账户遥测 | 常驻带外 | — |
| L1 | GCS(I-31)/SMG+FRR(I-45)/CBF(I-41) | 每步/事件 | I-5 |
| L2 | MPC-DOCA(I-42)+h_stab+能耗代价列 | 每步 | I-5 |
| L3 | VLA(R17)+VSD/DQC+ECS 整形(I-48) | 每步 | I-5 |
| L4 | HP-RP(I-47)+EFE(I-46+) | **仅事件** | I-5(事件批) |

## 4. 算法步骤

### 部署阶段(一次性)

```
D1. obs 最小配置定标:逐任务在 HF 数据集回放上做「配置×成功率」矩阵(见 E68),
   取满足「单帧优先、成功率回归 ≤0.5pt」的最小 obs_delta_indices/image_resize;按此配置训练/采样。
D2. planner 资产:32 任务封闭技能库+谓词表+里程碑表(内部构造,待手册核读);
   Kalman 增益与 κ_conf 在回放上校准(误触发率 ≤δ)。
D3. 三账户遥测线程:payload/延迟/planner 调用逐条入 I-5 账本;金丝雀发布(继承 R-Grid)。
D4. 失败演练:断 planner(外部 VLM 不可达)→退 fixed-interval;最小 obs 配置失效→按任务提帧。
```

### 在线阶段(每控制步,chunk 预算内)

```
def e3h_step(obs, srv):
    # ---- L4:事件触发分层(认知节能)----
    xhat, Sigma = kalman_update(obs)                    # 目标状态后验
    ev = event_flag(xhat, Sigma, obs, frr_state, hit_state)  # 定义 5
    plan, milestones = planner(ev)                       # e_t=1 才真跑;否则复用
    K_remaining = milestones_to_scoring_points(plan, done_set)  # 步骤分账

    # ---- L3:VLA + ECS 动作整形(动作/通信节能)----
    chunk = vla.get_action(obs)                          # frozen 策略逐位不变
    if phase in (TRANSPORT, FREE):
        chunk = min_jerk_blend(prev_chunk, chunk, w_blend)   # 边界融合,C_act↓
        chunk = clamp_amp(chunk, A_max)                       # 与 SMG L1 同一钳
    # PRECISE 段:不整形,交 R17 VSD/DQC

    # ---- L2/L1:安全与稳定(继承,最高优先级)----
    h = stab_margin(obs.lower_body, obs.ee_poses)        # 定义 3(R21)
    if h < THETA3: return frr_resync(obs, srv, ledger)   # L3 急停+重同步
    if h < THETA1: chunk = clamp(chunk, 0.6)             # L1 钳速
    if h < THETA2: pivot_bias = crouch(chunk, dz)         # L2:pivot[6]=height(F153 解禁)
    v_out = mpc_doca_step_global(chunk, O_t_g, v_init, phase, cost_e=C_act_hat)
    v_out = cbf_qp_guard(v_out, obs, h_stab=h)
    if gcs.signature(obs) == CONTACT: v_out = 0.0

    # ---- L4b:EFE 决策点(仅事件/低置信/不稳/存疑时)----
    if at_decision_point(ev, vla.confidence, obs):
        p_ok, p_cat, IG = probe_heads(obs, xhat, anchors)  # 校准头+锚点信息增益
        if p_cat > EPS_CAT: a = safe_retreat(obs)          # 词典序:安全不可交换
        else:
            C_hat = predict_energy(chunk, payload, planner_plan)  # energetic 可预测
            a = argmax_E[pragmatic(K_remaining) - lambda_e*C_hat + beta_ig*IG]
            # retry(重抓) / hold(先放稳) / partial(完成可得里程碑) / look(移动看锚点,IG↑)

    # ---- 账本 ----
    ledger.append((C_act(chunk), C_com(obs,payload), C_cog(planner_ran, heads_ran), r_step))
    return v_out
```

**与既有六层的叠加次序**:
```
事件(定义5) → L4 规划+EFE 决策(R22) → VLA 开环(R17) → VSD 精修(R17) → min-jerk 整形(I-48)
→ MPC-DOCA(R19) → CBF-QP+h_stab(R18+R21) → GCS 接触兜底(R17) → SMG 三档(R21) → I-5 预算热降级(I-48 记账) → R-Grid 常驻(R21)
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| Kalman 目标状态更新 | O(m²),m=目标数(≤10) | 增量式;较 plan-check 每步全扫便宜一个量级 |
| 事件谓词检查 | O(m·τ) | 查表+阈值,τ=活动子目标数(≤4) |
| L4 planner(仅事件) | VLM 前向 ~0.2–1s | 事件触发+cooldown ⇒ 均摊每步 ≈ms;F156 报 5–11x 省 |
| min-jerk 融合 | O(T_a·d) | 一阶低通+边界核,T_a=chunk 长度 |
| EFE 分类头 | O(1) 前向,<2ms | 继承 E65;epistemic 项复用锚点匹配分,零新增前向 |
| 三账户账本 | 带外线程 | 不占控制步预算 |
| 参数/显存 | 零新增可训练参数 | VLM/Kalman/分类头均为冻结组件;策略逐位不变 |

**实时性证书**:稳态路径新增 <2ms(事件检查+整形);planner 为事件批处理进 I-5 预算;F154 的最小 obs 配置使视觉编码输入 4→1 帧,延迟下降为主项。

## 6. 正确性论证(命题+论证+实测门)

- **命题 50(事件触发的认知节能与无语义保障)**:planner 调用数 ≤ 每 k 步固定频率基线的 1/k 量级(F156 实测 5–11x);子目标边界检测延迟 ≤2 个规划间隔;误触发(假谓词变化)率 ≤ conformal 控标 δ。证明:谓词变化必要条件是后验更新越界(由 g_τ 的定义);conformal 校准使 P(越界|无变化)≤δ;cooldown c 给出频率上界 1/c;检测延迟上界=残差累积时间,受 Kalman 增益与事件量级约束。实测门 E66。
- **命题 51(EFE 不劣于 PVA 且能耗不增)**:λ_e,β_ig≥0 时,若 P̂ 校准(ECE<0.05),E[G] 最优决策的期望步骤分 ≥ PVA 决策(同可行动作集);且 λ_e·C 为真实成本时代理偏差随 λ_e 增大而减小。证明:λ_e=β_ig=0 时两决策恒等;energetic 项是代价的正确方向梯度——决策在 argmax 下若偏离,则存在更省钱且同效用动作被 EFE 优先,期望效用损失 ≤ 权重错配偏差,网格敏感性给出「不劣区域」(实测门)。实测门 E67。
- **命题 52(min-jerk 整形不劣化精度)**:TRANSPORT 段融合后 jerk ↓≥30%,与 VLA 原 chunk 的最大逐维偏差 ≤ ε_blend,相对数据集专家轨迹的 ADE/FDE 不劣化(>ε 的分量被 SMG L1 钳制回安全集)。证明:融合核在边界处权重连续、凸组合保持方向;幅值钳制保证越界分量有界;PRECISE 段不整形(相位门)。实测门 E68。
- **命题 53(最小通信配置的延迟收益)**:payload 缩减 ≥5x(相对 F154 的 example 默认配置)⇒ 端到端延迟 p99 ↓≥20%、延迟 CV 下降;example_env/run_client 全校验通过(F155 为确定性规则)。证明:msgpack 载荷与图像帧数线性相关(3 相机 4 帧→1 帧);编码输入同比例下降;校验规则有限可枚举,配置在训练期即固定故无分布漂移。实测门 E68。

## 7. 实验设计(E66–E68,全部本地/离线,不占真机)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E66 | **事件触发分层联调(I-47)**:Kalman+谓词+conformal 实现;32 任务 HF 回放;fixed-interval(k∈{4,8,16})vs event-triggered;里程碑表/语言模板=内部构造 | planner 调用数降 **≥5x**;边界检测延迟 ≤2 规划间隔;误触发率 ≤δ(目标 0.05);伪成功率不降(Δ≤1pt);无死循环(>50 步无事件告警) |
| E67 | **EFE 决策回放(I-46+)**:E65 回放数据+energetic/epistemic 项;λ_e/β_ig 网格×灾难率/步骤分/延迟;与 PVA-only 对比 | 灾难率 ≤PVA 水平;步骤分 **+≥10%**;ECE<0.05;存在「不劣区域」;能耗指标不增 |
| E68 | **能耗基准与动作整形(I-48)**:run_server/run_client 配置矩阵(obs_delta_indices×image_resize×chunk_size)测 payload/延迟 p99/CV;数据集回放 min-jerk vs 原始;jerk↓、ADE/FDE、动作离群检测(F149 基线) | payload **↓≥5x**;延迟 p99 ↓≥20%;jerk ↓≥30%;精准段 ADE 劣化 ≤10%;回放成功率 Δ≤0.5pt |

> 与 E63–E65(R21,1.8 GPU·天)分周排队;E66–E68 合计 **1.9 GPU·天**,均不依赖官方评测时段与真机。

## 8. 风险登记簿 v22(增量,继承 R21)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-ET-1 谓词误触发/潮汐** | 假事件→planner 频繁唤醒→延迟离群,撞 F149 可信度条款 | conformal 阈值(δ=0.05)+cooldown+迟滞(连续 2 帧确认);E66 潮汐检测;退路 fixed-interval+cooldown;最终关闭 L4 |
| **R-HP-1 规划器幻觉子目标** | 里程碑偏离评分点结构 | 封闭技能库+封闭谓词表(词表外输出拒绝);TVS/VAST 任务特征校验;里程碑=内部构造,手册核读后回填 |
| **R-EFE-1 三项权重失调** | 同时丢鲁棒性与分数 | λ_e=β_ig=0 严格退回 PVA;E67 网格给不劣区域;词典序安全兜底;调参期只回放不上真机 |
| **R-ECS-1 整形滞后精准段** | PRECISE 段精度被平滑吃掉 | 相位门(仅 TRANSPORT/FREE 整形);SMG L1 钳制保护;E68 精准段 ADE 门 |
| **R-ECS-2 最小 obs 配置丢信息** | 回放/真机成功率回归 | D1 配置矩阵逐任务定标;按任务门控(精准段提帧);最坏退回 example 默认配置 |
| **R-REPORT-1 榜单空窗+规则未核读** | 里程碑/语言模板与官方得分点不符 | 手册人工核读为下轮首任务;taxonomy 标注「内部构造」;leaderboard 发布后回填 |
| **R-ROS-1/R-SMG-1(降级)/R-FRR-1/R-PVA-1/R-MPC-*/R-VAST-*(R21 继承)** | 继承不变 | 继承不变;R-SMG-1 主风险因 F153 降级为「量程标定」,并入 E63 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-43**:R1–R20 明细继承(活跃数 31);**I-44 R-Grid、I-45 SMG+FRR、I-46(PVA→EFE 决策核)**:R21 新增;I-47/I-48/I-49 本轮新增。
- **计数**:活跃 **37**(P0 11 / P1 24 / P2 2);冻结 **2**(I-22/I-27);无废弃;I-46 为升级项不重复计数。
- **已知项当前状态**(一行):I-5 预算账本→已扩展为三账户能耗账本;I-28 PSV/I-31 GCS/I-35 HIT/I-40 TVS→不变,HIT 新增事件信号出口;I-41 CBF-QP→不变(+h_stab 列);I-42 MPC-DOCA→不变(+能耗代价列接口);I-43 VAST→新增 epistemic 度量用途(锚点信息增益);I-44 R-Grid→新增三账户遥测;I-45 SMG+FRR→pivot height/vx/vy 通道解禁(F153);I-46→EFE 决策核;I-47/I-48/I-49→本轮新项(明细见 9.2)。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-47 HP-RP 事件触发分层规划(P1,本轮主押注)**
- 动机:P-73(长程任务步骤分无从兑现)+P-72(固定频率认知浪费)。
- 差异:相对 SEER(F156,仿真基准+ planner/VLA 混合),本项首次把「事件触发分层」落到 **G1 真机+远程 msgpack API+pivot/height  actuation+可信度条款(F149)** 约束下,且里程碑结构对齐「得分点满分 100」评分(F144);相对 MIRA(F157)不重训、只用冻结 VLM,兼容零新增可训练参数红线。
- 可行性:Kalman+谓词+conformal 均为成熟组件;VLM 冻结调用可本地;SEER 5–11x 收益有三基准复现。
- 资源:数据=32 任务 HF 回放+里程碑表(内部构造);算力=0.8 GPU·天(E66)+VLM 推理(事件级);接口=仅用既有 obs 键,无新键。
- 步骤:D1 技能库/谓词表→D2 Kalman/conformal 校准→E66 回放矩阵→事件阈值冻结→真机前联调(与 E63 合并)。
- 风险:R-ET-1/R-HP-1;退路 fixed-interval+cooldown→关闭 L4(成熟度:组件级成熟,集成未验证)。

**I-48 ECS 能耗调度(P0)**
- 动机:P-72(通信/推理能耗无账本)+P-74(动作粗放)+F149 可信度条款+F154 的 1.3MB 默认载荷。
- 差异:相对「延迟优化即砍模型」类工程实践,本项把动作/通信/认知三账户统一进 I-5 账本并挂接 EFE energetic 项——**节能从运维指标升格为决策变量**;min-jerk 整形借鉴 REPAIR/IROS'24 的 jerk 度量(F161)但只作推理时形状变换,不重训。
- 可行性:obs 配置受 example_env 硬校验(F155),完全本地可测;整形为确定性算子。
- 资源:数据=HF 回放(配置矩阵);算力=0.6 GPU·天(E68);接口=metadata 层(obs_delta_indices/image_resize/action_chunk_size)即可兑现。
- 步骤:D1 配置矩阵定标→min-jerk 算子(相位门)→E68 三判据(payload/延迟/jerk)→冻结配置进 R-Grid 金丝雀。
- 风险:R-ECS-1/R-ECS-2;退路=只留最小 obs 配置→回 example 默认配置(成熟度:工程级成熟)。

**I-46+ EFE 决策核(PVA 升级,不计新项)**
- 动机:P-71(R21)+三灵感词共振:需要「值不值」的统一判据。
- 差异:相对 PVA(仅 pragmatic+risk),增加 energetic(可预测)与 epistemic(锚点信息增益)两项;相对主动推断文献(F162 的 deep AIF 世界模型重训),本项零训练、分量用校准头与锚点匹配分估计——把自由能原理降维成推理时决策规则。
- 可行性:P̂ 头继承 E65;energetic 项由 payload/planner 计划解析可得;epistemic 项复用 VAST 锚点分。
- 资源:数据=E65 回放;算力=0.5 GPU·天(E67);接口=无。
- 步骤:E67 权重网格→λ_e/β_ig 冻结→决策点接入 E3H 主循环。
- 风险:R-EFE-1;退路 λ_e=β_ig=0→PVA→贪心(成熟度:中,权重敏感性未知)。

**I-49 TR-UB 技术报告与错误 taxonomy(P2)**
- 动机:「论文创新点」灵感词的落地;F159 首发空间。
- 差异:不同于赛后系统描述型报告,本报告以 **EFE 方法论为主线+32×5 错误 taxonomy+三账户能耗实证**组织,命题 50–53 与 E66–E68 消融为可复现证据链。
- 可行性:证据全部来自既有实验(E63–E68+真机评测记录),零额外算力。
- 资源:数据=回放/真机日志;算力=0;接口=GitHub 开源(模板已存在)。
- 步骤:taxonomy 编码规范→评测日志结构化(每 episode 记录层级/事件/能耗)→报告撰写→与 submission 仓库解耦发布。
- 风险:R-REPORT-1(榜单空窗/规则未核读→结论时效性);退路:标注「内部构造+待核读」,发布降级为预印本。

**I-45/I-44/I-5/I-43/I-40/I-35 接口升级(本轮)**
- 动机:F153(pivot 语义解禁)+三账户账本落地。
- 差异:非新模块,只做「接线」:SMG L2 用 pivot[6],L1 增加 pivot[0:3] 底盘冻结通道;R-Grid/I-5 账本扩展三账户;VAST 新增 epistemic 用途;HIT 新增事件标志出口;TVS 与里程碑对齐。
- 可行性:全部为既有模块的字段/信号扩展,不改结构。
- 资源:算力=0(随 E63/E66 联调);接口=无新键。
- 步骤:随 E66/E68 一并接线;单端口金丝雀验证。
- 风险:继承 R-ET-1/R-ECS-2;退路=逐字段关断。

## 10. 本轮结论

**一句话押注**:R17–R21 五层全保留,本轮主押注 **I-47 HP-RP——事件触发分层规划**:用 Kalman 谓词+conformal 控制把「认知能耗」降 5–11x(SEER 实测,F156),同时把 32 任务的步骤分结构(F144)转成可兑现的里程碑检查点,直接进攻长程任务(头部成功率<30% 假设下步骤分是最大分差来源);I-48 ECS 作为零风险 P0 工程孪生(最小 obs 配置+min-jerk 整形,兑现 F149/F154 的延迟与可信度面)同步落地;I-46 升级为 EFE 决策核统一三者;I-49 把整套方法固化为可发表证据链(arXiv 零 UniBot 先例,F159)。

**最大风险**:事件误触发引发 planner 潮汐→延迟离群撞 F149 可信度条款(R-ET-1);EFE 三项权重失调(R-EFE-1);min-jerk 在 PRECISE 段滞后(R-ECS-1)。**可观测前兆**:E66 中连续 replan/谓词抖动、>50 步无事件;E67 中 λ_e 增大时步骤分掉 >5%;E68 中精准段 ADE 劣化 >10% 或最小 obs 配置回放成功率降 >0.5pt。退路:ET-RP→fixed-interval+cooldown;ECS→只留最小 obs 配置;EFE→λ_e=β_ig=0 回 PVA;最终共同退路=R21 韧性栈+R17–R20 原样。
<!-- ARTIFACT:END -->