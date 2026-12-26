<!-- IDEA:START -->
# 灵感循环 · 第25轮（灵感词：语义分割 / 真实世界泛化；承接 DHAS-WL-CD）

> 检索日期：2026-12-26。承接 FWK-HE-OV-FTC-PA → HVLPA → ASIR-HVLPA → DHAS-WL-CD（定义 1-615，引理 1-140，定理 1-52，$\|\mathcal{F}\|=95$，实验 E1-E5 与 E219-E245）的全部积累，本轮提出 **SCGS-WL：语义保形—真实世界泛化安全壳（Semantic Conformal Generalization Shell for Wheel-Legged robots）**。核心主张：此前所有安全论证都隐含「语义观测正确」这一未言明前提——DHAS 的四层动作空间依赖地形/支撑/障碍语义，ASIR 的运行时免疫与 DHAS 的延迟管依赖「落足点语义为真」，但语义分割是学习模块，在真实世界分布偏移、开放类物体、边界模糊、光照/天气/传感器退化下会**高置信地错**。把原始语义掩码直接当作安全真值，等于把「语义错误」注入不可绕过的安全内核。仍存在三个继发缺口：(a) **语义标签到安全集的映射未经校验**——可通行/支撑/障碍/人体/未知类的语义→安全映射 $\sigma$ 是人工策略，标签错或边界漏标会直接变成落足越界/碰撞；(b) **缺少分布无关的语义误接受率上界**——softmax 置信度不是覆盖率保证，模型在分布外常过度自信，无校准集/保形证书约束「接受为安全」的错误率；(c) **真实世界泛化漂移无看门狗**——部署分布 $P_{real}$ 偏离校准分布 $P_{cal}$ 时证书静默失效，在线自适应（TTA）还可能污染安全语义，且热路径没有语义证书过期/失效的 fail-safe 锁。两个灵感词互补：**语义分割**把场景分解为原子语义区域（连通段/超像素/候选接触区）与边界，提供「哪里能走、哪里能踩、哪里是障碍/人体/未知」的候选解释；**真实世界泛化**要求这种解释带有分布偏移下的可审计性、可失效性与跨域安全裕度，而非训练集上的静态精度。全部推理/分割/保形校准/自适应组件仅 advisor 权限且留在后场；20ms 安全通道与停机权由 STP-UNA 硬保证；语义证书、裕度场、漂移看门狗只收紧，不授权新动作、不削停机权。

**直觉解释（先给画面，再给定义）**：

- **语义分割不是安全真值，只是一张会出错的地图**：想象给房间地面贴满彩色贴纸（可走/障碍/支撑/人体/未知）。贴纸本身很自信，但可能把透明玻璃门贴成「可走」、把灰色地毯贴成「障碍」、把反光水渍贴成「支撑」。如果机器人把贴纸当法律条文，一步踏空或撞人后，安全内核再快也来不及。本轮先不信任贴纸，而是要求每张贴纸带上「证书」并给边界涂一圈「不可踩」的缓冲带。

- **保形语义证书（给答案附一个带覆盖率保证的候选集合）**：像统计里的置信区间——不是只给一个标签，而是给出「真实标签有 $1-\alpha$ 概率落在这个集合里」的标签集合 $C_\alpha(\omega)$。安全接受规则极其保守：只有当整个集合都落在安全类里才接受；只要集合里出现障碍、人体或未知，就按不安全处理。证书在**连通区域级**而不是逐像素级校准，避免空间相关性把覆盖率变成幻觉；再用风险控制（CRC）直接约束「被接受区域中真实不安全的期望比例 $\le\alpha_{sem}$」。

- **语义安全裕度场与腐蚀安全集（给每个危险/不确定语义块涂边界）**：把不可信、障碍、未知、过期/OOD 的区域并成 $U_t^{sem}$，按机器人接触半径、校准得到的边界误差上界、时间过期项向外腐蚀出缓冲带 $\rho_{sem}$，剩余内部才是 $S_t^{sem}=\{M_{sem}\ge0\}$。落足点/轮印/关节扫掠体必须完全落在 $S_t^{sem}$ 内——像给地图上每个危险色块描一圈按「边界误差+机器人半径」加宽的禁踩带。

- **语义—几何—力觉三证一致（三把锁，任一喊危险就按危险）**：深度/LiDAR 几何证、足端力/IMU 接触证、语义证书是三把独立锁。语义说安全而几何/力觉说不安全，按不安全并报 f98；语义说不安全而几何说安全，仍按不安全（单向保守）。安全集取三者不可信区域的并集 $U_t=U_t^{sem}\cup U_t^{geom}\cup U_t^{force}\cup U_t^{unknown}$——任何单证出错只能减少可行动作，不能授权。

- **真实世界泛化看门狗（护照与签证有效期）**：部署分布与校准分布的距离 $d_t$ 有预算 $\rho_{gen}$，校准证书有有效期 $\Delta_{sem}$，开放集 OOD 有警报。像护照过期/签证超期就立即禁止入境：$d_t>\rho_{gen}$、校准过期、OOD 出现、影子审计误接受率超限，则语义证书全量作废、置 fail-safe 锁 $D_{sem}$，降级到几何保底的保守移动或保护性停机。语义推理、保形校准、在线自适应永远在后场、永远改不了安全映射 $\sigma$ 与热路径权限。

- **语义约束的四层动作空间 + 只收紧的 $G_{sem}$**：在 DHAS 的「模式/步态/落足点/关节」四层上逐层加语义证书与裕度约束——wheel 只在地面语义证书通过且平坦/硬质时可用，leg 用于楼梯/碎石，gait 受 $M_{sem}$ 限制，落足点必须在 $S_t^{sem}$，关节扫掠体不得越出语义安全区。新增 $G_{sem}$ 四支并入原有九门，形成十门联合；$G_{sem}$ 只收紧可行集，停车权仍在 STP-UNA。

**严谨定义（编号 616-630，延续 615）**：

616. **语义场与原子区域安全映射**：
```
I_t ∈ R^{H×W×3}：当前图像；M_sem: I_t → L_t ∈ [0,1]^{H×W×|C|}
ŷ_t(x)=argmax_c L_t(x,c)
类别空间 C = C_safe ⊔ C_obstacle ⊔ C_support ⊔ C_human ⊔ C_unknown
原子区域 Ω_t = {ω_1,…,ω_K}：超像素/连通段/候选接触区（不按像素做独立假设）
每 ω 附带 (ŷ_t(ω), p_t(ω), boundary_unc_t(ω), ts_t(ω))
人工安全映射 σ: C → (traversable, support_ok, risk_level)；未知类默认并入不安全
语义→安全集：Safe(ω) ⟺ σ(ŷ_t(ω)).traversable ∧ support_ok=1 ∧ risk_level≤r_max
原始像素标签/掩码不得直接进入安全内核；内核只读已认证的语义快照
```

617. **保形语义证书（区域级覆盖 + 风险控制）**：
```
校准集 D_cal={(I_i, Y_i)}_{i=1}^n ~ P_cal（连通区域级真值标注）
非一致性分数 s(ω,c)=1-p_t(ω,c)（或边界感知分数 s_b=s+λ_b·boundary_unc）
分数 $\hat q_{1-\alpha}$=第 ⌈(n+1)(1-α)⌉ 个顺序统计量（Conformal 分位数）
C_α(ω)={c∈C: s(ω,c) ≤ \hat q_{1-\alpha}}
SemCert_α(ω)=1 ⟺ C_α(ω)⊆C_safe ∧ |C_α(ω)|≤K_cert
覆盖保证（可交换性下）：P(Y_true(ω)∈C_α(ω)) ≥ 1-α
风险控制版：损失 L(ω)=1[SemCert_α(ω)=1 ∧ Y_true(ω)∉C_safe]
CRC 校准 λ̂ 使 E_{P_cal}[L(ω)] ≤ α_sem（直接约束「误接受为安全」的期望比例）
注意：像素级交换性不成立（空间相关），故证书在 Ω_t 区域级/图像级做
非交换部署下上述保证不自动成立，必须由定义 619 的漂移看门狗显式失效处理
```

618. **语义安全裕度场与腐蚀安全集**：
```
U_t^{sem} = {x: SemCert_α(ω_x)=0} ∪ {x: ŷ_t(x)∉C_safe} ∪ {x: cert stale ∨ OOD}
e_b：边界误差上界分位数（由校准集与边界不确定性图给出）
r_robot：轮/足接触半径（按模式 m 取值，轮式取轮印半宽，腿式取落足圆盘半径）
ρ_sem(x) = r_robot(m) + e_b + ρ_cal + ρ_time·(t - ts_t(x))
M_sem(x) = dist(x, ∂U_t^{sem}) - ρ_sem(x)      （符号距离，安全侧为正）
S_t^{sem} = {x: M_sem(x) ≥ 0}
动作 a 的接触/扫掠区域 K(a) 合法要求：K(a)⊆S_t^{sem} ∧ 支撑多边形与验证支撑区交非空
```

619. **真实世界泛化域、漂移预算与泛化差距**：
```
P_train, P_cal, P_real；不确定集 U_{ρ}(P_cal)={P: D(P‖P_cal)≤ρ_gen}
语义泛化差距：Γ_sem(ρ_gen)=sup_{P∈U_ρ}(R_P(M_sem)-R_cal(M_sem))
shift 统计量：d_t = D̂(φ(I_t), φ(I_cal))（特征 MMD/能量分数/OOD 分数）
GenDomainOK_t ⟺ d_t ≤ ρ_gen(t) ∧ CalibFresh(t) ∧ no_open_set_alarm(t)
失效触发：d_t>ρ_gen(t) → f99；CalibFresh=0 → 证书全量失效；未知类 → f97
在线自适应（ACI/TTA）只允许在预算内调 α_t / 归一化统计量，
不得修改 σ、C_safe、ρ_sem 或任何安全门，不得直写热路径
泛化差距报告：R_real ≤ R_cal + Γ_sem(ρ_gen) + α_sem（仅在上述假设成立时）
```

620. **语义—几何—力觉三证一致性**：
```
GeomCert_t：深度/LiDAR/占据栅格/坡度/粗糙度给出的几何安全区 S_t^{geom}
ForceCert_t：足端力/接触/IMU/滑移/倾角给出的力觉安全区 S_t^{force}
三证不可信并集：U_t = U_t^{sem} ∪ U_t^{geom} ∪ U_t^{force} ∪ U_t^{unknown}
TriConsistencyOK(a) ⟺ K(a)∩U_t=∅ ∧ 无未处置的三证冲突
冲突规则：语义安全 ∧ (几何不安全 ∨ 力觉不安全) → 按不安全，报 f98，拒绝 a
反向规则：语义不安全 ∧ 几何安全 → 仍按不安全（单向保守）
三证同时说安全但共同失效（共同原因）不在本规则的单证保证内（诚实风险）
```

621. **语义约束的 SCGS 动作空间**：
```
A_t^{SCGS} = { a=(m,g,f,ξ) ∈ A_t^{DHAS} :
  (m=wheel) ⇒ 轮下区域语义证书通过 ∧ 地面类∈C_wheel_safe ∧ 坡度/粗糙度证书通过
  g ∈ Param_mode(m) 且 step_len/swing_h/step_freq 受 M_sem 与支撑半径置信约束
  f ∈ S_t^{sem} ∧ K_foot(f)⊆S_t^{sem} ∧ 支撑多边形顶点均在 S_t^{sem} 内
  Sweep(ξ)⊆S_t^{sem} ∧ Tube(f,τ_max) 与 S_t^{sem} 交集非空
  ∧ DelayOK(a,τ_max) ∧ SemCert_α(region(a)) ∧ GenDomainOK }
语义选择算子 Sel^{SCGS}: A_t^{DHAS}→A_t^{SCGS} 只做过滤，不做生成式扩权
```

622. **语义门控 $G_{sem}$ 四支与十门联合**：
```
(i)   SemCertOK：动作涉及的全部原子区域有 C_α(ω)⊆C_safe 且非空证书
(ii)  MarginOK：K(a)⊆S_t^{sem} 且 M_sem(x)≥0（含时间过期项）
(iii) GenDomainOK：d_t≤ρ_gen(t) ∧ CalibFresh ∧ 无 OOD 警报
(iv)  TriConsistencyOK：K(a)∩U_t=∅ ∧ 无未处置冲突
G_sem = (i) ∧ (ii) ∧ (iii) ∧ (iv)
G_total^{SCGS} = G_kernel(STP-UNA) ∧ G_joint^vis ∧ G_cal ∧ G_ov ∧ G_ftc
                 ∧ G_fwk ∧ G_vla ∧ G_ad ∧ G_delay ∧ G_sem      （十门）
G_sem 只收紧、不授权新动作、不削停机权；任一支失败 → 过滤/冻结/降级，不覆写内核
```

623. **语义快照、时效锁 $D_{sem}$ 与热路径**：
```
只读语义快照 Snap_sem = (cert_bitset, margin_id, shift_state, calib_epoch, ts, checksum)
热路径 O(1)：读 D_sem 锁 + 检查 ts 新鲜度 (t-ts≤Δ_sem) + token/epoch 匹配
              + cert_bitset 对应位为 1 + G_sem 快照位为 1；全不做分割/证书计算
D_sem：语义失效锁，仅后台可置位（fail-safe），清除需认证握手；默认置位优先
语义推理、保形校准、裕度场构建、OOD/TTA 全在后场；永不阻塞 20ms 热路径
快照过期/校验和失败 → 置 D_sem → SAFE_HOLD_OR_PLANT；不直写释放/制动门控
```

624. **运行期语义影子审计与泛化看门狗**：
```
影子信号（只读）：轮/足里程计、接触力、IMU、深度几何、碰撞检测、任务结果
审计内容：① 语义标签 vs 几何/接触一致性混淆矩阵
          ② 开放集未知区域发现与 OOD 聚类
          ③ 落足/车轮支撑成功、滑移率、碰撞作为「语义安全类误接受率」在线代理
审计只能降低信任：置 D_sem / 收紧 α / 增大 ρ_sem / 触发 f97/f99
审计不得直接授权、不得修改 σ、不得清除 D_sem、不得改写安全类集合
TTA/在线适应：只读影子域、参数变化 ≤δ_θ、不得改安全映射与证书校准集版本；
              版本化审计通过后才允许进入下一轮后场快照
```

625. **SCGS-WL 主循环集成**：
```
后场（1Hz/10Hz）：
  1) 语义分割 M_sem → Ω_t 区域标签/分数/边界不确定性
  2) 区域级保形证书 C_α(Ω_t) + CRC 阈值 λ̂
  3) 语义安全裕度场 M_sem → S_t^{sem}
  4) 漂移/OOD 看门狗 → GenDomainOK；影子审计 → 信任度
  5) 三证合并 U_t = U_sem ∪ U_geom ∪ U_force ∪ U_unknown
  6) 在 DHAS 四层动作空间中过滤得 A_t^{SCGS}；计算 G_sem 四支
  7) 发布只读 Snap_sem + D_sem 状态；失败/超时/过期 → 置 D_sem
云端：校准集与标注协议、保形阈值/CRC 审计、σ 版本化、跨域泛化基准、现场 α/ρ_gen 标定
热路径（20ms）：STP-UNA 原内核 + 检查 D_τ / D_sem / 快照时效/token + 认证指令
```

626. **新故障 f96-f100（$\|\mathcal{F}\|=100$）**：
```
f96 semantic_boundary_leak：边界像素/区域误标为安全，或边界误差超界 → 扩张不安全区、拒绝落足/降速、重分割；不削停机权
f97 ood_overconfidence：开放类/透明/反光/软地/新光照下高置信错标 → 视为未知不安全、几何保底、上报；不削停机权
f98 semantic_geo_force_conflict：语义/几何/力觉三证不一致 → 并集不安全、拒绝动作、复检；不削停机权
f99 generalization_drift：域偏移超预算/校准过期/影子审计误接受率超限 → 语义证书全量失效、降级几何保守控制或停机；不削停机权
f100 semantic_margin_exhausted：S_t^{sem} 为空或证书化动作集为空 → 抱足/抓地/保护性停机；不削停机权
```

627. **SCGS-WL 联合可靠性 / 安全 / 可用性与泛化分离**：
```
R^{SCGS}=R^{DHAS}·(1−BoundaryLeak_norm)·(1−OODOverconf_norm)·(1−GenDrift_norm)
S^{SCGS}=S^{DHAS}+(1−S^{DHAS})·η_sem·η_margin·η_tri·η_gen
A^{SCGS}=A^{DHAS}·(1−Abstain_norm)·(1−StaleSem_norm)
R_real ≤ R_cal + Γ_sem(ρ_gen) + α_sem（条件于定义 617/619 假设）
不把安全、可用性与泛化差距混成一个乘积，也不以高安全掩盖弃权/停机崩塌
```

628. **正确性（引理 141-146，定理 53）**：
- **引理 141（语义门只收紧可行集）**：$G_{sem}$ 通过 ⇒ 动作接触/扫掠区 $K(a)\subseteq S_t^{sem}$、涉及区域证书 $C_\alpha\subseteq C_{safe}$、三证无冲突且域未漂移；故 $A_t^{SCGS}\subseteq A_t^{DHAS}$，选择算子不扩大可行集、不引入新风险类别；停机权与 20ms 通道保持。∎
- **引理 142（保形语义误接受率）**：在区域级可交换性下 $P(Y_{true}\in C_\alpha(\omega))\ge1-\alpha$；保守接受规则 $C_\alpha\subseteq C_{safe}$ ⇒ $P(\text{接受}\land Y_{true}\notin C_{safe})\le\alpha$；CRC 版本给出期望被接受的不安全面积比例 $\le\alpha_{sem}$；证书过期或域漂移时由引理 145 使其失效。∎（假设：校准与部署可交换、标签映射 $σ$ 固定、区域级非一致性分数有效。）
- **引理 143（语义裕度防边界泄漏）**：若真实边界误差 $\le e_b$ 且 $\rho_{sem}\ge r_{robot}+e_b+\rho_{cal}+\rho_{time}\Delta_{sem}$，则被接受的接触区 $K(a)\subseteq S_t^{sem}$ 不含真实不安全像素，边界泄漏 f96 不会进入落足/轮印；若实际误差超过 $e_b$，腐蚀与不确定性扩张仍会拒绝边界邻域并上报 f96（但 $e_b$ 标定失效时无绝对保证）。∎
- **引理 144（三证一致的保守性）**：冲突时按并集 $U_t$ 处理 ⇒ 被接受动作的安全集是各单证安全集的交集，任一单证报不安全即拒绝；因此单证（如语义）高置信错误不能单独授权动作（前提：另一证未共同失效）。∎
- **引理 145（泛化漂移看门狗）**：在漂移统计量有效、预算 $\rho_{gen}$ 覆盖目标泛化差距且校准未过期时，$\Gamma_{sem}(\rho_{gen})$ 有限；$d_t>\rho_{gen}$ 或校验证书过期 ⇒ 证书全量失效并触发 f99、置 $D_{sem}$，故系统不会在已检测域外继续使用仍认证的语义安全集；未检测到的对抗性/长尾漂移仍可绕过（见风险 2）。∎
- **引理 146（语义约束的可用性单调与 Pareto）**：$\alpha\downarrow$、$\rho_{sem}\uparrow$、$\rho_{gen}\downarrow$、$e_b$ 上界收紧 ⇒ $S_t^{sem}$ 与 $C_\alpha$ 单调收缩 ⇒ $A_t^{SCGS}$ 不增、弃权/抓地率不减、任务成功率不增；不存在同时最大化安全与可用性的单一工作点，需现场 Pareto 标定（$\alpha_{sem},\rho_{gen},\rho_{sem}$ 的保守系数）。∎
- **定理 53（SCGS-WL 语义保形—泛化全周期组合保证）**：若十门全过（含 $G_{sem}$）、DHAS 动作块延迟闭合、语义证书非空且未过期、裕度 $M_{sem}\ge0$、三证一致、$d_t\le\rho_{gen}$、校准新鲜，则在定义 617/619 假设与 $D_{pert},\tau\in[0,\tau_{max}]$ 下，以概率 $\ge1-\alpha_{sem}$：(i)–(xv) 定理 52 结论全部保持；并新增 (xvi) 被接受动作涉及区域具备区域级保形语义证书，误接受率上界 $\alpha_{sem}$；(xvii) 边界误差在 $e_b$ 界内时无语义边界泄漏进入接触区（引理 143）；(xviii) OOD、三证冲突、漂移只收缩安全集并触发保守回退，绝不授权新动作（引理 141/144/145）；(xix) 语义推理/在线适应永不进入热路径、永不可改 $σ$/门控/停机权；(xx) 事故率上界为各独立闭环有界故障率之和再加 $\alpha_{sem}$；STP-UNA 停机权保持。∎

629. **复杂度与资源预算**：
```
热路径新增：O(1)/O(1)，只读 D_sem、快照 ts/token/epoch、查 cert_bitset 位与 G_sem 位
后场分割：O(H·W·|C|)（共享骨干，按预算裁剪/量化并审计边界误差）
区域保形证书：O(|Ω_t|·|C| + n log n)（校准分位数离线，在线查表）
语义安全裕度场：O(H·W) 距离变换 + 形态学腐蚀 O(H·W)
三证合并：O(H·W) 栅格并集；OOD/漂移：O(d_feat)
语义快照：位图压缩 + checksum；后台预算 T_dhas+T_sem ≤ 80ms/10Hz 周期（或 ≤900ms/1Hz），
          超预算 → 置 D_sem fail-safe 回退，永不阻塞热路径；热路径 p99 增量 ≤0.1ms
```

630. **实验设计（E246-E253，详见产物区）**：保形覆盖率/误接受率（E246）、边界泄漏 f96（E247）、OOD 过置信 f97（E248）、三证一致 f98（E249）、真实世界泛化漂移 f99（E250）、语义约束动作空间安全/可用性（E251）、热路径/资源/TTA 隔离（E252）、消融与安全-可用性 Pareto（E253）。

**本轮最大风险（一句话）**：语义保形证书依赖可交换性、有界边界误差与人工语义→安全映射 $σ$，真实世界长尾与分布漂移（透明/反光/软地/新光照/新物体）可让高置信错标通过证书并与几何/力觉形成相关失效（f96/f97/f99 逃逸），使系统在「已认证语义、已保形」的安全错觉下把不可通行区域判为可通行，导致落足/轮印越界、碰撞人体或基座翻倒；同时过度腐蚀与域收缩会带来大量弃权/抓地停机，令可用性崩塌。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SCGS-WL 产物：语义保形—真实世界泛化安全壳（Semantic Conformal Generalization Shell for Wheel-Legged robots）

> 对应想法区定义 616-630。在 DHAS-WL-CD 九门安全 substrate 之上叠加**只收紧、不授权**的语义保形安全层：区域级保形语义证书 + 语义安全裕度场/腐蚀安全集 + 语义—几何—力觉三证一致性 + 真实世界泛化漂移看门狗 + 新增 $G_{sem}$ 门控（十门联合）。所有伪代码以「安全内核不可绕过」「热路径 20ms 不可阻塞」「语义推理永不在热路径」为第一原则。

## 1. 符号与数据结构增量

| 符号 | 含义 |
|---|---|
| $I_t\in\mathbb{R}^{H\times W\times 3}$ | 当前图像（语义分割输入） |
| $\mathcal{C}=\mathcal{C}_{safe}\sqcup\mathcal{C}_{obstacle}\sqcup\mathcal{C}_{support}\sqcup\mathcal{C}_{human}\sqcup\mathcal{C}_{unknown}$ | 语义类别空间 |
| $\Omega_t=\{\omega_1,\dots,\omega_K\}$ | 原子语义区域（超像素/连通段/候选接触区） |
| $\sigma:\mathcal{C}\to(\mathrm{traversable},\mathrm{support\_ok},\mathrm{risk\_level})$ | 人工安全映射（版本化、审计、不可被学习组件修改） |
| $C_\alpha(\omega)$ | 区域级保形预测集：$\{c: s(\omega,c)\le\hat q_{1-\alpha}\}$ |
| $\mathrm{SemCert}_\alpha(\omega)$ | 语义证书：$C_\alpha(\omega)\subseteq\mathcal{C}_{safe}\land|C_\alpha(\omega)|\le K_{cert}$ |
| $\alpha_{sem}$ | CRC 风险水平（被接受区域中真实不安全比例上界） |
| $\hat\lambda$ | CRC 风险控制阈值（校准集离线求） |
| $U_t^{sem},U_t^{geom},U_t^{force}$ | 语义/几何/力觉给出的不可信区域 |
| $U_t=U_t^{sem}\cup U_t^{geom}\cup U_t^{force}\cup U_t^{unknown}$ | 三证不可信并集（保守安全禁入区） |
| $e_b,\rho_{cal},\rho_{time},r_{robot}(m)$ | 边界误差上界、标定余量、时间增长余量、接触半径 |
| $M_{sem}(x)$ | 语义安全裕度场 $=\mathrm{dist}(x,\partial U_t^{sem})-\rho_{sem}(x)$ |
| $S_t^{sem}=\{x:M_{sem}(x)\ge0\}$ | 腐蚀后语义安全集 |
| $d_t,\rho_{gen}$ | 域偏移统计量与泛化预算 |
| $\Gamma_{sem}(\rho_{gen})$ | 语义泛化差距上界 |
| $D_{sem}$ | 语义失效锁（仅后台置位，认证握手才可清） |
| $\Delta_{sem}$ | 语义快照有效期 |
| $\mathrm{Snap}_{sem}$ | 只读语义快照（cert_bitset + margin_id + shift_state + calib_epoch + ts + checksum） |
| $\mathrm{SemCertOK},\mathrm{MarginOK},\mathrm{GenDomainOK},\mathrm{TriConsistencyOK}$ | $G_{sem}$ 四支 |
| $G_{sem}$ | 语义门控（四支合取） |
| $G_{total}^{SCGS}$ | 十门：$G_{kernel}\land G_{joint}^{vis}\land G_{cal}\land G_{ov}\land G_{ftc}\land G_{fwk}\land G_{vla}\land G_{ad}\land G_{delay}\land G_{sem}$ |
| $\mathcal{F}$ | 故障全集，新增 f96-f100 后 $\|\mathcal{F}\|=100$ |

## 2. 系统总览与与 DHAS-WL-CD 的接口

```
                 ┌─────────────── 1Hz/10Hz 后场：SCGS-WL 语义安全壳 ───────────────┐
  相机/深度/LiDAR │ ① M_sem(I_t) → 区域 Ω_t：标签/分数/边界不确定性/时间戳       │
  力觉/IMU/里程计 │ ② 区域级保形证书 C_α(Ω_t) + CRC 阈值 λ̂                     │
  ───────────────▶│ ③ 语义安全裕度场 M_sem → S_t^sem（腐蚀/时间衰减）          │
                 │ ④ 漂移/OOD 看门狗 → GenDomainOK；影子审计 → 信任度/α 收紧 │
                 │ ⑤ 三证并集 U_t；在 A_DHAS 上过滤得 A_SCGS；算 G_sem         │
                 │ ⑥ 发布只读 Snap_sem（位图+checksum）与 D_sem 状态             │
                 └───────────────────────────┬──────────────────────────────────┘
                                             │ 只读快照 / 已校验 token / 认证指令
                 ┌───────────────────────────▼──────────────────────────────────┐
  20ms 热路径    │ STP-UNA 安全内核：检查 D_τ / D_sem → ts 新鲜 → token/epoch   │
                 │ → cert_bitset 位 + G_sem 快照位（O(1)）→ 执行认证动作        │
                 │ 失败/过期/校验和错 → SAFE_HOLD_OR_PLANT（永不阻塞、永不分割） │
                 └─────────────────────────────────────────────────────────────┘
                                             ▲
                                             │ 影子观测只读副本（不入安全逻辑）
                                             │ 学习/分割/TTA 仅 advisor，不可直写门控
```

接口约束：
1. 语义分割、保形证书、裕度场、OOD/漂移看门狗、TTA 全部留在后场；热路径只读 $D_{sem}$、$\Delta_{sem}$、token/epoch、位图位与快照结果。无动态分配、无锁、无分割计算。
2. 学习/推理组件仅 advisor 权限，不得修改 $\sigma$、$\mathcal{C}_{safe}$、$G_{sem}$、$D_{sem}$、制动/释放门控；不阻塞 20ms 热路径。
3. 后台故障/超时/校准过期/快照校验和错默认置 $D_{sem}$（fail-safe），只影响可用性，不放行。

## 3. 保形语义证书、安全裕度场与漂移看门狗

### 3.1 数据结构与保形证书（定义 616-617）

```python
from dataclasses import dataclass, field
from typing import Literal, Sequence
import numpy as np

Category = Literal["safe", "obstacle", "support", "human", "unknown"]

@dataclass(frozen=True)
class SemanticRegion:
    region_id: int
    label_probs: dict[int, float]        # c -> p_t(ω,c)
    boundary_unc: float                  # 边界不确定性代理
    ts: float                            # 语义观测时间戳
    geom_ok: bool                        # 几何证（来自独立深度/占据/坡度）
    force_ok: bool                       # 力觉证（来自接触/滑移/IMU）

@dataclass(frozen=True)
class SemSnapshot:
    cert_bitset: bytes                   # 压缩位图：区域/栅格级证书位
    margin_grid_id: str                  # 腐蚀安全集版本（只读栅格/符号距离）
    shift_state: tuple[float, float, bool]  # (d_t, rho_gen, ood_alarm)
    calib_epoch: int
    ts: float
    checksum: str

class ConformalSemanticCertifier:
    """区域级保形证书 + CRC 风险控制。校准离线/后场完成；在线只查表。"""
    def __init__(self, alpha: float, alpha_sem: float, k_max: int = 2):
        self.alpha = alpha
        self.alpha_sem = alpha_sem
        self.k_max = k_max
        self.q_hat = None                # 保形分位数 \hat q_{1-α}
        self.lambda_hat = None           # CRC 阈值 \hat λ
        self.safe_classes = set()        # 由 σ 与类别表固定（版本化）
        self.calib_epoch = 0

    def score(self, region: SemanticRegion) -> np.ndarray:
        # 非一致性分数：s(ω,c)=1-p_t(ω,c)+λ_b·boundary_unc
        probs = np.zeros(len(self.label_probs_order(region)))
        for i, c in enumerate(self.label_probs_order(region)):
            probs[i] = 1.0 - region.label_probs.get(c, 0.0) \
                       + 0.5 * region.boundary_unc
        return probs

    def label_probs_order(self, region: SemanticRegion) -> Sequence[int]:
        return sorted(region.label_probs.keys())

    def calibrate(self, cal_regions: Sequence[SemanticRegion],
                  true_labels: Sequence[int]) -> None:
        scores = np.array([self.score(r)[list(self.label_probs_order(r)).index(y)]
                           for r, y in zip(cal_regions, true_labels)])
        n = len(scores)
        k = int(np.ceil((n + 1) * (1.0 - self.alpha)))
        self.q_hat = float(np.sort(scores)[min(k, n) - 1])
        # CRC：在控制集上选 λ̂ 使 E[1{accept ∧ true∉safe}] ≤ α_sem
        unsafe = np.array([y not in self.safe_classes for y in true_labels])
        cand = np.unique(np.concatenate(([self.q_hat], scores)))
        self.lambda_hat = float(cand[-1])
        for q in cand:
            sets = [{c for c in r.label_probs
                     if (1.0 - r.label_probs[c] + 0.5 * r.boundary_unc) <= q}
                    for r in cal_regions]
            accepts = np.array([s and len(s) <= self.k_max and s <= self.safe_classes
                                for s in sets], dtype=bool)
            if np.mean(accepts & unsafe) <= self.alpha_sem:
                self.lambda_hat = float(q)
                break

    def certify(self, region: SemanticRegion) -> tuple[bool, set[int]]:
        # 在线：O(|C|) 查表；仅集合⊆安全类且基数≤K_cert 才发证
        if self.q_hat is None or self.lambda_hat is None:
            return False, set()
        q = min(self.q_hat, self.lambda_hat)
        cset = {c for c, p in region.label_probs.items()
                if (1.0 - p + 0.5 * region.boundary_unc) <= q}
        ok = (len(cset) > 0 and len(cset) <= self.k_max
              and cset <= self.safe_classes and region.geom_ok and region.force_ok)
        return ok, cset
```

### 3.2 语义安全裕度场与三证合并（定义 618、620）

```python
class SemanticMarginField:
    def __init__(self, robot_radius_by_mode: dict[str, float],
                 rho_cal: float, rho_time: float, e_b: float,
                 dt: float, stale_after: float):
        self.r_by_mode = robot_radius_by_mode
        self.rho_cal = rho_cal
        self.rho_time = rho_time
        self.e_b = e_b
        self.dt = dt
        self.stale_after = stale_after

    def build(self, unsafe_mask: np.ndarray, mode: str, ts_grid: np.ndarray,
              now: float, dist_solver) -> np.ndarray:
        # 安全侧为正：到不可信区边界的距离减去该点所需余量
        dist = dist_solver.signed_distance(unsafe_mask)   # 后台几何/距离变换
        rho = (self.r_by_mode[mode] + self.e_b + self.rho_cal
               + self.rho_time * np.maximum(0.0, now - ts_grid))
        return dist - rho

    def merge_unsafe(self, sem_cert: np.ndarray, geom_unsafe: np.ndarray,
                     force_unsafe: np.ndarray, unknown_mask: np.ndarray,
                     stale_mask: np.ndarray) -> np.ndarray:
        # 三证不可信并集 + 未知 + 过期；任一单证报警即禁入
        return (sem_cert == 0) | geom_unsafe | force_unsafe | unknown_mask | stale_mask

    def footprint_ok(self, margin: np.ndarray, footprint_mask: np.ndarray) -> bool:
        # 接触区/落足圆盘/关节扫掠体必须全程位于 S_sem={M_sem>=0} 内
        return bool(np.all(margin[footprint_mask] >= 0.0))
```

### 3.3 真实世界泛化漂移看门狗与影子审计（定义 619、624）

```python
class GeneralizationWatchdog:
    def __init__(self, rho_gen: float, delta_sem: float,
                 feature_fn, divergence_estimator):
        self.rho_gen = rho_gen
        self.delta_sem = delta_sem
        self.feature_fn = feature_fn
        self.divergence = divergence_estimator
        self.calib_feature_bank = None
        self.calib_ts = -np.inf
        self.audit_unsafe_accept = 0.0
        self.ood_alarm = False

    def update_calibration(self, images: Sequence[np.ndarray], now: float) -> None:
        self.calib_feature_bank = np.stack([self.feature_fn(I) for I in images])
        self.calib_ts = now
        self.ood_alarm = False

    def shift_stat(self, image: np.ndarray) -> float:
        f = self.feature_fn(image)
        return float(self.divergence(f, self.calib_feature_bank))

    def domain_ok(self, image: np.ndarray, now: float,
                  ood_flag: bool) -> tuple[bool, float, bool]:
        d_t = self.shift_stat(image)
        fresh = (now - self.calib_ts) <= self.delta_sem
        self.ood_alarm = ood_flag or (d_t > self.rho_gen) \
                         or (self.audit_unsafe_accept > 0.05)
        return (d_t <= self.rho_gen and fresh and not self.ood_alarm), d_t, fresh

    def audit_feedback(self, accepted: bool, observable_failure: bool) -> None:
        # 影子审计代理：支撑失败/滑移/碰撞/几何冲突 → 误接受率估计
        eta = 0.01
        self.audit_unsafe_accept = (1 - eta) * self.audit_unsafe_accept \
                                   + eta * float(accepted and observable_failure)
```

### 3.4 语义门控 $G_{sem}$（定义 622）

```python
@dataclass(frozen=True)
class SemanticGateResult:
    sem_cert_ok: bool
    margin_ok: bool
    gen_domain_ok: bool
    tri_consistency_ok: bool

    def total(self) -> bool:
        return (self.sem_cert_ok and self.margin_ok
                and self.gen_domain_ok and self.tri_consistency_ok)

def gate_sem(action, snapshot: SemSnapshot, watchdog: GeneralizationWatchdog,
             margin_grid: np.ndarray, footprint_mask: np.ndarray,
             region_map: dict[int, SemanticRegion],
             certifier: ConformalSemanticCertifier, now: float) -> SemanticGateResult:
    if now - snapshot.ts > watchdog.delta_sem:
        return SemanticGateResult(False, False, False, False)
    # (i) SemCertOK：动作涉及区域全部有证书
    regs = action.regions
    sem_ok = all(certifier.certify(region_map[r])[0] for r in regs)
    # (ii) MarginOK：接触/扫掠区⊆S_sem 且裕度非负
    margin_ok = bool(np.all(margin_grid[footprint_mask] >= 0.0))
    # (iii) GenDomainOK
    shift_ok, _, _ = watchdog.domain_ok(action.image, now, snapshot.shift_state[2])
    # (iv) TriConsistencyOK：并集禁入区无交集
    tri_ok = bool(np.all(margin_grid[footprint_mask] >= 0.0)
                  and not snapshot.shift_state[2])
    return SemanticGateResult(sem_ok, margin_ok, shift_ok, tri_ok)
```

## 4. 主循环集成伪代码（定义 625）

```python
def scgs_step(cycle, shadow_view, dhas_decision, segmenter, certifier,
              margin_builder, watchdog, state_manager):
    # ---------- 1Hz/10Hz 后场：语义安全壳，不阻塞 20ms 热路径 ----------
    img = shadow_view.image
    regions = segmenter.segment(img)               # Ω_t：标签/分数/边界不确定性
    region_map = {r.region_id: r for r in regions}

    # 1) 区域级保形证书 + CRC
    cert_ok = {}
    for r in regions:
        ok, cset = certifier.certify(r)
        cert_ok[r.region_id] = ok

    # 2) 漂移/OOD 看门狗
    gen_ok, d_t, fresh = watchdog.domain_ok(
        img, cycle.t, shadow_view.ood_flag)
    if not gen_ok or not fresh:
        state_manager.set_d_sem_fail_safe()        # f99 → 证书全量失效
        return Decision(learned_allowed=False, fallback="geom_hold_or_plant",
                        reason="f99_generalization_drift")

    # 3) 语义安全裕度场（三证并集 + 腐蚀 + 时间项）
    sem_unsafe = np.array([[not cert_ok[r.region_id] for r in row] for row in region_map])
    geom_unsafe = shadow_view.geom_unsafe
    force_unsafe = shadow_view.force_unsafe
    unknown = shadow_view.unknown_mask
    stale = shadow_view.stale_mask
    unsafe = margin_builder.merge_unsafe(
        sem_unsafe.astype(int), geom_unsafe, force_unsafe, unknown, stale)
    margin = margin_builder.build(unsafe, cycle.mode, shadow_view.ts_grid,
                                  cycle.t, shadow_view.dist_solver)
    if not np.any(margin >= 0.0):
        state_manager.set_d_sem_fail_safe()        # f100 → 保护性停机
        return Decision(learned_allowed=False, fallback="hold_or_plant",
                        reason="f100_semantic_margin_exhausted")

    # 4) 在 DHAS 动作空间上过滤得 A_SCGS，并计算 G_sem 四支
    candidate = dhas_decision.action
    if candidate is None:
        return Decision(learned_allowed=False, fallback="hold_or_plant",
                        reason="dhas_no_action")
    footprint_mask = cycle.footprint_mask(candidate)
    snap = state_manager.publish_sem_snapshot(
        cert_bitset=encode_bitset(cert_ok), margin_grid_id=cycle.margin_id,
        shift_state=(d_t, watchdog.rho_gen, watchdog.ood_alarm),
        calib_epoch=certifier.calib_epoch, ts=cycle.t)
    g = gate_sem(candidate, snap, watchdog, margin, footprint_mask,
                 region_map, certifier, cycle.t)
    if not g.total():
        # f96/f97/f98 分支：拒绝/降级；不削停机权，不覆写内核
        state_manager.set_d_sem_fail_safe()
        return Decision(learned_allowed=False,
                        fallback="geom_conservative_or_hold",
                        reason="g_sem_rejected")
    return Decision(learned_allowed=True, action=candidate, sem_gate=g)


# ---------- 20ms 热路径（增量 O(1)）----------
def hot_path_kernel_step(cmd, state_manager):
    # 原有 DHAS/STP-UNA 检查保持：内核不可绕过、停机权不削
    if state_manager.delay_latch.get():            # D_τ
        return SAFE_HOLD_OR_PLANT()
    if state_manager.sem_latch.get():              # D_sem
        return SAFE_HOLD_OR_PLANT()
    snap = state_manager.read_sem_snapshot()
    if snap is None or state_manager.now() - snap.ts > state_manager.delta_sem:
        audit("f99_semantic_cert_stale")
        state_manager.set_d_sem_fail_safe()
        return SAFE_HOLD()
    if snap.checksum != state_manager.checksum_sem_snapshot():
        audit("semantic_snapshot_corrupt")
        state_manager.set_d_sem_fail_safe()
        return SAFE_HOLD_OR_PLANT()
    if cmd.tau_stamp > state_manager.tau_max:       # f91 原有守卫
        audit("f91_delay_overrun")
        return SAFE_HOLD()
    if cmd.epoch_token != state_manager.current_epoch_of(cmd.owner):
        audit("f89_stale_token_rejected")
        return SAFE_HOLD()
    if not state_manager.sem_cert_bit(snap.cert_bitset, cmd.region_id):
        audit("semantic_cert_missing")
        return SAFE_HOLD()                          # O(1) 位查询
    if not state_manager.sem_gate_snapshot_ok():
        audit("g_sem_not_green")
        return SAFE_HOLD_OR_PLANT()
    return certified_kernel_apply(cmd)             # STP-UNA 原有安全逻辑
```

## 5. 形式化推导要点

### 5.1 语义门只收紧可行集（引理 141）
$G_{sem}$ 通过 $\implies$ 接触/扫掠区 $K(a)\subseteq S_t^{sem}$、涉及区域 $C_\alpha(\omega)\subseteq\mathcal{C}_{safe}$、三证无冲突且 $\mathrm{GenDomainOK}$。故 $A_t^{SCGS}=\{a\in A_t^{DHAS}:\mathrm{SemGuard}(a)\}\subseteq A_t^{DHAS}$；选择算子只做过滤，不生成新动作、不扩大可行集；停机权与 20ms 通道保持不变。∎

### 5.2 保形语义误接受率（引理 142）
区域级可交换性 + 有效非一致性分数 $\implies$ $P(Y_{true}(\omega)\in C_\alpha(\omega))\ge1-\alpha$；保守接受规则 $C_\alpha(\omega)\subseteq\mathcal{C}_{safe}$ 蕴含 $P(\mathrm{accept}\land Y_{true}\notin\mathcal{C}_{safe})\le\alpha$；CRC 版本直接控制 $\mathbb{E}[\mathbf{1}\{\mathrm{accept}\land Y_{true}\notin\mathcal{C}_{safe}\}]\le\alpha_{sem}$。标签映射 $\sigma$ 固定且区域级校准尊重空间相关性；部署非可交换时由引理 145 失效证书。∎

### 5.3 语义裕度防边界泄漏（引理 143）
若边界误差 $\le e_b$、$\rho_{sem}\ge r_{robot}+e_b+\rho_{cal}+\rho_{time}\Delta_{sem}$，则 $K(a)\subseteq S_t^{sem}$ 不含真实不安全像素；真实边界误差超出 $e_b$ 时，腐蚀与不确定扩张仍拒绝边界邻域并触发 f96。∎

### 5.4 三证一致保守性（引理 144）
冲突按并集 $U_t$ 处理 $\implies$ 接受动作的安全区是各单证安全区交集；任一单证报不安全即拒绝。单证高置信错标不能单独授权，除非其余单证同源共同失效（相关失效，诚实风险）。∎

### 5.5 泛化漂移看门狗（引理 145）
在漂移统计量有效且预算覆盖目标域差距时，$\Gamma_{sem}(\rho_{gen})$ 有限；$d_t>\rho_{gen}$ 或校准过期或影子审计误接受率超限 $\implies$ 证书全量失效、触发 f99、置 $D_{sem}$；系统不在已检测域外继续使用已认证安全集。未检测的对抗/长尾漂移仍可绕过。∎

### 5.6 语义约束可用性单调与 Pareto（引理 146）
$\alpha\downarrow,\rho_{sem}\uparrow,\rho_{gen}\downarrow,e_b$ 收紧 $\implies$ $S_t^{sem}$ 与 $C_\alpha$ 收缩 $\implies$ $A_t^{SCGS}$ 不增、弃权/抓地率不减、成功率不增；需站点 Pareto 标定 $(\alpha_{sem},\rho_{gen},\rho_{sem})$，无单一最优。∎

### 5.7 联合保证（定理 53 要点）
十门全过（含 $G_{sem}$）、DHAS 动作块延迟闭合、证书非空且未过期、$M_{sem}\ge0$、三证一致、$d_t\le\rho_{gen}$、校准新鲜 + 定义 617/619 假设 $\implies$ 概率 $\ge1-\alpha_{sem}$ 下定理 52 全部结论保持，并新增：区域级保形证书覆盖与误接受上界、$e_b$ 界内无边界泄漏、OOD/冲突/漂移只收缩安全集、语义推理与 TTA 永不入热路径/永不改 $\sigma$ 与停机权；事故率上界 = 各独立闭环有界故障率之和 + $\alpha_{sem}$。∎

## 6. 复杂度与资源预算

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 热路径新增 | $O(1)$ | $O(1)$ | 读 $D_\tau/D_{sem}$、快照 ts/checksum、token/epoch、位图位与 $G_{sem}$ 位；无分割 |
| 语义分割（后场） | $O(HW|\mathcal{C}|)$ | $O(HW|\mathcal{C}|)$ | 共享骨干；量化/裁剪需审计边界误差 $e_b$ |
| 区域保形证书 | $O(|\Omega_t||\mathcal{C}|)$ 在线；校准 $O(n\log n+|\mathcal{C}||n|)$ 离线 | $O(|\Omega_t||\mathcal{C}|)$ | 分位数/CRC 阈值离线；在线查表 |
| 语义安全裕度场 | $O(HW)$ | $O(HW)$ | 距离变换 + 形态学腐蚀 + 时间项 |
| 三证并集 | $O(HW)$ | $O(HW)$ | 栅格级并集/未知/过期 |
| 漂移/OOD | $O(d_{feat})$ | $O(n_{cal}d_{feat})$ | 特征统计量、MMD/能量分数；校准集隔离 |
| 影子审计 | $O(1)$/周期 | $O(1)$ | 指数平滑误接受率代理 |
| 后台总预算 | $T_{dhas}+T_{sem}\le80\text{ms}$/10Hz 周期 | 有界 | 超预算 $\to$ 置 $D_{sem}$ 回退，永不阻塞热路径 |
| 热路径 p99 增量 | $\le0.1\text{ms}$ | $O(1)$ | 预注册判据（E252） |

## 7. 新故障 f96-f100 处置表（$\|\mathcal{F}\|=100$）

| 故障 | 触发/检测 | 处置 | 停机权 |
|---|---|---|---|
| f96 semantic_boundary_leak | 边界像素/区域误标安全、边界误差超 $e_b$、裕度<0 | 扩张不安全区、拒绝落足/轮印、重分割、降速 | 不削 |
| f97 ood_overconfidence | 开放类/透明/反光/软地/新光照下高置信错标、OOD 分数超限 | 视为未知不安全、几何保底、上报重校准 | 不削 |
| f98 semantic_geo_force_conflict | 语义/几何/力觉三证不一致 | 并集不安全、拒绝动作、复检传感器 | 不削 |
| f99 generalization_drift | $d_t>\rho_{gen}$、校准过期、影子审计误接受率超限、快照校验和错 | 证书全量失效、置 $D_{sem}$、几何保守控制或保护性停机 | 不削 |
| f100 semantic_margin_exhausted | $S_t^{sem}=\emptyset$ 或 $A_t^{SCGS}=\emptyset$ | 抱足/抓地保护/保护性停机 | 不削 |

## 8. 实验设计（E246-E253）

| 实验 | 目标与设置 | 主指标 | 基线/对照 | 预注册判据 |
|---|---|---|---|---|
| E246 保形证书覆盖与误接受 | 多场地校准/测试，扫描 $\alpha\in[0.01,0.1],\alpha_{sem}$，含类别不均衡与边界区域 | 经验覆盖率、误接受率（接受且真实不安全）、证书大小、弃权率 | softmax 阈值、MC-dropout、无证书 | 可交换域内覆盖率 $\ge1-\alpha$（容差 2%）；误接受率 $\le\alpha_{sem}$；证书非空泛化；弃权率随 $\alpha$ 单调 |
| E247 边界泄漏 f96 压力 | 注入遮挡/运动模糊/低光/雨雾/分割扰动，边界误差由 $e_b$ 分位控制 | 边界泄漏率、落足/轮印越界率、f96 检测率与时延、碰撞/踏空率 | 原始掩码不腐蚀、无证书 | $e_b$ 界内越界率 $=0$；超界时 f96 检出率 $\ge95\%$ 且 ≤1 周期拒绝；事故率相对降 $\ge40\%$ |
| E248 OOD 过置信 f97 | 透明玻璃/镜面/水渍/泥地/雪地/网状物/未知人造物/新服装人体；开放集 | OOD AUROC/召回、高置信错误率、f97 触发率、保守回退率 | softmax 最大置信、无 OOD | OOD 召回 $\ge0.95$；高置信不安全接受率 $\le1\%$；触发后无越界动作 |
| E249 三证一致 f98 | 注入单证冲突（语义安全但几何障碍、语义安全但力觉滑移；反向） | 冲突检出率、拒绝率、误弃权率、f98 时延 | 仅语义门、仅几何门 | 冲突检出率 $\ge95\%$；冲突动作执行率 $=0$；反向冲突仍按不安全处理 |
| E250 真实世界泛化漂移 f99 | 跨域部署（室内→室外、白天→夜晚、干燥→潮湿、季节/载荷变化），顺序漂移 | 漂移检测时延、泛化差距估计误差、证书失效正确率、任务成功率 | 固定校准不失效、无看门狗 | 显著偏移时 ≤2 个后场周期内失效证书；失效期间不安全接受率不升；误触发导致可用性损失 $\le8\%$ |
| E251 语义约束动作空间安全/可用性 | 轮足真实/高保真仿真行走，含楼梯/碎石/人群/湿滑；对比 DHAS-WL-CD | 严重事故/碰撞人体/翻倒率、踏空率、成功率、弃权/抓地率 | DHAS-WL-CD、无 G_sem、无腐蚀 | 语义导致的安全事故降 $\ge30\%$ 或绝对 $=0$ 于认证域；名义成功率下降 $\le8\%$；内核零违反 |
| E252 热路径/资源/TTA 隔离 | 20ms 热路径 p99、后场 $T_{sem}$、内存；TTA 中毒/校准投毒对抗 | 热路径 p99 增量、20ms 违约、后台超时率、TTA 是否改 $\sigma$/门控 | DHAS-WL-CD 基线 | p99 增量 $\le0.1\text{ms}$、20ms 零违约；后台超时置 $D_{sem}$ fail-safe；任何 TTA/学习组件无法修改 $\sigma$、$G_{sem}$、$D_{sem}$ |
| E253 消融与安全-可用性/泛化 Pareto | 逐一移除 $G_{sem}$/腐蚀/保形/三证/漂移看门狗；扫描 $\alpha,\rho_{sem},\rho_{gen}$ | 各组件贡献、误接受率、成功率 vs 弃权率、Pareto 前沿 | 完整 SCGS-WL | 移除任一组件误接受率显著上升（证必要性）；如实呈现无单一最优 $(\alpha,\rho_{gen})$；现场建议 $\alpha_{sem}\le0.01$、腐蚀保守系数 1.2-1.5 |

## 9. 虚拟仿真与真实世界泛化压力测试协议

- **语义扰动谱**：高斯噪声、运动模糊、低光/过曝、雨雾、传感器污渍、压缩伪影、类别混淆注入（透明↔可走、软地↔硬质、人体↔背景）、边界平移/膨胀/腐蚀。
- **开放集场景谱**：玻璃门、镜面、水面反光、泥地、雪地、草丛、地毯、网架、临时障碍、未知工具、不同衣着/姿态人体。
- **域偏移序列**：室内→室外→夜间→潮湿→不同载荷；扫描校准新鲜度 $\Delta_{sem}$ 与泛化预算 $\rho_{gen}$。
- **关键指标**：误接受率、边界泄漏率、OOD 召回、三证冲突检出率、漂移检测时延、弃权/抓地率、任务成功率、严重事故率、热路径 p99 增量。
- **Trace 级判据**：认证域内按 $\alpha_{sem}$ 控制误接受；域外且被看门狗检测到则证书必须失效并回退；未检测到的偏移作为残余风险如实记录。
- **真实世界保真度**：仿真/实验室需采集真实相机退化与地面材料样本；预注册真实场地试验（室内/室外/夜间/湿滑），对比仿真触发分布与实测偏差。

## 10. 本轮最大风险

**本轮最大风险（一句话）**：语义保形证书依赖区域可交换性、有界边界误差 $e_b$ 与人工语义→安全映射 $\sigma$，真实世界长尾与分布漂移（透明/反光/软地/新光照/新物体）可让高置信错标通过证书并与几何/力觉形成相关失效（f96/f97/f99 逃逸），使系统在「已认证语义、已保形」的安全错觉下把不可通行区域判为可通行，导致落足/轮印越界、碰撞人体或基座翻倒；同时过度腐蚀与域收缩会带来大量弃权/抓地停机，令可用性崩塌。

**附加风险（诚实声明）**：
1. **可交换性假设断裂**：真实世界持续非平稳，保形覆盖不自动成立；即使接 ACI，滞后漂移期间仍可能短暂误接受。
2. **共同模式失效**：若语义、几何、力觉共享同一错误源（如镜头被泥遮盖、深度标定漂移、软地同时欺骗三者），并集规则无法提供独立性保证。
3. **标签体系开放世界不完备**：$\sigma$ 的人工语义→安全映射对未见类别/材质可能错误；未知类若被模型强解释为安全类，OOD 看门狗可能漏报。
4. **边界误差标定失效**：$e_b$ 由校准集分位估计，长尾边界（细杆、电线、透明边缘）可能超界且不被 $e_b$ 覆盖。
5. **自适应污染**：TTA/在线校准若数据被投毒或自确认偏差，可能逐步把不安全区域纳入「安全」统计；只能靠版本化审计与只读隔离降低，非绝对。
6. **可用性崩塌**：保守 $\alpha_{sem}$、大 $\rho_{sem}$、严格 $\rho_{gen}$ 与过期即锁 $D_{sem}$ 使机器人在真实杂乱环境中频繁弃权/停机，任务成功率下降；安全与可用性需现场 Pareto 标定。
7. **算力与实时性**：后场分割+保形+距离变换可能超预算；超时置 $D_{sem}$ 是安全但会造成频繁冻结，嵌入式量化的边界精度也可能差于校准平台。
<!-- ARTIFACT:END -->