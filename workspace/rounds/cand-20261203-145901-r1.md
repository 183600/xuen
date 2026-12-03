<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B8（灵感循环 · 原型验证 / 视觉-语言-动作模型 / 实时推理）

**本轮随机灵感词**：原型验证、视觉-语言-动作模型、实时推理

**消歧说明**：本轮在线复核确认用户所指即「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，32 真机桌面任务）；榜单复核仍 Coming Soon，无歧义对象。

**本轮定位与继承关系**：承接 UB-B7（MESA：官方指标数字孪生 OMDT / 步骤分智能体 Score-Agent / 动作敏感流步升精度量化 ASQ-FRMP），按"不推倒重来"原则顺延编号为 UB-B8（用户再次标注"灵感循环第 1 轮"；沿用既有约定，以状态文件研究线为准顺延）。开启「PRISM（PRototype-verified Inference & Steering for Manipulation）」子线（命题 P-B801 起、风险 R-B801 起、事实 F-B801 起、实验 e-B79 起）。三个灵感词的转译（转译依据为本轮在线核实事实 F-B801..F-B815，检索日期 2026-12-03）：

- **原型验证**→双重转译。①工程语义：把"每轮新想法先离线验证、真机只做确认"固化为**原型验证阶梯 PVL（Prototype Validation Ladder，IP-B801）**——L0 接口单测/replay → L1 官方数据离线回放 → L2 单任务最小可评分 episode 真机 smoke → L3 全量 OMDT 回归门禁，每层有明确 exit criteria；与 B704 adapter 保底提交合并为"先让最小可评分原型跑通，再叠加智能体/量化/转向"。②算法语义：把 OMDT 步骤验证器升级为**原型化三通道验证器 Proto-Verify（IP-B802）**——从官方演示中提炼每个得分点"成功时刻"的原型向量（物体相对位姿/夹爪开度/contact token/phase embedding），验证 = 几何谓词 ∨ 学习验证器 ∧ 原型相似度门控三通道一致性投票；原型来自官方数据（合规、无外部数据），直接攻上轮最大风险 R-B701（验证器离线-真机偏差）。外部佐证：RAAG（arXiv:2611.41672）证明"相对夹爪-物体几何"比记录的绝对动作更可迁移（OpenVLA-OFT 在 ManiSkill3 OOD 24.0%→69.6%），GPT-6-Astra 评估报告（arXiv:2610.22471）把 physical-state verification 列为具身智能公认短板。
- **视觉-语言-动作模型**→底座已是 6B VLA（WLA-1.0：VLM+DiT-L、4 步 flow、action_dim 54、horizon 30，F-B803）；本轮不换模型，转译为"**用推理期方法增强冻结 VLA**"：①**几何引导流空间转向 GST（Geometry-guided flow Steering，IP-B803）**——把 TAM-F 的"检索动作初始化 flow 噪声"升级为"检索成功经验的相对几何目标 + 在 WLA 的 4 步 flow 去噪中每步施加小幅转向"，训练-free、无在线更新；外部佐证：CDS（arXiv:2611.39249）在 flow matching 空间每步小推力使真实 Franka 32%→79%、LIBERO 3.7–7.8× 基线，RAAG 用检索几何目标引导冻结 VLA 且双 GPU 仅 +3.0ms（检索与 VLA 推理并行）。②**执行层本体修正原语（IP-B804）**——SPINDLE（arXiv:2611.41225）用 0.18M 参数、0.4ms/步 CPU 的命令-运动残差修正，在不重查询 VLA 的前提下把执行 shortfall（摩擦/衰减/跟踪滞后）补回来（LIBERO 注入实验 +24–32pp、真机 240 试验 +6.7–13.3pp）；加入 Score-Agent 恢复原语集 A_rec（新增 `correct`，介于 continue 与 re-approach 之间）。③**人为干扰泛化**：CAS/DeRail（arXiv:2611.28803）的反事实动作转向使 π0.5 在指令切换上 5.8%→54.6%，为五类泛化中的"人为干扰"提供训练-free 外部参照。
- **实时推理**→转译为**实时推理栈 RTX（IP-B805）**：按性价比排序的延迟杠杆组合——①异步 chunk 预取 + 延迟感知交接（DelayOPSD，arXiv:2611.30534：朴素异步在 10 步延迟下因陈旧观测掉分，SmolVLA 70.4%→on-policy 自蒸馏 78.7%；RT²C 的 Feedback Replay 保证新 chunk 继承执行中修正，arXiv:2611.38170）；②SAG 投机去噪（arXiv:2611.36009：flow VLA π0.5 2.9×、WAM 1.7–3.3×，plug-and-play 训练-free）；③ASQ-FRMP 量化（上轮 B703，正交可叠加）；④TauPrune 训练-free token 剪枝（arXiv:2611.31954，1.86×）；⑤N 端口共享后端并发调度（官方 §5 Approach 2 明示允许，F-B802）+ §6 的 P99/异常率可信度。目标：6B WLA 单卡多端口、chunk 节奏稳定、P99 无尖峰。

**本轮核实到的赛事/资产事实（检索日期 2026-12-03，详见产物区 §1）**：
- 榜单：UniBot 排行榜/运行记录仍 "Coming Soon"（F-B801，与上轮 F-B705 一致）；用户"榜首<30%"仍无法在 UniBot 核实，唯一公开真机通才榜参照仍是 RoboChallenge Table30-V2（LoopWAM 43.33% 第一，F-B806 继承）。
- 接口：unibot_submission README 未变（4 路 RGB、EE[6]、pivot[7]、meta.token、N 连续端口 8765 起、§5 Approach 1/2 双部署模式、§6 延迟/动作统计可信度）（F-B802）。
- 底座：WLA-1.0-Base Apache-2.0、非 gated、12.47GB BF16（≈6B，sha dedc0612，lastModified 2026-09-28）；WMA-0 Apache-2.0 但 gated:auto（27.25GB）；VLA-0 仍 401（F-B803）。
- 官方仓库：unifolm-wla 最后 commit 2026-09-29（LoRA 微调 PR #14/#15 已并入），open issues #17–#20 未动；无闭环仿真、无新工具（F-B804）。
- 文献侧（本轮新增，均为 2026-11/12 arXiv）：RAAG/CDS/SPINDLE/SAG/DelayOPSD/TauPrune/FoFo/RT²C/CAS/KeyMemVLA/LongContextVLA/IMPEL/GPT-6-Astra 报告（F-B808..F-B815）。

**直觉与动机**：

1. **"原型验证"是让研究循环提速的结构性杠杆**。真机测试按次预约、榜单不可见，每次提交的信息量必须最大化；原型验证阶梯把"新想法→可提交"的路径从"全做完再测"改为"每层有最小验证"，任何 IP 在 L1（官方数据离线回放）不过关就不进 L2，任何组件在 OMDT 回归掉分就不进提交链。这不是新算法，而是把 B701/B704 的门禁从"原则"固化为"带 exit criteria 的执行清单"。
2. **验证器的离线-真机偏差（R-B701）是 OMDT 与 Score-Agent 的共同命门，原型通道是性价比最高的补强**。几何谓词对语义得分点（"插入到位""毛巾叠好"）刻不住，学习验证器对未见变体（换色/材质）易漂移；原型通道用官方演示中"该得分点被完成的那个时刻"的状态分布做参照，天然跨外观（用相对几何+phase embedding 而非原始像素），三通道一致性投票既给置信度 κ_ver 提供了真语义（一致性低=不可信），也给降级策略（仅成功率）一个明确触发器。
3. **VLA 的下一个增益不在换骨干，而在"推理期引导"**。CDS 与 RAAG 在 2026-11 几乎同时证明：冻结 VLA + 训练-free 的动作空间引导（转向向量/检索几何目标）可以带来翻倍级提升；两者恰好互补——CDS 给"怎么推"（flow 空间每步小推力），RAAG 给"往哪推"（成功经验的相对夹爪-物体几何）。WLA 的 4 步 flow DiT 是这两者的理想落点：4 个去噪步 = 4 个转向落点，开销可控。
4. **实时推理的瓶颈排序已被本轮文献校准**：对 6B WLA，主开销是 4 次串行 DiT 前向（SAG：2.9×）与 VLM 编码（ASQ W4A8 + TauPrune）；chunk 间停顿用异步预取解决，但必须配延迟感知（DelayOPSD 证明陈旧观测在失败 episode 上分歧大）与 Feedback Replay 式交接（RT²C）；执行 shortfall 用 0.4ms 级 SPINDLE 修正兜底。全部训练-free 或离线训练，合规红线不破。
5. **三者耦合点**：Proto-Verify 给 GST 提供"往哪推"的目标状态（原型=检索目标）；GST 失败时 Score-Agent 的 `correct` 原语（SPINDLE 式）兜底；RTX 保证全部新增模块挤进 chunk 边界预算（验证器 <2ms、检索 <5ms、修正 <1ms、投机去噪净省）；PVL 是所有这些的准入闸门。

**关键洞见**：
- **A-B801（原型验证→三层门禁阶梯，而非"做完再测"）**：PVL 把真机测试从探索变为确认；L2 的"最小可评分 episode"（单任务单得分点）是新组件的首次真机准入单位。
- **A-B802（原型验证→原型化三通道验证器，而非单一验证器）**：几何/学习/原型三通道一致性 = κ_ver 的真实语义；原型用相对几何跨外观，直接缓解 R-B701。
- **A-B803（VLA→推理期引导 GST，而非换骨干/微调更多）**：CDS×RAAG 互补 = "怎么推"×"往哪推"；TAM-F 从"检索动作初始化"升级为"检索几何目标 + flow 每步转向"，原始动作重放修剪。
- **A-B804（实时推理→执行层修正原语，而非只压模型延迟）**：SPINDLE 式 `correct` 是 A_rec 中唯一 <1ms 的原语，填补 continue 与 re-approach 之间的空白；Feedback Replay 处理 chunk 交接的修正继承。
- **A-B805（实时推理→延迟杠杆有优先序，全部与量化正交）**：SAG（去噪）> ASQ（VLM）> TauPrune（token）> 预取（节奏）> 端口调度（吞吐）；组合前先测加法性（e-B83）。
- **A-B806（合规底线延续）**：无外部数据、无在线权重更新、无 per-task 专家、无测试时外部 LLM；GST/Proto-Verify/修正原语全部离线构建或纯观测计算；单权重单策略。
- **A-B807（外部文献收敛印证主线）**：GPT-6-Astra 报告把 physical-state verification、recovery from irreversible failures、long-horizon progress preservation 列为具身智能五大短板之三——与 MESA（B701/B702）押注方向一致；RAAG/CDS/SPINDLE 则分别佐证 GST/correct 原语。

**本轮最大风险**：**GST 转向向量在 WLA 上的可迁移性（R-B801，新最高优先）**——CDS 的方向在 LIBERO/Franka 上从训练数据无监督提取，WLA 的 flow 只有 4 步、DiT-L 16 层，转向空间表达力与官方 32k 演示能否提取出一致方向未知；若 e-B80 离线验证失败（步骤分增益 <3pt 或动作 MSE 上升），回退 TAM-C 条件 token（B706 已验证路径），GST 降级为期权。次级风险：Proto-Verify 原型对未见变体漂移（R-B802，用相对几何+归一化缓解）；SPINDLE 式修正与绝对 EE 控制空间耦合（R-B803，只修可测量跟踪 shortfall、不动目标语义）。

**子轮预告与灵感词预案**：①若出现"世界模型/仿真/数据"类词，激活 WMA-0 离线 OMDT/合成数据期权（IP-B605，gated 待解）；②若出现"记忆/长程/适应"类词，深化 KeyMemVLA 式 keyframe 记忆与 TAM；③若出现"安全/干扰/恢复"类词，深化 CAS 式反事实转向与 B406 恢复层。

**结尾一句话**：本轮最值得押注的创新点是"**原型化三通道步骤验证器 + 几何引导流空间转向（Proto-Verify + GST，IP-B802/IP-B803）**——用官方演示的成功原型把验证器离线-真机一致性做实（攻 R-B701），用训练-free 的检索几何目标在 WLA 的 4 步 flow 中引导动作（CDS/RAAG 双重佐证），配合 SPINDLE 式执行层修正与 SAG/ASQ 组成的实时推理栈——全部零在线训练、单权重合规，且每一步都有 PVL 阶梯门禁保底。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · PRISM（原型验证阶梯 / 三通道原型验证器 / 几何引导流转向 / 实时推理栈 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 UB-B7（MESA）线上推进，开启「PRISM」子线；整体覆盖上轮产物，继承全部骨架资产。主清单每点含动机、与现有方案差异、技术可行性、所需资源、落地步骤与风险；状态列标注本轮动作（新增/深化/保留/修剪/搁置）。

### 0.1 本轮新增核心点

**IP-B801 原型验证阶梯 PVL 与最小可评分原型（原型验证主投注①；深化 B704/B701 落地节奏）**
- 动机：真机测试按次预约、榜单 Coming Soon（F-B801），每次提交信息量必须最大化；上轮已定"adapter 保底提交"，但缺一套可执行的分层准入机制。GPT-6-Astra 评估报告（F-B815）指出 physical-state verification 与 recovery 是领域公认短板——先验证再叠加是唯一可行路径。
- 与现有方案差异：不是"原则性门禁"，而是**带 exit criteria 的四层阶梯**：L0 接口层（形状/dtype/token/色彩/端口单测全过，e-B76）；L1 数据层（官方 32k 回放：EE 位置误差 <5mm、姿态 <2°、OMDT 步骤分不降，e-B70/e-B71/e-B76）；L2 真机层（最小可评分 episode：单任务单得分点 smoke，回收 rollout 校准验证器）；L3 回归层（全量 OMDT：Ŝ/P̂ 不劣于基线、C 无异常、P99 稳定）。任何新组件（GST/修正原语/ASQ/TAM）必须按 L0→L3 顺序准入。
- 技术可行性：高。全部复用既有工具（回放脚本、OMDT、lint）；工程量 1–2 天制度化 + 每组件 0.5–1 天。
- 落地步骤：①把 L0–L3 写成 CI 式检查单；②为 L2 设计"最小可评分 episode"协议（任务×得分点×变体最小组）；③每次真机测试固定"2 个已知任务 + 1 个新组件任务"的对照结构；④e-B79。
- 风险：阶梯过严拖慢迭代（每层超时 24h 自动降级为"影子运行"记录不阻塞）。

**IP-B802 原型化三通道步骤验证器 Proto-Verify（原型验证主投注②；升级 B701/B306，直攻 R-B701）**
- 动机：R-B701（验证器离线-真机偏差）是 OMDT 与 Score-Agent 的共同命门；单一验证器（几何或学习）各有失效模式：几何谓词刻不住语义得分点，学习验证器对未见变体漂移。
- 与现有方案差异：**三通道一致性投票**——①几何谓词 φ^geo（位移/夹爪/插入深度/堆叠高度/折叠角）；②学习验证器 φ̂（VLM 特征+本体+contact token 多任务头）；③**原型通道 φ^proto（本轮新增）**：从官方演示提炼每个得分点"完成时刻"的原型库 P_ik={μ_ik, Σ_ik}（物体相对目标位姿、双夹爪开度、contact token、phase embedding 的均值/协方差），验证 = 马氏距离 < 阈值；原型只用相对几何与归一化 embedding，跨外观（换色/材质）稳定。三通道输出一致 → 高置信；两通道一致 → 中置信；全不一致 → 低置信（κ_ver 下降，触发降级）。原型库直接来自官方 32k episodes（合规）。
- 技术可行性：高。原型提取 = 官方数据阶段标注（B701 步骤③的副产品）+ 每得分点 20–50 个成功时刻状态做 GMM；FAISS/暴力检索 <1ms；无训练或仅轻量拟合。
- 所需资源：2–3 天（阶段标注复用 B701）；存储 ~50MB。
- 落地步骤：①B701 自动标注成功时刻；②按得分点聚类提原型（K=1–3/得分点）；③马氏距离阈值按分位数校准；④三通道一致性矩阵在官方回放 + 160 episodes 人工抽检上评估；⑤接入 κ_ver 与 OMDT conf；⑥e-B81。
- 风险：原型对未见变体漂移（R-B802：相对几何+颜色无关特征缓解）；得分点不可几何化（降级为仅学习+原型）；原型库被自身 rollout 污染（只收"验证器确认成功"的 rollout 进原型库）。

**IP-B803 几何引导流空间转向 GST（VLA 主投注；升级 B706 TAM-F；TAM-C 保留）**
- 动机：CDS（F-B809）证明 flow matching 空间每步小推力可把低概率正确动作变成稳定输出（Franka 32%→79%、LIBERO 3.7–7.8×）；RAAG（F-B808）证明检索成功经验的"相对夹爪-物体几何"比重放记录动作更可迁移（OpenVLA-OFT OOD 24.0%→69.6%，双 GPU 仅 +3.0ms）。WLA 的 4 步 flow DiT 是天然落点。
- 与现有方案差异：上轮 TAM-F 是"检索动作加噪初始化 flow 噪声"（易模式坍塌，B706 已列风险）；本轮升级为 **GST：离线从官方 32k 演示提取 WLA 自己 flow 空间的转向方向集 D={d_m}（按 phase/任务簇组织，CDS 式无监督对比：同任务成功 vs 失败/异任务的动作表示差），在线检索（键复用 OV-Obj 属性向量 + B503 phase + 原型相似度）得到目标几何 g_t，在 4 个去噪步各施加 α_s·Proj_d(g_t) 小幅修正**，α_s 随 flow 步衰减（后段小步防过冲）；检索与 VLA 推理并行（RAAG 式），门控用 κ_ver×检索相似度（RAAG 式 risk gate）。TAM-C（条件 token）保留为安全回退；原始动作重放修剪。
- 技术可行性：中高。需要 hook 进 WLA DiT 前向拿动作表示（官方代码可改）；方向提取需跑通官方模型 + 显存 24–48GB；无训练。
- 所需资源：方向提取 2–3 天；在线转向 2 天；验证 1–2 天。
- 落地步骤：①官方数据过 WLA，取每 flow 步动作表示；②对比成功/失败与任务簇，提取方向集（PCA/对比均值差，~64–256 方向）；③离线检索验证：给 OOD 变体施加转向，OMDT 步骤分变化；④在线接入 chunk 边界 + 风险门控；⑤e-B80。
- 风险：R-B801（本轮最大风险）：4 步 flow 表达力不足/方向不可迁移 → 回退 TAM-C；转向过强致动作不连续（α 调度 + 执行层 lint）；与 Score-Agent 冲突（GST 只在 r_t 低-中风险时用，高风险交给恢复原语）。

**IP-B804 执行层本体修正原语 correct（实时推理×恢复层交点；升级 B702/B501/B406）**
- 动机：SPINDLE（F-B810）证明 0.18M 参数、0.4ms/步 CPU 的命令-运动残差修正可在不重查询 VLA 下补回执行 shortfall（摩擦/衰减/跟踪滞后；LIBERO 注入 +24–32pp、真机 +6.7–13.3pp）。G1 真机同样存在跟踪滞后，而 Score-Agent 现有 A_rec 中 continue 与 re-approach 之间缺一个"轻修正"档位。
- 与现有方案差异：新增恢复原语 `correct`：离线用官方数据/自身 rollout 拟合"命令→实际本体运动"的局部线性模型 + 0.2M 级残差头；每控制步比较预测与测量本体状态，经标定增益反演 shortfall，对当前 chunk 内后续动作施加有界修正；不动 EE 目标语义（不与绝对 EE 控制空间冲突，R-B803）；chunk 交接时用 Feedback Replay（RT²C，F-B811）让新 chunk 继承执行中累计修正，避免不连续。
- 技术可行性：高。纯 CPU <1ms/步；与 ee 控制空间正交（修正发生在"目标→执行"链路，不改目标）。
- 所需资源：数据拟合 1 天；集成 1 天；回放+smoke 1 天。
- 落地步骤：①官方数据拟合 nominal 模型；②自身 rollout 拟合残差；③接入 Score-Agent A_rec 与 chunk 执行器；④e-B82。
- 风险：R-B803（EE 绝对目标与关节层修正耦合：只在观测到跟踪误差 > 阈值时启用，修正幅度有界）；与预取动作缓存冲突（修正作用于执行副本，不回写缓存）。

**IP-B805 实时推理栈 RTX（实时推理主投注；深化 B502/B503 部署线）**
- 动机：6B WLA 单卡多端口（官方 §5 Approach 2 明示共享后端允许，F-B802）需要把延迟杠杆用足；本轮文献给出了经实证的杠杆排序。
- 与现有方案差异：**延迟杠杆优先序**（按实证收益/成本比）：①SAG 投机去噪（F-B812：flow VLA 2.9×、WAM 1.7–3.3×，plug-and-play 训练-free——对 WLA 的 4 步 flow DiT 用 SAG-Residual，接受准则按确定性去噪残差）；②ASQ-FRMP（B703：VLM W4A8、DiT 流步升精度，正交叠加）；③TauPrune token 剪枝（F-B813：training-free 1.86×，异步保留索引与预取天然契合）；④异步 chunk 预取 + 延迟感知（B704 e-B77 升级：DelayOPSD（F-B814）证明陈旧观测在失败 episode 上动作分歧大——预取 chunk 仅在"观测变化 < 阈值 或 phase 未切换"时直接采用，否则作废重算；自蒸馏版列为期权，离线训练不违反合规）；⑤Feedback Replay 式交接（IP-B804）；⑥N 端口共享后端 + 请求队列 + 每端口状态隔离（既有）。
- 技术可行性：高。全部有公开实现或论文方案；SAG/TauPrune 需改 WLA 推理代码（官方仓库可 fork）。
- 所需资源：SAG 集成 2 天；TauPrune 1 天；预取延迟感知 1 天；组合验证 1–2 天。
- 落地步骤：①基线延迟剖面（BF16/ASQ × chunk 8/15/30）；②逐杠杆叠加测加法性；③P99/异常率门禁（§6 可信度）；④e-B83。
- 风险：杠杆间负交互（投机×量化数值域不一致：先各自到 L1 再组合）；接受率过低致 SAG 退化（阈值自适应）；预取作废率过高浪费算力（观测变化阈值调优）。

### 0.2 继承点状态（不推倒重来）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B701 | 官方指标数字孪生 OMDT（上轮主投注） | **保留（核心组件深化为 B802）** | 步骤验证器升级为 Proto-Verify 三通道；OMDT 五层指标/回放/门禁不变 |
| IP-B702 | 部署时 Score-Agent（上轮主投注） | **深化** | A_rec 新增 `correct` 原语（B804）；GST 作为低-中风险时的动作引导层并入决策 |
| IP-B703 | ASQ-FRMP 动作敏感量化（上轮主投注） | **保留** | 并入 RTX 栈第②杠杆；QLoRA 恢复路径不变 |
| IP-B704 | WLA 原生动作/观测适配器（第 0 必过点） | **保留** | PVL 的 L0/L1 主体；异步预取纳入 RTX 第④杠杆 |
| IP-B705 | 离线 Auto-Eval Agent | 保留 | 承担 PVL 各层实验编排 |
| IP-B706 | 测试时记忆 TAM | **深化为 GST** | TAM-C 条件 token 保留为回退；TAM-F 原始动作初始化**修剪**（被检索几何目标+转向取代） |
| IP-B601 | OV-Obj 开放词表物体泛化栈 | 保留 | 属性向量继续作 GST 检索键与 Proto-Verify 特征 |
| IP-B602 | Contact-Token 接触代理令牌 | 保留 | 继续 φ̂ 特征/`correct` 残差输入/恢复触发器 |
| IP-B603 | 质量加权 LoRA 数据飞轮 | 保留 | rollout 质量标签由 Proto-Verify 置信度加权（更稳） |
| IP-B604 | LoRA-MoE 路由 | 保留期权 | 合规歧义未决（Q-B601），默认关闭 |
| IP-B605 | WMA-0 离线合成数据 | 保留期权 | Apache-2.0 但 gated:auto（F-B803）；本轮不激活 |
| IP-B606/B607 | 特征缓存 / 合成数据审计 | 保留 | B606 与 TauPrune 异步索引互补 |
| IP-B304/B404/B401/B402/B403/B405/B406/B501/B503/B306 | 骨干与恢复/合规模块 | 保留 | B404 预算由 OMDT 驱动；B406 与 `correct` 原语合并；B501 R-MPC 仍是高风险档恢复原语 |
| IP-B101/B204/B203/B106/B107/B105/B202/B301/B302/B303/B307 | 主投注头与骨架 | 保留/冻结 | B307 归因喂 Proto-Verify 校准与质量加权 |

### 0.3 本轮修剪（明确不做）

- **TAM-F 原始动作初始化（检索动作直接重放/加噪当 flow 初值）**：RAAG 实证相对几何比重放动作更可迁移；修剪，由 GST（检索几何目标+转向）取代。
- **朴素异步预取（无条件采用陈旧观测 chunk）**：DelayOPSD 实证延迟大时掉分；改为延迟感知门控 + 期权自蒸馏。
- **测试时外部 LLM 规划器 / 每步 best-of-N / 全模型统一 W2A4 / per-task 量化适配器 / 在线权重更新 / WMA-0 测试时 rollout / 4 帧堆叠 / 40ms 硬红线**：全部维持上轮修剪；CDS/RAAG 式训练-free 转向进一步降低了对 best-of-N 的需求。
- **换 VLA 骨干 / 双系统 System2 规划器 / 长上下文视觉记忆（LongContextVLA 式百帧历史）**：延迟与合规不匹配 chunk 评测；进度语义由 Proto-Verify + TAM-C 承担。
- **触觉/力觉硬件加装（RT²C 的 RTM 依赖触觉）**：平台固定；只借其 Feedback Replay 交接思想。
- **新类别零样本操作 / 外部 3D 资产 / 大规模多模态预训练 / 自训视觉编码器**：维持修剪。

## 1. 赛事事实核查表（检索日期 2026-12-03）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B801 | UniBot 排行榜/运行记录仍 "Coming Soon"（"全部参赛模型统一榜单，按平均成功率与步骤分综合排序"文案确认排序键为两者综合，但权重未公布）； leaderboard_data.json 仍无数据 | unibot.unitree.com/leaderboard.html（本轮复核） | 继承/复核 |
| F-B802 | unibot_submission README 未变：4 路 RGB 480×640、EE[6] xyz+rpy、pivot[7]、meta.token 每步校验；§5 评测在 N 台机器人随机顺序进行、须暴露 8765 起连续 N 端口、允许每端口独立进程或共享后端（须并发+状态隔离）；§6 记录每步延迟/波动/动作统计用于结果可信度 | github.com/unitreerobotics/unibot_submission（本轮复核） | 继承/复核 |
| F-B803 | HF API 复核：WLA-1.0-Base Apache-2.0、非 gated、usedStorage 12.47GB（≈6B BF16，sha dedc0612，lastModified 2026-09-28）；WMA-0-Base Apache-2.0、gated:auto、27.25GB；VLA-0 仍 401 | huggingface.co/api/models/unitreerobotics/*（本轮复核） | 继承/复核 |
| F-B804 | unifolm-wla 最后 commit 2026-09-29（PR #14 LoRA finetuning、#15 readme/config 已并入）；open issues #17（无闭环仿真）/#18/#19（臂关节省略）/#20（部署链路）未动；无新工具 | api.github.com/repos/unitreerobotics/unifolm-wla（本轮复核） | 继承/复核 |
| F-B805 | WLA-1.0-Base config（上轮核实）：action_dim 54、horizon 30、DiT-L 16 层、num_inference_timesteps=4（flow 4 步）；官方微调冻结 VLM、只训 action expert/状态投影、24GB 单卡、LoRA 路径已开源 | huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base config.yaml；github unifolm-wla docs | 继承 |
| F-B806 | 最接近公开真机通才榜 RoboChallenge Table30-V2：LoopWAM 43.33%/56.80 第一（上轮核实）；RoboChallenge API 端点本轮探测 404（无公开 JSON 接口） | robochallenge.ai（本轮复核：页面 JS 渲染、API 404） | 继承 |
| F-B807 | 32 任务 info.json 得分点/泛化字段（上轮 31/32 抓取，syring_water 缺失）维持 | unibot.unitree.com/tasks_v2/*/info.json | 继承 |
| F-B808 | RAAG（arXiv:2611.41672，2026-11-30）：训练-free 检索增强动作生成；检索键=夹爪-物体相对几何；冻结 VLA 上 OpenVLA-OFT ManiSkill3 OOD 24.0%→69.6%；按策略风险×检索可靠性门控；单 GPU +38.6% 延迟、双 GPU 仅 +3.0ms（检索并行） | arxiv.org/abs/2611.41672 | 新增 |
| F-B809 | CDS 对比方向转向（arXiv:2611.39249，2026-11-28）：flow matching 空间每去噪步小幅方向偏移；无标签无权重更新；LIBERO 3.7–7.8× 基线成功率；真实 Franka 32%→79% | arxiv.org/abs/2611.39249 | 新增 |
| F-B810 | SPINDLE（arXiv:2611.41225，2026-11-30）：冻结 VLA 的执行层本体修正（0.18M 残差 + 局部线性模型，0.4ms/步 CPU，不重查询 VLA）；执行器衰减/摩擦注入下 LIBERO +17.7–33.3pp；myCobot 240 真机试验 +6.7–13.3pp | arxiv.org/abs/2611.41225 | 新增 |
| F-B811 | RT²C（arXiv:2611.38170，2026-11-27）：异步实时分块中轻量模块按最新反馈修正在途动作，Feedback Replay 使新 chunk 继承前 chunk 修正，避免边界不连续 | arxiv.org/abs/2611.38170 | 新增 |
| F-B812 | SAG 投机动作生成（arXiv:2611.36009，2026-11-26）：对 action DiT 多步去噪做投机采样（SAG-Residual 确定性残差接受 / SAG-Coupling 随机接受），plug-and-play 无需训练；WAM 1.7–3.3×、flow VLA π0.5 2.9×，性能相当 | arxiv.org/abs/2611.36009 | 新增 |
| F-B813 | TauPrune-VLA（arXiv:2611.31954，2026-11-23）：训练-free 感知温度 token 剪枝，语义连续性使保留索引可异步复用；最高 1.86× 加速、成功率近基线 | arxiv.org/abs/2611.31954 | 新增 |
| F-B814 | DelayOPSD（arXiv:2611.30534，2026-11-23）：异步 chunk 执行的陈旧观测问题——规划时/执行时观测的动作预测在自身延迟 rollout（尤其失败 episode）上显著分歧；同步教师 on-policy 自蒸馏修复：SmolVLA 10 步延迟 70.2%→78.7%，真机 46%→62% | arxiv.org/abs/2611.30534 | 新增 |
| F-B815 | GPT-6-Astra 评估报告（arXiv:2610.22471）：12 基准大规模评测后列出的未来方向含 physical-state verification、recovery from irreversible failures、long-horizon preservation of progress；System2(System2)+System1(π0.5) 协同"昂贵但有效" | arxiv.org/abs/2610.22471 | 新增 |
| F-B816 | 其他相关：FoFo 动作引导 patch 分配（arXiv:2611.35694，+2.6ms）；KeyMemVLA 子任务引导关键帧记忆（arXiv:2611.32081）；LongContextVLA 长视觉历史+实时推理（arXiv:2612.03534，缓存复用/并行解码/分组动作 token）；IMPEL 身体部位参与度预测（arXiv:2611.37025，真实 G1 任务）；CAS 反事实动作转向处理指令切换（arXiv:2611.28803，π0.5 5.8%→54.6%） | arxiv.org/abs/* | 新增 |

## 2. 接口与文献要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B801 | 榜单排序键文案确认"平均成功率与步骤分综合排序"，权重未公布 | OMDT 的 Pareto 报告（S 优先、P 并列）维持；Q-B701 仍待澄清 |
| D-B802 | §5 明示共享后端允许（并发+状态隔离） | RTX 第⑥杠杆合规确定性提升；多端口压测必做 |
| D-B803 | WLA flow 仅 4 步、DiT-L 16 层（F-B805） | GST 转向落点只有 4 个，α 调度空间小、工程可控；但表达力是 R-B801 的根源 |
| D-B804 | RAAG：相对几何检索目标 + 风险门控 + 检索/VLA 并行 | GST 检索键用相对几何；门控复用 κ_ver×相似度；检索放 CPU/GPU 流水线 |
| D-B805 | CDS：方向在训练数据上无监督提取、每步小推力 | 方向提取只用官方 32k 演示（合规）；α_s 随 flow 步衰减 |
| D-B806 | SPINDLE：修正不重查询 VLA、0.4ms CPU | `correct` 原语符合 chunk 边界预算；对 ee 控制空间只修执行链路 |
| D-B807 | DelayOPSD：陈旧观测分歧集中在失败 episode | 预取采用条件 = 观测变化 < 阈值 ∧ phase 未切换 ∧ φ̂ 无骤降 |
| D-B808 | SAG：确定性去噪可用残差接受准则 | WLA 4 步 flow 用 SAG-Residual；与 ASQ 组合前先单独过 L1 |
| D-B809 | GPT-6-Astra：verification/recovery/progress 是公认短板 | 主线（OMDT/Score-Agent/Proto-Verify）方向获得独立佐证，坚持不换道 |

## 3. 形式化定义（增量；其余继承 UB-B7 §3）

### 3.1 新增符号
- **原型库**：P_ik = {(μ_ik^j, Σ_ik^j)}_{j=1..J}，J=1–3 个原型/得分点；特征 x = [相对位姿 pose_rel(o_t,g_t), gripper_l/r, z_c, ψ_phase]；φ^proto_ik = max_j exp(−½ d_Mahal(x, μ_ik^j, Σ_ik^j))。
- **三通道融合**：φ̄_ik = w_g·φ^geo + w_l·φ̂ + w_p·φ^proto（默认等权）；κ_ver = f(一致性)：三通道两两一致（|差|<δ）→1.0，两通道→0.6，否则 0.2；κ_ver < θ_low 时 OMDT 降级为仅成功率、Score-Agent 不触发恢复。
- **GST**：方向集 D={d_m}⊆R^{d_a}（单位化）；检索得目标几何 g_t 与相似度 s_t；每 flow 步 s∈{0,1,2,3} 修正 a_s ← a_s + α_s·s_t·1[κ_ver>θ_g]·Σ_m proj_{d_m}(g_t − ĝ_t)；α_s = α_0·γ^s（γ≈0.5）；执行前动作 lint（越界/跳变）不过则回退未转向 chunk。
- **correct 原语**：残差模型 ρ(q_cmd)=q_meas−f_lin(q_cmd)；每步 u_corr = K·(q_meas − q̂_pred)，|u_corr|≤u_max；chunk 交接时 a_next ← a_next + Replay(累计修正)（Feedback Replay）。
- **预取门控**：采用缓存 chunk 条件 C_take = [||o_t − o_pred||<ε_o] ∧ [phase 未切换] ∧ [max|φ̄_t − φ̄_{t−1}|<ε_v]；否则丢弃重算。
- 继承：T_i/φ/φ̂/Ŝ/P̂/C/OMDT/Score-Agent/TAM-C/ASQ-FRMP/Adapter（B7 §3.1）全部保留；TAM-F 符号废止。

### 3.2 优化问题（修订）
max_{θ,φ,ψ,λ,q,α} E_D[1{success} + λ·Σ_k w_k·1{得分点 k}] + β·E_{D_var}[1{success}] + η·E[三通道一致性] − γ·E[latency]
s.t. 继承 B7 全部硬约束（单权重/无在线更新/无外部数据/无 per-task 专家/安全硬约束）；新增：GST 修正幅度 ‖α‖ 有界且经 lint；`correct` 有界且不改 EE 目标；预取作废率 ≤30%；所有新组件过 PVL L0→L3。

### 3.3 算法伪代码

**Algorithm 19: Proto-Verify 三通道验证（B701 步骤验证器升级）**
```
offline: for task i, scoring point k:
    S_succ ← auto_labeled_success_moments(official_demos[i], k)   # B701 标注
    P_ik ← GMM(S_succ, J=1..3)                                    # 相对几何+embedding 特征
online: φ̄_ik, κ_ver ← fuse(φ^geo_ik, φ̂_ik(o_t,z_c,κ), φ^proto_ik(x_t))
    if pairwise_consistency < δ: κ_ver ← 0.2                      # 触发降级
```

**Algorithm 20: GST 转向 + correct 原语 + 预取（Score-Agent chunk 边界升级）**
```
each get_action(obs):
    if cache_valid and C_take(obs): a_chunk ← cache; spawn prefetch(next)   # RTX④
    else:
        g_t, s_t, m_id ← retrieve(key=(OV_attr, phase, proto_sim))          # 与 VLA 并行
        a_chunk ← WLA_flow_steered(obs, g_t, α_s; gate=κ_ver>θ_g ∧ s_t>θ_s) # RTX①+SAG
        if r_t > θ_r: a_rec ← argmax Q(a∈{correct, re-approach, re-grasp, R-MPC, skip, abort})
        if a_rec == correct: enable_residual_corrector(chunk)               # <1ms/步
        cache ← a_chunk; spawn prefetch(next)
    execute with u_corr = clip(K·(q_meas − q̂_pred)); on chunk handoff: Feedback_Replay
    return to_challenge(a_chunk) + meta.token                               # IP-B704 adapter
```

**Algorithm 21: PVL 准入（每组件/每版本）**
```
for comp in candidates:
    L0: unit_tests(comp) must_pass                       # 形状/dtype/token/色彩/端口
    L1: replay(official_32k) → err_EE<5mm, err_rot<2°, ΔP̂≥0, action_MSE 门禁
    L2: real smoke(min_scoreable_episode, tasks=2 known + 1 new) → 回收 rollout 校准
    L3: OMDT_full(comp vs baseline) → Ŝ,P̂ 不降 ∧ C 无异常 ∧ P99 稳定 → 准入; else 影子记录
```

### 3.4 复杂度/开销（增量）

| 项 | UB-B7 | UB-B8 (PRISM) | 说明 |
|---|---|---|---|
| 验证器 | 多任务头 <2ms | **+原型通道 <1ms（马氏距离 J≤3）** | 三通道合计 <3ms |
| GST | TAM-F（修剪） | **检索并行 <5ms 挂钟；转向本身 O(4·d_a) 可忽略** | RAAG 式流水线 |
| correct | 无 | **<1ms/步 CPU** | SPINDLE 量级 |
| 去噪延迟 | 4 步串行 DiT | **SAG 2–2.9×（待 e-B83 实测）** | 与 ASQ 正交 |
| VLM 编码 | ASQ W4A8 | **+TauPrune ≤1.86×（待实测）** | 异步索引 |
| 预取 | 朴素（option） | **延迟感知门控；作废率目标 ≤30%** | DelayOPSD 教训 |
| 工程新增 | +10–15 天 | **+8–11 天**（PVL 1.5、Proto-Verify 2.5、GST 4.5、correct 2、RTX 4；部分并行） | 可压缩至 2 周 |

### 3.5 正确性论证（新增命题）
- **P-B801（PVL 有效）**：若 L1–L3 门禁在首轮真机前拦截 ≥1 个会导致零分/掉分的缺陷（历史：RGB/BGR、token、lower_body），且未拦截项 <20%，则 PVL 达成目的。∎（e-B79）
- **P-B802（Proto-Verify 提升一致性）**：若三通道融合在官方回放 + 160 抽检上宏 F1 ≥0.88（较单通道 ≥0.85 提升）且对换色/材质变体 F1 降幅 ≤5pt，则 Proto-Verify 替换单一验证器；κ_ver 与真机步骤分 Spearman ≥0.7。∎（e-B81）
- **P-B803（GST 有效）**：若离线 OOD 变体上 GST 使 OMDT 步骤分 +≥3pt 且动作 MSE 增幅 ≤5%，真机 smoke 不劣于基线，则 GST 启用；否则回退 TAM-C。∎（e-B80）
- **P-B804（correct 有效）**：注入跟踪滞后下 EE 跟踪误差下降 ≥30%、回放成功率 +≥2pt、无动作异常率上升。∎（e-B82）
- **P-B805（RTX 加法性）**：SAG×ASQ×TauPrune×预取组合端到端加速 ≥2.5×、P99 稳定、Ŝ/P̂ 损失 ≤1pt；任一杠杆单独掉分即剔除。∎（e-B83）
- **P-B701..P-B707** 继承。

### 3.6 风险表（新增）

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B801** | **GST 方向在 WLA 4 步 flow 上不可迁移（本轮最高）** | 离线 e-B80 先行；α 有界+lint；失败回退 TAM-C（已验证路径）；GST 降级为期权 |
| R-B802 | Proto 原型对未见变体漂移 | 相对几何+颜色无关特征；按变体类型分原型簇；低置信降级 |
| R-B803 | correct 与绝对 EE 控制空间耦合 | 只修可测量跟踪 shortfall；幅度有界；不动目标；仅跟踪误差>阈值启用 |
| R-B804 | 预取作废率过高/陈旧 chunk 致执行分歧 | DelayOPSD 式采用门控；作废率监控；延迟大时退同步 |
| R-B805 | SAG 接受率低/与量化数值域冲突 | 残差准则阈值自适应；SAG 与 ASQ 先各自过 L1 再组合；退化即回退串行去噪 |
| R-B806 | 三通道权重过拟合 32 任务 | 等权默认；泛化变体留出评估；红队审核 |
| R-B712 | 继承风险（R-B701..R-B711）维持 | R-B701 由 Proto-Verify 直接缓解；其余照旧 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B79 | PVL 阶梯演练：对 GST/correct/ASQ/adapter 各跑 L0→L3 全流程，记录拦截率与耗时 | 缺陷拦截 ≥1；每层耗时 ≤24h；降级路径可用 |
| e-B80 | GST 离线验证：官方数据提取方向集 → OOD 变体（换色/材质/缺件）转向 vs 不转向 vs TAM-C | 步骤分 +≥3pt、动作 MSE +≤5% 才启用；否则回退 |
| e-B81 | Proto-Verify 消融：几何/学习/原型单通道 × 两两 × 三通道；未见变体鲁棒性；κ_ver 与真机残差相关 | 宏 F1 ≥0.88；变体降幅 ≤5pt；Spearman ≥0.7 |
| e-B82 | correct 注入实验：跟踪滞后/摩擦注入，EE 跟踪误差、成功率、异常率 | 误差 −30%、成功率 +2pt、异常率不升 |
| e-B83 | RTX 组合加法性：SAG/TauPrune/预取门控/ASQ 逐项与组合；chunk 8/15/30 × 1/2/4 端口 | 端到端 ≥2.5×、P99 稳定、Ŝ/P̂ −≤1pt；负交互剔除 |
| e-B84 | 预取采用门控阈值扫描：ε_o/ε_v × 延迟档位，测作废率与执行分歧 | 作废率 ≤30%；失败 episode 分歧不放大 |
| e-B70..e-B78 | 继承 UB-B7（OMDT/Score-Agent/ASQ/adapter/延迟/Auto-Eval） | 判定沿用；e-B72 恢复对比加入 correct 档 |
| e-B50..e-B65 | 继承 UB-B5/B6 | 判定沿用 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 本轮新增工程（B801..B805） | 8–11 天（并行可压至 ~2 周） |
| 方向提取/GST 验证 | 单卡 24–48GB，2–4 天 |
| Proto 原型提取 | CPU 为主，2 天（复用 B701 标注） |
| SAG/TauPrune 集成 | fork unifolm-wla 推理代码，3 天 |
| 真机测试 | 4–6 次（节奏不变：①adapter+base 保底 →②验证器+保守 Score-Agent →③ASQ →④GST/TAM-C+完整红队） |
| 数据 | 官方 32k episodes；无外部数据；GST 方向提取全量 1 遍前向（~1 GPU 天） |
| 总周期 | 离线 6–8 周（与 B7 管线并行推进） |

## 6. 官方测试节奏（更新：明确 PVL 准入）

①第 1 次（保底）：WLA-1.0-Base + IP-B704 adapter（PVL L0/L1 全过）+ 多端口 + OMDT 基线；回收 rollout 校准 Proto-Verify。②第 2 次：+Proto-Verify + 保守 Score-Agent（含 correct）+ 质量加权课程。③第 3 次：+ASQ-FRMP + RTX 基础（预取门控+SAG 若 e-B83 通过）。④第 4 次：+GST（若 e-B80 通过）或 TAM-C 回退 + 完整红队（换色/材质/缺件/遮挡/滑落/人为干扰 CAS 式预案）。④后：质量加权 + 校准 + QLoRA + 原型库更新，全量回归门禁。

## 7. 待官方澄清（新增）
- **Q-B801**：GST 式推理期动作修正（不改动权重、不改 API）是否属于允许的"策略"范畴；动作是否须严格来自单次前向。
- **Q-B802**：共享后端下每端口独立 reset/历史状态的确切验收标准（§5 已给原则，需验收口径）。
- **Q-B803**：人为干扰（human disturbance）场景的具体形式（遮挡/递物/推动？），决定 CAS 式预案设计。
- 继承：Q-B701..Q-B710、Q-B501/Q-B502、Q-B401（最高优先）等全量。

## 8. 来源清单（本轮全部在线核实，检索日期 2026-12-03）

1. UniBot 排行榜（Coming Soon 复核）：https://unibot.unitree.com/leaderboard.html
2. unibot_submission README（接口/端口/§6 复核）：https://github.com/unitreerobotics/unibot_submission
3. HF API（WLA-1.0-Base/WMA-0/VLA-0 状态复核）：https://huggingface.co/api/models/unitreerobotics/{UnifoLM-WLA-1.0-Base,UnifoLM-WMA-0-Base,UnifoLM-VLA-0}
4. unifolm-wla 仓库动态（commits/issues 复核）：https://api.github.com/repos/unitreerobotics/unifolm-wla
5. RAAG：https://arxiv.org/abs/2611.41672
6. CDS：https://arxiv.org/abs/2611.39249
7. SPINDLE：https://arxiv.org/abs/2611.41225
8. RT²C：https://arxiv.org/abs/2611.38170
9. SAG：https://arxiv.org/abs/2611.36009
10. TauPrune-VLA：https://arxiv.org/abs/2611.31954
11. DelayOPSD：https://arxiv.org/abs/2611.30534
12. GPT-6-Astra 报告：https://arxiv.org/abs/2610.22471
13. 其他（FoFo/KeyMemVLA/LongContextVLA/IMPEL/CAS）：https://arxiv.org/abs/2611.35694 , https://arxiv.org/abs/2611.32081 , https://arxiv.org/abs/2612.03534 , https://arxiv.org/abs/2611.37025 , https://arxiv.org/abs/2611.28803
14. 上轮全部来源（官网/任务 info.json/数据集合/WLA server/adapter/issues #16-#20/RoboChallenge/LoopWAM/规则手册）继承 UB-B7 §8，本轮未发现变更。

## 9. 下轮预告与押注

- 优先顺序：**e-B76/e-B79（adapter+PVL，首轮必过）→ e-B80/e-B81（GST/Proto-Verify 离线裁决）→ e-B82/e-B83（correct/RTX）→ 上轮 e-B70..e-B78 回归**；B304 共训并行。
- 修剪维持：上轮全部 + 本轮新增（TAM-F 原始动作初始化、朴素异步预取、长上下文视觉记忆、触觉模块、双系统规划器）。
- 子轮预案：①WMA-0/世界模型/数据；②记忆/长程/适应；③安全/干扰/恢复（CAS 深化）。

**本轮最值得押注（一句话）**：把"**Proto-Verify 三通道原型验证器 + GST 几何引导流空间转向（IP-B802/IP-B803）**"作为唯一主投注前锋——前者用官方演示的成功原型把验证器离线-真机一致性做实、直接拆除 OMDT 与 Score-Agent 的共同命门 R-B701，后者用训练-free 的检索几何目标在 WLA 的 4 步 flow 中每步小幅引导动作（CDS/RAAG 双重佐证），再以 SPINDLE 式 `correct` 原语与 SAG×ASQ×预取门控组成的 RTX 栈兜住实时推理——全部零在线训练、单权重合规，且每个组件都过 PVL 四层门禁才准入。
<!-- ARTIFACT:END -->
