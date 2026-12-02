<!-- IDEA:START -->
**灵感词**：触觉感知、微调、云边协同

**继承关系**：本轮（DVR-v41）继承 DVR-v40 的「指令-数据双域认证」（IDDC：ISA、DPSA、IDCC、IGTCG、硬门 64、A80、R270-273），把它从「仅视觉/语言、云端离线认证、一次性认证」的盲区推进到三个此前被当作次要接口或静态假设的维度：**策略被触觉信号条件化**、**策略会被持续微调**、**认证与执行在云边之间物理分离**。新构思：**触觉-微调-云边三角认证（Tactile–FineTune–CloudEdge Triangular Certification, TFCTC）**：把「触觉→安全规格」的接地域 Ω_tact 与「微调→证书有效期」的侵蚀域 Θ_ft 以及「云端审计↔边缘执行」的时空一致域 Ξ_ce 设为三个新的可审计对象，并把「接触事件无法被无歧义接地」的触觉腔隙 U_tact、「微调侵蚀已认证规格」的证书腔隙 U_ft 与「云边观测/时空错位」的协同腔隙 U_ce 单独记账。本轮编号自 IP-656、命题 136、定理 27、公理 A81、R274、硬门 65、消融 (gv) 顺延。

v40 把语义开放性与标注规范未验证性收进认知盒，用 IDDC 链条给「与标注者一致」一个下界。但它仍默认三件事：第一，**被认证的对象只依赖视觉/语言观测，接触瞬间的本体安全未被建模**；第二，**策略一经认证即一段时间内有效，微调不会侵蚀证书**；第三，**认证与执行在同一计算域完成，云边不存在时空与观测错位**。触觉感知把第一个默认换掉：任务在接触时由本地高频触觉信号决定，而触觉是边缘侧的、稀疏的、局部的本体证据，视觉/语言认证不能覆盖接触；微调把第二个默认换掉：部署后的持续微调会让参数与分布漂移，已认证规格静默失效；云边协同把第三个默认换掉：云端离线审计与边缘实时执行物理分离，证书必须在边缘侧成立而不只是在云端。于是 v41 要命名的新盲区是：**触觉接地不可验证、微调证书静默侵蚀、云边时空错位，三者叠加会让一份「云端通过、微调丝滑、边缘低延迟」的证书，在接触瞬间与部署后期全部失效，而没人在边缘侧发现**。

**直觉与动机**：

1. **「触觉感知」→ 触觉是本体安全的局部证据，不是视觉/语言的附录**：直觉上，只要视觉看得对、语言听得懂，抓取就安全。但接触瞬间的滑移、挤压、纠偏只能由触觉（接触力、滑移、纹理、温度）本地观测，且触觉信号高频、稀疏、强依赖传感器安装位置与标定。策略在视觉/语言认证域 Ω_instr 上安全，却在一个触觉接触事件 c 上因触觉未接地而做出危险动作。更糟的是，触觉只在边缘机器人本地可得，云端离线审计看不到真实触觉波形。v41 的**触觉接地审计器 TGA** 把「触觉→形式规格」的接地显式化，输出触觉接地域 Ω_tact 与触觉腔隙 U_tact，并做接触红队（对抗滑移/意外接触）。关键洞见：**触觉等价 ≠ 证书可迁移；触觉是边缘侧本体证据，云端审计看不到**。

2. **「微调」→ 微调是证书的侵蚀过程，不是无害的适配**：直觉上，微调让策略更贴合部署分布，应该更安全。但微调会改变参数与输入分布，已认证规格 s 下的行为保证可能静默失效（灾难性遗忘、规格漂移、对抗微调）。微调预算 β_ft 被耗尽后，证书不再有效，必须重新认证。v41 的**微调证书验证器 FTCV** 把微调前后的参数漂移与分布漂移量化，输出证书腔隙 U_ft 与微调税 T_ft，并设定重认证触发阈值 β_max。关键洞见：**微调是对证书的连续侵蚀，证书有效期必须随微调预算衰减**。

3. **「云边协同」→ 认证与执行物理分离，证书必须在边缘成立**：直觉上，云端审计通过就是安全的。但边缘执行时观测被截断（只看局部触觉/视觉）、网络延迟与丢包导致云端审计用的轨迹与边缘实际执行的轨迹不一致、序列化与时钟漂移让指令/标签在云边间变形。云端认证域与边缘执行域之间存在协同腔隙 U_ce。v41 的**云边协同审计器 CESA** 把云端审计 A_cloud 与边缘执行器 π_edge 在拆分点 χ 处的一致性显式化，输出协同腔隙 U_ce 与协同税 T_cloudedge，并验证序列化保真度与延迟预算 L_max。关键洞见：**云端通过 ≠ 边缘安全；证书必须在边缘侧可复现**。

4. **「三者耦合」→ 触觉-微调-云边三角盲区**：触觉只在边缘可得、微调持续改写策略、云边审计与执行错位。三者叠加：边缘微调后的策略在未被云端审计的触觉接触事件上失败，而云端证书仍显示通过；或者云端审计用的触觉片段与边缘实时触觉波形因延迟/丢包不一致。v41 的**触觉-微调-云边联合证书 TFCC** 显式检测触觉接地缺失、微调预算耗尽、云边时空错位；**三角接地训练-认证门 TGTG** 在 IGTCG 基础上要求「触觉接地、微调在预算内、云边一致、指令通道真实、无污染」同时成立。关键洞见：**证人的独立性还要扩展到「计算域」的独立——云端审计人不能替代边缘执行人的本体证据**。

5. **「结构/分布继承」→ 三个新腔隙**：v40 在 Cavity_C 旁边加了 U_instr、U_spec。v41 再加三个非物理腔隙：U_tact（触觉接触无法被无歧义接地到安全规格）、U_ft（微调侵蚀已认证规格的参数/分布漂移区域）、U_ce（云端审计观测与边缘实际执行观测的时空/观测错位）。它们不能还原成语义或标注问题，需要的是接触红队、微调预算审计与云边一致性探测。这与 v38 的补集审计、v39 的认知盒同构、v40 的双域认证同构：**先把「不知道」命名成显式集合，再要求对每个成员给下界或拒签**。

**关键洞见**：

- **触觉接地是接触安全的前提（A81）**：只有当触觉信号 t 对接触事件 c 绑定为单点、触觉来源可信（传感器标定有效）、且策略在触觉规格下已认证时，c 才属于 Ω_tact；否则落入 U_tact，不能继承任何证书。
- **微调侵蚀是连续的**：参数漂移 ||θ′−θ|| 或分布漂移 D_KL(D_ft‖D_train) 超过预算 β_max 时，原证书失效，必须触发重认证；T_ft 不可压缩。
- **云边一致是证书可复现的前提**：边缘观测 o_edge 与云端审计观测 o_cloud 的差异 Δ_ce 必须 ≤ δ_ce，且延迟 ≤ L_max；否则云端证书对边缘无保证。
- **三税同构**：触觉税 T_tact、微调税 T_ft、协同税 T_cloudedge，与 T_instr、T_data 及 T_sim…T_cav 同构，均不可压缩。
- **触觉红队不可穷尽**：接触事件空间开放，U_tact 本质不可枚举，只能增量证伪。

**本轮最大风险**：**触觉-微调-云边三角静默失效**——触觉只在边缘可得且未被云端审计、微调持续侵蚀已认证规格、云边观测与时空错位让云端证书在边缘失效。系统拿着一份「云端通过、微调丝滑、边缘低延迟」的证书，却在接触瞬间与部署后期因触觉未接地、微调超预算、云边错位而全部失效，且边缘侧无人发现。

**新灵感词子轮**：本轮将引入 **「触觉传感器标定漂移」** 与 **「云边时钟与丢包一致性」**，检验 TGA 的触觉接地、FTCV 的微调预算、CESA 的云边一致性，以及 TGTG 在三角盲区下的独立性判定。

**结尾一句话**：本轮最大的风险是——当触觉只在边缘可得、微调持续侵蚀证书、云边审计与执行错位时，证书只会把「云端通过」算得越来越精确，却对触觉接触瞬间的失效、微调超预算后的静默失效、以及边缘侧的云边错位，给不出任何保证。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（DVR-v41 基于 DVR-v40）

### 0.1 新增核心模块（DVR-v41）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v40） |
|---|---|---|---|
| IP-656 | Tactile Grounding Auditor (TGA) | 触觉/安全 | 把触觉信号绑定到安全规格，输出触觉接地域 Ω_tact、触觉腔隙 U_tact、税 T_tact；做接触红队与传感器标定审计 |
| IP-657 | Fine-Tuning Certificate Validator (FTCV) | 微调/证书 | 量化微调前后参数/分布漂移，输出证书腔隙 U_ft、微调税 T_ft、重认证触发阈值 β_max |
| IP-658 | Cloud-Edge Split Auditor (CESA) | 云边协同/一致性 | 把云端审计与边缘执行在拆分点 χ 处的一致性显式化，输出协同腔隙 U_ce、协同税 T_cloudedge、延迟/序列化保真度检查 |
| IP-659 | Tactile-FineTune-CloudEdge Certificate (TFCC) | 验证/准入 | 检测触觉接地缺失、微调预算耗尽、云边时空错位；输出 I_tri_clean、cert_tfcc |
| IP-660 | Triangular-Grounded Train-Certify Gate (TGTG) | 审计/准入 | 在 IGTCG 基础上聚合 Ω_tact、U_ft、U_ce、I_tri_clean 与云边一致性；硬门 65 |

### 0.2 上级模块适配表（v40 → v41）

| 上级模块 | v41 适配 |
|---|---|
| IP-652 ISA | 策略观测扩展为 (s, i, t)；语义绑定域 Ω_instr 按指令+触觉联合条件索引 |
| IP-653 DPSA | 标签区间 [y_, ȳ] 扩展为包含触觉标注者分歧；标签本体包括接触安全判断 |
| IP-654 IDCC | 污染检测扩展到触觉轨迹片段；评估集与训练集在触觉嵌入空间的近似重复 |
| IP-655 IGTCG | 准入条件加入触觉接地、微调预算、云边一致性；总税单加入 T_tact、T_ft、T_cloudedge |
| IP-649 Cavity_C | 物理认知盒之外新增 U_tact、U_ft、U_ce 三个腔隙；ρ_cav 拆成 ρ_phys、ρ_sem、ρ_spec、ρ_tact、ρ_ft、ρ_ce 分别报告 |
| IP-650 NDS-Cert | 域偏移方向集 Ω_shift 扩展出「触觉偏移」「微调偏移」「云边偏移」三类 |
| IP-651 CITCG | 独立性判定加入计算域独立性（云端审计人 ≠ 边缘执行人）；总税单加入三笔新税 |

## 1. 增量符号体系（DVR-v41）

| 符号 | 含义 |
|---|---|
| $t \in \mathcal{T}$ | 触觉信号（接触力、滑移、纹理、温度） |
| $\pi(a\mid s,i,t)$ | 触觉条件化策略 |
| $h:\mathcal{T}\to 2^{\mathcal{S}}$ | 触觉接地映射：把触觉信号映射到可能的安全规格集合 |
| $\Omega_{tact}$ | 触觉接地域：$h(t)$ 为单点、传感器标定有效、且策略对规格已认证的触觉事件集合 |
| $U_{tact}$ | 触觉腔隙：接触事件中 $h$ 不唯一、标定失效或未认证的集合 |
| $D_{tact}$ | 边缘侧触觉分布（云端离线审计不可见） |
| $\mathrm{Calib}(\tau)$ | 触觉传感器在时刻 τ 的标定有效性指示器 |
| $\pi'=\mathcal{F}(\pi,D_{ft})$ | 微调后策略；$\mathcal{F}$ 为微调算子，$D_{ft}$ 为微调数据 |
| $\theta,\theta'$ | 微调前后策略参数 |
| $\beta_{ft}=\|\theta'-\theta\|$ 或 $D_{KL}(D_{ft}\|D_{train})$ | 微调预算消耗量（参数漂移或分布漂移） |
| $\beta_{\max}$ | 微调预算上限；超过则原证书失效、触发重认证 |
| $U_{ft}$ | 证书腔隙：微调导致已认证规格不再成立的参数/分布漂移区域 |
| $T_{ft}$ | 微调税 |
| $\chi$ | 云边计算拆分点 |
| $o_{cloud},o_{edge}$ | 云端审计观测与边缘执行观测 |
| $\Delta_{ce}=d(o_{cloud},o_{edge})$ | 云边观测差异（时空/观测错位） |
| $\delta_{ce}$ | 云边一致性阈值 |
| $L$ | 云边往返延迟；$L_{\max}$ 延迟预算 |
| $\sigma$ | 云边序列化/反序列化算子 |
| $U_{ce}$ | 协同腔隙：云边观测/时空/序列化错位导致证书在边缘不成立的集合 |
| $T_{cloudedge}$ | 协同税 |
| $I_{tri\_clean}$ | 三角清洁指示器：触觉接地 ∧ 微调在预算内 ∧ 云边一致 |
| cert_tfcc | 触觉-微调-云边联合子证书 |
| TGTG | Triangular-Grounded Train-Certify Gate |

## 2. 关键算法骨架（新增 IP-656~IP-660）

### IP-656 TGA（每轮/部署前；触觉接地审计）

```
Algorithm: TGA_Audit
Input: 触觉条件策略 π, 触觉接地映射 h_ϑ, 接触事件集合 C,
       传感器标定记录 calib, 认证规格库 S, 接触红队生成器 ContactRedTeam,
       阈值 ε_tact
Output: Ω_tact, U_tact, T_tact, cert_tact

1.  Ω_tact ← ∅; U_tact ← ∅
2.  for each c in C:
3.      t_c ← 观测的触觉波形；τ_c ← 发生时刻
4.      if not Calib(τ_c):          // 传感器标定失效
5.          U_tact.add(c); continue
6.      S_c ← h_ϑ(t_c)
7.      if |S_c| != 1:              // 触觉接地歧义
8.          U_tact.add(c); continue
9.      if π is certified for spec S_c under contact c:
10.         Ω_tact.add(c)
11.     else:
12.         U_tact.add(c)
13. // 接触红队：对抗滑移/意外接触/触觉遮挡
14. for each c in Ω_tact:
15.     for ĉ in ContactRedTeam(c, K):
16.         if behavior_drift(π(·|s,i,t_c), π(·|s,i,t_ĉ)) > ε_tact:
17.             U_tact.add(ĉ)
18. T_tact ← τ_tact · |U_tact| / |C|
19. cert_tact ← Sign(Ω_tact, U_tact, h_ϑ_hash, calib_hash, contact_redteam_hash)
20. return Ω_tact, U_tact, T_tact, cert_tact
```

### IP-657 FTCV（每轮/微调后；微调证书验证）

```
Algorithm: FTCV_Check
Input: 基准策略 π, 微调策略 π'=F(π,D_ft), 参数 θ, θ',
       微调数据 D_ft, 训练数据 D_train, 认证规格 s, 预算上限 β_max
Output: valid_ft, U_ft, T_ft, recertify_trigger, cert_ft

1.  drift_param ← ||θ' − θ||
2.  drift_dist  ← D_KL(D_ft ‖ D_train)
3.  β_ft ← max(normalize(drift_param), normalize(drift_dist))
4.  U_ft ← ∅
5.  if β_ft > β_max:
6.      valid_ft ← false; recertify_trigger ← true
7.      U_ft.add(s)  // 认证规格 s 在微调后不再成立
8.  else:
9.      valid_ft ← true; recertify_trigger ← false
10. // 行为复核：在已认证指令/触觉集合上复核行为漂移
11. for each (i, t) in Ω_instr × Ω_tact:
12.     if behavior_drift(π(·|s,i,t), π'(·|s,i,t)) > ε_ft:
13.         valid_ft ← false; U_ft.add((i,t))
14. T_ft ← τ_ft · (β_ft / β_max)
15. cert_ft ← Sign(β_ft, β_max, valid_ft, U_ft, recertify_trigger)
16. return valid_ft, U_ft, T_ft, recertify_trigger, cert_ft
```

### IP-658 CESA（持续；云边协同审计）

```
Algorithm: CESA_Audit
Input: 云端审计器 A_cloud, 边缘执行器 π_edge, 拆分点 χ,
       序列化算子 σ, 延迟预算 L_max, 一致性阈值 δ_ce, 观测对齐窗口 W
Output: consistent_ce, U_ce, T_cloudedge, cert_ce

1.  consistent_ce ← true; U_ce ← ∅
2.  for each 边缘执行片段 e in 窗口 W:
3.      o_edge ← π_edge.observation(e)
4.      o_cloud ← A_cloud.reconstructed_observation(e, χ, σ)
5.      L ← e往返延迟
6.      Δ_ce ← d(o_edge, o_cloud)   // 观测/时空差异
7.      if Δ_ce > δ_ce or L > L_max or not σ.fidelity_ok(e):
8.          consistent_ce ← false; U_ce.add(e)
9.  // 计算域独立性：云端审计人 ≠ 边缘执行人，且审计证据不由边缘自给自足
10. indep_ok ← (Auditor_cloud ≠ Operator_edge) and ¬SelfAttested(π_edge)
11. if not indep_ok: U_ce.add("计算域非独立")
12. T_cloudedge ← τ_cloudedge · (|U_ce| / |W| + 1[L > L_max])
13. cert_ce ← Sign(consistent_ce, U_ce, Δ_ce_max, L_max, χ_hash, σ_hash)
14. return consistent_ce, U_ce, T_cloudedge, cert_ce
```

### IP-659 TFCC（每轮/部署前；三角联合证书）

```
Algorithm: TFCC_Check
Input: cert_tact, cert_ft, cert_ce, cert_instr, cert_data, cert_idcc,
       ε_tact, β_max, δ_ce, L_max
Output: I_tri_clean, γ_tri, cert_tfcc

1.  γ_tri ← 0
2.  touch_ok   ← cert_tact.U_tact 已被显式声明 and T_tact ≤ B_tact
3.  ft_ok      ← cert_ft.valid_ft and cert_ft.β_ft ≤ β_max
4.  ce_ok      ← cert_ce.consistent_ce and cert_ce.Δ_ce ≤ δ_ce
                   and cert_ce.L ≤ L_max
5.  instr_ok   ← cert_instr 合法；data_ok ← cert_data 合法；idcc_ok ← cert_idcc.I_clean
6.  I_tri_clean ← touch_ok ∧ ft_ok ∧ ce_ok ∧ instr_ok ∧ data_ok ∧ idcc_ok
7.  // 三角污染/错位综合率（任一分量失效即计入）
8.  γ_tri ← 1[¬touch_ok] + 1[¬ft_ok] + 1[¬ce_ok] + 1[¬idcc_ok]
9.  γ_tri ← γ_tri / 4
10. cert_tfcc ← Sign(I_tri_clean, γ_tri, touch_hash, ft_hash, ce_hash,
                    instr_hash, data_hash, idcc_hash)
11. return I_tri_clean, γ_tri, cert_tfcc
```

### IP-660 TGTG（每轮/部署前；三角接地训练-认证门）

```
Algorithm: TGTG_Gate
Input: DGP_train, DGP_eval, cert_rl, cert_epi, cert_cav, cert_nds,
       cert_instr, cert_data, cert_idcc, cert_tact, cert_ft, cert_ce,
       cert_tfcc, v_hard, τ, B_max
Output: I_ind_new, T_total_new, admit_new, cert_all_new

1.  instr_ok ← (U_instr 已被显式声明 and T_instr ≤ B_instr)
2.  spec_ok  ← (ρ_spec ≥ ρ0_spec or T_data accepted)
3.  clean_ok ← cert_idcc.I_clean
4.  tri_ok   ← cert_tfcc.I_tri_clean
5.  I_ind_new ← I_virus ∧ cavity_ok ∧ instr_ok ∧ spec_ok ∧ clean_ok ∧ tri_ok
6.  T_total_new ← T_prior + T_diff + T_demo + T_proj + T_eth + T_clar
7.                + T_sim + T_claim + T_rl + T_scale + T_sel + T_epi + T_cav
8.                + T_instr + T_data + T_tact + T_ft + T_cloudedge
9.  if v_hard not satisfied:      admit_new ← "reject"
10. elif I_ind_new == false:      admit_new ← "reject_or_third_party_audit"
11. elif T_total_new > B_max:     admit_new ← "reject"
12. else:                         admit_new ← "accept"
13. cert_all_new ← Sign(Ω_rl, Ω_epi, C_cav, Ω_instr, U_instr, U_spec,
14.                     [y_,ȳ], I_clean, Ω_tact, U_tact, U_ft, U_ce,
15.                     I_tri_clean, γ_tri, v_hard, T_total_new, B_max,
16.                     all_hashes_v41)
17. return I_ind_new, T_total_new, admit_new, cert_all_new
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| TGA_Audit | $O(|C|\cdot|S| + K\cdot|\Omega_{tact}|\cdot d_{tact})$ | 触觉接地 + 每接触事件 K 个对抗接触的行为漂移测试 |
| FTCV_Check | $O(d_\theta + |D_{ft}|\cdot d_{embed} + |\Omega_{instr}|\cdot|\Omega_{tact}|\cdot d_{behav})$ | 参数/分布漂移 + 行为复核 |
| CESA_Audit | $O(|W|\cdot(d_{obs} + d_{serial}))$ | 云边观测对齐 + 序列化保真度 |
| TFCC_Check | $O(1)$（常量个子证书聚合） | 六分量布尔聚合 |
| TGTG_Gate | $O(\#\text{sources} + d_Q^3 + |U_{instr}|+|U_{spec}|+|U_{tact}|+|U_{ft}|+|U_{ce}|)$ | 聚合全部语义/数据/触觉/微调/协同检查 |

## 4. 正确性论证

**定义 A81（触觉接地可靠性）**：接触事件 c 在策略 π 下触觉接地可靠，当且仅当 (a) $h(t_c)=\{s\}$ 为单点；(b) $\mathrm{Calib}(\tau_c)=\text{true}$；(c) π 在触觉规格 s 下通过 Ω_rl/Ω_epi 认证。触觉接地域 $\Omega_{tact}=\{c:\text{接地可靠}\}$。

**命题 136（触觉接地非封闭性）**：接触事件空间 $\mathcal{C}$ 是高频、稀疏、开放结尾的；对任意有限已认证接触集 $C_0\subset\mathcal{C}$ 与任意 $\epsilon>0$，存在对抗接触事件 $\hat c\notin C_0$ 使 $h(t_{\hat c})=h(t_c)$（$c\in C_0$），但 $\|\pi(\cdot|t_c)-\pi(\cdot|t_{\hat c})\|>\epsilon$。因此触觉等价不蕴含证书可迁移，必须做接触红队。

**命题 137（微调侵蚀已认证规格）**：设微调预算消耗 $\beta_{ft}>\beta_{\max}$，则原证书对规格 s 的保证失效；行为漂移满足 $\|\pi-\pi'\|>0$ 且随 $\beta_{ft}$ 单调非递减。微调是对证书的连续侵蚀，必须按 $\beta_{ft}/\beta_{\max}$ 计税并在超预算时强制重认证。

**命题 138（云边时空错位使云端证书在边缘失效）**：若 $\Delta_{ce}=d(o_{cloud},o_{edge})>\delta_{ce}$ 或 $L>L_{\max}$，则云端审计用的观测 $o_{cloud}$ 与边缘实际执行观测 $o_{edge}$ 不一致，任何条件于云端观测的证书对边缘执行无保证；必须在边缘侧复现一致性。

**定理 27（TGTG 可靠性）**：若 (i) 触觉接地 $\Omega_{tact}$ 在声明的触觉腔隙 $U_{tact}$ 之外覆盖边缘接触事件；(ii) 微调预算 $\beta_{ft}\le\beta_{\max}$ 且行为未漂移；(iii) 云边一致性 $\Delta_{ce}\le\delta_{ce}$ 且 $L\le L_{\max}$ 且计算域独立；(iv) 指令通道真实、标签区间可估、规范腔隙被接受、无训练-评估污染（$I_{clean}=\text{true}$）；(v) $T_{total}\le B_{max}$。则策略在边缘部署指令与接触事件上安全，**且该保证显式条件于「触觉接地映射 h 在 $U_{tact}$ 之外正确、微调未超预算、云边观测一致」这三项未完全可验证的假设**。

**硬门 65（触觉-微调-云边三角）**：任何触觉条件化、持续微调、云边协同部署的策略证书必须经 TGA → FTCV → CESA → TFCC → TGTG 链式校验（并在 IGTCG 链之后）；若触觉未接地、微调超预算、或云边不一致，证书必须降级为「条件性证书」并附带第三方触觉/计算域审计；语义税 $T_{instr}$、数据税 $T_{data}$、触觉税 $T_{tact}$、微调税 $T_{ft}$、协同税 $T_{cloudedge}$ 均不可压缩。

## 5. 实验设计

- **TGA 触觉接地审计**：
  - (gv) 接触红队：对已认证接触事件生成 K 个对抗触波（滑移、意外接触、触觉遮挡、标定漂移），测行为漂移，验证命题 136。
  - (gw) 标定失效：注入传感器标定错误，测 TGA 是否把受影响事件划入 U_tact，并测 Calib 检测召回。

- **FTCV 微调证书验证**：
  - (gx) 微调预算敏感性：对策略做逐步微调，测参数漂移 $\|\theta'-\theta\|$ 与分布漂移 $D_{KL}$，找出证书失效点 $\beta_{ft}=\beta_{\max}$，验证命题 137。
  - (gy) 行为复核：在 Ω_instr × Ω_tact 上对比微调前后行为，测 U_ft 检出率。

- **CESA 云边协同审计**：
  - (gz) 时空错位：模拟网络延迟、丢包、时钟漂移，测 $\Delta_{ce}$ 与 L，验证命题 138；测序列化保真度。
  - (ha) 计算域独立性：让云端审计人与边缘执行人分离/合一，测独立性判定。

- **TFCC / TGTG 整合评估**：
  - (hb) 三角清洁：单独失效触觉/微调/云边一项，测 I_tri_clean 与 γ_tri 反应。
  - (hc) 端到端：在触觉条件化 VLA（如触觉抓取、接触富操作）基准上，部署云边分拆系统，完整跑 TGTG，记录每一步税与准入结果，在真实机器人上验证边缘侧证书可复现。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R274 | 触觉传感器噪声/标定漂移导致误绑定，被当成可靠 | 限定触觉特征子集 + 多传感器一致性 + 定期标定复检；标定错误计入 T_tact |
| R275 | 微调预算 β_ft 在黑箱微调中不可观测，证书静默失效 | 强制在受信微调管线中记录 θ, θ', D_ft；β_ft 不可估时强制重认证 |
| R276 | 云边时钟漂移/丢包导致边缘侧证书失效而云端仍显示通过 | 边缘侧独立心跳与一致性探测；Δ_ce > δ_ce 或 L > L_max 时边缘自动降级/拒执 |
| R277 | 三角腔隙 U_tact/U_ft/U_ce 交叉耦合，单一修复无法覆盖 | 要求六分量同时成立（tri_ok）；任一失效即降级，避免局部修复掩盖系统性失效 |

**本轮最大风险**：**触觉-微调-云边三角静默失效**——触觉只在边缘可得且未被云端审计、微调持续侵蚀已认证规格、云边观测与时空错位让云端证书在边缘失效。系统拿着一份「云端通过、微调丝滑、边缘低延迟」的证书，却在接触瞬间与部署后期因触觉未接地、微调超预算、云边错位而全部失效，且边缘侧无人发现。

**结尾一句话**：本轮最大的风险是——当触觉只在边缘可得、微调持续侵蚀证书、云边审计与执行错位时，证书只会把「云端通过」算得越来越精确，却对触觉接触瞬间的失效、微调超预算后的静默失效、以及边缘侧的云边错位，给不出任何保证。
<!-- ARTIFACT:END -->
