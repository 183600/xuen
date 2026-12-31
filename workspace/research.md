# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
# 产物区 · 第 2 轮设计产物（VSHI，承接 DTMC）

## 0. 整体架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│  OFFLINE（承接 DTMC + MVG-Sitdown）                                           │
│  1. VP-Pretrain: 4 路视频 + 3D 标注 → 物体/关键点/特征线跟踪器 + 不确定性头         │
│  2. VS-Synthesis: 仿真域生成 IBVS/PBVS 交互矩阵查找表 + 奇异性规避策略              │
│  3. HCI-Interface: WebRTC 交互协议 + 安全门控 + 数据飞轮标注管线                    │
└───────────────────────────────────────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────────────┐
│  ON-LINE 推理（在 DTMC 架构中插入三层）                                        │
│  1. VP-Estimator: 4 路图像 + 本体 + F_o → 稠密视觉状态 Ŝ_t (30Hz)              │
│  2. VS-Loop: Ŝ_t + 目标特征 s* → 视觉伺服速度修正 ẋ_vs (100Hz 内环)            │
│  3. HCI-Guide: 人类交互指令 → s*_human / Δx_human / Δψ_human (事件驱动)         │
│  4. DT-Motion (融合): x_d + Δx_vs + Δx_human → 阻抗力矩 τ (1kHz)               │
│  5. DT-Exec + FrameGuard: 进度判定 + 模式切换 + 接触回退 (承接 DTMC)             │
└───────────────────────────┬─────────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────────────┐
│  ACTION OUTPUT                                                             │
│  关节力矩 τ_t + 可选 6D 末端位姿 + 夹爪状态 + 视觉调试流                       │
└───────────────────────────────────────────────────────────────────────────┘
```

---

## 1. 符号定义（新增；承接 DTMC 表）

| 符号 | 定义 | 备注 |
|---|---|---|
| $\hat{\mathcal{S}}_t = (\hat{T}_{\text{obj}}, \hat{k}, \hat{l}, \hat{M}_{\text{contact}}, \Sigma_s)$ | 稠密视觉状态估计 | VP-Estimator 输出 |
| $\hat{T}_{\text{obj}} \in SE(3)$ | 目标物体/特征的 6D 姿态 | 跟踪而非单帧检测 |
| $\hat{k}_i \in \mathbb{R}^2$ | 第 $i$ 个关键点图像坐标 | 插孔中心、拉链牙尖、折叠端点 |
| $\hat{l}_j$ | 第 $j$ 条特征线参数 | 直线/圆弧/样条，齐次坐标 |
| $\hat{M}_{\text{contact}} \in [0,1]^{H\times W}$ | 接触区域概率掩码 | 像素级，指示即将/已接触 |
| $\Sigma_s \in \mathbb{R}^{d_s \times d_s}$ | 视觉特征协方差 | 用于伺服增益调度与 HCI 置信度 |
| $s \in \mathbb{R}^{d_s}$ | 当前视觉特征向量 | 由 $\hat{k}, \hat{l}, \hat{M}$ 编码 |
| $s^* \in \mathbb{R}^{d_s}$ | 目标视觉特征 | 来自 VP-Estimator 目标或 HCI-Guide |
| $L_s(s, Z) \in \mathbb{R}^{d_s \times 6}$ | 交互矩阵（图像雅可比） | $Z$ 为特征深度，IBVS 核心 |
| $J_{\text{PBVS}}(\hat{T}_{\text{obj}}) \in \mathbb{R}^{6 \times 6}$ | PBVS 位姿雅可比 | 位姿误差到末端速度映射 |
| $\alpha \in [0,1]$ | IBVS/PBVS 自适应融合权重 | 由 $\Sigma_s$、景深变化、遮挡度决定 |
| $\dot{x}_{\text{vs}} \in \mathbb{R}^6$ | 视觉伺服期望末端速度 | 100Hz 内环输出 |
| $\Delta x_{\text{vs}} = \int \dot{x}_{\text{vs}} dt$ | 视觉伺服累积位置修正 | 接触后指数衰减至 0 |
| $\text{VS-Active} \in \{0,1\}$ | 视觉伺服激活标志 | 见激活条件公式 |
| $s^*_{\text{human}}, \Delta x_{\text{human}}, \Delta\psi_{\text{human}}$ | HCI 注入的目标/偏移/参数 | 经安全门控的操作员指令 |
| $w_{\text{human}} \in [0,1]$ | 人工目标融合权重 | 由交互模式与置信度决定 |
| $\beta(\|F_{\text{ext}}\|, \Sigma_s) \in [0,1]$ | VS↔阻抗平滑融合函数 | 替代硬切换，保证 Lyapunov 稳定 |
| $\delta_{\text{vs}}$ | 视觉伺服激活距离阈值 | 任务配置，如插入前 5-10mm |
| $\tau_{\text{hci}}$ | HCI 端到端延迟预算 | 目标 < 100ms (WebRTC DataChannel) |

---

## 2. 关键算法步骤

### 2.1 VP-Estimator：视觉感知状态估计（视觉感知）

**输入**：4 路相机图像 $I^h_L, I^h_R, I^w_L, I^w_R$ (30Hz)，当前关节状态 $q, \dot{q}$，DTMC 语义锚点 $F_o$。

**输出**：稠密视觉状态 $\hat{\mathcal{S}}_t$ (30Hz)。

**步骤**：

1. **多视角特征提取**：
   - 共享骨干网络（DINOv2-L/ViT-L，冻结 + 轻量 LoRA 适配）提取稠密特征图 $F^c \in \mathbb{R}^{H\times W\times C}$。
   - 立体匹配（Head stereo + Wrist stereo）得到稠密深度 $D^c$ 与不确定性 $\Sigma_D^c$。

2. **物体/关键点/特征线检测与跟踪**：
   - **检测头**：三个轻量解码头（共享骨干）：
     - 姿态头：输出 $\hat{T}_{\text{obj}}$ (6D: 3D 旋转向量 + 3D 平移) + 协方差 $\Sigma_T$。
     - 关键点头：输出 $\hat{k}_i \in \mathbb{R}^2$ + 可见性置信度 $v_i \in [0,1]$ + 协方差 $\Sigma_{k_i}$。
     - 特征线头：输出线参数 $\hat{l}_j$ (如直线 $(\rho,\theta)$ 或样条控制点) + 协方差 $\Sigma_{l_j}$。
   - **时序滤波**：对每帧检测结果施加 EKF/UKF（状态为 $[T_{\text{obj}}, k, l]$，过程噪声来自机器人运动模型，观测噪声来自检测协方差），得到平滑轨迹与一致的 $\Sigma_s$。

3. **接触区域分割**：
   - 接触分割头：输入多视角特征融合 + 夹爪投影掩码，输出 $\hat{M}_{\text{contact}}$（像素级接触概率）。
   - 训练监督：离线用 DTMC 的接触事件标签（电流突变帧）生成弱监督掩码；在线用力/位置残差一致性自监督微调。

4. **特征向量编码与不确定性聚合**：
   - $s = \text{Encode}(\hat{k}, \hat{l}, \hat{M}_{\text{contact}})$：将几何特征拼接为定长向量（如 $d_s=32$）。
   - $\Sigma_s = \text{BlockDiag}(\Sigma_{k}, \Sigma_{l}, \Sigma_{M})$：块对角近似，用于增益调度。

5. **锚点一致性校验**：
   - 将 $\hat{T}_{\text{obj}}$ 投影到 $F_o$ 坐标系，计算与 DTMC 预期的几何误差；误差 $> \tau_{\text{anchor}}$ 时触发 FrameGuard 重锚（复用 DTMC 机制）。

### 2.2 VS-Loop：视觉伺服闭环（视觉伺服）

**输入**：当前视觉特征 $s$，目标特征 $s^*$，交互矩阵 $L_s$（查表/在线计算），PBVS 雅可比 $J_{\text{PBVS}}$，融合权重 $\alpha$，激活标志 VS-Active。

**输出**：视觉伺服速度修正 $\dot{x}_{\text{vs}}$ (100Hz)。

**步骤**：

1. **激活判定**（每控制周期 1kHz，但 VS 内环 100Hz）：
   $$
   \text{VS-Active} = \mathbb{1}\left[ \text{dist}(x, \mathcal{M}_{\text{align}}) < \delta_{\text{vs}} \land \|F_{\text{ext}}\| < \tau_f \land \lambda_{\min}(\Sigma_s) < \tau_{\Sigma} \right]
   $$
   - $\mathcal{M}_{\text{align}}$：对齐流形（如插孔轴线、拉链轨道、折叠折线）。
   - $\delta_{\text{vs}}$：激活距离（任务配置，典型 5-10mm）。
   - $\tau_{\Sigma}$：不确定性上限，过大时不信任视觉伺服。

2. **交互矩阵获取**：
   - IBVS：$L_s(s, \hat{Z})$ 由解析公式（点/线/矩特征）或查表（预计算网格）获得；$\hat{Z}$ 来自 VP-Estimator 深度。
   - PBVS：$J_{\text{PBVS}} = \text{Adj}(\hat{T}_{\text{obj}}^{-1} T^*)$（伴随映射），$T^*$ 为目标位姿（来自 $F_o$ 或 HCI）。

3. **自适应融合权重 $\alpha$**：
   $$
   \alpha = \sigma\left( w_1 \cdot \text{cond}(L_s) + w_2 \cdot \frac{1}{\|\Sigma_s\|_F} + w_3 \cdot \text{depth\_variation} \right)
   $$
   - $\text{cond}(L_s)$：交互矩阵条件数（接近奇异时降低 IBVS 权重）。
   - 深度变化大时 PBVS 更鲁棒；特征稀疏/遮挡时 IBVS 更直接。

4. **视觉伺服控制律**：
   $$
   \dot{x}_{\text{vs}} = -\lambda \cdot \text{VS-Active} \cdot \left[ \alpha L_s^+(s, \hat{Z}) + (1-\alpha) J_{\text{PBVS}} \right] (s - s^*)
   $$
   - $\lambda > 0$：增益，由 $\Sigma_s$ 调度（$\lambda \propto 1/\|\Sigma_s\|$）。
   - $L_s^+$：阻尼最小二乘伪逆（Levenberg-Marquardt 阻尼 $\mu \propto \text{cond}(L_s)$）。

5. **累积位置修正与衰减**：
   - $\Delta x_{\text{vs}} \leftarrow \Delta x_{\text{vs}} + \dot{x}_{\text{vs}} \cdot \Delta t$（积分）。
   - 接触建立后（$\|F_{\text{ext}}\| \ge \tau_f$）：$\Delta x_{\text{vs}} \leftarrow \Delta x_{\text{vs}} \cdot e^{-\gamma t}$ 指数衰减至 0，$\gamma$ 由接触刚度估计决定。

### 2.3 HCI-Guide：人机交互引导（人机交互）

**输入**：操作员交互流（WebRTC DataChannel，<100ms 延迟），当前系统状态。

**输出**：目标特征修正 $s^*_{\text{human}}$、位置偏移 $\Delta x_{\text{human}}$、阻抗参数偏移 $\Delta\psi_{\text{human}}$。

**步骤**：

1. **交互模式识别与解析**：
   - **指点纠偏**：操作员在图像上点击/框选 → 解析为像素坐标 $u_{\text{human}}$ → 反投影到 3D（用当前深度 $\hat{Z}$）→ 编码为特征向量 $s^*_{\text{human}}$。
   - **偏移微调**：手柄/键盘 6D 输入 $\Delta x_{\text{human}}$（单位：mm/deg）→ 经工作空间/速度/力限幅 → 直接叠加。
   - **片段演示**：遥操 1-3 秒 → 记录 $(o_t, a_t)$ 序列 → 行为克隆微调当前技能的 $\Delta o, \Delta\psi$（冻结 $\phi_m$，仅适配少量参数，承接 DT-Skill Adapt）。

2. **安全门控**（必须通过才能注入）：
   - 工作空间约束：$x_d + \Delta x_{\text{human}} \in \mathcal{W}_{\text{safe}}$。
   - 速度/加速度限幅：$\|\Delta x_{\text{human}}\| < v_{\max} \Delta t$。
   - 力限幅：若已在接触态，$\|\Delta\psi_{\text{human}}\|$ 受 $F_{\max}$ 约束。
   - 奇异性规避：拒绝导致雅可比条件数恶化的指令。

3. **融合注入**：
   - 目标特征融合：$s^* \leftarrow (1-w_{\text{human}}) s^* + w_{\text{human}} s^*_{\text{human}}$，$w_{\text{human}} = \text{sigmoid}(\text{conf}_{\text{human}} - \text{conf}_{\text{auto}})$。
   - 位置偏移叠加：$x_d \leftarrow x_d + \Delta x_{\text{human}}$。
   - 阻抗参数偏移：$\psi \leftarrow \psi \oplus \Delta\psi_{\text{human}}$（逐元素加法，受界投影）。

4. **数据飞轮记录**：
   - 所有通过安全门控的 HCI 交互自动记录为 $(o_t, s^*_{\text{human}}, \Delta x_{\text{human}}, \text{task\_id}, \text{outcome})$，标注「人类纠偏」，进入下轮离线迁移学习数据池。

### 2.4 DT-Motion-VSHI：融合运动控制（扩展 DTMC 的 DT-Motion）

**输入**：期望轨迹 $x_d(t)$（来自 DT-Exec），视觉伺服修正 $\Delta x_{\text{vs}}, \dot{x}_{\text{vs}}$，HCI 偏移 $\Delta x_{\text{human}}$，当前状态，关节电流。

**输出**：关节力矩 $\tau$ (1kHz)。

**步骤**：

1. **平滑融合函数 $\beta$**（替代硬切换）：
   $$
   \beta = \sigma\left( k_1 (\tau_f - \|F_{\text{ext}}\|) + k_2 (\tau_{\Sigma} - \|\Sigma_s\|_F) \right)
   $$
   - $\beta \approx 1$：纯视觉伺服主导（接触前、视觉可信）。
   - $\beta \approx 0$：纯阻抗控制主导（接触后、视觉不可信）。
   - 中间值：平滑插值，保证 Lyapunov 函数单调递减。

2. **融合期望构造**：
   $$
   x_d^{\text{fused}} = x_d + \beta \cdot \Delta x_{\text{vs}} + \Delta x_{\text{human}}
   $$
   $$
   \dot{x}_d^{\text{fused}} = \dot{x}_d + \beta \cdot \dot{x}_{\text{vs}}
   $$
   $$
   \psi^{\text{fused}} = \psi \oplus \Delta\psi_{\text{human}} \quad (\text{逐元素，受界})
   $$

3. **阻抗力矩合成**（同 DTMC，参数取融合后值）：
   $$
   \tau = J^\top\Big[K_p^{\text{fused}}(x_d^{\text{fused}} - x) + K_d^{\text{fused}}(\dot{x}_d^{\text{fused}} - \dot{x}) + F_{\text{imp}}\Big] + \tau_g + \tau_{\text{null}}
   $$
   $$
   F_{\text{imp}} = M_d(\ddot{x}_d - \ddot{x}) + D_d(\dot{x}_d^{\text{fused}} - \dot{x}) + K_d(x_d^{\text{fused}} - x) - F_{\text{ext}}
   $$

4. **模式感知的零空间投影**：
   - VS-Active 时：$\tau_{\text{null}}$ 优先保持视觉特征可观性（最大化 $\det(L_s L_s^\top)$）。
   - 接触后：$\tau_{\text{null}}$ 优先避开关节限/碰撞（承接 DTMC）。

### 2.5 FrameGuard-VSHI：扩展动态监控

- **视觉一致性监控**：$\|s - s^*\| > \tau_s$ 持续 $> \delta t$ 且 VS-Active → 触发 VP-Estimator 重初始化或 HCI 请求人工指点。
- **伺服发散检测**：$\|\dot{x}_{\text{vs}}\| > v_{\max}^{\text{vs}}$ 或 $\text{cond}(L_s) > \kappa_{\max}$ → 强制 $\beta \to 0$，回退纯阻抗。
- **HCI 心跳超时**：交互通道断开 $> \tau_{\text{hci}}^{\text{timeout}}$ → 清除所有人工注入项，恢复自主模式。
- **接触瞬间平滑**：$\beta$ 的指数衰减时间常数 $\tau_\beta$ 由接触刚度估计自适应，避免力矩冲击。

---

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| VP-Estimator (骨干+头) | $O(C \cdot H \cdot W)$ | $O(C \cdot H \cdot W)$ | DINOv2-L: ~300M 参数，30Hz < 30ms (单张 H100/A100) |
| VP-Estimator (EKF 滤波) | $O(d_s^3)$ | $O(d_s^2)$ | $d_s \le 32$，< 0.1ms |
| VS-Loop (100Hz) | $O(d_s \cdot 6)$ | $O(d_s \cdot 6)$ | 交互矩阵伪逆 $O(d_s \cdot 6^2)$，< 0.5ms |
| HCI-Guide (事件驱动) | $O(1)$ | $O(1)$ | 网络延迟主导，< 100ms 端到端 |
| DT-Motion-VSHI (1kHz) | $O(n^3)$ | $O(n^2)$ | 同 DTMC，雅可比伪逆 < 1ms |
| **总在线时延 (关键路径)** | **< 2ms** (VP 30Hz 异步) | - | VP-Estimator 30Hz 异步产出，控制环 1kHz 读最新值；不阻塞 DT-Motion |

**关键工程点**：VP-Estimator 以 30Hz 异步运行（独立线程/进程），写入共享内存环形缓冲区；1kHz 控制环非阻塞读取最新 $\hat{\mathcal{S}}_t$；VS-Loop 100Hz 内环在控制线程内计算；HCI 指令经高优先级队列注入。整体不增加端到端推理延迟（承接 ENDURE 缓存机制）。

---

## 4. 正确性论证

**命题 1（VP-Estimator 一致性）**：若骨干特征在目标域上微调后的检测误差满足 $\mathbb{E}[\|\hat{T}_{\text{obj}} - T_{\text{obj}}^*\|] \le \epsilon_T$，且 EKF 过程/观测噪声协方差可控，则滤波后状态估计均方误差有界：$\limsup_{t\to\infty} \mathbb{E}[\|\hat{\mathcal{S}}_t - \mathcal{S}_t^*\|^2] \le c_1 \epsilon_T^2 + c_2 \text{tr}(Q) + c_3 \text{tr}(R)$（标准 EKF 收敛结论）。

**命题 2（IBVS 局部渐近稳定性）**：对非奇异交互矩阵 $L_s$（$\text{rank}(L_s)=6$），控制律 $\dot{x} = -\lambda L_s^+ e_v$ 使特征误差 $e_v$ 在 $e_v=0$ 处局部指数稳定，收敛速率 $\ge \lambda \sigma_{\min}(L_s L_s^\top)$（Chaumette & Hutchinson 2006 经典结果）。

**命题 3（PBVS 全局稳定性）**：若位姿估计 $\hat{T}_{\text{obj}}$ 无奇异，PBVS 控制律 $\dot{x} = -\lambda J_{\text{PBVS}} e_T$ 使位姿误差 $e_T$ 全局指数收敛至 0。

**命题 4（混合 IBVS/PBVS 稳定性）**：融合控制律 $\dot{x}_{\text{vs}} = -\lambda [\alpha L_s^+ + (1-\alpha) J_{\text{PBVS}}] e$ 在 $\alpha \in [0,1]$ 连续变化时，若 $L_s$ 与 $J_{\text{PBVS}}$ 均满秩，则闭环系统保持局部指数稳定（凸组合保持 Hurwitz 性质）。

**命题 5（VS↔阻抗平滑融合稳定性）**：定义融合 Lyapunov 函数 $V = \frac{1}{2} \tilde{x}^\top K_p \tilde{x} + \frac{1}{2} \dot{\tilde{x}}^\top M_d \dot{\tilde{x}} + \frac{1}{2} e_v^\top \Lambda e_v$。若融合函数 $\beta(\|F_{\text{ext}}\|, \Sigma_s)$ 满足 $\dot{\beta} \le 0$ 且 $\beta \in [0,1]$ 单调过渡，则 $\dot{V} \le -\dot{\tilde{x}}^\top D_d \dot{\tilde{x}} - \lambda e_v^\top \Lambda e_v \le 0$，系统均匀最终有界稳定。

**命题 6（HCI 注入安全性）**：安全门控显式强制 $x_d^{\text{fused}} \in \mathcal{W}_{\text{safe}}$、$\|\dot{x}_d^{\text{fused}}\| \le v_{\max}$、$\|F_{\text{imp}}\| \le F_{\max}$，因此人工指令不会违反物理约束；最坏情况退化为自主模式（清除人工项）。

**命题 7（与 DTMC 兼容）**：VSHI 仅在 DT-Motion 的期望项上叠加修正 $\Delta x_{\text{vs}}, \Delta x_{\text{human}}$，不改变阻抗控制的结构形式；FrameGuard-VSHI 扩展而非替代 DTMC 的监控逻辑。因此 DTMC 的所有已证性质（运动学可行性、接触回退收敛、技能选择一致性）保持不变。

---

## 5. 已知风险

| 风险 | 触发条件 | 缓解措施 |
|---|---|---|
| VP-Estimator 域迁移 | 真机光照/背景/相机位姿与训练域差异大，检测漂移 | 离线域随机化 + 在线少样本适配（每任务前 5 帧梯度步）；锚点一致性校验触发重锚 |
| 交互矩阵奇异/退化 | 特征共线/共面/遮挡导致 $L_s$ 秩亏 | 阻尼最小二乘 + 自适应 $\alpha$ 降权 IBVS + PBVS 兜底 + 视觉伺服失效回退阻抗 |
| 视觉伺服发散 | 增益过大/深度估计错误/特征跳变 | $\lambda$ 由 $\Sigma_s$ 自适应调度；$\text{cond}(L_s)$ 监控强制 $\beta\to0$；积分修正 $\Delta x_{\text{vs}}$ 限幅 |
| VS-阻抗切换冲击 | 接触瞬间 $\beta$ 变化过快产生力矩跳变 | 指数衰减融合 $\beta(t)$，时间常数 $\tau_\beta$ 由接触刚度自适应；仿真蒙特卡洛调参 |
| HCI 延迟/抖动 | 网络波动导致 >100ms 延迟或指令乱序 | WebRTC DataChannel + 序列号去重 + 延迟补偿（状态预测）；超时自动清除人工项 |
| 人工指令错误/恶意 | 操作员误点/恶意输入导致危险动作 | 硬安全门控（工作空间/速度/力/奇异性）+ 操作员权限分级 + 审计日志 |
| 计算资源争用 | VP-Estimator (GPU) 与策略推理 (GPU) 争抢显存/算力 | VP-Estimator 量化/蒸馏至轻量模型 (MobileSAM/DINOv2-S)；或专用推理卡；ENDURE 缓存机制复用观测 |
| 标注噪声污染数据飞轮 | 人类纠偏演示含错误/次优动作 | 自动过滤：结果成功率 < 阈值的交互不入池；人工抽检高价值片段 |

---

## 6. 与旧轮的复用（承接而非推翻）

| 旧轮组件 | 本轮复用/扩展方式 |
|---|---|
| DTMC (第 1 轮) | 核心控制回路 (DT-Motion/DT-Exec/DT-Skill/FrameGuard) 保持不变；VSHI 在期望项上叠加修正、在监控中扩展视觉一致性 |
| MVG-Sitdown (第 0 轮) | 3D 语义锚点 $F_o$ 作为 VP-Estimator 初始化先验、PBVS 目标位姿来源、FrameGuard 重锚基准 |
| D-SKILL 共享词表 | 灵巧原语词表复用；HCI 片段演示微调复用 DT-Skill 的 Adapt 机制（冻结 $\phi_m$） |
| ENDURE 进度 critic | 进度判定 $p_t$ 复用；Deadline Scheduler 在 VS-Active 时预留额外时间预算 |
| LEDT 契约测试 | 新增视觉调试流输出、HCI 通道契约、VP-Estimator 延迟/精度基准 |
| Unitree IK / xr_teleoperate 平滑 | 正向运动学、雅可比、四抽头平滑直接复用；HCI 遥操复用 xr_teleoperate 栈 |

---

## 7. 下轮计划

1. **VP-Estimator 离线原型**：在 33k 演示的 5 个代表任务上训练/微调检测头，测量 6D 姿态/关键点/特征线的跟踪精度与鲁棒性（对比 DINOv2-L vs DINOv2-S 量化版）。
2. **VS-Loop 仿真验证**：在 Isaac Sim / MuJoCo 中对 32 任务的所有对齐敏感相位跑蒙特卡洛（1000+ episodes/任务），消融：(a) 纯位置、(b) 纯阻抗、(c) PBVS、(d) IBVS、(e) 混合 VS + 平滑融合 $\beta$；指标：成功率、接触力峰值、收敛时间、发散率。
3. **HCI-Guide 真机试跑**：搭建 WebRTC 交互原型，测量端到端延迟分布；在 HangCup/PlugInEthernet/Unlock 上做 A/B 测试（有/无 HCI 纠偏），记录人工干预次数、成功率提升、步骤分变化。
4. **VSHI 端到端集成**：在 5 任务上跑完整管线，消融 VP/VS/HCI 三模块；LEDT 契约测试新增视觉调试流与 HCI 通道。
5. **数据飞轮首轮**：收集 HCI 纠偏演示，训练「纠偏预测器」（预测何时需要人工干预），为下轮「自主纠偏」积累数据。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 2 轮（灵感词：人机交互 / 视觉感知 / 视觉伺服）

> 检索日期：2026-12-31。本轮承接上轮 DTMC（跨任务灵巧技能迁移 + 操作空间阻抗控制 + 语义锚点执行）。不推翻 DTMC，只在其之上叠加与三个新灵感词直接相关的层：**视觉伺服闭环层（VS-Loop）、人机交互引导层（HCI-Guide）、以及视觉感知状态估计层（VP-Estimator）**。三者合称 VSHI（Visual Servoing Human Interaction）。所有外部事实给出链接，存疑处标注置信度。

## 0. 一句话判断

**最值得押注：VSHI——在 DTMC 的接触感知阻抗控制与语义锚点执行之上，引入「以视觉特征为反馈的伺服闭环」替代/补偿关节级位置跟踪，并开放「人类干预/纠偏通道」作为在线纠错与数据飞轮入口，专门攻克 32 任务中视觉对齐敏感的插拔、穿针、对齐、折叠、倾倒类任务。** DTMC 解决接触力控制，VSHI 解决视觉几何对齐与人机协同纠错。

---

## 1. 思考过程（可审计摘要）

### 1.1 先看问题：为什么 DTMC 仍会在视觉对齐任务上崩溃？

DTMC 的输出是关节力矩 $\tau$（经操作空间阻抗控制），其位置目标 $x_d(t)$ 来自语义锚点 $F_o$ 下的流形轨迹。这在接触建立后依靠力反馈维持柔顺，但存在三个盲区：

- **视觉几何误差累积**：$F_o$ 由多视角融合离线给出，真机执行中因相机外参漂移、物体滑移、夹爪遮挡导致锚点与实际物体几何偏移；纯位置/力控制无法感知「插孔偏心 2mm」「拉链牙未对齐」「折叠边缘歪斜」这类视觉几何误差。
- **接触前盲区**：阻抗控制仅在检测到接触力（电流代理）后激活；插入/穿针/对齐的关键阶段是「接触前几毫米的视觉对齐」，此时 $F_{\text{ext}} \approx 0$，位置伺服跟踪的是可能已过时的 $x_d$。
- **人类干预缺口**：180 秒预算内，人为干扰轴要求鲁棒；现有 ENDURE 仅做场景变化检测 + 重规划，缺乏「人类实时指点/纠偏/演示」的低延迟通道，无法利用人类视觉直觉快速纠正系统性偏移。

结论：DTMC 解决「接触后的力控制」，还需一层「视觉伺服闭环 + 人机交互纠偏」解决「接触前的视觉对齐」与「异常时的协同恢复」。

### 1.2 三个新灵感词的缺口

- **视觉伺服**：引入 Image-Based Visual Servoing (IBVS) / Position-Based Visual Servoing (PBVS) 混合回路，以视觉特征误差 $e_v = s - s^*$ 直接驱动末端速度/力矩，不依赖精确的 $F_o$ 与正运动学；在插入/对齐/折叠的关键相位接管控制权。
- **视觉感知**：从「语义锚点 $F_o$」升级为「稠密视觉状态估计」：物体 6D 姿态跟踪、关键点/特征线检测、接触区域分割、夹爪-物体相对位姿；输出供视觉伺服用的特征向量 $s$ 与不确定性 $\Sigma_s$。
- **人机交互**：设计低延迟（<100ms）人机交互协议：操作员通过 AR/手柄/鼠标给出「指点目标」「修正偏移」「演示轨迹片段」，系统将其转化为视觉伺服的目标特征 $s^*_{\text{human}}$ 或阻抗参数偏移 $\Delta\psi_{\text{human}}$，形成「人在回路」的共享自主。

### 1.3 创意生成（在 DTMC 基础上改进，不推翻）

1. **VP-Estimator：视觉感知状态估计层（视觉感知）**
   - 输入：4 路相机图像 + 当前关节状态 + DTMC 的锚点 $F_o$。
   - 输出：稠密视觉状态 $\hat{\mathcal{S}}_t = \{ \hat{T}_{\text{obj}}, \hat{k}_i, \hat{l}_j, \hat{M}_{\text{contact}}, \Sigma_s \}$。
     - $\hat{T}_{\text{obj}} \in SE(3)$：目标物体/插孔/拉链头的 6D 姿态（跟踪而非单帧检测）。
     - $\hat{k}_i \in \mathbb{R}^2$：关键点图像坐标（插孔中心、拉链牙尖、折叠边缘端点）。
     - $\hat{l}_j$：特征线（插孔轴线、拉链轨迹、折叠折线）。
     - $\hat{M}_{\text{contact}}$：接触区域掩码（像素级，指示已接触/即将接触区域）。
     - $\Sigma_s$：特征不确定性（用于伺服增益调度与人机交互置信度）。
   - 方法：多视角几何一致性 + 时序滤波（EKF/UKF/粒子滤波）+ 基础模型特征（DINOv2/SAM2）少样本微调；承接 MVG-Sitdown 的 3D 语义锚点作为先验初始化。

2. **VS-Loop：视觉伺服闭环层（视觉伺服）**
   - 核心思想：在 DTMC 的「接触前位置伺服」与「接触后阻抗伺服」之间，插入「视觉伺服相位」——当任务进入对齐敏感阶段（判定依据：$\text{dist}(x, \mathcal{M}_{\text{align}}) < \delta_{\text{vs}}$），切换到以视觉特征误差为反馈的控制律。
   - 混合 IBVS/PBVS：
     - IBVS：直接在图像空间定义误差 $e_v = s - s^*$，通过交互矩阵 $L_s$ 映射到末端速度 $\dot{x} = -\lambda L_s^+ e_v$。
     - PBVS：用 VP-Estimator 估计的物体位姿 $\hat{T}_{\text{obj}}$ 计算位姿误差 $e_T = \log(\hat{T}_{\text{obj}}^{-1} T^*)$，映射到末端速度。
     - 自适应融合：$\dot{x}_{\text{vs}} = \alpha \dot{x}_{\text{IBVS}} + (1-\alpha) \dot{x}_{\text{PBVS}}$，$\alpha$ 由 $\Sigma_s$ 与景深变化决定。
   - 与 DTMC 融合：视觉伺服输出作为 DT-Motion 的期望速度/位置修正项 $\Delta x_d$；接触建立后平滑过渡到阻抗控制（$\alpha \to 0$）。

3. **HCI-Guide：人机交互引导层（人机交互）**
   - 三种交互模式（按延迟与带宽分级）：
     - **指点纠偏**：操作员在图像上点击/框选目标特征（如「插孔真实中心」），系统即时更新 $s^* \leftarrow s^*_{\text{human}}$，触发视觉伺服重收敛。
     - **偏移微调**：操作员通过手柄/键盘给出 6D 偏移 $\Delta x_{\text{human}}$，叠加到 DT-Motion 的 $x_d$ 或阻抗参数 $\psi$。
     - **片段演示**：操作员远程遥操 1-3 秒演示关键动作（如「拉链起始咬合」），系统用行为克隆/动作分块微调当前技能的 $\Delta o, \Delta\psi$（承接 DT-Skill 的 Adapt 机制）。
   - 交互协议：WebRTC/DataChannel < 100ms 端到端；交互指令经安全门控（力/速度/工作空间限制）再注入控制回路；所有交互自动记录为「人类纠偏演示」进入数据飞轮（下轮迁移学习素材）。

### 1.4 形式化定义

承接 DTMC 符号，新增：

- 视觉状态 $\hat{\mathcal{S}}_t = (\hat{T}_{\text{obj}}, \hat{k}, \hat{l}, \hat{M}_{\text{contact}}, \Sigma_s)$
- 视觉特征向量 $s \in \mathbb{R}^{d_s}$（关键点坐标、特征线参数、接触区域矩）
- 目标特征 $s^* \in \mathbb{R}^{d_s}$（来自 VP-Estimator 跟踪目标或 HCI-Guide 人工指定）
- 交互矩阵 $L_s(s, Z) \in \mathbb{R}^{d_s \times 6}$：特征 $s$ 对末端速度的雅可比（$Z$ 为深度）
- 视觉伺服控制律：
  $$
  \dot{x}_{\text{vs}} = -\lambda \big[ \alpha L_s^+(s, \hat{Z}) + (1-\alpha) J_{\text{PBVS}}(\hat{T}_{\text{obj}}) \big] (s - s^*)
  $$
- 视觉伺服激活条件：
  $$
  \text{VS-Active} \iff \text{dist}(x, \mathcal{M}_{\text{align}}) < \delta_{\text{vs}} \land \|F_{\text{ext}}\| < \tau_f
  $$
- HCI 注入接口：
  $$
  s^* \leftarrow \text{Blend}(s^*, s^*_{\text{human}}, w_{\text{human}}),\quad
  x_d \leftarrow x_d + \Delta x_{\text{human}},\quad
  \psi \leftarrow \psi \oplus \Delta\psi_{\text{human}}
  $$
- 整体控制融合（扩展 DT-Motion）：
  $$
  \tau = J^\top\Big[K_p(x_d + \Delta x_{\text{vs}} - x) + K_d(\dot{x}_d + \dot{x}_{\text{vs}} - \dot{x}) + F_{\text{imp}}\Big] + \tau_g + \tau_{\text{null}}
  $$
  其中 $\Delta x_{\text{vs}} = \int \dot{x}_{\text{vs}} dt$ 为视觉伺服累积位置修正，接触后 $\Delta x_{\text{vs}} \to 0$ 指数衰减。

---

## 2. 当前最大风险

**视觉伺服与阻抗控制的模式切换稳定性**：IBVS/PBVS 在奇异点/遮挡/景深变化下可能发散；与基于力的阻抗控制在接触瞬间的硬切换会产生力矩冲击；必须设计带有 Lyapunov 稳定性保证的平滑融合函数 $\beta(\|F_{\text{ext}}\|, \Sigma_s)$ 而非硬阈值切换，并在仿真中对 32 任务的所有接触相位做蒙特卡洛验证。
<!-- IDEA:END -->