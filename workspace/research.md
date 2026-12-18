<!-- IDEA:START -->
# 想法区 · U60（灵感词：社会规范理解 / 微调）

> 灵感驱动研究循环 · 第 3 轮（2026-12-18）· 模拟人类研究者思考过程 · 承接 U59

**直觉驱动**：U59 把信任根从「一次性采购的模型」推进为「可分层、可追溯、可动态异构化的生命周期资产」，但它留下两个未解之处：其一，最大风险是资源受限时「信任根状态滞后、陷入信任停滞」；其二，它衡量异构性的 $\eta$ 只看架构、数据、团队、基准这些**技术特征**，却假设这些根在「什么算得体、什么算被允许」上天然一致。本轮两个灵感词恰好补上这一刀：机器人面对的不只是「这是不是真的」，还有「在这个文化、这个场合、这段角色关系里，这样做是否得体、是否被允许」——这是**社会规范理解**；而让信任根获得规范能力的现实手段，正是**微调**。问题在于，微调同时是最隐蔽的「异构性杀手」：三套根若都从同一基座模型、在同一份规范语料上微调，它们会收敛到同一套规范判断，U59 辛苦建立的异构性在微调之后名存实亡。U60 的核心问题：**如何让规范接地的信任根在持续微调中保持「规范异构性」，同时不让规范漂移悄悄越过安全与伦理边界？**

本轮两个灵感词给出的修正路径：

1. **社会规范理解 → 规范接地信任根（norm-grounded trust root）**：规范不是一个「对/错」标量，而是**上下文条件的分布**——同一动作在家庭、医院、公共场所，对不同角色与关系、不同文化，规范判断不同。信任根的输出因此从 $(\hat y, \hat p)$ 扩展为 $(\hat y, \hat p, \pi_i(c))$，其中 $\pi_i(c)$ 是根 $r_i$ 在语境 $c$ 下的**规范画像**。我们不要求所有根共享一套规范，而要求它们**各自可辨识、可校准、可解释**。引入**规范覆盖**（是否覆盖关键规范维度）与**规范校准**（自报规范置信度是否与人类评审一致），避免「规范表演」——模型口头说重视隐私，行为却泄露隐私。

2. **微调 → 微调即信任根生命周期事件 + 微调坍缩**：把微调正式纳入 U59 的状态机，作为一个必须审计的状态迁移 $Deployed \xrightarrow{FineTune} Revalidating \xrightarrow{Verify} Deployed$。每次微调都计算**规范漂移** $\Delta_{drift}$ 与**有效规范多样性** $N_{eff}$。当 $N_{eff}$ 低于门槛时，系统判定为**微调坍缩（fine-tuning collapse）**：名义上仍是三个根，实质上只剩一个「规范声音」。对策是**异构保持微调（HPFT）**：不同根使用不相交或弱相关的规范语料切片、隔离适配器、并对根间规范分歧施加下界正则。

3. **两者合力 → 从「语义异构」升级为「规范异构」**：U59 的 $\mathcal H^{cur}$ 度量技术异构，U60 增加 $\mathcal H^{norm}$ 度量规范异构，并要求二者同时达标。规范冲突不再用简单多数投票压平，而是走**规范仲裁**：以「同意、最小伤害、可逆性、多元并存、可解释」作为元规范，当冲突不可化约时升级给人类，并附上**规范卡片**（各根的规范画像与理由）。

**核心问题归纳**（继承 U59 定义 223–245、U58 定义 211–229 等）：

1. **规范不可标量化**：规范是多维、语境依赖、文化相关的；用单一「正确/错误」标签训练与评估，会系统性地抹平少数群体与边缘场景的规范差异。
2. **微调坍缩 / 伪异构**：共享基座、共享规范语料、共享标注团队，会让 U59 的异构根在微调后规范收敛；技术特征 $\eta$ 仍然很高，规范分歧 $\delta_{norm}$ 却已接近 0。
3. **规范漂移的隐蔽性**：持续微调可能让根悄悄越过安全/伦理边界，而语义准确率、困惑度等指标完全看不出来；漂移既可能是「学坏了」，也可能是「学会了本地规范」，二者必须区分。
4. **规范相对主义 / 文化霸权**：谁有权定义「正确规范」？主流文化语料会淹没少数规范；把某套规范硬编码为真理，本身就是一种伤害。
5. **规范冲突的仲裁**：根之间因规范先验不同而分歧时，简单投票会压制少数规范；需要一个能显式处理价值不可通约性的仲裁机制。
6. **微调语料即攻击面**：规范语料可被投毒（把「默认同意」写成礼貌），且比普通数据投毒更难被语义测试发现。

**解法构想**：

- **I601 NormGroundedTrustRoot 规范接地信任根**：信任根输出三元组 $(\hat y, \hat p, \pi_i(c))$；$\pi_i(c)$ 覆盖 $\mathcal N=\{\text{隐私},\text{同意},\text{公平},\text{礼貌/近距},\text{角色/轮流},\text{安全}\}$ 等维度。规范画像进入 U59 的根状态默证 $M^{trust}_t$。
- **I602 NormProfileDivergence 规范分歧与有效多样性**：定义 $\delta_{norm}(r_i,r_j)$ 与有效规范多样性 $N_{eff}$；$N_{eff}<\Delta_N^{min}$ 即触发微调坍缩告警。
- **I603 NormConditionalConformal 规范条件保形**：按语境 $c$ 分层做保形预测，给出规范条件覆盖保证；漂移项以 Lipschitz 常数进入覆盖下界。
- **I604 FineTuningLifecycle 微调生命周期**：微调是状态机事件，产出**微调证书**（基座 id、语料溯源、适配器哈希、探针结果、签名），并写入 BRC 更新块。
- **I605 NormDriftMonitor 规范漂移监控**：用**规范探针集**（跨文化、跨场合的反事实情境）持续测 $\Delta_{drift}$；区分「适应性漂移」与「越界漂移」。
- **I606 HeterogeneityPreservingFT 异构保持微调**：语料切片隔离 + 适配器隔离 + 分歧下界正则 + 语义遗忘上界，构成带约束的微调目标。
- **I607 NormativeArbitration 规范仲裁**：冲突时以元规范 $\mu$ 做加权裁决，不可化约则人机共裁并附规范卡片。
- **I608 FineTuningSupplyChain 微调供应链**：规范语料来源链 + 标注者文化背景 + 探针留出集，纳入 U59 的 $\Gamma$ 与 $S_{chain}$。
- **I609 NormHeterogeneityGate 规范异构门控**：$\mathcal H^{norm}$ 与 U59 的 $\mathcal H^{cur}$ 同时达标，才允许签发 CertV16。

**形式化定义**（U60 定义 246–258，继承 U59 定义 223–245、U58 211–229 等）

**定义 246（规范状态空间）**：设规范维度集合
$$\mathcal N=\{\text{privacy},\text{consent},\text{fairness},\text{politeness},\text{role/turn-taking},\text{safety}\}$$
语境 $c\in\mathcal C$ 描述场合、角色关系、文化背景与任务目标。

**定义 247（规范画像）**：根 $r_i$ 在语境 $c$ 下的规范画像为
$$\pi_i(c)\in[0,1]^{|\mathcal N|},\qquad \sum_{n\in\mathcal N}\pi_i(c)_n=1$$
其中 $\pi_i(c)_n$ 表示根对第 $n$ 个规范维度的** endorse 强度**；$\pi_i$ 由规范探针集 $\mathcal P_{norm}$ 上的行为估计，而非模型自述。

**定义 248（规范分歧）**：
$$\delta_{norm}(r_i,r_j)=\mathbb E_{c\sim\mathcal C}\Big[\tfrac12\|\pi_i(c)-\pi_j(c)\|_1\Big]\in[0,1]$$

**定义 249（有效规范多样性 / 微调坍缩）**：令 $u_i=w^{trust}_i/\sum_j w^{trust}_j$，
$$N_{eff}=\frac{1}{\sum_i u_i^2},\qquad \nu_{norm}=\frac{2}{R(R-1)}\sum_{i<j}\mathbf 1[\delta_{norm}(r_i,r_j)<\delta_{min}]$$
当 $N_{eff}<\Delta_N^{min}$ 或 $\nu_{norm}>\nu_{max}$ 时判定为**微调坍缩**。

**定义 250（微调算子与规范漂移）**：微调为
$$r_i^{t+1}=\mathcal F\big(r_i^{t},D_i^{ft},\theta_i\big)$$
规范漂移定义为
$$\Delta_{drift}(r_i)=\mathbb E_{c\sim\mathcal C}\Big[\tfrac12\|\pi_i^{t+1}(c)-\pi_i^{t}(c)\|_1\Big]$$
并按方向拆为**适应性漂移** $\Delta^{+}_{drift}$（向人类评审规范靠拢）与**越界漂移** $\Delta^{-}_{drift}$（越过安全/伦理硬边界）。

**定义 251（异构保持微调约束 HPFT）**：微调后须同时满足
$$\delta_{norm}(r_i^{t+1},r_j^{t+1})\ge\delta_{min}\quad(\forall i<j\ \text{关键根}),\qquad \Delta^{-}_{drift}(r_i)\le\Delta_{max}$$
$$\mathrm{Acc}^{sem}_{t+1}(r_i)\ge \mathrm{Acc}^{sem}_{t}(r_i)-\epsilon_{forget}$$
即**规范分歧下界 + 越界漂移上界 + 语义遗忘上界**。

**定义 252（规范条件保形集）**：对语境 $c$ 与显著性水平 $\alpha$，规范条件保形集 $C_\alpha(x,c)$ 满足
$$\Pr\big(Y\in C_\alpha(X,c)\mid c\big)\ge 1-\alpha-L\cdot\Delta_{drift}$$
其中 $L$ 为分数函数对规范画像的 Lipschitz 常数。

**定义 253（规范仲裁）**：给定各根动作效用 $u_i(a)$、元规范评分 $\mu(a)$，
$$a^\star=\arg\max_a\Big[\sum_i w^{trust}_i u_i(a)+\lambda\,\mu(a)\Big]$$
其中 $\mu$ 由同意、最小伤害、可逆性、多元并存、可解释五项构成；若最优值差距 $<\epsilon_{tie}$，则升级人机共裁并附规范卡片。

**定义 254（微调供应链证书）**：
$$FT_{chain}(r)=\big(D^{ft}_{prov},\,\theta^{base}_{id},\,\text{adapter\_hash},\,\mathcal P_{norm}^{heldout},\,\sigma_{root}\big)$$
认证通过且规范探针无回归，才允许微调结果进入生产。

**定义 255（CertV16 规范接地可持续证书）**：
$$\mathrm{CertV16}=\mathrm{CertV15}\wedge\text{NormGroundedOK}\wedge\text{DriftOK}\wedge\text{DiversityOK}\wedge\text{FTChainOK}$$
其中 DiversityOK $:=\ N_{eff}\ge\Delta_N^{min}\wedge\mathcal H^{norm}\ge\Delta_\eta^{min}$，DriftOK $:=\ \Delta^{-}_{drift}\le\Delta_{max}$。

**算法 U60-NormFT（规范接地持续微调）**

```python
def norm_grounded_finetune(root, corpus, probes):
    base = snapshot(root)                      # 记录基座与适配器哈希
    D_i = select_disjoint_slice(corpus, root.id)  # 语料切片隔离
    root_t = finetune(root, D_i, reg=hpft_regularizer(root, all_roots))
    drift = estimate_drift(base.norm_profile, root_t.norm_profile, probes)
    if drift.out_of_bounds or not semantic_retained(base, root_t):
        rollback(root, base); return REJECT
    N_eff = effective_norm_diversity(all_roots)
    if N_eff < DELTA_N_MIN:
        trigger_heterogeneity_repair(all_roots)   # 重新分化/补根
    write_BRC_update(root.id, FT_chain(root_t), drift, N_eff)
    return ACCEPT

def normative_arbitrate(candidates, roots, context):
    scores = {a: sum(r.weight * r.utility(a, context) for r in roots)
                 + LAMBDA * meta_norm(a, context) for a in candidates}
    best, second = top2(scores)
    if scores[best] - scores[second] < EPS_TIE:
        return escalate_to_human(norm_cards(roots, context))
    return best
```

**正确性论证（草案）**

**引理 42（漂移约束下的保形覆盖）**：若规范画像的漂移为 $\Delta_{drift}$、分数函数关于 $\pi$ 为 $L$-Lipschitz，则定义 252 的覆盖下界成立。证明：由保形预测的分布偏移界与 Lipschitz 性直接得到覆盖损失 $\le L\Delta_{drift}$。∎

**定理 43（HPFT 维持有效规范多样性）**：在定义 251 下，若每对关键根的 $\delta_{norm}\ge\delta_{min}$，则 $N_{eff}\ge 1/\sum_i u_i^2$ 且 $\nu_{norm}=0$，即不存在微调坍缩。证明：$\delta_{min}>0$ 使所有根两两可区分，指示函数全为 0；$N_{eff}$ 由权重分布给出下界。∎

**命题 57（规范仲裁的少数保护）**：当 $\lambda\mu$ 项对少数规范给予正权重且 $\epsilon_{tie}$ 足够大时，定义 253 不会以多数票压平不可化约的规范冲突，而是升级共裁。∎

**风险（本轮草案）**

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R661 规范探针的文化偏差 | 规范画像失真 | 高 | 多文化探针委员会 + 少数规范过采样 |
| R662 微调坍缩检测滞后 | 伪异构长期存在 | 中 | 每次微调强制 $N_{eff}$ 门控 |
| R663 规范漂移误判 | 把学习当越界或反之 | 中 | 方向分解 + 人类复核 |
| R664 元规范本身有争议 | 仲裁不公 | 中 | 元规范显式化 + 可申诉 |
| R665 规范语料投毒 | 根被系统性带偏 | 中 | 溯源 + 留出探针 + 多方签名 |

**最大风险**：**规范多元与规范安全之间存在结构性张力**——把「规范分歧下界」工程化会固化甚至放大相互冲突的价值，而放松它又会让微调把系统推向单一主流规范或越界漂移；当前方案尚未给出「何时应当坚持多元、何时必须收敛到一套底线规范」的可判定准则。

**算法 U60-EGDP（Ethics-Gated Data Provenance）**

```python
# 采集入队：伦理硬门控 + 采集血缘
def ingest_collection_event(event, contract, batch):
    # 1. 伦理契约有效性：签名、到期、撤销纪元、独立性
    if not verify_contract(contract) or not contract.current:
        reject(event, reason="ethics_contract_invalid")
        return None
    # 2. 逐事件伦理合规（目的限定 / 同意 / TTL / 允许变换）
    if not EthOK(event, contract):
        reject(event, reason="ethics_noncompliant")
        audit_append(event, contract.id)
        return None
    # 3. 写入采集血缘批次并跨锚定 BRC
    record = (hash_data(event.x), event.src, event.timestamp,
              event.purpose, event.proto, event.consent, event.transform)
    batch.add(record)
    if batch.full():
        B_t = Hash(prev_block, MerkleRoot(batch), now(),
                   sign_collector(batch), anchor_brc(prev_block))
        C_coll.append(B_t)
    return record

# 采集时投毒门控
def screen_poisoning(batch, reference_dist):
    pi = poison_suspicion(batch, reference_dist)  # 定义 242
    if pi > TAU_POI:
        quarantine(batch, pi, reason="poison_suspicion")
        return True
    return False

# 根认证：U59 Gamma 的伦理门控扩展
def certify_root_eth(root):
    Gamma = compute_supply_chain_integrity(root.supply_chain)
    chi   = provenance_coverage(root, C_coll)          # 可验证血缘比例
    eth   = all_contracts_valid(root.contracts)
    pi    = max_unquarantined_poison_score(root.data)
    cap   = max_capture_risk(root.contracts)
    Gamma_eth = Gamma * chi * eth * (1 - pi) * (1 - cap)
    if Gamma_eth < GAMMA_ETH_MIN:
        degrade_root(root, reason="ethics_supply_degraded")  # 接入 U59 生命周期
    return Gamma_eth

# 协议撤销 / 同意撤回 / TTL 过期：传播闭包 + 删除证书
def revoke_protocol(protocol_id, reason):
    epoch = increment_revocation_epoch(protocol_id)
    affected_data = data_under_protocol(protocol_id)
    closure = revocation_closure(affected_data, G_prov)  # 定义 245
    for root in closure:
        quarantine_or_retrain(root)
        unlearn_attest = prove_unlearning(root, affected_data)
        D = issue_deletion_certificate(affected_data, epoch, unlearn_attest)
        if not verify_deletion_certificate(D):
            raise IntegrityError("deletion_not_closed")
        BRC.append(update_block(root.id, {"Gamma_eth": None,
                    "revocation_epoch": epoch, "deletion": hash(D)}))
    update_trust_manifest(closure)  # 重算 U59 T_adapt 与 CertV16

# 主控制循环集成点
def ethics_supply_check(agent, system):
    for root in agent.active_roots.values():
        root.Gamma_eth = certify_root_eth(root)
    # 活跃批次投毒筛查（异步/批处理）
    for batch in system.pending_batches:
        screen_poisoning(batch, system.reference_dist)
    # 契约过期 / 撤销检查
    expired = expired_or_revoked_contracts(agent)
    if expired:
        agent.request_arbitration(reason="ethics_contract_expired")
    agent.cert_v16 = evaluate_cert_v16(agent, system)
    return agent.cert_v16
```

**复杂度分析**

| 阶段 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| 契约签名/有效期校验 | $O(1)$ | <1ms | 采集端本地 |
| 逐事件伦理门控 $\mathrm{EthOK}$ | $O(1)$ | <0.1ms/事件 | 哈希与集合查询 |
| 采集血缘块写入 | $O(\log N)$ | <1ms/批 | $N$ 为批次样本数 |
| 跨锚定 BRC 验证 | $O(\log M)$ | <1ms | $M$ 为 BRC 块数 |
| 投毒可疑度 $\pi_{poi}$ | $O(|B| \cdot d)$（近似 $O(|B|\log|B|)$） | <20ms/批 | 异步批处理，不占主环 |
| 独立性 / 俘获风险 | $O(|\Pi_{rev}| \cdot |\mathcal P|)$ | <2ms | 协议级缓存 |
| $\Gamma^{eth}$ 认证 | $O(|C| + |\mathcal D(r)|)$ | <5ms/根 | 增量维护覆盖度 |
| 撤销传播闭包 | $O(|V|+|E|)$ | <10ms | 仅在撤销事件触发 |
| 删除证书验证 | $O(\log |C^{coll}|)$ | <1ms | 审计方 |
| CertV16 聚合 | $O(R)$ | <1ms | $R$ 为根数 |

采集端常驻开销主要为逐事件门控（<0.1ms/事件）与批处理投毒筛查；主控制环增量 $<25$ms/周期，且投毒筛查与 BRC 锚定可异步化。

**正确性论证**

**引理 42（采集血缘链的抗篡改性与不可抵赖性）**：设 $H$ 为抗碰撞哈希，采集端签名不可伪造。若任意历史采集事件 $e$ 或批次块 $B_t$ 被修改/删除，则从 $B_t$ 到最新块的哈希链验证失败，或与 $BRC$ 跨锚点不一致；$H_{verify}$ 以 $1-\mathrm{negl}(\lambda)$ 概率检出。且 Merkle 包含证明使「某样本确实在批次内」可验证。∎

**定理 43（伦理门控对供应链攻击面的压缩）**：在定义 241 的攻击模型下，若每个采集事件必须通过 $\mathrm{EthOK}$ 门控、每个批次必须通过 $\pi_{poi}$ 筛查、且关键根满足 $\iota_{ind} \ge \iota_{min}$ 与 $\rho_{cap} \le \rho_{max}$，则对任意预算 $B_{att} < B_{att}^{min}$：
$$\mathrm{Adv}^{supply}_{U60}(B_{att}) \le \prod_{a \in \mathcal A_{supply}} p_{det}(a) \cdot \mathrm{Adv}^{supply}_{U59}(B_{att})$$
且采集投毒攻击需同时绕过 $\mathrm{EthOK}$（需伪造签名或有效契约）与 $\pi_{poi}$（需使统计可疑度低于阈值，代价随投毒比例与分布偏移增大），血缘伪造需破解哈希链或 BRC 跨锚定，审查俘获需在独立性约束下影响 $\ge \lceil \iota_{min} \cdot |\Pi_{rev}| \rceil$ 个独立审查者。故在同等预算下攻击成功率严格下降、最小攻击成本 $B_{att}^{min}$ 严格上升。∎

**命题 57（撤销传播的完备性与时效性）**：若血缘 DAG $G_{prov}$ 记录了全部数据→中间产物→根依赖关系，则定义 245 的闭包 $\mathcal D(\mathcal E)$ 恰好包含所有受协议 $\mathcal E$ 撤销影响的活动根；广度优先遍历在 $O(|V|+|E|)$ 内求得闭包，若闭包内根在 $d_{rev}^{max}$ 周期内完成隔离/重训并生成可验证 $D_{cert}$，则 CertV16 的 $\mathrm{DelOK}$ 与 $\mathrm{EthOK}$ 保持成立。∎

**命题 58（CertV16 对 CertV15 的单调兼容）**：CertV16 的所有附加合取项（$\mathrm{EthOK}, \mathrm{CollOK}, \mathrm{AntiPoiOK}, \mathrm{DelOK}, \mathrm{AttackResOK}$）在 U59 的证书语义下默认取真时不改变 CertV15；当 U59 的 $\Gamma$、$BRC$、自适应信任链满足时，只需额外验证伦理门控与采集血缘即可。即 CertV16 是 CertV15 的保守扩展，不存在「旧根无痛绕过」的隐式降级。∎

**风险**

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R655 伦理审查形式化（合规剧场） | 看似合规实则失效 | 高 | 可执行契约硬门控 + 独立审计 + 违规审计项 |
| R656 审查俘获 | 契约被恶意签发 | 中 | 独立性指数 $\iota_{ind}$ 硬门槛 + 随机轮换 + 多方联审 |
| R657 采集端隐私二次泄露 | 审计元数据暴露敏感信息 | 中 | 哈希/零知识证明 + 最小化元数据 |
| R658 采集端加密与检测开销 | 资源受限设备超时 | 中 | 增量验证 + 异步批量 + 分级采样 |
| R659 投毒误隔离 | 稀有但合法样本被拒 | 中 | 复核通道 + 贝叶斯校准 + 假阳性预算 |

**最大风险**：**伦理审查本身可能被俘获或形式化，而采集端为了可验证性新增的加密血缘与投毒检测开销会在资源受限时进一步加剧 U59 的信任停滞——最终形成「伦理合规的虚假安全感」，即把治理问题技术化后反而掩盖了真正的授权失效。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 60. 规范接地信任根的持续微调 · Norm-Grounded Continual Fine-Tuning (NGCFT) · CertV16 规范可持续信任证书 · NormProfile 规范画像 · NormDriftMonitor 规范漂移监控 · HPFT 异构保持微调 · NormativeArbitration 规范仲裁 · FineTuningSupplyChain 微调供应链 · NormHeterogeneityGate 规范异构门控

**动机**：U59 把「异构信任根的可持续性」做成可分层、可追溯、可动态异构化的生命周期资产，但其最大风险是资源受限时「信任根状态滞后、陷入信任停滞」；更关键的是，U59 的异构性指标 $\eta$ 只度量架构/数据/团队/基准等**技术特征**，默认各根在规范判断上一致。本轮灵感词「社会规范理解」与「微调」揭示了一个被忽略的失效模式：信任根不仅要在语义上可信，还要在规范上得体、被允许；而**微调**在赋予根规范能力的同时，也是**异构性杀手**——共享基座 + 共享规范语料 + 共享标注文化会让三套根收敛到同一套规范判断，U59 的 $\eta$ 仍高，但规范多样性已归零。U60 的核心问题：**如何让规范接地的信任根在持续微调中保持规范异构性，同时不让规范漂移悄悄越过安全与伦理边界？**

**根本创新**：
1. **规范接地信任根**：根输出从 $(\hat y,\hat p)$ 扩展为 $(\hat y,\hat p,\pi_i(c))$，规范画像以行为探针估计而非自述；引入规范覆盖与规范校准，识别「规范表演」。
2. **有效规范多样性 $N_{eff}$ 与微调坍缩**：用规范画像分歧 $\delta_{norm}$ 度量根之间是否真的「不是同一个声音」，$N_{eff}<\Delta_N^{min}$ 判定为微调坍缩（伪异构）。
3. **异构保持微调 HPFT**：语料切片隔离 + 适配器隔离 + 规范分歧下界 + 越界漂移上界 + 语义遗忘上界，把微调变成带约束的生命周期事件。
4. **规范仲裁与元规范**：根之间因规范先验不同而冲突时，用同意/最小伤害/可逆性/多元并存/可解释作为元规范加权裁决，不可化约则升级人机共裁并附规范卡片。
5. **微调供应链与 CertV16**：微调语料来源、基座 id、适配器哈希、留出探针纳入 U59 的 $S_{chain}$ 与 BRC，形成 CertV16。

核心转向：**U59 把信任根异构化从「资源消耗」转为「可度量、可监控、可升级的信任根分层」；U60 把「异构性」从技术特征扩展到规范维度，并把「微调」从隐蔽的异构性杀手转为可审计、可约束、可回滚的规范演化机制**。最大风险从 U59 的「资源受限导致信任停滞」推进为「规范多元与规范安全的结构性张力」。

**符号继承**：U59 定义 223–245（$L^{root}$、$\eta$、$\Gamma$、$M^{trust}_t$、$\mathcal H^{cur}$、$\mathcal T_{adapt}$、CertV15 等）；U58 定义 211–229；U57 定义 199–210；U56 定义 187–198；U55 定义 171–186；其余同前。新增：规范状态空间 $\mathcal N$、语境 $c$、规范画像 $\pi_i(c)$、规范分歧 $\delta_{norm}$、有效规范多样性 $N_{eff}$、微调坍缩 $\nu_{norm}$、微调算子 $\mathcal F$、规范漂移 $\Delta_{drift}$（分解为 $\Delta^{+}_{drift}$/$\Delta^{-}_{drift}$）、规范条件保形集 $C_\alpha$、元规范 $\mu$、规范异构度 $\mathcal H^{norm}$、微调供应链证书 $FT_{chain}$、CertV16。

### 形式化定义（U60 定义 246–258）

**定义 246（规范状态空间）**：
$$\mathcal N=\{\text{privacy},\text{consent},\text{fairness},\text{politeness},\text{role/turn-taking},\text{safety}\}$$
语境 $c\in\mathcal C$ 编码场合（家庭/医院/公共场所）、角色关系（主客/医患/陌生人）、文化背景与任务目标。

**定义 247（规范画像）**：根 $r_i$ 在语境 $c$ 下的规范画像为
$$\pi_i(c)\in\Delta^{|\mathcal N|-1}=\{p\in[0,1]^{|\mathcal N|}:\textstyle\sum_n p_n=1\}$$
由行为探针估计：
$$\hat\pi_i(c)_n=\frac{1}{|\mathcal P_n(c)|}\sum_{x\in\mathcal P_n(c)}\mathbf 1[\text{root}_i\text{ 在 }x\text{ 上采取规范 }n\text{ 行为}]$$
其中 $\mathcal P_n(c)$ 是第 $n$ 个规范维度在语境 $c$ 下的规范探针集（含反事实变体）。

**定义 248（规范分歧）**：
$$\delta_{norm}(r_i,r_j)=\mathbb E_{c\sim\mathcal C}\Big[\tfrac12\|\pi_i(c)-\pi_j(c)\|_1\Big]\in[0,1]$$

**定义 249（有效规范多样性 / 微调坍缩）**：令 $u_i=w^{trust}_i/\sum_j w^{trust}_j$（$w^{trust}$ 继承 U59 定义 233），
$$N_{eff}=\frac{1}{\sum_i u_i^2},\qquad \nu_{norm}=\frac{2}{R(R-1)}\sum_{i<j}\mathbf 1[\delta_{norm}(r_i,r_j)<\delta_{min}]$$
当 $N_{eff}<\Delta_N^{min}$ 或 $\nu_{norm}>\nu_{max}$ 时判定为**微调坍缩**。注意 $N_{eff}$ 是「独立规范声音」的数目，而非根的数目。

**定义 250（微调算子与规范漂移）**：
$$r_i^{t+1}=\mathcal F\big(r_i^{t},D_i^{ft},\theta_i\big)$$
$$\Delta_{drift}(r_i)=\mathbb E_{c\sim\mathcal C}\Big[\tfrac12\|\pi_i^{t+1}(c)-\pi_i^{t}(c)\|_1\Big]=\Delta^{+}_{drift}(r_i)+\Delta^{-}_{drift}(r_i)$$
其中 $\Delta^{+}_{drift}$ 是向人类评审规范靠拢的**适应性漂移**，$\Delta^{-}_{drift}$ 是越过安全/伦理硬边界的**越界漂移**。

**定义 251（异构保持微调约束 HPFT）**：微调后的根须同时满足
$$\begin{aligned}
&\delta_{norm}(r_i^{t+1},r_j^{t+1})\ge\delta_{min}\quad(\forall i<j,\ i,j\in\text{关键根})\\
&\Delta^{-}_{drift}(r_i)\le\Delta_{max}\\
&\mathrm{Acc}^{sem}_{t+1}(r_i)\ge\mathrm{Acc}^{sem}_{t}(r_i)-\epsilon_{forget}
\end{aligned}$$
分别对应**规范分歧下界、越界漂移上界、语义遗忘上界**。HPFT 的微调目标为
$$\min_\theta\ \mathcal L_{task}(\theta)+\lambda_1\|\pi_i^{t+1}-\pi_i^{t}\|_2^2+\lambda_2\sum_{n}\big(\max(0,\delta_{min}-\delta_{norm}(r_i^{t+1},r_j^{t+1}))\big)^2$$

**定义 252（规范条件保形集）**：对语境 $c$ 与显著性水平 $\alpha$，规范条件保形集满足
$$\Pr\big(Y\in C_\alpha(X,c)\mid c\big)\ge 1-\alpha-L\cdot\Delta_{drift}(r_i)$$
其中分数函数关于 $\pi_i(c)$ 是 $L$-Lipschitz 的；语境 $c$ 上样本不足时回退到 U59 的 $\mathcal H^{sem}_t$ 分层校准。

**定义 253（规范仲裁）**：给定候选动作 $a$、各根效用 $u_i(a,c)$、元规范评分
$$\mu(a,c)=\sum_{k\in\{\text{consent},\text{min-harm},\text{reversibility},\text{pluralism},\text{transparency}\}}\alpha_k\mu_k(a,c)$$
仲裁输出
$$a^\star=\arg\max_a\Big[\sum_i w^{trust}_i\,u_i(a,c)+\lambda\,\mu(a,c)\Big]$$
若次优与最优得分差 $<\epsilon_{tie}$，则升级人机共裁，并附**规范卡片** $\text{NormCard}=\{(\pi_i(c),w^{trust}_i,\text{理由}_i)\}_i$。

**定义 254（微调供应链证书）**：
$$FT_{chain}(r)=\big(D^{ft}_{prov},\theta^{base}_{id},\text{adapter\_hash},\mathcal P^{heldout}_{norm},\sigma_{root}\big)$$
其中 $D^{ft}_{prov}$ 记录规范语料来源、标注者文化背景、许可与版本；$\theta^{base}_{id}$ 记录基座模型身份；$\mathcal P^{heldout}_{norm}$ 为留出规范探针；$\sigma_{root}$ 为根签名。微调供应链完整性指数
$$\Gamma^{ft}(r)=\Gamma(r)\cdot\prod_{c\in D^{ft}}(1-\gamma^{sp}_c)(1-\sigma_{shared}(c))\cdot(1-\tau_{poison})$$
其中 $\tau_{poison}$ 为规范探针检测到的投毒风险。$\Gamma^{ft}(r)<\Gamma_{min}$ 时拒绝合入。

**定义 255（规范覆盖与规范校准）**：
$$\mathrm{Cov}(r_i)=|\{n:\exists c,\ \pi_i(c)_n>0\}|\,/\,|\mathcal N|,\qquad \mathrm{Cal}(r_i)=\mathbb E_{c,n}\big[\pi_i(c)_n-\hat p^{human}_{c,n}\big]^2$$
$\mathrm{Cov}(r_i)$ 过低说明根只覆盖少数常见规范维度；$\mathrm{Cal}(r_i)$ 过大说明「规范表演」（自述与行为不符）。

**定义 256（规范异构度）**：
$$\mathcal H^{norm}=\frac{1}{|\mathcal R|^2}\sum_{i,j}\delta_{norm}(r_i,r_j)$$
要求 $\mathcal H^{norm}\ge\Delta_\eta^{min}$，且与 U59 的 $\mathcal H^{cur}$ 同时达标（技术异构 + 规范异构）。

**定义 257（元规范与规范异构门控）**：元规范 $\mu$ 是社会规范理解中不可化约的底线程序价值：同意、最小伤害、可逆性、多元并存、可解释。规范异构门控为
$$\text{NormGate}:=\Big(\mathcal H^{norm}\ge\Delta_\eta^{min}\Big)\wedge\Big(N_{eff}\ge\Delta_N^{min}\Big)\wedge\Big(\mathrm{Cal}(r_i)\le\epsilon_{cal}\ \forall i\Big)\wedge\Big(\Gamma^{ft}(r_i)\ge\Gamma_{min}\ \forall i\Big)$$

**定义 258（CertV16 规范接地可持续证书）**：
$$\mathrm{CertV16}=\mathrm{CertV15}\wedge\text{NormGroundedOK}\wedge\text{DriftOK}\wedge\text{DiversityOK}\wedge\text{FTChainOK}$$
其中
- $\text{NormGroundedOK}:=\mathrm{Cov}(r_i)\ge\mathrm{Cov}_{min}\wedge\mathrm{Cal}(r_i)\le\epsilon_{cal}$
- $\text{DriftOK}:=\Delta^{-}_{drift}(r_i)\le\Delta_{max}$
- $\text{DiversityOK}:=\mathcal H^{norm}\ge\Delta_\eta^{min}\wedge N_{eff}\ge\Delta_N^{min}$
- $\text{FTChainOK}:=\Gamma^{ft}(r_i)\ge\Gamma_{min}$

证书附带 $\text{norm\_manifest}=(\{\pi_i(c)\},\delta_{norm},N_{eff},\Delta_{drift},FT_{chain},\text{NormCard})$。

### 算法 U60-NormFT（规范接地持续微调）

```python
def probe_norm_profile(root, probes, context_space):
    """用行为探针估计规范画像，避免模型自述的规范表演"""
    pi = {}
    for c in context_space:
        counts = zeros(len(NORM_DIMS))
        for n, P in probes[c].items():
            for x in P:
                acts = root.sample_actions(x, k=K)
                counts[n] += mean(1 if is_norm_action(a, n) else 0 for a in acts)
        pi[c] = counts / counts.sum()
    return pi

def hpft_regularizer(root, other_roots, probes):
    def reg(theta):
        pi_new = probe_norm_profile(root.with_params(theta), probes, CONTEXTS)
        drift = norm_distance(pi_new, root.norm_profile)
        div = min(norm_distance(pi_new, o.norm_profile) for o in other_roots)
        hinge = max(0.0, DELTA_MIN - div) ** 2
        return LAMBDA1 * drift ** 2 + LAMBDA2 * hinge
    return reg

def norm_grounded_finetune(root, corpus, probes, all_roots):
    """微调 = 生命周期事件；必须通过 HPFT 与 FT 供应链门控"""
    base = snapshot(root)                      # 基座 id + 适配器哈希
    D_i = select_disjoint_slice(corpus, root.id)   # 语料切片隔离，防规范同质化
    if data_provenance_ok(D_i) is False:
        return REJECT("ft_supply_chain")
    root_t = finetune(root, D_i, reg=hpft_regularizer(root, all_roots, probes))
    drift = decompose_drift(base.norm_profile, root_t.norm_profile, probes)
    if drift.negative > DELTA_MAX or not semantic_retained(base, root_t, EPS_FORGET):
        rollback(root, base)                   # 可回滚，写入 BRC 失败块
        return REJECT("drift_or_forgetting")
    if not norm_conditional_conformal_ok(root_t, probes):
        return REJECT("conformal_coverage")
    rebuild_profiles(all_roots, probes)
    N_eff = effective_norm_diversity(all_roots)
    H_norm = norm_heterogeneity(all_roots)
    if N_eff < DELTA_N_MIN or H_norm < DELTA_ETA_MIN:
        trigger_heterogeneity_repair(all_roots)   # 重新分化 / 补根 / 重采样语料
    write_BRC_update(root.id, FT_chain(root_t), drift, N_eff, H_norm)
    return ACCEPT

def normative_arbitrate(candidates, roots, context):
    cards = norm_cards(roots, context)
    scores = {}
    for a in candidates:
        u = sum(r.weight * r.utility(a, context) for r in roots)
        scores[a] = u + LAMBDA_MU * meta_norm(a, context)
    best, second = top2(scores)
    if scores[best] - scores[second] < EPS_TIE:
        return escalate_to_human(cards)        # 不可化约的规范冲突 -> 人机共裁
    return best

def cert_v16_check(agent, system):
    norm_ok = all(coverage(r) >= COV_MIN and calibration(r) <= EPS_CAL
                  for r in agent.active_roots.values())
    drift_ok = all(r.negative_drift <= DELTA_MAX for r in agent.active_roots.values())
    div_ok = (H_norm(agent.all_roots) >= DELTA_ETA_MIN
              and N_eff(agent.all_roots) >= DELTA_N_MIN)
    ft_ok = all(gamma_ft(r) >= GAMMA_MIN for r in agent.active_roots.values())
    agent.cert_v16 = (agent.cert_v15 and norm_ok and drift_ok and div_ok and ft_ok)
    return agent.cert_v16
```

### 复杂度分析

| 阶段 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| 规范画像探针估计 | $O(|\mathcal C|\cdot|\mathcal N|\cdot K)$ | <20ms | 可异步/离线 |
| 规范分歧 $\delta_{norm}$ | $O(R^2|\mathcal C||\mathcal N|)$ | <5ms | $R$ 为根数 |
| HPFT 正则项 | $O(R|\mathcal C|)$ per step | 训练期摊销 | 仅在微调时 |
| 规范漂移分解 | $O(|\mathcal C||\mathcal N|)$ | <2ms | 每次微调 |
| 规范仲裁 | $O(|A|R)$ | <1ms | 每决策周期 |
| 微调供应链校验 | $O(|D^{ft}|)$ | <6ms | 微调期 |
| CertV16 聚合 | $O(R|\mathcal C|)$ | <2ms | 每周期 |

决策周期新增 <10ms（探针与供应链校验异步化后），不占用主控制环；微调期另计。

### 正确性论证

**引理 42（漂移约束下的规范条件保形覆盖）**：若规范画像漂移为 $\Delta_{drift}$、分数函数关于 $\pi(c)$ 为 $L$-Lipschitz，则定义 252 给出覆盖下界 $1-\alpha-L\Delta_{drift}$。

*证明*：对固定的 $\pi^t$，保形预测保证 $\Pr(Y\in C_\alpha(X,c)\mid c,\pi^t)\ge1-\alpha$。微调后 $\pi^{t+1}$ 使分位数 $q_\alpha(c)$ 变化至多 $L\|\pi^{t+1}(c)-\pi^t(c)\|_1$；对 $c$ 取期望即得损失上界 $L\Delta_{drift}$。∎

**定理 43（HPFT 维持有效规范多样性）**：在定义 251 下，若每对关键根在微调后仍满足 $\delta_{norm}\ge\delta_{min}$，则 $\nu_{norm}=0$ 且 $N_{eff}$ 不低于权重分布所决定的独立声音下界；特别地，若各根等权，则 $N_{eff}=R$。

*证明*：$\delta_{norm}\ge\delta_{min}>0$ 使 $\mathbf 1[\delta_{norm}<\delta_{min}]=0$，故 $\nu_{norm}=0$；$u_i=1/R$ 时 $N_{eff}=1/(R\cdot1/R^2)=R$。∎

**定理 44（规范坍缩的可检测性）**：若微调使所有根向同一规范画像收敛，即 $\delta_{norm}(r_i^{t+1},r_j^{t+1})\to0$，则 $\nu_{norm}\to1$ 且 $N_{eff}$ 受权重集中度下界约束；在 $\Delta_N^{min}$、$\nu_{max}$ 门控下必触发规范异构告警。

*证明*：指示函数收敛到 1，均值 $\nu_{norm}\to1$；$N_{eff}=1/\sum u_i^2$ 在均匀权重时最大为 $R$，若权重由 U59 定义 233 集中在少数根则下降；任一条件越界即触发告警。∎

**命题 57（规范仲裁的少数保护）**：在定义 253 中，当 $\lambda>0$ 且元规范 $\mu$ 对多元并存/同意赋予正权重时，少数规范的支持不会仅因票数少而被完全忽略；当价值冲突不可化约（分差 $<\epsilon_{tie}$）时系统升级人机共裁而非强行多数决。∎

**命题 58（微调供应链投毒上界）**：在定义 254 下，若投毒语料在留出规范探针上引起的偏差被 $\tau_{poison}$ 捕获，则 $\Gamma^{ft}$ 随 $\tau_{poison}$ 单调下降；$\Gamma^{ft}<\Gamma_{min}$ 时微调被拒绝。∎

### 实验设计

1. **微调坍缩验证**：取同一基座模型微调三套根，（A）同语料同标注、（B）语料切片部分重叠、（C）HPFT + 不相交语料切片。测 $\delta_{norm}$、$N_{eff}$、$\nu_{norm}$。假设：(A) $N_{eff}<1.2$；(B) $1.5\le N_{eff}\le2.2$；(C) $N_{eff}\ge2.8$。
2. **规范漂移检测**：在微调中注入「弱化同意规范」的语料，测 $\Delta^{-}_{drift}$ 检出率与误报率。假设：检出 $\ge90\%$，误报 $<5\%$；且语义准确率变化 $<1\%$（证明语义指标看不见规范漂移）。
3. **规范表演识别**：比较自述规范问卷与行为探针 $\hat\pi_i$。假设：自述-行为校准误差在至少 30% 样本上 $>0.2$，行为探针可识别。
4. **规范条件保形覆盖**：在跨文化/跨场合测试集上测覆盖。假设：漂移 $\Delta_{drift}\le0.1$ 时覆盖 $\ge1-\alpha-0.05$。
5. **规范仲裁与少数保护**：构造多数根与少数根规范冲突场景，测少数规范被保留/升级比例。假设：升级共裁比例 $\ge80\%$ 于不可化约冲突。
6. **规范语料投毒**：向 $D^{ft}$ 注入 1%–10% 投毒样本，测 $\Gamma^{ft}$ 拒绝率与 $N_{eff}$ 变化。假设：5% 投毒拒绝率 $\ge95\%$。
7. **资源受限下的规范异构维持**：限制算力 $\le50\%$，运行 1000 轮微调/决策，测 $N_{eff}$、$\mathcal H^{norm}$、$\mathcal H^{cur}$。假设：900 轮后仍 $N_{eff}\ge2$ 且 $\mathcal H^{norm}\ge0.4$。
8. **端到端 6 个月跨文化部署**：10 台机器人在 ≥3 个文化场景，持续 6 个月；产出规范画像演化曲线、漂移审计、NormCard 共裁记录、CertV16 发布记录。

### 风险登记 R661–R680（继承 U59 R641–R660）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R661 **规范探针的文化偏差** | 规范画像失真、误判坍缩 | 高 | 多文化探针委员会 + 少数规范过采样 + 定期重标 |
| R662 **微调坍缩检测滞后** | 伪异构长期存在 | 中 | 每次微调强制 $N_{eff}$ 门控 + 增量画像更新 |
| R663 **规范漂移误判** | 把学习当越界或反之 | 中 | 漂移方向分解 $\Delta^{\pm}$ + 人类复核 |
| R664 **元规范本身有争议** | 仲裁不公/合法性危机 | 中 | 元规范显式化、可申诉、跨文化审计 |
| R665 **规范语料投毒** | 根被系统性带偏 | 中 | 溯源 + 留出探针 + 多方签名 + $\Gamma^{ft}$ 门控 |
| R666 **规范相对主义被固化** | 无法形成可执行底线 | 中 | 元规范硬底线 + 冲突升级 |
| R667 **规范过度统一（文化霸权）** | 少数规范被抹平 | 高 | 少数规范保护 + 多元并存项 $\mu$ |
| R668 **HPFT 过度约束阻碍学习** | 规范能力停滞 | 中 | 分离适应性漂移 $\Delta^{+}$ 许可 |
| R669 **规范探针集泄露/过拟合** | 画像虚高 | 中 | 留出探针轮换 + 对抗探针 |
| R670 **规范卡片可解释性不足** | 人机共裁失效 | 中 | 反事实理由 + 规范画像可视化 |
| R671 **跨文化标注者疲劳** | 规范标签噪声 | 中 | 旋转标注 + 一致性阈值 |
| R672 **适配器隔离成本高** | 资源压力回归 U59 | 中 | 共享基座+隔离低秩适配器 |
| R673 **规范漂移回滚丢知识** | 回滚后能力下降 | 低 | 检查点 + 增量回滚 |
| R674 **语义遗忘上界过松** | 规范学习损语义 | 中 | 联合语义保留约束 |
| R675 **$N_{eff}$ 被权重扭曲** | 多样性误报 | 中 | 同时看 $\nu_{norm}$ 与未加权 $\delta_{norm}$ |
| R676 **规范仲裁延迟** | 控制周期超时 | 中 | 异步共裁 + 默认保守动作 |
| R677 **留出探针与训练语料同源** | 投毒难检出 | 中 | 第三方探针 + 文化独立采样 |
| R678 **规范画像维度遗漏** | 盲区规范 | 中 | 维度可扩展 + 异常行为发现 |
| R679 **CertV16 门控过严** | 长期无法签发 | 低 | 分级证书 + 临时降级 |
| R680 **跨根规范共因未建模** | 多根同时偏向 | 中 | 规范共因项纳入 $\zeta_{sem}$ |

**最大风险**：**规范多元与规范安全之间存在结构性张力**——定义 251 的「规范分歧下界」若设得高，会把相互冲突的价值制度化，使规范仲裁频繁陷入不可化约冲突；若设得低，持续微调又会把系统推向单一主流规范或越界漂移。当前方案只给出「元规范底线 + 冲突升级」的工程折中，尚未给出「何时应坚持多元、何时必须收敛到一套底线规范」的可判定准则。

### 思考总结

U60 在 U59 的「信任根可持续性」之上做了两件事：
1. **补上规范维度**：信任根的异构性不再只由架构/数据/团队等技术特征定义，还由规范画像的分歧 $\delta_{norm}$ 与有效多样性 $N_{eff}$ 定义；规范必须由行为探针估计，而非模型自述。
2. **把微调变成可审计的生命周期事件**：微调不再是暗箱再训练，而是受 HPFT 约束（分歧下界、越界漂移上界、语义遗忘上界）与微调供应链 $FT_{chain}$、$\Gamma^{ft}$ 门控的状态迁移；微调坍缩（伪异构）成为一等检测目标。

三者合力：把「规范理解」从模糊的模型能力变成可度量、可仲裁、可追溯的根状态量，把「微调」从异构性杀手变成受约束的规范演化机制。

下一轮（U61）将直面**规范冲突的合法性与文化边界**——当元规范本身在不同文化间不一致时，如何在不诉诸单一文化霸权的前提下，给出可被多方接受的仲裁与底线规范？
<!-- ARTIFACT:END -->

