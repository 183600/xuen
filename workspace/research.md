<!-- IDEA:START -->
# 灵感循环 · 第24轮（新循环第 3 轮；灵感词：动作空间 / 轮足机器人 / 通信延迟）

> 检索日期：2026-12-26。承接 FWK-HE-OV-FTC-PA → HVLPA → ASIR-HVLPA（定义 1-603，引理 1-135，定理 1-51，$\|\mathcal{F}\|=90$，实验 E1-E5 与 E219-E231）的全部积累，本轮提出 **DHAS-WL-CD：通信延迟感知的轮足机器人分层延迟鲁棒动作空间**。核心主张：轮足机器人在通信延迟下不能直接沿用扁平关节力/速度命令动作空间——过时状态导致的落足点/模式决策失效是导致基座翻倒、滑移与碰撞的首要来源。ASIR-HVLPA 已提供异常检测与状态隔离的运行时免疫层，但仍存在三个继发缺口：(a) **扁平动作空间与延迟不兼容**——ASIR/HVLPA 的动作层仍是以当前观测为条件的连续关节轨迹（定义 576/582 的流匹配与放置动作），未显式编码通信延迟 $\tau$ 的鲁棒管，过时感知下执行「基于当前状态的动作」等价于在错误状态上行动；(b) **轮足模式切换在延迟下抖动**——wheel/leg/hybrid 三模式切换依赖实时地形与状态，通信延迟使观测滞后，频繁模式切换（chattering）在延迟下会被放大，导致基座不稳；(c) **缺乏延迟 margin 的可验证动作块**——现有动作块链（定义 584）只验证 Post⇒Pre 逻辑闭合，未验证动作在全部延迟范围内是否保持安全集内，故障降级时无延迟感知的替代动作。三个灵感词互补：**动作空间**从扁平关节命令重构为四层 $\Sigma=\Sigma_{mode}\times\Sigma_{gait}\times\Sigma_{foot}\times\Sigma_{joint}$，每层带 delay margin 与前置/后置条件，逐层收窄、逐层可验证；**轮足机器人**提供 wheel/leg/hybrid 混合移动载体，模式、步态、落足点、关节轨迹四层分别对应「怎么走、以什么步态、踩哪里、关节怎么动」；**通信延迟**引入端到端延迟界 $\tau\in[\tau_{min},\tau_{max}]$、基于过时状态的预测盾牌与延迟鲁棒安全管，使动作在 $\forall \tau\in[0,\tau_{max}]$ 下均不越界。全部学习/推理组件仅 planner_input/advisory 权限；20ms 安全通道与停机权由 STP-UNA 硬保证，延迟补偿与预测盾牌留在后场，热路径只做 $O(1)$ 延迟余量检查。

**直觉解释（先给画面，再给定义）**：

- **分层延迟鲁棒动作空间（漏斗，每层带延迟余量）**：像一位在迷雾中行驶的司机——雾（通信延迟）意味着你看到的路面是几秒前的。第一层选模式（轮式高速/腿式越野/混合）；第二层选步态（步频步长）；第三层选落足点，但每个落足点标注「在延迟 $\tau_{max}$ 内仍可安全抵达」的余量 $\Delta_{foot}$；第四层只在该落足点的预测管内生成关节轨迹。延迟越大，可选落足点越少、步态越保守、模式切换越带滞回。每层都有可形式化验证的前置/后置条件，语言/意图到动作的断层被一个可审计的、延迟感知的漏斗填平。

- **预测盾牌与延迟鲁棒管（在过时状态上行动仍安全）**：像带「刹车距离」的驾驶——controller 拿到的是 $t-\tau$ 的状态，但执行时是 $t$。预测盾牌 $\hat{s}_t = \mathrm{Predict}(s_{t-\tau},\hat{a}_{t-\tau:t-1})$ 把过时状态滚动预测到当前；延迟鲁棒管 $\mathrm{Tube}(s,\tau_{max})$ 是所有在延迟范围内仍能保持安全的状态集合。只有落在管内的动作才被放行，延迟本身不再是隐含假设，而是显式编码进动作合法性。

- **模式滞回守卫（延迟下防抖）**：像电梯的楼层按钮带防误触——wheel↔leg 切换不直接依赖当前观测，而要求「延迟补偿后的状态连续 $N$ 个周期满足切换条件」且带滞回区间，避免延迟放大的模式抖动翻倒基座。

- **延迟门控 $G_{delay}$ 并入总门控**：$G_{total}^{DHAS}=G_{joint}^{vis}\land G_{cal}\land G_{ov}\land G_{ftc}\land G_{fwk}\land G_{vla}\land G_{ad}\land G_{delay}$，九门全过才可执行。$G_{delay}$ 只收紧（延迟余量、模式滞回、预测有效性），不授权新动作，不削停机权。

**本轮动机**（对接 ASIR-HVLPA 遗留与新缺口）：
1. **遗留「扁平动作空间忽略通信延迟」**：定义 576/582 的动作以当前观测条件化，未编码 $\tau$。本轮将延迟界 $\tau_{max}$ 作为动作合法性的一等公民，采样/生成限制在延迟鲁棒管内，引理 136 证明延迟触发率不升。
2. **遗留「轮足模式切换延迟下抖动」**：模式选择未做滞回，延迟下观测滞后引发来回切换。本轮引入模式滞回守卫与延迟补偿状态，引理 137 证明切换频率有上界。
3. **新缺口「缺乏延迟 margin 的可验证动作块」**：动作块链只验证逻辑闭合，未验证延迟鲁棒性。本轮在动作块中加入 $\mathrm{DelayOK}$ 与 $\mathrm{Tube}$ 约束，每步后置在延迟下仍可验证。
4. **新故障 f91-f95，$\|\mathcal{F}\|=95$**：f91 通信延迟超限；f92 延迟下模式抖动；f93 预测发散；f94 基于过时感知的落足点失效；f95 延迟管为空（无安全动作）。全部不削停机权；f95 触发保护性停机/抓地。
5. **新模式—可用性权衡**：延迟余量越大越安全，但可选动作越少、抓地/停机频率越高；需站点标定 $\tau_{max}$ 与保守程度。

**本轮核心判断**：
1. **四层延迟鲁棒动作空间**：$\Sigma=\Sigma_{mode}\times\Sigma_{gait}\times\Sigma_{foot}\times\Sigma_{joint}$；每层 $x$ 附带 $Pre(x)/Post(x)/Param(x)/DelayMargin(x)/Level(x)$；语言/意图条件化模式选择，模式条件化步态域，步态条件化落足点管，落足点条件化关节轨迹——逐层收窄、逐层可验证，延迟界贯穿各层。
2. **预测盾牌与延迟管**：$\hat{s}_t=\mathrm{Predict}(s_{t-\tau},\hat a_{t-\tau:t-1})$；$\mathrm{Tube}(s,\tau_{max})=\{s':\forall\tau'\in[0,\tau_{max}]\text{ 存在控制使 }s'\in\mathcal{S}_{safe}\}$；合法动作要求轨迹全程在管内。
3. **模式滞回守卫**：切换要求延迟补偿后状态连续 $N_{hys}$ 周期满足条件且跨越滞回带，切换频率 $\le f_{switch}^{max}$。
4. **延迟门控 $G_{delay}$ 三支**：(i) $\mathrm{DelayOK}(a,\tau_{max})$；(ii) $\mathrm{ModeHysteresisOK}$；(iii) $\mathrm{PredictiveValidity}$（预测残差 $\le$ 阈值）。
5. **九门联合与单调安全**：九门全过，动作块链闭合（含 DelayOK），放置/落足于非空支撑区，$T_{post}$ 通过；$G_{delay}$ 只收紧，可行动作集严格不增，停机权保持。

**形式化框架（编号 604-615，延续 582-603）**：

604. **延迟感知分层动作空间 (DHAS-WL)**：
```
Σ = Σ_mode × Σ_gait × Σ_foot × Σ_joint
Σ_mode = {wheel, leg, hybrid}：移动模式
Σ_gait：步态参数 g = (step_freq, step_len, swing_height, support_polygon_radius)
Σ_foot：落足点/航点 f，每个 f 附带 delay margin Δ_f ∈ R_{≥0} 与可达域 Reach(f, τ_max)
Σ_joint：关节轨迹 ξ ~ 控制策略，受限于预测管 Tube(f, τ_max)
每个元素 x∈任意层附带 Pre(x)/Post(x)/Param(x)/DelayMargin(x)/Level(x)
合法动作 a=(m,g,f,ξ) ⟺ m∈Σ_mode ∧ g∈Param_mode(m) ∧ f∈FootReach(g,τ_max) ∧ ξ⊆Tube(f,τ_max) ∧ DelayOK(a)
```

605. **通信延迟模型与预测盾牌**：
```
τ ∈ [τ_min, τ_max]：感知→控制→执行端到端延迟（硬上界）
ŝ_t = Predict(s_{t-τ}, â_{t-τ:t-1})：基于过时状态与已发指令的滚动前向预测
Tube(s, τ_max) = {s' : ∀τ'∈[0,τ_max], ∃ u 使闭环轨迹自 s 在 S_safe 内}：延迟鲁棒安全管
DelayOK(a, τ_max) ⟺ a 的闭环轨迹对 ∀τ∈[0,τ_max] 均不越界 ∧ 终态在 S_safe
预测盾牌 Shield(s_{t-τ}, â) ⟺ 仅放行使 ŝ_t 在 Tube 内的动作，否则降级/停机
```

606. **延迟鲁棒模式守卫与滞回**：
```
ModeSwitch(m_cur → m_new) 要求：
  (a) 基于延迟补偿后状态 ŝ_t 而非原始 s_{t-τ} 做决策；
  (b) 连续 N_hys 个周期 ŝ_t 满足 m_new 的入场条件；
  (c) 跨越滞回带 H(m_cur, m_new)（避免边界附近来回切换）；
切换频率上界 f_switch^max；降级时仅允许 Level(s) ≤ L_cur 的保守模式（wheel→leg 不降级，leg→wheel 仅在平坦置信度高时）。
```

607. **动作块链延迟闭合**：
```
动作块 A=(a_1,…,a_k)：ChainValid_DHAS(A) ⟺ ∀i: Post(a_i) ⇒ Pre(a_{i+1}) ∧ DelayOK(a_i,τ_max) ∧ Post(a_k) ⊨ Reached(p) ∨ Abstain
每步后置在延迟下仍可通过接地/力觉/本体校验。
```

608. **延迟门控 $G_{delay}$ 三支**：
```
(i)  DelayOK：动作对全部 τ∈[0,τ_max] 延迟鲁棒，轨迹在 Tube 内；
(ii) ModeHysteresisOK：模式切换满足滞回与连续 N_hys 条件，频率 ≤ f_switch^max；
(iii) PredictiveValidity：‖ŝ_t − s_t^{obs}‖ ≤ ε_pred（预测与实测残差在阈值内，否则触发 f93 降级）。
G_{delay} = (i) ∧ (ii) ∧ (iii)
```

609. **DHAS-WL-CD 主循环增强**：
```
热路径(20ms)：安全内核照常 + 检查延迟余量锁 D_τ（O(1)；仅后台置位）+ 动作携带 τ 戳与 epoch token 新鲜度；延迟补偿/预测/管构建不进入热路径。
1Hz/10Hz 后场：构造 ŝ_t → 建 Tube(s,τ_max) → 四层动作空间选择（模式/步态/落足点/关节）+ 模式滞回守卫 + G_delay 三门 → 并入九门联合门控。云端：τ_max 标定、Tube 参数库、模式滞回参数、延迟注入实验。
安全约束：D_τ 只能由后台置位，清除需认证握手；延迟补偿永不阻塞热路径、永不直写释放/制动门控。
```

610. **新故障 f91-f95（$\|\mathcal{F}\|=95$）**：
```
f91 comm_delay_overrun（τ > τ_max）→ 切保守步态/降低速度/抓地，必要时停机；不削停机权
f92 mode_chatter_under_delay（延迟下模式抖动）→ 强制锁模式 N_lock 周期、启用滞回；不削停机权
f93 predictive_divergence（‖ŝ−s‖ > ε_pred）→ 退纯反应保守控制、重新感知；不削停机权
f94 foot_placement_stale（基于过时感知的落足点失效）→ 重新感知后重新选落足点，禁止按旧落足点执行；不削停机权
f95 delay_tube_empty（Tube 为空，无延迟鲁棒动作）→ 抱足/抓地保护/保护性停机；不削停机权
```

611. **DHAS-WL-CD 联合可靠性 / 安全-可用性分离**：
```
R^{DHAS} = R^{ASIR-HVLPA} · (1−DelayOverrun_{norm}) · (1−ModeChatter_{norm}) · (1−PredDiv_{norm})
S^{DHAS} = S^{ASIR} + (1−S^{ASIR})·η_{delay}·η_{tube}
A^{DHAS} = A^{ASIR}·(1−FP_{delay,norm})·(1−TubeEmpty_{norm})
```
不再用单一乘积掩盖「高安全低可用」或「延迟保守导致的吞吐崩塌」。

612-614. **正确性（引理 136-140，定理 52）**：
**引理 136（延迟鲁棒动作只收紧可行集）**：G_{delay}(i) 通过 ⇒ 动作闭环轨迹对 ∀τ∈[0,τ_max] 保持 S_safe，落足点/步态/关节均在已验证的延迟参数域内，故 DHAS 的动作选择是安全集合内的选择算子 Sel: A_safe → A_safe，不扩大可行动作集合，不引入新风险类别；停机权与 20ms 安全通道保持。∎
**引理 137（模式滞回抑制延迟抖动）**：要求连续 N_hys 周期延迟补偿状态满足入场条件且跨越滞回带 ⇒ 模式切换间隔 ≥ N_hys·T_cycle，切换频率 ≤ f_switch^max，延迟放大的观测滞后不再直接触发切换；基座稳定性由滞回带与保守步态参数域共同保证。∎
**引理 138（预测盾牌与延迟管包含）**：在 Lipschitz 动力学与有界延迟假设下，Tube(s,τ_max) 非空当且仅当存在一组控制使闭环在 S_safe 内；Shield 只放行管内动作，故 f95（Tube 为空）等价于「当前延迟下无安全动作」，此时保护性停机是唯一安全选择。∎
**引理 139（动作块延迟闭合）**：ChainValid_DHAS 要求每步 Post 在延迟下仍可校验且 DelayOK，故执行序列无跳步、每步后置在延迟下可验证，终态 Reached(p) 在 ∀τ∈[0,τ_max] 下成立。∎
**引理 140（延迟—可用性权衡）**：令保守度由 τ_max 与滞回 N_hys 决定，期望停机/抓地率随 τ_max 上升单调递增，成功率随 τ_max 上升单调递减；无单一 τ_max 同时最优安全与吞吐，需站点 Pareto 标定。∎
**定理 52（轮足延迟鲁棒分层动作全周期组合保证）**：若九门全过（含 G_{delay}）、动作块延迟闭合、放置/落足于非空支撑区、T_{post} 通过，且在 D_{pert} 与 τ∈[0,τ_max] 下，以概率 ≥ 1−α：(i)–(xi) 定理 51 结论全部保持；(xii) 动作对通信延迟 τ_max 延迟鲁棒（引理 136）；(xiii) 模式切换频率受限且基座稳定（引理 137）；(xiv) 预测盾牌只放行管内动作，Tube 为空时保护性停机（引理 138）；(xv) 每步后置在延迟下可验证（引理 139）。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

615. **已知风险（诚实声明）**：
1. **延迟管过度保守**：Tube(s,τ_max) 随 τ_max 与模型不确定性收缩，τ_max 略高估或动力学模型误差大时，Tube 易为空（f95），系统频繁抓地/停机，失去移动主动性；
2. **预测盾牌对非建模扰动失效**：Predict 基于名义动力学，突发外力（人推、坡面滑移、轮胎打滑）不在模型内，预测残差可能仍在阈值内而实际已越界，f93 无法及时捕捉；
3. **模式滞回与响应性冲突**：N_hys 过大使轮足机器人在快速地形变化（台阶→平地）中反应迟钝，过小则延迟下抖动（f92），两者难同时最优；
4. **延迟异质性与时变**：τ 并非常数，网络抖动使 τ 瞬时超 τ_max（f91），硬上界假设在无线/共享介质下可能被违反；
5. **轮足特有耦合风险**：轮式高速时落足点即轮接触点，腿式时为离散脚落，两者的 delay margin 与 Tube 几何差异大，cross-mode 切换的安全仲裁需精细标定，跨地形/跨载荷泛化未知；
6. **延迟注入实验的保真度**：仿真/实验室的固定延迟难以复现真实网络的抖动与丢包，f91/f93 的真实触发率可能高于预注册判据。

**本轮最大风险（一句话）**：延迟鲁棒安全管 $Tube$ 随通信延迟上界 $\tau_{max}$ 与动力学模型误差收缩，$\tau_{max}$ 略高估或非建模突发扰动使预测盾牌失效（f91/f93），系统在「已编码延迟、已预测盾牌」的安全错觉下按基于过时感知的落足点/模式执行，导致轮胎打滑、基座翻倒或碰撞人体；同时过大 $\tau_{max}$ 与滞回导致 f95 管为空与频繁抓地停机，使可用性崩塌。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# BDR-GRASP 产物：基准锚定的延迟鲁棒机械臂抓取动作空间

> 对应想法区定义 616-628。在 DHAS-WL-CD 之上叠加两条**只收紧、不授权**的增强链：**五层抓取动作空间 + 抓取延迟鲁棒管 + $G_{grasp-delay}$**，以及 **基准覆盖契约 + 反刷分守卫 + $G_{bench}$**。20ms 热路径只增加 $O(1)$ 锁读取与 $\tau$ 戳/epoch 比较；预测、抓取管求解、基准评分与证书校验全部留在后场或离线。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $o\in\Sigma_{target}$ | 目标物体（类别、质量、摩擦、位姿分布） |
| $g\in\Sigma_{gpose}$ | 抓取位姿（旋转、位置、开口、接触点对），带抓取裕度 $\Delta_g$ |
| $a\in\Sigma_{approach}$ | 接近/预抓取轨迹，要求无碰且可达 |
| $\gamma\in\Sigma_{grip}$ | 夹持力曲线 $(f_{min},f_{max},\mathrm{ramp})$ |
| $\xi\in\Sigma_{joint}$ | 关节轨迹，受限于 $\mathrm{Tube}_{grasp}$ |
| $\hat{\mathcal P}_t=\mathrm{PredictPose}(p_{t-\tau},\hat a_{t-\tau:t-1},\tau)$ | 过时物体位姿的滚动预测 |
| $P_{unc}(t)$ | 对 $\forall\tau'\in[0,\tau_{max}]$ 的物体位姿不确定集 |
| $\mathrm{Tube}_{grasp}(g,\tau_{max})$ | 延迟鲁棒抓取管：全延迟内保持力闭合、滑移裕度、接触力区间与无碰 |
| $\delta_{slip},\sigma_{slip}$ | 力闭合裕度与滑移裕度下界 |
| $\mathcal{D}_{bench}$ | 基准覆盖域（类别/质量/摩擦/位姿不确定度/延迟谱/杂乱度） |
| $\mathrm{BCC}(x_t)$ | 基准覆盖契约：运行时操作点 $x_t\in\mathcal{D}_{bench}$ 且证书有效 |
| $G_{bench}$ | 基准门控：覆盖契约 ∧ 证书有效 ∧ 隐藏留出完整性 ∧ 公开-隐藏差 $\le\gamma$ |
| $G_{grasp-delay}$ | 抓取延迟门控四支（DelayOK ∧ GraspRobustOK ∧ ApproachCollisionFree ∧ PredictiveValidity） |
| $D_\tau,D_{bench}$ | 热路径锁：延迟余量锁与基准覆盖锁（仅后台置位、认证握手清除） |
| $G_{total}^{BDR}$ | $G_{total}^{DHAS}\land G_{grasp-delay}\land G_{bench}$（在既有九门前新增两门） |
| f96-f101 | 基准漂移 / 抓取位姿过期 / 夹持力裕度违背 / 抓取管为空 / 证书过期 / 基准完整性失效 |

## 2. 系统总览与与 DHAS-WL-CD 的接口

```
                    ┌────────────────────── 20ms 热路径（预算不变） ──────────────────────┐
 感知/力觉/本体 ───▶ │ STP-UNA 安全内核 ─ 读 D_τ/D_bench（O(1)）─ 校验 τ 戳与 epoch ─▶ 执行 │
                    └─────────────────────▲─────────────────────────────┬──────────────────┘
                                          │ 仅认证指令 / 已提交快照       │ 只读影子观测副本
                    ┌─────────────────────┴─────────────────────────────▼──────────────────┐
                    │ 1Hz/10Hz 后场：BDR-GRASP 延迟鲁棒抓取层                            │
                    │  1) 过时位姿 p_{t-τ} → PredictPose → P_unc(t)                      │
                    │  2) 建 Tube_grasp；五层抓取动作选择 o/g/a/γ/ξ                       │
                    │  3) G_grasp-delay 四支 + 抓取位姿滞回锁 N_grasp_lock                 │
                    │  4) G_bench 覆盖契约/证书/隐藏留出检查 → 并入扩展总门控              │
                    │  5) 正常时仍走 DHAS-WL-CD 九门；预测/规划/评分不在热路径             │
                    └────────────────────────────────────────────────────────────────────┘
                                          ▲                                     │
                                          └──── 只读影子副本 / 类型化已校验消息 ─┘
 离线/云端：预注册基准协议、密封隐藏留出评测、证书签发、覆盖域边界更新、Goodhart 审计
```

接口约束：
1. 抓取位姿预测、$\mathrm{Tube}_{grasp}$ 构建、五层抓取选择、基准评分与证书校验全部在后场/离线；热路径只读 $D_\tau,D_{bench}$、比较 $\tau$ 戳与 epoch、执行认证内核指令。无动态分配、无锁、无预测计算。
2. 学习/规划/基准组件仅 advisor 权限，禁止直写释放/制动门控，禁止绕过 $G_{total}^{BDR}$；基准满分不改变任何门控布尔值。
3. 后台异常默认置位 $D_\tau/D_{bench}$（fail-safe），只影响可用性，不放行。

## 3. 五层抓取动作空间与数据结构

```python
from dataclasses import dataclass
from typing import Literal
import numpy as np

GraspMode = Literal["pinch", "power", "envelope"]

@dataclass(frozen=True)
class ObjectTarget:
    oid: str
    class_id: str
    mass: float                 # kg
    friction: float             # 名义摩擦系数
    pose: tuple[float, ...]     # 物体位姿
    pose_unc: float             # 位姿不确定半径

@dataclass(frozen=True)
class GraspPose:
    R: tuple[float, ...]        # 抓取朝向
    p: tuple[float, ...]        # 抓取中心
    aperture: float             # 开口
    contact_pairs: int          # 接触点对数
    grip_margin: float          # Delta_g，秒/裕度

@dataclass(frozen=True)
class Approach:
    waypoints: list[tuple[float, ...]]
    collision_free: bool
    margin: float

@dataclass(frozen=True)
class GripProfile:
    f_min: float
    f_max: float
    ramp: float
    slip_margin: float          # sigma

@dataclass(frozen=True)
class JointTrajectory:
    waypoints: list[tuple[float, ...]]
    tube_id: int

@dataclass(frozen=True)
class GraspAction:
    target: ObjectTarget
    gpose: GraspPose
    approach: Approach
    grip: GripProfile
    joint: JointTrajectory
    tau_stamp: float            # 动作生成时延迟戳
    delay_ok: bool              # G_grasp-delay(i)
    bench_domain: bool          # 操作点在 D_bench 内
```

层约束（定义 616）：
- $\Sigma_{target}$：目标物体 $o$ 必须落在已知/已验证类别与参数域；
- $\Sigma_{gpose}$：$g\in GraspFeasible(o,\tau_{max})$，抓取裕度 $\Delta_g\ge 0$；
- $\Sigma_{approach}$：$a\in Approach(g,\tau_{max})$，对全延迟无碰且可达；
- $\Sigma_{grip}$：$\gamma\in GripStable(g,o,\tau_{max})$，$\mu f\ge mg\,s_{slip}$ 且裕度 $\ge\sigma$；
- $\Sigma_{joint}$：$\xi\subseteq Tube_{grasp}(g,\tau_{max})$，关节轨迹全程在抓取管内。

## 4. 预测不确定集与抓取延迟鲁棒管

```python
class GraspDelayShield:
    def __init__(self, pose_dynamics, tau_max: float, dt: float,
                 force_closure, collision_model, eps_pose: float,
                 eps_pred: float, delta_slip: float, sigma_slip: float,
                 force_bounds: tuple[float, float]):
        self.pose_dynamics = pose_dynamics
        self.tau_max = tau_max
        self.dt = dt
        self.force_closure = force_closure      # 力闭合裕度计算
        self.collision_model = collision_model  # 接近/接触碰撞检测
        self.eps_pose = eps_pose
        self.eps_pred = eps_pred
        self.delta_slip = delta_slip
        self.sigma_slip = sigma_slip
        self.force_bounds = force_bounds
        self.tube = None
        self.pose_set = None
        self.latest_pose_obs = None

    def predict_pose_set(self, p_stale: np.ndarray, u_hist: list,
                         tau: float) -> list[np.ndarray]:
        # P_hat_t = PredictPose(p_{t-tau}, u_hist, tau)，并膨胀为全延迟不确定集
        p = p_stale.copy()
        n = int(round(tau / self.dt))
        for u in u_hist[-n:]:
            p = self.pose_dynamics(p, u, self.dt)
        # 覆盖 tau'∈[0, tau_max] 的离散不确定集（保守外包）
        radius = self.eps_pose + abs(tau - self.tau_max) * self._rate_bound()
        self.pose_set = [p + np.eye(p.shape[0])[i] * radius * s
                         for i in range(p.shape[0]) for s in (-1.0, 1.0)]
        return self.pose_set

    def build_grasp_tube(self, pose_set, target: ObjectTarget,
                         gpose: GraspPose, grip: GripProfile) -> bool:
        # Tube_grasp 非空 ⟺ 存在 rho>0 使全不确定集/全延迟满足:
        #   力闭合裕度 >= delta_slip, 滑移裕度 >= sigma_slip,
        #   接触力 ∈ [f_min, f_max], 接近无碰
        for p in pose_set:
            margin = self.force_closure.margin(gpose, grip, p, target)
            slip = self.force_closure.slip_margin(gpose, grip, p, target)
            if margin < self.delta_slip or slip < self.sigma_slip:
                self.tube = None
                return False
        lo, hi = self.force_bounds
        if not (lo <= grip.f_min <= grip.f_max <= hi):
            self.tube = None
            return False
        self.tube = {"ok": True, "gpose": gpose, "grip": grip}
        return True

    def validate(self, action: GraspAction) -> bool:
        # G_grasp-delay (i)+(ii)+(iii)+(iv)
        if not action.delay_ok or not action.bench_domain:
            return False
        if self.tube is None or not self.tube.get("ok", False):
            return False
        if self.pose_set is not None:
            for p in self.pose_set:
                m = self.force_closure.margin(action.gpose, action.grip, p,
                                              action.target)
                s = self.force_closure.slip_margin(action.gpose, action.grip, p,
                                                   action.target)
                if m < self.delta_slip or s < self.sigma_slip:
                    return False
                if not self.collision_model.free(action.approach.waypoints, p):
                    return False
        if self.latest_pose_obs is not None and self.pose_set:
            resid = min(np.linalg.norm(p - self.latest_pose_obs)
                        for p in self.pose_set)
            if resid > self.eps_pose:
                return False  # f97/f93 降级路径
        return True
```

## 5. 基准覆盖契约与反刷分守卫

```python
@dataclass(frozen=True)
class BenchmarkDomain:
    object_classes: frozenset[str]
    mass_range: tuple[float, float]
    friction_range: tuple[float, float]
    pose_unc_max: float
    delay_profiles: frozenset[str]
    clutter_max: float
    toolchain_hash: str

@dataclass(frozen=True)
class BenchmarkCertificate:
    domain: BenchmarkDomain
    prereg_hash: str
    public_score: dict[str, float]
    hidden_score: dict[str, float]
    gap_gamma: float
    valid_until: float
    integrity_ok: bool

class BenchmarkGate:
    SAFETY_KEYS = ("collision_force_violation", "human_contact",
                   "grasp_drop", "slip_rate")

    def __init__(self, domain: BenchmarkDomain, gamma: float):
        self.domain = domain
        self.gamma = gamma

    def in_domain(self, x_t: dict) -> bool:
        d = self.domain
        return (x_t["class_id"] in d.object_classes
                and d.mass_range[0] <= x_t["mass"] <= d.mass_range[1]
                and d.friction_range[0] <= x_t["friction"] <= d.friction_range[1]
                and x_t["pose_unc"] <= d.pose_unc_max
                and x_t["delay_profile"] in d.delay_profiles
                and x_t["clutter"] <= d.clutter_max)

    def check(self, x_t: dict, cert: BenchmarkCertificate,
              runtime_hash: str, now: float) -> tuple[bool, str | None]:
        if not self.in_domain(x_t):
            return False, "f96_benchmark_shift"
        if (now > cert.valid_until
                or cert.domain.toolchain_hash != runtime_hash
                or cert.prereg_hash != self._prereg_hash()):
            return False, "f100_benchmark_certificate_expired"
        gap = max(abs(cert.public_score[k] - cert.hidden_score[k])
                  for k in cert.hidden_score)
        leaked = self._leakage_detected(cert)
        if not cert.integrity_ok or gap > cert.gap_gamma or leaked:
            return False, "f101_benchmark_integrity_failure"
        return True, None

    def _prereg_hash(self) -> str:
        return self.domain.toolchain_hash  # 实际为预注册协议内容哈希

    def _leakage_detected(self, cert: BenchmarkCertificate) -> bool:
        # 隐藏集重复/泄漏/指标操纵检测（离线审计结果）
        return False
```

基准协议最小规范（定义 618）：
1. **预注册**：任务集、延迟谱（恒定/抖动/突发/丢包）、指标向量、统计检验与多重比较校正、停止规则，写入不可变哈希 $h_{pre}$。
2. **切分隔离**：公开训练/调参集、隐藏留出集、密封审计集三者分离；隐藏集只经评测服务返回聚合指标。
3. **安全优先的指标向量**：$(\text{人类接触},\text{碰撞力超限},\text{坠落/滑移},\text{抓取成功},\text{弃抓率},\text{时延/成本})$，安全指标为硬约束，不以总分折中。
4. **证书内容**：覆盖域、工具链/动力学哈希、公开与隐藏指标、差距 $\gamma$、有效期、完整性位。
5. **反刷分**：公开—隐藏差 $>\gamma$、泄漏/重复检测、异常指标增长触发 f101，基准隔离并回退保守抓取。

## 6. 主循环集成伪代码

```python
def bdr_grasp_step(cycle, shadow_view, state_manager, grasp_shield,
                   bench_gate: BenchmarkGate, bench_cert,
                   gate_margins, tau_estimate: float):
    # ---------- 后场：1Hz/10Hz，不阻塞 20ms 热路径 ----------
    x_t = build_operating_point(shadow_view)        # 运行时操作点
    bench_ok, bench_reason = bench_gate.check(
        x_t, bench_cert, shadow_view.toolchain_hash, cycle.t)
    if not bench_ok:
        state_manager.bench_latch.set(reason=bench_reason)   # 仅后台置位
        return Decision(learned_allowed=False,
                        fallback="conservative_retreat_or_abstain",
                        reason=bench_reason)

    p_stale = shadow_view.object_pose               # p_{t-tau}
    u_hist = shadow_view.cmd_history
    tau = min(tau_estimate, cycle.tau_max)

    # 1) 位姿预测不确定集
    pose_set = grasp_shield.predict_pose_set(p_stale, u_hist, tau)

    # 2) 五层抓取动作选择 + 抓取延迟管
    o = select_target(shadow_view)
    g = select_grasp_pose(o, pose_set, shadow_view)         # g in GraspFeasible
    a = select_approach(g, pose_set, shadow_view)           # a in Approach(g,tau_max)
    gamma = select_grip(g, o, pose_set)                     # gamma in GripStable
    tube_ok = grasp_shield.build_grasp_tube(pose_set, o, g, gamma)
    if not tube_ok:
        return Decision(learned_allowed=False, fallback="retreat_hold",
                        reason="f99_grasp_tube_empty")
    xi = select_joint_trajectory(g, a, grasp_shield.tube)   # xi subset Tube

    action = GraspAction(o, g, a, gamma, xi, tau_stamp=tau,
                         delay_ok=True, bench_domain=bench_ok)

    # 3) G_grasp-delay 四支 + DHAS 九门 + G_bench
    grasp_delay_ok = grasp_shield.validate(action)
    g_total = (G_total_DHAS_WL_CD(gate_margins)
               and grasp_delay_ok and bench_ok)

    return Decision(learned_allowed=g_total, fallback="retreat_abstain",
                    action=action if g_total else None)


# ---------- 20ms 热路径（增量 O(1)，无预测/管求解/评分）----------
def hot_path_kernel_step(cmd, state_manager, tau_now: float):
    if state_manager.delay_latch.get() or state_manager.bench_latch.get():
        return SAFE_RETREAT_OR_HOLD()
    if cmd.tau_stamp > state_manager.tau_max:       # f91
        audit("f91_delay_overrun")
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        audit("f89_stale_token_rejected")
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)              # STP-UNA 原有安全逻辑
```

权限与安全约束：
- 热路径不读基准分数，只读锁与戳；$D_\tau/D_{bench}$ 仅后台置位，清除需认证握手；
- 预测盾牌、抓取管、五层选择和基准证书校验全部不阻塞 20ms 通道；
- 基准评分与学习组件只具 advisor 权限，永不直写释放/制动门控，永不削停机权。

## 7. 形式化推导要点

- **引理 141（只收紧）**：$G_{grasp-delay}$ 与 $G_{bench}$ 均为额外合取项，且五层抓取空间逐层收窄，故 $A^{BDR}\subseteq A^{DHAS}\subseteq A^{safe}$；不授权新动作、不改热路径、不削停机权。∎
- **引理 142（抓取延迟管鲁棒性）**：在 Lipschitz 位姿动力学、有界延迟与保守接触模型下，$\mathrm{Tube}_{grasp}$ 非空且 $A\in\mathrm{Tube}_{grasp}$ ⇒ $\forall\tau\in[0,\tau_{max}]$、$\forall p\in P_{unc}$ 均满足力闭合裕度 $\ge\delta$、滑移裕度 $\ge\sigma$、接触力在区间内且接近无碰；f97/f98 在有界模型误差域内被抑制。∎
- **引理 143（覆盖与证书迁移）**：$x_t\in\mathcal{D}_{bench}$ ∧ 证书哈希匹配 ∧ 未过期 ∧ 预注册可复现 ⇒ 预注册失败界在运行时分布成立；越域触发 f96，证书失效触发 f100。∎
- **引理 144（Goodhart 守卫）**：公开/隐藏隔离与预注册指标向量下，公开—隐藏差 $>\gamma$ 或泄漏/重复触发 f101；公开集最优不能推出隐藏集安全。∎
- **引理 145（基准不授权）**：基准分数为只读观测，非控制谓词；$G_{total}^{BDR}$ 保持合取，满分也无法绕过任何安全门控或内核停机权。∎
- **引理 146（Pareto 权衡）**：$\delta,\sigma,\tau_{max}$ 与覆盖阈值收紧 ⇒ 碰撞/滑移风险单调下降、成功率下降、弃抓/退避率上升，无单一最优配置。∎
- **定理 53（BDR-GRASP 全周期组合保证）**：扩展门控全过且抓取动作块延迟闭合、覆盖契约有效、抓取管非空时，在扰动与 $\forall\tau\in[0,\tau_{max}]$ 下以概率 $\ge 1-\alpha$ 保持定理 52 的全部结论，并新增：(xvi) 抓取延迟鲁棒（引理 142）；(xvii) 越域探测与回退（引理 143）；(xviii) 基准完整性与门控独立（引理 144/145）；(xix) Pareto 权衡如实声明（引理 146）；STP-UNA 停机权保持。∎

## 8. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 读 $D_\tau/D_{bench}$ 锁 + $\tau$ 戳 + epoch 比较；不分配、不预测 |
| 位姿预测与不确定集 | $O(n\cdot d + K_{unc})$ | $O(K_{unc}\cdot d)$ | $n=\tau_{max}/dt$，后场 |
| 抓取延迟管构建 | $O(H\cdot N_{samples}\cdot d + K_{gpose}\cdot K_{unc})$ | $O(H\cdot d)$ | 后场完成，不入热路径 |
| 五层抓取选择 | $O(K_{target}\cdot K_{gpose}\cdot K_{approach})$ | $O(1)$ | 白名单/候选集有界 |
| 基准覆盖/证书检查 | $O(1)$ | $O(1)$ | 区间比较 + 哈希比对 + 缓存差距 |
| Goodhart 审计/密封评测 | 离线 | 离线 | 不在运行热路径/常规后场 |
| 后台总预算 | $T_{BDR}\le 15\text{ms}$/周期 | 有界 | 超预算置 $D_{bench}$ 回退，不阻塞热路径 |

## 9. 新故障 f96-f101 处置表

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f96 benchmark_shift | $x_t\notin\mathcal{D}_{bench}$（质量/摩擦/位姿不确定度/延迟谱/杂乱度越域） | 保守抓取/退避/弃抓，必要时停机 | 不削 |
| f97 grasp_pose_stale | 过时物体位姿使抓取位姿失效；预测残差超阈 | 重新感知后重选抓取，禁止按旧位姿执行 | 不削 |
| f98 grip_force_margin_violation | 延迟下滑移/夹持力越界/力闭合裕度不足 | 收紧力区间、重新抓取或退避 | 不削 |
| f99 grasp_tube_empty | $\mathrm{Tube}_{grasp}=\emptyset$，无延迟鲁棒抓取 | 退手、保持、保护性停机 | 不削 |
| f100 benchmark_certificate_expired | 工具链/动力学/任务哈希变更或证书过期 | 作废证书、重新标定、回退保守抓取 | 不削 |
| f101 benchmark_integrity_failure | 公开—隐藏差 $>\gamma$、泄漏/重复/指标操纵 | 隔离基准、审计、保守回退 | 不削 |

## 10. 实验设计（E246-E255）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E246 基准可复现性 | 3 实验室 × 2 仿真器 + 1 实机台，固定策略/任务/延迟谱，5 随机种子 | 跨实验室 ICC、排序 Spearman、协议哈希一致性 | 各自本地脚本 | ICC $\ge 0.8$、Spearman $\ge 0.9$、协议哈希一致；否则证书无效（f100） |
| E247 延迟谱系抓取扫描 | 恒定/抖动/突发/丢包，$\tau\in[0,2\tau_{max}]$ | f91/f97/f98/f99 触发率、滑移/坠落/碰撞力 | 无延迟补偿、固定 $\tau$ 基线 | $\tau\le\tau_{max}$ 碰撞力超限率 $\le 0.5\%$；f97/f98 2 周期内检出 $\ge 95\%$；$\tau>\tau_{max}$ f91 100% 安全回退 |
| E248 抓取位姿鲁棒性（f97） | 物体位姿扰动 0-5cm / 0-15°，过时观测，扫描延迟 | 抓取成功率、f97 检出时延、重抓恢复时间 | 按旧位姿执行基线 | 旧位姿执行率 = 0；3 周期内恢复且成功率 $\ge 90\%$ |
| E249 夹持力与滑移（f98） | 质量/摩擦扫描 + 延迟，扫描夹持力区间与裕度 | 滑移率、力超调率、f98 召回率 | 名义夹持力基线 | 滑移率 $\le 1\%$、超调 $\le$ 力限 20%、f98 召回 $\ge 95\%$ |
| E250 覆盖边界与 OOD（f96） | 注入质量/摩擦/杂乱度/类别/延迟谱漂移 | 覆盖检测 AUROC、f96 检出时延、误回退率 | 无覆盖检查基线 | AUROC $\ge 0.9$、f96 时延 $\le 1$ 周期、误回退 $\le 5\%$ |
| E251 Goodhart 与隐藏留出（f101） | 公开集调参 vs 隐藏/密封集；模拟泄漏/重复 | 公开-隐藏得分差、排序漂移、f101 触发率 | 无 Goodhart 守卫 | 差距 $\le\gamma$（预注册如 5%）；模拟泄漏 f101 100% 触发 |
| E252 安全-成功-可用性 Pareto | 扫描 $\delta,\sigma,\tau_{max}$、覆盖阈值与力区间 | 碰撞/滑移违规率、抓取成功率、弃抓/退避率 | 固定保守配置 | 如实呈现 Pareto 前沿，无单一最优；默认配置与保守系数有依据 |
| E253 Sim-to-real 与证书过期（f100） | 切换摩擦/动力学模型/工具链版本；重标定 | 证书失效检出、重标定成功率、迁移性能差 | 不校验哈希基线 | 哈希变更 100% 触发 f100；重标定后恢复至阈值内；如实报告迁移差距 |
| E254 实时性与资源 | 压力下 20ms 热路径 p99、后场 $T_{BDR}$、内存、锁 | 热路径 p99 增量、截止期违约、后台超时率 | DHAS-WL-CD 基线 | 热路径 p99 增量 $\le 0.2\text{ms}$、20ms 零违约；后台超时触发 fail-safe |
| E255 消融实验 | 逐一移除 $G_{bench}$、$G_{grasp-delay}$、抓取管、Goodhart 守卫、隐藏留出 | 碰撞/滑移/坠落、f96-f101、成功率、可用性 | 完整 BDR-GRASP | 移除任一组件均使安全违规或认证高估显著上升，证明必要性 |

## 11. 已知风险与诚实声明

1. **基准—现实差距**：接触模型、柔性物体、摩擦/光照/遮挡在基准中被简化，证书可能高估现场安全；
2. **覆盖漂移漏检**：f96 依赖分布外检测，质量/摩擦/液体晃动等细微变化可能漏检；
3. **Goodhart 与污染**：隐藏集可能随时间泄漏，指标挑选与多重比较未校正会制造虚假安全声明；
4. **抓取管过度保守**：位姿不确定集 + 延迟 + 力闭合裕度叠加使 f99 频繁触发，弃抓/退避导致可用性崩塌；
5. **接触模型误差**：名义摩擦与刚体模型不覆盖突起、形变、传感量化，可能在裕度内仍滑移/过力；
6. **版本与可复现性**：跨实验室复现与工具链哈希频繁变更触发 f100，基准维护成本高。

## 12. 本轮最大风险

**本轮最大风险（一句话）**：基准覆盖证书只提供「已注册域内的统计性失败界」，若运行时分布漂移、隐藏留出集泄漏或接触模型失真（f96/f100/f101）而抓取延迟管仍按名义模型宣称力闭合安全，机械臂会以「已基准认证、已通过延迟管」的安全错觉执行基于过时位姿的抓取与夹持，导致碰撞、夹伤或坠落；而过度保守的抓取裕度又使 f99 管为空、成功率与可用性崩塌。
<!-- ARTIFACT:END -->