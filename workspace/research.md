<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：抓取位姿估计、大语言模型、传感器融合）

> 灵感驱动研究循环 · 第 1 轮（新循环；读取并修剪状态文件中上一循环的 I-20）· 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19

## 0. 检索核验与对上一循环的修剪

- **核验对象**：检索指向宇树科技 UniBot 世界挑战赛（`unibot.unitree.com`），不是其他同名 UniBot 产品；以下按该赛事展开。[S1][S2][S3]
- **官方赛制事实**：32 项真实世界桌面操作任务；约 32,000 条演示、169 小时真机数据；G1 人形 + Dex1 夹爪；五类泛化场景（位置变化、干扰物、桌面背景、未见物品、人为干扰）；按平均成功率与步骤分综合排序；评测在真机集群上进行，选手需自行部署模型服务器，由评测端远程连接。[S1][S2][S7][S9]
- **官方接口事实**（这是本轮最重要的约束核验）：policy 只需实现 `metadata`、`get_action(obs)`、`reset()`；控制空间二选一：`joint` 或 `ee`；观测清单只有四路 RGB（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）、双臂 7 维关节、双臂 6 维 EE 位姿、夹爪开度、15 维 lower_body 和语言指令；动作是双臂目标（joint 或 6 维 EE pose）、双夹爪、7 维 `pivot`；另需携带 token，暴露从 8765 起的 N 个连续端口，并保持延迟平滑、动作统计规律稳定。[S6]
- **数据事实**：32 个 HuggingFace 仓库，每个任务一个；每帧四路相机（头部双目 `head_stereo_left/right` 已矫正 + 两个腕部相机），640×480@30fps，LeRobot v3，Apache-2.0；状态包含关节、EE 位姿、夹爪开度、躯干/腿部及 `state_d435` 等字段；历史版本约 811GB。[S7][S8][S9]（本轮另核验 `meta/info.json`：如 `HangCup` 为 1,043 条 episode，`PaperCupStacking` 为 969 条，`OrganizeTools` 为 1,032 条；[S8]）
- **对 I-20 的修剪**：状态文件里上一循环的 I-20（GMP-Map）假设可直接读取深度图、IMU/音频、并可重构机构（换夹爪指尖、腕部伸缩、轮距等）。官方 API 中**没有**深度输入、IMU、音频或形态执行通道，这些假设在真机评测时拿不到输入/发不出命令。因此本轮剪掉 I-20 的“直接深度相机 / 可重构机构 / 情感语音”三项，仅保留其“显式几何基元 + 不确定性传播 + 融合”的思想，并迁移到官方真实可用的模态：**头部双目 RGB（可计算视差/深度）+ 双腕 RGB + 关节/EE 本体状态 + 夹爪开度 + 时序历史 + 语言指令**。[S6][S8]

## 1. 榜单事实与头部方案的真实瓶颈

### 1.1 榜单快照（检索日 2026-12-19）

| 排名 | 模型 / 用户 | 平均成功率 | 步骤分 | 公开线索（需谨慎：官方未披露训练细节） |
|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | MolmoAct 系列是 Action Reasoning Model，强调深度感知 token、图像空间 waypoint 与动作解码；榜单详情页出现 `MolmoAct2` 型号。[S3][S11] |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | WALL-OSS 系列是统一跨层 CoT 的 VLA（推理、子任务规划、动作），0.5 版本为 4B、Apache-2.0、可部署。[S3][S12] |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | DreamZero 是 14B World Action Model，基于 Wan2.1-I2V-14B，联合预测未来视频与动作，实时约 7Hz。[S3][S13] |
| 4 | spirit / VLAGO | 25.9% | 34.4 | 公开信息有限，从运行记录看为 VLA 类方案。[S3][S4] |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | 公开信息有限。 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | 运行详情页出现 `PI-0.5`，π0.5 是高层子任务 + 低层动作 chunk 的共训 VLA。[S3][S4][S14] |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | 公开信息有限。 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | GR00T 为 NVIDIA 人形 VLA 系列命名线索。 |

> 榜首成功率 29.7%，仍不到 30%；第四名已经降到 25.9%，第八名 20.5%。前两名步骤分几乎相同（39.0 vs 38.9），说明头部差距不仅来自“做完”，也来自稳定性与局部推进；但 39.0/100 的步骤分也说明**任务完成度仍很低**。

### 1.2 运行记录给出的任务级信号

公开 `runs.html` 只给出示例记录，而非完整 32×模型矩阵：`DreamZero` 在 Paper Cup Stacking 为 25.9%/35.2、Fold Towel 为 23.3%/31.6；`VLAGO` 在 Organize Pencil Case 为 21.2%/28.1、Color Arrangement 为 25.7%/34.2、Disconnect Ethernet 为 33.4%/44.4；`DM` 在 Organize Tools 为 19.1%/25.8；`PI/RoboReasoner` 在 Pick Out Battery 为 23.4%/31.5、Unlock 为 28.2%/37.8。[S4] 这些样本提示：小物体/细长件/密集工具（电池、铅笔盒、工具）成功率偏低，而几何关系较简单的插拔任务相对高一些；步骤分通常高于成功率约 8–11 个点，说明失败案例中仍有可观的“部分完成度”。[S4]

### 1.3 四类头部方案的做法与共同瓶颈（推断，非官方披露）

| 方案家族 | 代表线索 | 优势 | 与 30% 瓶颈相关的短板 |
|---|---|---|---|
| Action-Reasoning VLA | MolmoAct / MolmoAct2 | 3D 空间推理、waypoint 分解、开放数据与泛化 | 以图像空间 waypoint / 2D depth-aware tokens 作为中间表示，**没有显式的 SE(3) 抓取位姿与多视角几何置信度**；对 2–3cm 的小物体、细长物和遮挡，2D 定位误差直接变成抓空/夹偏 |
| CoT / 分层 VLA | WALL-OSS / π0.5 / RoboReasoner | 语言理解、子任务规划、长时序泛化 | 语言 CoT 解决“做什么”，不直接解决“夹爪在 6D 空间里从哪个方向、夹哪一点”；高层推理错误会级联；若每步在线推理，延迟和动作抖动会成为接口可信度风险 |
| World Action Model | DreamZero | 视频动力学预测、未见任务/环境的泛化、视觉先验强 | 14B 级视频扩散模型显存与延迟成本高（权重约 26GB、公开数据 150ms 级）；视频预测的“视觉合理”不等于“接触几何精确”；对透明/反光/小物体和精确力闭合缺乏显式约束；N 端口并发部署昂贵 |
| 纯端到端 VLA | VLAGO / xembody / gr00t 等 | 架构统一、工程链路短 | 四路相机 + 本体 + 语言全部压进一个黑盒策略，缺少对抓取阶段的显式几何监督；在分布外背景/干扰/未见物体下易学到语言-场景捷径；失败后无结构化恢复 |

**共同瓶颈（本轮的核心判断）**：

1. **语义到控制的 6D 几何鸿沟**：视觉-语言特征强于语义，弱于毫米级/角度级抓取位姿。G1 的 Dex1 夹爪只有开/合，夹持窗口窄；抓取位姿差 2–3 cm 或 15° 就可能从“抓住”变成“推走/夹空”。[S4][S8]
2. **多视角与本体信号没有被显式融合**：头部双目本来提供了可恢复度量尺度的立体几何，腕部相机提供抓取点近景，关节/EE 位姿提供机器人自身运动与标定锚点，夹爪开度/跟踪误差提供接触代理；但常见 VLA 只是把它们当多路 token 拼接，没有做不确定度传播、跨视角假设关联与接触验证。[S6][S8]
3. **LLM 的用法层次不对**：LLM 擅长把任务指令拆成目标、约束、成功条件与抓取语义（如“夹电池扁平侧、别碰旁边电池”“夹杯沿/把手”），但不擅长直接输出毫米级 6D 控制；把 LLM 放在每步在线决策既慢又会出现高阶幻觉。应把 LLM 放在 **episode 起点的任务契约编译**，并缓存/蒸馏，让低层几何与 VLA 承担实时闭环。
4. **缺少“抓取失败后的结构化恢复”**：抓空、夹滑、碰撞后若继续按原策略走，既伤成功率也伤步骤分；需要在夹爪闭合后验证物体是否随夹爪移动，并更新抓取假设、换候选或换视角。

## 2. 三个灵感词的碰撞：抓取位姿估计 × 大语言模型 × 传感器融合

- **抓取位姿估计**：不要只让 VLA 输出动作 chunk 再“期望”它学会抓取；应把 6-DoF 抓取位姿显式变成中间变量 \(g=(R,t)\in SE(3)\)，并利用演示里“夹爪闭合瞬间的 EE 位姿”作为天然监督标签——32 个任务、约 3.3 万条演示可以自动挖出数万级 G1 抓取位姿样本，不需要额外采购标注。
- **大语言模型**：在 `reset()`/首个观测时把任务语言编译成结构化 **Task Contract**：目标物体与指代、功能抓取部位（affordance）、子阶段、抓取/放置约束、成功谓词、恢复策略；对未见物品用开放词表 VLM/LLM 生成约束；32 个任务指令可预编译缓存；运行时不让 LLM 进入每步热路径。
- **传感器融合**：用头部双目立体得到度量点云，双腕相机做近景验证与细化，EE/关节位姿做坐标系锚定，夹爪开度与跟踪误差做接触代理；把每个视角产生的抓取候选表示为 SE(3) 高斯，做协方差传播、跨视角/跨时间关联、加权融合与不确定度门控；不确定时只信 VLA 或触发主动视角，确定时把几何抓取位姿作为 EE 目标注入。

## 3. 主设想：I-21 LAGF-VLA（Language-Anchored Grasp-Fusion VLA）

**一句话**：把 LLM 限制在“读题生成任务契约”，把双目 + 双腕 + 本体/夹爪时序融合成“不确定性感知的 SE(3) 抓取假设场”，再把高置信抓取位姿以残差/waypoint 方式注入一个 EE 空间 VLA；抓完用夹爪/视觉验证，失败则更新假设并重抓。

关键点：
1. **任务契约是语义先验，不是实时控制器**：`reset()` 后按语言缓存；无界外 LLM 调用；32 个任务可预编译，未见指代走 VLM 开放词表 + LLM 约束模板。
2. **G1-Grasp-Bank 数据引擎**：从公开 32k 演示自动抽取夹爪闭合前后帧的 EE pose、双目/腕部画面、目标掩码与任务文本，训练 G1 域内抓取头与不确定度校准；这是数据维度的最大杠杆，完全使用官方公开数据。
3. **跨视角抓取假设融合**：头部双目给全局度量几何，腕部给接触近景；在 SE(3) 上用高斯乘积/EM 做跨视角与跨时间融合；对透明/反光/遮挡物体由立体匹配置信度与视觉一致性显式降权；高不确定时触发主动视角或回退 VLA。
4. **EE 空间几何注入**：官方允许 `control_space="ee"`，动作本身就是 base 下的 6 维 EE 目标；把几何抓取位姿直接作为抓取阶段 waypoint 与 VLA 动作 chunk 融合，避免关节空间 IK 误差；仅在抓取阶段、低不确定度、跨视角一致的条件下注入。
5. **失败检测与恢复**：夹爪闭合后比较腕部视觉/物体位移/EE 跟踪误差与夹爪开度；失败则打开、退避、更新抓取假设（降权失败候选）并换候选取向；有重试上限，避免拖垮步骤分。

**与现有方案的差异**：头部 VLA/WAM 大多是“观察→动作 chunk”的端到端映射，或以图像 waypoint/视频预测为中间量；LAGF-VLA 增加一个**可独立训练、可解释、可标定不确定度的 6-DoF 抓取假设场**，LLM 只做低频任务编译，几何只在抓取阶段注入，且完全贴合官方观测/动作契约。它可以叠加在 MolmoAct/WALL-OSS/UnifoLM/GR00T 等任何 VLA 基座上。

**本轮最大风险**：官方观测不含相机内参/外参，头部双目与 `cam_left_high/right_high` 的对应、腕部外参需从 URDF/数据字段/手眼标定恢复；透明/反光物体（试管、玻璃杯、注射器）立体匹配误差大；若标定或深度置信度不达标，几何注入可能反而破坏强 VLA 基线。对策：先做标定与重投影验收；设不确定度门控与一键回退纯 VLA；把几何注入仅限 EE 抓取阶段；所有提升必须通过消融与官方 debug 单任务验证。

## 4. 本轮结论

**最值得押注的一句话**：用 LLM 在 episode 起点编译任务契约、用头部双目+双腕+本体时序融合出带不确定度的 SE(3) 抓取假设场，并以 EE 空间 waypoint 残差注入 VLA；这是对“榜首不到 30%”最直接、且与官方接口/数据完全对齐的切口（I-21 LAGF-VLA）。

---

### 来源与检索日期（均为 2026-12-19 检索/读取）

- [S1] UniBot World Challenge 首页：https://unibot.unitree.com/
- [S2] 挑战赛任务集与规则入口：https://unibot.unitree.com/challenges.html
- [S3] 排行榜：https://unibot.unitree.com/leaderboard.html （头部模型/用户、平均成功率、步骤分快照；详情页如 `https://unibot.unitree.com/details.html?model=MolmoAct2&user=DexHacker` 静态抓取未返回明细）
- [S4] 运行记录：https://unibot.unitree.com/runs.html
- [S5] 官方参赛手册链接（由挑战赛页给出，直接抓取返回重定向/JS 空页，未能独立读取全文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 与 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- [S6] 提交模板与接口规范：https://github.com/unitreerobotics/unibot_submission （`README.md` / `README.zh.md`；2026-12-19 读取）
- [S7] UniBot-V1 Challenge Dataset 合集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S8] 数据集卡与 `meta/info.json` 示例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup 、`.../G1_Dex1_PaperCupStacking`、`.../G1_Dex1_OrganizeTools`（2026-12-19 读取）
- [S9] Kinetic Blocks 数据集事实页：https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge
- [S10] UnifoLM-VLA 官方仓库：https://github.com/unitreerobotics/unifolm-vla
- [S11] MolmoAct 官方介绍：https://allenai.org/blog/molmoact
- [S12] WALL-OSS 官方仓库/模型卡：https://github.com/x-square-robot/wall-x 、https://huggingface.co/x-square-robot/wall-oss-0.5
- [S13] DreamZero 项目页/仓库/论文：https://dreamzero0.github.io/ 、https://github.com/dreamzero0/dreamzero 、https://arxiv.org/html/2602.15922v1
- [S14] π0.5 官方博客：https://www.pi.website/blog/pi05
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · I-21 LAGF-VLA 完整设计 + 创新点清单 v1.0 · 第 1 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期：**2026-12-19**
> 版本关系：新循环第 1 轮；承接状态文件上一循环 I-20（GMP-Map），**已修剪**其与官方 API 不符的深度相机/可重构机构/情感语音模块，保留“显式几何 + 不确定性 + 融合”方法论并迁移到 I-21。
> 主要来源：[S1]-[S21]（见文末，均为 2026-12-19 检索/读取）。

## 0. 结论先行

1. **主押注（I-21 LAGF-VLA）**：LLM 只在 episode 起点编译任务契约（Task Contract）；头部双目 RGB 估计度量深度、与双腕 RGB、关节/EE 位姿、夹爪开度、时序历史融合成**不确定性感知的 SE(3) 抓取假设场**；在 `ee` 控制空间把高置信抓取位姿作为 waypoint/残差注入 VLA；夹爪闭合后做接触/位移验证，失败则更新假设并重抓。
2. **为什么是现在**：榜单头部仅 29.7% 平均成功率、39.0 步骤分（[S3]）；公开运行记录里 Organize Tools 19.1%、Organize Pencil Case 21.2%、Pick Out Battery 23.4%（[S4]），小物体/密集桌面任务的精确抓取是共同失分点。头部模型分别受限于 2D 语义到 6D 控制的鸿沟（MolmoAct 类）、CoT 语言规划不保证毫米级几何（WALL-OSS/π0.5 类）、14B 视频世界模型推理成本与接触几何精度（DreamZero 类）[S11][S12][S13][S14]。
3. **本轮 P0**：I-22 G1-Grasp-Bank 数据引擎；I-23 LLM Task Contract Compiler；I-24 SE(3) 抓取假设场与多视角融合；I-21 主线集成。
   **P1**：I-25 失败检测与恢复；I-26 接口工程（EE 控制、动作块时序集成、N 端口隔离/延迟平滑）；I-27 轻量世界模型验证器（可选）；I-28 泛化增广与未见物品课程。
4. **量化目标（假设/验收线，非实测结果）**：官方 32 任务平均成功率 **33–35%**（对比榜首 29.7%），步骤分 **42–44**（对比 39.0）；离线抓取位姿召回@5 ≥ 80%、平移中位误差 ≤ 1.5 cm、旋转中位误差 ≤ 10°；推理 p95 延迟在实测预算内且波动小；详见 §6。
5. **接口对齐**：全程只使用官方观测/动作字段；不假设深度图、IMU、音频、力/触觉或可重构机构；动作主选 `control_space="ee"`（与 6-DoF 抓取位姿天然对齐），并保留 `joint` 对照实验。[S6]

## 1. 创新点清单（持续迭代 v1.0）

### 1.0 清单总览

| ID | 创新点 | 状态 | 优先级 | 主要维度 | 一句话验收抓手 |
|---|---|---|---|---|---|
| I-21 | LAGF-VLA：语言锚定抓取融合 VLA | 新增·主押注 | P0 | 架构（VLA + 显式几何） | 官方平均成功率 ≥ 33–35%，步骤分 ≥ 42–44 |
| I-22 | G1-Grasp-Bank 抓取位姿数据引擎 | 新增 | P0 | 数据 | 自动抽取数万级 G1 域抓取标签并完成 QC |
| I-23 | LLM Task Contract Compiler | 新增 | P0 | LLM / 语义 | 32 任务契约 100% 解析，在线零 LLM 调用 |
| I-24 | SE(3) 抓取假设场 + 多视角/时序融合 | 新增 | P0 | 传感器融合 | 跨视角关联 + 不确定度门控；消融 ≥ +1–2 pp |
| I-25 | 失败检测、阶段验证与闭环重抓 | 新增 | P1 | 训练/控制策略 | 失败检测召回 ≥ 85%，重抓成功率可量化 |
| I-26 | 接口工程：EE 控制、chunk 集成、N 端口 | 新增 | P1 | 接口工程 | 延迟平滑、无拒绝动作、状态严格隔离 |
| I-27 | 轻量世界模型验证器（混合架构） | 新增 | P1（条件推进） | World Model / 混合 | 离线候选重排增益；p95 预算内才上真机 |
| I-28 | 泛化增广与未见物品课程 | 新增 | P1 | 数据/训练策略 | 五类泛化场景离线/在线均不退化 |
| I-20a | 直接深度相机语义几何 | 已修剪 | — | — | 官方无深度输入；思想并入 I-24 的立体深度 |
| I-20b | 可重构机构/形态联合优化 | 已修剪 | — | — | 官方无形态执行通道；从清单移除 |
| I-20c | 情感语音韵律意图先验 | 已修剪 | — | — | 官方无音频输入；从清单移除 |

> 说明：I-20a/b/c 仅作为上一循环遗产记录；本轮及其后迭代不再将其作为前置依赖。I-21 可独立成立，I-22–I-28 为其子模块或可并行推进的增强项。

### 1.1 I-21 LAGF-VLA（P0，主押注）

- **动机**：榜首 <30% 的核心不是“不会理解任务”，而是“语义到 6D 接触几何的最后 2–3 cm”不稳定；同时官方接口恰好提供双目头部相机和 EE 空间动作，具备把 6-DoF 抓取位姿估计显式接入闭环的条件。[S3][S4][S6][S8]
- **与现有方案的差异**：相比 MolmoAct 的图像 waypoint/深度感知 token、WALL-OSS/π0.5 的 CoT 规划、DreamZero 的视频-动作联合预测，本方案增加一个**独立可训练、可解释、带协方差**的抓取假设场，并将 LLM 限制在低频任务契约、将几何注入限制在抓取阶段；可与任一 VLA 基座组合（非替代基座）。相比 StereoVLA/ExStereo/FALCON 的“把立体/空间特征注入 VLA 主干或 action head”[S15][S16][S17]，本方案进一步输出显式 SE(3) 候选、跨视角关联、协方差与失败恢复，并直接用 `ee` 动作把抓取位姿变成可执行 waypoint。
- **技术可行性**：官方数据包含头部矫正双目与双腕相机，含 EE 位姿与夹爪动作；公开代码/模型可复用（UnifoLM-VLA、WALL-OSS-0.5、MolmoAct、立体深度模型、M2T2/抓取头思想等）[S8][S10][S11][S12][S18]；所有计算可在评测端服务器完成，不要求机器人端加传感器。
- **所需资源（数据/算力/接口）**：
  - 数据：官方 32 个任务数据集（Apache-2.0）用于挖掘 I-22；无需额外采集即可启动。
  - 算力：抓取头/融合模块单卡训练与推理；VLA 基座建议 4B 级用 LoRA/适配器微调，8×H100/A100 级训练（估算，见 §4.2）。
  - 接口：`metadata` 声明四路 RGB + 本体状态 + 语言；动作使用 `ee`；所有输出携带 `meta.token`；N 端口部署。
- **落地步骤**：
  1. 完成相机/坐标系标定与重投影验收（头部双目 ↔ `cam_left_high/right_high`，腕部 ↔ EE）；见 §2.1、§4.1。
  2. 跑通 I-22 标签挖掘与 I-23 契约编译；先选 4 个代表任务（Pick Out Batteries、Organize Pencil Case、Hang Cup、Fold Towel）做最小验证。
  3. 训练 I-24 抓取头/融合模块，离线评估抓取位姿误差与召回。
  4. 在 VLA 基座上接 geometry adapter + EE waypoint 注入；做 EE vs joint、有无几何注入消融。
  5. 加入 I-25 验证/恢复与 I-26 服务工程，本地 `example_env.py`/`run_client.py` 回归，再走官方 debug 单任务与计分多任务。[S6]
- **风险**：标定误差、透明/反光物体立体失效、未见物体上抓取头过拟合、几何注入与 VLA 冲突、在线延迟抖动。缓解：协方差门控、回退纯 VLA、主动视角、只在抓取阶段注入、延迟预算内固定计算图。

### 1.2 I-22 G1-Grasp-Bank 抓取位姿数据引擎（P0）

- **动机**：官方数据 3.3 万条 episode、169 小时，但没有现成“抓取位姿标签”；G1 的 Dex1 夹爪几何、工作空间和相机布置与公开抓取数据集不同，直接迁移外域抓取检测器会有域差。[S7][S8][S9]
- **与现有方案的差异**：不采购人工标注、不依赖外域抓取数据集；利用演示中**夹爪闭合事件**的 EE 位姿作为真实抓取位姿监督，利用多视角视频/掩码做跨视角配对，构建 G1 域内、带任务语言与接触上下文的抓取标注库。
- **技术可行性**：状态/动作里含 `left_gripper`/`right_gripper`、`left_ee_pose_gripper_base` 等；数据卡说明 Dex1 开度范围 5.5→0.0（open→close）；训练数据还包含 `state_d435`、`state_torso` 等字段可用于相机位姿恢复（需核对字段语义并与 URDF 对齐）。[S8]
- **所需资源（数据/算力/接口）**：
  - 数据：32 个 HF 仓库（约 811GB，可只抽样夹爪闭合附近关键帧与视频，不必全量落盘；[S9]）；开放词表分割模型（GroundingDINO/SAM2 类）用于目标掩码。
  - 算力：CPU 多核做 parquet/视频解码与事件抽取；GPU 做掩码与质检；预计 1–2 天预处理（估算，视 I/O 而定）。
  - 接口：训练期使用；不增加评测期接口要求。数据许可证 Apache-2.0，注意保留归属。[S7][S9]
- **落地步骤**：
  1. 写 LeRobot v3 读取器，按任务/arm 统计夹爪开度与命令分布，确定闭合阈值和事件窗口。
  2. 检测每次闭合事件，记录 `t_c` 前 0.5s 的 EE 轨迹、闭合瞬间 EE pose、双臂关节、头部双目与双腕帧。
  3. 用开放词表检测/分割与语言指令关联目标物体；用抓取点投影/腕部近景/物体随夹爪运动三路证据过滤。
  4. 标定相机：恢复头部相机到 base、腕部相机到 EE 的外参；重投影误差验收；无法恢复的字段做自监督/尺度归一化后备。
  5. 自动 QC + 每任务人工抽查约 100 条；输出统一 schema 与 train/val/OOD split；同时挖掘“夹爪中途重开/重闭”作为负例/恢复样本。
- **风险**：闭合事件并不等于成功抓取（可能空夹或多物体接触）；任务中存在双手协作/多次抓取；掩码/位姿关联噪声。对策：以物体随夹爪位移筛选正例；保留置信度分层与噪声标签训练；人工抽检校准；负例挖掘。

### 1.3 I-23 LLM Task Contract Compiler（P0）

- **动机**：官方语言指令在 episode 内固定，且只有 32 个任务；LLM 的强项是把指令转为目标、功能抓取部位、阶段、约束、成功谓词与恢复策略（尤其是未见物品的常识推理）；但每步调用 LLM 会引入延迟、抖动和不可控动作，且 API 的交互可信度要求延迟平滑。[S4][S6]
- **与现有方案的差异**：不是 WALL-OSS/π0.5 式的模型内 CoT 逐步输出，也不是把语言当普通 token 拼进 VLA；而是**episode 起点离线结构化编译 + 缓存/蒸馏**，运行时只消费轻量契约向量与规则，不调用 LLM。LLM 还负责生成抓取约束与成功谓词，使几何抓取头与阶段机有语义锚点。
- **技术可行性**：32 条任务指令可人工核验；开放权重 LLM/VLM 可离线生成 JSON；输出 schema 严格可解析；对未见指代可由 VLM 开放词表检测 + LLM 常识约束；解析失败回退到默认任务模板。
- **所需资源（数据/算力/接口）**：
  - 数据：32 条语言指令（来自数据集/HF 仓库任务卡），可补充同义改写用于鲁棒性测试；无需额外真机数据。
  - 算力：离线生成/人工核对几乎零负担；若在线首次遇到新指令，单次调用大模型（<数秒）并缓存；最好在提交前预生成全部模板。
  - 接口：读取 `observation.language`；在首个 `get_action` 懒编译并缓存；`reset()` 清 episode 状态但保留按语言 keyed 的只读契约缓存（跨 episode 可复用）。
- **落地步骤**：
  1. 定义 JSON schema：目标/指代、affordance、avoid 列表、子阶段、抓取约束、放置约束、成功谓词、恢复策略、置信度。
  2. 收集 32 任务指令与 HF 任务名；用 LLM 生成初版契约 + VLM 核对；人工审核冻结 `contract_bank_v1`。
  3. 对典型任务写细粒度示例：Pick Out Battery（夹扁平侧、避开相邻电池、间距/宽度约束）、Hang Cup（夹杯沿/把手、避开杯壁）、Organize Pencil Case/Stationery（细长物、防碰倒邻物）、Fold Towel（双手抓两角、分阶段折叠）、Syringe Water Transfer/Pour Out Medicine（保持竖直、透明瓶体需高不确定度处理）、Plug/Disconnect Ethernet（抓插头本体而非线缆）。
  4. 训练/蒸馏一个轻量任务/阶段分类器或契约向量编码器；在线只前向轻量模型；契约解析失败用默认模板 + VLA。
  5. 评估：32 指令解析成功率、人工约束正确率；同义改写鲁棒性；离线阶段识别 AUC。
- **风险**：LLM 产生错误的 affordance/约束（比如对透明杯、软毛巾给出不适合的抓取）；schema 漂移；新指令覆盖不足。对策：人工抽检 + 约束与几何可行性交叉验证（抓取头不满足契约则拒绝）；默认回退；保留语言 embedding 供 VLA 使用。

### 1.4 I-24 SE(3) 抓取假设场与多视角/时序融合（P0）

- **动机**：单视角遮挡、透明/反光材质、桌面杂乱会破坏抓取估计；官方没有深度图/力觉/IMU，但头部立体双目可恢复度量几何，腕部提供近景，EE/关节/夹爪与时序历史提供运动锚点与接触代理。需要显式融合，而不是把所有相机简单拼成一排 token。[S6][S8]
- **与现有方案的差异**：输出的是带 SE(3) 协方差的抓取混合分布与跨视角关联结果，而不是隐式特征；对立体深度误差、材质（透明/反光）和视角一致性显式建模；当不确定度高时主动触发回退/主动视角；可与 VLA 的空间适配器正交结合（参考 StereoVLA/ExStereo/FALCON 的空间注入思想，但用显式抓取假设与门控）[S15][S16][S17]。
- **技术可行性**：头戴双目已矫正（数据卡标注 rectified stereo）[S8]，可用预训练立体深度模型（如 TiPToP 使用的 FoundationStereo）[S18]；双目外参/内参需恢复；抓取候选可用 M2T2 类场景抓取预测器或自研点云抓取头；SE(3) 高斯融合与协方差传播是标准轻量计算。
- **所需资源（数据/算力/接口）**：
  - 数据：双目图对 + 标定；I-22 抓取标签用于训练/评估；双腕图与 EE pose 用于跨视角关联。
  - 算力：立体深度 GPU 约 15–35ms、抓取候选+融合约 10–30ms（估算，需实测）；训练抓取头单卡数小时至一天。
  - 接口：读取四路 RGB 与本体状态；不新增评测输入；动作侧提供 base 下的 6D 抓取位姿给 I-21 注入。
- **落地步骤**：
  1. 标定验收：重投影误差、双目极线/视差尺度、腕部-EE 手眼变换；若官方与数据集字段对应需验证。
  2. 立体深度 + 点云生成；在典型物体（电池、铅笔盒、杯子、注射器、毛巾）上测深度 RMSE 与失败模式（透明/反光/细长）。
  3. 点云抓取候选（M2T2 风格或自定义头）+ 宽度/力闭合代理/碰撞/可达性评分；对每候选传播立体深度协方差与旋转协方差。
  4. 跨视角关联：把腕部候选变换到 base，与头部候选做 SE(3) 距离匹配、高斯乘积/EM 融合；时序上用卡尔曼式预测/更新与最近邻关联。
  5. 语义/契约评分：过滤不符合 LLM 契约的候选（错误的物体/部位/方向）。
  6. 不确定度门控：高置信才注入；否则回退 VLA；高不确定且可安全移动时触发腕部主动视角（计步成本，需权衡）。
- **风险**：透明/反光（试管、玻璃杯、注射器）深度失效；标定/同步误差导致融合错位；遮挡/相似干扰物导致候选误关联；增加延迟。对策：材质/边缘置信度降权，腕部视觉验证，跨视角一致性门控，最坏情况回退纯 VLA。

### 1.5 I-25 失败检测、阶段验证与闭环重抓（P1）

- **动机**：公开运行记录的步骤分普遍高于成功率约 8–11 点（成功 20–33% 时步骤分 26–44），说明部分进展可得分，而失败后的无效动作会浪费步骤；官方无触觉/力传感器，必须用可用信号做接触与恢复。[S4][S6]
- **与现有方案的差异**：在 VLA 之上增加显式阶段机与验证器：抓取后检查夹爪开度、腕部物体位移、EE 跟踪误差，失败时打开-退避-更新抓取假设并换候选/视角；契约给出成功谓词，任务达成后及时停止以保护步骤分。不是简单的“重新跑一遍 VLA policy”。
- **技术可行性**：可用 `left/right_gripper` 开度、EE 实际 vs 命令跟踪误差、腕部图像变化、时序历史；轻量视觉/目标检测即可；无需额外传感器。
- **所需资源（数据/算力/接口）**：
  - 数据：I-22 的抓取事件与重开/重闭事件；需要收集失败 rollout 日志（可用官方 debug 单任务与本地回放/仿真）；人工标注少量阶段/失败样本用于校准阈值。
  - 算力：轻量分类器/规则，推理 < 5–10ms；训练成本小。
  - 接口：读取夹爪/EE/图像；输出仍然是合法动作 chunk；注意恢复动作不能破坏安全性或超时。
- **落地步骤**：
  1. 定义阶段与成功/失败谓词（来自 I-23 契约）；先用规则阈值做基线（夹爪开度是否接近闭合、EE 跟踪误差、腕部目标区域是否随夹爪移动）。
  2. 在离线视频上训练/校准轻量失败检测器，报告召回/误报；用失败重试样本做验证。
  3. 集成状态机：抓取→抬升验证→失败回退/换候选→再抓；最多 2 次（可调）；成功后及时进入下一阶段或终止。
  4. 线上消融：验证是否提升成功率和步骤分，且不增加超时/不规则动作。
- **风险**：开度/视觉代理误判（如透明物、软物变形），重试浪费步骤，反复失败导致抖动。对策：保守阈值 + 失败后先回退再重估；重试次数硬上限；把不确定性高的情况交给 VLA/安全结束。

### 1.6 I-26 接口工程：EE 控制、动作块时序集成、N 端口（P1）

- **动机**：官方评测在真机集群上通过网络逐步调用 `get_action`，记录延迟与波动、动作统计规律；需要暴露与 N 台机器人严格对应的连续端口并保持会话隔离；`ee` 动作空间与 6D 抓取位姿天然匹配。[S6]
- **与现有方案的差异**：把“几何抓取位姿→EE 动作”的接口对齐作为一等设计；采用固定计算图、离线契约缓存、跨 chunk 时序集成、多端口会话隔离与动作平滑，而不是只关注模型离线精度。
- **技术可行性**：官方 README 已给出接口、端口、token、本地验证工具；纯工程可控。[S6]
- **所需资源（数据/算力/接口）**：
  - 数据：无需新数据；需本地录制延迟日志与回放轨迹。
  - 算力：1 张足够显存的 GPU 可跑 4B 级 VLA + 小几何模块（需实测；若 N 端口并发，评估共享后端/批处理或每端口独立进程）。
  - 接口：`metadata`、`reset()`、`get_action()`、token、端口 8765..8765+N-1。
- **落地步骤**：
  1. 先确定 metadata：`control_space="ee"`（与 `joint` 做 A/B）；只声明所需 obs；`obs_delta_indices` 图像/状态时序；`image_resize` 仅缩放声明过的 key；`action_chunk_size` 初值 8 并扫描 1/4/8/16。
  2. 服务端实现：独立进程每端口（最稳）或共享模型后端（省显存）+ 每端口独立会话对象；`reset()` 清历史/契约外状态；禁止跨端口共享历史缓冲。
  3. 稳定性：模型启动预热、固定输入形状、禁用运行时 LLM、缓存契约/标定/模板、限制图像传输带宽、监测 p50/p95/p99 与波动；动作输出做角度解缠、限幅、时序集成、NaN 检查。
  4. 本地回归：`example/run_server.py` + `example/run_client.py`，再自模拟 N 端口并发、交替 episode 的 reset 隔离测试；最后才申请官方 debug/计分评测。[S6]
- **风险**：图像传输/推理延迟尖峰、端口数不匹配、共享后端状态串扰、`ee` 控制在接触时抖动或 IK 跟踪误差、flow matching 动作噪声。对策：独立端口进程优先；固定 chunk/缓存/硬件加速；动作平滑与分布检查；必要时切 `joint` 或增大 chunk。

### 1.7 I-27 轻量世界模型验证器（P1，条件推进）

- **动机**：DreamZero 证明视频世界模型对未见任务/环境有泛化价值（[S13]），但其 14B 视频扩散成本高、接触几何不精确；可把世界模型缩小为“抓取候选结果验证器/辅助训练目标”，而不是在线主控。
- **与现有方案的差异**：不复制 DreamZero 的 14B 闭环，而是用轻量潜在预测/短视界视频预测对候选抓取（top-k）做结果重排，或作为 VLA/抓取头的辅助动力学损失；仅在离线证明增益且延迟预算允许时上真机。
- **技术可行性**：公开 32k 多视角视频可训练短视界预测；可用冻结视频特征/小 DiT/时序卷积；但接触/透明物预测仍难，收益不确定。
- **所需资源（数据/算力/接口）**：
  - 数据：官方多视角视频（关键帧/短片段）；I-22 抓取候选与结果标签。
  - 算力：明显高于其他模块；若用 14B 级模型不适合 N 端口并发与低延迟；建议仅用轻量模型或离线蒸馏。
  - 接口：读取四路 RGB；输出候选分数；不得进入热路径除非满足 p95。
- **落地步骤**：
  1. 离线构建 top-k 候选重排基准：评价世界模型特征能否预测抓取成功/物体位移。
  2. 若离线增益显著，训练轻量预测器（latent/短视界）并蒸馏进 I-24 评分器。
  3. 仅在延迟预算允许时做在线条件触发（如高不确定/恢复阶段）；否则作为辅助损失保留。
- **风险**：视频预测视觉合理但物理/接触错误；显存与延迟不达标；收益不足以抵消工程复杂度。对策：设置 kill criterion；优先蒸馏到轻量评分器。

### 1.8 I-28 泛化增广与未见物品课程（P1）

- **动机**：官方五类泛化（位置、干扰物、背景、未见物品、人为干扰）正是评测核心；32 个任务背景/物体分布有限，模型易学到背景/位置捷径。[S1][S2]
- **与现有方案的差异**：针对几何抓取与任务契约做定向增广（背景替换、干扰物插入、物体几何/尺度扰动、任务改写），并做“留出物体/任务”的课程，而不是普通图像增强；契约使用开放词表而不是封闭任务 ID 分类。
- **技术可行性**：多任务数据集本身含不同桌面/背景；可从其他任务背景/干扰物做合成替换；分割模型生成掩码；训练时使用，评测时保持真实观测。
- **所需资源（数据/算力/接口）**：
  - 数据：32 任务数据 + 掩码/分割；可选的仿真数据（谨慎 sim-to-real）。
  - 算力：离线增广 CPU/GPU；训练成本与主训练同量级。
  - 接口：仅训练期；不改变评测输入。
- **落地步骤**：
  1. 建立五类泛化对应的离线验证 split；确保不泄漏测试分布。
  2. 实现背景替换/干扰物注入/位置与姿态扰动；验证动作/EE 标签随物体变换正确。
  3. 设计留出物体/任务课程与开放词表契约测试；监控 ID 与 OOD 差距。
  4. 在线只对确有增益的增广保留，做消融与失败案例复盘。
- **风险**：合成伪影导致分布偏移；物体/动作标签错位；干扰物增广使任务不可解；过拟合评测集。对策：小规模验证、保留真实数据权重、人工抽检、按官方五类场景逐项评估。

### 1.9 已修剪清单（来自上一循环 I-20）

| 旧编号/组件 | 修剪原因 | 处置 |
|---|---|---|
| I-20a 深度相机语义几何基元 | 官方观测清单无深度图；训练数据也无直接深度流（需从双目估计）[S6][S8] | 改为 I-24 的立体深度 + SE(3) 高斯；保留“协方差传播” |
| I-20b 可重构机构/形态感知 MPC | 官方动作只有 ee/joint、双夹爪与 pivot，无夹爪指尖/腕部伸缩/轮距执行接口 [S6] | 整项移除；不做形态枚举 |
| I-20c 情感语音韵律意图先验 | 官方观测无音频，语言是固定文本字符串 [S6] | 整项移除；语言理解由 I-23 文本契约承担 |

## 2. 形式化定义与算法

### 2.1 观测、动作与坐标系

官方观测（记 \(O_t\)）：

\[
O_t = \big(I_t^{HL}, I_t^{HR}, I_t^{WL}, I_t^{WR}, q_t^{L}, q_t^{R}, p_t^{L}, p_t^{R}, g_t^{L}, g_t^{R}, b_t, \ell\big)
\]

- \(I_t^{HL}, I_t^{HR}\)：`cam_left_high`、`cam_right_high`（头部双目，数据中为已矫正的 `head_stereo_left/right`；对应关系需在本地用官方 `example_env` 与数据可视化核验）[S6][S8]；
- \(I_t^{WL}, I_t^{WR}\)：`cam_left_wrist`、`cam_right_wrist`；
- \(q_t^{L/R}\in\mathbb R^7\)：双臂关节；\(p_t^{L/R}\in SE(3)\)：`left/right_ee_pose_gripper_base`，观测为 base 下 `xyz + rpy`；
- \(g_t^{L/R}\in\mathbb R\)：夹爪开度（数据卡：Dex1 范围 5.5→0.0，open→close；落盘前需核验符号/范围）[S8]；
- \(b_t\in\mathbb R^{15}\)：`lower_body`；\(\ell\)：episode 固定的自然语言指令。

动作（EE 空间）：对 chunk 长度 \(H\)，每个动作数组形状 \((H,\cdot)\)：

\[
A_{t:t+H-1} = \big(p^{target,L}_{t:t+H-1}, p^{target,R}_{t:t+H-1}, g^{target,L}_{t:t+H-1}, g^{target,R}_{t:t+H-1}, u^{pivot}_{t:t+H-1}\big)
\]

外加保留键 `meta.token`（标量，不含时间轴）。若选 `joint`，双臂动作换成 7 维关节目标；两种模式互斥。[S6]

**坐标系**：
- `p_t^{L/R}` 已在 base 系；抓取位姿 \(g\in SE(3)\) 也统一存为 base 系下“夹爪闭合瞬间的 EE pose”；
- 粗略用 \(T_{base\leftarrow head}\)（头部相机到 base）与 \(T_{ee\leftarrow wrist}\)（腕部相机到手爪）把点云/候选变换到 base；
- 训练数据含 `state_d435`、`state_torso`、`state.left_ee_pose_gripper_torso` 等字段可用于离线标定/一致性检查；官方评测只下发 §2.1 列出的最小观测，因此评测端的标定常数必须离线预先求得或从 URDF/标定文件加载。[S8]

### 2.2 Task Contract \(\mathcal C\)

在首个 `get_action`（或 `reset` 后首次看到语言）时按语言字符串 lazy 编译并缓存：

```json
{
  "task": "Pick Out Battery",
  "target": {"ref": "the battery on the tray", "affordance": "flat side", "avoid": ["neighboring batteries"]},
  "stages": ["approach", "grasp", "lift_verify", "place", "release"],
  "grasp_constraints": {
    "max_width_cm": 4.5, "approach_preference": "top_down",
    "collision_margin_cm": 0.8, "table_clearance_cm": 1.0
  },
  "placement_constraints": {"target_region": "target tray", "upright": false},
  "success_predicates": [
    "target battery removed from source tray",
    "target battery placed in target region",
    "no neighboring battery displaced"
  ],
  "recovery": {"max_grasp_retries": 2, "prefer": "reobserve_wrist", "fallback": "vla_default"}
}
```

**任务到契约的映射示例**（由 LLM 生成 + 人工核对）：

| 任务 | LLM 契约要点 | 几何/控制后果 |
|---|---|---|
| Pick Out Batteries | 夹电池扁平侧、避开相邻电池、取出指定数目/目标区域 | 夹持宽度/碰撞裕度约束；top-down 或侧向候选；抓取失败检测严格 |
| Hang Cup | 夹杯沿或把手、避开杯壁、挂到指定位置 | 接近方向/腕部朝向约束；透明杯提高立体不确定度，优先腕部与视觉验证 |
| Organize Pencil Case / Stationery / Tools | 细长物、密集邻物、指定格子/顺序 | 小宽度抓取、top-down/斜向；干扰物避碰；分阶段放置 |
| Fold Towel | 双手抓两角/两边、按顺序折叠 | 双臂阶段协调；夹爪开度/EE 跟踪误差做接触代理；成功谓词分阶段 |
| Syringe Water Transfer / Pour Out Medicine | 抓针筒/瓶身、保持竖直、对准容器、防洒 | 6D 姿态/朝向约束、慢速段；透明材质高不确定度门控 |
| Plug / Disconnect Ethernet | 抓插头本体而非线缆、沿插拔轴施力 | 抓取候选过滤（排除线缆）；轴向对齐；接触后线性移动 |

### 2.3 Grounded Grasp Field（SE(3) 抓取假设场）

对每个候选物体/区域 \(i\)，维护混合分布：

\[
\mathcal B_{i,t} = \{(g_{ij}, \Sigma_{ij}, w_{ij})\}_{j=1}^{K_i},\quad
g_{ij}\in SE(3),\ \Sigma_{ij}\in\mathbb R^{6\times 6},\ \sum_j w_{ij}=1
\]

**（1）立体深度与协方差传播**：头部双目视差 \(\to\) 深度 \(z\)；深度噪声近似

\[
\sigma_z(z) = \frac{z^2}{f\,b}\sigma_d + \sigma_{mat}(z) + \sigma_{calib}(z)
\]

其中 \(f\) 为焦距（像素）、\(b\) 为基线、\(\sigma_d\) 为视差噪声、\(\sigma_{mat}\) 对透明/反光/暗表面加大、\(\sigma_{calib}\) 为标定残差。反投影点的平移协方差：

\[
\Sigma_{xyz} = J_\pi\,\mathrm{diag}(\sigma_u^2,\sigma_v^2,\sigma_z^2)\,J_\pi^\top,\quad
\Sigma_g \approx \mathrm{blkdiag}(\Sigma_{xyz},\Sigma_{rot})
\]

\(\Sigma_{rot}\) 可由局部表面法向/主成分不确定性或抓取头异方差输出得到；需做 NLL 校准以让不确定度可解释。

**（2）候选生成与语义/几何评分**：点云抓取头（M2T2 风格或自研）输出候选 \(g_{ij}\)、夹爪宽度、碰撞/可达性；用 I-23 契约过滤/加权：

\[
U(g\mid O_t,\mathcal C) =
s_{geo}(g, P_t, \text{gripper}) +
\lambda_c s_{contract}(g,\mathcal C) -
\lambda_\Sigma\,\mathrm{tr}(W\Sigma_g)
\]

- \(s_{geo}\)：力闭合代理、夹持宽度与物体宽度匹配、碰撞距离、IK/可达性、接近方向；
- \(s_{contract}\)：目标指代匹配（掩码/检测）、affordance 约束（如“夹杯沿/把手”“夹插头本体”）、avoid/placement 约束；
- \(\mathrm{tr}(W\Sigma_g)\)：惩罚高不确定候选。

**（3）跨视角与跨时间融合**：把腕部候选变换到 base：

\[
g^{base} = T_{base\leftarrow ee}(p_t)\,T_{ee\leftarrow wrist}\,g^{wrist}
\]

对齐使用平移马氏距离 + 旋转测地距离：

\[
d^2(g_a,g_b) =
(\hat g_a-\hat g_b)^\top(\Sigma_a+\Sigma_b)^{-1}(\hat g_a-\hat g_b)
+ \|\log(R_a^\top R_b)\|^2_{\Sigma_R}
\]

在 \(se(3)\) 切空间做高斯乘积/EM 更新：

\[
\Sigma_{fused}^{-1}=\Sigma_a^{-1}+\Sigma_b^{-1},\quad
\mu_{fused}=\Sigma_{fused}(\Sigma_a^{-1}\mu_a+\Sigma_b^{-1}\mu_b)
\]

权重按多视角似然、几何评分、契约评分更新；时序上用上一帧信念作先验，按 EE 运动/物体跟踪做预测，对离群候选做马氏门控剔除；物体短暂被遮挡时保留衰减记忆。

**（4）注入门控**：

\[
\beta_t = \mathbb 1[\text{stage}=\text{grasp}]\cdot
\sigma\!\left(\gamma_0+\gamma_1 \bar a_t-\gamma_2 \mathrm{tr}(\Sigma^*_{arm})-\gamma_3 u_{vis}\right)
\]

其中 \(\bar a_t\) 为头部/腕部候选一致性，\(u_{vis}\) 为立体/视觉置信惩罚（透明物、遮挡、运动模糊），\(\sigma\) 为 sigmoid。若 \(\beta_t<\beta_{\min}\) 或契约/阶段不确定，则不注入，走 VLA 原动作。

**（5）大语言模型在运行时的位置**：只使用 I-23 的缓存契约与轻量编码器；**不在 `get_action` 热路径调用 LLM**。若遇到未知语言且预编译缓存未命中，则首次走异步/一次性 LLM 调用并缓存（需在服务启动时预留超时与回退）。

### 2.4 VLA 基座与几何 waypoint 注入

- **基座**：可选 WALL-OSS-0.5（4B，Apache-2.0，[S12]）、UnifoLM-VLA（Unitree 官方 G1 基座，[S10]）、MolmoAct 系列（[S11]）；先做三者的离线/小规模对照，综合成功率、延迟、许可证与微调成本选定主基座。DreamZero 可作对照/教师信号，但其 14B 视频模型与 CC BY-NC-4.0 权重不适合直接作为部署首选（[S13]）。
- **Geometry adapter**：把抓取假设场的 top-k 候选（位姿编码、协方差对角/迹、跨视角一致性、契约分数）经小 MLP 投成几何 token，注入 VLA 的 action head 侧（不覆盖 VLM 语言 token），参考 FALCON/ExStereo 的“空间/立体 token 注入 action head 以保留语言对齐”思路 [S16][S17]；训练时加辅助抓取位姿/深度/不确定度/阶段损失。
- **EE waypoint 生成**：当 \(\beta_t>0\) 且阶段为 grasp：
  1. 取当前选中臂的 EE 位姿 \(p_t\) 与最优抓取位姿 \(g^*\)；生成预抓取位姿 \(g^{pre}=g^*\cdot \mathrm{offset}\)（沿接近轴后退几厘米）与抓取位姿 \(g^*\)；
  2. 用最小加加速度/笛卡尔插值生成 \(H\) 步 EE 轨迹 \(a^{geo}_{t:t+H}\)，先开夹爪接近、到达后闭合；
  3. 与 VLA 输出按 \(\beta_t\) 融合：
     \[
     a_{t+k}=(1-\beta_t)a^{VLA}_{t+k}+\beta_t a^{geo}_{t+k}
     \]
     仅融合选中臂的 EE 位姿；另一臂、夹爪时序（除几何触发闭合外）、`pivot` 仍取 VLA；极限情况下 \(\beta_t=1\) 只做几何 waypoint，\(\beta_t=0\) 完全回退 VLA。
- **夹爪闭合时序**：优先由几何触发：位置误差 < 1–1.5 cm、姿态误差 < 10–15°、稳定 2 帧时闭合；否则沿用 VLA 夹爪通道。闭合后立即进入 I-25 验证。
- **动作平滑与时序集成**：对重叠 chunk 做指数加权平均；欧拉角先解缠再平均；对 EE 增量做速度/加速度限幅；检查 NaN/Inf/离群值，保证返回形状与 dtype 严格符合接口。[S6]

### 2.5 失败检测与恢复

夹爪闭合并尝试小幅抬升后，计算：

1. **开度代理**：闭合后 `gripper_opening` 与目标物体预期宽度/空夹闭程度的比较；异常小（空夹）或异常大（未夹住/被撑开）均视为可疑。
2. **腕部视觉位移**：检测/跟踪抓取点附近物体掩码，比较抬升前后相对夹爪的位置；若物体留在桌面或滑出夹爪，判失败。
3. **EE 跟踪误差**：实际 EE 与下发目标的位置/姿态误差；突增可能表示碰撞/受阻。
4. **阶段/成功谓词**：由契约谓词与轻量 VLM/检测器在低频检查（如物体是否进入目标区域）；完成后提前终止，避免多余步骤影响步骤分。

若失败分数超过阈值：停止当前动作 → 打开夹爪并小幅退避 → 对失败候选及其邻域降权、增大其协方差 → 选择下一候选或触发腕部主动视角 → 重试；最多 2 次（可调）；仍失败则回退到 VLA 默认策略或安全结束，避免动作抖动。

## 3. 控制器伪代码（贴合官方接口）

```python
import os
import numpy as np

class LAGFPolicy:
    """
    说明：PolicyService 按端口/会话调用；生产部署推荐每端口独立进程，
    或共享模型后端 + 每端口独立 session 对象。
    """
    def __init__(self, vla, grasp_field, contract_bank):
        self.vla = vla                 # WALL-OSS-0.5 / UnifoLM-VLA-0 / MolmoAct 适配器
        self.gf = grasp_field          # GroundedGraspField（含 I-24 融合）
        self.contracts = contract_bank # 32 任务预编译契约 + 默认回退
        self.token = os.environ["UNIBOT_SUBMISSION_TOKEN"]
        self.sessions = {}             # port/session_id -> per-episode state

    @property
    def metadata(self):
        return {
            "control_space": "ee",     # 主方案；与 "joint" 做 A/B
            "obs_delta_indices": {
                "observation.language": [0],
                "observation.images.cam_left_high": [0],
                "observation.images.cam_right_high": [0],
                "observation.images.cam_left_wrist": [-2, 0],
                "observation.images.cam_right_wrist": [-2, 0],
                "observation.state.left_arm": [-4, -2, 0],
                "observation.state.right_arm": [-4, -2, 0],
                "observation.state.left_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
                "observation.state.left_gripper": [-4, -2, 0],
                "observation.state.right_gripper": [-4, -2, 0],
                "observation.state.lower_body": [-2, 0],
            },
            "image_resize": {
                # 初始控制带宽；若立体深度误差超标可改回 [480, 640]
                "observation.images.cam_left_high": [240, 320],
                "observation.images.cam_right_high": [240, 320],
            },
            "action_chunk_size": 8,    # 扫描 1/4/8/16，兼顾延迟与成功率
            "token": self.token,
        }

    def reset(self):
        # 每个 episode 开始时由评测端调用
        for s in self.sessions.values():
            s.clear_history()

    def get_action(self, obs):
        sess = self._session(obs)  # 独立进程时只有一个 session；共享后端由 port 映射
        lang = str(obs["observation.language"])

        # 1) 任务契约：缓存命中则零 LLM 开销；未命中走离线/一次性回退
        contract = self.contracts.get(lang) or self.contracts.default(lang)

        # 2) 多视角 6-DoF 抓取假设场（I-24）
        belief = self.gf.update(obs, contract, sess)

        # 3) VLA 动作 chunk（含几何 token adapter）
        vla_chunk = self.vla.predict_chunk(obs, contract, belief, sess)

        # 4) 几何 waypoint 与置信门控（仅在抓取阶段注入 EE 目标）
        geo_chunk, beta = self.gf.grasp_waypoint(obs, contract, belief, sess)

        # 5) 融合、时序集成、平滑与限幅
        chunk = self.blend_and_ensemble(vla_chunk, geo_chunk, beta, sess)

        # 6) 抓取后验证与恢复状态机（I-25）
        chunk = self.verify_and_recover(chunk, obs, contract, belief, sess)
        sess.push_history(obs, chunk)

        # 7) 返回官方要求的所有键；数组形状 (H, dim)，dtype float32
        return {
            "meta.token": self.token,
            "action.left_ee_pose_gripper_base": chunk["left_ee"].astype(np.float32),
            "action.right_ee_pose_gripper_base": chunk["right_ee"].astype(np.float32),
            "action.left_gripper": chunk["left_grip"].astype(np.float32),
            "action.right_gripper": chunk["right_grip"].astype(np.float32),
            "action.pivot": chunk["pivot"].astype(np.float32),
        }
```

**服务端部署要点**（官方 README）：[S6]
- 暴露恰好 N 个连续端口，从 `8765` 到 `8765+N-1`，N 与测试机器人数严格一致；每个端口独立完成握手/交互；
- token 同时写入 `metadata["token"]` 与每次返回的 `meta.token`；
- 共享模型后端时必须实现并发调度与严格会话隔离（`reset()` 只清当前 episode，不污染其他端口）；
- 启动预热并固定输入形状，避免首步延迟尖峰；全程监控 p50/p95/p99 与动作合法性；用 `example/run_server.py`、`example/run_client.py` 做本地回归。

## 4. 数据引擎与训练方案

### 4.1 I-22：G1-Grasp-Bank 自动标注流水线

**输入**：32 个任务 repos（LeRobot v3：`meta/info.json`、parquet、AV1 视频）；字段包括四路相机、`left/right_gripper`、`left/right_ee_pose_gripper_base`、`left/right_arm`、`state_d435`、`state_torso` 等。[S8]

**步骤**：
1. **解析元数据**：读取任务名、episode/frame 数、fps、特征形状；按任务建立视频/状态索引，只解码抓取事件窗口附近的帧以控制 I/O。
2. **闭合事件检测**：对每只手臂扫描夹爪命令/开度序列（先用统计直方图确认 5.5→0.0 的符号与阈值），检测“由开到闭”的转换时刻 \(t_c\)；记录闭合前后窗口 \(t_c-[0, 0.5s]\) 与 \(t_c+[0, 0.5s]\)。同时保存中途重开/重闭事件作为负例/恢复样本。
3. **抓取位姿标签**：取闭合前最后稳定帧的 `*_ee_pose_gripper_base`（以及 torso 系版本做一致性检查）为 6-DoF 抓取位姿 \(g^*\)；保存接近方向（前 10–15 帧 EE 位移）与夹爪宽度。
4. **多视角配对**：抽取时刻 \(t_c\) 的头部双目帧与双腕帧；利用相机标定把 EE 位姿投影到图像，结合腕部近景锁定接触区域；用 GroundingDINO/SAM2 类开放词表分割得到目标掩码；若投影不可靠，用“物体随夹爪移动/闭合前后变化”自监督筛选目标。
5. **相机标定恢复**：用 `state_d435`/`state_torso`、URDF、腕部-EE 固定变换恢复 \(K\) 与外参；在留出帧上测重投影误差与立体视差尺度；若某字段语义不确定，采用自监督尺度/归一化，不把错误标定引入训练。
6. **质量检查与导出**：自动过滤（EE 不在工作空间、目标不在腕部视野、宽度不符、闭合后物体无位移）；每任务人工抽检约 100 条；输出 `episode_id/task/arm/t_c/ee_pose_base/grasp_width/approach_dir/object_label/mask_refs/frames/contract/quality_flag` 及数据 split（训练/同分布验证/留出物体 OOD）。

**规模估算**：32 任务、约 33,276 episodes（[S7][S9]），每 episode 1–3 次抓取，预计可得到数万级事件；准确数量以统计脚本为准。建议先对 4 个代表任务（Pick Out Batteries、Organize Pencil Case、Hang Cup、Fold Towel）跑通，再全量。

### 4.2 训练阶段与损失

| 阶段 | 训练对象 | 目标/损失 | 估算资源 |
|---|---|---|---|
| S0 基座复现 | VLA 基座（WALL-OSS-0.5 / UnifoLM-VLA / MolmoAct） | 官方动作 chunk 监督（flow matching / 交叉熵，取决于基座）；LoRA/适配器微调 | 8×H100/A100 级，数天（估算；需按基座实测） |
| S1 抓取头 | 点云抓取头（M2T2 风格/自研） | \(\mathcal L_{grasp}=\lambda_t\|t-\hat t\|_1+\lambda_R\|\log(\hat R^\top R)\|_2+\lambda_w|w-\hat w|+\lambda_{NLL}\mathcal L_{NLL}\) | 单卡 A100/L40S，数小时–1 天 |
| S2 融合与适配 | 立体深度/多视角融合/geometry adapter | \(\mathcal L=\mathcal L_{act}+\alpha_g\mathcal L_{grasp\text{-}aux}+\alpha_d\mathcal L_{depth}+\alpha_u\mathcal L_{NLL}+\alpha_s\mathcal L_{stage}\) | 与 S0 同量级或更小（适配器） |
| S3 验证/恢复 | 阶段/失败检测器与门控参数 | 失败/成功/阶段标签二分类/回归；门控阈值网格搜索 | 轻量，小时级 |
| S4 部署优化 | 量化/蒸馏/CUDA Graph/缓存 | 保持成功率前提下最小化 p95 与波动；离线契约缓存 | 单卡推理调优 |

**损失说明**：
- \(L_{act}\)：基座原生动作损失；
- \(L_{grasp\text{-}aux}\)：让几何 token 能解码出演示抓取位姿；
- \(L_{depth}\)：若采用自研深度分支，用立体自监督/光度一致性；可直接用预训练立体模型避免重新训练；
- \(L_{NLL}\)：对抓取头的平移/旋转协方差做异方差 NLL 或分位数校准，避免“过度自信”；
- \(L_{stage}\)：用契约阶段标签（由闭合事件/任务规则自动生成）训练轻量阶段分类器。

**数据与许可证注意**：官方数据 Apache-2.0 [S7][S9]；WALL-OSS-0.5 Apache-2.0 [S12]；DreamZero-DROID 权重为 CC BY-NC-4.0 [S13]，若走商业用途需避免直接部署，仅作研究对照。其余模型/组件在引入前逐项核对许可证。

### 4.3 五类泛化对应的数据/训练策略

| 泛化场景 | 训练/推理对策 | 验证 split |
|---|---|---|
| 位置变化 | base 系几何 + 每 episode 重新检测；位置/尺度扰动增广 | 留出位置/姿态组合 |
| 干扰物 | 目标掩码 + 契约指代 + 碰撞检查；跨任务干扰物合成 | 增加干扰物/相似物场景 |
| 背景差异 | 背景替换增广、颜色/光照扰动；不依赖固定背景特征 | 跨任务背景混合 |
| 未见物品 | 开放词表检测/契约常识 + 几何抓取头；不做封闭类别过拟合 | 留出物体类别/留出任务 |
| 人为干扰 | 时序信念更新、重检测、失败恢复；不盲信过期记忆 | 人为扰动/遮挡回放 |

## 5. 接口工程与评测可信度

### 5.1 metadata 建议

| 字段 | 初始建议 | 说明 |
|---|---|---|
| `control_space` | `"ee"`（A/B `"joint"`） | EE 目标直接对齐 6D 抓取位姿；若 IK/接触抖动大则切 joint |
| `obs_delta_indices` | 语言 `[0]`；头部双目 `[0]`；腕部 `[-2,0]`；关节/EE/夹爪 `[-4,-2,0]`；lower_body `[-2,0]` | 只声明需要的 key；列表严格递增且 ≤0；语言只能 `[0]`；形状随叠帧变化 [S6] |
| `image_resize` | 头部 `[240,320]` 起测；腕部保持原生 `[480,640]` 以保小物体细节 | key 必须先出现在 `obs_delta_indices`；缩放后内参需同步缩放；若深度误差超标，头部回退原生分辨率 |
| `action_chunk_size` | 初值 `8`，扫描 `1/4/8/16` | 每个动作数组形状 `(T_a, …)`；越大越平滑但控制延迟/误差风险高 |
| `token` | 环境变量 `UNIBOT_SUBMISSION_TOKEN` | 同时放入 `metadata["token"]` 与每次 `meta.token` |

### 5.2 部署、并发与状态隔离

- **端口数**：必须恰好 N 个连续端口（`8765` 起）；N 由组委会另行通知，不能多也不能少。[S6]
- **最稳方案**：每端口独立进程 + 独立模型副本（若显存足够；N=3 时可三张卡/三进程）；**省显存方案**：一个共享模型后端 + N 个端口会话对象，必须保证不同端口可以并发请求且 `reset()`、历史、契约缓存以外的状态严格隔离。[S6]
- **延迟平滑**：启动时预热模型/缓存契约/标定；固定输入形状与 dtype；避免每步动态分配/首次加载；把 LLM 移出热路径；监测 p50/p95/p99 与抖动；若非必要不做在线主动视角。
- **动作可信度**：输出不得有 NaN/Inf/越界；欧拉角解缠与限幅；chunk 间时序集成；夹爪命令单调/合理；退出时携带 token。官方可能结合延迟、波动与动作统计规律评估可信度，因此固定推理图和稳定性测试是硬要求。[S6]

### 5.3 本地验证清单

1. 未改 `example_policy` 跑通 `run_server.py` + `run_client.py`，确认每步 `token verified`、无 `ACTION REJECTED`。[S6]
2. 替换为 `LAGFPolicy` 后重复；检查 metadata 表达满足 README 约束（形状、key、dtype、delta 索引、图像 resize）。
3. 模拟 N=3 端口并发与交替 `reset()`，确认 session 隔离、无跨 episode 记忆泄漏。
4. 注入网络抖动/延迟尖峰，检查回退与动作合法性；统计 p50/p95/p99 与动作分布。
5. 用官方不计分单任务调试模式做 4 个代表任务 sanity check，再预约计分多任务评测。

## 6. 实验设计与验收指标

### 6.1 离线实验

| 指标 | 目标/验收线 | 数据/方法 |
|---|---|---|
| 相机标定重投影误差 | ≤ 2 px（目标；以实际标定为准） | 头部双目/腕部-EE 标定帧 |
| 立体深度 RMSE | 桌面普通物体 ≤ 8 mm；透明/反光单列报告 | 留出帧 + 已知几何/标定 |
| 抓取位姿召回@5 | ≥ 80% | G1-Grasp-Bank 留出集；与演示闭合位姿比对 |
| 抓取位姿误差 | 平移中位 ≤ 1.5 cm，旋转中位 ≤ 10° | 同上；按任务/物体分层 |
| 契约解析/正确率 | 32 条既定指令 100% 解析；人工核对约束正确 | 32 任务契约库 |
| 阶段/失败检测 | AUC ≥ 0.80；失败召回 ≥ 85% 且误报 ≤ 10%（目标） | 留出事件/失败日志 |
| 延迟 | p95 在预算内、波动小（官方无公开数值门槛；内控目标 p95 ≤ 250–350ms，需实测） | 本地 N 端口并发压测 |

### 6.2 在线实验（官方评测）

- **先导**：选 4 个代表任务（Pick Out Batteries、Organize Pencil Case、Hang Cup、Fold Towel）走不计分单任务调试，覆盖小物体、密集干扰、薄壁/透明风险、双手/形变。
- **正式**：计分多任务 32 项 + 五类泛化；目标是**平均成功率 33–35%**（相对榜首 29.7% 提升 +3.3–5.3 pp，假设/目标）与**步骤分 42–44**（相对 39.0）；同时要求相对我们的 VLA 基线无任务灾难性回退，延迟稳定。
- **诊断**：逐任务记录成功/步骤/失败类型（抓空、夹滑、碰倒、放置错位、阶段误判、超时），每轮只针对最大失败类别做一项改动。

### 6.3 消融矩阵（预期贡献为假设，需实测）

| 配置 | 组成 | 预期作用/验收 |
|---|---|---|
| B0 | 复现/微调 VLA 基座（EE 或 joint） | 基线成功率/步骤分/延迟 |
| B1 | B0 + I-23 契约（仅语义提示/阶段） | 验证 LLM 低频契约是否提升阶段正确率与步骤分 |
| B2 | B1 + I-24 抓取假设场（立体 + 抓取头） | 验证显式 6D 几何对抓取成功率的增益 |
| B3 | B2 + 腕部/时序融合 + 不确定度门控 | 验证融合与门控增益 |
| B4 | B3 + I-25 失败恢复 | 验证恢复对成功率/步骤分增益 |
| B5 | B4 + I-26 接口优化（chunk 集成/分辨率/端口） | 验证延迟/稳定性与最终在线成绩 |
| 对照 | 无立体、无腕部、无时序、无门控、joint vs ee、有无 I-27/I-28 | 逐项归因；剔除无增益模块 |

### 6.4 风险开关（运行时保护）

| 触发条件 | 动作 |
|---|---|
| 标定验收失败 / 外参漂移 > 阈值 | 禁用几何注入，纯 VLA 基线运行 |
| 立体深度置信度低（透明/反光/遮挡） | 提高协方差、降权该视角；依赖腕部/视觉验证；必要时回退 VLA |
| 契约解析失败或低置信 | 使用默认任务模板 + VLA 语言条件；不阻塞 `get_action` |
| 抓取候选置信度低于阈值 | 不注入 waypoint；由 VLA 原生动作执行 |
| 失败检测连续触发 | 达到重试上限后安全退出/回退；禁止无限重试 |
| 延迟 p95 超预算 | 降低分辨率/跳过融合分支/减少 chunk 重新规划；保证动作合法与平滑 |
| 端口/会话异常 | 每端口独立隔离与健康检查；避免影响其他测试机器人 |

## 7. 风险矩阵与执行计划

### 7.1 主要风险

1. **标定/相机对应错误**（高影响）：官方观测命名与数据集字段的对应、腕部外参未显式给出；必须先用可视化+重投影验证，否则几何分支会系统性偏差。缓解：可验证的标定流程 + 门控回退。
2. **透明/反光/细长物体**（高影响）：试管、玻璃杯、注射器、细线缆导致立体匹配失败；缓解：透明材质不确定度模型、腕部近景、主动视角、回退 VLA。
3. **未见物体抓取头泛化**（中高）：G1-Grasp-Bank 只覆盖训练物体；缓解：开放词表分割 + 几何抓取先验 + 留出物体课程 + 不确定度门控。
4. **几何 vs VLA 冲突**（中）：注入 waypoint 可能与 VLA 平滑轨迹冲突；缓解：低增益残差注入、抓取阶段限制、时序集成、速度/加速度限幅、EE/joint 对照。
5. **延迟与多端口并发**（中高）：4 路图像 + 4B VLA + 几何管线可能造成 p95 抖动；缓解：缓存、固定图、降分辨率、共享后端批处理/独立端口、离线契约、压测。
6. **步骤分受损**（中）：过多重试或主动视角会耗步数；缓解：重试上限、只在失败概率高时触发、成功后立即终止。

### 7.2 执行计划

- **0–72 小时**：读取/解析数据；验证相机对应与标定；统计夹爪闭合事件；在 2 个任务上跑通立体深度与抓取候选；完成 `contract_bank_v1` 初版。
- **第 1 周**：完成 I-22 全量/半自动标签与 QC；训练抓取头；选 VLA 基座并复现基线；本地跑通 `LAGFPolicy` 与 metadata 校验。
- **第 2 周**：接入 geometry adapter、I-24 融合与门控；离线消融（B0–B3）；N 端口并发与延迟压测；申请 4 个代表任务 debug 测试。
- **第 3–4 周**：加入 I-25 恢复与 I-26 优化；根据 debug 失败类型迭代；正式计分评测；复盘并更新本创新点清单（保留/修剪/新增）。

## 8. 来源与检索日期

> 检索/读取日期均为 **2026-12-19**。说明：官方排行榜/运行记录为动态页面，本次通过网页检索快照与可见文本读取；官方详情页与飞书参赛手册直接抓取未返回完整内容（详情页静态为空、飞书文档重定向/JS 空页），已标注为未能独立核验的内容；头部模型架构分析为基于公开模型资料与榜单命名的推断，非官方披露。

- [S1] UniBot World Challenge 首页：https://unibot.unitree.com/
- [S2] 挑战赛任务集与规则入口：https://unibot.unitree.com/challenges.html
- [S3] 排行榜：https://unibot.unitree.com/leaderboard.html （快照：MolmoAct/DexHacker 29.7%/39.0；WALLOSS/Generalist Robotics 28.5%/38.9；DreamZero/World Model Lab 27.9%/37.9；spirit/VLAGO 25.9%/34.4；DM/Embodied AI Institute 23.5%/31.7；PI/RoboReasoner 22.8%/30.6；GigaBrain/xembody 22.6%/29.5；gr00t/Humanoid Dynamics 20.5%/28.1）
- [S4] 运行记录：https://unibot.unitree.com/runs.html （示例：DreamZero Paper Cup Stacking 25.9%/35.2，Fold Towel 23.3%/31.6；VLAGO Organize Pencil Case 21.2%/28.1，Color Arrangement 25.7%/34.2，Disconnect Ethernet 33.4%/44.4；DM Organize Tools 19.1%/25.8；PI/RoboReasoner Pick Out Battery 23.4%/31.5，Unlock 28.2%/37.8）
- [S5] 官方参赛手册（飞书链接，来自 [S2]；直接抓取未返回正文）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh 与 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- [S6] 提交模板/接口规范：https://github.com/unitreerobotics/unibot_submission （`README.md`、`README.zh.md`；观测/动作目录、token、N 端口、交互可信度条款）
- [S7] UniBot-V1 Challenge Dataset 合集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S8] 数据集卡与元数据示例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup 、https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PaperCupStacking 、https://huggingface.co/datasets/unitreerobotics/G1_Dex1_OrganizeTools （`meta/info.json`：HangCup 1,043 episodes；PaperCupStacking 969；OrganizeTools 1,032）
- [S9] Kinetic Blocks 数据集事实页：https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge （32 tasks、约 33,276 episodes、169h、约 811GB、LeRobot v3、Apache-2.0）
- [S10] UnifoLM-VLA 官方仓库：https://github.com/unitreerobotics/unifolm-vla
- [S11] MolmoAct 官方介绍：https://allenai.org/blog/molmoact
- [S12] WALL-OSS 官方仓库/模型卡：https://github.com/x-square-robot/wall-x 、https://huggingface.co/x-square-robot/wall-oss-0.5
- [S13] DreamZero 项目页/仓库/论文：https://dreamzero0.github.io/ 、https://github.com/dreamzero0/dreamzero 、https://arxiv.org/html/2602.15922v1 （14B Wan2.1-I2V backbone；约 7Hz；权重 CC BY-NC-4.0，见模型卡 https://huggingface.co/GEAR-Dreams/DreamZero-DROID）
- [S14] π0.5 官方博客：https://www.pi.website/blog/pi05
- [S15] StereoVLA：https://arxiv.org/abs/2512.21970
- [S16] ExStereo：https://arxiv.org/abs/2610.04805
- [S17] FALCON：https://proceedings.iclr.cc/paper_files/paper/2026/file/3cbe9fcdccb2399bcd6e6d01cbcae1fd-Paper-Conference.pdf
- [S18] TiPToP（使用 FoundationStereo、M2T2、cuTAMP 的模块化操作基线）：https://arxiv.org/html/2603.09971
- [S19] MLA（多感官语言-动作模型）：https://arxiv.org/abs/2509.26642
- [S20] VISO-Grasp：https://arxiv.org/pdf/2503.12609v2.pdf
- [S21] PLanAR：https://arxiv.org/html/2602.01662v4

**32 个任务仓库名（来自 HF 合集 [S7]，用于任务清单核对）**：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine。

**一句话押注**：本轮最值得押注的是 **I-21 LAGF-VLA**——用 LLM 编译低频任务契约、用头部双目+双腕+本体时序融合出不确知 SE(3) 抓取假设场，并以 EE waypoint 残差注入 VLA；它同时命中 30% 成功率背后的精确抓取瓶颈与官方接口/数据约束。
<!-- ARTIFACT:END -->