<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：技能组合 / 关节驱动 / 强化学习训练）

> 灵感驱动研究循环 · 第 5 轮 · 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，5 类泛化，单模型通才，远程 API）· 检索日期 2026-12-18
> 轮次说明：状态文件已有第 1–4 轮产出，本轮按 **第 5 轮** 处理。本轮不推倒重来：保留 I-11 的接触图 / χ / 技能分解 / 云治理骨架；用新证据修剪掉两个不可部署假设；把「技能组合—关节驱动—RL」收敛为 **I-12 JD-SC-VLA（Joint-Drive Skill-Composition VLA）**。

## 1. 本轮先核实：榜单、任务、接口与两个硬错误

### 1.1 榜单与任务画像（检索 2026-12-18）

- 榜首 **MolmoAct/DexHacker 29.7% / 步骤分 39.0**；WALLOSS 28.5 / 38.9；DreamZero 27.9 / 37.9；Spirit 25.9 / 34.4；DM 23.5 / 31.7；PI 22.8 / 30.6；GigaBrain 22.6 / 29.5；GR00T 20.5 / 28.1 [S18]。
- 32 项任务、32,000 演示、169 小时；五类泛化轴：位置 / 干扰物 / 背景 / 未见物品 / 人为干扰 [S19][S20][S54]。
- 数据集：30 fps，4 路相机，左右臂各 7 关节，夹爪 0–4.5，含 lower_body / EE pose；**视频 `has_audio: false`** [S22]。按总行数 / 集数估算，单集约 **14–15 s**（Unlock 420,522/970≈433 帧；ZipUp 426,552/1006≈424；PlugCharger 463,451/1022≈453；Syringe 474,353/1034≈459）[S23]。
- 任务间方差很大：WALLOSS Plug Charger 38.2 / 52.1；Spirit Arrange Test Tubes 30.6 / 40.7；DM Syringe 24.3 / 32.8；PI Organize Stationery 13.3 / 17.9；GigaBrain Place Photo Frames 33.5 / 43.7；GR00T Fruit 24.5 / 33.6 [S53]。
- **关键解读**：榜首步骤分 39.0 明显高于成功率 29.7，说明大量任务已经走到后段，却卡在终态 / 接触相；这不是「不会开始」，而是「收不了尾」。接触密集任务（Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、Syringe、PourOutMedicine、RemovePinnedNote）是最大漏点。
- 头部方案：MolmoAct2（action reasoning / 空间计划）、WALL-OSS（MoE action expert + Uni-CoT + flow matching）、DreamZero（14B World Action Model，7 Hz 闭环）、Spirit-v1.5（开放多样数据）、DM0（embodied-native，2B，空间 CoT）、Pi0.5 / GigaBrain / GR00T。**技术细节未公开**，以上是从模型家族与公开论文推断 [S25–S30]。共同点：都是单体 VLA / WAM，没有显式的关节接触层、技能组合层和失败恢复层。

### 1.2 两个硬错误（必须修剪）

1. **声学接触感知不可用**：官方观测目录只有 4 路 RGB、7+7 关节、夹爪、lower_body、language；**没有音频 key**。数据集视频也明确 `has_audio: false`。第 4 轮把 G1 麦克风当接触传感器，无法在评测中部署 [S21][S22]。→ **删除声学管道**。
2. **力觉 / 触觉因子不可用**：API 没有 6D 力 / 力矩，也没有触觉阵列；第 4 轮因子图里的 force 因子没有观测。→ **删除 force 因子**，融合降为 vision + proprio + joint disparity。

这两个修剪很重要：第 4 轮的「多模态融合」在评测接口下只剩视觉和本体，继续堆音频 / 力觉会把工程预算花在不可部署的模块上。

### 1.3 新机会：关节空间「指令-到位差」是免费接触代理

- API 允许 `control_space="joint"`；策略知道自己上一条 chunk 的 `q_cmd`，观测里有 `q_obs`。定义
  **Δ_t = q_cmd(t−1) − q_obs(t)**。
- 自由空间 Δ 很小；接触时环境阻止关节到达指令位置，准静态下 **Δ ≈ −K⁻¹ τ_ext**（K 为关节阻抗刚度）。这是无传感器的外部力矩 / 接触代理 [S35][S49]。
- 它比视觉早至少 1 帧（30 Hz 下 33 ms），比夹爪开度更直接，且不需要新硬件。可用于：接触起始检测、滑移 / 卡阻检测、柔顺调制、残差学习、失败恢复触发。
- 结论：第 5 轮应选 **joint 控制**，把 Δ 作为核心信号；这正好接住「关节驱动」，也解释了为什么不是纯 EE 控制。

## 2. 三个词把我推向哪里

### 2.1 技能组合：从「分解」到「语法 + 组合 + 恢复」

第 4 轮的技能分解器是一个平面序列：VLA 输出 skill_seq，MPC 执行。它缺三样东西：

- **组合规则**：技能之间的前置 / 后置条件、参数传递、失败回退；
- **单模型内的技能结构**：如何在不违反「单模型」的前提下让不同技能共享骨干又互不干扰；
- **恢复**：长程任务一旦中途失败，如何检测并重新组合技能，而不是继续执行错误计划。

证据：AtomicVLA 用 atomic skill MoE 在真实长程任务 +18.3%；PRISM 用 skill LoRA + router 在 RoboCasa365 复合任务 20.0% vs π0.5-LoRA 17.5%；SPELL 在权重空间组合技能；LiLo-VLA 用 linked object-centric policies 在长程真实任务 85%；DeCo 用 VLM 调度技能；ReCoVLA 用 failure-conditioned residual recovery 把 36.7%→66.7%；Bee / ROVE 用人类干预和 RL 提升精度段 [S40–S48]。

新做法：**技能语法**（skill token + pre/post condition + 参数）+ **单模型 skill-MoE**（一个 checkpoint，条件计算）+ **组合路由器**（VLA 特征 + 进度 + Δ）+ **恢复技能**（regrasp / reorient / retry / handoff）+ **技能级 RL**。与头部差异：头部是单体 VLA / WAM，没有显式技能边界与恢复；我们在单模型内加结构，不增加第二个策略。

### 2.2 关节驱动：双层含义

- **(a) 机器人关节驱动**：joint chunk、限位 / 速度 / 加速度 / 奇异点、柔顺剖面、Δ 接触代理。G1 单臂 7 关节，官方限位明确（肩 pitch −3.09~2.67、肘 −1.05~2.09、腕 ±1.97/1.61 等），整机最大关节 120 N·m，第三方汇总手臂关节峰值约 25 N·m [S24][S57][S58]。关节空间不是「低级替代」，而是唯一能免费拿到力代理的通道。
- **(b) 铰接物体驱动**：Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、RemovePinnedNote 等任务都涉及铰接 / 棱柱 / 拉链 / 卡扣。用螺旋（screw）或棱柱轴估计 + 沿轴运动 + 视觉伺服 + 柔顺，比纯端到端 VLA 更有物理先验。
- 证据：Camera is All You Need 用 Δ 学接触残差（1.02M MLP，冻结 VLA，零初始化，真实接触任务显著提升）；ORIGAMI 从单次 RGB-D 演示恢复关节类型 / 轴 / 拓扑，零样本 sim2real；Buchanan 等用因子图在线估计铰接；SPARR 用 sim base + real residual；Hybrid Residual RL 书插入 26.7%→63.3%；FWBC-VLA 用无传感器关节残差估计 [S35–S39][S49]。
- 为什么这是矛头：榜首步骤分 39 vs 成功率 29.7，终态接触相是最大漏点；joint 是 API 里唯一能免费拿到力代理的通道。

### 2.3 强化学习训练：不是在线真机 RL，而是「残差 RL + 技能级 RL + 可选世界模型」

- 证据：SimpleVLA-RL 用 outcome GRPO + 探索增强，LIBERO 99%、RoboTwin 相对 +80%；PLD 残差 RL + 蒸馏，真实任务 100%；HiL-ResRL 1.5 h 真机 >95%；RFS 残差流引导；GigaBrain-0.5M* 用 world-model RL（RAMP）在长程任务 +30%；ReCoVLA / Bee / ROVE 用失败 / 干预做恢复 [S31–S34][S30][S45–S47]。
- 新做法：
  1. **先用演示监督学接触残差**（Δ 作标签），零成本、安全、可解释；
  2. **在 MuJoCo / Isaac 里对 6–8 个接触 / 铰接任务做残差 RL**（base 冻结，残差有界，域随机化），再蒸馏回单模型；
  3. **技能级 RL** 训练路由器 / 组合器（outcome + progress + step），恢复技能用扰动 / 人为干扰训练；
  4. 世界模型只作为离线 rollout / 评估，不进实时环。
- 不做：评测机器人上的在线 RL（规则 / 成本）、任务级模型切换、云端实时参与。

## 3. 收敛：I-12 JD-SC-VLA

一句话：**在 I-11 的接触感知与技能分解骨架上，换成 joint 控制 + 技能语法（单模型 skill-MoE + 组合路由器）+ 关节空间接触残差（Δ 代理，监督 + sim RL 蒸馏）+ 铰接物体原语（螺旋 / 棱柱轴）+ 技能级 RL 恢复；用 3–4B 基座保延迟，不引入音频 / 力觉 / 14B 视频模型。**

四层：

1. **基座 VLA**：MolmoAct2 / WALL-OSS-0.5 / DM0 三选一，3–4B 优先；输入 4 相机 + 语言 + proprio + Δ 历史 + 上一 chunk；输出 skill token / params + joint chunk（T_a=8–12）+ gripper + pivot。
2. **技能语法**：约 18 个技能，pre/post 条件，组合路由器，恢复技能；单 checkpoint 条件计算。
3. **关节驱动**：阻尼 IK + 限位 / 速度 / 奇异点 + 柔顺剖面 + Δ 接触检测 + 铰接轴原语 + 视觉伺服。
4. **接触残差 RL**：演示监督残差 → sim 残差 RL → 蒸馏；技能级 RL / 恢复；可选 f_φ 世界模型离线评估。

继承 / 修剪：

- **保留**：接触图 C（视觉 + 本体 + Δ）、χ 校准（简化）、技能分解（升级为语法）、MPC（改为关节空间执行器）、云治理（轻量，训练期）。
- **删除**：声学、力觉因子、14B WAM 主线、云端实时融合、任务级多模型。
- **新增**：Δ 接触代理、joint-drive、铰接轴、skill-MoE / router、残差 RL / 蒸馏、恢复 RL、延迟工程。

为什么能过 30%：

- 攻终态接触相（最大漏点）；
- 攻长程复合 / 恢复（人为干扰轴）；
- 攻未见物体（铰接轴 / 对象中心先验，不靠记忆）；
- 不增加传感器 / 接口，单模型可合规；
- 3–4B + T_a=8 保延迟，避免 DreamZero 7 Hz 的实时性风险。

## 4. 先否掉的方案

1. **声学 / 力觉融合**：API 没有，删。
2. **14B 视频 WAM 主线**：7 Hz、视频生成误差会直接变成动作误差；可作为教师 / 离线评估，不做实时。
3. **多个任务专属 LoRA / 专家当独立模型**：单模型规则风险；改为一个 checkpoint 内的 skill-MoE / 条件头；若仍被判多模型，退化为单头 + skill embedding。
4. **评测机器人上的在线 RL**：成本 / 规则 / 可复现性都不行；只做离线 / 仿真 RL + 蒸馏。
5. **纯 EE 控制**：丢掉 Δ 接触代理；joint 控制是本轮核心。
6. **云端实时融合 / 决策**：延迟与合规风险；云端只做训练 / 审计。

## 5. 第 5 轮执行计划（预注册）

- **Phase 0（第 1 周，纯离线）**：数据审计；技能分割；Δ 接触检测器；演示监督残差。门 0：Δ 接触 F1 ≥ 0.8（接触子集）；残差重放误差下降 ≥ 20%；技能分割覆盖率 ≥ 95%。不达 → 残差只做辅助，joint-drive 仍保留。
- **Phase 1（第 2 周，离线 / 回放）**：基座 VLA 微调；monolithic vs skill-MoE vs skill-MoE + 残差；留出任务 / 对象。门 1：skill-MoE + 残差在长程 / 接触子集 +2 pp，整体不退 > 1 pp；技能准确率 ≥ 90%。
- **Phase 2（第 3–4 周，仿真）**：MuJoCo G1 + 6–8 个接触 / 铰接任务；残差 RL + 技能级 RL + 恢复；域随机化。门 2：残差 +3 pp 接触子集；恢复 +5 pp 干扰轴；p95 延迟 < 0.6D；动作无离群。
- **Phase 3（第 5 周起，真机）**：3 任务测试通道 → 32 任务；合规观察；在线监控 Δ / 技能 / 延迟。门 3：官方分数 > 基线；接触子集 ≥ 35%；无异常动作 / 超时。
- **砍留**：门 0 失败 → 残差降级；门 1 失败 → skill-MoE 降级为单头；门 2 失败 → 只保留监督残差 + 规则恢复；门 3 失败 → 回退 I-11 + joint-drive。

## 6. 本轮最大风险

**joint 残差 + skill-MoE 的合规与 sim2real 双重不确定**：若评测方认定 skill-MoE 是「多模型」或残差是「第二个策略」，需退化为单头 + 蒸馏残差；若 sim2real 残差伤害自由段，门控可关。但即使全部退化，joint-drive + Δ 接触代理 + 铰接轴原语仍独立保值——这是本轮的下限。

## 7. 本轮最值得押注

**用关节空间「指令-到位差」Δ 作为免费接触力代理，训练可蒸馏的接触残差，并嵌入单模型技能语法，专攻 Unlock / Zip / Plug / Syringe 等末端接触相——这是不新增传感器、不违反单模型约束下，最可能把榜首 29.7% 推过 35% 的杠杆。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-12 JD-SC-VLA 完整设计 · 第 5 轮（2026-12-18）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**技能组合 / 关节驱动 / 强化学习训练** · 检索日期：**2026-12-18**
> 继承关系：I-12 建立在 I-10（对象中心接触 MPC）与 I-11（FUSION-CA-OC-MPC）之上；保留接触图、χ 校准、技能分解、轻量云治理；**删除声学与力觉因子**（评测接口不可用）；新增关节空间接触代理、单模型技能语法、铰接物体原语、残差 RL 与恢复 RL。

## 0. 结论先行

1. **本轮主张**：把「技能组合」从平面分解升级为**单模型技能语法 + 组合路由器 + 恢复技能**；把「关节驱动」做成**关节空间接触代理 Δ + 柔顺驱动 + 铰接轴原语**；把「强化学习训练」做成**演示监督残差 → 仿真残差 RL → 蒸馏**，外加**技能级 RL**。统一命名 **I-12 JD-SC-VLA**。
2. **为什么现在**：榜首 29.7% / 步骤分 39.0，说明终态接触相是最大漏点；官方 API 只有 RGB + 本体，**没有音频 / 力觉**，Δ 是唯一免费的外力代理；头部方案全是单体 VLA / WAM，没有显式技能组合与恢复。
3. **本轮 P0**：I-12.1（Δ 接触代理 + joint-drive）与 I-12.2（技能语法 + 单模型 skill-MoE）先做；I-12.3（铰接轴）与 I-12.4（残差 RL）紧随；I-12.5（技能级 RL / 恢复）与 I-12.6（延迟工程）为放大器。
4. **最大风险**：skill-MoE / 残差的单模型合规口径未核验；sim2real 残差可能伤害自由段。缓解：单 checkpoint 条件计算、残差零初始化 + 有界 + 门控、失败即退化到单头 + 规则恢复。
5. **一句话押注**：用 Δ 训练可蒸馏的接触残差，嵌入单模型技能语法，专攻 Unlock / Zip / Plug / Syringe 等末端接触相——这是不新增传感器、不违反单模型约束下，最可能把 29.7% 推过 35% 的杠杆。

## 1. 本轮核实：事实底座

| 事实 | 数值 / 结论 | 来源 | 检索日期 | 置信度 / 备注 |
|---|---|---|---|---|
| 排行榜 Top 8 | MolmoAct 29.7/39.0；WALLOSS 28.5/38.9；DreamZero 27.9/37.9；Spirit 25.9/34.4；DM 23.5/31.7；PI 22.8/30.6；GigaBrain 22.6/29.5；GR00T 20.5/28.1 | [S18] | 2026-12-18 | 高；榜单页快照。直连 `leaderboard_data.json` 被 EdgeOne 拦截（HTTP 567），数值以页面快照为准 |
| 任务规模 | 32 tasks；32,000 episodes；169 h；五类泛化 | [S19][S20][S54] | 2026-12-18 | 高 |
| 数据集结构 | 30 fps；4 相机（head_stereo_left/right、wrist_left/right）；双臂各 7 关节 + 各 1 夹爪；lower_body 15；EE pose 6；**`has_audio: false`** | [S22] | 2026-12-18 | 高；`G1_Dex1_HangCup/meta/info.json`：1043 episodes / 194,564 frames |
| 动作 / 状态 | state：left/right_arm[7]、left/right_gripper[1]、lower_body[15]、left/right_ee_pose_gripper_base[6] 等；action：left/right_arm[7]、left/right_gripper[1]、pivot[7]、gripper_controls[4]、left/right_ee_pose_gripper_base[6] 等 | [S22][S23] | 2026-12-18 | 高；夹爪范围 0–4.5；pivot 在桌面任务中基本固定（示例 0.15、0.72） |
| 单集长度 | Unlock 970 集 / 420,522 帧≈433 帧≈14.4 s；ZipUp 1006/426,552≈424≈14.1 s；PlugCharger 1022/463,451≈453≈15.1 s；Syringe 1034/474,353≈459≈15.3 s | [S23] | 2026-12-18 | 中；总行数 / 集数估算 |
| 官方 API | `metadata`：control_space（joint/ee 互斥）、obs_delta_indices、image_resize、action_chunk_size、token；obs：4 路 RGB + 7+7 关节 + 夹爪 + lower_body + language；**无音频 / 无力觉** | [S21] | 2026-12-18 | 高；README 观测 / 动作目录 |
| G1 关节 | 单臂 7 DOF；官方限位（肩 pitch −3.09~2.67、肘 −1.05~2.09、腕 ±1.97/1.61 等）；整机最大关节 120 N·m；第三方汇总手臂峰值约 25 N·m | [S24][S57][S58] | 2026-12-18 | 中高；官方只给整机最大值与负载，手臂峰值为第三方汇总 |
| 逐任务示例 | WALLOSS Plug Charger 38.2/52.1；Spirit Test Tubes 30.6/40.7；GigaBrain Photo Frames 33.5/43.7；DM Syringe 24.3/32.8；GR00T Fruit 24.5/33.6；PI Stationery 13.3/17.9 | [S53] | 2026-12-18 | 中；示例，不是全量官方分解 |
| 头部方案 | MolmoAct2、WALL-OSS、DreamZero、Spirit-v1.5、DM0、Pi0.5、GigaBrain、GR00T | [S25–S30][S59][S60] | 2026-12-18 | 中；技术细节未公开，按模型家族推断 |
| 参赛手册 | Feishu 文档客户端渲染，正文不可读；单模型 / 评分口径未核验 | [S2] | 2026-12-18 | 低；需以官方后续公告 / 评测反馈为准 |
| 评测时序 | README 未明确控制频率与 chunk 执行时序；按数据集 30 fps 设计，T_a=8–12 | [S21][S22] | 2026-12-18 | 中；需用官方 evaluator / 反馈校准 |

**结论**：本轮的设计必须以「4 RGB + 本体 + joint」为硬约束；任何依赖音频 / 力觉 / 触觉的方案都不进入主路径。Δ 是唯一免费的外力代理，joint 控制是唯一能拿到 Δ 的控制空间。

## 2. 榜单头部方案与瓶颈拆解

### 2.1 头部方案画像

| 排名 | 模型 / 用户 | 成功率 | 步骤分 | 可能家族 | 优势 | 可能瓶颈 |
|---|---|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | MolmoAct2（action reasoning） | 空间 action reasoning、OOD 强、DROID 87.1% | 终态接触精度、推理延迟 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | WALL-OSS 0.5（Qwen2.5-VL 3B + MoE action expert） | Uni-CoT + flow；Plug Charger 38.2% | 长程恢复、关节接触 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | DreamZero WAM（14B 视频扩散） | 视频-动作联合、OOD | 约 7 Hz 闭环；视频误差直接变动作误差 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | Spirit-v1.5 | 开放多样数据；Hang Cup 52.0% | 接触相 / 精度 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | DM0（2B，空间 CoT） | 轻量、embodied-native；RoboChallenge Table30 37.3% | 精度段、长程 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | π0.5 系 | 通用 VLA、数据规模 | 接触 / 恢复 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | GigaBrain-0.5M*（world-model RL） | RAMP 长程提升约 30% | 实时性、接触相 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | GR00T N1.5/1.7 | 通用人形、生态 | 精度 / 长程 |

> 注：模型家族是根据公开论文与命名推断，非官方技术报告；榜单上的用户 / 模型别名不保证与论文一一对应。

### 2.2 五个共同瓶颈

1. **终态接触相（最大）**：步骤分 > 成功率，且 Plug / Test Tube / Syringe / Stationery 等任务显著低于均值。接触密集任务的最后 1–3 cm、最后 1–2 个关节自由度是主要失败点。
2. **长程复合与恢复**：32 个任务多为多阶段；一旦中途失败（掉落、夹偏、对象移位、人为干扰），单体 VLA 倾向继续执行错误计划，缺少「检测 → 回退 → 重新组合」。
3. **未见物体 / 背景**：五类泛化轴中的「未见物品」「背景」「干扰物」要求对象中心 / 铰接先验，而不是记忆训练分布。
4. **延迟与动作 chunk**：14B WAM 约 7 Hz；重模型在远程 API 上的 p95 延迟与 chunk 开环会放大误差。轻量 2–4B + 短 chunk 更稳。
5. **单模型多任务干扰**：32 任务共享一个 checkpoint，任务间梯度冲突 / 技能干扰；需要条件计算（skill token / MoE）而不是任务级切换。

### 2.3 我们的切入点（瓶颈 → 模块）

| 瓶颈 | I-12 模块 | 机制 |
|---|---|---|
| 终态接触相 | I-12.1 Δ 接触代理 + I-12.4 残差 | Δ 检测接触 / 卡阻；残差补偿接触偏移 |
| 长程复合 / 恢复 | I-12.2 技能语法 + I-12.5 恢复 RL | 技能边界、pre/post、失败检测、重试 / 换手 |
| 未见物体 / 铰接 | I-12.3 铰接轴原语 | 螺旋 / 棱柱轴估计 + 沿轴运动 + 视觉伺服 |
| 延迟 / chunk | I-12.6 接口工程 | 3–4B 基座、T_a=8–12、共享后端、端口隔离 |
| 多任务干扰 | I-12.2 单模型 skill-MoE | 一个 checkpoint 内条件计算；技能 token / 路由 |

## 3. 创新点清单（持续迭代）

### 3.1 继承 / 修剪表（第 4 轮 → 第 5 轮）

| 第 4 轮要素 | 本轮状态 | 原因 / 处理 |
|---|---|---|
| 声学接触感知 | **删除** | API 无音频；数据集 `has_audio: false` [S21][S22] |
| 力觉 / 触觉因子 | **删除** | API 无力 / 力矩 / 触觉；因子图 force 因子无观测 |
| 因子图融合（音频 + 力觉） | **缩减** | 只保留 vision + proprio + Δ；图结构简化 |
| χ 协方差校准 | **保留简化** | 用于视觉 / 本体 / Δ 的置信度加权；不做全量 NEES |
| 技能分解器 | **升级** | 平面序列 → 技能语法 + 组合路由器 + 恢复 |
| 对象中心接触 MPC | **保留并关节空间化** | MPC 作为技能执行器；输出 joint 目标 |
| 14B 视频 WAM | **降级** | 不作为实时主线；可做教师 / 离线评估 |
| 云数据治理 | **保留轻量** | 训练期 / 离线审计，不进实时环 |
| 任务级多模型 | **禁止** | 单模型合规；改为单 checkpoint 条件计算 |

### 3.2 I-12 子创新点清单

| ID | 创新点 | 动机（瓶颈） | 与现有方案的差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| **I-12.1** | 关节空间接触代理 Δ + 柔顺驱动 | 终态接触相；API 无力觉 | 头部用 EE / 视觉；我们把 Δ=q_cmd−q_obs 当免费力矩代理 | 高：Camera is All You Need、FWBC-VLA 已证 | 关节 action/state；无需新传感器；1–2 GPU 做检测器 | 计算 Δ → 接触 F1 → 柔顺剖面 → 门控 → 消融 | Δ 受跟踪滞后 / 摩擦干扰；需自由段基线校准 |
| **I-12.2** | 单模型技能语法 + skill-MoE + 路由器 | 长程复合 / 多任务干扰 / 恢复 | 头部单体 VLA；I-11 只是平面分解 | 高：AtomicVLA / PRISM / SPELL / LiLo-VLA | 32k demos；8×A100；单 checkpoint | 技能分割 → 技能 token → MoE 头 → 路由 → RL | 分割错误；合规口径；技能干扰 |
| **I-12.3** | 铰接物体螺旋 / 棱柱原语 | Unlock / Zip / Plug / Syringe / Pour | 头部端到端；无显式铰接模型 | 中高：ORIGAMI / Buchanan / SPARR | RGB + 本体 + 任务先验；2–4 GPU | 轴估计 → 沿轴运动 → 视觉伺服 → 柔顺 | 轴估计误差；遮挡；未见铰接 |
| **I-12.4** | 接触残差：演示监督 + sim RL + 蒸馏 | 插入 / 铰接精度 | 头部纯模仿；无残差；PLD / HiL-ResRL 已证 | 高：Δ 监督 + MuJoCo 残差 RL | 演示 + MuJoCo G1；8 GPU；2–4 天 | 监督残差 → sim RL → 蒸馏 → 门控 | sim2real；残差伤害自由段；合规 |
| **I-12.5** | 技能级 RL + 恢复技能 | 人为干扰 / 失败恢复 | 头部无显式恢复；ReCoVLA / ROVE / Bee | 中高：PPO / GRPO；仿真扰动 | 仿真任务；8 GPU；2–3 天 | 失败检测 → 恢复技能 → 技能 RL → 蒸馏 | 奖励设计；样本效率；真机迁移 |
| **I-12.6** | 延迟 / 端口工程 | 远程 API 实时性 | 头部重模型；DreamZero 7 Hz | 高：3–4B + T_a=8 | 推理 GPU；共享后端 | 预热 → 批处理 → 端口隔离 → p95 监控 | 并发抖动；evaluator 时序未知 |

### 3.3 优先级与依赖

```
P0（先做，独立保值）
  I-12.1 Δ 接触代理 + joint-drive
  I-12.2 技能语法 + 单模型 skill-MoE（先 supervised，后 RL）
P1（P0 有信号后）
  I-12.4 监督残差 → sim RL → 蒸馏
  I-12.3 铰接轴原语（先 Unlock / Plug / Zip）
P2（放大器）
  I-12.5 技能级 RL + 恢复
  I-12.6 延迟 / 端口工程（贯穿始终）
```

**依赖**：I-12.4 依赖 I-12.1 的 Δ 检测；I-12.5 依赖 I-12.2 的技能 token / 恢复技能；I-12.3 可与 I-12.1 共享关节驱动层。若 I-12.2 合规受阻，I-12.1 / I-12.3 / I-12.4 仍可独立成立。

## 4. I-12 系统设计

### 4.1 总体架构

```
4×RGB + language + proprio + last chunk + Δ history
                 │
                 ▼
   [Base VLA 3–4B: MolmoAct2 / WALL-OSS-0.5 / DM0]
                 │ skill logits/params + joint chunk q_plan
                 ▼
   [Skill Grammar + Router + Recovery]
                 │ skill token, pre/post, progress
                 ▼
   [Joint-Drive: damped IK + limits + compliance + Δ contact]
                 │ q_cmd
                 ▼
   [Contact Residual: supervised / RL / gated] ──► δq
                 │
                 ▼
   [Safety clamp + smoothing + chunk] ──► action dict (T_a=8–12)
                 │
                 └──► store q_cmd, Δ history; reset() clears all
```

### 4.2 数据流与状态

- **输入**：4 路 RGB（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）、language、proprio（7+7 关节、夹爪、lower_body、EE pose）、上一 chunk 的 `q_cmd`、Δ 历史（最近 8–16 帧）、技能状态。
- **输出**：`action.left_arm`、`action.right_arm`、`action.left_gripper`、`action.right_gripper`、`action.pivot`；形状 `(T_a, ...)`；`control_space="joint"`。
- **状态**：`last_cmd`、`delta_hist`、`skill_state`、`progress`、`residual_state`、`chunk_buffer`；`reset()` 全部清空，避免跨 episode 泄漏。
- **频率**：30 Hz；T_a=8–12（0.27–0.4 s）；每次 `get_action` 重新规划，执行 chunk 但保留重规划能力。

### 4.3 基座 VLA

- **候选**：MolmoAct2（最强，但需确认参数量 / 延迟）、WALL-OSS-0.5（3B 级，MoE + Uni-CoT + flow，工程成熟）、DM0（2B，轻量，空间 CoT）。优先 3–4B；若 MolmoAct2 过大，用其做教师蒸馏到 3B。
- **输入编码**：4 相机 resize 到 320×240（或 224×224）；language 用 tokenizer；proprio 用 MLP；Δ 历史用 1D conv / MLP；上一 chunk 用 action encoder。
- **输出头**：
  - skill logits（~18 类）+ skill params（如轴方向、目标点、抓取宽度）；
  - joint chunk（T_a × 14）+ gripper（T_a × 2）+ pivot（T_a × 7，通常固定）；
  - 可选 progress / value head（供技能级 RL 使用）。
- **训练**：先在所有 32 任务上做 SFT（行为克隆 + flow matching / regression）；技能 token 由离线分割提供；再冻结骨干训练 router / residual；最后联合微调（LoRA 或全参）。
- **为什么不是纯 EE**：joint 输出保留 Δ 信号；EE 输出会丢掉关节级接触信息。若 IK 不稳定，可退化为 EE + 关节阻抗，但主路径是 joint。

### 4.4 技能语法与单模型 skill-MoE

**技能库（约 18 个）**：

| 类别 | 技能 | 典型任务 |
|---|---|---|
| 接近 / 抓取 | reach、grasp、lift、regrasp | 全部 |
| 运输 / 放置 | transport、align、place、insert | 全部 |
| 接触 / 铰接 | pull、push、rotate、turn、press、pull_tab、zip、pour | Unlock、ZipUp、Plug、Syringe、Pour |
| 双手 / 交接 | handoff、stabilize | FoldTowel、PackBag、ArrangePlates |
| 恢复 | recover、retry、reorient、wait | 全部（失败时） |

**技能语法**：每个技能有

- `pre`：对象可见 / 夹爪开度 / EE 接近 / 任务阶段；
- `post`：对象位姿变化 / 关节角变化 / 接触 Δ 释放 / 夹爪状态；
- `params`：目标点、轴、力 / 柔顺剖面、最大步数；
- `next`：允许的后继技能集合（避免非法组合）。

**单模型 skill-MoE**：

- 共享 VLA 骨干；action head 分 skill-specific expert（轻量 MLP / LoRA），router 根据 skill token + 特征选择 top-1 / top-2 expert。
- 一个 checkpoint 内完成条件计算；不加载第二个模型；不按任务切换权重文件。
- 若合规判定 MoE 为「多模型」，退化为 **单头 + skill embedding（FiLM / AdaLN）**；技能 token 仍保留。

**路由器**：

- 输入：VLA 池化特征、当前技能、progress、Δ 统计、夹爪状态；
- 输出：下一技能分布 + 参数残差；
- 训练：离线技能标签 SFT → 仿真技能级 RL（outcome + progress + step）；
- 推理：带 pre/post 校验的约束解码；非法技能回退到 `recover` / `wait`。

**恢复**：

- 失败检测：progress 停滞（> N 步）、Δ 持续超阈值、对象丢失、夹爪滑移、技能超时；
- 恢复技能：`regrasp`（重抓）、`reorient`（重定向）、`retry`（重试当前技能）、`handoff`（换手）、`wait`（等人为干扰结束）；
- 恢复策略：规则优先（可解释、可关闭），RL 只学参数 / 选择；失败两次则回退到安全姿态。

### 4.5 关节驱动层

**输入**：技能给出的 EE 目标 / 关节目标 / 轴；当前 `q`、`qd`；Δ 历史。
**输出**：`q_cmd`（14 维）+ gripper + pivot。

1. **阻尼 IK**：
   `q* = q + Jᵀ (J Jᵀ + λ² I)⁻¹ (x_des − x)`
   λ 随 manipulability 自适应；奇异点附近增大阻尼。
2. **限位 / 速度 / 加速度**：
   `q* = clip(q*, q_min + margin, q_max − margin)`；
   `|q* − q| ≤ dq_max`；`|q* − 2q + q_prev| ≤ ddq_max`。
3. **柔顺剖面**：
   每个技能一个刚度 `K_s`；接触时用 Δ 调制：
   `q_cmd = q* − α_s · Δ`，`α_s ∈ [0, 1]`；
   或 `q_cmd = q* + K_s⁻¹ F_ext`，用 `F_ext ≈ −K Δ` 估计。
   自由段 α≈0；接触段 α>0；插入 / 铰接段增大柔顺。
4. **接触检测**：
   `c_t = 1[||Δ_t||_W > θ_s]`；θ_s 按技能 / 关节归一化；用 3–5 帧中值滤波去抖。
5. **铰接轴原语**：
   见 4.6；输出沿轴的目标位姿，再交给 IK。
6. **平滑 / 拼接**：
   最小 jerk 或 DMP；chunk 边界用 2–3 帧线性混合；限制 jerk，避免 evaluator 判定动作异常。

### 4.6 铰接物体原语

**目标**：Unlock（锁芯旋转）、ZipUp（拉链沿曲线）、PlugCharger / PlugInEthernet（插入 + 卡扣）、DisconnectEthernet（拔出）、Syringe（推杆 + 液体）、PourOutMedicine（倾倒）、RemovePinnedNote（拔钉）。

1. **先验**：从演示 / 任务语言 / 对象类别得到铰接类型（revolute / prismatic / helical / zipper）与粗略轴。
2. **在线估计**：
   - 从连续 EE 位姿 `T_t` 估计相对变换 `T_t⁻¹ T_{t+1}`；
   - 螺旋运动 `ξ = (ω, v)`；revolute 轴 `(ω, o)`，prismatic 方向 `v/||v||`；
   - 用因子图 / 最小二乘融合多帧；RANSAC 剔除离群；
   - 若视觉可分割对象，结合对象点云 / 关键点；否则用腕相机 + 本体。
3. **沿轴运动**：
   - revolute：`q(θ)` 沿轴旋转，θ 由进度 / 视觉伺服决定；
   - prismatic：沿 `v` 平移；
   - 插入：先对准轴，再沿轴小步推进；Δ 超阈值则回退 / 微调；
   - 拉链：用视觉跟踪拉链头，沿曲线切向运动，保持法向柔顺。
4. **视觉伺服**：
   - 腕相机 ROI + 目标点跟踪；误差 < 2–3 mm 时进入接触；
   - 头部双目可用于深度 / 对象位姿，但不依赖重型深度模型。
5. **失败处理**：轴估计置信度低 → 探测动作（小幅度推 / 转，观察 Δ 与视觉变化）；两次失败 → `reorient` / `handoff`。

### 4.7 接触残差：监督 + RL + 蒸馏

**监督阶段（演示）**：

- 对每个演示帧，取 `q_plan(t)`（来自动作 / 计划）与 `q_obs(t+1)`；
- `Δ_t = q_cmd(t−1) − q_obs(t)`；
- 目标残差 `δ*_t = q_cmd(t) − q_plan(t)`（或 `q_obs(t+1) − q_plan(t)`）；
- 训练 `ρ_ψ(s_t, Δ_{t−k:t}, skill)` → `δq`，零初始化，`||δq|| ≤ δ_max`（如 0.05 rad）；
- 损失：`L = ||δq − δ*||² + λ||δq||² + λ_s||δq_t − δq_{t−1}||²`；
- 只在接触 / 铰接技能上采样；自由段标签为 0。

**仿真 RL 阶段**：

- 环境：MuJoCo / Isaac G1 + 6–8 个任务（Unlock、Plug、Zip、Syringe、Pour、PegInsert、BookInsert、Drawer）；
- 基座 VLA 冻结；残差 actor `π_δ(δq | s)` 为有界 MLP / SAC；
- 观测：关节、EE、对象位姿（特权 critic）、Δ、技能；
- 奖励：`r = Δprogress + 1[success] − λ_c||δq||² − λ_j||δq_t−δq_{t−1}||² − λ_t`；
- 域随机化：摩擦、质量、关节阻尼、延迟、视觉噪声、对象位姿；
- 算法：SAC（连续残差）或 PPO（高斯残差）；2–4 天 / 8 GPU。

**蒸馏阶段**：

- 把 `ρ_ψ` / RL actor 蒸馏到 VLA action head 的残差通道；或保留小型确定性 MLP（若合规允许）；
- 蒸馏损失：`||δq_student − δq_teacher||²` + 任务损失；
- 推理门控：仅当 `c_t=1` 或技能 ∈ {insert, zip, unlock, plug, pour} 时启用；零初始化；有界；可一键关闭。

### 4.8 技能级 RL 与恢复

- **状态**：VLA 特征、当前技能、progress、Δ 统计、夹爪、对象可见性；
- **动作**：下一技能 + 参数残差（目标点 / 轴 / 柔顺）；
- **奖励**：`r = 1[success] + step_score + Δprogress − λ_t − λ_retry·retries`；
- **算法**：PPO / GRPO；仿真并行 64–256 环境；2–3 天；
- **恢复训练**：随机扰动（对象位移、夹爪打滑、人为遮挡 / 推搡、延迟）；失败后奖励恢复成功；用 ReCoVLA 式失败条件残差 / ROVE 式价值不匹配恢复；
- **人为干扰**：TRIP 式事件触发（人靠近 / 遮挡）→ `wait` / `recover`；不依赖预测，只做反应；
- **蒸馏**：router 蒸馏回 VLA 的 skill head；恢复技能保留为 token，规则触发。

### 4.9 接口工程与延迟

- **控制空间**：joint；`action_chunk_size=8`（或 12）；30 Hz。
- **延迟目标**：p95 < 0.6D（D 为 evaluator 的 deadline；README 未给出，先用 200 ms 量级做内部目标）；动作无离群、无 NaN、无超限。
- **工程**：
  - 共享后端，per-port 状态隔离（`last_cmd`、`delta_hist`、`skill_state`、`residual_state`）；
  - 预热（模型 / CUDA / IK）；批处理多 port；异步图像预处理；
  - `get_action` 内不做动态内存分配 / 不做磁盘 IO；预分配 buffer；
  - 输出前 clamp + shape / token 校验；异常回退到上一 chunk 的安全子集；
  - 监控 p50 / p95 / p99、动作平滑度、Δ 分布、技能切换频率。
- **模型**：3–4B fp16/bf16；4 相机 320×240；视觉 token 压缩；T_a=8；避免 14B WAM 实时推理。

### 4.10 合规设计

- **一个策略类、一个 checkpoint**：skill-MoE 是条件计算，不是多模型；router / residual 是同一计算图内的模块。
- **残差蒸馏**：优先把残差蒸馏进 action head；若保留小 MLP，需证明它是策略的一部分、非任务级切换、无外部调用。
- **确定性模块**：IK / 限位 / 安全检查是确定性后处理，不是学习策略；不引入外部模型 / 云调用。
- **无音频 / 力觉假设**：只用官方观测；不伪造传感器。
- **reset 清空**：所有跨 episode 状态清零；不缓存评测集答案。
- **不硬编码评分**：只用公开任务语言、观测、动作；不针对隐藏评分公式做特判。
- **可复现**：固定 seed、记录配置、保留消融；官方要求时提供模型卡 / 数据说明。

## 5. 伪代码

### 5.1 策略类

```python
class JDSCPolicy:
    def __init__(self):
        self.base = load_vla("molmoact2|walloss|dm0")   # 3–4B
        self.skill_head = SkillMoE(...)                  # 单 checkpoint 条件计算
        self.router = SkillRouter(...)
        self.joint_drive = JointDrive(...)
        self.residual = ContactResidual(...)             # 零初始化、有界
        self.reset()

    @property
    def metadata(self):
        return {
            "control_space": "joint",
            "obs_delta_indices": [-1, 0],                 # 可按需
            "image_resize": (320, 240),
            "action_chunk_size": 8,
            "token": "...",
        }

    def reset(self):
        self.last_cmd = None
        self.delta_hist = []
        self.skill = "reach"
        self.progress = 0
        self.chunk_buf = None
        self.residual_state = None

    def get_action(self, obs):
        # 1) 预处理
        imgs = preprocess(obs.images)                    # 4×RGB
        q = concat(obs.left_arm, obs.right_arm)
        g = concat(obs.left_gripper, obs.right_gripper)
        lang = obs.language
        delta = compute_delta(self.last_cmd, q) if self.last_cmd else zeros(14)
        self.delta_hist = update(self.delta_hist, delta)

        # 2) 基座 VLA
        feat, skill_logits, params, q_plan = self.base(imgs, lang, q, g, delta, self.last_cmd)

        # 3) 技能路由 + pre/post 校验
        skill = self.router(feat, self.skill, self.progress, delta, g)
        if not pre_ok(skill, obs, self.skill):
            skill = "recover" if self.progress > 0 else "reach"
        self.skill = skill
        self.progress = update_progress(skill, obs, delta)

        # 4) 关节驱动
        q_cmd = self.joint_drive(q, q_plan, skill, delta)

        # 5) 接触残差（门控）
        if contact_gate(delta, skill):
            dq = self.residual(q_plan - q, self.delta_hist, skill)
            q_cmd = clamp(q_cmd + dq, q_min, q_max)

        # 6) 安全 / 平滑 / chunk
        q_cmd = safety_clamp(q_cmd, q, dq_max)
        q_cmd = smooth(q_cmd, self.last_cmd)
        action = build_action(q_cmd, g, pivot=0.15, T_a=8)
        self.last_cmd = q_cmd
        return action
```

### 5.2 关节驱动

```python
def joint_drive(q, q_plan, skill, delta):
    x_des = forward_kinematics(q_plan)
    J = jacobian(q)
    lam = adaptive_damping(J)                        # 奇异点增大
    dq = J.T @ solve(J @ J.T + lam**2 * I, x_des - fk(q))
    q_star = q + dq
    q_star = clip(q_star, q_min + margin, q_max - margin)
    q_star = limit_velocity(q_star, q, dq_max)
    alpha = skill.compliance * contact_indicator(delta, skill)
    q_star = q_star - alpha * delta                  # Δ 柔顺
    return q_star
```

### 5.3 残差训练

```python
# Stage A: 演示监督
for batch in contact_demos:
    delta = q_cmd_prev - q_obs
    target = q_cmd - q_plan
    pred = rho(s, delta_hist, skill)
    loss = mse(pred, target) + l2(pred) + smooth(pred)

# Stage B: 仿真残差 RL（base frozen）
for rollout in sim:
    delta = q_cmd_prev - q_obs
    dq = actor(s, delta_hist, skill)                 # bounded
    r = progress + success - c1*||dq||^2 - c2*||ddq||^2 - c3
    update(actor, critic, r)

# Stage C: 蒸馏
for batch in demos_and_sim:
    loss = mse(student_residual(s), teacher_residual(s)) + task_loss
```

### 5.4 技能级 RL

```python
for rollout in sim_with_disturbance:
    skill = router(feat, prev_skill, progress, delta)
    r = success + step_score + progress - time - retry_penalty
    update_router_ppo(r)
    if failed:
        recover_skill = select_recovery(...)
        r_recover = success_after_recover - time
        update_recovery(r_recover)
```

## 6. 关键数学

### 6.1 指令-到位差作为接触代理

准静态关节阻抗控制下：

```
τ_cmd = K (q_cmd − q) + D q̇
τ_cmd − τ_ext = 0（稳态）
⇒ q_cmd − q ≈ K⁻¹ τ_ext
⇒ Δ = q_cmd − q ≈ −K⁻¹ τ_ext
```

因此 `||Δ||_W` 是外力 / 接触的代理；方向 `−Δ` 近似外力方向。注意：Δ 还包含跟踪滞后、摩擦、重力补偿误差；用自由段基线 `Δ_free` 做校准：

```
Δ_contact = Δ − Δ_free
c_t = 1[||Δ_contact||_W > θ_s]
```

### 6.2 阻尼 IK

```
q* = q + Jᵀ (J Jᵀ + λ² I)⁻¹ (x_des − x)
λ = λ0 · (1 + κ / (σ_min + ε))
```

`σ_min` 为最小奇异值；接近奇异点时 λ 增大，避免关节速度爆炸。

### 6.3 柔顺 / 导纳

```
q_cmd = q* + K_s⁻¹ F_ext
F_ext ≈ −K Δ
⇒ q_cmd = q* − α_s Δ,  α_s = K_s⁻¹ K
```

`α_s` 按技能调：自由段 0；抓取 0.1–0.2；插入 / 铰接 0.3–0.6；倒液 / 拉链 0.5–0.8。

### 6.4 螺旋轴估计

相对变换 `T_t⁻¹ T_{t+1}` 对应螺旋运动 `exp(ξ̂ θ)`；`ξ = (ω, v)`。

- revolute：轴方向 `ω/||ω||`，轴上一点 `o = ω × v / ||ω||²`；
- prismatic：方向 `v/||v||`，`ω≈0`；
- 多帧用因子图 / 鲁棒最小二乘融合；`Σ_ξ` 作为置信度，低置信度触发探测。

### 6.5 残差 RL 目标

```
max_πδ  E[ Σ_t ( r_progress + r_success − λ_c||δq_t||² − λ_s||δq_t − δq_{t−1}||² − λ_t ) ]
s.t.    ||δq_t||∞ ≤ δ_max,  base frozen,  δq zero-init
```

### 6.6 技能级 RL 目标（GRPO 形式）

```
J(θ) = E_{o~πθ_old, {a_i}~πθ_old} [
  (1/G) Σ_i min( ρ_i Â_i, clip(ρ_i, 1−ε, 1+ε) Â_i )
]
ρ_i = πθ(a_i|o) / πθ_old(a_i|o)
Â_i = (R_i − mean(R)) / std(R)
R = success + step_score + progress − time − retry_penalty
```

## 7. 实验设计与门控

### 7.1 数据与任务分组

- **全部**：32 任务；训练 / 留出按任务 + 对象 + 背景分组，避免泄漏。
- **接触密集子集**：Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、RemovePinnedNote。
- **铰接子集**：Unlock、ZipUp、PlugCharger、DisconnectEthernet、Syringe、RemovePinnedNote。
- **长程子集**：FoldTowel、PackBag、OrganizeBookshelf、ArrangePlates、ToolboxStorage、StoreCups。
- **干扰子集**：人为干扰 / 对象移位 / 遮挡（按挑战五类泛化轴）。

### 7.2 基线与消融

| 基线 / 消融 | 目的 |
|---|---|
| I-11（vision + proprio，EE / MPC） | 继承基线 |
| 单体 VLA（MolmoAct2 / WALL-OSS / DM0） | 头部风格基线 |
| 单体 + joint（无 Δ / 无残差） | 验证 joint 本身 |
| 单体 + Δ 检测（无残差） | 验证 Δ 信号 |
| 单体 + 监督残差 | 验证残差 |
| 单体 + skill-MoE（无残差） | 验证技能组合 |
| 单体 + skill-MoE + 残差 | I-12 完整 |
| 单体 + skill-MoE + 残差 + 技能 RL | 验证 RL |
| EE vs joint | 控制空间消融 |
| T_a=4 / 8 / 12 | 延迟 / 反应性消融 |
| 320×240 vs 224×224 | 视觉分辨率消融 |

### 7.3 指标

- **主指标**：官方成功率、步骤分。
- **子集**：接触密集、铰接、长程、干扰。
- **过程**：Δ 接触 F1 / AUROC；技能准确率；技能切换次数；恢复成功率；残差幅度 / 饱和率；动作平滑度（jerk）；p50 / p95 / p99 延迟；超时率；NaN / 超限次数。
- **统计**：每任务 ≥ 20 episodes；3 seeds；bootstrap 95% CI；配对比较；报告每任务胜率，不只均值。

### 7.4 门控

| 门 | 阶段 | 通过条件 | 不通过处理 |
|---|---|---|---|
| G0 | Phase 0 离线 | Δ 接触 F1 ≥ 0.8（接触子集）；残差重放误差 ↓ ≥ 20%；技能分割覆盖 ≥ 95% | 残差降级为辅助；joint-drive 保留 |
| G1 | Phase 1 离线 / 回放 | skill-MoE + 残差在长程 / 接触 +2 pp；整体不退 > 1 pp；技能准确率 ≥ 90% | skill-MoE 退化单头 + skill embedding |
| G2 | Phase 2 仿真 | 残差 +3 pp 接触；恢复 +5 pp 干扰；p95 < 0.6D；无动作离群 | 只保留监督残差 + 规则恢复 |
| G3 | Phase 3 真机 | 官方分数 > 基线；接触子集 ≥ 35%；无异常 / 超时 | 回退 I-11 + joint-drive |

### 7.5 时间线

| 周 | 工作 | 产出 |
|---|---|---|
| 1 | 数据审计、技能分割、Δ 检测、监督残差 | G0 报告 |
| 2 | 基座 VLA 微调、skill-MoE、router、离线消融 | G1 报告 |
| 3–4 | MuJoCo 残差 RL、铰接轴、技能 RL、恢复 | G2 报告 |
| 5 | 3 任务真机测试通道 | 真机报告 |
| 6–8 | 32 任务全量、延迟 / 合规、消融 | 最终提交 |

## 8. 资源与算力

- **数据**：32k episodes / 169 h；AV1 视频约 811 GB（按 4 相机估算）；迭代先用 8–12 任务子集（约 1/3），全量微调再上 32 任务。
- **训练**：
  - 基座 SFT：8×A100/H100，3–5 天（LoRA 可降到 2–3 天）；
  - 监督残差：1×A100，1 天；
  - 仿真残差 RL：8×A100，2–4 天；
  - 技能级 RL：8×A100，2–3 天；
  - 蒸馏：1–2×A100，1 天。
- **推理**：3–4B bf16 约 7–9 GB 权重；单卡 L40S / A10G 可跑 2–4 个 port（视 batch / 图像编码）；共享后端 + 端口隔离。
- **存储 / 工程**：特征缓存、技能标签、Δ 统计、实验追踪；AV1 解码 CPU 开销需预估。
- **人力**：2–3 人（VLA 训练、仿真 RL、工程 / 评测）。

## 9. 风险与缓解

| ID | 风险 | 影响 | 缓解 |
|---|---|---|---|
| R15 | 关节 IK 奇异 / 限位 | 动作抖动、超限 | 阻尼 IK、限位 margin、速度 / 加速度限制、EE 回退 |
| R16 | Δ 受跟踪滞后 / 摩擦干扰 | 接触误检 | 自由段基线校准、中值滤波、视觉交叉验证、按技能阈值 |
| R17 | 技能分割错误 | router 学错 | VLM + 人工抽检、事件检测、RL 修正、pre/post 校验 |
| R18 | skill-MoE / 残差合规 | 被判多模型 | 单 checkpoint、条件计算、残差蒸馏、单头回退 |
| R19 | sim2real 残差伤害自由段 | 整体退化 | 零初始化、有界、门控、只在接触技能启用、真机小步验证 |
| R20 | 延迟 / chunk 开环 | 评测超时 / 误差 | 3–4B、T_a=8、共享后端、预热、p95 监控 |
| R21 | 过拟合 32 任务 | 泛化差 | 留出任务 / 对象 / 背景、增强、铰接先验、对象中心 |
| R22 | 人为干扰 / 恢复失败 | 长程任务崩 | 失败检测、恢复技能、TRIP 式事件触发、两次失败回安全姿态 |
| R23 | 数据 / 许可 / 解码 | 训练受阻 | 只用官方数据集、遵守许可、AV1 解码预算、子集迭代 |

## 10. 合规性检查清单

- [ ] 一个策略类、一个 checkpoint；skill-MoE 是条件计算，不是多模型。
- [ ] 残差已蒸馏进 action head，或证明小 MLP 是同一策略的一部分。
- [ ] 无任务级权重切换、无外部模型 / 云调用、无在线 RL。
- [ ] 只用官方观测（4 RGB + 本体 + language）；无音频 / 力觉 / 触觉假设。
- [ ] `reset()` 清空所有跨 episode 状态。
- [ ] 输出形状 `(T_a, ...)`、token、control_space 正确；动作在限位内。
- [ ] 不硬编码隐藏评分 / 评测集答案；不针对 evaluator 特判。
- [ ] 记录配置 / seed / 消融；可按要求提供模型卡 / 数据说明。

## 11. 来源（检索日期 2026-12-18）

**沿用第 1–4 轮来源 [S1]–[S17]**；其中 [S2] 为官方 Feishu 手册：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（检索 2026-12-18；正文客户端渲染，未能读取）。

| 编号 | 来源 | 用途 |
|---|---|---|
| [S18] | https://unibot.unitree.com/leaderboard.html | 排行榜 Top 8、成功率 / 步骤分 |
| [S19] | https://unibot.unitree.com/challenges.html | 32 任务、32k episodes、169 h、五类泛化 |
| [S20] | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 个任务数据集 |
| [S21] | https://github.com/unitreerobotics/unibot_submission | 观测 / 动作目录、metadata、joint/ee 互斥、无音频 / 力觉 |
| [S22] | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json | 30 fps、4 相机、7+7 关节、has_audio=false |
| [S23] | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Unlock/raw/main/meta/stats.json | 动作 / 状态范围、夹爪 0–4.5、pivot |
| [S24] | https://support.unitree.com/home/en/G1_developer | G1 关节 / 限位 / 整机最大力矩 |
| [S25] | https://arxiv.org/abs/2605.02881 | MolmoAct2 |
| [S26] | https://huggingface.co/x-square-robot/wall-oss-0.5 ; https://github.com/X-Square-Robot/wall-x | WALL-OSS |
| [S27] | https://arxiv.org/abs/2602.15922 ; https://dreamzero0.github.io/ | DreamZero WAM |
| [S28] | https://www.spirit-ai.com/en/research/spirit-v1-5 | Spirit-v1.5 |
| [S29] | https://arxiv.org/abs/2602.14974 | DM0 |
| [S30] | https://arxiv.org/abs/2602.12099 | GigaBrain-0.5M* / RAMP |
| [S31] | https://proceedings.iclr.cc/paper_files/paper/2026/file/cbfbcb4da14235bd69b134070898ae9d-Paper-Conference.pdf | SimpleVLA-RL（GRPO） |
| [S32] | https://proceedings.iclr.cc/paper_files/paper/2026/file/163a875ab0c2631ed30b7435c4c9b8f1-Paper-Conference.pdf | PLD（残差 RL + 蒸馏） |
| [S33] | https://arxiv.org/abs/2606.22860 | HiL-ResRL |
| [S34] | https://proceedings.iclr.cc/paper_files/paper/2026/file/e5681277af35789f6c9dfcaf83047aec-Paper-Conference.pdf | RFS（残差流引导） |
| [S35] | https://arxiv.org/abs/2612.24864 | Camera is All You Need（Δ 接触代理 + 残差） |
| [S36] | https://www.merl.com/publications/docs/TR2026-141.pdf | ORIGAMI（单次 RGB-D 铰接） |
| [S37] | https://arxiv.org/html/2601.01438 | Buchanan 等（在线铰接估计 / 因子图） |
| [S38] | https://arxiv.org/abs/2602.23253 | SPARR（sim base + real residual） |
| [S39] | https://arxiv.org/abs/2609.19962 | Hybrid residual RL（书插入） |
| [S40] | https://openaccess.thecvf.com/content/CVPR2026/papers/Zhang_AtomicVLA_Unlocking_the_Potential_of_Atomic_Skill_Learning_in_Robots_CVPR_2026_paper.pdf | AtomicVLA（atomic skill MoE） |
| [S41] | https://arxiv.org/abs/2611.08917 | PRISM（primitive routing） |
| [S42] | https://arxiv.org/abs/2611.37211 | SPELL（skill LoRA 组合） |
| [S43] | https://arxiv.org/html/2602.21531 | LiLo-VLA（linked object-centric policies） |
| [S44] | https://ieeexplore.ieee.org/document/11399854 | DeCo（技能分解 / 链式） |
| [S45] | https://arxiv.org/abs/2606.09630 | ReCoVLA（失败恢复残差） |
| [S46] | https://arxiv.org/html/2609.27450v1 | Bee（干预自适应 RL） |
| [S47] | https://arxiv.org/abs/2606.17011 | ROVE（价值不匹配恢复） |
| [S48] | https://arxiv.org/abs/2611.27182 | TRIP（事件触发中断） |
| [S49] | https://arxiv.org/abs/2609.03889 | FWBC-VLA（无传感器关节残差） |
| [S50] | https://openaccess.thecvf.com/content/CVPR2026/papers/Li_ForceVLA2_Unleashing_Hybrid_Force-Position_Control_with_Force_Awareness_for_Contact-Rich_CVPR_2026_paper.pdf | ForceVLA2（力觉 VLA；仅作对照，API 不可用） |
| [S51] | https://arxiv.org/abs/2602.12532 | CRAFT（力觉 VLA；仅作对照） |
| [S52] | https://arxiv.org/abs/2603.12665 | TacVLA（触觉 VLA；仅作对照） |
| [S53] | https://unibot.unitree.com/runs.html | 逐任务运行示例（Plug / Test Tubes / Syringe 等） |
| [S54] | https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge | 32k / 169 h 数据摘要 |
| [S55] | https://tech.ifeng.com/c/8ueO0H1KMK7 | 赛事报道 / 任务背景（媒体，非官方） |
| [S56] | https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html | 赛事解读（媒体，非官方） |
| [S57] | https://docs.westonrobot.com/guides/unitree/g1_dev_guide/ | G1 关节限位 / 参数 |
| [S58] | https://robotdata.dev/hardware/unitree-g1 | G1 执行器 / 力矩汇总（第三方） |
| [S59] | https://allenai.org/papers/molmoact2 | MolmoAct2 项目页 |
| [S60] | https://huggingface.co/docs/lerobot/walloss | WALL-OSS LeRobot 文档 |

**未核验 / 需跟进**：

- 官方 Feishu 手册正文（客户端渲染，curl 不可读）[S2]；单模型 / 评分 / 控制频率 / chunk 时序以官方为准。
- `leaderboard_data.json`、`tasks_v2/<slug>/info.json` 被 EdgeOne 拦截（HTTP 567），无法取得逐任务官方 JSON。
- 头部队伍技术细节未公开；模型家族为推断。
- 手臂峰值扭矩约 25 N·m 为第三方汇总；官方只给整机最大 120 N·m。
- 逐任务 runs 为示例，不是全量分解。

## 12. 本轮最值得押注

**用关节空间「指令-到位差」Δ 作为免费接触力代理，训练可蒸馏的接触残差，并嵌入单模型技能语法，专攻 Unlock / Zip / Plug / Syringe 等末端接触相——这是不新增传感器、不违反单模型约束下，最可能把榜首 29.7% 推过 35% 的杠杆。**
<!-- ARTIFACT:END -->

