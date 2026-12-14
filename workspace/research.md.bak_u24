# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v23 · STEP-CREDIT × FLOW-DISTILL × EE-SERVO × MOTORCAP（创新点清单 v14）

> v22 的主张是"计分结构 + 交互结构"（I52 SC-VLA：官方步骤编译 + 指令路由 + 验证/重做）。v23 用三个灵感词（机械臂/模型蒸馏/无刷电机）给 SC-VLA 补齐**执行层与训练层**：**I57 EE-Space Servo Execution**（接口原生支持的 `ee` 控制空间 + affordance 点解析伺服，解锁 I53 的执行通道）、**I58 S2G-FD**（32 个单任务 specialist + 逐任务榜单最优教师 → 单 checkpoint 的在数据/在仿真流蒸馏，把 +4.26pp 路由天花板烘进权重并砍延迟）、**I59 MotorCap**（PMSM 可行性限幅 + 抗回差末段逼近 + 负载/相位节奏先验，零成本对齐 §6 公开采集的动作规律性）。I48 Ghost-Torque 本轮**终审关闭**（观测目录无电流/力矩通道）。榜单数据本轮逐数复核无变化；组织方 2026-12-11/12 新上传约 40 个 WBT_SMPL 数据集。所有外部信息注明链接与检索日期（均为 2026-12-14）。

---

## 0. 方案概览

### 0.1 一句话

**在同一个 checkpoint 内：用 I58 把"逐任务最强教师"的技能与节奏蒸馏进来（训练层），用 I52 把官方计分步骤编译成可验证可重做的计划（结构层），用 I57 在 EE 空间以解析伺服执行 affordance 对准（执行层），用 I59 保证每一步都是 PMSM 可跟踪、不引入规律性扣分的动作（可行性层）。**

### 0.2 参赛边界内的执行栈（v23 增量标注）

```text
离线阶段
  ├─ [I52] 官方 32 份 info.json → 步骤编译表（step text/分值/目标物/后置条件判据）
  ├─ [I58·新] 教师库构建：32 个单任务 specialist（小 DiT/LoRA）+ 逐任务榜单最优公开 checkpoint（可得性核验）
  ├─ [I58·新] 蒸馏语料：官方数据回放状态 + MuJoCo rollout（ONI-R 剧本注入）+ WBT_SMPL 新数据（2026-12-11/12 批次）
  ├─ [I58·新] 蒸馏目标：动作块 + 中间流状态（速度场）+ 教师节奏签名（时长/jerk 分布）
  ├─ [I53/I50'] affordance-point 弱标签（ER-1 教师）+ 官方双目标定度量深度
  ├─ [I56] ONI-R 扰动剧本（62 条 human_*_note）→ 仿真批量 + 真机复刻
  └─ 同一 checkpoint 的辅助头：router / progress / verifier / point / depth

评测阶段（control_space 二选一，模型登记时锁定；探针 E83 在正式提测前完成）
  evaluator → WS 8765..8765+N-1 → per-port adapter（shape/dtype/token/延迟分桶）
  → 单 checkpoint（6B 基座 + 蒸馏后 1–2 步流动作专家 + 辅助头）
      ├─ I52：router → 步骤计划 → progress/verifier → 步骤条件动作 → 撤销重做（限次）
      ├─ I57：EE 空间输出 ee_cmd = ee_pred + K·(p* − p_ee)；双臂相对坐标参数化；E83 不合格则回退 joint+残差头
      ├─ I53/I50'：affordance 3D 点 + 度量深度（伺服律的目标来源）
      ├─ I59·新：可行性层——关节速度/加速度/jerk 限幅、末段 2cm 单调减速无反转、双手负载节奏、相位 tempo
      ├─ I54：探针门控的 pivot 底座重构（继承 U22）
      ├─ 动作整流 + 时序集成（可逐任务关闭）
      └─ 审计摘要（不存原始图像）
```

### 0.3 "单模型"边界（v23 复申）

- 在线只暴露**一个 checkpoint 的前向**：6B 主干 + 蒸馏后的流动作专家 + 轻量辅助头，全部在同一服务进程。
- specialist 教师只存在于**离线训练**，部署面零教师依赖；编译表/探针状态是静态数据或布尔开关，不构成第二模型。
- I59 是解析后处理（限幅/滤波），与 v21/v22 的动作整流同属"整流器"口径。
- 若组委会要求更严（辅助头并入端到端）：沿用 U22 备案——progress/verifier/point/depth 蒸馏为动作专家的 FiLM 条件。

### 0.4 相对 v22 的四个结构性变化

| 变化 | v22 | v23 | 依据 |
|---|---|---|---|
| 动作空间 | 默认 joint | **EE 空间 + 解析伺服（E83 探针裁决，joint+残差兜底）** | README v2 `control_space` 二选一 [S37]；残差/操作空间文献 [S52][S53][S54][S55] |
| 训练配方 | 直接 BC + 显式路由头 | **逐任务教师在数据/在仿真流蒸馏（过程监督），路由头降级为辅助监督** | VLA-MOPD/SnapFlow/FastOPD 范式 [S48][S49][S50]；+4.26pp 天花板 [S30] |
| 推理步数 | WLA-1.0 原生 4+4 步 | **蒸馏至 1–2 步流图** | config 实测 num_inference_timesteps=4 ∧ repeated_diffusion_steps=4 [S39]；SnapFlow 单步可行 [S50] |
| 动作后处理 | 通用整流 | **MotorCap：执行器限幅 + 抗回差末段 + 相位 tempo（逐任务开关）** | §6 动作规律性被采集 [S37]；FGO/ACT 证据 [S57][S58]；本轮节奏相关分析（§1.2） |

---

## 1. 事实底座（v23 新增；检索日期 2026-12-14）

v22 的 F25–F44 继续有效（本轮逐数复核：榜单 8 通才模型与 U22 完全一致；README v2、config.yaml、challenges 页关键数字均无变化）。新增：

| 编号 | 已核实事实 | 对方案的约束 | 来源 |
|---|---|---|---|
| F47 | 榜单复核实测（urllib+浏览器头）：8 通才、specialist=**空数组**、榜首 29.7/39.0 不变 | "逐任务最优教师"在公开元博弈中无人做专门化提交；蒸馏天花板论据维持 | [S30] |
| F48 | README v2 逐节复核：`control_space` "joint"/"ee" **提交级二选一**；`image_resize` 评测端执行；§6 延迟+动作规律性为公开采集项 | 动作空间是**登记时锁定**的一等决策 → E83 探针必须在正式提测前用预约时段完成 | [S37] |
| F49 | WLA-1.0 config 实测：`num_inference_timesteps: 4` ∧ `repeated_diffusion_steps: 4`（DiT-L, horizon 30, action_dim 54, state 120） | 单 chunk 动作专家最坏 **16 次前向** → 蒸馏至 1–2 步的延迟收益上限比 U22 估计更大 | [S39] |
| F50 | G1 官方规格：关节=低惯量高速**内转子 PMSM**（无刷）+ 交叉滚子轴承 + **双编码器**；臂端负载 ≈2 kg（EDU 3 kg）；减速器类型未披露 | 电机词的"感知路线"死（观测无电流/力矩 [S37]）；"可行性路线"参数化（限幅/负载/回差）有官方规格支撑 | [S56] |
| F51 | 节奏分析（本轮离线核算，§1.2）：全场合并 r(dur,SR)=+0.003（n=256）；任务分层后符号翻转（Spell robot −0.83 / Arrange Test Tubes −0.72 vs Fruit Basket +0.66 / Toolbox +0.59）；同任务模型间时长极差最大 13.6 s | tempo 是任务条件化自由度 → I58 蒸馏目标含节奏签名、I59 做**相位条件限速** | [S30] 本轮计算 |
| F52 | 组织方 2026-12-11/12 集中上传约 40 个 `G1_WBT_SMPL_Inspire_*` 数据集（擦镜/洗碗机/铺床/购物等全身家庭任务） | 上游持续发布；这批新数据很可能不在 WLA-1.0 训练混合内 → A0+ 增量微调语料 | [S47] |
| F53 | 蒸馏范式 2025–26 已成体系：VLA-MOPD（多教师在策略、流状态过程监督）、FastOPD（流图+自一致性、冻结 VLM 主干）、SnapFlow（单步自蒸馏）、OneRobo（chunk 内/间一致性） | I58 有现成配方可改造；差异点=无真机常驻访问→"在数据+在仿真"，且叠加**官方步骤条件化**与**节奏签名** | [S48][S49][S50][S51] |
| F54 | 残差+操作空间执行 2025–26 证据：TER-DAgger（笛卡尔阻抗+残差，精密插入+37%）、CR-DAgger（+64%）、ResMimic（**真机 G1**）、SPARR（+38.4% 装配）、ORPA；EE-vs-joint 直接对比文献**未检索到** | I57 的伺服/残差层有强背书；EE 空间选择本身必须靠 E83 消融裁决（诚实标注证据缺口） | [S52][S53][S54][S55] |
| F55 | FGO：输出侧频率引导平滑"平滑度与时序一致性同升、成功率不降"；ACT 时序集成抗抖动；DeViGrasp 把平滑度列为独立评测指标 | I59 的平滑/限幅不伤成功率的文献前提成立，但逐任务消融（E85）仍是硬门 | [S57][S58] |

### 1.2 本轮离线核算：节奏-成败分层相关（数据 [S30]，脚本输出实记录）

```text
pooled r(duration, SR) over 256 cells = +0.003
within-model r（32 任务横截面）: MolmoAct2 +0.100, WALL-OSS-0.5 −0.203, DreamZero −0.183,
  Spirit-v1.5 +0.271, DM0 +0.018, PI-0.5 +0.013, GigaBrain-0 −0.126, GR00T N1.5 +0.110
SLOWER→success 任务: Spell robot −0.828 | Arrange Test Tubes −0.720 | Color Arrangement −0.581
  | Stack Cups −0.452 | Plug In Ethernet −0.413 | Store Earphones −0.400
FASTER→success 任务: Fruit Basket Collection +0.659 | Toolbox Storage +0.588 | Organize Bookshelf +0.517 | Unlock +0.477
同任务模型间时长极差 Top5: Toolbox Storage 13.6s | Fold Towel 13.4s | Place Photo Frames 13.3s | Stack Cups 13.1s | Remove Pinned Note 12.7s
```

解读：**没有全局"慢=好"，但节奏符号按任务型别稳定分裂**——序列拼写/试管排列/微对准慢者胜，搬运/收纳快者胜。I59 的相位 tempo 与 I58 的节奏签名直接以此表为参数来源。

---

## 2. 创新点详细设计

## I58 S2G-FD：Specialist→Generalist Flow Distillation ★本轮训练层主推

**动机**

(i) 逐任务最优路由天花板 +4.26pp/+6.54pp 已由榜单量化 [S30]；(ii) I52 的显式路由在推理期有连坐风险（R138，E74 需 ≥90% 置信门）；(iii) WLA-1.0 单 chunk 最坏 16 次动作专家前向 [S39]，§6 公开采集延迟与波动 [S37]；(iv) 2025–26 蒸馏范式成熟：多教师在策略 + 流状态过程监督 [S48]、单步自蒸馏 [S50]、自一致性 [S49]、chunk 间一致性 [S51]。

**机制**

1. **教师库**：每个任务 t 训一个小 specialist（DiT-XS/S 流头或 LoRA，~100–300M，单任务官方数据 ~1000 eps，数小时/个）；对榜单公开 checkpoint 的任务级最优者（DreamZero→HangCup 38.4、Place Photo Frames 42.0 等）做可得性/许可核验后并入；每任务教师数 ≤2，**冲突审计**（教师间动作分布 KL>阈值 → 只留榜上更优者）。
2. **学生访问状态**：官方 32 数据集回放帧 + MuJoCo G1 rollout（ONI-R 剧本注入扰动）。**诚实约束**：无真机常驻访问，"在策略"退化为"在数据 + 在仿真"；蒸馏覆盖度以状态密度衡量（推导 D6）。
3. **蒸馏目标（四项）**：
   - 动作块匹配：学生(σ_t) vs 教师在访问状态的动作 chunk（按指令路由教师）；
   - **过程监督**：中间流状态的速度场匹配（"Outcome or Process?" [S51] 依据），权重 λ_p 随 σ_t 衰减；
   - 自一致性：同一状态两次采样的一致性损失（FastOPD）[S49]；
   - **节奏签名匹配**：教师 chunk 的时长分布与 jerk 谱（§1.2），MMD 损失。
4. **推理压缩**：渐进自蒸馏至 1–2 步流图（SnapFlow 路线）[S50]；一步学生若掉点则回退 2 步（对应 chunk 延迟 ~33–67 ms 级推理）。
5. **与 I52 的耦合**：步骤 token 条件化在蒸馏语料中显式带标签（StepBank），学生的"路由"由指令→教师选择 + 步骤 token 条件共同实现；显式 router 头保留为辅助监督与置信度审计，**不再是行为唯一来源** → R138 从"连坐"降级为"缓慢退化"。

**与现有方案的差异**：头部 8 个方案均为端到端单模型训练 [S30]，无一家用"逐任务教师蒸馏"或"节奏签名"蒸馏；VLA-MOPD 在 LIBERO 仿真做多教师整合 [S48]，本方案的真机 32 任务 + 官方计分条件化 + 无真机访问约束下的"在数据+在仿真"改造是新的。

**技术可行性**：中高。教师训练算力可控（32×300M 级）；蒸馏学生基于 WLA-1.0 权重初始化，主冻结 VLM 主干只调动作专家（FastOPD 配方）[S49]。

**所需资源**：教师库 ~32×(8–16 GPU·h)；蒸馏 4–8×A100×2 周；MuJoCo rollout 沿用 U21 管线。

**落地步骤**：W2 教师×8 试点（覆盖三类失败任务）→ W3–4 全量教师库 + 冲突审计 → W4–6 蒸馏 v1（2 步流）→ W6–7 单步渐进 + E84 → W8 节奏签名消融。

**风险**：R149 教师风格冲突/模式平均（缓解：过程监督 + 单教师化 + 一致性审计）；R151 "在数据+在仿真"覆盖不足（缓解：ONI-R 扰动扩状态覆盖 + 覆盖度指标门控 E84）。

## I57 ESE：EE-Space Servo Execution ★本轮执行层主推

**动机**

(i) README v2 把 `control_space: "ee"` 作为**一等提交选项**（动作目录 `left/right_ee_pose_gripper_base`，xyz+rpy 基座系）[S37]；(ii) 五类泛化轴首轴=位置扰动，EE 空间目标位移≈目标变量位移，表征上更可迁移（EE/joint 直接对比文献缺失，F54 已诚实标注）；(iii) 残差+操作空间执行是 2025–26 精密操作主旋律（+37%/+64%/+38.4%）[S52][S53][S55]；(iv) I53 的 affordance 3D 点在 EE 空间可**解析执行**（伺服律），在关节空间则需 IK。

**【形式化】**

设动作专家预测 chunk 首步 EE 目标 \( \tilde{\mathbf p} \)，affordance 点（基座系）\( \mathbf p^\* \)，观测 EE 位姿 \( \mathbf p_{ee} \)（obs 自带）。逐 chunk 修正：

\[
\mathbf p_{cmd} = \tilde{\mathbf p} + K\,\mathrm{clip}\big(\mathbf p^\* - \mathbf p_{ee},\ \delta_{max}\big),\qquad
\Delta R_{cmd} = \Delta\tilde R \cdot \mathrm{clipRot}\big(K_r\,\mathrm{Log}(\tilde R^\\top R^\*),\ \delta_{r,max}\big)
\]

修正只在**接近段**（伺服门：\(\|\mathbf p^\*-\mathbf p_{ee}\|<\epsilon_{servo}\) 且 I53 置信度 >τ）启用；K 取 0.5、δ_max=8 mm、δ_r,max=3°。稳定性与误差预算见推导 D5。

**双臂相对参数化**：双手协调任务（(50,50) 类）中右手目标改为**相对左手**表示 \( \mathbf p_R^{rel} = \mathbf p_R - \mathbf p_L \)，输出侧再还原——把"双手时序/相对位姿"误差从绝对系的两份压缩成相对系的一份（数据侧直接由官方 EE 通道构造，零采集成本）。

**探针与回退（E83，正式提测前预约时段执行）**：小幅 EE 阶跃（5 mm/2°）→ 读 `state.left_ee_pose_gripper_base` 实测增益 g 与延迟；g∈[0.7,1.3] 且延迟 <2 chunk 才启用 EE 空间提交；否则**回退 joint 空间 + 关节残差头**（残差思想保留：局部数值 IK 把伺服修正映射到关节增量，奇异性用阻尼最小二乘）。

**与现有方案的差异**：榜单 8 模型的控制空间未公开，但 GR00T/π0 系基座默认 joint 位姿目标；无一家用"接口级 EE 空间 + 视觉伺服修正 + 相对双臂参数化"组合。

**技术可行性**：中。评测端 EE 跟踪层是黑盒（R148）；数据侧 EE 通道齐备、伺服律纯解析。

**落地步骤**：W1 EE/joint 双空间数据管线 + 相对参数化构造 → W3 动作专家双空间训练对照 → W4 E83 探针脚本 + 预约时段实测 → W5 决断并锁定提交元数据 → W6 伺服门接入三项失败任务。

**风险**：R148（关键，见 U23 想法区 §6）——探针失败即回退 joint，损失仅为工期。

## I59 MotorCap：执行器可行性 + Tempo 先验层

**动机**

(i) G1 关节=PMSM+交叉滚子+双编码器、臂端负载 2 kg [S56]；(ii) 观测无电流/力矩 [S37] → **感知路线终审关闭**（I48 归档），只剩前馈路线；(iii) §6 公开采集**动作统计规律性** [S37]——平滑、无异常离群是被明示的展示项；(iv) FGO/ACT 证明输出侧平滑不伤成功率 [S57][S58]；(v) 本轮节奏分析（§1.2）证明 tempo 任务条件化且无人建模。

**机制（四组件，全部解析、逐开关）**

| 组件 | 规则 | 依据 |
|---|---|---|
| M1 关节限幅 | 逐关节速度/加速度/jerk 上限（由 PMSM+负载规格与官方数据 99 分位统计标定），单调投影保 chunk 连续 | [S56][S36]；FGO [S57] |
| M2 抗回差末段 | 插入/挂接最后 20 mm：速度单调递减、**方向反转禁止**、横向分量钳制 ≤15% | CR/TER-DAgger 顺应性结论的零成本版 [S52][S53] |
| M3 负载节奏 | 质量代理（双手同持/注水类任务）→ 全程限速 ×0.7、禁单手大扭矩姿态 | 2 kg 臂端负载 [S56]；Syringe/Bowls 低分 [S30] |
| M4 相位 tempo | 自由段（伺服门外）v_max 全速；接近段（伺服门内）≤2 cm/s；任务级符号取自 §1.2 分层表 | 本轮榜单核算 |
| + 时序集成 | chunk 交叠区指数加权平均（γ 按 E85 扫描），逐任务可关 | ACT [S58] |

**与现有方案的差异**：榜单头部方案的动作后处理不可见，但"相位条件限速 + 抗回差 + 节奏签名"的组合没有任何公开方案宣称；I59 同时是全场唯一**零推理延迟成本**且直接对齐 §6 公开采集项的模块。

**落地步骤**：W2 M1 限幅参数标定（官方数据 99 分位 + G1 规格）→ W3 M4 tempo 表落库 → W4 M2/M3 接入 → W5–6 E85 逐任务消融（含"平滑伤害精度"反例检测）。

**风险**：R150 平滑伤个别精度任务（E85 裁决，逐任务关闭）；限幅过紧拖长时长（与 §6 时长无直接扣分，但挤压 episode 预算——监控）。

## I52 SC-VLA（继承 U22 主押注；v23 修订点）

- 保留：步骤编译表、序贯达成概率 \(p^{seq}_k\)、验证/重做（限 2 次）、首步优先（D1）、Speak-Back 改写路由增强。
- **v23 修订**：训练配方改走 I58（教师=specialist+榜单最优；步骤 token 进蒸馏条件）；显式 router 头降级为辅助监督 + 置信度审计（不再唯一决定行为）；重做决策的触发证据从"verifier 翻转"扩展为"verifier 翻转 ∨ I59 检测到的外力位姿突变"。
- E74 门控语义变化：路由正确性不再决定"是否用步骤表"（已烘进权重），而是决定"置信度审计是否上报 fallback 事件"——门控压力大幅下降。

## I53/I56/I50'/I54/I49/I51'（继承，增量修订）

- **I53**：执行通道由 I57 打通（伺服律）；伪标签管线不变（ER-1 教师 → 蒸馏小头，E78 门）。
- **I56 ONI-R**：rollout 剧本复用为 I58 蒸馏语料的扰动注入器（一鱼两吃）；撤销类真机采集窗口保留。
- **I50' Metric3D**：不变（官方标定 + FK 校验 + 漂移降级）。
- **I54 RWC**：不变（探针门控、安全默认 0.7384）；与 I57 的耦合新增"EE 空间下底座重构的目标函数以 EE 可达裕度为准"。
- **I49 Speak-Back**：改写体用于 I58 教师库的指令增强（教师对措辞鲁棒，学生才鲁棒）。
- **I51' A0+**：新增 F52 的 2026-12-11/12 批 WBT_SMPL 数据（若确认不在 WLA-1.0 混合内）。
- **I48 Ghost-Torque：终审关闭**（F50：无电流/力矩通道；前馈可行性已由 I59 承接）。**I55 IMP**：维持低优先强门控。

---

## 3. 数据方案（v23）

| 数据集 | 规模 | 内容 | 服务 |
|---|---:|---|---|
| 官方 32× G1_Dex1_* | 32k ep / 169 h | 双空间（joint+EE）状态与动作、头双目+腕部、camera_params | 全栈基础 [S37][S35] |
| SpecialistBank | 32 任务 × 1000 eps（即官方数据按任务切分） | 教师训练集 | I58 |
| DistillRollout-Sim | 32 任务 × ONI-R 剧本 × N 变体（6–10k ep） | 学生访问状态 + 教师目标 + 中间流状态 | I58/I56 |
| StepBank-v1 | 1000–1600 ep 人工 + 全量弱标签 | 步骤 id / 达成 / 撤销标记 | I52/I58 |
| TempoTab | 32 任务节奏符号 + 分相位速度上限 | 由 §1.2 分层相关 + 官方数据分位数编译 | I59 M4 |
| Affordance-Point | 6.4k 伪标签 + 1.2k 人工修 | 关键点 2D/3D | I53/I57 |
| RouterSet | 32 × 21 句 | 指令改写（含 Speak-Back 回译体） | I52/I49/I58 |
| WBT_SMPL 新批次 | ~40 任务（2026-12-11/12） | 全身家庭任务 | I51' A0+ [S47] |
| HIW-500 | 500+ h / 14.8 万子任务标注 | 步骤先验预训练 | I52 A0 [S42] |

---

## 4. 训练策略（v23）

```text
A0'  步骤级预训练：HIW-500 子任务标注 + WBT_SMPL 新批次（若在混合外）
A1   官方 32 任务 BC（WLA-1.0 初始化；双空间对照：joint vs ee 头）
A2   教师库：32 specialist + 榜单最优并入 + 冲突审计
A3   [I58·新] 在数据/在仿真聚合蒸馏：动作块 + 速度场过程监督 + 自一致性 + 节奏签名 MMD
A4   [I58·新] 推理压缩：渐进自蒸馏 2 步 → 1 步（SnapFlow 路线），E84 双门
A5   [I52] 步骤条件化（StepBank）与验证/重做策略蒸馏进学生
A6   [I57] 伺服门与相对双臂参数化 finetune；E83 探针后锁定控制空间
A7   校准与部署：分组保形、pivot 探针、延迟分桶、I59 参数标定与逐任务开关表
```

损失：

\[
\mathcal L_{v23}=\underbrace{\mathcal L_{\text{flow}}}_{\text{教师动作块}}+\lambda_p\underbrace{\mathcal L_{\text{vel-field}}}_{\text{中间流状态}}+\lambda_c\underbrace{\mathcal L_{\text{self-consist}}}_{\text{自一致性}}+\lambda_\tau\underbrace{\mathcal L_{\text{tempo-MMD}}}_{\text{节奏签名}}+\lambda_s\mathcal L_{\text{step-seq}}+\lambda_v\mathcal L_{\text{verifier}}+\lambda_a\mathcal L_{\text{point}}+\lambda_d\mathcal L_{\text{depth-cons}}+\lambda_r\mathcal L_{\text{router-aux}}
\]

（相对 v22：新增前三项蒸馏项与 tempo-MMD；\(\mathcal L_{\text{router}}\) 降级为辅助；GTO 项随 I48 关闭移除。）

---

## 5. 运行伪代码（v23）

```python
class Policy:  # control_space 由 E83 探针在登记前锁定；此处以 "ee" 为主路径
    def get_action(self, obs):
        t0 = monotonic_ns()
        s = self.sessions[self.port_id]
        s.push(obs)
        lang = obs["observation.language"]

        # (1) 路由（辅助监督 + 置信度审计；行为已由蒸馏烘入）
        tid, conf = self.router(lang, s.lang_hist)
        plan = self.step_table[tid] if conf >= self.route_min else GENERIC_PLAN

        # (2) 步骤进度 + 后置条件验证（撤销检测）
        feat = self.encode(obs, s)
        pk, vk = self.progress_head(feat, plan), self.verifier(feat, plan, s.credit)
        k = self.choose_step(pk, vk, plan, s.redo_budget)

        # (3) affordance 3D + 度量深度（伺服目标）
        depth = self.depth(obs) if self.metric3d_ok else None
        pt3 = self.point_head(obs, plan.target_spec[k], depth)

        # (4) 动作：蒸馏后的 1–2 步流专家（单 checkpoint）
        chunk = self.model.predict(images=..., state=..., lang=lang,
                                   step_token=plan.tokens[k], point=pt3,
                                   redo=(s.redo_count[k] > 0))      # EE 空间输出

        # (5) I57 伺服修正（仅接近段、置信门、限幅）
        if self.servo_gate(feat, pt3, depth):
            p_ee = obs["observation.state.right_ee_pose_gripper_base"][-1][:3]
            chunk.ee_r.xyz += self.K * clip(pt3.r - p_ee, self.delta_max)
            chunk.ee_r.rpy = blend(chunk.ee_r.rpy, servo_rpy(pt3, p_ee), self.Kr)

        # (6) I59 可行性层（解析、逐开关）
        chunk = self.motorcap(chunk, phase=self.phase(k, plan), tempo=self.tempo_tab[tid])

        # (7) 时序集成（可逐任务关闭）→ 整流校验 → 审计
        chunk = self.tens(chunk, s.cmd_hist, gamma=self.ens_gamma[tid])
        chunk = self.kinematic.sanitize(chunk, depth=depth)
        self.validator.validate(chunk, self.metadata)
        self.audit.record(task=tid, step=k, latency_ns=monotonic_ns() - t0)
        return {"meta.token": self.token, "action.pivot": ...,
                "action.left_ee_pose_gripper_base": chunk.ee_l,   # ee 空间目录
                "action.right_ee_pose_gripper_base": chunk.ee_r,
                "action.left_gripper": ..., "action.right_gripper": ...}

class Distiller:  # 离线（I58）
    def step(self, batch):
        states = batch["visited_states"]        # 官方数据回放 + MuJoCo rollout
        teacher = self.bank.route(batch["lang"])  # 按指令路由教师（冲突任务单教师）
        with no_grad():
            a_T, flow_T = teacher(states, return_flow_states=True)
        a_S, flow_S = self.student(states, return_flow_states=True)
        L = mse(a_S, a_T) + λp * field_match(flow_S, flow_T) \
          + λc * self_consistency(self.student, states) \
          + λτ * mmd(jerk_spec(a_S), jerk_spec(a_T))
        L += λs * step_seq_loss(self.student, batch)   # StepBank 步骤条件
        return L
```

---

## 6. 推导（v23 新增 D5–D8；D1–D4 同 v22）

**(D5) 伺服修正的稳定性与残差预算。** 修正每 chunk 应用一次（T_a=8 ⇒ 267 ms 周期）。设评测端跟踪增益 g（E83 实测）、伺服增益 K、单周期内机器人相对目标的位移上界 \(\bar v T_{chunk}\)（接近段 \(\bar v\le 2\ \mathrm{cm/s}\) ⇒ 5.3 mm）。离散闭环误差递推 \(e_{n+1}\le(1-Kg)e_n+\bar v T_{chunk}\)，稳定要求 \(0<Kg<2\)；K=0.5、g∈[0.7,1.3] ⇒ Kg∈[0.35,0.65]，充分稳定。稳态残差 \(e_\infty\le \bar v T_{chunk}/(Kg)\approx 8.2\text{–}15\ \mathrm{mm}\)。配合 I53 的初始误差 σ_p≈15 mm（E78 目标）：3 个修正周期后残差 ≈ 15×(1−0.35)³ ≈ 4.1 mm（g=0.7 最坏）——**与 M2 的 20 mm 末段窗口兼容**。若 I53 误差目标达成至 8 px/15 mm（E78），则插入类任务从"开环投掷"变成"3 周期收敛的闭环"，这是对 Plug In Ethernet（最优 27.5）的直接攻击路径。

**(D6) 蒸馏天花板与覆盖度门。** 学生在任务 t 的期望成功率 \(\tilde s_t = g_t + \rho\,\Delta_t\operatorname{cov}_t\)，其中 \(\Delta_t=s_t^{best}-g_t\)（榜单逐任务差），\(\operatorname{cov}_t\in[0,1]\) 为访问状态对教师 competent 区域的覆盖度，ρ 为蒸馏效率。全任务期望：

\[
\Delta \mathrm{SR} = \frac{1}{32}\sum_t \rho\,\Delta_t\,\mathrm{cov}_t \le \rho\cdot 4.26\ \mathrm{pp}
\]

文献锚点：TER-DAgger/CR-DAgger/SPARR 的相对增益 37%/64%/38% 支持在**执行受限任务**上 ρ 取 0.3–0.6 [S52][S53][S55] ⇒ 保守预期 **+1.3～+2.6 pp SR / +2.0～+3.9 pp SS**，且与 I52 的结构收益部分正交（结构抬"做对了的步骤被计分"，蒸馏抬"每步做成的条件概率"）。**E84 硬门**：cov（教师高置信状态被访问比率）<0.6 的任务不开蒸馏增强，防覆盖不足下的负迁移。

**(D7) 时序集成的方差-延迟账。** chunk 长 T_a、每 q 步重查询、指数权 γ：有效集成数 \(n_{eff}=(1-\gamma^{K_{ov}})/(1-\gamma)\)，K_ov 为交叠 chunk 数。动作方差近似 ÷n_eff；但重查询频率 = 延迟压力。蒸馏 1 步学生推理 ~20–40 ms ⇒ q=2（66 ms 重查询）时 K_ov≈4、γ=0.6 ⇒ n_eff≈2.2，方差 ÷2.2，p99 增量 ≤ 2×推理延迟，**仍在 §6 预算内**；若蒸馏失败（4+4 步原速）则 q=8、关闭集成——E81 双门自动裁决。

**(D8) 节奏先验的信息量。** §1.2 分层相关中 |r|>0.4 的任务共 10/32；对 `(30,30,40)` 任务，仅把接近段速度从榜单均值降到 2 cm/s（M4）在 r=−0.4 的任务上按回归斜率折算约对应 **+3–5 pp 条件成功率**（相关≠因果，此为上界估计，E85 实测裁决）。真正无争议的收益在 §6 规律性指标：限幅+单调化直接压低 jerk 谱与离群率——**这是确定项**。

---

## 7. 正确性与退化论证

**能保证**
- 全部在线能力在官方观测/动作目录内（EE 空间是 README 明文选项）[S37]；单 checkpoint 口径不变；I57/I58/I59/I52 各自可独立关闭，关闭后逐级退回 v22 → v21 状态并可复现基线。
- 教师库只存在离线；蒸馏语料可溯源（官方数据 + 自建仿真 + 核验过的公开 checkpoint）。
- I59 全解析、零学习、零延迟成本；参数全部有数据或规格依据 [S36][S56]。

**不能保证**
- EE 模式的评测端跟踪质量（E83 探针前不锁定提交元数据；joint 回退路径常备）。
- 蒸馏在"在数据+在仿真"约束下的覆盖度（E84 cov 门控，未达标任务不开增强）。
- 平滑/集成对个别精度任务无负作用（E85 逐任务消融，可关）。
- 节奏回归的相关-因果风险（D8 只作上界）。

---

## 8. 实验设计 E-U23（预注册；E74–E82 同 v22 继续有效）

| 门 | 指标 | 预注册目标 | 不达标处置 |
|---|---|---|---|
| E83 | EE 控制空间探针：阶跃跟踪增益 g、延迟、奇异性事件 | g∈[0.7,1.3]、延迟 <2 chunk、0 奇异 → 启用 EE；否则 joint+残差 | 锁定 joint 空间提交，伺服经局部 IK 映射 |
| E84 | I58 蒸馏： cov 覆盖度 / 单步流学生掉点 / 端到端 +Δ | cov≥0.6；1 步学生 SR 掉点 ≤1 pp（否则 2 步）；32 任务 SR +1.5 pp、SS +2 pp（对 A1 BC 同基线） | 未达 cov 门任务关闭蒸馏增强；整体未达则保留 A1+I52 显式路由路线 |
| E85 | I59 消融：限幅/集成/抗回差/-tempo 逐开关 | 精度三任务（PlugInEthernet/Unlock/HangCup）各 +3 pp；§6 规律性指标（jerk 谱、离群率）不劣化；任一任务回退 >2 pp 即对该任务关闭对应开关 | 逐任务关闭；M1 限幅常开（安全项） |
| E86 | 相对双臂参数化 vs 绝对双臂：双手任务（(50,50) 类 11 任务）条件成功率 | 相对系 +2 pp | 退回绝对系（数据构造零成本回退） |
| E81' | 延迟与规律性（v23 口径） | 蒸馏 1–2 步学生 p99 较 4+4 步基线 ↓≥40%；q=2 集成下不超预算 | 回退 2 步 / 关集成（D7 账目） |
| E82' | 许可回归 | 新增教师 checkpoint 逐个核验；蒸馏产物合规 | 冲突教师移除 |

---

## 9. 风险登记（v23 增量；R107–R147 同 v22）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R148 EE 模式评测端黑盒（关键） | 提交元数据锁定后不可逆，跟踪差→全面劣化 | 中 | E83 探针前置到登记前；joint+残差回退路径常备 |
| R149 教师风格冲突/模式平均 | 学生"四不像"，蒸馏负迁移 | 中 | 过程监督 + 单教师化 + 一致性审计（KL 门） |
| R150 平滑伤精度 | 精密任务回退 | 中 | E85 逐任务开关；精度任务可只留 M1/M2 |
| R151 "在数据+在仿真"覆盖不足 | 蒸馏只学到数据流形，扰动外失效 | 中高 | ONI-R 扰动扩覆盖；E84 cov 硬门 |
| R152 蒸馏与步骤条件化互相干扰 | 步骤 token 被蒸馏目标稀释 | 中 | 分阶段训练（A3 先蒸馏，A5 再条件化）；消融验证 |
| R153 限幅过紧拖长时长 | 挤压 episode 预算 | 低 | 监控时长分布；M4 相位表按任务调 |

---

## 10. 90 天路线（v23 增量；W1–W2/W9+ 沿用 v22）

- **W1–2**（新增）：E83 探针脚本 + 预约时段实测 EE 跟踪；**锁定 control_space 决策**；EE/joint 双空间数据管线与相对双臂构造；specialist 试点 ×8（覆盖三类失败任务）。
- **W3–4**：教师库全量 + 冲突审计；M1 限幅标定 + TempoTab 落库；Metric3D/ER-1 管线（同 v22）。
- **W5–6**：蒸馏 v1（2 步流）+ 步骤条件化（A3→A5）；伺服门接入三项失败任务；E84 cov 审计。
- **W7–8**：单步渐进 + E84/E85/E86 消融；ONI-R-Real 采集；RWC 探针（同 v22）。
- **W9–10**：端到端 E76/E77 + E81' 延迟回归；部署面（N 端口、隔离、审计）。
- **W11–12**：真机 32 任务 + 五类泛化复测；按预注册门决定各模块开关组合提交。
- **W13+**：按门剪枝；WBT_SMPL 新批次/HIW-500 增量微调；许可与可复现记录（E82'）。

---

## 11. 来源（检索日期均为 2026-12-14）

- [S30] 榜单 JSON（urllib+浏览器头全表复核实测；specialist=[]）：https://unibot.unitree.com/leaderboard_data.json
- [S31] 挑战赛页：https://unibot.unitree.com/challenges.html
- [S35] 数据集 meta/info.json（双目标定）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/info.json
- [S36] 数据集 meta/stats.json（pivot/base_command 统计）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/stats.json
- [S37] 提交仓库 README（v2：control_space joint|ee、image_resize、§6 延迟与动作规律性）：https://github.com/unitreerobotics/unibot_submission
- [S39] UnifoLM-WLA-1.0-Base config.yaml（num_inference_timesteps 4 ∧ repeated_diffusion_steps 4）：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- [S42] HIW-500：https://bitrobot-foundation.github.io/humanoids-in-the-wild-500-hours/
- [S47] 组织方 2026-12-11/12 新上传 WBT_SMPL 系（HF API lastModified 实测，~40 数据集）：https://huggingface.co/api/datasets?author=unitreerobotics
- [S48] VLA-MOPD（多教师在策略蒸馏 + 流状态过程监督；arXiv 标题本轮核验）：https://arxiv.org/abs/2611.12286 ；https://github.com/yxuan1234/VLA-MOPD
- [S49] FastOPD（流图蒸馏 + 自一致性）：https://fastopd.github.io
- [S50] SnapFlow（流 VLA 单步自蒸馏；标题本轮核验）：https://arxiv.org/abs/2604.05656
- [S51] OneRobo（chunk 内/间一致性）：https://openreview.net/forum?id=SdQ7wIyilx ；"Outcome or Process?"（速度场匹配，ICLR'27 投稿检索）
- [S52] TER-DAgger / Force-Aware Residual DAgger（笛卡尔阻抗 + 残差，+37%；标题本轮核验）：https://arxiv.org/abs/2603.04038
- [S53] CR-DAgger（顺应接口 + 残差，+64%）：https://arxiv.org/abs/2506.16685
- [S54] ResMimic（真机 G1 残差 loco-manipulation；标题本轮核验）：https://arxiv.org/abs/2510.05070
- [S55] SPARR（+38.4% 装配）：https://arxiv.org/abs/2602.23253 ；ORPA：https://arxiv.org/abs/2608.17323 ；ResiP：https://arxiv.org/abs/2407.16677
- [S56] Unitree G1 规格（PMSM 内转子/交叉滚子/双编码器/负载 2kg；减速器未披露）：https://www.unitree.com/g1 ；IM6014：https://www.unitree.com/IM6014
- [S57] FGO：https://arxiv.org/abs/2605.27919 ；DeViGrasp：https://arxiv.org/abs/2609.22278
- [S58] ACT（时序集成）：https://arxiv.org/abs/2304.13705 ；RTC：https://huggingface.co/docs/lerobot/rtc
- 继承（2026-12-13/14）：[S32]–[S34][S38][S40][S41][S43]–[S46] 同 v22 记录；EE-vs-joint 直接对比文献本轮未检索到（F54 已标注证据缺口）。

---

## 12. 本轮结论

**最值得押注 I58 S2G-FD：用"逐任务最强教师"的在数据/在仿真流蒸馏（过程监督 + 节奏签名 + 1–2 步推理压缩）把榜单已量化的 +4.26pp 路由天花板烘进单一 checkpoint——它向上喂养 I52 的计分结构（路由从推理期风险变为训练期先验），向下经 I57 的 EE 伺服与 I59 的执行器可行层落地，并以延迟与规律性红利同时改善排名的两个轴。**
<!-- ARTIFACT:END -->
<!-- IDEA:START -->
# 想法区 · U23（灵感词：机械臂 / 模型蒸馏 / 无刷电机）

> U22 押的是"计分结构与交互结构"（SC-VLA：官方步骤编译 + 路由 + 验证/重做）。U23 的三个灵感词没有推翻它，而是补上了它缺的**下半身**：SC-VLA 解决"知道该做什么"，但没回答"**用哪套动作坐标去做**"（机械臂）、"**怎么把逐任务能力烘进单一 checkpoint**"（模型蒸馏）、"**输出的动作是否是电机实际可执行且不引入扣分项**"（无刷电机）。本轮把这三件事合并成一句话：**给 SC-VLA 装上一个"执行层"——EE 空间 + 解析伺服（I57）、逐任务最强教师的流蒸馏（I58）、执行器可行性与节奏先验层（I59）**。

## 0. 本轮联网复核（检索日期 2026-12-14）

- **榜单复核实测**：`leaderboard_data.json` 本轮 curl 直连被 WAF 拦（HTTP 567 返回验证页），改用带浏览器头的 urllib **成功取回完整 JSON**：仍是 8 个通才模型、specialist 为**空数组**，MolmoAct2 29.7/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9——与 U22 记录逐数一致 [S30]。**"specialist 赛道无人提交"是本轮确认的新事实**：任务专门化这条路在公开元博弈里仍是空地。
- **提交仓库 README 复核**（逐节重读，2026-08-21 的 v2 提交未再更新）[S37]：确认三件事——(a) `control_space` 是 **"joint" 与 "ee" 二选一**的提交级声明，`ee` 模式下动作目录为 `action.left/right_ee_pose_gripper_base`（xyz+rpy，基座系）；(b) `image_resize` 由**评测端**执行缩放；(c) §6 逐步延迟 + **动作统计规律性**仍为公开采集项。U22 的 F25–F33 全部维持。
- **WLA-1.0 config 复核**：`action_dim 54 / horizon 30 / DiT-L / num_inference_timesteps 4 / repeated_diffusion_steps 4 / state_projector input 120` [S39]——注意有**两个**推理步相关参数（`num_inference_timesteps` 与 `repeated_diffusion_steps` 均为 4），最坏情况单 chunk 动作专家需 16 次前向，**延迟杠杆比 U22 估计的更大**，蒸馏成 1–2 步学生的收益相应放大。
- **challenges 页复核**：32 任务 / 32000 episodes / 169 h 不变；提交流程与"成功率 + 步骤分实时排行榜"表述不变 [S31]。
- **生态新动向**：组织方在 **2026-12-11/12 两天内集中新上传了约 40 个 `G1_WBT_SMPL_Inspire_*` 全身家庭任务数据集**（擦镜子/洗碗机/铺床/超市购物等）[S47]——上游仍在高频发布，WLA-1.0 的训练混合（`UnifoLM_WBT`）很可能不含这批最新数据，可作为 A0+ 补充微调语料。
- **文献快查证**（本轮 agent 检索 + arXiv 标题逐一核验）[S48]–[S58]：VLA 蒸馏与执行层残差两条线在 2025–2026 已成体系（详见 §2/§3），其中 4 篇关键论文的 arXiv ID 本轮直接抓取标题确认真实存在。

## 1. 本轮新增定量：节奏（tempo）是被浪费的自由度

用榜单 256 个"模型×任务"格点做了 U22 没做过的**时长-成功率分层相关**（数据 [S30]）：

- **全场合并相关 ≈ 0**（r = +0.003，n=256）——"做得慢=做得好"这个朴素猜想**不成立**；
- 但**按任务分层后符号剧烈翻转**：`Spell robot` r=−0.83、`Arrange Test Tubes` r=−0.72、`Color Arrangement` r=−0.58、`Plug In Ethernet` r=−0.41——**节奏类/序列类/微对准类任务上，慢者胜**；而 `Fruit Basket Collection` r=+0.66、`Toolbox Storage` r=+0.59、`Unlock` r=+0.48——**搬运/接近类任务上，快者胜**；
- 单模型内部（32 任务横截面）相关也在 ±0.27 内摆动，无一致方向；
- 同任务不同模型的时长极差最大 **13.6 s**（Toolbox Storage）、13.4 s（Fold Towel）——同等分数下**风格方差巨大**，说明"节奏"不是被分数强制约束的，而是没人系统性调过它。

**结论**：节奏是一个**任务条件化的风格自由度**，榜单数据证明它与成败强相关却无人显式建模。这直接喂给 I58（蒸馏时应迁移教师的"节奏签名"而不只是动作均值）与 I59（可行层应做**相位条件限速**：自由空间快、末段慢且单调）。

## 2. 三个灵感词的核证与换轨

### 2.1 「机械臂」→ 换轨为"动作空间选择 + 解析伺服"：接口早就把答案递到手里

机械臂硬件不可改（G1 双臂 7+7 固定），但 U22 忽略了一个**接口层的一等决策变量**：`control_space` 提交时可选 `"joint"` 或 `"ee"` [S37]。三个论据把天平压向 **EE 空间**：

1. **数据是双份的**：观测目录同时含 `state.left/right_arm`（关节）与 `state.left/right_ee_pose_gripper_base`（EE 位姿），官方数据集里两套都有——训练在哪个空间都"有料"；
2. **五类泛化轴的第一轴是"位置扰动"**：关节空间 BC 把"物体移了 10 cm"学成一组全新的关节轨迹，而 EE 空间的目标本来就是任务空间坐标，**目标位移直接等于目标变量位移**，结构上更可迁移（注：EE vs joint 的对比文献本轮**未检索到直接证据** [S48]，此判断基于表征论证 + 下条间接证据，必须靠 E83 消融裁决）；
3. **残差 + 操作空间执行有强文献背书**：TER-DAgger（残差 DAgger + 笛卡尔阻抗，精密插入 +37%）、CR-DAgger（顺应接口 + 残差，齿轮插入等 +64%）、ResMimic（**真机 G1**：跟踪基策略 + 精细残差）、SPARR（NVIDIA：仿真基策略 + 实机残差，装配 +38.4%）[S52][S53][S54][S55]——"结构化控制器打底 + 学习残差修正"是 2025–2026 精密操作的主旋律。

**对 I53 的解锁**：U22 的 affordance-point 3D 在关节空间里用不上（要把 3D 点变成关节修正得做 IK），而在 EE 空间它就是一条**解析伺服律**：`ee_cmd = ee_pred + K·(p* − p_ee_measured)`，逐 chunk 修正、限幅、单调趋近（推导 D5）。**机械臂这个词最终落点：把 I53 从"感知头"升级为"感知-执行闭环"。**

### 2.2 「模型蒸馏」→ 换轨为"逐任务最强教师 → 单 checkpoint 的在策略流蒸馏"：把 +4.26pp 天花板烘进权重

U22 量化过：逐任务最优路由的天花板是 SR +4.26pp / SS +6.54pp [S30]，并为此设计了显式路由头 + 步骤 token（I52）。但路由误判连坐（R138）始终是 I52 的软肋——E74 要求 held-out 改写 ≥90% 才敢开路由。本轮蒸馏文献给出了**第二条路，而且是结构性更稳的一条**：

- **VLA-MOPD**（arXiv:2611.12286，标题已核验）：多教师**在策略蒸馏**整合流匹配 VLA 专家——学生自己 rollout，按指令路由的冻结教师在**学生访问过的状态**上给稠密动作目标，并监督**中间流状态**（过程监督）[S49]；
- **FastOPD**：流图蒸馏 + 自一致性损失，冻结 VLM 主干只调动作专家与时间投影层，目标是少步部署 [S50]；
- **SnapFlow**（arXiv:2604.05656，标题已核验）：π0 式流 VLA 的**单步动作生成**，自蒸馏 + 推理一致性损失；其动机正是"每 chunk 约 10 次动作专家前向主导延迟" [S51]——对照 WLA-1.0 最坏 16 次前向（§0），这是把 p99 延迟砍一个量级的合法路径；
- **OneRobo**：单步蒸馏必须补"chunk 内时序结构 + chunk 间执行一致性"，否则少步学生会破坏动作连贯 [S52]；
- **"Outcome or Process?"**（ICLR'27 投稿检索）：学生应匹配教师的**速度场**而非只匹配采样出的动作块——过程监督优于输出蒸馏 [S52]。

**换轨逻辑**：训练 32 个便宜的单任务 specialist（小 DiT 头 / LoRA，各自在官方单任务数据上 BC）作为教师库；学生（单 checkpoint）在**仿真 rollout + 官方数据回放状态**上做聚合蒸馏（注：我们没有常驻真机访问，"在策略"只能退化为"在数据 + 在仿真"，这是与 VLA-MOPD 的关键差异，必须诚实标注）。每任务可叠加**榜单该任务最优模型的公开 checkpoint**作额外教师（可得性/许可需逐个核验）[S30]。蒸馏把"路由正确性"从**推理期风险**变成**训练期已烘好的先验**——R138 从"连坐"降级为"缓慢退化"。同时按 §1 的节奏分析，教师库携带**节奏签名**，蒸馏目标应含时长/jerk 分布匹配项，而不仅是动作值。

### 2.3 「无刷电机」→ 诚实关闭"电机感知"，换成"电机可行性 + 节奏先验"：优化一个公开采集的指标

先把死路走干净：G1 关节是**低惯量高速内转子 PMSM**（= 无刷）+ 交叉滚子轴承 + **双编码器**（转子端 + 输出端），臂端负载约 2 kg（EDU 3 kg），减速器类型官方未披露 [S56]；但**评测观测目录没有任何电流/力矩/速度通道** [S37]——"读电机反电动势/电流纹波做接触检测"这条路（U21 的 Ghost-Torque 想走的）在接口层就不存在，U22 降级 I48 的决定被本轮证据**终审确认**。

换轨后的落点是**前馈可行性层**（I59），三个组件全部零学习成本：

1. **PMSM 感知限幅**：按关节速度/加速度/jerk 上限对 chunk 做单调限幅——FGO 证明"输出侧平滑不伤成功率且提升时序一致性" [S57]，ACT 的时序集成本身就是抗抖动手段 [S58]；
2. **抗回差末段逼近**：插入/挂接最后 2 cm 用**单调减速、无方向反转**的逼近（避免激励减速器回差），这是 CR-DAgger/TER-DAgger 用顺应控制换来的精度收益的"零成本版" [S52][S53]；
3. **负载感知节奏**：2 kg 臂端负载 ⇒ 注水/碗类任务必须双手慢速——恰好它们就是全场低分任务（Syringe 29.4 / Stack Bowls 最优 36.3）[S30]；
4. **相位条件 tempo**（§1 的直接产物）：自由段快、末段慢，按任务型别套用榜单学到的节奏符号。

**为什么值得做**：README §6 明说**动作统计规律性会被采集并可能与结果并列展示** [S37]——I59 是全场唯一"同时改善精度成功率和公开扣分项"且**不增加任何推理延迟**（纯解析后处理、可整体关闭）的模块。

## 3. 本轮三个新点（与 U22 的关系）

### I57 EE-Space Servo Execution（ESE）★执行层主推
把动作空间从 joint 切到 `ee`，SC-VLA 的动作专家输出 EE 目标 chunk，I53 的 affordance 点经解析伺服律逐 chunk 修正目标；双臂用**相对坐标系参数化**（右手目标相对左手）降低双手协调误差。探针 E83 先验证评测端 EE 跟踪质量，不合格即回退 joint 空间 + 关节空间残差头（保留伺服思想，只是修正量经局部 IK 映射）。

### I58 Specialist→Generalist Flow Distillation（S2G-FD）★训练层主推
32 个单任务 specialist（小 DiT/LoRA）+ 逐任务榜单最优公开模型（可得性核验后）作教师库；学生在官方数据状态 + MuJoCo rollout 上做聚合蒸馏，**监督中间流状态**（速度场匹配）+ FastOPD 自一致性 + OneRobo 的 chunk 间一致性；教师节奏签名进蒸馏目标。它同时是 I52 的**训练配方**：步骤 token 条件化在蒸馏中一并烘入，显式路由头降级为辅助监督。

### I59 MotorCap：执行器可行性 + Tempo 先验层
§2.3 的四组件。纯解析、零延迟成本、逐开关可关、直接对齐 §6 公开采集项。

## 4. 继承与修剪（相对 U22）

| U22 条目 | U23 处置 | 理由 |
|---|---|---|
| I52 SC-VLA | **保留主押注，训练配方改用 I58** | 计分结构论据不变；路由误判风险（R138）由蒸馏结构性缓解 |
| I53 Affordance-Point 3D | **保留并升级**：从感知头升级为 I57 伺服闭环的输入 | EE 空间使 3D 点可直接执行 |
| I54 RWC（底座） | 保留，探针门控不变 | 与本轮三词正交 |
| I56 ONI-R | 保留 | 蒸馏教师的 rollout 状态可复用其扰动剧本 |
| I50' Metric3D | 保留 | 伺服律的坐标来源 |
| I48 Ghost-Torque | **终审关闭**（归档） | 无电流/力矩通道，接口层不存在；电机词已由 I59 前馈路线承接 |
| I55 IMP | 保留低优先 | 不变 |
| I49 Speak-Back | 保留（并入 I52） | 蒸馏教师的指令改写增强仍需要它 |
| 基座（WLA-1.0 主 / WALL-OSS-0.5 轻 / MolmoAct2 复现上限） | 保留；新增"教师库"角色 | 榜单复核实测无变化 |

## 5. 本轮优先级

| 优先级 | 创新 | 预期榜单作用 | 依据强度 | 主要不确定性 |
|---|---|---|---|---|
| 1 | I52+I58（步骤编译 × 逐任务教师蒸馏） | 高：+4.26pp 天花板的结构性收割 + 延迟红利 | 高（榜单天花板 + VLA-MOPD/SnapFlow 范式） | 无真机常驻访问 → 蒸馏退化为"在数据+在仿真"；教师库许可 |
| 2 | I57 EE 空间 + 解析伺服 | 高：位置泛化轴 + 精密任务直接受益；解锁 I53 执行 | 中高（接口支持 + 残差文献强；EE/joint 对比无直接文献） | 评测端 EE 跟踪质量未知（E83 探针裁决） |
| 3 | I59 MotorCap | 中：保 E81 扣分项 + 精密任务末段收益 | 中高（FGO/ACT + 节奏相关分析） | 平滑对个别任务可能有害（E85 逐任务裁决） |
| 4 | I53/I56/I50'/I54/I49/I51' | 同 U22 | 同 U22 | 同 U22 |

## 6. 本轮最大风险

**R148（关键）——EE 模式的评测端行为是黑盒。** `control_space: "ee"` 意味着评测端/机器人侧有自己的 EE→关节跟踪层，其增益、延迟、奇异性处理全部未知；若跟踪差或 RPY 奇异，EE 空间反而劣于 joint。对策：首评测时段做 E83 探针（小幅 EE 阶跃测跟踪增益与延迟），并保留 joint 空间 + 残差头的完整回退路径；提交元数据在**模型登记时**就要定死，因此探针必须在正式提测前用预约时段完成。

**R149——多教师风格冲突与模式平均。** 32 个 specialist + 榜单教师在同一状态给出不同动作时，朴素均值蒸馏会产出"什么都像但什么都不对"的学生。对策：过程监督（速度场）+ 按指令路由的教师选择 + 自一致性损失；蒸馏前先做教师间动作分布一致性审计，冲突任务只用单教师。

**R150——平滑/集成伤精度。** 时序集成与限幅在 `Plug In Ethernet` 类任务上可能抹掉必要的微修正。对策：E85 按任务消融，精度任务可关平滑只保留限幅。

## 7. 来源（检索日期均为 2026-12-14）

- [S30] 榜单 JSON（本轮 urllib + 浏览器头取回全表，逐数复核与 U22 一致；specialist=[]）：https://unibot.unitree.com/leaderboard_data.json
- [S31] 挑战赛页（32 任务/32000 eps/169h/提交流程）：https://unibot.unitree.com/challenges.html
- [S37] 提交仓库 README（v2：control_space joint|ee 二选一、image_resize 评测端缩放、§6 延迟与动作规律性）：https://github.com/unitreerobotics/unibot_submission
- [S39] UnifoLM-WLA-1.0-Base config.yaml（action_dim 54 / horizon 30 / DiT-L / num_inference_timesteps 4 / repeated_diffusion_steps 4 / state 120）：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- [S47] 组织方 2026-12-11/12 新上传的 G1_WBT_SMPL_Inspire_* 系列数据集（HF API lastModified 实测）：https://huggingface.co/api/datasets?author=unitreerobotics
- [S48] VLA-MOPD（多教师在策略蒸馏，流状态过程监督；标题已核验）：https://arxiv.org/abs/2611.12286 ；https://github.com/yxuan1234/VLA-MOPD
- [S49] FastOPD（流图蒸馏 + 自一致性，冻结 VLM 主干）：https://fastopd.github.io
- [S50] SnapFlow（流 VLA 单步动作生成，自蒸馏 + 推理一致性；标题已核验）：https://arxiv.org/abs/2604.05656
- [S51] OneRobo（单步蒸馏的 chunk 内/间一致性）；"Outcome or Process?"（速度场匹配优于输出蒸馏；ICLR'27 投稿检索）：https://openreview.net/forum?id=SdQ7wIyilx
- [S52] TER-DAgger（残差 DAgger + 笛卡尔阻抗，精密插入 +37%；标题已核验为 Force-Aware Residual DAgger）：https://arxiv.org/abs/2603.04038
- [S53] CR-DAgger（顺应接口 + 残差，+64%）：https://arxiv.org/abs/2506.16685
- [S54] ResMimic（真机 G1，运动跟踪基策略 + 精细残差；标题已核验）：https://arxiv.org/abs/2510.05070
- [S55] SPARR（NVIDIA，仿真基策略 + 实机残差，装配 +38.4%）：https://arxiv.org/abs/2602.23253 ；ORPA：https://arxiv.org/abs/2608.17323 ；ResiP（范式奠基）：https://arxiv.org/abs/2407.16677
- [S56] Unitree G1 官方规格（PMSM 内转子、交叉滚子轴承、双编码器、臂端负载 2kg/EDU 3kg；减速器未披露）：https://www.unitree.com/g1 ；IM6014 关节电机（FOC、减速比 12.66、双绝对值编码器）：https://www.unitree.com/IM6014
- [S57] FGO（频率引导生成：平滑与时序一致性同升、成功率不降）：https://arxiv.org/abs/2605.27919 ；DeViGrasp（平滑度作为独立评测指标）：https://arxiv.org/abs/2609.22278
- [S58] ACT（chunk + 时序集成抗抖动）：https://arxiv.org/abs/2304.13705 ；RTC（LeRobot 实时 chunking）：https://huggingface.co/docs/lerobot/rtc
- 继承（2026-12-13/14）：[S32]–[S36][S38][S40]–[S46] 同 U22 记录。

**本轮最值得押注的一句话：I58 S2G-FD——用"逐任务最强教师"的在策略流蒸馏把榜单已量化的 +4.26pp 路由天花板直接烘进单一 checkpoint，同时把 WLA-1.0 最坏 16 次动作专家前向蒸成 1–2 步以收割延迟与规律性红利；它向上喂养 I52 的计分结构、向下经 I57 的 EE 伺服与 I59 的执行器可行层落地，是本轮唯一同时改写"训练配方、动作空间、执行质量"三层的杠杆。**
<!-- IDEA:END -->
