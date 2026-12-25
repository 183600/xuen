<!-- IDEA:START -->
# 灵感循环 · UniBot 赛道 · 迭代 2（灵感词：隐私保护 / 多传感器融合 / 低延迟推理）

> 检索日期：2026-12-25。承接上一版「运动学 / 价值对齐 / 深度学习」的种子清单，本轮不推倒重来：保留并收口 B1，保留 B2，新增 C1/C2/C3，合并 B4/B7/B8/B10，降级 B6，归档 B5。研究对象仍是宇树 UniBot 世界挑战赛（Unitree G1、32 项桌面任务、5 类泛化 × 每任务 10 次、单次 ≤180s、单模型通才赛道）。

> **先纠偏：真实榜单仍未公布。** 截至 2026-12-25，`leaderboard.html` 仍被「Coming Soon」遮罩；`leaderboard_data.json` 的 `"generated_from": "gen_leaderboard.py"`、页面注释 `"The real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the overlay"`，以及占位任务名与 HF 32 任务集不一致（例如 "Open Pill Bottle" 不在 HF 32 任务中），共同证明首页的 29.7%、28.5% 等数字是**随机占位**。Runs 与 Details 页也标注「占位视频」。因此「榜首 <30%」不能当作真实头部成绩；下面把占位名当作竞品路线画像，把公开论文/模型卡当作可核验的代理证据，不把不同任务集的成功率直接横比。

## 一、先核实：五条影响判断的事实（均检索于 2026-12-25）

1. **数据资产比上一版记录更具体**：HF collection 共 32 个任务仓库，实际 **33,276 episodes**（官网口径 32,000 / 169 小时；逐任务 969–1,533 episodes），LeRobot v3.0、AV1 480×640@30fps、Apache-2.0。观测为头部双目（`head_stereo_left/right`，已校正）+ 双腕彩色（`wrist_left/right`），状态含双臂 7-DOF、双夹爪开度、lower_body 15 维、EE pose 等。`meta/info.json` 给出了头部双目内参、畸变与 **R/T，且 `rectified: true`**；双腕只有彩色相机内参，**未给出手腕相机到夹爪的外参**。来源：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset 、https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json 。
2. **接口的硬约束**：单 policy（`metadata`/`get_action`/`reset`）；`control_space` 在 `joint|ee` 中互斥；`obs_delta_indices` 同时决定「发哪些键」与「每键时序叠帧」；`image_resize` 在评测端先缩放；`action_chunk_size` 是握手时固定的 `T_a`，返回的 chunk 会顺序执行到评测端再次调用 `get_action`——**policy 不能在 chunk 中途看到新帧，也不能撤回已返回的后半段动作**。官方记录每次响应时延、波动与动作统计规律，可能随成绩展示。部署需暴露 N 个连续端口，共享后端必须并发安全且跨端口状态隔离。来源：https://github.com/unitreerobotics/unibot_submission 。
3. **真实榜单缺位**：首页表格与 `leaderboard_data.json` 是占位，排行榜页本身为空；详情页视频是 "Placeholder video"。来源：https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/leaderboard_data.json 、https://unibot.unitree.com/runs.html 、https://unibot.unitree.com/details.html?model=MolmoAct2&task=Toolbox+Storage&user=DexHacker 。
4. **最相关的公开代理证据**：G1 上的 POT-VLA 用「持久 3D 对象 token + 几何谓词校验」把 8 类真机任务从 39/80 提到 71/80；未见物体 6/10→9/10，位置/布局偏移 5/10→9/10，**执行中途扰动 4/10→8/10**；但它用的是头部 RGB-D、单视角和手写角色表，不是本赛的已校正双目+双腕+Dex1，也未报告时延或隐私设计。来源：https://arxiv.org/abs/2607.18016。
5. **两条相邻路线已给出强信号**：①立体视觉/跨视角融合：StereoVLA 报告真实实验绝对成功率 +33.4%，StereoPolicy 双目融合优于 RGB-D，EATR-Stereo 在 33-DoF 人形上主导视+辅助视角路由取得 60% 全任务成功、严重遮挡恢复 80% vs 30%；②低延迟：Reflex 报告 2.58× 加速、50Hz 流式推理；FASTER 把 π0.5 的首动作延迟压到约 62ms、平均反应延迟从 303ms 降到 112ms；WE-Dream 的 action-only 推理在 RTX 5090 上约 260ms（联合视频-动作 751ms）；StreamingVLA 报告 2.4× 延迟加速。不同基准不可直接外推，但方向一致：**感知几何、对象状态与推理时序，正是当前 VLA 的缺口。** 来源：https://roboticsconference.org/2026/program/papers/88/ 、https://arxiv.org/abs/2605.09989 、https://arxiv.org/abs/2608.17453 、https://proceedings.mlr.press/v306/guo26l.html 、https://arxiv.org/abs/2603.19199 、https://arxiv.org/abs/2612.10741 、https://arxiv.org/abs/2603.28565 。

补充：占位画像对应的公开原型包括 MolmoAct2（动作推理 + 自适应深度重算 + 流匹配动作专家，2026-05）、Wall-OSS-0.5（4B VLA、20+ 本体预训练，15 项真机任务平均进度 60.5%，但 Pencil Case Packing 仅 18.5%）、DreamZero（14B 视频扩散世界-动作模型，7Hz，强 OOD 但失败常源于视频生成误差）；它们都未被官方确认为参赛者，成绩也来自各自任务集。来源：https://arxiv.org/abs/2605.02881 、https://arxiv.org/abs/2605.30877 、https://arxiv.org/abs/2602.15922 。

## 二、三个灵感词，三种「翻译」

- **隐私保护 = 边界设计，不是提分项。** 本赛没有隐私排行榜，而且评测端仍会把原始观测发到你的端口；你无法改变上游采集，只能控制「进入服务后如何被使用」。可落地的是：原始画面只在内存、零留存、不落盘、不送第三方 API；测试观测绝不回流训练；人在画面中只被处理为运动/占据掩码，不建身份特征；对外日志只留符号化失败标签与对象 token 统计。刚出现的 VLA 梯度反演工作提醒：机器人状态、指令与图像会共同泄露动作，所谓「只共享梯度」并不自动安全（https://arxiv.org/abs/2612.15873 ）；具身 AI 的隐私-效用权衡也不该被当成单个模块的附带项（https://proceedings.mlr.press/v306/fan26k.html ）。这些都不直接加分，但能降低合规/信任风险，并顺带减少带宽。
- **多传感器融合 ≠ 把四路图拼在一起。** 真正的增量是异构传感器的**互补与互相拆台**：已校正头部双目给出米制尺度；双腕给出接触附近的抗遮挡局部视角；关节/EE/夹爪/lower_body 给出本体几何与接触事实；时间维给出「物体是否被挪走」。把它们维护成按任务角色索引的持久 3D 对象账本，再用跨模态残差（双目重投影、头-腕 3D 不一致、FK 与 EE 不一致、夹爪指令与开度不一致）触发重感知。融合的价值不在「输入更多」，而在「冲突可见」。
- **低延迟推理 ≠ 只把模型量化。** 在这个接口上，反应时间由两段组成：推理时延 τ，加上 chunk 的不可打断执行盲区 `T_a·Δt`。若按数据 30Hz 估算，`T_a=8` 的盲区已是 267ms，`T_a=16` 是 533ms；再加上推理时延，人把物品挪走后，机器人可能还在执行旧动作。低延迟因此是一个**反应预算分配问题**：选 \(T_a\)、图像分辨率/叠帧、缓存粒度、量化/蒸馏与并发策略，同时压 p99 和抖动；它既影响「人为干扰 / 传送带」轴的得分，也影响官方记录的交互可信度。

## 三、对「头部方案」的判断：没有实榜，只能看公开代理

| 公开代理路线 | 做法与公开证据 | 对本赛的启示与瓶颈 |
|---|---|---|
| 动作推理 VLA（MolmoAct2） | 空间推理骨干 + 流匹配动作专家；用逐层 KV-cache 与自适应深度重算降低推理开销 | 方向对，但仍是「单模型黑盒 + 大视觉塔」；没有持久对象状态；未在 UniBot 上验证 |
| 大规模预训练 VLA（Wall-OSS-0.5） | 4B、20+ 本体、百万级轨迹；15 项真机任务平均进度 60.5%；但 Pencil Case Packing 18.5% | 预训练能买来泛化先验，**买不来**双手形变/细粒度接触；正好对应 UniBot 的 OrganizePencilCase / FoldTowel / ZipUp |
| 世界-动作模型（DreamZero） | 14B 自回归视频扩散，7Hz 实时闭环；开放环境泛化强 | 视频生成误差会直接变成动作误差，重模型时延高；在线 best-of-N 不划算 |
| 通用 VLA 基座（π0.5 / GR00T N1.5） | 强语义与通用操作基座；但在对象状态扰动、接触丰富任务上仍出现「静默前进 / 误判完成」 | 需要外部的对象状态记忆与几何校验，而非只换更大 backbone |
| 持久对象状态 + 谓词（POT-VLA） | 在 G1 上联合对象 token 与几何谓词校验；39/80→71/80；扰动 4/10→8/10；消融显示 token 本身贡献最大，verifier 提供残差增益 | **最贴近本赛的证据**；但仍依赖 RGB-D/SAM3/角色表，且未有双目+双腕、时延与隐私设计 |

共同瓶颈收敛为五条：①**对象状态漂移**（模型以为物体还在原处）；②**扰动反应慢**（chunk 盲区 + 无重感知触发器）；③**接触丰富/双手/形变**（插入、拉链、倒注、注射器、折毛巾）；④**外观/背景/未见物品 OOD**；⑤**尾部时延与多端口并发**（官方可信度记录）。隐私是第六项、但不是排序键：它是工程边界与信任成本。

## 四、清单的深化与修剪（v2）

| 编号 | 决策 | 本轮变化 |
|---|---|---|
| C1 ★ | 新增·首选 | 跨相机-本体持久 3D 对象账本 + 传感器冲突门；吸收 B4/B7 |
| B2 ★ | 保留·深化 | ee 意图 + IK/腰部/碰撞接地；新增「安全重感知 chunk」作为不可达/冲突时的合法输出 |
| C2 ★ | 新增·首选 | 低延迟反应栈 + \(T_a\)/分辨率/缓存/量化联合预算；合并 B8/B10 |
| B1 ◐ | 保留·收口 | 官方得分点未公开，PRM 改为「进度头 + 几何谓词」；best-of-N 仅离线选 checkpoint，不上在线关键路径 |
| B3 | 保留·修剪 | 只做背景/干扰物/位置增广；未见物品主要交给 C1 的对象角色与留出集 |
| B6 | 降级 | 世界模型只做离线反事实增广；不在线 rollout/打分，避免 14B 级延迟 |
| B9 | 保留·低优先 | 单任务通道失败归因；只留符号标签，不存原始视频 |
| C3 | 新增·合规低优先 | 零留存隐私边界 + 匿名人类干扰信号；不包装成提分点 |
| B4/B7 | 并入 C1 | chunk 不可中途截断；干扰恢复只能在下一 chunk 边界执行 |
| B8/B10 | 并入 C2 | 快慢系统与 chunk 长度不是两个问题，而是同一个反应预算问题 |
| B5 | 归档·待 R1 | 多 adapter/MoE 合规边界不明，投入产出比低 |

**为什么把主线从 B1×B2 改成 C1×B2×C2**：B1 的官方得分点仍不可得，过程奖励可能对齐错；且在线 best-of-N 会直接把时延和抖动放大。相比之下，C1 有 POT-VLA 的直接真机证据，B2 有接口原生 ee 空间与 7-DOF+腰部冗余，C2 决定这些能力能否在人挪动物体后的一个 chunk 内真正生效。三者是「看清对象状态 → 把意图投影成可执行动作 → 在反应预算内闭环」的一条链。

## 五、形式化小件（484–489，延续前轮编号）

484. **持久 3D 对象账本**：\(\mathcal M_t=\{m_t^k\}_{k=1}^{K}\)，\(m_t^k=(\rho_k,\hat p_t^k,\hat\Sigma_t^k,\hat e_t^k,\hat R_t^k,v_t^k,c_t^k,\text{src}_t^k)\)，角色 \(\rho_k\in\{\text{target},\text{destination},\text{support},\text{distractor}\}\)；融合后投影为对象 token \(z_t^{obj}=T(\mathcal M_t)\)，动作策略条件化为 \(\hat a_t=\pi_\theta(o_t,s_t,z_t^{obj})\)。遮挡时保留角色槽但降低 \(v_t^k,c_t^k\)，不把「看不见」当成「已完成」。
485. **冲突门**：\(d_t=\sum_j\lambda_j\rho_j\)，包含双目重投影/光度残差、头-腕对象 3D 不一致、FK 与 EE 报告不一致、夹爪指令与开度不一致、时序预测残差；当 \(d_t>\delta\) 或 \(c_t<c_{\min}\)，在**下一 chunk 边界**返回安全重感知/撤离 chunk \(a_{t:t+T_a}=\mathrm{SafeReobserve}(q_t)\)；约束误触发率 \(\le\varepsilon_{fp}\)。
486. **反应预算**：\(R_{\text{worst}}=\tau_{\text{infer}}+T_a\Delta t\)，\(\mathbb E[R]=\tau_{\text{infer}}+\tfrac{1}{2}T_a\Delta t\)；若 \(\Delta t=1/30\)，\(T_a=8/16\) 的盲区为 267/533ms。\(T_a\) 是 metadata 固定值，不能按阶段切换；只能选一个折中点并优化 \(\tau\) 与尾部分布。
487. **交互可信度**：\(\operatorname{p99}(\tau_{get\_action})\le B_{lat}\)、抖动与动作离群率进入官方可能展示的记录；对内以「p99/抖动/动作异常率」为硬约束，官方阈值待 R5。
488. **隐私边界**：原始帧驻留内存时间 \(\approx0\)、不落盘、不出租户；跨进程只传 \(z_t^{obj}\) 与必要局部裁剪；人类只留运动/占据掩码；评测观测不进入训练。它是约束，不是排序指标。
489. **联合目标**：\(\max\mathbb E[\text{Score}]\ \text{s.t.}\) 487 的时延/抖动、488 的隐私边界、R1/R2 合规；本轮押注 \(\arg\max=\mathrm{C1}\times\mathrm{B2}\times\mathrm{C2}\)。

## 六、下轮迭代纪律

- **深化**：先在 PlugCharger 与 FoldTowel 两个任务各取约 100 episodes，用 `meta/info.json` 的双目 K/R/T 做离线深度与 3D 误差审计；用 UnifoLM-ER-1/SAM2 抽关键帧角色做 C1 最小账本；用参考 server 做 C2 的时延瀑布（msgpack 解码/预处理/视觉塔/动作头/后处理）与 \(T_a=4/8/16\) 扫描。
- **修剪**：若透明/反光物体（注射器、试管、插头）使双目深度空洞严重，C1 退化为「头部 2.5D 角色槽 + 手腕局部验证」，不强行做稠密点云；若官方不允许内部多 adapter，B5 永久归档；若 WMA-0 申请受阻或延迟超标，B6 只保留离线增广或删除；若 C2 在单卡上压不进队内 p99 预算，先减相机/叠帧与蒸馏动作头，不牺牲 T_a 的反应性。
- **准入判据**：每个点仍须回答「提高 32 任务平均成功率/步骤分，或降低交互可信度/合规风险」；C3 只按第二类准入，不占主线资源。

**本轮最大风险（一句话）**：C1 依赖的立体深度在透明/反光物体上会出空洞，手腕外参又未随数据发布；一旦真机标定/校验过不了，C1 可能退化成昂贵的 2.5D 检测器，而 C2 的低延迟也无法弥补错误的对象状态。

**一句话押注**：**C1 跨相机-本体持久 3D 对象账本**，以 **B2 运动学接地**执行、以 **C2 低延迟反应预算**闭环——这是当前公开证据最强、且与 UniBot 四相机+本体状态+不可打断 chunk 接口最贴合的组合。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · 迭代 2（隐私保护 / 多传感器融合 / 低延迟推理）

> 检索日期：2026-12-25。以下外部链接均于当日检索；本区整体覆盖上一版产物区，保留 B1–B10 编号脉络，新增 C1–C3。研究结论用于队内方案筛选，**不是**官方规则解释；比赛规则、得分点、排行榜与部署约束以官方后续发布为准。

## 0.1 一页事实卡

| 项 | 已核实内容 | 来源（2026-12-25 检索） |
|---|---|---|
| 赛事 | 宇树 UniBot 世界挑战赛；机器人 Unitree G1；单次 ≤180s；通才单模型赛道；世界模型/VLA 均可 | https://unibot.unitree.com/ |
| 任务 | 32 个桌面操作任务，8 个自然簇；每任务 5 类泛化测试（变化 ≠ 每类都是全新任务，R2 需核实） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| 数据量 | HF collection 实时统计 33,276 episodes（官网口径 32,000 / 169 小时；约 969–1,533 episodes/任务）；LeRobot v3.0；Apache-2.0 | 同上；https://unibot.unitree.com/ |
| 观测 | 头部双目 `head_stereo_left/right` + 双腕彩色 `wrist_left/right`；AV1 480×640@30fps | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/README.md |
| 几何标定 | 头部双目已 rectified，`meta/info.json` 含 K、畸变和 R/T；腕相机仅有内参，**无 wrist-to-EE 外参** | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json |
| 本体状态 | 双臂 7-DOF、双夹爪开度、lower_body 15 维、EE pose（base/torso 系）；数据含 `state_d435` 等，在线接口观测列表含 EE/关节/gripper/lower_body 等 | https://github.com/unitreerobotics/unibot_submission |
| 动作 | `joint` 16 维或 `ee` 12 维，二者在握手 metadata 中只能选一个；可带 pivot 7 维控制腰部 | 同上 |
| 接口硬约束 | `obs_delta_indices` 同时选键和叠帧；`image_resize` 可降采样；`action_chunk_size` 为固定 metadata；返回的 chunk 顺序执行，**不能中途观察或撤回** | 同上 |
| 并发与可信度 | 暴露 N 个连续端口；允许共享推理但须并发安全、跨端口状态隔离；官方记录时延、波动与动作统计规律 | 同上 |
| 榜单 | 真实排行榜未发布；首页表格、`leaderboard_data.json` 和详情页视频均为随机占位 | https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/leaderboard_data.json |
| 官方规则细节 | 得分点/权重、交互可信度展现方式、隐私与日志政策、腕外参、测试预约等未公开或需登录；列为 R1–R9 | 见 0.9 |

## 0.2 榜单纠偏：为什么不能写「榜首 <30%」

- `leaderboard.html` 仍覆盖「Coming Soon」；`runs.html` 中有成绩行但详情视频标注 "Placeholder video"；`details.html?...` 的说明字段直接写 "Placeholder text describing the model's approach..."。
- `leaderboard_data.json` 的顶层元数据为 `"generated_from": "gen_leaderboard.py"`；页面源码注释写明 "randomly-generated leaderboard ... rendered here purely to sit (blurred) behind the overlay"。
- 首页占位行包含真实模型名（MolmoAct2 29.7% avg task progress / 39.0% success、DreamZero 25.9 / 36.2、π0.5 28.2 / 37.4、Wall-OSS-0.5 21.4 / 33.2 等），但**数值是随机生成**；占位任务名还出现 "Open Pill Bottle"，而 HF 实际 32 任务中没有该任务；这进一步佐证其为占位数据而非真实评测结果。
- 结论：这些行只可当作「大概会有人用 VLA / WMA / 大模型基座」的路线画像，不能用于推断真实 SOTA 成功率、泛化差距或胜负手。真实比较要等 R7；在此之前以公开论文和模型卡为准，并标注其任务集不同、不可直接横比。

## 0.3 接口给了哪些自由度，哪些是硬约束

| 接口项 | 机制 | 对方案的约束与机会 |
|---|---|---|
| `control_space` | `joint` 16 维或 `ee` 12 维，二选一 | EE 更利于跨任务泛化；关节空间更利于接触打磨。B2 以 ee 为基线，用 IK/腰部/碰撞层映射到关节；同一轮不能动态切换 |
| `obs_delta_indices` | 每个观测键给一组相对索引，决定发哪些键以及时间叠帧 | 可主动少发或堆叠；例如语言 `[0]`、图像 `[0]`、本体状态 `[-2,0]`。C2 的输入预算在这里分配；C1 需要双臂关节 + EE + lower_body 做 FK 对账 |
| `image_resize` | 评测端按 `[H,W]` 或 `[H,W,channels]` 预处理 | 降低带宽/视觉塔耗时；但不能把腕部精度牺牲到看不清插头/针头；须按任务与相机扫描 |
| `action_chunk_size` | metadata 固定 `T_a`；评测端顺序执行到下次调用 | **不能中途截断/撤回 chunk**；C1 的冲突响应只能在下一 chunk 边界；C2 要联合选 \(T_a\) 与推理时延 |
| `pivot` | 7 维腰部位姿，可与 ee/joint 同时输出 | B2 用腰部零空间扩大可达域、抬高/前倾观察；也是安全撤离/重观察的执行器 |
| 4 路相机 | 接口有头部 `cam_left_high/cam_right_high` 与腕部 `cam_left_wrist/cam_right_wrist` | 头部双目提供米制 3D；腕部做近距离局部验证；D435 图像未在在线接口列表，不能依赖 |
| N 端口 | 从 8765 起连续；每端口一台真机完整交互 | 可共享视觉/动作权重，但必须每端口独立缓存、账本与 `reset`，禁止跨端口串状态；C2 要做并发压测 |
| 可信度记录 | 官方记录时延、时延波动、动作统计规律，可能随结果展示 | 不能靠乱发动作/超时赌分；C2/C3 把 p99、抖动、动作异常率、有限值检查列为硬约束；是否直接扣分待 R5 |
| policy 类 | `metadata` 属性、`get_action(obs)`、`reset()` | 最简结构；无独立 start/stop 钩子，可在首次调用或 reset 初始化；每端口需要独立实例或隔离状态 |

## 0.4 真实 32 任务与 8 簇（修正旧版重复计数）

| 簇 | 数量 | 任务（HF 仓库名后缀） | 主导技能 |
|---|---:|---|---|
| 插入/连接 | 4 | PlugCharger, PlugInEthernet, DisconnectEthernet, Unlock | 6-DoF 对齐、接触、力/位姿微调 |
| 堆叠 | 2 | StackBowls, PaperCupStacking | 放置稳定性、双臂协同、语义次序 |
| 排列/整理 | 9 | ArrangePlates, ArrangeTestTubes, ColorArrangement, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, PlacePhotoFrame, SpellRobot | 类别/属性排序、长程规划、非刚性/细长物体 |
| 收纳/抓放 | 7 | StoreCups, StoreEarphones, StorePaddle, PickOutBatteries, FruitCollection, FruitSorting, ToolboxStorage | 抓取多样性、容器约束、属性分组 |
| 包装/装填 | 3 | PackDoll, PackBag, PackPhone | 多阶段放置、袋子/盒子形变、空间关系 |
| 变形/悬挂 | 3 | FoldTowel, ZipUp, HangCup | 双手形变物体、拉链接触、挂钩对齐 |
| 倒注/液体 | 2 | PourOutMedicine, SyringeWaterTransfer | 透明/反光物体、倾倒控制、双手配合 |
| 动态/剥离 | 2 | ConveyorSorting, RemovePinnedNote | 传送带时变、剥离、扰动恢复 |
| 合计 | **32** | 与 HF collection 一致；不含占位 "Open Pill Bottle" | — |

来源：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （2026-12-25 检索）。实际仓库统计 33,276 episodes 与官网口径 32,000 略有差异，以仓库实时元数据为准。

## 0.5 v2 清单：决策总表与卡片

### 决策总表

| ID | 决策 | 一句话 | 主要依据 |
|---|---|---|---|
| C1 ★ | 新增·首选 | 跨相机-本体持久 3D 对象账本 + 传感器冲突门 | POT-VLA 真机消融；StereoVLA/EATR；本赛四相机+本体状态 |
| B2 ★ | 保留·深化 | ee 意图 + IK/腰部/碰撞接地；不可达/冲突时输出安全重感知 chunk | 接口原生 ee 动作；G1 冗余关节；chunk 不可中断 |
| C2 ★ | 新增·首选 | 低延迟反应栈与 \(T_a\)/输入/缓存/量化/并发联合预算 | Reflex/FASTER/WE-Dream/StreamingVLA；官方可信度记录 |
| B1 ◐ | 保留·收口 | 进度头 + 几何谓词；best-of-N 只离线，不上在线关键路径 | 官方得分点未公开；在线 best-of-N 放大时延 |
| B3 | 保留·修剪 | 背景/干扰物/位置增广，服务泛化而非追新 | 数据背景/物体有限；WALL-OSS 等预训练不解决细粒度 |
| B6 | 降级 | 世界模型只做离线反事实增广，不做在线 rollout | DreamZero 7Hz/14B；视频误差→动作误差 |
| B9 | 保留·低优先 | 单任务通道符号化失败归因，不存原始视频 | 与 C3 隐私边界一致；成本低 |
| C3 | 新增·合规低优先 | 零留存/数据最小化/人类匿名占据表示 | VLA 梯度反演；隐私-效用；非提分项 |
| B4/B7 | 并入 C1 | 干扰恢复在 chunk 边界；对象账本+角色槽 | Q4 的「截断」不可实现；角色化 3D 状态 |
| B8/B10 | 并入 C2 | 快慢系统与 chunk 长度是同一反应预算问题 | 官方固定 chunk + 时延记录 |
| B5 | 归档·待 R1 | 多 adapter/MoE 合规边界不明，暂缓 | 单模型边界待澄清；尚无尽早收益 |

### C1 ★ 跨相机-本体持久 3D 对象账本（SW-3DOL）

- **动机与缺口**：VLA 的失败常不是「不会做」，而是「记错物体在哪、是否已被挪走、是否真完成」。POT-VLA 在 Unitree G1 + Dex3 + 头部 RGB-D 上用持久 3D 对象 token + 几何谓词把 8 类任务从 39/80 提到 71/80；未见物体 6/10→9/10、布局偏移 5/10→9/10、执行中途扰动 4/10→8/10；消融显示对象 token 主导收益，verifier 提供残差增益（https://arxiv.org/abs/2607.18016 ）。本赛无法使用 D435，但恰有已校正头部双目、双腕、EE/关节/lower_body，接口还能选择键与叠帧——这使 C1 可作为 B2 与 VLA 之间的状态层。
- **与已有方案差异**：不是「加大模型」，也不是「多相机拼图」；是维护按角色索引的 3D 账本。相对 POT-VLA 的差异：①无 RGB-D 依赖；②头部双目 + 双腕 + 本体多源；③显式跨模态冲突门驱动重观察；④对外仅存匿名对象 token，适配隐私边界；⑤直接对接固定 chunk 和 N 端口。
- **技术路径**：
  1. 角色槽 \(\rho\in\{\text{target},\text{destination},\text{support},\text{distractor}\}\)，语言/离线 VLM 只用于初始分配；在线轻量跟踪，不依赖在线 SAM3。
  2. 头部双目做立体匹配/校正后深度，得到 base 系米制 3D 质心、框、朝向估计；腕部先作为近距离可见性/接触/夹爪状态验证，**在缺失 wrist-to-EE 外参时不盲目融合腕部 3D 到 base 系**（先改用 FK+近似手眼标定，再逐步收紧）。
  3. 状态字段含位姿、协方差/置信度、可见度、上次观测时间、速度、来源与角色；遮挡时保留槽但降权，不把「看不见」等同「完成」。
  4. 跨模态残差：双目重投影/光度、头-腕 2D 对应或粗略 3D 一致性、FK-EE 一致性、关节/夹爪指令-回报一致性、时序预测残差；进入冲突门。
  5. 输出对象 token 给单模型 VLA（优先 LoRA/小 adapter；若 R1 禁止额外模块，退化为结构化 prompt token）。token 带角色、相对 EE 与关键支撑面的位置、尺度/可见度；不携带人脸/身份信息。
- **可行性**：已有可复用件——StereoVLA 立体几何-语义融合、StereoPolicy 双目融合、EATR-Stereo 主导+辅助视角路由、POT-VLA 对象状态、UnifoLM-ER-1 作离线特征/标签源（https://roboticsconference.org/2026/program/papers/88/ 、https://arxiv.org/abs/2605.09989 、https://arxiv.org/abs/2608.17453 ）。未解决的是保留位姿在插头/针头/透明容器上的精度、Dex1 夹爪的开合与遮挡建模、以及在线算力占用。
- **所需资源**：1 张 24–48GB GPU 可离线做校验；在线只保留轻量 tracker + 深度（目标 <50ms，实测量化）；250–500 episodes 离线审计；需 1 个手眼标定流程与 1 套对象/角色标注规则。
- **落地步骤**：P0 角色/坐标/单位与 token schema → P1 在 PlugCharger、ArrangeTestTubes、FoldTowel 各约 100 episodes 上审计 3D 与角色 → P2 离线 VLA 条件化对比 → P3 冲突门离线拼接测试 → P4 单任务通道真机 A/B → P5 接入 B2 的安全重感知与 N 端口。
- **主要风险与止损**：透明/反光物（注射器、试管、插头）立体空洞；腕外参缺失；角色初始错误；误检导致频繁退缩；额外时延。若 V1 中目标物体 3D 中位误差 >5cm、或冲突门误触发 >10%、或相对基线无单任务收益，则 C1 退化为「头部 2.5D 角色槽 + 腕部局部验证」，不做稠密 3D。
- **准入判据**：在至少 2 个任务上提高成功率/步骤分，或在同等成绩下显著降低扰动后的失败/时延；否则不占主线资源。

### B2 ★ 解析运动学接地层（保留并深化）

- **动机**：VLA 给的是图像空间里的粗糙意图；G1 双臂 7-DOF + 3-DOF 腰部 + 1-DOF 夹爪是冗余系统，直接回归关节/EE 增量容易出现超限、奇异、桌面穿透、双手互撞、姿态漂移。解析运动学层提供安全、可解释的「最后一公里」。
- **具体做法**：
  1. 以 `control_space="ee"` 为基线：策略输出左右 EE 6-DoF 增量 + 夹爪；B2 做 EE→关节 IK，带关节限位、速度/加速度限幅、奇异回避与腰部零空间；保留姿态先验（插头保持轴线、倒注保持容器口朝向等任务可选配置，不硬编码全任务）。
  2. 用 lower_body/基座姿态做重力与桌面平面估计；对桌面/盒壁做简化胶囊/平面碰撞检查，发现不可达或碰撞时弯回可达姿态。
  3. **安全重感知 chunk**：当 C1 冲突门触发或 IK 目标不可达时，返回一个长度为 \(T_a\) 的保守 chunk（撤离/抬腕/张开夹爪/保持/利用腰部抬眼），把「重新看清」安排在下一 chunk 边界；不尝试在已发出 chunk 中途撤销动作。
  4. 输出前做有限值、NaN/Inf、幅度、速度连续性检查；夹爪指令与当前开度差过大时降速；异常回退到保持或撤离。
- **可行性**：G1 运动学/关节限位公开；上一轮已构建初步层；接口原生支持 pivot 7 维；数据有 EE/关节/lower_body 可做 FK 对账。B2 不需要 GPU。
- **资源与步骤**：1–2 人日；P0 URDF/限位/坐标校验 → P1 IK + 零空间 + 碰撞 → P2 重感知/保持回退 → P3 离线回放动作 sanity → P4 单任务通道验证。
- **风险**：URDF 与真机零位/夹爪传动空隙、IK 局部解、腰部 cos 奇异、桌面碰撞假设不准、过度保守拖慢任务。需要真机小幅标定与限速。
- **与 C1/C2 的关系**：C1 给对象状态与冲突触发，B2 把动作变成安全可执行轨迹，C2 确保在预算内返回；B2 不能修复错误的语义目标，因此仍需 C1 与 VLA 的分工。

### C2 ★ 低延迟反应栈与反应预算（合并 B8/B10）

- **动机**：在 turn-based 接口里，用户挪动物体后，损失来自「推理时延 + 已发出 chunk 的不可打断执行」。如果只在模型侧做量化，而仍用 \(T_a=32\)，反应仍可能慢半秒以上；反过来，盲把 \(T_a\) 缩到 1 会让调用次数、抖动与动作碎片化恶化。官方又可能展示时延、波动与动作统计规律，因此 p99 与抖动必须当一等约束。
- **公开证据**：Reflex 用流式 flow-matching/一致性缓存取得 2.58× 加速与 50Hz 稳定闭环；FASTER 把 π0.5 首动作时延压到约 62ms、平均反应时延从 303ms 降至 112ms；WE-Dream 的 action-only 推理在 RTX 5090 上约 260ms（对比联合视频-动作 751ms）；StreamingVLA 报告 2.4× 延迟加速；MolmoAct2 用逐层 KV-cache 与自适应深度重算降算力（https://proceedings.mlr.press/v306/guo26l.html 、https://arxiv.org/abs/2603.19199 、https://arxiv.org/abs/2612.10741 、https://arxiv.org/abs/2603.28565 、https://arxiv.org/abs/2605.02881 ）。这些不是 UniBot 基准，但共同证明「缓存、早停、动作专用推理、稀疏观测」是有效杠杆。
- **反应预算**：\(R_{\text{worst}}=\tau_{\text{infer}}+T_a\Delta t\)，\(\mathbb E[R]=\tau_{\text{infer}}+\tfrac12T_a\Delta t\)。若按数据 30Hz 假设 \(\Delta t=1/30\)s（评测控制频率待 R8 核实）：\(T_a=4\) 盲区 133ms、\(8\) 为 267ms、\(16\) 为 533ms，另加推理时延。\(T_a\) 固定在 metadata，不能按阶段切换；首版建议在 8 附近，与 \(T_a\in\{4,8,16\}\) 对照，再定生产值。队内暂定 p99 目标 ≤250ms（待 R5 校准）。
- **技术路径**：
  1. 观测预算：头部双保分辨率/只调编码器输入，腕部做分辨率/叠帧扫描；语言只发一次/缓存；本体状态用 `[-2,0]` 保持速度信息；不发送未用键。
  2. 计算预算：语言 embedding 与静态任务提示缓存；视觉塔用 TensorRT/FP8 或 INT8（先对比精度）；动作头用 flow-matching 少步/一致性/action-only，逐层 KV-cache；离线蒸馏小动作头；避免在线 best-of-N 与动态视频 rollout。
  3. 服务预算：每端口独立状态 + 有界锁；共享视觉编码可用小批/微批，但为 p99 设上限；预热所有 kernel；超时返回上一个安全 chunk/保持，不能阻塞下一端口；禁止逐请求重编译。
  4. 安全与可信度：返回前检查 NaN/Inf、范围、速度跳变；chunk 内做平滑；记录每端口 p50/p95/p99 与队列时间，用于 V4。
- **所需资源**：1 张推理 GPU + 1 套本地 mock server；1–2 周 profiling；量化与蒸馏需额外 1–2 周；不依赖外部 API。
- **风险**：分辨率/步数/量化导致精度回退；共享并发反而增加尾延迟；\(T_a\) 太小使动作不连续或调用风暴；\(T_a\) 太大失去反应性；官方若按动作统计判异常，大幅裁剪需复核。
- **准入判据**：在单任务真机或高保真回放中，p99 与扰动恢复至少一项显著改善且成功率不降；否则只保留观测裁剪与缓存，不引入复杂加速。

### B1 ◐ 进度头 + 几何谓词（保留但收口）

- **决定**：保留「步骤分需要细粒度进度监督」的判断，但把原 B1 的 PRM + 在线 best-of-N 收口。官方得分点/权重未公开（R2），过程奖励可能对齐错误；在线 best-of-N 会把 C2 的时延与抖动放大。
- **做法**：用 C1 对象 token + 本体状态 + 上一 chunk 动作训练轻量进度头（2 层 MLP/GRU），预测 5–7 个几何谓词（目标-目的地对齐、插入深度、夹爪闭合、物体位移、放置稳定、接触/力反馈代理）与完成概率；仅用于离线 checkpoint/阈值选择、失败样本筛选、训练加权，以及给 C1 冲突门提供辅助分数。VLA-RL Trajectory Verifier for G1 已验证「用物理真值验证轨迹奖励」可提升策略，但其依赖仿真/验证器，不能直接当在线打分器（https://arxiv.org/abs/2609.22309 ）。
- **成本/风险**：离线小；谓词标签噪声与任务差异大；容易在未见物体上校准失真。若不能通过 V2/V3 的增益验证，则只保留离线分析用途。

### B3 泛化增广（保留·修剪）

- **动机**：数据在固定白色盒子/黑色机器人/有限背景与物品下采集；MolmoAct2、WALL-OSS 等表明数据规模与多样性带来 OOD 增益，但预训练也未必解决细粒度双手任务（WALL-OSS-0.5 的 Pencil Case Packing 18.5%；https://arxiv.org/abs/2605.30877 ）。
- **范围**：只做低成本、与传感器一致的变换——背景替换、物体纹理/颜色/尺度、光照/色温、摆放位置/朝向、干扰物、传送带速度、腕部遮挡、人手/手臂进入（用匿名轮廓/占据掩码，不用身份）；不做高保真全场景合成，不追逐未见物品全集（那是 C1 对象角色与留出验证要解决的问题）。
- **依据/风险**：随机背景与物体替换可提高鲁棒性，但会引入与真实传感器/物理不一致的捷径；必须保留真实数据为主，控制在 20–30% 混合，按 V3 真机验证再决定是否保留。
- **成本**：1–2 天离线；不占在线时延。

### B6 世界模型（降级为离线反事实增广）

- **降级理由**：DreamZero 14B 自回归视频扩散在异构真机上可做到 7Hz、OOD 泛化强（https://arxiv.org/abs/2602.15922 ），但视频生成误差会转化为动作误差，部署与在线 rollout 成本高；本轮不把它放进在线关键路径，回避延迟、内存与误差叠加。
- **仅保留的用法**：申请/使用 UnifoLM-WMA-0（当前 gated；https://huggingface.co/unitreerobotics/UnifoLM-WMA-0 ）或同类模型，离线生成「物体被挪动/遮挡/滑动」的反事实未来帧与伪动作，用 UnifoLM-ER-1 等几何/接触过滤器筛除明显错误（https://arxiv.org/abs/2605.17112 ），用于训练 C1 的遮蔽恢复与冲突门，或作 B3 增广。若资源/许可/精度任一不满足，则直接删除。
- **风险**：生成误差污染标签、许可受限、离线 GPU 时间长；不进入 V3 的在线 A/B，只做离线消融。

### B9 单任务通道失败归因（保留·低优先）

- **做法**：只记录事件级符号：失败类别（未接触/抓错/滑落/遮挡/超时/IK 不可达/动作超限/人类干扰/识别错误）、预测谓词 vs 实际谓词、对象槽 ID 与置信度、耗时；**不保存原始帧、不保存人物图像、不写视频到磁盘**。
- **用途**：单任务测试通道的预约与预算分配、定向补数据；以及发现「模型会做但接口/运动学拖后腿」的案例（例如 IK 奇异 vs VLA 语义错）。
- **边界**：它是诊断工具，不是创新主张；不占主线 GPU；若只能靠保存原始观测做归因，则放弃或改为现场人工标注。

### C3 隐私边界网关（新增·合规低优先，不作为提分点）

- **威胁模型**：评测端会向你的服务发送原始观测，这部分上游不可控；我们能控制的是进入服务后的留存、传输和训练使用。风险包括：原始环境/人物画面被写入日志、送到外部 VLM/推理 API、在共享服务中串端口、测试数据被回流训练、以及模型权重/梯度泄露状态与动作（"Showing Its Hand: Gradient Inversion Attacks Against Vision-Language-Action Models"，2026-12，https://arxiv.org/abs/2612.15873 ；具身隐私的社会技术框架见 "Position: Privacy in Embodied AI: A Call for a Socio-Technical Approach"，https://proceedings.mlr.press/v306/fan26k.html ）。
- **做法**：①原始帧只在内存处理，不落盘、不缓存到磁盘、不进日志；②默认禁止出网，所有 VLM/几何组件本地推理；确需第三方模型时只发 C1 匿名对象 token/裁剪后的非人物局部（并遵从 R9）；③跨进程只传对象 token 与最小必要状态；④人在画面中只保留运动/占据掩码（人体当作动态障碍/干扰），不抽取人脸、体型、衣着 ID；⑤评测观测永久隔离，不进入训练/微调/缓存；⑥每端口独立 token/临时区并在 `reset` 清理；⑦保留符号化审计日志（无原始画面）。
- **证据与边界**：隐私不是本赛排行榜得分项，也不能靠一个「隐私模块」消解具身隐私的长期社会风险；FedVLA 等工作探索联邦/隐私保护 VLA，但会引入通信与性能代价（https://openaccess.thecvf.com/content/ICCV2025/papers/Miao_FedVLA_Federated_Vision-Language-Action_Learning_with_Dual_Gating_Mixture-of-Experts_for_Robotic_ICCV_2025_paper.pdf ）。因此 C3 定位是**合规/信任边界**，同时顺带降低带宽；不宣称差分隐私或正式匿名化保证，不承诺提分。
- **成本/风险**：低（内存策略、出网策略、符号日志）；可能因过度遮挡人类/干扰物损害 C1 对动态障碍的感知；主办方自身的录像/留存规则由 R9 决定；若规则不允许本地缓存中间 token，需重新设计。
- **准入判据**：只按「降低合规/信任风险」准入，不挤占 C1/B2/C2 的 GPU 与人力；若 V5 审计不通过，上线前必须修复或停用外发组件。

## 0.6 形式化补充（484–489）

延续上一轮 476–483 的编号，新增如下：

**484 · 多传感器对象账本**
\[
\mathcal M_t=\{m_t^k\}_{k=1}^{K},\quad
m_t^k=(\rho_k,\hat p_t^k,\hat\Sigma_t^k,\hat e_t^k,\hat R_t^k,v_t^k,c_t^k,\text{src}_t^k)
\]
其中 \(\rho_k\in\{\text{target},\text{destination},\text{support},\text{distractor}\}\)，\(\hat p_t^k\) 在 base 系；\(v_t^k\) 为可见度，\(c_t^k\) 为置信度，\(\text{src}_t^k\) 记录来自头部双目/腕部/本体的证据。投影为对象 token：
\[
z_t^{obj}=T(\mathcal M_t),\qquad
\hat a_t=\pi_\theta(o_t,s_t,z_t^{obj})
\]
遮挡时保留角色槽但降低 \(v_t^k,c_t^k\)，不能把「看不见」写成「已完成」。

**485 · 跨模态冲突门**
\[
d_t=\sum_{j}\lambda_j\rho_j^{\text{conf}}(o_t,s_t,\mathcal M_t)
\]
包含双目重投影/光度残差、头-腕 2D/3D 一致性、FK 与 EE 报告差、夹爪指令与开度差、时序预测残差；当 \(d_t>\delta\) 或 \(c_t<c_{\min}\) 时，下一 chunk 边界输出安全重感知：
\[
a_{t:t+T_a}=\mathrm{SafeReobserve}(q_t)
\]
约束误触发率 \(\le\varepsilon_{fp}\)，且反应只能发生在 chunk 边界，不能中途撤回。

**486 · 反应预算**
\[
R_{\text{worst}}=\tau_{\text{infer}}+T_a\Delta t,\qquad
\mathbb E[R]=\tau_{\text{infer}}+\tfrac12T_a\Delta t
\]
以 \(\Delta t=1/30\)、\(T_a=8/16\) 计，盲区约 267/533ms；若评测频率不同（R8），按实测替换。\(T_a\) 固定于 metadata，不能按任务阶段切换。

**487 · 交互可信度约束**
\[
\operatorname{p99}(\tau_{\text{get\_action}})\le B_{\text{lat}},\quad
\operatorname{jitter}\le J_{\max},\quad
\text{action\_outlier\_rate}\le \epsilon_a
\]
官方是否直接以时延/动作统计扣分未知（R5），但 README 明示会记录时延、波动和动作统计规律，故按硬约束处理。

**488 · 隐私边界**
\[
\text{raw frame retention}=0,\quad
\text{outbound raw frame}=0,\quad
\text{test obs}\notin\mathcal D_{\text{train}},\quad
\text{human}\mapsto\text{occupancy/motion mask}
\]
这是系统约束与审计项，不是得分指标；不宣称形式化差分隐私。

**489 · 联合目标与押注**
\[
\max\ \mathbb E[\text{Score}]\quad
\text{s.t. 487 时延/抖动、488 隐私边界、R1/R2 合规}
\]
本轮押注：\(\arg\max=\mathrm{C1}\times\mathrm{B2}\times\mathrm{C2}\)，B1 只作辅助训练/离线选择，C3 只作约束，B3/B6 作离线增广。

## 0.7 最小闭环伪代码

```python
import os
import numpy as np


class UnibotPolicy:
    def __init__(self):
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.T = 8
        self.ledger = ObjectLedger()
        self.kin = KinematicsLayer()
        self.vla = load_vla()
        self.gate = ConflictGate()

    @property
    def metadata(self):
        return {
            "control_space": "ee",
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [0],
                "observation.images.cam_right_wrist": [0],
                "observation.state.left_ee_pose_gripper_base": [-2, 0],
                "observation.state.right_ee_pose_gripper_base": [-2, 0],
                "observation.state.left_gripper": [-2, 0],
                "observation.state.right_gripper": [-2, 0],
                "observation.state.left_arm_joint": [-2, 0],
                "observation.state.right_arm_joint": [-2, 0],
                "observation.state.lower_body": [-2, 0],
            },
            "image_resize": {},
            "action_chunk_size": self.T,
            "token": self.token,
        }

    def get_action(self, observation):
        object_state = self.ledger.update(observation)
        if self.gate.needs_reobserve(object_state):
            traj = self.kin.safe_reobserve(observation, object_state, self.T)
        else:
            pred = self.vla.predict(observation, object_state.tokens)
            traj, reachable = self.kin.project(pred, object_state, self.T)
            if not reachable:
                traj = self.kin.safe_reobserve(observation, object_state, self.T)
        return self.kin.pack(traj, self.token)

    def reset(self):
        self.ledger.reset()
        self.gate.reset()
        self.vla.reset_cache()
```

说明：①每端口独立实例/状态；②`image_resize` 空字典表示不预缩放，首轮按 V4 扫描；③对象账本只保留派生 token，原始帧在返回后丢弃且不落盘；④`safe_reobserve` 只在 chunk 边界生效，不在 chunk 中途修改已发动作；⑤若 C1 校验失败，`ObjectLedger` 可降级为无对象 token 的 VLA 路径，保证系统可用。

## 0.8 实验与验收

| 编号 | 验证问题 | 设计 | 队内通过线 | 失败时的剪枝 |
|---|---|---|---|---|
| V1 | C1 离线 3D/角色是否可用 | PlugCharger、ArrangeTestTubes、FoldTowel 各约 100 episodes；用 `meta/info.json` 的 K/R/T 做深度/3D 标注核对；单列透明/反光切片 | 总体 3D 中位误差 ≤2cm；透明/反光切片 ≤5cm；角色 F1 ≥0.85；无「不可见却高置信」 | 降到 2.5D 角色槽 + 腕部局部验证，不做点云 |
| V2 | 冲突门是否能抓住扰动且不狼来了 | 离线正常/拼接扰动各约 100–200 段：挪动物体、遮挡、夹爪打滑、EE/FK 不一致；测 chunk 边界后的首次纠正 | 扰动召回 ≥80%，正常误触 ≤5%；≥70% 案例在下游关键失败前至少 1 个 chunk 触发 | 只保留 FK/夹爪一致性与双目重投影两类最强信号 |
| V3 | C1/B2/C2 是否真提升 | 5 个代表任务（插入/堆叠/收纳/形变/动态）做 A/B：baseline、+C1、+C1+B2、+C1+B2+C2；尽量用单任务通道或高保真回放 | 至少 2 个任务相对提升 ≥10%，或 5 任务均值 ≥3pt；无任务回退 >2pt；p99 ≤250ms | 只保留有正增益的模块；不达标的组件回到离线 |
| V4 | 并发与延迟分布 | mock server，N=3 端口，\(T_a\in\{4,8,16\}\)，每配置 200 次；测试共享视觉/独立状态、微批与单请求 | p99 ≤250ms（待 R5 校准），抖动 p99−p50 ≤100ms；跨端口状态泄漏为 0；无死锁 | 关闭共享批处理、改每端口独立编码；再不行减相机/蒸馏 |
| V5 | 隐私边界是否真成立 | 代码/文件系统/出网审计：grep 落盘路径、抓包/防火墙断网测试、日志抽样、reset 清理检查 | 原始帧落盘 0、原始帧出网 0、跨端口泄露 0；性能开销 ≤5ms | 禁止第三方调用与任何原始帧缓存；停用违规组件 |
| V6 | 官方通道与榜单 | R2/R4/R7 放开后，按官方每任务 10 次口径与 5 类泛化跑单任务/完整榜 | 用真实成绩校准 V3/V4 的内部阈值与配置 | 用真实榜单结果反向修正 C1/C2/B1 权重 |

观测提示：V3 需要单任务测试通道（R4）或高保真回放；V1/V2/V4/V5 可完全离线。V3 的「5 个任务」优先覆盖：PlugCharger（插入）、ArrangeTestTubes（透明/对齐）、OrganizePencilCase（细长/排序，Wall-OSS 弱项）、FoldTowel（形变/双手）、ConveyorSorting（动态）。

## 0.9 信息缺口（R1–R9）

| 编号 | 未知项 | 为什么影响方案 | 取证方式 |
|---|---|---|---|
| R1 | 单模型/多模型边界：是否允许多适配器/MoE/融合多检查点、外部模型、HF 托管推理；submit 格式与 DLP 细节 | 决定 C1 的 VLM/几何模块是「内部模块」还是违规外部模型；B5 是否复活 | 官方规则手册原文 + 报名/开发者群答复留档 |
| R2 | 官方得分点与权重：步骤分、成功率、语言泛化、动态/干扰、时延/可信度是否扣分；任务级 vs 簇级 | 决定 B1 是否值得转正、C2 的 p99 预算和 C1 是否偏科 | 赛事官网/登录后的评测细则、官方 FAQ |
| R3 | 数据与模型许可：数据集 Apache-2.0 已确认；UnifoLM-VLA-0 为 CC BY-NC-SA 4.0；WMA-0 gated；参赛是否允许非商用权重 | 决定可用 backbone、能否提交/部署 | HF 模型卡、GitHub LICENSE、官方咨询 |
| R4 | 单任务测试通道：预约次数/频率、是否给反馈/视频、是否可重测、并发端口数 N | 决定 V3 真机 A/B 的样本量和迭代节奏 | 官方平台与通知 |
| R5 | 交互可信度：时延/波动/动作统计的具体统计与阈值、是否公布、是否计入成绩 | 决定 C2 的目标函数（均值 vs p99）与是否要限制动作幅度 | README 后续版本 + 官方说明 |
| R6 | 未见物品/场景清单与 5 类泛化的操作定义 | 决定 B3 增广和 C1 的角色先验是否会在测试分布上过拟合 | 官方文档/数据集卡更新 |
| R7 | 真实排行榜/头部成绩公开时间、是否带方法说明 | 决定竞品判断能否从「代理证据」升级为「真实反馈」 | 排行榜页/官网公告 |
| R8 | 头部相机与接口 `cam_*_high` 的映射；腕相机外参/标定流程；评测控制频率；chunk 执行时钟与 reset 语义 | 决定 C1 的立体深度/腕融合可行性和 C2 的 \(T_a\) 数值 | 单任务通道实测 + 官方技术答疑 |
| R9 | 隐私/合规：评测观测能否落盘或缓存、是否允许外网/第三方 API、官方录像与留存的用途、日志审查 | 决定 C3 的边界与哪些本地缓存合法 | 官方隐私/参赛条款 + 书面咨询 |

补充：截至 2026-12-25，检索官方首页、排行榜页、Runs 页、提交仓库与 HF 集合，未见公开的隐私条款、时延阈值或真实榜单方法说明；上述问题不得用猜测填补。

## 0.10 来源清单（均于 2026-12-25 检索）

**官方赛事与接口**
- https://unibot.unitree.com/
- https://unibot.unitree.com/leaderboard.html
- https://unibot.unitree.com/leaderboard_data.json
- https://unibot.unitree.com/runs.html
- https://unibot.unitree.com/details.html?model=MolmoAct2&task=Toolbox+Storage&user=DexHacker
- https://github.com/unitreerobotics/unibot_submission

**数据与本体生态**
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/README.md
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger/raw/main/meta/info.json
- https://github.com/unitreerobotics/unifolm-vla
- https://unigen-x.github.io/unifolm-vla.github.io/
- https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base
- https://huggingface.co/unitreerobotics/UnifoLM-WMA-0
- https://arxiv.org/abs/2605.17112

**对象状态、立体视觉与泛化**
- https://arxiv.org/abs/2607.18016 （POT-VLA）
- https://roboticsconference.org/2026/program/papers/88/ （StereoVLA）
- https://arxiv.org/abs/2605.09989 （StereoPolicy）
- https://arxiv.org/abs/2608.17453 （EATR-Stereo）
- https://arxiv.org/abs/2605.02881 （MolmoAct2）
- https://arxiv.org/abs/2605.30877 （WALL-OSS-0.5）
- https://arxiv.org/abs/2602.15922 （DreamZero）
- https://arxiv.org/abs/2609.22309 （VLA-RL Trajectory Verifier for Unitree G1）

**低延迟推理**
- https://proceedings.mlr.press/v306/guo26l.html （Reflex）
- https://arxiv.org/abs/2603.19199 （FASTER）
- https://arxiv.org/abs/2603.28565 （StreamingVLA）
- https://arxiv.org/abs/2612.10741 （WE-Dream）

**隐私与合规**
- https://arxiv.org/abs/2612.15873 （Showing Its Hand: Gradient Inversion Against VLA Models）
- https://proceedings.mlr.press/v306/fan26k.html （Position: Privacy in Embodied AI）
- https://openaccess.thecvf.com/content/ICCV2025/papers/Miao_FedVLA_Federated_Vision-Language-Action_Learning_with_Dual_Gating_Mixture-of-Experts_for_Robotic_ICCV_2025_paper.pdf （FedVLA）

## 0.11 本轮总结

**一句话押注**：**C1 跨相机-本体持久 3D 对象账本**，以 **B2 运动学接地**执行、以 **C2 低延迟反应预算**闭环；B1 仅作离线进度/谓词辅助，C3 只做隐私合规边界。

**最大风险**：C1 依赖的立体深度在透明/反光物体上会出空洞，手腕外参又未随数据发布；一旦真机标定/校验过不了，C1 可能退化为昂贵的 2.5D 检测器，而 C2 的低延迟也无法弥补错误的对象状态。
<!-- ARTIFACT:END -->
