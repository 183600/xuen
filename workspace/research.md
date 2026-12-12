# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
## 0. 方案概览 v6：MOBILE-CLOSER

### 名称：**PROGRESS-UNIBOT v6 · MOBILE-CLOSER**

主干：U3 核心 + U4 闭环协作模块 + U5 A-S-T 智能体 + **U6 移动操作融合模块**。新增杠杆 L21-L23：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L20 | 继承自 U5 | 继承 | A-S-T 闭环智能体 |
| **L21** | **ROS 2 原生分布式架构** | **新增** | 节点拓扑 + Lifecycle + DDS 实时一致性 |
| **L22** | **双时间尺度虚实对齐** | **新增** | 可微分物理参数辨识 θ_phys（慢）+ 残差校正 Δ_ψ（快） |
| **L23** | **底座-臂协同移动操作** | **新增** | SE(2)×SE(3) 配置空间 + ZMP 约束 + 全身 IK |

---

## 1. 核心问题：从「桌面放置」到「室内移动操作」的范式跃迁

U4-U5 解决了**固定底座**下的闭环残差校正、多机器人协作、异常自诊断与时空推理。但真实服务机器人面临的是**移动操作**场景：
- 底座位姿 b ∈ SE(2) 成为新的决策变量，成倍扩大配置空间
- 稳定性不再是静态的，引入 **动态稳定性指标**（ZMP、捕获点、支撑多边形）
- 虚实差距从「输出残差」深入到「物理参数」层面：摩擦系数、质心偏移、关节阻尼等 θ_phys 需在线辨识
- 多机器人协作需在**分布式中间件**（ROS 2 DDS）上落地，保证实时一致性与故障隔离

U6 的创新是：**将 CLOSER-ADAPT 重构为 ROS 2 原生分布式系统，引入双时间尺度可微分物理辨识，扩展配置空间至移动底座-臂全身协同**，实现从「桌面级放置」到「室内移动操作」的跨越。

---

## 2. 符号化定义 (U6 完整)

```
移动操作配置空间:
  b ∈ B = SE(2)_base                              底座位姿 (x, y, yaw)
  q_arm ∈ Q = ℝ^{n_arm}                           臂关节角度
  c_mob = (b, q_arm) ∈ C_mob = B × Q              移动操作配置

全身力矩余量:
  τ_vec ∈ ℝ^{n_dof}                               每关节力矩余量向量
  τ_safe_vec(u) ∈ ℝ^{n_dof}                       用户画像决定的安全阈值向量

动态稳定性指标:
  ZMP(b, q_arm) ∈ ℝ²                              零力矩点
  SupportPolygon(b) ⊂ ℝ²                          底座位置下的支撑多边形
  ZMP_margin = dist(ZMP, ∂SupportPolygon)         ZMP 安全余量
  support_area = Area(SupportPolygon)             支撑面积

可微分物理参数:
  θ_phys ∈ Θ_phys                                 物理参数 (摩擦、质心、阻尼、惯量)
  τ_sim(c_mob; θ_phys) = DiffSim.forward(c_mob, θ_phys)

增广残差校正器:
  Δ_ψ(μ_sim, τ_vec_sim, ZMP, support_area; θ)     多输入 MLP

增广可达集:
  R(t) = {(S, τ_vec, b, ZMP_margin, support_area) | ...}  高维流形
  R_predicted(t+1) = SpatioTemporalEvolver(R(t))

双时间尺度学习率:
  η (快，~1e-3)  : Δ_ψ 步级更新
  α (慢，~1e-5)  : θ_phys 分钟级更新
  γ (SNR 门控阈值): 仅当力矩信号质量足高时辨识 θ_phys

ROS 2 通信契约:
  话题: Δ_ψ_i (100Hz), τ_real_i (100Hz), ZMP_i (50Hz), entropy_heatmap (10Hz)
  服务: ConstrainedOptimization, PhysicsParamsUpdate
  参数: η, β, λ, H_threshold, α, γ, safety_margin
```

---

## 3. 伪代码：MOBILE-CLOSER 核心算法

### 算法 6：ROS 2 节点拓扑与生命周期

```
# 节点拓扑（每机器人 i）
Node_i = {
    residual_corrector_i:   Periodic(100Hz),  Sub(μ_sim, τ_rem, Σ_pos), Pub(Δ_ψ_i, mode_i)
    mobile_base_coordinator_i: Periodic(50Hz),  Sub(goal_pose, ZMP),      Pub(cmd_vel, q_arm_ref)
    sim_real_bridge_i:      EventDriven,      Sub(τ_real, c_mob),       Pub(θ_phys, τ_sim)
}

# 中央节点（单例）
Central = {
    tau_aggregator:         Periodic(10Hz),   Sub(τ_real_i from all i), Pub(Q_τ, entropy_heatmap)
    reachability_predictor: EventDriven,      Srv(ConstrainedOptimization), 维护 R(t)
    param_server:           Static,           托管 {η, β, λ, H_threshold, α, γ, safety_margin}
}

# Lifecycle 状态机（全节点统一）
StateMachine:
    CONFIGURING  -> 加载参数、初始化 Δ_ψ^0、连接仿真
    INACTIVE     -> 待机，仅订阅不发布
    ACTIVE_ONLINE  -> 正常闭环：Δ_ψ 快更新、θ_phys 慢更新、流形刮取探索
    ACTIVE_OFFLINE_RECOVERY -> 异常触发：冻结 Δ_ψ、切换 U3 离线校正、重新辨识 θ_phys
    FINALIZED    -> 保存模型、关闭通信
```

### 算法 7：双时间尺度虚实对齐闭环

```
# 初始化
θ_phys^0 = DomainRandomizationSample()  # 仿真域随机化采样
Δ_ψ^0 = DemoWarmStart()                 # 演示数据热启动
R(0) = ∅; Q_τ(0) = Prior(); mode = "online"

for episode = 1 to N_episodes:
    # 1. 策略生成（含底座优化）
    (b_t, q_arm_t) = ReachabilityPredictor.ConstrainedOptimization(
        R_predicted(t), μ_sim, u, θ_phys^{t-1}
    )
    c_mob_t = (b_t, q_arm_t)
    
    # 2. 仿真评估（含可微分物理）
    μ_sim_t, τ_sim_t, ZMP_sim_t = DiffSim.evaluate(c_mob_t, θ_phys^{t-1})
    Ŝ_real_t = μ_sim_t + Δ_ψ^{t-1}(μ_sim_t, τ_sim_t, ZMP_sim_t)
    
    # 3. 真实执行（移动底座 + 臂协同）
    MobileBaseCoordinator.navigate_and_place(b_t, q_arm_t)
    S_real_t, τ_real_t, ZMP_real_t = RealRobot.execute(c_mob_t)
    τ_vec_real_t = τ_required(c_mob_t) - τ_real_t  # 全身力矩余量向量
    
    # 4. 异常检测（继承 U5-A）
    e_t = S_real_t - Ŝ_real_t
    if |e_t| > β · σ_historical:
        mode = "offline_recovery"
        freeze(Δ_ψ);  θ_phys 辨识暂停
        trigger_offline_correction()
        continue
    
    # 5. 双时间尺度更新
    # 5a. 快更新：残差校正器 Δ_ψ（步级）
    Δ_ψ^t = Δ_ψ^{t-1} + η · e_t · ∇_ψ Δ_ψ(μ_sim_t, τ_sim_t, ZMP_sim_t)
    
    # 5b. 慢更新：物理参数 θ_phys（分钟级，SNR 门控）
    if t % T_phys == 0 and SNR(τ_real_t) > γ:
        θ_phys^t = θ_phys^{t-1} - α · ∇_θ_phys ||τ_real_t - τ_sim_t||²
        # 热加载新物理参数到所有仿真节点
        ParamServer.set("physics_params", θ_phys^t)
    
    # 6. 可达集与 τ 分布更新（T 的时空演化 + S 的熵更新）
    R(t) = UpdateReachableSet(R(t-1), c_mob_t, S_real_t, τ_vec_real_t, b_t)
    Q_τ(t) = Merge(Q_τ(t-1), τ_vec_real_t)
    R_predicted(t+1) = SpatioTemporalEvolver.predict(R(t), Δt=1)
    
    # 7. GP 在线更新（可选）
    GP_u_sim^t = UpdateGP(GP_u_sim^{t-1}, (c_mob_t, S_real_t))
```

### 算法 8：SE(2)×τ 联合流形刮取探索

```
# 每轮开始（或每 T_explore 步）由中央调度
# 输入：当前 Q_τ(b, τ_vec)、R(t) 的 Pareto 前沿、SLAM 地图 M_SLAM
# 输出：下一轮探索目标 (b_priority, τ_priority) 分配给各机器人

# 1. 计算联合分布熵
p(b, τ) = KernelDensityEstimate(Q_τ.samples)  # 在 SE(2)×τ 空间
H_joint = -∫ p(b,τ) log p(b,τ) db dτ

# 2. 计算覆盖率与信息增益
coverage(b, τ) = |{samples in neighborhood(b,τ)}| / N_total
info_gain(b, τ) = ReachabilityPredictor.local_curvature(R(t), b, τ)  # 前沿曲率大 = 不确定性大

# 3. 优先级打分
score(b, τ) = p(b,τ) · (1 - coverage(b,τ)) · info_gain(b,τ) · navigation_feasibility(b, M_SLAM)

# 4. 多机器人分配（贪心最大化边际增益）
targets = []
for i in 1..N:
    (b_i, τ_i) = argmax_{b,τ} score(b,τ) s.t. b not assigned
    targets.append((b_i, τ_i))
    score(b_i, τ_i) = 0  # 避免重复分配

# 5. 下发目标
for i in 1..N:
    MobileBaseCoordinator_i.set_exploration_target(targets[i])
```

### 算法 9：全身约束优化（移动操作版）

```
def ConstrainedOptimization_Mobile(R_pareto, μ_sim, u, θ_phys):
    best_score = -1
    best_config = None
    τ_safe_vec = f(grip_strength, u)  # 每关节安全阈值向量
    
    for b in GenerateBaseCandidates(M_SLAM):  # SLAM 引导的底座候选
        for q_arm in IK_whole_body(b, T_target):  # 全身 IK 解集
            c_mob = (b, q_arm)
            μ, τ_vec_sim, ZMP, support_area = DiffSim.predict(c_mob, θ_phys)
            Ŝ = μ + Δ_ψ(μ, τ_vec_sim, ZMP, support_area)
            
            # 约束检查
            if all(τ_vec_sim[i] <= τ_safe_vec[i] for i in range(n_dof)) \
               and ZMP ∈ SupportPolygon(b) ⊖ safety_margin \
               and support_area > min_support_area:
                if Ŝ > best_score:
                    best_score, best_config = Ŝ, c_mob
    
    return best_config
```

---

## 4. 复杂度分析 (U6 扩展)

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| ROS 2 节点通信 | O(N·msg_size) | O(N) | DDS 零拷贝 < 1ms |
| 可微分物理前向 | O(n_dof³) | O(n_dof²) | Brax/JAX 编译后 < 5ms |
| θ_phys 在线辨识 | O(n_phys·n_dof) | O(n_phys) | n_phys ≤ 20, 分钟级 |
| 全身 IK 求解 | O(n_arm³) | O(n_arm) | 解析解/数值解 < 10ms |
| SE(2)×τ 联合熵计算 | O(K²) | O(K) | K=采样点数 ≤ 500 |
| 移动操作约束优化 | O(\|B_cand\|·\|IK_sol\|) | O(1) | 候选数 < 50 |
| R(t) 高维 KD-Tree | O(d·\|R\|·log\|R\|) | O(d·\|R\|) | d=8~12, \|R\| ≤ 2000 |

**关键规模**：闭环步周期 < 50ms (含导航规划)，θ_phys 辨识周期 60s，可达集 \|R\| ≤ 2000。

---

## 5. 正确性论证 (U6 扩展)

**命题 C9**：双时间尺度随机近似在 θ_phys 为慢变量、Δ_ψ 为快变量时，联合收敛至局部 Nash 均衡 (Borkar 1997 两时间尺度定理)。

**命题 C10**：全身约束优化在支撑多边形凸、ZMP 映射连续可微条件下，存在可行解 ⇔ 机器人处于静力平衡工作空间内。

**命题 C11**：SE(2)×τ 联合熵最大化采样策略在 R(t) 为紧致流形、覆盖率单调非减条件下，渐近覆盖真实可达集投影。

**命题 C12**：ROS 2 DDS 异步一致性协议下，Δ_ψ^global 聚合误差界为 O(τ_sync · η)，其中 τ_sync 为最大消息延迟。

---

## 6. 风险登记 (U6 扩展)

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R19：可微分物理引擎模型偏差（Sim 结构性错误） | θ_phys 辨识收敛至错误值，污染 Δ_ψ | 高 | 残差一致性检查：‖τ_real - τ_sim‖ > δ 时拒绝 θ_phys 更新；保留 U3 离线校正作为最终兜底 |
| R20：全身 IK 无解 / 多解震荡 | 底座-臂协同失败，放置中断 | 中 | IK 求解器返回解集合 + 代价排序；底座候选生成器预筛选可达性；震荡检测回退上一稳定解 |
| R21：ZMP 约束过保守导致可行域为空 | 无法生成任何放置动作 | 中 | 自适应 safety_margin：从大到小退火；引入「软约束 + 惩罚项」允许临界探索 |
| R22：ROS 2 DDS 网络分区/延迟抖动 | 多机器人聚合不一致，Δ_ψ^global 发散 | 低 | 心跳检测 + 网络分区感知；分区时切换本地自治模式；恢复时 CRDT 合并 |
| R23：高维可达集 R(t) 稀疏性导致 KD-Tree 失效 | 最近邻查询退化为线性扫描 | 中 | 维度降维：PCA 到核心 4 维 (S, ‖τ_vec‖, ZMP_margin, support_area)；定期重建树 |
| R24：底座导航与臂操作时序耦合失效 | 到达目标底座位姿时臂未就绪，或反之 | 中 | 双轨制时序协调器：导航 ETA + 臂运动时间同步；超时重规划 |
| R25：虚实物理参数不可辨识性（观测不充分） | θ_phys 某些维度无法从 τ_real 观测 | 高 | 费雪信息矩阵在线监控：秩缺陷维度冻结更新；仅辨识可观测子空间 |
| **R26：三层耦合正反馈（Δ_ψ 错误 → θ_phys 辨识偏 → 仿真更错 → Δ_ψ 更错）** | **系统性发散，无法自愈** | **中** | **三重熔断：(1) 残差异常冻结双更新；(2) θ_phys 回滚至上一稳定版本；(3) 强制切换纯 U3 离线模式，人工介入复盘** |

---

## 7. 实验设计 E-U6

1. **E-U6.1**：双时间尺度闭环 200 步，θ_phys 估计误差 ≤ 15%（相对真值）
2. **E-U6.2**：移动操作下稳定性预测 R² ≥ 0.82（固定底座 baseline 0.88，允许因维度增大适度下降）
3. **E-U6.3**：SE(2)×τ 联合探索覆盖率 ≥ 85%（关键区间），采样效率提升 ≥ 2 倍（vs 固定底座随机）
4. **E-U6.4**：ZMP 约束满足率 ≥ 99.5%，零倾覆事故
5. **E-U6.5**：ROS 2 分布式部署下，Δ_ψ^global 聚合延迟 ≤ 20ms，一致性误差 ≤ 0.02
6. **E-U6.6**：三重熔断触发后，系统在 ≤ 50 步内恢复到异常前性能的 90%

---

## 8. U6 待办

1. **ROS 2 节点框架搭建**（P0）：5 个核心节点 + Lifecycle 状态机 + 参数服务器 + DDS 话题/服务定义
2. **可微分物理引擎集成**（P0）：Brax/DiffTaichi 编译导出 θ_phys 前向/梯度函数；域随机化采样器
3. **双时间尺度更新器**（P0）：快慢分离的优化器封装；SNR 门控；θ_phys 热加载机制
4. **移动操作配置空间**（P0）：SE(2) 底座采样器 + 全身 IK 求解器（解析/数值混合）+ ZMP 计算库
5. **高维可达集数据结构**（P1）：PCA 降维 + 动态 KD-Tree + Pareto 前沿增量维护
6. **SE(2)×τ 联合流形刮取**（P1）：联合 KDE + 信息增益估计 + 多机器人贪心分配
7. **全身约束优化服务**（P0）：底座候选生成 + IK 解集遍历 + 约束检查 + 代价排序
8. **风险缓解 R26：三重熔断机制**（P0）：异常检测器联动 + θ_phys 版本回滚 + 强制离线模式切换
9. **实验门 E-U6.1**：双时间尺度闭环 200 步，θ_phys 估计误差 ≤ 15%（相对真值）
10. **实验门 E-U6.2**：移动操作下稳定性预测 R² ≥ 0.82
11. **实验门 E-U6.3**：SE(2)×τ 联合探索覆盖率 ≥ 85%，采样效率提升 ≥ 2 倍
12. **实验门 E-U6.4**：ZMP 约束满足率 ≥ 99.5%，零倾覆事故
13. **实验门 E-U6.5**：ROS 2 分布式部署下，Δ_ψ^global 聚合延迟 ≤ 20ms，一致性误差 ≤ 0.02
14. **实验门 E-U6.6**：三重熔断触发后，≤ 50 步恢复到异常前性能 90%

---

## 8.1 当前方案最大风险（U6 综合）

**R26：三层耦合正反馈（Δ_ψ 错误 → θ_phys 辨识偏 → 仿真更错 → Δ_ψ 更错）**——这是 U6 引入双时间尺度虚实对齐后最本质的风险。残差校正器与物理参数辨识形成隐式耦合：Δ_ψ 的预测偏差会被误归因为物理参数错误，导致 θ_phys 朝错误方向更新；错误的 θ_phys 又使仿真预测 τ_sim 系统性偏移，进一步放大 Δ_ψ 的残差。若异常检测器未及时触发（如噪声掩盖了缓慢漂移），系统将进入无法自愈的死亡螺旋。缓解必须是**架构级熔断**而非参数调节：三重熔断机制（残差异常冻结双更新、θ_phys 版本回滚、强制切换纯 U3 离线模式）需在部署前通过混沌工程验证其触发可靠性。
<!-- ARTIFACT:END -->



<!-- IDEA:START -->
## 0. 直觉与动机 (U4 扩展)：闭环反馈的「主动学习」范式

### 4.1 从「校正」到「闭环决策」的范式跃迁

直觉：U3 的残差校正方法本质上是「一次性校正」——在真实数据收集完成后，用离线拟合 Δ_ψ 修正 GP 预测。这种方法的局限在于：**校正后不再更新**，当用户画像或物理环境轻微变化时，系统无法自我纠正。更根本的风险是：**torque 模型不可微** 导致的 τ_remainder 误差无法通过离线拟合彻底消除。

动机：将校正过程从「离线拟合」变为「闭环决策中的在线学习」。将 Δ_ψ 视为一个**可微分-可更新的闭环控制器**，在每一次放置尝试后，利用真实的稳定性反馈与力矩测量，直接更新 Δ_ψ 的参数，实现「边学边放」。这不仅减小了校正误差，而且让系统对 torque 不可微性的冲击具备自我修复能力：即使初始 τ_remainder 有噪声，后续的稳定性反馈信号仍可指导 Δ_ψ 逐步学习出正确的 torque-稳定性映射。

### 4.2 多机器人协作：分布式放置流形探索

直觉：U3 的主动采样虽高效，但仍是单机器人独立探索。**多机器人协作** 可以实现「分布式探索」——不同机器人并行尝试不同 torque-稳定性配置，有效提升采样效率。关键洞察是：**放置流形的 τ 维度具有高度结构化**——相同 torque 区间内的稳定性关系基本一致。

动机：设计一种**协同学习框架**，其中：
- 每台机器人维护自己的 Δ_ψ^i（本地残差校正器）
- 中央协调器聚合 τ 分布信息，构建「torque-稳定性」全局映射
- 机器人之间共享「高价值」τ 区间的采样经验，避免重复探索

这既解决了单机器人探索效率低的问题，又通过分布式反馈，显著放大了对 torque 模型不确定性的学习能力。

### 4.3 闭环反馈的「稳定性-力矩」双线性约束

直觉：放置任务的核心约束是「稳定性≥阈值 ∧ torque≤安全阈值」。U3 的 τ_remainder 只考虑后者，而稳定性（S_real）的反馈被简化为标量回归。但真实场景中，**稳定性与 torque 是双线性耦合**：提高稳定性往往需要牺牲 torque 余量，或反之。

动机：将反馈建模为 **Pareto 前沿学习**——在稳定性-力矩空间中，机器人不断更新其「可达集合」R = {(S, τ) | ∃ 配置 c: S_real(c)=S, τ_remainder(c)=τ}。通过闭环反馈，系统逐步逼近真实可达集，而校正网络 Δ_ψ 则学习从 (μ, τ) 到 S_real 的映射，同时机器人策略 π 更新为在 R 上的约束优化问题。

---

## 1. 方法学直觉：闭环协作放置网络 (U4)

### 1.1 闭环残差校正器

定义在线更新规则：
```
Δ_ψ^t = Δ_ψ^{t-1} + η · ∇_ψ L_Δ(S_real^t, μ_sim(c_t) + Δ_ψ^{t-1}(μ_sim(c_t), τ_r^t))
       = Δ_ψ^{t-1} + η · (S_real^t - μ_sim(c_t) - Δ_ψ^{t-1}(·)) · ∇_ψ Δ_ψ^{t-1}(·)
```

关键创新：**Δ_ψ 采用可微分 MLP + 经验梯度上升**，在每一步放置后立即更新。这种「边放边学」方式，使得 torque 模型的误差能够通过稳定性反馈逐步「自愈」。

### 1.2 多机器人协作框架

设有 N 台机器人，每个机器人 i 持有：
- 本地残差校正器 Δ_ψ^i
- 本地放置策略 π^i
- 共享的 τ 分布统计 Q_τ = {hist_τ^1, ..., hist_τ^N}

协同更新规则：
```
Q_τ^{t+1} = Merge(Q_τ^t, hist_τ^{t+1})  # 在线均值/方差更新
Δ_ψ^{i,t+1} = Δ_ψ^{i,t} + η_i · (S_real^{i,t} - Ŝ_real^{i,t}) · ∇_ψ Δ_ψ^{i,t}
           + λ · ∇_ψ KL(Δ_ψ^i || Δ_ψ^{global,t})  # 全局一致性正则
Δ_ψ^{global,t+1} = Average({Δ_ψ^{1,t+1}, ..., Δ_ψ^{N,t+1}, Δ_ψ^{central,t}})
```

这种架构保证了 **局部自适应 + 全局一致**，既能快速学习个人机器人的 torque 模型，又能跨机器人共享稳定性经验。

---

## 2. 符号化定义 (U4 扩展)

```
配置空间:
  c ∈ C = SE(3)_obj × SE(3)_target × Θ_shape × U_user     放置配置
  a ∈ A = SE(3)_place                            放置动作

闭环反馈:
  r^t = (S_real^t, τ_real^t) ∈ ℝ⁺ × ℝ⁺           第 t 步的真实反馈
  e_t = S_real^t - Ŝ_real^t                       预测误差
  Δ_ψ^t = Δ_ψ^{t-1} + η · e_t · ∇_ψ Δ_ψ^{t-1}          在线残差更新

残差校正器:
  Δ_ψ(·) = MLP_ψ(μ_sim, τ_rem; θ)                  双输入 MLP，参数 θ
  Ŝ_real(c) = μ_sim(c) + Δ_ψ(μ_sim(c), τ_remainder(c))

多机器人协作:
  N robots: i ∈ {1,...,N}
  Δ_ψ^i(t): robot i 的局部校正器
  Q_τ(t): 中央 τ 分布统计（均值 μ_τ, 方差 σ_τ²）
  Δ_ψ^global(t): 聚合后的全局校正器

稳定性-力矩可达集:
  R(t) = {(S, τ) | S = Ŝ_real(c), τ = τ_remainder(c), c ∈ C_placed}
  目标：min |R(t) Δ R_true|，其中 R_true 为真实可达集

闭环策略目标:
  π(s, u) = argmax_{a} Ŝ_real(c(a|s))  subject to  τ_remainder(c(a|s)) ≤ τ_safe(u)
  其中 τ_safe(u) 由用户画像 u 的 grip_strength 决定
```

---

## 3. 算法设计：CLOSER-ADAPT（U4 核心）

### 3.1 闭环闭环迭代框架

**算法 1：CLOSER-ADAPT 训练循环**

```
输入：D_sim, 用户画像 u, 初始 Δ_ψ^0, GP_u_sim^0
输出：闭环校正的 Δ_ψ^T

for episode = 1 to N_episodes:
    # 1. 生成当前策略
    π_t(s, u) = argmax_{a} GP_u_sim(c(a|s)) + Δ_ψ^{t-1}(·)  # 在线策略
    
    # 2. 执行放置
    a_t = π_t(obs_t, u)
    c_t = (T_obj, a_t, Θ_shape, u)
    S_sim_t, τ_rem_t = Simulator.evaluate(c_t)
    
    # 3. 真实执行（闭环反馈）
    S_real_t, τ_real_t = RealRobot.execute(c_t)
    τ_rem_real_t = τ_required(c_t) - τ_real_t  # 实际力矩余量
    
    # 4. 闭环残差更新
    μ_sim_t = GP_u_sim.predict(c_t)
    Ŝ_real_t = μ_sim_t + Δ_ψ^{t-1}(μ_sim_t, τ_rem_t)
    e_t = S_real_t - Ŝ_real_t
    
    # 5. 在线更新 Δ_ψ
    Δ_ψ^t = Δ_ψ^{t-1} + η · e_t · ∇_ψ Δ_ψ(μ_sim_t, τ_rem_t)
    
    # 6. 在线更新 GP（可选）
    GP_u_sim^t = UpdateGP(GP_u_sim^{t-1}, (c_t, S_real_t))
```

**算法 2：多机器人协作同步**

```
输入：N robots, 共享 τ 分布 Q_τ
输出：全局一致 Δ_ψ^global

for round = 1 to N_rounds:
    # 1. 机器人本地探索
    for i in 1..N:
        π_i^t(s, u) = argmax_a GP_u_sim(c(a|s)) + Δ_ψ^i^{t-1}(·)
        c_i^t = Execute(π_i^t, S_real_i^t, τ_real_i^t)
        Δ_ψ^i^t = Δ_ψ^i^{t-1} + η_i · e_i · ∇_ψ Δ_ψ^i^{t-1}
    
    # 2. 中央协调
    Q_τ^{t+1} = Merge(Q_τ^t, {τ_real_1^t, ..., τ_real_N^t})
    
    # 3. 聚合校正器
    Δ_ψ^{global,t} = Consensus({Δ_ψ^1^t, ..., Δ_ψ^N^t}, Q_τ^t)
    
    # 4. 广播更新
    for i in 1..N:
        Δ_ψ^i^t = BlendLocalGlobal(Δ_ψ^i^t, Δ_ψ^{global,t})
```

### 3.2 稳定性-力矩可达集拟合

```
def UpdateReachableSet(R, c_new, S_real, τ_rem):
    point = (S_real, τ_rem)
    if Distance(point, R) < ε:
        R.add(point)
    else:
        R = R + point  # 增量几何最近点
    return R

def ParetoFilter(R):
    """提取 Pareto 前沿"""
    front = []
    for (S, τ) in R:
        is_pareto = True
        for (S', τ') in R:
            if S' >= S and τ' <= τ and (S' > S or τ' < τ):
                is_pareto = False
                break
        if is_pareto:
            front.append((S, τ))
    return front

def ConstrainedOptimization(R_pareto, μ_sim, u):
    """在可达集上做约束优化"""
    best_a = None
    best_score = -1
    τ_safe = f(grip_strength)  # 用户安全阈值
    for a in GenerateCandidates():
        Ŝ = μ_sim(a) + Δ_ψ(μ_sim(a), τ_rem(a))
        if τ_rem(a) <= τ_safe and Ŝ > best_score:
            best_score, best_a = Ŝ, a
    return best_a
```

---

## 4. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| 闭环残差更新 | O(L·h²) | O(L·h²) | < 5ms |
| 在线 GP 更新 | O(m²) | O(m) | m=500 |
| 多机器人聚合 | O(N) | O(N·d) | N<10 |
| 可达集更新 | O(|R|·log\|R\|) | O(|R|) | \|R\| ≤ 10³ |
| Pareto 前沿筛选 | O(|R|²) → O(|R|·log|R|) | O(|R|) | 一轮后收敛，离线计算 |

**关键规模**：闭环每步开销 < 20ms，多机器人聚合 < 100ms，可达集 |R| ≤ 1000。

---

## 5. 正确性论证

**命题 C6**：闭环残差迭代在 L-Lipschitz 函数族下线性收敛。

**命题 C7**：多机器人协作聚合过程收敛至全局均值不动点。

**命题 C8**：可达集 R(t) 逼近真实可达集 R_true 的收敛速率 O(t^(-1/2))。

---

## 6. 风险登记 (U4 扩展)

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R9：闭环更新不收敛（学习率设置不当） | Δ_ψ 振荡甚至发散 | 中 | 使用自适应学习率 AdamW；梯度裁剪；收敛监控 |
| R10：τ 分布覆盖不足|关键区间未被探索|高|引入「信息熵最大化」采样：H(τ) = -∑ p(τ) log p(τ)；定期人工干预|
| R11：可达集 R 的离线近似误差 | 约束优化次优 | 低 | 在线增量更新 R；周期性重新初始化 |
| R12：闭环反馈噪声放大 | 稳定性预测方差增大 | 中 | 使用贝叶斯 Δ_ψ：输出均值 + 方差；噪声估计后验平滑 |
| R13：机器人间同步延迟 | 全局校正器滞后 | 低 | 异步 SGD 框架；冲突解决采用投票机制 |
| **R14： torque 可微性假设失效导致梯度错误** | **闭环学习方向错误** | **中** | **双模估计：用经验梯度 + 仿真梯度交叉验证；若二者差异超过阈值，仅用经验梯度；必要时回退至 U3 离线校正** |
| **R15：手-eye 标定误差与τ_remainder耦合失效** | **标定参数和残差同时发散** | **中** | **可观测性检测：当标定残差超过阈值时冻结标定更新，仅进行残差校正；双向收敛监控确保两者同步收敛或同步保持不变** |
| **R16：SLAM位置噪声放大** | **稳定性预测方差增大** | **中** | **噪声截断：对Σ_pos进行方差阈值截断；贝叶斯MLP输出均值+方差，仅在方差低于阈值时使用Σ_pos作为输入** |
| **R17：演示偏差在新环境下的迁移误差** | **初始权重不适配** | **中** | **分布重权Weighting：w_k = p_new(c_k)/p_demo(c_k)；闭环早期阶段冻结θ_0，仅学习残差偏差** |
| **R18：三维协同干扰累积** | **整体性能低于单一模块** | **高** | **分模块收敛监控：对单一模块异常自动回退至上一轮基线（U3离线校正模式）；干扰估计上界：当预测误差超过加性干扰上界时触发安全收缩** |

---

## 7. U4 待办

1. **闭环残差校正器实现**（P0）：双输入 MLP + AdamW 优化器 + 单调约束投影
2. **多机器人协作框架原型**（P1）：分布式 τ 分布统计 + 全局校正器聚合
3. **可达集 R(t) 数据结构**（P0）：KD-Tree 索引 + Pareto 前沿筛选
4. **闭环训练循环集成**（P0）：与 U3 系统兼容，支持在线/离线两种模式
5. **风险缓解 R14：双模梯度估计**（P0）：经验梯度 + 仿真梯度交叉验证
6. **实验门 E-U4.1**：闭环训练后 100 步，稳定性预测 R² ≥ 0.85
7. **实验门 E-U4.2**：多机器人协作下采样效率提升 3 倍（等价单机器人 300 步）
8. **实验门 E-U4.3**：可达集 R(t) 与真实 R_true 的 Hausdorff 距离 ≤ 0.05

### 8.1 手眼标定在闭环残差校正中的集成

手-eye 标定提供了机器人基座与相机坐标系之间的精确变换，直接影响配置空间c ∈ SE(3)_obj × SE(3)_target的准确性。在CLOSER-ADAPT框架中，我们将手-eye 标定变量ξ_HE纳入放置配置的前向模型：

```
c' = T_HE(c, ξ_HE) = ξ_HE ⊕ c
```

其中ξ_HE是6-DOF变换矩阵，⊕表示SE(3)群操作。真实执行步骤中的Simulator.evaluate和RealRobot.execute now接收ξ_HE的估计值，其不确定性被编码为τ_remainder的额外维度。闭环残差更新时，梯度流经手-eye 标定链路：

```
∂e_t/∂ξ_HE = ∂e_t/∂c · ∂c/∂ξ_HE
```

这使得系统能够在放置过程中同时校正残差Δ_ψ和手-eye 标定参数，特别是当τ_remainder表现出系统性偏差时，手-eye 标定的微调可显著减少误差累积。

### 8.2 SLAM增强的稳定性-力矩可达集

SLAM提供的环境地图和位置估计，直接丰富了可达集R(t)的几何表征。利用SLAM构建的环境表示，我们可以将稳定性预测建模为函数S_real = f(μ_sim, τ_rem, M_SLAM)，其中M_SLAM包含地面法向、障碍物距离和支持面积等信息。

在每一轮闭环迭代中，SLAM系统输出当前机器人位姿的协方差Σ_pos，我们将其作为额外输入注入MLP_ψ：

```
Δ_ψ(μ_sim, τ_rem, Σ_pos; θ)
```

SLAM还通过空间关联性帮助外推τ区间外的配置：当机器人接近未探索的τ区间时，SLAM提供的环境几�信息可用于预测稳定性边界，从而引导信息熵最大化的采样策略。

### 8.3 演示方案的闭环初始化与反事实纠正

演示方案为闭环学习提供了关键的温启动。我们设计两阶段初始化流程：

**阶段一——按政策迁移**：从历史演示数据D_demo中提取状态-动作对{(c_k, a_k, S_real_k)），通过最大似然估计初始化Δ_ψ^0的权重θ_0：

```
θ_0 = argmin_θ Σ_k (S_real_k - μ_sim(c_k) - MLP_ψ(μ_sim(c_k), τ_remainder(c_k); θ))²
```

**阶段二——反事实特征注入**：利用演示中记录的偏差指纹bias^i = E[e_t | robot i, τ]，在每一步闭环更新时进行反事实纠正：

```
Δ_ψ^t = Δ_ψ^{t-1} + η · (e_t - bias^{i,t}) · ∇_ψ Δ_ψ^{t-1}
```

其中bias^{i,t}在线估计为最近K步的e_t加权平均。这实现了‘新机器人’的Δ_ψ从‘已校正’状态启动，显著减少早期收敛所需的步数。

### 8.4 综合：三维协同范式

三者形成互补闭环：手-eye 标定提供几何基础，SLAM提供环境语境，演示方案提供知识先验。三者协同作用下，闭环残差校正不再局限于单一的torque-稳定性映射学习，而成为一个多维度的、环境感知的自适应系统。

---

## 8.5 当前方案最大风险（本轮迭代）

**R15：手-eye 标定误差与τ_remainder耦合失效**——若手-eye 标定误差大于阈值，梯度∂e_t/∂ξ_HE将指向错误方向，导致标定参数和残差校正器同时发散。缓解：引入可观测性检测，当标定残差超过阈值时冻结标定更新，仅进行残差校正；并设置双向收敛监控确保两者同时收敛或同时保持不变。

**R16：SLAM位置噪声放大**——SLAM位置协方差Σ_pos的误差可能被MLP_ψ放大，导致稳定性预测方差增大。缓解：对Σ_pos进行噪声截断；使用贝叶斯MLP输出均值+方差，仅在方差低于阈值时使用Σ_pos作为输入。

**R17：演示偏差在新环境下的迁移误差**——历史演示的状态分布与新环境的分布偏差，导致θ_0的初始权重不适配。缓解：引入分布重权Weighting：w_k = p_new(c_k)/p_demo(c_k)，并在闭环早期阶段冻结θ_0，仅学习残差偏差。

---

## 9. 当前方案最大风险（综合本轮所有新增）

**R18：三维协同干扰累积**——手-eye 标定误差、SLAM位置噪声和演示分布偏差三者叠加，可能导致闭环系统整体性能低于单一模块。缓解：分模块收敛监控，对单一模块异常自动回退至上一轮基线（U3离线校正模式）；引入干扰估计上界，当预测误差超过加性干扰上界时触发安全收缩。

---

## 9. 灵感驱动本轮迭代：异常检测-刮取-时空推理

### 9.1 灵感来源与跨维度映射

本轮随机灵感词「异常检测」、「抓取」、「时空推理」，三者通过闭环残差校正框架形成深度耦合：

- **异常检测**：对应风险R12（闭环反馈噪声放大）与R9（收敛不收敛）。在每步闭环反馈中，我们不只使用残差e_t = S_real^t - Ŝ_real^t，而是构建异常分布监测器，当预测误差超出β-信心区间时触发异常告警，并切换至保守的离线校正模式。

- **抓取**：对应多机器人协作中的「放置流形探索」。每次放置动作本质上是一个「抓取-放置」事件。τ_remainder 的分布直接反映了抓取成功的力矩余量。我们将 τ 维度视为「抓取指纹」，通过跨机器人共享这些指纹，实现抓取策略的迁移与共进化。

- **时空推理**：对应可达集 R(t) 随迭代演变的几何变化。R 并不是静态的点集，而是随闭环迭代 t 而演化的时空流形。我们需要推理 R(t) 如何随时间收敛，以及如何在空间配置c上进行外推。

---

### 9.2 核心思想：A-S-T 闭环范式

**A（Anomaly detection）——异常检测子系统**：在每步闭环反馈中，不仅计算残差e_t = S_real^t - Ŝ_real^t，还计算其在历史分布下的概率。若e_t超出β-信心区间，则标记为异常，触发：
  - (a) 暂停在线更新Δ_ψ，冻结参数防止发散
  - (b) 切换至U3离线校正模式进行恢复
  - (c) 触发「抓取重试」机制，基于抓取指纹选择更安全的配置

**S（Scraping）——流形刮取探索子系统**：主动刮取 τ 维度下的未被探索区间。不同于随机采样，我们计算 τ 分布的信息熵H(τ)，有熵的区域为「干涸区」，优先派遣机器人前往这些区域进行放置尝试。坐标转换：
  - 信息熵 H(τ) = -∑ p(τ) log p(τ)
   熵值高 → 优先探索
  - 跨机器人协调：Q_τ 的熵分布决定探索优先级

**T（Spatio-temporal reasoning）——时空推理子系统**：构建可达集 R(t) 的时空演化模型。不仅考虑当前时刻的几何特征，还预测 R(t+Δt) 的演化方向。利用 SLAM 的位置估计和手-eye 标定的几何约束，在配置空间c上进行外推：
  - R(t+1) ≈ R(t) + ∇_t R(t) · Δt + ∇_c R(t) · Δc
  - 这使得策略π不再仅仅对当前状态做优化，而是对未来τ区间的稳定性做预测性优化

---

### 9.3 迭代路径：CLOSER-ADAPT v5

本轮在 CLOSER-ADAPT v4 基础上，不推倒重来，而是在原有闭环残差更新、多机器人聚合、可达集三大模块中植入 A-S-T 三个子系统：

1. **残差更新模块** 增加异常检测前置条件
2. **多机器人协作模块** 增加基于τ熵的流形刮取探索
3. **可达集约束优化模块** 增加时空演化预测与前向推理

完成后，系统不再是单纯的「残差校正 + 协作」，而是具备了「自诊断 + 主动探索 + 前向推理」的闭环智能体。

---

## 10. A-S-T 算法伪码（CLOSER-ADAPT v5）

### 算法 3：带异常检测的闭环残差更新

```
for episode = 1 to N_episodes:
    # 检查异常
    e_t = S_real_t - Ŝ_real_t
    if |e_t| > β · σ_historical:
        # 异常模式：冻结更新，切换至离线模式
        Δ_ψ^t = Δ_ψ^{t-1}  # 冻结参数
        mode = "offline"
    else:
        # 正常模式：在线更新
        μ_sim_t = GP_u_sim.predict(c_t)
        Ŝ_real_t = μ_sim_t + Δ_ψ^{t-1}(μ_sim_t, τ_rem_t)
        Δ_ψ^t = Δ_ψ^{t-1} + η · e_t · ∇_ψ Δ_ψ(μ_sim_t, τ_rem_t)
        mode = "online"
    
    GP_u_sim^t = UpdateGP(GP_u_sim^{t-1}, (c_t, S_real_t))
```

### 算法 4：基于τ熵的流形刮取探索

```
# 每轮开始时计算 τ 分布熵
H_τ = -∑ p(τ) log p(τ)  # 基于 Q_τ 的历史采样分布

# 确定探索优先级
if H_τ > H_threshold:
    # 有瘅，优先探索未被访问的τ区间
    τ_priority = argmax_τ (p(τ) · (1 - coverage(τ)))
    # 派遣机器人前往τ_priority区域
else:
    # 熵低，利用现有经验进行开发
    τ_priority = argmin_τ coverage(τ)
    # 常规策略优化

# 跨机器人协调
Q_τ^{t+1} = Merge(Q_τ^t, {τ_real_1^t, ..., τ_real_N^t})
```

### 算法 5：时空可达集演化预测

```
# 维护 R(t) 的时空演化状态
R_current = R(t)
Δt = 1  # 迭代间隔

# 预测下一时刻的可达集
R_predicted = R_current
R_predicted = R_predicted + ∇_t R_current · Δt  # 时间演化项
R_predicted = R_predicted + ∇_c R_current · Δc  # 配置空间外推项

# 使用预测集进行策略优化
π_t = ConstrainedOptimization(ParetoFilter(R_predicted), μ_sim, u)
```

---

## 11. 实验设计 E-U5（本轮新增实验门）

1. **E-U5.1**：异常检测触发率 ≤ 0.1/step（每步异常概率不超过10%）
2. **E-U5.2**：流形刮取下，关键τ区间探索覆盖率 ≥ 90%（相对于随机采样的提升）
3. **E-U5.3**：时空推理预测误差 ≤ 0.1（R(t+1) 与实际演化的Hausdorff距离）
4. **E-U5.4**：异常检测 + 离线恢复模式下，系统恢复收敛所需步数 ≤ 20步
5. **E-U5.5**：抓取指纹跨机器人迁移后，新机器人收敛速度提升至少 1.5 倍
6. **E-U5.6**：A-S-T 组合方案下，100 步内稳定性预测 R² ≥ 0.88（相纯CLOSER-ADAPT v4的 0.85）
7. **E-U5.7**：多机器人流形刮取下，采样效率提升 ≥ 3 倍（等价单机器人 300 步）
8. **E-U5.8**：三维协同干扰累积下，系统性能不低于各模块性能最差值的 80%

---

## 12. U6 灵感驱动迭代：ROS 2 架构、虚实迁移增强、移动操作融合

### 12.1 灵感来源与三维映射

本轮随机灵感词：「机器人操作系统 (ROS)」、「虚实迁移」、「移动操作」。三者通过「移动操作的分布式虚实闭环」形成深度耦合：

- **ROS 2 (Robot Operating System)**：对应多机器人协作框架的**通信与执行底座**。将 CLOSER-ADAPT 的中央协调器、本地校正器、τ 分布统计映射为 ROS 2 节点拓扑：DDS 实时发布/订阅实现 Δ_ψ^global 的异步一致性、参数服务器托管共享超参数、Lifecycle 管理节点状态机（在线/离线/恢复模式切换）。这把「算法框架」变为「可部署的分布式系统」。

- **虚实迁移**：对应残差校正器的**核心学习对象**。当前 τ_remainder 的仿真-真实差距通过离线域随机化 + 在线残差学习缓解，但缺乏**系统辨识视角**的显式建模。引入**可微分物理引擎 + 系统辨识闭环**：在仿真中对 torque 模型参数 θ_phys（摩擦系数、质心偏移、关节阻尼）施加域随机化；真实执行时用力矩传感器数据在线辨识 θ_phys，并通过可微分仿真回传梯度修正 Δ_ψ。这实现了「参数级虚实对齐」而非仅「输出级残差拟合」。

- **移动操作**：对应配置空间与可达集的**维度扩张**。固定底座假设下 c ∈ SE(3)_obj × SE(3)_target × Θ_shape × U_user；移动操作引入底座位姿 b ∈ SE(2)_base 和全身逆运动学，**配置空间增广为 c_mob = (b, c_arm)**。稳定性预测需引入**动态稳定性指标**（ZMP、捕获点、支撑多边形压力分布），τ_remainder 扩展为 **全身力矩余量向量** τ_vec ∈ ℝ^{n_dof}。可达集 R(t) 从 (S, τ) 二维流形扩展为 **(S, τ_vec, b) 高维流形**，流形刮取探索需在 SE(2)×τ 空间联合采样。

---

### 12.2 核心思想：MOBILE-CLOSER 三位一体架构

**M（Middleware-native Distribution）——中间件原生分布式架构**  
将 CLOSER-ADAPT v5 的三大模块重构为 ROS 2 节点集合：
- `residual_corrector_node`：每机器人独占，周期 100Hz，输入 (μ_sim, τ_rem, Σ_pos)，输出 Δ_ψ 更新；内置异常检测器。
- `tau_distribution_aggregator_node`：中央单例，维护 Q_τ 的在线充足统计（均值、方差、熵、覆盖率），发布 `tau_entropy_heatmap` 话题供探索调度。
- `reachability_predictor_node`：中央单例，维护 R(t) 的 KD-Tree + Pareto 前沿 + 时空演化器，提供 `ConstrainedOptimization` 服务。
- `mobile_base_coordinator_node`：每机器人独占，解算全身 IK、规划底座导航轨迹、监控 ZMP 安全性。
- `sim_real_bridge_node`：仿真-真实桥接，运行可微分物理引擎（如 DiffTaichi / Brax），执行参数辨识 θ_phys，发布 `physics_params` 供所有节点热加载。

通信模式：DDS 实时话题（Δ_ψ 更新、τ 实测、ZMP 状态）+ 服务调用（优化请求、参数辨识触发）+ 参数服务器（共享超参数 η, β, λ, H_threshold）。Lifecycle 状态机统一管理：`CONFIGURING → INACTIVE → ACTIVE (online) → ACTIVE (offline_recovery) → FINALIZED`。

**O（Online System Identification）——在线系统辨识虚实对齐**  
引入**可微分物理参数 θ_phys** 显式建模仿真-真实差距：
```
τ_sim(c; θ_phys) = DifferentiableSimulator.forward(c, θ_phys)
θ_phys^{t+1} = θ_phys^t - α · ∇_θ_phys ||τ_real^t - τ_sim(c_t; θ_phys^t)||²
Δ_ψ^{t+1} = Δ_ψ^t + η · e_t · ∇_ψ Δ_ψ(μ_sim, τ_sim(c_t; θ_phys^t))
```
关键创新：**双时间尺度更新**——θ_phys 慢更新（α ≪ η，分钟级），捕获环境/硬件的准静态漂移；Δ_ψ 快更新（η，步级），补偿即时残差。辨识器仅在力矩信号信噪比 SNR > γ 时激活，避免噪声污染物理参数。

**B（Base-Arm Coordination）——底座-臂协同移动操作**  
配置空间增广：c_mob = (b ∈ SE(2), q_arm ∈ ℝ^{n_arm})。  
稳定性预测增广：Ŝ_real = μ_sim(c_mob) + Δ_ψ(μ_sim, τ_vec, ZMP_margin, support_polygon_area)。  
约束优化目标：
```
max_{b, q_arm} Ŝ_real(b, q_arm)
s.t.  τ_vec_i ≤ τ_safe_i  ∀i ∈ {1..n_dof}
      ZMP(b, q_arm) ∈ SupportPolygon(b) ⊖ safety_margin
      q_arm = IK_whole_body(b, T_target)  # 全身逆运动学
      b reachable by navigation planner
```
流形刮取探索扩展为 **SE(2)×τ 联合熵最大化**：
```
H(b, τ) = -∑ p(b, τ) log p(b, τ)
(b_priority, τ_priority) = argmax_{b,τ} [ p(b,τ) · (1 - coverage(b,τ)) · info_gain(b,τ) ]
```
其中 info_gain(b,τ) 由 reachability_predictor_node 基于当前 R(t) 的局部曲率估计。

---

### 12.3 迭代路径：CLOSER-ADAPT v6 (MOBILE-CLOSER)

在 CLOSER-ADAPT v5 (A-S-T) 基础上，三大维度同步推进，**不推倒重来**：

1. **架构层**：将 v5 的单体伪代码重构为 ROS 2 节点拓扑 + Lifecycle 状态机 + DDS 通信契约；引入参数服务器统一超参数分发。
2. **学习层**：在残差更新环路内嵌入可微分物理参数辨识 θ_phys，形成双时间尺度闭环（Δ_ψ 快、θ_phys 慢）。
3. **操作层**：配置空间从固定底座 SE(3)_place 扩展为移动底座 SE(2)×SE(3)_arm；稳定性约束引入 ZMP/支撑多边形；可达集 R(t) 升维为 (S, τ_vec, b)；流形刮取在 SE(2)×τ 联合空间执行。

完成后，系统具备**「分布式部署能力 + 参数级虚实对齐 + 移动底座协同操作」**，从「桌面级放置」跨越到「室内移动操作」。

---

## 13. MOBILE-CLOSER 算法伪码（CLOSER-ADAPT v6）

### 算法 6：ROS 2 节点拓扑与生命周期

```
# 节点拓扑（每机器人 i）
Node_i = {
    residual_corrector_i:   Periodic(100Hz),  Sub(μ_sim, τ_rem, Σ_pos), Pub(Δ_ψ_i, mode_i)
    mobile_base_coordinator_i: Periodic(50Hz),  Sub(goal_pose, ZMP),      Pub(cmd_vel, q_arm_ref)
    sim_real_bridge_i:      EventDriven,      Sub(τ_real, c_mob),       Pub(θ_phys, τ_sim)
}

# 中央节点（单例）
Central = {
    tau_aggregator:         Periodic(10Hz),   Sub(τ_real_i from all i), Pub(Q_τ, entropy_heatmap)
    reachability_predictor: EventDriven,      Srv(ConstrainedOptimization), 维护 R(t)
    param_server:           Static,           托管 {η, β, λ, H_threshold, α, γ, safety_margin}
}

# Lifecycle 状态机（全节点统一）
StateMachine:
    CONFIGURING  -> 加载参数、初始化 Δ_ψ^0、连接仿真
    INACTIVE     -> 待机，仅订阅不发布
    ACTIVE_ONLINE  -> 正常闭环：Δ_ψ 快更新、θ_phys 慢更新、流形刮取探索
    ACTIVE_OFFLINE_RECOVERY -> 异常触发：冻结 Δ_ψ、切换 U3 离线校正、重新辨识 θ_phys
    FINALIZED    -> 保存模型、关闭通信
```

### 算法 7：双时间尺度虚实对齐闭环

```
# 初始化
θ_phys^0 = DomainRandomizationSample()  # 仿真域随机化采样
Δ_ψ^0 = DemoWarmStart()                 # 演示数据热启动
R(0) = ∅; Q_τ(0) = Prior(); mode = "online"

for episode = 1 to N_episodes:
    # 1. 策略生成（含底座优化）
    (b_t, q_arm_t) = ReachabilityPredictor.ConstrainedOptimization(
        R_predicted(t), μ_sim, u, θ_phys^{t-1}
    )
    c_mob_t = (b_t, q_arm_t)
    
    # 2. 仿真评估（含可微分物理）
    μ_sim_t, τ_sim_t, ZMP_sim_t = DiffSim.evaluate(c_mob_t, θ_phys^{t-1})
    Ŝ_real_t = μ_sim_t + Δ_ψ^{t-1}(μ_sim_t, τ_sim_t, ZMP_sim_t)
    
    # 3. 真实执行（移动底座 + 臂协同）
    MobileBaseCoordinator.navigate_and_place(b_t, q_arm_t)
    S_real_t, τ_real_t, ZMP_real_t = RealRobot.execute(c_mob_t)
    τ_vec_real_t = τ_required(c_mob_t) - τ_real_t  # 全身力矩余量向量
    
    # 4. 异常检测（A-S-T 的 A）
    e_t = S_real_t - Ŝ_real_t
    if |e_t| > β · σ_historical:
        mode = "offline_recovery"
        freeze(Δ_ψ);  θ_phys 辨识暂停
        trigger_offline_correction()
        continue
    
    # 5. 双时间尺度更新
    # 5a. 快更新：残差校正器 Δ_ψ（步级）
    Δ_ψ^t = Δ_ψ^{t-1} + η · e_t · ∇_ψ Δ_ψ(μ_sim_t, τ_sim_t, ZMP_sim_t)
    
    # 5b. 慢更新：物理参数 θ_phys（分钟级，SNR 门控）
    if t % T_phys == 0 and SNR(τ_real_t) > γ:
        θ_phys^t = θ_phys^{t-1} - α · ∇_θ_phys ||τ_real_t - τ_sim_t||²
        # 热加载新物理参数到所有仿真节点
        ParamServer.set("physics_params", θ_phys^t)
    
    # 6. 可达集与 τ 分布更新（T 的时空演化 + S 的熵更新）
    R(t) = UpdateReachableSet(R(t-1), c_mob_t, S_real_t, τ_vec_real_t, b_t)
    Q_τ(t) = Merge(Q_τ(t-1), τ_vec_real_t)
    R_predicted(t+1) = SpatioTemporalEvolver.predict(R(t), Δt=1)
    
    # 7. GP 在线更新（可选）
    GP_u_sim^t = UpdateGP(GP_u_sim^{t-1}, (c_mob_t, S_real_t))
```

### 算法 8：SE(2)×τ 联合流形刮取探索

```
# 每轮开始（或每 T_explore 步）由中央调度
# 输入：当前 Q_τ(b, τ_vec)、R(t) 的 Pareto 前沿、SLAM 地图 M_SLAM
# 输出：下一轮探索目标 (b_priority, τ_priority) 分配给各机器人

# 1. 计算联合分布熵
p(b, τ) = KernelDensityEstimate(Q_τ.samples)  # 在 SE(2)×τ 空间
H_joint = -∫ p(b,τ) log p(b,τ) db dτ

# 2. 计算覆盖率与信息增益
coverage(b, τ) = |{samples in neighborhood(b,τ)}| / N_total
info_gain(b, τ) = ReachabilityPredictor.local_curvature(R(t), b, τ)  # 前沿曲率大 = 不确定性大

# 3. 优先级打分
score(b, τ) = p(b,τ) · (1 - coverage(b,τ)) · info_gain(b,τ) · navigation_feasibility(b, M_SLAM)

# 4. 多机器人分配（贪心最大化边际增益）
targets = []
for i in 1..N:
    (b_i, τ_i) = argmax_{b,τ} score(b,τ) s.t. b not assigned
    targets.append((b_i, τ_i))
    score(b_i, τ_i) = 0  # 避免重复分配

# 5. 下发目标
for i in 1..N:
    MobileBaseCoordinator_i.set_exploration_target(targets[i])
```

### 算法 9：全身约束优化（移动操作版）

```
def ConstrainedOptimization_Mobile(R_pareto, μ_sim, u, θ_phys):
    best_score = -1
    best_config = None
    τ_safe_vec = f(grip_strength, u)  # 每关节安全阈值向量
    
    for b in GenerateBaseCandidates(M_SLAM):  # SLAM 引导的底座候选
        for q_arm in IK_whole_body(b, T_target):  # 全身 IK 解集
            c_mob = (b, q_arm)
            μ, τ_vec_sim, ZMP, support_area = DiffSim.predict(c_mob, θ_phys)
            Ŝ = μ + Δ_ψ(μ, τ_vec_sim, ZMP, support_area)
            
            # 约束检查
            if all(τ_vec_sim[i] <= τ_safe_vec[i] for i in range(n_dof)) \
               and ZMP ∈ SupportPolygon(b) ⊖ safety_margin \
               and support_area > min_support_area:
                if Ŝ > best_score:
                    best_score, best_config = Ŝ, c_mob
    
    return best_config
```

---

## 14. 符号化定义扩展 (U6)

```
移动操作配置空间:
  b ∈ B = SE(2)_base                              底座位姿 (x, y, yaw)
  q_arm ∈ Q = ℝ^{n_arm}                           臂关节角度
  c_mob = (b, q_arm) ∈ C_mob = B × Q              移动操作配置

全身力矩余量:
  τ_vec ∈ ℝ^{n_dof}                               每关节力矩余量向量
  τ_safe_vec(u) ∈ ℝ^{n_dof}                       用户画像决定的安全阈值向量

动态稳定性指标:
  ZMP(b, q_arm) ∈ ℝ²                              零力矩点
  SupportPolygon(b) ⊂ ℝ²                          底座位置下的支撑多边形
  ZMP_margin = dist(ZMP, ∂SupportPolygon)         ZMP 安全余量
  support_area = Area(SupportPolygon)             支撑面积

可微分物理参数:
  θ_phys ∈ Θ_phys                                 物理参数 (摩擦、质心、阻尼、惯量)
  τ_sim(c_mob; θ_phys) = DiffSim.forward(c_mob, θ_phys)

增广残差校正器:
  Δ_ψ(μ_sim, τ_vec_sim, ZMP, support_area; θ)     多输入 MLP

增广可达集:
  R(t) = {(S, τ_vec, b, ZMP_margin, support_area) | ...}  高维流形
  R_predicted(t+1) = SpatioTemporalEvolver(R(t))

双时间尺度学习率:
  η (快，~1e-3)  : Δ_ψ 步级更新
  α (慢，~1e-5)  : θ_phys 分钟级更新
  γ (SNR 门控阈值): 仅当力矩信号质量足高时辨识 θ_phys
```

---

## 15. 复杂度分析扩展 (U6)

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| ROS 2 节点通信 | O(N·msg_size) | O(N) | DDS 零拷贝 < 1ms |
| 可微分物理前向 | O(n_dof³) | O(n_dof²) | Brax/JAX 编译后 < 5ms |
| θ_phys 在线辨识 | O(n_phys·n_dof) | O(n_phys) | n_phys ≤ 20, 分钟级 |
| 全身 IK 求解 | O(n_arm³) | O(n_arm) | 解析解/数值解 < 10ms |
| SE(2)×τ 联合熵计算 | O(K²) | O(K) | K=采样点数 ≤ 500 |
| 移动操作约束优化 | O(|B_cand|·|IK_sol|) | O(1) | 候选数 < 50 |
| R(t) 高维 KD-Tree | O(d·|R|·log|R|) | O(d·|R|) | d=8~12, \|R\| ≤ 2000 |

**关键规模**：闭环步周期 < 50ms (含导航规划)，θ_phys 辨识周期 60s，可达集 \|R\| ≤ 2000。

---

## 16. 正确性论证扩展 (U6)

**命题 C9**：双时间尺度随机近似在 θ_phys 为慢变量、Δ_ψ 为快变量时，联合收敛至局部 Nash 均衡 (Borkar 1997 两时间尺度定理)。

**命题 C10**：全身约束优化在支撑多边形凸、ZMP 映射连续可微条件下，存在可行解 ⇔ 机器人处于静力平衡工作空间内。

**命题 C11**：SE(2)×τ 联合熵最大化采样策略在 R(t) 为紧致流形、覆盖率单调非减条件下，渐近覆盖真实可达集投影。

**命题 C12**：ROS 2 DDS 异步一致性协议下，Δ_ψ^global 聚合误差界为 O(τ_sync · η)，其中 τ_sync 为最大消息延迟。

---

## 17. 风险登记扩展 (U6)

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R19：可微分物理引擎模型偏差（Sim 结构性错误） | θ_phys 辨识收敛至错误值，污染 Δ_ψ | 高 | 残差一致性检查：||τ_real - τ_sim|| > δ 时拒绝 θ_phys 更新；保留 U3 离线校正作为最终兜底 |
| R20：全身 IK 无解 / 多解震荡 | 底座-臂协同失败，放置中断 | 中 | IK 求解器返回解集合 + 代价排序；底座候选生成器预筛选可达性；震荡检测回退上一稳定解 |
| R21：ZMP 约束过保守导致可行域为空 | 无法生成任何放置动作 | 中 | 自适应 safety_margin：从大到小退火；引入「软约束 + 惩罚项」允许临界探索 |
| R22：ROS 2 DDS 网络分区/延迟抖动 | 多机器人聚合不一致，Δ_ψ^global 发散 | 低 | 心跳检测 + 网络分区感知；分区时切换本地自治模式；恢复时 CRDT 合并 |
| R23：高维可达集 R(t) 稀疏性导致 KD-Tree 失效 | 最近邻查询退化为线性扫描 | 中 | 维度降维：PCA 到核心 4 维 (S, ‖τ_vec‖, ZMP_margin, support_area)；定期重建树 |
| R24：底座导航与臂操作时序耦合失效 | 到达目标底座位姿时臂未就绪，或反之 | 中 | 双轨制时序协调器：导航 ETA + 臂运动时间同步；超时重规划 |
| R25：虚实物理参数不可辨识性（观测不充分） | θ_phys 某些维度无法从 τ_real 观测 | 高 | 费雪信息矩阵在线监控：秩缺陷维度冻结更新；仅辨识可观测子空间 |
| **R26：三层耦合正反馈（Δ_ψ 错误 → θ_phys 辨识偏 → 仿真更错 → Δ_ψ 更错）** | **系统性发散，无法自愈** | **中** | **三重熔断：(1) 残差异常冻结双更新；(2) θ_phys 回滚至上一稳定版本；(3) 强制切换纯 U3 离线模式，人工介入复盘** |

---

## 18. U6 待办

1. **ROS 2 节点框架搭建**（P0）：5 个核心节点 + Lifecycle 状态机 + 参数服务器 + DDS 话题/服务定义
2. **可微分物理引擎集成**（P0）：Brax/DiffTaichi 编译导出 θ_phys 前向/梯度函数；域随机化采样器
3. **双时间尺度更新器**（P0）：快慢分离的优化器封装；SNR 门控；θ_phys 热加载机制
4. **移动操作配置空间**（P0）：SE(2) 底座采样器 + 全身 IK 求解器（解析/数值混合）+ ZMP 计算库
5. **高维可达集数据结构**（P1）：PCA 降维 + 动态 KD-Tree + Pareto 前沿增量维护
6. **SE(2)×τ 联合流形刮取**（P1）：联合 KDE + 信息增益估计 + 多机器人贪心分配
7. **全身约束优化服务**（P0）：底座候选生成 + IK 解集遍历 + 约束检查 + 代价排序
8. **风险缓解 R26：三重熔断机制**（P0）：异常检测器联动 + θ_phys 版本回滚 + 强制离线模式切换
9. **实验门 E-U6.1**：双时间尺度闭环 200 步，θ_phys 估计误差 ≤ 15%（相对真值）
10. **实验门 E-U6.2**：移动操作下稳定性预测 R² ≥ 0.82（固定底座 baseline 0.88，允许因维度增大适度下降）
11. **实验门 E-U6.3**：SE(2)×τ 联合探索覆盖率 ≥ 85%（关键区间），采样效率提升 ≥ 2 倍（vs 固定底座随机）
12. **实验门 E-U6.4**：ZMP 约束满足率 ≥ 99.5%，零倾覆事故
13. **实验门 E-U6.5**：ROS 2 分布式部署下，Δ_ψ^global 聚合延迟 ≤ 20ms，一致性误差 ≤ 0.02
14. **实验门 E-U6.6**：三重熔断触发后，系统在 ≤ 50 步内恢复到异常前性能的 90%

---

## 18.1 当前方案最大风险（U6 综合）

**R26：三层耦合正反馈（Δ_ψ 错误 → θ_phys 辨识偏 → 仿真更错 → Δ_ψ 更错）**——这是 U6 引入双时间尺度虚实对齐后最本质的风险。残差校正器与物理参数辨识形成隐式耦合：Δ_ψ 的预测偏差会被误归因为物理参数错误，导致 θ_phys 朝错误方向更新；错误的 θ_phys 又使仿真预测 τ_sim 系统性偏移，进一步放大 Δ_ψ 的残差。若异常检测器未及时触发（如噪声掩盖了缓慢漂移），系统将进入无法自愈的死亡螺旋。缓解必须是**架构级熔断**而非参数调节：三重熔断机制（残差异常冻结双更新、θ_phys 版本回滚、强制切换纯 U3 离线模式）需在部署前通过混沌工程验证其触发可靠性。
<!-- IDEA:END -->