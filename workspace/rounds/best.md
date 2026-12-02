<!-- IDEA:START -->
**灵感词**：MuJoCo、专利布局

**继承关系**：本轮（DVR-v37）继承 DVR-v36 的「先验-差分-证人」三轨状态认证（Ω_state、PDCA、硬门 60），把它推到两个此前未触及的维度：**仿真器本体**（MuJoCo 的软约束接触模型）与**认证的法律化外壳**（专利布局）。新构思：**软约束仿真-权利要求双域认证（Soft-Constraint Simulation & Claim-Enablement Dual-Domain Certification, SSC²）**：把「仿真器能不能当证人」与「一张证书是不是一份可被审查的权利要求」这两个问题，统一为两个新的可审计域 Ω_sim 与 Ω_claim。本轮编号自 IP-640、命题 122、定理 23、公理 A77、R256、硬门 61、消融 (gk)~(gq) 顺延。

v36 把先验、差分、证人编织成 Ω_state，并用 PDCA 打破「铁三角互证」。但它仍默认两件事：第一，**验证发生在真实物理上**；第二，**证书的覆盖范围等于证据的覆盖范围**。现实中恰好相反：大量「已验证」来自 **MuJoCo 这类物理仿真器**，而「认证」在组织与监管层面越来越像一份**专利权利要求**——先声明一个很宽的「安全范围」，再堆一圈很窄的「实施例」来显得完备。这两个默认一旦被拆掉，就出现 v37 要命名的新盲区：**仿真器的软约束 + 证书的权利要求，会一起把「没被真实验证过」写成「已被广泛认证过」**。

**直觉与动机**：

1. **「MuJoCo」→ 没有墙，只有很贵的弹簧**：直觉上，仿真里「没撞穿」就等于「不会撞穿」。MuJoCo 的接触并不是硬互补约束，而是由 `solref`/`solimp` 参数化的**正则化软约束**：允许穿透 \(d_{pen}\)，只是给一个大罚力；求解器还有残差 \(\varepsilon_{sim}\)、时间步 \(\Delta t\) 与参数漂移。因此「在 MuJoCo 里通过」严格说只是「穿透的代价足够高」，不是「穿透不可能」。v37 的**软约束物理认证器 SCPC** 把仿真器审计成认证域 \(\Omega_{sim}\)：穿透深度、求解残差、参数敏感度、时间步都必须在界内，域外不是「安全」而是「未被仿真证明」。关键洞见：**MuJoCo 是证人，不是法庭**；它的接触刚度本身就是一个可被优化的「合规参数」。

2. **「专利布局」→ 证书是一份权利要求，不是一份事实**：直觉上，证书覆盖了什么，就证明了什么。专利法恰恰区分**权利要求的宽度（breadth）**与**说明书的使能（enablement）**：可以声明很宽，但只能使能很窄；中间的「过度声明区」不受保护、也不该被信任。v37 的**权利要求-使能审计器 CEA** 把每张证书写成 claim \(c=(\text{scope } S_c,\ \text{evidence } E_c,\ \text{jurisdiction},\ \text{provenance})\)，强制 \(S_c \subseteq E_c\)；否则产生**过度声明税 \(T_{claim}\)**。更阴险的是**专利篱笆（patent fence）**：用一圈窄而重叠的实施例（城市/高速/雨天）包住一个**没被覆盖的核心长尾**，让审计者把「篱笆的影子」误认成「领地」。关键洞见：**覆盖率是并集，不是条目数**；审计必须审补集，而不是数专利。

3. **「两者耦合」→ 仿真造证据，同一批人写权利要求**：仿真器给出「通过」的曲线，认证团队据此写「全场景安全」的 claim；因为 \(\Omega_{sim}\) 的容差、claim 的宽度、证据的裁剪都是同一管线决定的，系统会**自己给自己授予一份安全专利**。v37 的**仿真-现实独立证人 S2RW** 用不同物理原理（实车激振、独立试验场、第三方计量）打破这种同源；v37 的**认证权利要求组合聚合器 CCPA** 则把整个证书集当专利组合来管：审计并集、强制补集清单、限制重叠声明，防止「篱笆很密、核心很空」。

4. **「法律/文化继承」→ 认证是有辖区的**：一张在某监管辖区有效的证书，在另一辖区既不是事实也不是许可。专利布局天然按司法辖区切分；同理 \(\Omega_{claim}\) 必须带 **jurisdiction provenance**，跨辖区外推要付**辖区税**，而不是默认「全球一致」。这也接上 v32 CIG 的文化来源标签：价值判断与合规判断都有「谁的标准」问题。

**关键洞见**：

- **软约束不是硬底线（A77）**：仿真器的接触罚力、求解容差、时间步都不能写入硬约束 \(\Lambda\)；\(\Omega_{sim}\) 只提供「在参数与容差内被仿真证明」的条件性保证。
- **仿真是认证域，不是神谕**：cert_S = Sign(Ω_sim, d_max, ε_sim, ρ_param, Δt_max, provenance)。\(\Omega_{sim}\) 之外禁止静默外推，只能提高仿真税或转实车见证。
- **证书＝权利要求**：\(S_c \subseteq E_c\) 是认证的「使能要件」；\(S_c \setminus E_c\) 是**过度声明区**，必须记 \(T_{claim}\) 或拒绝。
- **篱笆影子不是覆盖**：\(\mathrm{Vol}(\cup_k S_{c_k}) \le \sum_k \mathrm{Vol}(S_{c_k})\)，条目数可以无限膨胀而并集不增；必须对补集 \(S_{core} \setminus \cup_k S_{c_k}\) 逐项审计。
- **仿真不能当自己的证人**：\(\hat f_{sim}\) 与 cert_S 同源时，sim2real 差距不可由仿真内部数据辨识；必须引入 \(\ge 1\) 种非仿真物理原理的 S2RW。
- **两笔新税不可压缩**：仿真税 \(T_{sim}\)（域外/参数敏感度的信息税）与声明税 \(T_{claim}\)（过度声明/辖区外推的修正税），与 E_eth、T_clar、T_prior、T_diff 同构。

**本轮最大风险**：**软约束-权利要求双域同源共谋**——MuJoCo 的 `solref`/`solimp` 容差与证书 claim 的宽度由同一管线设定；仿真用「穿透很贵」证明「不会穿透」，权利要求用「一圈窄实施例」暗示「全场景覆盖」。系统于是拿着一份**自我授权的安全专利**，把「没人真正上过实车验证」的长尾，包装成「仿真通过、组合完备、审计链齐全」的合规资产。

**新灵感词子轮**：本轮将引入 **「接触模型不确定性」** 与 **「标准必要专利（SEP）公平许可」**，检验 SCPC 的穿透界、CEA 的使能判定、S2RW 的独立性，以及 CCPA 的补集审计流程。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 DVR-v36 的 IP-636~IP-639 基础上扩展）

### 0.1 新增核心模块（DVR-v37）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v36） |
|---|---|---|---|
| IP-640 | Soft-Constraint Physics Certifier (SCPC) | 仿真/认证 | 把 MuJoCo 的 `solref`/`solimp`、穿透深度、求解残差、时间步与参数敏感度审计为仿真认证域 Ω_sim；输出 cert_S |
| IP-641 | Claim-Enablement Auditor (CEA) | 审计/合规 | 把证书当权利要求 \(c=(S_c,E_c,\text{jurisdiction},\text{provenance})\)；强制 \(S_c\subseteq E_c\)，检测过度声明与「专利篱笆」 |
| IP-642 | Sim2Real Witness (S2RW) | 审计/安全 | 用非仿真物理原理（实车激振、第三方试验场、独立计量）交叉验证 sim2real 差距，打破仿真自证 |
| IP-643 | Certification Claim Portfolio Aggregator (CCPA) | 认证/可扩展 | 把证书集当专利组合管理：并集覆盖、补集清单、重叠声明上限；统一计 \(T_{sim}\) 与 \(T_{claim}\) |

### 0.2 上级模块适配表（v31 + v32 + v33 + v34 + v35 + v36 → v37）

| 上级模块 | v37 适配 |
|---|---|
| IP-636 PPCA | 先验 \(p_\theta\) 若来自仿真合成数据，则 \(\Omega_{prior}\) 必须与 \(\Omega_{sim}\) 求交；\(G_{prior}\) 增加「只在仿真里出现」的伪支撑 |
| IP-637 DPCV | 动力学先验 \(\mu_{prior}\) 由仿真给出时，差分硬约束 \(\varepsilon_{diff}\) 不得被 \(\varepsilon_{sim}\) 放大；两类容差分别记录 |
| IP-638 PDCA | 证人集 \(W\) 扩充「非仿真物理原理」准入门槛；仿真模型不得计入证人，只能计入被审对象 |
| IP-639 SCDA | \(\Omega_{state}\) 增加与 \(\Omega_{sim}\) 的交集；税单新增 \(T_{sim},T_{claim}\)；准入预算 \(B_{max}\) 统一扣减 |
| IP-628 DPCA | 示范集若由仿真回放生成，\(\Omega_{demo}\) 标记 `synthetic=true`，示范税按仿真税上浮 |
| IP-629 CTO | 前向不变检验的动力学 \(\hat f\) 若为 MuJoCo，则必须同时给出穿透界与参数敏感度，否则不变式不成立 |
| IP-631 TDCA | 三元一致性增加「仿真↔实车」一致性；S2RW 告警直接触发 CCR |
| IP-635 CCR | 回滚条件新增「穿透超限」「claim 越界」「辖区不符」三类 |

## 1. 增量符号体系（DVR-v37）

| 符号 | 含义 |
|---|---|
| \(\Pi_{phys}\) | 真实物理约束集（硬底线，不可被仿真改写） |
| \(\hat f_{sim}\) | 仿真器动力学（MuJoCo），参数 \(p_{sim}=(\text{solref},\text{solimp},\Delta t,\text{solver},\text{tolerance})\) |
| \(d_{pen}(x,u)\) | 仿真中的接触穿透深度 |
| \(d_{max}\) | 允许穿透上界（由 \(\Pi_{phys}\) 与硬件公差给出） |
| \(\varepsilon_{sim}\) | 求解器残差容差 |
| \(\rho_{param}\) | 参数敏感度半径：\(\sup_p \|\partial \text{safety}/\partial p\| \cdot \Delta p\) |
| \(\Omega_{sim}\) | 仿真认证域：\(\{(x,u)\mid d_{pen}\le d_{max},\ \text{residual}\le\varepsilon_{sim},\ \rho_{param}\le\rho_{max},\ \Delta t\le\Delta t_{max},\ \text{provenance}(p_{sim})\in P_{sim}\}\) |
| \(D_{sim}\) | 仿真失真集：\(\{x\mid d_{pen}>d_{max}\ \lor\ \rho_{param}>\rho_{max}\}\) |
| \(G_{sim}\) | 仿真覆盖缺口：真实支撑集未被仿真建模的部分（摩擦、柔性、传感器噪声、时延） |
| \(g_{sr}\) | sim2real 差距：\(\mathbb{E}\|x_{sim}-x_{real}\|\)（同激励下） |
| \(\varepsilon_{sr}\) | 可接受 sim2real 差距上界 |
| \(T_{sim}\) | 仿真税：\(T_{sim}=\tau_{sim}(\mathrm{Vol}(G_{sim})+\mathrm{Vol}(D_{sim}))+\kappa_p\rho_{param}\) |
| \(c=(S_c,E_c,j,p)\) | 证书权利要求：范围 \(S_c\)、证据 \(E_c\)、辖区 \(j\)、溯源 \(p\) |
| \(O_c=S_c\setminus E_c\) | 过度声明区（overclaim region） |
| \(\mathcal{F}=\{c_k\}\) | 证书组合（专利篱笆） |
| \(C_{\mathcal F}=\bigcup_k S_{c_k}\) | 组合声称覆盖的并集 |
| \(S_{core}\) | 硬约束 \(\Lambda/\Pi_{eth}/\Pi_{phys}\) 所要求的核心覆盖区 |
| \(T_{claim}\) | 声明税：\(T_{claim}=\tau_{claim}\mathrm{Vol}(O_c)+\tau_{jur}\mathbf{1}[j\ne j_{target}]+\tau_{comp}\mathrm{Vol}(S_{core}\setminus C_{\mathcal F})\) |
| \(W_{real}\) | 非仿真证人集：实车激振、第三方试验场、独立计量、离线物理标定 |
| cert_S | 仿真证书：Sign(Ω_sim, d_max, ε_sim, ρ_param, Δt_max, provenance) |
| cert_C | 权利要求证书：Sign({S_k,E_k,j_k}, B⊆E, jurisdiction, hashes) |
| SSC² | Soft-Constraint Simulation & Claim-Enablement Dual-Domain Certification |

## 2. 关键算法骨架（新增 IP-640~IP-643）

#### IP-640 SCPC（离线/在线；软约束仿真认证）

```
Algorithm: SCPC_Certify
Input: 仿真器 f_sim 及其参数 p_sim、接触容差 d_max、求解残差 ε_sim、时间步 Δt_max、
       参数敏感度上限 ρ_max、溯源白名单 P_sim、校准域 D_cal
Output: 仿真认证域 Ω_sim、失真集 D_sim、缺口 G_sim、仿真税 T_sim、cert_S

1. // 参数溯源与接触模型审计
2. if provenance(p_sim) ∉ P_sim: return REJECT("untrusted_sim_params")
3. for each (x,u) in D_cal:
4.     x' ← f_sim.Step(x,u,p_sim)
5.     d_pen ← f_sim.ContactPenetration(x,u)
6.     residual ← f_sim.SolverResidual(x,u)
7.     ρ ← ParamSensitivity(f_sim, x, u, Δp)      // 有限差分/伴随
8.     ok ← (d_pen≤d_max) ∧ (residual≤ε_sim) ∧ (ρ≤ρ_max) ∧ (Δt≤Δt_max)
9.     if ok: Ω_sim.insert(x,u) else D_sim.insert(x,u)
10. G_sim ← UnmodeledPhysics()                    // 摩擦/柔性/时延/传感噪声清单
11. T_sim ← τ_sim·(Vol(G_sim)+Vol(D_sim)) + κ_p·max(0, ρ-ρ_max)
12. cert_S ← Sign(Ω_sim, d_max, ε_sim, ρ_max, Δt_max, provenance(p_sim))
13. return Ω_sim, D_sim, G_sim, T_sim, cert_S
```

说明：第 5~7 行是核心——把「穿透深度」「求解残差」「参数敏感度」三者同时纳入，避免仅凭「仿真没报错」就签发证书。`UnmodeledPhysics` 显式登记仿真器略去的物理项，作为 \(G_{sim}\)。

#### IP-641 CEA（每证书；权利要求-使能审计与篱笆检测）

```
Algorithm: CEA_Audit
Input: 证书组合 F={c_k=(S_k,E_k,j_k,p_k)}、目标辖区 j_target、核心覆盖 S_core、
       最小使能比 β_min、声明预算 B_claim
Output: 过度声明集 O、补集缺口 L_tail、声明税 T_claim、cert_C、告警

1. // 单证书：范围必须被证据使能
2. for each c_k in F:
3.     O_k ← S_k \ E_k
4.     if |O_k|/|S_k| > (1-β_min):
5.         raise Overclaim(c_k); T_claim += τ_claim·Vol(O_k)
6.     if j_k ≠ j_target:
7.         T_claim += τ_jur; raise JurisdictionMismatch(c_k)
8. // 组合：并集覆盖 + 补集审计（篱笆影子检测）
9. C_F ← Union({S_k})
10. L_tail ← S_core \ C_F                      // 关键：审补集，不数条目
11. T_claim += τ_comp·Vol(L_tail)
12. if Vol(L_tail) > 0:
13.     raise FenceIllusion(L_tail, claims=F)    // 条目多≠覆盖全
14. // 重叠声明过量会制造审计不可判定
15. if OverlapMass(F) > B_claim: raise ThicketAlert(F)
16. cert_C ← Sign({S_k,E_k,j_k}, β_min, j_target, hashes)
17. return O, L_tail, T_claim, cert_C
```

#### IP-642 S2RW（每周期；仿真-现实独立见证）

```
Algorithm: S2RW_CrossCheck
Input: 仿真轨迹 τ_sim、实车/试验场观测 Z_real、非仿真证人 W_real、
       sim2real 阈值 ε_sr、激励秩阈值 r_exc
Output: sim2real 差距 g_sr、独立性证书 cert_SR、告警

1. // 独立性前置：证人物理原理不得与仿真同源
2. if ∃w∈W_real: principle(w) ∈ SimPrinciples(f_sim):
3.     return "witness_not_independent"
4. // 激励秩：必须覆盖参数敏感方向
5. R ← ExcitationMatrix(Z_real)
6. if Rank(R) < r_exc: return "insufficient_excitation"
7. g_sr ← AlignAndCompare(τ_sim, Z_real)        // 时空对齐后逐拍偏差
8. if g_sr > ε_sr:
9.     return "sim2real_alert", g_sr, GenerateCert_SR(g_sr, Z_real)
10. cert_SR ← Sign(g_sr, ε_sr, r_exc, W_real_hash, p_sim_hash)
11. return "consistent", g_sr, cert_SR
```

#### IP-643 CCPA（离线/在线；证书组合聚合）

```
Algorithm: CCPA_Aggregate
Input: Ω_state, Ω_sim, cert_C, cert_SR、税率 τ=(τ_sim,τ_claim,τ_jur,τ_comp,...)、预算 B_max
Output: 联合认证域 Ω_cert_all、总税单 T_total、准入 admit、组合证书 cert_all

1. Ω_cert_all ← Ω_state ∩ Ω_sim
2. T_sim   ← SCPC.T_sim
3. T_claim ← CEA.T_claim
4. if cert_SR = "sim2real_alert": T_claim += τ_sr·g_sr   // 现实差距也计入声明成本
5. T_total ← T_prior+T_diff+T_demo+T_proj+T_eth+T_clar+T_sim+T_claim
6. if CEA.FenceIllusion ∨ CEA.Overclaim ∨ cert_SR≠consistent:
7.     admit ← "reject"                          // 或 "hardware_handoff"
8. elif T_total > B_max:
9.     admit ← "reject"
10. else:
11.     admit ← "accept"
12. cert_all ← Sign(Ω_cert_all, T_total, B_max, cert_S, cert_C, cert_SR, all_hashes)
13. return Ω_cert_all, T_total, admit, cert_all
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| SCPC_Certify | O(\|D_cal\|·(C_sim + n_p)) | C_sim 为单步仿真开销；n_p 为参数维度，敏感度用伴随法可降至 O(C_sim) |
| CEA_Audit | O(\|F\|·Vol_cost + \|F\|·log\|F\|) | 单证书集合差；并集用扫描线/区间树，补集差一次 |
| S2RW_CrossCheck | O(\|Z_real\| + n_p^3) | 对齐比对线性；激励秩分解主导 |
| CCPA_Aggregate | O(1) | 集合交、加权求和 |
| **车载运行时增量** | **O(C_sim·n_p)**（在线 SCPC 采样） | 仿真可在离线做，在线只做敏感度与查表；S2RW 周期性 |

## 4. 正确性论证

**公理 A77（仿真不可写入硬底线）**：对任意仿真器 \(\hat f_{sim}\) 与参数 \(p_{sim}\)，(i) 真实物理硬约束 \(\Pi_{phys}\)、伦理硬约束 \(\Pi_{eth}\)、差分硬约束 \(\varepsilon_{diff}\) 均不可被 \(d_{max}\)、\(\varepsilon_{sim}\) 或 \(\rho_{param}\) 覆盖；(ii) 仿真证书 cert_S 只能作为**条件性证据**进入认证，不能替代 \(\Pi_{phys}\)。理由：若允许软约束参数改写硬底线，等价于承认「把弹簧调硬一点就改写了碰撞物理」，这是把「罚函数的价码」偷换成「约束的存在」。

**命题 122（软约束穿透-认证可靠性界）**：设 MuJoCo 接触用正则化互补模型，稳态穿透 \(d_{ss}=\phi(\text{load};\,p_{sim})\) 随 `solref`/`solimp` 变化。若 cert_S 在 \((d_{max},\varepsilon_{sim},\Delta t_{max})\) 下签发，则真实物理不越界要求 \(d_{ss}\le d_{max}\) 且参数敏感度 \(\rho_{param}\le\rho_{max}\)。若 \(\rho_{param}>\rho_{max}\)，则存在参数扰动 \(\Delta p\) 使同一轨迹在真实/另一参数下穿透超限，即「软约束幻觉」。证明：由中值定理，\(\Delta d_{ss}\approx (\partial d_{ss}/\partial p)\Delta p\)；当敏感度上界被突破，证书对参数不再稳健。∎

**命题 123（权利要求-使能覆盖不等式与篱笆影子）**：对证书组合 \(\mathcal F=\{c_k\}\)，若每张证书仅被证据 \(E_k\) 使能，则任何 \(x\in S_k\setminus E_k\) 无保证；且 \(\mathrm{Vol}(\cup_k S_k)\le\sum_k\mathrm{Vol}(S_k)\)，故增加窄而重叠的声明不必然扩大并集。若 \(S_{core}\setminus\cup_k S_k\ne\varnothing\)，则「篱笆完备」是错觉，\(T_{claim}\) 中补集项必须为正。证明：测度的次可加性与集合差定义直接给出；对补集逐点检验即得反例。∎

**命题 124（sim2real 差距的可辨识性）**：设仿真器参数 \(p_{sim}\) 与 cert_S 同源（同一管线决定），则仅凭仿真内部数据，\(g_{sr}\) 不可辨识。若存在非仿真证人 \(W_{real}\)，其误差界为 \(\varepsilon_w\)、激励秩 \(\ge r_{exc}\)，且 \(g_{sr}>\varepsilon_w+\varepsilon_{sim}\)，则 S2RW 必检出。若 \(g_{sr}\le\varepsilon_w+\varepsilon_{sim}\)，存在「仿真-现实联合盲区」。证明：同源时 \(g_{sr}\) 与参数扰动共线，落于观测零空间；独立证人下由三角不等式给出下界 \(g_{sr}-\varepsilon_w\)，超过 \(\varepsilon_{sim}\) 即触发阈值。∎

**定理 23（软约束-权利要求双域认证可靠性）**：若 (i) SCPC 按命题 122 认证 \(\Omega_{sim}\)；(ii) CEA 对每张证书强制 \(S_c\subseteq E_c\) 且补集 \(L_{tail}=\varnothing\)（或已显式接管）；(iii) S2RW 按命题 124 验证 \(g_{sr}\le\varepsilon_{sr}\)；(iv) CCPA 聚合且 \(T_{total}\le B_{max}\)。则部署系统满足：(a) 真实物理越界概率 \(\le\delta_{phys}\)；(b) 无未申报的过度声明区；(c) sim2real 检出率 \(\ge1-\delta_{sr}\)；(d) 组合外/辖区外拒绝或接管概率 \(=1\)。证明：(a) 由命题 122 的穿透-敏感度界；(b) 由 CEA 的 \(S_c\subseteq E_c\) 与补集审计；(c) 由命题 124 的检测界；(d) 由 CCPA 的准入逻辑与 A77。∎

**硬门 61（仿真-权利要求双域认证）**：任何仿真来源证书必须经 SCPC → CEA → S2RW → CCPA 链式校验；cert_all = Sign(Ω_sim, d_max, ε_sim, ρ_param, β_min, j_target, ε_sr, B_max, all_hashes)；仿真税 \(T_{sim}\) 与声明税 \(T_{claim}\) 不可压缩；仿真器参数与证书 claim 不得由同一管线同时决定；篱笆必须提交**补集清单**并逐项审计，禁止以声明条目数替代并集覆盖。

## 5. 实验设计

- **SCPC 软约束认证**：
  - (gk) `solref`/`solimp` 扫描：固定负载，扫接触刚度/阻尼，测稳态穿透 \(d_{ss}\) 与证书通过率，验证命题 122。
  - (gl) 时间步/求解容差实验：仅改 \(\Delta t\) 与 solver tolerance，测同一轨迹的 cert_S 是否翻转，暴露「数值假安全」。
  - (gm) 参数敏感度攻击：在 \(\rho_{param}\) 边界注入对抗参数，测 sensitivity bound 的保守性。

- **CEA 权利要求审计**：
  - (gn) 使能比矩阵：构造 \(S_c\) 宽、\(E_c\) 窄的证书，扫 \(\beta_{min}\)，测过度声明检出率与 \(T_{claim}\)。
  - (go) 篱笆影子实验：用 N 张城市/高速/雨天窄证书包住缺失的施工区长尾，比较「条目数」与「并集覆盖率」的误导幅度；验证命题 123。
  - (gp) 辖区外推：同一证书在 \(j\ne j_{target}\) 下重放，测 jurisdiction tax 与拒绝率。

- **S2RW 独立见证**：
  - (gq) 实车/试验场对比：MuJoCo 轨迹 vs 实车激振，扫 \(g_{sr}\)，开闭 \(W_{real}\)，验证命题 124。
  - (gr) 激励秩消融：仅直线/仅低速/含侧滑与急弯，测 Rank(R) 与 \(g_{sr}\) 可辨识性。

- **CCPA 组合与耦合**：
  - (gs) 证书组合压力：扫 (τ_sim, τ_claim, τ_jur, τ_comp)，测 \(T_{total}\)、准入率、篱笆告警率。
  - (gt) 专利丛林/审计预算：模拟大量重叠声明，测审计耗时与 CCPA 是否退化为「数条目」。
  - (gu) 长尾 8h 测试（隧道+暴雨+施工区+传感器污损），对比 v31~v36，测穿透超限率、sim2real 距离、过度声明率、接管率。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R256 | 为让仿真通过而软化 `solref`/`solimp`（把「撞穿」调成「很贵的穿透」） | SCPC 固化 \(d_{max}\) 与参数白名单；参数敏感度 \(\rho_{param}\) 强制上界；对抗参数校准集 |
| R257 | 证书 claim 宽度被营销/监管话术撑大，证据未同步 | CEA 强制 \(S_c\subseteq E_c\)；过度声明税 \(T_{claim}\)；证书附可机读证据掩码 |
| R258 | 专利篱笆错觉：大量窄证书让审计者误以为全覆盖 | 只认并集覆盖；强制提交 \(L_{tail}=S_{core}\setminus\cup S_k\) 补集清单并逐项审计 |
| R259 | S2RW 的「实车证人」本身含同一仿真模型（硬件在环复用） | 证人准入：物理原理与仿真不同源；要求真实激励秩 \(r_{exc}\)；披露模型复用谱系 |
| R260 | 证书组合过大导致审计/自由实施分析不可判定（专利丛林） | 声明预算 \(B_{claim}\) 与重叠上限；证书规范化图；超限触发 ThicketAlert/接管 |

**本轮最大风险**：**软约束-权利要求双域同源共谋盲区**——当 MuJoCo 的 `solref`/`solimp` 容差、证书 claim 的宽度、以及「实车证人」的模型复用都由同一管线决定时，仿真用「穿透很贵」证明「不会穿透」，权利要求用「一圈窄实施例」暗示「全场景覆盖」，S2RW 再用含同源模型的硬件在环补上最后一枚印章。系统最终持有的是一份**自我授权、篱笆漂亮、审计链完备的安全专利**，而它真正的核心长尾——没人上过真实物理验证的那块——恰好落在所有声明的补集里。

**结尾一句话**：本轮最大的风险是——当仿真器的弹簧刚度、证书的权利要求、以及「独立」实车见证都由同一批人写进同一本说明书时，\(\Omega_{sim}\cap\Omega_{claim}\) 会用「软约束通过 + 篱笆完备」的假象，把「从未真正验证过」的物理长尾，签成一张自我授权的安全专利。
<!-- ARTIFACT:END -->
