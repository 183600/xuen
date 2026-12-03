<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B8（灵感循环 · 双臂协调 / 自主导航 / 指令泛化）

**本轮随机灵感词**：双臂协调、自主导航、指令泛化

**消歧与编号**：对象仍是宇树 UniBot World Challenge（unibot.unitree.com，UniBot-V1，G1 + Dex1，32 项真机桌面任务）。系统本轮标注“第 1 轮”，但状态文件已推进到 UB-B7；按“不推倒重来”原则顺延为 **UB-B8**。若评测方按第 1 轮计数，则以状态文件 UB-B7 为继承基线，编号差异不影响内容。

**先校准，再转译**：本轮第一件事不是继续加模块，而是把 B7 的六条事实错误降级或修剪。否则越优化越偏。

| B7 说法 | 本轮核实 | 处理 |
|---|---|---|
| 单步 P99 ≤40ms 硬红线 | 提交 README §6 只记录时延与波动，可能随成绩展示；未给出 40ms 硬上限 | 删除红线；改为“稳定 p99 + 分块异步” |
| 21 DoF 通用动作头 | joint = 7+7+1+1+7 = **23**；EE = 6+6+1+1+7 = **21** | 改为 23/21 双模式 |
| Dex1 夹爪 5.5→0 二值门控 | 官方数据 action gripper 范围为 **0–4.5**，连续量；HangCup 分片样本 716/719 右手主导（左夹爪多数保持开、右夹爪闭合到 0） | 连续回归 + 开合事件辅助，不做二值 |
| 触觉/力 κ 信号 | 提交 API 无 force/tactile；只有 4 路 RGB、双臂、夹爪、EE、lower_body、language | 删除；接触只能用视觉/本体代理 |
| WLA 视觉主干 ViT-L/14、16×16 patch | 模型卡为空；config 只给 QwenMMDiT / DiT-L、action_dim 54、horizon 30、state projector 120 | 降级为“待加载核验”；不做 patch 级断言 |
| 榜单榜首 29.7% 是真实 SOTA | `leaderboard_data.json` 写 `"generated_from": "gen_leaderboard.py"`，发布 2026-10-08；runs 为 256/256，details 视频标注为占位 | 不作基线；只作弱先验，真实反馈靠官方评测 |

**核实到的硬事实**（来源与检索日期见产物区 F 表）：

- 32 任务、32,000 episodes、169h、30fps、4 相机；难度 12 Easy / 12 Medium / 8 Hard；每个任务 `score_steps` 合计 100 分，2–5 步（2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个）。
- 规则：单模型跑全部 32 任务；每任务 10 次，5 类泛化（位置/干扰物/桌布背景/未见物品/人为干扰）各 2 次；单次最长 180s，超时失败；按平均成功率 → 平均步骤分 → 更早提交排序；单任务通道不计分。
- 提交 API：4 路 RGB 480×640；双臂 7+7、夹爪 1+1、EE 位姿 6+6、lower_body 15、language；**无深度图（头部双目可条件性做视差）、无力/触觉、无基座位姿、无头部控制**。动作 joint 23 维 / EE 21 维，pivot 7 维共享；`obs_delta_indices` 可堆叠历史；`action_chunk_size ≥ 1`；N 个连续端口从 8765 起，需并发与状态隔离。
- 数据：32 个 LeRobot 数据集，Apache-2.0；`action.pivot` 名称 = `[vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`，`base_command` = `[vx, vy, angle_z, height]`；`lower_body` = 12 个腿关节 + 3 个腰关节（yaw, roll, pitch）。
- 指令：每个任务在 `meta/tasks.parquet` 有 **5 条官方复述**，共 160 条。例如 FoldTowel 的 5 条都表达“叠毛巾并放旁边”，但分别用 fold/tidy/crease/orderly/neatly 等措辞。
- 结构：30 个任务有人为干扰备注（human_1/human_4），23 个有未见物品备注；T31/T32 无备注；T11 “抓取电池之前动底座”、T25 “放了第一个马上放第二个挪一下底座”直接说明基座会被移动。
- 双臂：FoldTowel 分片样本 142/142 episodes 双手夹爪都闭合（平均闭合事件 L3.04 / R3.49）；OrganizeTools 分片样本 113/113 双手（L2.1 / R1.11）；HangCup 分片样本 716/719 右手主导、3 个双手（L0 / R1.18）。这不是单臂数据，也不是固定“左手辅助”。
- pivot：height 0.608–0.740；vx 最大 0.439、vy 最大 0.182、wz ±0.8；pivot3 仅 OrganizeTools 活跃（−0.516..0.569），与 torso yaw 相关 r≈0.73；pivot4 多数任务为 0/0.15 预设，OrganizeTools 为 0–0.627，与 torso pitch 相关 r≈0.86；pivot5 恒 0。结论：pivot 是“基座微动 + 腰预设 + 高度”的混合通道，不是导航。
- 底座模型：WLA-1.0-Base 6B、Apache-2.0、action_dim 54 / horizon 30；VLA-Base 约 7B（公开资料）、action_dim 7 / horizon 16。两者都不能直接输出挑战赛 23/21 维，需要动作头重映射与官方数据微调。

**灵感词转译**：

- **双臂协调 → RC-BAF（Role-Conditioned Bimanual Action Factorization）**：不把 14 维双臂当成一个大向量；显式预测角色 `r ∈ {L, R, BOTH, IND}`，leader 输出绝对动作，follower 输出相对 leader/物体坐标系的动作，夹爪用连续值 + 开合事件辅助。角色标签从演示的夹爪闭合事件与双臂运动自动导出，不需要人工标注。依据是三任务分片统计显示角色在时间上动态切换，而不是任务级固定；显式分解降低动作熵，并为相对动作提供几何不变性。
- **自主导航 → PAWA（Pivot-Aware Workspace Adaptation）**：不做 SLAM / 地图导航。32 个桌面任务没有全局定位观测，API 也没有基座位姿。把“导航”降级为“工作空间适配”：按任务统计给 pivot 安全预设（多数任务 waist pitch 0/0.15、height 0.737），只在够不到、遮挡或基座被人移动时做小范围 height/waist/yaw 调整；用视觉表面对齐检测基座平移，用 lower_body 的 3 个腰关节做反馈；所有输出裁剪到数据范围。OrganizeTools 是唯一 pivot3/4 连续活跃的任务，单独处理。
- **指令泛化 → PI-SIG（Paraphrase-Invariant Structured Instruction Grounding）**：用官方 160 条复述做“同任务不同措辞”的对比学习，把指令解析成 TaskSpec（目标物/属性/容器/顺序/数量/子目标），再用 VLM 自身的 cross-attention 绑定视觉 slot；不把“复述不变”寄托在更大的语言模型上，也不在推理时外挂第二个 LLM。官方 `score_steps` 作为免费子目标监督。
- **横切 1 → DTR（Disturbance-Triggered Re-grounding & Subgoal Recovery）**：人为干扰是 5 类泛化里最容易被忽视、但最能把“已完成 60 分”变成“失败 0 分”的轴；用官方 `score_steps` 做进度锚点，检测物体位移/移除/基座移动，触发重定位、重抓、重放、缺件跳过；180s 预算足够做几次恢复。吸收本工作区 r3/RECON 的“可恢复性优先”结论，但不重复其 TTU 全量形式化。
- **横切 2 → UASA + 分块异步服务**：WLA-1.0 的 54 维/30 步动作头与挑战赛 23/21 不匹配；重映射动作头、适配相机键名与数据 schema；用 `action_chunk_size` 8–16、共享 6B 后端 + N 端口状态隔离，保证并发下的 p99 稳定。

**关键洞见**：

- **A-B801（榜单校准）**：真实基线不是 29.7%。在榜单仍是占位数据时，唯一可信的反馈是规则、任务定义、数据和官方评测；因此本轮把预算从“猜榜首方法”转向“建立可复现的离线回归 + 单任务真机回归”。
- **A-B802（DTR 是最高期望值）**：30/32 任务有人为干扰备注（规则中人为干扰占每任务 2/10 次，全量约 64 trials），且失败往往发生在任务后段；步骤分是 tie-break，救回一个已进行到 60 分的 episode，比把平均成功率从 29% 推到 31% 更确定。DTR 直接服务“成功率 + 步骤分”两个指标。
- **A-B803（角色是动态的）**：FoldTowel 分片双手各闭合 3 次左右，OrganizeTools 左手闭合次数高于右手，HangCup 右手主导但仍有 3 个双手 episode。RC-BAF 必须预测 chunk 级角色，不能把“左手辅助”写死。
- **A-B804（pivot 是条件性期权）**：多数任务 pivot4 是 0/0.15 预设、height 0.737；只有 OrganizeTools 连续使用 pivot3/4 和 base vx。PAWA 的主形态是“预设 + 安全残差”，不是“全时导航”。
- **A-B805（指令泛化是低成本增益）**：160 条官方复述是免费监督；PI-SIG 的对比学习与 TaskSpec 解析可以在单卡一天内完成，不需要外部数据或第二个大模型。
- **A-B806（单骨干合规）**：规则要求单模型完成全部任务。RC-BAF/PI-SIG/DTR 的所有学习参数应共享同一个 backbone/checkpoint；推理时不外挂 GroundingDINO/SAM/LLM。若必须用检测器，先蒸馏进 VLM 特征，或向主办方澄清“辅助模块”是否算多模型。

**本轮最大风险**：

1. **DTR 误触发与恢复反噬**：在成功 episode 上误判干扰，可能把成功变成失败。缓解：滞回阈值、只在进度停滞/物体跳变同时出现时触发、恢复动作先做小步试探、保留“继续执行”回退。
2. **无基座位姿下的基座平移检测**：API 只给基座坐标系下的 EE 位姿和 lower_body；基座移动只能靠视觉表面对齐推断。缓解：用桌布/背景关键点做 2D 相似变换估计，设置保守阈值，检测不到就退回预设 pivot。
3. **WLA-1.0 动作布局未知**：54 维动作与挑战赛 23/21 维不一致，且模型卡为空。缓解：先加载 config/权重核对布局；无法确认时只复用视觉-语言主干，动作头从官方数据重训。
4. **角色/进度伪标签噪声**：从夹爪事件和 score_steps 自动导出的标签不是完美 GT。缓解：软标签 + 置信度加权 + 小样本人工校验；低置信度时回退到绝对双臂。
5. **评测口径未知**：指令是否使用 5 条复述、缺件变体如何计分、人手干扰是否允许移动基座、N 与延迟约束等，公开页未完全给出。缓解：所有设计保留回退开关；先打不计分的单任务通道，再打全量榜。

**子轮预告与灵感词预案**：若出现“记忆/长时程”→ 把 DTR 的进度锚点升级为跨 episode 记忆；若出现“仿真/Sim2Real”→ 用 unitree_sim_isaaclab 做扰动回归与相机标定；若出现“主动学习/数据选择”→ 用 DTR 触发片段做难例挖掘；若出现“世界模型”→ 只在离线合成数据期权池中评估；若出现“灵巧手/触觉”→ 先核实 API 是否新增传感器，否则不碰。

**结尾一句话**：本轮最值得押注的是“**以官方 score_steps 为进度锚点的扰动触发重定位与子目标恢复（IP-B804 DTR）+ 动态角色条件双臂动作分解（IP-B801 RC-BAF）**”——前者把 30/32 任务的人为干扰从“必失败”变成“可救回”，后者让双臂在 leader/follower 角色切换时不被一个共享向量平均掉；PI-SIG 是低成本增益，PAWA 是条件性期权，UASA/分块服务是让它们能跑起来的工程底座。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · UB-B8（Role-Conditioned Bimanual / Pivot-Aware / Paraphrase-Invariant 轮）

> 目标赛事：宇树 **UniBot World Challenge**（unibot.unitree.com），G1 + Dex1，32 项真机桌面任务，通才单模型，选手自部署、官方远程 API。检索/复核日期：**2026-12-03（UTC）**。本报告承接 UB-B7（Contextual-Demo-VLA），并吸收本工作区 r3/RECON 的“可恢复性优先”结论；本轮核心不是再加一个大模块，而是**先校准事实，再把三个灵感词转译成可落地的运行时与动作结构**。

## 0. 本轮定位、继承与修剪

### 0.1 继承链

| 来源 | 保留 | 本轮处理 |
|---|---|---|
| UB-B7 Contextual-Demo-VLA | Task-Graph（改为官方 score_steps 锚定）、Context-Memory（降为轻量历史堆叠）、Contact-Token（只保留视觉/本体代理）、LoRA 飞轮（保留为后置选项） | 保留骨架，修剪无依据的 40ms/21-DoF/二值夹爪/触觉 κ |
| UB-B6 OV-LoRA-VLA | OV-Obj 开放词表物体泛化、LoRA 合并部署、版本隔离 | 改为“单骨干内蒸馏/注意力绑定”，不外挂第二个检测器 |
| 本工作区 r3/RECON | 可恢复性优先、进度锚点、基座/姿态守卫 | 收敛为 IP-B804 DTR；不重复 TTU 全量形式化 |
| 官方资产 | WLA-1.0-Base（6B, Apache-2.0）、32 任务数据、info.json、score_steps、160 条复述 | 作为唯一任务数据/监督来源；底座权重用公开 WLA-1.0-Base；WMA-0 仅期权，默认关闭 |

### 0.2 修剪表（B7 的错误与纠正）

| B7 说法 | 本轮核实 | 证据 | 处理 |
|---|---|---|---|
| 单步 P99 ≤40ms 硬红线 | README §6 只说记录时延与波动，可能随成绩展示；未给 40ms 上限 | S4 §6 | 删除红线；改为“稳定 p99 + 分块异步 + 过载降级” |
| 21 DoF 通用动作头 | joint = 7+7+1+1+7 = 23；EE = 6+6+1+1+7 = 21 | S4 §3 | 改为 23/21 双模式；按 control_space 互斥 |
| Dex1 夹爪 5.5→0 二值门控 | 数据 action gripper 范围 0–4.5；HangCup 分片样本 716/719 右手主导（左夹爪多数保持开、右夹爪闭合到 0） | S6 meta/stats.json；本地 parquet 统计 | 连续回归 + 开合事件辅助；不做二值 |
| 触觉/力 κ 信号 | API 无 force/tactile；只有 4 RGB、双臂、夹爪、EE、lower_body、language | S4 §2 | 删除；接触用视觉/本体代理 |
| WLA 视觉主干 ViT-L/14、16×16 patch | 模型卡为空；config 只给 QwenMMDiT / DiT-L、action_dim 54、horizon 30、state projector 120 | S11 config.yaml | 降级为“待加载核验”；不做 patch 级断言 |
| 榜单榜首 29.7% 是真实 SOTA | JSON 写 `"generated_from": "gen_leaderboard.py"`，发布 2026-10-08；runs 256/256；details 视频为占位 | S8/S9/S10；S16 | 不作基线；只作弱先验 |
| `action_joint` / `action_ee` 双轨 | 数据集实际键为 `action.left_arm` / `action.left_ee_pose_gripper_base` 等；提交用 control_space 选择 | S6 meta/info.json；S4 §3 | 按真实键名建 adapter |
| 阶段分类 95%+ | 无实测；B7 未给出处 | — | 删除数字；改为可测的 progress accuracy/F1 |
| WMA-0 CC BY-NC-SA | HF 页面为 Apache-2.0、gated auto | S13 | 改为“Apache-2.0 但 gated；默认关闭” |

### 0.3 本轮创新点清单

| ID | 名称 | 定位 | 状态 | 一句话 |
|---|---|---|---|---|
| IP-B801 | **RC-BAF** Role-Conditioned Bimanual Action Factorization | 双臂协调主投注 | 新增 | 动态 leader/follower 角色 + 相对动作 + 连续夹爪 |
| IP-B802 | **PAWA** Pivot-Aware Workspace Adaptation | 自主导航的条件性转译 | 新增 | 不做 SLAM；pivot 预设 + 安全残差 + 基座平移重锚定 |
| IP-B803 | **PI-SIG** Paraphrase-Invariant Structured Instruction Grounding | 指令泛化主投注 | 新增 | 160 条官方复述对比学习 + TaskSpec + 视觉 slot 绑定 |
| IP-B804 | **DTR** Disturbance-Triggered Re-grounding & Subgoal Recovery | 横切最高期望值 | 新增/吸收 r3 | score_steps 进度锚点 + 干扰检测 + 恢复/缺件跳过 |
| IP-B805 | **UASA** UniBot Action-Space Alignment | 底座适配（必需） | 新增 | WLA 54 维/30 步 → 挑战赛 23/21；相机键名与 schema 对齐 |
| IP-B806 | **CAMS** Chunked Async Multi-Port Serving | 工程底座（必需） | 新增 | action_chunk 8–16；共享 6B 后端；N 端口状态隔离 |
| IP-B807 | **DRPL** Demo-derived Role & Progress Labels | 数据引擎（支撑） | 新增 | 从夹爪事件 + score_steps 自动导出角色/进度软标签 |
| IP-B808 | **SBK** Single-Backbone Compliance Kit | 合规约束（支撑） | 新增 | 一个 checkpoint/backbone；推理不外挂 LLM/检测器 |

## 1. 事实核查表（F-B801..F-B818）

> 状态说明：**官方**=挑战赛页面/手册/README 直接写明；**数据**=官方数据集统计/parquet 直接计算；**推断**=由数据结构高置信推断，需提交前验证；**待澄清**=公开材料未给。所有 URL 检索日期均为 **2026-12-03**。

| ID | 事实 | 状态 | 来源 | 设计含义 |
|---|---|---|---|---|
| F-B801 | 32 项真实桌面任务，32,000 episodes，169h，30fps，4 相机；涵盖抓取、放置、双手协调 | 官方 | S1 | 任务规模足够做多任务 BC；双手协调是官方明示能力 |
| F-B802 | 单模型跑全部 32 任务；模型类型不限（World Model/VLA 均可）；每任务 10 次；5 类泛化各 2 次；单次 ≤180s；超时失败；按平均成功率→平均步骤分→更早提交排序；单任务通道不计分 | 官方 | S2/S3 | 目标函数是成功率+步骤分；恢复与部分完成有价值；不能按任务拆模型 |
| F-B803 | 观测：4 路 RGB 480×640；双臂 7+7；夹爪 1+1；EE 位姿 6+6；lower_body 15；language。无深度图/力/触觉/基座位姿/头部控制（头部双目可条件性做视差） | 官方 | S4 §2 | 不允许依赖未提供的传感器；基座移动只能视觉推断 |
| F-B804 | 动作：joint 23（7+7+1+1+7）/ EE 21（6+6+1+1+7）；pivot 7 共享；`action_chunk_size≥1`；`obs_delta_indices` 可堆叠历史；`image_resize` 可降分辨率 | 官方 | S4 §3 | 动作头必须按 23/21 设计；分块与历史可用 |
| F-B805 | N 个连续端口从 8765 起；端口数必须等于机器人数 N；每端口独立完成交互；共享后端需并发与状态隔离 | 官方 | S4 §5 | 需要多端口服务与 per-port state |
| F-B806 | 评测记录每步时延与波动，可能随成绩展示；建议保持稳定；未给 40ms 硬上限 | 官方 | S4 §6 | 删除 B7 红线；优化 p99 稳定性 |
| F-B807 | 排行榜 8 行、256/256 runs、details 视频均为占位；JSON `generated_from=gen_leaderboard.py`，发布 2026-10-08；29.7% 不是真实 SOTA | 官方页面+本地复核 | S8/S9/S10；S16 | 不能分析真实榜首；自建回归 |
| F-B808 | 32 任务难度 12 Easy/12 Medium/8 Hard；score_steps 全部合计 100 分；步数分布 2 步 11、3 步 14、4 步 5、5 步 2 | 数据 | S7 ×32；本地统计 | TaskSpec/进度锚点可用；步骤分结构明确 |
| F-B809 | 每任务 5 条官方复述，共 160 条；`meta/tasks.parquet` 单行 `task` 字段用 `@` 分隔 | 数据 | S6 meta/tasks.parquet；S5 | 指令泛化的免费监督；PI-SIG 的数据基础 |
| F-B810 | 本地下载分片（FoldTowel 142 eps / HangCup 719 eps / OrganizeTools 113 eps）：FoldTowel 142/142 双手夹爪闭合（L3.04/R3.49 次）；OrganizeTools 113/113 双手（L2.1/R1.11）；HangCup 716/719 右手主导 + 3 双手（L0/R1.18） | 数据（分片） | S6 + 本地 parquet 统计 | 角色动态；RC-BAF 不能写死左手辅助 |
| F-B811 | pivot 名称 `[vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height]`；base_command=`[vx,vy,angle_z,height]`；height 0.608–0.740；vx max 0.439、vy max 0.182、wz ±0.8；pivot3 仅 OrganizeTools 有 abs>1e-3；pivot4 多数 0/0.15；pivot5=0 | 数据 | S6 meta/info.json + meta/stats.json；本地统计 | pivot 是基座微动+腰+高度；PAWA 用预设+残差 |
| F-B812 | pivot3/4 与 torso yaw/pitch 强相关（OrganizeTools r≈0.73/0.86）；lower_body=12 腿+3 腰（yaw,roll,pitch） | 数据/推断 | S6 meta/info.json；本地 parquet | 腰状态可通过 lower_body 反馈；pivot 语义可解释 |
| F-B813 | 数据集相机键为 head_stereo_left/right、wrist_left/right；API 键为 cam_left_high/right_high、cam_left_wrist/right_wrist；数据集有 camera_params，API 不提供标定 | 数据/推断 | S6 meta/info.json；S4 §2 | 训练需键名 adapter；深度只能条件性使用 |
| F-B814 | 30/32 任务有人为干扰备注（human_1/human_4），23/32 有未见物品备注；T31/T32 无备注；T11/T25 明示移动基座 | 数据 | S7 ×32；本地统计 | DTR 的必要性；PAWA 的基座平移场景 |
| F-B815 | WLA-1.0-Base：6B，Apache-2.0，action_dim 54，horizon 30，state_dim 0，state projector 120，DiT-L；模型卡为空 | 官方 HF | S11 config.yaml | 可做底座，但动作头必须重映射 |
| F-B816 | VLA-Base：Qwen2.5-VL 系列（公开资料约 7B），action_dim 7，horizon 16；偏单臂/7 维 | 官方 HF+公开资料 | S12 config.yaml | 不能直接做双臂 23/21；可作表征/对照 |
| F-B817 | 数据集 Apache-2.0、LeRobot v3.0、30fps、AV1 视频、4 路相机；单任务约 1k–1.5k episodes | 官方 HF | S5/S6 | 训练数据许可清晰；下载/解码成本高 |
| F-B818 | 官方总试验数 = 32×10 = 320；1 次 trial = 0.3125pp 平均成功率；步骤分 tie-break | 官方+算术 | S2/S3 | 评估噪声不可忽视；内部回归要配对/多重复 |

## 2. 数据与接口 → 设计含义

### 2.1 动作空间（必须按真实接口）

| 模式 | 组成 | 维度 | 说明 |
|---|---|---|---|
| joint | `left_arm[7] + right_arm[7] + left_gripper[1] + right_gripper[1] + pivot[7]` | **23** | 关节目标位置；夹爪连续 |
| ee | `left_ee_pose_gripper_base[6] + right_ee_pose_gripper_base[6] + left_gripper[1] + right_gripper[1] + pivot[7]` | **21** | EE 位姿 xyz+rpy，基座坐标系 |

- `pivot` 两种模式都必填，不能省略。
- B7 的“21 DoF”只对 EE 模式且构成错误；joint 模式是 23。
- 训练时用官方 `action.left_arm` / `action.right_arm` / `action.left_gripper` / `action.right_gripper` / `action.pivot`；EE 模式用 `action.left_ee_pose_gripper_base` / `action.right_ee_pose_gripper_base`。
- 夹爪数据范围 0–4.5；4.5≈开、0≈合。不要二值化；用连续回归 + 开合事件 BCE 辅助。

### 2.2 观测空间与“可用/不可用”清单

| 可用 | 不可用/需推断 | 设计后果 |
|---|---|---|
| 4 路 RGB（head stereo 左右 + 腕左右） | 深度图、相机标定（API 不传） | 可做立体视差代理；但标定是否与评测机器人一致未知，深度只作条件性辅助 |
| 双臂 7+7 关节、EE 6+6、夹爪 1+1 | 力/触觉、电流、温度 | 接触只能用视觉/本体跟踪误差代理 |
| `lower_body[15]`（12 腿 + 3 腰，数据集定义） | 基座位姿/速度（无显式观测） | 腰姿态可反馈；基座平移需视觉表面对齐 |
| `observation.language`（单字符串） | 指令时长/分段标签 | 用 5 条复述与 score_steps 做离线监督 |
| `obs_delta_indices` 历史堆叠 | 无事件/阶段标签 | 历史帧可用；进度需自监督/伪标签 |

### 2.3 pivot 的数据事实与使用策略

| 维度 | 数据事实 | 使用策略 |
|---|---|---|
| `pivot[0:3]` = vx, vy, angle_z | 与 `base_command[:3]` 完全一致；多数任务接近 0；最大 abs(vx) 0.439（OrganizeTools） | 多数任务置 0；OrganizeTools/需要平移时用小残差，裁剪到数据范围 |
| `pivot[3]` | 32 任务 stats 中仅 OrganizeTools 有 abs(pivot3)>1e-3（−0.516..0.569）；与 torso yaw r≈0.73 | 仅该任务允许连续 yaw；其他任务置 0 |
| `pivot[4]` | 多数任务 0/0.15 预设；OrganizeTools 0–0.627；与 torso pitch r≈0.86 | 任务先验 + 小残差；不无条件连续控制 |
| `pivot[5]` | 恒 0 | 固定 0 |
| `pivot[6]` = height | 0.608–0.740；与 `base_command[3]` 一致 | 任务先验（多为 0.737）；小范围调整 |

结论：**“自主导航”在 UniBot 里不是 SLAM，而是 pivot/腰/高度的条件性工作空间适配 + 基座被移动后的视觉重锚定。** 任何地图级导航都需要 API 不提供的全局定位/基座位姿，属于过度设计。

### 2.4 指令泛化：160 条复述是官方免费监督

以 FoldTowel 为例（S6 `meta/tasks.parquet`）：

1. Fold the towel neatly and place it aside.
2. Fold the towel tidily and set it to the side.
3. Crease the towel neatly and lay it aside.
4. Fold the towel orderly and put it off to the side.
5. Neatly fold the towel and position it beside.

这 5 条共享任务语义，但动词/副词/介词不同。PI-SIG 用它们做同任务对比学习，而不是依赖评测时的固定模板。

### 2.5 评测噪声与统计

- 官方总试验数 320；单 trial 对总平均成功率的贡献是 \(1/320 = 0.3125\)pp。
- 单任务 10 次，成功率的粒度是 10pp；单任务结论不要过度解读。
- 内部回归应配对（同一初始条件/同一扰动脚本）并至少 3–5 次重复；报告均值与 bootstrap 区间，而不是单次最好成绩。

### 2.6 单模型合规与“辅助模块”边界

- 规则原文：所有任务须基于同一模型完成，不得混合使用多个模型一起测试；模型类型不限（S2/S3）。
- 保守解释：**一个提交进程、一个主干/checkpoint**；角色头、进度头、slot 头、恢复 token 都是同一模型的头，不调用外部 LLM/检测器。
- 若需要开放词表检测：优先用 VLM 自身 cross-attention/特征蒸馏；不要把 GroundingDINO/SAM 作为第二个模型挂在推理链路。若必须使用，先向主办方书面澄清。
- 这一个合规点直接否决了 B7 的“OV-Obj 外挂检测器 + 七信号 κ”组合在推理时的默认形态。

### 2.7 多端口与动作分块

- 每个 `get_action` 返回 `meta.token`，握手 `metadata` 也带 token；缺失或不匹配会被 evaluator 拒绝（S4 §4）。
- N 个连续端口（8765 起）必须同时可用；共享 6B 后端时，per-port `reset`、历史、slot table、进度、恢复状态必须隔离（S4 §5）。
- `action_chunk_size` 是接口原生能力；用 8–16 步分块摊薄 6B 推理，但接触密集阶段用较短 chunk（4–8）以便扰动后更快重规划。
- 时延不是硬分数，但会被记录并可能展示；目标是稳定 p99，而不是追求单步最快。

## 3. 32 任务与难度/泛化备注（数据表）

> 来源：`https://unibot.unitree.com/tasks_v2/<slug>/info.json`，32 个文件，检索日期 2026-12-03。H1/H4=human_1/human_4 人为干扰备注；U3=unseen_object_3 未见物品备注；备注为官方中文原文的压缩。注意：这些备注只覆盖 human_1/human_4/unseen_object_3 三类，不是全部 10 次运行的完整脚本，但足以说明干扰/缺件类型。

| ID | Task | Difficulty | Steps | Generalization notes (zh) |
|---|---|---|---|---|
| T01 | HangCup | Easy | 2 | H1:杯子向后; H4:杯子向右; U3:缺少红色杯子和塑料架子 |
| T02 | FruitCollection | Easy | 2 | H1:水果向前; H4:水果向右; U3:缺少不同果篮 |
| T03 | PackDoll | Easy | 2 | H1:娃娃向前; H4:娃娃向右; U3:缺少绿色和紫色娃娃 |
| T04 | FruitSorting | Easy | 3 | H1:橘色盘子向左移动; H4:把梨往右移动; U3:缺少其他款式的盘子 |
| T05 | DisconnectEthernet | Hard | 2 | H1:把网线另一头也插上; H4:移动道具手握网口; U3:缺少其他颜色的短网线 |
| T06 | ColorArrangement | Easy | 3 | H1:绿色积木向右移动; H4:红色积木向前移动; U3:没有其他积木 只有塑料积木 |
| T07 | PlacePhotoFrame | Medium | 3 | H1:相框向上移动; H4:相框向上移动; U3:只有一种相框 |
| T08 | OrganizeBookshelf | Easy | 2 | H1:抓到书后挪动架子; H4:书向右 |
| T09 | ToolboxStorage | Hard | 4 | H1:胶带向后移动; H4:胶带向右移动 |
| T10 | PlugCharger | Hard | 3 | H1:抓插头前进行移动; H4:将插头拔起; U3:缺少其他颜色的插排 |
| T11 | PickOutBatteries | Medium | 3 | H1:抓取电池之前动底座; H4:抓电池之后动绿色盒子; U3:缺少黑色电池 |
| T12 | Unlock | Hard | 3 | H1:锁向左移动; H4:中途把锁拿走; U3:缺少一把绿色锁 |
| T13 | ArrangeTestTubes | Easy | 3 | H1:试管向右移动; H4:试管向左移动; U3:不同类型的试管 |
| T14 | PourOutMedicine | Hard | 2 | H1:拧开盖子之后拧动回来; H4:把瓶子向左移动; U3:缺少不同颜色的药品收纳盒 |
| T15 | OrganizeTools | Medium | 4 | H1:钳子向左移动; H4:螺丝刀向右移动 |
| T16 | FoldTowel | Hard | 5 | H1:将叠完的毛巾翻开; H4:将叠完的毛巾翻开 |
| T17 | OrganizeStationery | Easy | 5 | H1:荧光笔向后; H4:笔盒合上之后手动打开; U3:缺少黑色的文件盒 |
| T18 | PackBag | Medium | 4 | H1:把文具盒向上移动; H4:把书包向左移动; U3:缺少其他颜色的文具盒 |
| T19 | ZipUp | Medium | 2 | H1:把包向左边移动; H4:拉上拉链之后拉开 |
| T20 | PaperCupStacking | Easy | 3 | H1:把左边的纸杯向上移动; H4:把右上角的纸杯向右移动; U3:缺少不同类型纸杯 |
| T21 | ArrangePlates | Easy | 3 | H1:把盘子向前移动; H4:把架子向左边移动; U3:缺少不同类型的盘子 |
| T22 | SpellRobot | Medium | 4 | H1:字母上移动; H4:字母向左边移动; U3:缺少不同颜色的字母 |
| T23 | StorePaddle | Medium | 2 | H1:球拍向前移动; H4:球拍向左移动; U3:缺少不同的球拍套装 |
| T24 | ConveyorSorting | Medium | 2 | H1:可乐快到了然后放回传送带起点; H4:薯片快到了然后放回传送带起点; U3:缺少不同的零食 |
| T25 | StoreCups | Easy | 3 | H1:把纸杯向左移动; H4:放了第一个马上放第二个挪一下底座; U3:缺少不同颜色的纸杯 |
| T26 | PlugInEthernet | Medium | 3 | H1:把网线移开; H4:把插口移开; U3:不同的网线跟端口 |
| T27 | StackBowls | Easy | 3 | H1:把粉色碗向下移动; H4:叠了第二个之后拿下第二个; U3:除了塑料类型 |
| T28 | StoreEarphones | Hard | 4 | H1:把黄色盒子的耳机向前移动; H4:把红盒子的耳机向右移动; U3:缺少不同的收纳盒以及耳机托盘 |
| T29 | PackPhone | Hard | 3 | H1:手机向上移动; H4:外壳盖移开 |
| T30 | RemovePinnedNote | Medium | 2 | H1:把黄色钉子移到中间; H4:把绿色钉子向下移动 |
| T31 | OrganizePencilCase | Medium | 3 | — |
| T32 | SyringeWaterTransfer | Medium | 2 | — |

**任务切片（用于实验，不是官方分组）**：

- 双臂/双手协调：T16 FoldTowel、T18 PackBag、T19 ZipUp、T23 StorePaddle、T31 OrganizePencilCase、T09 ToolboxStorage、T15 OrganizeTools。
- 精密插入/对准：T10 PlugCharger、T26 PlugInEthernet、T05 DisconnectEthernet、T06 ColorArrangement、T13 ArrangeTestTubes、T32 SyringeWaterTransfer。
- 缺件/未见物：T01、T11、T18、T25（官方 notes 明示缺件）；T03/T04/T06/T07/T13/T17/T20/T21/T22/T23/T24/T26/T27/T28 有未见物备注。
- 人为干扰强：T12（中途拿走锁）、T16（翻开毛巾）、T17（合上再打开）、T19（拉上再拉开）、T27（叠第二个后拿走）、T08（抓书后挪架子）、T11/T25（动底座）。
- 长时程/多步：T09（4 步）、T16（5 步）、T17（5 步）、T22（4 步）、T28（4 步）。

## 4. 形式化与算法

### 4.1 TaskSpec

把官方指令与 `score_steps` 解析为：

\[
S = (G, O, R, C), \quad G = (v_1,\dots,v_K), \quad \sum_{k=1}^{K} w(v_k)=100
\]

- \(G\)：有序子目标序列，来自 `score_steps`；\(w(v_k)\) 为分值。
- \(O\)：对象集合，含颜色/形状/材质/数量等属性，来自指令与 info.json。
- \(R\)：空间/顺序关系（如“从右到左”“放进”“挂到标记点”）。
- \(C\)：约束（如“不要抓到积木”“缺少某物”）。

### 4.2 角色条件动作

动作分解为：

\[
a_t = (a_L, a_R^{\text{rel}}, g_L, g_R, p_t), \quad r_t \in \{L,R,BOTH,IND,NONE\}
\]

- leader 臂输出绝对动作 \(a_L\)（EE 6D 或 joint 7D）。
- follower 臂输出相对 leader/物体坐标系的动作 \(a_R^{\text{rel}}\)；执行时用当前 leader 位姿合成绝对动作。
- \(g_L,g_R\in[0,4.5]\) 连续夹爪；另有开合事件头 \(e_L,e_R\in\{0,1\}\)。
- \(p_t\in\mathbb{R}^7\) 为 pivot，按 4.3 的策略裁剪。
- 角色为 chunk 级，不是每步；避免高频抖动。

### 4.3 PAWA 的 pivot 策略

\[
p_t = \operatorname{clip}\left(p^{\text{prior}}(S) + \Delta p_\theta(o_t),\, [p_{\min},p_{\max}]\right)
\]

- \(p^{\text{prior}}(S)\)：任务级先验（多数任务 waist pitch 0/0.15、height 0.737、base 0；OrganizeTools 单独统计）。
- \(\Delta p_\theta\)：小残差头，仅在有遮挡/够不到/基座平移时激活；否则为 0。
- 裁剪范围来自数据集 min/max（F-B811），并加 rate limit。
- 基座平移检测：跟踪桌布/背景关键点，估计 2D 相似变换；若一致位移超过阈值，更新对象 slot 坐标并重规划；不建图、不定位。

### 4.4 DTR 的进度与恢复

进度：\(\pi_t \in \Delta^K\)，\(K\) 为 score_steps 数；由视觉/本体特征预测，并用夹爪事件/对象状态弱监督。

干扰分数：

\[
d_t = \lambda_1 \|\phi(o_t)-\hat\phi(o_t)\| + \lambda_2 \mathbf{1}[\text{target missing}] + \lambda_3 \|\text{base shift}\| + \lambda_4 \|\text{tracking error}\|
\]

触发条件：\(d_t>\tau_d\) 且（进度停滞 \(>T_s\) 或步骤未完成）；用滞回避免抖动。
恢复选项：

\[
r^* = \arg\max_{r\in\mathcal{R}} \left[ \hat P(\text{success}\mid r)\cdot \Delta\text{score}(r) - \lambda_t \cdot \text{time}(r) \right]
\]

\(\mathcal{R}\) = {re-detect, re-grasp, re-align, re-place, re-insert, re-support, open/close gripper, step-reset, skip-if-absent, abort-step}。
缺件跳过：仅当 TaskSpec 依赖图表明该步不是后续步的前置条件，且对象确实缺失；否则先尝试恢复。

### 4.5 损失

\[
\mathcal{L} = \mathcal{L}_{\text{BC}} + \alpha_1 \mathcal{L}_{\text{role}} + \alpha_2 \mathcal{L}_{\text{rel}} + \alpha_3 \mathcal{L}_{\text{grip-event}} + \alpha_4 \mathcal{L}_{\text{progress}} + \alpha_5 \mathcal{L}_{\text{paraphrase}} + \alpha_6 \mathcal{L}_{\text{pivot}}
\]

- \(\mathcal{L}_{\text{BC}}\)：动作回归（按维度归一化；夹爪单独权重）。
- \(\mathcal{L}_{\text{role}}\)：角色 CE/软标签。
- \(\mathcal{L}_{\text{rel}}\)：相对动作一致性/平滑。
- \(\mathcal{L}_{\text{grip-event}}\)：开合事件 BCE。
- \(\mathcal{L}_{\text{progress}}\)：score_steps 进度 CE。
- \(\mathcal{L}_{\text{paraphrase}}\)：5 条复述的 InfoNCE。
- \(\mathcal{L}_{\text{pivot}}\)：pivot 回归 + 范围惩罚。

### 4.6 在线推理伪代码（RC-BAF + DTR + PAWA）

```text
每步 t:
  1. 取 obs（4 RGB + 双臂/夹爪/EE/lower_body + language），按 obs_delta_indices 堆叠历史。
  2. 若 chunk 未耗尽且未触发干扰：执行 chunk[i]，i++，返回。
  3. 解析/缓存 TaskSpec S（language 不变，只解析一次）。
  4. 预测角色 r、进度 pi、pivot 残差、双臂动作 chunk（leader 绝对 + follower 相对）。
  5. 若 d_t > tau_d 且进度停滞：
       - 丢弃剩余 chunk；
       - 选择恢复选项 r*；
       - 若 target missing 且该步可跳过：标记 skip，进入下一步；
       - 否则执行恢复动作，重新观测。
  6. 合成 follower 绝对动作：T_F = T_L * T_F_rel。
  7. 夹爪连续值 + 事件头；pivot 裁剪/限速。
  8. 返回 action chunk（长度按阶段选择 4–16）。
```

## 5. 创新点详情

### IP-B801 RC-BAF：动态角色条件双臂动作分解

- **动机**：官方任务明确包含双手协调；三任务分片 episode 统计显示双手夹爪都闭合，但闭合次数与主导手随任务/阶段变化（F-B810）。把 14 维双臂当一个大向量，容易把 leader 与 follower 的平均动作混在一起；在物体/基座被移动时，绝对动作也缺乏几何不变性。
- **与现有方案差异**：B7 的 UniBot-Native 只是按拓扑分组，仍是绝对动作 + 二值夹爪；RC-BAF 增加**chunk 级角色**、**follower 相对动作**、**连续夹爪 + 事件辅助**，并在角色不确定时回退到绝对双臂。与 RDT/π0 的单一双臂向量相比，本点显式建模角色与相对几何；不声称超越这些工作，只利用官方数据结构。
- **技术可行性**：高。角色标签由 IP-B807 从夹爪事件/臂运动自动导出；角色头 <1M 参数；相对动作在 EE 模式可直接合成，joint 模式可用解析 IK 或关节相对增量（A/B 决定）。
- **所需资源**：2 周工程；1 GPU 周训练；无需额外数据；离线评估用留出 episode。
- **落地步骤**：①DRPL 生成角色软标签 →②角色头（chunk 级）→③leader 绝对/follower 相对动作头 →④夹爪连续 + 事件头 →⑤角色不确定回退 →⑥离线 A/B →⑦单任务真机。
- **风险**：角色伪标签噪声（软标签 + 置信度门控）；相对动作误差累积（短 chunk + leader 跟踪误差超阈值回退绝对）；独立双臂任务（保留 IND 类）；EE/joint 控制差异（先 EE，再 joint A/B）。
- **评估**：双臂任务切片（T16/T18/T19/T23/T31/T09/T15）成功率、空闲臂运动量、碰撞率、夹爪事件 F1、动作 MSE；与“绝对双臂共享头”基线配对比较。

### IP-B802 PAWA：pivot 感知的工作空间适配

- **动机**：API 没有基座位姿/全局定位；pivot 数据表明多数任务是“腰/高度预设”，只有 OrganizeTools 连续使用 pivot3/4 与 base vx（F-B811）。把“自主导航”做成 SLAM 既无观测也无必要；但完全冻结 pivot 会在够不到/遮挡/基座被移动时失败（T11/T25 notes）。
- **与现有方案差异**：B7 把 pivot 简化成“base 2 DoF + Pivot Guard”；PAWA 用真实 7 维语义、任务先验、残差头和视觉基座平移检测；与常规桌面策略“冻结底座”相比，PAWA 只在需要时小幅调整；与 SLAM/导航栈相比，PAWA 不建图、不定位，只用桌面相对坐标。
- **技术可行性**：中高。先验/裁剪/限速是确定性代码；残差头很小；基座平移检测可用背景关键点/光流 + 2D 相似变换，CPU 可跑。腰反馈用 lower_body[12:15]（高置信推断，需验证）。
- **所需资源**：1 周工程；1 GPU 天训练残差头；无额外数据；可选 unitree_sim_isaaclab 做扰动回归。
- **落地步骤**：①回放验证 pivot 语义 →②按任务统计生成 prior 表 →③残差头 + 裁剪/限速 →④背景平移检测 →⑤重锚定/重规划 →⑥A/B（zero pivot / prior / prior+residual）在 T01/T11/T15/T25 上。
- **风险**：pivot 安全范围/评测是否允许基座移动（待澄清；默认零残差回退）；平移检测误报（滞回 + 保守阈值）；OrganizeTools 之外的连续 pivot 可能 destabilize（只开小残差）。
- **评估**：成功率、够不到失败率、基座平移恢复率、关节限位/速度违规、任务完成时间；与冻结 pivot 基线比较。

### IP-B803 PI-SIG：复述不变的结构化指令接地

- **动机**：官方每任务 5 条复述（F-B809），评测指令可能不是训练时的固定模板；指令含属性/顺序/数量，单靠原始语言 embedding 容易在未见物/换色时失配。score_steps 提供免费子目标监督。
- **与现有方案差异**：B7 的 Task-Graph 只从 info.json 解析阶段，没有用 5 条复述，也没有结构化 slot 绑定；PI-SIG 增加**复述对比学习**、**TaskSpec 解析**、**VLM 自身 cross-attention 的 slot 绑定**，不引入外部 LLM/检测器。与“用大 LLM 做 planner”相比，PI-SIG 在推理时不调用第二个模型，合规且低延迟。
- **技术可行性**：高。解析器可离线构建（规则 + 160 条复述模板）；对比学习只需小投影头；slot 绑定复用 VLM cross-attention；全部单卡可训。
- **所需资源**：1 周工程；1 GPU 天；160 条复述；无需外部数据。
- **落地步骤**：①抽取 160 条复述 →②TaskSpec schema/规则解析 →③复述 InfoNCE →④slot 绑定辅助头 →⑤进度 token 注入 →⑥留出复述/未见物评估 →⑦与 RC-BAF/DTR 联调。
- **风险**：只在 5 条复述上过拟合（留一复述验证 + 同义词规则增强）；解析错误（低置信度回退原始语言）；未见物属性绑定失败（slot 辅助损失 + 视觉特征，不依赖外部检测器）。
- **评估**：复述一致性（同任务 embedding 相似度/任务分类）、slot 准确率、未见物任务成功率（T01/T11/T18/T25 等）、与“只训 canonical 指令”基线比较。

### IP-B804 DTR：扰动触发重定位与子目标恢复（本轮最高期望值）

- **动机**：规则中人为干扰占每任务 2/10 次（全量约 64 trials），30/32 任务有具体备注，且干扰常发生在任务后段（T12 拿走锁、T16 翻开毛巾、T19 拉开拉链、T27 拿走第二个碗）；这些不是“抓取失败”，而是“已完成部分被破坏”。步骤分是 tie-break，救回一个 60 分 episode 的收益高于把平均成功率从 29% 推到 31% 的不确定尝试。180s 预算允许几次恢复。
- **与现有方案差异**：B7 有相位条件化但没有运行时恢复；r3/RECON 有 TTU/裕度框架但偏重形式化；DTR 用官方 score_steps 做进度锚点，配一个**可执行的恢复选项库 + 缺件跳过**，并在 chunk 边界丢弃过期动作。它不是“异常检测器”，而是“恢复决策器”。
- **技术可行性**：中高。进度头/干扰检测可用轻量特征；恢复选项是脚本化原语 + VLA 重规划；不需要在线 RL。缺件跳过依赖 TaskSpec 依赖图，规则可实现。
- **所需资源**：2 周工程；1 GPU 周训练进度/检测头；可选仿真扰动回归；真机单任务通道验证。
- **落地步骤**：①从 score_steps + 夹爪/对象事件生成进度标签 →②训练进度头 →③实现干扰检测（对象跳变/缺失/基座平移/跟踪误差/停滞）→④恢复原语库 →⑤缺件跳过逻辑 →⑥仿真/真机扰动测试 →⑦运行时 supervisor + 回退。
- **风险**：误触发把成功变失败（滞回 + 双条件 + 小步试探 + 继续执行回退）；恢复动作本身致险（安全裁剪 + 人工规则）；缺件评分口径不明（先澄清；默认不跳过除非官方确认不可完成）；基座平移检测误差（视觉 + 保守阈值）。
- **评估**：在人工扰动脚本（移动对象/移除对象/移动基座/拉开拉链/翻开毛巾）下的恢复成功率、步骤分、误触发率、恢复耗时；与“无恢复 VLA”基线配对；优先 T12/T16/T19/T27/T11/T25。

### IP-B805 UASA：WLA-1.0 动作空间与接口对齐

- **动机**：WLA-1.0-Base 是 6B、Apache-2.0、G1 Dex1 数据训练，看似最合适的底座；但其 `action_dim=54`、`action_horizon=30`，与挑战赛 joint 23 / EE 21 不一致；VLA-Base 是 7 维单臂，不能直接做双臂。数据集相机键名也与 API 不同（F-B813/F-B815/F-B816）。
- **与现有方案差异**：B7 假定 WLA 可以直接蒸馏/冻结，且给出了未核实的 ViT patch 细节；UASA 先做**动作头重映射 + 相机键名 adapter + 动作归一化**，再谈微调。它不是新算法，而是让任何底座能参赛的“接口层”。
- **技术可行性**：高。替换动作头是标准操作；相机 adapter 是键名/分辨率映射；动作归一化用官方 stats。风险是 WLA 54 维布局未知；无法确认时只复用视觉-语言主干，动作头从零训练。
- **所需资源**：1 周工程；8×A100 80G 3–5 天（LoRA/动作头）；数据 1–2TB 量级（按任务分片）；推理 1×A100/端口或共享后端。
- **落地步骤**：①加载 WLA config/权重，核对 54 维布局 →②替换 23/21 动作头 →③相机键名/分辨率 adapter →④动作归一化/裁剪 →⑤官方数据 BC 微调 →⑥`run_client` 端到端 →⑦单任务通道。
- **风险**：54 维布局无法识别（只复用主干）；6B 推理延迟/显存（量化/共享后端/短 chunk）；许可与“单模型”解释（Apache-2.0，保守单骨干）；训练数据规模大（分片/预提取帧）。
- **评估**：动作 MSE、夹爪事件 F1、单任务成功率、p99 时延、显存；与“从零小模型”基线比较，确认预训练是否真的带来增益。

### IP-B806 CAMS：分块异步与多端口状态隔离

- **动机**：N 个连续端口、并发调用、共享 6B 模型；`action_chunk_size` 是官方能力；时延会被记录。B7 的 40ms 红线在公开 README 中没有依据，但 p99 稳定仍是工程目标。
- **与现有方案差异**：不做“每端口一份 6B”这种显存爆炸方案；做**共享后端 + per-port 状态 + 分块异步 + 过载降级**；在扰动时丢弃过期 chunk。与 B7 的“P99 超 35ms 自动降级”相比，触发条件改为实测 p99/队列长度，不设未核实硬线。
- **技术可行性**：高。标准服务工程；需要仔细做 state isolation 与队列超时。
- **所需资源**：1 周工程；1 GPU 负载测试；N=1/3/5 压测。
- **落地步骤**：①服务端骨架 →②per-port state（history/slot/progress/recovery）→③批处理队列 →④chunk 异步执行/丢弃 →⑤p99 监控/降级 →⑥N 端口压测/状态泄漏测试。
- **风险**：并发下 p99 抖动（批处理上限/超时）；状态泄漏（按 port 隔离 + 单测）；chunk 过期（扰动触发丢弃）；显存不足（量化/共享/降分辨率）。
- **评估**：p50/p99、吞吐、显存、状态泄漏、chunk 丢弃后的成功率；与“每端口独立进程”对比。

### IP-B807 DRPL：从演示自动导出角色与进度标签

- **动机**：RC-BAF 需要角色标签，DTR 需要进度标签；人工标注 32k episodes 不现实。官方数据有夹爪开合、双臂运动、score_steps，可自动导出软标签。
- **与现有方案差异**：B7 用动作聚类生成相位伪标签，缺少任务语义；DRPL 用**夹爪事件 + 对象/容器事件 + score_steps 顺序**对齐，标签更可解释。
- **技术可行性**：中。需要 per-task 事件规则；可用少量人工校验；软标签 + 置信度权重降低噪声。
- **所需资源**：1–2 周；CPU；无需 GPU。
- **落地步骤**：①提取夹爪开合/臂运动事件 →②按事件分段 →③对齐 score_steps →④生成角色/进度软标签 →⑤抽样人工校验 →⑥导出训练集。
- **风险**：任务特定事件规则多（先做 7 个双臂/长时程任务，再扩展）；缺件/干扰 episode 标签异常（降权/剔除）；进度标签顺序错（用 score_steps 约束）。
- **评估**：与人工标注子集的 agreement、角色/进度头在留出 episode 上的 F1、对 RC-BAF/DTR 下游指标的增益。

### IP-B808 SBK：单骨干合规套件

- **动机**：单模型规则；B7 的 OV-Obj/Contact-Token/七信号组合在推理时可能变成多模型管线。合规风险会直接取消成绩。
- **与现有方案差异**：不做“外挂检测器 + 外挂 LLM + VLA”的三段式；做**一个 checkpoint/backbone + 多个轻量头**；离线可用 LLM 辅助构造 TaskSpec，但在线提交进程不调用；训练期工具不随提交部署。
- **技术可行性**：高。设计约束 + 代码审计；可能损失一点开放词表性能，但换来合规与低延迟。
- **所需资源**：包含在 RC-BAF/PI-SIG/DTR 工程内；0.5 周审计。
- **落地步骤**：①列出所有推理期模型调用 →②合并到单 backbone/checkpoint →③外挂检测器蒸馏/移除 →④写模型卡与模块边界 →⑤向主办方澄清不确定项。
- **风险**：蒸馏损失（用 VLM 特征 + 辅助损失补偿）；主办方对“辅助模块”的解释不同（提前书面澄清）；单模型性能不如多模型管线（接受，合规优先）。

## 6. 实验设计

> 原则：先用不计分的单任务通道做 smoke test，再用全量 32 任务提交；离线/仿真只做筛子，不把仿真当最终结论。所有对比尽量配对（同一初始条件/扰动脚本），报告均值 + bootstrap 区间。

| ID | 假设 | 设置 | 指标 | 任务切片 | 预算 |
|---|---|---|---|---|---|
| E-B801 | RC-BAF 优于绝对双臂共享头 | 绝对双臂 vs 角色条件相对 vs 角色条件绝对；同数据/同 chunk | 成功率、空闲臂运动、碰撞、夹爪 F1、动作 MSE | T16/T18/T19/T23/T31/T09/T15 | 1 GPU 周 |
| E-B802 | PAWA 的 prior+残差优于冻结/全连续 | zero pivot vs task prior vs prior+residual；OrganizeTools 单独 | 成功率、够不到失败、基座平移恢复、限位违规 | T01/T11/T15/T25 | 1 GPU 天 + 真机 |
| E-B803 | 复述对比 + TaskSpec 提升未见物/换词 | canonical only vs 5 复述 vs 5 复述+对比 vs +slot | 复述一致性、slot 准确率、未见物成功率 | T01/T11/T18/T25 + 留一复述 | 1 GPU 天 |
| E-B804 | DTR 提升人为干扰下的成功率/步骤分 | 无恢复 vs 检测 only vs 检测+恢复 vs +缺件跳过 | 恢复成功率、步骤分、误触发、恢复耗时 | T12/T16/T19/T27/T11/T25 | 2 周 + 真机 |
| E-B805 | WLA 预训练带来正增益 | 从零小模型 vs WLA 主干+新头 vs VLA-Base 对照 | 动作 MSE、单任务成功率、p99、显存 | 5 个代表任务 | 3–5 天/轮 |
| E-B806 | 共享后端满足 N 端口并发 | 每端口独立 vs 共享+批处理；N=1/3/5 | p50/p99、吞吐、显存、状态泄漏 | 服务压测 | 1 周 |
| E-B807 | 自动标签足够训练角色/进度头 | 人工子集 vs DRPL 软标签 | agreement、F1、下游增益 | 7 个任务 | 1–2 周 |
| E-B808 | 全系统 > 单点之和 | 逐步加 RC-BAF/PI-SIG/DTR/PAWA | 32 任务平均成功率、步骤分、完成时间 | 全量 | 持续 |

**消融顺序**：基线（WLA/UASA + 绝对双臂 + canonical 指令 + 冻结 pivot）→ +RC-BAF → +PI-SIG → +DTR → +PAWA → +CAMS。每步只改一个变量；如果某步在配对测试中不显著，回退，不堆模块。

**失败分析**：每个失败 episode 标注失败阶段（来自 score_steps）、失败模式（抓空/滑落/碰撞/对不准/目标移动/缺件/超时）、是否可恢复；用这些标签更新 DTR 的触发阈值与恢复选项，不直接做在线 RL。

## 7. 资源预算

| 项目 | 估算 | 说明 |
|---|---|---|
| 数据 | 32 个 LeRobot 数据集；原始视频 1–2TB 量级（取决于 AV1 码率） | 按任务分片下载；可预提取帧/降分辨率；训练用 4 相机 |
| 训练 | 8×A100 80G，3–5 天/轮（6B LoRA/动作头） | 全参微调需 16×H100 量级；先 LoRA/头微调 |
| 推理 | 1×A100 80G/端口，或共享后端 | 6B + 4 相机 + chunk 8–16；4-bit/FP16；p99 压测 |
| 工程 | 6–8 周，2–3 人 | 数据 adapter、动作头、RC-BAF、PI-SIG、DTR、服务 |
| 评估 | 单任务通道 + 全量 32 任务 | 单任务通道不计分；全量提交是唯一排名 |
| 风险缓冲 | 20% | 评测口径/许可/服务稳定性 |

## 8. 官方测试节奏（建议，不是官方承诺）

公开页未给出提交频率/评测窗口；以下为自建节奏，实际以主办方通知为准：

1. **第 1 周**：数据/接口 adapter + WLA 动作头 + `run_client` 端到端；单任务 smoke test（T01/T16）。
2. **第 2–3 周**：绝对双臂基线 + RC-BAF + PI-SIG 离线；单任务通道跑 5 个代表任务。
3. **第 4–5 周**：DTR + PAWA；用脚本化扰动（移动/移除/基座平移）做回归；单任务通道跑 10 个任务。
4. **第 6 周**：CAMS N 端口压测；全量 32 任务单任务通道；修复 top-5 失败模式。
5. **第 7 周**：第一次全量提交；记录每任务成功率/步骤分；不要用 29.7% 作目标。
6. **第 8 周**：根据真实榜单/失败分析做一次小步迭代；只保留有配对增益的模块。

## 9. 待澄清问题（提交前必须问）

1. **pivot 语义与安全范围**：pivot3/4/5 的官方定义、腰/基座映射、最大速度/高度、是否允许基座移动；`lower_body` 15 维是否确为 12 腿+3 腰。
2. **相机键名映射**：`cam_left_high/right_high` 是否就是数据集 `head_stereo_left/right`；评测机器人是否使用同一标定；API 是否未来提供 `camera_params`。
3. **指令**：评测是否使用 5 条官方复述之一，还是固定 canonical；是否允许模型在 episode 内看到多条复述。
4. **缺件变体**：T01/T11/T18/T25 的“缺少某物”如何计分；缺失目标是否仍可通过完成剩余步骤拿部分分；DTR 的 skip-if-absent 是否合规。
5. **人为干扰**：是否允许移动基座（T11/T25 notes）；机器人是否允许用 pivot 主动移动基座；人手安全边界。
6. **单模型边界**：轻量辅助头/离线解析器/外挂检测器是否算“多个模型”；能否在提交中说明模块边界。
7. **底座许可**：WLA-1.0-Base（Apache-2.0）是否可用于比赛；VLA-Base 的许可；是否允许公开预训练权重/外部数据。
8. **评测资源**：N 台机器人、每端口 GPU/内存、网络延迟、提交频率、是否可中途取消 chunk。
9. **动作分块**：`action_chunk_size` 执行期间是否可被 `get_action` 打断；返回短 chunk 是否允许。
10. **时延**：是否有隐性门槛/credibility 阈值；p99 目标是多少。

## 10. 来源清单

> 所有外部 URL 检索日期：**2026-12-03（UTC）**。飞书手册/任务 wiki 部分内容在直连时被拦截，使用 `r.jina.ai` 镜像读取；关键规则以中英文手册交叉核对。榜单/运行记录为占位数据，已单独标注。

| 编号 | 来源 | URL | 用途 |
|---|---|---|---|
| S1 | UniBot 挑战赛主页 | https://unibot.unitree.com/challenges.html | 32 任务、32k episodes、169h、双手协调 |
| S2 | 参赛手册（中文，飞书） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 单模型、10 次/任务、5 类泛化、180s、排序 |
| S3 | Participant Handbook（英文，飞书） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 同上，交叉核对 |
| S4 | 提交模板 README | https://github.com/unitreerobotics/unibot_submission/blob/main/README.md | 观测/动作/端口/chunk/时延 |
| S5 | HF 数据集 collection | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 32 个 G1_Dex1 数据集、约 1k episodes/任务 |
| S6 | HF 单任务数据集（FoldTowel 示例） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FoldTowel | meta/info.json、stats.json、tasks.parquet、parquet 数据 |
| S7 | 任务 info.json（模式） | https://unibot.unitree.com/tasks_v2/&lt;slug&gt;/info.json | 32 任务、score_steps、泛化备注、难度 |
| S8 | 排行榜页面/JSON | https://unibot.unitree.com/leaderboard.html；https://r.jina.ai/https://unibot.unitree.com/leaderboard_data.json | 占位数据、generated_from、29.7% |
| S9 | 运行记录 | https://unibot.unitree.com/runs.html | 256/256、占位 |
| S10 | 详情页示例 | https://unibot.unitree.com/details.html?model=MolmoAct2&user=DexHacker | 视频占位 |
| S11 | WLA-1.0-Base | https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base | 6B、Apache-2.0、action_dim 54、horizon 30 |
| S12 | VLA-Base | https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base | 7B、action_dim 7、horizon 16 |
| S13 | WMA-0-Base | https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base | gated、Apache-2.0；默认关闭 |
| S14 | Unitree 开源页 | https://www.unitree.com/mobile/opensource | WLA-1.0 6B、2500h、64 任务 |
| S15 | unitree_sim_isaaclab | https://github.com/unitreerobotics/unitree_sim_isaaclab | 可选仿真扰动回归 |
| S16 | 本工作区 r3/RECON | /home/runner/work/xuen/xuen/workspace/rounds/cand-20261024-183730-r3.md | 占位榜单复核、可恢复性优先 |
| S17 | 本工作区 B7 状态 | /home/runner/work/xuen/xuen/workspace/research.md | 继承与修剪基线 |

**未能核实/限制**：

- 飞书任务 wiki 的逐任务完整泛化蓝图未全部抓取；本报告用 32 个 `info.json` 的 `generalization` 字段替代。
- 真实榜单尚未发布；29.7% 是 `gen_leaderboard.py` 生成的占位值，不能作为 SOTA 或目标。
- WLA-1.0 的 54 维动作布局、训练配方、是否支持 23/21 输出，模型卡未说明；需加载权重核对。
- 评测机器人相机标定是否与数据集一致、是否允许基座移动/缺件跳过，需主办方书面确认。

## 11. 下轮预告与押注

- 若下轮灵感词是“记忆/长时程”：把 DTR 的进度锚点扩展为跨 chunk 的 episodic memory，但仍受 180s 与单模型约束。
- 若“仿真/Sim2Real”：用 `unitree_sim_isaaclab` 做扰动回归，但先校准相机/接触参数，避免把仿真当最终结论。
- 若“主动学习/数据选择”：用 DTR 触发片段做难例挖掘，优先补 T12/T16/T19/T27 的干扰恢复数据。
- 若“世界模型”：只在离线合成数据期权池评估 WMA-0；默认不进入在线推理。
- 若“灵巧手/触觉”：先核实 API 是否新增传感器；当前 API 没有，不能把触觉写进主方案。

**结尾一句话**：本轮最值得押注的是“**DTR（官方 score_steps 进度锚点 + 人为干扰恢复/缺件跳过）+ RC-BAF（动态角色条件双臂相对动作）**”；PI-SIG 用 160 条官方复述做低成本指令泛化，PAWA 把“自主导航”降级为条件性 pivot 适配，UASA/CAMS 负责让 6B 底座在 23/21 动作空间与 N 端口评测下真正跑起来。
<!-- ARTIFACT:END -->
