# 灵感循环 · 第 1 轮（UniBot-V1：姿态估计 / 社会影响）

> 检索日期：2026-12-30。  
> 本轮把上轮已核实的 UniBot-V1 事实作为底座，不重复展开赛事情报；新增检索集中在“共享空间中的人机姿态/安全/社会影响评估”。  
> 纠偏：前几轮 DIM-MW / Geo-Flex-GNN（多机意图协同、软组织/几何 GNN）与 UniBot 桌面操作赛题无对应依据，继续删除；上轮主押注 I1（Phase-Integrated Policy）在本轮被重新表述为“姿态/相位显式化”的一个组件，而不是被推翻。

## 1. 直觉解释（先讲人话）

上轮的核心发现是：32 个任务共用一个模型时，难点不只是动作拟合，而是长程阶段的提示坍缩、阶段切换确认和细活接触。但还有一个更深的盲点：**我们一直把机器人当成在“无人的桌面上”完成任务**。UniBot 的五类泛化中有一类叫“人为干扰”；真实部署里，人可能走近、伸手、拿走物体、递东西、在旁边工作，甚至只是看着机器人。一个策略即使成功率更高，如果它在人靠近时仍高速伸手、夹爪对着人手闭合、把注射器或药瓶碰倒，它的“社会影响”也可能是负的。

直觉上，**姿态估计是把“社会影响”从口号变成可测变量的最低成本入口**：  
- 人的手/身体姿态告诉我们“人在哪里、往哪走、是不是要干预/接手”；  
- 物体的 6D 姿态告诉我们“物体是否被抓稳、是否移位、是否放到位、是否倒了/洒了”；  
- 机器人自身的 EE 姿态与夹爪宽度（已有 proprioception）告诉我们“机器人速度、方向、是否正对人或脆弱物体、是否完成阶段”。  

三者放到同一个时间轴，就能把“社会影响”拆成可观测事件：接近距离、朝人速度/急动、夹持前是否确认、人的干扰后多久恢复、是否让出空间、是否把危险物（注射器、药瓶、玻璃杯、插头）留在不安全姿态、是否记录了可识别的人脸/身体。然后用这些事件构造 **社会影响账本（Social Impact Ledger）** 与运行时守卫。它既能用于评估（不只看 success / step），也能用于训练（辅助头/风险惩罚）和部署（PoseGuard 安全层）。

一句话直觉：**先用姿态把“人—物—机器人”的关系测清楚，再谈社会影响；否则所谓社会影响只是不可证伪的形容词。**

## 2. 严谨定义（再讲形式）

### 2.1 姿态状态与不确定性

在时刻 \(t\)，定义姿态状态

\[
P_t = (H_t, O_t, E_t, G_t)
\]

- \(H_t\)：人体/手部关键点集合（2D 像素坐标 + 若可得则 3D 坐标），至少包含左右手腕、手掌中心、指尖、肘、肩、头部/躯干包围盒；每个关键点带置信度 \(c^H_{t,i}\)。
- \(O_t = \{o_t^k\}_{k=1}^{K}\)：任务相关物体 \(k\) 的 6D 位姿（\(R_t^k \in SO(3), p_t^k \in \mathbb{R}^3\)），以及可见性/置信度 \(c^O_{t,k}\)。
- \(E_t = (E_t^L, E_t^R)\)：左右 EE 在 base 系的 6D 位姿，直接由观测字段 `observation.state.left/right_ee_pose_gripper_base` 给出；\(G_t\) 为左右夹爪开度。
- 姿态估计器 \(f_\theta\) 由 4 路相机与历史观测输出 \(\hat P_t\) 及不确定度 \(u_t\)（关键点置信度、6D pose score、时间一致性残差）。机器人自身 EE 姿态优先用 proprioception 真值，视觉姿态只做交叉校验；感知不确定度高时触发保守策略而不是硬判。

### 2.2 社会影响事件（Social Impact Event, SIE）

把 SIE 定义为一个带时间戳、任务、严重度与证据的离散事件集合，至少包含：

1. **接近/越界**：\(1[d_{\min}(t) < d_{\text{safe}}(v_t)]\)，其中 \(d_{\min}\) 是机器人连杆/夹爪到人体/手部的最小距离，\(d_{\text{safe}}(v)\) 随速度增大。
2. **惊扰性运动**：在距人阈值内，机器人 EE 速度、加速度或 jerk 超过阈值，或方向变化过于突然。
3. **不安全接触/夹持**：夹爪闭合时人手在夹持区域内、或机器人主动碰撞、或夹住人/危险物而未检测到。
4. **干扰恢复失败/延迟**：人手进入、拿走物体、遮挡、触碰后，机器人退出等待并在 \(T_{\text{rec}}\) 内恢复任务；记录恢复成功与耗时。
5. **危险物状态**：注射器针尖朝向人/桌边、药瓶/玻璃杯倾倒、液体洒出、插头/电池在异常位置等任务特定风险。
6. **可读性/透明性代理**：轨迹抖动、无意义停留、反复进退、阶段切换犹豫；用于近似“人能否理解机器人意图”。
7. **隐私暴露**：画面中可识别的人脸/身体比例与持续时长；仅作为**待最小化指标**，不用于身份识别。

每个事件写成

\[
e = (\tau, t, \text{type}, \text{severity}, \text{evidence}, \text{confidence})
\]

其中 severity 由任务风险权重 \(h_\tau\) 与事件类型共同决定。**注意**：这些是代理指标，不直接等于真实社会影响；其构念效度必须用真人研究检验。

### 2.3 社会影响分数与约束目标

定义一集任务/场景分布 \(\mathcal{D}\) 上的**社会影响代价**

\[
\mathrm{SIS}(\pi) = \mathbb{E}_{\tau,\xi}\left[\sum_t \gamma^t \left( \sum_e w_e\,\mathrm{sev}(e_t) + w_{\text{rec}} t_{\text{rec}}(t) + w_{\text{priv}}\,\mathrm{exposure}(t) \right)\right]
\]

同时定义**社会加权步骤分**（研究用，不替代官方分）

\[
\mathrm{SWS}(\pi) = \frac{1}{N}\sum_{\tau=1}^{N} h_\tau \cdot \mathrm{step}_\tau(\pi),
\qquad
\mathrm{SCS}_\alpha(\pi) = \mathrm{success}(\pi) - \alpha \cdot \widetilde{\mathrm{SIS}}(\pi)
\]

其中 \(h_\tau\) 为预先声明的任务危害权重（如注射器/药瓶/插电 > 放纸巾/整理文具），\(\widetilde{\mathrm{SIS}}\) 为按 episode 时长的归一化值。最终优化目标写成带约束形式：

\[
\max_\pi\ \mathbb{E}[R_{\text{task}}] + \lambda \mathbb{E}[R_{\text{social}}]
\quad \text{s.t.}\quad
\Pr(\text{severe SIE}) \le \epsilon
\]

**关键定义边界**：官方仍以平均成功率（主）+ 步骤分（次）排名；SIS/SWS 是本轮提出的**附加评估与训练信号**。在未做真人效度验证前，不得用 SIS 宣称“更符合社会期望”，只能报告为可复现的行为代理。

### 2.4 姿态条件化策略与守卫

- **Pose-Phase 头**：在单一策略上增加 phase/progress/contact 辅助头，输入含 \(E_t, G_t, \hat O_t, \hat H_t\) 的 pose tokens；用物体 6D 位姿相对变化与夹爪事件做阶段标签，阶段推进前用视觉/几何完成校验。
- **PoseGuard**：运行时确定性安全层（可与策略解耦），根据 \(\hat P_t, u_t, E_t\) 判定 MONITOR / SLOW / YIELD / RECOVER / RESUME；任何高不确定度或人体接近都向保守侧降级，并记录 SIE。
- **SAP-VLA**：单一模型共享主干，把姿态 token 注入视觉-语言特征；动作损失 + 阶段/进度/接触辅助损失 + SIE 风险头损失；推理时不新增逐任务权重。

## 3. 与赛事、数据和现有工作的对齐

### 3.1 为什么是现在

- UniBot 五类泛化中的“人为干扰”是唯一直接涉及人的类别；而且真实部署中“共享桌面/共享空间”是常态。HARP-Bench（2026-11）把 human-present manipulation 拆成 Cueing / Contribution / Interruption / Co-presence 四类，并报告“更高任务成功率并不必然带来更好安全指标”；RoboNCAP（2026-12）把“会不会为一只手刹车、手离开后能否恢复、是否会通过物体/器具间接伤人”做成标准化评估，发现未加防护的 VLA 在路径遭遇中几乎都会接触，距离刹车后测试的两个策略零归因接触且恢复成功 96%/90%。这说明：**只优化 success/step 会把风险藏起来**。
- 姿态估计已有可落地的基座：FoundationPose（CVPR 2024）支持 model-based/model-free 6D 位姿与跟踪，官方报告在多个 BOP 数据集上强泛化；人体/手部关键点可用轻量检测器，但需处理遮挡、反光、透明物体和低置信度。机器人自身 EE 姿态在官方 state 中已有，不需要额外传感器。
- 社会影响评估方法学可借用 social robot navigation 的评估原则（ACM THRI 2025）：安全、舒适、可读性、空间合规、最小距离、TTC/jerk、真人问卷与算法代理指标并用，且必须验证构念效度、报告分布与偏差。TouchSafeBench（2026）显示当前 VLM 的碰撞 grounding 仍很弱，说明“让 VLM 口头说安全”不够，必须有显式几何/姿态绑定。

### 3.2 本轮本地微审计（详见产物区）

用工作区已有的 12 个任务状态切片（`exp/unibot_states`，每任务 800 帧连续段）与本地排行榜快照做了可复现审计（脚本 `pose_social_audit_r1.py`）：
- 左右夹爪/姿态信号存在明显不对称：HangCup 切片左夹爪全程无变化、ConveyorSorting 切片右夹爪全程无变化、SpellRobot 左夹爪范围仅 0.83（只作切片级诊断，不等同于全任务“从未使用”）。
- 12 个任务切片的简单姿态动态（EE 速度、jerk、反向率）与排行榜成功/步骤分的 Spearman 相关很弱且不显著（\(\rho\approx0.11, 0.15, -0.05\)，\(p>0.6\)）。**负结果**：不能拿简单动态当任务难度或社会风险替身。
- 把 12 个“危险物/精细物相关任务”单独看，模型排序中段发生交换（GigaBrain-0 与 PI-0.5 在 overall 与 hazard 子集上的顺序互换），提示聚合榜会掩盖风险相关差异；但子集是事后定义，不能当正式结论。
- 这支撑本轮策略：姿态估计先服务于**事件账本、阶段校验、安全守卫**，不要直接宣称“姿态动态可预测分数”。

## 4. 本轮可证伪假设

- **H1（姿态→干扰检测）**：相同底座下，引入人体/物体/EE 姿态 token 与 PoseGuard，相比仅 RGB 策略，在 human-present 场景中把机器人归因碰撞/越界率降低 ≥50%，干扰后恢复时延降低 ≥30%，human-present 成功率提升 ≥5 pt，且 clean 场景成功率下降 ≤2 pt。
- **H2（姿态→步骤分）**：用物体 6D 姿态 + 夹爪/EE 事件做 phase/progress 完成校验，相比仅 RGB 的 phase 头，长程任务平均步骤分提升 ≥3 分、阶段切换准确率提升 ≥10 pt；只在 T06 ColorArrangement 等有公开子目标的任务上先验证。
- **H3（守卫成本）**：PoseGuard 异步接入（人体/物体姿态 ≤10 Hz，EE/夹爪 30 Hz）时，p95 端到端延迟增加 ≤100 ms，误停率 ≤5%，且不因过度暂停损失超过 2 pt 官方分；若无法满足，降级为只记录 SIE 不干预。
- **H4（社会感知训练）**：SAP-VLA 的 SIE 风险头/惩罚与姿态 token 相比纯动作微调，在相同算力/数据下降低 SIS ≥20% 且 official success/step 不降；若守卫已足够，则保留守卫、放弃重训。
- **H5（构念效度/社会影响）**：SIE 代理与真人问卷的感知安全/信任/可读性显著相关（预注册方向，Spearman \(\rho\ge0.5\)）；若无关，则 SIS 只能当工程日志，不得作为社会影响结论。

## 5. 本轮创新清单

| ID | 创新点 | 灵感词落点 | 优先级 | 判断 |
|---|---|---|---|---|
| **P1** | **Pose-Ledger**：人体/物体/机器人三姿态流 + SIE/SIS 社会影响账本，先做离线评估与日志 | 姿态估计 + 社会影响 | **P0 / 必做** | 低成本、可审计；为一切后续提供共同度量 |
| **P2** | **PoseGuard**：不确定性门控的运行时社会安全守卫（减速/让出/暂停/恢复确认） | 姿态估计 + 社会影响 | **P0 / 必做** | 与策略解耦、可回滚；直接服务“人为干扰”类别 |
| **P3** | **Pose-Phase**：姿态/6D 物体位姿驱动的阶段/进度/接触校验（上轮 I1 的几何化） | 姿态估计 + 结构 | **P1 / 主押注** | 直接换步骤分；T06 可先验证 |
| **P4** | **SAP-VLA**：单模型姿态条件化（pose tokens）+ SIE 风险头 + 社会约束损失 | 姿态估计 + 预训练/结构 | **P1/P2** | 有潜力但需算力；先离线/仿真消融 |
| **P5** | **Human-Interference Benchmark for UniBot**：按 HARP 四类条件 + 3 个危险任务建仿真/小规模真机基准，配对控制 | 社会影响 | **P1** | 解决公开数据无人干扰的缺口；需真机伦理审批 |
| **P6** | **SIA-Gov**：隐私最小化（只存姿态/特征、不存人脸）、真人信任/可读性研究、公平与劳动影响说明 | 社会影响 | **P0 伴随** | 不做就不能宣称“社会影响” |

**建议组合**：`P1/P2/P6 立刻（零训练/少量 GPU）→ P3 + P5 并行（1 GPU + 仿真）→ P4 视离线/仿真门禁再上`。  
若只能押一个：**P3（Pose-Phase）作为分数主押注，P2（PoseGuard）作为社会影响/安全底线**；两者共享同一套姿态前端与 SIE 日志。

## 6. 修剪：不做什么

- **不把“社会影响”等同于“模型更安全”**：没有真人研究/构念效度验证，只报告为代理指标；不宣称就业、公平、隐私等宏观影响已被本赛题测量。
- **不做人脸识别/身份识别**：姿态估计只输出骨架/手部关键点，不存原始人类视频；不引入生物识别或人口属性推断。
- **不把姿态估计放进 30 Hz 主闭环硬依赖**：姿态前端异步/降采样；安全判定优先用 EE/夹爪 propioception 与保守规则兜底，避免延迟直接拖垮 180 s。
- **不新增逐任务模型/权重**：仍遵循单一模型；任务差异只允许统一本体、统一风险权重元数据（且需在赛前声明），不做 task-specific policy。
- **不在公开数据上假装有人的干扰标签**：官方发布数据没有 human-interference/pose 标签；必须自建仿真/小规模真机实验，并在报告中说明分布与偏差。
- **不照搬上轮已删方向**：DIM-MW / Geo-Flex-GNN 继续删除；不因“姿态”重新包装成多机协同或几何 GNN 跑题。
- **不牺牲官方指标换 SIS 好看**：官方 success/step 必须同表报告；任何守卫导致的分数下降超过门禁则回退。

## 7. 72 小时行动清单

1. 把 `pose_social_audit_r1.py` 扩到 32 个任务元数据/状态（若可得）并输出：左右夹爪活动、EE 速度/jerk/反向率、危险任务标记、与本地排行榜的探索性相关；预注册“不做结论、只做诊断”。
2. 在 2 个代表任务（ColorArrangement、SyringeWaterTransfer）上跑姿态前端原型：人体关键点 + FoundationPose/6D 物体 + EE proprioception；画出遮挡/反光/透明物体的失败案例与置信度分布；先只离线，不接机器人。
3. 写 PoseGuard 的纯 CPU 状态机与单元测试（MONITOR/SLOW/YIELD/RECOVER/RESUME/FAULT），用录制姿态序列回放，统计误停率与漏检率。
4. 在 `unitree_sim_isaaclab` 里搭 3 个任务的 4 类人为条件脚本（Cueing/Contribution/Interruption/Co-presence），先做无真人风险的配对基线。
5. 写出 H1–H5 的预注册、指标定义、样本量与统计方案；准备真人研究知情同意/隐私方案（只存姿态，不存可识别视频）。
6. 产出第二轮：姿态估计误差报告 + 离线 SIE 基线 + PoseGuard 回放数字 + 仿真干扰基线。

## 8. 本轮押注（一句话）

**本轮押注“Pose-Phase + PoseGuard + Pose-Ledger”组合：用人体/物体/机器人三流姿态把“社会影响”变成可审计的 SIE/SIS 日志，用 6D 物体位姿与 EE/夹爪事件提升阶段完成确认（直接服务步骤分），用不确定性门控的保守守卫在不牺牲官方成功率的前提下把人为干扰下的碰撞/越界/恢复失败压下来；在 32 任务、180 秒、单一模型、远程 API 和不公开评测标定的约束下，这是把“姿态估计”与“社会影响”同时落到可验证实验上的最短路径。**

## 9. 当前方案的最大风险

**最大风险是“社会影响”被压缩成姿态代理指标后出现构念效度错位，同时姿态误估会导致误停或漏检真正危险的人体接近——若不用真人研究和不确定性门控严格验证，方案可能既拿不到官方分也保护不了人。**

## 10. 来源（检索日期均为 2026-12-30）

**赛事与数据（沿用上轮已核对，本轮不重复展开）**
- 挑战赛主页：https://unibot.unitree.com/
- 提交接口与观测/动作说明：https://github.com/unitreerobotics/unibot_submission
- 数据集合集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- 数据规模汇总：http://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge
- 上轮一手经验：https://tabtabtab.ai/blog/unibot-challenge ；https://github.com/palontologist/unibot-muscle-memory

**姿态估计 / 共享空间安全 / 社会影响评估（本轮新增）**
- HARP-Bench（human-present manipulation，四类条件与安全指标）：https://arxiv.org/html/2611.11123 （2026-11-08）
- RoboNCAP（接触、恢复与间接风险，距离刹车）：https://arxiv.org/pdf/2612.44596 （2026-12-28）
- FoundationPose（统一 6D 位姿估计与跟踪，CVPR 2024）：https://nvlabs.github.io/FoundationPose/ ；https://openaccess.thecvf.com/content/CVPR2024/html/Wen_FoundationPose_Unified_6D_Pose_Estimation_and_Tracking_of_Novel_Objects_CVPR_2024_paper.html
- Principles and Guidelines for Evaluating Social Robot Navigation Algorithms（ACM THRI 2025，安全/舒适/可读性与真人问卷）：https://dl.acm.org/doi/full/10.1145/3700599
- TouchSafeBench（碰撞 grounding 与安全状态分类）：https://arxiv.org/abs/2605.31196
- Social robot navigation 评测综述（背景）：https://pmc.ncbi.nlm.nih.gov/articles/PMC11086376/

**本地工作区证据**
- `/home/runner/work/xuen/xuen/workspace/exp/unibot_states/*.npz`（12 个任务的连续/随机状态切片）
- `/home/runner/work/xuen/xuen/workspace/exp/unibot_leaderboard_20261102.json`（本地排行榜快照，非官方实时页）
- `/home/runner/work/xuen/xuen/workspace/pose_social_audit_r1.py` 与 `pose_social_audit_r1_out.txt`（本轮可复现微审计）
