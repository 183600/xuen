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
# SENSE-ROL: Semantic Environment Navigation via Semantic maps, point-cloud rEgistration, and real-world generalization for Online Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 GLIDE-ROL 全部符号（$\mathbf c^{vla}_t, F_\Theta, \mathcal L, e_\lambda^{mul}, A_t, \epsilon_\psi, W, \Phi_{safe}, \lambda_g, K_d, \epsilon_{\psi'}^{1st}, A^{safe}_t, d_{safe}, \tau_{lid}, \delta, \tau_{xl}, d_{kws}$ 等不变），新增：

| 符号 | 解释 |
|---|---|
| $\mathcal M^{sem}_t$ | 语义地图，体素/点集合，每个元素含语义特征、标签、置信度 |
| $(v_i, f_i^{sem}, y_i, c_i)$ | 体素 $v_i$、语义特征 $f_i^{sem}$、语义标签 $y_i$、置信度 $c_i$ |
| $R_\omega$ | 点云配准网络（可微 ICP / 学习注册） |
| $T_t\in SE(3)$ | 时刻 $t$ 的刚体变换（机器人位姿相对于全局图） |
| $\gamma_{reg}, \epsilon_{reg}$ | 配准置信度、注册残差 |
| $\mathbf q^{map}_t$ | 语义图查询特征，按意图 $z_t$ 检索 |
| $\hat d^{map}_{t+i}$ | 语义图中的静态障碍距离（预测未来位置到图中障碍的距离） |
| $\mathcal L_{reg}, \mathcal L_{sem}, \mathcal L_{gen}$ | 注册损失、语义分割损失、泛化损失（域对抗+TTA+不确定性） |
| $\tau_{reg}, \tau_{map}$ | 配准置信度阈值、语义图置信度阈值 |
| $\Delta_{sim2real}$ | 仿真-真实分布偏移度量 |
| $\mathbf c^{vla,map}_t$ | 含语义图条件的扩展 VLA context |
| $\omega_m$ | 地图先验权重，$\omega_m = \gamma_{reg} \cdot \bar c_{map}$ |

### 0.2 算法步骤

**算法 1：SENSE-ROL 离线训练**
```
输入：冻结 VLM Θ_0、LoRA 秩 r、语言集 L、动作块长 H_c、最大去噪步 K_max、
      语义标签集 Y、注册网络 R_ω、域对抗判别器 D_α、实时预算 T_max
输出：(ΔΘ*, ψ*, λ*, ψ'*, W*, R_ω*, D_α*, f_q*, {τ̂_z^{(ℓ)}}, 𝒦^{(ℓ)}, 生成配置表)
1. 初始化：加载 Θ_0（INT8），初始化 LoRA、ε_ψ、W、MLP_p、e_λ^{mul}、f_q、R_ω、D_α、语义头；
   高质量池 D_hq=∅；逐语言校准集 C^{(ℓ)}=∅；语义图空初始化
2. 数据筛选（质量门控，继承 GLIDE-ROL）：对演示/交互库每段，权重 w_i ∝ 1[q̄≥τ_q^{upd}]·1[任务成功]·1[无误执行]；入 D_hq
3. 多语言对齐：InfoNCE 训练 e_λ^{mul}，验证 ‖e(u)−e(u′)‖≤ε_xl
4. VLA 适配：在 D_hq 上 LoRA 微调 F_Θ；联合训练意图头、痛点头、世界模型 W、语义头（预测体素语义标签 y_i）
5. 点云配准训练：在配对点云库上训练 R_ω（L_reg：配准残差最小化 + 位姿一致性）；域对抗 D_α 使 R_ω 对 sim-real 分布不变
6. 扩散策略训练：条件含语义图查询 $\mathbf q^{map}_t$，最小化 L_diff（质量加权）；RL 微调 L_diff^{RL}
7. 蒸馏：ε_ψ → 一步蒸馏头 ε_{ψ'}^{1st}
8. 逐语言共形校准：逐语言取分位得 τ̂_z^{(ℓ)}（Bonferroni）
9. 多语言 KWS：构建 𝒦^{(ℓ)} 与模糊匹配表（<50ms）
10. 生成配置表：G_0→(K_d^0,λ_0,H_c^0)；G_1→(K_d^0+Δ,1.5λ_0,H_c^0/2)；G_2→暂停；G_3→仅残余；G_4→最小风险基元；新增 γ_reg/c_map 降级触发
11. 返回全部参数与配置表
```

**算法 2：在线执行（推理）**
```
输入：(o_t,E_t,p_t,PC_t,T_{t-1},u^{cmd}_t,goal_t,τ_{t-w:t},A_{t-1},A^{safe}_t, M^{sem}_{t-1})、
      已训练参数

1. 语言通道：LID + 多语言 KWS 模糊匹配（<50ms）；命中→安全旁路直接执行
2. 点云配准：R_ω(PC_t, M^{sem}_{t-1})→(T_t, γ_reg, ε_reg)；γ_reg<τ_reg → 降级判断
3. 语义图更新：M^{sem}_t = Update(M^{sem}_{t-1}, T_t(PC_t), F_Θ 语义头)；新点经 VLA 语义头打标签
4. 统一感知：token 化（含语义图查询 $\mathbf q^{map}_t$）→ c^{vla,map}_t=F_Θ(V_t, q^{map}_t)；
   多源质量 q_t^{(s)}（含 γ_reg, c_map），q̄_t=min_s；设定降级状态 g_t
5. 意图：(z_t,ρ_t) 读自 c^{vla,map}_t；逐语言共形检查；不达标→澄清/保持
6. 生成配置：查 g_t→(K_d,λ_g,H_c,模式)；G_2/G_3/G_4→暂停/残余/最小风险基元
7. 引导采样：A^{(K_d)} warm start；for k=K_d,…,1：
      世界模型 W rollout→{ŝ_{t+i}}；Φ_safe = 痛点头 + 碰撞裕度 + 语义图静态障碍 + 低质量陈旧惩罚
      ε̃ = ε_ψ − λ_g√(1−ᾱ_k)∇Φ_safe；DDIM 更新
8. 终点验证：GRACE-ROL 认证；失败且 retry<2 → λ_g←2λ_g 重采样；仍失败→回退 A^{safe}_t
9. 双速率执行：块内 50–100Hz 蒸馏头填充 + 时间集成；块间模态翻转检测
10. 滑动更新：A^{safe}_t←已验证 A_t；M^{sem}_t 持久化；rosbag2 记录 /semantic_map/*, /registration/*, /gen/* 指标
11. 安全旁路常并行：急停、D_stop 硬实时
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 点云配准 $R_\omega$ | $O(C_{reg})$ | $O(N_{pc} d_{pc})$ | 可微 ICP / 学习注册，非每帧必做 |
| 语义图更新 | $O(N_{new} d_s)$ | $O(|\mathcal M^{sem}| d_s)$ | 增量插入，空间随环境规模增长 |
| 语义图查询 | $O(\log |\mathcal M^{sem}|)$ | $O(d_s)$ | 八叉树/哈希体素空间索引 |
| VLA 骨干前向（含图条件） | $O(C_{vla})$ | $O(N_c d_c)$ | INT8+LoRA，5–10Hz |
| 引导去噪全程 | $O(K_d(C_\epsilon+C_{wm}+C_p))$ | $O(H_c d_a)$ | $K_d\le4$ |
| 单块决策总计 | $O(C_{reg}+C_{vla}+K_d(C_\epsilon+C_{wm}+C_p)+C_v)$ | $O(|\mathcal M^{sem}| d_s + H_c d_a)$ | 注册与图更新可异步，不阻塞决策 |

### 0.4 正确性论证

**引理 5（语义图一致性）**：若注册网络 $R_\omega$ 在支撑集上 $\epsilon_{reg}$-准确（$\|T_t - T_t^*\|\le\epsilon_{reg}$），且 VLA 语义头在已见标签上 $\epsilon_{sem}$-准确，则语义图中任意体素的语义-几何对应错误 $\le O(\epsilon_{reg} + \epsilon_{sem})$。

**证明**：注册误差 $\epsilon_{reg}$ 导致点云置换误差，语义头误差 $\epsilon_{sem}$ 导致标签噪声，两者独立叠加，得上界。

**引理 6（泛化界）**：在仿真-真实分布偏移 $\Delta_{sim2real}$ 下，SENSE-ROL 的任务成功率下界 $\ge 1 - \delta - O(\Delta_{sim2real} + \epsilon_{reg} + \epsilon_{sem})$，其中 $\delta$ 为共形验证显著性。

**证明**：域对抗 + TTA 将分布偏移压到 $\Delta_{sim2real}$ 量级；注册与语义误差经引理 5 线性传播；共形验证提供 $1-\delta$ 的覆盖保证；三者结合得下界。

**引理 7（地图先验加权安全）**：设地图先验权重 $\omega_m = \gamma_{reg} \cdot \bar c_{map}$，则扩散策略基于地图的碰撞项期望误差 $\le O((1-\omega_m)\epsilon_{sensor} + \omega_m(\epsilon_{reg}+\epsilon_{sem}))$；$\omega_m\to0$ 时退化为纯当前传感器反应，保证不因地图错误而盲目碰撞。

**证明**：$\omega_m$ 是配准置信度与图置信度的乘积，置信度低时自动降低地图先验依赖，回退到当前帧传感器。

**定理 3（SENSE-ROL 安全三重保险）**：执行不安全动作的概率
$\Pr[\text{unsafe}]\le\epsilon_q+(1-\epsilon_q)\big[\Pr_{guided}+2\delta_v+p_{fb}+\epsilon_{reg}+\epsilon_{sem}\big]$
其中 $\Pr_{guided}$ 由引导系数与当前传感器碰撞项主导，$\epsilon_{reg}+\epsilon_{sem}$ 为语义图引入的额外风险，置信度加权使其受 $\omega_m$ 控制。

### 0.5 算法设计细节

**语义建图模块**：
- 体素化点云，每个体素维护语义特征均值、标签投票、置信度、更新时间戳
- 语义标签来自 VLA 语义头（可学习，与意图头共享骨干）
- 图剪枝：远离机器人当前位置 $d>D_{prune}$ 且长时间未更新的体素降精度或移除

**点云配准模块**：
- $R_\omega$：可微 ICP（点到平面误差）或 PointNetLK 风格学习注册
- 输入：当前点云 $PC_t$、全局语义图下采样点；输出 $T_t\in SE(3)$、$\gamma_{reg}$、$\epsilon_{reg}$
- 配准失败（$\gamma_{reg}<\tau_{reg}$ 或 $\epsilon_{reg}>\epsilon_{reg}^{max}$）时保留上一帧 $T_{t-1}$ 并标记地图不可信

**真实世界泛化模块**：
- 域对抗：判别器 $D_\alpha$ 区分 sim/real 特征，$R_\omega$ 与 VLA 投影头通过梯度反转层对抗训练
- 测试时自适应（TTA）：真机部署后，对高置信度样本进行少步 entropy minimization 更新 $R_\omega$ 与 VLA 投影头
- 不确定性加权：MC Dropout 或集成估计预测方差，方差大时降低地图先验权重 $\omega_m$

**扩散策略与安全势**：
- 条件 $\mathbf c^{vla,map}_t$ 含语义图查询，使「已知可通行区域」进入动作生成
- $\Phi_{safe}$ 新增语义图静态障碍 hinge 项，与当前传感器动态障碍项并行
- 置信度加权：$\Phi_{safe}^{map} = \omega_m \cdot \Phi_{safe}^{map,static}$，$\omega_m=\gamma_{reg}\bar c_{map}$

### 0.6 联合损失

$$
\mathcal L=\mathcal L_{GLIDE}+\lambda_{reg}\mathcal L_{reg}+\lambda_{sem}\mathcal L_{sem}+\lambda_{gen}\mathcal L_{gen}
$$

- $\mathcal L_{GLIDE}$：GLIDE-ROL 联合损失（扩散、引导校准、世界模型、跨语言对齐、蒸馏等）
- $\mathcal L_{reg}=\mathbb E[\|T_t-T_t^*\|^2 + \epsilon_{reg}]$：配准位姿与残差监督
- $\mathcal L_{sem}=\mathbb E[\text{CE}(y_i, \hat y_i)]$：语义分割/体素标签监督
- $\mathcal L_{gen}=\mathcal L_{adv}+\mathcal L_{tta}+\mathcal L_{unc}$：域对抗 + 测试时自适应 + 不确定性加权

### 0.7 系统架构

```
多语言语音 u^{cmd} ──→ [LID/KWS 旁路] ──→ 安全旁路
点云 PC_t ──→ [点云配准 R_ω] ──→ T_t, γ_reg, ε_reg ──→ [语义图更新] ──→ M^{sem}_t
                                      │                           │
                                      └─→ γ_reg < τ_reg → 降级    └─→ [语义图查询 q^{map}_t] ──┐
事件 E_t / 帧 o_t / 本体 p_t ──→ [VLA 骨干 F_Θ+LoRA] ──→ c^{vla,map}_t ──→ [意图头] ──┐
                                                              │                     │
                                                              ├─→ [痛点头] ──┐      │
                                                              ├─→ [世界模型 W]──┤      │
                                                              └─→ [扩散条件] ──┘      │
[引导采样 ε̃=ε_ψ−λ_g√(1−ᾱ_k)∇(Φ_{safe,sensor}+ω_m·Φ_{safe,map})] ──→ A^{(0)} ──→ [共形验证] ──→ A_t
                                                     │                    └失败→重试/回退
[一步蒸馏头] ──→ 50–100Hz 填充 ──→ 执行器
[域对抗 D_α / TTA / 不确定性 ω_m] ──→ 真实世界泛化层（与主管线并行）
```

### 0.8 离线训练伪代码

```python
def sense_rol_offline_training(demos, pair_corpus, calib_sets, languages,
                               pc_pairs, sim_real_pairs, r=16, K_max=4, delta=0.05):
    vlm = load_frozen_vlm(int8=True)
    lora = LoRAAdapter(r=r)
    eps_psi = init_denoiser()
    world_model = init_world_model()
    pain_head = init_pain_head(with_quality=True)
    lang_encoder = pretrain_multilingual(pair_corpus, loss=infonce_hard_negatives)
    quality_estimator = init_quality_estimator()
    reg_net = init_registration_net()          # R_ω
    domain_disc = init_domain_discriminator()  # D_α
    semantic_head = init_semantic_head()       # 体素语义标签
    D_hq = curate_high_quality(demos, tau_q_upd)

    # 阶段 1：VLA + 语义头 + 配准网络
    for epoch in range(E1):
        for batch in D_hq:
            tokens = tokenize(batch.events, batch.frames, batch.proprio,
                              batch.quality, batch.h_cmd, batch.history, batch.map_query)
            c_vla_map = vlm(tokens, lora)
            z, rho = intent_head(c_vla_map)
            y_hat = semantic_head(c_vla_map, batch.voxels)
            loss = (ce(z, batch.z) + brier(rho) + L_wm(world_model, batch)
                    + L_cal(pain_head, batch)
                    + lambda_sem * ce(y_hat, batch.voxel_labels)
                    + w_quality(batch.q_bar) * mse(eps_psi(...), batch.noise))
            # 域对抗（sim/real 点云对）
            loss_adv = domain_adversarial_loss(reg_net, domain_disc, sim_real_pairs)
            (loss + lambda_adv * loss_adv).backward(); step()

    # 阶段 2：扩散策略 RL（条件含语义图查询）
    for epoch in range(E2):
        for traj in high_quality_rollouts(env, guided_sampler_with_map):
            A = advantage(traj)
            loss = (torch.exp(A / beta) * int(traj.q_bar >= tau_q_upd)
                    * mse(eps_psi(traj.A_noisy, traj.c_vla_map), traj.noise)).mean()
            loss.backward(); step()

    eps_1st = distill(eps_psi, steps=[1])
    tau_z = {l: conformal_quantile(calib_sets[l], delta / len(languages))
             for l in languages}
    kws = build_multilingual_kws(languages, max_edit_dist=2)
    gen_config = {"G0": (4, lam0, 16), "G1": (4, 1.5 * lam0, 8),
                  "G2": "suspend", "G3": "residual_only", "G4": "min_risk"}
    return (vlm, lora, eps_psi, eps_1st, world_model, pain_head,
            lang_encoder, quality_estimator, reg_net, domain_disc,
            semantic_head, tau_z, kws, gen_config)
```

### 0.9 在线执行伪代码

```python
def sense_rol_online_step(obs, pc, u_cmd, goal, T_prev, A_prev, A_safe, M_sem, state):
    ell_hat, conf_lid = lid(u_cmd)
    if fuzzy_kws_match(u_cmd, KWS[conservative_lang(ell_hat, conf_lid)]):
        return safety_bypass()

    # 点云配准
    T_t, gamma_reg, eps_reg = reg_net(pc, M_sem)
    map_conf = gamma_reg * M_sem.avg_confidence()
    if gamma_reg < tau_reg or map_conf < tau_map:
        state.degrade("G1")  # 注册不可信，降级

    # 语义图更新
    M_sem = update_map(M_sem, T_t(pc), semantic_head, obs)
    q_map = query_map(M_sem, intent_guess=goal)  # 按目标检索相关语义区域

    h_cmd = lang_encoder(u_cmd)
    c_vla_map = vlm(tokenize(obs, h_cmd, state.q, state.history, q_map), lora)
    q_bar = min(quality_estimator(obs.sensors).values(), gamma_reg, map_conf)
    g = degradation_state(q_vec, state.contract_health)

    z, rho = intent_head(c_vla_map)
    if rho < tau_z[conservative_lang(ell_hat, conf_lid)]:
        return clarify_or_hold(z, ell_hat)
    if g in ("G2", "G3", "G4"):
        return execute_ladder(g, A_safe)

    K_d, lam_g, H_c = gen_config[g]
    A = warm_start(A_prev, noise_scale=sqrt(1 - alpha_bar[K_d]))
    omega_m = gamma_reg * map_conf
    for retry in range(3):
        for k in range(K_d, 0, -1):
            rollout = world_model.roll(obs, A, horizon=H_c)
            Phi = (lam_p * pain_head(rollout, q_bar)
                   + lam_c * hinge(rollout.collision_margin, d_safe)
                   + omega_m * lam_m * hinge(rollout.map_margin, d_safe)  # 语义图静态障碍
                   + lam_stale * int(q_bar < tau_q) * mse(A, A_safe))
            eps_tilde = eps_psi(A, k, c_vla_map) \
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

- 语义建图与点云配准按需异步（非每帧必做），与 5–10Hz 块级决策并行；配准结果缓存供下一块使用
- 语义图采用哈希体素/八叉树索引，查询 $O(\log N)$，空间随环境规模线性增长，超限触发图剪枝
- 域对抗与 TTA 在独立线程运行，仅在高置信度时更新参数，避免灾难性遗忘
- rosbag2 扩展话题：/semantic_map/update_rate、/registration/residual、/registration/confidence、/map/confidence、/gen/uncertainty
- GLIDE-ROL 既有话题与契约层完整保留

## 3. 实验设计

### 3.1 消融实验

| 变体 | 语义图 | 点云配准 | 泛化模块 | 引导 | 预期效果 |
|---|---|---|---|---|---|
| B0 (GLIDE-ROL 基线) | 否 | 否 | 否 | 是 | 纯反应式，无长时空间记忆 |
| B1 +语义图 | 是 | 否 | 否 | 是 | 长时语义先验，但地图可能撕裂 |
| B2 +配准 | 是 | 是 | 否 | 是 | 地图一致性，注册残差作为质量信号 |
| B3 +泛化 | 是 | 是 | 是 | 是 | sim-real 迁移，分布偏移下安全降级 |
| B4 (SENSE-ROL 完整) | 是 | 是 | 是 | 是 | 四位一体协同 |
| B5 置信度消融 | 是（固定 ω_m=1） | 是 | 是 | 是 | 验证置信度加权必要性 |
| B6 真机评测 | 同 B4 | 是 | 是 | 是 | Δ_sr、rosbag2 全链路记录 |

### 3.2 评估指标

1. 主指标：任务完成率、跨房间导航成功率（需地图记忆）、回环重识别率、能耗、摔倒/失效次数
2. 语义图与配准：地图语义准确率（人工标注 GT）、配准残差 $\epsilon_{reg}$、配准置信度 $\gamma_{reg}$ 分布、地图更新频率、查询延迟
3. 扩散/引导：碰撞率（有/无语义图先验）、模态覆盖率、$K_d$–预算–成功率 Pareto 前沿
4. 泛化：sim→real 成功率下降幅度、域对抗前后分布对齐度（MMD）、TTA 收敛步数、不确定性与实际误差相关系数
5. 多语言：逐语言意图准确率、共形覆盖率、KWS 命中率（继承 GLIDE-ROL）
6. 实时：块生成时长、配准时延、$\Pr[t>T_{max}]$、安全旁路 <50ms

### 3.3 实验协议

- 仿真：Isaac Gym 可重构轮足平台 + 大规模语义场景（多房间、动态障碍物）；新增跨房间导航协议（目标在当前视野外，需基于语义图规划）
- 点云配准协议：注入里程计漂移、点云稀疏/噪声、动态遮挡；评估 $\epsilon_{reg}$ 与 $\gamma_{reg}$
- 泛化协议：仿真训练→真机零样本迁移；域随机化（光照、材质、传感器噪声）对比；TTA 在线适配对比
- 多语言协议：继承 GLIDE-ROL（普通话/英语/粤语/川话）
- 实时协议：Jetson Orin 级边缘板，$T_{max}\in\{10,15,20\}$ms
- 统计：5 种子 × 100 episodes，95% bootstrap CI，Wilcoxon 配对检验
- 真机：2–3 台轮足样机，rosbag2 全链路记录，离线回放与反事实（配准延迟 $k$ 帧 / 地图置信度下调）评估

## 4. 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 配准失败/漂移 | 语义图与真实世界错位→基于错误地图生成碰撞动作 | 置信度加权 $\omega_m=\gamma_{reg}\bar c_{map}$、当前帧传感器作为锚点、配准失败保留上一帧位姿 | 极端纹理缺乏/动态场景下配准持续失败 |
| 语义标签噪声 | VLA 误标签污染地图，后续决策基于错误语义 | 语义头置信度低时不写入图、图剪枝与时间一致性投票、少样本纠错 | 长期累积的错误标签难以自清除 |
| 地图规模与内存 | 大规模环境下语义图体素数爆炸 | 哈希体素/八叉树、距离剪枝、降精度存储 | 超大环境下查询延迟上升 |
| 测试时自适应遗忘 | TTA 在真实部署中更新错误参数 | 仅高置信度样本更新、参数 EMA 平滑、回滚机制 | 长尾场景下自适应失效 |
| 动态语义图 | 移动障碍物（人、车）在静态语义图中的时效性 | 动态体素时间戳与过期移除、与当前传感器动态避障并行 | 高速动态障碍物预测误差 |
| GLIDE-ROL 遗留风险 | 扩散校准漂移、多语言数据稀缺等 | 全部继承 GLIDE-ROL 缓解方案 | 多源同时退化 |

**当前方案最大风险**：语义建图依赖点云配准的精度，配准失败或漂移会使语义图与真实世界错位，导致扩散策略基于错误的地图先验生成碰撞动作；语义图置信度与配准置信度的联合校准在分布偏移下未解决，必须以当前帧传感器作为「地面真理锚点」并按置信度动态加权地图先验。
<!-- ARTIFACT:END -->