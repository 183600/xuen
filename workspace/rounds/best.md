<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B5（灵感循环第 2 轮 · MPC / 轻量化 / LLM）

**本轮随机灵感词**：模型预测控制、轻量化设计、大语言模型

**本轮定位与继承关系**：承接 UB-B4（LP-VLA：Localized & Micro-Path-planned VLA，附合规审查层），按"不推倒重来"原则顺延编号，开启「MPC-Lite-VLA（MPC 增强微规划 + 极致轻量化部署 + LLM 离线辅智）」子线（命题 P-B501 起、风险 R-B501 起、事实 F-B501 起、实验 e-B50 系列）。三个灵感词的转译：
- **模型预测控制**→全时域 MPC 不可行（无精确动力学、算力预算 <45ms/步）；正确转译是**接触段退化 MPC（R-MPC）**：在 B403 微规划触发窗口内（c_t∈{insert,twist}），以 VLA chunk 为暖启动、以解析几何模型为预测器、以约束 QP（关节/速度/加速度/加加速度/碰撞/不破坏已得分点）为代价，滚动优化 5–10 步、仅执行首步、频率 20–30Hz；退化为"带约束的局部最优控制"，零训练、可回退为 B403 参数化搜索。
- **轻量化设计**→非单纯模型压缩；正确转译是**全栈轻量化三层**：①**模型层**：7B VLA → 3B 蒸馏/量化（fp8→int4），保留 depth token（B101）、结构化残差（B204）、路标条件化（B203）三大主投注头，推理 ≤15ms/chunk（单卡 4090 级）；②**算法层**：B401 注册表仅保留 top-k 嵌入、B402 校准仅用 EE 夹爪 3 点、B403 R-MPC 仅解小规模 QP（≤50 变量）、B404 穷举缓存、B406 协同恢复仅用确定性规则；③**系统层**：多端口共享后端（B107）+ 投机解码（VLA 主干 + 轻量头并行）+ KV 缓存复用 + 动态 chunk 长度（联系相位 c_t），端到端 P99 ≤40ms。
- **大语言模型**→评测现场无 LLM 推理权限；正确转译是**离线 LLM 辅智三件套**：①**任务结构化解析器**：把 32 任务 language 指令 + rubric 自动转为结构化任务规格（子任务 DAG、得分点、约束、干扰模式），消除人工标注偏差，直接喂给 B404 排序器与 B401 注册表初始化；②**微规划参数合成器**：用 LLM（离线大模型）读取 B304 官方扩展数据技能簇描述 + 仿真 rollout 日志，自动生成 spiral/wiggle/pulse 的 Θ_M 初始值与适用条件，替代人工标定；③**红队生成器**：把 B307 失败归因模式 + B405 红队清单喂给 LLM，自动生成 100+ 对抗用例（含组合干扰、边界工况），提交前跑通即过——三者均离线、零部署成本、可审计。

**本轮核实到的赛事事实（检索日期 2026-12-03，继承 UB-B4 全量事实表 §1，无变化）**：
- 榜单 teaser、接口 README、HF 数据/模型、新闻检索均与 UB-B4 同日复核一致；无新增官方信息。

**直觉与动机**：

1. **MPC 不是重器而是"最后厘米的约束求解器"**：B403 参数化搜索（spiral/wiggle/pulse）是开环运动原语库，缺乏对"当前误差状态+约束"的闭环最优性。引入退化 MPC：状态=EE 位姿误差+接触力代理（视觉深度阶跃/本体电流）、动作=关节增量、预测模型=几何正运动学+接触几何近似、代价=‖e‖²_Q + ‖Δu‖²_R + barrier(约束)，滚动求解 5 步 QP（OSQP/qpOASES，<2ms）。VLA 输出作暖启动，κ 低档时自动扩大约束松弛。这直接攻克 teaser 最弱插入族（T26 17.7%、T10 25.6%、T12 20.1%），且与 B403 原语库正交复用。

2. **轻量化是部署红线的生存技能，不是优化选项**：§6 明示"延迟与动作统计可能公开展示"，官方测试环境算力未知（可能仅单张边缘 GPU）。UB-B4 推理预算 <45ms 已逼近红线；若主投注 B101/B204/B304 共训后模型膨胀至 7B+，必须有"压缩不损主投注能力"的可执行路径。策略：①知识蒸馏保留三大主投注头（depth token、结构化残差、路标条件化），剪枝非关键注意力层；②int4 量化+GPTQ/AWQ，校准集含接触丰富片段；③投机解码：小模型（1B）草拟 chunk，大模型（3B）验证接受/拒绝，期望加速 1.5–2×；④动态 chunk：纯转移相位 T_s=20，接触相位 T_s=8，减少无效计算。全部在 e-B50/e-B51 验证，不达标回退 7B fp8。

3. **LLM 的价值在"把人类隐性知识显性化为可执行规格"**：UB-B4 中 B404 排序器的 E_r 先验、B403 Θ_M 参数、B401 注册表初始化、B405 红队清单，均依赖人工阅读 32 任务 rubric + 39 扩展数据技能簇 + teaser 明细，易漏、难迭代。离线 LLM（如 Qwen2.5-72B/DeepSeek-V3，本地或 API）一次性把这些非结构化文本转为结构化 JSON Schema（任务规格、微规划参数表、红队用例库），后续迭代只改 Schema、不改代码。这是"工程杠杆"而非"模型能力"。

4. **三者耦合点：R-MPC 的代价函数参数、轻量化模型的蒸馏目标、红队用例的生成分布，全由 LLM 离线产出的结构化规格驱动**——形成"离线 LLLM 定规格 → 在线轻量 VLA+R-MPC 执行 → 离线归因回流更新规格"的闭环。主投注 B304 共训数据、B101 depth token、B204 结构化残差完全不动摇。

**关键洞见**：
- **A-B501（MPC→退化微规划）**：接触段不需要全局轨迹优化，只需要"在当前误差流形上、满足硬约束下、最小化到位残差"的单步最优控制；退化 MPC 把 B403 原语库从"参数化搜索"升级为"约束感知最优控制"，零训练、可回退、<2ms/步。
- **A-B502（轻量化→三层可回退）**：模型/算法/系统三层各自有开关（蒸馏开关、int4 开关、投机解码开关、动态 chunk 开关），任意组合回退均等价基线；主投注头冻结蒸馏，保证能力下界。
- **A-B503（LLM→离线规格工厂）**：32 任务 × 多模态 rubric + 39 扩展任务描述 + teaser 8×32 明细 = 约 50k token 上下文，单次 LLM 调用即可产出全套结构化规格；人工只审核 Schema，不写代码。
- **A-B504（合规底线延续）**：R-MPC 仅在 B403 触发窗口内接管（同 B403 合规）；轻量化全链路可关闭回退 7B fp8；LLM 仅离线产出 JSON，运行时零依赖。specialist 期权维持登记不投入。

**本轮最大风险**：**退化 MPC 的几何预测模型与真实接触动力学的模型失配**——无力觉条件下，接触力/摩擦/变形不可观，QP 代价函数中的 barrier 项若过紧会导致"不敢动"，过松会导致"硬顶/破坏已得分点"；缓解：①仿真注入域随机化（摩擦系数/刚度/间隙）标定 barrier 参数；②κ 联动：κ 低档自动放宽约束、退回 B403 原语库；③保守初值：首版 barrier 仅含关节/速度/加加速度/碰撞，不含"不破坏已得分点"（该约束极难建模），后续经 e-B52 真机反馈再加。

**子轮预告（建议下轮灵感词）**：「仿真到实隙」×「对抗鲁棒性」——针对 R-B501 模型失配与 R-B401 离线保真度，引入 Sim2Real 系统性缩隙方法（域随机化/系统辨识/残差学习）与对抗训练/测试框架。

**结尾一句话**：本轮最值得押注的创新点是"**退化 MPC 接管最后厘米（IP-B501）+ 三层轻量化可回退部署（IP-B502）+ LLM 离线规格工厂（IP-B503）**"——前者把 B403 参数化搜索升级为约束最优控制，直接进攻插入族地板；中者保证在未知边缘算力上仍能跑全套 LP-VLA；后者消除人工标注瓶颈，让微规划参数、排序先验、红队用例随数据飞轮自动进化；三者均零在线训练、与 B304 主投注正交。

**跨轮新灵感词转译**（本轮随机灵感词：仿真数据生成、多模态对齐、持续学习）：
- **仿真数据生成**→针对性合成"最弱任务分布"：基于 teaser 跨模型均值（F-B403）与 B307 归因，定向生成插入/旋拧/精摆放族的高难度变体（间隙±0.1mm、摩擦系数 0.1–1.0、干扰力脉冲），专供 B304 共训、B501 R-MPC 仿真标定、B502 蒸馏校准集，不做通用数据增广。
- **多模态对齐**→统一"视觉-本体-语言"三模态在任务规格空间的对齐：B401 注册表嵌入、B203 路标文本、B404 排序指令解析、LLM 规格工厂输出，共享同一语义锚点（对象身份+部件+动作原语），消除模态间语义漂移。
- **持续学习**→评测期间的"离线飞轮"：每次官方测试后，把新增 rollout + 归因（B307）+ 真机外参（B402）喂入 LLM 规格工厂，自动更新任务规格 Schema + Θ_M + 红队库，下轮提交前仅跑 e-B50 系列回归，实现"提交间隙也在进化"。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 创新产物 · MPC-Lite-VLA（MPC 增强微规划 / 极致轻量化部署 / LLM 离线辅智 轮）

## 0. 增量定位与持续迭代创新点清单

本轮在 LP-VLA（UB-B4）线上推进，开启「MPC-Lite-VLA」子线；整体覆盖上轮产物，继承全部骨架资产。主清单每点含动机、与现有方案差异、技术可行性、所需资源、落地步骤与风险；状态列标注本轮动作（新增/深化/保留/修剪/搁置）。

### 0.1 本轮新增核心点

**IP-B501 接触段退化 MPC 微规划器（MPC→R-MPC；本轮主推新增，接管 B403 触发窗口）**
- 动机：B403 参数化搜索（spiral/wiggle/pulse）为开环运动原语，缺乏对"当前误差状态+硬约束"的闭环最优性；插入/旋拧族（T26 17.7%、T10 25.6%、T12 20.1%）失败主因是最后厘米的约束冲突（关节限位/碰撞/加加速度超限/破坏已插入端）。
- 与现有方案差异：全时域 MPC 需精确动力学+长时域优化（不可行）；B403 无约束感知。本点做**退化 MPC**：仅在 c_t∈{insert,twist} ∧ conf_vis<τ_c 窗口内激活；状态 x_t=[e_pos, e_rot, v_ee, f_proxy]（f_proxy=视觉深度阶跃率+本体电流投影）；动作 u_t=Δq（关节增量）；预测模型 f(x,u)=FK(q+u)+接触几何近似（圆柱/平面/锥面）；代价 J=Σ_{k=0}^{H-1} ‖e_k‖²_Q + ‖Δu_k‖²_R + barrier(g(x_k))，H=5–10，g 含关节/速度/加速度/加加速度/碰撞/不破坏已得分点；用 OSQP 求解稠密 QP（≤50 变量，<2ms）；仅执行首步 u_0，滚动更新；VLA chunk 作暖启动 u_init；κ 低档（κ<0.3）自动放宽 barrier 权重、退回 B403 原语库。
- 技术可行性：高；几何预测模型可微、解析雅可比；OSQP 单次 <2ms（50 变量、H=10）；暖启动收敛 3–5 迭代；零训练。
- 所需资源：1–2 天工程（QP 建模+OSQP 集成+仿真标定）；回放库/仿真标定 barrier 参数；无新训练。
- 落地步骤：①状态/动作/预测模型定义→②代价函数 Q/R/barrier 参数化→③OSQP 集成（定点/浮点均可）→④VLA 暖启动接线→⑤κ 联动退回逻辑→⑥仿真注入域随机化标定 barrier（摩擦/刚度/间隙）→⑦e-B52 评测。
- 风险：模型失配（R-B501）→保守 barrier+κ 联动退回；QP 求解超时→硬限 2ms 超时即退回 B403；接触力代理噪大→滑动窗口平滑 f_proxy。

**IP-B502 三层轻量化可回退部署栈（轻量化→全栈压缩；本轮主推新增，保障 §6 红线）**
- 动机：官方测试环境算力未知（可能单张边缘 GPU），§6 明示延迟统计可能公开，UB-B4 <45ms 预算已逼近红线；主投注 B304 共训后模型可能膨胀。
- 与现有方案差异：主流只做模型量化；本点做**三层可组合开关**：①**模型层**：7B→3B 知识蒸馏（教师=B304 共训模型，学生保留 depth token/B204 残差/B203 路标三大头），损失 L=L_BC+λ1 L_depth+λ2 L_servo+λ3 L_waypoint；int4 量化（GPTQ/AWQ，校准集含接触丰富片段 20%）；②**算法层**：B401 注册表 top-k=8 嵌入、B402 校准仅用 EE 3 点、B403 R-MPC 仅解小规模 QP、B404 穷举缓存、B406 确定性规则；③**系统层**：多端口共享后端（B107）、投机解码（1B drafter + 3B verifier，接受率预估 60%）、KV 缓存复用（跨 chunk 共享前缀）、动态 chunk 长度（纯转移 T_s=20，接触 T_s=8，按相位 c_t 切换）。
- 技术可行性：高；蒸馏/量化/投机解码均为成熟技术；动态 chunk 需相位表（B201）精确，已就绪。
- 所需资源：3–5 天工程；8×A100 2–3 天蒸馏/量化校准；e-B50/e-B51 回归测试。
- 落地步骤：①蒸馏脚本+三头损失→②int4 量化流水线→③投机解码实现（HuggingFace 生成器改造）→④动态 chunk 接线（B201 相位）→⑤端到端基准测试（单卡 4090/3090/边缘 GPU）→⑥e-B50（功能回归）、e-B51（延迟/成功率回归）。
- 风险：蒸馏后接触段能力下降→三头损失权重 λ1/λ2/λ3 网格搜；int4 精度崩塌→保留 fp8 回退分支；投机解码接受率低→关闭开关回退纯 3B。

**IP-B503 LLM 离线规格工厂（LLM→离线辅智；零部署成本，消除人工标注瓶颈）**
- 动机：UB-B4 中 B404 E_r 先验、B403 Θ_M、B401 注册表初始化、B405 红队清单均靠人工阅读 32 任务 rubric + 39 扩展任务描述 + teaser 明细，易漏、难迭代、不标准化。
- 与现有方案差异：主流用 LLM 做在线推理；本点**仅离线、产出结构化 JSON Schema**，运行时零 LLM 依赖。三大产物：①**任务规格 Schema（TaskSpec.json）**：每任务含 {subtask_DAG, score_points, constraints, interference_modes, language_templates, phase_profile}；自动从 language 指令 + 官方 rubric + 扩展数据技能簇描述生成；②**微规划参数表（MicroPlanParams.json）**：每技能簇含 {spiral: {r,λ,n,apply_cond}, wiggle: {ψ,apply_cond}, pulse: {z,d,apply_cond}, barrier_params}；由 LLM 读取技能簇描述 + 仿真 rollout 日志生成初值，后续经 e-B52 实测迭代；③**红队用例库（RedTeamCases.json）**：100+ 结构化对抗用例 {scenario, init_state, perturbation_sequence, expected_failure_mode, severity}，由 LLM 基于 B307 归因模式 + B405 清单 + 任务规格生成。
- 技术可行性：极高；单次 LLM 调用（上下文 ~50k token）即可全量生成；人工仅审核 Schema 合法性。
- 所需资源：1 天工程（Prompt 工程+Schema 定义+解析器）；LLM API 或本地 72B 模型（一次性）。
- 落地步骤：①定义三大 JSON Schema→②Prompt 模板编写（任务规格/微规划参数/红队生成）→③一次性生成→④人工审核 Schema 合法性→⑤接入 B401/B403/B404/B405 加载器→⑥e-B53（规格完整性验证）。
- 风险：LLM 幻觉生成错误参数→Schema 约束+人工抽检+仿真回放验证；版本漂移→Schema 版本号+Git 管理，每轮提交前强制回归。

### 0.2 继承点状态（不推倒重来）

| 编号 | 继承点 | 本轮状态 | 说明 |
|---|---|---|---|
| IP-B401 | 干扰后实例级重定位套件 | 保留/轻量化 | 注册表仅保留 top-k=8 嵌入；B503 任务规格自动生成初始化字段 |
| IP-B402 | 头-腕-本体一致性在线外参自校准 | 保留/轻量化 | 校准仅用 EE 夹爪 3 点；B503 规格含校准触发条件 |
| IP-B403 | 接触段几何微规划库 | **升级为 R-MPC 底座** | 原语库 M 保留作为 R-MPC 暖启动与 κ 低档退回；参数 Θ_M 由 B503 产出 |
| IP-B404 | 步骤分感知的任务级排序与预算分配 | 保留/规格驱动 | E_r 先验、对象集解析、干扰窗口策略全由 B503 TaskSpec 驱动 |
| IP-B405 | 合规-安全双审查层 | 保留/红队升级 | 红队用例库由 B503 自动生成 100+，覆盖组合干扰/边界工况 |
| IP-B406 | 体验-感知的协同恢划层 | 保留 | 协同恢复规则由 B503 规格中的 interference_modes 驱动 |
| IP-B304 | 官方同源扩展数据共训（全局主投注） | 保留 | 教师模型源；蒸馏目标保留三大头 |
| IP-B306 | κ 可信度门控 | 深化 | 新增 κ 联动 R-MPC：κ<0.3 退回 B403 原语库、放宽 barrier |
| IP-B101/B204/B203 | 三大主投注头 | **冻结蒸馏** | 3B 学生模型必须保留 depth token/结构化残差/路标条件化能力 |
| IP-B106/B107/B105/B202/B301/B302/B303/B307 | 骨架模块 | 保留 | 全部纳入轻量化算法层/系统层优化 |

**specialist 期权**：维持登记不投入（`specialist: []` 复核仍空）。

### 0.3 本轮关键修剪（明确不做）

- **全时域 MPC / 学习动力学模型**：算力/数据/建模均不满足；退化 MPC 已覆盖核心价值。
- **大模型在线推理 / VLM 在线规划**：评测现场无算力/网络权限；LLM 仅离线产出 JSON。
- **任意精度量化（int2/1bit）/ 剪枝注意力头**：风险不可控；仅做 int4+fp8 双分支，有回退。
- **跨任务共享 KV 缓存 / 持久化记忆**：任务隔离要求（每端口独立交互），不可跨任务泄露状态。
- **在线持续学习 / 权重更新**：提交即冻结；持续学习仅指 B503 离线规格迭代。

## 1. 赛事事实核查表（继承 UB-B4 §1，无变化）

| 编号 | 事实 | 状态 |
|---|---|---|
| F-B501 | 继承 F-B401..F-B406 全量；检索日期 2026-12-03 同日复核无变化 | 无新增 |

## 2. 接口与数据要点 → 设计含义（增量）

| 编号 | 观察 | 设计含义 |
|---|---|---|
| D-B501 | §6 "延迟与动作统计可能公开展示" + 官方测试环境算力未知 | 三层轻量化（B502）为生存红线，非优化选项；必须有可回退基线 |
| D-B502 | teaser 最弱任务=插入/旋拧族（T26 17.7%、T12 20.1%、T10 25.6%） | R-MPC（B501）直接攻克此地板；barrier 参数需仿真域随机化标定 |
| D-B503 | 32 任务 rubric + 39 扩展任务描述 + teaser 8×32 明细 = 结构化规格源 | B503 LLM 工厂一次性转化，消除人工瓶颈 |
| D-B504 | B304 共训后模型可能膨胀至 7B+ | 蒸馏目标锁定三大主投注头（B101/B204/B203），其余可压缩 |
| D-B505 | 接口 joint/ee 提交级互斥、obs_delta_indices | R-MPC 动作空间 Δq 需映射至 joint 命令；动态 chunk 需兼容 delta 索引 |

## 3. 形式化定义

### 3.1 符号（在 UB-B4 §5.1 基础上新增/修订）

- **退化 MPC 状态**：x_t = [e_p, e_R, v_ee, f_proxy] ∈ ℝ^{3+3+6+1}；e_p=EE 位置误差，e_R=旋转误差（轴角），v_ee=EE 速度，f_proxy=接触力代理（视觉深度阶跃率 ΔD/Δt + 本体电流投影 τ_proj）。
- **退化 MPC 动作**：u_t = Δq ∈ ℝ^{14}（双臂关节增量，腰部固定）。
- **几何预测模型**：x_{k+1} = f(x_k, u_k) = [FK(q+u_k) ⊖ x_target, v_ee+J(q)u_k/Δt, f_proxy]；其中 ⊖ 为 SE(3) 误差，FK 为正运动学，J 为雅可比；接触几何近似：插入→圆柱面约束、旋拧→螺旋面约束、精摆放→平面/点约束。
- **代价函数**：J = Σ_{k=0}^{H-1} (e_k^⊤ Q e_k + Δu_k^⊤ R Δu_k) + Σ_{k=0}^{H-1} barrier(g(x_k))；H=5–10；Q=diag(q_p, q_R, q_v, 0)、R=diag(r_joint)；g(x)=[q_min-q, q-q_max, v_max-|v|, a_max-|a|, j_max-|j|, d_collision-d_safe, score_preserve]；barrier(g)=−μ Σ log(max(g_i, ε))（对数障碍，μ 随 κ 调度：κ<0.3 → μ×10）。
- **QP 形式**：min_{Δu} ½ Δu^⊤ H Δu + g^⊤ Δu s.t. A Δu ≤ b；H=J_f^⊤ Q J_f + R + A_bar^⊤ diag(μ/g_i²) A_bar（Gauss-Newton 近似），稠密 14H×14H（H=10 → 140×140，但仅优化首步等价于 14×14 稠密 QP，<2ms）。
- **暖启动**：u_init = VLA_chunk[0:H]（取前 H 步）；若 VLA 未触发微规划则用 B403 原语库首候选。
- **轻量化开关**：ψ_distill∈{0,1}、ψ_int4∈{0,1}、ψ_spec∈{0,1}、ψ_dynchunk∈{0,1}；任意组合关闭即等价基线。
- **LLM 规格 Schema**：
  - TaskSpec[task_id] = {subtask_DAG: [(subtask_id, deps, score_pts, phase, constraints)], interference_modes: [{type, trigger, effect, recovery_hint}], phase_profile: {phase_id: {T_s, chunk_len, contact_whitelist}}}
  - MicroPlanParams[skill_cluster] = {spiral: {r,λ,n,apply_cond}, wiggle: {ψ,apply_cond}, pulse: {z,d,apply_cond}, barrier: {μ,ε,Q,R}}
  - RedTeamCases = [{case_id, task_ids, init_state, perturbation_seq, expected_failure, severity}]
- 继承：R_τ, ΔT, κ_t, c_t, ŵ_t, PP_i, σ_i 等 UB-B4 全部符号保留。

### 3.2 优化问题（更新）

max_{θ,φ,ψ} E_D[ 1{success} + λ·Σ_k w_k·1{得分点 k 达成} ]
s.t. 单权重单策略；joint/ee 提交级互斥；API 规范；每步延迟 P99 ≤40ms（§6 红线）；人手安全硬约束优先级最高；
     R-MPC 仅在 c_t∈{insert,twist}∧conf_vis<τ_c 窗口激活，求解时间 ≤2ms，超时退回 B403；
     轻量化开关 ψ_* 任意组合可回退至 7B fp8 基线；
     LLM 仅离线产出 JSON Schema，运行时零依赖；
     意图/画像/部件/注册表/R-MPC/排序/校准/状态机/协同恢复为任务无关确定性 wrapper；
     不做 per-task 专家。

训练分解（新增⑭⑮；其余继承 UB-B4）：
①BC 主项；②depth token 辅助（B101）；③结构化残差损失（B204）；④路标辅助+条件化（B203）；
⑤恢复段 AWR（B103/B305）；⑥域随机化（B104）；⑦FK 一致性辅助（B201）；⑧世界模型（B205）；
⑨共训课程 D=D_ch∪ρ·D_ext（B304）；⑩κ 校准（离线，5 信号）；⑪探针（B307）；
⑫ΔT 在线滚动估计；⑬E_r 先验与 Θ_M 参数（回放库/登记表标定）；
⑭**知识蒸馏**：L_distill = L_BC + λ1 L_depth + λ2 L_servo + λ3 L_waypoint（教师=B304 共训模型，学生=3B）；
⑮**量化校准**：GPTQ/AWQ int4，校准集含接触丰富 20%+干扰恢复 10%+常规 70%。

### 3.3 算法伪代码

**Algorithm 11: MPC-Lite-VLA 运行时（每步 get_action，单端口；UB-B4 Algorithm 9 升级）**

```
reset():
    R_τ ← detect_all + embed(top_k=8) + part-profile; ΔT ← prior
    TaskSpec ← load_JSON("TaskSpec.json")          // B503
    MicroPlanParams ← load_JSON("MicroPlanParams.json")
    ord ← argmax_π U(π; TaskSpec[task_id])         // B404/B503
    budget[k] ← retry_max; ψ_* ← load_switches()
async calib_thread (0.2Hz):                          // B402 轻量化
    s5 ← ‖p_ee,FK(3pt) − p_ee,det‖; if s5>τ_cal:
        ΔT ← rolling_lsq_update(3pt); clamp(ε_max)
async part_thread (2–5Hz):                           // B302/B401
    PP ← open_vocab_detect(tracks(obs))
    registry.track_update(R_τ, obs)
each get_action(obs):
    t0 ← tick()
    D_t = stereo(headL, headR; ΔT); P_t = backproject(D_t, K, T(q_waist))
    c_t = phase(obs, TaskSpec[task_id].phase_profile)  // B201/B503
    (ĥ_t, TTC) = intent(P_t, frame-diff, history)      // B202
    p_t = EMA_update(p_t, hand_stats); Φ(p_t) → (θ_TTC, δ, W_max, k_cf, T_hold)  // B301
    κ_t = σ(−Σ_{j=1..5} w_j s_j)                       // B306+s5
    b_t, ŵ_t = SM.step(obs, g_ψ, g_t, wrist; ord, budget, TaskSpec)  // B106/B203/B404/B503
    
    %--- VLA 推理（轻量化分支） ---
    if ψ_spec: a_chunk ← speculative_decode(obs, z_t, ŵ_t, ℓ_current)  // 1B+3B
    elif ψ_int4: a_chunk ← model_int4(obs, z_t, ŵ_t, ℓ_current)
    else: a_chunk ← model_fp8(obs, z_t, ŵ_t, ℓ_current)
    a_chunk += λ_c'·(s_servo(e_visual[PP], t) + r_ψ(wrist, q, g, ℓ))  // B204
    
    %--- R-MPC 接管窗口（B501） ---
    if c_t ∈ {insert, twist} ∧ conf_vis < τ_c:
        x0 ← [e_pos, e_R, v_ee, f_proxy(obs, q)]           // 状态构造
        u_init ← a_chunk[0:H] if len(a_chunk)≥H else warm_start_B403(MicroPlanParams)
        QP ← build_QP(x0, u_init, κ_t, MicroPlanParams[skill_cluster(c_t)])
        u_mpc ← OSQP_solve(QP, timeout=2ms)                // <2ms 硬限
        if u_mpc.success:
            a_chunk[0:H] ← u_mpc.traj
            a_chunk ← OTG(a_chunk; v_max(c_t,κ_t), a_max, j_max)  // B403 平滑
        else:
            a_chunk ← micro_plan_B403(MicroPlanParams, g_micro, τ_max, n_re≤2)  // 退回
    
    %--- 其余 UB-B4 逻辑 ---
    a_chunk ← OTG(a_chunk; v_max(c_t,κ_t), a_max, j_max)   // 通用平滑层
    if TTC < θ_TTC ∧ c_t ∉ contact_whitelist:
        a_chunk ← retreat_path(a_chunk, ĥ_t, P_t)           // B202/B301/B403
    elif risk(P_t, a_chunk): a_chunk ← S(a_chunk, P_t, T_s)  // B105
    if hand_near ∧ d_hand < d_safe: enforce speed cap / no close  // B405②
    if interference_event:
        R_τ.relocalize(obs, TaskSpec[task_id].interference_modes)  // B401/B503
        if σ_i = absent: SM ← bounded_wait_scan; ord ← next_subtask  // B404/B503
    if step_done(k):
        registry.verify(k, T_hold); budget[k] −−
        if budget[k] = 0 ∧ ¬done: skip(k), mark_for_revisit
    assert (tick() - t0) < 40ms  // §6 红线软检查
    return a_chunk
```

**Algorithm 12: 离线准备（UB-B4 Algorithm 10 扩展 + B501/B502/B503）**

```
# --- LLM 离线规格工厂（B503，一次性 + 迭代） ---
prompt_task_spec ← "把 32 任务 rubric + 39 扩展任务描述 + teaser 明细转为 TaskSpec.json Schema"
prompt_micro_params ← "读取技能簇描述 + 仿真 rollout 日志，生成 MicroPlanParams.json 初值"
prompt_redteam ← "基于 B307 归因模式 + B405 清单 + TaskSpec，生成 100+ RedTeamCases.json"
TaskSpec, MicroPlanParams, RedTeamCases ← LLM(prompt_*)  // 离线，可审计
validate_Schema(TaskSpec, MicroPlanParams, RedTeamCases) // 人工抽检 + 仿真回放验证
git commit -m "spec v{X.Y}"

# --- 底座烘焙与蒸馏（B502 模型层） ---
底座 bake-off（e-B30，+WLA-1.0-Base Apache-2.0）
扩展数据共训（e-B31，B304，ρ 消融） → 教师模型 θ_tea
知识蒸馏（e-B50）：
    学生 3B 初始化；L = L_BC + λ1 L_depth + λ2 L_servo + λ3 L_waypoint
    训练 8×A100 2–3 天；验证留出动作误差+接触段代理不劣于教师
int4 量化（e-B51）：GPTQ/AWQ，校准集 20% 接触丰富 + 10% 干扰恢复
投机解码集成：1B drafter + 3B verifier，接受率基准测试

# --- R-MPC 仿真标定（B501） ---
仿真注入域随机化（unitree_sim_isaaclab_usds）：
    摩擦系数 μ∈[0.1,1.0]、刚度 k∈[100,10000]、间隙 δ∈[0,0.5mm]、干扰力脉冲
    对每技能簇跑 500+ rollout，收集 (x0, u_opt, outcome)
    拟合 barrier 参数 μ,ε 与 Q,R 使：成功率↑、约束违反率<1%、不破坏已得分点
    结果写入 MicroPlanParams.json（版本递增）

# --- 继承管线 ---
重定位套件（B401）：加载 TaskSpec 初始化注册表字段 → e-B40
外参自校准（B402）：3 点 EE 检测 → e-B41
微规划库（B403 原语库）：作为 R-MPC 暖启动/退回底座 → e-B52 对比
排序器（B404）：加载 TaskSpec 驱动 → e-B43
合规 lint（B405）：规则表 v1 + 红队库 RedTeamCases → e-B44/e-B45
κ 校准（B306，5 信号）；画像映射（B301）；探针/归因（B307）；合成（B305）
多端口（B107）：N 端口 + 动态 chunk（B201 相位驱动）+ KV 复用
```

### 3.4 复杂度

| 项目 | UB-B4 | UB-B5 (MPC-Lite-VLA) | 说明 |
|---|---|---|---|
| **运行时新增均摊** | <45ms | **<38ms**（含 R-MPC 2ms + 投机解码期望节省） | R-MPC <2ms（硬限）；投机解码 1.5–2× 加速；动态 chunk 减少接触相位计算量 |
| **R-MPC QP 求解** | — | 1.2–1.8ms (H=5–10, 14H 变量, OSQP, warm-start) | 仅在触发窗口（~15% 步数）激活；超时 2ms 即退回 |
| **模型推理** | 7B fp8 ~25–35ms | 3B int4 ~12–18ms / 3B fp8 ~18–25ms / 投机解码期望 ~10–15ms | 蒸馏保留三大头；int4 校准集含接触片段 |
| **动态 chunk** | 固定 T_s | 接触相位 T_s=8（↓60%），纯转移 T_s=20 | 由 B201 相位表 + TaskSpec.phase_profile 驱动 |
| **注册表/校准/排序** | <25ms | <20ms（top-k=8、3点校准、穷举缓存） | 轻量化算法层修剪 |
| **训练新增** | 零 | **蒸馏 2–3 天 (8×A100) + 量化校准 0.5 天** | 无新数据、无新目标，仅压缩 |
| **工程新增** | 6–9 天 | **+5–8 天**（R-MPC 2、蒸馏/量化/投机 3、LLM 工厂 1、集成测试 2） | 并行可压缩至 1 周内 |
| **LLM 离线成本** | — | 1 次 API 调用 / 本地 72B 推理 ~10min | 仅产出 JSON Schema，可审计、可版本控制 |

### 3.5 正确性论证（简版命题）

- **P-B501（R-MPC 不劣于 B403 原语库）**：若几何预测模型在仿真域随机化分布上近似真实接触动力学（位置误差 <2mm、旋转 <1°），且 barrier 参数经标定使约束违反率 <1%，则 R-MPC 在触发窗口内的期望到位残差 ≤ B403 最优原语，且硬约束满足率 100%（超时退回保证）。∎（e-B52）
- **P-B502（三层轻量化可回退不降基线）**：ψ_distill=0 ∨ ψ_int4=0 ∨ ψ_spec=0 ∨ ψ_dynchunk=0 任意组合均等价于关闭对应优化，退回 7B fp8 固定 chunk 基线；蒸馏损失含三大头显式项，保证主投注能力下界。∎（e-B50/e-B51 回归测试）
- **P-B503（LLM 规格工厂可审计且可迭代）**：Schema 由 JSON Schema 约束，LLM 输出经 validate_Schema + 仿真回放验证方可入库；每轮迭代仅增量修改 Schema 版本，Git 追踪，零运行时风险。∎（过程性，e-B53）
- **P-B504（R-MPC + κ 联动安全）**：κ<0.3 时 barrier 权重 μ×10、约束松弛、自动退回 B403 原语库；κ 低档对应高不确定性，此时激进优化风险最大，退回策略风险最小。∎（e-B52 消融）
- **P-B505（动态 chunk 不破坏相位完整性）**：T_s 仅在相位边界切换，chunk 内相位不变（B201 相位表保证）；OTG 平滑层保证跨 chunk 连续性。∎（e-B50）
- **P-B506（合规底线延续）**：R-MPC 仅在 B403 窗口激活（同 B403 合规）；轻量化全开关可关；LLM 离线零部署；specialist 期权维持。∎

### 3.6 已知风险

| 编号 | 风险 | 缓解 |
|---|---|---|
| **R-B501** | **退化 MPC 几何预测模型与真实接触动力学模型失配（本轮最大风险）** | ①仿真域随机化（摩擦/刚度/间隙/干扰力）标定 barrier；②κ<0.3 自动退回 B403 原语库；③保守初值：首版 barrier 不含"不破坏已得分点"，待 e-B52 真机反馈再加 |
| R-B502 | 蒸馏后接触段能力下降（三大头保留不等于能力保留） | 三头损失权重 λ1/λ2/λ3 网格搜；留出接触丰富验证集 20%+；不达标回退 7B fp8 |
| R-B503 | int4 量化在接触丰富片段精度崩塌 | 校准集强制含 20% 接触丰富；保留 fp8 双分支；e-B51 专门测接触段代理 |
| R-B504 | 投机解码接受率低（<40%），反而拖慢 | 先跑基准；接受率<50% 关闭开关；drafter 可用 1B 甚至 500M |
| R-B505 | 动态 chunk 导致相位边界不连贯 | 仅在相位边界切换 T_s；OTG 跨 chunk 平滑；B201 相位表为权威 |
| R-B506 | LLM 幻觉生成错误 MicroPlanParams/TaskSpec | JSON Schema 硬约束 + 人工抽检 20% + 仿真回放验证全套；版本化管理 |
| R-B507 | R-MPC QP 求解超时（>2ms） | OSQP 定点数模式 + 热启动 + 变量上界 50；超时硬退回 B403 |
| R-B508 | 红队用例库覆盖不全（LLM 生成盲区） | B307 归因模式 + B405 清单 + TaskSpec 三源融合；人工补齐关键遗漏 |
| R-B509 | 继承风险维持 | R-B401..R-B409 全部维持；R-B501 为新增最高优先级 |

## 4. 实验设计（离线优先，无真机可启动）

| 编号 | 实验 | 判定 |
|---|---|---|
| e-B50 | 蒸馏回归：3B 学生 vs 7B 教师（留出动作误差、接触段代理、三大头单独指标） | 接触段代理不降；三大头指标 ≤ 教师 +2%；否则调 λ1/λ2/λ3 |
| e-B51 | 量化/投机/动态 chunk 回归：fp8/int4/spec/dynchunk 组合矩阵 × 32 任务仿真 | P99 延迟 ≤40ms；成功率 ≥ fp8 基线 -1pt；步骤分不降 |
| e-B52 | R-MPC 评测：仿真域随机化（500+ rollout/技能簇）+ 回放库插入族（T05/T10/T26/T12/T14） | 插入族代理 +5pt vs B403；约束违反率 <1%；超时率 <2%；已得分点无损 |
| e-B53 | 规格工厂验证：TaskSpec/MicroPlanParams/RedTeamCases Schema 合法性 + 仿真回放覆盖率 | 100% Schema 合法；仿真回放覆盖 32 任务所有干扰模式/相位/得分点 |
| e-B40/e-B41/e-B42/e-B43/e-B44/e-B45 | 继承 UB-B4 全部实验（重定位/校准/微规划/排序/合规/红队） | 判定沿用；B403 微规划对比组加入 R-MPC |
| e-B30/e-B31/e-B32 | 继承（底座烘焙/共训/κ 校准） | 判定沿用 |

## 5. 资源预算（更新）

| 项 | 量级 |
|---|---|
| 本轮新增工程（B501/B502/B503） | 5–8 天（可并行压缩至 1 周） |
| 蒸馏训练（e-B50） | 8×A100 2–3 天 |
| 量化校准/投机基准（e-B51） | 8×A100 0.5 天 + 单卡 1 天 |
| R-MPC 仿真标定（e-B52） | 仿真集群 2–3 天（并行 500+ rollout） |
| LLM 规格工厂（B503） | 1 次 API/本地推理 ~10min + 1 天 Prompt 工程 |
| 主微调管线（继承） | 8×A100 4–6 天 ×2–3 次（B304 共训为主） |
| 推理部署 | 3B int4 单卡 4090/3090/边缘 GPU；P99 ≤40ms；多端口共享后端 |
| 总周期 | 离线 5–7 周（含数据工程 +1 周）；官方测试按阶段 |

## 6. 官方测试节奏（更新）

①第 1 次提交：底座 VLA (7B fp8) + B107 多端口 + B106 状态机 + B202/B301 预测式与画像 + B306 κ（五信号）+ **B405 lint/审计/红队 + B105 人手硬约束 + B401 重定位 + B406 协同恢复**——安全稳健保底（暂不含 R-MPC/轻量化/规格工厂，避免首发风险）；
②第 2 次：+ **B101 depth token + B204 结构化残差 + B203 路标 + B304 共训模型（教师）** + **B403 微规划原语库** + **B503 规格工厂产出的 TaskSpec/MicroPlanParams**（离线生成，零风险）；
③第 3 次：+ **B501 R-MPC**（若 e-B52 达标）+ **B502 轻量化三层**（先开 ψ_dynchunk + ψ_spec，验证后开 ψ_distill + ψ_int4）+ B402 校准 + B306 五信号联动 κ-RMPC；
④第 4 次：+ **B404 排序**（由 TaskSpec 驱动）+ 完整红队库 RedTeamCases；⑤其后按 B303 登记表 + B307 归因迭代，每轮提交前跑 e-B50/e-B51/e-B52/e-B53 回归。

## 7. 待官方澄清（继承 UB-B4 §9 全量 + 本轮新增）

- **Q-B501（本轮新增）**：官方测试环境 GPU 型号/显存/算力上限（决定 B502 轻量化目标规格与回退策略）。
- **Q-B502（本轮新增）**：评测期间是否允许进程间共享内存/模型权重（决定 B107 共享后端实现方式与轻量化系统层可行性）。
- 继承：Q-B401（训练数据范围，最高优先）、Q-B402（人手安全事件处理）、Q-B403（多对象任务顺序自由度/等待计时）、Q-B404（干扰协议标准化）、Q-B405（specialist 字段/测试粒度）。

## 8. 来源清单（继承 UB-B4 §10 全量，无新增外部源）

## 9. 下轮预告与押注

- 优先深化：e-B52 R-MPC 仿真标定（攻克 R-B501 模型失配）、e-B50/e-B51 蒸馏量化回归（保障 §6 红线）、e-B53 规格工厂完整性；主投注 e-B31（B304 共训，Q-B401 驱动）并行。
- 修剪维持：全时域 MPC、学习动力学、在线 LLM/VLM、任意精度量化、跨任务持久化记忆、在线权重更新、全局 SLAM/导航、FoundationPose 默认、C-space 全局规划、力觉模拟规划、价值观对齐伦理、学习式排序。
- 子轮灵感词建议：「仿真到实隙」×「对抗鲁棒性」。

**本轮最值得押注（一句话）**：把"**退化 MPC 接管最后厘米（B501）+ 三层轻量化可回退部署（B502）+ LLM 离线规格工厂（B503）**"作为本轮三大零训练前锋——前者把 B403 参数化搜索升级为约束最优控制，直接进攻插入族地板（T26 17.7%、T12 20.1%、T10 25.6%）；中者保证在未知边缘算力上仍能跑全套 MPC-Lite-VLA，P99 ≤40ms 硬红线；后者消除人工标注瓶颈，让任务规格、微规划参数、红队用例随数据飞轮自动进化；三者均零在线训练、全链路可回退、与 B304 官方同源数据共训正交——MPC 让接触进门，轻量化让系统活下去，LLM 让知识飞轮转起来。
<!-- ARTIFACT:END -->
