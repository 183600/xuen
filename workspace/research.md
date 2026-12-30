# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 迭代 G（UniBot-V1 参赛策略研究；灵感词：意图识别 / 热管理 / 手势识别）

> 检索日期：2026-12-30。迭代 A–F 确立的「证据 → 假设 → 创新清单 → 押注」格式与 I1/I3/I5/I8/I9/I10/I11/I12/I13/I15/I16/I17/I18/I19/I20 全部**保留并深化**；本轮按新灵感词新增 **I21「干扰意图感知与响应路由（IIPR）」（P0，本轮押注）**与 **I22「热-时序漂移管理（TSDM）」（P1）**；**I1 升级 v2**（吸收 GUIDER 2.0 的 switch-aware 步骤重接地 + 条件性任务意图自证）；**I15 升级 v2.1**（单任务不计分测试通道进 slot 策略）；**I14「MCAP 遥测」并入 I20**（它本只是 I20 日志层的格式选项），释放 ID。**本轮最大情报增量：飞书规则手册首次直读成功**（迭代 A–F 均未读到），多条 E0-15 开放项当场关闭。前序删除项（I2、I4、I6→E0-9、20 eps 门禁、I12 微抖动重投入、sim-mix 主提升、ROS 2 热路径等）维持删除。

## 1. 赛事情报核实（截至 2026-12-30，全部本轮直读/API 复验）

### 1.1 官方三页与接口仓库（复验，无实质变化）

- **挑战页**（[challenges.html](https://unibot.unitree.com/challenges.html)，webfetch 直读）：与迭代 F 一致——32 任务 / 32,000 演示 / 169 小时，抓取、放置、双手协调三类能力；参赛流程不变。
- **排行榜页**（[leaderboard.html](https://unibot.unitree.com/leaderboard.html)，直读）：仍 **Coming Soon**；版式说明「按平均成功率与步骤分综合排序，支持按用户/模型/任务筛选」未变。
- **Runs 页**（[runs.html](https://unibot.unitree.com/runs.html)，直读）：仍 Coming Soon；「点击详情查看**完整评测视频**」承诺维持。
- **unibot_submission**（GitHub API）：2 commits、pushed_at 2026-08-21 不变；**PR #1（conformance tests，2026-12-22）仍 open 未合并**，open issues=1 即该 PR。**勘误**：首 commit `caa0f384` committer date 为 **2026-07-10**（F 轮记 2026-06-26，以 API 为准）；v2 commit `edd0a1c9` 支持观测级 frame-skipping stacking 与测试端图像缩放。
- **found34 仓库**（GitHub API）：最后 commit 2026-12-22 全部为 docs 链接——**assembly connector insertion 实验**（精细接触方向）、**speech-to-sign-to-robot 项目**（人信号接口方向）、HF live-flight 数据集发布；`d017acb2`（2026-10-09）hold-锁存维持。found34 无新的榜单动作，但两条实验线分别与 I17（接触验证）和 I21（人信号→机器人）方向互证。
- **HF**（API）：`ezhoureal/lingbot-vla-v2-unibot-lora` 维持（2026-08-02，downloads 0）；`palontologist/found34-unibot-live-flights`（2026-12-22，downloads 658）+ **新发现镜像 `21givenchy/found34-unibot-live-flights`（downloads 941，高于原库）**。search=unibot 仅返回这 2 个数据集；unitreerobotics 作者页按下载排序前 100 项未见 unibot 系——F 轮同日 API 核验的「32 数据集合集」结论维持，合集条目页本轮未能重新枚举（轻微开放项）。
- **第三方数据集页**（DDG 快照，摘要级）：[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)「~169 h、**33,276 episodes**、**Dex1 夹爪**、LeRobot v3、**Apache 2.0**」；[Superdata RobotAI](https://superdata-robotai.com/en/datasets/unibot-v1-challenge/)「2026-10-15 开源，G1 + Dex1」——**Dex1 夹爪**为 I3/I17 的新增硬件事实（量纲与语义按 Dex1 校准）。

### 1.2 飞书规则手册首次直读（本轮最大情报增量）★

经 `r.jina.ai` 代理成功读取手册前半（1.1–2.1；渲染在 2.1 处截断，后续章节仍未获取；直连 feishu webfetch 依旧失败，**可复现路径：r.jina.ai**）。新官方事实：

1. **单模型强制**：「All tasks must be completed using a single model; **mixing multiple models for different tasks is not permitted**」——I11/I21/I22 的一切路由必须发生在**单模型系统内部**（prompt/chunk/时序），不得按任务切换模型。
2. **架构不限**：「no restriction on model architecture (World Models, VLAs, and other approaches are all eligible)」——E0-9 底座×配方矩阵的官方依据。
3. **不计分单任务测试通道**：Single-Task Testing Channel——可单独测试个别任务，成绩不计入排行榜。**含义**：契约验证、I3 标定、I21 干扰探针有了零榜单风险的官方入口；I15 v2.1 的 triage/探针应优先走该通道（配额待确认）。
4. **排名规则官方化**：实时排行榜按 **32 任务总平均成功率**排序；平局比**总平均步骤分**；再平局按**更早提交日期**。
5. **10 runs = 5 类泛化 × 各 2 次**（2.1 明文）：每任务恰 **2 集**人为干扰 → 全场 **64/320（20%）** episode 为干扰集。I21 的收益分母第一次被官方钉死。
6. **自部署责任**：平台只做远程 API 调用，不提供算力；模型须在统一约束下保持稳定在线推理（全自动评测）。
7. 委员会保留**修订规则/裁定硬件与场地异常/解释最终排名**的权利（写入风险登记）。
8. 任务描述 wiki 表（Sheet1）无登录权限，任务级泛化明细仍缺（开放项）。

### 1.3 TabTabTab 复盘全文重读（2026-12-18 版，r.jina.ai 直读；本轮新提取增量）

1. **终榜数字（当前公开最强基线）**：平均任务进度 **52.1**、总成功率 **31.6%**；自述「优于一些更大的公司」。官方榜单未开，榜首归属未知（用户侧「榜首 <30%」与该数字同量级，结论不冲突）。
2. **编排器全细节**：Qwen3.5-9B + LoRA，每 16 控制节拍运行一次（~0.5 s）；held-out **步骤选择正确率 93.7%**；**难点是完成判定**——早期版本仅 **17%** 的已完成步骤被推进（机器人保持完成姿态 >1 分钟），终版 **90%**。→ I1 完成判定头是已验证的失分点修复杠杆。
3. **「声明 16 步、缓存 32 步」技巧**：告诉机器人服务端每次只服务 16 步 → 机器人每 0.5 s 重询 → 编排器每半秒获得新鲜视角；FLUX 实际每两次请求跑一次，其余从缓存 chunk 取。→ **I5 two-clock 缓存的实证同款**，且 I1 的事件粒度由此解锁。
4. **服务拓扑**：8 机器人 ×（2 H20 策略 + 1 H20 编排器）= **24 GPU**（阿里云杭州），单次策略调用端到端 **~1 s**。→ I22 算力面基线：持续 4 小时 24 卡推理。
5. 评测规则与手册 2.1 互证：每任务 10 runs × 180 s，五类泛化含「a human interfering mid-task」。
6. **附录 C 增量**：策略方向反转率 61–69%/步 vs 遥操 <1%；慢带以上运动功率占比 0.77–0.85 vs 0.11–0.15；**真机位置增益 80/40 vs 仿真 300/400**——增益差异是「控制行为随硬件/热状态变化」的线索，I22 真机面的佐证。
7. 附录 D（沿用 F）：32 任务 like-for-like 子任务 prompt 0.19→0.76 进度、0/100→31/100；FLUX 32 任务子任务 prompt 在 ColorArrangement 达 1.00。
8. LLM agentic 弃用 = 思考时间吃墙钟；「none of the simulated benchmarks penalize policy latency」。

### 1.4 本轮新文献（arXiv API/abs 页核验，2026-12-30；灵感词直接命中）

- **Tripwire（[2611.27182](https://arxiv.org/abs/2611.27182)，2026-11-20）**：训练无关、事件驱动的 agent harness——**agent 给自己编程断点（tripwire）**：每次策略调用时写一个轻量有状态 Python 程序，与策略并行运行，可查询紧凑 VLM（如定位人并测距），决定调用继续或交还控制；触发时暂停策略并带原因返回、重写断点继续。三个 VLA + 一个 WAM 在 RoboHD（168 RoboCasa365 场景）评测。**I21 的架构锚点**：干扰响应应实现为「我方 agent 层内的可编程断点」，而不是等下一次编排节拍——标准化 API 给了我们观测流，agent 层拥有干预策略。
- **Thermal-Headroom Routing（[2610.35231](https://arxiv.org/abs/2610.35231)，2026-10-26）**：环境高温 → 处理器热节流；闭环 RC 热模型预测温度、排除会越过节流阈值的检测器配置；45–55 °C 下消除节流、deadline miss −3.9~7.5 pt、每按时帧能耗 −12~13%。**I22 的算力面锚点**：热状态是一等部署变量，可用轻量热模型 + 路由管理。
- **GUIDER 2.0（[2611.39597](https://arxiv.org/abs/2611.39597)，2026-11-29）**：switch-aware 人类意图推断——操作者中途切换目标区域/对象/抓取方式时，TCN+GRU（前 3 s 运动）+ 事件级 MLP 检测意图切换并并入概率信念更新；10 万条移动底盘轨迹 + 750 条操作轨迹（仿真生成，LLM 标注）。**I1 v2 的锚点**：把「switch 检测」用于编排器的步骤失效重接地（与 TabTabTab 完成判定 17%→90% 同族问题）。
- **SAID（[2612.20185](https://arxiv.org/abs/2612.20185)，2026-12-12）**：操作者以手部动作只表达意图（运动词汇表命令 + 速度），学习型控制器协调执行；意图解码器与通用控制器解耦、即插即用。**I21 L2→L3 分层佐证**：意图分类与执行解耦。
- AgentHOI（[2612.07435](https://arxiv.org/abs/2612.07435)，2026-12-04）：可提示 agentic 框架，人形-物体交互超出预定义技能时免重训扩展（背景）。
- EgoREACH（[2612.17667](https://arxiv.org/abs/2612.17667)，2026-12-10）：真实工作场景自我中心 3D 手部姿态数据集（动作/相机轨迹/3D 手姿）——I21 手部感知的适配/预训练资源。
- AffectiveVLA（[2611.07712](https://arxiv.org/abs/2611.07712)，2026-11-05）：人-人形社交接触的意图感知 VLA 安全控制（人形+意图+接触背景）。
- VLPSA（[2609.22462](https://arxiv.org/abs/2609.22462)，2026-09-18）：视觉-语言安全动作，学习策略的全身碰撞安全（干扰场景安全响应背景）。
- 检索到但暂不立项（留档）：Intent-Informed MPC（2610.25436）、Belief-Based Policy Composition（2612.07790）、Guided Diffusion 共享自治（2612.17166）、TinyML 双手手势接口（2509.19521）、mm-wave 手势控制（2509.12008）。

### 1.5 复验与勘误

- F 轮 4 篇关键文献（2611.37173、2612.26425、2611.22388、2612.05756）+ 2606.20285 + 2607.06403 本轮 abs 页 HEAD **全部 200**；摘要级结论沿用。
- **勘误 1**：unibot_submission 首 commit 日期以 committer date 为准 = 2026-07-10。
- **勘误 2**：HF search=unibot 仅 2 数据集（原库 658 dl + 镜像 941 dl）；32 项合集条目页本轮未重新枚举，结论以 F 轮同日核验为准。
- RoboColosseum G1 榜：JS 渲染不可读（仅标题），维持前轮口径。

### 1.6 开放项更新（E0-15 缩表）

手册直读后**已关闭**：单模型边界、架构自由、单任务测试通道存在、排名/平局规则、10 runs 结构。**仍开放**（后续章节未读到 + 需官方确认）：
1. 评测期遥测/日志留存边界（元数据 vs 帧级）；
2. 评测观测能否用于训练；
3. 评测日能否更新模型/更换 checkpoint；**服务端热降级切换（同一单模型系统内的 fallback checkpoint）是否触犯「多模型混用」**（I22 降级梯合规性）；
4. 单任务测试通道的配额/预约方式/是否与正式评测同机同任务配置；
5. 干扰协议细节（干扰者动作类型与强度；可否预知）；
6. episode 时长/超时/重置官方精确值（180 s 仍是 TabTabTab 转述）；
7. 步骤分（step score）官方定义；
8. 官方评测视频发布范围与时延。

## 2. 头部瓶颈拆解（F 版 16 条保留 + 第 17–18 条新增）

1–16 保留（不重述：多任务/长程阶段塌缩、训练/评测分布错配、180 s 墙钟+远程 API+并发、相机/外观域偏移、执行器标定与接触精度、数据标注粗+质量不均、干扰恢复缺失、chunk 边界与运动学病理、0.5–1 s 响应窗口、评测标尺问题、子任务语义与完成判定、双臂角色与接触协调、评测统计功效与噪声、契约与工程冷启动、真机评测信息闭环断裂、遥操作伪影未清洗）。新增：

17. **（新增）干扰场景的「感知-预测-响应」断裂**：人为干扰占 64/320 集（手册 2.1：5 类 × 各 2 次），且在规则中**公开预告**，但公开方案中没有专门的干扰者感知模块——TabTabTab 靠编排器 + 人盯 live viewer；I8 类反射是本体感受驱动的被动响应；干扰者明明出现在视觉里（手/物体运动）却无专门感知通道。典型失败链：目标被移走 → 策略抓旧位置 → 空抓/脱开 → 编排器完成判定误触发或卡死 → 整集归零。学术侧 Tripwire 证明 agent 自编程断点可行、GUIDER 2.0 证明意图切换可检测、SAID 证明意图-执行可解耦，但无一 将「干扰者手部意图 → 短时预测 → 响应路由」做成完整栈。
18. **（新增）长会话热-时序协变量未建模**：4 h × 320 集连续推理（24 GPU 持续负载）+ 320 集连续运动——GPU 热节流与机器人侧热漂移同时是（a）延迟吃分（延迟是分数项；TabTabTab 单次调用 ~1 s 已是预算大头）、（b）A/B 不可交换性（TabTabTab 17% flip 率的功效分析假设 i.i.d.，长会话漂移破坏它）、（c）硬件故障归因盲区（SyringeWaterTransfer 夹爪故障未查热相关）的潜在公共原因；2610.35231 证明热感知路由是真实杠杆，但机器人评测工程界无人使用。

## 3. 灵感词落点与本轮假设

- **意图识别** → **I21「干扰意图感知与响应路由（IIPR）」+ I1 v2「switch-aware 步骤重接地」**。把「意图」拆三层：**L0 任务意图**（episode 开始识别任务/校验 API 提供的任务标识——条件性：E0-6a 确认 obs 是否带任务 ID，若带则砍掉 L0）；**L1 自身意图**（I1 的子任务/一维进度坐标，已有）；**L2 干扰者意图**（新：从手部轨迹分类干扰原语 + 0.5–1 s 短时预测）。三层共用 I11 事件总线与 I17 门控；I8 反射库变成 L2/L3 的一个订户（感知补全，不替换）。
- **手势识别** → **I21 的感知核心**。G1 相机（头+腕）里的「手势」= 干扰者的手。现成手部检测/关键点模型（EgoREACH 类数据适配 + 官方视频/自采回放/合成抠贴微调）在**异步旁路** 2–4 Hz 运行，ROI 裁剪、零热路径开销；v0 规则分类、v1 时序头。found34 的 speech-to-sign-to-robot（2026-12-22）提示社区正走向人信号接口，但 UniBot 评测里「手势」的正确对象是**干扰者**，不是指令输入。
- **热管理** → **I22「热-时序漂移管理（TSDM）」**，三个平面：**算力面**（1 Hz nvidia-smi/DCGM 采样入 I20 日志；p95 延迟~温度回归；节流→预登记降级梯 primary→蒸馏/量化 fallback→缓存延长，合规性挂 E0-15）、**真机面**（obs 暴露温度则记协变量，否则用代理：会话时长/调用数/命令-观测宽度残差漂移；`calib_drift_suspect` 进 I20 异常规则）、**统计面**（I15 v2.1 配对交错 A/B 增加热/会话分层协变量校正；I3 校准快照记录热状态）。

**可证伪假设（H1–H18 保留；H19/H20 新增）：**
- **H19（I21）**：E0-21a——≥200 段人工标注干扰片段（官方视频+自采回放+found34 live-flights+合成抠贴）上手部存在检测 **F1 ≥0.85**、误报率 ≤10%；E0-21b——4+1 类干扰意图（移走目标/遮挡/接触手臂/摆弄干扰物/无）分类准确率 **≥75%**；E0-21c——回放配对 A/B：I21 路由使冻结 top-2 checkpoint 的**干扰类进度 +≥5 pt** 且非干扰类回退 ≤1 pt；事件延迟（obs→决策）**p95 ≤500 ms**（异步旁路，热路径零增量）。
- **H20（I22）**：24 h soak——热防护开启时 GPU **p95 延迟漂移 ≤10%**、不可归因节流尖峰 = 0；I20 日志热/会话协变量覆盖率 ≥95%；4 h 会话等效回放中命令-观测宽度残差漂移被量化且 `calib_drift_suspect` 误报 ≤1 次/会话；若 obs 含温度：温度-跟踪滞后相关报告带 bootstrap CI。
- H17（I20）/H18（I19）/H15（I17）/H16（I18）/H13'/H11/H12/H14 及 H1–H10 沿用 F/E 门禁；H12 pre-flight 增补「单任务通道探针」项。

## 4. 本轮创新清单（G 版）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| **I21** | **干扰意图感知与响应路由 IIPR**（异步手部感知→意图分类→Tripwire 式自编程断点→路由表；含条件性 L0 任务意图自证） | 意图识别+手势识别 | **P0（新，本轮押注）** | 新增；64/320 官方分母 + Tripwire/GUIDER 2.0/SAID 三重学术锚点 |
| I22 | **热-时序漂移管理 TSDM**（算力面降级梯+真机面代理漂移+统计面分层校正） | 热管理 | **P1（新）** | 新增；2610.35231 + 延迟是分数项 + 17% flip 的 i.i.d. 假设 |
| I1 | 子任务编排 + 一维进度坐标 + **v2 switch-aware 步骤重接地** | 结构+编排+意图 | **P0 主押注（保留）** | 深化：GUIDER 2.0 switch 检测 + 完成判定 17%→90% 教训 + 16 步声明粒度 |
| I20 | 评测流被动遥测 PET（元数据日志+异常规则+四分类归因+视频回收） | 真机评测+接口 | **P0（上轮押注）** | 深化：日志 schema 自 D2 起含热/会话协变量字段；I14 并入 |
| I15 | Slot 产出率系统 **v2.1**（triage 走单任务通道+配对交错 A/B+校准快照+重跑模板+延迟预算表） | 真机评测 | P1（深化） | v2.1：不计分单任务通道承接 triage/标定/干扰探针 |
| I18 | 72h MVP 垂直切片+分数阶梯 | 最小可行产品 | P0 | 保留 |
| I3 | 夹爪量纲校准+接触状态机（**按 Dex1 量纲校准**） | 标定+接口 | **P0 必做** | 深化：Dex1 夹爪事实 + 会话漂移 re-zero 挂 I22 |
| I10 | Rapid Prototyping Loop | 快速原型 | P0 | 保留 |
| I19 | 遥操作数据考古 TAA（滞后谱/恢复段/retake） | 遥操作+数据 | P1 | 保留（W1 出 v0 门禁不变） |
| I17 | 双臂角色-接触协调层 BRCC | 双臂协调 | P1 | 保留；Dex1 量纲进审计 |
| I16 | Frozen Benchmark v2 | 基准测试 | P1 | 保留；增干扰分层报告（E0-21c 输入） |
| I5 | 固定声明+内部自适应分块+two-clock 缓存 | 接口+结构 | P1 | 深化：TabTabTab「16 步声明/32 步缓存」实证同款 |
| I11 | Tool-Routed Control Plane（2 Hz 慢编排） | 工具调用 | P1 | 深化：I21 路由器宿主 + 事件总线时序语义 |
| I12 | Planner-in-the-Loop 轨迹层（收窄版） | 运动规划 | P1（预算减半） | 维持；19 mm 证据无变化 |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 深化：降为 I21 事件总线的订户（本体感受通道） |
| I9 | Data Quality Flywheel | 数据质量 | P1 | 保留；I19 产物照旧并入 |
| I13 | 监督恢复专家 | 恢复训练 | P2 | 保留（I19 恢复段 BC 优先） |
| ~~I14~~ | ~~MCAP 遥测~~ | — | **并入 I20** | JSONL→MCAP 只是 I20 日志层格式选项；释放 ID |
| ~~I6/I2/I4~~ | — | — | 维持删除 | 无新证据复活 |

**组合**：`D1–D3：E0-15（缩表后 8 问，含 I22 降级梯合规与单任务通道配额）→ I18 72h MVP + I20 wrapper（日志 schema 自 D2 起含热/会话协变量）→ D4–D5：E0-19 遥操作考古 + E0-13 双臂审计（CPU）→ W1：E0-20 wrapper dry-run + E0-22 24h soak + I16 v2 + I17 v0 → W2：E0-6a 首 slot（单任务通道探针先行：契约/标定/温度字段/任务 ID 字段）+ E0-9 初筛 → W2–W3：E0-21a/b 干扰数据与意图分类 + I21 v0 规则路由 + I1 v2 switch-aware + I11 → W4：I8/I13 监督恢复（I19 产物）+ I21 v1 学习头（若 E0-21 通过）+ E0-21c 回放 A/B → I9 后台`。

## 5. 修剪记录（本轮增量）

- **删除 I14「MCAP 遥测」独立 ID，并入 I20**：I20 已含 JSONL→MCAP 增量转储；热协变量直接进 I20 schema；独立立项无边际信息。释放 ID 与预算。
- **I1 深化而非增 ID**：任务意图自证（L0）与 switch-aware 重接地都是 I1 编排器能力，不新设 ID——避免「意图」拆成三个碎片点。
- I12 维持收窄；其余维持 F 及更早轮全部修剪。

## 6. 下轮迭代入口（留给下一灵感词）

1. **E0-15 回执**：降级梯合规 + 单任务通道配额 + 干扰协议细节——决定 I21 v0 路由表与 I22 降级梯最终形态；若「fallback 切换被判多模型」，降级梯改为同 checkpoint 的步数/分辨率/缓存延长降级。
2. **E0-21a/b 结果**：官方视频域手部检测/意图分类精度；若 F1 <0.7，I21 降级为「手部存在+ROI 距离」纯规则版（保留路由表，砍学习头）。
3. **E0-22 soak 曲线**：GPU 延迟-温度关系与降级梯实测；obs 温度字段有无定论（E0-6a）；宽度残差漂移是否真实出现。
4. **I1 v2 × I21 接口定版**：switch 事件、re-ground 请求、hold/latch 优先级在同一事件总线上的时序语义（谁可打断谁、打断后状态如何恢复）。

## 7. 来源汇总（检索日期均为 2026-12-30）

**官方/接口/数据（直读或 API 核验）**
- 挑战页 https://unibot.unitree.com/challenges.html ；排行榜 https://unibot.unitree.com/leaderboard.html ；Runs 页（完整评测视频承诺）https://unibot.unitree.com/runs.html （均 webfetch 直读）
- **规则手册（本轮首次直读 1.1–2.1，r.jina.ai 代理；直连仍失败）**：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ；任务描述 wiki（Sheet1 无权限）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
- 提交接口仓库 https://github.com/unitreerobotics/unibot_submission （API：2 commits；PR #1 open：https://github.com/unitreerobotics/unibot_submission/pull/1 ）
- found34 仓库 https://github.com/palontologist/unibot-muscle-memory （API：2026-12-22 docs 链接 commit ×3；d017acb2 2026-10-09）
- HF：合集 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （F 轮 API 核验 32 项维持）；LingBot LoRA https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora （API）；live-flights https://huggingface.co/datasets/palontologist/found34-unibot-live-flights + 镜像 https://huggingface.co/datasets/21givenchy/found34-unibot-live-flights （API）
- 第三方数据集页（DDG 快照，摘要级）：https://kineticblocks.com/open-data/unitree-unibot-v1-challenge ；https://superdata-robotai.com/en/datasets/unibot-v1-challenge/
- TabTabTab 复盘全文（2026-12-18 版，r.jina.ai 直读）：https://tabtabtab.ai/blog/unibot-challenge （本轮新提取：52.1/31.6%、Qwen3.5-9B 编排器 93.7%/17%→90%、16 步声明缓存、24 GPU 拓扑、附录 C 增益与反转率细节）
- 第三方 G1 榜 https://robocolosseum.ai/leaderboard?robot=g1&track=fine-tuning （JS 渲染不可读，维持）

**本轮新增文献（arXiv API/abs 页核验）**
- Tripwire https://arxiv.org/abs/2611.27182 ；Thermal-Headroom Routing https://arxiv.org/abs/2610.35231 ；GUIDER 2.0 https://arxiv.org/abs/2611.39597 ；SAID https://arxiv.org/abs/2612.20185 ；AgentHOI https://arxiv.org/abs/2612.07435 ；EgoREACH https://arxiv.org/abs/2612.17667 ；AffectiveVLA https://arxiv.org/abs/2611.07712 ；VLPSA https://arxiv.org/abs/2609.22462 ；（留档：2610.25436、2612.07790、2612.17166、2509.19521、2509.12008）

**复验通过（沿用迭代 A–F）**：WAM vs VLA https://arxiv.org/abs/2611.37173 ；TwinTrial https://arxiv.org/abs/2612.26425 ；遥操作伪影 https://arxiv.org/abs/2611.22388 ；DexTacHIL-RL https://arxiv.org/abs/2612.05756 ；Co-VLA https://arxiv.org/abs/2606.20285 ；LingBot-VLA 2.0 https://arxiv.org/abs/2607.06403 （本轮 HEAD 全部 200）；其余前轮文献见前轮 §7。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 迭代 G（UniBot World Challenge 策略产物）

> 与想法区（迭代 G）配套；来源与检索日期见想法区 §1/§7（2026-12-30 直读或 arXiv API 核验）。
> 结论先行：**本轮单点押注 I21「干扰意图感知与响应路由（IIPR）」——人为干扰是官方钉死的 64/320 集（手册 2.1：每任务 5 类泛化各 2 次），规则公开预告却无任何公开队伍建过专门的干扰者感知；用「异步手部感知（手势识别）→ 4+1 类意图分类（意图识别）→ Tripwire 式自编程断点 → 确定性路由表」把干扰集从「整集归零」变成「重接地/暂停-恢复/锁存续作」，零热路径开销、零新数据采集（官方视频+自采回放+found34 live-flights+合成抠贴），与 I8/I17/I11 组合而非替换。同期新增 I22「热-时序漂移管理」：延迟是分数项 + 17% flip 率的 i.i.d. 假设 + 硬件故障归因盲区三重动机，三天零 GPU。最大情报增量：飞书规则手册首次直读（单模型强制/架构不限/不计分单任务通道/排名规则/10 runs=5 类×2），E0-15 缩表为 8 问。I1 升级 v2（switch-aware 步骤重接地），I15 升级 v2.1（单任务通道承接 triage），I14 并入 I20。**

## 1. 基线事实卡（增量 G；未列出的沿用迭代 B–F）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 手册·单模型（新，官方） | All tasks must be completed using a single model; mixing multiple models for different tasks is not permitted | I11/I21/I22 路由只能在单模型系统内（prompt/chunk/时序）；fallback 切换合规性挂 E0-15 |
| 手册·架构（新，官方） | 架构不限（World Models、VLAs 及其它均可） | E0-9 底座×配方矩阵官方依据 |
| 手册·单任务通道（新，官方） | Single-Task Testing Channel：可单独测试个别任务，成绩不计入排行榜 | triage/标定/干扰探针的零榜单风险入口；配额/同机性待确认 |
| 手册·排名（新，官方） | 实时榜按 32 任务总平均成功率；平局比总平均步骤分；再平局按更早提交日期 | 「更早提交日期」意味着 checkpoint 定版节奏也是策略变量 |
| 手册·10 runs 结构（新，官方） | 每任务 10 次独立执行，5 类泛化**各出现 2 次** | 干扰集 = 每任务 2 集 = 全场 64/320（20%）；I21 分母官方化 |
| 手册·自部署（新，官方） | 平台只远程调 API、不给算力；须在统一约束下稳定在线推理；委员会保留修订/裁定/解释权 | 服务稳定性=分数；规则修订风险入登记 |
| TabTabTab 终榜（新，复述确认） | 平均任务进度 **52.1**、总成功率 **31.6%** | 当前公开最强基线；官方榜未开，榜首未知；用户侧「榜首<30%」同量级 |
| 编排器细节（新） | Qwen3.5-9B+LoRA、每 16 tick（~0.5 s）；步骤选择 93.7%；**完成判定 17%→90%**（早期机器人保持完成姿态 >1 min） | I1 完成判定头=已验证杠杆；I1 v2 switch-aware 直接对症 |
| 16 步声明/缓存技巧（新） | 告知机器人每请求 16 步 → 0.5 s 重询 → FLUX 隔次运行、缓存 chunk 补位 | I5 two-clock 实证同款；I1 事件粒度解锁 |
| 服务拓扑（新） | 8 机器人 ×（2 H20 策略+1 H20 编排器）=24 GPU（阿里云杭州）；单次调用 ~1 s | I22 算力面基线：持续 4 h 24 卡；延迟预算表输入 |
| 附录 C 增量（新） | 策略方向反转 61–69%/步 vs 遥操 <1%；慢带以上功率 0.77–0.85 vs 0.11–0.15；真机增益 80/40 vs 仿真 300/400 | 增益差异=控制行为随硬件变化；I22 真机面佐证 |
| 数据集硬件（新，第三方快照） | 33,276 episodes、**Dex1 夹爪**、LeRobot v3、Apache 2.0、2026-10-15 开源 | I3/I17 量纲按 Dex1 校准；摘要级，待官方页复核 |
| HF/仓库（复验） | LingBot LoRA 0 dl；live-flights 658 dl + 镜像 941 dl；unibot_submission 2 commits、PR #1 open；found34 最后 commit=2026-12-22 docs（assembly 插装 + speech-to-sign 项目） | 无实质变化；勘误：首 commit=2026-07-10 |
| 开环不预测闭环 / 延迟是分数项 / TwinTrial 边界 / 遥操作伪影（沿用 F） | 数字不变 | E0-9 闭环 + 延迟加权；L1 只初筛；I19 口径校正 |

## 2. 创新清单与评分（迭代 G）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I21** | 干扰意图感知与响应路由 IIPR（异步手部感知→意图分类→自编程断点→路由表；条件性 L0 任务意图） | 意图识别+手势识别 | **P0（新，本轮押注）** | 干扰集（64/320）进度 +5~15 pt；防级联失败（空抓→卡死）；编排器误判修复 | 感知 v0 2–3 天 CPU/小卡；标注 2 人日；v1 3–5 天 | 手部检测域差距；误暂停吃墙钟 | 立刻做：E0-21a/b 先行，v0 规则版 W2–W3 上线 |
| I22 | 热-时序漂移管理 TSDM（算力降级梯+真机代理漂移+统计分层） | 热管理 | **P1（新）** | 延迟分数项保值；A/B 可信度；故障归因增维 | 2–3 天零 GPU | obs 无温度→代理口径弱；降级梯合规 | W1 随 E0-20 soak 上线 |
| I1 | 子任务编排+一维进度坐标+**v2 switch-aware 重接地** | VLA+编排 | **P0 主押注（保留）** | 0.19→0.76 杠杆 + 完成判定 17%→90% 教训复用 | 阶段标签 3 天；switch 检测 2–3 天 | 标签噪声/误打断 | W2–W3 与 I21 同一事件总线定版 |
| I20 | 评测流被动遥测 PET | 真机评测 | P0（上轮押注） | 每场评测=免费遥测；归因/重跑/时序定论 | wrapper 1–2 天零 GPU；常开 | E0-15 残余 8 问 | 保留；schema 增热/会话协变量；I14 并入 |
| I15 | Slot 产出率系统 v2.1 | 真机评测 | P1（深化） | triage 走不计分通道→榜单零风险；slot 利用率×3 | 协议 1 周+dry-run | 通道配额未知 | 首 slot 前一周落地 |
| I18 | 72h MVP 垂直切片+分数阶梯 | 最小可行产品 | P0 | 72h 可测基线；契约早定论 | 3 天 | L1 分低价值 | 保留 |
| I3 | 夹爪量纲校准+接触状态机（Dex1 口径） | 标定+接口 | P0 必做 | close-no-effect/宽度失配修复 | 3–5 天零 GPU | Dex1 语义待核 | 立即；宽度残差漂移监测挂 I22 |
| I10 | 快速原型回路 | 快速原型 | P0 | 迭代×3–5 | 1–1.5 周 | 回放-官方秩相关不足 | 立即 |
| I19 | 遥操作数据考古 TAA | 遥操作 | P1 | 滞后先验/恢复段/retake 起点 | 3–5 天 CPU | 滤波口径混淆 | W1 出 v0；人工抽验门禁 |
| I17 | 双臂角色-接触协调层 BRCC | 双臂协调 | P1 | 双臂任务步骤分 +5–10 | 审计 2 天；v0 3–5 天 | 门控误打断 | v0 上；Dex1 量纲进 E0-13 |
| I16 | Frozen Benchmark v2 | 基准测试 | P1 | 结论可信；干扰分层报告 | 套件 2 天+管道 2 天 | 100 eps 成本 | 两阶段执行 |
| I5 | 固定声明+two-clock 缓存 | 接口+结构 | P1 | 等效延迟↓；编排器新鲜视角 | 1 周 | 缓存过期 | 采纳；「16 步声明」实证加持 |
| I11 | 工具路由控制面+2 Hz 慢编排 | 工具调用 | P1 | 架构复利；I21 路由宿主 | 3–5 天 | 编排不同步 | W2–3 |
| I12 | 轨迹层（收窄版） | 运动规划 | P1（减半） | 19 mm 边界跳变改善 | 2–3 天 | 过平滑伤接触 | 只做边界/粗轨迹 |
| I8 | 任务中干预反射 | 人机协作 | P1 | 本体感受通道补全 | 3–5 天 | 误报打断 | 降为 I21 事件总线订户 |
| I9 | 数据质量飞轮 | 数据质量 | P1 | held-out +≥3 pt | 1 周 | 质量代理脱节 | I19 产物并入 |
| I13 | 监督恢复专家 | 恢复训练 | P2 | 干扰恢复（零仿真） | I19 后 3–5 天 BC | 恢复段覆盖不足 | E0-8 RL 门禁保留在后 |
| ~~I14~~ | ~~MCAP 遥测~~ | — | **并入 I20** | — | — | — | 格式选项，无边际信息 |

**组合**：见想法区 §4。

## 3. 新增/修订创新点详述

### 3.1 I21 Interferer-Intent Perception & Routing（干扰意图感知与响应路由，P0，本轮押注）

**动机**：手册 2.1 把人为干扰钉死为每任务 2 集（全场 64/320），且规则公开预告干扰形式；但公开方案中没有任何队伍建过专门的干扰者感知——TabTabTab 靠编排器+人盯 live viewer（发现的是硬件故障，不是干扰应对），I8 类反射是本体感受驱动的被动响应。干扰集的典型死法是链式的：目标被移走→策略抓旧位置→空抓→编排器完成判定误触发或卡死→整集归零。**把 20% 的 episode 从「归零」变成「重接地/暂停-恢复/锁存续作」，是当前未被任何人占据的分数池。**

**与现有做法的差异**：
- vs TabTabTab 编排器：编排器按 0.5 s 节拍看「任务该走哪步」，没有「人正在干什么」通道；I21 是平行的感知流 + 事件驱动打断（Tripwire 式），不等节拍。
- vs I8（反射）：I8 由本体感受异常触发（事后）；I21 由视觉预测触发（事前/事中），两者在 I11 总线汇合，I8 成为订户。
- vs Tripwire（2611.27182）：他们把 tripwire 用于通用人的接近/路径场景（RoboCasa365）；我们把它特化为「评测干扰原语」的分类学+路由表，且以「不违反单模型规则」为约束（路由只调制 prompt/chunk/时序）。
- vs 共享自治文献（GUIDER 2.0/SAID/2610.25436）：那些推「操作者意图」；我们推「干扰者意图」，且意图类别是为评分设计的（保进度分而非保任务指令）。

**设计（四层 + 条件层）**：
1. **L0 任务意图自证（条件性，E0-6a 裁决）**：episode 首帧起 ~1.5 s 内，若 obs 未携带任务 ID/prompt，则用轻量 32 路任务分类器（或 8 聚类→子任务序列检索）初始化 I1 编排器；服务端按机器人 lane + I20 reset 检测维护会话状态。若 obs 已带任务标识则砍掉。
2. **L1 手部感知（手势识别落点）**：现成手部检测/关键点模型在**异步旁路** 2–4 Hz 运行（镜像 obs 帧，零热路径开销）；ROI 裁剪（工作空间先验框）；输出手框/关键点轨迹/遮挡率。微调数据：官方评测视频抽帧 + 自采回放 + found34 live-flights + 合成抠贴增广（EgoREACH 类自我中心手姿数据作预训练资源）。
3. **L2 意图分类（意图识别落点）**：4+1 类——`relocate_target`（手在移动我方当前目标）/`occlude`（遮挡相机或工作区）/`contact_arm`（触碰手臂）/`interact_distractor`（摆弄非目标物）/`none`。v0=轨迹特征规则（手-目标重叠、接近速度、遮挡比、触臂几何）；v1=TCN+GRU 时序头（GUIDER 2.0 同构，3 s 窗）+ 0.5–1 s 线性/KF 手部轨迹外推（给 re-ground 提供搜索先验）。
4. **L3 响应路由（Tripwire 式断点）**：确定性路由表挂 I11 总线——`relocate_target`→编排器重检测目标+重发子任务 prompt（switch-aware）；`occlude`→hold chunk 执行 +（持物时）I17 锁存，遮挡清除 2 帧后恢复；`contact_arm`→小幅避让+重规划；`interact_distractor`→更新干扰物地图，不打断；`none`→继续。**三重门**：置信阈值（不确定只记日志）；墙钟预算检查（剩余 <20 s 且进度高→继续执行不暂停）；关键动作保护（mid-grasp 先 I17 锁存再路由）。
- **单模型合规**：全部路由只调制同一模型的 prompt/chunk 执行选择/时序，不切换模型；I22 的 fallback 切换单独过 E0-15。

**为何是本轮押注**：分母官方化（20%）+ 无人占据 + 三篇 2026 年 11–12 月文献把三个部件分别验证过（断点机制/意图切换检测/意图-执行解耦），剩下的是**集成工程**而非开放研究问题；数据全部来自已有信号源（I20 视频回收/I19 回放/live-flights），增量成本 ≈ 标注 2 人日 + 小模型训练。

### 3.2 I22 Thermal & Session-Drift Management（热-时序漂移管理，P1，新）

**动机（三重）**：① 延迟是分数项（TabTabTab：仿真基准不罚延迟；单次调用 ~1 s 已占 180 s 预算的显著比例），4 h 持续 24 卡推理的 GPU 热节流会推高 p95；② TabTabTab 17% flip 率的功效分析（100 eps→11.5 pt 可信差）假设 episode 可交换，长会话热漂移破坏该假设；③ 硬件故障归因（SyringeWaterTransfer 右夹爪）没有热/会话语境。2610.35231 证明热感知路由在感知负载上是真实杠杆（deadline miss −3.9~7.5 pt）。

**设计（三平面）**：
1. **算力面（我方 24 卡）**：每 lane GPU 1 Hz 采样（温度/SM 时钟/功耗/节流原因位）写入 I20 JSONL（独立线程，<0.1 ms 热路径影响）；离线回归 `p95_latency ~ temp + clock`；**降级梯**（预登记）：primary → 蒸馏/量化 fallback → 延长缓存 chunk 步数（同一模型家族内），触发条件=节流位或 p95 > 预算（900 ms 口径）；配套稳态工程：episode 间保活（无冷启动）、常数 batch-1 负载、云允许时钉时钟/功耗。
2. **真机面（仅凭 obs）**：E0-6a 确认 obs 是否含电机/夹爪温度字段——有则直接入协变量；无则用代理：会话时长、调用计数、命令-观测**宽度残差**随时间漂移的斜率（每次 close/open 后观测宽度 vs 命令宽度的残差序列，回归其线性趋势），超阈值触发 I20 新异常规则 `calib_drift_suspect` → 硬件故障证据包自动携带热/会话语境（SyringeWaterTransfer 式重跑请求的增维）。
3. **统计面**：I15 v2.1 的任务内交错 A/B 本已覆盖会话跨度；新增每集协变量（会话分钟数、调用时 GPU 温度、节流标志）→ 报告未调整 McNemar（主口径，I16 v2）+ 热/会话分层方向一致性（辅助口径，不作功效声明）。

**合规注意**：降级梯若被判「多模型混用」即降级为**同 checkpoint 的行为参数降级**（服务步数/分辨率/缓存延长），语义仍是单模型；写入 E0-15 问题 3。

### 3.3 I1 v2：switch-aware 步骤重接地（深化，不新设 ID）

- **完成判定头**（保留 F 的设计）：一维进度坐标 s∈[0,1] + 接触/夹爪事件监督；TabTabTab 的 17%→90% 教训证明这是编排器最大失分点。
- **新增 switch 检测**：每 0.5 s 编排节拍上，除「当前步骤是否完成」外并列输出「当前步骤是否仍有效」（当前目标物是否仍在手/原位——GUIDER 2.0 的 switch-aware 思想搬到任务侧）：无效→立即重接地（视觉重检测目标→重发修正后的子任务 prompt），不等完成超时。I21 的 `relocate_target` 事件是 switch 检测的外部触发源（视觉快于节拍）。
- **16 步声明粒度**（I5 联动）：沿用「告知 16 步→0.5 s 重询」的服务声明，使 switch/完成判定的最大盲区 ≤0.5 s + chunk 余量。

### 3.4 I15 v2.1 增量（单任务通道进 slot 策略）

- **triage 与探针迁移**：首 slot 的 6 任务 triage、I3 标定、I21 干扰探针（人为制造 4 类干扰各 1 集）、I22 温度字段检查，全部**优先走不计分单任务通道**（配额确认后）；计分 slot 只留给配对 A/B 与正式 checkpoint 验证。
- 其余（首集 triage、配对交错 A/B、校准快照、延迟预算表、重跑模板）沿用 F v2；校准快照增记热状态；重跑模板增「热/会话语境」字段。

## 4. 关键伪代码

### 4.1 I21 异步干扰意图栈（旁路运行，事件上 I11 总线）

```python
class InterfererIntentWorker:
    """Consumes mirrored obs frames at 2-4 Hz (async thread); publishes IntentEvent.
    Hot path untouched: the policy server only sees events via I11 bus."""
    def __init__(self, det, tracker, clf, bus, orchestrator):
        self.det, self.tracker, self.clf, self.bus = det, tracker, clf, bus
        self.orch = orchestrator          # provides current subtask + referent

    def on_frame(self, obs, t):
        dets   = self.det(obs.head_img, obs.wrist_img)      # hand boxes+keypoints
        tracks = self.tracker.update(dets, t)
        target = self.orch.current_referent()               # bbox/pose of task target
        for tr in tracks:
            feats = dict(
                overlap   = iou(tr.box, target.box),
                closing_v = tr.speed_toward(target),
                occl      = occlusion_ratio(tr, obs),
                near_arm  = near_robot_arm(tr, obs.proprio),
                moves_obj = object_moved_with_hand(tr, self.orch.obj_map))
            ev = self.clf.step(tr.id, feats)   # v0 rules; v1 TCN+GRU over 3 s window
            if ev and ev.conf > 0 or ev.kind == "occlude":
                ev.horizon = extrapolate(tr, dt=0.75)          # 0.5-1 s KF/linear prior
                self.bus.publish(ev)                           # -> Router (L3)

class Router:   # part of I11 control plane; deterministic v0; Tripwire-style interrupts
    ACTIONS = {"relocate_target": "re_ground_referent",
               "occlude":         "pause_and_resume",
               "contact_arm":     "yield_and_resume",
               "interact_distractor": "track_and_ignore",
               "none":            "continue"}

    def on_event(self, ev, state):
        if state.wallclock_left < 20 and state.progress_est > 0.7:
            return "continue_keep_moving"          # don't pause near the finish
        if state.mid_grasp and ev.kind in ("occlude", "relocate_target"):
            return "latch_first"                   # I17 grasp latch, then re-route
        if ev.conf < self.tau[ev.kind]:
            self.log_only(ev); return "continue"   # uncertain: record, don't interrupt
        return self.ACTIONS[ev.kind]

    # re_ground_referent: orchestrator re-detects target (KF prior as search seed),
    # re-emits corrected subtask prompt to the SAME single model (compliance: no
    # model switching; only prompt/chunk/timing modulation).
```

### 4.2 I22 热协变量采样器 + 降级梯 + 会话漂移监视 + 分层 A/B

```python
class ThermalGuard:
    def __init__(self, lane, ladder, budget_p95=900):
        self.lane, self.ladder, self.budget = lane, ladder, budget_p95
    def sample_loop(self):                     # 1 Hz, own thread -> I20 JSONL
        while serving:
            m = gpu_metrics(self.lane)         # temp, sm_clock, power, throttle_bits
            log_i20(t=now(), lane=self.lane, temp=m.temp, clock=m.sm_clock,
                    power=m.power, throttle=m.throttle_bits)
            sleep(1.0)
    def check(self, lat_p95):                  # called from serving telemetry, O(1)
        if lat_p95 > self.budget or throttled():
            return self.ladder.next()
            # primary -> distilled/quantized fallback (E0-15 Q3) ->
            # extend cached-chunk horizon (same checkpoint, behavioral degrade)

def session_drift_watch(i20_log):              # robot-side proxy (no temp field case)
    for ep in split_by_reset(i20_log):
        resid = obs_gripper_width(ep) - cmd_gripper_width(ep)   # per open/close cmd
        slope  = linreg_slope(resid, ep.t)
        if abs(slope) > DRIFT_THETA:
            flag_i20("calib_drift_suspect", ep, context=thermal_context(ep))
            # -> I20 L3: hardware-fault evidence pack now carries session/thermal ctx

def ab_thermal_adjusted(pairs):                # pairs: interleaved A/B episodes
    unadjusted = mcnemar(pairs)                # primary (I16 v2 power discipline)
    strata = stratify(pairs, key=lambda p: (bin(p.session_min, 30), bin(p.gpu_temp, 5)))
    agreement = {k: sign(mcnemar(v)) for k, v in strata.items()}
    return report(unadjusted, stratified_direction=agreement,
                  covariate_coverage=coverage(pairs))
    # unadjusted stays primary for power; strata only reported for direction sanity
```

### 4.3 I15 v2.1 首 slot（单任务通道优先）

```python
def first_slot(slot_minutes, scored_channel, unitask_channel):
    if unitask_channel.available():            # unscored: zero leaderboard risk
        probe(unitask_channel, tasks=TRIAGE_TASKS, n_ep=1, tele=TelemetryPolicy)
        probe(unitask_channel, kind="calibration", calib=I3_snapshot)      # I3 + Dex1 dims
        probe(unitask_channel, kind="interference", intents=INTENT_TAXONOMY)  # I21 v0 probes
        probe(unitask_channel, kind="fields", check=["task_id", "motor_temp"])  # E0-6a L0/I22
    else:
        first_episode_triage(scored_channel)   # F v2 fallback
    for task in A_B_TASKS:                     # scored channel: paired-interleaved A/B
        for ck in ("A","B","B","A","A","B","B","A","A","B"):
            run(task, ckpt=ck, tele=TelemetryPolicy)     # + thermal covariates auto-logged
    postflight()                               # calib snapshot + report + video harvest
```

## 5. 实验设计与门禁（增量 G）

### 5.1 新增实验

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| **E0-21a**（W2，CPU+1 小卡） | 干扰片段库构建：官方视频抽帧+自采回放+found34 live-flights+合成抠贴 ≥200 段人工标注；手部存在/关键点检测评测 | `interference_bank.parquet` + 检测指标表 | H19：F1 ≥0.85、误报 ≤10%（不达标→纯规则降级版） |
| **E0-21b**（W2–3） | 4+1 类意图分类：v0 规则 vs v1 TCN+GRU；按干扰原语混淆矩阵 | `intent_clf` + 评测报告 | 分类准确率 ≥75%；`interact_distractor` 误报率 ≤15% |
| **E0-21c**（W3–4） | 回放配对 A/B：冻结 top-2 checkpoint ± I21 路由；干扰/非干扰分层 | 路由收益报告 | 干扰类进度 +≥5 pt 且非干扰类回退 ≤1 pt；事件延迟 p95 ≤500 ms |
| **E0-22**（W1，零 GPU） | 24 h serving 副本 soak：GPU 指标-延迟回归；降级梯演练（人为节流）；I20 协变量覆盖审计；4 h 等效回放宽度残差漂移 | 延迟-温度曲线 + 降级梯日志 + 覆盖率表 | H20：防护开启 p95 漂移 ≤10%、不可归因尖峰=0、覆盖 ≥95%、漂移误报 ≤1 次/会话 |
| **E0-15 缩表**（D1） | 残余 8 问（想法区 §1.6）书面确认；新增问题：降级梯合规、单任务通道配额、干扰协议细节 | 官方答复 + 合规清单 | I21 路由表/I22 降级梯按答复定版 |
| **首 slot 增项**（E0-6a 合并） | 单任务通道探针（契约/标定/字段/干扰）先行；L0 任务意图裁决；温度字段裁决 | 字段清单 + 探针纪要 | obs 任务 ID/温度字段有无定论；L0 与 I22 真机面按裁决取舍 |

### 5.2 门禁

- **H19（I21）**：如上；E0-21a 不达标则 I21 降级为「手部存在 + ROI 距离」规则版（保留路由表，砍学习头）；E0-21c 不达标则路由只保留 `occlude` 与 `relocate_target` 两类高置信事件。
- **H20（I22）**：如上；降级梯合规被否→行为参数降级版。
- H17（I20）/H18（I19）/H15（I17）/H16（I18）/H13'/H14/H11/H12 及 H1–H10 沿用 F/E；H12 pre-flight 增「单任务通道探针」「热协变量字段校验」。

## 6. 资源、许可与时间表（增量 G）

| 项目 | 需求 | 说明 |
|---|---|---|
| 数据 | 官方评测视频（I20 回收管道输入，其他队伍的干扰集亦可作手部检测域数据——公开视频，E0-15 确认后使用）；自采回放；found34 live-flights（原库为准）；EgoREACH 类自我中心手姿（预训练资源）；32 任务 parquet（E0-19 只读） | 干扰片段标注 2 人日/200 段；合成抠贴脚本 1 天 |
| 计算 | I21 感知旁路：2–4 Hz 小模型，1 张小卡或 CPU（8 lane × 1 worker）；I22 零 GPU；I1 v2 标注/训练 1 卡 2–3 天 | 热路径零增量；旁路事件延迟 p95 ≤500 ms |
| 许可 | 服务端会话状态（lane+episode 计数）为我方自产；评测观测仅用于运行时决策（训练用途仍挂 E0-15）；降级梯合规单独确认 | 全部路由不切换模型（单模型规则） |
| 时间 | D1 E0-15 缩表 8 问 + I18 契约；D2 I20 wrapper（schema 含热/会话字段）；D3 L2 + 首 slot 预约（问询单通道）；D4–D5 E0-19 + E0-13；W1 E0-20 dry-run + E0-22 soak + I16 v2 + I17 v0；W2 E0-6a（通道探针先行）+ E0-9 初筛 + E0-21a；W2–3 E0-21b + I21 v0 + I1 v2 + I11；W4 E0-21c + I8/I13（I19 产物）+ I21 v1（若过门禁） | 每步门禁见 §5 |

## 7. 风险登记（增量 G）

| 风险 | 影响 | 应对 |
|---|---|---|
| 干扰协议与 4 原语假设不符（干扰者不露手/只推机器人） | I21 感知层失效 | 路由表按原语设计但允许 E0-15 答复后重排；I8 本体反射保底；官方视频先期核查干扰实况 |
| 手部检测域差距（G1 相机/光照） | F1 不达标 | 官方视频+自采+合成增广微调；v0 规则兜底；EgoREACH 预训练 |
| 误暂停浪费墙钟（180 s 上限） | 得不偿失 | 置信门+预算检查+关键动作保护；只对 `occlude`/`relocate_target` 高置信事件中断 |
| fallback 切换被判「多模型混用」 | I22 降级梯失效 | E0-15 问题 3 书面确认；备选=同 checkpoint 行为参数降级（步数/分辨率/缓存延长） |
| obs 无温度字段 | I22 真机面弱化 | 宽度残差漂移/会话时长/调用数代理（已设计）；相关性口径不升因果 |
| 热协变量与延迟的混杂解释 | 统计面误用 | 分层只报方向一致性，不作功效声明；未调整 McNemar 保持主口径 |
| 手部检测训练用了他人评测视频 | 合规争议 | 公开视频用于通用手部检测属标准做法，但先过 E0-15；默认先只用自采+合成 |
| 手册修订（委员会保留修订权） | 规则基线漂移 | 规则变更监控进每轮例行核查；本轮已读内容标注检索日期 |
| 镜像库（21givenchy）数据完整性 | 数据污染 | 一律以 palontologist 原库为引用与下载源 |
| I21 事件与 I1 节拍/17 门控时序冲突 | 打断风暴 | 下轮接口定版（想法区 §6.4）：优先级 hold > switch > continue；打断后状态恢复语义 |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：I21「干扰意图感知与响应路由（IIPR）」——人为干扰是手册钉死的 20% episode（每任务 5 类泛化各 2 次）且规则公开预告，却没有任何公开队伍建过专门的干扰者感知；用异步手部感知（手势识别）+ 4+1 类意图分类（意图识别）+ Tripwire 式自编程断点把「干扰=整集归零」改写为「重接地/暂停-恢复/锁存续作」，三个部件（断点 2611.27182 / 意图切换 2611.39597 / 意图-执行解耦 2612.20185）均已被 2026 年 11–12 月文献分别验证，剩下的是集成工程；I22 热-时序漂移管理（延迟是分数项 + i.i.d. 假设 + 故障归因三重动机）是同期零 GPU 的保险单。**
<!-- ARTIFACT:END -->
