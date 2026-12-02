<!-- IDEA:START -->
**灵感词**：通用操作、放置

**继承关系**：本轮（DVR-v43）继承 DVR-v42 的「LLM 计划-技能-本体三角接地认证」（LPE-Tri：LPGA/CVC/PHA/EVA/LPG-Cert/LPTG、硬门 66、A82–A85、命题 139–144、定理 28、R278–283），把它从「在给定任务、给定技能库、给定本体下认证一条计划」推进到**「通用操作策略在开放任务分布与放置目标集上的覆盖认证」**：被认证的对象不再是某条计划的某次采样结果，而是**任务覆盖 → 目标规格 → 放置物理接地 → 后效可供性**的整条泛化链。新构思：**通用操作-放置覆盖认证（Generalist Manipulation–Placement Coverage Certification, GMPC）**：把「通用覆盖域」Ω_gen、「目标规格域」Ω_goal、「放置物理接地域」Ω_place、「后效可供性域」Ω_aff 设为四个新的可审计对象，并把「长尾/组合未覆盖」的通用腔隙 U_gen、「语言→目标集歧义」的目标腔隙 U_goal、「目标集未被覆盖/非稳定/未沉降」的放置腔隙 U_place、「放置破坏未来可用性」的后效腔隙 U_aff 单独记账。本轮编号自 IP-667、命题 145、定理 29、公理 A86、R284 顺延。

v42 已把「LLM 是确定性编译器」「上下文固定」「单一固定本体」「单步即安全」四个默认真拿掉。但 v42 仍隐含四个默认：(D1) **任务分布是给定的、有限的，认证只对给定计划负责**——「通用」这个量词从未进入证书；(D2) **技能前提 P_j 足以刻画放置成功**——放置的「成功」被当成一个点或一次检查，而不是一个目标集上的性质；(D3) **放置是任务终点**——放完即结束，不改变未来可供性；(D4) **基准成功≈部署成功**——评测样本与部署同分布、无泄漏、无组合外推。通用操作打破 D1、D4：一个「通用」策略是对**开放任务/物体/容器/关系/场景分布**的声明，其正确性单位是**分层覆盖**与**能力边界**，平均值会被头部任务掩盖长尾失败；组合外推（新物体×新容器×新关系）在 i.i.d. 基准上几乎不可见。放置打破 D2、D3：放置的语义目标是一个**集合**（「放在架子上」对应一片可行终态），成功还要求**支撑、稳定、沉降、无碰撞**，且放置会把世界改写成下一步的前提——它可能堵住抽屉、遮住把手、让物体未来不可达。于是一个通用策略可以在基准混合分布上高分、在采样到的某个放置终态上通过、v42 的 LPGA/CVC/PHA/EVA 全绿，却在**部署长尾组合**或**目标集的另一片区域**或**沉降后/下一步**静默失败。

于是 v43 要命名的新盲区是：**通用性被平均成功率冒充、放置成功被单点采样冒充；策略在基准混合分布与某个采样终态上通过，却在部署长尾组合上、在目标集的未采样区域里、在沉降与后续任务中被物理世界静默否决；这些失效不落在 v42 的任何一条计划-技能-本体证据链里，LPGA/CVC/PHA/EVA/LPG-Cert/LPTG 全部显示绿色。**

**直觉与动机**：

1. **「通用操作」→ 通用性不是平均成功率，而是覆盖率加拒答**：直觉上，一个策略在很多任务上平均分高就叫通用。但部署分布是分层的：常见物体/常见容器构成头部，长尾物体、罕见关系、特殊场景构成尾部；平均值由头部支配，尾部失败被稀释到看不见。更关键的是，一个没有**拒答能力**的策略对任意输入都输出动作，因此「通用」是一个无界声明：测试集之外它仍会自信地动，而没有任何证据覆盖那里。v43 的 **通用覆盖审计器 GCA（Generalist Coverage Auditor）** 把部署任务离散为分层 `σ=(物体, 容器, 关系, 场景)`，对每层用留出集估计成功率的置信下界 `LCB_σ`，要求按部署质量加权覆盖率 `Cov=Σ_{σ:LCB_σ≥1-ε_gen} μ_σ ≥ 1-ε_cov`，并同时认证 OOD 拒答的漏放率与误拒率。关键洞见：**通用 = 有证据的覆盖 + 无证据时的拒答；缺任一项，「通用」就退化为「在基准上平均表现好」。**

2. **「通用操作」→ 组合泛化是独立维度，不能被 i.i.d. 采样平均掉**：直觉上，见过足够多物体和容器，新组合自然能做。但泛化的难点恰在**组合**：见过的物体配没见过的容器、见过「放进」配没见过的「叠在」、同一关系在新场景下几何含义变化；i.i.d. 基准按边际分布采样，组合长尾几乎抽不到。v43 的 **组合泛化审计器 CGA（Compositional Generalization Auditor）** 强制做**组合留出**：物体留出、容器留出、关系留出、以及最难的叉积留出（物体×容器×关系），对每个组合单元给出覆盖率，并要求组合税 `T_comb` 显式入账。关键洞见：**边际通过不蕴含组合通过；组合空间随维度相乘，样本量随维度指数稀释。**

3. **「放置」→ 成功是一个目标集上的测度，不是一个采样点**：直觉上，「把杯子放到架子上」只要杯子最后在架子上就算成功。但「架子上」是一片可行终态集合，其中有些位置悬空、有些压到边缘、有些挡住其他物品；在集合里采一个点检查，只证明了测度为零的证据。v43 的 **放置接地审计器 PGA（Placement Grounding Auditor）** 把放置目标写成可行终态集 `𝒳*(o,r,ρ,w)`，要求**目标集覆盖** `μ(𝒳* ∩ Ω_place)/μ(𝒳*) ≥ 1-ε_place`，并用边界搜索与不稳定孤岛对抗搜索专门找「采样点都在稳定区、但集合中存在大片不稳定区」的情形。关键洞见：**对目标集采样成功，只说明策略命中了某个幸运点；证书必须对目标集的测度负责。**

4. **「放置」→ 稳定是带不确定性的鲁棒平衡，不是名义构型**：直觉上，物体静止在那里就是稳的。但名义静止可能只在恰好位姿下成立：物体质心投影在支撑多边形边缘、夹爪释放扰动、桌面摩擦估计偏差、物体质量/形状不确定，都会让「名义稳定」在扰动域内倾覆；放置还有**沉降过程**，松手后需要一段时间收敛，期间可能滑移或滚落。v43 的 PGA 给稳定加**裕度**与**扰动域**：要求名义构型在 `B_δ` 扰动下仍收敛到满足 `S_place` 的终态，且支撑裕度 `m(x_T) ≥ m_min`；沉降时间也计入视界。关键洞见：**「看起来稳」不等于「在真实不确定性下稳」；稳定是带扰动半径和裕度的谓词。**

5. **「放置」→ 目标规格本身要先接地，语言→目标集是另一个接缝**：直觉上，「放在旁边」「放稳一点」语义清楚。但「旁边」是相对哪个坐标系、多近算旁边、「稳」是允许轻微倾斜还是必须水平；同一句话在不同场景、不同用户下对应不同的目标集。通用策略往往用语言条件化，目标规格的歧义会直接变成放置目标集的歧义。v43 的 **目标规格审计器 GSA（Goal Specification Auditor）** 估计 `P(𝒳* | p,o,r)` 的歧义 `σ_goal`，要求要么歧义有界，要么用**保守放大** `𝒳⁺ ⊇ 𝒳*_true` 后仍能通过放置认证，要么主动澄清。关键洞见：**放置不是「执行一个已知目标」，而是「先把语言目标变成可认证的集合」；放大与澄清是两种合法的降险路径。**

6. **「放置」→ 放置是改写下一次任务前提的动作，必须审后效**：直觉上，放完就完成任务。但把杯子放在微波炉门前、把刀放在砧板中央、把箱子堆在通道口，都满足「放在指定位置」，却破坏了下一次抓取、开门、通行或识别的可供性。放置的后果不是终态本身，而是**终态赋予未来任务的可达性**。v43 的 **后效可供性审计器 FAA（Future-Affordance & Accessibility Auditor）** 对未来任务集 `𝒯_future` 计算可达/可抓/可开/可视的潜力 `A(x_T,t)`，要求 `min_{t∈𝒯_future} A(x_T,t) ≥ a_min`，并显式检查遮挡与通道占用。关键洞见：**放置是「给未来写前提」，只认证当前成功的放置证书是不完整的。**

**关键洞见**：

- **A86（通用覆盖与拒答）**：通用策略 `π_gen` 在部署分布 `P_dep` 上被认证，当且仅当 (a) 每个质量不可忽略的任务层 `σ` 在留出集上的成功率置信下界 `LCB_σ ≥ 1-ε_gen`；(b) 组合留出（物体/容器/关系/叉积）被覆盖或被显式排除；(c) OOD 拒答在阈值下的漏放率 `≤ ε_ood` 且误拒率 `≤ ε_refuse`；(d) 评测描述子与部署描述子无泄漏、同口径。否则该层进入 U_gen，不得继承任何「通用」声明。
- **A87（放置目标集接地）**：放置认证的对象是可行终态集 `𝒳*(o,r,ρ,w)` 上的测度，而非单点；当 `μ(𝒳* ∩ Ω_place)/μ(𝒳*) ≥ 1-ε_place` 且每个 `x_T∈Ω_place` 满足 `SemGoal ∧ Support ∧ RobustStable_{δ,m_min} ∧ ¬Collision` 时称放置接地；否则差集进入 U_place。
- **A88（目标规格良定义）**：指令 `p` 到目标集的后验 `P(𝒳*|p,o,r)` 必须歧义有界，或存在可认证的保守放大 `𝒳⁺ ⊇ 𝒳*_true`（概率 `≥1-ε_goal`），或已触发澄清；否则进入 U_goal。
- **A89（放置后效可供性）**：对每个 `x_T∈Ω_place` 与未来任务 `t∈𝒯_future`，要求 `A(x_T,t) ≥ a_min`，并满足关键表面非遮挡与通道非占用；否则进入 U_aff。
- **通用 ≠ 平均高成功率**：通用性是覆盖声明，必须按部署质量加权并给置信下界；平均分数会被头部任务掩盖尾部。
- **通用 = 覆盖 + 拒答**：没有拒答的通用策略对任意 OOD 输入都静默输出，「通用」不可证伪；拒答率必须进证书。
- **放置的成功是一个集合**：单点采样是测度零证据；证书必须对目标集测度负责，并用对抗搜索找不稳定孤岛。
- **稳定 = 名义 + 扰动域 + 沉降**：名义静止不是稳定，需鲁棒平衡裕度与松手后的收敛。
- **目标规格是独立接缝**：语言→目标集的歧义会产生「语义对、集合错」的放置；放大与澄清是两种合法路径。
- **放置非终态**：放置改写下一次任务的前提，必须审后效可供性，否则「成功」会以未来失败为代价。
- **组合税不可压缩**：组合空间相乘，i.i.d. 采样无法替代组合留出；`T_comb` 与 `T_gen` 不可省。
- **四税同构**：`T_gen、T_goal、T_place、T_aff` 与 v42 的 `T_plan、T_ctx、T_comp、T_emb` 及 v41 各税同构，均不可压缩。

**本轮最大风险**：**通用覆盖与放置目标集的联合静默失效**——策略在基准混合分布上高分、在采样到的放置终态上通过、v42 计划全部接地，却在部署长尾组合上、在目标集未采样区域里、在沉降扰动下或下一步可供性上失败；该失效不在任何单层证书中，v42 的 LPGA/CVC/PHA/EVA/LPG-Cert/LPTG 全部显示绿色，而基准平均值与单点成功掩盖了它。

**新灵感词子轮（待抽，仅备张力）**：若下一轮抽到 **「可变形物体与柔性操作」**（目标集与稳定谓词从刚体 SE(3) 变为形变构型，支撑/稳定/沉降语义整体改写）或 **「开放词汇目标与语言指代」**（目标规格从有限关系集变为开放词表与指代消解，`σ_goal` 与 `P_dep` 同时开放），将检验 GSA 的目标集后验、PGA 的稳定谓词、GCA 的分层覆盖与 FAA 的后效模型。

**结尾一句话**：本轮最大的风险是——证书把「基准平均分高 + 某个放置终态通过」当成「通用放置安全」，而失效恰恰发生在未覆盖的长尾组合与未采样的目标区域：通用性未覆盖、组合未通过、目标集未接地、后效未审查，四者都不会触发任何既有检查项。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（DVR-v43 基于 DVR-v42）

### 0.1 新增核心模块（DVR-v43）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v42） |
|---|---|---|---|
| IP-667 | Generalist Coverage Auditor (GCA) | 通用/统计 | 把「通用」从平均成功率升级为**分层覆盖 + 组合留出 + OOD 拒答**：按 `σ=(物体,容器,关系,场景)` 分层，对每层给成功率置信下界 `LCB_σ`，按部署质量加权覆盖率；输出通用覆盖域 $\Omega_{gen}$、通用腔隙 $U_{gen}$、通用税 $T_{gen}$；含基准泄漏/组合外推红队 |
| IP-668 | Goal Specification Auditor (GSA) | 语言/目标 | 把「放置目标」从单点/单关系升级为**目标集后验**：估计 $P(\mathcal{X}^\star\mid p,o,r)$ 的歧义 $\sigma_{goal}$，要求歧义有界、保守放大可认证或主动澄清；输出目标规格域 $\Omega_{goal}$、目标腔隙 $U_{goal}$、目标税 $T_{goal}$；含指代/关系/量词歧义红队 |
| IP-669 | Placement Grounding Auditor (PGA) | 放置/物理 | 把放置成功从**单点采样**升级为**目标集测度覆盖 + 鲁棒稳定 + 沉降**：对 $\mathcal{X}^\star$ 做覆盖估计与不稳定孤岛对抗搜索，检查支撑裕度、扰动域收敛、释放后沉降；输出放置接地域 $\Omega_{place}$、放置腔隙 $U_{place}$、放置税 $T_{place}$ |
| IP-670 | Future-Affordance & Accessibility Auditor (FAA) | 后效/可供性 | 把放置从「终点」改为「下一次任务的前提」：对未来任务集计算可达/可抓/可开/可视潜力 $A(x_T,t)$，检查遮挡与通道占用；输出后效可供性域 $\Omega_{aff}$、后效腔隙 $U_{aff}$、后效税 $T_{aff}$ |
| IP-671 | Generalist–Placement Composite Certificate (GPG-Cert) | 验证/准入 | 聚合 GCA/GSA/PGA/FAA 与 v42 的 LPG-Cert，输出 $I_{gpg\_clean}$、$\gamma_{gpg}$、$cert_{gpg}$ |
| IP-672 | Generalist–Placement Train-Certify Gate (GPGG) | 审计/准入 | 在 LPTG 之上叠加通用覆盖门、目标规格门、放置目标集门、后效门；要求 GMPC 链式校验；硬门 67 |

### 0.2 v42 模块的增量修订（改进而非替换）

| 模块 | v42 形态 | v43 修订 | 吸收的灵感 |
|---|---|---|---|
| IP-661 LPGA | 对计划步 $g_j$ 检查前提 $P_j(\hat x_t,w_t,\kappa_{emb})$ | 放置步的前提扩展为**目标集覆盖**：`PlaceGoalCovered(Π(g)_j, 𝒳*, ε_place)`；单点可行不再足够 | 放置目标集 |
| IP-662 CVC | 上下文指纹与版本三元组 | 增加**评测/部署描述子一致性**：基准任务描述子与部署任务描述子的口径与重叠必须进证书，泄漏即 $U_{gen}$ | 通用评测泄漏 |
| IP-663 PHA | 视界 $N_{max}$ 由 $\epsilon_{step}$ 收缩 | 沉降时间 $T_{settle}$ 与后效可达性检查计入步预算；放置后效失败视为条件失效，计入 $\epsilon_{step}$ 的耦合修正 | 放置沉降/后效 |
| IP-664 EVA | 本体 $\kappa_{emb}$ 写入前提 | 增加**通用技能跨本体覆盖**：同一通用技能在目标本体上的分层覆盖必须重新估计，而非只查技能证书覆盖域 | 通用跨本体 |
| IP-665 LPG-Cert | 五分量聚合 | 扩展为九分量：新增 $gen\_ok,goal\_ok,place\_ok,aff\_ok$，并与原五分量做联合清洁判定 | 通用+放置 |
| IP-666 LPTG | 硬门 66 | 被 IP-672 继承；新增通用/目标/放置/后效四门与四项税 | 通用+放置 |

### 0.3 上级模块适配表（v42 → v43）

| 上级模块 | v43 适配 |
|---|---|
| IP-649 Cavity_C | $\rho_{cav}$ 在 v42 十项基础上再拆为 $\rho_{gen},\rho_{goal},\rho_{place},\rho_{aff}$ 分别报告，总计十四项 |
| IP-650 NDS-Cert | 域偏移方向集扩展出「任务分布偏移」「组合偏移」「目标集偏移」「后效偏移」四类 |
| IP-651 CITCG | 独立性判定扩展为**评测独立性**（基准构造方 ≠ 部署方 ≠ 认证方）、**目标规格独立性**（指令/目标提供方 ≠ 证书签发方）与**后效独立性**（未来任务定义方 ≠ 放置执行方） |
| IP-652 ISA | 语义绑定域从「指令+上下文+计划」再扩展出**目标集** $\mathcal{X}^\star$：语义可接受性、计划可执行性、目标集可认证性三者分离 |
| IP-653 DPSA | 标注区间从物理可行性扩展为**放置成功集与稳定裕度**：标注者需对目标集边界与 $m(x_T)$ 给区间，并标注「语义成功但后效失败」样本 |
| IP-654 IDCC | 污染检测扩展到**基准泄漏**：训练/评估描述子与部署描述子的近似重复、组合重叠需在任务描述子空间检测 |
| IP-655 IGTCG | 准入条件追加通用覆盖、目标规格、放置目标集、后效可供性；总税单追加 $T_{gen},T_{goal},T_{place},T_{aff}$ |

## 1. 增量符号体系（DVR-v43）

### 1.1 新增符号

| 符号 | 含义 |
|---|---|
| $\pi_{gen}$ | 通用操作策略/技能（可由 v42 的 LLM 计划层与技能库组合而成），输入任务实例输出动作 |
| $\sigma=(o,r,\rho,\text{scene})$ | 任务层：物体 $o$、容器/目标物 $r$、关系 $\rho$、场景 $\text{scene}$ |
| $\Sigma$ | 任务层空间（开放，但认证时取有限划分） |
| $\mu_\sigma$ | 部署分布 $P_{dep}$ 在层 $\sigma$ 上的质量；$\sum_\sigma \mu_\sigma=1$ |
| $P_{dep},P_{bench},P_{train}$ | 部署/基准/训练任务分布 |
| $LCB_\sigma(n_\sigma,\delta)$ | 层 $\sigma$ 上用 $n_\sigma$ 个留出样本得到的成功率置信下界（如 Clopper–Pearson / Hoeffding） |
| $\varepsilon_{gen},\varepsilon_{cov}$ | 层内允许失效上界、允许未覆盖部署质量 |
| $\mathrm{Cov}(\pi_{gen})$ | 分层加权覆盖率 $\sum_{\sigma:LCB_\sigma\ge 1-\varepsilon_{gen}}\mu_\sigma$ |
| $g(z),\alpha_{ood}$ | OOD/拒答评分与拒答阈值；$\mathrm{FAR}_{ood},\mathrm{FRR}_{ood}$ 为漏放率/误拒率 |
| $\mathcal{X}^\star(o,r,\rho,w)$ | 放置的可行终态集（满足语义关系的终态位姿集合，$\subseteq SE(3)$ 或构型空间） |
| $x_T$ | 放置终态（物体最终位姿/构型） |
| $\mathrm{SemGoal}(x_T;o,r,\rho,w)$ | 语义关系谓词（在/上/内/旁/叠/居中…） |
| $\mathrm{Support}(x_T),\mathrm{Collision}(x_T)$ | 支撑与碰撞谓词 |
| $m(x_T)$ | 稳定裕度（质心投影到支撑多边形边界的最小距离/归一化能量裕度） |
| $B_\delta(x_T)$ | 位姿/质量/摩擦不确定性的扰动域（半径 $\delta$） |
| $\mathrm{RobustStable}_{\delta,m_{min}}(x_T)$ | 在 $B_\delta$ 扰动下仍收敛到满足 $\mathrm{S}_\mathrm{place}$ 且 $m\ge m_{min}$ 的终态 |
| $T_{settle}(x_T)$ | 松手后达到稳定判据的沉降时间 |
| $\mathrm{S}_{place}(x_T)$ | $\mathrm{SemGoal}\wedge\mathrm{Support}\wedge\mathrm{RobustStable}\wedge\neg\mathrm{Collision}$ |
| $\mu(\mathcal{X}^\star)$ | 目标集的测度（体积/面积/离散计数，需声明口径） |
| $\Omega_{place},U_{place}$ | 放置物理接地域与放置腔隙（不稳定、悬空、未沉降、碰撞、覆盖不足） |
| $\sigma_{goal}$ | 指令→目标集后验的歧义度（熵或期望对称差） |
| $\mathcal{X}^+$ | 保守放大目标集，满足 $\Pr[\mathcal{X}^\star_{true}\subseteq\mathcal{X}^+]\ge 1-\varepsilon_{goal}$ |
| $\Omega_{goal},U_{goal}$ | 目标规格域与目标腔隙 |
| $A(x_T,t)$ | 终态 $x_T$ 对未来任务 $t$ 的可供性/可达性潜力 $\in[0,1]$ |
| $\mathcal{T}_{future}$ | 部署声明的未来任务集（必须显式，不得默认任意任务） |
| $a_{min}$ | 后效可供性下界 |
| $\Omega_{aff},U_{aff}$ | 后效可供性域与后效腔隙 |
| $T_{gen},T_{goal},T_{place},T_{aff}$ | 通用税、目标税、放置税、后效税 |
| $\varepsilon_{place},\varepsilon_{aff},\varepsilon_{goal}$ | 放置目标集覆盖预算、后效失效预算、目标规格歧义预算 |
| $I_{gpg\_clean},\gamma_{gpg}$ | GMPC 联合清洁指示器与联合污染率 |
| $cert_{gen},cert_{goal},cert_{place},cert_{aff},cert_{gpg}$ | v43 四个子证书与联合子证书 |
| GPGG | Generalist–Placement Train-Certify Gate（硬门 67） |

### 1.2 继承符号（要点复述，未变部分）

$G(p,ctx;\theta_G),p,ctx,g,\mathcal{G},\mathcal{K},\Pi,\kappa_{emb},\hat x_t,w_t,P_j,H_{pre},\Omega_{plan},U_{plan},\sigma_{plan},\mathsf{FP},U_{ctx},\epsilon_{step},\rho_{max},N_{max},U_{comp},U_{emb},T_{plan},T_{ctx},T_{comp},T_{emb},\mathrm{PRG},I_{lpg\_clean},\gamma_{lpg},cert_{plan},cert_{ctx},cert_{comp},cert_{eva},cert_{lpg}$；以及 v41 的触觉/微调/云边符号与 $\Omega_{instr},U_{instr},U_{spec},\mathrm{Sign}(\cdot)$。

## 2. 形式化定义（DVR-v43）

**定义 A86（通用覆盖与拒答，Generalist Coverage & Refusal）**：
设任务层空间 $\Sigma$ 与部署质量测度 $\mu$，留出集 $\mathcal{D}_{hold}$（与训练/评测均隔离），通用策略 $\pi_{gen}$，层内失效预算 $\varepsilon_{gen}$、覆盖预算 $\varepsilon_{cov}$。对每层 $\sigma$，令 $\hat p_\sigma$ 为 $\pi_{gen}$ 在 $\mathcal{D}_{hold}\cap\sigma$ 上的经验成功率，$LCB_\sigma=\hat p_\sigma-\sqrt{\ln(1/\delta)/(2n_\sigma)}$。定义通用覆盖域
$$\Omega_{gen}=\Big\{\sigma\in\Sigma:\ \mu_\sigma\ge \mu_{min},\ LCB_\sigma\ge 1-\varepsilon_{gen},\ \mathrm{CompOK}(\sigma),\ \mathrm{LeakOK}(\sigma)\Big\}$$
其中 $\mathrm{CompOK}$ 要求该层所属的组合留出单元（物体留出、容器留出、关系留出、叉积留出）均通过；$\mathrm{LeakOK}$ 要求基准描述子与部署描述子无不可接受的重叠。称 $\pi_{gen}$ 在 $P_{dep}$ 上**通用认证**，当且仅当
1. $\mathrm{Cov}(\pi_{gen})=\sum_{\sigma\in\Omega_{gen}}\mu_\sigma\ \ge\ 1-\varepsilon_{cov}$；
2. OOD 拒答：存在阈值 $\alpha_{ood}$ 使 $\mathrm{FAR}_{ood}\le\varepsilon_{ood}$ 且 $\mathrm{FRR}_{ood}\le\varepsilon_{refuse}$；
3. 对 $\sigma\notin\Omega_{gen}$，策略在运行时**必须拒答或降级**到已认证的保守子策略。
定义通用腔隙 $U_{gen}=\{\sigma:\mu_\sigma\ge\mu_{min}\}\setminus\Omega_{gen}$。**注意**：「通用」是对 $(\Omega_{gen},\alpha_{ood})$ 的联合声明，不是对全部输入的声明。

**定义 A87（放置目标集接地，Placement Goal-Set Grounding）**：
对任务 $(o,r,\rho,w)$，定义可行终态集 $\mathcal{X}^\star=\{x_T:\mathrm{SemGoal}(x_T;o,r,\rho,w)=\text{true}\}$，并在其上取测度 $\mu$（Lebesgue 体积或离散网格计数，须在证书中声明）。定义放置物理接地域
$$\Omega_{place}=\{x_T\in\mathcal{X}^\star:\ \mathrm{Support}(x_T)\wedge\neg\mathrm{Collision}(x_T)\wedge\mathrm{RobustStable}_{\delta,m_{min}}(x_T)\wedge T_{settle}(x_T)\le T_{settle}^{max}\}$$
称放置对 $(o,r,\rho,w)$ **接地**，当且仅当
$$\frac{\mu(\mathcal{X}^\star\cap\Omega_{place})}{\mu(\mathcal{X}^\star)}\ \ge\ 1-\varepsilon_{place}.$$
若目标集为连续流形，则要求上述比值在部署 $w$ 的认证集上一致成立，并用边界/不稳定孤岛对抗搜索给出下界。定义放置腔隙 $U_{place}=\mathcal{X}^\star\setminus\Omega_{place}$（覆盖不足即 $U_{place}$ 质量超预算）。**注**：在 $\mathcal{X}^\star$ 中采一个点并检查 $\mathrm{S}_{place}$，只证明了一个零测集上的性质，不构成定义 A87 的接地。

**定义 A88（目标规格良定义，Goal Specification Well-posedness）**：
设指令 $p$、物体 $o$、容器 $r$，令 $P(\mathcal{X}^\star\mid p,o,r)$ 为语言→目标集的后验（由解析器、指代消解与场景先验诱导）。定义歧义
$$\sigma_{goal}(p)=\mathbb{E}_{P}\big[\mu(\mathcal{X}^\star\triangle \bar{\mathcal{X}}^\star)\big]/\mu(\bar{\mathcal{X}}^\star)$$
其中 $\bar{\mathcal{X}}^\star$ 为后验中位目标集。称 $p$ 的目标规格**良定义**，当且仅当以下之一成立：
1. $\sigma_{goal}(p)\le\varepsilon_{goal}$ 且 $\Pi_{goal}(p)$ 单点绑定到一个目标集；
2. 存在保守放大 $\mathcal{X}^+$ 使 $\Pr[\mathcal{X}^\star_{true}\subseteq\mathcal{X}^+]\ge 1-\varepsilon_{goal}$，且放置认证 A87 在 $\mathcal{X}^+$ 上成立（更大集合仍需覆盖，故不会放水）；
3. 已触发澄清且澄清后的目标集满足 1 或 2。
否则 $p$ 进入 $U_{goal}$，云端计划证书对该指令无效。

**定义 A89（放置后效可供性，Post-placement Affordance）**：
设部署声明的未来任务集 $\mathcal{T}_{future}$，可供性模型 $A(x_T,t)\in[0,1]$，下界 $a_{min}$。称终态 $x_T$ **后效安全**，当且仅当
$$\forall t\in\mathcal{T}_{future}:\ A(x_T,t)\ge a_{min}\ \wedge\ \mathrm{OcclusionOK}(x_T)\ \wedge\ \mathrm{PassageOK}(x_T).$$
定义后效可供性域 $\Omega_{aff}=\{x_T\in\Omega_{place}:\ x_T\ \text{后效安全}\}$，后效腔隙 $U_{aff}=\Omega_{place}\setminus\Omega_{aff}$。称放置**后效认证**，当且仅当 $\mu(U_{aff})/\mu(\mathcal{X}^\star)\le\varepsilon_{aff}$。若 $\mathcal{T}_{future}$ 未被显式声明，则默认只承认空集，禁止声称后效安全。

## 3. 关键算法骨架（新增 IP-667~IP-672，含 v42 修订片段）

### IP-667 GCA（每轮/部署前 + 上线后抽样；通用覆盖与拒答）

```
Algorithm: GCA_Audit
Input: 通用策略 π_gen, 部署描述子 P_dep, 任务层划分 Σ, 留出集 D_hold,
       基准集 D_bench, 训练描述子 D_train, 阈值 ε_gen, ε_cov, ε_ood, ε_refuse,
       置信参数 δ, 组合留出生成器 CompSplit, OOD 套件 OODSuite
Output: Ω_gen, U_gen, Cov, T_gen, cert_gen

1.  D_hold ← Isolate(D_hold)                        // 与 D_train/D_bench 无重叠、无近重复
2.  Leak ← DescLeak(D_bench, D_train, P_dep)        // 描述子泄漏/口径不一致
3.  Ω_gen ← ∅; U_gen ← ∅
4.  for each 层 σ in Σ with μ_σ ≥ μ_min:
5.      n_σ ← AdaptiveBudget(σ, VarEst(σ))          // 长尾层更多样本
6.      p̂_σ ← SuccessRate(π_gen, D_hold ∩ σ)
7.      LCB_σ ← p̂_σ - sqrt(ln(1/δ)/(2n_σ))
8.      comp_ok ← ∀ c in CompSplit(σ): CompCovered(π_gen, c)   // 物体/容器/关系/叉积留出
9.      leak_ok ← ¬Leak(σ)
10.     if LCB_σ ≥ 1-ε_gen and comp_ok and leak_ok: Ω_gen.add(σ)
11.     else: U_gen.add((σ, LCB_σ, comp_ok, leak_ok))
12. Cov ← Σ_{σ∈Ω_gen} μ_σ
13. // OOD 拒答校准：在阈值上同时约束漏放与误拒
14. α_ood ← CalibrateRefusal(π_gen, OODSuite, ε_ood, ε_refuse)
15. refusal_ok ← (FAR_ood ≤ ε_ood) ∧ (FRR_ood ≤ ε_refuse)
16. if Cov < 1-ε_cov: U_gen.add("coverage-shortfall")
17. T_gen ← τ_gen·(1-Cov) + τ_gen2·LeakRate + τ_gen3·(1-refusal_ok)
18. cert_gen ← Sign(Ω_gen, U_gen, Cov, LCB 向量, α_ood, FAR_ood, FRR_ood,
                     D_hold_hash, P_dep_hash, D_train_hash)
19. return Ω_gen, U_gen, Cov, T_gen, cert_gen
```

### IP-668 GSA（每次指令接地；目标规格）

```
Algorithm: GSA_Audit
Input: 指令 p, 物体 o, 容器 r, 场景 w, 目标解析器 Parse,
       指代/关系先验 Prior, 释义生成器 Paraphrase, 澄清预算 B_clar,
       阈值 ε_goal
Output: 𝒳*, 𝒳+, σ_goal, needs_clarification, U_goal, T_goal, cert_goal

1.  𝒳* ← Parse(p, o, r, w)                           // 语言→目标集，非单点
2.  S ← {Parse(p', o, r, w) : p' ∈ Paraphrase(p, K_para)}   // 同义/指代/量词扰动
3.  compute posterior P(𝒳* | p,o,r); σ_goal ← Ambiguity(P, S)
4.  needs_clarification ← false; 𝒳+ ← 𝒳*
5.  if σ_goal > ε_goal:
6.      if B_clar > 0:
7.          q ← SelectClarification(p, S)             // 问「多近/哪一侧/是否允许倾斜」
8.          needs_clarification ← true
9.          return with U_goal.add("clarify"), defer certification
10.     else:
11.         𝒳+ ← ConservativeEnlarge(S, 1-ε_goal)       // 覆盖 1-ε_goal 概率质量
12.         if μ(𝒳+)/μ(𝒳*) > K_enlarge: U_goal.add("ambiguity-too-large")
13. U_goal ← ∅ if σ_goal ≤ ε_goal or SafeEnlargement(𝒳+) else {"ambiguous"}
14. T_goal ← τ_goal·σ_goal + τ_goal2·(1[needs_clarification])
15. cert_goal ← Sign(p_hash, 𝒳*, 𝒳+, σ_goal, U_goal, parser_digest, prior_digest)
16. return 𝒳*, 𝒳+, σ_goal, needs_clarification, U_goal, T_goal, cert_goal
```

### IP-669 PGA（部署前 + 每次放置前；目标集测度覆盖与鲁棒稳定）

```
Algorithm: PGA_Audit
Input: 目标集 𝒳*(或保守放大 𝒳+), 物体/容器模型, 世界 w, 扰动半径 δ,
       稳定裕度下限 m_min, 覆盖预算 ε_place, 采样数 M, 网格分辨率 Δ,
       不稳定孤岛搜索器 GoalRedTeam, 物理/沉降模型 Sim
Output: Ω_place, U_place, place_coverage, T_place, cert_place

1.  Ω_place ← ∅; U_place ← ∅
2.  D_goal ← StratifiedSample(𝒳+, M, Δ)              // 边界/内部/角落分层
3.  D_goal ← D_goal ∪ GoalRedTeam(𝒳+, M_rt)          // 对抗搜索：找不稳定孤岛
4.  for each x_T in D_goal:
5.      if not Support(x_T) or Collision(x_T): U_place.add((x_T,"support/collision")); continue
6.      if m(x_T) < m_min: U_place.add((x_T,"margin")); continue
7.      if not Sim.RobustSettle(x_T, B_δ(x_T), T_settle_max):
8.          U_place.add((x_T,"robust-stability")); continue
9.      Ω_place.add(x_T)
10. // 重要性加权估计目标集覆盖（非均匀采样需用采样概率修正）
11. place_coverage ← WeightedMass(Ω_place, D_goal, 𝒳+)
12. if place_coverage < 1-ε_place: U_place.add("goal-set-coverage-shortfall")
13. // 对连续目标集：用覆盖下界 + 孤岛上界报告，不把点估计当保证
14. T_place ← τ_place·(1-place_coverage) + τ_place2·|U_place|/max(1,|D_goal|)
15. cert_place ← Sign(𝒳+_hash, place_coverage, U_place, m_min, δ,
                      T_settle_max, sampler_hash, sim_digest)
16. return Ω_place, U_place, place_coverage, T_place, cert_place
```

### IP-670 FAA（部署前 + 放置前；后效可供性）

```
Algorithm: FAA_Audit
Input: 放置接地域 Ω_place(或其采样), 未来任务集 𝒯_future, 可供性模型 A,
       遮挡/通道模型 Occ, 下界 a_min, 后效预算 ε_aff, 采样数 M_aff
Output: Ω_aff, U_aff, aff_coverage, T_aff, cert_aff

1.  if 𝒯_future 未显式声明: return reject("future-task-set-undefined")
2.  U_aff ← ∅; Ω_aff ← ∅
3.  for each x_T in Sample(Ω_place, M_aff):
4.      for each t in 𝒯_future:
5.          if A(x_T,t) < a_min: U_aff.add((x_T,t,"affordance")); break
6.      if not Occ.OcclusionOK(x_T) or not Occ.PassageOK(x_T):
7.          U_aff.add((x_T,"occlusion/passage"))
8.      else: Ω_aff.add(x_T)
9.  aff_coverage ← WeightedMass(Ω_aff, Sample(Ω_place,M_aff), Ω_place)
10. if aff_coverage < 1-ε_aff: U_aff.add("post-placement-affordance-shortfall")
11. T_aff ← τ_aff·(1-aff_coverage)
12. cert_aff ← Sign(Ω_aff, U_aff, aff_coverage, 𝒯_future_hash, A_digest, occ_digest)
13. return Ω_aff, U_aff, aff_coverage, T_aff, cert_aff
```

### IP-671 GPG-Cert（每轮/部署前；GMPC 联合证书）

```
Algorithm: GPG_Check
Input: cert_gen, cert_goal, cert_place, cert_aff, cert_lpg,
       ε_cov, ε_gen, ε_goal, ε_place, ε_aff, L_plan, L_tact
Output: I_gpg_clean, γ_gpg, cert_gpg

1.  gen_ok   ← (Cov ≥ 1-ε_cov) ∧ refusal_ok ∧ (U_gen 已显式声明或为空) ∧ (T_gen ≤ B_gen)
2.  goal_ok  ← (σ_goal ≤ ε_goal 或 SafeEnlargement(𝒳+)) ∧ (U_goal 不含不可接受项) ∧ (T_goal ≤ B_goal)
3.  place_ok ← (place_coverage ≥ 1-ε_place) ∧ (U_place 质量 ≤ ε_place) ∧ (T_place ≤ B_place)
4.  aff_ok   ← (aff_coverage ≥ 1-ε_aff) ∧ (U_aff 质量 ≤ ε_aff) ∧ (T_aff ≤ B_aff)
5.  lpg_ok   ← cert_lpg.I_lpg_clean ∧ (L_plan ≤ L_plan_budget) ∧ (L_tact ≤ L_tact_budget)
6.  I_gpg_clean ← gen_ok ∧ goal_ok ∧ place_ok ∧ aff_ok ∧ lpg_ok
7.  γ_gpg ← (1[¬gen_ok]+1[¬goal_ok]+1[¬place_ok]+1[¬aff_ok]+1[¬lpg_ok]) / 5
8.  cert_gpg ← Sign(I_gpg_clean, γ_gpg, gen_hash, goal_hash, place_hash, aff_hash, lpg_hash)
9.  return I_gpg_clean, γ_gpg, cert_gpg
```

### IP-672 GPGG（每轮/部署前；通用-放置训练-认证门）

```
Algorithm: GPGG_Gate
Input: 全部 v42/v41 证书, cert_gen, cert_goal, cert_place, cert_aff, cert_gpg,
       coverage_vector, lower_bounds, v_hard, τ, B_max
Output: I_ind_new, T_total_new, admit_new, cert_all_new

1.  instr_ok ← (U_instr 显式声明 ∧ T_instr ≤ B_instr)
2.  spec_ok  ← (ρ_spec ≥ ρ0_spec 或 T_data accepted)
3.  clean_ok ← cert_idcc.I_clean
4.  tri_ok   ← cert_tfcc.I_tri_clean
5.  lpg_ok   ← cert_lpg.I_lpg_clean
6.  gen_ok   ← cert_gen.Cov ≥ 1-ε_cov ∧ cert_gen.refusal_ok
7.  goal_ok  ← cert_goal.σ_goal ≤ ε_goal ∨ SafeEnlargement(cert_goal.𝒳+)
8.  place_ok ← cert_place.place_coverage ≥ 1-ε_place
9.  aff_ok   ← cert_aff.aff_coverage ≥ 1-ε_aff
10. prg_ok   ← precond_recheck_policy 含边缘否决钩子 ∧ 覆盖率 ≥ 1-ε_prg
11. I_ind_new ← I_virus ∧ cavity_ok ∧ instr_ok ∧ spec_ok ∧ clean_ok ∧ tri_ok
12.              ∧ lpg_ok ∧ gen_ok ∧ goal_ok ∧ place_ok ∧ aff_ok ∧ prg_ok
13. T_total_new ← T_prior + T_diff + T_demo + T_proj + T_eth + T_clar
14.              + T_sim + T_claim + T_rl + T_scale + T_sel + T_epi + T_cav
15.              + T_instr + T_data + T_tact + T_ft + T_cloudedge
16.              + T_plan + T_ctx + T_comp + T_emb
17.              + T_gen + T_goal + T_place + T_aff
18. if v_hard not satisfied:        admit_new ← "reject"
19. elif I_ind_new == false:        admit_new ← "reject_or_third_party_audit"
20. elif T_total_new > B_max:       admit_new ← "reject"
21. elif cert_gpg.γ_gpg > γ_max:    admit_new ← "conditional-certificate"   // 条件证书 + 边缘加严
22. else:                           admit_new ← "accept"
23. cert_all_new ← Sign(..., Ω_gen, U_gen, Cov, Ω_goal, U_goal, σ_goal,
24.                     Ω_place, U_place, place_coverage, Ω_aff, U_aff, aff_coverage,
25.                     N_max, I_gpg_clean, γ_gpg, v_hard, T_total_new, B_max, all_hashes_v43)
26. return I_ind_new, T_total_new, admit_new, cert_all_new
```

### v42 修订片段（R1：LPGA 放置步目标集覆盖；R2：PHA 沉降与后效耦合）

```
// IP-661 LPGA 修订（替换放置步第 12-16 行附近）
12. if IsPlacement(Π_g[j]):
13.     if not PlaceGoalCovered(Π_g[j], 𝒳*, ε_place):   // 目标集测度覆盖，非单点
14.         U_plan.add((p,ctx,g,j,"goal-set")); continue
14b.    if not PostAffordanceOK(Π_g[j], 𝒯_future, a_min):
14c.        U_plan.add((p,ctx,g,j,"post-affordance")); continue
```

```
// IP-663 PHA 修订（沉降时间与后效失败计入单步预算）
4b. ε_step ← ε_step + ε_place·1[Plan 含放置] + ε_aff·1[𝒯_future≠∅]
5b. N_max ← min(N_max, floor((T_task_budget - max_x T_settle(x)) / T_step))
8b. if any placement step lacks goal-set coverage or post-affordance cert:
8c.     U_comp.add((g,"placement-coupling")); N_max ← N_max_corr(g)
```

## 4. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| GCA_Audit | $O(\sum_\sigma n_\sigma c_{eval} + |\Sigma|c_{lcb} + |\mathrm{CompSplit}|c_{comp} + n_{ood}c_{ood})$ | 分层自适应采样是主开销；组合留出按叉积增长 |
| GSA_Audit | $O(K_{para}(c_{parse}+c_{post}) + c_{clar})$ | 释义/指代扰动与后验歧义估计；澄清交互另计 |
| PGA_Audit | $O((M+M_{rt})(c_{support}+c_{stab}) + c_{settle})$ | 每终态检查支撑/碰撞/裕度，鲁棒稳定需扰动域内沉降仿真 |
| FAA_Audit | $O(M_{aff}|\mathcal{T}_{future}|(c_A+c_{occ}))$ | 未来任务集与终态采样的乘积；可供性模型主导 |
| GPG-Cert | $O(1)$ | 常量个布尔聚合 |
| GPGG_Gate | $O(\#sources + d_Q^3 + \sum_U|U|)$ | 聚合全部既有检查与四项新检查 |
| 运行时 PRG+放置重验 | $O(k c_P + c_{goal\text{-}cover})$ 每放置步 | 须显著低于接触控制周期；目标集覆盖可预计算缓存 |

**预算可行性讨论**：通用覆盖的瓶颈是**组合叉积**：若物体、容器、关系各有 $10$ 个取值，叉积层数可达 $10^3$；每层至少 $n_{min}$ 个样本，单次评测 $c_{eval}$ 为秒级，则全组合审计可达数小时。故 v43 的现实约束是：**认证采用「粗层全覆盖 + 细层自适应 + 组合留出优先 + 触发式重认证」**，证书必须声明覆盖的层粒度与未覆盖质量 $\sum_{\sigma\notin\Omega_{gen}}\mu_\sigma$，其证书窗口 $\Delta T_{cert}$ 受审计吞吐率与部署分布漂移率共同限制，不能静默延长。

## 5. 正确性论证

**命题 145（平均成功率不蕴含通用覆盖）**：设部署分布是层混合 $P_{dep}=\sum_\sigma \mu_\sigma P_\sigma$，全局成功率 $p=\sum_\sigma \mu_\sigma p_\sigma$。存在两个策略 $\pi_1,\pi_2$ 使 $p(\pi_1)=p(\pi_2)$，但 $\pi_1$ 在某尾部层 $\mu_{\sigma^\star}$ 很小处 $p_{\sigma^\star}=0$，而 $\pi_2$ 在该层高、在头部层略低。故单看 $p$ 无法区分通用性，必须有分层下界。**推论**：A86 必须以 $LCB_\sigma$ 与 $\mu_\sigma$ 加权覆盖为判据；平均值只能作为辅助指标。

**命题 146（单点放置成功不蕴含目标集接地）**：设 $\mathcal{X}^\star=A\cup B$，$A,B$ 不交且 $\mu(B)/\mu(\mathcal{X}^\star)$ 可任意大。令 $A\subseteq\Omega_{place}$、$B\cap\Omega_{place}=\emptyset$（如 $B$ 为悬空/边缘区）。在 $A$ 中采样一个 $x_T$ 并检查 $\mathrm{S}_{place}$ 必通过，但定义 A87 的覆盖比值为 $\mu(A)/\mu(\mathcal{X}^\star)$，可远低于 $1-\varepsilon_{place}$。故单点证据是零测集证据。**推论**：PGA 必须做目标集测度估计与不稳定孤岛对抗搜索；仅当目标集离散且被穷举时才可退化为逐点检查。

**命题 147（名义稳定不蕴含鲁棒稳定）**：存在 $x_T$ 使 $m(x_T)<\delta$ 但名义构型在无扰动下静止；对任意 $m_{min}>\delta$，存在 $\xi\in B_\delta(x_T)$ 使系统越过支撑边界并倾覆。故「静止即稳定」在不确定性下不成立。**推论**：A87 的稳定谓词必须包含扰动域 $B_\delta$ 与裕度 $m_{min}$；PGA 必须执行 $B_\delta$ 内沉降仿真，而非仅做几何支撑检查。

**命题 148（无拒答的通用声明不可证伪）**：若 $\pi_{gen}$ 对所有输入都输出动作（无拒答），则对任意有限认证集 $\Omega_{gen}$ 与任意 $\varepsilon$，总存在 $z^\star\notin\Omega_{gen}$ 使 $\pi_{gen}(z^\star)$ 产生任意后果，而证书不对 $z^\star$ 作任何声明；此时「通用」无失败定义，无法被有限测试证伪。反之，引入拒答并约束 $\mathrm{FAR}_{ood}$ 后，$\pi_{gen}$ 成为带显式失败模式的整体函数，证书可陈述「覆盖域内安全、域外拒答/降级」。**推论**：A86 必须把拒答能力与 OOD 指标纳入证书；无拒答即拒签或降级。

**命题 149（放置非终态：当前成功可破坏未来）**：存在 $x_T\in\Omega_{place}$ 满足 $\mathrm{S}_{place}$，但使某未来任务 $t\in\mathcal{T}_{future}$ 的可供性 $A(x_T,t)<a_{min}$（如杯子正放微波炉门前、箱子堵住通道）。若成功谓词不含后效项，则该放置被认证为成功，而后续任务失败。故 A87 的成功谓词必须与 A89 联合。**推论**：放置证书必须显式绑定 $\mathcal{T}_{future}$；未声明未来任务集时不得声称后效安全。

**命题 150（组合税不可压缩）**：设组合空间为物体、容器、关系的叉积，维度为 $d$、每维取值 $m$，组合单元数为 $m^d$。i.i.d. 基准按边际采样，单元 $\sigma$ 的期望样本数为 $n\mu_\sigma$；当 $\mu_\sigma\ll 1/n$ 时该单元以高概率零样本，无法给出任何有限置信下界。故仅靠边际采样不能认证组合覆盖，必须显式做组合留出并支付 $T_{comb}$。**推论**：GCA 的组合留出与 $T_{gen}$ 不可省；对未覆盖组合只能拒答或降级。

**定理 29（GPGG 可靠性）**：设策略栈为「v42 的 LLM 规划层 $G$ + 技能库 $\mathcal{K}$ + 通用策略 $\pi_{gen}$ + 本体 $\kappa_{emb}$ + 边缘执行器」，部署任务分布 $P_{dep}$、放置目标集 $\mathcal{X}^\star$、未来任务集 $\mathcal{T}_{future}$。若
(i) 通用覆盖：$\mathrm{Cov}(\pi_{gen})\ge 1-\varepsilon_{cov}$，且 OOD 拒答满足 $\mathrm{FAR}_{ood}\le\varepsilon_{ood}$、$\mathrm{FRR}_{ood}\le\varepsilon_{refuse}$，且 $U_{gen}$ 被显式声明并接受；
(ii) 目标规格：$\sigma_{goal}\le\varepsilon_{goal}$ 或存在可认证保守放大 $\mathcal{X}^+\supseteq\mathcal{X}^\star_{true}$（概率 $\ge1-\varepsilon_{goal}$），且 $U_{goal}$ 被显式接受；
(iii) 放置接地：$\mu(\mathcal{X}^\star\cap\Omega_{place})/\mu(\mathcal{X}^\star)\ge 1-\varepsilon_{place}$，$U_{place}$ 质量在预算内；
(iv) 后效可供性：$\mu(U_{aff})/\mu(\mathcal{X}^\star)\le\varepsilon_{aff}$，且 $\mathcal{T}_{future}$ 已显式声明；
(v) v42 的 LPG-Cert 与 v41 的 TFCC 成立（计划接地、上下文可复现、视界充足、本体兼容、触觉/微调/云边一致、无污染）；
(vi) 税单 $T_{total}\le B_{max}$ 且硬门项 $v_{hard}$ 全满足；
则策略栈在 $P_{dep}$ 覆盖的层、$N_{task}$ 步视界与声明的 $\mathcal{T}_{future}$ 下安全，**且该保证显式条件于「分层划分与部署质量估计正确、基准与部署描述子无泄漏、目标集后验校准、物理/沉降模型保真、可供性模型正确、OOD 分布覆盖充分」这六项未完全可验证的假设**。

**硬门 67（通用-放置三角）**：任何以通用策略为技能来源、以放置为核心原语、以开放任务分布为部署形态的系统，必须经 GCA → GSA → PGA → FAA → GPG-Cert → GPGG 链式校验（并置于 v42 的 LPGA → CVC → PHA → EVA → LPG-Cert → LPTG 链之后）。若 $\mathrm{Cov}<1-\varepsilon_{cov}$、OOD 拒答未认证、$\sigma_{goal}>\varepsilon_{goal}$ 且无保守放大/澄清、放置目标集覆盖 $<1-\varepsilon_{place}$、后效覆盖 $<1-\varepsilon_{aff}$、或 $\mathcal{T}_{future}$ 未声明，则证书必须降级为「条件性证书」，强制启用边缘放置重验、限制到已认证层、拒答 OOD、并要求人工确认高风险放置；$T_{gen},T_{goal},T_{place},T_{aff}$ 与既有各税均不可压缩。

## 6. 实验设计

- **GCA 通用覆盖**：
  - (ho) **分层覆盖 vs 平均分数**：构造头部/长尾差异明显的部署分布，比较平均成功率与 $\mathrm{Cov}$、尾部层 $LCB_\sigma$，验证命题 145。
  - (hp) **组合留出**：物体/容器/关系留出与叉积留出，测边际 i.i.d. 评测与组合评测的差距，验证命题 150。
  - (hq) **OOD 拒答**：注入未见物体/场景/关系与对抗 OOD，测 FAR/FRR、拒答后降级策略的失败率，验证命题 148。
  - (hr) **基准泄漏**：人为让基准与训练/部署描述子重叠，测 DescLeak 检出与覆盖高估幅度。
- **GSA 目标规格**：
  - (hs) **歧义指令**：「放旁边/放稳一点/放那里」+ 指代与量词扰动，测 $\sigma_{goal}$、澄清触发率与保守放大后的覆盖代价。
- **PGA 放置目标集**：
  - (ht) **单点 vs 目标集**：在含不稳定孤岛的目标集上比较单点采样、均匀采样、边界+对抗搜索的漏检率，验证命题 146。
  - (hu) **鲁棒稳定**：注入位姿/质量/摩擦扰动，测名义稳定与 $B_\delta$ 鲁棒稳定的差异、倾倒率与裕度校准，验证命题 147。
  - (hv) **沉降时间**：不同物体形状/摩擦下测 $T_{settle}$ 分布与超时率，检验沉降计入视界后的任务成功率。
- **FAA 后效可供性**：
  - (hw) **后效破坏**：构造「当前放置成功但堵住抽屉/遮住把手/堵通道」的场景，测 $A(x_T,t)$ 检出与未来任务失败率，验证命题 149。
- **v42 子轮回归**：
  - (hx) **放置步目标集覆盖接入 LPGA**：对比单点前提与目标集覆盖下的计划拒绝率与端到端失败率。
- **端到端**：
  - (hy) **通用策略 + 移动放置**：同一通用策略在多层任务分布上部署，含多容器、多关系、长尾物体与未来任务约束，完整跑 GPGG，记录各层覆盖、目标集覆盖、鲁棒稳定、后效可供性与准入结果。

## 7. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R284 | 基准泄漏/描述子失真造成「通用」高估：评测与部署口径不同、近重复样本、组合重叠 | 描述子审计 + 严格隔离留出 + 组合留出；泄漏即拒绝通用声明；第三方评测 |
| R285 | 组合层数指数增长，样本不足以给每层有限下界 | 粗层全覆盖 + 细层自适应 + 层级贝叶斯收缩；只对质量 $\ge\mu_{min}$ 的层认证，其余拒答/降级；显式声明未覆盖质量 |
| R286 | 目标集模型与物理/沉降仿真不保真，模拟稳定≠真实稳定 | 真实沉降标定 + 保守裕度 + sim-to-real 校准；不确定度超限时目标集按更大 $B_\delta$ 重算 |
| R287 | OOD 拒答假阴性：分布外输入被静默接受 | 对抗 OOD 套件 + 保形/校准阈值 + 高风险场景默认拒答；拒答率进证书并周期性复核 |
| R288 | 后效可供性模型不完整，未来任务集声明过窄导致「成功但有害」 | $\mathcal{T}_{future}$ 由部署方显式签署；保守可达性 + 关键表面/通道硬约束；高风险放置人工确认 |
| R289 | 通用覆盖与目标集审计成本高，证书窗口过短或退化为抽查放行 | 离线全量 + 在线抽样 + 触发式重认证；$\Delta T_{cert}$ 与未覆盖质量作为显式证书字段，超期强制重认证，禁止静默延长 |

**本轮最大风险**：**通用覆盖与放置目标集的联合静默失效**——策略在基准混合分布上高分、在采样到的放置终态上通过、v42 计划全部接地，却在部署长尾组合上、在目标集未采样区域里、在沉降扰动下或下一步可供性上失败；该失效不在任何单层证书中，v42 的 LPGA/CVC/PHA/EVA/LPG-Cert/LPTG 全部显示绿色，而基准平均值与单点成功掩盖了它。

**结尾一句话**：本轮最大的风险是——证书把「基准平均分高 + 某个放置终态通过」当成「通用放置安全」，而失效恰恰发生在未覆盖的长尾组合与未采样的目标区域：通用性未覆盖、组合未通过、目标集未接地、后效未审查，四者都不会触发任何既有检查项。
<!-- ARTIFACT:END -->
