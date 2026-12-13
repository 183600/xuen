# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v15 · G-CARE（I20/I21/I22）on AXIS-MIX+CF-SIM+EDGE

> 本产物区继承 U14（AXIS-MIX + CF-SIM + EDGE-LADDER，v14），在 v14 的“数据侧泛化 + 仿真侧反事实 + 推理侧算力分层”之上，补一层**运行时感知-行动守护**：新增 **I20 STEREO-SHIELD**（目标感知的立体碰撞盾）、**I21 INSTANCE-GRAPH**（4 视角米制实例图）、**I22 INTERFERENCE-SUPERVISOR**（事件驱动干扰监督）；I17/I18/I19 升级为“带碰撞/干扰轴的数据与仿真 + 风险触发算力阶梯”；I9 被 I20 吸收为快速预滤波，I11' 继续冻结，I14 保留为可靠性层。每条含 动机 / 与现有方案差异 / 技术可行性 / 落地步骤 / 【形式化】 / 复杂度 / 正确性 / 风险。事实底座 F1–F26 见想法区 §0（检索于 2026-12-13）。

---

## 0. 方案概览：G-CARE = I21 实例图 + I20 立体盾 + I22 干扰监督

一句话：**用 I21 把 4 路 RGB 变成“带 ID、米制 3D、状态与语言标签”的桌面实例图；用 I20 在这张图上做“只挡任务无关障碍/人体、不挡目标/容器”的全身+夹持物碰撞盾；用 I22 监测实例图 diff、碰撞风险与 chunk 偏差，事件驱动地停/退/重感知/重规划/最小恢复，并用恢复预算保护步骤分。I17/I18/I19 继续做数据/仿真/算力，但新增碰撞/干扰轴与风险触发。**

```
训练侧（离线，1–2×A6000/4090）：
  官方 32 任务 (33,276 eps / ≈169h) ──► I17+ 轴标注（原五轴 + 碰撞风险 + 干扰/恢复）
        │                                   ├─ 两级组 DRO + 质量/多样性采样
        │                                   └─ I21 实例标签替代 DINOv2/检测器代理
        └─► I18+ real2sim/反事实（换物体/背景/干扰/位姿 + 人手/位移/容器状态/碰撞）
              └─► 轨迹重定向 + WMA-0 筛选 ──► sim gate（debug probe）──► 接受/拒绝

推理侧（在线，N=3 端口示例）：
  port 8765..8765+N-1 ──► A-BUS（I16：QoS/端口隔离/心跳）
    ├─ tier 0 安全层：I12 JSG（≤0.1ms）+ I20 STEREO-SHIELD（≤1ms CPU）+ I3 沙盒
    ├─ tier 1 快策略：I1/I10 蒸馏 0.3–0.5B INT8（10–30Hz chunk）
    │                 + I21 蒸馏实例头（<5ms）+ I22 事件检测（<5ms）
    ├─ tier 2 大 VLA：WLA-1.0/π0.5 级 3–7B（1–2Hz；I22 事件/高不确定时升级）
    ├─ tier 3 验证器：WMA-0 未来预测 + 轻量 value head（异步、advisory）
    └─ 调度：deadline + 风险（碰撞/干扰）+ 不确定性；TTL/A-BUS 保证过期块不执行
```

| 条目 | 名称 | 对应灵感词 | 状态 | 优先级 |
|---|---|---|---|---|
| I1 | 轻量 VLA 主干 + 块级流水线服务 | 低成本方案 | 继承（tier 1） | P0 |
| I2' | 关节空间直驱跟踪 | 关节空间控制 | 继承 | P0 |
| I3 | 动作沙盒整流器 | 安全交互 | 继承（tier 0） | P0 |
| I4 | 扰动反射 3.5 | 情感语音 | 继承（可靠性层） | P1 |
| I5 | 感知降载工程 | 低成本方案 | 继承（tier 1 前置） | P1 |
| I6 | 数据配方 | 低成本方案 | **升级为 I17+** | P0 |
| I7 | 步骤分导向行为设计 | 创新点 | 继承（与 I22 预算协同） | P0 |
| I8 | 置信度自适应执行 | 低成本方案 × 创新点 | 继承（tier 触发） | P1 |
| I9 | ee 软避让 + 时间参数化 | 运动规划 | **吸收进 I20 预滤波** | P1 |
| I10 | 教师-学生自蒸馏 | 低成本方案 × 多模态大模型 | 继承（tier 2→1） | P0 |
| I11 | 语言条件画像/语气头 | 用户画像 × 情感语音 | **I11' 冻结** | P2 |
| I12 | 关节空间硬安全层 JSG | 关节驱动 | 继承（tier 0） | P0 |
| I13 | 残差-速度模态 + 接触头 | 多模态大模型 × 关节驱动 | 继承（辅助头） | P1 |
| I14 | R-VAD 残差声学前端 | 情感语音 | 降级为可靠性层 | P2 |
| I15 | 期限感知推理服务 | 实时推理 | 继承（I19 契约底座） | P0 |
| I16 | A-BUS 实时中间件 | 中间件 | 继承（I19 契约底座） | P0 |
| **I17+** | **五轴+碰撞/干扰 AXIS-MIX+** | **数据配比 × 抗干扰** | **升级** | P0 |
| **I18+** | **反事实仿真 CF-SIM+** | **仿真到现实 × 碰撞/干扰** | **升级** | P0 |
| **I19+** | **风险触发算力阶梯 EDGE-LADDER+** | **边缘计算 × 抗干扰** | **升级** | P0 |
| **I20** | **立体碰撞盾 STEREO-SHIELD** | **碰撞避免 × 实例分割** | **新增 ★ 安全底座** | **P0** |
| **I21** | **4 视角实例图 INSTANCE-GRAPH** | **实例分割** | **新增 ★ 感知底座** | **P0** |
| **I22** | **干扰监督器 INTERFERENCE-SUPERVISOR** | **抗干扰 × 碰撞避免** | **新增 ★ 主押注** | **P0** |

---

## 1. 创新点详细设计

### I20 STEREO-SHIELD：目标感知的全身+夹持物立体碰撞盾 ★新增（对应「碰撞避免」，治瓶颈⑮）

**动机**：F19 显示最难/高方差任务集中在接触密集与杂乱场景（Plug In Ethernet 17.7、Unlock 20.1、Open Pill Bottle 22.7、Hang the Cup 23.0、Organize Stationery 22.5）；F22 显示训练-free 的 CBF/椭球盾可把碰撞率降 50% 以上、safe success 提升 10–20pt，但现有工作多在仿真/外部深度/LiDAR 上验证。F20 给出官方已标定的头双目（60.11mm 基线、fx≈273、rectified）与 G1-D URDF；F21 给出双臂关节/EE、夹爪、lower_body 与 4 路 RGB。**不需要额外传感器，就能做米制 3D 的全身碰撞盾。** 关键是不能把目标/容器当障碍，否则插拔/开瓶/叠杯会被误杀。

**与现有方案差异**：
- I9 只护 EE；I12 只做关节限位；I20 护 **gripper/wrist/forearm/夹持物**（6 个几何体），并显式区分 target/receptacle/distractor/human。
- VLPSA/WBAG/Multi-Link 的障碍多为几何点云/外部深度；I20 用官方头双目 + 腕相机 + 标定，把“语义实例”作为障碍来源。
- 不硬性一票否决：**rerank → QP 投影 → 保守退避** 三级；QP 不可行时不执行 nominal（修正 Multi-Link 的已知弱点）。
- 训练-free、CPU 可跑；不改 VLA 权重，合规风险低。

**技术可行性**：头双目 480×640 可跑 SGBM/轻量立体匹配（10–30ms GPU，30–60ms CPU）；点云→障碍椭球/MVEE；G1-D URDF 提供 link 几何与关节链；5 个臂椭球 + 1 个夹持物椭球 + ≤10 障碍 × 8 步 chunk 的碰撞检查 <1ms CPU；腕相机用 hand-eye 补近场；标定重投影 0.18–0.21px（head）/1.31–1.62px（wrist），margin 2–5cm 可吸收噪声。

**【形式化：符号定义】**
- 关节状态 `q_t ∈ R^14`；FK `p_k(q_t)`、半径 `r_k`，k∈K={L/R gripper, wrist, forearm, attached object}。
- 实例图给障碍 `H_t = {o | label(o) ∈ {distractor, human, unknown_hazard}}`；target/receptacle 的 margin `δ_o ≤ 0`（允许接触），distractor/human `δ_o = 2–5cm`；grasped 物体进 attached 集合，不与自己碰撞。
- 障碍椭球 `(c_o, Q_o)`；屏障 `h_{ko}(q) = (p_k−c_o)^T Q_o (p_k−c_o) − (r_k + 1 + δ_o)²`（球近似可退化为距离平方）。
- chunk 安全：`safe(a) ⇔ min_{t=1..H} min_{k,o} h_{ko}(q_t(a)) ≥ 0`。
- 风险：`R_c(a) = Σ_t max(0, −min_{k,o} h_{ko}(q_t(a))) + α Σ_t max(0, −TTC_min(q_t(a)))`。
- 动作选择：
  1. `a_r = argmax_{a∈A_K} [log p(a|x) − λ_c R_c(a) − λ_s smooth(a)]`；
  2. `a_qp = argmin_a ||a−a_r||²_W s.t. safe(a)`（EE 空间小 QP；joint 空间用 FK/IK 线性化）；
  3. 若 QP infeasible：`a_safe = argmax_a min_{k,o,t} h_{ko}`（最大 margin 慢速退避/停），并发 `E_collision_risk` 给 I22。

**【算法步骤】**
1. **自车几何**：从 G1-D Dex1 URDF 取 link capsule/box；gripper 开合改变指尖几何；夹持物用 I21 mask+depth 拟合椭球/box，附着到对应腕 link。
2. **障碍提取**：I21 给 distractor/human/unknown 的 mask+3D；头双目点云拟合 MVEE/胶囊；跟踪用 I21 track ID；target/receptacle 从 H 中剔除。
3. **chunk 检查**：对 8 步关节/EE 目标做 FK（或直接 EE 插值），逐点检查屏障；记录 `h_min`、TTC、最近 link/障碍。
4. **三级动作**：rerank（若可采样）→ QP 投影（EE 优先）→ 保守退避；每级都写日志；不执行 nominal if infeasible。
5. **执行与复检**：下一个 `get_action` 重新提取障碍/自车；chunk 内用最近一次几何做 sample-and-hold；风险分数送 I22。
6. **标定/门限**：在 debug probe 上按任务校准 δ_o/λ_c；接触密集任务（插拔/开瓶/解锁）先关闭 target 附近约束，只护 distractor/human；用 false-intervention 率调门限。

**【复杂度分析】**

| 模块 | 延迟 | 频率 | 硬件 |
|---|---|---|---|
| 头双目深度 | 10–30ms GPU / 30–60ms CPU | 每 2–3 步或关键帧 | GPU/CPU |
| 障碍提取/拟合 | 5–15ms | 随深度 | CPU/GPU |
| 自车 FK + 屏障（6×10×8） | <1ms p99 | 每 chunk | CPU |
| QP（EE 6D×8 步，≤60 约束） | 0.5–2ms | 仅风险时 | CPU |
| 腕相机 mask/近场 | 10–20ms | 关键帧 | GPU/CPU |

**总守护开销（不含深度）≤5ms/chunk；含深度 ≤50ms；落在 `get_action` p99≤150ms 预算内。**

**【正确性论证】**
- 精确几何/状态/可行 QP 下，屏障约束使安全集前向不变（CBF 标准结论）；部署用估计障碍、离散 sample-and-hold，**不宣称连续时间保证**，只报告经验 safe success 与碰撞率。
- 目标排除保证 `Exec_I20 ⊇ 任务可行接触`：target/receptacle margin≤0 时不会阻止必要接触；distractor/human 才进入 H。
- 三级回退保证“最坏不执行危险 nominal”：QP infeasible → 最大 margin 退避/停；若停也不可行（极近障碍），保持当前关节并报警。
- margin δ 吸收深度/标定噪声；δ 按 debug probe 的碰撞/误杀曲线选，不做拍脑袋固定值。

**【已知风险】**
- **R67（本轮最大风险之一）**：过度保守/误杀——盾把 target 或必要接触当障碍，成功率下降。缓解：target/receptacle 排除；软 rerank 优先；只在 `R_c>τ` 时介入；接触密集任务 per-task 门限；E24 以 Δsuccess 一票否决。
- **R68**：双目深度失败（反光/无纹理/遮挡）→ 假障碍/漏障碍。缓解：置信度门控、腕相机补位、失败时只护人体+已知静态障碍、加大 margin；E24 分深度质量报告。
- 夹持物几何估计错 → 自碰/误碰；用 I21 mask + 抓取时已知尺寸先验；不确定时把夹持物当球，半径取最大边。
- QP 抖动 → 动作不平滑；加动作平滑项/速率限制；QP 只在 rerank 后仍不安全时启用。

### I21 INSTANCE-GRAPH：4 视角米制实例图 ★新增（对应「实例分割」，治瓶颈⑯）

**动机**：F19 的高方差任务（Hang the Cup sd 10.15、Remove Pinned Note 8.71、Place Photo Frames 8.34、Organize Stationery 8.24）多与目标身份/位姿/遮挡有关；F23 显示 4 视角稀疏 3D 实例分割在重杂乱下 AP@25 61.66，在线 3D 场景图可行，但 naive SAM+DINOv2 不足，需要空间/时序先验。F20/F21 给出 4 路相机、标定、hand-eye；F18 的“临时改变物品位置”要求系统能判断“同一个物体被移动”，而不是“出现了新物体”。I21 就是这层共享表示。

**与现有方案差异**：
- 不是每步跑 SAM3；**关键帧分割 + 轻量跟踪 + 蒸馏头**，把大模型成本摊到 reset/触发/每 N 步。
- 不是单视图/纯 2D；头双目做米制深度，腕相机补近场/遮挡，4 视角融合 3D 实例；用 3D IoU/质心/embedding 关联，降低 ID switch。
- 不是通用场景图；只建任务相关桌面子图，节点带 target/receptacle/distractor/human/robot 标签与状态，直接服务 I20/I22/I17/I18。
- 单模型合规：默认蒸馏进提交的 VLA（同一 checkpoint 的辅助头）；外部 SAM 仅离线标注/调试。

**技术可行性**：官方 32 数据集 33,276 eps 可抽关键帧；头双目深度 + 腕 hand-eye；Clutt3R-Seg/TRACKGRAPH/OVIP-SG 证明 4 视角+跟踪可行；蒸馏头 2 层 transformer + mask head，推理 <5ms；关键帧 80–150ms 只在 reset/触发时跑，不占每步预算。

**【形式化：符号定义】**
- 图 `G_t=(V_t,E_t)`；节点 `v=(id, M, p, Σ, e, l, s, conf)`：mask、3D 质心/协方差、embedding、语言标签、状态（static/moved/occluded/grasped/missing）、置信度。
- 边：空间关系 `on/in/near/left-of/occludes`、时序 `same-track`、语言 `refers-to`。
- 关联：`cost(v_i,v_j)=λ_p||p_i−p_j||_Σ + λ_m(1−IoU(M_i,M_j)) + λ_e(1−cos(e_i,e_j))`；Hungarian 匹配；阈值 `τ_track`。
- 语言 grounding：`s(v|l)=cos(e_v,e_l)+λ_s·prior_spatial(v,l)`；目标 `v*=argmax_v s(v|l)`，需 `conf>τ_conf`。
- 状态：`moved` if `||p_t−p_ref||>ε_p ∨ ||R_t−R_ref||>ε_R`；`missing` if 无匹配且非遮挡；`occluded` if mask 缺失但最后位置被遮挡；`human` if person 类/人体先验。
- 蒸馏损失：`L=Σ_v [Dice(M_v,M̂_v)+BCE(M_v,M̂_v)] + λ_t Σ_track ||e_t−e_{t−1}||² + λ_l InfoNCE(e_v,e_l)`。

**【算法步骤】**
1. **关键帧**：reset、I22 触发、每 N=15–30 步、视觉特征突变时；其余帧用跟踪。
2. **分割**：SAM2/SAM3/EfficientSAM 在 head_left + 双腕出 class-agnostic masks；过滤小/平面/背景；腕相机先 undistort。
3. **3D 抬升**：head stereo 深度 + 相机内外参 → 点云；腕 mask + hand-eye → 近场点云；每个 mask 拟合质心/协方差/椭球/box。
4. **多视角融合**：3D IoU/质心/embedding 关联；同一实例合并点云；拟合 MVEE；保留每个视角的可见性。
5. **跟踪**：Hungarian 关联上一帧 track；丢失 1–2 帧标 occluded，丢失 >K 帧标 missing；新实例分配 ID。
6. **语言/状态**：CLIP/DINOv2 embedding + 语言名词 + 空间先验；target/receptacle 由指令与 VLA 注意力共同确定；检测 moved/missing/grasped。
7. **蒸馏**：离线用教师 mask+track 训练 VLA 的实例头；在线同一 VLA 出 mask/embedding；教师只在离线/调试用。
8. **接入**：I20 取 distractor/human 障碍；I22 取 track diff/状态；I17 取轴标签；I18 取资产 mask。

**【复杂度分析】**

| 模块 | 延迟 | 频率 | 备注 |
|---|---|---|---|
| SAM 关键帧（4 视图） | 80–150ms GPU | reset/触发/每 15–30 步 | 可异步，在 HOLD 时完成 |
| 3D 融合/拟合 | 10–30ms | 关键帧 | CPU/GPU |
| 跟踪（mask/3D/embedding） | 10–20ms | 每步/每 2 步 | 轻量 |
| 语言 grounding | 5–10ms | 关键帧/目标变化 | CLIP/DINOv2 |
| 蒸馏实例头 | <5ms | 每步 | 同一 VLA |

**关键帧总延迟 100–180ms，但只发生在 reset/事件；稳态每步 <25ms（跟踪+头），满足 p99≤150ms。**

**【正确性论证】**
- 多视角 3D 融合降低单视图遮挡/过分割；3D IoU+质心+embedding 关联比纯 2D IoU 更稳；track ID 保持使“位移”可识别。
- 语言 grounding 用语义+空间先验，避免仅凭 CLIP 抓错同类物；conf 门控允许弃权，交给 I22/VLA 注意力。
- 蒸馏头与教师的一致性用 mask AP/ID switch 门（E25）；不达标时退回教师离线标注，不在计分推理用外部模型。
- 几何精度受深度噪声限制；报告 3D 质心误差/遮挡率，不宣称毫米级。

**【已知风险】**
- **R69**：分割/关联错误 → 目标/障碍混淆、ID switch。缓解：多视角+跟踪+语言先验；conf 门控；target 由 VLA 注意力交叉验证；E25 门。
- **R71**：单模型合规——外部分割模型是否算“第二个模型”。缓解：默认蒸馏头；外部 SAM 仅离线/调试；计分模式审计（E28）。
- 腕相机畸变/遮挡 → 近场 3D 差；只用 mask/尺寸先验，不用单目深度硬估；关键帧以头双目为主。
- 关键帧延迟 → 在 HOLD 阶段异步跑，不阻塞控制；稳态用跟踪/蒸馏头。

### I22 INTERFERENCE-SUPERVISOR：事件驱动干扰监督 ★新增（对应「抗干扰」，治瓶颈⑰；本轮主押注）

**动机**：F18 明确每任务 10 次中 2 次人为干扰（20%），示例就是“临时改变物品位置”；F19 显示高方差任务多、step/success≈1.34，恢复多走几步就伤步骤分；F24 显示 TRIP/CoRe/VLA-Corrector/DiMuRe/B2FF/SALT 在扰动/重排/人扰上可拿 +10–85pp，但多为单一扰动/仿真/外部分析器。I22 把这些触发信号统一到 I21 实例图 diff + I20 碰撞风险 + chunk 偏差，用**同一 VLA + 脚本化原语**做恢复，并用**恢复预算**保护步骤分。

**与现有方案差异**：
- 不是“失败后重试”：在执行中监测事件，先停/退，避免旧 chunk 撞人/撞错位置。
- 不是“所有干扰都重规划”：四类事件（空间阻挡/物体位移/任务状态/感知干扰）+ 执行漂移，分别用 wait/retreat、re-ground/re-approach、restore、re-grasp、truncate+replan、abort。
- 不是“安全第一”：以成功率/步骤分为门；每 episode ≤2 次干预、额外步骤 ≤20%、单次 ≤10s；人手优先 wait，物体位移优先最小恢复。
- 不是“外部 agent 决策”：I22 是程序化状态机 + 同一 VLA 的 corrective prompt/脚本原语；tier 2 只在事件升级时调用，符合单模型与延迟约束。

**技术可行性**：事件检测用 I21 track diff + I20 风险 + 视觉特征偏差（预测 vs 实际）；状态机 CPU <5ms；恢复原语是脚本/同一 VLA；debug probe 可脚本化人扰/位移；TRIP/CoRe/VLA-Corrector 的增益证明方向。

**【形式化：符号定义】**
- 事件 `e ∈ {E_spatial, E_object, E_task, E_percept, E_drift}`；置信度 `conf(e)`。
- belief `b_t`：物体 3D 位置/状态、人体位置/意图、容器状态、chunk 新鲜度。
- 干预效用：`U(s|b)=P(success|b,s) − λ_step·E[extra steps|s] − λ_risk·R_collision(s)`；`s ∈ {wait, retreat, re-ground, restore, re-grasp, re-open, truncate+replan, abort}`。
- 触发：`trigger(e)=1[conf(e)>τ_e ∧ U(s*|b)−U(wait|b)>τ_u]`；连续 2 次确认（滞回）；`E_drift` 可用 CUSUM/马氏距离。
- 预算：`N_intervene≤2`，`extra_steps≤0.2·T_nominal`，`T_recover≤10s`；超预算 → 安全停/放弃，不无限重试。
- 恢复选择：`s*=argmax_s U(s|b)`；人手事件强制 `wait/retreat` 优先；目标位移且可达 → `re-ground/re-approach`；目标不可达/遮挡 → `restore`（CoRe 式最小恢复）；容器状态 → `re-open/close`；滑落 → `re-grasp`；chunk 过期 → `truncate+replan`。
- 日志：`(e, b, s, outcome, steps, collision)` 进 I17/I18；事件分类器可用逻辑回归/GBM（<1ms），不是策略模型。

**【算法步骤】**
1. **监测**：每步取 I21 track diff（目标/容器/人）、I20 `R_c`、chunk 视觉偏差、关节跟踪误差；计算 `conf(e)`。
2. **SUSPECT**：`conf(e)>τ_e` 且持续 2 步 → 进入 HOLD：停止当前 chunk 的剩余动作（或减速），保持安全姿态；不立即重规划。
3. **DIAGNOSE**：抓关键帧，跑 I21（或跟踪）确认：目标是否 moved/missing/occluded；人是否在路径/视野；容器状态是否变；chunk 是否过期。
4. **RECOVER**：按事件选原语；`re-ground` 用更新后的目标 3D + 同一 VLA 的 corrective prompt（“目标已移到左侧，重新抓取”）；`restore` 用最小 pick-place 把目标放回可达区；`wait` 在人离开后恢复；`truncate+replan` 丢弃过期 chunk。
5. **VERIFY**：检查目标 track 是否恢复、容器状态是否正确、碰撞风险是否清零、进度是否前进；成功 → NORMAL；失败且预算未尽 → 换原语；预算尽 → ABORT/安全停。
6. **日志/学习**：记录事件/恢复/结果/步数；每周汇总到 I17 干扰轴/I18 恢复场景；用 debug probe 校准 τ_e/τ_u。

**【复杂度分析】**

| 模块 | 延迟 | 频率 | 硬件 |
|---|---|---|---|
| 事件检测（track diff+risk+偏差） | <5ms | 每步 | CPU |
| 状态机/预算 | <0.1ms | 每步 | CPU |
| 关键帧 I21 | 100–180ms | 事件时 | GPU |
| 恢复原语（wait/retreat） | 0.5–3s | 事件时 | 控制 |
| 恢复原语（re-ground/replan） | 1 次 tier 2（150–400ms）+ 执行 | 事件时 | GPU |
| restore（最小 pick-place） | 3–10s | 事件时 | 控制 |

**稳态零额外延迟；事件时一次 100–400ms 诊断 + 恢复执行；预算保证不无限循环。**

**【正确性论证】**
- 事件检测以 I21 track/3D 为依据，比纯像素差分更抗背景变化；conf 门控+滞回降低误触发。
- 恢复效用显式含步骤成本，避免“为了安全无限恢复”；预算硬约束保证步骤分上界。
- 人手事件优先 wait/retreat，避免机器人在人附近做复杂恢复；碰撞盾 I20 在恢复期间继续生效。
- 恢复成功以 track/容器状态/进度验证，不以“动作执行完”当成功；失败换原语/abort，不静默。
- 不宣称对所有干扰都恢复；只承诺在预算内选择期望效用最高的原语，并安全失败。

**【已知风险】**
- **R70（本轮最大风险）**：误触发/恢复振荡 → 成功率/步骤分下降。缓解：conf+滞回+预算；人手 wait 优先；E26 以 false-trigger 和 Δstep 一票否决。
- **R72**：仿真人扰/位移与真实差距 → 恢复策略过拟合 sim。缓解：debug probe 脚本化真实人扰；只用真实日志做最终门；sim 只做预训练/课程。
- **R73**：三端口并发/关键帧延迟 → p99 超预算；关键帧异步在 HOLD；tier 2 只在事件；E27 压测。
- 目标位移后不可达/被遮挡 → 恢复失败；abort 到安全停，保留部分步骤分；不强行抓取。
- 单模型合规：恢复原语若是独立学习策略会违规；默认脚本/同一 VLA，E28 审计。

### I17+ / I18+ / I19+ 升级（不新增条目，深化 v14）

| 条目 | 升级内容 | 与 I20/I21/I22 的关系 |
|---|---|---|
| **I17+ AXIS-MIX+** | 原五轴（位置/干扰物/背景/未见物品/人扰）+ **轴 6 碰撞/杂乱风险**（I20 离线回放 `R_c` 分箱）+ **轴 7 干扰/恢复**（I22 事件类型/恢复结果）；用 I21 实例标签替代 DINOv2/检测器代理；DRO 组 32+5B+2B | I20 提供风险标签；I21 提供实例/位移标签；I22 提供恢复轨迹/结果 |
| **I18+ CF-SIM+** | 新增 `T_hum`（SMPL 人手/人进入 workspace）、`T_move`（目标/容器位移）、`T_state`（抽屉/容器开合）、`T_collide`（干扰物靠近手臂）；用 I20 `R_c` 筛“碰撞相关”样本；用 I21 mask 做资产分割/real2sim；sim gate 保持 | 生成 I20/I22 需要的碰撞/人扰/位移场景；I21 提供资产/实例 mask |
| **I19+ EDGE-LADDER+** | tier 0 加 I20；tier 1 加 I21 蒸馏头 + I22 事件检测；tier 2 升级触发从“熵/OOD”扩展为“I22 事件/碰撞风险”；tier 3 WMA-0 验证恢复后未来；升级率仍 ≤10% | I22 提供语义触发；I20 提供安全底座；I21 提供轻量感知 |

**继承/修剪说明**：I17/I18/I19 不推倒，只在原配方上加轴/算子/触发；I9 被 I20 吸收（EE 软避让作为 rerank 的快速预滤波），不再单列主押注；I11' 继续冻结；I14 保留为可靠性层，不投入新资源；I4 保留为安全层反射，不扩展。

---

## 2. 与 U14 条目的继承与修剪对照

| U14 条目 | U15 处置 | 理由 |
|---|---|---|
| I1/I2'/I3/I5/I7/I8/I10/I12/I13 | 继承 | 执行栈骨架不变；I3/I12 作为 I20 的 tier 0 底座 |
| I4 反射 3.5 | 继承（可靠性层） | 仍保留，不扩展 |
| I6 数据配方 | **升级为 I17+** | 加碰撞/干扰轴；用 I21 标签替代代理 |
| I9 ee 软避让 | **吸收进 I20** | 作为 rerank 预滤波；不再单列主押注 |
| I11' 语气头 | **冻结** | 赛题无用户画像/语气信号；低 ROI |
| I14 R-VAD | 降级为可靠性层 | 治接触阈值，不治长尾/干扰；保留代码 |
| I15/I16 | 继承（I19 契约底座） | TTL/A-BUS 支撑 I20/I21/I22 的时序 |
| I17 AXIS-MIX | **升级为 I17+** | 加碰撞/干扰轴；DRO 组仍可控 |
| I18 CF-SIM | **升级为 I18+** | 加人扰/位移/容器/碰撞算子 |
| I19 EDGE-LADDER | **升级为 I19+** | 风险触发；tier 0/1 接入 I20/I21/I22 |
| **I20 STEREO-SHIELD** | **新增 ★ 安全底座** | 目标感知全身+夹持物盾；训练-free |
| **I21 INSTANCE-GRAPH** | **新增 ★ 感知底座** | 4 视角米制实例图；共享给 I17/I18/I20/I22 |
| **I22 INTERFERENCE-SUPERVISOR** | **新增 ★ 主押注** | 直接覆盖 20% 人扰 + 物体位移；恢复预算保护步骤分 |

**修剪原则**：本轮不再增加“更大的 VLA”“更多同分布数据”“更多情感/语气”三条低 ROI 线；把资源集中到**运行时五轴兑现**。I20/I21/I22 都不改变 VLA 主干，属于“同一模型 + 几何/脚本/轻量头”的合规增强。

---

## 3. 部署拓扑与延迟预算（v15）

```
训练侧（离线，1–2×A6000/4090）：
  官方数据 + 辅助 Dex1 → I17+ 轴标注/适配/DRO → 训练 tier 1/tier 2
  官方场景 → I18+ real2sim/反事实（人扰/位移/碰撞）→ sim gate → 合成数据回 I17+
  I21 教师：官方关键帧 + SAM + 4 视角 3D → 蒸馏实例头
  I22 日志：debug probe/真机事件 → I17+ 干扰轴 / I18+ 恢复场景

推理侧（在线，N=3 端口示例）：
  port 8765..8765+N-1 → A-BUS（I16）
    ├─ tier 0：I12 JSG（≤0.1ms）+ I20（≤1ms CPU，深度另计）+ I3（<1ms）
    ├─ tier 1：0.3–0.5B 快策略（10–30Hz chunk）+ I21 蒸馏头（<5ms）+ I22 事件检测（<5ms）
    ├─ tier 2：3–7B VLA（1–2Hz；I22 事件/高不确定时升级；continuous batching）
    ├─ tier 3：WMA-0/value verifier（异步，advisory；可验证恢复后未来）
    └─ 调度：优先级=deadline+碰撞风险+干扰事件+不确定性；升级率≤10%；心跳悬停
```

**延迟预算**：tier 1 ≤30ms/chunk；tier 2 ≤400ms/chunk；tier 3 不进入控制环；`get_action` p99 ≤150ms；I20 不含深度 ≤5ms；I21 关键帧 100–180ms 只在 reset/HOLD/每 15–30 步；I22 稳态 <5ms；新增指标：误触发 ≤5%、恢复额外步骤 ≤20%、过期块执行=0、三端口串扰=0。

**三端口注意事项**：I21 关键帧/深度可异步，但每端口必须独立状态（track ID、恢复预算、事件历史）；I20 是 CPU 轻量，可每端口独立；tier 2 共享 GPU 时用 continuous batching，I22 事件优先于普通高熵；A-BUS 每端口命名空间隔离。

---

## 4. 实验设计 E-U15（预注册，继承 E-U14 全部门并新增）

| 门 | 指标 | 阈值 | 基线/消融 |
|---|---|---|---|
| E1'–E23 | 继承 U14（回放/延迟/冻结/干扰/增蒸/步骤分/安全/端口/量化/JSG/R-VAD/TTL/A-BUS/轴配比/sim gate/边缘阶梯/辅助负迁移/单模型回退） | 继承 | — |
| **E24** | **I20 碰撞盾**：非目标障碍/人体的碰撞率、safe success、任务成功率、误干预率、延迟 p99；消融：无盾/仅 EE/全臂/+夹持物/+实例排除/+跟踪 | **碰撞率 ↓≥50% 相对；safe success ↑≥5pt；任务成功率不降 >1pt；误干预 ≤10%；盾 p99 ≤5ms CPU（不含深度）** | 官方回放 + 2–3 个 debug 任务 ×20–50 次 |
| **E25** | **I21 实例图**：target grounding 准确率、moved/missing 检测 AUC、track ID switch 率、3D 质心误差、关键帧/蒸馏头延迟；消融：单视图/无跟踪/无语言先验/教师 vs 蒸馏 | **grounding ≥90%；moved AUC ≥0.90；ID switch ≤5%；关键帧 ≤180ms；蒸馏头 <5ms；标称成功率不降** | 官方关键帧标注 + sim |
| **E26** | **I22 干扰监督**：事件 precision/recall、恢复成功率、额外步骤、误触发/episode、碰撞率；消融：无监督/wait-only/replan-only/full | **恢复成功率 +10pt；precision ≥80%、recall ≥70%；误触发 ≤5%；额外步骤 ≤20%** | debug 人扰/位移协议（目标位移 10–30cm、人手 2–5s、容器开合） |
| **E27** | **G-CARE 联合**：三端口并发 1h；平均 success/step score vs v14；p99；升级率；端口串扰；过期块 | **平均 success +3pt；step score 不降；p99 ≤150ms；升级率 ≤10%；串扰=0** | v14 基线 + I20/I21/I22 逐项加入 |
| **E28** | **单模型合规审计**：计分推理是否只调用提交的 policy + 几何/脚本；外部 SAM/第二策略是否只在离线/调试；日志/版本 | **计分模式零外部策略；审计通过** | 代码/日志审计 |
| **E29** | **数据反馈**：I17+（加碰撞/干扰轴）vs I17；worst-group success、平均 success、debug Spearman | **worst-group +2pt；平均不降；Spearman ≥0.6** | 官方-only / +轴 / +I21 标签 |
| **E30** | **人扰轴专项**：每代表任务 20 次脚本化人扰；success、恢复时间、碰撞、额外步骤、步骤分 | **success +10pt；碰撞 ↓50%；恢复 ≤10s；额外步骤 ≤20%** | 无 I22 / I22 / I22+I20 |

**统计**：每个 debug 条件 ≥20 次；成功率用 Wilson 95% CI；恢复/误触发用配对 bootstrap；多任务报告 worst-group 与平均，不只报均值。所有门预注册，避免对 teaser 榜单过拟合。

---

## 5. 风险登记（接 U14 R48–R66）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R48–R66 | 继承 U14（规则未知/动力学/量化/镜像/榜单先验/串扰/犯规/R-VAD/TTL/A-BUS/sim-real gap/轴代理/辅助数据/阶梯抖动/单模型/人扰覆盖） | — | 继承 |
| **R67 过度保守/误杀** | I20 把 target/必要接触当障碍，成功率下降；接触密集任务最危险 | **高** | target/receptacle 排除；软 rerank；风险阈值；per-task 门限；E24 Δsuccess 一票否决 |
| **R68 双目深度/标定失败** | 假障碍/漏障碍，盾误判 | 中高 | 置信度门控；腕相机补位；失败只护人体+已知静态；margin；E24 分深度质量 |
| **R69 实例分割/关联错误** | 目标/障碍混淆、ID switch、恢复抓错 | 中高 | 多视角+跟踪+语言先验；conf 门控；VLA 注意力交叉验证；E25 门 |
| **R70 误触发/恢复振荡** | I22 频繁干预，步骤分/成功率下降 | **高** | conf+滞回+预算；人手 wait 优先；最小恢复；E26 false-trigger/Δstep 门 |
| **R71 单模型合规** | 外部分割/第二策略被判违规 | 中 | 默认蒸馏头+几何/脚本；外部仅离线/调试；E28 审计 |
| **R72 仿真人扰/位移失真** | 恢复策略过拟合 sim，真机无效 | 中高 | debug probe 真实脚本；真实日志最终门；sim 只预训练/课程；E26/E30 |
| **R73 三端口/关键帧延迟** | p99 超预算，端口串扰 | 中 | 关键帧异步；tier 2 仅事件；每端口独立状态；E27 压测 |
| R74 官方计分未知 | 碰撞不直接扣分，I20 收益被高估 | 中 | 以 success/step score 为主门；碰撞率辅助；E24/E27 |

---

## 6. 90 天路线（继承 U14，插入 G-CARE 里程碑）

- **W1–2 标定/自车/数据**：验证 head stereo 深度与 wrist hand-eye；导入 G1-D Dex1 URDF；跑官方回放；建立 debug 人扰/位移协议；I21 教师 pipeline v0（SAM+4 视角 3D）。
- **W3–4 I20 v0**：自车 6 几何 + 障碍椭球 + rerank/QP/退避；target/receptacle 排除；2–3 个接触密集/杂乱任务 debug；E24 v0；确定 per-task margin。
- **W5–6 I21 v0**：关键帧分割+3D 融合+跟踪+语言 grounding；moved/missing 检测；E25 v0；开始蒸馏头。
- **W7–8 I22 v0**：事件检测+状态机+wait/retreat/re-ground/truncate；脚本化人扰/位移；E26/E30 v0；与 I20 联调。
- **W9–10 蒸馏/合规/三端口**：I21 蒸馏头替换教师；E28 审计；I19+ 风险触发；E27 三端口压测；延迟调优。
- **W11–12 数据反馈/联合调优**：I17+ 加碰撞/干扰轴；I18+ 加人扰/位移/容器算子；E29；I20/I21/I22 联合阈值调优。
- **W13 首次打榜（保守配置）**：I20 只护 distractor/human + 软 rerank；I22 开 wait/re-ground/truncate，关 restore；外部模型仅离线；I17/I18/I19 沿用 v14；单模型回退。
- **W14+ 迭代**：按 debug/榜单逐步开 restore/re-grasp、调 τ_e/τ_u/δ；每周复盘误触发/额外步骤；不追 teaser 过拟合。

---

## 7. 本轮最值得押注

**I22 INTERFERENCE-SUPERVISOR + I21 INSTANCE-GRAPH（I20 作为安全底座）**——理由：F18 明确人为干扰占每任务 10 次中的 2 次，且示例就是“临时改变物品位置”；I22 直接覆盖这 20% 的评测切片，并用 I21 的 track/3D 把“物体被移动/人手进入/容器状态变化”从模糊失败变成可诊断事件；I21 同时是 I20 的障碍语义来源和 I17/I18 的标签来源，一份感知底座三处复用；I20 训练-free、CPU 可跑，是不拖累成功率的低成本安全底座。**I17/I18/I19 不推倒，只加碰撞/干扰轴与风险触发，把 v14 的离线优势兑现到在线五轴。**

**本轮最大风险：R70/R67——误触发或过度保守会把“安全”做成“安全但失败/步骤分被吃光”；必须以 debug probe 的 Δsuccess、step score、false-trigger 率作为一票否决，碰撞率只做辅助指标；不达标就把 I20 降为“只护人体+已知静态障碍”、I22 降为“wait/truncate only”。**

---

## 8. 来源索引（检索日 2026-12-13）

**官方/赛事**
- 规则中文：`https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`
- 规则英文：`https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`
- 提交模板：`https://github.com/unitreerobotics/unibot_submission`
- 排行榜：`https://unibot.unitree.com/leaderboard.html`（Coming Soon）；teaser JSON：`https://r.jina.ai/https://unibot.unitree.com/leaderboard_data.json`
- 任务集：`https://unibot.unitree.com/challenges.html`；主页：`https://unibot.unitree.com/`
- 仿真/标定：`https://github.com/unitreerobotics/unitree_sim_isaaclab`；`calib/uniclib_calibration_g1_d.json`；`doc/camera_calibration.md`；`tasks/common_config/g1d_camera_configs.py`
- 资产：`https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds`
- 世界模型/基座：`https://github.com/unitreerobotics/unifolm-world-model-action`；`https://github.com/unitreerobotics/unifolm-wla`；`https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base`

**文献（arXiv）**
- 碰撞/安全：VLPSA 2609.22462；Multi-Link 2609.40007；WBAG 2610.01083；Attention-Guided Safety Filter 2606.09749；PRESAGE 2612.14886；CoRGI 2612.06850；MOSAIC 2611.15937；Intervention-Robust VLA 2611.28289；VLSA 2512.11891；Neuro-Symbolic Safety Guidance 2607.01378。
- 实例/对象图：Clutt3R-Seg 2602.11660；TRACKGRAPH 2609.31005；OVIP-SG 2608.17633；PhysGraph 2606.08655；VLMs Can Describe But Not Measure 2609.28184；SOCR 2601.21416；STORM 2601.20381；Foundation and Small Models Coordination 2603.07875；MaskHarness-WAM 2609.19974；KeyGen 2609.28818；VidAct 2609.36870。
- 抗干扰/恢复：TRIP 2611.27182v3；CoRe 2608.14822；VLA-Corrector 2607.01804；stage-aware VLA-Corrector 2609.06508；DiMuRe 2611.04226；B2FF 2606.09258；SALT 2610.07946；SocialVLA 2610.02360；RePO-VLA 2605.09410；FLARE 2608.26645；ProbeAct 2606.09740；Verify, Act, Distill 2610.14885。
<!-- ARTIFACT:END -->



<!-- IDEA:START -->
# 想法区 · U15（灵感词：碰撞避免 / 实例分割 / 抗干扰）

> 新灵感循环，血脉上接 U14（AXIS-MIX + CF-SIM + EDGE-LADDER，PROGRESS-UNIBOT v14）。U14 把主押注放在「数据侧泛化 + 仿真侧反事实 + 推理侧算力分层」，解决的是“训练什么、怎么生成、在哪算”；但榜单与规则同时指向一个尚未被正面处理的缺口：**评测是在真实桌面上、带五类泛化、带人为干扰的在线执行**。top-8 平均成功率只有 20.5%–29.7%，最难任务 17.7%–23.0%，高方差任务样本 sd 8–10；而规则明确每个任务 10 次运行中有 5 类泛化、每类 2 次，其中“人为干扰泛化”的例子就是“临时改变物品位置”。这意味着：**即使模型在静态分布上更强，若不能在执行中处理碰撞风险、遮挡/实例混淆、目标被移动与人手侵入，成功率仍会在 20% 的评测切片上直接漏掉。** 本轮不推倒 I17/I18/I19，而是在它们之上补一层运行时“感知-行动守护”，并把守护产生的日志反哺数据/仿真/算力三条线。三个灵感词恰好对应三条互锁的运行时线：
> - 「碰撞避免」：不是给机器人套一层“什么都别碰”的硬壳，而是先用实例图区分**任务目标/容器**与**任务无关障碍/人体**，只对后者设防；目标/容器保持可接触，避免把接触密集任务（Plug In Ethernet、Unlock、Open Pill Bottle）误杀。
> - 「实例分割」：不是再部署一个分割大模型，而是把 4 路相机变成一张**带持久 ID、米制 3D 位置、状态与语言标签的桌面实例图**；它既让 VLA 在目标被移动/遮挡后还能“认出还是那个杯子”，也为碰撞盾提供“谁是障碍”的语义。
> - 「抗干扰」：不是失败后盲目重试，而是**事件驱动**：人手进入、目标被移动、容器状态改变、动作块过期 → 先停/退，再重感知/重规划/最小恢复；恢复有预算，不能为了安全把步骤分耗尽。
>
> 三线汇合成 **G-CARE（Guarded Collision-Aware Robust Execution）**：I20 STEREO-SHIELD（立体碰撞盾）+ I21 INSTANCE-GRAPH（实例图）+ I22 INTERFERENCE-SUPERVISOR（干扰监督器）。I21 是共享感知底座，I20 是安全底座，I22 是主押注；I17/I18/I19 升级为“带碰撞/干扰轴的数据与仿真 + 风险触发算力阶梯”。本轮纪律：**安全不是目标，安全成功才是目标；碰撞率不是唯一指标，成功率与步骤分不能因守护而下降。**

---

## 0. 事实底座（F1–F17 继承 U14；F18–F26 本轮新增，检索于 2026-12-13）

**F1–F17 继承 U14**（检索 2026-12-12/13）：32 任务 / 33,276 eps / ≈169h / 30fps；4 路 RGB 480×640；joint/ee 互斥、chunk 内开环；N 端口独立跑集；每步延迟记录；LeRobot v3.0；官方 sim/WMA-0/WLA-1.0 可用；榜单 top-8 与逐任务统计；数据量与成功率基本无关。

| ID | 本轮新增/复核事实 | 来源（检索日 2026-12-13） | 含义 |
|---|---|---|---|
| F18 | 规则原文：仅设多任务通才赛道；**“所有任务须基于同一模型完成，不得混合使用多个模型一起进行测试”**；每任务 10 次运行，5 类泛化各 2 次（位置/干扰物/桌面背景/未见物品/人为干扰）；每次最长 180s；按平均成功率→平均步骤分→提交日期排序；人为干扰示例为**“临时改变物品位置”** | `https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`（中文）；`https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`（英文）；`https://github.com/unitreerobotics/unibot_submission` | 人为干扰占每任务 20% 运行；物体位移是官方明示干扰形式；单模型合规是硬约束 |
| F19 | 榜单仍 “Coming Soon”；teaser JSON 的 top-8：MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit-v1.5 25.9/34.4、DM0 23.5/31.7、PI-0.5 22.8/30.6、GigaBrain-0 22.6/29.5、GR00T N1.5 20.5/28.1；oracle 逐任务最优均值 33.96%；任务间样本 sd 均值 5.98（总体 sd 5.60）；step/success≈1.34；最难 Plug In Ethernet 17.7、Unlock 20.1、Spell robot 21.8、Organize Stationery 22.5、Open Pill Bottle 22.7、Hang the Cup 23.0；高方差 Hang the Cup sd 10.15、Remove Pinned Note 8.71、Place Photo Frames 8.34、Organize Stationery 8.24、Plug Charger 8.06、Stack Bowls 8.10；与总榜相关最高 Zip Up +0.842、Color Arrangement +0.809、Organize Bookshelf +0.802、Plug Charger +0.800；最低/负 Disconnect Ethernet −0.129、Pick Out Battery −0.027、Clear Plates +0.095 | `https://r.jina.ai/https://unibot.unitree.com/leaderboard_data.json`（2026-12-13 抓取）；`https://unibot.unitree.com/leaderboard.html`；`https://unibot.unitree.com/runs.html` | 弱先验：榜首 <30%，长尾与高方差并存；正式榜单未出，不能对 teaser 过拟合 |
| F20 | 官方 sim 标定：head stereo 基线 **60.11mm**（tvec 60.107653, −0.038699, −0.355085 mm）；head_left fx 273.342 / fy 273.314 / cx 284.794 / cy 246.898；head_right fx 270.760 / fy 270.761 / cx 321.152 / cy 242.169；wrist 相机 fx≈426.83/418.43，k1≈−0.397/−0.382；hand-eye left/right RMS 1.31/1.62px、平移 RMS 2.36/2.32mm；URDF `g1_d.urdf`，Dex1 资产 `g1_d_with_dex1_1.urdf`；4 路相机与真机同几何 | `https://github.com/unitreerobotics/unitree_sim_isaaclab`；`calib/uniclib_calibration_g1_d.json`；`doc/camera_calibration.md`；`tasks/common_config/g1d_camera_configs.py` | 头双目可做米制深度；腕相机可做近场实例/遮挡；标定与 URDF 是 I20/I21 的物理底座 |
| F21 | 提交 API：obs 4 路 RGB 480×640（`cam_left_high/right_high/left_wrist/right_wrist`）+ 双臂 7 维关节 + 双臂 6 维 EE pose + 夹爪 + lower_body 15 维 + language；action `pivot[7]` + 双臂 7 维关节或双臂 6 维 EE + 夹爪；`action_chunk_size` 示例 8（≥1 可配）；`obs_delta_indices` 决定发送哪些观测；N 个连续端口从 8765 起，官方另行公布 N；评测记录每步延迟/稳定性/动作规律性 | `https://github.com/unitreerobotics/unibot_submission`（README §1–§6） | chunk 开环意味着“块内碰撞/过期”必须由运行时守护处理；4 路 RGB 是 I21 的全部输入；延迟预算需给守护留余量 |
| F22 | 碰撞避免文献：VLPSA 用 Poisson-CBF 全身+夹持物，碰撞避免 23.1%→91.2%（SafeLIBERO，π0.5）；Multi-Link 用 5 椭球覆盖 gripper/wrist/forearm，碰撞 65.62%→27.27%，safe-success 29.35%→50.43%，CPU 2.2ms p99；WBAG 全身+附着几何，scene safety 97.38%、safe success 59.38%；Attention-Guided Safety Filter 用 VLA 注意力定位目标、其余为障碍；PRESAGE 预测重路由；CoRGI 碰撞感知 VLA 重规划；MOSAIC 杂乱场景 +5.1%、视觉扰动 +9.7% | arXiv:2609.22462、2609.40007、2610.01083、2606.09749、2612.14886、2612.06850、2611.15937 | 训练-free 几何盾可行且低延迟；但多数工作未利用官方头双目+腕相机，也未处理“目标/容器不能被当障碍”的语义区分 |
| F23 | 实例分割/对象图文献：Clutt3R-Seg 稀疏 4 视角 3D 实例分割，最难杂乱 AP@25 61.66（>2.2× 基线）；TRACKGRAPH 在线开放词表 3D 场景图（图像空间跟踪）；OVIP-SG 实例保持场景图；PhysGraph 物理感知 3D 场景图；VLMs Can Describe But Not Measure 指出 VLM 语义强、几何弱，需分割+深度；SOCR/STORM 指出 naive SAM+DINOv2 分割不足，需任务相关/空间先验；Foundation and Small Models Coordination 用 SAM3+DepthAnything3 做视觉规范化；MaskHarness-WAM 用实例 grounding 做长程 harness | arXiv:2602.11660、2609.31005、2608.17633、2606.08655、2609.28184、2601.21416、2601.20381、2603.07875、2609.19974 | 4 视角+米制深度+跟踪是可行路线；但不能每步跑大分割模型，需关键帧+跟踪+蒸馏头 |
| F24 | 抗干扰/恢复文献：TRIP 事件驱动 harness，人在场干扰下 safety 61.3%→81.3%，success 38.7% vs 31.0%；CoRe 推理时反事实重对齐，真实场景重排 +75–85pp；VLA-Corrector 视觉动力学监测+截断过期 chunk，扰动恢复 40.0%→68.3%（+28.3）；stage-aware VLA-Corrector 用可观测历史 verifier + 阶段化 prompt，target-object shift 78.3%→86.2%/83.7%；DiMuRe 诊断引导多级恢复，58.68%→77.65%/81.90%；B2FF 预想象里程碑恢复 56.3%→74.0%；SALT 用 leftover trajectory 做测试时适应，LIBERO-10 43.9%→53.2%（SmolVLA）/58.7%→66.0%（GR00T N1.7）；SocialVLA 用人的反应做 VLA 中断，G1 真机；RePO-VLA/FLARE 做恢复策略/重置技能 | arXiv:2611.27182v3、2608.14822、2607.01804、2609.06508、2611.04226、2606.09258、2610.07946、2610.02360、2605.09410、2608.26645 | 干扰恢复有强证据，但多为单一扰动/仿真/外部分析器；官方五轴+步骤分需要统一事件监督与恢复预算 |
| F25 | 官方 sim 资产：Isaac Sim 6.2 / Isaac Lab 3.0；G1-D Dex1/Dex3；与真机同 DDS（domain 1）；home/supermarket/factory；数据采集/回放/生成/RSI；`UnifoLM-WMA-0`（world-model-action，开放权重）；`UnifoLM-WLA-1.0`（6B，Apache-2.0，≈2,500h，64 任务，24GB 可微调）；资产从 HuggingFace `unitree_sim_isaaclab_usds` 下载 | `https://github.com/unitreerobotics/unitree_sim_isaaclab`；`https://github.com/unitreerobotics/unifolm-world-model-action`；`https://github.com/unitreerobotics/unifolm-wla`；`https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base` | I18 可生成人扰/位移/碰撞场景；I20 可直接用 G1-D URDF/标定；I22 可用 WMA-0 做恢复结果验证 |
| F26 | 信息缺口：官方未公开逐轴榜单、碰撞惩罚、步骤分细则；规则页在 2.2 处截断；任务介绍 wiki 为表格并触发 CAPTCHA；官方未给“人扰”标准协议；teaser JSON 非正式榜单 | 同上；`https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg`（抓取失败） | 不能假设“碰撞直接扣分”；必须以 safe success/成功率/步骤分自建门；人扰协议需自建 |

**本轮被重新照亮的旧事实**：
- F18 的“人为干扰 2/10”把抗干扰从“加分项”变成**直接覆盖 20% 评测切片的必答题**；F18 的“临时改变物品位置”直接把 I21 的“目标位移检测+重定位”与 I22 的“重规划/最小恢复”绑定。
- F20 的“头双目 60mm 基线 + 已标定”把 I20 从“需要额外深度传感器”变成**纯软件可落地**；F20 的“腕相机+hand-eye”让 I21 能在遮挡/近场补位。
- F21 的“chunk 开环”解释了为什么块内扰动会放大：VLA 在下一次 `get_action` 前看不到执行偏差，必须以 I22 的事件触发截断/重规划。
- F22/F23/F24 的共同信号：**安全/分割/恢复都已有强组件，缺的是“在官方 4 路 RGB + 单模型 + 步骤分约束下的统一运行时”**。

---

## 1. 复盘与瓶颈（U15 追加 ⑮⑯⑰）

| 瓶颈 | 机制 | 对应灵感词 |
|---|---|---|
| ⑮ 碰撞/接触风险 | 桌面杂乱、双臂+夹持物扫掠体积大；接触密集任务（插拔、开瓶、解锁）需要接近目标，不能把所有物体都当障碍；官方未公开碰撞惩罚，过度保守会直接损失成功率 | 碰撞避免 × 实例分割 |
| ⑯ 实例/遮挡/ grounding | 4 路 RGB 无显式深度；目标被遮挡、同类干扰物、未见物品替换时，VLA 容易抓错/放错；高方差任务（Hang the Cup、Place Photo Frames、Organize Stationery）需要持续的目标身份与 3D 位置 | 实例分割 |
| ⑰ 人扰/物体位移 | 每任务 2/10 次人为干扰；目标被移动后旧 action chunk 失效；人手进入 workspace 需要停/退/等待；恢复若不计预算会拉长步骤、拉低步骤分 | 抗干扰 × 碰撞避免 |

**U14 复盘**：I17/I18/I19 解决“训练什么/怎么生成/在哪算”，但没有正面处理“执行中被扰动怎么办”。本轮把 U14 的三条线保留为**训练与服务底座**，新增一层**运行时 G-CARE**；G-CARE 的日志又反哺 I17 的干扰轴、I18 的人扰/位移场景、I19 的风险触发升级。这样不是推倒重来，而是把 v14 的“离线优势”兑现到“在线五轴”。

**为什么不是“再加一个更大的 VLA”**：F19 显示 top-8 已经 0.5B–7B，最佳单模型 29.7%，oracle 33.96%；瓶颈不是平均能力，而是长尾/高方差/扰动。F22–F24 显示训练-free 的几何盾、分割图、事件恢复能在不重训大模型的情况下拿到显著增益；这比再堆一个 6B 模型更符合“单模型 + 三端口 + 180s”的约束。

---

## 2. 三个灵感词的映射

### 2.1 「碰撞避免」→ I20 STEREO-SHIELD：目标感知的全身+夹持物盾

**直觉**：碰撞避免在桌面操作里不是“离所有东西越远越好”。插网线必须靠近插座，开瓶必须夹住瓶盖，叠杯子必须让杯口接触；如果把目标/容器也当障碍，盾会把任务本身屏蔽。正确做法是：**用 I21 把物体分成 target / receptacle / distractor / human / robot**，只对 distractor/human 设 keep-out，target/receptacle 允许接近（甚至给负 margin）；对机器人自身用 URDF 全臂胶囊 + 夹持物椭球，而不是只护 EE。

**与现有方案差异**：
- I9 只做 EE 软避让；I12 只做关节限位/硬安全；I20 把保护范围扩到**前臂/腕/夹持物**，并把“障碍”从几何点云升级为**语义实例**。
- VLPSA/WBAG/Multi-Link 多在仿真或外部深度/LiDAR 上验证；I20 直接用官方**已标定头双目**（60mm 基线）+ 腕相机 + G1-D URDF，不需要额外传感器。
- 不是硬 CBF 一票否决；采用**先 rerank、再 QP 投影、最后保守退避**的三级策略，避免 QP 不可行时执行 nominal（Multi-Link 的已知弱点）。

**技术可行性**：头双目 480×640 可跑 SGBM/轻量立体匹配（10–30ms GPU，30–60ms CPU）；5 个臂椭球 + 1 个夹持物椭球 + ≤10 个障碍，8 步 chunk 的碰撞检查 <1ms CPU；G1-D URDF/标定已开源；不需要训练。目标排除依赖 I21 的实例标签；I21 不可用时退化为“只护人体+已知静态障碍”，仍可用。

### 2.2 「实例分割」→ I21 INSTANCE-GRAPH：4 视角米制实例图

**直觉**：VLA 的视觉编码器很强，但它输出的是 token，不是“桌面上有哪几个物体、每个在哪里、哪个被移动了”。实例图补的正是这层**对象级、带 ID、带 3D、带状态**的表示：目标被移动后，图里同一个 track ID 的 3D 位置变了，I22 才能判断“是目标位移，不是遮挡/消失”；碰撞盾也才能知道“这个杯子是目标，不能挡；旁边那个瓶子是干扰物，要挡”。

**与现有方案差异**：
- 不是每步跑 SAM3/大分割模型；采用**关键帧分割 + 轻量跟踪 + 离线蒸馏头**。关键帧在 reset、I22 触发、每 N 步/大视觉变化时跑；平时用跟踪和蒸馏头。
- 不是单视图 mask；用 head stereo 做米制深度、wrist 做近场/遮挡补位，4 视角融合成 3D 实例；用 3D IoU/质心/embedding 关联，减少 ID switch。
- 不是通用场景图；只建**任务相关桌面子图**（target/receptacle/distractor/human/robot），节点带语言标签与 affordance，直接服务 I20/I22/I17/I18。
- 单模型合规：默认把实例头**蒸馏进提交的 VLA**（同一 checkpoint 的辅助头）；外部 SAM 只做离线标注/调试，不进计分推理。

**技术可行性**：Clutt3R-Seg 证明 4 视角稀疏 3D 实例分割在重杂乱下 AP@25 61.66；TRACKGRAPH 证明图像空间跟踪可在线维护 3D 场景图；官方数据 33,276 eps 可抽关键帧做蒸馏；腕相机有 hand-eye 标定（RMS 1.3–1.6px），近场 3D 可用；蒸馏头 2 层 transformer + mask head，推理 <5ms。

### 2.3 「抗干扰」→ I22 INTERFERENCE-SUPERVISOR：事件驱动恢复，而不是失败重试

**直觉**：人在旁边把杯子挪走时，VLA 的下一个 chunk 还在按旧位置执行；等它发现失败再重试，已经浪费了时间/步骤，甚至撞到人。正确的做法是**在执行中监测事件**：实例图里目标 3D 位置突变、人的 mask 进入 workspace、容器状态变了、动作块预测与观测偏差变大 → 立即停/退，重感知，判断“目标还在不在/人手是否挡路/容器是否关上”，再选择等待、重定位、重抓、最小恢复或放弃。恢复必须有预算：每 episode ≤2 次、额外步骤 ≤20%，否则步骤分被吃光。

**与现有方案差异**：
- TRIP 用 agent 写 tripwire + 外部 VLM；CoRe 用反事实想象 + 物理恢复；VLA-Corrector 用视觉动力学监测；DiMuRe 用诊断+多级恢复。I22 把它们的**触发信号统一到实例图 diff + 碰撞风险 + chunk 偏差**，恢复动作优先用**同一个 VLA + 脚本化原语**，不引入第二个策略模型。
- 不是“遇到干扰就重规划”：先区分四类事件（空间阻挡/物体位移/任务状态/感知干扰），不同事件用不同恢复原语；人手优先 wait/retreat，物体位移优先 re-ground/re-approach，容器状态优先 restore，执行漂移优先 truncate+replan。
- 不是“安全第一”：以**成功率/步骤分**为门，恢复预算与最小恢复（CoRe 的 probe 思想）保护步骤分；碰撞盾只在风险与任务失败相关时介入。

**技术可行性**：事件检测用 I21 track diff + I20 risk + 轻量视觉偏差（预测特征 vs 实际特征的余弦/马氏距离）；状态机是程序，CPU <5ms；恢复原语是脚本/同一 VLA 的 corrective prompt；tier 2 大模型只在事件升级时调用，符合 I19 的 ≤10% 升级率。TRIP/CoRe/VLA-Corrector 的增益证明方向可行；官方 debug probe 可做真机锚点。

### 2.4 与 I17/I18/I19 的咬合

- **I17+**：新增“碰撞/杂乱风险”轴（I20 离线回放的风险分数）与“干扰/恢复”轴（I22 日志的事件类型/恢复结果）；用 I21 的实例标签替代 DINOv2/检测器代理，轴标注更准；DRO 组从 32+5B 扩到 32+5B+2B，仍可控。
- **I18+**：新增反事实算子 `T_hum`（SMPL 人手/人进入 workspace）、`T_move`（目标/容器位移）、`T_state`（抽屉/容器开合）、`T_collide`（干扰物靠近手臂）；用 I20 风险分数筛选“碰撞相关”样本；用 I21 mask 做资产分割/real2sim。
- **I19+**：tier 0 加入 I20（CPU，≤1ms）；tier 1 加入 I21 蒸馏头 + I22 事件检测；tier 2 的升级触发从“熵/OOD”扩展为“I22 事件/碰撞风险”；tier 3 WMA-0 可验证恢复后的未来。这样 I19 的算力分配有了**语义触发**，不再只是不确定性阈值。

---

## 3. 形式化草图（U15 三个核心新概念）

### 3.1 目标感知碰撞盾（I20）

- 关节/EE 状态 q_t；FK 得第 k 个受护几何（gripper/wrist/forearm/夹持物）的位置 p_k(q_t)、半径 r_k。
- 实例图给障碍集合 `H_t = {o ∈ O_t | label(o) ∈ {distractor, human, unknown_hazard}}`；target/receptacle 不进 H（或 margin 为负/零）；grasped 物体进“自车”集合，不与自己碰撞。
- 障碍用椭球 (c_o, Q_o) 或胶囊；屏障 `h_{ko}(q) = ||p_k(q) − c_o||² − (r_k + r_o + δ)²`（椭球用二次型）。
- chunk 安全：`min_{t=1..H} min_{k,o} h_{ko}(q_t(a)) ≥ 0`。
- 三级动作选择：
  1. **Rerank**：若 VLA 可采样 K 个 chunk 或可小幅扰动，选 `score(a)=log p(a|x) − λ_c Σ_t max(0,−h_min(a,t)) − λ_s smooth(a)`；
  2. **QP 投影**：`a* = argmin ||a−a_nom||²_W s.t. h(q_t(a)) ≥ 0`；EE 空间小 QP，joint 空间用 FK/IK；
  3. **保守退避**：QP 不可行 → 最大 margin 的慢速退避/停，并给 I22 发风险事件；不执行 nominal。
- 风险分数 `R_c = max(0, −min h) + α·max(0, −min TTC)`；用于 I22 触发与 I17 轴标签。
- 正确性：精确模型/状态/可行 QP 下 CBF 前向不变；部署用估计障碍与 sample-and-hold，只报告**经验 safe success**，不宣称连续时间保证；margin δ 吸收深度噪声。

### 3.2 4 视角米制实例图（I21）

- 图 `G_t=(V_t,E_t)`；节点 `v=(id, M, p, Σ, e, l, state, conf)`：mask、3D 质心/协方差、embedding、语言标签、状态（static/moved/occluded/grasped/missing）、置信度。
- 边：空间关系（on/in/near/left-of/occludes）、时序对应、语言指代。
- 关键帧：SAM2/SAM3/EfficientSAM 出 class-agnostic masks；head stereo 出深度，wrist 用 hand-eye 补近场；mask→3D 点云→椭球/box；多视角用 3D IoU/质心/embedding 融合；跟踪用 Hungarian（3D 距离+mask IoU+embedding）。
- 语言 grounding：`s(v|l)=cos(e_v,e_l)+λ_s·prior_spatial(v,l)`；目标取 top-1 且 conf 过阈值；VLA 注意力可作为 target 先验（F22 attention-guided）。
- 状态检测：`moved` if `||p_t−p_ref||>ε_p` or `||R_t−R_ref||>ε_R`；`missing` if 无匹配且不在遮挡；`occluded` if mask 缺失但最后位置被遮挡；`human` 由 person 类/人体先验。
- 蒸馏头：VLA 视觉 token → 16 query → mask/embedding；损失 `L = L_mask(Dice+BCE)+λ_t L_track+λ_l L_lang-contrast`；教师为离线 SAM+3D 融合；推理时同一 VLA 出实例，避免第二模型。
- 复杂度：关键帧 80–150ms（GPU），跟踪 10–20ms，蒸馏头 <5ms；关键帧只在 reset/触发/每 N 步跑。

### 3.3 事件驱动干扰监督（I22）

- 事件 `e ∈ {E_spatial, E_object, E_task, E_percept, E_drift}`：人手/人体进入路径；目标/容器 3D 位移/缺失；抽屉/容器开合；人在视野内但不挡路；chunk 预测-实际视觉偏差/关节跟踪误差。
- 状态机：`NORMAL → SUSPECT → HOLD → DIAGNOSE → RECOVER → VERIFY → NORMAL`；超时/低置信 → `ESCALATE`（tier 2）或 `ABORT`（安全停）。
- 触发：`trigger(e) = 1[conf(e)>τ_e ∧ U(recover|b)>U(wait|b)+τ_u]`；`U(s|b)=P(success|b,s)−λ_step·E[extra steps|s]−λ_risk·R_collision(s)`；滞回（连续 2 次）避免抖动。
- 恢复原语：wait/retreat（人）、re-ground/re-approach（目标位移）、restore（最小恢复，CoRe probe）、re-grasp（滑落）、re-open/close（容器状态）、truncate+replan（chunk 过期）、abort（不可恢复）。
- 预算：每 episode ≤2 次干预、额外步骤 ≤20%、单次恢复 ≤10s；优先成功，但步骤分不降。
- 学习：日志 `(event, belief, primitive, outcome, steps)` 进 I17 的干扰轴/I18 的恢复数据；event 分类器可用逻辑回归/GBM（<1ms），不是策略模型。

---

## 4. 数据/工程洞察（U15 追加）

- **标定即传感器**：官方头双目 60.11mm 基线、fx≈273、已 rectified；这足以在 0.3–1.5m 桌面范围做厘米级深度。不要额外买深度相机；把标定误差（重投影 0.18–0.21px）写进 margin。
- **腕相机是近场补位，不是深度源**：wrist k1≈−0.4 畸变强，先 undistort；用 hand-eye 变到 base；近场用 mask 尺寸/夹持物几何，不用单目深度硬估。
- **目标/容器必须排除**：这是 I20 与一般避障的最大区别；没有 I21 的语义，盾会把插网线/开瓶当碰撞而阻止。默认 target/receptacle margin=0，distractor/human margin=2–5cm。
- **chunk 开环是扰动放大器**：8 步 chunk 内不重规划；I22 的“截断+重规划”比“等 chunk 执行完”更省时间；但截断太频繁会增加步骤，需预算/滞回。
- **单模型合规**：I20 是几何/控制，不是模型；I22 是程序/脚本 + 同一 VLA 的 corrective prompt；I21 默认蒸馏进同一 checkpoint，外部 SAM 只离线。计分推理不调用第二个策略模型。
- **官方计分不含 safe success**：不能只报碰撞率；所有门以成功率/步骤分为主，safe success 作为辅助。若碰撞与任务失败无关，盾应默认放行。
- **人扰协议要自建**：官方只给“如临时改变物品位置”，没有标准轨迹；用 debug probe 脚本化 3 类：目标位移 10–30cm、人手进入路径 2–5s、容器被关上/打开；每类 ≥20 次。

---

## 5. 本轮最大风险（一句话）

**把“安全”当成了目标而不是“安全成功”：I20 的过度保守或 I22 的误触发会在接触密集任务上直接压低成功率、在恢复上拉长步骤，而官方计分只看成功率/步骤分——必须以 debug probe 的 Δsuccess、step score 和 false-trigger 率为一票否决，碰撞率只做辅助指标。**
<!-- IDEA:END -->