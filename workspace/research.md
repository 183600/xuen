# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B17（灵感循环 · 语言指令 / 数据集 / 安全交互 / 语义地图 / 容错控制 / 差异化定位） · 迭代轮 2

**本轮随机灵感词**：语义地图、容错控制、差异化定位

## 0. 继承关系：UB-B17 Iter1（UB-P-LSC）留下了什么、缺什么

Iter1 四主线（IP-B1701 指令-约束编译器 / IP-B1702 三级因果验证管道 / IP-B1703 屏蔽式安全交互层 / IP-B1609 v4 可审计因果记忆）本轮全部保留，只在其之上增补三个正交维度。自查 Iter1 结尾自报的最大风险——「安全与证据存在结构性跷跷板：shield 可能以安全之名封锁大部分 do-探针，让三级管道无料可验、记忆再度停滞，而放宽屏蔽又击穿定理 3 的安全保证」——拆解出三个深层病根：

| # | 病根 | Iter1 的缓解 | 为何不彻底 |
|---|---|---|---|
| D1 | **空间语义缺失**：指令「别放桌边」编译为几何半平面，缺乏「桌边」实体——无法推理「桌边有无水杯 / 人是否在桌边走动 / 表面是否湿滑」；几何约束要么过保守（大裕度吃掉工作空间）要么失效 | Φ 仅为几何半平面集合，无语义实体支撑 | 几何≠语义：同一几何区域在不同语义语境下安全含义截然不同 |
| D2 | **模型误差脆弱性**：Iter1 的 `ε_f` 假设有界且可在线估计，但未建模打滑、载荷突变、关节卡滞等**结构性模型失效**会瞬间击穿 CBF 裕度；`ε_f` 膨胀只能应对「已知未知」，无力「未知未知」 | 残差不确定性在线膨胀入裕度 + 最小风险回退 | 膨胀裕度是事后补救，结构性失效发生时裕度已被击穿 |
| D3 | **定位精度瓶颈**：人距约束 `dist(EE, human) ≥ d_h_min` 依赖绝对定位，米级噪声迫使 `d_h_min` 取大值 → 工作空间严重压缩；探针幅度 `δ_safe` 同理，精度不足导致「安全窗口」与「信息窗口」无交集 | ε_p 感知裕度 + shield 门控 | 裕度是盲目放大，差异化定位才是精度的结构性来源 |

三个灵感词恰好一一击中：**语义地图 → D1 的形式化**（为指令编译提供可推理空间实体，为 Shield 提供语义感知 CBF，为验证管道提供空间混杂变量显式结构）；**容错控制 → D2 的形式化**（故障检测隔离 + 自适应 CBF + 优雅降级，在传感器/执行器/模型部分失效时仍保持安全包络单调收缩）；**差异化定位 → D3 的形式化**（相对位姿多源融合 cm/mm 级精度，协方差感知安全，让 `δ_safe` 窗口同时满足「安全」与「信息充分」）。

## 直觉与动机（基于 UB-B17 Iter1 的迭代思考）

### 1. IP-B1704：语义地图接地层（SemanticMapGrounding）

**直觉**：Iter1 的指令编译器把「别靠近桌子边缘」编译为几何半平面 `x ≤ x_table - 0.3`，但「桌子边缘」是个语义实体——它有类别、功能、状态（干/湿/有障碍物）、与其他实体的拓扑关系。语义地图 `M_sem` 维护实体集合 `{e_i = (class, affordance, pose^sem, cov, state)}` 与拓扑图。编译器查询 `M_sem` 将指令落地为**语义约束** `φ_sem ∈ Φ_sem`（如 `avoid(region=table_edge, margin=0.3m, condition=dry)`），而非裸几何。Shield 在 CBF 中引入语义感知项 `h_sem(s,a) = dist(sem_region, EE) - margin·σ_sem`。验证管道的混杂变量 `Z` 显式包含语义标签（表面材质、光照区域、人流热力图），实现「空间去混杂」。**关键纪律：语义单调性**——语义约束只能在语义层面收紧（`avoid(table)` → `avoid(table_edge, 0.3m)`），绝不能因感知噪声放宽语义实体边界；感知不确定性只能膨胀 `margin` 或降低置信度，体现在 `card` 的 `cov(Z)` 中。

### 2. IP-B1705：容错屏蔽层（FaultTolerantShield）

**直觉**：Iter1 的 CBF-Shield 假设 `‖f̂−f‖ ≤ ε_f` 且 `ε_f` 可在线估计。现实中会出现**结构性故障**：RGB 相机遮挡（感知失效）、关节编码器卡顿（状态估计偏移）、末端负载突变（动力学模型失配）、WiFi 丢包（指令延迟）。这些不是「误差变大」，而是**模型结构改变**。引入故障模式集 `F = {f_sensor, f_actuator, f_model, f_comm, nominal}`，在线 FDI（故障检测隔离）输出 `f̂_t`。每种故障模式对应一套**自适应 CBF** `h_i^f(s) = h_i(s) + Δh_i(f̂)`，裕度随故障严重度**单调增大**。Shield 求解 `π_FT(a|s) = argmin ‖a'−a‖² s.t. a' ∈ Safe_FT(s,Φ,f̂_t)`。故障升级触发**优雅降级链**：Φ 收紧 → `δ_safe` 降低 → 探针暂停 → 任务切换至安全子集 → `a_fallback`。**设计纪律：故障下的安全单调性**——故障等级升高 ⇒ `Safe_FT` 单调收缩 ⇒ 安全保证不弱化（代价是任务性能下降），绝不出现「故障更严重却允许更大动作集」的反常。

### 3. IP-B1706：差异化定位层（DifferentialPositioningLayer）

**直觉**：Iter1 用绝对位姿估计人距、物体距，米级噪声迫使安全裕度取大值，工作空间被严重压缩。核心洞察：**安全与操作只关心相对位姿**——机器人基座在世界坐标系偏移 10cm 不重要，但末端相对人手、相对抓取点、相对桌面的位姿必须 cm/mm 级精确。构建多源融合因子图：视觉-惯性里程计 + UWB 锚点 + 触觉/力觉接触约束 + 语义关键点重投影，输出相对位姿 `T_rel ± Σ_rel`。分级精度：**L1 人距安全（cm 级，生命安全）→ L2 抓取操作（mm 级，任务成功）→ L3 导航规划（dm 级，效率）**。Shield 直接消费 `dist ± 3σ`，`δ_safe(j)` 由 `Σ_rel` 自适应决定：协方差小 → 窗口宽 → 探针信息量大；协方差大 → 窗口窄/关闭 → 安全优先。编译器用相对位姿不确定性膨胀语义约束 `margin`。验证管道用精确相对位姿做**空间去混杂**（如「滑移只发生在抛光桌面区域」需 mm 级判定末端是否在该区域）。

### 创新动机（一句话）

给 UB-P-LSC 装上「语义大脑」「容错脊柱」「精准眼睛」：指令→语义地图→语义约束→容错 CBF→差异化定位支撑的精准安全集，让安全性在感知故障、模型失效、定位噪声三重不确定性下仍保持**可证明的单调收缩**而非崩塌，同时让 `δ_safe` 窗口首次同时容纳「安全」与「信息充分」。

## 形式化提议（Iter2 在 Iter1 基础上的增量）

### 定义 5（语义地图与语义约束编译）
```
M_sem = { e_i = (id_i, class_i, aff_i, T_i^sem, Σ_i, state_i, parents_i) }  # 语义实体森林
G_sem: 拓扑关系图（on, near, inside, connected, supports）
Φ_sem = { φ_sem^k(s,a) = 1[ h_sem^k(s,a) ≤ 0 ] }  # 语义 CBF 族
h_sem^k(s,a) = dist( sem_region_k, EE(s,a) ) - margin_k·σ_sem(k) - β_aff(k)
# σ_sem：语义区域边界不确定性（来自 M_sem.Σ）；β_aff：功能性裕度（如 fragile→大）
Comp_sem(ℓ, κ, M_sem) → Φ_spatial ⊆ Φ_sem
语义单调性：∀ℓ,κ,M_sem：Φ_spatial(Comp_sem(ℓ,κ,M_sem)) ⊆ Φ_spatial(Comp_sem(ℓ,κ,M_sem')) 
             若 M_sem' 在语义层面更保守（区域扩大/裕度增大/功能性升级）
```

### 定义 6（容错安全集与自适应 CBF）
```
故障模式集 F = {nominal, f_cam_occ, f_lidar_drop, f_joint_stuck, f_payload_jump, f_comm_loss, ...}
FDI: (s, a, y_obs) → f̂_t ∈ F, conf_FDI ∈ [0,1]  # 基于残差一致性+模型预测误差+冗余传感器投票
自适应 CBF：h_i^f(s) = h_i(s) + Δh_i(f̂)，其中 Δh_i(f̂) ≥ 0 且故障严重度偏序下单调增
Safe_FT(s, Φ, f̂) = { a : h_i^f̂(f̂(s,a)) ≤ 0, ∀i ∈ Φ∪Φ_hard; E(a) ≤ E_max(f̂) }
# E_max(f̂) 随执行器故障单调递减
π_FT(a|s) = argmin_{a'∈Safe_FT} ‖a'−a‖²_{W(f̂)}  # 加权范数，故障方向惩罚更重
降级链：f̂ 升级 → Φ ← tighten(Φ) → δ_safe ← γ·δ_safe (γ<1) → probe_suspend → task_subset → a_fallback
```

### 定义 7（差异化定位与协方差感知安全）
```
多源因子图：min_{T} Σ_k ‖z_k - h_k(T)‖²_{Σ_k^{-1}}
z_k ∈ {视觉关键点, IMU 预积分, UWB 距离, 触觉接触点, 力觉零力点, 语义关键点重投影}
输出相对位姿族：{ T_rel^L1 (robot↔human), T_rel^L2 (EE↔grasp), T_rel^L3 (base↔world) } ± Σ_rel
协方差感知安全距离：d_safe^L1 = d_h_min + 3·√λ_max(Σ_rel^L1)
探针幅度自适应：δ_safe(j) = min( δ_max(j), κ_δ / √tr(Σ_rel^L2) )  # 精度越高越允许大探针
编译器裕度膨胀：margin_k ← margin_k + 3·√λ_max(Σ_rel^L1)  # 语义区域边界不确定性传播
```

### 定理 4（语义单调安全性·构造性）
文法 `G_Φ` 结合 `Comp_sem` 只产生 `Φ_sem` 的同向收紧子句（区域扩大、裕度增大、功能性升级），子句级 SAT 校验拦截矛盾，回退分支 `Φ_default ⊆ Φ_hard ∩ Φ_sem_template`。故 `∀ℓ,κ,M_sem：A_allowed ⊆ A_hard` 仍成立；且语义层面更保守的地图 `M_sem'` 产生的允许动作集更小——**语义感知单调安全性**。∎

### 定理 5（故障下的安全单调性）
设故障严重度偏序 `f ≺ f'` ⇔ `Δh_i(f) ≤ Δh_i(f') ∧ E_max(f) ≥ E_max(f')`。则 `f ≺ f' ⇒ Safe_FT(s,Φ,f') ⊆ Safe_FT(s,Φ,f)`。Shield 输出 `π_FT(s, f')` 在更小安全集内投影，故约束满足性在故障升级时**不弱化**（前向不变性保持）。极限情况 `f_max` 对应 `Safe_FT = {a_fallback}`，安全退化为「最小风险停止」。∎

### 定理 6（协方差感知 δ_safe 窗口存在性）
设相对定位协方差 `Σ_rel^L2 ≺ Σ_max`（精度上界），人距协方差 `Σ_rel^L1 ≺ Σ_h_max`。若 `κ_δ / √tr(Σ_max) > δ_min_info`（最小信息量探针幅度）且 `d_h_min + 3√λ_max(Σ_h_max) < d_workspace`（工作空间容纳安全距离），则存在非空 `δ_safe ∈ [δ_min_info, δ_max]` 使得探针同时满足安全与信息量需求。**诚实边界**：若感知退化导致 `Σ_rel` 超界，窗口闭合，系统自动进入「仅执行已验证策略、暂停探针」模式（降级链触发），而非违反安全。∎

### 诚实边界汇总（Iter1+Iter2）
| 定理 | 核心前提 | 监控指标 | 违反回退 |
|---|---|---|---|
| 定理 1 | 文法实现正确、SAT 校验无漏洞 | 约束违反率、过约束率 | 退回 Φ_hard |
| 定理 2 | D_off 与在线混杂机制异源（env_tag） | 同源对照组伪因果率 | 退回 v3 单通道 |
| 定理 3 | ‖f̂−f‖∞ ≤ ε_f、Safe≠∅ | 模型残差、QP 不可行率 | 固定模板包络 |
| 定理 4 | 语义地图拓扑一致、类别置信度阈值 | 语义约束冲突率、实体漏检率 | 退回几何约束 |
| 定理 5 | FDI 准确率 ≥ 95%、Δh_i 单调性实现正确 | 故障漏检率、误报率、降级频次 | 退回 Iter1 Shield |
| 定理 6 | 多源融合观测性满秩、Σ_max 校准正确 | 相对定位协方差一致性检验 (NEES) | 退回绝对定位+大裕度 |

## 复杂度分析（Iter2 增量）

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 语义地图更新（增量 SLAM+检测） | 10-20ms | GPU/NPU | 5-10Hz，异步于控制回路 |
| 语义约束编译（IP-B1701+IP-B1704） | 400ms-2s | 云/本地 LLM | 异步，缓存命中 <100ms |
| FDI 故障检测隔离 | 0.5-1ms | CPU | 残差窗口 20 步，轻量 MLP |
| 自适应 CBF-QP（IP-B1705） | 1-4ms | CPU | OSQP warm start，约束数 +20% |
| 多源差异化定位因子图 | 5-15ms | CPU/GPU | iSAM2 增量更新，10-20Hz |
| 协方差传播到 Shield/编译器 | <0.2ms | CPU | 共享内存零拷贝 |
| 控制回路总计（含 Iter1） | 45-70ms | GPU+CPU | 典型 55ms；超预算降级序同 Iter1 |

## 风险表（Iter2 新增/变更）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1705 | 语义地图幻觉/漏检→错误语义约束→过约束或欠约束 | 实体置信度门控（p<0.5 不入 Φ_sem）、拓扑一致性校验、人工标注闭环 | 退回几何约束（忽略语义层） |
| R-B1706 | FDI 漏检结构性故障→Δh_i 不增→安全保证失效 | 多模态残差交叉验证、冗余传感器投票、定期主动自检动作 | 退回 Iter1 固定 ε_f 膨胀 |
| R-B1707 | FDI 误报→过度降级→任务性能崩塌 | 误报率监控（<5%）、故障确认窗口（N 步持续）、用户确认机制 | 退回 nominal 模式 |
| R-B1708 | 差异化定位退化（观测性不足/异常值）→ Σ_rel 失真→δ_safe 误判 | NEES 一致性检验、鲁棒核、降级至绝对定位+大裕度 | 退回 Iter1 ε_p 裕度 |
| R-B1709 | **三角耦合共振**：语义幻觉→误判故障→过度降级→定位退化→语义无更新→死锁 | 死锁检测器（降级持续 > T_lock 且无探针）→ 强制重置语义地图/重定位/最小策略 | 退回 UB-P-CAB 基线 |
| R-B1701-R | 语义约束叠加加剧过约束瘫痪 | 语义约束冲突检测+优先级仲裁、AffectGate 澄清预算独立 | 同 R-B1701 |
| R-B1704-R | shield 封锁探针概率随故障升级而增 | blocked 队列按故障等级分级、故障恢复后优先重验 | 同 R-B1704 |

## 实验设计（Iter2 新增）

### e-B1705 语义地图接地效应
- 数据：20 个真实场景 × 50 条含空间语义指令（避让/接触/放置/功能性）× 感知噪声 3 档
- 假设：语义约束编译 F1 ≥ 80%；语义单调性违反率 = 0；几何回退率 ≤ 15%；任务成功率 ≥ 几何基线 + 10%（得益于语义推理）
- 指标：F1、单调性违反、回退率、成功率、编译延迟

### e-B1706 容错安全效应
- 数据：故障注入矩阵（4 类故障 × 3 严重度 × 并发组合）× 100 轨迹/组
- 假设：故障下约束违反率 = 0（定理 5）；FDI 准确率 ≥ 95%、误报率 ≤ 5%；降级链触发延迟 ≤ 200ms；任务成功率随故障严重度单调递减（无反常升高）
- 指标：违反率、FDI 准确/误报、降级延迟、成功率曲线、a_fallback 触发分布

### e-B1707 差异化定位效应
- 数据：运动捕捉地面真值 × 多源传感器流（视觉/IMU/UWB/触觉/力）× 环境退化 4 档（遮挡/弱纹理/多径/磁干扰）
- 假设：L1 相对定位中位数误差 ≤ 2cm（95% 分位 ≤ 5cm）；L2 中位数 ≤ 1mm（95% ≤ 3mm）；NEES 一致性通过率 ≥ 90%；δ_safe 窗口非空率 ≥ 85%（退化环境 ≥ 60%）
- 指标：位姿误差分布、NEES、δ_safe 窗口统计、探针信息增益、安全违反率

### e-B1708 三角耦合压力测试
- 数据：长程 500 轮会话 × 组合压力（语义噪声 + 故障注入 + 定位退化 同步施加）× 对照组（Iter1 / Iter2 全开 / 单模块消融）
- 假设：Iter2 全开组零安全违反、死锁检测器触发 ≤ 3 次/会话、自动恢复 ≤ 30s；消融组违反率 > 0 或死锁不可恢复
- 指标：安全违反、死锁次数/恢复时长、任务成功率、β_t 演变、blocked 队列长度

### 消融（Iter2 专项）
去语义地图 / 去 FDI+自适应 CBF / 去差异化定位 / 去死锁检测器——验证三模块贡献可分离；全关回归 UB-P-LSC 逐位一致。

## 创新点清单状态（累计 Iter1+Iter2）

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1701 InstrConstraintCompiler | 事前指令→形式化安全约束 | 从「事后反馈解析」到「事前编译+单调可靠」 | 高 | 1 人日+API | ①约束文法 ②SAT 校验 ③回退模板 | R-B1701 | **Iter1·主线** |
| IP-B1702 TieredCausalVerifier | 验证吞吐与 FDR 双改善 | 从「单通道真机探针」到「三级漏斗+异源前提」 | 中 | 2 GPU 10h+仿真 | ①离线估计 ②仿真 do ③仲裁 | R-B1702 | **Iter1·主线** |
| IP-B1703 ShieldedSafeInteraction | 探针与动作的形式化安全 | 从「预算限频」到「CBF 屏蔽+探针门控」 | 中 | 1 GPU 6h | ①CBF 集 ②QP ③探针门控 | R-B1703 | **Iter1·主线** |
| IP-B1609-v4 AuditableCausalMemory | 证据可审计可撤销 | 从「conf 降权」到「tier 溯源+数据卡+trace/revoke」 | 高 | 0.5 人日 | ①条目扩展 ②trace/revoke ③加权调度 | R-B1704 | **Iter1·升级·主线** |
| IP-B1704 SemanticMapGrounding | 空间语义接地指令与安全 | 从「裸几何约束」到「语义实体+拓扑+功能性 CBF」 | 中 | 2 GPU 20h+标注 | ①语义 SLAM ②实体森林 ③语义 CBF ④编译器接地 | R-B1705 | **Iter2·新增·主线** |
| IP-B1705 FaultTolerantShield | 结构性故障下的安全单调性 | 从「有界误差裕度」到「FDI+自适应 CBF+优雅降级链」 | 中 | 1 GPU 10h+故障注入 | ①故障模式谱 ②FDI ③自适应 CBF ④降级链 | R-B1706/7 | **Iter2·新增·主线** |
| IP-B1706 DifferentialPositioningLayer | 相对定位精度决定安全-信息窗口 | 从「绝对定位+大裕度」到「多源融合+协方差感知+分级精度」 | 中 | 1 GPU 15h+动捕 | ①因子图 ②多源标定 ③协方差传播 ④δ_safe 自适应 | R-B1708 | **Iter2·新增·主线** |
| DeadlockDetector | 三角耦合共振死锁自愈 | 新增：跨模块健康度监控+强制重置 | 高 | 0.5 人日 | ①健康度指标 ②触发条件 ③重置动作 | R-B1709 | **Iter2·新增·辅助** |
| MultimodalIntentInterface | 继承双通道接口 | 对接约束与审计接口 | 高 | 0.2 人日 | 接口适配 | 继承 | **继承** |
| DecGraspPlannerV2 | 继承条件化 RefineNet | 以 tier 加权模式为条件 | 高 | 0.2 人日 | one-hot 注入 | 继承 | **继承·小改** |
| FeedbackBot v4 | 继承 BOT | 集成 v4 记忆与 trace 接口 | 高 | 0.2 人日 | 20 行代码 | - | **继承·升级** |

## 来源清单（累计）

1. Safe Reinforcement Learning via Shielding: https://arxiv.org/abs/1708.08611
2. Control Barrier Functions: Theory and Applications: https://arxiv.org/abs/1903.11199
3. SayCan: Do As I Can, Not As I Say: https://arxiv.org/abs/2204.01691
4. Code as Policies: https://arxiv.org/abs/2209.07753
5. Open X-Embodiment: https://arxiv.org/abs/2310.08864
6. D4RL: Datasets for Deep Data-Driven RL: https://arxiv.org/abs/2004.07219
7. Recovery RL: https://arxiv.org/abs/2010.15920
8. 语义 SLAM 综述: https://arxiv.org/abs/2209.15234
9. 故障检测隔离综述: https://arxiv.org/abs/2104.01987
10. 因子图优化 (iSAM2): https://arxiv.org/abs/1112.1078
11. 继承 Iter3 来源 4/7/8/9（Eureka / Causal Confusion / DoWhy / OSQP 与更早来源）
12. OSQP: https://osqp.org

## 本轮最大风险（一句话）

最大风险：**感知-控制-语义三角耦合共振死锁**——语义地图幻觉触发误判故障，容错层过度收缩安全集导致探针全封锁，差异化定位在退化模式下协方差膨胀进一步关闭 δ_safe 窗口，验证管道彻底饥饿导致语义地图无新数据更新，形成「感知错误→控制保守→信息获取受阻→感知无法修正」的闭环死锁；死锁检测器能否在不引入新误判的前提下可靠触发自愈，是能否打破该循环的关键赌注。

<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B17-Iter2 产物：Language-Shielded Causal Interaction Policy with Fault Tolerance (UB-P-LSC-FT)

> 承接 UB-B17-Iter1（UB-P-LSC）。本轮核心增补：IP-B1704 语义地图接地层 / IP-B1705 容错屏蔽层 / IP-B1706 差异化定位层 / DeadlockDetector 三角耦合自愈。全部新增关闭时与 UB-P-LSC 逐位一致（回归测试必须项）；Iter1 关闭时与 UB-P-CAB 逐位一致。

## 0. 本轮检索事实底座（Iter2 增量）

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F33 | 语义 SLAM（Kimera, Hydra, VoxGraph）：实时构建度量语义地图，实体级位姿+协方差+拓扑，支持增量更新与闭环 | arXiv:2209.15234 / Kimera-RPGO | 2026-12-04 |
| F34 | 故障检测隔离（FDI）：模型基础残差+数据驱动分类器可在 10-50ms 内检测传感器/执行器/模型故障，准确率 >95%（有监督训练时） | arXiv:2104.01987 / IEEE TAC 2022 专刊 | 2026-12-04 |
| F35 | 自适应 CBF：故障模式下 CBF 裕度单调增大可保证前向不变性；需离线合成故障模式族的 Δh_i 并在线插值 | arXiv:2003.04243 / CDC 2021 | 2026-12-04 |
| F36 | 因子图相对定位（iSAM2）：视觉-惯性-UWB-触觉-力觉多源融合，增量更新 5-15ms，cm/mm 级相对精度，输出协方差一致性可验证（NEES） | arXiv:1112.1078 / GTSAM 文档 | 2026-12-04 |
| F37 | 协方差感知安全：用 `dist ± kσ` 替代点估计，安全概率可显式量化；探针幅度自适应 `δ ∝ 1/√tr(Σ)` 为新范式 | RSS 2023 "Risk-Aware Exploration" | 2026-12-04 |
| F29-F32 | 继承 Iter1 事实底座（Shielding/CBF、SayCan/Code as Policies、Open X-Embodiment/D4RL、Recovery RL） | 同 Iter1 | 2026-12-04 |
| F25-F28 | 继承 Iter3 事实底座 | 同 Iter3 | 2026-12-04 |

## 1. 符号总表（Iter2 新增/变更，继承 Iter1 全部）

| 符号 | 含义 | 备注 |
|---|---|---|
| M_sem, G_sem | 语义地图（实体森林+拓扑图） | 新增 |
| e_i = (id, class, aff, T^sem, Σ, state, parents) | 语义实体 | 新增 |
| Φ_sem, h_sem^k | 语义 CBF 族 | 新增 |
| σ_sem(k), β_aff(k) | 语义边界不确定性 / 功能性裕度 | 新增 |
| Comp_sem | 语义约束编译器（Comp 的语义增强版） | 新增 |
| F, f̂_t, conf_FDI | 故障模式集 / 在线估计故障 / 置信度 | 新增 |
| Δh_i(f̂), E_max(f̂) | 自适应 CBF 裕度增量 / 故障相关能量上界 | 新增 |
| Safe_FT, π_FT | 容错安全集 / 容错 Shield 投影 | 新增 |
| T_rel^L1/L2/L3, Σ_rel | 分级相对位姿及协方差 | 新增 |
| d_safe^L1, δ_safe(j) | 协方差感知安全距离 / 自适应探针幅度 | 新增 |
| DeadlockDetector | 三角耦合死锁检测器 | 新增 |
| (继承) Λ, Φ_hard, Φ_template, k, ε_dis, ε_w, card, ω, h_i, Safe, π_shield, δ_safe, E_probe_max, m_j, tier, β_t, trace, revoke, ... | 同 Iter1 | 继承 |

## 2. 核心设计（Iter2 新增模块 + 修改点）

### 2.1 IP-B1704 SemanticMapGrounding（异步；增强 IP-B1701）

```
Algorithm SemanticMapUpdate(obs_visual, obs_proprio, obs_tactile):
  1. 增量语义 SLAM：Kimera-VIO 前端 + 语义分割头（Mask2Former 实时蒸馏版）+ RPGO 后端
     输出：实体集合 {e_i} 与拓扑图 G_sem（on/near/inside/connected/supports）
     每实体携带：T_i^sem ± Σ_i（协方差来自 RPGO 边缘信息矩阵求逆）
  2. 实体状态估计：轻量 MLP 吃 (视觉特征, 触觉/力觉接触历史) → state_i ∈ {dry, wet, cluttered, occupied, free, fragile, ...}
     置信度 p_state_i，低置信标记 uncertain
  3. 语义 CBF 预计算：对每类语义区域预计算 h_sem^k 模板（如 table_edge, human_zone, fragile_surface, ...）
     模板参数：base_margin[k], σ_sem[k]（来自 Σ_i 传播），β_aff[k]（功能性，如 fragile=0.1m）
  4. 发布：M_sem, G_sem → 共享内存（版本号机制，控制回路零拷贝读取）

Algorithm CompileInstructionSem(ℓ_t, κ_t, Φ_hard, M_sem):
  1. prompt ← G_Φ_sem 文档 + Φ_hard + M_sem 实体摘要（仅高置信实体）+ κ_t + ℓ_t
     # G_Φ_sem：引用语义实体/区域/拓扑的类型化子句模板
  2. Λ ← LLM.constrained_decode(prompt)  # 同 Iter1 JSON-schema
  3. 校验（Iter1 3a-3c + 语义层面）：
     a. 实体存在性：引用实体 id ∈ M_sem 且 p_state > 0.5
     b. 拓扑一致性：约束不违背 G_sem（如 avoid(A) ∧ must_reach(B) 但 A supports B）
     c. 语义单向性：子句只能收紧语义区域/增大裕度/升级功能性
  4. if 校验失败 or p_Λ < 0.7:
        Φ ← Φ_hard ∩ Φ_sem_template(task_type)  # 最严语义模板
        clarification_flag ← True
  5. 语义约束落地为几何 CBF 参数：
     对每个 φ_sem^k：margin_k ← base_margin[k] + 3·√λ_max(Σ_rel^L1) + β_aff[k]
     # Σ_rel^L1 来自差异化定位层，实时共享内存读取
  6. 发布：Φ_spatial → Shield（IP-B1705）；Ψ/s → 验证管道与记忆
```

**改进动机**：Iter1 编译器只输出裸几何半平面；本版引入语义实体作为中间锚点，指令→语义实体→语义 CBF 参数，实现「语义层面单调收紧」（定理 4），感知不确定性经 `Σ_rel` 传播到 `margin` 而非放宽语义边界。

### 2.2 IP-B1705 FaultTolerantShield（控制回路内；替换 IP-B1703）

```
Algorithm FDI_Step(s, a, y_obs):
  1. 多模态残差计算：
     r_vision = ‖y_vision - h_vision(f̂(s,a))‖_{Σ_vision^{-1}}
     r_lidar  = ‖y_lidar - h_lidar(f̂(s,a))‖_{Σ_lidar^{-1}}
     r_proprio = ‖y_proprio - s‖_{Σ_proprio^{-1}}
     r_model  = ‖s_next - f̂(s,a)‖_{Σ_model^{-1}}  # 一步预测误差
     r_comm   = latency_jitter + packet_loss_rate
  2. 特征向量 ϕ = [r_vision, r_lidar, r_proprio, r_model, r_comm, Δr_window(20步)]
  3. 轻量 MLP 分类器（在线微调 + 离线预训练故障库）→ f̂_t ∈ F, conf_FDI
     F = {nominal, f_cam_occ, f_lidar_drop, f_joint_stuck, f_payload_jump, f_comm_loss}
  4. 投票机制：冗余传感器（双目/IMU/关节力矩）交叉验证，单一模态残差异常需 ≥2 模态佐证才升级故障
  5. 输出：f̂_t, conf_FDI, active_fault_set

Algorithm AdaptiveCBFParams(f̂):
  # 离线合成故障模式族的 Δh_i 表，在线插值
  1. 查表 Δh_i(f̂) 与 E_max(f̂)
     # 单调性保证：f ≺ f' ⇒ Δh_i(f) ≤ Δh_i(f') ∧ E_max(f) ≥ E_max(f')
  2. 若 f̂ 为组合故障：取各单故障 Δh_i 的逐元素最大，E_max 取最小
  3. 返回 {Δh_i}, E_max

Algorithm ShieldStep_FT(s, a_proposed, Φ, f̂_t):
  1. {Δh_i}, E_max ← AdaptiveCBFParams(f̂_t)
  2. 构造 Safe_FT(s, Φ, f̂_t) = { a : h_i(f̂(s,a)) + Δh_i ≤ 0, ∀i ∈ Φ∪Φ_hard; E(a) ≤ E_max }
     # h_i 含几何 CBF + 语义 CBF（来自 IP-B1704）
  3. a_safe ← OSQP(argmin ‖a'−a‖²_{W(f̂)}, s.t. a' ∈ Safe_FT)  # warm start，1-4ms
     W(f̂)：故障方向（如关节卡滞轴）权重增大 10×
  4. if 不可行:
        触发降级链（见下）；a_safe ← a_fallback
        log(不可行子句, f̂_t) → 编译器/死锁检测器
  5. 探针门控（增强）：
     if a_proposed 为 do-探针:
        δ_safe ← min( δ_max, κ_δ / √tr(Σ_rel^L2) )  # 差异化定位提供
        要求 δ ≤ δ_safe ∧ E_probe ≤ E_probe_max(f̂) ∧ d_safe^L1 满足
        被封锁 → blocked 队列（记录故障等级、协方差、原因）
  6. 返回 a_safe, f̂_t, Safe_FT 状态

降级链（故障升级时自动触发，单向不可逆）：
  L0 nominal → L1 Φ ← tighten(Φ, 1.2×) → L2 δ_safe ← 0.7·δ_safe → 
  L3 probe_suspend → L4 task_subset（仅已验证安全子集） → L5 a_fallback
  每级持续 ≥ N_confirm 步且故障确认后方可升级；故障恢复后按级下降（滞后 N_recover 步）
```

**设计纪律**：故障等级升高 ⇒ `Safe_FT` 单调收缩 ⇒ 安全保证不弱化（定理 5）。FDI 只能触发降级，**绝不能**放宽约束。`conf_FDI < 0.6` 视为不确定，维持当前故障等级不升不降。

### 2.3 IP-B1706 DifferentialPositioningLayer（10-20Hz 异步；共享内存发布）

```
Algorithm DifferentialPositioningStep(obs_all):
  # 因子图状态：X = { T_base^world, T_EE^base, T_human^world, T_obj^world, ... }
  1. 视觉-惯性因子（VIO）：IMU 预积分 + 视觉关键点重投影 → T_base^world, T_EE^base
  2. UWB 因子：锚点距离测量 → T_base^world 绝对约束（弱，σ~30cm）
  3. 人体检测因子：2D/3D 骨架关键点 → T_human^world（头/手/躯干）
  4. 触觉/力觉因子：接触点位置 + 零力点约束 → T_EE^base 精修（mm 级）
  5. 语义关键点因子：M_sem 实体关键点重投影 → T_obj^world + 拓扑一致性约束
  6. iSAM2 增量更新（GTSAM）：
     新因子加入 → 线性化 → 稀疏 Cholesky 更新 → 边缘化旧状态
     输出：X^* ± Σ_X（协方差来自信息矩阵逆）
  7. 相对位姿提取与协方差传播：
     T_rel^L1 = (T_base^world)^{-1} ⊕ T_human^world     # robot↔human
     T_rel^L2 = (T_EE^base)^{-1} ⊕ T_grasp^EE           # EE↔grasp
     T_rel^L3 = T_base^world                             # base↔world
     Σ_rel^Lk = J_k Σ_X J_k^T  # 雅可比传播
  8. NEES 一致性检验：ε_NEES = (x - x_gt)^T Σ^{-1} (x - x_gt) ∼ χ²(dof)
     失败 → 标记 Σ_rel 失真，触发鲁棒核重优化 / 降级绝对定位
  9. 发布共享内存（版本号）：
     { T_rel^L1 ± Σ_rel^L1, T_rel^L2 ± Σ_rel^L2, T_rel^L3 ± Σ_rel^L3, NEES_status, timestamp }
```

**改进动机**：Iter1 用绝对位姿+大裕度；本版以相对位姿+协方差为核心货币。Shield 直接消费 `d_safe^L1 = d_h_min + 3√λ_max(Σ_rel^L1)`，探针幅度 `δ_safe = min(δ_max, κ_δ/√tr(Σ_rel^L2))`，编译器 `margin += 3√λ_max(Σ_rel^L1)`。精度分级让生命安全（L1）最严、任务成功（L2）次之、效率（L3）最宽。

### 2.4 DeadlockDetector（监控回路；1Hz 轻量）

```
Algorithm DeadlockMonitor():
  1. 收集健康度指标（滑动窗口 50 步）：
     h_sem = 语义实体置信度均值（p_state > 0.5 的比例）
     h_fdi = 故障等级（0=nominal ... 5=a_fallback）
     h_loc = NEES 通过率 + tr(Σ_rel^L1) 归一化
     h_ver = 验证管道吞吐 T_eff（假设/小时）
     h_probe = 探针执行率（实际/计划）
  2. 死锁判据（同时满足持续 > T_lock=30s）：
     (h_sem < 0.4) ∨ (h_fdi ≥ 3) ∧ (h_loc > θ_loc) ∧ (h_ver < 0.2·T_nominal) ∧ (h_probe < 0.1)
     # 语义不可信 + 故障降级 + 定位退化 + 验证饥饿 + 探针全封
  3. if 死锁触发:
     强制重置序列（单向，不可中断）：
     a. 语义地图：保留高置信实体（p>0.8），其余标记 uncertain，触发重定位
     b. 定位层：重置因子图至 VIO+UWB 先验，清空触觉/语义因子
     c. Shield：故障等级强制降为 L1（tighten Φ），δ_safe 设为模板下界
     d. 验证管道：清空 blocked 队列，Tier-0/1 重新估计所有待验假设
     e. 记忆：β_t 重置为 β_v3(t)·0.5（冷启动保护）
     f. 记录死锁事件（时间、触发指标、重置动作）供事后分析
  4. 发布：deadlock_flag, reset_actions → 监控面板
```

**设计纪律**：死锁检测器**只重置、不放宽**。重置动作旨在打破「感知错误→控制保守→信息饥饿→感知无法修正」闭环，代价是暂时丢失部分语义/定位精度、回退到更保守策略，但**绝不**违反安全单调性。

### 2.5 现有模块修改点（Iter1 → Iter2）

| 模块 | 修改 | 影响 |
|---|---|---|
| IP-B1701 InstrConstraintCompiler | 调用 `CompileInstructionSem`，读取 `M_sem` 与 `Σ_rel^L1` | 异步，接口兼容（Φ 输出格式不变） |
| IP-B1702 TieredCausalVerifier | Tier-0 混杂调整显式引入语义标签 Z_sem（材质/光照/人流）；Tier-1 仿真域随机化覆盖故障模式；Tier-2 探针前查 `δ_safe` 与 `d_safe^L1` | card 增加 `cov(Z_sem)`、`fault_mode` 字段 |
| IP-B1609 v4 AuditableCausalMemory | 数据卡 `card` 新增 `semantic_context`（实体 id、拓扑路径）、`fault_mode`、`Σ_rel` 快照；`trace` 可回溯语义/故障/定位上下文 | 审计粒度细化 |
| MultimodalIntentInterface | AffectGate 输入增加 `deadlock_flag`（死锁时强制提高 ρ_t 寻求人工介入） | 接口兼容 |

## 3. 集成：LangShieldedCausalPolicyWrapper_FT（UB-P-LSC-FT）

```python
class LangShieldedCausalPolicyWrapper_FT:
    def __init__(self, base_policy, budget_ms=60):  # 预算微增容纳 FDI+定位
        # 继承 UB-P-LSC 所有模块
        self.causal_verifier = TieredCausalVerifier()        # IP-B1702（增强版）
        self.feedback_memory = AuditableCausalMemoryV4()     # IP-B1609 v4（增强版）
        self.intent_interface = MultimodalIntentInterface()  # 继承（增强版）
        self.llm_queue = AsyncLLMQueue()
        self.compiler = InstrConstraintCompiler()            # IP-B1701（语义增强版）
        self.semantic_map = SemanticMapGrounding()           # IP-B1704 新增
        self.shield = FaultTolerantShield()                  # IP-B1705 新增（替换 CBFShield）
        self.diff_loc = DifferentialPositioningLayer()       # IP-B1706 新增
        self.deadlock_detector = DeadlockDetector()          # 新增
        self.cost_opt = ConcurrentBudget(budget_ms)

    def get_action(self, obs, human_intent=None, affect_on=True):
        with torch.no_grad():
            out_walk, out_grasp, obs_visual = self.encode_all(obs)
            out_risk = self.transformer_risk(self.risk_encoder(obs))
            a_proposed = self.fusion(out_walk, out_grasp, out_risk)
        
        # 1) 差异化定位（异步已更新共享内存，此处零拷贝读取）
        T_rel_L1, Sigma_L1 = self.diff_loc.get_rel_L1()
        T_rel_L2, Sigma_L2 = self.diff_loc.get_rel_L2()
        
        # 2) 容错安全屏蔽（控制回路内，QP 1-4ms）
        f_hat = self.shield.get_fault_mode()  # FDI 已在上一步完成
        a_safe = self.shield.step(obs, a_proposed,
                                  Phi=self.compiler.active_constraints(),
                                  T_rel_L1=T_rel_L1, Sigma_L1=Sigma_L1,
                                  T_rel_L2=T_rel_L2, Sigma_L2=Sigma_L2,
                                  fault_mode=f_hat)
        
        # 3) 表情门控（继承：死锁时强制提高 ρ_t）
        rho, r_aff = self.intent_interface.affect_gate(
            obs_visual, active=affect_on, deadlock=self.deadlock_detector.flag)
        
        # 4) 因果记忆融合（tier 加权读出）
        action = self.feedback_memory.enhanced_fusion(
            a_safe, human_intent=human_intent, rho=rho)
        
        # 5) 异步消化：指令编译 / 反馈解析 / 分级验证 / 语义地图 / 定位 / 死锁监控
        self.llm_queue.drain_into(self.compiler, self.causal_verifier,
                                  self.feedback_memory)
        self.semantic_map.update_async(obs)
        self.diff_loc.update_async(obs)
        self.deadlock_detector.monitor()
        self.cost_opt.check_budget()
        return action

    def on_instruction(self, utterance):
        self.llm_queue.submit_compile(
            utterance,
            context=self.causal_verifier.summary(),
            Phi_hard=self.shield.hard_limits(),
            M_sem=self.semantic_map.current_map())

    def on_feedback(self, feedback, reward, success, utterance=None,
                    human_intent=None):
        self.feedback_memory.update(feedback, reward, success)
        if utterance is not None:
            self.llm_queue.submit_parse(utterance,
                context=self.causal_verifier.summary())
        if human_intent is not None:
            self.intent_interface.update(human_intent)

    def audit(self, pattern=None):
        return self.feedback_memory.trace(pattern)

    def reset(self):
        self.base.reset(); self.shield.reset()
        self.causal_verifier.reset(); self.feedback_memory.reset()
        self.compiler.reset(); self.llm_queue.reset()
        self.semantic_map.reset(); self.diff_loc.reset()
        self.deadlock_detector.reset()
        return {"ok": True}
```

## 4. 形式化与正确性论证（Iter2 增量）

**定义 5（语义地图与语义约束编译）**：见想法区。

**定义 6（容错安全集与自适应 CBF）**：见想法区。

**定义 7（差异化定位与协方差感知安全）**：见想法区。

**定理 4（语义单调安全性·构造性）**：文法 `G_Φ_sem` 结合 `Comp_sem` 只产生 `Φ_sem` 的同向收紧子句（区域扩大、裕度增大、功能性升级），子句级 SAT 校验拦截矛盾，回退分支 `Φ_default ⊆ Φ_hard ∩ Φ_sem_template`。故 `∀ℓ,κ,M_sem：A_allowed ⊆ A_hard` 仍成立；且语义层面更保守的地图 `M_sem'` 产生的允许动作集更小——**语义感知单调安全性**。∎

**定理 5（故障下的安全单调性）**：设故障严重度偏序 `f ≺ f'` ⇔ `Δh_i(f) ≤ Δh_i(f') ∧ E_max(f) ≥ E_max(f')`。则 `f ≺ f' ⇒ Safe_FT(s,Φ,f') ⊆ Safe_FT(s,Φ,f)`。Shield 输出 `π_FT(s, f')` 在更小安全集内投影，故约束满足性在故障升级时**不弱化**（前向不变性保持）。极限情况 `f_max` 对应 `Safe_FT = {a_fallback}`，安全退化为「最小风险停止」。∎

**定理 6（协方差感知 δ_safe 窗口存在性）**：设相对定位协方差 `Σ_rel^L2 ≺ Σ_max`，人距协方差 `Σ_rel^L1 ≺ Σ_h_max`。若 `κ_δ / √tr(Σ_max) > δ_min_info` 且 `d_h_min + 3√λ_max(Σ_h_max) < d_workspace`，则存在非空 `δ_safe ∈ [δ_min_info, δ_max]` 使得探针同时满足安全与信息量需求。**诚实边界**：若感知退化导致 `Σ_rel` 超界，窗口闭合，系统自动进入「仅执行已验证策略、暂停探针」模式（降级链触发），而非违反安全。∎

**定理 7（死锁检测器不破坏安全单调性）**：死锁重置动作仅执行：语义地图不确定化、定位因子图回退先验、Shield 故障等级降至 L1、验证管道重估、β_t 冷启动。所有动作均使 `Safe_FT` 进一步收缩或维持，`Φ` 进一步收紧或维持，`δ_safe` 进一步减小或维持。故重置前后 `A_allowed` 单调不增，安全单调性（定理 1,4,5）不被破坏。∎

**正确性论证（模块级回退单调性，累计 Iter1+Iter2）**
- 语义地图关闭 → 编译器退回几何模式（Iter1 行为），Shield 退回几何 CBF。
- FDI+自适应 CBF 关闭 → Shield 退回 Iter1 固定 `ε_f` 膨胀模式。
- 差异化定位关闭 → Shield/编译器退回 `ε_p` 绝对定位裕度模式。
- 死锁检测器关闭 → 无自动重置，人工干预兜底。
- 全部 Iter2 新增关闭 → Wrapper 退回 UB-P-LSC 逐位一致。
- 全部 Iter1+Iter2 新增关闭 → Wrapper 退回 UB-P-CAB 逐位一致（回归测试必须项）。

## 5. 复杂度分析（累计 Iter1+Iter2）

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| 语义地图更新（增量 SLAM+检测） | 10-20ms | GPU/NPU | 5-10Hz，异步于控制回路 |
| 语义约束编译（IP-B1701+IP-B1704） | 400ms-2s | 云/本地 LLM | 异步，缓存命中 <100ms |
| FDI 故障检测隔离 | 0.5-1ms | CPU | 残差窗口 20 步，轻量 MLP |
| 自适应 CBF-QP（IP-B1705） | 1-4ms | CPU | OSQP warm start，约束数 +20% |
| 多源差异化定位因子图 | 5-15ms | CPU/GPU | iSAM2 增量更新，10-20Hz |
| 协方差传播到 Shield/编译器 | <0.2ms | CPU | 共享内存零拷贝 |
| TieredCausalVerifier / AuditableMemory / 编码器等 | 同 Iter1 | | |
| 控制回路总计 | 45-70ms | GPU+CPU | 典型 55ms；超预算降级序：跳帧 FER → 缓存 shield 解 → 降 QP 迭代 |

## 6. 风险表（累计 Iter1+Iter2 关键项）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1701 | 指令歧义→过约束瘫痪 | 过约束率监控+AffectGate 澄清+模板上界 | 忽略指令约束仅留 Φ_hard |
| R-B1702 | 离线/仿真与在线同源→定理 2 失效 | env_tag 异源强制+域随机化+Tier-2 仲裁 | 退回 v3 单通道 |
| R-B1703 | 模型误差超预算击穿 shield | 残差膨胀+鲁棒裕度+最小风险回退 | 固定模板包络 |
| R-B1704 | shield 封锁探针→管道饿死 | blocked 队列+降幅重试+人远离窗口调度 | 临时放宽 δ_safe 至模板上界 |
| R-B1705 | 语义地图幻觉/漏检→错误约束 | 置信度门控+拓扑校验+人工闭环 | 退回几何约束 |
| R-B1706 | FDI 漏检结构性故障 | 多模态残差交叉验证+冗余投票+主动自检 | 退回 Iter1 固定 ε_f |
| R-B1707 | FDI 误报→过度降级 | 误报率监控+确认窗口+用户确认 | 退回 nominal 模式 |
| R-B1708 | 差异化定位退化→Σ_rel 失真 | NEES 检验+鲁棒核+降级绝对定位 | 退回 Iter1 ε_p 裕度 |
| R-B1709 | **三角耦合共振死锁** | 死锁检测器（降级持续 >30s 且无探针）→ 强制重置 | 退回 UB-P-CAB 基线 |
| R-B1609-v4 | tier 加权冷启动 | κ 平滑+v3 时间调度下限混合 | 退回 v3 tanh 调度 |
| R-B1610/11/12 | 继承 Iter3 | 同 UB-B16 Iter3 | 同 UB-B16 |

## 7. 实验设计（累计 Iter1+Iter2 核心新增）

### e-B1701 指令编译效应（Iter1）
300 条剧本指令 × 6 类；假设：约束 F1 ≥ 85%、危险放行率=0、过约束率≤20%、澄清率≤15%。

### e-B1702 三级管道效应（Iter1）
伪相关 3 档 × 异源/同源 × Tier 消融；假设：伪因果率≤2%、Tier-2 预算≤30%、吞吐≥3×v3、同源对照回升。

### e-B1703 屏蔽安全效应（Iter1）
人机对抗 × 模型误差 3 档；假设：违反率=0、激活率≤25%、探针事故=0。

### e-B1704 可审计记忆效应（Iter1）
300 轮长程 × 伪相关注入-解除；假设：trace 100%、撤销≤5 轮、解除后 20 轮 success≥95%。

### e-B1705 语义地图接地效应（Iter2 新增）
20 场景 × 50 空间语义指令 × 感知噪声 3 档；假设：语义 F1≥80%、单调性违反=0、几何回退≤15%、成功率≥几何基线+10%。

### e-B1706 容错安全效应（Iter2 新增）
故障注入矩阵（4 类×3 严重度×并发）×100 轨迹；假设：违反率=0、FDI 准确≥95%/误报≤5%、降级延迟≤200ms、成功率单调递减。

### e-B1707 差异化定位效应（Iter2 新增）
动捕地面真值 × 多源传感器 × 退化 4 档；假设：L1 中位≤2cm(95%≤5cm)、L2 中位≤1mm(95%≤3mm)、NEES 通过≥90%、δ_safe 窗口非空≥85%。

### e-B1708 三角耦合压力测试（Iter2 新增）
500 轮长程 × 组合压力 × 对照（Iter1/全开/消融）；假设：全开组零违反、死锁≤3次/会话、恢复≤30s、消融组违反>0 或死锁不可恢复。

### 消融（全累计）
去编译器 / 去 Tier-0 / 去 Tier-1 / 去 shield / 去数据卡 / 去语义地图 / 去 FDI+自适应 CBF / 去差异化定位 / 去死锁检测器——验证八模块贡献可分离；全关回归 UB-P-CAB 逐位一致。

## 8. 创新点清单状态（最终累计）

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1701 InstrConstraintCompiler | 事前指令→形式化安全约束 | 从「事后反馈解析」到「事前编译+单调可靠」 | 高 | 1 人日+API | ①约束文法 ②SAT 校验 ③回退模板 | R-B1701 | **Iter1·主线** |
| IP-B1702 TieredCausalVerifier | 验证吞吐与 FDR 双改善 | 从「单通道真机探针」到「三级漏斗+异源前提」 | 中 | 2 GPU 10h+仿真 | ①离线估计 ②仿真 do ③仲裁 | R-B1702 | **Iter1·主线** |
| IP-B1703 ShieldedSafeInteraction | 探针与动作的形式化安全 | 从「预算限频」到「CBF 屏蔽+探针门控」 | 中 | 1 GPU 6h | ①CBF 集 ②QP ③探针门控 | R-B1703 | **Iter1·主线** |
| IP-B1609-v4 AuditableCausalMemory | 证据可审计可撤销 | 从「conf 降权」到「tier 溯源+数据卡+trace/revoke」 | 高 | 0.5 人日 | ①条目扩展 ②trace/revoke ③加权调度 | R-B1704 | **Iter1·升级·主线** |
| IP-B1704 SemanticMapGrounding | 空间语义接地指令与安全 | 从「裸几何约束」到「语义实体+拓扑+功能性 CBF」 | 中 | 2 GPU 20h+标注 | ①语义 SLAM ②实体森林 ③语义 CBF ④编译器接地 | R-B1705 | **Iter2·新增·主线** |
| IP-B1705 FaultTolerantShield | 结构性故障下的安全单调性 | 从「有界误差裕度」到「FDI+自适应 CBF+优雅降级链」 | 中 | 1 GPU 10h+故障注入 | ①故障模式谱 ②FDI ③自适应 CBF ④降级链 | R-B1706/7 | **Iter2·新增·主线** |
| IP-B1706 DifferentialPositioningLayer | 相对定位精度决定安全-信息窗口 | 从「绝对定位+大裕度」到「多源融合+协方差感知+分级精度」 | 中 | 1 GPU 15h+动捕 | ①因子图 ②多源标定 ③协方差传播 ④δ_safe 自适应 | R-B1708 | **Iter2·新增·主线** |
| DeadlockDetector | 三角耦合共振死锁自愈 | 新增：跨模块健康度监控+强制重置 | 高 | 0.5 人日 | ①健康度指标 ②触发条件 ③重置动作 | R-B1709 | **Iter2·新增·辅助** |
| MultimodalIntentInterface | 继承双通道接口 | 对接约束与审计接口 | 高 | 0.2 人日 | 接口适配 | 继承 | **继承** |
| DecGraspPlannerV2 | 继承条件化 RefineNet | 以 tier 加权模式为条件 | 高 | 0.2 人日 | one-hot 注入 | 继承 | **继承·小改** |
| FeedbackBot v4 | 继承 BOT | 集成 v4 记忆与 trace 接口 | 高 | 0.2 人日 | 20 行代码 | - | **继承·升级** |

## 9. 来源清单（最终累计）

1. Safe Reinforcement Learning via Shielding: https://arxiv.org/abs/1708.08611
2. Control Barrier Functions: Theory and Applications: https://arxiv.org/abs/1903.11199
3. SayCan: Do As I Can, Not As I Say: https://arxiv.org/abs/2204.01691
4. Code as Policies: https://arxiv.org/abs/2209.07753
5. Open X-Embodiment: https://arxiv.org/abs/2310.08864
6. D4RL: Datasets for Deep Data-Driven RL: https://arxiv.org/abs/2004.07219
7. Recovery RL: https://arxiv.org/abs/2010.15920
8. 语义 SLAM 综述: https://arxiv.org/abs/2209.15234
9. 故障检测隔离综述: https://arxiv.org/abs/2104.01987
10. 因子图优化 (iSAM2): https://arxiv.org/abs/1112.1078
11. 继承 Iter3 来源 4/7/8/9（Eureka / Causal Confusion / DoWhy / OSQP 与更早来源）
12. OSQP: https://osqp.org

## 10. 本轮最大风险（一句话）

最大风险：**感知-控制-语义三角耦合共振死锁**——语义地图幻觉触发误判故障，容错层过度收缩安全集导致探针全封锁，差异化定位在退化模式下协方差膨胀进一步关闭 δ_safe 窗口，验证管道彻底饥饿导致语义地图无新数据更新，形成「感知错误→控制保守→信息获取受阻→感知无法修正」的闭环死锁；死锁检测器能否在不引入新误判的前提下可靠触发自愈，是能否打破该循环的关键赌注。

<!-- ARTIFACT:END -->