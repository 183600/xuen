<!-- IDEA:START -->
**灵感词**：多传感器融合、模型蒸馏、地形适应

**继承关系**：本轮（DVR-v23）在 DVR-v21/v22（IP-554~IP-565，命题 43~46，风险 R143~R146）基础上扩展。v22 遗留的最大风险是 R146「跨锚点共因」——刚性残差、力反馈、隐私三条通道全部寄生在同一仿真内核上，独立性靠「架构声明」而非「物理担保」。本轮三个灵感词恰好构成一条完整的攻防链：多传感器融合把独立性从「架构分离」升级为「跨物理换能互证」，直接回应 R146；地形适应提供全新任务域与全新物理锚（滑移、高程、稳定裕度）；模型蒸馏引入「师生同源」这一全新共因通道，认证框架必须第一次显式处理「学习压缩对认证性的侵蚀」。模块/命题/风险/硬门编号全部自 IP-565、命题 46、R146、硬门 22 顺延。

**直觉与动机**：

1. **「多传感器融合」→ 从「多引擎冗余」到「跨物理互证」**：R146 的缓解是「多物理引擎冗余」，但引擎之间仍共享仿真抽象（刚体、摩擦模型、时间步），共因只被稀释而非消除。真正不同源的是**换能原理**：IMU 依赖惯性质量、编码器依赖电磁计数、足端 F/T 依赖应变片形变、深度/LiDAR 依赖光飞行时间、视觉里程计依赖光学特征——没有单一软件缺陷能同时伪造五种物理。IP-566 让同一物理量（基座速度）在三条物理链路上独立测量并三方互证（χ_fuse，硬门 23）；融合器刻意采用加权最小二乘而**不是学习式融合**——学习式融合会把独立证据重新耦合成相关性，恰好制造我们想消灭的共因。

2. **「地形适应」→ 从「感知先验」到「接触物理裁决」**：地形适应的成败最终由足-地接触裁决：打滑、踏空、失稳都是物理事件而非视觉事件。IP-567 定义两个新锚：**滑移锚**——接触态（f_z > f_th，应变片换能）下足端速度（由编码器运动学与融合基座速度推出）应≈0，违反即滑移或传感欺骗；**高程锚**——感知高程图在落足点的预测高度与触地瞬间运动学实测 z 之差 h_res。两者分别把 v22 的「力反馈物理锚」（IP-563）从夹爪泛化到足端、把「刚性残差公证」（IP-561）从臂末端泛化到落足点，且感知侧与控制侧分属不同换能链路。

3. **「模型蒸馏」→ 从「能力压缩」到「认证保持」**：机载算力跑不动全传感器 teacher，蒸馏是必然；但蒸馏制造新的共因——student 的错误经训练血统与 teacher 强相关，**「师生一致」不构成正确性证据**（命题 49，本轮最重要的负命题）。IP-568 三重对策：(a) 锚头蒸馏——student 保留全部锚头并逐项对齐，使认证能力线性退化而非断崖崩塌；(b) 水印探针——teacher 在探针集 W_probe 上有可复现签名，后门/替代蒸馏在探针上失配（硬门 25）；(c) 认证裁决只信任与训练血统无关的运行时物理检查，师生一致度 ρ_TS 仅作覆盖率代理且只在地面站回放时计算，永不进入机载认证。

**关键洞见**：独立性不能靠架构声明，只能靠换能原理的多样性担保；而蒸馏恰恰是「把多路独立证据压缩成单路相关性」的过程。v20 解决「同源评估共谋」，v22 把锚下沉到力与刚体几何，v23 把锚进一步下沉到不同物理换能层，并首次形式化「压缩与认证的对抗关系」——认证必须锚定在训练血统之外的物理检查上。

**本轮最大风险**：传感器独立性在换能层成立、在总线层崩塌——所有原始读数最终汇入同一机载计算单元，若该单元被攻破，跨物理互证退化为多路同源，硬门 23~26 将同时失效。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-554~IP-565 基础上扩展）

### 0.1 新增核心模块

| 编号 | 标题 | 类型 | 关键改进（相对 DVR-v22） |
|---|---|---|---|
| IP-566 | Heterogeneous-Physics Sensor Fusion Anchor (HPSFA) | 多传感器融合 | 同一物理量（基座速度）在 IMU/腿式里程计/视觉里程计三条换能链路上三方互证；加权最小二乘融合（非学习式）；硬门 23 融合一致性超标；软因子 χ_fuse、r_fuse |
| IP-567 | Terrain Contact Physical Consistency (TCPC) | 地形适应 | 滑移锚 ξ_slip（接触态下足端速度）+ 高程锚 h_res（感知高程 vs 运动学实测）；硬门 24 接触物理失配；软因子 χ_slip、r_terrain |
| IP-568 | Certifiable Distillation with Anchor Preservation (CDAP) | 模型蒸馏 | 锚头蒸馏 + 水印探针 W_probe；硬门 25 探针失配（疑似后门/替代蒸馏）；软因子 ρ_TS（仅覆盖率代理）、δ_probe |
| IP-569 | Terrain-Adaptive Certified Gait Policy (TACGP) | 综合 | 机载 student 前向 + 全部物理锚运行时检查；准入条件 C_terrain；第 9.7 级回滚 S_9.7 |
| IP-570 | Cross-Physics Independence Auditor (CPIA) | 审计机制 | IP-565 的升级：由同架构三通道 → 跨物理五通道残差相关性审计 χ_phys；硬门 26 共因嫌疑 |

### 0.2 v22 模块适配表（在 IP-561~IP-565 基础上）

| v22 模块 | v23 适配 |
|---|---|
| IP-554 UVLA | **双体化**：teacher π_T（全传感器）/student π_S（机载传感）共享锚头接口 {ŷ^c}，供 IP-568 蒸馏 |
| IP-555 SSFPB | **继承**：Φ_SSL 冻结不变；student 侧换用轻量 Φ_SSL^S（冻结） |
| IP-556 SCCMC | **扩展**：跨模态一致性通道加入 χ_fuse；硬门 16 覆盖地形场景 |
| IP-557 DCDS | **继承 + 血缘审计**：演示数据审计扩展至蒸馏训练集（防投毒后门，见 R149） |
| IP-558 GSFIC | **继承**：抓取门控保留于机械臂任务；地形任务改用 C_terrain |
| IP-559 CMCD-18 | **继承**：跨模态一致性在步态关键相位前检查 |
| IP-560 UCCIA | **合并口径**：χ_cross-cor 并入 χ_phys（IP-570） |
| IP-561 RTRPL | **泛化**：机械臂任务保留；地形任务由高程锚 h_res 接替其几何公证角色 |
| IP-562 PFP | **继承**：隐私投影作用于深度/高程流（地形场景视野更广，隐私面更大） |
| IP-563 FFPA | **泛化**：夹爪力锚 → 足端 6D F/T 锚；能量积分校验 ∫f·v dt 延续至打滑能量审计 |
| IP-564 PCGPE | **继承**：机械臂任务保留 |
| IP-565 CAIAG | **升级**：由「同架构三通道」升级为「跨物理五通道」的 CPIA（IP-570） |

## 1. 增量符号体系（在 v22 符号基础上扩展）

| 符号 | 含义 |
|---|---|
| S = {s_IMU, s_enc, s_FT, s_depth, s_LiDAR} | 传感器集合 |
| Π = {inertial, electromagnetic, contact-elastic, ToF-optical, vision} | 换能原理集合（独立性的物理根源） |
| v̂_IMU, v̂_leg, v̂_VO | 基座速度的三条独立测量（1kHz / 1kHz / 10Hz，时间戳对齐后） |
| v̂_fus = Σ_i W_i v̂_i / Σ_i W_i, W_i = 1/σ_i² | 加权最小二乘融合速度（非学习式） |
| r_i = ‖v̂_i − v̂_fus‖₂ | 通道 i 的残差 |
| χ_fuse = max_i r_i/σ_i | 融合一致性度量（硬门 23） |
| f_z, f_th | 足端法向力（应变片读数）与接触判定阈值 |
| v_foot = J_i(q)·q̇ + v̂_fus | 控制侧足端速度（编码器运动学，不用视觉） |
| ξ_slip = ‖v_foot^{xy}‖₂ | 滑移锚：接触态下应≈0（硬门 24） |
| E_map, p_i, z_touch, h_res = \|E_map(p_i) − z_touch\| | 高程图 / 落足点 / 触地实测高度 / 高程锚（硬门 24） |
| m_ZMP | ZMP 到支撑多边形边界的最小距离（软指标：地形适应质量） |
| π_T, π_S | 多传感器 teacher / 机载 student 策略 |
| L_CD = KL(π_T∥π_S) + λ₁Σ_c‖ŷ_S^c − ŷ_T^c‖² + λ₂‖a_S − a_T‖² | 锚头保持蒸馏损失 |
| ρ_TS | 师生一致度（仅地面站回放时计算，仅覆盖率代理，不进机载认证） |
| W_probe, s(w), δ_probe | 水印探针集 / teacher 签名 / 探针匹配率（硬门 25） |
| χ_phys = max_{i≠j} \|corr(r_i, r_j)\| | 跨物理残差相关性（硬门 26） |
| r_phys | 审计覆盖率：≥3 通道在线的时间占比 |
| C_terrain = ¬h23 ∧ ¬(∨_i h24_i) ∧ (max_i ξ_slip_i < τ_slip) ∧ (max_i h_res_i < τ_h) | 地形安全准入条件 |
| S_9.7 | 第 9.7 级回滚：蹲伏-冻结-上报（χ_fuse、ξ_slip、h_res、χ_phys 全部达标才解除） |

## 2. 关键算法骨架（新增 IP-566~IP-570）

#### IP-566 Heterogeneous-Physics Sensor Fusion Anchor

```
Algorithm: PhysicsFusionCheck（每控制拍，100Hz；IMU 1kHz 降采样对齐）
Input: v̂_IMU, v̂_leg, v̂_VO（时间戳对齐后）, σ = {σ_IMU, σ_leg, σ_VO}, τ_fuse
Output: v̂_fus, χ_fuse, hard_gate_23

1. // 加权最小二乘融合——刻意非学习式：学习式融合会把独立证据重新耦合成相关性
2. for i in 在线通道: W_i ← 1/σ_i²
3. v̂_fus ← Σ_i W_i·v̂_i / Σ_i W_i
4. for i in 在线通道: r_i ← ‖v̂_i − v̂_fus‖₂
5. χ_fuse ← max_i r_i / σ_i
6. hard_gate_23 ← (χ_fuse > τ_fuse) ∧ (在线通道数 ≥ 3)   // 防单通道漂移误触发
7. return v̂_fus, χ_fuse, hard_gate_23
```

#### IP-567 Terrain Contact Physical Consistency

```
Algorithm: TerrainContactCheck（每足端接触事件）
Input: f_z, q̇, J_i(q), v̂_fus, E_map, p_i, z_touch, f_th, τ_slip, τ_h
Output: ξ_slip_i, h_res_i, hard_gate_24

1. if f_z > f_th:                          // 接触判定（换能层：应变片）
2.    v_foot ← J_i(q)·q̇ + v̂_fus            // 控制侧运动学，刻意不用视觉
3.    ξ_slip_i ← ‖v_foot^{xy}‖₂
4. else: ξ_slip_i ← 0
5. ĥ_map ← E_map(p_i)                     // 感知侧：深度/LiDAR 高程（不同换能链路）
6. h_res_i ← |ĥ_map − z_touch|
7. hard_gate_24 ← (ξ_slip_i > τ_slip) ∨ (h_res_i > τ_h)
8. return ξ_slip_i, h_res_i, hard_gate_24   // m_ZMP 由支撑多边形例程顺带记录（软指标）
```

#### IP-568 Certifiable Distillation with Anchor Preservation（训练时）

```
Algorithm: CertifiableDistill
Input: teacher π_T（IP-554~565 全锚头）, student π_S（本体感知+前向深度）,
       D_demo, W_probe, λ₁, λ₂, τ_probe
Output: π_S, ρ_TS, δ_probe, hard_gate_25

1. for batch in D_demo:
2.    a_T, {ŷ_T^c} ← π_T(o_all);  a_S, {ŷ_S^c} ← π_S(o_student)
3.    L ← KL(π_T ∥ π_S) + λ₁·Σ_c ‖ŷ_S^c − ŷ_T^c‖² + λ₂·‖a_S − a_T‖²
4.    梯度只更新 π_S；锚头项使认证能力线性退化（命题 50）
5. ρ_TS ← E_D[1{a_S = a_T}]                // 仅地面站回放计算；只作覆盖率代理
6. δ_probe ← (1/|W_probe|)·Σ_w 1[argmax π_S(w) = s(w)]   // teacher 签名复现率
7. hard_gate_25 ← δ_probe < τ_probe        // 探针失配 → 疑似后门/替代蒸馏
8. return π_S, ρ_TS, δ_probe, hard_gate_25
```

#### IP-569 Terrain-Adaptive Certified Gait Policy（运行时）

```
Algorithm: TACGP_Runtime（机载，每控制拍）
Input: o_student（本体感知+前向深度）, 全部物理传感流
Output: a_t, C_terrain

1. a_t, {ŷ_S^c} ← π_S(o_student)                       // 前向 ≤10ms
2. (v̂_fus, χ_fuse, h23) ← PhysicsFusionCheck(...)
3. for 足 i in 接触事件: (ξ_slip_i, h_res_i, h24_i) ← TerrainContactCheck(...)
4. C_terrain ← ¬h23 ∧ ¬(∨_i h24_i) ∧ (max_i ξ_slip_i < τ_slip) ∧ (max_i h_res_i < τ_h)
5. if ¬C_terrain 持续 T_gate 拍: 触发 S_9.7（蹲伏-冻结-上报，锚值全达标才解除）
6. return a_t, C_terrain
```

#### IP-570 Cross-Physics Independence Auditor（每 W_tick 拍）

```
Algorithm: CrossPhysicsAudit
Input: 标准化残差流 X = {r_IMU, r_leg, r_VO, ξ_slip, h_res} × W_tick, τ_phys
Output: χ_phys, r_phys, hard_gate_26

1. C ← corr(X)                             // X ∈ ℝ^{W×5}
2. χ_phys ← max_{i≠j} |C_ij|
3. r_phys ← |{t : 在线通道数 ≥ 3}| / W_tick
4. hard_gate_26 ← χ_phys > τ_phys          // 通道残差高度相关 → 共因嫌疑
5. 触发硬门 26: 冻结闭环学习 + 回放取证 + S_9.7
6. return χ_phys, r_phys, hard_gate_26
```

## 3. 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| PhysicsFusionCheck | O(m) | m≤5 通道加权平均；<0.3ms/拍 @100Hz |
| TerrainContactCheck | O(dof) | 雅可比 J 已由运动控制层算好；<0.2ms/接触事件 |
| CertifiableDistill | O(C_T + C_S)/样本 | 仅离线训练；机载成本为零 |
| TACGP_Runtime | O(C_S) + O(m) + O(dof) | student 前向 ≤10ms + 认证 ≤1ms |
| CrossPhysicsAudit | O(W·m²) | W=2000, m=5 → ~5 万次乘加；<5ms/20s |

**结论**：机载认证总开销 ≤1.5ms/拍（不含策略前向），满足 H30 的 5ms 预算；蒸馏的全部成本留在地面站；跨物理审计以 20s 周期后台运行，不挤占实时链路。

## 4. 正确性论证

**命题 47（跨物理互证的独立性根源）**：设通道 i 的换能原理为 Π_i，攻破 Π_i 的能力概率为 p_i。在假设 A47（独立性成立于换能层）下，同时欺骗 m 条通道的概率 ≤ Π_i p_i；而 v22 的同架构多通道受共因项 c 支配（联合概率 ≤ c 而非 Π p_i）。跨物理通道把共因项从乘积中移除。前提显式化：A47 在总线层不成立（见 R150）。∎

**命题 48（静摩擦滑移的物理必然性）**：接触态 f_z ≥ f_th 下，库仑约束 ‖F_t‖ ≤ μ·f_z 保证静接触时 v_foot = 0。若编码器运动学测得 ‖v_foot^{xy}‖ > τ_slip 且 IMU 未能以基座同步运动解释该读数，则「真实滑移」与「传感欺骗」二者必居其一：前者是地形适应失败的直接物理证据；后者需同时控制电磁编码与惯性两条换能链路。∎

**命题 49（负命题：师生一致不构成认证证据）**：设 teacher 在危险区域 D_bad 上错误率为 ε，student 以概率 1−δ 复制 teacher（蒸馏的直接目标）。则 P(student 在 D_bad 出错) ≥ (1−δ)ε，且 P(师生同时出错) ≥ (1−δ)ε——与独立错误假设下的 ε² 相差一个量级。故 KL(π_T∥π_S)→0 对 P(fall) 不提供任何上界；ρ_TS 只能充当覆盖率代理。推论：机载认证只信任与训练血统无关的运行时物理检查（IP-566/567）——v22「同源评估共谋」洞见在蒸馏场景的再现。∎

**命题 50（锚头蒸馏的认证保持）**：设锚头蒸馏误差 sup_c‖ŷ_S^c − ŷ_T^c‖ ≤ ε_a，运行时检出函数对锚值 Lipschitz（常数 L）。由三角不等式，student 的漏检率 P_miss^S ≤ P_miss^T + L·ε_a/τ：认证能力随蒸馏误差**线性**退化，排除断崖崩塌。∎

**命题 51（水印探针的替代训练检测）**：teacher 签名 s(w) 由 π_T 权重唯一决定；独立训练的替代模型与后门模型在 W_probe 上的期望匹配率处于随机猜测水平加后门泛化误差。若 δ_probe < τ_probe，则以置信度 1−β 判定 student 并非从授权 π_T 蒸馏。∎

## 5. 实验设计

- **平台**：MuJoCo + Isaac Gym 双引擎（延续 R146 缓解）；12-DoF 四足；地形套件：台阶/碎石/斜坡/湿滑/弱光；机载算力按 Jetson 级延迟预算模拟。
- **传感**：IMU 1kHz、关节编码器、足端 6D F/T、前向深度（student）；teacher 额外 360° LiDAR。
- **对抗注入器**：IMU 慢变零偏欺骗器、F/T 伪造器、高程图投毒、蒸馏后门（数据投毒）、总线级共谋（同时攻所有通道）。
- **数据**：B_terrain 5000+ 接触事件；W_probe 512 探针；B_priv 延续 v22。
- **消融**：
  - (u) IP-566 开/关：跨物理单通道欺骗的检出率、误报率
  - (v) IP-567 开/关：滑移检出率、踏空事故率
  - (w) IP-568 锚头蒸馏开/关：student 漏检率随 ε_a 的缩放（验证命题 50 的线性）
  - (x) 水印探针开/关：后门/替代蒸馏检出率
  - (y) IP-570 在总线级共谋下的 χ_phys 分布与检测率
- **指标**：越障成功率、打滑检出率/误报率、高程残差分布、student/teacher 成功率比 ρ_success、探针匹配率 δ_probe、硬门 23~26 触发率、机载认证开销 ms/拍。
- **假设**：
  - H26 跨物理单通道欺骗检出率 ≥ 97%（换能层独立性的经验验证）
  - H27 滑移检出率 ≥ 95%，误报率 ≤ 2%
  - H28 student 越障成功率 ≥ teacher 的 97%（ρ_success ≥ 0.97）
  - H29 后门/替代蒸馏的探针检出率 ≥ 99%
  - H30 机载认证开销 ≤ 5ms/拍（不含策略前向）

## 6. 已知风险与缓解

| 编号 | 风险 | 缓解 |
|---|---|---|
| R147 | **IMU 慢变零偏**：攻击者注入落在 χ_fuse 阈值内的慢变偏差，缓慢拖偏 v̂_fus | (1) 零偏在线估计 + Allan 方差基线比对；(2) 静止窗口零偏重校准；(3) r_IMU 漂移速率约束（连续拍二阶差分上限） |
| R148 | **高程图投毒**：感知侧被攻破后 h_res 阈值被缓慢漂移归一化 | (1) h_res 双向校验（感知 vs 控制运动学）；(2) 落足后足底接触形状与高程图局部梯度一致性核查；(3) 阈值 τ_h 锚定在地面站标定值，机载侧只读 |
| R149 | **蒸馏数据投毒/后门**：D_demo 被污染，student 带后门通过探针之外的所有检查 | (1) W_probe 水印探针（硬门 25）；(2) 训练集血缘审计（延续 IP-557 DCDS）；(3) 锚头蒸馏约束使后门难以只影响动作而不影响锚值 |
| R150 | **总线级共因**：所有传感器读数汇入同一机载计算单元，单元被攻破则跨物理互证退化为多路同源 | (1) 关键锚（F/T、IMU）经独立安全 MCU 直连运动控制层（延续 R144 硬件力回路思路），机载计算层只读不写；(2) 安全 MCU 与主计算单元物理隔离供电与时钟；(3) CPIA 的 χ_phys 在安全 MCU 侧独立计算 |

**本轮最大风险**：**总线级共因（R150）**——跨物理独立性在换能层成立、在总线层崩塌，被攻破的机载计算单元可让硬门 23~26 同时失效；软件层面无法根除，只能靠安全 MCU 硬件隔离把攻击面压缩到物理供应链，这是 v24 必须直面的「信任根」问题。
<!-- ARTIFACT:END -->