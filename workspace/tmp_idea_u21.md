# 想法区 · U21（灵感词：人形机器人 / 扩散策略）

> 灵感驱动研究循环 · 第 1 轮（2026-12-14）
>
> **直觉驱动**：设想一个人形管家端着托盘穿过客厅——它可能「跨大步绕过茶几」，也可能「小步侧身挤过去」。这是两种**离散的接触模式**，不是同一个动作的噪声。若用确定性策略回归，会把两种模式平均成一个谁也不像的「劈叉」；扩散策略恰好能保留多模态。但人形每一只脚落地都受支撑多边形、摩擦锥、关节力矩的硬约束——扩散模型可以「梦」出一个物理上不存在的模式。于是本轮的核心张力是：**多模态生成（扩散）与物理可行性（人形）天然对立**——让扩散自由采样会不安全，让控制器硬投影又会抹平多模态。
>
> **核心洞察**：把「接触模式」提为人形全身动作的离散隐变量，扩散在其条件下生成连续轨迹；扩散只做**慢速多模态提议**，高速全身 QP/WBC 做**硬约束兜底**。U20 的技能库因此升级为「接触模式条件扩散专家库」；组合从「动作凸组合」升级为「score / 分布组合」——组合本身能吐出**执行前的不确定性**（专家分歧），正好补上 U20 最大的漏洞：自信而错误的组合无法事前检出。

---

**问题归纳**（在 U20 之上新增 / 改写）：
1. **模态被平均**：确定性/单峰策略在人形全身任务上把「跨步 vs 侧身」「左手 vs 右手」平均掉，表现为僵直、抖动或突然换招。
2. **生成不安全**：扩散采样可能越过支撑多边形、摩擦锥、自碰撞；纯后处理投影又会把多模态塌缩成单峰。
3. **慢与快的错配**：扩散去噪是 10–20Hz 量级，人形关节/平衡控制要 500–1000Hz，端到端跑扩散不可行。
4. **组合的自信错误（继承 U20 R99）**：U20 用点估计增量做凸组合，无法表达「我不知道该用哪个技能」；在人形上，错误组合的直接后果是摔倒。

**解法构想**：
- **人形元素**：接触模式离散化 → 支撑多边形/摩擦锥/力矩硬约束 → 两级控制（慢扩散 + 快 WBC）→ 可行性证书。
- **扩散元素**：接触模式条件去噪 → 低秩专家（U20 LoRA 延续）→ score 乘积组合（Product-of-Experts）→ 专家分歧 = 免费的不确定性。
- **对 U20 的继承与升级**：技能条目 $m_k$ 中的 $\delta_k$ 从「动作增量」升级为「去噪网络低秩残差」；凸组合 $\sum \alpha_j \delta_j$ 升级为几何混合的 score 组合；$\rho_{net}$ 门控升级为「专家分歧 + 可行性裕度」双通道门控。

---

**形式化定义**：

定义 1（接触模式条件扩散技能）：技能 $k$ 为
$$m_k = (\phi_k,\ \varepsilon_k,\ \pi^{mode}_k,\ \mathcal{C}_k,\ \omega_k,\ \mathcal{E}_k),$$
其中 $\phi_k$ 为物体/场景属性嵌入；$\varepsilon_k(x_t,t,c)=\varepsilon_0(x_t,t,c)+B_kA_k(x_t,t,c)$ 是冻结底座去噪器上的低秩残差（U20 定义 1 的去噪网络版本）；$\pi^{mode}_k(m\mid o)$ 为接触模式后验；$\mathcal{C}_k$ 为可行性证书；$\omega_k$ 为信任分。动作块 $a_{0:H}\in\mathbb{R}^{H\times d}$，$d$ 为全身自由度（双臂 + 双腿 + 躯干/基座）。

定义 2（接触模式）：$m\in\mathcal{M}=\{L,R,LR,\text{free}\}\times\{\text{hand}_L,\text{hand}_R,\varnothing\}$，$m$ 决定支撑多边形 $\mathcal{S}(m)$、允许接触集与力矩预算。技能分布
$$p_k(a_{0:H}\mid o)=\sum_{m} \pi^{mode}_k(m\mid o)\,p_{\varepsilon_k}(a_{0:H}\mid o,m).$$

定义 3（compatible simplex 上的乘积组合）：对查询 $\phi^*$，检索兼容技能集与权重 $\alpha\in\Delta^{K}$，要求 $\operatorname{comp}(m^*,m_j)\ge\tau_{comp}$，否则置 $\alpha_j=0$。组合分布
$$p_{comp}\propto\prod_{j}\big(p_{\varepsilon_j}(\cdot\mid o,m_j)\big)^{\alpha_j},$$
其 score 为 $\nabla\log p_{comp}=\sum_j\alpha_j\nabla\log p_{\varepsilon_j}$。在共享噪声方差的高斯去噪近似下，组合噪声预测 $\varepsilon_{comp}=\sum_j\alpha_j\varepsilon_j$——这正是 U20 动作凸组合在**分布层**的精确解释。

定义 4（组合不确定性）：对 $N$ 个样本与 $K$ 个专家，
$$U=\frac{V_{b}}{V_{w}+\epsilon_0},\quad V_b=\sum_j\alpha_j\big\|\varepsilon_j-\varepsilon_{comp}\big\|^2,\quad V_w=\sum_j\alpha_j\sigma_j^2,$$
$V_b$ 为专家间（epistemic）分歧，$V_w$ 为专家内（aleatoric）扩散方差。$U$ 是执行前的 OOD/错配探测器。

定义 5（可行性证书）：慢层动作块 $a_{0:H}$ 交给高速 WBC-QP
$$\min_{\tau}\ \|\tau-\tau_{ff}\|^2\ \text{s.t.}\ \text{dynamics},\ \text{friction cone},\ \text{joint/torque limits},\ \mathrm{CBF}(\mathrm{CoM}\in\mathcal{S}(m)),$$
返回最小违反量 $\mu(a_{0:H})\ge 0$（松弛和）。证书有效当且仅当 $\mu\le\mu_{min}$，并给出 $\partial\mu/\partial a$ 供慢层约束引导。

定义 6（持续学习目标）：新物体 $o_T$ 上仅优化新一代低秩残差 $\delta_{new}$：
$$\min_{\delta_{new}}\ L_{task}+\lambda_{rep}\,\mathbb{E}_{o\in\mathcal{E}_{old}}\big\|\varepsilon_{\theta_0+\delta_{new}}(o)-\varepsilon_{snap}(o)\big\|^2+\lambda_{mode}\,\mathrm{KL}\big(\pi^{mode}_{new}\,\|\,\pi^{mode}_{snap}\big)+\lambda_{reg}\|\delta_{new}\|_F^2,$$
底座与已入库技能全程冻结。

**算法框架**：
1. 观测 $o$ → 属性嵌入 $\phi^*$ 与接触模式后验 $\pi^{mode}(m\mid o)$
2. 模式兼容检索 top-K（$\operatorname{comp}$ 过滤）+ 信任分过滤
3. 组合 score；慢层扩散并行采样 $N$ 条候选动作块（保留多模态）
4. 计算 $U$ 与 $\mu$：$U>\tau_U$ 或 $\mu>\mu_{min}$ → 回退保守底座/稳定站姿
5. 选证书与不确定性联合最优的候选块，下发 WBC @ 500–1000Hz 跟踪
6. 成败 → 信任分更新；失败 → 失效数据定秩 + 回放适配新技能
7. 周期性：模式库校准、冗余专家 SVD 合并、低信任淘汰

---

**风险**：接触模式后验的跨物体误判——扩散会在这个错误模式下生成**物理可行、概率很高、但语义错误**的动作（例如把「易碎杯」判成「可下压抓取」），此时 $U$ 与 $\mu$ 都可能过关；安全层只能保证不摔倒，不能保证做对事。
