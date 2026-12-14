# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区\",\"产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- IDEA:START -->
# 想法区 · U20（灵感词：持续学习 / LoRA / 跨物体泛化）

> 灵感驱动研究循环 · 第 1 轮（2026-12-14）
>
> **直觉驱动**：想象一位老裁缝：他不为每件新衣服重学手艺，而是掌握一套基本手法；遇到新布料，只在手法上做小幅调整——调整量天然很小（低秩的），且他记得每种布料的脾气（可检索、会过期的记忆库）。机器人操纵系统恰恰相反：每来一个新物体，要么小时级全量微调，要么硬套旧策略而失败。我们的痛点是：**新物体适应慢、旧技能灾难性遗忘、跨物体泛化无结构性先验**。
>
> **核心洞察**：物体千变万化，但「会抓马克杯 A」到「会抓马克杯 B」的参数变化是低维的——技能增量天然低秩。LoRA 的低秩结构正是「技能增量」的载体：把每个物体上学到的调整存成低秩增量 $\delta_k$，用属性检索并凸组合它们，就能用「组合旧技能」代替「重新学习」。持续学习因此不再是「一个大脑不断改写自己」，而是「一座技能库不断生长、合并、淘汰」。

---

**问题归纳**：
1. **适应慢**：新物体首试成功率低；逐物体全量微调成本小时级
2. **遗忘重**：顺序微调导致灾难性遗忘，旧物体技能静默退化
3. **泛化散**：跨物体泛化靠数据增强硬堆，无「技能可组合」的结构先验
4. **库会乱**：技能库无限增长后检索失准、冗余增量互相干扰——U19「记忆误导」风险的参数化版本

**解法构想**：
- **LoRA 元素**：冻结底座 → 低秩技能增量 → 凸组合 → 秩预算按需分配
- **持续学习元素**：Fisher 门控增训 → 回放缓冲抗遗忘 → 周期性 SVD 合并蒸馏 → 技能库生命周期管理
- **跨物体泛化元素**：属性嵌入 → 凸包检索 → 泛化界 → OOD 门控安全回退
- **对 U19 的继承**：时效记忆机制整体升级为「技能库管理」——记忆条目的内容从「轨迹 + 几何约束」升级为「参数增量 + 回放示范」，衰减规则 $\omega_k$ 原样保留；U19 净证书半径中的「记忆误差项」升级为「组合误差项」

---

**形式化定义**：

定义 1（低秩技能增量）：底座策略 $\pi_0(\cdot;\theta_0)$ 全程冻结。技能 $k$ 表为一组低秩增量 $\delta_k = \{(B_k^{(l)} A_k^{(l)})\}_l$，其中 $B_k^{(l)} \in \mathbb{R}^{d_l \times r}$，$A_k^{(l)} \in \mathbb{R}^{r \times k_l}$，秩 $r \ll \min(d_l, k_l)$，执行时 $W_l \leftarrow W_l + B_k^{(l)} A_k^{(l)}$。

定义 2（技能条目，U19 定义 3 的升级）：$m_k = (\phi_k, \delta_k, \mathcal{E}_k, \omega_k, \gamma_k)$：$\phi_k$ 为物体属性嵌入（形状/材质/质量/摩擦），$\delta_k$ 为技能增量（原轨迹槽位），$\mathcal{E}_k$ 为回放示范集，$\omega_k$ 为信任分（沿用 U19 衰减 $\omega_k(t)=\omega_k^0 e^{-\lambda(t-t_k)}$ 与成败增减规则），$\gamma_k$ 为时效因子。

定义 3（凸组合策略）：对查询属性 $\phi^*$，检索 top-K 技能并组合
$$\delta^* = \sum_{j=1}^K \alpha_j \delta_j,\quad \alpha = \mathrm{softmax}(\langle \phi^*, \phi_j \rangle / \tau_{ret}),\quad \text{s.t. } \|\delta^*\|_F \le \rho_{max}$$
其中 $\rho_{max}$ 为组合风险预算（U19 $r_{net}$ 思想的参数空间对应物）。

定义 4（持续学习目标）：面对新物体 $o_T$，仅在增量空间求解
$$\min_{\delta_{new}}\; L_{new}(\delta_{new}) + \lambda_{rep}\, \mathbb{E}_{o \sim \mathcal{E}_{old}} \big\| \pi(\cdot;o;\mathrm{compose}(\delta_{new})) - \pi(\cdot;o;\text{snapshot}) \big\|^2 + \lambda_{reg}\|\delta_{new}\|_F^2$$
底座与已入库技能冻结；回放集 $\mathcal{E}_{old}$ 为各技能示范的分层采样。

定义 5（泛化界，命题式陈述）：设 $\pi$ 对组合权重扰动 $\Delta\alpha$ 的 Lipschitz 常数为 $L_\pi$，$\phi^*$ 落在已见属性 $\{\phi_j\}$ 的凸包内，且每个 $\delta_j$ 相对其邻域「理想增量」$\delta_j^*$ 的适配误差 $\le \epsilon_{fit}$，则组合策略相对最优适配策略的次优性
$$\mathrm{subopt} \;\le\; L_\pi \cdot \mathrm{diam}\big(\mathrm{conv}\{\phi_j\}\big) \cdot \max_j \epsilon_{fit} + O(\epsilon_{fit})$$
它把「库覆盖度（凸包直径）」与「单技能质量（$\epsilon_{fit}$）」统一成一个可优化的泛化权衡。

**算法框架**：
1. 遇新物体 $o^*$ → 属性嵌入 $\phi^*$
2. 技能库检索 top-K → 组合权重 $\alpha$ → 候选 $\delta^*$
3. OOD 门控：凸包距离 $d_{hull}(\phi^*) > \tau_{ood}$ 或 $\|\delta^*\|_F > \rho_{max}$ → 回退底座 + 保守抓取
4. 组合执行首试；成功 → 信任分 $\omega^+$，入库（新条目或并入最近技能）
5. 失败 → 收集少量交互，对失败梯度做 top-r SVD 确定新增量的秩方向，求解定义 4
6. 入库：新技能 $m_{new}$；周期性合并：冗余增量 randomized-SVD 蒸馏，库规模 $O(\log)$ 增长
7. 闭环：检索函数 $g$ 与技能库共同演化，回放集滚动更新

---

**风险**：检索权重失准导致「错误技能组合」在新物体上产生自信但错误的动作——比单技能失败更隐蔽，且组合 OOD 难以在执行前检出。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v20 · LORA-CONTINUAL-ARCH (创新点清单 v1)

## 0. 算法总览：SkillBank-LoRA 技能库式持续学习架构

**核心思想**：U19 把记忆内容定义为「轨迹 + 几何约束」；U20 把记忆内容升级为**低秩参数增量**。系统从「一个会遗忘的策略」变为「一个冻结的通用底座 + 一座持续生长、可合并、带信任分的技能库」。新物体 = 检索 + 凸组合 +（必要时）秩方向受控的少样本增量训练。

```
新物体 → 属性嵌入 → 技能库检索(凸组合) → OOD门控 → 组合策略执行
             ↑           ↓ 成功/失败        ↓ 失败
       周期性SVD合并   信任分ω更新   Fisher门控少样本适配(回放抗遗忘)
             ↑                ↓
        冗余技能蒸馏 ←──── 新技能入库
```

**主循环伪代码**：

```python
def lifelong_loop(o_new):
    phi = f_attr(o_new)                      # 属性嵌入
    cands = SB_Retrieve(phi)                 # I46: top-K + 凸包距离
    if rho_net(cands) > tau_rho:             # I50: OOD 门控
        return fallback(pi0, o_new)          # 底座 + 保守抓取
    delta = SB_Compose(cands)                # I47: 凸组合 + 预算校验
    outcome = execute(pi0 + delta)
    if outcome.success:
        SB_UpdateTrust(cands, +alpha); SB_Ingest(phi, delta)   # 轻量入库
    else:
        delta_new = SB_Adapt(o_new, phi)     # I48: 梯度SVD定秩 + 回放训练
        if validate(delta_new): SB_Ingest(phi, delta_new, rank=r)
        else: mark_out_of_library(o_new)
    if n_objects % 50 == 0:
        SB_Consolidate()                     # I49: 冗余合并蒸馏 + 淘汰
```

## 1. I46 SB-Retrieve 属性条件技能检索器 ★ 新增

**动机**：跨物体泛化的第一性问题是「新物体最像谁」。属性嵌入比任务 ID 更细粒度，可支撑插值而非仅查表。

**形式化**：
- 属性嵌入 $\phi = f_{attr}(o) \in \mathbb{R}^{d_a}$（形状点云特征 ⊕ 材质/质量/摩擦标量 → MLP 编码）
- 相似度 $s(\phi^*, \phi_j) = \cos(\phi^*, \phi_j) \cdot \omega_j$（信任分加权，沿用 U19 相似度结构）
- 组合权重 $\alpha_j = \mathrm{softmax}_j(s_j / \tau_{ret})$，top-K 截断（$K \le 4$）
- 凸包距离 $d_{hull}(\phi^*) = \min_{\lambda \in \Delta_{K}} \|\phi^* - \sum_j \lambda_j \phi_j\|_2$（top-K 邻域内投影求解）

**算法步骤**：
1. 编码 $\phi^*$；ANN 检索 top-K' = 16 候选
2. 信任分过滤：$\omega_j > \tau_{active}$（继承 U19 φ_MEM_AGE）
3. K' → K 重排 + softmax 得 $\alpha$；计算 $d_{hull}$
4. 输出 $(\delta_j, \alpha_j)_{j \le K}$ 与 $d_{hull}$ 给门控

**复杂度**：$O(\log|\mathcal{B}| + K d_a)$，< 1ms。

## 2. I47 SB-Compose 低秩技能组合器 ★ 新增

**动机**：单技能检索是「查表」，组合才能插值泛化。风险是组合后的增量可能离开训练分布，需 Frobenius 预算硬约束。

**形式化**：
- 组合增量 $\delta^* = \sum_{j \le K} \alpha_j B_j A_j$（逐层独立组合）
- 等价低秩形式：$\delta^* = B^* A^*$，$B^* = [B_1, \dots, B_K] \in \mathbb{R}^{d \times Kr}$，$A^* = [\alpha_1 A_1; \dots; \alpha_K A_K] \in \mathbb{R}^{Kr \times k}$——组合后秩 $\le Kr$，可一次性合并，**无额外推理开销**
- 预算约束：若 $\|\delta^*\|_F > \rho_{max}$，按 $\alpha$ 等比缩放（保凸性）直至达标

**算法步骤**：
1. 拼接 $\{B_j, A_j\}$ → $(B^*, A^*)$，前向 $\pi(\cdot; \theta_0 + B^*A^*)$
2. 预算校验与缩放；记录 $\|\delta^*\|_F$ 供监控
3. 执行；成败信号回传 I50 / I48

**复杂度**：前向附加 $O(rK(d+k))$ 每层；$r=8, K=4, d=k=4096$ 时每层约 0.5M FLOPs 量级，端到端 < 5ms。

## 3. I48 SB-Adapt Fisher 门控少样本适配器 ★ 新增

**动机**：首试失败后需要适配，但全量微调慢且遗忘；且适配方向若随意，会破坏已组合技能的可复用性。

**形式化**：
- 失败梯度聚合 $G = \sum_{i \in \text{fail}} \nabla_{\theta} L_i$，对 $G$ 做 top-$r$ SVD得主方向 $U_r, V_r$
- 新技能初始化 $B_{new} = U_r c_B$，$A_{new} = c_A V_r^\top$（秩方向 = 失败模式主子空间，近似正交于旧技能方向，减少干扰）
- 目标即想法区定义 4：任务损失 + 回放一致性 + Frobenius 正则；早停于信任域 $\|\delta_{new}\|_F \le \rho_{max}/2$

**算法步骤**：
1. 少量交互（$n \le 20$ episodes）收集失败/成功对比数据
2. 梯度 SVD → 初始化秩方向；训练 $\delta_{new}$（回放集 $\mathcal{E}_{old}$ 分层采样）
3. 验证：新物体成功率 + 旧技能抽查（回放代理指标）
4. 通过 → 入库；未通过 → 降秩重试一次，再失败 → 标记「库外物体」上报采集

**复杂度**：SVD $O(dkr)$（随机化），训练 $O(n \cdot r(d+k))$，分钟级完成（对比全量微调小时级）。

## 4. I49 SB-Consolidate 周期性技能合并蒸馏器 ★ 新增

**动机**：库无限增长 → 检索歧义、冗余增量互相干扰。裁缝也要定期整理针线包。

**形式化**：
- 冗余度 $\mathrm{red}(i,j) = \cos(\mathrm{vec}(\delta_i), \mathrm{vec}(\delta_j)) \cdot \cos(\phi_i, \phi_j)$，$> \tau_{merge}$ 视为冗余对
- 合并：对冗余簇 $\mathcal{C}$ 求 $\delta_{merged} = \mathrm{SVD}_{top\text{-}r}\big(\sum_{i \in \mathcal{C}} \alpha_i \delta_i\big)$，再以 $\mathcal{E}_{\mathcal{C}}$ 蒸馏 $L_{distill} = \|\pi(\cdot; \theta_0 + \delta_{merged}) - \pi(\cdot; \theta_0 + \sum_i \alpha_i \delta_i)\|^2$
- 库规模控制：每轮合并使 $|\mathcal{B}|$ 净增减半阈值化，长期 $O(\log(\text{物体数}))$

**算法步骤**：
1. 每 50 个新物体触发一次（离线）
2. 冗余聚类 → 簇内合并 + 蒸馏；合并后技能 $\omega$ 取簇内 max
3. 回归抽查：被合并技能的回放集成功率下降不得 > 2%，否则回滚
4. 低信任（$\omega < \tau_{expire}$，继承 U19 淘汰规则）技能移入冷档

**复杂度**：$O(|\mathcal{B}|^2 \cdot d)$ 相似度 + 每簇一次随机化 SVD；离线执行。

## 5. I50 SB-Guard OOD 门控与组合风险监控器 ★ 新增

**动机**：U19 用 $r_{net}$ 统一「几何+延迟+记忆」误差；U20 的参数空间对应物是「组合风险」，统一三种失效源：检索错、组合出界、库覆盖不足。

**形式化**：
$$\rho_{net} = \underbrace{(1 - \max_j s_j)}_{\text{检索不确定性}} + \underbrace{d_{hull}(\phi^*)}_{\text{库覆盖缺口}} + \underbrace{\|\delta^*\|_F / \rho_{max}}_{\text{组合幅度}}$$
- 门控：$\rho_{net} > \tau_{rho}$ → 回退底座 + 保守抓取（宁可不抓，不可错抓）
- 证书化：执行前记录 $\rho_{net}$ 三项分解，失败后用于归因

**算法步骤**：
1. 汇集 I46 的 $(s_j, d_{hull})$ 与 I47 的 $\|\delta^*\|_F$
2. 计算 $\rho_{net}$，门控判定；回退路径预定义
3. 失败事件按三项归因，写回技能库统计（指导秩预算与采集重点）

**复杂度**：$O(1)$，< 0.1ms。

## 6. 正确性论证

**命题 1（组合稳定性）**：设 $\pi$ 对权重扰动 Lipschitz（常数 $L_\pi$），$\alpha \in \Delta^K$ 为凸组合，则
$$\|\pi(\cdot;\theta_0 + \delta^*) - \pi(\cdot;\theta_0)\| \le L_\pi \sum_j \alpha_j \|\delta_j\|_F \le L_\pi \max_j \|\delta_j\|_F$$
凸组合保证组合增量不比最大成员更「激进」——组合风险有界，这是允许组合的前提。

**命题 2（遗忘界）**：按定义 4 训练后，对任意旧物体 $o \sim \mathcal{E}_{old}$，
$$\big|\pi_{new}(o) - \pi_{old}(o)\big| \le L_\pi \big(\|\delta_{new}\|_F + \lambda_{rep}\text{-回放残差}\big)$$
遗忘被「新增量范数 + 回放一致性残差」双因子控制；底座冻结使遗忘不触及底座能力。（假设：旧技能间交互仅通过底座激活；该假设近似成立时此界为经验有效界。）

**命题 3（泛化界）**：即想法区定义 5。它说明改进跨物体泛化有且仅有两条路——缩小库凸包缺口（$d_{hull}$，靠采集多样物体）或压低单技能拟合误差（$\epsilon_{fit}$，靠秩预算与训练质量）；I50 的三项归因正是对该命题的可操作化。

**已知假设与局限**：(a) 属性嵌入需保距（相似物体 ↔ 相近嵌入），否则检索失真；(b) 命题 1-2 的 $L_\pi$ 为经验估计；(c) 回放集是旧分布的有偏样本，长期漂移（传感器/环境变化）需 U19 式时效衰减兜底。

## 7. 复杂度汇总

| 环节 | 复杂度 | 预算 |
|---|---|---|
| I46 检索 | $O(\log\|\mathcal{B}\| + Kd_a)$ | < 1ms |
| I47 组合+前向 | $O(rK(d+k))$ 每层 | < 5ms |
| I48 适配 | $O(dkr) + O(n \cdot r(d+k))$ | 分钟级，异步 |
| I49 合并 | $O(\|\mathcal{B}\|^2 d)$ | 离线，每 50 物体 |
| I50 门控 | $O(1)$ | < 0.1ms |

## 8. 规格契约（继承 U19，改写 2 条 + 新增 3 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_COMPOSE | $\square(\mathrm{execute}(\delta^*) \rightarrow \alpha \in \Delta^K \wedge \|\delta^*\|_F \le \rho_{max})$ | 组合必须凸且在风险预算内 |
| φ_TRUST | $\square(\mathrm{compose}(m_k) \rightarrow \omega_k(t) > \tau_{active})$ | U19 φ_MEM_AGE 升级：只有活跃技能可被组合 |
| φ_FORGET | $\square(\text{after } t_T:\ \sup_{o \in \mathcal{E}_{old}} \|\pi_{new}(o) - \pi_{old}(o)\| \le \epsilon_{forget})$ | 旧技能退化上界 |
| φ_OOD | $\square(d_{hull}(\phi^*) > \tau_{ood} \rightarrow \mathrm{fallback}(\pi_0))$ | 覆盖缺口必须回退，禁止强行组合 |
| φ_GUARD | 继承 U18/U19 总体安全门 | 执行层安全不变 |

## 9. 实验设计 E-U20

| 门 | 指标 | 阈值 |
|---|---|---|
| E54 | 新物体首试成功率（纯组合，零样本） | ≥ 60% |
| E55 | 20 episodes 适配后成功率 | ≥ 85% |
| E56 | 100 个新物体后旧技能保持率（回放代理） | ≥ 95% |
| E57 | 组合 vs 单技能 vs 全量微调：成功率/成本帕累托 | 组合占优 |
| E58 | OOD 门控检出率 / 误回退率 | 检出 ≥ 90% / 误退 ≤ 5% |
| E59 | I49 合并后技能回归降幅 | ≤ 2% |
| E60 | 库规模 1000 物体时检索 p99 | ≤ 3ms |
| E61 | 端到端推理延迟增量（vs 底座） | ≤ 10ms |

## 10. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R99 组合 OOD | 自信但错误的动作，难检出 | 中-高 | φ_OOD 门控 + $\rho_{net}$ 归因 |
| R100 检索坍缩 | 查询总命中同一技能，多样性丧失 | 中 | 信任加权 + top-K 多样性重排 |
| R101 回放偏差 | 回放集不代表旧分布，遗忘界失真 | 中 | 分层采样 + 时效衰减 + 周期性真机抽查 |
| R102 秩失配 | 秩太小欠拟合 / 太大放大遗忘 | 中 | 失败梯度 SVD 定秩 + 秩预算调度 |
| R103 嵌入漂移 | 属性编码器更新后历史嵌入失配 | 低-中 | 嵌入版本化 + 离线重嵌入 |

## 11. 最值得押注

**I46–I50 SkillBank-LoRA**：把 U19 的「时效记忆」从轨迹层升级到参数层——低秩增量作记忆内容、凸组合作泛化机制、信任域 + 回放作抗遗忘护栏、SVD 合并作库治理。它给出跨物体泛化的第一条可证明权衡（定义 5 / 命题 3）：泛化误差 = 库覆盖缺口 × 单技能误差，采集与训练预算可据此显式分配。

**最大风险**：检索权重失准导致的「自信错误组合」——它绕过所有单技能层面的异常检测，只有组合层面的 $\rho_{net}$ 门控与失败归因能拦住；若 $d_{hull}$ 估计系统性偏低，门控将形同虚设。
<!-- ARTIFACT:END -->
