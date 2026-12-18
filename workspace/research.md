<!-- IDEA:START -->
# 想法区 · U59（灵感词：基准测试 / 语义建图）

> 灵感驱动研究循环 · 第 1 轮（2026-12-18）· 模拟人类研究者思考过程 · 承接 U58

**直觉驱动**：U58 把「有效性层静默失效」的兜底从自动降级推进到「VLM 语义证据源 + 人机共治仲裁 + 外部排行榜」，但留下一个无法在本轮内部闭合的硬核：**语义-共治-基准三位一体的共因 $v_{sem}$**——VLM、仲裁器、红队若共享同一底层模型家族/训练数据/团队，三重门控在最需要时**集体失语**；而"异构化"在资源受限时无法全局落地。更深一层：U58 的语义只存在于**每拍一次性的 VLM 推理输出**和瞬时仲裁记录里，没有被外化为一个持久的、可局部质疑/修订/交叉验证的世界状态；排行榜又只在联邦层给出聚合排名，无法指出"哪一格地形、哪一层语义不可信"。因此共因一旦发生，系统缺少一个外部化的语义对象来暴露矛盾，只能等覆盖告警事后报警。

本轮两个灵感词给出的修正路径：

1. **语义建图 → 把语义外化为持久、版本化、逐声明溯源的「语义-接触分层地图」（Semantic-Contact Layered Map, SCLM）**：语义不再是某个模型的属性，而是地图上每个格子/每个分层的**可质疑声明（claim）**；VLM、触觉/本体接触估计、人类锚定、其它机器人共享观测、离线基准真值都作为带签名与模型哈希的**异源证据**写入同一地图，分歧被显式记为**冲突状态**。这把「信任一个全局 VLM」改写为「对地图上局部声明的多源证据融合与逐声明信任」，从而把 $v_{sem}$ 的破坏**局部化**：共因只能在缺少独立信源的区域藏身，而不能抹平独立来源间本应暴露的语义分歧。地图版本化+事务化，让语义修订可回滚、可审计。
2. **基准测试 → 从「排行榜」转为「基准即契约（Benchmark-as-Contract）」**：独立托管方持有**封存的隐藏真值语义层**，对地图语义质量（precision/recall、保形覆盖、冲突检出延迟、溯源完整度、陈旧率）做可复现压力测试；通过基准契约成为 CertV15 与热力学预算的硬门槛。与 U58 排行榜不同，契约不是"争名次"而是"准入与生存条件"，并强制基准自身具备 **≥2 个跨机构独立副本 + 隐藏真值轮换 + 污染检测 + 公开审计日志**，把防古德哈特升级为**防基准污染/防副本共谋**。基准还下沉为**金丝雀区域在线漂移基准**，持续检测离线通过后部署期的语义漂移。
3. **二者合力 → 风险加权异构预算分配（可持续异构性）**：语义地图给出每个声明的风险权重 $r(q)=\hat U(q)\cdot\mathrm{Consequence}(q)\cdot(1+\eta\,h_{conf}(q))$；在有限异构预算 $B_{het}$ 下，把独立三角验证、探针、人类仲裁与基准复现优先投向高风险声明，使高风险声明满足 $K_{eff}(q)\ge k_{min}$，低风险区域允许复用同源证据；若预算不足，**强制局部保守模式而不是假装可信**。这把 U58 的「全局异构化」变成「风险加权的局部异构化组合」，是可持续异构信任根的工程化路径。

三者合力封堵 U58 最大风险，并新增三条更深的失败面：

- **地图语义陈旧/漂移** → 版本化地图事务 + 金丝雀在线基准 + 漂移告警 + 局部保守门控；
- **源独立性被误设/共因隐藏** → 源独立性图 $G_{src}$ + 有效独立源数 $K_{eff}$ + 冲突驱动三角验证 + 独立性审计；$K_{eff}$ 不足的区域强制保守；
- **基准契约被污染/过拟合** → 封存隐藏真值 + 跨机构双副本复现 + 真值轮换 + 污染检测 + 公开可复现审计日志 + 副本共谋检测。

飞轮闭环再进化：前沿图指缺口 → 便宜侦察去跌 → 每跌必起 → 两段尸检 → 三场上图 → 流式场景图更新 → 在线迁移上界刷新 → 声明链完整性校验 → 热力学预算分配 → 创新点注册与新颖度重估 → 证据账本更新与权威阶梯晋升/降级 → 组合兼容图联合认证 → 残差张量构建 → 干扰-故障分离与可辨识性检验 → 开放集故障/干扰检测 → 故障目标账本 → 鲁棒屏蔽式恢复 → 验证-提交-回滚事务 → SBOM/provenance 采集 → 依赖共因图与 $M_{eff}^{tot}$ → 生态公告监控与级联撤销 → 干扰鲁棒协同覆盖审计 → CertV10 → 接触模式估计 → 接触感知残差分解 → 相位条件可辨识性检验 → 故障/干扰/冲击三分类 → 混合可生存核与落脚决策 → 闭环协同可生存性（内力可行） → 相位同步屏障 → 相位多样互验 → 运动共模图与 $M_{eff}^{tot}$ → CertV12 混合协同证书 → 接触特征/加权保形集 → 集值安全传播 → 探针库与信息价值 → 预测式混合 MPC → 生存管与递归可行性 → 探针-任务联合调度 → 覆盖率追踪与分布偏移告警 → 校准事务与新鲜度门控 → 数据共因与相关覆盖失效 → 递归信任链 → CertV13 数据-预测证书 → VLM 语义接触推理 → VLM 跨模态一致性检验 → 共享控制仲裁协议 → 人机决策简报与证据链节点 → 有效性鲁棒性排行榜 → CertV14 语义-共治-基准证书 → **语义-接触分层地图构建与逐声明溯源** → **冲突驱动异构三角验证与源独立性审计** → **风险加权异构预算分配与局部保守门控** → **基准即契约（隐藏真值/双副本/轮换/污染检测）** → **金丝雀在线地图漂移基准** → **基准完整性证书与副本共谋检测** → **CertV15 语义地图-基准契约证书** → HRC 授权与归因结算 → 回到缺口。本质递进：U47 活体地图；U48 金融层；U49 三层验证；U50 共享场景图迁移界；U51 流式声明证书；U52 容错安全契约中间件；U53 检测-克隆协同恢复；U54 干扰与开源供应链共因显式化；U55 去中心化联邦持续认证；U56 双足混合可生存与闭环协同；U57 分布有效·探针自审·预测生存；U58 语义接地·共治兜底·基准防古德哈特；**U59 把 U58 的全局语义信任根外化为「语义分层地图 + 基准契约 + 风险加权异构三角验证」——从「信任一个 VLM/一次仲裁/一张排行榜」走向「信任一张可逐声明审计、可局部保守、异构性按风险可持续分配的语义-接触地图」**。

**问题归纳**（继承 U58 定义 211–222，U57 199–210，U56 187–198，U55 171–186，U54 159–171，U53 148–158，U52 137–147 等）：

1. **语义无持久外化对象**：U58 的语义先验只在单拍 VLM 输出与瞬时仲裁记录中，无法被逐格/逐层质疑、定位、版本化或回滚；共因失效时没有外部对象暴露矛盾。
2. **$v_{sem}$ 造成全局三元门控同步失语**：VLM/仲裁器/红队同源时三重门控一起失效；全面异构化成本高、不可持续，缺少"把有限异构预算投向哪里"的原则。
3. **排行榜只给聚合排名、无法定位**：无法回答"哪块地形/哪层语义/哪条声明不可信"，因此不能驱动局部异构验证与局部保守模式。
4. **基准自身可被污染/副本共谋**：隐藏测试分布若由与参赛方同源的红队/托管方生成，基准与独立副本可能"自己 OOD"；跨机构双副本也可能共享同一骨干/数据/团队而伪独立。
5. **源独立性不可从模型名称推断**：不同名字的 VLM 可能共享预训练数据/视觉骨干/标注团队，导致 $K_{eff}$ 被高估，三角验证退化为虚假多数。
6. **跨源语义本体/版本漂移**：不同来源的标签空间、时空分辨率、时间戳不一致；合并、冲突解决与回滚缺少事务语义。
7. **基准离线通过 ≠ 部署不漂移**：通过契约后地形/接触分布缓慢漂移，缺少在线金丝雀真值点与漂移检出延迟界。
8. **人类/触觉注入缺少持久溯源与事务验证**：U58 的人类注入只进校准集，未进入可被其他机器人/第三方审计的世界模型；错误注入可长期污染语义。

**解法构想**:

- **I591 SemanticContactLayeredMap 语义-接触分层地图**：持久、版本化的多层地图（几何/摩擦/地形语义/接触模式/不确定性），每格每层标签为可质疑声明 $\ell_{c,l}$ + 不确定集 $\Sigma_{c,l}$ + 溯源集合 $\pi_{c,l}$（来源、模型哈希、时间、权重、签名）；支持地图事务（候选→金丝雀/一致性校验→提交/回滚）。
- **I592 PerClaimProvenanceTrust 逐声明溯源信任**：信任不再是全局二值根，而是逐声明 $\tau(q)$ 由来源独立有效数 $K_{eff}(q)$、校准覆盖、溯源完整度、冲突度、新鲜度合成；按风险权重门控局部 A3/A4。
- **I593 HeterogeneousTriangulation 异构三角验证与冲突驱动再审查**：源独立性图 $G_{src}$ 上的耦合 $\beta^{src}_{ij}$ 与 $K_{eff}$；两源语义距离超阈触发冲突状态，需 ≥3 个两两独立源鲁棒聚合或共享控制仲裁（人类注入带签名入图）；未能三角验证的区域强制局部保守模式。
- **I594 BenchmarkAsContract 基准即契约与语义地图基准 SMB**：独立托管方封存隐藏真值语义层；指标 $\{$语义 precision/recall、保形覆盖、冲突检出延迟、溯源完整度、陈旧率$\}$；契约阈值按风险分层；通过是 CertV15 与热力学预算硬门槛，而非排名。
- **I595 RiskWeightedHeterogeneityAllocation 风险加权异构预算分配**：风险权重 $r(q)$；预算 $B_{het}$ 约束下最大化期望信任增益 $\sum r(q)\Delta\tau(q)$（分数背包/水填充 + 高风险硬约束 $K_{eff}\ge k_{min}$）；不足时减小可用区域、局部保守，而非降低门槛。
- **I596 CanaryMapDriftBenchmark 金丝雀在线地图漂移基准**：随机轮换的金丝雀区域配周期性隐藏真值探针，在线估计地图语义漂移 $\hat\Delta_{map}$ 与检出延迟，触发地图事务复审与基准重提交。
- **I597 BenchmarkIntegrityCertificate 基准完整性证书**：封存承诺 + ≥2 跨机构独立副本 + 隐藏真值轮换 + 污染/泄漏检测 + 副本共谋检测 + 公开审计日志可复现；不满足则 CertV15 及晋升冻结。
- **I598 CertV15 语义地图-基准契约证书**：CertV14 $\wedge$ 地图质量 $\wedge$ 三角验证合规 $\wedge$ 基准契约通过 $\wedge$ 异构可持续 $\wedge$ 基准完整性。

**形式化定义**（U59 定义 223–235，继承 U58 211–222、U57 199–210、U56 187–198、U55 171–186、U54 159–171、U53 148–158、U52 137–147、U51 126–132、U50 120–125、U49–U47 同前）

**定义 223（语义-接触分层地图 SCLM）**：地图 $\mathcal G_t=(\mathcal C,\mathcal L,\{\ell_{c,l}\},\{\Sigma_{c,l}\},\{\pi_{c,l}\},v_t)$，其中 $\mathcal C$ 为几何/接触区域单元，层集合 $\mathcal L=\{l_{geo},l_{fric},l_{ter},l_{mode},l_{unc}\}$，每层有标签空间 $\mathcal Y_l$（如地形语义类、摩擦等级、接触模式）；$\ell_{c,l}\subseteq\mathcal Y_l$ 为该声明的标签集合（允许 credal/概率表示），$\Sigma_{c,l}$ 为其不确定集，$\pi_{c,l}=\{(s_k,m_k,t_k,w_k,\sigma_k)\}$ 为来源 $s_k$、模型/数据哈希 $m_k$、时间、权重、签名；$v_t$ 为单调版本号。声明 $q=(c,l)$ 的真值记为 $y^*_{c,l}$。地图更新必须经定义 230 的事务；多机器人地图合并保留逐来源溯源与冲突，不静默覆盖。

**定义 224（逐声明溯源信任）**：对声明 $q=(c,l)$，
$$\tau(q)=\min\big\{\mathrm{Cov}_{cal}(q),\ \Phi_{prov}(q),\ 1-\Delta_{conf}(q),\ \Phi_{fresh}(q),\ \Phi_{bench}(q)\big\}\in[0,1],$$
其中：
- $\Phi_{prov}(q)=\frac{\sum_{k\in\pi(q)}\mathbf 1[\text{签名有效}\wedge\text{模型卡片存在}]\,w_k}{\sum_{k\in\pi(q)}w_k}$（溯源完整度）；
- $\mathrm{Cov}_{cal}(q)$ 为该区域/层在基准+留出集上的保形覆盖（继承定义 199）；
- $\Delta_{conf}(q)$ 为源间语义分歧度（定义 225）；
- $\Phi_{fresh}(q)=e^{-\lambda_{map}(t-t_{last}(q))}$；
- $\Phi_{bench}(q)\in[0,1]$ 为基准契约中该风险层的历史通过率。
局部门控：仅当 $\tau(q)\ge\tau_{gate}(r(q))$ 才允许该区域进入 A3/A4 正常模式；否则局部保守/冻结，不再依赖全局二元根。

**定义 225（异构三角验证与冲突触发）**：对声明 $q$，各来源给出语义标签/分布 $\hat y_s(q)$；语义距离 $d_{sem}(\hat y_i,\hat y_j;q)$。冲突状态
$$C_{conf}(q)=\mathbf 1\big[\max_{i,j\in\pi(q)}d_{sem}(\hat y_i(q),\hat y_j(q))>\theta_{conf}(q)\big].$$
三角验证集合 $T_q\subseteq\pi(q)$ 须满足两两独立（$\beta^{src}_{ij}\le\epsilon_{ind}$）且 $|T_q|\ge3$；裁决采用鲁棒聚合（Byzantine 多数/中位数）：
$$\hat y^{tri}_q=\arg\min_{y}\ \mathrm{median}_{s\in T_q}\,d_{sem}(y,\hat y_s(q)).$$
若无法形成 $T_q$ 或聚合置信不足，则升级到共享控制仲裁（定义 213）由人类注入带签名锚定并写入地图事务；期间该区域进入局部保守模式。冲突区域集合 $\mathcal R_{conf}=\{q:C_{conf}(q)=1\}$。

**定义 226（源独立性图与有效独立源数）**：源独立性图 $G_{src}=(\mathcal S,E_{src})$，边耦合 $\beta^{src}_{ss'}=1-\prod_{x\in\{model,data,team,infra,ontology,custodian\}}(1-\beta^x_{ss'})$；$\beta^{src}_{ss'}\le\epsilon_{ind}$ 视为独立。对声明 $q$ 的来源权重归一化 $p_s=w_s/\sum_{s'\in\pi(q)}w_{s'}$，定义
$$K_{eff}(q)=\frac{1}{\sum_{s,s'\in\pi(q)}p_s p_{s'}\rho_{ss'}},\qquad \rho_{ss}=1,\ \rho_{ss'}=\beta^{src}_{ss'}\ (s\ne s').$$
故完全独立等权时 $K_{eff}=|\pi(q)|$，完全相关时 $K_{eff}=1$。高风险声明须满足 $K_{eff}(q)\ge k_{min}(r(q))$，否则强制保守模式或追加独立源；$G_{src}$ 须由独立性审计（定义 232）定期复核，禁止仅凭模型名判定独立。

**定义 227（基准即契约 Semantic Map Benchmark, SMB）**：基准 $\mathcal B=(\mathcal Y^{gt}_{hidden},\mathcal Q_b,\mathcal E_{proto},\mathcal C_{cont},\mathcal R_{rep},T_{rot})$：
- $\mathcal Y^{gt}_{hidden}$：独立托管方封存的隐藏真值语义层（地形类、摩擦、接触模式），带密码学承诺，永不用于训练；
- $\mathcal Q_b$：跨单元/层/场景的基准查询集；
- $\mathcal E_{proto}$：确定性、可由公开审计日志复现的评测协议；
- $\mathcal C_{cont}$：按风险分层的契约阈值；
- $\mathcal R_{rep}$：≥2 个跨机构独立副本（不同团队/基础设施/数据管道），要求交叉一致；
- $T_{rot}$：隐藏真值与原型的轮换周期。
基准通过为**硬契约**：$\mathrm{BenchPass}\implies$ 允许对应风险层 A3/A4 与证书晋升；失败则扣除热力学预算并冻结高风险层。

**定义 228（地图质量指标）**：基准指标
$$\mathcal M^{map}=\{M^{map}_1\text{ 语义宏F1},\ M^{map}_2\text{ 保形覆盖偏差},\ M^{map}_3\text{ 冲突检出延迟/虚警},\ M^{map}_4\text{ 溯源完整度},\ M^{map}_5\text{ 陈旧/漂移率},\ M^{map}_6\text{ 金丝雀通过率}\},$$
其中 $M^{map}_2=\hat c^{sem}_W-(1-\alpha)\ge-\epsilon_{cov}$，$M^{map}_3$ 含 $\tau_{conf}$ 与虚警率；契约阈值为 $\mathcal C_{cont}=\{\theta^{map}_j(r)\}$，按风险权重 $r$ 分层。

**定义 229（风险加权异构预算分配）**：声明风险权重
$$r(q)=\hat U(q)\cdot\mathrm{Consequence}(q)\cdot\big(1+\eta\,h_{conf}(q)\big),$$
$\hat U(q)\in[0,1]$ 为不确定度，$\mathrm{Consequence}$ 来自可生存核/任务后果（继承定义 204），$h_{conf}$ 为历史冲突强度。异构动作 $a\in\mathcal A_{het}$（独立 VLM 查询、探针、人类复核、独立基准副本评测）有成本 $c_a$ 与期望信任增益 $\Delta\tau_a(q)$。分配问题
$$\pi^*=\arg\max_{\pi\subseteq\mathcal A_{het}}\ \sum_{a\in\pi}r(q_a)\,\Delta\tau_a(q_a)\quad \text{s.t.}\ \sum_{a\in\pi}c_a\le B_{het}\ \wedge\ \forall q\in\mathcal H^{risk}:\ K_{eff}(q)\ge k_{min}(r(q)),$$
其中 $\mathcal H^{risk}=\{q:r(q)\ge r_{hi}\}$；在线用按 $r\Delta\tau/c$ 排序的分数背包/水填充求解，硬约束不满足时收缩可用区域并触发局部保守模式。异构消耗与基准通过奖励共同计入热力学预算（继承定义 221）。

**定义 230（地图事务与回滚）**：候选地图 $\mathcal G^{cand}$ 由证据批次 $\Delta E$ 生成；提交前须通过四检：(i) 本体/几何一致性；(ii) 金丝雀基准子集通过；(iii) 溯源完整度 $\Phi_{prov}$ 达标；(iv) 冲突声明闭合（三角验证或仲裁记录）。全通过则 $\mathcal G_t\leftarrow\mathcal G^{cand},v_t\leftarrow v_t+1$；否则回滚到 $v_{t-1}$ 并记录失败事务。事务日志为默克尔证据链节点（继承定义 213），支持第三方面部复现；人类注入同样以签名事务入图，禁止旁路写入。

**定义 231（金丝雀区域与在线地图漂移基准）**：金丝雀集 $\mathcal C^{canary}\subset\mathcal C$ 随机轮换，配周期刷新的隐藏真值 $y^{gt}_{canary}$（由独立托管方或可信探针提供），每 $T_{can}$ 拍在线核验：
$$\hat\Delta_{map}=\frac{1}{|\mathcal C^{canary}|}\sum_{c\in\mathcal C^{canary}}\mathbf 1\big[\ell_{c,l}\not\ni y^{gt}_{c,l}\big].$$
若 $\hat\Delta_{map}>\theta_{drift}$ 或漂移率增速超阈，触发漂移告警：局部 A3/A4 冻结、地图事务复审、基准重提交；金丝雀位置与真值不得进入训练/校准，轮换与泄露审计记录在案。

**定义 232（基准完整性证书与副本共谋检测）**：$\mathrm{BI}=( \text{封存承诺}, \mathcal R_{rep}, T_{rot}, \text{污染检测}, \text{副本独立性审计})$；
- 封存承诺：真值哈希上链/可信时间戳，提交前不可读；
- 副本独立性：$\forall r_i,r_j\in\mathcal R_{rep},\ \beta^{src}_{r_i r_j}\le\epsilon_{ind}^{rep}$，共享团队/数据/骨干/托管基础设施即判合谋；
- 污染检测：训练集成员推断/标签泄漏扫描/查询竞速检测；
- 轮换与审计日志公开可复现。
定义副本共谋项 $\zeta_{bench}=\Pr(\text{副本共因失效})\cdot\rho^{rep}_{shared}$；CertV15 要求 $\zeta_{bench}\le\zeta_{max}^{bench}$。

**定义 233（地图语义共因与可持续异构界）**：设 $E_{map}(q)$ 为声明 $q$ 语义错误导致不安全接触决策。在源条件独立且 $|T_q|\ge 2f+1$、至多 $f$ 个错误源的条件下，鲁棒聚合误差界
$$\Pr(E_{map}(q))\le\sum_{k=f+1}^{|T_q|}\binom{|T_q|}{k}\varepsilon^{k}(1-\varepsilon)^{|T_q|-k}\le\exp\big(-2|T_q|(\tfrac12-\tfrac{f}{|T_q|})^2\big).$$
若存在共享共因 $v_{map}$ 使多源同时失效，则
$$\Pr(E_{map}(q))\ge\Pr(v_{map}\text{ 失效})\cdot\prod_{s\in\pi(q)}(1-\varepsilon_s)>0,\qquad \zeta_{map}=\Pr(v_{map}\text{ 失效})\cdot\rho^{src}_{shared}.$$
可持续异构要求：高风险 $\mathcal H^{risk}$ 上 $K_{eff}(q)\ge k_{min}$ 且 $\zeta_{map}\le\zeta_{max}^{map}$；否则强制局部保守并禁止 A3/A4。此界把 U58 的全局 $v_{sem}$ 风险**局部化**为逐声明残差，但不消除共因本身。

**定义 234（语义地图-基准契约证书 CertV15）**：
$$\mathrm{CertV15}=\mathrm{CertV14}\wedge\mathrm{MapQualityOK}\wedge\mathrm{TriangulationOK}\wedge\mathrm{BenchmarkContractOK}\wedge\mathrm{HetSustainOK}\wedge\mathrm{BenchmarkIntegrityOK},$$
其中
$$\mathrm{MapQualityOK}:=\forall q:\ \tau(q)\ge\tau_{gate}(r(q))\ \wedge\ \Phi_{prov}(q)\ge\phi_{min},$$
$$\mathrm{TriangulationOK}:=\forall q\in\mathcal R_{conf}:\ (|T_q|\ge3\wedge\text{两两独立}\wedge\text{聚合记录入链})\ \vee\ \text{仲裁记录入链},$$
$$\mathrm{BenchmarkContractOK}:=\mathcal M^{map}\succeq\mathcal C_{cont}\ \wedge\ \text{双副本一致},$$
$$\mathrm{HetSustainOK}:=\forall q\in\mathcal H^{risk}:\ K_{eff}(q)\ge k_{min}(r(q))\ \vee\ \text{局部保守已生效},$$
$$\mathrm{BenchmarkIntegrityOK}:=\zeta_{bench}\le\zeta_{max}^{bench}\ \wedge\ \mathrm{BI}=\text{通过}.$$
证书附带 map_manifest $=(\text{版本 }v_t,\ \mathcal M^{map},\ \zeta_{map})$、triangulation_manifest $=(\mathcal R_{conf},T_q,\text{独立性审计})$、benchmark_manifest $=(\text{契约版本},\text{双副本哈希},\text{轮换记录},\zeta_{bench})$。

**定义 235（递归信任链扩展）**：
$$\mathrm{Trust}_{tot}=\min\big(\mathrm{Trust}_{CertV14},\ \text{地图语义质量},\ \text{源独立性},\ \text{基准契约},\ \text{异构可持续性},\ \text{基准完整性}\big).$$
逐声明/逐环校验，任一声明或环缺失即局部降级；全局最弱环决定联邦证书层级。

**复杂度分析**：地图查询 $O(\log|\mathcal C|+|\mathcal L|)$ <0.5ms；逐声明信任 $O(|\pi(q)|)$ <0.3ms；冲突检测 $O(k^2)$ 仅在写入/周期检查；风险加权分配 $O(|\mathcal Q|\log|\mathcal Q|)$ 周期/事件驱动 <2ms；金丝雀核验批处理离线/低频；基准复现与双副本评测离线/周度；地图事务提交含默克尔日志 <0.5ms；基准完整性审计离线。在线热成本较 U58 增加约 2–4%（地图查询/信任门控/冲突检查），VLM/仲裁/基准复现均异步或离线，不阻塞控制拍。

**风险**: 地图语义陈旧/缓慢漂移；跨源标签本体不一致导致虚假冲突或合并错误；源独立性图滞后/错误导致 $K_{eff}$ 虚高；三角验证成本与延迟；封存真值泄漏或污染；基准契约过拟合/僵化；风险权重估计偏差导致异构预算错配；金丝雀区域被探测/污染；副本共谋与托管方共因；人类注入恶意/疲劳；地图事务活锁；联邦地图合并冲突与存储膨胀；证据链回滚重放；$\zeta_{map}$ 估计主观；基准契约被古德哈特元层面过拟合。

**最大风险**: **基准-独立性-托管三方共因 $v_{bench}$ 成为新的终极信任根**——隐藏真值托管方、跨机构双副本、源独立性审计若共享同一标注团队/基础模型/本体标准/基础设施，则"独立三角验证"与"双副本一致"只是**同源一致的幻觉**：地图上冲突被抹平、$K_{eff}$ 被系统性高估、基准契约在最需要时给出虚假通过，CertV15 的六重门控退化为自证循环。缓解只能压缩：强制基准托管方/副本/独立性审计的三方异构与轮换、$\zeta_{bench}$ 与 $\zeta_{map}$ 硬门控、公开可复现审计、保留 U58 递归信任链最弱环与局部保守模式作为不可绕过的兜底——但"独立性的可验证性"本身没有绝对外部锚点，这是下一轮（U60）必须直面的「无外部锚点的独立性证明与共因可辨识性」问题。
<!-- IDEA:END -->


<!-- ARTIFACT:START -->
## 59. 语义建图·基准即契约·异构三角验证的可持续信任根运行时 · Semantic-Map-Grounded Benchmark-as-Contract Heterogeneity-Sustained Validity Runtime (SMG-BCH) · UniBiped-X · CertV15 语义地图-基准契约证书 · SemanticContactLayeredMap 语义接触分层地图 · PerClaimProvenanceTrust 逐声明溯源信任 · HeterogeneousTriangulation 异构三角验证 · BenchmarkAsContract 基准即契约 · RiskWeightedHeterogeneityAllocation 风险加权异构预算分配 · CanaryMapDriftBenchmark 金丝雀地图漂移基准 · BenchmarkIntegrityCertificate 基准完整性证书

**动机**: U58 把「有效性层静默失效」兜底升级为「VLM 语义证据源 + 人机共治仲裁 + 外部有效性排行榜」，但留下不可闭合的硬核：**语义-共治-基准三位一体的共因 $v_{sem}$**（VLM/仲裁器/红队共享模型家族/数据/团队时三重门控同步失语），且异构化在资源受限下不可持续；更根本的是，U58 的语义只存在于单拍 VLM 输出与瞬时仲裁记录，没有持久、可逐声明质疑/修订/回滚的世界模型，排行榜只给联邦聚合排名、无法定位到具体地形区域/语义层。本轮两个灵感词逐条击穿：

- **语义建图 vs 单拍语义先验**：引入**语义-接触分层地图（SCLM，定义 223）**，把语义从"某模型的属性"外化为地图上逐格逐层的**可质疑声明**，每声明携带不确定集与带签名/模型哈希/时间的溯源 $\pi_{c,l}$；VLM、触觉/本体估计、人类锚定、其它机器人观测、离线基准真值作为异源证据写入同一地图并显式暴露冲突；地图版本化+事务可回滚。信任从全局二元根 $\mathrm{Trust}_{tot}$ 下沉到逐声明 $\tau(q)$（定义 224），把 $v_{sem}$ 的破坏局部化。
- **基准测试 vs 排行榜排名**：引入**基准即契约（Benchmark-as-Contract / SMB，定义 227）**：独立托管方封存隐藏真值语义层，按风险分层对地图语义质量（F1、保形覆盖、冲突检出延迟、溯源完整度、陈旧率、金丝雀通过率）做可复现压力测，通过是 CertV15 与热力学预算硬契约；强制 ≥2 跨机构独立副本、隐藏真值轮换、污染检测与公开审计日志，并检测副本共谋（定义 232）。
- **可持续异构性**：引入**风险加权异构预算分配（定义 229）**：以地图风险权重 $r(q)$ 在预算 $B_{het}$ 下把独立三角验证/探针/人类复核/基准复现优先投向高风险声明，要求 $K_{eff}(q)\ge k_{min}$（定义 226），不足时**局部保守而非假装可信**；辅以**金丝雀在线漂移基准**（定义 231）持续检出离线通过后的部署漂移。

核心转向：**U58 把有效性兜底做成"语义证据源 + 共治仲裁 + 外部排行榜"；U59 把其全局信任根外化为"一张可逐声明审计、可局部保守、异构性按风险可持续分配的语义-接触分层地图 + 基准即契约"**。最大风险从 U58 的「$v_{sem}$ 共因」推进为「**基准-独立性-托管三方共因 $v_{bench}$ 让"独立三角验证"与"双副本一致"沦为同源幻觉**」。

**符号继承**: U58 定义 211–222（VLM 后验 $\hat p^{vlm}_m$、语义假设集 $\mathcal H^{sem}_t$、跨模态一致性 $C^{cross}_t$、仲裁状态机 $\mathcal A$、权威分配 $\alpha^{auth}$、意图一致性 $\mathcal I^{intent}$、裁决 Cut、证据链 $\mathcal E^{arb}$、隐藏测试分布 $\mathcal P^{test}_{hidden}$、帕累托前沿 $\mathcal P^*$、语义共因 $\zeta_{sem}$、CertV14）；U57 定义 199–210（加权保形集 $\widehat M_t$、覆盖率 $\hat c_W$、校准事务、递归信任链 $\mathrm{Trust}_{tot}$、CertV13）；U56 187–198；U55 171–186；U54 159–171；U53/U52/U51/U50/U49/U48/U47 同前。新增：语义-接触分层地图 $\mathcal G_t$、声明 $q=(c,l)$、逐声明信任 $\tau(q)$、溯源 $\pi_{c,l}$、冲突 $C_{conf}(q)$、三角验证集 $T_q$、源独立性图 $G_{src}$、有效独立源数 $K_{eff}(q)$、基准契约 $\mathcal B$、地图质量指标 $\mathcal M^{map}$、风险权重 $r(q)$、异构预算 $B_{het}$、金丝雀漂移 $\hat\Delta_{map}$、基准共因 $\zeta_{bench}$、CertV15。

### 形式化定义（U59 定义 223–235，继承 U58 211–222、U57 199–210、U56 187–198、U55 171–186、U54 159–171、U53 148–158、U52 137–147、U51 126–132、U50 120–125、U49–U47 同前）

**定义 223（语义-接触分层地图 SCLM）**：地图 $\mathcal G_t=(\mathcal C,\mathcal L,\{\ell_{c,l}\},\{\Sigma_{c,l}\},\{\pi_{c,l}\},v_t)$，其中 $\mathcal C$ 为几何/接触区域单元，层集合 $\mathcal L=\{l_{geo},l_{fric},l_{ter},l_{mode},l_{unc}\}$，每层有标签空间 $\mathcal Y_l$（如地形语义类、摩擦等级、接触模式）；$\ell_{c,l}\subseteq\mathcal Y_l$ 为该声明的标签集合（允许 credal/概率表示），$\Sigma_{c,l}$ 为其不确定集，$\pi_{c,l}=\{(s_k,m_k,t_k,w_k,\sigma_k)\}$ 为来源 $s_k$、模型/数据哈希 $m_k$、时间、权重、签名；$v_t$ 为单调版本号。声明 $q=(c,l)$ 的真值记为 $y^*_{c,l}$。地图更新必须经定义 230 的事务；多机器人地图合并保留逐来源溯源与冲突，不静默覆盖。

**定义 224（逐声明溯源信任）**：对声明 $q=(c,l)$，
$$\tau(q)=\min\big\{\mathrm{Cov}_{cal}(q),\ \Phi_{prov}(q),\ 1-\Delta_{conf}(q),\ \Phi_{fresh}(q),\ \Phi_{bench}(q)\big\}\in[0,1],$$
其中：
- $\Phi_{prov}(q)=\frac{\sum_{k\in\pi(q)}\mathbf 1[\text{签名有效}\wedge\text{模型卡片存在}]\,w_k}{\sum_{k\in\pi(q)}w_k}$（溯源完整度）；
- $\mathrm{Cov}_{cal}(q)$ 为该区域/层在基准+留出集上的保形覆盖（继承定义 199）；
- $\Delta_{conf}(q)$ 为源间语义分歧度（定义 225）；
- $\Phi_{fresh}(q)=e^{-\lambda_{map}(t-t_{last}(q))}$；
- $\Phi_{bench}(q)\in[0,1]$ 为基准契约中该风险层的历史通过率。
局部门控：仅当 $\tau(q)\ge\tau_{gate}(r(q))$ 才允许该区域进入 A3/A4 正常模式；否则局部保守/冻结，不再依赖全局二元根。

**定义 225（异构三角验证与冲突触发）**：对声明 $q$，各来源给出语义标签/分布 $\hat y_s(q)$；语义距离 $d_{sem}(\hat y_i,\hat y_j;q)$。冲突状态
$$C_{conf}(q)=\mathbf 1\big[\max_{i,j\in\pi(q)}d_{sem}(\hat y_i(q),\hat y_j(q))>\theta_{conf}(q)\big].$$
三角验证集合 $T_q\subseteq\pi(q)$ 须满足两两独立（$\beta^{src}_{ij}\le\epsilon_{ind}$）且 $|T_q|\ge3$；裁决采用鲁棒聚合（Byzantine 多数/中位数）：
$$\hat y^{tri}_q=\arg\min_{y}\ \mathrm{median}_{s\in T_q}\,d_{sem}(y,\hat y_s(q)).$$
若无法形成 $T_q$ 或聚合置信不足，则升级到共享控制仲裁（定义 213）由人类注入带签名锚定并写入地图事务；期间该区域进入局部保守模式。冲突区域集合 $\mathcal R_{conf}=\{q:C_{conf}(q)=1\}$。

**定义 226（源独立性图与有效独立源数）**：源独立性图 $G_{src}=(\mathcal S,E_{src})$，边耦合 $\beta^{src}_{ss'}=1-\prod_{x\in\{model,data,team,infra,ontology,custodian\}}(1-\beta^x_{ss'})$；$\beta^{src}_{ss'}\le\epsilon_{ind}$ 视为独立。对声明 $q$ 的来源权重归一化 $p_s=w_s/\sum_{s'\in\pi(q)}w_{s'}$，定义
$$K_{eff}(q)=\frac{1}{\sum_{s,s'\in\pi(q)}p_s p_{s'}\rho_{ss'}},\qquad \rho_{ss}=1,\ \rho_{ss'}=\beta^{src}_{ss'}\ (s\ne s').$$
故完全独立等权时 $K_{eff}=|\pi(q)|$，完全相关时 $K_{eff}=1$。高风险声明须满足 $K_{eff}(q)\ge k_{min}(r(q))$，否则强制保守模式或追加独立源；$G_{src}$ 须由独立性审计（定义 232）定期复核，禁止仅凭模型名判定独立。

**定义 227（基准即契约 Semantic Map Benchmark, SMB）**：基准 $\mathcal B=(\mathcal Y^{gt}_{hidden},\mathcal Q_b,\mathcal E_{proto},\mathcal C_{cont},\mathcal R_{rep},T_{rot})$：
- $\mathcal Y^{gt}_{hidden}$：独立托管方封存的隐藏真值语义层（地形类、摩擦、接触模式），带密码学承诺，永不用于训练；
- $\mathcal Q_b$：跨单元/层/场景的基准查询集；
- $\mathcal E_{proto}$：确定性、可由公开审计日志复现的评测协议；
- $\mathcal C_{cont}$：按风险分层的契约阈值；
- $\mathcal R_{rep}$：≥2 个跨机构独立副本（不同团队/基础设施/数据管道），要求交叉一致；
- $T_{rot}$：隐藏真值与原型的轮换周期。
基准通过为**硬契约**：$\mathrm{BenchPass}\implies$ 允许对应风险层 A3/A4 与证书晋升；失败则扣除热力学预算并冻结高风险层。

**定义 228（地图质量指标）**：基准指标
$$\mathcal M^{map}=\{M^{map}_1\text{ 语义宏F1},\ M^{map}_2\text{ 保形覆盖偏差},\ M^{map}_3\text{ 冲突检出延迟/虚警},\ M^{map}_4\text{ 溯源完整度},\ M^{map}_5\text{ 陈旧/漂移率},\ M^{map}_6\text{ 金丝雀通过率}\},$$
其中 $M^{map}_2=\hat c^{sem}_W-(1-\alpha)\ge-\epsilon_{cov}$，$M^{map}_3$ 含 $\tau_{conf}$ 与虚警率；契约阈值为 $\mathcal C_{cont}=\{\theta^{map}_j(r)\}$，按风险权重 $r$ 分层。

**定义 229（风险加权异构预算分配）**：声明风险权重
$$r(q)=\hat U(q)\cdot\mathrm{Consequence}(q)\cdot\big(1+\eta\,h_{conf}(q)\big),$$
$\hat U(q)\in[0,1]$ 为不确定度，$\mathrm{Consequence}$ 来自可生存核/任务后果（继承定义 204），$h_{conf}$ 为历史冲突强度。异构动作 $a\in\mathcal A_{het}$（独立 VLM 查询、探针、人类复核、独立基准副本评测）有成本 $c_a$ 与期望信任增益 $\Delta\tau_a(q)$。分配问题
$$\pi^*=\arg\max_{\pi\subseteq\mathcal A_{het}}\ \sum_{a\in\pi}r(q_a)\,\Delta\tau_a(q_a)\quad \text{s.t.}\ \sum_{a\in\pi}c_a\le B_{het}\ \wedge\ \forall q\in\mathcal H^{risk}:\ K_{eff}(q)\ge k_{min}(r(q)),$$
其中 $\mathcal H^{risk}=\{q:r(q)\ge r_{hi}\}$；在线用按 $r\Delta\tau/c$ 排序的分数背包/水填充求解，硬约束不满足时收缩可用区域并触发局部保守模式。异构消耗与基准通过奖励共同计入热力学预算（继承定义 221）。

**定义 230（地图事务与回滚）**：候选地图 $\mathcal G^{cand}$ 由证据批次 $\Delta E$ 生成；提交前须通过四检：(i) 本体/几何一致性；(ii) 金丝雀基准子集通过；(iii) 溯源完整度 $\Phi_{prov}$ 达标；(iv) 冲突声明闭合（三角验证或仲裁记录）。全通过则 $\mathcal G_t\leftarrow\mathcal G^{cand},v_t\leftarrow v_t+1$；否则回滚到 $v_{t-1}$ 并记录失败事务。事务日志为默克尔证据链节点（继承定义 213），支持第三方复现；人类注入同样以签名事务入图，禁止旁路写入。

**定义 231（金丝雀区域与在线地图漂移基准）**：金丝雀集 $\mathcal C^{canary}\subset\mathcal C$ 随机轮换，配周期刷新的隐藏真值 $y^{gt}_{canary}$（由独立托管方或可信探针提供），每 $T_{can}$ 拍在线核验：
$$\hat\Delta_{map}=\frac{1}{|\mathcal C^{canary}|}\sum_{c\in\mathcal C^{canary}}\mathbf 1\big[\ell_{c,l}\not\ni y^{gt}_{c,l}\big].$$
若 $\hat\Delta_{map}>\theta_{drift}$ 或漂移率增速超阈，触发漂移告警：局部 A3/A4 冻结、地图事务复审、基准重提交；金丝雀位置与真值不得进入训练/校准，轮换与泄露审计记录在案。

**定义 232（基准完整性证书与副本共谋检测）**：$\mathrm{BI}=( \text{封存承诺}, \mathcal R_{rep}, T_{rot}, \text{污染检测}, \text{副本独立性审计})$；
- 封存承诺：真值哈希上链/可信时间戳，提交前不可读；
- 副本独立性：$\forall r_i,r_j\in\mathcal R_{rep},\ \beta^{src}_{r_i r_j}\le\epsilon_{ind}^{rep}$，共享团队/数据/骨干/托管基础设施即判合谋；
- 污染检测：训练集成员推断/标签泄漏扫描/查询竞速检测；
- 轮换与审计日志公开可复现。
定义副本共谋项 $\zeta_{bench}=\Pr(\text{副本共因失效})\cdot\rho^{rep}_{shared}$；CertV15 要求 $\zeta_{bench}\le\zeta_{max}^{bench}$。

**定义 233（地图语义共因与可持续异构界）**：设 $E_{map}(q)$ 为声明 $q$ 语义错误导致不安全接触决策。在源条件独立且 $|T_q|\ge 2f+1$、至多 $f$ 个错误源的条件下，鲁棒聚合误差界
$$\Pr(E_{map}(q))\le\sum_{k=f+1}^{|T_q|}\binom{|T_q|}{k}\varepsilon^{k}(1-\varepsilon)^{|T_q|-k}\le\exp\big(-2|T_q|(\tfrac12-\tfrac{f}{|T_q|})^2\big).$$
若存在共享共因 $v_{map}$ 使多源同时失效，则
$$\Pr(E_{map}(q))\ge\Pr(v_{map}\text{ 失效})\cdot\prod_{s\in\pi(q)}(1-\varepsilon_s)>0,\qquad \zeta_{map}=\Pr(v_{map}\text{ 失效})\cdot\rho^{src}_{shared}.$$
可持续异构要求：高风险 $\mathcal H^{risk}$ 上 $K_{eff}(q)\ge k_{min}$ 且 $\zeta_{map}\le\zeta_{max}^{map}$；否则强制局部保守并禁止 A3/A4。此界把 U58 的全局 $v_{sem}$ 风险**局部化**为逐声明残差，但不消除共因本身。

**定义 234（语义地图-基准契约证书 CertV15）**：
$$\mathrm{CertV15}=\mathrm{CertV14}\wedge\mathrm{MapQualityOK}\wedge\mathrm{TriangulationOK}\wedge\mathrm{BenchmarkContractOK}\wedge\mathrm{HetSustainOK}\wedge\mathrm{BenchmarkIntegrityOK},$$
其中
$$\mathrm{MapQualityOK}:=\forall q:\ \tau(q)\ge\tau_{gate}(r(q))\ \wedge\ \Phi_{prov}(q)\ge\phi_{min},$$
$$\mathrm{TriangulationOK}:=\forall q\in\mathcal R_{conf}:\ (|T_q|\ge3\wedge\text{两两独立}\wedge\text{聚合记录入链})\ \vee\ \text{仲裁记录入链},$$
$$\mathrm{BenchmarkContractOK}:=\mathcal M^{map}\succeq\mathcal C_{cont}\ \wedge\ \text{双副本一致},$$
$$\mathrm{HetSustainOK}:=\forall q\in\mathcal H^{risk}:\ K_{eff}(q)\ge k_{min}(r(q))\ \vee\ \text{局部保守已生效},$$
$$\mathrm{BenchmarkIntegrityOK}:=\zeta_{bench}\le\zeta_{max}^{bench}\ \wedge\ \mathrm{BI}=\text{通过}.$$
证书附带 map_manifest $=(\text{版本 }v_t,\ \mathcal M^{map},\ \zeta_{map})$、triangulation_manifest $=(\mathcal R_{conf},T_q,\text{独立性审计})$、benchmark_manifest $=(\text{契约版本},\text{双副本哈希},\text{轮换记录},\zeta_{bench})$。

**定义 235（递归信任链扩展）**：
$$\mathrm{Trust}_{tot}=\min\big(\mathrm{Trust}_{CertV14},\ \text{地图语义质量},\ \text{源独立性},\ \text{基准契约},\ \text{异构可持续性},\ \text{基准完整性}\big).$$
逐声明/逐环校验，任一声明或环缺失即局部降级；全局最弱环决定联邦证书层级。

### 算法 U59-SMG-BCH（Semantic-Map-Grounded Benchmark-as-Contract Heterogeneity-Sustained）

```python
# ── 双足智能体单拍：地图语义查询 → 逐声明信任门控 → VLM/触觉证据入图 → 冲突三角验证
#    → 风险加权异构预算 → 集值可生存 MPC → 局部保守/共治仲裁 → 地图事务 → CertV15 ──
def U59_smg_bch_agent_tick(agent, Map, M_bus, federation, t_cycle):
    # 0. 邻居/共享观测（继承 U58）
    nbr = {j: federation.get_state(j) for j in agent.neighbors}
    shared_obs = federation.get_shared_observations(agent.id)

    # 1. 查询语义-接触分层地图（定义 223）：定位当前接触区域/单元的语义声明
    c_now, layer_hits = agent.sem_map.query(agent.state.pos, agent.foot_contacts())
    # 局部信任与风险门控（定义 224/229）
    tau_region = min(claim_trust(agent.sem_map, q, Map) for q in layer_hits)
    r_region = risk_weight(agent.sem_map, c_now, agent.state, Map)
    local_conservative = (tau_region < Map.tau_gate(r_region) or
                          (r_region >= Map.r_hi and
                           effective_independent_sources(agent.sem_map, c_now,
                                                         Map.g_src) < Map.k_min(r_region)))
    if local_conservative:
        agent.downgrade_local(region=c_now, reason="map_claim_untrusted", tau=tau_region)

    # 2. VLM 语义接触推理（异步，继承 U58 定义 211/212）
    z_vis, z_lang, z_tac = agent.multimodal_observations()
    vlm_future = agent.vlm_predictor.predict_async(z_vis, z_lang, z_tac)

    # 3. 加权保形接触集/OOD（定义 199，仅在局部门控允许时用于 A3/A4）
    z_t = agent.contact_features()
    M_hat, ods_t = agent.conformal_contact.predict(z_t)
    theta_t, Theta_hat = agent.phase_conformal.predict(agent.gait_events)

    # 4. 集值安全传播（定义 200）
    T_imp_set = union_impulse_windows(M_hat, agent.contact_schedule)
    in_impulse = t_cycle in T_imp_set
    if len(M_hat) >= 2 or ods_t > Map.tau_ood:
        agent.hold_mode_marginal_hypotheses(M_hat)
        agent.downgrade(reason="contact_set_ambiguous", ods=ods_t)

    # 5. 覆盖率与分布偏移（定义 206）
    agent.coverage_tracker.update(M_hat=M_hat, realized=agent.contact_truth_proxy(z_t))
    if agent.coverage_tracker.alarm():
        agent.calib_txn.request_recalibration()
        agent.probe_scheduler.prioritize()
        agent.downgrade(reason="coverage_alarm")

    # 6. VLM/触觉/人类证据写入地图（定义 223/230：先入候选缓冲，不直接改已提交地图）
    evidence_batch = []
    if vlm_future.done():
        vlm_out = vlm_future.result()
        C_cross = cross_modal_consistency(vlm_out, agent.state, agent.last_action)
        agent.vlm_consistency_log.append(C_cross)
        if C_cross >= Map.tau_cross and vlm_out.uncertainty_interval in Map.U_adm:
            evidence_batch.append(MapEvidence(
                claim_region=c_now, layer="ter", labels=vlm_out.semantic_hypotheses,
                source="vlm", model_hash=agent.vlm_predictor.model_hash(),
                t=t_cycle, weight=Map.omega_vlm, sig=agent.sign(vlm_out)))
        else:
            agent.vlm_hint_log.append(vlm_out)  # 仅提示不入图（继承定义 212）
    # 触觉/本体估计与人类/邻居锚定作为独立来源追加
    evidence_batch.append(MapEvidence(
        claim_region=c_now, layer="mode",
        labels=agent.contact_estimator.semantic_set(z_t),
        source="tactile_proprio", model_hash=agent.contact_estimator.hash(),
        t=t_cycle, weight=Map.omega_tac, sig=agent.sign(z_t)))
    for anchor in agent.pending_human_anchors():
        evidence_batch.append(MapEvidence(
            claim_region=anchor.region, layer=anchor.layer, labels={anchor.label},
            source="human_anchor", model_hash="human", t=t_cycle,
            weight=Map.omega_human, sig=anchor.signature))

    # 7. 冲突检测与汇聚（定义 225）：候选证据与已提交地图声明比对
    for ev in evidence_batch:
        conf = conflict_score(agent.sem_map, ev, Map.theta_conf)
        if conf == 1 and ev.claim_region not in agent.arbitration_pending_regions:
            # 触发异构三角验证：调度 ≥3 两两独立源（按定义 226 检查 K_eff）
            if effective_independent_sources(agent.sem_map, ev.claim_region,
                                             Map.g_src) < 3:
                agent.request_triangulation(ev.claim_region, Map)
            else:
                verdict = robust_triangulate(agent.sem_map, ev, T_min=3, Map=Map)
                if verdict is None:
                    agent.escalate_shared_control(ev.claim_region,
                                                  reason="semantic_conflict")
                    agent.downgrade_local(ev.claim_region, reason="conflict_unresolved")

    # 8. 风险加权异构预算分配（定义 229，周期/事件驱动）：把有限异构检查投向高风险声明
    if agent.het_scheduler.due(t_cycle):
        alloc = allocate_heterogeneity_budget(
            claims=agent.sem_map.claims_in_range(agent.sensor_range),
            risk_fn=lambda q: risk_weight(agent.sem_map, q, agent.state, Map),
            budget=agent.hetero_budget.remaining(Map),
            k_min=Map.k_min, g_src=Map.g_src, tau_gate=Map.tau_gate)
        for action in alloc:
            agent.schedule_hetero_check(action)  # 独立 VLM/探针/人类复核/副本评测

    # 9. 相位条件可辨识性 + 浮动基座标定（继承 U56/U58）
    X_t = build_residual_tensor(agent, Map)
    mu_m, sigma_min = phase_conditioned_identifiability(X_t, M_hat, Map)
    if in_impulse or mu_m < Map.mu_min_worst(M_hat) or sigma_min < Map.mu0_worst(M_hat):
        agent.hold_attribution({f, i, impact}); agent.downgrade(reason="contact_unidentifiable")
        o = None
    else:
        o = M_FT.detector.detect(X_t) if tensor_energy(X_t) >= Map.e_det_trigger else None

    # 10. 预测式混合生存 MPC（定义 203）与集值管（定义 204）
    probe_cands = agent.probe_scheduler.candidates(
        gate=(underline_V(agent, M_hat) >= Map.V_probe_gate) and (not in_impulse))
    sol = hybrid_viability_mpc(
        agent.state, H=Map.H_mpc, M_hat=M_hat, viab_terminal=Map.viab_table_H,
        T_imp_set=T_imp_set, probe_cands=probe_cands, probe_value_fn=info_value,
        coop_peers=nbr, friction=Map.friction_cones,
        phase=(theta_t, Theta_hat, nbr, Map.Theta_adm))
    if sol.timeout:
        p_step, sigma = greedy_viability_fallback(agent, M_hat)
        agent.downgrade(reason="mpc_timeout")
    else:
        p_step, sigma, lam, pi = sol.unpack()
    V_under = min(viability_margin(p_step, agent.state, m, Map.viab_table) for m in M_hat)
    if V_under < Map.eta_tube or local_conservative:
        p_step = conservative_mode_fallback(agent, M_hat)
        agent.downgrade(reason="tube_margin_or_map_untrusted")

    # 11. 闭环协同/相位屏障（继承 U56/U58）
    if agent.has_cooperative_peers(nbr):
        lam, p_step, coop_ok = admm_cooperative_viability(
            agent, nbr, p_step, mode_set=M_hat,
            closure=Map.closure_constraints(agent.id, nbr),
            friction_cones=Map.friction_cones, viab_tables=Map.viab_table)
        if not coop_ok:
            agent.fail_safe_coop(); agent.downgrade(reason="closed_chain_infeasible")
    for j in agent.neighbors:
        if phase_barrier(theta_t, nbr[j].theta, Map.Theta_adm[(agent.id, j)]) < 0:
            agent.phase_corrector.nudge(direction=nbr[j].theta)
            agent.downgrade(reason="phase_desync", peer=j)

    # 12. 探针执行 + 异源证据入图缓冲
    if pi is not None:
        outcome = agent.execute_probe(pi, guarded=True)
        entry = label_probe(outcome, anchors=Map.contact_anchors(agent.pos),
                            weak=agent.contact_estimator.last())
        agent.contact_dataset.append(entry, provenance=Map.provenance_hash(entry))
        evidence_batch.append(MapEvidence(claim_region=c_now, layer="mode",
            labels={entry.label}, source="probe", model_hash=agent.contact_estimator.hash(),
            t=t_cycle, weight=Map.omega_probe, sig=agent.sign(entry)))
        agent.probe_budget.charge(risk=outcome.risk_bar, energy=outcome.E)

    # 13. 共享控制仲裁（继承定义 213/214，触发条件扩展为地图冲突/K_eff 不足）
    arb_trigger = (agent.coverage_tracker.alarm_active() or
                   ods_t > Map.tau_ood_arb or agent.zeta_data > Map.zeta_max or
                   (vlm_future.done() and agent.vlm_consistency_log[-1] < Map.tau_cross) or
                   agent.arbitration_triggered_by_map)
    if arb_trigger and not agent.arbitration_in_progress:
        brief = agent.build_arbitration_brief(
            M_hat, ods_t, agent.zeta_data,
            vlm_out if vlm_future.done() else None,
            agent.probe_budget.remaining(),
            map_digest=agent.sem_map.brief(c_now))
        agent.arbitration_request = ArbitrationRequest(
            brief=brief, alpha_auth=Map.alpha_auth,
            T_req=Map.T_req, T_arb=Map.T_arb)
        agent.arbitration_in_progress = True
        agent.downgrade(reason="arbitration_requested")

    # 14. 仲裁响应 → 人类注入作为签名证据进入候选地图（定义 214/230）
    if agent.arbitration_in_progress and agent.arbitration_response_ready():
        resp = agent.arbitration_response
        if resp.cut == "inject":
            agent.apply_human_injection(resp.injection)
            evidence_batch.append(MapEvidence(
                claim_region=c_now, layer=resp.injection.layer,
                labels={resp.injection.label}, source="human_anchor",
                model_hash="human", t=t_cycle, weight=1.0,
                sig=resp.signature))
            agent.calib_txn.request_recalibration()
        elif resp.cut == "force":
            agent.enter_conservative_mode()
        agent.arbitration_log.append(resp)
        agent.arbitration_in_progress = False
        federation.evidence_chain.append_async(resp.record)

    # 15. 地图事务（定义 230）：本拍证据批量提交，四检不过则回滚
    if evidence_batch and agent.map_txn.ready(t_cycle):
        candidate = agent.sem_map.fork().apply(evidence_batch)
        ok = (map_ontology_consistent(candidate) and
              canary_subset_pass(candidate, agent.sem_map.canary, Map) and
              provenance_complete(candidate, Map.phi_min) and
              conflicts_closed(candidate, agent.arbitration_log, Map))
        if ok:
            agent.sem_map.commit(candidate)  # v_t <- v_t + 1
            agent.map_txn.log_commit(agent.sem_map.version, evidence_batch)
        else:
            agent.map_txn.log_rollback(agent.sem_map.version, evidence_batch)
            agent.downgrade(reason="map_transaction_rejected")

    # 16. 校准事务（定义 202/214，继承 U58）
    if agent.calib_txn.ready() and agent.contact_dataset.fresh_phi() >= Map.phi_min:
        cand = refit_conformal(agent.contact_dataset)
        if holdout_coverage(cand) >= 1 - Map.alpha - Map.eps_c:
            agent.conformal_contact.commit(cand)
        else:
            agent.calib_txn.rollback(); agent.downgrade(reason="calib_reject")

    # 17. 策略推理 + 混合安全屏蔽 + 执行/记账（继承 U56/U57/U58）
    a_nom = fuse_actions(agent.policy_obs(agent.state),
                         agent.policy_rec(agent.state, o),
                         agent.policy_bc(agent.state, o), priority=Map.action_priority)
    a_safe = hybrid_safety_shield(a_nom, p_step, agent.state, mode_set=M_hat,
                                  nbr={j: nbr[j].state for j in agent.neighbors},
                                  h_coop=agent.coop_barrier, h_phase=agent.phase_barrier,
                                  margin=agent.cbf_margin)
    if not a_safe.feasible:
        a_safe = agent.fail_safe_action()
        agent.log_event("hybrid_infeasible", V_under=V_under)
    for j, obs_j in shared_obs.items():
        if obs_j.common_entity_id == agent.observed_entity_id and \
           phase_desynchronized(theta_t, nbr[j].theta, Map.Theta_corr, Map.eps_theta):
            dcal = cross_calibration_check(agent.calib_state, federation.members[j].calib_state,
                                           obs_j.T_ij_vis, obs_j.T_ij_prop,
                                           stable_frame="contact_anchored")
            agent.evidence_cross.append(CrossEvidence(peer=j, delta_cal=dcal,
                                                      passed=dcal <= Map.tau_cal))
    agent.step(a_safe)
    agent.ledger.append(agent.build_ledger_entry(t_cycle))
    federation.ledger.append(agent.ledger[-1].federated_view())
    agent.cert_v15 = evaluate_cert_v15(agent, federation)


# ── 联邦层：地图合并/漂移金丝雀/源独立性审计/异构预算全局分配/基准契约双副本/CertV15 ──
def U59_smg_bch_federation_loop(federation, Map, M_bus, fleet_F):
    # 1. 多机地图合并（定义 223/230）：保留逐来源溯源与冲突，版本向量（CRDT）
    federation.sem_map = merge_maps_crdt(federation.sem_map,
                                         [m.sem_map for m in federation.members.values()],
                                         keep_provenance=True, keep_conflicts=True)

    # 2. 金丝雀在线漂移基准（定义 231）
    if federation.canary_due():
        y_gt = federation.benchmark_custodian.fetch_canary_truth(
            federation.sem_map.canary_ids())
        delta_map = canary_drift(federation.sem_map, y_gt)
        federation.map_drift_log.append(delta_map)
        if delta_map > Map.theta_drift:
            federation.freeze_local_A3_A4(regions=federation.sem_map.drifted_regions(y_gt),
                                          reason="map_drift")
            federation.request_map_reaudit()
            federation.request_benchmark_resubmission()

    # 3. 源独立性图审计（定义 226/232）：禁止仅凭模型名判独立
    g_src_audit = audit_source_independence(federation.provenance_ledger,
                                            model_hashes=True, data_hashes=True,
                                            team_graph=federation.org_graph,
                                            infra_graph=federation.infra_graph,
                                            ontology_versions=True)
    Map.g_src = merge_source_graph(Map.g_src, g_src_audit)
    zeta_map = map_common_cause(federation.provenance_ledger, Map.g_src)
    if zeta_map > Map.zeta_max_map:
        federation.downgrade_all_A3_A4_high_risk(reason="map_common_cause")
        federation.force_local_conservative_for_low_keff(Map.g_src, Map.k_min)

    # 4. 全局异构预算再分配（定义 229）：跨机把独立检查投向最高风险声明
    global_alloc = allocate_heterogeneity_budget(
        claims=federation.sem_map.high_risk_claims(Map.r_hi),
        risk_fn=lambda q: risk_weight(federation.sem_map, q, None, Map),
        budget=federation.hetero_budget.remaining(Map),
        k_min=Map.k_min, g_src=Map.g_src, tau_gate=Map.tau_gate)
    federation.dispatch_heterogeneity_actions(global_alloc)

    # 5. 基准完整性审计（定义 232）：双副本独立性与共谋检测、污染检测
    bi = audit_benchmark_integrity(
        replicas=federation.benchmark_result.replicas,
        truth_commitment=federation.benchmark_result.commitment,
        rotation_log=federation.benchmark_result.rotation_log,
        contamination_scan=federation.contamination_scan(),
        replica_source_graph=Map.g_src)
    zeta_bench = replica_collusion_risk(federation.benchmark_result.replicas,
                                        Map.g_src, Map.rho_rep_shared)
    federation.benchmark_integrity_ok = (bi.passed and zeta_bench <= Map.zeta_max_bench)
    if not federation.benchmark_integrity_ok:
        federation.freeze_cert_promotion(reason="benchmark_integrity_fail")

    # 6. 基准即契约提交与结果（定义 227/228）：双副本一致才通过，非排名而是硬门槛
    if federation.benchmark_due():
        submission = federation.prepare_smb_submission(
            sem_map=federation.sem_map,
            map_manifest=federation.map_manifest(),
            triangulation_manifest=federation.triangulation_manifest(),
            audit_logs=federation.audit_logs_public())
        Map.benchmark_client.submit(submission)
    if federation.benchmark_result_ready() and federation.benchmark_integrity_ok:
        res = federation.benchmark_result
        passed = (res.replica_agreement and
                  res.M1 >= Map.theta_map_F1 and
                  res.M2 >= -Map.eps_cov and
                  res.M3 <= Map.theta_conf_lat and
                  res.M4 >= Map.phi_min and
                  res.M5 <= Map.theta_drift and
                  res.M6 >= Map.theta_canary)
        federation.benchmark_passed = passed
        if passed:
            federation.heat_budget += Map.Delta_B_th_contract
        else:
            federation.heat_budget -= Map.Delta_B_th_contract_fail
            federation.freeze_local_A3_A4(regions=res.failed_risk_tiers,
                                          reason="benchmark_contract_fail")

    # 7. 数据/共治共模审计（继承 U57/U58 定义 209/220）
    zeta_data = data_common_cause(federation.calib_sharing_graph,
                                  stale_flags=federation.calib_stale_flags())
    if zeta_data > Map.zeta_max:
        federation.downgrade_all_A3_A4(reason="data_common_cause")
        federation.enforce_calib_sharding()
    zeta_arb = governance_common_cause(federation.arb_sharing_graph,
                                       human_pool=federation.human_operators,
                                       arbiter_instances=federation.arbiters)
    if zeta_arb > Map.zeta_arb_max:
        federation.downgrade_all_A3_A4(reason="governance_common_cause")
        federation.enforce_arbiter_sharding()

    # 8. CertV15 聚合与发布（定义 234/235：逐声明/逐环校验，最弱环决定）
    if federation.dirty:
        federation.cert_v15 = aggregate_cert_v15(federation)
        for m in federation.members.values():
            m.federation_cert = federation.cert_v15
        publish(Map.vN, federation=(federation.cert_v15, federation.roster_hash(),
                federation.sem_map.manifest_hash(),
                federation.triangulation_manifest_hash(),
                federation.benchmark_manifest_hash(),
                federation.map_ledger_root_hash(), federation.ledger.root_hash()))


# ── 证书评估：CertV15 = CertV14 ∧ 地图质量 ∧ 三角验证 ∧ 基准契约 ∧ 异构可持续 ∧ 基准完整性 ──
def evaluate_cert_v15(agent, federation):
    v14_ok = agent.cert_v14.valid
    claims = agent.sem_map.claims_in_range(agent.sensor_range)
    map_ok = all(claim_trust(agent.sem_map, q, Map) >= Map.tau_gate(r) and
                 provenance_ratio(agent.sem_map, q) >= Map.phi_min
                 for q, r in ((q, risk_weight(agent.sem_map, q, agent.state, Map))
                              for q in claims))
    tri_ok = all(
        (len(T_q) >= 3 and pairwise_independent(T_q, Map.g_src, Map.eps_ind) and
         agent.sem_map.triangulation_recorded(q))
        or agent.sem_map.arbitration_recorded(q)
        for q in agent.sem_map.conflict_claims(agent.sensor_range)
        for T_q in [agent.sem_map.sources(q)])
    het_ok = all(
        effective_independent_sources(agent.sem_map, q, Map.g_src) >= Map.k_min(r)
        or agent.sem_map.locally_conservative(q)
        for q, r in ((q, risk_weight(agent.sem_map, q, agent.state, Map))
                     for q in claims if risk_weight(agent.sem_map, q, agent.state, Map) >= Map.r_hi))
    bench_ok = federation.benchmark_passed
    bi_ok = federation.benchmark_integrity_ok and \
            federation.zeta_bench <= Map.zeta_max_bench
    return CertV15(base=v14_ok, map_quality_ok=map_ok, triangulation_ok=tri_ok,
                   benchmark_contract_ok=bench_ok, het_sustain_ok=het_ok,
                   benchmark_integrity_ok=bi_ok,
                   level=compute_level_v15_min_chain(v14_ok, map_ok, tri_ok,
                                                      bench_ok, het_ok, bi_ok))
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| 地图查询（定义 223） | $O(\log|\mathcal C|+|\mathcal L|)$ | <0.5ms | 空间哈希/四叉树 |
| 逐声明信任 $\tau(q)$（定义 224） | $O(|\pi(q)|)$ | <0.3ms | 增量维护，溯源项缓存 |
| 冲突检测（定义 225） | $O(k^2)$，$k=|\pi(q)|\le8$ | <0.5ms/声明 | 仅写入/周期检查 |
| $K_{eff}$ 与独立性检查（定义 226） | $O(k^2)$ | <0.1ms | $G_{src}$ 邻接矩阵查表 |
| 异构预算分配（定义 229） | $O(|\mathcal Q|\log|\mathcal Q|)$ | <2ms（周期/事件） | 分数背包排序；硬约束扫描 |
| 地图事务提交（定义 230） | $O(|\Delta E|\log N)$ | <0.5ms | 四检 + 默克尔日志 |
| 金丝雀漂移核验（定义 231） | $O(|\mathcal C^{canary}|)$ | 离线/低频 | 批处理，不占控制拍 |
| 基准契约双副本评测（定义 227） | $O(N_{bench}\cdot T_{sim})$ | 离线/周度 | 独立托管方运行 |
| 源独立性图审计（定义 226） | $O(|\mathcal S|^2)$ 离线 | 不占在线 | 周期/版本变更 |
| CertV15 聚合（定义 234） | $O(|\mathcal F|+|\mathcal Q_{range}|)$ | <1ms | 逐声明/逐环校验 |

**热/开销预算对比 U58**：在线新增来自地图查询（<0.5ms）、逐声明信任/局部门控（<0.3ms）、冲突检查（<0.5ms 仅写入时）、地图事务（<0.5ms）、异构预算周期分配（<2ms 不每拍）；VLM/仲裁/金丝雀/基准双副本均异步或离线。总计平均 <1.5ms/拍 热成本增加，较 U58 增加约 2–4%。换取的是**语义的对象化、可逐声明审计与局部化保守、异构性按风险可持续分配、基准防污染硬契约**。

### 正确性论证

**引理 29（地图事务回滚安全性）**: 在定义 230 下，证据先写入 $\mathcal G^{cand}$ 而非已提交 $\mathcal G_t$；仅当本体一致性、金丝雀子集通过、溯源完整度达标、冲突闭合四检全通过才提交，否则回滚到 $v_{t-1}$。故任何未验证/投毒/冲突未闭合的语义更新不进入控制决策输入，被拒事务对当前安全逻辑零影响。∎

**引理 30（$K_{eff}$ 的独立源单调性）**: 在定义 226 下，向声明 $q$ 追加与现有源独立（$\beta^{src}=0$）且权重 $w>0$ 的新源，则分母 $\sum p_sp_{s'}\rho_{ss'}$ 增幅小于 1，$K_{eff}(q)\ge1$ 单调不减；反之追加完全相关源（$\beta^{src}=1$）时 $K_{eff}$ 不增。故 $K_{eff}$ 正确刻画有效独立源数，按 $K_{eff}$ 门控不会把同源复读误计为独立证据。∎

**引理 31（三角验证的误差上界）**: 在定义 225/233 下，若 $|T_q|\ge2f+1$ 且源条件独立、至多 $f$ 个错误源，则鲁棒中位数/多数聚合恢复真值，错误概率不超过二项尾界 $\sum_{k=f+1}^{|T_q|}\binom{|T_q|}{k}\varepsilon^k(1-\varepsilon)^{|T_q|-k}$；源间存在共因时该界失效，退化为 $\zeta_{map}$ 门控与局部保守。∎

**定理 40（风险加权异构预算分配的贪心近似）**: 在定义 229 下，(i) 松弛为分数背包时，按 $r(q)\Delta\tau_a(q)/c_a$ 降序贪心是精确最优（交换论证）；(ii) 0-1 背包时贪心达到至少 $1/2$ 的最优值（或 $(1-\epsilon)$ 的 FPTAS 可实现）；(iii) 硬约束 $K_{eff}(q)\ge k_{min}$ 对高风险集合 $\mathcal H^{risk}$ 先强制满足，等价于在剩余预算上求解子问题，优先保证高风险声明不进入不可信状态。∎

**定理 41（冲突驱动三角验证对共因的局部化）**: 在定义 225/226/233 下，(i) 若两源因共享模型/数据而共同错误，它们之间 $\beta^{src}$ 高、$K_{eff}$ 低，无法独自通过 $|T_q|\ge3$ 的独立三角验证，系统不会将其"一致"误判为真；(ii) 若存在至少 3 个两两独立源且冲突超阈，冲突状态被显式暴露，系统在解决前局部保守；(iii) 共因 $v_{map}$ 只能使缺少独立源的声明区域失效，其影响被 $\tau(q)$ 门控限制在局部而非全局 CertV15 崩塌。∎

**定理 42（基准即契约的防污染性与双副本交叉约束）**: 在定义 227/232 下，封存承诺使真值提交前不可读，轮换使固定原型过拟合失效，污染检测拦截训练集泄漏；跨机构双副本要求 $r_i,r_j$ 满足 $\beta^{src}_{r_i r_j}\le\epsilon_{ind}^{rep}$ 且结果一致，故针对单一副本过拟合的模型在另一副本失败；若副本共谋（共享团队/数据/基础设施），则 $\zeta_{bench}$ 超阈，CertV15 晋升冻结。故基准契约把 U58 的"防古德哈特"强化为"防基准污染/副本共谋"。∎

**定理 43（CertV15 单调蕴含 CertV14）**: CertV15 = CertV14 ∧ 五个新合取项，由合取单调性，CertV15 成立蕴含 CertV14（进而 CertV13）成立；反之不成立。∎

**命题 56（局部保守门控提升可用性）**: 在定义 224/226 下，将 A3/A4 冻结从全局二元判定改为逐声明/逐区域门控：仅 $\tau(q)<\tau_{gate}$ 或高风险 $K_{eff}$ 不足的区域进入保守模式，其余区域照常运行。在保持不可信区域安全（保守模式是安全兜底）的前提下，可用任务时间不劣于且通常优于 U58 的全局冻结；保守区域大小随 $B_{het}$ 增加而单调收缩。∎

**命题 57（异构可持续性权衡）**: 在定义 229/233 下，给定异构预算 $B_{het}$ 与风险权重分布，满足所有高风险声明 $K_{eff}\ge k_{min}$ 所需的最小预算 $B^*_{het}=\min\sum c_a$（覆盖问题）。若 $B_{het}<B^*_{het}$，则至少一部分高风险声明必须局部保守；系统选择保守而非降低门控，故安全不被预算不足破坏，但可用区域收缩——这给出"可持续异构性"的显式预算—可用性前沿，而非要求无限异构化。∎

**命题 58（残差共因界与独立性可验证性的极限）**: 在定义 232/233 下，即使 CertV15 全部通过，若独立性审计本身错误（$G_{src}$ 低估 $\beta^{src}$）或基准托管方/副本/审计共享盲区，则 $\zeta_{map},\zeta_{bench}$ 被低估，存在正概率使多重门控同步失效。故 CertV15 只能把 U58 的全局 $v_{sem}$ 残差压缩并局部化到"独立性不可验证"的部分，不能从信息论上消除；须由外部锚点（独立审计机构/物理真值探针/跨域冗余）持续压低 $\rho^{src}_{shared}$，这也是 U60 的核心缺口。∎

### 实验设计

1. **语义地图 vs 单拍 VLM 语义记忆（仿真+真机留出）**: Isaac Sim 隐藏真值语义层（湿苔藓、松散砾石、冰面、岩石台阶）。对比 SCLM（多源融合+逐声明信任）vs U58 单拍 VLM 先验 vs 仅触觉记忆。假设：SCLM 语义宏 F1 提升 $\ge0.15$，保形覆盖偏差 $\le0.02$，陈旧率 $<0.05$；单拍 VLM 在未见语义类上 F1 下降 $>0.2$。

2. **共因/盲区注入下的冲突暴露与三角验证**: 构造两源共享视觉骨干的强光失效场景 + 一个独立触觉/探针源。测 $K_{eff}$ 估计与冲突检出率。假设：$G_{src}$ 审计把伪独立识别率 $\ge90\%$；$K_{eff}<k_{min}$ 时高风险区域 100% 局部保守；有 3 独立源时冲突检出延迟 $<2$ 拍。

3. **风险加权异构预算 vs 均匀/随机分配**: 固定 $B_{het}$，比较风险加权（定义 229）、均匀分配、随机分配在高风险声明信任增益与可用任务时间上的差异。假设：风险加权期望信任增益高 $\ge30\%$；高风险 $K_{eff}$ 达标率高 $\ge95\%$；预算不足时局部保守区域比均匀分配小 $\ge40\%$。

4. **地图事务回滚与投毒注入**: 注入错误 VLM 标签/恶意人类锚定/冲突未闭合证据批次，测四检拦截率与回滚后控制影响。假设：未验证批次 100% 被拦在候选区；回滚后无安全决策偏移；恶意人类注入被签名+双副本/留出验证拦截 $\ge95\%$。

5. **金丝雀在线漂移检出**: 通过缓慢改变摩擦/地形语义注入漂移（每小时 $\Delta=0.05$），测 $\hat\Delta_{map}$ 告警延迟与误报。假设：漂移检出中位延迟 $<2T_{can}$；误报 $<1\%$；离线基准通过后 4 周内缓慢漂移被捕获 $\ge90\%$。

6. **基准即契约双副本与防污染**: 两独立机构副本 + 隐藏真值轮换；测试对单副本过拟合的模型、训练集泄漏模型、副本共谋模拟。假设：单副本过拟合模型双副本一致率 $<30\%$ 从而被拒；泄漏模型被污染检测拦截 $\ge90\%$；共谋模拟触发 $\zeta_{bench}$ 门控 100%。

7. **局部保守门控的可用性-安全权衡**: 比较 U58 全局冻结 vs U59 局部保守在部分区域语义不可信时的任务完成时间与安全违例。假设：安全违例率不增（两者均 0 高风险违例）；任务可用时间提升 $\ge25\%$；保守区域面积随 $B_{het}$ 增加单调下降。

8. **跨源本体冲突与合并压力测**: 让不同来源使用不同地形本体/分辨率/时戳，测试本体映射、CRDT 合并与冲突解决。假设：合并后溯源完整度 $\ge0.99$；本体冲突误报 $<5\%$；版本回滚可精确恢复。

9. **端到端 3 个月联邦运营**: 6–10 机、2 联邦、3 任务；产出 CertV15 版本链、地图事务日志、金丝雀漂移记录、基准双副本结果与公开审计包。测 Trust 链最弱环降级触发与恢复。

10. **对抗：金丝雀探测/基准真值泄露/独立性图投毒/证据链重放**: 攻击者探测金丝雀位置、通过 API 推断隐藏真值、伪造独立来源、重放旧事务日志。假设：金丝雀轮换使探测成功率 $<5\%$；隐藏真值推断需 $>10^4$ 查询触发限速；伪造来源被 $G_{src}$ 审计识别 $\ge85\%$；旧日志重放被版本号+默克尔根拒绝 100%。

### 风险登记 R641–R660（继承 U58 R621–R640，新增 R641–R660）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R621–R640 | 继承 U58（VLM 幻觉、一致性阈值、操作员疲劳、仲裁超时、排行榜泄露、红队过拟合、异构成本、证据链开销、$\zeta_{sem}$ 主观、先验陈旧、意图虚高、帕累托退化、预算振荡、共模循环依赖、回归压力测、注入投毒、简报过载、隐私、元古德哈特、$v_{sem}$ 无法彻底异构化） | — | 继承缓解并叠加地图事务/基准契约/独立性审计 |
| R641 **地图语义陈旧/缓慢漂移** | 控制器按过期语义行动 | 高 | 版本化+新鲜度 $\Phi_{fresh}$+金丝雀在线漂移+漂移告警+局部保守 |
| R642 **跨源本体/分辨率不一致** | 虚假冲突或错误合并 | 高 | 本体映射层+时空对齐+冲突阈值按层校准+人工本体治理 |
| R643 **源独立性图错误/滞后** | $K_{eff}$ 虚高、伪独立 | 高 | 周期重审 $G_{src}$+数据/骨干/团队哈希+保守下界 $\beta$+独立性第三方审计 |
| R644 **三角验证成本/延迟** | 冲突时响应变慢 | 中 | 异步三角验证+冲突期间局部保守+按风险预算调度 |
| R645 **隐藏真值泄漏/基准污染** | 基准契约失真 | 中高 | 密码学封存承诺+轮换+污染/泄漏扫描+水印追踪+第三方复现 |
| R646 **基准契约过拟合/僵化** | 刷契约而非真鲁棒 | 中 | 隐藏真值轮换+风险分层阈值+契约参数由独立治理委员会管+多场景压力测 |
| R647 **风险权重估计偏差** | 异构预算错配 | 中 | 贝叶斯更新+历史事故校准+保守下界+人工抽检 |
| R648 **异构预算不足以覆盖高风险** | 大量局部保守、任务停滞 | 中高 | 可用区域弹性+任务重规划+预算优先级热力学核算+降级而非降门槛 |
| R649 **金丝雀位置被探测/污染** | 漂移检测失效 | 中 | 随机轮换+隐藏真值+差分隐私位置+异常查询检测 |
| R650 **副本共谋/托管方共因** | 双副本"一致"幻觉 | 中高 | 副本异构审计 $\beta^{src}$+$\zeta_{bench}$ 硬门控+多副本轮换+跨领域独立机构 |
| R651 **地图合并冲突/CRDT 膨胀** | 联邦地图不一致或存储膨胀 | 中 | 版本向量+增量合并+冲突摘要归档+分片 |
| R652 **地图事务活锁/频繁回滚** | 语义长期得不到更新 | 中 | 事务超时与合并批处理+失败归因+回滚退避 |
| R653 **人类锚定/注入长期污染地图** | 错误语义传播到联邦 | 低中 | 双人复核+签名溯源+注入事务留出验证+可撤销版本 |
| R654 **证据链回滚重放/篡改** | 伪造地图历史 | 低 | 单调版本号+默克尔根+可信时间戳+重放检测 |
| R655 **$\zeta_{map}/\zeta_{bench}$ 估计主观** | 共因门控失真 | 中 | 历史失效贝叶斯+专家引出+保守上界+红队验证 |
| R656 **局部保守过度触发** | 可用性下降 | 中 | 阈值按风险分层+迟滞+平滑切换+可用性-安全联合调参 |
| R657 **语义地图融合过自信** | 多源一致误判为真 | 中 | 先验独立性检查+冲突强制暴露+不确定集 credal 表示 |
| R658 **金丝雀真值获取依赖同源托管方** | 在线漂移检测共因 | 中高 | 可信物理探针+多源真值三角+跨机构金丝雀 |
| R659 **基准复现与审计日志脱敏不足** | 隐私/IP 风险 | 低 | 差分隐私+水印+法务审核+最小必要披露 |
| R660 **基准-独立性-托管三方共因 $v_{bench}$** | "独立三角/双副本一致"沦为同源幻觉，六重门控同步失语 | **极高** | 强制基准托管方/副本/独立性审计三方异构与轮换；$\zeta_{bench},\zeta_{map}$ 硬门控；公开可复现；保留 U58 最弱环与局部保守兜底；下一轮（U60）直面「无外部锚点的独立性证明与共因可辨识性」 |

**最大风险**: **基准-独立性-托管三方共因 $v_{bench}$ 成为新的终极信任根**——隐藏真值托管方、跨机构双副本、源独立性审计若共享同一标注团队/基础模型/本体标准/基础设施，则"独立三角验证"与"双副本一致"只是**同源一致的幻觉**：地图上冲突被抹平、$K_{eff}$ 被系统性高估、基准契约在最需要时给出虚假通过，CertV15 的六重门控退化为自证循环。缓解只能压缩：强制基准托管方/副本/独立性审计的三方异构与轮换、$\zeta_{bench}$ 与 $\zeta_{map}$ 硬门控、公开可复现审计、保留 U58 递归信任链最弱环与局部保守模式作为不可绕过的兜底——但"独立性的可验证性"本身没有绝对外部锚点，这是下一轮（U60）必须直面的「无外部锚点的独立性证明与共因可辨识性」问题。
<!-- ARTIFACT:END -->

