<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛专项（第 1 轮）

> 灵感词：数字孪生｜边缘计算｜技能学习  
> 检索日期：2026-12-26（下列外部链接均为该日检索/抓取）  
> 轮次说明：状态文件中的旧内容属于「轮足机器人通信延迟」上一课题，不是 UniBot。本轮按用户指正整体重置为 UniBot 世界挑战赛：不沿用旧定义、引理与定理，仅继承三条可迁移方法论——①接口延迟是策略有效性的一部分；②部署前先建可校准、可回放的验证器；③分层动作必须有后置条件/完成判据。创新清单从 UniBot 证据重新生长，并已做本轮第一次修剪。

## 1. 先确认研究对象（防止继续跑偏）

- 用户所说「参加 UniBot」应指**宇树科技 UniBot 世界挑战赛**（<https://unibot.unitree.com/>），真实世界桌面操作 benchmark，不是仿真榜或纯推理榜。官方称 32 项真实桌面操作任务、约 32,000 条遥操演示、169 小时数据（[challenges.html](https://unibot.unitree.com/challenges.html)，检索日期 2026-12-26）。数据集见 [unitreerobotics/unibot-v1-challenge-dataset](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)（检索日期 2026-12-26）。
- 赛制（官方页面 + 提交 README + 第三方实测博客）：**一个模型处理全部 32 项任务**；每任务 10 次 × 180 秒，覆盖 5 类泛化（物体位置、干扰物、背景、未见物体、人工干预）；排名先看平均成功率，再看 partial-progress/步骤分（[TabTabTab 实测博客](https://tabtabtab.ai/blog/unibot-challenge)，2026-12-18，检索日期 2026-12-26；[提交模板 README](https://github.com/unitreerobotics/unibot_submission)，检索日期 2026-12-26）。
- 评测在宇树杭州办公室的真机 G1 上进行；公开实测为 8 台机器人并行、约 4 小时完成；参赛方远程提供推理服务，逐次网络调用被记录（[TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)；[README §6](https://github.com/unitreerobotics/unibot_submission)，检索日期 2026-12-26）。

## 2. 决策相关事实（截至 2026-12-26）

### 2.1 官方榜单：成功率天花板低，前几名差距小

官方 `leaderboard_data.json`（<https://unibot.unitree.com/leaderboard_data.json>，检索日期 2026-12-26）给出 8 个通用模型：

| 排名 | 模型 / 团队 | 平均成功率 | 步骤分 | 平均时长 |
|---|---|---|---:|---:|
| 1 | MolmoAct2 / DexHacker | 29.7% | 39.0 | 44.02 s |
| 2 | WALL-OSS-0.5 / Generalist Robotics | 28.5% | 38.9 | 43.74 s |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | 44.59 s |
| 4 | Spirit-v1.5 / VLAGO | 25.9% | 34.4 | 45.19 s |
| 5 | DM0 / Embodied AI Institute | 23.5% | 31.7 | 45.11 s |
| 6 | PI-0.5 / RoboReasoner | 22.8% | 30.6 | 43.88 s |
| 7 | GigaBrain-0 / xembody | 22.6% | 29.5 | 43.76 s |
| 8 | GR00T N1.5 / Humanoid Dynamics | 20.5% | 28.1 | 44.71 s |

- 没有模型平均成功率超过 30%。按 8 个模型逐任务成功率平均（由同一 JSON 计算，检索日期 2026-12-26）：较难的是 Plug In Ethernet ≈17.7%、Unlock ≈20.1%、Spell robot ≈21.8%、Organize Stationery ≈22.5%、Open Pill Bottle ≈22.7%、Hang the Cup ≈23.0%、Pick Out Battery ≈23.3%、Zip Up ≈23.4%；较高的是 Stack Cups ≈30.3%、Conveyor Food Sorting ≈29.1%、Paper Cup Stacking ≈28.1%、Place Photo Frames ≈28.0%、Store Earphones ≈27.9%。但模型间方差极大：例如 Place Photo Frames 上 DreamZero 为 42.0%、GR00T N1.5 仅 17.57%；Hang the Cup 上 DreamZero 为 38.43%、Spirit-v1.5 仅 9.03%。因此“任务难度”只是粗略分组，接口/部署/数据对齐与模型能力同样关键。
- 步骤分普遍比成功率高约 7–10 分，平均时长约 44 秒（上限 180 秒）：部分完成很重要，且大量失败发生在中段/早段；180 秒内存在重试、恢复与长时探索空间。

### 2.2 数据集与提交接口：规模够，但有三个硬缺口

- **数据规模**：官方页面写约 32,000 条演示/169 小时；对 32 个 `meta/info.json` 逐任务汇总得 **33,276 episodes、18,282,246 frames、30 fps、169.3 小时**（[HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)；示例：[HangCup info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json)，检索日期 2026-12-26）。任务规模 969–1533 episodes，帧数 194,564–1,199,136。
- **时长缺口**：平均 episode 仅 549.4 帧（18.3 秒）；最短任务 HangCup 平均 6.2 秒/段，最长任务 ToolboxStorage 平均 37.6 秒/段。评测则是 180 秒（30 Hz 下约 5,400 步），约为平均训练段的 10 倍、最长任务均值的近 5 倍。训练分布是短成功段，评测分布是长程、可重试、带干扰的闭环；这直接要求技能分段、完成度判断与明确时间预算，而不是整任务端到端硬拟合。
- **接口缺口**：提交模板（[README](https://github.com/unitreerobotics/unibot_submission)、[example_env.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py)，检索日期 2026-12-26）仅提供：
  - 观测：4 路 480×640×3 RGB、`observation.language`（str）、7 个本体键——左右臂各 7、左右 EE 基座姿 6+6、左右夹爪 1+1、`lower_body` 15，共 43 维状态；图像与状态均可由 `obs_delta_indices` 声明时间堆叠，`image_resize` 可缩图。
  - 动作：`joint` 模式 23 维/步（`left_arm` 7 + `right_arm` 7 + `left_gripper` 1 + `right_gripper` 1 + `pivot` 7），或 `ee` 模式 21 维/步（左右 EE 6+6 + 夹爪 1+1 + `pivot` 7）；`action_chunk_size` 在握手时固定为整数 `T_a`，每个动作数组形状必须是 `(T_a, dim)`、float32。
  - 而数据集还记录 torso/d435/腿/腰状态、`action.lower_body` (15)、`base_command` (4)、`gripper_controls` (4) 等推理端拿不到/不能返回的字段；图像键名也不同（数据集 `head_stereo_left/right`、`wrist_left/right`；API `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）。因此必须只用部署可观测子集建模，并先做键映射、单位/归一化、夹爪开合方向（数据集卡片称 Dex1 夹爪 5.5→0.0 为 open→close）与动作语义核对；否则会出现“离线正常、上线静默全错”。数据集的 `camera_params` 给出内参/畸变/外参（见上述 HangCup `info.json`）。
- **交互缺口**：每次 `get_action` 必须带 `meta.token`，metadata 也要 token；`reset()` 在每 episode 开始调用；一个提交须暴露 **N 个连续端口**（从 8765 起，N 由主办方另行公布；公开实测为 8 台）；README 明确允许共享后端但要求并发安全、端口间状态隔离；评测记录每步响应延迟、波动和返回动作的统计规律并可能随成绩展示（[README §4–§6](https://github.com/unitreerobotics/unibot_submission)，检索日期 2026-12-26）。

### 2.3 头部路线与公开实测经验

- 官方前三代表三条路线：**MolmoAct2**（VLM backbone + 连续动作 flow-matching expert；[AllenAI 官方博客](https://allenai.org/blog/molmoact2)）、**WALL-OSS-0.5**（4B，梯度桥接联合预训练；15 真机任务 60.5% 平均进度，[arXiv:2605.30877v2](https://arxiv.org/html/2605.30877v2)）、**DreamZero**（14B 视频扩散 world-action model；[项目页](https://dreamzero0.github.io/)）。检索日期均为 2026-12-26（WALL 数字来自论文摘要，属于另一组任务，不与 UniBot 榜直接可比）。
- 第三方实测 **TabTabTab**（[博客](https://tabtabtab.ai/blog/unibot-challenge)，2026-12-18，检索日期 2026-12-26；**自报结果，未出现在本次抓取的官方 `leaderboard_data.json` 中**）：
  - 最终主策略为 FLUX 3 Action（Black Forest Labs 的 7B world-action model，[模型页](https://bfl.ai/models/flux-3-action)）+ Qwen3.5-9B LoRA 编排器；8 台 G1、阿里云杭州、每 lane 2×H20 策略 + 1×H20 编排器（共 24 H20），策略调用约 1 秒；自报平均进度 52.1、成功率 31.6%。
  - **技能证据**：32 任务时子任务 prompt 明显优于整任务 prompt；ColorArrangement 仿真基准上，Pi0.5 整任务为 0.19 进度、0/100 成功，子任务为 0.76 进度、31/100 成功（均 130k steps）；10 任务时整任务 prompt 不差，任务越多子任务越重要；32 任务 FLUX 用子任务 prompt 在该任务仿真上达到 1.00。
  - **编排证据**：编排器预测下一技能准确率 93.7%，但完成检测初版只有 17%（机器人会保持完成姿态 >1 分钟），最终版本 90%；把 FLUX 的 32 步计划只下发 16 步（缓存剩余 16 步），机器人每 ~0.5 秒再请求，使编排器获得重规划窗口。
  - **负向证据**：最终只用真实数据训练；混入仿真回放把仿真成功率抬到 ~80%，但没迁移到真机；早期多个模型在仿真中 0%，原因是配置/坐标/相机等 setup 问题；真机策略输出方向抖动率 61–69%，遥操数据 <1%，并在宇树遥操代码中找到平滑处理；换一套相机 FOV 后策略几乎不可用；归一化错误会静默毁掉训练；验证 loss 不能可靠选 checkpoint，必须闭环评测；评测中出现夹爪硬件故障（命令闭合但实际不闭合），靠实时监控发现。

## 3. 推导：本轮三条高杠杆主线

1. **数字孪生应该是“可校准部署校验器”，不是合成数据大工厂**。TabTabTab 已说明未校准 sim 数据不迁移真机；而真实链路中未建模的接口映射、归一化、平滑、相机 FOV、夹爪响应正是早期失败根源。因此最高价值是：接口/动作/执行/视觉/时序的**短程部署 twin**，用于回放过滤、在线残差报警、action chunk 校验、checkpoint 选择；训练仍以真实数据为主。
2. **技能学习是 32 任务下证据最强、预测收益最大的模型侧杠杆**。任务越多，整任务语言条件越拥挤；子任务 prompt 在 0→31/100 成功、0.19→0.76 进度上有直接实测。下一步不是手工写 32 套 prompt，而是自动发现跨任务共享技能、单模型技能条件化、显式完成/卡死 critic，并接入 180 秒时间预算与恢复。
3. **边缘计算不是“把 GPU 放近一点”，而是把网络时延、固定 chunk、N 端口并发与可信度记录变成系统约束**。8 路并发、24×H20 的公开开销说明服务层是成本与失败源；`action_chunk_size` 固定、每步时延/波动被记录，要求延迟感知调度、端口状态隔离、缓存/投机下发与可退化回退。

## 4. 创新点清单（v1；已剪枝）

| ID | 优先级 | 名称 | 灵感词 | 核心假设 | 主要依据 | 主要风险 |
|---|---|---|---|---|---|---|
| I1 | P0 | 可校准 G1-Dex1 部署数字孪生 | 数字孪生 | 隐式映射/平滑/相机/夹爪响应可在线下校准与在线监控，减少静默失败 | TabTabTab：sim 不迁移、setup bugs、61–69% 抖动、换 FOV 失效；API/数据键不一致 | 模型失配、虚假安全感、维护成本 |
| I2 | P0 | 自动技能本体 + 技能条件化单策略 | 技能学习 | 32 任务共享原语；自动分段+统一技能条件优于整任务 prompt/逐任务工程 | 32 任务：子任务 0.76 进度/31-of-100 vs 整任务 0.19/0-of-100（Pi0.5 仿真） | 分段噪声、规则对“单模型”的解释 |
| I3 | P0 | 技能编排器 + 完成/卡死 critic + 180s 时间预算 | 技能学习 | “下一步做什么”已有高准确率，瓶颈是何时完成/卡住/重试；显式 critic 与预算控制减少空等 | 编排命名 93.7%；完成检测 17%→90%；机器人曾保持完成姿态 >1 分钟；180s 限制 | 错误传播、假完成、额外延迟 |
| I4 | P0 | 延迟感知边缘分层服务（共享后端 + 投机缓存 + 隔离） | 边缘计算 | 共享权重/连续批处理/半块缓存/量化可在 N 路并发下稳住尾延迟并降低饥饿 | README 允许共享后端但要求并发+隔离；§6 记录延迟与统计异常；实测 2+1 H20/lane、~1s/调用 | 并发串扰、缓存过期、合规/可信度 |
| I5 | P1 | 高功效离线评测与闭环 checkpoint 选择 | 方法论（支撑三线） | 官方 10 runs/task 信号很小；冻结、配对、功效分析可避免追噪声与假 sim 增益 | 自测 flip rate ~17%；20 episodes 可摆动 15 分；验证 loss 不可靠 | 离线-真机相关弱、基准过拟合 |
| I6 | P2（观察） | 技能检索记忆（Retrieval-augmented skills） | 技能学习 | 33k episodes 中可复用的成功技能片段可作为动作/几何先验 | 数据大、技能重复；暂无公开实验证据 | 检索先验错误、延迟、集成复杂 |

### I1 [P0] 可校准 G1-Dex1 部署数字孪生（Deployment Twin）
- **动机**：TabTabTab 的早期 0% 来自仿真/配置 bug；真机存在平滑处理（策略抖动 61–69% vs 遥操 <1%）；换 FOV 即几乎不可用；数据集与提交 API 的键/动作仅部分重叠。而官方 `example_env.py` 只校验键/shape/dtype/token，不模拟动力学、视觉或评测时序；没有部署 twin，归一化/坐标/夹爪错误只能在真机以 0% 暴露。
- **与现有方案差异**：不做合成训练数据工厂（按证据降级），而是四合一**部署链路 twin**：①接口/归一化 twin（数据→API 键映射、堆叠、30 Hz、单位、夹爪方向、观测子集）；②执行 twin（从数据/宇树遥操代码估计 IK/平滑/低增益/夹爪响应，拟合短程前向模型）；③相机/视觉 twin（用 `camera_params` 检查 FOV/畸变/分辨率/颜色/左右目映射，做嵌入或短程视频残差）；④协议 twin（固定 `T_a`、180s、重试、步骤分代理、动作平滑度/工作空间/夹爪跟踪误差）。
- **技术可行性**：高（v1 可不开真机）。33,276 条轨迹与相机参数现成；公开 Unitree G1 遥操代码可交叉验证；在线仅做轻量短程预测/残差监控。全任务视觉物理 twin 成本高，列为可选 v2，不作主线。
- **所需资源**：现有 18.28M 帧数据；1–2 天 8×A100/H100 或更小规模用于拟合/回放；CPU/GPU 回放；1–2 个官方真机 slot 做校准/验证；首轮不必自购机器人。
- **落地步骤**：①对照 `example_env.py` 与 32 个数据集建立键/shape/范围/归一化/夹爪/相机映射表；②拟合短程执行/夹爪/平滑 twin，回放测 1-step/多步误差；③做相机/FOV/颜色/漂移残差检测；④定义离线动作合法性与 checkpoint 排序；⑤接入 I4 在线监控与回退；⑥真机 slot 注入相机偏移/夹爪卡住/错误缩放验证检测与误报。
- **风险**：twin 失配、隐藏评测逻辑、过拟合、告警过多。缓解：只做短程可验证部分；告警只触发“重观/重算/保守动作”，不硬停策略；保留无 twin 对照；用 held-out + 故障注入量化误报/漏报。

### I2 [P0] 自动技能本体 + 技能条件化单策略（Skill-conditioned Policy）
- **动机**：32 任务共享 reach/grasp/lift/place/insert 等原语，但整任务 prompt 同时承载任务、物体、布局、步骤，随任务数变多而拥挤；TabTabTab 在 32 任务下观察到子任务 prompt 从 0/100 提升到 31/100（仿真 ColorArrangement）。人工逐任务写子任务不可扩展。
- **与现有方案差异**：自动从轨迹分段（夹爪、EE/关节运动、视觉变化点）并跨任务聚类成统一技能词表；在**单一 checkpoint** 内通过技能 token/描述条件化（可加共享 adapter，但不按任务换模型）；技能平衡采样与技能对齐 chunk。相比整任务端到端和人工 subtask prompt，更可扩展、数据效率更高且可解释。
- **技术可行性**：高。所有信号来自数据；离线弱标签 + 200 条人工抽检即可；推理只用 API 可见观测 + 技能状态。需避免依赖数据集专有 torso/d435/腿/腰等推理不可见输入。
- **所需资源**：现有 33,276 episodes；分段/聚类 1–2 天 CPU + 少量 GPU；策略训练沿用基线（FLUX/MolmoAct2/WALL-OSS/Pi0.5 之一；8×H100 数天到数周，先短 pilot）；训练/数据加载代码。
- **落地步骤**：①实现自动分段器，人工抽检边界与命名，冻结约 20–40 个技能的本体；②构造 `(obs, language, skill) → action chunk` 数据集并做技能/长度平衡采样；③复现整任务 prompt 基线，再训练技能条件化版（同底座/同数据/同步数）；④做 joint vs ee、chunk 长度消融；⑤冻结离线 benchmark + 官方 slot 评测；⑥向 I3 输出技能状态与序列。
- **风险**：边界噪声、技能粒度过粗/细、罕见技能少、技能 token 泄漏任务、规则对“单模型/多阶段”解释严格、离线收益不迁移真机。缓解：多版边界/人工审计、严格消融、确保单 checkpoint 无任务路由、先小规模验证再放大；规则未确认前不引入独立任务模型。

### I3 [P0] 技能编排器 + 完成/卡死 critic + 180 秒时间预算
- **动机**：TabTabTab 编排器命名下一技能 93.7%，真正难的是何时结束：初版完成判断仅 17%，机器人保持完成姿态 >1 分钟，最终做到 90%。官方每任务 180 秒，错误切换/卡死会损失成功与步骤分；8 路并行时也无人可实时干预。需要轻量、低延迟的 done/stuck 判定与时间预算控制器。
- **与现有方案差异**：不做“LLM 每步思考”（TabTabTab 实测 LLM 思考时间超过 3 分钟，已排除）；改为约 2 Hz 的技能状态机 + 完成/卡死 critic：融合视觉变化、本体运动、夹爪命令-实际差、策略内部进度预测，输出 `{next_skill, p_done, p_stuck, confidence}`，带置信阈值、迟滞与验证窗；结合剩余时间、已完成进度、重试预算决定继续/切换/re-grasp 等技能级恢复，而非整任务重来。
- **技术可行性**：中高。可由自动分段标签训练完成/未完成/卡死样本（卡死样本可由指令-状态差、无视觉变化、重复动作构造）；编排器可用 2–9B VLM LoRA 或轻量时序模型，推理与策略并行/错峰；API 允许在 `get_action` 内计算，但受 180 秒与延迟记录限制。需按 `T_a` 实测服务预算：若 T_a=16（30Hz ≈0.53s），编排器+策略+网络须塞进该窗口或异步/缓存。
- **所需资源**：I2 的技能标签；训练约 1–3 H100 日；部署可用共享主机或 1 张 H20 级 GPU；1–2 个真机 slot 校准阈值与时间预算。
- **落地步骤**：①定义技能状态机与完成/卡死标签；②训练命名 + 完成 critic（可共享视觉 backbone）；③离线测准确率、切换延迟、假完成/假卡死；④实现时间预算（剩余时间、预计时长、重试上限、低时间保护）；⑤消融：无编排器、人工固定步骤、无 critic、完整版；⑥在单任务（如 ColorArrangement）与真机验证后再推全任务。
- **风险**：错误切换、假阳性完成/卡死、延迟抬高、编排器与技能条件策略分布耦合。缓解：阈值 + 迟滞 + 连续验证窗；默认继续；限制重试次数；先离线置信度校准，再真机；确认规则允许轻量编排器作为同一提交策略的一部分。

### I4 [P0] 延迟感知边缘分层服务（双时间尺度 + 共享后端 + 投机缓存 + 隔离）
- **动机**：官方跨网络调用策略，逐次记录延迟、波动与动作统计规律；公开实测 8 台并行、24×H20（每 lane 2 张策略 + 1 张编排器）、每次约 1 秒。重型 VLA/WAM 的响应延迟/饥饿会直接转化为失败与可信度问题；README 允许共享模型，但必须并发安全且端口状态隔离。
- **与现有方案差异**：不是简单多副本，而是：①宏观技能层约 2 Hz，微观动作层每 `T_a` 步一次；②策略生成 H 步计划、`T_a` 固定，首次返回前 `T_a` 步，H>`T_a` 时缓存剩余（如 H=32、T_a=16：机器人每 ~0.5s 请求，第二次可返回缓存后 16 步，同时准备新计划）；若新观测与 twin/缓存预测残差大或编排器切换技能，则立即丢弃缓存重算；③共享权重 + 每端口隔离历史/KV/缓存 + 连续批处理/FP8 量化 + 预热；④按 `T_a/控制频率 ≥ RTT_p95 + 推理 + 余量` 选 T_a/模型/量化；⑤动作安全过滤（NaN/Inf/极值/突变/异常重复）与安全回退。
- **技术可行性**：高。README Approach 2 明确允许共享模型 + 端口转发；本地 `run_client` 可逐端口验证；协议为 msgpack + websockets + numpy。难点是并发工程、固定 T_a 下的缓存重算策略与压测，不需改评测接口。
- **所需资源**：1–2 张 H20/H100 做 pilot（完整部署按压测定容量，不能默认 24 张）；量化/部署栈；监控；负载/故障注入脚本；靠近杭州评测节点的国内区域。
- **落地步骤**：①搭建/复用 `PolicyService` 与 N 端口网关，保证每端口状态、reset 生命周期、缓存互不共享；②`run_client` 做 1→N 路压测（延迟 p50/p95/p99、错误率、超时）；③扫 T_a、H、缓存门控、FP16/FP8 的延迟-精度；④接入 I1 残差门控与 I3 技能切换；⑤注入单 lane 卡住/队列积压/断连/异常动作测试降级；⑥正式评测前 2 小时满载回归并确认暴露端口数恰好等于 N。
- **风险**：端口状态串扰、缓存过期动作、队头阻塞、量化导致动作分布变化、§6 的可信度异常（异常重复/统计不规律动作）、端口数不符。缓解：每端口独立 state dict + reset 清理 + 交叉污染测试；缓存带版本/时间戳/残差门控；deadline-aware 调度 + 独立备份；先 FP16 后 FP8 并检查动作差异；确认 N 后只暴露 N 个端口。

### I5 [P1] 高功效离线评测与闭环 checkpoint 选择
- **动机**：每任务只有 10 次 × 180s；TabTabTab 自测同一 checkpoint 同场景重跑约有 17% 成功/失败翻转，20 episodes 的运气波动可达 15 分，100 episodes 也要约 12 分差才可信；验证 loss 不能可靠选 checkpoint。没有高功效评测，会把噪声当创新或把假 sim 收益带进真机。
- **与现有方案差异**：不做只看 loss/仿真成功率；而是冻结场景集、按 episode/scene 防泄漏切分、配对比较/分层 bootstrap、预注册最小效应量（MDE）与停止规则；用 twin/回放做相对排序，但真机 slot 才作为真实证据；按技能覆盖分层，避免只追易任务。
- **技术可行性**：中高。可基于公开数据/回放 + 校准 twin/仿真搭建；主要降低真机浪费；但离线-真机关联需要真机 slot 校准。
- **所需资源**：离线回放/仿真算力；冻结场景与统计脚本；真机 slot 预算（建议 2–3 次）。
- **落地步骤**：①按场景/任务/泛化轴冻结 train/val/test；②定义 success/step-score 代理与技能完成 F1；③功效分析决定样本量/配对方式；④只对离线超过阈值的候选安排真机；⑤用官方 slot 校准离线-真机相关性；⑥报告每次消融的置信区间和中选 checkpoint。
- **风险**：离线指标失真/过拟合、泄漏、过于保守错失小改进。缓解：冻结版本、预注册、多 seed/分层、只追 ≥5 分级别变化并保留小额探索预算、真机最终裁决。

### I6 [P2｜观察，不进主线] 技能检索记忆
- 从 33k 成功 episodes 检索相似技能片段/末端轨迹作为先验，可能帮助未见物体与人工干扰；但依赖检索准确、增加延迟、与策略条件化集成方式未明且无公开实验证据。本轮不投入重资源：待 I2 技能词表建成后做离线 top-k 检索小 pilot，若能在不微调情况下提升长尾技能再升级。风险：错误先验压过当前感知、检索/内存开销。

### 本轮明确剪掉/降级的方向
- **不做无校准仿真合成数据主线**：TabTabTab 用 sim replay 把仿真成功率抬到 ~80%，但真机不迁移；保留 twin 仅做短程校准/评测/过滤。
- **不做“LLM 每步思考”式 agent**：TabTabTab 发现 LLM 思考时间超过 180 秒，真机不可用；仅保留 ~2 Hz 轻量技能编排器。
- **不做按任务分别训练/按任务路由多模型**：规则要求一个模型处理 32 任务；TabTabTab 的单一提交也是 FLUX 主策略 + 轻量编排器。避免合规风险与破坏泛化；技能条件化限定在单 checkpoint。
- **不先买机器人/建大机群**：公开数据已足够做 twin/技能/评测；TabTabTab 从零到 8 台实际评测用了约 13 周。先用 1–2 个官方 slot 验证，再决定硬件投入。
- **不沿用上一课题的形式化安全证明/20ms 热路径**：UniBot 是网络调用 + chunk + 并发 + 180s 预算问题，不是微秒级控制环安全认证；仅保留“延迟是有效性变量”的思想。
- **不把验证 loss 或单次榜单波动当证据**：按 I5 配对与功效分析，checkpoint 用闭环指标选择。

## 5. 本轮结论（一句话押注）

**若只能押一个创新点，我押「自动技能分解 + 技能完成/卡死 critic + 轻量编排器」：它同时击中 32 任务指令拥挤、长程完成度判定与 180 秒预算这三个主瓶颈，并有公开实测的直接证据；数字孪生做校准护栏、边缘服务做延迟/并发放大器，三者合成 TSE-UB（见产物区）。**

## 6. 主要来源（检索日期：2026-12-26）
- 官方主页：<https://unibot.unitree.com/>；任务页：<https://unibot.unitree.com/challenges.html>；榜单 JSON：<https://unibot.unitree.com/leaderboard_data.json>。
- 提交模板与协议：<https://github.com/unitreerobotics/unibot_submission>；示例校验：<https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py>。官方规则 Feishu 页为 JS 应用壳，正文本轮未成功解析，需下轮核验：<https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh>（英）、<https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh>（中）。
- 数据集集合：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>；示例元信息：<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json>；数据卡：<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup>。
- TabTabTab 实测博客（自报，2026-12-18）：<https://tabtabtab.ai/blog/unibot-challenge>。
- 模型资料：MolmoAct2 <https://allenai.org/blog/molmoact2>；WALL-OSS-0.5 <https://arxiv.org/html/2605.30877v2>；DreamZero <https://dreamzero0.github.io/>；FLUX 3 Action <https://bfl.ai/models/flux-3-action>。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛专项（第 1 轮）

> 检索日期：2026-12-26。本产物给出 **TSE-UB** 方案、接口审计、关键推导、伪代码、实验设计、资源与风险。  
> 证据标注：`[来源]` 公开事实；`[计算]` 本轮基于公开数据/榜单的聚合或推导；`[假设]` 待验证。**本轮没有运行新训练或真机实验，不伪造实验结果**；所有“目标/判据”都是预注册建议，下一轮按此执行并回填结果。

## 0. 总方案：TSE-UB = Twin–Skill–Edge for UniBot

目标：在「单策略处理 32 任务 / 每任务 10 次 × 180s / 真机 N 路并行 / 网络调用 / 延迟与动作统计被记录」约束下，提高平均成功率与步骤分，同时保持延迟稳定与动作统计可信。

| 组件 | 对应创新点 | 角色 | 本轮结论 |
|---|---|---|---|
| Deployment Twin | I1 | 校准 + 安全/异常验证器（不是训练数据主线） | 立即做，作为护栏与离线调试器 |
| Skill-conditioned policy | I2 | 单 checkpoint 主策略：自动技能本体 → 技能条件化 | **最高押注主线之一** |
| Skill orchestrator + critic + time budget | I3 | 2 Hz 技能切换、完成/卡死判定、重试/恢复 | **最高押注主线之一** |
| Edge serving | I4 | 共享后端 + 端口隔离 + 投机缓存 + 量化 + 延迟 SLO | 与服务评测同生共死，必须做 |
| High-power eval | I5 | 冻结 benchmark、配对检验、checkpoint 选择、真机 slot 分配 | 并行做，防止噪声决策 |
| Skill retrieval memory | I6 | 离线观察项；不进入首轮主线 | 暂缓，等技能词表建成后小试 |

在线数据流：

```text
每个机器人端口（评测时 N 个端口：8765 .. 8765+N-1；公开实测 N=8）
  观测 dict（4×RGB 480×640 + 43维state + language + 时间堆叠）
        │
        ▼
  Edge Gateway（按 port 严格隔离 session / history / reset 生命周期）
   ├─ Twin Monitor：接口/归一化检查 · 相机/FOV 残差 · 短程执行/夹爪残差
   ├─ Skill Orchestrator qφ（约 2Hz，仅技能边界/异常触发）：
   │     s_cur → s_next；输出 p_done / p_stuck / confidence；维护 180s 时间预算
   ├─ Skill-conditioned policy πθ（单一 checkpoint）：
   │     输入 (obs, language, skill condition) → H 步计划
   │     只返回前 T_a 步（T_a = metadata.action_chunk_size，握手固定）
   ├─ Plan Cache（双时间尺度）：缓存计划剩余步；残差大/换技能/超时→丢弃重算
   └─ Action Guard：NaN/Inf/范围/clip/跳变/异常重复统计检查 → 安全回退
        │
        ▼
  返回 dict：meta.token + 23维 joint 或 21维 ee 的 (T_a, dim) float32 数组
```

离线数据流：

```text
32 个公共数据集（33,276 episodes / 18.28M frames / 169.3h）
   ├─ 接口映射/归一化审计 ───────────────► norm_spec.json + mapping_spec.json
   ├─ 自动技能分割/聚类/人工抽检 ────────► 技能本体 S、技能标签、完成/卡死标签
   ├─ 真实数据训练（只使用 API 可见观测） ─► πθ（技能条件单策略）
   ├─ 训练说明/标签 ────────────────────► qφ（编排器 + 完成/卡死 critic）
   ├─ 轨迹 + camera_params + 宇树遥操代码 ► Twin v1（短程执行/相机/时序）
   └─ 冻结离线评测集（按 episode/scene 隔离）► 闭环选模 + 真机 slot 验证
```

### 0.1 预注册目标与闸门（建议，下一轮根据实际资源调整）

- 主指标：官方 `avg_success_rate`；次指标：`avg_step_score`；工程与可信度：每步响应延迟/波动、形状/token/NaN 违规数、动作异常统计、端口隔离测试结果。
- 模型侧闸门（进入真机 slot 前）：
  - 自动技能边界在 200 个抽检 episode 上 F1 ≥ 0.80；
  - 完成 critic 在 held-out 上 F1 ≥ 0.85 且假完成率 ≤ 5%；
  - 技能条件化相对整任务 prompt：离线冻结 benchmark 上至少 +10 个进度点（先复现 ColorArrangement 现象）或在配对真机 slot 上平均成功 +3 点/步骤分 +5 分（二选一；实际阈值可按 baseline 方差重算）；
  - Twin 注入异常检测 AUROC ≥ 0.90（FPR ≤ 5%），且在线额外开销 ≤ 0.05 s/调用（[假设] 需实测）。
- 服务侧 SLO 建议：
  - 所有端口 100% 通过 `run_client` 校验（token/shape/dtype/键）；
  - 2 小时 N 路满载压测无状态串扰、无超时错误；
  - 99 分位 RTT + 推理时间 < 可执行 chunk 时长（见 §3.1 的约束；若测量表明评测客户端异步/流水，则按实际调用时序重算）。

## 1. 接口与数据审计（A0，必须先过）

### 1.1 提交契约速查（均来自 README / example_env，检索日期 2026-12-26）

观测（声明在 `metadata.obs_delta_indices` 中；只有声明的键会被发送）：

| 键 | 单帧 shape | dtype | 备注 |
|---|---|---|---|
| `observation.images.cam_left_high` | (480, 640, 3) | uint8 | 高视角左，HWC RGB |
| `observation.images.cam_right_high` | (480, 640, 3) | uint8 | 高视角右 |
| `observation.images.cam_left_wrist` | (480, 640, 3) | uint8 | 左腕 |
| `observation.images.cam_right_wrist` | (480, 640, 3) | uint8 | 右腕 |
| `observation.state.left_arm` / `right_arm` | (7,) | float32 | 左右臂关节 |
| `observation.state.left_ee_pose_gripper_base` / `right_...` | (6,) | float32 | xyz + rpy（基座标） |
| `observation.state.left_gripper` / `right_gripper` | (1,) | float32 | 夹爪开合 |
| `observation.state.lower_body` | (15,) | float32 | 腿+腰本体感知 |
| `observation.language` | 标量 str | str | 每个 episode 固定；无时间轴 |

- 状态总计 7+7+6+6+1+1+15 = **43 维**；观测键共 **12 个**（4 图像 + 7 状态 + language）。
- `obs_delta_indices`：每个键的值是帧偏移列表，从旧到新、全部 ≤0、严格递增；例如 `[-10,-5,-2,0]` 会得到 `(4, ...)` 的堆叠。最后一个偏移若不是 0，客户端收到的是旧帧且会警告——训练/部署务必以 0 结尾；`observation.language` 必须 `[0]`。
- `image_resize`：键→`[height,width]`，键必须同时出现在 `obs_delta_indices`；客户端用 `cv2.resize(frame,(width,height))`；未列出则保持原分辨率。`cv2.resize` 不改变 RGB 通道顺序，但需确认数据/RGB 与 API 的通道一致。
- 动作（每步）：

| 键 | 单帧 shape | 控制空间 | 备注 |
|---|---|---|---|
| `meta.token` | 标量 str | 共用 | 每次响应必须与 metadata.token 匹配 |
| `action.left_gripper` / `right_gripper` | (1,) | 共用 | 夹爪目标命令 |
| `action.pivot` | (7,) | 共用 | 下身/pivot 目标（README；数据集列名为 vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height） |
| `action.left_arm` / `right_arm` | (7,) | joint | 与 ee 互斥 |
| `action.left_ee_pose_gripper_base` / `right_...` | (6,) | ee | 与 joint 互斥 |

- joint 数值维度 **23**（7+7+1+1+7）；ee 数值维度 **21**（6+6+1+1+7）。每个 `action.*` 必须是 `np.ndarray(float32, shape=(T_a, dim))`。
- `metadata` 字段：`control_space`（"joint"/"ee"）、`obs_delta_indices`、`image_resize`、`action_chunk_size`（正整数，握手时固定）、`token`。
- `reset()` 在每个 episode 开始时调用一次；必须清空该端口所有 episode 状态。
- 部署：暴露从 8765 起的 **N 个连续端口**；N 由主办方另行通知，**不要写死 8**；端口背后可共享模型，但要求并发安全与端口间状态隔离。
- 可信度：评测记录每步延迟、延迟波动与返回动作的统计规律；不得出现 NaN/Inf/异常离群/不合规模式（[README §6](https://github.com/unitreerobotics/unibot_submission)，检索日期 2026-12-26）。

### 1.2 数据集 vs API 的对齐缺口（部署前必须逐项验证）

| 项目 | 数据集（LeRobot v3.0） | 提交 API | 行动 |
|---|---|---|---|
| 4 路相机 | `head_stereo_left/right`、`wrist_left/right` | `cam_left_high/right_high/left_wrist/right_wrist` | 写显式映射表并验证左右/镜像/颜色/裁剪；用 `camera_params` 检查 FOV 与畸变 |
| 状态 | 上述 + torso/d435/legs/waist/recomputed_ee_valid 等 | 仅 43 维可部署子集 | 训练时只依赖 API 子集；专有字段只可离线用于辅助分析/蒸馏，线上禁用 |
| 动作 | arms 7+7、grippers 1+1、pivot 7、lower_body 15、legs 6+6、base_command 4、gripper_controls 4、EE 基座/躯干 6×2 等 | joint 23 维或 ee 21 维（含 pivot 7） | 核对 `pivot` 的 7 维语义与 `lower_body` 关系；确认 evaluator 是否内部由 pivot 推下身；不要返回 API 不允许的键 |
| 夹爪 | 数据集卡：Dex1 夹爪范围 5.5→0.0 表示 open→close；有 `gripper_pos` 与 `gripper_controls` | 只收 `action.left/right_gripper`（(1,)） | 实测符号/范围/滞后；归一化记录版本并验证往返误差 |
| 控制频率 | 30 fps | README 未明说执行频率 | **[假设]** 以 30 Hz 为默认做预算；A0 必须确认实际调用/执行频率 |
| 相机参数 | `meta/info.json` 的 `camera_params`：内参、畸变、立体校正 R/T 等 | 只收图像，可 resize | 用内参检查最终 resize 后的有效 FOV；相机偏移检测 |
| 任务↔数据目录 | 32 个 G1_Dex1_* 目录，部分名称与榜单显示名不同（如 HangCup↔Hang the Cup；PourOutMedicine 疑似↔Open Pill Bottle；ArrangePlates 疑似↔Clear Plates；StoreCups/StorePaddle 的显示名待核） | 32 个显示任务名 | 建立并经官方/数据确认的任务映射表；避免把任务配对错导致技能计划错误 |

> A0 交付物：`mapping_spec.md`、`norm_spec.json`、每任务/每维度的 min/max/mean/std 统计、`example_env.py` 通过的端到端自测、以及对 N 与控制频率的确认记录。

### 1.3 动作归一化与 Twin v1（实施要点）

- **归一化必须版本化**：对每维动作分别保存统计量（建议用训练集 q01/q99 或 mean/std；同一规范用于训练与推理）；pivot、夹爪、各臂关节分开；不要对 EE 姿态的角度与 xyz 混用同一尺度。TabTabTab 的教训：错误统计“失败是静默的”。检查方式：对若干真实 episode 做 `norm→denorm` 往返；用原始动作回放确认误差在数值精度内。
- **只使用线上可观测输入**：πθ 训练时禁止把 `state_torso`、`state_d435`、`legs` 等 API 不发送的键作为输入（可作为离线辅助监督，但必须确认 Inference 不依赖它们）。
- **Twin v1 范围**：
  1. 轨迹层：对每个 episode，利用关节/EE/夹爪/动作拟合短程预测器  
     `x̂_{t+k} = f_φ(x_{t-h:t}, a_{t:t+k-1})`，其中 `x` 只取 API 可见本体量（EE 位姿、关节、夹爪）；k=1,3,5,10 步。  
  2. 执行链：用宇树 G1 公开遥操/部署代码帮助确定 IK/平滑/限幅/低增益结构；**具体平滑权重/延迟不从传闻中抄，必须从代码与数据系统辨识**（[假设] 存在可辨识的线性滤波/限幅链，例如一阶/多拍平滑；A0 中核对）。
  3. 相机/视觉：从 `camera_params` 投影验证分辨率和 FOV；对图像嵌入或降采样帧做分布/颜色/模糊/遮挡残差；注入相机偏移/FOV 改变检验敏感性。
  4. 协议/评测代理：若没有高保真桌面物理仿真，离线仅计算**短程**代理指标（1-step 跟踪误差、夹爪跟随误差、关节/工作空间越界、动作平滑度、twin residual）；**不要声称**短程 twin 等于官方成功率。全任务物理/场景 twin 只在有现成仿真资产时做 v2（优先级低于 I2/I3/I5）。
- Twin 监控输出建议：`r_state`, `r_cam`, `r_grip`, `schema_ok`, `action_ok`；触发阈值用 held-out 正常数据的 99 分位校准。触发动作仅限“重算 chunk / 丢弃缓存 / 请求保守动作 / 标记日志”，不直接终止 episode。

## 2. 核心算法与伪代码

### 2.1 自动技能分割与词表构建（I2 数据侧）

```python
# 输入：每个 episode 的 API-visible 状态与动作 (30Hz) + 4 路帧 + language
# 输出：技能标签序列 / 边界 / skill lexicon

def extract_features(ep):
    # 仅使用部署可见量，另加离线视觉嵌入
    x = [ee_L, ee_R, arm_L, arm_R, grip_L_cmd, grip_L_state, grip_R_cmd, grip_R_state]
    x_ds = resample(x, 30 -> 10 Hz)
    dx = finite_diff(x_ds)
    v = small_visual_embedding(downsample_frames(ep, ~2 fps))  # 关键帧
    return concat(norm(x_ds), norm(dx), v_aligned)

def segment_episode(ep):
    f = extract_features(ep)
    # 候选变化点信号：夹爪指令/状态变化、EE/关节速度过零、图像变化/物体运动、动作停顿
    cost = change_point_cost(f, signals=[grip_change, speed_extrema, visual_change])
    bnds = binary_segmentation(cost, min_len=0.3s, penalty=penalty_scale)
    segs = split_episode(ep, bnds)
    return segs

def build_skill_lexicon(all_segs):
    vecs = [skill_embed(seg) for seg in all_segs]
    clusters = cluster(vecs, k_range=range(20, 41))  # 具体 K 由稳定性/覆盖度选
    names = vlm_or_llm_name_clusters(clusters, task_instructions, thumbnails)
    audit_200_segments(names, clusters)  # 人工抽检边界与命名；冻结
    return frozen_lexicon, segment_labels

# 训练样本：seg -> (obs at chunk start, language, skill_id, action chunk)
# 可选：为稀有技能做上采样；但设上限避免过拟合
```

设计注意：
- 技能数量宁少勿多：先 20–40 个动作原语级技能；稀有长尾可合并为 `other`，不要制造数百类。
- 边界主要依据夹爪/末端运动/视觉变化，不用任务名硬切；每个技能段的末端即天然“完成”监督来源。
- 技能标签仅作为**条件**，不替代语言指令；保留任务语言，使策略同时知道任务上下文与当前步骤。
- 所有任务共享同一词表；对三个名称待核数据集，先按显示任务对照表冻结，避免技能计划错配。

### 2.2 技能条件化单策略训练（I2 模型侧）

```python
# πθ 底座候选（本轮预注册两阶段）：
#  主候选：FLUX 3 Action（WAM；有 32 任务真机自报证据，[TabTabTab]）
#  对照：MolmoAct2（官方榜首，VLM+flow expert）或 WALL-OSS-0.5 / Pi0.5（成本低）
# 同一数据、同一步数、同一评估；先用短 pilot（如 5k–20k steps）比闭环指标再定旗舰

def train_policy(base, segments, lexicon):
    π = init_from(base)
    for batch in skill_and_length_balanced_loader(segments):
        obs = stack_api_visible_obs(batch, offsets=metadata_offsets)   # 训练与部署同构
        lang = batch.language_emb
        skill = batch.skill_emb              # 单 checkpoint 的条件（token/描述/共享 adapter）
        cond = fuse(lang, skill)
        a_hat = π(obs, cond)                 # 预测 H 步（H = 原模型 chunk 或 24–48）
        loss = action_loss(a_hat, batch.a[:H])   # 按底座：flow-matching/diffusion/回归
        loss += aux_skill_loss(π, batch)      # 可选：预测当前技能/进度，辅助表征
        update(π)
    # 关键对照：同底座、同数据、同 steps 的整任务语言 prompt 版本
    return π
```

关键消融（必须做，不以 loss 代替）：
- 整任务 prompt（baseline） vs 技能条件化（prompt 或 skill embedding）；
- joint vs ee（README 两种控制空间互斥，选一个写入 metadata）；
- 技能平衡采样 vs 普通采样；固定其他条件，避免把多个改动捆在一起。
- 执行 horizon 由 `T_a` 固定；训练可用 H 产生计划，在线只返回前 T_a。对比不同 T_a（8/16/24/32）与 H 的选择；TabTabTab 实测 Pi0.5 执行 10–16/25 步较优、UniFoLM-VLA 执行全部 25 步，说明最优执行比例依底座而变，必须自己扫。

### 2.3 编排器、完成/卡死 critic 与时间预算（I3）

标签构造：

- 完成 `done=1`：技能段末尾（或其最后 k 帧）；`done=0`：技能段内部；按观察窗口而非单帧预测，减少闪烁。
- 卡死 `stuck=1`：构造/挖掘 — 夹爪指令闭合但实际夹爪几乎不动、EE 速度接近 0 且视觉变化低于阈值持续 Δ 秒、重复动作/命令方向反复但物体无位移、或任务超时前长时间无进展。真实数据中可从异常/停顿片段挖掘，也可在 twin/仿真中注入故障生成（仅用于 critic 训练，作为辅助）。
- 下一技能 `next_skill`：由分段序列构造（第 k 段 → 第 k+1 段）；一个 episode 结束则 `END`。

训练：

```python
def train_orchestrator(π_frozen, segments, lexicon, twin):
    q = load_light_vlm_or_temporal_model()   # 2–9B VLM LoRA 或轻量时序模型
    for batch in episode_window_loader(segments):
        o = recent_obs_windows(batch)         # 含最近视觉 + 本体 + 当前 skill
        next_loss = CE(q.predict_next_skill(o, lang, s_cur), batch.next_skill)
        done_loss = BCE(q.predict_done(o, lang, s_cur), batch.done)
        stuck_loss = BCE(q.predict_stuck(o, lang, s_cur), batch.stuck)
        loss = next_loss + done_loss + stuck_loss   # 可调权重
        update(q)
    # 重要：在训练/验证中让 q 观察 π 实际闭环时的状态分布（而非仅演示帧）
    return q
```

在线循环（`get_action` 内执行；注意一次调用只能拿到当前 obs，技能切换从下一次返回的 chunk 生效）：

```python
def get_action(port, obs):
    st = sessions[port]                        # 严格按 port 隔离
    verify_token_and_schema(obs, st)           # 形状/键/token/数值
    if st.is_new_episode:
        reset_session_state(st)
    R = st.time_budget - (now() - st.episode_t0)
    r = twin.residual(st.history, obs)         # 短程状态/相机/夹爪残差

    # 1) 技能状态机：低频（约2Hz）或异常触发
    if st.should_decide_skill() or r.state > TWIN_REPLAN:
        out = qφ(recent_history(st), obs, st.language, st.skill, remaining=R)
        if out.confidence >= CONF_MIN and out.p_done >= DONE_TAU:
            st.skill = out.next_skill
            st.cache = None                    # 切换技能：丢弃旧计划
        elif out.p_stuck >= STUCK_TAU:
            st.skill = recover_skill(st.skill, R)  # re-grasp/re-place/retry；受重试上限约束
            st.cache = None
        elif R < R_RESERVE and not st.at_last_skill:
            st.skill = best_effort_skill(st, R)  # 低时间保护，避免空等
        # 置信度不足：默认继续当前技能，不切换

    # 2) 双时间尺度动作计划：优先缓存，否则调用策略
    if st.cache is not None and st.cache.len >= T_a and r.total <= TWIN_REPLAN:
        chunk = st.cache.pop(T_a)
    else:
        plan = πθ(stack_obs(st.history, obs, st.offsets), st.language, st.skill)
        chunk = plan[:T_a]
        st.cache = PlanBuffer(plan[T_a:], version=st.version, expiry=now()+CACHE_TTL)
        # 只有 H > T_a 才有缓存；若模型只产 T_a，则缓存为空（等价每调用重算）

    # 3) 动作安全过滤与可信度保护
    chunk = action_guard(chunk, st)            # clip/range/jerk/NaN/重复异常/安全回退
    st.history.append(obs)
    st.step += T_a                             # 记录已下发步数（实际控制频率需核实）
    return {"meta.token": TOKEN, **format_action(chunk, st.control_space)}
```

时序/延迟说明：
- 技能切换只能在 chunk 边界生效；T_a 越小重规划越频繁但服务压力越大。编排器应尽量与策略并行，否则收益会被延迟吃掉（见 §3.1）。
- 缓冲计划的“投机”从下一个请求才可被使用；如果观察与 twin 预测偏差大，必须丢缓存重算。不要把缓存计划当作无条件的未来动作盲执行。
- `reset()` 必须清空 history、cache、skill 状态、时间预算、所有残差统计。

### 2.4 边缘分层服务（I4）

```python
class EdgeServer:
    # 外露恰好 N 个连续端口；N 从官方通知读取，绝不 hard-code
    # 每端口一个轻量 endpoint，请求转发到共享推理后端
    def on_request(self, port, obs):
        sid = (port, episode_id_from_server_state)   # 端口唯一，跨 episode reset
        # 请求进入 deadline-aware 队列；SLO：在下一 chunk 到期前返回
        deadline = arrival + T_a / f_ctrl * SAFETY_FRAC
        # 共享批处理只共享权重/算子，不共享可变状态
        return batch_engine.submit(sid, obs, deadline=deadline)

class BatchEngine:
    def run(self):
        batch = collect_ready(deadline_policy=EDF, max_batch=B)
        # 每个请求带独立 skill/history/cache；模型侧不可有条件地读别的会话
        outs = policy_orchestrator_forward(batch.inputs)   # FP16/FP8（经精度验证）
        deliver_by_deadline(outs)

# 负载测试：用 example/run_client.py 起 N 个客户端，同时 +
# 检查：p50/p95/p99 RTT、超时、wrong token、错误 shape、跨端口状态污染（故意不同输入/不同 seed）
```

工程规则：
- 状态隔离包括：policy 内部的 KV cache / hidden states / action cache / orchestrator history / 当前技能 / episode 计时 / 语言 / 上帧图像；全部以 `port` 为 key，`reset()` 彻底清空。
- 端口数必须精确等于 N；不要多开“备用端口”，不要少开。
- 共享后端可显著省显存，但会增加排队延迟；先测吞吐再决定共享程度。若 p95 不达标，优先级：独立副本/更多副本 > 减小 batch/降级编排器频率 > 量化 > 增大 T_a（牺牲重规划）。
- 量化 (FP8/INT8)：先用 held-out 轨迹比较输出动作差异（逐维 MAE/最大偏差、动作平滑度、离线成功代理），确认可接受再上线；不要只看 loss。
- 动作输出保持自然平滑：避免缓存导致的机械重复、常数段、极端值；统计监控输入/输出分布，确保不触发 README §6 的可信度风险。
- 服务健康与熔断：端口响应超时/异常时用最近安全动作外推 + 限幅兜底，并记录日志；不要返回非法 shape/NaN 或漏 token。

## 3. 关键推导

### 3.1 延迟–chunk 约束（[计算] + [假设]）

设控制频率为 `f_c`（数据为 30 Hz，[假设] 评测同样以 30 Hz 执行）。一个长度 `T_a` 的 action chunk 可覆盖 `T_a / f_c` 秒。若客户端在 chunk 执行完才发起下一次 `get_action` 并阻塞等待响应，则端到端延迟 `D`（含网络、队列、推理、序列化、编排器同步开销）必须满足：

```text
D_p95 + margin  ≤  T_a / f_c
⟺  T_a  ≥  f_c · (D_p95 + margin)
```

示例（假设 f_c=30 Hz，margin=0.1 s）：
- D_p95=0.20 s → T_a ≥ 9 → 选择 16（留 0.33 s 余量）；
- D_p95=0.50 s → T_a ≥ 18 → 选择 24 或 32；
- D_p95=1.00 s → T_a ≥ 33 → 超出常见模型 chunk 范围；若仍用 T_a=16，阻塞模式会每 chunk 饥饿约 0.47 s，必须通过降延迟（更小/量化模型、缓存/异步流水、增加 GPU/减少共享竞争）解决，或接受延迟/降低控制频率（需规则允许且评估实际频率）。

**矛盾/待验证点**：TabTabTab 报告策略调用 ~1 秒、把 FLUX 的 32 步计划只下发 16 步、机器人每 ~0.5 秒请求一次且 FLUX 只每隔一次请求运行（其余由缓存响应）。若请求完全阻塞且 T_a=16@30Hz，延迟 1 秒会超过 0.53 秒 chunk 长度；这与“不卡住”不相容，除非：①实际控制/执行频率低于 30 Hz；②客户端提前/异步发起请求；③“约 1 秒”含排队而实际响应更快；④机器人可在请求期间继续执行上一计划。**必须在 A0/A1 中实测官方（或复刻）客户端的调用时序，不能假设。** 这直接决定 T_a、缓存和共享后端设计。

共享后端容量粗算（[计算]/[假设]）：
- 若 N=8、T_a=16、30 Hz → 每端口 30/16 = 1.875 次/秒，总 15 次/秒；若 T_a=32 → 每端口 30/32 ≈ 0.94 次/秒，总 7.5 次/秒。
- 连续批处理的吞吐必须 ≥ 请求到达率，且满足每请求 deadline；实际吞吐/延迟依赖模型、分辨率、量化、batch 大小。需要在 pilot 中用真实输入压测，不可只按参数量推算。TabTabTab 为 8 路用 24×H20（每路 2 策略 + 1 编排器）说明显存/延迟约束很重；共享后端的收益必须靠同机压测证明。

### 3.2 评测功效与噪声（[计算] + TabTabTab 自测）

- 官方每模型每任务 10 次，32 任务。若粗略把 320 次当作独立 Bernoulli（p≈0.30），平均成功率的标准误约 `sqrt(0.3×0.7/320)=2.56 个百分点`，95% CI 约 ±5.0 个百分点；两个独立模型的差值 SE≈3.6 个百分点。真实评测还有任务难度分层、固定场景、机器人/硬件相关性与只有 10 次/任务，不能假定独立；但结论一致：**前 8 名 1–2 分的差距本身可能不稳**，单次榜单变化不能作为方法结论。
- TabTabTab 在其自建 benchmark 上测得约 17% 的 success/failure 翻转率：20 episodes 的运气波动可达 ~15 分；若用 100 episodes，能在 5% 假阳性/80% 功效下发现的最小差异约 12 分（他们的功效分析，不是官方 10 runs 下的数字）。启示：内部实验必须配对同场景、增加重复/分层，或只追大效应；不要把 1–2 分的真机差异当真。
- **决策规则建议**：离线只用于筛掉明显失败和排序；真机 slot 验证优先看配对差异和置信区间；一个改动若在冻结离线集上达不到预注册阈值，就不花真机 slot。若只能做少量真机 slot，至少保留 baseline 对照和同场景/同批次配对。

### 3.3 时长分布与训练/评测不匹配（[计算]）

- 训练集平均 episode 549.4 帧（18.3 s）；评测上限 180 s ≈ 5,400 帧（30 Hz 假设），是平均训练段的 9.8 倍；最长任务 ToolboxStorage 平均 1,127 帧（37.6 s），仍是 180 s 的约 1/4.8。最短任务 HangCup 平均仅 186.5 帧（6.2 s），180 s 是它的 29 倍。
- 结论：①策略需具备远超演示时长的闭环稳定性；②整任务语言条件需要跨步骤规划；③必须显式使用技能完成判据/时间预算/恢复，否则一旦卡在某步会耗尽 180 s；④训练可考虑**保留长时任务的完整序列**、技能边界对齐的 chunk、以及按技能/任务平衡采样，而不是只按任务样本数平衡（任务 episode 数只差 969–1533，但帧长差约 6 倍）。

### 3.4 数据/接口不一致的风险量化（[假设]，需 A0）

- API 只 43 维状态 + 4 图像 + language；数据集额外状态/动作字段若误用，模型在离线验证中可能因“特权信息”虚高，而真实评测中缺失输入导致分布外退化。
- API 未提供力/触觉；夹爪仅 1 维命令/1 维状态；很多精插/旋转（Plug In Ethernet、Unlock、Pick Out Battery）需要依赖视觉+本体+柔顺/抖动控制，而非力反馈。
- 数据集 `meta/info.json` 的 `camera_params` 与 API 图像键对应关系未明示；必须验证图像是否为同一相机、是否已 rectification、颜色通道是否一致，否则 FOV/立体匹配/视觉编码器会静默失配。

## 4. 实验设计与执行计划

> 以下均为**计划**，本轮无新实验结果。E0/E1 可立即执行；E2–E4 依赖模型 pilot；E5/E6 与服务/eval 基础设施并行。

| ID | 问题/假设 | 设计（对照/样本/指标） | 通过判据 / 决策 |
|---|---|---|---|
| E0 接口与数据审计 | 数据集→API 映射、归一化、单位、夹爪方向、相机/形状是否有坑 | 32 数据集汇总统计；`example_env.py` + `run_client.py` 自测；3 个疑似任务名映射人工核对；runtime schema 检查 | 所有键/shape/dtype/token 校验通过；夹爪/动作范围/上下界 sanity 通过；不确定项有明确 owner；否则不训练正式模型 |
| E1 Twin 校准/异常检测 | 短程 twin 能否检测相机偏移、夹爪卡住、动作缩放、FOV 变化？ | 用 held-out episodes 拟合/评估（按 episode 切分）；注入 5 类扰动；指标：1/3/6-step 误差，AUROC、TPR@FPR=5%、误报/漏报，在线开销 | AUROC ≥0.90 且 FPR≤5% 才启用在线监控；否则仅作离线分析工具，不参与上线门控 |
| E2 技能分割质量 | 自动分段是否稳定且可复现？ | 200 段人工抽检；边界 F1、技能覆盖度、跨任务词表一致性；不同 penalty/频率重复性 | 边界 F1 ≥0.80，覆盖度 ≥95%，稀有技能可合并；否则改特征/阈值并重跑 |
| E3 技能条件化 vs 整任务 prompt | 32 任务下技能条件是否显著优于整任务语言？ | 同底座、同数据、同 steps；先离线冻结 benchmark，再 1 次真机 slot；对照整任务 prompt；可加人工 subtask prompt 参照；指标：进度/成功率/步骤分/技能完成 F1 | 离线复现子任务优势（如 ColorArrangement 进度差 ≥10 点）且至少 1 个真机配对指标改善（建议 +3 成功或 +5 步骤分）才放大训练预算；否则回查条件/分段/底座 |
| E4 编排器 + critic + 时间预算 | 学到的完成/卡死判定是否比“永远继续/固定步骤/无 critic”好？且不过度切换？ | 离线：held-out 技能命名/完成 F1/假切换率/切换延迟；真机（或仿真+少量 slot）：oracle 技能 vs 预测技能；ablation no-orchestrator / no-critic / full；注入夹爪卡住场景模拟；指标：完成 F1、stuck AUPRC、无效等待时间、180s 超时率、成功/步骤分 | 命名准确率≥90%、完成 F1≥0.85、假完成≤5%、误切换不高于 baseline；且真机不劣化；否则只保留“技能命名+固定时长”的弱版本 |
| E5 边缘服务与 chunk 扫描 | 共享后端+缓存能否在目标 N 下稳定满足延迟与状态隔离？ | `run_client` 起 N=1/2/4/8（按通知）压测；T_a∈{8,16,24,32}；H、共享/独立、FP16/FP8；指标：p50/p95/p99、超时、错误、GPU 利用率/显存、动作与 baseline 的差异、跨端口状态污染测试；至少 2h 满载 | 满足 3.1 延迟约束，无错误/串扰，量化后动作差异在可接受范围；否则增加资源或降级设计（增大 T_a 需与重规划需求权衡） |
| E6 离线评测/选模 | 冻结闭环评测能否预测真机？选 checkpoint 是否优于按 loss？ | 按 episode/scene 切分；记录多个 checkpoint 的 loss vs 闭环指标；在官方/办公室真机 slot 选少量配对验证；计算 Spearman、功效/MDE | 明确记录阈值与停止规则；真机选择闭环最佳的 checkpoint；若离线与真机相关性低，则离线只做筛查，不作最终选模依据 |
| E7 端到端真机验证 | TSE-UB 组合是否在真实评测中优于 baseline？ | 理想：baseline vs skill-conditioned vs +orchestrator vs 完整版；至少 baseline vs 完整版；真机 slot 有限时先在单/多代表任务（难插拔+长时）配对，指标：官方 success/step score、延迟与动作统计、故障率 | 达到预注册改善且无延迟/异常动作问题才保留各组件；否则按消融回退到贡献最大的最小组合 |

补充实验：
- **时间预算/恢复**：在仿真或历史轨迹重放中人为缩短剩余时间、注入夹爪故障，测“无预算控制/有预算控制”的成功率/超时率；观察重试是否挤占有效时间。
- **鲁棒性测试**：通过测试时图像扰动（亮度/对比度/裁剪/相机轻微平移/遮挡）验证 twin 监控与策略稳定性（对应 5 类泛化中的背景/干扰/未见物/人工介入）。
- **失败案例库**：每次真机/仿真失败记录并归因到：接口/归一化、相机/视觉、技能边界、完成判定、策略动作、网络/延迟、硬件；下一轮只优先修最高频+最高损失项。

## 5. 资源与时间预算（建议）

### 5.1 数据与算力估算（[计算] 基于公开规模）

- 数据：33,276 episodes / 18,282,246 frames / 169.3h / 32 tasks；4 路 480×640@30fps；无需先采集新数据（TabTabTab 证明真实数据是有效主线）。建议先用关键帧/下采样（如 2–10 Hz）做分段与嵌入，降低 18M 帧的全量 GPU 编码成本。
- 策略训练（[来源：TabTabTab] 量级参考）：32 任务 FLUX 类主训练 128,000 steps，约 21 天在一台 8-GPU 机器上（跨 4 台机器串联），提交 81,000-step checkpoint；每个任务到 87,000 步完成完整 epoch，学习率 107,520 步后 cooldown。我们建议先做固定步数 pilot（例如 5k–20k steps）+ 一个主训练（步数按算力/早期闭环结果决定），不要一开始就承诺完整 128k 步。
- 编排器/critic：2–9B LoRA/轻量时序模型，约 1–3 H100 日量级（本数值为预算估计，[假设]）。
- Twin/回放：拟合与评估 1–2 天 8×A100/H100（或更小）；分段/聚类以 CPU 为主。
- 服务：pilot 建议 1–2 张 H20 级 GPU；完整评测按 N 与压测结果配资源；TabTabTab 8 路用了 24×H20，说明不能按“模型 7B 只占 14GB”来低估服务需求；共享后端/量化的目标就是避免线性堆卡。
- 真机 slot：建议总预算 2–3 次：第一次只做接口/相机/真实时序/快速策略验证；第二次做 E3/E4 的配对 A/B；第三次做端到端确认/微调阈值（若官方允许次数有限，则按 E6 规则合并）。

### 5.2 4 周执行路线（按 2026-12-26 起算，可压缩/拉长）

| 阶段 | 时间 | 重点 | 交付/出口 |
|---|---|---|---|
| W1：接口与基线 | 第 1 周 | A0/E0：规则核验（Feishu/官方）、键映射、归一化、控制频率/N 确认；`run_client` 全通；搭好数据 loader、冻结离线集、Twin v1 雏形；实现整任务 prompt 的短 pilot 基线 | E0 通过；`mapping_spec`/`norm_spec`；基线模型与评测脚本可运行 |
| W2：技能与 Twin | 第 2 周 | E1/E2：分段/词表/人工抽检；训练技能条件化 pilot；Twin 短程校准与异常注入；Edge 服务器共享后端/隔离雏形 | E1 达到 AUROC；E2 达 F1；E3 初版离线结果；Edge N 路延迟曲线 |
| W3：编排与联合消融 | 第 3 周 | E3/E4/E5：编排器+critic 训练；消融；T_a/缓存/量化扫描；E6 checkpoint 选择；冻结模型与提交包 | 技能 vs 整任务、编排器 vs 无编排器的离线结论；满足延迟/隔离 SLO；选定 1–2 个 checkpoint |
| W4：真机 slot 与收敛 | 第 4 周 | E7：真机配对验证（接口/短程/任务），Twin 报警监控；修复最高频失败；写最终提交与回滚包；滚动监控 | 真机数据回填；确定最终配置与下一轮迭代清单；若未达闸门则回退到最小有效组合 |

资源停止规则（避免失控）：
- 若 E3 连续两次不同底座/配置都未显示技能条件化优势 → 暂停扩大训练，回到接口/数据/技能标签排查；不要继续堆 steps。
- 若 E4 编排器不能稳定超过“固定技能计划/无 critic” → 只保留轻编排/命名版本，不加复杂 LLM 推理。
- 若共享后端 E5 不能满足 SLO → 先减 N 密度/增加副本/独立服务，绝不带病上线。
- 若真机 slot 数据表明离线指标与真机无相关 → 立即收紧离线使用范围，更多依赖小步真机配对。

## 6. 风险登记与缓解（高优先级）

| 风险 | 触发/后果 | 可能性 | 缓解/监控 |
|---|---|---|---|
| 接口键/归一化/夹爪符号错误 | 训练正常、上线 0%；动作异常触发可信度 | 高 | E0 逐项核对；versioned norm_spec；真实 episode 往返与回放；运行时 schema/数值检查；先小规模真机 |
| 规则不允许或误解“单模型/编排器/多阶段” | 成绩取消或判违规 | 中 | 下轮优先解析 Feishu 规则/问主办方；单 checkpoint；编排器仅作为同一提交服务内部步骤；避免按任务路由/多模型；保留纯单模型降级方案 |
| 端口并发/状态串扰/缓存过期 | 个别或全部机器人错误动作 | 中高 | 每端口独立 state；reset 测试；缓存带版本/obs 一致性；N 路长时压测；EDF 调度；健康熔断与回退 |
| 延迟/饥饿或性能波动 | 成功率下降、延迟指标难看/可信度受损 | 高 | E5 压测先于真机；按 3.1 公式选 T_a；量化/共享需验证；监控 p95/p99 和 underrun；必要时独立副本 |
| 编排器错误切换/假完成/延迟 | 执行错误技能、空等耗尽 180s | 高 | 置信度+迟滞+验证窗；默认继续；limited retries；oracle/gate 对照；先单任务验证；延迟预算≤chunk |
| 技能标签噪声/粒度错误 | 训练目标混乱、策略退化 | 中 | 200 抽检+边界 F1 门槛；多种子/多阈值稳定性；先粗粒度；稀有合并；人工审计关键任务 |
| Twin 失配/虚假安全感 | 误报引起不必要回退或漏报真故障 | 中 | 只做短程验证；用注入故障校准阈值；告警分级；保留无 twin 对照；不在线直接终止 |
| 离线评测泄漏/过拟合/噪声 | 选错模型、浪费真机 slot、误判创新有效 | 高 | 按场景/episode 冻结切分；配对统计/功效；预注册阈值；真机最终裁决；报告置信区间 |
| 数据/模型过拟合 32 个已知任务 | 5 类泛化失败（干扰/背景/未见物/人） | 中高 | 用原始 5 轴做留出/扰动测试；不要按任务特化；技能共享条件；保留真实随机场景/背景变化 |
| 动作统计异常（§6） | 可信度被质疑/成绩受影响 | 中 | 缓存/量化后动作统计监测；避免机械重复/极端值；动作 guard；记录策略输出分布 |
| 硬件/场景故障（夹爪、相机、道具） | 单次失败/误判策略能力 | 中 | 实时监控（夹爪命令-状态差、相机/FOV、卡死）；准备重试/上报；记录并区分模型失败 vs 硬件（TabTabTab 实测有夹爪故障先例） |
| 算力/工期不足 | 赶不上完整训练/评测 | 中高 | 先短 pilot + 最小可提交版本；停止规则；共享后端省资源；单模型主策略，避免多线并行；W1 先打通全链路 |
| 规则/官方细节变化（N、频率、评分、时间） | 部署参数错/预算错 | 中 | A0 以 README+官方通知为准；可配置 N/端口/延迟参数；保留 1 周缓冲；不写死 N=8/30Hz |

## 7. 本轮未解问题 / 下一轮优先清单

**P0（不解决就不能进入正式训练/上线）**
1. 规则原文核验：Feishu 两份规则文档需用浏览器/主办方渠道获取正文；确认：单一模型定义（允许轻量编排器/多阶段服务吗？是否禁止按任务路由/外部 API/人工介入？）、N 值、端口绑定/超时、控制频率与客户端是否阻塞调用、action_chunk_size 是否可任意选（握手固定）、失败重试/评分细则、是否允许缓存/异步。
2. 接口与数据映射：确认 4 路相机映射、左右/颜色/校正；确认 `pivot` 7 维语义与 `lower_body` 15 维关系、EE/joint 动作相对/绝对、夹爪范围和单位、归一化基准；核对 3 个疑似任务名映射（Open Pill Bottle、Clear Plates、Stack Cups）。
3. 真实调用时序实测：本地 `run_client`/官方客户端是否等待；T_a 与延迟预算；README 的 `PolicyService`/`RemotePolicy` 源码（此前 GitHub API 限流，改用 raw 文件路径或浅克隆拉取）。

**P1（决定技术路线与资源）**
4. 底座选择短 pilot：FLUX 3 Action vs MolmoAct2（可选 WALL-OSS-0.5/Pi0.5），同数据同预算看闭环代理与真机最少样本；确定 joint/ee 控制空间与 T_a/H。
5. 分段/技能词表 v0：在 32 数据集上跑统计与聚类，抽检 200 段；形成技能本体与任务-技能序列模板（模板需自动对齐而非拍脑袋）。
6. Twin v1 与冻结评测集：E0/E1/E2 先跑；给出误报/漏报和真实耗时；确认离线-真机相关性校准方案。
7. Edge v0：用 `run_client` 做 N 路/共享/缓存/量化压力测试；拿到真实 GPU 资源上的 p95/显存曲线；据此修正 §3.1 预算。

**P2（下一轮观察/迭代，不本轮投入）**
8. 技能检索记忆 pilot（待技能词表完成）。
9. 仿真场景 twin v2 / 更丰富 5 类泛化场景（仅有现成仿真资产且证明真机相关后）。
10. 数学化/系统化安全壳（例如动作管/可达集）只用于动作过滤层，不写大理论，不影响主线。

## 8. 附录：32 个数据集逐任务统计（[计算]，HF `meta/info.json` 汇总，检索日期 2026-12-26）

汇总：**32 个数据集，33,276 episodes，18,282,246 frames，30 fps，169.3 小时；平均 episode 549.4 帧（18.3 s）；最短/最长任务均值见下。**

| 数据集（G1_Dex1_*） | episodes | frames | 帧/回合 | 时长(h) |
|---|---:|---:|---:|---:|
| PaperCupStacking | 969 | 402,646 | 415.5 | 3.73 |
| Unlock | 970 | 420,522 | 433.5 | 3.89 |
| StackBowls | 979 | 295,609 | 301.9 | 2.74 |
| PourOutMedicine | 979 | 640,970 | 654.7 | 5.93 |
| StoreEarphones | 982 | 709,077 | 722.1 | 6.57 |
| PickOutBatteries | 993 | 479,925 | 483.3 | 4.44 |
| ArrangeTestTubes | 1004 | 535,169 | 533.0 | 4.96 |
| ZipUp | 1006 | 426,552 | 424.0 | 3.95 |
| PlugInEthernet | 1009 | 496,037 | 491.6 | 4.59 |
| PackPhone | 1016 | 888,914 | 874.9 | 8.23 |
| SpellRobot | 1018 | 951,972 | 935.1 | 8.81 |
| PlugCharger | 1022 | 463,451 | 453.5 | 4.29 |
| OrganizePencilCase | 1024 | 630,494 | 615.7 | 5.84 |
| StoreCups | 1025 | 609,391 | 594.5 | 5.64 |
| DisconnectEthernet | 1025 | 323,878 | 316.0 | 3.00 |
| RemovePinnedNote | 1026 | 602,619 | 587.3 | 5.58 |
| OrganizeBookshelf | 1027 | 316,651 | 308.3 | 2.93 |
| OrganizeStationery | 1028 | 738,414 | 718.3 | 6.84 |
| OrganizeTools | 1032 | 774,261 | 750.3 | 7.17 |
| FruitSorting | 1032 | 330,023 | 319.8 | 3.06 |
| SyringeWaterTransfer | 1034 | 474,353 | 458.8 | 4.39 |
| PlacePhotoFrame | 1041 | 348,459 | 334.7 | 3.23 |
| HangCup | 1043 | 194,564 | 186.5 | 1.80 |
| StorePaddle | 1047 | 1,072,466 | 1024.3 | 9.93 |
| ConveyorSorting | 1049 | 383,721 | 365.8 | 3.55 |
| FruitCollection | 1050 | 340,701 | 324.5 | 3.15 |
| FoldTowel | 1053 | 814,363 | 773.4 | 7.54 |
| PackDoll | 1060 | 624,447 | 589.1 | 5.78 |
| ToolboxStorage | 1064 | 1,199,136 | 1127.0 | 11.10 |
| PackBag | 1067 | 483,831 | 453.4 | 4.48 |
| ArrangePlates | 1069 | 683,859 | 639.7 | 6.33 |
| ColorArrangement | 1533 | 625,771 | 408.2 | 5.79 |

数据来源：对 32 个 `https://huggingface.co/datasets/unitreerobotics/<repo>/raw/main/meta/info.json` 的汇总，检索日期 2026-12-26（集合页：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>）。本表为公开数据处理结果，不是新实验。

## 9. 本产物结论

**本轮最值得押注的是 I2+I3（自动技能分解 + 完成/卡死 critic + 轻量编排器）**：它直接对应 32 任务指令拥挤、长程完成度判断与 180 秒预算三个可量化瓶颈，并且有公开仿真/真机实践证据；I1（可校准部署 twin）与 I4（延迟感知边缘服务）作为护栏和放大器并行推进，I5 为所有决策提供统计裁判。下一轮先完成 P0（规则、接口映射、客户端时序），再以短 pilot 验证技能条件化、编排器与边缘服务是否达到预注册闸门，再决定是否投入完整规模训练与真机 slot。
<!-- ARTIFACT:END -->