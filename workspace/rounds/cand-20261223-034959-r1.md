# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：长期记忆 / 通信延迟）

> 检索日期：2026-12-23。目标赛事：Unitree **UniBot World Challenge（UniBot-V1，G1 桌面泛化操作）**。本轮基于 RAPID-SKILL v4（冻结线：12 项，P0=3 / P1=6 / P2=3；只换血/深化、不净增）。定位：**给 v4 补上“时间纵深”**——把已被 SSM 吸收的 P2 逐帧前端 PCG 收编、腾出槽位换血为 **I7 LTM（Long-Term Memory，跨 episode/跨会话长时经验记忆）**；同时把 P0 的 **I3 LSS 深化为 LSS-C（端到端通信/延迟契约）**。灵感词直接落到这两处：**长期记忆**→LTM，**通信延迟**→LSS-C；二者耦合为“记忆不在关键路径、延迟不污染记忆、迟到反馈按时间戳归因”。总清单仍 12 项不变。

## 一、本轮核实到的关键事实（相对 v4 的增量）

### 1.1 官方接口复验（检索 2026-12-23，https://github.com/unitreerobotics/unibot_submission ）

- 交互是 `get_action(obs)` 经网络（参考实现用 `websockets` + `msgpack`/NumPy）逐次调用；`metadata` 中 `obs_delta_indices` **既决定哪些观测键被发送、也决定每键的历史堆叠帧**；`image_resize` 让评测端在发送前把图像缩放到指定分辨率；`action_chunk_size = T_a` 决定每次返回的动作步数（固定于 metadata）。
- **通信流量与延迟的一部分是策略的设计变量**：相机原生 480×640×3 uint8，4 路相机单帧原始约 3.7MB；堆叠帧与新增观测键线性放大上行；缩小 `image_resize`、减少观测键、避免无谓堆叠可直接降流量。参考实现依赖中有 Pillow，但仓库未承诺传输压缩协议，因此按“无额外压缩”做保守预算。
- `reset()` 在每集开始时调用一次，语义是**清除 per-episode 状态**；`observation.language` 是单条字符串、无时间轴、无 task id；`obs_delta_indices` 的堆叠只是**帧级历史**，跨 episode 不保留。
- 评测：N 台机器人随机顺序，N 由主办方另行公布；端口必须从 8765 起精确连续 N 个；两种部署（每端口独立进程 / 共享模型 + 自行调度，要求并发与端口间状态隔离）。
- **§6 可信度条款**：评测会记录每步 `get_action` 的响应延迟及其波动、返回动作的统计规律，并可能随结果公示；要求延迟稳定、动作良构、无异常离群。→ 这使“通信延迟契约 + 动作统计规律”从工程细节升级为成绩可信度的一部分。

### 1.2 排行榜与 rubric 抽查

- 官方 leaderboard 于 2026-12-23 仍为 Coming Soon；继续**不引用任何榜单名次**。TabTabTab 31.6% 成功率 / 52.1 步骤分仍是团队自报（2026-12-18）。
- 本轮复抓 T16 `fold_towel/info.json`（检索 2026-12-23）：5×20 分 rubric（挥正→上下对折→抓左对折→抓右对折→放旁边）；human_1/human_4 注记均为“将叠完的毛巾翻开”——与 v4 表一致，且确认状态回滚是必须显式处理的事件。其余 31 个 info.json 的逐项核对表本轮未完成（诚实边界，列入下一轮资产 TODO）。

### 1.3 相关研究（本轮新检索，均为 preprint/论文，非本赛事官方证据）

- **长时/情景记忆方向**：RAEM（arXiv:2612.12668，2026-12）提出检索感知情景记忆 + hindsight credit assignment：按键帧语义索引检索、容量淘汰、用后续是否被检索到的回溯奖励学习写入/释放；另有 NativeMEM（2607.06678）、SnapAct（2612.03522）、MemBodied（2609.28256）、HERM-VLA（2612.14495）、S²Mem（2612.06133）、D&R（2610.00982）、RoboMemo（2612.14388）。**注意**：这些工作主要解决**单 episode 内长时程历史**（latent/keyframe/working memory），与本轮要做的**跨 episode/跨会话、可审计的结构化长期记忆**不同；但 RAEM 的“写入选择 + 延迟回溯归因”可借鉴。
- **通信/延迟感知服务与控制**：ActECC（2603.07949）分解边缘-云更新延迟、用运动学可用范围 + 网络感知的重规划请求调度减少流水线空洞与云调用；Armory（2608.00337）把多机器人共享 GPU 的动作块服务建模为 MDP，显式建模 **starvation（无可用动作步）**、异构反应性与 lookahead 调度，并报告对网络抖动较稳健；Feed the Hungriest Robot First（2612.03963）研究多机器人共享 Wi-Fi/边缘 GPU 的上传错峰与调度；CRC（2612.00984）用压缩潜变量 token + 小 VLA 在通信延迟下保持控制，并给出 Age of Information 与服务器占用模型；DASH（2611.11854）解耦异步 System 1/2；RAPAC-DP（2608.15924）、FutureRTC（2607.24008）、ACNet（2606.25985）、AnyH（2612.04360）处理延迟下动作块衔接/补偿。
- **对 UniBot-V1 的映射是设计推断**：这些结果来自其他基准/硬件/网络模型，本轮不把它们当成本赛事官方事实。

### 1.4 v4 继承事实摘要

32 任务 × 10 次 × 180s，五类泛化（位置/干扰物/背景/未见物体/人为干扰）；官方 33k 演示；4 相机 + 双臂 + EE + 夹爪 + 下肢 + language，无 task id；`action.pivot[7]` 共享；G1 约 2h 续航、快拆电池、单臂 5 DOF、双臂负载约 2–3kg；评测预约时段制 + 随机顺序；排行榜 Coming Soon。v4 的 P0 三件套 SKT/SPT/LSS、P1 六件（JSP/RFR/SSM/EPC/SUS/BIC）、P2 三件（PCG/EVA/ASA）与 SSM 定义沿用。

## 二、瓶颈再分析：为什么现在缺的是“时间纵深”

v4 已把“语义情境图（SSM）”补齐，但 SSM 是**episode 内工作记忆**：`reset()` 一清空，所有任务级经验归零。具体后果：

1. **跨 episode/会话不积累**：32 任务×10 次、随机顺序、预约时段制、换电重上电；同类失败（抓空、回滚、支撑漂移、人为翻开/拉开）会在不同轮重复出现，但模型每次从零开始。换电后的零位/相机/夹爪微漂移也无法被跨会话记忆利用。
2. **接口层历史堆叠不等于长期记忆**：`obs_delta_indices` 可把过去若干帧拼进观测，但每加一帧就是线性增加上行与序列长度，直接撞上通信延迟/带宽与延迟预算；而且跨 episode 仍丢失。真正需要的是**事件级压缩、可检索、带置信度的经验记忆**。
3. **v4 的 LSS 只把延迟当“推理服务延迟”**：官方接口的真正闭环延迟还包括上行/下行通信、序列化、N 端口共享后端的排队与批处理、观测键与 resize/堆叠选择、`T_a` 粒度，以及 §6 对延迟波动的公示。延迟不是单纯的“慢”，它会改变闭环：观测到达时已过期、动作块在通信期间变旧、共享后端饥饿、双臂协调与记忆检索都可能被拖入关键路径。
4. **两个灵感词的耦合**：长期记忆若放在 `get_action` 关键路径上，检索/写入会直接放大延迟与抖动；通信延迟若造成迟到反馈，按“到达顺序”做记忆归因会把功劳记到错误动作上；反之，长时记忆可以缓存高耗时技能参数/恢复策略，成为延迟下的缓冲。→ 方案必须同时给出**快路径延迟契约**与**慢路径记忆一致性**。

## 三、灵感词映射

### 3.1 「长期记忆」→ I7 LTM（换血进 P2 槽位）

- 四层记忆：**工作记忆** = SSM（episode 内、可 reset）；**情景记忆** $\mathcal{E}$ = 事件记录（指令嵌入、技能序列、SSM 谓词/状态、失败签名、恢复结果、耗时、机器人/启动会话 id、版本戳）；**语义记忆** $\mathcal{S}$ = 跨集聚合统计（各技能耗时分布、失败模式→恢复先验、物体/区域先验、人为回滚模式、标定残差）；**程序性记忆** $\mathcal{P}$ = 可参数化复用的修正量（抓取偏移、插入轨迹残差、技能参数预设、动作块修正项）。检索索引 $\mathcal{I}$。
- 写入：事件触发（失败签名/成功恢复/状态回滚/标定变化/完成 rubric 步），非每帧；容量上限 + 效用/新鲜度淘汰；版本与来源可审计。
- 巩固：离线或空闲窗口异步完成（不占 `get_action` 关键路径）；候选先进入隔离区，需 $n_{\min}$ 次一致验证才晋升为语义/程序性记忆；冲突则降级或保留多版本。
- 检索：指令嵌入 + 技能 token + SSM 状态/谓词 + 失败签名 + 机器人/会话命名空间 → top-k；**硬延迟预算**（如 p95 ≤ 5–10ms，超出即 fail-open 回退无记忆）；返回带置信度、年龄、来源的建议，只做 advisory/门控，不直接替代观测。
- 延迟反馈归因：用 episode_id + 单调时间戳 + `plan_generation`/`map_version`/`mem_version` 对齐；借鉴 RAEM 的 hindsight credit assignment，在后续结果/成功被确认后回溯提升其“有用性”，绝不以到达顺序归因；可审计重放。
- 作用域与合规：`LTM_SCOPE ∈ {off, session, persistent}`；`reset()` 只清 episode 工作态，明确不动持久记忆；默认按官方规则与主办方确认决定是否跨 episode 持久化；在线情景写入默认**端口内隔离**，共享只读语义先验离线构建；任何跨端口共享须有命名空间与审计。
- 离线资产：从 33k 官方演示 + 32 rubric + 人为干扰脚本，产出 `unibot_ltm_atlas`（事件签名、技能耗时、失败-恢复对、回滚谓词、标定残差先验）。

### 3.2 「通信延迟」→ I3 LSS 深化为 LSS-C（不改数量）

- **端到端延迟分解**：$L = L_{\text{up}}+L_{\text{de}}+L_{\text{pre}}+L_{\text{mem}}+L_{\text{inf}}+L_{\text{post}}+L_{\text{down}}$（区分我方可控/评测端/网络）；我方稳控服务时间并给出 p95/p99/抖动契约；用本地代理注入 netem 类延迟/抖动/丢包做测试，诚实标注服务端无法直接观测的段。
- **观测与动作接口层的流量工程**：`obs_delta_indices` 最小充分键集、必要的低帧率堆叠、`image_resize` 与精度权衡、`action_chunk_size` 与陈旧度的权衡；把历史职责交给 SSM/LTM 的压缩状态，而不是无限堆原始帧。
- **延迟感知调度**：参考 ActECC 的“可用执行范围 $\hat T_t$ + 估计更新时长 $\hat D_t$ + 安全余量 $m_t$”选择最晚可行请求时刻；参考 Armory 以 **starvation 率**与可执行时间/延迟为指标的多端口共享后端调度（EDF/Lookahead/公平队列，分端口状态隔离，动态批大小）；参考 CRC 的 AoI 视角，监控观测年龄与动作年龄。
- **延迟下的动作鲁棒性**：延迟增强训练/在线估计 + 基于运动学的状态前推/动作重索引 + 平滑（ASA）与异常裁剪；保证一次 `get_action` 的双臂动作同代同源同时间戳；超预算时进入**降级路径**（跳过可选记忆/重计算，返回安全、良构、平滑的动作，而非超时卡死）。
- **§6 可信度卫生**：固定形状、预分配缓冲、避免热路径 GC/同步 IO/日志、预热；输出动作统计规律稳定（无 NaN、无离群跳变、夹爪/双臂一致），并把“延迟稳定性 + 动作正则性”列为 SUS/EVA 的正式验收指标。
- **与 LTM 的契约**：所有记忆查询/写入在关键路径上的延迟计入总预算；记忆写队列异步；高延迟/拥塞时自动关闭 consolidation 与低优先级预取；检索读取带 `mem_version`，与 `map_version`/`plan_generation` 同步断言。

### 3.3 「长期记忆 × 通信延迟」→ 双平面架构

- **数据面（硬实时）**：obs → 最小预处理 → SSM 更新/查询 → 有界 LTM 检索（可 fail-open）→ 技能选择/EPC → 策略推理 → 后处理 → 返回；全程有 deadline 与降级。
- **记忆面（软实时/异步）**：事件写队列 → 巩固/去重/衰减 → 持久存储；在推理等待/执行空闲窗口 worker 化；延迟或拥塞时让路。
- **Age 一致性**：观测、SSM 节点、记忆条目都有年龄与新鲜度；旧记忆/旧观测不得触发不可逆动作；迟到反馈按时间戳归因；一切版本可审计。

## 四、对 v4 清单的修剪与深化

| v4 条目 | 本轮处理 | 理由 |
|---|---|---|
| I1 SKT / I2 SPT / I3 LSS（P0） | 冻结；**I3 深化为 LSS-C**（不新增模块） | P0 只吸收新需求；官方 §6 + websockets/msgpack + 多端口共享后端使延迟契约成为规则相关核心能力 |
| I6 SSM（P1） | 保留；**收编 PCG**（逐帧规范化/回退并入 SSM 前端） | v4 中 PCG 已缩为 SSM 前端；合并不同步净增，腾出 P2 槽位 |
| I7 PCG（P2） | **换血 → I7 LTM（P2）** | 长期记忆当前缺失且与 32×10、预约时段、换电、人为回滚直接相关 |
| I4 JSP / I5 RFR / I10 EPC / I11 SUS / I12 BIC（P1） | 保留，接 LSS-C/LTM 接口；I11 增加网络注入与记忆存储 soak | 不新增项，只深化 |
| I8 EVA / I9 ASA（P2） | 保留；EVA 增 LTM/延迟/延迟反馈指标；ASA 支撑 §6 动作正则性 | — |
| **冻结线** | 仍 12 项：P0=3（SKT/SPT/LSS）、P1=6（JSP/RFR/SSM/EPC/SUS/BIC）、P2=3（LTM/EVA/ASA） | 只换血/深化，不净增 |

## 五、创新点清单（摘要）

- I1 SKT（P0）不变；技能参数可引用 LTM 程序性记忆条目。
- I2 SPT（P0）不变；把回滚/失败事件作为 LTM 写入源。
- I3 LSS（P0）**LSS-C**：端到端延迟分解与 p95/p99/抖动契约 + 流量工程 + 多端口延迟感知调度 + AoI/饥饿监控 + 降级 + §6 正则性。
- I7 LTM（P2，换血）：四层记忆、事件触发写入+异步巩固、延迟有界检索、版本化/作用域隔离、延迟反馈回溯归因。
- I4 JSP / I5 RFR / I6 SSM / I10 EPC / I11 SUS / I12 BIC / I8 EVA / I9 ASA 沿用并接接口。

## 六、本轮一句话下注

**押注：把「长期记忆」与「通信延迟」分别做成慢路径的可审计记忆层（I7 LTM，跨 episode/会话、延迟有界、迟到反馈按时间戳归因）与快路径的端到端延迟契约（I3 LSS-C，含流量工程、多端口调度、AoI/饥饿与 §6 正则性）；PCG 已被 SSM 吸收，正好换出槽位，清单仍 12 项、几乎纯软件，可先用 33k 演示离线构建记忆图谱、再用网络注入与回放验证。**

**最大风险一句话**：若 LTM 在官方评测中越界跨 episode 保留脏状态或检索/写入拖入关键路径，就会同时破坏 `reset()` 隔离、可复现性与 §6 的延迟/动作统计可信度，因此必须默认零记忆快路径、作用域开关、保守门控与延迟 fail-open。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# RAPID-SKILL v5: 长时记忆 · 端到端延迟契约 · 技能中心的 UniBot-V1 通用操作方案

> 日期：2026-12-23。基于 v4（2026-12-23）：P0 三件套 SKT/SPT/LSS 冻结；I3 LSS 深化为 **LSS-C（端到端通信/延迟契约）**，不新增模块；I7 由 PCG 换血为 **I7 LTM（Long-Term Memory，跨 episode/跨会话长时经验记忆）**，PCG 的逐帧规范化与回退并入 SSM 前端；其余 I1/I2/I4/I5/I6/I8/I9/I10/I11/I12 保留并接入新接口。清单仍 12 项（P0=3，P1=6，P2=3）。灵感词：**长期记忆 / 通信延迟**。外部事实以本轮 2026-12-23 复核来源为准；所有设计收益与阈值均为待验证假设并显式标注。

## 0. 本轮更新摘要（v4 → v5）

| 维度 | v4 | v5（本轮） | 依据/说明 |
|---|---|---|---|
| 长时记忆 | 无；SSM 每集 `reset()` 清空；接口仅支持 `obs_delta_indices` 帧级堆叠 | **I7 LTM**：四层记忆（工作=SSM / 情景 / 语义 / 程序性），事件触发写、异步巩固、有界延迟检索、版本化与作用域隔离、迟到反馈回溯归因 | 官方接口 `reset()` 语义（2026-12-23）；32×10、随机顺序、预约时段、换电与人为回滚（v4 §1） |
| 延迟模型 | LSS 以推理/缓存/投机/deadline 为主 | **I3 LSS-C**：端到端延迟分解 + p95/p99/抖动契约 + 流量工程（观测键/堆叠/resize/$T_a$）+ 多端口共享后端延迟感知调度 + AoI/饥饿 + 降级 | 官方 repo：websockets+msgpack、metadata 流量杠杆、N 端口共享后端；§6 记录延迟及波动并可能公示 |
| 记忆与延迟耦合 | 未定义 | **双平面**：数据面硬实时（记忆可 fail-open），记忆面软实时异步；`mem_version`/`map_version`/`plan_generation` 同步断言；迟到结果按时间戳归因 | 本轮核心设计推断，需实验验证 |
| 清单换血 | I7 PCG（P2） | **I7 = LTM（P2）**；PCG 并入 SSM 前端 | 遵守冻结线：12 项不净增，只换血/深化 |
| 人为干扰 | SSM 语义状态回归检测 | 回滚/失败事件成为 LTM 写入源；LTM 检索历史恢复模式（advisory 门控） | T16 info.json 2026-12-23 复验：human 翻开毛巾 |
| 总清单 | 12 项 | **12 项不变**：P0=3（SKT/SPT/LSS-C），P1=6（JSP/RFR/SSM/EPC/SUS/BIC），P2=3（LTM/EVA/ASA） | 冻结线继续有效 |

**一句话**：v5 不推倒 v4 的语义情境图骨架，而是给它加上**时间纵深**——把跨 episode/跨会话的经验压缩进一个有延迟上界的慢路径记忆层，同时把网络、序列化、多端口排队与记忆访问统一进快路径的端到端延迟契约。

## 1. 赛事、接口与约束（本轮复核与 v4 继承）

### 1.1 任务与评测（继承 v4，排行榜状态复核）

- UniBot-V1：**32 项真实世界桌面操作任务（抓取、放置、双手协调）**；每任务 10 次 × 180s，覆盖 5 类泛化（位置、干扰物、背景、未见物体、人为干扰）；排名按平均成功率（首要）与步骤分（次要）。
- 官方 leaderboard 于 **2026-12-23** 抓取仍显示 **Coming Soon**；不引用任何榜单名次。TabTabTab 31.6% 成功率 / 52.1 步骤分仅为团队自报（2026-12-18，二手引用）。
- 官方数据集：32k 演示 / 约 33,276 episodes / 169h，LeRobot v3，Apache-2.0（Kinetic Blocks 2026-06；沿用 v4 已核）。

### 1.2 官方提交接口（本轮复验，https://github.com/unitreerobotics/unibot_submission ，检索 2026-12-23）

| 项 | 规范 | 对 LSS-C / LTM 的含义 |
|---|---|---|
| 交互方式 | 策略类暴露 `metadata`、`get_action(obs)`、`reset()`；参考 `PolicyService` 通过 `websockets` + `msgpack`/NumPy 提供服务 | 网络与序列化在闭环内；服务端处理时间与稳定性可测、可优化；无法假定客户端压缩 |
| `metadata.obs_delta_indices` | 决定**发送哪些观测键**与每键**历史堆叠偏移**（旧→新）；缺帧用首帧填充 | 流量与延迟的策略变量；堆叠帧线性放大 payload；不能替代跨 episode LTM |
| `metadata.image_resize` | 评测端在发送前按 `[H,W]` resize（`cv2.resize`） | 降上行与解码成本；需与感知精度做权衡消融 |
| `metadata.action_chunk_size` | 固定 $T_a \ge 1$，`get_action` 每次返回双臂同步 $T_a$ 步 | $T_a$ 是**往返频率与陈旧度**的折中；一次返回双臂同源计划 |
| `reset()` | 每 episode 开始调用一次，清除 per-episode 状态 | SSM 属 episode 工作记忆；LTM 必须显式与 episode 状态隔离，并有作用域模式 |
| `observation.language` | 单条 str，无时间轴，无 task id | LTM 以指令嵌入 + 状态/技能上下文检索，不能依赖 task id |
| 观测清单 | 4 相机 480×640×3 uint8；双臂关节 [7]×2；双臂 EE 位姿 [6]×2；双夹爪 [1]×2；lower_body[15]；language | 4 相机单帧原始约 $4\times480\times640\times3\approx3.69$MB（未压缩保守估计）；堆叠/多键线性放大 |
| 动作清单 | `meta.token`（每步校验）；shared：双夹爪[1]、`action.pivot[7]`；joint 或 ee 二选一 | `pivot[7]` 是工作空间补偿；双臂动作必须同代同源 |
| 部署与端口 | N 由主办方公布、随机顺序；端口从 8765 起精确 N 个；两种部署：每端口独立进程 / 共享模型+自行调度（需并发+端口状态隔离） | 共享后端必须延迟感知调度、防饥饿、端口隔离；LTM 在线写入默认端口隔离 |
| §6 可信度 | 记录每步响应延迟及波动、返回动作统计规律，可能随成绩公示；要求延迟稳定、动作良构、无异常离群 | 延迟稳定性 + 动作正则性成为正式验收指标；需要 p95/p99/抖动与动作良构断言 |

### 1.3 Rubric 抽查（本轮复验 T16）

- `https://unibot.unitree.com/tasks_v2/fold_towel/info.json`（检索 2026-12-23）：T16 `fold_towel` Hard，5×20 分：挥正毛巾→上下对折→抓左对折→抓右对折→放旁边；`generalization.human_1_note` 与 `human_4_note` 均为“将叠完的毛巾翻开”。与 v4 表一致。
- 其余 31 个 `info.json` 的逐项核对表本轮未重抓（诚实边界；下一步资产任务）。

### 1.4 相关研究（本轮检索；均为外部论文，非本赛事官方结论）

- **记忆**：RAEM（arXiv:2612.12668，2026-12-08，AAAI-27）——检索感知情景记忆（关键帧语义索引、容量淘汰）+ hindsight credit assignment（用后续检索/成功回溯学习写入/释放）；NativeMEM（2607.06678）、SnapAct（2612.03522）、MemBodied（2609.28256）、HERM-VLA（2612.14495）、S²Mem（2612.06133）、D&R（2610.00982）、RoboMemo（2612.14388）主要面向**单 episode 内长时程历史**的 VLA 记忆，可作为“快照/事件表示”参考，但不覆盖跨 episode/跨会话的竞赛级经验沉淀。
- **通信延迟与服务**：ActECC（2603.07949，2026）——分解边缘-云延迟，运动学估计动作块可用范围 $\hat T_t$ + 网络感知重规划调度 $w^\star_t=\max\{w:w+\hat D_t+m_t\le \hat T_t\}$；Armory（2608.00337）——多机器人共享 GPU 的动作块服务 MDP，starvation 指标、异构反应性、lookahead 调度，网络抖动实验下 starvation/吞吐近乎平稳；Feed the Hungriest Robot First（2612.03963）——共享 Wi-Fi/边缘 GPU 的错峰上传与信道感知调度；CRC（2612.00984）——云侧 VLM 压缩潜变量 token + 端侧小 VLA，显式使用 Age of Information 与服务器占用；DASH（2611.11854）——解耦异步 System 1/2 与 LCM 通信；RAPAC-DP（2608.15924）、FutureRTC（2607.24008）、ACNet（2606.25985）、AnyH（2612.04360）——延迟下动作块衔接/补偿。
- 这些工作支撑“延迟必须显式建模、动作块调度/补偿有效、AoI/饥饿可作为一等指标”，但其网络模型、硬件与基准与 UniBot-V1 不同；本方案对 UniBot-V1 的映射是**设计推断**。

### 1.5 继承的本体与运行约束（v4 §1.2–1.4）

G1 约 2h 续航、快拆电池、单臂 5 DOF（标准版无腕）、负载约 2–3kg、臂展 0.45m、腰部 1 DOF；换电=重上电，零位/相机/夹爪可能微漂移；评测预约时段制 → 多次会话、长会话稳定性与跨会话记忆均相关。每 episode 180s；服务目标 ≤1 GPU/机器人；无标定/外参漂移不得被假定。

## 2. 问题重述、直觉与可检验假设

### 2.1 直觉

- **长期记忆**：一个参赛模型要在 32 个任务上各跑 10 次、跨多次预约时段、经历换电，但 v4 的“世界状态”每集清零。人会在重复任务中记住“这类失败怎么救、这台机器人换电后偏了多少、这个任务的步骤通常耗时多久、人手常从哪边把毛巾翻开”；模型也应有一个**可审计、可遗忘、延迟有界的经验层**，而不是把原始帧无限堆进观测。
- **通信延迟**：评测不是本地函数调用，而是“评测端采 obs → 网络 → 策略 → 网络 → 执行”的闭环。延迟不仅让响应变慢，还让观测变旧、动作块变旧、共享后端的另一个端口抢走 GPU、§6 的延迟波动与动作统计成为可信度风险。因此必须把延迟当成与成功率并列的一等约束：**可观测、分预算、可调度、可降级**。
- **二者的交叉**：记忆若进入关键路径会制造延迟与抖动；记忆若用到达顺序归因会被迟到反馈污染；网络/多端口拥塞时写记忆会雪上加霜。正确架构是**快路径零/有界记忆 + 慢路径异步记忆**，并用版本与时间戳保证两者不互相污染。

### 2.2 可检验假设（本轮）

- **H1（LTM 效用）**：在跨 episode/会话的重复任务与人为干扰场景中，启用 LTM（以 session 作用域为主）相对 v4（无 LTM）提升成功率/步骤分与恢复成功率；对未见任务不出现 >1pp 的显著负迁移。
- **H2（延迟契约）**：LSS-C 在名义条件下成功率不劣于 v4 LSS；在代理注入延迟/抖动/丢包下，服务 p95/p99 与动作年龄满足预算，starvation/超时率显著下降，成功率下降 ≤2pp（相对同条件 v4）。
- **H3（耦合安全）**：记忆查询/写入不进入硬 deadline 关键路径：记忆查询 p95 ≤10ms、超时 fail-open；异步巩固不造成 `get_action` p95 漂移；`mem_version/map_version/plan_generation` 不一致率为 0（或触发降级）；迟到反馈归因错误率显著低于按到达顺序归因。
- **H4（合规与统计卫生）**：`reset()` 后 episode 状态隔离测试全通过；跨端口状态/记忆零泄漏；LTM 容量与 RSS 有界可回收；动作良构（无 NaN、形状/类型正确、离群跳变率在阈值内）与延迟稳定性（8h soak p95 漂移 ≤预算）通过。

## 3. 系统总览（v5）

```
评测端 ── websockets/msgpack(obs) ──► [每端口网关/隔离]
                                          │
                   ┌──────────────────────┴──────────────────────┐
                   │            LSS-C 快路径（硬 deadline）        │
                   │  obs 最小配置/反序列化 → 预处理（PCG 并入 SSM 前端）
                   │  → SSM 工作记忆(episode) ──► LTM 有界检索(可 fail-open)
                   │  → SKT/SPT/EPC/BIC 选择 ──► 策略/技能动作块
                   │  → ASA 后处理/正则化 → 延迟鲁棒补偿 → 返回动作块
                   └──────────────────────┬──────────────────────┘
                                          │ 事件/结果（时间戳+版本）
                   ┌──────────────────────▼──────────────────────┐
                   │        LTM 记忆面（软实时/异步，端口命名空间）  │
                   │  事件队列 → 去重/隔离区 → 巩固 → 情景/语义/程序性
                   │  持久存储（可审计、可回放、容量/衰减/版本）      │
                   └──────────────────────┬──────────────────────┘
                                          │ 指标/断言
                   [SUS：soak/网络注入/内存与存储/§6 正则性]  [EVA：离线+配对评测]
```

## 4. I3 LSS-C：端到端通信/延迟契约（P0，深化，不新增模块）

### 4.1 动机与差异

- v4 LSS 已覆盖技能级缓存、投机、级联、deadline 与共享后端批处理；但官方 `get_action` 走网络、obs 含 4 相机且可由 `obs_delta_indices/image_resize` 改变 payload、N 端口可共享一个后端、§6 明确把响应延迟波动与动作统计规律纳入可信度。仅优化推理延迟不足以覆盖端到端闭环。
- 与常见 serving 的差异：机器人服务的延迟直接改变闭环语义（观测/动作年龄、动作块陈旧、双臂协调、记忆读取），不只是 QoE 指标；v5 需要**延迟预算在快路径各阶段可执行地切分，并可与记忆层隔离**。

| 方案 | 延迟视角 | 动作陈旧 | 多端口 | 记忆交互 | 结果 |
|---|---|---|---|---|---|
| v4 LSS | 推理/缓存/deadline | 隐式 | 共享后端批处理 | 未定义 | 缺网络/接口层预算与饥饿/年龄指标 |
| 通用 LLM serving | 吞吐/尾延迟 SLO | 无物理闭环 | 连续批处理 | 外部 | 不建模延迟对成功率的影响 |
| **LSS-C（本项）** | 端到端分解 + p95/p99/抖动契约 + AoI | 显式动作年龄 + 可用视野 + 运动学前推补偿 | 端口隔离 + 延迟感知调度 + 饥饿监控 | 记忆查询硬上界 + 异步写 + 版本断言 | 把通信与记忆都纳入闭环约束 |

### 4.2 严谨定义

**端到端延迟分解**。对第 $t$ 次 `get_action` 调用，定义
$$L_t = L^{\text{up}}_t + L^{\text{de}}_t + L^{\text{pre}}_t + L^{\text{mem}}_t + L^{\text{inf}}_t + L^{\text{post}}_t + L^{\text{down}}_t,$$
其中服务端可直接测量 $S_t = L^{\text{de}}_t + L^{\text{pre}}_t + L^{\text{mem}}_t + L^{\text{inf}}_t + L^{\text{post}}_t$（以收到 websocket 帧到发出响应帧的单调时钟差计）；$L^{\text{up}}/L^{\text{down}}$ 依赖网络与评测端，需在本地测试台用代理/`tc netem` 注入并在测试报告中单独标注“服务端不可直接观测”。

**观测与动作年龄（AoI 视角）**。设观测捕获时刻为 $\tau_t^{\text{obs}}$，策略收到/处理时刻为 $t$，返回的第 $j$ 个动作在评测端执行时刻为 $\tau_{t,j}^{\text{exec}}$，则
$$\text{Age}^{\text{obs}}_t = t-\tau_t^{\text{obs}},\qquad
\text{Age}^{\text{act}}_{t,j} = \tau_{t,j}^{\text{exec}}-\tau_t^{\text{obs}}.$$
在无客户端时间戳时，服务端用“接收间隔—处理时间差”估计消费速率并记录 $S_t$；本地 harness 提供真实 $Age$ 用于校准。定义**截止要求** $P(\text{Age}^{\text{act}}_{t,j} > D_{\text{age}})\le \epsilon_{\text{age}}$。

**可用动作视野与调度**（借鉴 ActECC，用于内部/共享后端请求排序）。由运动学与标定容差估计当前动作块剩余可用时长 $\hat T_t$，由近期延迟分位数估计下一次更新完成时长 $\hat D_t$（含排队+推理+序列化），安全余量 $m_t\ge0$：
$$w_t^\star = \max\{w\ge0: w+\hat D_t+m_t \le \hat T_t\}.$$
在官方接口下评测端控制调用时刻、$T_a$ 为 metadata 固定值，因此 $w^\star_t$ 用于**共享后端内部的请求排序与批处理决策**（以及本地 harness/自研调度模式下的重规划）；不能假定策略可主动改变评测端调用节拍。

**多端口共享后端**。设端口 $j=1..N$ 有执行状态镜像（在途 chunk、已执行步、估计响应/网络延迟）。以可执行控制步数/时间为奖励、以批大小带来的推理延迟为代价，选择批次 $B_k$；定义饥饿率
$$\text{Starv}_j = \frac{\#\{\text{控制步无可用/已过期动作}\}}{\#\{\text{控制步}\}},$$
以及加权系统可执行时间 $R(B_k)=\sum_j w_j \Delta i_j(s_k,B_k)$。可用 EDF 作为基线、以小深度 lookahead 改善异构响应需求（借鉴 Armory），但**任何调度都不得把等待中的端口挤到 deadline 之外**；权重按任务动力学/预期 $T_a$ 与 `SPT` 进度调整。

**延迟契约（自设目标，S0 校准）**。定义服务端分位数 $q_{0.95}(S), q_{0.99}(S)$、抖动 $J = q_{0.95}(S)-q_{0.5}(S)$、滑窗漂移 $\Delta_{p95}(W)=|q_{0.95}(S_{[t-W,t]})-q_{0.95}(S_{\text{ref}})|$；目标示例（假设，按实测调整）：
- 服务端 $q_{0.95}(S)\le 250$ms、$q_{0.99}(S)\le 500$ms、$J\le 150$ms（含预/后处理；不含不可控网络与评测端执行）；
- 记忆查询在快路径 $q_{0.95}(L^{\text{mem}})\le 10$ms，超时立即返回无记忆（fail-open）；
- 8h soak 内 $\Delta_{p95}(W)\le 20\%$ 且 RSS/显存无单调增长；超限则重启 worker/降级并告警；
- §6 动作正则性：NaN/Inf=0、形状/类型 100% 合法、动作一阶差分极值/离群率在标定阈值内、双臂同步切片版本一致率 100%。

**降级状态机**。`NORMAL → DEGRADED → SEVERE`：DEGRADED 关闭 LTM 写/巩固与非必要日志、降低可选更新频率、缩小批等待；SEVERE（deadline 将破）只保留最小路径（跳过 LTM 检索与重计算，返回经延迟鲁棒补偿的保守/平滑动作块），并记录事件；不得超时卡死、不得返回格式异常的块。

### 4.3 流量工程与接口配置（离线标定）

| 旋钮 | 作用 | 风险/权衡 | 本轮方案 |
|---|---|---|---|
| `obs_delta_indices` 观测键 | 只发必要键；未声明不发 | 少键可能缺状态 | 保留感知/本体关键键；逐键消融；语言 [0] |
| 历史堆叠帧数 | 提供帧级历史 | payload/序列长度线性增加 | 仅保留短窗（如 1–2 帧）或由 SSM 状态承接；消融验证 |
| `image_resize` | 上/下行与解码成本降低 | 小物体/精细操作感知下降 | 候选如 240×320 / 192×256；按任务族与成功率-延迟曲线选型；离线+配对评测 |
| `action_chunk_size` $T_a$ | 降低调用频率/网络往返 | 策略陈旧度、反应性下降 | 候选 {4,8,16} 配对测试；训练含延迟增强；共享后端按 $T_a$ 估饥饿 |
| 传输/编码 | msgpack-NumPy；不假设压缩 | 大数组序列化开销 | 预分配/零拷贝、固定 dtype 与形状、最小副本；热路径不 JSON 化 |
| 共享部署 | 省显存 | 并发排队、互相拖慢 | 每端口独立状态 + 固定/动态批 + 延迟感知调度；压测决定 N 端口策略 |

> 说明：`metadata` 是提交期固定配置，本表是**离线设计/消融变量**；运行时不能动态改写。

### 4.4 延迟鲁棒动作与 §6 卫生

- **延迟增强训练**：在 S2/S4 中对训练样本注入随机观测年龄 $\Delta\in[0,\Delta_{\max}]$（参考 CRC/ACNet/RAPAC-DP 的延迟条件化思想，但采用轻量适配头/动作后缀条件，不重训大骨干）：给定旧观测的 latent/最近已执行动作片段与当前 proprio，预测当前可执行动作块；对双臂同时施加，保持同源。
- **推理时补偿**：用运动学（关节/EE/pivot）在等待期间前推状态；对返回块的起始若干步做基于年龄的修正/裁剪策略（在接口允许的返回块内，通过年龄感知策略生成，而非执行端跳步）；双臂与 `action.pivot` 同步补偿；若年龄超阈值，切换 SEVERE 保守动作。
- **ASA 与正则性**：对最终动作做有限幅值、平滑/抖动惩罚与形状校验；检测并抑制离群（避免 §6 统计异常）；禁止在热路径做随机分支/未初始化缓冲；输出逐块确定性可复现（记录种子与版本）。
- **可观测性**：每阶段单调计时、滑窗直方图（p50/p95/p99）、抖动、请求间隔、估计执行/饥饿、批大小、RSS/GPU 显存、记忆查询命中/超时；日志异步落盘且限速。

### 4.5 伪代码（服务端关键路径）

```python
class DeadlineAwareService:
    def get_action(self, obs):
        t0 = monotonic()
        # 0) 端口隔离与 episode 生命周期
        assert self.state.reset_done_for(obs.episode_ctx)
        # 1) 轻量反序列化/预处理（固定形状）
        pre = self.minimal_preprocess(obs)
        t_pre = monotonic()

        # 2) 记忆查询在严格预算内（fail-open）
        mem = self.ltm.query_bounded(
            q=self.make_query(obs, pre),
            budget_ms=self.cfg.mem_budget_ms,      # e.g., 10ms p95
            scope=self.cfg.ltm_scope,              # off | session | persistent
        )                                           # returns hits or empty on timeout
        t_mem = monotonic()

        # 3) 工作记忆/SSM（episode）与技能选择
        state = self.ssm.update(pre, obs, mem)      # PCG 已并入前端
        skill = self.selector.choose(state, obs.language, mem)
        plan_gen = self.next_plan_generation()

        # 4) 策略推理（deadline 感知；共享后端由调度器批处理）
        age_est = estimate_age(obs, t0)             # 服务端可观测量 + 校准
        chunk = self.policy.act(state, skill, plan_gen, age_est,
                                deadline=self.deadline_for(obs, t0))
        t_inf = monotonic()

        # 5) 后处理：延迟鲁棒补偿 + ASA + 形状/正则性校验 + 原子双臂块
        chunk = self.asa_regularize(self.delay_compensate(chunk, age_est))
        assert chunk.both_arms_same_generation(plan_gen)
        out = self.attach_shared(chunk, token=self.token)  # pivot, grippers, meta.token
        validate_schema_and_finite(out)

        t1 = monotonic()
        self.metrics.record(port=self.port_id, t_pre=t_pre-t0,
                            t_mem=t_mem-t_pre, t_inf=t_inf-t_mem,
                            total=t1-t0, age=age_est,
                            degraded=self.mode)
        # 6) 异步事件写入（不阻塞返回）
        self.ltm.enqueue_event(state, skill, chunk, out, timestamps=(t0,t1))
        return out

    def reset(self, episode_id, robot_id, boot_id):
        # 仅清 episode 层；持久记忆按 scope/规则保留，且做隔离断言
        self.ssm.reset(episode_id)
        self.policy.reset_episode()
        self.state.assert_clean(episode_id=episode_id, robot_id=robot_id,
                                boot_id=boot_id)
        self.expectation_versions += 1
```

### 4.6 与既有模块接口

- **SSM**：接收预处理观测；对外提供带年龄/不确定度的查询；`map_version` 与 `plan_generation` 一并附在返回动作块的内部元数据中；PCG 规范化/回退并入 SSM 前端，不再独立成项。
- **SPT**：进度/终止/回滚输出用于延迟降级时的动作保守选择；时间戳与版本写入事件。
- **LTM**：`query_bounded` 必须在预算内；超时/不可用返回空；写入异步。
- **EPC**：把服务等待/降级导致的停滞计入 ATR（active-time ratio）与配速重算；保持原有任务级配速。
- **BIC**：延迟补偿保持双臂同步切片；`plan_generation_gap==0` 与 `map_version_gap==0` 断言；`pivot[7]` 同块生成。
- **SUS**：把延迟注入、共享后端压测、p95 漂移、内存/存储、§6 正则性纳入 soak/BRS。
- **EVA**：延迟/抖动/starvation/AoI/正则性指标与配对协议。

### 4.7 可行性、资源与步骤

- 可行性：高。主要通过配置（观测键/resize/$T_a$）、服务端异步化/预分配、延迟感知调度、轻量延迟条件化与 ASA 正则性实现，不依赖大模型重训；外部文献（ActECC/Armory/CRC/DASH）证明路线可行，但需在官方接口与 G1 场景实测。
- 资源：沿用 v4 推理 GPU 预算；增设本地网络注入测试台（代理/`tc netem`）、压测机器与延迟画像；轻量延迟适配头训练为可选小成本（<1% 训练量，假设）。
- 步骤：S0 延迟画像与 payload 配置扫描 → 服务端异步/预分配/调度原型 → 延迟增强/补偿轻量适配 → 多端口共享后端压测与网络注入 → §6 正则性与 soak → 接入 EVA 配对评测。

### 4.8 风险与缓解

| 风险 | 表现 | 缓解 |
|---|---|---|
| 延迟预算误设 | 过度追求低延迟导致精度下降/频繁降级 | S0/S1 用成功率-延迟帕累托标定；降级只在 deadline 逼近时触发 |
| 共享后端互相拖慢 | 端口饥饿、批等待放大延迟 | 端口隔离 + 延迟感知调度 + 批大小上限 + 压测；必要时退回每端口独立进程 |
| 观测减配损失精度 | 小物体/精细操作失败 | `image_resize`/键/堆叠逐项消融；任务族自适应配置（离线分析，metadata 固定） |
| 延迟补偿失配 | 年龄估计不准、动作错位 | 标定年龄估计误差；超阈值回退保守动作；双臂/EE/pivot 同步补偿并断言 |
| §6 动作统计异常 | 抖动/离群/NaN 被公示 | ASA 正则化 + 形状/有限性/幅度检查 + 热路径无随机/无 GC；CI 断言 |
| 评测端/网络不可控 | 服务端无法观察全程 | 本地 harness 注入校准；报告中区分可控/不可控；只对可控段承诺 |

### 4.9 Kill criteria

1. 名义条件下 LSS-C 使成功率下降 >2pp 或步骤分下降 >3 分 → 回退 v4 LSS，只保留观测性/正则性修复；
2. 注入典型网络延迟/抖动（如 50–150ms 中位、高抖动）下，成功率相对 v4 下降 >4pp 或 deadline 违约率 >5% → 收缩调度/批处理策略或改每端口独立部署；
3. 记忆查询 p95 超 10ms 或导致 `get_action` p95 漂移 >20% → 从快路径移除记忆（仅异步/离线）；
4. 8h soak p95 漂移 >20% 或有单调内存/显存增长 → 未达验收，不进入完整评测。

## 5. I7 LTM：Long-Term Memory（P2，本轮换血核心）

### 5.1 动机

- 官方 `reset()` 每集清空 per-episode 状态；SSM 是工作记忆，无法沉淀 32 任务 × 10 次、跨随机顺序与预约时段、跨换电会话的经验。
- 接口自带的历史只到观测帧堆叠（且放大流量/延迟），无法表达“事件级、可校验、带置信度、可回溯归因”的经验（失败签名→恢复、标定残差、耗时先验、人为回滚模式）。
- v4 冻结线要求不净增：PCG 已并入 SSM 前端（v4 中职责为逐帧规范化与回退），将其槽位换血为 LTM。

### 5.2 差异（与相关方案）

| 方案 | 记忆范围 | 表示/内容 | 写入/淘汰 | 延迟预算 | 适用 |
|---|---|---|---|---|---|
| `obs_delta_indices` 帧堆叠 | 单 episode 帧历史 | 原始观测堆叠 | 评测端固定窗口 | 线性增加 payload | 短时视觉上下文 |
| VLA latent/keyframe memory（NativeMEM/SnapAct/MemBodied/HERM-VLA/S²Mem/D&R/RoboMemo） | 主要单 episode 长时程 | latent/keyframe/工作状态 | 学习式压缩/容量 | 推理内开销 | 长时程任务内历史 |
| RAEM | 单任务/长时程情景 | 关键帧 + 语义索引 | RL 写入/释放 + 容量 | 检索开销 | 长时程基准 |
| SSM（v4） | episode 内语义图 | 对象/部件/区域/关系/谓词 | 每集 reset | <20ms 更新 | 本集状态推理 |
| **LTM（本项）** | **跨 episode/跨会话（可配置作用域）** | **结构化事件：情景/语义/程序性 + 版本/来源** | **事件触发写 + 隔离区晋升 + 效用/衰减/容量淘汰** | **快路径检索 p95≤10ms，fail-open；巩固异步** | **UniBot 多轮/多会话经验沉淀** |

### 5.3 严谨定义

**记忆系统**：$\mathcal{L} = (\mathcal{E}, \mathcal{S}, \mathcal{P}, \mathcal{I})$，其中 $\mathcal{E}$ 为情景记录集合、$\mathcal{S}$ 为语义聚合、$\mathcal{P}$ 为程序性参数/修正、$\mathcal{I}$ 为检索索引；所有存储均带命名空间
$$\text{ns} = (\text{robot\_id}, \text{boot/session\_id}, \text{port\_id}, \text{skill\_scope})$$
与版本 $\nu$。

**情景记录**（事件级，非逐帧）：
$$m = (k,\; x,\; y,\; \text{meta},\; \tau,\; \nu,\; u),$$
其中
- 键 $k$：指令嵌入 $e_\ell$ + 技能 token $s$ + 状态/谓词向量 $q_{\text{SSM}}$ + 失败签名 $f$（例如 `rollback:folded→unfolded`、`grasp_miss`、`support_drift`、`calib_residual`） + 可选对象/部件/区域 ref；
- 上下文 $x$：技能参数/阶段、`plan_generation`、`map_version`、`mem_version`、机器人/启动会话 id；
- 结果 $y$：rubric 步进展/成功/失败、恢复是否成功、动作残差/参数修正、耗时 $\Delta t$；
- 元数据 $\text{meta}$：来源（offline prior / online event / human intervention indicator? 仅可见状态变化）、时间戳、作用域、可审计 id；
- 时间 $\tau$、版本 $\nu$、效用/置信权重 $u\in[0,1]$。

**写入算子**（事件触发，限速，异步入队）：
$$\mathcal{L}_{t+1} = \operatorname{Decay}\circ\operatorname{Evict}\circ\operatorname{Write}(\mathcal{L}_t, \text{evt}_t).$$
写入触发仅限：阶段/子目标完成或失败、SSM 检测到状态回归（folded→unfolded、zipped→open、contained→out、moved）、SPT 检测到停滞/恢复结果、RFR 故障分类、换电/重连后的标定残差变化、技能耗时显著偏离先验。每帧观测**不**写入；原始图像默认不持久化（可选仅存哈希/短命嵌入，受隐私与容量限制）。

**巩固算子**（异步、空闲/低负载；不占快路径）：
$$\text{episodic} \xrightarrow[\text{一致性}\ge n_{\min},\ \text{校验通过}]{\text{去重/聚类/冲突消解}} \text{semantic / procedural}.$$
候选记录先进入隔离区（quarantine），满足 $n_{\min}$ 次一致观测且不冲突才晋升；冲突保留多版本或降低 $u$；每次巩固记录可重放日志。语义记忆聚合如每技能耗时分布 $\hat\mu_s,\hat\sigma_s$、失败-恢复先验 $P(\text{recover}\mid f,s)$、人为回滚模式、标定残差 $\hat\delta_{\text{cal}}$（按 boot/session 绑定）。程序性记忆保存可复用参数预设/修正量（抓取偏移、插入/对折/拉链动作残差），并标注适用版本。

**淘汰/衰减**：以效用-成本评分
$$\text{score}(m)=u\cdot e^{-\lambda \,\text{age}(m)}\cdot \text{reliability}(m) - c_{\text{store}}(m),$$
保留容量上界 $M_{\max}$ 与每命名空间配额；低效用/过期/冲突记录降权或淘汰；删除可审计。

**检索算子**：
$$\operatorname{Ret}(q;\mathcal{L},k,\tau_{\max},B_{\text{ret}})\to \{(m_i,\hat p_i)\}_{i\le k},$$
在延迟预算 $B_{\text{ret}}$ 内返回 top-$k$（最大年龄 $\tau_{\max}$），$\hat p_i$ 为校准后的“相关性/可用性”分数，附来源、年龄、版本与过期标志。实现允许近似最近邻/小型向量索引/缓存；预算超时立即返回空集（fail-open）。可用性分数需校准（例如温度/共形或经验频率），并设**门控** $g(q,m)=\mathbb{1}[\text{relevant}\wedge \text{confident}\wedge \text{in-distribution}\wedge \text{authorized}]$；仅在 $g=1$ 时向 SKT/SPT/EPC/RFR/BIC 提供 advisory 建议。

**迟到反馈归因（hindsight）**。每个写事件带不可变索引 $\text{id}=(e_{\text{episode}}, t_{\text{mono}}, \text{plan\_gen}, \text{map\_ver}, \text{mem\_ver})$；若外部/离线结果在延迟 $\delta$ 后到达，更新对应记录的 $u$ 与标签，而不是更新“最近到达”的记录。借鉴 RAEM 的思想：当被存储的事件后来被检索且帮助了成功/恢复，则回溯提升其效用；被检索但未帮助/导致失败则降权；从未被检索且低使用的记录被容量淘汰。为防噪声，更新需满足证据阈值或批处理统计；支持离线重放复算。**禁止按到达顺序归因**。

**版本一致性不变量**：
- `plan_generation`、`map_version`（SSM）与 `mem_version`（LTM 快照）随每个动作块记录；返回块必须同一代数；
- 快路径读只有在版本差在允许范围内才作为硬门控输入，否则降级为 advisory/忽略；
- `reset()` 只清 episode 层，不修改持久 LTM（除非 `LTM_SCOPE=off` 时清理会话缓存）；跨端口在线写默认命名空间隔离；
- 容量/内存/查询延迟有硬上界。

### 5.4 离线构建：`unibot_ltm_atlas`（设计资产，非官方发布）

1. **Rubric 解析**：32 个任务 `info.json` 的 `score_steps`/权重、完成谓词与回滚谓词（本轮仅复核 T16，其余列入下一轮核对表）；与 SKT SkillGraph 共用节点/技能 id。
2. **33k 演示事件挖掘**：对官方 LeRobot v3 演示（32k/33,276 episodes）检测夹爪开合、EE 位移/速度/加速度、接触/支撑变化、容器包含、折叠/拉链/插入等事件；按技能聚合耗时分布 $\hat\mu_s,\hat\sigma_s$（回填 EPC）、对象/部件/区域先验、失败-恢复候选；标注为离线统计先验。
3. **人为干扰模式资产**：从 rubric 的 human 注记（如 T16 翻开、T19 拉开、T18 移动）与扰动脚本生成“回滚签名”模板，用于在线快速匹配与恢复建议；明确这些是离线先验而非评测时必然出现的事件。
4. **标定残差记忆**：设计换电/重连后的零位/相机/夹爪一致性检查（接 BRS），记录每台机器人/每次启动的残差统计作为语义先验；不假定有外参。
5. **10% 人工抽检/一致性报告**：事件挖掘与回滚签名做小样本人工核验，记录标注一致性与不确定度；输出可复现实验资产与版本。

### 5.5 在线生命周期与伪代码

```python
class LongTermMemory:
    SCOPES = ("off", "session", "persistent")

    def __init__(self, atlas, cfg):
        self.ns = (cfg.robot_id, cfg.boot_id, cfg.port_id)
        self.scope = cfg.ltm_scope               # 默认保守：session 或 off（按规则确认）
        self.quarantine = []                    # 待晋升
        self.store = DurableStore(cfg.path, ns=self.ns) if self.scope != "off" else None
        self.index = AnnIndex(atlas.semantic_index, max_entries=cfg.max_entries)
        self.write_q = AsyncQueue(maxsize=cfg.max_write_q)
        self.mem_version = 0
        self.worker = BackgroundWorker(self._consolidate_loop)

    def query_bounded(self, q, budget_ms, scope):
        t_end = monotonic() + budget_ms / 1000.0
        if self.scope == "off" or self.store is None and q.is_episode_only:
            return MemoryHits.empty()
        # 1) 先用进程内免费缓存/预取（无 IO）
        hits = self.index.lookup_cache(q.k, top_k=self.cfg.k, deadline=t_end)
        if hits.empty and monotonic() < t_end:
            hits = self.index.lookup_ann(q.k, top_k=self.cfg.k,
                                         deadline=t_end)   # 可中断/有界
        hits = [h for h in hits if self.gate(q, h) and h.age <= self.cfg.tau_max]
        return MemoryHits(hits, mem_version=self.mem_version,
                          stale=(monotonic() >= t_end))

    def enqueue_event(self, state, skill, chunk, out, timestamps):
        if self.scope == "off":
            return
        evt = Event.from_runtime(state, skill, chunk, out,
                                 timestamps=timestamps,
                                 plan_gen=state.plan_generation,
                                 map_ver=state.map_version,
                                 mem_ver=self.mem_version,
                                 ns=self.ns)
        try:
            self.write_q.put_nowait(evt)        # 绝不阻塞关键路径
        except QueueFull:
            self.metrics.inc("ltm_write_drop")  # 丢弃并记录

    def _consolidate_loop(self):
        while not stop:
            batch = self.write_q.pop_batch(max_n=self.cfg.batch_n)
            if not batch:
                sleep_idle(); continue
            # 去重、冲突检测、quarantine 计数、晋升/衰减
            self._apply_decay_and_evict()
            self._update_index_if_consistent()
            self.mem_version += 1               # 单调版本；只在持久快照切换时递增

    def reset_episode(self, episode_id):
        # 只清 episode 级缓存/查询缓存；持久记忆不因 reset 被清空
        self.index.clear_episode_cache(episode_id)
        assert self.store is None or self.store.namespace_isolated(self.ns)
```

**作用域/合规策略（关键诚实边界）**：

- `off`：不写不读在线记忆，仅使用离线先验（最保守，保证完全可复现）；
- `session`：同一评测会话/进程内跨 episode 积累，进程重启即清；用于验证“跨 episode 记忆收益”且风险较低；
- `persistent`：跨会话持久化到磁盘/独立存储，需主办方规则明确允许；默认不启用，且必须按端口/机器人命名空间隔离、支持删除与审计。

官方文档只明确 `reset()` 清除 per-episode 状态，并未明文允许或禁止跨 episode 记忆；**须在提交前向主办方确认**。默认评测配置走 `off` 或 `session`（若确认允许），并保留一键切换；任何持久化只影响记忆层，不影响 `meta.token`/动作格式/端口隔离。

### 5.6 与既有模块接口

- **SKT**：技能参数 grounding 时可查 LTM 程序性修正（如抓取偏移/插入参数），仅当校准门控通过；不改变技能分类定义。
- **SPT**：进度/回滚事件写入 LTM；`rollback_score` 与 LTM 检索的“历史恢复模式”融合（advisory）；delayed labels 带时间戳回写。
- **SSM**：episode 工作记忆；在 episode 开始时作为 LTM 查询上下文，在事件发生时产生记忆写入信号；`map_version` 与 `mem_version` 一同生效；PCG 规范化已并入 SSM 前端。
- **RFR**：失败分类/恢复结果写入 LTM；RFR 可检索“同失败签名下的成功恢复动作/参数”，但仍用 SSM/观测验证后执行；恢复失败不污染其他命名空间。
- **EPC**：读取 LTM 的技能耗时先验 $(\hat\mu_s,\hat\sigma_s)$ 校准每技能时间配额与重配速；记忆检索/通信等待计入 ATR；记忆失效时不使用过期先验。
- **BIC**：支撑臂保持与双臂角色模式可复用 LTM 中“同任务/同技能成功的 lead/support 参数”，但同步切片与 `plan_generation/map_version` 断言不变；记忆查询不得阻塞双臂同步块。
- **SUS**：LTM 存储容量/写队列/查询延迟/RSS/持久化崩溃恢复/命名空间隔离/版本断言纳入 soak；网络注入下验证 write_drop 不造成控制异常；BRS 增网络/记忆存储自检。
- **EVA**：离线检索/归因指标 + 在线配对（LTM on/off、scope、迟到反馈、负迁移）；`off` 为基线。
- **ASA**：LTM 建议进入策略前的参数修正仍需经过动作平滑/幅值/形状检查；延迟降级动作同样过 ASA。
- **JSP**：训练时可选用 LTM 事件模板做数据增广（可选，不改变核心训练目标）。

### 5.7 可行性、资源与步骤

- 可行性：中高。所需组件为事件抽取、轻量嵌入/ANN 索引、结构化存储、异步巩固与统计先验；**不训练大模型**，离线明确定义的事件签名与先验可先验证；难点在无 task id 下的检索键设计、跨任务负迁移控制、与官方规则的作用域合规确认、延迟预算内检索。
- 资源：离线演示挖掘（现有 32k/33k 数据，无需新采集）；VLM/人工抽检小样本；在线为内存索引 + 磁盘持久化（按作用域），CPU 轻量；GPU 增量可忽略（假设），RSS 上界与存储配额需实测；开发约 2–3 人周（离线 atlas 1 周，在线/存储/接口 1–2 周）。
- 步骤：
  1. 解析 32 rubric + 事件签名/回滚谓词规格（补齐 T16 之外核对表）；
  2. 33k 演示事件挖掘 + 抽检 → `unibot_ltm_atlas` v0；
  3. 离线检索/归因评测（模拟延迟反馈、跨集重复、负迁移）与预算内检索原型；
  4. 在线 LTM（情景/语义/程序性、隔离/版本/作用域）与 SSM/SPT/RFR/EPC 接口；
  5. 接 SUS soak/网络注入/存储崩溃恢复；与 LSS-C 的预算耦合压测；
  6. 配对评测与消融，按 kill/规则决定 scope 与保留级别。

### 5.8 风险与缓解

| 风险 | 表现 | 缓解 |
|---|---|---|
| 规则/合规误判（跨 episode 记忆） | 被判违规或不可复现 | 默认 `off/session`；提交前确认；可一键关闭；持久记忆命名空间隔离、可审计删除；不改变接口协议 |
| 过期/错误记忆放大 | 用旧参数/旧恢复建议导致新失败 | 年龄衰减、门控 $g$、分布外检测、版本断言、关键动作前用当前观测/SSM 复核；advisory-only |
| 负迁移/过拟合 | 对未见任务或不同机器人有害 | 命名空间隔离、每机器人/会话先验分离；离线留一任务/会话验证；在线仅高置信使用；不把单次成功当先验 |
| 延迟挤占关键路径 | 检索/写入拉高 `get_action` p95 | 硬预算 + fail-open + 异步写/后台巩固 + 写队列丢弃；压测断言 |
| 迟到反馈归因错误 | 把成功归给错误动作 | 单调时间戳 + episode/plan/map/mem 版本对齐；hindsight 回溯更新；延迟到达不覆盖最近记录；可重放 |
| 人为干扰记忆不足 | 每任务仅约 2 次该类 episode | 离线扰动先验 + 跨任务“回滚签名”泛化；不依赖记忆必然命中；SSM/SPT 仍为主检测 |
| 存储/内存增长/崩溃损坏 | RSS 上升、重启后状态异常 | 容量上限/配额/衰减淘汰；WAL/原子写与完整性校验；8h soak + 崩溃注入；损坏则隔离重建 |
| 隐私/数据卫生 | 持久化原始图像/敏感信息 | 默认只存事件摘要/嵌入/哈希/参数；不存原始帧；作用域与删除策略可审计 |

### 5.9 Kill criteria

1. 离线检索/服务效用不达门槛：在留出任务/会话上，LTM 建议的校准效用/门控精度不足（如 top-1 有用率 <50% 或负迁移 >1pp）→ 收缩为离线先验，不启用在线检索；
2. 在线配对中 LTM on 相对 off 成功率下降 >1pp，或未见任务显著下降 → 关闭在线 LTM（保留离线与离线诊断）；
3. 记忆查询 p95 >10ms 或引发 `get_action` p95 恶化 >20% → 从快路径移除（仅离线/异步）；
4. `reset()` 隔离/跨端口泄漏/版本不一致任一不通过 → 立即禁用 LTM，修完再验；
5. 规则确认不允许跨 episode 持久化 → 仅 `off`（或经允许的 `session`），释放 P2 槽位待下一轮评估（不净增清单）。

## 6. 其余模块（继承 v4，摘要 + v5 接口增量）

- **I1 SKT（P0，冻结）**：32 rubric → 共享技能 token + SkillGraph；v5 允许技能参数引用 LTM 程序性条目（经门控），不新增技能类别。
- **I2 SPT（P0，冻结）**：轻量时序头输出进度/边界/停滞/回滚；v5 产出写入 LTM 的事件与迟到标签的时间戳/版本；kill 同 v4。
- **I3 LSS-C（P0，深化）**：端到端延迟契约、流量工程、共享后端延迟感知调度、AoI/饥饿、降级、§6 正则性；kill 见 §4.9。
- **I4 JSP（P1）**：共享骨干 + 多任务头/蒸馏/DAgger；含 SBD 均衡采样；v5 可选延迟增强与 LTM 事件模板增广（可选）。
- **I5 RFR（P1）**：夹爪一致性/跟踪误差/反向率/SPT 停滞回滚/人手检测；v5 失败签名写入与成功恢复检索；延迟降级触发保守回退。
- **I6 SSM（P1）**：episode 内语义情境图；**PCG 并入其前端**（规范化/回退）；v5 为 LTM 提供上下文/事件与 `map_version`，查询接口不变。
- **I7 LTM（P2，换血）**：见 §5；kill 见 §5.9。
- **I8 EVA（P2）**：冻结基准/配对/多种子/CI/失败分类；v5 增加延迟/记忆/归因/负迁移指标与网络注入协议。
- **I9 ASA（P2）**：动作平滑/反向/抖动惩罚；v5 作为 §6 动作统计正则性与延迟降级动作的最终闸门。
- **I10 EPC（P1）**：任务级配速 + 在线重配速 + ATR≥0.85；v5 接入 LTM 耗时先验与通信/记忆等待计时；kill 同 v4。
- **I11 SUS（P1）**：soak≥8h、泄漏审计、reset 自检、滚动重启、BRS 换电自检；v5 增网络/抖动/丢包注入、共享后端压测、LTM 存储/版本/容量/崩溃恢复与 §6 正则性。
- **I12 BIC（P1）**：lead/support 角色 + 协调模式 + support 低频保持 + 双臂同步切片；v5 保证延迟/记忆不破坏同代同步与 `pivot` 同步。

## 7. 创新点清单（完整字段，v5 共 12 项）

- **I1 SKT（P0，冻结）**、**I2 SPT（P0，冻结）**：同 v4，仅接 LTM/延迟事件接口。
- **I3 LSS-C（P0，深化，不新增）**
  - **动机**：官方网络接口（websockets+msgpack）、4 相机 payload、metadata 流量杠杆、N 端口共享后端与 §6 延迟波动/动作统计公示，使端到端延迟成为闭环与可信度一等约束。
  - **差异**：延迟分解 + p95/p99/抖动契约 + 流量工程 + 延迟感知多端口调度 + AoI/饥饿 + 降级 + 动作正则性；区别于仅推理/缓存视角的 v4 LSS 与通用 LLM serving。
  - **可行性**：高——主要为服务工程、配置标定、调度与轻量适配；依据 ActECC/Armory/CRC/DASH 等外部工作（设计映射需实测）。
  - **资源**：复用推理预算；新增网络注入测试台与压测；轻量延迟适配训练（可选小成本）。
  - **步骤**：S0 画像/配置扫描 → 异步/预分配/调度原型 → 延迟增强适配 → 共享后端压测/网络注入 → §6 正则化/soak → 配对评测。
  - **风险**：预算误设、共享后端拖慢、减配损精度、补偿失配、动作统计异常；缓解见 §4.8；kill 见 §4.9。
- **I4 JSP（P1）**：同 v4，含 SBD 合并；可选延迟增强/LTM 事件增广。
- **I5 RFR（P1）**：同 v4，增 LTM 失败签名/恢复检索与延迟保守回退。
- **I6 SSM（P1）**：同 v4；**收编 PCG**；为 LTM 提供上下文/事件；失败/回滚检测不变。
- **I7 LTM（P2，本轮换血，替代原 I7 PCG）**
  - **动机**：SSM 每集 reset，跨 32×10/随机顺序/预约时段/换电会话无经验沉淀；帧堆叠无法替代事件级压缩记忆；需延迟有界且可审计。
  - **差异**：四层记忆（工作=SSM / 情景 / 语义 / 程序性）+ 事件触发写 + 隔离区晋升 + 效用/容量淘汰 + 有界检索 fail-open + 版本/作用域隔离 + 迟到反馈 hindsight 归因；区别于 episode 内 VLA 记忆与常规 replay buffer。
  - **可行性**：中高——事件抽取 + ANN/结构化存储 + 异步巩固 + 统计先验，不训练大模型；难点在无 task id 的检索键、负迁移与规则确认。
  - **资源**：33k 演示离线统计 + 小样本人工抽检；在线内存/CPU/磁盘按作用域；GPU 增量小（假设）；约 2–3 人周。
  - **步骤**：rubric 核对/事件签名 → 演示挖掘/atlas → 离线检索/归因评测 → 在线 LTM 与接口 → 接 SUS/延迟预算 → 配对与消融。
  - **风险**：合规、过期放大、负迁移、关键路径延迟、迟到归因、记忆不足、存储增长、隐私；缓解见 §5.8；kill 见 §5.9。
- **I8 EVA（P2）**：同 v4，增延迟/记忆/归因/负迁移指标与网络注入协议。
- **I9 ASA（P2）**：同 v4，增 §6 正则性与延迟降级动作闸门。
- **I10 EPC（P1）**：同 v4，接 LTM 耗时先验与等待时长。
- **I11 SUS（P1）**：同 v4，增网络注入/共享后端/LTM 存储与版本/§6 正则性 soak。
- **I12 BIC（P1）**：同 v4，保证延迟与记忆不破坏双臂同步与 `plan_generation/map_version` 断言。

**冻结线复核**：总 12 项（P0=3：SKT/SPT/LSS-C；P1=6：JSP/RFR/SSM/EPC/SUS/BIC；P2=3：LTM/EVA/ASA）。下一轮只允许换血/深化，不允许净增。

## 8. 训练与服务流程（v5 增量）

| 阶段 | 内容 | v5 新增 |
|---|---|---|
| S0 | 基线复现 + 接口/工程坑 + 延迟画像与 §6 正则性基线 | + payload/`image_resize`/堆叠/$T_a$ 扫描；网络注入测试台；`reset()` 隔离测试 |
| S1 | SkillGraph + SPT 离线训练 + SSM 离线图谱 | + 32 rubric 核对表补齐；33k 演示事件挖掘 → `unibot_ltm_atlas` v0；LTM 离线检索/归因评测 |
| S2 | 技能条件策略 SFT | + 可选轻度延迟增强（观测年龄/动作后缀条件）；LTM 参数修正模板（离线） |
| S3 | JSP 联合训练/蒸馏（含 SBD 采样） | + 可选事件模板增广；其余不变 |
| S4 | DAgger + RFR 真机恢复 | + 失败签名/恢复事件写入；迟到标签时间戳对齐管线 |
| S5 | LSS-C + EPC + SUS + BIC + SSM + LTM 集成 | + 双平面异步、版本断言、共享后端压测、8h soak、网络注入、LTM 崩溃恢复 |
| S6 | 全 32 任务评测 + 消融 + 报告 | + LTM on/off、scope、延迟注入、迟到反馈、负迁移与 §6 正则性报表 |

算力预算同 v4（参考 8×A100/H100 量级；沿用既有数据资产）；v5 不新增重训练需求，主要增加服务端工程、网络测试台与轻量离线统计/标注成本。

## 9. 实验设计（v5 增量）

### 9.1 离线评测（先做，不依赖真机时段）

| 指标 | 定义 | 目标（假设，S0 校准） |
|---|---|---|
| 记忆检索有用率（top-k） | 留出任务/会话上，命中的建议被验证为正确/有用的比例 | ≥60%（接入门槛 50%） |
| 记忆门控精度/召回 | 门控 $g=1$ 的建议中正确比例与应召回比例 | 精度 ≥0.9；负迁移 ≤1pp |
| 延迟反馈归因准确率 | 模拟延迟到达结果下，回溯更新到正确事件的比率 vs 到达顺序归因 | 显著高于到达顺序（如 ≥90% vs <60%） |
| 回归/负迁移 | 未见任务/不同机器人上的成功率变化 | 下降 ≤1pp |
| 检索延迟 | 快路径查询 p95/p99（内存/磁盘混合） | p95 ≤10ms，超时 fail-open 100% |
| 存储边界 | 条目数/RSS/WAL 重放/崩溃恢复 | 有界；崩溃后可恢复且无版本错乱 |
| 延迟画像 | S0 模拟网络（净包/抖动/丢包）下服务时间分布与动作年龄 | 建立基线；满足 §4.2 契约（待实测调参） |
| §6 正则性代理 | 动作形状/有限性/一阶差分离群率/双臂一致性 | 形状合法 100%，离群率 ≤阈值 |

### 9.2 在线/配对评测（沿用 v4 EVA 协议）

- **任务**：语义/干预密集与双手任务优先（T16 叠毛巾、T18 收拾书包、T19 拉上拉链，及 toolbox/syringe/earphones 类，最终清单待 32 info.json 核对后固定）；另选未见任务子集检验负迁移。
- **因子**：
  1. LTM：off / session / persistent（若规则允许）；先验-only / 在线检索；写队列开/关；
  2. LSS-C：v4 LSS 基线 / LSS-C（调度开/关、延迟增强开/关、payload 配置 A/B、$T_a$）；
  3. 网络注入：名义 / 中位延迟 50ms 低抖动 / 150ms 高抖动 / 500ms+尖峰+丢包（本地 harness/代理；评估端网络不可控，结果区分标注）；
  4. 人为干扰脚本：翻开毛巾、拉开拉链、移动文具盒/书包；
  5. 迟到反馈：即时 / 延迟 1 episode / 跨会话到达。
- **主指标**：成功率、步骤分、ATR、恢复成功率、starvation/超时率、动作年龄、服务 p95/p99/抖动、记忆检索 p95/命中率、版本不一致率、§6 正则性指标、RSS/显存/存储增长；配对 100 episodes（双臂/干预子集 200），学习组件 3 seeds，Wilcoxon p<0.05；功效分析沿用 v4（17% 翻转 / 100 episodes ≈12pp 分辨率）。
- **预期（假设，非结果）**：LTM session 在重复/恢复/耗时先验上带来 +2–5pp（对第一遇见的任务收益较小，严禁宣称必然）；LSS-C 名义非劣，高抖动下成功率下降 ≤2pp、starvation 明显下降；所有记忆延迟在预算内；若无收益或负迁移按 kill 处理。

### 9.3 消融

1. LTM 三存储层（情景/语义/程序性）分别开关；
2. hindsight 回溯归因 vs 到达顺序归因 vs 不归因；
3. 记忆门控/衰减/容量策略；
4. 记忆检索预算（0/5/10/20ms）与 fail-open 行为；
5. LSS-C 各组件（流量配置、调度、延迟补偿、正则化）；
6. 网络注入水平 × $T_a$ × `image_resize` 配置；
7. `reset()` 隔离与端口命名空间隔离的故障注入测试；
8. 延迟增强训练开/关。

## 10. 资源、成本与计划（v5 增量）

- 资源：沿用 v4（32k 官方演示 Apache-2.0 + 标注 + 失败日志；训练 8×A100/H100 量级；服务 ≤1 GPU/机器人）；新增服务端压测机/本地网络注入测试台、轻量 LTM 存储（CPU/RAM/磁盘可配置配额）、少量人工抽检；不新增真机采集。
- 计划（在 v4 的 6 周 MVP / 11 周计划上插入）：
  - W1：S0 延迟画像、payload/`image_resize`/堆叠/$T_a$ 扫描、§6 正则性基线、`reset()` 隔离测试；32 rubric 核对表；
  - W2：33k 演示事件挖掘 + `unibot_ltm_atlas` v0 + 离线检索/归因评测；
  - W3：LTM 在线原型（三层存储/门控/异步/版本）+ 预算内检索；
  - W4：LSS-C 端到端契约（服务端异步化/预分配/调度/降级） + 网络注入压测；
  - W5：接 SKT/SPT/RFR/EPC 的 LTM 接口；延迟增强轻量适配；配对初测；
  - W6：接 BIC/SUS/SSM/PCG 合并与 §6 正则性断言；MVP 里程碑（LTM on/off + 延迟注入报告）；
  - W7–W9：完整消融（作用域、迟到反馈、负迁移、调度、配置）+ 8h soak/崩溃恢复/共享后端压测；
  - W10–W11：全 32 任务评测、报表与 kill/保留决策。
- 成本口径：在 v4 的 GPU·s/成功、$/100 episodes、人力值守时长/评测时段基础上，新增网络测试台与压测机时、LTM 存储/IO、少量标注抽检；目标不改变 ≤1 GPU/机器人。

## 11. 风险、诚实边界与 kill criteria

- 沿用 v4 诚实边界：官方手册截至 2026-12-23 未访问；排行榜 Coming Soon；TabTabTab 数据为团队自报；本方案中“LTM 收益、延迟契约阈值、网络注入响应、负迁移控制”均为待验证假设；外部记忆/延迟工作为论文（preprint/会议）而非本赛事官方结果；本轮只复核了 T16 `info.json`，其余 31 个核对表待补。
- **规则边界（最高优先）**：官方仅明确 `reset()` 清 per-episode 状态，未明文说明跨 episode 记忆是否允许；默认采用 `off/session`（经确认后）并在报告披露作用域；不修改接口协议、不跨端口共享在线状态、不持久化原始图像。
- **能力边界**：服务端不能控制评测端采样/序列化、网络路径与 `get_action` 调用节拍；$T_a$、观测键、`image_resize` 为提交期固定配置；延迟补偿效果依赖年龄估计精度与训练分布；LTM 无法弥补观测不足或未知物体识别失败。
- v4 kill criteria 保留；v5 新增 LSS-C kill 见 §4.9、LTM kill 见 §5.9。
- **最大风险**：长期记忆一旦在评测中越界持久化/跨端口泄漏或检索写入拖入关键路径，会造成 `reset()` 隔离失效、不可复现、负迁移，并与网络抖动叠加被 §6 的延迟与动作统计公示放大为系统性成绩风险；必须默认零记忆快路径、显式作用域开关、保守门控、版本断言与延迟 fail-open。

## 12. 一句话下注

**押注：把「长期记忆」做成慢路径、可审计、延迟有界且迟到反馈按时间戳回溯归因的四层记忆（I7 LTM），把「通信延迟」做成快路径的端到端延迟契约（I3 LSS-C：流量工程 + 多端口延迟感知调度 + AoI/饥饿 + 降级 + §6 正则性），以 PCG 并入 SSM 换出 LTM 槽位、清单仍 12 项；几乎纯软件，可用 33k 演示离线建记忆图谱、用网络注入与回放先验证。**

**最大风险一句话**：若 LTM 越界跨 episode 保留脏状态或检索/写入挤占关键路径，就会同时破坏 `reset()` 隔离、可复现性与 §6 的延迟/动作统计可信度，因此必须默认零记忆快路径、作用域开关、门控与 fail-open。
<!-- ARTIFACT:END -->
