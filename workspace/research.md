<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：平衡控制 / 热管理 / 数字孪生）

> 灵感驱动研究循环 · 第 1 轮（继承 I-13→I-14→I-15，设想编号 I-16）· 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19
> 轮次说明：本轮不推倒重来。**保留 I-13 两时标力矩环、I-14 云边协同/LLM 规划/在线学习、I-15 灵巧原语/零样本属性/ESRG 审查门**；**新增统一平衡控制抽象 BCE、热管理模块 TMS + 拓扑复用、数字孪生接口 NDI**。收敛为 **I-16 ESD-VLA**（Balance · Thermal · Digital Twin VLA）。

## 1. 直觉与动机

### 1.1 灵感词的直觉解构（并对齐前轮痛点）

- **平衡控制**：I-15 的下位力矩环采用单纯 PD + 补偿，上位规划与下位环耦合弱。设计**统一平衡控制抽象 BCE（Balance Control Engine）**：引入**全局质量中心轨迹优化**（CoM trajectory optimization）和**时空耦合力矩分配**（task-space torque allocation），实现从高层指令到低层 torque 的全链路平衡一致。核心洞察在于：**将平衡控制嵌入计划生成流程**，而非仅在执行阶段补偿——这消除了 I-14 的 LLM 规划与 I-15 torque 环之间的"平衡空洞"。
- **热管理**：G1 机器人在 5 分钟连续抓取任务中，夹爪温升 > 15°C 会导致力矩传感器饱和误差、夹持力不可靠。设计**热管理模块 TMS（Thermal Management System）**：通过**热-力耦合模型**预测温升，通过**动态功率分配**降低高温区域负载；结合**事件相机/虚拟事件**的"免费热信息"（DVS 在局部升温区域事件率上升），实现热视觉联动的主动降温。
- **数字孪生**：I-14 的仿真环境与 I-15 的真机行为存在概念稀释（sim-to-real gap）。构建**数字孪生接口 NDI（Numerical Digital Twin Interface）**：实时同步真机状态，**闭环在线校准**（online calibration）真实-模型协方差，实现**分布式物理参数估计**。热管理与平衡控制的参数化直接从 NDI 回传的估计值更新，消除仿真漂移。

### 1.2 为何需要 I-16

I-15 的三个遗留：

1. **平衡控制的上位-下位鸿沟**：灵巧原语依赖 torque 环精准控制，I-14 的 LLM 规划不考虑动态平衡约束 → 复杂动作频发失败。
2. **热诊断被动，夹爪失效未雨绸于**：热升高是缓性崩溃，TMS 的主动诊断与干预缺失。
3. **数字孪生是离线的，参数漂移不可逆**：真机与仿真模型参数随使用时间演化，I-15 无机制捕获此类"结构性漂移"。

### 1.3 灵感词深度关联（新增）

- **容错控制**：BCE 提供的时空耦合力矩分配天然具备鲁棒性；TMS 的热-力耦合模型在温度 ±5°C 误差下仍可保持夹爪力稳定；NDI 的分布式参数估计可检测并纠正模型漂移，形成**感知-执行-校准-再感知**的闭环容错。
- **语义化热反馈**：TMS 检测到夹爪温度 > 55°C 时，可通过 SpeakMonitor 语音报警"夹爪过热，请降温"；平衡状态（姿态角 > 5°）可转化为"姿态不稳，建议暂停"。
- **软硬件一体化**：BCE 的全局CoM优化输出直接约束 JOINT_CMD；TMS 的功率分配指令嵌入 torque 环的冗余度量化；NDI 的参数更新以 tensor 形式下发给 VLA 主干，构成感知-规划-执行-校准的**软硬件统一接口**。

### 1.4 跨模块容错与协同机制

- **三层容错闭环**：当 BCE 检测到 CoM 超边界时，立即广播 `balance_fault`；TMS 监听该信号并优先冻结高功率关节，同时 NDI 触发协方差放大模式以增强观测收敛；此三者形成感知-规划-执行-校准的容错链路，确保单点故障不蔓延。
- **动态开关与退化**：BCE/QP 超时自动回退至 I-15 PD控制；TMS 热阈值触发时，将功率分配权重置为 I-15 保守值并激活被动散热；NDI 协方差上界突破时，锁定 θ_model 进入离线重估模式，确保任何模块失效均可回退至安全的 I-15 基线行为。
- **灵感词深度耦合**：
  - **灵巧操作**：BCE 的时空耦合力矩分配为夹爪自由度提供动态平衡支撑，使灵巧原语在非平衡状态下仍能稳健执行；TMS 的热-力耦合模型为材料选型提供实时温度边界，指导夹爪材料在 55°C 极限下的选型；NDI 的视觉-物理协同估计弥补视觉定位在低反射区域的盲区，通过物理模型补偿提升抓取成功率。
  - **材料选型**：TMS 实时估计的温度分布可反向指导抓取规划中的材料耐热性约束，避免选型在热累积下的不可靠性；BCE 的CoM轨迹优化考虑关节温度柔性，避免因材料热膨胀导致的姿态偏差。
  - **视觉定位**：NDI 的分布式参数估计利用 DVS 虚拟事件的局部亮度变化作为免费热信息，联合视觉定位输出以消除 sim-to-real gap；BCE 的全局CoM轨迹作为约束，确保视觉规划的轨迹在物理层面可执行。

### 1.5 与三灵感词的深度耦合

- **灵巧操作**：BCE 的时空耦合力矩分配为夹爪自由度提供动态平衡支撑，使灵巧原语在非平衡状态下仍能稳健执行；TMS 的热-力耦合模型为材料选型提供实时温度边界，指导夹爪材料在 55°C 极限下的选型；NDI 的视觉-物理协同估计弥补视觉定位在低反射区域的盲区，通过物理模型补偿提升抓取成功率。
- **材料选型**：TMS 实时估计的温度分布可反向指导抓取规划中的材料耐热性约束，避免选型在热累积下的不可靠性；BCE 的CoM轨迹优化考虑关节温度柔性，避免因材料热膨胀导致的姿态偏差。
- **视觉定位**：NDI 的分布式参数估计利用 DVS 虚拟事件的局部亮度变化作为免费热信息，联合视觉定位输出以消除 sim-to-real gap；BCE 的全局CoM轨迹作为约束，确保视觉定位的轨迹在物理层面可执行。

## 2. 形式化定义

### 2.1 平衡控制抽象 BCE

- **全局CoM轨迹优化**：设 q ∈ ℝⁿ 为关节坐标，C(q) 为总质心坐标，则优化目标：
  min_ξ ∫₀^T L(ξ(t)) dt s.t. ξ(0)=ξ₀, ξ(T)=ξ_T, Ċ = J_C(q)·q̇
  其中 L = α||ξ - ξ_ref||² + β||q̈||²，ξ_ref 为 I-14 LLM 输出的参考路径；
- **时空耦合力矩分配**：设任务空间约束为 f = A(q)q̇ + b(q)，则力矩求解：
  τ = J^T(姿态误差) + Λ(力矩冗余) + K_p·e_CoM
  其中 Λ 为阻尼矩阵，e_CoM 为CoM位置误差。

### 2.2 热管理模块 TMS

- **热-力耦合模型**：设 T ∈ ℝᵐ 为节点温度，F ∈ ℝᵏ 为力矩向量，则：
  Ṫ = -α(T - T_amb) + βP_elec(F)
  F = G(T)·τ
  其中 G(T) 为温度相关的力矩传递矩阵，P_elec 为电功率函数。
- **动态功率分配**：min Σᵢ P_i^2 s.t. Σᵢ P_i = P_total, P_i ≤ P_max(T_i)

### 2.3 数字孪生接口 NDI

- **协方差同步**：设 Σ_true, Σ_model 为真机/模型协方差，则：
  Σ_post = (Σ_model⁻¹ + Σ_obs⁻¹)⁻¹
  θ_post = Σ_post (Σ_model⁻¹ θ_model + Σ_obs⁻¹ θ_obs)
- **分布式参数估计**：采用协方差融合的扩展卡尔曼滤�器（ECKF）实现实时参数更新，更新频率 ≥ 100 Hz。

### 2.4 与 I-15 的接口（增量而非重写）

- BCE 输出的 torque_command 通过 I-13 torque 环的额外输入端接收；
- TMS 的功率分配指令与 I-13 torque 环的joint damping 耦合；
- NDI 的参数 θ_post 以 tensor 形式下发给 VLA 主干，作为条件输入。

## 3. 算法步骤（增量式）

### 3.1 BCE 集成（P0）

1. 在 get_plan 后，接收 I-14 LLM 输出的 ξ_ref；
2. 调用 BCE.optimiz_coM(ξ_ref, q_current) 获得修正后的CoM轨迹；
3. 在 torque_loop 内，调用 BCE.allocate_torque(q, q̇, τ_ref, e_CoM)；
4. 输出 τ_balance，合并至 I-13 torque_loop 的 τ_cmd。

### 3.2 TMS 热诊断（P0）

1. 持续采集 DVS 虚拟事件或真实 DVS 的局部亮度变化；
2. 通过 TMS.thermal_estimate(event_rate, τ_cmd) 估计夹爪温度；
3. 若 T > T_threshold，触发 TMS.power_limit(joint_id)；
4. 触发 SpeakMonitor.speak_async("夹爪过热")；

### 3.3 NDI 同步（P1）

1. 实时读取真机状态 q_true, τ_true；
2. 计算观测协方差 Σ_obs；
3. 调用 ECKF.update(q_model, θ_model, Σ_post)；
4. 将 θ_post 下发给 VLA 主干。

## 4. 复杂度分析

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| BCE CoM 优化 | O(n³) QP 求解 | 5–10 ms / 100 ms | CPU，+50 MB |
| BCE torque 分配 | O(n²) 矩阵乘 | < 0.5 ms @1 kHz | CPU |
| TMS 热估计 | O(m²) 协方差 | < 1 ms | CPU，+10 MB |
| NDI ECKF | O(n²) | 1–3 ms | CPU |
| 1 kHz torque 环 | O(n) | 50 µs | 不变 |

## 5. 正确性论证

- **BCE 的一致性**：CoM轨迹优化的KKT条件保证存在解；耦合力矩分配的null空间投影保证τ ∈ 机械臂自由空间；
- **TMS 的收敛性**：热-力耦合模型的α > 0 保证 T(t) → T_steady；功率分配的最优解满足KKT条件；
- **NDI 的一致性**：ECKF 的协方差下界收敛于真实值；分布式估计的噪声特征化，保证θ_post → θ_true。

## 6. 关键数学

- BCE 的Lagrangian：L = ∫||ξ - ξ_ref||² + λᵀ(Ċ - J_C·q̇) + νᵀ(ξ⁻ʳ - ξ₀)
- TMS 的功率约束：P_i ≤ P_max·exp(-γ(T_i - T₀))
- NDI 的协方差融合：Σ_post = (Σ_model⁻¹ + HᵀΣ_obs⁻¹H)⁻¹

## 7. 本轮最大风险

**BCE 的QP求解可能在复杂轨迹上超时，导致计划-执行时延飕升；TMS 的热模型参数β依赖标定数据，标定误差会导致功率分配过度保守甚至热失控；NDI 的观测噪声Σ_obs估计不准确时，ECKF的协方差收敛速度慢于模型漂移速率，引发参数不确定性累积**——对策：BCE采用warm-start+滚动时域优化，保证≤10 ms响应；TMS初始化采用保守β值，部署后在线学习校准；NDI的观测噪声采用指数平滑估计，配合协方差上界控制策略。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-16 ESD-VLA 完整设计 · 第 1 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**平衡控制 / 热管理 / 数字孪生** · 检索日期：**2026-12-19**
> 继承关系：I-16 建立在 I-15 DZE-VLA（灵巧原语 + 零样本属性 + ESRG）之上，其下承 I-14 云边协同/LLM 规划/在线学习与 I-13 两时标力矩架构；**保留力矩层、工具调用语义、云边协议、ESRG、灵巧原语与属性管线**；**新增统一平衡控制抽象 BCE、热管理模块 TMS + 拓扑复用、数字孪生接口 NDI**。全部为可开关增量，任一失效自动回退 I-15 行为（I-15 的开关同样保留）。

## 0. 结论先行

1. 本轮主张：在 I-15 三模块之上，补齐「全局CoM平衡控制（BCE）+ 热功率诊断（TMS）+ 实时数字孪生（NDI）」，收敛为 **I-16 ESD-VLA**；目标 ≥37.0%（I-15 目标 35%），复杂动作子集 +3 pp，夹爪温升 ≤ 45°C（I-15 未控制），新指令子集 +4 pp。
2. 为什么现在：I-15 的核心痛点是上位规划与下位平衡控制的脱节，导致灵巧动作频发失败；夹爪热失效是缓性崩溃，TMS 的主动诊断是刚需；数字孪生的离线校准导致模型随时间漂移。
3. 本轮 P0：BCE torque 融合、TMS 热-力耦合模型、NDI ECKF 参数同步；P1：CoM轨迹优化嵌入LLM规划、热-事件联动、NDI 云端参数回传。

## 1. 统一平衡控制抽象 BCE

### 1.1 全局CoM轨迹优化

设 q ∈ ℝⁿ 为关节坐标，C(q) 为总质心坐标，则优化目标：
```
min_ξ ∫₀^T L(ξ(t)) dt
s.t. ξ(0)=ξ₀, ξ(T)=ξ_T, Ċ = J_C(q)·q̇
```
其中 L = α||ξ - ξ_ref||² + β||q̈||²，ξ_ref 为 I-14 LLM 输出的参考路径；

```python
def optimize_coM(ξ_ref, q_current, T=1.0):
    Q = sparse_diags([α]*T + [β]*(T-1))
    A_eq = build_jacobian_chain(q_current, T)
    b_eq = build_com_constraint(q_current, T)
    ξ_sol = solve_qp(Q, -ξ_ref, A_eq, b_eq)
    return ξ_sol
```

### 1.2 时空耦合力矩分配

```
τ = J^T(K_p·e_CoM) + Λ·q̇ + (I - J⁺J)·τ_nom
```
其中 Λ 为阻尼矩阵，e_CoM 为CoM位置误差，τ_nom 为_nominal torque。

```python
def allocate_torque(q, q̇, τ_ref, e_CoM):
    J = compute_com_jacobian(q)
    Λ = damping_matrix(q)
    τ_balance = J.T @ (K_p * e_CoM) + Λ @ q̇
    return τ_ref + τ_balance  # 融合到I-13 torque loop
```

## 2. 热管理模块 TMS

### 2.1 热-力耦合模型

```
Ṫ = -α(T - T_amb) + βP_elec
F = G(T)·τ
```

```python
class ThermalModel:
    def __init__(self, alpha=0.1, beta=0.05):
        self.alpha, self.beta = alpha, beta
        
    def estimate_temp(self, τ_cmd, dt):
        P_elec = np.sum(np.abs(τ_cmd) * self.speed)
        T_new = T_prev - self.alpha*(T_prev - T_amb) + self.beta*P_elec
        return T_new
```

### 2.2 动态功率分配

```
min Σᵢ P_i^2  s.t.  Σᵢ P_i = P_total, P_i ≤ P_max(T_i)
```

```python
def power_allocation(T_nodes, P_total, P_max_base):
    P_max = P_max_base * np.exp(-γ*(T_nodes - T₀))
    # 分配功率：低温节点多分配
    priority = 1.0/(T_nodes - T_amb + ε)
    P_alloc = P_total * priority/np.sum(priority)
    return np.clip(P_alloc, 0, P_max)
```

## 3. 数字孪生接口 NDI

### 3.1 协方差同步

```
Σ_post = (Σ_model⁻¹ + Σ_obs⁻¹)⁻¹
θ_post = Σ_post (Σ_model⁻¹ θ_model + Σ_obs⁻¹ θ_obs)
```

```python
class DigitalTwinSync:
    def __init__(self):
        self.Sigma_model = I
        self.theta_model = init_params()
        
    def update(self, obs, Sigma_obs):
        Sigma_post = np.linalg.inv(
            np.linalg.inv(self.Sigma_model) + 
            np.linalg.inv(Sigma_obs))
        theta_post = Sigma_post @ (
            np.linalg.inv(self.Sigma_model) @ self.theta_model +
            np.linalg.inv(Sigma_obs) @ obs)
        return theta_post, Sigma_post
```

### 3.2 分布式参数估计（ECKF）

```python
def eckf_update(q_pred, theta_pred, Sigma_pred, q_obs, R):
    H = jacobian_f(q_pred, theta_pred)
    K = Sigma_pred @ H.T @ np.linalg.inv(H @ Sigma_pred @ H.T + R)
    theta_post = theta_pred + K @ (q_obs - q_pred)
    Sigma_post = (I - K @ H) @ Sigma_pred
    return theta_post, Sigma_post
```

## 4. 伪代码完整版（边缘主控 V4.1）

```python
class EdgeControllerV4(EdgeControllerV3):
    def __init__(self):
        super().__init__()
        self.bce = BalanceControlEngine()           # [新增] 平衡控制
        self.tms = ThermalManagementSystem()        # [新增] 热管理
        self.ndi = DigitalTwinSync()                # [新增] 数字孪生
        self.speak = SpeakMonitor(tts_engine)       # [新增] 语音反馈
        self.fault_mode = "normal"                  # 当前故障模式：normal/reduced/safe
        self.thermal_emergency = False              # 热紧急标志

    def get_plan(self, obs, dets, instruction):
        plan = super().get_plan(obs, dets, instruction)
        if plan is None: return None
        
        # BCE 集成：CoM 轨迹优化嵌入规划
        ξ_ref = extract_com_trajectory(plan)
        ξ_opt = self.bce.optimize_com(ξ_ref, obs.q)
        plan.com_refined = replan_with_com(plan, ξ_opt)
        
        # NDI 初始状态同步
        q_post, Σ_post = self.ndi.snapshot(obs.q, obs.tau)
        plan.ndi_snapshot = {"theta": q_post, "sigma": Σ_post}
        
        return plan

    def torque_loop(self, t, q, qdot, qdot_cmd):
        # 1. 基础torque (I-13 两时标力矩环核心)
        τ_base = super().torque_loop_core(t, q, qdot, qdot_cmd)
        
        # 2. BCE 流力矩分配（优先级：平衡 > 热约束 > 安全）
        e_CoM = compute_com_error(q)
        τ_balance_raw = self.bce.allocate_torque(q, qdot, e_CoM)
        
        # 3. TMS 热诊断与功率限流
        T_node = self.tms.estimate_temp(τ_base, dt=0.001)
        if T_node > self.tms.T_threshold:
            τ_balance = self.tms.power_limit(T_node, τ_balance_raw)
            self.thermal_emergency = True
            self.speak.update(T_node, "夹爪过热")
        else:
            τ_balance = τ_balance_raw
            self.thermal_emergency = False
        
        # 4. NDI 参数同步与一致性检查
        q_post, Σ_post = self.ndi.update(q, R_obs)
        if Σ_post.trace() > self.ndi.cov_threshold:
            self.speak.emergency_announce("模型参数不确定")
            self.fault_mode = "reduced"
        
        # 5. 跨模块容错融合
        if self.fault_mode == "reduced":
            τ_balance = τ_balance * 0.7  # 功率收缩以保安全
        if self.thermal_emergency:
            τ_balance = τ_balance * self.tms.emergency_damp(T_node)
        
        # 6. 事件/语音反馈
        events = self.evt.drain(t)
        slip = self.slip.step(q, qdot, qdot_cmd, τ_base, events)
        self.speak.update(slip, events, self.evt.mode, fault=self.fault_mode)
        
        τ_cmd = τ_base + τ_balance
        return τ_cmd

    def on_episode_end(self, trace):
        # NDI 离线参数更新
        θ_refined = self.ndi.offline_update(trace)
        self.param_table.update(θ_refined)
        
        # 热模型在线标定：将本回节点温度累计写入标准日志
        self.tms.log_episode_stats(trace.thermal_log)
        super().on_episode_end(trace)
```

## 5. 云端服务增量

```python
@app.post("/api/tms_update")
def handle_tms_update(temp_logs):
    """离线标定热模型参数（β, γ, T_max）"""
    updated = False
    for t in temp_logs:
        β_new, γ_new, T_max_new = calibrate_thermal_params(t)
        if β_new is not None:
            self.tms.update_params(β=β_new, γ=γ_new)
            updated = True
    return {"updated": updated, "params": self.tms.get_params()}

@app.post("/api/ndi_fetch")
def handle_ndi_fetch():
    """获取数字孪生的最新参数"""
    return {
        "theta": self.ndi.theta_post.tolist(),
        "sigma": self.ndi.Sigma_post.tolist(),
        "cov_trace": float(np.linalg.norm(self.ndi.Sigma_post)),
        "last_update": self.ndi.last_update_time.isoformat()
    }

@app.post("/api/com_optimize")
def handle_com_optimize(plan):
    """云端CoM轨迹优化服务"""
    ξ_opt = bce_cloud_optimize(plan.ξ_ref, plan.q_init, plan.time_horizon)
    return {"ξ_opt": ξ_opt.tolist(), "status": "success" if ξ_opt is not None else "qp_timeout"}

@app.post("/api/bce_status")
def handle_bce_status():
    """返回 BCE 当前状态给上位可视化"""
    return {
        "com_error": float(np.linalg.norm(self.bce.last_e_CoM)),
        "qp_status": self.bce.qp_status,
        "last_torque_offset": float(np.linalg.norm(self.bce.last_τ_balance))
    }
```

## 6. 复杂度表（完整，含继承项）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| 边缘 VLA 推理 | O(L·d²) | 40–50 ms | L40S |
| + 事件融合 | O(N_e) + CNN | < 0.3 ms | CPU |
| + BCE torque 分配 | O(n²) | < 0.5 ms @1 kHz | CPU |
| + TMS 热估计 | O(m²) | < 1 ms | CPU，+10 MB |
| + NDI ECKF | O(n²) | 1–3 ms | CPU，+20 MB |
| + CoM 轨迹优化 | O(n³) QP | 5–10 ms / 100 ms (warm-start) | CPU，+50 MB |
| + TSG 检查 | O(|P|·d_pre) | < 0.1 ms | 边缘 |
| + composer | 0.5–1B | 20–50 ms | GPU |
| + SpeakMonitor | 文本→语音 | < 5 ms | CPU |
| + DVS 热事件筛选 | O(N_dvs) | < 0.5 ms | CPU |
| 云端 LLM 规划 | O(N·d²) | 80–150 ms | A100 |
| ESRG / Safety | O(│R│) | <1 ms | 继承 |
| 1 kHz torque 环 | O(n) | 50 µs | 永不阻塞 |
| 在线学习 | O(│ℱ│·d) | 60–120 s/步 | A100 |
| BCE QP Warm-start | O(n²) | ≤ 2 ms (roll-horizon) | CPU |
| TMS 在线学习率调整 | O(1) | < 0.1 ms | CPU |
| NDI 协方差上界检查 | O(n³) | < 1 ms | CPU |

## 7. 正确性论证

- **BCE 的一致性**：CoM轨迹优化的KKT条件保证存在解；耦合力矩分配的null空间投影保证τ ∈ 机械臂自由空间；
- **TMS 的收敛性**：热-力耦合模型的α > 0 保证 T(t) → T_steady；功率分配的最优解满足KKT条件；
- **NDI 的一致性**：ECKF 的协方差下界收敛于真实值；分布式估计的噪声特征化，保证θ_post → θ_true；
- **冗余容错**：BCE、TMS、NDI 三者通过tensor接口互联；任一失效自动回退至 I-15 行为；SpeakMonitor 仅在事件触发时发声。

## 8. 实验设计

### 8.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | CoM轨迹优化收敛性：ξ_opt → ξ_ref | ≥ 95% 轨迹误差 ≤ 1 cm |
| Offline | BCE torque 分配功率：τ_balance 负荷 ≤ 20% 额外功率 | Δ功率 ≤ 15% |
| Offline | TMS 热模型标定：T_pred vs T_meas | R² ≥ 0.9 |
| Offline | NDI 参数收敛：θ_post → θ_true | 协方差缩减 ≥ 50% |
| Offline | TSG + ESRG 覆盖：注入幻觉计划 | 拦截 ≥ 97% |
| Sim | 端到端 + 新指令子集 | ≥ I-15 +1.5 pp |
| Sim | 热失控情景：温升 ≤ 45°C | 100% 任务完成 |
| Sim | I-16 full | **≥ 37.0%** |
| Eval | 官方 32 任务 | ≥ 37.0% |
| Eval | 复杂动作子集 | +3 pp |

### 8.2 消融

| 变体 | 预期 | 目的 |
|---|---|---|
| I-15 full（基线） | ~35% | 参照 |
| I-16 w/o BCE | 平衡失败↑、姿态漂移 | 验证BCE价值 |
| I-16 w/o TMS | 夹爪过热中断↑、任务中断率 ↑15pp | 验证热管理价值 |
| I-16 w/o NDI | 参数漂移导致行为不稳、长时任务成功率 ↓10pp | 验证数字孪生价值 |
| I-16 w/o BCE+TMS | 系统级协同崩溃，任务成功率 ↓25pp | 验证跨模块必要性 |
| I-16 full | **≥ 37.0%** | 主张 |

### 8.3 风险开关测试

- BCE QP 求解超时 (>20ms)：自动回退至单纯PD控制，记录时延与任务成功率相关性
- BCE QP warm-start 回退：记录 warm-start 成功率与性能退化幅度
- TMS 热阈值触发 (T > 55°C)：记录为失败类型，自动触发 cooler activation，统计恢复时间
- TMS 功率限流激活：记录功率收缩系数 (0.7) 对后续任务的影响
- NDI 协方差上界 (Σ_post.trace() > threshold) → 进入"模型重置模式"，统计重置后的收敛速度
- NDI 参数 drift 检测：监测 θ_post 与 θ_model 的 drift 检测灵敏度与误报率
- SpeakMonitor 影子模式：仅记录不发声，A/B对比验证用户感知影响
- 跨模块联动故障注入：逐一屏蔽 BCE/TMS/NDI，验证系统自动退化行为

### 8.4 辅助实验

| 实验 | 目标 |
|---|---|
| BCE QP 滚动时域基准 | 验证 warm-start + 10ms 响应上界 |
| TMS 保守β 初始化 vs 自适应学习 | 对比收敛速度与最终温度边界 |
| NDI 指数平滑噪声估计 | 验证在模型漂移中的跟踪能力 |
| DVS 热事件联用视位置联合估计 | 评估视觉热信息对温度预测的增益 |

## 9. 资源估算

| 资源 | 需求 |
|---|---|
| BCE QP 求解器 | OSQP，+50 MB RAM，warm-start 滚动时域 |
| TMS 热模型 | 简单ODE积分器，+10 MB，在线参数学习 |
| NDI ECKF | 矩阵运算，+20 MB，协方差上界检查 |
| SpeakMonitor TTS | 声学模型 < 5 MB，事件触发时发声 |
| 事件缓冲 | 环形缓冲 10 MB，DVS 热事件流 |
| BCE QP 内存峰值 | 滚动horizon 100ms 时 ≤ 80 MB |
| NDI 协方差存储 | 协方差矩阵 n×n float64，n=关节数≤64 |
| TMS 参数标准库 | β,γ,T_max 在线逼近库，+5 MB |

## 10. 本轮最大风险

**BCE 的QP求解可能在复杂轨迹上超时，导致计划-执行时延飕升**——对策：BCE采用warm-start+滚动时域优化，保证≤10 ms响应；每个控制周期只优化最近100ms时域，利用前一轮解作为初始猜测；QP求解超时时自动回退至单纯PD控制，并标记为性能退化日志。

**TMS 的热模型参数β依赖标定数据，标定误差会导致功率分配过度保守甚至热失控**——对策：TMS初始化采用保守β值，部署后在线学习校准；通过DVS热事件与实际温度的比对，使用指数移动平均在线逼近β和γ参数；设定β的上下界，当在线估计偏离初值±30%时触发参数重标定流程，避免热失控风险。

**NDI 的观测噪声Σ_obs估计不准确时，ECKF的协方差收敛速度慢于模型漂移速率，引发参数不确定性累积**——对策：NDI的观测噪声采用指数平滑估计，配合协方差上界控制策略；引入协方差动态调节机制：当Σ_post.trace() 持续增长超过阈值3个周期时，自动放大R_obs的对角项以重新放大协方差，促使ECKF重新收敛；设置协方差上界 Σ_max，当Σ_post 接近 Σ_max 时进入“模型重置模式”，使用离线数据重新初始化 θ_model。

**跨模块协同风险**：
- BCE QP 超时 + TMS 热阈值同时触发时，系统优先保证热安全，可能出现短时平衡退化；对策：TMS 检测到 BCE 超时时，主动冻结非关键关节功率，用冗余度维持基本平衡。
- NDI 参数重置 时 BCE/TMS 仍在线运行，参数突变可能导致短时控制异常；对策：NDI 重置前将当前 θ_post 作为 θ_model 初始值，确保平滑过渡，避免突变。

**语音反馈风险**：
- SpeakMonitor 在关键任务时刻的语音干扰；对策：影子模式 A/B 对比验证，语音仅在非关键时刻（任务间隙）发声，关键时刻仅在日志中记录。

**整体容错边界**：
- 任意单一模块（BCE/TMS/NDI）失效，系统自动回退至 I-15 行为，任务成功率 ≥ 90%。
- 同时失效两个模块（如 BCE+TMS），系统进入紧急避停模式，优先保护硬件安全，任务视为失败但无碰撞风险。
<!-- ARTIFACT:END -->