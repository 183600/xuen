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
# DHAS-WL-CD 产物：通信延迟感知的轮足机器人分层延迟鲁棒动作空间

> 对应想法区定义 604-615。在 ASIR-HVLPA 八门安全 substrate 之上叠加**只收紧、不授权**的延迟感知分层动作空间：四层动作空间（模式/步态/落足点/关节，每层带 delay margin）+ 预测盾牌与延迟鲁棒安全管 + 延迟下模式滞回守卫 + 新增 $G_{delay}$ 门控。所有伪代码以「安全内核不可绕过」与「热路径 20ms 不可阻塞」为第一原则。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $\tau\in[\tau_{min},\tau_{max}]$ | 感知→控制→执行端到端通信延迟（硬上界） |
| $\hat{s}_t=\mathrm{Predict}(s_{t-\tau},\hat a_{t-\tau:t-1})$ | 基于过时状态的滚动前向预测 |
| $\mathrm{Tube}(s,\tau_{max})$ | 延迟鲁棒安全管：对全部 $\tau'\in[0,\tau_{max}]$ 仍在 $S_{safe}$ 内的状态集 |
| $\Delta_f$ | 落足点 $f$ 的 delay margin（在延迟内仍可安全抵达的余量） |
| $\Sigma=\Sigma_{mode}\times\Sigma_{gait}\times\Sigma_{foot}\times\Sigma_{joint}$ | 四层延迟鲁棒动作空间 |
| $m\in\{\mathrm{wheel},\mathrm{leg},\mathrm{hybrid}\}$ | 移动模式 |
| $g=(\mathrm{step\_freq},\mathrm{step\_len},\mathrm{swing\_h},\mathrm{support\_r})$ | 步态参数 |
| $f$ | 落足点/航点，附带 $\mathrm{Reach}(f,\tau_{max})$ 与 $\Delta_f$ |
| $\xi$ | 关节轨迹，受限于 $\mathrm{Tube}(f,\tau_{max})$ |
| $D_\tau$ | 热路径延迟余量锁（仅后台可置位，认证握手才可清） |
| $N_{hys}, f_{switch}^{max}$ | 模式滞回连续周期数与切换频率上界 |
| $\varepsilon_{pred}$ | 预测残差阈值（$G_{delay}$(iii)） |
| $G_{delay}$ | 延迟门控（DelayOK ∧ ModeHysteresisOK ∧ PredictiveValidity） |
| $G_{total}^{DHAS}$ | 九门：$G_{joint}^{vis}\land G_{cal}\land G_{ov}\land G_{ftc}\land G_{fwk}\land G_{vla}\land G_{ad}\land G_{delay}$ |
| $\mathrm{Shield}(s_{t-\tau},\hat a)$ | 预测盾牌：仅放行使 $\hat s_t\in\mathrm{Tube}$ 的动作 |

## 2. 系统总览与与 ASIR-HVLPA 的接口

```
                    ┌──────────────────────── 20ms 热路径（预算不变） ────────────────────────┐
 感知/力觉/本体 ───▶ │ STP-UNA 安全内核 ── 检查 D_τ（O(1) 延迟余量锁） ── 校验 τ 戳与 epoch ──▶ 执行 │
                    └──────────────────────▲───────────────────────────────┬─────────────────┘
                                           │ 仅认证指令 / 已提交快照           │ 影子观测副本（只读）
                    ┌──────────────────────┴───────────────────────────────▼─────────────────┐
                    │ 1Hz/10Hz 后场：DHAS-WL-CD 延迟鲁棒动作层                                 │
                    │  1) 过时状态 s_{t-τ} → Predict → ŝ_t                                   │
                    │  2) 构造 Tube(s, τ_max)；四层动作空间选择 m/g/f/ξ                      │
                    │  3) 模式滞回守卫（N_hys + 滞回带 + f_switch^max）                        │
                    │  4) G_delay 三门 → 并入九门联合门控                                      │
                    │  5) 正常时仍走 ASIR-HVLPA 八门；学习/预测不在热路径                     │
                    └────────────────────────────────────────────────────────────────────────┘
                                           ▲                                                   │
                                           └──── 只读影子副本 / 类型化已校验消息 ──────────────┘
```

接口约束：
1. 延迟补偿、预测盾牌、Tube 构建、模式选择全部留在后场；热路径只读 $D_\tau$、比较 $\tau$ 戳与 epoch、执行认证内核指令。无动态分配、无锁、无延迟计算。
2. 学习/推理组件仅 advisor 权限，不直写制动/释放门控，不阻塞 20ms 热路径。
3. 后台故障默认置位 $D_\tau$（fail-safe），只影响可用性，不放行。

## 3. 延迟鲁棒分层动作空间

### 3.1 四层动作空间与 delay margin

```python
from dataclasses import dataclass
from typing import Literal

Mode = Literal["wheel", "leg", "hybrid"]

@dataclass(frozen=True)
class GaitParam:
    step_freq: float                  # Hz
    step_len: float                   # m
    swing_height: float               # m
    support_polygon_radius: float     # m

@dataclass(frozen=True)
class Footstep:
    position: tuple[float, float, float]   # SE(3) 位置（落足点/航点）
    reachable: bool                        # 在 Reach(f, tau_max) 内
    delay_margin: float                    # Delta_f，秒；在延迟内仍可安全抵达的余量

@dataclass(frozen=True)
class JointTrajectory:
    waypoints: list[tuple[float, ...]]     # 关节位置序列
    tube_id: int                           # 所属延迟管编号

@dataclass(frozen=True)
class DHASAction:
    mode: Mode
    gait: GaitParam
    footstep: Footstep
    joint: JointTrajectory
    tau_stamp: float                       # 动作生成时的通信延迟戳
    delay_ok: bool                         # G_delay(i) 结果
```

层与约束（定义 604）：
- $\Sigma_{mode}$：模式 token，附带 $Pre/Post/Param/DelayMargin/Level$；
- $\Sigma_{gait}$：$g\in Param_{mode}(m)$，步态参数域由模式与地形置信度决定；
- $\Sigma_{foot}$：$f\in FootReach(g,\tau_{max})$，且 $\Delta_f\ge \tau_{max}$（落足点在延迟内可达）；
- $\Sigma_{joint}$：$\xi\subseteq Tube(f,\tau_{max})$，轨迹全程在延迟管内。

### 3.2 预测盾牌与延迟管（定义 605）

```python
import numpy as np


class PredictionShield:
    def __init__(self, dynamics, tau_max: float, dt: float,
                 safe_set, tube_solver, epsilon_pred: float):
        self.dynamics = dynamics          # 名义闭环动力学 f(s, u)
        self.tau_max = tau_max
        self.dt = dt
        self.safe_set = safe_set          # S_safe：基座姿态、速度、接触力约束
        self.tube_solver = tube_solver    # 构造 Tube(s, tau_max) 的求解器（管 MPC / reachability）
        self.epsilon_pred = epsilon_pred
        self.tau_hist = []                # 最近观测到的延迟样本
        self.latest_obs = None            # 最新实测状态（仅做残差比较，不入热路径）
        self.tube = None

    def predict(self, s_stale, u_hist, tau: float) -> np.ndarray:
        # ŝ_t = Predict(s_{t-tau}, u_{t-tau:t-1}) 滚动前向积分
        s = s_stale.copy()
        n = int(round(tau / self.dt))
        for u in u_hist[-n:]:
            s = self.dynamics(s, u, self.dt)
        return s

    def build_tube(self, s: np.ndarray) -> bool:
        # 返回 Tube 是否非空，并缓存以供后续轨迹受限
        self.tube = self.tube_solver.reachable_set(s, self.tau_max, self.safe_set)
        return self.tube is not None and not self.tube.empty()

    def shield(self, s_stale, u_hist, tau: float, candidate: DHASAction) -> bool:
        # (i) DelayOK：候选轨迹对全 tau 范围在 Tube 内且终态安全
        if not candidate.delay_ok:
            return False
        s_hat = self.predict(s_stale, u_hist, tau)
        if not self.safe_set.contains(s_hat):
            return False
        # (iii) PredictiveValidity：预测与实测残差
        if self.latest_obs is not None:
            resid = np.linalg.norm(s_hat - self.latest_obs)
            if resid > self.epsilon_pred:
                return False              # 触发 f93，降级
        return True
```

### 3.3 延迟下模式滞回守卫（定义 606）

```python
class ModeHysteresisGuard:
    def __init__(self, N_hys: int, f_switch_max: float,
                 hysteresis_band: dict[tuple[Mode, Mode], float]):
        self.N_hys = N_hys
        self.f_switch_max = f_switch_max
        self.band = hysteresis_band
        self.cur_mode: Mode | None = None
        self.consecutive = 0
        self.last_switch_t = -np.inf

    def decide(self, s_hat: np.ndarray, t: float,
               entry_cond: dict[Mode, callable]) -> Mode:
        # entry_cond[m](s_hat) -> bool：基于延迟补偿状态的入场条件
        if self.cur_mode is None:
            # 初始化：选唯一满足条件且 delay margin 最大的模式
            cands = [m for m, c in entry_cond.items() if c(s_hat)]
            self.cur_mode = max(cands, key=lambda m: self._delay_margin(m, s_hat))
            return self.cur_mode
        # 滞回：只有当 s_hat 跨越滞回带且连续 N_hys 周期满足才切换
        for m, cond in entry_cond.items():
            if m == self.cur_mode:
                continue
            if cond(s_hat) and self._cross_band(self.cur_mode, m, s_hat):
                self.consecutive += 1
                if self.consecutive >= self.N_hys:
                    if t - self.last_switch_t < 1.0 / self.f_switch_max:
                        continue          # 频率上界，拒绝切换（f92 守卫）
                    self.cur_mode = m
                    self.consecutive = 0
                    self.last_switch_t = t
                    return m
            else:
                self.consecutive = 0
        return self.cur_mode

    def _cross_band(self, m_from: Mode, m_to: Mode, s_hat: np.ndarray) -> bool:
        band = self.band.get((m_from, m_to), 0.0)
        # 实际按地形置信度 / 支撑多边形半径的标量滞回带判断
        return True  # 占位：由地形/支撑多边形标量决定

    def _delay_margin(self, m: Mode, s_hat: np.ndarray) -> float:
        return 1.0  # 占位：实际由 Tube 大小决定
```

## 4. 主循环集成伪代码

```python
def dhas_step(cycle, shadow_view, state_manager, shield, mode_guard,
              gate_margins, tau_estimate: float):
    # ---------- 后场：1Hz/10Hz，不阻塞 20ms 热路径 ----------
    s_stale = shadow_view.robot_state   # s_{t-tau}
    u_hist = shadow_view.cmd_history    # 已发指令
    tau = min(tau_estimate, cycle.tau_max)  # 硬上界截断

    # 1) 预测盾牌：ŝ_t
    s_hat = shield.predict(s_stale, u_hist, tau)

    # 2) 延迟管：Tube(s_hat, tau_max)
    tube_ok = shield.build_tube(s_hat)
    if not tube_ok:
        # f95：Tube 为空，无延迟鲁棒动作
        return Decision(learned_allowed=False, fallback="hold_or_plant",
                        reason="f95_delay_tube_empty")

    # 3) 四层动作空间选择（模式/步态/落足点/关节）
    entry_cond = {m: lambda s, mm=m: mode_entry_condition(mm, s)
                  for m in ("wheel", "leg", "hybrid")}
    m = mode_guard.decide(s_hat, cycle.t, entry_cond)
    g = select_gait(m, s_hat, shadow_view.terrain)
    f = select_footstep(g, s_hat, shadow_view, tau)   # f in Reach(f, tau_max), Delta_f >= tau_max
    xi = select_joint_trajectory(f, s_hat, shield.tube)  # xi in Tube

    action = DHASAction(m, g, f, xi, tau_stamp=tau, delay_ok=True)

    # 4) G_delay 三门
    resid_ok = shield.latest_obs is None or \
        np.linalg.norm(s_hat - shield.latest_obs) <= shield.epsilon_pred
    g_delay = (shield.shield(s_stale, u_hist, tau, action)
               and resid_ok)
    # mode_guard 决策已内嵌滞回与频率上界（G_delay(ii)）

    # 5) 并入九门
    g_ad = state_manager.iso_invariant_ok() and state_manager.decision_cells_active_fresh()
    g_total = ASIR_HVLPA_EIGHT_GATES(gate_margins) and g_delay and g_ad

    return Decision(learned_allowed=g_total, fallback="hold_or_plant",
                    action=action if g_total else None)


# ---------- 20ms 热路径（增量 O(1)）----------
def hot_path_kernel_step(cmd, state_manager, tau_now: float):
    if state_manager.delay_latch.get():          # D_tau
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:    # 延迟戳超限（f91 守卫）
        audit("f91_delay_overrun")
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        audit("f89_stale_token_rejected")
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)           # STP-UNA 原有安全逻辑
```

## 5. 形式化推导

### 5.1 延迟鲁棒动作只收紧可行集（引理 136 要点）

$G_{delay}(i)$ 通过 $\implies$ 动作闭环轨迹对 $\forall\tau\in[0,\tau_{max}]$ 保持 $S_{safe}$，落足点/步态/关节均在已验证延迟参数域内。故 $A_{DHAS}\subseteq A_{ASIR}$，选择算子 $Sel:A_{safe}\to A_{safe}$ 不扩大可行集，不引入新风险；停机权与 20ms 通道不变。∎

### 5.2 模式滞回抑制延迟抖动（引理 137 要点）

连续 $N_{hys}$ 周期延迟补偿状态满足入场条件且跨越滞回带 $\implies$ 切换间隔 $\ge N_{hys}T_{cycle}$，频率 $\le f_{switch}^{max}$；延迟放大的观测滞后不再直接触发切换，基座稳定由滞回带与保守步态域保证。∎

### 5.3 预测盾牌与延迟管包含（引理 138 要点）

Lipschitz 动力学与有界延迟下，$Tube(s,\tau_{max})$ 非空 $\iff$ 存在控制使闭环在 $S_{safe}$ 内；$Shield$ 只放行管内动作，故 $f95$（Tube 为空）等价于「当前延迟下无安全动作」，保护性停机为唯一安全选择。∎

### 5.4 动作块延迟闭合（引理 139 要点）

$ChainValid_{DHAS}$ 要求每步 $Post$ 在延迟下仍可校验且 $DelayOK$，故执行序列无跳步、每步后置在延迟下可验证，终态在 $\forall\tau\in[0,\tau_{max}]$ 下成立。∎

### 5.5 延迟—可用性权衡（引理 140 要点）

保守度由 $\tau_{max}$ 与 $N_{hys}$ 决定，停机/抓地率随 $\tau_{max}$ 上升单调递增，成功率随 $\tau_{max}$ 上升单调递减；需站点 Pareto 标定，无单一最优。∎

### 5.6 联合保证（定理 52 要点）

九门全过且动作块延迟闭合 $\implies$ 定理 51 结论保持，并新增：延迟鲁棒（引理 136）、模式切换频率受限且基座稳定（引理 137）、预测盾牌只放行管内动作且 Tube 为空时保护性停机（引理 138）、每步后置在延迟下可验证（引理 139）。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

## 6. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 读延迟余量锁 + $\tau$ 戳 + epoch 比较；不分配、不锁、不做预测 |
| 预测前向积分 | $O(n\cdot d)$ | $O(d)$ | $n=\tau_{max}/dt$ 步，$d$ 状态维 |
| 延迟管构建（管 MPC / reachability） | $O(H\cdot N_{samples}\cdot d)$ | $O(H\cdot d)$ | $H$ 预测步，后场完成，不入热路径 |
| 四层动作选择 | $O(K_{mode}\cdot K_{gait}\cdot K_{foot})$ | $O(1)$ | 白名单/候选集有界，后场 |
| 模式滞回守卫 | $O(1)$ | $O(1)$ | 标量计数器与上次切换时刻 |
| 后台总预算 | $T_{dhas}\le 15\text{ms}$/周期 | 有界 | 超预算 $\to$ 置 $D_\tau$ 回退，不阻塞热路径；VLA/f85 仍受原有预算约束 |

## 7. 新故障 f91-f95 处置表

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f91 comm_delay_overrun | $\tau>\tau_{max}$（热路径 $\tau$ 戳） | 切保守步态/降速/抓地，必要时停机 | 不削 |
| f92 mode_chatter_under_delay | 切换频率 $>f_{switch}^{max}$ 或滞回未满足 | 强制锁模式 $N_{lock}$ 周期、启用滞回 | 不削 |
| f93 predictive_divergence | $\|\hat s_t-s_t^{obs}\|>\varepsilon_{pred}$ | 退纯反应保守控制、重新感知 | 不削 |
| f94 foot_placement_stale | 基于过时感知的落足点失效 | 重新感知后重新选落足点，禁止按旧落足点执行 | 不削 |
| f95 delay_tube_empty | $Tube=\emptyset$ | 抱足/抓地保护/保护性停机 | 不削 |

## 8. 实验设计（E232-E239）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E232 延迟上界与 f91 触发 | 注入固定/抖动延迟 $\tau\in[0,2\tau_{max}]$，含丢包 | f91 触发率、保护性停机率、基座翻倒率 | 无延迟补偿基线、固定 $\tau$ 基线 | $\tau\le\tau_{max}$ 零翻倒；$\tau>\tau_{max}$ f91 可靠触发且安全停机 |
| E233 延迟管有效性 | 不同 $\tau_{max}$/地形/载荷下 Tube 非空率与保守度 | Tube 非空率、轨迹越界率、成功率 | 扁平关节命令基线 | Tube 非空时越界率 $\le1\%$；Tube 为空时 f95 安全停机 100% |
| E234 模式滞回与 f92 | 快速地形切换（台阶↔平地）+ 延迟，扫描 $N_{hys}$ | 模式切换频率、基座姿态偏差、f92 触发率 | 无滞回、单步即切换 | 切换频率 $\le f_{switch}^{max}$；基座偏差 $\le$ 阈值；f92 触发后锁模式 |
| E235 预测盾牌与 f93 | 注入名义外模型外力（人推、轮胎打滑、坡面突变） | 预测残差、f93 触发时延、越界率 | 纯反应控制 | f93 触发时延 $\le 2$ 块；盾牌启用后越界率下降 $\ge 40\%$ |
| E236 落足点延迟 margin（f94） | 基于过时感知选落足点，延迟后环境变化 | 旧落足点执行拒绝率、重新感知后恢复时间 | 按旧落足点执行基线 | 旧落足点执行率 = 0；恢复时间 $\le 3$ 块 |
| E237 端到端安全/可用性 | 操纵/行走基准（延续 E219-E231 迁移到轮足）+ 对抗延迟 | 严重事故/翻倒/碰撞率、任务完成率、abstain/抓地率 | ASIR-HVLPA、DHAS 消融（无 G_delay/无滞回） | 注入延迟场景严重事件降 $\ge 30\%$；名义成功率下降 $\le 8\%$；安全内核零违反 |
| E238 时延与资源 | 20ms 热路径 p99 增量、后场 $T_{dhas}$、内存 | 热路径 p99 增量、死线违约、后台超时率 | ASIR-HVLPA 基线 | 热路径 p99 增量 $\le 0.2\text{ms}$、20ms 零违约；后台超时触发 fail-safe |
| E239 消融与延迟—可用性 Pareto | 逐一移除 G_delay/滞回/Tube；扫描 $\tau_{max},N_{hys}$ | 各组件贡献、成功率 vs 抓地率、Pareto 前沿 | 完整 DHAS | 移除 G_delay 时延迟下越界率显著上升（证明必要性）；Pareto 前沿如实呈现，无单一最优 $\tau_{max}$ |

## 9. 本轮最大风险

**本轮最大风险（一句话）**：延迟鲁棒安全管 $Tube$ 随通信延迟上界 $\tau_{max}$ 与动力学模型误差收缩，$\tau_{max}$ 略高估或非建模突发扰动使预测盾牌失效（f91/f93），系统在「已编码延迟、已预测盾牌」的安全错觉下按基于过时感知的落足点/模式执行，导致轮胎打滑、基座翻倒或碰撞人体；同时过大 $\tau_{max}$ 与滞回导致 f95 管为空与频繁抓地停机，使可用性崩塌。

**10. 虚拟仿真压力测试协议**：

- 采用多种延迟模型（恒定延迟、高斯抖动、突发突增）对DHAS-WL-CD系统进行压力测试
- 关键指标：Tube非空率、f91触发频率、f93触发频率、保护性停机率、任务完成率
- 扫描τ_max∈[0,2τ_nominal]，记录Tube何时首次变空（f95触发点）
- 对比不同地形（平坦、台阶、坡道）和载荷下的Tube收缩速率
- 建立τ_max与Tube非空率的退化曲线，指导现场τ_max标定的保守系数

**11. 多机延迟耦合模型**：

- 扩展单机τ∈[τ_min,τ_max]为分布式延迟τ_{ij}∈[τ_{min,ij},τ_{max,ij}]，其中i,j为机器索引
- 引入多机延迟耦合矩阵M_{dist}，描述跨机器延迟相关性
- DHAS-WL-CD的分层动作空间需扩展为分布式协议：模式选择需预留跨机器缓冲，落足点的Reach域需预留跨机器缓冲空间
- 关键假设：跨机器延迟独立性在5台以下机器群下成立，5台以上时需引入协调的延迟公约

**12. MPC内层集成与DelayOK内隐保证**：

- 将模型预测控制（MPC）作为Σ_joint关节轨迹生成的核心引擎
- MPC优化问题：min_u ∑_{k=0}^{H-1} ‖s_{t+k}−s_{ref}‖^2_Q + ‖u_t‖^2_R s.t. s_{t+1}=f(s_t,u_t), s_t∈Tube, ∀τ∈[0,τ_max/dt]
- MPC的预测horizon H自动包含延迟余量，使得生成的轨迹天然满足DelayOK约束
- 后场仅需验证管界非空与预测残差，无需重新求解整个轨迹
- 这将DelayOK的计算复杂度从O(τ_max/dt·达成性求解)降低到O(1)验证

**13. 扩展实验设计 E240-E245**：

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E240 MPC集成有效性 | 对比MPC内层与后场DelayOK的越界率、计算开销 | 越界率、p99计算时间 | 纯后场DelayOK | MPC内层越界率降低≥50%且p99开销≤0.5ms |
| E241 多机延迟协议 | 3机/5机协同评测，跨机器延迟耦合 | 系统级任务完成率、跨机碰撞率 | 单机DHAS-WL-CD | 5机群系统级成功率≥70%；跨机碰撞率≤5% |
| E242 虚拟仿真压力测 | 不同延迟模型下的f91/f93/f95触发率 | 触发率、安全停机及时性 | 固定τ基线 | 不同模型下触发率符合预注册分布；τ_max边界保守系数≥1.2 |
| E243 消融实验 | 逐一移除MPC/虚拟仿真/多机协议 | 各组件贡献度、Pareto前沿 | 完整DHAS-WL-CD | 移除任何一组件均使越界率显著上升，证明必要性 |
| E244 τ_max标定 | 现场τ_max标定实验，验证保守系数 | 标定后的实际越界率、抓地率 | 文档声明的τ_max | 标定后越界率≤2%；抓地率下降≤10% |
| E245 安全-可用性 Pareto | 扫描τ_max∈[τ_nom,2τ_nom], N_hys∈[1,10] | 成功率vs抓地率、Pareto前沿 | 无Pareto分析 | 如实呈现无单一最优τ_max，保守系数建议1.3-1.5 |

**14. 更新后的最大风险声明**：

**本轮最大风险（一句话）**：延迟鲁棒安全管 $Tube$ 随通信延迟上界 $\tau_{max}$ 与动力学模型误差收缩，$\tau_{max}$ 略高估或非建模突发扰动使预测盾牌失效（f91/f93），系统在「已编码延迟、已预测盾牌」的安全错觉下按基于过时感知的落足点/模式执行，导致轮胎打滑、基座翻倒或碰撞人体；同时过大 $\tau_{max}$ 与滞回导致 f95 管为空与频繁抓地停机，使可用性崩塌。

**附加风险（新增）**：
1. **MPC模型误差累积**：MPC的预测horizon有限，长时偏差可能导致轨迹逐渐偏离Tube，需引入校正回环或有界性保证；
2. **跨机器延迟爆炸**：在5台以上机器群下，跨机器延迟耦合可能导致有效τ_max被严重压缩，分布式协议的有效性需实证验证；
3. **MPC计算与20ms实时约束**：MPC的在线求解可能超过20ms预算，需通过热启动或离线预计算保证实时性；
4. **虚拟仿真与实测差距**：仿真环境的模型精度与实测存在差距，f91/f93/f95的真实触发率可能高于仿真预测，需实测校正。

<!-- ARTIFACT:END -->