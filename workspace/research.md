<!-- ARTIFACT:START -->
# 产物区（UniBot 主题 · 第 5 轮迭代 v6 · 灵感词：强化学习 / 上下文理解 / 语义建图 · 检索日期 2026-12-24）

> 承接 v5（C15 + C11 主推，`UnifoLM-WLA-1.0-Base` 单 checkpoint 为在线底座）。本轮不换主推、不推翻单模型/延迟/许可证硬约束：把“强化学习”收敛为**离线 SMDP 元控制/可选残差 RL**，把“上下文理解”收敛为**子任务/终止信念 + 三级上下文**，把“语义建图”收敛为**对象中心语义账本 v0 → 同 checkpoint slot/map 小头 v1**。新增 C18、C19，升级 C15/C5/C16/C17/C11，C3 条件降权，FLUX 3 Action 列为 E2 备选而非默认底座。

## 0.020 执行摘要（先看这 8 行）

1. **主推不变**：`UnifoLM-WLA-1.0-Base` 仍是唯一在线 checkpoint；C15 从“阶段/接触/进度头”升级为**相位 + 终止 + 进度 + 卡住/故障 + 下一子任务 + 动态区域自校验**的共享信念头。
2. **新 C18 ★（离线 RL/SMDP 元控制）**：在 C15 信念、C19 账本、剩余时间与故障状态上，离线学习 `CONTINUE(τ)/SWITCH/RETRY/REGROUND/SAFE_HOLD` 五类宏动作；优先用离线 DP/保守 Q，再考虑并入同一 checkpoint 的小头；**不做在线 RL**。
3. **新 C19 ○（语义账本/地图）**：v0 是纯确定性 JSON/图账本（对象、区域、容器、可见性、last-seen、containment、关系、置信度，0 GPU）；v1 才是 WLA 同一 checkpoint 的 slot/map 小头；禁止在线外挂 SAM/VLM/LLM/跟踪器。
4. **上下文理解落到可测接口**：C17 任务合约 v2 提供有序子任务、共享动词词表、终止谓词与里程碑奖励；C15 输出当前相位与“这一步完成了吗”；C19 补充对象/位置记忆。TabTabTab 的 32 任务结果说明子任务提示把模拟进度从 0.19 拉到 0.76，而“何时切到下一步”才是瓶颈（17%→90%）。
5. **C5 升级为 Plan-Cache + Short-Serve**：WLA 原生 H=30，服务 τ=15/10（整除约束）；FLUX H=32 对应 τ=16 的第三方证据。缓存尾部动作、异步预取、在 C15/C18/C16 事件后失效，避免延迟双峰。
6. **RL 的现实结论**：在线 RL 在 180s/多端口/单模型约束下不可行；TabTabTab 公开复盘放弃了 32 任务仿真 RL，因为忠实建景慢且仿真增益未迁移真机；其下一步恰恰是“把编排器与策略联合训练并考虑 RL”，支持 C18 的离线元控制而非重训底层策略。
7. **官方事实仍冻结**：榜单 8 模型/32 任务，经 `r.jina.ai` 代理读取；直连 `leaderboard_data.json` 与 `leaderboard.html` 今日均 HTTP 567，不能复核前轮 raw JSON 字节哈希。TabTabTab 的 31.6%/52.1 是一次评测日现场结果，不是官方 10 次×5 类泛化榜。
8. **明确不做**：在线 LLM/VLM/检测器/跟踪器；32 任务逐任务模型 bundle；在线 RL；把 TabTabTab 当作官方榜；把 RoboColosseum 的 5 任务结果当作 UniBot 32 任务结果；默认把 FLUX 3 Action 换成底座（先过许可证与 E2 打分卡）。

## 0.021 本轮证据卡（F1–F13）

| 编号 | 来源（检索 2026-12-24） | 核实到的事实 | 对 v6 的影响 |
|---|---|---|---|
| F1 | 官方榜 `leaderboard.html`，经 `https://r.jina.ai/https://unibot.unitree.com/leaderboard.html` | 8 模型：MolmoAct/DexHacker 29.7/39.0；WALLOSS/Generalist Robotics 28.5/38.9；DreamZero/World Model Lab 27.9/37.9；spirit/VLAGO 25.9/34.4；DM/Embodied AI Institute 23.5/31.7；PI/RoboReasoner 22.8/30.6；GigaBrain/xembody 22.6/29.5；gr00t/Humanoid Dynamics 20.5/28.1。直连 `leaderboard_data.json`、`leaderboard.html` 均 HTTP 567（约 7.3KB 拦截页） | 无新官方分数；前轮 raw JSON 的 44,950B/SHA-256 今日不能复核，只能确认代理内容一致；不宣称字节冻结 |
| F2 | 官方挑战页、HF 合集/数据集 API | 32 任务、约 32,000 episodes/169h；每任务 10 次、5 类泛化各 2 次；官方数据集 32 项；最新公开数据集可见 2026-12-18 `unitree_pingpong_datasets`；WBT 数据集 2026-12-11/12 更新 | 32k 与 TabTabTab 的 33,000 演示口径不同，E1 对账；只抽审 HangCup 许可，32 个逐项审计仍在 C1 |
| F3 | `unitreerobotics/unibot_submission` 仓库 + PR #1 | 2 commits，最新 `edd0a1c9`（2026-08-21）；7 stars/7 forks；无 LICENSE；`PR #1`（2026-12-22，open，未合入）新增 9 项 stdlib conformance 测试；**v5 将其误写为 issue #1，本轮更正为 PR #1** | C16 直接把 9 项测试作为 CI 规格，但需保留 PR 来源与未合入状态；模板无许可，保留归属 |
| F4 | TabTabTab 复盘（2026-12-18；全文经 `r.jina.ai`） | 23 Oct 在杭州用 8 台 G1 并行约 4h；32 任务各 1 次，成功率 31.6%、平均进度 52.1，19 个任务至少成功一次；每路 2×H20 策略 + 1×H20 编排器，共 24 GPU，单次策略调用约 1s；官方给 33,000 条遥操作演示/每任务 2–11h | 是第三方现场报告，不是官方榜；提供真实系统级证据，验证 C5/C15/C16/C18 的工程方向 |
| F5 | TabTabTab 复盘：子任务与编排器 | 最终底座 FLUX 3 Action WAM + Qwen3.5-9B LoRA 编排器，编排器每 16 control ticks（约 0.5s）看相机并命名下一步；下一步命名准确率 93.7%，但“步骤完成判断”从 17% 提升到 90%；32 任务 Pi0.5 整任务 vs 子任务：0.19 进度/0 成功每 100 vs 0.76/31 每 100；FLUX 子任务提示在 ColorArrangement 达到 1.00 | 强力支持 C15/C17/C18：重点不是再加长 prompt，而是显式终止/切换信念与共享子任务表示；与“上下文理解”直接对应 |
| F6 | TabTabTab 复盘：训练与真机 | 真实数据 only；放弃 32 任务仿真 RL（忠实建景慢、混合仿真未迁移真机）；128k steps、8×H100 约 21 天、约 $6.7k、18.3M 帧/667GB；按数据量平方根采样；best checkpoint 用闭环真机选；开环误差不能预测闭环；早期 0% 源于 prompt/相机/归一化/超时/关节偏移等 setup bug；17% 场景在两次运行间翻转，20 eps 可被运气摆动约 15 分，约需 100 eps 才有把握分辨 12 分差 | C3 只能条件启用；C16 必须做 train/serve parity、故障检测、近似 100 eps 的统计纪律；C15 必须闭环而非只看开环 loss |
| F7 | TabTabTab 复盘：动作与故障 | 真机臂命令经 4-tap 移动平均（权重 0.4/0.3/0.2/0.1，最新优先）；策略指令方向反转率 61–69%，示范 <1%；真实臂平滑但仿真抖动；live monitor 发现右夹爪指令闭合而观测仍张开，通知 Unitree 修复并重跑该任务 | C16 增加动作反转/jerk/滤波复刻与“指令-观测”故障检测；C11 可安全 hold/报修；验证策略输出与执行器之间还有底层平滑 |
| F8 | FLUX 3 Action（Black Forest Labs） | 7B WAM，2026-09-22/23 发布，权重为 FLUX Kommunity License v1.0，代码 Apache-2.0，文本编码 Qwen3-VL-4B（Apache-2.0）；DROID 微调在 RoboLab-120 报 42.92%，高于 Cosmos3-Nano（16B）的 36.8% 与 π0.5 的 28.0%；DROID 32 步约 2s@15Hz | 列为 E2 挑战者：联合预测视频/动作且已被公开赛队用于 32 任务；但许可证非 Apache，且 32 步/2s 对 30Hz 与延迟更重，默认不换 WLA |
| F9 | UnifoLM-WLA 仓库与项目页 | 仓库最后 push 2026-09-29，297 stars/41 forks，Apache-2.0；6B、约 2500h、64 任务；动态区域世界建模是 ER-Flow 光流提取动态区 + VQ-VAE 256 离散 token，由 VLM 预测未来动态 mask token，**不是 RGB 视频**；G1 配置 3 路图、60D state/54D action、chunk 30、image_size [336,448]、server 假定 BGR | WLA 无新版本；C9 不另建视频世界模型，只复用动态 mask 作为 C15 自校验；E2 仍需解决 4 路相机/43D/21D/BGR/pivot 语义 |
| F10 | RoboColosseum G1 fine-tune 榜与论文 | 6 个策略、5 任务、750 trials、每任务 100 条演示单独微调、每任务最多 25 次；WLA-G1 12% 全成（15/125）、44% 进度；washer 12/25、plate 3/25，其余 3 任务 0/25；其他策略全成 0/125、进度 13–23% | 提醒 WLA 零样本/单任务微调并不稳；但协议是任务专用微调且不是 UniBot 32 任务，不能直接外推；支持“跨任务共享信念/上下文”而非逐任务 bundle |
| F11 | RL 后训练文献：PLD、VLaRL、RLT、EXPO-FT、VLA-RL、FIND、Foresight Residual RL、Z-1 | 共同路线是冻结/少量更新 VLA，训练残差 actor、小 actor-critic、RL token 或偏好信号，再蒸馏回通用模型；需要可交互环境或高质量回放；在线全模型 RL 成本高、易分布漂移 | C18 取“离线元控制/保守 RL”，C3 取“条件残差 RL + 蒸馏”，不做在线 RL；C15/C18 需同一个 checkpoint 或确定性策略 |
| F12 | 记忆/建图文献：Ledger、OCC4M、RoboMemo、LaMem-VLA、HiMe、EPM、点级语义图 | 对象账本、3D/4D 对象中心记忆、状态头+冻结 writer、VLA 内潜在记忆等能提升长程/对象永久性；多数依赖在线检测/跟踪/VLM 或额外大模型，与本赛单模型/延迟冲突 | C19 设计成确定性账本 v0 与同 checkpoint 小头 v1；只保留对象/容器/可见性/last-seen 等决策必需状态，不做在线重感知栈 |
| F13 | found34 与 UnifoLM-Decoupled-WBT | found34 仍 MIT，push 2026-12-22；live flights CC-BY-4.0、31 eps；T06 30/30/40 仍为第三方转述官方细则，其余 inferred；UnifoLM WBT 解耦 RL 控制下半身/腰 50Hz、双臂外部指令，Apache-2.0，支持 MuJoCo/FSM 506 | found34 只作回放/诊断，不复制 32 bundle；WBT 说明 Unitree 底层栈确有 RL，但挑战策略不应在线 RL；T06 不能当真值 |

> 口径说明：F4–F7 主要来自 TabTabTab 公开复盘；其 31.6%/52.1 与官方榜的 10 次×5 类泛化协议不同，不能当作官方 SOTA。F10 的 RoboColosseum 是 5 任务单任务微调协议，不是 UniBot 32 任务。F11/F12 是设计依据而非直接可上线的挑战结果。

## 0.022 创新点清单 v6

状态：**★主推** / **○候选/支撑** / **↓降权**。每条统一给出：动机与差异、技术可行性、所需资源、落地步骤、主要风险。

### 0.022.1 主推与新增点详卡

| 点 | 动机与与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 主要风险 |
|---|---|---|---|---|---|
| **C15 共享信念与终止头 ★（升级主推）** | WLA 只有动作/语言条件，没有显式“现在哪一步、是否完成、是否该切换”；found34 的阶段监督有用但逐任务阈值脆弱；TabTabTab 说明“命名下一步”容易（93.7%）而“知道完成”难（17%→90%）。差异：在 WLA 同一 checkpoint 内共享输出**相位后验、完成/终止概率、进度、卡住/故障、下一子任务、预测动态 mask**，不再另起在线分类器 | WLA 特征 + GRU/2 层 transformer（≤30M）；先冻结 WLA 特征训练，再联合 LoRA/动作专家微调；标签来自 C17 合约、演示阶段切分、ER-Flow 动态区域、T06 视觉确认帧；每 chunk 决策点更新 | 32 数据集约 169h/32k eps（口径待 E1）；WLA 单 24GB 微调文档；头训练约 20–50 GPU·h，E9 约 30 GPU·h | ① E1 生成事件/子任务标签；② 先训冻结特征小头；③ E9 测相位/终止/进度/切换；④ 消融 C18/C11/C5/C14；⑤ 并入 WLA 同一 checkpoint；⑥ 真机 T06 验证 | 标签噪声；干净训练 vs 扰动评测漂移；错误终止导致卡住或抢跑；WLA 特征是否足够；独立权重会触单模型边界 |
| **C18 离线 RL/SMDP 元控制器 ★（新增）** | 现有 C11 是确定性模式表；本项把“继续一小段、切换子任务、重试、重新定位、安全保持”统一为有限宏动作决策，用离线轨迹学何时切换/修复，替代手工阈值。差异：训练在离线 replay，在线只做小前向或确定性 DP，不做在线探索/梯度更新 | SMDP 决策边界每 τ 步或 C15 事件；状态 `(b_t, L_t, t_rem, fault, last_action)`；动作 `CONTINUE(τ)/SWITCH/RETRY/REGROUND/SAFE_HOLD`；奖励 `Δ里程碑/步骤分 + 成功奖励 − 时间 − 切换代价 − 安全惩罚`；可用表格 DP、IQL/CQL 或小型 Q 头；先离线回放验证 | 演示/失败回放；32 任务标签；found34 live flights 只作 eval；可先用 CPU/1 GPU 做离线 DP 与小头，无需在线真机 | ① 定义状态/宏动作/奖励；② 用 C17 里程碑离线标注；③ 训练 DP/CQL/IQL，划分任务/场景留出；④ 与固定阈值 C11 配对比较；⑤ 通过 G3 后再并入 checkpoint 或保留确定性 DP | 离线分布偏移/奖励投机；宏动作时长与 C5 chunk 耦合；错误切换比不切换更伤步骤分；标签依赖 C15/C17；若用学习策略需并入同一 checkpoint |
| **C19 对象中心语义账本/地图 ○（新增）** | 长程任务需要知道“物体在哪、在哪个容器里、何时见过、是否被遮挡”；直接上在线 SAM/VLM/跟踪器会违反单模型/延迟。差异：v0 是**确定性 JSON/graph 账本**（对象/区域/容器/可见性/last-seen/containment/关系/置信度），由 C15 相位/接触与动作结果更新；v1 才做同 checkpoint 的 slot/map 小头 | v0 纯 Python 状态机，0 GPU；v1 用 WLA 特征 + slot attention/图更新（≤10–20M）并入同 checkpoint；初始只维护任务必需实体，不做全景几何重建 | 0 GPU（v0）；1 GPU·天回放；v1 约 20–40 GPU·h；无需额外在线模型 | ① 定义最小 schema 与更新规则；② 从演示/C17 提取对象与容器标签；③ E11 回放测账本一致性与消融；④ 只把高置信条目喂 C17 提示/C18/C11；⑤ 若 v0 足够则永不上学习头 | 无检测器时对象绑定/跟踪会错；账本污染后难恢复；规则过细等同于手写状态机；schema 过复杂增加调试成本；v1 可能只背训练场景 |
| **C5 Plan-Cache + Short-Serve ★（升级）** | 原始 chunk=30 约 1s，反馈和 C15/C18 切换太慢；重算每步又延迟爆炸。差异：保留完整计划 H，只服务前 τ 步，尾部缓存 + 异步预取；事件触发失效。TabTabTab 以 H=32/τ=16 证明“隔次重算+缓存”可兼顾新鲜度与吞吐 | 要求客户端每次请求的 chunk 长度可配置/恒定声明；WLA H=30 取 τ=15/10；FLUX H=32 取 τ=16；缓存按端口隔离；C16 安全事件/C15 相位切换/C18 宏动作触发失效；p95/jitter 门控 | 1 GPU 基准日；日志/回放；无需重训 | ① E2 验证 `action_chunk_size` 是否允许固定短 τ；② 压测 τ=5/10/15/30 的 p95 与成功率；③ 实现 per-port plan cache 与预取；④ 注入 C15/C18/C16 失效事件；⑤ 测陈旧动作危害 | 接口可能要求 chunk 恒定；缓存尾部与当前观测漂移；失效/预取并发导致双峰延迟；C15 误判切换会频繁作废计划 |
| **C16 合规/服务/动作可信度壳 ★（升级）** | v5 已覆盖 9 项 conformance、端口隔离、延迟与安全包络；本项新增：动作反转/jerk 指标与 4-tap 平滑复刻、指令-观测夹爪/EE 故障检测、train/serve parity、双臂多端口并发、许可证账本（含 FLUX）和相对 τ 的延迟预算 | 纯 CPU/Python 包装层；numpy/torch 轻量统计；观测-指令一致性用阈值/EWMA；无需新权重；可读官方 PR #1 9 测试作 CI 起点 | 0 GPU；约 1–2 工程师周；CPU/日志盘；8 端口压测资源 | ① 落地 9 项 conformance + 扩展测试；② 8 端口并发/隔离；③ 延迟 p50/p95/p99 与 jitter、动作幅值/反转/jerk；④ 复刻 4-tap 滤波并对照真机；⑤ 夹爪/EE 指令-观测故障告警与安全 hold；⑥ train/serve prompt/相机/颜色/归一化 parity；⑦ 许可证 manifest | 安全壳误杀成功动作；阈值过保守；隐藏评分/可信度规则未知；动作统计指标与真机滤波耦合；FLUX 许可证非 Apache 需法务/组委会确认 |
| **C17 任务合约编译器 v2 ★（升级）** | v5 合约只有对象/阶段/谓词；本项为 C15/C18 增加**有序子任务、共享动词词表、终止谓词、里程碑奖励向量、三级上下文提示**（整任务 / 子任务序列 / 当前子任务+账本），并对错误子任务做鲁棒性测试。离线 LLM 只生成提案，不进在线 | 本地 LLM/规则 + JSON schema；输入任务名、数据 phrase、演示事件、T06 细则；输出带 `source/confidence`；用演示轨迹/视觉证据校验，人工兜底 | 1 张本地 GPU × 1–2 天；32 任务离线批量；无需真机 | ① 扩 schema；② 生成 32 份 v0 合约；③ 用 T06 与演示事件对齐；④ 生成三级提示与错误子任务测试；⑤ E9 消融上下文层级；⑥ 低置信仅作测试 | LLM 幻觉；31 个任务无官方细则；子任务切分与官方评分粒度不一致；错误谓词会放大 C18 奖励投机；提示过长会退化 |
| **C11 确定性执行层 ★（重构）** | 保留 TOD/SMDP/共享模式库；差异：从“用信念触发模式表”升级为 C18 的输出执行器，模式 `normal/regrasp/reposition/reground/recover/safe_hold` 共享，不含逐任务手写阈值；C18 可学习、C11 只做确定性落地与安全兜底 | Python 状态机 + 共享动作原语（重抓/回撤/换手/重新定位/保持）；触发来自 C18 与 C16；无需额外神经网络 | 1 GPU·天回放；found34 flights 仅 eval；接口不变 | ① 定模式/原语/状态转移；② 接 C18 与 C15；③ E5 回放测误报/一致率；④ 与固定阈值基线配对；⑤ 只保留 C16 安全包络为硬兜底 | 模式库覆盖不足；误报/振荡；人工干扰误判；修复动作可能把可完成任务带入更差状态 |

### 0.022.2 保留/降权/归档点

| 点 | v6 处理 | 动机/差异 | 可行性与资源 | 落地/风险摘要 |
|---|---|---|---|---|
| **C14 同模型候选选择** | = 保留 | 同一 WLA 多采样/前缀/温度，C15 信念重排；不跨模型 | K 倍推理开销；1 GPU 基准 | 测 K=1/2/4 净增益与 p95；风险是延迟抖动与候选相关性 |
| **C3 RL 残差** | ↓ 条件候补 | 在线 RL 不可行；仅当 E2 有稳定 WLA baseline、E12 有可信 sim 子集时做离线残差 actor/偏好优化，并蒸馏进同一 checkpoint | 多 GPU·天；需可交互环境/失败回放 | TabTabTab 32 任务 sim RL 已失败；若 sim-real gap 超阈值立即 kill；奖励投机风险 |
| **C6 指令鲁棒性** | ↓ 保持 | 演示自带多转述；改为留出转述 + 子任务/整任务对比 + 错误子任务测试，不大量造同义句 | 0–1 GPU·天；manifest phrase | 防过拟合；官方措辞未知；区分整任务与子任务指令 |
| **C9 世界模型** | ↓ 保持 | WLA 自带动态区域 mask token；不建独立 RGB 视频世界模型，只把动态 mask 作为 C15 自校验特征 | 0 额外模型；只做评测 | 复用内部特征；风险是特性不可得/延迟，不重复计入收益 |
| **C1 数据/版本/许可证** | ★ 保留并扩 FLUX | 32k vs 33k 对账；32 数据集 license/revision 全审；WLA/FLUX/模板/found34 许可账本 | 2 工程师日；HF/API/磁盘 | 版本漂移；模板无 LICENSE；FLUX Kommunity License 与赛事兼容性需确认 |
| **C2 外观/背景泛化** | ○ 保留 | 按官方 5 类泛化做变体与干扰注入；优先评测与轻量增强 | 0–1 GPU 训练增量 | 变体失真；真机桌面/颜色通道一致性 |
| **C13 EvalBandit** | ★ 保留，增功效纪律 | 每日时段、多提交取最优；arms 含 WLA/FLUX checkpoint、τ、C15 阈值、C18 版本；加入 17% 翻转率与 100 eps 幂分析 | 日志/少量真机时段 | 方差误判；规则修订；配置可追溯 |
| **C12 仿真复刻** | ○ 低优先 | 仅在 E3/E12 暴露明确缺口时试点；不再作为 RL 前置主项 | 1 GPU·天级 | Sim2Real 风险；投入产出低 |
| **C4/C7/C8/C10** | 归档/并入 | C4/C8 作 SceneKeeper 组件；C7 语料/双臂先验拆入 C1/C15；C10 并入 C16 | 无新增 | 不单列在线模块 |
| **found34 bundle** | 禁止复制 | 32 任务独立 bundle/路由是反例；只保留 live flights 诊断 | 仅 eval | 许可仅 CC-BY-4.0；规则灰区；自报成绩非官方 |

## 0.023 主推方案 v6 架构与伪代码

### 0.023.1 在线路径（单 checkpoint + 确定性壳）

```
PolicyService（每端口一实例/共享后端按端口隔离）
obs(4 cams + 43D state + lang)
  ─▶ C16.validate / RGB↔BGR 规则 / token / train-serve parity
  ─▶ WLA-1.0 单 checkpoint 前向
        ├─ action plan  (EE 21D 或 joint 23D；H=30 或微调配置)
        ├─ C15 共享信念头 → b_t = (phase, p_done/term, progress, stuck/fault, next_subtask, dyn_mask)
        └─ C19 v1 可选 slot/map 头 → L_t（v0 则为确定性 JSON 账本）
  ─▶ C18 元控制器（触发点：τ 边界 / C15 事件 / fault / 时钟）
        u_t ∈ {CONTINUE(τ), SWITCH, RETRY, REGROUND, SAFE_HOLD}
        （同一 checkpoint 小头前向，或纯确定性 DP；离线训练）
  ─▶ C11 执行层：共享模式 normal/regrasp/reposition/reground/recover/safe_hold
  ─▶ C5 Plan-Cache/Short-Serve：服务前 τ 步、缓存尾部、异步预取、事件失效
  ─▶ C16.sanitize / 动作统计 / 安全包络 / 日志 → pack(action_chunk, token)

离线（不进入 get_action 网络/import 路径）：
  E1 数据/许可/规则 ─▶ C17 合约 v2（子任务/终止/里程碑/三级提示）
  ─▶ C15 标签提案 + C18 奖励/离线数据
  found34 live flights（仅 eval）─▶ E5/E6/E11 回放诊断
  E12 可信 sim 子集 ─▶（仅条件）C3 残差 RL ─▶ 蒸馏进 WLA checkpoint
```

### 0.023.2 C18 离线 SMDP 训练/推理伪代码

```text
# 决策点 t_k：每 tau 步、C15 相位变化、fault、剩余时间阈值
s_k = [b_t, L_t, remaining_steps, fault_flags, last_mode, action_stats]
u_k ∈ {CONTINUE(tau), SWITCH(next_subtask), RETRY, REGROUND, SAFE_HOLD}
r_k = Δmilestone_score + success_bonus - c_time*Δsteps
      - c_switch*1[SWITCH/RETRY/REGROUND] - c_safety*unsafe(event)
离线：
  D = demonstrations ∪ replay_failures ∪ perturbed_replay
      ∪ (可选) trustworthy_sim; found34_flights 仅作 eval 分布
  用 C17 里程碑/终止谓词与视觉证据计算 r_k，标 source/confidence
  训练 tabular DP / IQL / CQL（小 Q 头；任务/场景/扰动分折留出）
  若接入在线：Q 头并入 WLA 同 checkpoint 或整体蒸馏；不得外挂独立模型
在线：
  u_k = argmax_a Q(s_k, a) + mask_invalid(a)   # 无探索、无梯度更新
  若 Q 不确定或输入越界：退化为确定性保守规则/Safe-Hold
```

### 0.023.3 C5 Plan-Cache/Short-Serve 伪代码

```text
# 每端口状态：plan_tail, plan_age, last_obs_hash, invalidated
on_request(obs, token):
  C16.validate(obs, token, parity)
  if not cache.valid or cache.invalidated or decision_boundary(obs):
      plan = WLA.plan(obs, lang)             # H=30；FLUX 证据 H=32
      cache.tail = plan[tau:]                # WLA tau∈{15,10}；FLUX 证据 tau=16
      cache.head = plan[:tau]
  action = cache.head
  if C15/C18/C16 事件 or C11 模式改变: cache.invalidated = True
  prefetch_next_plan_async_if_safe()
  return C16.sanitize(pack(action, token))
```

> 备注：C5 的 τ 必须满足接口约束并保持每次返回 chunk 长度一致；若接口不允许动态截断，则用固定短配置。Plan-Cache 的目标是降低 p95/jitter，而非隐藏计算或输出陈旧动作；任何 invalidation 都要以 C16 安全 hold/确定性原语兜底。

## 0.024 接口与评测事实（E2 前必须对齐）

| 项 | 挑战接口 | WLA / 公开证据 | v6 要求 |
|---|---|---|---|
| 输入相机 | 4 路 RGB `[480,640,3]`：`cam_left_high/right_high/left_wrist/right_wrist` | WLA G1 配置只用 3 路（head_left + 双腕），server 假定 BGR，`image_size=[336,448]` | E2 做 RGB/BGR 颜色块 smoke、3 vs 4 路对比；只声明实际使用相机；4 路需微调而非改 key |
| 状态 | 43D：双臂 14 + EE 12 + gripper 2 + lower_body 15 | WLA 统一 60D；G1 额外要求左右 EE 6D；`state_mask` 标可用 | xyz+rpy → xyz+rot6d；不把缺失量填活性值；验证 EE 基准/偏移 |
| 动作 | `ee` 21D（左右 EE 12 + gripper 2 + pivot 7）或 `joint` 23D | WLA 54D unified action；输出 EE + lower_body/base/pivot；G1 7 维手臂关节是否进统一动作仍有限制（历史 issue #19） | E2 选 `ee` 并核对 pivot 7 维语义；不能默认 WLA 原生输出 joint 23D |
| 指令/评测 | episode 级 `language`；32 任务×10 次；5 类泛化各 2 次；180s；失败仍计步骤分 | TabTabTab 32 任务各 1 次、8 机器人并发；官方 32k vs 第三方 33k | 先用留出转述、子任务/整任务/错误子任务做测试；不把第三方现场分当官方榜 |
| 服务 | N 台机器人、多端口；README §6 记录延迟与动作统计可信度 | TabTabTab 8 lanes 4h、每路 1 H20 策略、约 1s/次；真机有 4-tap 平滑 | C16 做 8 路并发/隔离、延迟 p95/p99/jitter、动作反转/jerk、故障检测 |
| 单模型 | 在线一个 checkpoint；辅助头/外挂编排器边界需确认 | TabTabTab 使用第二 Qwen3.5-9B 编排器并获现场评分，是否满足规则未知 | 默认最严：C15/C18/C19 v1 同 checkpoint 或确定性；E1 书面问组委会 |

## 0.025 单模型合规检查表（提交前逐项打勾）

- [ ] 在线 `get_action` 只前向一个 WLA checkpoint；C15/C18/C19 v1 若为学习模块，必须并入同一 checkpoint 或蒸馏，禁止第二套任务模型。
- [ ] C14 候选只来自同一 WLA 的不同采样/前缀/温度；不跨模型。
- [ ] C11 为确定性模式表/规则；若学习则蒸馏回同一 checkpoint。
- [ ] C17 离线 LLM 不进入提交镜像 import 路径、不需要网络；输出带 `source/confidence`。
- [ ] 不复制 found34 的 32-task bundle；不按任务加载独立权重。
- [ ] C19 v0 无权重；v1 仅同 checkpoint slot/map 头。
- [ ] 录 WLA commit/hash/LoRA/数据集 revision/相机-状态-动作映射/pivot 语义/许可证；FLUX 若作备选，单列 Kommunity License 审计。
- [ ] 若使用外挂编排器/第二模型：未获组委会书面确认前不提交。

## 0.026 Go/No-Go 门槛（设计值，非官方标准）

- **G1（E2 底座适配）**：本地 Mock 与 9 项 conformance 通过；RGB/BGR 颜色 smoke 通过；3/4 路、EE 状态映射、pivot 语义验证完成；8 端口并发/状态隔离通过；p95/jitter 相对 τ 满足预算（目标在 E2 实测后锁定，不用拍脑袋的固定 200ms）。
- **G2（E9 C15）**：相位准确率 >70%；终止 precision ≥85%、recall ≥80%、错误终止 <10%；进度与事件标签相关性 >0.6。不达标则降级为连续进度/确定性切换，不官推 C15 终止。
- **G3（E5 C18/C11）**：配对留出回放上比固定阈值基线步骤分 +≥3；错误切换 <5%；不安全动作不增加；状态机回放一致率 >80%。不达标则只用确定性 DP/C11，不上学习 Q 头。
- **G4（E7 C5）**：τ=15/10（WLA）或 16（FLUX 备选）在目标并发下 p95/jitter 无双峰；C15/C18/C16 失效事件无陈旧动作危害。不达标则退回固定短 chunk。
- **G5（E8 C14）**：K 候选净增益 >0 且 p95 不超预算；否则 K=1。
- **G6（E11 C19）**：账本一致性 >90%；消融相对无账本提升 ≥2 步骤分或显著降低错误切换；否则只保留 v0 规则账本，不上学习头。
- **G7（E10 C16）**：危险动作漏检为 0（回放集）；误杀成功动作 <2%；夹爪/EE 指令-观测故障可检出并安全 hold。
- **G8（E12 C3）**：只有在可信 sim 子集上残差 RL 的闭环增益能经蒸馏迁移到真机且不增加越界动作时才启用；否则永久归档。

## 0.027 实验计划 E1–E12（先零真机成本）

| 编号 | 实验 | 产出/判据 | 依赖 |
|---|---|---|---|
| E1 | 数据/许可/版本/规则审计与对账：32 数据集 license/revision；32k vs 33k；官方登录后细则；PR #1 来源；单模型边界书面询问；FLUX 许可 | 许可账本；口径说明；官方/第三方/inferred 标签表；组委会回复留档 | 无 |
| E2 | **WLA/FLUX 适配 spike + 底座打分卡**：mock、9 conformance、RGB/BGR、3 vs 4 路、43D/21D 与 pivot、24GB 微调、8 端口并发、延迟 | G1；WLA vs FLUX vs 备选打分卡；选型结论 | E1 部分 |
| E3 | 仿真复刻低优先 spike：仅当 E2/E12 暴露明确缺口；SpellRobot 字号块试点 | 仿真-真机误差/成本；no-go 即停 | 无 |
| E4 | 变体/干扰生成器 v2：5 类泛化×每任务≥2 配额；错误子任务/干扰注入 | 变体库；回放分布；SPMD 切片 | E1 |
| E5 | **C18/C11 离线回放与离线 RL**：固定阈值 vs DP vs CQL/IQL；任务/场景留出；found34 仅 eval | G3；错误切换/步骤分/一致性；是否需要学习头 | E4/E9 |
| E6 | EvalBandit dry-run + C16 CI：PR #1 9 测试 + 扩展测试；提交日历；17% 翻转率与约 100 eps 功效分析 | 9+测试全过；日历方差报告；统计功效表 | E2/E1 |
| E7 | **C5 chunk/Plan-Cache/latency/jitter**：WLA τ=5/10/15/30；FLUX τ=16 对照；8 路并发；失效与陈旧动作注入 | G4；每任务族 τ/p95/jitter 表；缓存失效策略 | E2 |
| E8 | C14 同模型候选选择离线+回放：K=1/2/4；C15 重排；C16 限流 | G5；净增益/p95 | E2/E9 |
| E9 | **C15 共享信念头离线可行性**：冻结 WLA 特征 + 小头；C17 标签 + 动态 mask + 事件标签；消融 | G2；相位/终止/进度/切换指标 | E1/E2 |
| E10 | C16 对抗与故障测试：NaN/Inf、相机缺失、token 错、超时、端口串状态、动作突变、夹爪-观测不一致、人工干扰、安全 hold | G7；安全包络回放；平滑良构保持轨迹 | E2 |
| E11 | **C19 语义账本 v0 回放与 v1 小头探针**：对象/容器/可见性/containment；消融 | G6；一致性；错误切换/步骤分变化 | E4/E9 |
| E12 | （仅条件）C3 可信 sim 残差 RL：小规模闭环、蒸馏进 WLA、sim-real 对照 | G8；不达标 kill；否则限量启用 | E2/E3/E4 |

## 0.028 资源与算力估算（计划值，E2 实测后修正）

| 项 | 估算 | 说明 |
|---|---|---|
| 数据 | 官方口径 32,000 eps/169h；TabTabTab 第三方口径 33,000 演示/每任务 2–11h | 先对齐口径；32 数据集逐项 revision/license；外部训练数据需规则确认 |
| WLA 推理/微调 | 6B；官方称单 24GB 可微调 action expert/LoRA；8 端口推理显存与延迟待测 | 不从头训练；先冻结特征，后小规模 LoRA/动作专家 |
| C15/C18/C19 头 | C15 ~20–50 GPU·h；C18 离线 DP 可 CPU，小 Q 头 1 GPU·天；C19 0 GPU（v0）/20–40 GPU·h（v1） | 以 E9/E5/E11 为准；全部同 checkpoint 或确定性 |
| C17 离线 LLM | 1 张本地 GPU × 1–2 天 | 离线运行；输出必须用演示/视觉/官方文本校验 |
| C16 | 0 GPU；约 1–2 工程师周 CPU/日志/CI/8 端口压测 | 9 项 PR #1 测试 + 扩展测试；许可证账本 |
| FLUX 备选 | 7B；DROID 32 步约 2s@15Hz；Kommunity License | 只在 E2 分高于 WLA 且许可/延迟过关时使用；不默认主推 |
| 真机 | 调试通道每日 10 eps/任务；计分每日时段 | TabTabTab 17% 翻转率提醒：小样本成功差不可信；复核需约 100 eps 量级 |
| 第三方参照成本 | TabTabTab 128k steps、8×H100 约 21 天、约 $6.7k、18.3M 帧/667GB | 仅作规模参照，不代表我们计划；不将 sim RL 计入主线预算 |

## 0.029 风险与开放问题

| 风险 | 影响 | 触发/缓解 |
|---|---|---|
| 官方榜/规则证据受限 | 高：权威分数与条款可能变化 | 直连 567 已记录；代理快照仅作内容交叉；E1 注册后补官方细则；不宣称今日取得 raw 哈希 |
| TabTabTab 口径非官方 | 高：31.6% 是单次现场 32 任务，不是 10 次×5 类泛化 | 只作为机制与工程证据；不与官方榜直接比较 |
| 单模型边界（辅助头/外挂编排器） | 高：C15/C18/C19 或第二模型可能被判违规 | 同 checkpoint/确定性 DP；C17 离线；E1 书面确认；默认最严 |
| WLA 32 任务成功率未知 | 高：可能低于榜前模型 | E2 小规模真机/调试；预设 FLUX/其他官方模型回退；不把 WLA 当答案 |
| WLA 接口不匹配 | 高：4 路/43D/21D/RGB-BGR/pivot 任一错都会系统性失败 | E2 smoke 锁定；4 路需微调；pivot 语义先验 |
| TabTabTab 说官方给 33,000 演示 | 中：与官方 32,000/169h 不符 | E1 对账；可能是口头口径/含额外数据；不直接写进训练预算 |
| C15 终止误判 | 高：错误 SWITCH 会打断可完成步骤 | G2；保守阈值/弃权；C18 保守预算；E9 留出扰动 |
| C18 离线 RL 分布偏移/奖励投机 | 高：离线 Q 高估、反复重试或假切换 | 保守 CQL/IQL、小头、不确知退化 DP、奖励审计、G3 配对回放 |
| C19 账本错误/污染 | 中：错对象/容器绑定导致 reground 错 | v0 最小 schema、置信度、E11 一致性门槛；错误时回退到当前观测 |
| Plan-Cache 陈旧/双峰延迟 | 高：违反 §6 与安全 | C5 τ 对齐、失效事件、安全 hold、E7 p95/jitter 压测 |
| 动作抖动/滤波与真机差异 | 中：训练-仿真-真机动作分布不同 | C16 统计 4-tap 滤波、反转/jerk、parity；E2 真机复刻 |
| 夹爪/传感器故障 | 中：指令-观测不一致会静默失败 | C16 EWMA/状态机检测；live alert；安全 hold；复测留痕 |
| FLUX Kommunity License | 中：权重许可非 Apache，赛事合规不确定 | 只作 E2 备选；E1 法务/组委会确认；默认 WLA 底座 |
| found34/T06 偏差 | 中：只 T06、第三方转述、自报 | 不作官方真值；live flights 仅 eval；不复制 32 bundle |
| RoboColosseum 误外推 | 中：5 任务单任务微调 vs UniBot 32 任务 | 仅作“WLA 微调并不稳”的风险提示，不作挑战成绩 |
| 17% 场景翻转与评测方差 | 中：小样本/单次提交误判 | E6 功效分析；约 100 eps 量级复核；EvalBandit 多配置留痕 |
| 32 数据集许可/修订未全审 | 中：再分发/训练合规 | C1 逐项审计；模板无 LICENSE 保留归属 |

## 0.030 来源（检索日期 2026-12-24；直连受限时注明代理）

**官方与赛事**
1. 官方榜单页面（代理读取）：https://r.jina.ai/https://unibot.unitree.com/leaderboard.html
2. 官方榜单 JSON（今日直连 HTTP 567）：https://unibot.unitree.com/leaderboard_data.json
3. 官方挑战页：https://unibot.unitree.com/challenges.html
4. 主手册（r3 2026-12-23 快照；今日登录墙）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. FAQ（今日登录墙）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. 官方提交仓库：https://github.com/unitreerobotics/unibot_submission
7. 提交 README：https://github.com/unitreerobotics/unibot_submission/blob/main/README.md
8. 接口 conformance 测试 PR #1（open）：https://github.com/unitreerobotics/unibot_submission/pull/1
9. HF 官方数据集合集：https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
10. HF `unitreerobotics` 数据集 API：https://huggingface.co/api/datasets?author=unitreerobotics

**WLA / FLUX / 其他模型与榜单**
11. UnifoLM-WLA 仓库：https://github.com/unitreerobotics/UnifoLM-WLA
12. UnifoLM-WLA-1.0-Base：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
13. WLA 项目页：https://unigen-x.github.io/unifolm-wla.github.io
14. WLA G1 配置：https://github.com/unitreerobotics/UnifoLM-WLA/blob/main/unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml
15. WLA Unitree action server：https://github.com/unitreerobotics/UnifoLM-WLA/blob/main/model_server/action_server_wbc_msgpack_unitree.py
16. FLUX 3 Action 模型页：https://bfl.ai/models/flux-3-action
17. FLUX 3 Action 发布博客：https://huggingface.co/blog/black-forest-labs/flux-3-action
18. FLUX Action 代码：https://github.com/black-forest-labs/flux-action
19. RoboColosseum G1 fine-tune 榜：https://robocolosseum.ai/leaderboard?robot=g1&track=fine-tuning
20. RoboColosseum 论文：https://arxiv.org/html/2611.02497v1
21. DreamZero 论文：https://arxiv.org/abs/2602.15922
22. DreamZero 项目页：https://dreamzero0.github.io/
23. UnifoLM-Decoupled-WBT：https://github.com/unitreerobotics/unifolm-decoupled-wbt

**第三方复盘与公开案例**
24. TabTabTab UniBot 复盘（2026-12-18）：https://tabtabtab.ai/blog/unibot-challenge
25. TabTabTab 复盘全文代理：https://r.jina.ai/https://tabtabtab.ai/blog/unibot-challenge
26. found34 仓库（MIT）：https://github.com/palontologist/unibot-muscle-memory
27. found34 模型：https://huggingface.co/palontologist/found34-muscle-memory
28. found34 live flights（CC-BY-4.0）：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
29. found34 T06 scoring 第三方文件：https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/tasks/G1_Dex1_ColorArrangement/scoring.json
30. found34 router index：https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/router_index.json

**RL 后训练与记忆/语义建图文献**
31. PLD（ICLR 2026）：https://proceedings.iclr.cc/paper_files/paper/2026/hash/163a875ab0c2631ed30b7435c4c9b8f1-Abstract-Conference.html
32. VLaRL：https://arxiv.org/abs/2609.30868
33. RLT：https://arxiv.org/abs/2604.23073
34. EXPO-FT：https://arxiv.org/abs/2605.25477
35. VLA-RL（IEEE）：https://ieeexplore.ieee.org/document/11776895
36. FIND：https://arxiv.org/abs/2609.32069
37. Foresight Residual RL（IEEE）：https://ieeexplore.ieee.org/document/11777179
38. Z-1：https://arxiv.org/abs/2606.31846
39. Ledger：https://arxiv.org/abs/2609.34554
40. OCC4M：https://arxiv.org/abs/2609.28798
41. RoboMemo：https://arxiv.org/abs/2612.14388
42. LaMem-VLA：https://arxiv.org/abs/2607.07608
43. HiMe：https://arxiv.org/abs/2607.03449
44. 点级语义地图：https://arxiv.org/abs/2610.31476

> 核验说明：2026-12-24 直连官方 leaderboard JSON 与 HTML 均返回 HTTP 567，榜单内容通过 r.jina.ai 代理核对；因此不能复核前轮 44,950B raw JSON 的 SHA-256，也不将代理文本当作原始字节。PR #1 为未合入的 open 提交（2026-12-22），v5 的“issue #1”表述已更正。T06 scoring、found34 自报与 TabTabTab 现场分均为第三方来源，不写入官方榜单事实。

## 0.031 本轮一句话押注

**以 `UnifoLM-WLA-1.0-Base` 为唯一在线底座，把 C15 的“子任务/终止/进度/动态区域”共享信念头、C18 的离线 RL/SMDP 元控制（`CONTINUE/SWITCH/RETRY/REGROUND/SAFE_HOLD`）与 C19 的确定性语义账本（v0）接成一条闭环决策链，再用 C5 Plan-Cache、C16 合规/故障壳与 C17 离线合约 v2 兜住延迟、单模型与标签可信度；先通过 E2/E9/E5/E11 的 G1–G3/G6 阈值，未过门槛就不把 C18/C19 升为在线学习模块。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 主题 v6（承接 v5；灵感词：强化学习 / 上下文理解 / 语义建图）

> 检索/分析日期：2026-12-24。状态文件沿用 v5 主线（`UnifoLM-WLA-1.0-Base` 单 checkpoint + C15 共享信念头 + C11 SceneKeeper-DM + C16 合规壳 + C17 离线任务合约）；本任务提示称“第 1 轮”，本文按**承接 v5 的增量迭代 v6**处理，不推倒重来。
> 本轮不换主推，新增 **C18 离线 RL/SMDP 元控制器**、**C19 对象中心语义账本/地图**，升级 C15/C5/C16/C17/C11，C3 条件降权，FLUX 3 Action 作为 E2 挑战者而非默认底座。

## 一、先给直觉解释，再给严谨定义

### 1.1 直觉解释：三个词分别解决什么痛点

**强化学习**：在 UniBot 的 180 秒、32 任务、多端口、单模型约束下，想“在线 RL 一个 6B 策略”既不现实，也不合规。这里真正缺的不是“再学一个底层动作策略”，而是**元控制**：机器人做出了一小段动作后，应该继续当前子任务、切换到下一步、重试、重新定位，还是安全保持？这正是一个半马尔可夫决策过程（SMDP）：每次只决定一个持续 τ 步的宏动作，奖励来自任务步骤分、成功、时间和切换/安全代价。因为不能在线探索，RL 只能在**离线回放/仿真/失败轨迹**上学，再把小 Q 头并入 WLA 同一 checkpoint，或退化成一个确定性 DP。TabTabTab 的公开复盘恰好给出两条现实证据：他们放弃了 32 任务仿真 RL（忠实建景太慢、混合仿真没有迁移到真机），同时又说“编排器应与策略联合训练，并考虑 RL”——这说明 RL 应放在**决策层/编排层**，不是重训底层策略。

**上下文理解**：不是把任务提示写得更长，而是让模型在每一刻都知道“现在处于哪个子任务、这一步完成了吗、下一步是什么、哪些物体/容器状态变了”。TabTabTab 用 32 任务对照说明：整任务提示下 Pi0.5 在 ColorArrangement 的模拟进度只有 0.19、100 次成功 0 次；换成子任务提示后进度 0.76、成功 31/100。但更有意思的是，他们的 Qwen3.5-9B 编排器“命名下一步”准确率已有 93.7%，真正难的是**判断当前步骤是否完成**——早期只有 17% 能正确切到下一步，后期才到 90%。这把问题精确地落在 C15 的新增输出上：相位 + 完成/终止概率 + 下一子任务，而不是再多加一个 LLM。

**语义建图**：这里的“图”不是在线跑 SAM/SLAM/VLM 的几何重建，而是**对象中心的任务账本**：目标块在哪里、在哪个杯子/盒子里、最后一次看见是什么时候、是否被遮挡、和哪个容器/区域有 containment 关系。它由观测、动作结果和 C15 信念更新；v0 是纯确定性 JSON/graph，不加载任何额外模型；v1 才可以做成 WLA 同 checkpoint 的 slot/map 小头。原因是 UniBot 只给 4 路 RGB + 43D 本体状态，没有深度/力矩/触觉，且单模型与延迟是硬约束；把外部检测/跟踪栈搬进来，收益未必抵得上合规与抖动风险。

**三个词合起来**：C15 用上下文理解输出“现在到哪、做完没有”，C19 用语义账本保存“物体/容器状态”，C18 用离线 RL 学“下一步宏动作”；C11 只做确定性执行，C5 做计划缓存/短服务，C16 做合规、延迟与故障壳，C17 离线把任务和子任务编译成合约/奖励/测试。这样“强化学习”被收敛为可离线验证的元控制，“上下文理解”被收敛为可测的信念与终止，“语义建图”被收敛为低成本的账本状态，三者都不破坏单模型主线。

### 1.2 严谨定义

#### 2.1 受约束的有限时域 POMDP

设回合长度 \(T=180s\)（约 30Hz 控制），观测 \(o_t=(s_t,I_t^{(4)},\ell)\)：\(s_t\in\mathbb{R}^{43}\)，\(I_t^{(4)}\) 为 4 路 `[480,640,3]` RGB，\(\ell\) 为 episode 级语言。唯一在线策略 checkpoint 为 WLA \(\pi_\theta\)，输出动作块 \(A_t\in\mathbb{R}^{H\times 21}\)（`ee` 空间，或任务配置的 `joint` 23D）。定义：

- **C15 信念**：\(b_t=f_\theta^{15}(h_t)=(\hat p_t,\hat q_t,\hat g_t,\hat r_t,\hat f_t,\hat n_t,\hat m_t)\)，分别为相位后验、当前子任务完成/终止概率、进度、卡住/故障概率、下一子任务、预测动态区域 mask。
- **C19 账本**：\(L_t=\operatorname{Update}(L_{t-1},o_t,a_{t-1},b_t)\)，v0 为确定性图更新；v1 为同 checkpoint 的 slot/map 头。
- **C18 宏动作**：\(u_t\in\mathcal{U}=\{\text{CONTINUE}(\tau),\text{SWITCH},\text{RETRY},\text{REGROUND},\text{SAFE\_HOLD}\}\)，在决策边界 \(t_k\)（每 \(\tau\) 步、相位变化、故障或时间阈值）选择。
- **C5 计划服务**：WLA 计划长度 \(H\)，每次只服务前 \(\tau\) 步，余下缓存；\(H\) 与 \(\tau\) 解耦，事件触发失效。
- **硬约束**：在线只前向一个 checkpoint；C17 离线 LLM 不进入 `get_action`；多端口状态隔离；延迟/动作统计稳定；禁止在线梯度更新。

#### 2.2 C15 共享信念与终止头（升级）

\[
b_t=f_\theta^{15}(h_t),\quad
\mathcal{L}_{15}=\mathcal{L}_{\text{phase}}+\lambda_1\mathcal{L}_{\text{done/term}}+\lambda_2\mathcal{L}_{\text{progress}}+\lambda_3\mathcal{L}_{\text{next}}+\lambda_4\mathcal{L}_{\text{stuck/fault}}+\lambda_5\mathcal{L}_{\text{dyn-mask}}.
\]

标签来源按可信度分层：官方 T06 细则/视觉确认帧 > 演示轨迹事件/阶段切分 > C17 高置信合约提案 > 低置信推断（仅测试）。输出“完成/终止”必须带校准与弃权：当 \(q_t\) 不确信或与视觉/动态 mask 证据冲突时，C18 不得 SWITCH，保持当前子任务或进入安全保持。验收阈值（设计值）G2：相位准确率 >70%，终止 precision ≥85%、recall ≥80%、错误终止 <10%，进度相关性 >0.6。

#### 2.3 C18 离线 RL / SMDP 元控制器（新增）

在决策边界 \(t_k\)，定义状态
\[
s_k=(b_{t_k},L_{t_k},T_{\text{rem}},f_{t_k},m_{t_k},z_{t_k}),
\]
其中 \(m\) 为上一模式，\(z\) 为动作统计/夹爪-观测一致性等故障特征。宏动作 \(u_k\in\mathcal{U}\) 持续到下一决策点，奖励
\[
r_k=\Delta \text{milestone\_score}+\mathbb{1}[\text{success}]-\lambda_t\Delta t-\lambda_s\mathbb{1}[\text{switch/retry/reground}]-\lambda_{\text{safe}}\cdot \text{unsafe}.
\]
离线数据 \(D=D_{\text{demo}}\cup D_{\text{fail/replay}}\cup D_{\text{perturb}}\cup(\text{可选})D_{\text{sim}}\)；found34 live flights 仅作为留出评估分布。先训练表格 DP/Tabular Q 或保守离线 RL（IQL/CQL）小 Q 头，留出整任务/场景/扰动切片做配对评估；**不做在线探索**。在线：
\[
u_k=\arg\max_{a\in\mathcal{U}_{\text{valid}}(s_k)} Q_\phi(s_k,a),
\]
不确知或越界时退回确定性保守规则/Safe-Hold；若用学习 Q 头，必须并入 WLA 同 checkpoint 或蒸馏，否则只保留确定性 DP。验收 G3：相对固定阈值基线步骤分 +≥3，错误切换 <5%，不安全动作不增加，回放一致率 >80%。C3 的残差 RL 仅在 E12 可信 sim 子集且蒸馏迁移成立时条件启用，否则归档。

#### 2.4 C19 对象中心语义账本/地图（新增）

v0 定义最小图 \(L_t=(O_t,R_t,\text{Rel}_t)\)：

- 对象节点 \(o\)：类别、实例 id、属性（颜色/形状）、置信度、last_seen、可见性；
- 区域/容器节点 \(r\)：桌面区域、盒子/杯子/盘子、capacity/角色（目标/来源/障碍）；
- 关系边：`in/on/near/contains/left_of/right_of`、手-物抓握关系、归属任务子目标；
- 更新：观测外观/位置（不引入在线检测器，可从标注/轨迹/C15 特征提取）、动作结果、C15 相位/接触；
- 查询：给 C17 上下文提示、给 C18 状态、给 C11 重定位/reground。

v1 才允许用 WLA 特征 + slot attention/图更新小头（≤10–20M），与 C15 共享主干并并入同 checkpoint；不得引入在线 SAM/VLM/LLM/跟踪器。验收 G6：账本一致性 >90%，消融相对无账本提升 ≥2 步骤分或显著降低错误切换；v0 足够时不上 v1。

#### 2.5 上下文理解的三级表示

- **L0 整任务**：原始任务名/语言（官方输入）。
- **L1 子任务序列**：C17 合约给出的有序子任务列表与共享动词词表；用于让策略知道下一步。
- **L2 当前子任务 + 账本**：当前相位、完成/终止概率、C19 账本摘要、剩余时间、故障标志；用于 C18/C11 决策。

训练/评测必须做三类对照：整任务 vs 子任务序列 vs 当前子任务+账本；正确子任务 vs 错误/缺失子任务；留出转述 vs 训练措辞。否则无法区分“模型真的理解了上下文”还是“背了任务名”。这与 TabTabTab 的 32 任务对照组一致，也避免 v5 中 C6 的“造同义句”浪费。

#### 2.6 单模型与 Plan-Cache 约束

- **单模型**：在线仅一个 WLA checkpoint；C15/C18/C19 v1 必须同 checkpoint/同前向或蒸馏；C11 为确定性表；C14 只能同模型采样；C17 离线。TabTabTab 在评测日使用 FLUX + 第二个 Qwen3.5-9B 编排器并获现场评分，但这是第三方做法，不代表官方允许；E1 必须书面确认“外挂编排器/辅助头”边界，未确认前按最严解释实现。
- **Plan-Cache**：WLA H=30 取 τ=15/10（必须整除并符合接口恒定 chunk 约束）；FLUX H=32/τ=16 是第三方证据。缓存需按端口隔离，在 C15 相位切换/C18 宏动作/C16 安全事件后失效；无效时输出确定性安全原语/保持，不能输出陈旧动作。

## 二、本轮核实到的事实（截至 2026-12-24）

1. **官方榜**：直连 `leaderboard_data.json`、`leaderboard.html` 今日均 HTTP 567（约 7.3KB 拦截页）；经 `r.jina.ai` 代理读取到 8 模型：MolmoAct/DexHacker 29.7/39.0，WALLOSS 28.5/38.9，DreamZero 27.9/37.9，spirit/VLAGO 25.9/34.4，DM 23.5/31.7，PI/RoboReasoner 22.8/30.6，GigaBrain 22.6/29.5，gr00t 20.5/28.1。前轮 44,950B raw JSON 的 SHA-256 今日不能复核，只确认代理内容一致，不宣称字节冻结。
2. **提交仓库**：`unitreerobotics/unibot_submission` 仍 2 commits（`edd0a1c9`，2026-08-21）、7 stars/7 forks、无 LICENSE；9 项 conformance 测试实际来自 **PR #1**（2026-12-22，open，未合入），v5 的“issue #1”表述本轮更正。
3. **官方数据/接口**：32 任务、约 32,000 episodes/169h；每任务 10 次、5 类泛化各 2 次、180s；最新公开数据集可见 2026-12-18 `unitree_pingpong_datasets`。WLA G1 配置只取 3 路图（左头+双腕）、60D state/54D action、chunk 30、image_size [336,448]，server 假定 BGR；挑战侧是 4 路 RGB、43D state、`ee` 21D/`joint` 23D。
4. **TabTabTab 公开复盘（2026-12-18）**：23 Oct 在杭州用 8 台 G1、每台 1 路（2×H20 策略+1×H20 编排器，共 24 GPU）、约 4h；32 任务各 1 次，31.6% 成功率、52.1 平均进度，19 个任务至少成功一次。**这是现场单次评测分，不是官方 10 次×5 类泛化榜。** 官方给 33,000 条遥操作演示（每任务 2–11h），与官方口径 32,000/169h 不一致，E1 对账。
5. **TabTabTab 子任务/编排器证据**：最终底座为 FLUX 3 Action WAM + Qwen3.5-9B LoRA 编排器（每 16 control ticks≈0.5s）；下一步命名准确率 93.7%，但步骤完成判断从 17%→90%；32 任务 Pi0.5 整任务 vs 子任务为 0.19 进度/0 成功每 100 vs 0.76/31；FLUX 子任务提示在 ColorArrangement 到 1.00。FLUX 计划 H=32 步，服务只返回 16 步，隔次重算、其余走缓存。
6. **TabTabTab 训练/真机证据**：真实数据 only；放弃 32 任务仿真 RL（忠实建景慢、混合仿真未迁移真机）；128k steps、8×H100 约 21 天、约 $6.7k、18.3M 帧/667GB；按数据量平方根采样；best checkpoint 用闭环真机选，开环误差不能预测闭环成功；早期 0% 来自 prompt/相机/归一化/超时/关节偏移等 setup bug。真机臂有 4-tap 移动平均（权重 0.4/0.3/0.2/0.1），策略指令方向反转率 61–69%，示范 <1%；live monitor 发现右夹爪指令闭合但观测仍张开，修复后重跑。约 17% 场景在两次运行间翻转，20 eps 可由运气摆动约 15 分，约需 100 eps 才有把握分辨 12 分差。
7. **FLUX 3 Action**：7B WAM，2026-09-22/23 发布；DROID 微调在 RoboLab-120 报 42.92%（Cosmos3-Nano 16B 36.8%、π0.5 28.0%）；权重为 FLUX Kommunity License v1.0（非 Apache），代码 Apache-2.0，文本编码器 Qwen3-VL-4B Apache-2.0；DROID 32 步约 2s@15Hz。列为 E2 挑战者，默认不换底座。
8. **WLA 与 RoboColosseum**：WLA 仓库最后 push 2026-09-29、297 stars/41 forks、Apache-2.0；6B、约 2500h、64 任务；动态区域建模是 ER-Flow 光流+VQ-VAE 256 离散 token 预测动态 mask，不是 RGB 视频。RoboColosseum G1 fine-tune 榜：WLA-G1 12% 全成（15/125）/44% 进度，washer 12/25、plate 3/25，其余 3 任务 0/25；其他 5 模型 0/125、进度 13–23%。协议是 5 任务每任务 100 条演示单独微调，不是 UniBot 32 任务，不能直接外推。
9. **RL/记忆文献**：PLD（ICLR 2026，残差 RL+蒸馏）、VLaRL、RLT、EXPO-FT、VLA-RL、FIND、Foresight Residual RL、Z-1 支持“冻结/少更新 VLA + 小残差/actor-critic + 蒸馏”，但需要可交互环境/高质量回放；Ledger、OCC4M、RoboMemo、LaMem-VLA、HiMe、EPM、点级语义图表明对象中心记忆/语义图有益，但多数依赖在线检测/VLM/额外大模型，与本赛单模型/延迟冲突。found34 仍 MIT，push 2026-12-22；live flights CC-BY-4.0、31 eps；T06 30/30/40 仍为第三方转述官方细则，其余 31 任务 inferred。UnifoLM-Decoupled-WBT（2026-12-10，Apache-2.0）把 RL 策略用于下半身/腰 50Hz，小队双臂外部指令，说明 Unitree 底层栈有 RL，但不改变挑战策略不做在线 RL 的结论。

## 三、对 v5 清单的修剪（v6）

**不推倒主推：C15 + C11 继续是主线；C16/C17 继续是合规/离线支撑；新增 C18/C19；C5 升级；C3 条件降权；C9/C6 维持降权；C1/C2/C13 保留；归档不变。**

- **+C18 离线 RL/SMDP 元控制器（★，新增）**：在 C15+C19+时间+故障上学习或 DP 计算 `CONTINUE(τ)/SWITCH/RETRY/REGROUND/SAFE_HOLD`；奖励=Δ步骤/里程碑+成功−时间−切换−安全；离线数据训练，不在线探索；小 Q 头同 checkpoint 或确定性 DP；G3 配对回放 +≥3 步骤分、错误切换 <5%。
- **+C19 对象中心语义账本/地图（○，新增）**：v0 确定性 JSON/graph（对象/区域/容器/可见性/last-seen/containment/关系/置信度，0 GPU）；v1 同 checkpoint slot/map 小头；不加载在线 SAM/VLM/LLM/跟踪器；G6 一致性 >90%，消融 +≥2 步骤分或显著减少错误切换。
- **C15 ↑（主推升级）**：从相位/进度/卡死头升级为相位+完成/终止概率+进度+卡住/故障+下一子任务+预测动态 mask；标签来自 C17、演示阶段切分、ER-Flow mask、T06 视觉确认帧；必须并入 WLA 同一 checkpoint；G2 增加终止 precision/recall 与错误终止门槛。
- **C5 ↑**：Plan-Cache + Short-Serve；WLA H=30、τ=15/10；FLUX 证据 H=32、τ=16；服务 τ、缓存尾部、异步预取、事件失效、安全兜底；E7 压测 p95/jitter 与陈旧动作。
- **C16 ↑**：在 9 项 conformance、8 端口隔离、延迟/动作统计上，新增动作反转/jerk、4-tap 平滑复刻、夹爪/EE 指令-观测故障检测、train/serve parity（prompt/相机/颜色/归一化/动作空间/超时）、FLUX 许可证账本；延迟目标改为相对 τ 的平滑预算而非拍脑袋固定 200ms。
- **C17 ↑**：合约 v2 增加有序子任务、共享动词词表、终止谓词、里程碑奖励向量、三级上下文提示（L0/L1/L2）、错误子任务鲁棒性测试、`source/confidence`；离线 LLM 不进在线。
- **C11 ↑**：成为 C18 的确定性执行器，共享模式 `normal/regrasp/reposition/reground/recover/safe_hold`；不含逐任务阈值；只在安全兜底保留 C16 硬约束；G3 误报 <5%、一致率 >80%。
- **C14 =**：同模型 K 候选，C15 重排，C16 限流；不跨模型。
- **C3 ↓ 条件候补**：不做在线 RL；仅 E12 有可信 sim 子集+残差 RL+蒸馏迁移才启用；TabTabTab 的 32 任务 sim RL 失败作为直接警示。
- **C6 ↓**：不大量造同义句；做留出转述+整任务/子任务/错误子任务对照。
- **C9 ↓ 维持**：不建独立 RGB 世界模型；复用 WLA 动态 mask 给 C15 自校验。
- **C1 ★ 扩 FLUX**：32 数据集 license/revision 逐项审计，32k vs 33k 对账，WLA/FLUX/模板/found34 许可账本。
- **C2/C13 保留**：C2 外观/背景变体；C13 加入 17% 翻转率与约 100 eps 功效纪律。
- **不复制 found34 的 32 任务 bundle/独立任务路由**；**不把 RoboColosseum 结果当 UniBot 结果**；**不把 TabTabTab 31.6% 当官方榜**。

## 四、主推方案 v6 的逻辑

**一句话：WLA-1.0 仍是唯一在线模型；C15/C19 在同一 checkpoint 内提供“到哪一步、做完没有、物体/容器在哪”的上下文，C18 离线学习“继续/切换/重试/重定位/安全保持”的宏决策，C5/C11/C16 负责把计划稳定、安全、合规地落到执行，C17 离线把 32 任务变成可测试的合约与奖励。**

为什么是它：

1. **与公开 32 任务证据一致**：TabTabTab 证明子任务提示比整任务提示更能跨任务共享（0.19→0.76 进度），且步骤完成判断是瓶颈（17%→90%）；这正好对应 C15 的终止/切换信念与 C17 的 L1/L2 上下文，而不是再堆一个在线 LLM。
2. **与 RL 文献及现实成本一致**：PLD/VLaRL/RLT 等都把 RL 放在残差/小 actor-critic/偏好层并要求蒸馏；在线 RL 6B 不现实。TabTabTab 放弃 32 任务仿真 RL 更说明“底层策略 RL”投入产出差；C18 取 SMDP 元控制/离线 DP 是最小可行 RL 形态。
3. **与语义地图文献和单模型规则一致**：对象账本/4D 记忆有效，但多数依赖额外检测/跟踪/VLM；C19 v0 确定性账本零 GPU、可审计，v1 并入同 checkpoint，避免第二模型与延迟抖动。
4. **与榜单和合规一致**：前 8 全是通才模型，显式中间监督与稳定执行比“换更大的新模型”更划算；WLA 是官方 Apache-2.0 6B 底座但 32 任务成功率未知，FLUX 虽在 TabTabTab 成功但权重非 Apache、延迟更重，因此先做 E2 打分卡，不盲目换底座。
5. **与失败证据一致**：found34 证明阶段监督有用、逐任务手写阈值脆弱；RoboColosseum 证明 WLA 单任务微调并不稳；17% 翻转率与开环失败证明必须闭环评测与统计纪律。因此 C15/C18/C19 先离线回放、配对评估与 G 门槛，再考虑真机/提交。

**执行顺序**：E1 数据/规则/许可/单模型边界 → E2 WLA（与 FLUX 挑战者）适配/颜色/3 vs 4 路/8 端口/延迟 → E9 C15 → E5 C18/C11 → E7 C5 → E11 C19 → E10 C16 → E12 C3。任一门槛不过则退回确定性/无该模块版本，不把未验证的学习组件带入在线提交。

## 五、仍未解决 / 下一轮前置

1. 官方主手册/FAQ 仍登录墙，每任务官方得分细则除第三方 T06 转述外未取得；N 台机器人数、相机物理布置、单模型对辅助头/外挂编排器的边界需 E1 书面确认。
2. WLA 在 32 任务上的真实成功率未知；4 路 vs 3 路、43D/21D 映射、RGB/BGR、`pivot` 语义、EE 基准/偏移、手臂关节是否进入统一动作需 E2 实测。
3. FLUX 3 Action 的 FLUX Kommunity License v1.0 与赛事/提交的兼容性未知；7B 32 步约 2s@15H 在 30Hz/延迟/8 端口下是否可行未知。
4. 官方 32,000 eps/169h 与 TabTabTab 33,000 演示口径不一致；演示是否即官方全部数据、是否有额外私有数据需确认。
5. C15 的终止/子任务标签质量依赖 C17 推断与 T06 少数真值；C18 的离线 RL 在分布偏移下可能高估 Q、奖励投机；C19 在无在线检测器时对象绑定/跟踪会错。三者必须按 G2/G3/G6 逐项消融。
6. 17% 场景翻转率提示小样本/单次真机提交不可信；约 100 eps 的功效纪律、调试通道 10 eps/任务的统计边界需 E6 细化。

## 六、检索与核验备注

- 本轮外部信息检索于 2026-12-24。官方榜直连 `leaderboard_data.json`、`leaderboard.html` 均被 HTTP 567 拦截（约 7.3KB），只能经 `https://r.jina.ai/` 读取代理内容并交叉核对；因此不能复核 v5 44,950B raw JSON 的 SHA-256。
- 已更正 v5 一处来源：9 项 conformance 测试是 `unitreerobotics/unibot_submission` 的 **PR #1**（2026-12-22，open，未合入），不是 issue #1。
- 不把 TabTabTab 的 31.6%/52.1 当官方榜；不把 found34/T06 第三方转述或自报成绩当真值；不把 RoboColosseum 5 任务单任务微调当 UniBot 32 任务；FLUX 许可证与单模型解释列为待确认项。
- 完整来源链接见产物区 0.030；所有外部事实均标注检索日期与代理/直连限制。

**当前方案的最大风险一句话：如果 C15 的终止/子任务标签不可靠、C18 的离线 RL 在分布偏移下学会错误切换或奖励投机、C19 账本在无额外感知时被污染，那么“上下文 + 语义账本 + 元控制”会从省成本变成增加延迟、合规模糊和步骤分倒退，而 WLA 在 32 任务上的真实成功率仍未验证。**
<!-- IDEA:END -->
