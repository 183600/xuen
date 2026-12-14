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
# 产物区 · PROGRESS-UNIBOT v21 · CoT-ForceSkill (创新点清单 v2)

## 0. 算法总览：LLM-CoT-ForceSkill 融合架构

**核心思想**：U21 实现「推理 + 力控 + 记忆」的融合闭环。LLM 的 Chain-of-Thought 提供深度物理推理，产生可检验的力控中间变量；机器人执行时用力控闭环纠正；实际结果写入记忆，反哺 LLM 推理链与 SkillBank-LoRA。系统从 U20 的「经验组合」升级为「推理校准 + 经验缓存」的混合范式。

```
新物体 → LLM-CoT(推理) → 力控变量 → 融合策略δ_fusion
                ↑                           ↓ 成功
            记忆缓存 ←──── 力反馈校准 ←── 执行
                ↓ 失败                    ↓ 触发U20 I48
        LLM纠偏 + 少样本微调 ←─────── 失败回放
                ↓
        周期性蒸馏：CoT → ψ_θ(轻量规则)
```

## 1. I51 LLM-CoT 推理链生成器 ★ 新增

**动机**：单纯的经验组合缺乏解释性；LLM 能生成自然语言的物理推理链，提供「接触点、力矩、摩擦系数」等可验证的中介变量。

**形式化**：
- 推理链 $R = (r_1, \dots, r_T)$ 由 LLM 输出，$r_t \in \{\texttt{ContactPlan}, \texttt{ForceSpec}, \texttt{SlipCheck}\}$：
  - $\texttt{ContactPlan} \rightarrow \hat{p} \in \mathbb{R}^3$（预测接触点）
  - $\texttt{ForceSpec} \rightarrow \hat{\tau} \in \mathbb{R}^6$（预测力矩向量）
  - $\texttt{SlipCheck} \rightarrow \hat{\mu} \in \mathbb{R}^+$（预测滑移阈值）
- 置信度 $c_t = \mathrm{LogitProb}(r_t)$，整体置信 $\mathcal{E}_{pred} = 1 - \prod_t c_t$。

**算法步骤**：
1. 构建 CoT 提示词：$\text{prompt} = \texttt{ObjDesc}(o) + \texttt{TaskGoal}(g)$；
2. 调用 LLM（如 GPT-4o）生成分步推理；
3. 解析输出得到 $\{(\hat{p}_t, \hat{\tau}_t, \hat{\mu}_t)\}$；
4. 计算 $\mathcal{E}_{pred}$，写入缓存 $\mathcal{M}_{CoT}$。

**复杂度**：LLM 调用 $O(t_{gen})$（约 0.5-1s），解析 $O(T)$。

## 2. I52 Force-Consistency 门控器 ★ 新增

**动机**：LLM 推理链的物理不确定性必须量化，否则「自信错误组合」难以被力控及时发现。

**形式化**：
$$\begin{aligned}
\mathcal{E}_{force}^{pred} &= \max_t \underbrace{\|\hat{\tau}_t - \bar{\tau}\|_2}_{\text{力矩偏离}} \cdot \omega_{\tau}^{-1} \\
\rho_{net}^{U21} &= \underbrace{d_{hull}(\phi^*)}_{\text{库缺口}} + \underbrace{\mathcal{E}_{pred}}_{\text{推理置信度}} + \underbrace{\|\delta_{fusion}\|_F / \rho_{max}}_{\text{组合比例}} + \underbrace{\mathcal{E}_{force}^{pred}}_{\text{力控预估}}
\end{aligned}$$

**阈值**：$\tau_{pred} = 0.3$，$\tau_{force} = 2.0N$，$\tau_{net}^{U21} = 1.5$。

**算法步骤**：
1. 汇集 I51 输出的 $\hat{\tau}_t$ 与 I46 的 $d_{hull}$；
2. 计算 $\rho_{net}^{U21}$；
3. 若 $\rho_{net}^{U21} > \tau_{net}^{U21}$，启动安全模式：$\gamma = 0.3$（最小化 LLM 贡献），或回退底座。

## 3. I53 Fusion-Composer 融合组合器 ★ 新增

**动机**：LLM 推理与经验增量在「物理维度」与「参数维度」之间需映射，才能实现「推理+经验」的有效融合。

**形式化**：
$$\delta_{fusion} = \gamma \cdot \sum_{j=1}^K \alpha_j B_j A_j + (1-\gamma) \cdot \Phi^{-1}(\hat{\tau})$$
其中 $\Phi: \mathbb{R}^6 \rightarrow \mathbb{R}^{d \times r}$ 将力矩向量映射到 LoRA 增量空间；$\gamma = \mathrm{sigmoid}(-\mathcal{E}_{pred} + \logit(0.5))$。

**映射函数 $\Phi^{-1}$ 的构造**：
- 预先收集 $\{(\tau_i, \delta_i)\}$ 训练对 $\Phi$：$\Phi = \mathrm{MLP}_{\theta_\Phi}(\tau)$，$\Phi^{-1} = \mathrm{MLP}_{\theta_\Phi}^{-1}$。
- 训练目标：$\min_\Phi \|\Phi(\tau) - \delta_{exp}\|^2 + \lambda \|\Phi\|_{Fro}$。

**算法步骤**：
1. 计算 $\gamma$；
2. 由 I51 的 $\hat{\tau}$ 生成 $\Phi^{-1}(\hat{\tau})$；
3. 求和得到 $\delta_{fusion}$；
4. 软约束 $\|\delta_{fusion}\|_F \le \rho_{max}$。

## 4. I54 Force-Adapter 力控适配器 ★ 继承+改进

**改进点**：在 U20 的 I48 基础上加入 LLM 推理的即时纠偏。

**形式化**：
- 失败梯度 $G = \sum \nabla L_i$ 同时考虑 LLM 推理误差 $\Delta_{LLM} = \|\tau_{actual} - \hat{\tau}\|$；
- 新技能初始化：$B_{new} = \mathrm{Proj}_\mathcal{T}(U_r \cdot \Delta_{LLM})$；
- 目标函数：
  $$\min_{\delta} L_{new}(\delta) + \lambda_{rep}\|\delta - \delta_{LLM}\|^2 + \lambda_{force}\mathcal{E}_{force}^{pred} + \lambda_{reg}\|\delta\|_F^2$$

## 5. I55 CoT-Merge 推理链蒸馏器 ★ 新增

**动机**：LLM 推理链开销大，需蒸馏为轻量化的「力控规则网络」$\psi_{\theta}$。

**形式化**：
- 知识蒸馏目标：
  $$L_{distill} = \alpha\|\psi(\phi) - \delta_{exp}\|^2 + \beta\|\psi(\phi) - \Phi^{-1}(\hat{\tau})\|^2$$
- 规则网络结构：$\psi = \mathrm{MLP}_\theta \circ f_{attr}$。

**算法步骤**：
1. 收集 $\{\phi_o, R_o, \delta_{exp}\}$ 训练集；
2. 用 I51 生成的 $\{(\hat{\tau}, \delta_{fusion})\}$ 作软标签；
3. 在 GPU 上蒸馏 $\psi_{\theta}$；
4. 部署后：<10ms 推理。

## 6. 正确性论证

**命题 4（推理-力控一致性）**：若 LLM 推理链对力矩的预测服从 $\hat{\tau} \sim \mathcal{N}(\tau^*, \sigma^2)$，则 $\psi_{\theta}$ 的均值误差满足：
$$\mathbb{E}\|\psi(\phi) - \tau^*\| \le \sigma_{\psi} \ll \sigma_{LLM}$$
蒸馏过程收敛时，$\psi_{\theta}$ 的预测方差显著小于原始 LLM。

**命题 5（融合有界性）**：设 $\Phi^{-1}$ 为 $L_{\Phi}$-Lipschitz，则：
$$\|\delta_{fusion}\|_F \le \gamma \cdot \max\|\delta\| + (1-\gamma) \cdot L_{\Phi} \|\hat{\tau}\|$$
$\gamma$ 的自适应调节保证了融合增量在可控范围内。

**命题 6（反馈收敛）**：力控反馈 $\mathcal{E}_{force}$ 为收敛序列，则 CoT 记忆 $\mathcal{M}_{CoT}$ 的置信度 $\mathcal{E}_{pred}$ 收敛于真实值。

## 7. 复杂度汇总

| 环节 | 复杂度 | 延迟 | 备注 |
|---|---|---|---|
| I51 LLM-CoT | $O(t_{gen})$ | 0.5-1s | 在线调用 |
| I52 门控 | $O(T)$ | < 1ms | 本地计算 |
| I53 融合 | $O(rK(d+k)) + O(6)$ | < 5ms | 与 I47 类似开销 |
| I54 适配 | $O(dkr) + O(n \cdot r(d+k))$ | 分钟级 | 异步 |
| I55 蒸馏 | $O(N \cdot d)$ | 离线 | $N \approx 10^4$ |

## 8. 规格契约（继承 U20 + U21 新增）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_FUSION | $\square(\mathrm{execute}(\delta_{fusion}) \rightarrow \|\delta_{fusion}\|_F \le \rho_{max})$ | 融合增量硬约束 |
| φ_PRED | $\square(\mathcal{E}_{pred} > \tau_{pred} \rightarrow \gamma \le 0.5)$ | 低置信时降低 LLM 权重 |
| φ_FORCE | $\square(\mathcal{E}_{force}^{pred} > \tau_{force} \rightarrow \text{触发I54})$ | 力控误差触发适配 |
| φ_COVER | $\square(\rho_{net}^{U21} > \tau_{net}^{U21} \rightarrow \text{fallback}(\pi_0))$ | 融合门控 |
| φ_COOLDOWN | $next(\psi_{\theta})$ 需通过 A/B test 验证 | 蒸馏规则网络有效性 |

## 9. 实验设计 E-U21

| 门 | 指标 | 阈值 |
|---|---|---|
| E62 | LLM-CoT 推理链生成成功率 | ≥ 95%（JSON 格式化） |
| E63 | 推理-力控误差 $\mathcal{E}_{force}^{pred}$ | < 1.5N（90% 区间） |
| E64 | 融合策略首试成功率 | ≥ 75% |
| E65 | 蒸馏后 $\psi_{\theta}$ 加速比 | ≥ 5× |
| E66 | 推理链置信度与实际成功率相关性 | $r > 0.7$ |
| E67 | CoT 缓存命中率 | ≥ 60%（同类物体） |
| E68 | 端到端延迟（LLM+Rob=ot） | ≤ 1.5s |

## 10. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R104 推理偏差 | LLM 给出持续错误力矩建议 | 中 | I54 即时纠偏 + 置信阈值回退 |
| R105 反馈滞后 | 力控纠正在错误行为后才触发 | 中-高 | 预测性门控 I52 + $\psi_{\theta}$ 高频闭环 |
| R106 蒸馏灾难难化 | $\psi_{\theta}$ 学习到 LLM 的错误模式 | 低 | 人工审核 + A/B 测试 |
| R107 缓存串掠 | CoT 缓存命中率低，推理成本居高不下 | 中 | 向量化相似度检索 + 记忆驱动的提示优化 |

## 11. 最值得押注

**I51-I55 LLM-CoT-ForceSkill**：把 U20 的「经验组合」升级为「LLM 推理链 + 力控闭环 + 经验缓存」的融合范式。Chain-of-Thought 解决「为何抓」的解释性；力控变量提供物理可验证性；CoT 蒸馏与技能库记忆确保效率与可持续性。

**最大风险**：LLM 物理先验与真实力控不匹配时，推理链会给出持续的、系统性的错误建议，导致「错误信任」——即机器人对错误方案的执行结果误判为「需要少量微调」而非「方案本身有误」。
<!-- ARTIFACT:END -->