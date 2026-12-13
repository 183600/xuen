# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v18 · LITESAFE+M+J+RV+TV+D+P+CA+SE+6B+R+PC+EE+CS（创新点清单 v9）

> 本产物区继承 U17（CFFA/SERA/SP6B/RPP），新增 **I33 PCSI**（本体感知接触与状态推断）、**I34 EERCL**（EE 空间残差控制层）、**I35 CSE**（竞赛策略引擎）；升级 I6/I9/I15/I16/I18/I29/I30/I31/I32；规格契约 23→28 条；并首次执行**修剪登记**（P1–P4）。所有网页事实复核于 **2026-12-13**，来源见 §8。本轮仍处于"联网事实核验 + 方案预注册"阶段，无本地实验数字；§6 的门是预注册门，不是结果。

---

## 0. 方案概览

一句话：**唯一策略网络仍是一个（0.45B INT8 轻量 VLA 主干 + LoRA/adapter）；I33 用官方观测中跨五轴稳定的本体通道（双臂关节/EE 位姿/夹爪开度/lower_body + 合法历史堆叠差分）重建无力觉条件下的接触/持物/滑移/扰动/失同步真相并校准输出；I34 把策略输出与检索原型放到 EE 绝对位姿空间，经 IK 可行性门、接触感知步长调制与不确定性感知搜索原型变成可执行的低层指令；I35 把"提交什么配置、真机槽位花在哪、何时回退"变成预注册的期望分数优化；I29–I32 的证据矩阵、阶段检索、位姿信念、物理规划全部保留并被 PCSI/EERCL 重新接线——从"单模型 + 只读经验索引 + 稳健目标信念 + 物理规划"升级为"单模型 + 本体真相源 + EE 信念控制 + 竞赛决策引擎"的闭环。**

```
评测器 N 台 Unitree G1 → 8765..8765+N-1 → A-BUS（I16/I18；SpecContract 28 条）
  ├─ 观测入口：4×RGB + 双臂关节[7] + EE位姿[6]×2 + 夹爪[1]×2 + lower_body[15] + language
  │    └─ obs_delta_indices 声明本体历史堆叠（官方语义内，速度/加速度由差分合法获得）
  ├─ PCSI I33：接触/持物/滑移/扰动/失同步五类校准检测器（≤1ms，CPU，概率输出+abstain）
  ├─ SP6B I31：位姿信念 b(T)（对称商空间）＋ I33 抓后本体锚定收缩（视觉×本体乘积后验）
  ├─ SERA I30：阶段卡片 ANN 检索（contact_sig 统一由 PCSI 产生；a_proto 存 EE 空间短序列）
  ├─ VLA 学生 I1/I10/I15：唯一动作策略；EE 输出头与 joint 头共享主干（E41 锁定主模式）
  ├─ EERCL I34：EE 目标块 → IK 可行性门（capsule 世界）→ 接触感知步长调制 → 不确定性搜索原型
  ├─ RPP I32：Q_student + Q_retrieved + Q_geom(±2σ_p 搜索原型) → I25 MBTO → 物理裁决
  ├─ CSL I26 / ACOG I27：技能序列 / 共形守门（检索新颖度只是 OOD 特征）
  ├─ JSG I12 + I9(PCSI 前端) + I19/I23 + I20/I21/I24：硬安全、反射、动力学白化
  ├─ CSE I35：Wilson 下界配置选择 + 槽位 VOI + 回归门 + last-good 冻结 + canary
  └─ 端口隔离：全局只读权重/索引/类别先验；session 私有 history/阶段/信念/恢复记忆
训练侧：LoRA 后训练为默认（官方 UnifoLM 已支持 [S32]）→ I33 校准 → I30 卡片/索引
        → I31 信念头（含抓后锚定）→ I34 EE 头 → I10 规划即教师 → 闭环日志回灌
```

### 0.1 创新点状态表

| 条目 | 名称 | 对应灵感词 | 状态 |
|---|---|---|---|
| I1–I5/I7/I8/I11''–I24 | U16 执行、安全、动力学与价值对齐资产 | — | 继承 |
| I9 | 接触兜底反射 | 本体感知 | **升级：前端改为 PCSI** |
| I6 | 数据配方（+官方非计分数据 co-training + PCSI 校准集） | 本体感知 × 机器人竞赛 | 继承+追加 |
| I10 | 教师-学生自蒸馏（+EE 头一致性正则） | 末端执行器控制 | 继承+微升级 |
| I15 | 期限感知推理服务（+PCSI/IK 延迟预算） | 末端执行器控制 | 继承+微升级 |
| I16/I18 | A-BUS + SpecContract（23→28 条） | 机器人竞赛 × 接口 | 继承+追加 |
| I25 | MBTO（+搜索原型候选 + EE 可行门） | 末端执行器控制 | 继承+升级 |
| I26/I27 | CSL / ACOG | — | 继承 |
| I28 | TSIG（信念目标不变） | — | 继承 |
| I29 | CFFA（+PCSI 在线失败自动标注） | 机器人竞赛 | 继承+升级 |
| I30 | SERA（+EE 空间原型 + PCSI 统一 contact_sig） | 末端执行器控制 × 本体感知 | 继承+升级 |
| I31 | SP6B（+抓后本体锚定收缩；CAD 训练降级为可选） | 本体感知 × 6D 位姿 | 继承+升级 |
| I32 | RPP（+±2σ_p 搜索原型种子） | 末端执行器控制 | 继承+升级 |
| **I33** | **PCSI 本体感知接触与状态推断** | **本体感知** | **新增 ★ 主押注** |
| **I34** | **EERCL EE 空间残差控制层** | **末端执行器控制** | **新增 ★** |
| **I35** | **CSE 竞赛策略引擎** | **机器人竞赛** | **新增 ★** |

### 0.2 本轮修剪登记（预注册，防止清单只增不减）

| 编号 | 修剪内容 | 依据 |
|---|---|---|
| P1 | I32-B 紧凑视频世界模型 scorer 从路线图移除"评估"义务，仅在 E35 通过后重议 | 三轮无新证据支持；LingBot 押深度+未来预测，差异化要求我们不堆同类资产 [S34] |
| P2 | SP6B 的 CAD 辅助训练降级为可选（仅许可确认且免费时启用）；主路径 = 多视角一致性 + 类别先验 + **抓后本体锚定**；人工位姿标签需求 3,000–5,000 → 1,500–2,500 帧 | 官方观测无深度 [S07]；抓后锚定把"抓前精度要求"整体下调 |
| P3 | 全 episode 卡片（full-episode card）在 E33 通过后从诊断协议中正式移除 | U17 已降为诊断用途；保留会诱导跨 episode 泄漏 |
| P4 | 不维护 joint/ee 双策略变体：E41 后锁定单一主模式；EE 头与 joint 头共享主干，不构成第二个策略 | 训练预算约束；接口二选一互斥 [S07] |

---

## 1. 创新点详细设计

### I33 PCSI：本体感知接触与状态推断（Proprioceptive Contact & State Inference）

**动机**：官方观测目录确认**没有力/力矩/电流通道** [S07]，U15–U16 继承的"触觉前端"在评测端没有原生输入；五轴泛化中的干扰物/背景/未见物品/人为干扰全部攻击视觉；而双臂关节、EE 位姿、夹爪开度、lower_body 四类本体通道跨轴稳定、零成本、物理语义明确。`obs_delta_indices` 允许为状态键声明历史堆叠 [S07]，速度/加速度可以合法差分获得。公开方案（含 LingBot LoRA [S24][S34]）只把本体通道当输入特征，没有人把它做成"接触真相源"。

**与现有方案差异**：U17 的 I9 前端是"假设的触觉通道"；I31 的信念更新只来自视觉与类别先验；I29 的失败标注全靠人工。PCSI 是把同一个信号源接到四处（反射/信念/标注/检索）的结构化利用，且全部在官方接口语义内实现。

**【形式化】**
- 本体状态 `p_t=(q^L,q^R∈R^7, e^L,e^R∈SE(3), g^L,g^R∈R, l∈R^15)`；历史堆叠声明 `H={ee_pose:[-8,-4,-2,0], gripper:[-8,-4,-2,0], arm:[-4,-2,0], lower_body:[0,-4]}`（最小集合，带宽实测后回调）。
- **运动一致性残差**（接触）：块末端 K 步平均目标位姿 `ē_cmd` 与实测 `e_t` 之差
  `c_t = σ(α(‖logmap(ē_cmd, e_t)‖ − β))`；β、α 在开发集校准。语义：自由空间应走到的没走到 = 被挡住。
- **持物判定**：`u_t = σ((g_cmd−g_close_th)/τ)·σ((g_obs−g_obj_th)/τ)`——命令闭合 ∧ 开度停在被夹物宽度平台。
- **空夹判定**（grasp_miss）：命令闭合 ∧ `g_obs ≤ g_empty_th`。
- **滑移**：持物下 `ġ_obs > θ_s`（开度被动增大）∨ `‖ω_e‖ > θ_ω`（姿态漂移）。
- **扰动**（人为干扰轴）：`‖Δl‖ > θ_p` ∨ 关节残差 `‖q_t − q̂_t|chunk‖` 突增 → 扰动事件，1 个控制步内下发冻结/阻尼（φ_PRO_2）。
- **双手失同步**：`d_LR = ‖logmap(Δe_LR^pred, Δe_LR^obs)‖`，Δe_LR = (e^L)⁻¹e^R。
- **阶段特征**：接触事件序列 `(c,u,s)` 作为 I30 阶段 HMM 的观测输入（边界特征强度超过视觉变化点）。
- 全部检测器输出 `(prob, abstain)`：`prob < θ → abstain`，不触发反射（φ_PRO_1）；阈值/温度按开发集校准，按 Position/Distractor/Background 三轴分别报告 ECE 与漂移。

**技术可行性**：高。纯张量运算 ≤1ms（CPU）；无新传感器、无接口改动；唯一不确定性是夹爪开度分辨率与噪声特性（E40 首项实测）。

**所需资源**：8 任务 × 250 episodes 的半自动标注（夹爪命令+开度平台+人工抽检约 20% 抽检率）；1 名标注员 + 1 名仲裁；无 GPU 训练需求（检测器是结构化规则 + 校准参数；可选小逻辑回归融合层 <10k 参数）。

**落地步骤**：
1. 首月用 N=1 调试时段实测夹爪开度分辨率/噪声与 EE 观测帧率，冻结检测器参数空间。
2. 半自动标注 2,000 episodes 接触/持物/滑移事件；双轴校准（全局 + 三泛化轴）。
3. 接线 I9 反射（滑移→退-开-合重抓；扰动→冻结+阻尼；失同步→双手重同步）。
4. 接线 I31 抓后锚定（见 §3.2）与 I29 在线标注（失败原子自动打标，人工仲裁）。
5. E40 门通过后把 `(c,u,s)` 接入 I30 查询与卡片语义。

**风险**：软接触/轻触运动学不可见（R88）——abstain + 降级链 + 腕相机光流仅作辅助；夹爪开度分辨率不足——持物判定改用"开度方差骤降"备择统计量；chunk 与观测时序对齐误差——按"块末端 K 步平均目标"对齐并在校准期实测偏差分布。

**复杂度**：在线 ≤1ms（CPU 向量运算）；离线标注一次性成本约 2 人周。

---

### I34 EERCL：EE 空间残差控制层（EE-space Residual Control Layer）

**动机**：`ee` 模式下发 **base 系绝对目标位姿**（xyz+rpy），夹爪与 pivot 为共享键 [S07]。三个同构使 EE 空间成为"信念→控制"的最短路径：(a) I31 信念 b(T) 本就定义在 SE(3)，信念均值即目标、协方差即搜索半径；(b) 检索原型在 EE 空间是布局相对的，跨 Position/Unseen 轴迁移性优于关节轨迹；(c) 插入类任务（PlugCharger 困难、PlugInEthernet/StoreEarphones/PackPhone 中等）的螺旋/栅格搜索本就是 EE 空间原语。而 LingBot 等公开方案选 joint 相对增量 [S24][S34]，"joint vs ee"在 UniBot 上从未被公开回答。

**与现有方案差异**：不是换一个动作表示这么简单——EERCL 把"位姿信念、检索原型、物理规划、接触反馈"四个 U17 组件统一到 EE 空间闭环；柔顺行为在"只能发目标位姿"的约束下用**步长调制**近似（无刚度接口）；搜索原型作为 I32 的候选种子而非独立控制器，保住单模型合规故事。

**【形式化】**
- 策略输出（EE 主模式时）：`a_t=(T_t^L, T_t^R∈SE(3), g_t^L, g_t^R)`，块长 T_a。
- **IK 可行性门**（φ_EE_1）：数值 IK + 关节限位 + 双臂 capsule 碰撞（复用 I25 世界）+ 奇异性条件数检查；不可行则投影到最近可行目标 `T̂_t = Π_feas(T_t)`，投影距离入遥测。
- **步长限幅**（φ_EE_2）：`‖trans(ΔT_t)‖ ≤ v_max·Δt`，`‖rot(ΔT_t)‖ ≤ ω_max·Δt`。
- **接触感知步长调制**：`ΔT_t ← ΔT_t · (1 − κ·ĉ_t)`，ĉ_t 为 PCSI 接触分——接近接触面自动降速、缩小步幅（位置控制下的等效柔顺近似）。
- **不确定性感知搜索原型**：给定 I31 位置协方差 Σ_p（对称边缘化后），生成螺旋/栅格偏移候选覆盖 ±2σ_p：
  `o_k = (r(s_k)cosθ_k, r(s_k)sinθ_k, 0)`，`r(s)=r_max·s/(2πn)`，`θ_k = s_k`；每个候选 = I32 的 Q_geom 种子，接触后按 PCSI 反馈截断，异常即弃。
- **模式裁决（E41）**：同权重 joint vs ee，8 任务 × 20 episodes × 两任务族（reach-place / contact-insertion）；ee 至少一族 +≥4pp（90% Wilson 下界>0）且 IK 可行 ≥99.5% 才设为主模式；否则 EE 头降级为 chunk 后处理（保留步长调制与可行门）。

**技术可行性**：中高。数值 IK 与 capsule 检查成熟（G1 臂 7-DoF 冗余足够）；风险在服务端插值行为未知与 rpy 姿态奇异（R89），用调试时段最小探针前置排查。

**所需资源**：无训练成本（EE 头与 joint 头共享主干，仅输出层差异，纳入 I10 蒸馏）；IK 求解器 CPU ≤5ms；E41 需要真机调试时段约 2–3 个 slot。

**落地步骤**：
1. 写 EE↔joint 帧适配器与单测（base 系、rpy 顺序、四元数约定逐项对照官方字段名 [S07]）。
2. N=1 探针：发最小 EE 块（2 步、5cm 步幅），确认服务端执行语义与插值行为。
3. 实现 IK 可行门 + 步长调制，离线仿真回放官方 episode 验证可行率。
4. E41 双模式对照，锁定主模式（P4 修剪规则生效）。
5. 把搜索原型接 I32（仅 contact-insertion 族启用），遥测记录候选命中率。

**风险**：服务端插值/执行语义未知（R89）——探针前置 + 兼容 joint 回退；ee 块平滑化拖慢动态任务——步长上限按任务族自适应；搜索原型被判定越界（R91）——种子化 + 书面确认。

**复杂度**：在线 +IK ≤5ms + 包装 ≤2ms；E41 一次性成本。

---

### I35 CSE：竞赛策略引擎（Competition Strategy Engine）

**动机**：计分结构 = 平均成功率优先 + 平均步骤分次之 [S02][S03]；32 任务等权；每任务 10 次（手册镜像 [S10]）；评测时段需预约、名额稀缺 [S36]；真实榜单未发布 [S03]，占位数据已作废。这意味着：(a) 单任务二项噪声巨大，点估计迭代 = 在噪声上调参；(b) 等权下边际收益在"从 0 到可用"的任务；(c) 步骤分奖励稳健的阶段性进展；(d) 槽位是最大稀缺资源，必须按信息价值分配。

**与现有方案差异**：此前所有轮次把"参赛"当背景；CSE 把提交决策本身变成有预注册公式、可审计的决策系统；与 I29 CFFA 的关系是"CFFA 管证据，CSE 管决策"。

**【形式化】**
- 候选配置 `m_j ∈ {M0 纯基线+EERCL 可行门, M1 +SERA, M2 +SERA+SP6B+RPP, M3 保守无检索+PCSI 反射}`。
- 任务级估计：`p̂ᵢ(m)=kᵢ/nᵢ`，90% Wilson 下界
  `WL(p,n) = (p + z²/2n − z√(p(1−p)/n + z²/4n²)) / (1 + z²/n)`，z=1.645。
- 配置选择（预注册）：`m* = argmax_m Σᵢ [WL(p̂ᵢ(m), nᵢ) + λ_s·ŝᵢ(m)]`，λ_s 为步骤分权重（计分口径确认后校准）。
- 槽位 VOI（预注册）：`VOI(i) = wᵢ · (p_U − p_L) · h(p̂ᵢ)`，wᵢ=1/32 等权，h = headroom = 4p̂(1−p̂)（p 接近 0/1 时低价值）；按 VOI 降序分配调试 slot。
- 回归门（φ_CSE_1）：切换计分配置须过"五轴回退 ≤2pp + 安全契约 0 违规 + E38 压测"；last-good 配置冻结可一键回退；新评测日首个 slot 用保守配置 canary。

**量化锚点**：p=0.5、n=10 时 90% CI ≈ [0.26, 0.74]——**单任务层面 48pp 宽的区间，任何"这个任务变好了"的结论都不可分辨**；32 任务 × 10 次 = 320 样本聚合后 σ≈2.8pp，才能分辨 ~5pp 的差异。这决定了迭代节奏：不按单任务调参、不为单任务改全局配置。

**技术可行性**：高。纯决策层，无模型训练；主要成本是纪律（预注册后不得回看改规则）。

**所需资源**：开发日志（已有）；官方计分口径确认（邮件）；无 GPU。

**落地步骤**：
1. 冻结 CSE 公式与配置族定义，写入契约。
2. 建开发日志 → Wilson 估计的自动化管道（每次闭环跑完自动更新各任务区间）。
3. 槽位排程按 VOI；每 slot 结束写决策记录（含当时区间与选择理由）。
4. 计分日前跑 E43 门（历史重放 vs 点估计规则）。
5. 与 I29 联动：竞品矩阵每周刷新一次，榜单真发布后重新校准配置族优先级。

**风险**：R90 小样本过拟合——Wilson 下界 + 预注册硬约束；多提交/换配置规则未知（R91 的一部分）——书面确认；VOI 公式过于保守浪费槽位——E43 重放检验后允许一次性修订（修订也预注册）。

**复杂度**：零在线延迟；决策记录 <1KB/slot。

---

## 2. 对 U17 条目的继承、升级与契约追加

| U17 条目 | U18 处置 | 具体变化 |
|---|---|---|
| I1–I5/I7/I8/I11''/I13'/I14/I17/I19–I24 | 继承 | 执行、安全、动力学白化、价值对齐不动 |
| I9 接触兜底 | **升级** | 前端 = PCSI 检测器族；滑移/扰动/失同步三类反射；官方无力觉时 PCSI 是唯一接触源 |
| I6 数据配方 | 继承+追加 | +官方非计分数据 co-training（确认后）+PCSI 校准集+EE 空间原型 |
| I10 自蒸馏 | 继承+微升级 | +EE 头与 joint 头一致性正则（FK/IK 投影） |
| I15 推理服务 | 继承+微升级 | +PCSI ≤1ms / IK ≤5ms / 包装 ≤2ms 预算行 |
| I16/I18 契约 | 继承+追加 | 23→28 条（φ_PRO_1/2、φ_EE_1/2、φ_CSE_1） |
| I25 MBTO | 继承+升级 | +±2σ_p 搜索原型种子；EE 候选可行门 |
| I26 CSL / I27 ACOG | 继承 | 不变 |
| I28 TSIG | 继承 | 信念目标形式不变 |
| I29 CFFA | 继承+升级 | +PCSI 在线失败自动标注（人工转仲裁）；竞品矩阵纳入 LingBot 新事实 [S34] |
| I30 SERA | 继承+升级 | contact_sig 统一由 PCSI 产生；a_proto 存 EE 空间短序列 |
| I31 SP6B | 继承+升级 | +抓后本体锚定收缩；CAD 训练降级为可选（P2） |
| I32 RPP | 继承+升级 | +搜索原型候选；I32-B 修剪为挂起（P1） |

### 2.1 新增规格契约（23→28）

- `φ_PRO_1 = □(PCSI_prob(c,u,s) < θ → abstain ∧ ¬reflex)`：低置信不触发反射。
- `φ_PRO_2 = □(perturbation_detected → freeze/damp_cmd within 1 control step)`。
- `φ_EE_1 = □(dispatch(ee_target) ⇒ IK_feasible ∧ capsules_clear)`。
- `φ_EE_2 = □(∀t: ‖trans ΔT_t‖ ≤ v_maxΔt ∧ ‖rot ΔT_t‖ ≤ ω_maxΔt)`。
- `φ_CSE_1 = □(scoring_run_config ∈ {last_good} ∪ {passed_regression_gate})`。

---

## 3. 推导、算法与伪代码

### 3.1 PCSI 检测器族（校准输出）

接触检测的语义是"期望运动与实测运动的偏差"：自由空间中 `e_t ≈ ē_cmd`（残差小），遇阻时 `‖logmap(ē_cmd, e_t)‖` 增大。对残差分布按开发集估计混合密度（自由/受阻两分量），`c_t = P(受阻|残差)`——这就是温度校准前的概率语义，ECE 检查其校准性。持物/空夹是开度平台统计量（闭合指令后 200ms 窗内开度方差骤降且均值 > 空载闭合位）。滑移 = 持物状态下开度一阶差分 > θ_s 或姿态角速度 > θ_ω。扰动 = lower_body 位移或关节残差突变的 CUSUM 检验（快速且低误报）。全部阈值在 2,000 标注 episodes 上以最大化 F1 选点，再做温度标定。

### 3.2 抓后本体锚定的信念收缩（I31×I33）

抓前（视觉主导）：`b_vis(T)`（SP6B 输出，对称商空间）。t_g 时刻 PCSI 判定持物（u_t > θ_u）：物体位姿 ≈ EE 位姿经固定抓取变换 `T_g`（类别先验/检索卡片给出均值与协方差 Σ_g）。乘积后验：

`b_post(T) ∝ b_vis(T) · N(log T; log(e_t·T̂_g), Σ_g)`

高斯近似下后验协方差 `Σ_post = (Σ_vis⁻¹ + Σ_g⁻¹)⁻¹`，收缩比 `κ = √(det Σ_vis / det Σ_post)`。目标 κ ≥ 3（E42）。此后物体位姿跟踪 = `T̂_obj(t) = e_t·T̂_g`（纯本体 FK，视觉失效免疫），直至滑移事件触发回扩 `Σ ← Σ_vis（×γ, γ>1）`。抓取变换 T̂_g 的类别级均值/方差从官方数据离线统计（每类物体：抓取帧的 FK(T_obj⁻¹·e) 分布），无需人工标注。

### 3.3 EE 可行门与伺服包装

```python
def eercl_wrap(ee_chunk, pcs, session):
    outs = []
    for T_t in ee_chunk:                      # (T_a,) SE(3) 目标
        T_t = clamp_step(T_t, session.prev_T, v_max, w_max)   # φ_EE_2
        feas, T_proj = session.ik.solve(T_t, world=session.capsules)  # φ_EE_1
        if not feas and far(T_t, T_proj):
            telemetry.log("ik_infeasible", T_t); T_t = T_proj
        speed = 1.0 - KAPPA * pcs.contact_prob                # 接触感知降速
        T_t = blend(session.prev_T, T_t, speed)
        outs.append(T_t); session.prev_T = T_t
    return outs
```

### 3.4 搜索原型生成（contact-insertion 族）

```python
def search_seeds(T_goal, Sigma_p, n=3, r_max=None):
    r_max = r_max or 2.0 * sqrt(trace(Sigma_p[:2,:2]) / 2)
    seeds = []
    for k in range(n_turns(n)):
        s = 2*pi*k/n_pts; r = r_max * s / (2*pi*n)
        off = array([r*cos(s), r*sin(s), 0.0])
        Q = session.mbto.solve(seed=T_goal.compose(SE3(trans=off)),
                               belief=T_goal, pcs_abort=True)
        if Q is not None: seeds.append(Q)
        if pcs.contact_prob > TH_ABORT: break     # 接触即截断
    return seeds                                   # 交给 I32 统一裁决
```

### 3.5 CSE 决策

```python
def choose_config(logs, configs, lam_s=0.3, z=1.645):
    def wilson_lo(k, n):
        p = k / n
        return (p + z*z/(2*n) - z*sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
    scores = {}
    for m in configs:
        per_task = [wilson_lo(*logs.task_stats(task, m)) for task in TASKS]
        scores[m] = sum(p + lam_s * logs.step_score(task, m)
                        for p, task in zip(per_task, TASKS)) / len(TASKS)
    return max(scores, key=scores.get)   # 预注册：只看下界聚合，不看单任务

def allocate_slots(logs, budget):
    voi = {t: (1/32) * (logs.ci_width(t)) * 4*logs.p(t)*(1-logs.p(t))
           for t in TASKS}
    return sorted(voi, key=voi.get, reverse=True)[:budget]
```

### 3.6 更新版在线 get_action（合并 U17 §3.4）

```python
async def get_action(obs, session):
    validate_token(obs.token)
    pcs = session.pcsi.update(obs)                      # ≤1ms，五类事件+abstain
    if pcs.perturbation: return session.reflex.freeze() # φ_PRO_2
    cards = session.ann.search(session.features(obs), k=4,
                               allowed_split=session.split)
    if session.clock.should_refresh_pose():
        if pcs.holding: session.pose.anchor(pcs.ee_pose)  # 抓后本体锚定 §3.2
        else: session.pose.update(obs)
    belief = session.pose.get_belief()
    student = session.student(obs, session.adapter(obs, cards))
    seeds = build_candidate_seeds(student, cards, belief, pcs)  # 含 ±2σ_p 搜索原型
    planned = session.mbto.solve_with_deadline(seeds, belief, deadline_ms=45)
    action = session.arbiter.select(student, planned, session.acog.check(obs))
    action = session.eercl.wrap(action, pcs)            # 可行门+步长调制 §3.3
    if pcs.slip: session.recovery.trigger("contact_slip")  # I9/I32 recovery
    return session.safety.sandbox(action)
```

---

## 4. 数据、模型与训练配方

### 4.1 数据面更新

| 项 | 处理 |
|---|---|
| 32 个计分子集（33,276 eps / 18.28M frames） | 主训练与卡片来源，切分协议不变（U17 §4.2） |
| 官方非计分数据（G1_WBT_SMPL_*、Z1_Dual_*、DiverseManip、Brainco 等，org 名下 ≥200 [S31]） | 候选 co-training 面：通用抓放/整理技能先验；**使用前书面确认预训练边界（R83）** |
| PCSI 校准集 | 8 任务 × 250 eps 半自动标注；split 白名单约束 |
| 抓取变换统计 | 官方数据抓取帧的 `T_obj⁻¹·e` 类别级分布，零人工标注 |

### 4.2 模型与训练

- 主干 0.45B INT8 不变；LoRA 后训练为默认路线（官方 UnifoLM 已支持 [S32]，LingBot 路线亦验证 [S24][S34]）。
- EE 头：与 joint 头共享主干，EE 空间 SE(3) 回归 + joint 头 FK 投影一致性正则；E41 后按 P4 锁定主模式。
- PCSI：结构化规则 + 温度校准；可选 <10k 参数融合层；无大训练。
- CSE：无训练。
- 训练顺序：PCSI 校准 → 卡片/索引冻结 → ranker → adapter → EE 头（E41）→ 规划即教师 → 联调回灌。

## 5. 部署与接口工程

### 5.1 延迟预算（更新）

| 环节 | 目标 p99 | 超时行为 |
|---|---|---|
| PCSI 五检测器 | ≤1 ms（CPU） | abstain，无反射 |
| IK/可行门 | ≤5 ms（CPU） | 投影/拒绝该步，回退学生提案 |
| EERCL 包装 | ≤2 ms | 跳过调制，直发可行目标 |
| ANN top-K / adapter / SP6B / MBTO | 继承 U17（≤10/5/20/50 ms） | 继承降级链 |
| 总 get_action | ≤150 ms | 学生动作/反应式回退 |

### 5.2 协议不变量与新增注意点

- 不新增 metadata 字段；`control_space` 二选一；action shape/dtype/chunk 顺序/`meta.token` 逐项保持 [S07]。
- `obs_delta_indices` 新增本体历史偏移属于官方语义内的自选配置；带宽实测后取最小集合。
- 端口隔离不变：PCSI/信念/恢复记忆全部 session 私有；CSE 决策记录只存选手侧。
- EERCL 与搜索原型不改变"一个策略网络"的边界主张：无参数包装 + 同一规划管线的候选种子；仍按 R83 书面确认。

## 6. 实验设计、当前结果与晋级门

### 6.1 当前真实结果边界

本轮完成：官方 README/榜单/挑战页/提交仓/HF/第三方仓的联网复核与方案预注册。**没有运行任何模型、仿真或真机实验，无本地成功率/步骤分数字。** leaderboard_data.json 本轮返回 SPA HTML，占位数字已不可核验并正式作废。

### 6.2 新增预注册门（E40–E43；E32–E39 继承 U17 §6.2）

| 门 | 设计 | 指标 | 晋级阈值 |
|---|---|---|---|
| **E40 PCSI 门** | 2,000 标注 eps；三泛化轴分组校准；通道消融（屏蔽本体/屏蔽视觉对照） | contact P/R、滑移检出延迟、扰动召回、ECE、轴间漂移 | P≥0.85 ∧ R≥0.75；延迟≤200ms；扰动召回≥0.9；ECE≤0.10；轴间漂移≤5pp |
| **E41 控制模式门** | 同权重 joint vs ee；8 任务×20 eps×两族；先 N=1 探针 | 成功率/步骤分（Wilson）、IK 可行率、新增 p99 | ee 至少一族 +≥4pp 且 CI>0；可行≥99.5%；p99 +≤10ms；否则降级后处理 |
| **E42 抓后锚定门** | 持物事件前后信念对比；Place 族真机对照 | 收缩比 κ、Place 族增益、滑移误报率 | κ≥3×；Place 族 +≥4pp；误报≤5% |
| **E43 CSE 门** | 历史开发日志重放：下界规则 vs 点估计规则；槽位 VOI vs 均匀 | regret、无效槽位比例 | regret≤2pp；无效槽位 ↓≥30% |

### 6.3 消融矩阵扩展

在 U17 矩阵上追加：控制模式 {joint, ee, ee+后处理}；PCSI {none, 夹爪阈值, 全量}；抓后锚定 {on, off, oracle-offset}；搜索原型 {none, ±1σ, ±2σ}；CSE {点估计, Wilson 下界}。禁止只报最佳组合；负结果与单任务回退必报。

## 7. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R48–R87 | 继承 U17（R79 检索脱节、R80 位姿伪精确、R83 规则边界等） | — | 继承 |
| **R88 PCSI 漏检/误检** | 反射打断正常执行或漏掉危险接触 | 中高 | E40 校准+abstain+三级降级链；腕相机光流仅辅助；不通过则退回 U17 接触层 |
| R89 ee 语义/帧约定不匹配 | 动作被拒或执行异常 | 中 | N=1 探针前置；帧适配器单测；joint 兼容回退 |
| R90 小样本决策过拟合 | 配置选择虚高、提交翻车 | 中 | Wilson 下界+预注册公式+聚合判定+E43 重放 |
| R91 搜索原型/包装被判越界 | 合规风险 | 中 | 种子化+无参数包装+书面确认+保留 M0 纯基线配置 |

## 8. 来源清单

检索/复核日期：**2026-12-13**。S01–S30 沿用 U17（原文链接见 U17 §8，本轮对 S02/S03/S06/S07/S08 做了再次访问复核）；本轮新增/更新如下。

| ID | 来源 | URL | 用途/限制 |
|---|---|---|---|
| S07R | 官方 README 复核（全文） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | **观测/动作完整目录**：无力度/力矩通道；ee=base 系绝对目标位姿；obs_delta_indices 历史堆叠语义；端口与 §6 时延/规律性监控 |
| S02R/S03R/S36 | challenges / leaderboard / 参赛流程复核 | https://unibot.unitree.com/challenges.html · /leaderboard.html | 32 任务/32k/169h 不变；榜单仍 Coming Soon；**slot 预约机制**确认 |
| S04U | leaderboard_data.json 状态更新 | https://unibot.unitree.com/leaderboard_data.json | 本轮返回 SPA HTML，占位 JSON 不再可核验；占位数字正式作废 |
| S06R | 提交仓 commits 复核 | https://api.github.com/repos/unitreerobotics/unibot_submission/commits | 最新仍 2026-08-21 v2，无新版本 |
| S08R | 官方 collection 复核 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset | 恰 32 个 G1_Dex1_* 计分子集 |
| **S31** | **HF org 全量数据集列表** | https://huggingface.co/api/datasets?author=unitreerobotics | org 名下 ≥200 个：G1_WBT_SMPL_*（全身）、Z1_Dual_*、Brainco/DiverseManip 等非计分官方数据 |
| **S32** | **UnifoLM-WLA LoRA 支持** | https://api.github.com/repos/unitreerobotics/unifolm-wla/commits | 2026-09-29 PR #14/#15：feat/lora finetuning；官方认可 LoRA 后训练 |
| **S33** | **第三方参赛研发仓** | https://github.com/robyk01/unibot | first-principles 动力学/运动学/控制 on G1；早期学习仓，证据等级 peer_dev_early |
| **S34** | **LingBot-VLA 2.0 主仓** | https://github.com/Robbyant/lingbot-vla-v2 · https://arxiv.org/pdf/2607.06403 | 60k 小时预训练；统一动作空间（含 EE/waist/head）；**预测动力学建模（DINO-Video+Depth）**；Distributed Muon 2026-09-22；UniBot LoRA 权重仍在 [S24] |
| S35 | arXiv API 状态声明 | https://export.arxiv.org/api/query | 本轮持续 "Rate exceeded"/超时；**未核实任何 2025–2026 新文献**，不引入未核实数字 |

## 9. 90 天路线（U18 更新）

- **W1–2**：规则/数据边界邮件确认（含非计分数据与搜索原型合规）；N=1 探针实测夹爪分辨率与 EE 执行语义；PCSI 参数空间冻结；CSE 公式预注册。
- **W3–4**：PCSI 半自动标注与三轴校准；E40 首轮；阶段卡片建库（contact_sig 用 PCSI 统一产生）。
- **W5–6**：EE↔joint 适配器与 IK 可行门；E41 双模式对照并锁定主模式（P4）；失败自动标注接 I29。
- **W7–8**：抓后锚定实现与 E42；SP6B 无 CAD 主路径训练（P2）。
- **W9–10**：搜索原型接 I32；SERA/RPP 联调；E43 重放；槽位 VOI 排程生效。
- **W11–12**：N=3/8 压测 + 五轴回归门 + canary 流程演练；保守配置（M3）进入不计分调试。
- **W13+**：计分提交用 CSE 下界规则选择配置；真实榜单发布后重校准配置族与竞品矩阵。

## 10. 本轮最值得押注

**I33 PCSI + I31 抓后本体锚定**：在无力觉、4 路 RGB 会被五轴泛化系统性打薄的官方接口上，用双臂/EE/夹爪/lower_body 的运动学不一致性重建接触/持物/滑移/扰动真相，并把"抓住之后物体就在手里"这一物理事实变成位姿信念的急剧收缩——零新硬件、零接口改动、≤1ms，向下驱动 I9 反射、向上锐化 I31 信念、向外自动标注 I29 失败图谱、向内统一 I30 卡片语义；这是单模型约束下最便宜也最难被对手复制的一层，而 I34 用 E41 数据裁决 joint/ee、I35 保证每一分真机预算都花在 Wilson 区间最宽的地方。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 想法区 · U18（灵感词：本体感知 / 末端执行器控制 / 机器人竞赛）

> 本轮不是推倒重来。状态文件实际处于 U17（LITESAFE+M+J+RV+TV+D+P+CA+SE+6B+R：CFFA 竞品证据 + SERA 阶段检索 + SP6B 位姿信念 + RPP 物理规划），因此按 **U17→U18** 迭代。U17 解决的是"现场组合时从哪些证据起步、目标位姿不可信时如何稳健规划、失败后检索什么恢复经验"；U18 攻击的是三个此前所有轮次都被当作背景板的问题：**官方观测里哪些通道在五轴泛化下仍然可信（本体感知）；策略输出在哪个空间被稳定执行、信念如何变成可执行的低层指令（末端执行器控制）；计分结构与稀缺真机预算下提交决策怎么做（机器人竞赛）**。三条灵感词被改写成一条因果链：**竞赛计分结构（成功率优先、32 任务等权、每任务仅 10 次）决定"广度优先、步分保底、小样本只认聚合区间"的策略基调 → 五轴泛化主要攻击视觉，本体通道（双臂关节/EE 位姿/夹爪开度/lower_body）是唯一跨轴稳定的接触与扰动真相源 → EE 空间是把本体真相接入控制的最短路径（目标位姿与信念、检索原型、插入搜索天然同构）→ 闭环结果与槽位消耗回灌竞赛策略引擎的配置与排程决策。**

---

## 0. 检索结论与事实底座更新

检索日期：**2026-12-13**（与 U17 同日复核）。赛事身份仍确认为 **Unitree UniBot 世界挑战赛 / UniBot-V1 Challenge**，无歧义。沿用 U17 的 S01–S30 来源编号，本轮新增 S31–S36；详表见产物区 §8。

### 0.1 三个直接改写设计的新核实（全部来自官方 README 原文复核 [S07]）

1. **官方观测目录中没有任何力/力矩/电流通道。** 本体通道只有：`observation.state.left/right_arm`（各 7 维关节）、`observation.state.left/right_ee_pose_gripper_base`（各 6 维，xyz+rpy，**base 系**）、`observation.state.left/right_gripper`（各 1 维开度）、`observation.state.lower_body`（15 维）。这意味着：U15–U16 继承下来的"触觉前端 I13'/I9"在 UniBot 评测端**没有原生传感器输入**，接触信号必须从运动学不一致性中推断——这是本轮 I33 的合法性来源，也是所有公开方案（LingBot LoRA 等）只把本体通道当普通输入特征、没有当作"接触/滑移/扰动检测器"的共性缺口。
2. **`obs_delta_indices` 允许为任意状态键声明历史帧堆叠**（偏移 ≤0、严格递增、不足补首帧）。例如 `"observation.state.left_ee_pose_gripper_base": [-8,-4,-2,0]`。这等于官方接口**白送**速度/加速度通道：差分即得，无需新接口、不违约、不增加任何服务端负担。PCSI 的全部检测器都可以只靠"声明更多历史偏移"实现。
3. **`ee` 模式的动作语义是 base 系绝对目标位姿**（`action.left/right_ee_pose_gripper_base`，xyz+rpy），夹爪命令与 `action.pivot [7]` 为共享键；`joint` 模式则返回目标关节位置。动作块 `index 0` 先执行。**服务端负责执行（含 IK）**，选手侧拿到的是"发目标位姿"的抽象——这意味着 EE 空间的信念、搜索原型、步长调制都可以在选手侧完成，而真正的柔顺行为只能用"目标位姿的步长/轨迹形状"来近似（无法直接命令刚度）。U17 无人正面回答"joint 还是 ee"——LingBot 选了 joint 相对增量 [S24][S34]，这是被当作超参数而非策略变量的遗留问题。

### 0.2 复核结论（相对 U17 的状态变化）

- 排行榜页面仍为 **Coming Soon** [S03]；`leaderboard_data.json` 本轮返回 SPA HTML 而非占位 JSON——占位数字路径已不可直接核验，**"榜首 29.7%"自此彻底退出决策依据**（U17 已降权，本轮起正式作废）。
- 提交仓 `unibot_submission` 无新提交，最新仍为 2026-08-21 的 v2 [S06]。
- 官方 collection 恰为 **32 个计分子集** [S08]；challenges 页 32 任务 / 32,000 episodes / 169 h 不变，且明示"提交测试需预约评测时段、成功率与步骤分自动计算" [S02][S36]。

### 0.3 新增事实（本轮新发现）

1. **官方 UnifoLM-WLA 仓在 2026-09-29 新增 LoRA 微调支持**（PR #14/#15：feat/lora finetuning、upd readme）[S32]。官方工具链正式认可"预训练 + LoRA 后训练"路线，训练策略维度少了一个合规/工程悬念。
2. **HF `unitreerobotics` org 名下数据集 ≥200 个**，计分 collection 之外还有大量官方数据：`G1_WBT_SMPL_*`（全身任务系列）、`Z1_Dual_Dex1_*`（Z1 双臂）、`G1_Brainco_*`、`G1_Dex1_DiverseManip_*`、`G1_Dex1_DualRobot_Clean_Table` 等 [S31]。这些是**合法的官方数据面扩展**，可用于 co-training 与通用技能先验（是否计入"预训练边界"仍需书面确认，见 R83）。
3. **第三方参赛研发仓 `robyk01/unibot`**（2026-09-24 活跃）："first-principles 的动力学/运动学/控制理论，从 1-DoF 摆到 Unitree G1 全身操作" [S33]。它是早期学习型仓库，**不能证明榜单强度**，但证明"动力学+控制"路线有真实参赛者在投入；证据等级记 `peer_dev_early`。
4. **LingBot-VLA 2.0 主仓现在可访问**（U17 时不可访问）[S34]：60,000 小时预训练数据（50k 机器人轨迹、20 本体配置）、统一动作空间（arms/EE/grippers/灵巧手/waist/head/mobile-base）、**预测性动力学建模**（future prediction 代理任务 + DINO-Video 语义时序先验 + LingBot-Depth 几何线索）、2026-09-22 加 Distributed Muon（后训练加速 37.6%）。**竞品画像更新：头部公开竞品在押"深度 + 未来预测 + 数据规模"；其公开材料中恰恰没有的，是接口内本体通道的结构化利用、EE 空间的信念-控制同构、以及计分结构层面的提交策略**——这三点正是本轮的差异化空间。
5. **arXiv API 本轮持续限流/超时，未能核实 2025–2026 新文献**；本轮不引入任何未核实的外部论文数字，外部研究证据全部沿用 U17 已核实的 S12–S23 并保持其原始证据等级标注。

---

## 1. 头部瓶颈的改写（续 U17 编号体系）

| 瓶颈 | 证据与机制 | 本轮攻击点 |
|---|---|---|
| ㉚ 计分结构没被当作决策对象 | 成功率优先、32 任务**等权**、每任务 10 次 [S02][S10]；p=0.5 时单任务 90% CI 约 ±24pp，任何"单任务胜负"都不可分辨；头部方案若按单任务点估计迭代等于在噪声上调参 | I35 CSE：Wilson 下界 + 聚合判定 + 槽位 VOI 预注册 |
| ㉛ 接触真相完全押在视觉上 | 官方观测无力度/力矩通道 [S07]；五轴中的干扰物/背景/未见物品/人为干扰全部攻击视觉；而双臂关节/EE/夹爪/lower_body 跨轴稳定、零成本、<1ms，公开方案只把它们当输入特征 | I33 PCSI：从运动学不一致性推断接触/滑移/扰动/阶段，校准输出 + abstain |
| ㉜ joint/ee 被当超参数而非策略变量 | 接口明示二选一且互斥 [S07]；LingBot 选 joint 相对增量 [S24][S34]；无人公开报告 UniBot ee 模式表现；EE 绝对位姿目标与 I31 信念、I32 几何种子天然同构 | I34 EERCL：EE 头 + IK 可行性门 + 接触感知步长调制 + 不确定性感知搜索原型；E41 用数据裁决主模式 |
| ㉝ 抓取后目标位姿仍靠视觉维护 | 抓住之后物体在手里，位姿不确定性本应急剧收缩；U17 SP6B 的信念更新只来自视觉与类别先验，浪费了"夹爪闭合+开度平台"这一最强本体锚定 | I33×I31：抓后本体锚定的信念收缩，视觉再差也不退化 |
| ㉞ 官方数据面被窄化为 32 个计分子集 | org 名下 ≥200 个官方数据集 [S31]，UnifoLM 官方已支持 LoRA 后训练 [S32]；把 co-training 数据面与训练路线画窄是自我设限 | I6 配方扩展：官方非计分数据做通用技能 co-training；LoRA 后训练为默认路线 |

---

## 2. 三个灵感词的映射

### 2.1 「本体感知」→ I33 PCSI：运动学不一致性推断接触/滑移/扰动/阶段

本体通道的四个特性决定了它是五轴泛化下的"最后真相源"：(a) 视觉无关——干扰物、背景、光照、遮挡都不影响关节角与开度读数；(b) 零成本——已在观测里，只需在 `obs_delta_indices` 声明历史偏移；(c) 高频确定——无检测器漂移、无类别误判；(d) 物理语义明确——EE 目标与实测之差就是"被环境挡住了多少"。PCSI 把这四个特性变成五类校准检测器：接触、持物、滑移、扰动、双手失同步，外加阶段边界特征喂给 I30 的 HMM。所有输出都带概率与 abstain 状态；检测不到就明说检测不到，不假装有力觉。它与 U15–U16 的"触觉前端"完成对接：**官方无力觉时，PCSI 是唯一接触信号源；有则互补**。

### 2.2 「末端执行器控制」→ I34 EERCL：EE 空间的信念-控制同构

EE 模式下发 base 系绝对目标位姿，这带来三个同构：(a) I31 的位姿信念 b(T) 本来就定义在 SE(3) 上——信念均值即 EE 目标，协方差直接决定搜索原型的半径；(b) I30 检索到的动作原型在 EE 空间是**布局相对的**（"移到杯口上方 5cm"不依赖杯子在桌面的绝对位置），跨 Position/Unseen 轴迁移性优于关节轨迹；(c) 插入类任务（PlugCharger/PlugInEthernet/StoreEarphones/PackPhone，1 困难 3 中等）的经典搜索策略（螺旋/栅格）本来就是 EE 空间原语。EERCL = EE 输出头 + IK 可行性门（复用 I25 的 capsule 世界）+ 接触感知步长调制（用 PCSI 接触分把步长缩下来，近似柔顺）+ 不确定性感知搜索原型（作为 I32 的 Q_geom 候选，不另起控制器，保住单模型合规故事）。E41 同权重对照 joint/ee：若 ee 在两个任务族都不赢，EE 头降级为 chunk 后处理，不维护双策略。

### 2.3 「机器人竞赛」→ I35 CSE：把提交决策变成期望分数优化

赛事的计分结构决定了三条纪律：(a) **等权 + 成功率优先** → 边际收益最大的是"从 0 到可用"的任务（把 0% 任务做到 40% = +1.25pp 均值，与把 80% 任务再往上推一个不可达的高度等价），所以广度优先于深度；(b) **每任务 10 次** → 单任务二项噪声巨大，一切结论只认聚合 Wilson 区间，槽位花在高不确定性的任务族上（VOI），不花在"再验证一次已经很稳的任务"上；(c) **步骤分是保底项** → 即使失败，完成"接近+抓取"阶段也能得分，鲁棒的阶段性进展比孤注一掷的完整成功率更能抬步骤分。CSE 把这些变成预注册公式：配置选择用 Wilson 下界最大化（防过拟合开发集），槽位分配用预注册 VOI（防"看结果改规则"），提交切换过回归门 + last-good 冻结 + 新评测日 canary。

---

## 3. 如何嵌回 U17（接线清单，不是另起炉灶)

- **I9 触觉/接触兜底** ← 前端从"假设的触觉通道"改为 PCSI 检测器族；滑移→重抓反射，扰动→冻结反射，失同步→双手重同步。
- **I31 SP6B** ← 新增抓后本体锚定收缩：u_t=1 后 `T̂_obj = e_t·T̂_g`，视觉信念与本体锚定做乘积后验；滑移时回扩。人工位姿标签需求相应下调。
- **I32 RPP** ← Q_geom 种子升级为"不确定性感知搜索原型"（由 Σ_p 生成 ±2σ_p 螺旋/栅格候选）；EE 候选派发前过 IK 可行性门；失败原子由 PCSI 在线自动标注，触发 recovery bank。
- **I30 SERA** ← 卡片的 `contact_sig` 离线/在线统一由 PCSI 产生（一致性！）；查询向量加入 PCSI 特征；接触事件序列成为阶段 HMM 的最强边界特征。
- **I29 CFFA** ← 失败图谱增加在线自动标注通道（grasp_miss：下令闭合但开度居高；contact_slip：持物下开度被动增大；bimanual_desync；perturbation），人工标注只做仲裁与审计。
- **I15 推理服务** ← 延迟预算加三行：PCSI ≤1ms（CPU）、IK/可行性 ≤5ms（CPU）、EERCL 包装 ≤2ms；总 p99 ≤150ms 不变。
- **I16/I18 契约** ← 23→28 条：新增 φ_PRO_1/2、φ_EE_1/2、φ_CSE_1。
- **I6 数据配方** ← 官方非计分数据（G1_WBT_SMPL/Z1_Dual/DiverseManip/Brainco）经书面确认后作为通用技能 co-training 面；LoRA 后训练设为默认（官方已支持 [S32]）。

---

## 4. 数据与训练策略

- **PCSI 校准集**：从 32 个计分子集中按难度分层抽 8 任务 × 250 episodes；接触/持物/滑移事件标签用"夹爪命令 + 开度平台 + 人工抽检"半自动产生；阈值与温度按开发集校准并报 ECE；Position/Distractor/Background 三轴分别校准以证明"视觉无关性"。
- **EE 头训练**：主干冻结不变（仍是唯一策略网络），在 I10 自蒸馏框架内加一个 EE 目标位姿输出头（或把 joint 头的输出经 FK/IK 投影到 EE 空间做一致性正则）；a_proto 卡片改存 EE 空间短序列。E41 裁决主模式后锁定。
- **CSE 需要的数据只是开发日志与官方计分规则**（均已核实），无新增采集。
- **切分协议完全继承 U17 §4.2**（scene/object/background/human 分组防泄漏）；PCSI 校准集同样受 split 白名单约束。

## 5. 接口工程

- **不改评测契约**：PCSI 靠 `obs_delta_indices` 声明历史偏移实现（官方语义内）；EERCL 只是 `get_action` 内部的动作后处理与候选生成；不新增 metadata 字段、不改 action shape。
- **历史偏移的预算意识**：每多声明一个状态键的历史帧，传输量增加；声明最小必要集合（ee_pose/gripper 各 [-8,-4,-2,0]，lower_body [0,-4]），实测带宽后回调。
- **单模型合规边界**：搜索原型只作为 I32 MBTO 的候选种子（同一规划管线），低层包装不做任务级决策、无可学习参数；仍按 R83 向 `challenge_support@unitree.com` 书面确认"只读记忆 + 几何候选 + 无参数低层包装"是否都在单模型范围内。

## 6. 本轮实验原则（在 U17 六条之上追加两条）

7. **小样本统计纪律**：任何任务级比较只报 Wilson 区间；配置与消融结论只在 32 任务聚合层面做；预注册 CSE 公式后不得回看结果修改。
8. **通道消融纪律**：屏蔽本体通道（清零/加噪）与屏蔽视觉通道（灰图/遮挡）分别做对照，量化两类通道对成功率的边际贡献——这是"本体感知是否真被用上"的直接证据，也是 E40 的核心设计。

## 7. 本轮最大风险

**R88：PCSI 的漏检与误检。** 官方无力学真值，软接触/轻触在运动学上不可见，夹爪开度分辨率与噪声特性未知；若接触事件 P/R 不达标，PCSI 触发的反射反而会打断正常执行。缓解链：E40 校准门（P≥0.85/R≥0.75 + ECE ≤0.10 + 三轴漂移 ≤5pp）→ 概率化输出 + abstain（φ_PRO_1）→ 降级链（PCSI 全量 → 仅夹爪阈值规则 → 无反射纯策略）→ 腕相机光流只作辅助证据不进主环。若 E40 不通过，I33 整体退回 U17 接触层，I34 保留 IK 可行性门（该部分不依赖 PCSI）。

次级风险：R89 ee 模式语义/帧约定不匹配（服务端插值行为未知，rpy 姿态奇异）——用调试时段最小探针 + 帧适配器单测前置；R90 小样本决策过拟合——用 Wilson 下界与预注册公式硬约束；R91 搜索原型被判定超出单模型边界——候选种子化 + 书面确认。

## 8. 本轮最值得押注

**I33 PCSI**：它是三个灵感词的物理交汇点——用官方观测里唯一跨五轴稳定的通道，在没有力觉的接口上重建接触/滑移/扰动真相，向下驱动 I9 反射、向上锐化 I31 信念、向外自动标注 I29 失败图谱、向内统一 I30 卡片语义；零新增硬件、零接口改动、≤1ms 延迟，且直接攻击"视觉在 4/5 泛化轴上不可信"这一所有公开方案的共性缺口。
<!-- IDEA:END -->
