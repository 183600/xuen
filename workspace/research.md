# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（灵感词：多任务学习 / 联邦学习 / 机械臂）

**本轮定位与修剪**：前几轮留下的 SIM-INTERACT-PVS-EJD-RS 是通用机器人管线（拓扑导航、伦理知识图谱、谐波选择等），与 UniBot 的 32 项桌面任务/远程 API 赛制错位。本轮不推倒重来，而做“迁移式修剪”：保留其中可复用的 4 个原则——(1) 世界模型/动作分块，(2) 硬安全/可行性门控，(3) OOD 检测与保守降级，(4) 真机接口与超时兜底；删除拓扑导航、伦理知识图谱、谐波选择、语音解释等与赛题无关的层；把创新清单重锚定到 UniBot 的真实瓶颈上。检索确认用户所指为「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com），不是其他同名 UniBot 项目。

## 一、信息核实（检索日期：2026-12-21）

- **赛事与任务**：Unitree G1 + Dex1 夹爪，32 项真实桌面操作任务（抓取/放置/双手协调），5 类泛化场景（位置变化、干扰物、桌面背景、未见物品、人为干扰），要求单一模型完成全部 32 项任务，按平均成功率与步骤分排名；选手在本地部署策略，官方评测端通过远程 API 接入。来源：[官方首页](https://unibot.unitree.com/)、[Challenges](https://unibot.unitree.com/challenges.html)、[官方规则（中文）](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)、[官方规则（英文）](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)、[提交模板 GitHub](https://github.com/unitreerobotics/unibot_submission)。注：Feishu 规则正文为 JS 渲染，未能直接抓取全文；赛制细节由官方页面、提交模板与参赛者复盘交叉核对。
- **数据**：32 个 HuggingFace 数据集（`unitreerobotics/G1_Dex1_*`），LeRobot v3.0，约 33,276 episodes / 169 小时 / 811 GB；4 路相机 640×480@30fps（左右高位 + 左右腕部），含双臂关节、EE 位姿、夹爪开度、lower_body 与动作流；Apache 2.0。官方页面写 32,000 episodes / 169h；第三方从各 repo `meta/info.json` 汇总为 33,276 episodes / 18,282,246 frames。来源：[HF 数据集集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[HF 集合（unibot-v1-challenge）](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge)、[Kinetic Blocks 汇总](https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge)、[HangCup 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)。
- **接口**：`metadata` 五字段：`control_space`（`joint` 或 `ee`，互斥）、`obs_delta_indices`（选观测 + 时序叠帧）、`image_resize`、`action_chunk_size`、`token`。观测：4 相机、左右臂各 7 维、左右 EE 6 维（xyz+rpy）、左右夹爪 1 维、lower_body 15 维、language 字符串。动作：共享 `left_gripper/right_gripper/pivot`，joint 模式加左右臂 7+7，ee 模式加左右 EE 6+6；动作带前置时间轴 `T_a`。评测端以 N 台机器人随机顺序运行，提交端需暴露从 8765 起的 N 个连续端口，逐端口状态隔离；每步响应延迟与动作统计规律会被记录并可能随成绩公布。来源：[提交模板 README](https://github.com/unitreerobotics/unibot_submission)、[参考策略](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py)。
- **榜单与天花板**：官方 leaderboard/runs 页面截至检索日显示“即将发布 / Coming Soon”；公开可查的最高自报成绩是 TabTabTab 的 **31.6% 平均成功率 / 52.1 步骤分**（2026-10-23 评测，8 台 G1 并行，2026-12-18 博客）。这与“榜首成功率不到 30%”的直觉一致（若指更早快照或不同口径）；说明当前天花板确实在 30% 左右，且提升空间巨大。来源：[官方排行榜](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)、[TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge)。
- **头部做法（TabTabTab 复盘）**：主力为 **FLUX 3 Action**（7B world-action model，WAM）；**Qwen3.5-9B + LoRA** 作为 orchestrator，约每 0.5 秒（16 个控制步）根据相机选下一个子任务 prompt；FLUX 一次规划 32 步（约 1 秒），但对评测端只声明 16 步并缓存，保证每 0.5 秒能重看；子任务 prompt 在 32 任务下明显优于整任务 prompt（10 任务时差别不大；32 任务时整任务策略从未完成 ColorArrangement，子任务策略完成 1/3；FLUX 3k 步时进度 0.50 vs 0.08）；只用真机数据，仿真 replay 数据未迁移到真机；初期 UniFoLM-VLA、GR00T-N1.7、Pi0.5 在仿真 0% 主要是配置/对齐 bug；orchestrator 选对子任务准确率 93.7%，但“判断子任务何时完成”从 17% 修到 90%；夹爪卡死靠实时监控发现。来源：[TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge)。
- **模型生态**：UnifoLM-VLA-0（Qwen2.5-VL-7B + flow-matching action head，约 340h 真机数据，动作分块 + 前向/逆向动力学约束，单策略覆盖 12 类 G1 任务）；UnifoLM-WMA-0（世界模型 + 动作头，仿真/决策双模式，三阶段训练）；FLUX 3 Action（7B diffusion transformer，冻结 video VAE + 冻结 Qwen3-VL-4B，视频 token 与动作 token 联合去噪，32 步约 2 秒，支持 LoRA 微调）。来源：[UnifoLM-VLA 项目页](https://unigen-x.github.io/unifolm-vla.github.io)、[unifolm-vla GitHub](https://github.com/unitreerobotics/unifolm-vla)、[UnifoLM-WMA-0 GitHub](https://github.com/unitreerobotics/unifolm-world-model-action)、[FLUX 3 Action HF Blog](https://huggingface.co/blog/black-forest-labs/flux-3-action)、[BFL 模型页](https://bfl.ai/models/flux-3-action)。

## 二、瓶颈诊断：30% 天花板卡在哪里

1. **长时程子任务切换与完成判断**：32 项任务共享大量“接近-抓取-抬起-移动-放置-插入-旋转-倾倒-折叠-拉链”技能；整任务 prompt 随任务数增加而退化；外部 orchestrator 的“完成检测”是硬瓶颈（17%→90% 的修复说明仍有很大提升空间）。→ 多任务学习应学到共享技能表示 + 进度/终止头，而不是只靠外部 LLM 看画面。
2. **机械臂层面的可行性、接触与故障**：G1 双 7-DOF + Dex1；接口只给位置目标与夹爪开度，不给力矩；细操作（Unlock、PlugInEthernet、PlugCharger、SyringeWaterTransfer、FoldTowel、ArrangeTestTubes）对位姿精度、接触、双手协调要求高；夹爪卡死、相机 FOV 不一致、IK/碰撞/关节限位都可能直接毁掉 episode。→ 需要臂-centric 的运动学一致性、运行时安全/可行性护盾、夹爪故障检测与双手协调。
3. **远程 API 的延迟、分块与并发**：8 台机器人并行、N 个端口、逐端口隔离；每次 `get_action` 的延迟和动作规律性会被记录；7B WAM 的推理延迟与 30Hz 控制/180 秒时限矛盾；固定 `action_chunk_size` 与“及时重规划”矛盾。→ 需要 horizon decoupling、plan cache、异步 chunk 修复、并发批处理与观测预算优化。
4. **泛化与数据不均衡**：每任务仅 2–11 小时；未见物品、干扰物、背景变化、人为干扰；真机数据有限；仿真数据未迁移；长尾任务（如细操作）样本少。→ 技能均衡采样、难例挖掘、针对性增强、对象中心表示、干扰检测与恢复。
5. **联邦学习的现实定位**：数据已集中开源、单队参赛，经典跨机构 FL 不是刚需；可迁移的只有“任务/数据源作为 client 的适配器聚合 + 蒸馏成单模型”和“跨机器人低维校准统计聚合”。→ 降级为 P2 训练策略，不作为主创新，避免为了灵感词而过度设计。

## 三、创新点清单（概览）

- **IP-1 SkillRouter（多任务学习，P0）**：技能级层级多任务学习 + 进度/终止/下一技能/恢复头；把 32 任务压到共享技能词表；用内部技能 prompt 替代或增强外部 LLM orchestrator。**核心押注**。
- **IP-2 ArmShield（机械臂，P0）**：运动学一致的 joint/EE 双动作头 + 运行时 QP/CBF 安全与可行性护盾 + 夹爪卡死检测 + 双臂碰撞检查。
- **IP-3 ServeCache（接口工程，P0）**：`H_plan` 与 `T_a` 解耦、每端口 plan cache、RTC/REMAC 异步 chunk 修复、8 端口共享后端并发与状态隔离、观测/分辨率预算。
- **IP-4 DataOps（多任务学习，P1）**：技能均衡采样、难例重加权、背景/干扰物/物体增强、失败与恢复片段挖掘。
- **IP-5 RecoverGen（机械臂/多任务，P1）**：人为干扰/卡死/掉落/进度停滞检测 + 恢复技能 + 时间预算感知的步骤分优化。
- **IP-6 FedMerge（联邦学习，P2）**：32 任务/外部数据源作为 client 的 LoRA 适配器 FedAvg/FedProx + 相似度加权 + 蒸馏成单模型；跨机器人低维校准统计聚合（仅内部，正式评测慎用）。
- **IP-7 DreamCheck（世界模型，P2）**：用 WAM 预测的未来 latent/帧做候选动作验证与重规划，仅在关键阶段触发，避免视频解码开销。
- **IP-8 ContactSkill（机械臂，P2）**：插入/旋转/按压等接触丰富原语 + 视觉伺服 + 小范围搜索，作为 SkillRouter 的专家技能。

**修剪决定**：保留 IP-1/2/3 为 P0；IP-4/5 为 P1；IP-6/7/8 为 P2（时间盒 1–2 周，无增益即砍）。删除上一版的拓扑导航、伦理知识图谱、谐波权重、语音解释与 C15 编号体系（保留其“硬安全兜底”思想到 ArmShield/ServeCache 的 fallback）。

## 四、下轮遗留与最大风险

**下轮遗留**：拿到 G1 URDF 与关节限位/速度限位；实测 FLUX 3 Action/UnifoLM-VLA 在目标 GPU 上的微调与推理延迟；构建技能自动标注流水线；向组委会确认“单模型”对 orchestrator/LoRA bank/多头结构的边界；继续寻找官方排行榜与其他头部队伍复盘；搭建本地 N 端口评测桩与延迟注入测试。

**本轮最大风险**：把过多精力放在 P2（FL/世界模型）而忽略 P0 的工程与技能层级；技能路由在未见任务上误判；安全护盾过保守导致步骤分下降；单模型规则对多适配器/多头结构的合规风险。缓解：P0 先做可观测的离线/在线 A/B；所有 P2 时间盒；单模型合规优先采用“单 checkpoint + 任务条件路由”，必要时蒸馏成单一稠密模型。

**一句话押注**：当前最值得押注的是 **SkillRouter（技能级多任务学习 + 进度/终止检测）**——把 32 项任务压缩为共享技能词表，并用进度/终止头替代脆弱的 LLM 完成判断，是抬高 30% 天花板最直接的杠杆；ServeCache 与 ArmShield 是它的低成本放大器。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## UniBot-HAS-WAM 参赛创新清单与第 1 轮方案（多任务学习 / 联邦学习 / 机械臂）

> 灵感循环 · 第 1 轮。HAS-WAM = **H**ierarchical **A**rm-centric **S**kill **W**orld-**A**ction **M**odel。目标：在“单一模型完成 32 项任务 + 远程 API + 真机 180 秒/局”的约束下，把当前约 30% 的成功率天花板往上推。所有外部信息检索日期：**2026-12-21**。

### 0. 事实基线与来源

| 项目 | 已核实事实 | 来源 |
|---|---|---|
| 赛事 | 宇树 UniBot 世界挑战赛；Unitree G1 + Dex1；32 项桌面任务；5 类泛化场景；单模型；平均成功率 + 步骤分 | [官方首页](https://unibot.unitree.com/)、[Challenges](https://unibot.unitree.com/challenges.html)、[规则中文](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)、[规则英文](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh) |
| 数据 | 32 个 HF 数据集；约 33,276 episodes / 169h / 811GB；LeRobot v3.0；4 相机 640×480@30fps；Apache 2.0 | [HF 集合](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[Kinetic Blocks](https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge)、[HangCup 卡片](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup) |
| 接口 | `metadata` 五字段；joint/ee 互斥；动作 chunk `T_a`；N 台机器人/N 个连续端口；逐端口隔离；延迟与动作统计被记录 | [提交模板](https://github.com/unitreerobotics/unibot_submission)、[示例策略](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_policy.py) |
| 榜单 | 官方 leaderboard/runs 显示“即将发布”；公开最高自报 31.6% 成功率 / 52.1 步骤分（2026-10-23 评测，8 台 G1） | [排行榜](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html)、[TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge) |
| 头部方案 | FLUX 3 Action 7B WAM + Qwen3.5-9B LoRA orchestrator（~0.5s/次）；FLUX 规划 32 步、对评测端声明 16 步并缓存；子任务 prompt 明显优于整任务 prompt；仅用真机数据；orchestrator 完成检测 17%→90% | [TabTabTab 复盘](https://tabtabtab.ai/blog/unibot-challenge) |
| 模型生态 | UnifoLM-VLA-0（Qwen2.5-VL-7B + flow-matching head，~340h 真机）；UnifoLM-WMA-0（世界模型 + 动作头）；FLUX 3 Action（7B WAM，视频/动作联合去噪） | [UnifoLM-VLA 项目页](https://unigen-x.github.io/unifolm-vla.github.io)、[WMA GitHub](https://github.com/unitreerobotics/unifolm-world-model-action)、[FLUX 3 Action](https://huggingface.co/blog/black-forest-labs/flux-3-action)、[BFL](https://bfl.ai/models/flux-3-action) |
| 推理/分块 | RTC：冻结必执行动作、inpaint 其余；π0.5 上 76ms→97ms、去噪步约 2.5×；REMAC：masked action chunking 微调，无额外推理延迟；AAC：动作熵自适应 chunk 长度 | [RTC (NeurIPS 2025)](https://proceedings.neurips.cc/paper_files/paper/2025/file/300ccb2187dedd4edcc07f7e76d8e553-Paper-Conference.pdf)、[REMAC (ICLR 2026)](https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf)、[AAC (CVPR 2026)](https://openaccess.thecvf.com/content/CVPR2026/papers/Liang_Adaptive_Action_Chunking_at_Inference-time_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf) |

> 口径说明：官方页面写 32,000 episodes；第三方从 32 个 repo 的 `meta/info.json` 汇总为 33,276 episodes / 18,282,246 frames / 811GB。二者差异不影响结论，本文以“约 3.3 万段、169 小时”表述。公开最高成绩 31.6% 与“榜首不到 30%”的差异，可能是快照时间或统计口径不同；战略含义一致：当前天花板在 30% 左右。具体步骤分归一化公式未在可抓取页面中给出，需向组委会确认。

### 1. 赛道约束与瓶颈诊断

**硬约束：**
- 单一模型覆盖 32 项任务；不能为每项任务单独部署策略后按任务名切换（“单模型”边界需向组委会确认，本文按最严格口径设计：最终部署一个 checkpoint，任务条件路由在模型内部完成）。
- 每任务 10 次 × 180 秒；5 类泛化场景；排名先看平均成功率，再看步骤分。
- 远程 WebSocket/msgpack；N 个连续端口；逐端口 episode 状态隔离；`get_action` 延迟和动作统计会被记录，可能影响结果可信度评价。
- 观测/动作空间固定；只能通过 `obs_delta_indices`、`image_resize`、`action_chunk_size`、`control_space` 在握手时声明配置；动作必须返回完整 `T_a` 时间轴。

**瓶颈诊断：**

| 编号 | 瓶颈 | 证据 | 对创新的含义 |
|---|---|---|---|
| B1 | 长时程子任务切换/完成判断 | 32 任务下整任务 prompt 退化；TabTabTab orchestrator 选步 93.7%，但完成判断初版仅 17%，修复后 90%；机器人曾在完成姿态停留 >1 分钟 | 需要共享技能表示 + 学习式进度/终止头；这是最直接的得分杠杆 |
| B2 | 机械臂可行性/接触/硬件故障 | 双 7-DOF + Dex1；细操作多；无力矩反馈；现场出现夹爪卡死；相机 FOV 不一致导致策略几乎不可用 | 需要运动学一致的 joint/EE 动作表示、运行时安全护盾、夹爪故障检测 |
| B3 | 远程延迟/分块/并发 | 8 台并行；延迟被记录；7B WAM 推理 vs 30Hz 控制；固定 `T_a` vs 及时重规划；TabTabTab 用“规划 32、声明 16、缓存”绕过 | 需要系统化服务层：horizon decoupling、缓存、异步 chunk 修复、并发隔离 |
| B4 | 泛化与数据不均衡 | 2–11h/任务；未见物品/干扰物/背景/人为干扰；仿真数据未迁移真机；长尾细操作样本少 | 需要技能均衡采样、难例挖掘、针对性增强、对象中心表示、恢复 |
| B5 | 评测噪声与过拟合 | TabTabTab 实测 17% 单场景翻转率；100 episodes 下需约 12 个点差距才可信；400 episodes 才能看到 6 个点 | 内部评测必须用足够样本 + 进度分 + 配对统计；不要被小样本“提升”骗 |
| B6 | 联邦学习错位 | 数据集中开源、单队参赛；经典跨机构 FL 无数据隔离需求 | FL 只作为“任务孤岛适配器聚合/蒸馏”和“跨机器人低维校准”的 P2 工具，不做主创新 |

### 2. 创新点总表

| ID | 创新点 | 灵感词 | 优先级 | 主要解决 | 预期收益 | 成本/风险 | 结论 |
|---|---|---|---|---|---|---|---|
| IP-1 | **SkillRouter**：技能级层级多任务学习 + 进度/终止/恢复头 | 多任务学习 | **P0** | B1/B4 | 长时程成功率、步骤分、减少停滞 | 中成本；标签噪声/路由误判 | **主押注** |
| IP-2 | **ArmShield**：运动学一致双动作头 + QP 安全护盾 + 夹爪故障检测 | 机械臂 | **P0** | B2 | 减少碰撞/卡死/不可行动作，保护 step score | 低成本（护盾）；中成本（双头） | **高确定性保险** |
| IP-3 | **ServeCache**：horizon decoupling + plan cache + RTC/REMAC + 8 端口并发 | 接口工程 | **P0** | B3 | 降低 p99、减少 chunk 抖动、提升有效执行时间 | 中成本；RTC 计算/并发竞争 | **低成本放大器** |
| IP-4 | **DataOps**：技能均衡采样 + 难例挖掘 + 泛化增强 | 多任务学习 | P1 | B4/B5 | 长尾任务、泛化场景提升 | 低成本；增强失配风险 | 建议做 |
| IP-5 | **RecoverGen**：干扰/失败检测 + 恢复技能 + 时间预算 | 机械臂/多任务 | P1 | B1/B2/B4 | 人为干扰、掉落/滑脱、步骤分 | 中成本；误报/恢复循环 | 建议做 |
| IP-6 | **FedMerge**：任务孤岛 LoRA 联邦聚合 + 蒸馏成单模型 | 联邦学习 | P2 | B4/合规 | 负迁移缓解、外部数据利用 | 中高成本；可能不如集中训练 | 时间盒探索 |
| IP-7 | **DreamCheck**：WAM 未来 latent 验证候选动作 | 世界模型 | P2 | B1/B2 | 关键阶段纠错 | 高延迟/幻觉风险 | 时间盒探索 |
| IP-8 | **ContactSkill**：插入/旋转/按压接触原语 + 视觉伺服 | 机械臂 | P2 | B2 | 细操作任务突破 | 中成本；无力量反馈/损物风险 | 时间盒探索 |

### 3. 创新点详述

#### IP-1 SkillRouter（多任务学习，P0，主押注）

- **动机**：32 项任务名称不同但动作高度重叠（reach-grasp-lift-move-place-insert-rotate-pour-fold-zip-sort）。整任务 prompt 在任务数增加时退化；TabTabTab 用外部 LLM orchestrator 解决了“选下一步”，但“何时算完成”仍是硬瓶颈（17%→90%）。如果模型自己学到共享技能表示和进度/终止信号，就能同时缓解多任务干扰、长时程停滞与步骤分损失。
- **与现有方案的差异**：
  - vs 整任务 prompt VLA/WAM：用技能条件化替代整任务条件化，梯度在共享技能上聚合，而不是 32 个任务各自为战。
  - vs TabTabTab 的外部 orchestrator：不是只靠一个 LLM 看画面选 prompt，而是在策略特征上训练轻量技能/进度/终止头；外部 VLM 只做兜底/验证，降低 0.5s 级调用延迟与“完成检测”误差。
  - vs 普通多任务学习：显式引入技能词表、下一技能预测、进度回归、终止分类、恢复技能，并用技能均衡采样；不是只做任务分类。
  - vs 每任务 LoRA/专家：最终蒸馏为一个统一 checkpoint；任务条件路由在模型内部，降低“单模型”合规风险。
- **技术可行性**：高。可从现有 33k 条轨迹自动标注技能：用夹爪开合、EE 高度/速度、腕部视觉变化做变化点检测；用 Qwen2.5-VL 对片段做低帧率描述；少量人工复核（200–500 条）校准词表；再训练轻量分类器伪标全部数据。路由器每 8–16 步（0.27–0.53s）运行一次，开销可控制在几十毫秒；可与 FLUX/UnifoLM 共享视觉特征。
- **所需资源**：
  - 数据：现有 169h 数据 + 自动技能标签；可选 200–500 条人工复核；无需新采集。
  - 算力：1–8 张 A100/H100；若只训练路由器/辅助头，单卡即可；若与 7B WAM 联合微调，需 LoRA/多卡。
  - 接口：无新增接口；仍用 `observation.language` 与四路相机；内部把技能 prompt 传给策略。
- **落地步骤**：
  1. 定义 12–16 个技能（见 4.1 表），从 32 个任务名映射初始技能序列。
  2. 轨迹切分：检测夹爪开合、EE 停顿、速度突变；得到候选片段。
  3. VLM 描述 + 规则映射 + 人工复核，得到技能标签与片段起止。
  4. 训练技能分类器/进度头/终止头（可先冻结主干特征，再端到端 LoRA）。
  5. 接入策略：`skill -> skill prompt -> WAM/VLA`；每 K 步更新技能；终止/进度触发下一技能。
  6. 离线评估：技能准确率、切换 F1、完成检测召回/误报、长时程任务成功率。
  7. 在线 A/B：整任务 prompt vs 子任务 prompt vs SkillRouter；记录停滞时间与步骤分。
- **风险与缓解**：技能标签噪声（VLM+规则+人工复核+置信度过滤）；技能词表覆盖不足（保留 “other/recover” 技能，定期扩展）；路由误判（置信度阈值 + 外部 VLM 兜底 + 回退到整任务 prompt）；延迟（每 K 步运行、共享特征、缓存）；单模型合规（最终单 checkpoint，路由头在模型内）。

#### IP-2 ArmShield（机械臂，P0）

- **动机**：G1 双臂 7-DOF，接口只给位置目标与夹爪开度；细操作需要精确对位、插入、旋转；无力矩反馈；现场出现过夹爪卡死；碰撞/关节限位/奇异点/桌面碰撞会直接浪费 180 秒 episode。纯端到端策略不能保证动作物理可行。
- **与现有方案的差异**：
  - vs 纯端到端策略：增加一个与学习解耦的运行时安全/可行性层，使用已知 URDF/关节限位/工作空间/桌面高度/双臂胶囊碰撞模型，投影动作到可行集。
  - vs 简单 joint 或 EE 二选一：训练 joint/EE 双动作头，用 FK 一致性约束；按技能/置信度选择，或 EE 输出 + 本地 IK 转 joint；最终只声明一个控制空间。
  - vs 仅靠硬件急停：在策略输出层提前拦截，细粒度限制速度/加速度/碰撞，并检测夹爪“指令-观测”不一致，触发恢复。
  - vs 普通平滑：使用 QP 同时约束关节限位、速度/加速度、工作空间、桌面与自碰撞，并保持动作接近策略输出。
- **技术可行性**：高（护盾/夹爪检测）；中（双动作头）。G1 URDF 与关节限位可从 Unitree 开源模型获得；QP 变量维度小（每臂 7 维，双臂 14 维），CPU <1–2ms/步；夹爪检测只需命令与观测开度。双头训练需要数据里同时有 joint 与 EE（数据集已含 EE 位姿与关节状态，可 FK 校验）。
- **所需资源**：
  - 数据：现有数据；URDF/运动学参数；离线回放轨迹。
  - 算力：护盾/检测纯 CPU；双头微调需与主策略相同量级 GPU。
  - 接口：`joint` 或 `ee`；建议优先验证 `joint`（可直接做关节 QP）；若 `ee` 效果更好，则在本地用 IK 转 joint 后再做 QP（需确认评测端只执行声明空间动作）。
- **落地步骤**：
  1. 建立 G1 双臂运动学/碰撞模型（关节限位、速度/加速度、桌面平面、工作空间盒、双臂胶囊）。
  2. 实现 QP/CBF 安全过滤器与回溯缩放；离线回放数据集，统计干预率与轨迹偏差。
  3. 实现夹爪故障检测：命令开度 vs 观测开度、变化率、持续时长；触发重抓/换手/重规划。
  4. 给策略加 FK/EE 一致性辅助损失与双头输出；按技能选择头。
  5. 真机/仿真 A/B：有无护盾、joint vs ee、是否双头；记录干预率、碰撞、卡死恢复、成功率/步骤分。
- **风险与缓解**：护盾过保守导致成功率下降（软约束/可调 margin/按技能分级；干预率高时自动放宽）；IK 奇异（阻尼最小二乘/工作空间限制）；模型失配（真机标定/留余量）；夹爪误报（多帧确认/阈值）；硬件损坏（速度/力矩余量、保守搜索）。

#### IP-3 ServeCache（接口工程，P0）

- **动机**：评测是远程 WebSocket、8 台机器人并行、逐端口隔离；每次 `get_action` 的延迟和动作规律性会被记录；7B WAM 推理可能数百毫秒，而 30Hz 控制与 180 秒时限要求动作连续；固定 `action_chunk_size` 又限制重规划频率。TabTabTab 的“FLUX 规划 32 步、对评测端声明 16 步、缓存”已验证该方向有效，但还可以系统化。
- **与现有方案的差异**：
  - vs 同步 chunk：后台预取下一 plan，当前缓存足够时立即返回，不等推理；把模型推理延迟藏进执行时间。
  - vs 固定 chunk：`H_plan`（模型规划长度）与 `T_a`（接口声明长度）解耦；按实测 p99 选择 `T_a`；缓存切片返回。
  - vs 原生 RTC/REMAC：只在 chunk 边界或延迟高时启用 RTC inpainting；可选 REMAC 微调提升异步鲁棒性；避免每步都付 2.5× 去噪代价。
  - vs 单端口服务：8 端口共享推理后端，请求排队/批处理，但每端口独立 episode 上下文/缓存/历史，严格隔离。
  - vs 全分辨率四相机：按任务/技能选择相机与分辨率（如腕部高分辨率、头部低分辨率、只叠必要帧），降低网络与 prefill 延迟。
- **技术可行性**：高。接口允许声明 `action_chunk_size`、`obs_delta_indices`、`image_resize`；RTC 是推理期算法无需重训；REMAC 需微调但无额外推理延迟；Python `websockets`/`msgpack` 可实现多端口服务；本地可用 `example_env.py` 做校验。
- **所需资源**：
  - 数据：无；需要延迟/抖动日志。
  - 算力：1–2 张推理 GPU（7B BF16 约需 16GB+ 权重与激活；8 端口共享）；CPU 服务。
  - 接口：`T_a`、`obs_delta_indices`、`image_resize`、`token`；N 个连续端口；逐端口隔离。
- **落地步骤**：
  1. 搭建本地 N 端口评测桩（基于官方 `example_env.py`），注入推理延迟/抖动/并发请求。
  2. 实现共享推理后端 + 每端口上下文（episode id、缓存、历史、归一化统计）。
  3. 实现 plan cache：首次等推理；之后缓存够用立即返回，同时后台预取。
  4. 接入 RTC（边界 inpainting）或 REMAC（masked chunk 微调）；对比 chunk 边界 jerk 与成功率。
  5. 自适应重规划触发：人为干扰、画面突变、进度停滞、夹爪故障、时间预算。
  6. 压测 8 并发流：p50/p99、丢弃/超时、动作不连续率、状态泄漏检查。
- **风险与缓解**：RTC 计算开销（仅边界/高延迟启用；REMAC 替代；降采样/蒸馏）；并发竞争（批处理/优先级队列/每端口限额）；状态泄漏（端口级对象隔离/单测）；`T_a` 固定（握手前 benchmark 选最优；缓存弥补）；过度工程（先做最小 cache+共享后端，再逐步加 RTC）。

#### IP-4 DataOps（多任务学习，P1）

- **动机**：数据每任务 2–11 小时，长尾细操作样本少；整任务训练容易被大任务主导；未见物品/干扰物/背景变化需要覆盖；仿真数据未迁移真机，不能靠堆仿真。
- **与现有方案的差异**：不是“更多数据”，而是“按技能重采样 + 难例重加权 + 针对性增强”。按技能而非仅按任务均衡，能把跨任务共享的“插入/旋转/折叠/拉链”等稀有技能提上来；用验证失败轨迹挖难例；用分割/修复做背景替换、干扰物插入、物体外观替换；语言指令改写增强语义泛化。
- **技术可行性**：高。无需改模型；与 IP-1 的技能标签共用；增强可用现成 VLM/分割模型离线生成；训练时加权采样即可。
- **所需资源**：数据：现有 169h + 离线增强数据；算力：数据管线 CPU/GPU（VLM 分割/修复）；接口：无。
- **落地步骤**：技能分布统计 → 采样权重（逆频率/温度）→ 离线增强（背景/干扰物/物体/光照/语言）→ 验证集失败片段挖掘 → 重加权/课程 → A/B 消融。
- **风险与缓解**：增强与真实分布失配（小强度、离线可视化抽检、真机验证）；重加权伤简单任务（限制权重范围/按技能分层评估）；难例过拟合（留出任务/场景）；标签噪声（置信度过滤）。

#### IP-5 RecoverGen（机械臂/多任务，P1）

- **动机**：人为干扰、夹爪卡死、掉落、滑脱、进度停滞会浪费整局；步骤分给部分完成，恢复/重试能同时救成功率和步骤分；TabTabTab 现场夹爪卡死与“完成姿态停留 >1 分钟”说明恢复与完成检测同样关键。
- **与现有方案的差异**：显式训练/规则化“失败/干扰检测 + 恢复技能 + 时间预算策略”，而不是只依赖策略隐式重试；检测用头部/腕部视觉 + 本体 + 夹爪开度；恢复动作包括暂停/后退/等待/重新接近/重抓/重放/换手；时间不足时优先保留部分进度。
- **技术可行性**：中高。规则检测（夹爪命令-观测差、进度停滞、EE 跟踪误差）可先上线；学习检测器用失败回放/人工标注；恢复技能可复用技能词表，不需要新接口。
- **所需资源**：数据：失败/干扰回放、少量标注；算力：轻量检测器 CPU/GPU；接口：无新增。
- **落地步骤**：定义失败/干扰类型 → 收集回放与标注 → 规则+学习检测器 → 恢复技能库 → 与 SkillRouter 集成 → 在线 A/B。
- **风险与缓解**：误报导致时间浪费（多帧确认/置信度/时间预算）；恢复循环（最大重试次数/升级到重规划）；人为干扰安全（先停/后退，确认人离开）；延迟（轻量检测器，异步）。

#### IP-6 FedMerge（联邦学习，P2，时间盒）

- **动机**：32 任务数据不均衡、存在负迁移；外部开放数据（DROID/Open-X/SO-101 等）有许可/隐私约束，不能随意混合；联邦式“数据不动、模型聚合”可用于任务孤岛或跨机构数据源；也可把多个专家合并成一个可部署模型。
- **与现有方案的差异**：把每个任务/数据源当 client，本地训练 LoRA/Adapter，服务器按样本量或任务相似度加权 FedAvg/FedProx 聚合，再蒸馏成单一稠密模型；不是简单的集中多任务训练，也不是每任务保留一个部署分支。跨 8 台机器人的“低维校准统计聚合”只作为内部工具，正式评测慎用（避免违反状态隔离）。
- **技术可行性**：中。集中训练通常更强；FL 的价值主要在“不能集中数据”或“专家合并/抗遗忘”。需要与集中多任务基线严格对比，若无增益则砍。
- **所需资源**：数据：32 任务 + 可选外部数据源；算力：多卡/分布式模拟 client；接口：无（最终单模型）。
- **落地步骤**：集中多任务基线 → 划分 client → LoRA 本地训练 + FedAvg/FedProx/相似度加权 → 聚合 → 蒸馏/合并 → 对比平均成功率、长尾、遗忘。
- **风险与缓解**：不如集中训练（时间盒 1–2 周，无增益即砍）；通信/工程复杂（先模拟单机多 client）；单模型合规（最终蒸馏成单 checkpoint，不保留多分支）；非 IID 任务（FedProx/相似度加权）。

#### IP-7 DreamCheck（世界模型，P2，时间盒）

- **动机**：FLUX 3 Action 等 WAM 能联合预测未来视频/动作；头部方案直接执行动作，没有显式“先预演再验证”。在细操作/接触/人为干扰时，用预测未来筛选候选 chunk 或提前发现失败，可能提升成功率；也能为进度/终止头提供辅助监督。
- **与现有方案的差异**：不是把 WAM 只当策略，而是把未来 latent/帧当“心理模拟器”：对 K 个候选 chunk 预测未来，用轻量 verifier 打分（任务进度、物体状态、碰撞/失稳），只在关键阶段/低置信时触发；优先在 latent 空间打分避免视频解码开销。
- **技术可行性**：中。需要 WAM 支持未来 latent 输出；视频解码昂贵；best-of-N 增加推理；verifier 需真实数据训练；可用“只在关键阶段 + K=2”控制成本。
- **所需资源**：数据：真实轨迹 + 成功/失败标签；算力：WAM 推理（较高）；接口：无新增。
- **落地步骤**：训练进度/成功 verifier → 用 WAM 预测 latent 打分 → 关键阶段触发 → 对比成功率/延迟 → 蒸馏 verifier 进策略或缓存。
- **风险与缓解**：世界模型幻觉（用真实观测 verifier 校准/集成）；延迟（关键阶段/K=2/latent 打分）；分布漂移（真实数据训练/在线监控）；若延迟超预算则砍。

#### IP-8 ContactSkill（机械臂，P2，时间盒）

- **动机**：Unlock、PlugInEthernet、PlugCharger、SyringeWaterTransfer、FoldTowel、ArrangeTestTubes 等细操作是长尾难点；Dex1 只有开度反馈，没有力矩；纯视觉策略难以处理接触对准、插入、旋转、按压。
- **与现有方案的差异**：为接触丰富任务引入可复用原语（对准、插入、螺旋搜索、旋转、按压、拉拔、倾倒、折叠）与视觉伺服；用夹爪开度/EE 跟踪误差推断接触；学习残差策略修正原语，而不是完全端到端。
- **技术可行性**：中。接口只支持位置目标；可用小幅度搜索/阻抗式位置控制；无力量反馈是硬限制；需要任务级验证。
- **所需资源**：数据：现有任务轨迹 + 失败分析；算力：低（原语）+ 中（残差策略）；接口：joint/ee。
- **落地步骤**：选 3–5 个细操作任务 → 失败模式分析 → 原语设计/参数化 → 视觉伺服/接触检测 → 残差策略或技能路由 → A/B。
- **风险与缓解**：无力量反馈/损坏物体（小步长/限位/退出条件）；原语脆弱（只作先验，学习残差）；任务覆盖窄（优先高价值任务）；与主策略冲突（技能路由/置信度切换）。

### 4. P0 方案深潜

#### 4.1 SkillRouter：技能词表、自动标注、损失与伪代码

**技能词表（初版 14 个，可扩展）：**

| 技能 | 说明 | 典型任务 |
|---|---|---|
| `reach` | 空手/持物接近目标 | 全部 |
| `grasp` | 闭合夹爪抓取 | HangCup、ArrangePlates、OrganizeTools |
| `lift` | 抬起物体 | 全部抓取类 |
| `move` | 持物/空手移动到目标上方 | 全部 |
| `place` | 放置/释放 | ArrangePlates、PackPhone、StackBowls |
| `insert` | 对准并插入/插接 | PlugInEthernet、PlugCharger、ArrangeTestTubes |
| `rotate` | 旋转/拧/开锁 | Unlock、SyringeWaterTransfer |
| `pull` | 拉拔/拔出 | DisconnectEthernet、RemovePinnedNote、Unlock |
| `pour` | 倾倒/推注/挤压 | SyringeWaterTransfer、PourOutMedicine |
| `fold` | 折叠/整理软物 | FoldTowel、PackBag |
| `zip` | 拉链/滑动闭合 | ZipUp |
| `sort` | 分类/排列/装箱 | FruitSorting、ConveyorSorting、ColorArrangement、OrganizeStationery |
| `bimanual` | 双手协同/交接/稳定 | FoldTowel、ArrangeTestTubes、SyringeWaterTransfer、ZipUp |
| `recover` | 重抓/重放/等待/后退 | 失败与人为干扰 |

**自动标注流水线：**
1. 从 LeRobot 数据读 `observation.state.*` 与 `action.*`：夹爪开度、双臂关节、EE 位姿、lower_body；计算 EE 速度、高度、夹爪变化率。
2. 变化点检测：夹爪开/合事件、EE 速度过零/长时间静止、EE 高度突变；切出候选技能片段。
3. 对每个片段抽 2–4 帧，用 Qwen2.5-VL 生成动作描述（如 “gripper closes on cup, lifts, moves to hook”），再用规则/LLM 映射到技能词表；低置信片段人工复核。
4. 训练轻量技能分类器（冻结视觉特征 + 本体 MLP/Transformer）；置信度过滤后伪标全部 33k episodes。
5. 人工抽检 200–500 条，校准词表/边界；建立技能分布统计供 DataOps 使用。

**网络与损失：**
- 共享主干（WAM/VLA）输出视觉-语言-本体特征 `h_t`；技能嵌入表 `E_skill`；路由头：
  - `skill_logits = Head_sk(h_t)`（当前技能分类）
  - `progress = sigmoid(Head_pr(h_t, E_skill))`（当前技能内进度 0–1）
  - `terminal = sigmoid(Head_term(h_t, E_skill))`（当前技能是否完成）
  - `next_skill_logits = Head_next(h_t, E_skill)`（下一技能）
- 策略条件：`prompt = SkillPrompt(skill, task)`；`a_{1:H} = π(· | obs, prompt, E_skill)`。
- 多任务损失：
  `L = L_action + λ_sk L_sk + λ_pr L_pr + λ_term L_term + λ_next L_next + λ_fk L_fk + λ_bal L_bal`
  其中 `L_sk` 交叉熵、`L_pr` MSE、`L_term` BCE、`L_next` 交叉熵、`L_fk` 为 joint/EE 前向运动学一致性、`L_bal` 为不确定性加权/GradNorm（防任务间梯度冲突）。
- 训练策略：先冻结主干训练路由/辅助头；再 LoRA 联合微调；技能均衡采样（见 IP-4）。

**服务伪代码：**
```python
on reset(obs):
    task = obs["observation.language"]
    skill_plan = TaskToSkillPlan(task)      # 规则/学习得到初始技能序列
    k = 0
    skill = skill_plan[k]
    plan_cache = None
    last_skill_step = 0

on get_action(obs):
    # 1) 事件触发：新 episode / 技能终止 / 进度停滞 / 人为干扰 / 夹爪故障 / 时间预算
    if plan_cache is None or need_replan(obs, skill, plan_cache):
        h = shared_encoder(obs, task, skill)
        skill_logits, progress, terminal, next_logits = router(h)
        if terminal > τ_term or progress > τ_done or stall_detected(obs):
            skill = next_skill_logits.argmax() if next_logits else next_skill(skill)
            k += 1
        prompt = SkillPrompt(skill, task)   # 如 "grasp the cup" / "insert the plug"
        plan_cache = policy.plan(obs, prompt, H_plan)   # WAM/VLA, e.g. 32 steps
        last_skill_step = current_step
    # 2) 返回接口 chunk（T_a 步），同时后台预取下一 plan
    chunk = plan_cache.pop_next(T_a)
    maybe_prefetch_in_background(obs, prompt)
    # 3) ArmShield 过滤（可选）
    chunk = arm_shield.filter(chunk, obs)
    return chunk
```
> 注：`TaskToSkillPlan` 可由规则/LLM 离线生成；在线只需按技能推进。若外部 VLM orchestrator 更强，可让路由器输出候选，VLM 以低频率（如每 1–2 秒）复核，兼顾精度与延迟。

**实验设计：**
- 技能标注：留出 episode 上技能分类准确率 ≥ 85%，切换边界 F1 ≥ 0.80（目标；先测基线）。
- 完成检测：终止头对“真实技能结束”的召回 ≥ 90%、误报 ≤ 10%；对比 TabTabTab 报告的 90% 完成判断。
- 端到端：整任务 prompt vs 子任务 prompt（oracle/外部 orchestrator）vs SkillRouter；指标：平均成功率、步骤分、停滞时间、每任务/每场景成功率、长时程任务（>5 技能）成功率。
- 消融：去掉进度头、去掉终止头、去掉下一技能预测、共享技能 vs 任务标签、路由频率 K=8/16/32。
- 统计：每配置至少 3 个种子；32 任务 × 10 局；用配对 bootstrap/Wilcoxon；报告 95% CI。内部小样本评测参考 TabTabTab 的 17% 翻转率，至少 100 episodes/配置，关键结论用 400 episodes。

#### 4.2 ArmShield：运动学一致双头 + QP 安全护盾 + 夹爪故障检测

**运动学与约束：**
- 从 Unitree G1 URDF 读取双臂 7-DOF 关节限位 `[q_min, q_max]`、速度/加速度限位；FK/Jacobian；桌面平面 `z_table`；工作空间盒 `W`；双臂/躯干/桌面胶囊碰撞模型。
- 控制周期按接口动作步（30Hz）；对每个动作步做约束检查。

**双动作头与 FK 一致性：**
- 策略输出 `a_q ∈ R^{14}`（双臂关节增量）与 `a_e ∈ R^{12}`（双臂 EE 增量，xyz+rpy）；辅助损失：
  `L_fk = ||FK(q + a_q) - (x_ee + a_e)||_2^2 + λ_r ||log(R(q+a_q)^T R(x_ee+a_e))||_2^2`
- 运行时按技能选择：`move/reach` 可用 EE 头（位置泛化）；`insert/rotate/pull` 可用 joint 头（关节域稳定）；或按预测置信度/一致性选择。
- 合规：最终只声明一个 `control_space`；若声明 `joint`，用 joint 头/QP；若声明 `ee`，用 EE 头并在本地做 IK+QP 仅用于监控（实际下发 EE）。建议先做 joint 版本 A/B。

**QP 安全过滤器（每个动作步）：**
```text
u* = argmin_u  ||u - a||_2^2 + λ_s ||u - u_prev||_2^2
s.t.  q + u ∈ [q_min, q_max]
      |u| ≤ Δq_max,  |u - u_prev| ≤ Δ²q_max
      FK(q + u) ∈ W                    # 工作空间/桌面以上
      dist_collision(FK(q+u), env) ≥ d_min
      (可选) σ_min(J(q+u)) ≥ σ_th      # 远离奇异
若不可行：u ← α u, α 从 1 回溯到 0；仍不可行则保持当前姿态
```
- 输出前做限幅/平滑；对 chunk 内每一步递推。

**夹爪故障检测：**
```text
if |g_cmd - g_obs| > ε_g for N_g consecutive steps and |Δg_obs| < δ_g:
    fault = 1
    trigger recovery: re-approach / re-grasp / switch arm / replan
```
- 记录 `g_cmd/g_obs` 曲线，便于现场监控与复盘（TabTabTab 正是靠实时曲线发现卡死）。

**双臂协调：**
- 技能路由中标记 `bimanual`；左右臂胶囊碰撞距离检查；交接/稳定任务用角色分配（左稳右操作/反之）；必要时限制双臂同时进入同一小区域。

**实验设计：**
- 离线回放：在验证集轨迹上统计护盾干预率、轨迹偏差、碰撞/限位拦截数；目标干预率 < 10%（可调）。
- 夹爪检测：注入/收集卡死片段，测检测延迟与误报。
- 在线 A/B：无护盾 vs 护盾；joint vs ee；单头 vs 双头；指标：成功率、步骤分、碰撞/卡死恢复率、平滑度、干预率。
- 安全红线：任何情况下不输出超限/自碰撞目标；若护盾频繁触发（>30% 步），自动降级为更保守策略并告警。

#### 4.3 ServeCache：时间线、缓存、并发与延迟预算

**时间线（T_a=16，30Hz，单 chunk 约 0.533s；H_plan=32）：**
```text
t=0.000  call#1: cache empty -> 等推理 T_inf（例 0.35s）-> 得到 32 步 plan
t=0.350  返回前 16 步；执行 0.533s
t=0.533  call#2: cache 还剩 16 步 -> 立即返回；同时后台用最新 obs 推理下一 plan
t=1.066  call#3: 新 plan 到达 -> 用 RTC/REMAC 与剩余动作对齐；返回下一 16 步
...
```
- 若 `T_inf < T_a`，缓存可持续；若 `T_inf > T_a`，需要 `H_plan` 更大或 `T_a` 更大（降低重规划频率）或模型蒸馏/量化；握手前用实测 p99 选择 `T_a`。
- 目标：`get_action` p99 尽量低且稳定；动作 chunk 边界无明显跳变；180 秒内不因推理停顿浪费大量时间。

**RTC/REMAC 集成：**
- RTC（推理期）：新 plan 生成时，冻结已承诺执行的剩余动作，对其余部分做 inpaint；只在边界或高延迟时启用，避免每步 2.5× 去噪开销。
- REMAC（可选微调）：训练时随机 mask 动作 chunk 前缀/后缀，让策略学会在异步执行错位下修正；推理无额外开销；若时间允许，优先 REMAC 微调。
- AAC（可选）：用动作熵决定执行长度；但接口 `T_a` 固定，可在内部选择“提前重规划/缓存切片”模拟自适应。

**多端口并发：**
- 方案 A：每端口独立进程 + 独立模型副本（简单、隔离好、显存 ×N）；方案 B：8 个轻量 WebSocket 端点 + 1 个共享推理后端（显存省、需并发调度/批处理）。
- 无论哪种：每端口独立 `episode_id`、缓存、观测历史、归一化统计；禁止共享 episode 状态；对并发请求做队列/超时/降级；日志按端口记录 p50/p99、返回形状、动作统计。
- 观测预算：默认头部 240×320、腕部 128×128 或 160×160；只声明必要相机与帧偏移；对细操作任务提高腕部分辨率；离线 A/B 验证精度/延迟 trade-off。

**实验设计：**
- 本地 8 端口 harness：模拟并发调用、随机延迟/抖动；测 p50/p99、超时率、动作不连续率、状态泄漏（跨端口注入不同 episode 检查）。
- 对比：同步无缓存 vs 缓存预取 vs 缓存+RTC vs 缓存+REMAC；指标：成功率/步骤分、停滞时间、chunk 边界 jerk、GPU 利用率。
- 真实评测前压测 8 台机器人 4 小时等效负载；准备降级方案（缓存不足时返回上一安全动作/更短 chunk）。

### 5. 训练与实验设计

**基线与消融矩阵：**

| 配置 | 整任务 prompt | 子任务 prompt | SkillRouter | ArmShield | ServeCache | DataOps |
|---|---|---|---|---|---|---|
| B0 整任务 VLA/WAM | ✓ |  |  |  |  |  |
| B1 子任务 prompt（外部 orchestrator，TabTabTab 风格） |  | ✓ |  |  |  |  |
| B2 + ServeCache |  | ✓ |  |  | ✓ |  |
| B3 + SkillRouter |  |  | ✓ |  | ✓ |  |
| B4 + ArmShield |  |  | ✓ | ✓ | ✓ |  |
| B5 + DataOps（完整） |  |  | ✓ | ✓ | ✓ | ✓ |
| B6 去掉进度/终止头 |  |  | 部分 | ✓ | ✓ | ✓ |
| B7 去掉技能均衡采样 |  |  | ✓ | ✓ | ✓ | 部分 |

**指标：**
- 主指标：32 任务平均成功率；步骤分。
- 分场景：位置/干扰物/背景/未见物品/人为干扰 5 类成功率。
- 分任务：长尾任务（Unlock、PlugInEthernet、PlugCharger、SyringeWaterTransfer、FoldTowel、ArrangeTestTubes 等）成功率；长时程任务（技能数 >5）成功率。
- 过程指标：技能分类准确率/切换 F1、完成检测召回/误报、停滞时间、恢复成功率、夹爪故障检测延迟、护盾干预率、碰撞/安全违规、p50/p99 延迟、chunk 边界 jerk、GPU 利用率。
- 统计：每配置 ≥3 随机种子；配对比较；Wilcoxon/配对 bootstrap；95% CI；内部评测至少 100 episodes/配置（最好 400）以对抗 17% 翻转率；不要用单次 32 任务结果下结论。

**资源与算力估算：**
- 数据：811GB（AV1 解码需支持）；建议只加载所需相机/帧，流式读取；技能标注/增强离线做。
- 训练：7B WAM LoRA 微调建议 8×A100/H100 80GB（视实现/精度）；UnifoLM-VLA-0（7B）类似；若只训练路由/辅助头，1 卡即可。推理：7B BF16 约 16GB+ 权重/激活；8 端口共享 1–2 张 GPU；延迟需实测。
- 工程：本地 N 端口评测桩、日志、监控、回放、延迟注入；2–3 人周。

**12 周路线（示例）：**
- **Week 1–2**：环境/数据管线；复现基线（UnifoLM-VLA/FLUX 子集）；实测推理延迟；搭本地 8 端口 harness；技能词表与自动标注原型；G1 URDF/QP 护盾原型。
- **Week 3–5**：SkillRouter + DataOps 在 8–12 个代表任务上；对比整任务/子任务/oracle；门槛：技能切换 F1 ≥0.80、长时程成功率/步骤分 ≥ 基线 +5pp。
- **Week 6–8**：ArmShield + ServeCache 全 32 任务；门槛：p99 稳定、干预率 <10%、成功率/步骤分不降、安全事件下降；若 joint/ee 某模式明显更好则定稿。
- **Week 9–11**：全量数据训练/微调；P2 时间盒（FedMerge/DreamCheck/ContactSkill 各 1 周）；消融矩阵；失败分析。
- **Week 12**：最终检查（单模型合规、端口/令牌/并发、日志、降级方案）；提交/评测。

**Go/No-Go 门槛：**
- SkillRouter：技能切换 F1 ≥0.80 且长时程任务成功率提升 ≥5pp；否则退回外部 orchestrator。
- ArmShield：干预率 ≤10%、无安全违规、成功率不降；否则放宽/仅保留夹爪检测。
- ServeCache：8 并发下 p99 稳定、无状态泄漏、成功率不降；否则退回同步最小实现。
- P2：任何一项在 1–2 周内无显著增益即砍，不占用 P0 时间。

### 6. 风险矩阵

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| “单模型”规则对 orchestrator/LoRA bank/多头结构的合规风险 | 中高 | 高 | 最终单 checkpoint；任务条件路由在模型内；必要时蒸馏为单一稠密模型；向组委会书面确认 |
| 技能标签噪声/词表覆盖不足 | 中 | 中 | VLM+规则+人工复核；置信度过滤；保留 `other/recover`；分阶段扩展 |
| 路由误判/延迟 | 中 | 中 | 每 K 步运行；置信度阈值；外部 VLM 兜底；缓存；回退整任务 prompt |
| 安全护盾过保守 | 中 | 中 | 软约束/可调 margin；按技能分级；监控干预率；自动放宽 |
| 护盾模型与真机失配 | 中 | 中 | 真机标定；留余量；保守速度/加速度；离线回放验证 |
| RTC 计算开销/并发竞争 | 中 | 中 | 仅边界启用；REMAC 替代；批处理；p99 压测；降级同步 |
| 端口状态泄漏/并发 bug | 中 | 高 | 端口级对象隔离；跨端口注入测试；严格 episode 状态；日志审计 |
| 增强与真实分布失配 | 中 | 中 | 小强度增强；抽检；真机验证；保留原始数据基线 |
| 难例挖掘过拟合 | 中 | 中 | 留出任务/场景；限制权重；交叉验证 |
| FedMerge 不如集中训练 | 高 | 低 | 时间盒；严格对比；无增益即砍 |
| 世界模型幻觉/延迟 | 中 | 中 | latent verifier；关键阶段/K=2；真实观测校准；超预算即砍 |
| 接触原语脆弱/损坏物体 | 中 | 中 | 小步长/限位/退出条件；仅作先验；优先高价值任务 |
| 评测噪声导致假结论 | 高 | 中 | 足够 episodes；进度分；配对统计；多种子；95% CI |
| 硬件故障（夹爪卡死等） | 中 | 高 | 夹爪监控；现场实时可视化；记录日志；向组委会报告重跑（如规则允许） |

### 7. 本轮修剪、下轮计划与开放问题

**保留并转化**：世界模型/动作分块 → IP-7/DreamCheck 与 ServeCache；硬安全门控 → ArmShield；OOD 检测/保守降级 → IP-5 与技能置信度；真机接口/超时兜底 → ServeCache。
**删除**：拓扑导航、伦理知识图谱、谐波选择、语音解释、C15 编号体系（与 UniBot 桌面任务无关）。
**新增**：技能级多任务学习（IP-1）、臂-centric 安全（IP-2）、延迟感知服务（IP-3）、数据引擎（IP-4）、恢复（IP-5）、联邦式任务孤岛聚合（IP-6）。

**下轮计划**：
1. 获取 G1 URDF/关节限位/速度限位，完成 ArmShield QP 原型与离线回放。
2. 实测 FLUX 3 Action / UnifoLM-VLA-0 在本机 GPU 上的微调显存/吞吐与推理 p50/p99；确定 `T_a`/`H_plan`。
3. 实现技能自动标注 v0，统计 32 任务技能分布与长尾；抽查 100 条验证。
4. 搭建本地 8 端口评测桩（含延迟注入、动作校验、状态隔离测试）。
5. 向组委会确认：单模型边界、步骤分公式、N 是否固定为 8、动作 chunk 是否全部执行、是否允许内部多阶段/多模型（orchestrator）。
6. 继续检索官方排行榜/其他队伍复盘，更新头部方案对比。

**开放问题（需确认）**：
- “单一模型”是否允许外部 orchestrator/多个模型协作？是否允许 LoRA bank/多头？最终提交是策略服务，规则如何界定？
- `action_chunk_size` 声明后，评测端是否严格执行完整 `T_a` 步再调用下一次 `get_action`？能否提前中止/返回可变长度？
- 步骤分的归一化与时间惩罚公式？是否按任务/场景加权？
- N 台机器人在正式评测中是否固定为 8？是否每任务 10 次 × 5 场景？人工干扰的具体形式与安全边界？
- 评测端是否提供夹爪力矩/电流？当前观测只有开度，接触检测受限。
- 官方是否允许使用外部数据集/预训练模型（如 FLUX 3 Action 的许可限制）？参赛模型许可要求？

**一句话押注**：当前最值得押注的是 **SkillRouter（技能级多任务学习 + 进度/终止检测）**——把 32 项任务压缩为共享技能词表，并用进度/终止头替代脆弱的 LLM 完成判断，是抬高 30% 天花板最直接的杠杆；ServeCache 与 ArmShield 是它的低成本放大器。
<!-- ARTIFACT:END -->