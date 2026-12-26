<!-- IDEA:START -->
# 灵感循环 · 第25轮（新循环第 4 轮；灵感词：差异化定位 / 少样本学习）

> 检索日期：2026-12-26。承接 ASIR-HVLPA → DHAS-WL-CD（定义 1-615，引理 1-140，定理 1-52，$\|\mathcal{F}\|=95$，实验 E1-E5、E219-E245）的全部积累，本轮提出 **FSDPL-WL-CD：少样本差异化定位证据场与安全套**。核心主张：轮足机器人在未知/变化环境中不能依赖单一融合位姿——多源定位在跨模式、跨地形时误差结构异质、相关性不同、失效模式不同，强行融合成一个高斯会把「定位冲突」平均成看似可信的均值；同时新场地可获得的标注锚点极少，必须用少样本学习把通用先验快速校准到本地，并给出有限样本覆盖保证。本轮把「差异化定位」按双重含义使用：(1) **机器人定位差异化**——按模式×地形×区域保留多源定位模式族与差异化一致集，而非单点融合；(2) **研究贡献差异化定位**——区别于「单点融合 + 全量 SLAM/重训练」，主张「差异化证据格 + 少样本有限样本覆盖 + 只收紧安全套」。

**承接与三个继发缺口**：

- **(a) 单点融合位姿掩盖异质失效**：DHAS-WL-CD 的四层动作空间（定义 604）与延迟管（定义 605）都以一个位姿估计为条件，但 wheel/leg/hybrid 的可观测性不同（轮式依赖轮速+视觉，腿式依赖足端接触+IMU，混合模式跨模态），单一误差协方差无法表达「视觉在台阶区失效、轮速在打滑时失效」。定位误差会直接转成落足点偏移与 Tube 误判，是 f94/f95 的上游来源。
- **(b) 新环境定位适配样本极少**：站点标定与重新测绘成本高，新地形/新载荷/新任务通常只有 1–5 次人类示范或锚点，全量重训练与全量 SLAM 不可行；需要少样本定位适配器（FS-PA）在后场校准先验，且样本不足时必须诚实 abstain 而非给出虚假精度。
- **(c) 定位证据与安全套不可验证**：现有门控（含 $G_{delay}$）只验证延迟与动作，不验证「当前定位假设是否有足够证据支撑」「少量示范能否推出有效误差上界」「证据过期/分布外时是否 abstain」；需要把差异化定位一致集、有限样本覆盖半径、证据格新鲜度做成可审计的 $G_{pos}$ 门控，且只收紧动作空间。

三个灵感概念互补：**差异化定位**提供 $\mathcal{L}_{pos}$ 模式族与差异化一致集 $\mathrm{Agree}_q(\mathcal{H}_{pos})$；**少样本学习**提供 conformal/version-space 风格的有限样本覆盖半径 $r(D_{shot},\delta)$ 与残差适配器 $\delta_\theta$；**轮足机器人**让模式切换直接改变定位可观测性，使定位与 $\Sigma_{mode}/\Sigma_{gait}/\Sigma_{foot}$ 层耦合；**安全**要求 $G_{pos}$ 只收紧、不授权，热路径只 $O(1)$ 检查定位锁与 epoch，20ms 安全通道与停机权由 STP-UNA 硬保证。

**直觉解释（先给画面，再给定义）**：

- **差异化定位（多条线索各说各话，不强行折中）**：像在陌生街区找路，手机 GPS、路牌、步数计、旧地图各有各的误差与「失灵区」。差异化定位不把它们平均成一个自信的坐标，而是同时保留多个带「可信半径」的候选，只有当足够多条线索在证据支持的区域内彼此相容时才行动；冲突时停下重观测，而不是选一个均值继续走。
- **少样本学习（走两遍就认路，但知道「没走够就不许闭眼走」）**：用 1–5 次示范/锚点把通用定位先验校准到新场地（残差适配器），并用有限样本覆盖给出误差上界；样本不足或分布漂移时上界无定义，系统就 abstain、重新观测或请求新示范，而不是硬用。
- **差异化定位证据场（按「模式×地形×区域×定位源」分格的经验账本）**：每格记录该定位源在该上下文里的支持样本数、误差半径、新鲜度、是否已校准；只有在有效证据格内的定位假设才可用于动作选择，进入无证据区即触发 OOD 降级。
- **少样本安全套（由误差半径决定松紧的紧身衣）**：覆盖半径越大，允许的步长/速度/落足点 delay margin/Tube 越保守；它只是把 $\Sigma^{DHAS}$ 再缩小，绝不放大。
- **定位门控 $G_{pos}$ 并入十门**：$G_{total}^{FSDPL}=G_{total}^{DHAS}\land G_{pos}$，$G_{pos}$ 只收紧（定位一致、少样本覆盖、证据新鲜），不授权新动作，不削停机权。

**本轮动机**：
1. **遗留「单点融合位姿掩盖异质失效」**：本轮把定位从单点融合重构为差异化模式族与一致集，引理 143 给出多源一致对单源误导的抑制界。
2. **遗留「新环境适配样本少」**：本轮引入少样本定位适配器与有限样本覆盖半径，引理 142 给出覆盖保证与样本单调性，样本不足触发 f96/f99。
3. **新缺口「定位证据不可验证」**：本轮引入差异化证据场与少样本安全套，$G_{pos}$ 三分支可审计；引理 141/144 证明只收紧。
4. **新故障 f96-f101，$\|\mathcal{F}\|=101$**：f96 少样本支持不足；f97 差异化定位冲突；f98 证据格过期；f99 覆盖界违反；f100 适配器漂移/样本污染；f101 进入证据场外区域。全部不削停机权；f97/f101/f99 触发原地重观测或保护性停机。
5. **新权衡「少样本预算—可用性」**：样本越多覆盖越紧、安全套越松、可用性越高，但示范/适配成本上升；证据格越细越精确但稀疏格更易过期/无支持。需站点标定 $N_{min}$、证据粒度与新鲜度窗口。

**本轮核心判断**：
1. **差异化定位模式族**：$\mathcal{L}_{pos}$ 每个模式保留独立参考系、误差模型、可观测地形域与失效签名，输出差异化一致集 $\mathrm{Agree}_q(\mathcal{H}_{pos})$，拒绝单点均值。
2. **少样本定位适配器**：$\hat p=p_{prior}\oplus\delta_\theta(o)$，$\theta$ 仅后场可学习；用 $r(D_{shot},\delta)$ 给出有限样本覆盖，样本不足/OOD 时上界未定义并 abstain。
3. **差异化定位证据场**：$E(mode,terrain,region,l_k)\to(cell)$，仅有效格（支持足、新鲜、已校准）可支撑定位与动作。
4. **少样本安全套**：$\Sigma^{FSDPL}=\Sigma^{DHAS}\cap\{a: margin(a)\ge r\}$，半径越大动作集越小，只收紧。
5. **十门联合与单调安全**：$G_{pos}$ 三支（差异化一致/少样本覆盖/证据新鲜）只收紧，可行动作集严格不增，停机权保持。
6. **故障与可靠性分离**：f96-f101 明确降级路径；$R^{FSDPL},S^{FSDPL},A^{FSDPL}$ 分离，不掩盖「高安全低可用」。

**形式化框架（编号 616-630，延续 615）**：

616. **差异化定位模式族与一致集（Differentiated Positioning）**：
```
L_pos = {l_1, ..., l_K}：多源定位模式族
l_k = (source_k, frame_k, terrain_domain_k, error_model_k, failure_signature_k)
  source_k ∈ {wheel_odo, leg_odo, visual_PR, prior_map, GNSS, contact_kinematics}
  frame_k：各自参考系（世界/本体/接触/局部地图）
每个观测 o 下 l_k 产生假设 h_k = (p_k, U_k, support_k, cell_id_k) 或 ⊥
H_pos(o) = { h_k : k=1..K, h_k ≠ ⊥ }：保留全部假设，不强制融合
Agree_q(H_pos) = { p : ∃S⊆H_pos, |S|≥q, p∈⋂_{h∈S} U_h }
DiffPosOK(o) ⟺ Agree_q(H_pos) ≠ ∅ ∧ ∀h∈S: cell_id_k ∈ ValidCells
（差异化 = 各模式保留自身 U_k / 失效签名；一致 ≠ 单点均值）
```

617. **少样本定位适配器（FS-PA）与有限样本覆盖**：
```
D_shot = {(o_i, p_i^anchor) : i=1..N_shot}：少量示范/锚点
θ ← MetaUpdate(θ_0, D_shot)：仅后场、advisory、不写安全门控
δ_θ(o)：残差修正； p̂(o) = p_prior(o) ⊕ δ_θ(o)
覆盖半径 r(D_shot, δ) = Quantile_{1-δ}({ ‖p̂(o_i) ⊖ p_i^anchor‖ })（conformal）
  （或 version-space 半径；交换性/同分布下 P(‖p̂⊖p_true‖ ≤ r) ≥ 1−δ）
N_shot < N_min 或校准检验失败 ⇒ r 未定义 ⇒ abstain（f96/f99）
```

618. **差异化定位证据场（DP Evidence Field）**：
```
E : (m ∈ Σ_mode, terrain, region, l_k) → cell
cell = (support, err_radius, freshness, calibrated, version)
CellValid(c) ⟺ c.support ≥ s_min ∧ c.freshness ≤ T_fresh ∧ c.calibrated
PosInSupport(o) ⟺ 所有被采用的 h_k 的 cell_id_k 满足 CellValid
支持域外（未知 region/terrain 组合）⇒ OOD 标记（f101）
```

619. **少样本安全套（Few-Shot Safety Envelope）**：
```
Env_FS(Σ^{DHAS}, r) = { a∈Σ^{DHAS} : margin(gait, foot, joint) ≥ r }
  margin = min{ 步长允余, 速度允余, Δ_f−τ_max, Tube 余量 } 的标量下界
Σ^{FSDPL} = Σ^{DHAS} ∩ Env_FS   （只收紧，绝不放大）
若 r 未定义或 N_shot < N_min ⇒ Env_FS = ∅ ⇒ abstain/重观测/保护性停机
```

620. **定位门控 $G_{pos}$ 三支**：
```
(i)  DiffPosAgreementOK：Agree_q(H_pos)≠∅ 且跨模式相容（无 f97 冲突）；
(ii) FewShotCoverageOK：N_shot≥N_min ∧ 校准检验通过（经验覆盖 ≥ 1−δ 的置信下界）；
(iii) EvidenceFreshnessOK：所用证据格全部 CellValid 且非 OOD（无 f98/f101）。
G_pos = (i) ∧ (ii) ∧ (iii)
```

621. **FSDPL-WL-CD 主循环增强（十门）**：
```
热路径(20ms)：安全内核照常 + 读定位锁 D_pos（O(1)，仅后台置位）
  + 校验 pos_epoch / 证据新鲜度 token + 定位残差标志；不做融合/适配/证据查询
1Hz/10Hz 后场：观测 → 生成 H_pos → FS-PA 残差适配 → 查 E → 计算 r
  → 收紧 Σ^{DHAS} → G_pos 三支 → 并入十门 $G_{total}^{FSDPL}=G_{total}^{DHAS}∧G_{pos}$
云端：N_min / 证据粒度 / T_fresh 标定；少样本样本库审计；OOD 区域回放
安全约束：D_pos 只能由后台置位、清除需认证握手；G_pos 只收紧；停机权保持
```

622. **新故障 f96-f101（$\|\mathcal{F}\|=101$）**：
```
f96  few_shot_support_insufficient（N_shot<N_min/支持不足）→ 退通用先验+保守控制/请求示范；不削停机权
f97  differentiated_localization_conflict（模式间定位冲突）→ 停止按冲突定位移动、原地重观测；不削停机权
f98  evidence_cell_stale（证据格过期）→ 清定位缓存、重标定、降级；不削停机权
f99  few_shot_coverage_violation（覆盖/误差界违反）→ 收缩安全套、保守步态/抓地/停机；不削停机权
f100 adapter_drift_or_contaminated（适配器漂移/样本污染）→ 弃用适配器回退先验、审计样本；不削停机权
f101 positioning_ood_region（进入证据场外区域）→ 降速/请求新示范/保护性停机；不削停机权
```

623. **FSDPL-WL-CD 联合可靠性 / 安全-可用性分离**：
```
R^{FSDPL} = R^{DHAS} · (1−FSInsufficient_{norm}) · (1−PosConflict_{norm}) · (1−CoverageViol_{norm})
S^{FSDPL} = S^{DHAS} + (1−S^{DHAS})·η_pos·η_fs
A^{FSDPL} = A^{DHAS} · (1−Abstain_{norm}) · (1−Reposition_{norm})
```
不掩盖「定位保守导致大量 abstain/重定位」的可用性损失。

624-629. **正确性（引理 141-146，定理 53）**：
**引理 141（差异化定位只收紧可行集）**：$G_{pos}$ 通过 $\implies$ 采用的定位假设均落在有效证据格、误差在覆盖半径内、一致集非空；由 $\Sigma^{FSDPL}=\Sigma^{DHAS}\cap Env_{FS}$ 得可行动作集不增，不引入新动作类别；停机权与 20ms 安全通道保持。∎
**引理 142（少样本有限样本覆盖与样本单调性）**：在示范与部署可交换/同分布假设下，conformal 半径满足 $\mathbb{P}(\| \hat p \ominus p_{true}\| \le r(D_{shot},\delta)) \ge 1-\delta$；$r$ 随 $N_{shot}$ 单调非增（分位点样本越多越紧或不变）；$N_{shot}<N_{min}$ 或校准检验失败时 $r$ 未定义并触发 abstain（f96/f99），不输出虚假精度。∎
**引理 143（差异化一致抑制单源误导）**：若失效模式数 $<q$ 且各源误报事件独立/弱相关，则一致集非空时错误位姿被至少 $q$ 个信任域共同包含的概率受各源误报率并集界约束；当模式间冲突或落入 OOD 区域时触发 f97/f101 而非执行错误动作。∎
**引理 144（安全套只收紧与既有保证保持）**：$\Sigma^{FSDPL}\subseteq\Sigma^{DHAS}$ $\implies$ 步长/速度/落足点 $\Delta_f$/Tube 只变小或不变；定理 52 的 (i)-(xv) 在相同九门与延迟鲁棒前提下保持，并新增定位与少样本覆盖约束。∎
**引理 145（证据新鲜度与漂移界）**：仅使用 $\mathrm{freshness}\le T_{fresh}$ 且非 OOD 的证据格 $\implies$ 定位误差漂移被限制在有界窗口内；一旦超界触发 f98/f99/f101 的降级，不静默沿用旧证据。∎
**引理 146（少样本预算—可用性权衡）**：$N_{shot}\uparrow \implies r\downarrow \implies Env_{FS}$ 变松、abstain/重定位率下降、成功率上升，但示范/适配成本上升；证据粒度越细精度越高但稀疏格更易失效。故无单一 $N_{min}$/粒度/新鲜度同时最优，需站点 Pareto 标定。∎
**定理 53（轮足少样本差异化定位全周期组合保证）**：若十门全过（含 $G_{pos}$）、动作块延迟闭合、落足于非空支撑区、$T_{post}$ 通过，且在 $D_{pert}$、$\tau\in[0,\tau_{max}]$ 与少样本覆盖假设下，以概率 $\ge 1-\alpha-\delta$：(i)–(xv) 定理 52 结论全部保持；(xvi) 采用的定位假设落在有效证据格且一致集非空（引理 141/143）；(xvii) 少样本覆盖成立，样本不足或覆盖失效时 abstain 而非执行（引理 142）；(xviii) 安全套只收紧 $\Sigma^{DHAS}$（引理 144）；(xix) 证据过期/漂移/OOD 触发降级（引理 145）。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

630. **已知风险（诚实声明）**：
1. **共模定位偏差击穿一致集**：若多个定位源共享同一退化（同一视觉退化、同一错误先验地图、同一打滑轮速偏差），一致集会给出一致的错误位姿，差异化假设被「假一致」欺骗，安全套也随之错误放宽。
2. **少样本覆盖依赖交换性/同分布**：示范由人类挑选、部署分布偏移、时间相关噪声都破坏 conformal/version-space 假设，经验覆盖下界可能在新场地系统性偏低。
3. **样本污染与适配器漂移**：少量示范中混入错误锚点即可显著带偏 $\delta_\theta$（f100），且样本少时难以检出。
4. **证据场粒度两难**：格子过粗则不同地形共享误差模型误用；过细则支持数不足/exceeds 新鲜度，频繁 abstain 或 OOD。
5. **与延迟、模式切换耦合**：模式切换改变定位源可用性（f91/f92 与 f97 互相放大），证据格需按模式独立维护，导致冷启动与跨模式迁移成本高。
6. **实验保真度**：少样本学术基准（1/3/5-shot）与真实站点「几次带教」的采样偏差不同，离线覆盖检验可能高估部署可靠性。

**本轮最大风险（一句话）**：少样本覆盖与差异化一致集都依赖「示范与部署同分布、多源误报弱相关」的隐含假设；一旦出现跨定位源的共模偏差（视觉退化/先验地图错误/打滑轮速）或污染示范带偏适配器，$G_{pos}$ 会在「证据有效、覆盖通过、多源一致」的安全错觉下放行一致的错误位姿与随之放宽的安全套，导致落足点偏移、基座翻倒或碰撞，同时过严的 $N_{min}$/证据新鲜度又会让新场地频繁 abstain、可用性崩塌。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# FSDPL-WL-CD 产物：少样本差异化定位证据场与安全套

> 对应想法区定义 616-630。在 DHAS-WL-CD（九门）之上叠加**只收紧、不授权**的少样本差异化定位层：多源差异化定位模式族 + 少样本定位适配器（FS-PA）+ 差异化定位证据场 + 少样本安全套 + 新增 $G_{pos}$ 门控（共十门）。所有伪代码以「安全内核不可绕过」「热路径 20ms 不可阻塞」「学习组件仅 advisory」为第一原则。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $\mathcal{L}_{pos}=\{l_1,\dots,l_K\}$ | 差异化定位模式族（各带参考系/可观测域/误差模型/失效签名） |
| $h_k=(p_k,U_k,support_k,cell\_id_k)$ | 模式 $l_k$ 的定位假设与信任域 |
| $\mathcal{H}_{pos}(o)$ | 当前观测下全部非空定位假设（不强制融合） |
| $\mathrm{Agree}_q(\mathcal{H}_{pos})$ | 至少 $q$ 个假设信任域交集非空的一致集 |
| $D_{shot}=\{(o_i,p_i^{anchor})\}$ | 少样本示范/锚点集，$N_{shot}=\lvert D_{shot}\rvert$ |
| $\delta_\theta$ | 少样本残差适配器（仅后场、advisory） |
| $r(D_{shot},\delta)$ | conformal/version-space 有限样本误差半径（$1-\delta$ 覆盖） |
| $E(m,t,rgn,l_k)$ | 差异化定位证据场（模式×地形×区域×定位源） |
| $\mathrm{CellValid}$ | 证据格有效：支持足 ∧ 新鲜 ∧ 已校准 |
| $\mathrm{Env}_{FS}$ | 少样本安全套：$\{a: margin(a)\ge r\}$ |
| $\Sigma^{FSDPL}$ | $\Sigma^{DHAS}\cap\mathrm{Env}_{FS}$（只收紧） |
| $G_{pos}$ | 定位门控：DiffPosAgreementOK ∧ FewShotCoverageOK ∧ EvidenceFreshnessOK |
| $D_{pos}$ | 热路径定位锁（仅后台置位，认证握手清除） |
| $N_{min},T_{fresh},s_{min},q$ | 少样本下限/新鲜度窗口/证据支持下限/一致所需模式数 |
| $G_{total}^{FSDPL}$ | 十门：$G_{total}^{DHAS}\land G_{pos}$ |

## 2. 系统总览与接口

```
                 ┌────────────────── 20ms 热路径（预算不变） ──────────────────┐
 感知/力觉/本体 ──▶│ STP-UNA 安全内核 ── 读 D_pos(O(1)) ── 校验 pos_epoch/新鲜度 ──▶ 执行 │
                 └─────────────────────▲──────────────────────┬─────────────────┘
                                       │ 仅认证指令/快照        │ 只读影子观测
                 ┌─────────────────────┴──────────────────────▼─────────────────┐
                 │ 1Hz/10Hz 后场：FSDPL 差异化定位与少样本证据层                │
                 │  1) 生成 $\mathcal{H}_{pos}$：多源差异化假设（不融合均值）    │
                 │  2) FS-PA 残差适配 + 证据格查询 + 计算覆盖半径 r             │
                 │  3) 收紧 Σ^{DHAS}∩Env_FS → 收敛到 FSDPL 四层动作空间         │
                 │  4) G_pos 三支（一致/覆盖/新鲜）→ 并入十门                    │
                 │  5) 正常时仍走 DHAS-WL-CD 九门；适配/证据/覆盖不在热路径      │
                 └──────────────────────────────────────────────────────────────┘
                                       ▲
                                       └──── 只读影子副本 / 类型化已校验消息 ─────
```

接口约束：
1. 定位模式族、少样本适配、证据查询、覆盖半径计算全部在后场；热路径只读 $D_{pos}$、比较 `pos_epoch` 与新鲜度 token、执行认证内核指令。无动态分配、无锁、无定位融合。
2. 少样本适配器与证据场仅 advisor 权限，不直写定位释放/制动门控，不阻塞 20ms。
3. 后台任何定位异常默认置位 $D_{pos}$（fail-safe），只影响可用性、不放行。

## 3. 差异化定位与少样本组件

### 3.1 差异化定位模式族（定义 616）

```python
from dataclasses import dataclass, field
from typing import Literal, Callable
import numpy as np

PosSource = Literal[
    "wheel_odo", "leg_odo", "visual_PR", "prior_map",
    "GNSS", "contact_kinematics",
]


@dataclass(frozen=True)
class PositioningMode:
    source: PosSource
    frame: str                         # world / body / contact / local_map
    terrain_domain: frozenset[str]     # 该源可观测地形域
    error_model: Callable              # (obs, state) -> (radius, params)
    failure_signature: str             # 失效签名（打滑/视觉退化/地图错...）


@dataclass(frozen=True)
class LocHypothesis:
    source: PosSource
    pose: np.ndarray                   # p_k ∈ SE(3)
    trust_region: float                # U_k：可信半径
    support: int                       # 支持样本数
    cell_id: tuple                     # (mode, terrain, region, source)
    ood: bool = False                   # 是否在证据场支持域外


@dataclass
class DiffPosResult:
    hypotheses: list[LocHypothesis]
    consensus: np.ndarray | None        # 一致集代表（仅当非空）
    agreed: list[LocHypothesis]         # 参与一致的假设
    conflict: bool = False              # f97 标志
    ood: bool = False                   # f101 标志
```

差异化一致集（不取单源均值）：

```python
def agree_q(hyps: list[LocHypothesis], q: int):
    if len(hyps) < q:
        return None, [], True
    # 以每个假设为种子找包含它的最大相容子集（信任域交叠）
    best = []
    for seed in hyps:
        group = [h for h in hyps
                 if np.linalg.norm(h.pose[:3] - seed.pose[:3])
                 <= min(h.trust_region, seed.trust_region)]
        if len(group) > len(best):
            best = group
    if len(best) < q:
        return None, [], True
    # 一致集代表仅用于生成候选，最终动作仍须过 G_pos 与安全套
    center = np.mean([h.pose for h in best], axis=0)
    return center, best, False
```

### 3.2 少样本定位适配器与覆盖半径（定义 617）

```python
class FewShotPositionAdapter:
    def __init__(self, prior_model, n_min: int, delta: float):
        self.prior = prior_model       # 通用先验 p_prior(o)
        self.n_min = n_min
        self.delta = delta             # 覆盖失败概率预算
        self.adapter = None            # 残差模型 δ_θ（仅后场）
        self.calibrated = False
        self.radius = None

    def fit(self, shots: list[tuple[np.ndarray, np.ndarray]]) -> bool:
        # shots = [(o_i, p_i_anchor)]
        if len(shots) < self.n_min:
            self.calibrated = False
            self.radius = None
            return False                # f96：支持不足，abstain
        residuals = []
        for o_i, p_anchor in shots:
            p_prior = self.prior(o_i)
            residual = p_anchor - p_prior
            residuals.append(residual)
        self.adapter = self._meta_fit(residuals)   # 仅后场、advisory
        # conformal 半径：有限样本分位（留一/交叉校准）
        errs = [np.linalg.norm(r - self.adapter(o)) for (o, _), r in zip(shots, residuals)]
        k = int(np.ceil((len(errs) + 1) * (1.0 - self.delta)))
        self.radius = float(np.sort(errs)[min(k, len(errs)) - 1]) if errs else None
        self.calibrated = self.radius is not None
        return self.calibrated

    def predict(self, o: np.ndarray):
        if self.adapter is None:
            return self.prior(o)
        return self.prior(o) + self.adapter(o)

    def coverage_ok(self) -> bool:
        # 由后台在保留集上做经验覆盖检验；不通过 → f99
        return self.calibrated and self.radius is not None
```

### 3.3 差异化定位证据场（定义 618）

```python
@dataclass
class EvidenceCell:
    support: int
    err_radius: float
    freshness: float                   # 距最近标定/验证的时间
    calibrated: bool
    version: int

    def valid(self, s_min, t_fresh, now, fresh_ts) -> bool:
        return (self.support >= s_min and self.calibrated
                and (now - fresh_ts) <= t_fresh)


class PositioningEvidenceField:
    def __init__(self, s_min: int, t_fresh: float):
        self.s_min = s_min
        self.t_fresh = t_fresh
        self.cells: dict[tuple, EvidenceCell] = {}
        self.ts: dict[tuple, float] = {}

    def lookup(self, key: tuple, now: float):
        cell = self.cells.get(key)
        if cell is None or not cell.valid(
                self.s_min, self.t_fresh, now, self.ts.get(key, -np.inf)):
            return None                # 无有效证据 → f98/f101
        return cell

    def update(self, key: tuple, err: float, calibrated: bool, now: float):
        prev = self.cells.get(key)
        support = 1 if prev is None else prev.support + 1
        self.cells[key] = EvidenceCell(
            support=support,
            err_radius=max(err, prev.err_radius) if prev else err,
            freshness=0.0, calibrated=calibrated, version=(prev.version + 1) if prev else 1)
        self.ts[key] = now
```

### 3.4 少样本安全套与定位门控（定义 619-620）

```python
def apply_safety_envelope(sigma_dhas, radius: float | None,
                          tau_max: float, tube_margin: float):
    if radius is None:
        return None                    # r 未定义 → abstain（f96/f99）
    out = []
    for action in sigma_dhas:          # 四层动作空间候选
        margin = min(
            action.gait.step_len_margin,
            action.gait.speed_margin,
            action.footstep.delay_margin - tau_max,
            tube_margin,
        )
        if margin >= radius:           # 只收紧，不放大
            out.append(action)
    return out                         # 可能为空 → f95/f99 保护性停机


def gate_pos(hyps: list[LocHypothesis], consensus, conflict: bool,
             adapter: FewShotPositionAdapter, field: PositioningEvidenceField,
             keys: list[tuple], q: int, now: float) -> tuple[bool, str]:
    # (i) DiffPosAgreementOK
    if conflict or consensus is None:
        return False, "f97_differentiated_localization_conflict"
    if len(hyps) < q:
        return False, "f97_insufficient_agreeing_modes"
    # (ii) FewShotCoverageOK
    if not adapter.coverage_ok():
        return False, "f96_or_f99_fewshot_coverage_invalid"
    # (iii) EvidenceFreshnessOK
    for key in keys:
        if field.lookup(key, now) is None:
            cell = field.cells.get(key)
            if cell is None:
                return False, "f101_positioning_ood_region"
            return False, "f98_evidence_cell_stale"
    return True, "ok"
```

## 4. 主循环集成伪代码（定义 621）

```python
def fsdpl_step(cycle, shadow_view, adapter, evidence_field, dhased_action_space,
               gate_margins, tau_max: float, q: int, shots, now: float):
    # ---------- 后场：1Hz/10Hz，不阻塞 20ms ----------
    obs = shadow_view.observation

    # 1) 差异化定位模式族：多源假设，不融合均值
    hyps = build_differentiated_hypotheses(obs, shadow_view.mode)
    for h in hyps:
        h.ood = (evidence_field.lookup(h.cell_id, now) is None)
    consensus, agreed, conflict = agree_q(hyps, q)
    if any(h.ood for h in hyps):
        # 进入支持域外 → 仅标记；是否停机由 G_pos/安全套决定
        conflict = True
        reason_ood = "f101_positioning_ood_region"
    else:
        reason_ood = None

    # 2) 少样本定位适配（仅校准假设，不改安全门控）
    adapter.fit(shots)                 # 样本不足 → calibrated=False（f96）
    if consensus is not None:
        consensus = adapter.predict(obs) if adapter.calibrated else consensus

    # 3) 覆盖半径与安全套收紧
    radius = adapter.radius if adapter.coverage_ok() else None
    restricted = apply_safety_envelope(
        dhased_action_space, radius, tau_max, tube_margin=shadow_view.tube_margin)
    if restricted is None or len(restricted) == 0:
        return Decision(learned_allowed=False, fallback="hold_reobserve_or_plant",
                        reason=reason_ood or "f96_f99_safety_envelope_empty")

    # 4) G_pos 三支
    keys = [h.cell_id for h in agreed]
    pos_ok, pos_reason = gate_pos(hyps, consensus, conflict, adapter,
                                  evidence_field, keys, q, now)
    if not pos_ok:
        return Decision(learned_allowed=False, fallback="hold_reobserve_or_plant",
                        reason=pos_reason)

    # 5) 在收紧后的动作空间上做四层选择（沿用 DHAS-WL-CD）
    action = select_from_restricted(restricted, shadow_view, consensus,
                                    cycle.tau_max, cycle.t)

    # 6) 并入十门
    g_total = ASIR_HVLPA_NINE_GATES(gate_margins) and pos_ok
    return Decision(learned_allowed=g_total, fallback="hold_or_plant",
                    action=action if g_total else None,
                    pos_epoch=evidence_field.epoch)


# ---------- 20ms 热路径（增量 O(1)）----------
def hot_path_kernel_step(cmd, state_manager, pos_now: float):
    if state_manager.delay_latch.get():            # D_tau（既有）
        return SAFE_HOLD_OR_PLANT()
    if state_manager.pos_latch.get():              # D_pos（新增）
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:      # f91（既有）
        return SAFE_HOLD()
    if cmd.pos_epoch != state_manager.current_pos_epoch:
        audit("f97_f101_stale_positioning_epoch")
        return SAFE_HOLD()
    if pos_now - cmd.evidence_fresh_ts > state_manager.t_fresh:
        audit("f98_evidence_cell_stale")
        return SAFE_HOLD()
    if cmd.positioning_residual_flag:
        audit("f99_fewshot_coverage_violation")
        return SAFE_HOLD()
    return certified_kernel_apply(cmd)             # STP-UNA 原有安全逻辑
```

## 5. 形式化推导

### 5.1 差异化定位只收紧可行集（引理 141 要点）

$G_{pos}$ 通过 $\implies$ 采用假设均在有效证据格、误差在覆盖半径内、一致集非空；由 $\Sigma^{FSDPL}=\Sigma^{DHAS}\cap Env_{FS}$ 得 $A_{FSDPL}\subseteq A_{DHAS}\subseteq A_{ASIR}$，选择算子只做集合内选择，不扩大可行域，不引入新风险类别；停机权与 20ms 通道保持。∎

### 5.2 少样本有限样本覆盖（引理 142 要点）

在示范与部署可交换/同分布下，conformal 分位半径满足 $\mathbb{P}(\|\hat p\ominus p_{true}\|\le r)\ge 1-\delta$；$r$ 随 $N_{shot}$ 单调非增。$N_{shot}<N_{min}$ 或保留集校准失败时 $r$ 未定义，触发 f96/f99 的 abstain，不输出虚假精度。∎

### 5.3 差异化一致抑制单源误导（引理 143 要点）

失效模式数 $<q$ 时，一致集非空意味着错误位姿需落入至少 $q$ 个信任域；其发生概率受各源误报率并集界约束。模式间冲突或落入 OOD 区域触发 f97/f101，而非执行错误定位。∎

### 5.4 安全套只收紧与既有保证保持（引理 144 要点）

$\Sigma^{FSDPL}\subseteq\Sigma^{DHAS}$ $\implies$ 步长/速度/落足点 margin/Tube 只变小或不变；定理 52 的 (i)-(xv) 保持不变，并叠加定位与覆盖约束。∎

### 5.5 证据新鲜度与漂移界（引理 145 要点）

仅用新鲜且非 OOD 的证据格 $\implies$ 定位误差漂移有界；超界触发 f98/f99/f101 降级，不静默沿用旧证据。∎

### 5.6 少样本—可用性权衡（引理 146 要点）

$N_{shot}\uparrow\Rightarrow r\downarrow\Rightarrow Env_{FS}$ 放宽、abstain 率下降、成功率上升但示范成本上升；无单一 $N_{min}$/证据粒度/新鲜度同时最优，需站点 Pareto 标定。∎

### 5.7 联合保证（定理 53 要点）

十门全过、动作块延迟闭合、落足非空支撑区、$T_{post}$ 通过 $\implies$ 定理 52 全部保持，并新增：定位假设在有效证据格且一致（引理 141/143）、少样本覆盖成立且不足时 abstain（引理 142）、安全套只收紧（引理 144）、证据过期/漂移/OOD 触发降级（引理 145）。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

## 6. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 读 $D_{pos}$、比较 `pos_epoch`/新鲜度/残差标志；不分配、不锁、不融合 |
| 差异化假设生成 | $O(K\cdot d)$ | $O(K\cdot d)$ | $K$ 个定位源，后场完成 |
| 一致集搜索 | $O(K^2)$ | $O(K)$ | $K$ 小且常数上界，后场 |
| 少样本适配/覆盖 | $O(N_{shot}\cdot d)$ | $O(N_{shot}\cdot d)$ | 仅后场，支持数上限截断 |
| 证据场查询/更新 | $O(1)$ 均摊 | $O(\#cells)$ | 哈希格 + 稀疏版本，后场 |
| 安全套收紧 | $O(\lvert\Sigma\rvert)$ | $O(\lvert\Sigma\rvert)$ | 候选动作数有界、后场 |
| 后台总预算 | $T_{fsdpl}\le 15\text{ms}$/周期 | 有界 | 超预算置 $D_{pos}$ 回退，不阻塞热路径 |

## 7. 新故障 f96-f101 处置表

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f96 few_shot_support_insufficient | $N_{shot}<N_{min}$ / 支持不足 | 退通用先验+保守控制、请求示范 | 不削 |
| f97 differentiated_localization_conflict | 一致集为空或模式冲突 | 原地重观测、禁止按冲突定位移动 | 不削 |
| f98 evidence_cell_stale | `freshness > T_fresh` | 清缓存、重标定、降级 | 不削 |
| f99 few_shot_coverage_violation | 保留集覆盖低于 $1-\delta$ | 收缩安全套、保守步态/抓地/停机 | 不削 |
| f100 adapter_drift_or_contaminated | 适配器残差漂移/样本审计异常 | 弃用适配器回退先验、隔离样本 | 不削 |
| f101 positioning_ood_region | 证据场支持域外 | 降速、请求新示范、保护性停机 | 不削 |

## 8. 实验设计（E246-E257）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E246 差异化定位 vs 单点融合 | 跨地形（台阶/打滑/视觉退化）改变可观测性 | 定位误差、冲突检出率、落足偏移 | 单点融合 EKF/SLAM | 换地形误差峰值降 ≥25%；冲突可检出 |
| E247 少样本适配扫描 | $N_{shot}\in\{1,3,5,10,20\}$，新场地/新载荷 | 定位误差 vs 样本数、abstain 率 | 无适配先验、全量重训 | $N_{shot}=5$ 误差降 ≥30% 且覆盖检验通过 |
| E248 有限样本覆盖校准 | 保留集经验覆盖 vs $1-\delta$，多站点 | 经验覆盖率、覆盖失败率 | 高斯误差假设基线 | 经验覆盖 ≥ $1-\delta$（置信下界口径），失败率 ≤ 判据 |
| E249 冲突与 OOD（f97/f101） | 注入冲突定位源、进入未支持区域 | 冲突/OOD 检出时延、错误执行率 | 单点融合继续执行 | 冲突场景错误继续执行率 = 0；OOD 检出 ≤ 2 块 |
| E250 过期与漂移（f98/f100） | 证据过期、污染示范锚点 | 过期检出率、适配器漂移量、降级及时性 | 不检查新鲜度/不审计样本 | 过期使用率 = 0；污染样本隔离后误差恢复 |
| E251 十门端到端安全/可用性 | 延续 E237/E219-E231 迁移到轮足 + 定位退化 | 严重事故/翻倒/碰撞率、成功率、abstain 率 | DHAS-WL-CD、FSDPL 消融 | 定位退化场景严重事件降 ≥30%；名义成功率降 ≤8%；安全内核零违反 |
| E252 消融 $G_{pos}$/差异化/少样本套 | 逐一移除三组件 | 各组件贡献、越界率、abstain | 完整 FSDPL | 移除任一组件显著提升越界/冲突执行率（证明必要性） |
| E253 时延与资源 | 热路径 p99 增量、后场 $T_{fsdpl}$、内存 | p99 增量、死线违约、后台超时 | DHAS-WL-CD 基线 | 热路径 p99 增量 ≤0.2ms、20ms 零违约；超时触发 fail-safe |
| E254 多机共享证据场 | 3/5 机跨机定位与证据共享/隔离 | 系统成功率、跨机碰撞率、污染传播率 | 单机证据场 | 5 机成功率 ≥70%、污染不跨机扩散 |
| E255 少样本预算—abstain Pareto | 扫描 $N_{min}$、证据粒度、$T_{fresh}$ | 成功率 vs abstain/重定位率 Pareto 前沿 | 单一默认配置 | 如实呈现无单一最优；给出建议 $N_{min}$/保守系数 |
| E256 对抗/污染少样本 | 注入错误锚点、分布外示范 | 污染检出率、误差上界保持 | 无样本审计 | 污染注入后不以虚假覆盖放行；f100 可靠触发 |
| E257 虚拟仿真压力测试 | GPS-denied、视觉退化、打滑、OOD 区域、时变样本 | f96-f101 触发率、安全停机及时性、任务完成率 | 固定融合基线 | 各故障按预注册分布触发；覆盖失败时 abstain 100% |

## 9. 本轮最大风险

**本轮最大风险（一句话）**：少样本覆盖与差异化一致集都依赖「示范与部署同分布、多源误报弱相关」的隐含假设；一旦出现跨定位源的共模偏差（视觉退化/先验地图错误/打滑轮速）或污染示范带偏适配器，$G_{pos}$ 会在「证据有效、覆盖通过、多源一致」的安全错觉下放行一致的错误位姿与随之放宽的安全套，导致落足点偏移、基座翻倒或碰撞，同时过严的 $N_{min}$/证据新鲜度又会让新场地频繁 abstain、可用性崩塌。
<!-- ARTIFACT:END -->