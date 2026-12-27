<!-- IDEA:START -->
# UniBot 世界挑战赛 · 灵感循环 第 1 轮（PAC-VLA：Plan-Ahead + Comply）

> 检索日期：**2026-12-27**。研究对象：Unitree **UniBot World Challenge / UniBot-V1**（Unitree G1 桌面操作通才模型）。
> 灵感词：**多模态大模型 / 路径规划 / 阻抗控制**。
> 覆盖说明：上一版 `research.md` 是无关的 GFA-FedDHAS 2.4 热管理/因果控制内容，按本轮要求整体覆盖。保留的只是“证据驱动、可证伪假设、消融与接口先行”的研究方法；热管理、因果图、AGV 等内容全部删除。以下是 UniBot 主题下的第 1 轮基线清单。

## 0. 一句话结论

**最值得押注的主线：在单个提交 checkpoint 内做一个“事件触发、共享多模态骨干的规划头 + 显式 6-DoF 空间路径 token + 位置接口下的虚拟导纳执行层”。** 它同时攻击当前榜单最强的三个事实：长程任务子步骤错了就全错（32 任务上整任务指令 0/100、子任务序列 31/100）、纯大模型逐步思考太慢（必须把“慢思考”压成低频/事件触发的内部规划头）、接触任务在位置控制 API 下没有力/力矩可用（只能做虚拟柔顺，不能假装有力闭环）。

---

## 1. 赛题硬约束（先看不能做什么）

### 1.1 规则与指标

官方手册（中/英文）明确规定：

- **单一模型完成全部 32 个任务**；英文写的是“不得为不同任务混用多个模型”，中文写的是“所有任务须基于同一模型完成，不得混合使用多个模型一起进行测试”。模型架构不限（World Model、VLA 等均可）。
- 每个任务 **10 次独立运行**；5 类泛化各出现 **2 次**：位置变化、干扰物、桌面背景、未见物品、人为干扰。
- 单次运行最大 **180 秒**，超时记为失败；按 **32 任务总平均成功率**排序，成功率相同看 **总平均步骤分**，仍相同则更早提交者靠前。
- 评测方远程调用参赛者自行部署的推理服务，不托管模型；存在不计分的**单任务测试通道**（可用于赛前真机消融，但成绩不上榜）。
- 官方接口是单 `policy class`：`metadata`、`get_action(obs)`、`reset()`；必须暴露与评测机器人数量 N 一致的 N 个连续端口（`8765` 起），且不同端口的状态/episode 必须隔离、支持并发。N 以主办方通知为准；TabTabTab 的评测记录是 **8 台并行** [1][2][6]。
- 交互质量会被记录：官方明确提示会结合**每步响应延迟及其波动**、动作统计规律来判断结果可信度 [2]。所以“模型在离线 benchmark 上强但在线推理抖/慢”不是小问题。

### 1.2 API 能看到的与不能看到的

官方 README 的观测目录只有以下 key（只有 `metadata` 中声明的才会传输）[2]：

| 模态 | 可用观测 |
|---|---|
| 图像 | `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`，均为 `[480, 640, 3]` RGB |
| 状态 | 左右臂各 7 关节、左右夹爪各 1、左右 EE pose（base 系，`xyz + rpy` 各 6）、`lower_body` 15、`language` |
| 不可用 | **力/力矩/触觉/电流/阻抗增益、深度图、相机内参/外参/基线、torso pose、d435 pose、waist 单独通道、recomputed_ee_valid、human/object mask** |

动作目录（`joint` 与 `ee` 二选一，不能混用）[2]：

- 共享：`action.left_gripper` `[1]`、`action.right_gripper` `[1]`、`action.pivot` `[7]`；
- `joint`：`action.left_arm` / `action.right_arm` `[7]`；
- `ee`：`action.left_ee_pose_gripper_base` / `action.right_ee_pose_gripper_base` `[6]`；
- `meta.token` 必须在每次 `get_action` 中回传。

关键工程约束：

1. `action_chunk_size = T_a` 是 `metadata` 中的**固定整数**；`get_action` 返回 `(T_a, ...)`。评测器从索引 0 顺序执行整块，**执行完整个 chunk 才会再次调用** `get_action`。不能声明 25 步却中途只执行前 10 步；想早重规划只能减小固定 `T_a` 或把后续动作做成安全的保持/减速轨迹 [2]。
2. 观测只包含评测方声明的子集；训练数据里有、评测接口没有的字段（torso、d435、torso 系 EE、waist 等）在训练时必须删掉或只能作为离线辅助，**否则 train/eval schema 不一致**。
3. 没有力矩/力/阻抗增益通道：**无法下发真实阻抗控制**，只能在位置目标层做“虚拟导纳/柔顺整形”。后文把它明确降级为位置柔顺层。

### 1.3 数据事实与坑

- HF collection 有 **32 个任务 repo**，LeRobot v3.0，Apache-2.0；每个任务一个 repo [5]。
- 官网标称 **32 个任务、32,000 episodes、169 小时**；TabTabTab 记录最终训练数据为 **18.3M frames、约 667 GB 视频**；Kinetic Blocks 统计 **33,276 episodes** [1][6][7]。数字口径不完全一致，工程上应以“实际下载的 repo 清单/帧数”为准，不能只信宣传总量。
- 相机均为 **480×640×3、30 fps**；数据集有 4 路：**rectified head stereo 左右 + wrist color 左右**。动作/状态有左右臂 7、夹爪 1、lower_body 15、腿 6×2、EE pose（base/torso 两套）、torso、d435、waist、`recomputed_ee_valid`、以及超出评测动作目录的 `gripper_controls` 等 [5]。
- **相机 key 与评测 key 不同**：数据集是 `head_stereo_left/right`、`wrist_left/right`；评测接口是 `cam_left_high/cam_right_high`、`cam_left_wrist/cam_right_wrist`。需要显式映射并验证左右/颜色/FOV；不能假设评测相机与训练采集机完全一致（TabTabTab 明确记录：换了一套相机后 policy 几乎不可用，之后才换回正确相机）[2][5][6]。
- **任务展示名 ≠ HF repo 名**：例如官网详情页写 `Open Pill Bottle` / `Clear Plates` / `Store Racket`，HF collection 对应可能是 `PourOutMedicine` / `ArrangePlates` / `StorePaddle`；`Place Photo Frames` 对应 `PlacePhotoFrame`，`Pick Out Battery` 对应 `PickOutBatteries`。必须维护 `task_id -> repo -> language prompt` 的核对表，否则子任务标签/指令会串任务 [4][5]。
- 数据中 `recomputed_ee_valid` 提示 EE 位姿有无效帧；EE 监督必须过滤/插值，不能把 `valid=0` 当训练目标 [5]。
- **仿真数据不自动迁移**：TabTabTab 的 ColorArrangement 仿真里混入 sim replay 把仿真成功率抬到约 80%，但收益没有迁移到真机；最终 32 任务训练只用了真实演示 [6]。所以本地仿真只能做接口/崩溃/吞吐测试，不能替代真机闭环评估。

---

## 2. 当前榜单与头部方案说明了什么

截至 **2026-12-27** 抓取的官网排行榜（动态页面；详情视频仍是占位内容，榜单可能更新）[3]：

| 排名 | 模型/用户 | 官网详情模型名 | 成功率 | 步骤分 |
|---:|---|---|---:|---:|
| 1 | MolmoAct / DexHacker | MolmoAct2 | **29.7%** | **39.0** |
| 2 | WALLOSS / Generalist Robotics | WALL-OSS-0.5 | 28.5% | 38.9 |
| 3 | DreamZero / World Model Lab | DreamZero | 27.9% | 37.9 |
| 4 | spirit / VLAGO | Spirit-v1.5 | 25.9% | 34.4 |
| 5 | DM / Embodied AI Institute | DM0 | 23.5% | 31.7 |
| 6 | PI / RoboReasoner | PI-0.5 | 22.8% | 30.6 |
| 7 | GigaBrain / xembody | GigaBrain-0 | 22.6% | 29.5 |
| 8 | gr00t / Humanoid Dynamics | GR00T N1.5 | 20.5% | 28.1 |

解读：

1. **天花板远未到顶**：榜首也只有 29.7% 全任务成功率，第 8 名 20.5%。任务集明显在“泛化 + 长程 + 接触”上留下大量空间。
2. **头部清一色是端到端 VLA/WAM**，没有“LLM 逐步规划”单独取胜：MolmoAct2 是 Molmo2-ER 具身推理 VLM + flow-matching 动作专家 + 可选自适应深度 token；DreamZero 是 14B 视频扩散骨干联合预测未来视频与动作；Spirit-v1.5 是 Qwen3-VL-4B + DiT 动作头；DM0 是约 2.4B 的具身原生 VLA；WALL-OSS 使用原生 VLA 预训练路线 [8][9][10][11][12]。这解释了为什么“多模态大模型”灵感必须落到**低成本、可闭环的内部规划**，而不是每步调用一个外部大模型。
3. **前两名只差 1.2 个百分点、前三只差 1.8 个百分点**：单靠换 backbone 很难稳定拉开差距；更可能的机会在**任务分解/空间路径/接触执行/评测工程**这些能叠加在所有 backbone 上的层。
4. **榜单第 2 是 WALL-OSS-0.5，不是更新的 1.0**：1.0 官方在 2026-11 发布并自报 312 项零样本 55.1% 等成绩，但旗舰开放程度/能否直接作为提交底模需要单独核对；不要把自报 benchmark 当成 UniBot 结果 [9]。
5. **TabTabTab 的 31.6% / 52.1 与榜单不可直接横比**：博客自报 2026-10-23 评测日“平均任务进度 52.1、总体成功率 31.6%”，但官网 2026-12-27 榜单前 8 名里没有该名称，且官网详情/runs 仍占位。其模型是最新 FLUX WAM + Qwen3.5-9B LoRA orchestrator 的组合，可能有不同提交/汇总口径 [3][6]。它只能作为**工程证据与失败模式来源**，不能当成本轮已证实的排名基线。

---

## 3. 从证据得到的失败结构

### 3.1 长程任务：子任务接口是最大已知杠杆，但“自动规划”还远未解决

TabTabTab 在 32 任务的 ColorArrangement 仿真上做了同训练步数、同 batch、同学习率的对比 [6]：

| 训练任务数 | 整任务 prompt | 子任务 prompt |
|---|---|---|
| 32 | 进度 0.19，**0/100 成功**（130k steps） | 进度 **0.76**，**31/100 成功**（130k steps） |
| 10 | 进度 0.76，53/109 成功（130k steps） | 进度 0.60，16/99 成功（90k steps） |

关键 caveat 来自附录 D：**子任务实验由脚本喂给正确子任务序列**，不是模型自己规划；10-task 对比的两个 checkpoint 也不同步。所以它证明的是“把当前步骤说清楚”的巨大价值，而不是“模型已经会自主拆解 32 个任务”。后续真正需要解决的是：

- 自动选对下一个子任务（博客的 Qwen3.5-9B LoRA orchestrator 在 held-out 上选步准确率 93.7%，但是独立模型/外挂）[6]；
- 自动判断当前子任务**何时完成**（早期版本只有 17% 的时候能及时切换，机器人会在完成姿态停超过一分钟；最终版提升到 90%）[6]；
- 步骤表示要跨任务共享（reach/grasp/lift/insert/release 等），否则 32 个任务会把语言条件打散。

### 3.2 慢思考与在线时延的矛盾

TabTabTab 明确说他们试过 agentic LLM 路线：LLM 的理解和泛化“非常 impressive”，但**思考时间太长，无法在三分钟限制内让真机完成任务** [6]。同时他们用一个小得多的 Qwen3.5-9B LoRA orchestrator，每 16 个控制 tick（约 0.5 秒）看一次相机，最终能跑 8 台真机；服务端每台 3 张 H20（2 张 policy + 1 张 orchestrator），单次 policy call 约 1 秒。这给出设计约束：

- 不能每一步都让大模型写长文本/做复杂推理；规划要**低频、事件触发、输出短/隐式 token**；
- 规划器与执行层必须解耦成快慢两级，但若能放在**同一个 checkpoint/共享骨干**里更符合规则风险最小化；
- 完成检测要高频（每个 chunk/每 0.5 秒），不能等规划器想完。

### 3.3 接触任务：没有力/力矩，真实的阻抗控制不可用

任务集里 `Unlock`、`PlugInEthernet`、`DisconnectEthernet`、`PlugCharger`、`SyringeWaterTransfer`、`ZipUp`、`StackBowls`、`FoldTowel` 等包含插入、转动、夹持/滑动、柔性物体。头部成功率只有 ~20–30%，而 API 只给位置目标 [1][2][3]。因此：

- 不能做 `τ = J^T(K e - D \dot{x})` 的真实力闭环，因为没有力测量/力矩指令；
- 能做的是**位置指令级虚拟柔顺**：根据“命令位置 vs 实测 EE”“夹爪命令 vs 夹爪实测”“视觉相对运动/滑移”“规划器给出的接触阶段”来调整目标的速度、刚度感与搜索轨迹；
- 必须把“虚拟导纳/柔顺”与“真实阻抗控制”区分开，不能宣称达到力控制的安全保证。

### 3.4 泛化与干扰：五类评测里两类是“视觉/语义分布外”，两类是“动态异常”

位置/干扰物/背景/未见物品对应 OOD 视觉与空间；人为干扰对应在线异常。TabTabTab 记录机器人换相机 FOV 后几乎不可用、真实道具尺寸差异会影响 OrganizeBookshelf，以及实机存在夹爪不跟随命令的硬件异常（他们 live monitor 发现后让 Unitree 修复重跑）[6]。这提示：

- 视觉编码器/输入分辨率/相机映射的鲁棒性非常关键；
- 需要一个显式的“异常/完成”检测和恢复回路，而不是纯开环执行；
- 8 台并发时的监控/日志是成绩的一部分（发现硬件故障、重新跑）。

### 3.5 动作 chunk 与接口工程

- TabTabTab 发现 Pi0.5 最好只执行预测 25 步中的 10–16 步，UniFoLM-VLA 则执行全部 25 步；但这是他们自己的执行器，**官方 API 强制整块执行** [2][6]。因此官方提交必须把 `T_a` 当作超参数，在“闭环反应速度”和“推理调用频率”之间取平衡。
- 官方会记录延迟波动和动作统计规律；动作抖动/反转（博客实测 policy 方向反转 61–69%，而人类演示 <1%，真机有 4-tap 平滑滤波器才显得平滑）可能影响可信度与真机表现 [2][6]。输出端需要显式的运动学限幅/平滑，而不是把模型原始高频抖动直接送出去。

---

## 4. 三个灵感词的落地方式

### 4.1 多模态大模型 → 不是“外挂一个慢 LLM”，而是统一模型内的低频/事件触发规划头

**做法**：在共享多模态骨干输出的视觉-语言-状态表征上，加一个轻量规划头，输出：

- 当前子任务/下一子任务的**技能 token**（共享技能本体，如 approach / grasp / lift / transport / insert / rotate / pour / release / verify，而不是 32 个任务 ID）；
- 目标物体/区域的空间 grounding 向量（对图像 patch 的注意力/热图）；
- 进度 `p ∈ [0,1]`、接触阶段 `c ∈ {free, near, contact, stuck}`、异常分数 `a`；
- 未来 1–2 秒的左右手**路径 waypoint 序列**（见 4.2）。

**与现有方案差异**：

- 相比 MolmoAct2/WALL-OSS 的隐式动作推理：显式把“现在属于哪个技能、是否完成、是否接触”监督出来，且用自动阶段标签提供密集监督；
- 相比 TabTabTab 的外挂 Qwen3.5-9B orchestrator：优先做**同一 checkpoint 内的 latent planner head**，不生成自由文本，不引入第二个独立模型；若先用外挂方案快速验证，必须先向主办方确认“单一模型”解释；
- 相比固定任务脚本：测试时只看图像/语言/状态，不使用 task ID；事件触发更新，允许在未见物体/干扰下重规划。

**关键训练信号**：32 个任务 × 每个任务 2–6 个阶段，共享技能词表；从演示自动抽阶段边界（夹爪开合事件、EE 速度/高度变化、物体运动起点/终点），再用 VLM 抽关键帧描述或人工抽检少量样本。由于只有 32 个任务，人工校验每个任务 10–20 条即可得到可用的种子标签。

### 4.2 路径规划 → 预测 6-DoF EE 路径 token，再做轻量几何约束，而不是假设有完整 3D 点云

**做法**：路径头以共享视觉/状态表示为条件，以当前左右 EE 位姿为参考，预测未来 `H_w` 个 waypoint 的**相对 6-DoF 位姿**（或 base 系位姿，训练时可切换）；每个 waypoint 带置信度。动作专家以路径 token 为条件输出动作 chunk。

- 监督直接从演示的 `left/right_ee_pose_gripper_base` 取（过滤 `recomputed_ee_valid`），不需要额外人工标注；未来 1–2 秒路径在 5 Hz 采样即可。
- 推理时路径头输出的是**先验/软条件**，不是硬约束；动作专家可以偏离路径以应对接触/视觉反馈。
- 基础版本不依赖相机内参或深度：用图像空间的空间 token + EE 相对坐标；若有可靠 stereo/离线标定，再把路径投影到 2.5D/3D 做碰撞/可达性检查（桌面高度、工作空间、左右手避碰）。
- 路径平滑/限幅：限制每段位移、速度、加速度和 jerk，避免路径 token 跳变导致真机抖动。

**为什么算新东西**：MolmoAct2 的 spatial trace/depth token 证明了显式空间推理有用；但它的深度是粗粒度 10×10 token，且偏向图像空间。本方案把“路径”做成**带时间、带双手机械臂 6-DoF 的显式航点序列**，并与接触相位/柔顺层共享，更贴近 UniBot 的 32 个桌面任务和 bimanual 需求。重点不是声称“会做通用 3D 路径规划”，而是把**演示里已有的几何轨迹**压缩成可迁移的路径先验，再用轻量约束提高位置/干扰/背景泛化。

### 4.3 阻抗控制 → 降级为“位置接口的虚拟导纳/柔顺层”，只在接触段启用

**做法**：在动作专家输出目标 `x_ref` 之后，用当前实测 EE `x_t`、夹爪实测/命令差、视觉滑移/停滞以及规划器接触阶段，计算一个**柔顺因子**，对目标做有界修正：

- 自由空间：接近原始目标（高刚度感），不拖慢；
- 预接触/接触：让目标向实测位置靠拢（降低有效刚度），限制接近速度和姿态变化率；
- 停滞/滑移：垂直插入轴方向放宽（各向异性柔顺），必要时做小幅螺旋/点动搜索；夹爪方向限制闭合速度并重新评估；
- 卡死/异常：触发重规划/回退，而不是继续加大位置误差。

**形式化直觉**（不是力控）：

```text
x_cmd = x_ref + Λ_t (x_t - x_ref) = (1 - Λ_t) x_ref + Λ_t x_t
Λ_t = R_t diag(λ_parallel, λ_lateral, λ_lateral) R_t^T
λ ∈ [0, λ_max], 由接触/停滞置信度门控
```

`x_ref - x_t` 只是“命令-实测残差”，不是力；通过它向目标靠近可限制位置指令继续挤压未知障碍。`Λ_t` 越接近 1 越柔顺。**必须显式写明这不是基于力传感器的阻抗控制**，只是一种利用位置残差/视觉接触线索的柔顺策略。

**优先任务**：Unlock（转动钥匙）、PlugInEthernet/PlugCharger（插入）、SyringeWaterTransfer（推拉/液体）、ZipUp（夹持+拉链）、FoldTowel/StackBowls（接触/放置）。这些任务单靠上面“路径规划”不一定解决，柔顺层有独立价值；但必须用单任务测试通道做真机消融，不能只靠离线指标。

---

## 5. 本轮创新点清单（保留 / 深化 / 修剪）

> 说明：旧版的 GFA-FedDHAS 清单与本赛题无关，已整体废弃。以下是 UniBot 主题下新建的清单；用“保留—深化—修剪”标记后续轮次的演化方向。每个条目按用户要求给出：动机、差异、可行性、资源、步骤、风险。

### I1（核心，保留并深化）PAC-Plan：单模型内的事件触发多模态规划头

- **动机**：32 任务整任务 prompt 0/100 成功 vs 子任务 31/100（虽有 oracle 序列 caveat）；自动选步 93.7% 但独立 LLM 外挂太慢；完成检测从 17%→90% 证明 verifier 决定长程成败 [6]。
- **与现有差异**：不是每步调用外部 9B LLM 生成文本；在共享 VLM 表征上接轻量 latent skill/progress/contact 头；技能词表跨 32 任务共享；只看图像+语言+状态，不看 task ID；事件触发（技能完成、异常、置信度低）更新规划，否则复用缓存计划，降低抖动与延迟。
- **技术可行性**：中高。共享主干 + 小头；32 个任务可人工抽检种子标签；阶段自动分割可行；但“完成检测”标签噪声是最大不确定项。
- **资源**：真实演示 667 GB、自动阶段标签流水线、8×H100/A100 级训练（可先 LoRA/heads 后全量）；推理时规划头开销远小于主干。
- **落地步骤**：
  1. 建 9–12 个共享技能词表与 32 任务阶段 schema；
  2. 用夹爪开合、EE 速度/高度、物体运动自动分段，人工抽检 32×10–20 条，测准确率；
  3. 在 VLM 特征上训练当前/下一技能分类、进度回归/BCE、完成检测、异常检测；
  4. 先冻结主干训练头，再 LoRA 联合微调；用事件触发/固定周期两种策略对比；
  5. 失败触发时最多重试 1–2 次，避免在 180 秒内死循环。
- **主要风险**：标签噪声导致 planner 与 action expert 冲突；规划错误会把动作专家带偏。缓解：动作专家始终同时看原始指令与当前观测；低置信度时保持上一技能；verifier 与 planner 分开训练/不同时更新；用置信度门控和超时回退。

### I2（核心，保留并深化）PAC-Path：6-DoF EE 路径 token + 轻量 2.5D 几何校验

- **动机**：路径规划灵感；MolmoAct2 以 spatial/depth token 排名第 1，说明显式空间中间表征有效；位置/干扰物/背景/双臂避碰都需要空间先验；但官方 API 没有标定/深度，不能假设有完整 3D 点云 [2][3][8]。
- **与现有差异**：从演示直接学**未来 1–2 秒的双手 EE 航点序列**（时间+6-DoF+置信度），而不是只生成图像空间轨迹；航点作为动作专家的软条件，可被接触反馈覆盖；可选地用 stereo/离线标定做可达性与桌面/障碍约束，但基础版本不依赖。
- **技术可行性**：中高。标签来自演示 EE pose，几乎零额外标注；需要处理无效 EE 帧/遮挡；路径评价需要闭环验证。
- **资源**：演示 EE 轨迹；路径头训练（可与 I1 共享主干）；可选 stereo 深度模型/标定；推理开销小。
- **落地步骤**：
  1. 从每个 episode 抽 5–10 Hz 的左右 EE 位姿，过滤 invalid，构造相对当前 EE 的航点标签；
  2. 路径头输出 `(H_w, 6 × 2 hands + confidence)`，损失用位置/旋转测地距离 + 平滑项；无效帧 mask；
  3. 推理加 workspace/桌面高度/最大速度与 jerk 限制；若 stereo 可靠，加入障碍 cost（不通过则关闭）；
  4. 把路径 token 通过 cross-attention 注入动作专家，比较“无路径 / 图像路径 / 6-DoF 路径 / 路径+几何约束”；
  5. 只在路径置信度高时强约束前若干步；否则退化为动作专家自回归目标。
- **主要风险**：路径监督只覆盖成功演示，遇到干扰物/新物体可能给出不可行路径；没有标定时硬做 3D 碰撞检查会引入错误。缓解：软条件、置信度、仅用图像/EE 相对路径、几何检查可关闭；从真实单任务测试中看无效/碰撞案例。

### I3（核心，保留但明确降级）PAC-Comply：位置接口下的虚拟导纳柔顺层

- **动机**：任务包含插拔、转动、拉动、柔性物体；API 无力/力矩；头部成功率仅 ~30% [1][2][3]。真实阻抗控制不可实现，但位置指令层的柔顺可能减少卡死/过冲。
- **与现有差异**：不依赖力传感器；不是把动作放大；用命令-实测残差、夹爪 stall、视觉 slip、contact phase 做各向异性柔顺；在自由空间关闭，接触段才启用；与路径/规划头共享相位信号。
- **技术可行性**：中。作为推理 wrapper 不需重训即可初测；但接触标签无 ground truth，阈值需真机校准，效果不确定。
- **资源**：现有 667 GB 数据用于离线统计；推理只需少量计算；单任务通道做真机测试（contact 子集）。
- **落地步骤**：
  1. 从数据统计自由空间 EE 跟踪误差/速度基线，设保守阈值；
  2. 实现 `Λ_t`、速度/加速度限幅、可选的沿插入轴小螺旋搜索；
  3. 先在 6 个接触任务上做单任务通道测试（有/无柔顺），记录成功率、步骤分、stuck 时间、滑移/掉落；
  4. 若正向，再接入规划器 contact 阶段；若负向，降级为只做动作平滑/安全限幅。
- **主要风险**：无真实力反馈，无法保证接触力上限；“残差=接触”会误判正常控制滞后；柔顺可能让自由运动变慢。缓解：仅在规划 contact/stall 高置信时启用；λ 上限受限；可按任务子集学习不同的各向异性方向；必要时只保留限速/限 jerk。

### I4（高价值，保留）PAC-Verify：完成/异常验证与人为干扰恢复

- **动机**：5 类泛化中人为干扰是动态 OOD；官方按成功率和步骤分双指标；长程错误累积；TabTabTab 完成检测是最大瓶颈（17%→90%）[1][6]。
- **与现有差异**：在规划头之外接一个轻量 verifier（可高频），预测当前技能是否完成、是否异常（掉落、卡住、遮挡、夹爪不跟随、第三人手进入），触发重规划/暂停/回退；把部分进度分数当作在线信号而非只看终局。
- **技术可行性**：中高；可用演示的阶段边界监督完成；异常无标签，可用时间预测误差/视觉变化/夹爪命令差自监督；真机调阈值。
- **资源**：小头+视频缓冲；无额外数据标注；需要本地仿真/真机扰动测试。
- **步骤**：定义 6–8 类事件；训练完成检测和动作/视觉预测误差；设计恢复动作（hold/retreat/re-grasp/replan）；单任务通道模拟人类遮挡/移动物体；消融 verifier。
- **风险**：误报导致频繁暂停/超时；恢复策略可能造成二次碰撞。缓解：高置信阈值、时间预算、每 episode 重试次数上限、异常时优先安全撤退。

### I5（底座，保留）PAC-Data：对齐评测 schema 的真实数据配方

- **动机**：任务/相机命名不一致、无用力/无 torso/d435 观测、归一化错误会静默失败、仿真不迁移、小任务容易被大任务淹没 [2][5][6]。
- **做法**：只保留评测可用输入（4 相机 + 臂/夹爪/EE/lower_body/language）；显式相机/任务名映射；全局统计归一化并记录每个维度的分布；`recomputed_ee_valid` 过滤；32 任务按数据量平方根采样（借鉴 32-task FLUX 配方）；真实演练为主，色彩/位置/背景增强；动作/多模态输入增广在真实帧上做；闭环选 checkpoint。
- **可行性**：高，立刻可做。
- **资源**：667 GB、AV1 解码、1–2 TB 存储、数据并行训练。
- **风险**：增强不真实/相机 FOV 差异；需要保留 held-out episodes 与视觉压力测试。

### I6（工程底座，保留）PAC-Serve：固定 chunk 的时延/吞吐与 8 路隔离

- **动机**：官方固定整块执行、记录延迟与动作规律、要求 N 个端口并发且状态隔离 [2]；真机评测 8 台并行、4 小时，单次调用约 1 秒的记录说明网络/并发是成绩因素 [6]。
- **做法**：在 metadata 中预先选 `T_a`；离线测 1/8 并发 p50/p95/p99；`T_a / 30Hz` 覆盖推理延迟并留余量；缓存规划结果，避免每个 chunk 都做重的规划；共享无状态模型 + 每端口独立 episode state；请求队列/批处理；监控 p99 与动作反转率；本地 `run_server.py`/`run_client.py` 全流程验证。
- **可行性**：高。
- **资源**：8 个端口服务（可一机多卡/多机），可按 TabTabTab 的 24×H20 作为上限参考，但优先降低模型/规划头开销；需在评测网络环境压测。
- **风险**：共享后端阻塞、GPU 显存/吞吐不足、端口状态串扰；缓解：每端口独立状态字典 + 锁/队列、连续批处理或每 1–2 台一卡、p99 监控、超时保护。

### 7. 修剪掉的方向（明确不做）

| 修剪项 | 原因 |
|---|---|
| 每步调用独立超大 LLM/多模型 ensemble 或按任务选模型 | 官方“单一模型/不得混用”规则风险；TabTabTab 的 LLM agent 太慢；8 路并发成本高 [1][6] |
| 真实力矩/阻抗控制 | API 无力/力矩/电流/阻抗增益观测；只能做位置柔顺（I3）[2] |
| 依赖测试时相机内参/外参/深度的硬 3D 路径规划 | 评测只给 RGB；数据集双目虽 rectified，但接口未承诺标定/一致性；作为可选增强，不作为主路径 [2][5] |
| 大规模仿真数据/RL 作为主训练 | 博客实测 sim replay 收益未迁移到真机；最终用真实数据 [6] |
| 按任务 ID 的 per-task head、硬编码任务脚本 | 违反通才精神/泛化目标；测试指令可能改写、物体可能未见；子任务标签可以共享技能词表 |
| 用 validation loss / open-loop 误差选 checkpoint | 博客明确说验证损失/开环不可预测闭环成功；用真机闭环/单任务测试 [6] |
| 14B 视频世界模型做在线逐步 rollout | 计算/时延高，榜单第 3 的 DreamZero 也未见对 VLA 的绝对优势；不作为主推理路径 [3][10] |

---

## 6. 可证伪假设与淘汰线（本轮先写死，避免自嗨）

1. **H1（规划头）**：在 32 任务训练、无 oracle 子任务序列的设定下，相比“只有整任务语言条件”的同一 baseline，闭环成功率/步骤分提升；在 ColorArrangement 100-episode 闭环上目标至少 +10 个百分点（能否达到 10 分可由博客的统计功效作为参照：17% flip rate 下 100 episodes 只能可信分辨约 11.5 分差异）[6]。同时完成检测 F1 应显著高于固定步数/规则基线。若规划头在 100-episode 上没有 +10 分，或完成检测不稳定，降级为“仅用动作专家的直接条件”。
2. **H2（路径 token）**：路径条件在**未见位置/干扰物/双臂避碰**子集上优于无路径控制；若只在训练分布内提升、OOD 不提升，则路径头可能只是记忆，应剪掉或缩小 horizon。
3. **H3（虚拟柔顺）**：在预注册的接触任务子集上，柔顺层提升成功率/步骤分或显著降低 stuck 时间，且不使自由空间任务变慢/超时；若只对 1 个任务有效，需做跨任务验证后再保留。
4. **H4（在线性）**：8 并发下 p99 推理延迟必须低于 `T_a / 30Hz` 的安全预算（默认目标 p99 ≤ 350–400 ms；若选 `T_a=16`，执行窗口约 0.53 s），且动作方向反转率/抖动不超过人类演示/真机平滑后可接受范围。达不到就降 `T_a` 或蒸馏/量化/缓存，不能用“离线好”掩盖在线抖动。

---

## 7. 本轮最大风险与一句话押注

**最大风险**：规划器/路径头的监督来自成功演示，且无真实力反馈；它们可能在分布内看起来很好，却在未见物体、粘连/卡死、人类干扰时给错子任务/路径，而柔顺层又把错误掩盖成“慢慢卡住”，最终 180 秒内既拿不到成功率也拿不到步骤分。必须用事件触发的 verifier、单任务真机测试和严格的剪枝线控制。

**本轮最值得押注的一句话**：

> **押注“共享多模态主干的单模型事件触发规划 + 6-DoF EE 路径 token + 位置接口虚拟柔顺”这一条主线：它把多模态大模型放在低频/事件触发的规划位置，用显式空间路径连接规划与动作，并把“阻抗控制”诚实降级为无力的位置柔顺层；这是同时对准长程、OOD 空间泛化和接触执行三个失分点、且能在 UniBot 现有 API 上真正落地的组合。**

---

## 8. 来源与检索日期

所有链接检索日期：**2026-12-27**（UTC）；飞书页面通过 Jina Reader 抓取正文，动态榜单与页面以当日快照为准。

1. 官方参赛手册（中文）：[Feishu](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)；英文：[Feishu](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)
2. 官方提交接口与评测交互说明：[GitHub README](https://github.com/unitreerobotics/unibot_submission/blob/main/README.md)（raw：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md）
3. 官方排行榜：[Leaderboard](https://unibot.unitree.com/leaderboard.html)（2026-12-27 快照）；详情页：[MolmoAct2 / DexHacker](https://unibot.unitree.com/details.html?model=MolmoAct2&user=DexHacker)
4. 官方任务详情（32 个任务名）：[UniBot-V1 Challenge Tasks](https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg)；挑战页：[Challenges](https://unibot.unitree.com/challenges.html)
5. 数据集：[HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)；样例卡片：[G1_Dex1_HangCup](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)；数据集说明（AV1、相机/状态/动作字段）：[README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/README.md)
6. TabTabTab，*The Unibot Challenge: from no robot to eight robots in China in thirteen weeks*，2026-12-18：[blog](https://tabtabtab.ai/blog/unibot-challenge)
7. Kinetic Blocks，*UniBot-V1 Challenge Dataset*：[open-data page](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)
8. MolmoAct2（Ai2）：[blog](https://allenai.org/blog/molmoact2)、[paper](https://arxiv.org/abs/2605.02881)、[GitHub](https://github.com/allenai/molmoact2)
9. WALL-OSS：官方博客 [WALL-OSS-1.0](https://x2robot.com/blogs/wall-oss-1)（2026-11；注意榜单为 WALL-OSS-0.5）
10. DreamZero：[project](https://dreamzero0.github.io/)、[paper](https://arxiv.org/abs/2602.15922)、[GitHub](https://github.com/dreamzero0/dreamzero)
11. Spirit-v1.5：[GitHub](https://github.com/Spirit-AI-Team/spirit-v1.5)、[HF](https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5)
12. DM0：[arXiv](https://arxiv.org/abs/2602.14974)、[GitHub](https://github.com/Dexmal/dexbotic)
13. GigaBrain-0：[arXiv](https://arxiv.org/abs/2510.19430)、[project](https://gigabrain0.github.io/)
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PAC-VLA 产物：单 checkpoint 的 Plan-Ahead + Comply 执行蓝图

> 对应 IDEA 区的 PAC-Plan / PAC-Path / PAC-Comply / PAC-Verify / PAC-Data / PAC-Serve。检索日期：**2026-12-27**；规则、接口、数据集和榜单依据沿用 IDEA 区来源 [1]–[13]。
> 本文中的数值阈值、训练资源和延迟预算均是**待实测的工程初值/目标**，除官方规则和接口事实外不作为已证实结论。

## 0. 交付目标与边界

- 一个提交 checkpoint（一个 `policy class`），在 **ee** 动作空间同时输出左右 EE 目标、双夹爪和 `pivot[7]`，覆盖全部 32 个任务。
- 训练只用真实演示和评测可获得的输入；**不使用 task ID**、不使用测试时外挂模型、不假设有力/力矩/深度/相机标定。
- 第一版只做三件事：**隐式技能规划头、6-DoF EE 路径 token、位置指令层虚拟柔顺**。每项都可独立关闭做消融。
- 不合格项的退出规则预先固定：规划头无闭环增益 → 退回整任务语言条件；路径在 OOD 无增益 → 删减或移除；柔顺无接触任务增益 → 只保留限速/平滑。

## 1. 整体架构

```text
obs (4 RGB + arm/gripper/EE/lower_body + language)
        │  （仅 metadata 声明的 key）
        ▼
共享多模态骨干 E  ──►  z_t
        │              ├─► PlanHead: 技能 token / 进度 / 接触阶段 / 异常
        │              ├─► PathHead: 左右手未来 6-DoF 相对航点 + 置信度
        │              └─► ActionExpert: flow matching 生成 T_a 步动作
        │                              │
        │                              ▼
        │                    x_ref (EE target, gripper, pivot)
        │                              │
        │                    ComplyLayer: 位置残差虚拟导纳
        │                              │
        │                    SafetyFilter: 限幅/限速/限 jerk/NaN 保护
        ▼                              ▼
                    evaluator 需要的动作键（T_a, ...; meta.token）
```

### 1.1 checkpoint 组成

| 模块 | 输入 | 输出 | 频率 |
|---|---|---|---|
| 共享骨干 `E` | 4 路 RGB、语言、状态历史 | 多模态表征 `z_t` | 每次 `get_action` |
| `PlanHead` | `z_t`、上一计划 | 10 类技能 logits、下一技能 logits、进度 `p`、4 类接触状态、完成/异常 logits | 每次调用；事件触发更新缓存技能 |
| `PathHead` | `z_t`、当前技能、当前左右 EE | `H_w=8` 个 5Hz 未来相对航点（左右各 6-DoF + 置信度） | 每次调用 |
| `ActionExpert` | `z_t`、当前技能/接触/路径、观测状态 | `(T_a, 左右 EE 目标, 双夹爪, pivot)` | 每次调用，4 步 Euler 起测 |
| `ComplyLayer` | `x_ref`、实测 EE/夹爪、接触阶段、路径方向 | 调整后的安全目标 | 每个 chunk |
| `SafetyFilter` | 上述目标 | 可执行、连续的 API 目标 | 每个 chunk |

- 初始 `T_a=16`（按数据 30 fps 假设约 0.533 秒执行窗；实际执行频率由评测器决定，上线前实测）。
- 共享骨干的候选底模是榜单第一的 MolmoAct2 路线或其可获得的开放权重；若权重/许可不适合，则换成 Spirit-v1.5/DM0 等带 flow-matching 动作头的 VLA。**本文不假设任何底模已拿到或已授权**，接口完全模型无关。
- 规划头不是外挂 LLM：它只输出短向量/类别/logit，不生成自由文本；动作专家始终同时看原始语言与观测，规划错误不会单独决定动作。

## 2. 观测/动作契约（与官方 README 对齐）

### 2.1 `metadata` 初始版本

```python
import os

class PACVLAPolicy:
    def __init__(self, model):
        self._token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.model = model
        self.reset()

    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.images.cam_left_high":   [-1, 0],
                "observation.images.cam_right_high":  [-1, 0],
                "observation.images.cam_left_wrist":  [-1, 0],
                "observation.images.cam_right_wrist": [-1, 0],
                "observation.state.left_arm":         [-4, -2, 0],
                "observation.state.right_arm":        [-4, -2, 0],
                "observation.state.left_gripper":     [-4, -2, 0],
                "observation.state.right_gripper":    [-4, -2, 0],
                "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
                "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.lower_body":       [0],
                "observation.language":               [0],
            },
            "image_resize": {
                "observation.images.cam_left_high":   [240, 320],
                "observation.images.cam_right_high":  [240, 320],
                "observation.images.cam_left_wrist":  [240, 320],
                "observation.images.cam_right_wrist": [240, 320],
            },
            "action_chunk_size": 16,
            "token": self._token,
        }
```

- 图像分辨率可改为原生 `[480, 640]`；这是吞吐/精度消融项，不能默认缩小。
- `reset()` 必须清零：计划缓存、当前技能/接触状态、历史缓冲、柔顺残差、限速上一帧、重试计数、`episode_step`、异常计数。
- `get_action()` 每个返回键都必须带 `(T_a, ...)`，`meta.token` 是标量 `str`，不携带时间轴。

### 2.2 返回动作的精确形状

```python
def _pack_actions(self, T, ee_left, ee_right, grip_left, grip_right, pivot):
    # ee_*: (T, 6) = xyz(3)+rpy(3), 与 API 的 base frame 约定一致
    return {
        "meta.token": self._token,
        "action.left_gripper":  grip_left.astype("float32"),    # (T, 1)
        "action.right_gripper": grip_right.astype("float32"),   # (T, 1)
        "action.pivot":         pivot.astype("float32"),        # (T, 7)
        "action.left_ee_pose_gripper_base":  ee_left.astype("float32"),   # (T, 6)
        "action.right_ee_pose_gripper_base": ee_right.astype("float32"),  # (T, 6)
    }
```

- 绝不返回 `joint` 键与 `ee` 键混合；绝不省略 `pivot` 或 `meta.token`。
- `action.pivot` 由训练数据 `action.pivot` 监督并预测；在使用前必须核查其数值分布，不能默认全零。
- 夹爪沿用数据约定（README 标 Dex1：5.5 开 → 0.0 闭）；训练/推理都保持同一约定，不擅自反号。

## 3. 数据集到评测输入的映射与审计

### 3.1 精确键映射

| 评测观测/动作 | 训练数据来源 | 说明 |
|---|---|---|
| `cam_left_high` / `cam_right_high` | `observation.images.head_stereo_left` / `head_stereo_right` | rectified head stereo → 两路 high 视角；上线前核验左右/颜色/FOV |
| `cam_left_wrist` / `cam_right_wrist` | `observation.images.wrist_left` / `wrist_right` | 腕部彩色相机 |
| `state.left_arm` / `right_arm` | `observation.state.left_arm` / `right_arm` | 两者都可能含肩/肘/腕关节，保留原序 |
| `state.left_gripper` / `right_gripper` | `observation.state.left_gripper` / `right_gripper` | 保持数据开合约定 |
| `state.left_ee_pose_gripper_base` / `right_...` | 同名观测 | `recomputed_ee_valid=0` 的帧不能作为 EE 监督/路径目标 |
| `state.lower_body` | `observation.state.lower_body` | 15 维（双腿+腰） |
| `language` | manifest 中该任务的语言指令 | 不把 repo 名/task ID 当输入 |
| `action.left_ee_pose_gripper_base` / `right_...` | 同名数据集动作 | 从 rpy 转旋转表示后作训练标签 |
| `action.left_gripper` / `right_gripper` | 同名数据集动作 | 作为 gripper 目标 |
| `action.pivot` | 数据 `action.pivot` | 7 维，必须预测 |

**明确丢弃的评测不可用字段**：`state_torso`、`state_d435`、`*_ee_pose_gripper_torso`、`waist_state_joint`、`left_leg/right_leg`（已由 `lower_body` 覆盖）、`action_torso`、`action_d435`、`base_command`、`action.*_torso`、`waist_action_joint`、`recomputed_ee_valid`、`gripper_controls`（评测动作目录没有；训练时最多用于离线诊断，不进主干输入/输出）。不得把这些字段偷偷放进模型输入造成 train/eval schema 不一致。

### 3.2 任务 manifest 与质量审计

建立 `task_manifest.json`，每项至少含：

```json
{
  "display_task": "Place Photo Frames",
  "hf_repo": "unitreerobotics/<actual_repo>",
  "official_task_index": 0,
  "train_language_prompts": ["..."],
  "stage_schema": ["reach", "align", "grasp", "lift", "place_release"],
  "contact_tasks": false,
  "source_episode_count": 0,
  "camera_check": "pending",
  "notes": "display name may differ from repo name"
}
```

- 必须核对官网展示名与 HF repo 名：已发现 `Open Pill Bottle ↔ PourOutMedicine`、`Clear Plates ↔ ArrangePlates`、`Store Racket ↔ StorePaddle`、`Place Photo Frames ↔ PlacePhotoFrame`、`Pick Out Battery ↔ PickOutBatteries` 等风险；manifest 是唯一真相。
- 审计输出应包括：episodes/frames 实际计数、缺失/损坏帧、`recomputed_ee_valid` 有效率、EE 轨迹速度/加速度分布、夹爪范围、`action.pivot` 分布、语言指令去重、相机通道首帧可视化。
- 若 `recomputed_ee_valid=0` 连续段很短可线性/样条插值；若长段不可靠则屏蔽对应 EE/路径/动作损失。观测状态可用短时保持，但**目标监督不得伪造**。

### 3.3 内部表示与归一化

- 相机：uint8 RGB → 模型归一化；保留原始键顺序，不混通道。
- 姿态：R、rpy 互转；内部动作/路径使用 `xyz + 6D rotation`（旋转矩阵前两列）或四元数/rotvec，损失用测地/6D，最终解码回 `xyz + rpy` 给评测器。禁止在 rpy 上直接做大跨度线性插值。
- 归一化：全局统计（跨 32 任务），逐维记录 mean/std/min/max，写入 `norm_stats.json` 并随 checkpoint 发布；EE 平移、关节、夹爪、pivot 可用不同组统计；旋转用内部连续表示。输出时严格反归一化到数据原始单位。
- 采样：按各任务可用 episode/帧数的**平方根**加权，避免长任务淹没短任务；保留完整 held-out 场景（不按帧随机切断泄漏）。
- 增强：只在真实帧上做颜色/亮度/轻微模糊/噪声/小范围平移裁剪；这些增强要同时作用于图像与依赖图像的监督。仿真只做接口/吞吐/崩溃测试，不混入主训练。

## 4. PlanHead：共享技能、进度与完成检测

### 4.1 共享技能词表（10 类，跨任务）

`reach`（接近）、`align`（对准）、`grasp`（闭合抓取）、`lift`（抬起）、`transport`（搬运）、`insert`（插入）、`rotate`（转动/拧）、`pull_push`（拉/推）、`place_release`（放置/释放）、`verify`（检查/稳定）。

- 每个任务由 2–6 个阶段组成，但 32 个任务共享这 10 类；不建 per-task head，不用 task ID。
- 接触状态 `c ∈ {free, near, contact, stuck}`；进度 `p ∈ [0,1]`；输出当前技能 `s_t`、下一技能 `s_t+1`、完成概率 `d_t` 和异常分数 `a_t`。

### 4.2 自动阶段标签流水线

1. 从夹爪动作/状态识别开合事件：闭合触发 grasp，打开触发 release/place；
2. 从 EE 位置/速度/高度和夹爪事件切出 approach（reach/align）、lift、transport、insert/rotate/pull_push 段；
3. 以任务名称/语言指令为弱先验建立每任务的阶段模板，再用实际事件对齐；模板只用于离线打标签，不输入模型；
4. 人工抽检每任务 10–20 条，记录边界误差并修正规则；输出每个 episode 的 `(frame, skill, p, contact, completion)` 表；
5. 训练标签用分段边界的前后窗口做软标签（边界附近不强行二值化），并使用类别/阶段加权，避免 `verify` 等稀有类被淹没。

标签噪声不可避免；若某技能 F1 低于基线，先退回“只学任务阶段进度/完成检测”，不要把噪声技能送进动作专家硬条件。

### 4.3 解码与缓存策略

```python
def update_plan(z, prev_plan, runtime):
    out = plan_head(z, prev_skill_embedding=prev_plan.skill_embed)
    skill = out.skill_logits.argmax(-1)
    p = out.progress.sigmoid()
    done = out.done_logit > runtime.done_threshold
    # 事件触发：完成/异常/接触跃迁/高熵时才改变技能，否则保持以抑制抖动
    trigger = done or out.anomaly > runtime.anomaly_threshold or out.contact_change
    if trigger or runtime.no_prev:
        skill = out.skill_logits.argmax(-1)
        if done:
            skill = out.next_skill_logits.argmax(-1)
            runtime.attempt += 1
    else:
        skill = prev_plan.skill
        runtime.attempt = 0
    return Plan(skill=skill, next_skill=out.next_skill_logits.argmax(-1),
                progress=p, contact=out.contact_logits.argmax(-1),
                done=done, anomaly=out.anomaly)
```

- `action expert` 同时以原始语言和 plan embedding 为条件；当 plan 置信度低时，降低 plan token 的 dropout/权重，不把错误技能变成硬掩码。
- 重试/回退：单技能最多触发 2 次重规划；确认剩余时间不足时优先完成可获步骤分的子目标（若无法判断时间，则只限制重试次数）。安全回退顺序为 hold → 小幅 retreat → 重新 grasp/approach。

## 5. PathHead：5Hz 双手机械臂 6-DoF 航点

### 5.1 标签与网络输出

- 从每个 episode 的 EE 轨迹取未来 `H_w=8` 个点，间隔 6 帧（30 fps 下约 5 Hz，覆盖约 1.6 秒）；相对当前 EE 位姿表示平移和旋转，左右手各一套。
- 输出：`(H_w, 2, 3+6+1)`：3 维位置增量、6D 旋转增量、1 维置信度；无效帧的置信度目标为 0 且在损失中 mask。
- 损失：Huber（平移）+ 6D/测地旋转损失 + 置信度 BCE + 小幅平滑正则；只对 `recomputed_ee_valid=1` 的区间计主损失。路径头可加 task/技能条件，但不接受 task ID。

### 5.2 推理与安全约束

```python
def path_to_reference(path, curr_ee, skill, limits):
    # path 是相对当前 EE 的左右航点；先解码成 base 系绝对目标
    ref = decode_relative(path, curr_ee)                 # (H_w, 2, pose)
    ref = clip_workspace(ref, limits.workspace)
    ref = limit_speed_accel_jerk(ref, limits, dt=1/5)    # 5Hz 路径先验
    if path.confidence.mean() < limits.path_conf:
        return None                                      # 退化为无条件动作专家
    return ref
```

- 路径是**软条件**：动作专家可在接触/异常时偏离；路径置信度低于阈值时完全退回模型动作，不做硬投影。
- 不做依赖测试时内参/深度的 3D 碰撞检查。可选离线 stereo/标定版本只作为独立消融，且必须有可靠基线才开启；若相机更换或画质异常，关闭几何项。
- 桌面高度/可达性仅用保守的工作空间盒和经验约束；这些约束必须从数据统计得到并记录，不凭假设固定。

## 6. ActionExpert 与 PAC-Comply 虚拟柔顺层

### 6.1 动作专家（flow matching）

- 每个 chunk 预测 `T_a` 步：左右 EE 目标（9D 内部表示 = xyz+6D）、左右夹爪（1+1）、pivot（7）。观测状态的历史拼接和语言/技能/路径 token 通过 cross-attention 注入。
- 训练目标：对目标动作 `a` 和噪声 `ε~N(0,I)`，`t~U(0,1)`，构造 `a_t=(1-t)ε+t a`，网络拟合 `v_t=a-ε`；损失为加权 MSE。推理从噪声用 4–8 步 Euler 采样（延迟过大时再蒸馏到少步）。
- 训练总损失（初版）：`L_action + λ_skill L_skill + λ_prog L_prog + λ_done L_done + λ_ano L_ano + λ_path L_path + λ_pivot L_pivot + λ_reg L_reg`；各项权重通过验证/闭环消融确定。
- 无需 token 时序预测：**API 每次返回完整 T_a chunk，评测器执行完才再调用**；推理时不能提前截断，因此通过调整固定 `T_a` 或在 chunk 内设计安全减速轨迹控制反应频率。

### 6.2 位置接口的虚拟导纳（不是力控）

只能在位置目标层利用命令-实测残差和规划接触状态；没有力/力矩传感器，不能声称达到接触力上限或真正阻抗控制。

设当前实测 EE 位置 `x_meas`、动作专家参考 `x_ref[0..T_a-1]`，取当前步位置残差并限幅：

```text
e_pos = clip(x_meas - x_ref[0], -e_max, e_max)
e_rot = Log(R_meas @ R_ref[0].T)               # 小角残差，限幅
Λ_pos = R_axis diag(λ_parallel, λ_lateral, λ_lateral) R_axis^T
x_cmd[k] = x_ref[k] + α_k Λ_pos e_pos
R_cmd[k] = Exp(α_k Λ_rot e_rot) @ R_ref[k]
α_k = clip(decay^k, 0, 1)
```

- `λ ∈ [0, λ_max]`；`λ=1` 趋向跟随实测（柔顺），`λ=0` 保持原参考（刚硬）。`α_k` 在第 k 步后快速衰减，使修正主要起“从当前状态柔和接上计划”的作用，不长期扭曲整个路径。
- 各向异性轴 `R_axis`：优先用路径头最后一段位移方向；不可用时用当前 EE/夹爪接近轴或工具轴。插入任务令横向 `λ_lateral` 可较大、沿插入轴 `λ_parallel` 较小，允许侧向让位但保留推进；具体数值必须在单任务通道校准。
- 门控：
  - 自由空间/未接触：`λ≈0`，只保留限速/限 jerk；
  - `near/contact`：随接触置信度平滑升到上限；
  - 停滞/夹爪卡住：增大横向柔顺，必要时沿垂直轴加减幅螺旋搜索偏移；
  - 异常/低置信：回到安全保持或撤退，不积分残差。
- 停滞启发式（不使用力）：`||x_meas - x_meas_prev|| < v_eps` 连续若 N 次，同时命令仍有推进/夹爪仍在闭合；可结合腕部图像变化/滑移代理（可选）。所有阈值来自自由空间基线分布，且只在接触任务启用。
- 绝不把 `x_ref - x_meas` 说成力，也不把柔顺层当作安全认证层。

### 6.3 后处理管线

```python
def build_chunk(raw, obs, plan, path, runtime):
    x_ref, g_ref, pivot_ref = decode_action_expert(raw)
    if plan.contact in ("near", "contact", "stuck"):
        x_ref = comply(x_ref, obs.state.ee, plan, path, runtime)
    x_ref, g_ref, pivot_ref = safety_filter(
        x_ref, g_ref, pivot_ref,
        dt=1/30, max_vel=..., max_acc=..., max_jerk=...,
        workspace=..., prev=runtime.last_cmd,
        gripper_range=...,
    )
    runtime.last_cmd = x_ref[-1]
    return pack_arrays(x_ref, g_ref, pivot_ref)
```

- 所有限幅、工作空间、夹爪范围从数据和实测单位校准；NaN/Inf/越界时保持上一安全目标或输出减速保持，不能把坏动作送出。
- 若接触/移动导致夹爪卡住，只允许有界减速/重试；夹爪不跟随命令时记录异常并跳过该 episode 的离线统计（真机上通过监控定位，不尝试在策略内“修硬件”）。

## 7. 训练与评测流程

### 7.1 训练阶段

| 阶段 | 做什么 | 进入下一阶段的条件 |
|---|---|---|
| P0 数据/接口 | 建 manifest、键映射、审计、归一化；跑通 `run_server.py/run_client.py`；基线策略 | 端到端无 schema 错误；输出键/形状/token 全通过 |
| P1 基线 | 只训/接一个端到端 VLA（整任务语言，无 plan/path/comply）；固定 `T_a` | 有可复现闭环基线和 p99 延迟记录 |
| P2 头训练 | 冻结骨干，训练 PlanHead/PathHead/完成检测；动作专家加载或轻量适配 | 离线路径/技能误差有改善且不崩溃 |
| P3 联合 | LoRA/部分解冻共享骨干，联合训练 plan/path/action；先小规模 | 验证集/闭环代理指标不退化；显存/时延可接受 |
| P4 执行层 | 在真机单任务通道上对 `T_a`、路径、柔顺做逐项消融 | 接触任务子集有正向且不拖慢自由任务 |
| P5 固化 | 固定配置、做 8 并发压测、选闭环 checkpoint、打包服务 | p99 目标达成、无状态串扰、失败恢复可控 |

- 训练数据：全部真实演示；按 3.3 的采样与增强。先测量 667 GB 数据解码/IO 是否瓶颈；若训练若干天成本按博客约 8×H100/21 天作为最坏参照，优先用预训练底模 + LoRA/heads 把单次消融降到可承受规模，不把该参照当承诺。
- 资源估算：至少 1–2 TB 高速存储用于数据/帧缓存；训练集群按底模显存和 `T_a` 决定；部署按“每端口独立进程或共享后端 + 每端口状态隔离”两种方案压测选择。
- checkpoint 选择：**不能用 validation loss 或开环动作误差单独选**；用单任务真机闭环（优先关键接触任务）和小规模多任务闭环选择。对同一场景做配对比较，避免把 17% 翻转率的运气当提升。

### 7.2 评测指标与统计功效

- 官方：32 任务×10 次、5 类泛化各 2 次、180 秒/次、成功率优先、步骤分次之；接口记录延迟/波动/动作统计规律。
- 本地补充：
  - 闭环：成功率、平均步骤分、总用时、stuck 时间、恢复成功率、动作反转率、夹爪跟随误差；
  - 在线：并发 8 路 p50/p95/p99 延迟、超时率、跨端口状态污染测试、输出连续性；
  - 离线仅作诊断：技能准确率/F1、完成检测 PR、路径平移/旋转误差、EE 跟踪代理指标。
- 统计：参考博客实测 17% 场景翻转率，**100 个 episode 只能可靠分辨约 11.5 个百分点的差异**（5% 假阳性、80% 功效的近似参照）[6]；小样本提升必须配对同场景/多种子，不能仅凭离线 loss 或单次跑分下结论。官方每任务只有 10 次，任务间差异极大，必须看分层结果而不仅是总均值。

### 7.3 消融矩阵（按先便宜后昂贵排序）

| 编号 | 变体 | 验证问题 |
|---|---|---|
| B0 | 纯端到端 VLA，整任务语言，无 plan/path/comply | 基线 |
| B1 | B0 + 同一 checkpoint 内的 PlanHead（无外挂 LLM，无 oracle 子任务） | 隐式规划是否带来闭环增益 |
| B2 | B1 + PathHead（6-DoF 软路径 token） | 显式空间路径是否改善 OOD 位置/干扰/避碰 |
| B3 | B2 + ComplyLayer | 接触任务的柔顺是否有独立收益 |
| B4 | B0 + PlanHead + 固定脚本/规则（不输出规划但给阶段先验） | 区分“更多监督”与“事件触发规划”本身 |
| A1 | Full 去掉 PathHead 的旋转项或改成 2D 图像路径 | 6-DoF/时间路径是否必要 |
| A2 | Full 去掉接触门控（自由空间也柔顺） | 是否只是拖慢任务 |
| A3 | `T_a ∈ {8, 16, 25}`（其余相同） | 闭环延迟 vs chunk 长度 |
| D1 | oracle 子任务序列（仅诊断，**不提交**） | 上界/瓶颈定位 |

判定线沿用 IDEA 的 H1–H4：规划需在无 oracle 序列、32 任务训练下优于同 backbone 基线；路径需在 OOD 子集有增益；柔顺需在预注册接触子集有效且不拖慢自由任务；8 并发 p99 目标先定 `≤350–400ms`（`T_a=16`、30fps 假设下执行窗约 0.53s，留余量），达不到就调整 `T_a`/蒸馏/缓存，不能只看离线指标。

## 8. 服务部署与 `PAC-Serve`

- 每端口一个独立 `reset` 状态：模型权重可共享，但 episode 缓冲、计划缓存、上一动作、重试计数和异常状态必须按端口/会话隔离；禁止用全局可变状态。
- 两种部署：
  1. N 个独立进程/服务（最稳，显存成本 N 倍）；
  2. N 个轻量端口 + 共享推理后端，必须真实并发、请求队列有界、批处理不阻塞单路；共享后端仅共享只读模型和批量计算，不能共享 episode state。
- 每次 `get_action` 的计时拆成 obs 解码、骨干、规划/路径头、动作采样、柔顺/限幅、序列化；上线前用 1/4/8 路并发压测 p50/p95/p99 和超时保护。
- 不把 token 写入日志/仓库；训练配置、manifest、norm_stats、Git commit、checkpoint hash 和评测日志一起版本化。
- 先本地 `run_server.py` + `run_client.py` 验证 token/键/shape/端口，再接入真机；端口数严格等于官方通知的 N，从 8765 连续分配。

## 9. 风险、监控与剪枝

| 风险 | 监控/触发 | 缓解/退出 |
|---|---|---|
| 阶段标签噪声/完成误判 | 抽检 F1、真机完成检测误报、停在完成姿态 > 阈值 | 软标签、置信度门控、保守 done 阈值；不达标则去掉技能条件仅留进度/完成 |
| 规划器“自信地错” | 下一步技能低边际、动作与 plan 冲突、OOD 异常分升高 | 原始语言始终输入动作专家；低置信回退上一技能；限制重试 |
| 路径监督无 OOD 覆盖 | 未见位置/干扰物子集无增益，路径预测饱和/跳出工作空间 | 软条件、置信度；无增益则缩小 horizon/删路径 |
| 柔顺无真实力反馈 | 接触任务 stuck 时间/成功率无改善或自由任务变慢 | 仅接触门控、λ 限幅、预注册子集；失败后只保留限幅/平滑 |
| 无效 EE / 相机变化 / schema 漏键 | 审计 valid 率、首帧可视化、接口回放 | 过滤/插值、显式映射、不输入评测不可用字段；用单任务测试通道 |
| 在线延迟/8 路阻塞 | p99、超时率、队列长度、动作抖动/反转率 | 调 `T_a`、少步采样、缓存 plan、批处理/独立进程、降分辨率 |
| 规则解释风险 | 单模型/多模型口径 | 一个 checkpoint、共享骨干，不调用外部 LLM/多模型；如要用外挂规划必须先向主办方确认 |
| 训练成本/数据 IO | 每步吞吐、有效 token/帧、显存 | 先 LoRA/heads，分任务缓存，严格按门控训练，不盲目全量重训 |

## 10. 最小可执行里程碑

1. **审计包**：`task_manifest.json`、`norm_stats.json`、键映射测试、EE valid 统计、`action.pivot` 分布报告。
2. **基线服务**：单 checkpoint 在 `ee` 空间通过本地 client 全部形状/token 校验；记录 1/8 并发延迟。
3. **规划/路径离线头**：在不改动作输出的情况下报告技能/完成/路径诊断，并保留可视化失败案例。
4. **单任务测试通道柔顺消融**：先在 6 个接触任务上比较 B2/B3，再扩展到多任务；不改主提交，直到有正向证据。
5. **闭环评测**：按 B0–B4/A1–A3 逐步筛，最终只保留满足 H1–H4 的组件；将未达标组件剪掉，不把“看起来合理的模块”打包进最终提交。

## 11. 来源（检索日期 2026-12-27）

1. 官方参赛手册（中文/英文）：
   - https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
   - https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
2. 官方提交接口 README：
   - https://github.com/unitreerobotics/unibot_submission/blob/main/README.md
3. 官方排行榜（2026-12-27 快照）：
   - https://unibot.unitree.com/leaderboard.html
4. 官方任务详情（32 个任务展示名）：
   - https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
5. UniBot-V1 数据集：
   - https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
   - https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/README.md
6. TabTabTab，*The Unibot Challenge: from no robot to eight robots in China in thirteen weeks*（2026-12-18）：
   - https://tabtabtab.ai/blog/unibot-challenge
7. Kinetic Blocks，UniBot-V1 Challenge Dataset：
   - https://kineticblocks.com/open-data/unitree-unibot-v1-challenge
8. MolmoAct2：
   - https://allenai.org/blog/molmoact2
   - https://arxiv.org/abs/2605.02881
9. WALL-OSS（榜单为 WALL-OSS-0.5，注意与 1.0 区分）：
   - https://x2robot.com/blogs/wall-oss-1
10. DreamZero：
    - https://dreamzero0.github.io/
    - https://arxiv.org/abs/2602.15922
11. Spirit-v1.5：
    - https://github.com/Spirit-AI-Team/spirit-v1.5
12. DM0：
    - https://arxiv.org/abs/2602.14974
13. GigaBrain-0：
    - https://arxiv.org/abs/2510.19430
<!-- ARTIFACT:END -->
