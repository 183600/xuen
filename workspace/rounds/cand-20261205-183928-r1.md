<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 视觉-语言-动作模型 / 开源生态 / 奖励设计）· session r1 · 第 7 轮

**本轮随机灵感词**：视觉-语言-动作模型（VLA）、开源生态、奖励设计（任务模板标「第 1 轮」，按状态文件实际进度记为第 7 轮；三词均为新词，各立一项）
**上一轮基础**：SC2M-6 全量继承——两条公理化管线、GRC 参数分层、SGP'/BPM'、三主动层（DRG/PHM/DRT）、三来源层（STW/TTA/SIL），全部零 arm/grip 写入且带零等价关闭点；P-01–P-23 规格不变。**本轮定位**：从「来源补全」转向「信号补全 + 生态补全」——R6 的三个来源层仍缺一个共同的**学习信号**（进度/价值/裁判）和一个**外部能力来源**（开源教师/数据）。本轮补：奖励设计→**P-26 PVRM 进度-价值奖励模型 + 相对动作评论器**；VLA→**P-24 VLA-CS 共享主干多候选解码 + 预提交选择**；开源生态→**P-25 OSS-DS 许可感知教师-学生蒸馏**。三者仍零 arm/grip 写入（命题 7 继续免重证），并给出 $N{=}1/Q{=}0/\lambda{=}0$ 的零等价回退。UB-G2 维持封存。

## 0. 本轮思考轨迹（先给结论前的自我对话）

1. **先看真实榜单，而不是先想模型**：R6 结束时公开页仍是 Coming Soon。本轮换检索路径，发现 Runs 页的搜索快照已出现 8 条单任务记录：DreamZero 22.8%、Spirit-v1.5 30.6%、DM 22.1%、MolmoAct 27.9%、GR00T 19.0–19.4%、PI 18.1%、GigaBrain 25.4%。这与简报「榜首不到 30%」在量级上一致（单任务最高 30.6%，总榜平均值通常更低），但更重要的是：**头部不是某一种架构的胜利**——世界动作模型（DreamZero）、VLA（Spirit/MolmoAct/GigaBrain/PI/GR00T）、扩散策略（DM）都在 18–31% 区间。架构不是唯一瓶颈，**可靠性/裁判/数据工程**才是。
2. **问：单模型、延迟计入、32k 演示的约束下，最便宜的增量是什么？** 换更大的基座或从头训练世界模型，算力与合规成本高，且头部已证明「只换架构」不足以跨过 30%。真正便宜的是**推理期计算**：同一模型多采样几个候选，用一个轻量裁判选最好的——不违反单模型，不重训，延迟可用预提交重叠隐藏。
3. **问：裁判信号从哪来？** 32k 演示只有成功轨迹，没有失败/进度标签；但成功轨迹本身含「时间即进度」的弱监督，自 rollout 可补失败与恢复。于是把「奖励设计」从 RL 训练信号升级为**推理期裁判 + 监控信号**：P-26 同时输出状态进度 $\Phi$ 与动作块价值 $Q$。
4. **问：外部能力从哪来？** 开源生态在 2026 年已进入「6B 级、Apache-2.0、单卡可微调」阶段：WLA-1.0（6B/2500h/64 任务）、Spirit-v1.5、GigaBrain-0、MolmoAct2、DreamZero。单模型规则禁止推理期集成，但**离线教师→单学生蒸馏**是合规的；再用许可证矩阵把非商业/限制性资产挡在最终权重之外。
5. **修剪而不是推翻**：P-23 TTA 不删除，降为 P-24 的「视图外层」，medoid 保留为裁判不可用时的回退；P-21 SIL 用 $\Phi$ 挖恢复片段；P-19 PHM 与 P-26 组成「风险-进度」对；P-17 SGP 用 $Q/\Phi$ 改边权；P-16 承接 P-25 的 adapter 合并。P-22 STW 仍是几何安全层，P-24 的候选先过 STW 再进裁判。
6. **本轮押注**：P-26 PVRM。它是 P-24 的裁判、P-21 的挖掘器、P-17/P-19 的联合信号、步骤分优化的度量；冻结骨干 + 小头，单卡可训，$Q{=}0/N{=}1$ 一键回退。P-24 是它的第一消费者，P-25 是中期放大器。

## 1. 赛事核实 v7（本轮新鲜检索，非承前）

| # | 已核实事实 | 来源 / 检索日期 |
|---|---|---|
| F1–F17 | 承第 4–6 轮。要点：32 任务 / 32k 演示 / 169h；五类泛化；成功率+步骤分；单模型；180s；延迟与交互质量被记录；API 三件套 metadata/get_action/reset；`obs_delta_indices` 键决定传输观测；F8–F9 底座与后处理同源开源；F10 UNICALIB；F13 双通道计分 | 承想法区 R4–R6 |
| F18 | **Runs 页出现 8 条真实单任务记录**（搜索快照，非总榜）：DreamZero/World Model Lab 在 Disconnect Ethernet 22.8%/31.0；Spirit-v1.5/VLAGO 在 Arrange Test Tubes 30.6%/40.7；DM/Embodied AI Institute 在 Hang the Cup 22.1%/29.8；MolmoAct/DexHacker 在 Fruit Basket Collection 27.9%/36.6；GR00T/Humanoid Dynamics 在 Stack Bowls 19.4%/26.6、Syringe Water Transfer 19.0%/26.0；PI/RoboReasoner 在 Clear Plates 18.1%/24.2；GigaBrain/xembody 在 Disconnect Ethernet 25.4%/33.1。**注意**：2026-12-05 直接访问 leaderboard/runs 仍显示 Coming Soon；上表是同一 URL 的搜索快照，单任务、非聚合、快照时间未标注；但它与简报「榜首 <30%」一致，且首次给出头部模型族与量级 | unibot.unitree.com/runs.html 搜索快照；leaderboard/runs 直连实测，2026-12-05 |
| F19 | **UnifoLM-WLA-1.0-Base 已于 2026-09-28 发布**：6B（Qwen3-VL-4B 主干 + MMDiT action expert），Apache-2.0，约 2500h 真机数据，单模型 64 任务（54 桌面 + 10 全身）；动作头 DiT-L（16 层、hidden 1024、32 头、action_dim 54、horizon 30、4 步扩散），VLM 主干 Qwen3-VL-4B（hidden 2560），robot-state 120 维；官方微调默认冻结 VLM、只训 action expert + projector，单卡 24GB 可跑，支持 LoRA；训练/推理/微调代码与三个数据集全部开源 | GitHub unitreerobotics/UnifoLM-WLA README + docs/train_action_expert；HF UnifoLM-WLA-1.0-Base config/model card；VnRobo 指南，2026-12-05 |
| F20 | **第三方 RoboColosseum 的 WLA-1.0 结果**：在 G1 五个任务上领先，平均通过 44.1% 的计分步骤，次优 23.2%；洗衣机装桶 25 次中 12 次全步骤通过、盘子 25 次中 3 次；是唯一在同一 run 中通过全部计分步骤的模型。第三方、非 UniBot 官方榜，样本量有限，作为「WLA-1.0 基座强度」的外部信号 | RoboColosseum LinkedIn，2026-11-30；AGI Hunt 转述，2026-12-02 |
| F21 | **32k 数据集已完整公开**：32 个 repo、每任务约 1k episodes、169h、约 811GB、LeRobot v3、Apache-2.0；4 路相机（head_stereo_left/right + wrist_left/right），30fps、640×480、AV1；state/action 含双臂 7-DOF、gripper、lower_body、EE pose、torso、D435、base_command、pivot；Dex1 夹爪范围 5.5–0.0（开→闭） | HF collections unitreerobotics/unibot-v1-challenge-dataset；G1_Dex1_HangCup 数据卡；Kinetic Blocks 统计页，2026-12-05 |
| F22 | **许可证异质**：WLA-1.0 / ER-1 / ER-Flow / WMA-0 为 Apache-2.0；UnifoLM-VLA-0 为 CC BY-NC-SA 4.0（非商业）；Spirit-v1.5 为 Apache-2.0；GigaBrain-0 为 Apache-2.0；MolmoAct2 为开放权重/开放数据（具体许可需逐项核）；DreamZero 为 NVIDIA License（需核）。最终提交权重必须做「许可证护照」，不能把非商业教师蒸进最终模型 | HF/GitHub 模型卡逐项核对，2026-12-05 |
| F23 | **开源生态已进入「6B 级、可复现微调」阶段**：Spirit-v1.5（Qwen3-VL-4B + DiT、60 步 chunk、开放数据多样性、2026-01 RoboChallenge Table30 第一）；GigaBrain-0（世界模型生成数据 + PaliGemma2 + DiT、2026-02 RoboChallenge 第一、0.7 版 37k 小时）；MolmoAct2（Molmo2-ER + flow action expert、720h 双臂 YAM、开放权重/数据、3D 推理）；DreamZero（NVIDIA 14B 世界动作模型、7Hz、零样本泛化 2×）；WLA-1.0（6B/2500h/64 任务/Apache-2.0）。**结论**：教师和数据的供给已不是瓶颈，瓶颈是「如何合规地把多教师压进一个学生」与「如何在推理期用裁判选动作」 | 各项目页/GitHub/HF，2026-12-05 |
| F24 | **规则手册 §2.3–§6 仍未获取**：飞书文档被 EdgeOne 拦截/需 JS；公开页与 README 可确认七步流程、N 台机器人/N 个连续端口、逐 chunk 调用、延迟与返回动作统计会被记录用于 credibility。单模型、延迟计入、评测数据使用限制仍以公开页与承前为准；C-SIL/§5 条款闸门继续挂着 | unibot.unitree.com/challenges；GitHub unibot_submission README §5–§6；飞书文档实测，2026-12-05 |
| F25 | **32 任务清单已可从 HF collection 逐项读出**（按任务名粗分，非官方分类）：抓取/放置—HangCup、ArrangePlates、ArrangeTestTubes、StackBowls、StoreCups、PlacePhotoFrame、PourOutMedicine、PickOutBatteries；排序/收纳—ColorArrangement、FruitCollection、FruitSorting、ConveyorSorting、OrganizeBookshelf、OrganizePencilCase、OrganizeStationery、OrganizeTools、ToolboxStorage；包装/堆叠—PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking；装配/电气/精细—ZipUp、Unlock、DisconnectEthernet、PlugInEthernet、PlugCharger、RemovePinnedNote、SpellRobot、SyringeWaterTransfer、FoldTowel。该清单用于任务聚类与教师分工，不改变评测口径 | HF collection 32 项逐项读取，2026-12-05 |

> 动态假设维持：F18 的快照可能在正式榜单上线后被修正；F19 的 64 任务成绩为厂商自报，UniBot 的 32 任务泛化成绩仍需实测；F24 的 §5 条款决定 P-05/C-SIL 能否启用。所有「头部 <30%」的推论均以 F18 的单任务快照为上限证据，不把它当作总榜平均值。

## 2. 赛制洞察 v7（洞察 1–15 承前；新增 16–19）

16. **头部是「多范式并存」，不是「单一架构碾压」**：F18 的 8 条记录里，世界动作模型（DreamZero）、VLA（Spirit/MolmoAct/GigaBrain/PI/GR00T）、扩散策略（DM）都在 18–31%。这说明 2026 年的基座能力已经「够用」，差距主要来自**数据选择、推理期决策、失败恢复、接口工程**，而不是「有没有用世界模型」。对参赛者的直接含义：不要把预算全押在换基座；把预算押在**能把同一基座的成功率抬上去的裁判/恢复/调度层**。
17. **开源生态的「成本结构」变了**：WLA-1.0 以 Apache-2.0 放出 6B/2500h/64 任务，并给出「冻结 VLM、单卡 24GB 微调 action expert + LoRA」的配方（F19）。这意味着小团队第一次可以用**可复现的 6B 基座**做 32 任务微调；差异化从「拥有基座」转向「拥有数据配方、裁判、推理期计算和合规策略」。开源生态不只是数据，而是**教师池 + 许可证矩阵 + 可复现训练栈**。
18. **奖励设计从「训练信号」变成「推理期裁判」**：2026 年的 VLA 测试时计算文献（DiVeR、VLA-ATTC、VGAS、PACT-VLA、TokenPB、MG-Select）反复证明：同一冻结策略多采样 $N$ 个候选，再用一个轻量 verifier/critic 选一个，可在不重训的情况下提升 5–17pp，且在 OOD 下收益更大。对 UniBot 的含义：F6a 单模型禁止「多模型集成」，但**同一模型多候选 + 单裁判**是合规的；F5 延迟计入，但**预提交选择**可以把推理延迟变成决策时间（PACT-VLA）。这是本轮最锋利的切入点。
19. **步骤分是被低估的第二目标**：F18 中成功率 18.1–30.6%，步骤分 24.2–40.7，步骤分约为成功率的 1.3–1.4 倍。说明大量 run 是「做了几步但没做完」。若步骤分按完成子步骤计，**进度保持/部分完成**本身就能提分；一个显式建模 $\Phi$ 的策略可以在冲最终目标失败时保住已完成步骤，甚至完成更多中间步骤。P-26 的 $\Phi$ 因此不仅是裁判，也是**步骤分优化器**。

## 3. 头部方案画像与瓶颈假设 v7

**画像 v7 = v6 + 真实 Runs 快照 + 开源基座强度**。F18 的 8 条记录按模型族归纳：

| 模型/团队 | 任务（快照） | 成功率 | 步骤分 | 可推断的路线 | 主要短板（假设） |
|---|---|---|---|---|---|
| DreamZero / World Model Lab | Disconnect Ethernet | 22.8% | 31.0 | 世界动作模型（14B 视频扩散 + action，7Hz） | 算力/延迟重；精细接触与长程步骤仍弱 |
| Spirit-v1.5 / VLAGO | Arrange Test Tubes | 30.6% | 40.7 | VLA（Qwen3-VL-4B + DiT，60 步 chunk，多样数据） | 开环 chunk；无显式裁判/恢复；OOD 位置/背景 |
| DM / Embodied AI Institute | Hang the Cup | 22.1% | 29.8 | 扩散策略（DM） | 多任务泛化与语言条件弱；恢复缺失 |
| MolmoAct / DexHacker | Fruit Basket Collection | 27.9% | 36.6 | VLA + 3D 推理（Molmo2-ER + flow expert） | 批量开环、人形适配；无进度监控 |
| GR00T / Humanoid Dynamics | Stack Bowls / Syringe Water Transfer | 19.4% / 19.0% | 26.6 / 26.0 | 通用 VLA（GR00T 系） | 接口/动作空间适配；精细任务弱 |
| PI / RoboReasoner | Clear Plates | 18.1% | 24.2 | π0.5 系 VLA | OOD 与长程稳定性；无测试时选择 |
| GigaBrain / xembody | Disconnect Ethernet | 25.4% | 33.1 | VLA + 世界模型生成数据 | 数据/算力重；推理期无裁判 |

**共同瓶颈（新增 B19–B24；B1–B18 承前）**：

- **B19 推理期零裁判**：所有头部都是「单次前向 → 直接执行 chunk」，没有候选生成/选择；VLA 的随机性被浪费，失败无法在提交前被拦截。
- **B20 进度不可见 / 静默失败**：BC 只学「像演示」，不学「是否在前进」；F18 的步骤分与成功率差距说明部分进度被浪费，但没有信号去保住它。
- **B21 单模型合规与教师供给的矛盾**：F6a 禁止推理期集成，但开源生态有多个强教师（Spirit/GigaBrain/MolmoAct/DreamZero）；没有「离线蒸馏 + 许可证门」的工程方案，就只能二选一。
- **B22 步骤分未显式优化**：头部目标几乎都是成功率；步骤分只是副产品。若步骤分按子步骤计，显式 $\Phi$ 可把「失败但完成 80%」变成更高分。
- **B23 开环 chunk 无预提交修正**：chunk 执行期间场景变化，下一 chunk 基于旧观测；PACT-VLA 证明「预提交观测 + 候选选择」可在不重训下显著提升。
- **B24 世界模型的延迟-泛化权衡**：DreamZero 14B/7Hz 的泛化强，但 UniBot 的 180s/任务与延迟记录对重模型不友好；6B VLA + 轻裁判可能是更优的性价比点。

## 4. 灵感词交叉分析 → 统一命题（SC2M-7）

- **VLA（词 1）→ P-24 VLA-CS：共享主干多候选解码 + 预提交选择**。在 WLA-1.0 的 MMDiT action expert 上，VLM 编码一次、动作头采样 $N$ 个候选 chunk；在提交前用最新观测 + 裁判 + STW 可行性 + 连续性选一个。$N$ 随候选分歧/不确定性/时间预算自适应；$N{=}1$ 且裁判关闭时逐点回基座。它不是模型集成：所有候选来自同一权重。
- **开源生态（词 2）→ P-25 OSS-DS：许可感知教师-学生蒸馏**。先做许可证矩阵，把教师分为「可蒸/仅评测/禁用」；用可蒸教师（WLA-1.0、Spirit-v1.5、GigaBrain-0、MolmoAct2 等，逐项核许可）在 32k + 增广观测上生成伪标签/动作，蒸进 WLA-1.0 学生；教师分歧作为 OOD 权重；最终只提交一个学生 checkpoint。F8/F9 若限制外部教师，则退化为「仅用同源 WLA-1.0 + 数据增广」的 Tier C。
- **奖励设计（词 3）→ P-26 PVRM：进度-价值奖励模型 + 相对动作评论器**。冻结骨干上训练 $\Phi(s)\in[0,1]$ 与 $Q(s,c)$；$\Phi$ 用成功演示的时间/阶段标签 + 自 rollout 的 stage-aware 失败标签 + 成对排序；$Q$ 用正/负 chunk 对 + 决策关键重加权（DiVeR）+ 相对排序（VLA-ATTC）。$\Phi$ 用于监控/恢复/数据筛选/步骤分调度；$Q$ 用于 P-24 的候选选择。潜力奖励整形 $r'=r+\gamma\Phi(s')-\Phi(s)$ 保持最优策略不变（Ng et al. 1999），所以可安全用于离线 RFT。
- **统一命题（SC2M-7）**：SC2M-6 的「可靠性脚手架 + 三来源层」之上，补一个**学习信号层**（P-26）和一个**生态层**（P-25），再用一个**推理期计算层**（P-24）把二者接起来。三层的顺序是：P-25 离线把教师压进学生 → P-26 离线/在线提供 $\Phi/Q$ → P-24 在线用 $Q$ 选候选。三者零 arm/grip 写入（命题 7 继续免重证），零等价回退链 SC2M-7 ⇢ SC2M-6 ⇢ SC2M-5 ⇢ SC2M-4。

## 5. 创新点清单（持续迭代 · 第 7 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-24 VLA-CS：共享主干多候选解码与预提交选择（VLA）【本轮新增】
- **动机**：洞察 16、18；B19、B23；单次前向浪费了 VLA 的随机性；推理延迟可被预提交重叠转化为决策时间。
- **差异**：现有测试时缩放多在「离线仿真 + 大 $N$ + 独立 verifier」；本方案限定**同一权重、共享 VLM 编码、动作头多采样、预提交观测选择、deadline-aware 自适应 $N$**，把「测试时计算」压进 UniBot 的 150ms 级延迟与单模型合规。与 P-23 的分工：P-23 是观测空间增广 + medoid 聚合；P-24 是动作空间采样 + 学习裁判选择；二者可组合成「视图 × 采样」二维候选池，但默认只开一维以控延迟。
- **可行性**：高。WLA-1.0 的 action expert 仅 16 层/1024 hidden，VLM 编码可共享；官方支持冻结 VLM 微调；$N{=}1$ 回退简单。
- **资源**：0 训练 GPU（推理端）；1–2 人周工程 + 1 张 A100/L40S 做 dry-run 延迟标定。
- **步骤**：① 在 WLA-1.0 推理服务里加「一次编码 + $N$ 次动作头采样」；② 实现预提交队列（上一 chunk 执行时生成下一 chunk 候选）；③ 接 P-26 的 $Q$ + P-22 的 STW 风险 + 连续性惩罚；④ 自适应 $N$ 与 deadline 调度；⑤ E21/E22 标定收益与 p99。
- **风险**：候选多样性不足 → 温度/噪声调度 + 多视图；裁判 OOD → 保守 tie-break + 回退基座；延迟抖动 → 预提交 + 固定计算档 + $N{=}1$ 回退；chunk 跳变 → 连续性惩罚 + 首步平滑。
- **状态**：本轮立项。

### P-25 OSS-DS：许可感知教师-学生蒸馏（开源生态）【本轮新增】
- **动机**：洞察 17；B21；开源教师/数据已足够强，但单模型规则禁止推理期集成；许可证异质（F22）使「拿来即用」有合规风险。
- **差异**：不是「模型集成」，也不是「简单换基座」，而是**离线教师 → 单学生**的蒸馏 + **许可证矩阵** + **教师分歧作为 OOD 信号**。与 P-16 的分工：P-16 是 LoRA/GRC 的结构与合并；P-25 是教师/数据的来源与合规。与 P-04/P-18 的分工：P-04/P-18 是增广/DRG 数据；P-25 是用教师在这些数据上生成伪标签。
- **可行性**：中高。WLA-1.0 的微调配方可在 24GB 卡上跑；教师推理可用 4×A100 或按任务子集分阶段；MolmoAct2/Spirit/GigaBrain 均开放权重（逐项核许可）。
- **资源**：4×A100 × 1–2 周（教师推理 + 学生微调）；32k 数据 + 伪标签存储；若算力不足，退化为 5k 子集 + 2 教师。
- **步骤**：① 许可证矩阵（可蒸/仅评测/禁用）与最终权重护照；② 教师评测（held-out episode 的动作 MSE、chunk 平滑度、进度）；③ 在 32k + 五类增广观测上生成伪标签；④ 学生微调（冻结 VLM + action expert/LoRA）+ 蒸馏损失 + 分歧加权；⑤ 任务簇 adapter 合并/再蒸馏；⑥ E26 合规与收益验收。
- **风险**：许可证污染 → 最终权重只用 Apache-2.0/MIT 教师，非商业教师仅内部评测；F8/F9 同源限制 → Tier A/B/C 降级；教师错误/幻觉 → 可靠性加权 + 分歧挖掘 + 学生验证；算力超支 → 子集/缓存/分阶段。
- **状态**：本轮立项。

### P-26 PVRM：进度-价值奖励模型 + 相对动作评论器（奖励设计）【本轮新增 · 本轮押注】
- **动机**：洞察 18、19；B20、B22；BC 没有「是否在前进」的信号；步骤分需要显式进度；P-24 需要一个轻量裁判。
- **差异**：现有过程奖励模型多在仿真/RL 里做训练信号；本方案把它做成**推理期裁判 + 监控器 + 数据筛选器 + 步骤分调度器**四合一，且用**成对相对排序**替代不稳定的绝对值回归。与 P-19 的分工：P-19 预测 hazard（会不会失败），P-26 预测 progress（走到哪了）；二者组成「风险-进度」对。与 P-21 的分工：P-21 学恢复策略，P-26 提供恢复片段挖掘信号。
- **可行性**：高。冻结 DINOv3 或 WLA-1.0 VLM 特征 + 4 层小 Transformer；32k 演示 + 自 rollout 即可；单卡 24GB 可训；推理 <5ms/次（chunk 边界）。
- **资源**：1×A100（或 24GB 卡）× 1–2 周；特征缓存；自 rollout 用官方仿真/本地 dry-run（评测数据只在线统计，不入训练，C-SIL 同门）。
- **步骤**：① 成功演示的阶段/时间标签 + 成对排序；② 自 rollout 的失败/恢复片段 + stage-aware 标签；③ $\Phi$ 头训练与校准（ECE/OOD）；④ $Q$ 头训练（正/负 chunk 对 + 决策关键重加权）；⑤ 接 P-24/P-21/P-17/P-19；⑥ E24/E25/E27 验收。
- **风险**：OOD 失准/奖励黑客 → 多视图+历史、成对排序、不确定性回退、保守选择；进度标签歧义 → 阶段分割 + 相对排序；自 rollout 合规 → C-SIL 门；步骤分公式未知 → 用 F18 快照/本地人工标注做相关性验证。
- **状态**：本轮立项 · **本轮最值得押注**。

### 承接与修剪（第 7 轮）
- **P-23 TTA（深化，不删除）**：TTA 的 $K$ 个视图成为 P-24 候选池的「视图外层」；medoid 保留为 $Q$ 不可用/不确定时的聚合回退。默认只开「动作采样」或「视图增广」一维，避免 $K\times N$ 延迟爆炸。
- **P-21 SIL（深化）**：用 P-26 的 $\Phi$ 自动识别「进度下降后回升」的恢复片段，替代纯 oracle/完成标注；检索库的失败上下文加入 $\Phi$ 斜率与 $Q$ 残差。
- **P-19 PHM（深化）**：hazard 与 $\Phi$ 组成二维状态 $(h,\Phi)$；SGP 的止损/继续决策同时看「失败风险」与「进度收益」。
- **P-17 SGP（深化）**：边权加入 $Q$ 与 $\Phi$ 的预测增量；步骤分模式在时间不足时优先「保住已完成步骤」。
- **P-16 LCL/GRC（深化）**：承接 P-25 的任务簇 adapter 合并/再蒸馏；单模型合规不变。
- **P-04/P-18（深化）**：P-25 的教师伪标签与分歧挖掘作为 DRG 的新数据源；USDS/WMA-0 仍只做离线。
- **P-05（条件启用）**：与 C-SIL 同门，§5 条款原文未解锁前，评测数据不入训练。
- 其余 P-01/02/03/06/07/09/10/11/12/13/14/15/20/22 维持 R6 状态；P-22 STW 仍是 P-24 候选的第一道几何过滤。

**修剪记录（第 7 轮）**：无删除；P-23 角色降级为 P-24 的视图外层/回退；P-21/P-19/P-17/P-16/P-04/P-18 各接一个 P-26/P-25 的新信号。新增三件套全部零 arm/grip 写入，命题 7 继续免重证。UB-G2 封存维持。

## 6. 形式化骨架摘要（定义 20–23、命题 19–23；完整版见产物区）

### 定义 20（候选组合与预提交选择）
在 chunk 索引 $k$，同一策略 $\pi_\theta$ 用固定种子生成候选集 $\mathcal C_k=\{c_{k,i}\}_{i=1}^{N_k}$；提交观测为 $o_{k+\delta}$。评分
$$S(c)=\alpha Q_\psi(o_{k+\delta},c)+\beta\Phi_\psi(o_{k+\delta})-\gamma R_\phi(c,\mathcal T_{k+\delta})-\lambda D(c,c_{k-1})+\mu\log\pi_\theta(c\mid o_{k+\delta}),$$
其中 $R_\phi$ 为 P-22 的碰撞/可达/视锥风险，$D$ 为与上一 chunk 尾部的连续性距离。在 $R_\phi\le R_{\max}$ 且 deadline 内选 $c^\star=\arg\max S$；无可行候选则回退基座 chunk 或恢复宏。

### 定义 21（进度-价值对）
$\Phi:\mathcal S\to[0,1]$，$Q:\mathcal S\times\mathcal A^H\to\mathbb R$。$\Phi$ 用成功演示的时间/阶段标签、成对排序、自 rollout 的 stage-aware 失败标签训练；$Q$ 用正/负 chunk 对、决策关键重加权、相对排序训练。融合信号 $V(s,c)=Q(s,c)+\beta\Phi(s)$。

### 定义 22（许可感知教师-学生蒸馏）
教师集 $\mathcal T=\{T_j\}$，许可证权重 $w_j\in\{0,1\}$（不兼容者为 0），学生 $S$。损失
$$\mathcal L=\mathcal L_{\rm BC}+\lambda\sum_j w_j\,\mathcal L_{\rm distill}(S,T_j)+\mu\mathcal L_{\rm rank}+\nu\mathcal L_{\rm consistency},$$
教师分歧 $D(o)={\rm Var}_j(T_j(o))$ 作为 OOD/难例权重。最终只提交一个学生 checkpoint。

### 定义 23（自适应计算阶梯）
$N(s)\in\{1,2,4\}$ 由候选分歧 $u(s)$（DiVeR 式）、裁判不确定性、hazard、剩余时间共同决定；deadline-aware 调度器只启动「能在提交前完成」的候选。默认 $N{=}1$。

### 命题 19（候选搜索的安全性与零等价）
若基座 chunk 始终在 $\mathcal C_k$ 中，且评分接近时保守 tie-break 回基座，则选择结果在裁判排序下不劣于基座；期望收益 $=P(\text{裁判把更好候选排在基座之上})\times\Delta_{\rm succ}$，期望损失由裁判假阳性率封顶。$N{=}1$ 且 $\alpha{=}\beta{=}\gamma{=}\lambda{=}0$ 时逐点等于基座。∎

### 命题 20（预提交选择的延迟界）
设候选生成 $T_{\rm gen}$、评分 $T_{\rm score}$、推理开始到提交的间隔 $\delta$。新增控制延迟 $=\max(0,T_{\rm gen}+T_{\rm score}-\delta)$；调度器只启动满足 $T_{\rm gen}+T_{\rm score}\le\delta+B$ 的候选，则 p99 新增延迟 $\le B$。期望计算量 $=E[N]\cdot t_{\rm DiT}$。∎

### 命题 21（潜力奖励整形的策略不变性）
对任意势函数 $\Phi$，$r'=r+\gamma\Phi(s')-\Phi(s)$ 不改变最优策略（Ng et al. 1999）。因此 $\Phi$ 可用于离线 RFT/数据加权，而不改变任务目标；步骤分调度只把 $\Phi$ 当 tie-break，不引入新目标。∎

### 命题 22（单模型蒸馏的合规性与误差界）
学生 $S$ 是单一模型，教师仅离线使用；若学生逐样本模仿最优教师，误差 $\le\min_j\varepsilon_j+\varepsilon_{\rm distill}$。许可证门把 $w_j$ 置 0 后，最终权重许可证为兼容教师集合的交集。∎

### 命题 23（零等价元命题 v7）
在 $u^7=(N{=}1,\ Q{=}0,\ \lambda_{\rm distill}{=}0,\ \Phi\text{ 仅记录})$ 下，SC2M-7 的运行时决策逐点等于 SC2M-6；与 $u^5,u^6$ 链式复合 ⟹ 等于 SC2M-4。golden replay hash 抽查。∎

## 7. 本轮最大风险

**一句话**：P-26 的 $\Phi/Q$ 是本轮一切收益的「裁判」，但 32k 演示全是成功轨迹、自 rollout 与评测分布有偏、步骤分公式未公开——若 $\Phi$ 在未见物品/背景上失准，P-24 会把「裁判的偏见」放大成系统性选错，P-17 的步骤分调度也会把策略带向「保守但不完成任务」。因此 P-26 必须先过 E24 的校准/OOD 门（AUC、ECE、OOD AUC），P-24 必须保留基座候选与保守 tie-break，P-25 必须把非商业教师挡在最终权重之外；三者都用「不确定就回退基座」作为最后保险。

## 8. 外部信息来源（检索日期 2026-12-05）

1. unibot.unitree.com：index / challenges / leaderboard / runs / details 实测；Runs 页搜索快照的 8 条单任务记录（F18）；七步参赛流程；32 任务/32k/169h。
2. GitHub unitreerobotics/unibot_submission：README §1–§6（policy interface、obs_delta_indices、action chunk、N 端口、延迟/credibility 记录）。
3. GitHub unitreerobotics/UnifoLM-WLA：README、docs/train_action_expert（WLA-1.0、Apache-2.0、冻结 VLM 微调、LoRA、24GB）。
4. HF unitreerobotics/UnifoLM-WLA-1.0-Base：config.yaml（action_dim 54、horizon 30、DiT-L、4 步、state 120、Qwen3-VL-4B）；模型卡许可证。
5. HF collections unitreerobotics/unibot-v1-challenge-dataset：32 任务、每任务约 1k episodes、数据卡 schema；Kinetic Blocks 统计（169h/33,276 episodes/811GB）。
6. RoboColosseum LinkedIn（2026-11-30）与 AGI Hunt（2026-12-02）：WLA-1.0 第三方 G1 结果。
7. Spirit-v1.5：spirit-ai.com 博客、GitHub Spirit-AI-Team/spirit-v1.5、HF 模型卡（Qwen3-VL-4B + DiT、Apache-2.0、60 步 chunk、RoboChallenge Table30 第一）。
8. GigaBrain-0：gigabrain0.github.io、GitHub open-gigaai/giga-brain-0、arXiv 2510.19430、GigaBrain-0.7 arXiv 2608.15875（世界模型生成数据、PaliGemma2 + DiT、Apache-2.0）。
9. MolmoAct2：allenai.org/blog/molmoact2、GitHub allenai/molmoact2、HF allenai/MolmoAct2、arXiv 2605.02881（Molmo2-ER + flow action expert、720h 双臂 YAM）。
10. DreamZero：dreamzero0.github.io、GitHub dreamzero0/dreamzero（14B 世界动作模型、7Hz、NVIDIA License）。
11. 测试时计算/裁判文献：DiVeR arXiv 2610.04933；VLA-ATTC arXiv 2605.01194；VGAS arXiv 2602.07399；PACT-VLA arXiv 2610.28019；TokenPB arXiv 2603.18091；MG-Select ICLR 2026。
12. 过程奖励/奖励设计：Dopamine-Reward CVPR 2026；SARM2 arXiv 2606.10305；ValueFormer arXiv 2608.02958；PF-RL arXiv 2609.32634；Robo-Dopamine 2.0 arXiv 2608.15680；Ng et al. 1999 potential-based shaping。
13. 规则手册（§2.3–§6 未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh；公开挑战页与 README 作为替代。
14. 背景：36kr/robodojo 12.8%（真实世界最强模型平均成功率）用于校准预期；LinkedIn Léo Morillon 对远程真机评测的描述。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1 产物区 · SC2M-7（第 7 轮）

**版本**：SC2M-7 = SC2M-6 + P-24 VLA-CS + P-25 OSS-DS + P-26 PVRM。
**一句话**：在 SC2M-6 的可靠性脚手架上，用「离线教师蒸馏（P-25）→ 进度-价值裁判（P-26）→ 预提交候选选择（P-24）」把同一 6B VLA 的成功率和步骤分抬上去；三者全部零 arm/grip 写入，且 $N{=}1/Q{=}0/\lambda{=}0$ 时逐点回退 SC2M-6。
**灵感词**：视觉-语言-动作模型（VLA） / 开源生态 / 奖励设计。
**继承**：P-01–P-23、两条公理化管线、GRC 参数分层、SGP'/BPM'、三主动层（DRG/PHM/DRT）、三来源层（STW/TTA/SIL）、零等价链 SC2M-6 ⇢ SC2M-5 ⇢ SC2M-4。
**新增**：P-24 / P-25 / P-26；P-23 降为 P-24 的视图外层；P-21/P-19/P-17/P-16/P-04/P-18 各接一个 P-26/P-25 信号。
**封存**：UB-G2 维持封存；本轮不启用。

## 0. 事实 → 设计映射（v7）

| 事实 | 设计含义 | 落到哪 |
|---|---|---|
| F18：Runs 快照 8 条，成功率 18.1–30.6%，步骤分 24.2–40.7；头部含 DreamZero / Spirit-v1.5 / MolmoAct / GR00T / PI / GigaBrain / DM | 头部是多范式并存，架构不是唯一瓶颈；单次前向的可靠性/裁判/恢复是共同短板；步骤分约为成功率的 1.3–1.4 倍，部分进度被浪费 | P-24 候选选择；P-26 进度/价值；P-19/P-21 触发 |
| F19：WLA-1.0-Base 6B、Apache-2.0、2500h、64 任务、DiT-L 16 层/1024 hidden/30 步/4 扩散步、state 120、冻结 VLM 单卡 24GB 可微调、LoRA | 6B 基座 + 动作头是可用底座；动作头采样便宜；冻结 VLM 的蒸馏/微调成本可控 | P-24 的生成器；P-25 的学生底座 |
| F20：RoboColosseum 第三方 G1 结果，WLA-1.0 平均通过 44.1% 计分步骤，次优 23.2% | WLA-1.0 在 UniBot 同源 G1 上具有较强先验；但仍非 UniBot 官方成绩，不能直接外推 | P-24/P-25 的基座选择；P-26 的预期校准 |
| F21：32 repo、约 1k episodes/任务、169h、811GB、LeRobot v3、4 相机、Dex1 5.5–0.0 | 成功演示充足，失败/恢复/进度标签稀缺；四路视觉适合多视图裁判；夹爪范围用于动作归一化 | P-25 数据；P-26 标签；P-24 连续性 |
| F22：WLA/ER/WMA Apache-2.0；VLA-0 CC BY-NC-SA 4.0；Spirit/GigaBrain Apache-2.0；MolmoAct2/DreamZero 许可待核 | 教师不能「拿来即蒸」；最终权重必须许可证干净；非商业教师只能内部评测 | P-25 许可证矩阵/合规层级 |
| F23：Spirit-v1.5、GigaBrain-0、MolmoAct2、DreamZero、WLA-1.0 等开源教师已可用 | 教师供给不是瓶颈；瓶颈是「合规地压进一个学生」与「推理期选动作」 | P-25 教师池；P-24 单模型约束 |
| F24：规则 §2.3–§6 未获取；公开页确认单模型、延迟/credibility 记录、N 端口/N 连续 | 单模型是硬约束；延迟计入；C-SIL/§5 仍需闸门；P-25 不能把评测数据用于训练 | P-24 单模型；P-25 Tier C；P-05 条件启用 |
| F25：32 任务清单可按抓放/收纳/包装/精细电气聚类 | 教师按任务簇分工；P-26 的阶段标签按任务簇校准；P-25 的 adapter 按簇合并 | P-25/P-26 的任务簇 |
| F5/F6a/F8–F9/F13：延迟计入、单模型、底座/后处理同源、双通道计分 | P-24 必须预提交 + 回退；P-25 必须单 checkpoint；教师/数据许可证必须可审计；P-26 同时服务成功与步骤分 | 全系统 |

## 1. 系统总览

### 1.1 分层图

```
get_action(obs)
  │
  ├─ L0 接口层：obs_delta_indices / state-action schema / 180s / chunk 边界
  │
  ├─ L1 感知记忆层：4 路视觉 token、proprio、历史、任务簇/阶段
  │
  ├─ L2 规划层：SGP' + BPM'（承前）；输出任务簇、阶段先验、恢复候选
  │
  ├─ L3 候选生成层：P-24
  │     ├─ 共享 VLM 编码 z = VLM(o)
  │     ├─ 同一 WLA-1.0 action expert 采样 N 个 chunk（不同噪声种子）
  │     └─ 可选 P-23 多视图外层（默认 V=1，避免 N×V 爆炸）
  │
  ├─ L4 评分选择层：P-26 + P-22 + 连续性 + deadline
  │     ├─ Q_ψ(o, c)：相对动作价值
  │     ├─ Φ_ψ(o)：状态进度
  │     ├─ R_φ(c, T)：STW 碰撞/可达/视锥风险
  │     ├─ D(c, c_prev)：chunk 尾部连续性
  │     └─ 可行性过滤 + 保守 tie-break + 基座回退
  │
  ├─ L5 执行层：选中 chunk；零 arm/grip 写入；首步平滑
  │
  ├─ L6 恢复层：P-21 SIL / P-19 PHM / DRT（承前）
  │     └─ 触发信号新增：Φ 下降、Q 低、候选分歧高
  │
  └─ L7 离线层：
        ├─ P-25：许可证矩阵 → 教师评测 → 伪标签 → 单学生蒸馏
        ├─ P-26：32k + 自 rollout → Φ/Q 训练/校准
        └─ P-23/P-21/P-04/P-18：视图/恢复/增广数据
```

### 1.2 一次 get_action 的运行时序

1. **chunk $k$ 执行中**：L1 缓存最新观测；L3 用上一帧的 VLM 编码 + 当前 proprio 预生成 $N$ 个候选（若时间预算允许）；P-26 预打分粗排。
2. **chunk 边界 $t_k$**：取最新观测 $o_k$；若与预生成观测差超过 1 个控制 tick，重编码并只重采样 top-1 候选；否则直接复用。
3. **可行性过滤**：P-22 STW 检查碰撞/可达/视锥/关节限位；不可行候选剔除；若全不可行，回退基座 chunk 或恢复宏。
4. **评分**：$S(c)=\alpha Q+\beta\Phi-\gamma R-\lambda D+\mu\log\pi$；归一化后排序；若 top-2 差 $<\varepsilon$，选基座/medoid。
5. **提交**：返回选中 chunk；记录 $Q,\Phi,N$、候选分歧、延迟、回退原因。
6. **执行中监控**：P-26 每 $m$ 个控制步更新 $\Phi$；若 $\Phi$ 下降超过 $\delta_\Phi$ 或 $Q$ 低于 $q_{\rm low}$，触发 P-19/P-21 恢复；否则继续。
7. **零等价**：$N{=}1$、$Q{=}0$、$\lambda{=}0$、$\Phi$ 仅记录、P-22/P-23/P-21/P-19 关闭时，返回基座 chunk，逐点等于 SC2M-6。

### 1.3 与 SC2M-6 的差异

| 维度 | SC2M-6 | SC2M-7 |
|---|---|---|
| 候选生成 | 单 chunk + TTA 视图 | 同一动作头 $N$ 个采样 + 可选 TTA 视图 |
| 选择 | 无学习裁判；medoid/规则 | $Q/\Phi$ + STW + 连续性 + deadline |
| 学习信号 | BC + SIL | + PVRM 的 $\Phi/Q$ |
| 数据来源 | 32k + 自 rollout | + 许可感知教师伪标签（Tier A/B） |
| 合规 | 单模型 | 单模型 + 许可证护照 |
| 零等价 | $u^6$ | $u^7$（$N{=}1,Q{=}0,\lambda{=}0$） |

## 2. 模块规格

### 2.1 P-24 VLA-CS：共享主干多候选解码与预提交选择

#### 2.1.1 接口与数据结构

```python
@dataclass
class Candidate:
    actions: np.ndarray        # [H=30, D=54]
    seed: int
    noise_scale: float
    q: float                   # P-26 Q
    phi: float                 # P-26 Φ
    risk: float                # P-22 STW
    continuity: float          # 与上一 chunk 尾部距离
    logp: float | None         # 动作头 log-prob（可选）
    feasible: bool

@dataclass
class CandidateSet:
    obs_id: int
    z_vlm: torch.Tensor        # 共享编码
    candidates: list[Candidate]
    n_requested: int
    n_generated: int
    deadline_ms: float
    fallback_reason: str | None
```

- 输入：`obs`、`task_id`、`prev_chunk`、`deadline_ms`、`hazard`、`phase`。
- 输出：选中 `actions`、`meta`（$N$、$Q$、$\Phi$、风险、回退原因、延迟）。
- 动作空间：与 WLA-1.0 一致，`action_dim=54`、`horizon=30`；归一化用 32k 统计量；Dex1 夹爪 5.5–0.0。

#### 2.1.2 候选生成

1. **共享编码**：`z = VLM(o)`，四路图像 + 语言 + proprio；只做一次。
2. **动作头采样**：对 $i=1..N$，`a_i = DiT(z, state, ε_i, task_emb)`，4 步去噪；`ε_i` 用固定种子 `base_seed + i`，保证可复现。
3. **多样性控制**：`noise_scale ∈ {1.0, 1.15}`；若 $N{=}4$，用 2 个种子 × 2 个噪声档；不做跨模型集成。
4. **可选视图外层**：P-23 的 $V$ 个视图默认 $V{=}1$；仅在高分歧/高 hazard 且时间预算充足时 $V{=}2$，总候选 $N\times V\le 4$。
5. **缓存**：同一观测的 $z$ 缓存 1 个 chunk 周期；观测变化超过阈值即失效。

#### 2.1.3 评分与选择

$$S(c)=\alpha\,\hat Q(c)+\beta\,\hat\Phi-\gamma\,\hat R(c)-\lambda\,\hat D(c)+\mu\,\widehat{\log\pi}(c).$$

- $\hat Q,\hat\Phi$：在候选集内 min-max 归一化；默认 $\alpha=1.0,\beta=0.5$。
- $\hat R$：STW 的碰撞/可达/视锥风险，归一化到 $[0,1]$；默认 $\gamma=1.0$，硬约束 $R\le R_{\max}=0.3$。
- $\hat D$：当前候选首步与上一 chunk 尾步的关节/EE 距离，按关节范围归一化；默认 $\lambda=0.3$。
- $\mu$：动作头 log-prob（若可用），默认 $0.1$；不可用则 0。
- **保守 tie-break**：top-2 的 $S$ 差 $<\varepsilon=0.05$ 时，选基座候选；若基座不可行，选 medoid。
- **可行性优先**：先过滤 `feasible=False`；再按 $S$ 排序；不允许用高 $Q$ 覆盖硬碰撞。

#### 2.1.4 自适应 $N$

- 候选分歧：$u=1-\frac{1}{N}\sum_i \mathbb 1[\arg\max S_i=\arg\max S]$ 的简化版，或首步动作方差归一化。
- 规则：
  - $u<\tau_{\rm low}=0.15$ 且 $h<\tau_h$：$N=1$；
  - $u>\tau_{\rm high}=0.45$ 或 $h>\tau_h=0.6$：$N=4$；
  - 其余：$N=2$。
- 时间预算：只启动满足 $T_{\rm gen}(N)+T_{\rm score}\le \delta+B$ 的最大 $N$；$B$ 默认 20ms（承前 p99 预算假设，需 E22 实测）。
- 强制上限：$N\le4$；单次 `get_action` 内不重试超过 1 次。

#### 2.1.5 预提交调度

- 在 chunk $k-1$ 执行期间生成 $k$ 的候选；用 $k-1$ 的观测编码 + 预测的 proprio 先粗排。
- 到边界时用最新观测重打分；若最新观测与预生成观测的视觉差异超过阈值（SSIM/特征距离），只保留基座 + 重采样 1 个候选，避免「用旧观测选新动作」。
- 若候选生成未在 deadline 前完成：执行基座 chunk；记录 `fallback_reason=deadline`。
- 若 $Q$ 不确定（MC dropout 方差高 / OOD 距离高）：执行基座或 medoid；记录 `fallback_reason=uncertain`。

#### 2.1.6 回退与安全

- $N{=}1,Q{=}0,\alpha{=}\beta{=}\gamma{=}\lambda{=}\mu{=}0$：逐点回基座。
- 全候选不可行：P-21 恢复宏（若可用）→ 否则保持/微退。
- STW 误报：允许「基座 + 低速」通道，但必须过 P-22 的硬约束；不绕过安全层。
- 首步平滑：选中 chunk 的首步与上一 chunk 尾步做球面/关节限幅插值，限幅 $\le$ 单步最大速度。

#### 2.1.7 参数表

| 参数 | 默认 | 说明 |
|---|---|---|
| `N_max` | 4 | 候选上限 |
| `H` | 30 | action horizon |
| `D` | 54 | action dim |
| `steps` | 4 | 扩散步 |
| `alpha/beta/gamma/lambda/mu` | 1.0/0.5/1.0/0.3/0.1 | 评分权重 |
| `epsilon` | 0.05 | tie-break 阈值 |
| `R_max` | 0.3 | STW 硬约束 |
| `tau_low/tau_high` | 0.15/0.45 | 自适应 N |
| `B` | 20ms | 新增延迟预算（假设） |
| `seed_base` | 20261205 | 可复现种子 |

#### 2.1.8 失败模式

| 失败 | 表现 | 处理 |
|---|---|---|
| 候选同质化 | $N$ 个 chunk 几乎相同 | 提高噪声档/视图数；$u$ 过低时降 $N$ |
| 裁判 OOD | $Q$ 高但执行失败 | 不确定性回退；P-26 校准/OOD 门 |
| 延迟尖峰 | p99 超预算 | 预提交 + $N{=}1$ + 固定档 |
| chunk 跳变 | 首步突变 | 连续性惩罚 + 限幅 |
| STW 误报 | 可行候选被剔除 | 基座低速通道 + 人工规则复核 |

#### 2.1.9 伪代码

```python
def get_action(obs, task_id, prev_chunk, deadline_ms):
    if not ENABLE_P24:
        return base_policy(obs, task_id)

    z = vlm_encode(obs)                      # shared
    n = choose_n(obs, prev_chunk, deadline_ms)
    cands = []
    for i in range(n):
        a = action_expert(z, obs.state, seed=SEED_BASE+i, steps=4)
        c = Candidate(actions=a, seed=SEED_BASE+i, ...)
        c.risk = stw_risk(a, obs)
        c.continuity = chunk_distance(a, prev_chunk)
        c.feasible = c.risk <= R_MAX
        cands.append(c)

    if not any(c.feasible for c in cands):
        return recovery_or_hold(obs)

    cands = [c for c in cands if c.feasible]
    for c in cands:
        c.q, c.phi = pvrm_score(obs, c.actions)   # P-26
    normalize(cands)
    cands.sort(key=lambda c: score(c), reverse=True)

    if len(cands) > 1 and score(cands[0]) - score(cands[1]) < EPS:
        return base_candidate(obs, prev_chunk)
    return cands[0].actions
```

### 2.2 P-26 PVRM：进度-价值奖励模型 + 相对动作评论器

#### 2.2.1 架构

- **骨干**：冻结的 DINOv3（4 路图像）或 WLA-1.0 的 Qwen3-VL 特征；默认用 WLA-1.0 VLM 的中间层，避免额外视觉栈。
- **输入**：多视图 token（池化到 256）、proprio（关节/EE/夹爪）、任务 embedding、历史 $H_s=4$、chunk 动作摘要（均值/注意力池化）。
- **主体**：4 层 Transformer（hidden 512、8 头、FFN 2048、dropout 0.1）。
- **头**：
  - $\Phi$：标量 + sigmoid；
  - $Q$：标量（可选分布头：均值 + 方差）；
  - 辅助：阶段分类头（可选，用于 stage-aware 标签）。
- **推理**：每 chunk 边界 1 次，<5ms（缓存特征）；P-24 的 $N$ 个候选共享观测特征，只对动作摘要做前向。

#### 2.2.2 训练数据与标签

| 来源 | 量 | 标签 |
|---|---|---|
| 32k 成功演示 | 32 任务 × ~1k | $\Phi$ 时间/阶段单调标签；$Q$ 正样本；成对排序 |
| 自 rollout（本地 dry-run/官方仿真） | 每任务 50–200 条 | 成功/失败、失败阶段、恢复片段；$Q$ 负样本 |
| 增广观测（P-04/P-18） | 2–4× | $\Phi$ 一致性/不变性；教师分歧 OOD |
| 人工小标注 | 200–500 条 | 阶段边界、步骤分近似；仅校准，不入评测 |

- **$\Phi$ 标签**：
  - 时间进度：$\phi_t=1-t/T$（成功演示）；按任务阶段做分段线性。
  - 成对排序：同一演示 $t_1<t_2$ ⇒ $\Phi(s_{t_1})<\Phi(s_{t_2})$。
  - 失败：在阶段 $k$ 失败 ⇒ $\Phi(s)\le k/K$；恢复片段用「下降后回升」弱标签。
  - 步骤分：若步骤分按子步骤计，$\Phi$ 作为步骤分代理；E27 验证相关性。
- **$Q$ 标签**：
  - 正：演示 chunk；成功 rollout 的 chunk。
  - 负：动作噪声/时间偏移/错误任务/打乱 chunk/失败 rollout 的 chunk。
  - 成对：正 > 负；决策关键重加权 $w\propto |Q_\theta(c^+)-Q_\theta(c^-)|$ 或 verifier 不确定性（DiVeR 式）。
  - 可选 TD bootstrap：用离线 transition 做 one-step TD，稳定 $Q$ 的长期分量。
- **防泄漏**：评测 episode 不入训练；自 rollout 用本地/仿真；C-SIL 门。

#### 2.2.3 损失

$$\mathcal L=\mathcal L_{\rm rank}^{\Phi}+\lambda_1\mathcal L_{\rm rank}^{Q}+\lambda_2\mathcal L_{\rm cal}+\lambda_3\mathcal L_{\rm cons}+\lambda_4\mathcal L_{\rm stage}.$$

- $\mathcal L_{\rm rank}$：pairwise logistic / margin ranking。
- $\mathcal L_{\rm cal}$：Brier/温度标定；ECE 正则。
- $\mathcal L_{\rm cons}$：增广观测下 $\Phi/Q$ 一致性；教师分歧加权。
- $\mathcal L_{\rm stage}$：阶段分类（可选）。
- 默认 $\lambda_1=1.0,\lambda_2=0.1,\lambda_3=0.2,\lambda_4=0.1$。

#### 2.2.4 校准与 OOD

- 温度缩放 + isotonic（小校准集）；报告 ECE、Brier、AUC。
- OOD 信号：特征距离（Mahalanobis）、MC dropout 方差、教师分歧、$\Phi$ 斜率异常。
- 回退：OOD 分数 > 阈值 ⇒ P-24 用基座/medoid；P-21 用规则触发；P-17 用保守边权。

#### 2.2.5 集成点

| 消费方 | 用法 |
|---|---|
| P-24 | $Q$ 选候选；$\Phi$ 做 tie-break/步骤分 |
| P-21 | $\Phi$ 下降 + $Q$ 低 ⇒ 挖恢复片段/触发恢复 |
| P-19 | $(h,\Phi)$ 二维状态；hazard 与进度联合决策 |
| P-17 | 边权加 $Q$ + $\Delta\Phi$；步骤分模式优先保住已完成步骤 |
| P-04/P-18 | $\Phi/Q$ 给数据加权；教师分歧挖难例 |
| P-05 | 步骤分调度；仅在线统计，不入训练 |
| 监控 | 每 chunk 记录 $Q,\Phi$、分歧、回退；用于离线复盘 |

#### 2.2.6 伪代码

```python
def train_pvrm(demos, rollouts, aug):
    for batch in loader(demos, rollouts, aug):
        z = frozen_backbone(batch.obs)
        phi = phi_head(z, batch.proprio, batch.task)
        q = q_head(z, batch.proprio, batch.task, batch.action_summary)
        loss = rank_phi(phi, batch.phi_pairs)
        loss += rank_q(q, batch.q_pairs, weight=batch.criticality)
        loss += cal_loss(phi, q, batch.labels)
        loss += cons_loss(phi, q, batch.aug_pairs)
        loss += stage_loss(phi, batch.stage)
        update(loss)

def pvrm_score(obs, actions):
    z = cached_backbone(obs)
    phi = phi_head(z, obs.proprio, obs.task)
    q = q_head(z, obs.proprio, obs.task, action_summary(actions))
    return q, phi
```

### 2.3 P-25 OSS-DS：许可感知教师-学生蒸馏

#### 2.3.1 许可证矩阵

| 资产 | 许可证 | 可作为最终权重 | 可作为教师 | 备注 |
|---|---|---|---|---|
| WLA-1.0 / ER-1 / ER-Flow / WMA-0 | Apache-2.0 | 是 | 是 | 主底座/主教师 |
| UniBot 32k 数据 | Apache-2.0 | 是 | 是 | 主数据 |
| Spirit-v1.5 | Apache-2.0 | 是（若蒸馏） | 是 | 需核第三方组件 |
| GigaBrain-0 | Apache-2.0 | 是（若蒸馏） | 是 | 需核第三方组件 |
| MolmoAct2 | 开放权重/数据（逐项核） | 条件 | 条件 | 许可证未确认前只做 Tier B |
| DreamZero | NVIDIA License（逐项核） | 否（除非许可） | 仅评测 | 14B，延迟高 |
| UnifoLM-VLA-0 | CC BY-NC-SA 4.0 | 否 | 否 | 非商业，禁止入最终权重 |
| GR00T / π0.5 / 其他 | 逐项核 | 条件 | 条件 | 默认 Tier B/C |
| 评测数据 | 规则 §5 未解锁 | 否 | 否 | 不入训练 |

> 最终提交前生成「许可证护照」：每个权重/数据集的来源、许可证、是否进入最终 checkpoint、审计人。任何非商业/限制性资产不得进入最终权重；教师只离线使用。

#### 2.3.2 教师评测

- 数据：32k 的 held-out episode（按任务/场景划分，不与评测重叠）。
- 指标：动作 MSE、chunk 平滑度、局部成功率（本地 dry-run）、$\Phi$ 相关性、延迟、许可证。
- 选择：每个任务簇选 1–2 个教师；优先 Apache-2.0 + 高成功率 + 低延迟；DreamZero 只做参考。
- 记录：教师版本/commit/权重 hash；防止「教师更新导致学生不可复现」。

#### 2.3.3 伪标签生成

- 输入：32k 演示 + P-04/P-18 增广观测 + 许可允许的外部数据。
- 对每个观测，教师输出 chunk（可多教师）；存 `action`、`confidence`、`teacher_id`、`disagreement`。
- 过滤：`confidence > τ_c`、`disagreement < τ_d`、P-22 可行；否则丢弃或降权。
- 平衡：按任务簇/教师配额；单教师影响上限 40%；避免一个教师主导。
- 缓存：按观测 hash 存；教师推理离线，不进入提交时延。

#### 2.3.4 学生训练

- 底座：WLA-1.0-Base；冻结 VLM；训练 action expert + robot-state projector；可选 LoRA。
- 损失：$\mathcal L=\mathcal L_{\rm BC}+\lambda\sum_j w_j\mathcal L_{\rm distill}(S,T_j)+\mu\mathcal L_{\rm rank}+\nu\mathcal L_{\rm cons}$。
- 蒸馏：动作 chunk 的 L1/L2 + 扩散噪声预测 MSE；教师置信度/分歧加权。
- 课程：先 32k BC，再混合伪标签，最后小学习率精修；避免灾难遗忘。
- Adapter 合并：按任务簇训练轻量 adapter；用 task arithmetic/TIES/DARE 合并；合并后再蒸馏回单 checkpoint。
- 合规：Tier A 只用 Apache-2.0 教师/数据；Tier B 混合但最终权重只保留许可兼容部分；Tier C 只用同源 WLA-1.0 + 32k + 增广。

#### 2.3.5 合规层级

| 层级 | 教师/数据 | 最终权重 | 适用 |
|---|---|---|---|
| A | Apache-2.0/MIT only | 干净 | 首选，直接提交 |
| B | 混合；非商业仅内部评测 | 只保留兼容部分 | 需法务/审计 |
| C | 同源 WLA-1.0 + 32k + 增广 | 干净 | 算力/许可受限回退 |

#### 2.3.6 伪代码

```python
def build_teacher_pool(assets, license_matrix):
    return [a for a in assets if license_matrix[a].teacher_ok]

def generate_pseudo_labels(pool, data, aug):
    labels = []
    for obs in data + aug:
        preds = [t.predict(obs) for t in pool]
        conf = mean([p.confidence for p in preds])
        dis = variance([p.action for p in preds])
        if conf > TAU_C and dis < TAU_D and stw_ok(preds[0].action, obs):
            labels.append(PseudoLabel(obs, preds, conf, dis))
    return balance_by_task(labels, cap_per_teacher=0.4)

def train_student(base, labels, license_matrix):
    student = load_wla(base)
    freeze(student.vlm)
    for batch in mix(demos, labels):
        loss = bc_loss(student, batch.demo)
        for t in batch.teachers:
            if license_matrix[t].distill_ok:
                loss += LAMBDA * t.weight * distill_loss(student, t, batch)
        loss += RANK * rank_loss(student, batch)
        update(loss)
    return merge_adapters(student)
```

### 2.4 承接与修剪（第 7 轮）

| 组件 | 本轮动作 | 说明 |
|---|---|---|
| P-23 TTA | 深化，不删除 | 成为 P-24 的视图外层；medoid 为裁判不可用回退；默认 $V{=}1$ |
| P-21 SIL | 深化 | 用 $\Phi$ 挖恢复片段；$\Phi$ 下降 + $Q$ 低触发 |
| P-19 PHM | 深化 | hazard 与 $\Phi$ 组成 $(h,\Phi)$；SGP 联合决策 |
| P-17 SGP | 深化 | 边权加 $Q$ + $\Delta\Phi$；步骤分模式 |
| P-16 LCL/GRC | 深化 | 承接 P-25 的任务簇 adapter 合并/再蒸馏 |
| P-04/P-18 | 深化 | P-25 伪标签/教师分歧作为 DRG 新数据源 |
| P-05 | 条件启用 | C-SIL 同门；§5 原文未解锁前评测数据不入训练 |
| P-22 STW | 承前 | P-24 候选第一道几何过滤 |
| 其余 | 承前 | P-01/02/03/06/07/09/10/11/12/13/14/15/20 维持 R6 |
| UB-G2 | 封存 | 不启用 |

**修剪记录**：无删除；P-23 角色降级；P-21/P-19/P-17/P-16/P-04/P-18 各接一个新信号。三件套零 arm/grip 写入，命题 7 继续免重证。

## 3. 形式化定义与命题

### 定义 20（候选组合与预提交选择）

设策略 $\pi_\theta$ 在 chunk 索引 $k$ 生成候选集
$$\mathcal C_k=\{c_{k,i}\}_{i=1}^{N_k},\quad c_{k,i}\sim\pi_\theta(\cdot\mid o_{k+\delta}),$$
其中 $o_{k+\delta}$ 是提交前最新观测。定义评分
$$S(c)=\alpha Q_\psi(o_{k+\delta},c)+\beta\Phi_\psi(o_{k+\delta})-\gamma R_\phi(c,\mathcal T_{k+\delta})-\lambda D(c,c_{k-1})+\mu\log\pi_\theta(c\mid o_{k+\delta}).$$
可行域 $\mathcal F=\{c\in\mathcal C_k:R_\phi(c)\le R_{\max},\ \text{joint/EE limits}\}$。选择
$$c^\star=\begin{cases}\arg\max_{c\in\mathcal F}S(c),&\text{if }\max S-\text{second}\ge\varepsilon,\\ c^{\rm base}\ \text{or medoid},&\text{otherwise}.\end{cases}$$
若 $\mathcal F=\varnothing$，执行恢复/保持。基座候选 $c^{\rm base}$ 始终包含在 $\mathcal C_k$ 中。

### 定义 21（进度-价值对）

定义 $\Phi:\mathcal S\to[0,1]$ 与 $Q:\mathcal S\times\mathcal A^H\to\mathbb R$。训练目标
$$\min_{\Phi}\ \mathbb E_{(s,t)\sim\mathcal D}\left[\ell_{\rm rank}(\Phi(s_t),\Phi(s_{t'}))+\ell_{\rm reg}(\Phi(s_t),\phi_t)\right]+\ell_{\rm stage},$$
$$\min_{Q}\ \mathbb E_{(s,c^+,c^-)\sim\mathcal D}\left[w(s,c^+,c^-)\,\ell_{\rm rank}(Q(s,c^+),Q(s,c^-))\right]+\ell_{\rm TD},$$
其中 $w$ 为决策关键重加权。融合值 $V(s,c)=Q(s,c)+\beta\Phi(s)$。

### 定义 22（许可感知教师-学生蒸馏）

教师集 $\mathcal T=\{T_j\}$，许可证权重 $w_j\in\{0,1\}$，学生 $S$。损失
$$\mathcal L=\mathcal L_{\rm BC}+\lambda\sum_j w_j\,\mathcal L_{\rm distill}(S,T_j)+\mu\mathcal L_{\rm rank}+\nu\mathcal L_{\rm cons}.$$
教师分歧 $D(o)={\rm Var}_j(T_j(o))$ 作为 OOD/难例权重。最终提交单一 checkpoint $S$；非兼容教师 $w_j=0$。

### 定义 23（自适应计算阶梯）

$$N(s)=\begin{cases}1,&u(s)<\tau_{\rm low}\land h<\tau_h,\\4,&u(s)>\tau_{\rm high}\lor h\ge\tau_h,\\2,&\text{otherwise},\end{cases}$$
并受 deadline 约束 $T_{\rm gen}(N)+T_{\rm score}\le\delta+B$。$u(s)$ 为候选分歧，$h$ 为 P-19 hazard。默认 $N{=}1$。

### 命题 19（候选搜索的安全性与零等价）

若 $c^{\rm base}\in\mathcal C_k$ 且 tie-break 在 $S$ 接近时回基座，则所选 $c^\star$ 在裁判排序下不劣于 $c^{\rm base}$；期望收益
$$\mathbb E[\Delta]=\Pr[S(c^\star)>S(c^{\rm base})]\cdot\Delta_{\rm succ}-\Pr[S(c^\star)\le S(c^{\rm base})]\cdot 0,$$
期望损失由裁判假阳性率封顶。$N{=}1$ 且 $\alpha{=}\beta{=}\gamma{=}\lambda{=}\mu{=}0$ 时 $c^\star=c^{\rm base}$。∎

### 命题 20（预提交选择的延迟界）

设候选生成 $T_{\rm gen}$、评分 $T_{\rm score}$、提交前可用间隔 $\delta$。新增控制延迟
$$T_{\rm add}=\max(0,T_{\rm gen}+T_{\rm score}-\delta).$$
调度器只启动满足 $T_{\rm gen}+T_{\rm score}\le\delta+B$ 的候选，故 $T_{\rm add}\le B$；期望计算量 $\mathbb E[N]\cdot t_{\rm DiT}$。∎

### 命题 21（潜力奖励整形的策略不变性）

对任意势函数 $\Phi$，$r'=r+\gamma\Phi(s')-\Phi(s)$ 不改变最优策略（Ng et al. 1999）。证明：沿轨迹 telescoping，$\sum_t r'_t=\sum_t r_t+\gamma^T\Phi(s_T)-\Phi(s_0)$，末项与策略无关。故 $\Phi$ 可用于离线 RFT/数据加权；步骤分调度只把 $\Phi$ 当 tie-break。∎

### 命题 22（单模型蒸馏的合规性与误差界）

学生 $S$ 是单一模型，教师仅离线使用。若学生逐样本模仿最优教师，误差
$$\varepsilon_S\le\min_j\varepsilon_j+\varepsilon_{\rm distill}.$$
许可证门把 $w_j$ 置 0 后，最终权重许可证为兼容教师集合的交集；非商业教师不进入最终 checkpoint。∎

### 命题 23（零等价元命题 v7）

在 $u^7=(N{=}1,\ Q{=}0,\ \lambda_{\rm distill}{=}0,\ \Phi\text{ 仅记录},\ \text{P-22/P-23/P-21/P-19 关闭})$ 下，SC2M-7 的运行时决策逐点等于 SC2M-6；与 $u^5,u^6$ 链式复合 ⟹ 等于 SC2M-4。golden replay hash 抽查。∎

### 复杂度表

| 模块 | 时间 | 空间 | 备注 |
|---|---|---|---|
| P-24 生成 | $O(N\cdot L_{\rm DiT}\cdot H^2)$ + 一次 VLM | $O(N\cdot H\cdot D)$ | VLM 共享；$N\le4$ |
| P-24 评分 | $O(N\cdot L_{\rm ver}\cdot H^2)$ | $O(N\cdot H)$ | 特征缓存 |
| P-26 训练 | $O(E\cdot B\cdot L_{\rm ver}\cdot H^2)$ | 小头 + 缓存 | 冻结骨干 |
| P-25 蒸馏 | 离线 $O(T\cdot N_T\cdot L)$ | 4×A100 | 不进入提交时延 |

## 4. 实验矩阵

### 4.1 本轮新增 E21–E27

| ID | 问题 | 数据/设置 | 指标 | 通过门 |
|---|---|---|---|---|
| E21 | P-24 离线候选排序是否有效 | 32k held-out + 自 rollout；每样本 $N{=}4$；用结果/$\Phi$ 做标签 | top-1 成功率、AUC、regret、候选多样性 | top-1 +2pp；AUC ≥0.75 |
| E22 | 在线预提交是否不超时 | 本地 dry-run/仿真；固定 $N$、自适应 $N$ | 成功率、步骤分、p50/p99、回退率 | p99 回归 ≤20ms；成功率 +1pp |
| E23 | 自适应 $N$ 是否省算力 | 同上；对比 $N{=}1/2/4$ | 平均 $N$、成功率、延迟 | 省 ≥30% 计算且损失 <0.5pp |
| E24 | PVRM 离线校准/OOD | held-out 任务/物品/背景 | AUC、ECE、Brier、OOD AUC、$\Phi$ 相关性 | AUC ≥0.75；ECE ≤0.1；OOD AUC ≥0.65 |
| E25 | PVRM 是否改善恢复/数据 | 恢复片段挖掘；数据加权 | 恢复成功率、整体成功率、数据效率 | 恢复 +2pp；整体 +1pp |
| E26 | 教师-学生蒸馏是否合规增益 | Tier A/B/C；4×A100 | 成功率、步骤分、许可证审计、成本 | +2pp vs BC；零许可证违规 |
| E27 | $\Phi$ 是否对齐步骤分 | 人工步骤分/子步骤标注 | Spearman $\rho$、MAE | $\rho\ge0.6$ |

### 4.2 承前实验（E1–E20）

| 组 | 内容 | 本轮状态 |
|---|---|---|
| E1–E4 | 接口/延迟/动作空间/基线 | 承前，作为 P-24 的对照 |
| E5–E8 | DRG/PHM/DRT/GRC | 承前；P-26 接 PHM/DRT |
| E9–E12 | STW/TTA/SIL/SGP | 承前；P-23/P-21/P-17 深化 |
| E13–E16 | 泛化/长程/恢复/数据 | 承前；P-25/P-26 增量 |
| E17–E20 | 步骤分/鲁棒/消融/合规 | 承前；E27/E26 扩展 |

### 4.3 全局验收门

1. **零等价**：$u^7$ 下 golden replay hash 与 SC2M-6 一致；$u^5/u^6$ 链式一致。
2. **单模型**：最终提交只有一个 checkpoint；教师仅离线；许可证护照完整。
3. **延迟**：p99 新增 ≤20ms（假设预算；E22 实测后修订）。
4. **安全**：P-22 硬约束不被 P-24 绕过；全候选不可行时回退。
5. **合规**：评测数据不入训练；非商业教师不入最终权重；F8/F9 同源检查通过。
6. **收益**：E21/E22/E24/E26 至少三项过门，且无一项显著负向。

## 5. 资源预算

| 项目 | GPU | 时长 | 人 | 备注 |
|---|---|---|---|---|
| P-24 工程 + dry-run | 0 训练；1×A100/L40S 推理标定 | 1–2 周 | 1 推理工程师 | 不改权重 |
| P-26 训练/校准 | 1×A100 或 24GB 卡 | 1–2 周 | 1 ML 工程师 | 特征缓存；小头 |
| P-25 教师推理 + 学生微调 | 4×A100（回退 2×A100/5k 子集） | 1–2 周 | 1 ML + 1 数据/ops | Tier A 优先 |
| 评测/复现 | 1×A100 | 持续 | 1 评测工程师 | 本地 dry-run + 官方提交 |

### 5.1 延迟量级估计（需 E22 实测）

| 阶段 | A100/L40S | 24GB 卡 | 说明 |
|---|---|---|---|
| VLM 编码（4 图 + 语言） | 40–80ms | 60–100ms | 共享一次 |
| DiT 4 步 / 候选 | 8–15ms | 15–25ms | 16 层/1024 hidden |
| $N{=}2$ 动作头 | 16–30ms | 30–50ms | 不含 VLM |
| $N{=}4$ 动作头 | 32–60ms | 60–100ms | 不含 VLM |
| P-26 评分 | 3–5ms | 3–5ms | 缓存特征 |
| 合计（$N{=}2$） | 60–115ms | 95–155ms | 预提交可隐藏 |
| 合计（$N{=}4$） | 75–145ms | 125–205ms | 仅高分歧/高 hazard |

> 以上为量级估计，不是承诺；E22 必须测 p50/p99，并按实测修订 $N$ 上限与 $B$。若 24GB 卡超预算，默认 $N{=}1/2$，$N{=}4$ 只在 A100 档启用。

### 5.2 角色

- **推理工程师**：P-24 服务、预提交队列、延迟剖析、回退。
- **ML 工程师**：P-26 训练/校准、P-25 蒸馏、adapter 合并。
- **数据/ops**：许可证矩阵、教师评测、伪标签流水线、审计。
- **评测**：E21–E27、golden replay、官方提交复现。

## 6. 状态表

| 组件 | 状态 | 说明 |
|---|---|---|
| P-01–P-15 | 承前 | 按 R6 状态；不重开 |
| P-16 LCL/GRC | 深化 | 接 P-25 adapter 合并/再蒸馏 |
| P-17 SGP | 深化 | 边权加 $Q+\Delta\Phi$；步骤分模式 |
| P-18 DRG 数据 | 深化 | 接 P-25 伪标签/教师分歧 |
| P-19 PHM | 深化 | $(h,\Phi)$ 联合；P-26 供 $\Phi$ |
| P-20 | 承前 | 按 R6 |
| P-21 SIL | 深化 | $\Phi$ 挖恢复；$Q$ 触发 |
| P-22 STW | 承前 | P-24 第一道过滤 |
| P-23 TTA | 深化 | P-24 视图外层/medoid 回退 |
| **P-24 VLA-CS** | **本轮立项** | 0 训练 GPU；E21/E22/E23 |
| **P-25 OSS-DS** | **本轮立项** | 4×A100；E26；Tier A/B/C |
| **P-26 PVRM** | **本轮立项 · 押注** | 1×A100；E24/E25/E27 |
| P-05 | 条件启用 | C-SIL 同门；§5 未解锁 |
| UB-G2 | 封存 | 不启用 |

**关键闸门**：E24（PVRM 校准/OOD）→ E21（离线排序）→ E22（在线延迟）→ E26（蒸馏合规）→ E25/E27（恢复/步骤分）。E24 不过，P-24 只开基座/medoid；E26 不过，P-25 退 Tier C。

## 7. 风险表

| 风险 | 触发 | 缓解 | 闸门 |
|---|---|---|---|
| PVRM OOD 失准 | 未见物品/背景 AUC 低；ECE 高 | 多视图+历史、成对排序、OOD 回退、保守 tie-break | E24 |
| 候选同质化 | $N$ 个 chunk 几乎相同 | 噪声档/视图、$u$ 低时降 $N$、温度调度 | E21/E23 |
| 延迟尖峰 | p99 超预算 | 预提交、$N{=}1$ 回退、固定计算档 | E22 |
| 许可证污染 | 非商业教师进入最终权重 | 许可证矩阵/护照、Tier A/B/C、最终权重审计 | E26 |
| F8/F9 同源限制 | 外部教师/数据被判定不合规 | Tier C 同源回退；只用 WLA-1.0 + 32k + 增广 | E26 |
| 算力超支 | 4×A100 不可用 | 5k 子集、2 教师、特征缓存、分阶段 | E26 |
| 步骤分公式未知 | $\Phi$ 与官方分不相关 | E27 人工/快照校准；$\Phi$ 只做 tie-break | E27 |
| chunk 跳变 | 首步突变/抖动 | 连续性惩罚 + 限幅 + 首步平滑 | E22 |
| 评测泄漏/C-SIL | 评测数据入训练 | 数据隔离、C-SIL 门、审计 | 合规 |
| 恢复误触发 | $\Phi$ 噪声导致频繁恢复 | 滞回/最小间隔/多信号确认 | E25 |

## 8. 本轮结论

**如果本轮只押一件事，押 P-26 PVRM**：它把 32k 成功演示 + 自 rollout 变成可复用的 $\Phi/Q$ 信号，既是 P-24 的裁判，也是 P-21/P-19/P-17 的触发器、P-25 的数据筛选器和步骤分的代理；冻结骨干 + 小头、单卡可训、$Q{=}0/N{=}1$ 一键回退，是当前算力/合规约束下期望收益最高的「学习信号层」。P-24 是它的第一消费者，P-25 是中期放大器。

## 9. 外部来源（检索日期 2026-12-05）

### 9.1 赛事与官方资产

1. `https://unibot.unitree.com/`：赛事首页、七步流程、32 任务/32k/169h、五类泛化。
2. `https://unibot.unitree.com/challenges.html`：任务/评分/流程；直接 curl 曾被 EdgeOne 567 拦截，改用 webfetch。
3. `https://unibot.unitree.com/leaderboard.html`、`https://unibot.unitree.com/runs.html`：2026-12-05 直连仍显示 Coming Soon；Runs 的搜索快照含 F18 的 8 条单任务记录（单任务、非聚合、快照时间未标注）。
4. `https://github.com/unitreerobotics/unibot_submission`：README §1–§6；policy interface、`obs_delta_indices`、action chunk、N 端口、延迟/credibility 记录。
5. `https://github.com/unitreerobotics/UnifoLM-WLA`：README、`docs/train_action_expert`；WLA-1.0 6B、Apache-2.0、2500h、64 任务、冻结 VLM 微调、LoRA、24GB。
6. `https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base`：config.yaml（DiT-L 16 层/1024 hidden/32 头/action_dim 54/horizon 30/4 步/state 120）；tokenizer config（Qwen3-VL，hidden 2560）；Apache-2.0。
7. `https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`：32 任务、每任务约 1k episodes、数据卡 schema；Kinetic Blocks 统计（169h/33,276 episodes/811GB）。
8. `https://huggingface.co/collections/unitreerobotics/unifolm-wla-10`：WLA/ER/WMA 模型与数据集集合；许可证逐项核对。
9. `https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`：规则手册；§2.3–§6 未获取（EdgeOne/JS）。

### 9.2 开源教师/生态

10. Spirit-v1.5：项目页/博客、`github.com/Spirit-AI-Team/spirit-v1.5`、HF 模型卡；Qwen3-VL-4B + DiT、60 步 chunk、Apache-2.0、2026-01 RoboChallenge Table30 第一。
11. GigaBrain-0：`https://gigabrain0.github.io/`、`github.com/open-gigaai/giga-brain-0`、arXiv 2510.19430；GigaBrain-0.7 arXiv 2608.15875；世界模型生成数据、PaliGemma2 + DiT、Apache-2.0、2026-02 RoboChallenge 第一。
12. MolmoAct2：`https://allenai.org/blog/molmoact2`、`github.com/allenai/molmoact2`、HF `allenai/MolmoAct2`、arXiv 2605.02881；Molmo2-ER + flow action expert、720h 双臂 YAM、开放权重/数据（许可逐项核）。
13. DreamZero：`https://dreamzero0.github.io/`、`github.com/dreamzero0/dreamzero`；14B 世界动作模型、7Hz、NVIDIA License（逐项核）。
14. GR00T / π0.5 / X-VLA / EO1 / OpenVLA-OFT：作为教师候选/对照；许可证逐项核，默认 Tier B/C。
15. RoboColosseum LinkedIn（2026-11-30）与 AGI Hunt（2026-12-02）：WLA-1.0 第三方 G1 结果（44.1% 计分步骤、次优 23.2%、洗衣机 12/25、盘子 3/25）。

### 9.3 测试时计算/裁判/奖励设计文献

16. DiVeR：arXiv 2610.04933；verifier-guided best-of-N；+5.9 RoboCasa / +13.6 real。
17. VLA-ATTC：arXiv 2605.01194；adaptive test-time compute + relative action critic；>50% failure reduction。
18. VGAS：arXiv 2602.07399；value-guided action-chunk selection；Q-Chunk-Former。
19. PACT-VLA：arXiv 2610.28019；speculative action-chunk verification；pre-commit observation；+15pp over RTC Kinetix、+5.2 LIBERO、real 60→82。
20. TokenPB：arXiv 2603.18091；token-probability self-verification；+17.1 real / +16.4 OOD。
21. MG-Select：ICLR 2026；多视图候选选择。
22. Dopamine-Reward：CVPR 2026；过程奖励/奖励设计。
23. SARM2：arXiv 2606.10305；阶段感知奖励/进度。
24. ValueFormer：arXiv 2608.02958；价值估计。
25. PF-RL：arXiv 2609.32634；离线 RL/奖励。
26. Robo-Dopamine 2.0：arXiv 2608.15680；奖励/数据。
27. Ng, Harada, Russell 1999：potential-based shaping；策略不变性。

### 9.4 背景校准

28. 36kr/robodojo：真实世界最强模型平均成功率 12.8%（用于校准预期，不直接外推到 UniBot）。
29. LinkedIn Léo Morillon：远程真机评测/接口约束的实践描述（用于延迟/接口假设）。
<!-- ARTIFACT:END -->