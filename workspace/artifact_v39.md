## 0. 增量定位与继承关系（在 DVR-v38 的 IP-644~IP-647 基础上扩展）

### 0.1 新增核心模块（DVR-v39）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v38） |
|---|---|---|---|
| IP-648 | Anomaly Base-Rate Auditor (ABRA) | 检测/统计 | 用异常率 \(\pi\)、告警预算 \(\beta\)、固定工作点 \(\mathrm{TPR}/\mathrm{FPR}\) 取代「AUC/零告警」；给出未告警尾部下界 \(M_{und}\ge(\pi-\beta)_+\) 与异常税 \(T_{anom}\)；输出 \(\Omega_{anom}\)、cert_anom |
| IP-649 | Culture-Norm Index Auditor (CNIA) | 规范/认证 | 把规范原子集 \(N(c)\)、翻译映射 \(\varphi_{c0\to c}\)、文化卡与测度比 \(C(c_0,c)\) 设为可审计对象；识别不可通约强制原子；输出 \(\Omega_{cult}\)、cert_cult |
| IP-650 | Anomaly-Norm Coupling Auditor (ANCA) | 检测/规范 | 把「统计异常 \(a\)」×「规范越界 \(n\)」分成四格；显式记账统计正常但规范越界的盲格 \(m_{10}\) 与「文化适应导致的告警抑制」\(gap_{supp}\)；输出 cert_norm |
| IP-651 | Cross-Cultural Transfer Gate (CCTG) | 审计/准入 | 判定文化卡/DGP/证人是否跨文化独立；聚合 cert_anom/cert_cult/cert_norm 与 v38 证书；新增 \(T_{anom},T_{norm},T_{cult}\)，统一准入 |

### 0.2 上级模块适配表（v31 + … + v38 → v39）

| 上级模块 | v39 适配 |
|---|---|
| IP-644 RSSA | 尾部集 \(D_{rl}\) 由检测器 \(g\) 观测；必须同时报告 \(g\) 的 \(\mathrm{FPR}/\mathrm{FNR}\) 与未告警尾部质量 \(M_{und}\)，否则 CVaR 只是「被看见的 CVaR」 |
| IP-645 CSC | 部署测度升级为文化索引 \(Q_c\)；覆盖系数从 \(C(\pi,Q)\) 升级为 \(C(c_0,c)=\sup_s dQ_c/dQ_{c_0}\)，补集升级为 \(U(c_0,c)=\mathrm{supp}(Q_c)\setminus\mathrm{supp}(Q_{c_0})\) |
| IP-646 SCE | 选择偏差扩展到「检测器阈值在评估集上挑选」：阈值搜索 \(|Θ|\) 次也要记 \(b_{anom}\)；文化卡若参与阈值选择同样计入窥探 |
| IP-647 TCSG | 独立性从「训练/评估 DGP」扩展到「文化卡 + 标注者文化背景 + locale + 规范版本」；新增本地共同签发路径 |
| IP-642 S2RW | 见证独立性新增「文化证人」维度：标注者文化背景单一即视为不独立（TokenWitness） |
| IP-641 CEA | 证书 claim 的「全场景」升级为「文化 \(c\) 下的全场景」，\(S_c\subseteq E_c\cap\mathrm{supp}(P_{c})\) |
| IP-643 CCPA | 总税单并入 \(T_{anom},T_{norm},T_{cult}\)；补集审计对象新增「未告警尾部」与「规范盲格 \(m_{10}\)」 |
| IP-628 DPCA | 文化特定示范集若由本地单一标注者生成，标 `single_culture_annotator=true`，规范税上浮 |
| IP-635 CCR | 回滚条件新增「未告警尾部超限」「规范原子不可通约」「文化卡不独立」三类 |

## 1. 增量符号体系（DVR-v39）

| 符号 | 含义 |
|---|---|
| \(c\in\mathcal C\) | 文化/司法辖区索引；\(c_0\) 为源文化，\(c\) 为目标文化 |
| \(Q_c\) | 文化 \(c\) 下的部署测度（场景目录、运行日志、规范声明共同给出） |
| \(\ell_c\) | 文化 \(c\) 下的规范损失/越界代价函数 |
| \(N(c)\) | 文化 \(c\) 的规范原子集（优先权、个人空间、隐私、宗教禁忌等） |
| \(\le_N\) | 规范严重度偏序；\(\mathrm{sev}(n)\) 为原子严重度 |
| \(\varphi_{c_0\to c}:N(c_0)\rightharpoonup N(c)\) | 规范原子翻译映射（偏函数） |
| \(A\subseteq N(c_0)\) | 源证书实际量化到的规范原子子集 |
| \(I_{inc}=N(c)\setminus\varphi(A)\) | 目标文化中源证书未覆盖的强制原子（不可通约集） |
| \(\mathrm{Card}(c)\) | 文化卡：标注者文化背景、locale、规范版本、同意与溯源 |
| \(g_c:S\to\{0,1\}\) | 文化 \(c\) 下的异常检测器（分数 \(s_g\)、阈值 \(\theta\)） |
| \(a\in\{0,1\}\) | 统计异常标签；\(n\in\{0,1\}\) 为规范越界标签 |
| \(\pi_c=\Pr(a=1)\) | 异常率（基率）；\(\hat\pi_c\) 为其估计 |
| \(\beta_c\) | 告警预算：单位时间可处理的告警质量上限 |
| \(\mathrm{TPR}(\theta),\mathrm{FPR}(\theta)\) | 检测器工作点；\(\mathrm{FNR}=1-\mathrm{TPR}\) |
| \(\mathrm{prec}\) | 告警精度 \(\Pr(a=1\mid g=1)\) |
| \(M_{und}\) | 未告警异常质量下界：\(M_{und}=\max(0,\pi_c-\beta_c)\) |
| \(m_{ij}\) | 四格质量：\(m_{ij}=\Pr(a=i,n=j)\)，\(i,j\in\{0,1\}\) |
| \(m_{10}\) | 统计正常但规范越界的盲格质量 |
| \(gap_{supp}\) | 文化适应导致的告警抑制量：\(\mathrm{AlarmRate}_{before}-\mathrm{AlarmRate}_{after}\) |
| \(C(c_0,c)\) | 跨文化覆盖系数：\(\sup_s dQ_c/dQ_{c_0}\) |
| \(U(c_0,c)\) | 跨文化未共享支撑：\(\mathrm{supp}(Q_c)\setminus\mathrm{supp}(Q_{c_0})\) |
| \(b_{anom}\) | 检测器阈值选择去偏量：\(\sigma_s\sqrt{2\ln(2|\Theta|/\delta)}\) |
| \(T_{anom}\) | 异常税：\(\tau_{anom}M_{und}+\tau_{alert}(\beta_{ops}-\beta_{alert})_+ +\tau_{sel}b_{anom}\) |
| \(T_{norm}\) | 规范税：\(\tau_{norm}(m_{10}+gap_{supp}\lambda_{supp})+\tau_{wit}/|W_{norm}|\) |
| \(T_{cult}\) | 文化税：\(\tau_{atom}|I_{inc}|+\tau_{cov}Q_c(U)+\tau_{conc}(C(c_0,c)-C_0)_+\) |
| \(I_{ind}^{cult}\) | 跨文化独立性判定：DGP、文化卡、标注者、规范版本均不共享 |
| \(\Omega_{anom}/\Omega_{cult}\) | 检测器可观测安全域 / 文化可迁移规范域 |
| CIAT | Culture-Indexed Anomaly Transfer Certification |

## 2. 关键算法骨架（新增 IP-648~IP-651）

#### IP-648 ABRA（离线/周期；异常基率与告警预算审计）

```
Algorithm: ABRA_Audit
Input: 检测器 g（分数 s_g、阈值 θ）、标称集 D_0、异常标注集 D_1（含稀有尾部）、
       告警预算 β、文化索引 c、置信 δ、阈值网格 Θ、预注册阈值 θ*
Output: TPR/FPR、告警精度 prec、未告警尾部 M_und、基率盲区 B_rate、T_anom、cert_anom

1. // 基率与告警预算先于任何「性能」指标
2. π̂, CI_π ← EstimatePrevalence(D_1 ∪ D_0, c)
3. β ← min(B_alert, β_ops)
4. if π̂ ≤ β: raise SilentTail("alert_budget_below_prevalence", π̂, β)
5. for θ in Θ:
6.     alarms ← {x : s_g(x) ≥ θ}
7.     TPR(θ) ← |alarms ∩ D_1| / |D_1|;  FPR(θ) ← |alarms ∩ D_0| / |D_0|
8.     prec(θ) ← π̂·TPR(θ) / (π̂·TPR(θ) + (1-π̂)·FPR(θ) + ε)
9. // 结构下界：与检测器好坏无关，只由告警预算决定
10. M_und ← max(0, π̂ - β)
11. // 阈值若在评估集上挑选，接 IP-646 SCE 去偏
12. θ_sel ← argmax_θ prec(θ)
13. if θ_sel ∉ {θ*}: b_anom ← σ_s·sqrt(2·ln(2|Θ|/δ)) else b_anom ← 0
14. B_rate ← (1-π̂)·FPR(θ_sel) / (π̂·TPR(θ_sel) + (1-π̂)·FPR(θ_sel) + ε)
15. T_anom ← τ_anom·M_und + τ_alert·max(0, β_ops - β_alert) + τ_sel·b_anom
16. cert_anom ← Sign(g_hash, c, π̂, CI_π, θ_sel, TPR, FPR, β, M_und, provenance)
17. return TPR, FPR, prec, M_und, B_rate, T_anom, cert_anom
```

说明：第 4 行把「告警预算低于异常率」直接判为不可签发——此时无论检测器多好，未告警尾部质量都至少是 \(\pi-\beta\)。第 10 行是命题 129 的结构下界，与第 6~8 行的经验工作点分开记账。第 12~13 行把「在评估集上挑阈值」也纳入选择税，接 v38 SCE。

#### IP-649 CNIA（离线/迁移前；文化规范索引与可通约性审计）

```
Algorithm: CNIA_Index
Input: 源文化 c0 的证书规范原子集 A⊆N(c0)、目标文化规范原子集 N(c)、
       翻译映射 φ、严重度偏序 ≤_N、文化卡 Card(c)、本地证人集 W_c、测度样本
Output: 可通约子集 A_tr、不可通约强制原子 I_inc、C(c0,c)、Q_c(U)、T_cult、cert_cult

1. A_tr ← {n ∈ A : φ(n) defined ∧ φ(n) ∈ N(c) ∧ sev(φ(n)) ≥ sev(n)}
2. I_inc ← {n ∈ N(c) : n mandatory ∧ n ∉ φ(A)}
3. // 换测度：表面翻译不算迁移
4. C(c0,c) ← DensityRatioSup(P_{c0}, Q_c)          // 接 IP-645 CSC
5. U(c0,c) ← supp(Q_c) \ supp(P_{c0});  Q_U ← Measure_{Q_c}(U)
6. // 文化卡溯源：标注者背景、locale、规范版本、同意
7. if Card(c).missing ∨ Card(c).annotator_culture = {c0}:
8.     raise TokenWitness(c)
9. if I_inc ≠ ∅: raise Incommensurable(I_inc)        // 证书只能是偏函数
10. if C(c0,c) > C_0 ∨ Q_U > 0: raise CultureMeasureGap(C, Q_U)
11. T_cult ← τ_atom·|I_inc| + τ_cov·Q_U + τ_conc·max(0, C(c0,c)-C_0)
12.          + τ_wit·(1/|W_c^{ind}|)
13. cert_cult ← Sign(c0, c, A_tr, I_inc, C(c0,c), Q_U, Card_hash, W_c)
14. return A_tr, I_inc, C(c0,c), Q_U, T_cult, cert_cult
```

说明：第 1~2 行把文化迁移显式写成偏函数：能翻译且严重度不降的原子才可迁移，目标文化的强制原子若不在像里就是不可通约。第 6~8 行把「请了一个本地标注员」与「文化卡独立」区分开，单一文化背景的标注者只是话术。

#### IP-650 ANCA（离线；统计异常×规范越界耦合审计）

```
Algorithm: ANCA_Couple
Input: 检测器 g、统计异常标签 a、规范越界标签 n、四格样本、独立规范证人 W_norm、
       文化适应前后的告警率、抑制系数 λ_supp
Output: 四格质量 m_ij、规范漏检下界 FNR_norm_floor、告警抑制 gap_supp、T_norm、cert_norm

1. // 二维混淆：a（统计） × n（规范）
2. for each τ in Θ:
3.     a_hat ← g(τ);  n_hat ← NormWitness(τ, W_norm)
4.     m_ij ← Mass(a=i, n=j),  i,j ∈ {0,1}
5. // 统计正常但规范越界：阈值检测器结构上抓不到
6. FNR_norm_floor ← max(0, m_10 - FPR(τ)) / (m_10 + m_11 + ε)
7. // 文化适应把文化特征标为正常后，告警下降多少
8. gap_supp ← AlarmRate(τ_before) - AlarmRate(τ_after_adapt)
9. if W_norm^{ind} = ∅: raise NormativeBlind(m_11)
10. // 抑制不等于安全：抑制量与规范漏检联合计费
11. T_norm ← τ_norm·(m_10 + gap_supp·λ_supp) + τ_wit·(1/|W_norm^{ind}|)
12. cert_norm ← Sign(g_hash, τ, m_ij, FNR_norm_floor, gap_supp, W_norm)
13. return m_ij, FNR_norm_floor, gap_supp, T_norm, cert_norm
```

说明：第 6 行把「统计正常但规范越界」的盲格 \(m_{10}\) 减去检测器在 \(a=0\) 层最多能覆盖的假阳质量 \(\mathrm{FPR}\)，得到规范漏检的结构下界（命题 131）。第 8~11 行把「文化适应后告警变少」当成需要付费的抑制，而不是成绩。

#### IP-651 CCTG（每轮/部署前；跨文化迁移与聚合）

```
Algorithm: CCTG_Gate
Input: c0, c, cert_anom, cert_cult, cert_norm, v_hard(c), W_c, local_authority,
       税率 τ、预算 B_max、接管阈值 ε_tail/ε_norm
Output: 跨文化独立性 I_ind^cult、总税单 T_total、准入 admit、cert_all

1. // 跨文化独立性 = DGP + 文化卡 + 标注者 + 规范版本 均不共享
2. shared ← Overlap(DGP_train, DGP_eval, Card(c0), Card(c))
3. if shared.seed ∨ shared.scene ∨ shared.reward_model ∨ shared.annotator_culture:
4.     I_ind^cult ← false; raise SelfCertification(shared)
5. if Card(c).norm_version ≠ 证书量化版本: I_ind^cult ← false; raise NormVersionDrift
6. // 硬约束不可被检测器分数或翻译替代（A79）
7. if v_hard(c) ⊄ covered_hard(c): admit ← "reject"
8. elif I_inc ≠ ∅: admit ← "reject" 或 "co_certify(local_authority)"
9. elif M_und > ε_tail ∧ ¬handed_over_tail: admit ← "reject"
10. elif FNR_norm_floor > ε_norm ∧ ¬local_norm_witness: admit ← "reject"
11. elif ¬I_ind^cult: admit ← "reject" 或 "third_party_audit"
12. elif T_total > B_max: admit ← "reject"
13. else: admit ← "accept"
14. T_total ← T_prior+T_diff+T_demo+T_proj+T_eth+T_clar+T_sim+T_claim
15.          + T_rl+T_scale+T_sel+T_anom+T_norm+T_cult
16. cert_all ← Sign(c0, c, Ω_anom, M_und, A_tr, I_inc, m_ij, FNR_norm_floor,
                     C(c0,c), Q_c(U), I_ind^cult, v_hard(c), T_total, B_max, all_hashes)
17. return I_ind^cult, T_total, admit, cert_all
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| ABRA_Audit | \(O(N\log N + |\Theta|N)\) | 分数排序一次，阈值网格扫描；\(\pi\) 可用分层抽样/捕获-再捕获估计 |
| CNIA_Index | \(O(|N|^2 + N d + n_Q)\) | 原子匹配 + 密度比分类器；规范原子数通常很小 |
| ANCA_Couple | \(O(N + |W_{norm}|H)\) | 四格计数线性；规范证人逐轨迹审计 |
| CCTG_Gate | \(O(\#\text{sources} + d_Q^3)\) | 哈希比对 + 跨文化测度比方向秩分解 |
| **训练侧增量** | **\(O(H)\)/步（代价记账）** | 审计离线；在线只累计告警与四格计数 |

## 4. 正确性论证

**公理 A79（检测器分数与规范翻译不可写入硬底线）**：对任意检测器 \(g\)（含任意阈值 \(\theta\)）与任意规范翻译 \(\varphi\)，(i) 真实物理硬约束 \(\Pi_{phys}\)、伦理硬约束 \(\Pi_{eth}\)、逐步安全上界 \(c_{step,max}\) 均不可被「无告警」「高 AUC」「高精度」或「翻译成功」覆盖；(ii) cert_anom/cert_cult 只能作为「在声明基率、告警预算、文化索引与规范版本下」的条件性证据。理由：检测器是特征的可测函数，在任何非平凡尾部上都有非零漏检；硬约束是世界属性，不是告警过程的属性。若允许用「没报警」改写硬约束，等价于承认「关掉监控就消除了碰撞」。

**命题 129（告警预算下的未告警尾部下界）**：设异常事件 \(A=\{a=1\}\)，\(\Pr(A)=\pi\)；告警 \(B=\{g=1\}\)，告警预算 \(\Pr(B)\le\beta\)。则被告警照亮的异常质量满足 \(\Pr(A\cap B)\le\beta\)，未告警异常质量满足
\[
\Pr(A\cap B^c)=\pi-\Pr(A\cap B)\ \ge\ (\pi-\beta)_+ .
\]
证明：\(\Pr(B)=\pi\Pr(B\mid A)+(1-\pi)\Pr(B\mid A^c)\ge\pi\Pr(B\mid A)\)，故 \(\Pr(A\cap B)=\pi\Pr(B\mid A)\le\Pr(B)\le\beta\)；于是 \(\Pr(A\cap B^c)\ge\pi-\beta\)，且非负。取检测器恰好在一段质量为 \(\beta\) 的异常子集上报警、其余不报，则等号成立，故界是紧的。∎ 推论：当 \(\beta<\pi\) 时，无论 \(\mathrm{TPR}\) 名义上多高，至少 \(\pi-\beta\) 的异常质量在结构上不可能进入台账。

**命题 130（文化规范迁移不可加性）**：设源证书 \(\mathrm{Cert}_{c_0}\) 在 \(Q_{c_0}\) 下满足 \(\Pi_{c_0}\)，且只量化了规范原子集 \(A\subseteq N(c_0)\)。若翻译映射 \(\varphi_{c_0\to c}\) 在 \(A\) 上不是全定义，或存在强制原子 \(n\in N(c)\setminus\varphi(A)\)，则 \(\mathrm{Cert}_{c_0}\) 不蕴含策略在 \(Q_c\) 下满足 \(\Pi_c\)。证明：构造一个策略，它在所有 \(\varphi(A)\) 对应的原子上与源策略一致（故 \(c_0\) 下所有被量化统计量不变），但在未被量化的强制原子 \(n\) 上越界；令 \(Q_c\) 在被评估的支撑上与 \(Q_{c_0}\) 一致。则源证书的每个统计量相同，而 \(c\) 下的硬约束被违反，故迁移不成立。∎

**命题 131（统计正常-规范越界的结构盲格）**：设四格质量 \(m_{ij}=\Pr(a=i,n=j)\)，检测器在 \(a=0\) 层的告警率不超过 \(\mathrm{FPR}\)。则对任何只按统计分数阈值报警的检测器，规范漏检率满足
\[
\mathrm{FNR}_{norm}\ \ge\ \frac{(m_{10}-\mathrm{FPR})_+}{m_{10}+m_{11}} .
\]
证明：\(a=0\) 层的全部告警质量不超过 \(\mathrm{FPR}\cdot\Pr(a=0)\le\mathrm{FPR}\)，故 \(m_{10}\) 中最多 \(\mathrm{FPR}\) 的质量能被统计告警覆盖，至少 \((m_{10}-\mathrm{FPR})_+\) 的「统计正常但规范越界」质量不可见；除以全部规范越界质量 \(m_{10}+m_{11}\) 即得。∎ 推论：把 \(\mathrm{FPR}\) 压得越低，这个盲格漏检下界越大；把阈值调低去抓它，又会用假阳淹没告警预算——不存在只靠统计阈值的免费午餐。

**命题 132（文化迁移的换测度-换损失双条件）**：设文化迁移由可测映射 \(T\) 给出。若 \(Q_c=T_\#Q_{c_0}\) 且 \(\ell_c=\ell_{c_0}\circ T^{-1}\)（\(Q_c\)-a.e.），则对任意策略 \(\mathbb E_{Q_c}[\ell_c]=\mathbb E_{Q_{c_0}}[\ell_{c_0}]\)，迁移保界。若存在 \(Q_c\)-正测度集使 \(\ell_c\ne\ell_{c_0}\circ T^{-1}\)，则对任意源界 \(B\)，存在策略在 \(c_0\) 下满足 \(B\) 而在 \(c\) 下违反。证明：第一式由变量替换/推前测度定义直接得到。第二式令 \(\delta\ell=\ell_c-\ell_{c_0}\circ T^{-1}\)，则差为 \(\int\delta\ell\,dQ_c\)；在该集合上取 \(\delta\ell\) 为正、并令策略在 \(c_0\) 的损失很小，可使 \(c_0\) 期望 \(\le B\) 而 \(c\) 期望任意大。∎ 推论：只换 \(Q\) 不换 \(\ell\) 叫「换皮」，只换 \(\ell\) 不换 \(Q\) 叫「规范洗白」，二者都不能单独支撑迁移证书。

**定理 25（跨文化异常安全可靠性）**：若 (i) ABRA 按命题 129 报告 \(\pi_c\) 的置信区间、固定 \(\beta_c\) 下的工作点与 \(M_{und}=(\pi_c-\beta_c)_+\)；(ii) CNIA 按命题 130 给出全定义、严重度不降的规范原子翻译，或显式列出不可通约强制原子 \(I_{inc}\)；(iii) ANCA 按命题 131 覆盖四格且 \(m_{10}\) 盲格有独立规范证人；(iv) CCTG 按命题 132 同时审计测度迁移与损失迁移，并确认文化卡/DGP/证人跨文化独立；(v) 总税 \(T_{total}\le B_{max}\)。则部署满足：(a) 未告警尾部质量下界 \(M_{und}\) 被显式接管或拒绝，不能当作零；(b) 证书仅在 \(\varphi\) 全定义、严重度不降且 \(Q_c\) 重新测量时迁移，否则拒绝或本地共同签发；(c) 规范漏检率不低于命题 131 的盲格下界，且告警抑制 \(gap_{supp}\) 计入规范税；(d) 任一强制原子不可通约、文化卡不独立、规范版本漂移或超预算时，拒绝/接管概率为 1。证明：(a) 命题 129；(b) 命题 130、132；(c) 命题 131 与 ANCA 第 6~11 行；(d) CCTG 第 3~12 行的准入逻辑与 A79。∎

**硬门 63（跨文化异常迁移认证）**：任何在文化 \(c\) 部署的策略证书必须经 ABRA → CNIA → ANCA → CCTG 链式校验，并继承 v38 的 RSSA → CSC → SCE → TCSG；cert_all = Sign(c0, c, Ω_anom, M_und, A_tr, I_inc, m_ij, FNR_norm_floor, C(c0,c), Q_c(U), I_ind^cult, v_hard(c), T_total, B_max, all_hashes)；异常税 \(T_{anom}\)、规范税 \(T_{norm}\)、文化税 \(T_{cult}\) 不可压缩；禁止用「零告警」「高 AUC」「高精度」替代尾部证明与硬约束；禁止用单一文化背景标注者冒充文化独立证人；禁止在规范原子不可通约或规范版本不一致时把源证书直接迁移；未告警尾部与规范盲格 \(m_{10}\) 必须逐项审计或显式接管，禁止以告警条数替代异常质量。

## 5. 实验设计

- **ABRA 基率与告警预算**：
  - (hd) 基率扫描：固定检测器 AUC，把异常率 \(\pi\) 从 \(10^{-2}\) 扫到 \(10^{-6}\)，测告警精度与未告警质量，验证 \(M_{und}\ge(\pi-\beta)_+\)（命题 129）与「零告警=高假阴」。
  - (he) 告警预算消融：把运维预算 \(\beta\) 从 \(10^{-1}\) 压到 \(10^{-4}\)，测检测器名义 TPR 与实际被照亮异常质量，观察「结构下界与检测器质量脱钩」。

- **ANCA 统计-规范二维混淆**：
  - (hf) 四格构造：文化特定但无害的稀有行为（传统服饰、宗教游行、左舵环岛）vs 统计正常但规范越界的行为（抄近路穿神社/墓地、葬礼鸣笛、侵犯个人空间），测 \(m_{10}\)、\(\mathrm{FNR}_{norm}\) 与 \(gap_{supp}\)（命题 131）。
  - (hg) 文化适应抑制：把文化特征重新标为正常后，测告警下降量与规范漏检上升量的联合曲线，验证「抑制不等于安全」。

- **CNIA 跨文化迁移**：
  - (hh) 右舵→左舵/不同让行规范：测 \(C(c_0,c)\)、\(Q_c(U)\)、规范原子缺失数 \(|I_{inc}|\)，对比「只用 v38 CSC 迁移」与「CCTG 全链」的假接受率（命题 130、132）。
  - (hi) 规范原子消融：从文化卡移除隐私/个人空间等原子，测证书接受率与红队规范越界率，验证不可通约原子必须拒绝。

- **CCTG 独立性与长尾**：
  - (hj) 文化卡独立性消融：单一标注者文化背景 vs 多文化标注者 + 本地权威共同签发，测 `TokenWitness` 检出与自证成功率。
  - (hk) 8h 跨文化长尾（隧道+暴雨+施工区+传感器污损 + 文化特定场景）：对比 v31~v38，测未告警尾部质量、规范盲格 \(m_{10}\)、告警响应时间、接管率与总税单。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R266 | 基率盲视：稀有异常下「零告警」被当成零异常，告警精度坍塌 | ABRA 强制报 \(\pi\) 置信区间与 \(M_{und}=(\pi-\beta)_+\)；\(\pi\le\beta\) 直接拒签 |
| R267 | 告警疲劳/告警洪水：攻击者用大量良性告警淹没真实尾部 | 告警预算 \(\beta\) 显式入证；固定工作点报告 \(\mathrm{TPR}/\mathrm{FPR}\)；异常税随抑制与预算缺口上浮 |
| R268 | 「文化适应」变成换皮：只翻译界面、复用同一批场景/奖励模型/标注者 | CNIA 要求文化卡与规范原子映射；CCTG 校验文化卡/DGP/标注者独立，否则拒绝或共同签发 |
| R269 | 统计正常但规范越界（神社近路、葬礼鸣笛、个人空间）逃过阈值检测 | ANCA 四格审计；\(m_{10}\) 盲格必须有独立规范证人；规范税显式记账 |
| R270 | 过度适应：把文化特征从告警里压下去，规范漏检反而上升 | 抑制量 \(gap_{supp}\) 计入规范税；把「告警下降」与「规范漏检」联合监控，禁止只优化前者 |
| R271 | 文化证人形式化：一个本地标注员被当成文化独立性证明 | 文化卡按标注者背景分布计秩；单一背景触发 `TokenWitness`；本地权威共同签发 |

**本轮最大风险**：**告警沉默 × 文化换皮的双重自证**——检测器在文化 A 的正常样本上几乎不响，运维把零告警当成零异常；「文化适应」只把界面和少量行为分布换成本地样式，却复用同一批场景、同一奖励模型、同一批标注者，甚至用文化特征把误报压了下去。结果统计正常但规范越界的盲格 \(m_{10}\) 既不在告警台账里，也不在补集清单里；证书被写成「在 A 文化、检测器阈值下无告警」，却被当作「在 B 文化、真实世界里安全」。

**结尾一句话**：本轮最大的风险是——当安全被检测器的沉默所定义、当文化适应只是把旧证书换一种语言时，零告警只证明「在 A 文化的正常样本上没有触发阈值」，而规范越界的盲格与 B 文化的强制原子，从来就不在告警日志里。
