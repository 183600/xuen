<!-- IDEA:START -->
# 灵感循环 · UniBot 第 1 轮（灵感词：可用性评估 / 人形机器人 / 常识推理）

> 检索日期：2026-12-27。研究主线从上一轮 GFA-FedDHAS 整体转向 **Unitree UniBot 世界挑战赛（Unitree G1 具身操作）**。本轮目标不是马上堆一个新 VLA，而是先回答：**在成功率不足 30%、步骤分却接近 39 的现实下，哪种改进最可能把“做到一半”转化为“完整做完”？**
>
> 本轮保留上一轮的三项方法论资产：**ABBA 对照与效应量消归因**、**故障播种/扰动课程**、**按阶段门控的风险路线图**；修剪掉与 G1 / UniBot 无关的事件相机、磁场与联邦 GFA 设定，不机械续写。

## 1. 现实锚点：UniBot 到底在考什么

### 1.1 赛制与榜单形态

截至 2026-12-27，公开信息显示：

- **平台**：Unitree G1 人形机器人（双臂 7-DoF ×2 + 夹爪 + 15 维下身形体），桌面操作，32 项真实任务；官方口径约 **3.2 万条演示、169 小时数据**、**5 类泛化场景**（位置变化、干扰物、背景差异、未见物品、人为干扰）。
- **指标**：平均成功率 + 平均步骤分；步骤分给部分完成以信用。榜单为**通才模型**赛道（一套模型覆盖 32 任务），另有单任务调试槽。
- **API 形态**：策略以 websocket 服务形式连接真实机器人，`get_action(obs)` 返回长度为 `T_a` 的动作 chunk；评测器逐块执行完后再请求下一块。策略状态需在 `reset()` 时清空。
- **交互可信度**：官方明确记录每步响应延迟及其波动、返回动作的统计规律性，并可能随成绩展示。

榜单头部快照（来源 S1；数值随评测更新）：

| 排名 | 模型 / 队伍 | 成功率 | 步骤分 | 步骤分−成功率 |
|---:|---|---:|---:|---:|
| 1 | MolmoAct2 / DexHacker | 29.7 | 39.0 | +9.3 |
| 2 | WALLOSS / Generalist Robotics | 28.5 | 38.9 | +10.4 |
| 3 | DreamZero / World Model Lab | 27.9 | 37.9 | +10.0 |
| 4 | spirit / VLAGO | 25.9 | 34.4 | +8.5 |
| 5 | DM / Embodied AI Institute | 23.5 | 31.7 | +8.2 |
| 6 | PI / RoboReasoner | 22.8 | 30.6 | +7.8 |
| 7 | GigaBrain / xembody | 22.6 | 29.5 | +6.9 |
| 8 | GR00T / Humanoid Dynamics | 20.5 | 28.1 | +7.6 |

**第一观察**：前八名步骤分与成功率之差稳定在 **6.9–10.4 分**。这说明模型并非“完全不会”，而是大量回合停在“大部分阶段已做、最后一两步没完成”的状态：抓取后掉落、目标定位错误、遮挡后卡住、阶段冲突、人为扰动后不会恢复，都会产生“高步骤分、低成功率”。这比“从零提升感知语言理解”更接近性价比最高的切口。

### 1.2 数据与接口里被忽略的工程事实

对 HF 上 32 个任务数据集的 `meta/info.json` 汇总（来源 S3）得到：

- **33,276 episodes / 18,282,246 frames / 30 fps ≈ 169.3 小时**，与官方“3.2 万条、169 小时”一致；每任务 969–1,533 条，ColorArrangement 最多（1,533 条 / 625,771 帧），因此此前个别二手说法“每任务仅 44 条”不成立。
- 数据集同时提供关节、末端位姿、相机视频，且含 `state_d435`、`state_torso` 等离线字段；**在线 API 只暴露** 4 路图像（头双目左右 + 双腕）、双臂关节、双末端位姿、双夹爪开度、15 维 `lower_body`、语言指令。两者存在信息落差，必须离线标定、在线轻量推理。
- 动作里 `action.pivot` 的 7 维在示范中高度稀疏（S4：例如 ColorArrangement 的 99% 分位中 vx/vy≈0、angle_z≈0、height 类维度分别约 0.15 与 0.738；仅偶发尖峰；FoldTowel 的某维在 0.12–0.15 间变化）。**G1 在这些数据里本质上是“固定站姿双臂平台”**，不是全身移动操作平台。
- 夹爪指令范围 0–4.5，而状态范围约 −0.1–4.83（数据约定打开≈5.5、闭合≈0）；不同任务/左右手的开合分布差异很大。把“命令阈值”硬编码成接触检测器会失灵——社区 found34 的审计已经实证过：夹爪监督器在 10/32 任务从来看不到 close 指令，另有 3 个任务 close 了但 0 次确认夹持，6 个任务存在 held-width 与量测尺度失配（来源 S5，社区自查，不是官方评测）。
- 社区 found34 在 **单任务调试槽**（非 32 任务榜单）上，用任务特定状态机与颜色伺服把 ColorArrangement 做到过单次 100/100，但也记录了阶段盲推进、颜色-槽位错配、遮挡丢失、重抓失败。它是很好的“失败放大镜”，但不能当作可泛化的主方案，更不能当作官方榜单成绩。

### 1.3 失败机制证据

把外部文献和上述事实并置，瓶颈可以归为四类：

1. **因果状态跟踪 / 阶段冲突**：BeTTER（S8）在多个 VLA 设置中发现词法运动捷径、语义特征坍缩、行为惯性（phase inertia）和阶段冲突（phase conflict）；模型按记忆顺序推进，而不是在每个时刻检查“前置条件是否成立”。
2. **执行与几何**：How VLAs (Really) Work（S10）把开放环境失败归到抓取失败、深度/定位错误、碰撞等执行因素；GigaBrain-0（S12）使用 RGB-D 与生成数据，说明空间与数据覆盖是独立增益项；DreamZero（S7）显示世界动作模型是强路线，但单模型端到端视频推理延迟较重。
3. **干扰/遮挡**：StageCraft（S11）用 VLM 推理在仿真中处理干扰与遮挡带来明显提升；VLA-Arena（S9）把干扰、安全、长程作为独立评测维度；UniBot 的 5 类泛化场景正好叠中这些轴。
4. **可用性却不是“会不会”**：found34 的关节/夹爪标定与阶段审计说明，即使有强先验或任务知识，动作/接触/接口的“可用性”没校准，结果也会被误判、空转、漏抓。可用性评估因此应成为求解器的一等公民，而不只是事后评测指标。

## 2. 三个灵感词的转译

### 2.1 可用性评估（Usability Evaluation）
这里不是问“模型最终成不成功”，而是把成功拆成在线、可测、可干预的三层：

- **物理可用性**：当前候选动作 chunk 是否在可达工作空间内、是否无碰撞、抓取/放置几何是否成立；
- **执行可用性**：接触是否真的建立、夹爪是否夹住、末端是否真的在动、是否卡死、是否快掉了；
- **交互/服务可用性**：延迟是否稳定、动作是否平滑且无离群、N 端口并发是否有状态串扰、失败后是否有界回退。

“可用性评估”于是自然变成 **动作执行前的门控 + 执行中的接触/进度验证 + 有预算的恢复**，而不是又一个 reward model。

### 2.2 人形机器人（Humanoid）
G1 的数据告诉我们一个反直觉事实：**这里的人形优势主要在双臂、头双目与可固定视角，而不在全身运动**。因此：

- 不应押注“把 waist/base 当第七只手”——示范里 pivot 支持太稀，属于分布外，风险高；
- 应押注**双臂角色分配、对称/镜像数据利用、固定视角双目几何、夹爪-腕视差近场验证**；
- 固定站姿反而是礼物：头部相机外参可离线标定后用在线静态使用，无需解决全身漂移下的视觉重建。

### 2.3 常识推理（Commonsense Reasoning）
高价值的常识不是让 VLM 输出一段 Chain-of-Thought，而是可验证的物理与任务因果：

- **前置条件/效果图**：抓取前要“夹爪张开且目标可达”；放置前要“已夹持且目标槽位为空”；插入前要“对齐且无阻塞”；覆盖任务要“先清障、再放置”。
- **物理谓词**：支撑、包含、对齐、竖直、稳定、遮挡、夹持、滑动、碰撞。
- **因果进度单调性与修复**：当人为干扰把物体挪走，旧进度失效，必须从当前世界状态重估下一个子目标，而不是继续执行缓存轨迹。

## 3. 候选路线、演化与修剪

本轮先扩散再收缩。候选及淘汰理由：

| 候选 | 价值 | 判断 |
|---|---|---|
| **可用性门控的因果进度验证与恢复层（UGPC）** | 直接打“步骤分→成功率”缺口；模型无关、可包裹任意基座；轻量 | **保留为主押注** |
| 双目几何锚定的 3D 可操作场 | 解决深度/定位/遮挡；与固定站姿高度契合 | **保留，作为 UGPC 的几何证据层** |
| 双臂对称/镜像等变与角色路由 | 数据免费翻倍、人形形态强先验；实现成本低 | **保留为 P1 训练增益** |
| 反事实阶段课程（跳阶段、前置条件违背、干扰/遮挡） | 直接教因果跟踪与抗惯性；可从示范自动造负例 | **保留，与 UGPC 负例挖掘共用** |
| 训练期潜在世界模型辅助 / 低频重排 | 补动力学；纯 WAM 推理太重 | **降为 P2：只做训练辅助，不做大视频模型在线重排** |
| 全身/躯干当额外操作臂 | 想象空间大 | **修剪/暂缓**：示范 pivot 支撑不足，OOD 与规则风险高 |
| 主动清障/移开干扰物 | 针对干扰场景 | **修剪为轻量版**：先只做遮挡重观察与安全后退；示范中没有清障动作，主动清障缺乏数据 |
| 纯任务特定状态机/颜色伺服 | 单任务调试分高 | **不押注**：found34 已显示能冲单任务高分但难泛化，通用性赛制风险高 |
| 依赖固定夹爪命令阈值的接触检测 | 工程诱人 | **淘汰**：审计已证伪；改为从示范校准的相对动力学+视觉接触 |
| 推理期 14B 级视频世界模型 | 上限高 | **淘汰/延后**：延迟、算力、交互可信度与规则不确定性不划算 |

压缩成一个主押注：**UGPC = Usability-Gated Progress Critic（可用性门控的因果进度验证与恢复层）**。它把“可用性评估”做成在线可执行的门控，把“常识推理”做成语义可验证的子目标谓词与物理约束，把“人形机器人”做成双臂/夹爪/固定头双目的具体观测与动作结构，而不是泛泛地谈概念。

## 4. P0 方案的直觉与形式化

### 4.1 核心对象

设策略 π 在时刻 t 观测到 `o_t`，基座输出候选动作块 `A_t ∈ R^{H×d_a}`（H = action_chunk_size，当前参考实现常用 8）。我们维护：

- 当前回合的语言指令 `ℓ` 与任务因果图 `G = (V, E)`，节点 `v = (g_v, Pre_v, Eff_v)`；
- 视觉/几何信念 `b_t`：头双目点云/物体与槽位、双末端位姿、关节、夹爪开度、上一块执行后的实际位移；
- 连续子目标进度向量 `q_t ∈ [0,1]^{|V|}` 与当前活跃节点 `k_t`；当某个谓词被验证完成后沿边推进；若检测到前置条件被破坏（人为移动、掉落、遮挡导致状态回退），则回退/重新规划活跃节点；
- 候选块可用性 `U_t(A_t) ∈ [0,1]`，由物理几何可用性、接触/执行一致性、进度一致性、动作异常度共同组成；
- 门控决策 `d_t ∈ {EXEC, PREFIX_HOLD, RECOVER, FALLBACK}`。

### 4.2 “可用性”的可操作定义

$$U_t = \sigma\big(w^\top [u_{geo}, u_{contact}, u_{progress}, u_{anomaly}, u_{uncert}]\big)$$

各分量不追求复杂，先可解释、可标定：

- `u_geo`：候选末端路径的可达性（用从示范拟合的 FK/IK 代理或 URDF 检查）、与桌/物体点云的最小间隙、抓取候选的指间距与对向性、放置槽位是否被占/稳定；
- `u_contact`：上块执行后“指令变化 vs 实际末端变化”的停滞比、夹爪指令-开度滞后与平台、腕视图中物体是否随动、是否疑似滑落；从示范按任务/手校准，绝不用固定命令阈值；
- `u_progress`：该块是否朝当前子目标推进（学习 head 或几何谓词变化概率），并检测“已经完成还继续推”“前置条件不满足却直接做下一步”的阶段冲突；
- `u_anomaly`：关节/末端目标是否越过示范分位、块内跳变是否超过示范速度包络、夹爪是否出现非物理指令；
- `u_uncert`：验证置信度；不确定时默认**放行给基座**而不是强行拦截，以避免“惊慌式保守”。

### 4.3 恢复与有界控制

- **块内安全**：`action_chunk_size` 固定不可变，但返回内容可调制。当风险中等时，返回安全前缀（如前 3 步）并用最后一步目标重复填满尾部（等价于在剩余块时长内原地保持），下一次调用即获得新观测；不改 metadata、不违反接口。
- **恢复原语**：轻量、可逆、通用：停/退（沿末端 z/反方向安全撤离）、张爪、重观察（等待新帧）、重新接近、回到策略默认输出；后续可用阶段课程学一个恢复适配头，而不是 32 套手写状态机。
- **滞回与预算**：连续 2 个块低可用性才升级为恢复；单回合恢复次数/时间有上限；用完后原样回退基座策略，确保“最坏不劣于基座”。
- **单模型合规**：优先把进度头/可用性头作为基座 VLA 的辅助头联合训练或蒸馏进同一权重；几何检查为确定性代码，不引入外部大模型调用。若规则只接受一个模型文件，则合并到同一 checkpoint；这一点必须向组委会确认。

### 4.4 训练信号从哪里来（不依赖昂贵在线试错）

- **进度/阶段标签**：用接触事件（夹爪开合 + 腕视随动 + 物体位移）而不是轨迹百分位切阶段；自动切分后抽样人工复核。found34 审计表中有 10 个任务出现非零 percentile 切分（最高接近 100%），阶段标签不可靠，这反面证明事件切分的必要。
- **可用性负例挖掘**（无需真实失败回合）：
  1. 同一示范 chunk 放到**不同子目标阶段**的状态上（阶段错配 / 阶段冲突）；
  2. 把当前目标冻结为上一帧目标（无进展 / 行为惯性）；
  3. 从**其他任务或错误目标**取统计相似的动作块（目标错配）；
  4. 对示范 chunk 注入越界/抖动/乱序（动作异常）；
  5. 前置条件被视觉破坏的片段（未夹持却执行放置；槽位被占却压入）。
  正例 = 示范中确实推进当前子目标的 chunk。训练排序/二分类头，使其给正例高于负例；在留出任务上校准阈值。
- **课程式因果负例**：从示范中段开始（prefix-skip）并只给当前子目标；人为制造“物体已提前移动/遮挡/多一个干扰物”的片段，教进度头检查世界而不是记顺序。该数据构造与镜像增强共享，不需要新机器人数据。
- **3D/几何证据**：头双目离线标定外参/尺度，在线只跑轻量深度/分割（或缓存式特征）；若标定误差大，先用相对深度 + 末端定位，不让几何低置信度阻塞基座。

### 4.5 实验路线与止损线

- **G0 离线**：在留出任务上验证进度头/可用性头：阶段识别 F1、负例检测 AUROC、与 found34 飞行日志的接触审计外部一致性；用示范回放合成块做离线重排排序准确率。先要求可用性头 BF16/INT8 推理不显著增加延迟。
- **G1 T06 ColorArrangement 单任务调试槽**：只作为“有公开/可信阶段分且社区已有失败记录”的试验台；验证谓词、遮挡、槽位占用与门控。避免把颜色/槽位硬编码为产品逻辑。
- **G2 接触丰富任务**：优先 SyringeWaterTransfer / PlugCharger / PlugInEthernet 这类插入/接触任务，因为社区审计显示接触监督器普遍失效；检验我们的事件校准接触状态。
- **G3 多任务与泛化**：再上 PackPhone / FoldTowel 等长程/双臂任务，最后进入 32 任务正式评测。
- **门控/止损**：若留出任务可用性 AUROC < 0.75，或 live 中触发恢复后的成功率低于“直接放行”，或延迟 p95 增加超过阈值而分数无提升，停止该版本，退回“仅安全门控/仅数据增强”的轻量方案。实验取 ABBA 式配对块随机，报告效果量与置信区间，而不是只看单次最高分。

## 5. 风险与未知

1. **最大风险（一句话）**：门控/恢复若误判过多，会把可用性评估变成“惊慌失措式保守”——频繁停、退、张爪，反而丢掉部分分与时间。缓解是低置信度放行、滞回、恢复预算、时间预算与最坏情况回退基座；任何拦截必须比“继续执行”有可测收益。
2. **规则不确定性**：赛事“单个通才模型”是否允许多头/多个 checkpoint/外部辅助模型、是否允许任务级提示或内部状态机、是否依赖任务 ID，目前未从官方规则中核实；先按“一个 checkpoint + 确定性几何代码 + 无任务 ID 硬编码”设计。
3. **标定不确定性**：在线 API 不提供相机内外参和 `state_d435`；双目尺度/外参必须离线估计并只依赖固定站姿。若标定不稳，3D 分量降级，只用相对几何与末端状态。
4. **接触感知薄弱**：只有夹爪开度、关节/末端状态与视觉，没有力/触觉；必须用相对动力学+视觉，不把单帧阈值当真。
5. **评测噪声**：现场 episode 数少、扰动随机；小样本的“+5 分”可能是噪声。正式结论以预注册的多任务配对实验和效应量为准，单任务实时调试只作诊断。
6. **数据覆盖偏差**：多数演示背景干净、无人为干预；课程增强可能引入伪影。需在真实扰动回放与留出任务上检验，不以离线 loss 代替 live。

## 6. 本轮结论（一句话押注）

**最值得押注的是把“可用性评估”做成可包裹任意基座策略的因果进度验证与恢复层（UGPC）：先用物理/接触可用性门控和预算化恢复，把榜首约 9.3 分的“步骤分−成功率”缺口转化为完成率，再叠加镜像/反事实课程与固定双目几何增强。**

## 来源（全部检索于 2026-12-27）

- **S1** UniBot 官网、任务说明、排行榜、运行记录：https://unibot.unitree.com/ 、https://unibot.unitree.com/challenges.html 、https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html
- **S2** UniBot 提交模板（接口、观测/动作目录、chunk 语义、端口、交互可信度）：https://github.com/unitreerobotics/unibot_submission ；示例策略：https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py
- **S3** UniBot-V1 数据集集合与 32 任务元数据：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；各任务 `meta/info.json`（如 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement/raw/main/meta/info.json ）
- **S4** 数据集结构、手部约定、示范统计：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement （README 与 `meta/stats.json`）
- **S5** 社区 found34 复现、T06 日志、监督器审计与实时飞行数据：https://github.com/palontologist/unibot-muscle-memory ；https://huggingface.co/palontologist/found34-muscle-memory ；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- **S6** MolmoAct2：https://arxiv.org/abs/2605.02881
- **S7** DreamZero：https://arxiv.org/abs/2602.15922 ；https://dreamzero0.github.io/
- **S8** BeTTER: Unmasking the Illusion of Embodied Reasoning in VLA Models：https://arxiv.org/abs/2604.18000 ；https://github.com/BeingBeyond/BeTTER
- **S9** VLA-Arena：https://arxiv.org/abs/2512.22539
- **S10** How VLAs (Really) Work In Open-World Environments：https://arxiv.org/abs/2604.21192
- **S11** StageCraft：https://arxiv.org/abs/2603.20659
- **S12** GigaBrain-0 / 0.7：https://gigabrain0.github.io/ ；https://arxiv.org/abs/2510.19430 ；https://arxiv.org/abs/2608.15875
- **S13** Wall-OSS-0.5 / WALL-OSS-1.0：https://arxiv.org/abs/2605.30877 ；https://x2robot.com/blogs/wall-oss-1-en/
- **S14** UnifoLM-VLA-0：https://github.com/unitreerobotics/unifolm-vla
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 第 1 轮产物：可用性评估驱动的因果进度验证与恢复层（UGPC）

> 检索日期：2026-12-27。灵感词：**可用性评估 / 人形机器人 / 常识推理**。本文件为第 1 轮创新点清单与执行规格；所有外部数字均标注来源；官方未公开或仅社区提供的信息明确标为“未独立核实/推断”。本轮尚无自跑 live 结果，所有性能数字均来自公开证据或社区调试记录。

## 0. 结论与当前押注

- **当前主线**：先不重训一个超大 VLA/WAM，而是做 **UGPC（Usability-Gated Progress Critic）**：对任意基座策略输出的动作 chunk 做在线物理/接触/因果进度可用性评估；低可用性时有界恢复，不确定时放行。
- **一句话押注**：**把“可用性评估”做成可包裹任意基座策略的因果进度验证与恢复层，先兑现榜首约 9.3 分的“步骤分−成功率”缺口，再用镜像/反事实课程与固定双目几何增强基座。**
- **最强约束**：单模型/通用性规则、在线延迟与交互可信度、没有力/触觉、在线 API 不提供相机外参和 `state_d435`。因此方案按“低置信度放行 + 有界恢复 + 最坏回退基座 + 无任务 ID 硬编码”设计。
- **已修剪**：不押全身/腰部代偿、不押在线 14B 视频世界模型、不押主动清障、不押任务特定状态机、不押固定夹爪阈值接触检测。

## 1. 已核实基线与约束

### 1.1 赛事与榜单快照

- 平台/赛制：Unitree G1，32 项真实桌面任务，5 类泛化场景（位置变化、干扰物、背景差异、未见物品、人为干扰），官方口径约 32,000 条演示 / 169 小时（S1）。
- 指标：成功率 + 步骤分；通才模型赛道；另有单任务调试槽。
- 榜单前八（S1，检索 2026-12-27；会随评测更新）：

| 排名 | 模型 / 队伍 | 成功率 % | 步骤分 | 步骤分−成功率 |
|---:|---|---:|---:|---:|
| 1 | MolmoAct2 / DexHacker | 29.7 | 39.0 | +9.3 |
| 2 | WALLOSS / Generalist Robotics | 28.5 | 38.9 | +10.4 |
| 3 | DreamZero / World Model Lab | 27.9 | 37.9 | +10.0 |
| 4 | spirit / VLAGO | 25.9 | 34.4 | +8.5 |
| 5 | DM / Embodied AI Institute | 23.5 | 31.7 | +8.2 |
| 6 | PI / RoboReasoner | 22.8 | 30.6 | +7.8 |
| 7 | GigaBrain / xembody | 22.6 | 29.5 | +6.9 |
| 8 | GR00T / Humanoid Dynamics | 20.5 | 28.1 | +7.6 |

可用性切口：前八名步骤分−成功率差为 **6.9–10.4 分**，说明大量评测回合完成了一部分阶段却未完成最终目标；把“部分完成”转成“完成”不必先重做感知语言预训练。

### 1.2 数据事实（HF 32 个 `meta/info.json` 汇总，S3）

| 项 | 数值/说明 |
|---|---|
| 任务数 | 32 |
| 总 episodes | **33,276** |
| 总 frames | **18,282,246**（30 fps，≈ **169.3 小时**） |
| 每任务 episodes | 969（PaperCupStacking）–1,533（ColorArrangement）；多数约 1,000 |
| 示范规模校验 | 与官方“3.2 万条 / 169 小时”一致；二手来源的“每任务 44 条”不成立 |
| 机器人元数据 | 31 个任务为 `unitree_g1`，FoldTowel 为 `unitree_g1_8520`（硬件/固件版本差异需核对） |
| 代表任务 | ColorArrangement 1,533 eps / 625,771 frames；PackPhone 1,016 / 888,914；SyringeWaterTransfer 1,034 / 474,353；FoldTowel 1,053 / 814,363；HangCup 1,043 / 194,564；PlugInEthernet 1,009 / 496,037 |
| 观测（数据离线） | 头双目 rectified 480×640、双腕 480×640、ARM 7×2、EE pose 6×2、夹爪 1×2、`lower_body` 15、`state_d435`/`state_torso` 离线字段等（S4） |
| 在线 API 可得 | 只有 4 路图像、双臂 ARM 7×2、双 EE pose 6×2、双夹爪状态、`lower_body` 15、语言；无 `state_d435`/`state_torso`、无相机内外参、无深度图（S2） |

**数据分布证据（示范统计，S4；用于修剪“全身操作”假设）：**

- `action.pivot`（7 维）几乎不走动：ColorArrangement 的 q50 约 `[0,0,0,0,0.15,0,0.738]`，q99 中 dim0/1≈0、dim2≈0.002、dim4=0.15、dim6=0.738；仅极少数帧 angle_z 尖峰到 ±0.8。SyringeWaterTransfer 同样极稀疏。FoldTowel 的 dim4 在 0.12–0.15 间有变化、dim2 偶发；其余任务类似。
- `lower_body`（15 维）主要是固定站姿微调（腿/腰小幅变化），不是步态或大范围躯干操作。
- 结论：**示范支持固定站姿的双臂操作**；把 waist/pivot 当“额外操作臂”缺乏数据支持且属于分布外。
- 夹爪：数据约定打开≈5.5、闭合≈0；demo 动作 `left/right_gripper` 范围 0–4.5，状态约 −0.1–4.83；不同任务/手分布差异大（例如 ColorArrangement 左夹爪动作中位约 4.39[多张开]，PackPhone 左夹爪中位约 0.95[多闭合]，社区审计还显示不同任务命令中位 0.376–4.408）。**不能跨任务用固定 `close_cmd_max=0.5` 阈值。**

**社区证据（非官方榜单，来源 S5）：**

- found34 声称在 **单任务调试槽**（其称为 `T06`）实跑 ColorArrangement：阶段分 red→rightmost 30、green→middle 30、yellow→leftmost 40；修复后 7 条长回合得到 100（2 次）、60（4 次）、30（1 次）。其 `scoring.json` 注记“官方评分细则由组委会于 2026-12-22 提供”，但无公开官方文档可独立核验；其余 31 个任务的 `scoring.json` 为推断（`inferred: true`）。
- 32 任务监督器审计：25/32 任务有飞行数据；10 个任务“从来看不到 close 指令”，3 个“有 close 但 0 次确认夹持”，6 个 held-width 与量测尺度失配；审计表中 10 个任务存在非零 percentile 切分（部分接近 100%）。结论不是“这家方案差”，而是**接触监督极易因跨任务/左右手标定而失效**——这正是本轮要做事件驱动校准的原因。
- 审计还记录了 7 个任务没有飞行数据：ArrangePlates、FoldTowel、FruitCollection、FruitSorting、OrganizePencilCase、SpellRobot、StackBowls。

### 1.3 在线策略接口与提交约束（S2）

`metadata` 必须提供：`control_space`（`"joint"` 或 `"ee"`，互斥）、`obs_delta_indices`（决定发送哪些 obs 与每键时序叠帧；`language` 必须 `[0]`）、`image_resize`（每个声明图像键的 `[h,w]`）、`action_chunk_size`（`T_a ≥ 1`）、`token`。

- 观测键：`observation.images.cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`；`observation.state.left_arm/right_arm`、`left_ee_pose_gripper_base/right_ee_pose_gripper_base`、`left_gripper/right_gripper`、`lower_body`；`observation.language`。
- 动作键：`action.left_gripper`(1)、`action.right_gripper`(1)、`action.pivot`(7) 两种空间都必填；joint 模式额外 `action.left_arm/right_arm`(7×2)，ee 模式额外 `action.left_ee_pose_gripper_base/right_ee_pose_gripper_base`(6×2)。`meta.token` 必须每步携带。
- 语义：`get_action(obs)` 一次返回长度为 `T_a` 的 chunk；评测端顺序执行完该 chunk 后才再次调用。**因此无法在 chunk 内部打断执行**，只能通过返回内容（如前缀+保持尾）调制有效提交长度。
- 服务：每个机器人一个端口，需暴露 N 个连续端口（从 8765 起，N 由组委会另行公布）；共享后端必须处理并发并严格隔离每端口 episode 状态；`reset()` 每回合开始调用一次。
- 可信度：官方记录每步延迟与波动、动作统计规律性，并可能公开展示。延迟毛刺/异常动作即便不影响成功率，也可能降低可信度。

### 1.4 评分与信息落差

- 公开可确认：**步骤分存在且给部分完成计分**（榜单差异即证据）；T06 ColorArrangement 社区转述的阶段分 30/30/40（未独立核实）；其余任务官方明细、步骤分公式、是否允许辅助模型/多头/多 checkpoint、是否按任务 ID 评测，均未从公开规则核实（飞书规则页抓取返回空/防爬，S1 页面动态渲染）。这些列为未解问题，不写死到方案中。
- 离线数据有 `state_d435`、`state_torso`、头双目 rectified，但在线只有 `cam_left_high/cam_right_high` 等 4 路图；若直接照搬离线相机坐标，会有部署落差。需要用固定站姿 + 离线标定来补，或者降级到相对几何。

### 1.5 外部证据（技术路线判断）

- MolmoAct2（S6）：动作推理/深度 token 路线，榜单第一；说明显式空间/动作推理有收益。
- WALL-OSS（S13）：开源技术报告路线，榜单第二；可作为可研究/可微调的基座候选（权重/许可需再核）。
- DreamZero（S7）：World Action Model，榜单第三；说明世界动力学价值，但大视频模型在线推理代价高。
- GigaBrain-0/0.7（S12）：世界模型生成数据 + RGB-D 等；说明数据覆盖/空间输入重要。
- BeTTER（S8）：阶段冲突、行为惯性、语义坍缩、词法运动捷径；支持“因果进度验证”必要性。
- VLA-Arena（S9）、How VLAs (Really) Work（S10）、StageCraft（S11）：干扰/遮挡、抓取/深度/碰撞、长程安全等是系统瓶颈；StageCraft 用 VLM 推理抗干扰，但依赖大模型与上下文。
- UnifoLM-VLA-0（S14）：宇树自身开源 VLA 路线，适合作为需核实许可/权重的候选基座。

## 2. 创新点清单（持续迭代）

### 2.0 总表

| ID | 名称 | 灵感词 | 优先级/状态 | 技术可行性 | 本轮决策 |
|---|---|---|---|---|---|
| **I-01** | **可用性门控的因果进度验证与恢复层（UGPC）** | 可用性评估 + 常识推理 + 人形机器人 | **P0 / 主押注 / 新增** | 高（冻结基座版）；中（单 checkpoint 联合训练） | 进入详细设计与 G0-G2 验证 |
| **I-02** | 固定头双目 3D 可用性场 | 人形机器人 + 可用性评估 | P1 / 新增 | 中（标定风险） | 作为 I-01 几何证据层；失败则降级 |
| **I-03** | 双臂对称/镜像等变与角色路由 | 人形机器人 | P1 / 新增 | 中高（关节镜像需运动学校验） | 与 I-04 共用数据管线 |
| **I-04** | 反事实阶段课程与负例挖掘 | 常识推理 + 可用性评估 | P1 / 新增 | 高（阶段跳/负例）；中（生成式扰动） | 先做真实可验证的变换 |
| **I-05** | 训练期潜在世界模型辅助 | 常识推理 | P2 / 探索 | 中低（算力/收益未证） | 只做训练辅助，不做在线视频重排 |
| **E-01** | 服务/交互可用性工程 | 可用性评估 | P0 支撑件 / 新增 | 高 | 即刻落地，不等模型 |

**暂缓/修剪清单：**

| 方向 | 原因 | 处置 |
|---|---|---|
| 腰部/躯干作为额外操作臂 | 示范 pivot 极稀疏，FoldTowel 等仅小幅变化；分布外风险高 | 暂缓，不投入主实验 |
| 主动清障/把干扰物挪开 | 示范中没有清障动作；可能违反任务语义/扣分 | 仅做“遮挡重观察+安全后退”轻量版，其余暂缓 |
| 纯任务特定状态机/颜色伺服 | found34 单任务可冲 100，但泛化与通用性赛制风险高 | 不进入主提交；只做调试探针 |
| 推理期 14B 视频世界模型 | 延迟、算力、交互可信度不划算；DreamZero 证明路线但不等价于可部署 | 延后；改 I-05 训练辅助 |
| 固定夹爪命令阈值接触检测 | 审计已证 10/32 任务失效、3 个有 close 无确认、6 个尺度失配 | 淘汰，改事件/相对动力学 |
| 上轮事件相机/磁场/GFA 联邦 | 与 UniBot 模态和任务无关 | 修剪 |

### 2.1 I-01：可用性门控的因果进度验证与恢复层（UGPC）【P0】

- **动机**：榜单步骤分−成功率缺口 6.9–10.4 分；BeTTER 证明 VLA 存在阶段冲突/惯性；社区审计证明夹爪-接触标定和阶段推进容易失效；StageCraft/How VLAs 说明干扰/遮挡/抓取/深度是主要瓶颈。现有头部方案公开信息中没有面向 UniBot 的轻量在线可用性门控与预算化恢复层；把两者做成模型无关层，能最快检验“把部分完成转成完成”的假设。
- **与现有方案差异**：
  - 对比基座 VLA/WAM：不改其感知语言主干；在动作块级别加物理/接触/因果进度验证与可逆恢复，可叠加在 MolmoAct2/Wall-OSS/DreamZero/GigaBrain/UnifoLM 等之上。
  - 对比 found34：不做任务 ID 路由与手写阶段状态机；谓词从语言/场景/示范事件得到；接触检测按事件与相对变化校准；可用性头/进度头用负例挖掘学习。
  - 对比 StageCraft：不修改环境、不做大 VLM 上下文推理；在线只做轻量头与确定性几何检查，恢复通过短原语完成。
  - 对比 BeTTER：把“诊断失败”变成“在线拦截与修复”。
- **技术可行性**：**高（MVP）**。需要的全部观测在 API 中都有；chunk 语义允许“安全前缀+保持尾”；33k 示范足够训练轻量头/拟合 FK-IK 代理/校准夹爪；不需要力传感器或新硬件。**中等（完整单 checkpoint 版）**：把辅助头联合训练/蒸馏进基座需开放权重与 GPU；若规则或权重受限，先做冻结基座的轻量版。
- **所需资源**：
  - 数据：32 个 HF 任务全部示范（流式/抽帧）；found34 公共 live flights 只作**外部验证/校准体检**更好，避免污染；人工抽检约 100–200 帧做标签质控。
  - 算力：1 张可跑基座的 GPU + 轻量头训练；无需视频扩散大模型。
  - 接口：4 路图 + 双末端/夹爪/语言；`T_a=8`；每端口独立状态；N 端口并发架构见 E-01。
  - 基座：优先开源可训练 VLA（UnifoLM-VLA-0 / Wall-OSS-0.5 等，权重与许可待核实）；若不可用，冻结已有策略做 Tier-0 安全恢复版。
- **落地步骤**：
  1. **接口与日志（半天–1 天）**：用 `run_server/run_client` 跑通当前基座；核对 `cam_left_high/right_high` 与离线头双目对应、夹爪单位、pivot 各维语义；记录每 chunk 的 obs、候选动作、实际末端位移、夹爪状态、延迟到 JSONL。
  2. **谓词本体与任务图（2–3 天）**：建立约 15–25 个物理/任务谓词（held/at/on/in/aligned/inserted/upright/clear/open/closed/occluded/moved 等）；由语言指令+任务名+示范接触事件生成 32 个有向子目标图；多改写只解析语义不匹配字符串；未知任务/未见物体用开放词表回退。
  3. **离线进度/可用性头（3–5 天）**：按接触事件切阶段（非百分位）；构造 5 类负例（阶段错配、冻结/惯性、错任务错目标、动作异常、前置条件违背）；训练进度头与可用性排序头；做**留一任务**评估。
  4. **几何层（2–4 天）**：用示范的（7 关节 ↔ EE 位姿）训练 FK/IK 代理，或用官方 URDF 做解析运动学；离线标定固定头双目外参/尺度；实现可达性、最大关节分位包络、末端路径与场景点云间隙、抓取指距/对向性检查；低置信度不拦截。
  5. **接触层（2–3 天）**：按任务/手用示范拟合指令开合分界（例如 2-means 中可分性）与“close→gap 平台/随动”事件；实现停滞、滑落、漏抓、插入阻力信号；用 found34 飞行记录做外部一致性检验。
  6. **门控与恢复（3–5 天）**：融合 U 分数；滞回+预算；实现安全前缀+保持尾、后退、张爪、重观察、重抓、回退基座；把全部决策写入可回放日志。
  7. **Live 验证（按槽位）**：先 T06 ColorArrangement 单任务测试谓词/遮挡/接触；再选接触丰富任务（SyringeWaterTransfer / PlugCharger / PlugInEthernet）；之后多任务 A/B。
  8. **单模型化**：将进度/可用性头蒸馏或作为辅助头并入基座 checkpoint（LoRA/adapter 也可）；几何层保留为确定性代码；全程无外部大模型/网络调用。
- **风险与缓解**：

| 风险 | 概率/影响 | 缓解 |
|---|---|---|
| 误报导致频繁停/退/张爪，成功率反降 | 高/高 | 低置信度放行；非对称阈值；连续低分才升级；恢复预算/时间上限；用完回退基座；live 设 kill-switch |
| 违反“单模型/通用性”规则 | 中/高 | 设计成单 checkpoint 多头/LoRA + 确定性几何；不使用任务 ID 查表；向组委会确认多模态头/辅助检查是否允许 |
| 接触检测不准 | 中/高 | 事件+相对动力学+视觉；按任务/手校准；不用固定阈值；found34 飞行数据只做外测；高风险动作仅降级为“保持+重观察” |
| 双目标定失准 | 中/中 | 固定站姿离线标定；置信门控；失败时只用相对几何/末端状态；不让 3D 低置信度阻塞 |
| 基座微调灾难性遗忘/算力不够 | 中/中 | 先冻结基座只训小头；LoRA/adapter；A/B 验证后再说全量微调 |
| 额外延迟影响可信度 | 中/中 | 每 chunk 一次而非每步；轻量头在小图上；不下发冗余相机/堆叠；预热/固定 shape；测 p95 |
| 语义错误无法靠简单恢复纠正 | 高/中 | Tier-1 用进度/错误 token 条件化基座（可训练 adapter）；Tier-0 只做接触/安全恢复，不承诺语义纠错 |
| 对 32 任务/评测过拟合 | 中/中 | 留一任务验证；开放词表回退；不以 T06 硬编码；多任务统计与置信区间 |
- **验收指标（建议预注册阈值）**：
  - 离线：留一任务进度/阶段 F1 ≥ 0.70；负例/不可用动作检测 AUROC ≥ 0.80；校准误差 ECE ≤ 0.10；FK/IK 代理末端误差在校准阈值内（如 <1 cm / <5°，视验证结果定）。
  - 在线：相对基座，多任务试点成功率绝对提升 ≥ 3 分，或步骤分提升 ≥ 4 分，且延迟 p95 不显著劣化；恢复成功精确率 ≥ 0.60；基座原有成功回合的回退/干扰率 ≤ 5%。小样本必须报告置信区间/效应量，不能只看单次最高分。
  - 止损：若留出任务 AUROC <0.75，或 live 中门控组不优于直接放行，停止该版本并转 Tier-0/数据增强。

### 2.2 I-02：固定头双目 3D 可用性场【P1】

- **动机**：在线没有深度图/相机参数；GigaBrain-0 使用 RGB-D，How VLAs 把深度/定位列为失败主因；MolmoAct2 的深度/动作推理 token 也说明空间表征有用；而 UniBot 恰好提供 rectified 头双目与双末端位姿，固定站姿让离线标定可持续使用。
- **与现有方案差异**：不是把 2D 图直接喂 VLA 期待它隐式学会 3D，也不是用大视频模型生成未来；而是从固定双目+末端运动学得到显式**可达性/间隙/抓取指距/槽位占用/遮挡**分数，作为 I-01 的可解释几何证据，也可选作为基座的空间辅助 token。
- **技术可行性**：中。标定是核心：离线有 `state_d435`、`state_torso`、EE pose 与全帧图，可用于求相机外参和尺度；但需先验证 `cam_left_high/right_high` 与 `head_stereo_left/right` 的精确对应及 rectification；在线 resize 会改变内参，需按实际发送分辨率重新标定。透明/反光物（针筒/水、玻璃、金属）深度可能差。
- **所需资源**：100–300 帧带末端投影的离线标定样本；轻量视差/深度模型或单目 metric depth 备选；物体分割/开放词表检测（SAM 类或轻量检测器）；1 GPU 推理；无需新机器人数据。
- **落地步骤**：
  1. 对比 API 图与离线头双目，确认像素/通道/翻转/帧时间对齐；在 resize 后的图像上重标内参。
  2. 用多帧 EE pose 与头图上的末端投影做离线外参/尺度标定，检查重投影误差。
  3. 构建桌面平面、物体 2D/3D 框、槽位区域、遮挡掩码；输出 graspability、slot-occupied、clearance、reachable mask。
  4. 先以“特征/谓词概率”接入 I-01；若稳定，再以辅助 token 形式训练进基座。
- **风险与缓解**：标定漂移（只用固定站姿；在线监测 EE 投影残差）；透明/反光（不确定性高时降级 2D/相对几何）；遮挡（双腕相机近场补充，头双目见全局）；计算延迟（按 chunk 频率跑，或只在关键子目标前跑）。
- **验收**：离线重投影误差达到可用阈值；对槽位占用/抓取可用性的人工抽检一致率达到可接受水平；在 I-01 消融中 3D 特征带来可测增益，否则降级。

### 2.3 I-03：双臂对称/镜像等变与角色路由【P1】

- **动机**：G1 为双臂人形，任务中存在大量双手/对称/空间位置变化（ArrangePlates、FoldTowel、ZipUp、StoreCups、StackBowls 等）；5 类泛化中包含位置变化与未见物品。左右镜像等变能免费扩充有效数据，并让策略在“目标在另一侧”时不必重学；显式角色（支撑/操作）可减少双臂互相干扰。
- **与现有方案差异**：常见做法把左右臂拼成一个动作向量，不做对称性约束；我们显式构造镜像数据与等变损失，并学习/推断“哪只手支撑、哪只手操作、谁先动”的角色路由，服务双臂协调与碰撞避免。
- **技术可行性**：中高。图像水平翻转+左右相机互换+语言 left/right 互换容易；末端/物体 3D 镜像（y→−y，姿态符号相应变换）也容易；**关节空间镜像**要小心：不能简单互换左右臂关节角，需用 URDF/FK 推镜像关节位或改用 EE 动作空间/IK 代理验证；否则会造出错误标签。
- **所需资源**：全部示范（无需新数据）；URDF 或从示范拟合的 FK/IK；数据增强/训练算力；可选角色标注（可从夹爪接触和运动能量自动近似）。
- **落地步骤**：
  1. 实现视觉/语言镜像与左右相机交换；验证任务语义（例如“右到左排红绿黄”镜像后变为“左到右排红绿黄”，成功条件相应镜像）。
  2. 用 URDF/IK 或 FK 代理求关节镜像映射；在示范上离线检查镜像后的 EE 位姿与抓取几何误差；不达标不用于关节动作。
  3. 生成镜像示范（图像、状态、动作、语言）并做数据配比；训练/微调基座或辅助头，加等变一致性损失（镜像输入的动作应等于动作的镜像）。
  4. 从夹爪接触与末端运动推断双臂角色/主手，训练角色辅助头或作为阶段提示 token。
  5. 在位置泛化与左右对调场景 A/B；检查非对称任务是否退化。
- **风险与缓解**：关节镜像符号/零位错误（先离线验证再入库）；非对称任务被错误镜像（按任务/阶段限制或加权）；相机内参/图像翻转不一致；语言改写过度（仅交换方向/左右语义，保留颜色/顺序语义）。 
- **验收**：镜像数据的离线动作预测误差下降；位置/方向泛化任务 live 成功率提升且其他任务不退化；关节镜像误差在阈值内。

### 2.4 I-04：反事实阶段课程与负例挖掘【P1】

- **动机**：测试有 5 类扰动（位置、干扰、背景、未见物、人为干扰），示范多为干净单场景；BeTTER 指出阶段冲突与惯性；GigaBrain-0 用世界模型生成数据，但我们可以先用无需大生成的“反事实剪辑”获取因果监督。
- **与现有方案差异**：不是只做像素增广；核心是**改因果状态**：从示范中段开始（前缀跳过）、制造前置条件不满足或已完成的场景、把物体挪走/遮挡、插入动作负例；让进度/可用性头与基座学习“检查世界状态”，而不是背轨迹顺序。
- **技术可行性**：高（前缀跳过、动作负例、帧级遮挡删除/打码）；中（物体搬迁/背景替换/干扰物合成/人手叠加，需要检测+分割/生成，可能引入伪影）。真实 found34 flights 可作为真实扰动验证集。
- **所需资源**：全部示范 + 分割/检测器；可选轻量 diffusion/inpaint 工具；存储与 GPU；无需新机器人数据。
- **落地步骤**：
  1. 实现阶段事件切分与子目标标注；生成 prefix-skip 回合（从任意后续阶段帧开始，配当前活跃子目标/剩余指令），保留原动作/状态。
  2. 生成可用性负例（见 3.4）用于头训练；生成前置条件违背视频片段（如未夹持却出现放置动作）用于分类/门控校准。
  3. 在可见物体上做安全增广：物体位置扰动、遮挡矩形/分割遮挡、背景替换、干扰物 copy-paste；对每类抽样人工审核。
  4. 训练 I-01 头与/或基座，按 5 类扰动各自验证；与无增广基线 A/B。
- **风险与缓解**：伪影/标签噪声（保守变换、人工审核、留真实子集对照）；生成数据导致仿真-现实差距（先不依赖生成式）；任务语义被破坏（检查前置条件和目标）；训练分布偏离测试（按 5 类扰动平衡采样）。
- **验收**：留出任务/扰动上进度头与可用性头提升；live 在位置/干扰/背景等场景相对基线提升且干净场景不退化。

### 2.5 I-05：训练期潜在世界模型辅助【P2，探索】

- **动机**：DreamZero 以 WAM 位列第三（27.9%），说明动力学建模有价值；GigaBrain-0 用世界模型数据；但大视频模型在线推理延迟与算力代价高。
- **与现有方案差异**：不做在线视频生成/重排；从当前观测+候选 chunk 预测未来潜在表征/EE/夹爪/物体状态，作为辅助损失增强基座/头的因果表征；只有在 I-01 验证后，才考虑在极低置信度场景做少量候选块重排。
- **技术可行性**：中低。需要视觉编码器与视频/潜变量预训练资源；与 32k 示范规模相比，训练大世界模型风险高；收益未证。
- **所需资源**：视频/图像基础模型、较大 GPU、训练时间；不适合作为第一优先。
- **落地步骤**：先做轻量一步/多步状态预测（EE/gripper/物体位置）辅助头（不生成 RGB）；评估是否提升留一任务进度头；只有明确增益才升级到潜变量模型。
- **风险与缓解**：预测误差累积误导门控（只做训练正则，不作为硬门控）；算力消耗（先小模型/冻结特征）；延迟（不放推理路径）。
- **验收**：留出任务上进度/动作预测增益明确且成本可控，否则淘汰。

### 2.6 E-01：服务/交互可用性工程【P0 支撑件】

- **动机**：官方记录延迟、延迟波动和动作统计规律性且可能展示；需暴露 N 个并发端口；重模型/多相机/大堆叠可能造成超时和动作异常。可用性不仅是模型能力，也是服务可靠性。
- **与现有方案差异**：把延迟/并发/动作规整作为一等验收项，与模型并列；不等同于模型刷分。
- **技术可行性**：高，纯工程与压测。
- **所需资源**：本地 client/server 桩、N 并发模拟、日志/监控；可选编译/量化工具。
- **落地步骤**：
  1. 按官方模板跑通 token/metadata/get_action/reset；所有端口严格按 episode 隔离状态（禁止共享 chunk 缓存/进度状态）；共享后端用并发安全队列/批处理并防止互相阻塞。
  2. 最小化 metadata：只声明必需观测；图像合理 resize；避免不必要的高维多帧堆叠；测量传输+推理+序列化总延迟。
  3. 预热、固定 shape、可选 torch.compile/CUDA graph/INT8/FP8；测量 p50/p95/p99 与并发下抖动。
  4. 动作规整：用示范分位裁剪极端关节目标；对块内目标做平滑/速度包络限制；保持 `pivot` 在合理范围（先核实其语义/单位，**不可盲用全零**：示例 stub 的零动作不代表真实安全值）；尾部保持动作不改 metadata。
  5. 故障演练：超时、异常 obs 尺寸、断连重连、请求积压；失败时返回安全保持/基座动作而非崩溃；热路径不打日志到 stdout（防阻塞）。
- **风险与缓解**：过度平滑导致反应慢；量化掉点；并发串状态/死锁；固定 shape 处理异常输入；以 A/B 验证分数和延迟后启用。
- **验收**：N 端口并发 p95 延迟稳定、无状态串扰/动作拒绝、无超时；动作异常率低于基线；交互可信度指标不劣于基座。

## 3. I-01 详细设计（可实现规格）

### 3.1 结构图（逻辑）

```
obs_t (4 cameras, arm/EE/gripper/lower_body, language)
        │
        ├─► BasePolicy (VLA/WAM) ──► candidate chunk A_t (T_a, d)
        │                                   │
        ├─► Perception/Geometry module      │
        │     stereo + object/slot map      ▼
        │     FK/IK workspace bounds ──► Usability scorer U_t(A_t, b_t)
        │     contact monitor (prev chunk)    │
        │                                      ▼
        └─► Progress graph G + progress head/Tier-1 token ──► Gate
                                                     ├─ EXEC: return A_t
                                                     ├─ PREFIX_HOLD: safe prefix + repeat last target
                                                     ├─ RECOVER: retreat/open/reobserve/regrasp/retry + budget
                                                     └─ FALLBACK: return A_t unchanged (budget exhausted)
```

每个 chunk 调用只执行一次门控；状态与恢复计数按端口/回合隔离，`reset()` 清空。

### 3.2 形式化

- 子目标图：`G = (V,E)`，节点 `v=(id, text, Pre_v, Eff_v)`，边表示前置/顺序；`Pre_v/Eff_v` 为谓词合取（如 `held(red, left_hand) ∧ clear(rightmost_slot)`）。
- 进度：`q_t ∈ [0,1]^|V|`，活跃节点 `v*_t = argmin{topological order | q_v < 1 - ε}`；谓词被破坏时允许回退（人为干扰/掉落）。
- 候选块：`A_t = π_θ(o_t) ∈ R^{T_a×d}`。
- 可用性分数：`U_t = σ(w^T [u_geo, u_contact, u_progress, u_anomaly, u_uncertainty] + b)`；权重/温度在留出任务上校准；`u_progress = Δq` 预测概率；`u_anomaly` 由示范分位/速度包络得到；`u_uncertainty` 高时向 0.5/放行收缩。
- 门控：`d_t = EXEC` if `U≥τ_hi` and no hard safety violation；`PREFIX_HOLD` if `τ_lo≤U<τ_hi`；`RECOVER` if `U<τ_lo` and consecutive≥2 or hard fault；若预算用完 `FALLBACK`。`τ_hi,τ_lo` 按任务/手校准或在留出集统一校准（优先统一，避免任务路由）。
- 安全硬约束（override）：末端/关节超演示包络、预测碰撞、夹爪指令异常、NaN/Inf、动作非有限值 → 不能直接 EXEC；硬约束不依赖学习 head。

### 3.3 模块规格

**A. 运动学代理（FK/IK proxy）**
- 数据：示范的 `left_arm/right_arm`(7) 与 `left/ee_pose_gripper_base`(6) 成对样本（百万级）；训练小 MLP/或使用官方 URDF FK/IK。FK: `q_arm → (xyz,rpy)`；IK: `(xyz,rpy) → q_arm` 多解，需以当前关节作初值/选择局部解。
- 用途：(1) joint 模式下把候选关节块投到末端路径做可达/碰撞检查；(2) 将安全后退等 EE 目标转回关节命令（仅小范围、慢速、限幅）；(3) 验证镜像关节映射。
- 风险：代理 IK 多解/越界；仅用于检查与小幅恢复，失败则退回保持/基座。优先解析 URDF，代理作备份。

**B. 几何可用性（可先 2D/EE，后加双目）**
- 特征：候选末端路径的关节/末端分位包络、路径是否越过桌面/障碍点云、抓取目标指距与当前夹爪张开、槽位占用、遮挡置信；`u_geo` 取分量最小值/加权几何平均，高不确定不扣分。
- 数据：离线示范分位统计（按手/任务可校准，但不要用任务 ID 路由主逻辑；任务分布统计只作校准先验或可用无任务名分位数），双目标定（I-02）。

**C. 接触/执行状态机（上一块执行后）**
- 观测：夹爪命令 `c_{t-1}`、夹爪开度 `g_{t-1}` 与其差分、EE 实际位移 `Δe`（前后观测）、当前块末端指令变化、腕图物体是否随动/离开（轻量视觉特征）、头图物体落地/移动。
- 校准：在示范上按“手/夹爪”拟合命令双峰分布得到 near-open/near-close 区（如 2-means 分界），用事件（close 开始、gap 平台、EE 抬升、物体随动）标注正/负接触；绝不跨任务硬编码单一 `close_cmd_max`。
- 输出：`contact_state ∈ {no_grasp_expected, closing, holding, missed_grasp, slipping, dropped, stalled, collision_suspect}` 及各置信度；用于 `u_contact` 和恢复选择。
- 校验：在 found34 的 31 条 live flights 上离线回放对比其审计（外部效度；只读）。

**D. 因果进度头/可用性头**
- 输入：头/腕图（轻量视觉特征，例如冻结 DINOv2/CLIP/VideoMAE 特征）+ EE/关节/夹爪状态 + 上块动作 + 指令/当前活跃子目标；输出子目标进度/谓词概率与块可用性。
- 结构：小 transformer/GRU/MLP（几千万参数以内），按 chunk 频率（约 3–8 Hz 或每 T_a=8 后一次）运行；不调用外部 VLM/API。
- 训练：见 3.4；按手/任务校准校准误差。
- Tier-1 条件化：将 `q_t`、最近失败的故障类型、剩余子目标编码为 1–4 个 soft token，通过 cross-attention/LoRA 注入基座（或语言前缀）以改变其目标选择；只在开放权重基座上可行。

**E. 门控与恢复控制器**
- 输入：U、故障类型、活跃子目标、剩余预算；输出动作块与安全元数据。
- 动作调制：
  - `PREFIX_HOLD`: 取候选块前 k 步（例如 k=ceil(0.5H)，或按风险递减），后 H−k 步重复第 k 步的动作（保持目标）；所有键同步处理，夹爪/夹臂/`action.pivot` 都保持；下次调用重新评估。
  - `RETREAT`: 用当前 EE 目标沿安全方向小步后退（z 上/远离桌面或障碍），限幅/限速，IK 转关节或用 EE 模式直接发；夹爪保持或按状态开。
  - `HOLD_OBSERVE`: 保持当前实测关节/夹爪目标（或基座输出中安全保持项），等待新帧；用于遮挡/视觉不确定，不改变任务状态。
  - `OPEN_RETREAT`: 先小步后退再张开，避免带动物体拖拽；用于漏抓/卡死/掉落。
  - `REGRASP/RETRY`: 在安全位后重新调用基座（Tier-1 可带恢复 token/子目标提示）；不手写目标坐标。
  - `FALLBACK`: 预算耗尽或门控内部异常时，原样返回基座 chunk。
- 预算：每回合最多 B 次恢复（建议初值 2–3，按 live 数据调）；每次恢复最多持续若干 chunk；总时延预算不挤占任务时间；记录所有决策。滞回：连续 2 块低分或 1 个硬故障才触发；恢复后至少正常执行若干块才允许再次触发（除非硬故障）。

**F. 配置建议（首版）**
- `control_space`：先用 `joint`（与示范/基座一致；后续与 `ee` 做 A/B）。
- `action_chunk_size`: 8（与参考模板和 found34 一致；可 A/B 4/8）。
- `obs_delta_indices`（最小必需；网络负载与效果需实测）：`language:[0]`；`cam_left_high/right_high:[0]` 或 `[-2,0]`；`cam_left_wrist/right_wrist:[0]`；`left/right_arm`、`left/right_ee_pose_gripper_base`、`left/right_gripper`、`lower_body` 用 `[-4,-2,0]`（或按基座需求）。
- `image_resize`: 头双目同分辨率 `[240,320]`（保持 4:3）；双腕 `[128,128]` 或 `[160,160]`；实际以基座和延迟测试为准。
- 注意：resize 改变内参；双目几何必须按 resize 后图像标定。`obs_delta_indices` 的每个键都会增加传输；不要无脑堆叠所有相机。

### 3.4 训练信号、标签与损失

**阶段/谓词标签**：
- 示教切分：夹爪 close/open 事件 + 夹爪 gap 变化 + 末端抬升/下降 + 物体视网膜运动/位移；不要用固定百分位切分；抽检 100–200 帧修正。
- 进度目标：子目标阶段完成概率/当前阶段分类；多任务训练；留一任务验证泛化。
- 可选用冻结 VLM 离线生成关键帧谓词伪标签，经人工抽检后蒸馏进小头；**推理时不用 VLM**。

**可用性负例（正例=示范中实际推进当前子目标的 chunk；按阶段/对象匹配）**：
1. **阶段错配**：把当前 chunk 配到不同子目标阶段的帧（造成阶段冲突）；
2. **冻结/惯性**：重复上一时刻动作/保持目标（无进展；注意有些阶段需要暂停，使用低权重/仅在有进展期望时）；
3. **跨任务/错目标**：从其他任务/其他颜色对象/其他槽位取统计相似 chunk；
4. **动作异常**：关节/EE 目标越界、噪声/抖动、chunk 内乱序、夹爪指令非物理跳变；
5. **前置条件违背**：未夹持却放置、槽位已占却放置、未对齐却插入（由谓词图自动生成/阶段剪辑）。
- 训练目标：`L = L_pos + λ_rank L_rank + λ_prog L_prog + λ_cal L_cal`；排序损失让正例分高于负例；可加 BCE 与温度校准；在留出任务上校准 `τ_hi/τ_lo`。 
- Tier-1 训练：把进度/故障 token 注入基座，用示范 + prefix-skip/负例/恢复片段做辅助微调（LoRA/adapter 优先）。

### 3.5 推理伪代码（接口层）

```python
class UGPCPolicy:
    def __init__(self, base, heads, geometry, cfg):
        self.base = base
        self.heads = heads
        self.geometry = geometry
        self.cfg = cfg
        self.port_state = None  # per-port instance; never shared

    @property
    def metadata(self):
        return {
            "control_space": "joint",
            "obs_delta_indices": { ... },
            "image_resize": { ... },
            "action_chunk_size": 8,
            "token": TOKEN,
        }

    def reset(self):
        self.port_state = State(task=None, progress=None, budget=cfg.max_recoveries,
                                prev_obs=None, prev_action=None, cooldown=0)

    def get_action(self, obs):
        st = self.port_state
        b = self.geometry.extract(obs)            # stereo/object/slot/EE; confidence-tagged
        contact = self.heads.contact(obs, st)     # from prev chunk execution
        prog = self.heads.progress(obs, b, st)    # q_t, active subgoal, uncertainty
        st.update(prog, contact)
        base_chunk = self.base.get_action(self._condition(obs, st))  # may pass tokens/prompt
        A = self._as_action_dict(base_chunk, st)
        U, parts = self.heads.usability(obs, b, st, A)
        if self.geometry.hard_violation(A, b, st) or U < cfg.tau_lo and st.budget > 0:
            if st.cooldown <= 0 and st.budget > 0:
                A = self._recover(A, obs, b, st, contact, prog)
                st.budget -= 1
                st.cooldown = cfg.cooldown
            elif self.geometry.hard_violation(A, b, st):
                A = self._safe_hold_or_retreat(A, obs, b, st)
            else:
                A = A  # fallback to base
        elif U < cfg.tau_hi:
            A = self._prefix_hold(A, k=cfg.k_prefix)
        else:
            st.cooldown = max(0, st.cooldown - 1)
        A["meta.token"] = TOKEN
        st.prev_obs, st.prev_action = obs, A
        return A
```

- `_condition`：冻结基座时原样传 obs；Tier-1 时附带进度/故障 token 或内部提示（不改写评测器给的语言字段，除非规则允许且保持语义）。
- `_recover` 仅选择上文的通用原语；所有原语都经速度包络/平滑/限幅；`FALLBACK` 兜底。
- 视觉/几何低置信时：不拦截、只做异常值/安全硬约束；`P(contact)<阈值` 时优先 `HOLD_OBSERVE` 而非大动作。

### 3.6 单模型合规与资源路径

- **Path A（推荐最终态）**：开放基座 + LoRA/adapter + 进度/可用性/接触辅助头，合并成一个 checkpoint；确定性几何/控制器代码是策略的一部分；无外部模型调用。
- **Path B（快速验证态）**：冻结基座 + 轻量外挂头（仅离线/允许时）；用来先验证收益；如规则要求单文件，蒸馏/合并后再提交。
- **Path C（无开放权重时）**：仅 Tier-0 安全/接触恢复 wrapper；价值下降但仍可作为通用附加层；需确认规则允许。
- 依赖核实：基座权重/许可、组委会对“单模型”的定义、是否允许确定性脚本/几何检查、是否允许内部辅助头/多 checkpoint。

## 4. 实验协议与里程碑

### 4.1 试点任务选择

| 阶段 | 任务 | 理由 |
|---|---|---|
| 探针 | ColorArrangement | 有多阶段分（社区转述，30/30/40）、社区已有失败记录；多步排序、遮挡、槽位占用；**只用来验证谓词/门控/接触，不做任务硬编码** |
| 接触 | SyringeWaterTransfer / PlugCharger / PlugInEthernet | 插入/对齐/流体/接触丰富；found34 审计显示其监督器在这些任务无效（无 close 或尺度失配）；检验事件校准与停滞/滑落检测 |
| 长程/双臂 | PackPhone / FoldTowel / HangCup | 长程多阶段、遮挡/包装、双臂/变形物或悬挂；检验进度跟踪、恢复预算与双臂角色。FoldTowel 的 `unitree_g1_8520` 元数据差异先核对 |

**数据划分：**
- 基准基座训练：可使用全部 32 任务示范（按基座标准协议）。
- 辅助头/门控头：**留出试点任务/留一任务**评测泛化；校准用验证回合；found34 live flights 作为外部只读测试（若用于训练需另设未见任务验证，避免高估）。
- 禁止把评测端同一回合的观测泄漏到训练；日志脱敏/只保存必要字段。

### 4.2 对照与统计

- 组别：**B** = 基座；**A** = 基座 + UGPC；**AA** = 全量（UGPC + I-03/I-04 增强，若资源允许）。每任务按回合随机/分块交替 A/B 抵消时间漂移；同一时间槽任务顺序一致。
- 指标：
  - 成功率 `S`（逐回合 0/1；任务内平均后宏平均）；
  - 步骤分 `P`（0–100，按官方/已知规则；未知任务记录平台显示值）；
  - 门控指标：`intervention_rate`、`recovery_success`、`false_alarm`、`regression_rate`（基座成功回合被门控破坏比例）、`unusable_chunk_rate`；
  - 交互指标：p50/p95/p99 延迟、超时率、动作离群率、端口串扰/错误次数。
- 统计：小样本用 Wilson 置信区间 + 任务分层 bootstrap；配对/分块数据报告差值置信区间与 Cohen's d（延续 ABBA 效应量思路）；预先定义提升阈值与止损线，避免事后挑最高分。
- 样本量：试点每臂每任务 ≥10 回合（能到 20 更好）；资源不足时用 sequential block 并明确统计功效限制；正式结论必须多任务，不以 T06 单任务定胜负。

### 4.3 里程碑（相对周次，实际按赛程压缩）

| 阶段 | 交付物 | 通过门槛 |
|---|---|---|
| M0（0–1 周） | 接口跑通、日志、延迟基线；确认图像/单位/pivot 语义 | `run_client` 无拒绝；p95 基线；数据对齐自查通过 |
| M1（1–2 周） | 32 任务谓词图原型、事件切分、负例数据 | 留一任务进度头 F1≥0.70；负例 AUROC≥0.80；人工抽检 |
| M2（2–3 周） | 几何/接触模块、门控与恢复离线回放 | 硬约束拦截有效；接触外测一致；延迟增量可接受 |
| M3（3–4 周） | T06 + 1 个接触任务 live A/B | 成功率或步骤分正向信号；无误伤/严重卡顿；决定是否扩任务 |
| M4（4–6 周） | 多任务 A/B、基座联合训练/蒸馏 | 相对基座成功/步骤分提升且不劣化延迟；可提交版本 |
| M5 | 全量 32 任务评测与迭代 | 成绩/可信度门槛；复盘修剪清单 |

## 5. 风险台账与未解问题

**风险台账（按优先级）：**

1. **保守化反噬**：门控/恢复误报导致停/退/张爪；高概率/高影响。缓解：低置信放行、滞回、预算、FALLBACK、A/B kill-switch；任何拦截必须证明收益为正。
2. **规则/合规风险**：单模型、多 checkpoint、辅助模型、任务特定逻辑、任务 ID 使用、确定性脚本的边界未知。缓解：向组委会书面确认；默认 Path A 单 checkpoint + 无任务 ID + 无外部调用；记录合规自检。
3. **夹爪/接触标定**：无力/触觉、命令与状态范围不一致、跨任务分布差异；缓解见 3.3C；found34 审计只作外部警示。
4. **双目/运动学标定**：在线无相机外参/深度、resize 改变内参；缓解：固定站姿离线标定、低置信降级、先用 2D/EE 可用性。
5. **基座训练/资源**：开放权重与许可未核、GPU 不足、灾难性遗忘；缓解：先冻结/LoRA/小头；不一开始训大模型。
6. **数据覆盖与伪影**：干净示范与 5 类扰动差距；生成增广可能不可靠；缓解：先做真实可验证的 prefix-skip/负例，生成式增量渐进并人工抽检。
7. **评测噪声**：现场槽位少、随机扰动、成绩波动；缓解：预注册、分块交替、置信区间/效应量，不拿单次 100 分当结论。
8. **延迟/可信度**：大模型并发抖动、动作异常；缓解：E-01、每 chunk 一次、最小 obs、预热/固定 shape、p95 监控。
9. **pivot 语义误用**：示例全零动作不能视为真实安全目标；demo 常量含义（0.15/0.738）与单位需实测核实；缓解：先核对并在恢复/保持时使用基座合理输出/标称值，不盲发全零。

**需要向组委会/官方确认的事项：**
- 官方 32 任务评分阶段分公式与 T06 之外的任务细则；
- “通才模型/单模型”定义：是否允许辅助头/多 checkpoint/冻结视觉模型/确定性几何与恢复代码；
- 是否允许内部提示/任务级图（由语言动态生成）？是否按任务 ID 评测/是否提供任务 ID？指令是否会被改写/多语言？
- 在线是否允许移动 pivot/waist；其目标单位/安全范围；4 路图与离线头双目的精确对应；
- 每回合时间上限、chunk 调用频率、延迟阈值/可信度惩罚细则、N 端口/硬件配额；
- 是否提供离线回放器/仿真器/校验服务；评测回合数/随机种子机制；
- 是否允许使用 found34 等公开社区数据/飞行日志；是否有数据隔离或测试泄漏规则。

## 6. 下轮（Round 2）直接可做的工作

1. 用 S2 模板写 `UGPCPolicy` 空壳与 `run_server/run_client` 冒烟脚本，落地日志 schema 与延迟计时；核对 4 路图/夹爪/pivot 语义。
2. 从 32 任务 HF 元数据与示范抽帧生成阶段事件切分与初始谓词图；先产出 3–5 个试点任务的图与一小批负例。
3. 训练最小进度/接触分类器（冻结特征+状态），在留出任务上跑 G0；若连 AUROC 0.75 都达不到，按止损改走 I-03/I-04 数据增强路线。
4. 针对 T06 和 SyringeWaterTransfer 写恢复原语的可视化回放脚本；确认安全前缀+保持尾在动作字典层面的实现细节。
5. 汇编一页合规问题清单发给组委会/赛事渠道，拿到答复后再决定是否合并单 checkpoint 或保留冻结基座路线。

## 7. 附录：32 任务清单（按字母序，来自 HF 集合，S3）

ArrangePlates、ArrangeTestTubes、ColorArrangement、ConveyorSorting、DisconnectEthernet、FoldTowel、FruitCollection、FruitSorting、HangCup、OrganizeBookshelf、OrganizePencilCase、OrganizeStationery、OrganizeTools、PackBag、PackDoll、PackPhone、PaperCupStacking、PickOutBatteries、PlacePhotoFrame、PlugCharger、PlugInEthernet、PourOutMedicine、RemovePinnedNote、SpellRobot、StackBowls、StoreCups、StoreEarphones、StorePaddle、SyringeWaterTransfer、ToolboxStorage、Unlock、ZipUp。

## 8. 来源（检索日期均为 2026-12-27）

- **S1** UniBot 官网与动态页面：https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html ；https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html
- **S2** 提交模板、示例策略与接口说明：https://github.com/unitreerobotics/unibot_submission ；https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py （README、README.zh.md、remote policy 代码）
- **S3** UniBot-V1 数据集集合与 32 个 `meta/info.json`：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- **S4** 数据 schema、手部约定与统计：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement （README、`meta/stats.json`、`meta/info.json`）；其余任务同类文件
- **S5** 社区 found34（非官方榜单）：https://github.com/palontologist/unibot-muscle-memory （PROGRESS.md、docs/supervisor-audit-20261222.md、artifacts/unibot/brain/tasks/.../scoring.json）；https://huggingface.co/palontologist/found34-muscle-memory ；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- **S6** MolmoAct2：https://arxiv.org/abs/2605.02881
- **S7** DreamZero：https://arxiv.org/abs/2602.15922 ；https://dreamzero0.github.io/
- **S8** BeTTER：https://arxiv.org/abs/2604.18000 ；https://github.com/BeingBeyond/BeTTER
- **S9** VLA-Arena：https://arxiv.org/abs/2512.22539
- **S10** How VLAs (Really) Work In Open-World Environments：https://arxiv.org/abs/2604.21192
- **S11** StageCraft：https://arxiv.org/abs/2603.20659
- **S12** GigaBrain-0 / 0.7：https://gigabrain0.github.io/ ；https://arxiv.org/abs/2510.19430 ；https://arxiv.org/abs/2608.15875
- **S13** Wall-OSS-0.5 / 1.0：https://arxiv.org/abs/2605.30877 ；https://x2robot.com/blogs/wall-oss-1-en/
- **S14** UnifoLM-VLA-0：https://github.com/unitreerobotics/unifolm-vla
<!-- ARTIFACT:END -->
