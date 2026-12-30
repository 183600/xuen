# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 迭代 E（UniBot-V1 参赛策略研究；灵感词：双臂协调 / 基准测试 / 最小可行产品）

> 检索日期：2026-12-30。迭代 A–D 确立的「证据 → 假设 → 创新清单 → 押注」格式与 I1/I3/I5/I10/I11/I12/I13/I14/I15/I16 全部**保留并深化**；本轮按新灵感词新增 **I17「双臂角色-接触协调层（BRCC）」**与 **I18「72 小时 MVP 垂直切片 + 分数阶梯」**；正式删除 I4（双臂双流专家，原观察池），双臂方向升级为 I17；按 TabTabTab 实测统计功效**重订 I16 冻结基准的样本量与门禁**（正式修剪「20 eps 下成功率的 2 pt 回归门禁」），并按实测机器人平滑滤波**收窄 I12 的微抖动投入**。前序删除项维持删除。

## 1. 赛事情报核实（截至 2026-12-30）

### 1.1 官方与接口复核（直读/API 核验）

- **挑战页**（[challenges.html](https://unibot.unitree.com/challenges.html)，webfetch 直读）仍为 **32 任务 / 32,000 演示 / 169 小时**，明确三类能力：抓取、放置、**双手协调**。参赛流程不变：注册 → 提交模型 → 预约测试 → 本地部署 observation→action API → 官方侧真机自动连接评测 → 成功率与步骤分实时上榜。
- **排行榜与 Runs**（[leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html)，webfetch 直读）：仍为 **Coming Soon**，无官方名次数据；榜单结论继续只引用公开博客/第三方快照，不当作官方榜单。
- **提交接口仓库**（[unibot_submission](https://github.com/unitreerobotics/unibot_submission)，GitHub API + raw 直读）：仓库仍只有 2 个 commit（2026-06-26 first commit；2026-08-21 v2：观测偏移堆叠 + 图像缩放 + 序列化调整）。**新变化**：2026-12-22 出现外部 PR #1「Add policy interface conformance test suite」（`palontologist`，状态 **open，未合并**），新增 `tests/test_conformance.py` 208 行、9 条 stdlib unittest：metadata 字段、`obs_delta_indices` 偏移/语言键、image_resize、动作键/形状/dtype/token、WebSocket 端到端往返——动机明确写着「serving a live policy 时遇到集成失败」。可作为我方 CI 的**可执行契约文档**（需 vendor，不假设官方合入）。
- **官方本地验证工具已存在**：`example/example_env.py`（按 metadata 生成规范形状的零值观测，并按与生产评测同款规则校验 token/metadata/action）；`example/run_client.py` 默认只跑 **5 步** get_action→step 往返并打印每步与汇总延迟。它**不回答**官方评测器是否在 chunk 执行中/后重询、是否流水线重叠——E0-6a 仍列为开放项，但 TabTabTab 给出了现场级旁证（§1.2）。
- **HF 合集**（[collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset) API 直读）：32 个 G1_Dex1 数据集，合集更新 Sep 11、各数据集 Modified Oct 14，与迭代 C/D 一致；另有 `G1_Dex1_DiverseManip_DualArm_128x128` 等历史双臂数据可作辅助分析素材（非本赛训练集）。
- **规则手册**（飞书短链 `Uz7...`/`ZNH...`）：webfetch 仍无法读出正文，继续列为开放项；所有规则数字均以挑战页与公开报道为准，不臆测。

### 1.2 公开方案新证据（本轮最重要的三份材料）

1. **TabTabTab 复盘全文**（[blog](https://tabtabtab.ai/blog/unibot-challenge)，2026-12-18，经 r.jina.ai 直读）：最终 **成功率 31.6%、平均进度分 52.1**，32 任务中有 19 个至少成功一次；8 台 G1 并行 4 小时，24 张 H20（每机器人 2 张 policy + 1 张 orchestrator），一次 policy 调用约 1 s。关键教训：
   - **整任务 prompt 在 32 任务下塌缩，子任务 prompt 极大缓解**：Pi0.5 在 32 任务下，整任务 prompt 的 ColorArrangement 进度 0.19、成功率 0/100；子任务 prompt 进度 **0.76**、成功率 **31/100**（10 任务时反过来是整任务更好）。最终 32 任务 FLUX 模型用子任务 prompt 在 ColorArrangement 达到 1.00。
   - **难的不是选对子任务（93.7%），而是知道子任务何时结束**：早期 orchestrator 对已完成步骤只有 17% 会切换，最终版提到 90%。Qwen3.5-9B LoRA orchestrator 每 16 个控制 tick（约 0.5 s）看一次相机；FLUX 一次规划 32 步（约 1 s），但**对机器人声明只服务 16 步**：机器人每 0.5 s 再问一次，orchestrator 每 16 tick 有新鲜观测，FLUX 每两次请求才真正推理一次，其余用缓存计划。这是 I5/I11 的现场验证。
   - **统计功效是硬约束**：同一 checkpoint 在同一场景重跑，约 **17%** 的场景会在成功/失败间翻转；按 5% 假阳性、80% 功效，20 eps 只能可信地分辨 **25.8 pt** 差异，50 eps→16.3 pt，100 eps→11.5 pt，400 eps→5.8 pt。进度分比成功更平滑、更早动，因此他们日更看进度、里程碑看成功。
   - **真实机器人已自带平滑滤波**：策略指令方向反转率 61–69%，人类遥测 <1%；但 Unitree 的 IK/WeightedMovingFilter（0.4/0.3/0.2/0.1，30 Hz）保留 97% 的 chunk 净位移、滤掉 7–15 Hz 抖动，动作臂实际仍平滑。微抖动不是首要矛盾，**chunk 边界/粗粒度运动与接触相位**才是。
   - **其它**：sim replay 混训在 sim 内涨到 ~80% 但真机不迁移，故最终只训真数据并放弃 RL 计划；绝对/相对动作差异小，joint vs EE 取决于底座预训练（UniFoLM-VLA 偏 EE、Pi0.5 偏 joint）；归一化统计属于模型的一部分，错配会静默失败；官方现场出现过右夹爪「反复下发闭合但观测不动」的硬件故障，靠实时监控发现并让官方修复重跑。
2. **found34 进展与审计**（[PROGRESS.md](https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md)、[supervisor audit](https://github.com/palontologist/unibot-muscle-memory/blob/main/docs/supervisor-audit-20261222.md)，2026-12-22 直读）：32 任务 Brain Router + 阶段 engram + 夹爪接触监督 + ColorArrangement 视觉伺服，T06 现场 7 个长 episode 中 2 次 100/100、4 次 60/100。审计暴露系统性问题：**10 个任务监督器从未见到闭合命令**（如 DisconnectEthernet、HangCup、PaperCupStacking、PlugCharger、PlugInEthernet、PourOutMedicine、StoreEarphones、SyringeWaterTransfer），**3 个任务有闭合但 0 次验证抓持**，**6 个任务夹爪宽度尺度失配**（ConveyorSorting、DisconnectEthernet、HangCup、PickOutBatteries、PlugInEthernet、SyringeWaterTransfer），**9 个任务的阶段标签是按轨迹百分位硬切**（ArrangeTestTubes 99.9%、PaperCupStacking 99.8%、PourOutMedicine 99.8%、SpellRobot 95.8%）。这既证明「阶段标签+接触闭环」路线有效，也证明**夹爪/阶段标定错误是普遍且可系统修复的**。
3. **LingBot-VLA 2.0 出现公开 UniBot 基线**：基础模型（[arXiv 2607.06403](https://arxiv.org/abs/2607.06403)，60k 小时、20 种构型、G1 30 Hz；4090D 10 步去噪约 130 ms）已有社区全量 UniBot LoRA（[ezhoureal/lingbot-vla-v2-unibot-lora](https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora) 直读数据卡）：32 任务 33,276 episodes，rank 64、65M 可训参数 / 6.3B 总量，10K steps，单张 RTX 4090，val/loss 0.085；ArrangePlates 开环 MSE 0.229 / MAE 0.176，约 0.35 s / 50 步 chunk。含义：**微调底座本身已接近「commodity」**，差异化转向数据审计、双臂/接触控制、阶段编排、标尺与工程。E0-9 底座横评应加入 LingBot-VLA 2.0（成本最低）。另：第三方 RoboColosseum G1 榜（[leaderboard](https://robocolosseum.ai/leaderboard?robot=g1&track=fine-tuning)，检索 2026-12-30）显示 6 个 checkpoint、750 次试验中最佳 full success 仅 12%、中位进度 21%——再次印证「进度分远高于成功率、接触型任务极难」。

### 1.3 「双臂协调」的量化审计（本轮原创分析，探索性）

用 found34 公开的 32 个 `manifest.json`（[tasks/](https://github.com/palontologist/unibot-muscle-memory/tree/main/artifacts/unibot/brain/tasks)）对每任务手部使用启发式聚合（2026-12-30 抓取计算，脚本结果见产物区）：

- 32 任务共 21,962 次闭合事件，其中标记为「both」的近似同时双手闭合仅 **285 次（1.3%）**；仅 **10/32** 个任务出现过 any-both（PlugInEthernet 154、ZipUp 38、ToolboxStorage 35、FoldTowel 33、其余 ≤9）。
- 单手主导极强：**15 个任务右手主导、7 个左手主导、10 个任务未检出闭合事件**（后者与 found34 审计的监督器失效/数据接触标签缺失任务高度重合）。极端偏置：PackBag 右手 1053/1067、PackPhone 左手 1000/1016、HangCup 右手 648/651、FruitCollection 右手 981/1050。
- **解释边界（诚实记录）**：该计数是启发式「闭合命令聚类 + 左右手计数」，`both` 只统计双手同时闭合，**会低估**「一手扶稳、一手操作」「一手持物、一手旋拧/插拔」等不闭合支撑型双臂协调；`none` 也包含检测器漏检（如 PaperCupStacking、PourOutMedicine），不等于双臂任务不存在。但它足以说明：**公开数据存在强单手偏置与极稀有的显式双手同时闭合样本**，HuGEM 的「60.6% 右手起始、策略学到手别捷径、终态成功掩盖错误手/漏 handover」在 UniBot 同样高度可疑。需 E0-13 用状态轨迹（速度共激活、handover、角色）做更完整的双臂画像。

### 1.4 双臂协调与基准/编排文献（arXiv API 核验，摘要级）

- **Co-VLA**（[2606.20285](https://arxiv.org/abs/2606.20285)）：显式结构先验的双臂 VLA，把单体动作头换成 Structured Action Expert；共享 latent 表协调意图、残差 latent 表各臂调整；部署时 Latent-Aware Controller 在关节指令层调节同步强度/不对称/平滑/安全。紧协调任务 +27% 成功率，OOD 真机 13%→27%，耗时最多 −25%。
- **Duo**（[2611.32108](https://arxiv.org/abs/2611.32108)）：双臂各一个动作 token/时间步，在 flow matching 中做跨臂 attention；RoboTwin 2.0 上给 FLOWER +12.55 pt、π0.5 +9.02 pt；真实任务优于 π0.5；消融表明跨臂 attention 是增益来源。
- **DexDual**（[2612.36161](https://arxiv.org/abs/2612.36161)）：双臂协作模式 embedding + 接触引导的自适应维度 flow matching；DexJoCo 五个双臂任务 object/full randomization 平均 56.67%/41.73%，比 π0.5 高 24.77/23.43 pt。
- **SkilledVLA**（[2611.41634](https://arxiv.org/abs/2611.41634)）：把经典技能作为 VLA 的额外分类/参数头直接调用；G1 双臂 pick–handoff–toss 从 5%→60%，toast preparation 20%→50%，优于分层 VLA 与 VLM orchestrator。
- **HS-MoDP**（[2610.26169](https://arxiv.org/abs/2610.26169)）：独立训练各臂技能再并发组合，会互相干扰；双臂提篮（共享负载）明显弱于单臂技能——**双臂不是两条单臂策略的并集**。
- **HANDOFF**（[2606.06493](https://arxiv.org/abs/2606.06493)）：G1 双臂 handover 77.6%，而 bilateral pick–place 100%——handover 是独立难点。
- **HuGEM**（[2612.05026](https://arxiv.org/abs/2612.05026)）：33,365 条 G1 真机演示、13,667 条含 handover、60.6% 右手起始；终态成功率 95.8% 时执行细节遵循仅 62.5%，高预算混训甚至 100% 成功但仅 50% 遵循——**只评估终态会掩盖手别/交接错误**。
- **基准生态**：BiGym 2.0（[2610.07594](https://arxiv.org/abs/2610.07594)）20 个 G1 任务、60 条 VR 示教、100 个隐藏种子；VLA 九任务均值 75%、IL 68%、编码 agent 61/65%，并把「左手/右手/双手到达」拆开，说明手别选择与双臂协调应分开评；CoMeBench（[2612.36576](https://arxiv.org/abs/2612.36576)）强调记忆依赖与契约式分阶段评；RoboColosseum 第三方 G1 榜（见上）。这些为 I16 提供「过程指标 + 分层任务 + 基线阶梯」的方法学参照。

### 1.5 勘误与诚实记录

- 用户前提「榜首成功率不到 30%」已略过时：公开博客（非官方榜单）TabTabTab 报 **31.6%** 成功率 / 52.1 进度（2026-12-18）；官方 leaderboard 仍 Coming Soon。以「公开天花板约 30% 上下、进度分 50 左右」为准。
- 上述手别统计来自 found34 启发式 manifest，不是官方标注，也不等于真实 episode 中双臂活动率；只作为「需 E0-13 复核」的线索。
- TabTabTab 的 17% 翻转率是 ColorArrangement/sim 设置下的实测，不能直接外推到全部 32 任务真机；但足以否定「20 eps 测 2 pt 成功差」这类门禁。
- 飞书规则手册仍未直读；PR #1 未合并；官方评测器是否流水线重叠仍未定论（E0-6a）。

## 2. 头部瓶颈拆解（E 版：前 10 条保留 + 第 11–14 条新增）

1–10 保留（不重述）：多任务/长程阶段塌缩、训练/评测分布错配、180 s 墙钟+远程 API+并发、相机/外观域偏移、执行器标定与接触精度、数据标注粗+质量不均、干扰恢复缺失、chunk 边界与运动学病理、0.5–1 s 响应窗口无响应动作、评测标尺问题。

11. **（新增）子任务语义与完成判定**：32 任务下整任务 prompt 会塌缩（0.19 进度、0/100 成功），子任务 prompt 恢复到 0.76/31/100（TabTabTab）；但「知道当前是哪步」易，「知道这步已经完成」难（早期 17% 才切换）。同时 found34 显示 9/32 任务阶段标签是百分位硬切（4 个 >95%）。**阶段标签错误 + 完成判定缺失会把子任务编排变成开环表演**。
12. **（新增）双臂角色与接触协调**：官方明确把「双手协调」列为三大能力；但公开数据显式双手同时闭合只占 1.3%、手别偏置强（15 右/7 左主导），策略容易学成单手捷径；Hs-MoDP 证明独立单臂技能并跑会互相干扰，HANDOFF 证明 handover 远难于双侧独立 pick-place，HuGEM 证明终态评估会掩盖手别/handover 错误。现有公开方案（found34 的 supervisor 是**单夹爪**接触状态机，TabTabTab 是单模型+子任务 orchestrator）均未把「左右手角色分配 + 交叉接触验证 + handover 门控」作为一等对象。
13. **（新增）评测统计功效与噪声**：同一策略同场景重跑 17% 翻转；20 eps 的最小可信差 ~26 pt（TabTabTab 表）。这使「小样本成功率差值」成为噪声放大器，也让许多团队的 A/B 结论不可复现；**进度分/阶段分 + 配对同种子**比纯成功率更有信息量。
14. **（新增）契约与工程冷启动**：TabTabTab 早期全 0% 来自 prompt/相机/归一化/超时/0.69 rad 偏置等一串工程 bug；PR #1 的动机也是「live serving 集成失败」。**能跑通一个契约正确、可观测、可回放的端到端提交本身就是筛选器**，而多数队伍直到模型训完才暴露这些问题。

## 3. 灵感词落点与本轮假设

- **双臂协调** → **I17 双臂角色-接触协调层（BRCC）**，取代原 I4：先做数据审计与运行时可插拔协调层（E0-13/E0-14），再视 E0-9 底座决定是否升级为协调感知动作头（Duo/Co-VLA/DexDual 式）。关键机制：左手/右手/双手角色先验、per-arm 接触 FSM + 交叉门控（支撑臂未验证抓持前不放开操作臂；release 前验证另一臂/目标已承接；handover 专用状态）、夹爪「下发闭合但宽度不变」故障/空抓检测与重试、双手过程指标。
- **基准测试** → **I16 v2 统计修正版**：按翻转率/功效表把里程碑样本量提到 **100 eps/任务**（或配对同种子设计），日常 CI 只对**确定性/契约/进度型指标**设硬门禁，**正式删除「20 eps 成功率 −2 pt 回归」门禁**；加入双臂过程指标（双手参与、handover 成功率、支撑臂验证率）与记忆/长程分层；用公开 G1 基准（BiGym 2.0/CoMeBench/RoboColosseum）做外部口径校准；E0-9 底座横评增加 LingBot-VLA 2.0（公开 LoRA，成本最低）。
- **最小可行产品** → **I18 72 小时 MVP 垂直切片 + 分数阶梯**：把「合法提交 + 可测分数 + 可回放遥测」当作最小有价值产品，而不是玩具。S0 契约验证（官方 example_env/run_client + vendor PR #1 的 9 条测试 + 真实观测回放）；S1 四级分数阶梯 **L0 零动作/保持 → L1 状态最近邻轨迹回放（无学习、CPU、可拿非零进度）→ L2 公开 LingBot-VLA 2.0 UniBot LoRA → L3 我方 I1+I17**；首个真机 slot 只用于测时序/延迟/观测语义（E0-6a），不用于追分。72 小时内拿到基线分数与真机时序备忘录，之后再押模型。

**可证伪假设（H1–H12、H14 保留；H13 修订；H15/H16 新增）：**
- **H13'**（I16 v2，修订）：冻结套件对 ≥3 个底座的进度分有 ≥10 pt 区分度（30 eps 初筛、100 eps 对前二确认）；100 eps 下对 ≥12 pt 成功率差有 ≥80% 功效（配对同种子设计作为方差缩减对照）；对外部 G1 基准可比处秩相关 Spearman ≥0.5；CI 对契约/确定性不变量回归检出 100%，成功率/进度门禁带置信区间、不再使用 2 pt 硬门限。
- **H15**（I17 双臂）：E0-13 在 ≥5 个任务上发现 ≥15% episode 具双臂共激活/交接事件（状态轨迹口径）；运行时协调层在回放中拦截 ≥50% 的「闭合无宽度变化/提前释放/支撑未稳即操作/漏 handover」失败且误干预 ≤5%；双臂子集步骤分代理相对底座 +≥5 pt；双臂过程指标与步骤分代理 Spearman ≥0.5。
- **H16**（I18 MVP）：72 小时内 9/9 契约测试 + 官方 run_client 5/5 通过，延迟 p95 <900 ms，零 NaN/形状错误，reset 可复现；L1 无学习回放在 ≥1 个任务上产生 >0 步骤分；L2 公开 LoRA 在 1 GPU 日内可服务；首次真机 slot 产出 E0-6a 时序定论。
- **H11/H12/H14 保留**（MCAP、slot 纪律、推测执行）；H1–H10 沿用迭代 B/C 门禁。

## 4. 本轮创新清单（E 版）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| **I18** | **72h MVP Vertical Slice + Score Ladder**（契约测试+真实观测回放+L0/L1/L2/L3 阶梯+首 slot 测时序） | 最小可行产品+接口工程 | **P0（新）** | 新增；把「合法可测提交」当最小有价值产品，72h 出基线 |
| **I17** | **Bimanual Role-Contact Coordinator（BRCC）**（状态审计+双臂角色先验+per-arm 接触 FSM+交叉门控+handover 原语；可选协调感知头） | 双臂协调+结构/接口 | **P1（新，本轮押注）** | 新增；取代并删除 I4 |
| **I16** | **Frozen Benchmark v2**（100 eps/配对同种子+进度优先+双臂过程指标+外部校准） | 基准测试 | **P1** | **修订**：删除 20 eps −2 pt 成功门禁；进度分主指标；加双臂指标与统计功效 |
| I1 | **Subtask Orchestrator + Phase/Intervention Policy** | 结构+编排+协作 | **P0 主押注** | **深化**：子任务 prompt（32 任务下 0.19→0.76 证据）+完成判定（17%→90% 的难点）+慢编排 2 Hz |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0 必做兜底** | 深化：吸收「闭合无宽度变化」故障检测（TabTabTab 现场案例 + found34 审计） |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 深化：MockFarm 校准用进度分/配对种子；直接服务 I18 L1 回放 |
| I5 | 固定声明+内部自适应分块 | 接口+结构 | P1 | **深化**：TabTabTab「FLUX 32 步计划/声明服务 16 步/缓存复用」现场验证→two-clock plan cache |
| I11 | Tool-Routed Control Plane | 工具调用 | P1 | 深化：慢编排器（~2 Hz）与技能工具注册表；与 I17 原语/门控解耦 |
| I15 | Real-Robot Slot Discipline | 真机评测 | P1 | 保留；新增「首个 slot 优先测时序/E0-6a」；pre-flight 加双臂夹爪一致性 |
| I12 | Planner-in-the-Loop Trajectory Layer | 运动规划 | P1（预算减半） | **收窄**：实测机器人已有移动平均滤波，微抖动降级；聚焦 chunk 边界/粗粒度连续性与接触段 |
| I9 | Data Quality Flywheel | 数据质量 | P1 | 深化：hand-bias/阶段标签审计纳入质量维度；CI-MSE 保留 |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 保留；触发窗口与 I5 联动；干扰场景加「手别切换」剧本 |
| I14 | MCAP/rosbag2 遥测（外围，热路径零 ROS） | 遥测/回放 | P2 | 保留；I18 先用 JSONL→MCAP 增量，首 slot 前不铺全栈 |
| I13 | RL Recovery Specialist | 强化学习 | P2（加严门禁） | TabTabTab 实测 sim 增益不迁移真机并放弃 RL→仅当 E0-8 sim-real 通过才投算力 |
| I2 | Calib-Canvas | 标定 | P2 | 保留 |
| I7 | 深度/3D 验证（工具化） | 标定 | P2 | 保留（I11 注册表内） |
| I6 | 辅助预训练 | 预训练 | P2 | 保留；公开基线已强→优先级不变 |
| ~~I4~~ | ~~双流双臂专家~~ | — | **删除** | 已由 I17 覆盖（不是双流网络，而是角色-接触协调）；冻结预算释放 |

**组合**：`I18 72h MVP+L1 回放+契约测试（D1–D3）→ E0-6a/首 slot 测时序 → E0-13 双臂状态审计 + I17 v0（首周）→ I3+I10+I16 v2 套件（W1）→ I12(a)+E0-14+E0-9（含 LingBot）→ I1 子任务编排+I11（W2–3）→ I15 pre-flight→I17 运行层（W3）→ I5 plan cache（接口定版后）→ I17 v1 动作头（仅当 v0 证据足够）→ I9/I13/I6/I2 后台`。

## 5. 修剪记录（本轮增量）

- **删除 I4「双流双臂专家」**：连续多轮无独立证据，双臂方向已由 I17 以更可验证的形式（数据审计→运行时协调→可选架构头）覆盖；释放 ID 与预算。
- **删除「20 eps 套件上的成功率 −2 pt 回归门禁」**：17% 翻转率下 20 eps 最小可信差 25.8 pt，该门禁只有噪声；改为进度/确定性指标门禁 + 100 eps（或配对种子）里程碑成功判定。
- **收窄 I12 的微抖动治理**：真实 G1 的 IK/moving-average 已滤掉 7–15 Hz 抖动（方向反转 61–69% 仍保持 97% chunk 净位移），不再把「反转率<10%」当高优先目标；保留 chunk 边界与粗粒度轨迹整形，预算减半。
- **压低 sim-mix/RL 预期**：TabTabTab 实测 sim replay 混训真机不迁移并放弃 RL 计划 → I13 改为门禁制（E0-8 不过不投），I6/I13 不占主线程。
- **收敛 LLM 在环**：不把 LLM 放进 30 Hz 回路；但采纳 TabTabTab 验证过的**2 Hz 慢编排（子任务选择+完成判定）**作为 I1/I11 的组成部分（与既往修剪一致：慢编排≠实时 LLM 路由）。
- 维持迭代 B/C/D 全部修剪：ROS 2 热路径、自建真机评测台、固定 32 步开环、外部视频混训动作、纯 sim 主提升、现场标定板依赖等。

## 6. 下轮迭代入口（留给下一灵感词）

1. I18 结果：契约 9/9、L1 回放分数、L2 公开 LoRA 延迟/显存/许可、首个 slot 的 E0-6a 时序结论（是否流水线、chunk 后重询延迟、hold 行为）。
2. E0-13 双臂画像：32 任务的状态级共激活/handover 表 → I17 的 bimanual 子集与角色先验；E0-14 replay 拦截率。
3. I16 v2：配对同种子 vs 独立种子的方差对比；30/100 eps 两阶段套件跑通；进度分与官方步骤分的相关校准。
4. I1 子任务完成判定 v0：从状态/接触事件训练轻量完成分类器，回放评估「步骤切换准确率/过早切换率」；对齐 TabTabTab 17%→90% 的教训。

## 7. 来源汇总（检索日期均为 2026-12-30）

**官方/接口/数据（直读或 API 核验）**
- 挑战页 https://unibot.unitree.com/challenges.html ；排行榜 https://unibot.unitree.com/leaderboard.html ；Runs https://unibot.unitree.com/runs.html （均 webfetch 直读，榜单/Runs Coming Soon）
- 提交接口仓库 https://github.com/unitreerobotics/unibot_submission （2 commits：2026-06-26 / 2026-08-21；PR #1 conformance tests 2026-12-22 open 未合并：https://github.com/unitreerobotics/unibot_submission/pull/1 ；example/example_env.py、example/run_client.py 直读）
- HF 合集 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 数据集；API 直读）
- found34 进展与审计：https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md ；https://github.com/palontologist/unibot-muscle-memory/blob/main/docs/supervisor-audit-20261222.md ；32 任务 manifest https://github.com/palontologist/unibot-muscle-memory/tree/main/artifacts/unibot/brain/tasks ；live flights MCAP https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- TabTabTab 复盘 https://tabtabtab.ai/blog/unibot-challenge （2026-12-18，经 https://r.jina.ai/https://tabtabtab.ai/blog/unibot-challenge 直读）
- 公开基线 LingBot-VLA 2.0 UniBot LoRA https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora ；LingBot-VLA 2.0 技术报告 https://arxiv.org/abs/2607.06403 ；官方博客 https://www.robbyant.com/blog/3509baf7756346d5b95482b30fdfd8d9
- 第三方 G1 榜 RoboColosseum https://robocolosseum.ai/leaderboard?robot=g1&track=fine-tuning （检索可见最佳 full success 12%、中位进度 21%、750 trials）
- 规则手册（飞书，仍未能读正文）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh

**本轮新增文献（arXiv API/HTML 摘要级核验）**
- 双臂协调：Co-VLA https://arxiv.org/abs/2606.20285 ；Duo https://arxiv.org/abs/2611.32108 ；DexDual https://arxiv.org/abs/2612.36161 ；SkilledVLA https://arxiv.org/abs/2611.41634 ；HS-MoDP https://arxiv.org/abs/2610.26169 ；HANDOFF https://arxiv.org/abs/2606.06493
- 数据/基准：HuGEM https://arxiv.org/abs/2612.05026 ；BiGym 2.0 https://arxiv.org/abs/2610.07594 ；CoMeBench https://arxiv.org/abs/2612.36576
- 沿用（迭代 A–D 已入库）：MolmoB0T、HubEgo-100K、AutoEval、RoboArena、R2S-Eval、CI-MSE、Active Factor Eval、InterventionBench、组合泛化、RL×VLA 八篇、VLA-GAUGE、底座 UnifoLM-VLA-0 / MolmoAct(2) / WALL-OSS-1.0 / DreamZero / FLUX 3 Action 等（见前轮 §7）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 迭代 E（UniBot World Challenge 策略产物）

> 与想法区（迭代 E）配套；来源与检索日期见想法区 §1/§7（2026-12-30 直读或 arXiv API 核验）。
> 结论先行：**保留 I1/I3/I10 主骨架，新增 I18「72h MVP 垂直切片 + 分数阶梯」作为 0–3 天第一动作（官方契约测试 + 真实观测回放 + L0/L1/L2/L3 阶梯，首个 slot 先测时序不追分），本轮单点押注 I17「双臂角色-接触协调层 BRCC」——用状态审计证实/修正公开数据的单手偏置（1.3% 双手同时闭合、15 右/7 左主导、10 任务未检出闭合），以 per-arm 接触 FSM + 交叉门控 + handover 原语先做零重训运行时层，再视底座决定是否上协调感知动作头；同时按 TabTabTab 实测 17% 翻转率重订 I16：删除 20 eps 下的 2 pt 成功率门禁，改为进度分主指标、100 eps/配对种子里程碑与双臂过程指标。正式删除 I4，收窄 I12 微抖动投入，压低 sim-mix/RL 预期。**

## 1. 基线事实卡（增量 E；未列出的沿用迭代 B/C/D）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 公开天花板（新） | TabTabTab 2026-12-18 复盘：成功率 **31.6%**、平均进度 **52.1**、19/32 任务至少成功一次；8 机器人并行 4 h；24 张 H20（每机器人 2 policy + 1 orchestrator）；单次 policy 调用 ~1 s | 非官方榜单（官方 leaderboard/Runs 仍 Coming Soon）；用户「<30%」约略过时，按「~30% 上限、进度 ~50」校准目标 |
| 子任务 prompt（新） | Pi0.5 32 任务：整任务 prompt 进度 0.19、成功 0/100；子任务 prompt 进度 0.76、成功 31/100；10 任务反而整任务好。FLUX 32 任务+子任务在 ColorArrangement 达 1.00 | 子任务标签必须干净（found34 审计 9 任务百分位硬切，4 个 >95%）；「选对步骤」93.7%，「判定步骤完成」早期仅 17%、最终 90% |
| chunk/编排时序（新） | FLUX 规划 32 步（~1 s），对机器人只声明服务 16 步（~0.5 s）；每两请求推理一次，其余回缓存；orchestrator 每 16 tick 看一次相机 | 现场验证「长计划+短声明+缓存复用」；与 I5 推测执行/缓存同向；官方评测器是否流水线仍未定（E0-6a） |
| 评测统计功效（新） | 同 checkpoint 同场景重跑 17% 翻转；最小可信差：20 eps 25.8 pt、30 eps 21.1、50 eps 16.3、100 eps 11.5、400 eps 5.8（5% 假阳性/80% 功效） | 20 eps 下的「2 pt 回归门禁」无意义，已删；进度分更平滑，用于日更；成功用 100 eps/配对种子做里程碑 |
| 真机滤波（新） | 策略方向反转 61–69%（人遥测 <1%），但 Unitree IK/WeightedMovingFilter（0.4/0.3/0.2/0.1）保留 97% chunk 净位移、滤掉 7–15 Hz dither | 微抖动治理降级；I12 聚焦 chunk 边界/粗粒度轨迹/接触相位 |
| found34 审计（新） | 32 任务 Brain Router；T06 7 个长 episode：2×100、4×60、1×30；**10 任务监督器从未见闭合命令**、3 任务有闭合 0 抓持、6 任务宽度尺度失配、9 任务阶段按百分位切 | 单夹爪监督器而非交叉双臂；是 I3/I17 的直接失败样本库；"close 没生效"也出现在 TabTabTab 真机（右夹爪硬件故障） |
| 手别统计算术（新，探索性） | 32 manifest 共 21,962 次闭合，`both` 285 次=**1.3%**；10/32 任务出现 any-both；15 右主导、7 左主导、10 未检出；PackBag 右 1053/1067、PackPhone 左 1000/1016 | 启发式计数会低估「扶稳不闭合」型双臂与漏检；作为 E0-13 状态级审计的线索，不作官方结论 |
| 公开基线（新） | LingBot-VLA 2.0 UniBot LoRA：32 任务 33,276 eps，rank 64/65M 可训（总 6.3B），10K steps 单 4090，val/loss 0.085，~0.35 s/50 步 chunk；基础模型 60k h/20 构型/4090D 130 ms | 微调底座趋于 commodity；E0-9 增列且优先级最高（成本最低）；许可 Apache-2.0（HF 卡） |
| 第三方 G1 榜（新） | RoboColosseum G1 fine-tune：6 checkpoints、750 trials，最佳 full success 12%、中位进度 21% | 外部校准：接触型任务绝对成功率极低、进度远高于成功；与 TabTabTab 31.6%/52.1 不矛盾（任务集不同） |
| 接口契约（新） | 官方 PR #1（open，未合并）9 条 conformance tests；example_env 校验 token/metadata/obs 堆叠/resize/动作键形状 dtype；run_client 默认 5 步往返并报延迟 | vendor 到本地 CI；I18 的 S0 即建立在此；PR 未合并不影响作为契约参考 |
| 双臂文献（新） | Co-VLA 2606.20285（共享+残差 latent，紧协调 +27%、OOD 13→27%）；Duo 2611.32108（双臂 token 跨臂 attention，FLOWER +12.55/π0.5 +9.02 pt）；DexDual 2612.36161（协作模式+接触引导，56.67%/41.73%）；SkilledVLA 2611.41634（G1 双臂 handoff 5→60%）；HS-MoDP 2610.26169（独立技能并发互相干扰）；HANDOFF 2606.06493（handover 77.6% vs 双侧 pick-place 100%） | 摘要级核验；作为 I17 的架构备选与失败机理证据，不照搬数字 |
| 数据/基准文献（新） | HuGEM 2612.05026（终态 95.8% vs 执行细节 62.5%；60.6% 右手起始；13,667/33,365 含 handover）；BiGym 2.0 2610.07594（20 任务 G1；VLA 75/IL 68/agent 61–65；dual reaching 单列）；CoMeBench 2612.36576（20 任务、记忆/长程、13 策略） | 支撑 I16 的过程指标、记忆/长程分层、基线阶梯；HuGEM 是「终态评估掩盖手别错误」的直接证据 |

## 2. 创新清单与评分（迭代 E）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I18** | 72h MVP 垂直切片+分数阶梯 | 最小可行产品 | **P0（新）** | 72h 拿到可测基线；消除 0% 工程冷启动；E0-6a 时序早定论 | 3 天，0–1 GPU 日 | L1 回放分数太低/参考价值有限 | 立刻做；D1 契约、D2 L1、D3 L2+首 slot 预约 |
| **I17** | 双臂角色-接触协调层（审计+运行时门控+可选动作头） | 双臂协调 | **P1（新，本轮押注）** | 双臂任务步骤分 +5–10；拦截闭合失效/提前释放/漏 handover | 审计 2 天 CPU；v0 3–5 天；v1 需重训 | 审计低估扶稳型双臂；门控自身误打断 | v0 先上；v1 由 E0-13/E0-14 与底座决定 |
| **I16** | 冻结基准 v2（100 eps/配对种子+进度主指标+双臂过程指标） | 基准测试 | P1（修订） | 结论可信度↑；避免 26 pt 噪声误判；跨底座可比 | 套件 2 天+管道 2 天；100 eps 运行按 sim 成本 | 100 eps 成本高→两阶段（30 筛+100 确认） | 修订门禁；E0-9 两阶段执行 |
| I1 | 子任务编排+阶段/干预策略 | 结构+编排+协作 | **P0 主押注** | 32 任务进度 0.19→0.76 的公开杠杆；完成判定决定实机不卡死 | 阶段标签 3 天；编排 3–5 天；1–2 卡 | 阶段标签噪声/完成误判 | 深化：子任务 prompt+2 Hz 慢编排+完成分类器 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0 必做** | 闭合无变化/空抓/宽度失配系统修复 | 3–5 天零 GPU | 跨任务阈值漂移 | 立即；并入 I17 的 per-arm FSM |
| I10 | 快速原型回路 | 快速原型 | **P0** | 迭代×3–5；产出 I18 L1 与回放评测器 | 1–1.5 周，1 GPU | 回放分与官方秩相关不足 | 立即；以进度分/配对种子为主 |
| I5 | 固定声明+内部自适应分块+two-clock 缓存 | 接口+结构 | P1（深化） | 等效延迟↓；chunk 内时间参数化+缓存复用 | 1 周（接口定版后） | 缓存计划过期返回旧动作 | 采纳「长计划/短声明/缓存」；偏差门硬约束 |
| I11 | 工具路由控制面+2 Hz 慢编排 | 工具调用 | P1（深化） | 架构复利；子任务/技能路由<10 ms | 3–5 天 | 编排与策略不同步 | W2–3 与 I1 同步；LLM 不进 30 Hz |
| I15 | 真机 slot 纪律 | 真机评测 | P1 | slot 利用率×3；首 slot 用于时序定论 | 电池 v0 3 天+协议 1 周 | 漏检/官方临时改规则 | 首 slot 前一周落地；加双臂夹爪一致性检查 |
| I12 | 轨迹层（收窄版） | 运动规划 | P1（预算减半） | chunk 边界连续性/接触段改善 | (a) 2–3 天零训练 | 过平滑伤接触 | 只保留边界/粗轨迹；微抖动降级 |
| I9 | 数据质量飞轮 | 数据质量 | P1 | held-out +≥3 pt；手别/阶段审计入质量维度 | 1 周 CPU+1 卡 | 质量代理脱节 | 保留；CI-MSE 为学术锚 |
| I8 | 任务中干预反射 | 人机协作 | P1 | 干扰场景 <10%→≥25% | 客户端版 3–5 天 | 误报打断 | 保留；与 I5/I17 门控统一事件总线 |
| I14 | MCAP 遥测（外围） | 遥测/回放 | P2 | 全链路可归因 | 写库 1–2 天 + 互转 1–2 天 | 写入抖动 | 首 slot 前只做 JSONL→MCAP 最小版 |
| I13 | RL 恢复专家 | RL | P2（加严） | 干扰恢复（仅 sim 过门禁后） | sim 2–4 周+训练 | sim-real 不迁移（TabTabTab 负证据） | E0-8 不过不投算力 |
| I2 | Calib-Canvas | 标定 | P2 | 扰动降幅<20% | 1 卡 2 周 | 标定不可观 | 保留观察 |
| I7 | 深度/3D 验证工具化 | 标定 | P2 | 完成确认/干扰物分辨 | 按需 | 透明物体 | I11 注册表内 |
| I6 | 辅助预训练 | 预训练 | P2 | 表征/物理一致性 | 多卡多周 | 周期不匹配；公开基线已强 | 保留但降投入 |
| ~~I4~~ | ~~双流双臂专家~~ | — | **删除** | — | — | — | 由 I17 取代；释放预算 |

**组合**：`I18（D1–D3：契约→L1→L2/首 slot）→ E0-13 状态审计 + I17 v0（W1）→ I3+I10+I16 v2（W1）→ E0-14 + E0-6a 定版 + E0-9 两阶段横评（W1–2，含 LingBot）→ I1 子任务编排+I11（W2–3）→ I15 pre-flight（首 slot 前）→ I5 缓存/推测（接口定版后）→ I12(a) 边界整形 → I17 v1（仅当证据）→ I9/I13/I6/I2 后台 → I14 最小遥测贯穿`。

## 3. 新增/修订创新点详述

### 3.1 I17 Bimanual Role-Contact Coordinator（双臂角色-接触协调层，P1，本轮押注）

**动机**：官方把「双手协调」列为三大能力；公开数据却是强单手偏置（1.3% 同时双手闭合、15 右/7 左主导），策略极易学成单手捷径；HuGEM 证明终态成功会掩盖手别/handover 错误；HS-MoDP 证明两条独立单臂技能并发会互相干扰；found34 的 10/32 任务监督器失明、6 任务宽度失配、3 任务 0 抓持又说明**接触验证缺失是当前公开系统最具体的失败面**。而公开方案里没有任何一个把「左右手角色 + 交叉接触验证 + handover 门控」作为一等对象。

**与现有做法的差异**：
- vs found34：其 supervisor 是**单夹爪**宽度/接触状态机；BRCC 增加**跨臂关系状态**（idle/support/manipulate/handover）、支撑臂先验证再允许操作臂动作、换手状态、释放前对侧承接验证；并被设计为任何底座皆可插拔的运行时层。
- vs TabTabTab：其 orchestrator 管「任务子步骤」，不显式管左右臂角色与接触；BRCC 在子步骤内部提供 arm-role 条件与安全门控，可与 I1 的子任务 prompt 串联。
- vs 学术双臂头（Co-VLA/Duo/DexDual）：那些需重训/改动作头；BRCC v0 不改架构、先拿回放证据，v1 才按 E0-9 选型（Duo 式跨臂 token / Co-VLA 共享+残差 latent / DexDual 式接触模式 embedding 三选一）。
- vs SkilledVLA：其用经典技能头直接嵌入 VLA；BRCC 先不引入重技能库，只引入接触/交接原语与门控，成本低且不排斥后续技能头。

**设计（三层）**：
1. **数据审计 E0-13（CPU 1–2 天，只用 parquet 状态）**：对 32 任务每 episode 计算：双臂运动共激活率、双夹爪同时闭合率、handover 事件（一侧 close→open 与另一侧 close 的重叠窗）、支撑型双臂（一侧静止/持物另一侧操作）、左右使用偏置、chunk 间手别切换；输出每任务 `coordination_profile` 与 bimanual 子集（目标 6–10 任务）。**注意补足 manifest 的「扶稳不闭合」盲区**。
2. **运行时 v0（3–5 天零重训）**：`BimanualCoordinator` 包在任意 policy 外层：
   - per-arm FSM：`IDLE → APPROACH → CLOSE → VERIFY → HOLD → CARRY → RELEASE`（+`FAULT`）；VERIFY 要求「命令闭合后宽度变化/接触确认持续 k 帧」，否则记为 close-no-effect 并升级重试/换臂/请求重规划；
   - 跨臂门控：角色来自 `coordination_profile` 的先验 + I1 子任务文本（如「right hand holds, left hand inserts」）；支撑臂未到 VERIFY/HOLD 前冻结操作臂关键动作；RELEASE 需目标已承接或另一臂 HOLD；handover 专用两段状态（giver hold→receiver close→giver open 验证）；
   - 故障检测：`close command vs observed width` 偏离持续 → 标 FAULT（对应 TabTabTab 右夹爪故障与 found34 宽度失配）；输出事件进 I14 遥测与 I15 归因。
   - 输出修正以「保持 chunk 时序/幅度最小」为原则（与 I12 边界整形共享实现）。
3. **模型/动作头 v1（仅在 v0 证据与 E0-9 允许时）**：在选定底座上比较三种轻量改法：Duo 式双臂 token+跨臂 attention；Co-VLA 式 shared/residual latent + 协调损失；DexDual 式协作模式 embedding + 接触加权 loss。训练数据加角色/子任务条件；镜像/手别平衡仅在任务语义允许时使用（注意工具/手性任务不可盲翻）。评估走 I16 双臂过程指标。

**落地步骤**：① E0-13 审计（D4–D5）；② 在 found34 审计任务与回放轨迹上标定 close/hold 阈值（复用 I3）；③ v0 实现 + E0-14 回放（W1）；④ 接入 I15 pre-flight 与首 slot 观察；⑤ v1 设计评审（W2 末，视 E0-9）。
**门禁（H15）**：见想法区 §3。

### 3.2 I18 72h MVP Vertical Slice + Score Ladder（最小可行提交与分数阶梯，P0，新）

**动机**：TabTabTab 130 周复盘里最贵的教训是开头被一串工程 bug 钉在 0%（prompt/相机布局/归一化/超时/0.69 rad 偏置）；官方 PR #1 的动机也是 live serving 集成失败；而且 I1/I17/I16 的所有判断都需要一个「能真的跑起来并留痕」的最小闭环。MVP 不是 demo，而是 **contract-complete（契约完整）+ score-bearing（可测分）+ replayable（可回放）** 的最小产品。

**与现有做法的差异**：
- vs 直接训练大模型：先证明接口/时序/观测语义正确，再花 GPU；避免训完才发现 0% 是格式/归一化问题。
- vs found34 的 17t 初始提交（proprio-only BC）：L1 是无学习状态最近邻回放（更便宜、无过拟合、能当所有后续模型的 floor/回归基线），且 L2 直接用公开 LingBot-VLA 2.0 UniBot LoRA，跳过「从零训练」。
- vs 只做 mock：S0 使用官方 `example_env` 同款校验 + vendor PR #1 的 9 条测试 + 真实数据集观测回放（非零值 stub），三合一。

**设计**：
- **S0 契约三件套（D1）**：① 官方 `example_env` + `run_client` 5 步往返；② vendor `tests/test_conformance.py`（9 条，vendor 而非依赖未合并 PR）；③ 真实观测回放 mock（从 HF LeRobot 取一 episode，按 metadata 的 `obs_delta_indices`/`image_resize` 生成观测序列；另加 5 类泛化扰动开关）；通过判定：**9/9 + 5/5 + 零 NaN/形状错误 + reset 幂等**。
- **S1 分数阶梯（D2–D3）**：
  - **L0 零动作/保持**：只证明契约，不期望分；
  - **L1 状态最近邻轨迹回放**：按 `observation.language` 选任务（提示词匹配/路由表），在当前 episode 内用归一化本体状态（双臂关节+夹爪+EE）在训练集中检索最近帧，回放其后 T 步动作 chunk（重叠窗口/相位对齐可选）；无学习、CPU、毫秒级；目标是拿**非零步骤分**并暴露阶段对齐/夹爪量纲问题；
  - **L2 公开 LoRA 基线**：部署 LingBot-VLA 2.0 UniBot LoRA（需按卡面转换动作空间/norm_stats，核验控制空间 joint 与动作定义；1 GPU 日预算）；
  - **L3 我方 I1+I17+I5**：后续。
  - 每次运行写最小 JSONL 遥测（obs 关键统计、action chunk、每步延迟、事件），首 slot 后转 MCAP（I14）。
- **首 slot 纪律（D3 预约，见 I15）**：pre-flight 通过后，首个 slot 只跑「时序探针」：固定 5–10 个 episode/任务，记录 get_action 触发相对 chunk 执行的时间线、实际延迟、是否重叠、夹爪/相机反馈延迟；用最少的 slot 回答 E0-6a，不以分数为目标。
- **验收（H16）**：72 h 内出 tag `mvp-v0` + 基线分数表 + 延迟分布 + 时序备忘；若 L1 得 0 分，也要定位到「契约/相位/动作语义」哪一层并修复。

### 3.3 I16 v2 统计修正版（冻结基准与底座横评，P1）

**为什么必须改**：D 版的「8 任务 × 20 eps；成功降 >2 pt 拒绝合并」在 17% 翻转率下是噪声门禁（20 eps 最小可信差 25.8 pt）；且 TabTabTab 与我们自己的数据都显示进度分更平滑、更早动、更适合日更。

**修订设计**：
1. **指标分层**：主指标 **progress/步骤分代理**（阶段得分点 + 夹爪接触/释放验证 + 子目标完成，连续值）；成功率为里程碑指标；辅助指标：双臂参与/手别一致性/handover 成功率、close-no-effect 率、chunk 边界 jerk、每步延迟 p50/p95。
2. **样本量与设计**：三层——① **冒烟/日更**：8 任务 × 10–20 eps + 固定种子，只看确定性不变量与进度趋势（带 CI，不设成功硬门禁）；② **决策**：30 eps 初筛（进度差 + 成功 CI），**100 eps 或配对同种子** 对前二候选确认（成功率差 ≥12 pt 才判有效）；③ **核心子集**：4 任务 × 200 eps 作为最终回归集（可接受 8–10 pt 差）。每次比较记录版本哈希、模拟器 commit、种子集、样本量。
3. **配对同种子（CRN）**：base/cand 用同一 episode 种子与初始状态；报告成对差异的 bootstrap CI 与 McNemar p 值；用实测翻转率估计所需 n，不达标只积累不判读。
4. **任务分层**：单臂抓放（易）/精细接触（PlugCharger、PlugInEthernet、Unlock）/双臂与共享负载（FoldTowel、ZipUp、HangCup、ArrangeTestTubes）/长程与记忆（OrganizeTools、ToolboxStorage、SpellRobot）/干扰（5 类泛化）——保证套件有区分度且不偏科；每两周轮换 2 任务防过拟合套件。
5. **外部口径校准**：① 用官方 flight/视频复刻 2 个场景（R2S-Eval 式），验证「回放进度 vs 官方步骤分」秩相关 ≥0.5；② 对照第三方 G1 榜（RoboColosseum 12%/21%）与 TabTabTab（31.6%/52.1）检查我们的绝对分数是否离谱；③ 用公开 LingBot LoRA 作锚点模型。
6. **门禁**：确定性不变量（契约 9/9、形状/dtype、NaN、reset 幂等、延迟 p95 <900 ms）100% 硬门禁；进度分回归按成对 CI 判；成功率只在满足功效的 n≥100 时判；注入回归样本测试门禁本身（注入大退化 ≥15 pt 应 100% 检出；注入 5 pt 不应声称可检）。

### 3.4 I1/I5 深化：子任务编排 + two-clock 计划缓存

- **I1 Subask Orchestrator**：阶段标签从「接触事件/夹爪 FSM」生成（不用百分位硬切）；把 32 任务统一映射到可跨任务共享的子任务短语（reach/grasp/lift/move/insert/rotate/place/release/hold-stabilize/…，动作对象由任务模板补全）；用轻量 VLM/分类器做 2 Hz 慢编排；**单独训练「完成判定」头**（输入当前相机+本体+当前子任务+进度历史，输出 done/not-done；用 found34 的接触事件与人工阶段边界监督）；主策略接收子任务短语；干预/异常（I8/I17）触发重规划或暂停。对齐 TabTabTab：选对步骤 93.7% 已够，真正要攻的是完成判定（17%→90%）。
- **I5 two-clock plan cache**：内部规划 `T_plan`（如 32 步，~1 s），metadata 声明 `action_chunk_size = T_serve`（如 16 步，~0.5 s）；每两次请求复用缓存（模型推理一次，缓存服务一次）；若新观测与预测偏差超阈（SSIM/本体/夹爪宽度），丢弃缓存并重推理；绝不返回基于过期观测的关键接触动作。E0-6a 只需确认「chunk 执行后重询」与「机器人 hold 语义」；TabTabTab 已给出 16-of-32 的现场可行性。
- **I12 收窄**：微抖动交给官方 IK 滤波；我方只处理 chunk 边界、跨 chunk 速度连续、接触相位速度上限与 gross reversal；避免过平滑造成插入/旋拧滞后。

## 4. 关键伪代码

### 4.1 I17 双臂状态审计（E0-13，只读 parquet）

```python
def bimanual_profile(ep):
    L, R = ep["left_arm"], ep["right_arm"]          # (T,7) joint states, 30 Hz
    gl, gr = ep["left_gripper"][:,0], ep["right_gripper"][:,0]  # open≈5.5, close≈0
    mL, mR = speed(L) > V_EPS, speed(R) > V_EPS
    cL, cR = gl < CLOSE_THR, gr < CLOSE_THR
    handover, give_t, take_t = detect_takeover(cL, cR, mL, mR)  # L holds→opens as R closes (or reverse)
    support = classify_support(ep)   # one arm quasi-static/held while other manipulates
    return dict(
        co_move=float((mL & mR).mean()),
        dual_hold=float((cL & cR).mean()),
        handover=handover,
        support_ratio=support.ratio,
        bias=float(mR.mean() - mL.mean()),
        roles=support.roles,  # e.g. ("support_L","manipulate_R")
    )

def bimanual_subset(profiles, tasks):
    return [t for t in tasks if profiles[t].co_move > 0.15
            or profiles[t].handover or profiles[t].support_ratio > 0.15]
```

### 4.2 I17 运行时协调层（per-arm FSM + 跨臂门控）

```python
class ArmFSM:
    IDLE, APPROACH, CLOSE, VERIFY, HOLD, CARRY, RELEASE, FAULT = range(8)

    def update(self, arm, obs, cmd_chunk, calib):
        grp_state = obs[f"{arm}_gripper"][0]
        close_cmd = cmd_chunk[f"{arm}_gripper"][0, 0] < calib[arm]["close_thr"]
        if self.s == self.CLOSE and close_cmd and abs(grp_state - self.prev_w) < EPS_W:
            self.stall += 1
            if self.stall >= calib[arm]["stall_k"]:
                self.s = self.FAULT                  # close-no-effect: 空抓/卡阻/硬件故障
        elif self.s == self.VERIFY and grp_state <= calib[arm]["held_w"]:
            self.holds += 1
            self.s = self.HOLD if self.holds >= calib[arm]["verify_k"] else self.s
        return self.s

class BimanualCoordinator:
    """Base on any policy; modifies chunk minimally; zero retrain for v0."""
    def __init__(self, policy, profile, i1_subtask):
        self.policy, self.profile, self.subtask = policy, profile, i1_subtask
        self.fsm = {"L": ArmFSM(), "R": ArmFSM()}

    def act(self, obs):
        chunk = self.policy.get_action(obs)          # (T, ...) raw chunk
        roles = resolve_roles(self.profile, self.subtask, obs)  # e.g. support="L", manipulate="R"
        for arm in ("L", "R"):
            self.fsm[arm].update(arm, obs, chunk, self.profile.calib[arm])
        ev = []
        # 支撑臂未验证抓持 → 冻结操作臂的接触/搬运关键段（保留接近与手臂稳定）
        s = roles.support
        if s and self.fsm[s].s not in (ArmFSM.HOLD, ArmFSM.CARRY):
            chunk = freeze_manip_arm(chunk, roles.manipulate); ev.append("support_not_held")
        # handover：giver 保持 HOLD，直到 receiver VERIFY/HOLD 才允许放开
        if roles.handover:
            if self.fsm[roles.giver].s == ArmFSM.HOLD and self.fsm[roles.receiver].s != ArmFSM.HOLD:
                chunk = hold_arm(chunk, roles.giver); ev.append("handover_wait")
        # FLT：close 无宽度变化 → 重试闭合/抬升或切换角色（不返回陈旧力命令）
        for arm in ("L", "R"):
            if self.fsm[arm].s == ArmFSM.FAULT:
                chunk = recover_close(chunk, arm, attempt=self.retry[arm]); ev.append(f"fault_{arm}")
        # release 前验证：目标承接（另一臂 HOLD 或接触到终态区域）
        if roles.release_arm and not target_secured(obs, roles):
            chunk = hold_arm(chunk, roles.release_arm); ev.append("release_blocked")
        return clip_chunk_to_limits(chunk), ev
```

### 4.3 I18 72h MVP 契约与分数阶梯

```python
MVP_ACCEPT = dict(conformance="9/9", roundtrip="5/5", nan=0, shape_errors=0,
                  reset_deterministic=True, latency_p95_ms=900)

def run_mvp_gates(policy_factory, repo_root):
    run(f"{repo_root}/tests/test_conformance.py")           # vendor PR#1 (unmerged): stdlib 9 tests
    run(f"{repo_root}/example/run_client.py", n_steps=5)    # official stub + latency report
    ok = replay_case = run_replay(
        policy_factory, dataset="unitreerobotics/G1_Dex1_ColorArrangement",
        obs_mode="real_frames", perturb=["position", "distractor", "background"],
        max_steps=50)
    return report(MVP_ACCEPT, ok, replay_case)

# Score ladder — L1: non-learned nearest-state phase replay (CPU, ms/chunk)
class StateNNReplay:
    def __init__(self, task_demos, norm_stats, chunk=8):
        self.index = build_episode_index(task_demos)        # per task, all frames (state only)
        self.norm, self.chunk = norm_stats, chunk

    def reset(self):
        self.task = None; self.cursor = 0

    def get_action(self, obs):
        if self.task is None:
            self.task = route_by_language(obs["observation.language"])   # 32-task phrase router
        q = normalize(extract_state(obs), self.norm)
        ep, j = self.index[self.task].nearest(q)             # state-space NN; add visual hash if available
        T = min(self.chunk, len(ep.actions) - j)
        a = ep.actions[j:j + T]                              # recorded joint/ee actions, Dex1 cmd range
        return pad_chunk(a, self.chunk, last=ep.actions[j + T - 1])
```

### 4.4 I16 v2 统计门禁（按实测功效）

```python
POWER_TABLE = {20: 25.8, 30: 21.1, 50: 16.3, 100: 11.5, 200: 8.2}  # pt, 5% alpha / 80% power
def gate_ci(cur, prev, metric, n_eps, paired=False):
    if metric in DETERMINISTIC:                     # conformance, schema, nan, reset, latency p95
        return cur[metric] <= thresh[metric]       # 100% hard gate
    if metric == "progress":                       # continuous, bootstrap paired CI
        d, lo, hi = paired_delta(cur, prev, n_eps, paired=paired)
        return not (hi < 0 and abs(d) > 0.03)      # 只拦有 CI 支持的退化
    if metric == "success":
        if n_eps < 100 and not paired:             # 20 eps cannot see <25.8 pt
            return True                            # 只记录不判读
        return not (paired_mcnemar(cur, prev) and effect_pt(cur, prev) >= POWER_TABLE.get(n_eps, 12))
```

## 5. 实验设计与门禁（增量 E）

### 5.1 0–3 天（MVP）与第 1 周

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| E0-12 / I18（D1–D3） | 契约三件套（example_env+run_client+vendored 9 tests）+ L1 状态最近邻回放 + L2 公开 LoRA 部署 + 首 slot 预约 | `mvp-v0` 标签、基线分数表、延迟报告 | H16：9/9、5/5、零 NaN、p95<900 ms、L1 ≥1 任务非零分、L2 1 GPU 日内可服务 |
| E0-13（D4–D5） | 32 任务状态级双臂画像（co_move/dual_hold/handover/support/bias） | `coordination_profile.json` + bimanual 子集 + 图谱 | 覆盖 32/32；≥5 任务达双臂阈值；抽样人工核验 ≥80% |
| E0-14（W1） | I17 运行时层回放测试（found34 审计任务 + 32 任务飞行/演示回放） | 回放拦截报告 | 拦截 ≥50% 目标失败；误干预 ≤5% |
| E0-6a（首 slot） | 时序探针：chunk 执行 vs 重询时间线、实际延迟、hold 语义 | 时序备忘录 + I5/I12 参数 | 语义定论；含是否流水线的现场证据 |
| I16 v2（W1） | 套件重建（30 eps 初筛 + 100 eps 确认 + 4×200 核心）+ 配对种子 + 进度代理 | 套件 v2 + CI 管道 | 注入 ≥15 pt 退化 100% 检出；5 pt 不误报；进度 CI 稳定 |

### 5.2 阶段 1 门禁（第 2–4 周，回放/mock 口径）

- **H15（I17）**：数据审计阈值达标；拦截 ≥50%/误干预 ≤5%；双臂子集步骤分代理 +≥5 pt；过程指标与步骤分代理 Spearman ≥0.5。
- **H16（I18）**：见上；若首 slot 前未完成则冻结其他真机试验。
- **H13'（I16）**：≥3 底座进度区分度 ≥10 pt（30 eps 初筛/100 eps 确认）；可比处 Spearman ≥0.5；确定性门禁 100%。
- **H14（I5）**：two-clock 缓存命中率 ≥70%、命中延迟 <50 ms、偏差超阈必重算、零过期关键接触动作。
- H11/H12 与 H1–H10 沿用（H12 pre-flight 加入「双臂夹爪命令-观测一致性」检查项）。

### 5.3 阶段 2 真机（第 4–8 周）

- 首 slot = 时序探针；其后所有 slot 走 I15：pre-flight → 预注册 A/B（配对交错、按实测翻转率功效定 n：双臂/接触类优先用进度分数与 100 eps 口径）→ 干扰/手别切换剧本 → 全量留存 → 归因。
- 关键对比：I1 子任务编排 on/off；I17 运行层 on/off；I5 缓存 on/off；I12 边界整形 on/off；I17 v1 动作头（若做）vs v0。
- 官方 Runs/Leaderboard 上线后：立刻补齐头部反转率、双手任务分项、干扰崩溃率与延迟分布。

## 6. 资源、许可与时间表（增量 E）

| 项目 | 需求 | 说明 |
|---|---|---|
| 数据 | 32 任务 parquet 状态列（E0-13，只读，签名/哈希留证）；TabTabTab/found34 公开报告；数据集许可 Apache-2.0 | E0-13 不需下载视频即可跑；E0-14 需小型飞行/演示回放 |
| 计算 | I18：L0/L1 纯 CPU；L2 1 GPU 日；E0-9 两阶段：初筛 30 eps（4 底座 × 8 任务）+ 确认 100 eps 前二（约 3–6 GPU 日，视 sim 吞吐）；I17 v0 CPU；v1 训练 1–2 卡 2–3 周 | 公开 LoRA 显著降低底座试错成本；不再为 20 eps 噪声跑大工程 |
| 许可 | 官方模板/PR #1 测试无额外许可（vendor 保留出处）；LingBot-VLA 2.0/Apache-2.0（HF 卡）；found34 仓库数据仅作分析参考，不混训；mcap Apache-2.0；Isaac Sim EULA 沿用 | L2 部署前逐项核验 base model 与 LoRA 许可 |
| 时间 | D1 契约、D2 L1、D3 L2+首 slot 预约；D4–D5 E0-13；W1 E0-14+I16 v2；W2 E0-6a 定稿+E0-9 初筛+I1 阶段标签；W2–3 I1/I11；首 slot 前 I15；W3 I17 v0 上真机观察；W4 I17 v1 决策；并行 I9/I14 最小版 | 每步门禁见 §5 |

## 7. 风险登记（增量 E）

| 风险 | 影响 | 应对 |
|---|---|---|
| manifest「both」低估扶稳型双臂 | 误判双臂任务范围 | E0-13 用关节速度共激活/support 状态补足；抽样人工核验；以子任务语义补角色先验 |
| I17 门控误打断正常策略 | 分数反降 | 回放先验证误干预≤5%；门控只作用于关键接触段且最小改动；一键 bypass；先只对双臂子集启用 |
| 手别/角色先验过拟合数据偏置 | 换手/未见物品泛化更差 | 角色条件允许多候选（L/R/either）；只在任务语义允许时做镜像；评估加手别切换剧本 |
| 100 eps 套件成本过高 | 迭代变慢 | 两阶段（30 筛+100 确认）+ 配对同种子降方差；日更只用进度与确定性指标 |
| 配对同种子仍被仿真非确定性污染 | 功效高估 | 实测翻转率并回写功效表；记录模拟器 commit；必要时提高 n 或改看进度 |
| L1 状态最近邻回放得 0 分 | 基线价值受质疑 | 先按语言路由到单任务+相位对齐；灰度到 2–3 个易任务；把它当「契约/量纲诊断器」而非性能方案 |
| L2 公开 LoRA 动作空间/许可不匹配 | 部署失败或不能用于提交 | 先核对 joint/EE 控制空间、norm_stats、动作定义与许可；不匹配则只作离线参考 |
| TabTabTab 的 sim-mix 不迁移 / RL 无增益 | I13/I6 浪费算力 | 门禁制：E0-8 sim-real 通过前不投 RL；I6 维持 P2 |
| 2 Hz 慢编排成为新延迟瓶颈 | 步骤切换慢/卡死 | 完成判定轻量化（小分类器/规则兜底）；orchestrator 与 I5 缓存解耦；超时默认继续当前子任务 |
| 只模仿结果分布导致手别错误被终态成功掩盖 | 泛化场景掉分 | I16 加双臂过程指标；I15 剧本加「强制手别/位置翻侧」；HuGEM 式对照评估 |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：I17「双臂角色-接触协调层（BRCC）」——用状态级审计证实公开数据的单手偏置（1.3% 同时双手闭合、15 右/7 左主导、10 任务无闭合检出），以零重训的 per-arm 接触 FSM + 跨臂门控 + handover 原语先拿到回放拦截证据（H15），再用 I18 的 72h MVP 契约/分数阶梯与 I16 v2 的统计修正（100 eps/配对种子/进度主指标）把它变成可测、可复现、可真机验证的独立增益；I1 的子任务编排与 I5 的 two-clock 缓存仍是最快的通用分数杠杆。**
<!-- ARTIFACT:END -->
