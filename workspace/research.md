# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 1 轮（灵感词：模型蒸馏 / 推理延迟 / 全身控制）

> 检索日期：2026-12-31（本轮所有外部链接均在该日检索）。赛事：宇树科技 UniBot 世界挑战赛（UniBot World Challenge），Unitree G1 + Dex1 人形机器人桌面操作（[官网](https://unibot.unitree.com/)、[赛题页](https://unibot.unitree.com/challenges.html)，检索 2026-12-31）。
>
> 本轮承接与修剪：状态文件上一版是「第 3 轮（位姿估计 / 跌倒恢复 / 社会规范理解）」的 CEPH-G-H-S 叠加稿，其中 ANYMal C、Human3.6M 等证据与 UniBot 桌面操作赛不匹配。本轮不沿用其结论，只保留其中「CEPH-G-H 的腕部相机 / 人形 / 双手操作」关注，并按用户指定切换到「模型蒸馏 / 推理延迟 / 全身控制」。旧点修剪记录见产物区第 7 节。

## 0. 一句话判断

**最值得押注的不是把 14B 世界模型或 5B VLA 直接搬到远程接口上硬扛，而是「未来条件大教师离线蒸馏进 1–3B 单模型学生」+「延迟感知分块/缓存执行」+「子任务-进度头」；全身控制只作第二阶段差异化，先押 `action.pivot` 的小基座/下蹲探针，不押步态。** 依据：榜单头部成功率仍低于 30%，公开强方案要么模型大、延迟高（DreamZero 14B；MolmoAct2 5.4B），要么依赖评测时额外编排/缓存（TabTabTab）；而 32k 示范中基座与腿几乎静止，直接做全身步态既缺数据，API 又不暴露独立腰通道（链接见下）。

## 1. 本轮先核实的硬事实

### 1.1 赛制与规则（官方手册 + 二手核对）

- **单模型约束**：通才模型赛道要求全部任务由同一个统一模型完成，**不允许按任务混用多个模型**；架构不限（VLA / World Model / 混合均可）。（官方手册：[中文](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)、[英文](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)，经 `r.jina.ai` 部分抓取，检索 2026-12-31；直接 curl 仅得跟踪像素。）
- **评测方式**：选手自行部署模型服务，组委会通过**远程 API** 调用；不提供算力；支持多机器人并发与 N 端口连跑；官方提供 API 模板与 `unitreerobotics/unibot_submission` 接口仓库（[GitHub](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31；README 未完整抓取）。
- **任务与计分**：32 个真实桌面操作任务，覆盖抓取、放置、双手协作；每任务 **10 次**独立运行，5 类泛化各 2 次——物体位置、干扰物、背景、未见物体、人为干扰；榜单按**总平均成功率**排序，同分看总平均步骤分，再按提交时间。（官方手册；5 类泛化与每任务 10 次亦见 [TabTabTab 博客](https://tabtabtab.ai/blog/unibot-challenge)，2026-12-18，检索 2026-12-31。）
- **时长口径**：TabTabTab 称每次运行 3 分钟（180 秒）；官方手册已抓取部分未出现该数字，正式引用前需再确认，本文将其标为**二手口径**。
- **未计分单任务测试通道**：官方手册提到存在单任务测试通道但不计分，适合上线前小样本调试。

### 1.2 数据与接口（官方页面 + Hugging Face API 实测）

- **数据集**：`https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`，32 个 repo（`unitreerobotics/G1_Dex1_<Task>`），最后更新时间 2026-09-11（HF API，检索 2026-12-31）。官方页面写「32,000 条示范、169 小时」；我逐任务读取 `meta/info.json` 与 `meta/stats.json` 后实测合计 **33,276 episodes、18,282,246 frames、169.3 小时**（30 fps），与官方约数一致，后续以实测值为准。
- **任务清单（32）**：`HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine`。
- **数据规模分布**：每任务 1.8h（HangCup）至 11.1h（ToolboxStorage），中位数 4.77h；episodes 969（PaperCupStacking）至 1,533（ColorArrangement）；存在约 2.3 倍的时长不均衡与约 1.6 倍的 episode 数不均衡（实测，见产物区审计表）。
- **模态与字段**：4 路相机（头部双目 + 腕部双目），480×640@30fps；状态含左右臂 7+7、腕/夹爪、`lower_body[15]` 等；动作含 `action.left_arm/right_arm[7]`、`left/right_gripper[1]`、`action.pivot[7]`、`action.base_command[4]`、`action.lower_body[15]`、`action.waist_action_joint[3]` 等。`action.pivot` 字段名精确为 `['vx','vy','angle_z','pivot_3','pivot_4','pivot_5','height']`，其中后三轴语义不透明，必须实验探明。
- **全身动作实测**：腿部关节 std 均值仅约 0.035–0.057 rad；`pivot` 的 `vx/vy` std 绝大多数任务为 0–0.003，height 均值约 0.73–0.74；腰部 3-DoF std 均值约 0.013–0.030 rad、最大活动范围约 0.13–0.33 rad；仅 OrganizeTools 腰部明显更大（std 0.061 rad、范围 0.876 rad），FoldTowel / OrganizeBookshelf / PackPhone / StoreCups 等有少量基座平移。`angle_z` 范围常达 0.8–1.6 rad 但 std 很小，更像开头的复位/场景摆位瞬态，而非持续操作。结论：**示范几乎全是「静止基座 + 上半身操作 + 小幅腰部」，没有步态数据**。
- **接口（已读官方 README，检索 2026-12-31）**：观测仅有 4 路相机 `cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist`（480×640×3，可由 `image_resize` 缩放）、左右臂状态 `[7]×2`、左右 EE pose base `[6]×2`、左右夹爪 `[1]×2`、`lower_body[15]`、`language`；动作仅能返回左右夹爪、`action.pivot[7]` 与（joint 或 ee 二选一）左右臂。**API 不暴露独立 `waist_action_joint`**；`pivot` 名字为 `[vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height]`，实测前 3+height 与数据集的 `action.base_command` 一致（`pivot_4≈0.15`、`pivot_5≈0`，在多数任务为常数），后 3 维语义不透明。`action_chunk_size=T_a` 是 metadata 固定值，返回数组形状必须 `(T_a,...)`，评测器顺序执行完整 chunk 后才再次调用 `get_action`；因此**不能在线改 T_a**。评测器会记录逐步延迟/波动与动作统计规律，用于结果可信度展示；N 台机器人要求从 8765 起连续 N 个端口，可共享模型但必须自行做并发调度与 per-port 状态隔离（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。TabTabTab 提到「广告 16 步、内部规划 32 步、后半段缓存复用」以及一次 8 台并行（[博客](https://tabtabtab.ai/blog/unibot-challenge)，检索 2026-12-31）。
- **公开小模型先例**：`unibot-muscle-memory`（[GitHub](https://github.com/palontologist/unibot-muscle-memory)，检索 2026-12-31）用约 0.8M 参数的 looped transformer，在 CPU 上约 15ms/action chunk，动作 16 维（左右臂 7+7 + 夹爪 2），`pivot` 置零；证明「小策略低延迟」可行，但不代表成功率。

### 1.3 榜单头部（实时页受防护，以下为搜索索引快照）

- 官方 [leaderboard](https://unibot.unitree.com/leaderboard.html) 实时页在 webfetch 中返回「Coming Soon」；EdgeOne 对 curl 返回防护页，无法直接取表。2026-12-31 搜索索引快照显示：**#1 MolmoAct / DexHacker：29.7%；#2 WALLOSS / Generalist Robotics：28.5%；#3 DreamZero / World Model Lab：27.9%；#4 spirit / VLAGO**（分数在摘要中被截断）。详情页：`details.html?model=MolmoAct2&user=DexHacker`、`details.html?model=DreamZero&user=World%20Model%20Lab`、`details.html?model=Spirit-v1.5&user=VLAGO`（检索 2026-12-31）。
- TabTabTab 自述 2026-10-23 用 8 台 G1 取得 **31.6% 成功率 / 52.1 过程分**，并称当时超过部分头部实验室（[博客](https://tabtabtab.ai/blog/unibot-challenge)，检索 2026-12-31）。这与榜单 29.7% 存在批次/口径差异，本文不将 31.6% 当作当前榜首分数，只当作**公开可复现经验**。
- 关键信号：头部成功率仍 **< 30%**，过程分约 52，说明大量失败发生在**长程子任务衔接与完成判定**，而不只是抓取本身。

### 1.4 头部公开方案（可核实的模型与延迟）

| 方案 | 公开事实（检索 2026-12-31） | 对本次的启示 |
|---|---|---|
| **MolmoAct2**（Ai2，2026-05） | 5.44B 参数（HF safetensors 实测）；Molmo2-ER 骨干 + 每层 KV 条件化的 flow-matching 动作专家；`action horizon=10` 时单次动作约 **180ms**（base）/ **790ms**（Think），H100；缓存 + CUDA Graphs 后 55.79Hz；比初代 MolmoAct 的 6.7s 快约 37 倍（[HF](https://huggingface.co/allenai/MolmoAct2)、[Ai2 博客](http://allenai.org/blog/molmoact2)、[论文](https://arxiv.org/abs/2605.02881)，检索 2026-12-31） | 强基线是「空间推理 VLM + 轻量动作专家 + KV 复用」；**动作专家/缓存/少步是延迟抓手**，可直接作为教师候选。 |
| **WALL-OSS**（X Square Robot，2025-09） | 4B 参数，Qwen2.5-VL-3B 骨干 + 静态路由动作 MoE；先 FAST 离散动作、后 flow matching 连续控制；开源权重（[论文](https://arxiv.org/abs/2509.11766)、[HF](https://huggingface.co/x-square-robot/wall-oss-flow)、[0.5 版](https://huggingface.co/x-square-robot/wall-oss-0.5)，检索 2026-12-31） | 4B 级开源 VLA 可微调为教师/学生初始化；榜单 #2 名称与之对应，但团队具体改动未公开。 |
| **DreamZero**（NVIDIA，2026-02） | 14B 视频扩散 World Action Model（Wan2.1-I2V-14B）；联合去噪未来视频与动作；naive 5.7s/chunk，Flash 单步 + 系统优化后 **150ms/chunk on 2×GB200、约 7Hz**；Flash 任务进度 74% vs 4 步 83%；释放的 server 在 H100 约 3s/次；DROID 权重 CC BY-NC（[项目页](https://dreamzero0.github.io/)、[论文](https://arxiv.org/abs/2602.15922)、[代码](https://github.com/dreamzero0/dreamzero)，检索 2026-12-31） | 世界模型的**未来条件**很有价值，但 14B/双 GB200 不适合当远程评测常驻策略；最适合**离线教师**。同时说明少步蒸馏会掉点（74 vs 83），需联合损失而非只压步数。 |
| **TabTabTab**（2026-12-18） | 无机器人背景团队 13 周做到 8 台 G1 并行；旗舰用 **FLUX 3 Action WAM**；试过 UniFoLM-VLA、GR00T N1.7、π0.5；**子任务 prompt** 远好于整任务 prompt（π0.5：0/100 vs 31/100；进度 0.19 vs 0.76；FLUX：0.08 vs 0.50，ColorArrangement 子任务 prompt 达 1.00）；orchestrator 下一步正确率 93.7%、完成检测 90%（旧方法 17%）；广告 16 步但内部规划 32 步并缓存复用；最终只用真机数据，sim replay 真机无增益；100 episode 基准需约 12 分差距才可信，单场景 flip rate 17%（[博客](https://tabtabtab.ai/blog/unibot-challenge)，检索 2026-12-31） | **子任务/进度分解是已被公开验证的最大增益点之一**；在线 LLM agent 太慢；sim2real 不能当主训练；评测噪声大，必须配对比较。 |
| **UniFoLM**（宇树相关开源） | 榜单/团队试过 UniFoLM-VLA、UniFoLM-WLA；官方组织 `unitreerobotics` 有相关模型卡（[HF](https://huggingface.co/unitreerobotics)，检索 2026-12-31；部分仓库需登录） | 可作为国产开源初始化候选；具体权重与许可需再核对。 |

### 1.5 当前瓶颈（按证据而非口号）

1. **长程完成率低**：<30% 成功率、约 52 过程分，失败集中在子任务切换与完成判定（榜单快照 + TabTabTab 的 90% vs 17% 完成检测对比）。
2. **单模型规则与模型规模的矛盾**：强模型 4B–14B，8 台并发 + 远程网络下算力/延迟吃紧；按任务拆专家又可能触发「禁止多模型混用」。
3. **延迟与陈旧观测**：远程 API + N 路并发，chunk 太短则请求频繁、等待抖，chunk 太长则错过人为干扰/放置反馈；参考实现有缓存技巧，但缺少延迟鲁棒训练。
4. **泛化轴多而数据少**：5 类泛化各只占 2/10 次；未见物体、背景、人为干扰格的示范覆盖有限；纯仿真在真机不涨点（TabTabTab）。
5. **全身控制数据缺口**：示范几乎没有步态，基座/腿接近静止；盲上全身策略既可能破坏稳定，也可能增加相机分布偏移。
6. **工程可靠性**：多端口并发、动作异常、夹爪/相机不一致、评测重构会放大方差；小失误在 3 分钟限时和 10 次采样下代价高。

## 2. 本轮思考过程（直觉 → 形式化 → 取舍）

### 2.1 模型蒸馏：蒸馏「未来条件」而不是蒸馏标签

- **直觉**：榜单头部两条路线——MolmoAct2 的「空间推理 + 动作专家」和 DreamZero 的「世界模型预测未来」——都暗示强能力来自**对未来的隐式条件**；普通行为克隆只从当前观测学 `a_t`，学到的是模仿平均，不是「知道哪些视觉变化意味着成功/失败」。
- **关键转折**：教师不应是「另一个在线的更强模型」（单模型规则风险 + 延迟翻倍），而应是**训练期特权教师**：它同时看到当前 obs 与未来帧 `f_{t+1:t+H}`（来自示范）或世界模型生成的未来。学生只看当前 obs，学习复现教师在 `a_{t:t+H}`、未来潜变量 `z`、进度 `p` 上的输出。教师在推理时完全移除，因此不违反「同一模型完成全部任务」。
- **形式化**：教师 `π_T(a_{t:t+H}, z | o_t, f_{t+1:t+H})`，学生 `π_S(a_{t:t+H}, z, p | o_t)`，损失
  \[
  \mathcal L=\mathcal L_{\text{action}}+\lambda_z\lVert z-z_T\rVert_{\text{cos/MSE}}+\lambda_p\mathrm{CE}(p,p_T)+\lambda_d\mathcal L_{\text{delay}}+\lambda_c\mathcal L_{\text{counterfactual}} .
  \]
  动作专家采用 flow matching；为降延迟，把 4–8 步去噪蒸到 1–4 步（DreamZero-Flash 证明 1 步可行但会掉约 9 个 progress 点，必须用 Flash 式噪声调度/联合损失补偿）。
- **为什么不直接蒸馏成功率**：成功率是 0/1 延迟奖励，32 任务长程、方差大；更稳的是蒸馏**动作 chunk + 未来潜状态 + 阶段进度**，再用行为克隆/RL 微调。
- **取舍**：教师先选 MolmoAct2 / WALL-OSS（4–5B，微调成熟、视觉语言推理强）做「未来条件」改造；DreamZero 14B 只作为离线未来生成器/教师参考，不常驻。学生 1–3B，保留冻结或轻调 VLM + 可训练动作专家 + 进度头，目标是单次请求内完成多次 chunk 生成，而不是只学 0.8M 小模型。

### 2.2 推理延迟：先承认接口约束，再谈自适应

- **关键约束**：官方接口的 `action_chunk_size` 写在 `metadata` 中，**评测器按固定 chunk 长度执行后再请求下一次动作**；因此在线「动态改 T_a」通常不可行。可行的是：
  1. **部署前**按实测 RTT p95/p99 选择固定 `T_a`（如 8/16/32 步）；
  2. **运行期**在固定 T_a 内决定动作尾部是否置为保持/回退（降低风险），并做**内部多块规划 + 缓存复用**（TabTabTab：对外 16、内部 32）；
  3. 高不确定性或检测到人为干扰时，用**短动作幅度/保持**减小风险；若接口允许 `obs_delta_indices` 提供历史帧，则在训练时模拟丢帧/陈旧帧。
- **数学**：控制周期 `Δ`，设 chunk `K` 步、端到端延迟 `d`（含网络+推理+排队），有效请求周期约 `max(KΔ, d)`；当 `d > KΔ` 机器人会停顿或执行过时 chunk。故选择
  \[
  K^\*=\arg\min_K\ \underbrace{\mathbb E[\text{stall}(K,d)]}_{\text{停顿/陈旧}}+\underbrace{\lambda\,\mathbb E[\text{reactivity\_loss}(K)]}_{\text{反应变慢}}+\underbrace{\mu\,\text{cost}(K)}_{\text{带宽/请求数}} .
  \]
  单请求载荷：4×480×640×3≈3.69MB raw；降采样到 240×320 为 0.92MB。8 台（TabTabTab 场景）、2Hz 时 raw 约 59MB/s（≈472Mbps），降采样约 14.7MB/s（≈118Mbps）；若只传 2 路/裁剪 ROI 还可再降。**延迟优化必须同时做载荷压缩、连接复用、微批调度与观测历史压缩**。
- **延迟鲁棒训练**：训练时随机采样延迟 `δ`，把输入替换为 `t-δ` 的观测、或按非均匀 `obs_delta_indices` 拼帧；目标动作对齐到实际执行时刻 `t+δ`；加入时间差 token。这样学生学会在「看到的是 100–500ms 前的画面」时仍输出合理动作。
- **工程**：N 端口共享一组权重（或 2 副本；TabTabTab 公开为 8 台并行），per-port KV/状态隔离；预热、CUDA Graphs、量化（FP8/INT8）、TensorRT/ONNX 视模型而定；p95/p99 延迟与动作异常监控；超时返回保持姿态。参考 MolmoAct2 的缓存+CUDA Graphs（55.79Hz）和 DreamZero 的异步执行/动作平滑，但不照搬 14B 部署。

### 2.3 全身控制：先做 `action.pivot` 探针与小基座，不做步态

- **数据现实**：如 1.2 实测，基座 `vx/vy` 几乎不动，腿几乎静止；腰部虽有 3-DoF 但典型活动范围只有 0.13–0.33 rad，只有 OrganizeTools 等少数任务明显用到。直接训练全身步态既无示范，也难在 32 个桌面任务里拿到即时收益。
- **可行着力点（受接口限制）**：评测 API **没有独立腰部动作通道**，只能通过 `action.pivot[7]` 控制下体/基座；`pivot[3:6]` 语义未知且多为常数，不能先验当作腰部。因此先把 W1 降级为「`pivot` 探针 + 小基座/下蹲主动补偿」，探针确认 `pivot_3..5` 的实际物理量后再决定是否值得训练腰部：
  - 当目标在桌面边缘、臂展不足，或腕/头部相机被遮挡时，尝试用小范围 `vx/vy/angle_z/height` 改变基座位姿与视角（先限制在安全包络与示范分布内）；
  - 人为干扰时用基座后退/转向（若评测允许）配合双臂回撤（安全反射）；若基座被锁定则只做手臂回撤。
- **形式化**：在保持末端执行器目标路径与稳定性的约束下，学习残差 `u_pivot = [vx, vy, angle_z, height, 已确认安全的 pivot 维（若有）]`：
  \[
  \max_{u_{\text{pivot}}}\ \text{visibility}(u_{\text{pivot}})+\alpha\,\text{reach}(u_{\text{pivot}})-\beta\,\text{collision}(u_{\text{pivot}})-\gamma\,\text{instability}(u_{\text{pivot}}),
  \]
  约束为 `pivot 可安全子集 ∈ 示范包络/URDF 限位`、`|vx|,|vy|,|angle_z|,|Δheight| ≤ 安全阈值`、末端跟踪误差 ≤ ε。实现上先用运动学/仿真生成「保持末端轨迹不变、改小基座」的反事实标签，再训练小头或直接作为动作后处理；真机 A/B 前先在单任务测试通道验证。
- **不做什么**：步态、跌倒后站起、跑跳；这些既无数据又高风险，旧稿的 FallRecovery 降级为「支撑/回撤反射」。若 `pivot` 经探针确认无法安全执行，W1 整体退回离线分析，不进入 P0。

### 2.4 组合与旧清单修剪

- **核心三件套**：`D1`（未来条件教师蒸馏）负责能力上限与泛化；`T1`（子任务/进度头）负责长程完成率；`L1`（延迟感知分块/缓存 + 延迟鲁棒训练）负责把能力落进远程接口；`I1`（多端口共享调度）保证 N 台并发稳定。四者都服务**一个学生模型**，不违反单模型规则。
- **第二阶段**：`D2` 反事实视频增广（5 类泛化，优先背景/干扰/人手）、`W1` `pivot` 探针/小基座主动补偿（腰待确认）、`H1` 人为干扰反射。
- **旧稿处理**：保留 CEPH-G-H 的腕部相机与双手操作关注；`PoseIntentNet` 从独立网络降为学生的可选姿态/可及性辅助 token；`FallRecovery` 删去步态恢复，仅保留 H1 支撑反射；`SocialNormNet` 删去（与桌面赛无关，社会互动仅剩人为干扰）；不引入按任务 LoRA/MoE 专家。

## 3. 本轮候选与优先级

| ID | 优先级 | 一句话 | 灵感词对应 |
|---|---|---|---|
| **D1** DreamTeacher 特权蒸馏 | **P0** | 离线未来条件强教师 → 1–3B 单模型学生，蒸馏动作/未来潜变量/少步 flow | 模型蒸馏 |
| **T1** 子任务-进度头蒸馏 | **P0** | 把子任务 prompt 与完成判定蒸进同一学生，解决长程卡点 | 模型蒸馏（辅助） |
| **L1** 延迟感知分块/缓存 + 延迟鲁棒训练 | **P0** | 固定 T_a 下的选型、内部多块缓存、尾部保持、延迟增广 | 推理延迟 |
| **I1** N 端口共享推理与微批调度 | **P0（工程）** | 8 台并发、权重共享、状态隔离、p95 监控与降级 | 推理延迟 |
| **D2** 反事实视频数据蒸馏 | P1 | 用编辑后的真实视频补 5 类泛化，保留动作标签 | 模型蒸馏 / 泛化 |
| **W1** `pivot` 探针 + 小基座主动补偿 | P1 | 先探明 `action.pivot` 后三维；仅小范围基座/下蹲，腰未确认不训练 | 全身控制 |
| **H1** 人为干扰安全反射 | P1 | 手部入侵检测 + pause/retract/brace，替代重型社会规范网络 | 全身控制 / 泛化 |
| X1 | P2/修剪 | 评测时教师级联/投机执行 | 可能违反单模型口径，先不做 |
| X2 | P2/修剪 | 全步态/跌倒恢复 / 按任务专家 | 缺数据、合规与稳定性风险 |

## 4. 最值得押注（一句话）

**把 4–5B 级「未来条件教师」蒸馏进 1–3B 单模型学生，并用子任务-进度头与延迟感知的分块/缓存执行把它跑稳；`action.pivot` 小基座只作为第二阶段增益，不碰步态。** 详细方案、伪代码、推导、实验设计、数据审计与风险见产物区。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · 第 1 轮（模型蒸馏 / 推理延迟 / 全身控制）

> 方案代号：**FADE**（Future-conditioned Adaptive Distillation & Execution，未来条件自适应蒸馏与执行）。检索日期：2026-12-31。所有外部事实附链接与日期；所有「预期/目标」均标为假设或实验计划，不是已取得的结果。本轮**唯一实测实验**是第 1 节的数据集元数据审计。

## 0. 方案总览

```
训练期（离线，不受单模型约束）
  示范 (o_t, a_{t:t+H}, f_{t+1:t+H}, p) ──► 未来条件教师 T（4–5B：MolmoAct2/WALL-OSS 初始化 + 未来帧/未来潜变量条件）
                                            │
                                            ├─ 动作 chunk a* / 未来潜变量 z* / 子任务阶段 q* / 完成进度 p*
                                            ▼ 蒸馏（动作 + 潜变量 + 阶段 + 进度 + 少步 flow）
推理期（单模型，远程 API）
  obs ─► 学生 S（1–3B：VLM + flow 动作专家 + 阶段/进度头）─► N 端口调度器（共享权重、per-port 状态隔离）
        └─► 固定 T_a 动作 chunk（左右臂/夹爪 + action.pivot）─► 评测器顺序执行 ─► 下一次 get_action
```

- **P0 组合**：`D1`（未来条件教师蒸馏）+ `T1`（子任务阶段/进度头）+ `L1`（固定 `T_a` 下的延迟选型、缓存复用、延迟鲁棒训练）+ `I1`（N 端口共享推理）。
- **P1 组合**：`D2`（反事实视频增广）、`W1`（`action.pivot` 探针与小基座主动补偿；腰动作 API 不暴露，不先验假设可独立控腰）、`H1`（人为干扰安全反射）。
- **不进入本轮主路径**：评测时大模型级联、步态/跌倒恢复、按任务专家（见第 7 节）。
- **合规底线**：推理期只有一个学生模型与一个共享后端；教师、未来帧、反事实生成器全部只在离线训练出现；`control_space` 只能用一种（joint 或 ee），不能混合。

---

## 1. 本轮实测：数据集元数据审计（2026-12-31）

### 1.1 方法

- 从 `https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset` 读取 32 个 repo，逐任务下载并解析 `meta/info.json` 与 `meta/stats.json`（HF API，检索 2026-12-31；全部 gated=False，最后修改时间约 2026-10-14）。
- 统计：episodes、总帧数、按 30 fps 折算小时、`action.waist_action_joint` 与 `action.pivot` 的均值/标准差/极差、`action.base_command` 与 pivot 的对应关系、相机与动作字段。未改动任何原始数据，未在真机/GPU 上训练。

### 1.2 32 任务逐项结果

| 任务 | Eps | 小时 | 腰 std 均值 (rad) | 腰最大活动范围 (rad) | pivot vx/vy 最大范围合计 | 备注 |
|---|---:|---:|---:|---:|---:|---|
| HangCup | 1043 | 1.8 | 0.013 | 0.145 | 0.003 | 时长最短；腰部几乎不动 |
| ArrangePlates | 1069 | 6.3 | 0.013 | 0.193 | 0.002 | |
| ArrangeTestTubes | 1004 | 5.0 | 0.017 | 0.192 | 0.083 | |
| ZipUp | 1006 | 3.9 | 0.018 | 0.177 | 0.373 | 有少量基座平移 |
| ColorArrangement | 1533 | 5.8 | 0.019 | 0.224 | 0.000 | episodes 最多；单条较短 |
| Unlock | 970 | 3.9 | 0.019 | 0.181 | 0.000 | episodes 最少档 |
| DisconnectEthernet | 1025 | 3.0 | 0.013 | 0.167 | 0.000 | |
| ConveyorSorting | 1049 | 3.6 | 0.015 | 0.129 | 0.029 | 腰范围最小 |
| FruitCollection | 1050 | 3.2 | 0.018 | 0.302 | 0.043 | |
| FoldTowel | 1053 | 7.5 | 0.030 | 0.333 | 0.164 | 腰/基座使用较多 |
| OrganizeBookshelf | 1027 | 2.9 | 0.016 | 0.230 | 0.204 | 基座平移；时长偏少 |
| FruitSorting | 1032 | 3.1 | 0.015 | 0.170 | 0.182 | |
| SpellRobot | 1018 | 8.8 | 0.016 | 0.185 | 0.096 | |
| OrganizePencilCase | 1024 | 5.8 | 0.018 | 0.278 | 0.091 | |
| OrganizeStationery | 1028 | 6.8 | 0.023 | 0.301 | 0.000 | |
| StackBowls | 979 | 2.7 | 0.015 | 0.163 | 0.177 | |
| StoreCups | 1025 | 5.6 | 0.015 | 0.169 | 0.294 | 基座平移明显 |
| **OrganizeTools** | 1032 | 7.2 | **0.061** | **0.876** | **0.772** | **全身/腰运动唯一明显离群任务** |
| PackDoll | 1060 | 5.8 | 0.018 | 0.245 | 0.133 | |
| PackBag | 1067 | 4.5 | 0.019 | 0.259 | 0.000 | |
| PackPhone | 1016 | 8.2 | 0.013 | 0.220 | 0.229 | 长时长 + 基座平移 |
| StoreEarphones | 982 | 6.6 | 0.018 | 0.207 | 0.045 | |
| StorePaddle | 1047 | 9.9 | 0.034 | 0.307 | 0.043 | 腰部次高 |
| PaperCupStacking | 969 | 3.7 | 0.017 | 0.191 | 0.000 | episodes 最少 |
| PickOutBatteries | 993 | 4.4 | 0.018 | 0.246 | 0.030 | |
| ToolboxStorage | 1064 | 11.1 | 0.016 | 0.217 | 0.060 | 时长最长 |
| PlugCharger | 1022 | 4.3 | 0.020 | 0.233 | 0.000 | |
| SyringeWaterTransfer | 1034 | 4.4 | 0.015 | 0.198 | 0.018 | |
| PlugInEthernet | 1009 | 4.6 | 0.016 | 0.247 | 0.000 | |
| PlacePhotoFrame | 1041 | 3.2 | 0.015 | 0.272 | 0.000 | |
| RemovePinnedNote | 1026 | 5.6 | 0.016 | 0.171 | 0.104 | |
| PourOutMedicine | 979 | 5.9 | 0.021 | 0.211 | 0.000 | |
| **合计** | **33,276** | **169.3** | — | — | — | 18,282,246 帧 @30fps |

### 1.3 审计结论（直接驱动设计）

1. **规模与不均衡**：33,276 eps / 169.3h；时长 1.8–11.1h，相差 6.2 倍；episode 数 969–1,533，相差 1.58 倍。长任务（ToolboxStorage 11.1h、StorePaddle 9.9h、SpellRobot 8.8h、PackPhone 8.2h）与短任务（HangCup 1.8h、StackBowls 2.7h）差距大，采样时按任务/阶段均衡。
2. **基座与腿几乎静止**：`pivot vx/vy` 在绝大多数任务中 std≈0、极差≤0.03；腿关节 std 均值约 0.035–0.057 rad。只有 OrganizeTools、FoldTowel、OrganizeBookshelf、ZipUp、StoreCups、PackPhone 等有少量基座平移。`angle_z` 极差常达 0.8–1.6 rad 但 std 极小，推断为开局/复位摆位，不是连续操作。
3. **腰部活动远小于臂部**：腰 std 均值 0.013–0.030 rad、最大范围约 0.13–0.33 rad；OrganizeTools 是唯一明显离群（std 0.061、范围 0.876 rad）。若做腰/全身，需要额外增广或仿真，不能仅靠原示范。
4. **API 不暴露独立腰动作**：数据集含 `action.waist_action_joint[3]`，但官方提交接口的动作表只有 `action.left_gripper`、`action.right_gripper`、`action.pivot[7]`、双臂（joint）或双臂 EE pose（ee）；**没有 `action.waist_action_joint`**。[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31。
5. **`pivot` 语义**：`action.pivot` 维度名 `[vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height]`；实测其 `vx,vy,angle_z` 与末位 `height` 的统计量与 `action.base_command[4]` 对应；`pivot_4` 在多数任务恒为约 0.15、`pivot_5` 恒为 0；`pivot_3` 仅在 OrganizeTools/FoldTowel 等有变化。**后三维不能先验当作腰关节**，必须先做探针（第 3.6 节）。
6. **字段/相机对齐**：数据集视频键是 `observation.images.head_stereo_left`、`head_stereo_right`、`wrist_left`、`wrist_right`；提交接口观测键是 `cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`。训练前必须建立映射并在 `obs_delta_indices` 中显式声明；接口只发送声明的键，未声明=不发送。
7. **载荷算术**（4 路 480×640×3 uint8）：raw 约 3.69MB/次请求；降至 240×320 约 0.92MB；8 台 × 2Hz 下 raw 约 59.0MB/s（≈472Mbps），240×320 约 14.7MB/s（≈118Mbps）；2 路 240×320 约 7.4MB/s（≈59Mbps）。若把 `T_a` 从 8 增至 16，请求率可近似减半（但见 3.4 的停顿约束）。
8. **数据粒度**：`info.json` 显示 LeRobot codebase v3.0、fps=30；观测含 `observation.state.lower_body[15]`、`waist_state_joint[3]`、左右 EE pose base `[6]`；动作还含 `action.action_torso[6]`、`action.action_d435[6]`、`action.lower_body[15]` 等。接口只暴露其中子集，训练目标必须对齐接口动作，不能把未暴露字段当监督标签直接输出。

### 1.4 载荷/延迟速算表（用于选型，不是实测网络结果）

| 方案 | 单请求载荷 | 每机器人 2Hz | 8 台 2Hz | 8 台带宽 |
|---|---:|---:|---:|---:|
| 4 路 480×640 raw | 3.69 MB | 7.37 MB/s | 59.0 MB/s | ≈472 Mbps |
| 4 路 240×320 | 0.92 MB | 1.84 MB/s | 14.7 MB/s | ≈118 Mbps |
| 2 路 240×320 + 状态 | 0.46 MB | 0.92 MB/s | 7.37 MB/s | ≈59 Mbps |

> 假设：uint8 RGB、未压缩、msgpack 开销忽略；实际随相机数/分辨率/请求率变化。若 `get_action` 的端到端延迟 `d` 大于 `T_a/30` 秒，有效周期由 `d` 决定而非 2Hz。

---

## 2. 创新点清单（持续迭代；每点含动机、差异、可行性、资源、步骤、风险）

### 2.1 总表

| ID | 优先级 | 核心假设 | 与现有方案差异 | 主要代价 | Kill 条件 |
|---|---|---|---|---|---|
| **D1** DreamTeacher 特权蒸馏 | P0 | 未来条件教师的知识可离线蒸馏进 1–3B 单模型，提升泛化与长程完成率 | 教师只用训练期未来帧/未来潜变量；评测时单学生，不部署 14B | 教师微调 + 蒸馏算力 | 离线动作/潜变量无增益，或真机 A/B 掉点 |
| **T1** 子任务-阶段-进度头 | P0 | 共享阶段 prompt + 自动阶段标签 + 进度头可复现 TabTabTab 的子任务增益且合规 | 不引入在线 orchestrator；把阶段/完成预测蒸进同一学生 | 自动分段与标注成本 | 阶段精度低或单模型联合训练互相干扰 |
| **L1** 延迟感知分块/缓存 + 延迟鲁棒训练 | P0 | 在固定 `T_a` 约束下，选型 + 缓存 + 尾部保持 + 延迟增广能降低停顿与动作异常 | 明确承认 T_a 静态；训练期模拟 stale obs；接口载荷最小化 | 少量训练/评测成本 | p95 不降或成功率因缓存掉点 |
| **I1** N 端口共享推理调度 | P0（工程） | 共享权重 + per-port 状态隔离 + 微批/优先级能满足 N 台并发 p95 | 参考实现的共享后端需自研并发与隔离；多数队可能每端口独立进程 | 1 台推理机 + 监控 | 并发时 p95 超标或串台 |
| **D2** 反事实视频增广蒸馏 | P1 | 真实视频编辑（背景/干扰/人手/未见物）比纯仿真更能迁移到 5 类泛化 | 不做全量 sim replay；保留真实机器人/接触，对不变编辑施加一致性损失 | 视频编辑与过滤算力 | 编辑质量差/标签错，真机无增益 |
| **W1** `pivot` 探针 + 小基座主动补偿 | P1 | `action.pivot` 的小范围 vx/vy/yaw/height 可扩大可达性/改善视角且安全 | 不做步态、不假设可独立控腰；先探针后训练 | 真机/仿真探针风险 | 探针表明基座被锁定或动作不可控 |
| **H1** 人为干扰安全反射 | P1 | 轻量入侵检测 + 停/撤/支撑可减少人干扰格的失败与损坏 | 替代旧 SocialNormNet/FallRecovery；仅安全反射+恢复 | 数据增广与真机测试 | 误报拖累正常任务或检测延迟过大 |
| X1 | 修剪 | 评测时教师级联/投机 | 可能违反单模型规则；延迟翻倍 | — | 规则明确允许前不做 |
| X2 | 修剪 | 全步态/跌倒恢复/按任务专家 | 数据缺失/合规风险/稳定性 | — | — |

### 2.2 D1 · DreamTeacher 未来条件特权蒸馏（P0，核心押注）

- **动机**：榜单头部 <30%，DreamZero 证明未来视频建模可带来 >2× 未见任务泛化，但 14B/双 GB200 不适合远程常驻（[项目页](https://dreamzero0.github.io/)、[论文](https://arxiv.org/abs/2602.15922)，检索 2026-12-31）。MolmoAct2 证明 5.4B VLA + 轻量动作专家可在 H100 约 180ms/次动作（horizon=10，缓存+CUDA Graphs 达 55.79Hz）（[Ai2 博客](http://allenai.org/blog/molmoact2)、[论文](https://arxiv.org/abs/2605.02881)，检索 2026-12-31）。把它们的「未来条件能力」在离线蒸馏进 1–3B 学生，是同时拿能力与延迟的路线。
- **与现有方案差异**：不是把大模型微调后直接上线，也不是只做动作标签 BC；教师输入包含示范未来帧 `f` 或世界模型生成的未来，输出动作 chunk、未来潜变量、阶段与进度；学生只看当前 obs，多任务头联合训练；推理时教师不存在，满足单模型。相比 TabTabTab 的在线 FLUX WAM + orchestrator，本方案把 WAM/orchestrator 能力压进单学生，避开在线双模型延迟与合规风险。
- **技术可行性**：中高。MolmoAct2（5.44B）/WALL-OSS（4B）开源权重与代码可作教师初始化；DreamZero 权重为 CC BY-NC（**商用/参赛许可需核对**），仅建议离线研究；学生可为 1–3B VLM + flow-matching 动作专家；数据集 169.3h/33k eps 足够微调；未来帧标签免费来自示范；进度标签可用规则（阶段/夹爪状态/目标变化）弱监督。主要不确定性是学生容量与未来条件泄漏（学生看不到未来，必须靠当前观测推断）。
- **所需资源**：
  - 数据：现有 32 个数据集（约 811GB，第三方转述，需以实际下载为准）+ 阶段/进度弱标签 + 反事实增广（D2）。
  - 算力：教师离线微调/推理约 4–8 张 A100/H100·天（粗估）；学生训练约 2–5 张 H100·天；至少 1 张 24–80GB GPU 做在线推理；2TB 存储。
  - 接口：学生输出必须严格遵守 `control_space`（joint 或 ee 二选一）、`T_a` 固定、每步带 `meta.token`（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。
- **落地步骤**：
  1. 建立 episode 级数据管线：32 任务、4 相机键映射、动作对齐、语言指令规范化；按 episode 切 train/val，禁止同 episode 泄漏。
  2. 教师改造/微调：在 MolmoAct2/WALL-OSS 上加入未来帧预测/未来特征重建辅助头，或直接从示范未来帧取潜变量；验证教师离线动作预测优于学生。
  3. 学生蒸馏：`L_action + λz L_latent + λp L_progress + λq L_phase + λd delay`；动作专家从多步 flow 蒸到 1–4 步（参考 DreamZero-Flash 的噪声调度思想，但保留 4 步教师目标）。
  4. 离线评测与消融：held-out episodes 上动作误差、阶段/进度准确率、少步掉点、延迟增广掉点；再仿真/真机。
  5. 真机 A/B：同机同任务配对，先单任务未计分通道，再全量 32 任务提交；监控 p95 与动作异常。
- **风险与缓解**：
  - 未来信息泄漏：教师依赖未来帧，学生不可见 → 限制未来 horizon、用动作 chunk 一致性/不确定性加权；严重时把教师未来条件改为「预测的未来」并加噪声。
  - 蒸馏掉点：DreamZero-Flash 单步相对 4 步掉约 9 个 progress 点（74% vs 83%）（[项目页](https://dreamzero0.github.io/)，检索 2026-12-31）→ 用 Flash 式噪声调度/一致性蒸馏，不盲目压到 1 步。
  - 教师许可/算力：DreamZero CC BY-NC 需核实；优先 MolmoAct2/WALL-OSS；教师只离线。
  - 学生容量不足：先蒸馏动作专家/潜变量，保留 VLM 冻结或 LoRA；三档 0.5B/1.5B/3B 扫描。
  - 评估噪声：100 episode 仍需约 12 分差距才可信（TabTabTab 经验）→ 配对多次运行、报告置信区间。

### 2.3 T1 · 子任务-阶段-进度头蒸馏（P0）

- **动机**：TabTabTab 公开结果中，子任务 prompt 对 π0.5 从 0/100 提到 31/100、进度 0.19→0.76；FLUX 从 0.08→0.50；完成检测从 17%→90%（[博客](https://tabtabtab.ai/blog/unibot-challenge)，检索 2026-12-31）。长程失败主要卡在阶段切换/完成判定，而评测只有整任务语言指令，没有阶段标签。
- **与现有方案差异**：不部署第二个 orchestrator 模型；把阶段分类、进度回归、完成检测作为**同一学生**的辅助头与内部 prompt，训练时用自动弱标签，推理时由学生自身或轻量规则切换阶段。阶段词表跨任务共享（reach / grasp / lift / move / align / insert / press / pull / release / place / wipe / fold 等），而非 32 套任务专家。
- **技术可行性**：中高。弱标签可来自：夹爪开合、末端轨迹分段、接触/速度停滞、物体相对位移、任务成功时刻反推；对少数难任务用离线 VLM/LLM 自动标注并人工抽检。32 任务共享原语可缓解 1.8–11.1h 的数据不均衡。不会增加推理模型数，只多几个轻量头。
- **所需资源**：数据标注脚本与抽检（1–2 人周）；训练算力增量 <20%；接口无变化；语言字段仍用原始整任务指令，阶段 prompt 作为模型内部条件（是否在观测里拼入由自测决定）。
- **落地步骤**：
  1. 定义 10–15 个共享阶段原语与每任务允许的阶段序列（从任务说明与示范自动归纳）。
  2. 自动分割示范：夹爪状态 + EE 轨迹/速度 + 物体位置变化（若有）→ 阶段标签；抽样人工验收。
  3. 用教师阶段/进度输出作为软标签，与学生动作头联合训练；进度预测用「距成功剩余步数/阶段完成度」回归。
  4. 推理：每个 chunk 预测当前阶段与进度；阶段切换阈值 + 迟滞；不确定时用整任务 prompt 回退。
  5. 消融：整任务 prompt vs 阶段 prompt、有无进度头、有无阶段标签；检查是否与 D1 冲突。
- **风险与缓解**：
  - 自动分段错误 → 先在小任务集（ArrangePlates、StackBowls、HangCup）验收，可视化抽检；错标任务不加阶段损失。
  - 阶段头漂移 → 迟滞/置信度门控/整任务回退；不改变安全动作空间。
  - 单模型联合训练互相干扰 → 共享 VLM 加 LoRA，阶段头与动作头分梯度缩放；先冻结骨干再联合。
  - 任务本身无清晰阶段（FoldTowel、OrganizeTools）→ 允许只用「进度头」或不分阶段。

### 2.4 L1 · 延迟感知分块/缓存 + 延迟鲁棒训练（P0）

- **动机**：远程 API、N 台并发；官方明确会记录每步延迟及其波动、动作统计规律并可能随结果展示，要求平滑稳定、避免异常（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。DreamZero 需异步推理/动作平滑才能稳（[项目页](https://dreamzero0.github.io/)，检索 2026-12-31）；TabTabTab 用「广告 16、内部规划 32、后半缓存」在 8 台并行下跑稳（[博客](https://tabtabtab.ai/blog/unibot-challenge)，检索 2026-12-31）。
- **与现有方案差异**：不把 chunk 长度当可在线改的参数（接口固定 `T_a`）；把延迟拆成**部署前选型**（按 p95 RTT/带宽/任务反应性选 `T_a`）、**运行期缓存与尾部保持**（固定 T_a 内可安全执行的动作预算）、**训练期延迟增广**（stale obs、非均匀 `obs_delta_indices`、时间差 token）。附加明确 SLO 与动作异常检查。
- **技术可行性**：高（工程为主）。接口支持 `obs_delta_indices` 选择/堆叠历史帧、`image_resize` 降分辨率；`T_a` 固定；`get_action` 每次返回 `(T_a,...)`；N 端口共享后端可自建。关键是不要声称能做接口不支持的在线变长 chunk。
- **所需资源**：无额外数据；1 台推理服务器 + 网络测量；少量训练（延迟增广）；本地 `run_server.py/run_client.py` 即可压测（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。
- **落地步骤**：
  1. 用本地 client 测 p50/p95/p99 RTT、推理耗时、排队、带宽；计算各 `T_a`（8/16/32）的停顿与反应性；选默认与保守两档。
  2. 观测裁剪：4 相机 240×320 起步；状态/夹爪/lower_body 只声明必要键；臂状态可栈 `[-2,0]`，图默认 `[0]`（若延迟增广有效再扩）。
  3. 内部规划 2×T_a、对外缓存复用；当进度头变化/视觉差异超阈值/检测到遮挡时提前重新规划（仍需等评测器下一次调用，不能插队）。
  4. 训练期延迟增广：随机 `δ∈[0,0.5s]`，替换/丢弃最新帧，动作目标对齐执行时刻；测试不同 `T_a` 的鲁棒性。
  5. 运行期安全：动作限幅/限速/异常值检测；超时或异常时返回保持/回撤轨迹（不改变形状与 token）。
- **风险与缓解**：
  - 缓存导致观测陈旧 → 只在视觉/进度变化小且置信度高时复用；变化大时重算；消融缓存命中率与成功率。
  - 降分辨率伤精度 → 240×320 与 320×480 对比；腕部相机优先保留分辨率。
  - 延迟增广导致保守/犹豫 → 与无增广配对比较，限制 δ 分布；目标是降停滞与异常，不掉成功率。
  - 打包/序列化开销 → 复用连接、msgpack 已用、避免每步重建；监控服务端排队。
  - 误以为能动态改 `T_a` → 代码层禁止；metadata 冻结并加启动断言。

### 2.5 I1 · N 端口共享推理与微批调度（P0 工程）

- **动机**：官方要求从 8765 起连续 N 个端口，N 台机器人随机顺序并发；允许共享模型但必须自行做并发调度与 per-port 状态隔离（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。若每个端口各载一份 5B/14B 模型，显存/延迟不可行；若能共享 1–3B 学生，成本大降。
- **与现有方案差异**：不是每端口独立进程，也不是简单全局队列；采用「N 个轻量 WebSocket 端点 + 1 个共享推理后端 + per-port episode 状态/缓存 + deadline-aware 动态合批/优先级」；状态（帧栈、阶段、缓存 chunk、进度）按端口隔离；`reset` 严格清空；每个请求带 token 校验与超时降级。
- **技术可行性**：高。参考实现已给出 `PolicyService/RemotePolicy` 与 msgpack-NumPy；共享后端可用单进程 asyncio + GPU 推理线程，或 Triton/ONNX Runtime 动态 batching；1–3B 模型在单张 24–80GB GPU 上可跑多路。若使用 14B 教师则不适合在线。
- **所需资源**：1 台多核 CPU + 1–2 张 GPU（视学生大小与 N）；压测脚本（N 个 `run_client` 并发）；日志/监控。
- **落地步骤**：
  1. 实现 N 个 websocket 端点 → 请求队列 → 共享模型；每端口独立 `state` 对象与锁，禁止全局历史。
  2. 预热模型/CUDA Graphs；按 batch=1/2/4/8 测延迟-吞吐曲线；设最大 batch 与 deadline（如排队超阈值直接返回保持/上一缓存 chunk）。
  3. 幂等与健康检查：端口探活、异常重启、token 校验、形状/NaN/超限动作拦截。
  4. 压测：N 路并发连续 100–500 轮，记录 p50/p95/p99、超时率、串台检查（各端口输入不同随机标识，验证输出不串）。
  5. 与 L1 联合：缓存策略在调度器层实现（按端口）；优先级给截止期更近的请求。
- **风险与缓解**：
  - 合批增加单请求延迟 → 限制 batch 或只在积压时合批；p95 SLO 优先于吞吐。
  - 串台/状态污染 → per-port 对象 + 单测；每次 reset 后校验状态；日志带 port_id/episode_id。
  - 显存/CPU 瓶颈 → 学生控制在 1–3B；FP16/BF16；图像 resize；必要时 2 副本分摊。
  - 与单模型规则冲突 → 所有端口共享同一权重版本；不按任务切模型；记录模型哈希。
  - 评测器网络抖动 → 超时保持/重试策略；不让服务端排队无限增长。

### 2.6 D2 · 反事实视频数据蒸馏（P1）

- **动机**：5 类泛化各占 2/10 次；未见物体/背景/干扰物/人为干扰格的示范覆盖远小于位置变化。TabTabTab 报告纯 sim replay 在真机无增益（[博客](https://tabtabtab.ai/blog/unibot-challenge)，检索 2026-12-31），因此更可靠的是**在真实视频上做保持接触不变的编辑**。
- **与现有方案差异**：不是全量换仿真，也不是简单颜色抖动；用分割/SAM/视频修复/世界模型编辑背景、干扰物、人手入侵、物体纹理；对不改动作语义的编辑加一致性损失（同一动作仍应输出）；对未见物体只做特征/潜变量层面的不变性，不盲目复用原动作标签（换物体接触几何变化时必须重标或过滤）。可选把教师未来预测与编辑后视频做一致性筛选。
- **技术可行性**：中。背景替换/干扰物/人手插入可用现成分割+修复/合成；物体替换与接触物理难，必须设过滤门槛（光流、接触区、末端轨迹一致性、失败检测）；算力有限时优先「背景/干扰物/人手」三轴（3/5 泛化成本最低）。
- **所需资源**：33k 示范视频；SAM/修复/生成模型或 API；离线过滤；2–4 张 GPU·天（粗估）；存储增广数据 1–2TB。
- **落地步骤**：
  1. 分割机器人/桌面/目标物；按 5 轴定义编辑模板；先做背景与桌上干扰物。
  2. 生成/编辑；自动过滤：机器人像素不变、接触区一致、光流/末端轨迹一致、语言仍成立；人工抽检 50–100 条。
  3. 学生加一致性损失 `λ_c ||π_S(edit(o))-π_S(o)||`（仅对不变轴）；编辑后作为延迟/遮挡增广也可复用。
  4. 按泛化轴在真机小样本 A/B；无效轴关闭。
- **风险与缓解**：
  - 标签不匹配（尤其未见物体/人手遮挡）→ 未见物体不做动作标签或只做潜变量对齐；人手入侵专门进 H1。
  - 生成伪影 → 严格过滤 + 人工抽检；宁可少不可错。
  - 镜面/光照/相机参数改变导致 domain gap → 保持机器人/相机内参不变，只改局部。
  - 泛化轴验证成本高 → 每次只加一个轴，逐个开/关。

### 2.7 W1 · `action.pivot` 探针 + 小基座主动补偿（P1，受接口限制）

- **动机**：数据审计显示基座/腿几乎静止，但多数任务仍是桌面伸手操作；若目标在桌面边缘/遮挡，理论上 `action.pivot` 的 vx/vy/yaw/height 可小范围调整基座或下蹲，扩大工作空间与视角。但 API 不暴露独立腰动作，`pivot_3..5` 语义未知，所以必须先证明可控性与安全性。
- **与现有方案差异**：不做步态或跌倒恢复；不把数据集 `waist_action_joint` 当作接口可输出；先做**探针实验**确定 `action.pivot` 每一维实际映射的物理关节/基座命令及评测器是否执行，再只训练小范围残差。若基座被锁定或动作危险，关闭 W1，仅保留 H1 手臂反射。
- **技术可行性**：低–中（高不确定性）。`action.pivot` 在接口动作表中是 shared 键，说明需要返回；但评测是否执行/如何执行未知。数据里 `pivot_4≈0.15`、`pivot_5≈0` 在多数任务恒定，若推理时发送这些常数可能被忽略；改变它们是否安全未知。需要真机/单任务测试通道，风险高。
- **所需资源**：单任务未计分测试通道/仿真；URDF/运动学（若可获得）；安全员；小规模 GPU；时间 ≥2 周。
- **落地步骤**：
  1. 离线核对：对每个任务比较 `pivot` 与 `base_command`、`lower_body`、`waist_state_joint` 的逐帧关系；用少量 raw episode 做相关/回归，确认 `pivot_3..5` 候选物理量。
  2. 单变量探针：在安全约束下发送小幅 `pivot` 各维变化（其余动作保持零/保持），观察机器人基座/躯干/腰部与相机画面；先仿真后真机，必须有急停。
  3. 若确认可安全控小基座：定义安全包络（`|v|,|yaw|,|Δh|` 小、速度限制、稳定性检查），训练残差头或仅做规则补偿（伸手够不到时前移/下蹲）。
  4. 若不可控：W1 关闭，数据审计结论仍保留（作为「全身无数据」证据），把时间转投 D1/T1/L1。
- **风险与缓解**：
  - 基座移动导致跌倒/碰撞/相机标定变化 → 小步长、软限位、急停、先仿真；只在明确允许时上真机。
  - `pivot` 语义误判 → 逐维探针 + 可视化，不做多变量同时试探。
  - 评测器忽略 pivot/锁定基座 → 探针立即暴露；走 kill 条件。
  - 动作分布偏移 > 示范 → 用 URDF/仿真生成反事实标签，或在动作后处理里只做小幅修正。

### 2.8 H1 · 人为干扰安全反射（P1，旧 SocialNormNet/FallRecovery 的轻量替代）

- **动机**：人为干扰是 5 类泛化之一（每任务 2/10 次，合计 64/320 次）；当前头部成功率 <30%，遇到人手遮挡/拿物体/推臂时可能继续执行造成碰撞或任务不可逆。旧稿的重型社会规范图网络/跌倒恢复无 UniBot 数据支撑。
- **与现有方案差异**：在人手进入工作区/遮挡腕相机/外力扰动时触发轻量反射：暂停/双臂回撤/保持/（若 W1 可用且安全）小基座后退；遮挡解除后尝试恢复当前阶段（由 T1 进度头判断）。不是完整社交规范建模，只服务评分与安全。
- **技术可行性**：中。检测可用相机差分/遮挡检测/现成手部检测器/学生 VLM 特征分类；误报是最大风险。反射可做成动作后处理（安全层）而不新增模型权重，满足单模型。切换延迟受 `T_a` 限制：chunk 越长反应越慢，需与 L1 联合选短 `T_a` 或尾部保持。
- **所需资源**：增广/真实人手干扰视频（可用 D2 插入合成）；少量真机测试；安全员；训练增量小。
- **落地步骤**：
  1. 定义干扰事件：手进入桌面工作区、遮挡相机、抓走目标物、推机器人手臂。
  2. 用 D2 合成或少量真实录制做检测头/规则；设定保守阈值减少误报。
  3. 反射策略：停（保持当前关节/夹爪）、撤（手臂回撤到安全 home）、等（观察若干步）；恢复由阶段/进度头决定；若 W1 验证安全才加基座后撤。
  4. 与 L1：干扰时清除动作缓存，只执行保持/回撤；用短 `T_a` 或尾部保持快速响应。
  5. 评测：无干扰格误报率、干扰格成功率/过程分、是否造成二次碰撞。
- **风险与缓解**：
  - 误报停顿拖慢正常任务 → 高置信触发 + 迟滞；只在检测到手/遮挡持续若干帧才触发。
  - 真机恢复动作不可逆（如已经掉物）→ 优先安全保持，不强行恢复；记录失败阶段。
  - 检测延迟大于 chunk → 与 L1 联动；不能声称解决物理上反应不及的情况。
  - 数据缺 → 合成 + 小样本真实；先做规则版再学习版。

---

## 3. 形式化与伪代码

### 3.1 符号

- `o_t`：接口当前观测（4 相机 + 臂/夹爪/下体状态 + 语言）；`a_{t:t+H}∈R^{H×D_a}`：动作 chunk；joint 模式 `D_a = 7+7+1+1+7 = 23`（左右臂+夹爪+pivot），ee 模式 `D_a = 6+6+1+1+7 = 21`；`p`：进度/阶段标签；`f_{t+1:t+H}`：训练期未来帧（推理不可见）；`z`：未来/动作潜变量；`T_a`：接口固定 chunk 长度；`T_a` 与内部规划 `H` 可不同（`H = m T_a`）；`Δt = 1/30 s`；`d`：端到端延迟；`N`：机器人/端口数。

### 3.2 蒸馏目标

- 教师：`π_T(a_{t:t+H}, z, q, p | o_t, f_{t+1:t+H})`（未来条件；`q` 阶段）。
- 学生：`π_S(a_{t:t+H}, z, q, p | o_t)`。
- 损失：
  \[
  \mathcal L = \mathcal L_{\text{action}}(a,\hat a) + \lambda_z \mathcal L_{\text{latent}}(z, \mathrm{sg}(\hat z)) + \lambda_q \mathrm{CE}(q,\hat q) + \lambda_p \mathrm{CE/BCE}(p,\hat p) + \lambda_d \mathcal L_{\text{delay}} + \lambda_c \mathcal L_{\text{consistency}} .
  \]
  - 动作损失：flow matching（教师多步/学生少步）或 L1/Huber 对教师动作 chunk；联合时先冻结/对齐再端到端。
  - `sg`：stop-gradient；`L_latent` 用余弦/MSE；学生只从 `o_t` 预测未来潜变量，不能输入未来帧。
  - 少步化：DreamZero-Flash 的噪声调度说明单步会掉点（74% vs 83% progress，[项目页](https://dreamzero0.github.io/)，检索 2026-12-31）；采用「教师多步目标 + 学生 1–4 步 + 一致性项」，保留 4 步回退档。
  - 延迟损失：见 3.4；反事实一致性：见 2.6。

### 3.3 伪代码 1：D1 教师-学生蒸馏

```python
# Offline only. Teacher sees future frames; student never does.
for batch in loader:                         # episodes aligned to interface actions
    o, a, f_future, q, p, meta = batch
    with torch.no_grad():
        z_t, a_t, q_t, p_t = teacher(o, f_future, lang=meta.lang)
        z_t = normalize(z_t)
    z_s, a_s, q_s, p_s = student(o, lang=meta.lang)
    a_warped = align_to_execution_time(a, batch.delay)   # delay-robust target
    loss = action_loss(a_s, a_t, a_warped)
         + lz * latent_loss(z_s, stopgrad(z_t))
         + lq * ce(q_s, q_t) + lp * progress_loss(p_s, p_t)
         + ld * delay_loss(student, o, meta.delay)
    loss.backward(); opt.step()

# Few-step action expert: distill multi-step flow teacher to 1/2/4 steps
for batch in loader:
    teacher_traj = flow_sample_teacher(cond=student_cond(o), steps=8)
    for k in [1, 2, 4]:
        student_traj = flow_sample_student(cond=student_cond(o), steps=k)
        consistency_loss(student_traj, stopgrad(teacher_traj))
```

### 3.4 延迟模型与伪代码 2：固定 `T_a` 下的 L1 执行

接口事实：`action_chunk_size=T_a` 固定；每次返回 `(T_a,...)`；评测器顺序执行完整 chunk 后才再次调用（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。

- 单步控制周期 `Δt=1/30s`；若延迟 `d`，请求周期约
  \[
  \tau(T_a,d)=\max(T_a\Delta t,\ d)+\epsilon_{\text{overhead}}.
  \]
  当 `d > T_a Δt` 时评测器在 chunk 执行完后需等待补动作，产生停顿/陈旧观测风险。
- 部署前按 p95 延迟与带宽选择：
  \[
  T_a^*=\arg\min_{T_a\in\{8,16,32\}}\ \mathbb E[\text{stall}(T_a,d)] + \lambda\,\mathbb E[\text{reactivity}(T_a)] + \mu\,\text{payload}(T_a) .
  \]
  例（仅代入公式的算例，不是网络实测）：30Hz 下 `T_a=8/16/32` 对应 0.267/0.533/1.067s；若 p95 RTT=0.5s，`T_a=8` 会停顿约 0.23s，16/32 可覆盖；若 p95=1.0s，32 步才基本覆盖；若 p95=1.5s，需优化网络/推理或接受停顿，或确认是否可缩短其他开销。
- 运行期：缓存 `T_a` 尾块；在固定 chunk 内可按进度/不确定性把尾部动作置为保持/安全（形状仍 `T_a`）；不能提前触发下一次 `get_action`。
- 延迟增广：采样 `δ`，用 `o_{t-δ}` 或丢弃最新帧/非均匀历史栈训练，动作目标对齐 `t+δ`；增加时间差特征。

```python
def get_action(obs):
    state = per_port_state[port_id]
    state.push(obs)
    o = select_and_stack(state, metadata["obs_delta_indices"])
    o = resize_images(o, metadata["image_resize"])

    # Cache reuse only when observation/phase stable; otherwise replan.
    if state.cached_actions is not None and state.can_reuse(o, metadata):
        chunk = state.cached_actions
    else:
        # Plan H = 2*T_a internally; serve T_a at a time.
        a_full, z, phase, progress = student.sample(o, steps=student_steps)
        chunk = a_full[:T_a]
        state.cached_actions = a_full[T_a:2*T_a]
        state.phase, state.progress = phase, progress
    chunk = safe_postprocess(chunk, state, phase, progress)  # clamp, jerk, NaN, hold tail
    return {"meta.token": TOKEN, **to_action_dict(chunk, control_space)}
```

### 3.5 伪代码 3：T1 阶段/进度训练与切换

```python
PHASES = ["reach","grasp","lift","move","align","insert","press","pull","place","release","wipe","fold","other"]

def infer_phase_labels(episode):
    # weak supervision: gripper events + EE motion + object displacement + terminal success
    segs = segment_by_gripper_and_motion(episode.actions, episode.state)
    labels = map_to_shared_phases(segs, task_spec=episode.task)
    progress = 1.0 - remaining_distance_or_steps(episode, labels)
    return labels, progress

# Student has action expert + phase head + progress head, one backbone.
loss_phase = ce(phase_logits, phase_labels)
loss_progress = mse(progress_pred, progress_target)
loss = loss_action + l_phase*loss_phase + l_progress*loss_progress + l_latent*loss_latent

# Runtime: hysteresis to avoid flapping; fallback to whole-task prompt if high entropy.
def next_phase(phase_logits):
    p = softmax(phase_logits)
    if max(p) < conf_thresh: return "fallback_whole_task"
    if argmax(p) != state.phase and p[argmax(p)] > switch_thresh:
        state.phase = argmax(p)
    return state.phase
```

### 3.6 伪代码 4：W1 `pivot` 探针（先验证后训练）

```python
# Stage 0: offline correlation on raw episodes
for task in TASKS:
    compare(action.pivot[:, [0,1,2,6]], action.base_command[:, [0,1,2,3]])
    correlate(action.pivot[:, 3:6], action.waist_action_joint, action.lower_body)
    detect whether pivot_3/4/5 are constant in task

# Stage 1: local/sim probe; one dimension at a time; E-stop required
safe_zero = nominal_pivot()             # copy dataset-typical constant, not garbage
for dim in [0,1,2,3,4,5,6]:
    for delta in small_schedule[dim]:  # tiny magnitude, one dim only
        send_chunk(arms=hold_current, grippers=hold, pivot=safe_zero with dim+=delta)
        observe base/waist/camera; record stability, collision, drift
        if unstable or collision: abort_dim(dim)

# Stage 2: only if Stage 1 confirms a safe controllable subset
# Learn residual r(o, target) with bounds:
#   |vx|,|vy|,|yaw| <= bounds; height in demo envelope; no leg gait
# Train on demo + kinematic/sim counterfactual labels; safety projection at runtime.
```

### 3.7 伪代码 5：D2 反事实筛选

```python
def make_counterfactual(ep, axis):
    mask = segment_robot_table_objects(ep)
    edit = editor(ep, mask, axis)            # bg / distractor / human-hand / object texture
    ok = (
        robot_pixels_unchanged(ep, edit, mask.robot) and
        contact_region_consistent(ep, edit) and
        ee_trajectory_consistent(ep, edit) and
        language_still_valid(ep, edit) and
        detector_quality(edit) > thresh
    )
    return edit if ok else None

# Invariance for edits that preserve action: L_consistency = ||pi_S(edit(o)) - pi_S(o)||
# For unseen objects / physical changes: DO NOT reuse action labels blindly;
# use latent alignment or relabel via teacher + human check.
```

### 3.8 伪代码 6：H1 安全反射（单模型动作后处理）

```python
def safe_postprocess(chunk, state, phase, progress):
    chunk = clamp_and_rate_limit(chunk, state.last_action)
    if detect_human_intrusion(state.obs_history) or detect_occlusion(state.obs_history):
        state.clear_cache()
        return hold_or_retract_trajectory(state, horizon=T_a)
    return remove_action_outliers(chunk, state)
```

---

## 4. 接口工程方案

### 4.1 metadata 与动作返回（对齐官方 README）

```python
metadata = {
    "control_space": "joint",                    # 或 "ee"；二选一，不能混
    "obs_delta_indices": {
        "observation.language": [0],
        "observation.images.cam_left_high": [0],
        "observation.images.cam_right_high": [0],
        "observation.images.cam_left_wrist": [0],
        "observation.images.cam_right_wrist": [0],
        "observation.state.left_arm": [-2, 0],
        "observation.state.right_arm": [-2, 0],
        "observation.state.left_gripper": [0],
        "observation.state.right_gripper": [0],
        "observation.state.lower_body": [0],      # 可用则用；不用则从字典删掉以减少载荷
    },
    "image_resize": {
        "observation.images.cam_left_high": [240, 320],
        "observation.images.cam_right_high": [240, 320],
        "observation.images.cam_left_wrist": [240, 320],
        "observation.images.cam_right_wrist": [240, 320],
    },
    "action_chunk_size": 16,                     # 部署前按 RTT/任务选型后冻结
    "token": TOKEN,
}
# joint 返回：action.left_arm (T_a,7), action.right_arm (T_a,7),
#            action.left_gripper (T_a,1), action.right_gripper (T_a,1),
#            action.pivot (T_a,7), meta.token: TOKEN
# ee 返回：左右 ee_pose_gripper_base (T_a,6) 替代左右臂 joint；其余同上
```

- 注意：`image_resize` 的键必须已出现在 `obs_delta_indices`；观测键未声明就不发送（只发声明的键）；`observation.language` 的偏移列表必须恰为 `[0]`；`token` 同时在 metadata 与每步 `meta.token`；`reset()` 每 episode 调用（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。
- 相机映射：训练数据 `head_stereo_left/right`、`wrist_left/right` → 接口 `cam_left_high/right_high/left_wrist/right_wrist`；在数据加载器里显式映射并断言尺寸/通道/归一化一致。
- `action.pivot` 默认先用数据集均值/典型值（多数任务 `pivot_4≈0.15`、`pivot_5≈0`、height≈0.735），但**必须探针确认**后再决定是否置常数/输出学习值；不要直接送全零（与数据分布不符）。

### 4.2 N 端口拓扑与调度

```
评测器 N 台机器人（随机顺序、并发）
  ├─ ws://host:8765 ─┐
  ├─ ws://host:8766 ─┤ per-port endpoint + per-port State
  └─ ...             ├─► Deadline-aware scheduler (max batch, priority, timeout)
                     └─► Shared Student (one weight version; CUDA Graphs/warmup)
                           └─► outputs returned to each port; state isolated
```

- 端口必须从 8765 起连续 N 个；N 赛前公布；不能多暴露或少暴露（[README](https://github.com/unitreerobotics/unibot_submission)，检索 2026-12-31）。
- 共享权重而非按任务/端口分模型；每个端口独立 `reset()`、历史栈、缓存 chunk、阶段/进度状态；日志带 port_id/episode_id/模型哈希。
- 服务端记录：每步请求/响应时间、排队时间、推理时间、载荷、动作 min/max/NaN/跳变、缓存命中、阶段切换、超时降级；与评测器记录一致。

### 4.3 单模型合规检查表

- [ ] 评测期只加载一个学生权重版本；教师/未来帧/反事实编辑器不在在线路径。
- [ ] 不使用按任务路由到不同模型/LoRA 专家。
- [ ] 所有端口共享同一模型（允许共享后端）；N 端口只是副本/共享推理，不是多模型。
- [ ] `control_space` 单一；`T_a` 固定；动作只含接口允许的键与 token。
- [ ] 内部阶段头/进度头是同一学生网络的辅助头，不是独立模型；若单独小网络，需在提交前确认规则口径（保守起见做成头）。
- [ ] 若使用任何开源权重，核对许可（尤其 DreamZero 的 CC BY-NC 仅离线研究）与竞赛规则。

---

## 5. 实验设计（离线 / 仿真 / 真机）

### 5.1 待检验假设

- **H1（D1）**：未来条件教师蒸馏的学生，在 held-out 场景与真机上优于同规模直接 BC/微调 VLA，尤其未见物体/背景。
- **H2（T1）**：阶段/进度辅助训练与内部阶段条件提升长程完成率与完成检测，且不增加模型数。
- **H3（L1）**：延迟增广 + 固定 `T_a` 选型 + 缓存减少停顿/动作异常；在 p95 延迟下不降低成功率。
- **H4（W1，仅当探针通过）**：小范围 `pivot` 补偿在边缘/遮挡任务提升过程分，不影响稳定性。
- **H5（H1 干扰）**：安全反射降低人为干扰格失败/二次碰撞，无干扰格误报可控。

### 5.2 基线

1. BC（学生规模，直接动作 chunk，无蒸馏/无未来条件/无辅助头）。
2. 直接微调开源 VLA（MolmoAct2/WALL-OSS 同等数据；如算力允许）。
3. 学生 + D1（无 T1）。
4. 学生 + T1（无 D1）。
5. 学生 + D1 + T1 + L1（完整 FADE）。
6. 延迟增广/缓存各开/关；`T_a ∈ {8,16,32}` 交叉。
7. W1/H1 各自开/关（若进入）。

### 5.3 数据切分与指标

- 切分：episode 级 train/val；语言指令保留官方原句；按任务分层，不把同 episode 帧拆到两边；额外构建 held-out 场景（不同背景/物体实例）做泛化轴自测，尽量复用官方 5 轴定义。
- 离线指标：动作 MAE/Huber（按臂、夹爪、pivot 分项）、未来潜变量余弦、阶段准确率/切换延迟、进度 MAE/完成检测 AUC、少步 flow 掉点。
- 在线指标：成功率（主）、总平均步骤分、过程进度、5 类泛化分轴成功率、每次请求 p50/p95/p99 延迟与波动、停顿率、动作异常率（NaN/超限/跳变）、缓存命中率、带宽、显存、串台次数、超时率。
- 评测一致性：官方 10 次/任务×32=320 次；单任务 10 次方差极大（TabTabTab 提到 17% flip、约 12 分差距才可信，[博客](https://tabtabtab.ai/blog/unibot-challenge)，检索 2026-12-31）。内部先跑每策略 ≥100 episode 的配对基准，报告 95% CI/配对检验；最终按官方口径汇总。

### 5.4 分阶段计划（估算）

| 阶段 | 内容 | 产出/门槛 | 预估 |
|---|---|---|---|
| M0 | 接口跑通、数据审计、相机映射、本地 client 延迟基线 | 无 ACTION REJECTED；p95 基线 | 1 周 |
| M1 | BC/微调基线 + 延迟增广 + T 阶段弱标签 | held-out 基线；阶段抽检 | 2–3 周 |
| M2 | D1 教师未来条件 + 学生蒸馏（1–3B 扫描） | 离线增益 + 少步不掉点 | 3–4 周 |
| M3 | T1 + L1 + I1 联调、N 端口压测 | p95/串台/异常达标；真机单任务 | 2–3 周 |
| M4 | 真机 A/B 与泛化轴（D2/H1 按收益开关） | ≥100 episode 配对结果 | 3–4 周 |
| M5 | 全 32 任务提交、失败复盘、剪枝 | 一轮完整榜单结果 | 1–2 周 |

> 资源估计：教师离线 4–8 GPU·天、学生训练 2–5 GPU·天、在线 1–2 张 24–80GB GPU、2TB 存储；均为规划估算，不是承诺。

### 5.5 结果记录模板（未填 = 未做，防造假）

| 实验 | 配置 | N | 成功率 | 步骤分 | 过程分 | p95 RTT | 备注 |
|---|---|---:|---:|---:|---:|---:|---|
| 数据审计 | 32 repos metadata | 33,276 eps | — | — | — | — | 见第 1 节（已实测） |
| M0 接口 | 本地 server/client | — | — | — | — | 待测 | 待做 |
| M1 基线 | 待定 | — | — | — | — | — | 待做 |

---

## 6. 风险登记表

| 风险 | 阶段 | 触发信号 | 影响 | 缓解/止损 |
|---|---|---|---|---|
| 违反单模型规则（教师/多模型/按任务专家） | 全 | 在线调用 >1 权重或任务路由 | 取消资格/结果无效 | 教师只离线；辅助头同网；合规清单；赛前向官方确认口径 |
| 未来信息泄漏，学生学不会 | D1 | 离线动作误差不降、真机无增益 | 浪费算力 | 限未来 horizon；预测未来+噪声；教师无未来对照消融 |
| 少步 flow 掉点 | D1/L1 | 1 步明显低于 4 步 | 成功率下降 | Flash 式噪声调度；保留 4 步档；查延迟预算后再压步 |
| 学生容量不足 | D1 | 3B 仍欠拟合 | 上限低 | 冻结 VLM+训动作专家；特征对齐；试 4B 级 |
| 缓存陈旧 | L1 | 进度/视觉变化大仍复用 | 失败/碰撞 | 变化阈值+置信门控；消融命中率；异常时重算 |
| 接口/相机不一致 | 全 | 动作被拒/图像错位 | 直接失败 | 本地 client 验证；显式映射；形状/分辨率断言 |
| 网络抖动/并发排队 | I1 | p95 超标/超时 | 停顿、动作异常 | 预热；限制 batch；deadline 降级；2 副本；压测 |
| 串台/状态污染 | I1 | 不同端口输出相同/历史泄漏 | 评测崩塌 | per-port 状态；reset 单测；port/episode 日志 |
| `pivot` 不可控或危险 | W1 | 探针漂移/跌倒/相机错位 | 安全/失败 | 先离线+仿真；小步长；急停；否则 kill |
| 自动阶段标签错 | T1 | 阶段可视化不符 | 负迁移 | 小任务先验收；错标任务不加阶段损失；回退整任务 |
| 反事实伪影/标签错 | D2 | 接触/轨迹不一致 | 学坏 | 严格过滤；未见物体只潜变量；逐轴 A/B |
| 人为干扰误报/漏报 | H1 | 正常停或干扰继续 | 掉分/碰撞 | 高置信+迟滞；合成+真机小样本；优先安全 |
| 评估噪声 | 全 | 单任务波动大 | 错误结论 | 配对 ≥100 episode；CI；不拿单次 10 跑定论 |
| 许可（DreamZero CC BY-NC 等） | D1 | 商用/参赛条款不明 | 不能使用 | 优先 Apache/开放权重；核实后再用 |
| 算力/时间不够 | 全 | M2 超期 | 无完整提交 | 先保 P0 的 BC+T1+L1 可提交版本；D1 增量开关 |

---

## 7. 上一轮（第 3 轮）修剪记录

| 旧点 | 处理 | 理由 |
|---|---|---|
| CEPH-G-H（腕部相机 / 人形 / 双手） | **保留精神，重写为 UniBot 接口事实** | 4 相机含腕部双目、G1 人形、双手任务真实存在；但旧证据（ANYMal C、Human3.6M）不适用。 |
| VSHI / DTMC | **暂不沿用** | 上轮文本中与 UniBot 桌面操作无直接证据链；本轮资源集中到 D1/T1/L1/I1。 |
| PoseIntentNet（姿态-意图递归映射） | **降级/修剪** | 不做独立网络；若需要，只作为学生视觉特征/可及性辅助 token。 |
| FallRecovery（跌倒逆向恢复） | **删步态恢复，降为 H1 支撑/回撤反射** | 数据腿部几乎静止、无跌倒示范；接口不保证基座可动；风险高收益低。 |
| SocialNormNet（社会规范图网络） | **删除，替换为 H1 轻量人为干扰反射** | 桌面赛唯一相关泛化是 human interference；图网络过重且无数据。 |
| 按任务专家 / 多模型混用 | **禁止** | 违反通才单模型规则（官方手册，检索 2026-12-31）。 |
| ANYMal C、Human3.6M 等外部类比 | **删除** | 与 UniBot 任务/平台无关，不能作为设计依据。 |

---

## 8. 来源清单（全部检索日期：2026-12-31）

1. UniBot 世界挑战赛官网：`https://unibot.unitree.com/`；赛题页：`https://unibot.unitree.com/challenges.html`。
2. 官方提交接口 README（metadata、观测/动作表、token、N 端口、交互质量）：`https://github.com/unitreerobotics/unibot_submission`（已读 raw README，2026-12-31）。
3. 官方手册（Feishu，经 `r.jina.ai` 部分获取）：中文 `https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`；英文 `https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`。
4. 官方排行榜：`https://unibot.unitree.com/leaderboard.html`（实时页受防护，2026-12-31 仅取到「Coming Soon」/搜索索引快照 29.7/28.5/27.9）。
5. 数据集 collection：`https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`；逐任务 `https://huggingface.co/datasets/unitreerobotics/G1_Dex1_<Task>/resolve/main/meta/info.json` 与 `.../meta/stats.json`（本轮实测 33,276 eps / 18,282,246 frames / 169.3h）。
6. TabTabTab 博客（2026-12-18）：`https://tabtabtab.ai/blog/unibot-challenge`（正文提取自页面 JS；31.6%/52.1、8 台、子任务 prompt、缓存 16/32、sim2real、17% flip、约 12 分差距）。
7. MolmoAct2：`https://arxiv.org/abs/2605.02881`；`https://allenai.org/blog/molmoact2`；模型卡 `https://huggingface.co/allenai/MolmoAct2`（5.44B、180ms/790ms、55.79Hz、约 37×）；MolmoAct 初代 `https://arxiv.org/abs/2508.07917`。
8. WALL-OSS：`https://arxiv.org/abs/2509.11766`；`https://huggingface.co/x-square-robot/wall-oss-flow`；`https://huggingface.co/x-square-robot/wall-oss-0.5`（4B、Qwen2.5-VL-3B + 动作 MoE/flow matching）。
9. DreamZero：`https://dreamzero0.github.io/`；`https://arxiv.org/abs/2602.15922`；`https://github.com/dreamzero0/dreamzero`（14B、150ms/2×GB200、7Hz、Flash 74% vs 4 步 83%、H100 server 约 3s、CC BY-NC）。
10. 小模型先例：`https://github.com/palontologist/unibot-muscle-memory`（0.8M、CPU 约 15ms/chunk、pivot 置零）。
11. UniFoLM/Unitree 开源入口：`https://huggingface.co/unitreerobotics`（部分需登录，具体权重许可待核实）。

---

## 9. 本轮结论（一句话）

**先做 `D1` 未来条件教师蒸馏 + `T1` 子任务/进度头 + `L1` 固定 `T_a` 延迟鲁棒执行 + `I1` N 端口共享调度，把单模型学生跑成可复现的 30%+ 基线；`D2`/`H1` 按泛化轴增益开关，`W1` 先做 `action.pivot` 探针、不通过就砍掉；不走步态与评测时多模型级联。**
<!-- ARTIFACT:END -->