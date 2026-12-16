# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行.

<!-- IDEA:START -->
# 想法区 · U52（灵感词：腕部相机 / 主动交互 / 课程学习）

> 灵感驱动研究循环 · 新周期第 1 轮（2026-12-16）· 模拟人类研究者思考过程 · 承接 U51
>
> **本轮纪律：先核实，再发梦。** 三个灵感词（腕部相机 / 主动交互 / 课程学习）比 U51 的（在线学习 / 专利布局 / 热管理）具体得多——具体意味着可以直接被事实检验。动手前先联网翻完了 UniBot-V1 的接口规格（github.com/unitreerobotics/unibot_submission）、数据格式（HuggingFace 官方集合）与评分机制（官网 challenges 页），四个"意外"决定了本轮形状（来源与检索日期见产物区第 10 节）：
>
> **意外一：「腕部相机」不是"要不要装"，而是"怎么用好"。** 提交仓库观测目录里 `cam_left_wrist` / `cam_right_wrist`（480×640 RGB）是一等公民；官方 32 个数据集（LeRobot v3.0，30fps）同样是 head_stereo_left/right + wrist_left/right 四机位。「腕部相机」的灵感因此从"加传感器"改写为：现有 VLA 基线把 4 路 480p 图统一降采样塞进视觉塔，**接触时刻的视觉主权**（指尖-物体相对位姿、遮挡下的目标确认、未见物品的局部几何）在信息瓶颈处被抹平——这是廉价且没人吃透的增益面。
>
> **意外二（本轮最重要发现）：动作块内不可中断。** 接口规定 `get_action` 返回长度 T_a 的动作块，评测机"按序执行全部 T_a 步之后才再次调用"——一切「主动交互」（感知性动作、对人为干扰的退让、失败回抓）**只能在块边界发生**。「主动交互」的灵感被接口改写成一道权衡题：T_a 是"闭环频率 ↔ 延迟稳定性"的转换旋钮。而 README §6 明文：逐帧响应延迟及其波动、返回动作的统计规律会被记录，并可能与成绩一起公布——**延迟稳定性本身就是被评测的量**。这正是把 U51 的"热力学预算"修剪成"延迟预算"的理由：约束从物理层换到接口层，但"预算迫使稀疏化、会挤出关键检查"的结构完全同构（产物区最大风险 R483「T_a 三难」）。
>
> **意外三：官方演示数据里几乎没有泛化轴。** 32 任务 × ~1k episodes（共 32000 演示 / 169 小时）是标准条件下的遥操作演示；5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰，用户给定）在演示分布中覆盖不足。「课程学习」的灵感因此从常规"先易后难"改写为：**用课程引擎制造官方数据里没有的困难分布**——五轴难度参数空间 + 学习进度采样 + 特权 teacher→student 蒸馏 + 失败轨迹自动重演成难例。
>
> **意外四：榜单与运行记录页面均为 "Coming Soon"。** "榜首成功率不到 30%" 来自用户给定信息，公开渠道无法核实——按"内部/预赛信息"处理并在产物区标注。Unitree 自家开源的 UnifoLM-WMA-0（世界模型-动作双模式：仿真引擎 + 策略增强，权重与训练/推理代码齐备）是现成的 VLA/WM 混合基座，其部署形态（服务器推理 + 机器人客户端，action_horizon=16、control_freq=15Hz）与本赛事 API 同构，直接入选基线。
>
> **对 U51 的修剪**（深化而非推倒）：证书市场 / 声明注册表 / 热力学预算 / 期权结算整体存档——它们与"平均成功率 + 步骤分"的真实评分机制不耦合，且无真实机队支撑。保留两颗种子：① **在线学习 → 评测期内的 TTA-lite**（受可信度审查约束的保守自适应）；② **"预算迫使稀疏化"的结构直觉 → 延迟预算 SLO 工程**。声明链、热力学、HRC 全部剔除。
>
> **三词的化学反应**：腕部相机给"看得准"（接触时刻主权），主动交互给"用动作买信息"（块边界的 VoI 决策），课程学习给"训得出难例分布"（五轴难度旋钮）。合成本轮主攻假设——**U52 双速双流（Two-Speed Dual-Stream, TSDS）**：慢速大模型在服务器上出粗动作块，腕部流在块边界做 VoI 门控与局部修正，训练由五轴课程引擎供弹。榜单头部卡在 <30% 的三个失分面（遮挡、干扰、未见物品），恰好每个都被一颗灵感词正中。
>
> **问题归纳**：
> 1. **接触细节在视觉塔信息瓶颈处被压掉**：腕部 480×640 原生分辨率未被分级利用，未见物品与遮挡场景缺乏近距离证据。
> 2. **块内开环**：T_a 步内无法响应干扰物移入 / 人手伸入 / 抓取滑脱；接口静态声明 T_a，无块内中断通道。
> 3. **泛化轴数据缺口**：官方演示 = 标准条件，泛化能力只能靠自造分布（仿真 / 增强 / 失败重演）。
> 4. **延迟抖动双重伤害**：既伤控制质量，又伤 §6"可信度"评分；N 端口（8765…8765+N−1）并发会互相挤兑 GPU。
> 5. **通才赛道负迁移**：单模型 32 任务横跨精插（PlugCharger / PlugInEthernet）、软物（FoldTowel / ZipUp）、堆叠排列（StackBowls / PaperCupStacking）、液转（SyringeWaterTransfer / PourOutMedicine）四大任务族，均匀混合训练互相拖累。
>
> **解法构想（5 点，详见产物区清单）**：I52-1 腕部 Fovea 双流（阶段门控双分辨率 + 跨视角一致性）；I52-2 块边界 VoI 感知动作（抬头/低头/回抓/轻推/退让五原语，世界模型短程 rollout 估计信息价值）；I52-3 五轴泛化课程引擎（LP 采样 + 特权蒸馏 + 失败重演）；I52-4 延迟 SLO 分块服务（单权重多会话 + 变块策略 + 队列隔离）；I52-5 TTA-lite（块边界熵最小化，限轻量头、限步长，保延迟平稳）。
>
> **一句话押注**：把「块边界 VoI 门控的腕部双流」押为最高杠杆——它同时吃掉遮挡 / 干扰 / 未见物品三个失分面，且完全落在接口自由度（obs 选择权 + T_a 声明权 + 非连续帧堆叠）之内。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 52. 双速双流腕部主权方案 · Two-Speed Dual-Stream (TSDS) · UniBot-V1 通才赛道 · WristFovea 腕部 Fovea 双流 · BlockBoundary-VoI 块边界感知动作 · GenAxisCurriculum 五轴泛化课程引擎 · LatencySLO 延迟预算分块服务 · TTA-lite · U52

**动机**: U51 的证书市场 / 热力学 / 期权超结构与真实赛事评分机制（平均成功率 + 步骤分）不耦合，本轮整体存档；保留两颗种子（在线学习 → TTA-lite；"预算迫使稀疏化" → 延迟 SLO）。U52 面向 UniBot-V1 真机通才赛道，提出 TSDS：**慢速 VLA 大模型在服务器出粗动作块，腕部双流在块边界做 VoI 门控与局部修正，训练由五轴泛化课程引擎供弹**。三个灵感词分别攻击榜单头部（<30%，用户给定）的三个失分面：腕部相机 → 遮挡与未见物品；主动交互 → 干扰物与人为干扰；课程学习 → 泛化数据缺口与任务负迁移。

**符号继承**: U51 定义 126–136、U50 120–125、U49 114–119、U48 114–119、U47 108–113 仅在编号上承接，其证书结构本轮不再引用（已存档）。新增符号：观测四元组 o_t=(o_h, o_w, o_p, ℓ)（头双目 / 双腕 / 本体 / 指令）；腕流编码器 E_w 与阶段门控 σ_φ；感知动作词汇 𝒫；VoI 算子 U(p)；世界模型 WM（UnifoLM-WMA-0 仿真模式）；块长 T_a、控制频率 f_ctrl、闭环周期 τ_c=T_a/f_ctrl；延迟分位数 lat_p50/p99 与 SLO 上限 L_SLO；五泛化轴 ξ∈{pos, distractor, bg, unseen, human} 与难度 d_ξ；学习进度 LP_ξ；失败重演缓冲 𝒟_hard；评分 S=w_s·mean_success+w_p·mean_step。

### 0. 赛事事实底座（联网核实 · 检索日期 2026-12-16）

| # | 事实 | 来源 | 状态 |
|---|---|---|---|
| F1 | 赛事定位：具身智能大模型泛化操作评测，单模型多任务，真机统一评测 | unibot.unitree.com 首页 | ✓ 核实 |
| F2 | 32 真机桌面任务 / 32000 演示 / 169 小时；每任务设得分点（满分 100） | challenges.html | ✓ 核实 |
| F3 | 排行榜按平均成功率与步骤分综合排序；榜单与运行记录页均 "Coming Soon" | index / leaderboard / runs.html | ✓ 核实（无公开名次） |
| F4 | 提交流程：注册→提交模型→预约测试→本地部署 observation→action API→平台连真机评测→自动计分 | challenges.html "How to Submit" | ✓ 核实 |
| F5 | 接口：policy 类（metadata/get_action/reset），PolicyService 服务，评测机为 client；control_space="joint"或"ee"互斥；动作含双臂+双夹爪+pivot[7] | github unibot_submission README | ✓ 核实 |
| F6 | **观测目录含 cam_left_wrist / cam_right_wrist（480×640 RGB）与头双目**；obs_delta_indices 的键决定传哪些观测、值决定时间堆叠（偏移≤0、严格递增、**允许非连续**如 [-10,-5,-2,0]）；image_resize 由评测端先缩放 | 同上 + example_policy.py | ✓ 核实 |
| F7 | **动作块语义：返回长度 T_a 的块，评测机按序执行完整个块后才再次调用**；action_chunk_size 在 metadata 中静态声明 | 同上 README §3 | ✓ 核实 |
| F8 | **N 台测试机器人 → N 个连续端口 8765…8765+N−1**；可每端口独立进程（N 份权重）或多端口共享单模型（须并发+会话隔离） | 同上 README §5 | ✓ 核实 |
| F9 | **交互质量与可信度：逐帧响应延迟及波动、返回动作统计规律会被记录，并可能与成绩一起公布** | 同上 README §6 | ✓ 核实 |
| F10 | 官方数据：32 个 LeRobot v3.0 数据集（各 ~1k episodes）；以 G1_Dex1_HangCup 为例：30fps、4 机位（head_stereo_left/right + wrist_left/right）、480×640 AV1、194,564 帧 / 8.8GB、Dex1 夹爪 1-DOF（5.5 开→0 合）、apache-2.0 | HF collection + 数据卡 | ✓ 核实 |
| F11 | Unitree 自研基座：UnifoLM-WMA-0（世界模型-动作双模式：仿真引擎+策略增强；Dual 版在 5 个 G1/Z1 Dex1 数据集后训练；CC BY-NC-SA 4.0）；UnifoLM-WLA-1.0-Base（apache-2.0，**模型卡为空**）；UnifoLM-VLA/VLM-Base | HF 模型卡 + unifolm-world-model-action README | ✓ 核实 |
| F12 | WMA 官方部署参考：服务器推理 + 机器人客户端，robot_client.py 参数 action_horizon=16、exe_steps=16、control_freq=15（→ 块执行 ~1.07s） | 同上 README | ✓ 核实 |
| F13 | 详细规则（飞书两份文档） | challenges.html 内链 | ✗ 前端渲染无法抓取，正文未核实 |
| F14 | 榜首平均成功率 <30%；5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰） | 用户给定 | ⚠ 未在公开渠道核实 |

**任务族分组**（由 32 个数据集名归纳，用于课程分组抗负迁移）：① 精插/连接（PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine）；② 容器收纳（StoreCups、StoreEarphones、StorePaddle、ToolboxStorage、PackBag、PackDoll、PackPhone、OrganizePencilCase、OrganizeStationery、OrganizeBookshelf、OrganizeTools）；③ 堆叠排列/分类（StackBowls、PaperCupStacking、ColorArrangement、ArrangePlates、ArrangeTestTubes、SpellRobot、FruitSorting、FruitCollection、ConveyorSorting、PickOutBatteries）；④ 柔性/挂放（FoldTowel、ZipUp、HangCup、RemovePinnedNote、PlacePhotoFrame、Unlock）。

### 1. 头部方案瓶颈分析（榜单未公开，按基线架构推断；F3/F14 标注）

- **B1 腕部视角利用不足**：OpenVLA / π0 式基线把 4 路 480p 统一降采样进视觉塔；腕部流（arXiv:2402.10329 UMI 证明腕部视角对抓取具有准不变性）的接触细节被信息瓶颈抹平。遮挡（干扰物）与未见物品几何的判别证据恰在腕部视角。
- **B2 块内开环 vs 延迟稳定两难**：T_a 大 → 延迟平稳、开环漂移与干扰响应差（τ_c=T_a/f_ctrl 下界）；T_a 小 → 闭环强但每块一次 ~100ms 级推理，延迟波动直接进 F9 可信度评分。官方 WMA 参考值（T_a=16, f=15Hz）意味着 ~1s 盲区。
- **B3 反应式行为缺失**：人为干扰（F14）需要在块边界主动退让/重规划；通才 BC 模型对分布外干扰只会"继续执行"。
- **B4 泛化轴数据缺口**：F10 的 32000 演示全部为标准条件；五轴泛化（F14）只能靠自造分布，头部方案若无系统化课程引擎，泛化分项必然塌陷。
- **B5 任务族负迁移**：32 任务横跨精插/软物/堆叠/液转，均匀混合使精插类（PlugCharger）与软物类（FoldTowel）互相拖累。

### 2. 创新点清单（持续迭代 · 本轮 I52-1~I52-5 · 每点：动机/差异/可行性/资源/步骤/风险）

**I52-1 WristFovea 腕部 Fovea 双流**
- **动机**：接触时刻的判别证据（指尖-物体相对位姿、遮挡确认、未见物品局部几何）集中在腕部视角；统一降采样把它抹平（B1）。
- **与现有差异**：官方接口已传腕图，但据 F10/F11 推断现有基线均未做"阶段门控双分辨率"——接近/接触段以 224² 高分辨率进交叉注意力，转移段降为 64² 省算力；另加跨视角一致性辅助损失 L_xview（头/腕投影对齐，UMI 式腕部准不变性，arXiv:2402.10329）。
- **可行性**：高。纯模型侧改动，落在 F6 的 obs 选择权与 image_resize 自由度内；预训练分布（F10 四机位）里腕相机本就齐全。
- **所需资源**：官方 32 数据集；单节点 8×A100/H100 微调 3–5 天；无新硬件。
- **落地步骤**：① 在 WMA-0-Dual / π0 复现上接腕流编码器；② 训练阶段分类器 σ_φ（approach/contact/transfer）；③ 加 L_xview 联训；④ 消融对比（±腕流、±门控）。
- **风险**：阶段分类器在未见物品上失准（R476）；腕相机外参个体差异（R480）。

**I52-2 BlockBoundary-VoI 块边界感知动作**
- **动机**：F7 决定一切主动交互只能在块边界发生；干扰与人手场景（F14）需要"用一步动作买信息/买安全"（B2/B3）。交互感知（arXiv:1604.03670）与主动感知（Bajcsy 1988）思想在"块边界 + 步骤分计价"约束下的具体化。
- **与现有差异**：把感知动作显式建模为五原语 𝒫={抬头(pivot pitch+), 低头(pivot pitch−), 双臂回缩回抓, 单物轻推 nudge, 退让 retreat}，用世界模型 WM 短程 rollout 估计 VoI（U(p)=Ê[V(s′)|s,p]−V(s)−c_step），仅当 max_p U(p)·ρ>0 时用感知动作替换块尾一步；人为干扰时人手检测置信驱动 retreat+重规划。现有方案无一在"块边界"这个离散决策点做 VoI 门控。
- **可行性**：中高。VoI 依赖 WM rollout 保真度；退化路径：用学习出的轻量 V 代理替代 rollout（蒸馏），延迟 ~40ms。
- **所需资源**：UnifoLM-WMA-0（仿真模式）或自训轻量 world model；自采"干扰-退让"演示 ~5–10h。
- **落地步骤**：① 采集/合成干扰场景数据；② 训练人手检测与碰撞风险头；③ WM rollout VoI → 蒸馏 V 代理；④ 在本地复现 F7 语义的评测脚本里验证触发率与误触发率。
- **风险**：WM rollout 成本与失真（R477）；误触发浪费步骤分（消融项）；块内 0.13–0.27s 盲区不可消除（诚实下界，R483）。

**I52-3 GenAxisCurriculum 五轴泛化课程引擎**
- **动机**：官方演示 = 标准条件（B4）；五轴泛化必须自造分布；32 任务负迁移需分组（B5）。
- **与现有差异**：不做"先易后难"单一课程，而是**五轴难度参数空间 ξ×d_ξ + 学习进度采样** P(τ,ξ,d)∝exp(β·LP_ξ(τ))（Teacher-Student Curriculum Learning 框架，arXiv:1707.00183）+ **特权 teacher→student 蒸馏**（teacher 见干扰物位置/人手轨迹，student 只见标准观测）+ **失败重演**（失败轨迹自动重演+域随机化+干扰注入 → 𝒟_hard，按 LP 反比注入）。任务族四分组（第 0 节）做课程分组、族间渐进混合。
- **可行性**：高。全部离线训练侧改动；自造数据用官方数据统计先验校准（避免"太假"，R481）。
- **所需资源**：仿真（MuJoCo/Isaac 复现 4 个代表性任务）或真机域随机化重演；teacher 训练多 ~1×GPU·天。
- **落地步骤**：① 定义五轴难度参数与注入算子；② 跑 LP 采样闭环；③ 特权蒸馏；④ 失败重演流水线；⑤ 任务族分组消融。
- **风险**：自造分布与官方评测分布偏差（R481）；课程超参敏感。

**I52-4 LatencySLO 延迟预算分块服务**
- **动机**：F9 把延迟稳定性变成被评测的量；F8 的 N 端口若每端口独立进程 = N 份权重，成本高且抖动大（B2）。
- **与现有差异**：单权重多会话后端（per-port 会话状态 S_i 隔离：KV cache/历史栈/reset 标志；micro-batch 合帧；令牌桶+优先级抢占）+ **T_a 联合目标** J(T_a)=E[success]−λ_L·E[max(0,lat_p99−L_SLO)]−μ·R_ol(T_a)（R_ol∝T_a·λ_haz 为块内开环风险）+ **接触守卫轨迹整形**（把闭环意图预编译进块内轨迹形状：收敛段+滑脱预补偿——接口内唯一的"块内闭环"手段）。
- **可行性**：高。工程侧为主；T_a* 经验值 2–4（15Hz 下 τ_c≈0.13–0.27s），由 S2 扫描确定。
- **所需资源**：单台 H100 推理服务器（N=3 端口共享）；vLLM 式批处理工程。
- **落地步骤**：① PolicyService 共享后端改造；② KV 增量编码与 flow 少步蒸馏（推理 ≤110ms p50）；③ T_a 扫描定 T_a*；④ 压测 N 端口并发延迟分布。
- **风险**：并发互扰（R479）；metadata 静态声明导致 T_a 不可在线调整（接口硬约束，R483）。

**I52-5 TTA-lite 评测期测试时适应（U51 种子移植）**
- **动机**：U51"在线学习"的落地残核：评测现场的光照/背景/物品个体差异与训练分布有偏，块边界是天然更新点。
- **与现有差异**：Tent 式熵最小化（arXiv:2006.10726）但**严格受限**：只更新轻量适配头（LoRA r≤8 / LayerNorm 仿射）、每块至多一步、步长上限 η_max、触发条件为腕流预测熵连续 k 块超高。合规设计：更新在评测机等待响应的间隙内完成（延迟零增）、动作输出受步长限制平滑（不触发 F9"统计规律异常"审查）。
- **可行性**：中。收益预估 +1–2pt，存在被审查误伤的理论风险（R478），保留一键回退开关。
- **所需资源**：无额外；与 I52-1/I52-4 共享基础设施。
- **落地步骤**：① 本地模拟分布偏移验证增益；② 限幅合规审查（延迟/动作统计双指标）；③ 默认关、压测后开。
- **风险**：可信度审查误伤（R478）；灾难性遗忘（限轻量头+低学习率）。

### 3. 形式化定义（U52 定义 137–143，编号承接 U51 定义 136）

**定义 137（双流令牌化与阶段门控）**: 头流 E_h(o_h) 增量编码（KV cache）；腕流按门控 g_t=1{max σ_φ(o_t)≥θ_φ} 分辨率切换：接触/接近段 224²，转移段 64²。腕流 token 经交叉注意力注入动作解码器。辅助损失：
$$\mathcal L_{xview} = \big\| P_h(E_h(o_h)) - P_w(E_w(o_w)) \big\|_2^2,$$
其中 P_h/P_w 为共享的物体质心投影头。总损失 L = L_BC + λ_x·L_xview。

**定义 138（块边界 VoI 感知动作）**: 块边界时刻 t_k（每 τ_c=T_a/f_ctrl 秒一次），感知动作价值
$$U(p) = \hat{\mathbb E}_{s'\sim WM(\cdot|s,p)}[V(s')] - V(s) - c_{step},\quad p\in\mathcal P,$$
触发 max_p U(p)·ρ > 0（ρ≈0.7 保守系数，补偿 WM 失真）时在下一块开头插入 p（替换块尾一步，T_a 不变）。人为干扰：人手置信 ĥ(t) 与最小距离 d̂，碰撞风险 P_col=σ(a·ĥ+b/d̂)>θ_h 时下一块首步为 retreat+重规划。**诚实下界**：块内 (0, τ_c) 为盲区，干扰响应延迟下界 = τ_c。

**定义 139（五轴泛化课程）**: 难度空间 (ξ, d_ξ)∈Ξ×[0,1]。采样分布
$$P(\tau,\xi,d_\xi) \propto \exp\big(\beta\,\mathrm{LP}_\xi(\tau)\big),\quad \mathrm{LP}_\xi(\tau)=\mathrm{EMA}\big[\Delta\,\mathrm{success}(\tau,\xi,d_\xi)\big].$$
特权蒸馏：L = L_BC + λ·KL(π_student(o) ‖ π_teacher(o, s_priv)) + λ_x·L_xview。失败重演：fail 率 > θ_f 的 (τ,ξ,d) 自动重演+域随机化 → 𝒟_hard，注入权重 ∝ 1−LP。

**定义 140（延迟-块长联合目标）**:
$$J(T_a) = \mathbb E[\mathrm{success}(T_a)] - \lambda_L\,\mathbb E[\max(0, lat_{p99}-L_{SLO})] - \mu\,T_a\,\lambda_{haz},$$
T_a 在 {1,…,16} 离集上于部署前定死（F7 接口静态声明）；τ_c=T_a/f_ctrl。

**定义 141（单权重多会话并发服务）**: N 端口共享单份权重；会话状态 S_i=(KV_i, stack_i, reset_i) 严格隔离；调度：micro-batch 合帧 + 每会话令牌桶 + 优先级抢占，保证 lat_p99 ≤ L_SLO（目标 180ms）。内存 O(1) 份权重替代 O(N) 份。

**定义 142（TTA-lite 约束更新）**: 触发 H(π(·|o_t)) > θ_H 连续 k 块时，
$$\theta \leftarrow \theta - \eta\,\nabla_\theta\, \mathcal H\big(\pi_\theta(\cdot|o_t)\big),\quad \eta\le\eta_{max},\ \theta\in\Theta_{light},$$
Θ_light 为 LoRA(r≤8)+LayerNorm 仿射参数集；更新在响应等待间隙完成（延迟零增）。

**定义 143（评分期望与增益分解）**: S = w_s·mean_success + w_p·mean_step（权重未公开）。工作假设（由消融验证）：ΔS ≈ Σ_k ΔS(I52-k) + Σ_{k<l} ΔS_{kl}（交互项集中于 I52-1×I52-2 共享腕流）。

### 4. 算法

**算法 U52-TSDS（部署侧：提交 policy 类 + 共享后端）**

```python
class TSDSPolicy:  # 每端口一个实例；后端共享（定义 141）
    metadata = dict(control_space="ee",
        obs_delta_indices={"observation.language":[0],
            "observation.images.cam_left_high":[-6,-3,0],      # 非连续稀疏堆叠（F6）
            "observation.images.cam_left_wrist":[-2,-1,0],
            "observation.images.cam_right_wrist":[-2,-1,0],
            "observation.state.*":[-2,0]},                     # 实际逐键声明
        image_resize={"cam_*_high":[240,320], "cam_*_wrist":[224,224]},
        action_chunk_size=T_A_STAR)                            # 定义 140 扫描定值，2~4

    def get_action(obs):                                       # 评测机仅在块边界调用
        S = session_state(port)                                # KV cache / 历史栈隔离
        g = phase_gate(obs, S)                                 # 定义 137
        tok = encode(head=inc_kv(obs.high, S), wrist=fovea(obs.wrist, g))
        chunk = VLA.decode(tok, lang, S.KV)                    # 慢速环：flow 少步蒸馏
        if (p := argmax_p VoI(p, obs, V_proxy)) * RHO > 0:     # 定义 138，ρ 保守系数
            chunk = [PRIMITIVE[p]] + chunk[:-1]                # 块边界感知动作
        if P_col(obs) > THETA_H:                               # 人为干扰
            chunk = [RETREAT] + replan(obs, S)
        chunk = contact_guard(chunk, obs.wrist)                # 块内闭环意图预编译（守卫轨迹整形）
        tta_step_async(obs)                                    # 定义 142：等待间隙内更新
        return {"meta.token": TOK, "action.*": chunk}          # T_a 与 metadata 声明一致

    def reset(): session_state(port).clear()                   # F5 接口要求
```

**算法 U52-GAC（训练侧：五轴课程引擎）**

```python
def GAC_epoch(student, teacher, LP, D_official, D_hard):
    tau, xi, d = sample softmax(beta * LP)                     # 定义 139：LP 驱动采样
    B  = rollouts(tau, xi, d, D_official, D_hard)              # 仿真/真机重演 + 域随机化
    a_priv = teacher(B.priv_obs)                               # 特权：干扰物位置/人手轨迹
    loss = BC(B) + lam * KL(student(B.obs) || a_priv) + lam_x * L_xview(B)
    student.step(loss)
    LP.update(tau, xi, d, success_delta=B)                     # EMA 学习进度
    if fail_rate(tau, xi, d) > THETA_F:
        D_hard.add(replay_augment(B))                          # 失败重演成难例
    if family_mix_schedule(tau):                               # 任务族渐进混合（抗 B5）
        swap_group(tau)
```

### 5. 复杂度与延迟预算（单块，H100）

| 组件 | 延迟 p50 | 备注 |
|---|---|---|
| 头流编码（KV 增量） | ~35ms | 240×320×2，非连续堆叠 3 帧 |
| 腕流编码（接触段 224²×2） | ~12ms | 转移段 64² 时 ~4ms |
| VLA 动作解码（flow 4 步蒸馏） | ~55ms | π0 式 flow matching 少步采样（arXiv:2410.24164） |
| VoI/V 代理（块边界触发） | ~40ms | 蒸馏轻量头；WM rollout 仅训练/标定时用 |
| 通信+序列化 | ~5ms | msgpack/websockets（F5） |
| **合计** | **~110ms p50 / 目标 ≤180ms p99** | T_a*=2~4 → τ_c≈0.13~0.27s @15Hz |
| 训练 | 8×H100 × 3–5 天 | 官方 32 数据集 + 课程合成 |
| 推理服务 | 1×H100，N=3 端口共享 | O(1) 份权重（定义 141） |

### 6. 正确性论证

**命题 43（VoI 门控的期望非负性）**: 设 (i) WM/V 代理对 s′ 的估值无偏（或偏差 ε 经 ρ 补偿后 |ερ|<|min_p U(p)|），(ii) 感知动作后至少剩一个完整决策块（T_a≥2 保证），(iii) c_step ≤ min_p ΔV(p)。则插入感知动作后的期望评分不减：E[S|gated] ≥ E[S|plain] − P(误触发)·c_step。证明：VoI>0 的事件上期望增益非负，误触发损失被 c_step 与保守系数 ρ 控制。∎（假设 i 在真实评测中仅近似成立——这正是 ρ<1 存在的理由。）

**命题 44（最优块长存在性）**: J(T_a) 定义在有限集 {1,…,16} 上，必有最大值；成功项随 T_a 先增（延迟稳定性改善、块数减少）后减（R_ol∝T_a 开环风险线性增长），故在中等干扰率 λ_haz 下存在内点最优 T_a*∈[2,4]（由 S2 扫描实证）。∎

**命题 45（课程采样的有偏收敛）**: 在每个 (τ,ξ,d) 成功率曲线单峰且对 d Lipschitz 的条件下，LP 采样使被采样对的平均成功率收敛到含 √β 偏置的邻域（Teacher-Student Curriculum Learning 框架，arXiv:1707.00183 的标准结果）；特权蒸馏不改变采样分布，仅降低每对的方差。∎

### 7. 实验设计

- **S0 接口冒烟**（1 天）：ExamplePolicy → TSDSPolicy 替换，run_server.py + run_client.py 全绿（token 逐步通过、无 ACTION REJECTED）；N=3 端口并发压测 1h，记录 lat p50/p99/CV。
- **S1 基线**（1 周）：WMA-0-Dual 全量微调（32 数据集 1 epoch）、π0 式复现、OpenVLA 微调；统一在本地 G1（自备/租赁）+ 官方测试时段小规模验证。
- **S2 消融**（2 周，本地 32 任务 × 5 轴 × 20 trials）：±腕流、±门控、±课程、±TTA、±共享后端；T_a∈{1,2,4,8,16} 扫描定 T_a*。
- **S3 提测**：官方预约时段全量评测；产出平均成功率、步骤分、五轴分项、延迟分位数。
- **预期结果**（*假设值，非实测*）：基线 mean success 18–25%（对应"榜首<30%"）；+I52-1 → +3–6pt（unseen/bg 轴显著）；+I52-2 → +2–5pt（human 轴 +8–12pt，退让行为）；+I52-3 → +4–8pt（unseen 轴）；+I52-5 → +1–2pt；延迟 p99 从基线 ~400ms 降至 ~180ms，延迟 CV 减半（可信度项受益）。消融需重点验证 ΔS_{1,2} 交互项非负（定义 143）。
- **判停准则**：若 S2 中 I52-2 在 human 轴增益 <2pt 且误触发率 >15%，则退化为纯 retreat 规则（保留 80% 收益、砍掉 90% 复杂度）。

### 8. 风险登记 R476–R483（承接 U51 R453–R475，编号连续）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R476 阶段门控在未见物品失准 | 腕流带宽错配，接触段细节丢失 | 中高 | σ_φ 温度退火 + 接触段滞回 + 转移段默认低带宽 |
| R477 WM/V 代理失真 | VoI 误触发感知动作 | 中高 | 保守系数 ρ=0.7 + 蒸馏 V 代理 + 误触发率监控 |
| R478 TTA 触发可信度审查（F9） | 成绩被降权/标注 | 低中 | 限轻量头+η_max+等待间隙更新；默认关闭，压测后开 |
| R479 N 端口批处理互扰 | 延迟尖刺进可信度评分 | 中 | 会话隔离+令牌桶+micro-batch 上限+压测 |
| R480 腕相机外参个体差异 | 腕流跨机泛化差 | 中 | EE 帧对齐输入 + 在线外参微调（低成本） |
| R481 自造分布与官方评测分布偏差 | 课程增益高估 | 中高 | 按官方数据统计先验校准注入强度；留"无合成"对照 |
| R482 WMA-0 许可（CC BY-NC-SA） | 商业化受限；赛事用途通常可 | 低 | WLA-1.0（apache-2.0）作备胎基座 |
| **R483 最大风险：T_a 三难** | **接口静态声明块长 → 大块稳延迟但块内开环（盲区 τ_c 下界），小块闭环强但推理频率高、延迟波动大且伤 F9 可信度** | **高** | T_a*=2~4（S2 实证）+ 接触守卫轨迹整形（把闭环意图预编译进块内形状）+ retreat 原语前置 + 延迟 SLO 队列隔离。诚实下界：块内 0.13–0.27s 盲区**不可消除**，只能压缩其危害——这是 U51"热力学预算挤出关键检查"在接口层的同构再现，只是这次我们提前看见了它 |

### 9. 风险累计谱系

- U47→U48→U49→U50→U51：采样偏差 → 金融定价 → 实时风险状态 → 场景图迁移上界 → 流式证书（已存档，保留方法论：预算迫使稀疏化）。
- **U51→U52**：物理热力学预算 → **接口延迟预算**。同一结构直觉（预算迫使稀疏化、会挤出关键检查）从物理层迁移到接口层：U51 的"锚点被挤出"变成 U52 的"闭环频率被 T_a 锁死"。U52 的进步在于：预算**可实测**（延迟分位数）、约束**写进评分**（F9）、且存在**预编译式绕道**（接触守卫轨迹整形）。下一轮（U53）若灵感词落在"双手协调 / 力反馈 / 世界模型蒸馏"方向，应优先攻击块内盲区的剩余风险与双臂接触丰富的任务族①④。

### 10. 来源与检索日期（全部 2026-12-16）

1. https://unibot.unitree.com （首页：赛事定位、排行榜入口）
2. https://unibot.unitree.com/challenges.html （32 任务 / 32000 演示 / 169h / 得分点 / 提交流程 / 规则文档链接）
3. https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html （均 "Coming Soon"）
4. https://github.com/unitreerobotics/unibot_submission （README：接口/观测/动作/块语义/N 端口/可信度条款；example_policy.py：非连续堆叠与 image_resize 实例）
5. https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 个 G1_Dex1_* 数据集）
6. https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （LeRobot v3.0 格式细节、四机位、Dex1 夹爪约定）
7. https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base 与 https://github.com/unitreerobotics/unifolm-world-model-action （世界模型-动作双模式、部署参考参数）
8. https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base （模型卡为空，apache-2.0）
9. 规则文档（飞书，前端渲染无法抓取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中） / https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英）
10. arXiv（经 arXiv API 逐条核验标题）：π0 = 2410.24164；OpenVLA = 2406.09246；RDT-1B = 2410.07864；UMI（腕部视角）= 2402.10329；Diffusion Policy = 2303.04137；ACT = 2304.13705；GR00T N1 = 2503.14734；Real-Time Execution of Action Chunking Flow Policies = 2506.07339；Tent（TTA）= 2006.10726；Teacher-Student Curriculum Learning = 1707.00183；Interactive Perception = 1604.03670。
11. 经典文献（凭文献常识引用，未联网核验）：Bajcsy, "Active Perception", Proc. IEEE 1988；Bengio et al., "Curriculum Learning", ICML 2009；Portelas et al., "Automatic Curriculum Learning for Deep RL: A Short Survey", IJMLC 2020。
12. 用户给定、公开渠道未核实：榜首成功率 <30%；5 类泛化场景划分（F14）。

**当前最值得押注的创新点**：I52-1+I52-2 组合——「块边界 VoI 门控的腕部 Fovea 双流」：一套改动同时吃掉遮挡、干扰、未见物品三个失分面，全部落在接口既有自由度（obs 选择权、T_a 声明权、非连续帧堆叠）之内，工程风险最低、消融可分步验证、且为 I52-3/I52-5 提供共享基础设施。
<!-- ARTIFACT:END -->