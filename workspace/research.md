<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B10（灵感循环 · VLA / 双足机器人 / 抓取规划）

**本轮随机灵感词**：VLA、双足机器人、抓取规划

**消歧说明**：沿用 UB-B6/B7/B8/B9 确认的「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，32 真机桌面任务）为唯一对象。本轮实时抓取复核（检索日期 2026-12-03，全部 live 全文）：提交仓库 README、挑战赛页、排行榜页、WLA 项目页、ER-1 模型卡、官方公告共 6 处，获得 5 条一级事实（F-B1001..F-B1005）——最关键的是 F-B1001：**动作接口 `action.pivot [7]` 官方描述为 "Lower-body / pivot target"（下身/枢转目标），观测含 `observation.state.lower_body [15]` 下身本体感受**，使「双足机器人」灵感词获得直接接口依据；另含一处对 B9 的诚实修正（F-B1004：ER-1 基准数值列对位，EmbSpatial 88.9 / RoboSpatial 73.1）与一处竞争情报更新（F-B1003：排行榜「即将发布」占位）。

**本轮定位与继承关系**：承接 UB-B9（OpenSkill-VLA），顺延编号 UB-B10，开启「StableGrasp-VLA（抓取候选场 × 双足稳定双层 × 抓取条件化）」子线（命题 P-B1001 起、风险 R-B1001 起、事实 F-B1001 起、实验 e-B100 系列、探针 T-B1001/T-B1002）。三个灵感词的转译（依据 F-B1001/F-B1002/F-B1004 + 继承 F-B803/F-B801 + 几何第一性原理）：

- **VLA → 把「抓哪里」从隐式先验显式化（IP-B1001/IP-B1003）**。B9 已把「怎么动」结构化（技能 token 软条件化），但抓取目标仍是 VLA 隐式知识 + B802 的 d̂/n̂ 标量接地。F-B1002 确认任务集一级类别就是「抓取、放置与双手协调」——抓取是任务成败的充分算子，也是未见物品/位置变化场景的第一失效点。转译为**显式抓取候选场 GCF**：从既有 SGBM 立体深度 + ER-1 检测框生成解析反抓取候选 (T_g, w, d̂_g)，goal-token/FiLM 软条件化动作头，并作为 R-MPC 对齐伺服的显式目标。零外部数据、零新增在线模型、仅相位切换点 ~1–2ms，不进 5ms 执行步预算。
- **双足机器人 → 双层全身稳定（IP-B1002）**。F-B1001 确认 pivot[7]=下身目标 + lower_body[15] 可感知：腿不能「恢复」平衡（无步态级接口语义）但可以「参与」平衡。转译为 **BSC 主动稳定（软）+ BSP 硬投影（被动）双层**：BSP=运动学 CoM + 支撑多边形裕度 m_stab ≥ m_min 的逐块投影（解析、~0.2ms、任何 pivot 语义假设下都成立的安全底座，非 κ 信号，κ 保持 8）；BSC=从 32k episodes 远端工况回归演示 pivot 分配（仅臂单独不可达时激活、置信门 + 30% dropout）。任何「步态/落脚规划」转译都与 7 维 pivot 的接口现实不符，修剪。
- **抓取规划 → 与 VLA 转译合并为同一主线（IP-B1001）**。质量评分 Q_g = Ferrari–Canny ε（解析，2 接触软指 wrench 锥）+ 可达性 + B9 属性先验融合（尺寸→宽度窗、可抓轴→接近锥）；top-K=3（与 B804 重排 / B903 多假设统一）潜在价值择优；演示抓取从 32k episodes 夹爪闭合事件离线提取，训练轻量一致性打分器（~0.5M 参数，0.5 GPU·天）。BSP 反向过滤候选：所需下身前倾违反稳定裕度的候选在生成期即剪枝——GCF 与 BSP 在同一变量（CoM/支撑几何）上耦合。

**本轮实时核实事实（检索日期 2026-12-03，全部 live 全文）**：
- F-B1001：提交仓库 README 全文复抓（接口未变更 + 关键澄清）：`action.pivot [7]`="Lower-body / pivot target"；`observation.state.lower_body [15]`；joint/ee 控制空间互斥（joint = 双臂 7+7 + 共享 pivot[7]/gripper[1]×2 = 23 维）；四相机 480×640 RGB + 语言指令；action_chunk_size=T_a；评测 N 台真机 = N 连续端口（8765 起，端口数必须恰等于 N）；§6 交互质量条款（逐步延迟与变异性、动作统计规律可能随成绩公开展示）。来源：github.com/unitreerobotics/unibot_submission（live）。
- F-B1002：挑战赛页复确认 32 任务/32000 episodes/169h；任务集描述明示「涵盖抓取、放置与双手协调」。来源：unibot.unitree.com/challenges.html（live）。
- F-B1003：排行榜页公开静态页为「即将发布 Coming Soon」占位、无数据行——比 B9「动态加载需会话」更明确：官方口径=尚未发布；「榜首 <30%」维持用户侧情报/继承状态。来源：unibot.unitree.com/leaderboard.html（live，诚实登记）。
- F-B1004：WLA 项目页 + ER-1 模型卡复抓：ER-1 基准数值**列对位修正**——EmbSpatial 88.9、RoboSpatial 73.1（B9 轮 F-B901 误记 EmbSpatial 73.1，本轮修正；RefSpatial 61.7 / Where2Place 82.0 / Pixmo-Point 73.8 / RoboVQA 62.4 / CV-Bench 88.6 复确认，另 SAT 76.0 / VSR 88.1 / ERQA 50.0）；ER-Flow RVQ 三组件官方明示 EEF 位姿 / EE 关节（夹爪+灵巧手）/ **下身关节**（<LOWER_START> 离散通道）——下身动作有官方训练通道，与 B9 五组拓扑互证；Qwen3-VL-4B、5M+ 样本、Apache-2.0、模型树已现 1 个第三方量化。来源：unigen-x.github.io/unifolm-wla.github.io + HF 模型卡（live）。
- F-B1005：官方公告复抓（凤凰网 2026-07-10）：DAPTO 2、五泛化场景（位置变化/干扰物存在/桌面背景差异/未见物品/人为干扰）、评分=平均成功率+平均步骤分——F-B906 全部复确认。来源：news.qq.com/rain/a/20260710A09S2Q00（live）。

**直觉与动机**：

1. **VLA 的最后一块隐式知识应该被显式化**。端到端 VLA 把抓取压在网络权重里，域外泛化（未见物品、位置变化）时这正是「榜首 <30%」（继承情报，F-B905/F-B1003 诚实登记）的失效点之一；ER-1 属性先验只给两个标量（开度+接近锥），没有 6D 位姿候选。解析反抓取候选是唯一零外部数据成本的显式化路径，且与 B9 形成正交分解：技能给「运动模式」，抓取给「空间目标」。
2. **双足的物理约束应该被硬编码，下身的能力应该被数据唤醒**。CoM/支撑多边形是一阶可计算的解析量（<0.2ms），做成投影层比让网络隐式学会「不要伸太远」更可靠、可审计、可回归测试——与 B801 守卫框架（OTG_brake/clip_safety）同一范式，只是新增一个约束维度。而 F-B1001 的 pivot=下身事实意味着演示数据里本来就有全身协调的监督信号：32k episodes 的远端抓取段天然包含「怎么用下身配合前伸」的示范，BSC 只是把它们检索出来作为软先验，不发明新控制。
3. **三处天然咬合，工程增量最小**：候选选择复用 B804 相位切换点价值择优（K=3 统一）；候选条件化复用 B901 的 FiLM 入口与回退链（只加一层相位门仲裁）；候选 T_g 直接成为 R-MPC（B501）对齐伺服的显式目标。三个继承机制同时获得更具体的输入。
4. **抓取是五泛化场景的公共下游**：位置/干扰物/未见物品三类场景的失败最终都表现为「抓错位姿」；显式候选 + 属性过滤把 B9 对策矩阵的三行落到同一变量上，e-B103 检验叠加收益。
5. **诚实优先**：SGBM 深度在透明/反光物体上会失效，反抓取假设（刚体/固定摩擦 μ=0.4/双指对抓）在细长与柔软物体上会失效——把「哪里会失效」写成先验关闭条件（T-B1001 深度探针 + 按物体类别分层门禁），只在能证明有效的类别上承诺收益，透明/柔软只登记不设门禁。

**关键洞见**：
- A-B1001（抓取规划→GCF）：解析反抓取候选 + ε 质量 + 可达性 + 属性先验融合 + top-K 潜在价值择优 + 双出口（条件化/伺服）+ BSP 预过滤。
- A-B1002（双足→双层稳定）：BSP 硬投影（被动、解析、pivot 语义无关的安全底座）× BSC 主动稳定（软、数据驱动、T-B1002 语义探针先行）；抓后最坏负载 Δc_worst 复核；大幅投影联动收缩盲窗。
- A-B1003（条件仲裁）：相位门 λ_s(φ)/λ_g(φ) 残差式 FiLM 组合；回退链升级三级：抓取条件→技能条件→纯 VLA。
- A-B1004（飞轮 v4）：Q_score v4 +grasp 维度；技能条目 schema v2（+g_ref）；τ_g/τ_ret 按物体类失败统计再校准。
- A-B1005（合规与部署）：GCF/BSP 纯解析零学习；抓取条件=输入特征（与技能 token 同口径申报，Q-B1002）；N 端口=N 台真机硬约束（F-B1001），默认独立实例、共享后端仅压测后启用。

**子轮预告与灵感词预案**：延续 B8/B9 预埋（接触动力学/柔顺、KV 复用/投机解码、事件相机、多智能体/双臂冲突、课程学习、模型合并/LoRA 组合）+ 新增：①触觉/力觉/灵巧手（若出现——与 B8「力觉传感器」修剪冲突，需先论证解除条件）；②导航/移动/底盘（若出现——BSP 升级为移动支撑约束）；③仿真合成/域随机化（若出现——抓取合成数据，需过 Q-B902 数据纪律）。

**本轮最大风险（一句话）**：SGBM 深度质量 × 解析反抓取假设（刚体/固定摩擦/双指对抓）在透明、反光、细长、柔软物体上的系统性失效——错误候选会同时误导条件化与 R-MPC 伺服并被 T_a=8 开环块放大，而 BSP 又会把错误抓取「稳定地」执行到底；缓解靠 T-B1001 深度探针先行 + 按物体类别分层门禁 + 三级回退链。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · StableGrasp-VLA（抓取候选场 / 双足稳定双层 / 抓取条件化 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 OpenSkill-VLA（UB-B9）线上推进，开启「StableGrasp-VLA」子线；整体覆盖上轮产物，继承全部骨架资产，并依据本轮 live 复抓做三处诚实修订（F-B1001 pivot 下身语义确认、F-B1003 排行榜「即将发布」、F-B1004 ER-1 数值列对位修正）。主清单每点含动机、差异、可行性、资源、步骤与风险。

### 0.1 本轮新增核心点

**IP-B1001 抓取候选场 GCF（Grasp Candidate Field；本轮主投注，升级 IP-B802 位姿接地 / IP-B902 属性先验为显式 6D 候选）**
- 动机：F-B1002 官方任务集一级类别即「抓取」；32 任务绝大多数成败判据是抓取成败；B802 只给 d̂/n̂ 标量、B902 只给（开度, 接近锥）二元先验，均无 6D 位姿候选；解析反抓取候选零外部数据、零新增在线模型。
- 与现有方案差异：把「抓哪里」从隐式先验变成显式候选变量 (T_g, w, d̂_g)，可打分、可择优、可回退；候选生成仅相位切换点（~1–2ms），不进 5ms 执行步预算。
- 结构：SGBM 立体云 ∩ ER-1 检测框 → ROI 体素云（N=512）→ fibonacci 64 方向对极采样 → 反抓判据（摩擦锥 α=arctan 0.4）→ 宽度窗过滤 → BSP 预过滤（ℓ_req、m_stab）→ 质量 Q_g=0.5·ε+0.3·q_reach+0.2·q_attr−0.3·pen_col → top-3 潜在价值择优 + Q_θ 一致性重排。
- 训练：L_rank（margin ranking vs 演示抓取距离 ∧ episode 成败），0.5 GPU·天一次性；τ_g 按 recall@3 ≥ 90% 校准。
- 落地步骤：①演示抓取提取 →②候选生成管线 →③打分器训练与 τ_g 校准 →④T-B1001 深度探针 →⑤e-B100/e-B101。
- 所需资源：管线 1 天 + 打分器 0.5 GPU·天 + 实验 1 天。
- 风险：深度质量×物体类失效（R-B1001，T-B1001 探针先行）。

**IP-B1002 双足稳定双层（BSC 主动稳定 × BSP 硬投影；本轮主投注，F-B1001 直接驱动）**
- 动机：F-B1001 确认 pivot[7]=「Lower-body / pivot target」（下身可控）+ lower_body[15]（下身可感知）；G1 双足站立下远端抓取的 CoM 偏移是位置变化场景（e-B90a 目标 ±10cm）的系统性风险。
- 双层：①**BSP 被动硬投影**——运动学 CoM + 支撑多边形裕度 m_stab ≥ m_min 逐块投影（解析、~0.2ms、任何 pivot 语义下成立的安全底座、非 κ 信号，κ 保持 8）；抓后最坏负载 Δc_worst 复核；大幅投影（s*<0.8）联动下一调用收缩盲窗 h←min(h,4)。②**BSC 主动软先验**——从 32k episodes 远端工况回归演示 pivot 分配 π_pivot^demo(臂轨迹特征, T_g)（~0.2M MLP，0.5 GPU·天），仅在 ℓ_req > ℓ_arm（臂单独不可达）时以置信门 + 30% dropout 激活，lower_body[15] 经 EKF 反馈校正 CoM 估计；层级 BSC（软）→ BSP（硬），BSP 对 BSC 输出同样生效。
- 与现有方案差异：B8 守卫框架管「动作幅度的安全投影」（OTG/clip_safety），本点管「全身质心约束」——同一范式的新约束维度；BSC 是数据驱动的演示先验，不是步态控制器。
- 所需资源：1.5 天（含 e-B102；BSC 回归 0.5 GPU·天一次性）。
- 风险：pivot 语义不明（R-B1002，T-B1002 探针先行）；CoM 模型误差（R-B1003）。

**IP-B1003 抓取条件化与三级回退链（Grasp-Conditioned VLA + Arbitration；本轮主投注，升级 IP-B501/B901 条件栈）**
- goal token t_g=MLP_g([p_g; R6(T_g); w; d̂_g; Q_g]) → FiLM_grasp 与 B901 技能条件残差式组合（相位门 λ_g/λ_s 划分）；双出口：动作头条件化 + R-MPC 对齐伺服目标 T_pre→T_g（B501 升级，显式位姿伺服）。
- 回退链（三级，优先级固定）：抓取条件（Q_g≥τ_g ∧ post_check_g）→ 技能条件（B9 链）→ 纯 VLA；post_check_g = 块首步执行后 ‖T_ee−T_pre‖≤2cm ∧ ∠(d̂_ee,d̂_g)≤15° ∧ |w_open−w|≤8mm，失败整块降权回退。
- 训练：L_grasp=‖π(z,g*)−a‖²（approach/grasp 相位窗口加权）+ 30% dropout（保回退路径强度，与 B901 同款）。
- 所需资源：1 天（复用 B901 FiLM 入口）。

**IP-B1004 飞轮 v4 与 Q_score v4（升级 IP-B905/B805）**
- Q_score v4 = 0.30·success + 0.23·smoothness + 0.13·coverage + 0.14·(1−anomaly) + 0.10·pose_tracking + 0.05·generalization + 0.05·grasp（grasp-critical 子集分臂成功率；权重和=1.00）。
- 技能条目 schema v2：s_i=(E_pre, P_i, post_i, f_i, **g_ref**)（参考抓取，供抓取-技能联合检索与 post 联检）；τ_g/τ_ret 按物体类失败统计再校准；KS 检验 p<0.05 单调入库维持（P-B904）。
- B303 登记新增：候选命中率/误选率、τ_g 触发与回退链占比、BSP 激活率/投影幅度分布、BSC 激活率、条件冲突率、分物体类抓取成功率。

**IP-B1005 多端口部署与合规登记（新增，低成本，F-B1001 §5/§6 直接驱动）**
- N 台评测机 = N 连续端口（8765 起，端口数必须恰等于 N，F-B1001）：默认 Approach 1 独立实例（最稳），显存不足才共享后端（并发 + 状态隔离为 e-B102 压测项）；§6 交互信用条款（逐步延迟稳定、动作统计无异常）与 B8 固定形状/延迟纪律一致——BSP ~0.2ms、GCF 仅切换点、FiLM ~0.2ms 全部有界，不引入延迟毛刺。
- 合规：GCF/BSP 纯解析（无外部数据/无许可）；打分器/BSC 仅用官方 32k episodes；抓取条件=输入特征（与技能 token 同口径申报，Q-B1002）；单权重红线零接触；ER-1 int4 常驻继承（Apache-2.0）。

### 0.2 继承点状态（不推倒重来；含诚实修订）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B901 技能 token 检索库 | 升级 | pivot 组语义确认为下身（F-B1001），RVQ 拓扑与官方 EEF/EE/下身三组件对齐获直接证据（F-B1004）；schema v2（+g_ref）；τ_ret 再校准并入飞轮 v4 |
| IP-B902 ER-1 副脑 | 修订 | 基准数值列对位修正（EmbSpatial 88.9/RoboSpatial 73.1，F-B1004）；域差探针 T-B901 维持；属性先验升级为 GCF 候选过滤器（宽度窗+接近锥） |
| IP-B903 五场景对策矩阵 | 升级 | 位置变化行：+GCF 多假设 + BSC 全身可达扩展；未见物品行：+GCF 按属性生成候选（无需实例先验）；其余三行维持 |
| IP-B904 ER-Flow mask 双用途蒸馏 | 保留 | λ_mask=0.1、三用途不变；下身 RVQ 官方通道（F-B1004）与五组拓扑互证 |
| IP-B905 飞轮 v3 | 升级 | → v4（IP-B1004） |
| IP-B906 社区资产/合规 | 扩展 | +多端口部署条款（IP-B1005）；GGUF/int4 链路维持 |
| IP-B801 固定形状守卫分块 | 升级 | +BSP 投影层（守卫栈新增一环）；大幅投影联动 h 收缩；T_a=8/h 调度/守卫后缀不变 |
| IP-B802 目标相对位姿接地 | 升级 | d̂/n̂ 初始化接入 g*（候选即先验）；四重门控维持 |
| IP-B803 潜在世界模型蒸馏 | 保留 | ER-Flow mask 主教师不变 |
| IP-B804 相位切换点重排 | 升级 | 价值择优复用为候选选择（K=3 统一）；+mask 覆盖度维持 |
| IP-B805 质量打分器/块级 IQL | 升级 | Q_score v4 |
| IP-B701 Context-Memory/Task-Graph | 保留 | z_ctx 供 E_pre 与 q_reach |
| IP-B702 UniBot-Native 动作头 | 保留 | 五组拓扑不变（pivot=下身语义确认）；+FiLM_grasp 入口 |
| IP-B703 IQL 飞轮 | 升级 | 见 IP-B1004 |
| IP-B601 OV-Obj ROI | 保留 | 轻量备胎（B9 降级决定维持） |
| IP-B501 R-MPC | 升级 | 对齐/插入伺服目标 = T_pre→T_g 显式位姿（IP-B1003 双出口之一） |
| IP-B502 三层部署栈 | 扩链 | +多端口 N 实例/共享后端条款（F-B1001）；延迟分解更新（e-B102） |
| IP-B503 规格工厂 | 深化 | TaskSpec + grasp_config（μ、K、τ_g、宽度窗）+ stability_config（m_min、δ_f、ℓ_max） |
| IP-B303 多端口/B306/B307 | 深化 | 登记表新增见 IP-B1004 |
| 其余 B101/B203/B204/B401/B404/B405/B406/B304 | 保留 | 全量继承 |

### 0.3 本轮修剪（明确不做）

- **腿部精细步态/落脚规划/动态平衡控制**：pivot 仅 7 维、下身语义未明（Q-B1001）；只做 BSC 软先验 + BSP 硬投影，步态级控制修剪。
- **力觉/触觉抓取校验**：维持 B8 修剪；T-B1001 视觉判据替代。
- **接触-rich 仿真整定摩擦系数**：μ=0.4 保守常数 + 按类失败统计再校准；差异仿真成本高、收益不确定。
- **每步在线候选重生成**：仅相位切换点/扰动后重生成（40ms 预算红线）；块内候选固定。
- **外部抓取数据集（GraspNet 等）预训练**：维持 B8 数据纪律；纯解析 + 官方数据打分器。
- **透明/柔软物体的抓取收益承诺**：只登记不设门禁（诚实优先）。
- **B9 全部修剪维持**：在线大模型副脑主路径、硬路由技能专家、零样本新技能、外部数据混入策略训练、WMA-0 在线 rollout、大幅重训主干、视频世界模型生成、事件相机、在线适应、力觉传感器。

## 1. 赛事事实核查表（本轮全部 live 复抓，检索日期 2026-12-03）

| 编号 | 事实 | 来源 | 状态 |
|---|---|---|---|
| F-B1001 | 提交仓库 README 全文复抓（接口未变更 + 关键澄清）：动作 `action.pivot [7]` 官方描述为 **"Lower-body / pivot target"（下身/枢转目标）**，观测含 `observation.state.lower_body [15]`（下身本体感受）；joint/ee 控制空间互斥（joint=双臂 7+7 + 共享 pivot[7]/gripper[1]×2=23 维）；四相机 480×640 RGB + 语言指令；action_chunk_size=T_a；评测 N 台真机 = N 连续端口（8765 起，端口数必须恰等于 N）；§6 交互质量条款（逐步延迟与变异性、动作统计规律可能随成绩公开展示） | github.com/unitreerobotics/unibot_submission（live 全文） | 新增 |
| F-B1002 | 挑战赛页 live 复抓：32 任务/32000 episodes/169h 确认；任务集描述明示 **「涵盖抓取、放置与双手协调」**（grasping, placement and bimanual coordination）——「抓取」为任务集一级类别 | unibot.unitree.com/challenges.html（live） | 新增 |
| F-B1003 | 排行榜页 live 复抓：公开静态页为 **「即将发布 Coming Soon」** 占位，无任何数据行——比 B9「动态加载需会话」更明确：官方口径为尚未发布；「榜首 <30%」维持用户侧情报/继承状态 | unibot.unitree.com/leaderboard.html（live，诚实登记） | 新增 |
| F-B1004 | WLA 项目页 + ER-1 模型卡 live 复抓：ER-1 基准数值**列对位修正**——EmbSpatial 88.9、RoboSpatial 73.1（B9 轮 F-B901 误记 EmbSpatial 73.1，本轮修正；RefSpatial 61.7/Where2Place 82.0/Pixmo-Point 73.8/RoboVQA 62.4/CV-Bench 88.6 复确认，另 SAT 76.0/VSR 88.1/ERQA 50.0）；ER-Flow RVQ 三组件官方明示为 **EEF 位姿 / EE 关节（夹爪+灵巧手）/ 下身关节**（<LOWER_START> 离散通道）——下身动作有官方训练通道；Qwen3-VL-4B、5M+ 样本、Apache-2.0、模型树已现 1 个第三方量化 | unigen-x.github.io/unifolm-wla.github.io + HF UnifoLM-ER-1 卡（live） | 新增（含诚实修正） |
| F-B1005 | 官方公告 live 复抓（凤凰网 2026-07-10）：DAPTO 2、32 任务、32k/169h、五泛化场景（位置变化/干扰物存在/桌面背景差异/未见物品/人为干扰）、评分=平均成功率+平均步骤分——F-B906 全部复确认 | news.qq.com/rain/a/20260710A09S2Q00（live） | 新增 |
| 继承 | F-B901..F-B907（其中 EmbSpatial 数值由 F-B1004 修正）、F-B801..F-B806 全量；红线条文维持继承状态 | — | 继承 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B1001 | pivot[7] = 下身/枢转目标 + lower_body[15] 可感知（F-B1001） | 「双足」可转译为全身机制：BSC 主动 pivot 先验（软）+ BSP 硬投影（被动）；下身本体感受改善 CoM 估计；Q-B1001 澄清语义构成 |
| D-B1002 | 任务集一级类别 = 抓取/放置/双手协调（F-B1002） | GCF 覆盖任务集主干而非边缘；e-B100 的 grasp-critical 子集有官方依据；双手协调 → 双臂候选并行生成（各自独立 ROI） |
| D-B1003 | 排行榜「即将发布」（F-B1003） | 竞争情报缺失期延长：维持「官方口径 + 首轮真机成绩自建基线」策略，不赌竞品方案 |
| D-B1004 | joint/ee 互斥、T_a 自定、四相机 480×640（F-B1001） | 维持 joint 模式 23 维五组（F-B803 继承决策）；SGBM 立体（左右高位相机构成）输入零新增传感器 |
| D-B1005 | N 端口 = N 台真机、端口数恰等于 N（F-B1001） | 部署拓扑是硬约束：默认 N=3 独立实例；显存不足才共享后端（并发+状态隔离为 e-B102 压测项） |
| D-B1006 | §6 延迟/动作统计可随成绩公开展示（F-B1001） | 交互信用=排名资产：BSP ~0.2ms、GCF 仅切换点、FiLM ~0.2ms 全部有界，维持 P99 ≤40ms 与无异常动作统计 |
| D-B1007 | ER-Flow 下身 RVQ 官方通道（F-B1004） | 技能库下身模式有官方监督信号；BSC 的 pivot 回归与技能 token 的 pivot 组互证 |

## 3. 形式化定义

### 3.1 符号（在 UB-B9 §3.1 基础上新增）

- **动作接口（F-B1001 确认）**：joint 模式输出 a_t = (a_armL∈ℝ⁷, a_armR∈ℝ⁷, a_pivot∈ℝ⁷, g_L, g_R) ∈ ℝ²³；a_pivot 为下身/枢转目标；观测含下身本体感受 o_lb∈ℝ¹⁵。五组拓扑与 B9 一致，pivot 组语义本轮确认为下身。
- **抓取候选**：g = (T_g, w, d̂_g, q_fc, q_reach, q_attr, Q_g)；T_g∈SE(3) 为抓取位姿（腕系），T_pre = T_g·Trans(0,0,−d_off)（d_off=8cm），w 夹爪开口，d̂_g 接近方向。
- **ROI 点云**：P_ROI = Voxel(Cloud(D_t) ∩ box(B_er), N=512)，D_t=SGBM 立体（B801 继承），B_er=ER-1 检测框（B902 缓存/异步）；depth_ok(P_ROI) ⟺ 深度有效点占比 ≥50%（T-B1001 门控）。
- **候选生成（解析反抓取）**：方向集 𝔻=fibonacci(64)；对每 n̂∈𝔻：p⁺=argmax_{p∈P}⟨p,n̂⟩、p⁻=argmin，宽度 w=‖p⁺−p⁻‖∈[w_min,w_max]（双指行程窗，接口夹爪量程）；反抓判据：(p⁻−p⁺)∈Cone(n⁺,α)∩(−Cone(n⁻,α))，n± 为接触点邻域 PCA 法线，α=arctan(μ)，μ=0.4 保守常数；d̂_g 取 {±n̂} 中与可抓轴先验 n*_cone（B902）夹角最小者。
- **质量评分**：Q_fc = Ferrari–Canny ε（2 接触软指模型含绕接近轴扭摩擦，6D wrench 锥每接触 16 边界射线，内切球半径归一化）；q_reach = exp(−‖p_g−p_shoulder‖/σ_r)·1{ℓ_req ≤ ℓ_max}，ℓ_req 为所需下身前倾量（FK+CoM 模型估计），ℓ_max 为 pivot 行程对应上限；q_attr = 1{w∈宽度窗(class)}·max(0, cos∠(d̂_g, n*_cone))；pen_col = 干扰物膨胀体素与接近直线相交指示；Q_g = 0.5·Q_fc + 0.3·q_reach + 0.2·q_attr − 0.3·pen_col；𝒢=top-3 by Q_g；g* = ValuePick(𝒢)（B804 潜在价值头对候选 goal embedding 打分，~0.3–0.5ms，不重复生成 chunk）+ Q_θ 一致性重排。
- **打分器**：Q_θ(g | P_ROI)，PointNet-lite ~0.5M 参数；L_rank = Σ_{(i,j): y_i>y_j} max(0, m − (Q_θ(g_i)−Q_θ(g_j)))，y_i = 演示抓取接近度 ∧ episode 成败（离线，0.5 GPU·天）。
- **BSP 硬投影**：执行配置 q_{t+k} = q_t ⊕ Σ_{j≤k} a_{t+j}（23 维关节积分）；CoM 线性映射 c(q)=Σ_i m_i·p_i(q)/M（连杆质量表预计算，FK O(23)）；支撑多边形 𝒫（双足底，基座系常量，内缩 δ_f=2cm）；裕度 m_stab(q)=min_{e∈edges(𝒫)} sdist_xz(proj c(q), e)；投影：C[0:h] ← q_t + s*·(q_{t+k}−q_t)，s* = max{s∈[0,1] : min_{k∈{4,8,T_guard}} m_stab(q_t+s(q_{t+k}−q_t)) ≥ m_min}（二分 6 次，~0.2ms）；抓后负载复核：Δc_worst = (m_max/(M+m_max))·(p_grip−c) 计入 m_stab 检查；s*<0.8 → 下一调用 h←min(h,4)。
- **BSC 主动稳定**：π_pivot^demo: (臂轨迹特征, T_g) → ä_pivot（离线回归 32k episodes 远端工况子集，MLP ~0.2M，L_pivot 见 ㉚）；在线融合 C.pivot ← (1−λ_b)·C.pivot + λ_b·ä_pivot，λ_b = σ(Q_θ)·1{ℓ_req(g*) > ℓ_arm}（置信门 + 30% dropout）；o_lb∈ℝ¹⁵ 经 EKF 反馈校正 CoM 估计。层级：BSC（软）→ BSP（硬）。
- **抓取条件化**：t_g = MLP_g([p_g; R6(T_g); w; d̂_g; Q_g])，(γ_g,β_g)=MLP_f(t_g)；总条件 (γ,β)_total = (γ_0,β_0) + λ_g(φ)·(γ_g−1,β_g−1) + λ_s(φ)·(γ_s−1,β_s−1)（残差式组合），λ_g=1{φ∈{approach, align, grasp}}，λ_s=1{φ∈{transport, place, manip}}，重叠相位权重和归一；门控：Q_g(g*) ≥ τ_g ∧ depth_ok。
- **post_check_g**：块首步执行后 ‖T_ee−T_pre‖≤2cm ∧ ∠(d̂_ee,d̂_g)≤15° ∧ |w_open−w|≤8mm；失败 → 整块降权，沿回退链降级（抓取条件→技能条件→纯 VLA）。
- **Q_score v4**：0.30·success + 0.23·smoothness + 0.13·coverage + 0.14·(1−anomaly) + 0.10·pose_tracking + 0.05·generalization + 0.05·grasp；分档/阶段加权继承 B703/B905。
- 继承：动作块/守卫后缀/相对位姿 EKF/κ 八信号/双门禁 v2/块时间集成/UniBot-Native 五组/TIES 合并/TaskSpec/技能库五组件 RVQ/ER-1 缓存与异步/背景自增强/人手预判全量（UB-B8 §3.1、UB-B9 §3.1）。

### 3.2 优化问题（更新）

max_{θ,φ,ψ,λ,Ω} E_{D_quality}[1{success} + λ·Σ_k w_k·1{得分点 k 达成}] + β·E_{D_var}[1{success}] + γ·Σ_{g∈五场景} ρ_g·1{succ_g} + η·1{succ_grasp}
s.t. 单权重单策略（抓取候选/技能 token=输入特征；ER-1/ER-Flow=辅助模块，Apache-2.0）；T_a=8 固定、每次调用延迟 P99 ≤40ms；对齐/插入相位 h≤3；**m_stab(q) ≥ m_min ∀ 执行配置（硬，含抓后 Δc_worst 复核）**；BSC 仅 pivot 组软先验、置信门+30% dropout、仅 ℓ_req>ℓ_arm 激活；抓取候选仅相位切换点/扰动后生成、top-K=3、Q_g≥τ_g 门 + post_check_g；三级回退链优先级固定；ER-1 不进主路径（仅离线/异步预取）；μ=0.4 保守常数；IQL 离线；背景自增强仅用官方帧；人手预判双帧确认；多端口 N 实例/状态隔离（F-B1001）；WMA 图像生成期权关闭；人手安全硬约束最高优先级。

训练分解（新增㉘㉙㉚；①..㉗继承 UB-B9）：
㉘ 打分器：L_rank = Σ_{(i,j):y_i>y_j} max(0, m − (Q_θ(g_i)−Q_θ(g_j)))，y=演示一致性∧成败（离线 0.5 GPU·天）；
㉙ 抓取条件化：L_grasp = ‖π(z, g*) − a‖²（approach/grasp 相位窗口加权）+ 30% dropout；
㉚ BSC pivot 回归：L_pivot = ‖π_pivot^demo(f_arm, T_g) − a_pivot^demo‖²（远端工况 ℓ_req>ℓ_arm 样本加权，0.5 GPU·天）。
（BSP 无训练，解析投影。）

### 3.3 算法伪代码

**Algorithm 22: StableGrasp-VLA 在线推理核心（在 UB-B9 Algorithm 19 基础上扩展，新增部分以 ★ 标注）**

```
reset():
    ...（继承 B9：R_τ^v2, G_task, Q_phase, feat_cache, pose_ekf, hist_proprio,
        skill_index, er_cache, ret_state）
    grasp_state ← {g*: None, stale: False}         # ★ 抓取候选状态
    bsp_cache ← (质量表 m_i, 支撑多边形 𝒫, m_min)   # ★ 常量加载（<1MB）
    bsc ← load(π_pivot^demo); h_flag ← ∞           # ★ BSC 先验 + 盲窗收缩标志

each get_action(obs):
    t0 ← tick()
    # --- 感知（继承 B9 固定形状）---
    D_t ← SGBM(stereoL, stereoR); feat_t ← FeatureExt([headL, headR]); tokens ← TopK(feat_t, k=256)
    ...（OV-Obj 轻量匹配、Context-Memory、Contact-Token 全继承 B9）
    # --- 相对位姿接地（继承 B9）---
    for τ in G_task.needs(phase_idx):
        d̂,n̂,Σ ← PoseHead(tokens, wrist_ROI(τ), proprio, lang)
        if unseen(τ): g0,n̂ ← attr_prior(er_cache, τ)
        pose_ekf.update(d̂, Σ, o_lb); if gate_fail(): h ← min(h, 2)   # ★ o_lb 反馈进 EKF
    u_pose ← ‖σ̂‖/σ̄; κ_t ← σ(−w^T[...8 信号...])       # κ=8 不变（BSP/BSC 均不进 κ）
    # --- 抓取候选场（★ 仅 approach 进入点/扰动后重生成，~1–2ms）---
    if phase_transition(π_phase→approach) or grasp_state.stale:
        P_ROI ← Voxel(SGBM_cloud(D_t) ∩ box(er_async/er_cache), N=512)
        if depth_ok(P_ROI):                        # T-B1001 门控
            𝒢 ← AntiPodal(P_ROI, 𝔻=64, μ=0.4, 窗宽过滤)
            𝒢 ← {g∈𝒢 : ℓ_req(g)≤ℓ_max ∧ m_stab(T_g) ≥ m_min+δ}    # ★ BSP 预过滤
            𝒢 ← top-3 by Q_g; g* ← ValuePick(𝒢, B804 潜在价值头, Q_θ)
            grasp_state ← {g*: g* if Q_g(g*) ≥ τ_g else None, stale: False}
        else: grasp_state ← {g*: None}             # 回退 B9 属性先验链
    # --- 技能检索（继承 B9；pivot 组=下身语义 F-B1001）---
    if phase_transition or first_call:
        ...（B9 原样：q → NN(skill_index) → 迟滞 → 软条件化或回退）
    # --- ER-1 异步预取（继承 B9）---
    if phase_transition and er_worker.idle: er_worker.submit_async(obs.head, τ)
    # --- 人手预判（继承 B9）---
    s_col' ← max(s_col, s_human_pre×0.8)
    # --- VLA 块生成（继承 B9 五组 × T_a=8）---
    z_vla ← Concat([tokens.CLS, z_ctx[φ], z_c, z_p, lang_emb, proprio])
    C ← VLA_chunk_head(z_vla, T_a=8, FiLM(π_phase), FiLM_skill(s*), ★FiLM_grasp(g*))
    if transition_detected ∧ option_on(IP-B804):
        C ← rerank(C, K=3, depth=4, p*, +mask_cover)
    # --- BSC 主动稳定（★ 仅远端工况、软先验）---
    if grasp_state.g* ∧ ℓ_req(g*) > ℓ_arm:
        ä_pivot ← π_pivot^demo(arm_feat, g*)
        C.pivot ← (1−λ_b)·C.pivot + λ_b·ä_pivot    # λ_b=σ(Q_θ)·gate，30% dropout
    # --- 守卫后缀与安全投影（继承 B801；★BSP 硬投影新增一环）---
    h ← min(h_sched(φ), h_cap(κ_t, u_pose), h_flag)
    if s_human_pre: h ← min(h, 2)
    C[0:h] ← BSP_project(C[0:h], q_t, 𝒫, m_min)    # ★ 朝 q_t 缩放，s* 二分；抓后 Δc_worst 复核
    C[h:] ← OTG_brake(EKF.forward(C[0:h] 端点), κ_t, barrier)   # 守卫后缀从投影后端点重生成
    if s* < 0.8: h_flag ← 4 else h_flag ← ∞        # ★ 大幅投影联动收缩下轮盲窗
    C ← clip_safety(C, obs)
    # --- post_check 与延迟门禁 ---
    if grasp_state.g* ∧ ¬post_check_g(g*, obs): C ← 降权回退（★ 抓取条件→技能条件→纯 VLA）
    elif skill 条件 ∧ ¬post_check(s*, obs): C ← 回退纯 VLA          # 继承 B9
    if tick()−t0 > 40ms: log_degrade()             # 下一调用收紧 k=192 / fp8
    return {left_arm: C[:,0:7], right_arm: C[:,7:14], pivot: C[:,14:21],
            left_gripper: C[:,21], right_gripper: C[:,22]}   # joint 模式 23 维（F-B1001）
```

**Algorithm 23: GCF 构建与 BSC 训练管线（一次性离线，新增）**

```
# 1. 演示抓取提取（官方 32k episodes）
for ep in D_official:
    for t in 夹爪闭合事件(handL/R 宽度率 < 0):
        T_demo ← wrist pose @t; d̂_demo ← 80ms 前接近方向; w_demo ← 开度@t−Δ
        P_ROI ← 同帧 SGBM 云 × ER-1 框; 正样本对 (P_ROI, T_demo, episode 成败标签)
# 2. 打分器训练（~0.5 GPU·天）
for 帧样本: 𝒢 ← AntiPodal(P_ROI, 64 方向); Train Q_θ with L_rank(vs 演示距离 ∧ 成败)
# 3. τ_g 校准
τ_g ← 最大阈值 s.t. recall@3(刚体不透明) ≥ 90%; 按物体类失败统计回写（飞轮 v4 维持）
# 4. BSC pivot 回归（~0.5 GPU·天）
D_far ← {ep 段 : ℓ_req > ℓ_arm}; Train π_pivot^demo with L_pivot（T-B1002 语义探针先行验证）
# 5. BSP 常量
缓存连杆质量表 + 支撑多边形（基座系）; m_min 扫描 {2,4,6cm} 预设（e-B102 定档）
```

**Algorithm 24: 飞轮 v4（升级 UB-B9 Algorithm 21，新增步骤以 ★ 标注）**

```
每轮官方测试后:
    D_new ← rollout_回收 + B307_归因（★+候选命中率/误选率、BSP 激活率/投影幅度、
            BSC 激活率、条件冲突率、分物体类抓取成功率）
    D_quality ← Q_score_v4 加权分档（★+0.05·grasp）
    D_chunk ← Chunkify(...); D_pose ← ContactAnchoredLabels(... 四重门控继承)
    φ,ψ ← Train(L_IQL_chunked + α·L_CQL + λ_dyn·L_mask(sg) + λ_tc·L_chunk_consist
              + L_pose + λ_ret·L_ret + λ_cond·L_cond + ★λ_grasp·L_grasp + ★λ_pivot·L_pivot)
    W* ← TIES_merge(...); int4(...)
    ★ SkillFlywheel v4: 条目 schema v2（+g_ref）; τ_g/τ_ret 按物体类失败统计再校准
      （KS 检验 p<0.05 单调入库维持，P-B904）
    sim_succ ← Evaluate_Sim(int4(W*), 32×5×3); wm_succ ← Evaluate_WMA(...)
    gen_succ ← Evaluate_Gen(..., e-B90 五场景扰动协议)
    ★ grasp_succ ← Evaluate_Grasp(..., e-B100 分物体类)
    td_p95 ← ...; ρ ← Corr(sim, wm)   # 10 历史版本滚动校准
    if sim_succ ≥ base−0.5pt ∧ td_p95 ≤ τ_td ∧ gen_succ ≥ base_gen−1pt
       ∧ ★grasp_succ ≥ base_grasp−0.5pt ∧ (ρ ≥ 0.8 → wm_succ ≥ wm_base−0.5pt):
        部署（★N=3 独立实例 8765–8767，F-B1001）; B303 登记（★新增指标见 IP-B1004）
    else: 回滚; B303 登记原因
```

### 3.4 复杂度

| 项目 | UB-B9 | UB-B10 (StableGrasp-VLA) | 说明 |
|---|---|---|---|
| 每次调用延迟 | ≤40ms（感知8+位姿5+VLA25+解码2） | **≤40ms 维持（+BSP 投影 ~0.2ms，计入预算）** | D-B1006；GCF/Q_θ 仅切换点 |
| 相位切换点 | 检索1ms+FiLM0.2ms+重排3–5ms <10ms | **+GCF 生成/评分 1–2ms + Q_θ/ValuePick ~0.5ms** | 合计 <12ms 仍宽裕 |
| 显存 | 主模型 int4 + ER-1 int4 ~2.5GB | **+打分器 <2MB + BSP 常量 <1MB** | 可忽略；N=3 独立实例 ×3 |
| 训练新增 | +L_ret/L_cond/L_mask ~+0.5h/轮 | **+L_grasp/L_pivot ~+0.5h/轮** | 打分器/BSC 各 0.5 GPU·天一次性 |
| κ 信号 | 8（人手并入 s_collision） | **8（BSP 为投影层非信号；BSC 不进 κ）** | 避免校准爆炸维持 |
| 评估 | sim+WMA+五场景 ~3.5h/轮 | **~4.5h/轮（+e-B100 分层回归 ~1h）** | GPU 集群 |
| 工程新增 | +5–6 天 | **+4–5 天（并行 4 天）** | 复用 B9 全部 |
| 部署 | 单策略多端口（B303 继承） | **N 端口=N 台真机硬约束；默认独立实例** | F-B1001；共享后端 e-B102 压测 |
| 合规 | 单权重；技能=输入特征 | **单权重；+抓取候选=输入特征；GCF/BSP 纯解析** | 红线零接触 |

### 3.5 正确性论证（简版命题）

- **P-B1001（BSP 安全归纳）**：若初始 q_0 满足 m_stab ≥ m_min+δ0 且每块自由段经 BSP 投影、守卫后缀从投影后端点重生成，则所有执行配置满足 m_stab ≥ m_min（归纳：下一块起点=上一块投影后端点；检查点间裕度变化由 OTG 速度/jerk 界给出 Δm ≤ ‖ḋ‖·Δt，m_min 取值扣除该界）。∎（e-B102 模拟器倾覆工况=0）
- **P-B1002（BSP/BSC 有界扰动）**：s*=1（未激活）时零扰动；激活时 ‖ΔC‖ ≤ (1−s*)·‖C[0:h]‖；BSC 仅 pivot 组、增益 λ_b∈[0,1]、30% dropout ⇒ 正常工况成功率回归 ≤0.5pt、时长增幅 ≤3%、激活率 <15% 调用。∎（e-B102）
- **P-B1003（抓取条件化不劣化）**：τ_g 门 + post_check_g + 三级回退链 + 30% dropout ⇒ grasp-critical 子集 ≥ +3pt、全任务 ≥ 基线−0.5pt。∎（e-B101）
- **P-B1004（候选召回，经验门禁）**：刚体不透明 ∧ depth_ok 时，示范抓取位姿落入 top-3 候选 ≥90%（recall@3）；透明/反光/细长/柔软类别不设门禁只登记（诚实优先）。验证于 e-B100 分层。
- **P-B1005（延迟不变）**：GCF/Q_θ 仅相位切换点（合计 <12ms）；BSP 每调用 ~0.2ms；P99 ≤40ms 维持；N=3 独立实例无共享排队。∎（e-B102 计时 + 本地 run_server/run_client 全流程验证，F-B1001 §5）
- **P-B1006（回退链单调）**：三级回退链优先级固定、post_check 逐级校验 ⇒ 任何条件化失效模式最终落到纯 VLA（B8 已验证基线），不存在未定义路径。∎（e-B101 冲突率扫描）
- 继承 P-B901..P-B906、P-B801..P-B807 全量（R-B801 盲窗-精度工作点、R-B901 ER-1 域差×检索误判维持最高优先级）。

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B1001（本轮最大）** | **SGBM 深度质量 × 解析反抓取假设（刚体/固定摩擦 μ/双指对抓）在透明、反光、细长、柔软物体上系统性失效；错误候选经条件化与 R-MPC 伺服双出口放大，被 T_a=8 开环块执行，而 BSP 又会把错误抓取「稳定地」执行到底** | ①T-B1001 深度质量探针先行（有效占比 <50% 类别 → GCF 在线关闭，回退 B9 属性先验链）；②候选-演示一致性 Q_θ 重排 + recall@3 分层门禁（e-B100）；③τ_g 置信门 + post_check_g + 三级回退链；④按物体类失败统计回写（飞轮 v4） |
| R-B1002 | pivot 下身语义不明（F-B1001 仅确认标签，自由度构成未知）→ BSC 误用 | T-B1002 语义探针先行（演示数据回归验证）；BSP 被动投影在任何语义下成立（安全底座）；BSC 增益门控+30% dropout；Q-B1001 澄清 |
| R-B1003 | CoM 模型误差（连杆质量表近似/抓后负载未知） | 保守 m_min=4cm 起步 + 抓后 Δc_worst 最坏负载复核 + BSP 激活率监控（>15% 调用 → 几何工作点过远告警，e-B102） |
| R-B1004 | 条件冲突（抓取×技能×相位门仲裁错误） | 残差式 FiLM 组合 + 相位门划分 + 冲突率登记 <5% 门禁（e-B103） |
| R-B1005 | 多端口并发共享后端的排队延迟/状态串扰（F-B1001 §5） | 默认 N=3 独立实例（Approach 1，最稳）；共享后端仅显存不足时启用并 e-B102 压测（并发隔离+reset 状态互斥） |
| R-B1006 | 继承风险维持 | R-B901..R-B907、R-B801..R-B807 全量维持（其中 R-B905 gated 数据访问、R-B901 ER-1 域差为本轮探针联动项） |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| **e-B100** | **GCF 候选基准**：32 任务 grasp-critical 子集（按 F-B1002 抓取/放置/双手协调分层，预计 ~14–18 任务）；episode 帧构造 ROI 云→候选生成→与演示抓取比对 recall@3/接近角误差/宽度误差；按物体类分层（刚体不透明/反光/透明/细长/柔软）；深度有效占比统计 = T-B1001 探针 | 刚体不透明 recall@3 ≥90%；深度有效占比 <50% 的类别 → GCF 在线关闭；透明/柔软只登记不设门禁 |
| e-B101 | 抓取条件化消融：on/off × K∈{1,3} × 出口（FiLM/伺服/双出口）× τ_g 扫描 × dropout{0,30%} | grasp-critical 子集 ≥+3pt；全任务 ≥ 基线−0.5pt；条件化占比 <30% 调用；回退链触发率登记 |
| e-B102 | BSP/BSC 消融：m_min∈{0,2,4,6cm} × BSC on/off × 远端工况臂（目标外移 ±10/±15cm 构造）× 模拟器倾覆工况计数 × 计时（单调用 P99、切换点合计、N=3 并发压测） | 倾覆工况=0；正常任务成功率回归 ≤0.5pt、时长增幅 ≤3%；P99 ≤40ms 维持；BSP 激活率 <15% 调用 |
| e-B103 | 联合泛化：抓取条件 × 技能条件 × e-B90 五场景协议 | 未见物品臂较 B9 再 +2pt；位置变化臂 +2pt；条件冲突率 <5% |
| e-B74⁗ | Q_score v4 复验（+grasp 维度） | 高分组 TD ≤ 低分组 ×0.5 维持 |
| 继承 | e-B90..e-B92、e-B82'、e-B70/B60/B50 系 | 判定沿用 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 新增工程（B1001–B1005） | 4–5 天（并行 4 天） |
| GCF 管线+打分器+条件化（IP-B1001/1003） | 3 天（含 e-B100/101；打分器 0.5 GPU·天一次性） |
| BSP/BSC+e-B102（IP-B1002） | 1.5 天（BSC 回归 0.5 GPU·天一次性） |
| 飞轮 v4+多端口/合规（IP-B1004/1005） | 0.5 天 |
| 飞轮每轮 | 单卡 3–4h（+L_grasp/L_pivot ~0.5h） |
| 评估每轮 | GPU 集群 ~4.5h（sim 2h + WMA 1h + 五场景 0.5h + e-B100 分层 1h） |
| 继承 | 沿用 UB-B9 预算 |
| 总周期 | 离线 6–8 周（+0.5 周；T-B1001/T-B1002 探针不达标 → GCF/BSC 降级为仅离线或关闭，顺延 0.25 周） |

## 6. 官方测试节奏（更新）

①–⑤沿 B9（安全保底→三大头→感知栈→GeoChunk 完整栈→OpenSkill 栈）；⑥起部署 **StableGrasp-VLA 完整栈**：GeoChunk 守卫分块 + 技能检索条件化 + 抓取候选条件化（GCF + 三级回退链）+ BSC/BSP 双层稳定 + ER-1 异步预取 + 五场景对策 + 飞轮 v4；部署拓扑 N=3 独立实例（8765–8767，F-B1001）；每次测试间隙执行 Algorithm 24；B303 登记新增见 IP-B1004（候选命中率/回退链占比/BSP 激活率/BSC 激活率/冲突率/分物体类抓取成功率）。

## 7. 待官方澄清（继承 + 新增）

- **Q-B1001（新增）**：pivot[7]「Lower-body / pivot target」的自由度构成（髋/腰/组合映射？）与下身主动用于重心调整（BSC）是否被规则允许；官方演示数据中下身使用模式可否作为监督信号。
- **Q-B1002（新增）**：抓取候选显式条件化（输入特征，与技能 token 同口径）与 R-MPC 显式位姿伺服是否需申报。
- **Q-B1003（继承更新）**：Q-B901/Q-B902（ER-1/ER-Flow 辅助模块与公开同族数据使用）维持；Q-B801（动态 T_a）/Q-B802 维持。
- 继承：Q-B901/Q-B902/Q-B801/Q-B802/Q-B701 及 Q-B601/Q-B602/Q-B603/Q-B611/Q-B702/Q-B401..Q-B405 全量。

## 8. 来源清单（本轮全部 live，检索日期 2026-12-03）

1. github.com/unitreerobotics/unibot_submission README §1–§6 全文（live）→ F-B1001（pivot=下身、lower_body[15]、N 端口、§6 交互信用）
2. unibot.unitree.com/challenges.html（live）→ F-B1002（32 任务/32k/169h；抓取、放置与双手协调）
3. unibot.unitree.com/leaderboard.html（live，「即将发布 Coming Soon」占位）→ F-B1003
4. unigen-x.github.io/unifolm-wla.github.io + huggingface.co/unitreerobotics/UnifoLM-ER-1 模型卡（live）→ F-B1004（数值列对位修正；ER-Flow 下身 RVQ 通道）
5. news.qq.com/rain/a/20260710A09S2Q00（凤凰网官方公告 2026-07-10，live）→ F-B1005（DAPTO 2、五泛化场景复确认）
6. 继承：UB-B6/B7/B8/B9 来源 1–9 全量（HF 数据集族/模型卡/info.json、GGUF/微调清单等）

## 9. 下轮预告与押注

- 优先深化：T-B1001 深度质量探针（决定 GCF 在线范围）、e-B100 recall 门禁（决定 IP-B1001 转正）、e-B102 BSP/BSC（决定 IP-B1002 转正）、T-B1002 pivot 语义探针（决定 BSC 范围）。
- 修剪维持：上轮全部 + 腿部步态/动态平衡、力觉触觉、接触-rich 仿真、每步候选重生成、外部抓取数据集、透明/柔软收益承诺。
- 子轮预案（不硬猜词）：触觉/力觉/灵巧手（若出现——需先论证解除 B8 修剪的条件）；导航/移动/底盘（若出现——BSP 升级为移动支撑约束）；仿真合成/域随机化（若出现——抓取合成数据，需过 Q-B902）；模型合并/模块化 LoRA（B9 预案维持，与技能库衔接）。

**本轮最值得押注（一句话）**：抓取候选场（IP-B1001）× 双足稳定双层（IP-B1002）——前者把官方任务集的一级类别「抓取」（F-B1002）从 VLA 隐式先验变成零外部数据、零主路径成本的显式可打分候选，并与 B9 技能库形成「运动模式 × 空间目标」正交分解；后者用本轮新确认的 pivot=下身接口事实（F-B1001）把「双足机器人」转译为 BSC 主动稳定（软）+ BSP 硬投影（被动）的双层全身机制；全部复用 B9 基础设施，单权重合规，直击抓取成败这一任务充分算子与「榜首 <30%」背后的执行瓶颈。

**本轮最大风险（一句话）**：SGBM 深度质量 × 解析反抓取假设（刚体/固定摩擦/双指对抓）在透明、反光、细长、柔软物体上的系统性失效——错误候选会同时误导条件化与 R-MPC 伺服并被 T_a=8 开环块放大，而 BSP 又会把错误抓取「稳定地」执行到底；缓解靠 T-B1001 深度探针先行 + 按物体类别分层门禁 + 三级回退链。
<!-- ARTIFACT:END -->
