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
## 53. 全身通道无人区 × 生成式重放 × 统一块边界决策 · PivotWorkspace + GenReplay-WMA + UnifiedBlockDecider · UniBot-V1 通才赛道 · U53

**动机**: U52 的 TSDS 经本轮三词检验后深化而非推倒：「决策规划」把 I52-2 的感知动作门控升级为**统一块边界决策器**（I53-1）；「仿真到现实迁移」把 I52-3 的 MuJoCo 复现主路径替换为**官方 WMA 世界模型当生成式仿真器的扰动重放**（I53-2）；「步态规划」被接口与数据卡改写为**必填全身通道 pivot[7] 的准静态位姿规划 + 双手相位节律**（I53-3）。三个灵感词各自命中一个「结构性空置」：必填通道被置零、官方引擎无人用、块边界决策只用于「继续执行」。

**符号继承**: U52 定义 137–143 沿用（腕部门控 σ_φ、VoI 算子、课程 LP、延迟目标 J(T_a)、评分 S=w_s·mean_success+w_p·mean_step）；其中 I52-3 的「MuJoCo/Isaac 复现」主路径表述废弃，I52-2 的 𝒫 五原语并入 A_dec。新增符号：决策空间 A_dec={exploit, probe(p), retreat, replan, abandon, hold}；进展势 prog(t) 与停滞判据；扰动算子族 𝔈_ξ（ξ∈五轴）与合成质量关卡 Q_gate；合成混合权重 λ_syn；pivot 目标 π_p=(h, ψ_waist, Δxy)（站高/腰 yaw/底盘微移）；双手相位嵌入 φ_i 与任务基频谱 f*(τ)。

### 0. 赛事事实底座（增量核实 · 检索日期 2026-12-16；F1–F14 沿用 U52，除 F18 再核实外未变）

| # | 事实 | 来源 | 状态 |
|---|---|---|---|
| F15 | **全身通道**：评测动作目录 shared 键 `action.pivot[7]`（Lower-body / pivot target）为**每步必返回**；观测含 `observation.state.lower_body[15]`。数据卡对齐：pivot[7]=vx,vy,angle_z,pivot_3..5,height（底盘速度+躯干+站高）；lower_body[15]=双腿(12)+腰(3)。数据集动作侧另有 waist_action_joint[3]、base_command[4]、action_torso[6]、action_d435[6]（头相机位姿目标）；观测侧 state_torso[6]、waist_state_joint[3]、state_d435[6] | unibot_submission README §2/§3 + G1_Dex1_HangCup 数据卡 | ✓ 核实 |
| F16 | **WMA 仿真模式官方背书**：README 明文世界模型 "(a) Simulation Engine – operates as an interactive simulator to generate synthetic data for robot learning"；独立 world_model_interaction 推理模式（图像 prompt + 机器人状态 + 指令 → 未来视频）；Dual 版两种模式均在官方 G1/Z1 数据后训练 | unifolm-world-model-action README | ✓ 核实 |
| F17 | **WMA 基线只动手臂**：训练配置 agent_state_dim/agent_action_dim 最大 16 = 双臂14+双夹爪2（无下半身维度）；部署参考 robot_client.py 无 pivot 参数 | 同上 | ✓ 核实（「头部方案同样置零」为推断 ⚠） |
| F18 | 榜单仍 "Coming Soon"；排序口径 = 平均成功率 + 步骤分（页面副标题再确认） | unibot.unitree.com/leaderboard.html | ✓ 再核实 |
| F19 | 许可出入：WMA-0-Base 模型卡顶部标签 apache-2.0、正文写 CC BY-NC-SA 4.0 | HF 模型卡 | ✓ 核实（按正文从严，WLA-1.0 备胎） |
| F20 | 第三方旁证：Superdata 数据页记录 2026-10-15 开源、160+h/33k 轨迹（与官网 169h/32k 微差，以官网为准）；SOTA2 收录 G1 真机 loco-manip 基准（PhysHSI 2026.06 零样本、SplitAdapter，2–6kg 抬放 + 0/30/60cm 位移条件）——G1 全身参与操作是 2026 活跃方向 | superdata-robotai.com / sota2.com | ✓ 核实 |
| F21 | 评测接口的 ee 模式仅暴露 base frame 的 EE pose 目标（数据集中另有 torso frame 版本，评测不暴露）；头相机主动控制（action_d435）评测接口不直接暴露 | README §2/§3 vs 数据卡 | ✓ 核实（决定 I53-3 的执行载体只能是 pivot 通道） |

**任务族分组**沿用 U52（①精插连接 ②容器收纳 ③堆叠排列 ④柔性挂放）；I53-3 相位先验作用于族①④，I53-2 课程全族覆盖。

### 1. 头部方案瓶颈分析（B1/B3/B5 沿用；B2/B4 深化；新增 B6）

- **B6（新增·本轮核心）全身通道结构性空置**：pivot[7] 是每提交每步必填键（F15），官方基线 16-DoF 配置不含它（F17），推断参赛队普遍置零。后果链：①「位置」轴的极端布局超固定站高可达包络时只能躯干硬代偿（伸臂-失稳-超时）；②站高/腰 yaw 决定头双目与腕相机的观测几何，固定全身 = 遮挡与视角死角被动接受；③人手干扰时的「整体后撤一步」只有底盘通道能平滑实现，纯手臂退让会被桌面边缘截断。
- **B2 深化（块边界决策面残缺）**：块边界是唯一决策点（F7），但现有方案（推断）只把它当「推理节拍器」：无进展监控（失败轨迹继续执行到超时，烧光步骤分）、无候选比较、无止损切换。I52-2 的 VoI 门控只覆盖「要不要插感知动作」这一个子问题。
- **B4 深化（引擎选择错误）**：泛化轴缺口（B4 原文）的正确解法不是昂贵失真的物理仿真复现，而是官方已背书的生成式仿真（F16）——把「真机演示」当锚、把「扰动续段」当数据，动力学偏差被真前缀限制在短程。

### 2. 创新点清单（持续迭代 · 本轮 I53-1~I53-5 · 每点：动机/差异/可行性/资源/步骤/风险）

**修剪记录（U52→U53）**：I52-1 保留为基础设施；I52-2→I53-1 吸收；I52-3→I53-2 吸收（主路径替换）；I52-4 保留为基础设施；I52-5→I53-5 降级为可选；「步态规划」本义修剪转译入 I53-3。

**I53-1 UnifiedBlockDecider 统一块边界决策器**（灵感词：决策规划）
- **动机**：块边界是唯一决策点（F7），但决策面残缺（B2 深化）：进展监控缺失 → 失败轨迹烧步骤分；无候选比较 → VoI 门控只是单点启发；无止损 → 通才 BC 对分布外只会「继续执行」。
- **与现有差异**：把块边界显式建模为 MDP 决策点，决策空间 A_dec={exploit, probe(p∈𝒫五原语), retreat, replan, abandon, hold}；Q_dec 由世界模型蒸馏的轻量 V/Q 代理给出；**事件触发**——仅进展监控报警（定义 145）时展开多候选比较，常规块保持单路解码（延迟预算不被常态污染）。锚点：Decoupled Q-Chunking（arXiv 标题核验 2026-12-16）证明「动作块 + 显式 Q 决策」在离线-在线范式下可行；I52-2 的五原语成为 probe 子集。
- **可行性**：中高。V/Q 代理蒸馏沿用 I52-2 设施；abandon/hold 的语义=「把剩余块置为安全保持姿态」，实现简单；abandon 仅用于确认不可恢复失败（避免越帮越乱）。
- **所需资源**：继承 I52-2 的 WM/蒸馏设施；自采「干扰-退让-止损」演示 ~8–15h（比 U52 多出止损段）。
- **落地步骤**：① 训练进展监控头（腕流+EE 轨迹的时序差分预测误差）；② Q_dec 蒸馏与决策白名单（每任务族允许的 A_dec 子集）；③ 本地复现 F7 语义评测脚本验证触发率/误切换率；④ 消融对比 I52-2 规则式。
- **风险**：Q_dec 失真与误切换（R486，判停：误切换率>10% 回退 I52-2 规则式）；决策激活块的延迟尖刺（R489 缓解见定义 149）。

**I53-2 GenReplay-WMA 生成式重放课程**（灵感词：仿真到现实迁移 · **本轮主押注**）
- **动机**：官方 32 数据集全部为标准条件（B4）；上轮 MuJoCo 复现路线贵且失真（R481 的根源）；WMA Simulation Engine 现成（F16）——「Real2Sim2Real-lite」：真前缀锚定初始条件与动力学，扰动续段由 WM 生成。
- **与现有差异**：**双流水线**。流水线 A（图像/IK 级增强，便宜，扛四轴）：pos 轴=EE 目标平移+IK 校正；distractor 轴=干扰物合成贴图（遮挡关系用贴图深度近似）；bg 轴=背景替换；unseen 轴=物品外观换码（纹理/形状微变）；动作保持或经 IK 校正。流水线 B（WM 续段生成，贵，扛 human 轴）：真前缀 + 人手轨迹 prompt → WMA 交互模式生成「机器人面对人手」续段 → teacher 在特权信息上标注 retreat/replan 目标动作 → 合成段拼接入训练。**human 轴是唯一无法用图像增强伪造动力学（人手是动态物体）的轴——WM 是唯一引擎**，这把生成失真风险局部化到单一轴。骨架保留 U52 的 LP 采样（定义 139）、特权蒸馏、失败重演（fail→重演+扰动→𝒟_hard）。
- **与 MimicGen 的差异**：MimicGen 需要真实物理仿真器重放；GenReplay 用生成式仿真器，零场景建模，代价是条件生成误差——用真前缀锚定 + 短程续段（≤2s）+ 质量关卡 Q_gate 控制（IRASim/UniSim 证明「细粒度世界模型当机器人仿真器」路线成立，均经 arXiv 标题核验）。
- **可行性**：中高。全部离线；生成成本一次性摊销（R485）；质量关卡前置（S2' 首关）。
- **所需资源**：WMA-0-Dual 权重（F19 许可按正文从严）；生成集群 2–4×H100 × 2–4 天（流水线 B 仅 4 个代表性任务试点）；学生训练沿用 8×H100 × 3–5 天。
- **落地步骤**：① 32 数据集统计先验（各任务物体位姿分布、干扰物尺寸谱、人手出现频率）校准扰动强度（防 R487「太假」）；② 流水线 A 全量生成；③ 流水线 B 试点（4 任务：HangCup/PlugCharger/FruitSorting/StackBowls）+ Q_gate 阈值标定；④ 混合训练（λ_syn 由 LP 门控：某轴 LP 低 → 该轴合成权重升）；⑤ 消融：A only vs A+B vs 无合成。
- **风险**：WM 漂移/伪影（R484）；生成成本（R485）；合成-真实缝隙（**R487，本轮最大新风险**——判停：B 流水线下游增益 <2pt → 砍掉，保留 A+失败重演）。

**I53-3 PivotWorkspace + PhaseRhythm**（灵感词：步态规划 · 转译）
- **动机**：B6 全身通道无人区；「位置」轴极端布局的可达性塌陷；站高/腰 yaw 对头/腕相机几何的被动损失。
- **与现有差异**：把「步态规划」降维为**准静态全身位姿规划**：① 任务开始的前 k_0 块为「位姿前导段」——插值到 π_p*=(h*, ψ_waist*, Δxy*)（最大化可达工作空间椭球 ∩ 任务空间体积 + 腕/头相机视锥覆盖，定义 147）；② 操作段 **pivot 冻结**（稳定性优先，动力学退化为官方数据同构的固定基座双臂系统，零 sim2real 差）；③ 干扰时 retreat 原语可借用 vx/vy/angle_z 维度做「整体后撤半步」（I53-1 的 retreat 增强）。PhaseRhythm：「步态=周期节律」的本质转译——族①④（精插/柔性挂放）任务注入双手相位嵌入 φ_i（正交基频 f*(τ) 从官方遥操作数据的傅里叶谱离线提取），动作解码器交叉注意力带相位差偏置（CPG 思想，Ijspeert 2008 综述，凭文献常识引用）。
- **可行性**：高（pivot 通道在接口内且必填，F15/F21——执行载体唯一合法通道就是它；但 pivot_3..5 中间三维语义未公开标注 ⚠，只用可解释的 vx/vy/angle_z/height+腰）。数据侧：官方数据集 schema 含 waist/legs/pivot 通道（F15），位姿前导可从数据统计或仿真粗优化获得。
- **所需资源**：几乎零额外算力（前导段 = 一次离线查表 + 块内插值）；数据统计脚本。
- **落地步骤**：① 先在本地 G1 上验证 height/腰 yaw 插值的稳定性与规则合规（是否有姿态限制 ⚠ 需查规则，F13 仍不可抓）；② 可达包络查表（关节限位 + 桌面高度先验离线算好）；③ S0' 冒烟确认 pivot 非零值可过评测校验；④ 相位谱提取 + 族①④ 门控注入；⑤ 消融。
- **风险**：规则禁止/限制全身动作（R488——降级路径：仅 height+腰 yaw，仍保留大部分相机几何收益）；前导段时间成本（k_0 内不计操作进度，压步骤分——k_0 压到 2–3 块）；相位先验错配非周期任务（R490，族门控）。

**I53-4 继承基础设施**（WristFovea 腕部双流 + LatencySLO 延迟预算分块服务 + 单权重多会话）
- 沿用 U52 定义 137/140/141 与算法骨架，本轮不重复形式化；新增两处接线：决策器 Q_dec 并入延迟表（定义 149）；pose_preamble/phase_bias 并入 TSDSPolicy.get_action 的流水线（算法 U53-UBD）。

**I53-5 DataTTA-lite（可选，默认关）**（U52 I52-5 的数据级升级）
- 动机：评测现场分布偏移；块边界是天然更新点。差异：从 Tent 梯度级升级为「数据级」——等待间隙用 WMA 对当前观测做扰动续段 + 轻量头更新；风险叠加 R478×R487，故默认关闭，仅当 S2' 显示 TTA 收益稳定且合规审查通过才开。资源：与 I53-2 共享 WM 设施。

### 3. 形式化定义（U53 定义 144–150，编号承接 U52 定义 143）

**定义 144（统一块边界决策器）**: 块边界 t_k 上选择
$$a_{dec}^* = \arg\max_{a\in\mathcal A_{dec}} \hat Q_{dec}(s_k, a),\quad \hat Q_{dec} = \rho_Q\,\hat{\mathbb E}_{s'\sim WM}[V(s')|\text{执行 } a] - c_a,$$
其中 EXPLOIT 的 Q 由学生策略自带（默认项），probe/retreat/replan 由五原语与重规划器实现，abandon 输出安全保持块；ρ_Q<1 保守系数继承命题 43 的失真补偿逻辑。事件触发：仅当进展监控（定义 145）报警时才展开非 EXPLOIT 候选的比较。

**定义 145（进展监控与止损）**: 进展势
$$\mathrm{prog}(t) = -\mathrm{EMA}_\lambda\big[\hat d_{\text{goal}}(o_t)\big]',\quad \text{stalled} \iff \mathrm{prog}(t) < \epsilon_p \ \text{持续}\ k_{stall}\ \text{块},$$
d̂_goal 为轻量头对「到指令目标剩余距离/完成度」的估计（腕流+EE 轨迹输入）。停滞时决策器接管；连续停滞超过 k_give 块且 Q_dec(abandon)>Q_dec(replan) 时触发 abandon（安全保持，保住已得步骤分，避免越帮越乱）。

**定义 146（双流水线生成式重放）**: 扰动算子族 𝔈 = {𝔈_pos, 𝔈_dist, 𝔈_bg, 𝔈_unseen, 𝔈_human}，注入强度按官方数据统计先验校准。
- 流水线 A（图像/IK 级）：(o,a) ↦ (𝔈_img(o), a 或 IK(a, Δpos))，动作保持或校正，覆盖 pos/distractor/bg/unseen；
- 流水线 B（WM 续段）：真前缀 o_{1:k}（k≈30–50% 长度）→ 𝔈_human 注入人手轨迹 prompt → WMA 交互模式生成续段 õ_{k+1:k+H}，H≤2s → teacher 在特权观测上标注目标动作 → 合成段 (õ, â) 拼接，覆盖 human 轴；
- 质量关卡：Q_gate(seg) = 1{物理一致性检查通过 ∧ 判别器保真分 ≥ θ_syn}——物理一致性含 EE-物体相对位姿连续性、夹爪开合-接触同步、重力方向合理；未过关段弃用。
- 混合权重：w_syn(ξ) = λ_syn·(1−LP_ξ(τ))（LP 低 → 该轴合成数据权重升），全程保留「无合成」对照。

**定义 147（pivot 工作空间规划）**: 位姿前导目标
$$\pi_p^* = \arg\max_{\pi_p} \Big[\mathrm{Vol}\big(\mathcal R(\pi_p)\cap\mathcal T_\tau\big) + \kappa\,\mathrm{Vis}(\pi_p)\Big],$$
𝓡(π_p)=该全身位姿下双臂 EE 可达包络（关节限位+桌面高度先验的离线查表），𝓣_τ=任务 τ 的目标空间（由指令解析的粗区域），Vis(π_p)=腕/头相机对 𝓣_τ 的视锥覆盖估计。执行：reset 后前 k_0 块 quasi-static 插值（速度上限、关节限幅、ZMP 余量），操作段 pivot 冻结于 π_p*；干预性 retreat 可解锁 vx/vy/angle_z 做整体后撤半步。

**定义 148（双手相位节律先验）**: 对族①④任务 τ，从官方演示提取双手基频谱 f*(τ)（FFT 主峰）；动作解码器注入相位嵌入
$$\phi(t) = \big[\sin 2\pi f^* t,\ \cos 2\pi f^* t,\ \sin 4\pi f^* t,\ \cos 4\pi f^* t\big],$$
双手 token 交叉注意力带相位差 Δφ 偏置；辅助损失 L_phase = ‖a_L(t) − R_Δφ a_R(t+1/f*)‖²（双手对拍一致性）；非族①④任务门控关闭（防 R490）。

**定义 149（决策延迟预算）**: 常规块（EXPLOIT）≤110ms p50（继承 U52 表）；决策激活块（进展报警 + 候选展开）预算放宽至 ≤180ms p99——通过「报警块降载」（跳过非连续堆叠的远帧、腕流转 64²）实现，避免常态延迟漂移污染 F9 可信度评分；决策激活率目标 <10%。

**定义 150（评分分解与交互项）**: ΔS ≈ Σ_k ΔS(I53-k) + Σ_{k<l} ΔS_{kl}；预判主交互项：I53-1×I53-3（retreat 借用 pivot 通道）、I53-2×I53-1（合成的人手续段同时是决策器 Q_dec 的蒸馏源）。消融需验证交互项非负。

### 4. 算法

**算法 U53-UBD（部署侧：统一块边界决策器，接 U52-TSDS 骨架）**

```python
class UBDPolicy:  # WristFovea + LatencySLO + 单权重多会话 均继承 U52（I53-4）
    metadata = dict(control_space="ee", obs_delta_indices=...,    # 同 U52
        image_resize=..., action_chunk_size=T_A_STAR)             # T_a*=2~4

    def get_action(obs):                       # 评测机仅在块边界调用
        S = session_state(port)
        if not S.preamble_done:                # 任务开始：位姿前导段（定义 147）
            chunk = pose_preamble(S, PIVOT_STAR[task_id]); S.k0 -= 1
            if S.k0 <= 0: S.preamble_done = True
            return self.pack(chunk, pivot=chunk.pivot)
        if progress_stalled(obs, S):           # 定义 145：事件触发
            a = decide(obs, S, Q_dec, A_dec_family[task_id])  # 定义 144
            if a is ABANDON: return self.pack(hold_block(), pivot=S.pi_p)
            if a is PROBE(p) or a is RETREAT:  # retreat 可用 pivot 位移维（B6）
                chunk = [PRIMITIVE[a]] + replan_tail(obs, S)
        else:
            chunk = VLA.decode(fovea_tokens(obs, S), lang, S.KV)  # 常规单路
        chunk = phase_bias(chunk, task_id)     # 定义 148：族①④ 相位先验
        chunk = contact_guard(chunk, obs.wrist)
        chunk = freeze_pivot(chunk, S.pi_p)    # 操作段 pivot 冻结
        return self.pack(chunk)                # action.* 全键返回，pivot 非零

    def reset(): S = session_state(port).clear(); S.k0 = K0; S.pi_p = PIVOT_STAR[task_id]
```

**算法 U53-GRP（训练侧：双流水线生成式重放 + 课程）**

```python
def GRP_epoch(student, teacher, LP, WM, D_off, D_syn, D_hard):
    tau, xi, d = sample softmax(beta * LP)                 # 沿用定义 139
    ep = sample_episode(D_off, tau)
    if xi in {pos, distractor, bg, unseen}:                # 流水线 A（定义 146）
        seg = augment_ik(ep, xi, d, PRIORS[tau])           # 图像级/IK 校正，离线预生成
    else:                                                  # 流水线 B：human 轴
        k  = anchor_split(ep, ratio=0.4)
        seg = WM.interact(ep[:k], xi, d, H_SYN<=2s)        # WMA 交互模式续段
        if not Q_gate(seg): return                         # 质量关卡（弃用）
        seg.actions = teacher(priv_obs=seg, human_traj=xi.h)  # 特权标注 retreat/replan
    D_syn.add(splice(seg, ep))
    B  = mix(D_off, D_syn, w_syn = LAM_SYN * (1 - LP[tau, xi]), D_hard)
    loss = BC(B) + lam*KL(student(B.obs) || teacher(B.obs, priv)) + lam_x*L_xview + lam_p*L_phase
    student.step(loss); LP.update(tau, xi, d, B.success_delta)
    if fail_rate(tau, xi, d) > THETA_F:
        D_hard.add(replay_augment(B))                      # 失败重演（U52 遗产）
```

### 5. 复杂度与延迟预算（单块，H100）

| 组件 | 延迟 p50 | 备注 |
|---|---|---|
| 头流编码（KV 增量）+ 腕流（U52 沿用） | ~47ms | 接触段 224²×2；决策激活块腕流转 64²（定义 149） |
| VLA 动作解码（flow 4 步蒸馏） | ~55ms | 同 U52 |
| 进展监控 + Q_dec（常驻） | ~8ms | 轻量头并入；事件触发时展开候选 +40ms |
| 位姿前导 / 相位偏置 / pivot 冻结 | ~2ms | 查表 + 插值 |
| 通信+序列化 | ~5ms | msgpack/websockets（F5） |
| **合计** | **~115ms p50 常规 / ≤180ms p99 决策激活** | 决策激活率目标 <10%（保 F9 平稳性） |
| 训练 | 8×H100 × 3–5 天 + 生成集群 2–4×H100 × 2–4 天 | 流水线 B 仅 4 任务试点 |
| 推理服务 | 1×H100，N=3 端口共享 | O(1) 份权重（定义 141 沿用） |

### 6. 正确性论证

**命题 46（决策器对 I52-2 的支配性）**: 设 (i) Q_dec 估计一致偏差 |Q̂_dec−Q|≤ε；(ii) 决策器仅在被触发时偏离 EXPLOIT 且触发阈值含余量 δ>ε；(iii) A_dec ⊇ 𝒫（I52-2 五原语为其子集）。则 E[S|UBD] ≥ E[S|I52-2] − P(误切换)·c_switch：决策器是 I52-2 的严格扩容——I52-2 能做的它都能做，新增能力仅在监控报警且比较确有优势时启用，退化风险由偏差余量与误切换惩罚控制。∎（假设 i 仅近似成立——ρ_Q 与 δ 的存在理由，同命题 43 的 ρ 逻辑。）

**命题 47（生成式重放的混合上界）**: 设评测分布 P_eval 对五轴的支撑被 𝔈 覆盖；真前缀锚定使 WM 条件生成的分布误差沿续段长度 h 以 γ^h 衰减（γ<1，短程生成误差可控）；Q_gate 以 ε_g 水平过滤坏段。则混合训练学生在 P_eval 上的泛化误差上界满足
$$L(\lambda_{syn}) \le (1-\lambda_{syn})\,L_{real} + \lambda_{syn}\big(\gamma^{H_0} L_{real} + \varepsilon_g\big) + \lambda_{syn}(1-\lambda_{syn})\,\Delta^2_{syn\leftrightarrow real},$$
存在内点最优 λ_syn*>0（当且仅当 γ^{H_0}L_real+ε_g < L_real）；λ_syn 的 LP 门控（定义 146）把权重推向各轴的 (L_real − γ^{H_0}L_real − ε_g) 最大处。∎（Δ² 项为真-合成分歧方差，由混合权重一阶消失。）

**命题 48（冻结原则下的稳定性与同构性）**: 操作段 pivot 冻结于常值 → 全身动力学在操作窗口内与固定基座双臂系统同构，学生策略面对的动力学与官方演示分布一致（零 sim2real 差）；位姿前导段以 quasi-static 插值（速度上限 v_max、关节限幅、ZMP 余量）执行，其失稳概率被插值时长 k_0/f_ctrl 与 v_max 双重上界控制，且前导段不执行操作（失败代价 = k_0 块时间，无接触风险）。∎

### 7. 实验设计

- **S0' 接口冒烟**（1 天）：ExamplePolicy→UBDPolicy 替换全绿；**pivot 专项**——确认 action.pivot 非零值通过 example_env 校验（F15 通道可写性实证）、位姿前导插值本地 G1 试跑无失稳、rule 合规初查。
- **S1' 数据工程**（1.5 周）：32 数据集统计（**pivot/waist/height 在官方遥操作中的真实使用分布**——用数据回答「官方演示里身体动不动」，若官方演示自身就有 pivot 变化则 I53-3 的先验直接可学）；流水线 A 全量；流水线 B 4 任务试点 + Q_gate 标定。
- **S2' 消融**（2.5 周，本地 32 任务 × 5 轴 × 20 trials）：±决策器（vs I52-2 规则式）、±生成式重放（A only vs A+B vs 无合成）、±pivot 规划（全 vs 仅 height+腰）、±相位先验；Q_gate 阈值扫描；T_a 复扫（{1,2,4,8,16}）。
- **S3' 提测**：官方预约时段全量评测；产出平均成功率、步骤分、五轴分项、延迟分位数。
- **预期结果**（*假设值，非实测*）：U52 骨架（基线+I52-1/I52-4）mean success 22–30%；+I53-2 → +5–9pt（unseen/pos/bg 轴，human 轴视流水线 B 质量）；+I53-1 → +2–4pt（human 轴止损 + 步骤分止损收益）；+I53-3 → +1–4pt（pos 轴极端布局 + 遮挡改善）；决策激活块 p99 ≤180ms、决策激活率 <10%。
- **判停准则**：① 流水线 B 下游增益 <2pt → 砍掉，保留 A+失败重演（I53-2 退化为「增强课程」）；② 决策器误切换率 >10% → 回退 I52-2 规则式；③ pivot 规划失稳或规则不允许 → 降级仅 height+腰；④ 全部判停后 U53 仍保有 U52 全部基础设施收益。

### 8. 风险登记 R484–R491（承接 U52 R476–R483，编号连续）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R484 WMA 续段漂移/伪影 | 合成段污染训练 | 中高 | 真前缀锚定 + 短程 ≤2s + Q_gate 物理一致性过滤 |
| R485 生成成本高（扩散视频） | 数据工程超期 | 中 | 一次性离线摊销 + 流水线 B 仅 4 任务 + 低分辨率生成（WMA 支持 256²/128²） |
| **R487 合成-真实分布缝隙（本轮最大新风险）** | **泛化增益高估、评测分布错位** | **中高** | 官方统计先验校准注入强度 + 质量关卡 + 「无合成」对照必留 + 判停 ① |
| R486 Q_dec 失真/决策器误切换 | 误止损浪费步骤分 | 中 | 事件触发 + 白名单 + ρ_Q/δ 余量（命题 46）+ 误切换率监控 |
| R488 全身动作规则限制/失稳 | I53-3 被禁或失分 | 中 | S0' 合规初查 + 冻结原则（命题 48）+ 降级路径（仅 height+腰） |
| R490 相位先验错配 | 非周期任务被节律干扰 | 低中 | 族①④ 门控 + 频谱置信阈值 |
| R489 决策激活块延迟尖刺 | F9 可信度评分受损 | 中 | 定义 149 报警块降载 + 激活率 <10% 目标 + 压测 |
| R485b WMA 许可出入（F19） | 训练资产合规风险 | 低 | WLA-1.0（apache-2.0）备胎基座 |
| **R483（继承·最大结构风险）T_a 三难** | 块内开环盲区 vs 延迟稳定不可兼得 | 高 | U52 方案不变（T_a*=2~4 + 接触守卫 + SLO 队列）；本轮 I53-1/I53-3 把「块边界的决策价值密度」提高——同一盲区预算下，每块边界换到更多信息 |

### 9. 风险累计谱系

- U47→U52：采样偏差 → 金融定价 → 实时风险状态 → 场景图迁移上界 → 流式证书（存档）→ 接口延迟预算。方法论主线：「预算迫使稀疏化」。
- **U52→U53**：接口自由度盘点（obs 选择权/T_a/堆叠）→ **动作目录全景盘点**（谁必填、谁置零、谁没人用）。同一方法论更深处一层：U52 发现「块内不可中断」，U53 发现「必填通道被全员置零」——两者的共同教训是**竞赛的空置自由度藏在接口规格的字缝里**。预算视角的迁移：U51 物理热力学预算 → U52 接口延迟预算 → U53 **生成预算**（合成数据的质量-数量权衡：Q_gate 与 λ_syn 的联合约束，命题 47 的内点最优）。
- 下一轮（U54）若灵感词落在「力反馈/触觉/接触动力学」方向：优先攻任务族①（精插/液转）的接触级失分面——那是当前方案族唯一没有专门武器的大类；若落在「多机协同/评测集群」方向：警惕重蹈 U51 证书市场覆辙（与评分机制不耦合）。

### 10. 来源与检索日期（核心项 2026-12-16；F1–F14 沿用 U52 同日核实）

1. https://unibot.unitree.com （首页：赛事定位；首页榜单区仍 Coming Soon）
2. https://unibot.unitree.com/challenges.html （32 任务 / 32000 episodes / 169h / 得分点 / 提交流程 / 飞书规则链接）
3. https://unibot.unitree.com/leaderboard.html （**2026-12-16 再核实**：仍 "Coming Soon"；副标题确认排序口径=平均成功率+步骤分）
4. https://github.com/unitreerobotics/unibot_submission （README 全文再核：§2 观测目录含 lower_body[15]、§3 动作目录 **action.pivot[7] 为 shared 必返回键**、§5 N 端口、§6 可信度条款；example_policy.py）
5. https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （**数据卡全景**：action.pivot[7]=vx,vy,angle_z,pivot_3..5,height；waist_action_joint/base_command/action_torso/action_d435[6] 头相机位姿目标；state_torso/waist_state_joint/state_d435；1.04k episodes/30fps/四机位/Dex1 5.5→0）
6. https://github.com/unitreerobotics/unifolm-world-model-action （README：Simulation Engine 交互式生成合成数据；world_model_interaction 推理模式；训练配置 agent_state/action_dim≤16=双臂+双夹爪；部署 robot_client.py action_horizon=16/control_freq=15）
7. https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Base （模型卡：标签 apache-2.0 vs 正文 CC BY-NC-SA 4.0 出入，F19）
8. https://superdata-robotai.com/en/datasets/unibot-v1-challenge/ （第三方数据导航：2026-10-15 开源、160+h/33k 轨迹旁证；质量评分 59/100）
9. https://www.sota2.com/research/sota/humanoid-loco-manipulation-success-rates-on-unitree-g1-real-world （G1 真机 loco-manip 基准：PhysHSI/SplitAdapter 2026.06，佐证 G1 全身操作方向活跃度）
10. 飞书规则文档（JS 壳确认无法抓取，curl 实测 NOINDEX+空 title）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中） / https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英）
11. arXiv（经 arXiv API 标题核验 2026-12-16）：UniSim = "Learning Interactive Real-World Simulators"；IRASim = "IRASim: A Fine-Grained World Model for Robot Manipulation"；DreamerV3 = "Mastering Diverse Domains through World Models"；ExBody = "Humanoid Locomotion as Next Token Prediction"；HumanPlus = "Humanoid Shadowing and Imitation from Humans"；MimicGen = "MimicGen: A Data Generation System for Scalable Robot Learning using Human Demonstrations"（ti 检索核验，2310.16096 归属有误不采用）；"Decoupled Q-Chunking"（ti 检索核验）。U52 已核验条目继续有效：π0=2410.24164、OpenVLA=2406.09246、RDT-1B=2410.07864、UMI=2402.10329、Diffusion Policy=2303.04137、ACT=2304.13705、GR00T N1=2503.14734、Real-Time Chunking=2506.07339、Tent=2006.10726、TSCL=1707.00183、Interactive Perception=1604.03670。
12. 经典文献（凭文献常识引用，未联网核验）：Ijspeert, "Central pattern generators for locomotion control in animals and robots: a review", Neural Networks 2008；Bajcsy, "Active Perception", Proc. IEEE 1988；Portelas et al., Automatic Curriculum Learning survey, IJMLC 2020。
13. 用户给定、公开渠道未核实（F14 ⚠）：榜首成功率 <30%；5 类泛化场景划分。pivot_3..5 中间三维的官方语义未公开标注（F15/F21 ⚠）。

**当前最值得押注的创新点**：I53-2「GenReplay-WMA 生成式重放」——官方亲手提供引擎（F16）、评测亲手制造缺口（B4）、工具全部开源离线可用，三方对齐且风险有底（双流水线把 WM 失真局部化到 human 轴、质量关卡前置、判停回退明确）；黑马次押 I53-3「pivot 全身无人区」——唯一的「接口白送自由度」，零算力成本、降级路径完整，若规则允许即是确定性增量。
<!-- ARTIFACT:END -->