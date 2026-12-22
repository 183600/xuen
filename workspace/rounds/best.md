# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：低延迟推理 / 商业模式 / 技能学习）

> 检索日期：2026-12-22。目标赛事：Unitree **UniBot World Challenge（UniBot-V1，G1 桌面泛化操作）**。本轮关键进展：找到强队 **TabTabTab** 的完整复盘（2026-12-18），拿到接近头部水平的真实系统证据（自报 31.6% 成功率 / 52.1 步骤分），并据此把上一版 RAPID-OP 从“五模块大而全”修剪为“技能为中心、延迟/成本可算账”的 **RAPID-SKILL v2**。

## 一、本轮核实到的关键事实

### 1.1 官方与接口

- 官方挑战页：32 项真实桌面任务，32,000 演示 / 169 小时，5 类泛化（位置变化、干扰物、背景差异、未见物体、人为干扰），通才赛道单模型，按平均成功率与步骤分排名，选手自部署模型、官方远程接入（https://unibot.unitree.com/challenges.html，检索 2026-12-22）。排行榜与 Runs 页截至检索日仍显示 “Coming Soon”（https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html），因此不引用任何官方榜单名次。
- 提交接口（https://github.com/unitreerobotics/unibot_submission，检索 2026-12-22）：一个 policy 类暴露 `metadata` / `get_action(obs)` / `reset()`；`metadata` 固定声明 `control_space`、`obs_delta_indices`、`image_resize`、`action_chunk_size`、`token`；观测为 4 路相机 + 双臂/夹爪/下肢/EE + 语言；动作以 chunk 返回；N 台机器人需要 N 个连续端口（8765 起）；多端口并发必须状态隔离；官方记录每步响应延迟及其波动、动作统计规律，作为结果可信度的一部分。
- 逐任务 rubric 公开：如 T01 挂杯子 = 抓杯把 50 + 挂到标记位 50；T16 叠毛巾 = 5×20；T26 插网线 = 抓网线 30 + 抓网口 30 + 插入 40；`generalization` 字段包含“把叠完的毛巾翻开”“把网线移开”“把插口移开”“缺少红色杯子和塑料架子”等（https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json、/fold_towel/info.json、/plug_in_ethernet/info.json，检索 2026-12-22）。
- 数据集：HF collection 共 32 个 repo，约 169 小时 / 33,276 episodes，4 相机 30fps 640×480，LeRobot v3，Apache-2.0（https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://kineticblocks.com/open-data/unitree-unibot-v1-challenge，检索 2026-12-22）。
- 同源基线 UnifoLM-WLA-1.0：6B，约 2500 小时真机数据，64 任务，30 步动作块、4 步去噪，24GB 单卡可微调/LoRA（https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base，检索 2026-12-22）。

### 1.2 头部强队的真实系统证据：TabTabTab（自报，非官方榜单）

- 结果：2026-10-23 在杭州用 8 台 G1 并行约 4 小时，自报平均步骤分 **52.1**、平均成功率 **31.6%**，19/32 任务至少成功一次（https://tabtabtab.ai/blog/unibot-challenge，2026-12-18；检索 2026-12-22）。这与“头部成功率仍在 30% 左右”的判断一致，但注意是团队自报，官方榜单尚未发布。
- 规则理解：单模型处理全部 32 任务；每任务 10 次、每次 180 秒，覆盖 5 类泛化；先按平均成功率、再按部分进度分排名（同上）。
- 模型：主模型是 **FLUX 3 Action**（Black Forest Labs 的 world action model，WAM，2026-10 开源权重），也试过 Pi0.5、UnifoLM-VLA、GR00T-N1.7；agentic LLM 因思考时间太长、3 分钟跑不完而被放弃（同上）。
- 关键发现 1（技能提示）：32 任务下，整任务 prompt 的 Pi0.5 在仿真 ColorArrangement 只有 **0.19 progress / 0/100 成功**；改成子任务 prompt 后 **0.76 progress / 31/100 成功**；32 任务 FLUX 用子任务 prompt 在 ColorArrangement 达到 1.00（同上）。
- 关键发现 2（终止检测）：独立训练的 Qwen3.5-9B LoRA orchestrator 每 16 个控制 tick（约 0.5s）看相机选下一步，选对下一步 **93.7%**；但“判断当前步已完成、该切下一步”早期只有 **17%**，最终版 **90%**（同上）。这是公开材料里最明确的瓶颈。
- 关键发现 3（延迟/服务）：FLUX 一次规划 32 步（约 1 秒），但告诉评测器服务 16 步，于是机器人每 0.5 秒再问一次；FLUX 每两次请求才真正跑一次，其余用缓存计划；8 台机器人每台 2 张 H20 跑 policy + 1 张 H20 跑 orchestrator，共 24 张 H20，一次 policy 调用端到端约 1 秒（同上）。
- 关键发现 4（数据与 sim2real）：最终只用真机演示训练；仿真 replay 能把仿真成功率抬到约 80%，但真机没有对应收益；原计划的 32 任务仿真数据 + RL 被放弃；32 任务 FLUX 训练 128k steps，约 21 天 / 8 卡（同上）。
- 关键发现 5（工程与感知）：他们自己 G1 的相机 FOV 与杭州评测机不同，policy 几乎不可用；道具差异大多能泛化，书架尺寸差异会影响成绩；真实机器人会平滑指令，policy 指令反向率 61–69%，而人类遥操作 <1%；评测日通过 live monitor 发现右夹爪“命令闭合但观测不动”的硬件故障，报给主办方修复重跑（同上）。
- 关键发现 6（测量噪声）：同一 checkpoint 同一场景重跑，约 **17%** 场景会在成功/失败间翻转；100 episodes 只能可靠分辨约 12 个百分点的差异，400 episodes 才能分辨约 6 个百分点（同上）。

### 1.3 低延迟推理相关工作（方法借鉴）

- Real-Time Chunking（RTC，pi0.5）：异步执行动作块、冻结已确定前缀并对剩余部分 inpainting，无需重训（https://www.pi.website/research/real_time_chunking ；arXiv:2506.07339）。
- REMAC（ICLR 2026）：masked action chunking + prefix-preserved sampling，缓解异步推理下计划与执行不匹配（https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf）。
- AAC（CVPR 2026）：用动作熵动态决定 chunk 长度（https://openaccess.thecvf.com/content/CVPR2026/papers/Liang_Adaptive_Action_Chunking_at_Inference-time_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf）。
- RACE（ICLR 2026）：按机器人物理极限重定时动作块 + 测试时搜索（https://proceedings.iclr.cc/paper_files/paper/2026/file/fab80bb9d97e9b9ff5c19f91f72838c6-Paper-Conference.pdf）。
- PTS（arXiv:2611.01390）：训练-free 的 path-preserving time scaling，解耦路径与时间（https://arxiv.org/html/2611.01390v1）。
- ChunkAct（arXiv:2610.18874）：把多个 primitive 组成一个 chunk，planner 只在 chunk 级调用（https://arxiv.org/html/2610.18874v1）。
- OpenWAM（2026-09，Apache-2.0）：开放 WAM 基础设施与 α 基座，约 6400 小时数据，真机双臂榜单强（二手报道：https://www.aiman.world/blog/open-source-robot-track-2026-09-22 ；仓库：https://github.com/OpenWAM-Official/OpenWAM，检索 2026-12-22）。

## 二、头部方案画像与瓶颈

TabTabTab 的系统可概括为：**WAM 主策略 + 9B VLM 子任务 orchestrator + 子任务 prompt + 固定 16 步服务/32 步计划的缓存技巧 + 纯真机数据 + 重服务**。它证明了：

1. **子任务/技能粒度是 32 任务泛化的关键**：整任务 prompt 在 32 任务下崩溃，子任务 prompt 大幅提升；任务之间共享“伸手—抓—抬—放—插—拧—拉—倒—折”等技能。
2. **“知道什么时候做完”比“知道下一步做什么”更难**：orchestrator 选步 93.7%，但终止检测早期 17%、最终 90%。这正是进度/终止估计的空白。
3. **延迟与成本是硬约束**：1 秒级 policy 调用、3 张 GPU/机器人、180 秒 episode；agentic LLM 直接不可行；官方还记录延迟波动与动作规律性。
4. **纯真机数据 + 强预训练模型 + 大规模训练仍是当前最强组合**：仿真数据在仿真里有效、真机不迁移；RL 计划被放弃。
5. **感知/接口/硬件细节能一票否决**：相机 FOV 不匹配、prompt/相机布局不一致、归一化统计错误、夹爪故障都会让模型“看起来像 0 分”。

由此得到五个可攻击的缺口：

- **G1 技能终止/进度估计**：把 52.1 进度转成更多 31.6% 成功；
- **G2 延迟/成本**：在 180 秒内做更多有效尝试/恢复，并降低 GPU/机器人；
- **G3 技能共享与技能级训练**：把 32 任务压成约 12 个共享技能，提高低数据任务与泛化；
- **G4 真机失败恢复与故障监控**：人类回滚、夹爪故障、卡住；
- **G5 感知/接口鲁棒性**：相机 FOV、背景、未见物体、归一化/动作平滑。

## 三、灵感词映射

### 低延迟推理 → Skill-Level Speculative Serving（LSS）

不把“低延迟”理解为单纯量化/蒸馏，而是**技能级缓存 + 级联 + 投机执行 + 截止时间调度**：

- 慢 WAM 只在技能边界、OOD、停滞时调用；技能内部用缓存 chunk / 快控制器执行；
- 固定 `metadata` 的 `action_chunk_size`（如 16）作为服务粒度，内部规划更长（如 32），每两次请求跑一次慢模型，其余返回缓存切片（TabTabTab 已验证此技巧）；
- 用技能进度头替代 0.5s 一次的 9B VLM 终止判断，把慢调用从“每 0.5s”降到“技能边界/异常”；
- 目标：慢调用次数 -50%，p95 稳定，GPU/机器人从 3 张降到 ≤1 张；官方延迟/动作规律性指标不能因缓存/级联变差。

### 商业模式 → 技能资产与单位经济

- 把 32 任务拆成共享技能库，每个技能带前置条件、终止谓词、恢复技能、动作块长度与控制器模式；技能是可复用资产，跨任务、跨物体、未来跨本体复用。
- 用 **GPU-seconds/episode、success per GPU-hour、$ per 100 episodes** 作为一等指标；TabTabTab 式 8 机器人 24 张 H20 是“能打比赛”的成本，不是“能部署”的成本；RAPID-SKILL 用缓存/级联/蒸馏把成本压到可部署区间。
- 开放核心：开源技能标注/SkillGraph 与评测 harness，保留技能进度头、orchestrator、serving gateway 作为差异化；数据飞轮来自真机失败/恢复日志与主动学习。
- UniBot 本身是宇树从硬件走向“硬件+数据+评测平台”的生态动作（媒体分析，见来源），参赛方案的“可部署成本”与“技能复用”正好契合平台逻辑。

### 技能学习 → Rubric-Derived Skill Taxonomy + Skill Progress/Termination + Joint Training

- 官方 `score_steps` 就是免费的技能分解：32 任务 × 2–5 步 ≈ 100 个子目标，可聚成约 12 个规范技能。
- 训练 **技能条件策略**（技能 token + 参数，而非整任务句），做 **技能均衡采样**、**技能级课程**、**技能级损失权重**；不是按任务微调后拼起来，而是一个共享技能模型。
- 训练 **技能进度/终止头 SPT**，输出当前技能完成概率、边界、rubric 进度、停滞/回滚分数；直接补上 TabTabTab 的 17%→90% 缺口。
- **联合训练**技能选择器与策略（共享表征/交替更新/DAgger），而不是像 TabTabTab 那样分开训 9B VLM；可把 9B 教师蒸馏到 1–3B 或共享骨干。
- **恢复技能**：re-grasp / re-align / re-insert / re-open / yield；用真机失败数据而非仿真恢复数据。

## 四、对上一版 RAPID-OP 的修剪与深化

| 上一版 | 本轮处理 | 理由 |
|---|---|---|
| RPD（rubric 进度 critic） | **保留并升级为 SPT**（技能进度+终止+回滚+校准） | TabTabTab 的终止检测瓶颈直接验证；技能粒度比任务粒度更可用 |
| RDE（3DGS/仿真恢复数据引擎） | **降级/裁剪**：不再作为核心；改为“真机失败恢复飞轮 + sim 仅做压力测试/评测” | TabTabTab 仿真数据真机不迁移、最终纯真机；3DGS 成本高、gap 大 |
| LADS（双系统+投机块） | **保留并升级为 LSS**：技能级缓存、级联、固定 T_a/内部长计划、截止时间调度、成本模型 | 1s 调用、3 GPU/机器人、16/32 缓存技巧是现成证据；低延迟是硬约束 |
| VAMC（valence/arousal 元控制） | **保留但重构为预算/元控制器**：状态加入剩余时间、慢调用预算、GPU 成本；目标改为成功率优先、步骤分次之 | 排名先成功率后步骤分；180 秒预算；避免“保分”过度保守 |
| TTC-H（测试时校准+开放词表+primitive） | **收窄为 PCG**：相机 FOV/色彩/背景规范化 + 技能参数 grounding；开放词表不是核心 | TabTabTab 的 FOV 不匹配一票否决；道具差异大多可泛化；未见物体仍需 grounding |
| “先赢步骤分，再赢成功率” | **修正为“成功率优先，步骤分作为密集信号与 tiebreaker”** | 排名规则是成功率优先；52.1 进度说明有大量“差一点成功”，应把进度转成成功，而不是只刷部分分 |
| 新增 | SKT 技能分类/共享库；JSP 联合训练；SBD 技能均衡课程；RFR 故障/恢复；EVA 评测功效分析 | 来自本轮证据与三个灵感词 |

## 五、创新点清单（摘要；完整字段见产物区）

- **I1 SKT（P0）技能分类与共享技能库**：解析 32 个 rubric → 约 12 个技能 token + 参数 schema；建 UniBot SkillGraph；技能级数据统计与采样。差异：把“子任务 prompt”从自然语言提升为可执行技能结构；可行性高；风险是 rubric 歧义与技能边界。
- **I2 SPT（P0）技能进度与终止头**：轻量时序模型（冻结 DINOv2/SigLIP + 时序 Transformer）输出完成/边界/进度/回滚/停滞；共形校准 + 滞回；10–50M、<20ms。差异：替代/补充 9B VLM 每 0.5s 的终止判断；直接打 TabTabTab 17%→90% 的痛点。风险是伪标签噪声与 OOD。
- **I3 LSS（P0）延迟/成本感知的技能服务**：技能级缓存 + 投机执行 + 级联 + 固定 T_a/长计划 + deadline 调度 + p95/动作规律性监控；目标慢调用 -50%、GPU/机器人 ≤1。风险是缓存失效、级联抖动、官方可信度。
- **I4 JSP（P1）技能选择器-策略联合训练**：共享骨干/教师蒸馏/DAgger；技能级信用分配；可选技能级 RL。差异：TabTabTab 明确说 orchestrator 与 policy 应联合训练；风险是复合误差与不稳定。
- **I5 RFR（P1）真机失败恢复与故障监控**：命令-观测夹爪/跟踪误差/动作反向率/停滞检测；re-grasp/re-align/re-insert/yield 恢复技能；真机失败日志飞轮。差异：不用仿真恢复；直接针对人类回滚与硬件故障。
- **I6 SBD（P1）技能均衡数据课程**：按技能而非任务采样（sqrt/温度），稀有技能上采样，rubric 权重加权；技能级课程（先抓放，后插入/旋转/折叠）。低风险、高性价比。
- **I7 PCG（P2）感知规范化与技能 grounding**：FOV 检查/裁剪、色彩/背景归一化、腕部裁剪、开放词表定位技能对象/部件、缺失物体检测。风险是检测器延迟与规则。
- **I8 EVA（P2）评测 harness 与功效分析**：100 episodes 基准、配对种子、技能级指标、17% flip 校正、失败分类；不是提交功能，但决定研究迭代效率。
- **I9 ASA（P2）动作平滑/执行器感知**（可并入 RFR/接口）：反向率惩罚、低通/时序集成、真实机器人平滑建模；快速见效。

## 六、本轮一句话下注

**押注：把官方 rubric 变成“共享技能词表 + 轻量技能进度/终止头”，让慢 WAM 只在技能边界调用、技能内用缓存/快控制器闭环，把 TabTabTab 式 52.1 进度里“已完成但没切步/没恢复”的损耗转成成功率，同时把 3 GPU/机器人压到 ≤1 GPU/机器人；这是同时命中低延迟、技能学习和可部署单位经济的一个点。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# RAPID-SKILL v2: 技能中心、Rubric 感知、延迟与成本可算账的 UniBot-V1 通用操作方案

> 检索日期：2026-12-22。基于 v1 RAPID-OP 迭代：保留并深化 RPD/LADS/VAMC/TTC-H，裁剪 RDE，新增技能分类、联合训练、技能均衡课程与真机失败恢复。所有外部信息见文末来源。

## 0. 本轮更新摘要（v1 → v2）

| 维度 | v1 | v2（本轮） | 依据 |
|---|---|---|---|
| 核心组织 | 任务级 rubric 进度 critic | **技能级进度/终止头 SPT** + **共享技能库 SKT** | TabTabTab 公开复盘：32 任务下整任务 prompt 0.19 progress / 0% 成功，子任务 prompt 0.76 / 31%；orchestrator 终止检测早期 17%→最终 90%（2026-12-18） |
| 恢复数据 | 3DGS/仿真恢复数据引擎 RDE | **真机失败恢复飞轮 RFR**；sim 仅做压力测试/评测 | TabTabTab：sim 数据在 sim 约 80% 成功但真机无收益，最终纯真机、放弃 sim+RL |
| 延迟 | 双系统 + 投机块 | **技能级缓存/级联/固定 T_a + 长计划 + deadline 调度 LSS** | TabTabTab：1s policy 调用、8 机器人 24 张 H20、32 步计划按 16 步服务、缓存隔次调用 |
| 目标顺序 | “先赢步骤分，再赢成功率” | **成功率优先，步骤分作为密集信号与 tiebreaker** | TabTabTab：排名先平均成功率、再部分进度分；52.1 进度 vs 31.6% 成功说明“差一点成功”空间大 |
| 元控制 | valence/arousal | **预算/元控制器**：剩余时间、慢调用预算、GPU 成本、失败风险 | 180s episode、官方记录延迟波动与动作规律性 |
| 感知 | 开放词表 grounding 为核心 | **PCG 收窄**：相机 FOV/色彩/背景规范化 + 技能参数 grounding | TabTabTab：相机 FOV 不匹配使 policy 几乎不可用；道具差异大多可泛化 |
| 新增 | — | SKT、JSP、SBD、RFR、EVA、ASA | 灵感词：低延迟推理 / 商业模式 / 技能学习 |

**一句话**：v2 不再试图“用更大模型直接吃掉 32 任务”，而是把 32 任务拆成约 12 个共享技能，用轻量技能进度/终止头把慢 WAM 的调用压到技能边界，用缓存/级联/蒸馏把延迟与 GPU 成本压到可部署区间，再用真机失败恢复与技能均衡训练把“部分进度”转成“整任务成功”。

## 1. 问题定义、排名与目标

### 1.1 任务、rubric 与排名

设任务集 $\mathcal T=\{\tau_i\}_{i=1}^{32}$，任务 $i$ 的指令为 $l_i$，官方 rubric 为

$$
\mathcal G_i=\{(g_{i,k},w_{i,k})\}_{k=1}^{K_i},\qquad \sum_{k=1}^{K_i}w_{i,k}=100,
$$

其中 $g_{i,k}$ 是子目标，$w_{i,k}$ 是分值。评测结束时：

$$
S_{\text{step}}(i)=\sum_{k=1}^{K_i}w_{i,k}\,\mathbf 1[g_{i,k}\ \text{achieved}],\qquad
S_{\text{succ}}(i)=\prod_{k=1}^{K_i}\mathbf 1[g_{i,k}\ \text{achieved}].
$$

排名规则（据 TabTabTab 对规则的理解，官方手册待核验）：**先按平均成功率，再按平均部分进度分**。因此目标是字典序优化：

$$
\max\ \mathbb E[S_{\text{succ}}]\quad \text{subject to}\quad \max\ \mathbb E[S_{\text{step}}]\ \text{as tiebreaker},
$$

训练时用可微代理：令 $p_{i,k}=q_\phi(g_{i,k}\mid o_t,l)$ 为 SPT 估计的子目标完成概率，则

$$
\hat P_{\text{succ}}(t)=\prod_{k\in \text{remaining}}p_{i,k},\qquad
\hat S_{\text{step}}(t)=\sum_k w_{i,k}p_{i,k},
$$

以 $\hat P_{\text{succ}}$ 为主目标、$\hat S_{\text{step}}$ 为密集 shaping 与 tiebreaker；不再把“保分”作为首要策略，避免为了保部分分而放弃可完成的整任务。

**官方 rubric 示例（已核验）**：
- T01 挂杯子：抓杯把 50 + 挂到杯架标记位置 50；human_1 “杯子向后”、human_4 “杯子向右”、unseen_object_3 “缺少红色杯子和塑料架子”。
- T16 叠毛巾：5×20 = 摆正、上下对折、抓左边对折、抓右边对折、对折后放旁边；human_1/human_4 “将叠完的毛巾翻开”。
- T26 插网线：抓网线 30 + 抓网口 30 + 插入网口 40；human_1 “把网线移开”、human_4 “把插口移开”、unseen_object_3 “不同的网线跟端口”。

### 1.2 评测协议与预算

- 单模型处理全部 32 任务；每任务 10 次、每次 180 秒，覆盖 5 类泛化（位置、干扰物、背景、未见物体、人为干扰）（TabTabTab，2026-12-18；官方规则待核验）。
- 观测：4 路相机（左右头 + 左右腕，480×640，30fps）+ 双臂 7+7、夹爪、下肢 15、EE 位姿 + 语言指令（无 task id 假设）。
- 动作：joint 或 ee 二选一；动作 chunk 长度由 `metadata.action_chunk_size` 固定声明；`obs_delta_indices` 决定观测键与时序叠帧；`image_resize` 决定图像分辨率（https://github.com/unitreerobotics/unibot_submission，检索 2026-12-22）。
- 提交服务：N 台机器人需要 8765 起的 N 个连续端口；每端口独立 episode 状态；官方记录每步延迟及波动、动作统计规律，作为结果可信度的一部分（同上）。

### 1.3 延迟与成本约束（示意计算）

记慢模型单次调用 $T_{\text{slow}}$、快控制器 $T_{\text{fast}}$、通信/预处理 $T_{\text{io}}$。控制频率 30Hz，服务 chunk 长度 $T_a$ 固定（如 16 步 ≈ 0.533s），内部慢模型规划长度 $H_{\text{plan}}=k\,T_a$（如 32 步，$k=2$）。慢调用频率约 $1/(k\,T_a/30)$。

**示意**：180s episode 最多约 337 个 $T_a=16$ 的 chunk。若每 chunk 都调用 1s 慢模型，串行需 337s > 180s；若 $H_{\text{plan}}=32$（每 2 个 chunk 调一次），约 168 次慢调用 ≈ 168s，已经接近 1 GPU/机器人（串行、满打满算）。TabTabTab 报告每机器人 2 张 H20 跑 policy + 1 张跑 orchestrator，共 24 张 H20 服务 8 台，量级吻合。若 SPT + 技能缓存把慢调用降到 ~60 次/episode，则推理约 60s/episode ≈ 0.33 GPU/机器人（理想串行估算）。这是 LSS 的成本论证起点，非实测承诺。

## 2. 系统总览

```
4 相机 + 本体状态 + 指令 l（无 task id）
        │
        ▼
[PCG 感知规范化：FOV/裁剪/色彩/背景] → [技能参数 grounding：对象/部件/3D/缺失检测]
        │
        ├──────────────► [SPT 技能进度/终止头] ──► p_done, p_boundary, ρ_t, 熵, 停滞/回滚
        │                        │
        ▼                        ▼
[技能选择器/Orchestrator：指令 → 技能序列 + 参数] ──► [元控制器/预算分配器]
        │                        │
        ▼                        ├─ CONTINUE / SWITCH / RECOVER / REPLAN / SECURE / YIELD
[技能条件策略：WAM/VLA，慢，技能边界/OOD/停滞时调用]
        │
        ▼
[LSS：技能级缓存 + 投机执行 + 级联 + deadline 调度]
        │
        ▼
[快技能控制器/动作 chunk 执行 30–50Hz] ──► [RFR 故障监控：命令 vs 观测夹爪/跟踪误差/反向率]
        ▲
        └──── SKT 技能库 / SBD 技能均衡数据 / 真机失败恢复飞轮（离线）
```

RAPID-SKILL 的四个关键词：**Skill-centric**（共享技能词表与技能条件策略）、**Rubric-aware**（官方 rubric 作为技能权重与进度标签）、**Progress-informed**（SPT 在线估计完成/边界/回滚）、**Latency/cost-aware**（技能级缓存、级联、deadline 与 GPU 单位经济）。

## 3. SKT：Rubric-Derived Skill Taxonomy & SkillGraph

### 3.1 技能词表（约 12 个共享技能）

将 32 个任务的 `score_steps` 解析为“技能 token + 参数 + 权重”，聚成约 12 个共享技能。下表为初版（示例任务名来自官方 HF collection；精确映射需对 32 个 `info.json` 逐项人工核验）：

| 技能 token | 含义 | 示例任务（rubric 步骤） | 接触/变形 | 建议 $H_{\text{plan}}$ | 恢复技能 |
|---|---|---|---|---|---|
| `grasp` | 伸手、抓取、抬起 | T01 抓杯把；T26 抓网线；多数任务第一步 | 低→中 | 16–32 | `re_grasp` |
| `place` | 搬运、放置、挂、对齐目标 | T01 挂到标记位；PlacePhotoFrame；StoreCups | 中 | 16–32 | `re_place` |
| `insert` | 对准并插入 | T26 插入网口；PlugCharger；SyringeWaterTransfer | 高 | 8–16 | `re_align`,`re_insert` |
| `extract` | 从容器/固定处取出 | PickOutBatteries；RemovePinnedNote | 中 | 8–16 | `re_grasp` |
| `stack` | 堆叠、套叠 | StackBowls；PaperCupStacking | 中 | 8–16 | `re_grasp`,`re_stack` |
| `fold` | 展开、对折、整理变形体 | T16 叠毛巾 | 高（变形体） | 8–16 | `re_open`,`re_fold` |
| `zip` | 对齐拉链头并拉合/拉开 | ZipUp | 高 | 8–16 | `re_grasp`,`re_zip` |
| `rotate` | 拧盖、开锁、转动钥匙/拨环 | Unlock；PourOutMedicine 拧盖 | 高 | 8–16 | `re_grasp`,`re_rotate` |
| `pour` | 倾倒、液体转移、活塞 | PourOutMedicine；SyringeWaterTransfer | 高（流体） | 8–16 | `re_grasp`,`re_pour` |
| `sort` | 分类、排列、按规则放置 | T06 ColorArrangement；FruitSorting；ArrangePlates；ArrangeTestTubes；ConveyorSorting；SpellRobot | 中 | 16–32 | `re_grasp`,`re_place` |
| `pack` | 收纳、装包、整理到容器/书架 | OrganizeBookshelf；OrganizePencilCase；OrganizeStationery；PackDoll；PackBag；PackPhone；StoreEarphones；StorePaddle；ToolboxStorage | 中 | 16–32 | `re_grasp`,`re_place` |
| `bimanual` | 双手协调子过程（可与其他技能组合） | T16 叠毛巾；ZipUp；PackBag；ToolboxStorage | 中→高 | 8–16 | `re_grasp`,`retreat` |

> 说明：`bimanual` 是“协调模式”而非独立动作；技能表最终以 `score_steps` 逐项标注为准。技能是跨任务共享的，不做任务级微调后拼接，符合“单模型处理 32 任务”的约束。

### 3.2 技能 schema

```python
skill = {
    "name": "insert",
    "args": {"held": "ethernet_cable", "target": "port", "align": "tip", "force": "moderate"},
    "pre": {"grasp_ok": True, "target_visible": True, "orientation_ok": True},
    "term": {"spt_done": 0.9, "force_stable": True, "object_inserted": True},
    "recover": ["re_grasp", "re_align", "re_insert"],
    "horizon": 16,          # 内部计划长度
    "chunk": 8,             # 若接口允许（实际 T_a 由 metadata 固定）
    "controller": "visual_servo+impedance",
}
```

### 3.3 SkillGraph 标注

- 解析 32 个 `info.json` 的 `score_steps` → 约 100 个子目标；每个子目标标注 `skill token + args + weight`。
- 对官方 32k 演示：用 VLM 关键帧伪标注 + 物体状态变化点（夹爪开合、物体位移、光流）+ DTW 对齐子目标边界；人工抽检 10%。
- 产出 **UniBot SkillGraph**：32 任务 × 子目标 × 技能 token × 权重 × 演示帧区间；可作为开放标注/评测资产（见 §14 商业模式）。
- 统计每个技能的演示条数、时长、接触/变形属性、失败率（若可得），用于 SBD 采样与课程。

### 3.4 指令 → 技能序列映射（不依赖 task id）

- 用句向量/LLM 将评测指令 $l$ 映射到 rubric 的技能序列与参数；若相似度低于阈值，回退到 rubric 关键词匹配；仍不确定则让技能选择器结合图像重新打分。
- 只使用指令、观测、机器人状态；不使用 task id。映射错误不会直接锁死动作：策略仍以技能 token + 当前观测为条件，SPT 可触发重规划。

## 4. SPT：Skill Progress & Termination Head（P0，最高优先）

### 4.1 动机（本轮最强证据）

TabTabTab 的 orchestrator 选对下一步 93.7%，但“判断当前步已完成”早期只有 17%，最终 90%；机器人会在已完成的姿势上停留超过一分钟，浪费 180s 预算。这说明：

1. **技能选择**（what next）已相对成熟，**技能终止**（when done）是瓶颈；
2. 9B VLM 每 0.5s 看一次相机代价高（每机器人 1 张 H20），且对夹爪状态、腕部细节不敏感；
3. 终止延迟直接损失步骤分与成功率：已完成子目标不切换 → 后续子目标拿不到分；误切换 → 破坏当前子目标。

### 4.2 架构

输入当前与历史观测 $o_{t-L:t}$、本体状态 $s_t$、当前技能 token $s$ 与参数、可选对象 mask/3D：

$$
f_\phi:\ (o_{t-L:t},s_t,s,\text{args})\ \longrightarrow\
\big(p_{\text{done}},\,p_{\text{boundary}},\,\{p_{k}\}_{k=1}^{K_i},\,u_t\big)
$$

- 视觉骨干：冻结 DINOv2/SigLIP（或策略自身视觉特征）+ 2–4 帧时序 Transformer/GRU；腕部裁剪与头部相机分别编码后融合。
- 轻量头：MLP/小 Transformer；总参数 10–50M；目标 GPU 延迟 <20ms（或与策略共享 GPU 的少量算力），每 8–16 个控制 tick（约 0.27–0.53s）推理一次。
- 输出：
  - $p_{\text{done}}$：当前技能完成概率；
  - $p_{\text{boundary}}$：当前技能边界概率（与 $p_{\text{done}}$ 联合训练）；
  - $\{p_k\}$：当前任务各 rubric 子目标完成概率（多标签）；
  - $\rho_t=\sum_k w_{i,k}p_k$：在线步骤分估计；
  - $u_t=H(p_{\text{done}})+\text{ensemble var}$：不确定性；
  - `stall`：连续 $N_{\text{stall}}$ 次 $\Delta\rho_t\approx 0$；
  - `rollback`：先前 $p_k\approx 1$ 的子目标现在 $p_k<\tau_{\text{roll}}$ 连续 $N_{\text{roll}}$ 次。

### 4.3 标签与损失

**边界标注流程**：
1. 从 rubric 得到技能顺序 $s_1\to s_2\to\dots$；
2. VLM 对关键帧打“当前子目标”伪标签；
3. 变化点检测：夹爪开合、物体位移/旋转、光流突变、EE 位姿停顿；
4. DTW 将边界传播到其余演示；
5. 人工抽检 10%，边界误差 >±0.5s 的回退重标。

**损失**：

$$
\mathcal L_{\text{SPT}}
=\mathcal L_{\text{BCE}}^{\text{focal}}(p_{\text{done}},y)
+\lambda_b\mathcal L_{\text{BCE}}(p_{\text{boundary}},y_b)
+\lambda_o\mathcal L_{\text{ord}}
+\lambda_m\mathcal L_{\text{mono}}
+\lambda_t\mathcal L_{\text{temp}}
+\lambda_c\mathcal L_{\text{cal}}.
$$

- `ord`：rubric 顺序约束（前一子目标未完成时，后一子目标概率不应过高）；
- `mono`：同一技能内完成概率单调非减；
- `temp`：时间平滑/不回退（回滚样本除外）；
- `cal`：共形/温度校准，输出可用阈值；
- 类别不平衡：边界帧极少，用 focal loss + 边界邻域上采样。

**回滚标签**：优先用真机人为干扰/失败日志（官方 human_1/human_4 设置）；若暂无真机数据，用 SPT 不确定性 + 规则检测，不用仿真强行造回滚样本。

### 4.4 在线决策（与 VLM orchestrator 分工）

- **技能选择**：VLM/技能选择器在技能边界或每 0.5s 给出候选技能；**技能终止**由 SPT 每 8–16 tick 判断，不依赖 9B VLM 每 0.5s 看一次。
- 判定规则（滞回）：

$$
\text{switch if } p_{\text{done}}>\tau_{\text{done}}\ \text{for } N_{\text{on}}\ \text{checks};\qquad
\text{rollback if } p_k<\tau_{\text{roll}}\ \text{for } N_{\text{roll}}\ \text{checks}.
$$

- 默认 $\tau_{\text{done}}\approx0.85$–$0.9$（按技能共形校准），$N_{\text{on}}=2$–$3$，$N_{\text{roll}}=3$–$5$；对折叠/倾倒等边界模糊技能用更高阈值 + 物体状态验证（如毛巾角点、液面/角度）。
- SPT 同时用于：
  - **慢调用门控**：技能开始、$p_{\text{done}}$ 低且不确定、OOD、停滞时调用慢模型；技能内用缓存/快控制器；
  - **best-of-N**：对慢模型候选块预测 $\Delta\rho$，选期望进度高且风险低者；
  - **恢复触发**：rollback/stall → RFR；
  - **评测自检**：记录 $\rho_t$ 曲线与最终步骤分对比，发现异常。

### 4.5 评估

- 技能边界 F1、终止延迟（真实边界到切换的时间）、过早切换率、漏切换率；
- 进度估计 MAE / 校准 ECE / 共形覆盖率；
- 下游：平均成功率、平均步骤分、human 干扰下步骤分、恢复成功率；
- 系统：慢调用次数/episode、p95 延迟、GPU-seconds/episode；
- 消融：SPT vs 9B VLM 终止 vs 固定时长切换；8 vs 16 tick；有/无共形校准；有/无腕部输入。

### 4.6 风险

- **伪标签噪声**：VLM+变化点+DTW+人工抽检；边界模糊技能用物体状态验证；共形校准与滞回。
- **OOD**：SPT 熵高时降低信任、提高慢调用；不要用 SPT 单独决定高风险恢复。
- **过早切换**：高阈值 + 连续确认 + 任务级 rubric 约束（后一子目标前提未满足时禁止切换）。
- **回滚误报**：连续 $N_{\text{roll}}$ 帧 + 恢复前复验；恢复失败限次后转 SECURE/YIELD。

## 5. LSS：Latency- & Cost-Aware Skill Serving（P0）

### 5.1 证据与目标

TabTabTab 服务画像（自报）：FLUX 一次规划 32 步约 1s；metadata 声明 16 步，机器人每 0.5s 请求一次；FLUX 隔次运行，其余返回缓存计划；8 台机器人每台 2 张 H20 跑 policy + 1 张跑 Qwen3.5-9B orchestrator，共 24 张 H20；一次 policy 调用端到端约 1s。官方记录延迟波动与动作规律性。

**RAPID-SKILL 目标（假设，需实测）**：

| 指标 | TabTabTab 式基线（公开自报） | RAPID-SKILL 目标 |
|---|---|---|
| 慢 policy 调用 | 约 1s/次；隔次调用（32 步计划按 16 步服务） | 技能边界/OOD/停滞才调用；慢调用次数 -50% |
| orchestrator | 9B VLM 每 0.5s，1 张 H20/机器人 | SPT 每 8–16 tick（10–50M）；VLM 仅技能边界/蒸馏后 1–3B |
| GPU/机器人 | 约 3 张 H20 | ≤1 张（共享后端 + 批处理 + 缓存/级联） |
| p95 | 未公开；官方记录波动 | 稳定 p95，动作规律性不劣化 |
| 成本 | 24 张 H20 / 8 机器人 / 4h ≈ 96 GPU·h | 同规模 ≤32 GPU·h；success per GPU·h 提升 ≥2× |

### 5.2 技能级计划缓存

- 缓存键：`(skill_token, args, object_pose_bucket, robot_state_bucket, instruction_hash)`；值：动作 chunk（或计划切片）+ 时间戳 + 置信度。
- 命中条件：SPT 判断仍在同一技能（$p_{\text{done}}$ 低且上升）、状态偏差 $\|s_t-s_{\text{cache}}\|<\epsilon$、无 OOD/停滞/回滚。
- 失效条件：技能切换、$p_{\text{done}}$ 停滞/回滚、OOD 分数高、目标物体被移动/拿走、夹爪故障、超过有效期。
- 目标：技能内命中率 >50%；缓存未命中时按 deadline 调用慢模型或回退快控制器。
- 安全：缓存动作在执行前做一次状态偏差与碰撞/工作空间检查；不直接回放长段开环动作。

### 5.3 投机技能执行与固定 $T_a$ / 长 $H_{\text{plan}}$

- 接口约束：`action_chunk_size` $T_a$ 在 metadata 中固定，不能每次调用变化；因此**技能自适应 chunk 长度**体现为：提交时选一个较小的 $T_a$（如 8–16，保证 0.27–0.53s 反馈），内部让慢模型规划 $H_{\text{plan}}=k\,T_a$（如 32），每次只返回下一个 $T_a$ 切片；慢模型每 $k$ 次请求运行一次，其余用缓存切片。
- 可选 RTC/REMAC 式连续性：新计划到来时冻结已确定前缀，对剩余动作做 inpainting/拼接，避免 chunk 边界跳变；参考 RTC（arXiv:2506.07339）与 REMAC（ICLR 2026）。
- 投机技能执行：慢模型在技能开始时生成“当前技能 + 下一技能边界”的计划；快执行器执行；SPT 监控边界/停滞；边界提前到来则立即切换技能，停滞则丢弃剩余计划并触发重规划/恢复。
- 注意：不要为了省调用而返回过长开环动作；接触丰富技能（插入、拉链、拧盖、折叠）优先短 $T_a$ 与快反馈。

### 5.4 级联路由

对每个控制时刻，计算是否需要慢模型：

$$
u_t = w_1 H(p_{\text{done}})+w_2 d_{\text{OOD}}+w_3 c_{\text{skill}}+w_4 \mathbb 1[\text{stall/rollback}]+w_5 \mathbb 1[\text{human}],
$$

- $u_t>\tau_{\text{slow}}$：调用慢模型（可采样 $M$ 个候选块，用 SPT 预测进度选优）；
- 否则：使用缓存 chunk 或快技能控制器；
- 技能开始/切换：总是调用慢模型（或从技能库取先验计划）；
- 时间压力大（剩余时间少、剩余高权重技能多）：提高阈值，优先保证当前技能完成，避免在低价值技能上耗尽预算。

### 5.5 Deadline 调度与服务架构

- **服务拓扑**：N 个端口（8765 起）各自独立状态；共享推理后端做连续批处理/请求队列；每端口独立 KV/历史/缓存；`reset()` 清空全部状态（缓存、SPT 历史、技能进度、故障标志）。
- **截止时间**：每个 `get_action` 设 deadline；慢模型未按时返回则返回缓存/快控制器动作；但避免频繁超时导致延迟抖动与动作不连续（官方可信度记录）。建议固定服务节奏（如每 0.5s 一个 chunk）而不是事件驱动突发。
- **推理优化**：模型常驻、warmup、TensorRT/ONNX、FP8/INT8（需验证动作质量）、pinned memory、msgpack 零拷贝、避免 Python 阻塞；批处理窗口 ≤ 预算余量。
- **监控**：p50/p95/p99、超时率、缓存命中率、慢调用次数、动作反向率、动作范数/有限性/形状/dtype、每端口延迟方差；与官方记录口径对齐。
- **可信度**：返回动作必须形状/dtype 正确、有限、无异常跳变；避免“某些端口快、某些端口慢”的不均衡；动作平滑/低通与策略训练匹配（见 RFR/ASA）。

### 5.6 成本模型

定义每 episode 的 GPU 成本（以 H20 为例，按实测折算）：

$$
C_{\text{ep}} = N_{\text{slow}}T_{\text{slow}} + N_{\text{fast}}T_{\text{fast}} + N_{\text{orc}}T_{\text{orc}} \quad(\text{GPU·s}),
$$

$$
\text{Success per GPU·h} = \frac{3600\cdot \text{success rate}}{C_{\text{ep}}/3600},\qquad
\text{\$ per 100 episodes} = 100\cdot C_{\text{ep}}\cdot p_{\text{GPU·s}}.
$$

- 目标：在成功率不降的前提下，$N_{\text{slow}}$ 减半、$C_{\text{ep}}$ 降至 TabTabTab 式基线的 ≤1/3；若成功率高 5–10 个百分点，则 success per GPU·h 提升更明显。
- 商业含义：8 台机器人 24 张 H20 → 8 台 ≤8 张 H20，才接近“可部署的单位经济”；技能库复用降低新任务数据/训练成本；SkillGraph 标注与评测 harness 可作为生态资产（见 §14）。

### 5.7 风险

- **缓存失效/陈旧**：状态偏差检查 + 失效条件 + 短有效期；接触丰富技能少用缓存。
- **级联抖动**：固定节奏、滞回阈值、deadline 调度；监控 p95 与动作规律性。
- **动作不连续**：RTC/REMAC 式拼接、动作平滑、边界检查；离线回放 + 真机小批量验证。
- **规则/可信度**：若缓存/级联导致动作统计异常，退回“每 chunk 调用慢模型”的安全模式；单模型约束下把快控制器/SPT 作为策略服务内部模块或蒸馏进策略。

## 6. JSP：Joint Skill Selector–Policy Training（P1）

### 6.1 动机

TabTabTab 明确把 orchestrator 与 policy 分开训练，并指出“orchestrator 的训练应与 action policy 的训练绑定，二者相互依赖”，同时考虑 RL。他们的 orchestrator 选步 93.7%，但终止检测只有 17%→90%；分开训练导致：

- 技能选择器不知道策略实际能完成什么/何时完成；
- 策略不知道选择器的技能边界与参数语义；
- 9B VLM 与 policy 不共享表征，服务成本高。

### 6.2 架构

- 共享视觉-语言骨干（或共享 latent）：技能选择头 $h_{\text{sel}}$、技能条件策略头 $h_{\text{act}}$、SPT 头 $h_{\text{spt}}$。
- 技能条件：技能 token embedding + 参数（对象/目标/工具/方向/力度）+ 指令；不是任务 id。
- 可选共享技能适配器（LoRA/Adapter/MoE），所有任务共享同一组技能适配器，避免任务级专用化；规则若要求单一网络，适配器仍在同一模型内。
- 教师-学生：用 Qwen3.5-9B/更大 VLM 做离线技能选择/边界教师，蒸馏到 1–3B 或共享骨干；在线只用学生。

### 6.3 训练阶段

| 阶段 | 内容 | 产出 |
|---|---|---|
| S1 | SkillGraph 标注 + SPT 离线训练（冻结特征） | $q_\phi$、校准阈值 |
| S2 | 技能条件策略 SFT（真机演示，技能 prompt/token + 参数，SBD 采样） | $\pi_\theta$ |
| S3 | 联合辅助训练：共享特征上加 selector/SPT 损失；教师强制技能边界 | 共享骨干 + 三头 |
| S4 | 闭环 DAgger/rollout：真机或高保真评测，标注边界/失败，重训 selector/SPT | 闭环稳定版 |
| S5 | 可选：技能级 RL/DPO（rubric 权重奖励 + 时间惩罚），先离线/过滤 BC，后在线 | 进一步提升成功率 |

### 6.4 损失

$$
\mathcal L=\mathcal L_{\text{BC}}+\lambda_1\mathcal L_{\text{SPT}}+\lambda_2\mathcal L_{\text{sel}}
+\lambda_3\mathcal L_{\text{smooth}}+\lambda_4\mathcal L_{\text{cal}}+\lambda_5\mathcal L_{\text{reg}}.
$$

- $\mathcal L_{\text{BC}}$：技能条件行为克隆（flow matching/MSE，按模型而定）；技能/任务采样权重见 SBD；rubric 权重加权。
- $\mathcal L_{\text{SPT}}$：见 §4.3；$\mathcal L_{\text{sel}}$：下一技能/参数 CE；$\mathcal L_{\text{smooth}}$：动作反向/抖动惩罚（见 §7.5）；$\mathcal L_{\text{cal}}$：校准；$\mathcal L_{\text{reg}}$：EMA/KL 防遗忘。
- 训练技巧：先冻结骨干训 SPT/selector，再解冻少量层联合；梯度裁剪；技能级 loss 平衡；EMA；held-out 闭环选 checkpoint（TabTabTab 发现验证损失不能预测闭环表现）。

### 6.5 风险

- **复合误差**：DAgger/闭环数据；selector 不确定时回退教师/保守技能。
- **联合训练不稳定**：分阶段、冻结/解冻、loss 权重网格、EMA；不追求端到端一步到位。
- **标签噪声**：与 SPT 共用边界标签，抽检/共形。
- **规则**：技能适配器共享而非任务专用；若规则要求单一网络，保持一个 policy 类/一套权重；若不允许外挂 VLM，蒸馏进骨干。

## 7. RFR：Real-Failure Recovery & Fault Monitor（P1）

### 7.1 动机

- 官方 human_1/human_4 会回滚已完成子目标（毛巾翻开、网线/插口移开、锁拿走、瓶盖拧回、拉链拉开等）；成功-only 演示没有恢复样本。
- TabTabTab 评测日发现右夹爪“命令闭合但观测不动”的硬件故障，靠 live monitor 发现并报主办方重跑；没有监控就会浪费整段 episode。
- 真实机器人会平滑指令；policy 指令反向率 61–69%，人类遥操作 <1%；仿真反而隐藏了这个问题。
- 仿真恢复数据不迁移（TabTabTab：sim ~80% 但真机无收益），所以恢复能力应来自真机失败/恢复数据与小规模可验证的恢复技能，而不是大规模 3DGS 仿真。

### 7.2 故障/失败监控

输入：命令 vs 观测的夹爪开合、EE 跟踪误差、关节跟踪误差、动作反向率、SPT 的 $\Delta\rho$/熵、视觉人手检测、目标物体是否消失。

| 现象 | 判定 | 动作 |
|---|---|---|
| 夹爪命令闭合但观测长时间不动/半开 | 硬件/夹爪故障 | 标记 fault；停止/保持；记录；如允许请求主办方检查/重跑 |
| 动作反复反向、跟踪误差大 | 执行器平滑/控制不稳/碰撞 | 降速、低通/回退安全位、重规划 |
| SPT 进度停滞 $N_{\text{stall}}$ | 策略卡住/抓空/对准失败 | 触发恢复技能或重规划 |
| 已完成子目标 $p_k$ 下降 $N_{\text{roll}}$ | 人类回滚/物体被移动 | YIELD → 重估 → 重做该技能 |
| 目标物体从场景消失 | 人类拿走/未见物体缺失 | YIELD/SECURE；等待或换策略；不要空抓 |
| 检测到人手进入工作空间 | 人类干扰 | 停止末端、保持夹爪、让行 |

### 7.3 恢复技能表

| 失败模式 | 恢复技能 | 验证 | 重试上限 |
|---|---|---|---|
| 抓空/滑脱 | `re_grasp`：张开→退到预抓取→对准→闭合→抬升 | SPT 抓取完成 + 夹爪观测闭合 + 物体位移 | 2–3 |
| 插入对准失败 | `re_align`：退到预插入位→视觉伺服对准→再插入 | SPT 插入完成 + 力/位置稳定 | 2–3 |
| 放置/悬挂失败 | `re_place`：重抓→重对准→再放 | SPT 放置完成 + 物体稳定 | 2 |
| 拉链/拧盖卡住 | `re_grasp` + 小幅度往复/恒扭矩 | SPT 完成 + 角度/位置变化 | 2 |
| 毛巾/变形体被翻开 | `re_fold`：展开→重折→放旁 | SPT 各折步骤完成 | 1–2 |
| 人类回滚/拿走 | YIELD → 重估 → 若可及则重做；若拿走则 SECURE/等待 | SPT 复验 | 1 |
| 夹爪故障 | 不重试；记录 fault，通知/重跑 | 观测恢复 | — |

- 恢复前必须满足安全前提（不破坏其他已完成子目标、不碰撞、在时间预算内）；恢复失败 $M_{\text{rec}}$ 次后转 SECURE/YIELD，避免无限重试。
- 恢复动作可撤销、可回退；优先在空闲区域/预抓取位重试。

### 7.4 真机失败飞轮

- 数据来源：自有 G1/评测会话的失败片段、人工干预片段、夹爪/跟踪异常日志；征得同意并遵守规则/隐私。
- 标注：失败技能、失败类型、恢复动作、是否成功、耗时；用 SPT/自动日志辅助。
- 主动学习：优先采集“高 rubric 权重 × 高失败率 × 低数据量”的技能（如插入、旋转、折叠、倾倒）；每次迭代少量真机数据即可。
- 若没有真机条件：退化为“SPT 不确定性 + 规则恢复”，不做大规模仿真恢复；用仿真仅做压力测试/回归测试。
- 仿真角色（裁剪后的 RDE）：只在低 gap 的刚性抓放/堆叠上做压力测试与感知回归；不把仿真恢复轨迹无差别混入策略训练；若使用，必须真机抽检并按 gap 加权。

### 7.5 动作平滑/执行器感知（ASA）

- 训练：动作反向惩罚 $\lambda_{\text{rev}}\sum_t\max(0,-\langle a_t-a_{t-1},a_{t-1}-a_{t-2}\rangle)$ 或一阶差分惩罚；平滑目标；与真实机器人平滑模型对齐（TabTabTab 发现真实机器人会平滑命令）。
- 推理：低通/时序集成（temporal ensembling）、chunk 边界拼接（RTC/REMAC）、限制 jerk；但避免过度平滑导致接触任务迟钝（按技能调节）。
- 评估：动作反向率、jerk、真实机器人跟踪误差、任务成功率；在仿真里也要加入执行器平滑模型，避免 sim 里“抖动但成功”、真机失败。

## 8. PCG：Perception Canonicalization & Skill Grounding（P2）

### 8.1 相机与视觉规范化

- **FOV/内外参检查**：启动时用标定板/已知物体估计相机 FOV/畸变；与训练配置不一致时，裁剪/缩放/透视校正到训练 canonical view；记录每台机器人的相机配置（TabTabTab 的 FOV 不匹配是 0 分级别的问题）。
- **分辨率与裁剪**：metadata `image_resize` 选 224×224 或 240×320；腕部相机做目标区域裁剪/放大；头部双目用于 3D；保持与训练一致的 resize/裁剪。
- **色彩/背景**：直方图匹配/白平衡/曝光归一化；训练时做背景/光照/色温增强；对颜色任务（T06 ColorArrangement 等）保留 HSV 校验作为辅助而非唯一依据。
- **时序堆叠**：`obs_delta_indices` 2–4 帧，提供运动线索；不显著增加延迟。

### 8.2 技能参数 grounding

- 用开放词表检测/分割（GroundingDINO/SAM 或策略自身 attention）定位技能参数中的对象/部件：杯把、拉链头、网口、瓶盖、插头、活塞、毛巾角点等；结合头部双目/腕部估计 3D 位置。
- 未见物体：按类别/功能描述匹配；检测置信度低或目标缺失（unseen_object 设置会删除对象）时，提高不确定性，触发 REPLAN/SECURE/YIELD；不要空抓。
- 不依赖 task id；指令→技能序列映射与 grounding 互相校验；映射错误时 SPT 会检测停滞并重规划。
- OOD 检测：视觉特征距离/ensemble/SPT 熵；OOD 高时提高慢调用/缩短计划/保守技能。

### 8.3 风险

- 检测器延迟/显存：异步/低频运行，或蒸馏进策略；只在技能边界/参数变化时运行。
- 遮挡/光照/反光：多相机融合；腕部近景；不确定性门控。
- 规则：若禁止外挂检测器，用策略自身 grounding 或蒸馏进快控制器；保持一个 policy 服务。

## 9. 元控制器与预算分配器（VAMC v2）

### 9.1 状态与动作

状态：

$$
x_t=\big(\rho_t,\ \hat P_{\text{succ}}(t),\ p_{\text{done}},\ u_t,\ \tau_{\text{rem}},\ B_{\text{slow}},\ c_{\text{contact}},\ \text{fault},\ \text{human}\big),
$$

其中 $\tau_{\text{rem}}$ 为剩余时间，$B_{\text{slow}}$ 为剩余慢调用预算，$c_{\text{contact}}$ 为接触风险，`fault`/`human` 为故障/人手标志。

元动作：

| 元动作 | 触发 | 行为 |
|---|---|---|
| CONTINUE | $p_{\text{done}}$ 低且上升，$u_t$ 低 | 用缓存/快控制器执行当前技能 |
| SWITCH | $p_{\text{done}}>\tau_{\text{done}}$ 连续确认 | 切到下一技能；调用技能选择器/慢模型取新计划 |
| RECOVER | rollback/stall，重试次数未超 | 执行对应恢复技能；SPT 验证 |
| REPLAN | $u_t$ 高/OOD/映射不确定 | 调慢模型多候选/教师/重选技能 |
| SECURE | 剩余技能成功概率低且时间紧 | 优先完成容易/高权重剩余技能，保护已完成子目标 |
| YIELD | 人手/遮挡/物体被拿走 | 停止末端、保持夹爪、等待/重估 |

### 9.2 目标与价值决策

以成功率优先：

$$
\max_{\text{meta action }a}\ \mathbb E[\hat P_{\text{succ}}(t+\Delta)\mid a]
\quad \text{s.t.}\quad \tau_{\text{rem}}\ge 0,\ B_{\text{slow}}\ge 0,
$$

步骤分作为 tiebreaker/密集 shaping；风险敏感项 $\lambda a_t \mathrm{Var}[\hat P_{\text{succ}}]$。慢调用是否值得：

$$
\text{call slow if }\frac{\Delta \hat P_{\text{succ}}}{\Delta t_{\text{slow}}}>\lambda_{\text{time}}
\ \text{or}\ u_t>\tau_u,
$$

即单位时间带来的成功概率增益高于时间压力阈值，或不确定性过高。剩余时间少时优先完成当前高权重技能，不做低价值探索。

### 9.3 与 SPT/恢复的耦合

- 所有阈值（$\tau_{\text{done}},\tau_{\text{roll}},\tau_u$）用共形校准/离线真机调参；
- 恢复前先复验（SPT 连续确认 + 物体状态），恢复失败限次；
- 人类干扰优先 YIELD，不强行“保分”导致碰撞/破坏；
- 记录每次元动作与结果，离线分析阈值/策略；可作为技能级 RL 的状态。

## 10. 接口工程检查清单

| 项 | 设置/检查 | 目的/风险 |
|---|---|---|
| `control_space` | joint vs ee 按预训练模型消融（TabTabTab：UniFoLM 预训练 hand/EE 更好，Pi0.5 joint 略好） | 动作空间与预训练匹配；不匹配会大幅掉点 |
| `obs_delta_indices` | 最小观测集：头部相机 + 双腕 + 状态 + language `[0]`；时序叠 2–4 帧 | 降带宽/延迟；保留运动与腕部细节；键必须与训练一致 |
| `image_resize` | 224×224 或 240×320；腕部裁剪；与训练一致 | 降延迟；FOV/裁剪不一致会一票否决 |
| `action_chunk_size` | 固定 $T_a$；建议 8–16（响应 0.27–0.53s）；内部 $H_{\text{plan}}=2$–$4T_a$；缓存切片 | 接口固定，不能每次改；短 $T_a$ 给 SPT/选择器新观测 |
| `token` | `metadata.token` + 每次 `meta.token`；环境变量读取 | 握手/每步校验；缺失会被拒 |
| 端口/并发 | N 个连续端口；每端口独立状态/缓存/历史；`reset()` 清空；共享后端需并发/批处理 | 官方要求端口数=N；状态串扰会毁 episode |
| 归一化 | 与模型/数据集统计严格一致；启动自检 | TabTabTab/UnifoLM 均提示错误统计会静默失败 |
| 延迟监控 | p50/p95/p99、超时率、缓存命中、慢调用次数；按端口 | 官方记录延迟波动/可信度 |
| 动作规律性 | 形状/dtype/有限性/范数/jerk/反向率；异常回退 | 官方记录动作统计规律；避免异常离群 |
| 安全回退 | 慢模型超时→缓存/保持；无缓存→安全位/退让；绝不 NaN | 防止卡死/碰撞/异常动作 |
| 启动/warmup | 模型/分词器常驻；预热；TensorRT/ONNX | 降首步延迟与抖动 |
| 日志 | 每 episode 技能序列、SPT 曲线、慢调用、故障、恢复、时间 | 失败分析/数据飞轮/复现 |

**快速见效的坑（来自 TabTabTab/UnifoLM 文档）**：serving 的 prompt/相机布局与训练不一致、归一化 key 指错任务、episode 超时、Isaac/控制偏移、token/端口错误——这些会让模型看起来“0 分”，先修工程再谈算法。

## 11. 训练流程与损失

| 阶段 | 内容 | 数据/算力 | 产出 |
|---|---|---|---|
| S0 基线复现 | 加载 UnifoLM-WLA-1.0/Pi0.5/FLUX 3 Action/OpenWAM 之一；修 prompt/相机/归一化；测 p95 | 官方 32k 演示；单卡 24GB LoRA 或 8×A100/H100 | 可靠基线、延迟画像 |
| S1 SkillGraph + SPT | 解析 rubric、标注边界、训 SPT、共形校准 | 32k 演示 + 人工抽检 10%；1 张 A100 数小时 | SkillGraph、SPT、阈值 |
| S2 技能条件策略 SFT | 真机演示；技能 token+参数；SBD 采样；ASA 平滑正则 | 32k 演示；参考 128k steps/21 天 8 卡（TabTabTab 规模）；可先 LoRA | 技能条件策略 |
| S3 联合训练 | 共享骨干 + selector/SPT 辅助；教师蒸馏 | 同上 + 离线教师标签 | 联合模型/蒸馏学生 |
| S4 闭环 DAgger | 真机/评测 rollout，标边界/失败，重训 | 少量真机失败数据；主动学习 | 闭环稳定版 |
| S5 LSS + RFR + PCG | 缓存/级联/deadline；故障监控/恢复；FOV/grounding | 服务 GPU；真机失败日志 | 完整 RAPID-SKILL |

**总损失**：

$$
\mathcal L=\mathcal L_{\text{BC}}+\lambda_1\mathcal L_{\text{SPT}}+\lambda_2\mathcal L_{\text{sel}}
+\lambda_3\mathcal L_{\text{rev}}+\lambda_4\mathcal L_{\text{cal}}+\lambda_5\mathcal L_{\text{reg}}.
$$

- SBD 采样：技能级 $p(s)\propto N_s^{\alpha}$（$\alpha\in[0.3,0.5]$，参考 TabTabTab 任务级 $\sqrt{\cdot}$ 采样，避免小任务被饿死/大任务过采样）；稀有/高价值技能适度上采样；任务上下文保留。
- 训练参考：TabTabTab 32 任务 FLUX 128k steps、8 卡 21 天、采样 ∝ sqrt(data size)、提交 81k checkpoint；我们可用技能均衡 + 早停/小模型降低，但需预留同等量级算力预算。
- 数据：官方 32k 演示（Apache-2.0）+ SkillGraph 标注 + 真机失败/恢复日志；仿真只做压力测试/低 gap 增强（可选、需验证）。

## 12. 实验设计与评价

### 12.1 基线

| 基线 | 说明 |
|---|---|
| UnifoLM-WLA-1.0 | 同源 6B 基线，30 步 chunk，24GB 微调 |
| Pi0.5 / GR00T N1.7 / FLUX 3 Action / OpenWAM | 公开强模型；TabTabTab 用 FLUX 3 Action 作主模型 |
| TabTabTab-style 复现 | WAM + 独立 9B VLM orchestrator + 子任务 prompt + 16/32 缓存技巧（作为强基线代理） |
| BC-only 整任务 prompt | 消融基线 |
| 手写 phase/HSV | 低延迟本体/启发式基线（参考参赛者 muscle-memory） |

### 12.2 消融

| 变体 | SKT | SPT | LSS | JSP | RFR | PCG | 目的 |
|---|---|---|---|---|---|---|---|
| A0 | × | × | × | × | × | × | 整任务 prompt BC |
| A1 | ✓ | × | × | × | × | × | 技能分类/技能 prompt 收益 |
| A2 | ✓ | ✓ | × | × | × | × | SPT 终止/进度收益 |
| A3 | ✓ | ✓ | ✓ | × | × | × | 缓存/级联/成本收益 |
| A4 | ✓ | ✓ | ✓ | ✓ | × | × | 联合训练收益 |
| A5 | ✓ | ✓ | ✓ | ✓ | ✓ | × | 恢复/故障收益 |
| A6 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | 完整系统 |

### 12.3 指标

- **官方口径**：平均成功率（首要）、平均步骤分（次要/tiebreaker）、5 类泛化分项。
- **技能级**：技能边界 F1、终止延迟、过早切换率、漏切换率、进度 MAE/ECE/覆盖率、恢复成功率、human 回滚后重做成功率。
- **系统/成本**：p50/p95/p99 延迟、超时率、慢调用次数/episode、缓存命中率、GPU-seconds/episode、success per GPU·h、$ per 100 episodes、动作反向率/jerk、故障检测 P/R。
- **评测功效**：TabTabTab 测得 17% 场景翻转率；100 episodes 约可分辨 12 个百分点、400 episodes 约 6 个百分点。内部迭代至少 100 episodes/条件；正式对比用配对种子、3 seeds、95% CI、Wilcoxon（$p<0.05$）；官方每任务 10 次（5 类泛化）噪声大，需多轮/多设置汇总，不能只看单次。

### 12.4 协议

- 先在 8 个 hard/代表性任务（插入、旋转、折叠、倾倒、拉链、叠毛巾、针管、工具收纳等）快速迭代；再全 32 任务。
- 每个变体在相同起点/场景集配对评测；记录失败分类（抓空、滑脱、对准失败、超时、人类干扰、硬件故障、感知失败、切换失败）。
- 仿真仅用于回归/压力测试（相机 FOV/背景/干扰/边界），不用于主训练；若混入 sim，按 gap 加权并真机抽检。
- 所有系统指标与成功率同时报告；不能以牺牲动作规律性/延迟稳定性换缓存收益。

### 12.5 预期目标（假设，非保证）

| 指标 | TabTabTab 式基线（公开自报） | RAPID-SKILL 目标 |
|---|---|---|
| 平均成功率 | 31.6% | +5–10 个百分点（先验证 SPT/技能条件） |
| 平均步骤分 | 52.1 | +5–10 |
| 终止检测 | 早期 17%→最终 90%（VLM，0.5s） | SPT ≥90% move-on，终止延迟 <0.3s，过早切换 <5% |
| 慢调用/episode | 约 168（32 步计划/16 步服务，隔次） | ≤60–80（-50% 以上） |
| GPU/机器人 | 约 3 张 H20 | ≤1 张 H20（共享后端/批处理/蒸馏） |
| human 干扰步骤分 | 未公开 | 相对基线 +20–30%（恢复/让行） |
| 恢复成功率 | 无显式恢复 | 40–60%（真机失败数据充足时） |

> 以上是待验证目标；如果 SPT 不能优于 VLM 终止、或缓存/级联导致动作规律性/成功率下降，则按 §15 kill criteria 回退。

## 13. 创新点清单（完整字段）

### I1. SKT：Rubric-Derived Skill Taxonomy & Shared SkillGraph（P0）

- **动机**：TabTabTab 证明 32 任务下整任务 prompt 崩溃（0.19 progress / 0% 成功），子任务 prompt 有效（0.76 / 31%）；官方 rubric 是免费的技能分解；当前没人把 `score_steps` 系统化成共享技能词表/技能图。
- **与现有方案的差异**：不是再写 32 个任务 prompt，也不是任务级微调拼接；是约 12 个共享技能 token + 参数 schema + 技能图，跨任务复用；可发布 SkillGraph 标注。
- **技术可行性**：高。32 个 `info.json` 公开；VLM+变化点+DTW 可半自动标注；人工抽检 10%；技能数少、可解释。
- **所需资源**：数据：32k 演示 + rubric；算力：轻量标注/单卡；接口：无特殊要求，技能 token 作为策略条件。
- **落地步骤**：解析 32 rubric → 聚技能词表 → 标注演示边界 → 人工抽检 → 建 SkillGraph/统计 → 接入训练与选择器。
- **风险**：rubric 歧义/技能边界模糊（折叠、倾倒）；映射错误。缓解：人工抽检、允许复合技能、SPT/选择器闭环校验、保留子任务文本作为 fallback。
- **预期收益**：低数据任务共享技能、训练/评测可解释、为 SPT/LSS/JSP 提供基础。

### I2. SPT：Skill Progress & Termination Head（P0，最高优先）

- **动机**：TabTabTab orchestrator 选步 93.7% 但终止检测早期 17%、最终 90%；机器人会在完成姿势上停留 >1 分钟；9B VLM 每 0.5s 看一次成本高（1 张 H20/机器人）；终止错误直接损失步骤分/成功率。
- **与现有方案的差异**：不是用更大 VLM 或固定时长切换；是 10–50M 轻量时序头，输入腕部/头部/本体/技能 token，输出完成/边界/进度/回滚/停滞，共形校准 + 滞回；可与策略共享特征联合训练。
- **技术可行性**：高。冻结 DINOv2/SigLIP + 时序 Transformer/GRU 已成熟；每 8–16 tick 推理 <20ms；标签可由 rubric+VLM+变化点+DTW 得到；官方 human 注记提供回滚语义。
- **所需资源**：数据：32k 演示 + 边界伪标签 + 真机失败/回滚日志（可选）；算力：单卡 A100 数小时到一天；接口：只需现有观测/状态/语言，无新接口；SPT 可在策略服务内同进程运行。
- **落地步骤**：解析技能序列 → 标注边界 → 训 SPT（BCE+focal+单调+时序+校准）→ 共形阈值/滞回 → 接入终止/慢调用门控/best-of-N/恢复 → 消融。
- **风险**：伪标签噪声、OOD、误切换/误回滚、折叠/倾倒边界模糊。缓解：VLM+变化点+DTW+抽检；物体状态验证；共形+滞回；高不确定性交回 VLM/慢模型；恢复前复验。
- **预期收益**：move-on 率≥90% 且延迟 <0.3s；减少慢调用；直接提升步骤分与成功率；是 v2 的“单点最高杠杆”。

### I3. LSS：Latency- & Cost-Aware Skill Serving（P0）

- **动机**：TabTabTab 1s policy 调用、8 机器人 24 张 H20、16/32 缓存技巧；180s 硬预算；agentic LLM 太慢；官方记录延迟波动/动作规律性；部署单位经济要求降 GPU/机器人。
- **与现有方案的差异**：不是单纯量化/蒸馏；是技能级缓存 + 投机技能执行 + 级联路由 + 固定 $T_a$/长 $H_{\text{plan}}$ + deadline 调度 + 成本指标；把“慢调用”从固定频率变成按技能/不确定性分配的资源。
- **技术可行性**：中高。缓存/切片/批处理/服务隔离是工程可实现；RTC/REMAC/AAC/RACE/PTS 提供动作块拼接/重定时思路；需实测动作规律性与成功率不降。
- **所需资源**：数据：无额外数据；算力：服务 GPU（H20/H100），可能需 TensorRT/ONNX；接口：严格遵守 metadata 固定 $T_a$、obs/image_resize、N 端口、状态隔离；监控 p95/动作统计。
- **落地步骤**：先实现固定 $T_a$/长计划/缓存（复现 TabTabTab 技巧）→ 接 SPT 门控 → 级联/快控制器 → deadline/批处理 → 成本与可信度评测 → 调参。
- **风险**：缓存陈旧、级联抖动、动作不连续、GPU 争用、官方可信度下降。缓解：状态偏差检查/短有效期；固定节奏+滞回；RTC/REMAC 拼接+平滑；分端口队列/隔离；若异常回退安全模式。
- **预期收益**：慢调用 -50%、GPU/机器人 ≤1、p95 稳定；释放时间做恢复/更多尝试；支撑可部署单位经济。

### I4. JSP：Joint Skill Selector–Policy Training（P1）

- **动机**：TabTabTab 分开训 orchestrator 与 policy，明确指出二者应联合训练；选步 93.7% 但终止 17%→90%；9B VLM 与 policy 不共享表征、成本高。
- **与现有方案的差异**：不是独立 9B VLM orchestrator + 独立策略；是共享骨干/表征 + selector/SPT/action 三头，技能 token 条件化；教师蒸馏到 1–3B 或共享骨干；可选技能级 RL。
- **技术可行性**：中。共享骨干多任务训练常见；难点是闭环复合误差与联合训练稳定性；可先离线/分阶段/DAgger，不必一开始端到端 RL。
- **所需资源**：数据：演示 + 边界/技能标签 + 闭环失败日志；算力：8×A100/H100 训练，蒸馏/学生模型；接口：同一 policy 服务，selector/SPT 在服务内；若规则要求单网络，保持一套权重/共享适配器。
- **落地步骤**：S1 离线标签 → S2 技能条件 SFT → S3 共享特征联合辅助 → S4 DAgger 闭环 → S5 可选技能级 RL/DPO。
- **风险**：复合误差、训练不稳定、标签噪声、规则（多模块/多模型）风险。缓解：分阶段/EMA/梯度裁剪；selector 不确定回退教师；技能适配器共享而非任务专用；先离线 RL/过滤 BC。
- **预期收益**：减少独立 VLM 成本；提升终止/技能切换一致性；长期可做技能级 credit assignment。

### I5. RFR：Real-Failure Recovery & Fault Monitor（P1）

- **动机**：human_1/human_4 会回滚已完成子目标；成功-only 数据无恢复样本；TabTabTab 评测日夹爪故障靠人工监控发现；真实机器人平滑指令、policy 反向率 61–69%；仿真恢复不迁移。
- **与现有方案的差异**：不是 3DGS/大规模仿真恢复；是真机失败日志 + 轻量恢复技能 + 命令/观测故障监控 + 让行/重做；仿真仅压力测试。
- **技术可行性**：中高。故障监控用现有夹爪/EE/动作信号即可；恢复技能可用脚本/BC/少量真机数据；难点是真机失败数据获取与恢复安全性。
- **所需资源**：数据：真机失败/干预日志（自有 G1/评测，遵守规则）；算力：轻量训练/推理；接口：需要观测夹爪/EE/动作、可记录日志；恢复动作走现有 action 接口。
- **落地步骤**：实现故障/停滞/回滚检测 → 定义恢复技能与安全前提 → 真机采恢复数据/脚本验证 → 接入元控制器 → 限次/回退/安全评估。
- **风险**：恢复破坏其他子目标、误报、真机数据少、硬件故障不可控。缓解：SPT 复验+安全前提+限次；恢复前退到安全位；故障只标记/通知不盲目重试；真机数据不足时保守恢复。
- **预期收益**：human 干扰下步骤分/成功率提升；减少硬件故障浪费；真机数据飞轮。

### I6. SBD：Skill-Balanced Data Curriculum（P1）

- **动机**：TabTabTab 用任务级 $\sqrt{\text{data size}}$ 采样；32 任务共享技能，但数据量/难度不均；低数据任务/稀有技能（插入、旋转、折叠、倾倒）容易被大任务淹没。
- **与现有方案的差异**：不是任务均衡或简单上采样；是技能级采样 + rubric 权重 + 技能课程（先抓放，后接触/变形/双手）+ 任务上下文保留。
- **技术可行性**：高。只需 SkillGraph 统计与采样权重；可与任何策略训练结合；风险低。
- **所需资源**：数据：SkillGraph 统计；算力：无额外；接口：无。
- **落地步骤**：统计每技能数据量/难度/权重 → 设 $p(s)\propto N_s^\alpha$ + 下限/上限 → 任务上下文混合 → 课程阶段 → 消融。
- **风险**：过采样导致过拟合/遗忘；技能标签错误。缓解：温度/上限、任务混合、held-out 闭环评估、抽检。
- **预期收益**：低数据任务提升、训练更稳、评测更可解释。

### I7. PCG：Perception Canonicalization & Skill Grounding（P2）

- **动机**：TabTabTab 相机 FOV 不匹配使 policy 几乎不可用；道具差异大多可泛化但背景/未见物体/人类干扰仍需处理；官方 unseen_object 会删改对象；颜色/位置任务需要鲁棒感知。
- **与现有方案的差异**：不是把开放词表检测当核心；是 FOV/裁剪/色彩/背景规范化 + 技能参数 grounding + 缺失物体/OOD 检测；轻量、可回退。
- **技术可行性**：高。相机标定/裁剪/归一化是工程；GroundingDINO/SAM 可离线/低频；可蒸馏进策略。
- **所需资源**：数据：标定/演示帧统计；算力：检测器低频/共享 GPU；接口：图像 resize/裁剪需与 metadata 一致；不依赖 task id。
- **落地步骤**：相机自检/标定 → canonical crop/resize → 色彩/背景归一化 → 技能参数 grounding → 缺失/OOD 门控 → 训练增强。
- **风险**：检测器延迟、遮挡、规则（外挂模块）、过度依赖 HSV。缓解：低频/蒸馏、多相机、概率门控、HSV 仅辅助。
- **预期收益**：跨相机/背景鲁棒；未见物体/缺失对象不空抓；提升真实部署泛化。

### I8. EVA：Evaluation Harness & Power Analysis（P2）

- **动机**：TabTabTab 测得 17% 场景翻转、100 episodes 只能分辨 ~12 个百分点；官方每任务 10 次噪声大；没有可靠评测就会追“运气更好的模型”。
- **与现有方案的差异**：不是只看官方总分；是配对种子/冻结基准/技能级指标/失败分类/功效分析/回归测试。
- **技术可行性**：高；纯工程/统计。
- **所需资源**：数据/算力：评测 episodes；接口：本地 stub/回放。
- **落地步骤**：建冻结基准（in-distribution/OOD）→ 配对评测 → 技能级指标 → 功效分析/样本量 → 失败分类 → 版本锁定。
- **风险**：基准过拟合/分布偏移；评测成本。缓解：多基准/定期换场景/只信大效应；优先 hard 任务快速迭代。
- **预期收益**：研究迭代效率与结论可信度；避免被噪声误导。

### I9. ASA：Action Smoothness & Actuator-Aware Post-Processing（P2，可并入 RFR/接口）

- **动机**：真实机器人平滑指令；TabTabTab policy 反向率 61–69% vs 人类 <1%；仿真掩盖抖动；官方记录动作规律性。
- **与现有方案的差异**：不是只做推理低通；是训练期反向/抖动惩罚 + 推理期时序集成/RTC 拼接 + 仿真执行器平滑建模。
- **技术可行性**：高；低风险快速见效。
- **所需资源**：数据：无；算力：无额外；接口：动作后处理需保持形状/dtype/规律性。
- **落地步骤**：统计动作反向率/jerk → 加训练正则 → 推理低通/时序集成 → 真机验证接触任务不被过度平滑 → 与缓存/级联联合调参。
- **风险**：过度平滑导致接触任务迟钝；与缓存 chunk 边界冲突。缓解：按技能调节平滑强度；RTC/REMAC 拼接；真机消融。
- **预期收益**：真实执行更稳、减少抖动/故障、提升动作规律性可信度。

## 14. 资源、成本、商业模式与计划

### 14.1 资源

- **数据**：官方 32k 演示 / 169h（Apache-2.0）+ SkillGraph 标注 + 真机失败/恢复日志（少量、主动学习）；仿真仅压力测试/低 gap 增强（可选）。
- **算力**：训练 8×A100/H100（参考 TabTabTab 32 任务 128k steps/21 天 8 卡；可先用 LoRA/小模型）；SPT/selector 单卡数小时；服务 H20/H100，目标 ≤1 GPU/机器人；3DGS 不再作为核心，省掉大量算力。
- **接口**：严格遵守 metadata 固定 $T_a$/obs/image_resize、N 端口、状态隔离、token、延迟/动作规律性；服务内可放 SPT/selector/缓存，必要时蒸馏进策略。
- **人力**：2–3 人：① 策略训练/技能条件 SFT；② SPT/SkillGraph/评测；③ 服务/LSS/RFR/接口。或 3–4 人加真机数据采集。

### 14.2 计划（MVP 6 周 / 完整 10 周）

| 周 | MVP（6 周） | 完整（10 周） |
|---|---|---|
| W1 | 基线复现 + 修工程坑 + SkillGraph 解析 | 同左 + 评测 harness/功效分析 |
| W2 | SPT 离线训练 + 共形校准 + 边界标注 | 同左 + 技能条件策略 SFT 启动 |
| W3 | 技能条件策略 SFT（SBD）+ SPT 接入 | 同左 + 联合训练/蒸馏 |
| W4 | LSS 固定 $T_a$/缓存/切片 + p95 测量 | 同左 + 级联/快控制器/成本优化 |
| W5 | 闭环评测 + 消融（SPT/LSS/SBD） | 同左 + JSP DAgger + RFR 真机恢复 |
| W6 | 全 32 任务评测 + 报告 | 同左 + PCG/ASA + 完整消融 + 最终提交 |

**MVP**：SKT + SPT + LSS（固定 $T_a$/长计划/缓存）即可验证“终止更快、慢调用更少、成功率不降”；不依赖仿真、不依赖 RL、不依赖新真机数据。若时间/算力有限，先做 MVP。

### 14.3 单位经济与商业模式

- **成本基线（示意）**：TabTabTab 式 8 机器人 × 3 张 H20 × 4h ≈ 96 GPU·h；若 24 张 H20 按云价计，成本不低。RAPID-SKILL 目标 8 机器人 × ≤1 张 H20 ≈ ≤32 GPU·h，slow calls -50%，若成功率还提升，success per GPU·h 可提升 ≥2–3×。
- **技能资产**：SkillGraph + 技能库 + 恢复技能可跨任务/物体/本体复用；新任务只需少量技能级数据，降低数据采集/训练边际成本；可作为开源生态资产（标注/harness）与商业差异化层（SPT/selector/serving）分开。
- **开放核心**：开源 SkillGraph/评测 harness/部分技能标注，保留 SPT、联合训练、LSS serving gateway、RFR 飞轮作为核心；与 UniBot 平台生态（硬件+数据+评测）互补。
- **数据飞轮**：真机失败/恢复日志 + 主动学习选高价值技能数据；每次评测都产生可复用技能级失败分类；这是长期壁垒（注意规则/隐私/数据归属）。
- **平台背景**：媒体分析认为 UniBot 是宇树从硬件销售走向“硬件+数据+评测平台”的生态动作（新浪财经 2026-07-10；什么值得买 2026-07-13，检索 2026-12-22）；可部署的单位经济与技能复用正好契合平台逻辑，但不要把媒体推测当官方规则。

## 15. 风险、假设、诚实边界与 kill criteria

### 15.1 规则与证据边界

- 官方参赛手册（Feishu 中文/英文）截至检索日不可访问；本文按“允许公开预训练权重 + 官方数据 + 服务内多模块（TabTabTab 实际使用 WAM+Qwen orchestrator 并通过评测）”的乐观假设设计；规则可访问后立即核验。若禁止多模块/外部权重/仿真，保留 fallback：单骨干 + 蒸馏 SPT/selector，纯官方数据。
- 官方 leaderboard/runs 仍 “Coming Soon”；TabTabTab 31.6%/52.1 为团队自报（2026-12-18），不是官方榜单名次；不将其当作“榜首”或官方基准，只作为强队公开证据。
- 官方每任务 10 次、180s、5 类泛化来自 TabTabTab 对规则的理解；官方页面确认 5 类泛化、32 任务、成功率+步骤分，但细节以手册为准。
- 所有预期目标为假设；必须以本地/官方评测验证。

### 15.2 技术风险

- **SPT 伪标签/边界模糊**：折叠、倾倒、拉链等边界可能模糊；用物体状态验证、共形、滞回、人工抽检；若边界 F1<0.8 或下游无增益，回退到“子任务 prompt + VLM 终止”基线，仅保留 SPT 作为辅助。
- **缓存/级联**：若慢调用减少导致成功率下降或动作规律性/延迟波动变差，关闭缓存/级联，退回每 chunk 调慢模型；官方可信度优先。
- **联合训练**：若不稳定/复合误差，退回分阶段/独立 selector + SPT；不强行端到端。
- **真机失败数据不足**：恢复技能退化为脚本/保守让行；不把仿真恢复当主数据。
- **单模型约束**：技能适配器共享、无 task id；若规则严格单网络，蒸馏 SPT/selector/快控制器进策略；保持一个 policy 类/服务。
- **硬件故障**：监控/记录/通知，不盲目重试；评测日故障可能由主办方重跑，需保留证据。
- **仿真 gap**：不作为主训练；只在低 gap 刚性任务做压力测试；真机抽检。
- **评测噪声**：17% flip；内部 100+ episodes、配对、3 seeds、95% CI；官方 10 次/任务需谨慎解读。
- **数据/模型许可**：官方数据集 Apache-2.0；FLUX 3 Action/Qwen/OpenWAM 等许可以实际仓库为准；参赛前核验。

### 15.3 Kill criteria（提前设定，避免自欺）

1. SPT 技能边界 F1 < 0.8，或终止延迟不优于 9B VLM/固定切换 → 回退子任务 prompt + VLM 终止，SPT 仅做进度监控。
2. LSS 缓存/级联使成功率下降 >3 个百分点或 p95/动作规律性明显变差 → 关闭缓存/级联，只保留固定 $T_a$/长计划。
3. 技能条件策略在 32 任务上不优于整任务/子任务 prompt（配对 100 episodes 无显著提升）→ 保留子任务 prompt，SKT 仅用于采样/评测。
4. JSP 联合训练不稳定或 DAgger 无增益 → 保持独立 selector + SPT。
5. 真机恢复数据不足/恢复破坏进度 → 只保留 YIELD/故障监控，不做主动恢复。
6. 若官方规则禁止多模块/外部预训练/仿真 → 切换单骨干蒸馏 + 官方数据 fallback。

## 16. 来源（检索日期 2026-12-22）

1. UniBot World Challenge 首页/挑战页：https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html （32 任务、32k 演示/169h、5 类泛化、单模型、成功率+步骤分；检索 2026-12-22）
2. 排行榜/Runs 页（显示 Coming Soon）：https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html （检索 2026-12-22）
3. 官方逐任务 rubric：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json ；/color_arrangement/info.json ；/fold_towel/info.json ；/plug_in_ethernet/info.json （检索 2026-12-22）
4. 提交模板/接口：https://github.com/unitreerobotics/unibot_submission （README；metadata/get_action/reset、N 端口、状态隔离、延迟/动作规律性；检索 2026-12-22）
5. 数据集 collection：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 repo；检索 2026-12-22）；规模/格式二手汇总：https://kineticblocks.com/open-data/unitree-unibot-v1-challenge （169h、33,276 episodes、4 相机 30fps、LeRobot v3、Apache-2.0；检索 2026-12-22）
6. TabTabTab 复盘：https://tabtabtab.ai/blog/unibot-challenge （2026-12-18；31.6% 成功率/52.1 进度、FLUX 3 Action、Qwen3.5-9B orchestrator、子任务 prompt 0.19→0.76、终止 17%→90%、16/32 缓存、24 张 H20、真机数据、17% flip、相机 FOV/夹爪故障；检索 2026-12-22）
7. UnifoLM-WLA-1.0：https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base （6B、约 2500h、64 任务、30 步 chunk/4 步去噪、24GB 微调；检索 2026-12-22）
8. 低延迟动作块/执行：RTC https://www.pi.website/research/real_time_chunking （arXiv:2506.07339）；REMAC https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf ；AAC https://openaccess.thecvf.com/content/CVPR2026/papers/Liang_Adaptive_Action_Chunking_at_Inference-time_for_Vision-Language-Action_Models_CVPR_2026_paper.pdf ；RACE https://proceedings.iclr.cc/paper_files/paper/2026/file/fab80bb9d97e9b9ff5c19f91f72838c6-Paper-Conference.pdf ；PTS https://arxiv.org/html/2611.01390v1 ；ChunkAct https://arxiv.org/html/2610.18874v1 （检索 2026-12-22）
9. OpenWAM（二手报道/仓库）：https://www.aiman.world/blog/open-source-robot-track-2026-09-22 ；https://github.com/OpenWAM-Official/OpenWAM （检索 2026-12-22）
10. 平台/商业背景（媒体，非官方）：新浪财经 2026-07-10 https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml ；什么值得买 2026-07-13 https://post.smzdm.com/p/aom7nmp7 ；ZOL 2026-07-11 https://ai.zol.com.cn/1213/12132097.html （检索 2026-12-22）
11. 参赛手册（Feishu，当前不可访问，待核验）：中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh

## 17. 一句话下注

**押注：把官方 rubric 变成“共享技能词表 + 轻量技能进度/终止头 SPT”，让慢 WAM 只在技能边界/异常调用、技能内用缓存与快控制器闭环；先用它把 TabTabTab 式 52.1 进度中“已完成但没切步/没恢复”的损耗转成成功率，再用技能级缓存/级联/蒸馏把 3 GPU/机器人压到 ≤1 GPU/机器人——这是同时命中低延迟推理、技能学习与可部署单位经济的一个点。**
<!-- ARTIFACT:END -->
