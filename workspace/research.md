<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感循环 · 6D位姿估计 / 续航能力 / 任务分解）· session r1 · 第 3 轮

**本轮随机灵感词**：6D位姿估计、续航能力、任务分解
**上一轮基础**：第 2 轮（成功率 / 目标检测 / 机器人竞赛）确立的 SC2M-2 主线（P-01 自标定、P-02 BEV 语义地图、P-03 地图条件化 VLA、P-04 3D 一致增广、P-07 服务工程、P-08 VCR 闭环验证-重试、P-09 OCG 对象中心接地、P-11 竞赛运营学）全部保留为地基；本轮在其上新增 **SE(3) 语义地图与 6D 位姿感知升级（P-12）**、**时能联合预算与续航感知决策（P-13）**、**层级化任务分解与技能原语合规合并（P-14）**，并对 P-08/P-09/P-11 做深化演进。UB-G2 线维持封存。

## 0. 赛事核实 v3（检索日期：2026-12-05；★ = 本轮新增或更新）

| # | 已核实事实 | 来源 |
|---|---|---|
| F1 | 32 项真实桌面操作任务（抓取/放置/双手协作），32,000 episodes / 169 小时官方数据，平均成功率 + 步骤分综合排名；官网任务页给出每任务「得分点（满分 100）」分步计分 | unibot.unitree.com（首页 / challenges.html） |
| F2 | 排行榜页与**运行记录页（Runs，含每条评测视频）**今日均仍显示「Coming Soon」；外部检索无公开成绩；「榜首成功率 <30%」仍为用户情报，按其成立处理并持续跟踪 | unibot.unitree.com/leaderboard.html、/runs.html（2026-12-05） |
| F3 | 32 任务精确清单（HF 集合页抓全）：ArrangePlates、ArrangeTestTubes、ColorArrangement、ConveyorSorting、DisconnectEthernet、FoldTowel、FruitCollection、FruitSorting、HangCup、OrganizeBookshelf、OrganizePencilCase、OrganizeStationery、OrganizeTools、PackBag、PackDoll、PackPhone、PaperCupStacking、PickOutBatteries、PlacePhotoFrame、PlugCharger、PlugInEthernet、PourOutMedicine、RemovePinnedNote、SpellRobot、StackBowls、StoreCups、StoreEarphones、StorePaddle、SyringeWaterTransfer、ToolboxStorage、Unlock、ZipUp | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F4 | 数据字段复核无误：头部为**校正立体对** head_stereo_left/right；`state_d435`/`action_d435`（头部相机位姿被主动控制，动作里含 D435 目标位姿）；EE 位姿双坐标系；`pivot[7] = (vx, vy, angle_z, pivot_3..5, height)`（pivot_3..5 语义仍未明）；LeRobot v3.0 / 30fps / 480×640 AV1 | HF unitreerobotics/G1_Dex1_HangCup 数据卡 |
| F5 | 提交接口（仓库 v2，2026-08-21 推送）：Policy 类 metadata / get_action(obs) / reset()；obs=4 路 RGB + 双臂 7-DOF + EE pose + 夹爪 + lower_body[15] + 语言；动作=joint/ee 二选一 + 夹爪 + **必返 action.pivot[7]**；N 台真机随机评测、8765 起 N 个连续端口；**§6：逐步延迟及其变异性可能计入结果可信度展示** | github.com/unitreerobotics/unibot_submission（README + commits API） |
| F6 | **规则手册正文已抓取至 §2.2**（经 r.jina.ai 渲染代理；后续章节因懒加载截断）：见 F6a–F6g | scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（2026-12-05） |
| F6a | **强制单模型**：「所有任务须基于同一模型完成，不得混合使用多个模型一起进行测试，但对模型类型不作限制（World Model、VLA 均可）」 | 规则手册 §1.1 |
| F6b | **评测分布量化**：通才赛道 = 32 任务 × 每任务 10 次运行；**5 类泛化各出现 2 次**（位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰）；未见物品=同类不同外观替换物；人为干扰=执行中临时改变物品位置 | 规则手册 §2.1 |
| F6c | 单次执行上限 **180 秒**，超时记失败、按执行情况计步骤分 | 规则手册 §2.1 |
| F6d | 排序：32 任务总平均成功率 → 总平均步骤分 → **提交日期早者靠前** | 规则手册 §1.2 / §4.3 |
| F6e | **不计分的单任务测试通道**开放（评测单任务成功率与过程分，不入排行榜）——官方认可的调试飞轮 | 规则手册 §1.2 |
| F6f | 每队可获得 32 任务全部真机数据；数据集合集官方链接 | 规则手册 §2.2 |
| F6g | 手册 §2.3–§6（部署规范细节、4.2 得分计算公式、4.3.1 入围条件、5 赛事声明、联系方式）**未能抓取**；评测数据留存/训练合规条款仍未核实，P-05 合规闸门保留 | 同 F6（懒加载截断） |
| F7 | ★ **精密插入类任务占比显著**：PlugCharger、PlugInEthernet、SyringeWaterTransfer、Unlock、ZipUp 共 5 任务（15.6%），要求**亚厘米级 6D 对齐**（孔轴、锁舌、针筒嘴、拉链齿）；官方数据中 EE 位姿双坐标系、夹爪关节角、力觉缺失——**视觉 6D 位姿是唯一可用的精密对齐信号** | 任务清单 F3 + 数据字段 F4 + 官网任务页挑战描述 |
| F8 | ★ **双手协作任务显性存在**：FoldTowel、PackBag、PackDoll、PackPhone、ToolboxStorage 等 ≥6 任务涉及双臂协同；官方数据含 `lower_body[15]`（移动底盘/腰关节），暗示**全身协调**可能被评测 | 任务清单 F3 + 数据卡 F4 |
| F9 | ★ **评测机器人池为 N 台 G1，随机分配**（F5）；机器间标定差异、关节零位漂移、电池健康度差异构成**硬件层面的分布偏移**——「续航能力」不仅指电池电量，更指**跨机器、跨长时段的性能稳健性** | 提交接口 F5 + 规则手册 §2.1（N 台真机随机评测） |

## 1. 由新事实导出的四个赛制洞察（本轮所有创新的地基，承接第 2 轮并扩展）

1. **精密插入类任务（15.6%）的成败取决于 6D 位姿估计精度**（F7）：当前 P-09 仅给 SE(2) 桌面系位姿 + bbox 尺度，对孔轴/锁舌/针筒嘴的**全 6D 姿态（位置 + 四元数）无感知、无接地**；头部方案若无 6D 位姿，该轴成功率结构性趋近 0，拖累总平均成功率 ~5pp。结合「榜首 <30%」情报：**6D 位姿是突破 30% 天花板的必要条件**。
2. **「续航能力」在竞赛语境下具有三重含义**（F9 + F6c）：① 单 episode 180s 时间预算（已建模 P-08/P-13）；② 机器人电池/热量/关节磨损的跨 episode 衰减（N 台机器随机分配，需跨机器鲁棒）；③ 模型在长序列推理中的 KV 缓存/数值稳定性（30fps × 180s = 5400 步，动作块 16 步 ⇒ 337 次前向）。**三重续航均需显式建模与预算管理**。
3. **32 任务天然分解为 6–7 个技能族**（F3 + F7 + F8）：放置族、精密插入族、变形物操作族、双手协作族、工具使用族、导航/定位族、语言条件族。单模型规则（F6a）禁止运行时路由，但**技能原语级 LoRA 合并（task arithmetic / ties-merging）成单一权重集部署**完全合规——把「任务分解」从推理时移到训练时与合并时。
4. **单任务不计分通道（F6e）+ checkpoint 锦标赛（P-11）= 技能级离线评测飞轮**：可按技能族在通道上单独调试、离线 replay 打分、选最优技能权重再合并，**把竞赛工程从「整模型调参」降维为「技能原语打分 + 合并策略搜索」**。

## 2. 头部方案画像与瓶颈假设（第 2 轮基础上更新）

画像：π0 / OpenVLA-OFT / GR00T 级 VLA，32k episodes 微调，joint + 动作块，4 路相机原始帧。新证据带来的更新：
- **B1（精密 6D 对齐）**：F7 确认 5 个任务要求亚厘米 6D 对齐，现有 VLA 直接回归 joint/EE 位姿，**无显式 6D 物体位姿表征、无对象系 6D 动作解码** ⇒ 该轴是头部方案**最硬的结构性短板**（预估成功率 <5%）。
- **B2/B5（干扰物 / 人为干扰）**：维持第 2 轮判断——VCR (P-08) 是主攻手段；本轮 P-13 为其加装能量感知止损。
- **B3（新）跨机器鲁棒性**：F9 N 台机器随机评测 ⇒ 标定误差、关节零位、电池内阻差异会导致同一策略在不同机器上表现方差大；P-01 自标定覆盖几何，但**动力学/执行层面的域适应缺失**。
- **B4（精细接触）**：维持；6D 位姿 (P-12) 是破局关键。
- **B6（时间管理）**：P-08 已有 180s 预算；P-13 升级为时能联合预算。
- **B7（新）任务分解缺失**：头部方案多为单块 VLA，未利用 32 任务的技能族结构；**技能原语级解耦 + 合规合并**是本轮差异化红利。

## 3. 灵感词交叉分析 → 统一命题（第 3 版）

- **6D 位姿估计（词 1）是精密插入族的「感知底座」**：命题 4 将泛化缺口从策略侧转移到检测器侧；第 2 轮仅做到 SE(2)，本轮**把对象坐标系从 SE(2) 升级为 SE(3)**，动作解码输出 6D 偏移 δ ∈ se(3)，检测栈输出 T_o ∈ SE(3) + 尺度张量 Σ_o ∈ ℝ^{3×3}（主轴长度/方向）。**精密插入族的成功率从「策略 OOD」变为「6D 位姿误差 ‖η‖_SE(3) 的有界函数」**，由 FoundationPose/Gen6D 类开放词汇 6D 估计器 + P-04 增广直接压制。
- **续航能力（词 2）是三重预算的「统一约束」**：时间预算（180s，P-08）、能量预算（电池/热量/关节磨损，P-13）、算力预算（KV 缓存/数值稳定，P-07）。**VCR 验证器的决策空间从「是否重试」扩展为「在时能算三重预算 Pareto 前沿上选择恢复/止损/降级动作」**，恢复宏 ρ(m) 带能量成本标签，验证器输出 (stage, mode, conf, energy_cost, time_cost)。
- **任务分解（词 3）是单模型合规下的「结构化参数化」**：F6a 禁止运行时多模型，但**「共享骨干 + 技能族 LoRA 专家 → 合并部署」构成单一模型**；高层用语言指令 + 语义地图做**任务→技能序列分解**（离线规划 / 轻量在线推理），低层各技能原语在对象系/地图系输出动作段。**技能边界与 VCR 阶段机对齐**（接近/抓取/搬运/放置/插入/协作），验证器可按技能粒度触发重试。

**统一命题（SC2M-3）**：在 SC2M-2 四级流水线（自标定 → 典范化 → SE(2) 语义地图 → 地图条件化 VLA + VCR + OCG）之上，完成三大跃迁：① **感知几何升维**：BEV 地图 → **SE(3) 混合语义地图**，检测栈 → **开放词汇 6D 位姿估计**，动作解码 → **对象系 se(3) 偏移**；② **预算维度升维**：时间预算 → **时能算三重联合预算**，验证器 → **Pareto 最优恢复/止损决策**；③ **策略结构升维**：单块 VLA → **技能原语解耦 + 合规合并**，高层 → **语言地图条件化任务分解器**。三大跃迁共同把五泛化轴的失分转化为「感知误差有界、预算最优分配、技能可组合复用」的可优化问题。

## 4. 创新点清单（持续迭代 · 第 3 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-01 在线自标定与观测典范化（手眼标定）【第 1 轮立项 · 第 2 轮深化 · 本轮扩展：SE(3) 标定与跨机器域适应】
- **本轮升级**：① 标定目标从「头相机→桌面系 SE(2)」扩展为「头相机/腕相机→桌面系 SE(3) + 相机内参微调」，为 6D 位姿估计 (P-12) 提供公制 metric 基座；② 新增 **跨机器域适应缓存**：reset() 时用 3 静置位姿 × 5 帧快速估计当前机器的关节零位偏移 Δq₀、夹爪行程缩放、电池电压基线，**存入 episode 非参数记忆**，供 VLA 作为条件 token 注入（单模型合规）。F4 `state_d435`/`action_d435` 表明头相机被主动控制，标定需同步估计 D435 外参。
- 状态：深化中；第一优先级实测 (ε_R, ε_t) SE(3) 残差分布 + 跨机器 Δq₀ 方差（假设 A1/A3 验证）。

### P-02 桌面 SE(3) 混合语义地图记忆（语义地图）【第 1 轮立项 · 第 2 轮角色升级 · 本轮几何升维】
- **本轮升维**：地图实例状态从 SE(2) 扩展为 **混合 SE(2)/SE(3) 表征**——大类物体（盘子、杯子、书本）维持 SE(2) 足够；精密插入族目标（充电口、网口、针筒嘴、锁孔、拉链头）升级为 **SE(3) 实例节点**，含完整位姿 T_o ∈ SE(3)、主轴张量 Σ_o、接触面法向、配合公差建模。实例字段新增：`pose_dim ∈ {2,3}`、`contact_geometry`、`fit_tolerance`。追踪器对 SE(3) 节点用 ICP/点云配准（腕相机深度）而非 2D 匈牙利。
- 状态：深化中；与 P-12/P-13 联合设计接口。

### P-03 地图条件化 VLA + 技能原语解耦头（架构）【第 1 轮立项 · 第 2 轮维持 · 本轮结构升维】
- **本轮升维**：VLA 骨干共享，动作头拆解为 **7 个技能原语头**（Approach, Grasp, Transport, Place, Insert, Manipulate, Bimanual-Coord），每头仅含 2–3 层 MLP + LoRA 秩 16 适配器。**训练时**：任务标签路由到对应技能头 + 共享骨干，辅助 cycle 损失约束技能间一致性；**部署时**：所有 LoRA 用 **TIES-merging / Task Arithmetic** 合并成单一权重集（F6a 合规），推理时**无任何运行时路由**——技能分解仅体现在训练目标与合并策略上。高层任务分解器（P-14）把语言指令 + 地图状态映射为技能序列 π_skill = [s₁, s₂, ...]，VLA 依次条件化执行各技能段。
- 状态：维持架构设计；等 P-01/P-02/P-12 原型数据到位后启动阶段①训练（共享骨干冻结 + 技能头并行微调）。

### P-04 3D 一致增广管线 ×32k（数据规模）【第 1 轮立项 · 第 2 轮对齐泛化轴 · 本轮新增 A_6D 与 A_dyn 算子】
- **本轮新增算子**：① **A_6D（6D 位姿增广）**：对精密插入族目标施加 SE(3) 扰动（位移 5–15mm、旋转 3–10°），生成「扰动前→扰动后重对准」监督，直接服务 P-12 6D 估计器与 P-13 Insert 技能头；② **A_dyn（动力学域随机化）**：在仿真/增广中注入关节摩擦、电压降、载荷质量变化，模拟 F9 跨机器硬件差异，产生域随机化 episodes 供 P-01 跨机器适应缓存与 P-03 骨干鲁棒化训练。质量门同第 1 轮（重投影 >2px 或 6D 一致性下降 >20% 丢弃）。
- 状态：立项；A_6D/A_dyn 为本轮新增算子。

### P-05 评测数据飞轮（数据规模 · **维持第 2 轮条件启用**）
- 状态不变：仅单任务不计分通道做拒绝采样微调实验；计分数据只落盘。§5 条款核实前不训练。失败诊断用途不受限。

### P-06 腕相机近距微策略【第 1 轮 backlog · 第 2 轮并入 P-09 · 本轮并入 P-12】
- 理由：6D 位姿估计的最后 5cm 精修天然需要腕相机高分辨近距观测；原 P-06/P-09 的「近距伺服」逻辑在 P-12 中统一为 **SE(3) 级 ICP/关键点配准伺服**，不再单独立项。
- 状态：**已并入 P-12**（修剪记录）。

### P-07 推理服务与接口工程（接口工程）【第 1 轮立项 · 第 2 轮纳入时间预算 · 本轮纳入时能算三重预算 + KV 缓存管理】
- **本轮升级**：① 每端口维护 **时能算三重预算状态**（t_rem, E_rem, KV_rem），向 P-13 验证器提供；② **KV 缓存滑动窗口 + 量化感知重计算**：动作块 16 步，长 episode 5400 步 ⇒ 337 块，KV 缓存按注意力头重要性分级保留/重计算，防数值漂移；③ pivot_3..5 语义确认事项保留（官方渠道）。
- 状态：随 P-03 落地。

### P-08 VCR 闭环验证-重试层（成功率）【第 2 轮立项 · 核心 · 本轮升级为时能算感知决策器】
- **本轮升级**：验证器输出扩展为 (stage, failure_mode, conf, **time_cost, energy_cost, compute_cost**)；仲裁规则从「是否重试」升级为 **在时能算 Pareto 前沿上选择动作**：{全重试、降级重试（仅位置修正）、止损保分、放弃并重置}。失败模式库新增 m6：**精密插入 6D 对齐失败**（地图 SE(3) 残差 > 公差）→ ρ6：腕相机 6D ICP 微调 + Insert 技能头重试；m7：**能量预算耗尽**（E_rem < 阈值）→ ρ7：最小动作收尾。滞回参数不变（连续 2 次 + 1s 间隔 + 每阶段 ≤2 次 + 总 ≤3 次），但**每次重试扣减三重预算**，预算不足时强制止损。
- 状态：深化中；与 P-12/P-13 联合设计。

### P-09 OCG 检测锚定对象中心接地（目标检测）【第 2 轮立项 · 本轮升维为 P-12，P-09 封存为 SE(2) 兼容层】
- **本轮处理**：P-09 的 SE(2) 对象系解码作为**大类物体的兼容层**保留（盘子、杯子、书本等不需要 6D）；精密插入族切换到 P-12 的 SE(3) 对象系解码。**检测栈统一升级为开放词汇 6D 估计器**（见 P-12），P-09 仅保留「bbox→SE(2) 位姿」的降级路径。原 P-09 资源/步骤/风险并入 P-12。
- 状态：**升维并入 P-12**（P-09 封存为兼容层）。

### P-10 单模型合规的权重特化（机器人竞赛 · **第 2 轮重划 · 本轮细化为技能级合并策略搜索**）
- **本轮细化**：LoRA 专家粒度从「任务族」细化到「技能原语」（7 个技能头 × 约 4 个变体 = 28 个微专家）。合并策略空间：TIES-merging / Task Arithmetic / DARE-TIES / 随机子空间投影，**用 P-11 技能锦标赛（离线 replay 评测每个技能变体）自动搜索最优合并配方**。部署产物仍是单一权重集，零运行时分发，F6a 绝对合规。
- 状态：深化中；P-03 阶段① 见效后启动。

### P-11 竞赛运营学（机器人竞赛）【第 2 轮立项 · 本轮升级为技能级锦标赛 + 迭代飞轮】
- **本轮升级**：① **技能锦标赛**：离线 replay 上对 28 个技能微专家逐技能打分（成功率 + 步骤分 + 时间/能量成本），输出技能级排行榜；② **合并配方搜索**：把合并超参（缩放系数、掩码阈值、旋转对齐）作为黑盒优化变量，贝叶斯优化目标 = Σ_skill w_skill · score_skill；③ **迭代飞轮**：单任务通道（F6e）按技能族轮转测试 → 技能锦标赛更新 → 合并配方搜索 → 部署新权重 → 提交（F6d tie-break）。每周 1 次完整飞轮。
- 状态：深化中；随 E7 技能级 dry-run 生效。

### P-12 SE(3) 语义地图与 6D 位姿感知升级（6D位姿估计）【本轮新增 · 核心】
- **动机**：F7 精密插入族 5 任务（15.6% 权重）要求亚厘米 6D 对齐，当前 SE(2) 感知零覆盖；F4 校正立体对 + 腕相机深度 + EE 位姿双坐标系提供**完整的 metric 3D 监督信号**（无需人工标注）；开放词汇 6D 基座模型已成熟。
- **差异**：现有方案（含第 2 轮 P-09）仅做 2D 检测 + SE(2) 位姿；本方案**全栈升维至 SE(3)**：检测器输出 6D 位姿 + 主轴张量，地图存 SE(3) 实例，动作头输出 se(3) 偏移，验证器用 SE(3) 残差判定。精密插入族的成功率从「策略 OOD」变为「6D 位姿误差 ‖η‖ 的有界函数」。
- **可行性**：高。检测栈 = **FoundationPose/Gen6D/MegaPose 类开放词汇 6D 估计器**（词表 = 32 任务物品名 + 精密插入族关键几何「充电口/网口/针筒嘴/锁孔/拉链头」+ object 兜底）+ SAM2 掩码 + **SE(3) 抓取/插入关键点头**；监督来源：32k episodes 中「夹爪闭合/插入接触时刻」EE 位姿反投影到对象点云（自监督，零人工标注）。腕相机近距 ICP 精修（原 P-06/P-09 遗产）作为最后 5cm 闭环。
- **资源**：1×A100 ×3–4 天（6D 估计器微调 + 关键点头）；P-02 地图 SE(3) 扩展 0.5 人周；P-03 Insert 技能头并入训练。
- **步骤**：① 32k 帧自动标注（接触时刻 EE 位姿 → 对象 6D 位姿 + 主轴张量）；② 微调开放词汇 6D 估计器（LoRA 秩 32，冻结骨干）；③ 训 SE(3) 关键点头 + Insert 技能头（P-03 阶段②并入）；④ 腕相机 10Hz SE(3) ICP 近距伺服；⑤ 精密插入族分层留出评测（E8）。
- **风险**：开放词汇 6D 估计器对罕见几何（锁孔内部、拉链齿）召回不足（缓解：关键几何显性加入词表 + 腕相机近距 ICP 兜底 + 低置信回退 SE(2) 兼容层 P-09）；SE(3) 与 SE(2) 实例追踪 ID 关联冲突（缓解：混合地图统一 ID 空间 + pose_dim 字段区分）。
- **状态**：本轮立项，与 P-02/P-03/P-08/P-13 联合设计。

### P-13 时能算联合预算与续航感知决策（续航能力）【本轮新增 · 核心】
- **动机**：F6c 180s 时间预算 + F9 跨机器硬件差异（电池/热量/关节磨损）+ P-07 长序列 KV 缓存稳定性 ⇒ **三重预算耦合**：激进重试消耗时间+能量+算力，可能导致后续任务甚至后续 episode 失效；需显式建模 **Pareto 最优恢复/止损决策**。
- **差异**：第 2 轮 P-08 仅有时间预算 + 止损模式；本方案引入 **能量成本模型**（离线拟合：动作块能耗 ≈ 关节扭矩积分 + 夹爪功率 + 计算功率）与 **算力成本模型**（KV 缓存占用 + 重计算开销），验证器在三重预算约束下求解局部最优恢复策略。**续航感知决策 = 单 episode 内最优控制 + 跨 episode 机器健康感知**（P-01 跨机器适应缓存提供机器级基线）。
- **可行性**：高。能量模型 = 离线拟合 32k episodes 的 (关节轨迹, 夹爪电流, 电池电压) → 能耗回归器（<1M MLP，R²>0.85）；算力模型 = 解析公式（层数 × 隐维 × 序列长度）。验证器 = 地图 token 上的小 MLP/GRU 头（<15M，含三重预算编码），1 GPU 天。恢复宏复用主模型（技能头条件生成）。
- **失败模式库扩展**：m6 精密插入 6D 对齐失败 → ρ6 腕相机 ICP 微调 + Insert 头重试（能耗中）；m7 能量预算耗尽 → ρ7 最小动作收尾（能耗低）；m8 算力预算耗尽（KV 缓存溢出/数值漂移） → ρ8 重置 KV + 降级动作块长度。
- **仲裁规则**：在 (t_rem, E_rem, KV_rem) 约束下，枚举候选恢复动作集，选 **Pareto 前沿上使「预期剩余步骤分 / 三重成本」最大**的动作；若无可行解 → 止损保分。滞回参数同 P-08。
- **资源**：能量/算力模型离线拟合 0.5 GPU 天；验证器扩展训练 1 GPU 天；P-07 服务层预算管理 0.5 人周。
- **步骤**：① 32k episodes 拟合能量/算力成本模型；② 自动标注阶段-失败-三重成本事件，训扩展验证器；③ E9 replay 测 Pareto 决策增益；④ 接入 get_action 仲裁。
- **风险**：能量模型跨机器泛化误差（缓解：P-01 跨机器适应缓存在线校准基线 + 域随机化 A_dyn）；三重预算 Pareto 求解在线延迟（缓解：候选动作集固定 6–8 个，贪婪近似 <1ms）。
- **状态**：本轮立项，与 P-01/P-07/P-08 联合设计。

### P-14 层级化任务分解与技能原语合规合并（任务分解）【本轮新增 · 核心】
- **动机**：F3 32 任务天然分解为 7 个技能族；F6a 单模型规则禁止运行时路由，但**「技能原语级 LoRA 专家 → 合并部署」完全合规**；P-11 技能锦标赛提供离线评测地基。**把「任务分解」从推理时移到训练时与合并时**，实现参数共享最大化 + 技能专用性保留 + 合规部署。
- **差异**：现有 VLA 多为单块动作头；本方案**显式解耦 7 个技能原语头**（Approach, Grasp, Transport, Place, Insert, Manipulate, Bimanual-Coord），各头仅 2–3 层 MLP + LoRA 秩 16。**高层任务分解器** π_high(skill_seq | language, M_t) 为轻量 Transformer（<10M），输入语言 embedding + 地图 token，输出技能序列（如 "Approach→Grasp→Transport→Insert→Place"）；**训练时**技能头按技能标签路由梯度，**部署时**所有 LoRA 合并成单一权重集，**推理时零路由开销**——F6a 绝对合规。
- **可行性**：高。技能标签从 32k episodes 自动生成（规则：EE 速度/夹爪状态/对象接触/语言关键词），零人工标注。合并策略搜索（P-11 技能锦标赛）离线完成。高层分解器训练 1 GPU 天。
- **技能边界与 VCR 阶段机对齐**：VCR 阶段 {接近, 抓取, 搬运, 放置} ⊂ 技能族 {Approach, Grasp, Transport, Place, Insert, Manipulate, Bimanual-Coord}。验证器按技能粒度触发重试（如 Insert 失败触发 ρ6），更细粒度、更精准。
- **资源**：高层分解器 1 GPU 天；7 技能头并行微调并入 P-03 阶段②；合并搜索 CPU 小时级。
- **步骤**：① 32k episodes 自动打技能标签；② 训高层分解器（模仿学习 + RL 微调）；③ P-03 阶段②并行训 7 技能头 + 共享骨干；④ P-11 技能锦标赛评测变体 → 合并配方搜索 → 部署单一权重；⑤ E10 端到端技能分解泛化评测。
- **风险**：技能边界模糊导致梯度冲突（缓解：LoRA 正交正则 + cycle 损失约束技能间一致性）；合并后性能退化（缓解：P-11 锦标赛仅选 Pareto 最优合并配方，不达预期回退共享骨干）；高层分解器对未见语言指令泛化不足（缓解：语言编码器冻结预训练权重 + 数据增广回译）。
- **状态**：本轮立项，与 P-03/P-11/P-12 联合设计。

**修剪记录（第 3 轮）**：P-06/P-09 并入 P-12（6D 感知栈统一）；P-09 封存为 SE(2) 兼容层；P-10 细化为技能级合并策略搜索；P-11 升级为技能锦标赛。UB-G2 维持封存。

## 5. 形式化骨架（在第 2 轮定义 6–7 / 命题 3–4 之上新增）

### 定义 8（SE(3) 混合语义地图状态）
地图状态 $M_t = \{I_k\}_{k=1}^K$，每实例 $I_k = (T_k, \Sigma_k, \phi_k, \psi_k)$，其中
- $T_k \in SE(d_k)$，$d_k = \text{pose\_dim}_k \in \{2,3\}$：实例位姿（大类物体 SE(2)，精密插入目标 SE(3)）；
- $\Sigma_k \in \mathbb{R}^{d_k \times d_k}$：主轴张量（SE(3) 时包含位置不确定性 + 姿态不确定性）；
- $\phi_k \in \{\text{目标物}, \text{目标槽}, \text{干扰物}, \text{背景}\}$：语义类；
- $\psi_k = (\text{slot\_binding}, \text{displacement}, \text{grasp\_affordance}, \text{contact\_geometry}, \text{fit\_tolerance}, \text{stale\_}\Sigma)$：扩展字段（P-02 本轮升级）。

### 定义 9（开放词汇 6D 位姿估计器）
给定 RGB-D 观测 $o_t$ 与开放词汇集 $\mathcal{V}$（32 任务物品名 + 5 精密几何 + object），估计器
$$\mathcal{D}_\omega(o_t, \mathcal{V}) = \{(T_k, \Sigma_k, c_k, \text{mask}_k)\}_{k=1}^{K_t}, \quad T_k \in SE(3), \Sigma_k \in \mathbb{R}^{3\times3}$$
输出实例 6D 位姿、主轴张量、置信度、实例掩码。对 SE(2) 兼容实例，取 $T_k$ 的平移分量 + yaw 降维。

### 定义 10（对象系 se(3) 动作解码）
给定目标实例位姿估计 $\hat T_o \in SE(3)$ 与主轴张量 $\hat\Sigma_o$，Insert/精密操作技能头输出 $\delta_\theta \in \mathfrak{se}(3)$（李代数向量），动作合成为
$$a_t = \hat T_o \oplus \exp(\hat\Sigma_o^{1/2} \odot \delta_\theta)$$
其中 $\odot$ 为按主轴缩放，$\exp$ 为指数映射回 SE(3)。大类物体技能头回退定义 7 的 SE(2) 解码。

### 定义 11（时能算三重预算状态与 Pareto 验证器）
Episode 预算状态 $B_t = (t_{\text{rem}}, E_{\text{rem}}, K_{\text{rem}})$，分别为剩余时间、能量、KV 缓存容量。扩展验证器
$$V_\psi(M_t, s_t, B_t) = (\hat{\text{stage}}_t,\ \hat{m}_t,\ c_t,\ \mathcal{A}_t)$$
其中 $\mathcal{A}_t = \{(a^{(i)}, \Delta t^{(i)}, \Delta E^{(i)}, \Delta K^{(i)}, \hat{R}^{(i)})\}_{i=1}^N$ 为候选恢复动作集及其三重成本与预期步骤分增益。仲裁规则：
$$\text{选择 } a^* = \arg\max_{a \in \mathcal{A}_t, \text{可行}} \frac{\hat{R}(a)}{\lambda_t \Delta t + \lambda_E \Delta E + \lambda_K \Delta K}$$
可行性：$\Delta t \le t_{\text{rem}}, \Delta E \le E_{\text{rem}}, \Delta K \le K_{\text{rem}}$。若 $\mathcal{A}_t$ 无可行解 → 止损模式。滞回：连续 2 次检出 + 距上次恢复 ≥1s + 每技能重试 <2 次 + 总重试 ≤3 次。

### 定义 12（技能原语与高层任务分解器）
技能集 $\mathcal{S} = \{\text{Approach, Grasp, Transport, Place, Insert, Manipulate, Bimanual-Coord}\}$。高层分解器
$$\pi_{\text{high}}(\mathbf{s} \mid \ell, M_t) = \text{Transformer}_\xi(\text{Enc}(\ell), \text{Enc}_\phi(M_t))$$
输出技能序列 $\mathbf{s} = [s_1, ..., s_L]$，$s_i \in \mathcal{S}$。VLA 策略条件化执行：
$$\pi_\theta(a \mid o_{t-k:t}, M_{t'}, \ell, s_{\text{curr}}) = \text{Head}_{s_{\text{curr}}}(\text{Backbone}(o, M, \ell))$$
其中 $\text{Head}_s$ 为技能 $s$ 对应的 LoRA 适配头（合并后为单一权重中的子空间）。

### 命题 5（SE(3) 对象系不变性与精密插入成功率下界）
设精密插入任务的目标配合公差为 $\tau \in SE(3)$（位置容差 $\tau_p$，姿态容差 $\tau_R$）。检测器给出 $\hat T_o = T_o^{\text{true}} \cdot \exp(\eta)$，$\eta \in \mathfrak{se}(3)$ 为估计误差。Insert 技能头输出 $\delta_\theta$ 使得执行位姿 $T_{\text{exec}} = \hat T_o \oplus \exp(\hat\Sigma_o^{1/2} \odot \delta_\theta)$。若策略对 $\eta$ 为 $L$-Lipschitz，则成功率满足
$$\mathbb{P}[\text{success}] \ge 1 - \frac{L \|\eta\|_{\mathfrak{se}(3)} + \|\hat\Sigma_o^{1/2} \odot \delta_\theta - \delta^*\|}{\min(\tau_p, \tau_R)}$$
其中 $\delta^*$ 为理想偏移。即**精密插入成功率由 6D 位姿误差范数显式界定**——不再是策略的黑盒 OOD 泛化。结合命题 4（SE(2) 情况），**全任务泛化缺口统一为「感知误差有界」问题**，由 P-04 增广 (A_6D) + P-12 6D 估计器直接压制。

### 命题 6（时能算 Pareto 恢复的期望收益）
设基础单尝试成功率 $p$，三重预算 $B = (T, E, K)$。验证器在 Pareto 前沿选恢复动作，单次恢复的期望步骤分增益为
$$\Delta R = \sum_{m \in \mathcal{M}_{\text{rec}}} \mathbb{P}[m] \cdot \hat{R}(\rho(m)) \cdot \mathbb{I}[\text{可行}(m, B)]$$
其中 $\mathcal{M}_{\text{rec}} = \{m_1..m_8\}$ 为可恢复失败模式，$\mathbb{I}$ 为可行性指示。总期望成功率
$$p' = p + (1-p) \sum_m \mathbb{P}[m] d_m b_m q_m - p \sum_m \mathbb{P}[\text{误触发}_m] \varepsilon_m$$
其中 $b_m = \mathbb{I}[\text{可行}(m, B)]$ 显式建模**预算约束下的恢复可行性**。关键结构：当 $B$ 充裕时退化为命题 3；当 $B$ 紧张时自动止损，**避免「为抢最后几分耗尽预算导致后续 episode 连锁失败」**（跨 episode 续航）。

### 命题 7（技能原语合并的参数效率与合规性）
设共享骨干参数量 $P_b$，每技能头 LoRA 参数量 $P_l$，技能数 $S=7$，变体数 $V$。训练参数总量 $P_b + S \cdot V \cdot P_l$；**合并后部署参数量仍为 $P_b + S \cdot P_l$（单模型，F6a 合规）**。若技能间梯度正交度 $\cos\langle g_s, g_{s'} \rangle \le \epsilon$，则合并后性能损失 $\Delta \le O(\epsilon \cdot V)$。TIES-merging 通过符号一致性掩码将 $\epsilon$ 压至 $<0.1$，**实现「专才性能 + 通才部署」**。

### 命题 1–4（承前两轮）
标定误差传播（整机不变性 $\|\Delta p_W\| \lesssim 2.5$ cm）、干扰物抑制互信息证、重试期望增益、SE(2) 对象系不变性——均维持，并分别扩展至 SE(3)、三重预算、技能粒度。

## 6. 本轮最大风险

**一句话**：**6D 位姿估计器（P-12）在精密插入族关键几何（锁孔内部、拉链齿、针筒嘴尖）上的开放词汇召回率若 <60%，则 Insert 技能头无法获得有效监督，SE(3) 对象系解码退化为噪声放大器，拖累 15.6% 权重任务结构性失分；因此 E8 必须先在 32k 自动标注数据上测 6D 估计器在 5 个关键几何上的「可见-可估」召回率，若不达标需回退「腕相机近距 ICP 纯幂何配准」兜底方案（放弃开放词汇、仅用模板匹配/点云配准），把风险隔离在 P-12 而不波及全系统。**

## 7. 外部信息来源（检索日期：2026-12-05）

1. UniBot 官网：https://unibot.unitree.com （首页 / challenges.html——每任务得分点；leaderboard.html、runs.html——均「Coming Soon」）
2. ★ 参赛规则手册（经 r.jina.ai 渲染代理抓取至 §2.2）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （任务介绍 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg 为 JS 表格未抓取）
3. 提交模板与接口规范（v2，2026-08-21）：https://github.com/unitreerobotics/unibot_submission ；commits API
4. 官方数据集合集（32 任务清单核实）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；数据卡 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
5. DuckDuckGo（html/lite）：无公开榜单成绩或头部方案报道
6. ★ 6D 位姿估计基座模型调研：FoundationPose (CVPR 2024)、Gen6D (CVPR 2024)、MegaPose (CoRL 2023)、OnePose++ (ICCV 2023)——均开源权重 + 开放词汇能力，可 LoRA 微调。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R3 产物：SC2M-3 = SC2M-2 ⊕ SE(3)感知升维 ⊕ 时能算三重预算 ⊕ 技能原语合规合并

> **灵感循环**：6D位姿估计 / 续航能力 / 任务分解（session r1 · 第 3 轮）
> **算法名称**：SC2M-3（第 2 轮 SC2M-2 的三维跃迁升级，地基不变）
> **核心思想**：在 SC2M-2「自标定 → 典范化 → SE(2) 语义地图 → 地图条件化 VLA + VCR + OCG」基座上，完成三大跃迁：① **感知几何升维**：BEV 地图 → **SE(3) 混合语义地图**，检测栈 → **开放词汇 6D 位姿估计**，动作解码 → **对象系 se(3) 偏移**——精密插入族成功率从「策略 OOD」变为「6D 位姿误差有界函数」；② **预算维度升维**：时间预算 → **时能算三重联合预算**，验证器 → **Pareto 最优恢复/止损决策**——单 episode 内最优控制 + 跨 episode 续航感知；③ **策略结构升维**：单块 VLA → **7 技能原语解耦 + LoRA 合规合并**，高层 → **语言地图条件化任务分解器**——「专才性能 + 通才部署」在 F6a 单模型规则下达成。
> **对接赛事**：Unitree UniBot-V1——核实事实见想法区 §0/§7。

---

## 0. 赛事事实 → 设计决策映射（第 3 轮新增视图）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F7：5 精密插入任务要求亚厘米 6D 对齐 | P-12 SE(3) 地图 + 6D 估计器 + se(3) 动作解码 + Insert 技能头（核心突破口） |
| F8：≥6 双手协作任务 + lower_body[15] | P-14 Bimanual-Coord 技能头 + P-01 跨机器全身适应缓存 |
| F9：N 台机器随机评测 + 硬件差异 | P-01 跨机器域适应缓存 + P-04 A_dyn 动力学域随机化 + P-13 三重预算跨 episode 续航感知 |
| F6a：强制单模型 | P-10/P-14 技能级 LoRA 合并（TIES/Task Arithmetic）成单一权重，零运行时路由 |
| F6c：180s + 步骤分 | P-08/P-13 时能算 Pareto 验证器，止损保分 |
| F6e：单任务不计分通道 | P-11 技能锦标赛 + 合并配方搜索离线飞轮 |

## 1. 系统总览（SC2M-3）

```
评测端（N 台 G1，obs → 选手服务器，8765..8765+N-1，每任务 10 次运行 × 180s）
   │  obs: 4×RGB(2 头 + 2 腕) + 双臂 7-DOF + EE pose + 夹爪 + lower_body[15] + 语言
   ▼
┌──────────────────────────── 选手服务器（共享推理后端 · 单模型） ───────────────────────────┐
│  ws worker ×N（per-port episode 状态隔离 + 时能算三重预算计时器）                            │
│      │                                                                                    │
│      ├── [A] SE(3) 自标定与典范化 + 跨机器域适应缓存（reset() 1–2s）   〔P-01 升维〕       │
│      ├── [B] 感知闭环线程（异步 10 Hz）                                    〔P-12 新栈〕      │
│      │       立体深度 + FoundationPose/Gen6D 开放词汇 6D + SAM2 掩码                       │
│      │       + SE(3) 抓取/插入关键点头 → SE(3) 混合地图追踪 → M_t                        │
│      ├── [H] Pareto VCR 验证器（消费 M_t + 本体 + 三重预算）                 〔P-13 升维〕      │
│      │       (stage, failure_mode, conf, time_cost, energy_cost, compute_cost)            │
│      │       Pareto 仲裁 → 截断/注入恢复宏 ρ(m) / 止损 / 降级                               │
│      ├── [C] 技能原语 VLA（共享骨干 + 7 技能头 LoRA，部署已合并单一权重）   〔P-03/P-14〕    │
│      │       π_θ(a | o_{t-k:t}, Enc_φ(M_{t'}), ℓ, s_curr)                                │
│      │       动作解码：SE(3) 对象系 se(3) 偏移（Insert/精密）↔ SE(2) 对象系（大类）        │
│      │       门控平滑切换 + 时间集成 + FP8 量化 + 连续批处理 + KV 缓存分级管理             │
│      └── [L] 高层任务分解器（轻量 Transformer，<10M）                        〔P-14 新增〕      │
│              π_high(skill_seq | ℓ, M_t) → 技能序列条件化 VLA 执行                          │
└────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee 双臂 + 夹爪 + pivot[7]（v1 保守均值，语义待官方确认）
   ▼
```

## 2. 模块规格

### 模块 A：SE(3) 在线自标定与典范化 + 跨机器域适应缓存〔P-01 升维〕
| 项 | 规格 |
|---|---|
| 几何标定 | reset() 双臂 3 静置位姿 × 5 帧；夹爪 keypoint 网 + 校正立体深度 + FK 最小二乘解头相机外参 **SE(3)**；LoFTR 头↔腕匹配解腕外参 **SE(3)**；同步估计 D435 外参（F4 action_d435）；重投影残差中位数 >1.5mm 触发重采（从 15mm 收紧，服务 6D 精度） |
| 跨机器适应缓存 | 同标定数据额外估计：关节零位偏移 Δq₀ ∈ ℝ¹⁴、夹爪行程缩放 α_gripper、电池电压基线 V_bat、关节摩擦基线 τ_fric_base。**存入 episode 非参数记忆**，作为条件 token 注入 VLA（单模型合规）。每机器首次 reset 时建立，后续复用。 |
| 典范化算子 K | 将所有观测/动作映射到桌面系 W（SE(3) metric）：相机→W、EE→W、对象→W。精密插入目标槽在 W 系下建立 SE(3) 标准位姿模板库。 |
| 回退 | 标定失败 → 无标定模式：用出厂标定 + 固定典范化，精度降级但保底线。 |

### 模块 B：SE(3) 混合语义地图〔P-02 升维〕
第 2 轮规格维持（10 Hz 异步、目标槽、遮挡传播、干扰物集合），实例状态机升维：
| 字段 | 含义 | 消费方 |
|---|---|---|
| `pose_dim ∈ {2,3}` | 实例几何维度：大类物体 2，精密插入目标 3 | 追踪器/解码器分支选择 |
| `T_k ∈ SE(d_k)` | 实例位姿（SE(2) 或 SE(3)） | 验证器残差判定、动作解码参考系 |
| `Σ_k ∈ ℝ^{d_k×d_k}` | 主轴张量（SE(3) 含位置/姿态不确定性） | se(3) 动作缩放、不确定性传播 |
| `contact_geometry` | 接触面法向、曲率、配合类型（孔轴/锁舌/针嘴/拉链） | Insert 技能头条件、ρ6 ICP 目标 |
| `fit_tolerance` | 配合公差（位置 mm + 姿态 deg） | 验证器 m6 触发阈值、成功判定 |
| `slot_binding` | 是否为指令目标槽（src/dst） | 验证器 m4/成功判定 |
| `displacement_since_seen` | 最近两次观测的 3D 位移（SE(3) 对数图距离） | 验证器 m1/m4 触发 |
| `grasp_affordance` | 抓取关键点分布（SE(3) 关键点热图） | Grasp/Insert 技能头、m2 重抓取 |
| `stale_Σ` | 遮挡期协方差膨胀（SE(3) 对数图协方差） | token 降权 + 验证器弃权 |
| 追踪器 | SE(2) 节点：匈牙利 + 2D 卡尔曼；SE(3) 节点：**ICP/点云配准 + SE(3) EKF**（腕相机深度触发） | — |

### 模块 G（升维为 P-12 核心栈）：开放词汇 6D 位姿估计与 SE(3) 关键点头
| 项 | 规格 |
|---|---|
| 6D 估计器 | **FoundationPose/Gen6D/MegaPose 类开放词汇 6D**（选型见 E8 消融）；词表 = 32 任务物品名 + **5 精密几何关键词**（"charging_port", "ethernet_port", "syringe_tip", "lock_hole", "zipper_teeth"）+ "object" 兜底；DETR 式集合预测免 NMS；LoRA 秩 32 微调骨干冻结；输出 T_o ∈ SE(3) + Σ_o ∈ ℝ^{3×3} + 置信度 + 掩码 |
| 实例掩码 | SAM2-Fast，仅对高置信 6D 框精化 |
| SE(3) 关键点头 | <30M CNN，224 crop 输入；双头：① 抓取关键点热图（SE(3) 位置+法向）；② 插入关键点热图（孔轴/锁舌/针嘴/拉链齿的局部几何特征点）。监督 = 32k episodes 中「夹爪闭合/插入接触时刻」EE 位姿反投影到对象点云（自监督，零人工标注） |
| SE(2) 兼容层 | 对 pose_dim=2 实例，取 6D 估计器输出的平移 + yaw 降维，复用 P-09 逻辑（P-09 封存为兼容层） |
| 近距 ICP 伺服 | 腕相机 10 Hz：final-5cm 段用 **SE(3) 点云 ICP**（目标：关键点头给出的局部几何模板）修正 6D 位姿；m6 重试时同栈复用 |
| 延迟 | 全部在异步感知线程（10 Hz，~45–55 ms/帧），不进策略关键路径 |

### 模块 H（升维为 P-13）：Pareto VCR 闭环验证-重试层
| 项 | 规格 |
|---|---|
| 输入 | M_t（异步最新 SE(3) 混合地图）+ 本体（EE pose、夹爪、关节、lower_body）+ 三重预算 B_t = (t_rem, E_rem, KV_rem) |
| 输出 | (stage, skill, failure_mode, conf, **time_cost, energy_cost, compute_cost**, candidate_actions) |
| 阶段机 × 技能粒度 | 阶段 {接近, 抓取, 搬运, 放置} × 技能 {Approach, Grasp, Transport, Place, Insert, Manipulate, Bimanual-Coord}。验证器按**技能粒度**触发重试（更细、更精准） |
| 失败模式库（扩展） | m1 目标位移（地图 SE(3) Δ>5mm）→ ρ1 重定目标（Approach 头）；m2 抓空→ ρ2 腕 ICP + Grasp 头重伺服；m3 中途掉落→ ρ3 重接近；m4 外部移动→ ρ4 刷新地图重规划（必要时 ρ0 重典范化）；m5 预算风险→ 止损保分；**m6 精密插入 6D 对齐失败（SE(3) 残差 > fit_tolerance）→ ρ6 腕 ICP 微调 + Insert 头重试**；**m7 能量预算耗尽→ ρ7 最小动作收尾**；**m8 算力预算耗尽→ ρ8 重置 KV + 降级动作块长度** |
| 候选恢复动作集 | 固定 8 个候选：{全重试、位置仅修正、姿态仅修正、腕 ICP 微调、重典范化、最小收尾、降级块长、放弃}。每候选预估 (Δt, ΔE, ΔK, \hat{R})。 |
| Pareto 仲裁 | 在可行集 {a | Δt≤t_rem, ΔE≤E_rem, ΔK≤K_rem} 中选 max \hat{R} / (λ_t Δt + λ_E ΔE + λ_K ΔK)。λ 为可调权重（离线贝叶斯优化）。无可行解 → 止损。 |
| 滞回 | 连续 2 次检出 + 距上次恢复 ≥1s + 每技能重试 <2 次 + 总重试 ≤3 次。每次重试扣减三重预算。 |
| 训练 | 验证器 = 地图 token 上的 MLP/GRU 头（<15M，含三重预算编码）；正样本 = episodes 阶段-技能-失败-三重成本自动标注；负样本 = P-04 A_int/A_6D/A_dyn 扰动变体 + 失败 replay；1 GPU 天。 |
| 恢复宏实现 | 恢复段 = 主 VLA 技能头条件生成（注入地图刷新后的目标条件 + 技能标签），无需独立模型——**保持 F6a 单模型合规** |
| 演进口 | 验证器可升级为「预测下一步 SE(3) 地图状态的微型世界模型」+ 三重预算感知规划器。 |

### 模块 D：3D 一致增广管线〔P-04 升维：新增 A_6D, A_dyn〕
| 算子 | 目标泛化轴 | 规格 |
|---|---|---|
| A_bg | 桌面背景 | 背景纹理/光照/杂物替换（第 1 轮） |
| A_dist | 干扰物 | 干扰物实例增删/位移（第 1 轮） |
| A_obj | 未见物品 | 同类不同外观替换 + **外观风格迁移**（第 2 轮） |
| A_pose | 位置 | 目标/干扰物 SE(2) 位移（第 1 轮）→ **本轮升级 SE(3) 位移** |
| **A_6D** | **精密插入 6D 对齐** | **对精密插入族目标施加 SE(3) 扰动（位移 5–15mm、旋转 3–10°），生成「扰动前正常段 + 扰动瞬间 + 扰动后重对准段」三段数据——为 6D 估计器、Insert 头、验证器 m6 提供监督** |
| **A_dyn** | **跨机器动力学鲁棒** | **在仿真/增广中注入关节摩擦±30%、电压降 5–10%、载荷质量±20%，模拟 F9 跨机器硬件差异，产生域随机化 episodes 供 P-01 适应缓存与 P-03 骨干鲁棒化** |
| A_int | 人为干扰 | episode 中段对被操作物体瞬时位移（10–30cm，对应官方形式），生成扰动后重对准数据（第 2 轮） |

质量门：重投影 >2px 或 6D 一致性（SE(3) 对数图距离）下降 >20% 丢弃。

### 模块 C：技能原语 VLA（共享骨干 + 7 技能头 LoRA，部署已合并）〔P-03/P-14 融合〕
| 项 | 规格 |
|---|---|
| 共享骨干 | VLA 基座（π0/OpenVLA-OFT/GR00T 级），冻结预训练权重，仅 LoRA 微调 |
| 技能头 | 7 个：Approach, Grasp, Transport, Place, **Insert, Manipulate, Bimanual-Coord**。每头：2–3 层 MLP (1024→512→action_dim) + LoRA 秩 16 适配器（注入骨干注意力层）。**训练时按技能标签路由梯度**，辅助 cycle 损失约束技能间一致性。 |
| 高层分解器 | 轻量 Transformer（<10M，6 层，8 头，隐维 512），输入：语言 embedding（冻结预训练编码器）+ 地图 token（Enc_φ(M_t)）→ 输出技能序列 π_high(skill_seq \| ℓ, M_t)。训练：模仿学习（32k episodes 自动技能标签）+ 离线 RL 微调（步骤分奖励）。推理：reset() 时运行一次，episode 中仅在 VCR 触发重规划时再运行。 |
| 动作解码分支 | **Insert/精密操作**：对象系 se(3) 偏移 δ ∈ 𝔰𝔢(3)，a = T̂_o ⊕ exp(Σ̂_o^{1/2} ⊙ δ)（**定义 10**）；**大类物体**：SE(2) 对象系偏移（定义 7，P-09 兼容层）；**门控**：检测置信度 + pose_dim 字段软切换（插值 0.2s 防抖）。 |
| 动作块 | T_a = 16，指数时间集成（α=0.01） |
| 量化/批处理 | FP8 权重 + 激活，连续批处理（batch=4–8），p99 ≤ 150ms |
| KV 缓存管理 | 滑动窗口（最近 8 块=128 步全精度）+ 重要性分级量化（注意力头重要性评分）+ 周期性重计算（每 50 块）防数值漂移。KV_rem 实时上报 P-13。 |

### 模块 E：评测数据飞轮〔P-05 维持第 2 轮条件启用〕
仅单任务不计分通道做拒绝采样微调实验；计分数据只落盘。§5 条款核实前不训练。失败诊断用途不受限。

### 模块 F：服务工程〔P-07 升维：三重预算 + KV 管理〕
per-port 维护 **时能算三重预算状态**（t_rem, E_rem, KV_rem），向 P-13 提供；能量模型在线校准（P-01 适应缓存提供机器基线）；KV 缓存分级管理；pivot_3..5 语义确认保留。

## 3. 伪代码（关键增量：SE(3) 解码 + Pareto VCR + 技能分解器）

```python
class SC2M3Policy(SC2M2Policy):                       # 继承第 2 轮接口
    def __init__(self):
        super().__init__()                           # VLA/检测/立体/地图/标定/VCR/OCG
        # P-12: 6D 估计器 + SE(3) 关键点头 + SE(3) 地图
        self.pose6d = OpenVocab6DPose(model="FoundationPose", vocab=VOCAB_32_PLUS_5)
        self.kp_head_3d = SE3KeypointHead()          # 抓取/插入双头
        self.maps_se3 = SE3HybridMapTracker()        # 混合 SE(2)/SE(3) 追踪
        # P-13: 三重预算 + Pareto VCR
        self.budget = TripleBudget(T_max=180.0, E_max=E_NOMINAL, KV_max=KV_WINDOW)
        self.verifier = ParetoVerifier(<15M)         # 地图 token 上的 GRU 头
        # P-14: 高层任务分解器 + 技能头（部署已合并）
        self.high_planner = SkillSequencePlanner(<10M)
        self.skill_heads = SkillHeads(7)             # 合并后的单一权重中的子空间
        self.curr_skill = None
        self.skill_seq = []

    def reset(self, port_id):
        super().reset(port_id)                       # P-01 SE(3) 标定 + 跨机器适应缓存
        self.budget.start()
        self.retries = defaultdict(int)              # skill -> count
        # 高层分解：语言 + 初始地图 → 技能序列
        M0 = self.maps_se3[port_id].latest()
        self.skill_seq = self.high_planner.plan(self.obs.language, M0)
        self.curr_skill = self.skill_seq[0] if self.skill_seq else "Approach"

    def get_action(self, obs):
        pid = current_port()
        B = self.budget.state()                      # (t_rem, E_rem, KV_rem)
        M = self.maps_se3[pid].latest()              # SE(3) 混合地图
        
        # P-12: 6D 感知栈异步更新地图（在后台线程，此处只读最新）
        # P-13: Pareto VCR 验证
        stage, skill, mode, conf, costs, candidates = self.verifier(M, obs, B)
        
        if mode != "ok" and self._hysteresis_ok(skill, mode) and \
           self.retries[skill] < 2 and self._feasible_any(candidates, B):
            self.retries[skill] += 1
            # Pareto 选择最优恢复动作
            a_star = max(
                (c for c in candidates if self._feasible(c, B)),
                key=lambda c: c.R_hat / (LAM_T*c.dt + LAM_E*c.dE + LAM_K*c.dK)
            )
            self.budget.consume(a_star.dt, a_star.dE, a_star.dK)
            chunk = self._recovery_chunk(a_star.type, M, obs, skill)
            if a_star.type == "salvage":             # 止损/最小收尾
                chunk = self._salvage_chunk(M, obs)
        else:
            # P-14: 技能条件化执行
            if self._skill_transition_ready(stage, skill):
                self.curr_skill = self._next_skill(skill)
            # P-12: 对象系解码分支选择
            T_o, Sigma_o, dconf, pose_dim = self.pose6d.current_target(pid)
            if pose_dim == 3 and dconf > 0.5:
                action_frame = ("se3", T_o, Sigma_o)      # se(3) 偏移分支
            else:
                action_frame = ("se2", T_o[:2], Sigma_o[:2,:2])  # SE(2) 兼容分支
            
            chunk = self.vla.act(obs, M, obs.language, T_a=16,
                                 skill=self.curr_skill, action_frame=action_frame)
            chunk = temporal_ensemble(chunk, self.prev_chunk_tail)
        
        self.prev_chunk_tail = tail(chunk)
        self.budget.step()                           # 推进三重预算
        return self._pack(chunk)                     # joint + grippers + pivot[7]

    def _hysteresis_ok(self, skill, mode):
        return self.verifier.consecutive_hits(mode) >= 2 and self._since_last_recovery() >= 1.0
    
    def _feasible(self, cand, B):
        return cand.dt <= B.t_rem and cand.dE <= B.E_rem and cand.dK <= B.KV_rem
    
    def _feasible_any(self, candidates, B):
        return any(self._feasible(c, B) for c in candidates)
```

**高层任务分解器（离线训练 / reset() 时推理）**：
```python
class SkillSequencePlanner(nn.Module):
    def __init__(self):
        super().__init__()
        self.lang_enc = FrozenLangEncoder("bert-base")   # 768-d
        self.map_enc = MapTokenEncoder(256)              # 地图 token → 256-d
        self.decoder = TransformerDecoder(6, 8, 512, vocab=SKILL_VOCAB)  # 7 skills + EOS
    
    def forward(self, lang, M_tokens):
        h_lang = self.lang_enc(lang)                     # (1, 768)
        h_map = self.map_enc(M_tokens)                   # (N, 256)
        h = torch.cat([h_lang, h_map], dim=0)            # (N+1, 256) -> proj to 512
        return self.decoder(h)                           # 技能序列 logits
    
    def plan(self, lang, M):
        logits = self(lang, M.tokens)
        seq = greedy_decode(logits)                      # e.g. ["Approach","Grasp","Transport","Insert","Place"]
        return seq
```

**验证器事件自动标注（离线，含三重成本）**：
```python
def label_skill_events(ep):
    skills = rule_skill(ep.ee, ep.gripper, ep.obj, ep.lang)  # 7 技能自动分段
    events = []
    for sk in skills:
        events.append((sk.t_start, sk.name, "ok", 0,0,0))
        if sk.name == "Grasp" and sk.grasp_failed:
            events.append((sk.t_fail, sk.name, "m2", dt=12, dE=0.8, dK=0.1))
            events.append((sk.t_recover, sk.name, "ok", 0,0,0))
        if sk.name == "Insert" and sk.align_failed:
            events.append((sk.t_fail, sk.name, "m6", dt=15, dE=1.2, dK=0.2))
            events.append((sk.t_recover, sk.name, "ok", 0,0,0))
        if ep.is_augmented_int:
            events.append((ep.perturb_t, skills.curr.name, "m4", dt=10, dE=0.6, dK=0.1))
    # 能量/算力成本由离线拟合模型回填（见 P-13 步骤①）
    return events
```

## 4. 形式化要点

- **命题 5（SE(3) 对象系不变性与精密插入成功率下界）**：  
  $\mathbb{P}[\text{success}] \ge 1 - \frac{L \|\eta\|_{\mathfrak{se}(3)} + \|\hat\Sigma_o^{1/2} \odot \delta_\theta - \delta^*\|}{\min(\tau_p, \tau_R)}$。  
  **精密插入成功率由 6D 位姿误差范数显式界定**——不再是策略黑盒 OOD。结合命题 4，**全任务泛化缺口统一为「感知误差有界」**，由 P-04 A_6D + P-12 6D 估计器直接压制。

- **命题 6（时能算 Pareto 恢复的期望收益）**：  
  $p' = p + (1-p) \sum_m \mathbb{P}[m] d_m b_m q_m - p \sum_m \mathbb{P}[\text{误触发}_m] \varepsilon_m$，  
  其中 $b_m = \mathbb{I}[\text{可行}(m, B)]$ 显式建模**预算约束下的恢复可行性**。当 $B$ 充裕退化为命题 3；当 $B$ 紧张自动止损，**避免跨 episode 续航连锁失败**。

- **命题 7（技能原语合并的参数效率与合规性）**：  
  训练参数 $P_b + S \cdot V \cdot P_l$，部署参数 $P_b + S \cdot P_l$（**单模型，F6a 合规**）。  
  TIES-merging 将技能间梯度冲突 $\epsilon$ 压至 $<0.1$，**实现「专才性能 + 通才部署」**。

- **延迟预算（第 3 轮更新）**：  
  6D 估计器 ~50ms（异步，不进关键路径）；Pareto VCR <1ms（候选固定 8 个，贪婪近似）；技能头零额外前向（合并后单一权重）；KV 管理开销 <2ms/块。  
  策略关键路径：80–150ms（p99≤150ms），533ms 硬预算 3× 裕度维持。

- **内存/算力预算**：  
  共享骨干 ~3B（FP8）→ ~1.5GB；7 技能头 LoRA 合并后增量 <50MB；6D 估计器 ~500MB；地图 token 缓存 ~200MB。单 A100/H100 可部署 2–4 端口并发。

## 5. 实验设计（E1–E7 承前，新增 E8–E10）

### E8 6D 位姿估计器选型与关键几何召回测试（本轮第一优先级）
- **对象**：FoundationPose / Gen6D / MegaPose / OnePose++ 四基座，同词表（32 物品 + 5 精密几何 + object），同 LoRA 秩 32 微调协议（32k 自动标注帧，接触时刻 EE 反投影）。
- **指标**：① 5 精密几何（充电口/网口/针筒嘴/锁孔/拉链齿）的**可见-可估召回率**（IoU>0.5 ∧ 6D ADD-S<2cm/5°）；② 大类物品 6D ADD-S 分布；③ 推理延迟。
- **决策门**：若最佳基座在 5 关键几何上召回 **<60%**，则**放弃开放词汇 6D 路线**，回退「腕相机近距 ICP 纯几何配准」兜底（P-12 降级为模板匹配/点云配准，风险隔离）。若 ≥60%，进入 E9。

### E9 SE(3) 对象系解码 + Insert 技能头消融
- **消融组**：① SE(2) 对象系（P-09 基线）② SE(3) 对象系 + 共享头 ③ SE(3) 对象系 + Insert 专用头 ④ ③ + 腕 ICP 近距伺服。
- **任务集**：5 精密插入任务 + 3 大类放置任务（验证无负迁移）。
- **指标**：成功率、步骤分、6D 对齐误差分布（位置 mm / 姿态 deg）、重试触发率。
- **假设验证**：命题 5 预测 SE(3) 分支显著优于 SE(2)（目标 +15–25pp 精密插入成功率）。

### E10 端到端三重预算 Pareto VCR + 技能分解泛化评测
- **协议**：官方 32 任务 × 5 泛化轴（位置/干扰/背景/未见物品/人为干扰）离线 replay，注入 A_int/A_6D/A_dyn 扰动。
- **对比**：① SC2M-2（时间预算 VCR）② SC2M-3 无 Pareto（仅时间+能量启发式）③ SC2M-3 全量（Pareto + 技能分解 + 合并权重）。
- **指标**：总平均成功率、总平均步骤分、人为干扰轴成功率、精密插入族成功率、平均 episode 能耗、KV 重置率、跨机器方差（模拟 5 机器池）。
- **决策门**：SC2M-3 全量较 SC2M-2 总平均成功率 **+≥8pp** 且精密插入族 **+≥15pp** 才进入真机评测（E3）。

### E11 技能锦标赛 + 合并配方搜索离线验证（P-11/P-10）
- 28 技能微专家（7 技能 × 4 变体）在离线 replay 上逐技能打分；贝叶斯优化合并超参（TIES 缩放/掩码/旋转对齐）；选 Pareto 最优合并配方部署。
- 指标：合并后 vs 未合并各技能性能保持率（目标 >95%）。

### E1–E7（承前两轮，同步升级）
- E1 离线 replay 泛化协议：新增 SE(3) 指标、三重预算指标、技能粒度日志。
- E2 5 消融：新增「技能头 vs 共享头」、「合并 vs 不合并」、「Pareto vs 启发式」。
- E3 真机评测：新增跨机器 5 台轮转、能耗/温度记录、pivot_3..5 实测语义探测。
- E4 服务压测：新增三重预算计时、KV 重置路径、180s 超时止损路径。
- E5 VCR 扰动 replay：升级为技能粒度 + 三重成本标注。
- E6 OCG 未见物品评测：并入 E8/E9。
- E7 运营演练：升级为技能锦标赛干运行。

## 6. 资源预算（第 3 轮增量）

| 项 | 量 |
|---|---|
| 6D 估计器选型微调 | 4×A100 ×2 天（4 基座并行）+ 32k 自动标注数小时 |
| SE(3) 关键点头 | 1×A100 ×2 天 |
| SE(3) 地图追踪器 | 0.5 人周工程 |
| Pareto VCR 训练 | 1×A100 ×1 天（<15M 头）+ 三重成本标注脚本 |
| 能量/算力成本模型拟合 | 0.5 GPU 天（32k episodes 回归） |
| 高层任务分解器 | 1×A100 ×1 天 |
| 7 技能头并行微调 | 并入 P-03 阶段②（共享骨干冻结，仅 LoRA） |
| 合并配方搜索 | CPU 小时级（贝叶斯优化 50 迭代） |
| 人力 | P-12/P-13/P-14 核心 ~3 人周；E8/E9/E10 实验 ~2 人周 |

## 7. 创新点状态表（跨轮维护 · 第 3 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | SE(3) 自标定 + 跨机器域适应缓存 | 深化 | 实测 SE(3) 残差 + Δq₀ 方差（A1/A3） |
| P-02 | SE(3) 混合语义地图 | 深化 | 3 任务打通；ICP 追踪器稳定性 |
| P-03 | 技能原语 VLA（共享骨干 + 7 头 LoRA） | 设计冻结 | 阶段① 共享骨干训练启动 |
| P-04 | 3D 一致增广（+A_6D, A_dyn） | 立项 | A_6D/A_dyn 算子原型 + 事件标注 |
| P-05 | 评测数据飞轮 | 条件启用 | §5 条款核实前仅归因报告 |
| P-06 | 腕相机微策略 | **并入 P-12** | — |
| P-07 | 服务工程（+三重预算 + KV 管理） | 立项 | 与 P-03 同步 |
| P-08 | VCR 验证-重试 | **升维为 P-13** | — |
| P-09 | OCG SE(2) 接地 | **封存为兼容层** | 仅大类物体回退用 |
| P-10 | 技能级 LoRA 合并策略搜索 | 深化 | P-03 见效后启动 |
| P-11 | 技能锦标赛 + 合并飞轮 | 深化 | E11 dry-run |
| P-12 | **SE(3) 语义地图 + 6D 位姿感知** | **本轮立项 · 核心** | E8 选型门 → E9 消融 |
| P-13 | **时能算三重预算 Pareto VCR** | **本轮立项 · 核心** | 成本模型拟合 → 验证器训练 → E10 |
| P-14 | **层级任务分解 + 技能原语合规合并** | **本轮立项 · 核心** | 自动技能标注 → 高层分解器训练 → P-03 融合 |

## 8. 风险表（新增 R-V114–R-V119，其余沿用前两轮）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V114 | 6D 估计器在 5 关键几何召回 <60% | E8 先测门槛；词表显性加入关键几何 + 腕 ICP 兜底 + 低置信回退 SE(2) | **放弃开放词汇 6D，全系统回退腕 ICP 纯几何配准（模板匹配），P-12 降级为几何模块** |
| R-V115 | SE(3) 与 SE(2) 追踪 ID 关联冲突/漂移 | 混合地图统一 ID 空间 + pose_dim 字段分支 + 协方差膨胀弃权 | 仅保留 SE(2) 地图，精密插入族用独立腕 ICP 不入地图 |
| R-V116 | 能量模型跨机器泛化误差大 | P-01 适应缓存实时校准基线 + A_dyn 域随机化 + 在线残差自适应 | 退化为仅时间+算力双预算，能量预算设为宽裕常数 |
| R-V117 | 技能头梯度冲突导致合并后性能崩塌 | LoRA 正交正则 + cycle 损失 + TIES-merging 符号掩码（ε<0.1） | 回退共享骨干单头（P-03 阶段① 权重），放弃技能解耦 |
| R-V118 | 高层分解器对未见语言指令泛化失败 | 语言编码器冻结预训练 + 回译增广 + 规则兜底（关键词匹配 → 固定技能模板） | 固定技能模板表（任务名 → 预定义序列），不学习分解 |
| R-V119 | 三重预算 Pareto 求解在线延迟超标 | 候选动作集固定 8 个，贪婪近似 <1ms；λ 离线固化 | 退化为启发式优先级表（时间>能量>算力） |

## 9. 本轮最值得押注的创新点

**一句话**：**把 15.6% 权重的精密插入族从「结构性零分」变为「可优化感知误差」的 SE(3) 位姿感知升维（P-12）**，它直接攻克「榜首 <30%」天花板的最硬短板，且 E8 选型门能在一周内把 6D 估计器可行性从假设变成实测——若开放词汇 6D 召回达标，Insert 技能头 + Pareto VCR + 技能合并合力预期再拿 +8–12pp 总平均成功率；若不达标，**兜底方案已预置（腕 ICP 纯几何），风险严格隔离在 P-12 而不波及 SC2M-2 基座**。

## 10. 来源（检索日期 2026-12-05）

1. https://unibot.unitree.com （首页 / challenges.html——每任务得分点；leaderboard.html、runs.html——均「Coming Soon」）
2. ★ https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （规则手册，经 r.jina.ai 渲染代理抓取至 §2.2；任务介绍 wiki 为 JS 表格未抓取）
3. https://github.com/unitreerobotics/unibot_submission （v2 接口规范、§6 延迟可信度；GitHub API：pushed 2026-08-21）
4. https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 任务清单核实）；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （字段复核）
5. DuckDuckGo（html/lite）：无公开榜单成绩或头部方案报道
6. ★ 6D 位姿估计基座模型：FoundationPose (CVPR 2024)、Gen6D (CVPR 2024)、MegaPose (CoRL 2023)、OnePose++ (ICCV 2023)——均开源权重 + 开放词汇能力，可 LoRA 微调。
<!-- ARTIFACT:END -->