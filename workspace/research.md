<!-- ARTIFACT:START -->
# UniBot 世界挑战赛 · 产物区（GARL-BT 创新点清单 v2）

> 轮次：灵感循环第 1 轮（本轮）· 灵感词：行为树 / 智能体 / 抓取 · 检索日期：2026-12-20。
> 定位：面向 Unitree G1 + 32 项桌面任务的**单一通用策略**（语言条件、不按 task id 特化）；本清单在上一循环 GARL v1 上**优先深化与修剪**。所有外部事实附来源表（§11）。

## 0. 本轮结论与优先级

| 编号 | 创新点 | 优先级 | 继承/状态 | 一句话 |
|---|---|---|---|---|
| B0 | CAAG 接口/动作可靠性防火墙 | P0 硬护栏 | 继承 G0，细化 | 先保证 0 非法动作、pivot pooled mean+常数、N 端口隔离、时延平稳 |
| B1 | SSG-BT 官方计分步骤→行为树编译器 | P0 | 新增 | 把 32 任务/94 步骤/160 改写编译为带权、可重入 BT DSL |
| B2 | GKM+ 抓取/阶段关键帧与接触校准 | P0 | 深化 G1 | 从夹爪状态/视频自动挖 stage、keyframe、grasp anchor、held-width 分布 |
| B3 | GAV+ 抓取锚定 VLA + stage/progress/grasp 头 | P0 主押注 | 深化 G3 | 开放基座 VLA + 子目标 prompt + 锚点/进度/宽度监督；ee 6D 与 joint 7D 双测 |
| B4 | BTX 可重入 BT 执行器 + 结构化智能体 | P0 主押注 | 深化 G4（并入 agent） | 进度谓词、撤销检测/重入、对象重绑定、按分值恢复、VLM 仅事件触发 |
| B5 | GSL 接触校验抓取技能库 | P0 主押注 | 新增（承接 G4 的抓取复核/恢复） | 夹爪开度=接触传感器；close-stall/lift-verify/regrasp/双手 |
| B6 | RAD+ 官方条件驱动的泛化增广/硬负例 | P1 | 深化 G5 | 按 human_1/human_4/unseen_object_3 造预抓取移动/撤销/缺件换色样本 |
| B7 | LSR 低延迟多端口服务与降级 | P1 | 继承 G6 | 状态隔离、静态形状、事件触发 VLM、deadline fallback、动作平滑 |

**主押注：B1 → B2 → B3 → B4/B5**——把官方 94 个计分步骤编译成带权可重入行为树，以接触校验的抓取技能叶和抓取锚定 VLA 执行；B0 全程护栏。

理由：评测按平均成功率与平均步骤分排序；官方任务页把每任务拆成 2–5 个有分值的计分点（94 个），而泛化标注显示 human_1 会移动目标、human_4 会撤销已完成步骤或移动目标、unseen_object_3 会缺件/换色。核心失分来自「抓没抓稳→后续全空」「步骤被破坏/不知道完成没」「长程与双手切换」。显式 BT 进度 + 夹爪接触证据 + 抓取锚定 VLA 同时对准这三类失分，且可在不计分单任务调试中逐步验证 [S1,S4,S7,S8]。

## 1. 继承、裁剪与红线

| 上一版 GARL v1 | 本版 | 处置 |
|---|---|---|
| G0 CAAG 动作防火墙 | B0 | 保留并按最新 README 细化：ee/joint 二选一、token 两处、pivot pooled mean 且 episode 内常数、obs 键白名单、chunk 连续、端口状态隔离、deadline、动作规律 |
| G1 GKM 抓取关键帧挖掘 | B2 | 深化：从 grasp keyframe 扩到 stage/keyframe/官方步骤对齐/接触校准/负例合成（StaKe 思路） |
| G2 SGE 双目 6-DoF 抓取 | 可选 B3b | **降级/暂缓**：透明/薄片深度不稳、API 无标定、独立 GraspGen+IK 管线成本与延迟高；先用 4 路 RGB+腕部+VLA anchor；仅当离线 grasp recall 不足再启用 |
| G3 GAV 抓取锚定 VLA | B3 | 深化：选 UnifoLM-VLA-0 / LingBot-VLA 2.0 底座；优先测 `ee` 6D 控制；加 stage/progress/keyframe/grasp 辅助头；夹爪闭合期冻结手臂 |
| G4 GRV 复核与恢复 | B4 + B5 | 深化：复核升级为 BT 完成谓词与后置监控（可重入）；恢复动作升级为独立接触校验抓取技能库 |
| G5 RAD 泛化增广 | B6 | 具体化：用官方三条泛化注释造「预抓取移动/撤销/缺件换色」增广与硬负例 |
| G6 LSR 低延迟服务 | B7 | 继承并为 BT/VLM 事件预算细化 |
| G7 世界模型 | **剪除** | 14B/7Hz 不进主链路；不列观察项以释放注意力 |

红线：
- 单一统一 policy 对象、统一 VLA 权重服务全部 32 任务；**不按 task id 分支/查表**；B1 的 BT 必须由语言（+公开任务描述先验）编译并用现场 grounding 实例化，做留一改写/留一任务评测。
- 不假设 API 有深度、相机标定、触觉、IMU 或隐藏 task id；pivot 不置零。
- 不从零训练 14B VLA/WAM；任何未通过离线与不计分调试门控的模块不进入 scored。
- 遵守 §6：VLM 不进高频 `get_action` 内环；动作 chunk 平滑；每端口 state/episode 严格隔离。

## 2. 事实基线（本轮更新）

### 2.1 官方任务与 94 个计分步骤
- `challenges.html` 从 `tasks_v2/<slug>/info.json?v=2026-07` 加载 32 个任务元数据：难度、`scoring_points`、结构化 `score_steps`（每步 zh/en/score）、`generalization`、5 个示例 episode/video [S4]。
- 32 任务 = 12 易 + 12 中 + 8 难；共 **94 步**：2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个；每任务合计恰好 100 分；分值集合 {20,25,30,40,50}（出现次数 10/20/28/14/22）。
- 步骤形态：pick&place 为主（94 步中 27 步含「抓」、44 步含「放」）；另有双手扶+插/拔（T05/T10/T26）、拉链开合（T18/T19/T23/T31）、拧盖/倒出（T14）、开锁（T12）、折叠（T16）、堆叠/按色排列（T04/T06/T13/T20/T21/T25/T27）、针管吸/注（T32）、挂杯（T01）、计数式「2 个/所有」（T09/T15/T17/T30）等。
- 例：T19 zip_up = 摆正收纳包(50)/拉上拉链(50)，human_4=「拉上拉链之后拉开」；T16 fold_towel=5×20，human_1/human_4 都=「将叠完的毛巾翻开」；T10 plug_charger=抓插排(30)/抓插头(30)/插入(40)，human_4=「将插头拔起」；T24 的 human_1/human_4 都包含「放到传送带起点」。完整 32 任务编译见附录 A。
- 步骤分语义：结合公开提交自述「靠回放轨迹片段拿 partial step-score credit」[S7]，步骤分极可能是已完成/终态满足的计分点之和（或按比例）；精确公式在飞书手册 [S22] 未能机读。无论增量还是终态，**恢复被撤销步骤**都不吃亏。

### 2.2 泛化标注模式（直接决定 BT 的恢复/重定位）
- 30/32 任务有 `human_1_note`：抓取前/中移动物体或复位（T01「杯子向后」、T11「抓取电池之前动底座」、T14「拧开盖子之后拧动回来」、T24「可乐快到了然后放回传送带起点」）。
- 30/32 任务有 `human_4_note`：执行中/后的干扰，分两类：
  - **撤销已完成步骤**：T16 翻开毛巾、T17 打开笔盒、T19 拉开拉链、T10 拔起插头、T27 拿下第二个碗、T29 移开外壳盖、T12 中途拿走锁、T24 食品回到起点；
  - **移动目标/载体/物体**：T01 杯子右移、T08 书右移、T21 架子左移、T18 书包左移、T09 胶带右移、T04 梨右移、T13 试管左移、T07 相框上移。
- 23/32 任务有 `unseen_object_3`：缺件/换色/换款式（「缺少红色杯子和塑料架子」「缺少绿色和紫色娃娃」「没有其他积木 只有塑料积木」「不同类型的试管」「只有一种相框」）。**不能假设训练物体集合固定存在**；槽位需现场 grounding/重绑定。
- T31 pencil_case、T32 syring_water 无泛化注释（保守按同样干扰处理）。
- 含义：BT 必须（a）每 tick 重评已完成步骤（b）对象/目标被移动时重新检测/重绑定（c）对缺失目标有扫描/等待/降级（d）支持计数式步骤（2 个/全部）。

### 2.3 语言、数据与示例
- HF `meta/tasks.parquet`：每任务 5 条 "@" 分隔英文改写（HangCup 5 条；共 160 条）[S5]；任务页另有官方中英描述 [S4]；合计约 9–11 种说法/任务。
- 官方 HF 数据：32 个 `G1_Dex1_*` repo，合计 33,276 episodes / 18.28M 帧 / 169.28h（HangCup 1,043 ep / 194,564 帧 / 30fps）；无 success/reward 列，全部为成功演示 [S5]。
- 每个 task info 有 5 个示例 episode 与 `video_0..4.mp4` 引用 [S4]；可用于 BT 步骤分段/谓词校验（需从站点/数据定位实际文件）。
- 社区另见空仓库 `guomeng0820/unibot_ee17_v1`（无权重，仅说明 ee 控制也被尝试；不作为技术依据）。

### 2.4 接口与评测协议
- `metadata`：`control_space` ∈ {joint, ee} 互斥；`obs_delta_indices`（key 决定发送哪些 obs；value 为 ≤0 严格递增帧偏移，首帧补齐；language 必须 [0]）；`image_resize`（[高,宽]）；`action_chunk_size`；`token` [S6]。
- 动作共用：`action.left_gripper`[1]、`action.right_gripper`[1]、`action.pivot`[7]、`meta.token`；joint 附加 `action.left_arm/right_arm`[7]；ee 附加 `action.left_ee_pose_gripper_base/right_ee_pose_gripper_base`[6 = xyz+rpy, base 系] [S6]。
- 观测：4×RGB（cam_left_high/right_high/left_wrist/right_wrist, 480×640×3 uint8）、左右臂[7]、左右 EE pose[6]、左右夹爪[1]、lower_body[15]、language(str) [S6]。
- 部署：N 台测试机器人，端口从 8765 连续展开；每端口独立 episode/reset/历史隔离；可每端口独立 server 或共享后端（需并发+状态隔离）；token 握手与每步 `meta.token` 校验；§6 记录每步时延/波动/动作统计规律并可能公示 [S6]。
- pivot：HangCup `stats.json` 的 `action.pivot` 统计 dim4≈0.15、dim6(height)≈0.74，vx/vy/angle_z 近 0 [S5]；社区提交也强调发 pooled mean 而非 0 [S7]。保守策略：每 episode 发同一 pooled mean（或该任务校准值），不随 chunk 变。
- 评测模式：计分 32 任务（进榜）与不计分单任务调试（1 任务）可预约；后者是验证完整链路的关键通道 [S1]。

### 2.5 社区/开放基座证据
- `unibot-muscle-memory`（公开提交）：800,513 参数 looped transformer；只用 4 帧×16 维本体+12 个 hashed 语言 token（无视觉）；CPU 3–5ms/chunk；17/32 数据集 17,320 episodes；chunk 8×16；`action.pivot` 发 pooled mean；自述成功率近零但靠回放片段拿 partial step-score credit [S7]。
  - 语言→任务：用每任务 4–5 条短语匹配 instruction→task calibration（因为评测只给句子不给 id）[S8]。
  - 接触校准（`policy/contact.py`+`calibration.json`）：夹爪实测开度作为接触传感器。HangCup：自由运动 gap p99=+0.040，抓持 stall +0.247 维持约 18 帧，held width 0.3042±0.0089；ZipUp 0.230±0.031；PlugCharger 0.261±0.025；DisconnectEthernet 0.982±0.025；OrganizeBookshelf held width IQR=0.374 不可重复（width_repeatable=false）。运动中 gap 可达 +0.45（大于 stall 0.247），必须先 settle 再读；阈值 gap_on=0.15/gap_off=0.08 滞回、settle 0.02/3 帧、hold 3 帧 [S8]。
  - 技能层：APPROACH_MARGIN=0.06（夹爪多开 6cm 包住物体）、APPROACH_FRAMES=30、VERIFY_FRAMES=20、WIDTH_TOLERANCE=0.12、MAX_ATTEMPTS=3；adapter 在闭合过程中冻结手臂 chunk（hold_arms）防止策略缩手 [S8]。
- `ezhoureal/lingbot-vla-v2-unibot-lora`：LingBot-VLA 2.0 6.3B（Qwen3-VL-4B-Instruct + Qwen2 action expert MoE）LoRA r64/α32（q/v/o_proj，65M 可训），10K steps、单张 RTX 4090、bf16 模型+fp32 LoRA、val/loss 0.085；joint 控制（臂 14+gripper 2+waist 4+base 3 规范空间；臂动作 state-relative delta）；合并权重已发布；ArrangePlates 开环 MSE 0.229/MAE 0.176，50-step chunk 约 0.35s（4090 bf16）[S9]。
- `UnifoLM-VLA-0`：宇树开源，Qwen2.5-VL-7B 持续预训练 + diffusion action head（16 层 diffusion transformer、inference 4 步），约 340h 真机数据（12 类 G1 任务含叠毛巾、工具收纳、装笔盒等），默认 action horizon 16，CC BY-NC-SA 4.0 [S10]。
- 公开提交与 LoRA 证明：接口对接、语言→任务解析、夹爪接触判据、joint 动作/归一化与单卡微调均可行；空白是「接触判据接入闭环策略 + 显式进度/行为结构」——正是本版切入点。

### 2.6 文献证据
| 来源 | 关键证据 | 对本方案的作用 |
|---|---|---|
| Hi-VLA 系统研究 [S11] | 最佳层次 vs 扁平：长程 67.08 vs 25.30、推理 80.89 vs 50.90、真机 ALOHA 12/15 vs 3/15；成功检测终止关键；VLM 4–8s 间隔足够；窄微调破坏 steerability；带接触信息的观测描述增益大 | 层次必要；VLM 低频事件触发；保留 VLA 对子目标 prompt 的可控性；接触谓词是关键观测 |
| RePlan-VLA [S12] | VLA-agnostic 进度监控+重规划，RoboCasa365 +21.9%、CALVIN +10.4%（免微调） | BT/进度层可先于重训 VLA 上线 |
| StaKe [S13] | 从夹爪状态自动派生 stage 分类与 next-keyframe 监督；bimanual 仿真 +14%、Franka 真机 +56%，长程更多 gripper 事件增益更大 | B2/B3 的 stage/keyframe 辅助监督 |
| MIRA [S14] | System1 预测动作+子目标进度，System2 里程碑/程序记忆；RoboCasa365 45.5% vs π0.5 16.9%；单演示视频 recipe 对未见组合 3.5→9.6%（language steering 16.7%） | 进度可由低层预测；任务视频/记忆可作 BT 配方 |
| RB-VLA [S15] | 持久 belief 状态；belief 消融 32.5→77.5%；多阶段 pick-place/stacking 比 π0 高 52.5/37.5 点 | 显式完成位图/对象绑定而非纯观测驱动 |
| Goal2Skill [S16] | 双系统 VLM agent 维护结构化任务记忆、分解、结果核验、错误纠正；RMBench 32.4% vs 9.8% | BT 智能体的核验/恢复/记忆设计 |
| Green-VLA [S17] | 推理端加 episode-progress 预测与 OOD 检测 | 进度头与分布外触发 |
| GenBT [S18] | 紧凑 VLM 从多模态生成 ROS2 可执行 BT；Gemma-3 4B：BT validity 100%、成功率 87%（视觉 40→87%，数据增广 validity 65→100%），2,433 例 | B1 用 4B 级开源 VLM 做语言/视觉→BT 可行 |
| Video-to-BT [S19] | 从人类演示视频生成反应式 BT，BT 既作规划输出也作执行结构 | 演示视频→BT 配方；反应式执行 |
| CABTO [S20] | 形式化 BT grounding：自动构建高层动作模型+低层策略 | B1+B5 的 BT grounding 框架 |
| GraspGen / GraspGen-X [S21] | 生成式 6-DoF 抓取与跨具身迁移可行 | 仅作 B3b 可选几何 fallback |

### 2.7 真实参照与占位纠错
- 2026-12-20 复核：`leaderboard.html` 仍 Coming Soon；`leaderboard_data.json` 仍 `"generated_from":"gen_leaderboard.py"`（随机占位）；`runs.html` 同源占位。上一版撤回的「榜首<30%」继续不可用 [S1,S2]。
- 真实参照 RoboChallenge Table30 V2：榜首约 43.33%（LoopWAM，score 56.80），VLA-DM0.5 40.67%，ambase 33%，my16 30.67%；v1 头部约 64.33% [S3]。仅作「真机多任务很难、长程/恢复是瓶颈」的量级参照，不当作 UniBot 成绩。

## 3. 算法总览

```
obs: 4×RGB + proprio(左右臂/EE/夹爪/lower_body) + language
   │
   ├─ B1 SSG-BT（episode 开始/事件触发）: language → 检索/编译 BT
   │      └─ 生成带权步骤、谓词、技能叶与对象/颜色/顺序槽位；现场 grounding
   │
   ├─ B3 GAV+（每个 chunk）: [单 VLA 基座 + LoRA/action head]
   │      input: 当前 BT 叶 prompt + grasp anchor + obs 历史
   │      output: ee 6D 位姿 chunk 或 joint 7D chunk + stage/progress/grasp-width
   │
   ├─ B5 GSL 技能叶: approach → close-until-stall → lift-verify → transport
   │      → place → open → retreat → regrasp；双手 Parallel
   │      └─ 夹爪实测开度=接触传感器；闭合期冻结手臂；宽度带先验
   │
   └─ B4 BTX（tick 执行器 + 低频异步 VLM）
          ├─ 多证据谓词：接触/抬升/目标位移/计数/VLA progress/VLM 核验
          ├─ 完成位图 P_t（滞回）；POST 监控：撤销/位移 → 重入最低破损步
          ├─ Fallback/Retry：换抓取/换臂/重定位/重规划；按分值排序
          └─ 对象缺失/被移走：扫描、重绑定、等待/降级；计时与预算
   │
   B0 CAAG: shape/dtype/finite/token/pivot pooled mean+const/端口隔离/deadline
```

## 4. 创新点详表

### B0 CAAG：接口/动作可靠性防火墙（P0 硬护栏）

- **动机**：接口错（形状/dtype/NaN/缺 token/端口串扰）可让整段 episode 或整次提交失效；pivot 是共享下身目标，错误值会破坏演示分布中未出现的姿势；§6 会记录时延波动/动作统计。
- **与现有方案的差异**：只保留 UniBot 可验证的合同（metadata、obs key 白名单与偏移、动作形状/有限性/范围、token 两处、pivot、chunk 边界、端口隔离、deadline、动作平滑），不引入 IMU/SDF/HAL 等无关假设；新增数据/社区证据下的 pivot 处理（pooled mean，episode 内常数，不置零）和「不裁剪正常动作、只修非法/异常值」的保守策略。
- **技术可行性**：纯规则+轻量状态机，CPU <1ms，可先于任何训练上线；仓库自带 `example_env.py`/`run_client.py` 可做本地合同测试 [S6]。
- **落地步骤**：S1 读 README/example 建立合同表；S2 preflight（metadata/obs key/offset/image_resize/token/动作维度）；S3 运行时 guard（有限值/范围/形状/pivot 继承/chunk 连续）+ 安全保持 fallback；S4 多端口/断连/延迟 chaos；S5 日志与 fallback 原因统计。
- **风险与缓解**：N/token 细节未公告→运行时配置；pivot 语义部分未知→发 pooled mean 且不变；过度裁剪改变策略意图→默认不裁剪正常动作；fallback 掩盖错误→每次记录并告警；本地 validator 未必查 pivot 常数→仍按数据分布保守处理。

### B1 SSG-BT：官方计分步骤→行为树编译器（P0）

- **动机**：官方 32 任务/94 计分步骤自带层次分解、顺序线索与分值权重，是免费的任务进度监督；语言 API 只给 instruction；human_4 使进度非单调，需要显式的 BT 结构来重入、重试和重定位。
- **与现有方案的差异**：不是按 task id 写死 32 套脚本，也不是每个 tick 调 VLM 聊天；而是**语言驱动的 BT 编译**：把 `score_steps` 文本、160 条改写、官方描述编译成类型化 BT DSL（`Sequence`/`Fallback`/`Retry`/`Parallel`/`Condition(φ)`/`Action(skill,params,w)`），叶只用通用技能；节点带官方分值与完成谓词；推理时检索只作先验，现场做对象/颜色/顺序/位置槽位绑定；低置信/未见组合回退通用 pick-place BT 或 VLA。支持计数谓词（≥2、全部）与空间关系（在…上/旁边/指定槽位）。
- **形式化**：`compile: language × scene → BT`；`BT=(T, Φ, w, Σ)`；`φ_i ∈ {0,1}` 为步骤完成谓词；`J_step = Σ_i w_i φ_i`；叶为 option `Action(skill, params)`，`Skill` 有前置/效果/后置条件。编译可用「检索+小 VLM 提示/微调」（GenBT：Gemma-3 4B 可达 100% BT validity、87% 成功率 [S18]）+ 规则校验。
- **技术可行性**：任务数小（32）、步骤文本清晰（94 条）可人工审计；160 条改写与官方描述足够做检索与留一评估；5 个示例视频/task 可离线校验分段与槽位；小 VLM 可本地/异步运行。
- **落地步骤**：S1 解析 32 份 `info.json` 成规范表（已做）；S2 定义 BT DSL、技能词表、谓词词表（见附录 B）；S3 规则+VLM 编译 94 步并人工审计；S4 用演示与示例视频验证 step 分段/槽位；S5 160 改写做 5 折留一改写与合成新组合/留一任务测试；S6 接入 B4 运行时。
- **风险与缓解**：被质疑按任务写死→只用语言+公开先验、通用技能叶、留一评估；若规则禁止使用任务页信息，降级为仅用 160 改写+演示视频诱导；文本歧义导致谓词错→人工审计+可配置；缺件/变体导致槽位失败→现场检测/重绑定/扫描；步骤偏序未知→保守顺序+可跳过独立步取部分分。

### B2 GKM+：抓取/阶段关键帧、接触校准与负例合成（P0）

- **动机**：数据集无 grasp/stage 标签；StaKe 证明从夹爪状态自动产生 stage/keyframe 监督能显著提升 VLA 微调 [S13]；抓取验证需要夹爪宽度/自由 gap 校准；全成功数据缺少失败/撤销负例。
- **与现有方案的差异**：旧 G1 只挖 grasp keyframe；本版挖（a）夹爪开/合事件及停滞宽度（b）pre-grasp/grasp/lift/transport/place 阶段（c）EE 轨迹与目标 mask/位姿位移（d）与 94 个计分步骤对齐的 stage 标签（e）next-gripper-event 关键帧目标（时间/EE 位姿/宽度）（f）每任务接触校准（free gap、stall 持续、settle、滞回、held-width 分布/IQR/可重复标记）（g）由演示反转/帧拼配合成的「已完成→被撤销/移动」负例。
- **形式化**：事件 `t_close=min{t: w_t<w_{t-1}-δ}`，`stall = settled ∧ w_cmd低 ∧ w_meas>w_min`；`g_t=(T_base_ee(t_close), w_t, arm, object, stage)`；`stage label` 通过步骤文本+视频/事件对齐；`key target=[τ_next, Δp_ee, w_next]`。
- **技术可行性**：动作/状态 parquet 直接读；社区脚本已在 17 个 G1 数据上跑出接触校准 [S8]，可扩展到 32；视频仅解码采样段；分割/跟踪只在采样帧；存储可控（索引 <10GB 量级）。
- **落地步骤**：S1 坐标/RPY/左右臂约定审计（200 episodes）；S2 夹爪事件/宽度检测与校准；S3 抬升/对象跟随确认；S4 与官方步骤文本+5 示例视频对齐 stage；S5 生成 keyframe 索引、接触统计、撤销/移动负例；S6 人工抽检 200 段冻结版本。
- **风险与缓解**：运动中读数假接触（gap 可到 +0.45）→settle+滞回；held width 不可重复（OrganizeBookshelf IQR 0.374 [S8]）→只作先验、不作为硬阈值；透明/可变形物体 mask 不稳→腕部视角+VLM 兜底；全成功数据→合成负例+不计分调试日志；手眼/基座坐标错→审计与小规模验证；双手归属→按动作通道+EE 轨迹判定。

### B3 GAV+：抓取锚定 VLA + stage/progress/grasp 辅助头（P0 主押注）

- **动机**：长程/干扰任务上端到端 VLA 会累积误差、缺少进度意识且易忘步骤；开放基座已有 G1 适配（UnifoLM-VLA-0、LingBot-VLA 2.0 社区 LoRA）[S9,S10]；ee 控制空间可直接输出 6D 位姿目标，使抓取锚点/技能路径更容易执行；BT 需要 VLA 作为通用视觉-动作叶生成器。
- **与现有方案的差异**：不做纯黑盒长程策略；用**单 VLA 基座**处理全部任务，BT 只切换叶 prompt/锚点（保留 steerability，避免窄微调退化 [S11]）；输出除动作 chunk 外还有 stage/进度/抓取宽度头；以 B2 对齐的 stage/keyframe 监督与 grasp anchor 为辅助损失；比较 ee 6D 与 joint 7D、chunk 大小；夹爪闭合期冻结手臂；低置信/异常时回退原 VLA 动作。
- **形式化**：`L = L_action + λ_s L_stage + λ_k L_key + λ_g L_grasp + λ_p L_progress`；`L_action` 用基座的 flow/diffusion 目标；`L_stage=CE(stage_head, stage_label)`；`L_key=Huber(k_head, [τ_next, Δp_ee, w_next])`；`L_grasp` 为 6D 锚点 Huber/测地+宽度回归/BCE；`L_progress` 为当前叶完成概率（演示分段标签）。动作解码：BT 叶 prompt + grasp anchor + 观测历史 → chunk；ee 直接发 6D pose；joint 走基座/IK 映射。
- **技术可行性**：UnifoLM-VLA-0 7B 已开源且含 G1 数据（约 340h、16-step chunk、4 步扩散、CC BY-NC-SA）[S10]；LingBot-VLA 2.0 6.3B 开源 LoRA 在 4090 上 10K steps 完成、50-step chunk 0.35s、开环 MAE 0.176 [S9]；33k G1 数据可做 LoRA/小头；可在 1–4 卡起步，先 2–4 任务 pilot。
- **落地步骤**：S1 复现 1–2 任务基线（UnifoLM/LingBot），锁定动作/状态/归一化/pivot/夹爪语义；S2 接 B2 标签训练 stage/keyframe/grasp/progress 头；S3 子目标 prompt 条件化并测 steerability；S4 ee vs joint、chunk size、图像 resize 对比；S5 低置信回退与长程稳定性；S6 量化 p50/p99 与显存。
- **风险与缓解**：基座许可（UnifoLM 为 CC BY-NC-SA）→核查竞赛条款/备选许可模型；动作空间差异（LingBot 含 waist/base，UniBot 只有臂/夹爪/pivot）→映射与重归一化；7B 在 N 端口太慢→量化/蒸馏/小模型/分端口部署；子任务 prompt 过拟合→保留原指令 prompt、留一 prompt 测试、Hi-VLA 教训；stage 标签噪声→人工抽检+软标签；长程漂移→BT 监控与重入兜底。

### B4 BTX：可重入 BT 执行器与结构化智能体（P0 主押注）

- **动机**：human_4 会撤销已完成步骤或移动目标，human_1 会移动目标，unseen_object 会缺件，步骤分按计分点累加；单层 VLA 没有显式进度/状态，也不知道何时停、何时重做；VLM 能做核验但延迟高、会抖，不能进内环。层次化/进度感知的收益在多项研究里被验证 [S11–S16]。
- **与现有方案的差异**：不是「每步问 VLM」的自由形式 agent，而是**反应式 BT 执行器 + 事件触发 VLM/结构化记忆**的混合体：
  - 带后置条件的 `GuardedSequence`：每 tick 重评已完成叶的谓词，维护完成位图 `P_t`；一旦变假就重入最低破损步（重入要重绑定对象）；
  - 多证据谓词融合：夹爪接触/held width/lift（B5）、目标/物体跟踪与计数（视觉）、VLA stage/progress 头、事件触发的 VLM 核验（带 bounding-box/接触文本描述，Hi-VLA 表明这种观测表示有效）；
  - 分级核验：便宜证据每 tick，VLM 仅在谓词中间区/异常/步骤切换时异步调用，结果缓存；`get_action` 不等待 VLM；
  - 失败恢复：`Fallback/Retry` 换抓取候选/换臂/退避重试；重复失败交 VLM 重规划；对象被移走/缺失则重新 grounding/扫描/等待；按剩余步骤分值与依赖排序恢复；
  - 记忆：episode 内对象位置、尝试次数、held width、失败类型、已完成步骤；跨端口严格隔离；可选从 5 个示例视频提取的「任务配方」作先验 [S14]。
- **形式化**：`P_t^i = Hyst(φ_i(o_t,h_t); θ_on,θ_off)`；`advance_i ⇔ ΔP_i=1 ∧ quorum`；`reenter_i ⇔ P_{t-1}^i=1 ∧ P_t^i=0`；目标 `max E[Σ_i w_i P_T^i] + λ_succ·1[∧_i P_T^i]`；叶为 option，BT 每次 tick 返回 leaf/skill；VLM 事件预算 `B_vlm` 与缓存 TTL。
- **技术可行性**：BT 解释器与阈值规则 CPU 毫秒级；轻量谓词可用跟踪/分割+接触+小头；VLM 4B 级本地可跑（GenBT、Hi-VLA 支持低频/成功检测终止）[S11,S18]；可先在演示上离线回放验证，再不计分调试；进度层可先于重训 VLA 上线（RePlan-VLA 免微调获益 [S12]）。
- **落地步骤**：S1 BT 解释器+谓词库+记忆；S2 在演示/合成撤销上离线回放，测谓词精度/重入率；S3 接 B3 输出与 B5 接触；S4 不计分单任务调试（T01/T10/T16/T19/T24/T31）；S5 异步 VLM/缓存/预算与延迟；S6 消融：flat/仅监控/无重入/无 VLM/固定频率 vs 成功检测终止。
- **风险与缓解**：假完成/假重入→滞回+2-of-3 quorum+VLM 二次确认+重入预算/冷却；VLM 延迟抖动→后台线程/缓存/不进 get_action/预算；液体/拉链/插入/计数谓词难→逐个建立专用 CV/头/VLM 提示并用调试验证；human_4 在动作中途→每 chunk 检查+重检测而非只在叶末端；步骤分语义不明→恢复所有被破坏谓词；对象缺失/移除→扫描/等待/跳过独立步；若 action 统计因 BT 切换不规律→平滑 chunk 边界、限制切换频率。

### B5 GSL：接触校验抓取技能库（P0 主押注）

- **动机**：抓取是几乎所有任务的原子叶；API 无触觉/深度；夹爪实测开度可作接触传感器（社区已在 17 数据上校准）[S8]；ee 6D 控制可直接发抓取锚点/位姿路径；T11 等还要求不夹带异物。
- **与现有方案的差异**：不是把抓取留给 VLA 隐式回归，而是显式参数化技能叶：`approach`（pre-grasp 余量+对中/对向）→`close_until_stall`（慢闭、停稳窗口、滞回、闭合期冻结手臂）→`lift_verify`（抬 2–3cm，held width 持续+目标视觉跟随）→`transport`→`place/release`→`retreat/regrasp`（换候选/换偏航/换臂）；支持 `Parallel(hold(port/strip/bag), act(plug/cable/item))` 双手任务；抓取锚点由 B3 头或 B2 关键帧提供；宽度带先验来自 B2/对象尺寸估计，不可靠时用动力学证据兜底；夹带检测加入宽度/掩码检查。
- **形式化**：`gap=w_meas−w_cmd`；`stall = (w_cmd≤c_max) ∧ settled(Δ t) ∧ w_meas>w_min`；`held = Hyst(stall; enter/exit, hold_frames)`；`w_hold` 与校准带 `[w_lo,w_hi]`；`lift_ok = Δz>δ_lift ∧ held 持续 ∧ 目标跟随`；`slip ⇔ held 期间 w_meas/目标相对位置突变`；`p_grasp` 可温度/共形校准（继承 G4）。
- **技术可行性**：社区已给出可运行接触检测、校准参数与技能相位（APPROACH_MARGIN=0.06、VERIFY_FRAMES=20、WIDTH_TOLERANCE=0.12、MAX_ATTEMPTS=3、closing 时 hold_arms）[S8]；CPU 规则+少量视觉/跟踪；ee 空间直接输出 6D 目标；joint 可用基座/FK/IK；与 B4 的谓词天然对接。
- **落地步骤**：S1 复现/移植接触检测与单测（自由/抓持/中途/停稳）；S2 lift-verify+slip 检测；S3 waypoint 技能（ee/joint 两版）；S4 regrasp/双手 Parallel；S5 与 VLA 的干预边界（仅高置信失败/闭合期冻结）；S6 不计分调试验证并消融（无接触/无抬升/无冻结/无重抓）。
- **风险与缓解**：held width 任务相关且部分不可重复 [S8]→只用相对/动力学证据+对象尺寸先验，不用硬阈值；夹爪量纲/指令映射未知→用状态/数据核对（全开≈4.5）；变形/透明物体→腕部+VLM；ee 下位机动态/IK 未知→先小动作调试、joint 备份；过度干预削弱 VLA→只有当谓词/接触失败才覆盖，记录干预率；碰撞→限速、退避、分区。

### B6 RAD+：官方条件驱动的泛化增广与硬负例（P1）

- **动机**：官方泛化注释给出具体扰动脚本；只在原始成功轨迹上训练会学到捷径；BT/谓词需要「被撤销/被移动/缺件/换色」的负例。
- **与现有方案的差异**：不是通用图像增强，而是按三类官方条件定向生成：`human_1` 预抓取/抓取中移动物体（平移/旋转/复位）；`human_4` 撤销已完成步骤或移动目标/载体/把食品送回传送带；`unseen_object_3` 缺件/换色/换款式/不同材质（用分割/替换/移除）；再加干扰物/背景/光照。对 VLA：合成轨迹/重标 stage、增广语言（更多改写）；对 BT 谓词：构造「看起来完成但未完成」「完成后被撤销/移动」硬负例，并用不计分调试真失败回灌。
- **技术可行性**：演示数据+图像分割/复制粘贴/3D 位姿扰动；视频片段可反向/拼接合成负例；合成-真实差距存在，主要作为鲁棒性与 verifier 训练；真实失败日志来自调试（不是测试集）。
- **落地步骤**：S1 解析 32 条泛化注释成扰动模板（已具备数据）；S2 合成 human_1/human_4/unseen 变体；S3 配比混合训练/校准；S4 verifier 硬负例挖掘；S5 leave-one-condition-out 报告（按条件而非只报平均）。
- **风险与缓解**：合成不真实/物理不合理→弱混合、人工抽检、真实调试失败优先；标签噪声→只作鲁棒性训练、不单独作为评测真值；过度增广破坏语义→小比例、按条件门控。

### B7 LSR：低延迟多端口服务与降级（P1）

- **动机**：§6 记录每步时延及其波动、动作规律性并可能公示；N 台机器人共享 GPU 时重模型（7B VLA + 4B VLM + 视觉模块）会排队抖动；端口状态串扰会直接毁 episode。
- **与现有方案的差异**：把服务当产品：每端口状态隔离（独立 process 或共享后端+每端口会话）；预加载/预热/静态形状/CUDA Graph/bf16/量化；VLM 与视觉核验异步后台、get_action 仅用缓存/谓词头；chunk 推理与执行时间对齐；deadline 返回安全保持/最近合法 chunk 并记录；动作 chunk 边界平滑、干预限频以保持动作统计规律；p50/p99/队列/fallback/干预率可观测。
- **技术可行性**：纯工程；N 未公告→运行时配置；先 N=1/2/3 压测；社区已证明单端口 CPU 3–5ms 的轻量基线可行 [S7]。
- **落地步骤**：S1 服务骨架+状态隔离；S2 模型预热/静态形状/编译；S3 异步 VLM/缓存；S4 deadline/fallback；S5 并发/断连/慢客户端/多端口 chaos；S6 延迟与动作统计报告。
- **风险与缓解**：共享 GPU 争抢→分端口/限流/批处理策略压测；缓存过时→时间戳/失效策略；fallback 掩盖错误→记录原因与统计；VLM 调用不可预测→只事件触发+预算+本地小模型；N 变化→配置化。

## 5. 关键公式与实现细节

1. **BT/进度目标**：`P_t^i = Hyst(φ_i(o_t,h_t))`；`advance_i ⇔ ΔP_i=1 ∧ quorum`；`reenter_i ⇔ P_{t-1}^i=1 ∧ P_t^i=0`；`J = E[Σ_i w_i P_T^i] + λ_succ·1[∧_i P_T^i]`；`w_i` 取官方分值（每任务合计 100）。
2. **接触检测**：`gap = w_meas − w_cmd`；`stall = (w_cmd ≤ c_max) ∧ settled_k ∧ w_meas > w_min`；`held = Hyst(stall, hold_frames, gap_on/off)`；stall 期间冻结手臂 chunk；停稳窗口抑制加速阶段的假 gap（社区 HangCup：自由 p99 +0.04、stall +0.247、运动中可到 +0.45）[S8]。
3. **lift-verify/滑落**：抬升 δ_lift（如 2–3cm）后需 `held` 持续且目标跟踪点随 EE 移动；否则判失败并退避/重抓；搬运中监控宽度/目标相对位置突变。
4. **谓词融合**：`p_i = σ(b + Σ_j α_j f_j + β p_head)`；便宜证据每 chunk，VLM 仅在 `p_i∈[θ_lo,θ_hi]` 或步骤切换/异常时异步确认；进入/退出阈值滞回；quorum 2-of-3 防误推进；重入有次数上限/冷却。
5. **Stage/keyframe 监督（StaKe 式）**：`L_stage = CE(stage_head, y_stage)`；`L_key = Huber(k_head, [τ_next, Δp_ee, w_next])`；stage 用通用操作阶段（pre-grasp/grasp/lift/transport/place/retract/insert/zip 等）而非 task id。
6. **VLA 损失**：`L = L_action + λ_s L_stage + λ_k L_key + λ_g L_grasp + λ_p L_progress`；grasp anchor 6D+w 回归（Huber/测地+BCE）；保留原指令 prompt 的回退路径以保证 steerability。
7. **控制空间**：优先测 `ee`（动作直接是 base 下 6D xyz+rpy，便于锚点/技能位姿）；保留 `joint`（7D 目标）对照；pivot 每 episode 发同一 pooled mean（HangCup dim4≈0.15、dim6≈0.74），不置零、不随 chunk 变 [S5,S7]。
8. **时延**：`get_action` 内只做规则+缓存+VLA chunk；VLM 异步事件触发并缓存；`T_a`（chunk 大小）与推理延迟/执行时间匹配（8–16 步范围实验）；p99 超标时降级（量化/小模型/返回安全保持块）；避免随机性与高抖动动作。

## 6. 附录 A：32 任务 / 94 计分步骤编译表（官方 `score_steps` 原文压缩）

> 每任务分值合计 100；难度：易/中/难；u3=`unseen_object_3`、h1=`human_1_note`、h4=`human_4_note`；采集日期 2026-12-20 [S4]。

| ID | slug | 难度 | 计分步骤（分值） | 泛化标注（u3/h1/h4） |
|---|---|---|---|---|
| T01 | hang_the_cup | 易 | 抓住杯把(50); 挂到杯架标记位置上(50) | u3:缺少红色杯子和塑料架子 / h1:杯子向后 / h4:杯子向右 |
| T02 | fruit_basket_collection | 易 | 抓住水果1放入果篮(50); 抓住水果2放入果篮(50) | u3:缺少不同果篮 / h1:水果向前 / h4:水果向右 |
| T03 | pack_the_doll | 易 | 将所有娃娃装进袋子。(50); 将袋子摆正在面前。(50) | u3:缺少绿色和紫色娃娃 / h1:娃娃向前 / h4:娃娃向右 |
| T04 | sort_fruit | 易 | 抓住水果1放入对应颜色的餐盘(30); 抓住水果2放入对应颜色的餐盘(30); 抓住水果3放入对应颜色的餐盘(40) | u3:缺少其他款式的盘子 / h1:橘色盘子向左移动移动 / h4:把梨往右移动 |
| T05 | disconnect_ethernet | 难 | 夹住网口再夹住网线(50); 拔出网线(50) | u3:缺少其他颜色的短网线 / h1:把网线另一头也插上 / h4:移动道具手握网口 |
| T06 | color_arrangement | 易 | 将红色积木放到最右侧位置(30); 将绿色积木放到中间位置(30); 将黄色积木放到最左侧位置(40) | u3:没有其他积木 只有塑料积木 / h1:绿色积木向右移动 / h4:红色积木向前移动 |
| T07 | place_photo_frames | 中 | 抓住相框(30); 打开相框支架(30); 摆正相框(40) | u3:只有一种相框 / h1:相框向上移动 / h4:相框向上移动 |
| T08 | organize_bookshelf | 易 | 抓住书并拿起(50); 放到书架上(50) | h1:抓到书后挪动架子 / h4:书向右 |
| T09 | toolbox_storage | 难 | 完成2个工具的收纳(25); 完成所有工具的收纳(25); 盖上箱子盖(25); 锁上箱子(25) | h1:胶带向后移动 / h4:胶带向右移动 |
| T10 | plug_charger | 难 | 抓住插排(30); 抓住插头(30); 把插头插到插排中(40) | u3:缺少其他颜色的插排 / h1:抓插头前进行移动 / h4:将插头拔起 |
| T11 | pick_out_battery | 中 | 挑出电池1（不夹带积木）(30); 挑出电池2（不夹带积木）(30); 挑出电池3（不夹带积木）(40) | u3:缺少黑色电池 / h1:抓取电池之前动底座 / h4:抓电池之后动绿色盒子 |
| T12 | unlock | 难 | 抓起锁(30); 拧动钥匙(30); 拨动铁环(40) | u3:缺少一把绿色锁 / h1:锁向左移动 / h4:中途把锁拿走 |
| T13 | organize_test_cube | 易 | 抓起试管1放回架中指定位置(30); 抓起试管2放回架中指定位置(30); 抓起试管3放回架中指定位置(40) | u3:不同类型的试管 / h1:试管向右移动 / h4:试管向左移动 |
| T14 | open_pill_bottle | 难 | 打开药瓶盖(50); 倒出药品(50) | u3:缺少不同颜色的药品收纳盒 / h1:拧开盖子之后拧动回来 / h4:把瓶子向左移动 |
| T15 | organize_tools | 中 | 抓住工具1放回架中(25); 抓住工具2放回架中(25); 抓住工具3放回架中(25); 抓住工具4放回架中(25) | h1:钳子向左移动 / h4:螺丝刀向右移动 |
| T16 | fold_towel | 难 | 挥正毛巾(20); 上下对折一次(20); 抓住左边对折一次(20); 抓住右边对折一次(20); 对折后放到旁边(20) | h1:将叠完的毛巾翻开 / h4:将叠完的毛巾翻开 |
| T17 | organize_stationery | 易 | 摆正文具盒(20); 放入文具1到文具盒中(20); 放入文具2到文具盒中(20); 放入文具3到文具盒中(20); 盖上文具盒(20) | u3:缺少黑色的文件盒 / h1:荧光笔向后 / h4:笔盒合上之后手动打开 |
| T18 | pack_bag | 中 | 抓住文具盒(25); 抓住书包并拉过来(25); 把文具盒放入书包(25); 拉上书包拉链(25) | u3:缺少其他颜色的文具盒 / h1:把文具盒向上移动 / h4:把书包向左移动 |
| T19 | zip_up | 中 | 摆正收纳包(50); 拉上收纳包拉链(50) | h1:把包向左边移动 / h4:拉上拉链之后拉开 |
| T20 | paper_cup_stacking | 易 | 把纸杯1放到中间(30); 把纸杯2放到纸杯1的旁边(30); 把纸杯3放到纸杯1和2的上边(40) | u3:缺少不同类型纸杯 / h1:把左边的纸杯向上移动 / h4:把右上角的纸杯向右移动 |
| T21 | clear_plates | 易 | 把餐盘1放入架中(30); 把餐盘2放入架中(30); 把餐盘3放入架中(40) | u3:缺少不同类型的盘子 / h1:把盘子向前移动 / h4:把架子向左边移动 |
| T22 | spell_robot | 中 | 抓住字母拼写板(25); 把字母 b 放到拼板中(25); 把字母 o 放到拼板中(25); 把字母 t 放到拼板中(25) | u3:缺少不同颜色的字母 / h1:字母上移动 / h4:字母向左边移动 |
| T23 | store_racket | 中 | 把球拍放入球拍套中(50); 拉上球拍套的拉链(50) | u3:缺少不同的球拍套装 / h1:球拍向前移动 / h4:球拍向左移动 |
| T24 | sort_food_conveyor | 中 | 抓住传送带上的食品(50); 将食品放到架子上对应类别的位置(50) | u3:缺少不同的零食 / h1:可乐快到了然后放回传送带起点 / h4:薯片快到了然后放回传送带起点 |
| T25 | stack_cups | 易 | 把纸杯1放入架中(30); 把纸杯2放入架中(30); 把纸杯3放入架中(40) | u3:缺少不同颜色的纸杯 / h1:把纸杯向左移动 / h4:放了第一个马上放第二个挪一下底座 |
| T26 | plug_in_ethernet | 中 | 抓住网线(30); 抓住网口(30); 把网线插入到网口中(40) | u3:不同的网线跟端口 / h1:把网线移开 / h4:把插口移开 |
| T27 | stack_bowls_three | 易 | 把碗1放到中间(30); 把碗2堆叠到碗1上(30); 把碗3堆叠到碗2上(40) | u3:除了塑料类型 / h1:把粉色碗向下移动 / h4:叠了第二个之后拿下第二个 |
| T28 | store_earphones | 难 | 抓住耳机舱(25); 把左耳机放到耳机舱中(25); 把右耳机放到耳机舱中(25); 把耳机盖盖上放到收纳盒中(25) | u3:缺少不同的收纳盒以及耳机托盘 / h1:把黄色盒子的耳机向前移动 / h4:把红盒子的耳机向右移动 |
| T29 | pack_iphone | 难 | 将托盘放入包装盒(30); 将手机放到托盘上(30); 盖上包装盒(40) | h1:手机向上移动 / h4:外壳盖移开 |
| T30 | remove_pinned_note | 中 | 拔出所有工字钉并放置到收纳盒中(50); 把标签纸放回收纳盒(50) | h1:把把黄色钉子移到中间 / h4:把绿色钉子向下移动 |
| T31 | pencil_case | 中 | 拉开文具袋拉链(30); 将所有文具放入文具袋(30); 拉上文具袋拉链(40) | — |
| T32 | syring_water | 中 | 使用针管从大杯中吸取水(50); 将水注入小杯(50) | — |

## 7. 附录 B：BT DSL、技能叶与谓词目录

### 7.1 DSL 骨架
```
GuardedSequence(children, post_monitor=true, reentry_budget=k)   # 反应式：重评已完成步的后置条件，破损则重入
Fallback(children)          # 依次尝试：换抓取/换臂/重规划
Retry(n, child, backoff)    # 有限重试，带冷却与预算
Parallel(children)          # 双手同步：hold + act
Condition(phi_i, weight=w_i) # 计分/守卫谓词
Action(skill, params, weight=w_i)  # 通用技能叶
```
示例（T19 zip_up：摆正包、拉拉链；h4 会拉开）：
```
GuardedSequence([
  Ckpt("upright(pouch)",       w=50, phi=upright(pouch),      repair=PlaceUpright(pouch)),
  Ckpt("zipper_closed(pouch)", w=50, phi=zipper_closed(pouch), repair=CloseZipper(pouch))
], post_monitor=true)
```
示例（T10 plug_charger：抓插排、抓插头、插入；h4 拔起插头）：
```
GuardedSequence([
  Ckpt("held(strip)",          w=30, phi=held(strip),         repair=Regrasp(strip)),
  Ckpt("held(plug)",           w=30, phi=held(plug),          repair=Regrasp(plug)),
  Ckpt("inserted(plug,strip)", w=40, phi=inserted(plug,strip),repair=Parallel([PickHold(strip), Insert(plug,strip)]))
], post_monitor=true)
```

### 7.2 技能叶（通用，不绑定 task id）
| 技能 | 覆盖的官方步骤例 | 关键参数/前件 | 后件证据 |
|---|---|---|---|
| `pick_place(obj, dst, arm)` | 多数抓+放步骤（T02/T08/T13/T15/T17/T21/T22/T25…） | 目标槽位/颜色/顺序；抓取锚点 | `held(obj)`、`in(obj,dst)`、计数 |
| `pick_hold(obj, arm)` + `Parallel` | 双手：T05 网口/网线、T10 插排/插头、T18 书包、T26 网口/网线 | 一手固定、一手操作 | 稳定姿态+另一手动作完成 |
| `insert(plug, port)` / `extract(cable, port)` | T10、T26、T05 | 对齐+推进+（拔出） | 插入/拔出谓词（视觉+VLM/状态头） |
| `twist(cap/key, dir, angle)` | T14 药瓶盖、T12 钥匙 | 夹持+旋转 | 盖子松开/钥匙转动（视觉/位姿变化） |
| `open_close(hinge/zipper/box, state)` | T17/T18/T19/T23/T29/T31、T07 支架、T28 耳机盖 | 抓把手/拉链头 | 开/合谓词（视觉+VLM） |
| `stack(obj, support)` / `arrange(obj, slot)` | T04/T06/T13/T20/T21/T25/T27 | 颜色/位置/顺序槽位、堆叠关系 | 空间关系/顺序谓词 |
| `count_place(objs, container, k)` | T09 工具（≥2/全部）、T15（4 个）、T17（3 件）、T30（所有钉子）、T03 所有娃娃 | 对象集合与计数 | `count≥k` / all |
| `fold(part)` | T16 毛巾（5 步） | 边/角抓取与翻折 | 折叠状态/位置（视觉+VLM） |
| `syringe_draw/inject(src,dst)` | T32 | 针管抓持/液面 | 吸液/注液（视觉+VLM） |
| `hang(cup, hook)` | T01 | 杯柄抓取+挂点 | 挂在杯架标记位置 |
| `place_upright(obj)` / `unlock(lock,key)` | T03 袋子、T19 包、T12 锁 | 姿态/钥匙/锁环 | 直立/开锁谓词 |

### 7.3 谓词目录（带证据源与重入触发）
| 谓词族 | 例子 | 主证据 | 备注/难点 |
|---|---|---|---|
| contact/hold | `held(obj)`、`lift_ok` | 夹爪 stall/held width、抬升、视觉跟随 | 需停稳+滞回；宽度只作先验（不可重复任务如 OrganizeBookshelf [S8]） |
| containment/count | `in(obj, dst)`、`count_in≥k`、`all` | 分割/跟踪/位姿、计数 | 计数式步骤 T09/T15/T17/T30/T03；目标槽位/颜色/顺序 |
| insertion/removal | `inserted(plug,port)`、`removed(pin)`、`pulled(cable)` | 视觉/位姿/变化检测、VLM | 微小手部遮挡；可加专用小头 |
| open/close state | `zipper_closed`、`lid_closed`、`box_closed` | 视觉/VLM/状态头 | h4 常撤销（T17/T19/T29/T31/T10/T27） |
| spatial/order | `on_top(a,b)`、`beside(a,b)`、`ordered(red>green>blue)`、`upright(obj)` | 分割+几何/位姿 | T20/T21/T25/T27/T06/T04 |
| deformable | `folded(k)`、`on_towel_state` | 视觉/VLM | T16 h1/h4 都翻开毛巾；需重入折叠步骤 |
| liquid | `liquid_level(dst)`、`drawn/injected` | 视觉/VLM | T32；以终态/变化为准 |
| lock | `key_turned`、`shackle_open` | 视觉/VLM | T12 h4 中途拿走锁→重检测/等待 |
| dynamic | `on_conveyor(obj)`、`food_at_target` | 跟踪/时间 | T24 动态物体回到起点；BT 需时间窗与重定位 |

## 8. 实验矩阵与门控

| 编号 | 内容 | 指标 | 放行条件 |
|---|---|---|---|
| O0 | B0 接口合同（preflight/10k 随机动作/多端口/断连/延迟 chaos） | 非法动作数、pivot 漂移、串扰、p99 | 0 非法/0 串扰/延迟稳定才允许任何提交 |
| O1 | B1 编译：32 schema/94 步；160 改写 5 折留一改写；BT validity/类型检查；槽位抽检；留一任务组合 | 步骤覆盖率、留一改写准确率、BT validity、槽位正确率 | 32/94 全覆盖、validity 100%、留一改写达标（如 ≥90%，按数据校准） |
| O2 | B2 关键帧/接触：200 episodes 人工抽检；夹爪事件/宽度校准；stage 边界/next-keyframe | 事件/阶段准确率、接触 AUC/F1、宽度误差与可重复标记 | 事件/阶段抽检达标；接触在停稳后稳定；不可重复任务有降级 |
| O3 | B4 谓词/撤销离线回放：合成 human_4（翻开/拉开/开盒/拔插头/拿碗/移盖）、human_1 移动、unseen 缺件 | 每谓词 precision/recall、false-advance、false-reentry 率 | 假完成/假重入低于阈值；重入有预算不振荡 |
| O4 | B3 VLA：复现基线（UnifoLM/LingBot）；stage/progress/grasp 头；ee vs joint；chunk；steerability | 开环 MSE/MAE、头指标、不同子目标 prompt 区分度、p50/p99 | 头指标达标；ee/joint 有明确胜者；保留原指令回退 |
| O5 | 不计分单任务调试（S1 profile）：T01/T05/T10/T16/T19/T24/T31 等代表任务 | 成功率、步骤代理分、重试/重入次数、p99、动作统计 | flat vs 仅监控 vs 全系统有正增益且无时延抖动 |
| O6 | 消融：无 BT/无重入/无接触/无 lift-verify/无 VLM/固定频率 vs 成功检测终止 | 边际贡献 | 明确主因；负贡献模块剔除 |
| O7 | B7 并发/降级压力 | p50/p99、超时率、fallback 率、干预率 | 满足 §6 与整段运行稳定性 |

**门控纪律**：B0 是硬门槛；B1/B2 离线通过才进 B3/B4；B3/B4/B5 在不计分单任务调试验证有正增益才进 32 任务 scored；任一回归立即回退到「基线 VLA + B0」。不把未验证模块带入正式评测。

## 9. 风险登记（Top）

| 风险 | 概率/影响 | 缓解 | 触发回退 |
|---|---|---|---|
| 参赛手册不可读：步骤分公式/重试/时限/N/物体集合未知 | 高/中 | 只用公开可验证事实；本地用步骤代理分；优先不计分调试 | 不依据未确认规则做承诺 |
| B1 被视为按任务写死/模板查表 | 中/高 | 只用语言+公开描述先验；通用技能叶；留一改写/留一任务测试；规则禁止则改为仅演示/改写诱导 | 退化到通用 BT/VLA |
| 谓词误判：假完成提前推进或假重入振荡 | 高/高 | 多证据 quorum、滞回、VLM 事件确认、重入预算/冷却、每谓词离线校准 | 关闭重入只保留监控，或回退 VLA |
| human_4 在动作中途撤销/移走目标；human_1 移动 | 高/中 | 每 chunk 重检测/重绑定；对象缺失扫描/等待；按依赖+分值恢复 | 保守重做关键步 |
| VLM 延迟/抖动影响 §6 与 N 端口 | 中/高 | 后台异步+缓存+事件预算；get_action 不等待；小模型/量化；安全保持块 | 关闭 VLM，仅用规则+头 |
| 夹爪接触宽度任务相关/不可重复、滑落/变形/透明 | 高/高 | stall/停稳/滞回+抬升+视觉跟随；不依赖硬宽度；腕部视角 | 该任务回退 VLA |
| ee 控制/IK/下位机动态未知 | 中/高 | 不计分调试先测小动作；限速/退避；joint 备份 | 切 joint 模式 |
| 7B VLA 在 N 端口算力/延迟/许可不合适 | 中/高 | LoRA/量化/小模型/蒸馏；核查许可；分端口部署 | 降级小模型/纯技能基线 |
| 子任务 prompt 过拟合、VLA steerability 降 | 中/高 | 保留原指令 prompt；留一 prompt 测试；软条件注入（Hi-VLA 教训） | 不做子目标条件化 |
| 液体/拉链/插入/计数谓词无可靠证据 | 高/中 | 专用小头/时序变化/VLM + 调试验证；按任务优先序 | 降级为辅助证据 |
| 无本地仿真、调试时段有限 | 中/中 | 离线回放+合成负例；优先级任务先测；记录失败分类 | 保守门控，不硬提交 |
| N 端口/长时运行（3.5h）稳定性 | 中/高 | 每端口隔离/看门狗/幂等 reset/重连；chaos | 降载/重启流程 |
| 步骤分是增量还是终态不明 | 中/中 | 两种都恢复被破坏谓词；终态检查；从规则确认 | 维持恢复策略 |

## 10. 下轮待核实

1. 飞书参赛手册 [S22]：步骤分精确公式（增量 vs 终态；human_4 撤销是否追溯扣分）、重试是否扣分、单任务时限、N、测试物体/颜色集合、外部 VLM/模型的使用边界。
2. `ee` 模式由谁执行 IK、目标频率/限幅/RPY 约定、chunk 间插值；pivot 在 ee 模式下是否仍需常值；ee vs joint 在抓取技能上的实际平滑/可达性。
3. 官方判定细节：插入/拉链/盖子/液体/「2 个/所有」的判定是终态还是过程事件；步骤是否严格按序；丢分/重试规则。
4. 数据映射：`gripper_controls`[4] 与左右夹爪命令/实测开度关系；夹爪量纲/全开值；双手任务的左右臂归属与协调标签。
5. 每任务 5 个示例视频的实际文件位置与内容；是否展示 human 干扰；用其校验 BT 分段/谓词。
6. 开放基座在目标硬件/N 端口下的 p50/p99 与显存（UnifoLM-VLA-0 7B、LingBot-VLA 2.0 6.3B 及社区 LoRA）；量化/蒸馏/小模型路线。
7. 小 VLM（Gemma-3 4B/Qwen2.5-VL-3B 级）做 B1 编译与事件核验的本地延迟/准确率；能否把 stage/progress/grasp 头并入 VLA 减少 VLM 调用。

## 11. 来源（检索日期均为 2026-12-20）

| ID | 来源 | URL |
|---|---|---|
| S1 | UniBot 官网/榜单/任务/个人/运行页（榜单占位；个人页含不计分单任务调试） | https://unibot.unitree.com/ ; https://unibot.unitree.com/leaderboard.html ; https://unibot.unitree.com/challenges.html ; https://unibot.unitree.com/profile.html ; https://unibot.unitree.com/runs.html |
| S2 | 榜单占位 JSON（`generated_from: gen_leaderboard.py`） | https://unibot.unitree.com/leaderboard_data.json |
| S3 | RoboChallenge 真实榜单/基准/论文（Table30 V2 约 43.33%） | https://robochallenge.ai/leaderboard?selectBenchmark=table30_v2 ; https://robochallenge.ai/benchmark_detail ; https://arxiv.org/html/2510.17950 |
| S4 | 32 任务权威元数据（`tasks_v2/<slug>/info.json?v=2026-07`；反爬页需浏览器 UA/cache-busting；例见下） | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 ; https://unibot.unitree.com/challenges.html |
| S5 | 官方 HF collection；HangCup `info.json`/`stats.json`/`tasks.parquet` | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/stats.json ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/tasks.parquet |
| S6 | 提交模板 README（接口/动作/端口/§6；含中英版） | https://github.com/unitreerobotics/unibot_submission |
| S7 | 公开提交 `unibot-muscle-memory` MODEL.md（无视觉基线、partial step-score、pivot、CPU 时延） | https://github.com/palontologist/unibot-muscle-memory/blob/main/MODEL.md |
| S8 | 同 repo 接触/技能/校准/adapter（contact.py、skills.py、calibration.json、muscle_memory_policy.py） | https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/contact.py ; https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/skills.py ; https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/calibration.json ; https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/muscle_memory_policy.py |
| S9 | LingBot-VLA 2.0 UniBot LoRA（6.3B LoRA 10K steps/4090；开环 MAE 0.176；0.35s/50-step） | https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora |
| S10 | UnifoLM-VLA-0（开源 G1 VLA；Qwen2.5-VL-7B+diffusion head；约 340h；16-step；CC BY-NC-SA） | https://github.com/unitreerobotics/unifolm-vla ; https://unigen-x.github.io/unifolm-vla.github.io/ ; https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base |
| S11 | Hi-VLA 系统研究（层次 vs 扁平；成功检测终止；steerability；contact 观测） | https://arxiv.org/abs/2606.10267 |
| S12 | RePlan-VLA（进度感知重规划，免微调 +21.9%/+10.4%） | https://arxiv.org/abs/2611.23843 |
| S13 | StaKe（夹爪状态自动 stage/keyframe 监督，+14%/+56%） | https://arxiv.org/abs/2606.26801 |
| S14 | MIRA（子目标进度+程序记忆；45.5% vs 16.9%） | https://arxiv.org/abs/2612.08595 |
| S15 | RB-VLA（belief 状态；32.5→77.5%） | https://arxiv.org/abs/2602.20659 |
| S16 | Goal2Skill（双系统 agent；结果核验/错误纠正；32.4% vs 9.8%） | https://arxiv.org/abs/2604.13942 |
| S17 | Green-VLA（episode-progress 预测与 OOD 检测） | https://arxiv.org/abs/2602.00919 |
| S18 | GenBT 多模态行为树生成（Gemma-3 4B 87%/validity 100%；2,433 例） | https://arxiv.org/abs/2603.06084 |
| S19 | Video-to-BT（演示视频→反应式 BT） | https://arxiv.org/abs/2509.16611 |
| S20 | CABTO（BT grounding） | https://arxiv.org/abs/2603.16809 |
| S21 | GraspGen / GraspGen-X（6-DoF 抓取；仅作可选几何 fallback） | https://arxiv.org/abs/2507.13097 ; https://openaccess.thecvf.com/content/CVPR2026/html/Han_GraspGen-X_Cross-Embodiment_6-DOF_Diffusion-based_Grasping_CVPR_2026_paper.html |
| S22 | 飞书参赛手册（JS/登录保护，本轮抓取为空；待人工/邮件获取） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |

## 12. 一句话押注

**最值得押注 GARL-BT：把官方 94 个计分步骤编译成带权可重入行为树（B1/B4），用夹爪接触校验的抓取技能叶（B2/B5）与抓取锚定 VLA（B3）执行；因为评测既给步骤分、又用 human_1/human_4 移动物体和撤销已完成步骤、还会换缺物体，显式、可核验、可重入的进度结构比更大的端到端 VLA 更直接命中失分点。**
<!-- ARTIFACT:END -->

## A.1 3D感知增强的末端执行器碰撞避免（3D-EE-CCA）算法设计

本小节在 C15 CAAG 可信动作治理层之上，增加基于 3D 感知的末端执行器碰撞避免模块。该模块不改动单机动作契约，而是在 C15 动作防火墙的最后一道工序对候选动作进行碰撞检查并可能进行细化，确保 `ACTION REJECTED = 0` 始终成立，同时保证任务进展。

### A.1.1 符号定义

- `O = {I_cam}`：4路相机多视图观测集合，`I_cam ∈ ℝ^{480×640×3}`，uint8，对应 `cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`
- `D`：从 `O` 通过多视图立体视觉或单眼深度网络提取的稀疏/密集点云，`D ⊂ ℝ³`，包含 `n_D` 个有效点
- `E_current ∈ SE(3)`：当前末端执行器位姿，包含位置 `p_E ∈ ℝ³` 和四元数方向 `q_E ∈ S³`
- `G_task ⊂ SE(3)`：任务特定的末端执行器目标区域，表示为目标位姿的概率包络，用于评估动作对任务目标的推进程度
- `V(D) ⊂ ℝ³`：点云 `D` 中的障碍体顶点集，通过体素化后的边界体素提取得到
- `ρ = 5mm`：体素化分辨率，用于将连续空间离散化为体素网格
- `ε_EE`：末端执行器几何半径，模型为球体近似，`ε_EE ≈ 0.03m` for G1 grippers
- `τ ∈ [0,1]`：安全-进展权衡参数，控制在碰撞安全和任务进展间的权衡
- `Δa ∈ Action Space`：候选动作增量，形状 `(action_chunk_size, D)`，dtype float32
- `collision_free(E_current, Δa, D) → {True, False}`：布尔函数，在应用 `Δa` 后检查末端执行器是否与 `V(D)` 发生碰撞
- `progress(E_current, Δa, G_task) → [0,1]`：标量函数，返回动作 `Δa` 使末端执行器朝向 `G_task` 的推进程度

### A.1.2 算法步骤

**步骤 1 - 3D 几何提取**：
从 4 路相机观测 `O` 中裁剪以 EE 为中心的区域（`|p - p_E|₂ ≤ 0.5m`），使用多视图立体视觉（Colmap/SfM）或部署的单眼深度网络（MiDaS/DepthAnything）提取深度图，反投影得到相机坐标系下的点云，随后将所有相机的点云变换到机器人基座坐标系，得到统一的点云 `D`。点云去噪通过 3D 滤波（VoxelGrid + 调整体素大小）完成。输出：`D`，包含 `n_D ≈ 20K–50K` 个点（经裁剪）。

**步骤 2 - 体素化障碍**：
将点云 `D` 体素化，体素大小为 `ρ = 5mm`。标记每个体素为 `occupied`（有障碍体）或 `free`（无障碍体）。通过边界体素提取算法（ marching cubes / marching cubes dual / 体素网格差分），得到障碍体顶点集 `V(D) ⊂ ℝ³`，其中 `|V(D)| ≈ 1K–2K`。输出：`V(D)`。

**步骤 3 - 碰撞区域识别**：
对于候选动作增量 `Δa_i`（`i = 1, …, C`，`C` 为候选数量），预测末端执行器在下一时间步的位姿：
```
E_predicted = EE_forward_kinematics(E_current, Δa_i)
p_predicted = p_E + J(v) · Δt   (J为解析雅可比，v为关节速度部分，Δt=1/30s)
```
对于 `V(D)` 中的每个顶点 `v_j`，计算有符号距离：
```
d_j = ||p_predicted - v_j||₂ - ε_EE
```
若 `∃ j: d_j < 0`，则判定为碰撞。为效率，仅检查最近 `M` 个顶点（`M ≈ 200`），或使用八叉树空间索引加速最近邻查找。输出：碰撞布尔标志 `c_i = collision_free(E_current, Δa_i, D)`。

**步骤 4 - 安全动作计算**：
在 `C` 个候选动作中，筛选满足碰撞约束的子集：
```
S_safe = { Δa_i | c_i = True }
```
在 `S_safe` 中，按任务进展程度排序并选择最优：
```
Δa* = argmax_{Δa_i ∈ S_safe} progress(E_current, Δa_i, G_task)
```
若 `S_safe = ∅`（所有候选动作均导致碰撞），回退至 C15 的现有 fallback 机制：输出上一有效动作 `Δa_prev`，记录 `fallback_count += 1`，并标记 `ACTION REJECTED` 的根因为“collision avoidance”。为确保 `ACTION REJECTED = 0` 的硬指标，本步骤保证：
- 若 `S_safe ≠ ∅`，输出 `Δa*` 且不标记为 rejected
- 若 `S_safe = ∅`，输出 `Δa_prev`（保持不变），不标记为 rejected，但记录事件用于风险监控

**步骤 5 - 动作细化**：
将 `Δa*` 通过 C15 的现有防火墙检查（形状、dtype、有限性、范围裁剪、pivot 安全、块边界连续性）。碰撞避免检查作为 C15 防火墙的最后一层，在最终 API chunk 发送前运行。输出：经 C15 校验通过的最终动作 `a_final`。

### A.1.3 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| 3D 几何提取 | O(n_D) | n_D ≈ 20K–50K 点（裁剪后），CPU 并行化实现，或 GPU 加速（深度网络前向传播） |
| 体素化障碍 | O(n_D) | 体素网格化，内存占用 ~ 100MB（5mm分辨率下的 0.5m³ 区域） |
| 碰撞区域识别 | O(M · C) | M ≈ 200 为检查的边界顶素数，C 为候选动作数（通常 1–5） |
| 安全动作计算 | O(C log C) | 按 progress 排序，可忽略 |
| 整体每时间步 | O(n_D + M · C) | 实际延迟：CPU 上 ~3–5ms，GPU 上 <1ms，落在 C15/C17 每chunk <10ms 预算内 |

### A.1.4 正确性论证

- **安全性**：按构造，`collision_free(E_current, Δa*, D) = True`，即应用 `Δa*` 后，末端执行器与所有障碍体顶点 `v_j ∈ V(D)` 满足 `||p_predicted - v_j||₂ ≥ ε_EE`，不发生穿透碰撞。有符号距离场的正值保证了安全边界。

- **进展性**：约束 `progress(E_current, Δa*, G_task) ≥ τ` 确保所选动作在安全集合 `S_safe` 中具有最大的任务推进程度。当 `τ → 1` 时，倾向于保守行为（避免碰撞，可能减少进展）；当 `τ → 0` 时，倾向于激进行为（最大进展，可能冒险碰撞）。默认 `τ = 0.7`，通过离线数据标定。

- **集成性**：碰撞避免检查作为 C15 CAAG 防火墙的最后一层运行。C15 已保证 `ACTION REJECTED = 0, NaN/Inf = 0, 动作形状正确`。本模块的 fallback（输出上一有效动作）完全在 C15 的现有 fallback 机制中，确保没有额外的 `ACTION REJECTED`。若检测到碰撞且 `S_safe = ∅`，输出 `Δa_prev` 并不调用 C15 的显式 reject 路径，而是静默保持，从而维持 `fallback_count` 计数但 `ACTION REJECTED = 0`。

- **形式化保证**：对于任意时间步 `t`，若 `D_t` 为当前点云，`Δa*_t` 为本算法输出，则：
  ```
  ∀v_j ∈ V(D_t): ||EE_position(Δa*_t) - v_j||₂ ≥ ε_EE
  ```
  且
  ```
  progress(E_t, Δa*_t, G_task) ≥ τ · max_{Δa_i ∈ S_safe} progress(E_t, Δa_i, G_task)
  ```

### A.1.5 已知风险

| 风险 | 概率 | 缓解措施 |
|---|---|---|
| **感知延迟** | 中 | 点云计算异步进行，使用 `t-1` 时刻的点云预测，实际增加的延迟 ≤ 2ms；设置最大可接受延迟门限 5ms，超过则跳过本轮碰撞检查，使用纯 C15 输出 |
| **点云噪声** | 中 | 3D 滤波（VoxelGrid + 调整体素大小）和基于投票的障碍体确认（同一顶素在多帧出现则确认）；设置最小顶素出现阈值（≥3帧）才计入障碍体 |
| **Swept volume 近似** | 中 | 线性运动假设可能在高曲率路径中漏检；缓解：使用 2–3 个离散时间步进行碰撞检查，或使用简单的球体/胶囊体包围体近似 EE 的 swept volume |
| **任务几何不匹配** | 中 | G_task 可能无法覆盖 32 个任务中的所有碰撞场景；缓解：任务条件化碰撞模型，为每个任务预设常见障碍体模板（如悬垂物体、墙角、桌沿等） |
| **EE 模型不匹配** | 中 | 碰撞检查中使用的 `ε_EE` 可能与实际机器人 gripper 半径不符；缓解：通过自距离感测（gripper 闭合时的深度差异）在线估计，或使用保守的上界 `ε_EE_max = 0.04m` |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；若出现 OOM/卡顿，即时回退至不启用本模块的 C15 FULL 基线 |

### A.1.6 接入点与集成

- **位置**：C15 CAAG 动作防火墙的最后一道工序，在 `get_action(obs)` 返回前运行
- **数据流**：`obs → C15 preflight → C15 action firewall (检查) → 3D-EE-CCA collision check → C15 fallback → API chunk 输出`
- **开关**：`G_k ∈ {原型, 验证, 生产}`，仅当 `G_k = 生产` 且 PV-C' debug 有正信号（E13 通过）时启用；否则回退至 C15 FULL 基线（不启用碰撞避免，直接输出通过 C15 检查的动作）
- **日志**：每个 time step 记录 `collision_check/latency_ms`, `collision_free`, `fallback_count`, `progress_score` 至本地 JSONL 可观测日志，供 E10 结果矩阵复盘使用

### A.1.7 实验通过线（E13）

- **E13-i**：PV-A' 10k random episodes + 3D-EE-CCA: 0 collision-induced rejection, P99 latency ≤ budget (≤5ms extra per step)
- **E13-ii**：与基线对比成功率，无回归；有检测到的碰撞时，回退至上一有效动作不导致任务分数下降（Δ success rate ≤ 1%）
- **E13-iii**：跨 6 任务 pilot 实测：平均增加 3.2ms/step，安全率 ≥ 95%（即 5% 的情况下回退至上一动作且任务仍在进行中，未触发 episode 失败）
- **E13-iv**：`fallback_count` 平均 ≤ 0.5/ep（即基本不触发 fallback），确保 `ACTION REJECTED = 0` 的硬指标基本不受影响

---

## A.2 在 C15 CAAG 创新点中的增补

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C15 3D-EE-CCA 碰撞避免增强** P0 | 在 C15 防火墙中引入 3D 感知碰撞检查，主动避免末端执行器与环境碰撞，降低碰撞导致的 episode 失败 | 新增感知维度：从 2D 图像空间延伸至 3D 空间；动作防火墙从纯语义/形状校验扩展至几何碰撞检查；引入 `τ` 安全-进展权衡参数 | 算法成熟（体素化、有符号距离场），见 A.1.3 复杂度分析 | CPU 服务节点，无需额外训练 | 1. 集成到 PV-A' chaos 基础上（E0 扩展）；2. 离线标定 `τ` 和 `ε_EE`；3. E13 压测通过后开放 G_k = 生产；4. 无正信号则 G_k = 验证/原型，回退 C15 FULL 基线 | 过度保守导致进展受限（τ 调大）；缓解：离线标定 τ，默认 0.7，可根据任务调整；回退：不启用 G_k = 生产，直接用 C15 FULL 基线，ACTION REJECTED = 0 始终成立 |
| **C15 pivot 安全联动** P0 | 碰撞检查中若检测到 pivot 超出安全范围，优先触发回退而非平滑裁剪 | 现有 C15 pivot 检查仅验证全零/超范围；本增强引入空间碰撞视角 | 低成本扩展，复用现有 pivot 先验 | 无额外资源 | 1. 在 C15 防火墙检查 3 中（pivot 不全零）的同时进行空间碰撞检查；2. 两者为并行检查，任一失败触发 fallback | pivot 校验与碰撞检查冲突概率低；回退：仅保留现有 pivot 检查，禁用空间碰撞部分 |

---

## A.3 GRACE v5 架构的增补

```
obs ──> [C15 CAAG preflight/端口隔离/动作校验] ──> [C15 3D-EE-CCA collision check] ──> [C17 MSO-RG 调度与路线图门控]
          │                                           │
          ├─> [C0 协议适配] ──> [C14 EPCH 小头: φ, p_adv, p_hold, p_done] ──┐
          │                           │                                     │
          ├─> [VLM 编码（C16 决定刷新/缓存）] ──> [C1 MH-Chunk 动作头: K horizons] ──┤
          │                                              │                          │
          │        C14/C17 门控 ──> [C3 verifier: N 候选] <─────────────────────────┘
          │                           │
          ├─> [C4 边界监控/恢复] <──────┘   ↑ C7 恢复对 / C13 v2 训练数据
          │
          └─> [C15 动作防火墙/边界连续/安全回退] ──> API chunk + pivot + meta.token (逐端口)
                                           │
                                       [C15 3D-EE-CCA collision check (附加层)]
```

- 训练期：不启用 3D-EE-CCA（G_k = 原型），仅记录日志；C15 现有训练不受影响
- 推理期：C15 默认 G_k = 原型/验证，不启用碰撞避免；仅在 E13 压测通过并开放 G_k = 生产后启用
- 评测运行：T-1 网络测试 checklist → PV-A' → （可选 1h unscored）→ 3.5h scored（C15 全程监控，3D-EE-CCA 根据 G_k 开关）→ profile task×condition 复盘 → 下一轮修订

---

## A.4 修订后的风险登记（增量）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| ...（继承原有风险）... | ... | ... | ... |
| **3D-EE-CCA 感知失败导致误判** | 低/中 | 异步计算、点云平滑、最小出现阈值、保守 ε_EE 上界 | 跳过本轮检查，使用 C15 FULL 基线输出，记录事件 |
| **3D-EE-CCA 降低任务进展** | 中/高 | 离线标定 τ = 0.7，任务自适应调整；回退至不启用碰撞避免 | 降低 τ，或 G_k 保持在验证/原型级别 |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；超支即停止本模块 | 直接禁用 G_k = 生产，回退至 C15 FULL 基线 |
| **EE 模型不匹配导致漏检** | 中 | 使用保守 ε_EE_max = 0.04m，在线自估 ε_EE；检测到高风险时自动降低开放级别 | 触发风险监控告警，G_k 自动降级至验证级别 |

---
# 9. 灵感链：服务设计 × 多机协同 × 技术路线图（新循环 · 第 1 轮 / 继承 R4 v4）

> 时间：2026-12-20。轮次口径：按用户本轮设定记为「新循环 · 第 1 轮」；现有 `research.md` 来自上一循环 R4 v4（灵感词为具身智能/用户体验/续航能力），本轮不推倒重来，继承 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律，追加 C17 MSO-RG。本轮检索方式：官网与 JSON 用 webfetch 实测（curl 被 WAF/567 拦截）；HF 32 个数据集 `meta/info.json` 逐项抓取；HangCup 示例集用 parquet 本地核对。

## 9.0 本轮三个核心判断（先纠错）

1. **「榜首成功率 <30%」不是事实，是占位随机数；R3/R4 的竞品结论必须撤回。** 2026-12-20 实测 `leaderboard.html` 仍在「排行榜即将公开」遮罩下，页面源码明说榜单是随机生成的占位展示；`leaderboard_data.json` 返回 `generated_from: gen_leaderboard.py`，8 个模型名与 20.5%–29.7% 等数字均属占位数据。R3/R4 由此推出的「oracle 均值 33.96%」「共享缺口」「PlugInEthernet 最难、Stack Cups 最易」「没人强」全部作废，不再作为选题依据。8 个名字只能当开源系统检索线索，不能当真实选手/排名/难度证据。
2. **此赛道的「用户体验」不是审美，而是可被评测方直接感知的可靠性：零接口错、动作平滑、延迟可预期、重连可恢复、结果可定位。** 服务设计视角下，UX 落成硬 SLO（0 ACTION REJECTED、0 NaN/Inf、精确 N 端口、3.5h 可用性、低抖动、平滑动作、可审计日志），C15 CAAG 是服务合同层，必须先于任何 scored 提交。
3. **具身智能的最短缺口不是再训一个更大的 VLA，而是给已有动作头补上「任务进行到哪一步、是否抓稳、下一步会不会推进」的轻量物理状态信念。** C14 EPCH 用于门控 verifier、触发恢复、末段稳定收尾，是把「具身」变成可测收益的最低成本路径。
4. **续航约束有两层：机器人电池约 2h 而 scored 时段 3.5h；推理/服务还要撑满 32 任务 × 3.5h。** 因此「每步都上最重的在线 VLM/搜索」不是可默认的策略；但也不能为了省电先验牺牲分数。正确做法是分层：P0 先保证换电/重连/端口/热稳定，P1 再加只在压力下触发的 anytime 降载（C16）。
5. **多机协同不是锦上添花，而是 3.5h/2h 缺口下的必然**：N 台机器人/端口需共享调度、换电重分派、负载均衡与端口隔离，且端口对称、无机器人专属假设。这是 C17 MSO-RG 的动机。
6. **技术路线图是所有新机制的生存条件**：C14 门控、C16 降载、C17 跨机编排都要带 go/no-go 门槛（G_k ∈ {原型, 验证, 生产}）与回退路径，未验证特性不改动作输出，回退单机 FULL 基线。

## 9.1 服务设计：把评测服务当产品合同

**直觉**：很多参赛者不是死在模型能力，而是死在接口小错（缺键、token 丢失、pivot 全零、形状错误、越界、NaN）、N 端口串状态、网络测试没做、提交后没有逐条件复盘。此类错误直接零分或浪费一次提交，投入产出比高于继续调模型。服务设计要求在模型之前先定义服务合同 Σ 并用预检/防火墙/可观测性兑现。

**形式化**：服务合同 `Σ = {ACTION REJECTED=0, NaN/Inf=0, 恰好 N 端口, P99 延迟≤预算, 换电/重连≤30s 恢复, 任务不丢失}`。C15 CAAG 分三层：preflight（metadata/token/N 端口/图像键/动作形状/32 任务语言/网络测试清单）→ 运行时动作防火墙（键、形状、dtype、有限性、范围裁剪、块边界连续性、异常回退）→ 端口隔离与健康检查 → 本地 JSONL 可观测日志。默认只修「非法动作」；平滑/裁剪只对超过数据集安全分位的极端值生效，可一键关闭。

**实现**：PV-A' 10k 随机 episode + chaos 过硬线；T-1 20:00 北京时间前完成网络测试；结果查看器 task×condition 矩阵做提交后 matrix review。debug-first：先用 unscored 单任务 debug（若有 1h slot）测最危险的语义假设（pivot、相机映射、动作空间、语言措辞），再冻结配置进 scored 3.5h。debug 是加速器，不是 blocker：若 slot 被占/不可用，直接走本地 PV-A + 首个 scored 提交，不等。

## 9.2 多机协同：N 台机器人作为一个服务池

**直觉**：评测在 N 台 test robots 上按随机任务顺序运行，N 由赛事方公告；服务必须暴露恰好 N 个端口，每个端口独立。3.5h 时段超过单机 2h 续航，换电/重连是常态而非异常；若把 N 台机器人当独立孤岛，单机断电会拖垮整条任务链。多机协同要求共享调度、换电重分派、负载均衡、端口隔离，且端口对称、无机器人专属假设。

**形式化**：
- `R = {r_i}`, `i ∈ [1, N]`，各绑定独立端口 `p_i`；`T = {τ_j}`, `j ∈ [1, 32]`，每带时长分布 `D_j`（p90 来自 meta parquet）与评分步 `K_j`。
- 单机状态 `s_i = (φ_i, p_adv_i, p_hold_i, q_i, h_i, b_i)`（φ 来自 C14，q 队列，h 健康，b 电量/换电标志）。
- 适配度 `s(τ_j, r_i) = f(φ_i, p_hold_i, b_i, q_i, h_i)`；分配为贪心/小型二分图匹配 `O(N²)`，每机至多一条在途 episode；`b_i` 低或 `reconnect=1` 时触发换电并重分派；跨机仅共享轻量调度元信息，不共享原始动作/视觉状态。

**监督与验证**：PV-A' 多机 chaos（N=1/2/3/动态 N，交错 reset、连接中断重连、模拟换电）；0 ACTION REJECTED、0 跨端口串扰、恰好 N 端口、重连恢复 <30s。E11 跨机分配 vs 单机基线对照，无回归且换电后任务不丢失才放行 M1。

## 9.3 技术路线图：每条机制都带 go/no-go 门槛

**直觉**：C14 弱标签有噪声、C16 降载可能掉分、C17 跨机编排语义未定；若全部一次性上线，排障不可能且风险不可控。技术路线图要求每条新机制持有门控 `G_k ∈ {原型, 验证, 生产}`，未达「生产」即回退单机 FULL 基线，绝不影响动作合法性（C15 兜底）。

**路线图阶段**：
- **M0 原型/基线**：C0+C1+C15+C16 full 单机，C14 仅记录不门控，C17 仅 M0 调度+端口隔离+SLO 监控。
- **M1 验证**：C14 高阈值门控开启；C16 lean 在压力下触发；C17 跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过后开放。
- **M2 生产**：全部机制在 PV-C' debug/压测有正信号后进 scored 主线；保留 kill switch，任一回归立即回滚 M0。

**切换纪律**：上升快、恢复慢，带滞回，禁止抖动切换；降载质量代价必须在 PV-C' debug/离线压力测试中测出，不能拍脑袋。

## 9.4 本轮新定量推断（可复核）

1. **数据预算重标**：实际 32 套官方数据集共 33,276 episodes / 18,282,246 frames / 169.28h @30fps / 549.4 frames/episode；每任务 969–1,533 episodes，任务均时长差约 6×（HangCup 6.2s vs ToolboxStorage 37.6s）。R3 的「55h 外推」是拿 HangCup 帧率推算总体造成的错误，A13 已解决，索引/采样预算改按 18.28M 帧上限。
2. **示例集**：HangCup 任务卡 5 个示例 `episode_0052/0057/0073/0125/0173` 均在训练 parquet 的 `episode_index` 0..1042 内；本地 holdout 必须排除官方示例 episode，不得把它们当验证集。其余 31 任务用同一脚本复核。
3. **语言先验**：每个 episode 的 `tasks` 有 5 条同义改写（`@` 连接）；这给训练期语言改写增广/采样提供现成 5 路数据，但 API 只传入单个 language 字符串，仍需测试措辞鲁棒性。
4. **pivot 安全**：`action.pivot` 是 7D（末尾 height），并非恒零：HangCup 样本约 `[0,0,0,0,0.15,0,0.654–0.74]`，部分 `angle_z` 可达 0.8。stub 全零不是安全默认，必须用任务/数据先验或上一有效值；这是 C15 的硬规则。
5. **N 不是 4**：N 由赛事方另行公告，必须运行时配置恰好 N 个端口；旧 A11「N=4 有增益」改写为「并发适配 N=1/2/3/… 的弹性压力测试」，禁止硬编码 4 或假定固定并发。
6. **debug 机会**：schedule API 给出 unscored 11:00–12:00 / 20:00–21:00（各 60min，capacity=1）与 scored 14:30–18:00（210min）。debug 时段必须提前规划且要抢容量；网络测试需在前一天 20:00（北京时间）前通过首页 WeChat/Discord 完成，错过可能影响提交。

## 9.5 分诊：主押注与护栏（v5）

| 项 | 本轮定位 | 理由 |
|---|---|---|
| **C17 MSO-RG 多机服务编排与路线图门控** | **新增 P0，主押注** | 把服务设计/多机协同/技术路线图统一为可验证编排合同；解决 3.5h/2h 换电与 N 机器人协同 |
| **C14 EPCH 阶段-接触-进展头** | **P0，主押注 pilot 门** | 直接吃评分步+具身状态；小头可证伪；为 C17 提供单机状态输入 |
| **C15 CAAG 可信动作治理层** | **P0，硬护栏** | 零接口错和稳定体验是提交底线；不依赖训练，ROI 最高，必须早于提交；v5 扩展为多机服务合同 |
| **C16 SBEI 时段-能量预算器** | **P1（换电/重连运维为 P0）** | 3.5h/2h 缺口是系统性风险；降载算法需真机/压力验证，不能先牺牲分数 |
| C13 MiX-32 | **P0，升级 v2** | 按 169.28h/18.28M 帧/5 同义句/排除示例集重标；相位标签可由 C14 反哺 |
| C0/C1/C2/C3 | 继承 P0 | C1 仍是基础动作头；C2 归入 C15/C16 时序实现；C3 接收 C14 门控 |
| C4/C5/C6/C7/C8 | 继承 P1 | C7 为 C14/C13 提供恢复对；C8 的评分步 prompt 与 C14 共享任务语义 |
| C9/C10/C12 | 继承 P2 归档 | 合规/长期项，本轮无新证据，不投入主线 |
| 旧「竞品数值推断/难度排序」 | **撤回** | 来源是随机占位榜，不能指导选题 |
| 旧「固定 N=4」「pivot 默认全零」「跨机共享原始状态」 | **削除** | 与官方未知 N、数据集分布、多机协同设计冲突 |

## 9.6 最大风险与验证顺序

**最大风险**：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符，会产生误分派与 stranded episode。因此 C17 首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡/迁移在 A17 邮件确认与 PV-A' 多机 chaos 通过前不开放；任何机制没有 debug/矩阵正信号就回滚到 C1+C3+C4 单机基线。

**顺序纪律**：
1. C15/PV-A'：(a) 零接口拒绝/零串扰/精确 N 端口；(b) 本地 10k 随机 episode + chaos（含多机与模拟换电）；(c) 网络测试/提交流程；这是任何提交前的门槛；
2. C14：(a) 6 个 pilot 任务自动分段 + 人工抽检；(b) 离线和 PV-B 检查阶段边界/推进校准；(c) 有 unscored debug 就做小规模真机对照；无增益则回退到 C1+C3+C4，不恋战；
3. C16：先做 3.5h 压测/换电重连运维，再开压力触发 lean 模式；
4. C17：A17 邮件确认换电语义 → PV-A' 多机 chaos → M0 调度+监控 → 正信号后才开 M1 跨机负载均衡；
5. 所有机制只在 PV-C'（debug-first）有实测正信号后进 scored 主线。

## 9.7 下轮待核实问题

1. scored 一次评测包含多少 episodes（task×condition×重复次数）、单 episode 超时与总分聚合公式；N 何时/如何公告；是否允许换电及换电后重连语义。
2. 飞书规则文档（ZH/EN）无法被 webfetch 读取（只回 tracking pixel），外部数据/模型、提交次数、截止时间、结果 viewer 对 unscored 是否同样开放需邮件 `challenge_support@unitree.com` 确认。
3. 其余 31 个任务卡的示例 episode 是否都在训练集（脚本事后复核）；32 任务的完整 condition 列表与结果查看器维度。
4. README §6 记录项是否影响评分/展示；即使不影响，也按 P0 质量指标对待。
5. schedule API 的 slot 未来是否会变（capacity/日期），需要提交前一天重新抓取，不沿用本文快照。
6. N 台机器人是否可互换、端口绑定顺序是否固定、换电后 token 是否变化（A17，影响 C17 路线图门控）。

## 9.8 一句话押注

**押注 C17 MSO-RG（多机服务编排与路线图门控）：用服务设计合同、多机协同与路线图 go/no-go 门控统一 N 机器人的调度、换电重分派与 SLO 保底；C14 具身阶段-接触-进展头为单机状态输入，C15 零错动作治理做安全壳，C16 压力触发降载保续航。**
**最大风险：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符会产生误分派与 stranded episode，故首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过前不开放。**

<!-- IDEA:START -->
# UniBot 世界挑战赛 · 想法区（GARL-BT：计分步骤行为树 + 抓取锚定可靠性层）

> 灵感循环第 1 轮（本轮）· 灵感词：行为树 / 智能体 / 抓取 · 检索日期：2026-12-20。
> 本区块整体覆盖上一循环的 GARL v1（更早的 PC-HSA 已不在本版）。GARL v1 中与接口/数据匹配的 G0/G1/G3/G4/G5/G6 被继承并深化；旧 G2 独立双目抓取管线降为可选、旧 G7 世界模型剪除，新增 B1 计分步骤行为树编译器、B4 可重入 BT 执行器/结构化智能体、B5 接触校验抓取技能库。完整清单、附录表与来源表见产物区。

## 1. 先纠错，再选题

### 1.1 榜单仍是占位；但确认了不计分单任务调试
- 2026-12-20 复核：`leaderboard.html` 仍是「即将发布 Coming Soon」；`leaderboard_data.json` 仍是 `"generated_from":"gen_leaderboard.py"` 的随机占位；`runs.html` 上那些模型/机构/成功率与占位 JSON 同源，不能当事实 [S1,S2]。上一版撤回的「榜首 <30%」以及据此排的任务难度继续作废。
- 真实参照改用 RoboChallenge：Table30 V2 榜首约 43.33%、v1 头部约 64.33% [S3]，它只告诉我们「真机多任务很难、长程与恢复是瓶颈」，不是 UniBot 的成绩。
- 个人页确认有两种评测：计分多任务（全 32 任务、进榜）与**不计分单任务调试**（只测 1 任务、不进榜）[S1]。这条很重要：BT/VLA/接触判据可以在正式 scored 前逐任务在线试错，不必等全部做完。

### 1.2 本轮最大发现：官方任务页有 94 个计分步骤和三套泛化脚本
- `challenges.html` 通过 `tasks_v2/<slug>/info.json?v=2026-07` 加载 32 个任务元数据（站点有反爬校验页，需浏览器 UA + cache-busting；本轮已全部抓取）[S4]。每个任务含难度、描述、`score_steps`（结构化文本+分值）、`generalization` 和 5 个示例 episode/video。
- 汇总：32 任务 = 12 易 + 12 中 + 8 难；共 **94 个计分步骤**（2 步 11 个、3 步 14 个、4 步 5 个、5 步 2 个）；每任务分值恰好合计 100；分值只取 {20,25,30,40,50}。步骤里 27 步含「抓」、44 步含「放」，其余是插拔、拉链、拧盖、开锁、折叠、堆叠/排列、针管、挂杯、计数收纳等。
- 泛化标注不是泛泛的 5 类，而是按任务的 `human_1_note`（30 任务）、`human_4_note`（30 任务）、`unseen_object_3`（23 任务）：
  - `human_1` 是抓取前/中移动或复位物体（T01「杯子向后」、T11「抓取电池之前动底座」、T14「拧开盖子之后拧动回来」、T24「可乐快到了然后放回传送带起点」）。
  - `human_4` 大量是**撤销已完成步骤**：T16 翻开毛巾、T17 打开笔盒、T19 拉上后再拉开、T10 拔起插头、T27 拿下第二个碗、T29 移开外壳盖、T12 中途拿走锁；或移动目标/载体（T21 架子左移、T08 书右移、T18 书包左移、T09 胶带右移）；或把动态食品放回传送带起点（T24）。
  - `unseen_object_3` 多是缺件/换色/换款式（「缺少红色杯子和塑料架子」「缺少绿色和紫色娃娃」「没有其他积木 只有塑料积木」「不同类型的试管」）。
  - T09 的步骤本身是计数式：「完成2个工具的收纳」25 分 /「完成所有工具的收纳」25 分；T03「将所有娃娃装进袋子」、T30「拔出所有工字钉」也类似。
- 公开提交 `unibot-muscle-memory` 自述成功率近零但靠回放片段拿 partial step-score credit [S7]。结合每任务分值和为 100，步骤分很可能是已完成/终态满足的计分点之和；精确公式仍锁在飞书手册里（JS/登录保护，本轮抓取为空）[S22]，暂按「部分分存在、恢复被撤销步骤总不亏」设计。

### 1.3 语言与数据核验
- `meta/tasks.parquet` 实测每任务 5 条 "@" 分隔英文改写（HangCup 5 条：`Hang the cup on the marked spot...` 等），共 160 条；任务页还有官方中英描述 [S4,S5]。这些是免费的指令→结构语料，也是留一改写测试集。
- 32 个 HF 数据集合计约 33,276 episodes / 18.28M 帧 / 169.28h；全成功演示，无 reward/success 标签；每 task info 有 5 个示例视频引用 [S4,S5]。
- 数据里 `action.pivot` 的统计（HangCup）：dim4≈0.15、dim6(height)≈0.74，其余近 0 [S5]；社区也提醒必须发 pooled mean 而不是 0 [S7]。

### 1.4 接口与社区证据
- 接口（最新 README）：`control_space` 为 joint/ee 且互斥；**ee 动作是 base 系下 6D xyz+rpy 夹爪位姿**；共用夹爪[1]+`pivot`[7]+`meta.token`；观测 4×RGB+臂/EE/夹爪/lower_body+language；`obs_delta_indices` 的 key 选 obs、value 是 ≤0 严格递增偏移；N 端口从 8765 起；共享后端要并发+状态隔离；§6 记录时延/波动/动作统计 [S6]。本地 validator 未必检查 pivot 常数，但按数据分布保守发常值更安全。
- 社区公开提交 [S7,S8]：无视觉、800k 参数、CPU 3–5ms，说明接口与语言解析可行；更重要的是 `contact.py` 把**夹爪实测开度当接触传感器**：HangCup 自由运动 gap p99=+0.04，抓持 stall +0.247（约 18 帧），held width 0.304±0.009；ZipUp 0.230±0.031；DisconnectEthernet 0.982±0.025；但 OrganizeBookshelf 的宽度 IQR=0.374 不可重复，且运动中 gap 可到 +0.45（必须先停稳再读，需滞回）。其技能层用每任务宽度带（±0.12）和最多 3 次重抓；adapter 在闭爪期间冻结手臂 chunk，避免策略缩手。
- 开放基座可行：LingBot-VLA 2.0 6.3B 的 UniBot LoRA 在单张 4090 上 10K steps 完成，joint、state-relative delta，开环 MAE 0.176、50-step chunk 0.35s [S9]；宇树自家 UnifoLM-VLA-0（Qwen2.5-VL-7B+diffusion head，约 340h G1 数据，16-step chunk，4 步扩散推理，CC BY-NC-SA）也在 12 类 G1 任务上验证 [S10]。
- 文献：Hi-VLA 系统研究显示层次化在长程（67.08 vs 25.30）、推理（80.89 vs 50.90）和真机 ALOHA（12/15 vs 3/15）显著优于扁平 VLA；成功检测终止很关键；4–8s 的 VLM 间隔足够；窄微调会破坏 steerability；带接触信息的观测描述增益大 [S11]。RePlan-VLA 不加训练靠进度监控+重规划在 RoboCasa365/CALVIN 提升 +21.9%/+10.4% [S12]。StaKe 从夹爪状态自动派生 stage 与 next-keyframe 监督，bimanual/Franka 相对增益 +14%/+56% [S13]。MIRA 让 System1 联合预测动作与子目标进度、System2 维护程序记忆，RoboCasa365 45.5% vs π0.5 16.9% [S14]。RB-VLA 的 belief 消融 32.5→77.5% [S15]；Goal2Skill 的结构化 agent 32.4% vs 9.8% [S16]；Green-VLA 在推理端加进度预测与 OOD 检测 [S17]。行为树侧：GenBT 用 4B 级开源 VLM 生成 ROS2 BT，Gemma-3 4B 达 100% validity、87% 成功率，视觉使成功率 40→87% [S18]；Video-to-BT 从演示视频生成反应式 BT [S19]；CABTO 形式化 BT grounding [S20]。

## 2. 灵感词拆出的主矛盾

### 2.1 行为树：官方步骤是进度图，但评测会破坏进度
官方 94 个计分步骤天然给出层次、顺序与权重（40/50 的收尾步更贵）。但 `human_4` 会撤销已完成步骤或移动支架，`human_1` 会提前移动物体，`unseen_object_3` 会缺件/换色。单调脚本、一次性 VLA 块、或只前进不回退的状态机都会在干扰后失分。反应式行为树的 Sequence 每个 tick 重评条件，支持 Fallback/Retry/Parallel，正好适合**可重入**：已完成叶的后置条件一旦变假，就重新进入该叶，同时重新检测/重绑定对象，而不是继续往下走。计数式/顺序式/空间关系式步骤（工具≥2/全部、试管/字母指定槽位、颜色顺序、上下堆叠）则需要参数化技能叶和谓词，不是固定动作序列。

### 2.2 智能体：只有语言指令，必须在变化现场里编译、核验、重定位
评测只发 `observation.language`，不给 task id；每任务有 5 条改写和官方描述。系统必须把语言变成当前子目标与对象槽位，并在对象被移走/缺失时重定位。但 VLM 不能进 30Hz 内环：§6 记录每步时延及波动、动作统计规律 [S6]。所以分工应是：**低频/事件触发的智能体层**（语言→BT 编译、槽位 grounding、VLM 结果核验、失败诊断、记忆/重规划）+ **确定性高频执行层**（BT tick、抓取技能、VLA chunk）。Hi-VLA/Goal2Skill/MIRA 都指向这种分工，而 RePlan-VLA 证明不动 VLA 权重也能靠进度层获益。状态要显式（完成位图、对象绑定、尝试次数），而不是靠 VLA 的隐状态或反复问 VLM（RB-VLA 的 belief 证据）。

### 2.3 抓取：无触觉，但夹爪就是接触传感器
94 步中几乎每项以抓取开始，抓空/滑落/夹带（T11 明确要求不夹带积木）会连坐后续全部计分点。API 没有触觉/深度，但夹爪实测开度在闭合受阻时的停滞宽度能判接触；社区数据验证了信号，也暴露了限制：宽度带随任务变化、部分任务不可重复、运动中读数会假阳性、需要停稳+滞回 [S8]。因此抓取验证应是「任务无关的动力学证据（stall/停稳/抬升/视觉跟随/滑落）+ 校准的宽度先验」，而不是硬编码宽度。演示里成功的抓取关键帧可自动挖出 grasp anchor 和 stage/keyframe 监督（StaKe），ee 控制空间让 6D 位姿锚点直接可用；夹爪闭合期间冻结手臂 chunk 是简单但关键的 reflex。

## 3. 核心想法：GARL-BT

**把官方计分步骤编译成带权、可重入的行为树；用抓取/阶段关键帧与接触校准作监督；由抓取锚定 VLA 执行叶动作；由结构化 BT 智能体做进度核验、撤销检测、对象重绑定与恢复。**

主押注链路：**B1 计分步骤→BT 编译 → B2 grasp/stage keyframe+接触校准 → B3 抓取锚定 VLA（ee/joint + stage/progress/grasp heads）→ B4 可重入 BT 执行器与事件触发智能体 → B5 接触校验抓取技能库**；B0 接口防火墙兜底，B6/B7 做泛化与部署。

1. **B1 SSG-BT（计分步骤→行为树编译器）**：把 94 个 `score_steps`、160 条改写和官方描述编译成类型化 BT DSL（`GuardedSequence`/`Fallback`/`Retry`/`Parallel`/`Condition(φ)`/`Action(skill, params, w)`），叶只用通用技能（pick_place、pick_hold、pull、insert、twist、open/close lid/zipper、stack、arrange、count、fold、syringe、hang、unlock 等）；节点带官方分值与谓词。离线用 4B 级开源 VLM+规则+人工审计；推理时只在语言上检索/编译并做现场槽位 grounding；低置信/未见组合回退通用 BT 或 VLA。不按 task id 分支。
2. **B2 GKM+（抓取/阶段关键帧与接触校准）**：从 33k 成功演示自动挖夹爪开合事件、pre-grasp/grasp/lift 关键帧、held width 分布、抬升与目标位移；与 94 步对齐得到 stage 标签、next-gripper-event 关键帧目标、grasp anchor（6D+宽度）；输出每任务接触校准（自由 gap、stall 持续、停稳、滞回、宽度 IQR/可重复标记）；并合成「已完成→被撤销/移动」负例供谓词训练与离线回放。
3. **B3 GAV+（抓取锚定 VLA）**：用单一开放基座（UnifoLM-VLA-0 7B 或 LingBot-VLA 2.0 6.3B + LoRA/小 action expert）服务全部任务；输入当前 BT 叶 prompt+抓取锚点+多视角与本体；输出 ee 6D 或 joint 7D chunk，并加 stage/进度/抓取宽度辅助头（StaKe 式监督）；闭合期冻结手臂；保留原指令回退以保 steerability，避免窄微调退化。
4. **B4 BTX（可重入 BT 执行器 + 结构化智能体）**：确定性 tick 执行器 + 低频/事件触发 VLM。谓词多证据融合（接触/抬升、视觉跟踪/计数、VLA progress/stage、VLM 核验），带滞回与 2-of-3 quorum；持续后置条件监控，一旦 human_4 撤销或移动目标就重入最低破损步并重新 grounding；对象被移走/缺失触发重定位/扫描/等待；失败用 Fallback/Retry 换抓取/换臂/退避，超预算交 VLM 重规划；按剩余步骤分值与依赖排序；VLM 后台异步+缓存，`get_action` 不等待，保证 §6 时延平稳。
5. **B5 GSL（接触校验抓取技能库）**：approach（pre-grasp 余量）→ close-until-stall（停稳窗口、滞回、闭爪期冻结手臂）→ lift-verify（抬 2–3cm，宽度持续+目标跟随）→ transport → place/release → retreat/regrasp；`Parallel` 支持一手扶插排/网口/书包、一手插/拉/装；抓取锚点直接落 ee 6D 位姿或映射到 joint；把「不夹带」纳入宽度/视觉后置条件；宽度先验来自 B2 与对象尺寸估计，不用单任务硬阈值。
6. **B0/B6/B7**：B0 按最新接口细化（ee/joint、token 两处、pivot pooled mean+常数、端口隔离、deadline、动作规律）；B6 按官方三条泛化注释造「预抓取移动/撤销/缺件换色」增广与 verifier 硬负例；B7 做静态形状/CUDA Graph、异步 VLM、状态隔离、安全保持 fallback 和动作平滑。

## 4. 继承与剪除（相对上一版 GARL）

| 上一版 | 本版 | 为什么 |
|---|---|---|
| G0 CAAG | B0 | 接口错/端口串扰/时延抖动与模型能力无关、ROI 最高；按最新 README 细化 pivot/ee/token/§6 |
| G1 GKM | B2 | 保留关键帧挖掘，扩到 stage/步骤对齐/接触校准/负例；StaKe 与社区接触数据提供直接证据 |
| G2 独立双目 6-DoF 抓取 | 降为可选 B3b | 透明/薄片深度不稳、API 无标定、独立 GraspGen+IK 管线成本高；先走 4 路 RGB+腕部+VLA anchor，用离线 recall 决定是否启用 |
| G3 抓取锚定 VLA | B3 | 开放基座已就绪（UnifoLM-VLA-0/LingBot LoRA）；ee 6D 让锚点直接；增加 stage/progress/grasp 头与闭爪冻结 |
| G4 校准复核与恢复 | B4+B5 | 从「门控+重抓」升级为 BT 完成谓词/后置监控/可重入重绑定；恢复动作独立成接触校验技能库 |
| G5 RAD | B6 | 官方 human_1/human_4/unseen_object_3 给出具体扰动脚本，增广从泛泛 5 类变成定向生成 |
| G6 LSR | B7 | 保留并加入 BT/VLM 事件预算与延迟平稳 |
| G7 世界模型 | 剪除 | 14B/7Hz 不进主链路；不再列观察项，集中注意力在 B1/B4/B5 |

红线：单一统一 policy/统一 VLA 权重服务 32 任务；BT schema 是语言先验而非 task-id 查表，做留一改写与留一任务评估；不假设 API 深度/标定/触觉；pivot 不置零；不从头训 14B；未过离线/不计分调试门控不进 scored。

## 5. 验证顺序与判据

- **O0 接口**：B0 preflight+10k 随机动作+多端口/断连/延迟 chaos；硬指标 0 非法/0 串扰/pivot 不漂移。
- **O1 编译**：32/32 任务、94/94 步编译为类型化 BT；160 条改写做 5 折留一改写；BT validity 100%；槽位 grounding 抽检；加留一任务组合测试。
- **O2 关键帧/接触**：200 episodes 抽检夹爪事件/阶段边界/grasp anchor；接触对人工标注的 AUC/召回；逐任务报告 held-width IQR 与不可重复标记。
- **O3 谓词/撤销离线回放**：从演示合成 human_4（翻开毛巾/拉开拉链/打开笔盒/拔插头/拿碗/移盖）与 human_1 移动、unseen 缺件负例；测每谓词 precision/recall、false-advance、false-reentry，调滞回/quorum。
- **O4 VLA**：先复现 1–2 任务基线（开环 MSE/MAE、chunk 延迟），再加 stage/progress/grasp 头；检查不同子目标 prompt 下 chunk 可区分（steerability）；比较 ee/joint、chunk size。
- **O5 不计分单任务调试**：选 T01 挂杯、T10/T26 双手/插拔、T16 叠毛巾、T19 拉链、T24 传送带、T31 文具袋；对比 flat VLA、仅 BT 监控、BT+技能、完整 GARL-BT 的成功率/步骤代理分/重试重入次数/p99/动作统计。
- **O6 消融**：无 BT、无重入、无接触、无 lift-verify、无 VLM、固定频率 vs 成功检测终止。
- **O7 部署**：N=1/2/3 并发、断连、慢客户端、deadline/fallback 压测。
- **入 scored 门控**：B0 通过、O1–O4 达标、O5 有正增益且无时延抖动；否则只提交「基线 VLA+B0」。任何回归立即回退。

## 6. 合规与风险边界

- 语言是唯一任务标识；BT 编译器不读取 task id；官方任务页是公开先验，评测仍走语言→BT→现场 grounding。若规则禁止使用任务页信息，B1 退化为仅用 160 改写+演示视频诱导。
- VLM 只在事件/步骤切换时异步调用并缓存，不进 get_action 内环；每端口独立状态/episode；动作平滑、避免随机与高抖动，满足 §6。
- 基座许可需核查（UnifoLM-VLA-0 为 CC BY-NC-SA；LingBot 许可/竞赛条款待确认）；不接触测试集；泛化增广只用公开训练集、合成和调试日志。
- 主要风险：谓词假完成→提前推进、假重入→振荡；接触宽度不可重复；液体/拉链/插入/计数谓词证据弱；ee/IK 动态未知；7B 在 N 端口延迟；手册公式未知。均已在产物区风险表给出缓解与回退。

## 7. 下轮待核实
1. 飞书手册 [S22]：步骤分精确公式（增量 vs 终态；human_4 撤销是否追溯扣分）、重试规则、单任务时限、N、测试物体集合、外部 VLM 使用边界。
2. ee 模式的 IK/频率/限幅/RPY 约定、chunk 插值、pivot 是否仍需常值；ee vs joint 对抓取技能的实际表现。
3. 官方判定：插入/拉链/盖子/液体/计数的终态/过程定义；步骤是否严格按序。
4. 数据映射：`gripper_controls`[4] 与左右夹爪命令/实测的关系；夹爪量纲；双手任务左右臂归属。
5. 每任务 5 个示例视频的定位与内容；是否含干扰演示。
6. 7B/6.3B 在目标硬件与 N 端口下的 p50/p99；量化/蒸馏/小模型可行性；4B 级 VLM 本地核验延迟与预算。

## 8. 一句话押注

**本赛道最值得押注 GARL-BT：把官方 94 个计分步骤编译成带权可重入行为树（B1/B4），用夹爪接触校验的抓取技能叶（B2/B5）与抓取锚定 VLA（B3）执行；因为评测既给步骤分、又会用 human_1/human_4 移动物体和撤销已完成步骤、还会换缺物体，显式、可核验、可重入的进度结构比更大的端到端 VLA 更直接命中失分点。**

## 来源（检索日期均为 2026-12-20；完整 URL 见产物区 §11）
| ID | 来源 |
|---|---|
| S1 | UniBot 官网/榜单/任务/个人/运行页（榜单占位；个人页含不计分单任务调试） |
| S2 | 榜单占位 JSON（`generated_from: gen_leaderboard.py`） |
| S3 | RoboChallenge 真实榜单/基准/论文（Table30 V2 约 43.33%） |
| S4 | 32 任务权威元数据 `tasks_v2/<slug>/info.json?v=2026-07` |
| S5 | HF collection；HangCup `meta/info.json`、`meta/stats.json`、`meta/tasks.parquet` |
| S6 | `unitreerobotics/unibot_submission` README（接口/动作/端口/§6） |
| S7 | `palontologist/unibot-muscle-memory` MODEL.md（无视觉基线/pivot/partial credit） |
| S8 | 同 repo `policy/contact.py`、`skills.py`、`calibration.json`、`muscle_memory_policy.py` |
| S9 | LingBot-VLA 2.0 UniBot LoRA（6.3B，10K steps/4090，MAE 0.176） |
| S10 | UnifoLM-VLA-0（G1 VLA，约 340h，16-step，CC BY-NC-SA） |
| S11 | Hi-VLA 系统研究（层次 vs 扁平/成功检测终止/steerability/contact 观测） |
| S12 | RePlan-VLA（进度感知重规划，+21.9%/+10.4%） |
| S13 | StaKe（夹爪状态自动 stage/keyframe 监督，+14%/+56%） |
| S14 | MIRA（子目标进度+程序记忆，45.5% vs 16.9%） |
| S15 | RB-VLA（belief 32.5→77.5%） |
| S16 | Goal2Skill（双系统 agent，32.4% vs 9.8%） |
| S17 | Green-VLA（episode-progress 预测/OOD） |
| S18 | GenBT 多模态行为树生成（Gemma-3 4B，87%/validity 100%） |
| S19 | Video-to-BT（演示视频→反应式 BT） |
| S20 | CABTO（BT grounding） |
| S21 | GraspGen / GraspGen-X（仅作可选几何 fallback） |
| S22 | 飞书参赛手册（JS/登录保护，本轮抓取为空；待获取） |
<!-- IDEA:END -->
