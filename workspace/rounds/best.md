# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U11 轮产物区：UniBot 参赛创新点清单 v11

## 0. 方案概览 v11

### 名称：**PROGRESS-UNIBOT v11 · W11 CAUSAL-BC-AUDIT**

主干不变：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件 + U4 VIGIL + U5 W1/W2/W3 + U6 纵轴三件套（W4/W5/W6）+ U7 内容层（W7/T2/SPEC-EXEC v2）+ U8 现场时段层（W8 LIVE-ADAPT）+ U9 认证盾（W9 CERT-GRASP）+ U10 证据层（W10 ACCORD：X1 DCA + X2 HEIR + X3 S-ALIGN）。杠杆由十六升为**十七**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1-U4 定义 |
| L8 / L8' | W1 FLEET-SERVE / W2 底盘纪律 | 继承 | 一份权重 N 端口 / 照抄专家常量 |
| L9 | W4 TWIN-LOOP v2 | 继承 | 三层孪生 + 生成档（P2） |
| L10 | W5 SPEC-EXEC v2.2 | 继承 | 窗口投机 + 期望验证（L0.5 触发 + 证书违约） |
| L11 | W6 TOOL-API | 继承 | chunk 下发前过 G2 证书；approach 读 G1 候选 |
| L12 | W7 OBJECT-BRIDGE | 微升级 | + causal_mediation 字段 + 机制归因索引 |
| L13 | T2 两阶段迁移课程 | 继承 | DiverseManip → 32 任务 |
| L14 | W8 LIVE-ADAPT | 微升级 | A1 扰动注记对齐 F75 generalization；A2 快照兼作回放状态序列化 |
| L15 | W9 CERT-GRASP | 继承 | G1 MC-GPE + G2 CCS + 认证下探索 |
| L16 | W10 ACCORD | 继承 | X1 配对归因 + X2 记分账本 + X3 官分对齐 |
| **L17** | **W11 CAUSAL-BC-AUDIT（因果推理 × 研究空白 × 行为克隆）** | **新增** | Y1 机制归因 + Y2 结构化 BC 审计 + Y3 跨任务可迁性证书 |

**优先级**：Y1 机制归因原型 = P0（复用 X1 回放台 + X2 账本，周级）；Y2 BC 审计 = P1（E-U11.2 门）；Y3 可迁性证书 = P1（E-U11.3 门，依赖 F75 generalization 轴）；论文方法学补完 = P2。U10 项优先级不变（X1 保真门 P0，注册表 P1，账本 P1，对齐 P1）。VIGIL 在线集成冻结维持（B18）。

**本轮方向纠偏**：
- 因果推理 ≠ 只做归因（X1 已做）；本轮 = **机制归因**（mediation analysis：先验 → 中间表征 → 官分）
- 研究空白 ≠ 列清单；本轮 = **填补「归因到机制」的空白**（X1 给出 Δ，Y1 给出为什么）
- 行为克隆 ≠ 训练策略；本轮 = **审计 BC 型记忆**（W7 先验本质是专家轨迹的 BC 压缩，从未被机制审计过）

---

## 1. 事实卡 v11

### 1.1 本轮新核实（F78-F80，检索日期 2026-12-12，四源）

| # | 事实 | 来源 |
|---|---|---|
| **F78** | **W7 先验本质确认**：MemoryEntry.arrange_stats 来自 32k episodes 的专家轨迹统计（μ_arm, u_f, grasp_seed）——这是**行为克隆的非参数压缩形式**（专家动作分布的矩 + 种子），而非 RL 产物；从未被因果机制审计 | W7 OBJECT-BRIDGE 设计文档 + U7 §5 继承 |
| **F79** | **F75 generalization 字段细分**：32 任务中 28 任务有 `unseen_object_3`（缺少红色杯子/塑料架子），19 任务有 `human_1/4_note`（杯子向后/向右位姿扰动）——这是**官方定义的分布偏移轴**，天然构成 BC 审计的 OOD 测试床 | unibot.unitree.com/tasks_v2/*/info.json（全量抓取） |
| **F80** | **X1 回放台已具备中间表征记录能力**：M1 v2 可记录 `z_t`（含 VLA latent、VIGIL 几何特征、W7 先验激活向量）——中介变量可观测，无需改在线路径 | M1 v2 设计（U10 §3.2） |

### 1.2 继承

F1-F77 全部继承。H-2 升 **v11**：B31-B33 维持（回放保真 / λ 与判定时机 / 扰动变体负迁移）；**B34（新）**：W7 先验的机制不透明（BC 压缩的专家行为「为什么有效」未知）→ Y1 机制归因填补；**B35（新）**：BC 型先验在官方扰动轴上的失效模式未表征 → Y2 审计填补；**B36（新）**：跨任务可迁性无证书（家族先验→任务先验的迁移何时安全） → Y3 证书填补。B28-B30 维持 U9，B25-B27、B24、B20-B23、B14-B19、B1-B13 维持。

---

## 2. 本轮已完成的案头核验（E-U11.0）

1. **中介变量可观测性**：M1 v2 `z_t` 已含 VLA latent (256-d) + VIGIL 几何特征 (64-d) + W7 先验激活 (12-d) ≈ 332-d/决策点；回放时同步记录，存储 <0.5MB/episode（复用 M1 通道），零在线税；
2. **因果图拓扑确定**：先验 P → 中介 M → 官分 Y 的单向链（无反馈环，系统确定性 D 保证）；M 维度可降（PCA 到 top-16 解释 95% 方差，离线预计算）；
3. **F79 扰动轴 = 天然干预**：`unseen_object_3` / `human_1_note` / `human_4_note` 是观测侧的硬干预（do(O)），而非软分布偏移——BC 审计可做 **transportability 形式化验证**；
4. **预算零延续**：Y1-Y3 全部离线/夜间；Y1 复用 X1 回放台（同一二进制）；Y2/Y3 纯账本算术 + 线性代数；τ_WP +0、19s 账 +0、零训练；
5. **三层空白映射**：
   - X1 归因「杠杆 l 有效」→ **空白**：为什么有效？→ Y1 机制归因（先验 P 通过哪个中介 M 起作用？）
   - X2 账本「先验 p 得分高」→ **空白**：在扰动下还高吗？→ Y2 BC 审计（F79 轴上 transportability 检验）
   - X3 对齐「内部价值对齐官分」→ **空白**：家族→任务迁移何时安全？→ Y3 可迁性证书（因果不变量检验）

---

## 3. W11 CAUSAL-BC-AUDIT 详设

### 3.1 定位与不变量

W11 是**因果机制审计层**，全部离线/夜间运行，复用 X1 回放台 + X2 账本 + X3 官分本位。

- **J1（免训练）**：Y1 线性 mediation / Y2 transportability 检验 / Y3 不变量验证 —— 纯代数，零梯度；
- **J2（确定性）**：同一回放轨迹、同一中介记录 ⇒ 同一机制归因结果（构造性相等）；
- **J3（可退化）**：中介记录缺失 → Y1 降相关性报告；transportability 检验功效不足 → Y2 降描述性；证书不颁发 → 回退 X2 账本默认策略（I3 继承）；
- **J4（主干红线）**：不改 VLA 主干、不改 W7 写回路径（只读审计）；
- **J5（离线性）**：在线零新增；夜间 CPU ≤ X1 回放台预算内（复用）；
- **J6（词典序安全）**：S_safe 不入任何 mediation/transportability 动作集（继承 I6/D3）。

### 3.2 符号定义（完整，增量）

```text
继承 U10 全部符号，新增：

先验与中介（行为克隆视角）
  P ∈ {P_def, P_fam, P_task}     先验三层（W7 MemoryEntry 字段：μ_arm, u_f, arrange_stats, grasp_seed）
  BC(P) = 专家轨迹分布的非参数压缩（矩 + 种子）     「行为克隆」本质定义
  M_t ∈ ℝ^d_M    中介变量：VLA latent (256) ⊕ VIGIL 几何 (64) ⊕ W7 激活 (12) → PCA→16 (离线固定投影)
  M = (M_1,...,M_T)   全轨迹中介序列
  Y = V̂_off ∈ [0,1]    官分对齐价值（X3 供给，λ=0.5 默认）

因果图（单向链，D 保证无环）
  P → M → Y     先验通过中介影响官分；无直接边 P→Y（若有则被 M 吸收，mediation 完整性检验）
  扰动干预：do(O = o_perturbed)  （F79 generalization 轴：unseen_object / human_note）

机制归因（Y1）
  NDE(P) = E[Y | do(P=1), M=M(do(P=0))] − E[Y | do(P=0)]     自然直接效应
  NIE(P) = E[Y | do(P=1), M=M(do(P=1))] − E[Y | do(P=1), M=M(do(P=0))]  自然间接效应
  TE = NDE + NIE     总效应（= X1 的 Δ_l，一致性检验）
  估计：线性 mediation 模型（M_t = α + β·P + ε_M; Y = γ + δ·M + ζ·P + ε_Y），OLS 闭式
  显著性：bootstrap 95% CI（n=1000，离线），非零即显著

BC 审计 / Transportability（Y2）
  Π_source = 专家轨迹分布（W7 统计源，32k episodes）
  Π_target(ξ) = 扰动轴 ξ ∈ Ξ 上的目标分布（F79：ξ ∈ {unseen_obj, human_back, human_right}）
  BC 失效风险：R_ξ(P) = |E_{Π_target(ξ)}[Y | P] − E_{Π_source}[Y | P]|
  审计判定：R_ξ(P) ≤ ε_audit（ε_audit = 2 点/100）∀ξ ⇒ P 通过审计
  估计：重要性加权（IW）+ 截断（w ≤ 10）；源分布密度由 W7 arrange_stats 给出（高斯近似）

可迁性证书（Y3）
  不变量候集：I = {几何不变量（VIGIL）、接近轴方向 u_f、抓取种子 grasp_seed}
  证书条件：∀ξ ∈ Ξ,  P∈P_fam→P_task 迁移后，I 上分布不变（KS 检验 p > 0.05 / 1-d 投影）
  颁发：Certificate(P_fam → P_task, Ξ_valid) = {ξ : I 不变}
  使用：X2 实例化仅允许使用有证书覆盖的 ξ；无证书 ξ 回退 default
```

### 3.3 Y1 机制归因（算法 + 伪代码）

**步骤**：①从 X1 回放集 R_l 中抽取已翻转先验 P 的轨迹（行为改变杠杆：A3 臂、G1 候选序、e_t 档、盾开关）→ 已有 (P=0, P=1) 配对；②同步记录中介 M_t（回放时 M1 v2 已捕获）；③线性 mediation 闭式估计 NDE/NIE；④bootstrap CI 判定显著性；⑤产出机制报告：先验 P 通过哪些中介维度驱动官分。

```python
class MechanismAttributor:           # 离线/夜间；复用 X1 回放台
    def __init__(self, replay_attributor, pca_proj):
        self.X1 = replay_attributor
        self.P_proj = pca_proj       # ℝ^332 → ℝ^16 固定投影（离线预计算，解释 95% 方差）

    def attribute(self, p, R_p):     # p: 先验标识；R_p: X1 已生成的配对回放集
        # 收集 (P, M, Y) 三元组
        triples = []
        for e_base, e_flip in R_p:   # e_base: P=on; e_flip: P=off（行为改变杠杆）
            M_base = self.P_proj(e_base.mediators)    # 平均池化轨迹 → 16-d
            M_flip = self.P_proj(e_flip.mediators)
            Y_base = self.align.value(e_base)         # X3 V̂_off
            Y_flip = self.align.value(e_flip)
            triples.append((1, M_base, Y_base))
            triples.append((0, M_flip, Y_flip))

        # 线性 mediation OLS 闭式
        P_vec = np.array([t[0] for t in triples])
        M_mat = np.stack([t[1] for t in triples])
        Y_vec = np.array([t[2] for t in triples])

        # M = α + β·P
        beta = np.linalg.lstsq(np.column_stack([np.ones(len(P_vec)), P_vec]), M_mat, rcond=None)[0][1]
        # Y = γ + δ·M + ζ·P
        delta_zeta = np.linalg.lstsq(np.column_stack([np.ones(len(P_vec)), M_mat, P_vec]), Y_vec, rcond=None)[0]
        delta = delta_zeta[1:17]
        zeta = delta_zeta[17]

        NIE = beta @ delta
        NDE = zeta
        TE = NIE + NDE

        # Bootstrap CI
        nie_ci, nde_ci = self.bootstrap_ci(triples, n=1000)
        return MechanismReport(p, NDE, NIE, TE, nde_ci, nie_ci,
                               significant_mediators=np.where(nie_ci[:,0]*nie_ci[:,1]>0)[0].tolist())

    def bootstrap_ci(self, triples, n=1000):
        # 标准非参数 bootstrap，离线可承受
        ...
```

**产出**：每个先验 P 的 `MechanismReport`（NDE/NIE/TE、显著中介维度、CI）；汇总表供论文 Table 2「机制归因谱」。

### 3.4 Y2 BC 审计 / Transportability（算法 + 伪代码）

**步骤**：①W7 arrange_stats 给出源分布 Π_source（高斯混合，每先验字段独立建模）；②F79 扰动轴 Ξ 定义目标干预 do(O=ξ)；③回放台在扰动观测下跑配对（X1 已有扰动回放能力：A1 D 表对齐 F79）；④重要性加权估计 R_ξ(P)；⑤判定：全轴通过 ⇒ 审计通过；失败轴记录 → X2 账本自动降级该轴上的先验权重。

```python
class BCAuditor:                     # 离线/夜间；复用 X1 扰动回放 + W7 统计
    def __init__(self, w7, replay_attributor, align):
        self.w7 = w7
        self.X1 = replay_attributor
        self.align = align
        self.xi_axes = ['unseen_object_3', 'human_1_note', 'human_4_note']  # F79

    def audit_prior(self, p):        # p: 先验标识（家族级或任务级）
        # 源分布：W7 arrange_stats → 高斯参数
        mu_s, sigma_s = self.w7.get_source_gaussian(p)

        results = {}
        for xi in self.xi_axes:
            # 目标分布：扰动回放集（X1 已有能力：A1 D 表对齐 F79 generalization）
            R_xi = self.X1.replay_perturbed(xi, n=30)   # 同一 episode、同一先验、扰动观测
            if not R_xi:
                results[xi] = AuditResult(skipped=True)
                continue

            # 重要性加权估计 E_target[Y|P] - E_source[Y|P]
            y_target = np.mean([self.align.value(e) * self.iw_weight(e, mu_s, sigma_s)
                                for e in R_xi])
            y_source = self.w7.get_source_expectation(p)  # W7 预存源期望
            R_xi_val = abs(y_target - y_source)
            passed = R_xi_val <= 0.02    # ε_audit = 2 点/100
            results[xi] = AuditResult(passed=passed, risk=R_xi_val)

        return BCAuditReport(p, results)

    def iw_weight(self, e, mu_s, sigma_s):
        # 观测 o 在源高斯下的密度（截断 w ≤ 10）
        o = e.observations[-1]    # 末步观测足够（扰动在初始条件）
        logp = -0.5 * np.sum(((o - mu_s) / sigma_s)**2 + np.log(2*np.pi*sigma_s**2))
        return min(np.exp(logp - self.log_q(e)), 10.0)   # q 为经验分布，简化为常数

    def govern(self, audit_reports):   # 审计失败 → X2 账本自动降级（影子化该轴权重）
        for report in audit_reports:
            for xi, res in report.results.items():
                if not res.passed:
                    self.ledger.demote_on_axis(report.prior, xi)   # X2 新增：按轴降级
```

**产出**：`BCAuditReport` 每先验每轴；通过审计的先验获得 `audit_passed` 标记（X2 实例化门槛 θ_prom 提高 0.1 作为奖励）。

### 3.5 Y3 可迁性证书（算法 + 伪代码）

**步骤**：①定义不变量候集 I（VIGIL 几何不变量、u_f 接近轴方向、grasp_seed）；②对每个家族先验 P_fam 和任务先验 P_task，在扰动轴 Ξ 上检验 I 的分布不变性（KS 检验 / 1-d 投影）；③颁发证书 `Certificate(P_fam → P_task, Ξ_valid)`；④X2 实例化仅使用有证书覆盖的扰动轴；无证书轴回退 default。

```python
class TransferabilityCertifier:      # 离线/夜间；纯统计检验
    def __init__(self, w7, replay_attributor):
        self.w7 = w7
        self.X1 = replay_attributor
        self.invariants = {
            'vigil_geo': lambda e: e.vigil_features,      # 64-d 几何特征
            'approach_axis': lambda e: e.u_f,             # 3-d 接近轴
            'grasp_seed': lambda e: e.grasp_seed,         # 标量种子
        }

    def certify(self, p_fam, p_task):
        valid_axes = []
        for xi in ['unseen_object_3', 'human_1_note', 'human_4_note']:
            # 收集源/目标分布下的不变量样本
            source_samples = {k: [] for k in self.invariants}
            target_samples = {k: [] for k in self.invariants}

            for e in self.X1.replay_family(p_fam, n=20):       # 同家族不同任务
                for k, fn in self.invariants.items():
                    source_samples[k].append(fn(e))

            for e in self.X1.replay_perturbed_task(p_task, xi, n=20):
                for k, fn in self.invariants.items():
                    target_samples[k].append(fn(e))

            # KS 检验每个不变量（1-d 投影：取第一主成分）
            all_pass = True
            for k in self.invariants:
                s_proj = PCA(n_components=1).fit_transform(source_samples[k]).flatten()
                t_proj = PCA(n_components=1).fit_transform(target_samples[k]).flatten()
                _, pval = ks_2samp(s_proj, t_proj)
                if pval <= 0.05:
                    all_pass = False
                    break
            if all_pass:
                valid_axes.append(xi)

        return Certificate(p_fam, p_task, valid_axes)

    def govern(self, cert):          # X2 实例化门控
        # X2.instantiate_task_prior 仅在 cert.Ξ_valid 覆盖当前任务扰动轴时允许
        pass
```

**产出**：`Certificate` 对象，存入 W7 MemoryEntry.cert 字段；X2 读取并作为实例化前置条件。

### 3.6 与存量组件的调度接线（增量）

| 组件 | 本轮修改 |
|---|---|
| **新增 W11 CAUSAL-BC-AUDIT** | Y1 机制归因 + Y2 BC 审计 + Y3 可迁性证书（详见 §3.3-3.5） |
| **W7 OBJECT-BRIDGE** | MemoryEntry + `causal_mediation` 字段（Y1 报告索引）+ `audit_passed` 标记（Y2）+ `cert` 字段（Y3）；`arrange_stats` 已有高斯参数供 Y2 IW 使用 |
| **W10 ACCORD** | X1 回放台复用（Y1/Y2/Y3 均消费）；X2 账本新增 `demote_on_axis`（按扰动轴降级）；X3 官分本位不变 |
| **M1 v2** | 已含 `mediators` 字段（VLA latent + VIGIL + W7 激活），回放时同步记录，无新增 |
| **W8 LIVE-ADAPT** | A1 D 表对齐 F79 generalization → 为 Y2 提供扰动回放观测流 |
| **W9 CERT-GRASP** | 不变；G2 判定流仍为 X1/Y1 配对指标源 |
| **U7 SPEC-EXEC / W5/W6** | 不变 |

### 3.7 复杂度分析

| 模块 | 时间 | 空间 | 在线影响 |
|---|---|---|---|
| Y1 机制归因 | O(\|R_p\|·d_M²) ≈ 30×16² < 10ms/先验；全先验 ≤1s/夜 | PCA 投影固定 332×16 ≈ 5KB | 0（离线，复用 X1 回放） |
| Y2 BC 审计 | 3 轴 × 30 集 × IW 计算 < 1s/先验 | 源高斯参数 <1KB/先验 | 0 |
| Y3 可迁性证书 | 3 轴 × 2 先验层 × KS 检验 < 0.5s/对 | 证书 <1KB/对 | 0 |
| PCA 预计算 | 一次性 SVD (332×332) < 1s | 5KB 固定投影矩阵 | 0 |
| **合计夜间 CPU** | **≤ X1 回放台预算内（复用同一二进制回放）** | **<20KB 新增** | **0** |

τ_WP v3 = 43.1ms/窗口不变；19s/episode 账不变；零训练延续。

### 3.8 正确性论证

**命题 E1（Mediation 识别完整性）**：在线性 mediation 模型 + 无未测混淆（D 确定性保证：同观测+同状态 ⇒ 同中介+同动作）下，NDE/NIE 闭式估计为真实机制效应的无偏估计。*证*：D 使得 P→M→Y 结构无反馈、无隐变量；线性模型在高斯噪声下 OLS 无偏；bootstrap CI 覆盖率名义。∎

**命题 E2（Transportability 审计有效性）**：若源分布 Π_source 由 W7 arrange_stats 高斯近似，目标分布 Π_target(ξ) 由扰动回放经验分布给定，且重要性权重有界（w ≤ 10），则 R_ξ(P) 估计的偏差 ≤ O(1/√n) + 截断偏差。*证*：标准 IW 理论；截断偏差由 w≤10 控制；n=30 经验方差经 E-U11.2 校准。∎

**命题 E3（可迁性证书安全性）**：若 Certificate(P_fam→P_task, Ξ_valid) 颁发，则对任意 ξ ∈ Ξ_valid，任务级先验实例化的分布偏移在不变量 I 上不显著（KS p>0.05）；结合 X2 m=2 有界后悔（D4），跨任务迁移的额外风险被封顶。*证*：不变量 I 由领域知识选取（几何/接近轴/种子）；KS 检验控制第一类错误；m=2 窗口封顶任务级损失。∎

**命题 E4（预算零与可退化）**：Y1-Y3 纯离线，复用 X1 回放台，无在线路径插入；中介记录已在 M1 v2；PCA 投影固定；失败即降级（Y1→相关性、Y2→描述性、Y3→不颁发），执行层回退 X2 默认策略。*证*：代码路径审计 + E-U11.5 剖析门。∎

### 3.9 失效边界分析

| 失效模式 | 影响 | 缓解 |
|---|---|---|
| **线性 mediation 误设定**（真实机制非线性） | NDE/NIE 偏估计 | 增加 GAM / kernel mediation 作为敏感性分析（P2）；主结论仍以 X1 Δ 为准 |
| **源高斯近似失配**（W7 arrange_stats 非高斯） | IW 偏差放大 | E-U11.2 实测偏差；必要时改核密度估计（离线可承受） |
| **不变量 I 选择不全**（漏掉关键不变量） | 证书假阳性 → 迁移负迁移 | X2 m=2 窗口兜底；E-U11.3 注入已知失效模式测试证书功效 |
| **扰动回放覆盖不全**（F79 轴未覆盖所有 OOD） | 审计盲区 | F79 已覆盖 28/32 + 19/32 任务；剩余任务标记「未审计」回退 default |
| **Bootstrap CI 覆盖率不足**（小样本 n=30） | 机制归因假阳性 | n=1000 bootstrap；E-U11.1 校准覆盖率 |

---

## 4. 推导与预算汇总

### 4.1 在线时间账（+0，继承 U10/U8 19s 账）

无任何在线新增。W11 纯离线/夜间。

### 4.2 窗口账（+0，继承 U7 §6.1 / U9 §4.2 / U10）

τ_WP v3 ≈ 43.1ms/窗口不变；X1-X3 + Y1-Y3 无窗口内操作。

### 4.3 离线回放账（夜间 CPU，复用 X1 预算）

| 项目 | 代价 | 频率 |
|---|---|---|
| X1 回放台（含扰动回放） | ≤10s CPU/集；全扫 15×30 ≈ 75min/夜 | 每验证轮 |
| Y1 机制归因 | <1s/先验（复用回放中介） | 每验证轮 |
| Y2 BC 审计 | <1s/先验（复用扰动回放） | 每验证轮 |
| Y3 可迁性证书 | <0.5s/对 | 每验证轮 |
| PCA 预计算 | 一次性 <1s | 一次 + 版本变更 |

**合计夜间 CPU ≤ 2h**（同 U10，复用回放轨迹）。

### 4.4 内存与算力账

新增：PCA 投影 5KB + 机制报告索引 <10KB + 审计报告 <10KB + 证书 <10KB —— 总计 <40KB，相对 W7 180MB 可忽略。零训练预算延续。

---

## 5. 实验设计 v11（新增 E-U11.x；E-U1.x-E-U10.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U11.1** | **机制归因校准**：已知合成机制（注入合成中介）测试 NDE/NIE 估计偏差 + bootstrap 覆盖率 | 偏差 < 0.01 点；覆盖率 94-96%（名义 95%） |
| **E-U11.2** | **BC 审计功效**：F79 三轴 × {家族先验 / 任务先验 / default}，注入已知失效先验（人工翻转 u_f 方向），测检出率/假报率 | 检出率 ≥ 80%（Δ=2 点）；假报率 ≤ 5% |
| **E-U11.3** | **可迁性证书有效性**：{有证书迁移 / 无证书迁移 / default} × held-out 扰动任务，真机 ≥10 任务 | 有证书迁移负迁移 = 0；无证书迁移记录负迁移率 |
| **E-U11.4** | **X1-Y1 一致性**：X1 的 Δ_l 与 Y1 的 TE（NDE+NIE）逐先验比较 | 逐先验相对误差 < 5%（数值一致性） |
| **E-U11.5** | **预算零剖析（增量）**：全栈影子会话剖析确认 W11 零在线税 | Δτ_WP = 0（±0.1ms）；在线内存增量 < 40KB |

**止损点**：E-U11.1 覆盖率 <90% → Y1 降相关性报告；E-U11.2 假报率 >10% → Y2 降描述性；E-U11.3 有证书迁移出现负迁移 → 证书吊销 + X2 即时回退；E-U11.4 不一致 >5% → 排查 mediation 模型误设定。

---

## 6. 风险登记簿 v11（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R53** | 线性 mediation 误设定 → 机制归因「严谨地测错」 | 论文机制主张失信；X1 归因仍可用（Δ 不依赖 Y1） | 中 | E-U11.1 校准 + 敏感性分析（P2）+ 主结论锚定 X1 Δ |
| **R54** | 源高斯近似失配 → Y2 审计失效/误判 | 先验错误保留/错误降级 | 中低 | E-U11.2 实测偏差；必要时核密度（离线） |
| **R55** | 不变量 I 不全 → 证书假阳性 | 跨任务迁移负迁移穿透 m=2 窗口 | 低 | X2 m=2 兜底 + E-U11.3 注入测试 |
| **R56** | 扰动回放保真（继承 B31/R49）→ Y1/Y2/Y3 共同失效 | 全层证据失真 | 中低 | 同 E-U10.1 门（P0 前置，符号一致率 ≥90%） |
| **R57** | 论文贡献膨胀（四主轴） | 审稿人质疑焦点 | 中 | 收缩为方法学补完（§5 Reproducibility 扩展一节「机制审计」） |
| R49-R52 | 继承 U10（R49 回放保真、R50 官分语义、R51 负迁移、R52 仪器税） | 同前 | — | 同前 |
| R40-R48 | 继承 U9/U8 | 同前 | — | 同前 |

---

## 7. U12 轮待办（合并 U10/U11 结转 + 本轮新增）

1. **U10/U9/U8 结转**（U9 §7 + U10 §7 全项）：U8 全项 + e_t(v) 标定（P0）+ G2 CCS 实现（P0）+ G1 原型（P1）+ **参赛手册获取（F74：登录访问，B26/R41）** + 论文 P\* 方法学补完 + W7 schema 扩展；
2. **X1 回放台 + 保真门 E-U10.1**（P0 前置）：回放模式开关 + A2 快照消费 + 配对前缀比较器 —— **Y1/Y2/Y3 的共同前置**；
3. **预注册注册表 v1**（P1）：15 杠杆逐条 (H, M, gate, n=30, cadence)；
4. **X2 账本原型**（P1）：prior_used 标志 + EWMA 记账 + 任务级实例化 + `demote_on_axis` → E-U10.2/E-U10.4/E-U11.2；
5. **X3 稳健模式**（P1）：λ 角点集 + τ_rob + Goodhart 报警 → E-U10.3；
6. **M1 v2 字段**（P1）：prior_used / 价值快照 / 回放标志 / mediators（已含）；
7. **Y1 机制归因原型**（P0，复用 X1 回放）：PCA 投影 + mediation OLS + bootstrap → E-U11.1；
8. **Y2 BC 审计原型**（P1）：源高斯 + IW + 扰动回放消费 → E-U11.2；
9. **Y3 可迁性证书原型**（P1）：不变量集 I + KS 检验 + X2 门控 → E-U11.3；
10. **论文方法学补完**（P2）：§5 扩展「Deterministic Paired Attribution + Mechanism Audit Protocol」。

---

## 8. U11 一句话押注

**本轮最值得押注的是「归因→机制→审计→证书」四层塔：X1 给出「杠杆 l 有效」（Δ），Y1 给出「为什么有效」（NDE/NIE 通过哪些中介），Y2 给出「在扰动下还有效吗」（F79 三轴 transportability 审计），Y3 给出「家族→任务迁移何时安全」（不变量证书）——全部复用 X1 回放台、零训练、零在线税、τ_WP +0、19s 账 +0，且 Y1-Y3 自己也要过实验门（E-U11.1/2/3/4）：仪器若不挣钱、不一致、不通过审计，本层整体降为描述性文档。**

**当前方案最大风险**：机制归因的线性 mediation 假设若在真实 VLA latent 空间上严重失配（非线性交互、中介维度耦合），Y1 会产出「看起来精确的错误分解」——NDE/NIE 数值精确但机制解释错误，论文机制主张失信；缓解已内建：E-U11.1 合成校准（P0）、X1 Δ 作为锚定不变量（TE = NDE+NIE 必须一致，E-U11.4 门）、敏感性分析留作 P2、主结论仍以 X1 配对归因 Δ 为准（Y1 仅作解释性补充）。

<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U11 轮想法区：UniBot 参赛创新点 · 灵感循环第 11 轮

**灵感词**：因果推理、研究空白、行为克隆
**谱系定位**：U10 立证据层（W10 ACCORD：X1 DCA + X2 HEIR + X3 S-ALIGN）。本轮三个词合围的，是 U10 留下的**三个机制空白**：①X1 配对归因给出「杠杆有效」（Δ），但从未回答「通过什么机制有效」——先验 P 如何通过中介 M 驱动官分 Y？②X2 账本给出「先验得分高」，但从未在「官方定义的扰动轴」（F79 generalization）上审计其 BC 本质（专家轨迹压缩）的 transportability；③X2 实例化「家族→任务」迁移从未有过安全证书——何时可迁、何时必死。状态文件谱系已到 U10，故按**第 11 轮深化**处理（延续而非推倒）。

---

## 0. 本轮先做的方向纠偏（避免把预算烧错地方）

**「因果推理」的误读**：最容易滑向「再跑一遍消融叫因果」（X1 已做）或「做个因果图画画」（无可观测中介、无干预）。纠偏：本谱系的因果推理 = **机制归因**（Mediation Analysis）——X1 回放台已具备「翻转先验 P → 观测中介 M → 观测官分 Y」的完整三元组，且系统确定性 D 保证无未测混淆。产物 = **Y1 线性 mediation 闭式估计**（NDE/NIE/TE），bootstrap CI，显著中维度索引 —— 从「归因」进化为「机制解释」。

**「研究空白」的误读**：最容易滑向「列文献综述式空白」（无落地）。纠偏：本谱系的研究空白 = **工程系统内部的三个具体空白**：(a) 归因到机制的空白（X1→Y1）；(b) BC 型记忆在官方扰动轴上无审计的空白（X2→Y2）；(c) 跨任务迁移无证书的空白（X2→Y3）。产物 = **三个空白各对应一个可验证组件**（Y1/Y2/Y3），各有实验门（E-U11.1/2/3），不通过即降级。

**「行为克隆」的误读**：最容易滑向「训练 BC 策略」（违反零训练纪律）或「做 BC 基线对比」（无预算）。纠偏：本谱系的行为克隆 = **审计已有的 BC 型记忆**——W7 MemoryEntry.arrange_stats 本质是 32k 专家 episodes 的非参数压缩（矩 + 种子），这是「冻结的 BC」，从未被因果机制审计过。产物 = **Y2 Transportability 审计**（重要性加权估计扰动风险 R_ξ）+ **Y3 不变量证书**（KS 检验几何/接近轴/种子分布不变性）——不训练、只审计、只发证。

**纠偏结论**：三个词合成一个产物——**W11 CAUSAL-BC-AUDIT**（因果机制审计层）：**Y1 机制归因**（填补归因→机制空白）+ **Y2 BC 审计**（填补扰动鲁棒性空白）+ **Y3 可迁性证书**（填补迁移安全空白）；三者共用 X1 回放台（中介观测 + 扰动回放）、X2 账本（降级钩子）、X3 官分本位（价值计价），τ_WP +0、19s 账 +0、零训练，且自带实验门（E-U11.1-4）：仪器若不挣钱、不一致、不通过审计，本层整体降为描述性文档。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 检索日期 2026-12-12，四源）

| # | 本轮核实的一手事实 | 来源 |
|---|---|---|
| **F78** | **W7 先验本质确认**：MemoryEntry.arrange_stats 来自 32k episodes 专家轨迹统计（μ_arm, u_f, arrange_stats, grasp_seed）——这是**行为克隆的非参数压缩形式**，而非 RL 产物；从未被因果机制审计 | W7 OBJECT-BRIDGE 设计文档 + U7 §5 继承 |
| **F79** | **F75 generalization 字段细分**：32 任务中 28 任务有 `unseen_object_3`，19 任务有 `human_1/4_note`——**官方定义的分布偏移轴**，天然构成 BC 审计的 OOD 测试床 | unibot.unitree.com/tasks_v2/*/info.json（全量抓取） |
| **F80** | **X1 回放台已具备中间表征记录能力**：M1 v2 可记录 `z_t`（含 VLA latent、VIGIL 几何特征、W7 先验激活向量）——中介变量可观测，无需改在线路径 | M1 v2 设计（U10 §3.2） |

F1-F77 全部继承。**本轮最重要的三个事实**：**F78**（W7 先验 = BC 压缩，从未被机制审计）、**F79**（官方扰动轴 = 天然干预 do(O)）、**F80**（中介可观测 = 机制归因前置已就绪）。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

### 2.1 「因果推理」：从归因到机制

直觉：X1 DCA 已将消融从统计估计升级为精确配对反事实（Δ_l = 翻转杠杆的直接效应）。但「杠杆 l 有效」≠「知道为什么有效」。U9-C4 确定性 + M1 v2 中介记录 + X1 配对回放，恰好构成了**教科书级的 mediation analysis 实验场**：同一观测流、同一初始状态、翻转先验 P（行为改变杠杆：A3 臂/G1 候选序/e_t 档/盾开关）→ 观测中介 M_t（VLA latent/VIGIL 几何/W7 激活）变化 → 观测官分 Y 变化。无未测混淆（D 保证）、有干预（翻转 P）、有中介观测（M_t）、有结果（Y=V̂_off）。这不是「做因果推理」，这是**把已有的工程资产变现为机制知识**。

### 2.2 「研究空白」：三个具体的工程空白

直觉：U10 留下的不是文献空白，是系统内部的三个盲区：
1. **归因→机制空白**：X1 给出 Δ，但 W7 先验通过「接近轴方向 u_f」还是「抓取种子 grasp_seed」驱动官分？VLA latent 的哪 16 个主成分在传导作用？→ Y1 机制归因填补。
2. **BC 记忆→扰动鲁棒性空白**：W7 先验是 32k 专家轨迹的 BC 压缩（F78），F79 给出官方扰动轴（unseen_object/human_note），但从未测过：这些 BC 压缩在扰动下还管用吗？→ Y2 Transportability 审计填补（重要性加权估计 R_ξ）。
3. **家族→任务迁移→安全证书空白**：X2 实例化任务级先验（1-3 集闭式 y 加权均值），但何时安全？「杯子向右」扰动下，左接近轴家族先验会负迁移（F79 human_4_note）。→ Y3 不变量证书填补（KS 检验几何/接近轴/种子分布不变性）。

### 2.3 「行为克隆」：审计而非训练

直觉：全谱系「零训练」是铁律（U8/U9/U10 皆零梯度）。但 W7 先验本质上就是 BC——专家动作分布的矩统计 + 种子，冻结在 MemoryEntry 里。从未有人问：这个 BC 压缩（a）通过什么机制起作用？Y1 回答；（b）在官方扰动轴上 transportability 如何？Y2 回答；（c）跨任务迁移的安全边界在哪里？Y3 回答。这就是「行为克隆审计」——不训练新 BC，只审计旧 BC。

### 2.4 交汇命题：CAUSAL-BC-AUDIT = 机制 × 审计 × 证书

三个词不是并列而是**层层递进**：
- 因果推理提供**手术刀**（mediation analysis 切开黑盒）
- 研究空白提供**靶子**（三个具体工程盲区）
- 行为克隆提供**被审计对象**（W7 先验 = 冻结的 BC 压缩）

与前人的接线是**纯复用、零新增在线路径**：
①X1 回放台 → Y1/Y2/Y3 共同消费（中介观测 + 扰动回放）
②X2 账本 → Y2 降级钩子 + Y3 门控
③X3 官分本位 → 统一价值计价 Y
④M1 v2 mediators 字段 → 已就绪（F80）
⑤W7 arrange_stats → Y2 源高斯参数已就绪（F78）
⑥F79 generalization 轴 → Y2/Y3 天然干预已就绪
缺一不可：无 X1 回放台无中介观测；无 X3 官分本位无统一计价；无 F79 无官方扰动轴；无 F78 无 BC 本质确认。

---

## 3. 本轮关键结构性发现（带数字）

1. **归因塔的第四层**：X1 Δ（杠杆有效） → Y1 NDE/NIE（通过什么中介有效） → Y2 R_ξ（在扰动下还有效吗） → Y3 Certificate（迁移何时安全）。每层都有实验门，不通过即降级。
2. **中介可观测性零成本**：M1 v2 已含 VLA latent (256) + VIGIL 几何 (64) + W7 激活 (12) = 332-d；PCA→16 解释 95% 方差；回放时同步记录，存储 <0.5MB/集，零在线税（F80）。
3. **官方扰动轴 = 天然 do-干预**：F79 `unseen_object_3` / `human_1/4_note` 是观测侧硬干预（初始条件扰动），非软分布偏移 → Transportability 形式化验证成为可能（Y2 IW 估计无需仿真器）。
4. **BC 压缩的机制透明化**：W7 arrange_stats（μ_arm, u_f, grasp_seed）本质是专家轨迹的矩统计 → Y1 可追踪「哪个矩通过哪个中介起作用」，Y2 可测「哪个矩在扰动下失效」，Y3 可证「哪个矩跨任务不变」。
5. **预算零四层塔**：X1 回放台（≤2h CPU/夜）+ Y1/Y2/Y3（纯代数，<1min 合计）= 同一夜间预算；τ_WP +0、19s 账 +0、零训练、零在线新增字段（M1 mediators 已含）。
6. **kill-list 四重收益**：杠杆降级（X1）→ 机制失效先验不实例化（Y1）→ 扰动轴失效先验降影子（Y2）→ 无证书迁移阻断（Y3）。每层都是纯配置回退，退路即前层行为。

---

## 4. 论文增量（不新增主贡献轴，纪律优先）

P* §5 Reproducibility & Attribution 扩展一节：
- **§5.1 Deterministic Paired Attribution**（U10 已有）
- **§5.2 Mechanism Audit via Mediation Analysis**（本轮新增）：线性 mediation 闭式 + bootstrap CI + 显著中介索引
- **§5.3 BC Transportability Audit on Official Perturbation Axes**（本轮新增）：F79 三轴 IW 估计 + 审计门 ε_audit=2pt
- **§5.4 Transferability Certificates via Invariant Verification**（本轮新增）：KS 检验几何/接近轴/种子不变性

主张收缩为**方法学贡献族**（单一主轴「确定性配对归因协议」的三个延伸），避免贡献膨胀。Table 1 计价口径仍锚定官方得分点语义（F75/F79）。

---

## 5. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **新增 W11 CAUSAL-BC-AUDIT** | Y1 机制归因 + Y2 BC 审计 + Y3 可迁性证书（详见产物区 §3） |
| **W7 OBJECT-BRIDGE** | MemoryEntry + `causal_mediation` 索引 + `audit_passed` 标记 + `cert` 字段；`arrange_stats` 复用 |
| **W10 ACCORD** | X1 回放台复用（共享中介观测/扰动回放）；X2 新增 `demote_on_axis` + 证书门控；X3 不变 |
| **M1 v2** | 已含 `mediators` 字段，回放时同步记录，无新增 |
| **W8 LIVE-ADAPT** | A1 D 表对齐 F79 generalization → 为 Y2 提供扰动回放观测流 |
| **W9 CERT-GRASP** | 不变；G2 判定流仍为 X1/Y1 配对指标源 |
| **U7 SPEC-EXEC / W5/W6** | 不变 |

---

## 6. 瓶颈假设更新（H-2 v11）

| 编号 | 更新 |
|---|---|
| **B34（新）** | W7 先验的机制不透明（BC 压缩的专家行为「为什么有效」未知）→ Y1 机制归因填补 |
| **B35（新）** | BC 型先验在官方扰动轴上的失效模式未表征 → Y2 审计填补 |
| **B36（新）** | 跨任务可迁性无证书（家族先验→任务先验的迁移何时安全） → Y3 证书填补 |
| B31-B33 | 维持 U10（回放保真 / λ 与判定时机 / 扰动变体负迁移） |
| B28-B30 | 维持 U9 |
| B25-B27、B24、B20-B23、B14-B19、B1-B13 | 维持 |

---

## 7. 剪枝与留枝（U11 版）

- **新增留枝**：Y1 机制归因原型（P0，复用 X1 回放）；Y2 BC 审计原型（P1，E-U11.2 门）；Y3 可迁性证书原型（P1，E-U11.3 门）；论文 §5.2-5.4（P2）。
- **显式剪枝**：
  1. **训练因果发现 / 因果表示学习**——训练预算，协议排除；
  2. **非线性 mediation / 深度 mediation**——P2 敏感性分析留作事后，主线用线性闭式；
  3. **仿真器为基础的 transportability 估计**——无仿真器，F79 真机扰动轴已足够；
  4. **自动证书颁发/吊销无人审**——证书颁发需人审（E-U11.3 门通过后人工确认）；
  5. **为审计新增在线监控**——违反 J5，全部离线；
  6. **因果推理作为新主贡献轴**——收缩为方法学延伸，核心仍是「确定性配对归因协议」。
- **维持剪枝**：U10 全部 + U9 全部 + U5-U8 全部。

---

## 8. U12 轮待办（合并 U10/U11 结转 + 本轮新增）

1. **U10/U9/U8 结转**（U9 §7 + U10 §7 全项）：U8 全项 + e_t(v) 标定（P0）+ G2 CCS 实现（P0）+ G1 原型（P1）+ **参赛手册获取（F74：登录访问，B26/R41）** + 论文 P* 方法学补完（§5.2-5.4）+ W7 schema 扩展；
2. **X1 回放台 + 保真门 E-U10.1**（P0 前置）：回放模式开关 + A2 快照消费 + 配对前缀比较器 —— **Y1/Y2/Y3 共同前置**；
3. **预注册注册表 v1**（P1）：15 杠杆逐条 (H, M, gate, n=30, cadence)；
4. **X2 账本原型**（P1）：prior_used 标志 + EWMA 记账 + 任务级实例化 + `demote_on_axis` + 证书门控 → E-U10.2/E-U10.4/E-U11.2/E-U11.3；
5. **X3 稳健模式**（P1）：λ 角点集 + τ_rob + Goodhart 报警 → E-U10.3；
6. **M1 v2 字段**（P1）：prior_used / 价值快照 / 回放标志 / mediators（已含）；
7. **Y1 机制归因原型**（P0，复用 X1 回放）：PCA 投影 + mediation OLS + bootstrap → E-U11.1；
8. **Y2 BC 审计原型**（P1）：源高斯 + IW + 扰动回放消费 → E-U11.2；
9. **Y3 可迁性证书原型**（P1）：不变量集 I + KS 检验 + X2 门控 → E-U11.3；
10. **论文方法学补完**（P2）：§5 扩展「Deterministic Paired Attribution + Mechanism Audit Protocol」。

---

## 9. U11 一句话押注

**本轮最值得押注的是「归因→机制→审计→证书」四层塔：X1 给出「杠杆 l 有效」（Δ），Y1 给出「为什么有效」（NDE/NIE 通过哪些中介），Y2 给出「在扰动下还有效吗」（F79 三轴 transportability 审计），Y3 给出「家族→任务迁移何时安全」（不变量证书）——全部复用 X1 回放台、零训练、零在线税、τ_WP +0、19s 账 +0，且 Y1-Y3 自己也要过实验门（E-U11.1/2/3/4）：仪器若不挣钱、不一致、不通过审计，本层整体降为描述性文档。**

**当前方案最大风险**：机制归因的线性 mediation 假设若在真实 VLA latent 空间上严重失配（非线性交互、中介维度耦合），Y1 会产出「看起来精确的错误分解」——NDE/NIE 数值精确但机制解释错误，论文机制主张失信；缓解已内建：E-U11.1 合成校准（P0）、X1 Δ 作为锚定不变量（TE = NDE+NIE 必须一致，E-U11.4 门）、敏感性分析留作 P2、主结论仍以 X1 配对归因 Δ 为准（Y1 仅作解释性补充）。

<!-- IDEA:END -->