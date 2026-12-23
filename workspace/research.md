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
# RAPID-SKILL v4: 语义情境图驱动 · 技能中心 · 配速/续航 · 双臂角色化的 UniBot-V1 通用操作方案

> 日期：2026-12-23。基于 v3（检索 2026-12-22）：P0 三件套 SKT/SPT/LSS 冻结；I6 由 SBD 换血为 **SSM（Semantic Situation Map，语义情境图）**，SBD 并入 JSP 训练采样；PCG 保留 P2 做逐帧规范化前端；原有 EPC/SUS/BIC/JSP/RFR/EVA/ASA 保留并接入 SSM。清单仍 12 项封顶（P0=3，P1=6，P2=3）。灵感词：**语义建图 / UniBot-V1**。外部事实与接口以 v3 §16 已核来源为准，本轮新增内容为设计/推断并显式标注。

## 0. 本轮更新摘要（v3 → v4）

| 维度 | v3 | v4（本轮） | 依据/说明 |
|---|---|---|---|
| 感知与状态 | PCG 逐帧规范化 + grounding；各模块各自从当前帧推断 | **I6 SSM**：UniBot-V1 离线先验语义图谱 $\mathcal{A}$ + 在线概率情境图 $\mathcal{M}_t$，统一提供实体/谓词/锚点/依赖查询 | v3 已核：4 相机 + 双臂/EE/夹爪状态、无 task id、5 类泛化、T16/T18/T19 人为干扰（v3 §1.1–1.4） |
| 清单换血 | I6 SBD（P1）、I7 PCG（P2） | **I6 = SSM（P1）**；SBD 并入 JSP 采样；PCG 仍 P2、缩为逐帧前端 | 遵守 v3 冻结线：12 项不净增，只换血/深化 |
| 人为干扰 | SPT 按进度下降/停滞间接发现 | SSM 直接做**语义状态回归检测**（folded→unfolded / zipped→open / object moved），触发 RFR/EPC | v3 §1.3 已核 rubric 与 human 干扰 |
| 双臂 | support_anchor 为字符串参数 | support_anchor 绑定 SSM 区域/节点位姿分布；支撑保持 = 锚点漂移谓词 | 与 BIC 接口对齐；`map_version` 随计划同步 |
| 泛化五轴 | PCG 处理背景/FOV，SKT/SPT 吸收泛化 | SSM 显式对象/部件/关系先验 + 跨帧身份关联，直接攻未见物体、干扰物、人为干扰 | 设计假设，需实验验证 |
| 总清单 | 12 项 | **12 项不变**：P0=3（SKT/SPT/LSS），P1=6（JSP/RFR/SSM/EPC/SUS/BIC），P2=3（PCG/EVA/ASA） | 冻结线继续有效 |

**一句话**：v4 只换一块基石——把“每帧各自猜世界”换成“一张共享的、带置信度和时效的语义情境图”；其余模块通过查询接口受益，不推倒 v3 骨架。

## 1. 赛事、接口与约束（沿用 v3 复验，作为 SSM 设计约束）

### 1.1 任务与语言

- UniBot-V1：**32 项真实世界桌面操作任务（抓取、放置、双手协调）**，32,000 演示 / 约 33,276 episodes / 169h，5 类泛化（位置变化、干扰物、背景差异、未见物体、人为干扰）；排名按平均成功率（首要）与步骤分（次要）。官方排行榜截至 2026-12-22 仍 Coming Soon，TabTabTab 31.6% / 52.1 仅作团队自报证据（v3 §1.1/§2.1）。
- 观测：4 相机 480×640 RGB + 双臂 7+7 + 双 EE 位姿 6+6 + 双夹爪 1+1 + 下肢 15 + language；**无 task id**。动作：`action.pivot[7]`（shared）+ 双臂 joint/ee + 夹爪 + `meta.token`（握手与每步校验）；`action_chunk_size` $T_a$ 固定，`get_action` 一次返回双臂同步 $T_a$ 步（v3 §1.2）。
- 评测：N 台机器人数量主办方另行公布、**随机顺序**、端口 8765 起精确等于 N；官方两种部署（独立进程或共享后端 + 每端口状态隔离）；§6 可信度条款可能公示逐步响应延迟及波动、动作统计规律（v3 §1.2）。→ SSM 必须状态隔离、边界清晰、延迟可测。

### 1.2 rubric 实证与语义谓词来源（v3 §1.3）

| 任务 | rubric（权重） | 人为干扰 | SSM 需要维护的语义 |
|---|---|---|---|
| T16 叠毛巾 Hard | 挥正(20)→上下对折(20)→抓左对折(20)→抓右对折(20)→放旁边(20) | 双人注记均为“将叠完的毛巾翻开”（双边回滚） | 毛巾四角/左右边、折叠层数/朝向、各阶段状态 `folded_k`，检测 unfolded 回归 |
| T19 拉上拉链 Medium | 摆正收纳包(50)→拉上拉链(50) | “拉上拉链之后拉开” | 收纳包姿态、拉链头位置、`zipped` 状态，检测 open 回归 |
| T18 收拾书包 Medium | 抓文具盒(25)→抓书包拉过来(25)→放文具盒入包(25)→拉上拉链(25) | 分别移动文具盒/书包 | 文具盒/书包/包口/包内区域、支撑锚点“书包被拉近”、`contained` 关系，检测 moved 回归 |

### 1.3 本体与时间/算力约束（v3 §1.4/§1.5）

- G1 约 2h 续航、快拆电池、单臂 5 DOF（标准版无腕）、负载约 2–3kg、臂展 0.45m、腰部 1 DOF；`action.pivot[7]` 是双臂工作空间补偿第一来源。
- 每集 180s 预算；服务需在 N 端口 × 数小时会话中稳定；推理预算目标 ≤1 GPU/机器人；SSM 必须轻量、有界、可重置。
- G1 相机内外参/标定稳定性未在 v3 已核信息中确认 → SSM **不得假定精确外参**；有标定用几何，无标定用 EE 运动学 + 多视角学习式融合 + 不确定度。

## 2. 问题重述：为什么需要语义情境图

### 2.1 直觉

前几版把技能 taxonomy、终止检测、低延迟服务、配速、长会话稳定、双臂角色都补齐了，但感知层仍是“当前帧 → 当前猜测”。这会造成：

1. **重复且不一致的世界假设**：SPT/BIC/RFR/EPC 各自从当前观测推断对象与状态，容易在遮挡/干扰/视角变化时给出互相矛盾的判断。
2. **指代无法落地**：指令中的“左边/右边/里面/拉过来/拉链头/毛巾角”需要对象-部件-区域-关系图，而非单帧检测框。
3. **状态回归不可见**：人为干扰让已完成子目标被撤销（翻开、拉开、移动）；仅看进度条无法区分“还在继续”与“被回滚”，需要显式状态谓词及历史。
4. **泛化缺少结构化先验**：未见物体/干扰物/背景变化下，纯端到端策略缺少可迁移的语义结构；离线先验图谱能把 rubric 与演示中的对象/部件/区域/变化结构化。

### 2.2 可检验假设

- **H1（grounding）**：注入 SSM 后，技能参数 grounding（目标对象/部件/区域）准确率显著高于仅 PCG 逐帧 grounding，尤其在干扰物/未见物体子集。
- **H2（回滚）**：SSM 的语义状态回归检测能在 <1s 内发现人为干扰，降低无效继续执行并提高重试/恢复后的步骤分。
- **H3（双臂）**：SSM 锚点位姿分布能让 BIC 的支撑保持失败率下降；`plan_generation_gap` 与 `map_version` 不一致为 0。
- **H4（成本）**：SSM 更新开销 <20ms/次、显存增量可忽略，不破坏 LSS 的延迟/成本目标与 SUS 的 8h soak。

## 3. 系统总览（v4）

```
4 相机 + 双臂/夹爪/下肢 + 指令 l（无 task id）
        │
        ▼
[PCG 逐帧规范化：FOV/裁剪/色彩/背景] ──► [SSM 观测前端]
                                              │
      UniBot-V1 离线先验图谱 A ────────────────┤
      (32 rubric + 33k 演示 + 谓词库)          ▼
                                     [SSM 在线情境图 M_t]
                                     (对象/部件/区域/关系/状态
                                      + 信念 + 不确定度 + 时效 + map_version)
                                        │ Q_ent / Q_pred / Q_anchor / Q_plan_ok
        ┌───────────────┬───────────────┼───────────────┬──────────────┐
        ▼               ▼               ▼               ▼              ▼
 [SKT 参数绑定]   [SPT 进度/终止/回滚] [BIC 支撑锚点] [EPC 依赖/降级] [RFR 重抓目标]
        │               │               │               │              │
        └───────────────┴───────┬───────┴───────────────┴──────────────┘
                                ▼
 [技能选择器 + EPC 配速控制器] → [技能条件策略 WAM/VLA]
                                ▼
 [LSS 技能级缓存/投机/级联/deadline；硬约束：双臂同源同代 + map_version 同步]
                                ▼
 [快技能控制器 30–50Hz] → [RFR 故障监控] → [SUS 状态卫生断言/泄漏审计]
```

## 4. I6 SSM：Semantic Situation Map（P1，本轮换血核心）

### 4.1 动机

- 既有方案（含 v3）没有共享的持久世界状态；各模块每帧重新推断，无法稳定处理部件/区域指代与人为回滚。
- UniBot-V1 提供 32 rubric + 约 33k 演示，足以离线构建任务语义先验图谱，不需要新采集即可先验证。
- 泛化五轴中“未见物体、干扰物、背景差异、人为干扰”本质上是语义关联与状态一致性问题。
- v3 冻结线要求不净增：SBD 的均衡采样并入 JSP，腾出 I6 槽位给 SSM；PCG 仍做逐帧规范化。

### 4.2 差异（相对 v3 与常见方案）

| 方案 | 表示 | 时间一致性 | 任务语义 | 对下游的作用 |
|---|---|---|---|---|
| PCG（v3） | 图像规范化 + 单帧 grounding | 无显式状态 | 弱 | 只提供当前帧 |
| 常见 VLA 隐状态 | 隐式 token/embedding | 隐式、不可校验 | 无显式 rubric 谓词 | 难审计、难回滚 |
| **SSM（本项）** | 显式概率图（对象/部件/区域/关系/状态） | 身份关联 + 信念/时效 + 版本 | 来自 rubric 与演示的参数化谓词 | 统一查询接口、可校准、可审计、可回退 |

### 4.3 严谨定义

**离线先验图谱**：对任务族/指令 $i$，
$$\mathcal{A}_i=(V^0_i,E^0_i,\Phi^0_i),$$
其中 $V^0_i$ 含对象类、部件、区域、状态变量；$E^0_i$ 含空间关系（on/in/left-of/attached）与任务关系（precondition/effect/support-anchor），每条边有先验权重；$\Phi^0_i$ 为与 rubric 子目标绑定的谓词模板及变化要求（如 $\Phi_{\text{folded}}: \text{fold\_level}\ge2$，$\Phi_{\text{zipped}}: \text{zipper\_closed}=1$）。由 32 个 `info.json` 的 `score_steps` + 33k 演示自动统计 + VLM 伪标注 + 10% 人工抽检得到。

**在线情境图**：
$$\mathcal{M}_t=(V_t,E_t,\ell,\nu_t),$$
$V_t$ 中每个节点 $v=(id,c,b_t(\xi,\psi),\sigma_t,\tau_t,\text{prov})$：类别/角色 $c$，位姿与状态后验 $b_t(\xi,\psi)$，不确定度 $\sigma_t$（协方差/熵），最后观测时刻 $\tau_t$，证据来源 $\text{prov}$。边 $e=(u,v,r)$ 的概率 $p_t(r(u,v))$。$\ell$ 为指令条件，$\nu_t$ 为图版本号。

**更新算子**：
$$\mathcal{M}_t=\operatorname{Prune}\circ\operatorname{Filter}\circ\operatorname{Assoc}\circ\operatorname{Predict}(\mathcal{M}_{t-1}, o_t, a_{t-1}, \ell),$$
- Predict：由 EE/关节运动学与 `action.pivot[7]` 做机器人运动补偿；
- Assoc：外观嵌入 + 几何 + 状态兼容性匹配，Hungarian/注意力；新实体需连续 $m$ 次支持才插入，滞回防抖；
- Filter：节点位姿/状态贝叶斯/粒子更新；谓词概率经温度/共形校准；
- Prune：bounded capacity + 陈旧节点降权/淘汰（$\sigma_t$ 随 $\tau_t$ 增长；保留最近证据）。

**查询**：
$$Q_{\text{ent}}(ref;\mathcal{M}_t)\to\{(id,\hat p)\},\quad
Q_{\text{pred}}(\phi;\mathcal{M}_t)\to(\hat p_\phi,\Delta\hat p_\phi),\quad
Q_{\text{anchor}}(role)\to b_t(\xi_{\text{anchor}}),$$
以及 `Q_plan_ok(skill)` 返回前置谓词是否满足及置信度。$\Delta\hat p_\phi$ 用于状态回归（回滚）检测。

**不变量**：技能执行期间绑定的节点 id 稳定；`map_version` 单调递增并与 LSS `plan_generation` 同步；reset 清空 episode 节点、保留 $\mathcal{A}$；每 episode 唯一 id 校验；内存/节点数有上界。

### 4.4 离线：UniBot-V1 语义先验图谱构建

1. **Rubric 解析**：遍历 32 个 `info.json` 的 `score_steps`（约 100 个子目标），抽取技能 token（复用 SKT）、权重 $w_k$、目标对象/部件/区域、完成谓词模板、可能的回滚谓词（如 folded→unfolded）。
2. **演示挖掘**：对官方演示（LeRobot v3，约 33,276 episodes）做自动事件检测：夹爪开合、EE 位移/速度、接触变化、光流/变化点、容器包含关系；按任务/技能聚类，统计对象/部件词表、典型区域（左侧折叠区、包内、旁边）、演示耗时 $\bar t_k$（同时回填 EPC 的配速统计）。
3. **谓词库**：每个谓词给出可计算定义（几何条件 + 关系条件 + 时间稳定性）与变化方向；VLM 伪标注 + 10% 人工抽检，报告标注一致性；输出与 SKT SkillGraph 共用的节点/边 ID。
4. **产出资产**：`unibot_semantic_prior_atlas`（图谱 + 谓词库 + 典型变化签名 + 校准先验），作为下一轮可复现实验资产；标注为本方案设计产物（非官方发布）。

### 4.5 在线：轻量情境图更新（伪代码）

```python
class SemanticSituationMap:
    def __init__(self, prior_atlas, instr_embed, cfg):
        # A: 由指令检索/实例化先验模板（无 task id）
        self.prior = prior_atlas.instantiate(instr_embed)
        self.nodes = {}          # id -> (c, b_t, sigma_t, tau_t, prov)
        self.edges = {}          # (u, v, r) -> p
        self.map_version = 0
        self.episode_id = None
        self.max_nodes = cfg.max_nodes

    def reset(self, episode_id):
        assert episode_id != self.episode_id  # 唯一性校验
        self.nodes.clear(); self.edges.clear()
        self.episode_id = episode_id
        self.map_version += 1                # 只清 episode 层，保留 prior

    def update(self, obs, action, instr_embed):
        # 1) PCG 前端：规范化图像，输出检测/特征（只读）
        dets = pcg_frontend(obs)             # 类别候选 + 2D 框 + 特征 + 可见性
        # 2) Predict：按本体/EE/pivot 运动补偿既有节点
        pred = self._kinematic_predict(self.nodes, obs, action)
        # 3) Assoc：外观 + 几何 + 状态兼容二分匹配（Hungarian）
        matches, unmatched = associate(pred, dets, self.prior)
        # 4) Update/Filter：更新匹配节点信念与新鲜度；未匹配进候选池
        self.nodes = bayes_update(matches, obs, self.prior)
        self.nodes = self._candidate_hysteresis(unmatched, obs)
        # 5) 关系推断：用几何 + 先验模板更新 on/in/held/attached/left-of
        self.edges = infer_relations(self.nodes, self.prior)
        # 6) 校准谓词与变化方向；检测状态回归（回滚候选）
        preds = {}
        for phi in self.prior.predicates:
            p = calibrated_predicate(phi, self.nodes, self.edges)
            preds[phi] = (p, p - self._last_pred.get(phi, p))
        self._last_pred = {k: v[0] for k, v in preds.items()}
        # 7) Prune：容量/陈旧度/低置信；版本递增
        self.nodes = prune(self.nodes, self.max_nodes, now=obs.t)
        self.map_version += 1
        return preds

    # ---- 查询接口（下游只读，带校准置信度）----
    def Q_ent(self, ref):   ...   # ref -> [(id, p)], 支持指令/技能参数/部件/区域
    def Q_pred(self, phi):  ...   # -> (p_phi, delta_phi, stale_flag)
    def Q_anchor(self, role): ... # -> pose belief + covariance
    def Q_plan_ok(self, skill): ...# 前置谓词 + 依赖可达性
```

**降级策略**：无相机标定/外参漂移时，节点位姿以 EE 相对坐标 + 多视角外观证据为主并放大 $\sigma_t$；关联失败率升高时自动降低图查询权重，回退 PCG 单帧 grounding（`SSM_MODE=advisory`）。

### 4.6 与既有模块的接口（逐项）

- **SKT**：技能 schema 的 `args` 支持 `{"obj_ref": ..., "part_ref": ..., "region_ref": ...}`，运行时由 `Q_ent` 绑定到稳定节点 id；SkillGraph 边新增 `pre` / `post` / `rollback` 谓词（来自先验图谱）。不依赖 task id：先验通过指令嵌入检索 top-k 模板并融合。
- **SPT**：SPT 输入增加 `Q_pred` 的谓词概率向量与 $\Delta$；输出增加 `rollback_score`（由 folded→unfolded、zipped→open、contained→out、moved 等状态回归经校准得到）。原有进度/终止/停滞保留；`p_hold` 读取 BIC 支撑锚点节点的位姿漂移。kill 条件沿用 v3（边界 F1<0.8 回退 VLM），新增：SSM 谓词 F1 不达标时 SPT 不使用其谓词，仅退回视觉特征。
- **BIC**：`support_anchor` 绑定 SSM 节点/区域位姿分布；支撑保持谓词 = 锚点位姿漂移 < $\delta$ 且 `Q_pred(hold)` 高置信；干涉检查读取节点空间范围；双臂同步切片扩展为 `plan_generation` 与 `map_version` 双同步，断言 `plan_generation_gap==0` 且 `map_version_gap==0`。
- **EPC**：降级/放弃步骤前调用 `Q_plan_ok` 检查后续依赖（避免降级破坏前提）；SECURE 候选由 SSM 当前可达语义目标与权重决定；配速曲线与 ATR 统计加入建图/查询等待时间；状态回归触发重配速（已得分的步骤可能被回滚）。
- **RFR**：故障分类映射：对象缺失/被遮挡/被移动、支撑漂移、空抓（夹爪-观测一致性仍由 RFR 原监控）；`re_grasp`/`re_align`/`re_insert` 使用 SSM 稳定节点 id 与最新位姿；人工干扰检测直接走 `Q_pred` 的 rollback_score。
- **SUS**：内存/节点/候选池上限、reset 清零清单、episode id 唯一性、`map_version` 断言、异步更新不阻塞 `get_action` 的延迟预算（目标 p95 增量 <10ms）纳入 soak；版本不一致即告警并禁用 SSM（降级运行）。
- **PCG**：保留逐帧规范化与缺失对象告警；新增 BRS 相机自检的 canonical check 复用，并为 SSM 提供观测质量标志（FOV/曝光/模糊）。
- **EVA**：新增 SSM 指标与配对评测协议（见 §8）。

### 4.7 可行性、资源与步骤

- **可行性**：中高。算法为现成目标级关联 + 贝叶斯/粒子滤波 + 校准谓词，不训练大模型；离线图谱来自已有 32k 演示与 rubric；在线更新 <20ms 目标可在 CPU/GPU 轻量完成；无需新真机采集。难点在无精确标定下的 3D 提升与状态谓词定义，采用不确定度 + 回退控制。
- **资源**：32k 演示离线统计（现有数据）；VLM 伪标注 + 10% 人工抽检（少量标注人力）；在线推理与当前服务共用 GPU（预算增量 <5% 目标，假设）；开发约 2–3 人周（离线图谱 1 周，在线/接口 1–2 周）。
- **实施步骤**：
  1. 解析 32 rubric → 谓词模板 + 对象/部件/区域词表接口；
  2. 33k 演示事件挖掘 + VLM 抽检 → 先验图谱与谓词库（离线评测集）；
  3. 在线 SSM（关联/滤波/关系/校准/版本）原型 + 离线回放；
  4. 接 SKT/SPT/RFR/BIC/EPC 查询接口；补 SUS 断言与 reset 单测；
  5. 配对评测：SSM on/off、先验/在线/动态消融、干扰物/人为干扰脚本；
  6. 按 kill 条件决定是否收缩为 BIC/SPT 子组件。

### 4.8 风险与缓解

| 风险 | 表现 | 缓解 |
|---|---|---|
| 错配/身份切换 | 把两个对象合成一个或把干扰物当目标 | 外观+几何+状态匹配，候选滞回，低置信不绑定；关键技能参数在动作前用原图复核 |
| 陈旧/遮挡导致错误信念 | 对象被移走但图里仍在原位 | $\sigma_t$ 随时效增长、`stale_flag` 触发重新观测；低置信查询不进入硬控制 |
| 跨模块放大 | SPT 用错谓词 → EPC 降级 → RFR 误恢复 | 图查询附校准置信度与 `map_version`；硬谓词才可触发不可逆动作，其余建议性；逐模块 kill/fallback |
| 无标定/相机漂移（含换电） | 位姿投影错位 | EE 相对坐标 + 多视角证据；BRS 相机自检；误差建模为 $\sigma_t$ |
| 先验过拟合/未见物体 | 图谱里没有的物体被忽略 | 保留开放词表/未匹配节点候选池；先验仅作软先验；一键切回 PCG grounding |
| 延迟/内存漂移 | 每集节点累积/ JSON 序列化变慢 | 固定容量 LRU + 时效剪枝；异步更新；soak 指标（p95 增量、RSS、节点数、候选池） |

### 4.9 Kill criteria

1. 离线谓词 F1 < 0.8 或校准 ECE > 0.15 → 不将 SSM 谓词接入 SPT/BIC，只保留诊断可视化与 PCG 直接 grounding；
2. 在线更新 p95 增量 > 30ms 或显存增量 > 5%（假设门槛，可按实测调整）→ 降频/降级为仅事件触发更新；
3. 配对评测中 SSM on 在语义密集任务上不优于基线，或使成功率下降 >2pp → 回退 v3 感知路径；
4. 若仅 BIC 锚点有效 → 把 SSM 收编为 BIC 子组件，释放 P1 槽位（下一轮再议，不净增）。

## 5. 其余模块（继承 v3，摘要 + SSM 接口增量）

- **I1 SKT（P0，冻结）**：32 rubric → 约 12 共享技能 token + SkillGraph；v3 已加双臂模式谱；v4 仅把技能参数/依赖谓词绑定到 SSM 节点与 `pre/post/rollback` 谓词模板，不新增技能类别。
- **I2 SPT（P0，冻结）**：轻量时序头（10–50M，<20ms），输出 $p_{\text{done}},p_{\text{boundary}},\rho_t,u_t$、stall/rollback；v4 输入加 SSM 谓词概率与 $\Delta$，rollback 融合语义回归检测；kill 同 v3。
- **I3 LSS（P0，冻结）**：技能级缓存/投机/级联/deadline/共享后端批处理；v3 双臂同步切片；v4 追加 `map_version` 随计划同步，`map_version_gap==0` 断言；SSM 更新异步不阻塞 `get_action`。
- **I4 JSP（P1）**：共享骨干 + 多任务头联合训练/蒸馏/DAgger；**并入 SBD**：技能均衡采样 $p(s)\propto N_s^\alpha$（$\alpha\in[0.3,0.5]$）+ rubric 权重 + bimanual 模式下限作为训练采样器（不再独立列项）。
- **I5 RFR（P1）**：夹爪一致性、跟踪误差、反向率、SPT 停滞/回滚、人手检测；v4 增加 SSM 语义异常（对象移动/支撑漂移/缺失/回滚）与稳定节点重抓目标；真机失败飞轮不变。
- **I7 PCG（P2）**：逐帧规范化（FOV/裁剪/色彩/背景）+ grounding 降级路径 + 缺失对象告警；v4 缩小职责为 SSM 前端与 SSM 不可用时的直接 grounding 回退；BRS 复用其 canonical check。
- **I8 EVA（P2）**：冻结基准、配对种子、3 seeds、95% CI、失败分类、功效分析；v4 增加 SSM 指标与消融口径（见 §8）。
- **I9 ASA（P2）**：动作反向/抖动惩罚、时序集成；v4 用 SSM 状态回归事件触发重置/平滑增强（若需要），核心不变。
- **I10 EPC（P1）**：任务级配速 + 在线重配速 + ATR≥0.85；v4 接入 `Q_plan_ok`、状态回归重配速、秒级建图等待计入 ATR；kill 同 v3。
- **I11 SUS（P1）**：soak ≥8h、泄漏审计、reset 自检、滚动重启、BRS 换电自检；v4 增加 SSM 容量/版本/reset/延迟断言；kill 同 v3。
- **I12 BIC（P1）**：lead/support 角色 + 三模式 + support 低频保持 + 双臂同步切片；v4 的 support_anchor 与 hold 谓词走 SSM 位姿分布；`plan_generation_gap` 与 `map_version_gap` 双零断言；kill 同 v3。

## 6. 创新点清单（完整字段，v4 共 12 项）

- **I1 SKT（P0，冻结）**、**I2 SPT（P0，冻结）**、**I3 LSS（P0，冻结）**：同 v3，仅吸收 SSM 查询接口/版本同步。
- **I4 JSP（P1）**：同 v3，另含 SBD 均衡采样（合并）。
- **I5 RFR（P1）**：同 v3，另接 SSM 语义异常。
- **I6 SSM（P1，本轮换血，替代原 I6 SBD）**
  - **动机**：各模块每帧重复推断、指代与状态回归不可见、泛化五轴缺结构化先验；33k 演示与 rubric 可离线建先验图谱。
  - **差异**：显式两层概率语义图（先验图谱 + 在线情境图），统一 `Q_ent/Q_pred/Q_anchor/Q_plan_ok`，带校准、时效、版本与回退；区别于 PCG 单帧 grounding 和 VLA 隐状态。
  - **可行性**：中高——复用已有数据与现成视觉/关联/滤波组件，不训练大模型；无标定与遮挡通过不确定度 + 回退缓解。
  - **资源**：33k 演示离线统计 + VLM/10% 人工抽检；在线更新目标 <20ms、显存增量 <5%；约 2–3 人周。
  - **步骤**：rubric 谓词解析 → 演示挖掘/先验图谱 → 在线图原型/离线回放 → 接 SKT/SPT/RFR/BIC/EPC → 配对与消融。
  - **风险**：错配/陈旧/跨模块放大/无标定/先验过拟合/延迟；缓解见 §4.8；kill 见 §4.9。
- **I7 PCG（P2）**：同 v3，缩为逐帧前端/回退路径。
- **I8 EVA（P2）**：同 v3，加 SSM 指标。
- **I9 ASA（P2）**：同 v3。
- **I10 EPC（P1）**：同 v3，接 `Q_plan_ok` 与状态回归重配速。
- **I11 SUS（P1）**：同 v3，加 SSM 断言。
- **I12 BIC（P1）**：同 v3，锚点走 SSM。

**冻结线复核**：总 12 项（P0=3：SKT/SPT/LSS；P1=6：JSP/RFR/SSM/EPC/SUS/BIC；P2=3：PCG/EVA/ASA）。下一轮只允许换血/深化，不允许净增。

## 7. 训练与服务流程（v4 增量）

| 阶段 | 内容 | v4 新增 |
|---|---|---|
| S0 | 基线复现 + 工程坑 + p95 画像 | + SSM 回放前端/延迟基线 |
| S1 | SkillGraph + SPT 离线训练 + 共形校准 | + 解析 rubric 谓词 + 33k 演示语义事件挖掘 → 先验图谱 |
| S2 | 技能条件策略 SFT | + 技能参数改用 SSM 节点 id 的合成样本增强（可选，离线） |
| S3 | JSP 联合训练/蒸馏（含 SBD 采样） | + 合并 SBD，不变 |
| S4 | DAgger + RFR 真机恢复 | + SSM 语义异常标签与重抓目标 |
| S5 | LSS + EPC + SUS + BIC + SSM 集成 | + `map_version` 双同步 + soak 断言 + BRS |
| S6 | 全 32 任务评测 + 消融 + 报告 | + SSM on/off、先验/在线、回滚检测报表 |

算力预算同 v3（参考 8×A100/H100 量级；FLUX 128k steps 参考）；SSM 不新增训练算力需求，只增加轻量在线推理与少量离线标注。

## 8. 实验设计（v4 增量）

### 8.1 离线评测（先做，不依赖真机评测时段）

| 指标 | 定义 | 目标（假设） |
|---|---|---|
| 谓词 F1 | 在留出任务/演示上，对 rubric 谓词与变化事件的 F1 | ≥0.85（接入门槛 0.8） |
| 谓词校准 ECE | 谓词概率与经验频率的校准误差 | ≤0.10（上限 0.15） |
| 实体关联身份切换率 | 每集对象 id 被错误交换的次数/集 | <2%/集 |
| 指代 grounding 准确率 | 歧义引用（左/右/里面/部件）命中率，SSM vs PCG | 相对提升 ≥10pp |
| 回滚检测 | 人为翻开/拉开/移动脚本的检测延迟与误报 | 延迟 <1s，误报 <5% |
| 更新开销 | 单次更新耗时/内存/节点数上界 | p95 <20ms，显存增量 <5% |

### 8.2 在线/配对评测（与 v3 的 EVA 协议一致）

- 任务：优先语义密集/双臂任务（T16 叠毛巾、T18 收拾书包、T19 拉上拉链，以及 toolbox/syringe/earphones 类，具体清单待对 32 个 info.json 核验）。
- 因子：SSM off（v3 路径）/ SSM on；先验 only / 在线 only / 先验+在线；静态图 / 动态图；更新频率 1/2/5Hz；人为干扰脚本（翻开、拉开、移动）与干扰物/背景变化。
- 主指标：成功率、步骤分、ATR、配速偏差、回滚检测延迟/误报、`plan_generation_gap`、`map_version_gap`、p95 延迟、显存/RSS；配对 100 episodes（双臂高功效子集 200 episodes），3 seeds 用于学习组件，Wilcoxon p<0.05；预注册功效分析沿用 v3（17% 翻转 / 100 episodes ≈12pp 分辨率）。
- 预期（假设，非结果）：语义密集子集成功率 +3–8pp、步骤分提升、人为干扰续跑造成的浪费下降、ATR 更接近配速；开销在可接受范围。若与预期相反按 §4.9 kill。

### 8.3 消融

1. SSM on/off；2. 先验图谱 on/off（检验 UniBot-V1 先验价值）；3. 在线更新 on/off（静态图）；4. 谓词接入 SPT/BIC/EPC/RFR 的逐模块开关（定位收益来源）；5. 无标定/标定融合消融；6. 候选滞回与 trust gating on/off。

## 9. 资源、成本与计划（v4 增量）

- 资源：沿用 v3（32k 官方演示 Apache-2.0 + 标注 + 少量真机失败日志；训练 8×A100/H100 量级；服务目标 ≤1 GPU/机器人）。SSM 新增：离线图谱统计与 10% 人工抽检；在线更新与预分配；无需新采集。
- 计划（在 v3 的 6 周 MVP / 11 周完整计划上插入）：
  - W1–W2：解析 rubric 谓词 + 演示挖掘 → 先验图谱 v0；离线评测框架。
  - W3–W4：在线 SSM 原型 + 回放 + 接口 mock；延迟/内存画像。
  - W5：接 SPT/SKT/RFR（先读查询，保守门控）；配对初测。
  - W6：接 BIC 锚点 + EPC 依赖 + SUS 断言；MVP 里程碑（SSM on/off 报告）。
  - W7–W9：完整消融（先验/在线/频率/无标定）+ BRS 换电相机自检 + 注入测试。
  - W10–W11：全 32 任务评测、报表与 kill/保留决策。
- 成本口径：除 v3 的 GPU·s/成功、$/100 episodes、人力值守时长/评测时段外，新增 SSM 离线标注工时与在线 CPU/iGPU 占用；目标不改变 ≤1 GPU/机器人。

## 10. 风险、诚实边界与 kill criteria

- 沿用 v3 诚实边界：官方手册（Feishu）截至 2026-12-22 不可访问；排行榜 Coming Soon；TabTabTab 数据为团队自报；v3 推断 1/2（双臂计划代际撕裂、长会话漂移）仍为我们的架构分析；本轮 SSM 收益为假设，须离线与配对实验验证。
- v3 kill criteria 7/8/9（EPC/soak/BIC）保留；本轮新增 SSM kill criteria 见 §4.9。
- 特别边界：SSM 的语义先验图谱是**我们从公开 rubric/演示构建的资产**，不是官方提供的标注；谓词定义与阈值需与 rubric 实际 `score_steps` 逐项核对（本轮未重抓 32 个 info.json，下一轮应补全核对表）。
- **最大风险**：地图错配/过期会把错误的语义事实放大到 SPT/BIC/RFR/EPC 形成系统性误导 → 必须保守门控、原图复核、版本/时效断言与逐模块回退。

## 11. 一句话下注

**押注：把「语义建图」做成跨模块共享的两层语义情境图（UniBot-V1 先验图谱 + 在线概率情境图），用同一张图解决歧义 grounding、T16/T18/T19 人为状态回滚检测与 BIC 支撑锚点；通过 SBD 并入 JSP 换出 I6 槽位，清单仍 12 项、几乎纯软件、复用官方 33k 演示即可先离线验证。**

**最大风险一句话**：若 SSM 的实体关联/谓词校准不过关，错误的“语义事实”会经 SPT→EPC/RFR→BIC 链路放大成系统性误判，故必须先离线达标再逐模块门控接入。
<!-- ARTIFACT:END -->
