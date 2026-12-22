# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：语义建图 / 真实世界泛化 / 点云配准）

> 检索日期：2026-12-22。本轮承接 GLIDE-ROL 的全部积累（VLA 统一语义骨干、安全引导扩散策略、多语言共享意图空间、质量熔断阶梯、双速率执行、共形验证双保险等），提出 **SENSE-ROL（Semantic Environment Navigation via Semantic maps, point-cloud rEgistration, and real-world generalization for Online Locomotion）**。核心主张：GLIDE-ROL 是「反应式」决策——只看当前帧/事件流，缺乏持久的空间-语义记忆；本轮把 **语义建图** 作为长时记忆骨干，把 **点云配准** 作为跨时空间一致性锚点，把 **真实世界泛化** 作为分布外鲁棒性保证，形成「当前感知 + 持久语义图 + 注册对齐 + 泛化适配」的四位一体架构，使机器人能在未观测区域提前规划、在动态环境中保持地图一致性、在分布偏移下安全降级。

**直觉解释（先给画面，再给定义）**：
- **语义建图**：机器人边走边画一张「有语义的地图」——每个体素/点不仅记几何占据，还记语义标签（可通行/障碍物/水杯/厨房门等），语义来自 VLA 骨干的统一 token 空间。地图不是静态的，而是随点云配准增量更新，成为 VLA context 的一部分，让「去厨房拿水杯」这种跨房间指令能基于地图记忆进行长时规划，而非仅凭当前视野反应。
- **点云配准**：每帧进来的 LiDAR/深度点云需与全局语义图对齐（ICP 或可微注册网络），消除里程计漂移导致的地图撕裂；配准残差本身也是数据质量信号，注入 QNAV-ROL 式的质量熔断阶梯。
- **真实世界泛化**：仿真→真实的分布偏移通过域对抗训练 + 在线测试时自适应（test-time adaptation）缓解；语义图置信度与配准置信度低时触发保守降级；新物体/新场景下通过少样本 LoRA 增量适配泛化。

**本轮动机**：
- GLIDE-ROL 的最大短板是「无持久空间记忆」：每个动作块只依赖当前观测，跨房间导航、回环重识别、动态障碍物轨迹预测都受限于当前视野。
- 语义建图 + 点云配准把 per-frame 感知升级为 per-map 状态，给扩散策略提供更长时 horizon 的条件（如「前方 5 米处有可通行路径」来自地图而非当前帧）。
- 真实世界泛化是 GLIDE-ROL 从仿真落地真机的必要条件：点云噪声、光照变化、新物体类别、传感器故障都会导致分布偏移，需在算法层面给出泛化界与降级策略。
- 注册残差与地图置信度可直接作为质量向量 $q_t$ 的新维度，增强 QNAV-ROL 的多源交叉验证。

**本轮核心判断**：
1. **语义图作为 VLA 长时条件**：语义图 $\mathcal M^{sem}_t$ 的查询特征并入 $\mathbf c^{vla}_t$，意图头与扩散条件可读取地图中的语义信息（目标位置、可通行区域、已知障碍）。
2. **可微点云配准作为一致性锚点**：每帧点云 $PC_t$ 经注册网络 $R_\omega$ 与全局图对齐，得到刚体变换 $T_t$；注册残差 $\epsilon_{reg}$ 与配准置信度 $\gamma_{reg}$ 进入质量估计与降级判断。
3. **真实世界泛化三层防护**：(a) 仿真域随机化 + 域对抗使 VLA/注册网络对传感器噪声鲁棒；(b) 在线测试时自适应（TTA）在真机上逐步对齐分布；(c) 地图置信度/配准置信度低时触发 $G_2$+ 暂停或最小风险基元。
4. **语义-几何双重碰撞检查**：扩散策略的安全势 $\Phi_{safe}$ 新增语义图中的静态障碍项（基于配准后的地图几何）与动态障碍项（基于当前传感器），形成双重保险。
5. **配准-映射-决策闭环**：点云→配准→语义图更新→VLA context→扩散策略→动作执行→新点云，形成闭环；任一环节失败均可降级。
6. **实时预算**：注册与语义图更新按需触发（非每帧必做），与扩散生成并行，避免阻塞 5–10Hz 块级决策。

**形式化框架（新增 105–118）**：
105. **语义地图**：$\mathcal M^{sem}_t = \{ (v_i, f_i^{sem}, y_i, c_i) \}_{i=1}^{N_t}$，体素 $v_i\in\mathbb R^3$、语义特征 $f_i^{sem}\in\mathbb R^{d_s}$、语义标签 $y_i\in\mathcal Y$、置信度 $c_i\in[0,1]$。
106. **点云配准**：$R_\omega(PC_t, \mathcal M^{sem}_{t-1}) \to (T_t, \gamma_{reg}, \epsilon_{reg})$，$T_t\in SE(3)$ 为刚体变换，$\gamma_{reg}$ 配准置信度，$\epsilon_{reg}$ 注册残差。
107. **地图更新**：$\mathcal M^{sem}_t = \mathrm{Update}(\mathcal M^{sem}_{t-1}, T_t(PC_t), F_\Theta)$，新点云点经 VLA 语义头打标签并入图。
108. **语义图查询**：$\mathbf q^{map}_t = \mathrm{QueryMap}(\mathcal M^{sem}_t, z_t)$，按意图 $z_t$ 检索相关语义区域特征并入 $\mathbf c^{vla}_t$。
109. **VLA context 扩展**：$\mathbf c^{vla,map}_t = F_\Theta(\mathcal V_t, \mathbf q^{map}_t)$，语义图特征作为额外条件 token。
110. **扩散条件增强**：扩散去噪网络条件 $\mathbf c^{vla,map}_t$ 含语义图查询，使「前方 5 米可通行」等长时先验进入动作生成。
111. **安全势扩展**：$\Phi_{safe}$ 新增 $\lambda_m \sum_i \max(0, d_{safe} - \hat d^{map}_{t+i})$，$\hat d^{map}$ 为语义图中的静态障碍距离，置信度加权 $\omega_m = \gamma_{reg} \cdot \bar c_{map}$。
112. **泛化损失**：$\mathcal L_{gen} = \mathcal L_{adv} + \mathcal L_{tta} + \mathcal L_{unc}$，域对抗 + 测试时自适应 + 不确定性加权。
113. **降级映射扩展**：$\gamma_{reg} < \tau_{reg}$ 或 $c_{map} < \tau_{map}$ 时触发 $G_1$+ 降级，注册失败 $k$ 帧连续后进入 $G_3$ 冻结新事务。
114. **联合损失**：$\mathcal L = \mathcal L_{GLIDE} + \lambda_{reg}\mathcal L_{reg} + \lambda_{sem}\mathcal L_{sem} + \lambda_{gen}\mathcal L_{gen}$。
115. **泛化界**：在仿真-真实分布偏移 $\Delta_{sim2real}$ 下，任务成功率下界 $\ge 1 - \delta - O(\Delta_{sim2real} + \epsilon_{reg} + \epsilon_{sem})$。
116. **在线自适应**：TTA 通过 entropy minimization 对注册网络与 VLA 投影头进行少步在线更新，仅在置信度高时执行。
117. **评测扩展**：rosbag2 增记 /semantic_map/update_rate、/registration/residual、/registration/confidence、/map/confidence、/gen/uncertainty；反事实「若配准延迟 $k$ 帧 / 地图置信度下调 $\Delta c$，碰撞概率如何变化？」。

**下轮遗留**：
- 语义图在大规模环境下的内存与查询效率（八叉树/哈希体素、图剪枝）；
- 动态语义图：移动障碍物（人、车）在语义图中的增删与时效性；
- 注册失败恢复：全局重定位与被劫持地图的检测；
- 语义标签噪声的传播：VLA 误标签污染地图后的自我修正机制；
- 多机共享语义图的协作一致性；
- 测试时自适应在真实部署中的灾难性遗忘风险。

**本轮最大风险**：语义建图依赖点云配准的精度，配准失败或漂移会使语义图与真实世界错位，导致扩散策略基于错误的地图先验生成碰撞动作；语义图置信度与配准置信度的联合校准在分布偏移下未解决，必须以当前帧传感器作为「地面真理锚点」并按置信度动态加权地图先验。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# QUASAR-ROL: QUantization-Aware Semantic Abstraction and Reasoning for Online Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 SENSE-ROL / GLIDE-ROL 全部符号（$\mathcal M^{sem}_t, R_\omega, T_t, \gamma_{reg}, \epsilon_{reg}, \mathbf q^{map}_t, \omega_m, \tau_{reg}, \tau_{map}, \Delta_{sim2real}, F_\Theta, \mathbf c^{vla,map}_t, \mathcal L_{SENSE}, A_t, \epsilon_\psi, W, \Phi_{safe}, \lambda_g, K_d, \epsilon_{\psi'}^{1st}, A^{safe}_t, d_{safe}, \delta, \tau_{xl}, d_{kws}$ 等不变），新增：

| 符号 | 解释 |
|---|---|
| $\pi_t$ | 混合精度量化策略，含每层权重/激活位宽与 KV cache 位宽 |
| $(b_l^w,b_l^a), b_{kv}$ | 第 $l$ 层权重/激活位宽、KV cache 位宽，取值 $\{4,8,16\}$ |
| $\mathcal Q_{\theta,\pi_t}$ | 量化后的多模态大模型（慢系统） |
| $\mathcal A_t$ | 结构化语义抽象/计划 $(g_t^{task},\mathcal P_t,\mathcal E_t^{aff},\mathbf z_t^{mllm},\eta_t)$ |
| $g_t^{task},\mathcal P_t$ | 任务分解图、空间/符号计划 |
| $\mathcal E_t^{aff},\mathbf z_t^{mllm}$ | 开放语义词与可供性集合、可注入快系统的语义 token |
| $\eta_t$ | 慢系统计划/语义输出校准置信度 |
| $\epsilon_l^w,\epsilon_l^a$ | 第 $l$ 层权重、激活相对量化误差 |
| $\epsilon_{quant}(\pi)$ | 量化策略 $\pi$ 下的端到端输出误差上界 |
| $S_l$ | 第 $l$ 层任务敏感度（Fisher/梯度范数加权） |
| $C_{mem}(\pi),C_{lat}(\pi)$ | 策略 $\pi$ 的内存与延迟代价；$M_{max},T_{slow}$ 为预算 |
| $\hat\epsilon_{quant},\sigma_q$ | 量化误差预测头输出及其不确定度 |
| $\pi^-,\pi^+$ | 级联中的低比特草稿策略与高比特验证策略 |
| $\mathrm{Verify}(\cdot)$ | 计划验证器，输出 {接受, 升级, 拒绝} |
| $s_i^{(\pi)},\hat q_{1-\delta}^{(\pi)}$ | 量化感知共形分数与对应精度阈值 |
| $\mathrm{Trig}_t,\Delta_{plan}$ | 慢系统触发标志、最大计划陈旧时间 |
| $\tau_q^{quant},\tau_\eta,\tau_\Delta$ | 量化误差阈值、计划置信度阈值、计划分歧阈值 |
| $\mathbf c_t^{plan}$ | 计划编码后的条件 token，并入快系统上下文 |
| $\omega_{plan}$ | 计划先验权重，$\omega_{plan}=\eta_t(1-\hat\epsilon_{quant})$ |

### 0.2 算法步骤

**算法 1：QUASAR-ROL 离线训练**
```
输入：已训练 SENSE-ROL 快系统、FP16 MLLM 教师 Q_θ^FP、层敏感度校准集、
      多模态计划/接地数据集 D_plan、语义图快照集、精度配置空间 Π、
      延迟/内存预算 (T_slow, M_max)、共形校准集 {C_π}、安全位宽下限 b_safety
输出：(θ_QAT*, LoRA*, π*_Pareto, h_ξ*, 验证器 Verify*, 计划编码器,
      {τ̂_q^(π)}, 调度表, 开放词表写图门控参数)

1. 初始化：加载 SENSE-ROL 全部模块；初始化量化 MLLM、LoRA 适配器、
   量化误差预测头 h_ξ、计划编码器、验证器、精度调度表
2. 数据准备：D_plan 含 (图像, 语义图, 指令, 计划/实体/可供性/证据)；
   按 SENSE-ROL 质量门控筛选高质样本；构造不同精度配置的校准子集
3. 层敏感度分析：在 C_π 上对每层计算 S_l（Fisher/梯度范数 × 量化扰动），
   对安全相关层（痛点头、碰撞头、验证器、意图关键投影）设 S_l 上浮与 b_l≥b_safety
4. 精度配置搜索：用拉格朗日/动态规划在 Π 上求 Pareto 前沿，得到
   {π_k} 及各自 (C_lat, C_mem, ε_quant 上界)；按 T_slow/M_max 选默认配置
5. 量化感知训练：以 STE 训练 Q_θ 与 LoRA（权重/激活 + KV cache 量化），
   损失 L_QAT = 任务损失 + λ_kl KL(Q_FP || Q_π) + λ_lora||LoRA||
6. 误差预测头训练：h_ξ 预测端到端量化误差与不确定度，监督为校准集上的
   真实任务误差/计划分歧与 ε_quant；输出进入质量向量
7. 验证器训练：学习/规则结合验证实体存在性、空间关系、地图几何一致性、
   安全断言；校准接受/升级/拒绝的误判率
8. 计划编码器训练：将 A_t 编码为 c_t^plan，与 VLA/扩散条件联合微调
9. 开放词表写图：训练语义头与冲突投票机制，校准 η_t 与写图门控阈值 τ_η
10. 逐精度 + 逐语言共形校准：s_i^(π)=ℓ_task+κ ε_quant，取分位 τ̂_q^(π)，
    Bonferroni 校正语言数；FP 阈值不得直接用于低比特配置
11. 生成配置表：
    G0→(π_high 可升级, K_d^0, λ_0, H_c^0)；G1→(π_mid, K_d^0+Δ, 1.5λ_0, H_c^0/2)；
    G2→暂停；G3→仅残余 + 低比特计划冻结；G4→最小风险基元；
    新增 ε_quant/计划冲突触发升级或降级
12. 返回全部参数、Pareto 配置、校准阈值与调度表
```

**算法 2：在线执行（推理）**
```
输入：(o_t,E_t,p_t,PC_t,T_{t-1},A_{t-1},A^{safe}_t,M^{sem}_{t-1},u^{cmd}_t,goal_t)、
      已训练参数、慢系统线程状态 A_last、t_last
1. 语言通道：LID + 多语言 KWS 模糊匹配（<50ms）；命中→安全旁路直接执行
2. 快系统几何层：点云配准 R_ω→(T_t,γ_reg,ε_reg)；语义图更新 M^{sem}_t；
   若 γ_reg<τ_reg 或 c_map<τ_map 触发降级
3. 慢系统触发判断：Trig_t = 新语义实体 ∨ γ_reg<τ_reg ∨ 计划冲突 ∨ p_t^{ood}>τ_ood
   ∨ (t-t_last>Δ_plan)；未触发则复用 A_last 并衰减 ω_plan
4. 触发后：按预算/不确定度选择 (π_t, 级联深度, token 上限)；
   低比特草稿 A_t^lo = Q_{θ,π^-}(I_t,M^{sem}_t,u_t^cmd,H_t)
5. 精度级联验证：Verify(A_t^lo) ∈ {接受, 升级, 拒绝}
   - 接受：A_t ← A_t^lo
   - 升级：Q_{θ,π^+} 复核关键断言；仍拒绝则丢弃并保持上一安全计划
   - 超时：立即返回上一安全计划或 G1 降级，不阻塞控制回路
6. 量化误差估计：h_ξ(z_t^{mllm},π_t)→(ε̂_quant,σ_q)；若 ε̂_quant>τ_q^quant
   或连续拒绝≥k 次 → 升一档位宽重试；再失败 → G1/G2 降级
7. 语义图开放词表更新：若 η_t>τ_η、ε̂_quant<τ_q^quant、几何/时序一致，
   则写入新标签/可供性；与 VLA 语义头冲突按置信度投票并标记不确定
8. 统一感知：c_t^plan=Encode(A_t)；c_t^{vla,map,plan}=F_Θ(V_t,q_t^map,c_t^plan)；
   多源质量 q_t=(sensor,γ_reg,c_map,1-ε̂_quant,η_t)，q̄_t=min_s；设定 g_t
9. 意图与共形：读 z_t,ρ_t；逐语言 + 逐精度共形检查；不达标→澄清/保持
10. 生成配置：查 g_t→(K_d,λ_g,H_c,模式)；慢系统超时/拒绝且无安全计划→G2 保持
11. 引导采样：A^{(K_d)} warm start；Φ_safe 含传感器碰撞、语义图静态障碍
    （权重 ω_m）与计划先验项（权重 ω_plan，仅当计划通过验证）；
    ε̃=ε_ψ−λ_g√(1−ᾱ_k)∇Φ_safe；DDIM 更新
12. 终点验证：GRACE-ROL 认证；失败且 retry<2→λ_g←2λ_g；仍失败→回退 A^{safe}
13. 双速率执行：块内蒸馏头填充 + 时间集成；块间模态翻转检测
14. 滑动更新：A^{safe}←已验证 A_t；M^{sem} 持久化；rosbag2 记录
    /mllm/precision_config、/mllm/quant_error、/mllm/plan_latency、
    /mllm/escalation_count、/mllm/plan_conflict、/mllm/conformal_threshold
15. 安全旁路常并行：急停、D_stop 硬实时；慢系统任何输出不可绕过安全旁路
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 慢系统 MLLM 推理 | $O(C_{MLLM}(\pi_t))$ | $O(M_{weights}(\pi_t)+M_{kv}(b_{kv}))$ | 事件触发，非每帧；混合精度降低位宽与 KV 内存 |
| 精度级联验证 | $O(C_{verify}+r\cdot C_{MLLM}(\pi^+))$ | $O(r\cdot H_{plan})$ | $r$ 为升级次数，期望 $C(\pi^-)+C_{verify}<C(\pi^+)$ |
| 量化误差预测头 | $O(d_z d_h)$ | $O(d_h)$ | 轻量 MLP，与慢系统并行 |
| 计划编码与条件注入 | $O(|A_t| d_p)$ | $O(d_p)$ | 轻量，5–10Hz 快路径可负担 |
| 语义图开放词表写图 | $O(N_{new}d_s)$ | $O(|M^{sem}|d_s)$ | 经门控与投票后增量写入 |
| 快系统 SENSE-ROL 管线 | $O(C_{reg}+C_{vla}+K_d(C_\epsilon+C_{wm}+C_p))$ | $O(|M^{sem}|d_s+H_c d_a)$ | 继承 SENSE-ROL，慢系统异步不阻塞 |
| 单块摊销决策 | 快路径 + $O(p_{trig}\cdot C_{MLLM}(\pi_t)/f_{ctrl})$ | 同 SENSE-ROL + 量化权重池 | $p_{trig}$ 为触发率，$f_{ctrl}$ 为控制频率 |

### 0.4 正确性论证

**引理 8（量化误差传播）**：设每层权重/激活量化误差相对界为 $\epsilon_l^w,\epsilon_l^a$，层误差传播系数为 $\ell_l$，则 $L$ 层网络输出误差满足
$\|f_{\pi}(x)-f(x)\|\le \sum_{l=1}^{L}\ell_l(\epsilon_l^w+\epsilon_l^a)=\epsilon_{quant}(\pi)$。
**证明**：对每层线性/平滑算子做一阶扰动展开，Lipschitz 常数复合给出 $\ell_l$，累加得界；4/8/16 bit 通过位宽给出 $\epsilon_l(b)$ 的单调递减界。

**引理 9（精度分配近似最优性）**：在安全位宽约束 $\{b_l\ge b_{safety}\}$ 下，拉格朗日松弛问题
$\min_\pi\sum_l S_l\epsilon_l(b_l)+\mu C_{lat}(\pi)$ 的最优解是原受约束问题的 Pareto 前沿点；若各层误差-位宽曲线离散凸，则动态规划/贪心得到 $(1+\varepsilon)$-近似。
**证明**：KKT 条件与误差-代价曲线单调性；安全层约束通过固定下界化为子问题；Pareto 前沿枚举给出预算内选择。

**引理 10（量化感知共形覆盖）**：在可交换性假设下，对每个固定精度配置 $\pi$，使用含 $\kappa\hat\epsilon_{quant}(\pi)$ 的非一致性分数校准的阈值 $\hat q_{1-\delta}^{(\pi)}$ 满足
$\Pr[\ell_{task}(\hat y,y;\pi)\le\hat q_{1-\delta}^{(\pi)}]\ge1-\delta$；若同时报告多个语言/精度配置，用 Bonferroni 校正保持族错误率。
**证明**：标准 split conformal 结论对任意固定分数成立；分数显式包含该 $\pi$ 的量化误差项，故阈值随精度自适应，避免 FP 阈值对低比特过松。

**引理 11（量化误差单调降级）**：若 $\hat\epsilon_{quant}$ 是 $\epsilon_{quant}$ 的有效上界估计且随位宽下降而下降，则算法 2 的精度升级/降级触发概率随真实量化误差增大而单调不减，最终执行动作的安全权重 $\omega_{plan}=\eta(1-\hat\epsilon_{quant})$ 单调下降。
**证明**：由触发条件阈值比较与 $\omega_{plan}$ 定义直接得到；当 $\hat\epsilon_{quant}\to1$ 时计划先验权重趋零，系统退化为 SENSE-ROL 反应式执行。

**定理 4（QUASAR-ROL 安全裁决）**：在验证器、共形验证与安全旁路存在下，执行不安全动作的概率满足
$\Pr[\text{unsafe}]\le\Pr_{SENSE}[\text{unsafe}]+\Pr[\text{bad plan accepted}]+\epsilon_{quant}+\epsilon_{verify}+\epsilon_{time}$，其中最后三项分别对应量化误导、验证器漏检与慢系统超时；超时触发保守回退，量化误差增大通过引理 11 降低计划先验权重并提高升级/降级概率。
**证明**：将执行路径分为「无慢系统计划」「计划被接受」「计划被拒绝/超时」三类；第一类由 SENSE-ROL 安全保证覆盖，第二类要求验证器与传感器/地图一致性同时通过，漏检概率计入 $\epsilon_{verify}$，量化导致的错误断言概率计入 $\epsilon_{quant}$；第三类由超时回退与安全旁路覆盖，得总界。

### 0.5 算法设计细节

**慢系统（量化 MLLM）**：
- 输出固定 schema 的结构化计划 $\mathcal A_t$：任务分解 DAG、目标/障碍实体及图像/地图定位、可供性（可通行/可抓取/可开门）、候选路径点、置信度与证据引用；禁止输出底层关节/轮速。
- 精度配置：视觉编码器默认 8/16 bit 以保语义定位；LLM 解码层 4/8 bit 混合；KV cache 4/8 bit；安全相关头与验证器不低于 8 bit；对长上下文语义图查询采用块稀疏 KV 量化。
- 触发与缓存：相同语义图区域与目标重复查询时复用计划；地图/传感器显著变化或新实体出现才重算；每块最多允许一个慢系统请求，超时立即取消。

**混合精度与 QAT**：
- 敏感度 $S_l$ 由任务损失对层参数的 Fisher 信息近似；对语义定位层、空间关系头、安全断言层加权；在 Pareto 前沿中选择满足 $T_{slow},M_{max}$ 的最高质量配置作为默认 $\pi^*$。
- 训练使用 STE、权重/激活量化模拟与 KV cache 量化；FP 教师蒸馏 KL + 任务/接地损失；LoRA 仅补偿量化误差，不改变冻结主干。
- 误差预测头 $h_\xi$ 输入中间隐藏特征、精度配置与输出置信度，输出 $\hat\epsilon_{quant},\sigma_q$，以校准误差与计划分歧监督；不确定度高时自动升级。

**精度级联与验证器**：
- 草稿用低比特 $\pi^-$（如 4 bit 解码）生成紧凑计划；验证器检查：(a) 实体/可供性在当前图像或语义图中可定位；(b) 空间关系与配准几何一致；(c) 不违反安全势/可通行性；(d) 置信度经量化校准。
- 只对关键断言（目标、障碍、方向、安全约束）做高比特复核，非关键描述 token 直接接受；验证失败则升级 $\pi^+$ 或拒绝；连续拒绝触发 G1/G2。
- 验证器本身轻量（规则 + 学习模型，FP16/INT8），其漏检率在离线校准集上估计并计入 $\epsilon_{verify}$。

**开放词表语义图更新**：
- MLLM 新标签仅在 $\eta_t>\tau_\eta$、$\hat\epsilon_{quant}<\tau_q^{quant}$、几何一致时写入；同一体素维护标签分布与时间戳，与 VLA 语义头冲突时按校准置信度投票，低置信标签保留但权重低。
- 计划中提到的实体若在图中不存在，先作为「待验证假设」写入，须当前帧传感器/配准复核后才转为正式语义标签。

**调度与安全**：
- 事件触发调度满足 $\Pr[t_{slow}>T_{slow}^{max}]\le\epsilon_{time}$；若慢系统未返回，快系统继续使用上一安全计划并衰减 $\omega_{plan}$，必要时直接进入 G1。
- 计划先验权重 $\omega_{plan}=\eta_t(1-\hat\epsilon_{quant})$，与 SENSE-ROL 地图权重 $\omega_m=\gamma_{reg}\bar c_{map}$ 相乘/裁剪；计划仅进入 $\mathbf c^{plan}$ 与安全势的稀疏先验项，不覆盖当前传感器碰撞项。
- 语言安全旁路与急停旁路优先级始终高于慢系统，任何 MLLM 输出不得绕过。

### 0.6 联合损失

$$
\mathcal L_{QUASAR}=\mathcal L_{SENSE}+\lambda_{qat}\mathcal L_{QAT}+\lambda_{dist}\mathcal L_{distill}+\lambda_{plan}\mathcal L_{plan}+\lambda_{cal}\mathcal L_{cal}^{quant}+\lambda_{budget}\mathcal L_{budget}
$$

- $\mathcal L_{SENSE}$：SENSE-ROL 全部损失（扩散、引导校准、世界模型、语义图、配准、跨语言对齐、蒸馏等）
- $\mathcal L_{QAT}=\mathcal L_{task}(\pi)+\lambda_{kl}\mathrm{KL}(p_{FP}\|p_{\pi})+\lambda_{lora}\|\Delta\Theta_{LoRA}\|$：量化感知任务损失、FP 教师蒸馏、LoRA 正则
- $\mathcal L_{distill}=\mathcal L_{plan}^{KD}+\mathcal L_{ground}^{KD}$：结构化计划与实体/可供性接地蒸馏
- $\mathcal L_{plan}$：计划 DAG 正确性、实体-图像/地图定位、证据引用一致性
- $\mathcal L_{cal}^{quant}$：量化误差预测校准（分位/排序损失 + 覆盖率惩罚）+ 共形分数一致性
- $\mathcal L_{budget}$：慢系统超时惩罚、升级次数惩罚、平均位宽/内存惩罚

### 0.7 系统架构

```
多语言语音 u^{cmd} ─→ [LID/KWS 旁路] ─→ 安全旁路（最高优先级）
点云 PC_t ─→ [配准 R_ω] ─→ T_t,γ_reg,ε_reg ─→ [语义图更新 M^{sem}_t] ─→ [地图查询 q_t^map]
                              │                                      │
                              └─ γ_reg/c_map 低 → 降级/触发慢系统      │
事件 E_t / 帧 o_t / 本体 p_t ─→ [快系统 VLA F_Θ + LoRA] ←─────────────┘
                                      ↑ c_t^plan
                              ┌───────┴────────┐
                              │ 慢系统触发调度  │←── OOD/新实体/计划冲突/定时
                              └───────┬────────┘
                                      ↓
                    [量化 MLLM Q_{θ,π_t}] ─→ 结构化计划 A_t (DAG/实体/可供性)
                                      │
                    [精度级联 Verify + 量化误差头 h_ξ] ─→ 接受/升级/拒绝/降级
                                      │
                    [开放词表写图门控] ─→ M^{sem} 新标签/可供性
                                      │
                    c_t^{vla,map,plan}=F_Θ(V_t,q_t^map,c_t^plan)
                                      │
                    [世界模型 W / 痛点头 / 扩散去噪] → Φ_safe(传感器+ω_m·地图+ω_plan·计划)
                                      │
                    [引导采样 → 共形验证] ─→ A_t → [双速率执行] → 执行器
                                      │
                    失败/超时/量化误差高 → 升精度/回退 A^{safe}/G2/G4/安全旁路
```

### 0.8 离线训练伪代码

```python
def quasar_rol_offline_training(sense_models, fp_mllm, plan_data,
                                map_snapshots, cfg_space, calib_sets,
                                languages, T_slow=200, M_max=8e9,
                                delta=0.05, b_safety=8):
    # 继承 SENSE-ROL 全部模块
    reg_net, vlm, lora, eps_psi, world_model, pain_head = sense_models
    q_mllm = init_quantized_mllm(fp_mllm, cfg_space[0])
    err_head = init_quant_error_head()
    plan_encoder = init_plan_encoder()
    verifier = init_plan_verifier()
    sem_head = init_open_vocab_semantic_head()
    D_hq = curate_high_quality(plan_data)

    # 1. 层敏感度与 Pareto 精度配置
    sensitivities = estimate_layer_sensitivity(fp_mllm, D_hq)
    pareto_cfgs = search_precision_pareto(
        fp_mllm, sensitivities, cfg_space,
        constraints={"latency": T_slow, "memory": M_max,
                     "min_safety_bits": b_safety})
    base_cfg = select_default_cfg(pareto_cfgs, T_slow, M_max)

    # 2. QAT + LoRA + 计划/接地蒸馏
    for epoch in range(E1):
        for batch in D_hq:
            pi = sample_cfg(pareto_cfgs)  # 多精度联合训练
            y_fp = fp_mllm(batch.image, batch.map, batch.cmd)
            y_q, feats = q_mllm(batch.image, batch.map, batch.cmd, cfg=pi)
            loss = (L_task(y_q, batch)
                    + lam_kl * kl(y_fp.p, y_q.p)
                    + lam_plan * L_plan(y_q.plan, batch)
                    + lam_ground * L_ground(y_q.entities, batch)
                    + lam_lora * lora_norm(lora)
                    + lam_err * L_cal(err_head(feats, pi), batch.quant_err))
            loss.backward(); step()

    # 3. 验证器与计划编码器
    for epoch in range(E2):
        for batch in D_hq:
            A = q_mllm(batch.image, batch.map, batch.cmd, cfg=base_cfg)
            loss_v = L_verify(verifier(A, batch.image, batch.map), batch.verify_label)
            loss_enc = L_encode(plan_encoder(A), batch.plan_emb)
            (loss_v + loss_enc).backward(); step()

    # 4. 逐精度/逐语言量化感知共形校准
    tau_q = {}
    for pi in [base_cfg] + pareto_cfgs:
        for lang in languages:
            scores = [L_task(q_mllm(x, pi), y) + kappa * err_head(x, pi)[0]
                      for x, y in calib_sets[lang]]
            tau_q[(pi, lang)] = conformal_quantile(scores, delta / len(languages))

    # 5. 开放词表写图门控与降级配置表
    write_gate = calibrate_write_gate(sem_head, err_head, D_hq)
    gen_config = make_config_table(pareto_cfgs, base_cfg, tau_q)
    return (q_mllm, lora, err_head, plan_encoder, verifier, sem_head,
            pareto_cfgs, tau_q, write_gate, gen_config)
```

### 0.9 在线执行伪代码

```python
def quasar_rol_online_step(obs, pc, u_cmd, goal, T_prev, A_prev, A_safe,
                           M_sem, A_last, t_last, state):
    ell_hat, conf_lid = lid(u_cmd)
    if fuzzy_kws_match(u_cmd, KWS[conservative_lang(ell_hat, conf_lid)]):
        return safety_bypass()

    # 快系统几何层（继承 SENSE-ROL）
    T_t, gamma_reg, eps_reg = reg_net(pc, M_sem)
    map_conf = gamma_reg * M_sem.avg_confidence()
    if gamma_reg < tau_reg or map_conf < tau_map:
        state.degrade("G1")
    M_sem = update_map(M_sem, T_t(pc), sem_head, obs)
    q_map = query_map(M_sem, intent_guess=goal)

    # 慢系统事件触发
    triggered = (new_entity(obs, M_sem) or gamma_reg < tau_reg
                 or plan_conflict(A_last, obs, M_sem)
                 or state.p_ood > tau_ood
                 or (state.t - t_last) > Delta_plan)
    if triggered:
        pi_lo, pi_hi = schedule_precision(state.budget, state.uncertainty)
        A_lo = q_mllm(obs.image, M_sem, u_cmd, state.history, cfg=pi_lo)
        verdict = verifier(A_lo, obs, M_sem)
        if verdict == "accept":
            A_slow, pi_used = A_lo, pi_lo
        elif verdict == "escalate":
            A_hi = q_mllm(obs.image, M_sem, u_cmd, state.history, cfg=pi_hi)
            if verifier(A_hi, obs, M_sem) == "accept":
                A_slow, pi_used = A_hi, pi_hi
            else:
                A_slow, pi_used = A_last, base_cfg
                state.degrade("G1")
        else:
            A_slow, pi_used = A_last, base_cfg
        if state.t - state.t_req > T_slow:
            A_slow = A_last  # 超时回退，绝不被慢系统阻塞
            state.degrade("G1")
        A_last, t_last = A_slow, state.t

    # 量化误差与开放词表写图门控
    eps_quant, sigma_q = err_head(A_last.tokens, pi_used)
    q_plan = float(A_last.confidence) * (1.0 - min(eps_quant, 1.0))
    if (A_last.confidence > tau_eta and eps_quant < tau_q_quant
            and verify_geometry(A_last, obs, M_sem)):
        M_sem = write_open_vocab(M_sem, A_last, sem_head)
    if eps_quant > tau_q_quant:
        state.request_precision_escalate()
        if state.consecutive_rejects >= K_ESCALATE:
            state.degrade("G2")

    # 统一感知与质量
    c_plan = plan_encoder(A_last)
    c_vla_map_plan = vlm(tokenize(obs, lang_encoder(u_cmd), state.q,
                                  state.history, q_map, c_plan), lora)
    q_bar = min(quality_estimator(obs.sensors).values(), gamma_reg,
                map_conf, 1.0 - eps_quant, q_plan)
    g = degradation_state(q_vec, state.contract_health, state.quant_health,
                          state.plan_health)

    z, rho = intent_head(c_vla_map_plan)
    if rho < tau_z[conservative_lang(ell_hat, conf_lid)]:
        return clarify_or_hold(z, ell_hat)
    if g in ("G2", "G3", "G4"):
        return execute_ladder(g, A_safe)

    K_d, lam_g, H_c = gen_config[g]
    A = warm_start(A_prev, noise_scale=sqrt(1 - alpha_bar[K_d]))
    omega_m = gamma_reg * map_conf
    omega_plan = q_plan if verifier(A_last, obs, M_sem) == "accept" else 0.0
    for retry in range(3):
        for k in range(K_d, 0, -1):
            rollout = world_model.roll(obs, A, horizon=H_c)
            Phi = (lam_p * pain_head(rollout, q_bar)
                   + lam_c * hinge(rollout.collision_margin, d_safe)
                   + omega_m * lam_m * hinge(rollout.map_margin, d_safe)
                   + omega_plan * lam_plan_prior * plan_violation(rollout, A_last)
                   + lam_stale * int(q_bar < tau_q) * mse(A, A_safe))
            eps_tilde = eps_psi(A, k, c_vla_map_plan) \
                - lam_g * sqrt(1 - alpha_bar[k]) * grad(A, Phi)
            A = ddim_step(A, eps_tilde, k)
        if conformal_verify(A, obs):
            break
        lam_g *= 2
    else:
        A = A_safe if still_valid(A_safe) else min_risk_primitive()

    cmd = temporal_ensemble(A, A_prev)
    if mode_flipped(A, A_prev):
        slow_down(); maybe_clarify(z)
    A_safe, A_prev = A, A
    T_prev = T_t
    return cmd  # 块间由 ε_1st 填充
```

### 0.10 异步对齐与部署

- 慢系统在独立推理线程运行，主控制线程只读取最近一次通过验证的 $\mathcal A_{last}$；请求带 deadline，超时立即取消并回退，绝不阻塞 5–10Hz 控制块。
- 精度策略 $\pi_t$ 与 KV cache 位宽按事件动态切换；切换预加载高低比特权重或使用统一权重池的位切片，避免反复加载造成抖动；记录每次切换开销。
- 量化误差头与验证器轻量常驻，结果写入质量向量与 rosbag2；所有慢系统输出带精度配置、校验结果与证据引用，可离线审计。
- 开放词表语义图写入采用异步批处理与时间一致性投票，低置信标签先入「假设层」，经多帧复核后升为正式标签；异常可回滚。
- SENSE-ROL 既有话题与契约层完整保留，扩展话题：/mllm/precision_config、/mllm/quant_error、/mllm/plan_latency、/mllm/escalation_count、/mllm/plan_conflict、/mllm/conformal_threshold。

## 3. 实验设计

### 3.1 消融实验

| 变体 | 慢系统 MLLM | 量化/精度 | 级联验证 | 量化共形 | 预期效果 |
|---|---|---|---|---|---|
| B0 (SENSE-ROL 基线) | 否 | 固定 INT8 VLA | 否 | 否 | 无开放式语义与长程分解 |
| B1 +MLLM (FP16) | 是 | FP16 | 否 | 否 | 语义计划提升，但延迟/内存超预算 |
| B2 +MLLM (固定 INT8) | 是 | 统一 INT8 | 否 | 否 | 可部署，但敏感层误差与置信度失准 |
| B3 +混合精度 | 是 | 层敏感度混合 4/8/16 | 否 | 否 | 降低误差与延迟 Pareto 改善 |
| B4 +级联与量化误差信号 | 是 | 混合精度 | 是 | 否 | 错误计划被拦截，升级带来延迟抖动 |
| B5 (QUASAR-ROL 完整) | 是 | 混合精度自适应 | 是 | 是 | 校准覆盖 + 预算内最佳语义安全 |
| B6 无升级/降级 | 是 | 混合精度 | 否 | 是 | 验证量化误差信号必要性 |
| B7 真机评测 | 是 | 同 B5 | 是 | 是 | 延迟、能耗、真实退化与恢复 |

### 3.2 评估指标

1. 主指标：任务完成率、跨房间导航成功率、开放式目标检索/接地成功率、碰撞率、摔倒/失效次数、能耗
2. 慢系统质量：结构化计划正确率、实体/可供性接地 F1、开放词表新类别发现准确率与误写入率、计划冲突检测率
3. 量化与校准：不同精度下 $\epsilon_{quant}$ 预测误差、置信度校准 ECE、量化感知共形逐精度覆盖率、升级触发率与升级后修复率
4. 级联与实时：慢系统延迟分布、$\Pr[t_{slow}>T_{slow}^{max}]$、超时回退率、升级次数/任务、平均位宽与内存、KV cache 压缩率
5. 泛化：sim→real 成功率下降、OOD 场景下量化误差预测相关性、TTA 与精度调度协同效果
6. 多语言与安全：逐语言意图准确率/共形覆盖率、KWS 命中率（继承 SENSE-ROL）；安全旁路响应 <50ms

### 3.3 实验协议

- 仿真：Isaac Gym 可重构轮足平台 + 多房间语义场景；新增开放式物体/可供性测试集与跨房间指令分解任务；在同一仿真中注入图像退化、点云噪声与地图漂移
- 量化协议：对比 FP16 / INT8 / 4-bit 统一 / 层敏感度混合；在 Jetson Orin 级边缘板测延迟、内存、能耗；用 PTQ 与 QAT+LoRA 对比
- 级联协议：统计草稿接受率、升级路径期望延迟、最坏延迟；验证器漏检/误拒率；模拟 deadline 超时
- 共形协议：按精度配置、语言、场景分组检查覆盖率；对比「用 FP 阈值套低比特」与「逐精度量化感知共形」
- 泛化协议：仿真训练→真机零样本；域随机化（光照、材质、传感器噪声、压缩伪影）；OOD 物体与遮挡
- 多语言协议：普通话/英语/粤语/川话（继承 SENSE-ROL）；真机 2–3 台轮足样机，rosbag2 全链路记录
- 统计：5 种子 × 100 episodes，95% bootstrap CI，Wilcoxon 配对检验；反事实离线回放（强制位宽、关闭升级、注入慢系统延迟 k 帧）

## 4. 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 量化误差估计失真 | 分布偏移下 $\hat\epsilon_{quant}$ 偏离真实误差，低比特计划自信但错误 | 校准集重校准、精度级联验证、模型集成不确定度、保守偏置阈值 | 极端 OOD 下误差预测与验证器同时失效 |
| 精度升级延迟抖动 | 慢系统升级导致超时，阻塞或错过决策窗口 | deadline 取消、上一安全计划回退、异步线程、升级预取、固定预算上限 | 高触发率下平均延迟逼近预算 |
| 验证器漏检 | 验证器未发现 MLLM 错误断言，错误计划进入条件 | 当前帧传感器/地图几何锚点、共形验证、安全旁路、计划权重 $\omega_{plan}$ 裁剪 | 新实体/遮挡场景下的漏检 |
| 开放词表地图污染 | 量化 MLLM 幻觉标签写入语义图并长期残留 | 多帧一致性投票、假设层、置信度与量化误差双门控、图剪枝与回滚 | 长期累积的隐蔽错误标签 |
| 混合精度实现复杂 | 低位宽算子、KV cache 压缩与真机兼容性带来额外工程误差 | 统一算子库、逐层误差审计、仿真回放验证、安全层强制高位宽 | 特定硬件数值不稳定 |
| SENSE-ROL 遗留风险 | 配准漂移、语义标签噪声、TTA 遗忘等 | 全部继承 SENSE-ROL 缓解方案 | 多源同时退化 |

**当前方案最大风险**：量化误差与层敏感度在分布偏移下可能估计失真，使低比特慢系统生成「高置信但错误」的计划或升级触发过晚，从而在延迟预算与语义安全之间同时失守。
<!-- ARTIFACT:END -->