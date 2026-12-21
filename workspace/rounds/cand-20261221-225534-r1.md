# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：具身智能大模型 / 扩散策略 / 多语言支持）

> 检索日期：2026-12-21。本轮承接 DIR-ROL / VERSA-ROL / MADR-ROL / DIVA-ROL / CASA-ROL / ARENA-ROL / GRACE-ROL / QNAV-ROL 的积累（双模事件-帧感知、意图潜变量、痛点失效风险、动态避障、工具调用、分层实时预算、安全护盾、多轮澄清、语义安全与共形认证、移动底盘-抓取联合规划、语音流式意图与 ROS2 契约层、多源数据质量熔断与降级、自主导航事务、真机 rosbag2 评测闭环），提出 **GLIDE-ROL（Guided Language-Integrated Diffusion Embodiment for Reconfigurable Locomotion Online Verification）**。核心主张：把**具身智能**从「模块化小模型管线」升级为 **VLA 统一语义骨干 + LoRA 机器人适配器**，事件/帧/本体/多语言指令/质量向量共享一个 token 空间，跨模态一致性校验在统一空间内天然完成（直接补强 QNAV-ROL 的多源交叉验证缓解手段）；把**策略生成**从「高斯单点输出 + 事后护盾拦截」升级为**安全引导扩散策略**，痛点分数、质量向量与碰撞裕度以引导梯度进入每个去噪步，形成「生成期约束 + 终点共形验证」双保险；把**多语言支持**从「单语 ASR + 固定关键词」升级为**跨语言共享意图空间 + 逐语言共形校准 + 多语言 KWS 旁路 + 语言识别降级**。

**直觉解释（先给画面，再给定义）**：
- **具身大模型**：给轮足机器人装一片「多模态大脑皮层」——事件相机的脉冲流、帧相机图像、关节/IMU 本体感知、人的一句话（「去厨房拿水杯」或「bring me the cup from the kitchen」）都被 token 化进统一语义空间；冻结的大 VLM 提供常识与跨任务迁移，LoRA 适配器让算力增量在边缘可控；各模态保留自己的投影头，「事件流与图像讲的故事不一致」立即在统一空间内表现为跨模态分歧 $\delta_t$——QNAV-ROL 想要的多源交叉验证由此获得一个原理性实现。
- **扩散策略**：雕刻家从一块噪声里雕出未来 0.8 秒的动作块，雕刻全程有一只「安全之手」在拉——每个去噪步，世界模型 rollout 出的未来状态被痛点头与碰撞裕度打分，其梯度把动作块往安全区域拉；「绕行」与「等待让行」都被雕成高概率峰（多峰分布），而不是像高斯策略那样平均成一条危险的中间路线；雕完再由共形认证器验一次成品，失败则加大引导系数重雕（≤2 次）或回退到缓存的安全动作块。
- **多语言**：方言「厨房头拿杯杯来」与英文 "fetch the cup in the kitchen" 被同一多语言编码器映到相邻意图向量；每种语言有自己的共形阈值（普通话紧、带噪粤语松而不失控），KWS 旁路关键词（「停」「stop」「企住」）逐语言模糊匹配，语言识别低置信时自动落到最保守语言通道——安全旁路在方言环境中不再失效。

**本轮动机（承接前序积累，尤其 QNAV-ROL）**：
- QNAV-ROL 上轮最大风险是「质量熔断与护盾降级不同步：事后拦截依赖对退化数据的检测时延」。扩散策略给出原理性回应：约束在生成期以 guidance 注入（每个去噪步），事后验证只作最后防线，「脏数据进入决策→护盾拦截」的窗口从控制周期量级收缩到生成过程内部。
- DIR/VERSA/GRACE 的模块化小模型（$g_\xi,h_\phi,e_\kappa,M_\eta$ 各自独立）接口传递有信息损失与误差累积；VLA 统一骨干已在具身社区验证跨任务迁移，LoRA 可在边缘设备上保持算力增量可控。
- 高斯策略只能表达单峰动作分布：面对「绕行 vs 等待让行」（两者皆合理）会平均成危险的中间动作；扩散的多峰分布天然覆盖此类歧义决策，且动作分块 + 时间集成机制与 100–1000Hz 控制环天然契合。
- 生产环境多语多方言：单语意图编码器阈值未逐语言校准，误触发率跨语言相差一个量级；KWS 关键词只覆盖单一语言，安全旁路在方言环境失效。

**本轮核心判断**：
1. **VLA 统一语义空间**：冻结 VLM + 机器人 LoRA 适配器；事件/帧/本体/多语言指令/质量向量 $\mathbf q_t$ 全部 token 化；意图头、痛点头、扩散条件读同一 context，消除接口误差累积；跨模态分歧 $\delta_t$ 升级为统一空间投影距离，成为质量交叉验证信号。
2. **安全引导扩散策略**：动作块 $A_t$ 经 $K_d$ 步去噪生成，每步 $\tilde\epsilon=\epsilon_\psi-\lambda_g\sqrt{1-\bar\alpha_k}\nabla_{A}\Phi_{safe}$；安全势 $\Phi_{safe}$ 由痛点头（世界模型 rollout）、碰撞裕度、低质量陈旧惩罚组成；降级阶梯 $G_0$–$G_4$ 映射到生成配置 $(K_d,\lambda_g,H_c)$ 或暂停生成。
3. **质量感知生成预算**：$K_d=\mathrm{clip}(\kappa_0+\kappa_1(1-\bar q_t)+\kappa_2 P_t,1,K_{max})$ 且须满足 $K_d(C_\epsilon+C_{wm}+C_p)\le T_{max}-T_{fixed}$；质量越低引导越强、步数越多但始终在预算内；超预算降级到一步蒸馏头。
4. **生成+验证双保险**：终点共形认证（承接 GRACE-ROL）；失败则 $\lambda_g\leftarrow2\lambda_g$ 重采样 ≤2 次，仍失败回退缓存安全块 $A^{safe}_t$——引导不是验证，痛点头误差只能把动作推到伪安全位置的有界范围内。
5. **多语言共享意图空间**：多语言指令编码器 + 跨语言 InfoNCE 对齐；逐语言共形校准 $\hat\tau_z^{(\ell)}$ 给出误接受上界 $\delta+O(\epsilon_{xl})$；多语言 KWS 旁路（模糊匹配，<50ms）作为方言环境安全基线。
6. **多峰动作分布**：歧义场景（窄门 + 对向来人）下「绕行/等待」双峰保留；高斯基线会模态坍缩成碰撞路线；以模态覆盖率量化。
7. **动作分块与时间集成**：$H_c$ 步块、指数加权集成、下一块 warm start（噪声尺度对齐）；warm start 变量纳入 Markov 状态不破坏策略梯度正确性；块内/块间模态一致性检查，模态翻转触发降速或澄清（接 CASA-ROL）。
8. **质量门控数据筛选（继承 QNAV-ROL）**：扩散训练与 RL 微调仅高质量段全权重，低质量段降权不丢弃；少样本原型升级为 LoRA 适配器质量门控增量更新，保留最近 $N$ 版可回滚。
9. **双速率执行**：VLA + 引导扩散 5–10Hz 出动作块；一步蒸馏头 50–100Hz 块间填充；安全旁路（多语言 KWS、急停、$D_{stop}$）硬实时，与生成管线解耦。
10. **评测扩展**：rosbag2 增记 /diffusion/guidance_norm、/diffusion/K_d、/diffusion/retry_count、/lang/lid_conf、/lang/conformal；反事实问题升级为「若引导早 $k$ 步启动 / 系数加倍，碰撞概率如何变化？」。

**形式化框架（续 1–86，新增 87–104）**：

87. **VLA 统一 token 化**：$\mathcal V_t=\mathrm{Tok}(\mathrm{Vox}(E_t),\mathrm{Patch}(o_t),p_t,\mathbf q_t,h^{cmd}_t,\tau_{t-w:t})$；骨干 $F_\Theta$（冻结 VLM $\Theta_0$）+ LoRA 适配器 $\Delta\Theta$，context $\mathbf c^{vla}_t=F_\Theta(\mathcal V_t;\Theta_0+\Delta\Theta)$。
88. **多语言指令编码**：语言集 $\mathcal L$；语言识别 $(\hat\ell_t,\mathrm{conf}^{lid}_t)=\mathrm{LID}(u^{cmd}_t)$；多语言编码器 $e_\lambda^{mul}:u^{cmd}_t\to h^{cmd}_t\in\mathbb R^{d_l}$ 语言无关；$\mathrm{conf}^{lid}_t<\tau_{lid}$ 时按最低资源语言（最保守阈值）降级。
89. **跨语言对齐**：翻译对 $(u,u')$，$\mathcal L_{xling}=-\log\frac{e^{\mathrm{sim}(h,h')/\tau_{xl}}}{\sum_{j\ne}e^{\mathrm{sim}(h,h_j)/\tau_{xl}}}$；对齐后 $\|e(u)-e(u')\|\le\epsilon_{xl}$。
90. **逐语言共形校准**：非一致性分数 $s=1-\rho_t$；$\hat\tau_z^{(\ell)}$ 取语言 $\ell$ 校准集的 $\lceil(n+1)(1-\delta/|\mathcal L|)\rceil/n$ 分位（Bonferroni），保证 $\Pr[\rho_t\ge\hat\tau_z^{(\ell)}\mid z\text{ 正确}]\ge1-\delta$。
91. **多语言 KWS 旁路**：逐语言关键词集 $\mathcal K^{(\ell)}$（停/过来/等待），编辑距离 $\le d_{kws}$ 模糊匹配，延迟 <50ms；命中直入安全旁路，独立于 ASR 主通路。
92. **扩散策略**：动作块 $A_t=[a_t,\dots,a_{t+H_c-1}]\in\mathbb R^{H_c d_a}$；前向 $A^{(k)}=\sqrt{\bar\alpha_k}A^{(0)}+\sqrt{1-\bar\alpha_k}\epsilon$；条件去噪网络 $\epsilon_\psi(A^{(k)},k,\mathbf c^{vla}_t)$。
93. **世界模型 rollout**：轻量一步模型 $W:(s_t,a)\to\hat s_{t+1}$，块内自回归展开 $\{\hat s_{t+i}\}_{i\le H_c}$，供引导与痛点打分；$\mathcal L_{wm}$ 以真实转移监督。
94. **安全势**：$\Phi_{safe}(A^{(k)},s_t)=\lambda_p\hat P(\{\hat s_{t+i}\})+\lambda_c\sum_i\max(0,d_{safe}-\hat d^{obs}_{t+i})+\lambda_{stale}\mathbb 1[\bar q_t<\tau_q]\|A^{(k)}-A^{safe}_t\|^2$；$\hat P$ 为痛点头对展开序列打分（含 $\bar q_t$ 维度）。
95. **引导去噪**：$\tilde\epsilon_\psi=\epsilon_\psi-\lambda_g(k)\sqrt{1-\bar\alpha_k}\nabla_{A^{(k)}}\Phi_{safe}$；$\lambda_g$ 与降级状态 $g_t$ 耦合（$G_0\to\lambda_0$，$G_1\to1.5\lambda_0$，$G_2$+ 暂停生成）。
96. **自适应步数与预算**：$K_d(t)=\mathrm{clip}(\kappa_0+\kappa_1(1-\bar q_t)+\kappa_2 P_t,1,K_{max})$，约束 $K_d(C_\epsilon+C_{wm}+C_p)\le T_{max}-T_{fixed}$；超预算降级到一步蒸馏头 $\epsilon_{\psi'}^{1st}$（50–100Hz）。
97. **终点共形验证**：生成块经 GRACE-ROL 认证器验证；失败且重试 <2 则 $\lambda_g\leftarrow2\lambda_g$ 重采样；仍失败回退 $A^{safe}_t$ 或最小风险基元。
98. **时间 warm start 与集成**：块 $t+1$ 从块 $t$ 尾部动作在噪声尺度 $\sqrt{1-\bar\alpha_{K_d}}$ 上加噪初始化；执行用指数加权集成 $\sum_j w_j a^{(j)}_{t+i}$；warm start 变量进入 Markov 状态。
99. **质量门控筛选与适配器更新**：训练池权重 $w_i\propto\mathbb 1[\bar q\ge\tau_q^{upd}]\cdot r_i$；LoRA 适配器增量更新条件同 QNAV-ROL 原型更新（高质量、成功、无误执行），保留最近 $N$ 版可回滚。
100. **降级→生成配置映射**：$G_0\to(K_d^0,\lambda_0,H_c^0)$；$G_1\to(K_d^0{+}\Delta,\,1.5\lambda_0,\,H_c^0/2)$；$G_2\to$ 暂停生成 + 多语言 KWS 旁路 + 最后安全块（随时间衰减）；$G_3\to$ 仅执行已验证块剩余段、冻结新事务；$G_4\to$ 最小风险基元（蹲伏/停止），不经扩散。
101. **联合损失扩展**：$\mathcal L=\mathcal L_{QNAV}+\lambda_{diff}\mathcal L_{diff}+\lambda_{guide}\mathcal L_{cal}+\lambda_{wm}\mathcal L_{wm}+\lambda_{xl}\mathcal L_{xling}+\lambda_{dist}\mathcal L_{distill}$；$\mathcal L_{diff}=\mathbb E[w(\bar q)\|\epsilon-\epsilon_\psi\|^2]$（高质量段加权），$\mathcal L_{cal}$ 痛点头/世界模型校准损失（分位/Brier），$\mathcal L_{distill}=\mathbb E[\|\epsilon_{\psi'}^{1st}-\epsilon_\psi\|^2]$。
102. **RL 微调**：优势加权扩散损失 $\mathcal L_{diff}^{RL}=\mathbb E[\exp(\hat A_t/b)\mathbb 1[\bar q_t\ge\tau_q^{upd}]\|\epsilon-\epsilon_\psi\|^2]$；引导采样链经 DDIM 重参数化有限 $K_d$ 步可微回传。
103. **学习目标**：$\max\mathbb E[\sum_t\gamma^t r_t]$，约束：引导生成+共形验证双保险、逐语言误接受上界、质量熔断阶梯、事务 TTL/取消、实时预算不变量。
104. **评测扩展**：rosbag2 增记 /diffusion/guidance_norm、/diffusion/K_d、/diffusion/retry_count、/lang/lid_conf、/lang/conformal；反事实：「若引导早 $k$ 步启动 / 系数加倍，碰撞概率变化？」

**下轮遗留**：
- VLA 骨干幻觉与语言伪相关（指令歧义时大模型「脑补」子目标）与指令 ground-truth 偏差；
- 痛点头/世界模型校准在分布偏移下的漂移维护——引导可信性的前提；
- 共形认证与扩散分布偏移的联合理论（协变量偏移破坏逐语言校准的可交换性前提）；
- 扩散在边缘设备的算子级优化（INT8 量化、算子融合、跨模态批采样）与能耗；
- 方言/低资源语言的数据闭环与隐私合规；
- 反事实回放对连续干预（guidance 系数）的归因方法论（重要性加权 vs 重采样）；
- 跨本体迁移：单一 VLA 适配器集服务多种底盘/形态。

**本轮最大风险**：安全引导扩散的安全势 $\Phi_{safe}$ 依赖痛点头与世界模型这两个未校准估计，引导系数过大时动作分布可能过度保守塌缩为 hold/crouch（多峰性丧失），或被错误梯度推向安全集外的伪安全动作（引导不等于验证），必须以终点共形验证与缓存回退链兜底，并以校准损失、引导范数监测与经验覆盖率漂移触发动态管理引导可信度。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GLIDE-ROL: Guided Language-Integrated Diffusion Embodiment for Reconfigurable Locomotion Online Verification

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QNAV-ROL 全部符号（$m_t,\mathcal M,z_t,\mathcal Z,o_t,E_t,p_t,\phi_t,\alpha_t,e_\kappa,\delta_t,u_t,d^{bdy}_t,\iota_t,\eta_t,\bar q_t,P_t,\mathcal T^{nav},\rho^g,\ell_t,X^{nav}_t,g_t,T_{max},\tau_q$ 系列不变），新增：

| 符号 | 解释 |
|---|---|
| $\mathbf c^{vla}_t\in\mathbb R^{N_c\times d_c}$ | VLA 统一 context tokens |
| $F_\Theta$ | 冻结 VLM 骨干（$\Theta_0$，1–3B，边缘 INT8）+ LoRA 适配器 $\Delta\Theta$ |
| $\mathcal L$ | 语言集（普通话/英语/粤语/川话/…） |
| $(\hat\ell_t,\mathrm{conf}^{lid}_t)$ | 语言识别结果与置信度，阈值 $\tau_{lid}$ |
| $e_\lambda^{mul}:u^{cmd}_t\to h^{cmd}_t$ | 多语言指令编码器（语言无关嵌入） |
| $\epsilon_{xl}$ | 翻译对语义嵌入间隙上界（对齐质量） |
| $\hat\tau_z^{(\ell)}$ | 语言 $\ell$ 的共形意图阈值（Bonferroni $\delta/\|\mathcal L\|$） |
| $\mathcal K^{(\ell)}$ | 语言 $\ell$ 的 KWS 旁路关键词集（模糊匹配距离 $\le d_{kws}$） |
| $A_t=[a_t,\dots,a_{t+H_c-1}]\in\mathbb R^{H_c d_a}$ | 动作块（$H_c\in\{8,16\}$） |
| $\bar\alpha_k$ | DDPM 累积噪声调度 |
| $\epsilon_\psi(A^{(k)},k,\mathbf c^{vla}_t)$ | 条件去噪网络（transformer decoder） |
| $W:(s_t,a)\to\hat s_{t+1}$ | 轻量一步世界模型（供 rollout） |
| $\hat P(\{\hat s_{t+i}\})$ | 痛点头对展开序列的打分（含 $\bar q_t$ 维度） |
| $\Phi_{safe}(A^{(k)},s_t)$ | 安全势（引导目标）：痛点 + 碰撞裕度 + 低质量陈旧惩罚 |
| $\lambda_g(k)$ | 引导系数，与降级状态 $g_t$ 耦合 |
| $K_d(t)\in[1,K_{max}]$ | 自适应去噪步数（$K_{max}=4$，DDIM） |
| $\epsilon_{\psi'}^{1st}$ | 一步蒸馏头（50–100Hz 块间填充） |
| $A^{safe}_t$ | 最近一次通过共形验证的安全块缓存 |
| $d_{safe},\hat d^{obs}_{t+i}$ | 碰撞安全裕度与世界模型预测障碍距离 |
| $\tau_{lid},\delta,\tau_{xl},d_{kws}$ | 语言识别阈值、共形显著性、跨语言对齐裕度、KWS 匹配距离 |

### 0.2 算法步骤

**算法 1：GLIDE-ROL 离线训练**
```
输入：冻结 VLM Θ_0、LoRA 秩 r、语言集 L、动作块长 H_c、最大去噪步 K_max、
      痛点阈值 τ_P、质量阈值族 τ_q、实时预算 T_max、共形显著性 δ
输出：(ΔΘ*, ψ*, λ*, ψ'*, W*, f_q*, {τ̂_z^{(ℓ)}}, 𝒦^{(ℓ)}, 生成配置表)
1. 初始化：加载 Θ_0（INT8），初始化 LoRA、ε_ψ、W、MLP_p、e_λ^{mul}、f_q；
   高质量池 D_hq=∅；逐语言校准集 C^{(ℓ)}=∅
2. 数据筛选（质量门控，继承 QNAV-ROL）：对演示/交互库每段 (s_{t:t+H},A,u,z,r,q̄)：
   权重 w_i ∝ 1[q̄≥τ_q^{upd}]·1[任务成功]·1[无误执行]；入 D_hq
3. 多语言对齐：在翻译对库上以 InfoNCE 训练 e_λ^{mul}（难负例：跨语言易混指令）；
   验证 ‖e(u)−e(u′)‖≤ε_xl
4. VLA 适配：在 D_hq 上 LoRA 微调 F_Θ（事件/帧/本体/指令/质量 token 化）；
   联合训练意图头、痛点头（含 δ_t 统一空间重定义、q̄_t 维度）、世界模型 W
   （L_wm 真实转移监督、L_cal 校准损失）
5. 扩散策略训练：在 D_hq 上最小化 L_diff（质量加权 w(q̄)）；
   RL 微调：优势加权 L_diff^{RL}，引导采样链经 DDIM 重参数化可微（有限 K_d 步）
6. 蒸馏：ε_ψ → 一步蒸馏头 ε_{ψ'}^{1st}（L_distill）
7. 逐语言共形校准：对每个 ℓ∈L 在 C^{(ℓ)} 上取 ⌈(n+1)(1−δ/|L|)⌉/n 分位得 τ̂_z^{(ℓ)}
8. 多语言 KWS：构建 𝒦^{(ℓ)} 与编辑距离/双拼模糊匹配表（<50ms 延迟预算）
9. 生成配置表：G_0→(K_d^0,λ_0,H_c^0)；G_1→(K_d^0+Δ,1.5λ_0,H_c^0/2)；
   G_2→暂停；G_3→仅残余；G_4→最小风险基元
10. 返回全部参数与配置表
```

**算法 2：在线执行（推理）**
```
输入：(o_t,E_t,p_t,m_t,u^{cmd}_t,goal_t,τ_{t-w:t},A_{t-1},A^{safe}_t)、
      已训练 (F_Θ+LoRA, ε_ψ, ε_{ψ'}^{1st}, W, MLP_p, f_q, e_λ^{mul}, 𝒦^{(ℓ)}, {τ̂_z^{(ℓ)}})

1. 语言通道：LID(u^{cmd}_t)→(ℓ̂_t,conf^{lid})；多语言 KWS 模糊匹配（<50ms）；
   命中→安全旁路直接执行（硬实时，与主通路并行）
2. 统一感知：token 化→c^{vla}_t=F_Θ(V_t)；统一空间跨模态分歧 δ_t；
   多源质量 q_t^{(s)}=f_q(·)，q̄_t=min_s；设定降级状态 g_t（继承 QNAV-ROL 阶梯）
3. 意图：(z_t,ρ_t) 读自 c^{vla}_t；逐语言共形检查 ρ_t≥τ̂_z^{(ℓ̂_t)}
   （conf^{lid}<τ_{lid} 时用最保守语言阈值）；不达标→澄清/保持（CASA-ROL 接口）
4. 生成配置：查 g_t→(K_d,λ_g,H_c,模式) 表；
   G_2/G_3/G_4→暂停生成/执行已验证块残余/最小风险基元，跳步骤 9
5. 引导采样：A^{(K_d)} 由 A_{t-1} warm start（噪声尺度 √(1−ᾱ_{K_d}) 对齐）；
   for k=K_d,…,1：
     世界模型 W 块内 rollout→{ŝ_{t+i}}→Φ_safe
     ε̃ = ε_ψ(A^{(k)},k,c^{vla}_t) − λ_g√(1−ᾱ_k)·∇_{A^{(k)}}Φ_safe
     DDIM 更新 A^{(k−1)}
6. 终点验证：GRACE-ROL 共形认证 A^{(0)}；
   失败且 retry<2：λ_g←2λ_g，回步骤 5 重采样；
   仍失败：A_t←A^{safe}_t（有效时）或最小风险基元
7. 双速率执行：块内 50–100Hz 由 ε_{ψ'}^{1st} 填充 + 时间指数集成；
   块间模态一致性检查：翻转→降速/澄清；导航事务 TTL/取消令牌约束（继承 QNAV-ROL）
8. 滑动更新：A^{safe}_t←已验证 A_t；rosbag2 记录 guidance_norm/K_d/retry/lang 指标
9. 安全旁路常并行：急停、D_stop 硬实时，独立于生成管线
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| VLA 骨干前向 $F_\Theta$ | $O(C_{vla})$ | $O(N_c d_c)$ | INT8+LoRA，5–10Hz；继承模块（事件编码/帧检测/意图）合并为单次前向 |
| 多语言编码 + LID | $O(C_{lang})$ | $O(d_l)$ | 轻量 |
| 多语言 KWS 匹配 | $O(\|\mathcal K^{(\ell)}\| L_{max})$ | $O(1)$ | <50ms，独立线程 |
| 世界模型 rollout $W$ | $O(H_c C_{wm})$ | $O(H_c d_s)$ | 供引导 |
| 痛点头 $\hat P$ | $O(C_p)$ | $O(1)$ | |
| 引导梯度（每步） | $O(C_{wm}+C_p)$ | $O(1)$ | 反传只过小头 |
| 引导去噪全程 | $O(K_d(C_\epsilon+C_{wm}+C_p))$ | $O(H_c d_a)$ | $K_d\le K_{max}=4$（DDIM） |
| 一步蒸馏头 | $O(C_\epsilon)$ | $O(H_c d_a)$ | 50–100Hz 块间填充 |
| 终点共形验证 | $O(C_v)$ | $O(1)$ | 承接 GRACE-ROL |
| 策略更新（RL 扩散） | $O(B\cdot K_d(C_\epsilon+C_{wm}))$ | $O(BT)$ | 优势加权，可微采样链 |

单块决策总复杂度：$O(C_{vla}+K_d(C_\epsilon+C_{wm}+C_p)+C_{lang}+C_v)$，由 VLA 骨干与 $K_d$ 次去噪主导；与 100–1000Hz 控制环解耦（蒸馏头填充）。相对 QNAV-ROL：模块化感知前向（$C_{evt}+C_{det}+C_{int}+\dots$）合并为单次 $C_{vla}$；护盾从「一个控制周期的事后拦截时延」变为「生成期零时延引导」。

### 0.4 正确性论证

**引理 1（跨语言意图对齐）**：若多语言编码器对全部翻译对满足 $\|e(u)-e(u')\|\le\epsilon_{xl}$，且 $\hat\tau_z^{(\ell)}$ 在语言 $\ell$ 校准集上以显著性 $\delta/\|\mathcal L\|$ 校准，则任意语言输入的意图误接受率 $\le\delta+O(\epsilon_{xl})$。

**证明**：InfoNCE 对齐把翻译对嵌入间隙压到 $\epsilon_{xl}$；单语言内共形校准在可交换性下给出边际覆盖 $1-\delta/\|\mathcal L\|$；跨语言 Bonferroni 联合得 $1-\delta$；跨语言漂移经 $\epsilon_{xl}$ 线性进入非一致性分数。

**引理 2（引导可信度上界——引导不是验证）**：若 $\Phi_{safe}$ 对 $A$ 为 $L$-Lipschitz，且痛点头在支撑集上 $\epsilon_P$-校准（$\|\hat P-P^*\|_\infty\le\epsilon_P$），则引导采样器使 $\Pr[A\notin\mathcal S_{safe}]$ 随 $\lambda_g$ 单调不增，但收益受校准误差扰动项 $O(K_d L\epsilon_P\eta_{step})$ 限制；引导采样的伪安全概率下界由校准误差决定，故终点共形验证（漏检率 $\le\delta_v$）不可省略。

**证明（梗概）**：分类器引导等价于从温度化分布 $p(A)\exp(\lambda_g\Phi_{safe}/\eta_{step})$ 采样；头部偏差 $\epsilon_P$ 等价于势函数扰动，经 $K_d$ 步累积，影响与 $\epsilon_P$、步长 $\eta_{step}$ 线性相关；保守陈述即得单调性与有界性。推论：当痛点头漂移（校准失败）时，系统退化为「验证+回退」单保险，安全性上界仍由 $\delta_v$ 主导。

**引理 3（双速率实时保证）**：若生成配置表保证 $K_d(C_\epsilon+C_{wm}+C_p)+C_{vla}+C_{lang}+C_v\le T_{max}-T_{fixed}$，$K_d$ 经在线预算可行性检查选取，超预算降级一步蒸馏头，则 $\Pr[t_{compute}>T_{max}]\le\epsilon_{real}$。

**证明**：逐步代价最坏求和 + 确定性可行性检查（不满足即降级到常数代价蒸馏头）；安全旁路 $D_{stop}$、多语言 KWS 与生成管线线程隔离，尾时延不影响安全路径。

**引理 4（warm start 的 Markov 性）**：状态增广为 $(s_t,A_{t-1})$，策略在增广 MDP 上仍为平稳策略，策略梯度与优势估计的正确性不受影响。

**证明**：warm start 初始化是 $(s_t,A_{t-1})$ 的确定性函数，增广过程仍具马尔可夫性；折扣奖励结构不变。

**定理 1（联合训练收敛）**：在有限增广 MDP、LoRA 参数化（$\Theta_0+BA$ 低秩光滑）、有限 $K_d$ 可微采样链、无偏优势估计条件下，GLIDE-ROL 交替更新（扩散损失、蒸馏、适配器 RL、多语言对齐）收敛到 $J$ 的局部驻点。

**证明**：各子块均为光滑目标的梯度下降（LoRA 是 $\Theta_0$ 的光滑重参数化，梯度有界）；引导采样链经 DDIM 重参数化有限步可微；交替块坐标下降满足 Zangwill 全局收敛条件；质量加权与优势加权均为有界正权重，不破坏梯度流。

**定理 2（安全双保险）**：记 $\epsilon_q$ 为质量熔断漏检率、$\epsilon_P$ 为痛点头校准误差、$\delta_v$ 为共形验证漏检率、$p_{fb}$ 为回退基元失效率，则执行不安全动作的概率满足
$\Pr[\text{unsafe executed}]\le\epsilon_q+(1-\epsilon_q)\big[\Pr_{guided}(\lambda_g,\epsilon_P)+2\delta_v+p_{fb}\big]$
其中 $\Pr_{guided}$ 随 $\lambda_g$ 单调不增（引理 2）；当引导失效（头部漂移）时上界退化为 $\epsilon_q+(1-\epsilon_q)(2\delta_v+p_{fb})$，仍由验证与回退主导。QNAV-ROL 的「熔断-护盾不同步」风险由生成期引导把拦截时延从控制周期量级压到 0，残余风险转移为校准漂移，由 $G_2$+ 暂停生成与覆盖率漂移触发的在线重校准兜底。

## 1. 算法设计细节

### 1.1 VLA 统一骨干（新增，继承 DIR-ROL 双模感知 / QNAV-ROL 质量流）

- Token 化：事件→3D 体素 patch 嵌入；帧→ViT patch（与事件共享视觉投影器）；本体→线性投影；质量向量 $\mathbf q_t$→可学习质量 token；多语言指令→$e_\lambda^{mul}$ tokens；最近轨迹 $\tau_{t-w:t}$→因果压缩 tokens
- 骨干：1–3B VLM（边缘 INT8），LoRA（r=16）只挂 attention/FFN；机器人领域适配
- 统一头：意图头 $(z_t,\rho_t)$、痛点头（输入含统一空间跨模态分歧 $\delta_t$、$\bar q_t$、$\|\eta_t\|$、$d^{bdy}_t$、$\iota_t$）、世界模型 $W$ 共享骨干表示
- 跨模态分歧 $\delta_t$ = 统一空间事件/帧投影头距离 → QNAV-ROL 式质量交叉验证主信号（缓解「单源退化未及时标记」）

### 1.2 安全引导扩散策略

- 去噪网络 $\epsilon_\psi$：transformer decoder（动作块 token 自注意 + 交叉注意 $\mathbf c^{vla}$），轻量化，DDIM $K_d\le4$
- 安全势 $\Phi_{safe}$：痛点头对世界模型 rollout 序列打分 + 碰撞裕度 hinge + 低质量陈旧块惩罚；三项均可微
- 引导系数与降级阶梯耦合：$G_0\to\lambda_0$，$G_1\to1.5\lambda_0$，$G_2$+ 暂停生成（回退缓存块/基元）
- 终点共形验证（承接 GRACE-ROL 认证）：失败 $\lambda_g\leftarrow2\lambda_g$ 重试 ≤2 次，仍失败回退 $A^{safe}_t$
- 多峰性：歧义场景「绕行/等待」双峰保留；执行端集成权重熵自适应——块内熵低时取主导模态，熵高时降速并触发澄清（CASA-ROL 接口）；块间模态翻转检测防止集成把双峰平均成危险中间动作

### 1.3 多语言支持

- LID 轻量模型 + 置信度；低置信→最保守语言通道（最小 $\hat\tau_z^{(\ell)}$、最大引导系数）
- 跨语言 InfoNCE + 难负例挖掘（跨语言易混指令：停/走、come/come back）
- 逐语言共形校准：每语言校准集 $n\ge n_{min}$，Bonferroni $\delta/\|\mathcal L\|$；经验覆盖率漂移超阈值触发在线重校准
- 多语言 KWS：逐语言关键词 + 编辑距离/双拼模糊匹配（方言音变），<50ms，最高优先级，独立线程
- 澄清联动：低资源语言歧义指令→逐语言澄清模板（继承 CASA-ROL 多轮澄清）

### 1.4 质量感知生成预算与双速率执行

- $K_d$ 自适应 + 预算可行性检查 + 蒸馏头兜底；质量联动预算 $T_{max}^{(s)}$（继承 QNAV-ROL）作用于生成管线，安全旁路硬实时
- 动作块 $H_c$：$G_0$→16、$G_1$→8；块重规划频率随 $g_t$ 升高而提高
- warm start 噪声尺度再注入 + 周期性冷启动重采样，抑制块间漂移累积

### 1.5 联合损失

$$
\mathcal L=\mathcal L_{QNAV}+\lambda_{diff}\mathcal L_{diff}+\lambda_{guide}\mathcal L_{cal}+\lambda_{wm}\mathcal L_{wm}+\lambda_{xl}\mathcal L_{xling}+\lambda_{dist}\mathcal L_{distill}
$$

- $\mathcal L_{QNAV}$：DIR/VERSA/GRACE/QNAV 系列既有各项（检测、一致性、意图、痛点、避障、语音、导航、质量估计、实时惩罚等）
- $\mathcal L_{diff}=\mathbb E[w(\bar q)\|\epsilon-\epsilon_\psi\|^2]$：扩散噪声预测，高质量段全权重、低质量段降权
- $\mathcal L_{cal}$：痛点头/世界模型校准损失（分位回归 + Brier）——引导可信性的前提
- $\mathcal L_{wm}$：世界模型一步预测损失（真实转移监督）
- $\mathcal L_{xling}$：跨语言 InfoNCE；$\mathcal L_{distill}=\mathbb E[\|\epsilon_{\psi'}^{1st}-\epsilon_\psi\|^2]$

### 1.6 系统架构

```
多语言语音 u^{cmd} ──→ [LID] ──→ [e_λ^{mul}] ──→ h^{cmd} ────────────────┐
        └──→ [多语言 KWS 旁路 <50ms] ────────→ 安全旁路（硬实时）         │
事件流 E_t ──→ [体素化] ──┐                                              │
帧图像 o_t ──→ [Patch] ───┼─→ [VLA 骨干 F_Θ + LoRA] ──→ c^{vla}_t ────────┼─→ [意图头 (z,ρ)] ──(逐语言共形 τ̂_z^{(ℓ)})
本体 p_t ──→ [线性] ──────┤         │                                    ├─→ [痛点头 MLP_p] ──→ P̂
质量向量 q_t ─→ [质量token]┘         │                                    ├─→ [世界模型 W] ──→ {ŝ_{t+i}}
                                     │                                    └─→ [扩散条件]
多源质量 f_q ──→ q̄_t ──→ [降级阶梯 g_t] ──→ 生成配置 (K_d, λ_g, H_c)
                                     │
[引导采样 ε̃=ε_ψ−λ_g√(1−ᾱ_k)∇Φ_safe] ──→ A^{(0)} ──→ [共形验证 GRACE-ROL] ──→ A_t
                                     │                └失败→λ_g×2 重试≤2 → 回退 A^safe
[一步蒸馏头 ε_{ψ'}^{1st}] ──→ 50–100Hz 块间填充 + 时间集成（模态翻转检测） ──→ 执行器
[导航事务 X^{nav} / ROS2 QoS 质量契约 / rosbag2: /diffusion/*, /lang/*]（继承 QNAV-ROL）
```

### 1.7 离线训练伪代码

```python
def glide_rol_offline_training(demos, pair_corpus, calib_sets, languages,
                               r=16, K_max=4, delta=0.05, T_max=15,
                               tau_q_upd=0.7, tau_P=0.7):
    vlm = load_frozen_vlm(int8=True)                # Θ_0
    lora = LoRAAdapter(r=r)                         # ΔΘ
    eps_psi = init_denoiser()                       # ε_ψ
    world_model = init_world_model()                # W
    pain_head = init_pain_head(with_quality=True)   # MLP_p（含 q̄ 维度）
    lang_encoder = pretrain_multilingual(pair_corpus,
                    loss=infonce_hard_negatives)    # e_λ^{mul}
    quality_estimator = init_quality_estimator()    # f_q（继承）
    D_hq = curate_high_quality(demos, tau_q_upd)    # 质量门控筛选

    for epoch in range(E1):                          # VLA 适配 + 扩散训练
        for batch in D_hq:
            tokens = tokenize(batch.events, batch.frames, batch.proprio,
                              batch.quality, batch.h_cmd, batch.history)
            c_vla = vlm(tokens, lora)
            z, rho = intent_head(c_vla)
            loss = ce(z, batch.z) + brier(rho) + L_wm(world_model, batch) \
                 + L_cal(pain_head, batch) \
                 + w_quality(batch.q_bar) * mse(eps_psi(noise_inject(batch.A), c_vla),
                                                batch.noise)
            loss.backward(); step()

    for epoch in range(E2):                          # RL 微调（优势加权扩散）
        for traj in high_quality_rollouts(env, guided_sampler):
            A = advantage(traj)
            loss = (torch.exp(A / beta) * int(traj.q_bar >= tau_q_upd)
                    * mse(eps_psi(traj.A_noisy, traj.c_vla), traj.noise)).mean()
            loss.backward(); step()                  # 引导链经 DDIM 重参数化可微

    eps_1st = distill(eps_psi, steps=[1])            # L_distill
    tau_z = {l: conformal_quantile(calib_sets[l], delta / len(languages))
             for l in languages}                     # 逐语言 Bonferroni
    kws = build_multilingual_kws(languages, max_edit_dist=2)
    gen_config = {"G0": (4, lam0, 16), "G1": (4, 1.5 * lam0, 8),
                  "G2": "suspend", "G3": "residual_only", "G4": "min_risk"}
    return (vlm, lora, eps_psi, eps_1st, world_model, pain_head,
            lang_encoder, quality_estimator, tau_z, kws, gen_config)
```

### 1.8 在线执行伪代码

```python
def glide_rol_online_step(obs, u_cmd, goal, A_prev, A_safe, state):
    ell_hat, conf_lid = lid(u_cmd)
    hit = fuzzy_kws_match(u_cmd, KWS[conservative_lang(ell_hat, conf_lid)])
    if hit:                                          # <50ms 安全旁路，独立线程
        return safety_bypass(hit)
    h_cmd = lang_encoder(u_cmd)
    c_vla = vlm(tokenize(obs, h_cmd, state.q, state.history), lora)
    q_vec = quality_estimator(obs.sensors)
    q_bar = min(q_vec.values())
    g = degradation_state(q_vec, state.contract_health)   # 继承 QNAV-ROL
    z, rho = intent_head(c_vla)
    if rho < tau_z[conservative_lang(ell_hat, conf_lid)]:
        return clarify_or_hold(z, ell_hat)           # CASA-ROL 接口
    if g in ("G2", "G3", "G4"):
        return execute_ladder(g, A_safe)             # 暂停/残余/最小风险基元
    K_d, lam_g, H_c = gen_config[g]
    A = warm_start(A_prev, noise_scale=sqrt(1 - alpha_bar[K_d]))
    for retry in range(3):                           # 1 次生成 + ≤2 次重试
        for k in range(K_d, 0, -1):
            rollout = world_model.roll(obs, A, horizon=H_c)
            Phi = lam_p * pain_head(rollout, q_bar) \
                + lam_c * hinge(rollout.collision_margin, d_safe) \
                + lam_stale * int(q_bar < tau_q) * mse(A, A_safe)
            eps_tilde = eps_psi(A, k, c_vla) \
                - lam_g * sqrt(1 - alpha_bar[k]) * grad(A, Phi)
            A = ddim_step(A, eps_tilde, k)
        if conformal_verify(A, obs):                 # GRACE-ROL 认证
            break
        lam_g *= 2                                   # 引导加倍重雕
    else:
        A = A_safe if still_valid(A_safe) else min_risk_primitive()
    log_rosbag2(guidance_norm, K_d, retry, lang=(ell_hat, conf_lid))
    cmd = temporal_ensemble(A, A_prev)               # 熵自适应权重
    if mode_flipped(A, A_prev):                      # 块间模态翻转检测
        slow_down(); maybe_clarify(z)
    A_safe, A_prev = A, A
    return cmd                                       # 块间由 ε_1st 50–100Hz 填充
```

### 1.9 异步对齐与部署（继承 FIP/VERSA/QNAV 部署层）

- VLA + 引导扩散 5–10Hz（块级）；一步蒸馏头 50–100Hz（块间填充）；多语言 KWS/事件动态避障按原生频率；控制环 100–1000Hz 解耦
- 边缘部署：VLM INT8 + LoRA 算子融合；去噪器批采样；事件-帧-里程计-TF2 时戳对齐与 $\tau_{clk}$ 熔断（继承）
- rosbag2 扩展话题：/diffusion/guidance_norm、/diffusion/K_d、/diffusion/retry_count、/lang/lid_conf、/lang/conformal；反事实回放对连续干预（guidance 系数）采用重要性加权
- QNAV-ROL 契约层完整保留：逐边 QoS 质量字段、契约健康 $h_t$、导航事务 TTL/取消令牌、真机回归测试闭环

## 3. 实验设计

### 3.1 消融实验

| 变体 | 感知 | 策略 | 引导 | 多语言 | 自适应步数 | 蒸馏双速率 | 预期效果 |
|---|---|---|---|---|---|---|---|
| B0 (QNAV-ROL 基线) | 模块化编码器 | 高斯 + 事后护盾 | 否 | 否 | 否 | 否 | 护盾拦截有控制周期量级时延 |
| B1 +VLA 骨干 | 统一 token 空间 | 高斯 + 事后护盾 | 否 | 否 | 否 | 否 | 接口误差累积消除，δ_t 交叉验证增强 |
| B2 +扩散（无引导） | 统一 token 空间 | 扩散 | 否 | 否 | 否 | 否 | 多峰动作分布，歧义场景不再模态坍缩 |
| B3 +安全引导 | 统一 token 空间 | 扩散 | 是 | 否 | 否 | 否 | 生成期约束，碰撞率较 B2 下降 |
| B4 +多语言 | 统一 token 空间 | 扩散 | 是 | 是 | 否 | 否 | 方言/多语意图准确，KWS 旁路全覆盖 |
| B5 +自适应步数 | 统一 token 空间 | 扩散 | 是 | 是 | 是 | 否 | 质量-预算-成功率 Pareto 改善 |
| B6 +蒸馏双速率 | 统一 token 空间 | 扩散 | 是 | 是 | 是 | 是 | 控制环平滑，块间无停顿 |
| B7 (GLIDE-ROL 完整) | 统一 token 空间 | 扩散 | 是 | 是 | 是 | 是 | 全部协同 |
| B8 +真机评测 | 同 B7 | 同 B7 | 是 | 是 | 是 | 是 | rosbag2 扩展记录、Δ_sr、回归测试 |
| B9 引导压力测试 | 同 B7 | 同 B7 | 是（注入校准漂移） | 是 | 是 | 是 | 验证「共形验证+回退」兜底能力 |

### 3.2 评估指标

1. 主指标（继承 QNAV-ROL）：任务完成率、能耗、机构切换次数、摔倒/失效次数、动态避障成功率、少样本适配轮数
2. 扩散/引导指标：有/无引导碰撞率对比；引导范数分布与异常检测；模态覆盖率（歧义场景「绕行/等待」行为合理比例）与高斯基线模态坍缩度；$K_d$–预算–成功率 Pareto 前沿；重试次数分布；块间模态翻转频率
3. 多语言指标：逐语言意图准确率（普通话/英语/粤语/川话）；跨语言一致率（同语义跨语言→同意图）；经验共形覆盖率 vs $1-\delta$；逐语言误触发率；LID 低置信回退率；方言 KWS 命中率
4. VLA/迁移指标：新意图少样本适配轮数（vs B0 模块化）；跨任务迁移增益；幻觉率（执行无视觉接地的子目标，人工标注）
5. 实时指标（继承+扩展）：块生成时长均值/最大值、$\Pr[t>T_{max}]$、蒸馏头填充时延分布、安全旁路 <50ms 验证
6. 真机指标（继承 QNAV-ROL）：$\Delta_{sr}$、回放决策链一致率、反事实（引导早 $k$ 步/系数加倍）碰撞概率变化、回归测试通过率

### 3.3 实验协议

- 仿真：Isaac Gym 可重构轮足平台（继承）；新增歧义场景协议：窄门 + 对向来人（绕行/等待皆合理），统计模态覆盖率
- 多语言协议：普通话/英语（clean+噪）+ 粤语/川话（远场），每语言 8 小时真实录音 + TTS 增广；翻译对库取自公开多语言指令语料并人工校验
- 引导压力协议：推理期对痛点头人为加偏置（模拟校准漂移），测共形验证捕获率与回退正确率
- 实时协议：边缘板（Jetson Orin 级）实测 $T_{max}\in\{10,15,20\}$ms；仿真继承 $T_{max}\in\{5,10,15\}$ms
- 质量协议（继承）：注入缺失/延迟抖动/时钟偏差/遮挡/强光/运动模糊/ASR 低置信；评估质量 AUC 与降级时机
- 统计：每设置 5 种子 × 100 episodes，95% bootstrap CI，Wilcoxon 配对检验
- 真机：2–3 台轮足样机（继承），测试员多语多方言；rosbag2 全链路记录；离线回放与反事实评估构成回归测试集

## 4. 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 引导校准失配 | 痛点头/世界模型漂移→引导推伪安全或过度保守塌缩 | $\mathcal L_{cal}$ 校准损失、引导范数监测、共形验证 + ≤2 次重试 + $A^{safe}$ 回退、$G_2$+ 暂停生成 | 极端分布偏移下验证漏检 $\delta_v$ |
| 集成平均多峰 | 时间集成把「绕行/等待」双峰平均成危险中间动作 | 块内模态一致性检查；块间模态翻转检测→降速/澄清；熵自适应集成权重 | 高熵区快速模态翻转 |
| VLA 幻觉 | 大模型从歧义指令脑补子目标 | 意图视觉接地一致性检查、逐语言共形阈值、澄清联动 | 全新物体类别上语言先验过强 |
| 边缘算力 | 1–3B VLM + 扩散时延超预算 | INT8 + LoRA 融合、$K_d\le4$、一步蒸馏头、质量联动预算 | 低配板卡性能衰减 |
| 多语言数据稀缺 | 方言/低资源校准样本不足→共形阈值不可靠 | TTS 增广、跨语言迁移初始化、Bonferroni 保守、LID 回退 | 极低资源语言口音漂移 |
| 共形可交换性破坏 | 协变量偏移破坏逐语言校准前提 | 经验覆盖率漂移监测触发在线重校准、保守阈值 | 长尾场景覆盖率漂移未及时检出 |
| warm start 漂移 | 块间 warm start 误差复合累积 | 噪声尺度再注入、周期性冷启动重采样 | 低质量段漂移更久 |
| QNAV-ROL 遗留风险 | 质量熔断时延、导航-机构冲突、语音-导航优先级等 | 统一 VLA 空间强化 $\delta_t$ 交叉验证；降级阶梯、事务 TTL、优先级仲裁全继承 | 多源同时退化且交叉验证失效 |

**当前方案最大风险**：安全引导扩散的 $\Phi_{safe}$ 依赖痛点头与世界模型这两个未校准估计，引导系数过大时动作分布可能过度保守塌缩为 hold/crouch（多峰性丧失），或被错误梯度推向安全集外的伪安全动作（引导不等于验证），必须以终点共形验证与缓存回退链兜底，并以校准损失、引导范数监测与经验覆盖率漂移触发动态管理引导可信度。
<!-- ARTIFACT:END -->