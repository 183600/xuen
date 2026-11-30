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
# UniBot-V1 创新点研究 · 第 5 轮（灵感：大语言模型 / 结构优化 / 小样本学习）

> 轮次说明：状态文件上一轮为第 4 轮（灵感词：知识图谱/关节空间控制/研究空白，IP-U-01~18 有效 16 项）。本轮在其上「深化+修剪」：IP-U-14 重写为官方底座栈门、IP-U-16 双升级（LLM 编译器+原型库）、IP-U-15 预演引擎供给链更新、新增 IP-U-19（异步双速适配层）；无退役，有效 17 项。§2.1~2.6、E1~E21、R-U-01~27 承前有效，不再重述。

## 0. 本轮核查更新（新增 F33~F44，均检索于 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F33 | **榜单/runs 仍「Coming Soon」**（复查）；手册中/英两版仍 302 登录墙 | leaderboard.html / runs.html；feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh |
| F34 | 复查：unibot_submission 自 v2（2026-08-21）仍无新提交；32 个挑战数据集 lastModified 仍 2026-10-14；tasks_v2/wipe_table/info.json 仍 404（上轮 404 名单继续有效） | GitHub commits API / HF datasets API / webfetch |
| F35 | **新发现 DiverseManip 数据集族**（UnifoLM_G1_Dex1_DiverseManip collection，4 个，2026-03-18/26）：G1+Dex1、DualArm 版 **525 episodes / 413,538 帧 / 30fps**、动作=state16（双臂 14+夹爪 2，**与评测接口的臂+夹爪维完全同构**）、头戴双目 256²/128²、Apache-2.0；官方注明「可用于视频生成模型、世界模型」；场景=桌面整理、物体在臂展与视野内**随机摆放**——官方多样性预训练数据 | [HF dataset card](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DiverseManip_DualArm_256x256) |
| F36 | **UnifoLM 官方模型家族已上架 HF**：UnifoLM-WMA-0-Base（2025-09-09，**gated**）/WMA-0-Dual、UnifoLM-VLM-Base、**UnifoLM-VLA-Base**（2026-01-28，G1 常数 chunk=25/ACTION_DIM=16/PROPRIO=16，另 EE 版 23 维）、UnifoLM-VLA-Libero、**UnifoLM-ER-1/ER-Flow**（action expert，2026-09-11 发权重）、**UnifoLM-WLA-1.0-Base**（2026-09-28，Apache-2.0，非 gated） | [HF models API](https://huggingface.co/api/models?author=unitreerobotics) |
| F37 | **WMA-0 = 世界模型-动作框架**，双功能：(a) **Simulation Engine**——交互式仿真器生成合成数据；(b) **Policy Enhancement**——接动作头、预测未来交互以优化决策；训练+推理代码开源（repo 1173 星，2026-03-18 最后推送）；注意 license 矛盾：HF API 标 apache-2.0，模型卡 README 写 CC BY-NC-SA 4.0 | [unifolm-world-model-action](https://github.com/unitreerobotics/unifolm-world-model-action) |
| F38 | **UnifoLM-WLA-1.0 规格**：6B 参数下一代通用人形基础模型；约 **2500 小时**高质量真机数据；**单模型协调 64 任务**（桌面操作+全身操作）；支持两指夹爪+多种五指灵巧手；基于 **starVLA**（Lego 式 VLA 代码库，3995 星）+ Qwen-Image 致谢；Apache-2.0 | [unifolm-wla README](https://github.com/unitreerobotics/unifolm-wla) |
| F39 | **WLA-1.0 统一动作/状态规范**（docs/robot_action_state_processing_en.md）：动作 **54 维**（[0:7] 左 ee 相对位姿 6+夹爪 1；[7:13] 左灵巧手 6；[13:20] 右 ee+夹爪；[20:26] 右灵巧手；[26:29] 腰 3；[29:32] 躯干 3；[32:35] 底盘速度 3；**[35:42] 底盘位姿 6（相对）+高度 1**；[42:54] 双腿 6+6）；状态 60 维+有效性 mask（投影器输入 120 维）；默认 **chunk=30@30fps=1 秒**；相对位姿 z-score、其余 1/99 分位归一化；ee/底盘动作用 SE(3) 相对当前状态 | unifolm-wla docs |
| F40 | **官方微调范式**：`run_finetune_mmdit_frozen_vlm.sh`——**VLM 骨干冻结，只训 MMDiT action expert，默认配置单张 24GB GPU**；另有 LoRA 微调与从头训 expert 文档；微调示例数据直接用 **G1_Dex1_HangCup（挑战赛数据集）** 与 G1_WBT | [train_action_expert_en.md](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md) |
| F41 | **官方开源计划的 Datasets 区块明确列出：UniBot-V1 Challenge Dataset、UnifoLM-WBT-Dataset、UnifoLM-Dex1-Dataset**——官方把挑战数据集纳入自家底座的数据生态 | unifolm-wla README「Open-Source Plan」 |
| F42 | starVLA 框架=骨干+expert 解耦的乐高式 VLA 库；VLA-0 的 G1_CONSTANTS 确认其 G1 输出为双臂+夹爪 16 维（chunk 25）——**官方模型动作语义与挑战接口（arms14+grips2）同源** | [starVLA](https://github.com/starVLA/starVLA)；unifolm-vla constants.py |
| F43 | arXiv 2026-11 下旬新论文（id 已核实）：ELMO 2611.34741（动态分层 action chunking）、SAVE-WAM 2611.36361（异步 WAM 推测动作验证+环境反馈）、Imagination Needs the Right History 2611.37173（WAM vs VLA 长程双臂）、Ground Your Steps 2611.34148（流匹配采样调度=测试时算力）、LeanWAM 2611.31740（冻结视频模型蒸馏潜 WAM）、World Models as Native LAM 2611.30898、Mem-TTT 2611.35793（VLA 插件记忆+测试时训练）、Tiny Recursive Policy 2610.33288（持久潜状态+递归精炼）、Pose-Robust Few-Shot VLA 2611.24360（few-shot 微调对相机/基座位移脆弱）、Phoenix 2611.24938（场景结构表征→WAM 泛化）、Few-Shot Residual Adaptation of Latent World Models（2026-11-10）、SAVLA 2609.16641（对称感知 VLA）、GAVEL-GraphWM（2026-09-16，图世界模型+LLM 长程规划，同名论文已辨析） | arXiv API |
| F44 | GAVEL 同名辨析：2606.26923 是 caption error verification，非 Graph World Models for Task Planning——引用时以标题+日期为准 | arXiv API |

**上一轮结论存废**：F22→F33 复查仍成立；F24~F28 继续有效；F29/F30/F31 复查有效；F32 承前。**新失效项**：无。**重大语义更新**：开放问题 10（「UniFoLM 是否开放」）**已被回答：已开放**，且规模超预期（WLA-1.0/ER/WMA-0 全家）。**新增开放问题**：官方底座合规边界、pivot↔base_pose+height 映射执行语义、WMA-0-Base gated 申请通道、WLA 骨干实测时延、WLA 预训练对 32 任务的「已见程度」。

## 1. 三个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 大语言模型 | WLA-1.0=Qwen 系骨干+MMDiT expert（F38/F40）；指令冻结（F14）；info.json 双语符号知识（F28） | LLM 只能活在两个位面：官方底座（免费）与离线编译器（自建）；在线推理被延迟预算锁死 | IP-U-16 升级：LLM 离线编译器；IP-U-14：官方骨干 |
| 结构优化 | 54 维统一空间↔23 维接口（F39/F24）；chunk 30@30fps↔T_a 未知；6B 骨干前向 100~500ms | 结构优化=底座能力与接口/延迟约束之间的投影工程：维度、时间、算力三个投影 | **IP-U-19 新增**：异步双速适配层；IP-U-17 适配层升格 |
| 小样本学习 | unseen=颜色/材质替换（F28）；few-shot 微调位姿脆弱（2611.24360）；few-shot 残差适配 WAM（2026-11） | 「小样本」不在训练侧在物体侧：检索式参数迁移是唯一同时满足单模型+零延迟+合规的 few-shot | IP-U-16 属性原型库；IP-U-15 残差适配路径；Mem-TTT 式 TTT 列 P2 |

## 2. 定量推导（本轮的「物理」；§2.1~2.6 承前有效）

### 2.7 官方底座适配账（WLA-1.0 的 54 维 ↔ 挑战接口的 23 维）

```text
挑战接口 ee 模式  = L_ee(6) + R_ee(6) + grippers(2) + pivot(7)      （F24）
WLA-1.0 54 维     = [0:7] L_ee6+grip1 · [13:20] R_ee6+grip1         → 直接对齐（12+2 维）
                    [7:13]/[20:26] 灵巧手 6+6                       → Dex1 弃用（mask=0）
                    [26:32] 腰3+躯干3                               → 接口不收（F25）→ 弃用
                    [32:35] 底盘速度3                               → 接口不收 → 弃用
                    [35:42] 底盘位姿6(相对)+高度1 = 恰好 7 维         → pivot(7) 映射候选 ★
                    [42:54] 双腿12                                  → 接口不收 → 弃用
⇒ 54 维中恰有 21 维可直接落进 ee 模式接口；pivot(7) 的唯一 7 维尺寸切片 [35:42] 语义吻合：
   「下身/pivot 目标」↔「相对基座位姿+高度」。交叉验证三源：F26（演示 pivot 恒定，四元数
   (0,0.15,0,0.74) 即微俯仰站姿）× WBT 数据 base_pose 分布 × E23 孪生执行比对。
时间投影：WLA chunk H=30 @ 30fps = 1.0s；评测端 T_a（F15：T_a 形状强制）若 ≠30，
   需 MinJerkResample（IP-U-17 既有模块升格为必备）+ 接缝拼接。
算力投影：骨干 6B（fp16 ≈12GB）单次前向 100~500ms（消费级 GPU 估计）。
   情景 A（评测端秒级调用，WLA 默认 1s chunk 暗示官方生态如此）：骨干在线每步前向可行，
   预算利用率 <50%。
   情景 B（高频调用，如每 chunk 执行完立即取）：骨干必须低频化——异步双速（IP-U-19）。
```

### 2.8 异步双速的均摊时延账（IP-U-19 的核心公式）

```text
设骨干特征缓存命中率为 h（观测相似度高于阈值 θ 时复用上次骨干特征），expert 前向 T_e，
骨干前向 T_b，调用间隔 Δ：
  每步均摊时延 ≈ T_e + (1−h)·T_b
情景 B（Δ≈T_a/f_exec 高频）且 T_b=300ms、T_e=15ms、θ 调至 h=0.8：
  均摊 ≈ 15 + 0.2×300 = 75ms —— 仍高于 30Hz 单步预算 ⇒ 需 h≥0.95 或骨干降频至 1/10Hz
⇒ 结论：异步双速只对「秒级或亚秒级调用」情景有效；若实测 Δ<100ms，
   唯一出路是小 expert（ER-1 从头训或蒸馏，放弃 6B 骨干在线）——这正是 E22/E24 要测的。
决策规则（首日实测 Δ 分布后锁定）：Δ≥500ms → 骨干在线；100ms≤Δ<500ms → 异步双速；
Δ<100ms → expert-only。
```

### 2.9 研究空白矩阵 v2（新增 13 篇；承前 12 篇结论不变：无 ≥3 命中，C1∩C4 与 C3∩C4 两格仍空）

约束口径承前：**C1** 固定 T_a 开环 chunk；**C2** 无力/触觉；**C3** 桌面人形+pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。

| 论文 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| ELMO 2611.34741 | ✗ | ✗ | ✗ | ✗ | ◐ | 动态分层 chunk——但本赛题 T_a 固定，只能借其「层级表征」思想进 expert |
| SAVE-WAM 2611.36361 | ◐ | ✗ | ✗ | ✗ | ◐ | 异步推测验证——与 IP-U-19 异步双速同构，可作设计参照 |
| Imagination/Right History 2611.37173 | ✗ | ✗ | ◐ | ✗ | ✗ | WAM 优于 VLA 的前提是「正确的历史」——支持 SSM 历史窗设计（IP-U-02） |
| Ground Your Steps 2611.34148 | ✗ | ✗ | ✗ | ✗ | ◐ | 流匹配采样调度=免费测试时算力，适用于 ER-Flow 头 |
| LeanWAM 2611.31740 / WM as Native LAM 2611.30898 | ✗ | ✗ | ✗ | ✗ | ◐ | 冻结视频模型蒸馏 WAM——IP-U-15 低成本供给路径 |
| Mem-TTT 2611.35793 | ◐ | ✗ | ✗ | ✗ | ◐ | 测试时训练合规性存疑（开放问题 3），仅 P2 观察 |
| Tiny Recursive Policy 2610.33288 | ◐ | ✗ | ✗ | ✗ | ✓ | 持久潜状态+递归精炼的参数高效 BC——本批最接近 C1 的作品，但无 C3/C4 |
| Pose-Robust Few-Shot VLA 2611.24360 | ✗ | ✗ | ✗ | ✗ | ✓ | 警示：few-shot 微调对位姿微漂移脆弱——评测 reset 漂移正是该失效模式 |
| Phoenix 2611.24938 | ✗ | ✗ | ◐ | ✗ | ◐ | 场景结构表征提升 WAM 泛化——KG/结构先验的文献背书 |
| Few-Shot Residual Adaptation（2026-11-10） | ✗ | ✗ | ✗ | ✗ | ✓ | 世界模型小样本残差适配——WMA-0→32 任务的适配范式 |
| SAVLA 2609.16641 | ✗ | ✗ | ✗ | ✗ | ◐ | 双臂镜像对称进 VLA——数据增广+结构先验候选（并入 IP-U-03/14） |
| GAVEL-GraphWM（2026-09-16） | ✗ | ✗ | ✗ | ✗ | ◐ | 图世界模型+LLM 长程规划——仍是「在线智能」路线，佐证我们的离线路线差异 |
| SLoSa（2026-10-20）/ OntoPlan（2026-10-06） | ✗ | — | ✗ | ✗ | ✓ | 小模型/本体接地做任务规划——LLM 编译器的轻量替代参照 |

**矩阵结论 v2**：仍无新增 ≥3 命中；**C3∩C4、C1∩C4 依然为空**；新增一个本赛题特有的空白：**「官方开源底座 → 挑战赛接口」的适配工程没有任何论文或公开仓库覆盖**（赛道太新，官方 9 月底才放模型）——这格属于 IP-U-14/19，且是唯一「我们先做先得」的工程空白。

## 3. 创新点清单 v5（17 项有效；★=本轮新增/重写）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v5 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | 不变（metadata 决策沿用 §2.5/E21，叠加 §2.7 投影结论） |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 历史窗设计参照 2611.37173「正确的历史」 |
| IP-U-03 | 失败挖掘 + 语言改写数据引擎 | P0 | 增广库加 SAVLA 双臂镜像对称变换（2609.16641） |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | 不变（KG human_note 语义库承前） |
| IP-U-05 | 接口/延迟/信用分工程 | P1 | **升格**：首日实测 get_action 间隔分布 Δ → 锁定 §2.8 情景分支 |
| IP-U-07 | 子目标进度判别器 | P2 | 不变 |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | 不变 |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | 新增职责：E23 投影验证的执行平台 |
| IP-U-10 | sim-to-real 排序风险控制与提交策略 | P1 | 不变 |
| IP-U-12 | 暴露时间最小化 + 步效塑形 | P1 | 不变 |
| IP-U-13 | 意图感知碰撞护栏 | P1 | 不变 |
| IP-U-14 | **★ 官方 UnifoLM 底座栈利用**（原：产学研生态杠杆） | **P0（门）** | 重写：L2 首选=官方栈（见下） |
| IP-U-15 | 孪生内预演：可行性过滤 + 价值重排 | P2 | 供给链三级化：WMA-0 申请→自训小号→蒸馏/残差适配 |
| IP-U-16 | 跨任务操作知识图谱 OG-KG | P1 | 双升级：LLM 离线编译器 + 属性原型库（见下） |
| IP-U-17 | 关节空间优先的混合执行层 | P1 | MinJerkResample/接缝拼接升格为官方 chunk 适配必备件 |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | 矩阵 v2（§2.9）；新增「官方底座适配」空白格 |
| IP-U-19 | **★ 异步双速适配层** | **P1** | 新增（结构优化） |
| ~~IP-U-06~~（并入 17） / ~~IP-U-11~~（退役） | — | — | 承前 |

### IP-U-14 ★ 官方 UnifoLM 底座栈利用（重写，P0 门）

- **动机**：F36~F41——官方把 6B 通才底座（2500h 真机、64 任务）、action expert 权重、冻结骨干微调管线（单 24GB GPU）、世界模型框架全部开源，且把挑战数据集列进自家数据生态。自训底座的成本-收益被永久改变。
- **与现有方案差异**：第 3/4 轮的 L2 首选是「官方域内数据自训/共训小 VLA」；本版改为**直接站在官方栈上**：WLA-1.0-Base 冻结骨干 + MMDiT expert 微调（官方配方）为主臂，ER-1 从头训 expert 为轻量备臂，自训小 VLA（openpi/RDT 线）降为对赌备选。
- **技术可行性**：高（官方代码+24GB GPU 配方+挑战数据现成）；风险在迁移落差（R-U-29）与合规（R-U-28）。
- **所需资源**：WLA-1.0-Base 权重（非 gated，F36）、微调代码、32 挑战数据集（已有）、1~2 张 24GB+ GPU、E22 对照实验。
- **落地步骤**：①跑通官方微调示例（HangCup）验证环境；②E22 三臂对照（A=WLA 冻结骨干微调 / B=ER-1 从头训 / C=自训小 VLA，32 任务留出集）；③数据配比=挑战 32 数据为主+WBT/DiverseManip 共训（承前 F29 域内优先，现升级为「官方栈内配比」）；④54→23 适配（IP-U-19）+ §2.8 情景锁定；⑤合规核实（开放问题 16）通过后才进 L3。
- **风险**：R-U-28（官方模型合规边界未知）；R-U-29（迁移落差）；骨干实测时延未知（开放问题 19）。

### IP-U-19 ★ 异步双速适配层（新增，P1）

- **动机**：6B 骨干前向 100~500ms vs 未知调用节奏（§2.8 三情景）；官方范式冻结骨干 ⇒ 骨干必然是时延大头；chunk 30@30fps ↔ T_a 不匹配。
- **与现有方案差异**：文献里异步/推测验证（SAVE-WAM 2611.36361）针对 WAM 训练；我们把它落成**提交级工程**：骨干低频编码+特征缓存+expert 高频解码+chunk 跨调用续传+WLA 54 维→接口 23 维投影+min-jerk 重采样。这是 §2.9 唯一空白格（官方底座→挑战接口适配）。
- **技术可行性**：高（纯工程：缓存、投影、重采样、续传）；核心不确定是 Δ 分布（E24 实测）。
- **所需资源**：IP-U-09 孪生（时延/正确性验证）、WLA 推理代码、E24。
- **落地步骤**：①WLA_Adapter 实现（§4）；②孪生内投影正确性验证（E23）；③Δ 分布实测（IP-U-05 日志）→ 情景锁定；④缓存策略与 ρ_t 强制刷新联动；⑤与 IP-U-17 JointValidity 串联成完整执行链。
- **风险**：R-U-30（pivot 映射推测错误→E23）；R-U-31（缓存陈旧→ρ 强制刷新）；Δ<100ms 时该层失效（退到 expert-only）。

### IP-U-16 双升级（P1，承前结构不变）

- **升级 1（LLM 离线编译器）**：构建引擎从「手工拼 JSON+统计」升级为 LLM 批量编译：输入=32 份 info.json（F28）+任务卡，输出=①子目标程序（DAG+分值+中英别名）②物体属性卡（颜色/材质/尺寸/可抓性/容器性）③human_note→干扰事件规则库（移动/拿走/撤销/翻找的触发特征模板）④指令增广对（similar_to 边驱动的改写+孪生回放验证，承前 IP-U-03）。编译一次、reset() 装载、运行时零 LLM。人工抽检 32×3 承前。
- **升级 2（属性原型库）**：从 32K+DiverseManip 挖类别级操作原型：抓取宽度分布/接近方向直方图/夹爪开度/双手分担率；unseen 物体在线流程=VLM 属性抽取（开放词汇，WLA 骨干自带）→属性空间最近邻→迁移该类别原型参数→进 VLA token 与 IP-U-13 白名单。training-free、μs 级。
- **依赖更新**：构建期新增 LLM 调用（离线，无约束）；验证仍靠孪生回放（IP-U-10 纪律）+人工抽检。

### 其余项 v5 修订摘要

- **IP-U-15（P2）**：预演引擎三级供给——①官方 WMA-0-Base（gated，先申请，开放问题 18；license 矛盾需澄清 F37）②自训小号 WMA（官方训练代码，DiverseManip 官方注明适配世界模型，F35）③LeanWAM 式冻结视频蒸馏/少样本残差适配（F43）——三级并行评估，孪生（IP-U-09）仍是验收仪器。
- **IP-U-03（P0）**：增广库加 SAVLA 双臂镜像对称（仅对对称任务/对称物体启用，KG affordance 里标注 symmetry 字段）。
- **IP-U-05（P1）**：新增测量项 get_action 间隔 Δ 分布与 chunk 执行占空比（§2.8 的情景证据）。
- **IP-U-17（P1）**：E21 加第三臂「WLA 原生 ee 输出+孪生 IK」（官方底座原生 ee，joint 模式需经 IK 转换，对比成本改变）。

## 4. 算法骨架（Policy_Step v5；★=本轮新增/改写）

```text
Algorithm: ★KG_Load_v5（reset() 时一次；IP-U-16 编译产物装载）
Input: l_instr（episode 内不变）, CompiledKG(static)   # LLM 离线编译产物：程序/属性卡/规则库
1.  prog ← CompiledKG.programs[l_instr]                # DAG+分值+中英别名（编译期完成）
2.  rules ← CompiledKG.human_rules[l_instr]            # 干扰事件触发模板
3.  priors ← CompiledKG.prototype_lib                  # 类别级抓取原型（§3 IP-U-16 升级2）
4.  hold_pivot ← obs.pivot_first                       # 承前 F26
5.  return prog, rules, priors, hold_pivot

Algorithm: ★WLA_Adapter_v5（IP-U-19；双向投影）
Input: obs, feat_cache, Δ_hist
1.  s60 ← ProjectState_to_60(obs, mask)                # 60 维统一状态+有效性 mask（F39）
2.  if feat_cache.fresh(Δ, θ) and ρ_t < ρ_hi:
3.      f ← feat_cache                                  # 骨干特征复用（情景 B 节流）
4.  else: f ← WLA_Backbone(I_head_L/R, I_wrist, s60, l_instr); feat_cache ← f
5.  a54 ← Expert(f, prog_tokens, priors)                # ER-Flow/ER-1 头，chunk 30@30fps
6.  a_ee   ← a54[[0:7],[13:20]]                        # 双臂 ee+夹爪（12+2 维）
7.  a_piv  ← a54[35:42]                                # ★ 底盘位姿6+高度1 → pivot(7)（E23 验证）
8.  chunk  ← Resample(a_ee ⊕ a_piv, T_a)               # min-jerk 重采样+接缝（IP-U-17）
9.  return chunk, feat_cache

Algorithm: Policy_Step_v5（每个 get_action）
Input: obs, SSM_t, ρ_t, p_t, prog, rules, priors, feat_cache, Δ_hist
1.  Δ_hist.append(Δ_last)                              # IP-U-05：调用间隔实测
2.  SSM_t, ρ_t, p_t ← SSM_Update_v4(...)               # 承前（含 KG 绑定/事件匹配）
3.  if ρ_t < ρ_lo: n ← n_decode; else: 保守候选+SafeHold, n ← 2   # 承前内容级防御
4.  for c in 1..n: chunk_c ← WLA_Adapter_v5(decode(c), feat_cache, Δ_hist)   # ★ 投影+重采样
5.  cand ← {Twin_Rollout 可行性过滤 × Value 重排}      # IP-U-15（P2）
6.  c* ← argmax; chunk ← CollisionShield(chunk_{c*})   # IP-U-13 笛卡尔
7.  chunk ← JointValidity(chunk, s0, F27, prev_tail)   # IP-U-17（限位/腕降额/接缝）
8.  chunk.pivot ← hold_pivot unless pivot_mapped_valid # ★ 默认 hold，映射验证通过前不学 pivot
9.  LogStep(Δ_last, latency, cache_hit, shield_events, action_stats)   # IP-U-05/08
10. return chunk
```

## 5. 实验设计（E1~E21 承前；本轮新增 E22~E24）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E22 官方栈门对照 | IP-U-14 | 孪生内三臂：A=WLA-1.0-Base 冻结骨干+MMDiT 微调 / B=ER-1 从头训 / C=自训小 VLA（openpi 线）；32 任务留出集 | 各臂成功率/步分；A 的迁移落差（WBT→32）；GPU 时 | A 或 B 显著优于 C（+≥10% 相对）且 p95 达标 → L2=官方栈 |
| E23 投影正确性 | IP-U-19 | 孪生内执行 a54[35:42]→pivot 映射与 ee 切片：对比演示分布（KL）与 FK 轨迹误差；pivot 恒定复现（F26） | ee 跟踪误差、投影分布 KL、pivot 复现偏差 | ee 误差<演示方差 1/3；pivot 投影恒定复现 → 解锁 chunk.pivot 映射，否则维持 hold |
| E24 延迟双情景 | IP-U-05/19 | 实测骨干前向时延（fp16/int8）× 模拟 Δ∈{33ms,100ms,500ms,1s} → 缓存命中/均摊时延/成功率 | §2.8 公式参数标定 | 锁定情景分支；情景 B 下均摊 p95<预算 80% |

## 6. 风险表 v5（R-U-01~27 承前；新增 R-U-28~31）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-28 | **官方底座合规黑箱**：通才赛道对「使用官方预训练底座」的界定未知；官方模型可能同时是隐藏 baseline | 中高 | 手册头号核实项（开放问题 16）；E22 保留自训备臂 C；提交材料如实声明 |
| R-U-29 | **迁移落差**：WLA 分布（WBT/其他相机）→挑战 32 任务（640×480 四相机/pivot）可能显著掉点 | 中 | E22 量化；配比以 32 数据为主；DiverseManip 做中间域缓冲 |
| R-U-30 | **pivot 映射推测错误**：[35:42]→pivot 只是语义吻合，执行端可能走步态控制器 | 中 | E23 孪生验证前 chunk.pivot 恒 hold（F26 演示支持）；手册核实 |
| R-U-31 | **缓存陈旧**：异步双速下 human 干扰落在缓存间隔内则防御延迟 | 低中 | ρ_t>ρ_hi 强制刷新骨干特征；SSM 层 1~5Hz 独立于骨干节奏（承前） |

## 7. 开放问题（下轮验证钩子；承前 1~15 不变，新增 16~20 按 ROI 排序）

16. **官方底座合规边界**：通才赛道「单模型」是否允许 WLA-1.0-Base 作为底座；官方模型是否自带 baseline 参赛（手册+社区渠道）。
17. **pivot↔[35:42] 映射的执行语义**（E23）与 pivot 在生产评测端的真实执行方式（承前开放问题 2 合并）。
18. **WMA-0-Base gated 访问申请通道**；WMA-0 的 license 澄清（HF API 标 apache-2.0 vs 模型卡 README 写 CC BY-NC-SA 4.0，F37 矛盾）。
19. **WLA-1.0 骨干实测前向时延**（6B、不同量化、可用 GPU 清单）与评测端调用节奏 Δ（E24；承前开放问题 2 的子项）。
20. **WLA 预训练对 32 任务的「已见程度」**：官方开源计划列了挑战数据集（F41）——若 2500h 里已含 32 任务数据，微调只需小步（利好下限、削弱「自训叙事」）；若不含，迁移落差是主战场（E22 判别）。

## 8. 信息来源汇总（检索日期均为 2026-11-30；★=本轮新增）

- ★ 榜单/runs 复查（仍 Coming Soon）：https://unibot.unitree.com/leaderboard.html · runs.html
- ★ HF 模型家族：https://huggingface.co/api/models?author=unitreerobotics（WMA-0-Base/Dual、VLM-Base、VLA-Base、VLA-Libero、ER-1、ER-Flow、WLA-1.0-Base）
- ★ unifolm-wla 仓库+两份文档（54 维动作规范、冻结骨干微调、Open-Source Plan）：https://github.com/unitreerobotics/unifolm-wla（docs/robot_action_state_processing_en.md、docs/train_action_expert_en.md）
- ★ unifolm-world-model-action 仓库（WMA-0 双功能、1173 星）：https://github.com/unitreerobotics/unifolm-world-model-action
- ★ unifolm-vla 仓库（G1_CONSTANTS chunk25/dim16）：https://github.com/unitreerobotics/unifolm-vla（src/unifolm_vla/rlds_dataloader/constants.py）
- ★ DiverseManip 数据卡（525ep/413538 帧/16 维/世界模型用途）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DiverseManip_DualArm_256x256
- ★ starVLA（Lego 式 VLA 库）：https://github.com/starVLA/starVLA
- ★ arXiv 新增（id 已核）：2611.34741 ELMO · 2611.36361 SAVE-WAM · 2611.37173 Right History · 2611.34148 Ground Your Steps · 2611.31740 LeanWAM · 2611.30898 WM as Native LAM · 2611.35793 Mem-TTT · 2610.33288 TRP · 2611.24360 Pose-Robust Few-Shot VLA · 2611.24938 Phoenix · 2609.16641 SAVLA · 2611-11-10 Few-Shot Residual Adaptation（id 待补）· 2026-09-16 GAVEL-GraphWM（同名辨析 F44）· 2026-10-20 SLoSa · 2026-10-06 OntoPlan · 2026-09-29 EquivDP3（id 待补）
- 复查：unibot_submission commits API（v2 后无新提交）；HF datasets API（32 数据集 10-14 无更新；DiverseManip 2026-03）；tasks_v2/wipe_table 404；手册 302
- 承前：官网四页、tasks_v2 info.json ×10、README.zh §3、PlugCharger info.json/rows、g1_29dof.xml、HF collections、arXiv 12 篇（F32）

**本轮一句话押注**：押 **IP-U-14（官方 WLA-1.0 冻结骨干微调门）× IP-U-19（异步双速适配层）**——官方把 2500 小时通才底座白送出来，竞争从「谁的 VLA 强」变成「谁先把 6B 精确适配进 23 维接口与未知调用节奏」；E22 三臂对照给出门答案，E23/E24 给出适配答案，符号层（IP-U-16 编译器+原型库）在门通过后注入。
<!-- ARTIFACT:END -->