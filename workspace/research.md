# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 迭代 F（UniBot-V1 参赛策略研究；灵感词：真机评测 / 视觉语言动作模型 / 遥操作）

> 检索日期：2026-12-30。迭代 A–E 确立的「证据 → 假设 → 创新清单 → 押注」格式与 I1/I3/I5/I8/I9/I10/I11/I12/I13/I14/I15/I16/I17/I18 全部**保留并深化**；本轮按新灵感词新增 **I19「遥操作数据考古（TAA）」**与 **I20「评测流被动遥测（PET）」**；I15 升级为 v2「Slot 产出率系统」，I13 从「RL 恢复专家」**修订**为「监督恢复专家（恢复段 BC 优先，RL 门禁不变）」；正式删除 I2（Calib-Canvas），**I6 并入 E0-9 底座×配方矩阵**不再作为独立点；I8 吸收遥操作恢复段与一维进度坐标思想。前序删除项（I4、20 eps 成功率门禁、I12 微抖动重投入、sim-mix 主提升、ROS 2 热路径等）维持删除。

## 1. 赛事情报核实（截至 2026-12-30，全部本轮直读/API 复验）

### 1.1 官方与接口复核

- **挑战页**（[challenges.html](https://unibot.unitree.com/challenges.html)，webfetch 直读）与迭代 E 一致：**32 任务 / 32,000 演示 / 169 小时**，抓取、放置、双手协调三类能力；参赛流程不变（注册→提交模型→预约测试→本地部署 observation→action API→官方侧真机自动连接评测→成功率与步骤分实时上榜）。飞书规则手册仍未能直读正文（开放项不变）。
- **Runs 页新接口事实**（[runs.html](https://unibot.unitree.com/runs.html)，直读）：页面明示「**点击详情查看完整评测视频**」——官方承诺为每次运行提供完整评测视频。与 TabTabTab 记录互证（官方早期 slot「只发回视频、不发分数」）。**含义：官方评测视频是一个稳定、免费、逐 episode 的真机信号源**，应成为 I15/I20 的固定输入（复盘、归因、进度代理校准），并需设计视频回收管道。
- **排行榜**（[leaderboard.html](https://unibot.unitree.com/leaderboard.html)，直读）：仍为 **Coming Soon**，无官方名次数据；榜单结论继续只引用公开博客/第三方快照。
- **提交接口仓库**（[unibot_submission](https://github.com/unitreerobotics/unibot_submission)，GitHub API）：仍 2 commits（2026-06-26 / 2026-08-21 v2），pushed_at 2026-08-21；**PR #1（conformance tests，2026-12-22）仍 open 未合并**；open issues=1 即该 PR。作为可 vendor 的契约文档继续有效。
- **HF**（API 直读）：合集仍 32 数据集（lastUpdated 2026-09-11）；`ezhoureal/lingbot-vla-v2-unibot-lora` 仍在（lastModified 2026-08-02，downloads 0——社区使用极少，恰说明「公开基线自由取用」尚未被挤兑）；`palontologist/found34-unibot-live-flights`（lastModified 2026-12-22，downloads 658）。
- **found34 仓库**（GitHub API）：最后 commit 2026-12-22（release + ONNX export + live-flight dataset）。注意历史 commit `d017acb2`（2026-10-09）「**Hold the arms during the close, latch the grasp until release**」与 10-09 的 contact-verified grasp 系列——found34 也在向 I17 的「保持-锁存-验证」机制演进，方向互证。

### 1.2 TabTabTab 复盘全文重读（2026-12-18 版直读，本轮新提取的增量事实）

1. **官方评测配置**（TabTabTab 转述，规则手册待核）：**每任务 10 runs × 180 s，铺满五类泛化**（位置/干扰物/背景/未见物品/人为干扰）；先按平均成功率、再按部分进度分排名。推算：32×10=320 episodes/机器人，4 h/机器人 ≈ 每集均值 ~45 s（180 s 上限+reset），与 8 机器人并行 4 h 吻合。这是 slot 时间预算与 A/B 配对设计（10 runs/任务天然可配对交错）的基础数字。
2. **Live viewer 先例（I20 的直接可行性证据）**：「a live view that mirrored **every frame the policy saw** to London. During China testing and evaluation sessions, **no calls or telemetry were lost**」；评测日靠它当场发现 SyringeWaterTransfer 右夹爪故障（命令闭合、观测保持半开→后一 episode 完全不动），**报告官方→修复→重跑该机器人 episode**。含义：评测期观测流可以逐帧拿到、可以可靠留存、可以转化为硬件故障证据与重跑请求。
3. **遥操作 demo 的平滑是滤波伪影**：遥操作演示与策略执行走**同一套** `xr_teleoperate` IK + WeightedMovingFilter(0.4/0.3/0.2/0.1) 管线（`robot_arm_ik.py`/`weighted_moving_filter.py`，`unitree_IL_lerobot` 同款），操作员的 7–15 Hz dither 被滤掉（30 Hz 下仅保留 20–32%）、净位移 97% 保留、约一帧延迟。**含义：demo 的速度/抖动统计是「滤波后」口径，I19 做延迟/纠错分析必须按此口径校正；IK 的步间大关节惩罚也会抹平真实操作员意图。**
4. **开环测试不预测闭环**：held-out 真帧开环（UniFoLM-VLA 10.4/9.6 mm，Pi0.5 23.3/24.3 mm @8/24 步）只测视觉，闭环结论相反（UniFoLM-VLA 执行数 <16 直接失败；Pi0.5 最优执行 10–16/25；UniFoLM 全 25）。**含义：E0-9 横评必须闭环；每模型需实测「执行步数」这个自由度。**
5. **评测按墙钟惩罚延迟是 UniBot 独有特性**：TabTabTab 原话「none of the simulated benchmarks we have seen penalize policy latency」。LLM agentic 方案因思考时间超 180 s 预算被弃用。含义见 I15 v2/I20：**延迟不是工程细节，是分数项**。
6. **训练配方增量**：32 任务 FLUX run = 18.3M 帧 / 667 GB 视频；√数据量采样把任务 epoch 差从 6.6×（均分）压到 2.6×（均等 epoch 为 1×）；128k steps、峰值 lr 至 107,520 + 20,480 cooldown、global batch 256、8×H100 一步 14.3 s ≈ 508 机-时 ≈ 21 天，4 机器链式迁移，伦敦 spot 估价 **$6,700**；提交 81k 步 checkpoint（后期真机不再涨）。ColorArrangement 两大涨分项：**子任务 prompt** 与 **任务内增广（换块色+移起点）**；checkpoint 选择靠闭环评测，val loss 不可靠。
7. **附录 D 诚实记录**：10 任务对比中 subtask run 有**脚本喂正确子任务序列**（oracle 条件），32 任务对比才是 like-for-like（同训练步数/batch/lr/√采样）——子任务 prompt 的真实增益以 32 任务那对数字（0.19→0.76 进度、0/100→31/100）为准；「技能是否迁移到未训练任务」从未测试。

### 1.3 本轮新文献（arXiv API 核验，摘要级；灵感词直接命中）

- **WAM vs VLA 部署对比**（[2611.37173](https://arxiv.org/abs/2611.37173)，2026-11-27）：同一数据/动作空间/接口训练 flow-matching VLA 与 video-diffusion WAM（9 阶段双臂、2,932 手套遥操演示）。三件事决定部署胜负：**History**（WAM 靠密集视觉历史 +1.9 mm；真机每请求只发一帧时优势消失）；**Time**（按各策略实测延迟后执行的动作打分：VLA 100 ms vs WAM 308 ms → **VLA 反超 4.0 mm**，WAM 仅剩「让静止的手保持不动」一项领先）；**Continuity**（两者在 chunk 交界处都跳 ~19 mm）。**直接证据**：延迟加权打分可反转模型选型结论；chunk 边界跳变是跨架构通病。
- **世界模型当评测器：相关≠一致**（[2612.26425](https://arxiv.org/abs/2612.26425)，TwinTrial，2026-12-16）：419 条真实 trial 的开环回放/闭环配对协议 + 以真视频校准的 judge（与人标 97.1% 一致）；结论：**世界模型可以排序策略，但逐条判定与真机不一致**——用真实 rollout 数据做 post-training 能改善。**对 I16/E0-9 的含义**：回放/世界模型评测只能当「初筛+排序」，逐 episode 判定必须以真机或官方视频为准；我们的 L1 回放分数（I18）必须声明这一口径。
- **真机数据质量的隐藏变量**（[2611.22388](https://arxiv.org/abs/2611.22388)，2026-11-17）：数百k小时级经验——**采集系统设计（工作空间限制、控制接口摩擦、延迟）会把暂停、绕路、纠错动作塞进「成功」演示**；并行身体部位控制降 43–53% 完成时间；柔顺控制提升成功率并降接触峰值力；「演示必须捕获动作选择背后的视觉信息」。**I19 的立论文献**：UniBot 的 33k 遥操演示必然带有同类伪影，且从未被清洗。
- **人类干预式训练**（[2612.05756](https://arxiv.org/abs/2612.05756)，DexTacHIL-RL，2026-12-03）：把任务灵巧性表示为「语义手状态路径」上的**一维进度坐标**，人类与策略在同一坐标上共享控制；触觉使 43%→90%、训练时间 −26%。**对 I1（阶段/进度头）与 I8（干预反射）的含义**：一维进度坐标是连接「子任务完成判定」「干预触发」「恢复段监督」的统一表示。

### 1.4 复验与勘误

- 迭代 E 引用的 10 篇 arXiv（Co-VLA 2606.20285、HANDOFF 2606.06493、Duo 2611.32108、DexDual 2612.36161、SkilledVLA 2611.41634、HS-MoDP 2610.26169、HuGEM 2612.05026、BiGym 2.0 2610.07594、CoMeBench 2612.36576、LingBot-VLA 2.0 2607.06403）本轮 HTTP 复验**全部 200 在线**，摘要级结论沿用。
- 迭代 E 的手别统计（1.3% 双手同时闭合、15 右/7 左主导）为启发式口径，维持「需 E0-13 状态级复核」的定位；本轮未发现推翻证据。
- 新增两个开放项：**E0-15 合规核查**（评测期观测/日志留存边界：元数据级 vs 帧级；评测观测能否用于训练；重跑请求流程；slot 时长与配额；评测日能否更新模型）——来源只有飞书规则手册（未直读），需邮件/官方渠道确认；**每任务 10 runs × 180 s** 为 TabTabTab 转述，以官方手册为准。

## 2. 头部瓶颈拆解（E 版 14 条保留 + 第 15–16 条新增）

1–14 保留（不重述：多任务/长程阶段塌缩、训练/评测分布错配、180 s 墙钟+远程 API+并发、相机/外观域偏移、执行器标定与接触精度、数据标注粗+质量不均、干扰恢复缺失、chunk 边界与运动学病理、0.5–1 s 响应窗口、评测标尺问题、子任务语义与完成判定、双臂角色与接触协调、评测统计功效与噪声、契约与工程冷启动）。

15. **（新增）真机评测的信息闭环断裂**：slot 极稀缺（TabTabTab 全程只有约 5 次官方接触：8/25 首 slot、10 月多次、10/23 评测日），但（a）评测产生的观测流与官方视频这两类**免费真机信号**，多数队伍只用一次就丢；（b）「延迟按墙钟直接吃分」在仿真基准里不存在，按离线精度或仿真分数选型会在真机反转（2611.37173：延迟打分后 WAM 优势反转）；（c）故障与官方归因没有证据包就换不来重跑（TabTabTab 靠逐帧监控才促成）。
16. **（新增）遥操作伪影未被清洗**：33k 演示全部是遥操作产物；采集系统延迟、接口摩擦、纠错回摆、retake 都在数据里（2611.22388 的数百k小时级证据），且被 IK+滤波管线部分掩盖（demo 平滑≠操作员平滑）。BC 直接继承操作员反应延迟与纠错模式；found34 的 10 任务监督器失明、9 任务百分位硬切阶段标签，本质都是「没人对数据做过伪影考古」。E0-13（手别）只覆盖了其中一类。

## 3. 灵感词落点与本轮假设

- **真机评测** → **I20 评测流被动遥测（PET）**：把官方每场评测视为一次「别人付费的真机遥测会话」——服务端 wrapper 只加 <1 ms 的元数据日志（观测统计量/校验和/夹爪宽度/每步延迟/事件），在线异常规则（close-no-effect、本体冻结、画面冻结、延迟尖峰、契约违规、干扰疑点），评测后自动产出四分类归因报告与硬件故障证据包；同时建**官方视频回收管道**（Runs 页承诺的完整评测视频→抽帧→与 I16 进度代理对齐→与观测流交叉验证）。**I15 v2 Slot 产出率系统**：首集 triage、10 runs/任务的配对交错 A/B、slot 前后校准快照、故障→重跑请求模板、延迟预算表（把延迟当分数项）。
- **视觉语言动作模型** → **I6 并入 E0-9 底座×配方矩阵**：底座行（LingBot-VLA 2.0 LoRA / π0.5 类 / UnifoLM-VLA / FLUX 3 Action WAM 类），配方列（子任务条件 I1、双臂 token I17v1、遥操作清洗 I19、增广 TabTabTab 式换色移位）；选型证据链补上 2611.37173——**在 ~1 s 墙钟预算与每请求一帧的条件下，延迟加权的闭环评测是唯一可信选型口径**；WAM 仅当 I5 缓存/蒸馏解决其延迟与历史问题时才入围。I5/I12 深化：chunk 边界 19 mm 跳变（2611.37173）与「Pi0.5 执行 10–16/25 步」的每模型执行数实测进 E0-9 必测项。
- **遥操作** → **I19 遥操作数据考古（TAA）**：对 32k 演示做三类伪影挖掘，全部 CPU 可跑：① **命令→状态滞后谱**（命令与观测速度的跨相关，校正 IK 滤波 ~1 帧延迟）→ 供 I5 chunk 对齐、I12 边界、E0-6a 先验；② **恢复段挖掘**（close-no-effect→重开→重接近→成功 close 的 (失败语境, 恢复动作) 对）→ 供 I8 干扰反射、I13 监督恢复、I9 数据加权；③ **retake 检测**（reset 后与前次前缀高度相似的 episode）→ 供 I16 免费、多样、干净的评估起点库。I8 深化：以 DexTacHIL-RL 式**一维进度坐标**统一「子任务完成判定/干预触发/恢复段监督」的表示。I13 修订：优先用 I19 恢复段做**监督恢复专家**（小规模 BC/加权训练），RL 门禁（E0-8）不变。

**可证伪假设（H1–H16 保留；H17/H18 新增）：**
- **H17（I20 PET）**：E0-15 合规通过后，官方评测 episode 的元数据级观测流记录覆盖 ≥95%；从观测流重建「命令-执行时间线」并产出 E0-6a 现场结论（chunk 执行/重询/hold 语义）；硬件故障类异常检测报警 <60 s（TabTabTab 先例口径）；失败 episode 四分类（我方契约/官方执行硬件/策略质量/干扰）归因覆盖 ≥80%；官方评测视频回收率 ≥95% 且与观测流时间线可对齐（±2 s）。
- **H18（I19 TAA）**：≥28/32 任务可估计稳定「命令→状态」滞后（bootstrap 95% CI 宽度 ≤100 ms，且滤波校正后残差自相关 <0.1）；恢复段挖掘 ≥50 段、人工抽验精度 ≥80%；retake 起点库 ≥200 条且分布覆盖 ≥20 任务；延迟对齐重标注使 L1 回放阶段对齐误差 ↓≥30%；纠错段降权 + 恢复段监督使干扰场景回放进度 +≥3 pt（配对种子、30 eps 口径）。
- H15（I17）/H16（I18）/H13'（I16 v2）/H11/H12/H14 及 H1–H10 沿用迭代 E 门禁。

## 4. 本轮创新清单（F 版）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| **I20** | **评测流被动遥测 PET**（服务端元数据日志+在线异常规则+四分类归因+官方视频回收管道） | 真机评测+接口工程 | **P0（新，本轮押注）** | 新增；每场官方评测=免费真机遥测（TabTabTab live viewer 先例） |
| **I19** | **遥操作数据考古 TAA**（滞后谱/恢复段挖掘/retake 起点/滤波口径校正） | 遥操作+数据质量 | **P1（新）** | 新增；2611.22388 + demo 平滑=滤波伪影双证据 |
| I15 | **Slot 产出率系统 v2**（首集 triage+10 runs 配对交错 A/B+校准快照+重跑请求模板+延迟预算表） | 真机评测 | **P1（深化）** | v2：吸收「延迟是分数项」与官方视频回收 |
| I18 | 72h MVP 垂直切片+分数阶梯 | 最小可行产品+接口 | **P0** | 保留；S0 增补 I20 空转 dry-run 与 E0-15 合规清单 |
| I1 | Subtask Orchestrator + Phase/Intervention Policy | 结构+编排+协作 | **P0 主押注（保留）** | 深化：吸收一维进度坐标（2612.05756）统一完成判定/干预/恢复 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0 必做** | 保留；close-no-effect 检测与 I20 异常规则同源复用 |
| I10 | Rapid Prototyping Loop | 快速原型 | **P0** | 保留；I16 v2 套件直接服务 I20 视频校准 |
| I17 | 双臂角色-接触协调层（BRCC） | 双臂协调 | P1（上轮押注） | 保留；found34 10-09 commit「hold-锁存-释放」互证；H15 不变 |
| I16 | Frozen Benchmark v2（100 eps/配对种子+进度主指标+双臂过程指标） | 基准测试 | P1 | 深化：吸收 TwinTrial「相关≠一致」——L1/世界模型评测只做初筛排序，逐条判定以真机/官方视频为准 |
| I5 | 固定声明+内部自适应分块+two-clock 缓存 | 接口+结构 | P1 | 深化：2611.37173 延迟反转证据；E0-9 增「每模型执行步数」必测项 |
| I11 | Tool-Routed Control Plane（2 Hz 慢编排） | 工具调用 | P1 | 保留 |
| I12 | Planner-in-the-Loop Trajectory Layer（收窄版） | 运动规划 | P1（预算减半） | 深化：19 mm chunk 边界跳变（2611.37173）为聚焦点；微抖动维持降级 |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 深化：I19 恢复段库作触发剧本与训练信号；进度坐标统一表示 |
| I9 | Data Quality Flywheel | 数据质量 | P1 | 深化：I19 三产物（清洗 manifest/恢复段/retake）并入质量维度 |
| I13 | **监督恢复专家**（原 RL Recovery Specialist） | 恢复训练 | **P2（修订）** | 修订：I19 恢复段监督 BC 优先（成本 ↓、无 sim-real 风险）；RL 维持 E0-8 门禁 |
| I14 | MCAP/rosbag2 遥测（外围） | 遥测/回放 | P2 | 保留；I20 的 JSONL→MCAP 增量转储沿用 |
| ~~I6~~ | ~~辅助预训练~~ | — | **并入 E0-9** | 公开 LoRA commodity 化；选型证据（延迟加权闭环）已足；不再独立立项 |
| ~~I2~~ | ~~Calib-Canvas~~ | — | **删除** | 三轮 P2 无新证据；官方评测不可布标定板；真实相机统计由 I20/I7 承接 |

**组合**：`I18 72h MVP + E0-15 合规核查（D1–D3）→ I20 wrapper 随 L0/L1/L2 同步上线（D2）→ E0-19 遥操作考古 + E0-13 双臂审计（D4–D5，CPU）→ I3+I10+I16 v2（W1）→ I17 v0 + E0-14（W1）→ E0-6a（首 slot：I15 v2 triage 协议 + I20 常开）→ I1 一维进度坐标 + I11（W2–3）→ E0-9 底座×配方矩阵（W2–4，含每模型执行步数与延迟加权打分）→ I5 缓存 → I12(a) 边界整形 → I8/I13 监督恢复（W4，用 I19 产物）→ I9/I14 后台`。

## 5. 修剪记录（本轮增量）

- **删除 I2「Calib-Canvas」**：连续三轮 P2 无新证据；官方评测环境不可能允许布置标定板；其残余价值（相机外观统计、域偏移监控）由 I20 的评测流观测统计与 I7 深度工具以更低成本覆盖。释放 ID 与预算。
- **I6「辅助预训练」并入 E0-9**：公开 UniBot LoRA + 底座横评已把「要不要辅助预训练」变成「底座×配方矩阵」里的一列；WAM/VLA 之争由 2611.37173 给出延迟加权的决策依据。独立立项不再有边际信息。
- **I13 修订而非删除**：TabTabTab 的负证据（sim 不迁移、放弃 RL）只否定「RL 提分」，不否定「恢复能力缺失」这一瓶颈；I19 挖出的遥操作恢复段提供了**零仿真、零 RL** 的监督恢复训练路径，成本从 2–4 周仿真降到 3–5 天 BC。RL 选项保留在 E0-8 门禁之后。
- 维持迭代 B–E 全部修剪（ROS 2 热路径、自建真机评测台、固定 32 步开环、外部视频混训动作、纯 sim 主提升、现场标定板依赖、20 eps 成功率门禁、I12 微抖动重投入、I4 双流双臂专家等）。

## 6. 下轮迭代入口（留给下一灵感词）

1. I20 首战复盘：首 slot 的元数据日志/异常触发/视频回收实测结果 → E0-6a 时序定论；若官方视频时间戳不可对齐，设计视频-观测互校的备用方案。
2. E0-19 产物质量：滞后谱与滤波校正的可靠性（多少任务 CI 达标）；恢复段的人工核验精度与失败语境分层（空抓/滑脱/遮挡）；retake 起点的任务覆盖。
3. E0-9 底座×配方矩阵首轮结果：LingBot LoRA vs 我方复现配方的延迟加权对比；「每模型执行步数」的实测表；WAM 是否入围。
4. I1 一维进度坐标 v0：进度头与完成判定的联合训练；与 I19 恢复段、I8 触发、I17 门控在统一坐标上的接口定义。

## 7. 来源汇总（检索日期均为 2026-12-30）

**官方/接口/数据（直读或 API 核验）**
- 挑战页 https://unibot.unitree.com/challenges.html ；排行榜 https://unibot.unitree.com/leaderboard.html ；**Runs 页「完整评测视频」承诺** https://unibot.unitree.com/runs.html （均 webfetch 直读）
- 提交接口仓库 https://github.com/unitreerobotics/unibot_submission （2 commits；PR #1 open：https://github.com/unitreerobotics/unibot_submission/pull/1 ；example_env.py / run_client.py 沿用）
- HF 合集 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 项，API）；LingBot LoRA https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora （API）；found34 live-flights https://huggingface.co/datasets/palontologist/found34-unibot-live-flights （API）
- found34 仓库 https://github.com/palontologist/unibot-muscle-memory （API：最后 commit 2026-12-22；d017acb2「Hold the arms during the close, latch until release」2026-10-09）
- TabTabTab 复盘全文 https://tabtabtab.ai/blog/unibot-challenge （2026-12-18，经 https://r.jina.ai/ 直读全文；本轮新提取：每任务 10 runs×180 s、live viewer 逐帧镜像/零丢失/右夹爪故障重跑、demo 平滑=IK+WeightedMovingFilter 伪影、开环不预测闭环、18.3M 帧/508 机-时/$6,700、附录 D oracle 条件诚实记录）
- 规则手册（飞书，仍未能读正文）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ；E0-15 合规核查列为开放项
- 第三方 G1 榜 RoboColosseum https://robocolosseum.ai/leaderboard?robot=g1&track=fine-tuning （沿用迭代 E 口径）

**本轮新增文献（arXiv API/abs 页核验）**
- WAM vs VLA 部署对比（延迟反转/chunk 边界 19 mm）：https://arxiv.org/abs/2611.37173
- 世界模型评测器「相关≠一致」（TwinTrial）：https://arxiv.org/abs/2612.26425
- 真机数据质量隐藏变量（遥操作伪影/暂停/纠错）：https://arxiv.org/abs/2611.22388
- 人类干预 + 一维进度坐标（DexTacHIL-RL）：https://arxiv.org/abs/2612.05756

**复验通过（沿用迭代 A–E）**：Co-VLA https://arxiv.org/abs/2606.20285 ；Duo https://arxiv.org/abs/2611.32108 ；DexDual https://arxiv.org/abs/2612.36161 ；SkilledVLA https://arxiv.org/abs/2611.41634 ；HS-MoDP https://arxiv.org/abs/2610.26169 ；HANDOFF https://arxiv.org/abs/2606.06493 ；HuGEM https://arxiv.org/abs/2612.05026 ；BiGym 2.0 https://arxiv.org/abs/2610.07594 ；CoMeBench https://arxiv.org/abs/2612.36576 ；LingBot-VLA 2.0 https://arxiv.org/abs/2607.06403 （本轮 HTTP 全部 200）；其余前轮文献见前轮 §7。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 迭代 F（UniBot World Challenge 策略产物）

> 与想法区（迭代 F）配套；来源与检索日期见想法区 §1/§7（2026-12-30 直读或 arXiv API 核验）。
> 结论先行：**本轮单点押注 I20「评测流被动遥测（PET）」——官方每次评测都是一次免费真机遥测会话（TabTabTab live viewer 逐帧镜像/零丢失/当场发现右夹爪故障并促成重跑的先例；Runs 页承诺完整评测视频），用 <1 ms 开销的服务端 wrapper 把观测统计、命令-执行时间线、异常事件全部留痕，评测后自动产出四分类归因与重跑证据包；配合新增 I19「遥操作数据考古」（命令→状态滞后谱 / 恢复段挖掘 / retake 起点，全部 CPU），把「真机评测稀缺」与「遥操作数据脏」这两个头部共性瓶颈转化为我方独有信息资产。I15 升级 v2 Slot 产出率系统（首集 triage + 10 runs 配对交错 A/B + 延迟预算表）；I6 并入 E0-9 底座×配方矩阵（2611.37173：延迟加权打分可反转 WAM/VLA 选型）；I13 修订为监督恢复专家（I19 恢复段 BC 优先）。删除 I2。**

## 1. 基线事实卡（增量 F；未列出的沿用迭代 B/C/D/E）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 官方评测配置（新，TabTabTab 转述） | **每任务 10 runs × 180 s**，铺满 5 类泛化（位置/干扰物/背景/未见物品/人为干扰）；排名先平均成功率、后进度分 | 规则手册未直读，以官方为准；推算 320 eps/机器人、~45 s/集（含 reset）与 8 机并行 4 h 吻合；10 runs/任务=天然配对 A/B 预算 |
| 官方评测视频（新） | Runs 页明示「点击详情查看**完整评测视频**」；TabTabTab 首 slot「organizers sent back **videos, not scores**」 | 免费、逐 episode 的真机第三方信号；I20 回收管道输入；若时间戳不可对齐需备用方案 |
| Live viewer 先例（新） | 镜像策略看到的**每一帧**到伦敦；评测日「no calls or telemetry were lost」；SyringeWaterTransfer 右夹爪故障当场发现→官方修复→重跑 | I20 可行性+合规先例；元数据级日志的工程成本远低于帧级 |
| 遥操作 demo 平滑=滤波伪影（新） | demo 与执行共用 `xr_teleoperate` IK+WeightedMovingFilter(0.4/0.3/0.2/0.1)：滤掉 7–15 Hz dither（保留 20–32%）、净位移 97%、~1 帧延迟；IK 另有步间大关节惩罚 | I19 的速度/抖动统计必须按滤波后口径校正；demo 平滑≠操作员平滑 |
| 开环不预测闭环（新） | 开环 held-out 真帧：UniFoLM-VLA 10.4/9.6 mm、Pi0.5 23.3/24.3 mm @8/24 步；闭环 Pi0.5 最优执行 10–16/25 步、UniFoLM-VLA 全 25 步、<16 直接失败 | E0-9 必须闭环；「每模型执行步数」是必测自由度；开环只作 sanity check |
| 延迟是分数项（新） | TabTabTab：「none of the simulated benchmarks penalize policy latency」；LLM agentic 方案因思考时间超 180 s 弃用 | 2611.37173：按实测延迟打分后 WAM(308 ms) 输给 VLA(100 ms) 4.0 mm；E0-9 选型必须延迟加权 |
| WAM vs VLA（新，2611.37173） | 同数据/接口：WAM 密集历史 +1.9 mm；每请求一帧时优势消失；两架构 chunk 交界均跳 ~19 mm | WAM 仅当 I5 缓存/蒸馏解决延迟与历史问题才入围；chunk 边界整形（I12a）跨架构通用 |
| 世界模型评测器边界（新，2612.26425） | 419 paired trials；校准 judge 与人 97.1% 一致；**排序≠逐条判定一致**；真实 rollout post-training 可改善 | I16/L1 回放分数只做初筛排序；逐条判定以真机/官方视频为准；I18 的 L1 必须声明口径 |
| 遥操作伪影（新，2611.22388） | 数百k小时级：采集系统延迟/接口摩擦/工作空间限制→成功演示内含暂停、绕路、纠错；并行控制 −43~53% 时间；柔顺控制 ↑成功率 ↓接触力 | I19 立论；found34 的 10 任务监督失明/9 任务百分位硬切=「数据从未被考古」的直接后果 |
| 一维进度坐标（新，2612.05756） | 语义手状态路径→1-D 进度坐标共享控制；触觉 43%→90%、训练 −26% | I1 进度头/I8 触发/I17 门控/I19 恢复段的统一表示候选 |
| found34 互证（新） | commit `d017acb2`（2026-10-09）「Hold the arms during the close, latch the grasp until release」 | I17「保持-锁存-验证」方向被独立实践；H15 不变 |
| 训练配方（新） | 32 任务 FLUX：18.3M 帧/667 GB；√数据量采样 epoch 差 6.6×→2.6×；128k steps（lr 峰值至 107,520+20,480 cooldown）、batch 256、8×H100 14.3 s/步≈508 机-时、4 机器链、$6,700 spot；提交 81k 步 | E0-9 成本锚点；ColorArrangement 最大涨分项=子任务 prompt+任务内增广（换色/移起点） |
| 接口/榜单/数据（复验） | unibot_submission 仍 2 commits、PR #1 open；HF 合集 32 项、LingBot LoRA 在（downloads 0）、live-flights 658 下载；官方 leaderboard/Runs 仍 Coming Soon | 无实质变化；迭代 E 引用 10 篇 arXiv 本轮 HTTP 全部 200 |

## 2. 创新清单与评分（迭代 F）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I20** | 评测流被动遥测 PET（元数据日志+异常规则+四分类归因+视频回收） | 真机评测 | **P0（新，本轮押注）** | 每场官方评测=免费真机遥测；E0-6a 定论；故障重跑证据；失败归因覆盖率 ≥80% | wrapper 1–2 天零 GPU；常开 | E0-15 合规边界（帧级留存可能受限） | 立刻做；D2 随 MVP 上线，首 slot 起常开 |
| **I19** | 遥操作数据考古 TAA（滞后谱/恢复段/retake） | 遥操作 | **P1（新）** | chunk 对齐先验；恢复训练数据零成本；评估起点库 | 3–5 天 CPU | 滤波口径混淆；启发式精度 | W1 内出 v0；人工抽验门禁 |
| I15 | Slot 产出率系统 v2（triage+配对 A/B+校准快照+重跑模板+延迟预算表） | 真机评测 | P1（深化） | slot 利用率×3；故障→重跑有据可依 | 协议 1 周+dry-run | 官方临时改流程 | 首 slot 前一周落地 |
| I18 | 72h MVP 垂直切片+分数阶梯 | 最小可行产品 | P0（保留） | 72h 拿到可测基线；契约/时序早定论 | 3 天 | L1 回放分低价值 | 保留；S0 并入 I20 空转 dry-run |
| I1 | 子任务编排+一维进度坐标+完成判定 | VLA+编排 | **P0 主押注（保留）** | 0.19→0.76 进度杠杆；完成判定 17%→90% 教训 | 阶段标签 3 天；编排 3–5 天 | 标签噪声/误判 | 深化：进度坐标统一表示 |
| I3 | 夹爪量纲校准+接触状态机 | 标定+接口 | **P0 必做** | close-no-effect/宽度失配系统修复 | 3–5 天零 GPU | 阈值漂移 | 立即；与 I20 规则同源 |
| I10 | 快速原型回路 | 快速原型 | P0 | 迭代×3–5 | 1–1.5 周 | 回放-官方秩相关不足 | 立即 |
| I17 | 双臂角色-接触协调层 BRCC | 双臂协调 | P1（上轮押注） | 双臂任务步骤分 +5–10 | 审计 2 天 CPU；v0 3–5 天 | 门控误打断 | v0 上；v1 视证据 |
| I16 | Frozen Benchmark v2 | 基准测试 | P1 | 结论可信；初筛/判定分层（TwinTrial） | 套件 2 天+管道 2 天 | 100 eps 成本 | 两阶段执行 |
| I5 | 固定声明+two-clock 缓存 | 接口+结构 | P1 | 等效延迟↓；命中 <50 ms | 1 周（接口定版后） | 缓存过期 | 采纳；E0-6a 后定参 |
| I11 | 工具路由控制面+2 Hz 慢编排 | 工具调用 | P1 | 架构复利 | 3–5 天 | 编排不同步 | W2–3 |
| I12 | 轨迹层（收窄版） | 运动规划 | P1（预算减半） | chunk 边界 19 mm 跳变改善 | 2–3 天 | 过平滑伤接触 | 只做边界/粗轨迹 |
| I8 | 任务中干预反射 | 人机协作 | P1 | 干扰场景 <10%→≥25% | 3–5 天+I19 恢复段 | 误报打断 | 与 I17/I1 统一事件总线 |
| I9 | 数据质量飞轮 | 数据质量 | P1 | held-out +≥3 pt | 1 周 | 质量代理脱节 | I19 产物并入 |
| I13 | **监督恢复专家**（修订） | 恢复训练 | P2 | 干扰恢复（零仿真） | I19 后 3–5 天 BC | 恢复段覆盖不足 | E0-8 RL 门禁保留在后 |
| I14 | MCAP 遥测（外围） | 遥测/回放 | P2 | 全链路可归因 | 1–2 天 | 写入抖动 | JSONL→MCAP 最小版 |
| ~~I6~~ | ~~辅助预训练~~ | — | **并入 E0-9** | — | — | — | 底座×配方矩阵一列 |
| ~~I2~~ | ~~Calib-Canvas~~ | — | **删除** | — | — | — | I20/I7 承接残余价值 |

**组合**：见想法区 §4。

## 3. 新增/修订创新点详述

### 3.1 I20 Passive Eval Telemetry（评测流被动遥测，P0，本轮押注）

**动机**：slot 极稀缺而信号一次性丢弃。TabTabTab 证明了三件事：评测期观测流可逐帧拿到（live viewer 镜像每帧、零丢失）；它可以转化为**硬件故障证据并换来官方重跑**；官方本身会发回完整评测视频（Runs 页承诺）。我们把这从「事后救火」升级为**常开的被动评测基础设施**：每个 get_action 调用都是一条遥测记录，每场评测都是一次免费真机部署实验。

**与现有做法的差异**：
- vs TabTabTab live viewer：他们是为了人盯监控而建；PET 是为**自动化归因**而建（在线异常规则 → 评测结束即出四分类报告 → 硬件故障证据包自动成档），且默认只存元数据（合规友好），帧级留存是可选层。
- vs 事后看官方视频：视频只有外观，PET 有**我方命令与观测的时间线**（谁先谁后、chunk 是否重叠、命令-执行滞后），两者交叉验证才能定位「策略错 vs 执行错」。
- vs I17/I3 的接触检测：同一套 close-no-effect 信号在评测流里复用（I3 标定阈值 → I17 门控 → I20 记录），不是三套实现。

**设计（四层）**：
1. **元数据日志层（D2，零 GPU，<1 ms 开销）**：每次 get_action 记录——单调时间戳、观测签名（形状/dtype/NaN/相机帧校验和/本体统计量/双夹爪宽度）、返回 chunk 统计（范数/首步增量/夹爪命令）、端到端延迟、事件标志；JSONL 追加写（I14 增量转 MCAP）。
2. **在线异常规则层**：`close_no_effect`（命令闭合 & 宽度 k 帧不变）、`proprio_frozen`（本体零变化 >N 次调用）、`frame_stuck`（同一校验和 >M 次）、`latency_spike`（滑窗 p95 超阈）、`contract_violation`（形状/dtype/NaN）、`interference_suspect`（本体/残差突变）；报警 <60 s（TabTabTab 口径）。
3. **评测后归因层（自动报告）**：episode 切分（reset 特征）→ 每失败 episode 归入四类：我方契约错误 / 官方执行硬件故障 / 策略质量问题 / 干扰场景；硬件类自动生成证据包（命令-观测曲线截图 + 时间线），按 TabTabTab 先例向官方申请重跑。
4. **官方视频回收层**：Runs 页视频 → 抽帧 → I16 进度代理评分器打分 → 与观测流时间线对齐（目标 ±2 s）；不一致即调查（评分器或对齐问题）。视频回收率进 I15 pre-flight 检查项。

**合规门（E0-15，先决）**：书面/邮件确认 ① 评测期元数据留存是否允许（预期允许：这是我们自己的服务日志）；② 帧级留存是否允许（不确定则默认关）；③ 评测观测**不用于训练**（除非规则明确允许）；④ 重跑申请流程与证据格式；⑤ slot 时长/配额/评测日模型更新政策。L0（纯元数据+延迟）在任何合理解读下都应安全，作为兜底层常开。

### 3.2 I19 Teleop Artifact Archaeology（遥操作数据考古，P1，新）

**动机**：33k 演示全是遥操作产物，且与执行共用 IK+滤波管线（demo 平滑是伪影，TabTabTab 附录 C）；2611.22388 证明采集系统会把暂停/绕路/纠错塞进「成功」演示。三类伪影各有下游用途：延迟→chunk 对齐（I5/I12/E0-6a 先验）；恢复段→干扰恢复训练与剧本（I8/I13/I9）；retake→评估起点（I16）。全部 CPU 可跑，一周内出 v0。

**与现有做法的差异**：
- vs E0-13（手别审计）：E0-13 只看手别/共激活；TAA 看时间结构（滞后、纠错、retake），两者共享读数管道但互补。
- vs found34 审计：他们审计的是自己 supervisor 的标签；TAA 审计的是数据本身的采集伪影。
- vs I9 质量飞轮：TAA 是 I9 的「采集层」输入源（CI-MSE 是「拟合层」代理）。

**算法要点**（滤波口径校正贯穿）：
- **滞后谱**：对每 episode 估计 `argmax_lag xcorr(命令关节速度, 观测关节速度)`，`max_lag=15` 帧（0.5 s）；先减去已知 IK 滤波 ~1 帧 + 光滑偏置（用 TabTabTab 附录 C 参数复现滤波器做反卷积对照）；输出任务级 `latency_profile.json`（中位数 + bootstrap CI）。该滞后同时是**执行管线滞后**的先验（官方评测机器人同款管线），直接进 I5 的 chunk 时间参数化与 E0-6a 假设表。
- **恢复段挖掘**：扫描 close 事件 → `width_changed=False` 持续 k 帧（close-no-effect）→ 找 reopen → 找其后首个成功 close（宽度变化+保持）；截取 (失败语境 2 s, 恢复段) 对；辅以「接近中方向大反转」「接触后突然后撤」两类模式；人工抽验精度 ≥80% 才入库。
- **retake 检测**：episode reset 后首 2 s 与库内其它 episode 前缀做本体状态 DTW 距离，低于阈值记为 retake 对；输出 `(task, aligned_state)` 起点表。
- **清洗 manifest**：纠错段标记权重（默认 ×0.3 不删除）；恢复段另存为正样本集；全部保留原始数据不覆盖（可回溯）。

### 3.3 I15 v2 Slot 产出率系统（深化）

- **首集 triage**：slot 开始对 6 个分层任务（易抓放/精细接触/双臂/长程/干扰/未见物品）各跑 1 ep；任一出现契约级失败（NaN/超时/0 动作）→ 15 min 内回滚 checkpoint，避免整段 slot 报废（TabTabTab 130 周里最贵的教训）。
- **配对交错 A/B**：利用每任务 10 runs 的天然配对，两 checkpoint 按任务内交替（A,B,B,A 顺序），报告配对差值与 McNemar CI（I16 v2 功效口径：20 eps 只能看进度趋势，成功差 ≥26 pt 才算数）。
- **校准快照**：slot 前后各存一份观测统计基线（相机校验和分布、夹爪开合行程、本体零位）——跨 slot 漂移归因的锚点。
- **延迟预算表**：把「延迟是分数项」制度化——记录每任务 180 s 预算内被延迟吃掉的比例（policy 调用 p50/p95 × 每集调用数），与 I5 缓存命中率联动；目标 p95 <900 ms（I18 口径）。
- **重跑请求模板**：I20 证据包 + 官方视频引用 + 具体故障描述（右夹爪命令闭合/观测半开式样），预先写好、评测日填空即发。

### 3.4 I13 修订：监督恢复专家；I8/I1 的进度坐标统一

- **I13（监督恢复优先）**：用 I19 恢复段库训练小规模恢复 BC（输入：失败语境帧+本体+当前子任务；输出：恢复动作块），与主策略在 I11 注册表内路由触发；零仿真、无 sim-real 风险；RL 选项保留在 E0-8 门禁之后不占主线程。
- **I8/I1（一维进度坐标，2612.05756 思想）**：每任务定义从演示聚类的**进度标量 s∈[0,1]**（接触事件+夹爪状态+子任务标签监督），I1 完成判定头、I8 干预触发阈值、I17 门控条件、I19 恢复段标注全部挂在同一坐标上，避免四套阈值漂移；进度头输出同时供 I16 进度代理使用。

## 4. 关键伪代码

### 4.1 I20 遥测 wrapper（服务端，<1 ms 元数据层）

```python
class TelemetryPolicy:
    """Wraps any policy; logs metadata only; alert <60s on hardware faults."""
    def __init__(self, policy, log_path, calib, rules):
        self.policy, self.rules, self.calib = policy, rules, calib
        self.w = JSONLWriter(log_path)            # append-only; I14->MCAP off-thread
        self.prev = None

    def get_action(self, obs):
        t0 = time.monotonic()
        sig = obs_signature(obs)                  # shapes/dtype/nan/checksums/proprio/gripper widths
        chunk = self.policy.get_action(obs)
        lat = time.monotonic() - t0
        ev = self.rules.check(self.prev, sig, chunk, lat, self.calib)
        # ev: close_no_effect | proprio_frozen | frame_stuck | latency_spike
        #     | contract_violation | interference_suspect
        if ev and ev.severity == "fault":         # e.g. close_no_effect for k calls
            alert(ev, context=self.recent(n=64))  # <60s; TabTabTab precedent
        self.w.write(dict(t=t0, lat_ms=lat * 1e3, sig=sig,
                          chunk=chunk_stats(chunk), ev=ev.tags))
        self.prev = (sig, chunk)
        return chunk

def attribute_episodes(log):                      # post-run auto report
    eps = split_by_reset(log)                     # proprio returns to zero-pose
    for ep in eps:
        cls = classify(ep)  # our_contract | hardware_fault | policy_quality | interference
        if cls == "hardware_fault":
            emit_rerun_request(ep)                # command-vs-observed gripper curve + timeline
    return report(eps)
```

### 4.2 I19 三算法（CPU，只读 parquet）

```python
def command_state_lag(ep, filt_params):           # per task: latency_profile.json
    qc, qo = ep["action_joint"], ep["state_joint"] # (T,7) 30 Hz
    vc, vo = grad(qc), grad(qo)
    lag = argmax_lag(xcorr(vc, vo), max_lag=15)    # commands lead observed state
    lag_corr = correct_for_filter(lag, filt_params)  # undo IK WeightedMovingFilter bias (~1 frame)
    return dict(lag_frames=lag, lag_corr=lag_corr,
                ci=bootstrap_ci(lag_corr, n_boot=1000))   # per-task median + CI

def recovery_segments(ep, calib, k=15):
    segs = []
    for c in detect_close_events(ep):              # close command onset
        if not width_changed(ep, c, window=k):     # close-no-effect
            reopen = find_gripper_reopen(ep, after=c)
            retry = next_successful_close(ep, after=reopen, calib=calib)
            if retry:
                segs.append(dict(ctx=ep[max(0, c.t - 60):c.t],   # 2 s failure context
                                 rec=ep[reopen.t:retry.t_end],   # recovery action
                                 fail_mode="close_no_effect"))
    segs += mine_backoff_segments(ep)              # approach reversal + retreat patterns
    return segs                                     # human-verify >=80% before banking

def retake_starts(episodes):
    out = []
    for i, ep in enumerate(episodes):
        for j, other in enumerate(episodes[:i]):
            if dtw_prefix(ep.state[:60], other.state[:60]) < TAU:  # first 2 s match
                out.append((ep.task, aligned_state(ep, other)))
    return out                                       # eval start-state bank for I16
```

### 4.3 I15 v2 首 slot triage 协议

```python
TRIAGE_TASKS = ["ColorArrangement", "PlugCharger", "FoldTowel",
                "OrganizeTools", "InterferenceSuite", "UnseenObjectSuite"]

def first_slot(slot_minutes, ckpts=("candidate", "fallback")):
    preflight()                                    # I20 dry-run + dual-gripper consistency + calib snapshot
    for task in TRIAGE_TASKS:                      # 1 ep each, ~10 min total
        r = run(task, ckpt=ckpts[0], n_ep=1, tele=TelemetryPolicy)
        if r.contract_failed():                    # NaN / timeout / zero action
            switch(ckpt=ckpts[1]); log("rollback", task); break
    for task in A_B_TASKS:                         # paired-interleaved, 10 runs each
        for i, ck in enumerate(("A", "B", "B", "A", "A", "B", "B", "A", "A", "B")):
            run(task, ckpt=ck, n_ep=1, tele=TelemetryPolicy)   # I16 paired-seed discipline
    postflight()                                   # calib snapshot + report + video harvest check
```

## 5. 实验设计与门禁（增量 F）

### 5.1 新增实验

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| **E0-15**（D1） | 合规核查：元数据留存/帧级留存/评测观测训练边界/重跑流程/slot 配额与评测日更新政策 | 书面确认 + 合规清单 | I20 各层按清单裁剪；L0 元数据层无条件常开 |
| **E0-19**（D4–D5，CPU） | 32 任务滞后谱（滤波校正）+ 恢复段挖掘 + retake 起点 + 清洗 manifest | `latency_profile.json`、`recovery_bank.parquet`、`retake_starts.json`、清洗数据变体 | H18：≥28/32 任务 CI ≤100 ms；恢复段 ≥50 段且人工精度 ≥80%；retake ≥200 且覆盖 ≥20 任务 |
| **E0-20**（W1） | I20 dry-run：L1 回放 + L2 LoRA 上挂 wrapper 全链路 24 h；异常规则注入测试（合成 close-no-effect/冻结/延迟尖峰） | 检出率/误报率表 + JSONL→MCAP 转储 | 注入故障 100% 检出、误报 ≤5%；24 h 日志零丢失 |
| **首 slot**（E0-6a 合并） | I15 v2 协议（triage→配对 A/B）+ I20 常开 + 视频回收 | 时序备忘录 + 归因报告 + 重跑证据包（若触发） | H17：覆盖 ≥95%、报警 <60 s、归因 ≥80%、视频-观测对齐 ±2 s |

### 5.2 门禁

- **H17（I20）**：见上；若 E0-15 否决帧级留存，I20 降级为 L0 元数据层并维持全部延迟/事件指标。
- **H18（I19）**：见上；滞后谱未达标的任务标记「时序先验不可用」，I5 退化为保守 chunk 参数。
- H15（I17）/H16（I18）/H13'（I16）/H14（I5）/H11/H12 沿用迭代 E；H12 pre-flight 追加「I20 空转 dry-run」与「校准快照」两项。

## 6. 资源、许可与时间表（增量 F）

| 项目 | 需求 | 说明 |
|---|---|---|
| 数据 | 32 任务 parquet 状态+动作列（E0-19 只读，哈希留证）；官方评测视频（首 slot 起回收）；found34 live-flights（回放测试用） | E0-19 全 CPU；视频回收依赖 Runs 页承诺，缺视频记为异常 |
| 计算 | I20 wrapper/I19 全 CPU；I13 监督恢复 1 卡 3–5 天（I19 之后）；其余沿用迭代 E | 不新增 GPU 大项 |
| 许可 | 遥测日志含我方服务输出，属自产数据；官方评测观测**不用于训练**（E0-15 确认前默认）；视频仅用于诊断复盘 | 评测日不更新模型（待 E0-15 确认） |
| 时间 | D1 E0-15 合规 + I18 契约；D2 I20 wrapper + L1；D3 L2 + 首 slot 预约；D4–D5 E0-19；W1 E0-20 + I16 v2 + I17 v0；W2 E0-6a + E0-9 初筛；W2–3 I1 进度坐标 + I11；W4 I8/I13 恢复（用 I19 产物） | 每步门禁见 §5 |

## 7. 风险登记（增量 F）

| 风险 | 影响 | 应对 |
|---|---|---|
| E0-15 否决评测期留存 | I20 帧级层失效 | L0 元数据层（延迟/统计/事件）常开——任何合理解读下都是我方服务日志；合规前不存帧 |
| 元数据日志拖慢热路径 | 延迟吃分 | <1 ms 预算异步写；压测纳入 I18 验收（p95 <900 ms 含 wrapper） |
| 异常规则误报 | 干扰正常评测/浪费 slot | E0-20 注入测试校准阈值；fault 级报警仅 close-no-effect 与契约违规两类高置信事件 |
| 官方视频时间戳不可对齐 | 视频回收层失效 | 备用：按 episode 起止事件对齐（±2 s 放宽到 ±5 s）；仅用于复盘不进自动指标 |
| 滤波口径混淆导致滞后估计偏 | I5/I12 参数错 | 用 TabTabTab 附录 C 参数复现滤波器做反卷积对照；CI 不达标任务不用先验 |
| 恢复段启发式精度不足 | I13 训练数据脏 | 人工抽验 ≥80% 才入库；fail_mode 分层；不足则只用于 I8 剧本不用于训练 |
| retake 起点过拟合到遥操作分布 | I16 评估偏乐观 | retake 起点与随机起点双轨报告；OOD 起点沿用 I16 v2 稀疏区域生成 |
| 「每任务 10 runs×180 s」转述不准 | slot 预算错 | 首 slot 实测 episode 节奏与官方配置回写；预算表随实测更新 |
| found34 方向趋同（hold-锁存已出现） | I17 新颖度下降 | I17 的差异点在「跨臂门控+handover 原语+可插拔运行时层」而非单臂锁存；加快 v0 证据产出 |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：I20「评测流被动遥测（PET）」——在 E0-15 合规边界内，用 <1 ms 的服务端元数据日志把官方每一场真机评测变成免费、可归因、可重跑申辩的遥测会话（TabTabTab 逐帧监控发现右夹爪故障并促成重跑的先例 + Runs 页完整评测视频承诺是可行性与合法性的双重锚点），它以近零成本同时回答 E0-6a 时序、硬件故障归因、失败四分类与延迟预算四个问题，并让 I15/I16/I17/I19 的所有真机判断都建立在留痕证据之上；I19 的遥操作考古（滞后谱/恢复段/retake）是同期性价比最高的数据侧增量。**
<!-- ARTIFACT:END -->
