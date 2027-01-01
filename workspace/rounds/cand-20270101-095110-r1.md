# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 22 轮（新循环第 2 轮；灵感词：同步定位与建图 / 语义分割 / 云端协同）

> 检索日期：**2027-01-01**（UTC，对 R21 全部来源同日复查 + 新增技术来源）。说明：本提示自称"第 1 轮"，但状态文件显示上一轮已完成 R21（新循环第 1 轮，灵感词：语音合成 / 多轮对话 / 记忆检索）；按循环规则"每轮迭代优先深化与修剪清单"，本轮按 **R22（总第 22 轮 / 新循环第 2 轮）**处理，继承 C59–C62 与 P140–P146 / H32–H39 编号。用户所指已再次核实为**宇树科技 UniBot 世界挑战赛**（unibot.unitree.com）。
>
> **本轮新增来源**：[S11] SAM 2（https://github.com/facebookresearch/sam2 ，SAM 2.1 checkpoints：tiny 38.9M/91.2FPS、small 46M/84.8FPS、b+ 80.8M/64.1FPS、large 224.4M/39.5FPS，均 A100 实测；流式记忆视频跟踪 + `vos_optimized` 编译加速）；[S12] Grounded-SAM-2（https://github.com/IDEA-Research/Grounded-SAM-2 ，Grounding DINO / Florence-2 / DINO-X + SAM2 文本提示定位与跟踪；GD1.5/1.6 与 DINO-X 为**云 API**，评测期禁外网故弃用，本地 Grounding DINO 权重可用）；[S13] CoTracker3（https://github.com/facebookresearch/co-tracker ，在线模式，RoboTAP δavg^vis 78.8）；[S14] FoundationPose（https://github.com/NVlabs/FoundationPose ，CVPR 2024 Highlight，新物体 6D 位姿估计与跟踪，model-free 仅需少量参考图）；[S15] RAFT-Stereo（https://github.com/princeton-vl/RAFT-Stereo ，3DV 2021，realtime 模型与 Middlebury in-the-wild 权重，视差→深度需内参+基线）；[S16] 官方数据集卡片 `unitreerobotics/G1_Dex1_HangCup`（https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup ，**`head_stereo_left / head_stereo_right` 明确标注为「Head stereo cameras (rectified)」**；数据另含 `state_d435` 头部相机位姿、torso 系 EE 位姿、`recomputed_ee_valid`；Dex1 夹爪范围 5.5–0.0 开→合；HangCup 1.04k episodes / 194,564 rows / 8.8 GB）。[S6] TabTabTab 博客本轮直抓超时（返回空壳），内容以 R21 快照（2026-12-18 发表，自报 31.6%/52.1）为准；[S10] 飞书规则文档（EN ZNHIdaGx0oPOlBxNVxkcswqqnnh / CN Uz7OdFBcDoqP1dxgH62cHW1CnMh，两链接本轮均尝试，直抓仍失败），合规细则维持"待官方规则确认"。

## 0. 一句话判断

**R21 的主押注 RAEM 能否兑现，取决于两块缺失的地基：感知（对象在哪、握没握住、动没动、完成了没有）与延迟（1 s/步、180 s、8 路并发）。本轮三个灵感词恰好各补一块：语义分割 → C63 对象级立体场景建图（OSS，主押注）——新核实的"校正立体像对"让表坐标系度量 3D 对象地图无需深度传感器即可成立 [S16,S15]；同步定位与建图 → 只取最小子集（双目测距 + 表锚定 + 相机-本体自标定 + 干扰后重定位），并入 C63/C64；云端协同 → C65 云-边推测执行服务（CES，主攻）——把感知/检索/编排的延迟藏进机器人执行 chunk 的时间窗。C64 场景图谓词验证（PVS）把 R21 的完成判定从"看画面变化"升级为"查后置条件"。C59 TTSA 按预注册线归档，C61/C60/C62 全部保留并升级 v2。**

## 1.1 事实校准（本轮复查 + 新发现）

### A. 赛事骨架复查（与 R21 一致，无实质变化）

- 官网/榜单/运行记录页 2027-01-01 复查仍为 **Coming Soon** [S1,S3]；挑战赛页维持 32 任务 / 32,000 episodes / 169 h，成功率先、步骤分次的综合排序 [S1,S2]；官方提交工作流 7 步：注册→登录→提交模型→提交测试→本地部署为 observation→action API→评测系统自动连接→计分与排名**实时反映到榜单** [S2]（最后一点强化了 C65 的可用性/监控要求）。
- 接口 [S4] 与 R21 记录一致，本轮精读补充三个此前未强调、但直接改变设计的细节：
  1. **`obs_delta_indices` 的键决定传输哪些观测，值可声明负偏移时间堆叠**（如 `[-10,-5,-2,0]`，不足帧用首帧补齐，列表严格递增、仅 ≤0）——**评测器免费提供时序历史**，C63/C64 的运动证据与 C65 的带宽预算都应利用；
  2. **`image_resize` 由评测端先缩放再发送**（`cv2.resize`）——高位相机可 240×320 省一半带宽/解码，腕相机保原始分辨率；
  3. **§6 明确记录每步响应延迟及其波动、返回动作的统计规律性，可能与成绩一同发布**——延迟与动作规律性是一等记录项。
- 官方 README 明示两端口方案：每端口独立进程（最稳）或共享后端（须自行实现并发调度 + 端口间状态隔离）；token 在 metadata 握手与每次 `meta.token` 双重校验 [S4]。
- 数据 [S5,S7,S16]：32 个 repo、33,276 episodes / 约 811 GB / 18,282,246 帧 / 30 fps / 640×480 / LeRobot v3 / AV1 / Apache 2.0，repo 更新 2026-10-14 [S5,S7]；**关键新事实：数据卡片明确 `head_stereo_left/right` 为校正立体像对，数据含 `state_d435`（头部相机位姿）、torso 系 EE 位姿** [S16]——评测观测虽只暴露 4 路 RGB+本体 [S4]，但**服务端可从 cam_left_high/cam_right_high 双目恢复深度**。
- 官方 HF 账号下存在 `UnifoLM_G1_Dex1_DiverseManip` 等同本体（G1+Dex1）开放数据集 [S5 页面侧栏]——M_demo/训练数据扩充候选，**是否允许使用赛事外数据待 [S10] 确认**，列为条件性创新点 C66。

### B. 头部瓶颈的再定位（R21 四个可攻击面的感知根源）

TabTabTab 子任务选择 93.7%、及时切换 90%、夹爪故障靠人盯直播发现、换相机/道具即显著掉点 [S6 快照]；开源侧阶段百分位切分、10/32 任务抓取监督器未触发 [S8]。两个公开方案的共同缺失层：**没有"对象在哪、什么状态"的对象级中间表示**——VLM 直接看帧发 prompt，WAM 直接看帧出动作。R21 的 RAEM 依赖"相对几何键"，但未指明可靠几何从何而来；本轮校正立体像对补上这一环。

### C. 灵感词技术现状（全部开放权重，无需自训感知模型）

- 分割/跟踪：SAM 2.1（tiny 91 FPS、b+ 64 FPS @A100，流式记忆视频跟踪）[S11]；Grounded-SAM-2 文本提示"定位+分割+跟踪"，**本地 Grounding DINO 权重可用（GD1.5/DINO-X 云 API 弃用）** [S12]；CoTracker3 在线点跟踪，RoboTAP 78.8 [S13]。
- 几何：校正立体像对视差→深度只需内参+基线 [S16,S15]；RAFT-Stereo realtime / Middlebury 权重 [S15]；FoundationPose 新物体 6D 位姿可作可选精化 [S14]。
- **修剪判定（SLAM 词）**：全量度量 SLAM（DROID/ORB 类）在"固定双高位相机 + 桌面窄场景 + 无深度输入 + 180 s"下 ROI 低——只取最小子集：**双目测距 + 表锚定坐标 + 相机-本体自标定 + 重定位=对象重检测与场景图 diff**；不建全局位姿图、不做回环。
- **修剪判定（云端协同词）**：头部已是"云端部署 + 远端评测"，普通云部署无创新——收窄为"执行期推测计算 + 分层降级 + 同区域多可用区容错"。

## 1.2 三个灵感词的映射（一个主押注、一个主攻、两个升级、一个归档、一个条件新增）

- **语义分割 → C63 OSS（主押注）**：Grounded-SAM-2（文本提示=任务语言名词+通用物品词表）+ SAM2 流式跟踪（两路高位相机各一）+ 双目深度 → 每回合 2 Hz 的对象级场景图（表坐标 3D 质心、尺寸估计、状态机 idle/held/moved/lost）。它是 RAEM v2 的几何键源、M_ep 的数据源、C64 的谓词求值基板。
- **同步定位与建图 → 并入 C63/C64（最小子集）**：深度+mask→3D；`state_d435`/数据监督 + 在线握持事件 Umeyama 自标定 → 相机-本体外参；moved/lost → `REOBSERVE`/重定位。
- **云端协同 → C65 CES（主攻）**：执行期推测计算（感知刷新/记忆候选/编排草案/下一段动作预生成填满 chunk 执行窗）+ 分层降级（Edge gateway / Brain / Policy / Perception 四层独立超时回退）+ 同区域多可用区与评测日 runbook（对照头部夹爪事件的开合自检探针）。
- **升级**：C61 RAEM v2（对象中心键 + 表坐标相对 3D 几何）、C60 TTD v2（VERIFY=C64 谓词×判别头仲裁）、C62 BATS 并入 C65。
- **归档**：C59 TTSA（脚本保留、资源释放给 C63/C64；预注册淘汰线保留复活通道）。
- **条件新增**：C66 跨数据集记忆扩充（DiverseManip 等，仅当 [S10] 确认允许）。

## 1.3 创新点清单（摘要，完整规格见产物区）

### C63 OSS 对象级立体场景建图（主押注）
- **动机**：公开头部/开源方案均无对象级中间表示 [S6,S8]；RAEM 的几何键、M_ep 的对象持久化、VERIFY 的后置条件全部缺这一层；五轴泛化中的干扰物/未见物品/人为干扰本质是对象实例问题；**新核实的校正立体像对使表坐标 3D 无需深度传感器** [S16]。
- **差异**：不加参数、加感知——异步感知服务输出"场景图"而非检测框；相对 R21 的"EE 相对统计键"升级为度量 3D 对象几何；头部方案完全未占用此增量。
- **可行性**：高。SAM2.1 FPS 预算成立 [S11]；Grounding DINO 本地权重 [S12]；RAFT-Stereo/SGBM 双目路径 [S15]；标定三通道：数据 `state_d435` 监督、同型号评测台先验、在线握持事件自标定兜底。
- **资源**：感知 lane 1–2×H20（8 路共享、2 Hz）；离线批分割 1–2 GPU 周；无标注需求。
- **步骤**：离线管线（32 repo→关键帧→Grounded-SAM-2→对象轨迹库→RAEM v2 键）→ 标定三通道 → 在线 2 Hz 场景图 → 接入 RAEM/TTD → 五轴分层评测。
- **风险**：透明/反光物体（杯子是 32 任务主角之一）双目失败→mask 质心+桌面平面先验兜底；评测台外参域差→谓词只用相对量+自标定；感知 lane 故障→降级 R21 全图特征键。

### C64 PVS 场景图谓词验证
- **动机**：完成判定是头部最大公开误差源（90% 及时切换、曾干等 >1 min）[S6]；"后置条件满足了吗"是逻辑问题而非像素问题。
- **差异**：VERIFY 从特征差分升级为谓词求值（held/in_region/on/released/moved/lost/aligned/empty/contact/stable 10 个），判别头保留为并联第二通道仲裁；谓词正负样本从 33k 演示自动挖掘；子任务→谓词映射按子任务词汇条件化、不按任务 ID 特判。
- **可行性/资源/步骤/风险**：高；无新模型；FoldTowel 等连续形变任务谓词覆盖不足→双通道仲裁+"uncertain 多验一次"；阈值校准用留出演示。

### C65 CES 云-边推测执行服务（主攻）
- **动机**：1 s/步 × 180 s × 8 路并发、agentic LLM 因慢被弃 [S6]；官方记录延迟/规律性 [S4 §6]；R21 BATS 只有静态缓存。
- **差异**：执行期推测计算（草案四件套：场景图刷新+记忆候选+编排决策+下一段动作）把 P99 从 ~1 s 压向 ~100–200 ms；分层降级与评测日 runbook 直接对冲头部遇到的真机故障与复现域差 [S6]。
- **可行性/资源/步骤/风险**：高（纯系统工程）；24×H20 量级与头部一致 [S6]；推测深度=1、失效条件绑定 C63 的 moved/lost，防止把过期草案喂给干扰后的场景。

### C61 RAEM v2 / C60 TTD v2 / C66（条件）
- RAEM v2：键=(语言, 对象中心外观原型, 表坐标相对 3D 几何)，值加对象级前后条件；M_fail 加谓词冲突模式；门控共形校准不变。
- TTD v2：VERIFY=C64 双通道仲裁；REOBSERVE 绑定 moved/lost；REPAIR 绑定 M_fail。
- C66：DiverseManip 等同本体数据扩充 M_demo/训练集——**仅当 [S10] 确认允许**。

## 1.4 继承与修剪账本（R21→R22）

| R21 资产 | R22 处置 | 理由 |
|---|---|---|
| C61 RAEM（主押注） | **保留并升级 v2**（对象中心键 / 表坐标 3D 几何） | 原设计缺感知地基；校正立体像对新事实直接强化它 [S16] |
| C60 TTD（主攻） | **保留**，VERIFY 升级为 C64 谓词仲裁 | 完成判定误差是头部公开瓶颈 [S6] |
| C62 BATS | **并入 C65 CES**（推测执行 + 分层降级 + runbook） | 静态缓存不够；官方 §6 把延迟当一等记录项 [S4] |
| C59 TTSA（辅助） | **归档**（脚本保留，资源转投 C63/C64） | 接口无音频 [S4]；预注册线保留复活通道，但不再占用工程资源 |
| B0–B4 基线阶梯 / P140–P146 / H32–H39 | **继续有效**（B5 为新增顶层） | 既有实验设计跨轮可复用 |
| R20→R21 遗留（B4-lite 蒸馏、五轴验证集、共形校准、SBOM/审计、统计功效纪律） | **保留** | 合规与统计纪律跨轮有效 |

## 1.5 形式化速写（完整见产物区 §6）

- 双目：$Z(u,v)=f_x b/d(u,v)$；$P^b=R_{cb}P^c+t_{cb}$；$T_{cb}$ 由握持事件对应集 $\{(P^c_{grip,k},p^{EE}_k)\}$ 的 Umeyama 估计并 EMA 更新。
- 场景图：$\mathcal S_t=\{o_i=(e_i,c_i,x_i^b,s_i)\}$，$s_i\in\{idle,held(h),moved,lost\}$；谓词 $\phi_j(\mathcal S_t,\text{prop}_t)\in\{0,1,?\}$；done ⇔ $\bigwedge_j[\phi_j=1]\wedge D_{vis}\ge\tau_d$（$D_{vis}$ 为判别头通道），冲突→`REOBSERVE/REPAIR`。
- 推测执行：请求时刻 $t_k$ 的草案 $D_k=(\mathcal S_{k+1},M_{k+1},z_{k+1},A_{k+1})$ 在执行窗 $[t_k,t_k+T_{exec}]$ 内并行生成；$t_{k+1}$ 到达时若 $age(D_k)\le\epsilon$ 且无失效事件 $\mathcal V$（moved/lost/谓词冲突/守卫拦截/视觉大变化）则 ≤50 ms 返回，否则全量重算。
- 目标不变：$\max \mathbb E[\mathbf 1\{\text{succ}\le180s\}+\lambda_{step}\cdot progress]$，硬约束为延迟护栏与单模型合规。

## 2. 当前最大风险（一句话）

**OSS 的双目深度与分割在"透明杯/反光容器/未见物品"上可能系统性失败，而杯子恰是数据集主角（HangCup/StoreCups/StackBowls）；若在线自标定也因握持可见性差而漂移，C63 会把错误几何喂给 RAEM v2 与谓词验证——因此 W1–W2 的第一件事是在 32 个任务的原生数据上量测"双目+分割"的失败率分布，失败率超阈值的对象类必须先有 mask+平面先验兜底方案，再谈上线。**

## 3. 本轮结束语

**当前最值得押注的创新点是 C63 对象级立体场景建图（OSS）+ C64 谓词验证（PVS）：用官方数据里现成的校正立体像对和开放权重分割/跟踪，把"对象在哪、握没握住、动没动"变成 2 Hz 的表坐标场景图——它同时是 RAEM v2 的几何键源、M_ep 的对象持久化源和完成判定的谓词基板，全部服务端实现、零接口改动，正面补上公开头部方案完全缺失的感知层。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
> **来源表（检索 2027-01-01 UTC，本轮全部复核）**：[S1] https://unibot.unitree.com/ ；[S2] https://unibot.unitree.com/challenges.html （新增中文参赛手册链接 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文版 ZNHIdaGx0oPOlBxNVxkcswqqnnh，两文档直抓均失败，细则待确认）；[S3] https://unibot.unitree.com/leaderboard.html 与 https://unibot.unitree.com/runs.html （均仍"Coming Soon"）；[S4] https://github.com/unitreerobotics/unibot_submission ；[S5] https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 repo，repo 更新 2026-10-14；同账号存在 UnifoLM_G1_Dex1_DiverseManip 等同本体数据）；[S6] https://tabtabtab.ai/blog/unibot-challenge （本轮直抓超时，以 R21 快照为准：2026-12-18 发表，自报 31.6% 成功率 / 52.1 步骤分）；[S7] https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge （33,276 episodes / 811 GB / 18,282,246 帧 / "rectified head stereo pair and two wrist cameras"）；[S8] https://github.com/palontologist/unibot-muscle-memory ；[S9] https://github.com/unitreerobotics/unifolm-vla ；[S10] 飞书规则（EN/CN，直抓失败）；[S11] https://github.com/facebookresearch/sam2 ；[S12] https://github.com/IDEA-Research/Grounded-SAM-2 ；[S13] https://github.com/facebookresearch/co-tracker ；[S14] https://github.com/NVlabs/FoundationPose ；[S15] https://github.com/princeton-vl/RAFT-Stereo ；[S16] https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup 。官方榜单未发布，31.6% 仅作公开团队自报参照。

# 产物区 · R22（总第 22 轮 / 新循环第 2 轮）— OSS · PVS · CES（继承 RAEM v2 / TTD v2 / BATS→CES / TTSA 归档）

**主题**：为 R21 的"可检索、可验证、可多轮推进"测试时闭环补上两块地基——**感知地基**（C63 对象级立体场景建图 OSS + C64 场景图谓词验证 PVS）与**延迟地基**（C65 云-边推测执行服务 CES），使 RAEM v2 与 TTD v2 从设计变成可落地系统。全部改动在服务端，零接口改动。

---

## 0. 本轮联网核查记录（2027-01-01）

| 来源 | 核查结果 | 对设计的影响 |
|---|---|---|
| [S1] 首页 | 复查通过；榜单条目仍"即将发布" | 头部参照维持 TabTabTab 自报口径（R21 快照） |
| [S2] challenges | 复查通过；**新增中文参赛手册链接**；提交工作流 7 步、评测系统自动连接、榜单实时更新 | C65 的可用性/监控/runbook 要求 |
| [S3] leaderboard/runs | 仍 Coming Soon | 无官方数字可引 |
| [S4] unibot_submission | 复查通过；补充 5 个接口细节（§1） | obs 时间堆叠、image_resize、延迟记录→C63/C65 设计 |
| [S5] HF collection | 复查通过；32 repo；**同账号存在 UnifoLM_G1_Dex1_DiverseManip 等同本体数据** | C66 条件创新点（合规待确认） |
| [S6] TabTabTab | 本轮直抓超时（空壳）；以 R21 快照为准 | 头部数字口径不变（31.6%/52.1，自报） |
| [S7] KineticBlocks | 复查通过；18.28M 帧；**"rectified head stereo pair and two wrist cameras"** | C63 立体深度路线的直接依据 |
| [S16] HangCup 卡片 | **`head_stereo_left/right` = Head stereo cameras (rectified)**；`state_d435`、torso 系 EE、Dex1 5.5–0.0 开→合；HangCup 1.04k episodes/8.8 GB | C63 标定与深度转换依据；夹爪归一化细节 |
| [S11]–[S15] | SAM2.1 / Grounded-SAM-2 / CoTracker3 / FoundationPose / RAFT-Stereo 复查通过 | C63 组件选型（本地权重；GD1.5/DINO-X 云 API 弃用） |
| [S10] 飞书规则 | EN/CN 两链接直抓均失败（空页/广告像素） | 合规条款仍"待确认"，沿用 R21 保守合规 |

## 1. 接口精读补充（在 R21 §1.1 之上）

1. **obs 传输子集与时间堆叠**：`obs_delta_indices` 的键决定传输哪些观测（只声明需要的键），值可声明负偏移时间堆叠（不足帧首帧补齐）。→ C63 场景图用 `[0]` 实时帧 + 可选 `[-2,0]` 双帧差分做运动证据；C65 用它控制带宽。
2. **image_resize 评测端先缩放**：高位相机 240×320（双目深度在该分辨率计算后取对象级统计，无需全分辨率稠密图），腕相机保 480×640。
3. **§6 交互质量条款**：官方记录每步响应延迟/波动与动作统计规律性，可能随成绩发布。→ CES 给每步打 `latency_tag ∈ {speculative_hit, cached, full_recompute, deadline_miss}`，动作离群率入日志（对接 R21 的 4 守卫）。
4. **端口两方案**：每端口独立进程（最稳，N 份模型贵）vs 共享后端（须自行处理并发与状态隔离）。→ CES 采用**共享推理后端 + 每端口独立 Edge gateway 进程**（R21 会话隔离设计保留）。
5. **token 双重校验**（metadata 握手 + 每步 `meta.token`）；Dex1 夹爪范围 5.5–0.0（开→合）[S16] 用于动作守卫的夹爪合法性检查。

## 2. R21→R22 继承与修剪账本

| R21 资产 | R22 处置 | 具体动作 |
|---|---|---|
| C61 RAEM（主押注） | **升级 v2** | 键升级为对象中心（§4.1）；离线索引重建基于新感知管线 |
| C60 TTD（主攻） | **升级 v2** | VERIFY 换为 C64 谓词×判别头仲裁；REOBSERVE 绑定 moved/lost |
| C62 BATS | **并入 C65 CES** | 4 守卫保留；新增推测执行协议与分层降级（§5） |
| C59 TTSA | **归档** | 脚本/数据移出主线，资源转投 C63/C64；W6 消融线保留（P153） |
| B0–B4 / P140–P146 / H32–H39 | **继续有效** | B5 为新增顶层（§7.1）；旧命题在对应层级复验 |
| R21 共形校准 / 五轴验证集 / SBOM / 功效纪律 | **保留** | 跨轮复用 |

## 3. C63 OSS：对象级立体场景建图（主押注）

### 3.1 组件与数据流

```
cam_left_high (240×320) ─┐
                         ├─ 立体匹配（SGBM 起步 → RAFT-Stereo realtime [S15]）
cam_right_high (240×320)─┘        → 视差 d(u,v) → Z = f_x·b / d
                                        │
Grounding DINO（本地权重 [S12]，文本提示=任务名词+通用物品词表）
                                        │
SAM2 流式跟踪（两路高位相机各一，tiny/b+，vos_optimized [S11]）
                                        │
对象 mask 质心 → 相机系 3D → [T_cb 自标定] → 基座/表坐标 3D
                                        │
状态机：idle / held(h) / moved(Δ>τ_m) / lost(>k 帧) → 场景图 S_t（2 Hz）
                                        │
        ┌───────────────────────────────┼───────────────────────────┐
        ▼                               ▼                           ▼
  RAEM v2 几何键                 C64 谓词求值（§4）           M_ep 对象持久化/干扰事件
```

### 3.2 标定三通道（按优先级回退）

| 通道 | 来源 | 说明 |
|---|---|---|
| T1 数据监督 | 数据含 `state_d435`（头部相机位姿）与 torso/base 系 EE [S16] | 从 33k 演示回归 D435↔base 外参先验；同型号评测台适用性待 W2 验证 |
| T2 在线自标定（主路线） | 握持事件提供 3D-3D 对应：夹爪闭合且对象随动的帧，mask 质心 3D ↔ EE 位姿 + TCP 偏移 | Umeyama/加权 Kabsch 估计 `T_cb`，EMA 更新；每 episode 前 N 秒至少一次握持事件；开机探针动作可作为补充 |
| T3 静态先验 | G1 官方头模组安装位姿（若官方公开）/ 评测台同型号假设 | 兜底；谓词一律用相对量，降低 T3 误差影响 |

一致性检查（在线）：held 状态下 predicted 3D 与 EE-TCP 差值超阈 → 该 episode 几何置信降权，RAEM 几何项权重同步下调（防 R11 域差放大）。

### 3.3 在线规格与延迟预算

- 频率：场景图 2 Hz；SAM2 tiny（91 FPS @A100 [S11]，H20 按 ~30–50 FPS 折算）单路 640×480→240×320；双目 realtime RAFT-Stereo 或 SGBM（240×320 CPU 可行）。
- **全部在执行窗异步运行（§5.2），对 `get_action` 关键路径零侵入**；感知 lane 1–2×H20 服务 8 路共享。
- 失败语义：深度无效（遮挡/透明）→ 对象 3D 置 `?`，谓词退化为 2D 质心 + 桌面平面（RANSAC）反投影 + 腕相机近距离 mask；跟踪丢失 >k 帧 → `lost` → TTD `REOBSERVE`。

### 3.4 离线数据管线（喂 RAEM v2 与谓词挖掘）

1. 32 repo → AV1 解码关键帧（每 episode 8–16 帧，含动作前/中/后）→ Grounded-SAM-2 → 对象实例 mask/类别/轨迹（`objects.parquet`）。
2. 双目深度 → 对象表坐标 3D 轨迹（用 T1 外参先验）→ 子任务边界（R21 变点管线）前后窗口的场景图快照 → 谓词正负样本（`predicates.parquet`）。
3. RAEM v2 键值库：键=(语言嵌入, 对象中心外观原型, 表坐标相对 3D 几何)，值=(相对动作片段, 前后条件, 阶段/结果, provenance)；HNSW 索引；按 episode 分组划分 train/calib/test（沿用 R21 纪律）。
4. 存储预算：特征/索引 10–30 GB（R21 量级不变）；离线算力 1–2 GPU 周（8 卡可并行）。

### 3.5 风险与早期证伪（W1–W2 前哨实验）

| 风险 | 前哨实验 | 兜底 |
|---|---|---|
| 透明/反光物体双目失败 | 在 HangCup/StoreCups/StackBowls/PlugCharger 原生数据上量测深度有效率与 mask IoU（P152） | mask 质心 2D + 桌面平面反投影；腕相机近距离 mask；失败类对象禁用 3D 谓词 |
| 评测台外参域差（头部已报复现失败 [S6 快照]） | T2 自标定留出集精度（P149） | 相对量-only 谓词；几何置信降权 |
| 感知 lane 故障 | 故障注入（§5.4） | 降级 R21 全图特征键（B2 路径保留） |

## 4. C64 PVS：谓词验证（并入 TTD v2）

### 4.1 谓词库 v0（10 个）

| 谓词 | 定义（场景图 + 本体） | 典型子任务 |
|---|---|---|
| `held(x,h)` | x 状态=held(h) ∧ 夹爪 h 开度 < τ_c（对照 5.5–0.0 量程 [S16]） | grasp |
| `released(x)` | x 状态 held→idle ∧ 夹爪开度 > τ_o | place/insert 尾段 |
| `in_region(x,R)` | x 3D 质心 ∈ R（R 来自指令解析/演示统计） | place |
| `on(x,y)` | x 质心与 y 顶面高差 ∈ [0,τ_h] ∧ 水平距离 < τ_d | stack |
| `moved(x,Δ)` | ‖x_t − x_{t0}‖ > Δ（表坐标） | 干扰检测 |
| `lost(x)` | 跟踪丢失 > k 帧 | 重定位触发 |
| `aligned(x,axis)` | x 主轴与目标轴夹角 < τ_a | arrange/insert |
| `empty(h)` | h 未持任何对象 | 中间校验 |
| `contact(h)` | 夹爪闭合 ∧ EE 速度≈0 ∧ 对象随动 | 抓取确认（头部夹爪故障签名 [S6 快照]） |
| `stable(x)` | x 速度 < τ_v 持续 m 帧 | 放置确认 |

### 4.2 子任务→谓词映射

- LLM 从 32 任务指令 + 演示对象轨迹生成映射模板（`grasp(x)→{contact(h),held(x,h)}`；`place(x,R)→{released(x),in_region(x,R),stable(x)}`；……），约 160 条人工审核；**按子任务词汇条件化，不按任务 ID 特判**（单模型合规）。
- 正负样本：33k 演示中子任务边界（R21 变点管线）前后窗口的场景图快照自动标注；边界 F1 目标 >0.85（R21 标准）。

### 4.3 双通道仲裁

- done ⇔ 谓词全 1 ∧ 判别头置信 ≥ τ_d（R21 的特征差分判别头保留为第二通道）。
- 谓词=1 但判别头低置信 → 延迟 1 拍再验（"多看一次"，宁多验不漏做）。
- 判别头高置信但谓词冲突 → 高危 → `REPAIR/REOBSERVE`（如 `contact` 签名对应头部夹爪不跟随事件 [S6 快照]）。
- 校准目标沿用 R21 P142：假完成 <5%、真完成召回 ≥85%；FoldTowel 等连续形变任务：谓词只提供 `held/released/moved` 级粗校验，细粒度交给判别头。

## 5. C65 CES：云-边推测执行服务（主攻）

### 5.1 分层拓扑

```
评测器 ── W 个端口 ──► [Edge Gateway ×N 进程]（每端口：协议/守卫/缓存/安全保持/计时/日志）
                          │ 共享推理后端（deadline 感知批调度）
        ┌─────────────────┼──────────────────┬─────────────────┐
   [Policy lane]     [Brain lane]        [Perception lane]  [Memory lane]
   WAM/VLA 基座      TTD 编排器+PVS      C63 场景图服务      RAEM 索引(只读)+验证
   ~16×H20           ~4×H20              ~2×H20             ~2×H20
```

（总量 24×H20 量级与公开头部一致 [S6 快照]；比例可调。Edge gateway 为 CPU 进程 ×N，对应官方"共享后端须自行并发+隔离"路线 [S4]。）

### 5.2 执行期推测计算协议

- 周期：评测器按 T_a=16 步请求一次（30 fps 下 ~0.53 s）。执行窗 [t_k, t_k+T_exec] 内并行：
  1. **Perception**：最新帧 → 场景图刷新（含 moved/lost 事件）；
  2. **Memory**：预检索 RAEM 候选（键含最新场景图）；
  3. **Brain**：编排器草案 z_{k+1}（含谓词预检）；
  4. **Policy**：预生成下一段内部 32 步规划，缓存前 16 步（R21 的 32/16 技巧保留 [S6 快照]）。
- t_{k+1} 到达：新鲜度 age≤ε 且无失效事件 V（moved/lost/谓词冲突/守卫拦截/视觉大变化）→ **≤50 ms 返回草案**；否则全量重算（~1 s）。**推测深度=1**（不做链式多步推测，控制资源峰值）。
- 统计口径：每步打 `latency_tag`；干净场景 speculative_hit 率目标 >70%；干扰场景命中率下降是"被干扰导致延迟上升"的合理行为，官方 §6 记录为稳定波动而非异常毛刺（相对恒定 1 s 的基线反而更平滑）。

### 5.3 分层降级（每层独立超时，fail-closed）

| 层 | 超时 | 回退 |
|---|---|---|
| Perception | 200 ms | 用上一帧场景图 + `stale` 标记 |
| Memory | 20 ms | 跳过检索，基座裸跑 |
| Brain | 350 ms | 沿用当前子任务，跳过编排 |
| Policy | 900 ms | 缓存计划 / 零增量保持 + `deadline_miss` 标记 |
| Edge 总闸 | 1000 ms | 守卫生成的安全保持动作 |

### 5.4 评测日 runbook（对照头部夹爪事件 [S6 快照]）

- **开机自检探针**：握手后发送短序列（夹爪开→合→开），检验"指令-观测"一致性（`contact` 签名）；异常 → 该端口进入 REPAIR 优先模式并告警，不等到人工盯直播才发现。
- **per-port 仪表盘**：谓词通过率、卡死计数、P50/95/99、speculative_hit 率、动作离群率（对接官方 §6 记录项）。
- **同区域（杭州）多可用区部署**；索引与权重只读双副本；故障切换 ≤30 s；提交物依赖清单确认**评测期零外网调用**（弃用 GD1.5/DINO-X 云 API 的原因 [S12]）。

## 6. 形式化速写

- 立体与标定：$Z(u,v)=f_x b/d(u,v)$；$P^b=R_{cb}P^c+t_{cb}$；$\hat T_{cb}=\arg\min_{R,t}\sum_k\|R P^c_{grip,k}+t-p^{EE}_k-\delta_{tcp}\|^2$（Umeyama，握持事件集），EMA 更新，一致性残差触发降权。
- 场景图与谓词：$\mathcal S_t=\{o_i=(e_i,c_i,x_i^b,s_i)\}$，$s_i\in\{idle,held(h),moved,lost\}$；$\phi_j(\mathcal S_t,\text{prop}_t)\in\{0,1,?\}$；done ⇔ $\bigwedge_j[\phi_j=1]\wedge D_{vis}\ge\tau_d$；有害谓词率沿用 R21 共形校准框架（$\Pr(\text{harmful}\mid gate=1)\le\alpha_{mem}$）。
- 推测执行：$D_k=(\mathcal S_{k+1},M_{k+1},z_{k+1},A_{k+1})$，服务延迟 $L_k=\mathbf 1[\text{valid}]\cdot L_{edge}+\mathbf 1[\text{invalid}]\cdot L_{full}$；P99 目标 ≤250 ms（hit）/ ≤1 s（miss）；$\max \mathbb E[\mathbf 1\{\text{succ}\le180s\}+\lambda_{step}\cdot progress]$ 不变。
- RAEM v2 检索键：$k_i=(e^l_i, e^o_i, g_i)$，$g_i$ 为表坐标相对 3D 几何（对象-对象、对象-EE）；门控与共形校准沿用 R21。

## 7. 评测方案

### 7.1 基线阶梯（继承 R21，新增顶层）

| 级 | 配置 | 检验 |
|---|---|---|
| B0 | 开放 WAM/VLA + 2 Hz 编排（R21 复现） | 锚定公开水平 |
| B1 | + TTD v1（R21 回合状态机） | P142 系列 |
| B2 | + RAEM v1（R21 全图特征键） | P140/P141 系列 |
| B3 | B1 + RAEM v2（对象中心键 / 3D 几何） | H40 / P147 |
| B4 | B3 + PVS 谓词仲裁 | H41 / P148 |
| B5 | B4 + OSS 感知 lane + CES 推测执行（提交候选） | H42–H44 / P149–P151 |

### 7.2 新命题（P147–P153，可证伪）

- **P147（对象中心键）**：B3 相对 B2 在背景/干扰物/未见物品三轴平均成功率提升 ≥3 pp 且有害检索率不升。证伪：任一轴下降 >2 pp 或整体无差。
- **P148（谓词验证）**：B4 假完成率 <5% 且真完成召回 ≥85%，卡死比例（>20 s 无进展）较 B1 降至 <1/3。证伪：F1 无提升或卡死未降。
- **P149（自标定精度）**：T2 在线自标定的对象 3D 重投影误差中位数 <2 cm（演示数据留出集）。证伪：>4 cm 或随 episode 漂移。
- **P150（推测执行延迟）**：B5 在 8 端口压测下 speculative_hit 时 P99 ≤250 ms、deadline_miss <0.5%、成功率较 B4 不降。证伪：P99 超标或成功率下降 >1 pp。
- **P151（干扰恢复）**：moved/lost 触发 REOBSERVE→重抓的恢复成功率 ≥ 无该机制基线的 2 倍（人为干扰轴）。证伪：无差异。
- **P152（立体深度有效性）**：32 任务上双目深度有效率（有效深度像素占比 >50% 的帧比例）中位数 >80%，透明类任务（HangCup/StoreCups/StackBowls）>60%。证伪：低于阈值且兜底路径也不达 50%。
- **P153（TTSA 归档确认）**：B5 与 B5+TTSA 在干净评测释义上成功率差 |Δ|<1 pp（确认 R21 预注册淘汰）。

### 7.3 假设（H40–H45）

- H40：表坐标相对 3D 几何键比全图特征键更抗背景/位置变化。
- H41：谓词+判别头仲裁优于单一判别头或单一 LLM 自评。
- H42：执行期推测计算在不牺牲成功率的条件下大幅压尾延迟。
- H43：moved/lost 事件驱动的重观察改善人为干扰轴。
- H44：握持事件自标定在评测台域差下保持可用。
- H45：立体深度 + mask 质心的 3D 精度足以支撑放置级谓词（不需要抓取级毫米精度——抓取精度仍由策略负责）。

### 7.4 消融矩阵（在 B5 上逐项去除）

对象中心键→v1 键；谓词通道（仅判别头）；推测执行→静态缓存；moved/lost 触发；自标定→静态先验；image_resize 降采样。每项报成功率 / 步骤分 / 延迟三分量；统计功效沿用 R21（分层 bootstrap、100 episodes/arm 最小可检效应 ~12 pp、FDR）。

## 8. 里程碑（以本轮起算 10 周）

| 周 | 交付 | 退出门 |
|---|---|---|
| W1 | 离线感知管线 v0（解码→分割→双目→对象轨迹）；深度有效率/失败率报告（P152 前哨） | 透明类失败率 >40% 且兜底无效 → C63 降级为 2D+平面先验 |
| W2 | 自标定三通道实现与留出集精度（P149）；谓词库 v0 + 演示挖掘 | P149 不达标 → 静态先验 + 相对量-only 模式 |
| W3 | 在线感知 lane + Edge gateway + RAEM v2 离线评测 | 检索有害率超 α → 回退 v1 键 |
| W4 | PVS 接入 TTD v2；B3/B4 离线+回放评测 | P148 前哨不达标 → 判别头单通道 |
| W5 | CES 推测执行全链路 + 8 端口故障注入压测 | P150 不达标 → 回退静态缓存模式（R21 BATS） |
| W6 | 五轴验证集（真机/回放）A/B：B5 vs B0；TTSA 消融（P153） | 三轴劣化 → 触发 R1/R9 缓解预案；TTSA 维持归档 |
| W7 | 动作级记忆适配器（若 RAEM v2 达标）；联合调参 | — |
| W8 | 完整消融矩阵 + 合规审计（单模型/状态隔离/metadata/禁外网依赖清单） | 审计阻断项清零 |
| W9 | 冻结提交物 + 远端真机评测（若窗口允许） | — |
| W10 | 复盘与失败案例库更新 | — |

**决策门**：W1 立体失败率过高→OSS 降级 2D；W2 自标定失败→谓词只用相对量；W3 RAEM v2 不达标→回退 v1；W5 推测执行不达标→回退静态缓存；评测台域差超预期→提高在线自标定与相对量权重。

## 9. 交付产物清单（在 R21 目录上新增/修改）

1. `perception/oss/`：立体深度（SGBM/RAFT-Stereo 封装）、Grounded-SAM-2 在线服务、场景图状态机、自标定模块（Umeyama+EMA）、深度有效率监控。
2. `perception/offline/`：32 repo 批量分割/双目/对象轨迹挖掘管线（`objects.parquet`、`predicates.parquet`、键 v2 索引构建）。
3. `ttd/`（v2）：谓词库与映射表、双通道仲裁、REOBSERVE/REPAIR 绑定。
4. `raem/`（v2）：对象中心键索引、M_fail 谓词冲突模式、门控共形校准（沿用）。
5. `bats/` → `ces/`：Edge gateway、推测执行协议、deadline 批调度、4 守卫、runbook 与自检探针。
6. `eval/`：B0–B5 脚本、五轴验证集、P147–P153 预注册表、压测与故障注入。
7. `submission/`：不变 + 感知/推测组件合规声明（全服务端、无外网、单策略类；B4-lite 蒸馏备选保留）。

## 10. 风险登记 v2（在 R21 R1–R8 上更新）

| # | 风险 | 概率/影响 | 早期信号 | 缓解 |
|---|---|---|---|---|
| R9(新) | 立体/分割在透明反光未见物体上失败 | 高/高 | P152 前哨失败率 | mask+平面先验兜底；腕相机辅助；失败类禁 3D 谓词；降级 2D 模式 |
| R11(新) | 评测台外参/相机域差（头部已报复现失败 [S6 快照]） | 高/高 | P149 漂移；held 一致性残差 | 在线自标定+相对量谓词+几何置信降权 |
| R10(新) | 推测执行失效率高/资源峰值 | 中/中 | speculative_hit <50% | 深度=1、失效绑定场景图事件、批调度限流 |
| R1 | RAEM 误检索 | 中/高 | 有害率超 α | 对象键缓解但依赖 C63；保留共形门控与 v1 键回退 |
| R2 | 回合/完成判定误差 | 中/高 | 边界 F1、假完成率 | PVS 双通道直接攻击；uncertain 多验 |
| R3 | 延迟预算 | 中/高 | P99/deadline_miss | CES 分层降级直接攻击 |
| R4 | 域差（相机/道具/接触） | 高/高 | 换台掉点 | 细化为 R11；相对量优先 |
| R5/R6/R7/R8 | 合规/串扰/TTSA/统计功效 | 不变 | 沿用 R21 信号 | R7 已归档处置；其余沿用 R21 |

## 11. 本轮结论

**最值得押注：C63 OSS + C64 PVS（感知地基与谓词验证），由 C65 CES 保证延迟合规——三者共同把 R21 的 RAEM/TTD 从"设计"变成"可落地系统"。若只能做一件事：先在 32 任务原生数据上量测双目+分割的失败率分布并打通自标定（P149/P152），因为整座场景图大厦的地基是"对象的表坐标 3D 从哪里来、错了怎么发现"。**
<!-- ARTIFACT:END -->