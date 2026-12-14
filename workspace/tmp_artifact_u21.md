# 产物区 · PROGRESS-UNIBOT v21 · HUMANOID-DIFFUSION-SKILLBANK (创新点清单 v1)

## 0. 算法总览：CDSB · Contact-mode Diffusion Skill Bank

**核心思想**：U20 是「冻结底座 + 低秩动作技能库」；U21 把底座换成**接触模式条件扩散策略**，把技能增量放到**去噪网络**上，把组合放到 **score 空间**。系统变成一条两级流水线：慢层（10–20Hz）用组合扩散提出**多模态**全身动作块并自报不确定性，快层（500–1000Hz）用 WBC-QP 做**硬约束兜底**并签发可行性证书。人形机器人由此获得「敢想多模态、动则必可行」的能力。

```
                    ┌──────────── 慢层 10–20Hz ────────────┐
观测 o → φ* / 模式后验 → 模式兼容检索 → PoE 组合扩散采样 N 条候选
                                              │   U (专家分歧)
                                              ▼
                          WBC-Cert 可行性证书 μ  → 联合门控 → 选块
                                              │
                    └──────────── 快层 500–1000Hz ──────────┘
                                     WBC-QP 跟踪 + CBF 硬约束 → 关节力矩
                                              │ 成功/失败
                    信任分 ω / 低秩适配 / 模式库校准 ← 回放与归因
```

**主循环伪代码**：

```python
def cdsb_step(o):
    phi = f_attr(o)
    mode_post = CM_Classify(o, phi)            # I51: 接触模式后验
    cands = SB_Retrieve(phi, mode_post)        # I52: 模式兼容 + 信任分
    if not cands:
        return fallback_stabilize(o)           # 无可组合 → 保守站姿
    comp = PoE_Compose(cands)                  # I53: score 组合 + 温度
    chunks, U = comp.sample(n=8, return_uncert=True)   # 多模态候选
    ranked = []
    for a in chunks:
        mu = WBC_Cert(a, mode_post)            # I54: 可行性证书
        if mu <= mu_min and U <= tau_U:
            ranked.append((rank_score(mu, U), a))
    if not ranked:
        return fallback_stabilize(o)           # 双通道门控拦截
    a_star = max(ranked, key=lambda t: t[0])[1]
    outcome = execute_wbc(a_star)              # I55: 约束引导已并入采样
    if outcome.success:
        SB_UpdateTrust(cands, +alpha)
    else:
        delta = SB_Adapt(o, phi, mode_post)    # I56: 失效定秩 + 回放
        if validate(delta):
            SB_Ingest(phi, delta, mode_post)
    if n_objects % 50 == 0:
        SB_Consolidate()                       # 模式库校准 + 冗余合并
```

## 1. I51 CM-Diffuse 接触模式条件扩散策略 ★ 新增

**动机**：人形全身任务的多模态主要是**离散接触模式**（哪只脚支撑、哪只手接触、是否腾空），连续噪声不是主因。把模式显式化，扩散才不必用容量去「记」模式切换。

**形式化**：
- 底座去噪器 $\varepsilon_0(x_t,t,c)$（1D 时序 U-Net / DiT），动作块 $H=16$，$d\approx 40$（双臂 14 + 双腿 12 + 躯干/基座 12 + 手部 2）。
- 模式分类器 $q_\psi(m\mid o)$ 输出 $|\mathcal{M}|=12$ 维后验，温度标定使 ECE ≤ 0.05；模式标签来自足底力/接触传感器或仿真接触事件。
- 联合训练：$L=\mathbb{E}\big[\|\varepsilon-\varepsilon_\theta\|^2\big]+\beta\,\mathrm{CE}(q_\psi(m\mid o),m)$，共享编码器、头部分离。
- 推理按后验采样 $S=4$ 个模式，每模式采 2 条块，共 $N=8$ 条候选，保留多模态。

**算法步骤**：
1. 编码 $o$ → $\phi$；输出模式后验 $q_\psi(m\mid o)$
2. 取 top-$S$ 模式，各自条件去噪；返回带模式标签的候选块
3. 未经证书的候选不得执行（交 I54）

**复杂度**：模式头 $O(d_a|\mathcal{M}|)$；扩散 $O(S\cdot T\cdot H d^2)$，$T=10$ 步时慢层单次 ≈ 20–40ms（可并行）。

## 2. I52 SB-Retrieve++ 模式兼容技能检索器 ★ 改写自 U20 I46

**动机**：U20 只按属性相似度检索，会组合出「走路技能 + 左手抓取」但落地模式互斥的条目。人形上必须先过接触模式兼容关。

**形式化**：
- 兼容度 $\operatorname{comp}(m_i,m_j)=\mathbf{1}\big[m_i\cap m_j\ \text{可同时成立}\big]\cdot \kappa(m_i,m_j)$，由接触模式转移图给出（如 $LR$ 与 $L$ 双支撑兼容，$L$ 与 $R$ 单支撑互斥）。
- 检索分 $s_j=\cos(\phi^*,\phi_j)\cdot\omega_j\cdot q(m_j\mid o)\cdot\mathbf{1}[\operatorname{comp}\ge\tau_{comp}]$。
- 兼容单纯形 $\Delta_c=\{ \alpha\in\Delta^K:\alpha_j=0\ \text{若}\ \operatorname{comp}(m^*,m_j)<\tau_{comp}\}$。

**算法步骤**：
1. ANN 取 top-16 候选
2. 信任分过滤 $\omega_j>\tau_{active}$（继承 U20 φ_TRUST）
3. 模式兼容过滤 → top-$K\le4$；在 $\Delta_c$ 上归一化 $\alpha$
4. 输出 $(\varepsilon_j,\alpha_j)$、模式后验、支撑多边形

**复杂度**：$O(\log|\mathcal{B}|+K d_a)$，< 1.5ms。

## 3. I53 PoE-Compose 乘积专家组合与不确定性分解 ★ 新增

**动机**：U20 的凸组合是对**点估计动作**加权，组合是否正确只能执行后才知道。分布层组合能让模型「说出」它有多分裂。

**形式化**：
- 几何混合：$p_{comp}\propto\prod_j p_j^{\alpha_j}$，score 相加；共享方差高斯下有精确恒等式 $\varepsilon_{comp}=\sum_j\alpha_j\varepsilon_j$。
- 温度修正（防 PoE 过度锐化）：$\alpha_j\leftarrow \alpha_j^{1/T_{poe}}/\sum_l\alpha_l^{1/T_{poe}}$，$T_{poe}>1$ 时抑制过度自信。
- 不确定性分解（全方差律）：$V_{total}=\underbrace{\mathbb{E}_j[\sigma_j^2]}_{V_w}+\underbrace{\mathrm{Var}_j[\mu_j]}_{V_b}$，取 $U=V_b/(V_w+\epsilon_0)$。
- 预算：$\|\sum_j\alpha_j(B_jA_j)\|_F\le\rho_{max}$（继承 U20 φ_COMPOSE）；可一次性拼成 $B^*=[B_1..B_K]$、$A^*=[\alpha_1A_1;..;\alpha_KA_K]$，组合秩 $\le Kr$。

**算法步骤**：
1. 由 I52 得 $(\varepsilon_j,\alpha_j)$
2. 温度归一 + 预算缩放
3. 并行采样 $N$ 条，记录每条的模式标签与 per-expert 噪声预测
4. 返回候选块、$U$、以及逐专家归因向量（供失败分析）

**复杂度**：去噪附加 $O(rK(d+k))$ 每层；采样 $N$ 条与单策略同量级，可批处理。

## 4. I54 WBC-Cert 分层可行性与证书门控 ★ 新增

**动机**：扩散只保证「像训练数据」，不保证「物理可行」。人形的硬约束必须交给高频、可证明的 QP 层。

**形式化**：
- WBC-QP：$\min_{\tau}\|\tau-\tau_{ff}\|^2$ s.t. 浮动基动力学、摩擦锥 $\|f_t\|\le\mu_s f_n$、关节/力矩限位、CoM 支撑 CBF：$\dot h+\gamma h\ge0,\ h=\mathrm{dist}(\mathrm{CoM},\mathcal{S}(m))$。
- 证书：$\mu(a)=\sum\text{slack}^\top\text{slack}$（不可行时为正），可行性判据 $\mu\le\mu_{min}$；对前 $H_c=4$ 步做短时域证书以省算力。
- 联合门控分：$\mathrm{score}(a)=\exp(-\mu/\sigma_\mu)\cdot\exp(-U/\sigma_U)$，两项都过阈才允许执行。

**算法步骤**：
1. 取候选块的前 $H_c$ 步，滚动求解 QP
2. 记录 $\mu$ 与对动作的梯度 $\partial\mu/\partial a$
3. 双通道门控；全被拒 → 回退稳定站姿（非底座盲动）
4. 证书结果回写 I56 用于模式库校准

**复杂度**：QP @ 1kHz 约 0.1–0.3ms；证书抽查 8 条 × 4 步 ≈ 3–8ms（与慢层同周期）。

## 5. I55 Safe-Denoise 约束引导与多模态保持去噪 ★ 新增

**动机**：直接在采样末端投影会塌缩多模态；全程强投影又会把可行域边缘的有用模式删掉。约束应**退火式**介入。

**形式化**：
- 引导采样：$x_{t-1}=\mu_\theta(x_t)-\eta_t\nabla_a\mu(a_{0:H})+\sigma_t z$，$\eta_t$ 随去噪从 $0$ 单调升到 $\eta_{max}$（高噪声阶段保留多模态，低噪声阶段保证可行）。
- 切空间投影：末端对局部线性化约束流形 $\mathcal{M}_c$ 做切空间投影，保留切向多样性：$x\leftarrow x-\Pi_{\mathcal{M}_c}(x)$，而非欧氏最近点硬投影。
- 模式一致性：同一候选内接触模式标签全程冻结，禁止中途切换（避免生成「半跨步半侧身」）。

**算法步骤**：
1. 采样时注入 $\partial\mu/\partial a$ 引导
2. 依 $\eta_t$ 调度退火；末端切空间投影
3. 输出前做 I54 证书复核（引导是软约束，证书是硬校验）

**复杂度**：每步多一次约束梯度，约 +10–20%；末端投影 $O(d^2)$。

## 6. I56 SB-Adapt++ 扩散适配器与模式库治理 ★ 改写自 U20 I48/I49

**动机**：新物体失败时，要在**去噪网络**的低秩子空间里适配，并保持接触模式语义不发生漂移。

**形式化**：
- 失效梯度 $G=\sum_i\nabla_\theta L_i$，top-$r$ SVD 得 $U_r,V_r$；初始化 $B_{new}=U_rc_B,\ A_{new}=c_AV_r^\top$。
- 目标即想法区定义 6：任务 + 回放一致性 + 模式 KL + Frobenius 正则；早停于 $\|\delta_{new}\|_F\le\rho_{max}/2$。
- 库治理：冗余度 $\mathrm{red}(i,j)=\cos(\mathrm{vec}(\delta_i),\mathrm{vec}(\delta_j))\cdot\cos(\phi_i,\phi_j)\cdot\operatorname{comp}(m_i,m_j)$；簇内 top-$r$ SVD 合并 + 回放蒸馏；模式后验随合并重标定。
- 漂移监测：$q_\psi$ 在新鲜数据上的 ECE 或模式熵偏移超阈 → 触发重标定，旧技能 $\omega$ 按 U20 时效衰减。

**算法步骤**：
1. $n\le20$ episodes 采失败/成功对比
2. 梯度 SVD 定秩 → 回放训练（按模式分层）
3. 验证：新物体成功率 + 旧技能抽查 + 模式后验一致性
4. 通过入库；否则降秩重试；再失败标记「库外」上报采集
5. 每 50 物体：合并 + 淘汰 + 模式重标定

**复杂度**：SVD $O(dkr)$；训练 $O(n\cdot r(d+k))$，分钟级；合并离线。

## 7. 正确性论证

**命题 1（score 组合恒等式）**：设各专家去噪器共享噪声方差且在同一步 $x_t$ 上一致，则几何混合 $p_{comp}\propto\prod_jp_j^{\alpha_j}$ 的噪声预测严格等于 $\sum_j\alpha_j\varepsilon_j$；否则差异以方差失配项 $O(\max_j|\sigma_j^2-\sigma^2|)$ 有界。它把 U20 的动作凸组合升级为有分布语义的组合。

**命题 2（不确定性可分解且单调）**：由全方差律，$V_{total}=V_w+V_b$。当专家完全一致（$\varepsilon_j\equiv\varepsilon_{comp}$）时 $U=0$；当专家分裂时 $U$ 随 $V_b$ 单调增。故 $U$ 是执行前错配的**保守探测器**：$U\le\tau_U$ 排除「高分歧组合」，但不保证排除「一致地错」。

**命题 3（证书可靠性）**：若 WBC-QP 对候选块前 $H_c$ 步皆可行（$\mu=0$）且跟踪误差有界，则执行这些步时摩擦锥、力矩、CoM 支撑约束被满足；证书只覆盖**低层物理约束**，不覆盖任务语义正确性（见风险 R104）。

**命题 4（分布式泛化界）**：设模式后验标定误差 $\epsilon_{cal}$、属性凸包缺口 $d_{hull}$、单专家拟合误差 $\epsilon_{fit}$，则组合策略相对最优模式条件策略的次优性
$$\mathrm{subopt}\le C_1 d_{hull}+C_2\,\epsilon_{cal}+C_3\max_j\epsilon_{fit}+O(\epsilon_{fit}^2),$$
相比 U20 定义 5 多出**模式标定项**——它正是人形特有的新失效源，也是 I56 漂移监测的理论依据。

**已知假设与局限**：(a) 接触模式可观测/可标定，否则后验噪声直接放大；(b) 高斯共享方差近似使命题 1 为近似恒等式；(c) 证书依赖仿真约束模型，sim-to-real 有模型误差；(d) PoE 会锐化分布，温度项只是缓解而非消除过度自信。

## 8. 复杂度与时延预算

| 环节 | 复杂度 | 预算 |
|---|---|---|
| I51 模式头 + 编码 | $O(d_a|\mathcal{M}|)$ | < 2ms |
| I52 检索 | $O(\log\|\mathcal{B}\|+Kd_a)$ | < 1.5ms |
| I53 组合采样（N=8） | $O(NTrK(d+k))$ | 20–40ms @ 慢层 |
| I54 证书（8×4 步 QP） | $O(N H_c\cdot\mathrm{QP})$ | 3–8ms |
| I55 引导开销 | +10–20% 采样 | 计入慢层 |
| 快层 WBC-QP | $O(\mathrm{QP})$ | 0.1–0.3ms @ 500–1000Hz |
| I56 适配 / 合并 | $O(dkr)+O(n r(d+k))$ / 离线 | 分钟级 / 每 50 物体 |

端到端关键路径：慢层 30–50ms 出块 + 快层持续跟踪；决策延迟目标 < 60ms，控制回路不受慢层阻塞。

## 9. 规格契约（继承 U20，改写 2 条 + 新增 3 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_MODE | $\square(\mathrm{compose}\rightarrow \alpha\in\Delta_c\wedge \mathrm{cal}(q_\psi)\le\epsilon_{cal})$ | 只允许模式兼容且已标定的组合 |
| φ_POE | $\square(\mathrm{execute}\rightarrow \alpha\in\Delta^{K}\wedge\|\delta^*\|_F\le\rho_{max}\wedge T_{poe}\ge1)$ | 组合有界且不过度锐化 |
| φ_CERT | $\square(\mathrm{execute}(a)\rightarrow \mu(a)\le\mu_{min})$ | 无有效证书不得执行 |
| φ_OOD | $\square(U>\tau_U\rightarrow\mathrm{fallback})$ | 专家高分歧必须回退 |
| φ_FORGET | 继承 U20：$\sup_{o\in\mathcal{E}_{old}}\|\pi_{new}(o)-\pi_{old}(o)\|\le\epsilon_{forget}$ | 旧技能退化上界 |
| φ_GUARD | 继承 U18/U19/U20 执行层安全门 | 低层安全不变 |

## 10. 实验设计 E-U21

| 门 | 指标 | 阈值 |
|---|---|---|
| E62 | 新物体首试成功率（纯组合、零样本） | ≥ 55% |
| E63 | 20 episodes 适配后成功率 | ≥ 85% |
| E64 | 100 个新物体后旧技能保持率 | ≥ 95% |
| E65 | 慢层决策延迟 / 快层控制频率 | ≤ 60ms / ≥ 500Hz |
| E66 | 约束违反率与摔倒率（每小时） | < 1e-3 |
| E67 | 用 $U$ 检测错配/OOD 的 AUROC | ≥ 0.90 |
| E68 | 多模态覆盖：成功模式数 / 模式熵 | 显著高于确定性基线 |
| E69 | PoE 组合 vs 动作平均 vs 单技能：成功率/成本帕累托 | PoE 占优 |
| E70 | 证书 $\mu$ 与实际违反的相关性（sim-to-real） | Pearson r ≥ 0.8 |
| E71 | 合并后技能回归降幅 | ≤ 2% |

仿真平台：Isaac Gym / MuJoCo 上 Unitree G1/H1 类人形；任务取全身 loco-manipulation（端托盘、开门、递物、推车）。基线：单扩散策略、ACT/DP3 确定性策略、U20 SkillBank-LoRA、普通 MoE。

## 11. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R104 模式误标定 | 物理可行但语义错误，安全层拦不住 | 中-高 | 模式后验标定 + 多假设采样 + 语义一致性回放抽查 |
| R105 PoE 过度锐化 | 组合后模式塌缩、过度自信 | 中-高 | 温度 $T_{poe}$ + 分歧门控 + 熵正则 |
| R106 慢层延迟 | 高动态任务错过时机 | 中 | 动作块 + 快层跟踪 + 蒸馏少步采样器 |
| R107 sim-to-real 约束失配 | 证书在真机失效 | 中 | 鲁棒 CBF + 真机在线辨识 + 保守裕度 |
| R108 低秩容量不足 | 高自由度全身欠拟合 | 中 | 失败梯度定秩 + 秩预算调度 + 按层分配 |
| R109 模式库膨胀 | 检索歧义、组合冲突 | 低-中 | 模式兼容聚类 + SVD 合并 + 冷档淘汰 |

## 12. 最值得押注

**I51–I56 CDSB**：把 U20 的「参数技能库」推进到「分布技能库」——接触模式显式化让扩散的多模态有了物理落点，score 组合把 U20 的点估计凸组合升级为带分布语义的组合，专家分歧 $U$ 给出**执行前**的错配探测，WBC 证书给出**低层物理**的硬保证。它补上了 U20 最大的结构性缺陷（组合错误只能事后发现），并为命题 4 的「模式标定项」提供了可操作抓手。

**最大风险**：接触模式后验的跨物体误判——扩散会在错误模式下生成物理可行且高概率的动作，$U$ 与 $\mu$ 双双过关，安全只保证不摔倒、不保证做对事；若模式标定无法跨物体迁移，整套多模态优势会退化为「高效地做错」。
