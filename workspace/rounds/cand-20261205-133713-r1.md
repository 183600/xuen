<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感循环 · 社会规范理解 / 成功率 / 实例分割）· session r1 · 第 4 轮

**本轮随机灵感词**：社会规范理解、成功率、实例分割
**上一轮基础**：第 3 轮（6D位姿估计 / 续航能力 / 任务分解）确立的 SC2M-3 主线（P-01 SE(3) 自标定与跨机器适应缓存、P-02 SE(3) 混合语义地图、P-03 技能原语 VLA、P-04 增广含 A_6D/A_dyn、P-05 条件启用飞轮、P-07 三重预算服务、P-08→P-13 时能算 Pareto VCR、P-09 封存为 SE(2) 兼容层、P-10 技能级合并搜索、P-11 技能锦标赛、P-12 SE(3) 6D 感知、P-13 三重预算、P-14 层级分解与合规合并）全部保留为地基；本轮在其上新增 **P-15 自监督实例分割与关键几何增强（实例分割）**、**P-16 惯例库与关系终态引导（社会规范理解）**、**P-17 得分点结构感知边际优化（成功率）**，并对 P-02/P-11/P-12/P-13/P-14 做深化演进。UB-G2 维持封存。

## 0. 赛事核实 v4（检索日期：2026-12-05；★ = 本轮新增或更新）

> **本轮诚实性声明**：无新增外部检索（官网/手册/数据卡与第 3 轮同一快照，leaderboard/runs 仍 Coming Soon）。F10–F12 为对第 3 轮已核实来源的**交叉再分析**，标注「推导事实」——可信度高于用户情报、低于一手核实，待官方渠道（任务页逐项得分点文本、手册 §4.2 得分公式）二次确认，P-17 依赖 F11 的部分带决策门（E13）。

| # | 已核实/推导事实 | 来源 |
|---|---|---|
| F1–F9 | 第 3 轮全部事实维持不变：32 任务清单 / 32k episodes·169h / 每任务得分点满分 100 分步计分（F1）；榜单与 Runs 仍 Coming Soon、榜首 <30% 为用户情报（F2）；32 任务精确清单（F3）；数据字段含校正立体对、action_d435、pivot[7]（F4）；提交接口 v2 + N 台机器 8765 起 N 端口 + §6 延迟可信度（F5）；单模型 F6a / 5 泛化轴×2 F6b / 180s F6c / 排序 F6d / 单任务不计分通道 F6e / 真机数据 F6f / 手册 §2.3–§6 未抓取 F6g；精密插入 5 任务 15.6%（F7）；双手协作 ≥6 任务 + lower_body[15]（F8）；N 台 G1 随机分配 = 跨机器分布偏移（F9）——全文见第 3 轮 §0（GitHub 历史可回溯） | 同第 3 轮 §0 |
| F10 | ★（推导）**关系性终态任务占绝对多数**：按终态结构对 32 任务分类，「多物体需满足关系惯例」类 **≥23/32（71.9%）**：ArrangePlates、ArrangeTestTubes、ColorArrangement、ConveyorSorting、FruitCollection、FruitSorting、HangCup、OrganizeBookshelf、OrganizePencilCase、OrganizeStationery、OrganizeTools、PackBag、PackDoll、PackPhone、PaperCupStacking、PickOutBatteries、PlacePhotoFrame、SpellRobot、StackBowls、StoreCups、StoreEarphones、StorePaddle、ToolboxStorage；单物体操作类仅 9/32（FoldTowel、DisconnectEthernet、PlugCharger、PlugInEthernet、PourOutMedicine、RemovePinnedNote、SyringeWaterTransfer、Unlock、ZipUp）。其中 SpellRobot/ColorArrangement 类含**手性/方向性惯例**（非 SE(2) 等变，见 R-V124） | F3 任务清单 + 官网任务页挑战描述逐条审读 |
| F11 | ★（推导）**得分点可结构化为 DAG**：任务页「得分点（满分 100）」分项文本的排列顺序给出候选依赖链；32k episodes 的步骤分获得时序可交叉验证（若得分点 p 的分总在 q 之后获得 → p ≺ q）并校准分值 v_p；个别任务存在并列/可选得分点，结构需逐任务校验（E13 决策门） | F1 + 32k episodes 步骤分时序 |
| F12 | ★（推导）**成功终态即惯例监督源；惯例关系级且外观无关**：32k episodes 中成功 episode 的终态帧 = 人类演示「整理规范」的样本；F6b 轴 1（位置扰动）与轴 4（未见物品 = 同类不同外观）均**不改变惯例的关系结构**（盘子挪到哪都要同向排列、新盘子也要同向排列）→ 惯例是 SE(2) 等变、外观无关的关系模板（手性例外见 F10/R-V124） | F4 数据 + F6b 泛化定义 |

## 1. 赛制洞察（承接第 3 轮洞察 1–4，新增 5–7）

1–4（维持）：精密插入族成败系于 6D 位姿（F7）；「续航」三重含义——时间/能量/算力（F9+F6c）；32 任务天然分解 7 技能族、LoRA 合并合规（F6a）；单任务通道 + 技能锦标赛 = 离线飞轮（F6e）。全文见第 3 轮 §1。

5. **71.9% 任务的「正确终态」是关系惯例而非坐标点**（F10+F12）：第 3 轮 P-02 地图有「目标槽 slot」字段，但 **slot 在位置泛化/未见物品扰动下从何而来并未闭环**——这是 SC2M-3 的隐含缺口。惯例模板（关系级、等变、外观无关）正是缺的拼图：位置扰动下放置目标自动等变（**位置泛化免费**）、未见物品按类套用惯例（**未见物品泛化免费**）、人为干扰后等变重定位 O(ms)（**人为干扰恢复提速一个量级**）。三个泛化轴从「误差有界」（命题 4/5）进一步降为「关系敏感度归零」（命题 8）。
6. **步骤分有结构，成功率优化就该用这个结构**（F11+F6d）：F6d 排序「成功率 → 步骤分 → 日期」意味着成功率是硬门槛；但每任务 100 分得分点 DAG 允许把 P-13 的止损/重试从「可恢复性启发」细化为「边际分值最优」——已拿 60 分的插入任务值得为最后 40 分激进，只剩 10 分收尾不值得耗尽三重预算。同时验证器 conf 未校准（分类 logit ≠ 成功率）、跨机器方差（F9）未被任何目标惩罚——**均值最优 ≠ 榜单最优**。
7. **实例分割召回是 6D 位姿召回的上界**（承接并根因化 R-V114）：开放词汇 6D 估计 = 分割/检测 → 位姿回归两级流水，锁孔/拉链齿在通用 SAM2 上召回低 → 上游才是 P-12 的真实瓶颈（命题 10 传导）。32k episodes 的物理一致性（接触锚定 / 双视角 / EE-物体运动耦合）提供**零标注分割监督**——把上轮最大风险从「待验证的担忧」转化为「可训练的抓手」。

## 2. 头部方案画像与瓶颈假设（B1–B7 承前，新增 B8/B9）

画像维持：π0 / OpenVLA-OFT / GR00T 级 VLA，32k episodes 微调，joint + 动作块，4 路相机原始帧（B1–B7 见第 3 轮 §2）。

- **B8（新，惯例盲区）**：头部 VLA（含 SC2M-3 第 3 轮）动作头对单物体条件化（对象系偏移），多物体关系终态靠「看出来的」隐式学习；32k 数据每任务仅 ~1000 episodes，位置/干扰物变体稀释后不足以隐式学到**等变关系结构** → 终态关系违规（不齐、不等距、方向乱）是 71.9% 任务步骤分流失的主因之一，且在位置/未见物品轴上系统性放大。
- **B9（新，校准与方差盲区）**：验证器 conf 是未校准 logit，直接进 Pareto 仲裁的 R̂ 分母有偏；跨机器成功率方差（F9）无目标函数惩罚——同一权重在最差机器上翻车即掉排名，头部方案普遍只优化均值。

## 3. 灵感词交叉分析 → 统一命题（第 4 版）

- **实例分割（词 3）是感知层的「身份地基」**：P-15 用三种物理一致性自监督把 SAM2 从「通用工具」升级为「任务特化实例分割器」，输出像素级实例身份 → ① 直接提升 6D 估计召回上界（回应 R-V114，命题 10 传导）；② P-12 关键点头热图峰值作为点提示反向喂给分割器（**关键几何闭环**）；③ 为 P-16 场景图提供高质量节点。R-V114 的 E8 60% 门升级为「E12 分割召回 75% 前置门 + E8 6D 召回 60% 门」两级。
- **社会规范理解（词 1）是语义层的「关系跃迁」**：终态惯例 = 从 32k 成功终态挖掘的**关系模板库**（等变、外观无关、带参数分布与技能骨架）。P-16 把「成功终态」的定义从绝对坐标提升为关系分布匹配：放置目标 = 惯例满足度最大化的等变类中的最优可达点；人为干扰（F6b 轴 5）= 人类的局部 SE(2) 扰动 → 等变重定位 O(ms) 直接给出新目标，替代第 3 轮 ρ4 的「全图重感知重规划」。
- **成功率（词 2）是目标层的「边际最优」**：P-17 把得分点反推为 DAG，验证器输出扩展得分点状态，仲裁从「可行集内 max R̂/成本」细化为「可行集内 V(a) ≥ λ_v·cost(a) 的边际止损 + Pareto 选择」；conf 保序校准使 V(a) 无偏；P-11 锦标赛与合并搜索目标 CVaR 化（最坏机器下尾加权）。

**统一命题（SC2M-4）**：SC2M-3 = SE(3) 感知 ⊕ 时能算三重预算 ⊕ 技能合规合并；SC2M-4 在其上叠加「**关系-价值层**」：自监督实例分割（感知身份）→ 关系场景图（实例→关系）→ 惯例模板（关系→规范）→ 惯例引导放置（规范→泛化目标）→ 得分点 DAG（泛化→价值）→ 边际最优预算（价值→成功率）。一条链：**分割给实例、惯例给目标、分值给决策**。五泛化轴的失分进一步收敛：轴 1/4/5（位置/未见物品/人为干扰）从「误差有界」降为「关系等变不变」，轴 2/3（干扰物/背景）维持 P-08/P-04 方案；精密插入族维持 P-12 主攻。

## 4. 创新点清单（持续迭代 · 第 4 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-01..P-14（承前 · 摘要状态表）

| ID | 一句话（全文见第 3 轮 §4） | 本轮变化 |
|---|---|---|
| P-01 | SE(3) 自标定 + 跨机器适应缓存（Δq₀/夹爪/电压/摩擦） | 维持；接触点 FK 精度（服务 P-15 伪标签）纳入验收 |
| P-02 | SE(3) 混合语义地图（pose_dim 混合 + ICP/EKF 追踪） | **slot 职责移交 P-16**：slot 降级为惯例模板参数化后的实例化产物 |
| P-03 | 技能原语 VLA（共享骨干 + 7 头 LoRA 合并） | 维持；Place 头新增惯例目标条件输入 |
| P-04 | 3D 一致增广（A_bg/A_dist/A_obj/A_pose/A_6D/A_dyn/A_int） | 维持；A_int 产出的「扰动后重对准段」同时供 P-16 等变重定位验证 |
| P-05 | 评测数据飞轮（条件启用） | 维持 |
| P-06 | 腕相机近距微策略 | 已并入 P-12（第 3 轮） |
| P-07 | 服务工程（三重预算 + KV 分级） | 维持；新增得分点状态查表与校准器加载 |
| P-08 | VCR 验证-重试 | 已升维为 P-13（第 3 轮） |
| P-09 | OCG SE(2) 接地 | 封存为 SE(2) 兼容层（第 3 轮） |
| P-10 | 技能级 LoRA 合并策略搜索 | 维持 |
| P-11 | 技能锦标赛 + 合并飞轮 | **升级**：目标从 Σ w·score 改为 mean + λ·CVaR₀.₂（跨机器下尾） |
| P-12 | SE(3) 6D 感知（开放词汇估计器 + 关键点头 + 近距 ICP） | **深化**：关键点头热图峰值 → P-15 点提示（闭环）；E8 召回门改为 E12 前置 |
| P-13 | 时能算三重预算 Pareto VCR | **深化**：验证器输出 + 得分点状态；仲裁 + 边际止损（见 P-17 融合） |
| P-14 | 层级分解 + 技能合并 | **深化**：分解器条件新增惯例模板匹配结果（惯例骨架优先于自由生成） |

### P-15 自监督实例分割与关键几何增强（实例分割）【本轮新增 · 核心】
- **动机**：R-V114 根因化——6D 召回的上界是分割召回（命题 10）；通用 SAM2 对锁孔内部/拉链齿等小隐蔽几何召回不足；32k episodes 提供三种零标注物理一致性监督。
- **差异**：现有方案（含第 3 轮 P-12 的 SAM2-Fast）是零任务特化的通用分割；本方案 = SAM2-Fast LoRA(r16) + 关键点提示编码器，监督 = 教师蒸馏 + 三重物理一致性过滤伪标签（接触锚定 / 双视角 3D 一致 / EE-物体运动耦合），推理时接收 P-12 关键点头峰值作为点提示（**感知栈闭环**）。
- **可行性**：高。夹爪闭合事件自动检测（夹爪宽度突降 + EE 减速）；接触点 FK（P-01 标定支撑）反投影即伪标签种子；预期 50–200k 弱标注窗口；1×A100 ×2 天。
- **步骤**：① 32k episodes 触发事件扫描 + 伪标签生成（三重过滤，预期保留率 40–70%）；② 蒸馏 + 一致性训练；③ 5 精密几何 + 20 大类评测（E12）；④ 接入 P-12/P-16 栈。
- **风险**：伪标签噪声（接触点 FK 误差、遮挡）→ 三重过滤 + 权重衰减 + 教师蒸馏兜底；教师自身在关键几何召回低 → 学生靠接触锚定与运动耦合信号超越教师（这两路不依赖教师质量）。
- **状态**：本轮立项 · E12 第一优先级。

### P-16 惯例库与关系终态引导（社会规范理解）【本轮新增 · 核心】
- **动机**：F10——71.9% 任务终态是关系惯例；F12——惯例关系级、等变、外观无关，成功终态即监督源；第 3 轮 P-02 slot 的泛化来源未闭环。
- **差异**：头部 VLA（含 SC2M-3）隐式学关系、无等变保证；本方案显式三层：关系场景图（定义 14）→ 惯例模板库（定义 15，离线频繁关系子图挖掘）→ 惯例引导放置求解（定义 16，解析特例 + 局部搜索）。**命题 8**：等变惯例下位置/未见物品/人为干扰三轴关系得分敏感度归零；人为干扰恢复从「全图重感知重规划」变为「等变重定位 O(ms)」。
- **可行性**：高。挖掘 = 带类型约束的频繁子图枚举（支持度 ≥0.3，CPU 小时级）；求解解析特例 O(|E_ν|) <0.1ms；场景图构建 O(K²|R|) <1ms（10Hz 感知线程内）。惯例模板自带技能骨架（P-14 分解器的先验），降低分解器对未见语言的压力。
- **步骤**：① 成功终态筛选（步骤分 ≥ 阈值）+ 场景图构建；② 分任务挖掘 + 参数 KDE + 去重合并；③ E13 离线一致性审核（vs 任务页得分点文本，人工 + LLM 辅助）≥80% 门；④ 单任务不计分通道（F6e）对 top-5 模板实测得分点命中率；⑤ 接入 Place 头与 ρ4。
- **风险**：模板与官方评分判定不一致（最大风险，见 §6）→ E13 双重校验 + 手性模板显式标注（SpellRobot/ColorArrangement）+ 回退 P-02 slot 方案；实例密集/遮挡时关系误判 → 软谓词容差 + stale_Σ 降权 + 匹配置信度门。
- **状态**：本轮立项 · 与 P-02/P-14/P-15 联合设计。

### P-17 得分点结构感知边际优化（成功率）【本轮新增 · 核心】
- **动机**：F11 得分点可结构化为 DAG + F6d 排序结构；P-13 仲裁用黑盒 R̂ 浪费得分结构；B9 校准与方差盲区。
- **差异**：本方案三层增量：① **得分点 DAG**（定义 17，离线从任务页文本顺序 + 步骤分时序反推，逐任务 E13 校验）；② **边际止损**——仲裁在 P-13 Pareto 可行集上叠加 V(a) ≥ λ_v·cost(a) 判据（V = 可达边界得分点的期望边际分值，命题 9 期望总分单调不降）；③ **分层保序校准**（技能级共享 + 任务级微调）使 conf 与 V 无偏 + **P-11 目标 CVaR₀.₂ 化**（跨机器下尾）。
- **可行性**：高。front/边际计算 O(|P_g|) ≤ 10 → <0.1ms；保序回归 CPU 级；DAG 反推为数据脚本 0.5 人周。
- **步骤**：① 32 任务得分点 DAG 反推 + 步骤分时序交叉验证；② 验证器得分点状态头扩展（阶段机→得分点查表）；③ 校准器拟合（留出 episode）；④ λ_v 离线贝叶斯优化（E14 replay）。
- **风险**：DAG 反推错误（依赖错 → 边际价值错）→ 时序交叉验证 + 不确定边保守化（当独立处理）；低样本任务校准过拟合 → 分层共享。
- **状态**：本轮立项 · 与 P-11/P-13 融合。

**修剪记录（第 4 轮）**：无封存/并入；P-02 slot 职责移交 P-16（slot = 惯例模板参数化后的实例化产物，保留字段兼容）；UB-G2 维持封存。

## 5. 形式化骨架（在第 3 轮定义 8–12 / 命题 1–7 之上新增）

### 定义 13（接触锚定自监督分割）
episode 轨迹 $\tau = (o_t, q_t, g_t)$，夹爪闭合事件 $t_c$：$\Delta g_{t_c} > \theta_g$ 且 $\|v_{ee}\| < \theta_v$。接触点 $p_c = \mathrm{FK}(q_{t_c}) + b_{\text{fingertip}}$（W 系，P-01 标定），投影 $x_c = \pi(T_{\text{cam}\leftarrow W}\, p_c)$。三重过滤伪标签：① 双视角 3D 一致（头/腕 mask 反投影 IoU ≥ 0.6）；② EE-物体运动耦合（mask 质心位移与 EE 投影位移余弦 ≥ cos θ_m）；③ SAM2 视频传播扩展。训练损失
$$\mathcal{L} = \mathcal{L}_{CE}(\text{伪标签}, w) + \lambda_d \mathcal{L}_{KD}(\text{SAM2 教师}) + \lambda_3 \mathcal{L}_{3D\text{-consist}}$$
学生 = SAM2-Fast LoRA(r16) + 关键点提示编码器（推理时接收 P-12 关键点头峰值）。

### 定义 14（关系场景图）
$G_t = (V_t, E_t, a_t)$：$V_t$ = 实例（P-15 mask + P-12 位姿）；$a(v)$ = (类别, 位姿, 主轴, 尺寸)；关系谓词集 $\mathcal{R}$ = {parallel-x, co-linear, equidistant-chain, uniform-facing, stacked-on, adjacent-cat, contained, spaced-grid}，软判定 $\kappa_r(u, v; \theta_r) \in [0,1]$（带容差）。复杂度 $O(K^2|\mathcal{R}|)$，向量化 <1ms。

### 定义 15（惯例模板与惯例库）
$\nu = (G_\nu, \theta_\nu, w_\nu, s_\nu)$：类型化关系子图 $G_\nu$（如「同类实例 equidistant-chain + parallel-x」）、参数分布 $\theta_\nu$（间距 $\mu_d,\sigma_d$、角度容差、朝向分布——成功终态 KDE）、支持度 $w_\nu$、技能骨架 $s_\nu$；手性约束字段 chirality ∈ {none, cw, ccw}（SpellRobot/ColorArrangement 类非等变）。惯例库 $\mathcal{N}_g$ = 分任务模板集，离线频繁类型化子图挖掘（支持度 ≥ 0.3）+ 参数拟合 + 包含去重。

### 定义 16（惯例引导放置求解与等变重定位）
放置：$T^* = \arg\min_T \big[d_{\text{norm}}(\text{insert}(G_t, v^*, T), \nu^*) + \lambda_r r(T) + \lambda_c c_{\text{coll}}(T)\big]$，其中 $d_{\text{norm}} = \sum_{e \in E_\nu} w_e (1 - \kappa_e)$。解析特例：equidistant-chain → 链末端 + $\mu_d$ 沿链延伸；parallel-x/uniform-facing → 链内众数；stacked-on → 支撑面质心。局部搜索兜底（±2cm × ±15°，C≈60 候选）。人为干扰重定位：干扰后 $G' $ 上重跑解析特例，$O(|E_\nu|)$ ≈ O(ms)。

### 定义 17（得分点 DAG 与边际价值）
$D_g = (P_g, \prec_g, v_g)$，$\sum v_p = 100$。已得集合 $S_t$（阶段机→得分点查表）。可达边界 $\mathrm{front}(D, S) = \{p \notin S : \mathrm{Pred}(p) \subseteq S\}$。恢复动作边际价值 $V(a) = \sum_{p \in \mathrm{front}} [\hat P(p \mid a) - \hat P(p \mid \varnothing)] \cdot v_p$，$\hat P$ 经分层保序校准。

### 命题 8（惯例等变性与三轴泛化免费）
设桌面刚性群 $\mathcal{G} = SE(2)_W$。若 $\nu$ 的所有谓词仅依赖群不变量（相对主轴夹角、点间距、相对朝向差），即 $\kappa_r(g{\cdot}u, g{\cdot}v;\theta) = \kappa_r(u,v;\theta)\ \forall g \in \mathcal{G}$，且可达/碰撞约束等变，则求解算子等变：$\mathcal{T}^*(g{\cdot}G, v^*) = g{\cdot}\mathcal{T}^*(G, v^*)$（解唯一时严格成立，否则解集等变）。推论：① **轴 1（位置）**：$g$ 扰动下终态关系得分敏感度为 0；② **轴 4（未见物品）**：$\kappa_r$ 不含外观特征 → 外观偏移不进入 $d_{\text{norm}}$；③ **轴 5（人为干扰）**：干扰位移近似局部 $g$，等变重定位代价 $O(|E_\nu|)$。对比命题 4/5（误差有界化），命题 8 将多物体关系得分的扰动敏感度归零。**例外**：手性模板（chirality ≠ none）仅对 $\mathcal{G}^+ \subset SE(2)$（保定向子群）等变。

### 命题 9（边际止损的期望总分单调性）
原可行集 $\mathcal{A}$（命题 6 符号），边际止损后 $\mathcal{A}' = \{a \in \mathcal{A} : V(a) \ge \lambda_v\,\mathrm{cost}(a)\} \cup \{\text{salvage}\}$。若校准使判据与真实期望一致（$\mathbb{E}[\Delta\text{score}(a)] = V(a) - \mathrm{cost}(a)$ 符号无误判），则被剪枝动作期望总分为负 → 剪枝后期望总分单调不降。误差上界：$\le \mathbb{P}[\text{误判}] \cdot V_{\max}$。λ_v 离线贝叶斯优化（E14）。

### 命题 10（分割召回 → 6D 位姿误差传导）
mask 边界像素噪声 $\epsilon_{px}$ → 深度反投影噪声 $\sigma_z \approx \epsilon_{px} z / f$；ICP/关键点配准姿态误差 std $\sim \sigma_z / (r \sqrt{N_{in}})$，$N_{in} = u \cdot N$（u = mask 内点率）。故 u 提升 → 姿态误差方差按 $1/(uN)$ 改善 → **分割质量是 6D 精度的先导量**：E12 分割召回门（≥75%）设为 E8 6D 召回门（≥60%）的前置。

### 定义 1–12 / 命题 1–7（承前）
SE(2) 典范化、BEV 地图、开放词汇检测、SE(2) 对象系解码（定义 1–7）与标定误差传播、干扰物互信息、重试期望增益、SE(2) 不变性（命题 1–4）维持；定义 8–12（SE(3) 混合地图 / 6D 估计器 / se(3) 解码 / 三重预算 Pareto 验证器 / 技能分解器）与命题 5–7（SE(3) 下界 / Pareto 收益 / 合并合规）维持。命题 8 是命题 4/5 在关系层面的严格推广；命题 9 是命题 6 的细化；命题 10 是命题 5 的上游传导。

## 6. 本轮最大风险

**一句话**：**P-16 惯例模板与官方评分判定的一致性未经验证——71.9% 任务的终态得分押在「从成功终态挖出的关系类型与容差 ≡ 官方评分员心中的惯例」这一等式上，而得分点离散化容差无官方文档支撑（F6g 手册 §4.2 未抓取）；若 E13 离线一致性审核 <80% 或单任务通道实测得分点命中率不达标，必须整体回退第 3 轮 P-02 slot 模板方案，把 P-16 降级为仅人为干扰恢复（m4 等变重定位）的辅助模块，把风险隔离在关系层而不波及 SC2M-3 感知与预算基座。**

## 7. 外部信息来源（检索日期：2026-12-05；本轮无新增检索）

1. UniBot 官网：https://unibot.unitree.com （首页 / challenges.html——每任务得分点，F10/F11 再分析对象；leaderboard.html、/runs.html——Coming Soon）
2. 参赛规则手册（经 r.jina.ai 渲染代理抓取至 §2.2）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （§4.2 得分公式未抓取——P-17 的 DAG 校验依赖，列入下轮核实优先级）
3. 提交模板与接口规范（v2，2026-08-21）：https://github.com/unitreerobotics/unibot_submission
4. 官方数据集合集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；数据卡 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
5. 6D 位姿基座调研（第 3 轮）：FoundationPose / Gen6D / MegaPose / OnePose++
6. ★ 本轮方法学参考（公开文献，非赛事信息）：频繁类型化子图挖掘（gSpan, Yan & Han 2002）、TIES-merging（第 3 轮已引）、保序回归校准（Platt/isotonic, Niculescu-Mizil & Caruana 2005）、ICP 协方差传播（标准误差分析）、CVaR 风险度量（Rockafellar & Uryasev 2000）
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R4 产物：SC2M-4 = SC2M-3 ⊕ 自监督实例分割 ⊕ 关系惯例引导 ⊕ 得分结构边际优化

> **灵感循环**：社会规范理解 / 成功率 / 实例分割（session r1 · 第 4 轮）
> **算法名称**：SC2M-4（第 3 轮 SC2M-3 的「关系-价值层」叠加升级，地基不变）
> **核心思想**：在 SC2M-3「SE(3) 感知 ⊕ 时能算三重预算 ⊕ 技能合规合并」基座上，叠加一条从感知到决策的链：**自监督实例分割**（P-15：三种物理一致性零标注监督，把 6D 召回上界从通用 SAM2 的短板中解放，根因化回应 R-V114）→ **关系场景图与惯例库**（P-16：把 71.9% 任务的「正确终态」定义为等变关系惯例，位置/未见物品/人为干扰三轴泛化免费，人为干扰恢复 O(ms)）→ **得分点 DAG 与边际止损**（P-17：把重试决策从可恢复性启发细化为边际分值最优，校准 + CVaR 跨机器稳健）。一条链：**分割给实例、惯例给目标、分值给决策**。
> **对接赛事**：Unitree UniBot-V1——核实/推导事实见想法区 §0（F10–F12 为推导事实，带 E13 校验门）。

---

## 0. 赛事事实 → 设计决策映射（第 4 轮新增视图）

| 核实/推导事实（想法区 §0） | 设计决策 |
|---|---|
| F10：71.9% 任务终态 = 多物体关系惯例 | P-16 惯例库 + 关系场景图 + 惯例引导放置（核心突破口） |
| F11：得分点满分 100 可结构化为 DAG | P-17 得分点 DAG + 边际止损 + 分层保序校准 |
| F12：惯例关系级、等变、外观无关；成功终态即监督源 | P-16 离线惯例挖掘（等变性 → 命题 8 三轴免费泛化） |
| F6b 轴 5：人为干扰 = 执行中移动物品 | P-16 等变重定位替代 ρ4 全图重感知（O(ms) vs 秒级） |
| F9：N 台机器随机分配 | P-11 锦标赛目标 CVaR₀.₂ 化（最坏机器下尾加权） |
| R-V114（第 3 轮最大风险）：6D 召回上界受限于分割 | P-15 自监督实例分割 + 关键点提示闭环；E12 前置门 |

## 1. 系统总览（SC2M-4 = SC2M-3 ⊕ 关系-价值层）

SC2M-3 全部模块（A 标定 / B 地图 / G 6D 栈 / H Pareto VCR / C 技能 VLA / L 分解器 / D 增广 / E 飞轮 / F 服务）维持；新增三条数据流与三个模块（粗体为本轮新增）：

```
感知闭环线程（异步 10 Hz）〔P-12 + P-15〕
    立体深度 + 开放词汇 6D + SE(3) 关键点头
        │  关键点头热图峰值 ──点提示──▶ ① 任务特化分割器（P-15，LoRA+伪标签）
        │◀──关键几何 mask（锁孔/拉链齿召回↑）──┘
        ▼
    SE(3) 混合地图 M_t ──▶ ② 关系场景图 G_t（<1ms，O(K²|R|)）〔P-16〕
                              │
reset(): 惯例匹配 ν*（语言+任务 → 模板骨架 → P-14 技能序列先验）
                              ▼
┌────────────── 决策层（P-13 ⊕ P-17）────────────────────┐
│  Pareto VCR 验证器 + ③ 得分点状态（阶段机→得分点查表）     │
│   front(D, S) + 边际价值 V(a)（分层保序校准后的 R̂）        │
│   仲裁：可行 ∧ V(a) ≥ λ_v·cost(a) → max R̂/成本；否则止损  │
│   m4 人为干扰 → 等变重定位 T*（惯例解析特例，O(ms)）        │
└──────────────────────────────────────────────────────┘
        ▼
Place 技能头：action_frame = ("norm", T*) ←惯例引导放置求解（定义 16）
        ▼
离线飞轮：P-15 伪标签生成 → E12 分割门 → E8 6D 门 → E9/E10 消融
          P-16 惯例挖掘 → E13 一致性门（<80% 回退 slot）
          P-17 DAG 反推 → E14 边际优化门；P-11 锦标赛目标 CVaR 化
```

## 2. 模块规格

### 模块 I：自监督实例分割与关键几何增强〔P-15 新增〕
| 项 | 规格 |
|---|---|
| 架构 | SAM2-Fast + LoRA(r16) + 轻量点/框提示编码器（<5M）；教师 = 通用 SAM2 + GroundingDINO 伪标签 |
| 伪标签 | 夹爪闭合事件（Δg > θ_g ∧ ‖v_ee‖ < θ_v）→ 接触点 FK（P-01 标定）→ 反投影种子点；三重过滤：双视角 3D IoU ≥ 0.6 / EE-物体运动耦合 cos ≥ cos θ_m / SAM2 视频传播；预期 50–200k 窗口，保留率 40–70% |
| 损失 | L = CE(伪标签, w) + 0.5·KD(教师) + 0.3·3D 一致性（头/腕 mask 反投影重叠） |
| 关键几何闭环 | 推理时接收 P-12 关键点头热图峰值（孔口/锁舌/针嘴/拉链齿）作为点提示 → 关键几何 mask → mask 内点云 → 近距 ICP / 6D 精化 |
| 接口 | `latest_masks(pid)` 给场景图构建（模块 N）；6D 估计器输入 mask 条件化 |
| 延迟 | 异步 10Hz 感知线程内（与 6D 栈共享预算，~50–60ms/帧） |
| 训练 | 1×A100 ×2 天；伪标签生成 CPU 集群数小时 |
| 回退 | E12 不达标 → 回退通用 SAM2 + 腕 ICP 兜底（R-V114 原缓解不变，P-15 降级为可选增强） |

### 模块 N：关系场景图、惯例库与惯例引导放置〔P-16 新增〕
| 项 | 规格 |
|---|---|
| 关系谓词集 R | parallel-x（主轴平行）、co-linear（共线）、equidistant-chain（等距链）、uniform-facing（朝向一致）、stacked-on（层叠）、adjacent-cat（同类相邻）、contained（收纳于）、spaced-grid（网格）；软判定 κ_r ∈ [0,1] 带容差 θ_r |
| 场景图构建 | 节点 = 地图实例（P-15 mask + P-12 位姿）；边 = 全对全对软谓词，向量化 O(K²·\|R\|)，K≈15 → <1ms，10Hz 感知线程内 |
| 惯例挖掘（离线） | 成功终态帧（步骤分 ≥ 阈值）→ 场景图 → 分任务频繁类型化子图（支持度 ≥0.3，gSpan 类）→ 参数 KDE（间距/角度/朝向）→ 支持度权重 + 技能骨架（惯例 → P-14 序列先验）→ 包含去重；chirality 字段标注手性模板 |
| 放置求解 | 匹配 ν*（语言类别 + 场景类型，子图同构匹配度 × w_ν）；解析特例（链末端延伸 / 众数朝向 / 支撑面质心，O(\|E_ν\|) <0.1ms）→ 局部搜索兜底（±2cm × ±15°，C≈60 候选 × d_norm，<1ms）；项：d_norm + λ_r·可达 + λ_c·碰撞 |
| 等变重定位（m4） | 干扰后 G′ 上重跑解析特例 → 新目标 T*，O(ms)；替代 ρ4 全图重感知；预算扣减 ≈ (0.1s, 0.05E, 0) |
| 与 P-02 关系 | slot = ν 参数化后的实例化产物（保留 slot_binding 字段兼容）；惯例匹配置信度 < 阈值 → 回退固定 slot 模板（第 3 轮方案） |
| 回退 | E13 一致性 <80% → P-16 降级为仅 m4 恢复辅助，放置回退 slot |

### 模块 S：得分点 DAG 与边际止损〔P-17 新增〕
| 项 | 规格 |
|---|---|
| DAG 反推（离线） | 任务页得分点文本顺序 = 候选链；32k episodes 步骤分获得时序交叉验证（p 总在 q 后 → p ≺ q）；分值 v_p 归一 Σ=100；并列/可选得分点保守化为独立节点；逐任务人工校验（E13） |
| 得分点状态 | 阶段机 × 技能 → 得分点查表（O(1)）；验证器输出扩展 score_points_gained(stage) → S_t |
| 边际价值 | front(D, S) = {p ∉ S : Pred(p) ⊆ S}；V(a) = Σ_{p∈front} [P̂(p\|a) − P̂(p\|∅)]·v_p |
| 边际止损 | 可行集内 a* 需满足 V(a*) ≥ λ_v·cost(a*)，否则强制 SALVAGE（命题 9 单调性）；λ_v 离线贝叶斯优化 |
| 校准 | 分层保序回归（技能级共享 + 任务级微调）：conf → 校准成功率；V 无偏是命题 9 前提 |
| 跨机器稳健 | P-11 锦标赛与合并搜索目标 = mean + λ·CVaR₀.₂（模拟 5 机器池下尾） |
| 延迟 | front/边际 O(\|P_g\|)≤10 → <0.1ms；总仲裁仍 <1ms |

### 前轮模块升级一览
| 模块 | 本轮变化 |
|---|---|
| B 地图（P-02） | 新增关系边缓存；slot 职责移交 P-16（保留字段兼容） |
| G 6D 栈（P-12） | 关键点头峰值 → P-15 点提示；6D 估计器 mask 条件化输入 |
| H Pareto VCR（P-13） | 输入 + 得分点状态；仲裁 + 边际止损判据（与 P-17 融合） |
| C 技能 VLA（P-03/P-14） | Place 头新增 ("norm", T*) 目标条件；分解器 reset() 时优先惯例骨架 |
| F 服务（P-07） | 校准器 + DAG + 惯例库加载；per-port 得分点状态维护 |
| D 增广（P-04） | A_int「扰动后重对准段」同时供 P-16 等变重定位验证 |
| L 分解器（P-14） | 惯例骨架作为技能序列先验（降低未见语言压力） |

## 3. 伪代码（关键增量：分割伪标签 + 惯例挖掘/求解 + 边际止损主循环）

```python
# ============ P-15: 自监督实例分割——伪标签生成（离线，一次性） ============
def generate_pseudo_masks(episodes, calib_cache, sam2_teacher):
    """三种物理一致性监督：接触锚定 / 双视角 3D 一致 / EE-物体运动耦合。"""
    dataset = []
    for ep in episodes:
        masks = sam2_teacher.propagate(ep.frames)              # 时序一致性基底
        for t_c in grasp_closing_events(ep):                   # Δg>θ_g ∧ ‖v_ee‖<θ_v
            p_c = fingertip_center_world(ep.q[t_c], ep.calib)  # 接触点（W 系，P-01）
            views = {}
            for cam in ("head_stereo", "wrist"):
                x_c = project(calib_cache[ep].T_cam_W[cam], p_c)
                if x_c is None: continue
                # 过滤 1：双视角 mask 反投影 3D IoU ≥ 0.6
                if not stereo_mask_agrees(masks, cam, x_c, p_c, ep, iou=0.6): continue
                # 过滤 2：mask 质心位移 vs EE 投影位移的运动耦合
                w = motion_coupling_weight(masks[cam], ep.ee_proj, t_c, window=10)
                if w < 0.3: continue
                views[cam] = (x_c, instance_id_at(masks[cam][t_c], x_c), w)
            for cam, (x_c, inst, w) in views.items():
                dataset.append((ep.frames[cam][t_c-10:t_c+10], x_c, inst, w))
    return dataset                                               # 50–200k 窗口

def train_selfsup_segmenter(dataset, sam2_fast, sam2_teacher):
    student = LoRA(sam2_fast, rank=16, prompt_encoder=KeypointPromptHead())
    for batch in loader(dataset, epochs=3):
        loss = weighted_bce(student(batch), batch.label, w=batch.w) \
             + 0.5 * kd_loss(student, sam2_teacher, batch) \
             + 0.3 * consistency3d(student, batch, calib=batch.calib)
        loss.backward()
    return student   # 推理时接收 P-12 关键点头峰值作为点提示（感知栈闭环）

# ============ P-16: 惯例库离线挖掘 ============
def mine_norm_library(success_episodes, score_points, min_support=0.3):
    lib = defaultdict(list)
    for task in TASKS:
        graphs = [build_relation_graph(ep.terminal(), masks, poses)  # 定义 14
                  for ep in success_episodes[task]]
        for G_nu in frequent_typed_subgraphs(graphs, RELATIONS, min_support):
            params   = kde_relation_params(graphs, G_nu)       # 间距/角度/朝向 KDE
            support  = support_ratio(G_nu, graphs)
            skeleton = skill_skeleton(G_nu, score_points[task])  # 惯例→技能序列
            chir     = detect_chirality(graphs, G_nu)          # 手性模板显式标注
            lib[task].append(NormTemplate(G_nu, params, support, skeleton, chir))
    return prune_and_merge(lib)                                # 包含去重

def solve_placement(norm_lib, G, v_star, lang, reach_fn):
    """惯例引导放置（定义 16）：解析特例 O(|E_ν|)，局部搜索兜底 <1ms。"""
    nu = norm_lib.match(lang, G.category_context(v_star))
    if nu is None or nu.confidence < 0.5:
        return None                                            # 回退 P-02 slot
    T0 = analytic_seed(nu, G, v_star)      # 链末端+μ_d 延伸 / 众数朝向 / 支撑面
    return local_search(
        lambda T: d_norm(insert(G, v_star, T), nu)             # Σ w_e(1-κ_e)
                + LAM_REACH * reach_fn(T) + LAM_COLL * collide(T),
        T0, pos_rad=0.02, ang_rad=radians(15), candidates=60)

def equivariant_relocate(nu, G_after_disturbance, v_star):
    """m4 人为干扰：关系不变 → 目标解析等变更新，O(ms)（替代全图重感知）。"""
    return analytic_seed(nu, G_after_disturbance, v_star)

# ============ P-17: 得分点 DAG 与边际止损 ============
class ScoreDAG:
    def front(self, scored):
        return [p for p in self.points - scored if self.pred[p] <= scored]
    def value(self, a, front, calib):                          # 边际期望分值
        return sum((calib.p_gain(p, a) - calib.p_gain(p, None)) * self.v[p]
                   for p in front)

# ============ 主策略增量（继承第 3 轮 SC2M3Policy） ============
class SC2M4Policy(SC2M3Policy):
    def __init__(self):
        super().__init__()                         # SE(3) 栈/三重预算/技能头/分解器
        self.seg = SelfSupSegmenter()              # P-15（学生 + 关键点提示闭环）
        self.rgraph = RelationGraphBuilder(RELATIONS, TOLERANCES)
        self.norm_lib = NormLibrary.load()         # P-16
        self.score_dag = ScoreDAG.load()           # P-17
        self.calib = IsotonicCalibrator.load()     # 分层：技能共享 + 任务微调
        self.scored = set()
        self.curr_norm = None

    def reset(self, port_id):
        super().reset(port_id)                     # P-01 SE(3) 标定 + 适应缓存
        self.scored = set()
        nu = self.norm_lib.match(self.obs.language, task=self.task)
        self.curr_norm = nu
        # 惯例骨架优先，回退自由分解（P-14）
        self.skill_seq = nu.skeleton if nu else \
            self.high_planner.plan(self.obs.language, self.maps_se3[port_id].latest())
        self.curr_skill = self.skill_seq[0] if self.skill_seq else "Approach"

    def get_action(self, obs):
        pid, B = current_port(), self.budget.state()
        M = self.maps_se3[pid].latest()                       # SE(3) 混合地图
        G = self.rgraph.build(M, self.seg.latest_masks(pid))  # 关系场景图 <1ms

        stage, skill, mode, conf, costs, candidates = self.verifier(M, obs, B)
        self.scored |= self.verifier.score_points_gained(stage)   # 阶段→得分点
        front = self.score_dag.front(self.scored)

        if mode != "ok" and self._hysteresis_ok(skill, mode) \
           and self.retries[skill] < 2 and self._feasible_any(candidates, B):
            # ★ P-16: 人为干扰 → 等变重定位（O(ms) 替代全图重感知）
            if mode == "m4" and self.curr_norm is not None:
                T_new = equivariant_relocate(self.curr_norm, G, self.v_star)
                self.budget.consume(0.1, 0.05, 0.0)
                chunk = self._retarget_chunk(T_new, skill)
            else:
                a_star = max((c for c in candidates if self._feasible(c, B)),
                             key=lambda c: c.R_hat / (LAM_T*c.dt + LAM_E*c.dE + LAM_K*c.dK))
                # ★ P-17: 边际止损——可达边界剩余价值 vs 三重成本
                V = self.score_dag.value(a_star, front, self.calib)
                if V < LAM_V * (LAM_T*a_star.dt + LAM_E*a_star.dE + LAM_K*a_star.dK):
                    chunk = self._salvage_chunk(M, obs)       # 边际不值 → 止损
                else:
                    self.retries[skill] += 1
                    self.budget.consume(a_star.dt, a_star.dE, a_star.dK)
                    chunk = self._recovery_chunk(a_star.type, M, obs, skill)
        else:
            if self._skill_transition_ready(stage, skill):
                self.curr_skill = self._next_skill(skill)
            T_o, Sigma_o, dconf, pose_dim = self.pose6d.current_target(pid)
            if self.curr_skill == "Place":            # ★ P-16 惯例引导放置
                T_star = solve_placement(self.norm_lib, G, self.v_star,
                                         obs.language, self.reach_fn)
                action_frame = (("norm", T_star) if T_star
                                else ("se2", T_o[:2], Sigma_o[:2, :2]))
            elif pose_dim == 3 and dconf > 0.5:
                action_frame = ("se3", T_o, Sigma_o)          # SC2M-3 分支不变
            else:
                action_frame = ("se2", T_o[:2], Sigma_o[:2, :2])
            chunk = self.vla.act(obs, M, obs.language, T_a=16,
                                 skill=self.curr_skill, action_frame=action_frame)
            chunk = temporal_ensemble(chunk, self.prev_chunk_tail)

        self.prev_chunk_tail = tail(chunk)
        self.budget.step()
        return self._pack(chunk)                  # joint + grippers + pivot[7]
```

## 4. 形式化要点与复杂度分析

- **命题 8（惯例等变 → 三轴泛化免费）**：关系谓词仅依赖 SE(2) 群不变量 ⇒ 求解算子等变 T*(g·G) = g·T*(G) ⇒ 位置轴终态关系得分敏感度为 0；外观特征不进入 κ_r ⇒ 未见物品轴 d_norm 不受偏移影响；人为干扰 ≈ 局部 g ⇒ 等变重定位 O(|E_ν|)。手性模板仅对保定向子群等变。**命题 4/5 的严格推广：从「误差有界」到「敏感度归零」**。
- **命题 9（边际止损单调性）**：校准无误时被剪动作期望总分为负 ⇒ 剪枝后期望总分单调不降；误差 ≤ P[误判]·V_max。
- **命题 10（分割→6D 传导）**：σ_z ≈ ε_px·z/f，姿态误差 ~ σ_z/(r√N_in)，N_in = u·N ⇒ E12 分割门（≥75%）前置 E8 6D 门（≥60%）。
- **命题 5/6/7 及命题 1–4（承前维持）**：SE(3) 下界、Pareto 收益、合并合规、标定传播、互信息、重试增益、SE(2) 不变性。

### 复杂度分析
| 环节 | 复杂度 | 频次 | 实测量级 |
|---|---|---|---|
| 关系场景图构建 | O(K²·\|R\|) 向量化，K≈15，\|R\|=8 | 10 Hz 感知线程 | <1 ms |
| 惯例匹配 | O(模板数 × 子图同构)，≤ ~50 模板/任务 | reset() 一次 + m4 时 | <10 ms |
| 放置求解（解析） | O(\|E_ν\|) | 每次 Place | <0.1 ms |
| 放置求解（局部搜索） | O(C·\|E_ν\|)，C≈60 | 解析不可行时 | <1 ms |
| 得分点 front + 边际价值 | O(\|P_g\|) ≤ 10 | 每决策点 | <0.1 ms |
| Pareto 仲裁（含增量） | 候选固定 8，贪婪 | 每决策点 | 总仍 <1 ms |
| 惯例挖掘（离线） | 类型约束频繁子图，支持度剪枝后 ~10³–10⁴ 枚举/任务 | 离线一次 | CPU 小时级 |
| 分割伪标签 + 训练 | 50–200k 窗口，LoRA r16 | 离线 | 数小时 + 1×A100×2 天 |
| DAG 反推 + 校准 | O(N_episodes × \|P_g\|) 时序统计 + 保序回归 | 离线 | CPU 级 |

**关键路径无回退**：全部分析在异步感知线程（10Hz）或 reset() 时执行；决策层增量 <0.2ms；策略关键路径维持 p99 ≤ 150ms（533ms 硬预算 3× 裕度）。

### 正确性论证摘要
命题 8：等变性由「谓词仅依赖群不变量」归纳——相对量在 SE(2) 作用下不变 ⇒ d_norm(g·S, ν) = d_norm(S, ν) ⇒ argmin 等变（解析特例保持等变：链末端延伸是等变算子）。命题 9：剪枝集的补集上期望边际为负（λ_v 校准保证）。命题 10：ICP 协方差标准传播。

## 5. 实验设计（E1–E11 承前，新增 E12–E14；E8 升级）

### E12 自监督实例分割评测（本轮第一优先级 · E8 前置门）
- **对象**：通用 SAM2-Fast 基线 vs P-15（LoRA + 三重一致性伪标签）。
- **指标**：① 5 精密几何 mask 召回率（点提示模式，IoU>0.5）；② 20 大类物品 mask mIoU；③ 6D 栈端到端召回提升；④ 推理延迟。
- **决策门**：精密几何召回 ≥75%（E8 的 6D 召回 60% 门的前置）且大类 mIoU 回退 <1pp → 进入 E8/E9；不达标 → 回退通用 SAM2 + 腕 ICP 兜底（P-15 降级为可选）。

### E13 惯例模板验证（P-16 转正门 · 诚实性关键实验）
- **① 离线一致性**：挖掘模板 vs 官方任务页得分点文本逐任务审核（人工 + LLM 辅助），一致率 ≥80%。
- **② replay 对比**：惯例引导放置 vs 第 3 轮固定 slot 放置，在位置/未见物品/人为干扰三轴的终态关系得分（命题 8 预测三轴 +≥10% 而基线轴无回退）。
- **③ 恢复延迟**：等变重定位 vs 全图重感知的 m4 重规划时间（预期 O(ms) vs 秒级）。
- **④ 通道实测**：单任务不计分通道（F6e）对 top-5 高支持度模板实测得分点命中率 ≥80%。
- **决策门**：① ∧ ④ 达标 → P-16 转正；否则降级为仅 m4 恢复辅助，放置回退 slot（风险隔离）。

### E14 得分结构边际优化 replay
- **对比**：① SC2M-3（P-13 原仲裁）② + 分层保序校准 ③ + 边际止损（全 SC2M-4）。
- **协议**：32 任务 × 5 泛化轴离线 replay + A_int/A_6D/A_dyn 注入；模拟 5 机器池（A_dyn 参数采样）。
- **指标**：总平均成功率、总平均步骤分、止损触发分布与误止损率、跨机器成功率 CVaR₀.₂ 与方差、ECE（校准前后）。
- **决策门**：SC2M-4 全量 vs SC2M-3 总平均成功率 **+≥3pp** 且步骤分 **+≥5** 且 CVaR **+≥2pp** → 进入真机评测（并入 E3）。

### E8 升级（承前）
选型门改为两级：E12 分割召回 ≥75% → E8 6D 召回 ≥60%（FoundationPose/Gen6D/MegaPose/OnePose++ 消融协议不变）。

### E1–E11（承前维持）
离线 replay 泛化 / 5 消融 / 真机（新增惯例模块日志与等变重定位延迟记录）/ 服务压测 / VCR 扰动 / 未见物品 / 运营演练 / E9 SE(3) 解码消融 / E10 端到端 / E11 技能锦标赛——协议均维持，E10 指标新增三轴关系得分与 CVaR。

## 6. 资源预算（第 4 轮增量）

| 项 | 量 |
|---|---|
| P-15 伪标签生成 + 训练 | 数小时 CPU + 1×A100 ×2 天 + 0.5 人周数据工程 |
| P-16 挖掘管线（场景图 + gSpan + 求解器） | CPU 小时级 + 1 人周工程 |
| P-16 E13 校验（人工审核 + 通道实测） | 0.5 人周 |
| P-17 DAG 反推 + 校准器 | 0.5 人周 + CPU 级 |
| E12–E14 实验 | ~1.5 人周 |
| **合计** | **~3.5 人周 + 2 GPU 天**（叠加在第 3 轮预算之上） |

## 7. 创新点状态表（跨轮维护 · 第 4 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | SE(3) 自标定 + 跨机器适应缓存 | 深化 | SE(3) 残差 + Δq₀ 方差实测（A1/A3）；接触点 FK 精度（P-15 支撑） |
| P-02 | SE(3) 混合语义地图 | 深化 | 关系边缓存；slot 移交 P-16 |
| P-03 | 技能原语 VLA（共享骨干 + 7 头） | 设计冻结 | 阶段① 训练启动；Place 头惯例条件 |
| P-04 | 3D 一致增广（A_bg..A_dyn） | 立项 | A_6D/A_dyn 原型；A_int 复用供 P-16 验证 |
| P-05 | 评测数据飞轮 | 条件启用 | §5 条款核实前仅归因 |
| P-06 | 腕相机微策略 | 并入 P-12 | — |
| P-07 | 服务工程（三重预算 + KV） | 立项 | + 校准器/DAG/惯例库加载 |
| P-08 | VCR 验证-重试 | 升维为 P-13 | — |
| P-09 | OCG SE(2) 接地 | 封存兼容层 | — |
| P-10 | 技能级 LoRA 合并搜索 | 深化 | P-03 见效后启动 |
| P-11 | 技能锦标赛 + 合并飞轮 | **升级** | 目标 CVaR₀.₂ 化 |
| P-12 | SE(3) 6D 感知 | 深化 | 关键点头 → P-15 点提示闭环；E8 两级门 |
| P-13 | 时能算三重预算 Pareto VCR | 深化 | + 得分点状态 + 边际止损融合 |
| P-14 | 层级分解 + 技能合并 | 深化 | 惯例骨架作为序列先验 |
| **P-15** | **自监督实例分割 + 关键几何闭环** | **本轮立项 · 核心** | 伪标签管线 → E12 门 |
| **P-16** | **惯例库 + 关系终态引导** | **本轮立项 · 核心** | 挖掘 → E13 双重校验门 |
| **P-17** | **得分点 DAG + 边际止损 + 校准** | **本轮立项 · 核心** | DAG 反推 → E14 replay |

## 8. 风险表（新增 R-V120–R-V125，其余沿用前三轮）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| **R-V120** | **惯例模板与官方得分判定不一致（容差/关系离散化无文档，F6g §4.2 未抓取）** | E13 双重校验（离线 ≥80% + 通道实测）+ 手性模板显式标注 | **P-16 降级为仅 m4 恢复辅助；放置回退第 3 轮 slot 模板** |
| R-V121 | 分割伪标签噪声（接触点 FK 误差、遮挡、动态模糊） | 三重一致性过滤 + 权重衰减 + 教师蒸馏兜底 | 回退通用 SAM2 + 腕 ICP（P-15 降级为可选） |
| R-V122 | 实例密集/遮挡时场景图关系误判 → 惯例误匹配 | 软谓词容差 + stale_Σ 降权 + 匹配置信度门（<0.5 回退 slot） | 仅对高支持度模板启用惯例引导 |
| R-V123 | 得分点 DAG 反推错误（依赖结构错 → 边际价值错 → 误止损/误重试） | 步骤分时序交叉验证 + 不确定边保守化（当独立）+ E14 误判率监控 | λ_v → ∞（退化为纯 P-13 可行性止损） |
| R-V124 | 手性惯例（SpellRobot 拼写方向、ColorArrangement 色序）破坏等变性 | chirality 字段显式标注 + 仅对保定向子群等变 + 非等变模板单独评测 | 该类任务回退固定 slot + 语言条件朝向 |
| R-V125 | 低样本任务保序校准过拟合（每任务 ~1000 episodes，失败子样本更少） | 分层校准（技能级共享 + 任务级微调）+ 交叉验证 + 平滑正则 | 全局共享校准器（牺牲任务特异性保无偏） |

## 9. 本轮最值得押注的创新点

**一句话**：**P-16 惯例库——把 71.9% 任务的「正确终态」从绝对坐标提升为等变关系惯例**，它一次性作用于三个泛化轴（位置/未见物品/人为干扰）且零训练成本（离线挖掘 + 解析求解），并附带人为干扰恢复 O(ms) 的提速；其可证伪性极强（E13 一周内离线审核 + 通道实测即可判定转正或降级），且回退路径（第 3 轮 slot）已预置，**风险严格隔离在关系层而不波及 SC2M-3 感知与预算基座**。叠加 P-15（R-V114 根因化）与 P-17（边际止损 + CVaR），SC2M-4 预期较 SC2M-3 总平均成功率 +3–6pp、步骤分 +5–10。

## 10. 本轮最大风险

**一句话**：**P-16 惯例模板 ≡ 官方评分员心中的惯例这一等式未经验证（容差离散化无官方文档，F6g §4.2 未抓取），71.9% 任务的终态得分押注其上——E13 离线一致性审核 <80% 或单任务通道实测命中率不达标时，必须整体回退第 3 轮 slot 模板方案，把 P-16 隔离为仅人为干扰恢复的辅助模块；下轮第一优先级为抓取规则手册 §4.2 得分计算公式以闭合此风险。**

## 11. 来源（检索日期 2026-12-05；本轮无新增外部检索）

1. https://unibot.unitree.com （首页 / challenges.html——每任务得分点，F10/F11 再分析对象；leaderboard.html、/runs.html——Coming Soon）
2. https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （规则手册，抓取至 §2.2；§4.2 得分公式未抓取——下轮核实优先级）
3. https://github.com/unitreerobotics/unibot_submission （v2 接口规范、§6 延迟可信度）
4. https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
5. 第 3 轮 6D 位姿基座调研：FoundationPose / Gen6D / MegaPose / OnePose++
6. 本轮方法学参考（公开文献）：gSpan 频繁子图挖掘（Yan & Han 2002）；保序回归校准（Niculescu-Mizil & Caruana 2005）；ICP 协方差传播（标准误差分析）；CVaR（Rockafellar & Uryasev 2000）
<!-- ARTIFACT:END -->