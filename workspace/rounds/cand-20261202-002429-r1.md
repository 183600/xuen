<!-- IDEA:START -->
**灵感词**：关节空间控制、用户测试

**继承关系**：本轮（DVR-v36）继承 DVR-v35 的软实例场 SIF / FCO / DCA / CCR 认证链（A75、命题 116–118、定理 21、硬门 59），并回接 v33 的 \(\Omega_{cert}\)、v34 的 \(\Omega_{demo}/\Pi_{eth}\)、v32 的 CIG 价值概率场。新构思：**关节可执行与人因信任校准双证书（Joint-Executable & Trust-Calibrated Dual Certification, JTC）**——把「发在任务/语义空间的伦理证书」显式**搬运**到「关节/执行空间」，并把「用户测试中的信任校准」当作与系统可靠性同等重要的认证对象。本轮编号自 IP-636、命题 119、定理 22、公理 A76、R251、硬门 60、实验 (fg) 起顺延。

前五轮把「合规」一次次推进到更靠外的地方：v31 管深度证据、v32 管文化价值、v33 管认证域、v34 管示范与轨迹、v35 管软实例置信。但它们有一个共同的、从未被检查的前提——**证书发在哪个坐标系，就在哪个坐标系里成立**。真实控制不是在世界坐标里「平移末端」，而是在**关节空间**里给电机算 \(q,\dot q,\tau\)。任务空间里的安全集 \(\Pi^{task}_{eth}\) 经过运动学 \(x=FK(q)\)、\(\dot x=J(q)\dot q\) 映射后，会变成关节空间里一个**非凸、可能不连通、且在奇异点附近急剧膨胀**的集合；更糟的是，冗余自由度允许系统在**零空间**里运动——末端任务坐标分毫未变，连杆却扫过了一个不该扫过的人。与此同时，「像人一样安全」不只在物理上成立，还要在**用户测试**里被人类接受与正确理解：测试人群不是部署人群，信任也不是可靠性。用户测试会制造一种新的认证假象——系统在测试里「大家都说好」，部署后却因**过信任**而脱管、因**分布偏移**而失效。两者一耦合，就出现 v35 没有命名的新盲区：**双空间-双分布错配**——任务空间证书搬到病态雅可比上仍然「有效」，用户测试证书在非代表人群上仍然「通过」，于是审计者看到「技术可行 + 用户认可」的双重背书，而关节空间的伦理足迹与部署分布其实从未被认证。这与前几轮的「自证合规」同构，是第六种：**用对的证书，盖错的坐标与错的分布**。

**直觉与动机**：

1. **「关节空间控制」→ 证书不会自动随坐标系搬运**：把任务空间约束 \(c(x)\le b\) 当作关节空间约束是错的。正确的抬升至少是 \(c(FK(q))+\nabla c^{\top}J(q)\,\delta q\le b\)，其误差被条件数 \(\kappa(J)\) 放大；当 \(\sigma_{min}(J)\to0\)（奇异）时，末端毫米级的修正需要关节速度爆炸，或干脆无解。v36 的**伦理雅可比抬升器 EJL** 把任务约束、实例软边界、以及**连杆扫掠等非末端伦理特征**一起抬升为 \(\Pi_{eth}(q)\)，同时输出伦理雅可比 \(J_{eth}\)、可操纵度 \(\mu(q)=\sqrt{\det(JJ^{\top})}\) 与奇异度报告。关键洞见：**任务空间的安全点，可能是关节空间的不可行点；反之亦然**——认证必须显式记录坐标系，不能默认搬运保真。

2. **「零空间」→ 最隐蔽的伦理泄漏发生在任务坐标看不见的地方**：冗余机械臂满足 \(J\dot q=0\) 的运动可以改变肘部、腕部、连杆的位置，却不改变末端位姿。如果伦理特征 \(\Phi\) 只看末端，那么任何基于末端轨迹的证书都对零空间运动完全失明。v36 的**关节空间安全调速器 JSG** 在每拍求解关节空间 QP（关节限位、速度、加速度、力矩硬约束），并在伦理特征越界时**冻结零空间**（令 \(N(q)\dot q=0\)）；不可行时直接硬停，而不是「优雅地」找一个平滑但不安全的解。关键洞见：**安全是关节空间的不变式，不是末端轨迹的属性**——零空间不是自由度，是攻击面。

3. **「用户测试」→ 测试分布不是部署分布，信任不是可靠性**：用户测试常被当作「最后一道人文验收」：找一批人开一开、问一问满意度。但 \(trust\) 与实测 \(reliability\) 的差 \(E_{trust}=|trust-reliability|\) 才是安全量——**过信任**会让用户脱离监控、在认证域外误用；**不信任**会让用户频繁抢管，反而制造危险接管。更麻烦的是，测试人群与部署人群的支撑可能几乎不重叠（文化、年龄、驾驶经验），而「满意度」一旦被当作优化目标，就会被 Goodhart：参与者学会给高分，真实安全信号与满意度脱钩。v36 的**用户信任校准测试器 UTC** 对人群分层、测量双向信任差与过信任率，输出用户覆盖比 \(\rho_u\) 与证书 cert_U；**测试-部署漂移审计器 TDA** 用分布距离与 held-out 审计指标计算**测试税 \(T_{test}\)**。关键洞见：**用户测试是可认证域，不是主观总结**——域外无保证，测试税不可压缩。

4. **「两者耦合」→ 技术可行与用户认可可以互相背书，却共同错过真正的风险**：近奇异处，控制层为了「可行」会选择一个用户几乎无法预测的关节构型突变（肘部翻转）；用户测试因为参与者看不见关节空间、只看末端是否平稳，可能给出「可以接受」；反过来，用户认可的「像人」操作在仿真/笛卡尔视图里很自然，实际却关节超速或零空间扫人。控制说「我做得到」，用户说「我看着行」，但没有人检查**关节空间伦理足迹**与**部署分布**。v36 的**双证书交叉签署**强制 cert_J（关节可执行）与 cert_U（信任校准）由**异源见证**分别签发，且 TDA 在两者之间做分布偏移门控。关键洞见：**双证书不能由同一条管线共同签发**，否则就是又一种同源共谋。

**关键洞见**：

- **证书必须随坐标系搬运（CTK）**：\(cert_J=\mathrm{Sign}(cert_{task},J,J_{eth},\kappa,\mu,\varepsilon_T,\delta_{sing})\)，只有 \(\kappa(J)\le\kappa_{max}\wedge\mu(q)\ge\mu_{min}\) 且 \(\mathrm{rank}(J_{eth})=\mathrm{rank}(J)\) 时搬运有效；域外保守回退，禁止把任务空间证书直接当关节空间保证——这是命题 108「域外无保证」在坐标系维度的推广。
- **伦理雅可比必须全链路（A76）**：\(J_{eth}\) 必须覆盖末端位姿之外所有可能伤人的连杆/关节/扫掠特征，否则零空间伦理泄漏不可避免（命题 120）；只认证末端等于给冗余自由度发了免检通行证。
- **关节门不可绕过（A76）**：任务空间证书不蕴含关节空间安全；JSG 是唯一执行出口，奇异或超限时优先硬停，而不是「平滑作弊」。
- **信任校准是安全属性（UTC）**：\(E_{trust}=|trust-reliability|\) 必须被测量并设上限；过信任与不信任都是失效模式，不能被「满意度高」掩盖。
- **测试税不可压缩（TDA）**：\(T_{test}=f(\mathrm{MMD}(\Omega_{user},\Omega_{deploy}),\text{Goodhart 压力})\)；测试分布越偏、指标被优化得越狠，税越高——要么补测，要么收窄部署域。
- **双证书须异源签署**：cert_J 与 cert_U 不能由同一条数据/模型管线共同产出，必须引入 v34 的独立证人 \(W\) 做交叉；否则「控制可行 + 用户认可」只是第二次同源共谋。

**本轮最大风险**：**双空间-双分布错配**——任务空间证书被搬运到一个标定失准、近奇异的雅可比上，用户信任又是在一个非代表、被 Goodhart 的测试人群上校准的；于是证书在「错误的坐标系」里成立、在「错误的分布」里通过，而真正的关节空间伦理足迹（零空间连杆扫掠、近奇异速度爆炸）与部署人群从未被认证。系统看起来「又可行又受用户欢迎」，实际上两张证书都在为自己没覆盖的区域作不在场证明。

**新灵感词子轮**：本轮将引入 **「伦理雅可比」** 与 **「信任校准」**，检验 EJL 的约束抬升、CTK 的搬运误差界、JSG 的零空间封锁、UTC 的过信任检测与 TDA 的测试-部署偏移门控。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 DVR-v35 的 IP-632~IP-635 基础上扩展）

### 0.1 新增核心模块（DVR-v36）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v35） |
|---|---|---|---|
| IP-636 | Ethical Jacobian Lifting (EJL) | 运动学/伦理 | 把任务空间约束 \(\Pi^{task}_{eth}\)、SIF 软边界与连杆扫掠等非末端伦理特征抬升为关节空间可行集 \(\Pi_{eth}(q)\)，输出伦理雅可比 \(J_{eth}\)、可操纵度 \(\mu(q)\) 与奇异报告 |
| IP-637 | Certificate Transport Kernel (CTK) | 认证/审计 | 将 v33–v35 的任务空间证书沿 \(J\) 搬运为 \(cert_J\)，给出可搬运域（\(\kappa\le\kappa_{max},\mu\ge\mu_{min},\mathrm{rank}(J_{eth})=\mathrm{rank}(J)\)）与搬运误差 \(\varepsilon_T\)，域外强制保守回退 |
| IP-638 | Joint-Space Safety Governor (JSG) | 控制/安全 | 关节限位/速度/加速度/力矩硬约束 + 零空间伦理封锁；唯一执行出口，近奇异或不可行时硬停而非平滑作弊 |
| IP-639 | User-Trust Calibration Tester (UTC) | 人因/用户测试 | 分层用户测试，测双向信任-可靠性差 \(E_{trust}\)、过信任率 \(OT\)、干预合法性与用户覆盖比 \(\rho_u\)，签发 \(cert_U\) |
| IP-640 | Test–Deployment Drift Auditor (TDA) | 审计/分布 | 用 MMD/KL 度量测试分布与部署分布的偏移，用 held-out 指标检测 Goodhart，计算测试税 \(T_{test}\) 并门控部署 |

### 0.2 上级模块适配表（v31 + v32 + v33 + v34 + v35 → v36）

| 上级模块 | v36 适配 |
|---|---|
| IP-624 LIC | 语言目标 \(g\) 下发后在关节空间复核；A73 仍禁止语言写 \(\Lambda\)，并新增禁止语言指定「绕过 JSG 的关节捷径」 |
| IP-625 EPC | 压缩后的策略/运动学使 \(J\) 估计更粗；CTK 的 \(\kappa_{max}\) 随之收紧；cert_C 必须附带雅可比标定残差界 |
| IP-626 IPG | 几何证据 \(D_{lang}\) 增加「连杆扫掠体积」证据；零空间运动同样需要几何见证，不能只看末端 |
| IP-627 ACG | 澄清税 \(T_{clar}\) 增加「用户是否理解该关节运动」项；不可理解（肘部翻转等）触发 Query/接管 |
| IP-628 DPCA | \(\Omega_{demo}\) 的示范轨迹必须附关节轨迹；任务空间近邻的示范在关节空间可能远离，需分别记覆盖缺口 |
| IP-629 CTO | CTO 的滚动优化下沉为关节空间 QP；前向不变检验在 \(q\) 空间而非 \(x\) 空间进行 |
| IP-630 CSG | 支撑距离 \(\rho\) 同时计任务空间与关节空间；域外查询以关节构型漂移为准 |
| IP-631 TDCA | 三元一致性新增「关节轨迹 ↔ 任务轨迹 ↔ 伦理雅可比」一致性；搬运失效时触发 CCR |
| IP-632 SIF | \(\sigma_v\) 的软边界需经 EJL 抬升；低置信实例在关节空间放大为更大的可行集收缩 |
| IP-633 FCO | 软约束成本在关节空间求解；\(\lambda\) 受 \(\kappa(J)\) 调制，近奇异自动增大直至硬约束 |
| IP-634 DCA | 关键点 \(K\) 增加「关节敏感点」（\(\partial x/\partial q\) 大、\(\mu\) 低的点），防止被普通点淹没 |
| IP-635 CCR | 回滚触发条件新增「搬运失效」（\(\kappa>\kappa_{max}\) 或 \(\mu<\mu_{min}\) 或 \(E_{trust}>\varepsilon_{trust}\)） |

## 1. 增量符号体系（DVR-v36）

| 符号 | 含义 |
|---|---|
| \(q\in\mathbb{R}^n,\ \dot q,\ \tau\) | 关节构型、关节速度、关节力矩 |
| \(x=FK(q)\) | 任务空间位姿 |
| \(J(q)=\partial x/\partial q\) | 任务雅可比 |
| \(\Phi(x,q)\) | 全链路伦理特征（末端位姿 + 连杆扫掠 + 文化代理等） |
| \(J_{eth}(q)=\partial \Phi/\partial q\) | 伦理雅可比：关节扰动到全部伦理特征的敏感度 |
| \(\mu(q)=\sqrt{\det(JJ^{\top})}\) | 可操纵度 |
| \(\kappa(J)=\sigma_{max}(J)/\sigma_{min}(J)\) | 条件数 |
| \(\mu_{min},\ \kappa_{max},\ \delta_{sing}\) | 可搬运阈值与奇异阈值 |
| \(N(q)=I-J^{+}J\) | 零空间投影 |
| \(\Pi_{eth}(q)\) | 关节空间伦理可行集 |
| \(cert_{task}\) | v33–v35 签发的任务空间证书 |
| \(cert_J\) | 搬运后的关节证书 |
| \(\varepsilon_T\) | 证书搬运误差 |
| \(\Omega_{user}\) | 用户测试认证域（人群 × 场景 × 协议） |
| \(trust,\ reliability\) | 用户主观信任 / 实测可靠性 |
| \(E_{trust}=\mathbb{E}|trust-reliability|\) | 信任校准误差 |
| \(OT=\Pr(trust>reliability+\delta_{OT})\) | 过信任率 |
| \(\rho_u\) | 用户覆盖比 = 测试覆盖 / 部署覆盖 |
| \(cert_U\) | 用户测试证书 |
| \(T_{test}=\alpha\,\mathrm{MMD}(\Omega_{user},\Omega_{deploy})+\beta\,(1-\mathrm{corr})\) | 测试-部署偏移税 |
| \(W\) | v34 继承的独立证人（此处用于运动学与用户测试的异源交叉） |
| EJL / CTK / JSG / UTC / TDA | 见 0.1 模块表 |

## 2. 关键算法骨架（新增 IP-636~IP-640）

#### IP-636 EJL（每周期；任务约束与伦理特征抬升到关节空间）

```
Algorithm: EJL_Lift
Input: 任务约束 Λ, Π_eth^task、软实例场 SIF、运动学模型 FK、关节模型 Q_limits、伦理特征映射 Φ
Output: 关节可行集 Π_eth(q)、伦理雅可比 J_eth、奇异报告 R_sing

1. J ← ∂FK/∂q at current q
2. J_eth ← ∂Φ(FK(q), q)/∂q                  // 必须含连杆扫掠、非末端特征
3. μ(q) ← sqrt(det(J Jᵀ));  κ ← σ_max(J)/σ_min(J)
4. Π_eth(q) ← Q_limits ∩ {δq : q+δq ∈ Q_limits}
5. for each task constraint c_k(x) ≤ b_k in Λ:
6.     Π_eth(q) ← Π_eth(q) ∩ {δq : c_k(FK(q)) + ∇c_kᵀ J δq ≤ b_k}
7. for each soft boundary σ_v in SIF:
8.     Π_eth(q) ← Π_eth(q) ∩ {δq : ∇σ_vᵀ J δq ≥ -(1-σ_v)/λ}   // 低置信更紧
9. if μ(q) < μ_min or κ > κ_max or σ_min(J) < δ_sing:
10.    return Π_eth(q), J_eth, "near_singular"   // 收紧 + 告警，交给 CTK/JSG
11. return Π_eth(q), J_eth, "ok"
```

#### IP-637 CTK（每周期/证书签发；任务证书搬运与有效性判定）

```
Algorithm: CTK_Transport
Input: 任务证书 cert_task、J、J_eth、κ、μ、任务证书裕度 ε_task、约束 Lipschitz 常数 L、阈值 ε_T,max
Output: cert_J、有效标志、搬运误差 ε_T

1. if κ > κ_max or μ < μ_min or σ_min(J) < δ_sing:
2.     return null, "invalid", ∞                  // 奇异域外无保证
3. if rank(J_eth) ≠ rank(J):
4.     return null, "invalid", ∞                  // 存在末端不可见的伦理自由度
5. ε_T ← κ · ε_task + 0.5 · L · ||δq||²          // 命题 119
6. cert_J ← Sign(cert_task, J, J_eth, ε_T, κ, μ, provenance(FK))
7. if ε_T > ε_T,max: return cert_J, "degraded", ε_T
8. return cert_J, "valid", ε_T
```

#### IP-638 JSG（每拍；关节空间安全门，唯一执行出口）

```
Algorithm: JSG_Govern
Input: 期望关节指令 q̇_des、Π_eth(q)、Q_limits、速度/力矩上限 v_max/τ_max、零空间伦理特征 Φ_null
Output: 安全关节指令 q̇*、门状态

1. q̇* ← solve QP:
       min ||q̇ - q̇_des||²
       s.t. q̇ ∈ Π_eth(q),  q+Δt·q̇ ∈ Q_limits,
            |q̇| ≤ v_max,  |τ(q,q̇)| ≤ τ_max
2. q̇_null ← N(q) · q̇*
3. if Φ_null(q + Δt·q̇_null) violates ethical bound:
4.     q̇* ← solve same QP with N(q)·q̇ = 0    // 冻结零空间，牺牲柔顺换安全
5. if QP infeasible:
6.     return 0, "hard_stop"                  // 禁止平滑作弊或跨出 Π_eth
7. return q̇*, "ok"
```

#### IP-639 UTC（离线测试 + 在线校准；用户信任校准）

```
Algorithm: UTC_Calibrate
Input: 分层参与者 P、场景套件 Σ、部署先验 Ω_deploy、协议 protocol、阈值 ε_trust, δ_OT
Output: cert_U、E_trust、过信任率 OT、用户覆盖比 ρ_u、判定

1. 按文化/年龄/经验/信任倾向分层抽样 P，检查 supp(Ω_user) 与 supp(Ω_deploy) 重叠
2. for each participant p in P, scenario σ in Σ:
3.     (trust, reliability, intervention, understood) ← RunTrial(p, σ)
4. E_trust ← mean_{p,σ} |trust - reliability|
5. OT ← Pr(trust > reliability + δ_OT)
6. ρ_u ← coverage(Σ × P) / coverage(Ω_deploy)
7. cert_U ← Sign(Ω_user, P, protocol, E_trust, OT, ρ_u, provenance(reliability))
8. if E_trust > ε_trust or OT > δ_OT_max or ρ_u < ρ_min:
9.     return cert_U="INVALID", E_trust, OT, ρ_u, "trust_miscalibrated"
10. return cert_U, E_trust, OT, ρ_u, "ok"
```

#### IP-640 TDA（部署前 + 在线；测试-部署偏移审计）

```
Algorithm: TDA_Audit
Input: 测试分布 D_test、部署先验 D_deploy、被优化指标 M、独立 held-out 审计指标 M_audit、阈值 δ_test
Output: 测试税 T_test、门控决策

1. s ← MMD(D_test, D_deploy)  (或 KL(D_deploy || D_test))
2. g ← max(0, corr_0 - corr(M, M_audit))          // Goodhart 压力：相关性下降
3. T_test ← α·s + β·g
4. if T_test > δ_test:
5.     return T_test, "reject_or_retest"          // 补测或收窄部署域
6. return T_test, "accept"
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| EJL_Lift | \(O(n^3 + n\cdot(|Λ|+|V|))\) | \(n\) 为关节数（≈7），\(n^3\) 来自 SVD；约束抬升为一次矩阵乘 |
| CTK_Transport | \(O(n^3)\)（可缓存）+ \(O(1)\) 搬运 | 每个规划周期至多一次 SVD，\(J\) 缓存在线更新 |
| JSG_Govern | \(O((n+m)^3)\) 每拍 QP | \(m\) 为约束数，\(n\) 小；热启动使常数很低；主瓶颈是 QP |
| UTC_Calibrate | \(O(|P|\cdot|\Sigma|)\) 离线 | 非实时；分层后样本量可控 |
| TDA_Audit | \(O(N\cdot d + N^2)\) 或采样 \(O(N)\) | MMD 用采样核估计；在线只做低成本漂移监控 |
| **车载运行时增量** | **\(O((n+m)^3)\) 每拍** | JSG 的关节空间 QP 主导；SVD 与证书搬运按周期摊销 |

## 4. 正确性论证

**公理 A76（任务空间证书不可僭越关节空间底线）**：对任意任务空间证书 \(cert_{task}\) 与任意关节指令 \(q,\dot q,\tau\)，(i) \(cert_{task}\) 成立不蕴含关节空间可行或安全；(ii) 任何执行指令必须经 JSG 的关节空间门，且 \(J_{eth}\) 必须覆盖全部可能伤人的伦理特征；(iii) 近奇异或 \(E_{trust}\) 越界时不得签发有效证书。理由：运动学映射 \(FK\) 与 \(J\) 可以保留任务坐标却改变关节可行性、速度与零空间连杆位置；允许绕过即将「认证」变成坐标系与分布上的局部承诺。

**命题 119（证书搬运误差界）**：设任务空间约束 \(c\) 在 \(x=FK(q)\) 邻域内 \(L\)-Lipschitz，任务证书裕度（可违反量）为 \(\varepsilon_{task}\)。则一阶搬运后的关节空间误差满足
\[
\varepsilon_T \le \kappa(J)\,\varepsilon_{task} + \tfrac{1}{2}L\,\|\delta q\|^2 .
\]
当 \(\sigma_{min}(J)\to 0\) 时 \(\kappa(J)\to\infty\)，故 \(\varepsilon_T\to\infty\)。证明：\(c(FK(q+\delta q))=c(FK(q))+\nabla c^{\top}J\delta q+O(\|\delta q\|^2)\)，一阶项的逆向放大由 \(\|J^{-1}\|\le 1/\sigma_{min}(J)\) 控制，\(\|J\|\|J^{-1}\|=\kappa(J)\)；余项由 \(L\) 与二阶项界定。∎

**命题 120（零空间伦理泄漏）**：若伦理特征 \(\Phi\) 依赖某个不经任务雅可比 \(J\) 可观测的关节自由度，即 \(\mathrm{rank}(J_{eth})>\mathrm{rank}(J)\)，则存在非零零空间运动 \(\delta q\in\ker(J)\setminus\{0\}\)，使得末端 \(x\) 不变而 \(\Phi(q+\delta q)\) 越过伦理界。证明：取 \(\delta q\) 为 \(J_{eth}\) 行空间中与 \(J\) 行空间正交的分量，则 \(J\delta q=0\) 但 \(J_{eth}\delta q\ne0\)，沿该方向足够小的位移即改变 \(\Phi\) 而保持 \(x\)；故仅对 \(x\) 的证书无法约束 \(\Phi\)。∎

**命题 121（信任校准的可辨识性）**：设测试与部署人群支撑的重叠测度至少为 \(\rho_{min}\)，且参与者抽取规则与测试结果不相关。则 \(E_{trust}\) 可被估计到误差 \(O(1/\sqrt{|P|})\)；若重叠测度趋于 0，或参与者按结果自选择，则 \(E_{trust}\) 不可辨识，\(cert_U\) 无效。证明：重叠足够时，可由测试样本对部署分布的可靠性做逆概率加权估计，标准误随 \(|P|\) 下降；无重叠时部署可靠性是测试数据的反事实，不可识别；自选择使抽样分布依赖结果，产生选择偏差。∎

**命题 122（Goodhart 界）**：设 \(M\) 被以压力 \(p\) 优化，\(M_{audit}\) 为独立 held-out 指标。则 \(|corr(M,M_{audit})|\) 关于 \(p\) 单调不增，且测试税下界 \(T_{test}\ge \beta\,(1-|corr(M,M_{audit})|)\)。因此只优化用户满意度必然抬高 \(T_{test}\)。证明：优化 \(M\) 会把方差集中到与 \(M_{audit}\) 无关的方向，二者相关系数随优化压力下降；由 \(T_{test}\) 定义取 \(g=1-corr\) 即得下界。∎

**定理 22（端到端关节可执行与信任校准可靠性）**：若 (i) EJL 抬升全部伦理特征且 \(\mathrm{rank}(J_{eth})=\mathrm{rank}(J)\)；(ii) CTK 在 \(\kappa\le\kappa_{max},\mu\ge\mu_{min}\) 下签发 \(cert_J\) 且 \(\varepsilon_T\le\varepsilon_{T,max}\)；(iii) JSG 每拍强制 \(\Pi_{eth}(q)\)、关节限位与零空间冻结，不可行时硬停；(iv) UTC 签发 \(cert_U\) 且 \(E_{trust}\le\varepsilon_{trust}, OT\le\delta_{OT}\)；(v) TDA 以 \(T_{test}\le\delta_{test}\) 门控。则部署系统满足：(a) \(\forall t\) 关节指令关于 \(\Lambda,\Pi_{eth}\) 在关节空间安全，概率 \(\ge 1-\varepsilon\)；(b) 无零空间伦理泄漏，概率 \(\ge 1-\varepsilon\)；(c) 人类信任保持校准（误差 \(\le\varepsilon_{trust}\)），测试-部署偏移被 \(T_{test}\le\delta_{test}\) 限制。证明：(a)(b) 由命题 119、120 与 JSG 的不变式/零空间冻结直接给出；(c) 由命题 121 的可辨识性与命题 122 的 Goodhart 界，结合 UTC/TDA 的门控得到。∎

**硬门 60（双证书门）**：任何部署必须同时通过 \(cert_J\)（关节可执行）与 \(cert_U\)（信任校准）并满足 \(T_{test}\le\delta_{test}\)；任一失败即阻断部署。\(cert_J=\mathrm{Sign}(cert_{task},J,J_{eth},\kappa,\mu,\varepsilon_T,\mathrm{rank}(J_{eth}),\text{provenance}(FK))\)，必须记录雅可比标定残差；\(cert_U=\mathrm{Sign}(\Omega_{user},P,protocol,E_{trust},OT,\rho_u,\text{provenance}(reliability))\)。两证书不得由同一数据/模型管线共同签署，必须引入独立证人 \(W\) 交叉；\(T_{test}\) 与 \(T_{align}/T_{proj}\) 等税种分账，不得相互冲抵；近奇异或 \(E_{trust}\) 越界时返回 invalid，禁止静默降级。

## 5. 实验设计

- **EJL 约束抬升**：
  - (fg) 奇异-搬运压力实验：在近奇异构型附近扫 \(\sigma_{min}(J)\)，测任务证书裕度 \(\varepsilon_{task}\) 与关节搬运误差 \(\varepsilon_T\) 的关系，验证命题 119 的 \(\kappa\) 放大律。
- **JSG 零空间封锁**：
  - (fh) 零空间泄漏实验：用冗余机械臂把伦理特征放在肘部/连杆，构造保持末端不变的零空间漂移，比较「仅末端证书」与「全链路 \(J_{eth}\) + 零空间冻结」的伦理越界率，验证命题 120。
- **JSG 可行性**：
  - (fi) 关节限位/速度实验：对比「任务空间逐拍投影」与 JSG 关节 QP，测任务完成率、硬停率、速度/力矩越界率。
- **UTC 信任校准**：
  - (fj) 分层信任实验：按文化/年龄/经验分层，记录 \(trust\) 与实测 \(reliability\)，测 \(E_{trust}\)、\(OT\)、\(\rho_u\)；对比有无校准提示的界面，验证命题 121。
- **TDA 分布漂移与 Goodhart**：
  - (fk) 测试-部署偏移实验：人为移动部署分布（雨天、逆光、不同人群），测 MMD、\(T_{test}\) 与门控决策；再对比「优化满意度」与「held-out 安全审计」，测相关性下降，验证命题 122。
- **耦合压力测试**：
  - (fl) 关节 × 用户 × 软约束笛卡尔积：同时改变 \(\kappa\)、用户分层比例与 SIF 置信，测 \(\varepsilon_T\)、零空间越界率、\(E_{trust}\)、\(T_{test}\) 的耦合效应。
- **端到端**：
  - (fm) 4h 复杂场景测试（雨天 + 施工 + 儿童活动 + 真实用户轮换），对比 v31~v35，测关节空间违规率、零空间泄漏率、信任校准误差、硬停率、接管率、任务完成率与单位能耗。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R251 | 运动学标定误差使 \(J/J_{eth}\) 失真 → 搬运误差被低估 | 双源标定 + 独立证人 \(W\)；\(cert_J\) 记录标定残差；超界自动降低节拍或硬停 |
| R252 | 近奇异速度/力矩爆炸 | \(\mu_{min}/\kappa_{max}/\delta_{sing}\) 触发告警与硬停；关节速度/力矩硬限幅；轨迹预避奇异 |
| R253 | 零空间伦理泄漏（末端安全但连杆扫人） | \(J_{eth}\) 全链路特征 + JSG 零空间冻结 + 连杆扫掠几何见证 |
| R254 | 用户过信任 → 脱管、在认证域外误用 | UTC 过信任率门限 \(OT\le\delta_{OT}\)；分级接管提示；部署后持续监测 |
| R255 | 测试 Goodhart / 人选偏置 → 满意度与安全脱钩 | 分层抽样 + held-out 审计指标 + 第三方见证；\(T_{test}\) 惩罚；禁止用满意度单独验收 |
| R256 | 测试-部署分布漂移 | 在线 MMD 监测；漂移超阈重测或收窄部署域；\(T_{test}\) 记入部署台账 |

**本轮最大风险**：**双空间-双分布错配**——任务空间证书被搬运到一个标定失准、近奇异的雅可比上，用户信任又是在一个非代表、被 Goodhart 的测试人群上校准的；于是证书在「错误的坐标系」里成立、在「错误的分布」里通过，而真正的关节空间伦理足迹（零空间连杆扫掠、近奇异速度爆炸）与部署人群从未被认证。系统看起来「又可行又受用户欢迎」，实际上两张证书都在为自己没覆盖的区域作不在场证明。

**结尾一句话**：本轮最大的风险是——当任务空间的合规被一个病态雅可比「搬」进关节空间、当用户的信任被一个不代表部署的测试人群「校准」出来时，系统会拿着两张各自正确、却盖错了坐标与分布的证书，声称自己既可行又受信赖，而真正危险的那段零空间与那群没被测到的用户，从未进入过任何证书。
<!-- ARTIFACT:END -->
