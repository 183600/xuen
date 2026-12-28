<!-- IDEA:START -->
# 灵感循环 · UniBot 参赛创新研究 · 第 5 轮（灵感词：成本控制 / 低延迟推理 / 用户测试）

> 检索日期：2026-12-28。在 v0.4（WLA 换基座 + 感知级联锚定 + 执行器感知整形）上继续迭代，不推倒重来。本轮从「模型能力」转向「可部署性与可验证性」：对提交模板与官方 WLA server 做代码级核对后，新增 C16 成本-时延联合服务层、C17 延迟可信度/确定性防火墙、C18 官方评测器契约测试；修订 C15（协议下不存在重叠 chunk，改为 chunk 边界连续）、修订 C5（`action_chunk_size` 握手期固定，不能逐 call 变长）。榜单与 F27 一致（8 队全 <30%），本轮不改变主押 C1。

## 0. 本轮检索核实（新增 F35-F41，均 2026-12-28 检索）

F1-F34 继续有效（摘要：32 任务真机评测、10 泛化场景/任务、单模型、自部署 API；WLA 6B 在含挑战数据的 2500h 上预训练；榜单头部 29.7% 且无 UnifoLM 系；步骤分/成功率强耦合；抓取首段 530 分；G1 关节限位已回填）。

| # | 事实 | 来源 |
|---|---|---|
| F35 | **提交协议代码级核实**：`metadata` 五字段 `control_space` / `obs_delta_indices` / `image_resize` / `action_chunk_size` / `token`；`obs_delta_indices` 的键**决定哪些 obs 被发送**，值既选择又堆叠时间帧；`action_chunk_size=T_a` 为握手期固定正整数，`ExampleEnv.step` 强制每个 action key 的 shape==`(T_a,...)`、dtype=`float32`、**禁止多余 key**、`meta.token` 每步校验；N 个机器人须暴露 8765 起 N 个连续端口，允许「每端口一进程」或「共享模型+服务端分发」，共享时必须并发且 per-port `reset`/历史隔离；§6 明确记录每步 `get_action` 延迟与波动、动作统计规律，可能作为 **credibility** 随成绩展示 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)、[example_env.py](https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py) |
| F36 | **官方 WLA server 代码事实**：只用 3 路相机 `cam_left_high`/`cam_left_wrist`/`cam_right_wrist`，**丢弃 `cam_right_high`**；state 期望 `left_ee_6d`/`right_ee_6d` 为 xyz+rot6d，而挑战给 `left_ee_pose_gripper_base` xyz+rpy → 需 rpy→rot6d 转换；`lower_body`=left_leg(6)+right_leg(6)+waist(3)；输出 `action.left_ee_rpy`/`right_ee_rpy` 为**绝对 EE xyz+rpy**，另有 `lower_body/base_command/pivot`，且带 batch 轴 `(1,T,D)` → 需去轴、重命名到挑战 EE 键、只留 `action.pivot`；默认 `image_size=[320,448]`、bf16、chunk30、`ThreadPoolExecutor(4)`、`cv2.setNumThreads(0)`；其图像解码注释假定输入 **BGR** 并做 `BGR2RGB`，但挑战 README 声明 **RGB** → 必须跳过/纠正色换；`_handler` 在 asyncio 事件循环里直接调用阻塞 `get_action`，多端口共用一个事件循环会互相阻塞；`policy_reset` 为 no-op | [action_server_wbc_msgpack_unitree.py](https://github.com/unitreerobotics/unifolm-wla/blob/main/model_server/action_server_wbc_msgpack_unitree.py)、挑战 README §2-§6 |
| F37 | **成本/延迟配置与证据**：冻结 VLM 配置 `mmdit_finetune_frozen_vlm.yaml` 为 20k steps、`per_device_batch_size: 1`、`grad_accum: 8`、24GB 单卡、DiT-L 16 层、4 步扩散、`action_horizon=30`；公开演示日志推理约 **97.12 / 100.09 / 104.04 ms**（RobotJia 引官方视频日志）及 95–135 ms（PyTorchKR 摘录），chunk30 约 1s 一次；均为**二手/视频 HUD，无官方 SLA**。按 WLA 名义 30Hz、chunk 执行语义，N=3、T_a=30 时利用率 ρ=3L：L=0.1→0.3、0.15→0.45、0.3→0.9；若 L_p95>~0.17s，单副本已无 0.5 裕量 | [train_action_expert_en](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md)、[config](https://github.com/unitreerobotics/unifolm-wla/blob/main/unifolm_wla/config/training/mmdit_finetune_frozen_vlm.yaml)、[RobotJia](https://robotjia.com/news/unitree-unifolm-wla-opensource-202609)、[PyTorchKR](https://discuss.pytorch.kr/t/unifolm-wla-1-0-unitree-6b/11929) |
| F38 | **公开竞品 live 证据**：`palontologist/unibot-muscle-memory` 为 CPU-only ~0.8M 参数循环 transformer，joint 控制、chunk8、32 任务 Brain Router + 3 阶段 vision phase engrams + gripper contact supervisor；PROGRESS 记录 2026-12-22 真机 live T06 ColorArrangement 单任务 slot 最好 100/100（2 次）、60/100（4 次）、30/100（1 次）；自审计发现 10 个无效 supervisor、3 个零保持、6 个宽度尺度错配、13 个 blind phase，且早期启发式误报会使显示分与真实不符；属**自述、非总榜成绩** | [muscle-memory](https://github.com/palontologist/unibot-muscle-memory)、[PROGRESS.md](https://raw.githubusercontent.com/palontologist/unibot-muscle-memory/main/PROGRESS.md) |
| F39 | **数据集与 pivot 数值**：`G1_Dex1_ColorArrangement` 共 1533 episodes、30fps；`action.pivot` 均值约 `[7.94e-12, 8.35e-14, 5.006e-5, 0, 0.1500006, 0, 0.7378005]`——非零、近常量，第 4/6 维（0-based）显著；32 仓库约 32k episodes / 169h。pivot 不能默认全零，应按任务统计校准并可裁剪异常 | [info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement/resolve/main/meta/info.json)、[stats.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement/resolve/main/meta/stats.json) |
| F40 | **随机性/可复现性缺口**：`MMDiT_ActionHeader.predict_action` 以 `torch.randn` 初始化动作轨迹，未传入 `generator` 或 seed；每次 call 做 4 步 flow 更新；官方 server 每次 `get_action` 调 `logging.info`、`debug_saver` 默认 `None` 为 no-op、`policy_reset` no-op；torch/CUDA RNG 未固定 → **同观测重放动作不一致**，与 §6「动作统计规律/异常值」直接冲突 | [MMDiT_ActionHeader.py](https://github.com/unitreerobotics/unifolm-wla/blob/main/unifolm_wla/model/modules/action_model/MMDiT_ActionHeader.py)、[action server](https://github.com/unitreerobotics/unifolm-wla/blob/main/model_server/action_server_wbc_msgpack_unitree.py) |
| F41 | **runs 页出现 per-task 条目**：搜索索引快照（2026-12-28）可见 spirit/VLAGO Arrange Test Tubes 30.6/40.7、WALLOSS Pack the Doll 25.8/35.2、DM Clear Plates 24.5/33.0、DreamZero Store Earphones 28.5/38.7、spirit Fold Towel 21.6/28.7、PI Stack Cups 19.9/26.7、spirit Spell robot 14.4/19.1、GigaBrain Organize Pencil Case 12.9/16.9；页脚仍标 Coming Soon，直连仍可能被 EdgeOne 拦截；per-task 方差显著（12.9%–30.6%），不能只按总均分训练 | [runs](https://unibot.unitree.com/runs.html)（搜索索引快照） |

## 1. 灵感词 → 本轮主线（诚实映射）

- **成本控制 → C16 成本-时延联合服务层**：6B WLA bf16 权重约 12GB，在 24GB 级单卡上 N 端口每端口一份副本不可行；提交模板明确建议「单副本共享 + 每端口隔离」（F35），但官方 server 又存在阻塞式事件循环（F36）。本轮把「共享单副本 + 每端口轻量端点 + 队列/可选微批 + per-port 状态隔离 + 最小观测契约」做成 P0 工程创新；同时把观测从 4 路原生/多帧堆叠压到 WLA 真正消费的 3 路 320×448 当前帧，单帧带宽从 3.69MB（4 路原生）降到 1.29MB（−65%），相比示例的 3 路×4 帧堆叠（11.06MB）降约 88%。训练侧采用官方 24GB 冻结 VLM 配置（20k steps × batch1 × grad8 = 160k 样本 pass），用均衡采样/预缩放降低 I/O；训练成本一次付出，服务成本按 GPU 数计。
- **低延迟推理 → C17 延迟可信度/确定性防火墙 + C5/C15 修订**：§6 把延迟均值、P95/P99、抖动和动作统计规律纳入 credibility，而不是只看平均延迟。本轮定义为「服务 SLO + 固定 T_a + 队列/批处理约束 + 定时 seed + 动作合法性守卫」。关键修正：`action_chunk_size` 在握手期固定且 shape 被 `ExampleEnv` 检查（F35），v0.4 的「逐 call 自适应 chunk」和「相邻 chunk 重叠融合」不成立；按 README §3 语义，评测器消费完一个 chunk 才再次调用，策略在 chunk 内开环，C14/C12 只能在下一次调用生效，短 T_a 换取更高反应频率但提高服务负载。C15 改为 chunk 边界连续 + 步长裁剪 + pivot 校准。
- **用户测试 → C18 官方评测器契约/混沌/影子回归**：把官方 `ExampleEnv` + `run_client` + `PolicyService` 当作第一用户跑 CI；同时覆盖 N 端口并发、两个控制空间、缺相机/错 shape/NaN/重复 reset 等混沌输入、以及 live-style 时间线/阶段审计。F38 的教训是「单任务 live slot 高分会因启发式误报与尺度错配失真」——用户测试必须以官方协议校验器、分层任务和可重复身份为准，而不是自报分数。
- **一句话**：本轮没有增加新的模型能力，而是把 v0.4 的模型杠杆变成**可部署、可复现、可通过官方契约**的得分；C1 主押不变，C16/C17 是必要放大器，C18 是验收门。

## 2. 瓶颈更新（v0.5）

- B1 长时程漂移 / B2 抓取+未见物（仍最高权重）/ B3 接触密集 / B4 干扰二分 / B6 得分点盲区 / B7 参照系漂移：不变。注意 chunk 内开环：C12/C4 的干扰预警只能在下一次 `get_action` 生效；需要更高反应频率就把 T_a 取小，但受 C16 容量约束（E13/E17 定标）。
- **B5「推理延迟」细化为「服务时延 + 排队/抖动 + 调用节奏」**：总服务时延 L_service = 图像解码/缩放 + 状态转换 + VLM 前向 + DiT 4 步 + 动作编码 + msgpack/网络；N 端口共享时还要加队列等待。目标不是「30Hz 每步推理」，而是「chunk 调用周期内稳定完成」：T_a=30 时约 1s 一 call，但 §6 仍会看延迟稳定性（目标 P99 ≤ 200ms、队列等待 ≤ 50ms，给网络/评测器留余量；最终以 E13/E16 为准）。若实际评测器每控制步都调用而不是按 chunk，则 6B WLA 在 30Hz 下不可行，必须在 E17 先量调用节奏。
- **B8（新增）服务可信度/可复现性**：未固定 RNG 的 `torch.randn`（F40）会让同观测动作漂移；随机离群动作、pivot 异常、NaN/shape 错误都会被 §6 记录或直接 `ActionError`。权重：高（可能让有效分数被降权或直接 0 分）。
- **B9（新增）成本/容量**：N 端口 × 6B 显存、GPU 并发与带宽；这是「能不能上场」的约束，与 B5 耦合。N 的确切值后续由组委会公布，当前示例 N=3，设计需可扩展。

## 3. 创新点清单（v0.5；【升级】/【新增】/【修订】/【修剪】标记本轮变化）

### C1【升级：接口定稿为 EE 直通】UnifoLM-WLA-1.0-Base 微调
- 内容：继续冻结 VLM、微调 DiT 头+状态投影器（官方 24GB 配置）；`control_space="ee"`：把 WLA 输出 `action.left_ee_rpy/right_ee_rpy`（绝对 EE xyz+rpy，去 batch 轴）重命名为挑战 `action.left_ee_pose_gripper_base/right_...`，`action.pivot` 经校准后返回；不再默认走 IK/joint 路线（WLA 输出语义与挑战 EE 目标位姿直接兼容；joint 作为 E0 失败备选）。
- 适配层：挑战 `left_ee_pose_gripper_base`（xyz+rpy）→ WLA 所需 `left_ee_6d`（xyz+rot6d，前两列约定 `[R00,R10,R20,R01,R11,R21]`）；`lower_body` 15 维直接映射；3 路 320×448 RGB 图像；**跳过官方 BGR2RGB**；`action.pivot` 7 维按 WLA `[vx,vy,vw,yaw,pitch,roll,height]` 返回并与数据集均值校准（F39）。
- 风险：E0 验证 Euler/rot6d 约定、相机颜色、pivot 槽位、zero-shot 行为；E13 验证延迟；微调后仍需 E1。

### C15【修订★】执行器感知动作整形（删除重叠融合，改边界连续）
- (a) B-spline 平滑（官方 §15.2 预计算矩阵，作用于 WLA 相对 EE 轨迹）；
- (b) 关节/EE 步长约束：EE xyz/rpy 单步增量限幅、腰/底盘（pivot）限幅，越界段投影回可行域（F34 限位在 IK 备选路径保留）；
- (c) **改为 chunk 边界连续**：不再做重叠 chunk 融合（评测器消费完整个 T_a 才再调用，无时间重叠）；新 chunk 的首 k=3 步从上一 chunk 最后指令/当前实际状态平滑过渡（smoothstep ramp），防止边界跳变；C14 残差低置信度时只调边界/降幅，不改返回长度；
- (d) 夹爪磁滞二值化（执行侧，防抖）；
- (e) **pivot 校准**：对模型输出的 `action.pivot` 做逐维限幅，异常时回退到该任务 dataset 均值（F39；仅用训练集统计，非测试时硬编码）；E0 验证 pivot 语义。
- 风险：过度平滑/边界 ramp 损伤快速抓取——只对越界段最小干预；E15 消融。

### C16【新增★】成本-时延联合服务层（单副本共享 + 最小观测契约）
- 服务拓扑：N 个轻量 websocket 端点（8765..8765+N−1）→ 一个共享 WLA 推理后端（单份 6B bf16，约 12GB 权重）→ 每端口独立会话 `S_p`（reset、seed、C13/C14/C2/C15 状态），互不共享；官方 server 的同步 `get_action` 放到独立推理线程/队列，避免阻塞 asyncio 事件循环（F36）。
- 调度：默认单 GPU 串行 + per-port FIFO/截止期；仅当 E16 证明 ρ 接近上限且微批不伤 P99 时启用短窗口微批（同形输入，窗口如 10–20ms，上限 2–4）；保留降级：若单卡无法满足 N，则多 GPU 副本，成本线性增加。
- 最小观测：`obs_delta_indices` 只声明 `observation.language`[0]、3 路相机[0]（`cam_left_high`/`left_wrist`/`right_wrist`，不发 `cam_right_high`）、`left_ee_pose_gripper_base`[0]、`right_ee_pose_gripper_base`[0]、`left_gripper`[0]、`right_gripper`[0]、`lower_body`[0]；`image_resize` 对 3 路设 `[320,448]`，让评测器在发送前缩放、server 跳过 resize（官方默认 320×448；若 E0 发现训练用尺寸不同则以模型 metadata/E0 为准）。历史帧由服务端按端口保存，不通过协议重复传输。
- 热路径工程：启动 warmup、静态形状、`torch.inference_mode`、禁用/关闭 `debug_save_dir`、`logging` 降级到采样/环形缓冲、避免每 call 创建线程；可选 `torch.compile`/CUDA Graph 仅在 E13 验证无精度/稳定性回归后启用。
- 成本模型：见 U30；训练侧 160k 样本 pass 一次付出，服务侧单卡共享是 N 端口可行的关键。

### C17【新增★】延迟可信度与确定性防火墙
- 确定性推理：`reset()` 初始化 per-port seed；每次推理前在单 GPU 锁内 `torch.manual_seed(seed + episode + step)`（或等价 per-port RNG 状态），使相同观测/seed 可复现（E17 验证）；记录 seed 与 episode id 便于复跑。避免在共享服务里使用全局无 seed 的 `torch.randn`（F40）。
- 动作守卫：返回前检查有限性、shape、dtype（`float32`）、T_a、键集合；EE/夹爪/pivot 限幅；pivot 异常回退均值；抑制 NaN/Inf；只返回挑战允许的键（EE 模式：`left/right_ee_pose_gripper_base`、`left/right_gripper`、`pivot`、`meta.token`；不得附带 WLA 的 `lower_body/base_command/left_ee_rpy`）。
- 延迟 SLO 与可见性：记录预处理/队列/VLM/DiT/编码/网络分段与 P50/P95/P99、max、抖动；目标 P99 ≤ 200ms、队列 ≤ 50ms（T_a=30 时 1s 窗口内留足余量，待 E13/E16 修正）；非热路径写入环形缓冲，绝不每步同步落盘/打印。
- 可信度对齐：与 §6 一致，避免随机离群动作、抖动尖峰和异常键值；可复现的确定性行为也方便 C18 回放。

### C18【新增★】官方评测器契约/混沌/影子回归（用户测试）
- 把 `ExampleEnv`/`run_client`/`PolicyService` 作为第一用户：
  1. **契约测试**：metadata 五字段、token 握手+每步、EE/joint 两空间（产品为 EE，保留 joint 回退测试）、键集合/形状/T_a/dtype、obs_delta_indices/image_resize 合法性、禁止多余键；每次提交前 CI 必过。
  2. **适配测试**：挑战 xyz+rpy → WLA xyz+rot6d、WLA 绝对 EE xyz+rpy → 挑战键、pivot 7 维语义、RGB 与 BGR 通道（用 ColorArrangement 等颜色任务验证）、`lower_body` 15 维；用数据回放/E0 做真值对照。
  3. **并发/容量测试**：N=1/3/8 端口同时压测、不同 T_a、共享后端与降级多副本；测 P99、队列、显存、端口隔离、重复 reset。
  4. **混沌/红队**：缺相机、错 shape/dtype、NaN/Inf、重复/乱序 reset、慢客户端、消息截断、超时；要求不崩、不串端口、错误可诊断并回退安全动作（动作仍是合法 T_a）。
  5. **live-style 影子回归**：把每次调用写为可回放时间线（输入哈希、seed、延迟分段、动作统计、pivot、模式）；按任务分层，不拿单一 live slot 自报分数；显式审计阶段有效/零保持/尺度错配/盲阶段（吸收 F38 教训）；尽量用官方评测器/公开 runs 的 per-task 方差（F41）做分层集。
- 不新增模型；纯工程/测试资产，但能防止 v0.4 的协议性错误直接 0 分。

### 其他条目状态
- **C5【修订】**：`action_chunk_size` 固定，不能逐 call 变长；改为「E13 选静态 T_a + 固定形状下的安全调度」；主要延迟工程并入 C16/C17。T_a 是「反应频率 vs 服务容量」旋钮：默认 30，若 E13 证明 L 足够小且任务需要快速反应，再评估 T_a=15/20（但增加调用率与队列风险）。
- **C3/C10/C12/C13/C14【维持，适配 chunk 率】**：C14 残差/夹爪接触证据只在每次 `get_action`（chunk 边界）可得，不能声称 30Hz 闭环；C12/C4 预警在下一次调用生效；C10 用 3 路相机做候选/锚定（右侧高位相机仅在 E11 证明召回收益大于带宽成本时加回）；C10 修正目标直接是 EE 绝对动作（以当前 EE 锚点的相对修正换算）。
- **C4 观察项**：内建动态区域利用仍保留；**C6 视频生成增广修剪**；**C8 双系统规划修剪**；C7/C2/C11 不变。

## 4. 优先级与押注顺序（v0.5）

| 排序 | 条目 | 变化与理由 |
|---|---|---|
| P0 | **C1（WLA 基座/EE 直通）** + C16（共享服务/最小观测）+ C18（契约门） + C9/E13/E0 | 先保证能过官方协议、能服务 N 端口、延迟/显存可承受；C1 仍是期望分最大杠杆 |
| P1 | C17（确定性/SLO）+ C10 + C14 + C15 + C2 + C11 | C17 保护 credibility；C10/C14/C15 提升抓取/接触质量 |
| P2 | C7 + C12 + C13 | 仍需，但在 chunk 边界触发，受 T_a 约束 |
| P3 | C4（观察）、C6/C8（修剪）、C5（并入 C16/C17） | 维持/降级 |

## 5. 已知风险（清单级，v0.5 增量）

- **共享后端并发/队列**：单副本顺序推理在 ρ 高时 P99 抖动、跨端口阻塞、微批改变单请求延迟；必须用 per-port 状态隔离 + 截止期调度 + 压测；不满足就多 GPU 副本（成本上升）。
- **RNG/确定性**：固定 seed 可能改变模型成功率；需 E17 比较多个 seed 的均值/方差，选择验收集上稳健的确定性配置，不能只看单次 run；GPU 非确定性算子也要检查。
- **RGB/BGR、Euler/rot6d、pivot 槽位**：三处约定错误分别会毁掉颜色任务、姿态方向和下半身动作；E0 必须用已知数据逐项对照，不能假设。
- **chunk 调用语义**：按 README 字面为「消费完整 chunk 再调用」，但真实评测器可能提前/每步调用；若每步调用，6B WLA 30Hz 不可行（需降级小模型/蒸馏），E17 先测调用节奏。
- **pivot 校准合法性**：只使用公开训练集统计；不要针对测试集/私有帧硬编码；若某任务 pivot 均值失效，回退到模型输出+限幅而非固定常数。
- **训练成本/时间未知**：160k 样本 pass 是配置推算，不是实测；E16 测 steps/s 与显存峰值；数据加载可能成为瓶颈。
- **F41 不完整**：runs 页仅见部分条目且直连受限；不能把 8 条样本当成全任务校准。
- 前轮风险延续：WLA zero-shot 未知、延迟无官方 SLA、WLA 推理在评测 GPU 上可能 >300ms、N 确切值未知。

## 6. 本轮最大风险（一句话）

**如果共享 WLA 服务的 P99/队列抖动不可控、未固定 RNG 与 pivot 异常触发 §6 credibility 降级，或 EE/相机/pivot/chunk 适配在 `ExampleEnv`/E0 暴露协议错误，那么 v0.4 的 6B 基座优势会在上场前或 credibility 上被抵消——E18（契约）/E17（确定性）/E13-E16（延迟容量）/E0（适配）必须先于大规模微调过门。**

## 7. 下轮迭代入口

1. **E0**：接口/适配冒烟（RGB/BGR、rpy↔rot6d、pivot、lower_body、EE 键）；用 `ExampleEnv`+真实挑战回放跑通，不通过不进入微调。
2. **E13/E16**：目标 GPU 上测分段延迟、N=1/3/8 端口共享、T_a=30/20/15/10、微批 vs 串行、显存/带宽；填 U30 容量表，确定单卡可行 N 与是否降级多卡。
3. **E17**：调用节奏（chunk vs 每步）、固定 seed 可复现性、seed 间方差、动作异常率/pivot；确定 C17 最终 SLO 与 seed 策略。
4. **E18**：把契约/混沌测试接入 CI；每次提交前跑 `run_client` 两端、N 端口并发和 per-port reset 隔离。
5. **E15（修订）**：消融 B-spline/步长裁剪/边界 ramp/pivot 校准；E11/E12 沿用；live 影子回归用 F41 的 per-task 分布分层。
6. runs 页/完整 per-task 数据公开后，校准 B2 与 C10 的可见物/未见物权重；E1 启动 C1 微调。

【一句话押注】当前最值得押注的创新点：**C1 换基座到 UnifoLM-WLA-1.0-Base 仍是期望分最大杠杆**——官方 2500h（含 32 任务挑战数据）预训练、24GB 微调链与 EE 直通映射现成；而本轮新增的 **C16（单副本共享服务+最小观测契约）与 C17（延迟可信度/确定性防火墙）** 是让这份杠杆在 N 端口真实评测中稳定兑现的必要放大器，**C18（官方评测器契约/混沌测试）** 是上线验收门。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 产物 v0.5：MemDyn-WLA⁵ —— 成本-时延联合服务层 + 可信度防火墙 + 评测器契约测试

> 检索日期 2026-12-28。在 v0.4（WLA 换基座 + 感知级联锚定 + 执行器感知整形）上迭代：**新增 C16 单副本共享服务/最小观测契约、C17 延迟可信度与确定性防火墙、C18 官方评测器契约/混沌/影子回归；修订 C15 为 chunk 边界连续（删除不存在的重叠融合）；修订 C5（T_a 握手期固定）；C1 接口定稿为 EE 直通；C4/C6/C8 维持观察/修剪**。灵感词对应：成本控制→C16；低延迟推理→C17+C15/C5 修订；用户测试→C18。

## 1. 事实基座增量（F35-F41，详见想法区 §0）

- **协议（F35）**：`metadata` 五字段；`obs_delta_indices` 既选键又做时间堆叠；`action_chunk_size=T_a` 握手期固定，`ExampleEnv` 强制 shape=`(T_a,·)`/dtype `float32`/无多余键/每步 `meta.token`；N 个机器人需 8765 起连续 N 端口，官方建议重模型共享模型但要求并发与 per-port 状态隔离；§6 记录延迟/抖动/动作统计规律并可能作为 credibility 展示。
- **官方 WLA server（F36）**：3 相机（`cam_left_high`/`cam_left_wrist`/`cam_right_wrist`，丢 `cam_right_high`）；state 需 `left/right_ee_6d`（xyz+rot6d），挑战给 `left_ee_pose_gripper_base`（xyz+rpy）→ rpy→rot6d；`lower_body`=腿 6+6+腰 3；输出绝对 EE `left/right_ee_rpy` + `pivot` 等 (1,T,D)，只保留挑战 EE 键+pivot；默认 320×448/bf16/chunk30；解码假定 BGR 并 BGR2RGB，而挑战声明 RGB → 必须跳过色换；`_handler` 在事件循环里同步调用 `get_action` → 共享时必须移到推理线程/队列；`policy_reset` no-op。
- **成本/延迟（F37）**：冻结 VLM 配置 20k steps、batch1×grad8、24GB 单卡、4 步扩散、horizon30；公开演示 HUD 约 97/100/104ms，约束为二手/无 SLA；按 30Hz、T_a=30、N=3：ρ=3L（L=0.1→0.3；0.15→0.45；0.3→0.9）。
- **竞品 live（F38）**：muscle-memory CPU 0.8M、chunk8，单任务 live 有 100/100 也有 30/100，自审计大量无效/零保持/尺度错配/盲阶段，早期误报；仅作 C18 反例与低成本边缘策略参照。
- **数据（F39）**：ColorArrangement 1533 episodes、30fps；`action.pivot` 均值非零近常量（第 4 维≈0.1500006、第 6 维≈0.7378005）；32 仓库约 32k/169h。
- **随机性（F40）**：`MMDiT_ActionHeader.predict_action` 用未 seed 的 `torch.randn` 初始化，4 步 flow；每步日志、`debug_saver` 默认 no-op、reset no-op。
- **runs（F41）**：搜索索引可见部分 per-task 行（成功率 12.9%–30.6%，步骤分 16.9–40.7），页脚仍 Coming Soon，直连受限；per-task 方差大。

## 2. 头部方案与机会窗口（v0.5 更新）

| 观察 | 证据 | 对策 |
|---|---|---|
| 总榜不变，前 4 差 4 分内 | F27 | 抓取面仍是主战场；C10/C14/C15 继续 P1 |
| per-task 方差大（12.9%–30.6%） | F41 | 训练/验收按任务分层，不能只看总均分；C18 分层回归；B2 权重维持最高 |
| 榜单无 UnifoLM 系 | F27+F28/F31 | WLA 2500h（含挑战数据）先验窗口仍在；C1 主押不变 |
| N 端口 + 6B 模型 + 无算力支持 | F35/F36/F37 | 单副本共享/最小观测是必须项；C16 进入 P0；单卡容量按 U30 估算 |
| §6 看延迟抖动/动作统计规律 | F35/F40 | 延迟 SLO+确定性 seed+动作守卫进 C17；每条随机噪声都必须受控 |
| 公开 demo 推理 ~100ms 且 chunk30~1s | F37（二手） | 估计一 call 有约 1s 窗口，足够单卡共享 N=3（ρ≈0.3）；但必须 E13/E16 实测，若每步调用则需重设计 |
| 公开竞品 CPU 策略能拿单任务 live 高分但审计失败 | F38 | 不以自报单任务分数为验收；C18 用官方评测器+分层任务+可回放时间线 |

**期望分粗算**：沿用 v0.4（头部 ≈29.7%、ckpt1 均分 35.5；C1 +5~8 分叠加 C10/C14/C15 +4~6 分 → 38–43 分区间）。本轮新增 C16/C17/C18 的目标不是直接加成功率，而是**降低协议错误/延迟抖动/随机异常导致的失分与 credibility 降权**，并让 N 端口部署在单卡上可行。

## 3. 系统总体架构（v0.5：共享 WLA 服务 + 最小观测 + 契约测试）

```
【离线侧】
  WLA-1.0-Base + 32×G1_Dex1 数据
    ──► C1 冻结 VLM 微调（24GB，20k×batch1×grad8）+ E17 seed 验证
  32×meta/stats.json ──► per-task pivot 均值/分位表（F39）、检测 prompt、C14 阈值
  F41 per-task 分布 ──► 分层验证集（成功率/步骤分/颜色/未见物/干扰）
  ExampleEnv + PolicyService + run_client ──► C18 契约/混沌/影子回归（CI）
  C9 仿真回归场 + E0/E13/E15/E16/E17 ──► 上线决策门

【在线侧 · N 端口共享】
  评测器(真机×N) ──ws://host:8765+i──► 轻量端点 i（握手 metadata+token 校验）
       │
       ├─► per-port 会话 S_i：reset/seed、prev_cmd、C13/C14/C2/C15 状态（完全隔离）
       │
       └─► SharedWLA 后端（单副本 6B bf16，约12GB 权重）
             [deadline queue] → 单/微批推理（固定 3 路 320×448 RGB，warmup，无 debug I/O）
             → 原始 (1,T,54) 预测（每 call 固定 seed）
             → adapter：去 batch 轴/重命名为挑战 EE 键/pivot 校准/rpy↔rot6d
             → C15 整形：B-spline、步长限幅、边界 smoothstep ramp、夹爪磁滞
             → C17 守卫：有限性/shape/dtype/键集合/pivot 限幅/token
             → 返回 (T_a,·) 动作（仅挑战合法键）
  感知旁路（3 相机、320×448；不需要 cam_right_high；C10 候选/C12 干扰/C4 预警）
  监控环：延迟分段、动作统计、seed、队列、pivot — 环形缓冲，非热路径写入
```

**实现策略**：不重写 WLA 模型推理/归一化/`_encode_action` 语义，复用它作为后端；重写的是**传输与调度层**（官方阻塞式 `_handler` 换成端点→队列→推理线程/多 GPU 路由）、**观测适配**（RGB 不换通道、rpy→rot6d、3 相机）、**挑战动作适配**（EE 键、pivot、去掉多余键）和**守卫/测试**。

## 4. 形式化（新增 U30-U35；U1-U29 沿用/按协议修订）

- **U30 成本-容量模型（C16）**：设 f 为控制频率（WLA 名义 30Hz；E17 核实），T_a 为握手固定 chunk，单端口调用率 λ=f/T_a，N 端口到达率 R=N·f/T_a。设 L_service 为单次服务时延均值（解码+preprocess+VLM+DiT 4 步+encode+pack），则 GPU 利用率 ρ=R·L_service=N·f·L_service/T_a。工程目标取 ρ≤0.5 以留 P99 排队裕量（E13/E16 校准）：N=3、f=30 时 L_service≤T_a/180；T_a=30 要求 L≤0.167s，T_a=15 要求 L≤0.083s，T_a=10 要求 L≤0.056s。显存：6B bf16 权重约 12GB，单副本 + 激活/KV/框架开销可落 24GB 卡；N 副本至少 N×权重，24GB 单卡不可行 → 单副本共享或 N 卡。训练 pass：20k steps × batch1 × grad8 = 160k 样本 pass（一次性；E16 测 steps/s 与显存峰值）。
- **U31 最小观测契约（C16）**：声明键仅：
  `observation.language`[0]；`observation.images.cam_left_high`[0]、`cam_left_wrist`[0]、`cam_right_wrist`[0]；`observation.state.left_ee_pose_gripper_base`[0]、`right_ee_pose_gripper_base`[0]、`left_gripper`[0]、`right_gripper`[0]、`lower_body`[0]；`image_resize` 对 3 路设 `[320,448]`。历史帧由服务端按端口维护，不要求评测器重复堆叠。如果模型实际训练尺寸/E0 发现不同（如 320×448 vs 其他），修改 resize 并在 E0 验证。
  带宽 B=H·W·3·n_cam·n_frames：4 路原生 480×640×3 = 3.69MB/帧；3 路原生 = 2.76MB/帧；3 路 320×448 = 1.29MB/帧（比 4 路原生 −65%）；示例 3 路×4 帧 480×640 = 11.06MB/帧 → 1.29MB（−88.3%）。1 call/s/机器人时 3 路缩放约 10.3Mbps/机器人，N=3 约 31Mbps；4 路×4 帧约 88.5Mbps/机器人，N=3 约 265Mbps。
- **U32 共享调度（C16）**：端点集合 P={0..N−1}，每端维护 S_p=(reset_count, seed, prev_cmd, C13/C14/C2 状态)；推理后端以 `(p, obs, deadline)` 入队，单 GPU 串行（或同 `unnorm_key`/同形微批，窗口 w 与上限 B 由 E16 定）；返回结果按 p 原路投递；`policy_reset(p)` 只清 S_p 并重置 seed/episode。端点必须 async 接包、推理在独立线程/队列执行，禁止在事件循环直接 `model.predict_action`（F36）。若队列等待超过 deadline，返回**上一有效 chunk 的安全保持/减速版本**（仍是合法 T_a 形状）并记 anomaly，优先避免超时/崩溃；所有响应都经 C17 守卫与 token 检查。
- **U33 确定性与动作守卫（C17）**：每次 `reset` 设 seed_ep；每 call 在推理锁内设 `torch.manual_seed(hash(seed_ep, port, step))`（或 per-port 独立 Generator 封装），记录 seed；同观测/seed 重放一致（E17 容忍浮点误差异常）。动作守卫 G：键集合严格等于 EE 模式规范，shape=`(T_a,·)`，dtype=`float32`，全有限；EE xyz/rpy 步长与总范围限制，rpy 环绕处理；夹爪二值磁滞；pivot 按任务 dataset 均值 μ_task 与分位/若干标准差裁剪，离群回退 μ_task（F39；仅用训练集统计）；`meta.token` 正确。延迟 SLO：T_a=30 时目标 P99≤200ms、队列等待≤50ms（E13/E16 修正）；分段与百分位只进环形缓冲/采样日志。
- **U34 C15 修订（无重叠融合）**：评测器按 §3 顺序消费完整 T_a 后再调用（E17 核验实际节奏），因此 chunk 之间无时间重叠，v0.4 的 `Â=Σw_iA_i/Σw_i` 重叠融合作废。新 chunk 到达后：B-spline 平滑（官方矩阵）；对越界步长投影；令上一 chunk 末指令为 a_prev、当前实际 EE 为 x_cur（新 chunk 已由 WLA 锚定 x_cur），对新 chunk 前 k=3 步施加边界补偿 `A'_t = A_t ⊕ β_t·offset`（offset 为 a_prev 相对 A_0 的位姿差，β_t 从 1 smoothstep 到 0），确保边界速度连续而不改变 T_a；夹爪磁滞；pivot 校准（U33）。chunk 内仍开环，C14 残差/C12 预警只在下一 call 生效。
- **U35 契约/混沌验收（C18）**：对每个提交定义可判定谓词：metadata 合法；token 握手+每步；EE（及回退 joint）键/shape/dtype/T_a；无多余键；0 `ActionError`；N 端口并发时无串端口状态/无 reset 污染；缺相机/NaN/错 shape/乱序或重复 reset/慢客户端下不崩且返回合法动作；同 seed 重放可复现；延迟 P99/队列达标；动作异常率、pivot 偏离在阈值内。live 影子审计项：阶段有效性、零保持、尺度错配、盲阶段（F38 教训）。

## 5. 伪代码（v0.5 变化部分）

```python
# ---------- 挑战观测/动作契约（EE 直通） ----------
OBS_DELTA = {
    "observation.language": [0],
    "observation.images.cam_left_high": [0],
    "observation.images.cam_left_wrist": [0],
    "observation.images.cam_right_wrist": [0],
    "observation.state.left_ee_pose_gripper_base": [0],
    "observation.state.right_ee_pose_gripper_base": [0],
    "observation.state.left_gripper": [0],
    "observation.state.right_gripper": [0],
    "observation.state.lower_body": [0],
}
IMAGE_RESIZE = {k: [320, 448] for k in OBS_DELTA if k.startswith("observation.images.")}
CHUNK = 30


def rpy_to_rot6d(pose6):
    R = Rotation.from_euler("xyz", pose6[3:6]).as_matrix()
    return np.concatenate([pose6[:3], R[:, :2].T.reshape(-1)])


class MemDynWLAPolicy:
    metadata = {
        "control_space": "ee",
        "obs_delta_indices": OBS_DELTA,
        "image_resize": IMAGE_RESIZE,
        "action_chunk_size": CHUNK,
        "token": TOKEN,
    }

    def reset(self):
        self.episode += 1
        self.step = 0
        self.prev_cmd = None
        self.seed_ep = derive_seed(PORT, self.episode)
        self.scene_card = None          # C13
        self.ckpt_state = init_ckpt()   # C2/C11
        self.residual_state = init_r()  # C14
        return {"ok": True}

    def get_action(self, obs):
        self.step += 1
        prep = to_wla_obs(obs, self.scene_card)           # 3 相机 RGB、rpy->rot6d、last frame
        prep["lang"] = stitch_instruction(self.ckpt_state, self.scene_card)  # U6/U25
        self.r = update_residual(obs, self.prev_cmd)      # C14（chunk 边界）

        with inference_lock:                              # 共享单 GPU 串行点
            torch.manual_seed(mix(self.seed_ep, PORT, self.step))
            raw = self.wla.predict_action(examples=[prep])  # 1×T×54, 4 步 flow

        A = adapt_ee_action(raw)                          # 去 batch、重命名到挑战 EE 键、pivot
        A = c15_shape(A, self.prev_cmd, self.r)           # B-spline+限幅+smoothstep 边界+夹爪滞回
        if in_pregrasp_window(self.ckpt_state):
            A = grasp_anchor(A, self.candidates)          # C10/U19（EE 绝对动作）
        A = self.guard(A)                                 # C17: finite/shape/dtype/键/pivot/token
        self.prev_cmd = A["action.left_ee_pose_gripper_base"][-1]  # 及右臂
        self.step_ckpt(self._obs_stats(obs, A), self.r)   # C2/C11（下次调用生效）
        return A


class SharedWLABackend:
    """N 个端点共享一份 WLA；每端口独立 session，推理在 worker 线程执行。"""

    def __init__(self, policy_factory, n_ports):
        self.sessions = {p: policy_factory(port=p) for p in range(n_ports)}
        self.queue = DeadlineQueue()                      # (deadline, port, obs)
        self.executor = ThreadPoolExecutor(max_workers=1) # 或按 GPU 数；微批由 E16 决定

    async def handle(self, ws, port):
        p = port - 8765
        await ws.send(pack(self.sessions[p].metadata))    # 握手 metadata
        while True:
            req = unpack(await ws.recv())
            if req["type"] == "policy_reset":
                out = self.sessions[p].reset()
            elif req["type"] == "get_action":
                if self.queue.waiting_deadline_exceeded(p):
                    out = self.sessions[p].safe_fallback() # C17/U32，仍合法 T_a
                else:
                    out = await loop.run_in_executor(
                        self.executor, self.sessions[p].get_action, req["obs"])
            await ws.send(pack(out))
```

**适配器要点（C1/C15/C16 交叉）**：
- 输入：`to_wla_obs` 把挑战 `left/right_ee_pose_gripper_base` 的 `xyz+rpy` 转为 `xyz+rot6d`；`lower_body` 15 维直接进入 WLA state 的腿+腰槽；**图像保持 RGB，删除官方 server 的 `BGR2RGB`**（E0 用 ColorArrangement 验证）。
- 输出：只保留挑战 EE 模式键：`action.left_ee_pose_gripper_base`、`action.right_ee_pose_gripper_base`（各 `[T,6]`，绝对 xyz+rpy）、`action.left_gripper`/`right_gripper`（`[T,1]`）、`action.pivot`（`[T,7]`）、`meta.token`；WLA 的 `left_ee_rpy/right_ee_rpy` 去 batch 轴后重命名；`lower_body/base_command` 丢弃（`pivot` 已承载下半身/底盘目标）。
- pivot：WLA 输出顺序 `[vx,vy,vw,yaw,pitch,roll,height]`；按任务 `pivot_mean` 与分位裁剪；E0 对照挑战数据确认槽位（F39 均值第 4/6 维显著）。
- 预设降级：若 E0 发现 EE 语义不兼容，切回 `control_space="joint"` + 官方 `action.lower_body`/IK 路径（C3）；metadata 固定该选择，不能运行中改。

## 6. 实验设计（E0/E13/E15 修订，新增 E16/E17/E18；E1-E12/E14 沿用）

| 编号 | 实验 | 设置 | 指标 | 决策门 |
|---|---|---|---|---|
| E0 | WLA 接口/zero-shot 冒烟 | `ExampleEnv` + 挑战数据回放 + C9；测 RGB/BGR、rpy↔rot6d、pivot、lower_body、键集合；zero-shot EE 轨迹 | `ActionError` 数、颜色通道校验（ColorArrangement）、EE 姿态误差、pivot 误差 | 0 ActionError 且颜色/姿态/pivot 语义正确；否则停微调先修适配 |
| E13 | 延迟与调用节奏基准 | 目标 GPU；VLM/DiT/preprocess/encode/网络分段；N=1 与 N=3；测 chunk 调用节奏 | P50/P95/P99、jitter、队列等待、ρ、30Hz/步 vs chunk 调用 | T_a=30,N=3 时 P99≤200ms、queue≤50ms、ρ≤0.5；若每步调用则 6B 不可行→降级/重设计 |
| E16 | 成本/容量压测 | 共享后端 N=1/3/8；T_a=30/20/15/10；串行 vs 微批；训练 steps/s、显存峰值 | GPU 显存、P99、队列、吞吐、单卡可服务 N、训练 GPU-hours | 单卡满足目标 N 与 SLO；否则微批/优化或增加 GPU 副本 |
| E17 | 确定性/可信度 | 同 obs/seed 重复 20 次；5 seeds × 50 episodes；动作异常率、pivot、边界跳变；调用节奏核实 | 重放差异、seed 间成功率方差、离群动作比例、P99 | 同 seed 可复现；无 NaN/非法键；seed 方差可接受；选定 seed 策略 |
| E18 | C18 契约/混沌/影子 | CI 跑 `ExampleEnv`/`run_client`；N 端口并发；缺相机/NaN/错 shape/乱序 reset/慢客户端；时间线审计 | 通过率、跨端口污染数、异常恢复、`run_client` 退出码、live 审计项 | 全部契约通过、0 污染、0 未捕获崩溃；不通过禁止提交 |
| E15 | C15 整形消融（修订） | C9/回放：{B-spline、步长限幅、边界 ramp、pivot 校准} 四因子 | EE 加加速度、越界次数、抓取成功率、边界跳变、pivot 异常 | 任一因子无收益或伤抓取则删；边界 ramp 必须降低跳变且不掉分 |

**排期**（周）：W1 C18 CI/E0/E13/E16/E17（**所有门先于训练**）；W2 适配器+数据预缩放/均衡采样；W3 C9+E12+E15+感知原型；W4-6 C1 冻结 VLM 微调+E1；W7 提交 v0（C1+C16+C17+C15+C14+C3）；W8-10 C10+C2/C11（E11/E8b）；W11+ C12/C13/C4 仍按 chunk 边界调度。

## 7. 创新点清单表（v0.5 跨轮迭代）

| 编号 | 名称 | 一句话 | 增益轴 | 成本 | 主要风险 | 状态 |
|---|---|---|---|---|---|---|
| C1 | **WLA-1.0-Base 微调** | 官方 2500h（含挑战数据）基座；EE 直通 | 全部 | 1×24GB×周级 | zero-shot/延迟/适配 | **升级，主押** |
| C2 | checkpoint 进度估计 | 检测∧残差，分类器兜底 | B1/B6 | 低 | 细粒度判据 | 不变 |
| C3 | 双层可行性投影 | IK 备选路径吃 F34 限位；EE 路径步长限幅 | B3/B5 | 低 | 版本差异 | 不变 |
| C4 | 内建动态区域利用 | 官方 world model 分支→干扰预警先验 | B4 | 低 | 分支不开放 | 观察 |
| C5 | **固定 T_a 调度（原自适应 chunk）** | 协议固定 shape；只做静态 T_a 选择，并入 C16/C17 | B5 | 低 | 调用率/容量 | **修订** |
| C6 | 视频生成增广 | 2500h 数据使边际价值趋零 | — | 高 | — | **修剪冻结** |
| C7 | 干扰回退重试 | 位移/撤销两分支（chunk 边界生效） | B4 | 中 | 误触发 | 不变 |
| C8 | 双系统规划 | 并入 C2/C11 | — | — | — | 修剪维持 |
| C9 | 仿真回归场 | 回放+延迟注入+契约测试底座 | 工程 | 1 人周 | 仿真-真机差 | P0 |
| C10 | 感知级联锚定 | 检测→掩码→深度→候选→EE 锚定修正 | **B2（530分）** | 中 | 腕部召回/带宽 | 主押不变 |
| C11 | 得分点调度 | 期望分-回吐风险决策 | B6/B4 | 低 | 达成误判 | 不变 |
| C12 | 干扰者建模 | 人手检测+位移/撤销分类+保护 | B4 | 中 | 误报/chunk 延迟 | 不变 |
| C13 | 场景卡 | reset 建回合参照系 | B7 | 低 | 卡错误污染 | 不变 |
| C14 | 残差信号层 | 指令-实测残差=免费接触/成功传感（chunk 率） | B2/B3/B4 | 近零 | 阈值标定 | 不变 |
| C15 | **动作整形+边界连续** | B-spline+限幅+边界 ramp+pivot 校准；删重叠融合 | B5/B1 | 近零 | 过度平滑 | **修订★** |
| C16 | **成本-时延共享服务** | 单副本 WLA + N 轻量端点 + per-port 隔离 + 最小观测 | 成本/B5/B9 | 1 人周 | 队列/状态泄漏/微批抖动 | **新增★ P0** |
| C17 | **延迟可信度/确定性防火墙** | seed 固定+动作守卫+P99 监控+pivot 校准 | B8/B5 | 低 | seed 方差/GPU 非确定 | **新增★ P1** |
| C18 | **评测器契约/混沌/影子回归** | 官方 ExampleEnv/run_client CI + N 端口并发 + live 审计 | B8/验收 | 低-中 | 覆盖不足 | **新增★ P0 门** |

## 8. 下轮迭代入口

1. **E0/E17**：先跑接口适配与调用节奏/确定性；确认 RGB、rpy↔rot6d、pivot、chunk 调用假设；不通过不进微调。
2. **E13/E16**：在目标 GPU 上填 U30 容量表；确定单卡共享支持的 N、是否微批、是否需要多卡；若每步调用则评估小模型/蒸馏备选（暂列 C19 候选，不提前占位）。
3. **E18**：契约/混沌/影子测试接入 CI 与提交前脚本；N 端口并发和 reset 隔离作为硬门。
4. **E15（修订）**：验证边界 ramp/pivot 校准的实际增益；与 C10/C14 联合测量。
5. 等 runs/完整 per-task 数据公开，按 F41 的 per-task 方差重排训练采样与验收分层；E1 启动 C1 微调。

【一句话押注】当前最值得押注的创新点：**C1 换基座到 UnifoLM-WLA-1.0-Base（EE 直通）仍是期望分最大杠杆**；本轮新增的 **C16 单副本共享服务+最小观测契约** 与 **C17 延迟可信度/确定性防火墙** 是把该杠杆在 N 端口、§6 credibility 规则下稳定兑现的必要放大器，**C18 官方评测器契约测试** 是上线验收门。
<!-- ARTIFACT:END -->
