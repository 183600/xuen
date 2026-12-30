# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（UniBot-V1 参赛策略研究；灵感词：结构优化 / 预训练 / 传感器标定）

> 检索日期：2026-12-30。  
> **纠偏声明**：状态文件此前第 5–7 轮的 DIM-MW、Geo-Flex-GNN 等讨论的是多机器人意图协同、软组织/几何 GNN，与 Unitree UniBot 世界挑战赛（G1 桌面操作、单模型 32 任务、远程 API）没有对应关系，也找不到赛事依据。本轮将这部分整体修剪，只保留“证据 → 假设 → 创新清单 → 押注”的研究格式；以下内容以 2026-12-30 可检索到的公开信息为准。

## 1. 赛事情报核实（截至 2026-12-30）

### 1.1 官方设定

- **平台与任务**：Unitree G1 人形机器人；32 项真实桌面操作任务，覆盖抓取、放置、双手协调；官方统计 32,000 个演示样本、169 小时真机数据。任务集在 HuggingFace 上拆成 32 个 LeRobot v3 仓库，第三方汇总约 **33,276 episodes / ~811 GB**，4 路相机（头左/头右已校正立体 + 左右腕），640×480@30fps，AV1 编码；单仓库约 1,000 episodes 量级（`ColorArrangement` 为 1,533 episodes / 625,771 帧），任务间数据量不均。  
  来源：[挑战赛页](https://unibot.unitree.com/challenges.html)、[数据集合集](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[G1_Dex1_ColorArrangement meta/info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement/blob/main/meta/info.json)、[Kinetic Blocks 数据卡](http://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge)（均检索于 2026-12-30）。
- **32 项任务清单**（HF 合集仓库名）：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine。  
  来源：同上 HF 合集（检索日期 2026-12-30）。
- **5 类泛化场景**：位置变化、干扰物存在、桌面背景差异、未见物品、人为干扰；**评分 = 平均成功率（主）+ 平均步骤分 step score（次）**；必须用**单一模型**完成全部 32 项任务，不能逐任务分别调优后拼装。  
  来源：[凤凰网 2026-07-10](https://tech.ifeng.com/c/8ueO0H1KMK7)、[什么值得买 2026-07-13](https://post.smzdm.com/p/aom7nmp7)、[智造在线](https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html)（检索于 2026-12-30）。
- **评测协议**（公开一手描述）：每个任务 10 次、每次 **180 秒**；5 类泛化各占一部分；按平均成功率排名，再按任务进度/步骤分排；8 台真机并行、各机器人远程调用选手的推理服务。官方提交 README 的口径是“N 台测试机器人（N 另行通知），必须从 8765 起连续暴露 N 个端口”，因此 N 可能随场次变化。  
  来源：[TabTabTab 2026-12-18](https://tabtabtab.ai/blog/unibot-challenge)、[unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（检索于 2026-12-30）；官方规则飞书文档链接见挑战赛页，但本次抓取返回空内容/防护页，未能直读，规则细节以上述公开描述交叉核对。
- **接口与观测/动作**：`metadata` 必须声明 `control_space`（`joint` 或 `ee`，二选一）、`obs_delta_indices`（同时决定发送哪些 obs 以及时间堆叠偏移）、`image_resize`、`action_chunk_size`、`token`；观测含 4 路相机（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）、`language`、左右臂 7 维、左右 EE pose 6 维（base 系 xyz+rpy）、左右 gripper、`lower_body` 15 维；动作含 `action.pivot[7]`、左右 gripper，joint 模式左右臂 7 维或 ee 模式左右 EE pose 6 维。**注意 API 相机键名与数据集键名（`head_stereo_left/right`、`wrist_left/right`）不同**，存在映射/左右/翻转/通道顺序风险。评测还会记录每步延迟及波动、动作统计异常，作为可信度参考。  
  来源：[unibot_submission README §1–§6](https://github.com/unitreerobotics/unibot_submission)（检索于 2026-12-30）。
- **官方标定工具链**：Unitree 开源 `uni_calib`，支持 G1 头部双目内参/立体外参、腕部 hand-eye、头相机安装外参（eye-to-hand），输出 `uniclib_calibration`；`unitree_sim_isaaclab` 直接读取该标定文件。说明厂商明确重视多相机标定，但 **API 不向选手暴露评测机的标定参数**。  
  来源：[uni_calib](https://github.com/unitreerobotics/uni_calib)、[unitree_sim_isaaclab camera_calibration.md](https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/doc/camera_calibration.md)（检索于 2026-12-30）。

### 1.2 排行榜快照（直接抓取被 EdgeOne 拦截，以下为 2026-12-30 搜索索引摘要，需以官方实时页为准）

| 排名 | 模型 / 用户 | 平均成功率 | 步骤分 |
|---|---|---|---|
| 1 | MolmoAct / DexHacker | **29.7%** | 39.0 |
| 2 | WALLOSS / Generalist Robotics | **28.5%** | 38.9 |
| 3 | DreamZero / World Model Lab | **27.9%** | — |
| 4 | spiri…（摘要截断） | — | — |

来源：[官方排行榜](https://unibot.unitree.com/leaderboard.html) 的搜索引擎索引摘要（检索日期 2026-12-30；直接 `curl`/抓取被 EdgeOne 防护页拦截，无法读到表格 DOM）。

- 榜首仍不足 30%，步骤分约 39/100：**整任务完成率是瓶颈，但部分完成（步骤分）明显更高，存在可观的“步骤分套利”空间**。
- 交叉证据：TabTabTab 博客（2026-12-18）自述 10 月 23 日真机评测平均任务进度分 **52.1**、总成功率 **31.6%**（32 任务各 1 次，19 个至少成功 1 次，其余取最佳部分完成）。该自述高于上表索引快照，可能来自榜单更新时点、收录口径或“progress vs step score”口径差异；保守地看，**当前公开上限约 30%、步骤分约 40–52/100**。  
  来源：[TabTabTab](https://tabtabtab.ai/blog/unibot-challenge)（检索日期 2026-12-30）。

### 1.3 头部方案画像与一手经验

- **榜单名称对应的三类底座**（各队提交细节官方未公开，以下为公开模型资料，不应视为其提交方案细节）：
  - **MolmoAct 路线**（Ai2）：Molmo 2-ER 具身推理 VLM + flow-matching action expert + KV-cache bridge；MolmoAct 2 官方称单次动作调用约 180 ms（H100，base）/790 ms（Think），支持自适应 depth token；明确承认固定 horizon 动作 chunk 执行期间不重规划、缺少跨 chunk 平滑、未做 real-time re-chunking。来源：[Ai2 博客 2026-05-05](https://allenai.org/blog/molmoact2)、[MolmoAct 2 技术报告](https://allenai.org/papers/molmoact2)（检索于 2026-12-30）。
  - **WALLOSS 路线**（自变量 WALL-OSS-1.0）：Qwen3.5 原生 VLA 预训练（语言/视觉/离散动作 token 共享 next-token 目标）+ X-Tokenizer + MoT/flow-matching Action Expert + RTC（Real-Time Chunking），官方称 312 任务零样本 55.1%、ManipArena 1,101/1,500（50.67%）。来源：[WALL-OSS-1.0 官方博客 2026-11-05](https://x2robot.com/blogs/wall-oss-1-en)（检索于 2026-12-30）。
  - **DreamZero 路线**（NVIDIA）：14B World Action Model，基于 Wan2.1-I2V-14B 视频扩散底座，联合去噪视频与动作，7 Hz 实时闭环；官方称对新任务/环境泛化 >2× 最优 VLA，零样本平均任务进度 62.2% vs VLA 27.4%。来源：[DreamZero 项目页](https://dreamzero0.github.io/)、[arXiv 2602.15922](https://arxiv.org/abs/2602.15922)（检索于 2026-12-30）。
- **TabTabTab 的 13 周实战（目前信息量最大的公开一手经验）**：
  - 方案：**FLUX 3 Action**（7B WAM，2026-09 发布）+ **Qwen3.5-9B LoRA orchestrator** 选择子任务；orchestrator 每 16 个控制 tick（约 0.5 s）看一次相机；子任务“选对”准确率 93.7%，但“何时切到下一步”最初只有 17%，修到 90%；FLUX 一次规划 32 步（约 1 s），服务端只返回 16 步，让机器人每 0.5 s 请求一次，FLUX 隔一次请求重算、中间吃缓存。
  - **子任务 prompt 是关键**：Pi0.5 在 10 任务时 whole-task prompt 0.76 progress / 53/109 成功，扩到 32 任务时 whole-task 掉到 0.19 progress / **0/100 成功**，而 subtask prompt 仍 0.76 progress / **31/100 成功**；FLUX 在 10 任务训练 3,000 步时 subtask 0.50 progress vs whole-task 0.08；最终 32 任务 FLUX + subtask prompt 在 ColorArrangement 达到 1.00。来源：[TabTabTab](https://tabtabtab.ai/blog/unibot-challenge)（检索日期 2026-12-30）。
  - **训练配方**：最终只用真机演示（混 sim replay 在仿真里到 ~80%，真机未迁移）；按数据量平方根采样任务；128k steps 约单台 8 卡 21 天，提交 81k checkpoint；ColorArrangement 两个 100 场景基准，实测 17% 场景翻转率，100 episodes 下可置信差异约 12 个百分点。
  - **标定/接口雷区**：训练与推理 prompt/相机布局不一致、归一化统计 key 指错、超时、Isaac 关节偏置等使最初所有模型 0%；自购 G1 的相机 FOV 与演示不同→策略几乎不可用；相机位置差异约占 sim-real 特征差距一半；真机对每条机械臂命令做 4 抽头滑动平均 `[0.4,0.3,0.2,0.1]` + IK 变化惩罚；策略输出反转率 61–69% vs 遥操 <1%；右夹爪实测卡死（命令闭合但观测不动）由现场监控发现并重测。来源同上。
  - **部署**：评测现场 8 台机器人，每台 2 张 H20 跑策略 + 1 张 H20 跑 orchestrator，共 24 卡；一次策略调用约 1 s。
- **独立参赛者 found34（palontologist/unibot-muscle-memory，2026-12-22）的一手审计**（第三方，非官方，但具体可复现）：
  - 夹爪命令尺度：策略输出约 1.15–4.75（open≈4.4），监督器默认 `close_cmd_max=0.5` → 完全不触发；32 任务审计中 **10 个任务从未发出闭爪命令**、**6 个任务 held-width 与实测尺度不匹配**、**9 个任务的 percentile 分段标签几乎全落在一段（最高 99.9%）**、**13 个任务仍是盲 phase-1/2（无视觉）**。来源：[PROGRESS.md](https://github.com/palontologist/unibot-muscle-memory/blob/main/PROGRESS.md)（检索于 2026-12-30）。
  - 修复后 T06 ColorArrangement 真机 7 个长 episode：2 次 100/100、4 次 60/100、1 次 30/100；官方给出的 T06 步骤分为 red rightmost 30 / green middle 30 / yellow leftmost 40。来源：[MODEL.md](https://github.com/palontologist/unibot-muscle-memory/blob/main/MODEL.md)、[T06 scoring.json](https://github.com/palontologist/unibot-muscle-memory/blob/main/artifacts/unibot/brain/tasks/G1_Dex1_ColorArrangement/scoring.json)（检索于 2026-12-30）。
  - 启示：**失败经常不是“模型不聪明”，而是量纲、触点、阶段切换与视觉确认错误；这些可以直接转化为步骤分**。
- **底座公开资料（供预训练选型）**：UnifoLM-VLA-0 用 Qwen2.5-VL-7B 继续预训练 + DiT flow-matching 动作头（约 340 小时真机数据、action chunking、前向/逆向动力学约束；来源：[GitHub](https://github.com/unitreerobotics/unifolm-vla)、[项目页](https://unigen-x.github.io/unifolm-vla.github.io)）；FLUX 3 Action 7B WAM，官方延迟：H200 上 base 0.41 s、guidance-distilled 0.24 s、step-distilled 0.09 s，计划 32 步（DROID 15 Hz ≈ 2.13 s），文档建议少执行几步以换取反馈（来源：[官方文档](https://docs.bfl.ai/flux_3/flux3_action_overview)、[SGLang 文档](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX-3-Action)）；MolmoAct2 官方给出 caching + CUDA Graph 可把控制率从 23.02 Hz 提到 55.79 Hz（2.42×），adaptive depth 省 17% 延迟，但无 RTC（来源：[技术报告](https://allenai.org/papers/molmoact2)）。以上检索日期均为 2026-12-30。

## 2. 头部瓶颈拆解（为什么榜首也不到 30%）

1. **多任务提示/长程阶段塌缩**：32 任务共用一个策略时，whole-task 指令被稀释——TabTabTab 的 0/100 → 31/100 是最强证据；且“唯一子任务选择”不是真正瓶颈（93.7%），**“何时切换 + 如何确认完成”**才是（17% → 90%）。任务多为长程（整理工具、装袋、装盒、折叠、注射器移液），阶段错误会级联。
2. **180 秒墙钟 + 远程 API + 8 机并发**：大模型单次调用约 1 s；chunk 一长就变成开环，无法响应人为干扰/接触事件；chunk 一短就放大延迟与 GPU 压力；评测还记录延迟波动与动作异常，**实时性本身是被评的可信度维度**。
3. **相机/外观域偏移**：不同 FOV、安装位置、桌面背景会让性能断崖（TabTabTab 亲历）；立体几何未被显式利用；5 类泛化中的背景/干扰物/未见物品本质要求外观与几何不变性。
4. **执行器标定与接触精度**：夹爪命令-开度-夹持宽度尺度不统一、卡死/空抓、动作抖动，直接毁掉插网线、开锁、注射器、拉链、插充电器等细活；公开审计显示这是系统性而非个案。
5. **数据标注粒度粗**：官方数据只有任务级指令（每个任务约 5 种改写）+ 原始状态/动作，没有阶段、触点、成功标签；169 小时里其实蕴含大量可自动提取的阶段/接触监督信号，尚未被充分利用。

## 3. 灵感词落点与本轮假设

- **结构优化**：把阶段/进度/接触做成策略内置多头（I1）；双臂双流 + 双时间尺度动作专家（I4）；自适应 chunk/RTC 与共享推理（I5）。
- **预训练**：自动阶段切分 + 统一子任务本体 + 阶段条件继续预训练（I1/I5 的语料基础）；动力学/视频联合继续预训练（I6）；开权重底座（MolmoAct2 / WALL-OSS / FLUX 3 Action / UnifoLM-VLA-0）适配 G1。
- **传感器标定**：运行时相机几何规范化/运动学自标定（I2）；夹爪-动作量纲校准 + 接触状态机（I3）；标定后的立体几何用于 3D 验证（I7）。

**可证伪假设：**
- **H1**：相同底座与数据下，自动阶段标注 + 子任务 prompt 相比 whole-task prompt，32 任务平均成功率提升 ≥5 个百分点（先在自有/仿真基准复现 TabTabTab 的 0→31/100 现象，再上真机）。
- **H2**：内置 phase/progress/contact 头 + 轻量重规划可替代 9B 外部 orchestrator：子任务选择准确率下降 ≤5%，端到端 p95 延迟下降 ≥30%，步骤分不降。
- **H3**：标定感知增强/规范化使 FOV/位姿扰动（如 FOV ±30%、安装角 ±10°）下的成功率下降从 >50% 降到 <20%。
- **H4**：动作/夹爪量纲校准 + 卡死检测使“未闭爪/空抓”类错误率下降 ≥50%，在细活任务上步骤分提升 ≥3 分。

## 4. 本轮创新清单（摘要；详版见产物区）

| ID | 创新点 | 维度 | 判断 |
|---|---|---|---|
| I1 | **Phase-Integrated Policy**：自动阶段语料 + 内置 phase/progress/contact 头 | 结构 + 预训练 | **主押注** |
| I2 | **Calib-Canvas**：运行时相机几何自标定 + 标定条件化 | 传感器标定 | 高潜力，中等风险 |
| I3 | 动作/夹爪量纲校准 + 接触状态机（含故障检测） | 传感器标定 + 接口 | 低成本必做，直接保步骤分 |
| I4 | 双流双臂 + 双时间尺度 MoT 动作专家 | 结构优化 + 预训练 | 中期架构赌注 |
| I5 | 自适应实时分块调度 + 多端口共享推理 | 结构优化 + 接口工程 | 高确定性，应尽早做 |
| I6 | 动力学/视频联合继续预训练（WAM/VLA adapter） | 预训练 | 高算力，第二阶段 |
| I7 | 标定立体深度 token + 3D 阶段验证 | 传感器标定 + 结构 | 可选增强，服务步骤分 |

## 5. 修剪：丢弃/降级的旧想法与诱惑

- **删除**前序 DIM-MW / Geo-Flex-GNN（多机意图协同、软组织/几何 GNN）：与 UniBot 赛题、数据、接口均不对应。
- **不做**：从零训练 14B WAM/大规模 native pretraining（算力与周期不匹配）；把 9B LLM 放主闭环（TabTabTab 已验证思考时间会吃掉 180 秒）；纯 sim 数据混训作为主提升（TabTabTab 实测 sim 提升未迁移真机）；固定 32 步开环 chunk（无法应对人为干扰/阶段切换）；依赖评测机现场做标定板标定（选手只能拿到 API 观测）。
- **降级**：LLM 高层规划只用于离线子任务本体构建、流程编排或低频兜底，绝不进 30 Hz 主循环。

## 6. 72 小时行动清单

1. 拉取 32 个数据集的 `meta/info.json`/`stats.json` 与 3 个代表任务（ColorArrangement、PlugInEthernet、SyringeWaterTransfer）的 parquet/视频，复现 found34 的夹爪命令分布、contact 事件、宽度尺度审计。
2. 建立离线评估：阶段标注质量、任务均衡采样、动作平滑性/反转率、标准化统计检查；按 episode 分层切 8% 验证。
3. 选 1 个许可友好的开源底座（MolmoAct2 或 FLUX 3 Action，先核对许可证）跑 whole-task baseline；加 subtask prompt 复现 H1。
4. 实现 I3 量纲校准/夹爪状态机与 I5 的固定 `action_chunk_size=8` 重规划外壳，用官方 `run_client.py` 验证接口。
5. 用仿真（unitree_sim_isaaclab + 标定文件）或自有 G1 验证相机扰动与夹爪校准；预约官方单任务 debug slot（如 T06）测真机。
6. 产出第二轮：阶段语料质量报告 + baseline 数字 + 1 个真机失败分类表。

## 7. 来源汇总（检索日期均为 2026-12-30）

**官方/规则/接口**
- 赛事官网与挑战页：https://unibot.unitree.com/ 、https://unibot.unitree.com/challenges.html
- 排行榜：https://unibot.unitree.com/leaderboard.html （直接抓取被 EdgeOne 拦截；29.7%/39.0、28.5%/38.9、27.9% 来自搜索索引摘要）
- 提交接口：https://github.com/unitreerobotics/unibot_submission
- 规则飞书文档（页面返回空/防护，未直读）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh

**数据**
- 数据集合集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- 示例仓库：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement （`meta/info.json`：1,533 episodes、625,771 帧、4 路 480×640@30 AV1）
- 数据卡汇总：http://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge （33,276 episodes、169h、~811GB）

**一手/第三方实践**
- TabTabTab 13 周记录：https://tabtabtab.ai/blog/unibot-challenge （2026-12-18）
- found34 审计：https://github.com/palontologist/unibot-muscle-memory （PROGRESS.md / MODEL.md / calibration.json，2026-12-22 更新）
- 官方标定工具：https://github.com/unitreerobotics/uni_calib ；https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/doc/camera_calibration.md

**底座模型资料**
- UnifoLM-VLA-0：https://github.com/unitreerobotics/unifolm-vla 、https://unigen-x.github.io/unifolm-vla.github.io
- MolmoAct 2：https://allenai.org/blog/molmoact2 、https://allenai.org/papers/molmoact2
- WALL-OSS-1.0：https://x2robot.com/blogs/wall-oss-1-en
- DreamZero：https://dreamzero0.github.io/ 、https://arxiv.org/abs/2602.15922
- FLUX 3 Action：https://docs.bfl.ai/flux_3/flux3_action_overview 、https://bfl.ai/models/flux-3-action
- 新闻交叉核对：https://tech.ifeng.com/c/8ueO0H1KMK7 、https://post.smzdm.com/p/aom7nmp7
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 1 轮（UniBot World Challenge 策略产物）

> 与想法区配套；检索/事实来源与日期见想法区 §1、§7（均为 2026-12-30 可检索公开信息）。  
> 结论先行：**低成本先做 I3（夹爪量纲校准 + 接触状态机），主押注 I1（Phase-Integrated Policy），并行做 I5（自适应分块/共享推理）与 I2（Calib-Canvas），I4/I6/I7 视算力与时间进入第二阶段。**

## 1. 基线事实卡（用于对照，不混用口径）

| 项目 | 公开数字/事实 | 口径与注意点 |
|---|---|---|
| 官方任务集 | 32 任务；32,000 演示、169 h；HF 32 个 LeRobot v3 仓库；第三方汇总 33,276 episodes / ~811 GB | 4 路相机（头左/头右立体 + 左右腕）640×480@30fps AV1；数据量按任务不均，ColorArrangement 1,533 eps / 625,771 帧 |
| 泛化与评分 | 5 类泛化：位置、干扰物、背景、未见物品、人为干扰；**平均成功率（主）+ 平均步骤分（次）** | 必须单一模型完成 32 任务；每任务 10 次 × 180 s；8 台真机并行（官方 README 口径为 N 台、N 另行通知） |
| 榜单榜首（搜索索引摘要） | MolmoAct/DexHacker 29.7% 成功 / 39.0 步骤分；WALLOSS 28.5% / 38.9；DreamZero 27.9% | 官网被 EdgeOne 拦截，未直读 DOM；仅为 2026-12-30 索引快照 |
| TabTabTab 自述（2026-10-23 真机） | 31.6% 成功率 / 52.1 平均进度分；19/32 任务至少成功 1 次 | 与榜单时点/指标口径可能不同；其“progress”不等于官方 step score，勿直接比较 |
| TabTabTab 消融 | Pi0.5 在 32 任务：whole-task prompt **0/100** 成功，subtask prompt **31/100** 成功；orchestrator 子任务选择 93.7%，阶段切换准确率 17%→90% | 说明 32 任务的主要瓶颈是提示/阶段切换，而非“选哪个子任务”；100 次实验样本噪声仍大 |
| found34 独立审计 | 32 任务中 **10 个从未发闭爪命令**、6 个 held-width 不匹配、9 个 percentile 分段几乎退化、13 个 phase-1/2 无视觉；策略输出 1.15–4.75（open≈4.4）而监督器默认 `close_cmd_max=0.5` | 第三方具体实现审计，非官方规则；但问题可复现，修复后 T06 7 个长 episode：2×100、4×60、1×30 |
| 官方 T06 步骤分 | red rightmost 30 / green middle 30 / yellow leftmost 40（合计 100） | 说明步骤分可拆到可验证子目标；阶段/接触确认可直接换分 |

> 风险提示：榜单数字来自搜索索引摘要，官方规则飞书文档未能直读；开工前需用官方实时页/规则再核对一次。实验对比统一用“成功率 + 步骤分”双指标，并记录每步延迟与异常率。

## 2. 创新清单与评分（优先级）

| ID | 创新点 | 灵感词 | 优先级 | 预估收益 | 成本/周期 | 主要风险 | 结论 |
|---|---|---|---|---|---|---|---|
| **I1** | **Phase-Integrated Policy**：自动阶段语料 + 统一子任务本体 + 内置 phase/progress/contact 头 | 结构优化 + 预训练 | **P0 / 主押注** | 32 任务成功 +5–10 pt；步骤分 +5–10；替代 9B orchestrator，省 1 GPU/机 | 1–2×H20/A100，2–3 周 | 自动阶段标签噪声；与官方 step 切分不一致 | 主押注，先做小规模验证 H1/H2 |
| **I3** | 动作/夹爪量纲校准 + 接触/卡死状态机（客户端可插拔） | 传感器标定 + 接口 | **P0 / 必做兜底** | 细活步骤分 +3–8；“未闭爪/空抓”类错误 −50% | 3–5 天，几乎零 GPU | 阈值跨任务漂移；过度过滤动作；现场夹爪硬件故障 | 最先上线，I1 的前置保险 |
| **I5** | 固定 `action_chunk_size` 下的自适应重规划 + 多端口共享推理 | 结构优化 + 接口工程 | **P1 / 高确定性** | p95 延迟 −30%；提高干扰响应与 180 s 内有效步数 | 约 1 周，服务端工程为主 | 频繁重规划导致抖动/算力上升；多机批处理延迟 | 尽早做，和 I3 共用客户端外壳 |
| **I2** | **Calib-Canvas**：运行时相机几何规范化/自标定 + 标定条件化 | 传感器标定 | **P1 / 高潜力** | 相机 FOV/位姿扰动下成功率降幅从 >50% 压到 <20% | 1 GPU，约 2 周 | API 无评测标定；在线标定受遮挡/关键点噪声影响 | 第二阶段核心差异化 |
| **I4** | 双流双臂 + 双时间尺度 MoT 动作专家 | 结构优化 + 预训练 | **P2 / 架构赌注** | 双臂与接触细活任务提升；更好的动作平滑/同步 | 多卡，3–6 周 | 双臂数据稀疏；延迟与复杂度；挤占 I1 | 中期探索，先做离线消融 |
| **I6** | 动力学/视频联合继续预训练（轻量 adapter，非从零训 14B） | 预训练 | **P2 / 高算力** | 提升物理一致性、动作因果性与泛化 | 8×H20 多周 | 周期/算力不匹配；视频损失学到背景；复现难 | 第二阶段，仅做小规模辅助损失验证 |
| **I7** | 标定立体深度 token + 3D 阶段验证 | 传感器标定 + 结构 | **P2 / 可选增强** | 改善背景/干扰物泛化；用 3D 证据确认阶段完成 | 1–2 GPU，约 2 周 | 立体匹配噪声；标定未知；延迟 | 服务 I1/I2，时间够再做 |

**建议组合**：`I3（立刻）→ I1（主押注）→ I5（并行工程）→ I2（第二轮拉分）→ I4/I6/I7（资源允许再做）`。  
若只能押一个：**I1**，但必须把 I3 作为其落地底座。

## 3. 创新点详述

### I1. Phase-Integrated Policy（主押注）

**动机（Why）**
- TabTabTab 一手数据：32 任务下 Pi0.5 whole-task prompt 成功 0/100，subtask prompt 31/100；orchestrator 子任务选择已有 93.7%，真正难的是“何时切换 + 如何确认完成”（17%→90%）。这证明任务/阶段语义的组织方式比单纯换更大底座更关键。
- 官方 169 h 数据只有任务级指令、状态与动作，没有阶段/接触/成功标签；found34 用简单 percentile 分段在 9/32 任务上退化，说明标注是第一道门槛，也是可积累的预训练资产。
- 步骤分奖励部分完成，而长程任务（整理、装袋、插网线、折叠、注射器）中早期阶段错误会级联；把 phase/progress/contact 做成策略原生输出，既能提高成功率，也能提升步骤分。

**与现有做法的差异**
- vs TabTabTab 外部 Qwen3.5-9B orchestrator：I1 把阶段/进度/接触头放进策略本身（共享主干 + 轻量多头），推理时用上一阶段 embedding 或内部 subtask 条件；不额外占 1 张 H20，也不引入 0.5 s 级 LLM 决策延迟（仍需保留低频离线/兜底规划）。
- vs 常规 VLA（MolmoAct 2 / WALL-OSS / UnifoLM-VLA-0）：不改主干的核心动作头，先加辅助监督与阶段条件化；相比固定 whole-task prompt，显式建模“现在在哪一阶段、完成了多少、是否接触成功”。
- vs found34 的 percentile 分段：用事件锚点（夹爪开合、EE 速度/位姿停顿、接触代理）+ 离线 VLM/人工抽检对齐，再做跨任务统一本体，避免长尾任务退化成单段。
- 关键：**单一模型 + 统一阶段本体**；不做逐任务独立模型/独立权重。

**可行性（数据 / 算力 / 接口）**
- 数据：32 个仓库已有 30 Hz 左右的关节/EE/gripper 状态与 4 路视频；阶段切分不需要额外众包即可自动生成候选，再用少量人工/VLM 抽检。
- 算力：在开源底座（MolmoAct 2 / WALL-OSS/FLUX 3 Action/UnifoLM-VLA-0，许可待核对）上做 LoRA/adapter + 辅助头，1–2×H20 96GB 或 A100 80GB 可进入验证；不必复刻 TabTabTab 的 128k steps / 8 卡 21 天全量训练。
- 接口：不改官方协议；若 `language` 可由选手端写入子任务短句，则发送当前阶段描述，否则把阶段标签编码为模型内部 embedding（不依赖不可控字段）。`action_chunk_size` 固定声明即可，阶段切换触发缓存/重规划由 I5 外壳处理。
- 单一模型约束：阶段本体、辅助头、主干均为一份权重；per-task 仅允许统一的数据统计，不接任务 ID 专属小模型。

**实施步骤**
1. **审计与本体**：抽 32 任务 × 20–50 episodes，人工/脚本定义 20–30 个统一阶段标签（如 reach、pre-grasp、grasp/close、lift、transport、align、insert/press、place、release、verify、pour、fold 等），校准粒度对齐官方 step 定义。
2. **自动切分**：对每个 episode 用夹爪宽度变化、EE 速度/加速度、接触代理、视觉关键帧变化做 change-point；离线 VLM 只对候选边界打标签（不进主循环）；生成 `(phase, progress, contact)` 伪标签；人工抽检 500–1,000 episodes 估计边界 F1 与标签一致率。
3. **基线复现**：同一底座+数据，跑 whole-task prompt vs subtask prompt（离线 val 与至少一个小规模真机 slot），先复现“子任务 prompt 显著优于 whole-task”再继续，避免把底座差异误当阶段收益。
4. **加入辅助头**：`phase_head`（下一阶段/切换概率）、`progress_head`（阶段内/全局进度）、`contact_head`（夹持/接触）与动作头联合训练；推理用滞回阈值切阶段，而不是每 tick 抖动。
5. **集成与验证**：与 I3/I5 外壳联合；评估成功率、步骤分、阶段切换准确率、p95 延迟；在可预约官方 debug slot 上按任务做小规模 A/B。

**风险与缓解**
- 自动标签噪声：事件锚点 + VLM 抽检 + 置信度过滤；低置信度样本降权，不用 percentile 硬切。
- 阶段定义与官方评分不一致：优先覆盖官方公开的任务子目标（如 T06 30/30/40），离线人工对齐；保留“任务进度”平滑回归头，不把全部赌注压在离散边界。
- 阶段头误切导致抖动：双阈值滞回 + 最小停留时间 + 只在接触/速度异常时请求重规划（I5）。
- 仅仿真提升不迁移：TabTabTab 已实测 sim replay 未迁移真机；仿真只用于机制对照，最终以真机 debug slot/官方评测为准。

### I2. Calib-Canvas（传感器标定，第二轮核心）

**动机**
- TabTabTab 亲历：自购 G1 的相机 FOV 与演示不同，策略几乎不可用；相机位置差异约占 sim-real 特征差距一半。API 不暴露评测机内参/外参，选手不能到现场贴标定板。
- 5 类泛化中的背景/干扰物/未见物品，本质要求对成像几何与外观变化不敏感；官方有已校正的头双目与 `uni_calib` 工具链，但评测值未知。

**与现有做法的差异**
- 常规做法是图像增强（颜色/裁剪/噪声），无法系统覆盖 FOV、安装角、焦距与腕部位姿变化；Calib-Canvas 做**几何一致的相机规范化 + 标定条件化**，并利用已知机器人运动学做**在线自标定残差**。
- 不用外部标定板、不假设能读到评测标定文件；只用 API 可见观测与机器人自身结构。
- 输出不是“更漂亮的图像”，而是稳定的几何 token/标定 embedding，直接服务策略与 I7 的 3D 阶段验证。

**可行性**
- 训练期：对官方 4 路视频做几何感知增强（随机裁剪重缩放模拟 FOV/焦距、仿射/透视近似模拟安装角、背景替换、干扰物粘贴），让策略见过扰动分布；同时输入估计的相机状态 embedding（FOV、安装角残差、立体基线/尺度不确定度）。
- 推理期两条路径：
  - **离线/仿真可验证路径**：在 `unitree_sim_isaaclab` + 官方标定文件上注入 FOV ±30%、安装角 ±10°、背景/光照/干扰物扰动，量化 Calib-Canvas 相对普通增强的降幅。
  - **无标定现场路径**：头双目下用机器人双臂/夹爪关键点与正运动学（EE 在 base 系的位姿）做 PnP/重投影残差，在线估计/校正外参；腕相机可用已知夹爪运动做 hand-eye 自标定或至少估计相对尺度。若关键点不可见/遮挡严重，降级为“相对深度/尺度归一化 + 增强”，并记录置信度。
- 算力：2D/3D 关键点检测器 + 立体匹配可用轻量模型，1 张 GPU 足够离线研究与实时推理需要另计；不增加机器人端硬件。
- 数据：官方数据有头双目 + 左右腕，可离线重投影审计；标定参数本身未必随数据集发布，需先用仿真标定文件/自有 G1 验证，不能假设评测机参数已知。

**实施步骤**
1. 检查官方数据 meta 是否含相机标定；建立仿真扰动基准（FOV/安装角/背景/干扰物/光照），记录 baseline 成功率与进度分。
2. 实现几何一致增强 + 相机状态 embedding，先在仿真与离线重投影误差上评估；再加 EE PnP 在线残差估计。
3. 与普通颜色/裁剪增强做消融（同算力、同数据）；验证 H3：扰动下成功率降幅是否从 >50% 降到 <20%。
4. 在真机 debug slot 上测静态相机变化/移动桌面的鲁棒性；若在线 PnP 不稳定，只保留离线增强+embedding，避免在主循环引入错误标定。

**风险与缓解**
- 标定不可观：G1 头部相机视场可能看不到足够机械臂关键点；以仿真/自有 G1 先验证可见性，必要时只做相对尺度与外观规范化。
- 在线估计漂移：只在开局/低速安全阶段估计并冻结，带置信度门控；阶段切换时不重复大计算。
- 增强过拟合：用真实相机外参分布采样，避免只做固定裁剪；保留原始图像分支做对照。
- 算力/延迟：关键点与立体匹配降采样、异步；不影响 p95 延迟预算。

### I3. 动作/夹爪量纲校准 + 接触状态机（P0，立刻做）

**动机**
- found34 公开审计：策略输出约 1.15–4.75（open≈4.4），监督器默认 `close_cmd_max=0.5` → 闭爪几乎不触发；32 任务中 10 个任务从未发闭爪命令、6 个 held-width 不匹配、9 个分段退化、13 个任务前两阶段无视觉。这是系统性接口/标定错误，不是模型能力问题。
- TabTabTab：策略方向反转率 61–69% vs 遥操 <1%，右夹爪曾卡死（命令闭合但观测不动）需现场监控发现；真机执行要 4 抽头滑动平均 + IK 惩罚。
- T06 修复后 7 个长 episode 得 2×100、4×60、1×30，说明接触/夹爪行为直接决定步骤分。

**与现有做法的差异**
- 不做“拍脑袋阈值”（如固定 0.5）；从官方数据/策略输出分布估计按**夹爪侧（左/右）**的统一开合量纲与接触阈值，保持单一模型约束。
- 在客户端加一个**可观测、可回滚、零训练**的 wrapper：状态机跟踪 approach → close → hold → lift/verify；检测宽度不变（卡死/空抓）与方向反转，执行限速/重试/安全回退。
- 把夹爪命令、观测宽度、动作差分和延迟写入日志，形成真机失败分类表，反哺 I1 的 contact 头。

**可行性**
- 纯 CPU/客户端代码 + 离线 parquet/视频审计；3–5 天可上线。
- 官方接口已给左右 gripper 观测与动作，不需要新增传感器；4 抽头平滑/I-K 惩罚可直接在动作发送前实现（注意不要过度平滑破坏接触相位）。
- 不依赖 GPU 或标定外参，因此是 I1 前最可靠的步骤分保险。

**实施步骤**
1. 从 32 个 HF 仓库统计每侧 gripper 命令/开度/速度分位数、接触前后宽度变化、方向反转率；复现 found34 的 10/6/9 数字并记录脚本。
2. 定义统一规则：开度阈值、闭爪量纲、hold 目标准则、卡死判定（命令变化后连续 m tick 观测宽度变化 < ε）、空抓判定（闭爪后宽度仍接近全开）；
3. 写客户端 wrapper 与降级策略：仅在策略请求闭爪/接触阶段启用闭环监督；异常时小幅重试一次，仍失败则保持安全姿态并请求重规划（接 I5）。
4. 离线日志回放验证误触发率；真机 T06 等细活任务小规模测试（目标：闭爪触发率、首次夹持时间、空抓/卡死检测率、步骤分）。
5. 把校准统计与接触标签导出给 I1 作辅助监督（同一模型，不新增任务专属权重）。

**风险与缓解**
- 左右夹爪/不同机器硬件差异：按侧统计 + 开局轻量自检（开合一次读宽度范围），异常则退化为保守阈值。
- 过度平滑或阈值过滤导致动作迟滞：只在接触/夹持窗口启用强约束，自由运动阶段保留原策略输出；记录反转率与延迟。
- 夹爪真实卡死（硬件故障）：只做检测、告警和重试，不假装修复；现场需要人工/官方支持时及时升级。
- 与官方评分规则冲突：不改变任务目标，只修正执行器量纲与安全执行；保留原始动作日志便于审计。

### I4. 双流双臂 + 双时间尺度 MoT 动作专家（P2）

**动机**
- 32 任务包含大量双手/双臂协作与细活（FoldTowel、PackBag、SpellRobot、OrganizeBookshelf、ZipUp、PlugInEthernet、SyringeWaterTransfer 等）；单手共用动作头难以表达非对称分工与接触同步。
- 动作存在两种时间尺度：大范围搬运/对位（慢、长 horizon）与夹持/插入/按压（快、短 horizon，需高频反馈）；固定单一 chunk 长度要么开环迟钝、要么算力浪费。
- API 明确有左右臂/左右 gripper/双臂关节与 EE 双模式，具备双流建模的接口基础。

**与现有做法的差异**
- 在共享视觉-语言主干上拆分左右臂 token 流（各自动作专家），通过 cross-arm attention / 同步 token 交换信息；不是两个独立模型，仍是一份权重、一个策略。
- 用**双时间尺度 MoT 专家**：慢专家输出长 horizon（如 32 步）负责搬运与对位，快专家输出短 horizon（如 4–8 步）负责接触/夹持/插拔；由 phase/contact 头（I1）或置信度动态选专家，而不是固定 32 步全执行。
- 与 WALL-OSS 的 MoT/flow-matching、UnifoLM-VLA-0 的 DiT 动作头思路同源，但针对 G1 双臂与 UniBot 的接触任务做结构约束。

**可行性**
- 需要基于开源底座改造动作头；双臂数据来自官方 32 仓库，但双臂高质量片段可能不均衡，需按任务/接触标签重采样。
- 训练可从 LoRA/小型动作专家开始；完整训练算力接近 TabTabTab 8×H20 多周（128k steps 约 21 天），因此列为 P2，不作为第一轮主攻。
- 推理延迟需控制；可通过快专家缓存/并行与 I5 调度共享 GPU，必要时只启用单专家降级。

**实施步骤**
1. 离线统计每个任务双臂活跃比例、接触阶段时长与动作相关性；确定双臂/双时间尺度适用任务集。
2. 在开源底座上做小规模动作头消融：单流 vs 双臂双流（cross-arm attention）；固定长 chunk vs 快慢双专家；指标为离线动作 L1/方向反转率、仿真任务进度。
3. 仅当离线显著优于 I1 基线再进入真机；用统一模型权重合并；若延迟超标，快专家只保留小 hidden size。
4. 与 I1 的 phase/contact 头联训，由接触信号路由专家；最后做官方评测。

**风险与缓解**
- 算力/工期不够：严格放在 I1/I3/I5 之后；先做单个双臂任务验证，不铺开。
- 数据不均衡/过拟合：按任务 sqrt 采样（TabTabTab 配方）并做阶段均衡；保留单流降级路径。
- 动作分裂/抖动：同步 token + 平滑约束；用实际接触标签训练路由，避免硬切。
- 延迟与显存：专家并行/批处理；测量 p95 延迟作为门禁。

### I5. 自适应实时分块调度 + 多端口共享推理（P1）

**动机**
- 官方在握手时通过 `metadata.action_chunk_size` 固定分块大小，但模型内部可以规划更长 horizon；TabTabTab 实测 FLUX 计划 32 步（约 1 s）而服务端只返回 16 步，机器人每 16 tick（约 0.5 s）请求一次，交替用缓存与重算——说明“模型规划长度”和“执行/请求长度”可以解耦。
- 180 s 墙钟、约 30 Hz 控制、远程 API 延迟波动、8 台真机并发、人为干扰需要快速重规划；固定长 chunk 开环会错过接触/干扰，固定短 chunk 则放大算力和延迟。评测还记录延迟波动与动作统计异常。
- TabTabTab 部署 8 台机器人 ×（2 张 H20 策略 + 1 张 H20 orchestrator）= 24 卡；I1 替代 orchestrator 后，多端口共享推理还能进一步压 GPU 占用。

**与现有做法的差异**
- 不改官方协议/动作语义；在服务端和客户端做**固定声明、内部灵活**的调度：声明 `action_chunk_size=8`（或经接口确认的较小值），内部规划 H=32，按观测变化/阶段切换/接触异常决定“返回缓存下一段”还是“立即重算”。
- 引入共享推理队列：多端口请求按相位优先级批处理（接触/细活优先，普通搬运可合批），为每个端口保留独立缓存；对 180 s 剩余时间与 p95 延迟设预算。
- 对比固定 chunk+RTC 的常见思路：RTC 主要解决 chunk 边界平滑；本方案显式结合 phase/contact 与多机服务调度，把实时性和步骤分一起优化。

**可行性**
- 纯服务端/客户端工程；不需要重训模型，可先包在现有策略外；用官方 `run_client.py` 与本地 mock/真机 debug slot 验证。
- 需要确认官方是否允许 `action_chunk_size` 选较小值、是否按声明长度执行/请求；若不支持 8，则回退到官方允许的最小值并保留缓存策略。
- 多端口共享可在单机/多卡上用队列与批处理实现；延迟收益需真实负载验证，不能只在单请求下测。

**实施步骤**
1. 读官方 submission README/代码，确认 metadata 字段约束、请求/返回维度、超时与重试语义；搭 N 端口 N=8 的本地 mock 环境。
2. 实现固定声明的缓存调度器：内部 H=32，输出段长 8；默认首段新算 + 视情况缓存续用；阶段切换/接触异常/观测差异大时强制新鲜计算；异步预取下一段。
3. 实现多端口批处理/优先级与限流；记录 p50/p95 延迟、GPU 利用率、动作方向反转率、异常动作比例；
4. 与 I3 状态机、I1 phase/contact 头联调；在仿真/真机 debug slot 测响应人为干扰/阶段切换的速度；
5. 门禁：延迟 p95 下降 ≥30% 且成功率/步骤分不降；若重算抖动增加则提高切换阈值/最小间隔。

**风险与缓解**
- 重算过于频繁：GPU 排队与抖动恶化；用阶段切换/接触异常/固定上限触发，并做缓存优先。
- 多端口批处理尾延迟：设置最大 batch 等待时间与小批次优先；接触阶段走快速通道。
- 协议不匹配/超时：严格按 README 与官方 client 验证；保留逐端口独立回退和超时重试；不发送未验证的额外字段。
- 与官方“延迟可信度”口径冲突：保留服务性能日志，避免用空转/伪造占位动作拉低异常指标。

### I6. 动力学/视频联合继续预训练（P2，第二阶段）

**动机**
- 官方 169 h 真机数据包含视频、状态、动作；UnifoLM-VLA-0 公开使用了前向/逆向动力学约束，DreamZero 路线显示视频世界模型对泛化有潜力（官方自述新任务/环境 >2× 最优 VLA，零样本任务进度 62.2% vs 27.4%）。
- 仅有任务级标签时，动力学/视频预测可提供免费辅助监督，有望改善动作因果性、接触理解和异常检测（尤其对 I1 的 contact 头与 I7 的完成验证）。

**与现有做法的差异**
- 不做从零训练 14B WAM/大规模 native pretraining（算力与周期不现实）；在开源 VLA 上做**轻量 adapter + 辅助动力学/短 horizon 未来表征/视频 latent 预测**，与动作损失联合微调。
- 视频预测只作为辅助训练信号，不作为主推理路径（避免 1 s+ 延迟进入 30 Hz 主循环）；主模型仍是动作策略。
- 与 DreamZero 全 WAM 的区别：保留成熟 VLA 底座，降低数据/算力门槛，优先服务 UniBot 的 32 任务与步骤分。

**可行性**
- 数据可用官方 32 仓库视频/状态/动作；但 811 GB 全量训练与多卡长周期是主要瓶颈，第一轮只建议小规模（子集任务、短片段）验证辅助损失是否改善离线动作误差与阶段/接触预测。
- 需要算力至少 4–8×H20 级；许可与底座需先核对；不建议在 72 h 冲刺内启动全量。
- 成功指标应与 I1 分开：辅助损失在 held-out 任务/扰动上是否提升动作 L1、接触 F1、步骤分。

**实施步骤**
1. 选 4–6 个代表性长程/细活任务（ColorArrangement、PlugInEthernet、SyringeWaterTransfer、FoldTowel、PackBag、ZipUp）做子集；
2. 在底座上加轻量动力学/视频 latent adapter（冻结大部分主干，LoRA/小 transformer）；动作损失 + 辅助损失联合训练；
3. 与同算力纯动作微调对照；检查是否只是学到背景/相机运动（做背景替换、相机扰动、时间打乱对照）；
4. 若离线接触/动作显著提升，再扩到 32 任务；否则降级为仅用视频特征做离线伪标签工具。

**风险与缓解**
- 算力/周期：明确第二阶段，不挤占 I1/I3/I5；用子集先证伪。
- 学到背景而非物理：做背景/相机/时间打乱对照；辅助损失低权重、只保留与接触/动作相关的表征。
- 复现难度/许可：优先开源可复现底座；不依赖闭源 API 训练；先核对许可证。
- 延迟：辅助头只在训练使用，推理不增加主循环开销。

### I7. 标定立体深度 token + 3D 阶段验证（P2，可选）

**动机**
- 官方接口有头左/头右已校正立体相机，官方 `uni_calib` 也表明其重视立体/手眼标定；但当前主流 VLA 多只用 RGB token，未显式利用深度/几何。
- 5 类泛化中的背景、干扰物、未见物品需要几何/深度不变性；长程任务的完成确认（“物体在碗里/袋里/孔中”“夹爪确实夹住”）用 3D 距离/接触证据比纯 2D 外观更可靠，可直接提升步骤分。
- found34 显示 13/32 任务前两阶段无视觉、9/32 分段退化，说明阶段验证本身是弱项。

**与现有做法的差异**
- 普通 RGB VLA + 图像增强：I7 把立体深度/3D 点云 token（或 2.5D 深度 patch）通过轻量 adapter 注入动作专家，并在阶段切换前用 3D 验证（手-物距离、物体位移、夹爪闭合后宽度/高度变化）做闭环确认。
- 与 I2 的分工：I2 解决相机几何偏移/标定条件化；I7 用（经标定/相对归一化的）几何做任务验证与空间表征；两者可共享立体前端。
- 不做全新大模型，不依赖评测机标定文件；未知标定时用相对深度/归一化尺度，置信度低则回退 RGB 验证。

**可行性**
- 立体深度估计/匹配模型可轻量部署，1 张 GPU 可做离线与真机；但 API 无显式深度字段，需自行从 stereo 计算，受标定未知与反光/透明物体（注射器、玻璃杯、盘子）影响。
- 先仿真（有官方标定文件）验证深度 token 与阶段验证收益，再考虑真机；真机上以相对深度与运动视差为主。
- 需与 I1 的阶段本体对齐，否则验证器无法接入状态机。

**实施步骤**
1. 在官方数据的头双目上跑离线立体匹配/深度质量评估（按任务检查反光/透明/细物失败模式），确定可用场景。
2. 在仿真中构建 3D 阶段验证器：抓取成功（夹爪闭合 + 物体随手动/高度变化）、放置成功（物体落入容器 3D 区域 + 松爪）、插入成功（深度/距离阈值）；与官方 T06 子目标对齐。
3. 把深度 token/验证特征通过 adapter 接入 I1 底座，对比 RGB-only 基线；先在仿真扰动与离线阶段 F1 上验证。
4. 真机小规模测试验证器误报/漏报；高误报时只做“提示确认”不做强制切阶段，避免破坏 I1。

**风险与缓解**
- 立体深度噪声/透明物体失败：置信度门控 + 多帧时序滤波；失败时回退 RGB/接触状态机（I3）。
- 标定未知：仅用相对深度/尺度归一化，不把绝对 3D 当硬条件；在 I2 置信度高时再启用绝对几何。
- 延迟/算力：深度前端降采样、与主策略异步；验证器只在阶段边界运行（非每 tick）。
- 工期不足：列为可选增强，不阻塞 I1/I3/I5/I2。

## 4. 关键伪代码（实施参考）

### 4.1 离线阶段/接触伪标签（I1/I3 共用）

```python
# 输入: 每个 episode 的 30Hz 状态序列与 4 路视频
for ep in dataset:
    s = ep.state  # ee_pose[6], joint, left/right_gripper_width
    v = ep.video  # head stereo, wrist L/R

    # 1) 物理事件锚点（不依赖任务标签）
    vel = finite_diff(s.ee_pose.xyz)
    acc = finite_diff(vel)
    dw = finite_diff(s.gripper_width)
    anchors = detect_changepoints(vel, acc, dw,
                                  vel_stop=eps_v, width_jump=eps_w)

    # 2) 候选关键帧用离线 VLM/人工抽检打细标签，只用于训练语料
    keyframes = uniform_plus_anchors(ep, anchors, max_frames=5)
    tags = offline_vlm_tag(keyframes, ep.language, ontology)  # 或人工

    # 3) 对齐到统一阶段本体 + 置信度
    phases = align_to_ontology(anchors, tags, ontology)
    contact = (s.gripper_width < contact_width_thresh) & (dw.abs() < eps)
    progress = smooth((phases.idx + phases.frac) / n_phases)

    # 4) 人工抽检/置信度过滤，禁止 percentile 硬切退化成单段
    yield {phase: phases, contact: contact, progress: progress,
           weight: confidence_mask(phases, tags)}
```

### 4.2 内置 phase/progress/contact 头与滞回切换（I1）

```python
# 同一份策略权重；language 若可写则用子任务短句，否则只用任务指令 + 阶段 embedding
h = backbone(obs_history, language, phase_emb_prev, calib_emb)  # calib_emb 来自 I2
action = action_head(h)                  # 现有动作头/流匹配
phase_logits = phase_head(h)             # 下一阶段/切换概率
progress_hat = progress_head(h)          # [0,1]
contact_logit = contact_head(h)          # 夹持/接触
loss = L_action(action, a_gt) \
     + λ1 * CE(phase_logits, phase_gt) \
     + λ2 * SmoothL1(progress_hat, progress_gt) \
     + λ3 * BCE(contact_logit, contact_gt)

# 推理：滞回 + 最小停留时间，避免每 tick 抖动
if argmax(phase_logits) != phase and P_switch > tau_hi and dwell >= k_min:
    phase = argmax(phase_logits); dwell = 0
elif P_switch < tau_lo:
    dwell += 1
# 阶段切换/接触异常可触发 I5 重规划（不是每 tick 重算）
```

### 4.3 夹爪量纲校准 + 接触/卡死状态机（I3）

```python
# 统计来自官方数据/策略输出分布；按左右夹爪侧统一量纲，不做逐任务模型
stats = calibrate_gripper(dataset)  # per-side: q_open, q_close, width_range, max_rate
state = "APPROACH"
for tick in control_loop(obs, chunk):
    w = obs.gripper_width[side]
    cmd = scale_to_actual(chunk.action[side], stats)  # 不用固定 close_cmd_max=0.5
    cmd = rate_limit(cmd, stats.max_rate)

    if state == "APPROACH" and near_target(obs) and request_close(chunk):
        state = "CLOSE"; close_ticks = 0
    if state == "CLOSE":
        close_ticks += 1
        cmd = stats.close_cmd
        if |w - w_prev| < eps_w_stall and close_ticks > m:
            state = "FAULT_STUCK" if w > stats.open_width - eps_empty else "HOLD"
        elif w < stats.held_width_min:
            state = "HOLD"
        elif close_ticks > t_close_max:
            state = "RETRY_OR_REPLAN"  # 空抓/对象滑动，交 I5
    if state == "HOLD":
        cmd = hold_command(stats, w)  # 维持夹持，不是继续无脑闭合
        # 抬升/移动后若宽度回升 -> 滑脱，触发重试/重规划
    if state == "FAULT_STUCK":
        log_fault(side, w, cmd, tick)  # 告警 + 交人工/重试；不假装成功
    send(cmd)
```

### 4.4 固定声明 + 内部自适应分块 + 多端口共享（I5）

```python
# 握手: metadata.action_chunk_size = 8（以官方允许的最小稳定值为准）
# 模型内部规划 H = 32；原始规划只在需要时重算
class SharedScheduler:
    def __init__(self, policy, n_ports):
        self.cache = {p: deque() for p in n_ports}
        self.phase = {p: 0 for p in n_ports}

    def handle(self, port, obs):
        # 判定是否必须新鲜规划：阶段切换 / 接触异常 / 人为干扰 / 缓存耗尽
        need_fresh = (phase_switched(port, obs) or contact_anomaly(obs)
                      or obs_delta(obs, last_obs[port]) > delta_thresh
                      or len(self.cache[port]) == 0)

        if need_fresh:
            # 高优先级端口进入快速通道；普通端口可合批共享一次前向
            plan32 = policy_forward_batched(obs, priority=is_contact(port))
            self.cache[port] = deque(plan32)
        out = [self.cache[port].popleft() for _ in range(CHUNK_DECLARED)]
        last_obs[port] = obs
        return out

# 客户端：4-tap 平滑只在执行层（[0.4,0.3,0.2,0.1] + IK 变化惩罚），
# 记录 p50/p95 延迟、动作反转率、异常动作比例；缓存续用不得跨危险阶段。
```

## 5. 实验设计与门禁

### 5.1 阶段 0：离线审计（2–3 天，无需 GPU）

| 编号 | 内容 | 产出 | 通过标准 |
|---|---|---|---|
| E0-1 | 32 仓库 gripper 命令/开度/速度分布、左右侧差异、闭爪比例、方向反转 | 独立复现 found34 的 10/6/9 审计；校准统计表 | 脚本可复现；所有 32 任务有分布报告 |
| E0-2 | 阶段切分候选 + 统一本体，抽检 500–1,000 episodes | 边界 F1、每任务阶段覆盖、退化率 | 无任务退化为单段；低置信样本有标记 |
| E0-3 | 归一化/键名/相机映射审计（API 键 vs 数据集键） | 映射检查表 | 所有观测/动作键与形状对齐 |

### 5.2 阶段 1：离线/仿真机制验证（1–2 周）

- **H1（提示/阶段）**：同底座同数据，whole-task prompt vs subtask prompt vs I1（phase embedding + 辅助头）；指标为动作误差、阶段切换准确率、仿真/离线任务进度。*门禁：I1 不低于 subtask prompt，且阶段切换准确率提升；若 whole-task 与 subtask 无差异，先查底座/数据而不是硬推 I1。*
- **H2（内置头 vs orchestrator）**：离线/服务延迟与选择准确率对比；*门禁：端到端 p95 延迟降 ≥30%，子任务选择准确率下降 ≤5 pt，步骤分不降。*
- **H3（Calib-Canvas）**：仿真注入 FOV ±30%、安装角 ±10°、背景/光照/干扰物；baseline vs 普通增强 vs Calib-Canvas；*门禁：扰动下成功率降幅从 >50% 降到 <20%（至少相对基线减半）。*
- **H4（I3）**：离线回放与仿真接触任务；*门禁：未闭爪/空抓错误率 −50%，细活步骤分 +3。*
- **I5 负载测试**：N=8 端口并发 mock/本地模型，*门禁：p95 延迟 −30%，无超时率上升，动作反转率不恶化。*
- **I4/I6/I7**：仅在子集任务上做小型消融（同算力、同数据、背景/时间打乱对照），不达标不进入真机。

### 5.3 阶段 2：真机与官方评测（2–4 周，按开放 slot 预约）

- 优先用官方 debug slot 在 T06 ColorArrangement（已知子目标 30/30/40）跑修复前后对照；再选 2–3 个细活/长程任务（如 PlugInEthernet、SyringeWaterTransfer、FoldTowel，按可用 slot）。
- 真机实验遵循**配对/交叉设计**：同一时段、同一场景/任务状态集，A/B 交替，记录每次 episode 的成功/步骤分/耗时/失败类型。
- 样本量：TabTabTab 报告 17% 场景翻转率、100 episodes 下可置信差异约 12 个百分点；官方每任务 10 次 × 32 = 320 episodes 仍有明显噪声。*因此小样本只做方向性判断，不做超额宣称；主预测在官方全量或明确 CI 下报告。*
- 日志字段：任务、场景种子/扰动类型、阶段序列、每步延迟、动作反转率、夹爪命令/宽度、失败分类（未闭爪/空抓/卡死/滑脱/错位/未插入/超时/其他）、步骤分。
- 停止/回退：任何包装层若导致 p95 延迟恶化、误触发接触、或步骤分下降 >2，立即回退到上一稳定版本；现场夹爪硬件卡死需人工介入，不做“伪成功”。

## 6. 资源、许可与时间表

| 项目 | 需求 | 说明/注意事项 |
|---|---|---|
| 数据 | 官方 HF 32 仓库（~811 GB）+ 视频解码/缓存 | 需确认可用的存储与下载带宽；数据许可/使用条款以官方为准（未核对完，开工前确认） |
| 计算（离线） | I3/E0：CPU；I1：1–2×H20 96GB / A100 80GB 做 LoRA/adapter；I2：1 GPU；I4/I6 训练需多卡 | TabTabTab 全量 128k steps ≈ 8×H20 21 天；我们优先 adapter/子集；I6 多周仅第二阶段 |
| 推理部署 | 目标 ≤1–2 GPU/机器人（I1 内置阶段头替代 9B orchestrator）；多端口共享进一步降耗 | TabTabTab 实测 2×H20 策略 + 1×H20 orchestrator/机器人；官方 N 台并行需按 N×端口部署验证 |
| 标定/仿真 | `unitree_sim_isaaclab` + `uni_calib` 标定文件；可选自有 G1 | 仿真仅作机制验证，TabTabTab 已提示 sim replay 真机不迁移；真机需预约官方 slot/自有设备 |
| 底座许可 | MolmoAct 2 / WALL-OSS-1.0 / FLUX 3 Action / UnifoLM-VLA-0 / DreamZero 等 | **逐一核对许可证与商用/比赛提交条款；本表不做许可结论**；FLUX 3 Action 文档/API 条款需特别确认 |
| 人员与时间 | 72 h：E0 + I3 + I1 基线复现；2–3 周：I1/I5 真机验证；4–6 周：I2/I4/I7 | 每阶段设门禁，避免在 P2 上耗尽 72 h/首轮时间 |

## 7. 风险登记与已修剪想法

### 7.1 关键风险

| 风险 | 影响 | 应对 |
|---|---|---|
| 榜单数字来自搜索索引，非官方实时 DOM；规则文档未直读 | 目标/口径偏差 | 用官方实时页/README/规则再核对；实验统一记录平均成功率与步骤分 |
| API 不暴露评测标定参数 | I2/I7 在线几何不可直接用绝对真值 | 先仿真验证；真机只用相对深度/自标定残差+置信度门控；失败回退增强/接触状态机 |
| 接口字段/相机键名、动作维度/模式差异 | 策略全 0 或偶发崩溃 | E0-3 做键名/形状/左右/通道审计；按 README 用官方 `run_client.py` 验证；不发送未验证字段 |
| 远程 API 延迟波动、8 机并发、180 s 墙钟 | 开环/超时/动作异常 | I5 固定声明+缓存重规划+多端口调度；记录 p95 延迟和超时；安全回退 |
| 单模型约束 | 逐任务调参可能违规/无效 | 统一权重+统一阶段本体；只用跨任务统计算法；不做任务专属模型 |
| 数据/任务不均衡 | 长尾任务退化 | 按任务 sqrt 采样（TabTabTab 配方）；阶段均衡；抽检 32 任务全覆盖 |
| 仿真到真机不迁移 | 仿真收益落空 | 仿真只做机制筛选；早期预约真机 slot；以真机/官方为准 |
| 夹爪硬件卡死/现场故障 | 假失败/数据污染 | I3 检测+告警+重试；必要时人工/官方排查；记录原始数据用于复盘 |
| 自动阶段标签噪声/边界与官方步骤分不一致 | I1 收益打折 | 事件锚点+VLM/人工抽检+置信度过滤；保留连续 progress 回归；按官方子目标对齐 |
| 过拟合小样本 | 错误结论 | 预注册指标/门禁；配对实验；报告 CI；100 eps ≈ 12 pt 差异需谨慎 |

### 7.2 修剪/暂停（避免重蹈前序跑题）

- **删除**前序 DIM-MW / Geo-Flex-GNN（多机器人意图协同、软组织/几何 GNN）：无 UniBot 赛事依据、无对应数据/接口。
- **不做**从零训练 14B WAM / 大规模 native pretraining：算力/周期不匹配，放到 I6 子集辅助损失之外不启动。
- **不做** 9B LLM 进 30 Hz 主循环：TabTabTab 已验证思考时间会吃掉 180 s；LLM 仅离线做阶段标注/本体/低频兜底。
- **不做**纯 sim 数据混训作为主提升：TabTabTab 实测 sim 提升未迁移真机。
- **不做**固定 32 步开环 chunk：不响应人为干扰/阶段切换；由 I5 的固定声明+内部重规划替代。
- **不做**依赖现场标定板/假设评测机参数已知：选手只能拿 API 观测；I2 用增强+自标定残差，I7 用相对几何。
- **降级**“排行榜名次/底座名字等于方案细节”的推断：MolmoAct/WALLOSS/DreamZero 是公开模型线索，官方未公布其提交方案；只作为选型参考。

## 8. 本轮押注（一句话）

**本轮最值得押注的是 I1 Phase-Integrated Policy——用可自动生成的阶段/接触语料，把 32 任务下“whole-task 0/100 vs subtask 31/100”的提示坍缩与“17%→90%”的阶段切换瓶颈，做成单一策略内置的 phase/progress/contact 头（不用 9B orchestrator 占延迟与 GPU），并用 I3 的夹爪量纲校准与接触状态机兜底步骤分；在 180 秒、单模型与未知相机标定的约束下，这是最直接、最可验证、最可能同时抬高成功率与步骤分的结构性押注。**
<!-- ARTIFACT:END -->
