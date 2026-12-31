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
# 产物区 · 迭代 H（UniBot World Challenge 策略产物）

> 与想法区（迭代 H）配套；来源与检索日期见想法区 §1/§7（2026-12-31 直读/atom/API 核验；TabTabTab 数字沿用 2026-12-30 直读版）。
> 结论先行：**本轮单点押注 I23「编译式视觉伺服层（CVS）」——found34 已用 T06 特化伺服实证「闭环把精放置从 0 分修到 60–100」且把「task-agnostic 伺服泛化」自列为最高杠杆，TabTabTab 的完成判定修复（17%→90%）是同一缺口的大模型版补丁；官方接口给 ee 位姿动作空间（伺服输出天然落点）、`observation.language` 官方携带任务指令、§6 明文延迟稳定性进可信度评估；VSAP（2612.36946）提供「慢 agent 编译、快控制器闭环」的架构模板——我方把它适配为「桌面单应自标定 + 开放词汇检测 + 三伺服核库 + 短 chunk 高频环」，协议约束下环周期 0.2–0.5 s（VSAP 毫秒环退化版），用回放实验 E0-23a 定增益与 chunk 长度。深度相机不立项（接口层无深度，2D+单应优先）；共享控制拆入 I21 v2（信念化）/I19 v2（段分类）/I11（控制权契约）。I22 因 §6 升格为官方可信度指标管理；I3 获 found34 审计的第三方实证（6 任务宽度标度失配）。**

## 1. 基线事实卡（增量 H；未列出的沿用迭代 B–G）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 接口·观测目录（新，官方 template 经第三方镜像） | 4×RGB `cam_{left,right}_{high,wrist}` 480×640 uint8；`left/right_arm [7]`；`left/right_ee_pose_gripper_base [6]`（xyz+rpy, base 系）；`left/right_gripper [1]`；`lower_body [15]`；`observation.language`（str, episode 内不变） | **无深度/点云键**——深度相机路线在接口层不存在；ee_pose 为伺服反馈现成量 |
| 接口·动作目录（新） | `left/right_gripper [1]`、`pivot [7]`（shared）；joint 模式 `left/right_arm [7]`；ee 模式 `left/right_ee_pose_gripper_base [6]`；**joint/ee 互斥**；`action_chunk_size ≥1` 自定义 | 伺服修正可直接写 ee 位姿偏移；chunk 长度=我方反馈频率杠杆 |
| 接口·obs 声明（新） | `obs_delta_indices` 同时决定发送键集与帧堆叠（≤0 严格递增，不足补首帧）；`image_resize` 评测端执行 | 只声明需要的键→带宽/延迟优化；探针问题 8（目录外键规则） |
| 接口·部署（新） | N 台测试机器人（N 另行通知），**8765 起 N 连续端口**；共享单模型须自建并发分发+**端口间状态隔离**；token 双重校验（handshake + 每步） | N 端口并发=I20 per-port 日志隔离；状态串扰=隐性失败模式 |
| 接口·§6 可信度（新，重磅） | 每步 `get_action` **延迟与内容全部被记录**；**延迟波动性与动作统计规律性**可能影响可信度评估并**随成绩展示** | I22 升格：延迟稳定性是官方显式指标，非仅分数项 |
| found34·四层栈（新，2026-12-22） | Brain Router（32/32 bundles）→ vision phase engrams（3 相位/任务，128px/96px patch encoder）→ 双臂 contact/width supervisor（blind-escalation + verified-carry）→ T06 闭环 HSV servo（velocity-coasting / workspace-calibrated slots / release-regrasp-drift gating / explicit subgoals）；joint、chunk 8、CPU-resident（legacy 800,513 参数） | 「小模型高频闭环」路线的公开参照；vision engrams 证明「相位级视觉」在极小模型上可行 |
| found34·T06 实测（新） | 盲版：相位全靠盲计时、绿色搬错位置；伺服修复后 7 集：**100/100 ×2、60/100 ×4、30/100 ×1**（视觉门控评分 explicit_only）；4 bug：close_cmd_max=0.5 vs 命令 1.15–4.75、无 grounding、gap_on 忽略+2.0 stall、monitor 误报 | 闭环伺服对精放置的实证收益；量纲灾难实证（I3）；单任务 debug slot 实证可用 |
| found34·32 任务审计（新） | 10 任务 supervisor 完全失效（无 close）；3 任务 0 verified holds；**6 任务宽度标度失配**（ConveyorSorting/DisconnectEthernet/HangCup/PickOutBatteries/PlugInEthernet/SyringeWaterTransfer）；**9 任务百分位伪标签**（55.2–99.9%）；13 任务盲 phase-1/2；修复参数 close_cmd_max=2-means、verified_frames=6、gap_on=0.15、max_stall_width=4.8 | 第三方对官方数据的失败模式普查；I19 v2 伪标签检测器的现成验证集；I3 量纲风险实证 |
| found34·路线图（新） | ① contact-event 重分割重训 ② 盲任务补视觉 ③ **task-agnostic 闭环伺服泛化（自列最高杠杆）** ④ 本地闭环回放评测器 ⑤ HubEgo-100K 多样性预训练 | ③④ 与 I23/I16 撞车——先发者路线图=我方机会窗口但窗口有限 |
| HubEgo-100K（新） | 10,124 h 1080p 自我中心 + 100 Hz IMU、15,548 环境、12,227 贡献者、v1.0、LeRobot/MCAP、CC BY 4.0（2026-11-16） | 「泛化随环境/物体多样性扩展」；E0-9 预训练/增广候选（found34 亦列为候选） |
| 排行榜/Runs/仓库 | 均无实质变化（leaderboard/runs Coming Soon；unibot_submission 2 commits 不变） | atom feed 为本轮可行复验通道；GitHub API 限流 |
| TabTabTab 基线（沿用 2026-12-30） | 52.1 进度 / 31.6%；93.7% 步骤选择 / 完成判定 17%→90%；16 步声明缓存；24 GPU | 本轮直连失败，口径沿用并标注 |

## 2. 创新清单与评分（迭代 H）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I23** | 编译式视觉伺服层 CVS（编译器→2.5D 单应伺服核库→短 chunk 高频环） | 视觉伺服+深度相机 | **P0（新，本轮押注）** | 放置/精对准类任务 +10~20 pt（found34 T06 类比外推：盲→伺服 0→60+）；13 盲任务 + 9 伪标签任务的修复杠杆 | 单应标定+核库 v0 3–5 天 CPU；回放实验 2 天 | 0.2–0.5s 环震荡；跨任务特征泛化；与 I12 重叠 | 立刻做：E0-23a 回放先行（D4 起），E0-23b slot W2 |
| I21 | 干扰意图感知与响应路由 IIPR **v2**（+信念化） | 意图识别+共享控制 | **P0（上轮押注）** | 干扰集 64/320 进度 +5~15 pt；信念化降路由抖动 ≥50% | v2 增量 2 天 | 手部检测域差距；误暂停吃墙钟 | v0 规则版 W2–3；信念化 W2–3 |
| I1 | 子任务编排+一维进度坐标+v2 switch-aware 重接地 | VLA+编排 | **P0 主押注（保留）** | 0.19→0.76 + 17%→90% 教训复用；language 官方字段直连 | 保留 G 预算 | 标签噪声/误打断 | W2–3 与 I21/I23 同总线定版 |
| I22 | 热-时序漂移管理 TSDM（**官方可信度指标管理版**） | 热管理+接口 | **P0（升）** | §6 可信度展示面保值；延迟 p95 稳定+动作统计合规 | 2–3 天零 GPU | obs 无温度→代理口径弱；降级梯合规（E0-15 Q3） | W1 随 E0-20 soak 上线 |
| I20 | 评测流被动遥测 PET（per-port 隔离版） | 真机评测+接口 | P0（保留） | 每场评测=免费遥测；N 端口并发证据链 | wrapper 1–2 天零 GPU | E0-15 残余 7 问 | 保留 |
| I3 | 夹爪量纲校准+接触状态机（Dex1 口径） | 标定+接口 | **P0 必做（实证）** | found34 审计实证 6 任务宽度失配——不做=已知失分 | 3–5 天零 GPU | Dex1 语义待核 | 立即；2-means close_cmd_max 方法照搬验证 |
| I19 | 遥操作数据考古 TAA **v2**（+伪标签检测+共享控制段分类） | 遥操作+数据 | P1（v2） | found34 9 任务 55–99.9% 伪标签的独立验证与修复输入 | 3–5 天 CPU | 检测器口径混淆 | W1 出 v0；E0-19b 对表 found34 |
| I15 | Slot 产出率系统 v2.1 | 真机评测 | P1 | debug slot 实证（found34 T06）→triage/探针零榜单风险 | 协议 1 周 | 配额未知（E0-15 Q4） | 首 slot 前落地 |
| I18 | 72h MVP 垂直切片+分数阶梯 | 最小可行产品 | P0 | 72h 可测基线；run_client+N 端口演练 | 3 天 | L1 分低价值 | 保留 |
| I10 | 快速原型回路 | 快速原型 | P0 | 迭代×3–5 | 1–1.5 周 | 回放-官方秩相关不足 | 立即 |
| I17 | 双臂角色-接触协调层 BRCC | 双臂协调 | P1 | 双臂步骤分 +5–10；found34 supervisor 作公开参照 | 审计 2 天；v0 3–5 天 | 门控误打断 | v0 上；verified-carry budget 借鉴 |
| I16 | Frozen Benchmark v2（**本地闭环回放评测器**） | 基准测试 | P1（上调） | found34 路线图④重合——两队共识；slot 省耗 | 套件 2 天+回放器 2 天 | 回放保真度 | W1 执行 |
| I5 | 固定声明+two-clock 缓存（**短 chunk 载体**） | 接口+结构 | P1 | chunk 2–4 步声明→伺服环高频；two-clock 保新鲜视角 | 1 周 | 延迟占比升高（§6 抖动） | 采纳；与 I22 延迟预算联动 |
| I11 | Tool-Routed Control Plane + **控制权契约** | 工具调用+共享控制 | P1 | 四层自治书面化；打断风暴的正式答案 | 3–5 天 | 编排不同步 | W2–3 |
| I12 | 轨迹层（收窄版） | 运动规划 | P1（待裁决） | 与 I23伺服核重叠——E0-23c 后定去留 | 2–3 天 | 过平滑伤接触 | 暂缓扩量 |
| I8 | 任务中干预反射 | 人机协作 | P1 | 本体感受通道补全 | 3–5 天 | 误报打断 | I21 总线订户维持 |
| I9 | 数据质量飞轮（+HubEgo-100K 候选） | 数据质量 | P1 | held-out +≥3 pt；多样性增广 | 1 周 | 质量代理脱节 | I19 v2 产物并入；HubEgo 进 E0-9 |
| ~~I14~~ | —（并入 I20） | — | 维持删除 | — | — | — | — |

**组合**：见想法区 §4。

## 3. 新增/修订创新点详述

### 3.1 I23 Compiled Visual Servoing（编译式视觉伺服层，P0，本轮押注）

**动机（三源交汇）**：
1. **实证源**：found34 T06——盲开环版相位推进全靠计时（绿色被搬到最左、黄色不动），HSV 伺服版修复后 100/100 ×2、60/100 ×4；found34 把「task-agnostic 泛化」自列最高杠杆=方向已验证、通用版缺口公开无人占据。
2. **瓶颈源**：VLA 大模型开环 chunk 在精放置阶段天花板（VSAP 直指 + TabTabTab 完成判定 17% 教训 + found34 审计 13 任务盲 phase-1/2、10 任务 supervisor 失效）。
3. **接口源**：官方 ee 动作空间（伺服修正=ee 位姿偏移，无需 IK）、`ee_pose` base 系反馈、`action_chunk_size` 自定义（环频率杠杆）、`observation.language`（编译层的子任务上下文）。

**与现有做法的差异**：
- vs found34 T06 servo：他们 HSV 颜色特化+手写槽位标定、单任务验证；我方做**任务无关编译器**——慢脑按子任务模板选伺服核并产出特征/参考/映射，HSV 只是 placement 核的一个特征通道特例。
- vs TabTabTab 重询：他们每次重询=重推理整个策略（0.5s、24 卡）；伺服核是子任务内**低维误差修正**（CPU 级、毫秒推理），把大模型调用省给相位切换时刻。
- vs VSAP（2612.36946）：VSAP 的 agent 建数字孪生、控制器毫秒环；我方放弃数字孪生（评测环境一次性桌面标定代替），且**环周期受协议约束退化为 0.2–0.5s**（chunk 2–4 步 × ~0.1s + 调用延迟）——这是协议现实，必须用回放实验量化其对收敛/震荡的影响，VSAP 未覆盖该 regime。
- vs 经典 IBVS/PBVS 文献：不追求位姿估计精度，用**工作区单应 + 槽位先验**的 2.5D 便宜路线（found34 workspace-calibrated slots 的通用化），深度估计仅作 E0-23a 失败后的 fallback。

**设计（编译器 + 核库 + 环路）**：
1. **编译层（慢脑，随子任务切换触发）**：输入=当前子任务（I1 编排器）+ 当前场景观测；输出=伺服程序 `{feature_extractor, reference, error_map, kernel, gains, guard}`。特征提取器从库选：开放词汇检测框（GroundingDINO 类）/ HSV 色块（T06 类）/ 关键点模板；reference=目标像素位姿或像素区域；error_map=像素误差→base 系 ee 修正（桌面单应 H_w2b：一次性 AprilTag 标定物放入工作区→标定 H→评测日物理移除；found34 同款思路通用化）；kernel∈{approach, placement, refinement}。
2. **伺服核库**：
   - `approach`：视觉引导接近——目标 bbox 中心误差→ee xy 速度修正，z 由预抓取高度带控制；适用=抓取前接近段。
   - `placement`：放置精修——持有物/目标槽 bbox 对齐误差→ee xy 低增益修正 + z 高度带 + release 门控（found34 release/regrasp/drift gating 同族）；适用=放置类与精对准段。
   - `refinement`：释放/重抓/漂移门控——宽度/接触事件 + 视觉确认（explicit_only 评分诚实性同 found34）。
3. **环路（协议感知）**：`action_chunk_size=2–4`（声明短 chunk）+ 评测端自动重询→环周期 ≈ chunk×0.1s + 调用 0.2–0.3s；**低增益 + 误差死区 + 速度滑行**（occlusion velocity-coasting 同款：特征丢失时按末速滑行 ≤2 帧）抗延迟震荡；gains 由 E0-23a 环周期扫描表给定。
4. **总线集成**：伺服程序注册到 I11；I21 `relocate_target` 事件→编译层重产 reference（伺服是路由的动作执行器）；I17 mid-grasp 锁存优先于伺服修正。

**合规**：伺服层是我方单模型系统内部组件，输出为同系统的 action 修正，不切换模型；编译层由 VLA/编排器（同一策略栈）触发。

### 3.2 I21 v2：信念化意图层（PATH evidence-adaptive transition）

- L2 输出从 `argmax` 硬分类改为**信念向量** `p(intent | 手部证据窗口)`：`[relocate_target, occlude, contact_arm, interact_distractor, none]`；每节拍用证据（检测置信、重叠度、接近速度、遮挡比）软更新（指数族信念更新，PATH 同构），`transition_gates` 按证据强度调节步长（evidence-adaptive）。
- 路由双阈值：`p > 0.7` 高置信→动作（路由表）；`0.4 < p ≤ 0.7` →只观察+日志（低置信不打断）；`p ≤ 0.4` →纯记录。
- **消融口径（E0-21d）**：抖动=单位时间意图 argmax 切换次数；信念化目标降 ≥50%，且 4+1 类准确率不降（≥75% 维持）。

### 3.3 I19 v2：百分位伪标签检测器 + 共享控制段分类

- **伪标签检测器**：对官方 32 任务数据逐任务检查阶段边界时间戳分布——若边界集中在整百分位点附近（±0.5%），判为 percentile-split 伪标签；在 found34 审计的 9 任务上**独立复现 ≥7/9** 为通过（E0-19b，检测器开发期不看其清单任务名，事后对表）。
- **共享控制段分类（PATH 反演）**：演示段内「操作者主导段」（辅助收益小、速度连续）/「修正微调段」（速度震荡+小幅位姿修正）/「retake 段」（长时间静止+突变重定位）；输出=段级标签 + 修正段密度指标，作为 I9 数据质量权重与 I13 恢复段筛选输入。
- found34 修复参数（2-means close_cmd_max、verified_frames=6、gap_on=0.15、max_stall_width=4.8）作为 I3 状态机初始值候选，在自采回放上重验证后采用。

### 3.4 I22 升格：官方可信度指标管理

- §6 新事实把「延迟稳定性/动作统计规律性」变为官方可信度面 → 新增两个常开监控：**per-step 延迟 EMA + 抖动告警**（p95 漂移 >10% 触发 I20 异常 + 降级梯）、**动作统计异常自检**（NaN/超限/卡死常值 chunk 计数——run_client 校验同款规则服务端常开）。
- N 端口并发：per-port 队列隔离 + 单后端并发上限（防互锁推高延迟抖动）；I20 日志按 port 分片。
- 降级梯合规仍挂 E0-15 Q3；延迟预算表增「§6 展示面」行（评分分母之外的隐性收益）。

## 4. 关键伪代码

### 4.1 I23 编译式伺服层（编译器 + 核库 + 协议感知环路）

```python
class ServoCompiler:
    \"\"\"Slow-brain component: invoked on subtask switch (I1) or I21 relocate events.
    Compiles the current subtask into a servo program; VSAP-style but with
    workspace homography instead of a digital twin.\"\"\"
    def compile(self, subtask, obs, lang) -> ServoProgram:
        feature = self.pick_feature(subtask, obs)      # owl-det box | HSV blob | kpt template
        ref     = self.reference(feature, subtask)     # target pixel pose / region / slot prior
        H       = self.homography_cache.get_or_calibrate(obs)   # one-shot AprilTag desk calib
        kernel, gains, guard = KERNEL_LIB.match(subtask, lang)  # approach|placement|refinement
        return ServoProgram(feature, ref, H, kernel, gains, guard,
                            chunk=2, deadzone_px=6, coast_frames=2)

class ServoLoop:
    \"\"\"Protocol-aware loop: runs inside get_action; each call emits a short chunk.
    Loop period = chunk * dt_exec + call_latency  (target 0.2-0.5 s, swept in E0-23a).\"\"\"
    def __init__(self, prog, ee_pose_obs, i21_bus, i17_gate):
        self.prog, self.ee = prog, ee_pose_obs
        self.vel = np.zeros(3); self.i21, self.i17 = i21_bus, i17_gate

    def act(self, obs) -> np.ndarray:                 # returns ee-pose delta (base frame)
        feat = self.prog.feature(obs)                 # low-cost extractor (CPU)
        if feat is None:                              # occlusion -> velocity coasting (<=2 frames)
            self.coast += 1
            if self.coast > self.prog.guard.coast_frames: return HOLD
            return self.vel * GAIN_COAST
        self.coast = 0
        e_px  = self.prog.reference.center - feat.center          # pixel error
        if np.linalg.norm(e_px) < self.prog.deadzone_px: return HOLD
        e_xy  = self.prog.H @ homog(e_px)             # pixel error -> base-frame xy
        u     = clip(self.prog.gains.kp * e_xy + self.vel * KD, V_MAX)   # low-gain + damping
        if self.i17.mid_grasp: return self.i17.latch(u)   # grasp latch overrides servo
        self.vel = u
        return u                                      # written into action.*_ee_pose_gripper_base

    # placement kernel adds z-band + release gate:
    #   z_cmd = clamp(band(ref.z_from_calib)), release when width_event and visual_confirm
```

### 4.2 I21 v2 信念化 L2 + 双阈值路由

```python
class BeliefIntentLayer:                            # PATH-style evidence-adaptive update
    STATES = (\"relocate_target\",\"occlude\",\"contact_arm\",\"interact_distractor\",\"none\")
    def __init__(self, prior=None): self.p = prior or uniform(self.STATES)

    def update(self, ev):                            # ev: per-track evidence dict
        like = likelihood(ev)                        # soft evidence -> categorical likelihood
        step = ADAPTIVE_STEP(ev.strength)            # evidence-adaptive transition size
        self.p = normalize((1-step)*self.p + step*like)
        return self.p

class Router:                                       # double-threshold; I23 as action executor
    def on_belief(self, p, state):
        kind, conf = argmax(p)
        if conf > 0.7:
            if state.mid_grasp and kind in (\"occlude\",\"relocate_target\"): return LATCH_FIRST
            if state.wallclock_left < 20 and state.progress_est > 0.7: return CONTINUE
            return ACTION[kind]      # relocate->recompile servo ref via I23.compiler
        if conf > 0.4: return OBSERVE_LOG                       # belief-aware: no hard switch
        return LOG_ONLY
```

### 4.3 I19 v2 伪标签检测器 + 段分类

```python
def percentile_pseudo_label_detector(ep):
    \"\"\"Phase-boundary timestamps clustered near integer percentiles => pseudo-label.\"\"\"
    bounds = phase_boundaries(ep)                    # from engram/supervisor replay
    pct    = bounds / ep.length * 100
    hits   = sum(min_dist(pct_b, INTEGERS) < 0.5 for pct_b in pct)
    return {\"task\": ep.task, \"boundary_pct\": list(pct),
            \"pseudo_label_score\": hits / max(len(pct), 1)}   # E0-19b: >=7/9 vs found34 list

def shared_control_segments(ep):
    \"\"\"PATH-inverted segmentation: operator-led vs corrective vs retake.\"\"\"
    v = speed(ep.ee); a = np.gradient(v)
    corrective = (np.abs(a) < A_TH) & (np.abs(v) < V_TH) & gripper_active(ep)
    retake     = stationary(ep, T_QUIET) & relocate_jump(ep)
    return label_segments(ep, corrective, retake)    # -> I9 quality weights, I13 recovery pool
```

### 4.4 I22 per-port 可信度守卫

```python
class CredibilityGuard:                              # §6: latency stability + action stats
    def __init__(self, port): self.port, self.ema, self.anom = port, EMA(0.9), StatChecks()
    def on_response(self, t_invoke, t_return, action):
        lat = t_return - t_invoke
        self.ema.push(lat)
        if lat > P95_BUDGET or self.ema.jitter() > JITTER_TH:
            flag_i20(\"latency_instability\", port=self.port, lat=lat, ema=self.ema.value())
            return thermal_ladder.next()             # degrade (E0-15 Q3 pending)
        if bad := self.anom.check(action):           # NaN / out-of-range / frozen chunk
            flag_i20(\"action_anomaly\", kind=bad, port=self.port)
            return SANITIZE_OR_HOLD
```

## 5. 实验设计与门禁（增量 H）

### 5.1 新增实验

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| **E0-23a**（D4–D5，CPU） | 桌面单应自标定（AprilTag 一次性）+ placement/approach 核在 live-flights 31 集 + 自采回放上的收敛实验；环周期 0.2/0.3/0.5 s 三档扫描；遮挡滑行与死区消融；单目深度分支可行性备忘（仅当 2D z 轴不收敛） | `servo_bank` + 收敛/震荡报告 + 环周期-增益表 | H21：等效工作区误差 ≤15 mm、超调 ≤2 次、三档无发散；z 轴裁决（深度分支启用与否） |
| **E0-23b**（W2，单任务 slot） | T06 复现（对照 found34 公开 60–100）+ ≥2 个放置类任务扩展（language 模板 + 槽位先验） | T06 slot 报告 + slot 配额纪要 | H21：T06 与扩展任务稳定 ≥80/100；slot 配额/同机性记录（E0-15 Q4 输入） |
| **E0-23c**（W4，CPU） | 32 任务伺服核适用性审计：官方数据 + live-flights 扫描每任务的 approach/placement/refinement 适配度（特征可得性、参考稳定性、误差可观测性） | 任务-伺服核分配表 + I12 去留建议 | H21：≥20/32 任务至少一核适用；I12 收缩/维持裁决 |
| **E0-21d**（W2–3，CPU） | 信念化 L2 vs 硬分类消融：live-flights 干扰段 + 自采回放；抖动与准确率双指标 | 消融报告 | H22：抖动降 ≥50% 且 4+1 类准确率 ≥75% 维持 |
| **E0-19b**（W1，CPU） | 百分位伪标签检测器全 32 任务扫描 + 共享控制段分类（操作者主导/修正/retake）+ 人工抽验 50 段 | 伪标签清单（对表 found34 9 任务）+ 段分类质量报告 | H22：复现 ≥7/9；段分类人工一致率 ≥80% |
| **首 slot 增项**（并入 E0-6a） | 探针：language 指令鲁棒性（改写/含糊指令下的子任务分解）、目录外键行为（深度/温度键声明）、image_resize 极值、N 端口并发演练 | 探针纪要 + 字段清单 | E0-15 Q8 回执输入；I21 L0 后备触发条件定版 |

### 5.2 门禁

- **H21（I23）**：E0-23a 不达标→伺服核收缩为「placement 单核 + T06 类任务」；E0-23b 复现困难→按 found34 公开 bug 清单（量纲/槽位标定）排障后重试一次，仍不达→I23 降级为 I1 v2 的重检测组件（保留单应标定资产）。
- **H22（I21 v2/I19 v2）**：E0-21d 准确率下降→信念化回退硬分类（保留双阈值路由）；E0-19b 复现 <5/9→检测器口径回查，不并入 I9。
- H19（I21 感知）/H20（I22 soak）/H17/H18/H15/H16/H13'/H11/H12 及 H1–H10 沿用 G/F/E；H12 pre-flight 增「run_client 全链路 + N 端口并发 + §6 延迟自检 + run_client 校验规则服务端常开」。

## 6. 资源、许可与时间表（增量 H）

| 项目 | 需求 | 说明 |
|---|---|---|
| 数据 | 官方 32 任务 parquet（E0-19b/E0-23c 只读）；live-flights 31 集（原库 palontologist）；自采回放；HubEgo-100K（候选，E0-9 决策点；CC BY 4.0）；AprilTag 标定物（自备） | E0-23a 标注 1 人日（收敛判定）；E0-19b 抽验 1 人日 |
| 计算 | I23 伺服核/标定/回放：CPU（伺服特征提取 CPU 级）；I21 感知旁路 1 小卡；I22 零 GPU；I1 v2 训练 1 卡 2–3 天（沿用 G） | 伺服环热路径仅图像特征提取（轻量检测/色块），<5 ms/次 |
| 许可 | 伺服层=单模型系统内部组件（合规自证写入口径）；评测观测仅运行时使用（训练用途仍挂 E0-15 Q2）；found34 代码参照=MIT（模型/代码许可核对进 D1） | N 端口状态隔离方案入 I20 部署文档 |
| 时间 | D1 E0-15（8 问）+ 许可核对 + I18 契约；D2 I20 wrapper（per-port 分片）+ CredibilityGuard；D3 run_client/N 端口演练 + 单应标定脚本；D4–D5 E0-23a + E0-19b；W1 E0-20 dry-run + E0-22 soak + I16 v2 回放器 + I17 v0；W2 E0-6a 探针 + E0-23b T06 slot + E0-21a；W2–3 I23 placement 核 + I21 v2 + I1 v2 + I11 契约；W4 E0-23c + E0-21c/d + I8/I13 → I9 后台 | 门禁见 §5 |

## 7. 风险登记（增量 H）

| 风险 | 影响 | 应对 |
|---|---|---|
| 0.2–0.5s 环周期伺服震荡（VSAP 毫秒环退化） | 修正变抖动、动作统计恶化（§6 可信度反噬） | E0-23a 三档扫描先行；低增益+死区+速度滑行；抖动进 CredibilityGuard 告警 |
| 伺服特征跨任务泛化失败（HSV/检测框在未见物品上漂移） | I23 覆盖不足 | 编译层按任务选特征器（库化）；E0-23c 覆盖审计；未见物品场景回退 I1 重检测 |
| found34 先发推进 task-agnostic 伺服 | 差异化窗口收窄 | 我方差异=编译层+总线集成+干扰联动（found34 无干扰感知）；盯其 PROGRESS 更新节奏 |
| 桌面单应标定在评测现场不可操作（标定物受限/桌面反光） | 2.5D 主线受阻 | 标定在自采/回放期完成并持久化；评测日免标定模式（用已知槽位先验）；E0-23a 记录标定物敏感性 |
| N 端口并发状态串扰/延迟互锁 | §6 可信度受损+成绩失真 | 端口进程隔离+队列上限；I20 per-port 分片；并发演练进 pre-flight |
| 信念化引入路由延迟（软更新滞后） | 干扰响应变慢 | 双阈值（>0.7 才动作）；evidence-adaptive 步长上界；E0-21d 事件延迟口径保留 p95 ≤500 ms |
| 伪标签检测器口径与 found34 不一致 | 对表失败误判 | 盲扫后对表；差异逐任务归因（阈值/相位定义）；不并入 I9 直至复现 ≥7/9 |
| language 指令含糊/改写导致编译错误 | 伺服程序错配 | 编译层输出带自检（特征存在性+参考可达性）；失败→回退 I1 编排器纯重询模式 |
| 降级梯合规（E0-15 Q3 未决） | I22 降级路径违规风险 | 备选=同 checkpoint 行为参数降级；书面确认前不部署 fallback 切换 |
| 规则修订（委员会保留修订权） | 基线漂移 | 每轮例行核查；本轮全部事实标注检索日期 |
| TabTabTab 口径老化（2026-12-30 直读） | 基线数字漂移 | runs.html/leaderboard 上线后以官方评测视频/数字重校；G 轮数字均带日期标注 |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：I23「编译式视觉伺服层（CVS）」——found34 用 T06 特化伺服实证了闭环把精放置从 0 分修到 60–100 并把任务无关泛化自列为最高杠杆，TabTabTab 的完成判定修复是同一缺口的大模型版补丁，而官方 ee 位姿动作空间、`observation.language` 任务指令与可自定的 chunk 长度恰好是伺服层需要的三块基础设施；VSAP（2612.36946）给了「慢脑编译、快环执行」的架构模板，我方以「桌面单应自标定 + 特征库 + 三伺服核 + 0.2–0.5s 协议感知环」落成 CPU 级通用层——先做 E0-23a 回放定增益与 chunk 长度，W2 上 T06 slot 对照 found34 公开基线；同期 I22 因接口 §6（延迟稳定性进官方可信度评估）升格、I3 获 found34 审计的第三方实证、I21 v2 信念化与 I19 v2 伪标签检测器同步推进。**
<!-- ARTIFACT:END -->
