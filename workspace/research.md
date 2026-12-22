# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：可解释性 / 自主导航）· UniBot 迭代轮（接续状态文件 v3）

> 检索日期：2026-12-22。状态文件已有 v3（灵感词：跌倒恢复 / 运动控制 / 需求洞察；主轴 H1 LIFELINE / H2 MOTION-CONTACT / H3 FALL-GUARD，G1–G7 已按证据修剪）。本轮不推倒重来：先补“可解释性/诊断”与“导航/重定位”的硬事实，再把两个新词拧成 **H1-X BEACON**（可解释进度定位 × 任务空间恢复导航），H2 保留并接入诊断/重锚定，H3 扩展“字面自主导航”条件性核查；G1–G7 按本轮证据微调。核心转向：v3 的 LIFELINE 解决“检测倒退并重试”，v4 要解决**“为什么坏了、坏在哪一步、该拉哪个因果拉杆、如何在 180s 内导航回可恢复状态”**。

## 1. 本轮核实（增量事实，除标注外均于 2026-12-22 检索；来源见产物区 §0）

- **VLA 可解释性已有系统工具，但偏离线诊断**：VLA-Trace（EMNLP 2026）用跨模态/checkpoint CKA、attention knockout、rollout 行为探针分析 π0.5 与 OpenVLA，发现不同模型的多模态路由与层依赖不同，且**细粒度语义跟随仍弱**；Embodied Interpretability（arXiv 2605.00321）提出干预式视觉—动作归因 ISS 与“干扰质量比”NMR，NMR 可预测泛化，但 ISS 需多次前向/反向且依赖分割掩码，**只能离线诊断，不能在线**；Do VLAs Understand Instructions?（arXiv 2610.10178）发现 π0.5/GR00T N1.7 对同义改写/不存在物体较不敏感，却对**空指令/方向词**高度敏感，且 attribution patching 的可靠性随模型而异。
- **关键机理：VLA 动作程序“绑死”在绝对工作空间坐标**：Not All Features Are Created Equal（arXiv 2603.19233，6 模型、80M–7B、420k+ rollouts）用跨任务激活注入证明：向 action expert 注入任务 A 的激活后，π0.5 在 99.6%（n=1968）回合复现 A 的轨迹；篮子左移 5cm 就会把罐头掉下桌；真实 UR10e 上定向注入 26/26、18/26 复现源任务，**源物体平移 10–15cm 后 50/50 次仍去记录坐标**；目标选择与动作生成在 VLM/expert 通路可分离，视觉够用时语言被降权；SAE 池化方式依架构而异。当 Instructions Retrieve Trajectories（arXiv 2609.39971）的 swapped+shifted 探针显示，模型会追“占据源坐标槽位”的物体，而非指令命名的物体——**这直接解释了 v3 中人为撤销/移动容器/移动支撑为何让 31.6% 成功率雪崩，并给出比“换个 prompt 再试”更因果的拉杆：几何重锚定**。
- **可解释失败预警可早于不可恢复点**：Do VLAs Know They Will Fail?（arXiv 2610.32208，Rogers/Lin/Brown，OpenVLA-7B + LIBERO-10，500 rollouts）用 TopK SAE 与原始激活预测最终失败；定义可恢复率与 point of no return（PNR），在 PNR 之前 SAE 预测 AUROC 0.71（原始激活 0.65）；τ=0.5/0.7/0.9 对应误报 64%/25%/14%、可行动检出 88%/55%/33%、中位提前量 190/160/70 步；单个 SAE 特征可定位“卡住/搬运”等行为（VLM 自动描述在留出片段 AUROC 0.76 vs 打乱 0.58）。**限制**：仅 OpenVLA/LIBERO/仿真、离线可恢复率估计昂贵、4 分支估计粗、跨本体未验证。→ 作为 T2 辅助信号，不能单独触发重试。
- **执行期物体移动是独立失败模式，且有训练-free 的几何重锚定**：MOVE/AdaVLA（IEEE IoT J 2026）指出既有鲁棒性评测几乎都是“执行前扰动”，而**执行中目标移动**使首帧空间假设失效；Don't Retrain, Re-Frame（arXiv 2612.22954）提出冻结 VLA 外的 kinematic re-anchoring：System 2 每回合只给被操作物/目标相对示范位置的偏移，wrapper 把状态/图像映射回训练帧再把动作映回，pi0.5 在 LIBERO-PRO 纯位置平移 7–28cm 上从 335→713/750（95%），官方协议 269→≥1151/2000，5mm 偏移误差无显著损失，每步延迟 <1%；用真实图像/无 LLM 也可行。**但** UniBot 是否可获相机内参/外参、桌面坐标与物体位姿需 W1 核实，且映射动作需运动学支持。
- **恢复/故障诊断文献把 v3 的 H1 直接推成“诊断—回滚—验证”闭环**：VLA-FixBench/FaultEval（PMLR v306，2026-09）构建感知/规划/控制故障数据集，用 20 个 VLM 评测并定义临时定位 TLA（Fault Onset Time=FOT、Rollback Initiation Time=RIT）；**回滚到中间执行步比任务级重启在仿真平均高 8.3pp**，理想人类反馈闭环在 LIBERO +13pp、真机 +35pp；但静态 VLM 诊断不能可靠迁移真机。Recova（arXiv 2610.01178）把恢复作为独立目标，用自然语言恢复指令 z 复用恢复技能（restorative/enabling/adaptive），monitor→detect→decide→verify；4 轮 DAgger 后任务策略完成率 12.5%→85.7%，人类接管率 87.5%→0%，连续两次干预后直接人工示范。CarryOn（arXiv 2610.21453）的 Judge 检测子任务失败后调用恢复技能库（观察→抓取→夹持宽度保持检查→stand-off 位姿→恢复/回到失败前位姿）。On-Demand Human Assistance（arXiv 2603.28156）补充远程人工+反馈重规划。→ v4 H1-X 应吸收“中间回滚、FOT/RIT、恢复技能分类、恢复后验证、连续失败升级”，并把“解释”落到可验证的干预上。
- **自主导航锚点（主要是移动操作，不是 UniBot 桌面任务）**：Nav4Manip（arXiv 2611.34655v2）指出导航终点对下游操作不够精确、导航与操作需双向共演化，报告 R2R SR@3 60.03/SPL@3 56.79、仿真 SR@0.6 71.7% 与端到端成功 48.15%、真机 Galbot G3 每半径 8/10 导航成功、7/10 操作完成、导航时延 14s；3D-IC（PMLR v306）用共享 3D 特征图把导航与操作链接成 interaction chains 并滚动重规划；DiffusionAnything（arXiv 2603.26322）仅 RGB、2.0GB、10Hz，统一米级导航与厘米级预抓取（自主目标导航 100%、0.29m；预抓取 70.6%、4.71cm）；EXAONE-VLA（MDPI 2026）用语义拓扑图+分层 LLM，180 试次平均端到端 80%；EdgeFlow-VLA（IROS 2026）做轻量实时全身移动操作。**UniBot 32 任务仍是固定桌面操作；`pivot[7]`/`lower_body[15]` 语义与基座/双腿可控性未核实**。→ 字面导航只作 H3 条件性核查；真正可迁移的是**任务状态空间导航**：定位、地图、重定位（kidnapped robot=人为撤销/移动物体）、里程计漂移（进度账本漂移/跟踪误差）、代价地图（时间/接触/人手/可信度）、滚动时域恢复规划、回到可恢复检查点（loop closure）。
- **不变事实**：32 任务 / 94 官方 scoring steps；至少 8 任务 10 条 human 笔记明确撤销进度，另有 T08/T11/T25/T29 容器/支撑移动（合计约 12/32 任务受物体移动类干扰）；TabTabTab 真实锚点成功率 31.6%、平均进度 52.1、失败回合均约 30 进度；排行榜 JSON 仍为占位；公开接口无 IMU/深度/力矩/显式解释输出通道；`action_chunk_size=T_a` 固定、chunk 内盲执行；可信度看时延波动与动作统计规律。

## 2. 两个灵感词的语义展开（先直觉，再严谨定义）与碰撞

### 2.1 可解释性

- **【直觉】** 不是“事后写一段看似合理的理由”，而是三件事：① 在机器人把局面弄到不可恢复之前，能从内部/外部信号看出“它要失败了/它根本没在看被移动的物体”；② 每一条自动重试/回滚都有可审计的因果依据（哪个证据、哪种故障、拉哪个拉杆、预期收益多少）；③ 解释必须能被干预验证——按解释去拉那个拉杆，成功率真的变高，否则只是合理化。
- **【严谨定义】** 对时刻 t 的历史 h_t 与候选干预集合 E（重提示、重抓、回滚到步 k、yield、重锚定、换臂、重新定位容器等），诊断输出 D_t = (b_t, f_t, ê_t, c_t)：b_t 为状态/进度信念，f_t 为故障类（撤销/物体位移/空间坐标失配/接触卡滞/夹爪故障/静默停滞），ê_t = argmin_{e∈E} |e| 满足 P(success | do(e), h_t) − P(success | h_t) ≥ δ 且置信 ≥ κ，c_t 为证据/置信/反事实记录。**忠实性（faithfulness）** 用真实干预后验成功率变化与预测变化的一致性检验（干预一致率、校准误差）；**可行动性** 用 PNR 前的检出率/提前量、误报率、触发后恢复增益；**成本** 用在线延迟、显存、人工标注。在线关键路径只用 T1 符号/运动学证据（步骤谓词、指令-实现跟踪误差、夹爪命令-实际开度、停滞时长、时延/动作统计）；T2 学习探针（隐藏状态线性探针/失败头，异步、带滞后、需校准）只作辅助证据；T3 离线因果解释（SAE 特征、激活替换/ knockout、ISS/NMR、关键时段定位）只用于失败矩阵、特征发现、backbone/checkpoint 选择与 T2 标签，不直接控制机器人。
- **边界**：SAE/探针证据目前来自 OpenVLA/LIBERO 仿真，UniBot G1 上未验证；解释可能不忠实、跨架构不同（SAE 池化依赖架构）、VLM 事后解释有语言偏见；不能因为“有解释”就降低对安全/预算的硬约束；协议无可回传的解释字段，解释仅内部日志/调试/训练数据。

### 2.2 自主导航

- **【直觉】** UniBot 是固定桌面任务，没有地图/激光/深度，也不确定能否驱动底座；但机器人真正“在导航”的是**94 个官方步骤构成的任务状态空间**：它要知道“我实际在哪个步骤/物体在哪/我夹住了吗”（定位），要知道“哪些路走不通/哪里是障碍/还剩多少油”（代价地图与 180s 预算），会在被人把物体挪走/撤销后“绑架”到新状态（ kidnapped robot → 重定位），会选下一条恢复路径而不是原地撞墙（滚动时域规划/前沿探索），恢复后要“回到已知可靠状态”并确认（loop closure）。字面移动底座是另一层，只在规则确认 `pivot`/双腿可控后才有意义；但导航的系统结构（定位—地图—重规划—预算—验证）可直接复用。
- **【严谨定义】** 定义任务空间恢复导航为 POMDP：隐状态 s_t = (步骤完成状态 d_t∈{0,1}^{94}、物体/容器位姿与状态 x_t、夹持状态 g_t、硬件/故障标志 f_t、剩余预算 τ_t)；信念 b_t(s)；地图 M = 官方步骤有向图/有序约束（94 步的谓词 P_j、权重 w_j、子任务提示 p_j、允许的恢复原语 R_j）∪ 几何重锚定变换 ∪ 恢复技能库 K；观测 o_t = 4 路相机 + 本体（EE/关节/夹爪）；动作 a_t =（内部子任务提示，基座 chunk，恢复原语 e∈E）；代价 J = α·耗时 + β·接触/碰撞/人手风险 + γ·步骤分损失 + η·动作统计可信度惩罚；策略为在信念上做滚动时域规划（有限深度/次数/墙钟预算），并维护：定位器 L(b_t | o_{1:t})（步骤谓词+本体+异步 VLM/探针）、里程计漂移监测（进度账本停滞、跟踪误差趋势、动作-实现不一致）、重定位触发（regressed/外部位移/长时间无进展）、前沿/候选恢复假设队列（继续/同法重试/回滚到中间步 k/重锚定/重抓/重定位容器/换臂/yield/停止，按期望进度增益/耗时/风险排序）、闭环验证（恢复后谓词复检才推进；恢复终点须能被基座策略从当前姿态继续——类比 Nav4Manip 的“导航终点必须适合操作”与 CarryOn 的 stand-off/恢复位姿）。评测指标：步骤定位准确率、重定位时延、闭环通过率、恢复后可由基座继续的成功率、单位时间进度、预算利用率、重规划频率、误触发率。
- **边界**：任务空间导航隐喻有过度设计风险；结构化只做 v0 所需（定位/候选/预算/验证），不上通用 POMDP 求解器；字面导航需规则确认，当前不投入；恢复终点的“可继续性”是新增硬约束，防止恢复到别扭姿态后基座继续失败。

### 2.3 碰撞：为什么两词必须合在一起

- **可解释性给导航提供地标与因果拉杆**：94 步谓词+本体是廉价地标；失败探针/SAE 特征/归因定位给出“何时/为何偏离”；尤其是坐标绑定机理直接指出“物体被挪动”时应该重锚定几何帧，而不是盲目重试。
- **导航给可解释性提供结构、预算与行动闭环**：解释若不能落到候选恢复动作、时间预算与回滚检查点上就只是日志；导航的代价地图/前沿/闭环把“故障诊断卡”变成可执行、可验证、有边界的计划。
- **合体**：H1-X **BEACON** = 可解释地标（Beacon/landmark）驱动的任务状态定位 + 恢复导航；每一步自动恢复都有“证据—故障—干预—预期—结果”的可审计记录，并被 180s 预算与 F12 可信度约束。反直觉决策：① 不在线跑大 SAE/VLM 解释器，关键路径只用毫秒级 T1 证据；② 不把“重试”当第一选择，先判断是否坐标失配/物体位移，能用几何重锚定/重定位解决的，不浪费重试；③ 回滚优先到**最近可恢复中间步**而非任务重启（VLA-FixBench 证据）；④ 恢复终点必须可被基座继续（可继续性约束）；⑤ 字面导航先不碰。

## 3. v3→v4 的深化与修剪

- **主轴升级**：**H1 LIFELINE → H1-X BEACON**：保留 v3 的 94 步进度账本/子任务 orchestrator/回滚重试/预算/夹爪故障检测；新增 ① X-Ray 诊断栈（T1 符号运动学证据 + T2 异步学习探针 + T3 离线因果解释/失败矩阵，解释必须干预可验证）；② Task-Space Navigator（步骤图地图、信念定位、 kidnapped/重定位、代价地图、滚动时域恢复规划、前沿候选、闭环验证、恢复终点可继续性）；③ 恢复技能学（restorative/enabling/adaptive，借 Recova/CarryOn），回滚用 FOT/RIT 与最近安全检查点；④ **Frame-Anchoring 适配器**（借 kinematic re-anchoring，针对物体/容器被移动/撤销造成的坐标失配，作为 H1-X 诊断触发、H2 执行层改动作的桥）。主押注仍是 H1-X，因为直接对应 20.5 进度差、约 12/32 受物体移动干扰任务和新证据的中间回滚/诊断增益。
- **H2 MOTION/CONTACT 编译器保留并升级**：v3 的 seam 平滑、限幅、跟踪误差力代理、回撤探测/微搜索/夹爪监测/安全壳不变；新增 ① 把跟踪误差/失败信号做**分类诊断**（接触卡滞 vs 空间坐标失配 vs 夹爪不跟随 vs 低通滞后）；② 接收 H1-X 的重锚定请求，在 chunk 数值层做帧变换/目标偏移映射（保持 `(T_a,*)` 合法，需校准与 A/B）；③ 用 T3/离线关键时段定位校准接触原语触发与阈值。
- **H3 FALL-GUARD 扩展但仍低优先**：除“底座/跌倒/`pivot`/`lower_body` 语义”外，加入“字面自主导航是否可能/被规则允许/是否有地图与深度”的 W1 核查；若允许底座运动，任务空间导航的代价地图/重定位可迁移到几何导航，但先做安全壳；默认 1 周 spike，不进入主收益表。
- **G1–G7 微调**：G1 GHOST 保留为执行底座（缓存/推测/并发，支撑 T2 异步与恢复重查询）；G2 yield/简化安全过滤保留，作为代价地图的人手/障碍项；G3 视觉前瞻保留可选，主要服务 T1/T2 的进度与回归验证（不再做 k 候选重排）；G4 sim gym 降级定位不变，新增“物体移动/遮挡/重锚定”受控机理实验，不把 sim 视觉策略迁移当真机收益；G5 冻结；G6 升格为“真机数据 + 94 步共享子任务词表 + 恢复技能指令 z + FOT/RIT 标注 + 可选失败/进度头/探针头”（Recova/FaultEval 证据），但 v0 不做重训；G7 升格为“100 集基准 + 诊断日志 + 早预警校准（误报 vs 可行动取舍）+ 恢复转化/闭环指标 + checkpoint 闭环选择 + 夹爪/故障监控”。
- **新增/冻结**：新增 T1/T2/T3 三层诊断（明确在线/离线边界）、Frame-Anchoring 适配器、任务空间导航器；冻结任何在线 SAE 特征引导/大规模解释器、字面 SLAM/移动底座、通用 POMDP 求解器；将 v3 的“仅回滚重试”升级为“诊断→选择因果拉杆→预算内导航→闭环验证”。

## 4. 新增待验证问题（进入下轮遗留）

- **可解释性**：所选 backbone（WALL-OSS-0.5 / MolmoAct2 / FLUX / π0.5）是否开放隐藏状态与权重以跑探针/SAE？T2 探针在 G1 真机 32 任务上的早预警 AUROC/误报/提前量？探针是否受运动阶段/夹爪动作混淆？如何用调试通道校准 τ 与多帧滞后？T3 的因果归因（activations/ISS）在真实多视角相机上是否可行、成本多少？解释的“干预一致率”如何离线/真机测？VLM 事后描述是否只是合理化（静态→真机差距）？
- **空间绑定与重锚定**：UniBot 的示范/策略是否也绝对坐标绑死？人为撤销/移动容器平均位移多大（5–30cm？）？相机内参/外参/桌面坐标/基座标定是否可得？能否从 4 路相机稳定估物体/容器 6D 位姿？`ee_pose_gripper_base` 与 joint 动作下重锚定如何映射（需 IK/运动学）？重锚定后的动作仍在合法工作空间与安全限幅内吗？重锚定是否比重新视觉伺服/重定位容器更稳？
- **任务空间导航**：94 步是否严格有序、是否允许重复撤销再完成重复计分、超时/失败后步骤分是否保留？停顿/等待/重试在 F12 动作统计中是否被判异常？恢复终点可继续性如何量化（基座策略在 stand-off 位姿的首 chunk 成功率/跟踪误差）？回滚到哪个中间检查点（最近谓词满足帧 vs 最近视觉稳定帧）？连续两次恢复失败后的升级策略（人工/停止/换臂）？
- **自主导航字面义**：`pivot[7]`/`lower_body[15]` 到底控制/观测什么？底座/双腿是否可动？评测是否会移动/推翻机器人？任务是否纯桌面？若底座可动，是否需地图/深度/避障？
- **数据/训练**：官方 33k 演示是否含失败/人为撤销/物体移动？错误/恢复数据能否从调试通道自采？RePO/ROVE/Recova 式恢复技能指令数据量需要多少？探针标签能否从 100 集基准自动生成？G6 何时值得开 8 卡训练？

## 5. 本轮最大风险（一句话）

**最大风险：可解释性探针/事后解释可能不忠实且跨本体不迁移，而“任务空间导航”隐喻易诱导过度设计，导致误触发恢复或额外推理/校准开销吃掉 180s；必须以毫秒级 T1 符号/运动学证据为关键路径、T2/T3 仅作异步辅助并先在调试通道校准，任何未通过干预验证的解释不得触发动作。**

## 6. 结论

**本轮最值得押注 H1-X「BEACON：以官方 94 步进度账本为地图、以可解释诊断（T1 符号/运动学 + 可选 T2 探针 + 离线 T3 因果解释）为地标、以任务空间恢复导航（重定位—代价地图—滚动重规划—中间回滚—闭环验证）为执行层」**：它把 v3 LIFELINE 的“检测—回滚—重试”补成“为什么坏—坏在哪—拉哪个因果拉杆—在 180s 内导航回可继续状态”，并用“VLA 动作程序绑死绝对坐标”的机理证据把人为撤销/移动容器类失败从盲目重试转为几何重锚定/重定位；H2 提供物理执行与重锚定使能，H3 与字面导航仅规则确认后条件性启动。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 参赛创新方案 v4 — RC-LIFELINE：VLM 校验的奖励契约 × 恢复式步骤编排 × 接触/运动编译器

> 检索日期：2026-12-22。本方案是灵感循环第 2 轮（灵感词：视觉语言模型 / 奖励设计）的产物，是 v3（LIFELINE × 接触/运动编译器 × 真实证据执行栈）的**演化**：v3 的事实基座 F1–F28 与协议边界保留；新增 F29–F35。核心转向：从 v3 的“快速谓词 + 可选异步 VLM 复核 + 经验式重试预算”升级为 **K1 VLM-GATE（校准、分层、可审计的步骤验证/解释器）** 与 **K2 REWARD-LEDGER（官方 94 步奖励契约 + 势能信用分配 + 恢复效用/VOI 调度）**，共同把 H1 升级为 **RC-LIFELINE**；H2 仍为物理使能层并新增“物理证据否决 VLM 假阳性”职责；H3 仍为条件性低优先。所有预期收益均为工程估计，以调试通道/100 集真机基准与离线审计实测为准。

## 0. 先给直觉解释，再给严谨定义

### 0.1 直觉解释（为什么不是“VLM 当奖励直接 RL”）

1. **视觉语言模型是“语义验收员”，不是“精密量表”**：新证据 F30/F31 显示 VLM 更适合做步骤完成验证器而非全局 0–100 进度回归；它在 near-miss（差一点成功）、同义改写、错物操作、物体移动但成功等场景会给出错误/不稳定分数，甚至翻转成功判定。把它当在线唯一进度计或奖励最大化目标，会被假阳性带偏并触发 reward hacking。
2. **奖励设计应先把“真实目标”写成契约**：官方 32 任务已有 94 个带权重与中文谓词的 scoring steps（F17），这就是天然的可审计奖励契约。用势函数 Φ=官方步骤进度做信用分配，可以保证“只有真正推进官方步骤的变化才得分”，不会奖励等待、空转、反复重试或保持姿态；恢复是否执行由期望增益减去时间/风险/不确定性成本决定，而不是拍脑袋固定重试次数。
3. **两者互补**：VLM 为官方谓词补上开放语义与遮挡/错物复核，奖励契约限制 VLM 只在高价值灰区被调用；H2 的指令-实测跟踪误差/夹爪偏差提供独立物理证据，对“看起来完成但物理上没完成”的 VLM 误判一票否决。最终是一个**模型无关的奖励契约驱动恢复执行外壳**，可叠在任意开源基座上。

### 0.2 严谨定义

- **官方步骤与势函数**：任务 t 的官方 steps 为 `j=1..n_t`，谓词 `P_j(o) ∈ {0,1}`、权重 `w_j`。定义
  `Φ_t(o) = 100 · Σ_j w_j P_j(o) / Σ_j w_j`（0–100）。
  若官方口径为整步/部分/终局累计/撤销重计等不同规则，W1 用调试通道校准确认，记为 `Φ_official`。
- **奖励契约（Reward Contract）**：
  `R_t = { (P_j, w_j, V_j, R_j, b_j, A_j) }_{j=1..n_t}`
  其中 `V_j` 为验证器组合（快速视觉/本体/H2 物理跟踪/VLM Gate/VLM Explain），`R_j` 为允许的恢复原语集，`b_j` 为单步恢复预算（次数 + 墙钟），`A_j` 为该步反作弊检查（near-miss、改写、错物、假完成、反复保持/空转）。
- **分层验证输出**：对步骤 j，验证器输出 `(p_j, conf_j)`，其中 `p_j∈[0,1]`（或离散 `done/regressed/stalled/fault/unknown`）。只有多帧 hysteresis 与多源一致后更新账本；VLM 默认仅在快速谓词/物理证据冲突或低置信时触发（灰区）。
- **可容许奖励代理（Admissible Proxy）**：代理 \hat R 相对官方步骤目标在审计集 A 上需满足：(i) 步骤判定 P/R/F1 与阈值误差低于门限；(ii) 同义改写下预测方差低于门限，且不翻转成功状态；(iii) 对错物/近失/假完成负样本的假阳性率低于门限；(iv) 用于在线决策时 VOI 为正。未通过者只可离线用于数据分析/伪标，不得在线触发恢复或做训练加权。
- **势能式奖励塑形（PBRS）**：内部奖励 `r' = r + γΦ(o') − Φ(o)`（Ng et al., 1999）；最优策略不变，但信用分配给真正推进官方步骤的变化。恢复/重试的“动作成本”用显式负项与硬预算表达，不靠塑形项。
- **恢复效用与价值信息（VOI）**：
  `U(π|b) = E_b[ΔΦ(π)] − λ_t·τ(π) − λ_r·Risk(π) − λ_a·1[attempt] − λ_conf·(1−conf)`；
  只有 `LCB(U) > 0` 且预算允许才执行。VLM 查询 `q` 仅当
  `VOI(q) = E[改善决策带来的 Φ 收益] − λ_q·Latency(q) > 0`
  时在关键路径/异步窗口调用；否则走快速谓词/缓存/小蒸馏探针。
- **反 reward hacking**：优化与选择目标锚定 `Φ_official` + 人工审计 + 物理证据，**禁止**直接最大化 VLM 标量分数；VLM Gate 需支持 `abstain/unknown`；对“看起来完成/错物/近失/重复保持”建专项对抗负例与监控。

## 1. 事实基座 v4（F1–F28 沿用 v3；F29–F35 为本轮新增或修订）

| # | 事实 | 来源 |
|---|---|---|
| F1–F16 | 同 v1/v3：32 任务 / 32000 演示 / 169h；5 类泛化 ×2、180s/次；排名 = 成功率 > 步骤分 > 提交时间、每日计分时段 + 调试通道；N 台 G1、8765 起 N 连续端口、并发 + 状态隔离；obs/action catalog 与 metadata；WebSocket+msgpack、JPEG(95, 4:4:4)；LeRobot v3.0；`action_chunk_size=T_a` 固定且 shape/dtype 严格；chunk 内盲执行；可信度看时延波动与动作统计规律；`obs_delta_indices` 历史堆叠；排行榜页面仍 Coming Soon 等 | v1/v3 产物区 §0 所列来源；本轮主体未变 |
| F17 | 官方 32 任务结构：12 Easy / 12 Medium / 8 Hard；共 **94 个 scoring steps**（2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个），每步有中文谓词与分值（如 30/30/40、25×4、50/50）；30/32 有人为干扰笔记，23/32 有未见物体笔记；至少 8 任务 10 条 human 笔记为“完成后撤销/移除”（T16×2、T17、T14、T10、T24×2、T27、T19、T12）；容器/支撑移动 T08/T11(h4)/T25(h4)/T29 等；T11 “底座”与 T25 “底座”语义待核实 | 32 个 `info.json`，示例 https://unibot.unitree.com/tasks_v2/pick_out_battery/info.json?v=2026-07 ；挑战赛页 |
| F18 | 真实公开评测（TabTabTab）：8 台 G1 并行 4h，每任务 10 次 ×180s、5 类泛化；**平均进度 52.1 / 成功率 31.6%**；19/32 至少成功一次，13 个只有部分进度；官方 32k 演示（团队记 33k） | TabTabTab 博客（2026-12-18）https://tabtabtab.ai/blog/unibot-challenge |
| F19 | TabTabTab 方法与数字：FLUX 3 Action WAM + 子任务提示 + Qwen3.5-9B LoRA orchestrator；选对下一步 93.7%、判完成 90%（早期 17%，会让机器人保持完成姿态 >1 分钟）；Pi0.5 整任务 0.19 progress/0 of 100 vs 子任务 0.76/31 of 100；sim replay 不迁移真机；仅真机数据、21 天/8 卡、100 集分辨 ~12pt（17% 单场景翻转；6pt 需 400 集） | 同上 |
| F20 | TabTabTab 服务/监控：FLUX 规划 32 步≈1s，只下发 16 步，每 0.5s 重询；实时监控发现右夹爪不跟随命令（SyringeWaterTransfer），报官方修复后重跑；最终提交 81k/128k 步 | 同上 |
| F21 | 排行榜 `leaderboard_data.json` 是占位（逐任务 step_score ≈ success_rate × 每模型常数，`generated_from: gen_leaderboard.py`），不得当真实榜单/调参目标 | https://unibot.unitree.com/leaderboard_data.json ；https://unibot.unitree.com/leaderboard.html （2026-12-22 复核） |
| F22 | 官方 obs/action catalog：4 路 480×640 相机；左右臂 7+7；EE 6+6；gripper 1+1；`lower_body` 15；language 标量；action 控制空间 joint/ee 互斥；**无 IMU/基座姿态、无 F/T 力/力矩**；`pivot[7]` 语义与双腿可控性待核实 | README §2/§3 + `example_env.py` |
| F23 | 宇树底层运动控制：`unitree_IL_lerobot` 的 `robot_arm_ik.py`（G1_29/G1_23 ArmIK，CasADi IK + smooth cost，`WeightedMovingFilter` length 14/10）；`xr_teleoperate` 的 `weighted_moving_filter.py`；低通滞后/接触滑移是 H2 依据 | GitHub `unitreerobotics/unitree_IL_lerobot`（2026-12-21 存档） |
| F24 | 恢复文献：RePO-VLA（arXiv 2605.09410，对抗成功 20→75%）；Backtrack（arXiv 2610.32941，冻结 VLA + 0.48–0.88% 参数失败头，回退重试）；Harness VLA（arXiv 2607.08448，冻结 VLA + 原语 + 记忆）；ROVE（arXiv 2606.17011，不完美人类干预 RL） | 见 v3 §0（2026-12-22 核实） |
| F25 | 运动/接触文献：SEAM（arXiv 2607.04609，chunk 边界 jerk −28%、不连续 −27%）；Boundary Fragility（arXiv 2611.35684，异步完成 41.4→90.6%、jam 恢复 35.0→88.3%）；Intent-guided Adaptive Stiffening（arXiv 2610.18386，无传感偏差识阻，52→90%） | 见 v3 §0（2026-12-22 核实） |
| F26 | 开源基座锚点：MolmoAct2（arXiv 2605.02881）、WALL-OSS-0.5（arXiv 2605.30877v2）、DreamZero（arXiv 2602.15922）、FLUX 3 Action、Pi0.5 等；不把任何单一基座写死 | 对应 arXiv/项目页（2026-12-22 核实） |
| F27 | 字面跌倒恢复：VIGOR/ROOF/RecoverFormer 显示 G1 在完整感知/全身控制下可行，但 UniBot 公开接口无 IMU/深度/全身控制，字面起身可行性待规则确认 | 见 v3 §0（2026-12-22 核实） |
| F28（推断） | 由 F20 与 30fps 数据反推 TabTabTab 实际 `T_a≈16、τ_ctrl≈33ms（30Hz）`；若动作频率不同则变化，必须调试通道实测 | 推断，待验证 |
| **F29** | **ProcVLM（过程锚定进度奖励）**：`arXiv:2605.08774`（2026-05-09，v2 2026-09-26）；按子任务结构分配进度预算、按子任务内视觉变化分配预算，reasoning-before-estimation；构建 ProcCorpus-60M（30 个具身数据集、60M 帧）与 ProcVQA，支持动作分割/未来规划/进度估计；证明程序化稠密奖励比终端标签/时间插值更有判别力 | https://arxiv.org/abs/2605.08774 （2026-12-22 核实） |
| **F30** | **RoboStep（Gate-VLM + Frame-VLM）**：`arXiv:2611.39097`（2026-11-28）；Frame-VLM 生成步骤局部稠密奖励，Gate-VLM 判断步骤切换；核心结论：**在线奖励中 VLM 更适合做步骤完成验证器，而非全局标量进度预测器**；全局进度难校准且历史依赖，按成功演示帧位置监督会把进度与时间耦合，对停滞/倒退/恢复监督弱 | https://arxiv.org/abs/2611.39097 （2026-12-22 核实） |
| **F31** | **VLM 奖励的四类系统性失效**：①Near-miss：`arXiv:2612.30279`（2026-12-18，ICLR 2027，4 个 LIBERO 套件 13 个判官），所有可用判官近失分辨显著弱于 gross failure；best-of-3 近失平均抹掉 30–61% 优势；物体移动但成功时判官给分反而更低；near-miss 微调不跨套件迁移。②Paraphrase fragility：`arXiv:2609.05401` RoboRMBench（2,390 真机轨迹、21,673 经校验改写），仅改写指令即可改变进度/翻转成功，规模与显式推理不能可靠修复，轨迹锚定监督训练的专用奖励模型稳定得多。③错物/假进度：`arXiv:2609.34484` ARS 指出多个基线给操作错误物体分配虚假进度，agentic 事件提案+验证可抑制（27B VLM，免奖励训练，支持混合质量离线数据训练）。④假阳性→hacking：Demo2Reward（RLJ 2026，3–10 条演示做测试时提示优化，核心是降假阳性）指出假阳性可导致严重 reward hacking；EMNLP 2026 Findings “Multimodal Reward Hacking”指出视觉证据仅在验证可靠时有效，关键词验证会引入新漏洞、VLM 语义验证可降低 hacking | https://arxiv.org/abs/2612.30279 ；https://arxiv.org/abs/2609.05401 ；https://arxiv.org/abs/2609.34484 ；https://rlj.cs.umass.edu/2026/papers/Paper12.pdf ；https://aclanthology.org/2026.findings-emnlp.980.pdf （2026-12-22 核实） |
| **F32** | **LRM（Large Reward Models）**：`arXiv:2603.16065`（2026-03-17，v3 2026-09-30）把基础 VLM 专化为帧级奖励器，提供 progress / task completion / temporal contrastive 三接口；在长程操作 PPO 精化中 progress 奖励是最强非特权在线信号；4 个真机任务×2 平台用 progress 做 progress-weighted BC 全部优于 SFT | https://arxiv.org/abs/2603.16065 （2026-12-22 核实） |
| **F33** | **零样本/免训练路线**：TOPReward（`arXiv:2602.19313`）用 VLM 内部 token 概率而非生成数字，免训练且对指令敏感，ManiRewardBench 130 个真机任务×4 平台；D&A（`arXiv:2611.03622`）先描述场景动力学再按显式评分细则评估，缓解确认偏误、校准零样本部分进度；Grana（`arXiv:2611.24926`）用开放词表子任务进度 + 前置已完成步骤信用估计整任务进度 | 对应 arXiv（2026-12-22 核实） |
| **F34** | **VLM 判官抑 hacking + 蒸馏小判官**：NeurIPS 2026 “Vision-Language Judges Prevent Reward Hacking in Robot Manipulation RL”；3 个 VLA 会 reward hack 的环境；oracle 判官小惩罚可接近强惩罚效果且误伤诚实行时成本低；VLM 判官用分数替代二值、给上下文与工具可提升；用前沿判官裁决蒸馏小任务专用判官/开放权重 VLM/probes，成本降 >100× 且接近最强判官 | https://neurips.cc/virtual/2026/loc/paris/162911 （2026-12-22 核实） |
| **F35（推断）** | 在线时延/可信度约束：F12+F28（T_a≈16、τ_ctrl≈33ms、每 0.5s 重询）意味着 27B VLM 难以在 N 端口/0.5s 窗口内每步在线跑；K1 必须默认快速谓词优先 + 灰区/异步 VLM + 小蒸馏探针日常值守；必须调试通道实测 get_action 间隔 EMA、VLM 耗时与 N 端口吞吐，并确认额外视觉推理不影响计分/可信度 | 推断，依据 F12/F20/F28/F34；待验证 |

## 2. 需求洞察与失败分类 v4

### 2.1 三类利益方与 v4 新约束

| 利益方 | 真实需求 | 第 2 轮新增约束 |
|---|---|---|
| 赛事方/评测 | 可信、可复现、时延平滑、动作良构、人机安全；成功率>步骤分 | VLM/审计必须异步/缓存/灰区，不能让时延波动或动作统计异常触发 F12；不修改协议动作键/T_a/shape |
| 参赛团队 | 低方差迭代、算力有限、公开数据可用、100 集才能分辨 12pt | 不训练大基座、不做全量 VLM 在线打分；先建离线审计集与奖励契约，再调试通道 A/B；优先 progress-weighted BC 而非昂贵 RL |
| 终端用户/部署 | 最后一公里可靠、受扰可恢复、不碰倒/不摔物 | 恢复触发须有置信下界与预算；不能为追 VLM 分数而空转/反复试；失败可解释、可优雅停止 |

### 2.2 失败分类 v4（在 v3 A–G 上新增 H–J）

| 类别 | 证据 | 主模块 |
|---|---|---|
| A. 最后一步接触/插入/对齐失败 | F17 8 Hard；F25；TabTabTab 13/32 只有部分进度 | H2 + RC-LIFELINE 触发 |
| B. 人为撤销/容器移位（undo/移动支撑） | F17 10 条 undo/8 任务；T08/T11/T25/T29 | K1 回归验证 + K2 恢复效用 + H1 回滚 |
| C. 静默停滞/完成判定失败/保持姿态 | F19 早期完成判定 17%、保持完成姿态 >1 分钟 | K2 停滞/ROI + K1 Gate + H1 |
| D. Chunk 边界不连续/低通滞后/接触振荡 | F23/F25 | H2 seam/滞后补偿 |
| E. 硬件静默故障（夹爪不跟随） | F20 右夹爪事故 | K1 物理偏差 + H1/G7 监控 |
| F. 机器人底座受扰/字面跌倒 | F17 底座语义未定；F22 无 IMU/深度；F27 | H3 条件性；H2 安全壳 |
| G. 评测方差/噪声/选点错误 | F19 17% 翻转、100 集基准 | G7 100 集基准 + 奖励审计 |
| **H. VLM 奖励代理失效（near-miss/改写/错物/遮挡/假完成）** | F30/F31/F33；F31 近失抹掉 30–61% 优势、改写翻转、错物虚假进度 | K1 审计/校准/分层验证/abstain + 物理否决 |
| **I. 恢复奖励滥用/Goodhart（空转/重试循环/保持姿态/伪完成）** | F31 假阳性→hacking；F34 VLM 判官防 hacking | K2 奖励契约 + PBRS + 恢复效用 + 硬预算 + 反作弊探针 |
| **J. 奖励规格与官方口径不一致（整步/部分、撤销重计、步骤顺序）** | F17 官方谓词/权重；v3 待核实问题 | W1 规则/调试通道核实 + 奖励契约版本化 + 保守回退 |

### 2.3 定量空间（沿用 v3 并补奖励视角）

由 F18：平均进度 52.1、成功率 31.6%，失败回合平均进度 ≈ `(52.1 − 31.6)/(1−0.316) ≈ 30.0`（0–100）。可恢复失败比例 `r_fail` 与恢复成功率 `r_rec` 给出 `ΔSuccess ≈ (1−0.316)·r_fail·r_rec`：保守 (10%,30%) +2.1pp、基准 (20%,50%) +6.8pp、乐观 (30%,60%) +12.3pp；步骤分回收约 +3~20pt。v4 的新增收益来自：**K1/K2 提高恢复触发精度与预算效率**（减少误触发和无效重试），以及 **G6 进度加权 BC/数据筛选**（F32 真机提升证据）；但 VLM 假阳性若不受控会给恢复与加权 BC 引入反向收益，因此审计门控是前提。

## 3. 创新点清单 v4（K1/K2 新增，H1 升级，H2/H3 与 G1–G7 修订）

| ID | 名称 | 变化 | 核心依据 | 预期收益 | 资源 |
|---|---|---|---|---|---|
| **K1** | **VLM-GATE：分层校准步骤验证/解释器** | **新增，本轮共同主轴** | F30 步骤验证器优于全局标量；F31 四类失效；F33 零样本/免训练基线；F34 小蒸馏判官 >100× 降本 | 提升进度/回归判定精度与可解释性；降低误触发；离线标注与恢复选择 +2~5pt | 2 人 × 2–3 周；1 卡离线；在线小探针/缓存 |
| **K2** | **REWARD-LEDGER：官方步骤奖励契约 + 恢复效用** | **新增，本轮共同主轴** | F17 94 步权重；F29/F30 过程化奖励；F32 progress-weighted BC；F34 反 hack | 把奖励规格转为决策：减少无效重试/停滞，步骤分 +3~12pt，成功率 +2~7pp（与 H1 合并计） | 1–2 人 × 2 周，CPU/规则为主 |
| H1 | LIFELINE 恢复式步骤编排（v2） | 升级：由 K1/K2 提供验证与效用；保留回滚/重试/undo/fault/预算 | v3 F17/F18/F19/F24；v4 K1/K2 | 执行层兑现恢复收益 | 2–3 人 × 3–4 周（与 K 合并） |
| H2 | MOTION/CONTACT 编译器 | 保留；新增“物理证据否决 VLM 假阳性” | F22/F23/F25；F20 夹爪 | 接触子集 +2~5pt，总体 +1~3pt；提高 K1 精度 | 1–2 人 × 3 周 |
| H3 | FALL-GUARD 字面防跌倒 | 保留，条件性低优先 | F22/F27 | 尾部风险/规则合规 | 1 周 spike（仅规则确认后） |
| G1 | GHOST 缓存/推测执行底座 | 保留（降为底座） | F10/F11/F12/F20/F28 | p50 时延/动作步速率；支撑 H1/K1 异步 | 2 卡推理，1–2 人周 |
| G2 | 人手 yield + 轻量安全过滤 | 保留 | F17/F12 | 安全 +1~2pt | 1 人周 |
| G4 | 接触/恢复 sim gym | 保留（只做机理/近失负例） | F19 sim 不迁移；F25 | 给 H2/K1 提供受控近失/恢复参数 | 1 人 × 1 周，少量 GPU |
| G5 | 类别级资产库 | 冻结/后置 | F18 真机数据足够 | 0（释放资源） | 0 |
| G6 | 子任务/奖励感知训练 | **重定义**：优先进度加权 BC + 步骤标注/错误物/近失数据筛选；可选小失败/进度头 | F32 真机 progress-weighted BC；F31 需硬负例；F19 训练成本 | 若 backbone/算力允许 +2~5pt；否则作为数据筛选手段 | 可选 8 卡真机微调；v0 不做 |
| G7 | 100 集评测 + 舰队监控 + 奖励审计 | 升格；新增 near-miss/paraphrase/wrong-object 审计与 VLM 监控 | F19/F20/F31/F34 | 防 hacking、防误判、复利 | 调试通道 + 监控/审计开发 |

### 3.1 K1 VLM-GATE：分层校准的步骤验证/解释器

- **动机**：v3 的 H1 把 VLM 只写成“低频/低置信复核”，未给出验证器架构、校准标准与失效防护；F30 表明 VLM 最适合做步骤完成 Gate，F31 表明直接用 VLM 标量/near-miss/改写/错物会出错，F34 表明小蒸馏判官可低成本在线值守。
- **核心设计**：
  1. **三层验证**：L0 快速谓词（颜色/位置/规则/本体状态/夹爪开合）；L1 小蒸馏探针（从前沿 VLM 判官/人工标签蒸馏的步骤 Gate/回归分类器，<0.5s，可多视角）；L2 VLM Gate/Explain（结构化输出：`step_done`, `regressed`, `wrong_object`, `evidence`, `confidence`, `abstain`，多视角/时序对比/局部裁剪放大）。默认 L0→L1；只有灰区/冲突/低置信才 L2（VOI 门控异步）。
  2. **结构化输出与描述-评估解耦**：采用 D&A/ProcVLM 式先描述场景状态/剩余原子动作再判步骤（或采用 TOPReward 的 token 概率作为特征），不要求 VLM 直接自由生成 0–100 连续分；Gate 只判当前官方步骤谓词是否满足/是否倒退。
  3. **多源融合与 hysteresis**：快速谓词、L1/L2、H2 物理跟踪（指令 vs 实际 EE/关节/夹爪）、多相机视角；连续 K_ON 帧满足才置 done，连续 K_OFF 帧不满足才置 regressed；置信度低/视角遮挡时 abstain，不用 VLM 单独触发回滚。
  4. **校准与审计集**：从 33k 真机演示抽 94 步完成帧/边界，人工小样本校验；构造 UniBot 专项负例：near-miss（插头未坐实、拉链 90%、盖子未扣实、电池抓偏）、错物（抓错物体/放错盒）、改写（同义/语序/中英/动作表述）、移动但成功、假完成保持姿态、人工 undo/容器移位；指标：步骤 P/R/F1、near-miss 准确率、改写方差/翻转率、错物 FP、ECE/置信-准确、abstain 覆盖率、延迟 p50/p99。
  5. **在线值守与降级**：L1 探针+缓存值守；L2 异步/关键帧；若 VLM 超时/不可用，降级到 L0+L1+物理证据并保守 abstain；对 LIFELINE 恢复触发设置信下界与多帧确认；KN 预算内可回退。
  6. **角色分工**：Gate 判步骤完成/倒退；Explain 输出失败原因供恢复原语选择（抓偏/接触卡滞/被手拿走/错物）；离线标注用于 G6 数据筛选与奖励加权 BC；奖励审计用 VLM 判官查 hacking 与 near-miss（F34）。
- **差异**：对比 F30 RoboStep（训练时用 Frame/Gate-VLM 生成在线奖励；我们模型无关、不训练大基座、以官方 94 步契约+离线审计+小探针为主）；对比 ProcVLM/LRM/TOPReward/D&A（它们多为训练/离线奖励模型或全局进度；我们只用其思想/作候选基线，不把标量奖励作为在线最大化目标）；对比 ARS（离线轨迹审核；我们用于离线伪标+审计并蒸馏小探针）；对比 TabTabTab orchestrator（他们只有选下一步/判完成，我们用分层验证+回归/近失/错物防护+效用调度）。
- **可行性**：中-高。离线标注与审计可先用现成 VLM+人工小样本；L1 探针可用小模型/probe 低成本蒸馏（F34 >100× 降本）；在线 L0/L1 CPU/小 GPU 即可，L2 低频异步。难点是 UniBot 近失/错物负例需要自采（官方演示多为成功轨迹），以及 VLM 与物理证据的融合阈值需调试通道校准。
- **资源**：2 人 × 2–3 周；1 卡离线推理/小探针训练；调试机时。
- **落地步骤**：① W1 建 94 步 schema 与审计集骨架（先 8 Hard+undo 任务）；② W2 抽 33k 真机演示完成帧/边界、人工小样本标注、测 2–3 个候选 VLM/TOPReward/D&A 的 P/R/校准/延迟；③ W3 构造 near-miss/改写/错物负例、蒸馏 L1 探针、VOI/缓存/降级；④ W4 与 K2/H1 联调并跑调试通道 A/B。
- **风险与缓解**：VLM 近失/改写/错物误判 → 专项审计门控 + 多视角/时序 + 物理否决 + abstain，不达标不上线；VLM 延迟拖垮 0.5s 窗口 → 默认 L0/L1+异步，L2 仅高 VOI；训练小探针数据偏差 → 人工抽检+多任务留出验证+改写增强；误触发恢复 → 置信下界+多帧+预算；额外推理影响可信度 → 调试通道实测，保留纯 L0/L1 回退。

### 3.2 K2 REWARD-LEDGER：官方步骤奖励契约与恢复效用

- **动机**：官方 94 步已定义每任务 2–5 个带权谓词（F17），但 v3 主要把步骤分当“监控/评测指标”，没有正式用作信用分配与恢复决策目标；F29/F30 证明过程化步骤奖励比全局/时间进度更有判别力；F32 证明 progress 加权 BC 可提升真机；F31/F34 证明错误奖励代理会诱发 hacking，因此需要显式契约与反作弊。
- **核心设计**：
  1. **Reward Contract Schema**：每任务每步定义 `(P_j, w_j, V_j, R_j, b_j, A_j)`；由官方 `info.json` 自动生成 + 人工补全验证器/恢复原语/反作弊检查；版本化（官方口径变化可回滚）。
  2. **势函数与信用**：`Φ_t(o)`=官方步骤加权进度（0–100）；内部反馈用 `ΔΦ` 与 PBRS `r'=r+γΦ(o')−Φ(o)`；记录 `current_step/done[]/attempts[]/last_progress_ts/confidence`；区分 `advance/regressed/stalled/external_undo/hardware_fault/unknown`；只对真实步骤变化和恢复挽回的步骤分给正信用。
  3. **恢复效用门控**：`U(π|b)` 按 §0.2 计算；用账本信念 `b_j` 与验证置信度估计 `E[ΔΦ]`；时间成本用剩余 180s 预算与任务历史耗时分布；风险项包含：对已完成步骤的破坏概率、撞飞/掉落/误抓风险、动作统计异常风险；不确定性项用 `(1−conf)`；仅 LCB(U)>0 执行，硬上限（次数 ≤3–4、累计 ≤35s，按任务调）与回退策略。
  4. **VOI 调度 VLM 查询**：候选查询 q（当前步/回归/错物/失败原因/多视角复核）按预期决策增益与延迟成本排序；低 VOI 走 L0/L1 或缓存；高 VOI 异步预取下一 chunk 窗口；记录每次查询结果与决策变化用于离线校准。
  5. **反作弊 A_j**：对每步定义对抗检查：near-miss 探针（差一点完成的负例）、错物/错容器、改写提示一致性、物体位移但成功、假完成姿态/保持、反复重试/空转；VLM 判官审计（F34）离线抽查恢复触发与奖励标注；任何代理若在审计集失败则降级为离线特征。
  6. **数据与训练用途**：用契约+验证器给 33k 真机演示打步骤伪标与质量分（错物/低质量片段降权）；G6 采用 progress-weighted BC（F32）与 near-miss 硬负例；如后续做恢复头/RL，只用经审计的奖励契约+人工抽检，不用原始 VLM 标量。
  7. **任务级预算/收益调度**：按步骤权重与期望耗时排序恢复优先级，但不得违背官方步骤顺序/谓词；长任务（5 步）与 undo 任务预留恢复预算；连续无进展即优雅回退基座正常执行，避免耗尽时间。
- **差异**：对比 F32 LRM（训练 VLM 奖励器或 PPO/加权 BC；我们做模型无关在线契约与数据筛选，不把 VLM 分数直接当优化目标）；对比 F29/F30（它们训练/使用 VLM 进度奖励；我们的契约以官方谓词为锚并做反作弊审计）；对比 v3 H1（v3 重试预算为固定经验阈值；v4 用势函数+恢复效用+VOI 显式决策）。
- **可行性**：高-中。奖励契约是从公开 94 步抽取的规则/表格 + 轻量代码；PBRS/效用计算为 CPU 常数时间；难点是 `E[ΔΦ]`/风险/阈值标定与官方评分口径确认，需调试通道验证；不依赖额外模型训练。
- **资源**：1–2 人 × 2 周；CPU/规则开发；与 K1/H1 共享审计集。
- **落地步骤**：① W1 生成 94 步 Reward Contract v0（与规则核实同步）；② W2 实现账本/Φ/PBRS/恢复效用/硬预算与日志；③ W3 加 VOI 调度、反作弊 A_j 与 near-miss/改写审计；④ W4 调试通道 A/B（有/无效用、有/无 VLM）并校准阈值。
- **风险与缓解**：官方口径不符（整步/部分/撤销重计） → W1 调试通道核实+多口径保守回退（以成功率为主）；奖励代理被 hack（空转/假完成/重试刷分） → 锚定官方谓词+PBRS+硬预算+A_j 对抗审计+人工抽检；效用参数过拟合某任务 → 跨任务先验+每任务少量校准+100 集基准；VLM 假阳性污染加权 BC → near-miss 硬负例+多源验证+降权/剔除；步骤顺序/权重误解 → 直接由官方 info.json 生成并保留原始文本核对。

### 3.3 H1 LIFELINE v2（由 K1/K2 升级的执行编排层）

- 保留 v3 的 94 步 schema、进度账本、恢复原语（重逼近/重抓/放下重放/退避重试/换臂/重定位/重新提示/安全回退）、undo 处理、硬件故障与预算调度。
- **v4 改动**：账本更新改由 K1 分层验证融合物理证据；恢复触发改由 K2 恢复效用/LCB/U 门控；回归检测必须有 K1 多帧+物理证据/多视角确认（VLM 单独不能回滚）；恢复记录写入 Reward Contract 审计日志（用于 K1 校准与 K2 反作弊）；内部子任务提示仍只改 wrapper 内部输入，协议 language/action key 不变。
- 与 H2 联动：H2 的 tracking-error/夹爪偏差作为物理证据参加步态判定与恢复触发；H1 的接触步骤/卡滞触发 H2 微原语；恢复预算共享。

### 3.4 H2 MOTION/CONTACT 编译器（保留并新增物理否决职责）

- 保留 v3 全部：SeamCompiler（3–5 步连续混合、jerk/速度限幅、低通滞后补偿）、TrackingError 力代理（指令 vs 实测 EE/关节/夹爪）、接触微原语（withdraw_reprobe、micro_search、press_settle、gripper_closure_probe、re_grasp）、夹爪/硬件异常监测、安全壳（工作空间/障碍/人手 yield/必要时轻量 QP）。
- **v4 新增**：向 K1/K2 暴露结构化物理证据 `physical_evidence = (tracking_error, gripper_divergence, stall, contact_phase, safety_flag)`；当 VLM 判“步骤完成/物体到位”但物理证据显示夹爪空闭、跟踪误差大或物体位移不符时，触发 abstain/复查，禁止仅凭 VLM 推进或回滚；在 near-miss 接触任务（插头未坐实/拉链半开）中，物理误差作为 near-miss 的补充信号。
- 资源/风险/伪代码同 v3，新增 A/B：物理证据 vs VLM 单独 vs 融合的误报/漏报。

### 3.5 H3 FALL-GUARD、G1–G7 修订要点

- **H3**：同 v3，默认 1 周规则/接口调研 + 并入 H2 安全壳；仅当确认机器人底座可能被推倒且 pivot/legs 可控，才追加 1–2 周 spike；不进入主基准收益。
- **G1 GHOST**：保留推测执行/缓存/连续批处理/量化/CUDA graph；对齐 plan cache（32 步规划/16 步下发/0.5s 重询，先实测 τ_ctrl/T_a）；为 K1 异步 VLM 查询与小探针提供时间预算；p50/p99 与动作统计审计纳入 G7。
- **G2 安全层**：保留轻量工作空间/速度限制 + 人手检测 yield（手进入目标邻域→夹爪微张/停止逼近，手离开 k 帧再续）；高风险才启用轻量 QP；不回到重型 CBF-QP 主路径。
- **G3**：**合并进 K1**（WAM/视频前瞻作为可选的进度/回归验证器之一，不再单列 k 候选重排主线）；若 WAM 在小探针/灰区验证中性价比低则砍掉。
- **G4 sim gym**：只做接触/运动/恢复原语与近失/undo 场景机理、参数与回归；不训练视觉策略、不把 sim 视觉增益当真机迁移（F19）；可构造近失/错物/恢复负例供 K1 离线预训练探针，但阈值必须真机调。
- **G5 资产库**：冻结/后置。
- **G6 子任务/奖励感知训练**：v0 不做大训练；优先用 K2 契约+验证器对 33k 真机演示做步骤标注/质量筛选，做 progress-weighted BC（F32 真机提升）；如算力允许，再训练小失败/进度头或按 RePO/ROVE 思路用调试通道恢复/纠正数据微调；near-miss/错物作为硬负例，防奖励 hacking。真机 21 天/8 卡成本纳入决策。
- **G7 100 集评测/舰队监控/奖励审计**：本地 100 集基准（8 Hard + undo + 接触子集 + near-miss/改写/错物/假完成专项）；指标新增：步骤 Gate P/R/F1、near-miss 准确率、改写方差/翻转率、错物 FP、ECE/abstain 率、VLM 查询延迟/频率、恢复触发精确率、效用校准（预测 ΔΦ vs 实际）、reward hacking 探针触发率、夹爪偏差/停滞时长/动作统计异常；checkpoint 按闭环选；实时监控夹爪异常并标记/上报/重跑；17% 翻转/100 集分辨率写入门禁。

## 4. 系统总架构 v4

```
评测器 (N 台 G1, 8765..8765+N-1; 每 T_a 步调用一次)
   │ obs（4 相机 + 本体 + 语言；无 IMU/力）                ▲ action chunk（固定 T_a）
   ▼                                                       │
[端口层 ×N：会话/状态隔离 + GHOST 缓存/推测底座 G1]────────┘
   │
   ▼
[RC-LIFELINE = K2 REWARD-LEDGER + H1 LIFELINE]
   ├─ K2 Reward Contract（94 官方步骤：谓词/权重/验证器/恢复原语/预算/反作弊）
   ├─ K2 Progress Ledger（Φ 势函数、PBRS 信用、done/regressed/stalled/undo/fault/unknown）
   ├─ K2 Recovery Utility（U/LCB、硬预算、VOI 调度器）
   ├─ H1 Orchestrator（推进/回滚/重选子任务；内部 prompt_override；协议 language 不变）
   ├─ H1 RecoveryController（重抓/重放/退避/换臂/重定位/重新提示/安全回退）
   └─ H1 BudgetScheduler（180s、次数/墙钟、收益门控；耗尽回退基座）
   │ 内部子任务提示 + 验证请求（异步/灰区/VOI）
   ▼
[K1 VLM-GATE 分层验证]
   ├─ L0 快速视觉/本体谓词
   ├─ L1 小蒸馏 Gate/Regression Probe（多视角、低延迟、可缓存）
   ├─ L2 VLM Gate/Explain（结构化输出 + abstain；先描述后评估/局部裁剪；多视角/时序）
   ├─ 离线：33k 演示步骤标注、near-miss/改写/错物/undo 审计集、判官审计（F34 式）
   └─ 物理证据融合/否决（来自 H2）
   │
   ▼
[基座策略（模型无关，真机数据微调 G6；优先 progress-weighted BC）]
   MolmoAct2 / WALL-OSS-0.5 / FLUX 3 Action / π0.5 / UniFoLM
   │ action chunk（固定 T_a，shape/dtype 合规）
   ▼
[H2 MOTION/CONTACT 编译器]
   ├─ SeamCompiler（前后 chunk 连续混合、jerk/速度限幅、低通滞后超前补偿）
   ├─ TrackingError 物理代理（指令 vs 实测 EE/关节/夹爪 → 阻力/卡滞/不可跟随）
   ├─ 接触微原语（withdraw/reprobe、micro-search、press-settle、closure probe、re-grasp）
   ├─ 夹爪/硬件异常监测 + 安全壳（关节/工作空间/障碍/人手 yield；必要时轻量 QP）
   └─ 输出合法 (T_a,*) float32 chunk + physical_evidence 给 K1/K2
   │
   ▼
[G7 舰队评测/监控/奖励审计闭环]
   ├─ 本地 100 集基准（Hard+undo+接触+near-miss/改写/错物/假完成）
   ├─ 指标：成功率/步骤分/恢复转化/undo 挽回/Gate P/R/近失/改写/错物/ECE/abstain/延迟/动作统计/夹爪偏差
   └─ 失败矩阵 → K1 探针/提示、K2 契约/阈值、G6 数据选择、G1 调参、H2 阈值
离线侧：
[G4 接触/恢复/近失 sim gym] 仅机理/受控对比/近失负例，不做视觉策略 sim 迁移
[G6 真机 33k 演示步骤伪标 + progress-weighted BC + 可选恢复头；near-miss 硬负例]
[K1 离线 VLM 判官审计/蒸馏小探针；G3 WAM 作为可选验证器合并]
[H3 条件性 FALL-GUARD spike]
```

## 5. 关键伪代码

### P1 奖励契约与进度账本（K2 + K1 + H1 融合）

```python
# 协议仍只暴露 get_action(obs)->固定 T_a chunk；prompt/验证/调度都在 wrapper 内部
class RewardContract:
    def __init__(self, task):
        self.steps = load_official_steps(task)   # 来自公开 info.json：谓词/权重/文本
        for j, s in enumerate(self.steps):
            s.verifiers = choose_verifiers(s)     # L0/L1/L2 + physical
            s.recovery = choose_primitives(s)     # withdraw/reprobe/re_grasp/...
            s.budget = default_budget(s)          # attempts/time
            s.anti_hack = build_anti_hack_checks(s) # near-miss/wrong-obj/paraphrase/hold
    def phi(self, obs):
        return 100.0 * sum(s.w * s.done_belief for s in self.steps) / sum(s.w for s in self.steps)

class RCLifelinePolicy:
    def reset(self):
        self.contract = RewardContract(self.task)
        self.ledger = ProgressLedger(self.contract)  # current/done/attempts/last_progress
        self.recovery = RecoveryController(self.contract, max_retries=3, max_retry_s=35)
        self.budget = BudgetScheduler(episode_s=180)
        self.vlm = VLMGateOracle(self.contract)      # L1 probe + async L2 + cache

    def get_action(self, obs):
        st = self.ledger.update(obs, self.vlm, physical=obs.dummy_physical)
        # st: advance / regressed / stalled / external_undo / hardware_fault / unknown
        if st.needs_recovery():
            plans = self.recovery.candidates(st, obs, self.contract)
            for plan in plans:
                u = expected_recovery_utility(plan, st, obs, self.contract)
                if u.lcb > 0 and self.budget.allow(plan) and self.recovery.attempts_ok(st):
                    prompt = self.contract.steps[st.target].prompt
                    chunk = self._emit(obs, prompt, mode=plan.mode, plan=plan)
                    self.ledger.mark_recovery(st, plan)
                    self.recovery.log(plan, u, verify_later=True)
                    return chunk
            # 预算耗尽/无正效用/无方案：走正常基座或优雅结束（不得违规）
        if self.ledger.current_done():
            self.ledger.advance()
        step = self.contract.steps[self.ledger.current]
        return self._emit(obs, step.prompt, mode="nominal", plan=None)

    def _emit(self, obs, prompt, mode, plan):
        chunk = BASE_MODEL(obs, prompt_override=prompt)   # 任意 backbone
        chunk = MOTION.compile(chunk, obs, mode=mode, plan=plan)  # 只改数值，不改 shape
        return chunk
```

### P2 分层验证与进度账本（K1 + K2 + H2 物理否决）

```python
class ProgressLedger:
    def update(self, obs, vlm, physical):
        for j in range(self.current, self.n_steps):
            s = self.contract.steps[j]
            p0, c0 = s.fast_predicate(obs)             # L0 快速视觉/本体
            p1, c1 = self.probe.predict(j, obs)        # L1 小蒸馏 Gate（多视角）
            p = fuse([p0, p1], [c0, c1])
            conf = confidence(p0, p1)
            # 灰区才问 VLM；VOI 门控；异步结果可下次 chunk 生效
            if in_gray_zone(p, conf) and self.voi_positive(j, obs, s):
                q = vlm.query_async(s, obs)            # 结构化：done/regressed/wrong_obj/evidence/conf/abstain
                if q.ready(timeout=0):
                    p, conf = fuse_with_vlm(p, conf, q.result)
            # H2 物理证据否决“看起来完成但实际没完成”
            if physical.veto(j, obs):                  # 空闭/跟踪误差大/未位移
                p, conf = merge_physical_veto(p, conf, physical)
            self.hit[j] = self.hit[j] + 1 if p >= TH_ON else 0
            self.miss[j] = self.miss[j] + 1 if p <= TH_OFF else 0
            self.done_belief[j] = smoothed(p, self.hit, self.miss)
            if self.hit[j] >= K_ON and conf >= CONF_MIN and not physical.veto(j, obs):
                self.done[j] = True
            elif self.done[j] and self.miss[j] >= K_OFF and not abstain(conf):
                return State(regressed=True, target=j, conf=conf)  # 需物理/多视角确认
        if now() - self.last_progress_ts > T_STALL and self.contract.phi(obs) stalled:
            return State(stalled=True, target=self.current)
        if physical.gripper_diverged() or physical.joint_stuck():
            return State(fault=True, target=self.current)
        return State(current=self.current)
```

### P3 恢复效用、预算与 VOI（K2 + H1）

```python
def expected_recovery_utility(plan, st, obs, contract):
    # 信念下估计 ΔΦ：被撤销/未完成步骤权重 × 恢复原语历史成功率
    dphi = expected_progress_gain(st, plan, contract)   # 0..100 点
    tau = plan.expected_time_s
    risk = plan.risk(contract, obs)                    # 破坏已完成/撞飞/误抓/动作异常
    attempt = 1
    conf = st.conf_done if st.regressed else st.conf_stalled
    u = dphi - LAMBDA_T * tau - LAMBDA_R * risk - LAMBDA_A * attempt - LAMBDA_C * (1.0 - conf)
    return Utility(mean=u, lcb=u - KAPPA * uncertainty(plan, st))

def voi_positive(j, obs, step):
    # 只有 VLM 可能改变决策且预期 Φ 收益超过延迟成本才查询
    gain = expected_decision_gain_if_vlm_corrects(j, obs, step)
    cost = LAMBDA_Q * estimate_latency_ms(step, obs)
    return gain > cost

def choose_recovery(st, obs, contract):
    if st.fault:
        return [Plan("flag_fault_switch_arm_or_stop", target=st.target, t=2.0)]
    if st.regressed:
        return [Plan("recover_regressed", target=st.target, t=8.0,
                     steps=["yield_wait", "relocalize", "re_prompt", "re_grasp_or_re_place"])]
    if st.stalled:
        return [Plan("retry_stalled", target=st.target, t=6.0,
                     steps=["safe_retreat", "withdraw_reprobe_or_micro_search", "re_prompt"])]
    return []
```

### P4 运动/接触编译器（H2；固定 T_a，仅改 chunk 数值，并提供物理证据）

```python
def compile(chunk, obs, mode, plan):
    c = seam_blend(chunk, prev_tail)              # 3-5 步速度/位置连续，保留 T_a
    c = jerk_velocity_limit(c, J_MAX, V_MAX)      # 抑制边界抖动/滤波滞后（可加超前补偿）
    err = realized_minus_commanded(obs)           # EE/关节/夹爪跟踪偏差（无力传感代理）
    intent = dominant_motion_dir(chunk)           # 从 action chunk 读取意图方向
    physical = build_physical_evidence(err, obs, intent)  # 供 K1/K2 否决/触发
    if is_contact_phase(obs, plan) and norm(err) > TH_TRACK:
        if mode == "insert": c = withdraw_reprobe(c, intent)
        elif mode == "jam":  c = micro_search(c, intent)
        elif mode == "push": c = lead_along_intent(c, intent)  # 位置域“虚拟增刚”，需A/B
    c = gripper_probe_if_needed(c, obs)
    c = safety_envelope(c, obs)                   # 关节/工作空间/桌面/障碍/人手 yield
    return c, physical                            # 仍为合法 (T_a,*) float32，不改键
```

### P5 离线奖励审计与 VLM 小探针蒸馏（K1/K2/G7）

```python
def build_audit_suite(demos, contract):
    # 1) 从 33k 真机演示抽步骤完成帧/边界，人工小样本校验
    # 2) 构造 near-miss / 错物 / 改写 / 移动但成功 / 假完成保持 / undo 负例
    return AuditSuite(steps=contract.steps, negatives=build_hard_negatives(...))

def admit_verifier(candidate, audit):
    metrics = evaluate(candidate, audit)   # P/R/F1, near_miss_acc, paraphrase_var, wrong_obj_fp, ECE, latency
    return (metrics.f1 >= TH_F1 and metrics.near_miss_acc >= TH_NEAR
            and metrics.paraphrase_var <= TH_PARA and metrics.wrong_obj_fp <= TH_WRONG
            and metrics.ece <= TH_ECE and metrics.latency_p99 <= TH_LAT)

def distill_probe(teacher_vlm, audit, unlabeled_states):
    # F34 思路：前沿判官/人工标签 → 小任务专用 Gate/Regression probe；保持多视角/裁剪输入
    labels = teacher_vlm.label(unlabeled_states)   # 先经 admit / 人工抽检
    return train_small_probe(labels, hard_negatives=audit.negatives)  # 用于 L1 在线值守
```

## 6. 评测与实验设计 v4

### 6.1 离线实验（0 真机优先）

- **步骤标注与验证器基准**：从 33k 真机演示抽 94 步完成帧/边界（先 8 Hard + 10 条 undo 相关任务，再全 32 任务抽样）；人工小样本校验；对 2–3 个候选 VLM（含零样本提示、D&A/ProcVLM 思路、TOPReward 式 token 概率、开源 7–27B VLM）测：步骤 P/R/F1、near-miss 准确率、paraphrase 方差/翻转率、错物 FP、ECE/校准、abstain 覆盖率、延迟 p50/p99、显存/吞吐。
- **UniBot 专项对抗集**：near-miss（插头未坐实、拉链 90%、盖子/笔盒未扣实、电池抓偏/未取出、食物刚放到边缘、毛巾折叠不完全）；错物/错容器；移动但成功；假完成姿态/保持；人为 undo/容器移位；同义改写（中文/英文/语序/动作目标改写）。目标：任何在线代理必须通过这些门限才可触发恢复或进入加权 BC。
- **K2 奖励契约/效用离线回放**：用演示+调试日志重放 `Φ`、PBRS 信用、恢复效用分布、VOI 命中率；检查“只奖励真正 ΔΦ”是否抑制空转/重复重试；用不同参数 λ_t/λ_r/λ_a/λ_conf 做敏感性分析；确认不依赖任务特定硬编码。
- **VLM 判官反 hacking 审计**：按 F34 思路用强 VLM/人工判官审计小探针/恢复触发/加权数据，发现“看起来完成/错物/near-miss”被误判的案例，回流到硬负例与提示/探针训练；测判官自身被 hack 的对抗样例（遮挡、假动作、只移动物体不完成）。
- **G6 加权 BC 离线对照**：在 4 个代表任务（PickOutBattery/叠毛巾/拉链/开锁类，按官方任务名对齐）比较 SFT vs progress-weighted BC（F32 思路），特别检查 near-miss/错物是否被错误加权；若无法真机微调，则作为数据筛选与伪标质量评估。

### 6.2 在线/调试通道实验阶梯

- **B0**：开源 backbone（原任务提示，无 K1/K2）。
- **B1**：+K1 灰区 Gate/Explain（先只做验证，不触发恢复；对照快速谓词 vs VLM vs 混合）。
- **B2**：+K2 奖励账本/子任务 orchestrator（无回滚/重试）：验证步骤推进/停滞/方向选择。
- **B3**：+K2 恢复效用/硬预算 + H1 回滚/重试/undo/fault（K1/K2 完整 RC-LIFELINE）。
- **B4**：+H2 seam/夹爪监测/物理证据否决。
- **B5**：+H2 接触微原语/跟踪误差代理。
- **B6**：+G1 缓存/推测执行（时延/稳定性）。
- **B7**：+G6 progress-weighted BC（若算力允许）。
- **B8**：+H3（仅规则确认后）。
每阶段在优先子集（8 Hard + 10 undo 任务 + 接触任务 + near-miss/错物专项）跑至少 ~100 集级基准（17% 翻转/12pt 分辨率；小效应需更大样本），再全 32 任务调试通道抽检；按日级计分节奏提交。

### 6.3 指标表与统计纪律

- **指标**：成功率、平均进度/官方步骤分、失败回合进度、undo 挽回率、恢复转化率、恢复触发精确率/误触发率、平均完成时间、停滞/保持时长、每次恢复耗时/次数、Gate/进度判定 P/R/F1、near-miss 准确率、改写方差/翻转率、错物 FP、ECE/abstain 率、VLM 查询频率/延迟、夹爪故障检测率、p50/p99 时延、动作统计异常率、spec 违规数、N 端口并发隔离。
- **统计**：配对/同任务随机顺序；bootstrap CI；以 100 集基准为先验，不因 20 集小波动改方案；把 17% 单场景翻转与官方 10 次×180s 方差纳入决策；预注册 kill criteria：若 K1 在灰区不优于快速谓词、或 VLM 延迟超预算、或 near-miss/改写审计不达标，则退回纯 L0/L1+规则，不把 VLM 上在线关键路径。
- **协议/可信度回归**：`run_server + run_client` 全绿；每键 shape/dtype/token 校验；N 并发×180s×32 任务压测；动作统计审计（重试/等待/保持比例、离群、抖动）；确认异步 VLM 不造成 get_action 时延波动异常；调试通道观察官方反馈与步骤分口径。
- **数据/合规**：公开 33k 真机演示用于分析/伪标/可选加权微调；恢复/纠正/near-miss 数据优先调试通道/自建；不假设仿真视觉策略迁移真机（F19）；保留 episode 日志供审计与失败矩阵。

## 7. 路线图（8 周 v4）

| 周 | 目标 | 关键产出 |
|---|---|---|
| W1 | 规则/接口/基线 + 奖励契约 v0 | 核实官方评分口径/底座/跌倒/pivot/容差；抓 94 步生成 Reward Contract v0；选 backbone + 8 并发吞吐；建 100 集基准与审计集骨架；实测 τ_ctrl/T_a |
| W2 | K1 离线验证器 v0 | 33k 演示抽步骤完成帧/边界+人工小样本；实现快捷谓词；测 2–3 候选 VLM/TOPReward/D&A 的 P/R、near-miss、改写、错物、ECE、延迟；构造专项负例 |
| W3 | K1 在线 L1 探针 + VOI | 蒸馏小 Gate/Regression probe；实现多视角/多帧 hysteresis、abstain、缓存/异步/VOI 与降级；离线指标门控 |
| W4 | K2/RC-LIFELINE v0 | 实现 Φ/PBRS/进度账本/恢复效用/硬预算/反作弊 A_j；H1 orchestrator/回滚/重试接入；调试通道 B0/B1/B2/B3 开始 |
| W5 | H2 seam/物理否决 | seam 混合/限幅/滞后补偿；夹爪命令-实际监测；physical_evidence 接入 K1/K2；EE vs joint A/B；动作统计审计 |
| W6 | H2 接触原语 + 联合调试 | tracking-error 力代理、withdraw/micro-search/closure probe；8 Hard 接触任务与 near-miss 场景调试；与 K2 恢复效用联动 |
| W7 | G6/G1/奖励审计 | progress-weighted BC 实验（若算力允许）；VLM 判官反 hacking 审计与小探针更新；G1 缓存/推测 + 异步 VLM 时延压测；N 端口并发/隔离 |
| W8 | 全量回归/提测 | 32 任务协议回归全绿；100 集消融汇总（B0–B8 按可用）；官方调试通道抽检；按日级节奏计分提交 |

## 8. 风险登记表 v4（v3 条目保留；新增/修订如下）

| 风险 | 概率 | 影响 | 缓解 | 残余 |
|---|---|---|---|---|
| VLM near-miss 误判（把差一点当完成） | 高 | 高 | 专项 near-miss 审计集 + 多视角/时序 + 物理证据否决 + abstain/多帧；不达标不上线（F31/F34） | 极端遮挡/near-miss 仍可能漏检 |
| VLM 同义改写导致奖励/判定翻转 | 高 | 中-高 | 固定评分细则/先描述后评估、多改写一致性检查、轨迹锚定监督小探针、只用结构化谓词锚定（F31/F33） | 新任务/新表述需持续审计 |
| 错物/错误容器获虚假进度 | 中-高 | 高 | 物体定位/裁剪放大、多视角、本体/物理位移核对、错物负例训练/审计（F31 ARS） | 多样未见物体仍有误差 |
| VLM 延迟/吞吐拖垮 0.5s 窗口或 N 端口 | 中 | 高 | 默认 L0/L1+缓存/异步 L2/VOI；小探针蒸馏（F34）；调试通道实测；kill criterion 退回纯规则 | 大模型在线仅限离线/调试 |
| 额外 VLM 推理影响可信度/计分 | 中 | 高 | 异步/缓存、保持 get_action 时序平滑、调试通道先行观察、必要时完全离线 VLM | 官方内部监控不可见 |
| 奖励 hacking（空转/重试循环/假完成/保持姿态） | 中 | 中-高 | 优化锚定官方谓词+PBRS+硬预算+A_j 对抗探针+人工抽检；禁止直接最大化 VLM 标量（F31/F34） | 未知漏洞可能被策略发现 |
| progress-weighted BC 放大 VLM 假阳性/Near-miss | 中 | 中 | 硬负例+多源验证+人工抽检+降权/剔除；先小规模 A/B（F32） | 数据偏差可能残留 |
| 官方评分口径（整步/部分/撤销重计）与契约不符 | 中 | 高 | W1 调试通道核实；Reward Contract 版本化；多口径保守回退（以成功率为主） | 规则文档不可读/可能变化 |
| VLM 小探针蒸馏/标注成本超预期 | 中 | 中 | 先 8 Hard+undo 子集；主动学习选样；前沿判官+人工小样本；用开源小 VLM/probe | 全 32 任务覆盖需时间 |
| 奖励契约/效用参数过拟合某任务 | 中 | 中 | 跨任务先验+每任务少量校准+100 集基准+留出任务验证 | 任务差异大时需重标 |
| 继承 v3：进度谓词误判/遮挡、重试动作被 F12 判异常、180s 预算耗尽、子任务提示收益小、H2 无真实力控/虚拟增刚无效、低层 IK/滤波参数不一致、sim 不迁移、排行榜占位、规则“底座”未确认、人为干扰反复、8 并发时延不足 | 同 v3 | 同 v3 | 同 v3（多帧/硬预算/动作审计/调试 A/B/机理实验/真实锚点/规则核实/吞吐实测）+ v4 K1/K2 的审计与效用门控 | 同 v3 |

## 9. 结论

**当前最值得押注的创新点是「RC-LIFELINE：K1 校准 VLM-Gate/Explain + K2 官方 94 步奖励契约/恢复效用 + H1 恢复式步骤编排」**。理由：v3 已用真实证据锁定“人为撤销 + 最后一步失败 + 停滞/硬件故障”造成 31.6% 成功率与 52.1% 进度之间约 20.5 分的可回收空间，但 v3 对 VLM 的使用过于笼统且未处理奖励规格；本轮 F29–F34 恰好提供“步骤 Gate 优于全局标量”“near-miss/改写/错物必须审计”“进度加权 BC 有效”“小判官可 >100× 降本防 hacking”四块拼图。因此 v4 不换方向，而是把 H1 的验证与决策层做成可审计的奖励契约与分层 VLM Gate：在线只让 VLM 在灰区/高 VOI 处说话，物理证据可否决，奖励只认官方步骤势函数与人工审计；H2 继续作为物理使能层，H3 仍条件性保留。执行纪律：先离线/调试通道验证审计门控与大效应，再上计分；不把占位排行榜当基线，不把 VLM 标量奖励当优化目标，不把未迁移的仿真增益当真机收益。

**本轮最大风险（一句话）**：VLM 奖励代理与官方 94 步真实评分口径之间存在 near-miss/同义改写/错物/遮挡的系统性偏差，若审计与物理否决不到位，会误触发恢复、错误加权训练数据并诱发 reward hacking；缓解是以官方谓词+人工审计为锚、VLM 仅作高 VOI 灰区证据与离线标注、H2 物理证据一票否决、先过专项审计集与 100 集真机 A/B 再上计分。
<!-- ARTIFACT:END -->
