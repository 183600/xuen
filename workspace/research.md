<!-- IDEA:START -->
# 灵感循环 · UniBot 第 1 轮（灵感词：深度学习 / 基线复现 / 故障诊断）

> 检索日期：2026-12-27（UTC）。来源见文末「来源账本」。
> 核实结论：用户所指为宇树科技「UniBot 世界挑战赛」（unibot.unitree.com），不是同名聊天机器人框架 UniBot。
> 迭代说明：上一轮 GFA-FedDHAS 2.1 的对象是姿态估计/联邦滤波，与 UniBot 真机桌面操作评测不在同一问题空间。本轮**修剪掉其全部技术对象**，只保留「形式化—消融—风险登记」的方法；UniBot 创新清单从本轮 U1–U5 起持续迭代，后续轮次优先加深与修剪，不推倒重来。

## 0. 先看事实（避免凭记忆立论）

- **赛事形态**：Unitree G1 + Dex1 夹爪；32 项真实桌面任务；5 类泛化轴（位置变化 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰）；**单个模型覆盖全部 32 项**；按「平均成功率 + 步骤分」排名；选手自行部署 policy API，评测器远程接入真机。
- **榜单快照**（2026-12-27）：1) MolmoAct/DexHacker **29.7% / 39.0**；2) WALLOSS/Generalist Robotics 28.5% / 38.9；3) DreamZero/World Model Lab 27.9% / 37.9；4) spirit/VLAGO 25.9% / 34.4；5) DM 23.5% / 31.7；6) PI/RoboReasoner 22.8% / 30.6；7) GigaBrain/xembody 22.6% / 29.5；8) gr00t/Humanoid Dynamics 20.5% / 28.1。**榜首成功率 <30%**。
- **可信度提醒**：榜单方法论文、代码、评测视频尚未见公开；详情页视频为占位（「即将发布」），run 记录也只有少量数字。模型名只能当作「底座家族」的弱信号，**不能**当作已核实做法；本报告对「头部做法」的表述均为假设。
- **一个关键结构信号**：榜首步骤分 39.0 比成功率 29.7% 高约 9.3 分（8 名也有约 7.6 分级差）。步骤分是部分完成度（例如 T06 ColorArrangement 社区记录为红 30 / 绿 30 / 黄 40），说明**大量轨迹不是做不动，而是收不了尾**；失败集中在接触段/末段/长程收尾。
- **接口事实**：policy 只需 `metadata` / `get_action(obs)` / `reset()`；token 在 metadata 和每步 `meta.token` 双处校验；评测在 N 台机器人上以随机顺序进行，必须开放 N 个连续端口 8765..；`control_space` 为 `joint` 或 `ee` 二选一；动作数组 `float32`、形状 `(T_a, ...)`，`T_a` 在 metadata 中固定；评测记录每步时延、时延波动和动作统计规律性。
- **观测/动作目录**：4 路 640×480 RGB（左右高位 + 左右腕部）；左右臂关节 7+7、末端位姿 6+6、夹爪开度 1+1、`lower_body` 15、`language` 字符串；动作含左右夹爪、`pivot[7]`，joint 模式加左右臂 7+7，ee 模式加左右末端位姿 6+6。**评测端没有**数据集中的 torso/d435/waist/左右腿独立状态等字段。
- **数据集事实**：32 个 HuggingFace 仓库（LeRobot v3.0，AV1，30fps，480×640，head stereo rectified + 左右腕部，内含相机内参与双目 R/T）；官方页写 ~32,000 episodes / 169h；按 meta 汇总约 33,276 episodes / 18.28M frames / 169h，约 811GB，Apache-2.0。每任务约 970–1,530 episodes。
- **官方可复现基座**：UnifoLM-WLA-1.0（6B；约 2,500h 真机数据；64 任务；ER-1/ER-Flow + MMDiT action expert；默认冻结 VLM 只训 action expert，24GB 单卡可微调，支持 LoRA；action horizon 30、4 步去噪、30fps）。**注意**：WLA 的 Dex1 配置用 EE 位姿控制（左/右 EE + 夹爪 + waist + base + 左右腿），并不直接输出评测 API 的 `action.pivot`；必须做语义映射。
- **数据里的可检验细节**（HangCup 的 stats）：Dex1 夹爪命令范围约 0–4.5（张开≈4.45、闭合≈0.01），状态宽度约 0–4.8；`action.pivot` 的 3–5 维在该任务里是常数 [0, 0.15, 0]，`height` 0.65–0.74；关节/末端位姿为米与弧度；头双目基线约 58mm。说明**阈值/归一化必须按真实物理尺度做，不能假设 0–1**。
- **社区证据（非官方，仅作故障模式参考）**：`palontologist/unibot-muscle-memory` 的 32 任务审计发现：10 个任务抓取监督器因阈值尺度错误从未触发（`close_cmd_max=0.5` 对应真实命令范围不符）；9 个任务阶段标签来自轨迹 percentile split，与接触事件错位；13 个任务仍靠盲计时。官方模板也收到 PR #1 提议补 conformance 测试，理由是实盘接入失败。说明**语义/阶段/工程错误比模型容量更容易被忽视**。

## 1. 头部方案：能推断什么、不能推断什么

**可作的弱推断**
1. 头部底座集中在通用 VLA / 世界模型路线（MolmoAct、WALLOSS、DreamZero、π 系、GR00T 系等名称）；共同形态是多任务行为克隆 + 动作 chunk；单模型覆盖 32 项。
2. 公开材料里没有证据显示头部方案把「接触事件阶段监督」「在线故障诊断与恢复」做成显式模块；这是结构性机会（待证伪）。
3. 头部也是「部分完成多、完整成功少」：机会不只在更强的表征，还在**收尾成功率、接触段纠错与部分进度保留**。

**不能推断的**
- 具体微调配方、动作空间选择、相机/叠帧、chunk 长度、是否集成、测试时增强等；视频占位，不能从行为反推。因此本轮**不以复现某头部模型为目标**，而以官方 WLA 作为可复现基线，把头部数字当作参考上限。

## 2. 瓶颈假设（每条可证伪）

- **H1 接触段失败**：抓取/插入/释放的接触时机与力/宽信号不对齐；阶段边界混在同一个 BC 头里，chunk 跨阶段。
- **H2 开环 chunk 无恢复**：一个错 chunk 后没有诊断与恢复，误差滚动；步骤分在末段丢失。
- **H3 五轴泛化**：位置/干扰物/背景/未见物体/人为干扰；32k 演示（~1k/任务）容易记住布局与背景，只靠更大 VLA 不足以解决空间/物体泛化。
- **H4 接口语义暗坑**：数据集 ↔ 评测 API 的相机命名、状态子集、`pivot` 语义、动作归一化、30fps 时间对齐、chunk 边界；模板只查格式不查语义；静默错位能把强模型拉到很低。
- **H5 可信度与时延约束**：重模型或集成导致时延抖动/动作离群，可能被记录并影响成绩可信度；时延本身是设计约束。

## 3. 三个灵感词如何变成动作

- **深度学习**：不从零训 7B；用官方 WLA 做冻结 VLM + LoRA/action-expert 微调；把创新放在**阶段条件化、几何锚定、小型验证器**上，用轻量模型做诊断，避免推高时延。
- **基线复现**：把「复现」做成基础设施：语义映射测试、离线回放、负对照、随机种子/配置哈希、时延基线；先证明不静默错位，再谈涨点。
- **故障诊断**：既诊断离线数据（接触/阶段事件、相机同步、动作异常、标签错位），也诊断在线执行（抓空、滑脱、卡滞、放偏、动作越界、观测陈旧），并接入**恢复/早停**闭环。

## 4. 创新点清单（U1–U5，本轮建立）

> 每点按「动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险」记录。优先级 P0（保底）→ P3（可剪）。

### U1 · ReproForge：UniBot 语义契约复现与离线回放台（P0，保底基础设施）
- **动机**：H4 是最便宜的失败来源；官方模板只验证 shape/dtype/token，PR#1 的 conformance 也只覆盖格式；社区审计证明阈值/阶段/标签的语义错位会让模块静默失效。
- **差异**：在格式测试上增加「数据集→评测器」的**语义契约**：相机名映射、状态 60 维/valid mask、`pivot` 语义、动作归一化、30fps 时间对齐、chunk 边界、temporal offset 检验；黄金轨迹回放；负对照（错相机/错语言/错偏移必须显著变差）；时延/抖动/并发端口隔离基线；一页式 Repro Card。
- **可行性**：高；纯离线，无真机；WLA 微调文档齐全（冻结 VLM、LoRA、24GB 单卡）；HF 数据可直接下。当前已有明确线索：`action.pivot` 3–5 维在 HangCup 是常数、夹爪命令 0–4.5、WLA 输出 EE+base+waist+legs 而非 pivot。
- **资源**：1 张 24GB GPU + CPU；先 2 个锚点任务（约几十 GB），后扩 6 个（约 160GB）；无需真机 token。
- **落地步骤**：① 读 `meta/info.json`/`stats.json` 与任务指令，建 key/语义映射表；② LeRobot loader + AV1 解码；③ 跑通 WLA-Base 本地单 episode 评测与开源微调 smoke；④ 建离线动作指标与负对照；⑤ 写 conformance 门禁与 Repro Card；⑥ 扩到 6 个锚点任务并形成团队基线。
- **风险**：`cam_left_high/right_high` 与 `head_stereo_left/right` 的对应只能先假设；WLA 需要的 state 槽位（waist/legs）在评测端要从 `lower_body` 切片，是否等价需验证；只测少数任务会漏任务特异性问题。

### U2 · DiagWrap：故障诊断驱动的阶段闭环监督与恢复层（P1，本轮主押注）
- **动机**：H1+H2；成功率 <30%、步骤分约 39，说明大量轨迹「做了一半」；开环 chunk 一旦抓空/滑脱/卡滞，后续全错。模型无关的监督层能把「失败后继续瞎做」变成「诊断→恢复/早停」。
- **差异**：不把恢复全交给端到端数据；也不像社区 found34 那样逐任务手调阈值。用 32 任务数据挖掘接触/阶段事件，学轻量阶段识别器 + 可解释故障签名，阈值用 conformal 校准控制误报；只依赖评测 API 已有观测；插拔式包在任一底座外；含预算、冷却、动作清洗与影子模式。
- **可行性**：中高；推理开销目标 <10ms/次（只在 chunk 边界）；不需要新传感器；官方允许**不计分单任务调试**，可先做影子模式→门控模式，再做多任务计分。
- **资源**：1 张 GPU 训小型时序分类器（TCN/GRU）；HF 32 任务数据（先只用状态+腕部关键帧）；若干单任务调试槽位；最终计分槽位需组委会排期。
- **落地步骤**：① 从 32 任务挖掘 close/contact/lift/release 事件；② 训阶段后验（proprio + 腕部光流 + 命令-状态差）；③ 定义 F0–F6 故障签名并校准阈值；④ 写恢复原语库（微重试/重抓/退回/重查询/安全早停）；⑤ 离线回放 + 注入故障验证；⑥ 单任务 debug 影子→门控；⑦ 3 任务 A/B。
- **风险**：**误报打断成功轨迹（最大风险）**；恢复动作更糟；阈值跨任务迁移；干预造成动作不规律/时延抖动；恢复原语需任务族适配。缓解：conformal α、连续 k chunk 确认、影子模式、全局/单故障预算、冷却、动作平滑、只在 chunk 边界干预、全程日志。
- **明确不做**：不在 `get_action` 内偷偷改 `metadata`；不改变 `T_a`；不返回非规范 key/dtype。

### U3 · ContactPhase：接触事件阶段标注 + 阶段条件动作专家（P1，与 U2 协同）
- **动机**：H1；社区审计显示 percentile 阶段标签会错位；BC 把接近/抓取/搬运/放置混在一个头里，接触时机学不准，chunk 跨阶段。
- **差异**：用多模态变点（夹爪命令-开度差、末端速度、腕部光流、EE 高度）自动分割阶段，替代按轨迹分位数切分；阶段嵌入用 FiLM 注入共享 action head（可加 LoRA），不做按 task id 选专家（保持单模型）；推理时用阶段后验触发 U2 诊断，并在**固定 `T_a` 允许的范围内**选择更短 chunk（无法逐调用改 `T_a`，只能整体选小 `T_a` 或做 chunk 内动作调度）。
- **可行性**：高；纯离线可验证；可搭 WLA action expert 或小 ACT；1 卡可跑。
- **资源**：HF 数据（视频+状态）；1–2 GPU；6 任务×20 episodes 人工抽查。
- **落地步骤**：① 事件挖掘与聚类；② 人工 QA（事件 F1 ≥0.85，边界误差 ≤2 帧）；③ 训阶段识别器；④ 阶段条件化微调 + chunk 边界处理；⑤ 消融：无阶段 / percentile / 接触事件；⑥ 与 U2 联调。
- **风险**：自动标签噪声；32 任务阶段语义不统一（折叠/倒水/插线/整理）；强底座已隐式学到阶段，增益可能小；任务族硬编码过拟合。缓解：弱监督 + 跨任务共享 + 严格消融 + 小模型可解释。

### U4 · GeoAnchor：双目几何与 3D 子目标锚定（P2，泛化研究）
- **动机**：H3；五类泛化轴里四类与空间/视觉相关；数据集提供 rectified head stereo 及内外参，只用 2D 像素等于丢掉免费几何；头部已有 MolmoAct 这类深度感知/空间推理路线。
- **差异**：双目深度 + 任务无关分割（物体/桌面/目标区）产生 3D 抓取点/放置点 token，与相对 EE 动作联合；加投影/可达性/工作空间一致性检查；用背景替换与 3D 位置重投影做增强。
- **可行性**：中；需确认评测端 `cam_left_high/right_high` 就是数据集双目对且标定可迁移；透明/反光（玻璃杯、注射器、电池）深度会坏，需置信度门控与单目回退。
- **资源**：1–4 GPU；6 任务子集；分割/深度模型（许可证需核对）；无需新真机数据。
- **落地步骤**：① 验证双目几何与标定；② 深度/分割/关键点管线；③ 几何 token 注入 action expert；④ 合成 OOD 压力测试（换背景、移位、加干扰物）；⑤ 与基线比较位置/背景轴退化斜率。
- **风险**：相机对应/标定假设错；评测端无标定参数；深度失败；增强物理不真实；收益被强 VLA 吸收。缓解：先单目 fallback；只在深度高置信区使用；离线先证。

### U5 · RecallVLA：演示检索先验与动作验证器（P3，可裁剪）
- **动机**：32k 演示覆盖大量局部几何；检索近邻可作未见布局的先验或候选 chunk 验证器，成本低于再训更大模型。
- **差异**：按阶段 + 视觉嵌入检索关键帧，输出「近邻动作先验」给 action head 做残差，或给候选 chunk 打分；不是简单最近邻执行。
- **可行性**：中；18M 帧全量索引太大，需按事件 + 等间隔抽关键帧（目标 1–2M 帧）；FAISS + 1 卡；时延必须进预算。
- **资源**：嵌入索引（几 GB）；1 GPU；数据同 U1。
- **落地步骤**：① 关键帧抽取；② 嵌入与索引；③ 检索融合/验证；④ 离线增益与 p95 时延实测；⑤ 不达标即剪。
- **风险**：检索错配；评测相机域差；内存/时延；被强底座覆盖。**本轮决定：仅备选，不进主线。**

### 本轮修剪结果
- **删除**：从零训练大模型（算力/收益不确定）；真机端到端 RL（样本效率与安全不允许）；纯视频生成世界模型（DreamZero 已在头部，重且无法核实做法）；多模型集成（时延/可信度/成本不划算）；纯仿真 RL 迁移（G1 Dex1 真机接触难覆盖）。
- **保留加深**：U1（P0）→ U2（P1 主押注）→ U3（P1 协同）→ U4（P2 研究）→ U5（P3 备选，可剪）。
- **下一轮优先**：U2 的离线实验协议与阈值校准；单任务 debug 影子模式；同时闭合 U1 的相机/状态/`pivot` 语义开放问题。

## 5. 锚点任务与验证口径（详见产物区）

- **六个锚点**：ColorArrangement（排序；榜单 run 32.8%）、OrganizeBookshelf（长程整理；33.0%）、HangCup（挂杯；精度/双手）、FoldTowel（可变形）、PlugInEthernet（接触密集插入）、PickOutBatteries（小物体；榜单 run 16.2%）。覆盖排序/长程/精度/可变形/插入/小物体，含相对容易与相对困难。
- **口径**：先离线（动作 MAE、阶段事件 F1、误报率、恢复率、负对照），再不计分单任务（影子→门控），最后计分多任务；预注册、固定种子、3 seeds、记录 p50/p95 时延与动作平滑性。

## 6. 本轮最大风险（一句话）

**DiagWrap 的误报会在成功轨迹上触发不必要干预，恢复动作反而把本来能成的任务做坏；必须用影子模式 + conformal 阈值 + 干预预算严格约束。**

## 7. 当前最值得押注的创新点（一句话）

**先以 U1 ReproForge 锁死语义契约与时延基线，主押 U2 DiagWrap：用几乎零额外算力的故障诊断闭环监督与恢复，把 <30% 成功率的开环 WLA 变成可诊断、可恢复、可早停的策略。**

## 8. 来源账本（检索日期均为 2026-12-27 UTC）

- 官方赛事/任务/榜单/运行记录：https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html ；https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html ；https://unibot.unitree.com/profile.html （32 任务 / 32,000 demos / 169h；五类泛化；榜单 8 条；计分与不计分单任务调试模式）
- 官方提交协议：https://github.com/unitreerobotics/unibot_submission （README.md、README.zh.md、example/example_policy.py、example/example_env.py、policy/web_policy.py；N 端口、token、观测/动作目录、JPEG 传输、时延/动作统计可信度）
- 官方 PR：https://github.com/unitreerobotics/unibot_submission/pull/1 （2026-12-22，conformance 测试；集成失败背景）
- 官方数据集合集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 个 G1_Dex1 数据集）
- 数据样例元信息：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json 与 `meta/stats.json`、README.md（features、相机内参/双目、夹爪/ pivot 统计、AV1、1,043 episodes / 194,564 frames）
- 数据规模第三方核对：https://kineticblocks.com/open-data/unitree-unibot-v1-challenge （33,276 episodes、18,282,246 frames、~811GB、Apache-2.0）；https://discuss.pytorch.kr/t/unifolm-wla-1-0-unitree-6b/11929 （169h）
- 官方基座：https://github.com/unitreerobotics/unifolm-wla ；https://unigen-x.github.io/unifolm-wla.github.io/ ；https://raw.githubusercontent.com/unitreerobotics/unifolm-wla/main/docs/train_action_expert_en.md ；`unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml`；`model_server/unifolm_wla_action_adapter.py`（6B、~2500h、64 任务、MMDiT、冻结 VLM/LoRA、30-step/4 denoise、24GB、EE+waist+base 动作槽位）
- 官方世界模型：https://github.com/unitreerobotics/unifolm-world-model-action （WMA-0）
- 新闻（DAPTO 2 / 五类泛化）：https://tech.ifeng.com/c/8ueO0H1KMK7 ；https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html
- 社区证据（低置信、非官方）：https://github.com/palontologist/unibot-muscle-memory （PROGRESS.md / MODEL.md；32 任务审计、ColorArrangement 单任务实盘 100/60/30）；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- 备注：榜单方法名与视频均为平台展示信息，视频占位；未找到公开方法论文/代码；相关「头部做法」只作假设。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 第 1 轮（事实底稿 / 方案细化 / 实验与工程）

> 检索日期：2026-12-27（UTC）。与「想法区」同一套来源；本区记录可复核数字、映射假设、正式定义、伪代码、实验矩阵与风险。
> 阅读顺序：A 事实 → B 创新地图 → C 基线复现详解 → D 故障诊断主方案详解 → E/F/G 其余创新点 → H 路线图 → I 实验矩阵 → J 部署清单 → K 风险 → L 修剪/开放问题。

## A. 事实底稿（只写可核对内容）

### A.1 赛事与榜单快照（2026-12-27）
- 赛事：UniBot World Challenge（宇树科技）；GS1 真机；32 项任务、5 类泛化轴；单模型全覆盖；按平均成功率 + 步骤分排名；官方声明将提供 DAPTO 2 等仿真/工具（新闻）；具体细则飞书文档当前不可公开访问。
- 榜单（success % / step score）：

| 名次 | 展示名 | 队伍 | 成功率 | 步骤分 |
|---|---|---|---|---|
| 1 | MolmoAct | DexHacker | 29.7% | 39.0 |
| 2 | WALLOSS | Generalist Robotics | 28.5% | 38.9 |
| 3 | DreamZero | World Model Lab | 27.9% | 37.9 |
| 4 | spirit | VLAGO | 25.9% | 34.4 |
| 5 | DM | Embodied AI Institute | 23.5% | 31.7 |
| 6 | PI | RoboReasoner | 22.8% | 30.6 |
| 7 | GigaBrain | xembody | 22.6% | 29.5 |
| 8 | gr00t | Humanoid Dynamics | 20.5% | 28.1 |

- 单任务运行数字（仅展示样本，不代表上限）：ColorArrangement 32.8/44.5（DreamZero）；OrganizeBookshelf 33.0/43.4（MolmoAct）；FruitSorting 25.9/35.4（WALLOSS）；PackPhone 21.2/28.6（DM）；OpenPillBottle 28.6/37.5（MolmoAct）；DisconnectEthernet 23.9/32.1（PI）；PickOutBattery 16.2/21.8（DM）；HangCup/UnplugCharger 暂无公开 run 数字。
- 步骤分线索：社区仓库记录 T06 ColorArrangement 满分 100 = 红 30 / 绿 30 / 黄 40，并提到评测含顺序要求；据此推测步骤分为部分完成度序列得分。**公式与单任务满分未在官方公开页核实**，需向组委会确认。
- 头部方案细节：视频占位（「即将发布」）、方法说明未公开；只能把 MolmoAct/WALLOSS/DreamZero/spirit/π/GR00T 等名称当作公开模型家族名。

### A.2 提交 API 与评测端事实（official repo）
- 入口：`from policy.policy import Policy`（或示例 `example.example_policy.Policy`）；暴露 `metadata`（类或实例属性）、`get_action(obs)`、`reset()`。
- 关键 metadata：`control_space`（"joint" | "ee"，严格互斥）、`obs_delta_indices`、`image_resize`、`action_chunk_size`、`token`。
- `get_action` 返回：`action` 字典 + `meta.token`（每步均校验；与 metadata.token 一致）。
- 动作：`float32`，每键形状 `(T_a, dim)`；`T_a` 由 metadata 固定，握手后不能动态改。
  - joint 模式：`action.left_arm/right_arm` (7)、`action.left_gripper/right_gripper` (1)、`action.pivot` (7)；
  - ee 模式：`action.left_ee_pose_gripper_base/right_...` (6 xyzrpy)、左右夹爪 (1)、`action.pivot` (7)。
- 观测键（example_env）：
  - 图像：(480,640,3) uint8，键为 `observation.images.cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`；
  - 状态：`observation.state.left_arm/right_arm` (7)、`left_ee_pose_gripper_base/right_...` (6)、`left_gripper/right_gripper` (1)、`lower_body` (15)；
  - 语言：`observation.language`。
- 评测编排：N 台机器人随机分配到选手的 N 个连续端口 8765..；必须在每个端口起一个进程；收到 token 且异常时快速失败；评测记录每步时延/抖动/动作统计规律性。
- 传输：websocket + msgpack；图像 JPEG 压缩后传输（有损，不能假设无损）；解码/序列化耗时计入延迟。
- 官方模板与 PR #1：PR 提议加入 conformance 测试（格式/协议级）；社区反馈集成时出现握手/接口失败。**格式测试 ≠ 语义映射测试**。

### A.3 数据集事实（LeRobot v3.0）
- 32 个 repo（`G1_Dex1_*`），Apache-2.0；官方页 ~32,000 episodes / 169h；meta 汇总 33,276 episodes / 18,282,246 frames / 约 811GB / 169h；每任务约 970–1,530 episodes（HangCup=1,043 episodes / 194,564 frames ≈ 105.8 min）。
- 视频：4 路，AV1 yuv420p，30fps，480×640；`head_stereo_left/right` 已 rectified，`wrist_left/right` 为腕部彩色；每路有 `info.json` 中的视频元信息。
- 相机参数：`head_stereo_*` 的 K 为 3×3；R/T 为 `head_stereo_left → right` 的 3×3/1×3；样本 T≈[-58.25, -0.17, 0.58]（约 58mm 基线，按数据集单位应为 mm）；`wrist_*` 含 color/intrinsic + depth 参数；图像尺寸 640×480。
- 观测键：左右臂 7+7（肩 3+肘 1+腕 3）；左右夹爪位置 1+1；左右 EE base pose 6+6；左右 EE torso pose 6+6；`state_torso` 6；`state_d435` 6；`lower_body` 15；`left_leg/right_leg` 6+6；`waist_state_joint` 3；`recomputed_ee_valid` 1；`language`。
- 动作键：左右臂 7+7；左右夹爪命令 1+1；左右 EE base/torso 目标 6+6；`lower_body` 15；`left_leg/right_leg` 6+6；`waist_action_joint` 3；`action_torso` 6；`action_d435` 6；`base_command` 4（vx,vy,angle_z,height）；`pivot` 7（vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height）；`gripper_controls` 4（左 trigger/squeeze、右 trigger/squeeze）。
- 夹爪约定（README）：Dex1，范围 5.5–0.0（open → close），1 通道；**实际 HangCup 统计**：`action.left_gripper` min 0.0096 / max 4.5 / mean 4.462；`action.right_gripper` min 0 / max 4.5 / mean 2.335；`observation.state.left_gripper` 4.44≈张开，`state.right_gripper` 双峰（q50=3.01）。结论：物理/命令尺度约 0–4.5（状态到约 4.8），**不是 0–1 归一化**。
- `action.pivot` 与 `base_command` 的数值关系（HangCup stats，逐位核对）：
  - `pivot[0,1,2,6]` 的 min/max 与 `base_command[0,1,2,3]` 完全一致：min [-2.2818e-5, -2.2060e-5, -0.8000, 0.6541]，max [0.003276, 8.3596e-5, 0.8000, 0.7400]；mean/std 也一致（vx/vy 极小，angle_z std≈0.00717，height mean≈0.7384）。
  - `pivot[3,4,5]` 在 HangCup 全程恒为 **[0, 0.15, 0]**（std ≤ 0.00028，q01/q99 几乎相同）。
  - `action.waist_action_joint` 均值 [-0.0059, -0.0092, 0.1619]，std [0.0146, 0.0074, 0.0179]，**并非常数**，不等于 pivot 中间维。
  - 推论：`pivot` = `base_command` 的 4 维插入固定中间 3 维（顺序 `[base 0..2, c3, c4, c5, base 3]`）。`c3..c5` 很可能是腰部/姿态固定目标；不同任务可能不同，必须逐任务从 stats/轨迹取中位数并验证，不能直接把 `waist_action_joint` 塞进去。
- 状态统计（HangCup）：EE base 位置约 x 0.10–0.50m、y -0.47–0.01m、z 0.04–0.38m；RPY 弧度范围约 ±1.5；左右腿关节 ~±0.8 rad；`waist_state_joint` 均值 [-0.006,-0.009,0.162]。说明动作/状态为物理单位而非归一化。
- `lower_body` (15) 顺序（README）：双腿（hip×3, knee, ankle×2）×2 + waist（yaw, roll, pitch）；与 `left_leg`(6)+`right_leg`(6)+`waist_state_joint`(3) 对应关系需用数据逐帧核对。
- 每任务包内含 `meta/tasks.parquet`（任务指令与 task_index 映射；当前环境无 pandas，仍需解析确认语言字符串）、`meta/stats.json`（各键 min/max/mean/std/q01/q10/q50/q90/q99/count，79KB 量级）、`meta/info.json`（chunks、features、fps 等）。
- 评测端不提供相机内参/外参、`state_torso`、`state_d435`、独立左右腿/腰状态；观测只有上述 API 字段。数据集里多出来的键只能用于离线训练/验证，不能假设在线可得。

### A.4 官方基座 UnifoLM-WLA-1.0（可复现起点）
- 规模：6B；约 2,500h 真机数据；64 任务；ER-1/ER-Flow + MMDiT action expert；默认冻结 VLM 只训 action expert（可 LoRA）；24GB 单卡；4 步去噪；30fps。
- Dex1 `unitree.yaml` 要点：`target_fps: 30`、`chunk_size: 30`、`image_size: [336,448]`；动作键为左右 EE base pose 6+6、左右夹爪 1+1、`action.waist_action_joint` 3、`action.base_command` 4、`action.left_leg/right_leg` 6+6；状态键含左右 EE base pose、gripper、waist、legs 等；图像取 `head_left` + 左右腕（`unitree_img_wo_stereo`，Dex1 配置不使用 head right）；归一化使用 `minmax_q` / `zscore` 组合。
- **差异与缺口**：WLA 不输出 `action.pivot`；没有独立 `action.left_arm/right_arm`（走 EE 空间）；WLA 的 `waist_action_joint` 和 `left/right_leg` 在评测动作目录里没有一一对应键（评测只有 `pivot` 7 维）。因此接到评测必须做 C.2 的语义映射。
- 本地训练/推理文档：`docs/train_action_expert_en.md`（冻结 VLM/LoRA、单卡/多卡）；`model_server/unifolm_wla_action_adapter.py` 处理请求与归一化；数据集配置在 `unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml`。

### A.5 社区审计（低置信、仅当故障模式假说来源）
- 仓库 `palontologist/unibot-muscle-memory`（PROGRESS.md / MODEL.md）声称：
  - 32 任务审计发现 10 个任务抓取监督器因 `close_cmd_max=0.5` 从未触发，而策略实际夹爪命令约 1.15–4.75；9 个任务阶段标签来自 percentile split，与触觉/接触事件错位；13 个任务退化为盲计时。
  - 单任务 ColorArrangement 实盘：其本地 agent 27/30 成功、单次最优 100 分，而某公开 VLA 单 episode 出现 60/30 分位；提示「能开始、收不了尾」与阶段/收尾监督问题。
- 这些数字未经官方复现，不能当基准；取其**故障类别**用于 U2 设计。
- 官方 PR #1（2026-12-22）：提议添加 conformance 测试，作者称 easyctx 集成交付时遇到接口/格式问题；说明工程契约风险真实存在。

### A.6 对头部方案的可检验假设（不是事实）
- 头部方法可能做了：官方 WLA 类模型微调、更好的动作 token/动作专家、空间/深度先验、世界模型、测试时集成/重采样等；但**没有任何公开消融可核实**。
- 若头部主要靠模型容量与数据，我们的差异化应在：显式阶段/接触监督、在线诊断与恢复、几何泛化、可靠语义映射。若头部已内置这些，我们的价值仍在「可复现、可诊断、可解释的增益模块」，需要在单任务 debug 槽位实测。

### A.7 本轮仍未知（必须在下一轮闭合）
1. `cam_left_high/right_high` ↔ 数据集 `head_stereo_left/right` 的对应；评测相机是否同款/同标定。
2. `pivot[3:6]` 的物理语义、评测器是否使用它们；`waist_action_joint` 在评测侧是否完全不可控。
3. 步骤分精确公式、任务时长/超时、动作执行频率/是否重复 action 直到新 chunk。
4. 评测是否接受每 chunk 不同长度/不同 key（metadata 固定 `T_a`，但执行器实现未完全读透）。
5. `obs_delta_indices` 如何构造历史帧；是否影响 action 对齐。
6. 飞书规则文档（中文/英文链接目前只返回广告/空内容）。
7. 头部方案视频与细节（当前占位）。

## B. 创新地图（主线、辅线、备选与基线）

```
                 ┌─────────────────────────────┐
                 │ U1 ReproForge (P0, 保底层)    │
                 │ 语义契约 / 回放台 / 负对照/时延 │
                 └───────────────┬─────────────┘
                                 │ 事件、统计、基线、调试槽位
                 ┌───────────────▼─────────────┐
                 │ U2 DiagWrap (P1, 主押注)      │
                 │ 阶段监督 + 故障诊断 + 恢复/早停 │
                 └───────┬─────────────┬───────┘
                         │ 阶段后验      │ 干预后 chunk
        ┌────────────────▼───┐   ┌─────▼────────────────┐
        │ U3 ContactPhase P1 │   │ U4 GeoAnchor P2       │
        │ 事件阶段条件化动作   │   │ 双目几何/3D 锚点       │
        └────────────────────┘   └──────────────────────┘
        ┌──────────────────────────────────────────────┐
        │ U5 RecallVLA P3（可剪：检索先验/动作验证器）     │
        └──────────────────────────────────────────────┘
```

- **主线**：U1 → U2 →（U3 协同）→ 计分多任务；U4 为泛化研究线，U5 只在预算富余时试。
- **不押注**：从零训大模型、端到端 RL、视频生成世界模型、集成、纯仿真 RL。理由：算力/样本/时延/不可核实，且头部已在同质化赛道。

## C. U1 ReproForge 详解（P0）

### C.1 目标与交付物
1. **一份语义契约**（表格）：观测/动作每个键的数据集定义 → 评测 API 定义 → 变换公式 → 校验方法 → 风险标记。
2. **可重复的离线回放台**：LeRobot 加载（AV1 解码）、按 episode 重放观测/动作、WLA 推理、计算离线指标、导出诊断卡片。
3. **conformance 门禁**：格式 + 语义 + 负对照 + 时延；每次提交前自动跑。
4. **Repro Card**：checkpoint/config/scaler/数据清单哈希、训练种子、GPU/版本、离线指标、已知假设与未验证项。
5. **基线数字**：WLA-Base 在 2 个锚点任务（先 ColorArrangement + HangCup；预算允许加 PickOutBatteries）上的离线动作误差、夹爪相关、pivot 重建误差、推理时延与显存。

### C.2 语义映射表（当前最佳证据与处理）
| 数据集/模型侧 | 评测侧 | 变换 | 证据/风险 |
|---|---|---|---|
| `head_stereo_left` | `cam_left_high`（假设） | 重命名 + resize | **未核实**；需做相机 A/B（E2） |
| `head_stereo_right` | `cam_right_high`（假设） | 重命名 + resize | WLA Dex1 不用右头；U4 需要它 |
| `wrist_left/right` | `cam_left_wrist/right_wrist` | 重命名 | 腕部相机标识较确定，但方向/镜像需核对 |
| `left_arm/right_arm` (7) | `observation.state.left_arm/right_arm` | 直传（仅 joint 模式/备用） | 评测端有；WLA ee 模式不输入臂关节 |
| `left_gripper/right_gripper` | 同名 state | 直传物理单位（0–4.8） | **不是 0–1**；WLA 内归一化后需反归一化 |
| `left/right_ee_pose_gripper_base` (6) | 同名 state/action | 直传（base 系 xyzrpy） | 注意 WLA 是否用 base 系（配置名含 base）；torso 系不同不可混 |
| `lower_body` (15) | 无此字段 | 拆为 left_leg 6 / right_leg 6 / waist 3 喂 WLA | 顺序按 README；用逐帧相关性验证 |
| `waist_state_joint` (3) | 无（可从 lower_body 拆） | 同上 | 评测端无显式 waist 键 |
| `action.left/right_ee_pose_gripper_base` (6) | ee 模式同名动作 | 反归一化到物理单位 | WLA 动作帧是否与观测帧对齐需验证 |
| `action.left/right_gripper` (1) | 同名动作 | 反归一化；clip [0, 4.5]（或按任务 stats 上下界） | 张开≈4.4–4.5、闭合≈0–0.1；阈值必须按尺度 |
| `action.base_command` (4) | `action.pivot[0,1,2,6]` | `[vx,vy,wz]`→[0:3]；`height`→[6] | **数值已核对**（HangCup min/max 逐位一致） |
| `action.pivot[3:6]` | 无独立键 | 逐任务取中位数/常数；HangCup=[0,0.15,0] | 不要用 `waist_action_joint` 直接替代（非常数） |
| `action.waist_action_joint` (3) | 无对应动作键 | 离线保留辅助头；在线不能直接发 | 是否映射进 pivot[3:6] 需 organizer 确认/调试槽位 A/B |
| `action.left_leg/right_leg` (6+6) | 无对应动作键 | 离线辅助头；在线丢弃 | 评测平衡/行走由 pivot 控制 |
| `image_resize` / `norm_type` | metadata / scaler | WLA 输入 336×448；按官方预处理 | 不要按评测端默认 resize 覆盖模型输入 |
| `language` | `observation.language` | 直传，不改写 | 评测语言与数据集指令存在改写风险；负对照检查 |
| token | `metadata.token` + 每步 `meta.token` | 双处写入；不落日志 | 泄露会违规/失效 |

### C.3 映射的数学写法
- 设评测动作字典为 $\mathcal A^{\mathrm{eval}}$，WLA 原始输出为 $\hat y_t = (\hat e^L_t,\hat e^R_t,\hat g^L_t,\hat g^R_t,\hat w_t,\hat b_t,\hat l^L_t,\hat l^R_t)$（EE 6+6、夹爪 1+1、waist 3、base 4、legs 6+6）。反归一化 $y_t=\mathcal N^{-1}(\hat y_t)$。
- pivot 构造（HangCup 证据下）：
  $$\hat p_t = [\,\hat b_t[0],\hat b_t[1],\hat b_t[2],\, c_3(\tau),c_4(\tau),c_5(\tau),\,\hat b_t[3]\,],\qquad c_{3:6}(\tau)=\operatorname{median}_{t\in\mathcal D_\tau}(p_t[3:6]).$$
- 对任务 $\tau$，先验常数 $c_{3:6}(\tau)$ 从该任务全部数据的 `pivot` 统计计算；若某任务该维非平稳/非常数，则用每帧预测或标记为开放问题。**评估时不允许用测试集统计**——用训练集/演示统计（评测任务训练数据均为公开数据集，但需在规则允许范围使用）。
- 动作合法性：$a\in\mathbb R^{T_a\times d}$，逐维有限；夹爪 $[0,4.5]$（样本内）或按任务 q01/q99 少量余量；EE 位置变化每步不超过人类演示 p99 变化率×1.5；pivot 速度/高度在任务统计范围内。

### C.4 conformance checklist（自动测试逐项断言）
1. metadata 可 JSON 序列化；`control_space` 只取 `"ee"`（WLA）或 `"joint"`；`action_chunk_size` 为正整数；`token` 非空。
2. 返回顶层键为 `action` 与 `meta`；`meta.token` 与 metadata 一致；不输出未声明键。
3. 所有动作键存在且只出现所选动作空间允许的键；无 joint/ee 混用。
4. 每个动作数组 dtype=float32、C 连续、shape `(T_a, dim)`、无 NaN/Inf、无越界。
5. `reset()` 清空内部历史、阶段状态、干预调度器、计数器；不跨 episode 泄漏；调用前后确定性可复验。
6. 端口：N 个进程分别绑定 8765..8765+N-1；并发请求不串行阻塞；进程异常可被评测器感知（快速失败，不静默卡死）。
7. 图像：JPEG 解码后尺寸/通道/uint8 正确；4 路键完整；图像与状态的时间戳/顺序对齐；`image_resize` 只作用于模型输入。
8. `obs_delta_indices`：按 JSON 给出的索引取历史帧；离线回放与在线一致。
9. 腕部/高位相机映射：用 E2 负对照验证；若评分/指标对交换相机不敏感，视为未通过。
10. 语言：空串/未知任务不崩；不做硬编码任务名分支；记录实际收到的字符串摘要（不含 token）。
11. 归一化：保存 scaler 参数哈希；`minmax_q`/`zscore` 与训练配置一致；低方差维（pivot 3–5）避免 zscore 放大噪声（HangCup std 近 0）。
12. 夹爪/EE/腿的量纲与顺序：与 Arrival/README 一致；阈值全部由统计推导（脚本记录分位数），不写魔法数 0.5。
13. 30fps 时间对齐：chunk 边界、动作执行顺序与训练帧 delta 一致；`obs_delta_indices` 不引入未来帧。
14. 时延基准：≥1000 次推理，报告 p50/p95/p99、动作生成时间、序列化时间、内存；抖动/GC 尖峰。
15. 负对照：错相机交换、错语言、时间偏移 +5 帧/−5 帧、夹爪单位错（×0.2 或 /4.5）、禁用 pivot 中间维、动作整体延迟 1 chunk；每个必须显著劣化离线代理指标或明确记录无效。
16. 包环境：锁文件、CUDA/驱动、PyTorch 版本、checkpoint hash、config hash、数据 manifest hash；干净环境可复跑。
17. 日志脱敏：不得输出/落盘 token；错误日志不含敏感路径/凭证。

### C.5 WLA 复现步骤（最小闭环）
1. 克隆 `unifolm-wla`，安装环境；下载 `G1_Dex1_ColorArrangement`/`HangCup` 元信息与少量 episode；确认 AV1 解码（PyAV/decord）。
2. 读取 `unitree.yaml` 与 `action_mapping.py`（若有）；生成数据 sample：对齐 4 路视频、state、action；核对 `language`、`pivot` 与 `base_command` 数值关系（本报告 A.3 公式在全部任务上重跑）。
3. 用官方推理/评测脚本加载 WLA-Base（6B），在本地合成 `(48,3,336,448)` / 状态张量上跑通 `get_action`，检查输出键与归一化。
4. 构建适配层：数据集 episode → 评测 API 格式 → 适配层 → 模型 → 动作回写；离线比较预测动作与真实动作（MAE 按物理单位/归一化分开报，夹爪单独报）。
5. 训练 smoke：冻结 VLM、LoRA/action expert 在 2 任务上跑通 100–500 step，确认 24GB 显存、loss 下降、checkpoint 保存/加载一致、随机种子复现。
6. 跑负对照 E1/E2；生成 Repro Card；锁定基线提交到内部 registry（含 git hash）。
7. 扩到 6 锚点任务：数据量与训练成本上升；先离线评估，决定是否进入真机 debug 槽位。

### C.6 Repro Card 模板（摘要）
```
model: unifolm-wla-1.0 / +LoRA(rank=...) / action-expert-only
data: task list + episode counts + manifest hash; camera mapping version
normalization: per-key scaler stats hash; pivot constants per task
seeds: [0,1,2]; env: torch/cuda/driver; inference: 4 denoise, chunk=30, fps=30
offline metrics: EE MAE (m/rad), gripper MAE (units)/corr, action loss, pivot recon err (should be 0 on replay)
negative controls: {swap_cam: delta, time_shift: delta, unit_scale: delta}
latency: p50/p95/p99 ms; vram; package size
known gaps: camera mapping unverified; pivot[3:6] semantics; eval T_a vs reactive query
```

## D. U2 DiagWrap 详解（P1，主押注）

### D.1 一句话与模块图
一句话：**在任意底座策略外挂一个只看评测端已有观测的「事件阶段 + 故障诊断 + 干预」闭环；默认影子模式，经统计校准与单任务 A/B 验证后才允许干预。**

```
obs_t (4 images + state + language)
      │
      ├─► base policy π_θ ──► action chunk A_t (T_a × d)
      │                         │
      ▼                         ▼
feature builder ψ_t ──► phase model p(z_t^L,z_t^R | hist) ──► fault scores s_f(t)
      │                         │                                  │
      │                         ▼                                  ▼
      │                   phase gates                     conformal thresholds τ_f
      │                         └────────────┬─────────────────────┘
      ▼                                      ▼
sanitize(A_t) ◄──── intervention policy (budget/cooldown/priority) ────► logs
      │
      ▼
{action: A'_t, meta: {token}}  （仅 chunk 边界调用）
```

### D.2 形式化定义
- **轨迹/观测**：$o_t = (I^{LH}_t,I^{RH}_t,I^{LW}_t,I^{RW}_t, s_t, \ell)$；$s_t$ 为 `left/right_arm`、EE base pose、夹爪、`lower_body` 的拼接；语言 $\ell$。
- **底座策略**：$\pi_\theta: o_{\le t}\mapsto A_t\in\mathbb R^{T_a\times d}$，输出已反归一化到物理单位，且应在所有行满足 API 契约。
- **手臂阶段**（每臂独立，$z^a_t\in\mathcal Z$）：$\mathcal Z=\{\text{reach},\text{align},\text{close},\text{lift},\text{carry},\text{release},\text{retract}\}$；实际可合并为 5–6 类（见 D.4）。
- **阶段后验**：$p_\phi(z^a_t\mid \xi_t)$，其中 $\xi_t$ 是最近 $W$ 帧的特征窗口。
- **故障**：$f\in\mathcal F=\{F_0,F_1,F_2,F_3,F_4,F_5,F_6\}$；故障分数 $s_f(t)=\sigma(g_f(\xi_t))\in[0,1]$（确定性故障 $F_0/F_1$ 用规则布尔，不进学习模型）。
- **校准阈值**：对每个 $f$ 在成功演示/成功轨迹块上收集分数，取分割 conformal 分位数 $\hat\tau_f$（见 D.6）。
- **诊断**：$d_t=\arg\max_{f: \text{phase gate}\land s_f>\hat\tau_f} \mathrm{prio}(f)$；同时要求连续 $k_f$ 个 chunk 超阈（persistence）。
- **干预**：$A'_t=\rho_{d_t}(A_t,o_t,z_t)$，并施加预算 $B$（整 episode 最多干预次数）与单模式预算 $b_f$、冷却 $\Delta_f$。
- **目标**：在满足 $\mathrm{FPR}\le\alpha$、p95 时延增量 $\le 15$ms、动作合法率=100%、不破坏成功轨迹的前提下，最大化
  $$\mathbb E[\mathbb 1_{\text{success}}+\lambda\,\mathrm{StepScore}]-\mu\,\mathbb E[I_{\text{harm}}].$$
- **建模边界**：不预测未来视频、不需要额外真机传感器；仅用 API 观测与已发动作历史；不改变 policy 接口和 metadata。

### D.3 事件与阶段挖掘（离线，替代 percentile 切分）
信号（全部可按任务批量计算）：
- 夹爪命令（上一条已发动作）$u^g_{L/R}$ 与开度 $g_{L/R}$；Dex1 开度大=张开（≈4.4），闭合≈0；空隙 $e_g=g-u^g$。
- EE base 位置/姿态 $(x,y,z,r,p,y)$；速度/加速度/高度 $z$；与命令的跟踪误差。
- 腕部图像：降采样到 160×120 的稠密光流幅值/方向、接触区亮度/梯度变化、帧差能量。
- 任务/时间：chunk 索引、阶段驻留时间、`lower_body` 稳定性（总站姿）。
- 注意阈值来自数据：`close_cmd < q_{\text{cmd}}$` 与开度斜率/轮廓，而非固定 0.5。

伪代码（离线，可并行）：
```python
def mine_events(ep, cfg):
    # 输入: 30fps 序列, 长度 N; 夹爪命令 gcmd (N,2), 开度 g (N,2), EE xyz/rpy, wrist frames
    ev = {}
    for a in [L, R]:
        close_cmd = gcmd[:, a] < cfg.close_lo          # 由训练集开度分布/双峰确定
        open_cmd  = gcmd[:, a] > cfg.open_hi
        # 闭合起点: 张开命令 -> 闭合命令, 且此前 0.5s 以张开为主
        t_close = first t where close_cmd[t] and close_cmd[t-15:t].mean() < 0.2
        # 接触: 闭合后, 开度进入平台 (斜率小) 且与命令出现持续偏离/阻力
        dg = abs(diff(g[:, a])) * FPS
        gap = g[:, a] - gcmd[:, a]
        t_contact = first t > t_close where dg[t-5:t].mean() < cfg.slope_lo and gap[t] > cfg.gap_lo
        # 抬起: 接触后 EE z 上升超过阈值/保持
        z = ee_xyz[:, 2]
        t_lift = first t > t_contact where z[t] - z[t_contact] > cfg.lift_dz
        # 释放: 闭合后首次持续张开命令
        t_release = first t > t_contact where open_cmd[t] and open_cmd[t:t+5].mean() > 0.6
        # 阶段标签: 在事件边界叠加平滑; 未检出保持洞
        ev[a] = dict(close=t_close, contact=t_contact, lift=t_lift, release=t_release)
    return ev
```
- 标注质量：6 个锚点任务 × 20 episodes 人工抽查（每任务 2 次标注者重叠）：事件 precision/recall/F1；边界误差 ≤2 帧（≤67ms）。**F1 <0.85 不进入下游训练**，先改事件检测器或换任务子集。
- 任务族差异：折叠（无夹爪抬起但有边缘抓取）、倒水/插拔（接触长、变形）、挂杯（双臂协同）需单独定义事件；若某任务事件不可定义，则 U2 在该任务只用阶段无关的 F0/F1/F4/F6（安全型故障），不做抓取/滑脱判断。

### D.4 阶段与故障签名
**阶段（每臂）**：0 Reach（接近）、1 Align/Pre-grasp（对准）、2 Close/Contact（闭合接触）、3 Lift/Carry（抬起/搬运）、4 Release/Place（释放/放置）、5 Retract/Done（退开/完成）。任务级另设 Init/Manipulate/Finish 三值，用于 F6 进度判断。

| ID | 故障 | 适用阶段 | 观测签名（$\xi_t$） | 恢复原语（$\rho$） | 优先级 |
|---|---|---|---|---|---|
| F0 | 动作非法/OOD | 任意 | NaN/Inf、维度/键错、夹爪越界、EE 跳变>p99、pivot 越界、token 缺 | 清洗/裁剪/用上一步安全动作替换；若无法清洗→安全保持 | P0（规则） |
| F1 | 观测陈旧/失步/通信异常 | 任意 | 连续帧近零差异、图像全黑/冻结、时延尖峰、状态与上一步完全重复、语言缺失 | 安全保持（重复上一条合法保持动作），等待新观测；不重试危险动作 | P0（规则） |
| F2 | 抓空/闭合失败 | Close/Contact | 闭合命令下开度降到「空夹」阈值（接近 0）且腕部无接触变化/EE 未抬升；$e_g$ 持续大 | ① 张开；② 小幅重对准（低差异序列偏移 ±5–10mm/±2°）；③ 再闭合（≤2 次）；再退回预抓取点 | P1（学习+规则） |
| F3 | 滑脱/掉物 | Lift/Carry | 开度回升、$e_g$ 突变、腕部光流尖峰、物体离开 ROI、EE 高度掉 | 重新闭合；若仍滑→退回预抓取重抓；降低搬运速度（限制 chunk 速度） | P1（学习） |
| F4 | 卡滞/碰撞/跟踪失败 | 任意 | 连续 k chunk EE 位移≪命令位移、关节/EE 跟踪误差↑、腕部光流近零、动作饱和 | 反向退让 1–2cm/数度，保持 0.2s，再重查询；必要时抬起再靠近 | P1（学习） |
| F5 | 放偏/释放失败 | Release/Place | 释放后目标区无变化/物体仍在腕部 ROI、释放前位置误差超阈、任务进度不增 | 重新抓取（若物体在手）或微调放置点重试（≤1 次）；无法确认目标则不干预 | P2（需目标视觉） |
| F6 | 进度停滞/阶段混乱 | 任意（任务级） | 阶段后验熵高、N 个 chunk 内阶段/进度无推进、反复重试失败、连续 F2–F5 触发 | 重查询底座（清空 chunk 惯性/使用不同动作历史）；超时则安全早停保留步骤分 | P2（学习+规则） |

- **确定性检查优先**：F0/F1 不进学习器，不依赖阶段，永远最先运行；它们成本低、误报可控。
- **学习模型**：窗口 W=24–32 帧（0.8–1.07s，与 chunk=30 对齐）；输入 $\psi_t$（约 60–120 维手写特征 + 可选小 CNN 对腕部 ROI 的 64 维嵌入）；模型 TCN（3 层，dilation 1/2/4，32 通道）或 1 层 GRU（hidden 64）；输出：各臂阶段后验 + 故障多头（只在有阶段门的头上校准）。参数量约 3–10 万，CPU 也可跑；INT8/ONNX 可选。
- **训练标签**：成功轨迹用 D.3 事件自动标注；失败轨迹（本地回放注入 + debug 槽位收集）用规则阈值/人工复核打故障标签；类不平衡用 focal loss / 样本权重；按任务留一验证（leave-one-task-out）检测过拟合。

### D.5 恢复原语库（全部复用 API 动作，不改形状）
| 原语 | 动作构造 | 时长/次数 | 触发 | 注意 |
|---|---|---|---|---|
| `SANITIZE` | 逐维 clip 到任务统计范围；限速；平滑首尾 | 每 chunk | F0 | 不改变动作键；夹爪 [0,4.5]；EE 每步增量≤演示 p99×1.5 |
| `HOLD` | 保持当前关节/EE 目标（或 q50 站姿），夹爪维持 | ≤0.3s | F0/F1/F4 | 避免大动作；等待新观测 |
| `REOPEN` | 夹爪命令置张开值（该任务 q90 张开命令，HangCup≈4.4） | 0.2–0.3s | F2/F3 | 抬离桌面/退出物体后再开，避免刮碰 |
| `MICRO_RETRY` | 张开 → 预抓取点 + 低差异偏移（±5–10mm、±2°）→ 闭合 | ≤2 次 | F2 | 偏移序列固定种子，防随机抖动；两次失败即退回 |
| `REGRASP` | 回到记录的关键帧（预抓取/抓取点）→ 重闭合 | ≤1 次 | F3 | 需要成功演示或在线缓存的关键帧；无缓存则退化为 HOLD+REQUERY |
| `BACKOFF` | 将 EE 目标反向移动 1–2cm/数度并保持 | 0.2–0.4s | F4 | 避免持续顶撞；随后重查询 |
| `REQUERY` | 不重置 episode；下一边界让底座基于新状态重出 chunk（可用短历史） | 1 次 | F4/F6 | 若底座状态依赖历史，记录历史清空/保留版本；避免频繁调用导致时延尖峰 |
| `PLACE_REPAIR` | 在释放前按视觉目标微调 EE（近目标时）；或重新抓取后重放 | ≤1 次 | F5 | 目标未确认则不触发；优先保守 |
| `SAFE_ABORT` | 停止大动作，回到 q50/中性站姿，保持夹爪 | ≤1 次 | F6 超时 | 保留已得步骤分；不能触发提前结束（除非接口允许） |

- **动作波形与预算**：干预只替换 chunk 中必要的步数，其余保持底座动作并做 2–3 步平滑过渡；必须保持 `(T_a,d)` 形状与 float32。整 episode 干预预算建议 $B=4$（初始 2，验证后调至 4–6），同一故障冷却 ≥3 chunks；成功轨迹上目标误干预率 ≤2%。
- **底座 chunk 固定问题**：`T_a=30`（1s）下，0.3s 重开+偏移+闭合可能跨 2 个 chunk → 用调度器状态跨 `get_action` 保持；若必须重新查询，需接受一次额外推理。**不要**在 metadata 中伪造可变长度。短 T_a（10/15/20）是否更利于恢复但损失长程一致性，作为 U1/E3 的对比项；若执行器支持不等长 chunk（待确认），按确认结果简化。

### D.6 校准与统计保证
- **分数**：$s_f(t)$ 为故障头 sigmoid 或规则 margin；取一块轨迹（chunk 边界对齐）中的聚合（如窗口最大/均值）作为校准分数。
- **分割 conformal**：在成功轨迹块集合 $\mathcal C_f$ 上定义非一致性分数 $v_i=s_f(\text{block}_i)$；取
  $$\hat q_f=\text{Quantile}_{\lceil (n+1)(1-\alpha_f)\rceil/n}\{v_i\},$$
  令 $\tau_f=\hat q_f$；若块间独立同分布，可给边际误报保证；**但轨迹时间相关且任务异质**，因此按任务分层 + 每任务最小块数（≥50 个成功 chunk），并在验证集检查经验 FPR。此保证只作近似，不宣称严格覆盖率。
- **目标 FPR**：影子阶段 $\alpha_f=0.05$，正式干预 $\alpha_f=0.01$；首版只启用 F0/F1（无需学习阈值），第二阶段启用 F2/F3，F4/F5/F6 依次。
- **验证集**：留出任务/留出 episode（按 episode 分组，禁止同 episode 泄漏）；报告逐任务 FPR/召回/延迟（从故障真实起点到诊断的 chunk 数）。
- **兜底**：若某任务在验证集 FPR >5% 或召回 <30%，该故障在该任务禁用（写进按任务白名单），只保留确定性 F0/F1。

### D.7 在线控制伪代码
```python
class DiagWrapPolicy:
    def __init__(self, base, token, cfg):
        self.base = base
        self.token = token
        self.cfg = cfg
        self.reset()

    def reset(self):
        self.t = 0
        self.hist = collections.deque(maxlen=self.cfg.W)
        self.sched = InterventionScheduler(self.cfg)  # budget/cooldown/pending
        self.keys = self.cfg.action_keys

    def get_action(self, obs):
        # 1) 底座（可能返回 chunk）
        A = self.base.get_action(obs)
        A = self._as_chunk_matrix(A)              # shape (Ta, d), float32
        # 2) 清洗（确定性 F0）
        A, bad = sanitize_and_limit(A, obs, self.cfg)
        # 3) 特征 + 规则故障 + 学习故障（仅在需要时）
        phi = extract_features(self.hist, obs, A, self.cfg)
        alerts = rule_faults(obs, A, self.hist, self.cfg)   # F0/F1
        if self.cfg.use_learned:
            z_phase, scores = self.diag.infer(phi)          # ONNX/TCN
            alerts += gated_learned_alerts(scores, z_phase, self.cfg)
        # 4) 调度：优先级 + 预算 + 冷却；影子模式仅记录
        decision = self.sched.decide(self.t, alerts, z_phase)
        self.log(self.t, phi, alerts, decision, A)          # 脱敏日志
        if decision.mode == "apply":
            A = apply_recovery(A, decision, obs, self.hist, self.cfg)
            A = smooth_boundary(A, self.hist, self.cfg)
        # 5) 更新历史与返回（保持 token）
        self.hist.append((obs, A, decision))
        self.t += 1
        return {"action": A, "meta": {"token": self.token}}
```
- **时钟**：`obs` 时间戳/`t` 以 30fps 对齐；若在线收到帧率/抖动变化，按真实时间换算 0.3s/1s 窗口。
- **日志**：每 chunk 记录 `t`、阶段后验摘要、故障分数/阈值、干预原语/结果、动作统计（均值/方差/范数/极值）、时延；**不记录 token**；日志异步写，避免阻塞 `get_action`。

### D.8 时延与工程约束
- 评测记录时延/抖动/动作统计；目标：wrapper 增量 p95 ≤15ms（最好 ≤5ms）、p99 ≤25ms；不改变底座动作分布到离谱（干预比例低）。
- 实现：特征提取用固定大小 numpy/预分配缓冲；腕部流用 96×96/128×96 灰度帧 + 稀疏特征（均值/方差/梯度/帧差）替代稠密光流；学习模型 ONNX Runtime 单线程或 torch eager 小模型（先基准）；避免每次 `get_action` 分配大数组、重复 resize、磁盘 IO、JSON 大对象；日志异步批量；warmup 50 次；GC 尖峰测试。
- 冗余：学习模型推理失败/超时 → 只保留 F0/F1 规则并 HOLD；绝不让 wrapper 异常冒泡导致评测中断。
- 遥测：本地离线跑 1000 次假 obs 压测；真机 shadow 记录 p50/p95/p99。

### D.9 失败注入（离线 + 真机 debug）
- 离线回放（无物理）：基于成功轨迹，人工改动作/观测模拟：夹爪闭合命令延后 0.5s（F2 近似）、闭合命令不闭合（F2/F3）、搬运段 EE 加小幅反向偏移（F3/F4）、重复上一帧观测（F1）、注入 NaN/越界（F0）、动作置零/重复（F4/F6）。记录检测延迟、误报、恢复后离线代理（动作与成功演示的偏差/阶段推进）。
- 真机 debug 槽位：记录真实失败与恢复后的轨迹（不改底座，先只观测）；用于补充标签和验证物理可行性。**离线注入不能替代真机验证**。
- 恢复原语的离线校验：恢复动作必须通过 C.4 全部合法性断言；不得超出任务统计范围；不得触发夹爪撞桌等明显危险模式（例如在未抬起时重开夹爪需检查 EE 高度）。可在仿真器（若官方提供 DAPTO 2）做初步安全检查；不把仿真结果当真实成绩。

### D.10 关键消融
- w/o U2（纯 WLA）vs 影子（只诊断不干预）vs 仅规则 F0/F1 vs 规则+学习 F2/F3 vs 全量；
- 阶段模型：无阶段（直接分类）vs percentile 标签 vs 事件标签；
- 阈值：固定阈值 vs 任务分位数 vs conformal；
- 资金约束：干预预算 0/2/4/6、冷却 1/3/5 chunks；
- 动作空间/底座：WLA-Base vs WLA-LoRA（若时间允许）；
- 统计口径：episode 级配对、3 seeds、置信区间（Wilson/bootstrap）；预注册主指标与停止条件。

## E. U3 ContactPhase 详解（P1，与 U2 共享事件标签）
- **问题**：BC 同一头吸收混合阶段；chunk 跨阶段造成动作模糊/接触时机漂移；percentile 阶段标注与真实接触错位（社区审计 9/32 任务）。
- **方案**：阶段识别器 $p_\phi(z_t^L,z_t^R\mid \xi_t)$（D.4 特征）+ 阶段条件化动作专家：用 FiLM 调制 action expert 的中间层（或把阶段嵌入拼到 action token 的条件里）；训练时用事件标签 + 阶段边界加权 loss；推理时阶段后验作为条件。共享底座权重，不按 task id 选专家。
- **与 U2 关系**：U2 用阶段门降低误报；U3 用阶段条件化降低故障本身。U3 若失败，U2 仍可独立成立（只依赖事件挖掘与规则/分类器）。
- **离线验证**：4 个锚点任务（ColorArrangement/HangCup/FoldTowel/PlugInEthernet）上固定参数预算对比：无阶段 vs percentile 阶段 vs 事件阶段；指标：动作 MAE（尤其接触段）、阶段 F1、chunk 内阶段一致性、离线成功代理（阶段完成率）。
- **风险**：强 VLA 已隐式编码阶段；阶段标签噪声；任务族差异大。若离线动作损失改善 <2% 且接触 F1 无提升，暂停 U3，不加到主提交。

## F. U4 GeoAnchor 详解（P2，研究）
- **输入**：head stereo rectified 图像 + 内参/双目 R/T（数据集有；评测端是否同标定未知）；目标：相对 EE 的 3D 子目标（抓取点/放置区中心）+ 置信度。
- **做法**：立体匹配/深度估计（或低成本单目深度 fallback）+ 任务无关分割/关键点（可蒸馏自大模型离线伪标签，在线用小模型）；投影到 base 系；与 EE 当前位姿拼成几何 token 注入 action expert/跨注意力；加入可达性/工作空间掩码；深度低置信区回退到 2D/腕部。训练增强：背景替换、随机干扰物、3D 平移/旋转重渲染（若能用 D435/深度）；保留原始数据不篡改标签。
- **可证伪指标**：标定一致性（重投影误差 ≤5px/3D 误差 ≤5mm）、未见位置/背景子集上的动作误差与成功率斜率、对深度缺失/反光物体的退化；若评测相机非同一立体对或无法确认标定，直接终止 U4（不要赌）。
- **为什么不是主线**：评测端缺失相机内外参与部分状态；透明/反光/小物体深度噪声；开发成本高、时延长；且头部已有 MolmoAct 类空间推理路线。
- **资源**：1–4 GPU；6 任务子集；分割/深度模型许可核对。

## G. U5 RecallVLA 详解（P3，可剪）
- 关键帧抽取：每个 episode 按阶段事件 + 每 1s 抽帧，目标 1–2M 帧；图像/状态/阶段嵌入（冻结小模型）；FAISS HNSW 索引。
- 推理：在阶段识别后检索 top-k（k=3–5）同任务/同阶段近邻，把近邻动作片段（对齐到当前 EE/物体相对坐标）作为先验拼接或残差注入 action expert；或作为候选 chunk 打分器（验证）。
- 预算：索引与检索必须在 +20ms p95 内完成；否则只保留离线候选重排。
- **剪枝条件**：离线动作误差无改善、或 p95 增量 >20ms、或实现复杂度挤占 U2 调试槽位 → 直接砍掉。本轮不分配主线资源。

## H. 12 周路线图与门禁

| 周 | 主线（U1/U2） | 辅线 | 门禁/交付 |
|---|---|---|---|
| 1–2 | 数据加载/AV1 解码；语义映射表；WLA-Base 离线回放；conformance 测试 v0 | U2 事件挖掘代码 | G0：conformance 全通过；负对照有效；p95 时延记录 |
| 3–4 | WLA LoRA smoke（2 任务×3 seeds）；6 锚点 replay；Repro Card | 阶段模型训练；故障标签 | G1：事件 F1≥0.85；阶段 macro-F1≥0.8；训练可复现 |
| 5–6 | 单任务 debug 影子模式（≥2 任务，各 ≥30 ep）；日志分析 | U3 离线阶段条件化原型 | G2：影子 FPR≤2%、p95 wrapper≤15ms、无非法动作 |
| 7–8 | 门控单任务 A/B（3 任务）；迭代阈值/恢复原语 | U4 标定验证（go/kill） | G3：至少 2/3 任务 ΔStep≥+5 或 ΔSuccess≥+5pp，且无负作用 |
| 9–10 | 扩展任务/鲁棒性；计分提交彩排；U3 若有效则合入 | U4 小规模离线；U5 仅探索 | G4：提交包冻结、端到端彩排、无 token 泄漏 |
| 11 | 多任务计分尝试（若规则/槽位允许）；收集日志 | 失败复盘 | 记录真实成绩与失败分布 |
| 12 | 下一轮灵感循环：更新 U 清单、修剪、发现新瓶颈 | — | 更新本两区；输出新假设与计划 |

> 门禁不通过的处理：G0 不通过禁止训练/提交；G1 事件不达标则 U2 缩到仅安全型 F0/F1/F4/F6；G2 误报超标降低启用故障集或提高阈值/延长确认；G3 无收益则停止 U2 干预，保留诊断与 U1 作为贡献；G4 不稳定则只交 U1 基线 + 诊断报告，绝不带病上计分。

## I. 实验矩阵（预注册草案）

| 编号 | 目的 | 数据/环境 | 对照 | 主指标 | 门槛/决策 |
|---|---|---|---|---|---|
| E1 | U1 语义回放/负对照 | 2 锚点 replay | 正确映射 vs 错相机/错语言/时间偏移/单位错 | 动作 MAE、夹爪 corr、负对照劣化幅度 | 正确映射显著优于错映射；否则查对齐 bug |
| E2 | 相机对应验证 | HangCup/ColorArrangement 图像+动作 | LH↔RH 交换；只用头 vs 只用腕 | 离线动作误差/模型 loss | 正确映射更优；否则更新 C.2 |
| E3 | WLA 微调 smoke | 2 任务×3 seeds | WLA-Base vs +LoRA | 离线 loss、显存、时延 | 24GB 可跑；可复现；loss 下降 |
| E4 | 事件挖掘 QA | 6 任务×20 ep，双人标注 | 算法事件 vs 人工 | F1、边界误差 | F1≥0.85、≤2 帧；否则改算法/缩任务 |
| E5 | 阶段识别器 | 6 任务 leave-one-task-out | 无阶段/percentile/事件标签 | macro-F1、ECE | F1≥0.8、ECE≤0.05；否则不进 U3 |
| E6 | 故障分类离线 | 回放注入故障 | 规则 vs 学习 vs 联合 | recall@FPR=1%、AUC | 各家族 recall≥0.7；否则只留规则故障 |
| E7 | 恢复原语离线 | 注入失败的成功轨迹 | 无恢复 vs 各原语 | 阶段推进/动作偏差代理、合法率 | 正向且合法率 100%；否则剔除原语 |
| E8 | 影子单任务 | debug 槽位，3 任务×30 ep | 仅日志不干预 | FPR、检测延迟、p95 增量 | FPR≤2%、p95≤+15ms；进 G3 |
| E9 | 门控 A/B | debug 槽位，3 任务，每臂≥30 ep（能更多则更多） | 纯 WLA vs DiagWrap | ΔSuccess、ΔStep、FPR、非法动作 | 2/3 任务 ΔStep≥+5 或 ΔSuccess≥+5pp；否则停 |
| E10 | U3 阶段条件化 | 4 任务离线 | 无阶段/percentile/事件阶段 | 动作 MAE、接触段误差 | 改善≥2% 或接触误差改善；否则暂停 U3 |
| E11 | U4 立体几何 | 6 任务 | 无几何 vs 几何；正确/交换相机 | 重投影、3D 误差、OOD 位置误差 | 标定一致且能降误差；否则 kill |
| E12 | U5 检索 | 离线 2 任务 | 无检索 vs top-k 残差/验证 | 动作误差、p95 时延 | 有增益且 <+20ms；否则剪 |

- 统计：E9 样本量按最小可检测 5pp 估算可能需 100+ episodes/臂；debug 槽位不足时，E9 作为**有偏的早期信号**，主证据依赖多任务离线 + 配对种子，不夸大显著性；报告 Wilson CI 与 bootstrap 差值 CI。所有主指标预注册，禁止事后换指标。

## J. 部署与提交工程清单
- [ ] Git 仓库锁定版本；`requirements.lock`/Docker 镜像；模型权重 SHA256。
- [ ] 干净机器冷启动：安装 → 加载 → 健康检查；无公网依赖（除允许的下载）。
- [ ] 推理服务：`run_server.py` 风格；N 端口（由评测告知 N）绑定 8765..；进程监控/重启策略；异常快速报错。
- [ ] 延迟预算：模型加载预热；首 chunk 延迟与稳态分开测；p95/p99、GC、网络序列化。
- [ ] 接口：`metadata`/`get_action`/`reset` 与 C.4 断言；`action` dtype/shape/键；token 双写；无多余键。
- [ ] 资源：显存峰值、CPU、共享内存/worker；并发多端口时显存隔离或单进程多路复用（按规则选择；**每端口独立进程**更符合模板，但需确认显存容量）。
- [ ] 日志：脱敏、轮转、异步；保留足够的诊断字段（时间、阶段、分数、原语、时延）供复盘；禁止 token。
- [ ] 回放工具：给定保存的观测轨迹可离线重跑策略，用于回归。
- [ ] 回归测试：C.4 + E1 负对照纳入 CI；每次改 checkpoint/阈值跑一遍。
- [ ] 提交包：README（如何启动、端口、依赖、耗时）；Repro Card；已知限制；不夸大未验证结论。

## K. 风险登记（影响/概率/缓解/触发器）

| ID | 风险 | 影响 | 概率 | 缓解 | 触发/停止条件 |
|---|---|---|---|---|---|
| R1 | 误报打断成功轨迹 | 高 | 中高 | 影子模式、conformal α、连续 k chunk、预算/冷却、阶段门；先 F0/F1 | 影子 FPR>2% 或 A/B 有任务退步>3pp → 回滚到更小启用集 |
| R2 | 相机映射/同步错 | 高 | 中 | E2 负对照；腕部/头部多配置；debug 槽位画面核对 | 正确映射不优于交换 → 停用对应相机 |
| R3 | pivot/waist 语义未知 | 中高 | 高 | A.3 统计核对；per-task 常数；向组委会确认；debug A/B 扰动中间维 | 中间维非平稳/影响大 → 逐任务回归预测或只用 base 4 维+固定中值 |
| R4 | WLA 复现/微调不稳 | 中高 | 中 | 24GB LoRA/action expert；2 任务 smoke；固定种子；fallback 小模型（如 ACT/DP，仅作对照） | 2 周内 smoke 不收敛/显存超 → 缩模型/换小底座，U1 仍成立 |
| R5 | 时延/抖动超限 | 中高 | 中 | 轻量特征、ONNX、异步日志、预算；离线 1000 次压测；分级降载（先砍学习模型→只规则→只 SANITIZE） | p95 增量>15ms 且优化无效 → 禁用干预，仅离线诊断 |
| R6 | 事件/故障标签噪声 | 中 | 中 | 人工 QA、双标注、跨任务留一、仅高置信任务启用 | 事件 F1<0.85 或某任务 FPR 超阈 → 该任务停用 |
| R7 | 过拟合 6 锚点/公开数据 | 高 | 中 | 保留 26 任务为 held-out；leave-one-task-out；不按任务名硬编码；简单可迁移特征 | 锚点涨、held-out 不涨 → 视为过拟合，回退 |
| R8 | debug 槽位稀缺/排队 | 中 | 中高 | 离线先筛选；每槽位预注册；影子与门控合并设计；日志最大复用 | 无槽位 → 只交 U1/离线证据，不用离线冒充真机 |
| R9 | 评测域差异（光照/干扰/相机参数） | 高 | 高 | 只做物理合理增强；不依赖标定；腕部/几何置信度门控；稳健裁剪/归一化 | OOD 子集退化明显 → 关闭依赖深度的分支 |
| R10 | 动作不规律/可信度扣分 | 中 | 中 | 限速、平滑、批量规范输出；监测动作范数/极值；干预比例上限 | 动作统计偏离演示/常量基线过大 → 收紧恢复幅度/禁用原语 |
| R11 | 规则/合规（token、数据使用、外部模型许可） | 高 | 低中 | 读飞书/问官方；不泄露 token；模型/LICENSE 清单核对；不碰评测端 | 不确定即默认不使用/上报，不冒险 |
| R12 | 恢复原语物理危险（撞桌/夹手） | 高 | 低 | 只在安全高度重开；小幅偏移；真机 debug 先观察；保守早停 | 任何异常物理行为 → 立即禁用该原语 |

## L. 修剪日志与开放问题

### L.1 修剪日志（本轮）
- **移除对象**：GFA-FedDHAS 2.1 的全部技术内容（姿态估计、联邦滤波/校准、相关公式与实验结论），不再作为活跃条目；仅保留其方法论：正式定义、可证伪假设、消融矩阵、风险登记、预注册口径。
- **移除候选（UniBot 内）**：从零大模型训练、端到端真机 RL、视频生成世界模型、多模型集成、纯仿真 RL、把 U5 当主线。
- **保留并加强**：U1、U2、U3；U4 作为可证伪研究；U5 可剪。
- **下一步修剪触发**：U3 离线增益<2%（暂停合入）；U4 标定不确定（终止）；U5 时延/收益不达标（砍）；U2 影子误报/时延不达标（降级）。
- **迭代原则**：本两区为跨轮状态；下一轮灵感词到来时，优先在现有 U1–U5 上加深/替换，除非出现更强假设，不重写无关旧对象。

### L.2 开放问题（带下一步动作）
| 编号 | 问题 | 当前处理 | 下一步 |
|---|---|---|---|
| Q1 | `cam_left_high/right_high` 与 `head_stereo_left/right` 对应及标定 | 假设对应；E2 负对照 | 用图像/动作对齐 A/B；问组委会；核对评测帧尺寸/视角 |
| Q2 | `pivot[3:6]` 语义与评测是否使用 | HangCup 恒 [0,0.15,0]；不映射 waist | 逐任务 stats 核对；debug 槽位扰动测试；问组委会 |
| Q3 | 步骤分公式/超时/动作频率 | 仅知 ColorArrangement 示例与部分完成度推测 | 向组委会确认；查飞书；看官方答疑 |
| Q4 | 执行器是否严格按 metadata `T_a`；能否不等长 chunk | 保守按固定 `T_a` 设计 | 读 `example_env.py` 全部实现；本地 mock 测试 |
| Q5 | `obs_delta_indices` 语义/历史帧构造 | 按 JSON 透明实现 | 读模板/文档；本地对比历史拼接 |
| Q6 | 评测 N 台/端口数/并发；单端口多路复用是否允许 | 按每端口进程 | 向组委会确认并发数量与硬件 |
| Q7 | 数据集 `tasks.parquet` 的任务指令原文 | 需解析 parquet | 装 pyarrow/pandas 或读 HF 预览，对齐 32 个 eval 任务名/指令 |
| Q8 | WLA 的具体 state/action 切片与 `action_mapping.py` | 仅读配置与适配器前段 | 读全 `action_mapping.py`/训练代码，跑 1 个 batch 打印键与 shape |
| Q9 | `lower_body` 15 维顺序与 `left_leg/right_leg/waist` 对应 | 按 README 假设 | 逐帧相关性/差值核对；写单测 |
| Q10 | 头部方案公开视频/论文/AI 报道 | 目前占位 | 持续跟踪 leaderboard/news；只记录可核实细节 |

## M. 来源账本（与想法区一致的核对入口）
- 赛事官网：https://unibot.unitree.com/ （首页、challenges.html、leaderboard.html、runs.html、profile.html）
- 提交协议：https://github.com/unitreerobotics/unibot_submission （README、README.zh、example/、policy/web_policy.py、PR #1）
- 官方数据集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；样例 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （README.md、meta/info.json、meta/stats.json；HangCup=1,043 episodes / 194,564 frames）
- 数据规模核对：https://kineticblocks.com/open-data/unitree-unibot-v1-challenge ；https://discuss.pytorch.kr/t/unifolm-wla-1-0-unitree-6b/11929
- 官方基座：https://github.com/unitreerobotics/unifolm-wla （docs/train_action_expert_en.md；`unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml`、`action_mapping.py`；`model_server/unifolm_wla_action_adapter.py`）；https://unigen-x.github.io/unifolm-wla.github.io/
- 官方世界模型：https://github.com/unitreerobotics/unifolm-world-model-action
- 新闻：https://tech.ifeng.com/c/8ueO0H1KMK7 ；https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html
- 社区（低置信）：https://github.com/palontologist/unibot-muscle-memory ；https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
- 检索日期：2026-12-27（UTC）；所有榜单数字与 stats 均为该日快照；后续变化以新日期重新记录。
<!-- ARTIFACT:END -->
