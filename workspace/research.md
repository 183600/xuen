# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 迭代 H（UniBot-V1 参赛策略研究；灵感词：边缘计算 / 机器人操作系统）

> 检索日期：2026-12-31。迭代 A–G 的「证据 → 假设 → 创新清单 → 押注」格式与 I1/I3/I5/I8/I9/I10/I11/I12/I13/I15/I16/I17/I18/I19/I20/I21/I22 全部**保留并深化**；本轮按新灵感词新增 **I23「边缘-云动作流水线（ECAP）」（P0，本轮押注）**与 **I24「ROS 2 契约运行时（R2CR）」（P1）**；**I5 升级 v2**（网络/运动学感知 chunk horizon）；**I11 升级为 I23/I24 的宿主**；**I15 升级 v2.2**（网络与运行时故障分层）；**I20 schema 增 edge/clock/QoS 字段**；**I22 挂入 I24 的 health/lifecycle 节点**。I14 维持并入 I20；前序删除项（I2、I4、I6→E0-9、20 eps 门禁、I12 微抖动重投入、sim-mix 主提升、ROS 2 热路径直连等）维持删除。**本轮最大情报增量在文献面：2026 年 2–10 月的边缘-云协同 VLA 系统论文（RoboECC / ActECC / AsyncVLA / VLA-HWBench / LiteVLA-Edge / ROS2SmolVLA）第一次把「切分点、chunk 时序、网络抖动、端侧算力」做成可复用的系统结论；同时 ROS 2 运行时的 2026 年实证研究揭示 QoS 契约失配会静默丢消息、非 FIFO 回调与未受控线程会破坏因果链——两者共同把 G 轮遗留的「事件总线时序冲突」升级为一等工程问题。**

## 1. 赛事情报核实（截至 2026-12-31，本轮直读/检索）

### 1.1 官方三页复验（无实质变化）

- **挑战页**（[challenges.html](https://unibot.unitree.com/challenges.html)，webfetch 直读）：仍为 **32 任务 / 32,000 演示 / 169 小时**，抓取、放置、双手协调三类能力；参赛流程不变（注册→登录→提交模型→预约测试→本地部署为 observation→action API→真机评测→实时排行榜）。
- **排行榜页**（[leaderboard.html](https://unibot.unitree.com/leaderboard.html)，直读）：仍 **Coming Soon**；文案为「按平均成功率与步骤分综合排序，支持按用户/模型/任务筛选」。
- **Runs 页**（[runs.html](https://unibot.unitree.com/runs.html)，直读）：仍 Coming Soon；「点击详情查看**完整评测视频**」承诺维持。
- 官方规则手册：G 轮（2026-12-30）经 `r.jina.ai` 首次直读 1.1–2.1 的全部官方事实**沿用**；本轮同一 `r.jina.ai` 路径返回 **401**（未获得 2.1 之后新章节），手册后续章节仍为开放项。规则基线以 G 轮直读快照为准，检索日期标注为 2026-12-30。

### 1.2 G 轮规则手册关键事实（沿用，不复述原文）

单模型强制（不得按任务混用多模型）；架构不限（World Models / VLA 等均可）；存在**不计分单任务测试通道**；实时榜按 32 任务总平均成功率、平局比总平均步骤分、再平局比更早提交；10 runs = 5 类泛化 × 各 2 次 → **64/320（20%）干扰集**；平台只远程调 API、不提供算力、须持续稳定在线推理；委员会保留修订规则/裁定异常/解释排名的权利。

### 1.3 本轮新文献（arXiv abs 页/检索核验，2026-12-31；灵感词直接命中）

**边缘计算 / 边缘-云协同线**

- **RoboECC**（[2603.20711](https://arxiv.org/abs/2603.20711)，2026-03-21，v2 2026-04-27，IJCNN 2026）：面向 VLA 的 **Edge-Cloud Collaborative** 部署框架；模型-硬件联合感知的切分点选择 + 网络感知的动态部署调整；相较纯边缘最高 **3.28×** 加速，切分开销仅 **2.55%–2.62%**；Orin+A100 上 3.16–3.28×，Thor+A100 上 2.10–2.23×。**I23 的锚点**：边缘-云协同的收益来自「切分 + 网络波动适应」，且**同一模型跨端切分不等于多模型混用**。
- **ActECC**（[2603.07949](https://arxiv.org/abs/2603.07949)，2026-03-09，v3 2026-10-26）：edge-cloud 协同 VLA 的 **action chunk 时间驾驭**——运动学引导的 chunk 可用范围评估 + 延迟感知的重规划调度；每动作延迟最高 **−27.4%**、云调用最高 **−45.1%**，执行误差更低；揭示 chunk 可用范围有**阶段依赖性**与**边-云延迟约束**。**I5 v2 / I23 的锚点**：chunk horizon 不能固定 16/32，应由运动学可用范围 × 当前 RTT/排队延迟共同决定。
- **AsyncVLA**（[2602.13476](https://arxiv.org/abs/2602.13476)，2026-02-13）：异步 VLA —— 远程工作站跑大 VLA 给高层语义，机上 **Edge Adapter** 高频修正动作；端到端微调 + 轨迹重加权；在通信延迟高达 **6 s** 时仍保持性能，成功率比 SOTA 高 40%。**重要边界**：它**训练了第二个动作策略（Edge Adapter）**，与 UniBot「单模型」冲突；我们只借「语义-反应解耦」，**不借独立动作模型**——边缘只做同一模型的缓存复用 + 确定性保持/锁存。
- **VLA-HWBench**（[2610.34717](https://arxiv.org/abs/2610.34717)，2026-10-26，v2 10-27）：18 个开源 VLA 在 Jetson AGX Thor 与 AMD Ryzen AI Max+ 上的七阶段推理拆解。结论：**动作生成策略比模型大小更决定时延**（19 个 Jetson 配置中 14 个由它主导；延迟跨配置差 82×/157×；参数量最多解释 15% 方差）；少步 flow-matching 长 chunk 能跟上控制，逐 token 解码不能；4-bit kernel fusion 使 π0.5/GR00T N1.7 快 2.6–2.9×（仅 Jetson、仅两款模型）；CPU 预处理可占 GR00T N1.7 调用的 12%→39%。**I5/I23 的锚点**：长 chunk + 少步生成是低延迟正解；边缘要小心 CPU 预处理反成瓶颈。
- **LiteVLA-Edge**（[2603.03380](https://arxiv.org/abs/2603.03380)，2026-03-03）：Jetson Orin NX 上全离线 4-bit GGUF 的紧凑 VLA，端到端 **150.5 ms（≈6.6 Hz）**，集成在 **ROS 2** perception–reasoning–action 流水线中。**含义**：端侧小模型时延可行，但只对紧凑模型成立；不能替代赛事要求的主模型。
- **Lite VLA**（[2511.05642](https://arxiv.org/abs/2511.05642)，2025-11-07）：Raspberry Pi 4 / TurtleBot 4 纯 CPU 的 VLA，约 **11.1 s/query（0.09 Hz）**。**反证**：把主模型整体塞到 CPU 边缘在 180 s 评测里不可行，支持「薄边缘、厚云」而不是「全量下沉」。
- **ROS2SmolVLA**（[2608.23320](https://arxiv.org/abs/2608.23320)，2026-08-24）：为 SmolVLA 提供 **ROS 2 接口**、面向 UR10e 等工业轻量机器人与 on-premise 推理的开源仓库；说明 ROS 2 作为**部署边界与接口层**已进入工业实践。**I24 的边界锚点**：ROS 2 在边界，不在云内热路径强制 DDS。

**机器人操作系统 / 运行时契约线（检索摘要级）**

- **ROS 2 in a Nutshell: A Survey**（ACM Computing Surveys，2026-08-21，DOI [10.1145/3815113](https://dl.acm.org/doi/full/10.1145/3815113)）：ROS 1→2 对比：去中心化 DDS、QoS（22 条策略中常用子集）、lifecycle managed nodes、executor/callback groups、SROS2、共享内存/零拷贝与实时支持。**I24 的语义来源**。
- **Uncovering Underexplored Runtime Behaviors in ROS2-Based Autonomous Systems**（ACM TIoT，2026-04-22，DOI [10.1145/3772083](https://dl.acm.org/doi/full/10.1145/3772083)）：实证发现**部分因果链、动态执行路径与时间变异、非 FIFO 数据访问、不受 ROS 2 executor 管控的计算线程**都会显著影响实时与功能性能，挑战简化时序分析假设。**直接支撑 I24 的「时钟/因果链/线程边界」设计**。
- **Uncovering Communication Bottlenecks in Scalable ROS 2 Deployments on Kubernetes for Cloud/Edge Robotics**（RASEvents 2026-05-27）：cloud–edge–robot 连续体上的通信测试：**Best-Effort 在可靠网络下抖动更一致，Reliable QoS 会产生延迟尖峰**；覆盖多种 RMW/CNI/QoS/加密。**I24 QoS 选型的实证依据**：观测流 best-effort、安全事件/动作可靠，而非全网 reliable。
- **ROS 2 in Production: Distro, Middleware and QoS Decisions**（AppScale，2026-10-06）：工程经验：(a) QoS 请求/提供不兼容时**零消息且无报错**，须 CI 图测试；(b) lifecycle 把启动从竞态变成确定性序列；(c) **ROS 2 不是好用的 fleet/云总线**，边界应画在机器人网络接口，急停不进入图。**I24 的核心教训：热路径用进程内通用核心，ROS 2 只在边界与工具链**。

### 1.4 本轮复验与勘误

- 官方三页 2026-12-31 直读与 G 轮一致；规则手册 G 轮事实沿用；arXiv 本轮 7 篇关键文献 abs 页直读（RoboECC / ActECC / AsyncVLA / VLA-HWBench / LiteVLA-Edge / ROS2SmolVLA / Lite VLA）；ROS 2 运行时与通信文献为检索摘要级（标明）。
- 无新勘误。**重要概念澄清**：AsyncVLA 的 Edge Adapter 是第二个学习动作头，不能直接照搬到 UniBot（单模型规则）；RoboECC 的同模型切分、ActECC 的 chunk 调度、I23 的确定性缓存/保持不产生新的任务策略，合规上需 E0-15 书面确认（边缘非学习策略的安全动作是否算「用模型完成任务」）。

### 1.5 开放项更新（E0-15 扩表：8 问 → 12 问）

G 轮已关闭：单模型边界、架构自由、单任务测试通道存在、排名/平局、10 runs 结构。G 轮仍开放 8 问（评测期遥测/日志边界；评测观测能否训练；评测日模型/checkpoint 更新与 fallback 合规；单任务通道配额/同机性；干扰协议细节；180 s/超时精确值；步骤分定义；官方视频发布范围与时延）。本轮**新增 4 问**：

9. **边缘部署边界**：是否允许在机器人本体或近场部署我方 sidecar/edge node、使用 G1 板载算力或 ROS 2 节点？还是只能由平台远程调用我方单点 API？
10. **API 传输语义**：提交 API 的协议（HTTP/gRPC/WebSocket）、部署地域、并发连接、超时/重试/取消语义、是否支持流式与异步响应？是否允许我方向平台侧做 CDN/PoP/多副本（同一模型）？
11. **边缘非学习策略与单模型边界**：同一模型跨边缘-云切分；边缘缓存重放、hold/latch/stop 等确定性安全动作；I21 手部检测等辅助感知——三者是否均不触犯「单模型/不得混用模型」？
12. **ROS 2 / 日志接口**：官方是否提供 ROS 2 话题/接口或日志规范？我方以 MCAP（rosbag2 格式）录制并内部用 ROS 2 语义，是否有合规或隐私限制？

## 2. 头部瓶颈拆解（G 版 18 条保留 + 第 19–20 条新增）

1–18 保留（不重述：多任务/长程阶段塌缩、训练/评测分布错配、180 s 墙钟+远程 API+并发、相机/外观域偏移、执行器标定与接触精度、数据标注粗+质量不均、干扰恢复缺失、chunk 边界与运动学病理、0.5–1 s 响应窗口、评测标尺问题、子任务语义与完成判定、双臂角色与接触协调、评测统计功效与噪声、契约与工程冷启动、真机评测信息闭环断裂、遥操作伪影未清洗、干扰场景感知-预测-响应断裂、长会话热-时序协变量缺失）。新增：

19. **（新增）云-边链路与动作时序断裂**：评测是远程 API（平台只调我们的服务，模型自部署），但公开方案把「单次调用 ~1 s」当作常数，不区分 **RTT/排队/推理/回传**，也没有网络抖动下的 chunk 失效与重规划模型。ActECC 明确指出 action chunk 的可用范围随**阶段**与**边-云延迟**变化；RoboECC 显示网络带宽漂移会让固定切分点性能漂移；VLA-HWBench 显示 CPU 预处理可吞掉 12%→39% 的调用时间。典型失败链：WAN 抖动 → 新 obs 请求阻塞 → 返回的 chunk 已过期 → 机器人执行旧动作 / 空抓 / 卡死；而云端积压的陈旧响应还可能被错误应用到下一 episode。**这是 20% 干扰集之外对所有 320 集的公共延迟/陈旧动作风险。**
20. **（新增）运行时契约与因果链缺失**：G 轮风险登记里已写「I21 事件与 I1 节拍/I17 门控时序冲突」，但当时没有运行时层来强制优先级、deadline、liveness、时钟与故障隔离。ROS 2 实证研究指出：非 FIFO 访问、动态执行路径、不受 executor 控管的线程会破坏因果链；QoS 不兼容会**静默零消息**；无 lifecycle 的启动是竞态。映射到我们：I1（0.5 s tick）、I21（2–4 Hz 异步事件）、I8（本体反射）、I17（grasp latch）、I22（热降级）、I20（日志）目前是多个独立线程/进程，缺少统一的 **episode epoch、单调时钟、优先级带、deadline/看门狗、确定性重放**——故障时会出现「孤儿 latch」「重复动作」「迟到事件改写已推进步骤」「离线回放与线上决策不一致」四类不可复现 bug。

## 3. 灵感词落点与本轮假设

- **边缘计算** → **I23 ECAP（边缘-云动作流水线）**。核心判断：**不把主 VLA 下沉到 G1/CPU（Lite VLA 0.09 Hz 反证；LiteVLA-Edge 6.6 Hz 仅紧凑模型），而是把反应性、缓存、时序与失效接管放到观测流近端，把唯一任务模型留在云端。** 边缘节点只做四件事：① episode 级状态与陈旧 obs/响应隔离；② 同一模型返回 chunk 的缓存重放与运动学有效期控制（I5 v2，吸收 ActECC）；③ 网络感知的重规划调度与请求合并/取消（吸收 RoboECC 的网络适应，但不切模型分层）；④ 云不可达时的确定性 hold/latch/stop + I20 遥测落盘（吸收 AsyncVLA 的延迟鲁棒思想，**但不训练第二个动作模型**）。条件性实验：若 E0-15 Q9/Q11 允许 GPU 边缘与同模型切分，再做 RoboECC 式**单模型**切分（E0-23d）；默认 v0 是纯 CPU 网关，不依赖机器人端改造。
- **机器人操作系统** → **I24 R2CR（ROS 2 契约运行时）**。核心判断：**ROS 2 的精华是契约而非 DDS 本身**。把我们的服务写成「受管节点图」：lifecycle 状态机（unconfigured→inactive→active→degraded→recovering→finalized）、QoS 契约（reliability/durability/deadline/lifespan/liveliness）、优先级 executor 与回调组、`episode_clock`（单调时钟+墙钟双戳、因果链 id、拒收过期消息）、每节点看门狗与故障隔离、全量 MCAP/rosbag2 录制与确定性重放。**热路径不强制走 DDS**（AppScale 与通信瓶颈研究均提示可靠 QoS/中间件开销与抖动），用进程内零拷贝 typed bus 实现契约；ROS 2 只出现在官方接口适配/外部工具链（Foxglove、rosbag2、可选 ROS 2 bridge）。若 E0-15 Q9/Q12 开放机器人侧 ROS 2 接入，再启用边界 bridge 节点。
- **两者咬合**：I23 是「部署拓扑+时间预算」，I24 是「状态机+时序契约」；I21/I8/I17 成为 I24 上的高优先级事件节点，I22 是 health 节点，I20 是 recorder；I5/I11 是 ECAP 的缓存与调度器。**它们修的是 G 轮已识别但未解决的两类系统性风险（远程度 API 延迟/失效、事件总线时序冲突），不是另起炉灶。**

**可证伪假设（H1–H20 保留，其中 H19/H20 按 G 口径；新增 H21/H22）：**

- **H21（I23）**：
  - E0-23a 网络灾备回放：20 集 × {clean, RTT 150 ms, RTT 400 ms+jitter 100 ms, 1 s 断连 5%} 配对 A/B（同步云调用基线 vs ECAP）。通过：RTT 400 ms 下动作 deadline miss ≤5%、相对 clean 的进度回退 ≤2 pt；1 s 断连期间 ≥95% 集保持有效 chunk/hold 且无灾难性状态（无掉落/无 runaway）；恢复后 ≤1 次云调用回到稳态。
  - E0-23b 云调用与开销：在 RTT ≥150 ms 场景下云策略调用次数 **−25%** 且回放进度回退 ≤1 pt；边缘缓存覆盖 ≥50% 控制 tick；网关新增 CPU p95 延迟 ≤15 ms。
  - E0-23c 合规审计：故障切换全过程 **0 次模型切换**（仅同一 checkpoint 的缓存/确定安全动作），边缘不产生学习型动作；审计日志 100% 覆盖。
- **H22（I24）**：
  - E0-24a 故障注入与重放：20 个场景（kill worker、重复/乱序/迟到 obs、时钟回拨、事件风暴、云超时、episode reset 时在途响应、latch 卡死、QoS 不兼容、节点重启）→ 运行时不变量违规 = **0**；同一 MCAP 回放的决策序列一致率 **≥99.5%**；核心分发开销 p95 **≤5 ms**；CI QoS 契约测试覆盖率 **100%**。
  - E0-24b（条件性）ROS 2 bridge 基准：仅当官方/机器人侧提供 ROS 2 接口时执行；p95 边界开销 ≤10 ms、在契约内消息不静默丢失；若仅 HTTP API，则不引入 DDS，仅保留内部契约与 MCAP 工具链。

## 4. 本轮创新清单（H 版）

| ID | 创新点 | 灵感词/维度 | 优先级 | 本轮变化 |
|---|---|---|---|---|
| **I23** | **边缘-云动作流水线 ECAP**（边缘 ingress + episode 状态/陈旧响应隔离 + 缓存重放 + 网络感知 chunk horizon + 云不可达时确定性 hold/latch/stop + 遥测落盘；条件性同模型切分） | 边缘计算 | **P0（新，本轮押注）** | 新增；吸收 RoboECC 网络适应 / ActECC chunk 调度 / AsyncVLA 语义-反应解耦（不借第二个动作模型）/ VLA-HWBench 预处理结论 |
| **I24** | **ROS 2 契约运行时 R2CR**（lifecycle + QoS 契约 + 优先级 executor + episode_clock/因果链 + watchdog + MCAP 确定性重放；热路径进程内、ROS 2 在边界） | 机器人操作系统 | **P1（新）** | 新增；吸收 ROS 2 survey/运行时实证/QoS 通信瓶颈/生产经验 |
| I5 | 固定声明+内部自适应分块+two-clock 缓存 **v2** | 接口+结构 | **P1（深化）** | chunk horizon 由运动学可用范围 × 网络 RTT/排队延迟联合决定；接入 I23 边缘缓存 |
| I11 | Tool-Routed Control Plane **v2**（2 Hz 慢编排；I23/I24 宿主） | 工具调用 | **P1（深化）** | 成为 I23 边缘调度器与 I24 节点图的宿主；事件优先级语义定版 |
| I21 | 干扰意图感知与响应路由 IIPR | 意图识别/手势 | **P0（保留，上轮押注）** | 成为 I24 高优先级节点；事件经 I23 边缘快路径发布；合规口径接入 E0-15 Q11 |
| I1 | 子任务编排+一维进度坐标+switch-aware 重接地 | VLA+编排 | **P0 主押注（保留）** | 计时器回调进 I24，步骤状态增加 episode epoch/因果链 id，兼容边缘 stale 过滤 |
| I15 | Slot 产出率系统 **v2.2** | 真机评测 | P1（深化） | 增加网络分层（RTT/丢包/断连）与运行时故障注入层；单任务通道继续承接探针 |
| I20 | 评测流被动遥测 PET | 真机评测 | P0（保留） | schema 增 edge_ts/cloud_ts/clock_epoch、RTT/queue_delay、QoS/lifecycle 状态；MCAP 为 rosbag2 兼容录制 |
| I22 | 热-时序漂移管理 TSDM | 热管理 | P1（保留） | 降级状态迁入 I24 lifecycle（active→degraded→recovering）；health 节点发布 `/health` |
| I3 | 夹爪量纲校准+接触状态机（Dex1） | 标定+接口 | P0 必做 | 校准快照增运行时/QoS 版本指纹；零漂移监测仍挂 I22 |
| I18 | 72h MVP 垂直切片+分数阶梯 | 最小可行产品 | P0 | 保留；MVP 增「边缘网关薄壳 + runtime 契约 v0」 |
| I10 | Rapid Prototyping Loop | 快速原型 | P0 | 保留；回放测试增加网络故障矩阵 |
| I19 | 遥操作数据考古 TAA | 遥操作 | P1 | 保留（W1 出 v0） |
| I17 | 双臂角色-接触协调层 BRCC | 双臂 | P1 | 保留；latch 状态纳入 I24 生命周期，禁孤儿锁存 |
| I16 | Frozen Benchmark v2 | 基准测试 | P1 | 保留；增网络故障/重放确定性分层报告 |
| I8 | Mid-task Intervention Reflex | 人机协作 | P1 | 保留；成为 I24 最高优先级安全节点（经 I23 本地快路径） |
| I9 | Data Quality Flywheel | 数据质量 | P1 | 保留；边缘落盘的失败/网络异常片段优先入队 |
| I12 | 轨迹层（收窄版） | 运动规划 | P1（减半） | 维持 |
| I13 | 监督恢复专家 | 恢复训练 | P2 | 保留 |
| ~~I14~~ | ~~MCAP 遥测~~ | — | 维持并入 I20 | MCAP 作为 I20/I24 录制格式 |
| ~~I6/I2/I4~~ | — | — | 维持删除 | 无新证据复活 |

**组合**：`D1：E0-15 扩表 12 问 + I18 契约（含 API 传输语义探针）→ D2：I20 wrapper（edge/clock/QoS 字段）+ I24 契约规范 v0 + I23 边缘 ingress 薄壳 → D3：I23 网络/陈旧响应隔离 + I5 v2 horizon 控制器（回放沙盒）→ D4–D5：E0-19 遥操作考古 + E0-13 双臂审计（CPU）→ W1：E0-20 wrapper dry-run + E0-22 24h soak + E0-23a 网络回放 + I16 v2 + I17 v0 + E0-24a 故障注入 → W2：E0-6a 首 slot（单任务通道探针先行：网络/API 语义/任务 ID/温度字段）+ E0-9 初筛 + E0-21a → W2–W3：E0-21b + I21 v0 挂 I23/I24 + I1 v2 + I11 v2 + E0-23b → W3–W4：E0-23c 合规审计 + E0-23d（条件性切分）+ E0-24b（条件性 bridge）+ E0-21c 回放 A/B + I21 v1（若过门禁）→ I9 后台`。

## 5. 修剪记录（本轮增量）

- **不新设「端侧/机器人侧推理」ID**：端侧小模型（LiteVLA-Edge/ROS2SmolVLA）证据充分但赛事单模型与自部署约束下不能替代主模型；相关只作为 I23 的条件性实验 E0-23d，不单独立项。
- **不把 ROS 2 作为云总线全量重写**：AppScale 与通信瓶颈研究均提示 DDS/Reliable QoS 在云-边链路上会引入延迟尖峰与运维复杂度；I24 只取契约语义 + 边界适配 + MCAP 工具链，避免 cargo-cult。
- **I14 维持并入 I20**；I12 维持减半；其余维持 F/G 及更早轮修剪。
- G 轮押注 I21 不降级（文献与官方分母未变）；本轮 I23 与 I21 互补而非替代（I21 处理 20% 干扰，I23 处理 100% 集的链路与失效）。

## 6. 下轮迭代入口（留给下一灵感词）

1. **E0-15 Q9/Q10/Q11 回执**：边缘部署/API 传输/单模型边界（缓存重放与 hold 是否合规、辅助感知是否允许）决定 I23 的部署形态与 I24 是否可接 ROS 2 边界。
2. **E0-23a 网络回放结果**：若 400 ms RTT 下 deadline miss 仍 >5%，需把 chunk horizon 控制器升级为 ActECC 式阶段依赖模型（按子任务阶段给不同可用范围），或把边缘节点进一步靠近平台。
3. **E0-24a 故障注入/重放结果**：若不变量违规 >0 或重放一致性 <99.5%，先冻结新功能、把运行时契约修到过门禁，再让 I21 v1 上线。
4. **I21 × I23 × I24 三方接口定版**：事件优先级（hold/latch > re-ground > continue）、episode epoch 与陈旧响应隔离、云侧超时后的恢复语义、以及边缘缓存与 I5 声明步数的边界（谁决定 16 步声明、谁决定缓存有效期）。

## 7. 来源汇总（检索日期均为 2026-12-31，另注明 G 轮 2026-12-30）

**官方/规则（G 轮直读沿用 + 本轮复验）**
- 挑战页 https://unibot.unitree.com/challenges.html ；排行榜 https://unibot.unitree.com/leaderboard.html ；Runs 页 https://unibot.unitree.com/runs.html （2026-12-31 webfetch 直读，无变化）
- 规则手册（G 轮 2026-12-30 经 r.jina.ai 直读 1.1–2.1；本轮复读 401）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ；任务描述 wiki（无权限）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg

**本轮新增文献（abs 页直读）**
- RoboECC https://arxiv.org/abs/2603.20711 ；ActECC https://arxiv.org/abs/2603.07949 ；AsyncVLA https://arxiv.org/abs/2602.13476 ；VLA-HWBench https://arxiv.org/abs/2610.34717 ；LiteVLA-Edge https://arxiv.org/abs/2603.03380 ；ROS2SmolVLA https://arxiv.org/abs/2608.23320 ；Lite VLA https://arxiv.org/abs/2511.05642

**本轮新增 Web 文献（检索摘要级）**
- ROS 2 in a Nutshell: A Survey https://dl.acm.org/doi/full/10.1145/3815113 （2026-08-21）
- Uncovering Underexplored Runtime Behaviors in ROS2-Based Autonomous Systems https://dl.acm.org/doi/full/10.1145/3772083 （2026-04-22）
- Uncovering Communication Bottlenecks in Scalable ROS 2 Deployments on Kubernetes for Cloud/Edge Robotics https://rasevents.org/uploads/documents/pdfviewer/94/98/224156-3016.pdf （2026-05-27）
- ROS 2 in Production: Distro, Middleware and QoS Decisions https://appscale.blog/en/blog/ros-2-in-production-dds-middleware-fleet-architecture-2026 （2026-10-06）

**沿用（G 及更早轮；未重列全部）**
- TabTabTab 复盘 https://tabtabtab.ai/blog/unibot-challenge ；unibot_submission https://github.com/unitreerobotics/unibot_submission ；found34 仓库 https://github.com/palontologist/unibot-muscle-memory ；HF 合集/镜像等见 G 轮 §7；Tripwire https://arxiv.org/abs/2611.27182 ；Thermal-Headroom Routing https://arxiv.org/abs/2610.35231 ；GUIDER 2.0 https://arxiv.org/abs/2611.39597 ；SAID https://arxiv.org/abs/2612.20185 等。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 迭代 H（UniBot World Challenge 策略产物）

> 与想法区（迭代 H）配套；来源与检索日期见想法区 §1/§7（2026-12-31 直读/检索；规则手册事实沿用 2026-12-30 直读快照）。
> 结论先行：**本轮双落点——I23「边缘-云动作流水线（ECAP）」（P0，本轮押注）解决「远程 API + WAN 抖动 + 陈旧 chunk」这条覆盖全部 320 集的公共失分链：边缘节点只做状态/缓存/时序/路由与确定性 hold/latch/stop，绝不训练第二个动作模型，唯一任务模型留在云端；用 RoboECC 的网络适应、ActECC 的运动学 chunk 可用范围、AsyncVLA 的语义-反应解耦（只借解耦，不借 Edge Adapter）、VLA-HWBench 的预处理/生成策略结论，把 I5 从固定 16/32 步升级为网络×运动学联合 horizon。I24「ROS 2 契约运行时（R2CR）」（P1）把 G 轮未解的「I21 事件 vs I1 节拍 vs I17 latch 时序冲突」用 ROS 2 的 lifecycle/QoS/deadline/episode_clock/看门狗/MCAP 重放变成可验证契约——但热路径用进程内零拷贝总线，不强行上 DDS。E0-15 由 8 问扩到 12 问，新增边缘部署/API 传输语义/单模型边界/ROS 2 接口四问。**

## 1. 基线事实卡（增量 H；未列出的沿用迭代 B–G）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 官方三页（2026-12-31 复验） | 32 任务 / 32,000 演示 / 169 小时；排行榜、Runs 仍 Coming Soon；Runs 承诺完整评测视频 | 与 G 轮一致；无新数字 |
| 规则手册（G 轮直读沿用） | 单模型强制；架构不限；不计分单任务通道；平均成功率→步骤分→更早提交的排名规则；10 runs=5 类泛化×2；自部署远程 API、无平台算力 | 本轮 r.jina.ai 复读 401；2.1 之后章节仍未读；所有规则以 G 轮快照为准 |
| RoboECC（新，abs 直读） | VLA 的 edge-cloud 协同：模型-硬件联合切分 + 网络感知调整；最高 3.28× 加速，开销 2.55%–2.62%；Orin+A100 3.16–3.28×，Thor+A100 2.10–2.23×；IJCNN 2026 | 支持「同模型跨端切分」；需 E0-15 Q11 确认赛事合规；我们默认不做切分 |
| ActECC（新，abs 直读） | chunk 时间驾驭：运动学可用范围评估 + 延迟感知重规划；每动作延迟 −27.4%、云调用 −45.1%；chunk 可用范围有阶段依赖与边-云延迟约束；v3 2026-10-26 | I5 v2 / I23 horizon 控制器的直接依据 |
| AsyncVLA（新，abs 直读） | 远程大 VLA 给高层语义 + 机上轻量 Edge Adapter 高频修正；6 s 通信延迟下仍保持性能，成功率 +40% | **Edge Adapter 是第二个学习动作头，赛事不可直接照搬**；只借语义-反应解耦与延迟鲁棒目标 |
| VLA-HWBench（新，abs 直读） | 18 个 VLA × Jetson Thor / Ryzen AI Max+；动作生成策略主导时延（14/19 配置）而非模型大小；延迟差 82×/157×；参数量解释 ≤15%；少步长 chunk 优于逐 token；4-bit fusion 2.6–2.9×；CPU 预处理可占 12%→39% | 支持长 chunk + 边缘要防 CPU 预处理反成瓶颈 |
| LiteVLA-Edge（新，abs 直读） | Jetson Orin NX 全离线 4-bit VLA，端到端 150.5 ms（≈6.6 Hz），ROS 2 流水线 | 紧凑模型端侧可行≠主模型可下沉；条件性实验参考 |
| Lite VLA（新，abs 直读） | Raspberry Pi 4 / TurtleBot 4 纯 CPU VLA，约 11.1 s/query（0.09 Hz） | 反证「主模型全量下沉到 CPU 边缘」在 180 s 内不可行 |
| ROS2SmolVLA（新，abs 直读） | SmolVLA 的 ROS 2 接口 + on-premise 推理，面向 UR10e 等工业轻量机器人 | ROS 2 作为部署边界/接口层的工业实践；不假设 UniBot 提供 ROS 2 |
| ROS 2 运行时实证（2026 检索摘要） | QoS 不兼容=零消息且无报错；lifecycle 使启动确定化；非 FIFO、动态执行路径、未受控线程破坏因果链；Best-Effort 在可靠网络下抖动更一致、Reliable QoS 会尖峰；ROS 2 不宜作云/fleet 总线 | I24 契约来源与「进程内核心 + 边界适配」的直接理由 |
| TabTabTab / 拓扑 / 延迟（沿用 G） | 平均进度 52.1、成功率 31.6%；24 GPU（8×[2 H20 策略+1 H20 编排]）；单次策略调用 ~1 s；编排器 ~0.5 s；16 步声明/32 步缓存；完成判定 17%→90% | I23 延迟预算（p95 900 ms）与 I24 时钟/优先级输入 |
| 干扰集分母（沿用 G） | 64/320 集人为干扰（5 类×各 2 次）；I21 的收益分母官方化 | I23/I24 是 I21 的运行时底座，不改其分母 |

## 2. 创新清单与评分（迭代 H）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I23** | **边缘-云动作流水线 ECAP**（边缘 ingress/state + 陈旧隔离 + 缓存重放 + 网络感知 horizon + 确定性 hold/latch/stop + 遥测落盘；条件性同模型切分） | 边缘计算 | **P0（新，本轮押注）** | 全 320 集延迟/抖动鲁棒；云调用 −25%；断连不归零；把 AsyncVLA/ActECC 收益转成合规形态 | 边缘网关 v0 2–3 天 CPU；horizon 控制器 2 天；回放 3 天 | 边缘是否属评测链路（Q9/Q10）；缓存陈旧反伤成功率；hold 合规边界 | 立刻做 v0（纯 CPU 网关 + 回放），切分仅作条件实验 |
| **I24** | **ROS 2 契约运行时 R2CR**（lifecycle+QoS+优先级 executor+episode_clock/因果链+watchdog+MCAP 重放） | 机器人操作系统 | **P1（新）** | 消除孤儿 latch/重复动作/迟到事件/不可复现；I16 重放可信；故障注入可量化 | 契约规范 2 天；核心 3–5 天；CI 1 周 | DDS 过度设计加延迟；契约维护成本；团队学习曲线 | W1 先落契约与进程内核心；DDS 仅条件性边界 |
| I5 | 固定声明+two-clock 缓存 **v2** | 接口+结构 | P1（深化） | 低延迟且不执行过期动作；与 I23 共用缓存 | 2–3 天（并入 I23） | 运动学可用范围估错→提前重规划浪费或 stale 伤害 | 升级为网络×运动学联合 horizon |
| I11 | Tool-Routed Control Plane **v2** | 工具调用 | P1（深化） | I23 调度与 I24 节点图宿主 | 3–5 天 | 与 I24 生命周期职责重叠 | 明确 I11=调度策略，I24=运行时契约 |
| I21 | 干扰意图感知与响应路由 IIPR | 意图识别/手势 | **P0（保留）** | 干扰集 20% 从归零到重接地 | 沿用 G | 误打断/合规 | 挂入 I24 高优先级节点；边缘快路径发布 |
| I1 | 子任务编排 + 一维进度 + switch-aware | VLA+编排 | **P0 主押注** | 0.19→0.76 + 17%→90% 教训 | 沿用 G | 事件乱序/时序冲突 | 计时器节点 + epoch/因果链 |
| I15 | Slot 产出率系统 **v2.2** | 真机评测 | P1（深化） | 网络/运行时故障分层，结论可信 | +1–2 天 | 单任务通道配额 | 加网络/故障矩阵分层 |
| I20 | 评测流被动遥测 PET | 真机评测 | P0（保留） | 边缘/时钟/QoS 事件全留痕；MCAP 可重放 | +1 天 schema | 日志体积/合规 | schema 增 6 组字段；rosbag2 兼容 |
| I22 | 热-时序漂移管理 TSDM | 热管理 | P1（保留） | 延迟/漂移/归因 | 沿用 G | 降级合规 | 降级状态迁入 I24 lifecycle |
| I3 | 夹爪校准+接触状态机（Dex1） | 标定+接口 | P0 必做 | 接触失配修复 | 沿用 G | 语义待核 | 校准快照增运行时指纹 |
| I18 | 72h MVP 垂直切片 | 最小可行产品 | P0 | 早期可测基线 | +0.5 天 | 范围膨胀 | MVP 含边缘薄壳+runtime v0 |
| I10 | Rapid Prototyping Loop | 快速原型 | P0 | 迭代×3–5 | 沿用 G | 回放-官方秩相关 | 加网络故障矩阵 |
| I19 | 遥操作数据考古 TAA | 遥操作 | P1 | 滞后/恢复段先验 | 沿用 G | 滤波口径 | 保留 |
| I17 | 双臂角色-接触协调 BRCC | 双臂 | P1 | 双臂步骤分 | 沿用 G | 门控误打断 | latch 纳入 lifecycle |
| I16 | Frozen Benchmark v2 | 基准测试 | P1 | 结论可信+重放/网络分层 | +2 天 | 成本 | 两阶段执行 |
| I8 | 任务中干预反射 | 人机协作 | P1 | 本体感受快路径 | 沿用 G | 误报 | 最高优先级安全节点 |
| I9 | 数据质量飞轮 | 数据质量 | P1 | held-out +≥3 pt | 沿用 G | 质量代理脱节 | 边缘异常片段优先入队 |
| I12 | 轨迹层（收窄版） | 运动规划 | P1（减半） | 边界跳变改善 | 沿用 G | 过平滑 | 维持 |
| I13 | 监督恢复专家 | 恢复训练 | P2 | 干扰恢复 | 沿用 G | 覆盖不足 | 保留 |
| ~~I14~~ | ~~MCAP 遥测~~ | — | 并入 I20 | — | — | — | 维持 |

**组合**：见想法区 §4。

## 3. 新增/修订创新点详述

### 3.1 I23 Edge-Cloud Action Pipeline（边缘-云动作流水线，P0，本轮押注）

**动机**：评测架构是「平台远程调用我方 observation→action API」（官方事实）。公开方案把单次策略调用 ~1 s 当常数，但 ActECC 证明 action chunk 的有效范围随**子任务阶段**与**边-云延迟**而变；RoboECC 证明网络带宽漂移会让固定切分点失效；VLA-HWBench 证明预处理与生成策略可让同一模型延迟差一个数量级。失败链是：网络抖动 → 请求排队 → 返回 chunk 已过期 → 执行旧动作/空抓/卡死；更糟的是**在途的旧 episode 响应**在 reset 后被应用到新 episode。这条链影响全部 320 集，而现有 I22（热）与 I21（干扰）都不覆盖它。

**与现有做法的差异**：
- vs TabTabTab「16 步声明/32 步缓存」：它是**固定**抖动掩码；我们把 horizon 变成网络×运动学联合函数，并有陈旧响应隔离与断连接管。
- vs AsyncVLA：它学习第二个轻量动作头（赛事单模型高风险）；我们边缘**不产生学习型动作**，只重放同一模型已产出的 chunk + 确定性 hold/latch/stop。
- vs RoboECC：它做同模型跨端切分（需要边缘 GPU 与合规确认）；我们默认做**纯 CPU 边缘网关**（不切模型），切分放 E0-23d 条件实验。
- vs I22：I22 管算力热与统计漂移；I23 管网络/链路与动作时效，二者在 I24 `health/lifecycle` 汇合。

**设计（五部件）**：
1. **边缘 ingress（默认纯 CPU，部署在我方 API 入口/最近区域）**：接收平台 obs，维护每 lane 的 `episode` 状态（epoch id、reset 检测、任务/子任务状态快照）；负责 ① 去重/乱序/过期 obs 过滤；② 请求合并（新 obs 到达即取消旧在途请求，latest-obs-wins）；③ 过期响应隔离（响应携带 epoch，epoch 不符直接丢弃）；④ 边缘遥测落盘（I20 spool，云恢复后补传）。
2. **Chunk 缓存与重放（I5 v2）**：缓存同一模型最近返回的 chunk 及有效性边界；每个控制 tick 若无需重规划，直接返回缓存中下一步动作（零云往返）；有效期由**运动学可用范围**与**网络 horizon**共同决定（见 §3.3）。缓存动作来自同一 checkpoint，不训练、不生成新动作。
3. **网络感知重规划调度**：持续估计 RTT p50/p95、jitter、排队延迟与云队列深度；据此决定声明步数（I5 服务声明）与发起刷新请求的提前量（参考 ActECC 的 delay-aware replanning，但实现为确定性控制器，v0 无学习）。网络恶化→提前刷新+延长缓存使用到运动学上限；网络恢复→缩短 horizon 尽快获得新鲜视角。
4. **云不可达/超时的确定性接管**：若超时超过预算，边缘按 episode 状态输出**同一模型最后有效 chunk 的下一步**或确定性安全动作：mid-grasp→I17 latch + hold（不张爪）；自由运动→hold 当前位姿；检测到任务失败→stop（不再动作）。**绝不切换模型、不调用备选策略**；I22 降级若获准则仅同 checkpoint 行为降级（步数/分辨率/缓存延长）。
5. **遥测与审计**：每个请求记录 edge_recv_ts / edge_dispatch_ts / cloud_resp_ts / served_from（cloud|cache|hold|latch|stop）/ epoch / RTT / queue_delay；供 I20 与 E0-23c 合规模拟审计。

**条件性扩展（仅 E0-15 Q9/Q11 允许）**：若官方允许近场/机器人侧 GPU 且确认**同一模型跨端切分仍属单模型**，执行 E0-23d：按 RoboECC 思路评估切分点（小边缘 GPU + 云 GPU），目标加速 >1.5× 且回放进度不降；若不允许则不做，边缘保持纯 CPU 代理。

**为何本轮押注**：它不依赖新的官方开放（E0-15 只影响部署位置与切分，不影响纯 CPU 网关+回放验证），数据全部来自现有 I20 录制与 I10 回放，三天可出 v0；同时给 I21/I8/I17 提供了「断连/高抖动下事件仍可达」的载体。收益是**全 320 集的分数保护与云调用成本下降**，风险面比再抓一个任务子集更全局。

### 3.2 I24 ROS 2 Contract Runtime（ROS 2 契约运行时，P1，新）

**动机**：ROS 2 的工程价值主要不在 DDS，而在**契约**：lifecycle 消除启动竞态、QoS 明确交付语义（但也可能静默失配）、executor/callback group 管优先级与线程边界、时间戳与因果链、rosbag2 录制可重放。我们的系统已有 I1（0.5 s 编排 tick）、I21（2–4 Hz 异步意图）、I8（反射）、I17（grasp latch）、I22（热降级）、I20（日志），它们是独立模块；没有统一运行时就会出现四类 bug：孤儿 latch、重复动作、迟到事件改写已推进步骤、离线回放与线上不一致。

**设计（六契约）**：
1. **Lifecycle 状态机**：每 lane/每 episode 有显式状态：`unconfigured → inactive → active → degraded → recovering → active`，episode 结束 `→ finalized`（重置回 `inactive`）。启动必须 `configure`（加载同 checkpoint、校准快照、QoS 检查、warmup）后 `activate`，禁止「一起启动抢输入」；降级/恢复只由 I24 supervisor 发布，I22/I23 只能发 transition 请求；所有转移写 I20。
2. **QoS 契约表**（借鉴 ROS 2/DDS 语义，进程内实现相同语义；CI 做兼容性断言，防静默丢消息）：

| 逻辑话题 | reliability | durability | history | deadline | lifespan | 用途 |
|---|---|---|---|---|---|---|
| `/obs` | best_effort | volatile | keep_last(2) | 1000 ms | 1500 ms | 传感器流，过期即丢 |
| `/action_chunk` | reliable | volatile | keep_last(1) | 1200 ms | 由 I5 v2 运动学边界定 | 云→边缘/执行 |
| `/safety_event`（I8/I21 hold）/`/hold` | reliable | volatile | keep_last(10) | 100 ms | 500 ms | 最高优先级安全/锁存事件 |
| `/task_state`（I1 进度） | reliable | transient_local | keep_last(1) | 500 ms | 1000 ms | 迟到订阅者取最新状态 |
| `/health`（I22/心跳） | reliable | volatile | keep_last(1) | 200 ms | 400 ms | 看门狗/liveliness |
| `/telemetry`（I20） | best_effort | volatile | keep_last(1000) | 无 | 5000 ms | 大吞吐日志，允许丢但落盘补传 |

3. **优先级 executor 与线程边界**：静态优先级带：P0 `hold/latch/stop` > P1 `safety_event/re-ground` > P2 `obs ingestion/chunk dispatch` > P3 `orchestrator tick` > P4 `background learning/telemetry`。短回调不可阻塞；I21 手部检测、I19 等重计算放独立旁路线程并明确「非 executor 线程」（承认 ROS 2 实证发现：越界线程是因果链黑洞）；每带 watchdog 限时，超时降级并记 I20。
4. **Episode clock 与因果链**：所有消息双时间戳（`edge_mono` + `wall`），以 `episode_epoch` 为命名空间；每个动作带 `cause_event_id`（由哪条 obs/事件触发），形成可审计因果链；拒绝 `wall_clock` 回拨、乱序、epoch 不符消息；`obs` 超过 lifespan 不参与决策。
5. **Watchdog 与故障隔离**：每节点 sign-of-life（`/health` deadline）；失联超 2 个 period → lifecycle `degraded`；在途请求取消；状态快照 blackboard 持久化；恢复时从快照重建并校验 latch 一致性（有锁存无持有物体 → 清锁存并告警）；worker 进程 crash 自动重启并从最近快照恢复；禁止孤儿 latch 未释放就重规划。
6. **确定性重放**：I20 以 MCAP（rosbag2 兼容）录制全部话题/决策/随机种子/时钟偏移/QoS 配置；回放走**同一**节点图与 executor 优先级；定义重放一致率=决策动作序列相同比例；CI 用 20 个故障场景做断言。

**与真实 ROS 2 的边界**：**热路径用进程内零拷贝 typed bus 实现上述契约**（延迟可控，避免 DDS discovery/序列化/Reliable 重传尖峰——见通信瓶颈研究）；ROS 2 只在 ① 官方若提供 ROS 2 接口时的 bridge（E0-24b）；② 工具链（rosbag2/MCAP 录制、Foxglove 可视化、launch 化重放）；③ 机器人侧若 E0-15 Q9 允许运行我方节点。若官方只给 HTTP API，则不引入 DDS 运行时依赖。

### 3.3 I5 v2：网络×运动学联合 chunk horizon

在 I5 固定声明 + two-clock（声明 16 步、缓存 32 步）基础上，把「声明步数/刷新时机」改为确定性函数：

`H_declare(phase, obs, net) = clamp(floor((rtt_p95 + infer_p95 + margin_ms) / control_dt), 1, U_kin(phase, obs))`

其中 `U_kin` 为运动学可用范围上界（由当前速度/加速度/夹爪接触阶段/目标距离估算，吸收 ActECC 的阶段依赖结论）；边缘缓存实际保留 `H_cache ≥ H_declare` 以吸收抖动。若剩余墙钟 <20 s 且进度估计高（G 的 I21 同样门控），不允许因刷新而暂停；若 `U_kin` 小（mid-grasp/接触）则即使高延迟也缩短 chunk、优先新鲜重规划。门禁要求回放中不出现「执行超过运动学可用范围的缓存动作」。

### 3.4 I15 v2.2 / I20 / I22 联动增量

- **I15 v2.2**：首 slot 的单任务通道探针增加 API 语义探针（并发/超时/取消/响应头字段）；配对 A/B 增加**网络分层**（clean / 150 ms / 400 ms+jitter）与运行时故障注入层（只在不计分通道先跑）；校准快照记 QoS/lifecycle 版本指纹。
- **I20 schema 增量**：`edge_ts_*`、`cloud_ts_*`、`clock_epoch`、`rtt_ms`、`queue_ms`、`qos_profile`、`lifecycle_state`、`served_from`、`cause_event_id`；MCAP 文件按 episode 切分并保留原始 QoS/配置元数据，可直接 rosbag2 回放。
- **I22 联动**：热降级不再直接切服务，而是向 I24 supervisor 请求 `active→degraded`，只能选预登记的同 checkpoint 行为降级（步数/分辨率/缓存延长）；恢复走 `degraded→recovering→active`，全程写 I20 与 I23 审计；这消除了 G 轮「降级梯合规」与状态混乱的一半风险（剩合规仍挂 E0-15 Q3/Q11）。

## 4. 关键伪代码

### 4.1 I23 边缘 ingress：陈旧隔离 + 缓存分派 + 超时接管

```python
class EdgeIngress:
    """CPU-only edge gateway in front of the single cloud policy model.
    Never generates learned actions: serves cached chunks from the same
    checkpoint, or deterministic hold/latch/stop on timeout."""
    def __init__(self, cache: ChunkCache, net: NetEstimator, runtime):
        self.cache, self.net, self.rt = cache, net, runtime
        self.ep = EpisodeState()          # epoch, lane, task, progress, mid_grasp
        self.inflight = None              # (epoch, seq, future)

    def on_request(self, obs):
        now = monotonic_ms()
        if self.ep.reset_detected(obs):
            self.ep.new_epoch()           # old responses become stale by epoch
            self.cache.clear()
            self.inflight = None

        if self.inflight and obs.seq > self.inflight.seq:
            self.inflight.cancel()        # latest-obs-wins
        if not obs_valid(obs, now):       # deadline/lifespan/stale check
            return self.dispatch(self.cache.next_or(self.hold_action), obs)

        horizon = self.choose_horizon(obs)
        if self.inflight is None and self.cache.needs_refresh(now):
            self.inflight = cloud.submit(ep=self.ep.epoch, obs=obs,
                                         declare_steps=horizon,
                                         cause=self.rt.new_cause_id(obs))
        if self.cache.has_valid_next(now, self.ep):
            return self.dispatch(self.cache.pop_next(), obs)  # cache fast path

        act = self.inflight.wait(timeout=self.deadline_budget(obs))
        if act is not None and act.epoch == self.ep.epoch:
            self.cache.store(act, validity=self.kinematic_validity(obs, act))
            return self.dispatch(self.cache.pop_next(), obs)
        self.rt.log("cloud_timeout", ep=self.ep.epoch, rtt=self.net.rtt_p95)
        return self.dispatch(self.takeover_action(), obs, served_from="takeover")

    def choose_horizon(self, obs):
        u = kinematic_usable_steps(obs, phase=self.ep.phase,
                                   vel=obs.vel, contact=obs.gripper)
        lead = self.net.rtt_p95 + self.net.infer_p95 + SAFETY_MARGIN_MS
        h = int(lead / CONTROL_DT_MS)
        return max(1, min(h, u))

    def takeover_action(self):
        if self.ep.mid_grasp:
            self.rt.publish("safety_event", kind="latch")   # I17 latch first
            return self.cache.last_hold_step() or self.hold_action()
        if self.ep.progress_est > 0.7:
            return self.cache.next_or(self.hold_action)
        return self.hold_action()          # deterministic; no model switch
```

### 4.2 I24 契约：QoS 兼容检查 + lifecycle + 优先级分派

```python
QOS = {
    "obs":         dict(rel="best_effort", dur="volatile",     hist=2,    deadline=1000, lifespan=1500),
    "action":      dict(rel="reliable",    dur="volatile",     hist=1,    deadline=1200, lifespan=None),
    "safety":      dict(rel="reliable",    dur="volatile",     hist=10,   deadline=100,  lifespan=500),
    "task_state":  dict(rel="reliable",    dur="transient_local", hist=1, deadline=500,  lifespan=1000),
    "health":      dict(rel="reliable",    dur="volatile",     hist=1,    deadline=200,  lifespan=400),
    "telemetry":   dict(rel="best_effort", dur="volatile",     hist=1000, deadline=None, lifespan=5000),
}

def compatible(offer, request):
    # fail fast instead of silent zero-message (ROS2 production lesson)
    return (offer.rel == request.rel or request.rel == "best_effort") \
        and (offer.dur == request.dur or request.dur == "volatile") \
        and offer.hist >= request.hist

class Lifecycle:
    STATES = {"unconfigured", "inactive", "active", "degraded", "recovering", "finalized"}
    EDGES = {("unconfigured","inactive"), ("inactive","active"),
             ("active","degraded"), ("degraded","recovering"),
             ("recovering","active"), ("active","finalized"),
             ("degraded","finalized"), ("inactive","unconfigured")}
    def transition(self, dst, reason, log):
        assert (self.state, dst) in self.EDGES
        log.event("lifecycle", src=self.state, dst=dst,
                  reason=reason, epoch=self.epoch)
        self.state = dst
        # startup order: configure -> warmup -> calibrate -> activate
        # degraded: cancel inflight + keep latch state snapshot

PRIORITY = ["safety", "replan", "obs", "tick", "background"]

def dispatch(events, clock):
    for band in PRIORITY:                     # static banded executor
        for ev in sorted(events[band], key=lambda e: e.ts_mono):
            if clock.stale(ev):              # epoch / lifespan / monotonic check
                log.drop(ev); continue
            run_short_callback(ev)           # no blocking in hot bands
```

### 4.3 回放确定性与因果链断言

```python
def replay_assert(mcap, runtime):
    runtime.load_config(mcap.metadata["qos"], mcap.metadata["model_fingerprint"])
    runtime.set_clock_scale(mcap.clock_scale)
    for topic, qos in QOS.items():
        assert compatible(runtime.offer(topic), qos), f"QoS mismatch {topic}"
    out = runtime.replay(mcap)
    deterministic = same_action_sequence(out, mcap.recorded_actions)
    assert deterministic >= 0.995, deterministic
    for a in out.actions:
        assert a.cause_event_id in out.events          # no orphan decisions
        assert not (a.kind == "latch" and a.unreleased_after_epoch_reset)
    return out
```

## 5. 实验设计与门禁（增量 H）

### 5.1 新增实验

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| **E0-23a**（W1，CPU，回放） | 网络灾备回放：20 集 × {clean / RTT 150 ms / 400 ms+jitter 100 ms / 1 s 断连 5%} 配对 A/B：同步云调用基线 vs ECAP | `network_replay_report` + MCAP 证据 | H21a：400 ms 下 deadline miss ≤5%、相对 clean 进度回退 ≤2 pt；1 s 断连 ≥95% 集保持有效 chunk/hold 无灾难状态；恢复 ≤1 次云调用 |
| **E0-23b**（W2–W3，CPU） | 云调用压缩与边缘开销：RTT≥150 ms 下 horizon 控制器/缓存重放 vs 固定 16/32 | 调用次数/缓存命中/延迟表 | 云调用 −25% 且进度回退 ≤1 pt；缓存覆盖 ≥50% tick；边缘新增 CPU p95 ≤15 ms |
| **E0-23c**（W3–W4） | 合规审计：超时/断连/降级全程模型切换次数、边缘动作来源分布（cloud/cache/hold/latch/stop） | 合规审计报告 | 0 次模型切换；边缘 0 学习型动作；日志覆盖 100% |
| **E0-23d**（W4，条件性） | 若 E0-15 Q9/Q11 允许：同模型 edge-cloud 切分回放/小规模真机（RoboECC 思路） | 切分收益报告 | 若执行：加速 >1.5× 且进度不降；不通过则永久保留纯 CPU 网关形态 |
| **E0-24a**（W1，CPU） | 20 场景故障注入 + MCAP 确定性重放 + QoS 兼容 CI + 核心分发基准 | 故障注入矩阵 + 重放一致率 + 开销表 | H22：不变量违规 0；重放一致率 ≥99.5%；核心分发 p95 ≤5 ms；QoS 契约覆盖 100% |
| **E0-24b**（W4，条件性） | 若官方/机器人侧提供 ROS 2 接口：bridge 延迟与消息完整性基准 | ROS 2 bridge 报告 | p95 边界开销 ≤10 ms、契约内无静默丢消息；否则不引入 DDS |
| **E0-15 扩表**（D1） | G 轮 8 问 + 新增 Q9 边缘部署/Q10 API 传输语义/Q11 单模型边界/Q12 ROS 2 与日志接口 | 官方答复 + 合规清单 | 决定 I23 部署位置、切分与 I24 bridge 是否启用 |
| **首 slot 探针增项**（E0-6a 合并） | 单任务通道跑 API 语义探针（并发/超时/取消/响应头/迟到响应）、网络字段、任务 ID/温度字段 | 探针纪要 + 字段清单 | API 语义与字段有定论；I23 ingress 适配 |

### 5.2 门禁

- **H21（I23）**：E0-23a 不达标（400 ms 下 miss>5% 或断连灾难 >5%）→ ① horizon 先升级为 ActECC 式阶段依赖模型；② 若仍不达标且 E0-15 Q10 允许，增加边缘节点就近部署/多副本；③ 否则收回「缓存重放」只保留陈旧响应隔离与断连 hold（最小可用形态）。
- **H22（I24）**：E0-24a 不变量违规>0 或重放一致率<99.5% → **冻结新功能与 I21 v1 上线**，先修运行时契约；QoS 契约未覆盖的话题不得进真机 slot。
- **I5 v2 门禁**：回放中执行超过运动学可用范围的缓存动作次数=0；否则退回固定短 chunk。
- **I21/I22 既有门禁**沿用 G（H19/H20 及 H1–H18）；H12 pre-flight 增「API 语义探针」「QoS/生命周期契约校验」「网络故障矩阵冒烟」。

## 6. 资源、许可与时间表（增量 H）

| 项目 | 需求 | 说明 |
|---|---|---|
| 计算 | I23 边缘网关：纯 CPU（可按 lane 共享/独立，p95 ≤15 ms）；I24 进程内核心：零 GPU；回放/网络仿真在 CPU 沙盒；条件性切分实验仅在获准后用已有 GPU 或租小卡 | 不新增持续 GPU 成本；I22 保持零 GPU |
| 数据 | 复用 I20 录制、I10 回放片段、I19 产物、E0-21 干扰片段；网络故障矩阵由回放注入生成 | 无新采集；E0-21 片段可选做 I23 压力测试集 |
| 许可/合规 | 边缘节点为我方自部署服务；缓存/保持动作同 checkpoint；辅助感知与切分合规挂 E0-15 Q9/Q11；MCAP 录制与隐私（评测观测仅运行时使用，训练用途仍挂 E0-15 Q2） | 审计日志随 episode 保存 |
| 时间 | D1 E0-15 扩表 12 问 + I18 契约；D2 I20 schema + I24 契约规范 v0 + I23 ingress 薄壳；D3 I23 陈旧隔离 + I5 v2 horizon（回放沙盒）；D4–D5 E0-19 + E0-13；W1 E0-20 dry-run + E0-22 soak + E0-23a + E0-24a + I16 v2 + I17 v0；W2 E0-6a 首 slot（含 API 语义探针）+ E0-9 + E0-21a；W2–W3 E0-21b + I21 v0（挂 I23/I24）+ I1 v2 + I11 v2 + E0-23b；W3–W4 E0-23c + E0-23d（条件）+ E0-24b（条件）+ E0-21c + I21 v1（若过门禁） | 每步门禁见 §5；I21/I22 原时间表不变 |

## 7. 风险登记（增量 H）

| 风险 | 影响 | 应对 |
|---|---|---|
| 官方不允许边缘侧车/近场部署或认为缓存重放/安全保持属于模型行为 | I23 形态受限/合规争议 | E0-15 Q9–Q11 书面确认；默认形态=我方 API 入口代理（不碰机器人）；最坏退回纯客户端陈旧隔离（服务端无状态则只做响应端 epoch 过滤与 horizon 调整） |
| 缓存动作过期导致「更快但更错」 | 回放/真机成功率下降 | horizon 受运动学可用范围上界约束；mid-grasp/接触阶段强制短 chunk；E0-23a 门禁回退 ≤2 pt，否则关缓存只留断连 hold |
| 400 ms 抖动下仍错过 deadline | 掉分 | 提前刷新 + 延长缓存至运动学上限；必要时减少输入预处理（VLA-HWBench：CPU 预处理可占 39%）；E0-15 Q10 允许时增加多副本/就近入口 |
| 单模型边界误判（边缘辅助感知/切分/fallback） | 成绩取消级风险 | 边缘零学习动作；切分与辅助感知列为 E0-15 Q11 必须书面确认项；未确认不做 |
| DDS/ROS 2 过度设计引入延迟与复杂度 | 热路径变慢/交付延期 | 契约先在进程内实现；DDS 只做条件性 bridge；E0-24b 设 p95 门槛；core 分发 p95 ≤5 ms |
| 运行时契约维护成本挤压核心建模 | 交付风险 | 契约核心最小集先行（lifecycle+QoS+clock+watchdog），回放/可视化复用现成 rosbag2/Foxglove；不做全量 ROS 2 重写 |
| 事件风暴/非受控线程破坏因果链 | 误锁存/重复动作 | I24 静态优先级带 + 短回调 + 旁路线程显式非 executor + 因果链 id + E0-24a 20 场景故障注入 |
| 网络故障注入回放与官方网络域差距 | 结论外推失效 | 网络矩阵覆盖宽范围并报告参数；E0-23a 只用回放先筛，真机只通过单任务通道探针确认；正式 slot 保守默认开启防抖 |
| I23 与 I21/I8 同时 hold/latch 冲突 | 指令打架/卡死 | 优先级写死：`safety_event`(P0 hold/latch/stop) > I21 `re-ground`(P1) > 正常 chunk；latch 由 I17 持有并有释放条件；I24 生命周期保证无孤儿 latch |
| 日志体积/隐私（MCAP 含图像） | 存储/合规 | telemetry best-effort + 分片压缩 + 仅保留必要帧；保留期与训练用途挂 E0-15 Q2/Q12；默认只存运行时决策所需 |

## 8. 本轮押注（一句话）

**本轮最值得押注的创新点：I23「边缘-云动作流水线（ECAP）」——官方架构是平台远程调用我方 API，而公开方案把 ~1 s 调用当常数，没有处理 WAN 抖动、chunk 过期与在途陈旧响应这条覆盖全部 320 集的公共失分链；2026 年 RoboECC/ActECC/AsyncVLA/VLA-HWBench 已分别证明网络感知调度、运动学 chunk 可用范围、语义-反应解耦与预处理开销是真实杠杆，我们把它们拼成一个**纯 CPU 边缘网关 + 同一模型缓存重放 + 确定性 hold/latch/stop** 的合规形态（边缘绝不训练第二个动作模型），并用 I24「ROS 2 契约运行时」把生命周期、QoS、优先级、episode 时钟、看门狗与 MCAP 确定性重放固化为可验证契约，修掉 G 轮遗留的事件总线时序冲突。**
<!-- ARTIFACT:END -->
