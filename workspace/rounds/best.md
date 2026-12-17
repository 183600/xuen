# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U55（灵感词：行为树 / 6D位姿估计 / 动作分块）

> 灵感驱动研究循环 · 第 3 轮（2026-12-17）· 模拟人类研究者思考过程 · 承接 U54
>
> **赛前检索记录（全部检索于 2026-12-17；官方一手材料优先）**：
> - **榜单证据纠偏（本轮重要发现）**：`https://unibot.unitree.com/leaderboard.html` 页面正文仍为「即将发布 Coming Soon / 排行榜即将公开」遮罩；页面源码注释明确写到渲染的是 *real, randomly-generated leaderboard*（仅作遮罩后的模糊背景），数据来自 `leaderboard_data.json`，其首字段为 `"generated_from": "gen_leaderboard.py"`。因此摘要中出现的「MolmoAct/DexHacker 29.7%、WALLOSS 28.5%、DreamZero 27.9%…」以及单任务数字均为**样例/占位数据**，不能当作真实竞赛成绩或方法强弱结论；任务简报所说的「榜首成功率不足 30%」仅按简报采信并另行标注，不与样例榜混用。
> - **官方任务评分卡可公开取得**：`https://unibot.unitree.com/challenges.html` 的 32 个任务各自有 `tasks_v2/<slug>/info.json`（例：`hang_the_cup`、`fold_towel`、`plug_in_ethernet`、`pack_iphone`、`organize_test_cube`、`syring_water`）。已抓取全部 32 份：难度为 Easy 12 / Medium 12 / Hard 8；每任务有 2–5 个 `score_steps`，各步分值均合计 100（3 步任务 14 个、2 步 11 个、4 步 5 个、5 步 2 个）；多数任务还给出 `generalization.unseen_object_3` 与 `human_1_note` / `human_4_note`（例如叠毛巾步骤完成后「将叠完的毛巾翻开」、文具盒「笔盒合上之后手动打开」、拉链「拉上之后拉开」、插网线「把网线/插口移开」、叠碗「叠了第二个之后拿下第二个」）。
> - **接口与执行时钟（一手 README + 示例代码）**：`https://github.com/unitreerobotics/unibot_submission`（README 全文、`example/example_env.py`、`example_policy.py`、`run_client.py` 已核对）。观测仅 4 路 RGB（480×640、uint8）、双臂 7 维关节态、左右 6D 末端位姿（base frame xyz+rpy）、夹爪开度、lower_body 15 维、语言；**无深度、无力矩/触觉/接触事件、无对象真值位姿**。动作为 `joint` 或 `ee` 二选一、互斥，另含左右夹爪 1 维与 `pivot` 7 维；`metadata.action_chunk_size = T_a` 固定，每次 `get_action` 必须返回形状 `(T_a, …)` 的块，README §3 写「index 0 先执行，其余依次执行，直到评测器再次调用 `get_action`」。示例客户端只是桩循环，**生产评测器是整块执行完再重观测，还是每步重调/更早重调，公开代码没有给出**，故不能假设可在块中途获得观测或截断块。
> - **校准与数据（一手/官方仓库）**：`https://github.com/unitreerobotics/uni_calib` 提供 Unitree 机器人相机内参、头部双目外参、腕部 eye-in-hand、头部 eye-to-hand 标定；`https://github.com/unitreerobotics/unitree_sim_isaaclab` 的 `doc/camera_calibration.md` 与 `calib/uniclib_calibration_g1_d.json`（G1-D 默认标定，生成于 2026-11-21）包含 head_left/head_right/left_wrist/right_wrist 内参、头双目外参、腕部与头部安装矩阵，并声明与真实机器人共用同一标定；官方数据 `https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset` 为 32 个 `G1_Dex1_*` 子集、LeRobot v3、apache-2.0，抽查 `G1_Dex1_HangCup`：1,043 episodes、194,564 帧、30 fps、AV1、四路 480×640（head_stereo_left/right + wrist_left/right）；第三方 Kinetic Blocks 汇总全部 32 子集为 33,276 episodes、约 169 小时、约 811GB。API 观测键名与数据集键名（`cam_left_high` ↔ `head_stereo_left` 等）需显式映射；数据集还含 `state_d435`、torso/waist 相关状态与多组 action 字段，而评测 API 不发送这些额外状态。官方挑战页宣称 32 任务 / 32,000 演示 / 169 小时。
> - **行为树与任务规划相关**：CABTO（AAAI 2026，`https://doi.org/10.1609/aaai.v40i43.40936`；arXiv 2603.16809）形式化 Behavior Tree Grounding 并用 LM 搜索动作模型/控制策略；Video-to-BT（ICRA 2026，arXiv 2509.16611 / DOI 10.1109/icra57385.2026.11697420）从视频生成 BT 并做人核验；VLM+BT 长期规划（ICASSP 2026，DOI 10.1109/icassp55912.2026.11461939）把多模态感知与对象级 BT 原语结合；Self-Recovering Behavior Tree（IEEE 11813803，2026-12-11）用 FoundationPose + RT-DETR，每 10Hz 重建 object-secured invariant，并用夹爪闭合停滞/运输跳变触发 re-pick；IDB/PyTrees（arXiv 2607.14021）显示真实机器人中必须以外部 evaluator 发出 stop，因为学习策略不会自行终止；ChunkAct（arXiv 2610.18874）把 agentic primitives 编成 chunk 并在失败时把控制交还规划器。
> - **动作分块/条件化相关**：SparkVLA（arXiv 2608.16172，2026-08-17）把 Stop 与所有 action-prefix 长度放进统一候选集做排序，RoboCerebra 47.12%（较官方分层基线 +30.57），并做真机验证；SEAM（arXiv 2607.04609）用上一块未执行尾部作为一致性参考、训练-free 地在 flow 去噪中修正跨块边界（LIBERO-10 π0.5 边界 jerk -28%、transition discontinuity -27%，去噪开销约 1.01×）；RTC（NeurIPS 2025）异步平滑；AAC（CVPR 2026，`https://openaccess.thecvf.com/content/CVPR2026/html/Liang_Adaptive_Action_Chunking_at_Inference-time_for_Vision-Language-Action_Models_CVPR_2026_paper.html`）按动作熵自适应选块长；LIT（arXiv 2609.12641）以 chunk 的终端 SE(3) 位姿作为 action expert 的条件并做 pose 监督的 latent interface；Metric-VLA（arXiv 2611.37830）用当前/目标对象 6D 位姿 token 条件化 VLA，块间用 CAD-free tracker 融合视觉与夹爪运动学的 IMM attached/static/free 三模式；OpenSPM（arXiv 2606.29936）以对象锚定姿态记忆 + 240K flow-matching 局部 chunk + terminal residual refinement，在 LIBERO-GOAL 85.6%；Keypose vs Dense（arXiv 2611.32788）显示把 chunk 槽位设成阶段端点、由 speed-capped servo 执行，对示教被放慢/暂停/重路由更鲁棒，但强依赖执行器与示教匹配；WALL-OSS-1.0（`https://x2robot.com/blogs/wall-oss-1-en/`，2026-11-23）声称无任务特定演示/微调下 312 个开放任务零样本成功率 55.1%；MolmoAct 2（`https://allenai.org/blog/molmoact2`，2026-05-05）为 action reasoning + flow matching action expert 的开放 VLA。
> - **RGB-only 6D 位姿相关**：B2TFPose（arXiv 2609.06726）用冻结 DINOv3 密集局部特征做 training-free 零样本 6D 位姿并迭代重对应，但依赖 CAD；G6D（arXiv 2609.23566）与 F2G-Pose（arXiv 2610.31623）依赖 RGB-D/CAD 或分割深度；Object Pose Transformer（arXiv 2603.23370）从 RGB 预测 depth/point maps/NOCS，支持类别级绝对位姿与未见物体相对 SE(3)；PANY（arXiv 2606.23634）支持 RGB 或 RGB-D、稀疏无位姿参考图的 model-free 多视角位姿；GRC-Pose（arXiv 2609.39116）做无先验 6D 跟踪；X-Net（arXiv 2612.05910）与 SE(3)-PoseFlow（arXiv 2511.01501）强调对称/遮挡下的位姿分布与不确定性；UnPose（arXiv 2508.15972）用不确定性引导扩散先验但是 RGB-D 场景。

> **直觉驱动**：检索前最容易犯的错误是盯着「榜单第一是谁、成功率 29.7%」找模型结构；但公开页面本身表明这些数字是遮罩背后的随机样例。真正稳定、官方且逐任务公开的监督信号是**每任务的 2–5 个评分步骤**：它们天然就是行为树检查点（grab → lift/place → close/zip/insert），并且 `human_1/human_4` 说明评测还会在执行中移动物体、打开已关闭物、拿走锁/把网线移开等——固定动作块开环执行时，系统既不知道已经完成了哪一步，也不知道环境已把成果破坏。
>
> 因此本轮把三个灵感词扣成一个闭环：**行为树**负责把评分卡和任务阶段变成可检查的选项结构；**6D位姿估计**负责给检查点提供不依赖力/触觉的几何证据（尤其用已知相机标定 + 头双目/腕相机 + 抓握后运动学锚定）；**动作分块**负责在固定 `T_a` 的接口里把“到锚点的运动”学出来，并让每个块在边界处落在可验证、可安全保持的锚点/中间锚点上。重点不是再造一个单体 VLA，而是给现有 VLA/ACT 的动作块加一层**可验证、可恢复、与块时钟对齐的任务树**。
>
> **与 U54 的深层关系（深化而非推倒，明确修剪）**：U54 的核心贡献是把多视角几何接地、块级安全审查和证据来源链带入控制；但 U54 的完整装配——降阶数字孪生预滚动（I541）、三源标签铸造厂（I543）、标签来源账本/信息价值标注（I544）、块孪生屏蔽（I545）、CertV10——工程与统计假设都很重，最大风险 R535「孪生自证闭环」在有限赛程内难靠外部锚完全证伪。U55 保留并深化三件事：① MultiView3DGrounding → I552 的**标定接地 RGB-only 6D 位姿账本 + 抓握刚体锚定**；② ChunkTwinShield 的块级安全思想 → I554 的**块边界三值验证 + 恢复树**（不再依赖孪生力预测）；③ 来源/声明审计 → I556 的轻量**执行契约日志**。同时把 I541/I543/I544/I545/CertV10 降级为离线可选附录（比如没有仿真真值时，不再把孪生残差作为运行时必需模块），把算力与数据预算集中到对官方步骤分有直接因果作用的“姿态锚点—动作块—边界恢复”闭环。
>
> **问题归纳**（继承 U54 定义 159–168 的事实基础，本轮新增检索事实）：
> 1. **块内开环与固定 T_a**：动作必须整块返回，若评测按块执行，则两次观测之间的最长反应延迟等于整块时长；SparkVLA/SEAM/RTC/LIT 等工作都在不同侧面处理“何时停/如何顺/目标条件”，但都没有把**评测可检查的阶段目标**和**块边界上的可恢复行为**统一到一个闭环；固定 `action_chunk_size` 还意味着连续技能切换不能任意选时刻，必须量化到块网格或训练“终端保持”。
> 2. **没有深度/力/对象真值位姿**：6D 位姿只能从四路 RGB + 已知运动学/标定中估计；未见物体没有 CAD，反光/透明/线缆/可变形对象让纯视觉位姿极不稳定；但抓握之后物体相对夹爪近似刚体，可以用运动学锚定大幅降低遮挡和误差累积，释放后再重估。
> 3. **评分步骤是公开的监督，但需要物理谓词**：32 个任务共约 100 个评分步骤（2–5 步/任务），文本步骤不能直接当成功检测器；要用位姿/本体状态/视觉把“抓住网线”“把手机放到托盘上”“拉上拉链”“将锁旋转”等变成容差化、带不确定度的谓词，且未建模变形/流体仍需降级处理。
> 4. **中途人为扰动与阶段可逆**：`human_1/human_4` 的示例包括把叠好的毛巾翻开、合上后再打开、把网线移开、拿走锁等；任务不是“一次性顺序执行”，已通过检查点的物理状态可能被撤销。BT 不能只做单调进度计数器，必须在块边界重新验证当前世界状态（必要时重做/换目标/恢复）。
> 5. **数据与阶段标签**：官方 33k 演示有密集运动学/末端位姿/夹爪和四路视频，但没有对象 6D 位姿、接触/阶段标签；可从夹爪开合和末端运动停顿自动挖阶段边界与端点锚点，但需要物理一致性校验，不能把噪声标签当真值。

> **解法构想**：
> - **I551 ScoreTree 分数对齐任务树编译器**：把 32 份 `info.json` 的评分步骤、多物体任务实例与演示阶段自动编译为带权进度谓词的 Behavior Tree（Sequence / Fallback / Parallel / Retry / Timeout / Recovery 节点）；每个叶技能带可检验的锚点和前置/后置条件；对 `unseen_object_*` 与 `human_*` 扰动设计“重验已完成分支”的回退边。
> - **I552 PoseLedger 标定接地抓握锚定 6D 位姿账本**：用官方 UniCalib/仿真默认标定 + 头部双目/四路 RGB 做度量三角化、无 CAD 模型无参考位姿跟踪与多假设 SE(3) 信念；抓握确认后冻结 `T_ee_object`，在搬运阶段用夹爪运动学传播并以 IMM 式 attached/static/free 模式与视觉观测融合，滑移/松脱/遮挡由残差和不确定度门控触发重估计；为变形/流体保留单独降级谓词。
> - **I553 AnchorChunk 位姿锚定动作块策略**：在 VLA/ACT 动作专家上加入“技能 + 当前姿态 + 目标锚点/相对位姿残差”条件；训练时从演示阶段抽取块端锚点，加入 `L_anchor`（块末 FK/物体位姿逼近锚点）、`L_hold`（提前完成则保持稳定）、`L_continuity`（相对上一块尾部的跨块连续性，可借鉴 SEAM/RTC）和基础 BC/flow 损失；BT 只在块边界换目标，使固定 `T_a` 与阶段检查点对齐，并保留 ee/joint 两种控制空间适配。
> - **I554 CheckTree 块边界三值验证与恢复树**：每个决策时刻用位姿信念、夹爪开合、末端/关节状态和轻量视觉谓词计算 pass/fail/unknown；unfalsified 才推进，失败走恢复库（再观察、重定位、重抓、重试、切换工具、放弃并换下一物体、复位）；预算按评分步骤权重和预计耗时分配，并显式重验被人类扰动撤销的已完成步骤；不声称块内 10Hz 反应，块内安全靠锚点插值包络与终态保持。
> - **I555 PhaseMine 阶段锚点数据引擎**：从 32 任务/33k 演示挖掘夹爪闭合/打开、末端速度极小值、接近-停顿-撤离与任务先验，生成阶段边界、端点锚点、相对物体/目标锚点坐标的块训练集；用多视角重投影、抓握刚体一致性、轨迹平滑与人工抽检过滤；按 `T_a` 统计阶段对齐误差和需要终端保持的样本，为 `T_a` 选择提供数据依据；扰动课程用任务元数据中的 unseen/human 说明设计离线压力测试。
> - **I556 ChunkGuard 块时钟运行时与延迟/审计契约**：兼容“整块执行”与“每步重调”两种调用节奏；异步更新位姿/树状态，主路径缓存特征、按预算只更新 1–2 路相机或当前物体，保证 `get_action` p50/p95 延迟稳定；每块记录锚点、预测残差、验证证据、恢复动作和 latency，形成轻量 CertV11-PACT 执行账本；在单模型 Policy 类内封装，避免多端口共享状态串扰。
>
> **创新点清单与逐项评估**（U55 主清单 I551–I556；每项均含动机/差异/数据算力接口/步骤/风险）：
>
> **I551 ScoreTree（分数对齐任务树编译器）**
> - 动机：32 个任务总共有 11 个两步、14 个三步、5 个四步、2 个五步评分步骤且步骤分合计 100；BT 可以把“先抓再放/关门/拉链/插拔”变成显式阶段谓词，直接对应步骤分，而不是让单体 VLA 隐式记忆长程顺序。
> - 差异：CABTO/Video-to-BT/VersualRL 侧重自动生成 BT 或语言反馈修正，GF-VLA 的 BT 来自场景图+语言；本项使用**官方公开的每任务 score_steps 与 generalization 元数据**，为 UniBot 32 任务编译固定、可审计、可重验的 BT，并把多物体任务展开成子任务实例与权重预算；与 SparkVLA 的“学 Stop”不同，树结构提供显式阶段语义和恢复接口。
> - 可行性：数据：`tasks_v2/*/info.json` + 33k 演示（阶段先验）；算力：纯 CPU/常量时间；接口：不改变动作 schema，只在 Policy 内部用语言和观测驱动。风险：文本谓词到物理谓词有语义鸿沟，部分步骤（拉链、开瓶、倒水、叠毛巾）难用 6D 位姿单独判定，需用视觉谓词或可学习的阶段分类器；对策见 R541/R542。
> - 步骤：① 导出 32 份 info.json 到结构化表；② 为每任务写 2–5 个阶段树模板、前置/后置谓词、超时与回退；③ 用演示阶段统计验证步骤顺序和可观察性；④ 对 32 任务离线回放核对阶段/分数映射；⑤ 上线后按失败日志迭代谓词阈值。
> - 风险：把评分步骤当硬布尔条件导致误判（R541）；多物体共享同一文本步骤需实例绑定（R542）。
>
> **I552 PoseLedger（标定接地、抓握锚定的 6D 位姿账本）**
> - 动机：API 无深度/力/对象位姿，但任务评分高度依赖空间关系（挂杯、放手机、插网线、对齐试管、叠碗等）；估计目标位姿并在搬运时用夹爪运动学传播，可以把视觉误差限制在抓握瞬间，减少 4 相机遮挡下的漂移。
> - 差异：Metric-VLA 用 RGB-D/外加深度并用 IMM 融合视觉与夹爪运动学；OpenSPM 用对象相对姿态记忆；本项在 UniBot **RGB-only + 公开标定链**下实现：头双目提供度量尺度、腕相机提供近距抓握观测、抓握后冻结 `T_ee_object`；并显式输出带可信半径的多假设 SE(3)，供 BT 做三值判定，而不是只给动作策略一个点估计。B2TFPose/G6D/F2G-Pose 依赖 CAD 或 RGB-D，本项走 PANY/GRC-Pose 式 model-free 多视角路线 + 运动学锚定。
> - 可行性：数据：33k 演示多视角视频 + UniCalib 内参/外参/手眼标定 + 夹爪/末端位姿；算力：冻结视觉基础模型 + 小 pose/tracker 头，单卡可跑，按块边界或异步更新；接口：只用已有四路 RGB 和本体状态，不新增传感器。风险：未标定/评测标定与默认不同、反光透明/线缆/对称物体、无 CAD 未见物体、遮挡；对策 R536/R537/R538。
> - 步骤：① 在官方数据上映射四路相机并做一次标定一致性自检（末端/棋盘/重投影）；② 选 active views（头双目 + 当前操作臂腕相机），建立对象 mask/特征/相对位姿跟踪；③ 抓握瞬间估计 `T_ee_object`，translation/rotation 协方差标定；④ 实现 attached/static/free 融合与滑移检测；⑤ 用 32 任务人工标注/多视角一致性验证位姿误差与不确定度校准。
> - 风险：错误标定或过自信位姿导致 BT 错误推进（R550 最大风险）；透明/流体/布类无刚体位姿（R538）；对策：可信半径 + unknown 保守动作 + 多假设 + 视觉/本体交叉检查。
>
> **I553 AnchorChunk（位姿锚定动作块策略）**
> - 动机：固定 `T_a` 的动作块是接口硬约束；若 chunks 仅由当前图像隐式决定，块尾常停不到检查点，阶段切换只能靠运气，SEAM/RTC 只解决平滑不解决到达；把目标锚点和残差显式喂给动作专家，可让每个块有明确终点和可验证的闭包。
> - 差异：LIT 以演示自动的未来末端位姿为条件但不提供 BT 目标锚点；OpenSPM 用单演示锚点记忆和 terminal refinement；SparkVLA 学停止/前缀排序；Keypose vs Dense 用阶段端点+伺服；本项把**BT 产生的目标锚点/阶段谓词**作为条件，联合训练终端位姿闭包、提前到达保持和跨块连续性，且专门适配 UniBot `action_chunk_size` 的离散块网格；不是只做推理时后处理。实例级目标锚点来自可泛化的手工+挖掘阶段模板，减少对单演示检索的依赖。
> - 可行性：数据：33k 演示的阶段分割 + 伪锚点标签；算力：可在现有 VLA/ACT 上 LoRA/轻量头微调，推理一次一块，满足延迟记录；接口：兼容 `joint`/`ee`，训练时可从同一演示取 `action.left_arm/right_arm` 或 `action.left_ee_pose_gripper_base` 监督，但必须固定提交时选一种；风险：锚点噪声/执行器 IK 误差/固定 T_a 与技能时长失配（R539/R544）。
> - 步骤：① PhaseMine 自动抽块端锚点并离线检查；② 在基础动作专家加入 pose residual token / cross-attention 条件；③ 损失：基础 BC/flow + endpoint + continuity + terminal hold + 可选阶段分类辅助；④ 扫 `T_a∈{4,8,16,32}`（或与动作频率匹配的值）对比步骤分/延迟/保持代价；⑤ 与 SparkVLA/SEAM 类方法在相同 backbone 上消融。
> - 差异补充：避免声称“端点位姿条件”本身首创——LIT/OpenSPM/Metric-VLA 都有相近要素；U55 的增量是**目标锚点由可审计 BT 给出、锚点量化到固定 chunk 时钟、把提前完成保持与块边界恢复一起训练/运行时闭环**。
>
> **I554 CheckTree（块边界三值验证与恢复树）**
> - 动机：评测 metadata 存在 human 扰动，且许多任务是接触富/长尾（线缆、拉链、流体、变形体）；在块边界用位姿/夹爪/视觉谓词检查“这一步到底成没成”，失败时重试或换对象，能直接减少连续失败和步骤分损失。
> - 差异：Self-Recovering BT 在 10Hz 用 FoundationPose + 夹爪闭合/运输跳变检查 invariant，依赖可高频观测和力/本体各种信号（且平台是 Indy7）；UniBot 固定动作块且无力矩，本项以**块边界**为唯一可靠反馈点，使用 SE(3) 信念可信半径做 pass/fail/unknown 三值判定，并将恢复预算与步骤分权重和全局时间对齐；与 SparkVLA 的停止预测互补（它学何时停，我们检查世界是否真的到了目标）。
> - 可行性：数据：无需新标注可用步骤谓词 + 演示阶段校准；算力：每块一次谓词+小视觉判定，常数到毫秒级；接口：动作仍每块返回固定形状；风险：恢复循环耗时长、误判导致放弃可完成步骤、扰动使已完成步骤需重做（R542/R543）、无力矩下插入/卡阻无法直接感知（R546）。
> - 步骤：① 定义每任务谓词及容差/不确定度阈值；② 实现三值判定+迟滞+连续确认；③ 恢复库与预算；④ 在单任务不计分调试模式 / 离线回放制造扰动（按 human 说明移动物体、开合容器、抽走目标）做压力测试；⑤ 统计完成步骤、恢复收益和额外耗时。
> - 风险：过度依赖手工谓词导致覆盖不全；对策：每任务保留至少一个低层 fallback（基础 VLA 继续执行/重新观测），谓词 unknown 不硬切换。
>
> **I555 PhaseMine（阶段锚点数据引擎）**
> - 动机：官方演示只有连续轨迹，无阶段/对象位姿标注；训练 AnchorChunk 和校准谓词需要阶段边界和锚点。夹爪开合、末端减速/停顿、接近与撤离是 33k 演示中天然可得的弱监督信号。
> - 差异：与 U54 的三源标签铸造厂相比，本项只做**阶段/锚点**、用运动学+夹爪+多视角重投影做轻量校验，不维护运行时孪生和复杂 provenance 账本；与通用视频分割相比，输出的是机器人基座/夹爪坐标下可执行的 SE(3) 锚点和块对齐样本。
> - 可行性：数据：33k episodes 全量离线处理，公开数据可直接读取；算力：离线单机 CPU/多 GPU 几天量级（取决于视频解码，AV1 需批量解码）；接口：训练数据可映射到 `joint`/`ee` 两种监督；风险：夹爪事件把抓/放混淆、近静止不等于阶段完成、多物体步骤边界不稳定；用网格搜索阈值+人工抽检+多视角一致性过滤（R541/R548）。
> - 步骤：① 提取逐帧运动学/夹爪/末端位姿；② 检测抓/放闭合、速度极小值、方向反转；③ 对任务先验模板对齐阶段数量；④ 生成锚点并检查重投影/刚体一致性；⑤ 统计 `T_a` 量化与 hold 比例，产出训练集与校准集。
> - 风险：伪锚点偏置被策略继承；用多视角一致性、时间窗口平滑、held-out 人工抽检和末端残差校准缓解（R541/R544）。
>
> **I556 ChunkGuard（块时钟运行时、延迟与轻量审计契约）**
> - 动机：公开 README §6 会记录 `get_action` 的每步响应延迟、波动与动作统计规律，并可能与成绩一并展示；评测同时可能以 N 个端口并发调用。把 BT/位姿验证/动作生成塞进 `get_action` 若不做预算控制，会在最需要反应的块边界产生尖峰；另外执行时钟不确定要求实现兼容两种调用节奏。
> - 差异：不是提出新感知模型，而是把 I551–I555 变成一个**单 Policy 类内可部署的运行时**：固定块输出、末块残差复用、异步/缓存、延迟预算、每端口独立状态、轻量 `CertV11-PACT` 执行账本。与 U54 的 CertV10 相比，不要求在线孪生命名与覆盖序列，只记录实际用于决策的证据和阈值，便于赛后复盘/合规检查。
> - 可行性：接口：完全遵守 `metadata/get_action/reset` 与 `meta.token`，不新增动作键，不修改 evaluator；工程：需处理 `joint`/`ee`、4 路 RGB 键名映射和 N 端口隔离；风险：延迟尖峰（R545）、共享后端状态串扰（R549）、规则未公开导致对模块化包装的合规不确定性（R547）。
> - 步骤：① 本地用 `run_server.py`/`run_client.py` 和 ExampleEnv 验证 metadata/token/shape；② 用 profiler 测 pose/policy/树 tick 分解；③ 设定同步/异步策略与降级路径（只跑头相机/复用上个 pose/延迟到下一块更新）；④ 在 `profile.html` 的单任务不计分调试模式做真机压力测试；⑤ 记录每块锚点、预测残差、验证结果、恢复与延迟。
> - 风险：为追延迟牺牲位姿新鲜度；多端口并发下共享状态污染；动作异常值触发 §6 信誉问题；对策 R545/R549/R550。

> **形式化定义（U55 定义 169–177，继承 U54 定义 159–168）**：
>
> **定义 169（块时钟接口与执行假设）**：评测接口为 $\mathcal{Y}_{API}$ 与 $\mathcal{U}_{API}$；提交声明 `control_space`、观测堆叠与固定 `action_chunk_size` $T_a\ge1$，每次 `get_action` 返回 $A_k=(a_{k,0},\ldots,a_{k,T_a-1})\in\mathbb{R}^{T_a\times d}$。设 $t_k$ 为第 $k$ 次调用的时刻。本文默认采用**块模式**：评测在块 $A_k$ 执行完后才以新观测调用下一次 `get_action`（若真实评测更频繁调用，则视为免费获得的更强反馈，策略以块尾/上一块未执行尾部兼容两种节奏；不把块内反馈作为设计前提）。块模式下的决策时钟是 $t_k$，任何阶段切换/谓词确认只能在 $t_k$ 发生。
>
> **定义 170（评分卡与分数对齐任务树）**：任务 $\tau$ 有官方评分卡 $J_\tau=\{(j,s_j,d_j)\}_{j=1}^{m_\tau}$，$s_j>0$，$\sum_j s_j=100$，$m_\tau\in\{2,3,4,5\}$（32 任务分布：11/14/5/2）；把文本 $d_j$ 编译成物理谓词 $\varphi_j:\mathcal{S}\to\{0,1\}$。任务树 $\mathcal{T}_\tau$ 是行为树，内部节点为 Sequence/Fallback/Parallel/Retry/Timeout，叶节点为带参数技能（如 `reach`, `grasp`, `transport`, `insert`, `place`, `close`, `zip`, `press`）。内部进度势 $\Phi_\tau(s)=\sum_j s_j\varphi_j(s)$ 仅作为调试/监控代理，不等同于评测器的在线得分；每个多物体步骤展开为实例子树（物体 1/2/3…）并带完成状态绑定。
>
> **定义 171（标定链与 SE(3) 位姿信念账本）**：标定链 $\mathcal{K}=(K_{HL},K_{HR},K_{WL},K_{WR},T_{HL}^{HR},T_{cam_L}^{ee_L},T_{cam_R}^{ee_R},T_{head}^{base})$，由公开 UniCalib/仿真默认标定与 URDF/运动学派生；图像 $I^{\text{view}}$ 经校准射线/双目三角化/腕部手眼与夹爪 FK 提供度量观测。对活动目标 $o$（操作对象或放置目标），账本维护多假设位姿信念 $\mathcal{B}_t(o)=\{(T_i,w_i)\}_{i=1}^{h}\subset SE(3)\times\Delta$（或等价分布）与可信半径 $r_t(o)$（平移/旋转分别度量）；$T\in\mathcal{B}_t(o)$ 表示 base 到 object 的变换估计。位姿来源可以是冻结基础特征/模板的相对位姿跟踪、多视角几何配准、端到端 RGB-only pose 模块；无需 CAD 即可在相对/模板位姿模式运行，CAD 仅是可选的精度增强。
>
> **定义 172（抓握刚体锚定与 IMM 式传播）**：设 $E$ 为夹爪末端坐标系，$O$ 为物体坐标系。抓握确认事件（夹爪闭合到阈值且在抓握后短窗内稳定）发生时估计并冻结 $T_E^O$；在 attached 模式中，任意搬运时刻的对象位姿由运动学传播：
> $$T_B^O(t)=T_B^E(t)\,T_E^O .$$
> 维护三种物理模式 $m\in\{\text{attached},\text{static},\text{free}\}$；夹爪开度 $\gamma$、末端运动增量与视觉创新残差平滑调节转移概率，按交互多模型式规则融合运动学预测与视觉测量。当 attached 模式创新超过共形/经验阈值 $\delta_{\text{slip}}$（或夹爪开度异常）时，切换 free/unknown 并请求块边界重定位/重抓。释放后转 static。对变形体/流体/线缆不可用单一刚体 $T_B^O$ 目标，改用容器/关键部位/夹爪状态与视觉进度谓词，但不得伪装成高精度刚体位姿。
>
> **定义 173（位姿锚定分块选项）**：一个选项 $o=(\kappa,\tau,\varphi,N_o,\mathcal{F},T^{*},\varepsilon)$：技能 $\kappa$、评分阶段 $\tau$、完成谓词 $\varphi$、截止块数 $N_o\in\mathbb{N}$、恢复集合 $\mathcal{F}$、目标锚点 $T^*\in SE(3)$（可为 base 到目标/对象锚点，或相对末端/对象的变换）及容差 $\varepsilon$。在块边界 $t_k$，BT 只激活一个活动选项，策略 $\pi_\theta$ 以当前观测 $o_k$、技能与位姿残差 $\Delta T_k=(\hat T_k^{target})^{-1}T^*$、当前信念 $\mathcal{B}_k$ 为条件生成固定块 $A_k$。训练损失（在基础行为克隆/flow 损失外）：
> $$\mathcal{L}_{anchor}=\mathbb{E}\big[d_{SE(3)}\big(\mathrm{FK}(T_a;\text{执行动作}),\,T^*\big)\big],\quad \mathcal{L}_{hold}=\mathbb{E}\big[\mathbf{1}_{\text{阶段提前完成}}\sum_{i\in\text{尾部}}\|a_i-a^{\text{hold}}\|^2\big],$$
> $$\mathcal{L}_{cont}=\mathbb{E}\big[\|a_0 - a^{\text{tail}}_0\|^2\big],\qquad \mathcal{L}=\mathcal{L}_{BC/flow}+\lambda_1\mathcal{L}_{anchor}+\lambda_2\mathcal{L}_{hold}+\lambda_3\mathcal{L}_{cont}.$$
> 若阶段需要跨越 $N_o>1$ 个块，BT 可在每个块边界给中间锚点；若阶段在块中途提前完成，剩余时隙必须用 `hold` 类稳定动作填充（或在每步重调模式中用最新观测提前换选项）。$T_a$ 与阶段时长不对齐的误差记为 $\varepsilon_{align}$，并纳入 I555 的统计分析与 `T_a` 选择。
>
> **定义 174（块边界三值验证）**：对活动谓词 $\varphi$，用位姿信念/本体状态/视觉证据计算通过概率 $\hat p_\varphi(t_k)=\sum_i w_i\,\mathbf{1}[T_i\models\varphi]\cdot P_{\text{grip}}(t_k)$（无刚体位姿时替换为学习/视觉谓词输出）。给定阈值 $0<\alpha_{fail}<\alpha_{succ}<1$ 与防抖窗口 $c$，判定：
> $$\mathrm{Verdict}_\varphi(t_k)=\begin{cases}\text{pass},&\hat p_\varphi\ge1-\alpha_{succ}\ \text{且连续 }c\text{ 个块}\\ \text{fail},&\hat p_\varphi\le\alpha_{fail}\ \text{且连续 }c\text{ 个块}\\ \text{unknown},&\text{否则.}\end{cases}$$
> pass 才推进/记分；fail 进入恢复；unknown 不硬切换——按策略选择重观测/小幅安全动作/保守重定位。若已完成谓词在后续块边界变为 fail（人为扰动/环境位移），树必须回退重验，不假设分数进度单调。
>
> **定义 175（分数感知恢复调度）**：阶段 $\tau_j$ 的恢复动作库 $\mathcal{R}_j$ 含 `reobserve`、`reapproach`、`regrasp`、`retarget`、`release_reset`、`reorder_next_item`、`abort_stage` 等；每个恢复动作有预计块耗时 $\hat T(r)$、单步成功概率 $\hat P_j(r)$ 与剩余重试预算 $b_j$。在全局步数/时间预算内选
> $$r^*=\arg\max_{r\in\mathcal{R}_j\cup\{\text{abort}\}}\Big[\hat P_j(r)\,s_j-\lambda_T\hat T(r)\Big]\quad \text{s.t. } \hat T(r)\le B_{\text{remain}},\ \text{retry}(j)<m_j^{\max},$$
> 预算按步骤权重与难异度分配；连续失败到上限时允许放弃/跳过该阶段并转向其他可得分阶段（在多物体/多阶段任务中保留部分步骤分），但不得跳过安全/合规检查。
>
> **定义 176（阶段锚点挖掘与自监督过滤）**：从演示 $e$ 的逐帧轨迹与夹爪开合 $\gamma_t$ 中检测粗边界：$\partial e=\{\text{夹爪闭合},\text{夹爪打开},\text{末端速度极小值},\text{接近-停顿-撤离模式},\text{方向反转}\}$；结合任务评分卡与物体实例数量得到阶段边界 $\{\tau_k\}$ 与锚点 $\{T^*_k\}$。锚点取自稳定窗口的末端位姿与目标/对象估计，而不是单帧。有效性条件：
> $$\mathrm{Valid}(e,k)=\big[\text{多视角重投影误差}\le\delta_{reproj}\big]\wedge\big[\text{抓握刚体一致性}\le\delta_{rigid}\big]\wedge\big[\text{阶段顺序与评分卡一致}\big].$$
> 过滤后的数据用于 I553 和阈值校准；边界时间误差 $e_b$ 通过末端速度上界 $v_{\max}$ 转化为锚点误差上界 $\|e_{anchor}\|\le v_{\max}e_b$，据此设置容差。对 `human_1/human_4` 描述构造离线/本地扰动压力集，而非假定官方测试的精确脚本。
>
> **定义 177（PACT 执行契约 / CertV11-PACT 账本）**：一次 episode 中每个决策块记录证据包 $L_k=(\tau,\text{option},\hat T_k,\mathcal{B}_k,r_k,\mathrm{Verdict},\text{recovery},T_a,\ell_k)$，其中 $\ell_k$ 为 `get_action` 延迟。契约 $\mathrm{CertV11}_{PACT}$ 要求：(i) 输出元数据/token/形状/dtype 合法；(ii) 每个 BT 转换对应块边界 verdict 或显式恢复动作，绝不把未验证的块内预测当作已确认事实；(iii) 位姿不确定度超限时只能 `unknown`/安全动作；(iv) 延迟预算（如 p95 目标阈值）与动作包络（关节/末端速度、夹爪、工作空间）满足；(v) 对 `unknown`/fail 的决策留痕可复盘。该契约是执行可审计性而非“绝对正确”证明；其有效性条件依赖标定与位姿估计器校准（见定理 19 / 风险 R550）。
>
> **复杂度分析**：ScoreTree tick 常数级 $O(|tree|)$（32 任务、每树几十节点以内）；PoseLedger 若用冻结视觉特征+轻量跟踪，头双目/腕部更新约几十 ms 级，可异步/缓存，每块只需当前目标位姿；AnchorChunk 采样 $O(T_a\cdot d)$，延迟与基础策略同阶（额外条件 token 线性投影）；PhaseMine 离线处理 33k episodes/约 18M 帧，主要成本是 AV1 解码与特征抽取，可并行批量处理；CheckTree 谓词计算与恢复调度为毫秒级/块；整套运行时在 `get_action` 内只做一次块生成 + 轻量验证，避免在热路径上跑重孪生或全场景三维重建。
>
> **正确性论证（初稿）**：
> - **命题 50（抓握锚定的误差不随搬运累积）**：若抓握时冻结的 $T_E^O$ 误差有界 $\varepsilon_T$、夹爪运动学/标定链误差有界 $\varepsilon_K$，则 attached 模式中任意搬运时刻 $T_B^O$ 的估计误差 $\le\varepsilon_T+\varepsilon_K+O(t\cdot\text{数值漂移})$，不随每个动作块重新做视觉配准而重复累积；当发生滑移时 attached 生成残差增大，滑移检测器在阈值 $\delta_{slip}$ 下触发重定位（漏检概率由残差分布校准给出）。
> - **定理 19（块边界谓词判定的不确定度门控）**：若位姿信念为 $(1-\delta)$ 可信集且谓词 $\varphi$ 的边界到真实状态的距离（容差 margin）大于 $2r$，则 pass/fail 判定在可信集内一致，误判概率 $\le\delta$；若不可判定则输出 unknown，避免假成功。证明：可信集覆盖真实状态时，所有可行位姿对 $\varphi$ 的取值相同；否则 unknown 吸收。该定理只保证“位姿误差界内不误判”，不覆盖模型偏差/标定系统性错误——后者由多视角校验、标定自检和 R550 的保守 fallback 处理。
> - **命题 51（固定块时钟的反应下界）**：若评测按块执行，块内任何环境扰动在块 $k$ 执行期间不可观测，检测与响应最早发生在下一决策时刻 $t_{k+1}$，因此最大额外反应延迟不超过 $T_a$ 且不可通过算法消除；故需通过选择 $T_a$、终态保持与保守块内轨迹降低风险，并匹配任务所需时间分辨率。
> - **命题 52（阶段锚点量化误差）**：若演示阶段时长 $\Delta\tau$ 与终端速度 $v$ 有界，且阶段被量化到 $T_a$ 网格，则提前完成时最多产生 $T_{hold}\le T_a$ 的保持时间或跨块偏移；用稳定窗口锚点与 `L_hold` 训练可将偏移引起的终端误差限制在 $vT_{hold}$ 与容差内（超出则需选更小 $T_a$ 或增加中间锚点）。
>
> **实验设计（先离线、再单任务不计分调试、再多任务计分）**：
> 1. **谓词/阶段覆盖**：32 任务各抽 5–10 条官方演示，人工标注阶段边界；评测 PhaseMine 边界 F1、锚点误差与评分步骤映射准确率（目标边界 F1 ≥0.85）。
> 2. **RGB-only 位姿与抓握锚定**：在官方数据上用多视角重投影/人工抽检建立验证集，比较 {纯 RGB 跟踪, +头双目度量, +抓握锚定/IMM, +不确定度} 的平移/旋转误差、遮挡/反光/未见物体子集、滑移检测 P/R；目标抓握近场平移误差 ~cm 级、旋转数度级，并报告可信集覆盖率校准。
> 3. **AnchorChunk 消融**：同一动作骨干上比较 {base BCE/flow, +目标位姿条件, +endpoint loss, +continuity, +hold}；指标为任务成功率、官方步骤分、块末残差、提前完成保持代价、`get_action` 延迟；假设在长程/接触富任务上获得 +5~10 成功率点或 +8~12 步骤分（以真实调试/计分运行为准，不在本轮虚构为已实测）。
> 4. **CheckTree 与恢复**：树开/关、三值判定开/关、无不确定度门控、无预算恢复四组；在单任务不计分调试中用 human_* 提示构造扰动（移动目标、打开容器、抽走目标、改变传送带节奏）；指标为阶段完成数、恢复收益、额外耗时、假成功/假失败率。
> 5. **T_a 与块对齐**：在 {4,8,16,32}（按实际控制频率与延迟约束选）比较成功率/步骤分/反应延迟/边界残差；用 PhaseMine 统计各阶段突触到块网格的 hold 比例与锚点量化误差，验证命题 51/52。
> 6. **多端口与信誉**：N 端口并发下验证每端口 `reset` 隔离、共享后端状态隔离、p50/p95/方差、动作无异常尖峰、token/shape/dtype 全部通过 ExampleEnv/run_client，记录 CertV11-PACT 日志；与 README §6 的延迟/统计信誉要求对齐。
>
> **风险登记（新增 R536–R550，继承 U54 相关风险并剔除运行时孪生链路）**：
> - R536 **位姿估计误差/对称与遮挡/透明反光**：PoseLedger 误给高置信错误位姿 → 谓词误判；高概率；缓解：多视角一致性、SE(3) 多假设与可信半径、主动视角、对称感知容差、透明/线缆/变形体降级为视觉/容器谓词（见 R538）。
> - R537 **标定链漂移或评测标定与默认不同**：公开 G1-D 默认标定不等于现场每台机器人；头双目/手眼误差直接进 PoseLedger；中高概率；缓解：启动自检（看夹爪/已知平面/重投影残差）、用腕部/头多视角交叉校验、在线估计不确定度并在超限时回退到纯视觉/保守策略。
> - R538 **未见物体/无 CAD/非刚体**：官方有明显的 unseen_object 维度与线缆/流体/毛巾等任务；没有 CAD 与刚体假设时 6D 位姿不适用；高概率；缓解：model-free 相对位姿与多视角重建、抓握刚体仅用于刚体搬运、对变形/流体使用容器/液面/视觉阶段分类器并保留低层 VLA fallback。
> - R539 **固定 T_a 与阶段时长错配/提前完成**：提前完成后块内剩余动作可能破坏状态或浪费时间；中概率；缓解：终态 hold 训练、锚点窗口、较小/分层 T_a 对照、模型预测终态与安全速度包络；不在块中途假称可停。
> - R540 **评测调用节奏未知**：整块/逐拍调用未在公开代码中确定；若按块，BT 反应延迟大；若逐拍，实现要能利用新 obs 而不破坏连续性；中概率；缓解：策略逻辑只依赖每次实际收到的 obs，兼容两种节奏；本地/调试中测试两种调用模式与 chunk 尾部连续性。
> - R541 **阶段谓词/锚点标签噪声**：夹爪事件和速度阈值把抓/放/接近混淆；高概率；缓解：任务模板+人工抽检+多视角/刚体一致性过滤，阈值用 held-out 数据校准；谓词 unknown 不硬切换。
> - R542 **恢复循环/预算耗尽/多物体实例绑定错误**：重抓死循环消耗时间、遮挡或拿错物体导致步骤分丢失；中概率；缓解：每阶段重试上限、按分数权重预算、实例 mask/位姿绑定、失败后切换下一物体或安全 abort。
> - R543 **人类扰动撤销已完成阶段**：human notes 明示可翻开毛巾、打开已关盒、拉开拉链、拿下叠碗、移走线缆/锁；中概率；缓解：每次块边界重验已完成谓词（允许 regression），物理状态而非历史得分标记驱动 BT。
> - R544 **策略对训练锚点/单任务过拟合**：AnchorChunk 可能记住演示轨迹而非目标条件，迁移到新布局/未见物品下降；高概率；缓解：相对锚点与残差输入、随机化锚点采样、冻结视觉 backbone、多任务混合、held-out 任务/物体评估、与无 anchor 条件基线消融。
> - R545 **延迟尖峰/预算不足**：四路高分辨率 RGB + 位姿 + VLA 在 `get_action` 内同步执行可能超出稳定性要求；中概率；缓解：预提取/缓存特征、只更新活动目标与 1–2 个关键视角、异步低优先级更新、TensorRT/量化、延迟降级路径（复用上一姿态/只跑头相机），监控 p95。
> - R546 **无力矩/触觉导致接触判断不可见**：插入、旋转锁、拉链、拧瓶盖、线缆卡阻的成功/失败不能只靠位姿；中高概率；缓解：把这些问题定义为视觉/状态阶段谓词，动作端用保守速度/柔顺策略与多步小位移，失败由块边界视觉/本体迹象判定，必要时回退基础 VLA。
> - R547 **规则合规与单模型限制未知**：飞书规则匿名不可读，模块化 BT/几何估计是否被视为多模型或规避接口无法确认；中概率；缓解：封装在单个 Policy 类/同一提交内，不修改接口、不额外联网、不依赖外部传感；在官方规则可读后逐条核查。
> - R548 **多任务数据不均衡与灾难遗忘**：32 任务难度和步数不同（12/12/8；2–5 步），阶段样本长尾；中概率；缓解：任务/阶段均衡采样、LoRA/适配器、回放官方 33k 混合、按难度分层评估。
> - R549 **N 端口部署状态/并发**：共享后端可能串状态或延迟叠加；低中概率；缓解：每端口独立 reset/状态实例、并发安全锁/队列、隔离测试，必要时 README Approach 1 独立进程或 Approach 2 独立请求状态。
> - R550 **最大风险：位姿/BT 错误导致系统性“假确定”**：若 PoseLedger 标定偏差或置信度失准，三值谓词会在错误位姿上给出 pass，BT 会合法地把策略推进到错误阶段/拒绝正确恢复；与块内开环叠加后，系统可能带着完整 CertV11 日志持续损失步骤分。缓解：可信半径必须用独立人工/仿真/多视角校准；标定自检与多视角交叉；unknown 阈值保守并保留无位姿 fallback；对位姿输入注入对抗噪声做压力测试；禁止把 BT 日志当作正确性证明，按 R536–R539 逐项监控。
>
> **本轮一句话押注**：押注「**PACT：分数对齐、位姿锚定的分块行为树（ScoreTree + PoseLedger + AnchorChunk + CheckTree）**」——它把官方 32 任务的公开评分步骤变成块边界可验证/可恢复的锚点，用 RGB-only 标定几何与抓握运动学锚定解决无力矩/无深度盲区，并原生适配固定 `action_chunk_size` 接口，是当前可落地且与 SparkVLA/SEAM/LIT/Metric-VLA 等形成清晰差异的主线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 55. 姿态锚定分块行为树 · PACT (Pose-Anchored Chunked Task-tree) · UniBot-V1 标准机 · ScoreTree 分数对齐任务树编译器 · PoseLedger 标定接地抓握锚定 6D 位姿账本 · AnchorChunk 位姿锚定动作块策略 · CheckTree 块边界三值验证与恢复树 · PhaseMine 阶段锚点数据引擎 · ChunkGuard 块时钟运行时与 CertV11-PACT 执行账本

**动机**: U54 把证据供给侧工业化（孪生残差、多视角三维接地、三源标签铸造、来源链、CertV10），但核心风险 R535「孪生自证闭环」重、且与“如何在固定动作块接口内把 32 任务的公开评分步骤做稳”之间仍隔着控制层。本轮检索（2026-12-17，全部来源见想法区）确认三组直接事实，并纠正一个关键误读：

- **榜单样例纠偏**：`leaderboard.html` 正文是「即将发布 Coming Soon」，源码注释明说背后是 *real, randomly-generated leaderboard* 仅供遮罩背景；`leaderboard_data.json` 首字段 `"generated_from": "gen_leaderboard.py"`。所以搜索摘要里的 MolmoAct/DexHacker 29.7% 等均为样例占位，不能作为真实排名或选型依据；简报的「榜首不足 30%」只按简报单独采信。
- **评分卡是公开结构化监督**：32 任务均有 `tasks_v2/<slug>/info.json`，官方 `score_steps` 把任务拆成 2–5 个带分值的物理阶段（全部 32 份已核对：11 个两步、14 个三步、5 个四步、2 个五步；各步分值均合计 100；难度 Easy 12 / Medium 12 / Hard 8），并含 `generalization.unseen_object_3` 与 `human_1_note` / `human_4_note` 提示（如翻开叠好的毛巾、重新打开已关文具盒/拉链、拿走叠好的碗、移开网线或锁）——这同时给出**阶段检查点**与**执行中被扰动/成果被撤销**的强证据。
- **接口是块时钟，不是连续反馈**：官方 `unibot_submission` README 明确 `action_chunk_size=T_a` 固定，每次 `get_action` 返回形状 `(T_a, …)` 的块，index 0 先执行再依次执行直到再次调用；公开 client 只是验证桩，生产评测器究竟整块后重观测还是每步重调未公开。故必须把**块边界作为默认决策时钟**，只在 `get_action` 收到新观测时验证/切换/恢复。
- **RGB-only + 标定 + 运动学**：观测仅四路 480×640 RGB、双臂关节、base 系 6D 末端位姿、夹爪与 lower_body；无力矩/触觉/深度/对象位姿。官方 `uni_calib` 与 `unitree_sim_isaaclab`（`doc/camera_calibration.md`, `calib/uniclib_calibration_g1_d.json`, 生成于 2026-11-21）提供头双目内/外参、腕相机 eye-in-hand、头部安装矩阵；官方数据为 32 个 `G1_Dex1_*` 子集（LeRobot v3, apache-2.0；抽查 HangCup 1,043 episodes / 194,564 帧 / 30fps / 4 路视频），无对象 6D 真值。缺力矩/深度使接触与几何反馈必须由视觉位姿+夹爪运动学重建，而抓握后的刚体关系是最便宜的锚。

**与 U54 的修剪与深化**：U55 保留 MultiView3DGrounding 的标定多视角几何立场 → **PoseLedger**；保留块级安全审查的接口立场 → **CheckTree + ChunkGuard**；保留来源审计的轻量精神 → **CertV11-PACT**。明确降级到离线/可选附录：I541 TwinResidualObserver（降阶孪生预滚动）、I543 CrossModalLabelFoundry（三源标签铸造）、I544 LabelProvenanceLedger/InfoValueAnnotator、I545 ChunkTwinShield 的孪生力预测、以及 CertV10 的运行时覆盖流/投毒界。理由：它们对一个受固定块接口、无真值对象位姿、复杂接触长尾的赛题而言引入了不可在赛程内证伪的模型假设；本轮的锚点改为可公开校验的**官方评分卡阶段 + 已标定的 RGB 几何 + 夹爪刚体运动学 + 块边界三值谓词**。这样算力预算从“预滚动孪生+审计”转到直接作用于步骤分的感知、条件化动作与恢复调度。

**符号继承**：U54 定义 159–168（观测/动作集合、多视角三维接地思想、块下发、声明与来源链、CertV10 证件）；U53 起的行为树/恢复与覆盖思想仅作背景。U55 新增符号：块时钟 $t_k$、官方评分卡 $J_\tau$、物理谓词 $\varphi_j$、任务树 $\mathcal{T}_\tau$、进度势 $\Phi_\tau$、标定链 $\mathcal{K}$、位姿信念 $\mathcal{B}_t(o)$ 与可信半径 $r_t(o)$、抓握冻结变换 $T_E^O$、模式 $m\in\{\text{attached},\text{static},\text{free}\}$、分块选项 $o=(\kappa,\tau,\varphi,N_o,\mathcal{F},T^*,\varepsilon)$、锚点损失 $\mathcal{L}_{anchor}$/保持损失 $\mathcal{L}_{hold}$/连续性损失 $\mathcal{L}_{cont}$、三值判定 $\mathrm{Verdict}_\varphi$、恢复库 $\mathcal{R}_j$、CertV11-PACT 日志 $L_k$。

### 一、从检索事实到设计决定

| 事实（来源） | 对设计的直接约束 | 对应组件 |
|---|---|---|
| 榜单是遮罩后的随机样例（`leaderboard.html` 注释；`leaderboard_data.json` `generated_from`） | 不照抄样例中的“头部”模型结构/断言；以官方评分步骤与接口实测为准 | 研究原则；ScoreTree |
| 每任务 2–5 个评分步骤、合计 100 分，且给出 `human_*` 扰动说明（`tasks_v2/*/info.json`） | 阶段谓词可公开编译；BT 需在块边界重验，允许进度回退与重做 | I551, I554 |
| `action_chunk_size` 固定，块内默认不可中断（README §3；example 代码） | 反应延迟的物理下界是 $T_a$；控制器应量化锚点/终态保持，不假设块内观测 | I553, I554, I556 |
| API 无深度/力/对象位姿；四路 RGB + 6DOF 末端 + 运动学（README §2；`example_env.py`） | 位姿必须 RGB-only 重建；抓握后用夹爪运动学传播，滑移用视觉创新检测 | I552 |
| 公开 G1-D 标定链（`uni_calib`；`unitree_sim_isaaclab` calibration.md / JSON） | 可用双目/多视角度量三角化与腕部手眼；但必须做现场一致性自检与不确定度膨胀 | I552, R537 |
| 33k 演示、无阶段/对象位姿标注；夹爪事件与末端停顿可挖（HF 数据 meta；第三方统计） | 阶段/锚点弱监督数据引擎，离线过滤，不可把伪标签当真值 | I555 |
| SparkVLA/SEAM/RTC/LIT/Metric-VLA/OpenSPM/Keypose/BT 文献（见想法区链接） | 复用其已知模块思想（Stop 排序、尾部一致性、终端位姿条件、IMM 融合、锚点记忆），差异落在公开评分 BT + 块网格锚点 + 三值验证与恢复闭环 | 全系统 |

### 二、形式化定义（U55 定义 169–177，继承 U54 定义 159–168）

**定义 169（块时钟接口与执行假设）**: 评测接口允许的观测与动作集合沿用 U54 定义 159：
$$\mathcal Y_{\mathrm{API}}=\{I^{hl},I^{hr},I^{wl},I^{wr},\,q_L,q_R\in\mathbb R^7,\,p^{ee}_{L},p^{ee}_{R}\in\mathbb R^6,\,g_L,g_R,\,b\in\mathbb R^{15},\,\ell\},$$
提交声明 `control_space`（joint/ee 二选一）、`obs_delta_indices`、`image_resize`、固定 `action_chunk_size` $T_a\ge1$；每次 `get_action` 返回 $A_k=(a_{k,0},\ldots,a_{k,T_a-1})\in\mathbb R^{T_a\times d}$。默认按**块模式**分析：在块 $A_k$ 执行完之前不获得新的观测，下一次决策时刻为 $t_{k+1}$；若评测器更频繁调用，则每次调用都是新的决策时刻，策略只使用当时真实收到的观测。本文不假设块内可截断、可在块内查询观测或可在块内改变输出。表格中的“块边界”即一次新的 `get_action` 调用时刻；在块模式下它等于块执行结束。

**定义 170（官方评分卡与分数对齐任务树）**: 任务 $\tau$ 的公开评分卡为
$$J_\tau=\{(j,s_j,d_j)\}_{j=1}^{m_\tau},\quad s_j>0,\quad \sum_{j=1}^{m_\tau}s_j=100,\quad m_\tau\in\{2,3,4,5\}.$$
将自然语言描述 $d_j$ 编译成物理谓词 $\varphi_j:\mathcal S\to\{0,1\}$（可观察自位姿信念、夹爪、末端/关节状态或轻量视觉分类器）。任务树 $\mathcal{T}_\tau$ 是带类型的 Behavior Tree，内部节点属于 $\{\mathrm{Sequence},\mathrm{Fallback},\mathrm{Parallel},\mathrm{Retry},\mathrm{Timeout}\}$，叶节点是参数化技能 $\kappa$。每个多物体阶段展开为实例子树（如 T15 4 把工具、T17 5 个文具步骤、T28 4 个耳机步骤、T16 5 个叠毛巾步骤）并绑定到实例掩码/位姿；内部进度势
$$\Phi_\tau(\mathcal S)=\sum_{j=1}^{m_\tau}s_j\varphi_j(\mathcal S)$$
只作为调试/训练代理，不在运行时冒充评测器的真实在线得分。

**定义 171（标定链与 SE(3) 位姿信念账本）**: 标定链
$$\mathcal K=(K_{HL},K_{HR},K_{WL},K_{WR},T_{HL}^{HR},T^{\mathrm{ee}_L}_{\mathrm{cam}_L},T^{\mathrm{ee}_R}_{\mathrm{cam}_R},T^{\mathrm{base}}_{\mathrm{head}})$$
由公开 UniCalib/`uniclib_calibration_g1_d.json` 与 URDF/运动学派生（`cam_left_high/right_high/wrist` 映射到 `head_left/right/left_wrist/right_wrist`）。账本对每个活动目标 $o$（操作对象或放置锚点）维护
$$\mathcal B_t(o)=\{(T_i,w_i)\}_{i=1}^{h}\subset SE(3)\times\Delta,\quad \sum_i w_i=1,$$
其中 $T_i$ 为 base→object/目标估计；可信半径 $r_t(o)$ 分别度量平移与旋转的可信集半径（按共形/经验分位数校准）。头双目（焦距约 271–273 px、基线由外参给出、640×480、radial distortion 已知）提供度量三角化；腕相机通过 eye-in-hand 将像素射线变换到末端/基座；对无 CAD 的未见物体采用 model-free 相对位姿/模板跟踪（其思想与 PANY/GRC-Pose/Object Pose Transformer 的 model-free 路线一致），CAD 仅作可选增强。

**定义 172（抓握刚体锚定与 IMM 式传播）**: 记夹爪末端坐标系 $E$，物体坐标系 $O$。抓握确认（夹爪闭合过阈且短窗稳定）时估计并冻结
$$\hat T_E^O\in SE(3)$$
并在 attached 模式用运动学传播
$$T_B^O(t)=T_B^E(t)\,\hat T_E^O .$$
账户维护 $m\in\{\text{attached},\text{static},\text{free}\}$ 三模式，以夹爪开度 $\gamma$、末端运动增量 $\Delta T_B^E$ 与视觉测量创新残差调节转移概率与模式权重（IMM 式融合，参考 Metric-VLA 的做法）；attached 模式的视觉/运动学创新超过阈值 $\delta_{\text{slip}}$ 或 $\gamma$ 异常时切到 free/unknown 并在下一块边界重定位/重抓，释放后转 static。对于变形体（毛巾）、线缆、流体/针管、拉链等不满足单一刚体约束的目标，不强行输出刚体 $T_B^O$ 作为唯一证据，而是使用容器/关键点/夹爪状态/液面/视觉阶段分类器并标注为低置信几何谓词。

**定义 173（位姿锚定分块选项）**: 一个选项
$$o=(\kappa,\tau,\varphi,N_o,\mathcal F,T^*,\varepsilon)\in\mathcal O,$$
包含技能 $\kappa$、评分阶段 $\tau$、后置谓词 $\varphi$、截止块数 $N_o\in\mathbb N$、恢复集合 $\mathcal F$、目标锚点 $T^*\in SE(3)$（base→目标或相对末端/对象的变换）与容差 $\varepsilon$。第 $k$ 次调用时，BT 只激活一个选项，策略以观测 $x_k$、技能嵌入、当前目标位姿/位姿信念和位姿残差
$$\Delta T_k=(\hat T_k^{\mathrm{target}})^{-1}T^*$$
为条件生成固定块 $A_k$。基础损失为 $\mathcal L_{BC/flow}$，锚点/保持/连续性正则：
$$\mathcal L_{anchor}=\mathbb E\Big[d_{SE(3)}\big(\mathrm{FK}(A_k),\,T^*\big)\Big],\qquad \mathcal L_{hold}=\mathbb E\Big[\mathbf 1_{\{\text{阶段在块内提前完成}\}}\sum_{i\in\mathcal I_{tail}}\|a_{k,i}-a^{\mathrm{hold}}\|_2^2\Big],$$
$$\mathcal L_{cont}=\mathbb E\big[\|a_{k,0}-a^{tail}_{k-1,0}\|_2^2\big],\qquad \mathcal L=\mathcal L_{BC/flow}+\lambda_1\mathcal L_{anchor}+\lambda_2\mathcal L_{hold}+\lambda_3\mathcal L_{cont}.$$
$d_{SE(3)}$ 使用平移欧氏距离与旋转测地距离的加权和；对 joint 空间用 FK 计算末端/夹爪锚点，对 ee 空间直接读取目标末端位姿。$N_o>1$ 时 BT 在每块边界给中间锚点；提前完成用 hold 序列（速度渐减到 0、夹爪保持最后状态）填充剩余 $T_a$ 槽位。记量化误差 $\varepsilon_{align}=\max(0,\text{阶段所需步数}\bmod T_a\text{ 造成的偏移})$ 并由 I555 统计。

**定义 174（块边界三值验证）**: 对活动谓词 $\varphi$（由位姿信念与夹爪/本体/视觉计算）定义通过概率
$$\hat p_\varphi(t_k)=\Big(\sum_{i=1}^{h}w_i\,\mathbf 1[T_i\models\varphi]\Big)\cdot P_{\mathrm{grip}}(t_k;\,\varphi),$$
其中无刚体位姿的谓词以校准后的视觉/阶段分类器概率替代第一项。给定 $0<\alpha_{fail}<\alpha_{succ}<1$ 与连续确认窗口 $c$：
$$\mathrm{Verdict}_\varphi(t_k)=\begin{cases}
\text{pass},& \hat p_\varphi\ge1-\alpha_{succ}\ \text{连续 }c\text{ 次},\\
\text{fail},& \hat p_\varphi\le\alpha_{fail}\ \text{连续 }c\text{ 次},\\
\text{unknown},& \text{否则}.
\end{cases}$$
只有 pass 才推进/确认完成；fail 进入恢复；unknown 不硬切换（进入重观测、小幅安全动作或保守重定位）。**已完成的谓词必须在后续决策时刻继续受检**：若因 `human_*` 扰动变为 fail，树回退到该阶段或相应恢复节点，不把 $\Phi_\tau$ 当作单调计数器。

**定义 175（分数感知恢复调度）**: 阶段 $\tau_j$ 的恢复库
$$\mathcal R_j=\{\mathrm{reobserve},\mathrm{reapproach},\mathrm{regrasp},\mathrm{retarget},\mathrm{release\_reset},\mathrm{reorder\_next\_item},\mathrm{abort\_stage}\}.$$
对每个 $r$ 估计耗时 $\hat T(r)$、条件成功概率 $\hat P_j(r)$、剩余重试预算 $b_j$ 与全局剩余时间 $B_{\mathrm{remain}}$，选择
$$r^*=\arg\max_{r\in\mathcal R_j\cup\{\mathrm{abort}\}}\big[\hat P_j(r)\,s_j-\lambda_T\hat T(r)\big]\quad \text{s.t.}\ \hat T(r)\le B_{\mathrm{remain}},\ \mathrm{retry}(j)<m_j^{\max}.$$
多物体任务中允许在不可恢复时放弃当前实例并转向其他可完成实例；所有跳过/放弃留痕到 CertV11-PACT，不允许静默丢弃安全约束。

**定义 176（阶段锚点挖掘与自监督过滤）**: 从演示逐帧轨迹与夹爪状态 $\gamma_t$ 检测候选边界
$$\partial e=\{\text{闭合事件},\text{打开事件},\text{末端速度局部极小},\text{接近-停顿模式},\text{方向反转}\}\cup\{\text{评分卡先验阶段数}\}.$$
得到阶段 $\{\tau_k\}$ 与稳定窗口锚点 $\{T_k^*\}$（取停留窗口的末端/对象姿态中位数而非单帧）。有效样本需满足
$$\mathrm{Valid}(e,k)=\big[\overline{\mathrm{reproj}}\le\delta_{reproj}\big]\wedge\big[\mathrm{rigid\text{-}consistency}\le\delta_{rigid}\big]\wedge\big[\text{阶段顺序/实例数匹配评分卡}\big].$$
若边界时间误差为 $e_b$、终端速度上界 $v_{\max}$，锚点误差上界 $\|e_{anchor}\|\le v_{\max}e_b$，据此设锚点容差并统计不同 $T_a$ 下的 hold 比例、跨块锚点落点与首/尾槽位对齐质量。元数据中的 `human_*` 说明只用于构造离线/单任务调试的扰动压力集，不假定官方测试使用同一脚本。

**定义 177（PACT 执行契约 / CertV11-PACT 日志）**: 每次调用记录
$$L_k=(\tau,\mathrm{option},\hat T_k,\mathcal B_k,r_k,\{\mathrm{Verdict}_\varphi\},\mathrm{recovery},T_a,\mathrm{latency}_k,\mathrm{residual}_k).$$
契约 $\mathrm{CertV11}_{PACT}$ 检查：(i) metadata/token/shape/dtype 合规；(ii) 每次 BT 转换对应块边界 verdict 或显式恢复，禁止把块内未观测事件当作已确认；(iii) 位姿不确定度/标定自检超限时只能 unknown/安全动作/降低位姿权重；(iv) 动作包络合法且延迟满足 p95 目标；(v) `unknown`/fail/放弃动作可复盘。该证书是**执行可审计性**，不是模型正确性的独立证明；其概率保证条件于定义 171 的标定与可信集校准。

### 三、算法 U55-PACT

```python
def U55_PACT_tick(obs, ctx):
    # 1. API 键映射 + 标定自检（四相机键名 -> 标定链）
    x = ctx.adapter.map_obs(obs)                       # language, 4 RGB, joints, ee6, gripper, lower
    ctx.pose.selfcheck(x.images, ctx.calib, ctx.last_ee) # R537: 重投影/夹爪已知位姿检查

    # 2. 位姿账本：头双目度量 -> 活动目标/对象 mask/track；抓握后走运动学传播
    ctx.pose.update_head(x.images, ctx.calib)           # 度量三角化 + 多视角/基础特征跟踪
    opt = ctx.tree.active_option()
    ctx.pose.update_active(x, opt, ctx.calib)           # 选头双目 + 活动臂腕相机，保存 SE(3) 多假设
    ctx.pose.propagate_grasp_modes(x.joints, x.ee, x.gripper)  # attached/static/free + slip 创新

    # 3. 块边界验证：三值谓词 + 允许进度回退（human 扰动）
    verdicts = ctx.tree.evaluate_predicates(ctx.pose, x.gripper, x.ee,
                                             alpha_succ=ctx.a_succ,
                                             alpha_fail=ctx.a_fail,
                                             window=ctx.c_window)
    if ctx.tree.needs_transition(verdicts):             # pass/fail/unknown 驱动，不信任单调进度
        ctx.tree.tick(verdicts, ctx.score_tracker, ctx.retry_budget)

    # 4. 取当前选项/目标锚点与位姿残差；处理 unknown 与恢复
    opt = ctx.tree.active_option()
    if verdicts.unknown_or_fail_requires_recovery(opt):
        rec = ctx.recovery.select(opt, ctx.pose, ctx.budget)  # Def 175: argmax P_hat*s - lambda*T_hat
        ctx.tree.apply_recovery(rec, ctx.pose)

    target = ctx.pose.resolve_anchor(opt)               # base->目标/对象锚点，置信低于阈值则降级
    residual = ctx.pose.relative(ctx.pose.current_ee_or_obj(), target)

    # 5. 位姿锚定动作块（兼容块/逐拍调用；上一块未执行尾部作 continuity 参考）
    A = ctx.policy.generate_chunk(x, opt.skill, residual,
                                  belief=ctx.pose.belief(target),
                                  prev_tail=ctx.prev_tail,
                                  T_a=ctx.T_a)          # 固定形状 (T_a, ...)，flow/BC+anchor 条件
    A = ctx.guard.clip_envelope(A, x, target, opt.envelope)  # 速度/加速度/夹爪/工作空间；无孪生依赖
    ctx.prev_tail = A[1:] if ctx.call_mode == "per_step" else A  # 保守保留轨迹参考

    # 6. 日志与审计（轻量、离线可复盘；不阻塞动作返回）
    ctx.ledger.append(L_k=(ctx.task_id, opt, ref_pose(ctx.pose, target),
                           ctx.pose.belief(target), ctx.pose.radius(target),
                           verdicts, ctx.recovery.last, ctx.T_a,
                           ctx.latency.last, ctx.policy.last_residual))
    return ctx.adapter.to_action_dict(A, token=ctx.token, control_space=ctx.control_space)

def U55_PACT_train(demos, task_cards, cfg):
    # 1. PhaseMine：从 33k 演示挖阶段边界/端点锚点/相对锚点；多视角与刚体一致性过滤
    D_phase = PhaseMine.extract(demos, task_cards,
                                gripper_events=True, speed_minima=True,
                                smooth_window=cfg.window,
                                reproj_max=cfg.delta_reproj,
                                rigid_max=cfg.delta_rigid)
    # 2. PoseLedger：冻结视觉基础模型 + 轻量 pose/tracker 头；用多视角重投影/时序/抓握刚体一致性训练
    pose_head = PoseLedger.fit(D_phase, backbone=cfg.frozen_backbone, lora=True)
    # 3. 不确定度校准：按任务/可见性/物体类别分组做共形/分位数校准
    pose_head.calibrate(holdout=D_phase.val, group_by=["task", "occlusion", "symmetry"])
    # 4. AnchorChunk：阶段样本（块对齐到 T_a；阶段不足/超出分别用 hold / 中间锚点）
    D_chunks = AnchorChunkDataset.build(D_phase, T_a=cfg.T_a,
                                        align="phase_end_anchor",
                                        hold_fill=True, continuity_tail=True)
    policy = AnchorChunkPolicy(backbone=cfg.backbone, action_dim=cfg.action_dim,
                               pose_condition=True, skill_condition=True)
    policy.fit(D_chunks,
               loss="BC_or_flow + lambda1*anchor + lambda2*hold + lambda3*continuity",
               task_balanced=True)
    # 5. 树谓词/阈值校准：用 VERDICT 标注校准 alpha_succ/alpha_fail/window/容差；
    #    扰动课程来自公开 human_* 说明的离线场景/单任务调试回放，不假设官方脚本
    tree_cal = ScoreTree.calibrate(D_phase, task_cards, policy=pilot(policy))
    return policy, pose_head, tree_cal, D_phase.stats(T_a=cfg.T_a)
```

### 四、复杂度与运行时预算

| 模块 | 复杂度/开销 | 工程取舍 |
|---|---|---|
| ScoreTree tick | 树节点常数级，$O(|\mathcal T_\tau|)$ | 32 任务、每树几十节点；不拖慢热路径 |
| PoseLedger 更新 | 头双目/活动腕相机特征+跟踪，数十 ms 级；可用冻结 backbone + 小头 | 只更新活动目标与 1–2 个关键视角；缓存非活动目标；超时复用上一信念并增大 $r_t$ |
| 抓握锚定传播 | $O(1)$ 矩阵乘法/FK | 抓握后搬运期极便宜，减少每块视觉重配准 |
| AnchorChunk 推理 | $O(T_a\cdot d)$ + 条件 token 投影 | 与基础 VLA/ACT 同阶；固定输出 `(T_a, …)` |
| 三值谓词/恢复调度 | ms 级/块；恢复库规模小 | 只在 `get_action` 调用时验证；不块内并行假设 |
| PhaseMine 离线 | 33k episodes / 约 18M 帧 AV1 解码 + 特征 | 多进程批处理；按任务并行；一次生成可复用数据集 |
| CertV11 账本 | 每块一行元数据 | 异步落盘/抽样聚合；不进入动作关键路径 |

运行时符合 README：N 个端口对应 N 个独立 `reset`/状态；`control_space` 互斥且仅提交一套；`meta.token` 每次返回；`obs_delta_indices` 选择最小必要键（建议头双路+活动腕、双臂/末端/夹爪及语言；按实测降采样 `image_resize`）。工程上默认优先评估 `ee` 目标锚点空间的跟踪稳定性；若真机位姿控制器抖动/IK 行为不明，则以 `joint` 空间训练同一策略并用 FK 计算锚点误差。`pivot` 与 `lower_body` 在未确认语义前保持保守默认，不让树依赖其未经验证的字段。

### 五、正确性论证（初稿）

**命题 50（抓握锚定的误差不随搬运累积）**: 在 attached 模式，设抓握时冻结的 $T_E^O$ 平移/旋转误差为 $\varepsilon_T$，标定与夹爪运动学链误差为 $\varepsilon_K$，则任意搬运时刻对象位姿估计误差由三角不等式不超过 $\varepsilon_T+\varepsilon_K+O(t\cdot\text{数值离群})$，不随每块重新视觉配准而叠加。若发生滑移，视觉测量与 attached 运动学预测的创新残差分布发生变化，阈值 $\delta_{\text{slip}}$ 触发模式切换与下一块重定位；漏检概率与滑移幅度由标定/回放校准给出。∎

**定理 19（块边界谓词判定的不确定度门控）**: 若 $\mathcal B_t(o)$ 是以至少 $1-\delta$ 概率覆盖真实位姿的可信集，谓词 $\varphi$ 在集合内所有可行位姿上取值一致（等价于真实/估计点到谓词容差边界距离大于两个可信半径），则 $\mathrm{Verdict}_\varphi$ 的 pass/fail 与真实状态一致的概率 $\ge1-\delta$；若可行位姿中同时存在真/假，判定输出 unknown，不产生假 pass。证明：可信集覆盖真值时，一致性条件保证 $\mathbf 1[T\models\varphi]$ 在可行集上不随 $T$ 变，故加权投票等于真实值；tie 情形落入 unknown 吸收。该定理只覆盖位姿误差界内的随机不确定性，不覆盖标定系统偏差、模型误设或视觉谓词偏差——这些由现场自检、多视角交叉与 R550 的保守 fallback 处理。∎

**命题 51（固定块时钟的反应下界）**: 若评测器按块执行，块 $A_k$ 执行期间发生的环境变化（包括 `human_*` 扰动）在 $t_{k+1}$ 之前不可观察；任何仅使用 $t_k$ 及之前观测的策略，其反应延迟至少为 $T_a$（从事件发生到下一次可改变命令的边界），算法无法消除该下界。故降低 $T_a$ 提高反应性但提高推理/边界不连续成本，需在调试中用任务步分与延迟实测选值；且必须为块内可能提前完成或被打断设计 hold/保守轨迹。∎

**命题 52（阶段锚点量化误差）**: 若演示中阶段真实完成时刻 $\tau^*$ 与块网格边界相差 $\le T_a$，稳定窗口锚点误差由终端速度界 $v_{\max}$ 控制为 $\le v_{\max}e_b$；提前完成时多出的保持时长 $T_{hold}\in[0,T_a]$ 在 `L_hold` 约束下使末端稳定在 $\hat T_E^O$ 附近，终端误差不超过 $v_{\max}T_{hold}+\varepsilon_T$；若超过谓词容差 $\varepsilon$，则该样本应改用更小 $T_a$ 或选择更接近网格的中间锚点。∎

### 六、与最相关工作的差异定位

- **SparkVLA（2608.16172）**: 学“何时 Stop + 执行多长 action-prefix”，把 Stop 与长度统一排序；输出依赖离线偏好且没有显式 6D 目标锚点、没有重新验证已完成物理状态/恢复树。PACT 把 Stop 决策交给可审计的公开评分卡谓词与位姿账本，并把目标锚点显式条件化到块末；两者可组合（SparkVLA 的排序可作为 CheckTree 的一个先验，但 PACT 不依赖学习到 96% 的 Stop 头）。
- **SEAM/RTC/Legato/AAC**: 主要解决跨块平滑/延迟/自适应长度，不决定“当前处于任务哪一步、目标位姿是什么、阶段是否真的完成”。PACT 在块末锚点条件下训练，可兼容 SEAM/RTC 的平滑机制；把连续性作为次级正则而非主目标（见定义 173）。
- **LIT（2609.12641）**: 用演示 chunk 终端 SE(3) 末端位姿作条件并做 pose-supervised 视觉 latent interface；推理时并不需要显式目标。PACT 在推理时从 BT 获得目标锚点/残差，训练时锚点来自阶段挖掘，还在损失中加入提前完成 hold 与块边界恢复。
- **Metric-VLA（2611.37830）/OpenSPM（2606.29936）**: Metric-VLA 将当前/目标对象位姿 token 喂给 action expert，并用 CAD-free tracker + 夹爪运动学 IMM 在块间更新；OpenSPM 用对象锚定姿态记忆 + 小 flow-matching expert + terminal residual refinement。PACT 直接借用“IMM 融合视觉+夹爪运动学”和“相对锚点”的可行性证据，但定位差异是：① 公开 32 任务评分步骤编译成可回退行为树（多阶段、多物体、human 扰动）；② 固定 `T_a` 的锚点量化/终态 hold/块边界三值验证；③ 无深度场景下头双目三角化 + 抓握锚定；④ 将恢复与多对象排序显式纳入步骤分预算。若论文/实现表明这些组合已被覆盖，则应吸收其模块并进一步把重点退到公开评分树与块时钟对齐上。
- **CABTO/Video-to-BT/VersualRL/IDB PyTrees**: 前者解决 BT 生成/接地/语言修正，IDB 展示真实机器人必须用 evaluator 停止学习策略；PACT 不是重新发明 BT 规划器，而是把 BT 节点绑定到可执行的分块技能、6D 位姿信念与块边界结果，且目标是最小化 UniBot 固定接口下的步骤分损失。
- **Self-Recovering BT（IEEE 11813803）**: 在 10Hz 以 FoundationPose + 力/夹爪不变量驱动 BT，平台 Indy7；PACT 面向无力矩/块边界评测，用三值位姿谓词、抓握刚体锚定与分数预算恢复，反应频率受 $T_a$ 物理限制（命题 51），不宣称 10Hz 恢复。
- **RGB-only 6D 位姿基线（B2TFPose/G6D/F2G-Pose/PANY/Object Pose Transformer）**: B2TFPose 依赖 CAD、G6D/F2G-Pose 依赖 RGB-D，不直接满足 UniBot API；PANY 的 model-free 多视角思路与 Object Pose Transformer 的 RGB-only 相对/类别位姿可作 PoseLedger 的候选实现；PACT 的增量不只在估计器，而在用抓握锚定与不确定度直接驱动 BT 决策。

### 七、实验设计

1. **ScoreTree 覆盖与正确性**：32 任务×5–10 条官方演示人工抽检阶段边界/谓词；指标：边界时间 F1、阶段顺序匹配、谓词与人工标注一致率、各步实例绑定正确率。目标边界 F1≥0.85、谓词误判率可校准。
2. **PoseLedger 位姿与不确定度**：在官方数据上用多视角重投影 + 人工抽检标注构建验证集；对比 {纯 RGB 2D 跟踪, +头双目度量, +腕部手眼, +抓握刚体锚定/IMM, +不确定度校准}。指标：平移/旋转误差、ADD-S、可信集覆盖率、滑移检测 P/R、遮挡/反光/未见物体/线缆等分层结果、单次更新时间；目标近场抓握平移误差约厘米级、旋转数度级（具体以实测为准），且可信集名义覆盖与实际覆盖匹配。
3. **AnchorChunk 消融**：在相同动作骨干（建议从官方 33k 演示训练的统一多任务 BC/flow 策略起步）上比较：base / +目标位姿条件 / +endpoint loss / +hold / +continuity / +T_a 扫描。指标：成功率、官方步骤分、块末锚点残差、hold 时长、动作 jerk/边界不连续、p50/p95 `get_action` 延迟。假设：长程接触富任务获得 +5~10 成功率或 +8~12 步骤分提升（以真实调试/计分运行为准，不虚构实测）。
4. **CheckTree 恢复与扰动压力**：树开/关、三值判定 vs 二值阈值、无不确定度门控、无恢复预算、禁用重验已完成谓词五组；利用 `human_*` 说明在本地/单任务不计分调试构造移动目标、重新打开已关物、抽走目标、改变传送带时机；指标：步骤完成率、恢复成功/耗时、误放弃率、假 pass 率、超时。
5. **$T_a$ 与块对齐**：用 PhaseMine 在 $T_a\in\{4,8,16,32\}$（或与实际控制频率匹配）统计阶段端点对齐率、hold 比例、跨块锚点误差；在离线/调试比较成功率、步骤分、反应延迟（命题 51/52）；选出兼顾延迟信誉与步骤分的值。
6. **多端口/信誉/接口**：用 `run_server.py`/`run_client.py` + ExampleEnv 验证 metadata、token、shape、dtype、动作有限值；N 端口并发测 `reset` 隔离、共享后端请求隔离、延迟均值/方差、动作统计异常；输出 CertV11-PACT 日志样本，对齐 README §6 的延迟与统计信誉要求。

### 八、风险登记 R536–R550（继承 U54 中仍适用的风险，新增如下）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R536 位姿误差/对称/遮挡/透明反光 | 谓词误判、错误推进 | 高 | 多视角一致性 + SE(3) 多假设 + 可信半径 + 主动视角；透明/线缆/变形体走降级谓词 |
| R537 标定漂移/评测标定非默认 G1-D | 几何与手眼全链偏移 | 中高 | 启动自检（夹爪/平面/重投影）+ 多视角交叉 + 在线不确定度膨胀 + 超限回退 |
| R538 未见物体/无 CAD/非刚体/流体 | 6D 刚体假设失效 | 高 | model-free 相对位姿 + 多视角重建；抓握锚定仅限刚体；变形/流体用容器/液面/视觉谓词 |
| R539 固定 T_a 与阶段时长错配/块内提前完成 | 提前完成被剩余动作破坏或浪费时间 | 中 | 终态 hold 训练 + 锚点窗口/中间锚点 + T_a 扫描 + 安全速度/夹爪包络 |
| R540 评测调用节奏未知（块 vs 逐拍） | 策略错误假设块内反馈或延迟 | 中 | 每次调用只依赖最新观测；兼容两种节奏；本地/调试测试两种调用与尾部连续性 |
| R541 阶段谓词/锚点标签噪声 | 树误判、训练错误锚点 | 高 | 公开评分卡模板 + 人工抽检 + 多视角/刚体过滤 + 留出校准；unknown 不硬切换 |
| R542 恢复死循环/预算耗尽/实例绑定错 | 时间浪费、错拿物体、丢步骤分 | 中 | 重试上限 + 分数权重预算 + 实例 mask/位姿绑定 + 放弃并换下一对象 |
| R543 human 扰动撤销已完成阶段 | 历史进度与物理状态不符 | 中 | 每块边界重验已完成谓词，支持进度回退/重做；不将 $\Phi$ 当单调计数 |
| R544 策略记住轨迹而非目标/过拟合锚点 | 新布局/未见物体泛化差 | 高 | 相对锚点/残差条件 + 锚点随机化 + 冻结 backbone/多任务混合 + held-out 评估 |
| R545 四路 RGB/位姿/VLA 延迟尖峰 | §6 信誉与实时性受损 | 中 | 缓存/异步、只更新活动目标+关键视角、TensorRT/量化、延迟降级与 p95 预算 |
| R546 无力矩/触觉：插入、锁、拉链、线缆卡阻不可见 | 阶段真实成败无法感知 | 中高 | 视觉/状态阶段谓词、小步柔顺运动、块边界多迹象确认、回退基础 VLA |
| R547 规则合规/单模型限制未知 | 模块化架构被判定违规或接口不合规 | 中 | 单 Policy 类封装、严格遵循 metadata/token/action，不新增通信/传感；规则可读后复核 |
| R548 32 任务数据不均衡/灾难遗忘 | 部分任务/阶段退化 | 中 | 任务/阶段分层均衡采样、LoRA/适配器、官方数据回放与分层评估 |
| R549 N 端口并发状态串扰/延迟叠加 | episode 间污染、超时 | 低中 | 每端口独立状态与 reset；Approach 1 独立进程或 Approach 2 显式请求隔离 |
| R550 **最大风险：位姿/BT 系统性“假确定”** | 标定偏差/过度自信使 pass 判错；BT 合法地推进错误阶段并拒绝恢复，块内开环放大损失，同时日志完整看似可信 | **中高** | 可信集用独立人工/仿真校准；现场标定自检与多视角交叉；unknown 阈值保守；位姿噪声压力测试；保留无位姿 fallback；CertV11 仅作审计不作正确性证明；按 R536–R543 逐项监控 |

**风险累计 vs U47 → … → U54 → U55**：
- **U54→U55**: 虚拟力矩孪生+三源标签铸造+覆盖/投毒证书 → **公开评分卡对齐的块边界任务树 × 标定接地抓握锚定 6D 位姿 × 位姿锚定动作块 × 三值验证/恢复**；从“证明证据来源”推进到“在固定块时钟内把证据变成可验证的步骤推进与恢复”。
- **保留/修剪**: 去掉了 TwinResidualObserver / LabelFoundry / LabelProvenanceLedger / InfoValueAnnotator / ChunkTwinShield / CertV10 的运行时重装备，保留并强化多视角几何、块级安全与可审计的精神；把 33k 演示从“三源铸造标签”转为“阶段/锚点弱监督挖掘”。
- **下一步若灵感词给出**：若出现「强化学习/世界模型/触觉」，可把 CheckTree 的恢复策略做成离线 RL/CMDP，或将抓握锚定扩展为接触残差学习；若出现「联邦/多智能体」，再回到 U54 剪掉的数据治理层做赛后附录。

**最值得押注（一句话）**: 押注「**PACT：姿态锚定的分块行为树（ScoreTree × PoseLedger × AnchorChunk × CheckTree）**」——它把官方 32 任务的公开 2–5 步评分卡直接变成块边界可验证/可恢复的锚点，用公开标定 + 四路 RGB 位姿 + 抓握运动学锚定应对无力矩/无深度约束，并原生适配固定 `action_chunk_size`，在不新增传感器、不改接口的前提下同时攻击长程顺序、几何精度、跨块不连续与中途扰动四类失败。
<!-- ARTIFACT:END -->
