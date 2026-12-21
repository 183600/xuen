# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：动作分块 / 动态避障 / 并发推理）· UniBot 第 2 轮

> 检索日期：2026-12-21。上轮已锁定赛事主体（unibot.unitree.com 的 UniBot-V1：G1 平台、32 任务通才赛道），本轮先复核协议源码与最新公开状态，再把三个灵感词拧成一个执行层主轴。本轮不推倒 v1 清单，按"深化 + 修剪"推进：C7/C5 升格、C3 角色修订、C1/C2/C4/C6 保留微调。

## 1. 本轮核实（增量事实，均于 2026-12-21 检索，来源见产物区 §0）

- **排行榜**：公网仍显示"即将发布 Coming Soon"（leaderboard.html 静态页），"榜首 <30%"继续作为背景锚点而非实测数据。
- **挑战赛页**：确认 32 任务 / 32000 演示 / 169 小时；每任务存在"得分点（满分 100）Scoring Steps"板块——步骤分是每任务显式定义的评分点清单（具体条目动态加载，公网不可见，需登录后核查）。
- **协议源码级确认（unibot_submission：example_env.py / run_client.py / README）**，四条硬约束直接改写本轮研究方向：
  1. `action_chunk_size = T_a` 在 metadata 握手时一次性声明；每次 `get_action` 返回的每个动作数组 shape 必须精确等于 `(T_a, *per_frame)`，否则 `ACTION REJECTED` → **变长 chunk 被协议禁止**，"自适应分块"只能在内容层面做，不能在长度层面做。
  2. chunk 的 T_a 步按序全部执行完，评测器才发起下一次 get_action → **chunk 内盲执行是协议内定的**，"执行中途重规划"不存在；反应性的最小粒度就是 T_a 步。
  3. 可信度评估采集三要素：每步响应时延、时延波动、**返回动作的统计规律**（README §6 "statistical regularity of the returned actions"）→ 长程重复/冻结式 chunk 有被标记风险，hold 类机制必须有节制并留痕。
  4. `obs_delta_indices` 支持任意历史堆叠（如 wrist 图像 `[-3, 0]`）→ 免费的帧间运动线索；`image_resize` 由评测端先缩放再传输。
- **控制周期 τ_ctrl 未公开**（run_client.py 的 stub 不步进 T_a 次）→ 列为本轮新增头号待实测参数，它决定整个执行时序模型；可从会话内 get_action 间隔在线估计（EMA）。

## 2. 三个灵感词的语义展开与协议碰撞

- **动作分块**：chunking 自 ACT 起是 VLA 标配（时间一致性 + 摊销推理时延），但 chunk 边界的暂停/抖动与盲执行反应性损失是公认痛点。RTC（Black, Galliker, Levine；NeurIPS 2025；arXiv 2506.07339 本轮核实）给出推理时解法：执行当前 chunk 的同时生成下一个 chunk，冻结必执行前缀、inpainting 其余，对推理时延显著鲁棒。**但 RTC 的前提是每个控制步都能重新查询策略——UniBot 协议恰好砍掉这个前提**（每 T_a 步才能查询一次、T_a 会话级固定）。这把"分块反应性"从论文设定变成更尖锐的赛题约束，也逼出本轮主创新（§3/§4）。
- **动态避障**：UniBot 语境 = 人为干扰轴（人手/目标物中途移动）+ 干扰物轴（静态物被碰倒转动态）。经典解法是反应式控制层，但协议下 chunk 内无法反应——因此避障必须**前移到发射时刻**：对将要盲执行的 T_a 步做事前 CBF-QP 过滤 + 人手/障碍检测 + 避让（yield）行为。
- **并发推理**：单 session 节奏 = "盲执行 T_a·τ_ctrl + 等响应 t_inf"。t_inf 是机器人停摆等动作的时间，T_a·τ_ctrl 期间 GPU 空闲。N 端口并发靠连续批处理（vLLM 思想）解决；单 session 空闲窗口则可装进"预计算下一 chunk"（推测执行）与"k 候选 WM 重排"（测试时扩展）——上轮 C3 的时延矛盾由此消解。

## 3. 核心推演：把三个词拧成一个执行时架构

1. **反应延迟下界**：干扰随机落在 chunk 内 → 期望盲走 T_a/2 步 + 响应时延；前者只随 T_a 缩小，后者只有把推理"藏"进执行窗口才能压掉。
2. **T_a 定量权衡**：每调用墙钟 ≈ T_a·τ_ctrl + t_inf；T_a 大→摊销好但盲走多；T_a 小→反应快但每次付全价 t_inf。**若 t_inf 能被推测执行压到 ≈ 网络往返，T_a 就可降到 2–4 而不牺牲时间预算**——"推测执行买回反应性"是三个灵感词的交汇点。
3. **固定 T_a 下的四个合法分块旋钮**：① 内容结构化：前 L 步主动 + 其余 hold-pad，把"有效时域"做成不确定性驱动的自适应量（Diffusion Forcing 的 variable-horizon 思想背书，arXiv 2407.01392 本轮核实）；② 不确定性门控 hold（不确定时收缩主动段，代价是墙钟时间）；③ 干扰后 chunk 减速/限幅，降低盲走损伤；④ 只有推测失败才付全价 t_inf。
4. **推测分块执行（GHOST 主轴）**：chunk 执行后半段，用"若 chunk 按命令执行完的世界"为条件预计算下一 chunk——v0 条件 = 上帧真实图像 + FK 外推本体状态（RTC 式延迟条件化的 chunk 粒度适配），v1 可选加 WM 预测腕部帧；评测器带真实 obs 调用时先过 <30ms 验证门（本体一致性硬校验 + 视觉突变分）→ 通过直接返回（p50 时延崩塌式下降，可信度直接受益）；不通过才现场重算（恰好在该花算力的时刻），重算再兜底常驻 draft 小模型 → 最后才是 hold chunk。
5. **发射时避障**：对每个 chunk 的 T_a 个 waypoint 逐一解 CBF-QP 最小失真修正，障碍集 = 桌面物体占据 + 人手检测 + 按 T_a·τ_ctrl 膨胀的运动不确定半径；人手正抓同一目标时切 yield（冻结安全位姿 + 夹爪微张，清空后再续）——与 C5 的检测/恢复合并成完整反应层。

## 4. 对 v1 清单的深化与修剪（不推倒重来）

- **升格 C7→G1（本轮押注主轴）**：低延迟服务栈 → GHOST 推测执行栈（推测预计算 + 验证门控 + draft 兜底 + 连续批处理 + 量化/CUDA graph）。
- **升格 C5→G2**：干扰检测+恢复 → 反应式动态避障层（+ 发射时 CBF 过滤、人手检测、yield 行为）。
- **修订 C3→G3**：世界模型从"chunk 重排评分器"改为"视觉前瞻预测器 + 验证门共享底座"；k 候选重排降级为空闲窗口可选件（免费算力，不再抢响应时延）。
- **保留并微调**：C1 孪生+对抗课程（新增义务：hand-agent 必须与 G2 安全层联合仿真，避免"学到的抗扰动"被过滤器改形后失配）；C2 资产库不变；C4 里程碑 RLFT（新增 chunk 级 RS-FT：按提交前缀的里程碑进度筛选）；C6 舰队闭环（新增任务：τ_ctrl 实测、T_a 扫描、推测 on/off A/B）。
- **修剪**：无整条删除；C3 的推理时重排从主路径降级为可选项（理由：响应路径时延风险 > 收益）。

## 5. 新增待验证问题（进入下轮遗留）

- τ_ctrl 真机实测值与"响应时延是否计入 episode 墙钟"（决定时序模型两条分支）。
- 推测命中率 h 在真机各任务段的分布（自由空间段应 >0.9，接触段预计 <0.5）——决定推测收益上限。
- 验证门两类错误代价不对称：误接受（拿过期 chunk 应对已变世界）>> 误拒绝（多付一次重算）→ 阈值必须保守偏拒绝。
- hold-pad 比例对"动作统计规律"可信度指标的影响是否安全（计分前用调试通道观察官方反馈）。
- G1 与 G2 共训的 reward 归属：安全过滤器改形后的动作是否仍计入策略的 KL 限幅。

## 6. 本轮最大风险

推测执行的验证门在视觉前瞻模型 OOD 失真时**假阴性**（误接受过期 chunk）。双保险：本体硬校验不依赖任何视觉模型（FK 命令终态 vs 实测 EE pose，滑移/被拖动必超阈值）+ 保守阈值；且人为干扰轴 episode 必须先在孪生中做"推测 on/off"对照回归、再经不计分调试通道验证后才开启。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 参赛创新方案 v2 — GHOST 栈：推测分块执行 × 发射时避障 × 并发推理隐藏的通才操作栈

> 检索日期：2026-12-21。本方案是"灵感循环"第 2 轮产物，是 v1（S2F-WM）的**执行层升级**而非重写：v1 的训练侧（孪生蒸馏/资产库/里程碑 RLFT/舰队闭环）原样保留并微调，本轮把三个灵感词（动作分块/动态避障/并发推理）拧成一个可押注的执行时架构 GHOST，直接改写"时延—反应性"Pareto 前沿。清单编号从 C 系改为 G 系并标注升格/修订/保留关系。

## 0. 事实基座 v2（含 v1 基座 F1–F9 不变；本轮新增 F10–F16，均于 2026-12-21 检索）

| # | 事实 | 来源 |
|---|---|---|
| F1–F9 | 同 v1：32 任务/32000 演示/169h；5 类泛化 ×2 次计分、180s/次；排名=成功率>步骤分>提交时间、每日 1 计分时段+不计分调试通道；N 台 G1、8765 起 N 连续端口、共享后端须并发+状态隔离；观测/动作目录与 metadata 字段；WebSocket+msgpack、图像 JPEG(95, 4:4:4)；数据 LeRobot v3.0；宇树参照 UnifoLM-WMA-0/VLA-0；排行榜公网"即将发布" | v1 产物区 §0 所列来源（官网/手册/GitHub/HF），本轮未发现规则变更 |
| F10 | `action_chunk_size = T_a`（int ≥ 1）在 metadata 握手时一次性声明；每次 `get_action` 返回的**每个**动作数组 shape 必须精确等于 `(T_a, *per_frame_shape)`，dtype 必须 float32，多键/缺键/类型错一律 `ACTION REJECTED` → 变长 chunk 被协议硬禁 | GitHub unibot_submission `example/example_env.py`（`validate` 分支逐键校验 shape）https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py |
| F11 | chunk 的 T_a 步"index 0 先执行、其余按序执行完，评测器才再次调用 get_action"→ chunk 内盲执行是协议内定，重查询最小粒度 = T_a 步 | 同上 README §3 "action_chunk_size — number of action steps" |
| F12 | 可信度评估采集三要素：每步响应时延及其波动、返回动作的统计规律（"statistical regularity of the returned actions"）；建议保持时延平滑稳定、动作良构无离群、避免不规则交互模式 | 同上 README §6 |
| F13 | `obs_delta_indices` 支持任意非正偏移历史堆叠（如 wrist `[-3, 0]`，两帧相隔 3 控制步）→ 免费帧间运动线索；末偏移非 0 时仅告警不报错；`image_resize` 由**评测端**先 `cv2.resize` 再传输 | 同上 `example_env.py`（`validate_obs_delta_indices`/`validate_image_resize`）+ README §2 |
| F14 | `run_client.py` 的本地回路为"每 get_action 调用计时并打印时延统计（mean/min/max）"——评测端同样按 get_action 调用粒度计时；本地 stub **不**步进 T_a 次控制循环，τ_ctrl 无公开数值 | 同上 `example/run_client.py` |
| F15 | 排行榜公网仍"Coming Soon"（本轮复核）；挑战赛页确认 32 任务/32000/169h，且每任务有"得分点（满分 100）Scoring Steps"板块（条目动态加载，公网不可见） | https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/challenges.html |
| F16 | 文献锚点：RTC（Real-Time Execution of Action Chunking Flow Policies，Black/Galliker/Levine，**NeurIPS 2025**）：执行当前 chunk 的同时生成下一 chunk，冻结必执行前缀 + inpainting 其余，免重训适配任意 diffusion/flow VLA，对推理时延显著鲁棒——其前提是**每个控制步可重查询**；Diffusion Forcing（Chen et al.）：per-token 独立噪声水平的因果扩散，支持**变长时域**生成与指导式采样 | arXiv 2506.07339 https://arxiv.org/abs/2506.07339 （本轮核实）；arXiv 2407.01392 https://arxiv.org/abs/2407.01392 （本轮核实） |

记忆引用（未在本轮重新核实，低风险）：ACT（arXiv 2304.13705，chunking 起点）、pi0（arXiv 2410.24164，flow matching 50 步 chunk）、vLLM/PagedAttention（arXiv 2309.06180，连续批处理）、CBF-QP 综述（Ames et al., arXiv 1903.11199）。

## 1. 执行时序定量模型（本轮新增核心推导）

设控制周期 τ_ctrl（待实测，先验 1/30 s）、单次推理时延 t_inf、推测命中率 h、验证耗时 t_ver、chunk 长 T_a。

- **每 get_action 调用的墙钟成本**：`C(T_a) = T_a·τ_ctrl + t_eff`，其中朴素服务 `t_eff = t_inf`，推测服务 `t_eff = h·t_ver + (1−h)·t_inf`。
- **episode 内可用动作步数**：`N(180s) = 180 / C(T_a) × T_a`。
- **人为干扰轴的反应延迟**（干扰在 chunk 内均匀发生）：`D = (T_a/2)·τ_ctrl + t_eff`——前项只随 T_a 缩小且任何模型无法改进；后项只有把推理藏进执行窗口才能压掉。
- **数值表**（τ_ctrl=33ms，t_inf=200ms，t_ver=20ms，h=0.8）：

| 配置 | 调用周期 C | 动作步速率 | 180s 动作步 | 干扰反应延迟 D | 说明 |
|---|---|---|---|---|---|
| 朴素 T_a=8 | 464ms | 17.2 步/s | 3100 | 332ms | v1 默认 |
| 推测 T_a=8 | 292ms | 27.4 步/s | 4930 | 188ms | p50 时延≈网络往返 |
| 推测 T_a=4 | 188ms | 21.3 步/s | 3830 | 122ms | **推荐落点**：反应性≈翻倍 |
| 推测 T_a=2 | 122ms | 16.4 步/s | 2950 | 89ms | 接近 RTC 反应性，步数仍够大多数任务 |

- **结论**：推测执行把"T_a 必须大才能摊销时延"的约束解除，使 T_a=2–4 可行 → 人为干扰轴盲走时间从 ~130ms 压到 ~33–66ms，同时 p50 响应时延崩塌式下降（直接利好 F12 可信度指标）。
- **GPU 代价**：推测任务有 (1−h) 比例被丢弃 → 总推理量上浮 1/(1−丢弃率) 倍；但推测任务填的是空闲窗口且可大批量合并。**GPU 是自有资源，时延是计分资源**——这笔交换值得做。
- **hold-pad 的代价**：有效主动步 L<T_a 时，每调用浪费 (T_a−L)·τ_ctrl 墙钟；只在不确定性高时启用，并设每 episode hold 比例上限（如 30%）。

## 2. 创新点清单 v2（G1–G7；升格/修订/保留标记）

> 格式同 v1。预期收益为工程估计。与 v1 的映射：G1←C7（升格，押注主轴）、G2←C5（升格）、G3←C3（修订）、G4←C1（保留）、G5←C2（保留）、G6←C4（保留+扩展）、G7←C6（保留+扩展）。

### G1 GHOST 推测执行栈（升格自 C7；灵感词：动作分块 × 并发推理；**本轮押注主轴**）
- **动机**：F10/F11 使 chunk 内盲执行不可回避、变长 chunk 不可用；F12 时延+波动+动作统计均被记录；§1 推导表明把推理藏进执行窗口可同时改善时间预算、反应延迟与可信度三项。
- **差异**：RTC 假设每控制步可重查询（冻结+inpainting 消时延）；本方案在"每 T_a 步才能重查询、T_a 会话级固定"的更严协议下，把同一思想推到 chunk 粒度并新增**验证门控**——RTC 式延迟条件化（上帧真实图像 + FK 外推本体）预计算 → 调用时刻 <30ms 验证 → 命中即发（p50≈网络往返）、未命中现场重算 → draft 兜底 → hold 兜底。协议约束逼出的适配与超越是可声称的差异点。
- **可行性**：高。v0 不需要视觉前瞻模型（延迟条件化即可，RTC 已证明该条件化对动态任务鲁棒）；验证门以本体硬校验为主（不依赖视觉模型）。工程栈：连续批处理 + FP8/INT8 + CUDA graph + 双缓冲解码。
- **资源**：2–4 卡推理（推测任务占空闲窗口）；2 人周 v0，+1 人周 draft 模型蒸馏。
- **落地步骤**：① 会话内 EMA 在线估计 τ_ctrl 与调用间隔；② 后台调度器：chunk 发出后按 `remaining = T_a − elapsed/τ_ctrl` 估计剩余步，剩余 ≤ 阈值时提交低优先级推测任务（条件 = 最后真实 obs + FK 外推本体 + 同指令）；③ 验证门（见 P2）；④ 优先级队列：活请求 > 推测任务；⑤ draft 模型（SmolVLA 级蒸馏，<50ms 出合规 T_a 步 chunk）；⑥ 全链路压测与推测 on/off A/B。
- **风险与缓解**：验证门假阴性（误接受过期 chunk）→ 本体硬校验（FK 命令终态 vs 实测 EE pose，滑移/被拖动必超阈）+ 保守阈值偏拒绝 + 孪生中人为干扰轴"推测 on/off"对照回归；时延双峰（命中 20ms/未命中 200ms）看起来"不稳定" → 未命中与真实环境事件相关属正当波动，且 p99 由 draft 兜底压到 <80ms，在计分前用调试通道观察官方反馈。
- **预期收益**：动作步速率 +30~60%、干扰反应延迟 −40~60%、p50 时延 −80% → 总平均 +2~4 pt，可信度指标直接受益；并是 G2/G3 的使能底座。

### G2 反应式动态避障层（升格自 C5；灵感词：动态避障）
- **动机**：人为干扰轴 = 执行中途人手/目标物移动；chunk 内无法反应 → 避障前移到发射时刻；干扰物轴的静态物也可能被碰倒转动态。
- **差异**：经典反应式控制层在协议下不成立；本条做"发射时过滤"——对每个 chunk 的 T_a 个 waypoint 逐一解 CBF-QP 最小失真修正（<1ms/waypoint，OSQP），障碍集 = 桌面物体占据（双高位相机 + 固定外参投影到桌面坐标）+ 人手检测（肤色 + 运动显著性 + 自上方进入先验，利用 F13 的 wrist/高位历史堆叠帧差，CPU <10ms）+ 按 `v_obs_max·(T_a−i)·τ_ctrl` 膨胀的运动不确定半径；新增 **yield 行为**：人手正抓同一目标 → 冻结安全位姿 + 夹爪微张，清空 k 帧再续（hold-pad 的语义化版本，避免"人机抢物体"型零步骤分失败）。
- **可行性**：高；CBF-QP 与检测器均为成熟组件，难点在外参与占据投影标定（一次）。
- **资源**：1–2 人周；无额外真机需求（人手扰动在孪生中由 hand-agent 扮演，见 G4）。
- **落地步骤**：① 外参标定 + 桌面占据投影；② 人手/障碍检测器 + 干扰概率 P_t（与 v1 C5 检测器合一）；③ CBF-QP 过滤器接入发射管线；④ yield 状态机（approach/grasp/transport 各阶段的避让策略）；⑤ 恢复原语库（继承 C5：重抓/重对准/放下重放，按任务检索）。
- **风险与缓解**：过滤器改形动作分布导致策略失配 → 与 G4 联合仿真（hand-agent 对抗被过滤后的策略）；误检人手导致频繁 yield 损失时间 → 检测阈值保守 + yield 有超时退出。
- **预期收益**：人为干扰轴 +0.05~0.10、减少"撞飞物品"型失败 → +2~4 pt（与 G1 复合）。

### G3 视觉前瞻模型 = 预测与验证共享底座（修订自 C3；灵感词：动作分块）
- **动机**：G1 的推测条件（v1：延迟条件化；v2 可选）与验证门的视觉突变分都需要一个"动作条件短时视觉预测"能力；v1 的"k 候选 WM 重排"在响应路径上时延风险高。
- **差异**：角色从"推理时重排评分器"改为"前瞻预测器 + 验证器共享底座"；k 候选重排**降级为空闲窗口可选件**（推测任务本来就跑在空闲 GPU 上，重排免费）。
- **可行性**：中；腕部 128×128、horizon 8–16 帧、<300M、169h 真机 + 孪生数据训练。
- **落地步骤**：① 因果视频 token 化训练；② 接入 G1 验证门（预测帧 vs 实测帧 embedding 距离作为视觉突变分）；③ 空闲窗口 k 候选重排（消融验证增量后默认关闭/按需开）。
- **风险与缓解**：OOD 干扰下 WM 自身失真 → 验证门以本体硬校验为主、WM 分为辅；WM 时延纳入 p99 监控。
- **预期收益**：使 G1 验证更准、干扰轴再 +0~2 pt（作为增量组件单独计量）。

### G4 真机锚定数字孪生 + 对抗扰动课程（保留自 C1，新增联合仿真义务）
- 保留 v1 全部内容（重放+残差校正、五阶段扰动课程、SFT/RL 混合、配比门控）。**本轮新增**：① hand-agent 必须与 G2 安全层联合仿真（对"被过滤后的策略"攻击，否则真机上过滤器会改形 sim 里学到的应对）；② 扰动时序对齐协议：扰动插入时刻按"chunk 中点"建模（对齐 F11 的盲执行结构），使训练分布匹配真实评测的干扰时序；③ 孪生同时承担 G1 的推测 on/off 对照回归与 T_a 扫描（离线仿真 T_a∈{2,4,6,8} × 32 任务期望分数曲面）。
- **预期收益**：同 v1（p2 +0.10~0.20 → +4~8 pt），仍是训练侧最大杠杆。

### G5 类别级物体资产库（保留自 C2）
- 同 v1：类别级条件化、Objaverse+程序化变形、孪生替换 + 真机域随机化。不变。

### G6 步骤分感知的里程碑 RLFT（保留自 C4，新增 chunk 级 RS-FT）
- 保留 v1（里程碑自动挖掘、RS-FT、孪生 GRPO）。**本轮新增**：**chunk 级 rejection sampling**——采样整段 T_a 步 chunk，按"提交前缀（前 L 步主动段）的里程碑进度 + CBF 可行性"筛选后加权 SFT，使策略内生学会"在不确定处收短主动段"（hold-pad 从推理时启发式升级为策略行为）；同时吃 F15 确认的每任务 100 分制得分点结构。
- **预期收益**：同 v1（+1~2 pt、步骤分 +5~10%）。

### G7 舰队化评测闭环（保留自 C6，新增本轮标定任务）
- 保留 v1（调试通道多机 A/B、失败矩阵指挥课程、日级节奏）。**本轮新增标定任务**：① 首个调试会话实测 τ_ctrl（从 get_action 间隔 EMA）与"响应时延是否计入 episode 墙钟"；② T_a ∈ {2,4,8} 的调试通道 A/B（同任务对照）；③ 推测 on/off A/B；④ 记录官方对 hold 比例/动作统计规律的反馈（F12 风险探测）。
- **预期收益**：同 v1（复利：决定迭代速度上限）。

## 3. 系统总架构 v2（异步执行时序）

```
评测器(N 台 G1, 8765..8765+N-1)   每 T_a·τ_ctrl 调用一次 get_action（F11）
   │ obs(4相机+本体+语言)                    ▲ action chunk(固定 T_a 步, F10)
   ▼                                        │
[端口层 ×N：会话/状态隔离/τ_ctrl 在线估计]──┘
   │  (并发转发, 活请求优先)
   ▼
[GHOST 推测执行栈 G1]
   ├─ 验证门(<30ms)：本体硬校验(FK 终态 vs 实测) + 视觉突变分[G3] → 命中即发
   ├─ draft 兜底(<50ms 小模型) → hold 兜底(安全位姿)
   ├─ 连续批处理后端(vLLM 式) + FP8/INT8 + CUDA graph
   └─ 空闲窗口任务：推测预计算(延迟条件化) / k 候选 WM 重排(可选, G3)
[发射管线 G1×G2×G3]
   obs → 有效时域 L(不确定性门控) → 策略采样(前 L 主动 + hold-pad) → CBF-QP 逐 waypoint 过滤(G2)
       → 人手检测/yield 状态机(G2) → 限幅/夹爪量程(5.5→0.0)/安全回退
离线侧（不占真机时长）：
[G4 孪生] 演示重放+残差 → 对抗 hand-agent × 安全层联合仿真 → 混合蒸馏(配比门控) + T_a 扫描
[G5 资产库] [G6 chunk 级 RS-FT + GRPO] [G7 失败矩阵 → 课程/资产权重 + τ_ctrl/T_a/推测 A/B 标定]
```

## 4. 关键伪代码

### P1 推测调度器（G1 核心）

```python
class SpeculativeScheduler:
    def __init__(self, backend, verifier, T_a):
        self.backend, self.verifier, self.T_a = backend, verifier, T_a
        self.tau = 1 / 30                      # τ_ctrl 先验, 会话内 EMA 修正
        self.t_emit, self.spec = None, None

    def on_chunk_emitted(self, chunk):         # 每次 get_action 返回后回调
        self.t_emit, self.spec = time.monotonic(), None

    def on_idle(self):                         # 后台循环: 只填空闲窗口, 永不阻塞活请求
        if self.t_emit is None: return
        remaining = self.T_a - (time.monotonic() - self.t_emit) / self.tau
        if remaining <= PREEMPT_DEPTH and self.spec is None:   # e.g. 后半段
            cond = self.backend.last_real_obs()        # 延迟条件化: 上帧真实图像
            cond.state = fk_extrapolate(cond.state, self.pending_chunk_tail())  # FK 外推本体
            self.spec = self.backend.submit(priority=IDLE, obs=cond)   # 低优先级推测

    def on_get_action(self, obs):
        dt = time.monotonic() - self.t_emit            # 在线估计 τ_ctrl (EMA)
        if dt and self.pending is not None: self.tau = 0.9*self.tau + 0.1*dt/self.T_a
        if self.spec and self.verifier.accept(obs, self.spec):     # <30ms 验证门
            self.on_chunk_emitted(self.spec.chunk); return self.spec.chunk   # p50≈网络往返
        chunk = self.backend.infer(priority=LIVE, obs=obs)         # 未命中: 现场重算
        self.on_chunk_emitted(chunk); return chunk
```

### P2 验证门（G1, 双保险, 误接受代价 >> 误拒绝 → 阈值偏拒绝）

```python
def accept(self, obs, spec):
    e_cmd  = self.last_commanded_ee()                          # 当前 chunk 命令终态 (FK)
    e_act  = obs.state.ee_pose                                  # 实测 EE pose
    if norm(e_act - e_cmd) > BETA_PROP: return False            # 本体硬校验: 不依赖视觉,
                                                                # 滑移/被外力拖动必超阈
    if self.change_score(obs.images.wrist[-1], spec.cond_wrist) > BETA_VIS: return False  # G3
    if self.hand_detector(obs) > BETA_HAND: return False        # G2 人手在场一律重算(保守)
    return True
```

### P3 发射管线（G1×G2×G6：有效时域 + CBF 过滤）

```python
def emit(self, obs):
    u = uncertainty(obs)                       # 检测器 P_t + WM 分歧 + 策略熵
    L  = active_horizon(u)                     # 不确定性高 → 收短主动段 (Diffusion-Forcing 式变时域)
    c  = policy.sample(obs, T_a=T_a, active=L, hold_pad=True)   # 前 L 步主动, 其余 hold
    if self.spec_hit: c = self.spec.chunk      # 预计算 chunk 同样过下两行过滤器
    c  = cbf_filter(c, self.scene.obstacles()) # 逐 waypoint 最小失真修正
    if hand_detected(obs) and hand_on_target(obs):
        c = yield_chunk(c)                     # 冻结安全位姿 + 夹爪微张, 清空 k 帧再续
    self.scheduler.on_chunk_emitted(c); return c
```

### P4 CBF-QP 过滤器（G2）

```python
def cbf_filter(waypoints, obstacles):
    for i, u in enumerate(waypoints):                       # u: 双臂 EE waypoint
        inflate = V_OBS_MAX * (T_a - i) * self.tau + MARGIN # 运动不确定半径按盲走时长膨胀
        A, b = barrier_constraints(u, obstacles, inflate)   # h(x_{i+1}) ≥ 0, 双臂成对
        waypoints[i] = osqp_solve(min||u'-u||^2, s.t. A u'<= b, warm=True) or safe_hold(u)
    return waypoints                                        # OSQP <1ms/waypoint
```

### P5 会话服务栈（G1, N 端口共享后端）

```python
class FleetBackend:
    def __init__(self, policy, draft, n_ports):
        self.sessions = {p: Session(policy, draft) for p in range(8765, 8765 + n_ports)}
        self.q = PriorityQueue()               # LIVE > IDLE; 连续批处理 + CUDA graph + FP8

    async def serve(self, port, obs_iter):     # 每端口独立状态隔离, 崩溃自动重启
        s = self.sessions[port]; obs = await obs_iter.latest()      # 双缓冲预取
        if s.spec_ready() and s.verifier.accept(obs, s.spec):       # 命中
            return s.commit(s.spec.chunk)
        fut = self.q.submit(LIVE, s, obs)
        chunk = await wait_or_timeout(fut, T_INF)
        if timed_out(chunk): chunk = s.draft_infer(obs) or safe_hold_chunk(s.last_ee)
        return s.commit(chunk)

    def idle_loop(self):                       # 空闲窗口: 拉各会话的推测任务填满 GPU
        while True:
            for s in self.sessions.values(): s.scheduler.maybe_submit_spec(self)
            await asyncio.sleep(0.001)
```

## 5. 评测与实验设计（在本轮方向上的增量）

- **微基准（本地 0 真机成本）**：t_inf 分布（批 1/批 N）、验证门耗时（目标 <30ms）、draft 时延（<50ms）、CBF-QP 每调用总耗时（8×OSQP <8ms）；输出 p50/p99 时延与动作步速率对照 §1 数值表。
- **孪生回归**：人为干扰轴"推测 on/off"对照（反应延迟分布、成功率、零步骤分失败数）；T_a 扫描曲面 {2,4,6,8}×32 任务；CBF 过滤 on/off 对干扰物轴的碰撞率；hold 比例统计（≤30% 门禁）。
- **协议回归**：run_server + run_client 全绿；shape/dtype/token 逐项过 example_env 校验桩；N 并发 × 180s × 32 任务压测（含推测任务风暴）。
- **消融阶梯（执行层）**：B0 朴素同步 → +连续批处理/量化 → +推测执行（延迟条件化 v0）→ +验证门 → +draft 兜底 → +CBF/yield（G2）→ +WM 验证分（G3）→ +chunk 级 RS-FT（G6）。每级报：总平均成功率、步骤分、p1/p2 分解、干扰反应延迟分布、p50/p99 时延、hold 比例、推测命中率。
- **真机协议**：调试通道顺序：τ_ctrl 实测 → T_a A/B → 推测 A/B → 官方对动作统计规律反馈观察；计分提测沿用 v1 节奏。
- **统计纪律**：同 v1（Wilcoxon 配对 + bootstrap CI；仿真 5 种子）。

## 6. 路线图（把 GHOST 提前；8 周表 v2）

| 周 | 目标 | 关键产出 |
|---|---|---|
| W1 | 接口与基线 | C7→G1 v0 服务栈（批处理+预取+看门狗）+ SFT 基线 + 首个调试会话实测 τ_ctrl |
| W2 | 推测执行 v0 | 调度器+延迟条件化预计算+本体硬校验门；调试通道推测 A/B |
| W3 | 避障层 | 外参标定+人手检测+CBF-QP+yield；G4 5 任务孪生重放>90% |
| W4 | draft 与 T_a | draft 蒸馏<50ms；T_a 扫描（孪生+调试通道）；chunk 级 RS-FT v0 |
| W5–6 | 课程与资产 | 对抗 hand-agent × 安全层联合仿真；混合蒸馏+配比门控；G5 资产库 v1 |
| W7 | WM 前瞻 | 微型 WM 接入验证门；k 候选空闲重排消融（默认关） |
| W8 | 全量冲刺 | 32 任务孪生回归全绿（含推测 on/off、CBF on/off）+ 计分提测冲击 |

## 7. 风险登记表 v2（v1 条目保留，本轮新增 ★ 行）

| 风险 | 概率 | 影响 | 缓解 | 残余 |
|---|---|---|---|---|
| ★ 验证门假阴性：视觉前瞻 OOD 失真 → 误接受过期 chunk | 中 | 高 | 本体硬校验（不依赖视觉）+ 阈值偏拒绝 + 人手在场一律重算 + 孪生干扰轴对照回归 | 极端情况退化为"推测永不命中"= 损失收益不失稳 |
| ★ 时延双峰（命中/未命中）被可信度指标判为"不稳定" | 低-中 | 中 | p99 由 draft 压 <80ms；未命中与真实环境事件相关；调试通道观察官方反馈后再全量 | 指标口径未知 |
| ★ hold-pad 触发"动作统计规律"标记 | 低-中 | 中 | hold 比例 ≤30% 门禁 + 只在真不确定时启用 + 内容随 obs 变化 | 阈值不可见 |
| ★ τ_ctrl 与"时延是否计入墙钟"未知 → 时序模型错支 | 中 | 中 | W1 调试会话实测；按两分支分别压测 | 平台侧行为变化 |
| ★ 安全过滤器与策略失配（被改形的动作分布超出策略泛化域） | 中 | 中 | G4 联合仿真（hand-agent 攻击被过滤策略）+ 过滤幅度上限 + 消融 | 少数任务需关闭过滤 |
| 孪生接触动力学失真 → sim 负迁移 | 中 | 高 | 同 v1（真机锚定+配比门控+小步验证） | 插拔类任务增益有限 |
| 里程碑/资产/N 端口/规则变动等 v1 风险 | — | — | 同 v1 登记表 | 同 v1 |

## 8. 结论

**当前最值得押注的创新点：G1「GHOST 推测分块执行栈」**——它是三个灵感词（动作分块 × 动态避障 × 并发推理）的唯一交汇点：在"变长 chunk 被协议硬禁、chunk 内盲执行内定"（F10/F11）的约束下，用推测预计算把推理时延藏进执行窗口，从而同时买回反应性（人为干扰轴）、时间预算（180s 上限）与可信度（F12 的时延/波动指标），并与 G2 发射时避障、G3 前瞻底座、G4 孪生课程复合放大；纪律是验证门永远保守偏拒绝、本体硬校验打底、计分前先过调试通道与孪生对照回归。
<!-- ARTIFACT:END -->
