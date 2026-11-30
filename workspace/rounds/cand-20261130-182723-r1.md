<!-- IDEA:START -->
**灵感词**：知识图谱、关节空间控制、研究空白

**继承关系**：状态文件上一轮为第 3 轮（灵感词：能耗优化/碰撞检测/产学研合作，IP-U-01~15）。本轮为第 4 轮，在其上「深化+修剪」：

1. **新增三项、合并两项**：新增 IP-U-16（跨任务操作知识图谱 OG-KG）、IP-U-17（关节空间优先的混合执行层）、IP-U-18（研究空白测绘）；IP-U-06 并入 IP-U-17 不再单独立项，IP-U-11 的 gap 特征被 IP-U-16 吸收后退役。有效清单 16 项。
2. **IP-U-14 的 L2 改为「域内优先」**：本轮在 HuggingFace 发现官方 G1+Dex1 的非挑战赛数据集族（G1_WBT_* 全身任务、G1_Dex3_*、sim 数据集，F29）——域差比 DROID 小一个量级；共训数据采购顺序变为「官方域内 → DROID → MimicGen」。
3. **IP-U-09 增加第二官方资产**：unitree_sim_isaaclab_usds（2026-11-23 更新，assets.zip 1.34GB，Apache-2.0）与 unitree_model/G1/{23,29}dof——孪生从「只有 MJCF 本体」升级为「本体+成套场景资产可用」。
4. **IP-U-07 拿到高质量标签源**：tasks_v2/info.json 官方逐任务给出 score_steps（中英+分值）与 difficulty（F28）——第 3 轮「按得分点规则自动切分标签」的歧义风险大降，升 P1 的条件成熟（本轮仍记 P2，因为训练管线要等 IP-U-14 定型）。

**直觉与动机**：

1. **「知识图谱」→ 官方把「任务的符号结构」白送，而语言指令全程不变（F14）逼策略自行推断进度。** 本轮抓到 tasks_v2 的 info.json：每个任务有 difficulty、score_steps（中英+分值）、generalization（unseen_object_3「缺少××」、human_1/human_4 人工注解如「杯子向后」「将插头拔起」）与 5 个示例 episode（F28）。把 32 份 JSON 拼起来就是一张天然的**任务-子目标-对象-干扰**异构图：score_steps 是链式子目标 DAG；human_note 是**官方标注的干扰事件语义**（移动/拿走/撤销已完成得分点）；unseen_object_3 明确了每个任务的「未见物品」缺什么。第 3 轮的 SSM 是实例层短时记忆（这一帧桌上有什么），KG 是跨任务/跨 episode 的符号记忆（这类任务按什么顺序做什么、这个物体能怎么被操作、人会怎么捣乱）。三个消费方：①**未见物品接地**（泛化轴 #4：把未见物体的属性与已知物体相似匹配，迁移抓取/操作先验）；②**子目标程序 bootstrap**（IP-U-07 的进度判别器不用从零学结构；IP-U-12 的「先易后难」风控有拓扑序；IP-U-15 的价值头有子目标粒度）；③**语言增广的 KG 一致性约束**（IP-U-03 改写指令时沿 similar_to 边替换物体，并用孪生回放验证改写是否仍然可行）。KG-M3PO、3D 场景图等相关学术工作存在（F32），但**没有人在 UniBot 这种「指令冻结+固定 chunk+无力觉」的提交约束下把任务图用成提交级模块**——这正是 IP-U-16 的差异点。

2. **「关节空间控制」→ 本轮拿到接口的全部真凭实据，发现「可下达的动作自由度」比想象的小得多。** README §3 确认：joint 模式下动作 = 双臂 7+7 + 夹爪 1+1 + **pivot(7)「下身/pivot 目标」**（F24）；数据集侧 action 还有 lower_body(15)/waist(3)/base_command(4) 等，但**评测接口不收它们**（F25）——策略无法直接命令腿和腰，只能命令双臂与一个 7 维「下身/pivot」通道。而 PlugCharger 首个 episode 前 100 帧统计：pivot 全程恒定（平移 0、四元数 (0,0.15,0,0.74)，std=0）、12 个腿关节 std≤0.003（站姿锁定）、腰只有 pitch≈0.159rad 微动、双臂 ±1.25rad 大幅、夹爪 3.58~4.48（F26）。三条工程结论：(a) **演示证明桌面任务不需要移动底座**——默认策略应为 pivot=初始值 hold（而不是训一个输出头），把模型容量省给双臂；(b) 官方 g1_29dof.xml 给出每个关节的 range 与电机力矩（手臂 ±25N·m、腕 pitch/yaw 仅 ±5N·m，F27）→ 关节空间**有效性护栏**（限位/速度/接缝连续/jerk）有了确定参数；(c) 「whole-body reach」在本赛题只剩 pivot 一个合法出口，而 pivot 的执行语义（步态移动？平衡控制器？）完全未公开 → 保守默认 + 列为头号开放问题。关节空间因此从「第 3 轮的一个兜底」升级为**默认动作表示 + 结构化分解 + 有效性护栏**的执行层（IP-U-17），并与 IP-U-13 的笛卡尔碰撞护栏正交互补（一个管「值不可以」，一个管「会撞到哪里」）。

3. **「研究空白」→ arXiv 检索说明：热点全在，但没人同时满足本赛题的四条硬约束。** 本轮按主题抓取 2026 年最新论文（F32）：DiffGR00T（humanoid whole-body VLA 的可微执行训练）、Test-Time Compute for Humanoid BFMs（命令-执行 gap）、τ0-VLA（world-model 引导的测试时计算）、Think-like-World-Model（世界模型表征蒸馏进紧凑 VLA）、Route-Guided CBF-QP Repair（VLA 安全修复）、Episode-Calibrated Action Prefixes（robot-object 图校准 chunk 前缀！）、KG-M3PO（3D 场景图+知识的多任务 RL）、Metric-VLA、COMPASS（agentic reasoning+compiled task fields）、Beyond the Happy Path（世界模型在失败数据上崩溃）。结论分两层：① 赛道极度拥挤——**每一条我们的候选创新都有 2026 年的高相关工作**，自嗨式「首创」叙事必须放弃；② 但把 UniBot 的约束清单（固定 T_a 开环执行、无力觉、桌面人形+pivot 接口、官方 32 任务五轴泛化、真机配额稀缺）逐篇打勾，**没有一篇同时命中全部五条**。这就是 IP-U-18 的存在理由：把「文献已解决（直接抄工程）」与「本赛题特化（我们的增量）」画成一张矩阵，每个空白格子挂到一个 IP 编号上，每轮更新，防止清单烂掉。

**关键洞见**：三个词合成一条主线——**本届最大的结构性不对称：符号知识免费公开（tasks_v2 info.json 的 DAG/干扰注解），物理自由度被接口锁死（joint/ee+pivot，其余 15 维不收）。** 所以创新方向不是「找一个更猛的 VLA」，而是**把免费的符号知识（KG）灌进被锁死的物理通道（关节空间执行层），并用第 3 轮的孪生（IP-U-09，现在有官方 USD 场景资产加持）当唯一验收仪器**。第 3 轮的 Policy_Step v3 因此长出第四层「符号层」：v4 骨架 = 符号层（KG）+ 感知层（SSM）+ 决策层（VLA）+ 执行层（Geo：碰撞护栏+关节有效性护栏+预演）。

**本轮最大风险**：①**pivot 语义黑箱**：7 维下身通道到底怎么执行（若生产端真会让机器人步态移动，学习输出 pivot 位移就是 DNF 风险；若只支持微小姿态调整，whole-body reach 故事直接归零）——本轮只能 hold，等手册；②**KG 错误的传导**：错误 affordance 会直接污染未见物品接地与语言增广——所有 KG 派生数据必须过孪生回放（IP-U-10 纪律），KG 本身要人工抽检（32 任务×3 条）；③**关节统计只来自 1 个 episode 的前 100 帧**（F26），「腿锁定/腰微动」需在 32 任务全量上复核（E20）；④arXiv 结论迁移到官方任务的域差（它们多用 Franka/ALOHA/全扭矩人形，UniBot 是位置控制的 G1+平行夹爪）。

**一句话押注**：押 **IP-U-16（OG-KG）× IP-U-17（关节空间执行层）**：前者把官方免费白送的 score_steps DAG 与 human/unseen 注解变成「未见物品接地 + 子目标程序 + 增广约束」三合一资产，直接补语言指令冻结造成的进度盲区；后者用官方 joint range/力矩表把动作 chunk 变成确定可执行的关节轨迹（pivot hold、腿锁定、腕降额）；两者由 IP-U-09 孪生（新增官方 USD 资产）与 IP-U-14 域内新数据（G1_WBT）共同验收。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 4 轮（灵感：知识图谱 / 关节空间控制 / 研究空白）

> 轮次说明：状态文件上一轮为第 3 轮（灵感词：能耗优化/碰撞检测/产学研合作，IP-U-01~15）。本轮在其上「深化+修剪」：新增 IP-U-16~18，IP-U-06 并入 IP-U-17、IP-U-11 退役；§2.1~2.3、E1~E12、R-U-01~15 承前有效，不再重述。

## 0. 本轮核查更新（新增 F22~F32，均检索于 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F22 | **榜单/runs 仍「即将发布 Coming Soon」**（首页、榜单页、runs 页三处一致；榜单页标题带「Ranking · Live」字样但表格无数据）。榜首成功率仍无从核实——「头部方案做法与瓶颈」目前只能靠数据集与文献推演，不能靠榜单 | [index](https://unibot.unitree.com/index.html) / [leaderboard](https://unibot.unitree.com/leaderboard.html) / [runs](https://unibot.unitree.com/runs.html) |
| F23 | 挑战赛页新增规模统计：**32 任务 / 32000 episodes / 169 小时**；任务卡由 JS 动态加载（T00 占位）；规则手册链接有两个版本（中/英）但**均为飞书登录墙，webfetch 取不到正文** | [challenges.html](https://unibot.unitree.com/challenges.html)；手册：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（中）/ https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh（英） |
| F24 | README §3 动作目录全量确认：**joint 模式 = left/right_arm(7) + 左右 gripper(1) + pivot(7)；ee 模式 = 左右 ee_pose_gripper_base(6) + grippers + pivot(7)**；pivot 说明为「**下身 / pivot 目标**」，两种模式共用；chunk 索引 0 最先执行，「直至评测端再次调用 get_action」（开环承诺语义）。另：每个 episode 开始调用 `reset()` | [README.zh §3](https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md) |
| F25 | 数据集 action 侧 key 远多于评测接口：action 含 left/right_arm(7)、grippers(1×2)、**lower_body(15)**、**pivot(7)**、waist_action_joint(3)、left/right_leg(6,6)、base_command(4)、ee poses(6×2)、action_torso(6) 等；obs 侧另含 state_torso(6)、state_d435(6)、waist_state_joint(3)、recomputed_ee_valid(1)。**评测接口只收其中 arms+grippers+pivot** → 「全身 VLA 直出」在接口层被砍掉 15 维 | [PlugCharger info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/blob/main/meta/info.json) |
| F26 | **PlugCharger episode_0 前 100 帧动作统计**：pivot 全程恒定 = (x,y,z)=(0,0,0),(qx,qy,qz,qw)=(0,0.15,0,0.74)，std=0；12 个腿关节 std≤0.003（站姿锁定，均值如 L hip_pitch −0.388/knee 0.713）；腰 3 关节仅 pitch≈0.159rad（±0.003）微动；双臂范围 ±1.25rad；左夹爪 ∈[3.58,4.48]、右夹爪恒 4.5。⇒ 桌面任务演示**不需要移动底座** | datasets-server rows API（offset 0, length 100） |
| F27 | 官方 g1_29dof.xml（BSD-3）关节表全量拿到：**手臂** shoulder_pitch[−3.089,2.670]/roll[−1.588,2.252]/yaw ±2.618、elbow[−1.047,2.094]、wrist_roll ±1.972、wrist_pitch/yaw ±1.614；**腰** yaw ±2.618、roll/pitch ±0.52；**力矩** 肩/肘/腕roll ±25N·m、**腕 pitch/yaw 仅 ±5N·m**、腰 88/88/50、膝 139 | [unitree_mujoco/g1/g1_29dof.xml](https://github.com/unitreerobotics/unitree_mujoco/blob/main/unitree_robots/g1/g1_29dof.xml) |
| F28 | **tasks_v2 info.json 结构确认（10/32 任务抓到，4 个 slug 404）**：字段 = task_id/slug/difficulty(易/中/难)/中英名称与描述/**scoring_points + score_steps（含分值）**/generalization{unseen_object_3「缺少××」, human_1_note, human_4_note}/5 个示例 episode(video)。例：T01 hang_the_cup 易(50+50, unseen=缺红杯与塑料架, human=杯向后/向右)；T10 plug_charger 难(30+30+40, unseen=缺其他颜色插排, human=抓插头前移动/将插头拔起)；T16 fold_towel 难(5×20, human=将叠完的毛巾翻开)；T12 unlock 难(30+30+40, unseen=缺绿锁, human=锁左移/中途拿走)；T06 color_arrangement 易(30+30+40)；T08 organize_bookshelf 易(50+50)；T19 zip_up 中(50+50)；T22 spell_robot 中(4×25)；T26 plug_in_ethernet 中(30+30+40) | [unibot.unitree.com/tasks_v2/<slug>/info.json](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json)（webfetch 可读；curl 直连被 EdgeOne 兜底到 index） |
| F29 | **HF 组织下发现域内新数据族（均 Apache-2.0）**：G1_WBT_*（G1+Dex1 全身任务，如 Put_Clothes_into_Washing_Machine、Make_The_Bed、Clean_The_Living_Room，2026-09/10 更新，含 base_pose/waist 等完整动作语义说明）、G1_Dex3_*（三指）、G1_Brainco_*、Z1_*、G1_Dex1_*_Sim（官方仿真）；**unitree_sim_isaaclab_usds（2026-11-23，assets.zip 1.34GB）**、unitree_model（G1/23dof、29dof 目录） | HF API/GitHub API |
| F30 | 数据集合集仍是 **32 个** G1_Dex1_*（全部 lastModified 2026-10-14）；用户所指核实为宇树 UniBot 世界挑战赛（全站一致，无同名赛事歧义） | [collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) |
| F31 | 提交仓库**自 v2（2026-08-21）起无新提交**——接口（含 T_a 形状强制、joint/ee 二选一、pivot 7 维）已稳定 3 个月，第 3 轮 F15/F20 结论继续有效 | GitHub commits API |
| F32 | arXiv 高相关论文快照（均为 2026 年）：DiffGR00T 2611.32665（humanoid WBC VLA 可微执行）、Test-Time Compute for Humanoid BFMs 2610.14896、τ0-VLA 2608.16885（世界模型引导测试时计算）、Think-like-World-Model 2609.24682（世界模型表征蒸馏进紧凑 VLA）、Route-Guided CBF-QP Repair 2611.01713（VLA 安全修复）、Episode-Calibrated Action Prefixes 2611.37403（robot-object 图校准 chunk 前缀）、KG-M3PO 2603.24083（KG+3D 场景图多任务 RL）、Metric-VLA 2611.37830、COMPASS 2611.37941、Beyond the Happy Path 2611.33925、OSMa-Bench++ 2605.26831、Can Visual World Models See Force? 2611.34422、Position: VLAs Cannot Be Verified 2606.30686、IronMind 2609.39403、COWBOY 2610.28948 | arXiv API |

**上一轮结论的存废**：F12（榜单无成绩）升级为 F22 仍成立；F13/F14/F19 继续有效；F16（数据集双目标定）继续有效；F20 继续（v2 后无新版）。**新失效项**：无。**新增开放问题**：pivot 执行语义、评测端 chunk 执行方式（插值/步进）、reset() 时机与跨 episode 记忆合法性、tasks_v2 404 的 4+ 个任务 slug。

## 1. 三个灵感词 → 赛题内可优化对象（先翻译，再创新）

| 灵感词 | 规则/接口侧事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 知识图谱 | language 全程不变（F14）；tasks_v2 官方逐任务结构化：DAG+分值+难度+干扰注解（F28） | 免费符号资产没人用；策略缺「指令侧推进器」；未见物品/human 两轴泛化缺符号桥 | IP-U-16：OG-KG 符号记忆层（喂 07/12/15/03） |
| 关节空间控制 | 动作=arms14+grippers2+pivot7，joint/ee 二选一（F24）；腿/腰不收（F25）；演示腿锁/腰微动/pivot 恒定（F26）；官方 range+力矩（F27） | 「全身」被锁死为 pivot 二元选择；29 DoF 本体只有 16 维真正可训；关节有效性（限位/力矩/接缝/jerk）无文献覆盖本接口 | IP-U-17：关节空间执行层（含 IP-U-06 并入的兜底） |
| 研究空白 | 榜单未上线、手册登录墙、无任何公开基线（F22/F23） | 算法新颖性无法单独卖钱；必须同时管理「文献撞车」与「基线缺位」两种风险 | IP-U-18：空白测绘矩阵（每轮更新）+榜单基线回填 |

**诚实的边界**：① KG 不是计分项，收益必须经泛化轴传导；且 unseen_object_3 的注解显示部分任务的「未见」只是**颜色/材质替换**（hang_the_cup 缺红杯、color_arrangement 只有塑料积木），KG 属性卡必须建到颜色/材质/尺寸/可抓性维度，否则增益低于预期。② 关节空间控制不能突破接口：腿 12+腰 3 维不可直接下达，「whole-body reach」只能赌 pivot 的未公开语义（本轮默认 hold）。③ 研究空白不产出分数，它的产出是「砍掉/加速某些 IP」的决策。

## 2. 定量推导（本轮的「物理」；§2.1~2.3 承前有效）

### 2.4 KG 的收益传导（符号 → 分数）

设五轴泛化中第 j 轴的成功率为 s_j，轴权重 w_j（=手册 α 的分解，未知，按 IP-U-08 贝叶斯处理，先验均等 1/5）。KG 直接触达的轴：unseen（物体级）、human（撤销后回到哪个子目标 = 进度判别）、rephrase（增广一致性）。则

```text
E[ΔScore | KG] ≥ w_unseen·(s1−s0) + w_human·Δs_recover + w_rephrase·Δs_rephrase
上界约束：s1−s0 ≤ 1 − s0（该轴成功率上限），且 w_unseen ≈ 1/5（先验）
⇒ 若 unseen 轴成功率 +10%，总分先验增益 ≈ +2%（不含 human/rephrase 的连带收益）
```

⇒ **KG 的诚实预期是「2~5% 总分」量级**，但它有三份间接收益不进这个式子：进度判别器的标签质量（E18 F1）、孪生预演的价值粒度（IP-U-15）、数据引擎的语言增广可行率（IP-U-03）。所以它是「低直接分、高杠杆」项——押注它等于押注整条符号管线的复用。

### 2.5 关节空间自由度账（接口 23 维 vs 本体 29 DoF）

```text
本体 29 DoF  = 12(腿: hip×3+knee+ankle×2 ×2) + 3(腰) + 14(臂: shoulder×3+elbow+wrist×3 ×2)
下达(joint)  = 14(臂) + 2(夹爪) + 7(pivot) = 23 维
下达(ee)     = 12(ee位姿) + 2(夹爪) + 7(pivot) = 21 维
不可下达      = 15(腿12+腰3) ——只能经 pivot 间接（且语义未公开）
演示方差分布（F26, 1 episode/100 帧）：腿 12 维 std≤0.003；腰 3 维仅 pitch≈0.159(±0.003) 非零；臂 ±1.25rad 大幅；夹爪 3.58~4.48
⇒ 有效动作方差 ≈ 100% 集中在 arms+grippers；「降维」不是优化而是「还原本质」
```

**弱电机约束（F27）**：腕 pitch/yaw 力矩上限 ±5N·m ≈ 肩肘的 1/5。取腕部等效惯量 I≈0.02kg·m²（Dex1 夹爪+腕节）⇒ 峰值角加速度 ≈250rad/s²，30Hz 下单步 |Δq| ≈ ½·α·Δt² ≈ 0.14rad 看似可行，但伺服阻尼与目标是连续轨迹时安全余量骤降——**shield 默认把腕 pitch/yaw 单步位移压到 ≤0.05rad（≈2.9°）**，与 ZipUp/FoldTowel 的手内翻转需求做联合标定（E13/E20），过保守则放松。

### 2.6 研究空白矩阵（5 条本赛题硬约束 × 12 篇 2026 论文）

约束口径：**C1** 固定 T_a 开环 chunk（ episode 内不可变）；**C2** 无力/触觉观测；**C3** 桌面人形 + pivot-only 下身通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺（离线优先）。

| 论文 | C1 | C2 | C3 | C4 | C5 | 与本赛题的差距一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| DiffGR00T 2611.32665 | ✗ | ✗(全扭矩) | ✓ | ✗ | ✗ | 全身 VLA 可微训练很强，但假设 torque 控制与 reactive 闭环 |
| Test-Time Compute Humanoid 2610.14896 | ◐ | ✗ | ✓ | ✗ | ✗ | 证明「不重训、加测试时算力补执行精度」，但场景是运动生成非操作 |
| τ0-VLA 2608.16885 | ◐ | ✗ | ✗ | ✗ | ✗ | 层级+世界模型测试时计算，固定基座双臂 |
| Think-like-WM 2609.24682 | ✓ | ✗ | ✗ | ✗ | ◐ | 蒸馏路线可保「单模型」合规——IP-U-15 的首选合规化路径 |
| Route-Guided CBF-QP 2611.01713 | ✗ | ✗ | ✗ | ✗ | ✗ | 安全修复最近的相关工作；无意图白名单、无 VLA 级任务接触放行 |
| Episode-Calibrated Prefixes 2611.37403 | ◐✓ | ✗ | ✗ | ✗ | ✗ | 与 T_a 问题最贴近（机器人-物体图预测校准前缀），但允许自适应变长——本赛题禁止 |
| KG-M3PO 2603.24083 | ✗ | ✗ | ✗ | ✗ | ✗ | 知识图谱+3D 场景图的 RL 多任务；无 VLA、无提交接口 |
| Metric-VLA 2611.37830 | ✗ | ✗ | ✗ | ✗ | ✗ | 度量指令闭环，与「标记位置」类得分点相关但无符号 DAG |
| COMPASS 2611.37941 | ◐ | ✗ | ✗ | ✗ | ✗ | compiled task fields 桥接 VLM 推理与执行——与 OG-KG 的「程序」层同构，可作参照 |
| Beyond Happy Path 2611.33925 | — | — | — | — | — | 世界模型在失败数据上崩溃 ⇒ 支持孪生失败标签的必要性（IP-U-09/03） |
| Can Visual WMs See Force? 2611.34422 | — | ◐ | — | — | — | 无力觉下「接触」只能事后推断的学术背书（R-U-18） |
| Position: VLAs Cannot Be Verified 2606.30686 | — | — | — | — | — | 支持「verifier/预演」层存在的立场论文（IP-U-15 的学术依据） |

**矩阵结论**：无一篇同时命中 ≥3 条；**C3∩C4（桌面人形 × 官方泛化协议）与 C1∩C4（固定 chunk × 五轴泛化）两格为空**。这两格正是 IP-U-17 与 IP-U-16 的占位逻辑。另注意 benchmark 级空白：**无公开榜单、无公开基线成绩、手册不可达** ⇒ 现阶段一切「领先」主张只能以「先跑通漏斗」（IP-U-01/03）+孪生内证据支撑，不能以「比 X 论文好」支撑（IP-U-18 的纪律）。

## 3. 创新点清单 v4（16 项有效；★=本轮新增）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v4 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | metadata 决策加 joint/ee 选择与 pivot hold（§2.5） |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 实例节点向 KG 实体绑定（IP-U-16 消费方） |
| IP-U-03 | 失败挖掘 + 语言改写数据引擎 | P0 | 语言增广加 KG similar_to 一致性约束 + 孪生回放验证 |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | human 事件类型改为从 KG 的 human_note 库检索（F28） |
| IP-U-05 | 接口/延迟/信用分工程 | P1 | 不变（p95 + N 端口 + §6 自检） |
| IP-U-07 | 子目标进度判别器 | P2 | **标签源升级**：官方 score_steps 中英+分值（F28）⇒ 切分歧义大降；等 IP-U-14 定型的训练管线 |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | 加 joint/ee、pivot 动作统计字段 |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | **第二官方资产**：unitree_sim_isaaclab_usds + unitree_model（F29） |
| IP-U-10 | sim-to-real 排序风险控制与提交策略 | P1 | 不变（验收仪器） |
| IP-U-12 | 暴露时间最小化 + 步效塑形 | P1 | 平滑正则的关节参数来自 F27 力矩表（腕降额） |
| IP-U-13 | 意图感知碰撞护栏 | P1 | 白名单从 SSM 升级为「SSM 接触槽位 × KG affordance」双源 |
| IP-U-14 | 产学研生态杠杆 | **P0（门）** | L2 域内优先（G1_WBT/Dex3，F29）；L1 前先跑 E21 joint/ee 跟踪 |
| IP-U-15 | 孪生内预演：可行性过滤 + 价值重排 | P2 | 合规化路径加「世界模型蒸馏进单模型」（2609.24682） |
| IP-U-16 | **★ 跨任务操作知识图谱 OG-KG** | **P1** | 新增（知识图谱） |
| IP-U-17 | **★ 关节空间优先的混合执行层** | **P1** | 新增（关节空间控制）；并入 IP-U-06 |
| IP-U-18 | **★ 研究空白测绘与对标** | **P0（方法）** | 新增（研究空白） |
| ~~IP-U-06~~ | （并入 IP-U-17） | — | 兜底伺服成为 17 的子模块 |
| ~~IP-U-11~~ | （退役） | — | gap 特征并入 IP-U-16 属性卡与 IP-U-10 |

### IP-U-16 ★ 跨任务操作知识图谱 OG-KG（新增，P1）

- **动机**：language 全程不变（F14）⇒ 策略无指令推进器；tasks_v2 官方逐任务给出 score_steps/difficulty/human_note/unseen_object_3（F28）⇒ **免费的、人工核对过的符号资产**；五轴泛化中 unseen/human/rephrase 三轴缺符号桥。
- **与现有方案差异**：KG-M3PO/场景图工作把 KG 用在 RL/规划上游；本方案把 KG 作为 **VLA 提交内的「符号记忆层」**——不生成动作，只提供：子目标程序（prog）、物体 affordance 先验、增广约束、进度/价值头的标签源。关键工程性质：**静态层在 `reset()` 时一次性装载（language 不变 ⇒ episode 内程序不变），在线只做实例绑定，零推理延迟压力**。
- **图结构**：节点 = Task/SubGoal/Object/Affordance/Contact/Human/Scene/Failure；边 = task-has-subgoal（链，F28 的 score_steps）、subgoal-requires-object（target/tool/container/support 槽位）、object-affords、object-similar_to（属性嵌入：颜色/材质/尺寸/可抓性/铰接）、human-disturbs（subgoal, 语义来自 human_note 库）、task-similar_to（共享对象/子目标）。
- **技术可行性**：高。离线：32 份 info.json + 32K 帧级统计（物体共现/接触/完成率）+ 轻量 VLM 属性卡 ≈ GPU-day 级；在线：O(#slots) 绑定。
- **所需资源**：tasks_v2 ×32（已知 4+ slug 404，开放问题 14）、32K、可选 Qwen-VL 级 VLM、IP-U-09 孪生（验证）。
- **落地步骤**：①harvest 全部 32 info.json → 程序库（DAG+分值+难度+干扰先验）；②从 32K 抽物体共现→接触→完成率统计填 affordance 表；③VLM 生成物体属性卡 → similar_to 图（**必须含颜色/材质维度**，§1 诚实边界）；④接口：reset() 装载 prog+priors；未见物体走 attribute-match→prior transfer；⑤孪生回放验证所有 KG 派生数据（IP-U-10 纪律）；⑥人工抽检 32 任务×3 条。
- **风险**：R-U-25（ affordance 错误沿「接地→先验→增广」传导；缓解=孪生验证+人工抽检+**KG 只提供先验不提供动作**）；similar_to 拉错类别（杯↔碗）；**跨 episode 记忆合法性未确认 ⇒ v4 只用 episode 内 KG，禁用跨 episode 累积**（开放问题 13）。

### IP-U-17 ★ 关节空间优先的混合执行层（新增，P1；并入 IP-U-06）

- **动机**：接口只收 arms14+grippers2+pivot7（F24）；腿/腰不收（F25）；演示中腿锁/腰微动/pivot 恒定（F26）；官方 range+力矩公开（F27）。
- **与现有方案差异**：一般提交把动作当黑盒 23 维向量回归。本方案：(a) **结构化分解**——pivot hold 为常量、腿锁、模型容量全给双臂；(b) **JointValidity 护栏**（限位 clamp、腕 Δq 降额、与前 chunk 接缝连续、jerk 有界）——与 IP-U-13 笛卡尔护栏正交（一个管「值不可以」，一个管「会撞到哪里」）；(c) **接触密集子目标的关节空间伺服兜底**（原 IP-U-06）：视觉残差（腕相机-SSM 接触槽位）经 damped least squares 转关节增量，仅路由给白名单接触子目标。
- **技术可行性**：高（纯标量运算；样条成熟）。joint/ee 是一次性 metadata 决策（F15）⇒ 先用孪生跟踪实验（E21）选型，不盲从默认。
- **所需资源**：g1_29dof.xml（F27）、32K 动作统计（E20）、cuRobo（可选）。
- **落地步骤**：①全 32 任务演示动作统计（腿/腰/pivot/夹爪方差分布，E20）确认「锁 15 维」；②实现 JointValidity（限位+腕降额+接缝 min-jerk 拼接）；③E21 选 joint/ee；④兜底伺服接接触槽位；⑤§6 动作统计自检（jerk/离群）。
- **风险**：R-U-24（pivot 黑箱⇒默认 hold）；腕降额过保守伤 ZipUp/FoldTowel 手内翻转（E13+E20 联合标定）；F26 是 1 episode/100 帧的外推风险（E20 全量复核）。

### IP-U-18 ★ 研究空白测绘与对标（新增，P0 方法项）

- **动机**：赛道拥挤（F32 每条候选创新都有 2026 高相关工作）+ 本赛题零公开基线（F22）⇒ 必须同时管理「文献撞车」与「基线缺位」两种风险。
- **与现有方案差异**：不产出算法，产出**一张「5 约束 × 论文」矩阵 + 一张「空白格 → IP 编号」映射 + 榜单基线回填机制**，每轮更新。
- **技术可行性**：高（arXiv API + 表格维护）。
- **所需资源**：arXiv API、榜单监控（runs 详情视频）、手册。
- **落地步骤**：①本轮的 12 篇矩阵（§2.6）；②每轮新增 3~5 篇并重算命中数；③空白格评审：命中 ≥3 条的论文其做法直接抄工程，≤2 条的才配称「本赛题特化增量」；④榜单上线后立即回填公开基线到 IP-U-08。
- **风险**：被文献撞车（缓解：矩阵+快速跟进/蒸馏，如 2609.24682 把世界模型蒸进单模型以保「单模型」合规）。

### 其余项 v4 修订摘要（承前，逐条列变化）

- **IP-U-01（P0）**：metadata 一次性决策新增 control_space（E21 后定）与 pivot hold；训练目标保留时长加权。
- **IP-U-02（P1）**：槽位类型加 `kg_entity`（实例↔KG 实体绑定）；human 槽位接 KG 的 human-disturbs 库。
- **IP-U-03（P0）**：语言增广两步走——KG similar_to 选替换词 + 孪生回放验证改写后动作仍可行，再入训练集。
- **IP-U-04（P1）**：干扰事件分类从「自造阈值」改为「KG human_note 语义库」（移动/拿走/撤销/翻找），误触发率预期下降。
- **IP-U-05（P1）/IP-U-08（P0）**：日志 schema 加 control_space、pivot 常量性、关节 jerk 分布。
- **IP-U-09（P1）**：资产源 = unitree_mujoco g1_29dof.xml + **unitree_sim_isaaclab_usds assets.zip（1.34GB）+ unitree_model**（F29）。
- **IP-U-12（P1）**：平滑正则的关节参数来自 F27 力矩表（腕降额直接进正则权重）。
- **IP-U-13（P1）**：白名单 = SSM 接触槽位 × KG affordance 双源；「有意接触」判定从纯实例级升到类别级+实例级。
- **IP-U-14（P0 门）**：L2 数据顺序改为「G1_WBT/G1_Dex3 域内 → droid_lerobot → MimicGen」；L1 前先做 E21 动作空间定型；门实验矩阵不变（E16）。
- **IP-U-15（P2）**：合规化首选路径 = 世界模型表征蒸馏进单模型（2609.24682 式），备选 = 冻结为纯可行性过滤。

## 4. 算法骨架（Policy_Step v4；★=本轮新增/改写）

```text
Algorithm: ★KG_Load_v4（reset() 时一次；IP-U-16）
Input: l_instr（episode 内不变，F14）, KG(static)
1.  prog ← KG.retrieve_program(l_instr)          # 子目标 DAG+顺序+分值+难度（F28）
2.  for slot in prog.expected_objects:
3.      slot.prior ← KG.affordance(slot.category)  # 抓取/操作先验模板（含颜色/材质维度）
4.  hold_pivot ← obs.pivot_first                  # ★ IP-U-17：演示中 pivot 恒定（F26）⇒ 常量保持
5.  return prog, priors, hold_pivot

Algorithm: SSM_Update_v4（异步 1~5Hz；IP-U-02/04/16）
Input: I_head_L/R, I_wrist_L/R, s_arm(7,7), lower(15), l_instr, SSM_{t-1}, prog
Output: SSM_t, ρ_t, p_t
1.  D ← Depth(I_head_L/R)
2.  M ← OpenVocabSeg(I_head_L/R, I_wrist, prog.objects)
3.  for slot k in SSM_{t-1}: p_k ← Track(M,D,s_arm); ε_k ← ||p_k − Pred(k)||
4.  unmatched ← M \ SSM_t                             # ★ 未见/新物体
5.  for o in unmatched: o.kg ← KG.match_attr(o)       # ★ 属性匹配→实体+先验（IP-U-16）
6.  human ← HumanSeg(I_head_L/R); ev ← KG.match_event(human Δ, p_t)   # human_note 语义库
7.  SSM_t ← AssignSlots(M, D, unmatched, human, kg=o.kg)
8.  p_t ← ProgressHead(l_instr, SSM_t, prog, hist)    # prog 提供结构，头只学切换检测
9.  ρ_t ← InterferenceRisk(SSM_t vs SSM_{t-1}, p_t, human, ev)
10. return SSM_t, ρ_t, p_t

Algorithm: Policy_Step_v4（每个 get_action；T_a 握手固定，F15）
Input: obs, SSM_t, ρ_t, p_t, prog, priors
Output: 形状 (T_a, ...) 的 chunk（joint：arms14+grips2+pivot7）
1.  s ← FK(lower[15], arms[7,7])                      # g1_29dof.xml（F27）
2.  tokens ← SlotTokens(SSM_t, p_t, prog)
3.  if ρ_t < ρ_lo:
4.      z ← VLA(obs.resized, tokens, l_instr, priors) # 唯一一次前向（IP-U-14）
5.      cand[1..n] ← VLA.decode(z, n)
6.  else:                                             # 内容级防御（T_a 不可变）
7.      cand[1] ← VLA(obs.resized, tokens, l_instr, priors, conservative=True)
8.      cand[2] ← SafeHold(s, p_t)
9.      n ← 2
10. for c in 1..n: feas[c] ← Twin_Rollout(cand[c], SSM_t, horizon ≤ T_plan)   # IP-U-15
11. c* ← argmax_c FeasFilter(feas[c]) · Value(feas[c], p_t)
12. chunk ← CollisionShield(cand[c*], W = contact_slots × KG.affordance)      # IP-U-13 笛卡尔
13. chunk ← ★JointValidity(chunk, s0, limits=F27, prev_tail)                  # ★ IP-U-17 关节层
14. chunk.pivot ← hold_pivot                                                   # ★ IP-U-17
15. LogStep(latency, T_a, ρ_t, shield_events, action_stats, control_space)     # IP-U-05/08
16. return chunk

Algorithm: ★JointValidity（μs 级，纯标量；IP-U-17）
Input: chunk(T_a × arms14+grips2+pivot7), s0, joint_ranges(F27), prev_tail
1.  for τ in 1..T_a:
2.      q ← s0.arms ⊕ chunk[τ]; q ← clamp(q, range±margin)      # 限位（F27 表）
3.      |Δq[ wrist_pitch/yaw ]| ≤ 0.05rad                       # ★ 弱电机 ±5N·m 降额（§2.5，E20 标定）
4.      |Δq[j]| ≤ v_max[j]/f_step                              # 分关节速度上界（孪生标定）
5.  chunk ← SmoothJoin(prev_tail, chunk)                       # ★ 接缝连续性（避免两次 get_action 间跳变）
6.  chunk ← MinJerkResample(chunk) if evaluator_steps_raw     # ★ 若评测端步进执行（开放问题 12）；否则原样透传
7.  return chunk

Algorithm: ★EnergyProfile_v4（提交前一次性决策；§2.2+§2.5）
1.  control_space ← joint（除非 E21 显示 ee 跟踪显著更稳）      # joint 免 IK 依赖
2.  T_a ← 4（默认）；pivot ← hold；model_size/量化 ← argmin 前向时延 s.t. p95 < 33ms − margin
3.  image_resize ← 240×320；obs_delta_indices 取模型最小集
```

## 5. 实验设计（E1~E18 承前有效；本轮新增 E19~E21）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E19 KG 增益消融 | IP-U-16 | {no KG / +prog / +affordance priors / +similar_to 增广} × 五轴泛化留出集 | 各轴成功率/步分；进度头 F1 | unseen 轴 +≥5%；F1 >0.85 |
| E20 关节统计+shield | IP-U-17 | 全 32 任务演示动作统计（腿/腰/pivot/夹爪方差分布）；shield 侵入率、jerk 改善、§6 统计 | 15 维锁定验证；侵入 <2%；jerk −≥30% | 腿/腰/pivot 方差确认「锁 15 维」 |
| E21 动作空间对照 | IP-U-14/17 | 孪生内 {joint 直出 / ee+孪生 IK / ee+真机 IK 仿真} 跟踪误差 | 位姿跟踪误差、IK 失败率、延迟 | joint 模式综合最优或打平 |

## 6. 风险表 v4（R-U-01~15、R-U-16~23 见第 2/3 轮，继续有效；新增 R-U-24~26）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-24 | **pivot 语义黑箱**：7 维下身通道的执行方式未公开；若真会触发步态移动，学习输出 pivot 位移有安全/DNF 风险 | 中高 | 默认 hold；whole-body reach 暂缓；手册头号核实项 |
| R-U-25 | **KG 错误传导**：affordance/相似匹配错误污染 unseen 接地与增广 | 中 | 孪生回放验证 + 人工抽检 32×3 + KG 只给先验不给动作 |
| R-U-26 | **统计外推**：F26 来自 1 episode 前 100 帧；「腿锁/腰微动」未在全量确认 | 中 | E20 全 32 任务复核后才锁 15 维 |
| R-U-27 | **文献撞车**：5 约束矩阵里 ≤2 命中的论文随时可能发布补齐版 | 中 | IP-U-18 每轮重算；优先走「蒸馏/合规化」而非硬拼新颖性 |

## 7. 开放问题（下轮验证钩子，按 ROI 排序）

1. **手册正文**（中/英两版均登录墙）：排名公式 α、单模型/通才界定、safety 与急停条款、pivot 执行语义、episode 最大步数。
2. **生产评测端如何执行 chunk**：步进 holding 还是自带插值？pivot 位移如何被机器人执行（步态/平衡）？
3. **reset() 调用时机与语义**：是否跨 episode 保留策略内部状态（跨 episode 记忆合法性）。
4. human 变体的确切执行方式（human_2/3 是否为空操作）与安全距离规则。
5. 评测指令措辞与训练指令一致性（原 H4）。
6. tasks_v2 404 的 4+ 个任务 slug（conveyor_sorting/arrange_plates/wipe_table/stackbowls/pouroutmedicine/syringewatertransfer 均 404）——KG 程序库完整性的缺口。
7. 官方 G1 URDF 的 Dex1 夹爪模型细节（unitree_model/G1/{23,29}dof 待查）；unitree_sim_isaaclab_usds assets.zip 的场景清单（1.34GB，待下载分析）。
8. 通用 VLA 基线在官方数据上的公开成绩（对标锚点；仍无）。
9. 榜单/runs 上线时间与视频获取方式（IP-U-03 依赖）。
10. Unitree UniFoLM 是否向参赛者开放。
11. control_space 的官方推荐（README 未表态）——E21 自决。
12. §6「动作统计规律性」对 min-jerk 平滑/腕降额的量化影响（平滑是否反而显得「规律」而加分/扣分，未公开）。
13. 32 任务演示是否真的全部「pivot 恒定」（F26 仅 1 个任务 1 个 episode）。
14. WBT 数据集（base_pose/waist 语义齐全）能否合法用于挑战赛训练（license=Apache-2.0 无限制，但与「挑战赛同源」的合规口径待确认）。
15. arXiv 论文的复现成本与许可（IP-U-18 撞车应对的备选库）。

## 8. 信息来源汇总（检索日期均为 2026-11-30；★=本轮新增）

- ★ 官网四页（首页/挑战赛/runs/榜单；含规模统计 32/32000/169h 与「即将发布」状态）：https://unibot.unitree.com/index.html · challenges.html · runs.html · leaderboard.html
- ★ tasks_v2/info.json ×10（任务结构、score_steps、difficulty、generalization 注解）：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json 等（webfetch 出口）
- ★ README.zh §3 动作目录（joint/ee、pivot(7)、chunk 语义）：https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md
- ★ 数据集 action/obs 全特征表：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/blob/main/meta/info.json
- ★ PlugCharger 前 100 帧动作统计（pivot/腿/腰/臂/夹爪）：https://datasets-server.huggingface.co/rows?dataset=unitreerobotics/G1_Dex1_PlugCharger&config=default&split=train&offset=0&length=100
- ★ 官方 g1_29dof.xml 关节 range+力矩表：https://github.com/unitreerobotics/unitree_mujoco/blob/main/unitree_robots/g1/g1_29dof.xml（BSD-3）
- ★ HF 组织数据集清单（G1_WBT_*/Dex3/Brainco/Z1/sim、unitree_sim_isaaclab_usds 1.34GB、unitree_model/G1/{23,29}dof）：https://huggingface.co/api/datasets?author=unitreerobotics
- ★ arXiv 12 篇（DiffGR00T 2611.32665；Test-Time Compute Humanoid 2610.14896；τ0-VLA 2608.16885；Think-like-WM 2609.24682；CBF-QP Repair 2611.01713；Episode-Calibrated Prefixes 2611.37403；KG-M3PO 2603.24083；Metric-VLA 2611.37830；COMPASS 2611.37941；Beyond Happy Path 2611.33925；Can Visual WMs See Force? 2611.34422；VLAs Cannot Be Verified 2606.30686）
- 承前：提交仓库 v2 后无新提交（GitHub commits API）；数据集合集仍 32（collection API）；手册登录墙（Feishu 中/英两版）；G1 官方参数页；openpi/droid_lerobot/cuRobo/MimicGen/Isaac-GR00T/RDT-1B 资产链

**本轮一句话押注**：押 **IP-U-16（OG-KG）× IP-U-17（关节空间执行层）**：前者把官方免费白送的 score_steps DAG 与 human/unseen 注解变成「未见物品接地 + 子目标程序 + 增广约束」三合一资产，直接补语言指令冻结造成的进度盲区；后者用官方 joint range/力矩表把动作 chunk 变成确定可执行的关节轨迹（pivot hold、腿锁定、腕降额）；两者由 IP-U-09 孪生（新增官方 USD 资产）与 IP-U-14 域内新数据（G1_WBT）共同验收。
<!-- ARTIFACT:END -->