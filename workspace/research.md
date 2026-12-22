# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：碰撞检测 / 实例分割 / 同步定位与建图）

> 检索日期：2026-12-22。本轮承接 QUASAR-ROL 的全部积累（双速率 MLLM、精度级联、量化感知共形、开放词表语义图），提出 **SLAM-ROBUST：Spatial-Linguistic-Adaptive Multi-modal Mapping with Instance-aware Collision Avoidance for Online Robust locomotion**。核心主张：QUASAR-ROL 的慢系统计划是「语义-地图导向」的，却在动态物体、实例级碰撞与同步定位误差上不够稳健；本轮把 **实例分割** 作为「即时碰撞」检测的像素级锚点，把 **同步定位与建图** 作为「全局一致」约束，把 **碰撞检测** 升级为「时空-实例-语义」三层保险，形成「当前帧实例障碍 → 同步SLAM全局约束 → 语义图规划 → 保守碰撞回避」的递进式安全链路，使机器人在人员密集、快速动态环境下也能安全执行开放指令。

**直觉解释（先给画面，再给定义）**：
- **实例分割**：每一帧 RGB 图像都「切成像素」，像素被标记为「水龙头」「行人」「可通行地面」；这些标签不只是「类别」，更带像素坐标，让机器人知道「水龙头」恰好在前方 0.8 米、左侧 0.3 米；实例分割是「瞬间的、像素级的碰撞警报器」。
- **同步定位与建图**：机器人不满意「我当前在哪儿」的答案，它会「同时」问多个传感器——里程计、视觉里程计、LiDAR、IMU——并把所有答案「拼成一幅画》；拼图时如果哪张子图和其它子图不对齐，就会「报警」——这就是「同步SLAM」的魂：「不对齐，就不要相信」。
- **碰撞检测**：传统碰撞是「等 Distance」的缓冲球——只要障碍物在半径 0.5 米内，就说「可能撞」；而本轮的碰撞检测是「层层递进」的防护：**像素碰撞**（实例分割+局部避让）→**几何碰撞**（点云+语义图几何）→**全局碰撞**（同步SLAM+全局一致性）；越往后保护越全局，越往前响应越快。

**本轮动机**：
- QUASAR-ROL 依赖语义图与点云配准的「宏观一致性」，但在快速动态场景（行人穿梭、轻物抖动）中，实例级的「像素碰撞」检测不足，可能在配准前发生碰撞。
- 同步定位与建图为 SLAM 链路提供「全局一致性锚点」，可纠正里程计漂移、纠正语义图因配准漂移产生的「幻觉障碍」；SLAM 置信度可直接进入质量向量 $q_t$，与量化误差、配准置信度形成「三位一体」的可信度评估。
- 实例分割+碰撞检测可在像素级提前规划「绕行路径」，并注入扩散策略的「安全势 $\Phi_{safe}$」，形成「感知-规划-执行」的闭环。

**本轮核心判断**：
1. **实例分割作为瞬时碰撞锚点**：每帧 RGB 通过 Mask2Former/RLE 提取实例 $\{\mathcal I_{t,i}\}$；实例类目映射到 VLA 共享 token 空间 $\mathcal T^{inst}$；像素到 3D 通过深度/点云投影，形成 $\mathcal P_{safe,t} = \{ (p_j, d^{inst}_j, m_j) \}_{j\in\mathcal I}$；若任意像素 $m_j=1$ 且 $d^{inst}_j < d_{safe}$，立即触发「像素碰撞模式」→局部避让基元。
2. **同步定位与建ق作为全局一致器**：SLAM 滀卡尔曼 $\{\mu^{ SLAM }, \Sigma^{ SLAM }\}$ 同步融合里程计、视觉、 LiDAR；若 $\|\mu - \hat\mu_{map}\| > \tau_{SLAM}$ 或 $\text{tr}(\Sigma)$ 突增，标记为「全局不一致」；SLAM 置信度 $\gamma_{SLAM}$ 进入 $q_t$，供 QUASAR-ROL 的降级判断。
3. **时空-实例-语义碰撞检测**：$\Phi_{safe}$ 新增三层项：$\Phi_{pixel}$（实例+深度违约惩罚）、$\Phi_{geom}$（点云/语义图几何）、$\Phi_{global}$（SLAM 全局一致）；权重 $\omega_{pixel}(t)$ 随 $\min(\gamma_{SLAM}, \gamma_{reg})$ 动态调节，实现「全局不稳定时，优先像素保险」。
4. **实例-语义联合写图**：若实例 $\mathcal I_{t,i}$ 类目为「人」且 $\gamma_{inst}>0.9$，写入动态体素 $\{\mathcal B^{(dyn)}_t\}$；语义图 $\mathcal M^{sem}_t$ 维护「静态/动态」标签，规划时避让动态障碍；若 SLAM 检测到该体素位置被「反复撞板」则标记为「可移动」→可通行。
5. **精度-实例-共形闭环**：低比特慢系统 $\pi^-$ 生成的计划若与实例障碍冲突，$Verify(\cdot)$ 需通过「实例-代数」检查；若 $\hat\epsilon_{quant}$ 高或 $\gamma_{SLAM}$ 差、实例检测 OOD，触发「精度+置信度联合升级」或「G4 最小风险基元」。

**形式化框架（全新编号 119–135）**：
119. **实例分割**：$\mathcal I_t = \{(\tilde p_{t,k}, m_{t,k}, c_{t,k})\}_{k=1}^{K_t}$，$\tilde p_{t,k}\in\mathbb R^2$ 为像素坐标，$m_{t,k}\in\{0,1\}$ 为分割掩码，$c_{t,k}\in\mathcal Y_{inst}$ 为实例类别。
120. **实例-语义映射**：$\mathcal T^{inst}: \mathcal Y_{inst}\to\mathcal T_{VLA}$，将实例类目映射到 VLA 统一 token 空间，实现「实例语义桥接」。
121. **像素-3D 投影**：$\mathcal P_{safe,t} = \mathrm{Project}(\mathcal I_t, PC_t, \mathcal M^{sem}_{t-1})$，得到 $\{p_j, d^{inst}_j, m_j\}$；$d^{inst}_j$ 为深度估计，$m_j$ 为碰撞命中标记。
122. **同步SLAM 状态**：$\mathcal S^{SLAM}_t=(\mu_t, \Sigma_t)$ 为卡尔曼状态与协方差；$\gamma_{SLAM,t} = 1 - \mathrm{tr}(\Sigma_t)/\mathrm{tr}(\Sigma_0)$ 为置信度。
123. **全局一致性检验**：$\chi_t = \mathbf{1}\big[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma\big]$；若 $\chi_t=1$，进入降级；$\gamma_{SLAM}$ 进入 $q_t$。
124. **时空碰撞势**：$\Phi_{safe} = \lambda_p \Phi_{pixel} + \lambda_g \Phi_{geom} + \lambda_s \Phi_{global}$，其中：
   - $\Phi_{pixel} = \sum_j \max(0, d_{safe} - d^{inst}_j) \cdot m_j$；
   - $\Phi_{geom} = \sum_i \max(0, d_{safe} - \hat d^{map}_i)$（继承 SENSE-ROL）；
   - $\Phi_{global} = \| \mu_t - \hat\mu_{map,t}\|^2 + \mathrm{tr}(\Sigma_t)$。
125. **实例-几何融合权重**：$\omega_{pixel}(t) = \min(\gamma_{SLAM,t}, \gamma_{reg}, 1-\hat\epsilon_{quant})$；$\omega_{geom}(t) = \gamma_{reg}\bar c_{map}$；$\omega_{global}(t) = \gamma_{SLAM}$。
126. **动态障碍图**：$\mathcal B^{dyn}_t = \{ (b_k, v_k, \tau_k) \}$，动态体素、速度、存活时刻；若 $\gamma_{SLAM}$ 低则清空 $\mathcal B^{dyn}_t$ 以防误判。
127. **实例冲突验证**：$\mathrm{Verify}_{inst}(A)$ 检查计划 $\mathcal A$ 中每条轨迹 $\tau$ 是否与 $\mathcal P_{safe,t}$ 交叉；若交叉且 $\omega_{pixel}>\tau_{pixel}$，返回「升级」或「拒绝」。
128. **降级映射扩展**：若 $\gamma_{SLAM}<\tau_{SLAM}$ 或实例检测 $\mathrm{mAP}<0.5$，触发 $G_{SLAM}$ → 仅保留传感器本地碰撞检测，静止。
129. **量化感知实例共形**：$s_i^{(\pi,inst)} = \ell_{task} + \kappa\epsilon_{quant} + \beta(1-\mathrm{mAP})$；阈值 $\hat q_{1-\delta}^{(\pi,inst)}$ 保证像素级碰撞检测在低比特下仍具备有效覆盖。
130. **联合损失**：$\mathcal L = \mathcal L_{QUASAR} + \lambda_{slam}\mathcal L_{slam} + \lambda_{inst}\mathcal L_{inst} + \lambda_{sync}\mathcal L_{sync-consist}$；其中 $\mathcal L_{sync-consist} = \|\mu_t - \hat\mu_{map}\|^2$ 约束全局一致性。
131. **实例写入策略**：若 $c_{inst}>\tau_c$ 且 $d^{inst}<d_{safe}$，写入 $\mathcal B^{dyn}$；若 5 帧内 $\mathcal B^{dyn}_t$ 中 $>80\%$ 点云检测不到，标记为「消失」并删除；SLAM 置信度低时暂停写入。
132. **精度-实例调度**：事件触发 $\Gamma = \mathbf{1}[\chi_t=1] + \mathbf{1}[\mathrm{mAP}_{inst}<\tau_{mAP}] + \mathbf{1}[|\gamma_{SLAM}-\gamma_{prev}|>\Delta_\gamma]$；若 $\Gamma=1$，切换至 $\pi^+$ 或 $G_{SLAM}$。
133. **评测扩展**：rosbag2 增记 /slam/confidence、/instance/mAP、/instance/collision_pixels、/collision/pixel_depth_violation、/sync/chi_flag；反事实：若实例检测延迟 $k$ 帧/SLAM 置信度下调 $\Delta c$，碰撞率如何变化？
134. **推理时延模型**：$T_{total} \approx \max(T_{reg}, T_{inst}, T_{SLAM}) + T_{QUASAR}$；实例分割 $T_{inst}\approx 30-50$ms（YOLOv8），SLAM $T_{SLAM}\approx 20-40$ms（ORB-SLAM3），与 QUASAR-ROL 串行或并行构成可调架构。
135. **风险界**：在高 OMR（Object Motion Rate）环境下，实例分割的时序错位可能导致「漂移的像素碰撞误报」；若 SLAM 与配准同时失效，$\Phi_{safe}$ 降至仅剩传感器距离，触发 $G_{SLAM}$。

**下轮遗留**：
- 实例分割的实时性能与低功耗部署（边缘AI芯片下的 INT8/YOLO5s）；
- SLAM-地图-语义图的「一致性融合」器设计：如何把 SLAM 位姿的「概率不确定性」注入地图的几何占据概率？
- 动态障碍物在实例分割与SLAM中的「时序对齐」：帧率差异如何产生「幻影碰撞」或「漏报碰撞」？
- 跨模态 token 空间的「实例-语义-规划」桥接：实例 token 与 VLA 计划 token 如何共存而不冲突？
- 级联触发的「惯性保持」策略：SLAM 降级后如何优雅地从「全局规划」回退到「局部躲闪」？
- 真实人机交互：若机器人检测到「行人意图」冲突，如何用自然语言表达「让开」？

**本轮最大风险**：实例分割与同步SLAM的时序错位（比如实例分割是30fps、SLAM是10fps），可能导致「全局认为安全、局部危险」的误判；若此时量化误差又高，QUASAR-ROL 的精度升级也可能因延迟被迫使用保守的 G4 基元，长此以往削弱任务完成能力；必需在硬件上实现「实例→SLAM→地图」的「零拷贝同步通道」，确保时序一致。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# SLAM-ROBUST: Spatial-Linguistic-Adaptive Multi-modal Mapping with Instance-aware Collision Avoidance for Online Robust Locomotion

## 0. 算法正式定义

### 0.1 符号定义扩展

继承 QUASAR-ROL 全部符号 ($\mathcal M^{sem}_t, R_\omega, T_t, \gamma_{reg}, \epsilon_{reg}, \mathbf q^{map}_t, \omega_m, \tau_{reg}, \tau_{map}, \Delta_{sim2real}, F_\Theta, \mathbf c^{vla,map}_t, \mathcal L_{QUASAR}, A_t, \epsilon_\psi, W, \Phi_{safe}, \lambda_g, K_d, \epsilon_{\psi'}^{1st}, A^{safe}_t, d_{safe}, \delta, \tau_{xl}, d_{kws}, \pi_t, \mathcal Q_{\theta,\pi_t}, \eta_t, \hat\epsilon_{quant}, \omega_{plan}$ 等不变），新增：

| 符号 | 解释 |
|---|---|
| $\mathcal I_t = \{(\tilde p_{t,k}, m_{t,k}, c_{t,k})\}_{k=1}^{K_t}$ | 实例分割：像素坐标、掩码、类别 |
| $\mathcal T^{inst}$ | 实例类别到 VLA token 空间的映射函数 |
| $\mathcal P_{safe,t} = \{ (p_j, d^{inst}_j, m_j) \}_{j\in\mathcal I}$ | 像素-3D 投影后的安全点云 |
| $\mathcal S^{SLAM}_t=(\mu_t, \Sigma_t)$ | 同步SLAM卡尔曼状态与协方差 |
| $\gamma_{SLAM,t}$ | SLAM置信度 |
| $\chi_t = \mathbf{1}\big[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma\big]$ | 全局一致性检验指示位 |
| $\Phi_{pixel}$ | 像素级碰撞势 |
| $\Phi_{geom}$ | 几何碰撞势 |
| $\Phi_{global}$ | 全局一致碰撞势 |
| $\omega_{pixel}(t), \omega_{geom}(t), \omega_{global}(t)$ | 三层碰撞势权重 |
| $\mathcal B^{dyn}_t = \{ (b_k, v_k, \tau_k) \}$ | 动态障碍物集合 |
| $\mathrm{Verify}_{inst}(A)$ | 实例冲突验证器 |
| $G_{SLAM}$ | SLAM 降级模式 |
| $\mathrm{mAP}_{inst}$ | 实例分割均场平均精度 |
| $\tau_c, \tau_{mAP}$ | 实例置信度阈值、mAP阈值 |
| $\mathcal L_{slam}, \mathcal L_{inst}, \mathcal L_{sync-consist}$ | SLAM损失、实例分割损失、同步一致性损失 |

### 0.2 算法步骤

**算法 1：SLAM-ROBUST 离线训练**
```
输入：已训练 QUASAR-ROL 快系统、实例分割模型 M_{inst}, SLAM 特征提取网络 F_{slam},
      同步数据集 D_{sync}(包含 RGB、LiDAR、里程计、全局 poses), 延迟/内存预算
输出：$\theta_{inst}^*, F_{slam}^*, \mathcal T^{inst}, \lambda_{pixel}, \lambda_{geom}, \lambda_{global}, G_{slam}$

1. 实例分割-语义桥接训练：
   - 在公共语义实例数据集 COCO-LVIS 上训练 M_{inst}；
   - 同步学习 $\mathcal T^{inst}: Y_{inst}\to T_{VLA}$，使实例类别可通过 VLA token 被查询。

2. 同步SLAM特征对齐：
   - 冻结 M_{inst}$ 与 VLA 骨干；
   - 训练 $F_{slam}$ 将里程计轨迹 $\xi_{odo}$ 与 SLAM 位姿 $\mu_{slam}$ 在全局 pose 上对齐；
   - 损失 $\mathcal L_{sync} = \|\mu_{slam} - \hat\mu_{global}\|^2 + \beta Var(\mu)$。

3. 三层碰撞势权重学习：
   - 收集轨迹数据，在每个时间步标记 $\Phi_{pixel}, \Phi_{geom}, \Phi_{global}$；
   - 通过梯度下降学习 $\lambda_p, \lambda_g, \lambda_s$ 使得 $\Phi_{safe}$ 在人类演示的碰撞回避轨迹上尽量小。

4. 降级策略校准：
   - 在 OOD 场景仿真中注入实例漂移、SLAM 抖动；
   - 收集 $\chi_t=1$ 时的正确降级决策，学习 $G_{slam}$ 模式（仅传感器距离 + 低速缓行）。

5. 实例-同步共形校准：
   - 构造 $s_i^{(\pi,inst)} = \ell_{task} + \kappa\epsilon_{quant} + \beta(1-\mathrm{mAP})$；
   - 计算阈值 $\hat q_{1-\delta}^{(\pi,inst)}$ 保证像素级碰撞检测覆盖。
```

**算法 2：SLAM-ROBUST 在线执行（推理）**
```
输入：$(o_t, E_t, p_t, PC_t, \mathcal I_t, \mu_t, \Sigma_t, \mathcal M^{sem}_{t-1}, A_{t-1}, A^{safe}_t, u^{cmd}_t, goal_t)$
1. 实例分割与像素碰撞：
   - $\mathcal I_t = M_{inst}(o_t)$ → 像素/类别/掩码；
   - $\mathcal P_{safe,t} = \mathrm{Project}(\mathcal I_t, PC_t, \mathcal M^{sem}_{t-1})$；
   - $\mathrm{collision}_{pixel} = \mathrm{any}(d^{inst}_j < d_{safe} \land m_j=1)$；
   - 若 $\mathrm{collision}_{pixel}$，局部避让 $\to \text{执行 } A_{avoid} = \text{rotate}_{yaw}(\pm 30^\circ) + \text{forward}(0.2m)$。

2. 同步SLAM 一致性检验：
   - $\gamma_{SLAM,t} = 1 - \mathrm{tr}(\Sigma_t)/\mathrm{tr}(\Sigma_0)$；
   - $\chi_t = \mathbf{1}[\|\mu_t - \hat\mu_{map,t}\| > \tau_{SLAM} \lor \mathrm{tr}(\Sigma_t) > \tau_\Sigma]$；
   - 若 $\chi_t=1$，进入 $G_{SLAM}$；$\gamma_{SLAM,t}$ 进入 $q_t$。

3. 实例-语义联合写图：
   - 若 $c_{inst}>\tau_c$ 且 $d^{inst}<d_{safe}$：
     - 写入 $\mathcal B^{dyn}_t$；
     - $\mathcal M^{sem}_t$ 标记体素为「动态」；
   - SLAM 置信度低时暂停写入。

4. 质量向量统一：
   - $\omega_{pixel}(t) = \min(\gamma_{SLAM,t}, \gamma_{reg}, 1-\hat\epsilon_{quant})$；
   - $\omega_{geom}(t) = \gamma_{reg}\bar c_{map}$；
   - $\omega_{global}(t) = \gamma_{SLAM,t}$；
   - $\Phi_{safe} = \lambda_p \omega_{pixel}\Phi_{pixel} + \lambda_g \omega_{geom}\Phi_{geom} + \lambda_s \omega_{global}\Phi_{global}$。

5. 事件触发判断（继承 QUASAR-ROL）：
   - $\Gamma = \mathbf{1}[\chi_t=1] + \mathbf{1}[\mathrm{mAP}_{inst}<\tau_{mAP}] + \mathbf{1}[|\gamma_{SLAM}-\gamma_{prev}|>\Delta_\gamma]$；
   - 若 $\Gamma=1$，切换至 $\pi^+$ 或 $G_{SLAM}$。

6. 实例冲突验证（级联延伸）：
   - $Verify_{inst}(A_t^lo)$ 检查计划是否与 $\mathcal P_{safe,t}$ 交叉；
   - 若交叉且 $\omega_{pixel}>\tau_{pixel}$，返回「升级」或「拒绝」。

7. 降级执行：
   - 若 $G_{SLAM}$ 或 $G_{2}$：仅依赖传感器距离 $d_j$；
   - 执行 $A = \arg\min_A \Phi_{safe}$（局部寻优）。

8. 规划-执行闭环：
   - 继承 QUASAR-ROL 的扩散条件 $\mathbf c^{vla,map,plan}_t = F_\Theta(V_t, q_t^{map}, c_t^{plan})$；
   - $\Phi_{safe}$ 注入 $\lambda_p \Phi_{pixel}$ 项；
   - 采样 $A_t$，终端验证，若 $\mathrm{mAP}_{inst}$ 持续下降，切换至 $G_{SLAM}$。
```

### 0.3 复杂度分析

| 步骤 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 实例分割 M_{inst} | $O(HW)$ | $O(HWK)$ | YOLOv8 s: ~30ms@640×640 |
| 像素-3D 投影 | $O(N_{pix})$ | $O(N_{pix})$ | $N_{pix}\approx K_t \cdot \mathrm{avg\_mask\_area}$ |
| SLAM 状态更新 | $O(N_{feat}^2)$ | $O(N_{feat}^2)$ | ORB-SLAM3，$N_{feat}\approx 1000$ |
| 全局一致检验 | $O(1)$ | $O(1)$ | 仅协方差矩阵迹计算 |
| 三层碰撞势 | $O(K_{plan} \cdot N_{collision})$ | $O(N_{collision})$ | $N_{collision}$ 为障碍体素数 |
| 全链路 | $O(T_{inst} + T_{SLAM} + T_{QUASAR})$ | 同 QUASAR-ROL | 并行架构：实例+SLAM 可提前计算 |

### 0.4 正确性论证

**引理 12（像素碰撞充分性）**：
若 $\mathrm{collision}_{pixel}=1$，则存在像素 $(\tilde p, m=1)$ 满足 $\|\pi_{depth}^{-1}(\tilde p) - \text{robot}\| < d_{safe}$，其中 $\pi_{depth}^{-1}$ 为深度反投影。

**证明**：像素碰撞定义即为存在掩码像素在其深度估计下落在安全距离内；反投影给出该点 3D 坐标；距离机器人原点即为碰撞判定。

**引理 13（SLAM 一致性保护）**：
若 $\chi_t=0$，则 $\|\mu_t - \hat\mu_{map,t}\| \le \tau_{SLAM}$ 与 $\mathrm{tr}(\Sigma_t) \le \tau_\Sigma$ 同时成立；从而 SLAM 位姿在全局地图上「可信」。

**证明**：$\chi_t$ 为否定形式，直接由定义得到。

**引理 14（时空碰撞势上界）**：
设所有子势 $\Phi_{\cdot}\in[0,1]$，则 $\Phi_{safe} \le \lambda_p + \lambda_g + \lambda_s$。

**证明**：线性组合的上界由系数与单位范围变换得到。

**定理 5（SLAM-ROBUST 安全降级）**：
在 $G_{SLAM}$ 模式下，执行不安全动作概率 $\Pr[\text{unsafe}] \le \Pr[\text{传感器漏测}]$。

**证明**：$G_{SLAM}$ 禁用全局 SLAM/语义图约束，仅保留局部传感器距离 $d_j$；若传感器漏测，理论上无法检测到碰撞；但 $G_{SLAM}$ 启动后速度下降 $\to$ 碰撞惩罚增大，从而 $\Pr[\text{unsafe}]$ 被局部传感器覆盖概率上界控制。

### 0.5 算法设计细节

**实例分割模块**：
- 采用 YOLOv8-s 或 MobileNetV3- segmentation，FP16/INT8 量化；
- 输出 RLE 掩码 → 像素坐标 $\tilde p_{t,k}$ → 投影到 3D；
- 实例类别通过 $\mathcal T^{inst}$ 映射到 VLA token，实现「实例语义桥接」。

**同步SLAM模块**：
- 选用 ORB-SLAM3 或 RTAB-Map，输出 $\mu_t, \Sigma_t$；
- 与 QUASAR-ROL 的点云配准 $T_t$ 进行一致性对齐；
- $\gamma_{SLAM,t}$ 作为「全局置信度」输入 $q_t$。

**三层碰撞检测**：
- $\Phi_{pixel}$：响应最快（30-50ms），权重随 $\min(\gamma_{SLAM}, \gamma_{reg})$ 动态调节；
- $\Phi_{geom}$：继承 SENSE-ROL，依赖点云与语义图，延迟 ~100ms；
- $\Phi_{global}$：最慢（SLAM 10Hz），仅在 $\gamma_{SLAM}$ 较高时发挥主导。

**降级策略**：
- $G_{SLAM}$：SLAM 置信度低 $\lor$ 全局不一致；
- 仅保留 $d_{safe}$ 缓冲 + 低速缓行；
- 缓解器：平滑目标速度 $v_{cmd} = \alpha v_{target} + (1-\alpha) v_{safe}$。

### 0.6 联合损失

$$
\mathcal L_{SLAM-ROBUST} = \mathcal L_{QUASAR} + \lambda_{slam}\mathcal L_{slam} + \lambda_{inst}\mathcal L_{inst} + \lambda_{sync}\mathcal L_{sync-consist} + \lambda_{coll}\mathcal L_{coll-balance}
$$

- $\mathcal L_{QUASAR}$：QUASAR-ROL 全部损失
- $\mathcal L_{slam} = \|\mu_t - \hat\mu_{global}\|^2 + \beta Var(\mu)$：SLAM 位姿对齐
- $\mathcal L_{inst}$：实例分割与 VLA token 对齐的跨模态对齐损失
- $\mathcal L_{sync-consist}$：同步一致性，约束 SLAM 位姿与配准位姿协方差
- $\mathcal L_{coll-balance} = \sum_t (\lambda_p+\lambda_g+\lambda_s - 1)^2$：归一化约束

### 0.7 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│ 多语言语音/指令 u^{cmd} ─→ [KWS 旁路] ─→ 安全旁路（最高优先级）      │
├─────────────────────────────────────────────────────────────────────┤
│ RGB 图像 o_t ─→ [实例分割 M_inst] ─→ ℐ_t ─→ 投影 ℙ_safe,t ─→ 碰撞Φ_pixel│
│    │                      │           │        │                       │
│    │                      ↓          │        ↓                       │
│    │            ┌───── [SLAM F_slam] ── μ_t,Σ_t ── γ_SLAM,t       │
│    │   LiDAR PC_t│                      │                             │
│    └─→ [配准 R_ω] ─→ T_t,γ_reg,ε_reg ───┴───────────────────────────┘
│                       │                                             │
│                       ↓ → [语义图更新 ℳ_sem,t] → [地图查询 q_t_map] │
│ 事件 E_t / 帧 o_t / 本体 p_t ─→ [快系统 VLA+LoRA] ←───────────────┘
│                            │
│          ┌─────────────────┼─────────────────┐
│          │                 ↓                 │
│          │      [慢系统触发调度 Γ] ←─────────┘
│          │                 │
│          ↓                 ↓
│   [量化 MLLM Q_θ,π_t] ─→ ℳ_t^plan 结构化计划
│          │                 │
│          ↓                 ↓
│   [Verify + h_ξ] ─→ 接受/升级/拒绝 ──→ ℳ_t^plan ✓
│          │
│          ↓
│   [实例冲突 Verify_inst] ─→ 拒绝则回退
│          │
│          ↓
│   ω_pixel, ω_geom, ω_global → Φ_safe = λ_p·ω_p·Φ_pixel + λ_g·ω_g·Φ_geom + λ_s·ω_s·Φ_global
│          │
│          ↓
│   [扩散去噪 + 共形验证] ─→ A_t → [双速率执行] → 执行器
│          │
│          ↓
│   G_SLAM/G2/G4/安全旁路 ─→ 降级执行
└─────────────────────────────────────────────────────────────────────┘
```

### 0.8 离线训练伪代码

```python
def slam_robust_offline_training(quasar_models, inst_model, slam_feature,
                                 sync_dataset, calib_sets,
                                 lambda_bounds=(0.3, 0.5, 0.3)):
    reg_net, vlm, lora, err_head, plan_encoder, verifier = quasar_models
    semantic_head = init_open_vocab_semantic_head()

    # 1. 实例分割-VLA 语义桥接
    inst_model = train_instance_model(inst_model, D_coco_lvis)
    token_map = learn_token_bridge(inst_model, vlm.token_vocab)

    # 2. SLAM 同步一致性
    gamma_slam_history = []
    for batch in sync_dataset:
        mu_slam, Sigma_slam = slam_feature(batch.odometry, batch.lidar)
        mu_global = batch.global_pose
        loss_sl = torch.norm(mu_slam - mu_global)**2 + beta * torch.trace(Sigma_slam)
        loss_sl.backward(); optimizer_sl.step()
        gamma_slam_history.append(1 - torch.trace(Sigma_slam))
    
    # 3. 碰撞势权重学习
    for epoch in range(50):
        for traj, labels in collision_dataset:
            phi_pixel = compute_phi_pixel(traj.instances, traj.depth)
            phi_geom = compute_phi_geom(traj.pc_map)
            phi_global = compute_phi_global(traj.slam_state, traj.map)
            loss_coll = collision_loss(lambda_bounds, phi_pixel, phi_geom, phi_global)
            loss_coll.backward(); optimizer_lambda.step()

    # 4. 降级策略 G_SLAM 训练
    G_slam = train_degradation_policy(verifier, slam_model, collision_dataset)
    
    # 5. 实例-同步共形校准
    tau_q_inst = {}
    for delta in [0.01, 0.05]:
        scores = [compute_task_loss(inst_model(x), y) + kappa_err * err_head(x)
                  for (x, y) in calib_sets['instance']]
        tau_q_inst[delta] = conformal_quantile(scores, delta)

    return (inst_model, token_map, slam_feature, verifier, G_slam,
            lambda_bounds, tau_q_inst, semantic_head)
```

### 0.9 在线执行伪代码

```python
def slam_robust_online_step(obs, pc, u_cmd, goal, state):
    # 1. KWS 安全旁路
    if fuzzy_kws_match(u_cmd, KWS[conservative_lang(ell_hat, conf_lid)]):
        return safety_bypass()
    
    # 2. 实例分割
    instances = inst_model(obs.rgb)
    p_safe = project_instances_to_3d(instances, pc, state.M_sem)
    collision_pixel = any(d < d_safe and m == 1 for (_, d, m) in p_safe)
    if collision_pixel:
        return local_avoidance_action(p_safe)
    
    # 3. SLAM 一致性
    mu_slam, Sigma_slam = slam_feature(obs.odometry, pc)
    gamma_slam = 1 - tr(Sigma_slam) / tr(Sigma_slam_init)
    chi = (norm(mu_slam - estimate_map_pose(state.M_sem)) > tau_SLAM 
           or tr(Sigma_slam) > tau_Sigma)
    if chi:
        state.degrade("G_SLAM")
    state.gamma_slam = gamma_slam
    
    # 4. 动态写图
    if instances.confidence > tau_c:
        for inst in instances:
            if inst.depth < d_safe:
                state.M_sem = update_dynamic_voxel(state.M_sem, inst)
    
    # 5. 质量向量
    omega_pixel = min(gamma_slam, state.gamma_reg, 1 - state.eps_quant)
    omega_geom = state.gamma_reg * state.M_sem.avg_confidence()
    omega_global = gamma_slam
    phi_safe = (lam_p * omega_pixel * phi_pixel(p_safe) +
                lam_g * omega_geom * phi_geom(pc, state.M_sem) +
                lam_s * omega_global * phi_global(mu_slam, Sigma_slam))
    
    # 6. 触发判断
    mAP = compute_mAP(instances)
    Gamma = int(chi) + int(mAP < tau_mAP) + int(abs(gamma_slam - state.gamma_slam) > Delta_gamma)
    if Gamma:
        state.request_precision_escalate()
        if state.consecutive_rejects >= K_ESCALATE:
            state.degrade("G_SLAM")
    
    # 7. 继承 QUASAR-ROL
    q_vec = (state.sensor_quality, state.gamma_reg, state.M_sem.confidence,
             1 - state.eps_quant, state.gamma_slam, omega_pixel)
    q_bar = min(q_vec)
    
    if state.g == "G_SLAM":
        return safe_motion_primitive()  # 缓慢前进 + 保持距离
    
    # 8. 完整 QUASAR-ROL 流程
    return quasar_rol_full_step(obs, pc, u_cmd, goal, state, phi_safe=phi_safe)
```

### 0.10 实验设计

**消融实验**：
| 变体 | 实例分割 | SLAM | 语义图 | QUASAR-ROL | 预期效果 |
|---|---|---|---|---|---|
| S0 | 否 | 否 | 是 | 否 | 仅 QUASAR-ROL 基线 |
| S1 | 是 | 否 | 是 | 否 | 像素碰撞提升动态场景安全 |
| S2 | 否 | 是 | 是 | 否 | SLAM 全局一致性提升 |
| S3 (SLAM-ROBUST) | 全 | 全 | 全 | 全 | 三层合力，仿真/真实最优 |

**评估指标**：
1. 碰撞率：人均行走距离 < 0.5m 碰撞次数
2. 实例mAP：COCO style 评估
3. SLAM 位姿 RMSE：与 Ground Truth 位姿误差
4. 任务成功率：在人员密集/动态物体环境下的指令完成率
5. 延迟分布：$T_{pixel}, T_{SLAM}, T_{total}$
6. 真实部署能耗：Joules/step

**实验协议**：
- 仿真： Isaac Gym + Habitat-Matterport3D 动态场景，注入 5-20 人行走
- 真机：两台 Boston Dynamics Spot，室内办公场所，行人自然活动
- 统计：10 种子 × 50 episodes，95% CI，Wilcoxon 检验

### 0.11 风险分析

| 风险 | 描述 | 缓解方案 | 残余风险 |
|---|---|---|---|
| 实例-帧错位 | 实例分割 30fps，SLAM 10fps，导致过时障碍 | 同步缓冲队列，时延补偿 | 极端场景下仍会漂移 |
| SLAM 假阴性 | 动态物体被 SLAM 当成地面/墙壁 | 动态目标剔除、RANSAC 过滤 | 纹理稀缺场景 |
| 量化误差放大 | 像素深度估计误差 → 误判 | 双目/立体深度校准、保守 d_safe | 单目+深度图噪声 |
| 三层权重不收敛 | 训练不收敛导致 Φ 失衡 | 权重正则化、在线自适应调节 | 部署环境与训练不符 |

**当前方案最大风险**：实例分割与同步SLAM的时序错位（比如实例分割是30fps、SLAM是10fps），可能导致「全局认为安全、局部危险」的误判；若此时量化误差又高，QUASAR-ROL 的精度升级也可能因延迟被迫使用保守的 G4 基元，长此以往削弱任务完成能力；必需在硬件上实现「实例→SLAM→地图」的「零拷贝同步通道」，确保时序一致。
<!-- ARTIFACT:END -->