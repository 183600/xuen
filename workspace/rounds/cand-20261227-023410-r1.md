<!-- IDEA:START -->
# UniBot 世界挑战赛 · 第 1 轮（灵感词：边缘计算 / 上下文理解 / 末端位姿）

> 检索日期：2026-12-27。**赛道校正**：原文件是 GFA-FedDHAS 的惯性/磁场控制研究，与用户所指的 UniBot 挑战赛不匹配；检索确认用户指的是宇树科技 UniBot 世界挑战赛（Unitree G1 真机桌面操作）。本轮按最可能的 UniBot 展开，作为 UniBot 第 1 轮基线；只保留旧文件中可迁移的“风险登记、消融门槛、路线图”方法，不沿用其定义编号与结论。
>
> **本轮主张**：在 UniBot-V1 上，把“相对 SE(3) 末端位姿锚定的短动作块 + 边缘双频快慢执行 + 情节级上下文记忆”合并为 **PACE-VLA**（Pose-Anchored Context-aware Edge refiner）。先用关节空间提交、位姿做辅助锚定与一致性门；上下文/慢规划器异步刷新，快头在每个动作块边界闭环精修。

## 1. 检索发现：排行榜、数据与公开基础模型暴露了什么

### 1.1 排行榜（来源：[S1]）

| 排名 | 模型/用户 | 成功率 | 步骤分 |
|---:|---|---:|---:|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 |
| 4 | spirit / VLAGO | 25.9% | 34.4 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 |

- 检索确认目标为宇树 UniBot 世界挑战赛（Unitree G1 真机桌面操作）[S1][S2][S14]。排行榜最高成功率不到 30%，最高步骤分 39.0；步骤分约为成功率的 1.3–1.4 倍 [S1]，说明大家能拿到大量中间步骤分，却难以完成长程的最后几步。瓶颈是“稳定做完”，不是“不会动”。
- 前三名只用 1.8 个百分点（29.7→27.9）覆盖了三种非常不同的范式（动作推理 VLA、流匹配 VLA、世界动作模型）[S1]。继续只换基座模型的边际收益可能小于改善闭环执行、记忆和位姿精度。
- 任务级运行也印证长尾：同一类任务中，Organize Stationery 有 9.1%（DM）到 26.3%（spirit）的实例，Plug Charger 18.5%，Paper Cup Stacking 23.6%，而 Remove Pinned Note 可达 40.3% [S3]；瓶颈集中在精细插入、长程多步整理和接触过程。

### 1.2 数据与评分结构

- 官方页写 32 个任务、32,000 episodes、169 小时；HF 实际汇总约 33,276 episodes、18,282,246 帧（30 fps）、约 169.3 小时，四路相机（头双 stereo + 左右腕）640×480、AV1；状态/动作同时含 7 维双臂关节、夹爪、基座系末端位姿（xyz+rpy）以及 pivot 等字段 [S2][S4][S6]。
- 32 个任务按官方难度是 12 容易 / 12 中等 / 8 困难；任务 rubric 合计 **94 个可评分子步骤**，其中 7 个任务有 4–5 个步骤（如 Fold Towel 5 步、Organize Stationery 5 步、Toolbox Storage 4 步）[S4]。任务语言指令只是任务级的一小句，缺少“当前做到哪一步”的显式输入 [S4][S6]。
- 五类泛化来自赛事发布报道（二手交叉核对）与任务 `generalization` 字段：位置变化、干扰物、桌面背景、未见物品、人为干扰；字段中明确列出 unseen_object 与 human 扰动变体 [S4][S14]。
- **启示**：语言本身并不复杂，真正的“上下文”是执行历史（哪些物体已移动、哪一步已完成、动作是否停滞）；原始末端位姿已在 obs 里，真正的机会在动作参数化、跨块一致性和双手相对关系，而不是再造一个位姿传感器。

### 1.3 公开基础模型的具体短板

- **MolmoAct 2**：自述计划 10–30 步的一批动作并**整批执行**，中途不能根据障碍/意外重新推理；批次边界不做平滑，会抖动；且原生面向 SO-100 / YAM / Franka，人形需要额外微调。其 YAM 微调报告约 2,304 H100 GPU 小时（30 步 chunk，绝对关节动作），说明大模型全参微调成本很高 [S7]。
- **WALL-OSS-0.5**：4B、26 维相对动作（relative 3D + 6D rotation + gripper 等）、**32 步 chunk**、10 步 flow；作者明确把“**单帧图像输入**导致长程任务时间记忆不足”列为限制 [S8]。
- **DreamZero**：14B 世界动作模型，把 48 步@30Hz chunk 压到约 150 ms/块、7 Hz；但需要 2×GB200 级算力与重型系统优化，作者自己说 WAM 若要成为轻量边缘 System 1 还需要更小视频骨干 [S9]。
- **UnifoLM-WLA-1.0**：宇树开源 6B 通用人形基座，公开权重/微调代码与 UniBot-V1 数据，明确按 EE 位姿/关节/下肢三部分建模；公开前八榜单未见其名次、也未见其官方 UniBot 成功率，是强候选初始化但不能当成已验证强基线 [S1][S12]。
- **RTC** 能在推理延迟下通过跨 chunk 重叠/软掩码保持连续，但本接口的评测器执行完整个 `action_chunk_size` 后才再次调用策略，无法在块内重查询；因此不能把 RTC 的“块内异步重叠”当作现成解法 [S5][S10]。我们的边界是**块边界闭环**。

## 2. 把三个灵感词翻译成可检验的问题

### 2.1 边缘计算 → 不是“部署噱头”，而是“更短的闭环周期”

- 接口把策略放在参赛者机器上、通过 `PolicyService` 调 `get_action(obs)`；`action_chunk_size` 在 metadata 中静态声明 [S5]。若执行端按数据 30 fps 消费，T_a=8 时每约 0.27 s 才能看到一次新观测；T_a=32 则约 1.07 s 盲走（数据 fps 来自 [S6]；评测真实节拍待手册确认）。
- 6B/14B 模型每块都重算很贵，也无法保证边缘 GPU 的 p95 延迟。**假设 H-edge**：把块长压到 8 或 16 步，用“慢规划器异步低频 + 快精修器每次调用必算”的两级结构，在保留慢规划能力的同时，相较 30–32 步块把块边界反应间隔缩短约 2–4 倍（相对于 MolmoAct2/Wall-OSS 的公开设置 [S7][S8]）。核心指标是 p95 延迟、块边界修正收益与成功率，而不是“用了多少 TOPS”。
- 约束：块内无法再闭环；因此两级只能在上层规划/下层每块重规划之间分工，不能承诺块内纠错。快头必须能在慢规划未就绪时用缓存计划或 plan-dropout 独立工作。

### 2.2 上下文理解 → 情节记忆 + 进度停滞检测

- 任务持续多步，评分按 94 个 rubric 子步骤给部分分；只看单帧无法知道“这个物体已经搬过一次”或“这一步重复失败”。**假设 H-memory**：维护 4–8 个关键帧/特征的 episode memory，并在块边界预测一个自监督进度标量；进度在若干块内不上升或视觉/动作变化与计划脱节时，触发慢规划器重规划，而不是盲目继续当前计划。
- 数据卡没有逐帧里程碑标签，也未见逐条成功标签 [S6]，所以不假设能直接监督 94 步。先用**同轨迹内时间排序**训练进度（后帧应比前帧进度高），仅在确认成功演示后加首帧 0/末帧 1 锚点；条件于任务语言/初始帧，再多任务共享。若 8 个困难任务拿到少量人工/VLM 校验的阶段边界，再升级为分步阶段头；否则不把 94 步硬标签作为第一步前提。
- 关键帧仅在第 k 个 chunk 边界插入（夹爪开合变化、末端停顿后重新运动、视觉变化大时），避免把 30 Hz 全量历史塞进上下文。

### 2.3 末端位姿 → 作为锚与校验，而非额外输入

- 观测和动作本来就有末端位姿，单说“用末端位姿”不构成创新 [S5][S6]。**假设 H-pose**：把未来 K 步表示成相对**当前**观测末端的 SE(3) 块（两臂各自；相对同一个当前末端，避免逐步累积），用 6D 旋转避免 RPY/四元数不连续；同时用关节流作为主输出（单一人形平台、强生成式模型下关节控制更稳），用 FK 把关节块映射回 EE 位姿，和相对位姿辅助头做一致性门 [S13]。只有不一致超过验证集分位数阈值时才缩步/重规划，而不是无条件相信位姿头。
- 双手任务再加一层相对关系 \(C_i=(T_i^L)^{-1}T_i^R\)：当双手共同持物/对齐时，相对位姿应平稳；它是双手协调的额外约束，也用于识别单臂漂移。
- 对照 GEAR-VLA/WALL-OSS 已有相对末端动作，我们的差异不在“首次使用相对位姿”，而在**关节主输出 + 位姿辅助锚 + FK 校验门 + 双手相对约束**的组合，以及它与短块/记忆的耦合；同时把纯 `ee` 控制空间作为单独提交变量，不与同一策略混用（接口规定控制空间互斥 [S5]）。

## 3. PACE-VLA 核心方案（本轮优先押注）

```
obs(当前四路图+本体+Pose)
        │
        ├─ 快编码器(轻量, 每次块边界) ──┐
        │                               ├→ 快精修头 → 短关节 chunk(K=8) + 相对 EE 辅助块
关键帧记忆(4–8 帧) ── 进度/停滞检测 ───┤        │
        │                               │        └→ FK 位姿一致性门/clamp → 返回
        └─ 慢规划器(目标: 4–6B, 异步 0.5–1 Hz) ─→ 计划 token/粗子目标/阶段(缓存, 可降级)
                                                （快头有 plan-dropout 兜底）
```

- 主输出选择 **joint**：直接给 `action.left_arm/right_arm` 等目标，匹配数据中最直接的监督，减少评测端 IK 语义风险；末端位姿只做辅助和校验。`action.pivot` 在数据卡中有 7 维定义（vx,vy,angle_z,pivot_3..5,height）[S6]，但提交 README 未说明其控制语义，必须先从数据/参考实现确认后纳入输出监督，不能默认置零。
- 数据 mapping 风险：提交 key `cam_left_high/right_high` 与数据集 `head_stereo_left/right`、`cam_left_wrist/right_wrist` 与 `wrist_left/right` 的对应需要逐帧核对；RPY 旋转顺序也要与数据转换代码核对。
- 观测声明最小化：快头用当前腕图 + 状态（含 EE pose）；慢头用头 stereo + 腕图的小分辨率版本；`obs_delta_indices` 只声明用到的 key。初始只传当前帧，历史由服务端记忆保存；若实测证明跨帧显式堆叠更稳，再对个别 key A/B `[-8,0]`，避免默认传输全量历史。

## 4. 候选创新点清单与修剪

| 编号 | 创新点 | 与现有方案的差异 | 优先级 | 最大风险 |
|---|---|---|---|---|
| H1 | **相对 SE(3) 锚定 + FK 一致性门**（joint 主输出） | 不止改动作空间；以位姿为每块锚/验证器，支持双手相对关系 | P0 核心 | FK/旋转约定错误导致误杀；需做学习型 FK 兜底 |
| H2 | **边缘双频：异步慢规划 + 块边界快精修**（固定短块 K=8/16） | 受接口限制的块边界层级控制；不伪称 RTC 块内重叠；慢规划带缓存/降级 | P0 核心 | 真实调用频率/超时未知；同一 GPU 上并发拖慢 p95 |
| H3 | **关键帧情节记忆 + 自监督进度停滞门** | 将“上下文”落到可执行历史与重规划触发，而非更长语言 prompt；利用 94 步部分分结构但先不强依赖标签 | P1 高 | 进度标量跨任务泛化差；误触发重规划 |
| H4 | **双手相对位姿约束**（contact-aware） | 把左右臂相对变换作为辅助监督/一致性检查；针对挂杯、拉链、装包等双手任务 | P1 中 | 单手阶段权重不当会干扰；需要抓握/接触阶段判定 |
| H5 | **面向五类泛化的反事实增广** | 背景/干扰物/光照/遮挡增广与位姿/末端目标保持几何一致；位置变化由相对动作吸收 | P2 中 | 无相机内外参时不能做几何一致的平移；只做外观增广收益有限 |
| H6 | **失败检测→回滚/复位技能** | 参考 FLARE/CycleVLA 的失败恢复方向，但示教数据未见失败/复位标签，不能直接照搬 [S6][S11] | P3 暂缓 | 缺少失败数据，误回滚可能把成功变失败；恢复动作可能不直接增加步骤分且消耗评测时长 |

**本轮修剪规则**：H1/H2 是主实验；H3 先做轻量自监督版本；H4 作为 H1 的附加项而不是独立路线；H5 只做低成本增广；H6 在没有失败数据与合作规则前不投入。不要同时把 4 个模块都堆到一个不可消融的大系统里。

## 5. 为什么这比“换更大的 VLA”更值得先做

- 数据显示顶部不是输在语义识别，而是输在长程完成率（成功率 20.5–29.7，步骤分 28.1–39.0）[S1]。
- 公开顶级模型中：MolmoAct2 的“整批开环执行”问题已被作者点名 [S7]；WALL-OSS-0.5 的单帧时间记忆限制已被作者点名 [S8]；DreamZero 的 7 Hz 需要重型算力 [S9]。三者的共同空档正好是**短块 + 状态记忆 + 位姿稳定的边缘层**。
- 本方案不改变评测语义、不依赖块内反馈、不需要额外真机演示即可实现训练和离线消融；先提交合规的 joint 版本，再用官方评测/排行榜判断是否值得加更难模块。

## 6. 本轮最大风险

**本轮最大风险（一句话）**：若评测器的真实调用节拍/超时与我们的假设不符，或短块快头的 p95 延迟反而让评测端出现停顿、而长块大模型足够稳，则边缘双频层可能只增加工程复杂度而无成功率收益——必须先用参考实现测得真实时延预算，再决定 K 和是否保留异步慢头。

## 7. 下一步验证顺序

1. 读取完整提交 README/参考实现 [S5]，本地用 `example_env` 验证 joint/ee 两种 action 的形状、token、`pivot` 语义、观测 key mapping 与一次调用的实际频率；确认是否允许外部基座模型及评测次数限制。
2. 用 32 个任务的 `meta/info.json` [S6] 和 episode 回放做离线 FK/位姿一致性基线：比较 RPY→旋转矩阵的约定，训练轻量 FK 代理，确定 H1 阈值。
3. 先训练/适配一个 joint chunk 基线（候选：UnifoLM-WLA-1.0 动作头或 MolmoAct 2/WALL-OSS-0.5 的特征+新头 [S7][S8][S12]），在离线指标后尽快提交第一个合规版本；依据结果决定是否进入 H2/H3 全量实现。

## 8. 来源与检索日期

以下来源均在 **2026-12-27** 检索：

- **S1** UniBot 首页与排行榜：https://unibot.unitree.com/
- **S2** Challenges 任务集页：https://unibot.unitree.com/challenges.html
- **S3** Runs 运行记录：https://unibot.unitree.com/runs.html
- **S4** 32 个任务 JSON（例）：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json （全部 32 个已汇总到本地 `/tmp/unibot_tasks.json`）
- **S5** 提交模板 README：https://github.com/unitreerobotics/unibot_submission；示例：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py
- **S6** 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset；示例数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup；示例 meta：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/info.json
- **S7** MolmoAct 2：https://allenai.org/blog/molmoact2 ；https://arxiv.org/abs/2605.02881
- **S8** Wall-OSS-0.5：https://arxiv.org/html/2605.30877 ；https://huggingface.co/docs/lerobot/wall_oss_05
- **S9** DreamZero：https://dreamzero0.github.io/ ；https://arxiv.org/abs/2602.15922
- **S10** Real-Time Chunking：https://arxiv.org/abs/2506.07339
- **S11** 失败恢复：https://proceedings.mlr.press/v306/yan26r.html ；https://openaccess.thecvf.com/content/CVPR2026/papers/Zhao_FLARE_A_Failure-Aware_Framework_for_Autonomous_Correction_and_Recovery_in_CVPR_2026_paper.pdf ；https://arxiv.org/abs/2601.02295
- **S12** UnifoLM-WLA-1.0：https://github.com/unitreerobotics/unifolm-wla ；https://unigen-x.github.io/unifolm-wla.github.io/
- **S13** 相对动作与空间选择：https://arxiv.org/html/2606.08530v2 ；https://arxiv.org/abs/2602.23408
- **S14** 凤凰网赛事发布（五类泛化交叉核对）：https://tech.ifeng.com/c/8ueO0H1KMK7

> **当前最值得押注的一句话**：先做“关节空间主输出 + 相对 SE(3) 位姿锚定/FK 一致性门”的短块策略，并将快慢双频与情节记忆作为可逐项消融的二三级增强，而不是先追求更大的基座模型。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PACE-VLA 产物：面向 UniBot-V1 的位姿锚定、上下文感知边缘精修

> 对应想法区第 1 轮；所有外部资料检索日期：**2026-12-27**，编号见 §0。本文档覆盖提交约束、事实底稿、机制推导、可运行伪代码、实验与资源计划。它是待验证的研究产物，不把尚未取得的规则写成既定事实。

## 0. 来源与检索日期

| 编号 | 来源 | 检索日期 | 用途 |
|---|---|---|---|
| S1 | [UniBot 首页与排行榜](https://unibot.unitree.com/) | 2026-12-27 | 任务平台、排行榜前八、平均成功率/步骤分 |
| S2 | [Challenges 任务集页](https://unibot.unitree.com/challenges.html) | 2026-12-27 | 32 任务、官方 32000 episodes、169 小时 |
| S3 | [Runs 运行记录](https://unibot.unitree.com/runs.html) | 2026-12-27 | 任务级成功率/步骤分案例 |
| S4 | 任务 JSON，例：[HangCup info](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json)（已汇总 32 个任务至本地 `/tmp/unibot_tasks.json`） | 2026-12-27 | 难度、评分步骤、泛化说明、示例视频 |
| S5 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission) 与 [example_policy.py](https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py) | 2026-12-27 | 接口、观测/动作格式、token、服务方式 |
| S6 | [UniBot-V1 Challenge Dataset 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[HangCup 数据卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)、[meta/info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/info.json)、[Kinetic Blocks 数据统计](https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge) | 2026-12-27 | 四路相机/状态/动作、帧数、时长、约 811 GB |
| S7 | [MolmoAct 2 博客](https://allenai.org/blog/molmoact2)、[arXiv 论文](https://arxiv.org/abs/2605.02881) | 2026-12-27 | 批量 10–30 步不中途推理、人形需额外微调、YAM 微调算力 |
| S8 | [Wall-OSS-0.5 技术报告](https://arxiv.org/html/2605.30877)、[LeRobot 文档](https://huggingface.co/docs/lerobot/wall_oss_05) | 2026-12-27 | 4B、26D 相对动作、32 步 chunk、单帧限制 |
| S9 | [DreamZero 项目页](https://dreamzero0.github.io/)、[arXiv 论文](https://arxiv.org/abs/2602.15922) | 2026-12-27 | 14B、7Hz/150ms、48 步@30Hz、算力需求 |
| S10 | [RTC 论文](https://arxiv.org/abs/2506.07339) | 2026-12-27 | 推理延迟、跨 chunk 重叠与实时执行背景 |
| S11 | [VLA-FixBench](https://proceedings.mlr.press/v306/yan26r.html)、[FLARE](https://openaccess.thecvf.com/content/CVPR2026/papers/Zhao_FLARE_A_Failure-Aware_Framework_for_Autonomous_Correction_and_Recovery_in_CVPR_2026_paper.pdf)、[CycleVLA](https://arxiv.org/abs/2601.02295) | 2026-12-27 | 失败诊断/恢复方向与数据需求 |
| S12 | [UnifoLM-WLA-1.0 GitHub](https://github.com/unitreerobotics/unifolm-wla)、[项目页](https://unigen-x.github.io/unifolm-wla.github.io/) | 2026-12-27 | 6B、2,500 小时数据、三类动作、单卡微调宣称 |
| S13 | [GEAR-VLA](https://arxiv.org/html/2606.08530v2)、[动作空间设计研究](https://arxiv.org/abs/2602.23408) | 2026-12-27 | 相对末端动作、关节/任务空间与 delta/absolute 的权衡 |
| S14 | [凤凰网赛事发布报道](https://tech.ifeng.com/c/8ueO0H1KMK7) | 2026-12-27 | 五类泛化场景与计分项的二手交叉核对 |

## 1. 事实底稿

### 1.1 赛事规模与得分形态

- 官方任务页：32 个真实桌面任务、32,000 episodes、169 小时；HF 集合及第三方按 32 个 `meta/info.json` 汇总约 **33,276 episodes、18,282,246 帧@30fps、约 169.3 小时、约 811 GB** [S2][S6]。单 episode 平均约 18.3 秒；实际技能链可从数秒到数十秒。
- 32 任务官方难度：容易 12、中等 12、困难 8；32 个任务的评分步骤合计 **94 个**，7 个任务有 4–5 个步骤（FoldTowel 5、OrganizeStationery 5、ToolboxStorage 4 等）[S4]。评分步骤按 100 分分配，因此“步骤分”天然是密集的部分完成信号 [S4]。
- 前八名成功率 20.5–29.7%，步骤分 28.1–39.0；榜首 MolmoAct/DexHacker 为 29.7%/39.0 [S1]。步骤分约为成功率的 1.3–1.4 倍，说明部分完成远多于完整完成。
- 任务级可见 run 暴露偏差：Organize Stationery 9.1%（DM）与 26.3%（spirit）、Plug Charger 18.5%（DM）、Paper Cup Stacking 23.6%（WALLOSS）、Open Pill Bottle 28.1%（DreamZero）偏低；Remove Pinned Note 40.3%/55.0（WALLOSS）、Conveyor Food Sorting 32.3–35.4 较高 [S3]。这是不同模型的案例对比，不能当作同一模型的任务排名，但能定位“精细接触/长链完成”是主要缺口。

### 1.2 接口硬约束（必须逐条遵守）

参考 [S5] 的 README：

- 提交只有一个 Policy 类，暴露 `metadata`（property）、`get_action(obs)`、`reset()`；策略由 `PolicyService` 托管，评测器经网络作为 client 调用；`reset()` 在每个 episode 开始调用一次。
- `metadata` 字段：`control_space`（`"joint"` 或 `"ee"`，**互斥**）、`obs_delta_indices`（key 决定发送哪些 obs；值为相对当前步的帧偏移列表，≤0、严格递增）、`image_resize`（key → `[height, width]`，key 必须已出现在 `obs_delta_indices` 中）、`action_chunk_size`（整数 ≥1）、`token`（握手校验）。
- 观测 key（单帧形状）：`observation.images.cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`（`[480,640,3]` uint8）；`observation.state.left_arm` / `right_arm`（`[7]`）；`left_ee_pose_gripper_base` / `right_ee_pose_gripper_base`（`[6]`，xyz+roll/pitch/yaw）；`left_gripper` / `right_gripper`（`[1]`）；`lower_body`（`[15]`）；`observation.language`（标量 str，偏移必须 `[0]`）。
- 动作 key：共用 `action.left_gripper`、`action.right_gripper`（各 `[1]`）、`action.pivot`（`[7]`），以及 `joint` 模式的 `action.left_arm`、`action.right_arm`（各 `[7]`）或 `ee` 模式的 `action.left_ee_pose_gripper_base`、`action.right_ee_pose_gripper_base`（各 `[6]`）。每个动作数组的形状为 `(T_a, ·)`，`T_a = action_chunk_size`；`meta.token` 为标量字符串，不带时间轴。
- `obs_delta_indices` 只发送被声明的 key；应按需声明最小集合。`image_resize` 由评测端在发送前 `cv2.resize`（注意其参数是 `(width,height)`，返回形状 `[height,width,3]`）。
- 数据集卡把 `pivot` 定义为 7 维 `vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height` [S6]；但提交 README 没有说明这些量与评测端控制语义的对应，也没有给出具体调用墙钟约束、超时、实时倍率 [S5]。**这些必须在本地回放/手册中确认。**

**数据-提交映射待核对清单**

| 项目 | 数据/参考实现 | 提交侧 | 风险 |
|---|---|---|---|
| 头部左右相机 | `observation.images.head_stereo_left/right` | `cam_left_high/right_high` | 左右/高低命名是否同源需逐帧对齐 |
| 腕部相机 | `wrist_left/right` | `cam_left_wrist/right_wrist` | 左右腕绑定正确性 |
| 动作空间 | `action.left_arm/right_arm`, `left_gripper/right_gripper`, `lower_body`, `left_ee_pose_gripper_base/...`, `pivot` 等 | `joint` 输出需含双夹爪+pivot+双臂；`ee` 输出需含双夹爪+pivot+双 EE pose | `pivot` 在数据卡有 7 维定义 [S6]，但提交端控制语义未在 README 解释；不可擅自置零 |
| 旋转 | 状态/动作的 `roll,pitch,yaw` | 同名字段 | RPY 顺序/外旋内旋约定；使用前必须用样本重投影到 SE(3) 核对 |
| 频率/延迟 | 数据 30fps [S6] | README 未写实时约束 [S5] | 不能直接假设评测器在 30Hz 下按块调用 |

### 1.3 公开基础模型的瓶颈与可利用点

| 模型 | 已核实事实 | 对本方案的含义 |
|---|---|---|
| MolmoAct 2 | 10–30 步一批、整批执行，期间不能重新推理；批间不平滑；原生非人形，需要目标机器人数据微调；YAM 微调约 2,304 H100 GPU 小时（30 步@30Hz）[S7] | 纯模仿基座+整批动作的“中途不反应/批边界抖动”正是短块快精修要补的缺口；全参微调昂贵，优先冻结+适配 |
| Wall-OSS-0.5 | 4B；26D 相对动作（relative xyz + 6D rotation + gripper 等）；32 步 chunk；10 步 flow；单帧图输入被作者列为长程时间记忆短板的来源 [S8] | 相对末端动作是有效先验；单帧限制给“关键帧记忆+进度门”留下直接空间；静态 32 步块比 8 步块盲走更久 |
| DreamZero | 14B WAM；48 步@30Hz chunk；经系统/模型优化约 150ms/chunk、7Hz；依赖 2×GB200 级别硬件；作者指出若要作为轻量边缘 System 1 需要更小骨干 [S9] | 验证了“块延迟/算力”是真实部署约束，不应把 14B 作为唯一快路径；快头应轻量、异步解耦 |
| UnifoLM-WLA-1.0 | 6B；约 2,500 小时真机数据、64 任务；EE 位姿/EE 关节/下肢三类动作；Apache 2.0；公开微调代码/模型（部分步骤分批开放）；公开前八榜单未见其名次、也未见其官方 UniBot 成功率 [S1][S12] | 最适合作为“宇树硬件先验”的候选基座；其“官方基座但无榜单证据”是待验证风险，不是保证 |
| RTC | 通过延迟估计、重叠区间与软掩码保持跨 chunk 连续，能在 +100/+200ms 注入延迟下维持执行 [S10] | 思想可借鉴到**块边界**连续性/缓存，但本提交接口不允许在执行 chunk 中途重查询，不能直接宣称实现 RTC 的块内重叠 |

## 2. 方案：PACE-VLA

### 2.1 设计选择

1. **主提交用 `control_space="joint"`**。理由：单一固定人形平台；数据直接提供关节动作；动作空间研究显示大容量生成模型在 joint 空间可获得控制稳定性，而 task space 的优势主要在跨 embodiment 泛化 [S13]；同时关节输出避免把 IK 细节交给未知评测端。将 `ee` 作为单独对照提交（不能用同一 metadata 同时混用）。
2. **末端位姿不是额外传感器，而是几何锚和验算器**。训练时用相对未来 EE 位姿做辅助监督；推理时对预测关节 chunk 做 FK，检查几何一致性，异常才限幅/重规划。
3. **固定短 chunk（先 K=8，后续扫 K=4/8/16/32）**。接口的 `action_chunk_size` 是静态 metadata，不能在线改变；短块换来块边界的更高反应频率，代价是更多调用和更高时延压力。K 的选择必须靠实测的 p95 延迟-收益前沿决定。
4. **慢规划器异步、快精修头同步**。`get_action` 不阻塞等待慢模型；慢模型后台更新计划缓存，快头配 plan-dropout 兜底。**所有修正发生在块边界**，不承诺块内反馈。
5. **上下文=情节关键帧记忆+自监督进度**。不从大语言指令理解切入（指令本身短且固定），而从“已执行到哪、是否停滞”切入。

### 2.2 元数据与观测（初始建议，待本地验证）

```python
# 仅示意字段；action_chunk_size 将通过 K 扫描确定
METADATA = {
    "control_space": "joint",
    "obs_delta_indices": {
        "observation.language": [0],
        "observation.images.cam_left_high": [0],
        "observation.images.cam_right_high": [0],
        "observation.images.cam_left_wrist": [0],
        "observation.images.cam_right_wrist": [0],
        "observation.state.left_arm": [0],
        "observation.state.right_arm": [0],
        "observation.state.left_ee_pose_gripper_base": [0],
        "observation.state.right_ee_pose_gripper_base": [0],
        "observation.state.left_gripper": [0],
        "observation.state.right_gripper": [0],
        "observation.state.lower_body": [0],
    },
    "image_resize": {
        "observation.images.cam_left_high": [240, 320],
        "observation.images.cam_right_high": [240, 320],
        "observation.images.cam_left_wrist": [160, 160],
        "observation.images.cam_right_wrist": [160, 160],
    },
    "action_chunk_size": 8,
    "token": "<from env>",
}
```

上表只声明**当前帧**的 key；时间上下文由服务端每次 `get_action` 后写入内部记忆，避免每调用重复传输历史图像。若延迟/带宽测量显示跨帧传输比服务端记忆更稳，再将个别 key 扩展为 `[-8,0]` 做 A/B；这会增加流量与实现复杂度，不作为初始方案。

### 2.3 时序图（目标，不是已测事实）

```
时间 →   t0              t0+K/30s             t1             ...
执行端:  [ 执行 chunk 0 ][ 执行 chunk 1 ][ 执行 chunk 2 ]
策略端:  快头→chunk0     快头→chunk1       快头→chunk2
              \                \                \
              慢头异步(计划v0)  慢头异步(计划v1)   慢头异步(计划v2)
              (不阻塞快头；快头可在无计划/旧计划时运行)
```

- 若执行节拍按数据 30Hz 估计，K=8 时两次 `get_action` 之间约 0.27s；K=32 约 1.07s（S6 仅给数据 fps，实际评测节拍待 S5 手册确认）。
- 目标（待压测）：快头 `get_action` 端到端 p95 < 100ms（给网络/预处理留余量；若实际预算更紧则提高 K 或量化优化）；慢头后台单次目标 <1s，但允许跨多个 chunk 完成，绝不阻塞快头。若快头无法在 100ms 内完成，说明 H2 的核心前提不成立；提高 K 只减少调用频率/停顿次数而不降低单次延迟，必须改为更强/更小快模型、量化，或同步单模型并重新比较长块。
- 同一 GPU 并发风险：慢头占用显存/算力可能拉高快头 p95。缓解：慢头低优先级/独立线程、低分辨率、限制并发数 1；必要时分离 GPU；先测有无慢头并发两种情况的 p95。

### 2.4 机制 1：相对 SE(3) 位姿锚定与 FK 一致性门

对每条臂 \(e\in\{L,R\}\)，记当前观测的基座系末端位姿为 \(T_t^e\in SE(3)\)，未来第 \(i\) 个动作步的真实目标位姿为 \(T_{t+i}^e\)。使用相对于**同一个当前位姿**的未来相对变换：

\[
\Delta T_{t+i}^e = (T_t^e)^{-1} T_{t+i}^e,\qquad i=1,\dots,K.
\]

- 与逐帧 delta 相比，同一锚点 \(T_t^e\) 避免 chunk 内误差逐步累积；与绝对基座系动作相比，减少对工作台绝对坐标的依赖 [S13]。
- 姿态用 6D 旋转表示（连续、无 RPY 周期跳变）；训练时用数据中的未来 EE 动作（`action.left/right_ee_pose_gripper_base`）转换；推理时仅由辅助头预测相对旋转/平移。
- **主损失**：关节 chunk 的流匹配/回归损失 \(\mathcal{L}_{joint}\)（含双夹爪；pivot 语义确认后单独处理）。
- **位姿辅助损失**：

\[
\mathcal{L}_{pose} = \sum_{e,i} w_i
\left(
\|\Delta \hat p_i^e - \Delta p_i^e\|_1
+ \|\Delta \hat r_i^e - \Delta r_i^e\|_1
\right),
\]

其中 \(\Delta p\in\mathbb{R}^3\) 为相对平移，\(\Delta r\in\mathbb{R}^6\) 为相对旋转的 6D 编码，\(w_i\) 可随预测步长衰减。

- **FK 一致性残差**：令 \(\mathrm{FK}_e(\hat q_{t+i}^e)\) 为由预测关节目标经 G1 运动学（优先官方 URDF；若无法取得则用数据拟合的 FK 代理网络）得到的基座系末端位姿，定义

\[
r_{pose}^{e,i} = \left\| \log_{SE(3)}\!\left(
\left(T_t^e \Delta\hat T_{t+i}^e\right)^{-1}
\mathrm{FK}_e(\hat q_{t+i}^e)
\right)\right\|.
\]

训练时可把 \(\mathcal{L}_{cons}=\sum_{e,i} r_{pose}^{e,i}\) 以较小权重加入，迫使关节流与几何流自洽；**推理时**对每个 chunk 计算 \(r_{pose}^{e,i}\)，用验证集上“预测位姿与 FK 的残差分位数”校准阈值 \(\tau_{pose}\)（初始可用 95 分位，必须随闭环效果调整）。触发时不要直接丢弃整块，而是用安全降级：

```python
def pose_gate(q_chunk, rel_pose_chunk, q_now, fk, tau_pose, max_delta):
    # q_chunk: (K, 7) absolute joint targets for one arm
    # rel_pose_chunk: predicted relative SE(3) poses anchored at current EE
    residual = []
    for i in range(K):
        pose_pred = compose(fk(q_now), rel_pose_chunk[i])
        pose_fk = fk(q_chunk[i])
        residual.append(geodesic_error(pose_pred, pose_fk))
    if max(residual) > tau_pose:
        # 缩放关节位移而不是冻结：保持一定推进，避免完全停住
        alpha = tau_pose / max(residual)
        q_chunk = q_now[None, :] + alpha * (q_chunk - q_now[None, :])
    # 数据集统计的逐帧最大关节增量/加速度限制（标量示例，实际按关节校准）
    return rate_limit(q_chunk, q_now, max_delta)
```

**注意**：FK 代理/官方 URDF 的 `left/right arm` 零点、夹爪偏移与数据中的 `ee_pose_gripper_base` 必须一致；先离线验证 FK 误差（mm/deg）再启用该门，否则它会成为误杀源。若无法把 FK 校准到可接受误差，降级为只用 `L_pose` 正则而不做推理门。

### 2.5 机制 2：关键帧情节记忆 + 自监督进度

对第 \(k\) 次块边界，快编码器给出当前视觉/本体表示 \(z_k\)。维护最多 \(M=8\) 个关键帧的集合

\[
\mathcal{M}_k=\{(z_j,\tau_j,p_j,\text{event}_j)\}_{j\le k},\quad |\mathcal{M}_k|\le M,
\]

仅当发生以下事件时插入：夹爪开/合切换；EE 短暂停顿后重新运动；腕部画面变化超过阈值；慢头触发重规划。这样一集只保留少量有信息量的历史，避免 30Hz 全量 token 膨胀。

- **进度标量** \(p_k = g_\phi(z_k, \mathrm{Attn}(z_k,\mathcal{M}_k), \ell)\in[0,1]\)，以任务语言 \(\ell\) 为条件。
- **自监督标签**来自同一示教轨迹内的时间序：对同轨迹内 \(t_1<t_2\)，应 \(p_{t_2}>p_{t_1}\)。只有抽检/规则确认该轨迹确为成功演示时，才加首帧 0、末帧 1 锚点；数据卡没有逐条成功标签 [S6]，所以未确认前只保留排序对，避免把失败/中断轨迹的末帧硬当成功。采用 pairwise ranking：
\[
\mathcal{L}_{prog}
= \sum_{(t_1<t_2)\in\text{same ep}}
-\log \sigma(p_{t_2}-p_{t_1})
+ \lambda_0 (p_{first}-0)^2
+ \lambda_1 (p_{last}-1)^2.
\]
（锚点项只在确认该轨迹为成功演示时启用。）
不输入时间索引/帧号，只输入观测/状态/记忆，防止模型直接学“越晚越大”的时间泄漏。进度仅用于**相对趋势/触发重规划**，不作为任务成功判据。
- **停滞门**：若 \(p_k-p_{k-W}<\epsilon\) 或观测预测误差/视觉新颖性高，且慢头未在运行，则后台排入一次重规划请求；连续错判时提高冷却窗口，避免每次块边界都换计划。阈值用验证集/少量试跑校准，初始 \(W=3\) 块、\(\epsilon\) 为任务条件分布的低分位，仅作为待调参数，不写成定理。
- 可选升级：在 8 个困难任务上对 10–20 条轨迹人工+VLM 标注阶段边界，训练 rubric 阶段头替代标量；未完成标注前不把它作为主依赖。先抽检若干轨迹的末帧是否达到任务描述，确认数据是否全部为成功演示。

### 2.6 机制 3：慢规划器 / 快精修器与计划缓存

- **慢规划器** \(f_{slow}\)：4–6B 级 VLM/VLA（候选 MolmoAct2、Wall-OSS-0.5、UnifoLM-WLA-1.0 的公开权重/动作专家适配；先做小规模筛选，不在本轮假定某一个一定最强）。输入任务语言、压缩画面、记忆摘要；输出计划 token \(s\)、粗粒度阶段/子目标（可选）和粗动作参考。**后台异步**，不阻塞快头；同一时间最多一个后台任务。
- **快精修器** \(f_{fast}\)：轻量视觉-本体编码器 + 小动作头（目标 50–200M 参数），输入当前块观测、记忆摘要、最新可用计划 \(s_{j^*}\)，输出 K 步关节 chunk、夹爪开关、辅助相对位姿 chunk。训练时对 \(s\) 使用 **plan dropout**（一定概率替换为可学习空 token），使无慢计划时也能生成可用动作；初始 ep 第一块没有慢计划时直接走空 token 快头。
- **计划缓存**：每个计划带 `version` 和 `created_step`；后台完成后原子替换 `latest_plan`。若最新计划年龄超过 TTL（初值 4 个 chunk）或停滞门触发，则异步刷新；若慢头连续两次超时/异常，设置冷却并继续使用旧计划/空 token，**禁止让 `get_action` 等待后台锁**。
- **边界连续性**：接口会执行完整个 chunk，没有块内 overlap 观测；因此用首步速率限制、跨块缓慢混合计划（若新计划与旧计划余弦差异大，则下一块首步朝当前关节状态约束）来降低“切换计划造成抖动”。这与 RTC 的块内真实重叠不同，不能混淆 [S10]。

### 2.7 机制 4：双手相对位姿约束

对每一步 \(i\)，定义左右末端相对变换 \(C_i=(T_i^L)^{-1}T_i^R\)，用 FK 计算预测关节 chunk 对应的 \(\hat C_i\) 与预测 EE 头对应的 \(\tilde C_i\)。只在双手都处于闭合/共同操作阶段且两腕距离小于阈值时给较高权重（阈值按数据标定）：

\[
\mathcal{L}_{bi} = \sum_i v_i
\left(\|\Delta \hat C_i - \Delta C_i\|_1\right),
\quad v_i = \mathbb{1}[\text{双闭合/接近门}]\cdot w_{bi}.
\]

推理端把 \(|r_{pose}^L-r_{pose}^R|\) 与 \(C\) 残差作为告警信号：若残留显著增大，优先限制较大残差一侧的 chunk 位移并请求重规划，而不是同时修改双臂。对独立单手阶段自动降权/关闭，避免过度约束。无触觉/力传感，不能宣称接触力感知；该机制只是几何先验。

### 2.8 机制 5：面向五类泛化的增广（次要）

只在 P0/P1 验证后启用，且逐类 A/B：

- **背景差异**：用分割模型提取机械臂/物体前景，替换背景纹理/颜色/光照；不改几何目标。
- **干扰物**：在前景/背景合成额外静态物体；若相机内外参/深度可靠，尽量用单应/重投影保持遮挡顺序，否则仅做低风险贴图并加人工抽检。
- **未见物品**：用公开资产库/纹理库做物体外观替换，或仅靠基座先验+官方正式评测；没有几何-物理一致的生成能力时不贸然合成。
- **位置变化**：数据本身含随机位置；相对动作+相对位姿锚定提供归纳偏置；没有标定相机时不强行做“图像平移=目标平移”的伪标签。
- **人为干扰**：优先把已有鲁棒性/恢复触发（进度停滞、位姿一致性告警）用于评测，而不是合成假人手视频当作真实干预；规则允许时再用遮挡/短暂消失增广。

## 3. 候选创新点卡片（完整版）

### P1（H1，P0）相对末端位姿锚定 + FK 一致性门

- **动机**：步骤分远高于成功率、精细接触任务偏低；末端位姿已在观测/动作中；相对基准可降低绝对坐标/块内累积误差 [S4][S6][S13]。
- **与现有差异**：WALL-OSS-0.5 已用相对 EE 动作但以单帧、32 步块为主 [S8]；GEAR-VLA 也使用相对自当前 EE 的动作 [S13]。本点不主张“首次用相对位姿”，而是把相对位姿做**辅助锚 + FK 验算门**，主输出保持 joint，并扩展为双手相对约束；以消融证明其相对纯 joint 基线的增益。
- **技术可行性**：高。数据提供关节与 EE 位姿；有官方 URDF 就直接 FK，没有则以数据训练 FK 代理并验证精度。风险集中在坐标/旋转约定与 FK 零点。
- **所需资源**：1×24GB 级 GPU 可做离线验证/小头训练；数据 33k episodes（约 811GB，按需流式读取）；URDF/Unitree SDK；验证集上重投影/FK 误差报告。
- **落地步骤**：①核对 RPY→SE(3) 约定与相机/EE 变换；②训练 FK 代理或接入 URDF，验证 mm/deg 误差；③加 \(\mathcal{L}_{pose}\) 与 FK 代理；④在离线块上校准 \(\tau_{pose}\)；⑤官方/本地闭环做“纯 joint vs +pose”消融。
- **风险与降级**：若 FK 误差大或门误触发，只保留辅助损失、不用硬门；若 joint 主输出反倒不如 `ee` 主输出，按预先定义的对照提交 `ee` 版本。

### P2（H2，P0）边缘双频快慢执行

- **动机**：公开的相关基座模型使用大 chunk 或高算力：MolmoAct2 10–30 步、Wall-OSS-0.5 32 步、DreamZero 48 步@30Hz 且 7Hz 需 2×GB200 [S7][S8][S9]；短块可提高块边界反应频率但要求低时延。
- **与现有差异**：不是把模型量化后原样部署；是**请求路径上的两级解耦**：慢规划异步、快头每个 `get_action` 必算、计划缓存/空计划兜底；遵守接口整块执行约束，不宣称块内 RTC 重叠。
- **技术可行性**：中高。快头可用冻结特征 + 小 transformer/MLP/flow head；慢头可 LoRA/仅训练动作专家；需实测并发与 p95。
- **所需资源**：慢头候选权重 4B/6B；快头 50–200M；边缘/本地 24GB GPU（若慢头与快头共卡需压测，否则 2 卡）；缓存后的快头训练特征；av1 解码预处理。
- **落地步骤**：①测基线（单慢头 K=8/16/32）延迟；②冻结/缓存慢头特征训练快头；③实现单线程计划缓存+单后台 worker；④扫 K={4,8,16,32} 找延迟-收益帕累托点；⑤压测 p50/p95、并发、超时/异常恢复；⑥决定是否上线。
- **风险与降级**：评测时延/调用方式未知、GPU 争用、线程竞态。若 K=8 p95 不达标，降级 K=16/32 或同步单模型；若异步收益不显著，删掉复杂调度保留快头。

### P3（H3，P1）关键帧情节记忆 + 自监督进度停滞门

- **动机**：Wall-OSS-0.5 自述单帧输入制约长程时间记忆 [S8]；长任务和 94 个评分步骤需要知道已做什么；步骤分奖励中间进度 [S4]。
- **与现有差异**：不是简单把更多帧叠进 obs（增加流量和 token），而是事件触发关键帧记忆 + 自监督进度 ranking + 仅触发重规划的门控；也不需要先有逐帧人工里程碑标签。
- **技术可行性**：中高。数据为示教轨迹（是否全部成功需抽检），夹爪开关与 EE 轨迹可构造排序对和事件；进度头很小；主要不确定性是跨任务可比性与误触发。
- **所需资源**：轨迹回放与特征提取（1 GPU 可起步）；记忆模块与小门控网络；可选在 8 个困难任务上人工/VLM 验证阶段边界（少量标签，非全量 33k）。
- **落地步骤**：①按夹爪切换/EE 停顿生成事件，统计关键帧数量；②训练进度头（pairwise ranking+首尾锚）；③只把 `p` 当趋势，不直接当成功；④在长任务/停顿样本上调试；⑤与 P2 结合或单独消融；⑥若跨任务噪声大，改为每任务条件阈值或删去。
- **风险与降级**：进度头可能主要反映时间/视觉变化而非任务进展；误触发重规划会破坏稳定执行。设冷却窗口、只在慢头空闲时触发；不显著改善就删，不硬保留。

### P4（H4，P1）双手相对位姿约束

- **动机**：任务集明确包含双手协调 [S1][S2]；双手相对关系是额外的物理/几何先验，可用于检测单臂漂移。
- **与现有差异**：在每臂动作之外学习/检查左右 EE 的相对变换，并在共同持物阶段加权；不是让两只手各自独立预测。
- **技术可行性**：中高。只需已有双肩/双腕数据；无触觉，接触阶段只能由夹爪开合+距离启发式近似。
- **所需资源**：双倍 EE 与夹爪数据（已有）；少量训练开销；需先用数据统计确认共同闭合窗口的覆盖率。
- **落地步骤**：①统计双手同时闭合/接近的轨迹片段；②加相对变换辅助损失；③只在双手阶段启用的推理检查；④在 4–6 个双手任务上与 P1 比较；⑤无增益则作为 P1 的子项保留为纯损失。
- **风险与降级**：错误接触判定可能惩罚合理单手调整；无触觉时不能宣称“接触力控制”。若任务级收益不足，关闭推理门，仅保留低权重辅助损失。

### P5（H5，P2）面向五类泛化的反事实增广

- **动机**：赛事发布报道列出位置、干扰物、背景、未见物品、人为干扰五类泛化（二手交叉核对）[S14]；任务 JSON 的 `generalization` 明确列出 unseen/human 变体 [S4]。
- **与现有差异**：逐类设计、逐类评估；不把普通 random crop/color jitter 当作“泛化”；仅在几何可控时做空间增广，否则降级为外观增广。
- **技术可行性**：中。分割/深度/生成式资产需要额外模型与抽检；没有相机内外参时不能可靠做位置平移；外部预训练模型/数据使用受比赛规则与许可影响。
- **所需资源**：离线特征/图片存储（数据约 811GB）；SAM/Depth/图像编辑模型（推理）；GPU 预处理；规则核验。
- **落地步骤**：①先构造五类本地诊断子集（若不能构造，则只依赖官方评测）；②仅启用背景/干扰物两个最可控增广；③按轴分别 A/B；④负收益立即移除；⑤不在验证前堆叠全部增广。
- **风险与降级**：合成伪影/域漂移、无独立泛化验证集、规则不允许外部数据、算力成本。若无法证明单轴收益，全部降级为不影响主线的离线鲁棒性测试。

### P6（H6，P3，暂缓）失败检测→回滚/复位技能

- **动机**：VLA-FixBench/FLARE/CycleVLA 表明故障诊断、回滚、复位/重试可提升鲁棒性 [S11]。
- **与现有差异**：现有工作通常需要失败/扰动数据、在线 VLM 监控或复位技能库；本挑战提供的是 32 个任务的示教轨迹，数据卡未见失败/复位标签 [S6]（是否全为成功仍待抽检），因此不能直接照搬。
- **技术可行性**：低（在本数据条件下）。需要额外生成失败、人工采集复位技能或仿真器；在线 VLM 监控还会引入显著延迟、与具体分布强耦合 [S11]。
- **所需资源**：失败/恢复数据（当前无）、仿真或真机采集、额外推理算力、评测次数。
- **落地步骤**：本轮只做 P3 的“停滞→重规划”，**不做学习型回滚/复位**；若 P1–P3 成功且仍有余力，再获取少量失败/复位数据做可行性探索。
- **风险与降级**：错误回滚可能把成功轨迹变成失败；没有失败数据时强行学恢复大概率过拟合/误触发。默认不纳入主提交。

## 4. 实现伪代码

```python
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np


class EpisodeMemory:
    def __init__(self, cap=8):
        self.cap = cap
        self.items = []

    def clear(self):
        self.items.clear()

    def maybe_add(self, z, event):
        if event or len(self.items) < self.cap:
            self.items.append((z, event, time.monotonic()))
            if len(self.items) > self.cap:
                self.items.pop(0)

    def summary(self):
        return self.items[-self.cap:]


class PlanCache:
    def __init__(self, ttl_chunks=4):
        self.ttl = ttl_chunks
        self.plan = None
        self.version = -1
        self.created_chunk = -1
        self.lock = threading.Lock()

    def get(self, chunk):
        with self.lock:
            if self.plan is None:
                return None, self.version
            stale = (chunk - self.created_chunk) > self.ttl
            return self.plan, (self.version if not stale else None)

    def put(self, plan, version, chunk):
        with self.lock:
            if version >= self.version:
                self.plan = plan
                self.version = version
                self.created_chunk = chunk

    def clear(self):
        with self.lock:
            self.plan = None
            self.version = -1
            self.created_chunk = -1


class PACEVLA:
    def __init__(self, encoder, fast_head, slow_planner, fk, token):
        self.encoder = encoder
        self.fast_head = fast_head
        self.slow_planner = slow_planner
        self.fk = fk
        self.token = token
        self.memory = EpisodeMemory(cap=8)
        self.plans = PlanCache(ttl_chunks=4)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.worker_busy = False
        self.worker_lock = threading.Lock()
        self.chunk = 0
        self.generation = 0
        self.prev_p = None
        self.progress_hist = []

    @property
    def metadata(self):
        return {
            "control_space": "joint",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist": [0],
                "observation.state.left_arm": [0],
                "observation.state.right_arm": [0],
                "observation.state.left_ee_pose_gripper_base": [0],
                "observation.state.right_ee_pose_gripper_base": [0],
                "observation.state.left_gripper": [0],
                "observation.state.right_gripper": [0],
                "observation.state.lower_body": [0],
            },
            "image_resize": {
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
                "observation.images.cam_left_wrist": [160, 160],
                "observation.images.cam_right_wrist": [160, 160],
            },
            "action_chunk_size": 8,
            "token": self.token,
        }

    def reset(self):
        self.generation += 1
        self.chunk = 0
        self.memory.clear()
        self.plans.clear()
        self.progress_hist.clear()
        self.prev_p = None
        return {"ok": True}

    def _maybe_start_slow(self, snapshot, chunk, generation):
        with self.worker_lock:
            if self.worker_busy:
                return
            self.worker_busy = True

        def run():
            try:
                plan = self.slow_planner(snapshot)  # 只读快照，绝不阻塞 get_action
                if generation == self.generation:
                    self.plans.put(plan, generation, chunk)
            except Exception:
                pass  # 保持旧计划/空计划，保证主路径可用
            finally:
                with self.worker_lock:
                    self.worker_busy = False

        self.pool.submit(run)

    def get_action(self, obs):
        self.chunk += 1
        # 1) 快路径编码与事件记忆
        z = self.encoder(obs)  # 当前帧图像/本体特征
        event = detect_event(obs)  # 夹爪切换/停顿后重启/大视觉变化
        self.memory.maybe_add(z, event)
        mem = self.memory.summary()

        # 2) 自监督进度标量（只用于趋势/触发，不作成功判据）
        progress = self.fast_head.progress(z, mem, obs["observation.language"])
        self.progress_hist.append(progress)
        stagnant = len(self.progress_hist) >= 3 and (
            progress - self.progress_hist[-3] < 0.01  # 阈值待校准
        )

        # 3) 计划缓存：绝不等待后台慢头
        plan, age_ok = self.plans.get(self.chunk)
        need_plan = (plan is None) or (age_ok is None) or stagnant
        if need_plan and self.worker_busy is False:
            snapshot = make_slow_snapshot(obs, mem)
            self._maybe_start_slow(snapshot, self.chunk, self.generation)

        # 4) 快头在块边界输出短 chunk；无计划时用空计划兜底（训练时有 plan dropout）
        q_chunk, grippers, pivot, rel_pose = self.fast_head(
            z, mem, plan, obs
        )

        # 5) FK 位姿一致性门 + 关节速率限制；触发时不阻塞、不丢整个任务
        q_chunk = self.pose_gate_all_arms(
            q_chunk, rel_pose, obs, self.fk
        )
        q_chunk = rate_limit(q_chunk, obs)

        # 6) 严格按提交契约返回（所有动作 (K, dim)，meta.token 是标量 str）
        act = {
            "meta.token": self.token,
            "action.left_arm": q_chunk[:, 0, :].astype(np.float32),
            "action.right_arm": q_chunk[:, 1, :].astype(np.float32),
            "action.left_gripper": grippers[:, 0:1].astype(np.float32),
            "action.right_gripper": grippers[:, 1:2].astype(np.float32),
            "action.pivot": pivot.astype(np.float32),
        }
        return act
```

说明：`pose_gate_all_arms`、`rate_limit`、`detect_event`、`fast_head.progress` 均为待实现的接口级钩子；`action.pivot` 的 7 维数据定义见 S6，但评测控制语义与参考数值必须先从数据/RULES 确认，不能照抄示例中的全零。`reset()` 用 generation 拒绝旧 worker 的结果；正式实现还需在 episode 结束后安全回收/复用 worker。上述骨架故意把慢头放在独立 worker 中，任何慢头异常都回退到缓存/空计划。

## 5. 实验设计

| 编号 | 问题 / 组别 | 主要指标 | 判定 / 降级 |
|---|---|---|---|
| E1 | 接口合规与观测映射：本地 `example_env`、回放若干 episode；验证 token、shape、key mapping、`action.pivot`、RPY 约定 | 校验错误数=0；逐帧映射误差 | 任一项不通过不得提交；先修正再训练 |
| E2 | 基线：候选基座（UnifoLM-WLA-1.0 / MolmoAct2 / Wall-OSS-0.5 的小规模筛选）+ joint chunk，K=8 | 离线动作误差、官方成功率/步骤分（若评测次数允许） | 选出单一最强基座与合理 K，不并行堆所有基座 |
| E3 | P1：基线 + \(\mathcal{L}_{pose}\) + FK 辅助；随后 + 推理门 | FK 残差中位数/p95；成功率、步骤分 | 若离线残差改善但闭环无增益，保留辅助损失、不放硬门 |
| E4 | 块长前沿：K=4/8/16/32（离线动作 fit + 延迟；有机会时官方） | p50/p95 延迟、成功率、步骤分、关节平滑度 | 选延迟-收益帕累托点；预计过短 K 反而受推理延迟拖累 |
| E5 | P3：加关键帧记忆 + 进度停滞门（与 P2 分开消融） | 长任务步骤分；重规划次数；误触发/任务时长；成功/失败 | 若只增加调用但不提高步骤分/完成率，删减记忆或只做诊断 |
| E6 | P2：同步单模型基线 vs 异步慢头 + 快头缓存；测有/无慢头并发 | 端到端 p95/p99、deadline miss、成功率/步骤分 | p95 超预算则降级到更长 K/单模型；异步收益不显著则砍掉 |
| E7 | P4：仅双手任务加相对位姿约束/门 | 双手任务成功率/步骤分；单臂任务回归 | 单臂回归或双手收益不显著则关闭推理门 |
| E8 | P5：五类增广逐轴 A/B（至少背景/干扰物；其余视可控性） | 各自轴的官方/本地指标；训练稳定性 | 逐轴保留正收益，负收益立即移除；不在主线上堆无证据增广 |
| E9 | 诊断性失败分析：保存成功/失败片段（遵循规则），聚类失败阶段 | 失败阶段分布、停滞/位姿残差相关性 | 为下一轮提供依据；不把事后分析当因果证据 |

**统计与可复现**：固定训练/评测种子（若评测器支持）；同一配置用配对 episode 或重复运行；报告成功率时给 Wilson 区间、步骤分给 bootstrap CI；不同评测次数有限时明确“探索性结果”，不宣称显著。官方排行榜是唯一严格的真机泛化证据，离线只能验证拟合、几何一致性和时延 [S1]。

## 6. 资源与路线图

### 6.1 资源估算（粗略，待实际环境校准）

- **数据**：32 任务、约 33,276 episodes、18.3M 帧、四路 AV1、约 811GB [S6]。预处理先抽关键帧/分块缓存；不要把 18.3M 帧全部解码进内存。先在全 32 任务上做人/夹爪事件统计，再训练。
- **慢头**：优先使用公开权重加 LoRA/新动作专家而非全参微调；参考 MolmoAct2 bimanual YAM 微调约 2,304 H100 小时 [S7]，说明全参预算不可轻视。UnifoLM-WLA 宣称提供单卡 24GB 微调路径 [S12]，但仍需自行验证其 UniBot 表现（无榜单名次）。
- **快头**：50–200M 级别、冻结视觉特征缓存训练，预计 1–2 张 24GB GPU 数天可完成原型；若需频繁在线编码四路图，再决定是否蒸馏小视觉编码器。
- **推理/边缘**：1×24GB GPU 或 2×24GB（快/慢分离）；目标是 K=8 时快路径 p95 <100ms（待测，不是承诺）；慢路径后台目标 <1s 且可跨越多个 chunk 完成。若目标硬件更弱，必须提高 K 或量化/降参。
- **人工/评测**：网络带宽下四路 240×320/160×160 图像每块传输；官方提交次数/token/评测排队规则需从手册确认（目前尚未读到手册正文）。

### 6.2 路线图与阶段门

| 阶段 | 时间（建议） | 工作 | 通过门（建议） | 失败时降级 |
|---|---|---|---|---|
| P0 合规与基线 | 1–2 周 | 读全 README/手册；本地回放 E1；确认 action.pivot、相机映射、RPY；训练/适配 joint 基线；测延迟 | 接口 0 错误；有一个可复现 baseline 指标 | 先解决契约问题，不进入花哨模块 |
| P1 位姿锚定 | 2–4 周 | FK 代理/URDF 校准；P1 训练；E3/E4；首轮官方或本地闭环 | 位姿残差可解释且闭环不劣于基线；有正收益迹象 | 去掉硬门，保留辅助损失或换 ee 对照 |
| P2 边缘双频 | 4–8 周 | 快头+计划缓存+异步慢头；E6；延迟压测 | K 选择满足时延边界；整体成功率/步骤分不下降且长任务有增益 | 回退同步单模型/较长 K |
| P3 记忆与取舍 | 8–12 周 | P3 关键帧进度门；P4 双手约束；P5 单轴增广；E5/E7/E8 | 至少一个增强在长任务/困难任务上稳定正收益 | 砍掉不达标模块，保留 P1/P0 |
| 暂缓 | 本轮不做 | P6 学习型回滚/复位 | 先有失败/复位数据与额外评测预算 | 只保留停滞触发重规划 |

## 7. 风险登记与触发器

| 编号 | 风险 | 严重度 | 触发信号 | 缓解/降级 |
|---|---|---|---|---|
| R1 | 接口/数据映射错误：`pivot` 语义、RPY 约定、相机左右/高低、token | 高 | E1 校验失败；回放 EE 位置/视频错位 | 先做逐帧对齐和本地 `example_env`；未确认前不提交；准备 `ee` 对照 |
| R2 | 评测调用频率/超时/实时约束与假设不符 | 高 | 正式/本地 p95 超过块时长；请求被拒/超时 | 查手册、实测；提高 K、同步化、量化；记录降级配置 |
| R3 | 异步慢头并发导致快头 p95 抖动或竞态 | 高 | 有慢头 p95 明显高于无慢头；chunk 重复/陈旧计划 | 单 worker+版本号+锁外推理；优先级/隔离 GPU；TTL 和超时；默认缓存兜底 |
| R4 | FK/旋转/零点误差导致位姿门误杀 | 中高 | 离线 FK 残差异常；门触发率过高且动作停滞 | 先验证 FK；校准阈值；改用辅助损失；门仅缩步不冻结；记录触发率 |
| R5 | 进度头学成时间/外观捷径，跨任务失灵 | 中 | 失败片段进度仍单调涨；重规划误触发多 | 不输入时间/帧号；任务条件化；只用趋势；人工抽检；无收益删掉 |
| R6 | 规则/许可/数据合规：允许的外部基座、外部数据、token 与提交次数 | 中高 | 手册条款与计划冲突；没有 token/评测预算 | 先读手册并邮件确认；只用明确允许资源；保留纯 UniBot 数据/公开权重最小方案 |
| R7 | 相对位姿对当前状态过度敏感/块间漂移 | 中 | 接触任务位置误差/反馈振荡；相对块残差随块增大 | 验证相对锚与绝对/关节混合；限制每块位移；块边界重新锚；检查数据速度分布 |
| R8 | 增广/世界模型生成伪影导致域漂移 | 中 | 增广轴上验证反而下降；合成物体物理不合理 | 逐轴 A/B，负收益移除；无几何标定时只做外观增广；优先官方评测 |
| R9 | 缺少失败/接触力数据，恢复能力被高估 | 中高 | 失败后反复停滞/错误回滚；无失败数据验证 | 本轮只做重规划与保守限幅；不宣称接触力控制；P6 暂缓 |

## 8. 迭代钩子（下一轮需要回填的结论）

1. 实测 `action.pivot`、RPY、相机映射和评测调用节拍，并写清来源/实测日志。
2. 用 E1/E2 决定：是否继续 K=8、joint 是否优于 ee、哪个公开基座值得适配。
3. 用 E3/E4 的结果决定 P1 的保留形式（辅助损失/硬门/放弃）与 K。
4. 用 E6 的 p95 与 success/step 曲线决定 P2 是否留下；只有 P2 快路径能稳定压进预算才保留异步慢头。
5. 用 E5/E7/E8 逐项淘汰；把经验证的模块并入下一版，未验证的保持待办，不把设想写成结论。

> **当前一句话押注**：先把“joint 主输出 + 相对 SE(3) 末端位姿辅助锚定/FK 一致性门 + 短块”做到可提交、可消融；上下文关键帧记忆与边缘双频是第二、第三层增强，失败回滚本轮不做。
<!-- ARTIFACT:END -->
