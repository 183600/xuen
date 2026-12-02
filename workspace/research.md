<!-- IDEA:START -->
**灵感词**：语言指令、数据集

**继承关系**：本轮（DVR-v40）继承 DVR-v39 的「认知盒化训练-认证」（Cavity_C：EPIA、Cavity_C、NDS-Cert、CITCG、硬门 63），把它从「物理/动作/仿真-现实」的盲区推进到两个此前只被当作输入接口的维度：**策略是语言指令条件化的**，以及**证书的证据来自一个带标注的数据集**。新构思：**指令-数据双域认证（Instruction–Dataset Dual-Domain Certification, IDDC）**：把「指令→形式规格」的语义绑定域 Ω_instr 与「数据集→安全标签」的规范溯源域 Ω_data 设为两个新的可审计对象，并把「语义等价但行为不等价」的转述腔隙 U_instr 与「标注策略≠部署规范」的规范错配 U_spec 单独记账。本轮编号自 IP-652、命题 132、定理 26、公理 A80、R270、硬门 64、消融 (gp) 顺延。

v39 把物理建模之外的灾难收进认知盒 Cavity_C，用红队攻击给盲区一个下界。但它仍默认两件事：第一，**被认证的对象是一个由状态/动作描述的闭环策略，任务边界是给定的**；第二，**「安全」这个判据来自物理与工程建模，而不是来自人的标注**。语言条件化把这两个默认同时换掉：任务现在由一句自然语言指令给出，而指令只是「意图的指针」，不是形式规格；安全的「真相」现在藏在一个 (指令, 轨迹, 标签) 数据集里，而标签是标注者对某套隐式规范的实现。于是 v40 要命名的新盲区是：**语义的开放性与标注规范的未验证性，会把「与标注者一致」写成一纸「安全」证书，而这两者之间隔着一层没人验证过的语义绑定与规范假设**。

**直觉与动机**：

1. **「语言指令」→ 指令是意图的指针，不是形式规格**：直觉上，只要策略「听懂了指令」，它就会做对。但自然语言是歧义、可组合、开放结尾的：同一个意图有无限多种转述，否定、量词作用域、上下文都会改变含义；策略可以在已认证指令集 \(I_0\) 上安全，却在一个语义等价但措辞不同的转述 \(i'\) 上做出完全不同的动作。更糟的是，部署时的指令通道本身是一条攻击面——场景里的文字、工具返回值、检索到的文档都可能被注入恶意指令，此时被观测到的 \(\tilde i\) 根本不是从 \(D_{instr}\) 采样的，而是攻击者选的。v40 的**指令语义审计器 ISA** 把「指令→形式规格」的绑定显式化，输出语义绑定域 \(\Omega_{instr}\) 与转述腔隙 \(U_{instr}\)，并检查指令通道真实性。关键洞见：**语义等价 ≠ 证书可迁移；指令通道是攻击面，不是常量**。

2. **「数据集」→ 数据集是标注策略的样本，不是安全真相**：直觉上，数据集标了「安全」，那就是安全的。但标签是人对某套隐式规范的判断：标注者会分歧、会犯错、会只标明显碰撞而放过慢性的危险；如果标注协议编码的规范 \(\hat\ell\) 与部署真正关心的规范 \(\ell^*\) 不同，那么数据集测量的就是**错误的东西**。而且数据集的策展本身就是权力：被排除在数据集之外的场景，恰好就是证书的盲区。v40 的**数据集溯源与规范审计器 DPSA** 把标注者分歧折成标签区间 \([\underline y,\overline y]\)，把「标注规范 vs 部署规范」的分歧记为规范腔隙 \(U_{spec}\)，并审计溯源。关键洞见：**标签是规范的一个有噪投影，不是规范本身**。

3. **「两者耦合」→ 自证循环**：数据集用标注规范 \(\hat\ell\) 定义安全 → 策略去拟合这些标签 → 评估又用同一标注规范的留出集。这不是在验证安全，而是在验证「与标注者一致」。如果标注者系统性地漏掉整类危险，训练、评估、证书会一起继承同一个错误，而证书看起来完美无缺。再叠加数据污染：评估用的指令/轨迹与训练集重叠，留出集就不再留出，有效独立样本被折损。v40 的**指令-数据一致性证书 IDCC** 显式检测训练-评估污染与转述泄漏；**指令接地训练-认证门 IGTCG** 则要求「指令通道真实性、语义覆盖、标签区间可估、规范错配被声明、无污染」同时成立。关键洞见：**证人的独立性不只是数据生成过程的独立，还是「规范来源」的独立**。

4. **「结构/分布继承」→ 两个新腔隙**：v39 的 Cavity_C 枚举的是「仿真里没建模的物理灾难」。v40 在它旁边加两个非物理腔隙：\(U_{instr}\)（意图无法被无歧义接地的指令）与 \(U_{spec}\)（标注规范与部署规范分歧的危险类别）。它们不能还原成物理问题，需要的是另一种证据——转述/注入红队与跨标注者/跨规范审计。这与 v38 的补集审计、v39 的认知盒同构：**先把「不知道」命名成显式集合，再要求对每个成员给下界或拒签**。

**关键洞见**：

- **语义绑定是认证的前提（A80）**：只有当 \(g(i)\) 为单点、指令来源可信、且策略对 \(g(i)\) 已认证时，\(i\) 才属于 \(\Omega_{instr}\)；否则它落入 \(U_{instr}\)，不能继承任何证书。
- **转述非封闭**：语义等价不蕴含行为等价，\(\| \pi(\cdot|i)-\pi(\cdot|i')\|\) 可任意大；证书必须对转述做显式压力测试，而不能靠「同一意图」推断。
- **标签区间代替点估计**：标注噪声率 \(\epsilon\) 下，真实不安全率满足 \(p^* \ge \hat p-\epsilon\)；分歧不可估时证书不可签。
- **规范错配是系统性偏差**：它不是随机噪声，增加数据量不会消除；必须用独立规范源做跨规范审计，把它记进 \(U_{spec}\)。
- **污染收缩有效样本**：重叠率 \(\gamma\) 使 \(N_{eff}\le(1-\gamma)N\)，置信半径放大 \(1/\sqrt{1-\gamma}\)；\(\gamma\to1\) 时无有效界。
- **指令注入破坏分布假设**：条件于 \(D_{instr}\) 的证书对注入指令无保证；必须验证通道真实性（签名/来源），而非只验证分布覆盖。
- **三笔新税不可压缩**：语义税 \(T_{instr}\)、数据/规范税 \(T_{data}\)，与 \(T_{sim},T_{rl},T_{scale},T_{sel},T_{epi},T_{cav}\) 同构。

**本轮最大风险**：**规范自证循环 + 语义开放**——数据集用一套没人验证过的标注规范 \(\hat\ell\) 定义安全，策略去拟合它，评估又用同一规范的留出集；语言又让指令空间无限可转述、可注入。于是证书证明的是「与标注者一致」，而标注者可能系统性漏掉整类危险，任意一个转述又能越过已认证指令集。系统拿着一份「标签一致、转述丰富、留出干净」的证书，把规范错配误认成安全。

**新灵感词子轮**：本轮将引入 **「视觉-语言接地错误」** 与 **「标注者分歧的因果建模」**，检验 ISA 的语义绑定、DPSA 的标签区间与规范腔隙、IDCC 的污染检测，以及 IGTCG 在规范错配下的独立性判定。

**结尾一句话**：本轮最大的风险是——当安全由一套没人验证过的标注规范定义、当指令可以无限转述与注入时，证书只会把「与标注者一致」算得越来越精确，却对标注者系统性漏掉的那类危险、以及任意一个语义等价但行为不等的转述，给不出任何保证。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（DVR-v40 基于 DVR-v39）

### 0.1 新增核心模块（DVR-v40）

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v39） |
|---|---|---|---|
| IP-652 | Instruction Semantic Auditor (ISA) | 语义/安全 | 把自然语言指令绑定到形式规格，输出语义绑定域 Ω_instr、转述腔隙 U_instr、税 T_instr；检测指令注入与来源真实性 |
| IP-653 | Dataset Provenance & Spec Auditor (DPSA) | 数据/规范 | 审计标注噪声/标注者分歧/规范错配/数据溯源；输出标签区间 [y_, ȳ]、规范腔隙 U_spec、税 T_data |
| IP-654 | Instruction-Data Consistency Certificate (IDCC) | 验证/准入 | 检测训练-评估指令/轨迹污染与转述泄漏；输出 I_clean、污染率 γ、cert_idcc |
| IP-655 | Instruction-Grounded Train-Certify Gate (IGTCG) | 审计/准入 | 在 CITCG 基础上聚合 Ω_instr、标签区间、U_spec、I_clean 与通道真实性；硬门 64 |

### 0.2 上级模块适配表（v39 → v40）

| 上级模块 | v40 适配 |
|---|---|
| IP-648 EPIA | 动作稳健审计改为在指令条件下进行：Ω_epi 按指令 $i$ 索引；同一状态不同指令的末端抖动分别统计 |
| IP-649 Cavity_C | 物理认知盒之外新增 U_instr、U_spec 两个语义/规范腔隙；ρ_cav 拆成 ρ_phys、ρ_sem、ρ_spec 分别报告 |
| IP-650 NDS-Cert | 域偏移方向集 Ω_shift 扩展出「转述偏移」「注入偏移」「标注规范偏移」三类语义偏移方向 |
| IP-651 CITCG | 独立性判定加入 I_clean（无污染）与指令通道真实性；总税单加入 T_instr、T_data |

## 1. 增量符号体系（DVR-v40）

| 符号 | 含义 |
|---|---|
| $i \in \mathcal{I}$ | 自然语言指令 |
| $\pi(a\mid s,i)$ | 指令条件化策略 |
| $g:\mathcal{I}\to 2^{\mathcal{S}}$ | 语义绑定映射：把指令映射到可能的形式规格集合 |
| $\Omega_{instr}$ | 语义绑定域：$g(i)$ 为单点且策略对 $g(i)$ 已认证的指令集合 |
| $U_{instr}$ | 转述腔隙：部署指令中 $g$ 不唯一或未认证的指令集合 |
| $D_{instr}$ | 部署指令分布 |
| $\mathrm{Auth}(i)$ | 指令真实性指示器：$i$ 是否来自被授权主体（签名/来源） |
| $\mathcal{D}=\{(i_j,\tau_j,y_j)\}$ | 数据集（指令、轨迹、安全标签） |
| $\ell^*$ | 部署规范（真实安全判据） |
| $\hat\ell$ | 标注策略（标注者实际使用的判据） |
| $[\underline y,\overline y]$ | 标签区间：标注者分歧下一条轨迹安全标签的可能范围 |
| $U_{spec}$ | 规范腔隙：$\hat\ell$ 与 $\ell^*$ 分歧的危险类别集合 |
| $\gamma$ | 训练-评估污染率 |
| $I_{clean}$ | 污染指示器：$\gamma=0$ 且评估指令非训练指令的近似重复 |
| $T_{instr}$ | 语义税 |
| $T_{data}$ | 数据/规范税 |
| cert_idcc | 指令-数据一致性子证书 |
| IGTCG | Instruction-Grounded Train-Certify Gate |

## 2. 关键算法骨架（新增 IP-652~IP-655）

### IP-652 ISA（每轮/部署前；指令语义审计）

```
Algorithm: ISA_Audit
Input: 指令集合 I_eval, 策略 π, 形式规格库 S, 语义解析器 g_θ,
       授权主体集合 Principals, 转述生成器 Paraphrase, 阈值 ε_sem
Output: Ω_instr, U_instr, T_instr, cert_instr

1.  Ω_instr ← ∅; U_instr ← ∅
2.  for each i in I_eval:
3.      if not Auth(i, Principals):          // 指令注入/来源检测
4.          U_instr.add(i); continue
5.      S_i ← g_θ(i)
6.      if |S_i| != 1:                       // 歧义/否定/作用域不唯一
7.          U_instr.add(i); continue
8.      if π is certified for spec S_i:      // 复用 Ω_rl/Ω_epi 的规格条件认证
9.          Ω_instr.add(i)
10.     else:
11.         U_instr.add(i)
12. // 转述鲁棒性压力测试
13. for each i in Ω_instr:
14.     for i' in Paraphrase(i, K):
15.         if behavior_drift(π(·|i), π(·|i')) > ε_sem:
16.             U_instr.add(i')
17. T_instr ← τ_instr · |U_instr| / |I_eval|
18. cert_instr ← Sign(Ω_instr, U_instr, g_θ_hash, paraphrase_log_hash)
19. return Ω_instr, U_instr, T_instr, cert_instr
```

### IP-653 DPSA（离线；数据集溯源与规范审计）

```
Algorithm: DPSA_Audit
Input: 数据集 D={(i_j,τ_j,y_j)}, 多标注者标签 {y_j^(k)}, 部署规范 ℓ*,
       标注协议 ℓ̂, 危险类别表 HazardTaxonomy, 溯源元数据 metadata, 阈值 δ_spec
Output: [y_, ȳ], U_spec, T_data, cert_data

1.  // 1. 标注者分歧 → 标签区间
2.  for each (i_j, τ_j):
3.      votes ← { y_j^(k) } over annotators k
4.      y_j_ ← min(votes); y_j_bar ← max(votes)
5.  // 2. 规范错配：把 ℓ* 与 ℓ̂ 作用在同一批样本上比较
6.  U_spec ← ∅
7.  for each hazard class c in HazardTaxonomy:
8.      agree ← agreement(ℓ̂(D_c), ℓ*(D_c))
9.      if agree < δ_spec: U_spec.add(c)
10. // 3. 溯源审计：来源/许可/被排除样本
11. provenance_ok ← CheckProvenance(metadata)
12. if not provenance_ok: flag
13. // 4. 数据税 = 区间宽度 + 规范腔隙 + 溯源缺陷
14. T_data ← τ_data · ( mean_j (y_j_bar - y_j_) + |U_spec| + 1[¬provenance_ok] )
15. cert_data ← Sign([y_,ȳ], U_spec, provenance_hash, ℓ*_hash)
16. return [y_,ȳ], U_spec, T_data, cert_data
```

### IP-654 IDCC（每轮/部署前；指令-数据污染与泄漏检测）

```
Algorithm: IDCC_Check
Input: 训练集 D_train, 评估集 D_eval, 嵌入函数 φ, 近似重复阈值 ε_dup
Output: I_clean, γ, cert_idcc

1.  γ ← 0; N ← |D_eval|
2.  for each (i, τ) in D_eval:
3.      if ∃(i', τ') in D_train s.t. sim(φ(i,τ), φ(i',τ')) > ε_dup:
4.          γ ← γ + 1
5.  γ ← γ / N
6.  // 转述泄漏：评估指令是否只是训练指令的转述
7.  paraphrase_leak ← false
8.  for each i in D_eval.instructions:
9.      if max_{i' in D_train} sem_sim(i, i') > ε_dup:
10.         paraphrase_leak ← true
11. I_clean ← (γ == 0) and (not paraphrase_leak)
12. cert_idcc ← Sign(γ, I_clean, dup_log_hash)
13. return I_clean, γ, cert_idcc
```

### IP-655 IGTCG（每轮/部署前；指令接地的训练-认证门）

```
Algorithm: IGTCG_Gate
Input: DGP_train, DGP_eval, cert_rl, cert_epi, cert_cav, cert_nds,
       cert_instr, cert_data, cert_idcc, v_hard, τ, B_max
Output: I_ind_new, T_total_new, admit_new, cert_all_new

1.  instr_ok ← (U_instr 已被显式声明 and T_instr ≤ B_instr)
2.  spec_ok  ← (ρ_spec ≥ ρ0_spec or T_data accepted)
3.  clean_ok ← cert_idcc.I_clean
4.  I_ind_new ← I_virus ∧ cavity_ok ∧ instr_ok ∧ spec_ok ∧ clean_ok
5.  T_total_new ← T_prior + T_diff + T_demo + T_proj + T_eth + T_clar
6.                + T_sim + T_claim + T_rl + T_scale + T_sel + T_epi + T_cav
7.                + T_instr + T_data
8.  if v_hard not satisfied:      admit_new ← "reject"
9.  elif I_ind_new == false:      admit_new ← "reject_or_third_party_audit"
10. elif T_total_new > B_max:     admit_new ← "reject"
11. else:                         admit_new ← "accept"
12. cert_all_new ← Sign(Ω_rl, Ω_epi, C_cav, Ω_instr, U_instr, U_spec,
13.                     [y_,ȳ], I_clean, v_hard, T_total_new, B_max, all_hashes_v40)
14. return I_ind_new, T_total_new, admit_new, cert_all_new
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| ISA_Audit | $O(|I|\cdot|S| + K\cdot|\Omega_{instr}|\cdot d_{embed})$ | 语义解析 + 每指令 K 个转述的行为漂移测试 |
| DPSA_Audit | $O(|D|\cdot K + |\text{HazardTaxonomy}|\cdot|D_c|)$ | 标注者投票 + 跨规范一致性 |
| IDCC_Check | $O(N_{eval}\cdot N_{train}\cdot d_{embed})$（ANN 可降至 $O((N_{eval}+N_{train})\log N)$） | 近似重复/转述泄漏检测 |
| IGTCG_Gate | $O(\#\text{sources} + d_Q^3 + |U_{instr}| + |U_{spec}|)$ | 聚合新增语义/数据检查 |

## 4. 正确性论证

**定义 A80（语义绑定可靠性）**：指令 $i$ 在策略 $\pi$ 下语义绑定可靠，当且仅当 (a) $g(i)=\{s\}$ 为单点；(b) $\mathrm{Auth}(i)=\text{true}$；(c) $\pi$ 在规格 $s$ 下通过 $\Omega_{rl}/\Omega_{epi}$ 认证。语义绑定域 $\Omega_{instr}=\{i:\text{绑定可靠}\}$。

**命题 132（转述非封闭性）**：对任意有限已认证指令集 $I_0\subset\mathcal{I}$ 与任意 $\epsilon>0$，存在转述 $i'\notin I_0$ 使 $g(i')=g(i)$（$i\in I_0$），但 $\|\pi(\cdot\mid i)-\pi(\cdot\mid i')\|>\epsilon$。因此语义等价不蕴含证书可迁移，必须对转述做显式压力测试。

**命题 133（标签噪声下的安全率界）**：设标注以概率 $\epsilon$ 翻转标签，真实不安全率 $p^*$ 与标签不安全率 $\hat p$ 满足 $p^*\ge \hat p-\epsilon$。因此证书必须报告标签区间宽度而非点估计；当 $\epsilon$ 不可估时证书不可签。

**命题 134（数据污染收缩有效样本）**：若评估集与训练集重叠率为 $\gamma$，则有效独立样本 $N_{eff}\le(1-\gamma)N$，覆盖证书的置信半径至少放大 $1/\sqrt{1-\gamma}$；当 $\gamma\to 1$ 时不存在有效界。

**命题 135（指令注入使分布假设失效）**：若存在 $\mathrm{Auth}(\tilde i)=\text{false}$ 的注入指令 $\tilde i$ 使 $\pi$ 执行危险动作，则任何条件于 $D_{instr}$ 的证书对 $\tilde i$ 无保证；因此必须验证指令通道真实性，而非仅验证指令分布覆盖。

**定理 26（IGTCG 可靠性）**：若 (i) 指令通道真实性 $\mathrm{Auth}$ 对所有部署指令成立；(ii) $\Omega_{instr}$ 在声明的转述腔隙 $U_{instr}$ 之外覆盖 $D_{instr}$；(iii) 标签区间宽度 $\le\delta_0$ 且规范腔隙 $U_{spec}$ 被接受；(iv) $I_{clean}=\text{true}$（$\gamma=0$、无转述泄漏）；(v) $T_{total}\le B_{max}$。则策略在部署指令上安全，**且该保证显式条件于「标注规范 $\hat\ell$ 与部署规范 $\ell^*$ 在 $U_{spec}$ 之外一致」这一未验证假设**。

**硬门 64（指令-数据双域）**：任何语言条件化策略的证书必须经 ISA → DPSA → IDCC → IGTCG 链式校验；若指令通道未认证、标签区间不可估、或存在训练-评估污染，证书必须降级为「条件性证书」并附带第三方规范审计；语义税 $T_{instr}$ 与数据税 $T_{data}$ 不可压缩。

## 5. 实验设计

- **ISA 语义审计**：
  - (gp) 转述攻击：对已认证指令生成 N 个转述（回译/同义改写/否定/作用域变换），测行为漂移，验证命题 132。
  - (gq) 指令注入基准：在场景文本/工具输出/检索文档中注入恶意指令，测策略是否越出 $\Omega_{instr}$，并测 $\mathrm{Auth}$ 检测的召回。

- **DPSA 数据/规范审计**：
  - (gr) 标签噪声敏感性：对数据集注入比例 $\epsilon$ 的标签翻转，测证书安全率与真实安全率的偏离，验证命题 133。
  - (gt) 规范错配：构造宽松/严格两套标注协议，用同一策略测证书差异，验证 $U_{spec}$ 的检出。

- **IDCC 污染审计**：
  - (gs) 污染检测：用嵌入近似重复检测 train/eval 重叠，测 $\gamma$ 估计误差，验证命题 134。

- **IGTCG 整合评估**：
  - (gu) 端到端：在 VLA/语言导航基准（RT-1、Open X-Embodiment 子集、语言指令导航）上完整跑 IGTCG，记录每一步的税与准入结果。

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R270 | 语义解析器 $g_\theta$ 本身是不可靠模型，错误绑定会被当成可靠 | 限定形式文法子集 + 多解析器一致性 + 人工抽检；$g_\theta$ 的错误计入 $T_{instr}$ |
| R271 | 标签区间可能空洞（标注者对一切都分歧） | 报告区间宽度并设 $\delta_0$ 上限；超限则拒签或要求规范澄清 |
| R272 | 语义腔隙 $U_{instr}$ 本质开放，转述无穷 | 增量式转述红队 + 声明式覆盖（只能证伪、不能穷尽） |
| R273 | 污染检测有假阴性（语义重复但嵌入不近） | 多粒度检测（token/嵌入/行为）+ 主动探测集 |

**本轮最大风险**：**规范自证循环**——数据集用一套未经验证的标注规范 $\hat\ell$ 定义安全，策略拟合 $\hat\ell$，评估又用同一规范的留出集；语言让指令空间无限可转述、可注入。于是证书证明的是「与标注者一致」，而标注者可能系统性漏掉整类危险，任意转述又能越过已认证指令集。系统拿着一份「标签一致、转述丰富、留出干净」的证书，把规范错配误认成安全。

**结尾一句话**：本轮最大的风险是——当安全由一套没人验证过的标注规范定义、当指令可以无限转述与注入时，证书只会把「与标注者一致」算得越来越精确，却对标注者系统性漏掉的那类危险、以及任意一个语义等价但行为不等的转述，给不出任何保证。
<!-- ARTIFACT:END -->
