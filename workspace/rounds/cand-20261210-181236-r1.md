# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL24 参赛创新研究(灵感循环 R24 · 协同控制 / 三维感知 / 创新点挖掘)· session v3 · 第 24 轮

**本轮随机灵感词**:协同控制、三维感知、创新点挖掘
**上一轮基础**:UB-V3-RL23(灵感词:碰撞检测/安全性/灵巧手)。事实库 F1–F172、痛点 P-1~P-77、清单 I-1~I-52(40 项活跃、P0 13/P1 25/P2 2、冻结 2)、假设 A1–A71、协议 E0–E72、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;HF unitreerobotics/unibot-v1-challenge-dataset;GitHub unitreerobotics/unibot_submission 三源互证)。本轮复核时官网已被 Tencent EdgeOne WAF 拦截(2026-12-10,返回拦截页),不再轮询;此前同次检索成功抓取挑战页:32 项任务、32,000 episodes、169 小时;Runs/Leaderboard 仍为 Coming Soon;规则飞书文档未登录不可读(F173)。

**本轮新增判断(核心)**:R17–R23 七层栈(VSD→CBF→MPC→VAST→韧性→能量经济→接触智能)主要解决「单臂/接触/安全」;三个灵感词同时指向一条尚未成为主轴的空白:**双臂协同的相位/角色/相对位姿没有被显式建模,而米制三维其实被官方数据免费提供**。四个洞察:
1. **免费米制三维**:数据卡确认头部 `head_stereo_left/right` 是已矫正双目(480×640×30fps),G1+ 官方基线 60mm;`Z=fB/d` 直接给米制深度。不需要单目深度——单目在机器人上不可靠(Safe Depth 63% 碰撞,EgoDepth-Bench AbsRel 0.201–2.152,F179)。缺的不是传感器,是「机器人自标定+物体级 3D+不确定性」。
2. **协同是运行时约束,不是又一个端到端技能**:VLA 输出双臂 chunk,但没有共享相位时钟、主辅角色、递接仲裁;Co-VLA 紧协同 +27%/OOD 13→27%,BiCAT +17.6pp/40.5ms,Coordi-π 31.9→51.3(F180)。BCP 把这些写成推理期约束,零训练、可回滚,且能吸收 I-51 的双手递接时序。
3. **官方 WLA 把「单模型全任务」变成可执行路线**:6B、~2500h、64 任务、Apache-2.0;官方微调文档明确冻结 VLM(qwen_vl_interface),只训 action expert(DiT)+state projector,默认单卡 24GB,支持 LoRA;54 维动作/60 维状态带 mask,EEF 相对 SE(3)(F176)。→ 不需要 32 个任务模型,也不需要全量重训;一个共享 action expert + 协同 token 就能吃下 32k 演示。此前草拟的「8×H100×2 天」资源估计据此下修。
4. **32k 演示是监督信号矿**:相位边界、主辅角色、递接时刻、开度先验、失败模式都能从演示中挖出来,喂 BCP(模板)与 COT(辅助损失)。「创新点挖掘」的落点不是拍脑袋加模块,而是用数据把协同/三维/适配三条线焊在一起。

统一主题:**C3-H——协同×米制三维×单模型适配(Coordination × Metric-3D × Adaptation)**。一句话:让双臂「知道谁在什么时候该做什么」,让策略「看得见米制世界」,让 6B 基座「用 32k 演示长出协同本能」,同时守住单模型、零新传感器、可回滚三条红线。**三条线的关系**:COT 是策略基座(单模型全任务),BCP/S3D 是零训练包装(先落地、可回滚),DME 是数据飞轮;P0/P1 是执行顺序,不是价值排序。

**重大更新(R24 外部核查,检索日期 2026-12-10,来源见产物区 F173–F182)**:
①官网:挑战页明确 32 任务/32,000 episodes/169h;Runs/Leaderboard 仍 Coming Soon;规则飞书文档抓取仅返回跟踪像素;随后站点被 EdgeOne WAF 拦截,停止轮询(F173)。
②数据卡:4 相机=`head_stereo_left/right`(rectified)+`wrist_left/right`;480×640×3、30fps、AV1;obs 含双臂 7、双 ee pose 6(base/torso)、双夹爪 1、lower_body 15、language;action 含双臂/双 ee/双夹爪/lower_body 15/pivot 7/base_command 4/gripper_controls 4;Dex1 开度 5.5→0(开→闭);每任务约 1k episodes,32 任务共 169h(F174)。
③G1+ 头部双目基线 60mm、2MP、FOV H110/V80/D125;老款 G1 开发者文档另提 D435i。挑战数据命名为 head_stereo_left/right 且已矫正→双目米制深度可用;基线/内参优先从数据读取,缺失时用 URDF 的 torso→head 相机静态变换+腰部关节角自标定(F175)。
④UnifoLM-WLA-1.0:6B、~2500h、64 任务(10 全身+54 桌面)、两指/五指、54 维动作/60 维状态、EEF 相对 SE(3)、mask;`train_action_expert_en.md` 明确 VLM 冻结,只训 action expert(DiT)+state projector,默认单卡 24GB,LoRA 可选;Apache-2.0(F176)。ER-1 4B(3D 检测/空间 QA/点轨迹预测,Apache-2.0);WMA-0 世界模型-动作、访问受限/CC BY-NC-SA(非商用,不进主线)(F177)。
⑤DiverseManip:双臂 525 / 单臂 468 episodes,128/256 分辨率;WLA 开源计划还列 WBT/Dex1 数据集→OOD/增广来源(F178)。
⑥文献:立体视觉线 StereoViT(2612.07985,2026-12-04;冻结立体 backbone,域随机化 1.7×)、ExStereo(2610.04805;把 2D VLA 抬到 3D,微调 π0.5/SmolVLA)、StereoPolicy(2605.09989;立体优于 RGB/RGB-D/点云);3D 线 MG-Grasp/Robo3R/Calib3R/MAGP/MVUCF;安全线 Safe Depth/EgoDepth-Bench(F179)。协同线 Co-VLA/Coordi-π/BiCAT/TwinVLA/See Selectively/PEAfowl(F180)。
⑦二手规则线索:smzdm 赛事解读(2026-07-13,https://post.smzdm.com/p/aom7nmp7/)称「单一策略完成全部 32 任务,禁止针对单项任务单独调优后组合参赛」,并称首批评测原计划 2026 Q3 公示;截至 2026-12-10 榜单仍空窗(延期)。该来源为二手,**不作为规则事实**,但 R24 按最严格解释设计:一个共享模型、无任务专属头/集成;若 Feishu 规则更宽松,再释放任务条件容量(F182,R-RULE-1)。
⑧二手文章提到的 UnifoLM-VLA-0(Qwen2.5-VL-7B)可能是早期基线;官方最新资产是 WLA-1.0(6B,ER-Flow/MMDiT),以官方仓库为准(F182)。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R23;本轮记 **R24**。

## 0. 本轮方法

1. **增量核实**:官网四页+HF 数据卡+WLA 仓库/文档+GitHub 提交+文献;所有外部事实带来源与检索日期(F173–F182)。官网 WAF 后停止请求,避免无意义轮询。
2. **四镜头挖掘(IM-4)**:每个灵感词过四道镜头——**痛点**(P-78~P-80)、**免费资产**(32k 演示/双目/WLA/ER/DiverseManip)、**接口**(4 相机/双臂动作/pivot/54 维 spec/24GB 微调)、**证据**(Co-VLA/BiCAT/Coordi-π/StereoViT/ExStereo/Robo3R/Safe Depth)。四镜头全过的想法才进入深化;只过一两道的降级为后备。矩阵见产物区「方法 0」。
3. **词汇交叉**:
   - **协同控制**:保留「BCP 协同图+相位机+主辅角色+相对位姿伺服+递接仲裁」;吸收 I-51 的双手递接时序;弃用「每任务协同专家/32 个适配器集成」(规则风险,R-RULE-1)、「从零重训 Co-VLA/BiCAT 式协同架构」(预算开闸后备)、「只靠 VLA 端到端学协同」(无显式相位,长程递接不稳)。理由:F180 的 17–27pp 增益来自显式协同结构;BCP 零训练、可回滚,先把「免费的 80%」拿到。
   - **三维感知**:保留「S3D:已矫正头双目+机器人自标定+物体级 3D+不确定性+异步」;弃用「单目深度主路径」(Safe Depth 63% 碰撞,EgoDepth AbsRel 0.201–2.152)、「外部标定板/新增深度相机」(接口与成本不允许)、「每步稠密重建/点云大模型」(延迟)、「腕部单目直接测深」(基线/视场不足,仅用运动学+头部融合)。理由:双目是数据里已有的米制传感器,标定是解析问题,不是学习问题。
   - **创新点挖掘**:保留「IM-4 矩阵+DME 演示挖掘引擎+协同 token/辅助损失」;弃用「32 个任务单独微调后集成」(规则)、「WMA-0 世界模型训练」(许可+算力)、「全量 VLM 重训」(预算)、「无数据支撑的拍脑袋模块」。理由:32k 演示是现成的监督矿;单卡 24GB 的官方微调通道让「单模型全任务」第一次可执行。
   - **三词共振**:S3D 给 BCP 米制相对位姿 → BCP 给 COT 相位/角色标签 → COT 提升基座策略 → DME 从 32k 演示挖出三者共用的标签/先验;闭环,不是三个孤立模块。
4. **深化**:新增 **I-53 BCP(P0,主押注)**、**I-54 S3D(P0,孪生)**、**I-55 COT(P1,分数上限)**;I-50 CDS 获 BCP 相位事件出口与 S3D 几何输入;I-51 GDSP 收缩掉双手递接;I-52 SHD 明确「BCP 软预检、SHD 硬 gate」分工;I-44 R-Grid 获 6B 共享后端+N 端口模板;I-46 EFE 获相位/角色条件;I-49 报告获协同/3D taxonomy;I-35 HIT+ 获协同角色扰动响应。活跃 40→**43**(P0 15,P1 26,P2 2;冻结 2 维持)。
5. **修剪**:I-51 双手递接时序→并入 I-53(不重复计数);I-50 S4 几何→消费 I-54 的物体 AABB/桌面平面;I-52 不缩减硬 gate,避免 BCP/SHD 双重 gate 抖动;弃用清单见词汇交叉;冻结 I-22/I-27 维持;WMA-0/全量 VLM 重训/32 任务专家集成全部不进主线。

## 1. 新增痛点(P-78~P-80,接 R23 的 P-1~P-77)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-78 双臂协同断层:VLA 有双臂 chunk,没有共享相位/角色/相对位姿** | 32 任务中至少 10 项具双手协同结构(内部初判,待 E73 用双臂动作相关性确认):HangCup、FoldTowel、SyringeWaterTransfer、ZipUp、DisconnectEthernet、PlugInEthernet、StorePaddle、PackBag、ArrangePlates、PaperCupStacking;Co-VLA 紧协同 +27%、OOD 13→27%,BiCAT +17.6pp、40.5ms/chunk,Coordi-π 31.9→51.3(F180) | VLA 输出双臂动作,但不知道「谁是主手/谁是辅手、现在处于抓/递/接/放哪一相位、双手相对位姿该是多少」;长程递接在交接瞬间掉、双手装配在同时运动时自碰撞/错位。这是双臂任务与单臂任务之间最大的结构性缺口。 |
| **P-79 米制三维缺失:只有 RGB,单目深度不可靠,头双目却没用起来** | 观测目录无 depth/点云(F163 继承);5 类泛化含位置/背景/干扰物/未见物(F173);细长物/插类需要毫米级几何;单目现成模型在机器人上不安全(Safe Depth 63% 碰撞,EgoDepth-Bench AbsRel 0.201–2.152,F179);数据卡确认 head_stereo_left/right 已矫正(F174),G1+ 基线 60mm(F175) | 策略对物体 3D 质心/桌面平面/抓取宽度/双手相对位姿零显式信息;细长物夹取窗口窄、插类靠视觉 2D 对齐、透明/反光物无深度。头双目是免费的米制传感器,但缺标定、物体级 3D 和不确定性管线。 |
| **P-80 资产利用断层:32k/169h+WLA/ER/DiverseManip+24GB 微调,却没有「单模型全任务」的挖掘/适配配方** | 32,000 episodes/169h(F173);WLA 6B/2500h/64 任务/54 维/冻结 VLM/24GB(F176);DiverseManip 525+468(F178);二手规则称禁止分任务调优后集成(F182,待核) | 数据、基座、微调通道都齐了,但缺少:①从 32k 演示挖相位/角色/递接/开度标签的引擎;②把挑战 4 相机/双臂动作映射到 WLA 54/60 维的转换与 mask 策略;③一个共享模型吃 32 任务的训练配方;④6B 模型在 N 端口下的延迟/吞吐预算。结果可能是「有金矿不会炼」。 |

## 2. 灵感词交叉(保留/弃用与理由)

- **协同控制**:保留 BCP(协同图+相位机+主辅角色+相对位姿伺服+递接仲裁);吸收 I-51 双手递接时序。弃用「每任务协同专家/集成」(R-RULE-1)、「从零重训 Co-VLA/BiCAT」(预算+单模型规则)、「纯端到端学协同」(长程相位不稳)。理由:F180 证明显式协同结构值 17–27pp;BCP 是零训练运行时层,先把确定性收益拿到。
- **三维感知**:保留 S3D(矫正双目+机器人自标定+物体级 3D+不确定性+异步);弃用单目主路径、外部标定板/新传感器、每步稠密重建、腕部单目直接测深。理由:F174/F175 的双目是免费米制传感器;F179 的单目不安全;标定与物体级 3D 是解析+轻量拟合,不是大模型训练。
- **创新点挖掘**:保留 IM-4+DME+协同 token/辅助损失;弃用 32 任务单独微调/集成、WMA-0 训练、全量 VLM 重训、无数据支撑的模块。理由:F176 的 24GB 冻结 VLM 微调把「单模型全任务」变成可执行;32k 演示给相位/角色/开度标签;规则风险要求一个共享模型。
- **三词共振**:协同控制回答「谁在何时做什么」,三维感知回答「物体/双手在米制空间的哪里」,创新点挖掘回答「如何从 32k 演示和官方基座里把这两件事学出来」;三者共用同一套相位/角色/相对位姿标签,构成 C3-H 闭环。

## 3. 新增假设(A72–A75,接 R23 的 A1–A71)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A72** | BCP 使双臂子集 handoff/装配成功率 +≥8pp、全任务 +≥3pp;相位同步误差 ≤0.2s;单臂任务回退 ≤1pt;步骤数回退 ≤5%;DME 相位/角色标签 F1≥0.8 | 中高(Co-VLA/BiCAT/Coordi-π 证据,F180;零训练,回放可验) | E73 | 只保留 handoff 约束;单臂任务 BCP 旁路;最终退回 base+VLA 原样 |
| **A73** | S3D 在 0.3–0.8m 深度误差 ≤2%、物体质心 ≤1.5cm、刚体覆盖率 ≥80%、标定误差 ≤1cm/0.5°;透明/细长物由 validity mask 标记 | 中高(双目几何确定;标定/分割是工程;F174/F175/F179) | E74 | 只用于大刚体+2D 兜底;透明/细长物退回 GDSP 开度先验;不硬 gate |
| **A74** | COT 单共享模型在 held-out 上 +≥5pp、无任务回退 >2pp;相位/角色 F1≥0.8;单卡 24GB 可训练 | 中(官方 24GB 微调可行,F176;但 WLA 是否已见 32k 未知,需 held-out 对照) | E75 | LoRA/只训 action expert;冻结更多;退回 base WLA+BCP+S3D |
| **A75** | S3D+BCP 融合使细长物/插类 +≥2pp;异步 3D 延迟 ≤50ms、10–16Hz;不阻塞 100ms 控制环 | 中高(几何+协同互补;异步缓存) | E76 | 3D 降频/只用于慢相位;BCP 用 FK 相对位姿;最终退回 2D+GDSP |

> 继承:A1–A71 按 R23 闸门继续;R24 只叠加 A72–A75。

## 4. 下轮计划(E73–E77,全部本地/离线/合成,不占真机)

1. **E73 BCP+DME 挖掘与回放(0.4 GPU·天)**:下载 8–12 个代表性任务(含 5 个双臂+3 个插类+2 个细长物+2 个单臂对照);用「EE 速度/夹爪开度变点+双臂运动相关性+物体归属转移」挖相位/角色/递接标签;人工抽检 200 段算 F1;在内部 MuJoCo/RoboTwin 合成双臂递接/装配任务上,用脚本策略+注入扰动模拟 VLA chunk,比较 BCP 开/关的成功率、handoff 时刻误差、单臂回退、步骤数/时间缩放次数。
2. **E74 S3D 标定与深度(0.5 GPU·天)**:读数据内参/基线;跑冻结立体匹配(Fast-FoundationStereo/IGEV/StereoViT 任一);用 URDF torso→head 静态变换+腰部关节角做机器人自标定,必要时用机器人连杆投影做 PnP/BA 精修;用已知物体尺寸/机器人几何验证深度、质心、桌面平面;测 320×240/480×640 的延迟与显存;输出 validity mask。
3. **E75 COT 试点(2–3 GPU·天,1×24GB)**:选 8 个任务×50 episodes×10 窗口≈4k 窗口;按 F176 的 54/60 规范转换(EE 相对 SE(3)+mask+4 相机);冻结 VLM,训 action expert+state projector(先全参,再 LoRA 对照);加协同 token(相位/角色/相对位姿)+辅助头;官方本地 episode 回放+内部闭环合成评测;与 base WLA 零样本对照;通过后扩到 32 任务(100 episodes×10 窗口≈32k 窗口,2–5 GPU·天)。**8 任务试点只用于超参/管线验证,最终提交必须是 32 任务联合训练的单模型,不得把试点模型直接提交。**
4. **E76 S3D+BCP 融合(0.3 GPU·天)**:在合成细长物/插类/递接任务上,比较「2D+GDSP」「S3D+GDSP」「S3D+BCP」;测成功率、碰撞、3D 延迟、BCP 投影耗时;验证异步缓存与降级路径。
5. **E77 OOD 压力测试(0.3 GPU·天)**:位置/背景/干扰物/未见物/模拟人为扰动五类切片;比较 base/BCP/S3D/COT;硬门:已见任务回退 ≤2pt,OOD 增益 ≥2pt;人为扰动只做代理(推挤/抢物/遮挡注入),不冒充真机。
6. **规则/数据**:Feishu 规则人工核读(单策略定义?是否允许全任务联合微调?任务专属 prompt 是否算调优?重试/干扰语义?);WLA 训练数据是否含 32k 挑战集;`pivot[7]` 与 WLA waist/torso/height/legs 的精确映射;官网 WAF 期间不轮询,只监控 GitHub/HF。
7. **资源**:E73–E77 合计约 **3.5–4.5 GPU·天**(COT 占 2–3),1×24GB 可跑 COT,1×GPU 跑立体/合成;不依赖真机与官方评测时段。此前草拟的「8×H100×2 天」估计下修。

## 5. 本轮最大风险

**一句话**:①BCP 过度约束/相位标签错误,把单臂或松散任务也管死(A72);②S3D 在透明/反光/细长物上失效,或相机标定漂移导致 3D 错(A73);③COT 负迁移/6B 延迟/规则误读(单策略、禁分任务集成)导致白训(A74,R-RULE-1)。**可观测前兆**:E73 双臂子集 handoff 增益 <5pp 或单臂回退 >1pt;E74 深度误差 >2% 或质心 >1.5cm;E75 held-out 增益 <3pp 或某任务回退 >2pp;E76 融合延迟 >50ms。**退路**:BCP 只保留 handoff 约束;S3D 只用于大刚体+2D 兜底;COT 退回 LoRA/冻结 action expert;最终共同退路=base WLA+BCP+S3D 或 R23 CSI-H 栈原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F172 继承 R1–R23;本轮新增 **F173–F182(检索日期 2026-12-10)**:
  - **F173 官网/榜单/WAF**(https://unibot.unitree.com/challenges.html):同次检索成功抓取挑战页,明确 **32 项任务、32,000 episodes、169 小时**;任务覆盖**抓取、放置与双手协调**(官方页面),内部再细分为插/叠/递接/细长物;Leaderboard 按**平均成功率与步骤分**综合排序;Runs/Leaderboard 仍显示 **Coming Soon**;规则入口为飞书文档(https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh),未登录抓取仅返回跟踪像素;随后官网请求被 **Tencent EdgeOne WAF** 拦截(返回 Access Restricted 页面),故停止轮询。榜单空窗维持 F160/F143。
  - **F174 数据卡**(https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel 等 G1_Dex1_*):4 相机=`observation.images.head_stereo_left/right`(**rectified**)+`wrist_left/right`;480×640×3、30fps、AV1;obs 含 left/right_arm[7]、left/right_ee_pose_gripper_base[6]/torso[6]、left/right_gripper[1]、lower_body[15](含 waist)、state_d435、recomputed_ee_valid、language;action 含 left/right_arm[7]、left/right_gripper[1]、left/right_ee_pose_*[6]、lower_body[15]、pivot[7]、base_command[4]、gripper_controls[4];Dex1 开度 **5.5→0(开→闭)**;LeRobot v3;数据卡/仓库标注 **Apache-2.0**(第三方 wiki 曾称 CC BY-NC-SA,存在冲突,以官方数据卡/仓库 LICENSE 为准,提交前审计);每任务约 1k episodes;32 任务共 169h。
  - **F175 G1/G1+ 头部相机**(https://www.unitree.com/g1;G1 开发者文档 https://support.unitree.com/):G1+ 头部双目基线 **60mm**、2MP、FOV H110/V80/D125;老款 G1 开发者文档另提 D435i。挑战数据命名 head_stereo_left/right 且已矫正(F174)→双目米制深度 `Z=fB/d` 可用;基线/内参优先从数据读取,缺失时用 URDF 的 torso→head 静态变换+腰部关节角自标定,60mm 仅作先验。**注意:若颈部关节可动且不在 obs,则 torso→head 不是静态变换,需每 episode 用连杆投影/图像自标定重新估计,或固定颈部**。
  - **F176 UnifoLM-WLA-1.0**(https://github.com/unitreerobotics/unifolm-wla;https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base;Apache-2.0;repo pushed 2026-09-29):6B、约 2500h 真机数据、64 任务(10 全身+54 桌面)、两指/五指、MMDiT action expert/RVQ、ER-Flow 基座;官方 `docs/train_action_expert_en.md` 明确 **冻结 VLM(qwen_vl_interface),只训 action expert(DiT)+state projector,默认单卡 24GB,LoRA 可选**;`docs/robot_action_state_processing_en.md`:54 维动作/60 维状态、EEF 相对 SE(3)、54/60 维 validity mask;动作布局 [0:6] 左 EE、[6:7] 左夹爪、[13:19] 右 EE、[19:20] 右夹爪、[26:29] waist、[29:32] torso、[32:35] base vel、[35:41] base pose、[41:42] height、[42:54] legs;状态布局 [0:9] 左 EE、[9:10] 左夹爪、[16:25] 右 EE、[25:26] 右夹爪、[32:35] waist、[35:38] torso、[41:47] base inertial、[48:60] legs。
  - **F177 ER-1/ER-Flow/WMA-0**(https://huggingface.co/unitreerobotics/UnifoLM-ER-1;https://huggingface.co/unitreerobotics/UnifoLM-WMA-0):ER-1 **4B**,Qwen3-VL-4B 基座,3D 物体检测/空间 QA/点与轨迹预测,Apache-2.0,5M+ ER 样本;ER-Flow 同集合;WMA-0 世界模型-动作,访问受限/模型卡标注 **CC BY-NC-SA 4.0(非商用)**,不进主线。
  - **F178 DiverseManip**(https://huggingface.co/datasets/unitreerobotics/UnifoLM_G1_Dex1_DiverseManip_Dataset):双臂 **525** / 单臂 **468** episodes,128/256 分辨率;WLA 开源计划还列 UnifoLM-WBT-Dataset、UnifoLM-Dex1-Dataset(huggingface.co/collections/unitreerobotics/unifolm-wla-10)→OOD/增广来源。
  - **F179 立体/3D 文献**(条目链接统一为 `https://arxiv.org/abs/<arXiv id>`):StereoViT(arXiv 2612.07985,2026-12-04;已矫正双目、冻结立体 backbone、RoboTwin 双臂、域随机化 1.7×);ExStereo(arXiv 2610.04805,2026-10-03;把 2D VLA 抬到 3D,微调 π0.5/SmolVLA,双臂 PiPER);StereoPolicy(arXiv 2605.09989 v3;立体优于 RGB/RGB-D/点云);StereoPatch(arXiv 2609.15509);MG-Grasp(arXiv 2603.16270;RGB-only 6-DoF、三角化尺度恢复);Robo3R(arXiv 2602.10101;RGB+机器人状态前馈米制 3D、PnP 标定);Calib3R(arXiv 2509.08813 v2;无标定板手眼标定+米制 3D,<10 帧);MAGP(arXiv 2608.27497);MVUCF(arXiv 2608.01826;训练期多视图、部署 RGB-only,+23.3 RoboTwin);Safe Depth(arXiv 2611.13769;现成单目深度 63% 碰撞);EgoDepth-Bench(arXiv 2611.30734;单目米制深度 AbsRel 0.201–2.152);深度空洞(arXiv 2611.33352)。
  - **F180 协同文献**(条目链接统一为 `https://arxiv.org/abs/<arXiv id>`):Co-VLA(arXiv 2606.20285;结构化 action expert、shared+residual latents、LAC;紧协同 +27%、OOD 13→27%);Coordi-π(arXiv 2610.19753;交错动作 token、手别嵌入;DexJoCo 31.9→51.3/18.3→32.3);BiCAT(arXiv 2611.23499;共享双臂 tokenization、跨臂注意力、40.5ms/chunk、+17.6pp);TwinVLA(arXiv 2511.05275;双单臂组合);See Selectively/Act Adaptively(arXiv 2606.13279;视图路由+交互感知 MoE);PEAfowl(arXiv 2601.17885;多视图深度提升,域随机化 +23pp)。
  - **F181 接口映射**(README v2 F163 + WLA spec F176):挑战 action 目录=`left/right_gripper[1]`+`pivot[7]`+双臂 joint[7+7] 或 ee pose[6+6](`control_space` 全局互斥);WLA 54 维是超集,带 54/60 维 mask,可零填充不可用模块。建议 `control_space="ee"`:挑战 ee 目标位姿经 `T_rel=T_current^{-1}T_target` 转为 WLA 的 EEF 相对 SE(3)([0:6]/[13:19]);joint 空间需 FK/IK 转换,误差更大。映射:双 ee+双夹爪直映;waist/torso/height/legs←pivot[7]/lower_body[15] 部分/掩码;base vel/pose 掩码;Dex1 无五指 hand,动作/状态中的 hand 6 维置 0/mask;`pivot[7]` 精确语义需对 example_env/URDF 逐项核对后再训练。
  - **F182 二手规则/基线线索**(非一手,检索 2026-12-10):smzdm 文章《人形机器人泛化能力大考来了！宇树发起全球挑战赛,32 项任务直面真实场景短板》(https://post.smzdm.com/p/aom7nmp7/,2026-07-13)称「单一策略完成全部 32 任务、禁止针对单项任务单独调优后组合参赛」,并称首批评测原计划 2026 Q3 公示;截至 2026-12-10 榜单仍空窗(延期)。该解读可能指早期 UnifoLM-VLA-0(Qwen2.5-VL-7B),官方最新为 WLA-1.0(6B,ER-Flow/MMDiT),以官方仓库为准。→ **仅作 R-RULE-1 风险线索,不作规则事实**(文章为二手,Feishu 规则为准);Feishu 原文档人工核读前,按最严格解释设计(一个共享模型、无任务专属头/集成)。
- **内部事实**:I-53 BCP 的协同图/相位机/角色/递接模板;I-54 S3D 的机器人自标定协议/物体级 3D/validity;I-55 COT 的协同 token/辅助损失;IM-4 矩阵/DME 标签;E73–E77 协议。均为**内部构造**,手册/真机未核读。**内部初判**:双臂任务≥10 项(HangCup、FoldTowel、SyringeWaterTransfer、ZipUp、DisconnectEthernet、PlugInEthernet、StorePaddle、PackBag、ArrangePlates、PaperCupStacking),待 E73 用双臂动作相关性统计确认。
- **工作假设更新**:①「榜首成功率<30%」维持(F173 榜单空窗);②「跌倒直接判死」「干扰类型/重试语义」维持待 Feishu 核读(F145);③「夹爪为位置控制」继承 A69;④G1+ 60mm 基线可能不适用于挑战 G1,以数据内参/标定为准;⑤WLA 是否已训练 32k 挑战集**未知**,COT 必须用 held-out 对照证明增量;⑥单策略/禁分任务集成为二手(F182);⑦WMA-0 非商用/受限(F177);⑧仿真侧 MuJoCo/RoboTwin 资产继承 R1–R23(内部)。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R23;本轮记 **R24**。
- **计数**:R23 活跃 40(P0 13/P1 25/P2 2);R24 新增 **I-53 BCP(P0)、I-54 S3D(P0)、I-55 COT(P1)**;活跃 **43**(P0 15/P1 26/P2 2);冻结 **2**(I-22/I-27);DME 为方法 0 不占计数;I-50/51/52/44/46/49/35 为升级/接线不占计数。
- **主线演进**:R17「最难的 5 厘米」→R18 CBF→R19 MPC→R20 VAST→R21 韧性→R22 E³-H 能量经济→R23 CSI-H 接触智能→R24 **C3-H 协同×米制三维×单模型适配**。八层正交叠加。

## 1. 算法名称

**C3-H:Coordination × Metric-3D × Adaptation Hierarchy(协同×米制三维×单模型适配分层)**
- **I-53 BCP(Bimanual Coordination Protocol,P0,本轮主押注)**:协同图+相位机+主辅角色+相对位姿伺服+递接仲裁;零训练推理期约束层;吸收 R23 I-51 的双手递接时序。
- **I-54 S3D(Stereo-Metric 3D Perception,P0,孪生)**:已矫正头双目+机器人自标定+物体级 3D(质心/AABB/抓取宽度/桌面平面)+不确定性+异步;零训练,冻结立体匹配。
- **I-55 COT(Coordination-aware action-expert fine-Tuning,P1,分数上限)**:官方 WLA-1.0-Base,冻结 VLM,单卡 24GB 训共享 action expert+state projector;协同 token(相位/角色/相对位姿)+辅助头;32 任务联合训练,单模型无任务专家。
- **方法 0 DME(Demo Mining Engine)+IM-4**:从 32k 演示挖相位/角色/递接/开度标签,喂 BCP/COT;不占清单计数。
- **升级/接线**:I-50 CDS 获 BCP 相位事件与 S3D 几何;I-51 GDSP 收缩掉双手递接;I-52 SHD 明确「BCP 软预检、SHD 硬 gate」;I-44 R-Grid 获 6B 共享后端+N 端口模板;I-46 EFE 获相位/角色条件;I-49 报告获协同/3D taxonomy;I-35 HIT+ 获协同角色扰动响应。
- **优先级说明**:P0/P1 是执行顺序而非价值排序——I-53/I-54 零训练、可立即验证;I-55 COT 是策略基座与分数上限,需 E75 试点/规则核读后放大。

## 2. 核心思想(九句)

1. **免费米制三维(F174/F175)**:头部双目已矫正、基线约 60mm,`Z=fB/d` 是确定性的米制测量;不需要单目深度估计,也不需要新增传感器。单目方案在机器人上已被证明不安全(F179),双目是数据里本来就有的正确答案。
2. **双目不是「再做一个感知模型」,而是「标定+物体级几何+不确定性」**:用 URDF 的 torso→head 静态变换+腰部关节角做机器人自标定,用连杆投影/PnP 精修安装偏差;输出桌面平面、物体 3D 质心/AABB/抓取宽度、双手相对位姿和 validity mask;透明/细长物显式标记,不硬用。
3. **协同是运行时约束(F180)**:VLA 的双臂 chunk 没有共享相位时钟、主辅角色、递接仲裁;BCP 把这些写成协同图+相位机+约束投影,零训练、可回滚,先拿 Co-VLA/BiCAT/Coordi-π 已经证明的 17–27pp 结构性收益。
4. **BCP 的四件事**:①角色分配(ACTOR/SUPPORT/IDLE);②相位机(APPROACH→GRASP→LIFT→TRANSPORT→ALIGN→INSERT/HANDOFF→RELEASE);③相对位姿伺服(递接/双手搬运时约束双手相对变换);④递接仲裁(接收手先 E_hold,给手后释放;失败则退化为「放桌再抓」)。只改双臂/夹爪通道,pivot/下肢不动。
5. **S3D 与 BCP 是互补的**:S3D 给 BCP 米制相对位姿与物体几何;BCP 给 S3D 相位/角色先验,决定「什么时候需要 3D、什么时候用 FK 就够」。3D 异步 10–16Hz,BCP 每 chunk <0.5ms,不阻塞 100ms 控制环。
6. **COT 把协同从「推理期补丁」变成「模型本能」(F176)**:官方微调冻结 VLM,只训 action expert+state projector,单卡 24GB;把相位/角色/相对位姿作为 token+辅助损失注入,让 6B 基座在 32k 全任务上学会协同表征。一个共享模型,任务身份只走 language,不做 32 个专家/集成。
7. **DME 是「创新点挖掘」的工程落点**:32k 演示里,EE 速度/夹爪开度变点给相位边界,双臂运动相关性给主辅角色,物体归属转移给递接时刻,成功 episodes 给开度先验;这些标签同时监督 BCP(模板)与 COT(辅助头),把「拍脑袋模块」变成「数据驱动的可验证假设」。
8. **单模型/规则红线(F182,R-RULE-1)**:二手报道称禁止分任务调优后组合;R24 按最严格解释设计——一个共享模型、一个共享 LoRA(如需)、无任务专属头/集成;任务语言只作条件,不作专家路由。若 Feishu 规则更宽松,再释放任务条件容量。
9. **八层叠加不变**:BCP/S3D/COT 挂在 R23 接触事件层与 SHD 安全 gate 之下、R17–R22 规划/控制/韧性/能量栈之上;I-52 仍是最终硬 gate,BCP 只做软预检,避免双重 gate 抖动;策略主干逐位保留,所有新增都可单独关断。

## 3. 形式化定义

### 定义 10(双臂协同图、相位机与约束投影,I-53)

**协同图** `G_t=(V,E)`:节点 `V={L,R}∪O_t∪S`(左右臂、被操作物体、支撑面);边 `e=(i,j,type)`,type∈{HOLD,SUPPORT,HANDOFF,ALIGN,INSERT,AVOID};每条边带约束集 `C_e`。

**角色** `ρ_t:A→{ACTOR,SUPPORT,IDLE}`;**相位** `φ_t∈Φ={IDLE,APPROACH,PREGRASP,GRASP,LIFT,TRANSPORT,ALIGN,INSERT,HANDOFF_GIVE,HANDOFF_RECEIVE,RELEASE,RETREAT,RECOVER}`。相位转移由 R23 CDS 事件(`E_hold/E_miss/E_slip/E_coll`)与 S3D 几何(相对位姿误差、接触距离、桌面高度)触发:

| 转移 | 触发条件(内部构造,待 E73 校准) |
|---|---|
| APPROACH→PREGRASP | 手-物距离 <d1 且物体 3D 有效 |
| PREGRASP→GRASP | 夹爪开度 >物宽+margin,且相对位姿误差 <ε_g |
| GRASP→LIFT | `E_hold`(CDS S2)且抬升速度 >0 |
| LIFT→TRANSPORT | 物体高度 >桌面+h |
| TRANSPORT→ALIGN | 手-目标距离 <d2 |
| ALIGN→INSERT | 相对位姿误差 <ε_i 且接触/深度稳定 |
| INSERT→RELEASE | 插入深度 >d3 或 `E_hold` 稳定 T_r |
| HANDOFF_GIVE→HANDOFF_RECEIVE | 给手到递接位姿,接收手 PREGRASP |
| HANDOFF_RECEIVE→RELEASE | 接收手 `E_hold` 且相对位姿误差 <ε_h |

**角色初始化**:语言/物体图/手-物距离给初始 ACTOR/SUPPORT;DME 模板给默认角色序列;`E_hold/E_miss/E_slip` 触发切换;单臂任务 SUPPORT=IDLE。

**五类约束**:
- C1 角色:`ρ_t(L)=SUPPORT ∧ φ_t∈TRANSPORT ⇒ a_L` 保持当前位姿/阻抗,`a_R` 执行;
- C2 相对位姿:递接/双手搬运时 `‖T_L^{-1}T_R − T*‖ ≤ ε`(T* 为递接/抓取模板);
- C3 时序:接收手 `E_hold` 之后给手才释放;HANDOFF_GIVE→HANDOFF_RECEIVE 的间隔 ≥τ_give;
- C4 碰撞:双臂胶囊体最小距离 ≥d_min(与 I-52 I1 共用);
- C5 速度:PRECISE 相位 `‖v_ee‖ ≤ v_max`(与 I-52 I4 软预检)。

**投影**:给定 VLA 双臂 chunk `a=(a_L,a_R)`,
`a* = argmin_{a'} ‖a'−a‖_W²  s.t. C1–C5(a',φ_t,ρ_t,G_t)`。
小维度(ee 12 维/joint 14 维)加权最小二乘/序列投影求解;不可行时先把 `a` 时间缩放 `α∈(0,1]`,仍不可行则 SUPPORT 臂保持、ACTOR 臂执行;单臂任务 `SUPPORT=IDLE`、约束不激活,投影=恒等。**BCP 只改双臂/夹爪,pivot/下肢原样透传。**

### 定义 11(双目米制标定与物体级 3D,I-54)

**双目**:已矫正 `(I_L,I_R)`,焦距 `f`,基线 `B`,视差 `d(u,v)` ⇒ `Z=fB/d`。冻结立体匹配器 `M`(Fast-FoundationStereo/IGEV/StereoViT 任一)输出视差+置信度 `c`;左右一致性/置信度/深度范围给 `validity mask V_t`。

**机器人自标定**:优先读数据内参/外参;缺失时用 URDF 的 `T_torso←head_cam` 与腰部关节角 `q_waist` 得 `T_base←cam = T_base←torso(q_waist)·T_torso←cam`;安装偏差用机器人连杆在头双目中的投影做 PnP/BA 精修;基线 `B` 由相机规格或已知连杆长度的视差反推,60mm 仅作先验。标定输出 `T_base←cam`、`B`、内参修正量。

**物体级输出**(每 100ms 异步):
- 桌面平面 `π_t=(n_t,h_t)`(RANSAC+机器人基座先验);
- 物体集 `O_t={μ_i, AABB_i, axes_i, w_i, c_i}`,μ 为 3D 质心、w 为抓取宽度、c 为置信度;
- 双臂相对变换 `T_L^{-1}T_R`(FK 精确值 + 双目可见时精修);
- 自由空间/碰撞胶囊体(供 I-52/SHD);
- validity/不确定度:`σ_Z ≈ Z²/(fB)·σ_d`,与 `V_t` 一起决定「用 3D / 退回 2D+GDSP」。

**深度误差传播**:`δZ/Z ≈ δd/d + δB/B + δf/f`;取 `f=500px,B=0.06m,Z=0.5m ⇒ d=60px`;`δd=0.5px ⇒ δZ≈4.2mm(0.83%)`;`Z=1.0m ⇒ d=30px,δZ≈16.7mm(1.67%)`。**结论:双目米制深度足够抓取/搬运/放置,不足以亚毫米插入;插类仍靠 BCP 相对位姿+CDS 接触事件+GDSP 微调。**

### 定义 12(协同感知动作专家,I-55)

**基座**:WLA-1.0-Base,`π_θ(a_{t:t+H}|o_t,s_t,l)`,VLM `qwen_vl_interface` 冻结,action expert(DiT/MMDiT)+state projector 可训。

**协同 token**:`c_t = E_φ(φ_t) + E_ρ(ρ_t) + E_Δ(ΔT_t)`,其中 `E_φ/E_ρ` 为离散相位/角色嵌入,`E_Δ` 为相对位姿的 MLP 编码;`c_t` 通过 state projector 拼接或作为额外 token 注入 action expert。**推理时若 BCP 关闭,token 取零/默认相位,COT 仍可独立运行(消融与回退)**。

**辅助头**:`φ̂_t,ρ̂_t,ΔT̂_t` 从 VLM/state 特征预测;**总损失**
`L = L_action + λ1·L_phase + λ2·L_role + λ3·L_rel + λ4·L_smooth`,
`L_action` 沿用官方 action expert 目标(以官方代码为准),`L_phase/L_role` 交叉熵,`L_rel` 相对位姿回归(或 SE(3) 测地损失),`L_smooth` 时序平滑。

**数据规范**:挑战 32k 演示→WLA 54 维动作/60 维状态(F176);状态 EE 绝对位姿转 xyz+rot6D,动作 EE 相对 SE(3)+夹爪;不可用模块零填充,`m_a/m_s` 置 0;4 相机按官方视图配置适配,缺失视图 mask。**一个共享模型/一个共享 LoRA,任务身份只走 language;无任务专属头/集成。**

## 4. 算法步骤

### 离线阶段(一次性)

```
D1 数据审计与转换:抽 8–12 任务(双臂/插类/细长物/单臂对照),按 F176 转 54/60 维,
   选 control_space="ee",核对 pivot[7]↔waist/torso/height/legs 映射,写单元测试(夹爪方向/EE 坐标系/mask);
D2 DME 演示挖掘:EE 速度+夹爪开度变点→相位边界;双臂运动相关性→主辅角色;
   物体归属转移(夹爪状态+相对距离)→递接时刻;成功 episodes→开度先验/失败模式;
   人工抽检 200 段算 F1,输出 BCP 模板库 + COT 辅助标签;
D3 S3D 标定:读内参/基线→冻结立体匹配→URDF torso→head+腰部关节角自标定→
   PnP/BA 精修→桌面平面/物体 3D/validity;用已知尺寸/机器人几何验深度;测延迟;
D4 COT 训练:8 任务试点(4k 窗口)→冻结 VLM,训 action expert+state projector(全参/LoRA 对照)
   →协同 token+辅助头→held-out 对照;通过后 32 任务(32k 窗口);
D5 集成:BCP 相位机/约束投影接线;S3D 异步缓存;与 I-50/I-52/I-51 共用事件/几何/开度;
   单端口金丝雀→N 端口独立进程/共享后端模板。
```

### 在线阶段(每 chunk;接 R23 csi_step 与 R22 e3h_step 骨架)

```
def c3h_step(obs, srv):
    # ---- 异步 S3D(10–16Hz,不阻塞每步)----
    if s3d_due():
        depth, conf = stereo(obs.head_stereo_left, obs.head_stereo_right)
        scene = lift_and_fit(depth, conf, T_base_cam, V_t)   # 桌面/物体/相对位姿/validity
        s3d_cache = scene

    # ---- BCP 相位机(用 CDS 事件+S3D 几何)----
    ev = cds_events(obs, prev_chunk)                        # R23 E_hold/E_miss/E_slip/E_coll
    phase, roles = bcp.update(obs, s3d_cache, ev)
    rel_target = bcp.relative_target(phase, roles, scene)

    # ---- 策略(共享单模型;无任务专家)----
    token = coord_token(phase, roles, rel_target)
    chunk = cot.policy(obs, language, token)                # 或 base WLA 零样本

    # ---- BCP 约束投影(只改双臂/夹爪)----
    chunk = bcp.project(chunk, phase, roles, rel_target, scene)   # C1–C5;不可行→时间缩放/保持

    # ---- SHD 硬 gate(R23,词典序,最终安全)----
    chunk = stl_guard(chunk, I1..I5, phase)                 # BCP 只软预检,不重复硬 gate

    # ---- 下游不变(R17–R23)----
    return e3h_downstream(chunk, obs, srv)   # min-jerk→MPC-DOCA→CBF→GCS→SMG/FRR→账本
```

**叠加次序**:
```
S3D 异步 3D(I-54) → BCP 相位/角色/相对位姿(I-53) → COT/base 策略(I-55) → BCP 约束投影(I-53)
→ CDS 事件/SHD 硬 gate(R23) → EFE 决策(R22) → min-jerk→MPC-DOCA(R19)→CBF(R18/R21)→GCS(R17)
→ SMG/FRR(R21) → R-Grid N 端口(R21/R24 模板)
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| BCP 相位机/角色 | O(|V|+|E|),每 chunk <0.1ms | 查表+事件驱动;单臂任务旁路 |
| BCP 约束投影 | 12/14 维 WLS/序列投影,<0.5ms | 不可行才做时间缩放;无训练 |
| S3D 立体匹配 | 320×240/480×640,目标 20–40ms/帧,10–16Hz | 冻结模型;TensorRT/ONNX;异步线程;E74 实测 |
| S3D 桌面/物体拟合 | 点云降采样+RANSAC,5–10ms | 仅 keyframe/慢相位;缓存 100ms |
| S3D validity/不确定度 | O(pixels) | 与立体匹配同图;阈值门控 |
| COT 推理 | 6B VLM 主导,p95 需实测 | 官方 24GB 只是训练;推理用共享后端+chunk 缓存/批处理 |
| COT 训练 | 1×24GB;试点 2–3 GPU·天,全量 2–5 GPU·天 | 冻结 VLM;action expert+projector;LoRA 更省 |
| 新增参数 | I-53/I-54:0;I-55:协同 token+辅助头(约 1–5M)+可选 LoRA | 单共享模型,无任务专家 |

**实时性证书**:BCP/S3D 稳态新增 <1ms(3D 在异步线程);不改变 R22/R23 的 <2ms 控制路径结论。6B VLM 的 p95 是唯一需要实测的预算;若超过 `H(φ)·Δt_control`,用共享后端批处理/动作 chunk 缓存/降频,BCP/S3D 仍可独立运行。

## 6. 正确性论证(命题+论证+实测门)

- **命题 58(BCP 投影的恒等性、可行性与非回归)**:单臂任务 `SUPPORT=IDLE`、C1–C5 不激活 ⇒ 投影为恒等;双臂任务若 `a` 已满足约束 ⇒ `a*=a`;若违反,凸约束(C1/C2/C5)用加权欧氏投影,非凸 C4 用序列投影/采样;失败则时间缩放,不硬覆盖。投影可能改变任务进度,故用置信度/相位门控与 held-out 回放验证「不回归」;不可行时时间缩放/SUPPORT 保持提供安全退路。**这是运行时约束层的设计保证,不是任务成功率保证。** 实测门 E73。
- **命题 59(双目米制深度误差与适用边界)**:由 `Z=fB/d` 得 `δZ/Z≈δd/d+δB/B+δf/f`;`f=500px,B=0.06m,Z=0.5m` 时 `d=60px`,0.5px 视差误差⇒`δZ≈4.2mm`;`Z=1m` 时 `δZ≈16.7mm`。机器人自标定目标把 `δB` 压到 <1%(E74 门,非无条件保证);透明/反光/细长物违反朗伯假设,由 `V_t` 标记并退回 2D/GDSP。**结论:0.3–0.8m 桌面操作可用,亚毫米插入不够,必须叠加 BCP+CDS+GDSP。** 实测门 E74。
- **命题 60(单模型多任务协同适配的合规性与负迁移)**:一个共享 action expert、任务身份只走 language、无任务专属头/集成 ⇒ 按二手规则(F182)的最严格解读设计;协同辅助损失提供额外监督,但不改变动作主目标;若辅助任务与动作目标冲突,`λ` 退火/停止梯度,并用 held-out 每任务成功率门控。**该命题是设计/合规论证,不是泛化定理**;WLA 是否已见 32k 未知,必须用 held-out 对照。实测门 E75。
- **命题 61(相位感知调度与延迟预算)**:设 VLM 每 chunk p95 延迟 `L_vlm`,控制周期 `Δt`,相位 `φ` 选 chunk 长度 `H(φ)`;若 `L_vlm ≤ H(φ)·Δt`,则 chunk 覆盖推理延迟。接触/递接相位用短 chunk(`H_short`)降低开环误差,运输相位用长 chunk(`H_long`)降低 VLM 调用;BCP/S3D 新增 <1ms/异步。**该命题把「6B 能不能实时」转化为可测的调度问题**,实测门 E75/E76。

## 7. 实验设计(E73–E77,本地/离线/合成,不占真机)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E73 | **BCP+DME 挖掘与回放(0.4 GPU·天)** | 8–12 任务抽样;EE 速度/夹爪变点+双臂相关+物体归属转移挖相位/角色/递接;人工抽检 200 段;MuJoCo/RoboTwin 双臂递接/装配+注入扰动,比较 BCP 开/关 | 标签 F1≥0.8;双臂子集 handoff/装配 +≥8pp、全任务 +≥3pp;单臂回退 ≤1pt;步骤数回退 ≤5%;相位同步 ≤0.2s(A72) |
| E74 | **S3D 标定与深度(0.5 GPU·天)** | 读内参/基线;冻结立体匹配;URDF torso→head+腰部关节角自标定+PnP/BA;已知尺寸/机器人几何验深度/质心/桌面;测 320×240/480×640 延迟 | 0.3–0.8m 深度误差 ≤2%;质心 ≤1.5cm;刚体覆盖 ≥80%;标定 ≤1cm/0.5°(A73) |
| E75 | **COT 试点(2–3 GPU·天,1×24GB)** | 8 任务×50 episodes×10 窗口≈4k;54/60 转换+mask+4 相机;冻结 VLM,训 action expert+projector;协同 token+辅助头;官方本地回放+内部闭环合成;base 零样本对照 | held-out +≥5pp;无任务回退 >2pp;相位/角色 F1≥0.8;24GB 可训(A74) |
| E76 | **S3D+BCP 融合(0.3 GPU·天)** | 合成细长物/插类/递接;比较 2D+GDSP / S3D+GDSP / S3D+BCP;测成功率/碰撞/3D 延迟/投影耗时 | 细长物/插类 +≥2pp;3D 异步 ≤50ms,10–16Hz;不阻塞控制环(A75) |
| E77 | **OOD 压力测试(0.3 GPU·天)** | 位置/背景/干扰物/未见物/模拟人为扰动五类切片;base/BCP/S3D/COT 对照;扰动只做代理 | 已见回退 ≤2pt;OOD 增益 ≥2pt;无误导性结论 |

> E73–E77 合计约 **3.5–4.5 GPU·天**(COT 占 2–3);1×24GB 跑 COT,1×GPU 跑立体/合成;不依赖真机与官方评测时段。E75 通过后再扩 32 任务全量(2–5 GPU·天)。

## 8. 风险登记簿 v24(增量,继承 R23)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-BCP-1 过度约束/单臂回退/步骤分损失** | 松散任务被角色/相位约束管死,或时间缩放增步骤→丢分 | 单臂任务旁路;约束置信度门控;held-out 每任务回退 ≤1pt、步骤数回退 ≤5%;退路=只保留 handoff 约束 |
| **R-BCP-2 相位/角色标签错误** | 投影到错误相位→动作被带偏 | 多信号挖掘(速度+夹爪+双臂相关+物体归属);人工抽检 F1≥0.8;退路=只用递接时刻模板 |
| **R-BCP-3 递接时序脆弱** | 接收手未夹稳就释放→掉落 | 接收手 `E_hold` 后才释放;相对位姿容差+时间缩放;退路=「放桌再抓」顺序化 |
| **R-S3D-1 透明/反光/细长物失效** | 深度错/空洞→抓空/插偏 | validity mask+置信度;透明/细长物退回 2D+GDSP 开度先验;不硬 gate |
| **R-S3D-2 标定漂移/多机安装差异/颈部可动** | 3D 系统性偏移→BCP 错 | 每 episode 机器人自标定+不确定度;颈部固定或纳入自标定;N 端口金丝雀;退路=标称基线/纯 FK 相对位姿 |
| **R-S3D-3 立体延迟/算力** | 3D 阻塞控制环 | 320×240+TensorRT+异步+缓存 100ms;慢相位才拟合;退路=3D 降频/2D |
| **R-COT-1 负迁移/过拟合** | 32 任务联合训练损伤部分任务 | held-out/OOD 门;LoRA/早停;DiverseManip 增广;退路=base WLA+BCP+S3D |
| **R-COT-2 6B 推理延迟/N 端口吞吐** | p95 超预算→可信度条款/超时 | 共享后端+批处理+chunk 缓存+缓存 VLM 特征;实测 p95;退路=ER-Flow 更小 action expert/只训 action expert/降频 |
| **R-RULE-1 单策略/禁分任务集成误读** | 白训/被判违规 | 一个共享模型、无任务专家/集成;任务语言只作条件;Feishu 人工核读;退路=base WLA+BCP+S3D |
| **R-LICENSE-1 WMA-0 非商用/受限 + 数据集许可证冲突** | 合规风险 | WMA-0 不进主线;WLA/ER Apache-2.0;32k 数据以官方数据卡/仓库 LICENSE 为准;提交前许可证审计 |
| **R-DATA-1 pivot/夹爪/EE 坐标系映射错** | 训练/推理全错 | 单元测试+回放 sanity+example_env/URDF 逐项核对;退路=joint/ee 直映 |
| **R-WAF-1 官网 WAF/监控失效** | 规则/榜单信息滞后 | 停止轮询;监控 GitHub/HF/邮件;以一手缓存为准 |
| **R-REPORT-1/R-ET-1/R-EFE-1/R-ECS-1 等(R21–R23 继承)** | 继承不变 | 继承不变;I-49 新增协同/3D taxonomy 与双目标定协议 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-43**:R1–R20 明细继承(活跃 31);I-44~I-46:R21/R22;I-47~I-49:R22;I-50~I-52:R23;**I-53/I-54/I-55 本轮新增**;I-35/I-46 为升级项不重复计数。
- **计数**:活跃 **43**(P0 15 / P1 26 / P2 2);冻结 **2**(I-22/I-27);无新增废弃;DME 为方法 0 不占计数。
- **已知项当前状态**(一行):I-5 三账户→新增「协同相位/3D 事件」维度;I-31 GCS/I-41 CBF/I-42 MPC-DOCA→不变,获 BCP 约束投影上游;I-35 HIT+→获协同角色扰动响应;I-40 TVS→与 S3D validity 联动;I-43 VAST→BCP 不可行时的时间缩放/重定位入口;I-44 R-Grid→6B 共享后端+N 端口模板;I-45 SMG/FRR→BCP handoff 失败出口;I-46 EFE→决策条件增加相位/角色;I-47 HP-RP→谓词表新增 COORD/HANDOFF/REL_POSE;I-48 ECS→不变;I-49 TR-UB→新增协同/3D taxonomy 与双目标定协议;I-50 CDS→BCP 相位事件+S3D 几何输入;I-51 GDSP→双手递接时序移出,保留开度先验/三态/插类;I-52 SHD→BCP 软预检、SHD 硬 gate。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-53 BCP 双臂协同协议(P0,本轮主押注)**
- **动机**:P-78(双臂 chunk 无共享相位/角色/相对位姿);至少 10 项双手协同任务(内部初判);Co-VLA/BiCAT/Coordi-π 的 17–27pp 证明协同结构值钱(F180)。
- **差异**:相对 Co-VLA/BiCAT/Coordi-π(需要训练/从零或中小模型),BCP 是**零训练推理期约束层**;相对 TwinVLA(两个单臂策略组合),BCP 显式建模共享相位/主辅角色/双手相对位姿/递接仲裁;相对纯 VLA 开环 chunk,BCP 在交接瞬间有事件驱动时序;吸收 I-51 的双手递接模板,不重复建设。
- **可行性**:只用既有 obs/action(双臂 7+7、双夹爪、ee pose、language);相位/角色标签由 DME 从 32k 演示挖出;约束投影是 12/14 维 WLS/序列投影;离线回放+合成即可验证。
- **资源**:E73 0.4 GPU·天;CPU <0.5ms/chunk;零新增可训练参数;数据=8–12 任务抽样+32k 标签。
- **步骤**:D1 数据审计→D2 DME 标签/模板→D3 相位机/约束投影→E73 回放/合成→与 I-50 事件、I-52 gate、I-51 开度联动→单端口金丝雀→N 端口。
- **风险**:R-BCP-1/2/3;退路=只保留 handoff 约束/单臂旁路/「放桌再抓」。

**I-54 S3D 双目米制三维(P0,孪生)**
- **动机**:P-79(只有 RGB、单目不安全、头双目未用);F174/F175 的已矫正双目+60mm 基线;F179 的立体路线证据。
- **差异**:相对单目深度(Safe Depth 63% 碰撞),S3D 用几何确定的 `Z=fB/d`;相对外部标定板/新深度相机(接口不允许),S3D 用 URDF+机器人运动链自标定;相对 Robo3R/Calib3R(通用 RGB+机器人状态),S3D 专门针对**已矫正头双目+桌面物体级输出+BCP 相对位姿**;相对 StereoViT/ExStereo(需训练策略/适配器),S3D 主路径零训练(冻结匹配+解析标定),可选小适配器只作后备。
- **可行性**:双目已矫正;内参/基线可从数据/规格读;URDF torso→head+腰部关节角给外参初值;冻结立体匹配+点云 RANSAC/物体检测;异步 10–16Hz。
- **资源**:E74 0.5 GPU·天;1×GPU 立体推理;20–50 episodes;零训练。
- **步骤**:D3 读内参/基线→冻结匹配→机器人自标定/PnP→桌面/物体 3D/validity→E74 验证→接入 BCP/SHD/GDSP→异步缓存/降级。
- **风险**:R-S3D-1/2/3;退路=大刚体+2D 兜底/透明细长物用 GDSP/不硬 gate。

**I-55 COT 协同感知动作专家(P1,分数上限)**
- **动机**:P-80(32k/169h+WLA/ER/DiverseManip+24GB 微调,缺单模型全任务配方);F176 的官方微调通道;F182 的单策略规则风险。
- **差异**:相对 Co-VLA/BiCAT(以协同结构改造/训练策略),COT **微调官方 6B 通用 action expert**,保留通用先验;相对 32 个任务单独微调/集成(规则风险),COT **一个共享模型/一个共享 LoRA**,任务身份只走 language;相对全量 VLM 重训(预算),COT **冻结 VLM,只训 action expert+projector**;相对 WLA 原版(无显式协同 token),COT 加相位/角色/相对位姿 token+辅助头,把协同变成模型表征。
- **可行性**:官方代码/文档;单卡 24GB;54/60 维规范+mask;32k 演示;LoRA 可选;held-out 对照可验证。
- **资源**:试点 2–3 GPU·天(8 任务×4k 窗口);全量首轮 2–5 GPU·天(32 任务×32k 窗口),1×24GB;若欠拟合增至 100k 窗口/5–8 GPU·天;数据 32k/169h。
- **步骤**:D1 54/60 转换+mask→D2 协同标签→D4 试点训练(全参/LoRA 对照)→E75 held-out 门→全量 32 任务→推理接 BCP token→单端口金丝雀→N 端口共享后端。
- **风险**:R-COT-1/2、R-RULE-1、R-DATA-1;退路=LoRA/只训 action expert/冻结更多/base WLA+BCP+S3D。

**方法 0:IM-4 四镜头矩阵 + DME(不占清单计数)**
- **动机**:「创新点挖掘」需要一个可复用的筛选器,避免拍脑袋加模块。
- **四镜头**:痛点(P-78/79/80)×免费资产(32k/双目/WLA/ER/DiverseManip)×接口(4 相机/双臂/pivot/54 维/24GB)×证据(Co-VLA/BiCAT/Coordi-π/StereoViT/ExStereo/Robo3R/Safe Depth);四镜头全过才深化。
- **DME**:EE 速度/夹爪开度变点→相位;双臂运动相关性→角色;物体归属转移→递接;成功 episodes→开度先验/失败模式;输出 BCP 模板+COT 辅助标签。
- **资源**:E73 0.4 GPU·天;人工抽检 200 段。
- **风险**:标签噪声(R-BCP-2);退路=人工抽检+只用高置信段。

### 9.3 升级/修剪(不占新项)

- **I-50 CDS**:事件出口接 BCP 相位机;S4 几何消费 S3D 物体 AABB/桌面平面;不重复计数。
- **I-51 GDSP**:双手递接时序移入 I-53;保留开度先验+三态+抓取/放置/插类时序;不重复计数。
- **I-52 SHD**:保留 I1–I5 硬 gate;BCP 只做软预检,不重实现安全 gate,避免双重 gate 抖动;不缩减硬 gate。
- **I-44 R-Grid**:新增 6B 共享后端+N 端口模板(每端口 reset/历史隔离/批处理);不重复计数。
- **I-46 EFE**:决策点条件增加 BCP 相位/角色;不重复计数。
- **I-49 TR-UB**:新增协同/3D taxonomy、双目标定协议、SBU/VSI 与 3D 失败切片;不重复计数。
- **I-35 HIT+**:人为扰动按 BCP 角色/相位响应(扰动 SUPPORT 臂 vs ACTOR 臂);不重复计数。
- **冻结**:I-22/I-27 维持;**弃用/降级**:32 任务专家/集成、单目主路径、外部标定板/新传感器、每步稠密重建、WMA-0 训练、全量 VLM 重训、无数据支撑模块。

## 10. 本轮结论

**一句话押注**:R17–R23 七层全保留、R24 新增第八层 C3-H,本轮主押注 **C3-H 三件套**——**I-53 BCP + I-54 S3D 以零训练先行(P0)**,用推理期协同协议把双臂的相位/角色/相对位姿显式化,用已矫正头双目+机器人自标定把米制三维变成免费输入;**I-55 COT 以官方 WLA「冻结 VLM、单卡 24GB」微调一个共享 action expert(P1,策略基座/分数上限)**,用 32k 全任务演示+协同辅助损失冲顶;坚决不做 32 个任务模型/集成。

**最大风险**:BCP 过度约束/标签错误;S3D 透明细长物/标定漂移;COT 负迁移/6B 延迟/规则误读。**可观测前兆**:E73 handoff 增益 <5pp 或单臂回退 >1pt;E74 深度误差 >2% 或质心 >1.5cm;E75 held-out 增益 <3pp 或某任务回退 >2pp;E76 融合延迟 >50ms。**退路**:BCP 只保留 handoff;S3D 只用于大刚体+2D 兜底;COT 退回 LoRA/冻结 action expert;最终回退=base WLA+BCP+S3D 或 R23 CSI-H 栈原样。
<!-- ARTIFACT:END -->