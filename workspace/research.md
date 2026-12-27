<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（灵感词：最优控制 / 跨任务泛化 / 力控）

> 对象：UniBot-V1 世界挑战赛（Unitree G1 双机械臂真机桌面操作）
> 检索日期：**2026-12-27**
> 核心方案：**C3-Pilot——接触阶段图（Contact-Phase Graph）+ 隐式柔顺（Implicit Compliance）+ 滚动时域动作块优化（Rolling-Horizon Chunk Optimization）**。一句话：给任意 VLA 基座加一层“懂接触、会退让、能局部重规划、保住已得分步骤”的控制器，而不是再训练一个更大的端到端模型。

**直觉驱动**：UniBot-V1 把机器人放到真机上，做 32 类桌面任务：抓杯把、插充电器、拔网线、拧瓶盖、拉拉链、叠毛巾、装耳机，任务卡按步骤给分 [S1][S5]。公开数据有 32,000 条演示、169 小时、4 路相机、30 fps [S1][S4]。表面看这是“数据够不够大、VLA 够不够强”的问题；但把接口翻到底会发现两件事：第一，**官方观测里没有力、力矩、关节电流或触觉通道**，只有图像、关节位置、末端的位姿/速度、夹爪开度、下半身状态与语言 [S3][S4]；第二，动作是按 `action_chunk_size` 返回的一整段**位置目标**（关节或 EE），执行端跑完整段才会再调用策略 [S3]。于是“力控”不能假装有六维力传感器，“最优控制”也不能假装有精确接触动力学；但两者都可以用另一种方式落地：**用指令-响应残差作为接触/受载的代理信号，把 VLA 的长动作块当作名义轨迹，只在低维局部作用域内做滚动时域修正。**

**跨任务泛化**也在这里露出真正的缺口。32 个任务的物体、背景、步骤不同，但接触阶段高度重复：自由接近 → 对准 → 闭合夹爪 → 建立保持 → 搬运 → 插入/就位或铰接/拉动 → 放置/释放；叠毛巾、整理文具等任务还会循环这些阶段 [S5]。因此跨任务迁移不应该只靠“把 32 个任务的数据混在一起训练”，而应该显式共享一个**接触阶段语法**，让每个任务只是阶段图上的一条（可带环的）路径，让力代理、相位转移、柔顺约束在任务之间复用。最后，任务按步骤计分、且 human 扰动会移动/拿走物体 [S5]，意味着**局部失败不应该把已得分步骤一起清空**：需要一个阶段进度账本与局部恢复器。

**与公开方案的差异**：
- MolmoAct 2 的动作专家一次规划 10–30 步并执行完整 batch，batch 中不重新推理，作者明确指出机器人无法在中途对意外碰撞作出调整 [S6]。C3-Pilot 不替换其骨干，而是在其外增加接触代理、动作块编辑与短前缀执行；基础模型可以换成 WALL-OSS-0.5、Spirit-v1.5 或世界动作模型 [S7][S8][S10]。
- 公开 VLA 强在语义泛化/预训练迁移：WALL-OSS-0.5 是 4B 模型，微调后 15 个真机任务平均进度 60.5% [S7]；DreamZero 以 14B 世界动作模型实现 7 Hz 实时闭环，并报告新任务/新环境泛化提升 [S8]。它们回答“模型能力”，C3-Pilot 回答“在 UniBot 的接触接口、固定动作块、无测力通道、步骤计分下，如何把模型能力变成可恢复的闭环执行”。
- 已公开的 UniBot 参赛项目 found34/Muscle Memory 给了最直接的警示：旧版是 800,513 参数、只用本体感知+语言、覆盖 17/32 任务的策略；升级为 32-task Brain Router 后，审计仍发现 10 个任务从未发出 close 命令、3 个任务 0 次 verified hold、6 个任务宽度标定不匹配，且不少 phase 是轨迹百分位或盲计时器切分而非真实接触事件；T06 真机现场最好 100/100、常见 60/100 [S9]。这说明“阶段”和“接触”如果没有被显式观测、校准和恢复，VLA 再强也会在抓取/释放/插入的边界上失分。

**问题归纳**：
1. **力不可见**：官方观测与公开数据均无 force/torque/current 通道 [S3][S4]；“夹紧一点、别压坏、插不动就退”必须从指令与实际响应的差异中估计。
2. **动作块开环**：`action_chunk_size` 固定、执行完整段才回调 [S3]；而接触状态在块内就可能切换（闭合→接触→滑移→就位），基座模型却按名义轨迹一路执行 [S6]。
3. **相位不是时间分段**：found34 的审计直接暴露了按轨迹百分位切 phase、盲计时器和夹爪宽度标定失配 [S9]；阶段应由接触事件、夹爪状态和目标进度定义。
4. **接触失败是步骤分的核心流失点**：32 个任务里大量得分点直接是抓取、插入、拧动、拉链、放置 [S5]；一次空抓或滑移会丢掉当前及后续步骤，甚至破坏已完成步骤。
5. **跨任务共享不足**：任务卡不同但接触原语重复 [S5]；per-task 状态机或 per-task engram 可解释但难扩展、阈值还容易错位 [S9]。
6. **泛化轴不是只有“物体换色”**：任务卡已显式给出未见物体、位置移动、人为拿走/翻开/移动等扰动字段 [S5]；纯轨迹模仿遇到扰动时缺少“意外接触/目标消失→重新规划”的机制。
7. **评测约束**：只有语言，没有显式任务 ID [S3]；多机器人多端口需状态隔离，推理延迟及稳定性会影响结果可信度 [S3]。
8. **榜单独占信息不可用**：官网排行榜目前仍显示“即将发布 Coming Soon”，页面脚本注释说明遮罩后的榜单是随机生成的占位展示 [S2]；因此本轮不把搜索快照里的具体领跑分数（包括“榜首不到 30%”）当作已核验事实，也不针对某个分数做逆向拟合。

---

## 解法总览：C3-Pilot 的六个部件

- **I1 CPG（Contact-Phase Graph，跨任务接触阶段图）**：8 个共享阶段节点 + 有向边；每个任务是从任务卡和语言检索出的阶段路径，可含环；阶段节点共享接触先验、受限轴、安全步长和恢复动作。
- **I2 ICE（Implicit Contact Estimator，隐式接触估计器）**：从夹爪指令-开度差、EE 指令-实测残差、速度骤降、视觉相对运动估计接触概率、接触代理方向、滑移概率与不确定性；输出的是**归一化力代理**，不是牛顿。
- **I3 CAS（Compliance Action Shield，柔顺动作护盾）**：把 VLA 的名义位置目标投影到阶段相关的柔顺可行集：接触轴“让位/后退”，非约束方向小步搜索；夹爪在接触后冻结闭合、滑移时有限增量补夹；不确定时回退为保持/回撤。
- **I4 RH-CPO（Rolling-Horizon Chunk Policy Optimization，滚动时域动作块优化）**：在基座 VLA 的长期动作块周围生成少量低维编辑（缩放、横向搜索、姿态微调、夹爪时序），用轻量阶段/接触/进度预测器评估有限时域代价，只执行固定 `action_chunk_size` 的短前缀，并滚动重规划。
- **I5 PLL（Progress Ledger & Local Recovery，阶段进度账本与局部恢复）**：把任务卡的评分步骤作为里程碑；视觉/本体证据确认后锁定，遇到空抓、滑移、卡住、物体被移动/拿走时只在当前阶段局部回滚，并尽量保留已完成步骤。
- **I6 PGT（Phase-Grammar Transfer，阶段语法迁移）**：把 CPG 作为跨任务归纳偏置：共享相位编码器/接触头/预测器，任务只提供阶段路径；评测时从语言检索路径而非依赖任务 ID，并用 leave-one-task/object-out 检查泛化。

### I1 CPG：用“接触阶段”而不是“任务模板”组织 32 项任务

- **动机**：抓取、插入、铰接、放置等接触原语跨任务复用 [S5]；per-task 相位模板难以共享，且 found34 的审计已经显示手工/百分位 phase 会错位 [S9]。先有正确的阶段，才谈得上在该阶段做力代理与恢复。
- **与现有方案差异**：不是 32 个独立策略/独立 engram，也不是一个无结构的端到端黑盒；任务 = 阶段图上的路径，阶段节点共享动力学预测器与柔顺规则；图允许循环（如叠毛巾多次对折、整理文具多个物体）。
- **做法**：节点集合
  `{FREE_REACH, PRE_CONTACT, GRASP, HOLD_CARRY, INSERT_SEAT, ARTICULATE, PLACE_RELEASE, RECOVER}`。
  每个节点 $z$ 定义：期望接触水平 $c_z^\star$、动作坐标系/受限轴 $F_z$、最大步长与柔顺增益 $\alpha_z$、允许的下一阶段集合 $\mathcal N(z)$、可验证里程碑 $m_z$。阶段后验由观测编码器输出 logits，再与接触事件、上一时刻先验做带滞回的滤波：
  $$b_t(z)\propto p(o_t\mid z)\,\big[\gamma\,b_{t-1}(z)+(1-\gamma)\sum_{z'\in\mathcal N^{-1}(z)}b_{t-1}(z')P(z\mid z')\big].$$
  转移受守卫条件约束：例如 `GRASP -> HOLD_CARRY` 需要“接触概率高 + 夹爪闭合停止 + 物体随末端位移”；`INSERT_SEAT -> PLACE_RELEASE` 需要“轴向推进停止 + 目标/视觉证据确认就位”。阶段不是硬编码不可违背的脚本：当接触 surprise 高时进入 `RECOVER`，再回到允许阶段。
- **可行性/资源**：无需新传感器；32 个任务卡和演示已经给出评分步骤 [S1][S5]。离线用夹爪闭合起止、EE 速度/位置变化、物体运动与任务步骤文本做伪标签/事件对齐；训练一个小相位头即可，视觉可用冻结编码器特征。found34 的审计也说明必须用接触事件重分段，这正可作为事件切分的反面验证集 [S9]。
- **落地步骤**：(1) 从任务信息接口抽 32 个评分步骤与泛化字段；(2) 对演示做接触事件切分，生成阶段伪标签；(3) 构建阶段图与各任务路径；(4) 训练阶段头并人工抽检边界；(5) 在离线回放上测 phase macro-F1、边界 F1、阶段覆盖率；(6) 接入运行时与恢复逻辑。
- **风险**：阶段边界有歧义、双手任务可能左右臂处于不同阶段（需要按臂维护或扩展为双臂阶段）；语言检索错任务路径会把策略带偏。缓解：允许并行节点/按臂阶段、用视觉与接触 surprise 重新路由、低置信度时走通用阶段而非强行套路径。

### I2 ICE：没有力传感器，怎样得到可用的“力代理”

- **动机**：官方观测没有力/力矩/电流 [S3][S4]，但机器人位置控制器在遇到物体会留下“指令推过去、实际没走到”的残差，夹爪闭合也会被物体挡住。这些信号不是力，却足以判断“正在受阻/已接触/可能滑移”。若不用它们，VLA 只能盲信位置目标。
- **与现有方案差异**：不是假装拥有力反馈，也不是只靠视觉判断接触（遮挡、透明物、细线会失败）；ICE 把**本体指令-响应残差**与**视觉相对运动**合在一起，并显式输出不确定性，供柔顺护盾和恢复器使用。
- **做法**：对每只手臂提取
  $$\phi_t^a=[\,g^{cmd}_t-g^{meas}_t,\ \|p^{cmd}_t-p^{meas}_t\|,\ p^{cmd}_t-p^{meas}_t,\ \|v^{meas}_t\|,\ \dot g^{meas}_t,\ z^{vis}_t\,],$$
  其中 $g$ 为夹爪开度（统一映射为“闭合程度”）、$p$ 为基座坐标下的 EE 位置、$z^{vis}$ 为腕部/头部图像中夹爪与最近物体的相对运动特征。小网络输出
  $$(\hat c_t^a,\hat w_t^a,\hat s_t^a,\hat u_t^a)=f_\psi(\phi_t^a,h_t),$$
  $\hat c$ 为接触概率，$\hat w$ 为**归一化虚拟接触载荷方向/强度**（不要当牛顿使用），$\hat s$ 为滑移概率，$\hat u$ 为不确定性。接触 surprise 定义为
  $$e_t=|\,\hat c_t-c^\star_{z_t}\,|+\lambda_v\,d_{vis}(o_t,\text{预期阶段目标}),$$
  用于“自由阶段突然碰了/抓取阶段没抓到/插入阶段压着却没前进”的检测。
- **弱监督从哪来**：演示里夹爪持续闭合但开度停滞、EE 在指令位移下速度/位移远低、物体在后续帧随末端抬起、以及任务步骤标签，都可以给“事件级”弱标签；训练接触概率/滑移概率与校准误差，不要求力真值。found34 的宽度标定失配 audit 正好说明必须做跨机器人/跨夹爪归一化和 held-out 校准 [S9]。
- **可行性/资源**：全部特征来自已有观测/动作 [S3][S4]；网络可很小，冻结视觉编码器后只训 MLP/GRU；在 32k 条演示上做离线特征提取即可，不需要新采数据。
- **落地步骤**：(1) 实现统一的开度→闭合程度映射与指令回放跟踪；(2) 自动生成事件弱标签，人工抽检；(3) 训练接触/滑移头并做概率校准；(4) 输出逐侧估计；(5) 用触觉/力真值（若本地有实验台）或接触事件/成功标签做 AUROC/AUPRC 验证；(6) 在线监控特征漂移与不确定度。
- **风险**：**跟踪残差不是力**：高摩擦、重载、控制增益、关节柔顺、加减速都会制造残差；低增益下真实接触可能没有残差。夹爪宽度还会因物体柔软度变化。ICE 只能提供方向性代理，不能提供安全力上限保证；必须保留不确定性阈值、保守回撤，不能用 $\hat w$ 直接做“力闭环”承诺。

### I3 CAS：把“力控”实现成阶段感知的柔顺动作护盾

- **动机**：接触阶段的正确行为往往不是“继续按名义轨迹走”，而是沿阻挡方向让位、沿约束方向小步搜索、夹爪见好就收。VLA 的位置目标可以用，但不能不加处理地执行。
- **与现有方案差异**：不是简单的动作裁剪/急停（会丢进度且易抖），也不是需要力传感器的阻抗控制；CAS 用 ICE 的代理信号和 CPG 的受限轴，在**位置控制层**做投影与让位，等效于“无传感器混合位置/柔顺控制”。
- **做法**：令名义 EE 目标为 $x^{nom}_t$，当前实测为 $x^{meas}_t$，阶段柔顺增益为 $\alpha_z$。定义让位修正
  $$\tilde x_t=x^{nom}_t-\alpha_z\,\operatorname{clip}\big(\hat c_t^{\max}\,(x^{nom}_t-x^{meas}_t),\,-d_{\max},\,d_{\max}\big),$$
  再做阶段最大步长、速度与工作空间投影 $x^{safe}_t=\Pi_{\mathcal C_z}(\tilde x_t)$。直观：当代理显示“指令方向被挡住”，就把目标往实测位置拉回一点，而不是继续顶；在插入/铰接阶段可将约束分解为轴向（少前进/回退）与横向（小范围对准搜索），横向搜索由 RH-CPO 的小偏移候选负责。夹爪侧：`GRASP/INSERT/ARTICULATE` 阶段检测到持续接触后**冻结当前闭合目标**，避免继续夹紧；`HOLD_CARRY` 阶段若滑移概率高，在限幅内做一次小的增闭；若无接触且已完成闭合，则触发 `RECOVER` 而非继续下压。若估计不确定度超阈或动作不可行，返回“保持当前实测位姿/当前夹爪”的保守回退，并请求重规划。
- **可行性/资源**：纯 CPU 低维运算，计算开销远小于 VLA 前向；无需额外数据。优先使用 `control_space="ee"`（官方支持 EE 目标 [S3]）；若基座只输出关节，则在关节层通过阻尼最小二乘雅可比把笛卡尔修正映射为关节目标，或直接包在基座输出的关节轨迹上做步长/速度投影。
- **落地步骤**：(1) 在 `ee` 接口实现逐侧护盾；(2) 配置各阶段最大步长、让位增益和夹爪策略；(3) 用演示回放离线检查“接触后是否停止顶进/是否过度回退”；(4) 真机小规模验证，优先插头/网线/开锁/拉链等接触任务；(5) 与无护盾、硬裁剪、纯视觉接触三种基线对照。
- **风险**：如果代理把惯性/摩擦误判为接触，护盾会在自由空间“无端让位”，拖慢或破坏轨迹；如果阈值太保守，则永远插不进去。需要任务无关的归一化 + 每任务少量校准，并把阶段/不确定性一起纳入决策；CAS 不提供真实碰撞安全保证。

### I4 RH-CPO：在动作块附近做滚动时域“局部最优控制”

- **动机**：基座 VLA 一次输出 10–30 步甚至更长的动作块 [S6]，而接口要求固定的 `action_chunk_size`，执行端不会在中途回调 [S3]。真正的接触变化（碰上了、滑了、被人拿走）发生在块内部；完全等到下一块才反应就太晚。又不能每步都重跑大模型（延迟与多端口并发不允许）。
- **与现有方案差异**：不是重新训练一个巨大的端到端策略，也不是假设已知动力学的经典 MPC；它把 VLA 当作**名义轨迹生成器**，只在低维编辑参数 $\theta$ 上做有限时域约束优化，并用轻量数据驱动预测器评估“阶段是否推进、接触是否异常、进度是否增加”。可以把它理解为 **VLA 之外的一层 model-predictive wrapper**。
- **做法**：内部维护长时域计划 $\bar U_{k:k+H}$（来自基座 VLA，可为缓存）；在每次 `get_action` 调用时生成少量候选（例如缩放系数、阶段约束轴上的小偏移、姿态微调、夹爪动作延迟/提前），经阶段可行性过滤后，由预测器 $\hat f_\omega$ 预测短时域的阶段、接触、滑移与里程碑推进概率，求解
  $$\theta^\star=\arg\min_{\theta\in\Theta}\ \sum_{h=1}^{H}\Big[-\lambda_p\,\hat P_\theta(m^+=1)+\lambda_c(\hat c_h-c^\star_{z_h})^2+\lambda_v\,\hat p^{viol}_h+\lambda_s\|u_h-u_{h-1}\|^2\Big]+\lambda_0\|\theta\|^2,$$
  s.t. 动作界、阶段转移合法性、最大接触代理阈值、步长/速度限制。只把最优候选的前 $T_a=\text{action\_chunk\_size}$ 步经 CAS 护盾后返回；下一次调用时，若相位/接触 surprise 未超阈则把缓存后缀左移继续用，若出现阶段跳变、滑移、目标丢失、预测不确定或缓存耗尽则重新调用基座 VLA。这样把大模型推理成本摊到多个短块上，同时在接触事件处获得可响应的重规划。
- **可行性/资源**：VLA 只做名义规划，额外开销来自 3–5 个低维候选的轻量预测与代价计算；预测器可用演示离线训练（输入为候选动作、当前相位/接触和压缩观测，输出阶段/接触/进度概率），部署时预算受限就减少候选并优先保证延迟平稳。[S3] 提醒评测会记录延迟及波动，所以必须给优化器设硬时间预算，超时就退回名义候选 + 护盾。
- **落地步骤**：(1) 定义不改变接口形状的候选编辑空间；(2) 在演示回放上训练阶段/接触/进度预测器，验证 leave-task-out；(3) 离线选择代价权重与候选数；(4) 实现动作缓存与事件触发重规划；(5) 用延迟 p50/p95、成功率、步骤分、恢复率和动作平滑度做消融（仅护盾 / 仅优化 / 全量）；(6) 真机测试时从高价值接触任务开始。
- **风险**：学到的预测器可能在分布外产生错误高置信预测，优化器会“优化代理而非任务”（例如选择极慢/少动的轨迹来规避接触惩罚）。需要进度项、偏差正则、不确定性惩罚、候选多样性、严格回退；缓存后缀在延迟/扰动后可能过期，必须用新鲜观测做事件检查；动作太碎可能引发抖动，要加平滑约束与滞回。

### I5 PLL：把步骤分当作账本，局部恢复而不是整题重来

- **动机**：32 个任务按步骤计分，且每一步都可能是抓取/插入/拧动等高接触动作 [S5]；人类会在中途移动物体、翻开毛巾、拿走锁、拔掉插头等 [S5]。如果一次小失败就重置整条轨迹，已完成步骤也会被抹掉；如果不管，错误会继续传播。
- **与现有方案差异**：found34 的现场经验显示，视觉阶段确认能避免“按周期启发式误报完成”的问题 [S9]；PLL 将这一思路扩展为跨任务的里程碑账本：每个里程碑由视觉/本体证据确认，已完成项不可被后续局部错误轻易覆盖；恢复只在当前阶段内局部进行。
- **做法**：任务 $ \tau $ 的评分步骤映射为里程碑 $M_\tau=\{m_1,\ldots,m_K\}$，每个有状态 `unseen/active/verified/regressed` 与置信度。运行时更新证据 $v(m,o_t)$；仅当置信度超阈且无矛盾时记为 `verified`。失败类型与恢复动作：
  - **空抓**（GRASP，闭合完成但 $\hat c$ 低）：张开夹爪→回到 PRE_CONTACT→重定位；
  - **滑移**（HOLD_CARRY，$\hat c$ 下降/$\hat s$ 高）：暂停搬运、降低高度、限制速度后重夹；
  - **卡住/未就位**（INSERT_SEAT，$\hat c$ 高但轴向位移停滞）：沿轴回退一小段→RH-CPO 横向/姿态小搜索→再推进；
  - **目标被移动**（阶段 surprise + 视觉目标消失/位移）：重新定位目标、更新阶段路径；若目标已不在工作空间则安全停止而不是盲目扫桌；
  - **已完成步骤被人工退化**（如拉开的拉链被拉开、折好的毛巾被翻开）：verifier 将对应里程碑标为 `regressed`，从该阶段重新开始而不清空更早步骤。
- **可行性/资源**：任务卡已有评分步骤 [S5]；视觉/状态验证器可以先用现成 VLM 做离线标注与触发，再蒸馏成小分类器；失败恢复规则先覆盖高频抓取/滑移/卡住，再逐步扩展。无需额外传感器。
- **落地步骤**：(1) 为 32 个任务的评分步骤编号并写可验证条件；(2) 回放演示与 found34 审计中的失败案例，定义恢复触发器；(3) 训练/接入里程碑验证器，测量误报率；(4) 在仿真/离线回放中测“已完成步骤保持率”和恢复后总步骤分；(5) 真机优先验证 human 扰动场景。
- **风险**：验证器误报会让系统相信已完成步骤而跳过必要动作；保守验证则会重复已完成动作、引入抖动。部分任务语义（毛巾被翻开、拉链被拉开）需要状态回归检测，不能只做单调递增；规则过拟合 32 个任务，遇到未见任务会失效。

### I6 PGT：阶段语法迁移与无任务 ID 的泛化

- **动机**：评测观测只有 `observation.language`，没有显式任务 slug/ID [S3]；同时测试会改变物体、位置、背景和人类扰动 [S5]。如果策略依赖任务名到模板的硬查表，一旦语言变化或出现未见情境就会失败。阶段语法提供一种更细粒度的共享表示。
- **与现有方案差异**：不同于“多任务混训一个黑盒”或“每任务一个 engram [S9]”，PGT 共享阶段词表、接触头、柔顺规则和预测器，只在阶段路径与任务指令上做条件化；任务卡作为离线先验，运行时通过语言/视觉匹配检索，而不是假设有 ID。
- **做法**：(1) 由 32 个任务卡 + 事件切分演示构建阶段图与路径库；(2) 视频/语言编码器 + 相位头、接触头、预测头共享主干，任务损失为多任务辅助损失之和；(3) 对任务/物体做 leave-one-out 验证，关注阶段覆盖度和新组合路径上的接触/进度预测；(4) 运行时从语言、当前视觉和上一阶段检索最匹配路径，低置信度则使用通用阶段图；(5) 关键泛化机制：阶段相对坐标、物体中心/夹爪相对特征（降低绝对位置和背景依赖）、接触 surprise 触发的重规划（应对人为扰动）、CAS 的柔顺让位（应对未见物体几何差异）。
- **可行性/资源**：不需要额外标注新任务；阶段图可先用少量人工审核的边和关键词映射建立，再迭代。训练成本可控：冻结大视觉编码器/基座 VLA，只训练相位、接触、预测小头；用分片/预提取特征处理大数据（单个 ColorArrangement 数据集就有约 21.8 GB、62.6 万行 [S4]）。
- **落地步骤**：(1) 建立 32 任务阶段路径库与 leave-task-out/leave-object-out 评测；(2) 训练辅助头与预测器；(3) 与端到端 VLA 基线比较在线/离线泛化；(4) 在 human 扰动与未见物体场景做真机验证；(5) 分析失败是否来自相位、接触、控制还是基座模型语义。
- **风险**：阶段语法可能过度约束新颖任务；语言检索路径错误会放大错误；leave-one-out 仍有分布偏差；无显式任务 ID 使任务特定阈值不能硬编码，需要在线自适应。

---

## 形式化定义（供产物实现使用）

**定义 1（接触阶段图 CPG）**：$G=(\mathcal Z,\mathcal E)$，$\mathcal Z$ 为 8 类阶段；每个节点 $z$ 带有元组 $(c_z^\star,\mathcal F_z,d_{\max,z},\alpha_z,\mathcal N(z),m_z)$，分别是期望接触水平、阶段坐标系（约束轴/自由轴）、最大步长、柔顺增益、允许后继与对应里程碑。任务 $\tau$ 对应路径 $\pi_\tau=(z_0,z_1,\ldots)$，允许循环；任务卡评分步骤为路径提供弱结构先验 [S5]。

**定义 2（隐式接触代理）**：对每只臂，从指令与观测构造 $\phi_t^a$（见 I2），估计
$$(\hat c_t^a,\hat w_t^a,\hat s_t^a,\hat u_t^a)=f_\psi(\phi_t^a,h_t),\quad \hat c,\hat s\in[0,1],\ \hat w\in\mathbb R^3.$$
$\hat w$ 是归一化/方向性的虚拟载荷代理，不对应物理牛顿；无官方力通道是硬约束 [S3][S4]。接触 surprise 为 $e_t=|\hat c_t-c^\star_{z_t}|$（双手时取按阶段激活侧的组合）。

**定义 3（柔顺护盾投影）**：给定阶段 $z$、代理 $(\hat c,\hat w,\hat s,\hat u)$，名义 EE 目标 $x^{nom}_t$、实测 $x^{meas}_t$，令
$$\tilde x_t=x^{nom}_t-\alpha_z\operatorname{clip}\big(\hat c_t\,(x^{nom}_t-x^{meas}_t),-d_{\max},d_{\max}\big),\qquad
x^{safe}_t=\Pi_{\mathcal C_z}(\tilde x_t),$$
其中 $\mathcal C_z$ 包含每步位移/速度、工作空间以及阶段约束轴上的让位限制。夹爪目标 $g^{safe}_t$ 由阶段策略修改：接触后冻结闭合；滑移高时在限幅内小步增闭；不确定度高时保持并请求重规划。该投影是**位置控制层的准柔顺**，不是硬件力闭环。

**定义 4（滚动时域动作块优化 RH-CPO）**：第 $k$ 次调用时，基座给出名义长期计划 $\bar U_k$（长度 $H\ge T_a$）；编辑映射 $U(\theta)=\mathcal E(\bar U_k,\theta)$，$\theta$ 包括缩放、横向偏移、姿态修正、夹爪时序等低维参数。代价与约束如 I4 所示；只执行 $T_a=\text{action\_chunk\_size}$ 步：
$$A_k=\text{CAS}_{z_k}\big(U(\theta^\star)_{1:T_a}\big),\qquad \text{返回形状恒为 }(T_a,\cdot).$$
下一次调用若未触发重规划，则滚动左移缓存后缀；触发条件包括阶段跳变、$e_t>\epsilon_e$、$\hat s_t>\epsilon_s$、预测不确定度高、验证器检测到进度变化或缓存不足。这是对 VLA 名义轨迹的**局部近似最优控制**，不是全局最优，也不假设已知接触动力学。

**定义 5（阶段进度账本 PLL）**：为任务 $\tau$ 维护里程碑集合 $M_\tau$；$m_k$ 的状态由证据 $v(m_k,o_t)$ 更新。已验证里程碑提供进度下界 $\mathrm{prog}_t=\sum_{m\in M_\tau}w_m\mathbb 1[\text{verified}]$（作为官方步骤分的内部代理，不假设读取评测器内部状态）。当失败被定位到阶段 $z$ 时，恢复算子 $\rho(z,e_t)$ 输出新的局部阶段与动作约束，目标是保持已完成里程碑并避免全局重置。特别地，人工导致的步骤退化需要显式允许 `regressed`，不能假设永远单调。

**定义 6（阶段语法迁移目标）**：训练损失
$$\mathcal L=\mathcal L_{phase}+\lambda_c\mathcal L_{contact}+\lambda_s\mathcal L_{slip}+\lambda_d\mathcal L_{dyn}+\lambda_{cal}\mathcal L_{cal}+\lambda_a\mathcal L_{action},$$
其中 $\mathcal L_{phase}$ 用接触事件切分的伪标签，$\mathcal L_{contact/slip}$ 用弱监督与校准，$\mathcal L_{dyn}$ 预测候选动作块的下一阶段/接触/进度，$\mathcal L_{action}$ 可保留基座 VLA 的模仿损失。所有任务共享阶段编码器与预测器；任务卡路径提供结构化条件。泛化诊断指标包括阶段覆盖率、leave-task-out 相位宏 F1、接触 AUPRC 与校准误差。

---

## 算法流程（运行时）

1. **观测接入**：按官方接口读取选定的 4 路图像、语言、左右臂关节/EE 位姿/夹爪、下半身；维护上一帧状态、上一段输出目标与当前 `action_chunk_size=T_a` [S3]。
2. **ICE 接触估计**：构造逐侧指令-响应特征，输出 $\hat c,\hat w,\hat s,\hat u$ 与接触 surprise $e_t$。
3. **CPG 阶段更新**：阶段头输出概率并做滞回滤波；结合任务卡路径（从语言/视觉检索）与接触守卫，检测“自由空间意外接触、抓取失败、插入卡住、物体被移动”。
4. **PLL 账本更新**：里程碑验证器更新证据；若完成/回退/目标丢失，标记需要重规划。
5. **决定是否重规划**：若缓存为空、相位跳变、$e_t$ 或 $\hat s$ 超阈、账本变化、缓存不足，则调用基座 VLA 生成长期名义计划；否则滚动复用缓存后缀。
6. **RH-CPO 局部优化**：生成 3–5 个低维候选；过阶段可行性；轻量预测器评估有限时域进度/接触/滑移/平滑代价；时间预算耗尽则退回名义候选；返回最优候选的固定 $T_a$ 前缀。
7. **CAS 柔顺护盾**：逐侧做让位/步长/夹爪投影；不确定或不可行时输出保守保持/回撤，并标记下次重规划。
8. **返回动作**：输出形状 `(T_a, ...)` 的官方动作字典，保持 `meta.token`，并通过有限性/边界检查；更新缓存、上一帧与上次目标。
9. **reset 与多端口隔离**：每个端口/策略实例拥有独立的历史、阶段、账本与缓存；共享模型权重但绝不共享 episode 状态 [S3]。

**为什么不“直接每步重跑大 VLA”**：官方评测会记录延迟及波动并可能纳入可信度评估 [S3]；且多机器人端口可能并发。C3-Pilot 用缓存 + 短块 + 事件触发重规划，把昂贵的基座前向放在长时域，把轻量修正放在短块；在真实延迟预算下比“超大动作块开环”更有反馈，比“每步 VLA”更可行。

**为什么不直接给一个更大力矩**：没有力矩接口/力传感器，动作是位置目标 [S3][S4]；本方案能优化的是**接触下的位置让位与阶段恢复**，不是电机电流/力矩环。这个边界必须明确，否则会把“力代理”误当成真实力控安全保证。

---

## 创新点优先级与可行性

| 优先级 | 部件 | 主要贡献 | 依赖资源 | 先行验证 |
|---|---|---|---|---|
| P0 | I2 ICE + I3 CAS | 无传感器接触代理 + 位置层柔顺护盾，直接针对无测力通道下的抓取/插入/滑移 | 现有观测/动作；小网络；CPU | 离线事件 AUROC、回放接触段行为、接触任务真机 |
| P0 | I1 CPG | 跨任务共享接触阶段语法，替代 per-task 相位模板 | 32 任务卡、32k 演示、事件切分 | phase macro-F1、边界 F1、任务路径覆盖 |
| P1 | I4 RH-CPO | 在 VLA 动作块附近做滚动时域局部修正，尊重固定 chunk 接口 | 基座 VLA、轻量预测器、延迟预算 | 仅护盾/仅优化/全量消融、延迟与步骤分 |
| P1 | I5 PLL | 按步骤计分保护已完成里程碑，局部恢复与扰动处理 | 任务卡评分步骤、视觉/状态验证器 | 已完成步骤保持率、恢复成功率、human 扰动 |
| P2 | I6 PGT | 阶段语法迁移与 leave-task/object-out 泛化 | 分片数据/冻结特征、评测切分 | 新任务/新物体/扰动 OOD 对照 |

**所需资源总览**：官方数据 32,000 条、169 小时 [S1]；示例单任务数据集约 21.8 GB、62.6 万行 [S4]，全量需分片和特征缓存；无需新增力传感器。轻量头可在冻结基座特征上训练，基座 VLA 可先用现成模型（如 MolmoAct 2/WALL-OSS-0.5/Spirit-v1.5 类）适配，也可作为未来的可替换模块 [S6][S7][S10]；真机验证依赖官方预约评测时段 [S1]。开源基座模型本身有不同机器人适配要求，不能假设零样本直接上 G1 [S6]。

---

## 主要风险与本轮最大风险

- **代理不是力**：$\hat w$ 由位置跟踪残差/夹爪阻力/视觉线索构成，受控制增益、摩擦、负载、柔性物体影响；把代理当力可能让机器人“该顶时不顶、该让时乱让”。必须做跨机器人归一化、置信度与保守回退；不宣称力安全认证。
- **预测器误差与奖励投机**：RH-CPO 优化的是学到的预测器；分布外可能产生高置信错误，选择“少动/慢动”规避接触惩罚而丢步骤分。需要进度项、离群/不确定惩罚、候选约束与真机消融。
- **相位误判**：接触事件切分仍有歧义；双手任务左右臂可能不同步；found34 审计显示相位边界和夹爪标定错位非常常见 [S9]。需要按臂状态、事件重分段、人工抽检和在线 surprise 恢复。
- **接口与部署**：动作块长度固定、执行过程中不回调 [S3]，缓存后缀可能因约定延迟或人力扰动而过期；多端口并发与延迟波动会影响可信度 [S3]。必须做新鲜度检查、事件重规划、每端口状态隔离与预算化回退。
- **评测不可观测**：排行榜仍遮罩为随机占位 [S2]；无法确认真实头部分数，也不应把搜索快照中的具体数字当作前提。最终只能靠官方真机时段验证，离线指标仅作筛选。
- **最大风险（一句话）**：**把跟踪残差当力、把慢速当安全、把阶段伪标签当真相——当这些代理信号在未见物体或人为扰动下静默失真时，C3-Pilot 会用高度自信的柔顺/恢复动作把机器人带向错误的“安全”轨迹，而真正的力传感器并不存在来纠正它。**

**当前最值得押注的一句话**：**押注 C3-Pilot：用跨任务接触阶段图做共享骨架，用无传感器接触代理做柔顺守卫，用滚动时域动作块编辑做局部修正，并在步骤账本保护下做局部恢复——让强 VLA 在 UniBot 真机接触与扰动中少丢步骤分、少犯不可恢复的接触错误。**

---

## 来源与检索日期（均为 2026-12-27 检索）

- **[S1]** UniBot World Challenge, Challenges 页面：<https://unibot.unitree.com/challenges.html>（32 任务、32,000 演示、169 小时、真机评测、成功率与步骤分）。
- **[S2]** UniBot World Challenge, Leaderboard 页面：<https://unibot.unitree.com/leaderboard.html>（当前显示“即将发布 Coming Soon”；页面脚本注释说明遮罩后的榜单为随机生成占位展示；因此未把任何具体头部分数作为已核实事实）。
- **[S3]** UniBot-V1 submission README：<https://github.com/unitreerobotics/unibot_submission>（策略类 `metadata/get_action/reset`、观测/动作 catalog、`action_chunk_size`、无显式力通道、N 端口与状态隔离、延迟/交互质量说明）。
- **[S4]** UniBot-V1 Challenge Dataset Collection：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>；示例数据集卡：<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement>（4 路相机、30 fps、480×640、约 1.53k episodes/625,771 行/21.8 GB；obs/action 字段无 force/torque）。
- **[S5]** 官方任务详情 JSON 示例：<https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json>、<https://unibot.unitree.com/tasks_v2/plug_charger/info.json>、<https://unibot.unitree.com/tasks_v2/fold_towel/info.json>（评分步骤分；`unseen_object_3`、`human_1_note`、`human_4_note` 等泛化/扰动字段；抓取、插拔、叠毛巾、拉链等步骤）。
- **[S6]** MolmoAct 2 官方博客（2026-05-05）：<https://allenai.org/blog/molmoact2>（基础推理约 180 ms、Adaptive-depth Think 约 790 ms；一次规划 10–30 步且 batch 中不重新推理；作者指出不能中途对碰撞调整；不同机器人平台需额外训练）。
- **[S7]** Wall-OSS-0.5 Technical Report（arXiv:2605.30877）：<https://arxiv.org/abs/2605.30877>（4B VLA、跨 20+ 本体预训练、零样本真实机器人行为、微调后 15 任务平均进度 60.5%）。
- **[S8]** World Action Models are Zero-shot Policies / DreamZero（arXiv:2602.15922）：<https://arxiv.org/abs/2602.15922>（14B 自回归视频扩散世界动作模型，7 Hz 实时闭环，新任务/环境泛化提升及跨本体数据迁移）。
- **[S9]** found34 / Muscle Memory：<https://github.com/palontologist/unibot-muscle-memory>；`PROGRESS.md` 与 `docs/supervisor-audit-20261222.md`（旧版 800,513 参数、17/32、本体+语言；32-task Brain Router；审计 10 任务无 close 命令、3 任务 0 verified holds、6 任务夹爪宽度标定失配、多数 phase 用轨迹百分位/盲计时器；T06 现场 100/100 best、60/100 typical）。
- **[S10]** Spirit-v1.5 Model Card：<https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5>（Qwen3-VL-4B-Instruct + DiT action head，约 5B 参数）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# C3-Pilot 产物：无传感器接触阶段柔顺与滚动时域动作块控制

> 对应想法区：**C3-Pilot**（I1 CPG / I2 ICE / I3 CAS / I4 RH-CPO / I5 PLL / I6 PGT）  
> 产物类型：可嵌入 UniBot-V1 官方提交接口的参考实现 + 离线/真机验证方案  
> 当前状态：单文件参考实现已完成语法检查与 stub 冒烟测试；尚未在官方数据上训练辅助头，也未进行真机验证。  
> 约束提醒：官方观测无 force/torque/current [S3][S4]；本产物中的 `wrench_proxy` 是归一化代理，不是物理力，不提供真实力控安全保证。  

## 1. 产物组成与集成方式

产物核心是 `/tmp/opencode/c3pilot.py`（下文完整内嵌），实现以下模块：

| 模块 | 作用 | 对应想法 |
|---|---|---|
| `Phase` / `PhaseSpec` / `PhaseGraph` | 8 个跨任务接触阶段及合法转移；任务路径受守卫约束 | I1 CPG |
| `ContactFeatureExtractor` | 从夹爪指令-开度差、EE 指令-实测残差、速度构造逐侧特征 | I2 ICE |
| `ImplicitContactEstimator` | 输出接触概率、载荷方向代理、滑移概率与不确定性；支持外部训练头 | I2 ICE |
| `PhaseTracker` | 相位 logits + 滞回滤波 + 接触 surprise 计算 | I1 CPG |
| `ContactEstimate` / `SideContact` | 逐侧接触状态的数据契约 | I2 ICE |
| `ComplianceShield` | 位置层让位、步长/姿态投影、接触后冻结夹爪、滑移时限幅增闭、失效时保持回退 | I3 CAS |
| `ChunkOptimizer` | 在长名义计划周围编辑增益/横向偏移/偏航/夹爪时序，轻量预测器代价评估，固定时间预算 | I4 RH-CPO |
| `ProgressLedger` | 按任务评分步骤维护 `pending/active/verified/regressed` 里程碑 | I5 PLL |
| `C3PilotPolicy` | 官方接口包装器：`metadata/get_action/reset`、缓存长计划、事件触发重规划、固定 `action_chunk_size` 输出、每实例状态隔离 | I1–I5 |

**接入方式**：将 `C3PilotPolicy(token, base_plan, ...)` 作为官方提交的策略对象；`base_plan(obs)` 返回与官方动作 catalog 同名的数组字典，前缀长度 `H >= action_chunk_size`，仅使用来自 `obs` 的当前观测，不得读取任务 ID。包装器自动补充 `meta.token`，并保证每次返回形状为 `(action_chunk_size, dim)`。`control_space` 固定为 `"ee"`；若基座 VLA 仅输出关节动作，需要先在基座侧建立关节→EE 目标的适配层，或扩展 CAS 为关节空间阻尼最小二乘投影（当前产物未包含关节空间版本）。

## 2. 形式化对齐

- **CPG**：$G=(\mathcal Z,\mathcal E)$，阶段元组 $(c_z^\star,\mathcal F_z,d_{\max,z},\alpha_z,\mathcal N(z),m_z)$ 在 `PHASE_SPECS` 中实例化；`PhaseTracker` 的输出是当前阶段、置信度、接触 surprise 与期望接触水平。
- **ICE**：特征 $\phi_t^a=[g^{cmd}-g^{meas},\|p^{cmd}-p^{meas}\|,p^{cmd}-p^{meas},\|v^{meas}\|]$；`ImplicitContactEstimator` 输出 $(\hat c,\hat w,\hat s,\hat u)$。冷启动启发式仅用于冒烟测试；**提交前必须替换为在官方数据弱监督上训练并校准的 `model`**。
- **CAS**：名义目标 $x^{nom}$ 相对实测 $x^{meas}$ 做相位相关让位与步长投影；当高接触且高不确定度时返回保持当前位姿/夹爪的 `fallback` 计划并清空缓存，避免在静默失真时继续执行。
- **RH-CPO**：候选集合仅 9 个（名义、降增益、四向横移、正负偏航、夹爪延迟 1 步）；默认时间预算 30 ms；超时立即停止并至少保留名义候选；代价包含进度、接触偏差、违规、滑移、不确定度、偏离名义与平滑正则。默认无预测器时退化为规则代价，不能视为完整 RH-CPO；需接入训练后的 `predictor`。
- **PLL**：`ProgressLedger` 支持置信度阈值与显式矛盾列表；人工扰动导致已完成步骤退化时标记 `regressed` 而非强制单调，恢复策略由外层状态机/`PhaseTracker` 配合实现。
- **缓存协议**：缓存长度是基座长期计划；每次只把经 CAS 的 `T_a` 前缀返回执行端。下一调用在阶段变化、surprise/slip 超阈、账本变化、缓存不足或护盾回退时重新调用 `base_plan`，否则滚动复用后缀。该协议遵守“执行端跑完固定 chunk 才回调”的官方约束 [S3]，不假设 chunk 内可重跑大模型。

## 3. 参考实现（完整代码）

```python
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

SIDES = ("left", "right")


class Phase(str, Enum):
    FREE_REACH = "free_reach"
    PRE_CONTACT = "pre_contact"
    GRASP = "grasp"
    HOLD_CARRY = "hold_carry"
    INSERT_SEAT = "insert_seat"
    ARTICULATE = "articulate"
    PLACE_RELEASE = "place_release"
    RECOVER = "recover"


PHASE_ORDER = tuple(Phase)
PHASE_INDEX = {p: i for i, p in enumerate(PHASE_ORDER)}


@dataclass(frozen=True)
class PhaseSpec:
    expected_contact: float
    max_step_m: float
    compliance_gain: float
    gripper: str
    next: Tuple[Phase, ...]


PHASE_SPECS: Dict[Phase, PhaseSpec] = {
    Phase.FREE_REACH: PhaseSpec(0.05, 0.05, 0.0, "free", (Phase.PRE_CONTACT, Phase.RECOVER)),
    Phase.PRE_CONTACT: PhaseSpec(0.15, 0.03, 0.25, "free", (Phase.GRASP, Phase.RECOVER)),
    Phase.GRASP: PhaseSpec(0.60, 0.02, 0.60, "close_then_hold", (Phase.HOLD_CARRY, Phase.RECOVER)),
    Phase.HOLD_CARRY: PhaseSpec(0.70, 0.04, 0.20, "hold_then_squeeze", (Phase.INSERT_SEAT, Phase.ARTICULATE, Phase.PLACE_RELEASE, Phase.RECOVER)),
    Phase.INSERT_SEAT: PhaseSpec(0.80, 0.015, 0.75, "hold_then_squeeze", (Phase.PLACE_RELEASE, Phase.RECOVER)),
    Phase.ARTICULATE: PhaseSpec(0.80, 0.02, 0.65, "hold_then_squeeze", (Phase.PLACE_RELEASE, Phase.RECOVER)),
    Phase.PLACE_RELEASE: PhaseSpec(0.30, 0.03, 0.20, "open", (Phase.FREE_REACH, Phase.PRE_CONTACT)),
    Phase.RECOVER: PhaseSpec(0.10, 0.02, 0.30, "hold", (Phase.PRE_CONTACT, Phase.FREE_REACH, Phase.GRASP)),
}


class PhaseGraph:
    def __init__(self, edges: Optional[Mapping[Phase, Sequence[Phase]]] = None):
        self.edges = {p: tuple(edges[p]) if edges and p in edges else PHASE_SPECS[p].next for p in Phase}

    def allowed_next(self, phase: Phase) -> Tuple[Phase, ...]:
        return (phase,) + self.edges[phase]

    def is_valid_transition(self, src: Phase, dst: Phase) -> bool:
        return dst == src or dst in self.edges[src]


@dataclass(frozen=True)
class SideContact:
    p_contact: float
    wrench_proxy: np.ndarray
    p_slip: float
    uncertainty: float


@dataclass(frozen=True)
class ContactEstimate:
    left: SideContact
    right: SideContact


@dataclass
class PhaseDecision:
    phase: Phase
    confidence: float
    surprise: float
    expected_contact: float


def _as_float_array(value: Any) -> np.ndarray:
    return np.asarray(value, dtype=np.float32)


def _scalar(value: Any) -> float:
    arr = _as_float_array(value).reshape(-1)
    if arr.size == 0:
        raise ValueError("empty scalar observation")
    return float(arr[0])


def _vec(value: Any, dim: int) -> np.ndarray:
    arr = _as_float_array(value)
    if arr.ndim == 2 and arr.shape[0] >= 1:
        arr = arr[0]
    arr = arr.reshape(-1)
    if arr.size < dim:
        raise ValueError(f"expected at least {dim} values, got {arr.shape}")
    return arr[:dim].copy()


def _sigmoid(x: float) -> float:
    x = float(np.clip(x, -40.0, 40.0))
    return 1.0 / (1.0 + math.exp(-x))


def _softmax(logits: np.ndarray) -> np.ndarray:
    logits = np.asarray(logits, dtype=np.float64).reshape(-1)
    logits = logits - np.max(logits)
    ex = np.exp(logits)
    return (ex / np.sum(ex)).astype(np.float32)


class ContactFeatureExtractor:
    """Builds command-response features without force/torque sensors."""

    def snapshot(self, obs: Mapping[str, Any]) -> Dict[str, Dict[str, np.ndarray]]:
        out: Dict[str, Dict[str, np.ndarray]] = {}
        for side in SIDES:
            out[side] = {
                "gripper": np.asarray([_scalar(obs[f"observation.state.{side}_gripper"])], dtype=np.float32),
                "ee": _vec(obs[f"observation.state.{side}_ee_pose_gripper_base"], 6),
            }
        return out

    def features(
        self,
        current: Mapping[str, Mapping[str, np.ndarray]],
        previous: Optional[Mapping[str, Mapping[str, np.ndarray]]],
        last_target: Optional[Mapping[str, Any]],
        dt: float = 1.0 / 30.0,
    ) -> Dict[str, np.ndarray]:
        features: Dict[str, np.ndarray] = {}
        for side in SIDES:
            g_meas = float(current[side]["gripper"][0])
            ee_meas = current[side]["ee"]
            prev = previous[side] if previous is not None else current[side]
            if last_target is not None:
                g_cmd = _scalar(last_target[f"action.{side}_gripper"])
                ee_cmd = _vec(last_target[f"action.{side}_ee_pose_gripper_base"], 6)
            else:
                g_cmd = g_meas
                ee_cmd = ee_meas
            gap = g_cmd - g_meas
            residual = ee_cmd[:3] - ee_meas[:3]
            res_norm = float(np.linalg.norm(residual))
            velocity = (ee_meas[:3] - prev["ee"][:3]) / max(dt, 1e-6)
            speed = float(np.linalg.norm(velocity))
            features[side] = np.asarray(
                [gap, abs(gap), res_norm, residual[0], residual[1], residual[2], speed],
                dtype=np.float32,
            )
        return features


class ImplicitContactEstimator:
    """Sensorless proxy; output is NOT calibrated physical force.

    `model` is the trained head. With model=None the class runs a conservative
    cold-start heuristic only for smoke tests, not for submission.
    """

    def __init__(
        self,
        model: Optional[Callable[[np.ndarray, str], Tuple[float, np.ndarray, float, float]]] = None,
        gap_scale: float = 1.0,
        ee_scale: float = 0.05,
        speed_scale: float = 0.20,
        bias: float = -2.0,
    ):
        self.model = model
        self.gap_scale = gap_scale
        self.ee_scale = ee_scale
        self.speed_scale = speed_scale
        self.bias = bias

    def _cold_start(self, feat: np.ndarray, side: str) -> Tuple[float, np.ndarray, float, float]:
        gap, abs_gap, res_norm, rx, ry, rz, speed = [float(x) for x in feat[:7]]
        z = 1.5 * abs_gap / self.gap_scale + 2.0 * res_norm / self.ee_scale - 1.0 * speed / self.speed_scale + self.bias
        p = _sigmoid(z)
        residual = np.asarray([rx, ry, rz], dtype=np.float32)
        direction = residual / (np.linalg.norm(residual) + 1e-6) if np.linalg.norm(residual) > 1e-6 else np.zeros(3, dtype=np.float32)
        wrench = direction * float(np.clip(res_norm / self.ee_scale, 0.0, 1.0) * p)
        slip = p * _sigmoid(2.0 * res_norm / self.ee_scale - 1.0 * speed / self.speed_scale)
        uncertainty = float(np.clip(4.0 * p * (1.0 - p), 0.0, 1.0))
        return float(p), wrench.astype(np.float32), float(slip), uncertainty

    def estimate(self, features: Mapping[str, np.ndarray]) -> ContactEstimate:
        sides: Dict[str, SideContact] = {}
        for side in SIDES:
            feat = np.asarray(features[side], dtype=np.float32)
            if self.model is not None:
                p, wrench, slip, uncertainty = self.model(feat, side)
            else:
                p, wrench, slip, uncertainty = self._cold_start(feat, side)
            sides[side] = SideContact(
                p_contact=float(np.clip(p, 0.0, 1.0)),
                wrench_proxy=np.asarray(wrench, dtype=np.float32).reshape(3),
                p_slip=float(np.clip(slip, 0.0, 1.0)),
                uncertainty=float(np.clip(uncertainty, 0.0, 1.0)),
            )
        return ContactEstimate(left=sides["left"], right=sides["right"])


class PhaseTracker:
    def __init__(self, initial: Phase = Phase.FREE_REACH, hysteresis: float = 0.12):
        self.initial = initial
        self.hysteresis = hysteresis
        self.graph = PhaseGraph()
        self.phase = initial

    def reset(self) -> None:
        self.phase = self.initial

    def update(self, contact: ContactEstimate, logits: Optional[Sequence[float]] = None) -> PhaseDecision:
        if logits is not None:
            probs = _softmax(np.asarray(logits, dtype=np.float32))
            if probs.size != len(PHASE_ORDER):
                raise ValueError(f"phase logits must have {len(PHASE_ORDER)} entries")
            current = self.phase
            allowed = self.graph.allowed_next(current)
            best = max(allowed, key=lambda p: float(probs[PHASE_INDEX[p]]))
            if best != current and float(probs[PHASE_INDEX[best]]) >= float(probs[PHASE_INDEX[current]]) + self.hysteresis:
                self.phase = best
            confidence = float(probs[PHASE_INDEX[self.phase]])
        else:
            confidence = 1.0
        c = max(contact.left.p_contact, contact.right.p_contact)
        expected = PHASE_SPECS[self.phase].expected_contact
        return PhaseDecision(
            phase=self.phase,
            confidence=confidence,
            surprise=float(abs(c - expected)),
            expected_contact=expected,
        )


@dataclass
class Milestone:
    milestone_id: str
    weight: float = 1.0
    state: str = "pending"
    evidence: float = 0.0


class ProgressLedger:
    def __init__(self, milestones: Sequence[Tuple[str, float]]):
        self._spec = list(milestones)
        self.milestones: Dict[str, Milestone] = {}
        self.reset()

    def reset(self) -> None:
        self.milestones = {mid: Milestone(mid, float(weight)) for mid, weight in self._spec}

    def update(
        self,
        evidence_by_id: Mapping[str, float],
        threshold: float = 0.65,
        contradiction_ids: Sequence[str] = (),
    ) -> bool:
        changed = False
        contradictions = set(contradiction_ids)
        for mid, raw_evidence in evidence_by_id.items():
            if mid not in self.milestones:
                continue
            milestone = self.milestones[mid]
            evidence = float(np.clip(raw_evidence, 0.0, 1.0))
            old_state = milestone.state
            if mid in contradictions:
                if milestone.state in ("verified", "active"):
                    milestone.state = "regressed"
                    changed = True
            elif evidence >= threshold:
                milestone.state = "verified"
            elif milestone.state == "pending" and evidence > 0.0:
                milestone.state = "active"
            milestone.evidence = evidence
            if milestone.state != old_state:
                changed = True
        return changed

    def verified_weight(self) -> float:
        return float(sum(m.weight for m in self.milestones.values() if m.state == "verified"))

    def total_weight(self) -> float:
        return float(sum(m.weight for m in self.milestones.values()))

    def progress(self) -> float:
        total = self.total_weight()
        return self.verified_weight() / total if total > 0.0 else 0.0

    def completed_ids(self) -> List[str]:
        return [mid for mid, m in self.milestones.items() if m.state == "verified"]


@dataclass
class ShieldResult:
    plan: Dict[str, np.ndarray]
    fallback: bool
    reasons: List[str]


class ComplianceShield:
    def __init__(
        self,
        contact_threshold: float = 0.55,
        uncertainty_threshold: float = 0.85,
        max_yield_m: float = 0.02,
        max_rot_step_rad: float = 0.08,
        slip_squeeze_step: float = 0.05,
        grip_close_direction: float = -1.0,
        grip_min: Optional[float] = None,
        grip_max: Optional[float] = None,
    ):
        self.contact_threshold = contact_threshold
        self.uncertainty_threshold = uncertainty_threshold
        self.max_yield_m = max_yield_m
        self.max_rot_step_rad = max_rot_step_rad
        self.slip_squeeze_step = slip_squeeze_step
        self.grip_close_direction = grip_close_direction
        self.grip_min = grip_min
        self.grip_max = grip_max

    def _hold_plan(self, plan: Mapping[str, np.ndarray], obs: Mapping[str, Any]) -> Dict[str, np.ndarray]:
        out: Dict[str, np.ndarray] = {}
        for side in SIDES:
            pose = _vec(obs[f"observation.state.{side}_ee_pose_gripper_base"], 6)
            gripper = _scalar(obs[f"observation.state.{side}_gripper"])
            ee_key = f"action.{side}_ee_pose_gripper_base"
            g_key = f"action.{side}_gripper"
            horizon = plan[ee_key].shape[0]
            out[ee_key] = np.repeat(pose.reshape(1, 6), horizon, axis=0).astype(np.float32)
            out[g_key] = np.full((horizon, 1), gripper, dtype=np.float32)
        pivot = np.asarray(plan["action.pivot"], dtype=np.float32)
        out["action.pivot"] = np.repeat(pivot[:1], pivot.shape[0], axis=0).astype(np.float32)
        return out

    def apply(
        self,
        plan: Mapping[str, np.ndarray],
        obs: Mapping[str, Any],
        phase: Phase,
        contact: ContactEstimate,
    ) -> ShieldResult:
        spec = PHASE_SPECS[phase]
        reasons: List[str] = []
        max_contact = max(contact.left.p_contact, contact.right.p_contact)
        max_unc = max(contact.left.uncertainty, contact.right.uncertainty)
        if max_contact > self.contact_threshold and max_unc > self.uncertainty_threshold:
            return ShieldResult(self._hold_plan(plan, obs), True, ["high_contact_uncertainty"])

        out = {k: np.asarray(v, dtype=np.float32).copy() for k, v in plan.items() if k != "meta.token"}
        for side in SIDES:
            side_contact: SideContact = getattr(contact, side)
            ee_key = f"action.{side}_ee_pose_gripper_base"
            g_key = f"action.{side}_gripper"
            target = out[ee_key].copy()
            if target.ndim != 2 or target.shape[1] != 6:
                raise ValueError(f"{ee_key} must have shape (H, 6)")
            measured = _vec(obs[f"observation.state.{side}_ee_pose_gripper_base"], 6)
            pos_anchor = measured[:3].copy()
            rpy_anchor = measured[3:6].copy()
            for t in range(target.shape[0]):
                pos = target[t, :3].copy()
                delta = pos - pos_anchor
                delta_norm = float(np.linalg.norm(delta))
                if delta_norm > spec.max_step_m:
                    pos = pos_anchor + delta * (spec.max_step_m / delta_norm)
                if spec.compliance_gain > 0.0 and side_contact.p_contact > self.contact_threshold:
                    residual = pos - measured[:3]
                    correction = spec.compliance_gain * side_contact.p_contact * np.clip(
                        residual, -self.max_yield_m, self.max_yield_m
                    )
                    pos = pos - correction
                rpy = target[t, 3:6].copy()
                rot_delta = rpy - rpy_anchor
                rot_norm = float(np.linalg.norm(rot_delta))
                if rot_norm > self.max_rot_step_rad:
                    rpy = rpy_anchor + rot_delta * (self.max_rot_step_rad / rot_norm)
                target[t, :3] = pos
                target[t, 3:6] = rpy
                pos_anchor = pos
                rpy_anchor = rpy
            out[ee_key] = target.astype(np.float32)

            if g_key in out:
                g = out[g_key].copy()
                if spec.gripper == "close_then_hold" and side_contact.p_contact > self.contact_threshold:
                    g[:] = g[0:1]
                    reasons.append(f"{side}:freeze_close_at_contact")
                elif spec.gripper == "hold_then_squeeze" and side_contact.p_slip > 0.5:
                    ramp = np.arange(1, g.shape[0] + 1, dtype=np.float32).reshape(-1, 1)
                    g = g + self.grip_close_direction * self.slip_squeeze_step * side_contact.p_slip * ramp
                    if self.grip_min is not None or self.grip_max is not None:
                        g = np.clip(g, self.grip_min, self.grip_max)
                    reasons.append(f"{side}:slip_squeeze")
                out[g_key] = g.astype(np.float32)
        return ShieldResult(out, False, reasons)


@dataclass
class OptimizationResult:
    plan: Dict[str, np.ndarray]
    params: Dict[str, Any]
    cost: float
    evaluated: int
    timed_out: bool


class ChunkOptimizer:
    """Low-dimensional receding-horizon edits around a VLA nominal chunk.

    `predictor(obs, candidate_plan, phase, contact)` returns a mapping with
    optional keys: progress, contact, violation, slip, uncertainty, phase_valid.
    """

    def __init__(
        self,
        predictor: Optional[Callable[[Mapping[str, Any], Mapping[str, np.ndarray], Phase, ContactEstimate], Mapping[str, float]]] = None,
        budget_s: float = 0.03,
        lateral_step_m: float = 0.01,
        yaw_step_rad: float = 0.05,
        w_progress: float = 2.0,
        w_contact: float = 0.5,
        w_violation: float = 1.5,
        w_slip: float = 1.0,
        w_uncertainty: float = 0.5,
        w_deviation: float = 0.15,
        w_smoothness: float = 0.05,
        w_invalid: float = 10.0,
    ):
        self.predictor = predictor
        self.budget_s = budget_s
        self.lateral_step_m = lateral_step_m
        self.yaw_step_rad = yaw_step_rad
        self.w_progress = w_progress
        self.w_contact = w_contact
        self.w_violation = w_violation
        self.w_slip = w_slip
        self.w_uncertainty = w_uncertainty
        self.w_deviation = w_deviation
        self.w_smoothness = w_smoothness
        self.w_invalid = w_invalid
        self.candidates: List[Dict[str, Any]] = [
            {"gain": 1.0, "lateral": (0.0, 0.0), "yaw": 0.0, "grip_delay": 0},
            {"gain": 0.75, "lateral": (0.0, 0.0), "yaw": 0.0, "grip_delay": 0},
            {"gain": 1.0, "lateral": (lateral_step_m, 0.0), "yaw": 0.0, "grip_delay": 0},
            {"gain": 1.0, "lateral": (-lateral_step_m, 0.0), "yaw": 0.0, "grip_delay": 0},
            {"gain": 1.0, "lateral": (0.0, lateral_step_m), "yaw": 0.0, "grip_delay": 0},
            {"gain": 1.0, "lateral": (0.0, -lateral_step_m), "yaw": 0.0, "grip_delay": 0},
            {"gain": 1.0, "lateral": (0.0, 0.0), "yaw": yaw_step_rad, "grip_delay": 0},
            {"gain": 1.0, "lateral": (0.0, 0.0), "yaw": -yaw_step_rad, "grip_delay": 0},
            {"gain": 1.0, "lateral": (0.0, 0.0), "yaw": 0.0, "grip_delay": 1},
        ]

    def _copy_plan(self, plan: Mapping[str, np.ndarray]) -> Dict[str, np.ndarray]:
        return {k: np.asarray(v, dtype=np.float32).copy() for k, v in plan.items() if k != "meta.token"}

    def _edit_plan(
        self,
        plan: Mapping[str, np.ndarray],
        obs: Mapping[str, Any],
        params: Mapping[str, Any],
    ) -> Dict[str, np.ndarray]:
        out = self._copy_plan(plan)
        gain = float(params["gain"])
        lateral = np.asarray(params["lateral"], dtype=np.float32)
        yaw = float(params["yaw"])
        delay = int(params["grip_delay"])
        for side in SIDES:
            ee_key = f"action.{side}_ee_pose_gripper_base"
            g_key = f"action.{side}_gripper"
            target = out[ee_key]
            anchor = _vec(obs[f"observation.state.{side}_ee_pose_gripper_base"], 6)[:3]
            horizon = target.shape[0]
            ramp = np.linspace(0.0, 1.0, horizon, dtype=np.float32).reshape(-1, 1)
            target[:, :3] = anchor.reshape(1, 3) + gain * (target[:, :3] - anchor.reshape(1, 3))
            target[:, :2] += ramp * lateral.reshape(1, 2)
            target[:, 5] += ramp[:, 0] * yaw
            if delay > 0 and g_key in out:
                g = out[g_key]
                delay = min(delay, g.shape[0])
                g_new = np.concatenate([np.repeat(g[:1], delay, axis=0), g[:-delay]], axis=0)
                out[g_key] = g_new.astype(np.float32)
            out[ee_key] = target.astype(np.float32)
        return out

    def _deviation(self, nominal: Mapping[str, np.ndarray], candidate: Mapping[str, np.ndarray]) -> float:
        terms: List[float] = []
        for side in SIDES:
            key = f"action.{side}_ee_pose_gripper_base"
            a = np.asarray(nominal[key], dtype=np.float32)
            b = np.asarray(candidate[key], dtype=np.float32)
            pos = float(np.mean(np.linalg.norm(b[:, :3] - a[:, :3], axis=1))) / max(self.lateral_step_m, 1e-6)
            rot = float(np.mean(np.abs(b[:, 5] - a[:, 5]))) / max(self.yaw_step_rad, 1e-6)
            terms.append(pos + rot)
        return float(np.mean(terms)) if terms else 0.0

    def _smoothness(self, candidate: Mapping[str, np.ndarray]) -> float:
        values: List[float] = []
        for side in SIDES:
            xyz = np.asarray(candidate[f"action.{side}_ee_pose_gripper_base"], dtype=np.float32)[:, :3]
            if xyz.shape[0] < 2:
                values.append(0.0)
                continue
            deltas = np.diff(xyz, axis=0)
            scale = max(self.lateral_step_m, 1e-6)
            values.append(float(np.mean(np.sum(deltas * deltas, axis=1))) / (scale * scale))
        return float(np.mean(values)) if values else 0.0

    def _default_prediction(self, contact: ContactEstimate) -> Dict[str, float]:
        return {
            "progress": 0.0,
            "contact": max(contact.left.p_contact, contact.right.p_contact),
            "violation": 0.0,
            "slip": max(contact.left.p_slip, contact.right.p_slip),
            "uncertainty": max(contact.left.uncertainty, contact.right.uncertainty),
            "phase_valid": 1.0,
        }

    def optimize(
        self,
        plan: Mapping[str, np.ndarray],
        obs: Mapping[str, Any],
        phase: Phase,
        contact: ContactEstimate,
    ) -> OptimizationResult:
        start = time.perf_counter()
        nominal = self._copy_plan(plan)
        best = nominal
        best_cost = float("inf")
        best_params: Dict[str, Any] = dict(self.candidates[0])
        evaluated = 0
        timed_out = False
        expected_contact = PHASE_SPECS[phase].expected_contact
        for i, params in enumerate(self.candidates):
            if i > 0 and (time.perf_counter() - start) > self.budget_s:
                timed_out = True
                break
            candidate = self._edit_plan(nominal, obs, params)
            if self.predictor is None:
                pred = self._default_prediction(contact)
            else:
                pred = dict(self.predictor(obs, candidate, phase, contact))
            defaults = self._default_prediction(contact)
            for key, value in defaults.items():
                pred.setdefault(key, value)
            cost = (
                -self.w_progress * float(pred["progress"])
                + self.w_contact * (float(pred["contact"]) - expected_contact) ** 2
                + self.w_violation * float(pred["violation"])
                + self.w_slip * float(pred["slip"])
                + self.w_uncertainty * float(pred["uncertainty"])
                + self.w_deviation * self._deviation(nominal, candidate)
                + self.w_smoothness * self._smoothness(candidate)
            )
            if float(pred["phase_valid"]) < 0.5:
                cost += self.w_invalid
            evaluated += 1
            if cost < best_cost:
                best_cost = cost
                best = candidate
                best_params = dict(params)
        if not math.isfinite(best_cost):
            best = nominal
            best_cost = float("inf")
            timed_out = True
        return OptimizationResult(best, best_params, float(best_cost), evaluated, timed_out)


OBS_DELTA_DEFAULT: Dict[str, List[int]] = {
    "observation.language": [0],
    "observation.images.cam_left_high": [0],
    "observation.images.cam_right_high": [0],
    "observation.images.cam_left_wrist": [0],
    "observation.images.cam_right_wrist": [0],
    "observation.state.left_arm": [0],
    "observation.state.right_arm": [0],
    "observation.state.left_ee_pose_gripper_base": [0],
    "observation.state.right_ee_pose_gripper_base": [0],
    "observation.state.left_gripper": [0],
    "observation.state.right_gripper": [0],
    "observation.state.lower_body": [0],
}

ACTION_DIMS = {
    "action.left_ee_pose_gripper_base": 6,
    "action.right_ee_pose_gripper_base": 6,
    "action.left_gripper": 1,
    "action.right_gripper": 1,
    "action.pivot": 7,
}


class C3PilotPolicy:
    """UniBot-V1 EE policy wrapper around a nominal VLA planner.

    base_plan(obs) must return a dict of official action arrays with a leading
    horizon H >= self.action_chunk_size; `meta.token` is added by this class.
    """

    def __init__(
        self,
        token: str,
        base_plan: Callable[[Mapping[str, Any]], Mapping[str, Any]],
        contact_estimator: Optional[ImplicitContactEstimator] = None,
        tracker: Optional[PhaseTracker] = None,
        ledger: Optional[ProgressLedger] = None,
        optimizer: Optional[ChunkOptimizer] = None,
        shield: Optional[ComplianceShield] = None,
        phase_head: Optional[Callable[[Mapping[str, Any]], Sequence[float]]] = None,
        verifier: Optional[Callable[[Mapping[str, Any]], Mapping[str, float]]] = None,
        action_chunk_size: int = 4,
        obs_delta_indices: Optional[Mapping[str, Sequence[int]]] = None,
        image_resize: Optional[Mapping[str, Sequence[int]]] = None,
        surprise_threshold: float = 0.45,
        slip_threshold: float = 0.55,
    ):
        if action_chunk_size < 1:
            raise ValueError("action_chunk_size must be >= 1")
        self._token = str(token)
        self._base_plan = base_plan
        self._contact_estimator = contact_estimator or ImplicitContactEstimator()
        self._tracker = tracker or PhaseTracker()
        self._ledger = ledger
        self._optimizer = optimizer or ChunkOptimizer()
        self._shield = shield or ComplianceShield()
        self._phase_head = phase_head
        self._verifier = verifier
        self.action_chunk_size = int(action_chunk_size)
        self._obs_delta_indices = {
            k: list(v) for k, v in (obs_delta_indices or OBS_DELTA_DEFAULT).items()
        }
        self._image_resize = {
            k: [int(x) for x in v] for k, v in (image_resize or {}).items()
        }
        self._surprise_threshold = surprise_threshold
        self._slip_threshold = slip_threshold
        self._feature_extractor = ContactFeatureExtractor()
        self._reset_runtime_state()

    def _reset_runtime_state(self) -> None:
        self._prev_snapshot: Optional[Mapping[str, Mapping[str, np.ndarray]]] = None
        self._last_target: Optional[Dict[str, np.ndarray]] = None
        self._cached_plan: Optional[Dict[str, np.ndarray]] = None
        self._last_phase: Optional[Phase] = None
        self._calls_since_plan = 0

    @property
    def metadata(self) -> Dict[str, Any]:
        return {
            "control_space": "ee",
            "obs_delta_indices": self._obs_delta_indices,
            "image_resize": self._image_resize,
            "action_chunk_size": self.action_chunk_size,
            "token": self._token,
        }

    def reset(self) -> None:
        self._tracker.reset()
        if self._ledger is not None:
            self._ledger.reset()
        self._reset_runtime_state()

    def _validate_plan(self, plan: Mapping[str, Any], min_horizon: int) -> None:
        for key, dim in ACTION_DIMS.items():
            if key not in plan:
                raise ValueError(f"base plan missing {key}")
            arr = np.asarray(plan[key], dtype=np.float32)
            if arr.ndim != 2 or arr.shape[1] != dim or arr.shape[0] < min_horizon:
                raise ValueError(f"{key} expects shape (H>={min_horizon}, {dim}), got {arr.shape}")
            if not np.all(np.isfinite(arr)):
                raise ValueError(f"{key} contains non-finite values")

    def _slice_plan(
        self,
        plan: Mapping[str, np.ndarray],
        start: int,
        stop: Optional[int] = None,
    ) -> Dict[str, np.ndarray]:
        out: Dict[str, np.ndarray] = {}
        for key in ACTION_DIMS:
            arr = np.asarray(plan[key], dtype=np.float32)
            out[key] = arr[start:stop].copy()
        return out

    def _last_target_from_chunk(self, chunk: Mapping[str, np.ndarray]) -> Dict[str, np.ndarray]:
        return {key: np.asarray(chunk[key][-1], dtype=np.float32).copy() for key in ACTION_DIMS}

    def get_action(self, obs: Mapping[str, Any]) -> Dict[str, Any]:
        T = self.action_chunk_size
        now = self._feature_extractor.snapshot(obs)
        feats = self._feature_extractor.features(now, self._prev_snapshot, self._last_target)
        contact = self._contact_estimator.estimate(feats)
        logits = self._phase_head(obs) if self._phase_head is not None else None
        phase_decision = self._tracker.update(contact, logits=logits)
        phase = phase_decision.phase

        ledger_changed = False
        if self._ledger is not None and self._verifier is not None:
            evidence = self._verifier(obs) or {}
            if evidence:
                ledger_changed = self._ledger.update(evidence)

        max_slip = max(contact.left.p_slip, contact.right.p_slip)
        need_replan = (
            self._cached_plan is None
            or self._cached_plan["action.pivot"].shape[0] < T
            or phase != self._last_phase
            or phase_decision.surprise > self._surprise_threshold
            or max_slip > self._slip_threshold
            or ledger_changed
        )
        if need_replan:
            nominal = self._base_plan(obs)
            self._validate_plan(nominal, T)
            self._cached_plan = {
                key: np.asarray(nominal[key], dtype=np.float32).copy() for key in ACTION_DIMS
            }
            self._calls_since_plan = 0

        assert self._cached_plan is not None
        optimization = self._optimizer.optimize(self._cached_plan, obs, phase, contact)
        chosen = optimization.plan
        self._validate_plan(chosen, T)
        shield_result = self._shield.apply(chosen, obs, phase, contact)
        safe_plan = shield_result.plan
        self._validate_plan(safe_plan, T)

        suffix = self._slice_plan(chosen, T)
        if shield_result.fallback or suffix["action.pivot"].shape[0] < T:
            self._cached_plan = None
        else:
            self._cached_plan = suffix
        self._calls_since_plan += 1

        action = self._slice_plan(safe_plan, 0, T)
        action["meta.token"] = self._token
        self._prev_snapshot = now
        self._last_target = self._last_target_from_chunk(action)
        self._last_phase = phase
        return action

```

## 4. 训练与弱监督流水线

### 4.1 数据与标签

1. **任务路径库**：从 32 个任务卡提取评分步骤与泛化/扰动字段，为每个任务标注阶段路径 $\pi_\tau$（允许循环），并拆出里程碑权重 $w_m$（作为官方步骤分的内部代理，不读取评测器内部状态）[S1][S5]。
2. **按臂事件切分**：对 32k 条演示逐帧计算夹爪开合停滞、EE 指令-响应残差、速度下降/转向与物体相对运动，自动提出 `PRE_CONTACT/GRASP/HOLD_CARRY/INSERT_SEAT/ARTICULATE/PLACE_RELEASE/RECOVER` 边界；人工抽检并修正歧义，尤其区分左右臂不同步阶段。found34 审计显示 10 任务未发 close、3 任务 0 次 verified hold、6 任务宽度标定失配，且 phase 多为百分位/盲计时器切分 [S9]；这些案例应作为反面样本和回归集。
3. **ICE 弱标签**：夹爪持续闭合并停滞、指令位移下 EE 速度/位移显著低于期望、物体随后随夹爪运动等作为接触/保持正样本；夹爪闭合到底仍无阻挡、EE 接近指令等作为负样本。滑移标签可由后续帧物体与夹爪相对位置突变/距离增大给出。标签是事件级弱标签，不要求力真值，且需按夹爪型号/负载/速度分层校准。
4. **验证器弱标签**：用离线 VLM/人工核验任务步骤是否完成，蒸馏为轻量 `verifier(obs)`；特别加入 `regressed` 负例（毛巾被翻开、拉链被拉开、物体被拿走），避免单调进度假设。
5. **预测器数据**：对每条演示构造当前状态特征、名义计划、候选编辑（增益/横移/偏航/夹爪延迟）及未来 $H$ 步的阶段跳转、接触水平、进度增量、滑移与动作可行性标签；按任务/物体切分，防止同任务近邻泄漏。

### 4.2 训练目标

- 接触/滑移头：加权 BCE/Focal（按事件稀有度与机器人/夹爪类型分层），加概率校准损失（Brier 或温度缩放后 ECE）。
- 相位头：事件切分伪标签上的交叉熵 + 边界邻域软标签 + 滞回一致性正则；左右臂各自输出或以双臂阶段张量建模。
- 预测器：阶段/进度/滑移/违规多任务损失；对预测过高置信样本加不确定度正则，并在交叉拟合折外数据上选择 RH-CPO 权重，避免“优化器利用预测器误差”。
- 联合训练以冻结视觉/VLA 特征为主，只训练小头；基座模仿损失可选保留，避免破坏基座语义能力。

### 4.3 离线选参与校准

- ICE：AUPRC、AUROC、ECE、分任务/分夹爪最差组召回；阈值由 held-out 事件集选择，不在测试任务上微调。
- 相位：按臂 macro-F1、边界 ±k 帧 F1、阶段转移合法性率、未知/低置信度覆盖率。
- PLL 验证器：每里程碑精确率/召回率、`regressed` 检出率、误报导致“跳步”的比例。
- RH-CPO：在离线回放上比较候选前后预测进度与真实未来进度；只有预测收益在折外回放稳定为正才启用该候选/权重，否则退回名义计划 + CAS。
- 部署预算：固定 30 ms 优化硬预算；在目标 CPU 上测 p50/p95，超时直接返回名义候选；延迟波动需连同官方接口要求监控 [S3]。

## 5. 评测与消融

### 5.1 离线评测（先筛后上真机）

- 回放演示与构造扰动（物体移位/拿走/翻开、夹爪失配、延迟执行）测试阶段、接触、滑移、账本与缓存协议。
- 指标：成功/步骤进度代理、里程碑保持率、恢复后提升、错误重规划率、护盾让位幅度、抖动/动作平滑度、预测校准与最差组 OOD 指标（leave-task-out / leave-object-out）。

### 5.2 真机与官方接口评测

- 主指标：官方任务成功率与步骤分 [S1]；辅指标：每任务步骤保持率、首次抓取/插入成功率、恢复成功率、`fallback` 触发率、重规划次数/成功率、推理延迟 p50/p95/波动、动作平滑与越界率 [S3]。
- 优先任务：插充电器、拔网线、拉拉链、拧瓶盖、叠毛巾、human 扰动相关任务（任务卡明确含 `human_*` 字段）[S5]。
- 必做消融：`base VLA` → `+ICE` → `+CAS` → `+RH-CPO` → `+PLL` → `C3-Pilot 全量`；另测候选数（1/3/9）、时间预算（10/30/100 ms）、相位头有无、缓存后缀复用/每块重规划、无任务 ID 语言检索/路径先验。任何离线增益若不能改善步骤分或显著增加延迟，应关闭该部件。

### 5.3 泛化与安全边界检查

- 按未见物体、位置移动、背景变化、人为拿走/移动设置分层测试；记录语言改写时路径检索是否失效，确保低置信度回退到通用阶段图而不是硬套错误任务模板。
- 安全检查：监控高接触+高不确定度回退率、持续顶压/超步长/异常姿态；明确 ICE 不是力传感器，CAS 只做位置层准柔顺，不能宣称碰撞/夹持力安全保证。

## 6. 资源预算与落地步骤

- **数据**：官方 32,000 条演示、169 小时 [S1]；单任务 `G1_Dex1_ColorArrangement` 约 1,533 episodes / 625,771 行 / 21.8 GB、4 路相机 480×640、30 fps，无 force/torque 字段 [S4]。全量需分片下载与冻结特征缓存；不要一次性把视频帧常驻内存。
- **训练/推理**：相位、接触、滑移、验证器与预测器建议先做冻结特征上的轻量 MLP/GRU（具体参数量与 GPU 时长需实测，不在本稿虚构）；在线额外开销主要是小头前向 + 9 个候选的纯 NumPy 编辑/代价 + CAS，必须控制在 30 ms 预算内，基座 VLA 前向仍是主要延迟。
- **落地顺序**：(1) 固化数据 schema、动作归一化、夹爪开合方向与关节/EE 标定；(2) 事件切分与弱标签抽检；(3) 训练/校准 ICE 与相位头；(4) 离线回放验证 CAS；(5) 接入预测器与 RH-CPO 并做延迟预算；(6) 接入 verifier/PLL 与恢复状态机；(7) 官方接口打包与多端口隔离测试；(8) 优先接触任务小规模真机评测，再扩到扰动/泛化分层。
- **工程缺口（诚实列出）**：当前代码未包含机器人运动学/工作空间限位、欧拉角 wrap-around、夹爪最小值/最大值标定、完整恢复状态机与自动 `RECOVER` 触发、任务路径检索器、训练脚本及官方打包目录；`ContactFeatureExtractor` 暂未使用视觉特征，视觉相对运动特征需在后续加入并验证。`C3PilotPolicy` 的 `phase_head`、`verifier`、`predictor` 均为注入接口，当前仅提供规则/冷启动实现用于接口联调。

## 7. 已执行的验证与结果

- 语法检查：在带 NumPy 2.5.4 的 `workspace/.pylibs` 环境下执行 `python -m py_compile /tmp/opencode/c3pilot.py`，通过。
- stub 冒烟测试：构造 4 路图像、语言、左右臂关节/EE/夹爪与下半身状态及 12 步名义计划，`C3PilotPolicy(action_chunk_size=4).get_action(obs)` 返回：
  - `action.left_ee_pose_gripper_base`: `(4, 6)`
  - `action.right_ee_pose_gripper_base`: `(4, 6)`
  - `action.left_gripper` / `action.right_gripper`: `(4, 1)`
  - `action.pivot`: `(4, 7)`，且保留 `meta.token`
- 修复记录：初版 `ChunkOptimizer._edit_plan` 的横向编辑把 2 维偏移错误广播到 3 维位置并丢弃 y 分量，导致 `ValueError`；已改为 `target[:, :2] += ramp * lateral.reshape(1, 2)`，重新编译并跑通上述冒烟测试。
- 冒烟测试还验证：`ProgressLedger.update` 能由 verified 变为 regressed（进度从 1/3 降为 0）；`PhaseTracker` 能消费 8 维 logits 并输出阶段、置信度与 surprise。
- 尚未执行：真实训练、官方数据回放、延迟基准、真机评测；因此当前结果仅证明接口形状/基本逻辑可运行，不构成算法有效性证据。

## 8. 已知风险与回退

- **代理失真**：跟踪残差受增益、摩擦、负载、柔性物体与夹爪标定影响；ICE 误判会导致 CAS “该顶不顶”或自由空间无端让位。回退：高不确定度保持/回撤、跨本体归一化、held-out 校准、优先保守策略。
- **预测器投机**：RH-CPO 可能利用预测误差选择少动/慢动轨迹。回退：进度项、偏离/平滑正则、不确定度惩罚、折外验证与默认关闭预测器候选。
- **缓存过期**：执行延迟或人为扰动可能使后缀计划过期。回退：每块新鲜观测事件检查，相位/接触/账本异常即重规划，护盾回退时强制清缓存。
- **相位/左右臂不同步**：当前实现取两侧最大接触并共享一个阶段；双手异步任务需扩展为按臂阶段与双臂约束，否则可能误触发恢复。
- **无真实力安全**：无官方力/力矩通道 [S3][S4]，任何接触代理都不能替代硬件力限幅或安全认证；若真机出现持续顶压/异常，应关闭 CAS/RH-CPO 增强退回基座 + 保守停止。

## 9. 来源

来源编号与检索日期（**2026-12-27**）同想法区 S1–S10：

- [S1] <https://unibot.unitree.com/challenges.html>；[S2] <https://unibot.unitree.com/leaderboard.html>（榜单为 Coming Soon，遮罩内容为随机占位，未采信具体分数）。
- [S3] <https://github.com/unitreerobotics/unibot_submission>；[S4] <https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset> 与 <https://huggingface.co/datasets/unitreerobotics/G1_Dex1_ColorArrangement>。
- [S5] 任务卡示例：<https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json>、<https://unibot.unitree.com/tasks_v2/plug_charger/info.json>、<https://unibot.unitree.com/tasks_v2/fold_towel/info.json>。
- [S6] <https://allenai.org/blog/molmoact2>；[S7] <https://arxiv.org/abs/2605.30877>；[S8] <https://arxiv.org/abs/2602.15922>；[S9] <https://github.com/palontologist/unibot-muscle-memory>；[S10] <https://huggingface.co/Spirit-AI-robotics/Spirit-v1.5>。
<!-- ARTIFACT:END -->
