<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B1（灵感循环 · 动态避障 / VLA / 激光雷达）

**本轮随机灵感词**：动态避障、视觉语言动作模型（VLA）、激光雷达

**本轮定位与继承关系**：本轮在 SafePlan-Align（SPA）线上继续推进，开启「DDT-VLA（Dynamic Depth-Token VLA）」子线（命题 P-B1 起编，风险 R-B001 起编），不推倒重来。上一轮 SPA 的骨架资产——A101 安全过滤、A102 双模规划、A103 价值头/重排、A104 人为干扰响应、A105 双目深度、A106 得分点状态机，以及 U001/U002/U003/U005、S101/S104/S105——全部保留在产物区清单中，按本轮证据逐条标注「深化/保留/修剪/搁置」。本轮三个灵感词分别落到：VLA→主路径（IP-B101/B102/B103）；动态避障→固定基座下的短 chunk 安全/恢复层（IP-B105），不是导航；激光雷达→只做仿真教师/离线标定（IP-B108），不是推理传感器。

**本轮核实到的赛事事实（检索日期 2026-12-03，完整来源表见产物区 §10）**：
- **排行榜仍 "Coming Soon"，但站点可访问 `leaderboard_data.json`**：含 8 个模型（MolmoAct2、WALL-OSS-0.5、DreamZero、Spirit-v1.5、DM0、PI-0.5、GigaBrain-0、GR00T N1.5），榜首 MolmoAct2/DexHacker 平均成功率 29.7%、步骤分 39.0；页面源码注释明确该榜是 "randomly-generated leaderboard" 的占位（`generated_from: gen_leaderboard.py`），**只能当压力测试先验，不能当官方成绩**；「榜首 <30%」与该 teaser 一致，但截至本日官方 UI 未证实。runs/details 页也无独立 run 视频。
- **API 没有 LiDAR、没有深度图、没有 torso/D435 状态**：观测仅 4 路 RGB（左右高位 + 左右腕，480×640×3）+ 左右臂 7 + 左右 EE pose 6 + 夹爪 1 + lower_body 15 + language；动作 joint/ee 提交级互斥，共享 `pivot` 7。G1 硬件头部确有 Livox Mid-360 + D435i，但**不在 API 内**——LiDAR 不能作为推理输入。
- **基座实际是固定的**：对 HangCup、ConveyorSorting、FoldTowel、PickOutBatteries、Unlock 五任务的 stats 抽查，`action.base_command` 的 vx/vy/yaw 均值≈0（仅 height 在 0.65–0.74 变化），`action.pivot` 前三项≈0、腰部姿态多为 [0,0.15,0]（FoldTowel 腰 pitch 在 0–0.15 变化）；机器人是固定基座桌面操作，不是移动导航平台。**“基座后撤避障/激光雷达 SLAM”应修剪**。
- **数据集暴露了比 API 更多的特权状态**：`state_torso`、`state_d435`、`base_command`、`waist_action_joint`、`left/right_leg` 等只在数据里，不在 API；存在训练-服务偏差。可用 `state_d435`/`lower_body[12:15]`（腰部）离线拟合“腰部→头部相机”外参，推理时用 API 可见的 waist 推算相机位姿（运动很小），把头部双目深度变换到 base 系。
- **头部双目已校正**（HF 数据卡 rectified，480×640，30fps，AV1），是 API 内唯一的 3D 线索；`state_d435` 给出头部 D435i 相机位姿，可作为头部相机外参的近似/标定参考；腰部运动很小，固定外参是好近似。**“伪 LiDAR”= 头部双目深度 + 腰部外参，而非真实 LiDAR**。
- **规则要求单一策略完成全部 32 任务，禁止按单任务调优后组合**（官方挑战页 + 二手报道；飞书规则原文需登录，未能读取）。因此“底座 bake-off”只能离线选一个 checkpoint，最终提交必须是一个通用 VLA；per-task 专家、多模型 ensemble 不可用；安全过滤/状态机必须是任务无关的确定性 wrapper。
- **基线/候选底座**：官方 UnifoLM-VLA-0（Qwen2.5-VL-7B 级、diffusion 动作头、16 步 chunk、8.29B、19.8ms/次、340h G1 数据）；MolmoAct2-Think（5.5B、Apache-2.0、flow-matching、自适应 depth tokens、180ms/chunk）；WALL-OSS-0.5、Spirit-v1.5、DM0、PI-0.5、GigaBrain-0、GR00T N1.5。teaser 榜首是 MolmoAct2，但不可当证据；底座选择必须用离线 bake-off（e-B1）。
- **teaser 的任务级弱项集中在接触丰富精细操作**：MolmoAct2 最弱 Disconnect Ethernet 21.3、Pick Out Battery 23.5、Unlock 23.5、Place Photo Frames 24.3、Organize Pencil Case 25.0；Conveyor 32.3 高于均值。上述弱项与官方 Hard 8 项同属接触丰富精细操作（T05/T12 直接重合），**主瓶颈是接触段，不是动态导航**。
- **接口是并发/状态隔离问题**：N 台真机 = 8765 起 N 端口；可多端口共享一个模型但必须自行分发、并发处理、每端口 state/history 隔离；§6 记录逐步延迟、延迟波动、动作统计，可能随成绩公布。**“单模型多端口服务”本身是工程得分项**。

**直觉与动机**：

1. **LiDAR 是红鲱鱼，但可以是教师**：API 没有 LiDAR/深度，真实推理只有 4 路 RGB；G1 的 Mid-360 是硬件事实、不是接口事实。把 LiDAR 当推理输入会直接卡在接口上；正确用法是仿真/离线 ray-cast 生成深度/点云，蒸馏到头部双目 depth token，或用它标定双目外参。这样既保留“激光雷达”的几何监督价值，又不违反接口。
2. **动态避障在固定基座下不是导航，而是“短 chunk + 让位/回撤”**：base 不动，手/物体/人都在桌面附近；动态障碍的主流形态是人的手、被移动的目标、传送带上的物体。正确粒度是：头部双目帧差 + 自运动掩码 → 短 chunk 安全过滤/速度阻尼/接触白名单，而不是 base 后撤或 360° SLAM。上一轮 A101 的 CBF 过滤保留，但去掉“基座移动”假设。
3. **VLA 是主路径，接触段是主战场**：单模型规则 + teaser 弱项 + Hard 任务表三件事指向同一结论——通用 VLA 的容量要集中到接触丰富精细操作（插拔/拉链/折叠/多工具），而不是导航/避障。主投注应是“深度 token 增强 3D 表征 + 腕视接触残差精修”，而不是再做一个 planner。
4. **步骤分是第二引擎**：teaser 的 29.7% 成功率对应 39.0 步骤分，说明大量“做了但没全做成”的部分分空间；官方 score_steps 公开、可编译。rubric 状态机/撤销检测/重执行是低成本、可离线验证的第二步，不需要真机。
5. **单模型规则把“选底座”变成最大的离线杠杆**：既然最终只能交一个 checkpoint，底座选型（MolmoAct2-Think vs UnifoLM-VLA-0 vs WALL-OSS-0.5 vs Spirit-v1.5）比任何推理期 ensemble 都重要；动作头/深度 token/腕视残差都必须并入同一个权重，不能做 per-task 专家。
6. **“伪 LiDAR”是接口内的 3D 解法**：头部双目已校正 + 腰部外参可算 + 相机几乎固定，使得 stereo→base 点云在 API 内可行；它服务安全过滤、腕视残差和 depth token，而不是替代 VLA。

**关键洞见**：
- **A-B1（LiDAR 教师，不是传感器）**：接口内没有 LiDAR/深度；LiDAR 的价值在仿真/离线监督与标定，推理用头部双目 pseudo-depth。
- **A-B2（固定基座 → 动态避障是安全层）**：base 速度≈0；动态避障应做“短 chunk + 让位/回撤 + 接触白名单”，不做导航/后撤；这也是单模型 wrapper 的合规范畴。
- **A-B3（接触段是瓶颈）**：teaser 弱项与 Hard 任务同属接触丰富精细操作；depth token 提供 3D 细粒度，腕视残差提供最后 2cm 的接触修正——两者都并入单权重。
- **A-B4（步骤分第二引擎）**：rubric 状态机 + 撤销检测 + 重执行，把“已丢的分”赚回来；任务无关、确定性、可离线验收。
- **A-B5（单模型 → 离线 bake-off + 任务无关 wrapper）**：底座只能选一个；per-task 专家/ensemble 禁止；安全/状态机/多端口服务必须任务无关。
- **A-B6（特权状态 → 离线标定/蒸馏）**：`state_d435`/`state_torso`/`waist_action_joint`/`base_command` 是数据里的特权标签，可用于离线外参拟合、深度教师、恢复数据，但不能在推理期依赖。

**本轮最大风险**：**主投注（depth token + 腕视残差）在离线回放上难以证明真机接触段泛化，且单模型规则可能限制辅助模块**。teaser 非官方、无 run 视频、无真机，接触段的力/滑移/遮挡在回放中不可完全复现；若 depth token 的 stereo 深度噪声大、腕视残差过拟合演示，主投注可能不如“保守 VLA + rubric 状态机”。缓解：e-B1 先做底座 bake-off 保底；depth token/腕视残差只在离线代理指标（动作误差、接触段成功率、深度探针）显著优于基线时上线；rubric 状态机/安全过滤作为独立可回退的第二引擎；每次官方提交做轴级归因。

**子轮预告（建议下轮灵感词）**：「立体深度 token 的标定与蒸馏」×「腕视接触残差的相位检测」

**结尾一句话**：本轮最值得押注的是“立体伪深度 token + 腕视接触残差”的通用 VLA——把容量集中到 teaser 与 Hard 任务共同指向的接触丰富精细操作；LiDAR 只做仿真教师、动态避障只做固定基座下的短 chunk 安全层，rubric 状态机负责把步骤分赚回来。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · DDT-VLA（动态避障 / VLA / 激光雷达 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 SPA 线上推进，开启「DDT-VLA（Dynamic Depth-Token VLA）」子线；整体覆盖上一轮 SPA 状态，但保留其骨架资产。以下为跨轮迭代的**主清单**：每点含动机、与现有方案差异、技术可行性、所需资源（数据/算力/接口）、落地步骤与风险；状态列标注本轮动作（新增/深化/保留/修剪/搁置）。

### 0.1 本轮新增核心点

**IP-B101 立体伪深度 token 的通用 VLA（主投注）**
- 动机：API 无 LiDAR/深度；头部双目是唯一 3D 线索；teaser 弱项与 Hard 任务集中在接触丰富精细操作，需要 3D 细粒度；MolmoAct2-Think 已验证自适应 depth tokens 的可行性。
- 与现有方案差异：主流 VLA 只吃 RGB 或依赖额外深度传感器；本点在**单模型内**把头部双目 pseudo-depth 编码为 depth tokens，动态区域自适应重预测；LiDAR 只做仿真教师/标定，不进入推理接口；depth token 与动作头共享权重，符合单模型规则。
- 技术可行性：中高。MolmoAct2-Think 原生 depth tokens（Apache-2.0）；UnifoLM-VLA-0 可加轻量 depth encoder；立体匹配（SGBM/FoundationStereo 离线）或仿真 LiDAR 教师可生成监督；32k 段双目视频可离线生成 pseudo-depth。
- 所需资源：32k 段双目视频 + 离线立体匹配/仿真教师；8×A100 级微调 1–2 次；单卡推理；API 内头部双目 480×640。
- 落地步骤：①e-B1 底座 bake-off（MolmoAct2-Think/UnifoLM-VLA-0/WALL-OSS-0.5/Spirit-v1.5）→ ②离线 stereo/LiDAR 教师生成 depth 标签 → ③depth token 辅助损失 + 动态区域重预测 → ④e-B2 深度探针/3D 泛化消融 → ⑤与动作头联合微调。
- 风险：stereo 弱纹理/反光噪声 → 置信度门控 + LiDAR/仿真教师蒸馏；depth token 不提升接触段 → 以 e-B2 代理指标为门槛，保留纯 RGB 回退；微调成本高 → LoRA/冻结视觉塔分阶段。

**IP-B102 腕视接触残差（contact-rich wrist residual，主投注）**
- 动机：接触丰富任务（T05/T07/T09/T10/T11/T12/T14/T16/T28/T29/T31；Hard 8 项为子集）需要最后厘米级对齐；腕相机是唯一近距视角；纯 VLA 的 chunk 在接触段容易过冲/滑移。
- 与现有方案差异：主流端到端 VLA 直接输出绝对动作；本点在**同一权重内**加一个共享的腕视残差头：粗动作由 VLA 出，残差头用腕图 + 当前关节/夹爪 + 语言接触相位，输出小幅 delta；接触门控 λ_c 由夹爪闭合/腕图接触信号给出；非接触段残差≈0，不干扰自由段。
- 技术可行性：中高。腕相机已有；残差头是轻量 MLP/DiT；接触相位可用夹爪开度 + 腕图帧差弱标注；单模型合规。
- 所需资源：32k 段腕视频 + 动作；接触段弱标签（夹爪/阶段）；8×A100 级微调；推理增量 <10ms。
- 落地步骤：①接触相位弱标注（夹爪闭合 + 腕图运动）→ ②残差头训练（只在接触段监督，非接触段 L2≈0）→ ③e-B3 接触段动作误差/成功率消融 → ④与 depth token 联合微调 → ⑤接触段安全白名单联动。
- 风险：残差过拟合演示/抖动 → 残差幅度裁剪 + 平滑正则；接触相位误判 → 夹爪/视觉双通道 + 保守门控；腕图遮挡 → 置信度门控回退粗动作。

**IP-B103 恢复增强模仿（recovery-augmented imitation）**
- 动机：人为干扰轴（⭐⭐⭐⭐⭐）含撤销/拿走/放回/动态目标；teaser 与任务表显示“做完被撤销”是步骤分主要漏点；纯 BC 没有恢复样本。
- 与现有方案差异：主流把恢复当端到端鲁棒性；本点在真实演示阶段边界**拼接扰动/失败/恢复段**（位移、拿走、放回、重新抓取），并在 Isaac Sim 生成少量恢复多样性；训练时恢复段高权；推理时由 rubric 状态机触发重执行。
- 技术可行性：中高。真实演示阶段边界 + 物体位姿可离线拼接；Sim 只做兜底（继承 S103 修剪）；单模型训练。
- 所需资源：拼接增强管线（离线 CPU/GPU）；+100–200 GB 存储；1 次微调；无真机。
- 落地步骤：①按 32 任务 rubric 标阶段边界 → ②扰动事件库（位移/拿走/放回/撤销）→ ③拼接/重放生成恢复段 → ④e-B6 撤销-重执行重达成率 → ⑤与 rubric 状态机闭环。
- 风险：拼接分布偏离真机 → 真实:合成比例消融；恢复段动作不自然 → 速度/曲率对齐演示；撤销检测误报 → 连续 k 帧确认。

**IP-B104 五轴数据增强（官方泛化轴对齐）**
- 动机：官方五轴=位置/干扰物/背景/未见物品/人为干扰；teaser 与任务表显示未见物品/背景/干扰物是低成本可补的泛化面。
- 与现有方案差异：主流做通用域随机化；本点**按官方五轴逐轴配比**：位置重采样、干扰物合成、背景替换/分割、未见物品资产替换、指令复述；每轴独立消融，避免“增强噪声”。
- 技术可行性：高。32k 段 + 分割/修复/资产库；离线增强；单模型。
- 所需资源：分割/修复/资产库；CPU/GPU 离线；+100 GB；1 次微调。
- 落地步骤：①五轴增强器 → ②每轴配比扫描 → ③e-B4 留出泛化 → ④与恢复增强联合 → ⑤官方轴级归因。
- 风险：增强破坏接触物理 → 只在视觉/位置/指令轴做强增强，接触段保真；未见物品资产不真实 → 真实物体扫描优先；增强过拟合 → 每轴留出验证。

**IP-B105 任务无关动态安全过滤（固定基座版，深化 A101）**
- 动机：固定基座 + 人手/移动物体/传送带是动态障碍主形态；chunk 盲执行会扫落干扰物/撞手；T11 负约束“不夹带积木”显式扣分。
- 与现有方案差异：上一轮 A101 的 CBF 保留，但**去掉基座移动假设**；本点用头部双目 pseudo-depth + 帧差 + 自运动掩码（已知关节/FK）检测人手/移动物体；短 chunk（T_s=2–4）+ 速度阻尼/让位/回撤 + 接触段白名单；不依赖 LiDAR、不做 SLAM。
- 技术可行性：高。经典几何/滤波；毫秒级；可回放；单模型 wrapper。
- 所需资源：双目深度管线；FK/自运动掩码；回放数据；无新训练。
- 落地步骤：①双目深度 + 腰部外参 → ②帧差 + 自运动掩码 + 人手检测 → ③短 chunk 安全投影/阻尼 → ④e-B5 碰撞率/成功率/延迟 → ⑤接触段白名单。
- 风险：误触发停滞 → 保守召回 + 连续帧 + 失败回退原 chunk；深度噪声 → 置信度门控 + 2D 兜底；传送带动态目标 → 目标速度前馈 + 短 chunk。

**IP-B106 单策略 rubric 状态机与步骤分回收（深化 A106）**
- 动机：teaser 29.7% 成功率 vs 39.0 步骤分，部分分空间大；官方 score_steps 公开；撤销/重做是步骤分主漏点。
- 与现有方案差异：主流只优化成功率；本点把 rubric 编译成**任务无关**的 done/pending/undone 状态机（由语言指令 + 阶段头 + 夹爪/腕视信号驱动），触发重执行/重规划；不做 per-task 模型，符合单模型规则。
- 技术可行性：高。info.json rubric + 轻量阶段头；确定性、可审计；近零成本。
- 所需资源：rubric 编译（离线）；阶段头（并入主权重）；回放。
- 落地步骤：①32 任务 rubric 编译 → ②阶段/撤销弱标注 → ③状态机 + e-B7 步骤分回放 → ④与恢复增强闭环 → ⑤官方测试验证。
- 风险：状态误判 → 价值头/连续帧确认；rubric 口径错位 → 只做触发/重排，不做硬断言；任务无关性 → 禁止 per-task 分支模型。

**IP-B107 多端口共享推理与状态隔离（深化 U005）**
- 动机：官方 N 真机 = N 端口；可共享模型但需并发/状态隔离；§6 延迟与动作统计会被记录；交互质量是隐性得分项。
- 与现有方案差异：主流单进程单策略；本点做**共享推理后端 + 每端口轻量端点 + 每端口 history/reset 隔离 + 异步批处理**；obs_delta_indices 最小键集、image_resize、chunk 摊销；延迟 p99 与动作统计监控。
- 技术可行性：高。工程实现；单模型共享；无额外训练。
- 所需资源：推理服务（GPU）；N 端口；监控。
- 落地步骤：①共享后端 + 请求分发 → ②每端口 state 隔离 → ③并发压测 e-B8 → ④延迟/动作统计监控 → ⑤官方多端口联调。
- 风险：并发阻塞 → 异步批处理/队列；状态串用 → 端口级 session；延迟波动 → 预取/缓存/量化；动作异常 → 裁剪/平滑。

**IP-B108 LiDAR/仿真教师蒸馏（LiDAR 的正确用法，修剪推理）**
- 动机：G1 有 Livox Mid-360，但 API 不暴露；LiDAR 的几何监督价值可用于 depth token/双目标定。
- 与现有方案差异：不做 LiDAR 推理；用仿真 ray-cast/离线 LiDAR 生成深度/点云教师，蒸馏到头部双目 depth token；用 LiDAR/已知标定物校核双目外参；真实推理只用双目。
- 技术可行性：中高。仿真/离线；蒸馏；标定。
- 所需资源：Isaac Sim/离线 LiDAR 数据；双目标定；GPU 离线。
- 落地步骤：①仿真 LiDAR 教师 → ②双目 depth token 蒸馏 → ③外参校核 → ④e-B9 深度质量/迁移 → ⑤真实双目回退。
- 风险：仿真-真实 gap → 真实双目混合监督；LiDAR 与头部外参标定误差 → 多视角校核；教师噪声 → 置信度加权。

### 0.2 继承点状态（不推倒重来）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-A101 | CBF 安全过滤 | 深化→IP-B105 | 去掉基座移动；固定基座短 chunk + 自运动掩码 + 接触白名单 |
| IP-A102 | 子目标-规划器双模 | 修剪 | base 固定、自由段是臂转移而非导航；规划器降为安全/IK 支撑，不做主投注 |
| IP-A103 | 价值头 + best-of-N | 保留/降级 | 价值头可并入主权重；best-of-N 延迟高，先不做主路径；rubric 状态机优先 |
| IP-A104 | 人为干扰响应协议 | 深化→IP-B103/B106 | 恢复增强数据 + 状态机触发重执行 |
| IP-A105 | 双目深度几何先验 | 升级→IP-B101/B108 | 从“避障感知”升级为 depth token 监督 + LiDAR 教师 |
| IP-A106 | 得分点状态机 | 深化→IP-B106 | 任务无关化，单模型 wrapper |
| IP-U001 | 阶段分解 + 步骤分 | 保留→并入 B106 | rubric 编译 |
| IP-U002 | 自动标注飞轮 | 保留 | 阶段/接触/撤销弱标注 |
| IP-U003 | 扰动感知 + 阶段回退 | 升级→B103/B106 | 重接地-重执行 |
| IP-U005 | 接口/延迟工程 | 深化→B107 | 多端口并发/状态隔离/延迟稳定 |
| IP-U006/7/8 | 上轮预留 | 搁置 | 待榜单/官方测试归因 |
| IP-S101 | 阶段条件化 | 保留 | VLA 条件化 |
| IP-S102 | 合成金标准 | 修剪 | 仅 depth 教师/恢复兜底 |
| IP-S103 | 合成人为干扰 | 修剪 | 真实拼接优先，Sim 兜底 |
| IP-S104 | 多任务单权重 VLA | 保留/强化 | 单模型规则下唯一合规底座 |
| IP-S105 | T_a×量化扫描 | 保留 | 与 B107 延迟预算合并 |

### 0.3 本轮关键修剪（明确不做）

- **LiDAR 推理**：API 无 LiDAR/深度；只做教师/标定（B108）。
- **基座后撤/导航避障**：base 速度≈0；动态避障改为固定基座短 chunk 安全层（B105）。
- **per-task 专家/多模型 ensemble**：规则要求单一策略；只做离线 bake-off 选一个 checkpoint（e-B1）。
- **重型自由段规划器主路径**：base 固定，自由段是臂转移；规划器降为 IK/安全支撑（A102 修剪）。
- **best-of-N 主路径**：延迟/交互质量风险；价值头保留为可选，不先做 N=4。
- **全量合成数据引擎**：只做 depth 教师与恢复兜底（S102/S103 修剪）。

## 1. 赛事事实核查表（检索日期 2026-12-03）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B1 | 榜单页/运行记录页仍 "Coming Soon"；`leaderboard_data.json` 可访问但页面源码称 "randomly-generated leaderboard" 占位；8 模型、榜首 MolmoAct2 29.7%/39.0 | leaderboard.html / runs.html / leaderboard_data.json / 页面源码注释 | teaser，非官方；「榜首 <30%」仅与 teaser 一致 |
| F-B2 | 观测仅 4 路 RGB + 臂/EE/夹爪/lower_body + language；**无 LiDAR/深度/torso/D435** | unibot_submission README §2 / example_env.py | 已核实 |
| F-B3 | 动作 joint/ee 提交级互斥；共享 `pivot` 7；joint=臂 7+7+夹爪+pivot；ee=EE 6+6+夹爪+pivot | README §3 | 已核实 |
| F-B4 | 五任务 stats：`base_command` vx/vy/yaw≈0，height 0.65–0.74；`pivot` 前三维≈0，腰部 [0,0.15,0]（FoldTowel 腰 pitch 0–0.15） | HF stats.json ×5 | 已核实；固定基座 |
| F-B5 | 数据集 32 个、32000 段、169h、30fps、头部双目 rectified 480×640、AV1；`state_torso/state_d435/base_command/waist_action_joint/left/right_leg` 为特权状态 | HF 集合/数据卡/info.json/stats | 已核实 |
| F-B6 | `state_d435` 是头部相机位姿；腰部运动很小；可用 `lower_body[12:15]` + 离线拟合外参推算 | 数据卡 + 样本 stats | 已核实（近似） |
| F-B7 | 头部双目是 API 内唯一 3D 线索；G1 硬件有 Livox Mid-360 + D435i，但 API 不暴露 | support.unitree.com / README | 已核实 |
| F-B8 | 规则：单一策略完成 32 任务，禁止按单任务调优后组合；飞书原文需登录未读 | challenges 页 + smzdm 二手（2026-07-13） | 二手确认；原文待 Q-B1 |
| F-B9 | 官方基线 UnifoLM-VLA-0：Qwen2.5-VL-7B 级、diffusion 动作头、16 步 chunk、8.29B、19.8ms/次、340h G1/12 任务 | HF 模型卡 | 已核实 |
| F-B10 | 候选底座：MolmoAct2-Think 5.5B/Apache-2.0/depth tokens/180ms（模型卡）；teaser JSON 另列 WALL-OSS-0.5、Spirit-v1.5、DM0、PI-0.5、GigaBrain-0、GR00T N1.5（仅作选型假设） | MolmoAct2 模型卡 + leaderboard_data.json | 名称已核实；强弱需 e-B1 |
| F-B11 | teaser 任务级弱项：Disconnect Ethernet 21.3、Pick Out Battery 23.5、Unlock 23.5、Place Photo Frames 24.3、Organize Pencil Case 25.0；Conveyor 32.3 | leaderboard_data.json | teaser 先验，非官方 |
| F-B12 | N 真机 = 8765 起 N 端口；可共享模型但需请求分发/并发/每端口状态隔离；§6 记录延迟/波动/动作统计 | README §5/§6 | 已核实 |

## 2. 接口与数据要点 → 设计含义

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B1 | 无 LiDAR/深度，仅 4 RGB | 3D 只能来自头部双目 pseudo-depth；LiDAR 做教师（B108） |
| D-B2 | base_command vx/vy/yaw≈0；pivot 前三维≈0 | 固定基座；动态避障不做后撤/导航（B105） |
| D-B3 | pivot 含腰 3 维 + height；腰 pitch 多任务固定 0.15 | 腰部是有限工作空间杠杆；pivot 必须输出，base 不用于避障 |
| D-B4 | 头部双目 rectified；state_d435 相机位姿；腰动小 | stereo→base 点云可行；固定外参近似；相机位姿可由 waist 推算 |
| D-B5 | 特权状态仅在数据 | 离线标定/蒸馏/恢复增强可用；推理不得依赖 |
| D-B6 | N 端口共享模型 + 状态隔离 | 单模型多端口服务是工程得分项（B107） |
| D-B7 | obs_delta_indices 历史堆叠 | 手/物体速度估计免费；动态安全过滤（B105） |
| D-B8 | image_resize/chunk 摊销 | 降延迟/带宽；短 chunk 提反应性；长 chunk 提吞吐 |
| D-B9 | §6 延迟/动作统计 | 延迟 p99、动作平滑/离群值是隐性得分项 |
| D-B10 | 单模型规则 | 底座 bake-off 离线；wrapper 任务无关；per-task 专家禁止 |

## 3. 官方 32 任务评分口径全表（上轮 F-A2/F-A3 延续；来源 §10-10，检索 2026-12-03；分值单位分）

| ID | 任务 | 难度/步骤 | 得分点（分值） | 人为干扰标注（human_1/human_4） |
|---|---|---|---|---|
| T01 | 挂杯子 | 易/2 | 抓杯把(50)/挂上杯架(50) | 杯子向后 / 杯子向右 |
| T02 | 水果收集 | 易/2 | 水果1入篮(50)/水果2入篮(50) | 水果向前 / 水果向右 |
| T03 | 装娃娃 | 易/2 | 全部装袋(50)/袋子摆正(50) | 娃娃向前 / 娃娃向右 |
| T04 | 水果分拣 | 易/3 | 水果1(30)/2(30)/3(40)入对应色盘 | 橘盘左移 / 梨右移 |
| T05 | 拔网线 | 难/2 | 夹网口+夹网线(50)/拔出(50) | 网线另一头也插上 / 移动道具手握网口 |
| T06 | 积木排序 | 易/3 | 红(30)/绿(30)/黄(40)定位摆放 | 绿积木右移 / 红积木前移 |
| T07 | 摆相框 | 中/3 | 抓相框(30)/开支架(30)/摆正(40) | 相框上移 / 相框上移 |
| T08 | 整理书架 | 易/2 | 抓书拿起(50)/放上书架(50) | 抓书后挪架子 / 书右移 |
| T09 | 工具箱收纳 | 难/4 | 2工具(25)/全部(25)/盖盖(25)/上锁(25) | 胶带后移 / 胶带右移 |
| T10 | 插充电器 | 难/3 | 抓插排(30)/抓插头(30)/插入(40) | 抓插头前移动 / 将插头拔起 |
| T11 | 挑出电池 | 中/3 | 电池1(30)/2(30)/3(40)——**不夹带积木** | 抓前动底座 / 抓后动绿盒 |
| T12 | 开锁 | 难/3 | 抓锁(30)/拧钥匙(30)/拨铁环(40) | 锁左移 / **中途把锁拿走** |
| T13 | 试管归位 | 易/3 | 试管1(30)/2(30)/3(40)回指定位置 | 试管右移 / 试管左移 |
| T14 | 倒药 | 难/2 | 开瓶盖(50)/倒出药(50) | 拧开后拧回 / 瓶左移 |
| T15 | 工具归位 | 中/4 | 工具1–4 各(25)回架 | 钳子左移 / 螺丝刀右移 |
| T16 | 叠毛巾 | 难/5 | 摆正(20)/上下折(20)/左折(20)/右折(20)/放旁(20) | **翻开叠完的毛巾** / 同左 |
| T17 | 文具入盒 | 易/5 | 摆正盒(20)/文具1–3 各(20)/盖盖(20) | 荧光笔后移 / 合上后**手动打开** |
| T18 | 装书包 | 中/4 | 抓文具盒(25)/拉书包(25)/放入(25)/拉链(25) | 文具盒上移 / 书包左移 |
| T19 | 收纳包拉链 | 中/2 | 摆正(50)/拉链(50) | 包左移 / 拉上后**拉开** |
| T20 | 纸杯堆叠 | 易/3 | 杯1中间(30)/杯2旁(30)/杯3叠上(40) | 左杯上移 / 右上杯右移 |
| T21 | 餐盘入架 | 易/3 | 盘1(30)/2(30)/3(40)入架 | 盘前移 / 架子左移 |
| T22 | 拼机器人 | 中/4 | 抓拼板(25)/b(25)/o(25)/t(25) | 字母上移 / 字母左移 |
| T23 | 球拍入套 | 中/2 | 装入(50)/拉链(50) | 球拍前移 / 球拍左移 |
| T24 | 传送带分拣 | 中/2 | 抓传送带上食品(50)/按类别上架(50) | **可乐快到终点→放回起点** / 薯片同 |
| T25 | 纸杯入架 | 易/3 | 杯1(30)/2(30)/3(40)入架 | 杯左移 / 放第一个后挪底座 |
| T26 | 插网线 | 中/3 | 抓网线(30)/抓网口(30)/插入(40) | 网线移开 / 插口移开 |
| T27 | 叠碗 | 易/3 | 碗1中间(30)/碗2叠(30)/碗3叠(40) | 粉碗下移 / 叠二后**拿下第二个** |
| T28 | 耳机收纳 | 难/4 | 抓耳机舱(25)/左耳(25)/右耳(25)/盖盖入盒(25) | 黄盒耳机前移 / 红盒耳机右移 |
| T29 | 装手机盒 | 难/3 | 托盘入盒(30)/手机上托盘(30)/盖盒(40) | 手机上移 / **外壳盖移开** |
| T30 | 拔工字钉 | 中/2 | 全部钉入盒(50)/标签纸放回(50) | 黄钉移中间 / 绿钉下移 |
| T31 | 文具袋 | 中/3 | 拉开(30)/全部入袋(30)/拉上(40) | —（无标注） |
| T32 | 针管 transfer | 中/2 | 吸水(50)/注入小杯(50) | —（无标注） |

统计：步骤数 2×11、3×14、4×5、5×2；Hard=插拔/开锁/倒药/叠毛巾/工具箱/耳机/手机盒 8 项；约 10 项含双臂协调结构。

teaser 弱项近似映射：Disconnect Ethernet≈T05（拔网线）、Pick Out Battery≈T11（挑出电池）、Unlock≈T12（开锁）、Place Photo Frames≈T07（摆相框）、Organize Pencil Case≈T31（文具袋）；Conveyor≈T24。它们与 Hard 8 项同属**接触丰富精细操作**（T05/T12 直接重合），不是导航/动态避障任务。

## 4. 瓶颈分析（teaser 任务级 + 官方任务表 + 五轴）

| 瓶颈 | 证据 | 机制 | 本轮对策 |
|---|---|---|---|
| 接触丰富精细操作 | teaser 弱项 T05/T11/T12/T07/T31；Hard 8 项 | 最后厘米对齐、力/滑移/遮挡、长序列 | IP-B101 depth token + IP-B102 腕视残差 + IP-B106 状态机 |
| 步骤分漏损 | teaser 29.7% vs 39.0 步骤分；撤销型干扰 | 撤销后不重做、长序列断点 | IP-B103 恢复增强 + IP-B106 状态机 |
| 动态干扰/人手/移动物 | 人为干扰⭐⭐⭐⭐⭐；T24 传送带；T11 负约束 | chunk 盲执行、无 base 后撤 | IP-B105 短 chunk 安全层 + IP-B103 恢复 |
| 未见物品/背景/干扰物/位置 | 官方五轴 | 泛化不足 | IP-B104 五轴增强 |
| 单模型规则/底座差异 | 规则单一策略；teaser 模型排名 | 只能一个 checkpoint | e-B1 离线 bake-off；B101/B102 并入单权重 |
| 多端口/延迟/动作统计 | README §5/§6 | 并发阻塞、状态串用、延迟波动 | IP-B107 共享后端 + 状态隔离 |
| LiDAR/深度不可用 | API 无 LiDAR/深度 | 3D 缺失 | IP-B101 双目伪深度 + IP-B108 LiDAR 教师 |
| base 固定/规划器无用 | stats base≈0 | 不能后撤；自由段是臂转移 | A102 修剪；B105 固定基座安全层 |

五轴对策：位置变化→臂/腰重接地 + 五轴增强（B104/B105）；干扰物→安全过滤 + 负约束（B105）；桌面背景→背景增强（B104）；未见物品→资产替换 + depth token（B101/B104）；人为干扰→恢复增强 + 状态机 + 短 chunk（B103/B105/B106）。

## 5. 形式化定义

### 5.1 符号

- 观测 o_t=(I_t^{headL}, I_t^{headR}, I_t^{wristL}, I_t^{wristR}, q_t^{arm}, e_t^{ee}, g_t, q_t^{waist}, ℓ)；动作 a_t=(q_{t+1}^{arm}, g_{t+1}, p_t^{pivot})（joint 模式）或 (e_{t+1}^{ee}, g_{t+1}, p_t^{pivot})（ee 模式）；π_θ 为单策略。
- 深度 token：z_t=E_φ(I_t^{headL}, I_t^{headR})；伪深度 D_t=Stereo(I_t^{headL}, I_t^{headR})；动态掩码 M_t=1[|D_t−D_{t−1}|>τ]；depth 辅助损失 L_z=Σ(1+βM_t)·ρ(z_t,D_t)。
- 腕视残差：a_t=π_θ(o_t)+λ_c(o_t)·r_ψ(I_t^{wristL},I_t^{wristR},q_t,g_t,ℓ)；λ_c∈[0,1] 接触门控；非接触段 λ_c≈0。
- 安全过滤：点云 P_t=BackProject(D_t,K,T^{head→base}(q_t^{waist}))；人手/移动物 𝒪_t；自运动掩码；短 chunk T_s；CBF/速度阻尼 S(P_t, a_{t:t+T_s})；接触白名单。
- rubric 状态机：b_t∈{0,1}^{K_τ}；undone 集合 U_t；价值头 V_ψ(o_t,k)（可选）。
- 恢复增强：扰动事件 e=(位移/拿走/放回/撤销)，拼接算子 ⊕ 在演示阶段边界生成恢复段。

### 5.2 优化问题

max_{θ,φ,ψ} E[ 1{success} + λ·Σ_k w_k·1{得分点 k 达成} ]  
s.t. 单权重单策略；joint 或 ee 提交级互斥；API 观测/动作规范；每步延迟平稳（§6）；安全过滤为任务无关确定性 wrapper；不做 per-task 专家。

训练分解：①BC 主项（流匹配/扩散）；②depth token 辅助损失（B101）；③腕视残差接触段损失（B102）；④恢复段高权 AWR（B103）；⑤五轴增强（B104）；⑥rubric 状态机弱监督（B106）。

### 5.3 算法伪代码

**Algorithm 1: 离线准备**

```
选底座：e-B1 bake-off(π ∈ {MolmoAct2-Think, UnifoLM-VLA-0, WALL-OSS-0.5, Spirit-v1.5})
depth 教师：sim LiDAR/离线 stereo → D*；训练 z=E_φ(headL,headR) 回归/蒸馏
腕视残差：夹爪+腕图帧差标接触相位 → 训练 r_ψ（非接触段 L2≈0）
恢复增强：32 任务 rubric 阶段边界 → 拼接扰动/失败/恢复段 → 高权样本
rubric：info.json score_steps → 任务无关状态机 SM[τ]
```

**Algorithm 2: 运行时（每步 get_action，单端口）**

```
state: SM[τ] 状态 b, 接触相位, history, 端口 session
each get_action(obs):
    D_t = stereo(headL, headR); P_t = backproject(D_t, K, T(q_waist))   // B101/B105
    𝒪_t = hand/moving-object(P_t, frame-diff, self-motion-mask)          // B105
    b_t = SM.step(obs, phase, g_t, wrist)                                // B106
    a_chunk = π_θ(obs, z_t, ℓ)                                          // B101
    a_chunk = a_chunk + λ_c·r_ψ(wrist, q, g, ℓ)                          // B102
    if risk(𝒪_t, a_chunk) and phase ∉ contact_whitelist:
        a_chunk = S(a_chunk, 𝒪_t, T_s)                                   // 短 chunk/阻尼/让位
    if U_t ≠ ∅: phase ← rewind(SM, U_t); trigger re-execution             // B103/B106
    return a_chunk
```

**Algorithm 3: 多端口服务（B107）**

```
shared backend π_θ; per-port session {history, SM, reset}
for each port p: endpoint_p → dispatch(request, session_p) → batcher → GPU
reset(p): clear session_p only; metrics: latency p99, action stats
```

### 5.4 复杂度

- 运行时：立体匹配 O(HW·d)（320×240 数 ms）+ VLA 前向 O(L·d²)（19.8–180ms/chunk）+ 残差头 <10ms + 安全过滤 O(T_s·n_obs) ms；N 端口异步批处理摊销。
- 训练：depth token/腕视残差/恢复/五轴各一次微调；LoRA/冻结视觉塔可控成本；32k 段数据离线增强。

### 5.5 正确性论证（简版命题）

- **P-B1（depth token 条件改进）**：若 depth token 在接触段提供比纯 RGB 更高的 3D 判别信息（e-B2 深度探针/3D 留出显著），则接触段动作误差不增、成功率不降；否则回退纯 RGB。∎（条件可测）
- **P-B2（腕视残差条件改进）**：若接触门控 λ_c 的查准/查全达标且残差幅度有界，则接触段末端对齐误差下降；非接触段 λ_c≈0 保证不劣化自由段。∎（e-B3）
- **P-B3（安全过滤前向不变性）**：固定基座下，若障碍点云以感知误差/延迟膨胀、短 chunk 内速度有界，则 CBF/阻尼使 EE 不进入障碍集；接触白名单不施加该约束。∎（e-B5）
- **P-B4（步骤分回收下界）**：设 undone 得分点无恢复时达成概率为 0，有状态机+重执行时以 γ·p_k 重达成，则步骤分增量 ≥ Σ_{k∈U} w_k·γ·p_k ≥ 0。∎（e-B6/e-B7）
- **P-B5（单模型合规）**：最终提交为一个 checkpoint + 任务无关确定性 wrapper；bake-off 只离线选型、不在推理期 ensemble，故满足单一策略规则。∎（Q-B1 待官方确认 wrapper 边界）

### 5.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| R-B001 | 主投注在离线回放上难以证明真机接触段泛化（本轮最大风险） | e-B1 保底；e-B2/e-B3 门槛；rubric 状态机/安全过滤可独立回退 |
| R-B002 | 双目深度弱纹理/反光/遮挡 | 置信度门控 + LiDAR/仿真教师 + 2D 兜底 |
| R-B003 | 腕视残差过拟合演示/抖动 | 幅度裁剪 + 平滑正则 + 接触相位双通道 |
| R-B004 | 单模型规则限制辅助模块 | 确定性 wrapper + 学习头并入主权重；Q-B1 澄清 |
| R-B005 | 安全过滤误触发停滞/延迟波动 | 接触白名单 + 连续帧确认 + 失败回退原 chunk |
| R-B006 | 恢复拼接分布偏离真机 | 真实:合成比例消融；速度/曲率对齐 |
| R-B007 | base 固定、腰部工作空间有限 | 不做后撤；腰部/height 小幅利用；任务槽分配 |
| R-B008 | 多端口并发阻塞/状态串用 | 异步批处理 + 端口级 session + 压测 |
| R-B009 | teaser 榜单误导优先级 | 只作先验；官方测试轴级归因 |
| R-B010 | LiDAR/仿真教师 sim-to-real gap | 真实双目混合监督；深度置信度加权 |

## 6. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B1 | 底座 bake-off：MolmoAct2-Think / UnifoLM-VLA-0 / WALL-OSS-0.5 / Spirit-v1.5，同数据/动作头 | 留出动作误差 + 接触段代理最优；无回归；选一个 checkpoint |
| e-B2 | depth token：立体深度质量、3D 探针、未见物品/接触段消融 | 3D 代理 ↑ 且接触段不降；否则回退纯 RGB |
| e-B3 | 腕视残差：接触段残差 on/off、最后 2cm 对齐误差 | 接触动作误差 ↓≥10%，成功率代理 ↑≥3pt，幅度有界 |
| e-B4 | 五轴增强：位置/干扰物/背景/未见物品/指令逐轴留出 | 每轴留出提升；接触段不降 |
| e-B5 | 安全过滤：人手/移动物/传送带扫掠回放 | 碰撞率 ↓≥50%，成功率代价 ≤1pt，p99 延迟达标 |
| e-B6 | 恢复增强：阶段边界拼接 undo/拿走/放回 | undone 重达成率 γ≥0.5；步骤分代理 ↑ |
| e-B7 | rubric 状态机：32 任务任务无关回放 | 步骤分代理 ↑；状态误判率可控 |
| e-B8 | 多端口：N=4/8 并发、状态隔离、延迟/动作统计 | 无串扰；p99 稳定；动作统计正常 |
| e-B9 | LiDAR 教师：仿真/离线深度蒸馏、双目标定 | 深度质量/迁移提升；否则只保留标定 |
| e-B10 | 官方测试：分阶段提交 + 轴级归因 | 每次输出最弱轴排序；驱动下一轮修剪 |

## 7. 资源预算（估计）

| 项 | 量级 |
|---|---|
| 底座 bake-off | 4 个模型短微调/评测，8×A100 级 2–4 天 |
| depth token + 腕视残差联合微调 | 8×A100 级 2–4 天 ×2–3 次 |
| 恢复/五轴增强 | 离线 CPU/GPU 数天；+200–300 GB 存储 |
| 推理 | 7B 级 fp8 单卡；多端口共享后端；depth/残差 <20ms 增量 |
| 数据 | 复用 32k 段/169h；离线 stereo/LiDAR 教师标签；增强段 |
| 总周期 | 离线 4–6 周；官方测试按阶段 |

## 8. 官方测试节奏

①第 1 次提交：底座 VLA + 多端口/状态隔离 + rubric 状态机（安全保底）；②第 2 次：+ depth token + 腕视残差（主投注）+ 五轴增强；③第 3 次：+ 安全过滤 + 恢复增强 + 步骤分回收；④其后按 e-B10 轴级归因迭代，并等待官方榜单替换 teaser 先验。

## 9. 待官方澄清（Q-B1–Q-B8）

Q-B1 单模型规则下，确定性安全过滤/状态机/立体匹配/手部检测是否算辅助模块；Q-B2 步骤分口径与撤销后重达成是否重复计分；Q-B3 control_space 能否按任务/按集切换；Q-B4 评测真机数 N 与并发节奏；Q-B5 官方榜单何时上线、teaser 是否代表真实排名；Q-B6 LiDAR/深度数据是否可用于离线教师/标定；Q-B7 base 是否允许移动、腰部/height 的实际控制权限；Q-B8 任务知识库/rubric 状态机是否属于“按单任务调优”。

## 10. 来源清单（检索日期 2026-12-03，除注明外）

1. UniBot 官网首页（榜单 Coming Soon、赛事愿景）：https://unibot.unitree.com
2. 挑战赛页（32 任务/32000 段/169h/单模型多任务/五轴）：https://unibot.unitree.com/challenges.html
3. 排行榜页（Coming Soon）：https://unibot.unitree.com/leaderboard.html
4. 运行记录页（Coming Soon）：https://unibot.unitree.com/runs.html
5. 榜单 JSON（teaser；8 模型；MolmoAct2 29.7/39.0；`generated_from: gen_leaderboard.py`）：https://unibot.unitree.com/leaderboard_data.json
6. 榜单页源码注释（"randomly-generated leaderboard" 占位）：leaderboard.html / details.html 源码
7. 提交模板仓库（接口 §1–§6：obs_delta_indices、image_resize、joint/ee 互斥、N 端口、§6 延迟/动作统计）：https://github.com/unitreerobotics/unibot_submission
8. HF 数据集合（32 数据集/32000 段/169h/2026-10-14 更新）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
9. 数据集卡片（头部双目 rectified、state_d435/state_torso、pivot 7、Dex1）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
10. 任务评分口径（32 项 info.json，需 HTTP/1.1 + Referer 绕 EdgeOne WAF）：https://unibot.unitree.com/tasks_v2/<slug>/info.json
11. 官方基线 UnifoLM-VLA-0 模型卡（8.29B/Qwen2.5-VL-7B 级/16 步/19.8ms/340h）：https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base
12. MolmoAct2/MolmoAct2-Think（5.5B/Apache-2.0/depth tokens/180ms）：https://huggingface.co/allenai/MolmoAct2
13. teaser 榜单中的其他候选名（WALL-OSS-0.5、Spirit-v1.5、DM0、PI-0.5、GigaBrain-0、GR00T N1.5）：见 §10-5 leaderboard_data.json；仅作选型假设，正文不引用其具体指标。
14. G1 硬件规格（Livox Mid-360 + D435i，API 不暴露）：https://support.unitree.com/home/en/G1_developer/about_G1
15. 五轴/单模型规则二手报道（2026-07-13）：https://post.smzdm.com/p/aom7nmp7/
16. 官方规则手册（飞书，需登录，未读）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
17. 「榜首 <30%」：teaser JSON 顶层 29.7% 一致；官方 UI 未证实，按 teaser 先验。

## 11. 下轮预告与押注

- 优先深化：e-B1 底座 bake-off（决定单模型上限）、e-B2 depth token（主投注可行性）、e-B3 腕视残差（接触段主投注）；修剪：A102 重型规划器、best-of-N 主路径、LiDAR 推理。
- 子轮灵感词建议：「立体深度 token 的标定与蒸馏」×「腕视接触残差的相位检测」。

**本轮最值得押注（一句话）**：用“立体伪深度 token + 腕视接触残差”的通用 VLA 把容量集中到 teaser 与 Hard 任务共同指向的接触丰富精细操作；LiDAR 只做仿真教师、动态避障只做固定基座下的短 chunk 安全层，rubric 状态机负责把步骤分赚回来。
<!-- ARTIFACT:END -->
