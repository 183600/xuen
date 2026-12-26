<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（UniBot 世界挑战赛；灵感词：可解释性 / 碰撞避免 / SLAM）

> 检索日期：2026-12-26。
>
> **状态错位说明**：research.md 上一版为 S2R-SF-FedDHAS / ACL-FedDHAS 轮足机器人安全控制研究线（第 27 轮，定义 646-665，含姿态/文化/分层扩展），与宇树科技 UniBot 世界挑战赛（Unitree G1 桌面操作，32 项任务）不是同一条研究线。本轮按赛事目标整体覆盖想法区与产物区，仅继承该方法论精神——**保守/只收紧、fail-closed、显式故障集、热路径与后场分离、可解释报告、仿真/实测分列**——不继承其符号、实验编号与结论。
>
> **本轮命题**：在「单模型完成全部 32 任务」的合规前提下，把三个灵感词转化为一个共享语言条件 VLA 骨干上的三个可插拔模块——**可解释性 → RGPM（Rubric-Grounded Progress Monitor，评分步骤对齐的进度监视器）**；**碰撞避免 → SGCS（Scene-Graph Collision Shield，场景图碰撞盾）**；**SLAM → OLTM（Object-Level Tabletop Map，对象级桌面持久子图）**——并提出整体方案 **SCOPE-VLA（Single-backbone, Collision-shielded, Observable Progress-Explainable VLA）**。

## 1. 赛事事实核验（截至 2026-12-26）

> 说明：飞书参赛手册（中文 `https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`，英文 `https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`）用 webfetch 只能取到图片/空正文，**未取得评分细则全文**。以下事实仅来自官网挑战页/排行榜/运行记录、32 个任务的 `info.json`、提交模板 README/example、Hugging Face 数据集集合、公开个人提交与媒体报道；凡未直接核验的规则细节均显式标注「待手册确认」。

| 事实 | 核验来源 | 对策略的直接含义 |
|---|---|---|
| 官方站点与页面：`https://unibot.unitree.com/`、`/challenges.html`、`/leaderboard.html`、`/runs.html`、`/details.html?model=...&user=...` | 已用 webfetch 访问；curl 被 EdgeOne 拦截，webfetch 可读 | 任务/榜单/运行记录以官网为准，需保留可复现抓取脚本或缓存 |
| 数据集集合：`https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset` | 已取 HF collection API | 提供统一数据入口与 32 数据集统计 |
| 提交模板/参考实现：`https://github.com/unitreerobotics/unibot_submission`、`https://github.com/unitreerobotics/UnifoLM-WLA` | 已读 README/example | 接口、控制空间、并发与观测配置以模板为准 |
| 公开个人提交记录：`https://github.com/palontologist/unibot-muscle-memory` | 已读 PROGRESS.md | 提供真实调试中的失败模式旁证，非榜单结论 |
| 任务元数据：`https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07` | 32 个任务 info.json 已全部取得 | 可把 scoring steps 直接转成步骤谓词/评分先验 |
| UniBot-V1 规模：32 项真实世界桌面操作任务；官方口径 32,000 演示样本 / 169 小时；HF 实际统计 33,276 episodes | 官方挑战页、HF collection | 数据量足够做多任务共享训练，但单任务/长尾阶段样本仍可能失衡 |
| 数据格式：LeRobot v3，30 fps；机器人 Unitree G1 + Dex1；4 路相机 `head_stereo_left/right`、`wrist_left/right`，640×480 RGB；状态含臂关节/EE pose/gripper/lower_body；英文语言指令 | HF 数据集卡片与 info.json | 立体头部相机可做几何重建；wrist 相机对精细操作关键；30 fps 可做阶段/接触重分段 |
| 泛化场景 5 类：位置变化、干扰物、桌面背景差异、未见物品、人为干扰 | 官方挑战页 | 方案需覆盖这 5 轴，而不只是同分布任务成功率 |
| 评分：平均成功率 + 平均步骤分；每个任务 2–5 个 scoring steps，合计 100 分 | 官方挑战页与 info.json；具体权重/是否部分分细则待手册确认 | **步骤分与成功率分离**，部分完成有价值；需要按步骤可观测与局部恢复 |
| 榜单（截至检索日快照）：MolmoAct/DexHacker 29.7%/39.0；WALLOSS/Generalist Robotics 28.5%/38.9；DreamZero/World Model Lab 27.9%/37.9；spirit/VLAGO 25.9%/34.4；DM/Embodied AI Institute 23.5%/31.7；PI/RoboReasoner 22.8%/30.6；GigaBrain/xembody 22.6%/29.5；gr00t/Humanoid Dynamics 20.5%/28.1 | 官网 leaderboard 页 | 第一梯队成功率仍 <30%，步骤分普遍高约 8–10 分，说明「会做一部分」比「完整做完」常见 |
| 运行记录样例：WALLOSS Remove Pinned Note 40.3%/55.0；DreamZero Conveyor Food Sorting 35.4%/48.1；DreamZero Open Pill Bottle 28.1%/38.1；MolmoAct Conveyor Food Sorting 32.3%/42.4；spirit Organize Stationery 26.3%/34.9；WALLOSS Paper Cup Stacking 23.6%/32.3；DM Plug Charger 18.5%/25.0；DM Organize Stationery 9.1%/12.3 | 官网 runs 页 | 长程整理/叠杯/插接/开瓶类明显更难；可优先攻击这些「部分完成高、完整成功低」任务 |
| 参考模型报告：MolmoAct（arXiv:2508.07917，深度 tokens+2D trace+action tokens）；WALL-OSS（arXiv:2509.11766）与 WALL-OSS-0.5（arXiv:2605.30877，4B native VLA，单帧输入限制影响长程记忆）；DreamZero（arXiv:2602.15922 / dreamzero0.github.io，14B 视频扩散 WAM，7Hz 可达，视频生成误差是瓶颈，亚厘米精度仍困难）；GigaBrain-0（arXiv:2510.19430 / gigabrain0.github.io，世界模型生成数据+RGBD+embodied CoT）；另可对照 π0.5、GR00T、Spirit-v1.5、DM0 | arXiv 与项目页 | 大模型提升泛化但部署延迟/精度/显存代价高；显式记忆、几何、进度监控有互补空间 |
| 公开个人提交旁证：`muscle-memory-17t` 仅 proprio+language 覆盖 17/32，后升级 32-task Brain Router；T06 ColorArrangement 实机调试发现 grasp supervisor 阈值 bug（`close_cmd_max=0.5` 与动作范围 1.15–4.75 不匹配）、phase 仅靠盲定时器、数据验证 sampler 正例覆盖率约 1/1630 | GitHub `palontologist/unibot-muscle-memory` PROGRESS.md | 真实瓶颈包括阶段/接触事件缺失、执行器阈值/标定、数据采样失衡；但仅为单一个体经验，不能外推为全体基线 |

### 1.1 提交接口事实（来自 `unibot_submission` 模板）

- Policy 类暴露 `metadata`、`get_action(obs)`、`reset()`；`control_space` 仅可取 `"joint"` 或 `"ee"`（互斥）。
- `obs_delta_indices` 决定传输的观测 key 与帧偏移；`image_resize` 控制图像分辨率；`action_chunk_size >= 1`；`token` 为组委会 token；handshake 依赖 `UNIBOT_SUBMISSION_TOKEN`。
- 观测 key：`observation.images.cam_left_high`、`cam_right_high`（头部双目）、`cam_left_wrist`、`cam_right_wrist`；`observation.state.left_arm/right_arm`、`left_ee_pose_gripper_base/right_ee_pose_gripper_base`、`left_gripper/right_gripper`、`lower_body`；`observation.language`（offset 必须 `[0]`）。
- 动作：joint 每臂 7 维 + gripper 1 维/臂；ee 每臂 6 维 + gripper 1 维/臂；pivot 7 维。示例 `ACTION_CHUNK_SIZE = 8`。
- 服务默认端口 8765 起，支持 N 机器人并发、共享模型 concurrent 推理、按端口隔离状态；评测记录响应时延与动作统计规律；存在不计分的单任务 debug 模式与计分多任务模式。
- 数据侧数据与动作支持 ready 的 `get_observation(bs, obs, mode, device)` 与 `prepare_action`。

**合规推断（待手册确认）**：全赛道按「单模型完成全部 32 任务」表述，因此**不应**提出 32 个独立任务模型或按任务 ID 路由到多套权重；共享骨干 + 语言/任务描述条件化是安全路径；共享骨干 + 任务条件 MoE/Adapters 只有在手册明确允许、且评测端视为单一 checkpoint 时才可考虑，目前按**高风险选项**标注。

## 2. 榜单与瓶颈判断

1. **整体仍处「部分完成」阶段**：榜首约 30% 成功率、39% 步骤分，步骤分系统性高于成功率约 8–10 分；任务并不是全 0，而是大量执行到中途失败或只完成部分 scoring steps。
2. **难任务集中在长程多步 + 精细接触/插接**：运行记录中 Remove Pinned Note 可到 40%/55%，但 Plug Charger 18.5%/25%、Paper Cup Stacking 23.6%/32.3%、Organize Stationery 低至 9.1%/12.3%；叠杯/插充电器/整理文具/装包/拉拉链/开药瓶等需要多阶段顺序、接触力/位姿精度与失败恢复。
3. **参考模型的取舍**：MolmoAct 用深度+2D trace 增强动作推理；WALL-OSS-0.5 仅 4B 但单帧输入限制长程记忆；DreamZero 14B WAM 可达 7Hz 但视频生成误差与亚厘米精度是硬伤；GigaBrain-0 依赖世界模型合成数据与 RGBD/CoT。说明 **大模型不是唯一变量**，长程记忆、几何精度、步骤进度与部署延迟同样是瓶颈。
4. **公开个人提交暴露的工程真相**（单一个体旁证）：阶段只靠盲定时器、夹爪命令阈值与动作范围不匹配、正例采样覆盖率极低（约 1/1630）都会直接造成「看起来训练了但实际不会触发」。因此**数据阶段标注与执行闭环**可能比继续堆模型更早带来收益。
5. **瓶颈排序（本轮判断）**：
   - B1 长程步骤进度不可观测、失败后不会局部恢复 → 成功率与步骤分双损失；
   - B2 接触/插入/抓取闭环与执行器标定（含阶段事件）不可靠；
   - B3 遮挡/移动物体/人为干扰下的空间记忆与重新定位不足；
   - B4 桌面杂乱场景中的非预期碰撞风险（既影响安全也打断任务）；
   - B5 多机器人并发、动作块时延与端口状态隔离的工程稳定性；
   - B6 五个泛化轴的分布外鲁棒性与数据覆盖；
   - B7 数据阶段标签噪声/正负样本失衡。

## 3. 三个灵感词映射到 UniBot

| 灵感词 | UniBot 中的具体问题 | 本轮组件 | 直接作用 | 明确不做（避免过度设计） |
|---|---|---|---|---|
| **可解释性** | 32 任务各有 2–5 个 scoring steps，但端到端 VLA 是黑盒；失败时不知道卡在哪一步；公开提交用盲定时器且正例覆盖极低 | **RGPM**：把官方 scoring steps 转成可观测谓词/事件，在线输出进度、当前子目标、接触/阶段、失败类型；为策略提供子目标提示与恢复触发；同时用于数据自动重分段 | 对齐成功率+步骤分；把部分完成转为完成；失败可定位；数据噪声下降 | 不在线生成大段自然语言 CoT；不把评分步骤硬编码成脱离感知的定时器；不 gaming 评分 |
| **碰撞避免** | 桌面拥挤、干扰物多、可能有人手干扰；动作块一次执行多步，错误一旦展开会撞翻物体/碰人；大 VLA 难以保证几何安全 | **SGCS**：由头部双目/腕部视觉+机器人 FK+场景图/几何基元，对每个动作块做碰撞/工作空间/人干扰检查；接触感知——允许与目标物体的有意接触，拦截非预期碰撞；热路径 O(1) 查表/裁剪 | 减少非预期碰撞与人为干扰事故；提高难任务稳定性；可独立于重训练部署 | 不做 30Hz 全场景物理仿真/轨迹优化；不做过度保守的「凡接触都拦截」；不替代 VLA 规划 |
| **SLAM** | 桌面物体被遮挡、被移动、人为拿走；纯反应式策略缺少跨帧/跨动作块的物体级记忆；主动视角未被利用 | **OLTM**：对象级桌面子图（语义/实例 anchor + 6D 位姿/占据 + 置信度 + 任务状态），融合双目深度与检测跟踪，支持被遮挡/移动后的重定位与主动视角请求 | 提升长程一致性、找物/复位、泛化到位置变化与人为干扰 | 不做整层大场景稠密 SLAM/神经辐射场重建；不把计算放到在线主路径；不假定亚厘米标定精度无条件成立 |

## 4. 本轮核心判断（按重要性）

1. **最高杠杆是「评分步骤对齐的可解释进度监控」**：步骤分系统性高于成功率，且每个任务公开提供 2–5 个 scoring steps；把步骤变成在线谓词/事件，可直接同时改善成功率（局部恢复）与步骤分（避免做对的部分被后续失误清零），并给碰撞盾/对象记忆提供阶段先验。
2. **阶段/接触事件重分段是数据地基**：盲定时器与阈值 bug、正例覆盖 1/1630 的旁证说明，先修数据与事件定义可能比换更大模型更快。用评分步骤 + gripper/proprio/视觉变化做自动重分段，并用正例重采样/失败恢复数据修正覆盖。
3. **几何与对象记忆是低成本、可独立部署的增益**：4 路相机中头部双目可做立体几何，G1 有 FK/EE pose；SGCS 与 OLTM 可作为动作块后处理/上下文模块，不要求从头训练大模型；相比纯 14B WAM 部署，延迟/资源更可控。
4. **必须坚持单模型合规**：优先一条语言条件共享 VLA 骨干，靠语言指令 + 任务描述 + RGPM 子目标上下文条件化；**不**按 32 个任务拆 32 个模型，不按任务 ID 路由多 checkpoint。MoE/Adapters 需等手册确认单模型口径后再定。
5. **部署工程与推理时延是评分的一部分**：评测记录响应时延与动作统计规律，且支持 N 机器人并发与按端口隔离状态；自适应 action chunk、共享推理批处理、逐端口 reset/状态隔离、时延补偿应作为一等公民。
6. **泛化五轴需要专门的对抗式评测**：位置/干扰物/背景/未见物品/人为干扰逐一压测；反事实合成（图像/背景/干扰物增强、位置重放）与对象级记忆/人体检测配合，不能只看同分布离线 loss。
7. **世界模型/大 WAM 只作离线教师或数据生成器（可选）**：DreamZero 14B 直接多端口部署在资源与亚厘米精度上风险高；若有算力，可用来生成反事实视频/失败恢复数据或蒸馏进度价值，而非作为主推理路径。
8. **诚实风险**：SGCS 过度保守会降低成功率；立体标定/深度误差与人手检测漏检会削弱安全性；RGPM 谓词抽取错误会误导恢复；评分步骤若依赖手册未公开细节则有合规/理解风险；这些都需要消融与人工复核。

## 5. 最值得押注方向与优先级

| 优先级 | 方向 | 判断 |
|---|---|---|
| **P0（本轮主押注）** | **RGPM 评分步骤进度监视器 + 接触/阶段重分段数据** | 直击「成功率+步骤分」双指标与公开失败模式；不依赖新大模型；先离线验证再单任务实机 debug |
| **P0（并行增强）** | **SGCS 场景图碰撞盾 + OLTM 对象级桌面子图** | 可插拔、可单独评估、对泛化与人为干扰有直接价值；先做离线碰撞/重定位评测，再上单任务 debug |
| **P0（底座）** | **单一语言条件 VLA 骨干 + 评分步骤辅助头/RGPM 上下文** | 满足单模型合规；复用公开基线/数据；不按任务拆模型 |
| P1 | 失败恢复/反事实自检、泛化反事实数据合成、时延感知并发推理 | 在 P0 有基线后逐个加入消融，避免一次堆满不可归因 |
| 暂缓 | 14B WAM 主路径部署、整场景稠密 SLAM、大规模世界模型预训练、per-task LoRA/适配器（合规未确认前） | 资源/延迟/规则风险高，可作离线教师或后续选项 |
| 淘汰 | 32 个独立任务模型、盲定时器阶段机、全接触一刀切碰撞拦截、只做外观域随机化、在线长文本 CoT | 违反单模型精神或已被证据/物理约束否定 |

**本轮一句话押注**：最值得押注的是以 **RGPM（评分步骤对齐的可解释进度监视器）** 为核心、把 **SGCS 碰撞盾**与 **OLTM 对象级桌面子图**作为可插拔增强的 **SCOPE-VLA**——它直接对齐「成功率 + 步骤分」双指标，用官方评分步骤把 32 任务的部分完成、卡死与失败恢复变成可观测信号，同时坚持单模型合规。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SCOPE-VLA 产物：面向 UniBot-V1 的单模型可解释/防碰/对象记忆方案

> 对应想法区第 1 轮（检索日期 2026-12-26）。在继承的方法论精神（只收紧、fail-closed、显式故障分类、热路径/后场分离、实测分列）下，针对 UniBot-V1 的 32 项真机桌面操作任务提出 **SCOPE-VLA**：**S**ingle shared backbone、**C**ollision-shielded、**O**bservable **P**rogress-**E**xplainable VLA。第一原则：**单一语言条件 VLA 骨干完成全部 32 任务；RGPM/SGCS/OLTM 作为可插拔模块，不按任务拆模型**。
>
> **未核验事项**：飞书参赛手册正文在 webfetch 中不可读，评分细则、单模型判定口径、任务元数据（info.json）可用于条件化的许可、active view/pivot 动作是否可用等均标注「待手册确认」。本文不把未核验细节当作既成事实。

## 1. 设计原则与合规红线

1. **单一共享骨干**：全部 32 任务共用一条语言条件 VLA 权重；任务差异通过语言指令、任务描述与 RGPM 的当前子目标/阶段上下文表达，不采用 32 套任务权重、不按任务 ID 路由到多 checkpoint。
2. **MoE/Adapters 保守处理**：共享骨干 + 任务条件 MoE 或 per-task adapters 仅在手册明确允许且评测视为单一 checkpoint 时考虑；本轮不作为默认方案，列入「合规未确认」。
3. **接口只取允许观测**：仅使用提交模板定义的 4 路相机、臂/夹爪/EE/lower_body 状态与 `observation.language`（offset `[0]`）；不读取仿真/评测端私有真值；不利用接口漏洞。
4. **控制空间二选一**：`control_space` 只能 `joint` 或 `ee` 二选一，不能同时输出；动作维度按模板：joint 每臂 7+1，ee 每臂 6+1，pivot 7 维。
5. **多端口状态隔离**：按端口/机器人维护独立 `PortState`；`reset()` 必须清空 RGPM/OLTM/SGCS 与该端口状态，防止跨轨迹污染。
6. **碰撞盾只做过滤/裁剪/回退**：SGCS 的目标是拦截**非预期**碰撞与接近人手的动作，同时允许与目标物体的有意接触（接触掩码由 RGPM 阶段/任务先验给出）；不把「所有接触」一刀切拦截。
7. **可解释性离线优先**：大段自然语言解释不在线生成；在线只输出结构化进度/阶段/失败类型/触发原因，用于策略条件化、恢复与日志，避免拖慢评测响应。
8. **评测严格分层**：离线标注评测、单任务 debug（不计分）、多任务全量评测分别报告；不把 debug 结果包装成榜单结果，不在未实际提交前宣称官方分数。

## 2. 系统总览

```
                [官方 tasks_v2/<slug>/info.json scoring steps + 32 任务描述]（离线）
                                      │ 生成/人工复核
                                      ▼
                           RGPM Rubric / 谓词库
                                      │
  4 路 RGB + 状态 + language ──► 观测解析 ──► OLTM 对象级桌面子图
        (仅允许 key)                  │              │ (对象 anchor/6D 位姿/置信度/任务状态)
                                      ▼              ▼
                        单一共享语言条件 VLA 骨干 ◄── 子目标/阶段/RGPM 上下文
                                      │ action chunk (joint 或 ee)
                                      ▼
                        SGCS 场景图碰撞盾（FK + 双目几何 + 人手/障碍）
                        可允许目标接触；拦截非预期碰撞；必要时裁剪/回退
                                      │ filtered chunk + 自适应 chunk 长度/时延补偿
                                      ▼
                        submission get_action(obs) → robot（按端口隔离状态）
```

**运行频率分层（具体周期以提交模板/评测为准，不臆造数值）**：
- **动作执行/热路径**：执行当前 action chunk 的下一路点；只做 O(1) 查表/裁剪结果读取，不做新的大模型推理或重建。
- **策略周期**：新观测 → VLA 推理 → 动作块；RGPM/OLTM 可在此周期更新或用缓存结果。
- **后场/离线**：rubric 谓词生成、数据重分段、训练、深度标定、失败回放分析。
- **多端口**：共享模型推理，逐端口维护状态机与 chunk 队列；支持 N 机器人并发与按端口 reset。

## 3. 创新点清单（每条含六要素）

### I1 RGPM：评分步骤对齐的可解释进度监视器（P0，主押注）

- **动机**：榜单步骤分系统性高于成功率约 8–10 分，大量执行属于部分完成；每个任务公开 2–5 个 scoring steps（合计 100 分）；端到端 VLA 无法说明当前做到哪一步、为何卡住，无法触发局部恢复。
- **与现有方案差异**：不同于纯端到端 VLA（黑盒、无步骤先验）、不同于只看最终成败的价值分类器（不利用评分步骤结构）、不同于公开个人提交中的盲定时器阶段机（不感知实际接触/状态）。RGPM 把官方 scoring steps 转成**结构化谓词/事件**，融合视觉、proprio、夹爪状态与语言，输出当前 step、进度置信度、接触/阶段事件与失败类型；既是推理条件，也是数据标注器。
- **技术可行性**：32 任务 × 2–5 步的谓词规模有限；可从 info.json 的描述/步骤文本半自动生成谓词模板（如「物体 X 在容器 Y 内」「夹爪闭合且物体 Y 随动」「插头到位」），再人工抽检修正；使用轻量检测/分割/VLM 或共享骨干表征即可，不要求新大模型；公开提交的 1/1630 正例覆盖说明先修谓词与采样很有必要。
- **所需资源**：数据：32k 演示 + 32 个 info.json + 人工复核少量标注；算力：离线标注/训练 + 在线轻量检测/分类头（可共用骨干）；接口：4 路 RGB、proprio、language；不能依赖仿真真值。
- **落地步骤**：(1) 解析 32 个 info.json 的 scoring steps 与分数；(2) 生成步骤谓词/事件 schema，人工确认定义；(3) 在 LeRobot 演示上自动打标并测量覆盖率/错误率；(4) 训练/校准轻量进度头或规则+VLM 混合器；(5) 接入策略条件化与恢复触发；(6) 选难任务做单任务 debug；(7) 再做多任务消融与全量评测。
- **风险**：谓词文本歧义（如「整理好」缺乏几何定义）；遮挡/反光导致误判；步骤顺序/并行关系不确定；使用 info.json 作为输入需确认规则允许；在线检测增加时延；若谓词定义偏离真实任务会误导恢复。

### I2 接触/阶段事件重分段 + 正例重采样（P0）

- **动机**：公开个人提交记录显示 phase 仅靠盲定时器、T06 grasp supervisor 阈值 `0.5` 与动作范围 `1.15–4.75` 不匹配、数据验证正例覆盖约 `1/1630`。这些是当前端到端训练与实机执行的直接隐患。
- **与现有方案差异**：不同于固定时间窗切分和纯帧级模仿；以**接触/阶段事件**为边界（夹爪命令-反馈差、臂关节速度/加速度变化、视觉物体位移、RGPM 谓词状态翻转）重分段，对稀有阶段/正例做平衡采样，并可给共享骨干加轻量 phase/contact 辅助头（仍是单模型）。
- **技术可行性**：LeRobot 数据含 30 fps 臂/夹爪状态与 4 路视频，足以做多模态事件伪标签；无需额外力/触觉传感器（若状态无电流/力矩，明确不假设有）。先在有代表性的任务上人工抽检伪标签，再批量推广。
- **所需资源**：数据：33,276 episodes（HF 统计）+ 状态/视频；算力：离线特征提取与重采样；接口：训练侧状态 key 已给出；不需要新硬件。
- **落地步骤**：(1) 定义 5–8 类通用阶段/接触事件；(2) 在子集上人工标注验证；(3) 批量伪标注 32 任务，统计每任务阶段分布与正例率；(4) 重采样/重加权训练，训练可选辅助头；(5) 与 RGPM 谓词对齐；(6) 离线 F1 与单任务 debug 验证。
- **风险**：无显式接触标签，伪标签有噪声；不同任务接触定义不同；重采样过度会导致过拟合少数轨迹；辅助头若影响主损失或不符合「单模型」理解需回退；夹爪状态受控制阈值/延迟影响。

### I3 SGCS：场景图碰撞盾（P0）

- **动机**：真机桌面存在干扰物、堆叠物和可能的人手干扰；VLA 输出一个 action chunk 连续执行多步，任何危险中间路点都可能撞翻物体或碰到人手；端到端模型无法给出硬几何保证。
- **与现有方案差异**：不同于纯端到端隐式避障；SGCS 用头部双目/视觉得到深度与物体几何基元，结合语义检测/实例分割、机器人 FK 与末端/关节限位，构建轻量场景图，对 chunk 中每一路点做**扫掠体积碰撞、工作空间与接近人手检查**；与任务先验/RGPM 接触掩码配合，区分「目标有意接触」与「非预期碰撞」；热路径只消费过滤后的 chunk，O(1)。
- **技术可行性**：头部双目提供立体信息，状态含 arm joint 与 EE pose；G1 运动学/FK 需从官方模型或 URDF 获取并标定；检测/分割可用成熟轻量模型或共享视觉编码器；初期只做桌面基元（桌面平面、包围盒、杯子/盒子/瓶子等）最稳，不需完整物理仿真。
- **所需资源**：数据：相机内参/外参标定、机器人运动学参数、桌面物体检测/分割权重；算力：在线轻量检测/几何计算（可滞后于策略周期）；接口：头部双目、状态、动作空间（joint/ee）；不额外依赖力传感器。
- **落地步骤**：(1) 标定双目、桌面平面与臂 FK，核对坐标帧；(2) 建立物体基元/场景图与机器人碰撞体；(3) 实现 chunk 路点碰撞/限位/人手接近检查；(4) 用 RGPM 阶段给出允许接触对象/时段；(5) 离线回放 + 静态/运动障碍测试；(6) 单任务 debug 验证误拦截与漏拦截；(7) 加入人为干扰让行测试。
- **风险**：深度噪声/反光/遮挡与标定漂移导致几何错误；目标接触被误拦截会降低成功率；人手检测假阴性会带来安全风险；存在「盾外」动作（例如快速运动/接触后滑动）；计算延迟挤占预算；仅靠视觉无法保证亚厘米级安全，需要保守裕量与回退。

### I4 OLTM：对象级桌面子图与持久记忆（P0/P1）

- **动机**：桌面物体可能被遮挡、移出视野、被人为移动；纯反应式策略缺少跨帧/跨 chunk 的物体级记忆，长程任务（整理类、装包、叠放）容易丢失目标或重复动作；泛化轴含位置变化/人为干扰/未见物品。
- **与现有方案差异**：不同于整场景稠密 SLAM/神经重建；OLTM 是**对象级、任务相关**的轻量地图：语义/实例 anchor、近似 6D 位姿或占据、可见性/置信度、与任务状态/子目标的关联、最近观察时间；跨 chunk/episode 持久化，支持遮挡/移动后的重定位查询；若接口允许再请求主动视角（pivot/waist 或小范围观察动作），否则仅做被动预测与记忆。
- **技术可行性**：4 路相机 + 双目深度可提供物体位置；检测/跟踪/分割可复用轻量模型；无需地图级闭环优化；先做任务关键物体集合（每任务 1–3 个）即可；主动视角受 `control_space`/pivot 接口限制，**默认按不可用设计**，作为可选增强并标注待手册确认。
- **所需资源**：数据：相机标定、任务物体清单、检测/分割权重；算力：在线轻量跟踪/位姿估计（可在策略周期外更新）；接口：4 路相机与状态；不假设可用基座移动或额外传感器。
- **落地步骤**：(1) 定义每任务对象与任务状态 schema；(2) 实现检测跟踪与深度投影/简单 6D 位姿；(3) 建立对象级 anchor 与可见性/置信度更新；(4) 将对象位置/状态作为策略上下文与 RGPM 谓词输入；(5) 测试遮挡/移走/复位场景；(6) 若接口确认支持 pivot/主动视角，再加重定位动作。
- **风险**：深度投影受标定/遮挡影响，6D 位姿漂移；未见物体检测失败；实例关联错误（杯子互换）；主动视角若接口不允许则收益受限；维护地图带来时延；人工干扰下检测置信度骤降。

### I5 反事实/双路一致性自检与失败恢复原语（P1）

- **动机**：中期失败（抓空、掉落、错位、干扰物阻挡）如果没有局部恢复，会把已完成步骤的收益丢掉；RGPM 自身也可能误判进度，需要自检。
- **与现有方案差异**：不同于「失败后整任务重来」或固定重试；对 RGPM 进度与视觉/状态变化做一致性检查，并可用轻量反事实测试（背景/干扰物变换或交换条件）检验策略是否依赖无关线索；失败按类型（抓空/滑落/错位/遮挡/人干扰/碰撞盾拦截）触发**受限恢复原语**（后退观察、重新抓取、重新放置、清障、等待），并设重试预算与安全回退；恢复原语由动作空间内的固定/学习者小技能或共享 VLA 提示执行，不增任务专属模型。
- **技术可行性**：确定性恢复原语较易先实现；反事实图像/条件测试可以离线或低频在线做，但成本高于单次推理；失败日志可从公开数据与单任务 debug 积累。
- **所需资源**：数据：失败回放/人工扰动日志、阶段/失败标签；算力：中（恢复策略训练/自检）；接口：动作空间与状态支持原语；需要安全回退策略。
- **落地步骤**：(1) 定义失败类型与恢复原语；(2) 用规则+RGPM 先实现最小恢复；(3) 收集单任务 debug 失败并校准触发阈值；(4) 有数据后训练恢复/自检小模块（仍共用单模型或确定性控制）；(5) 消融误触发与收益。
- **风险**：恢复动作可能把物体推得更远/造成新碰撞；误触发浪费步骤分时间；反事实在线成本高；可执行原语受动作空间与任务约束；自检无法发现共模错误（传感器/标定同时错）。

### I6 单一语言条件共享骨干 + 评分步骤辅助头（P0，底座）

- **动机**：必须满足单模型完成 32 任务；不同任务/阶段共享视觉与动作表征可提升数据效率；参考模型显示大 VLA 有能力但存在单帧记忆/延迟/精度问题。
- **与现有方案差异**：不同于 32 个独立模型/任务 Router；选择一条可获取且许可/接口兼容的公开 VLA 基线（如 WALL-OSS-0.5/MolmoAct 类，需核验权重与动作空间），用语言指令 + RGPM 子目标/阶段条件化；可在共享表征上增加轻量 step/phase/progress 辅助头以提升可解释性与表征，但权重保持单一 checkpoint；不默认用任务 ID embedding 做硬路由（若使用需确认规则）。
- **技术可行性**：HF 提供 LeRobot v3 数据、提交模板提供观测/动作预处理；参考模型代码/报告公开；但需核验控制空间（joint/ee）与相机输入对齐、模型许可、显存与吞吐；不假设某权重一定可用。
- **所需资源**：数据：全部 32 任务演示（33,276 episodes）；算力：单/多 GPU 微调与离线评测（具体未知）；接口：模型输入须适配模板的 4 相机/状态/语言与输出动作维度；辅助头训练成本低。
- **落地步骤**：(1) 核对候选骨干权重许可、输入相机与 joint/ee 动作格式；(2) 建立统一数据管线与动作归一化；(3) 跑通零样本/基线单任务 debug；(4) 加入语言+RGPM 条件微调与可选辅助头；(5) 全 32 任务训练与消融；(6) 检查单 checkpoint/接口合规。
- **风险**：候选权重不可用或与 G1 动作空间不匹配；单帧输入模型长程记忆受限；微调资源不足；辅助头影响动作损失；per-task adapter/MoE 若被判定非单模型则违规；模型许可证限制。

### I7 泛化反事实数据合成（P1；世界模型重资产部分暂缓）

- **动机**：泛化五轴（位置、干扰物、背景、未见物品、人为干扰）难以仅靠同分布演示覆盖；参考模型显示世界模型可生成数据（GigaBrain-0）但 DreamZero 类 WAM 亚厘米精度/计算成本高。
- **与现有方案差异**：不做无差别外观随机化；按五轴做**有标签保持校验的定向增强**：背景/桌布替换、干扰物插入、位置重放（真机/仿真可控变体）、相似物体替换/检索、人手干扰叠加；优先采集低成本真机变体；世界模型仅作为离线教师/数据生成器，不作为主策略，且需验证动作/几何一致性。
- **技术可行性**：图像背景/干扰物/人手叠加可离线批处理；位置变化最好在真机重放或仿真重映射，纯图像增强不能正确改变动作标签；未见物品替换需检查任务语义/尺寸；世界模型需要大量算力与质量筛选，暂缓。
- **所需资源**：数据：演示视频/状态、背景/物体素材、人工干扰采集；算力：离线增强/筛选（可选世界模型 GPU）；接口：训练侧；评测需真实泛化场景。
- **落地步骤**：(1) 按五轴拆分现有数据覆盖；(2) 先做背景/干扰物/人手合成与真机位置变体；(3) 校验动作标签不变性/语义一致性；(4) 与基线对比各轴泛化；(5) 资源允许时再评估世界模型教师。
- **风险**：纯视觉增强对几何/位置泛化作用有限；合成伪影/标签不匹配；未见物替换可能改变抓取可行性；世界模型幻觉与成本；真实泛化只能靠真实评测验证。

### I8 时延感知多端口共享推理与自适应 action chunk（P1）

- **动机**：评测记录响应时延与动作统计规律；支持 N 机器人并发、共享模型 concurrent 推理、按端口隔离状态；action chunk 固定长度在不同阶段/置信度下并非最优。
- **与现有方案差异**：不同于固定 `action_chunk_size=8` 的朴素实现；按 RGPM 阶段边界、动作置信度、近期时延 EMA 自适应缩短/延长 chunk（在模板允许范围内），配合端口级状态机、批处理/队列与陈旧动作丢弃/补偿；在阶段切换附近缩短 chunk 以便及时纠错。
- **技术可行性**：提交模板已支持 chunk 大小配置、并发与按端口隔离；可在 wrapper 层实现状态与队列；需要压测共享 GPU 下的批大小/延迟权衡。
- **所需资源**：算力：评测/推理服务器（GPU/CPU 压测）；接口：端口、reset、metadata/obs_delta_indices；数据：运行日志/时延统计。
- **落地步骤**：(1) 复现模板示例并测单端口基线时延；(2) 实现 PortState 与 reset 隔离测试；(3) 加入 chunk 自适应/时延补偿；(4) 多端口并发压测与超时处理；(5) 与固定 chunk 对比成功/步骤分/延迟。
- **风险**：批处理增大尾延迟；异步陈旧观测导致动作错位；chunk 过短增加推理次数；端口状态泄漏；评测对动作统计有额外约束（待手册确认）；自适应规则可能伤害模仿策略稳定性。

### I9 步骤感知的任务顺序/评分最大化调度（P1，需先确认评分语义）

- **动机**：部分任务含多个 scoring steps 与权重，若步骤间存在可交换顺序，按「高期望步骤增益/低风险/短时」选择下一子目标可能比固定演示顺序更稳；同时避免在不可行步骤上耗光预算。
- **与现有方案差异**：不同于固定复现演示顺序；用 info.json 的步骤描述/分值构建部分序约束，结合 RGPM 当前进度、碰撞盾风险与剩余时间选择下一子目标；不改变任务真实完成定义，不做评分投机。
- **技术可行性**：需确认步骤是严格顺序还是可部分重排、部分分如何累计；若严格顺序则退化为「按步骤推进+失败恢复」；调度器本身是规则/轻量搜索，不增加大模型。
- **所需资源**：数据：info.json 步骤/分值 + RGPM 进度 + SGCS 风险；算力：轻量 CPU；接口：无需新观测。
- **落地步骤**：(1) 核对手册/任务信息中步骤顺序与计分语义；(2) 建模部分序与风险代价；(3) 在确认可重排任务上做离线/单任务测试；(4) 若规则不明确则仅保留「按步骤推进」不启用重排。
- **风险**：误读评分语义导致违规或反效果；部分分规则未知；过度追求步骤分可能偏离完成标准（reward hacking 风险）；严格顺序任务上无收益。

## 4. 优先级与淘汰记录

| 状态 | 项目 | 理由 |
|---|---|---|
| **P0** | I1 RGPM、I2 阶段/接触重分段、I3 SGCS、I4 OLTM、I6 单共享骨干 | 直接对应核心指标/泛化/合规底座；可先离线验证 |
| **P1** | I5 恢复/自检、I7 反事实数据、I8 时延并发、I9 步骤调度 | 依赖 P0 基线与数据；需单独消融 |
| **暂缓** | 14B WAM 主路径；整场景稠密 SLAM；大规模世界模型预训练；per-task adapters/LoRA（合规未确认） | 资源/延迟/规则风险高；可作离线教师或等规则清晰 |
| **淘汰** | 32 独立任务模型；盲定时器阶段机；全接触一刀切碰撞拦截；只做外观随机化；在线长文本 CoT | 违反单模型精神、证据/物理约束不符或成本收益差 |

**本轮最值得押注**：**I1 RGPM + I2 阶段/接触重分段**（核心），I3/I4 作为可插拔增强。理由：直接对齐「成功率 + 步骤分」双指标与公开失败证据，可以最少新增大模型成本先把部分完成变成完整完成，并让失败可定位、可恢复、可评测。

## 5. 混合架构伪代码（接口与状态隔离）

```python
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple
import numpy as np

@dataclass
class PortState:
    task_id: Optional[str] = None
    rubric: Optional[dict] = None
    step_index: int = 0
    progress: float = 0.0
    phase: str = "idle"
    failure: Optional[str] = None
    latency_ema: float = 0.0
    retry_budget: int = 2
    chunk_cache: Optional[np.ndarray] = None

    def reset(self, task_id: Optional[str], rubric: Optional[dict]):
        self.__init__(task_id=task_id, rubric=rubric)  # 简化：实际清空所有字段与缓存


class ScopeVLAPolicy:
    """单共享 VLA + RGPM + OLTM + SGCS；按端口隔离状态。"""

    def __init__(self, cfg, token):
        self.cfg = cfg
        self.token = token
        self.backbone = load_shared_vla(cfg.backbone)   # 单一权重，32 任务共享
        self.rubrics = load_official_rubrics(cfg.task_root)  # 离线解析 info.json
        self.rgpm = RubricProgressMonitor(self.rubrics, cfg.rgpm)
        self.oltm = ObjectTabletopMap(cfg.calib, cfg.oltm)
        self.sgcs = SceneGraphCollisionShield(cfg.robot_fk, cfg.calib, cfg.sgcs)
        self.ports: Dict[str, PortState] = defaultdict(PortState)
        self.obs_cfg = cfg.obs_delta_indices

    def reset(self, port_id: str = "default", task_id: Optional[str] = None):
        st = self.ports[port_id]
        st.reset(task_id, self.rubrics.get(task_id))
        self.oltm.reset(port_id)
        self.rgpm.reset(port_id)
        return None

    def get_action(self, obs: dict, port_id: str = "default"):
        st = self.ports[port_id]
        # 0) 只读取提交模板允许的 key；language offset 必须为 [0]
        frame = parse_obs(obs, self.obs_cfg)
        if st.rubric is None and frame.language:
            st.rubric = self.rubrics.match_language(frame.language)  # 若模板未提供 task_id

        # 1) OLTM：更新对象级桌面子图（可用缓存/低频更新）
        scene = self.oltm.update(port_id, frame)

        # 2) RGPM：基于视觉/proprio/夹爪/语言评估当前 scoring-step 谓词
        progress = self.rgpm.step(port_id, frame, scene, st)
        if progress.step_completed:
            st.step_index = progress.next_step_index
            st.retry_budget = 2
        st.phase, st.failure = progress.phase, progress.failure

        # 3) 单骨干条件化：语言 + 当前子目标/阶段提示（不是任务专属权重）
        cond = build_condition(frame.language, progress.active_step,
                               progress.phase, progress.progress)
        chunk, conf = self.backbone.infer(frame, cond)

        # 4) SGCS：允许目标接触；拦截非预期碰撞/人手接近/越界
        contact_mask = self.rgpm.expected_contact_mask(progress)
        plan = self.sgcs.filter_chunk(
            chunk=chunk, scene=scene, robot_state=frame.state,
            contact_mask=contact_mask, human_guard=True)

        if plan.vetoed_all and st.retry_budget > 0:
            # 5) 失败恢复：受限恢复原语（后退观察/重抓/重放/清障/等待）
            chunk = self.rgpm.recovery_action(st.failure, frame, scene, st)
            plan = self.sgcs.filter_chunk(
                chunk=chunk, scene=scene, robot_state=frame.state,
                contact_mask=None, human_guard=True)
            st.retry_budget -= 1
        elif plan.vetoed_all:
            chunk = self.sgcs.safe_hold_or_retreat(frame.state)
            plan = self.sgcs.filter_chunk(
                chunk=chunk, scene=scene, robot_state=frame.state,
                contact_mask=None, human_guard=True)

        # 6) 自适应 chunk 长度 + 时延补偿（在模板允许范围内）
        chunk = adapt_chunk(plan.chunk, progress, conf, st)
        st.latency_ema = 0.9 * st.latency_ema + 0.1 * plan.latency
        st.chunk_cache = chunk

        # 7) 转换为提交模板动作（joint 或 ee 二选一）
        return to_submission_action(chunk, self.obs_cfg)
```

**关键约束**：`metadata.control_space` 必须在 `"joint"`/`"ee"` 中二选一；`obs_delta_indices` 与 `observation.language` offset `[0]` 按模板配置；`reset` 需按端口清空 RGPM/OLTM/SGCS 状态；`action_chunk_size` 的自适应只在模板允许范围与动作统计约束内进行（待手册确认）。

## 6. 数据/训练流水线（离线）

```python
# 1) 评分步骤 -> 可解释谓词/事件 schema（半自动 + 人工复核）
for task in all_32_tasks:
    rubric = load_info_json(task.slug)             # scoring steps、分值、描述
    draft = llm_assisted_predicate_draft(rubric)   # 生成谓词模板与检测方式
    schema = human_review(draft)                   # 必须人工确认歧义/接触/容器关系
    task_rubrics[task.slug] = schema

# 2) LeRobot v3 演示 -> 阶段/接触事件与步骤标签
for ep in load_lerobot_episodes(all_32_tasks):
    events = detect_phases_and_contacts(           # 30 fps 状态+视频
        ep.arm_qpos, ep.gripper, ep.ee_pose, ep.images)
    step_labels = evaluate_step_predicates(ep, schema, events)
    # 校正极低正例覆盖（如公开提交暴露的 1/1630 类问题）
    windows = balanced_sample_windows(ep, events, step_labels,
                                      positive_ratio_target=...)
    dataset.add(ep, windows, aux_targets={phase: events.phase,
                                          contact: events.contact,
                                          step: step_labels})

# 3) 泛化五轴定向增强（保持动作标签语义，先真实/可控变体，后合成）
aug = build_variants(dataset, axes=["position", "distractor", "background",
                                    "unseen_object", "human_interference"])

# 4) 单共享骨干多任务训练：动作主损失 + 轻量阶段/步骤辅助损失（可选）
loss = L_action(chunk, target) + λ_phase * L_phase + λ_step * L_step_progress
```

**说明**：辅助损失/头是否计入单模型由手册口径确认；若不允许额外头，可将 RGPM 保持为独立轻量规则/检测器用于条件化与评测，不改变策略权重数量。伪标签必须抽检；图像空间增强不等于几何泛化，位置变化优先真机/仿真可控重放。

## 7. 实验设计（UB-E01–UB-E10）

| 实验 | 目标与设置 | 主要指标 | 基线/对照 | 预注册建议判据 |
|---|---|---|---|---|
| UB-E01 步骤/阶段数据质量 | 32 任务 rubric 谓词与阶段/接触伪标签离线验证 | 谓词/阶段宏 F1、每任务正例覆盖率、人工抽检错误率 | 盲定时器/固定窗/原始采样 | 相对基线显著提升；抽检错误率可控；正例覆盖不再极端失衡 |
| UB-E02 RGPM 离线进度 | 留出演示上预测 step 完成/失败/进度校准 | 步骤完成 AUC、进度 MAE、失败提前量、校准误差 | 帧级成败分类器、定时器 | 步骤 AUC/提前量相对基线提升且校准合理 |
| UB-E03 单任务 debug 集成 | 选低分/高失败任务（如 T06/T10/T14/T17/T20/T24）跑不计分 debug | 任务成功、步骤分、恢复率、时延/超时 | 基线 VLA、+RGPM、+SGCS/OLTM | 步骤分/成功率提升且无接口超时；结果仅作 debug 证据 |
| UB-E04 SGCS 碰撞 | 离线几何用例 + 真机静态/运动障碍/人手替身 | 非预期碰撞率、目标接触误拦截率、任务成功变化、p99 过滤开销 | 无盾、全接触拦截 | 非预期碰撞零/大幅下降；误拦截可接受；开销在预算内 |
| UB-E05 OLTM 记忆 | 遮挡、移走、复位、人手干扰场景 | 对象重定位成功率、找物/恢复时间、任务成功 | 无记忆策略 | 遮挡/移动场景成功与恢复时间优于基线 |
| UB-E06 模块消融 | base/+RGPM/+SGCS/+OLTM/组合；固定其他因素 | 成功率、步骤分、时延、失败类型分布 | 全组合消融 | 各模块贡献可解释；无模块导致显著回退 |
| UB-E07 泛化五轴 | 位置/干扰物/背景/未见物/人为干扰逐轴压力（debug+全量） | 每轴成功率/步骤分、失败分类 | 基线 vs 完整方案 | 五轴不出现明显回退，重点轴提升 |
| UB-E08 时延与并发 | 单端口至多端口并发、共享推理、状态隔离测试 | p50/p95 时延、超时率、状态泄漏数、动作统计 | 固定 chunk/单端口 | 状态隔离零泄漏；无超时；精度不降 |
| UB-E09 失败恢复/自检 | 注入抓空、掉落、错位、阻挡、人手干扰 | 恢复成功率、耗时、额外步骤分、误触发率 | 无恢复/整任务重试 | 恢复有正收益且无碰撞/安全违规 |
| UB-E10 全量 32 任务 | 计分多任务评测（真实提交为准） | 平均成功率、平均步骤分、逐任务/逐泛化轴、资源/延迟 | 公开基线 + 自基线 | 以实际提交为准；不事先宣称官方榜单结果 |

**报告口径**：所有任务同时报成功率与步骤分；离线/单任务 debug/多任务评测严格分列；碰撞盾触发、RGPM 误报、伪标签错误、时延分位数均单独报告；不把离线提升等同于真机提升。

## 8. 风险与合规清单

**规则/合规（均需手册确认）**：
1. 单模型口径：单 checkpoint 共享骨干、语言/任务描述条件化、辅助头、per-task adapter/MoE 是否允许；
2. 任务元数据（info.json/scoring steps）用于条件化或自动标注是否允许；
3. 观测 key/offset、`image_resize`、`action_chunk_size`、`control_space` 互斥、`language` offset `[0]`、handshake token 与端口状态隔离要求；
4. 是否允许 pivot/主动视角动作；`active view` 默认关闭直至确认；
5. 评分步骤的部分分/顺序语义；debug 与计分模式区别；禁止利用评测接口/私有信息。

**技术风险**：
- SGCS 过度保守 → 误拦截目标接触、成功率下降；深度/标定/遮挡误差 → 漏检；人手检测假阴性 → 安全风险；应设保守裕量、人工干扰测试与安全回退。
- RGPM 谓词歧义/检测误判 → 错误进度与恢复；需人工复核 + 置信度门控 + 失败可观测日志。
- OLTM 位姿漂移/实例错配/未见物体失败；主动视角受接口限制。
- 数据伪标签噪声、正例重采样过拟合、辅助头干扰主策略；需抽检与消融。
- 单共享骨干资源/许可/动作空间适配风险；不假设某开源权重可用；不假设算力无限。
- 世界模型教师成本高、视频误差/亚厘米精度问题（参考 DreamZero 报告），暂缓主路径。
- 评测响应时延/并发/批处理尾延迟；动作统计异常可能被评测记录（合规层面需保持自然合理，不绕过）。

## 9. 32 任务映射（info.json 来源：`https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07`，检索 2026-12-26）

| ID | slug | 中文名/别名 | ID | slug | 中文名/别名 |
|---|---|---|---|---|---|
| T01 | `hang_the_cup` | 挂杯子 | T17 | `organize_stationery` | 整理文具 |
| T02 | `fruit_basket_collection` | 水果装篮 | T18 | `pack_bag` | 装包 |
| T03 | `pack_the_doll` | 装玩偶 | T19 | `zip_up` | 拉拉链 |
| T04 | `sort_fruit` | 水果分类 | T20 | `paper_cup_stacking` | 纸杯叠放 |
| T05 | `disconnect_ethernet` | 拔网线 | T21 | `clear_plates`（ArrangePlates） | 收盘子/摆盘 |
| T06 | `color_arrangement` | 颜色排列 | T22 | `spell_robot` | 拼机器人 |
| T07 | `place_photo_frames` | 摆放相框 | T23 | `store_racket`（StorePaddle） | 收球拍 |
| T08 | `organize_bookshelf` | 整理书架 | T24 | `sort_food_conveyor`（ConveyorSorting） | 传送带食物分类 |
| T09 | `toolbox_storage` | 工具箱收纳 | T25 | `stack_cups`（StoreCups） | 叠杯子 |
| T10 | `plug_charger` | 插充电器 | T26 | `plug_in_ethernet` | 插网线 |
| T11 | `pick_out_battery` | 取电池 | T27 | `stack_bowls_three`（StackBowls） | 叠三个碗 |
| T12 | `unlock` | 解锁 | T28 | `store_earphones` | 收耳机 |
| T13 | `organize_test_cube` | 整理测试方块 | T29 | `pack_iphone`（PackPhone） | 装手机 |
| T14 | `open_pill_bottle`（PourOutMedicine） | 开药瓶/倒药 | T30 | `remove_pinned_note` | 取钉住的便签 |
| T15 | `organize_tools` | 整理工具 | T31 | `pencil_case`（OrganizePencilCase） | 整理铅笔盒 |
| T16 | `fold_towel` | 叠毛巾 | T32 | `syring_water`（SyringeWaterTransfer） | 注射器移水 |

## 10. 来源与检索状态（检索日期均为 2026-12-26）

| 来源 | 链接 | 核验状态与用途 |
|---|---|---|
| 官方站点 | https://unibot.unitree.com/ | webfetch 可读；赛事入口 |
| 挑战页 | https://unibot.unitree.com/challenges.html | 已读；32 任务、五泛化轴、数据口径 |
| 排行榜 | https://unibot.unitree.com/leaderboard.html | 已读；榜单快照 |
| 运行记录 | https://unibot.unitree.com/runs.html | 已读；任务级成功/步骤分样例 |
| 任务详情 | https://unibot.unitree.com/details.html?model=...&user=... | 已读；运行详情样例 |
| 任务元数据 | https://unibot.unitree.com/tasks_v2/<slug>/info.json?v=2026-07 | 32 个全部取得；步骤/描述/泛化提示 |
| 中文参赛手册（飞书） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | **正文未取到（仅图片/空）**；评分与合规细则待确认 |
| 英文参赛手册（飞书） | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | **正文未取到**；同上 |
| Hugging Face 数据集集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 已取 API；32 数据集、33,276 episodes、格式/机器人/相机信息 |
| 提交模板 | https://github.com/unitreerobotics/unibot_submission | 已读 README/example；Policy 接口、控制空间、观测 key、并发与端口隔离 |
| 参考模型 UnifoLM-WLA | https://github.com/unitreerobotics/UnifoLM-WLA | 已查；官方参考实现 |
| 公开个人提交 | https://github.com/palontologist/unibot-muscle-memory | 已读 PROGRESS.md；盲定时器/夹爪阈值/正例覆盖旁证（非官方结论） |
| 媒体报道 | https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html （2026-07-11）；https://tech.ifeng.com/c/8ueO0H1KMK7 （2026-07-10）；https://www.sohu.com/a/1048649291_122066678 （2026-07-10） | 背景交叉核验；以官网/数据为准 |
| MolmoAct | https://arxiv.org/abs/2508.07917 | 已查；深度 tokens + 2D trace + action tokens |
| WALL-OSS / WALL-OSS-0.5 | https://arxiv.org/abs/2509.11766 ；https://arxiv.org/abs/2605.30877 | 已查；4B native VLA、单帧输入限制长程记忆 |
| DreamZero | https://arxiv.org/abs/2602.15922 ；https://dreamzero0.github.io/ | 已查；14B 视频扩散 WAM、7Hz 可达、视频生成误差/亚厘米精度瓶颈 |
| GigaBrain-0 | https://arxiv.org/html/2510.19430 ；https://gigabrain0.github.io/ | 已查；世界模型生成数据+RGBD+embodied CoT |
| 其他对照 | π0.5、GR00T、Spirit-v1.5、DM0 公开报告/页面 | 背景对照；未在本轮作为主方案依据 |

**本轮最大风险（一句话）**：评分步骤谓词/阶段伪标签若定义错误或与手册评分语义不一致，RGPM 会把错误进度传给策略并触发错误恢复，而 SGCS 的标定/深度误判又可能同时造成「该拦未拦」或「不该拦乱拦」，两者叠加会让方案在实机上既不安全也不高分——必须先做人工抽检、保守裕量与逐模块消融，再谈全量收益。

**本轮一句话押注**：最值得押注的是以 **RGPM（评分步骤对齐的可解释进度监视器）+ 阶段/接触重分段数据** 为核心、以 **SGCS 场景图碰撞盾**与 **OLTM 对象级桌面子图**为可插拔增强的 **SCOPE-VLA**；它直接对齐「成功率 + 步骤分」双指标并坚持单模型合规。
<!-- ARTIFACT:END -->
