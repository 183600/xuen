<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 桌面泛化操作 / 泛化测量 / 消融驱动）· 迭代轮 8

**本轮随机灵感词**：抗干扰、灵巧操作、6D位姿估计（本灵感词组循环第 1 轮，项目累计第 8 轮）

## 0. 本轮先核实赛事：检索摘要与关键新事实

全部检索日期 2026-12-05。官网可达：32 任务 / 32000 episodes / 169h / 按平均成功率+步骤分综合排序；**榜单仍「Coming Soon」**（头部方案分析只能依赖二手口径，保留为假设 H1）；提交仓库仍 7 stars / 2026-08-21。本轮重大增量：**数据集 32 任务全名单与数据卡片曝光**，直接改写两个技术前提（F23/F24），并核实 2025-2026 文献（F25-F28）。

| # | 事实 | 来源 |
|---|---|---|
| F23 | 官方观测为 **4 路纯 RGB**（cam_left/right_high + cam_left/right_wrist，480×640@30fps），**无深度流**；数据卡片进一步明示：**头部双相机是已校正立体对（head_stereo_left/right, rectified）** → 纯 RGB 输入下可本地做被动立体度量深度；数据集另含 state_d435（头部相机位姿）但提交接口未提供 | HF G1_Dex1_HangCup 数据卡片 / unibot_submission README §2 |
| F24 | 32 任务全名单曝光（G1_Dex1_* 前缀），大量**接触丰富/高精度**任务：ZipUp、Unlock、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、RemovePinnedNote、FoldTowel、StackBowls、PaperCupStacking、ArrangeTestTubes、HangCup 等；**末端 Dex1 夹爪仅 1 维开度（5.5→0.0）**，无多指独立控制；动作空间含腕部 3-DoF（wrist yaw/roll/pitch）与双臂 7-DoF | HF UniBot-V1 collection（32 items）/ 数据卡片 Hand Convention / README §3 |
| F25 | OMNI-PoseX（2026-04）：开放词汇 6D 位姿基础模型，SO(3)-aware reflected flow matching 位姿预测，解耦物体理解与几何旋转推理，轻量多模态融合，**含系统级机器人抓取集成验证**——开放世界 RGB 6D 位姿已有可用基础模型 | arXiv:2604.02759 |
| F26 | 抗干扰数据策略已有成熟先验：WorldAug（2026-11）：物理世界随机化+受控扰动增广演示；ReViSE（2026-12）：专家干预→纠错视觉监督迭代改进；Regularized Online Residual RL for High-Dimensional Action Chunks（2026-12）：残差 RL 直接修正动作块（承接 B1671） | arXiv:2611.40282 等 |
| F27 | 立体深度基础模型已实时化：FoundationStereo（2025-01，零样本立体匹配）→ Fast-FoundationStereo（2025-12，实时零样本）——F23 的立体旁路在延迟预算内可行 | arXiv 检索（标题确认） |
| F28 | 位姿估计精度→抓取成功率的定量关系已有基准研究（2026-02）；无纹理物体泛化位姿（Planar-based Gaussian Splatting，2026-09）、不确定性感知深度修复 UA-Depth（2026-11）为 F25 提供精度/鲁棒性参照 | arXiv 检索（标题确认） |

赛道维持 Iter5 重锚定结论（桌面泛化操作、单模型多任务、真机、无人在回路），本轮不修正方向。

## 1. 承接瓶颈 + 本轮三个「无主之地」

Iter7 六条瓶颈中，「有测量无优化」「有本地指标无官方代理」「有观测泛化无动力学泛化」已由 B1671/1672/1673 承接。本轮三个灵感词揭示的缺口：

1. **有「隐式感知」无「几何锚点」**：通才 VLA 端到端吃 RGB，对物体 SE(3) 的理解是隐式的——这恰是「未见物品（A3）+位置变化（A1）」两轴亏损的最可能来源（H1：榜首 <30% 的瓶颈在感知-几何层，非策略层）。F23 的已校正立体对 + F25 的开放世界位姿基础模型，使**显式 6D 物体位姿作为 VLA 的几何锚点**首次在 UniBot 约束下（纯 RGB、延迟预算）可行。
2. **有「任务清单」无「接触模式分类学」**：F24 曝光的任务名显示约半数是接触丰富任务（插/拉/折叠/倒/叠），其成功率瓶颈不在抓取泛化而在**接触状态估计与阶段内修正**；而官方无 F/T 传感接口、Dex1 仅 1-DoF——「灵巧操作」的正确落点是**腕部精度 + 阶段门控 + 双臂相位协调**，不是手指内操作（后者被 F24 直接物理证伪）。
3. **有「干扰检测」无「世界状态重估」**：B1614 检测到干扰后的三响应协议，隐含假设「世界状态未变」；但人为干扰的典型效应是**碰移目标/干扰物体**——继续执行原轨迹=必败。抗干扰的真难点是「干扰后位姿重估」而非「避让」，这把「抗干扰」与「6D位姿」两个灵感词焊成一条闭环主线。

## 2. 三个灵感词的落点

- **6D位姿估计 → IP-B1681 Stereo6D 旁路**：已校正立体对（F23）→ Fast-FoundationStereo 级实时深度（F27）→ 开放词汇检测 + OMNI-PoseX 级 6D 位姿（F25）→ **异步感知旁路**：利用 B1653 块内开环执行的时间窗并发跑感知，热路径（get_action）零等待；位姿以 (a) 几何 token 注入 VLA、(b) ee 模式下 SE(3) 残差修正两种方式生效；带不确定性门控（σ 大则降级不修正，保证「不伤害基线」）。
- **灵巧操作 → IP-B1682 ContactRichStack**：把 32 任务按接触模式聚为 5 簇（peg-in-hole / 变形体 / 液体散粒 / 堆叠 / 悬挂），共享 VLA 骨干 + 簇级低秩适配（单模型内按指令路由，合规通才）；**分阶段变步长块执行**（自由空间 T_a=8，接触阶段短块高频修正，兜底「零幅等待」技巧）；接触状态视觉估计（对齐误差、闭合进度）作为附加观测；B1615 双臂主从角色分配 + 相位同步。
- **抗干扰 → IP-B1683 DisturbSense 闭环**：B1614 检测 → **B1681 位姿重估**（受影响物体优先刷新）→ B1671 RL 响应选择器 → 恢复验证，四段闭环；数据侧 B1652 新增 WorldAug 式受控扰动回放源 + ReViSE 式纠错监督（F26）；GenBench-5A A4/A5 轴 ΔSR 做「检测延迟/重估误差/选择错误」三因子归因。

**修剪清单（含理由）**：不新增「手指内操作/in-hand」——Dex1 仅 1-DoF，物理不可能（F24 证伪）；不新增「RGBD 位姿方法直接移植（FoundationPose/SAM-6D）」——官方接口无深度流（F23），立体路线替代；不新增「每任务独立专家」——通才赛道单模型约束；不新增「头部主动视觉」——提交接口无头部控制通道。沿用 Iter7 休眠区与待解锁项（B1654 榜单后案例库继续休眠）。

## 3. 创新点清单（动机/差异/可行性/资源/步骤/风险）

| 点 | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1651 DropRecover | 承接 Iter7 | 接入 B1683：掉落后触发 B1681 重估目标物体位姿再恢复 | 高 | 已立项 | 恢复前插位姿刷新 | 同 Iter7 | **主线·最值得押注（合流）** |
| IP-B1652 CoCreateDataEngine | 承接 Iter7 | 新增受控扰动回放源（F26）+ 任务簇平衡采样 | 中高 | 已立项 | 扰动采集协议落地 | 同 Iter7 | **主线** |
| IP-B1653 EvalServiceBlueprint | 承接 Iter7 | 块内时间窗正式让渡给 B1681 旁路（旁路调度契约） | 高 | 已立项 | 旁路调度接口定稿 | 同 Iter7 | **底座** |
| IP-B1661 GenBench-5A | 承接 Iter7 | A4/A5 归因升级为三因子分解 | 高 | 已立项 | 归因协议落地 | 同 Iter7 | **主线** |
| IP-B1662 AblateFirst | 承接 Iter7 | 新增消融：关立体深度 / 关位姿修正 / 关门控 | 高 | 已立项 | 三消融位入表 | 同 Iter7 | **方法学** |
| IP-B1663 NoveltyMap | 承接 Iter7 | 新增 F23-F28 映射 | 高 | 0.5 人周 | 更新映射表 | 同 Iter7 | **支撑** |
| IP-B1671 RL-FT | 承接 Iter7 | 干扰响应选择器状态加入位姿重估结果；残差 RL 先验（F26） | 高 | 已立项 | 状态空间扩 6 维 | 同 Iter7 | **主线** |
| IP-B1672 CredEval | 承接 Iter7 | UniScore 延迟预算正式为旁路预取深度/等待上限定标 | 高 | 已立项 | 预算条目化 | 同 Iter7 | **核心基建** |
| IP-B1673 OpenSim2Real | 承接 Iter7 | **修正**：开源平台相机改为「双高位（立体校正配对）+ 双腕」复刻官方构型（Iter7 误设为 D435×2） | 高 | 已立项 | 相机配置勘误 | 同 Iter7 | **验证通道** |
| **IP-B1681 Stereo6D 旁路** | 有隐式感知无几何锚点 | 官方立体对→本地度量深度→开放世界 6D 位姿（OMNI-PoseX 级）→异步旁路+几何注入/SE(3) 残差修正+不确定性门控；榜单未见公开方案做此（H1 边界内表述） | 高（F23/F25/F27 全链路先验） | 2 人周 + 1×A100 级 GPU | ①立体标定与深度验证 ②位姿模型选型/蒸馏 ③旁路调度 ④几何注入两模式 ⑤门控与降级 | 弱纹理/反光物体立体失效；头部外参动态性待真机确认 | **新增·主线** |
| **IP-B1682 ContactRichStack** | 有任务清单无接触分类学 | 5 簇分类学 + 簇级 LoRA 单模型路由 + 分阶段变步长块 + 视觉接触状态估计 | 中高（F24 任务名支持聚类；变块合法性待验证） | 2 人周 | ①任务簇标注 ②簇头微调 ③阶段门控 ④run_client 验证变块 | 变长块可能违反 §3 声明（兜底：零幅等待）；步骤分计步口径未明 | **新增·主线** |
| **IP-B1683 DisturbSense 闭环** | 有干扰检测无世界重估 | 检测→重估→决策→恢复验证四段闭环；「重估」是本方案独有段 | 高（B1614/B1681/B1671 全部在册） | 1.5 人周 | ①四段状态机 ②重估触发契约 ③三因子归因 ④消融 | 重估延迟错过响应窗口（缓解：先冻结后重估并行） | **新增·最值得押注** |
| IP-B1613/14/15/16 | 承接 Iter7 | B1614 升级为 B1683 的 S1 段 | 高 | 已立项 | 同 Iter7 | 同 Iter7 | **深化** |
| IP-B1654 榜单后案例库 | 待解锁 | — | — | 0 | 解锁即启动 | — | **待解锁** |
| 「in-hand 操作 / RGBD 方法移植 / 每任务专家 / 头部主动视觉」 | F23/F24 先验 | — | — | — | — | — | **修剪·不做** |

## 4. 本轮最大风险（一句话）

最大风险：B1681 立体深度在官方任务典型物品（试管、金属充电器、透明杯）上的弱纹理/反光失效，可能让 6D 位姿锚点在最需要的任务上最不可靠——须以「不确定性门控 + 单目度量深度降级（UA-Depth 级）+ 拒绝修正保底」三层防御保证「最坏不伤害基线」，并用 F28 基准协议先标定「位姿精度—抓取容差」关系再决定修正幅度。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter8 产物：UB-P-JED-R-GA-S6D（Stereo6D 感知旁路 + ContactRichStack 灵巧操作栈 + DisturbSense 抗干扰闭环，叠加于 UB-P-JED-R-GA-RLO）

> 承接 UB-B16-Iter7 的 UB-P-JED-R-GA-RLO（RL-FT 确定性技能微调 + CredEval 官方代理指标 + OpenSim2Real 开源验证）。本轮三词落点：**IP-B1681 Stereo6D**（6D位姿估计→立体深度+开放世界位姿旁路）、**IP-B1682 ContactRichStack**（灵巧操作→接触模式分类学+分阶段变步长）、**IP-B1683 DisturbSense**（抗干扰→检测-重估-决策-恢复四段闭环）。迭代而非重建：B1651-53、B1613-16、B1661-63、B1671-73 全部保留并合流。全系统回归基线不变：六层全关退化为「微调 VLA + 固定 T_a 块执行」。

## 0. 事实底座（检索日期均为 2026-12-05）

F1-F22 同 Iter7。本轮新增：

| # | 事实 | 来源 |
|---|---|---|
| F23 | 官方观测 4 路纯 RGB（左右高位 + 左右腕，480×640@30fps），无深度流；数据卡片明示头部双相机为**已校正立体对**（rectified）；数据集含 state_d435 但提交接口未提供 | HF G1_Dex1_HangCup 数据卡片；unibot_submission README §2 |
| F24 | 32 任务全名单（G1_Dex1_*）：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine；Dex1 夹爪 1 维开度（5.5→0.0，open→close）；腕部 3-DoF、双臂 7-DoF | HF UniBot-V1 collection；数据卡片 Hand Convention；README §2/§3 |
| F25 | OMNI-PoseX：开放词汇 6D 位姿基础模型，SO(3)-aware reflected flow matching，解耦物体理解与旋转推理，轻量多模态融合，系统级抓取集成验证 | arXiv:2604.02759 |
| F26 | WorldAug：物理世界随机化+受控扰动增广（arXiv:2611.40282，2026-11）；ReViSE：专家干预→纠错监督（2026-12）；Regularized Online Residual RL for High-Dimensional Action Chunks（2026-12） | arXiv 检索确认 |
| F27 | FoundationStereo（2025-01，零样本立体匹配）→ Fast-FoundationStereo（2025-12，实时零样本） | arXiv 检索（标题确认） |
| F28 | 「位姿估计与重建对抓取成功率影响的基准」（2026-02）；无纹理物体泛化位姿（Planar-based 3DGS，2026-09）；UA-Depth 不确定性感知深度修复（2026-11） | arXiv 检索（标题确认） |

**假设 H1（承接 Iter7，本轮仍无法独立核实）**：榜单头部成功率 <30%，瓶颈主要在 A1/A3/A4 轴（位置/未见物品/干扰物）与感知-几何层。

## 1. 三个灵感词落点与架构增量

```
感知旁路  B1681 Stereo6D（本轮新增）                       ← 与主路径异步
          ├─ S1 立体匹配：head_stereo 对 → 度量深度（Fast-FoundationStereo 级，实时）
          ├─ S2 开放词汇检测/分割（指令名词为 prompt）
          ├─ S3 6D 位姿 + 协方差 σ（OMNI-PoseX 级，不确定时降级）
          └─ S4 世界状态缓存 world_obj[cls] = (T_obj, σ, t) ；抓取门前预取
主路径    Layer3 VLA 基座 ← 几何 token 注入 / ee 模式 SE(3) 残差修正（限幅）
执行优化  B1682 ContactRichStack（本轮新增）：5 接触簇 + 簇级 LoRA 路由（单模型）
          + 分阶段变步长块（自由 T_a=8 / 接触 T_a=2，兜底零幅等待）
          + 视觉接触状态估计（对齐误差/闭合进度）作为附加观测
抗干扰    B1683 DisturbSense（本轮新增）四段闭环：
          S1 检测(B1614,<10ms) → S2 重估(B1681,受影响物体优先) → S3 决策(B1671 RL 选择器)
          → S4 恢复验证(重估收敛+轨迹重入) ；掉落恢复(B1651) 在 S4 复用
运行栈    Layer0 B1653（块内时间窗让渡给旁路；熔断早退阈值←B1671）
          Layer1 B1613 JointGuard / Layer2 B1614 SoftEvent（=B1683 S1）
评测侧    B1672 CredEval：UniScore 为旁路延迟预算定标；B1661 GenBench-5A
          A4/A5 归因升级三因子（检测延迟/重估误差/选择错误）
数据侧    B1652 CoCreateDataEngine：新增受控扰动回放源（F26）+ 任务簇平衡采样
验证通道  B1673 OpenSim2Real：相机构型勘误为「双高位立体校正配对 + 双腕」
```

## 2. IP-B1681 Stereo6D：异步立体-位姿感知旁路

### 2.1 深度恢复与标定

- **立体匹配**：head_stereo_left/right 已校正（F23）→ 直接跑 Fast-FoundationStereo 级模型（F27，实时零样本）输出视差→深度。相机基线/内参一次标定（桌面任务头部近似固定；若腰部转动则用 lower_body 中 waist 3 维推算头部平移，episode 开头重标）。
- **自一致检验**（无深度真值时的验证法）：桌面平面拟合——深度反投影点云中桌面高度应≈0 且平面内残差 <1cm；腕-头一致性——同一物体在腕相机与头相机反投影的 3D 位置差 <2cm。
- **弱纹理/反光降级链**：立体置信度（左右一致性误差）低 → 单目度量深度（Depth Anything V2 级）融合；仍低 → 仅用检测框中心 + 桌面平面先验给 3-DoF 位置（放弃姿态），门控自动降级（见 2.4）。

### 2.2 位姿估计与注入

- **模型**：OMNI-PoseX 级开放词汇位姿模型（F25）；若延迟超标则蒸馏为轻量版（输入 224×224 裁剪框，输出 SO(3)+平移+协方差）。
- **注入模式 a（几何 token）**：world_obj 中 top-k 物体的 (类别 embedding, T_obj 9D 旋转编码, σ) 投影为 k 个 token 拼入 VLA 视觉序列——对 joint/ee 两模式通用。
- **注入模式 b（SE(3) 残差修正，仅 ee 模式）**：
  ```
  T_cmd  = VLA 输出末端目标（6D rpy）
  T_obj  = world_obj[目标物体].T（新鲜度通过）
  T_rel* = 期望抓取相对位姿（从演示数据按物体类别统计，含 1-σ 容差）
  ΔT     = log_SE3( T_cmd⁻¹ · T_rel* · T_obj )        # 修正增量
  T_cmd' = T_cmd · clip(ΔT, ±δ_max)                   # 限幅（防错误位姿带偏）
  ```
- **joint 模式**：T_cmd' 经本地 7-DoF IK（LM 迭代，<1ms）转关节目标；IK 失败则退回原输出。

### 2.3 旁路调度（延迟预算推导）

§6 统计每步 get_action 响应延迟并计入可信度（B1672 UniScore 惩罚 p99）。设计约束：**热路径零等待**。

- 旁路线程在**块执行期**（get_action 返回后、下一 obs 到来前）并发运行，T_a=8、控制 ~30Hz → 块执行 ~267ms，足够跑一次深度+位姿（实时立体 <40ms + 轻量位姿 <80ms，A100 级 GPU；两块之间刷新一次，5-10Hz 有效刷新率）。
- **预取提前量**：B1615 Planner 标注「下一个块进入抓取门」（EE 距抓取位姿 <8cm）→ 当前块执行期旁路强制刷新目标物体；抓取门前校验新鲜度，不新鲜则**本块提前结束（余下动作置零幅=原位微等待）**，下一块前完成刷新——把等待摊进块内而非热路径。
- **UniScore 预算条目**：旁路 GPU 占用不得抬高 get_action p99 >5ms（batch 隔离 + CUDA stream 优先级）；抓取门零幅等待每 episode ≤2 块（StepEff 损失 ≤2/30 步）。

### 2.4 不确定性门控与「不伤害基线」保证

```
if σ(T_obj) ≤ τ_g/3:      全修正（R+t）
elif σ ≤ τ_g:             仅 xyz 修正（放弃姿态）        # 姿态误差主导失败时才退化
else:                     拒绝修正，回退纯 VLA 输出      # 保底
```
τ_g = 抓取位姿容差（由 F28 基准协议在 32 任务代表物品上标定）。命题：门控下修正项只在估计误差 E 满足 |E|<τ_g 时改变动作，故修正后成功率 ≥ P(|E|<τ_g)·SR_corrected + (1-P)·SR_baseline ≥ SR_baseline（当 SR_corrected>SR_baseline 且降级链无假阳性）。∎（诚实边界：σ 校准偏差可能违反该不等式，须消融验证。）

## 3. IP-B1682 ContactRichStack：接触模式分类学与分阶段执行

### 3.1 五簇分类学（按 F24 任务名聚类）

| 簇 | 任务（代表） | 瓶颈 | 技术杠杆 |
|---|---|---|---|
| C1 peg-in-hole | PlugCharger、PlugInEthernet、Unlock、DisconnectEthernet、ToolboxStorage | 对准精度、插入力 | B1681 位姿锚点 + 视觉对齐误差门控 + 接触期短块 |
| C2 变形体 | FoldTowel、PackDoll、PackBag、ZipUp、RemovePinnedNote | 形变状态不可观测 | 关键点追踪（布角/拉链头）+ 双臂张力相位协调 |
| C3 液体/散粒 | SyringeWaterTransfer、PourOutMedicine | 容器姿态、溢出 | 姿态修正（仅 R）+ 速度限幅段 |
| C4 堆叠 | StackBowls、PaperCupStacking、ArrangePlates、ColorArrangement | 放置精度、顺序 | B1681 位置锚点 + 放置门前预取 |
| C5 悬挂/夹取 | HangCup、StoreCups、StorePaddle、FruitCollection、FruitSorting、PickOutBatteries、ConveyorSorting | 抓取泛化 | B1681 全修正 + B1651 恢复 |

### 3.2 分阶段变步长与单模型路由

- **簇级 LoRA**：共享 VLA 骨干 + 5 个 LoRA 头（秩 16），按指令名词路由（指令含 plug/zip/fold/pour/stack 等 → 簇判别器，规则+小分类器兜底）。单模型单服务，合规通才赛道。
- **变步长**：metadata.action_chunk_size 声明 T_a=8；接触阶段（视觉状态估计判别：EE-目标距 <3cm 或对齐误差收敛）返回**前 2 步有效 + 余 6 步零幅**——若 evaluator 校验块长恒为 8 则天然合法（零幅=原地等待），若允许变长则返回 T_a=2。**先 run_client 验证两种口径**，以零幅方案为兜底（判定：动作校验仅查形状与 token，零幅不违例）。
- **视觉接触状态估计**：C1 对齐角误差（孔轴主轴夹角）、C2 拉链闭合长度/布角、C3 液面倾角——每簇一个轻量回归头（<1ms），输出作为附加观测 token 并驱动阶段门控。
- **双臂相位**（B1615 扩展）：C2 类主-从臂角色分配（主臂执行、从臂张力跟随），相位偏差 >Δθ 时从臂降速——规则先行，B1671 RL 后续接管。

## 4. IP-B1683 DisturbSense：四段抗干扰闭环

### 4.1 状态机

```
S0 正常执行 ──检测(B1614: hand_TTC<τ, ROI 重叠)──▶ S1 冻结（≤100ms，零幅等待）
S1 ──▶ S2 重估：旁路优先刷新受影响物体（检测框 IoU 关联）；干扰物本体也入 world_obj
S2 ──▶ S3 决策（B1671 RL 选择器，状态含重估结果）：
        R1 冻结等待（干扰将离开：TTC 大且路径远离目标）
        R2 避让修正（干扰物遮挡/挤压 EE 路径：重规划避障段）
        R3 修正续行（目标物体被碰移：按新 T_obj 重算抓取目标，衔接 B1681 模式 b）
S3 ──▶ S4 恢复验证：重估连续 2 帧收敛（ΔT<5mm）+ 轨迹重入里程碑（B1651 复用）
S4 ──▶ S0 ；验证失败 → 早退/重试（B1653 熔断联动）
```

### 4.2 数据与归因

- **数据**（B1652 新源）：受控扰动回放——采集/微调时人手按剧本碰移目标/干扰物体，记录扰动前后位姿对（F26 WorldAug/ReViSE 先验）；给 B1681 重估提供成对监督，给策略提供扰动后恢复演示。目标：每任务 ≥60 条扰动对 × 20 任务。
- **归因协议**（B1661 A4/A5 轴升级）：ΔSR_axis 分解为三因子——f1 检测延迟（漏检/迟检致碰撞）、f2 重估误差（|T_obj_post - T_obj_true|>τ_g）、f3 选择错误（R1/R2/R3 误选）。消融矩阵：{无检测、无重估、固定 R1、全闭环} × {A4 物体干扰、A5 人为干扰}。
- **预期**（H1 下）：全闭环较「检测+固定 R1」（Iter6 水平）A5 轴 ΔSR +8~12pt，其中 f2 贡献 ≥50%——若 f2 贡献 <30% 则修剪 B1683 中 B1681 依赖，只保留规则响应。

## 5. 形式化补充

**命题 6（位姿修正成功下界）**：见 2.4，前提为 σ 校准无偏与降级链低假阳性；验证任务见 6.1-③。∎

**定义 11（重估边际价值）**：MV_reest = [SR(检测+重估+RL选择) - SR(检测+固定R1)] / SR(无干扰基线亏损)——衡量「重估段」在抗干扰亏损中的占比；MV_reest ≥ 0.5 时 B1683 列为主线，< 0.3 时降级为支撑。∎

**定义 12（零幅等待等价性）**：若 evaluator 以动作帧计步（步骤分按帧数），零幅帧仍计步 → 零幅等待损失 StepEff；若按 get_action 调用数计步，则零幅等待无步骤分代价。两口径对 B1682/B1683 的等待预算影响相反（前者 6 零幅帧代价 vs 后者 1 次额外调用代价）——**run_client 实测 + 规则手册解锁后以 UniScore 重标定**（挂入 B1672 校准触发器）。∎

## 6. 实验设计

### 6.1 e-B1681 立体-位姿旁路验证
- ①**深度自一致**：32 任务随机 10 任务 × 50 帧，桌面平面拟合残差 <1cm、腕-头 3D 一致 <2cm 通过线。
- ②**位姿零样本误差**：代表物品 20 种（含弱纹理试管/金属充电器/透明杯各 2）小规模真机标注，ADD(-S) <2cm/10° 通过线；弱纹理子集单独报告降级率。
- ③**门控校准**：P(|E|<τ_g | σ≤τ_g/3) ≥ 0.95（F28 协议）。
- ④**端到端**：A1/A3/A4 轴各 200 eps，几何注入 a/b 两模式 vs 纯 VLA 基线：目标 ΔUniScore ≥ +6pt，且「拒绝修正」触发率 <5% 时基线无回退（不伤害保证）。
- ⑤**延迟审计**：get_action p99 增幅 <5ms；块内等待 ≤2 块/episode。

### 6.2 e-B1682 接触栈验证
- ①簇判别准确率 >98%（指令路由）。
- ②簇级 LoRA vs 全任务混训：C1-C5 各簇 SR 对比，目标簇内 +5pt 且跨簇无回退 >1pt。
- ③变步长：run_client 先行验证两口径；接触期短块 vs 固定 T_a=8：C1/C3 簇 SR +5pt、StepEff 损失 <3pt（UniScore 净增为正）。
- ④C2 双臂相位：FoldTowel/ZipUp 各 100 eps，失败模式中「从臂拉扯致偏移」占比 -50%。

### 6.3 e-B1683 抗干扰闭环验证
- A5 真人干扰（3 人 × 20 次/任务 × 8 任务）+ A4 合成干扰：消融矩阵全跑。
- 指标：MV_reest、三因子占比、S1→S3 决策延迟 <150ms（含重估）。
- 通过线：A5 轴 ΔUniScore +8pt；f2 贡献 ≥50% 保主线地位。

### 6.4 全管线回归
M1（B1652 新数据 + 簇 LoRA）+ B1681 旁路 + B1683 闭环在 GenBench-5A 全轴 300 eps/任务：UniScore_total 较 Iter7 基线 ≥ +15pt；六层全关回归 = Iter7 基线（无回退）。

## 7. 风险表（增量）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1681 | 弱纹理/反光立体失效（试管/充电器/透明杯） | 左右一致性置信度→单目度量深度融合→平面先验三级降级；F28 协议先标 τ_g | 关闭修正仅保留检测/避让 |
| R-B1681b | 头部外参动态性（腰部转动/头部俯仰）未确认 | episode 开头重标 + waist 关节推算；state_d435 若规则解锁则直接用 | 仅在静止段启用修正 |
| R-B1681c | 位姿模型未见物品零样本漂移 | 不确定性门控 + 拒绝修正保底（2.4） | 同上 |
| R-B1682 | 零幅等待被 evaluator 判异常动作 | run_client 本地验证；零幅段幅度用 1e-4 微幅替代严格零 | 变步长退回固定 T_a |
| R-B1683 | 重估延迟错过响应窗口 | S1 先冻结并行 S2（冻结上限 100ms）；选择器状态含「重估超时」分支 | 固定 R1/R2 规则响应 |
| 承接 | R-B1671/72/73、R-B1661/62/63、R-B1651/52/53 同 Iter7 | 同 Iter7 | 同 Iter7 |

## 8. 创新点清单状态（累计）

| 点 | 状态 | 本轮动作 |
|---|---|---|
| IP-B1651 DropRecover | 主线·合流 | 恢复前接 B1681 位姿刷新 |
| IP-B1652 CoCreateDataEngine | 主线 | 受控扰动回放源 + 簇平衡采样 |
| IP-B1653 EvalServiceBlueprint | 底座 | 块内时间窗让渡旁路（调度契约） |
| IP-B1661 GenBench-5A | 主线 | A4/A5 三因子归因 |
| IP-B1662 AblateFirst | 方法学 | 新增立体/修正/门控三消融位 |
| IP-B1663 NoveltyMap | 支撑 | F23-F28 映射 |
| IP-B1671 RL-FT | 主线 | 选择器状态扩 6 维（含重估结果） |
| IP-B1672 CredEval | 核心基建 | 旁路延迟预算条目 + 计步口径挂入校准触发器 |
| IP-B1673 OpenSim2Real | 验证通道 | 相机构型勘误（双高位立体配对+双腕） |
| **IP-B1681 Stereo6D** | **新增·主线** | 立体深度 + 开放世界位姿 + 异步旁路 + 门控 |
| **IP-B1682 ContactRichStack** | **新增·主线** | 五簇分类学 + LoRA 路由 + 分阶段变步长 |
| **IP-B1683 DisturbSense** | **新增·最值得押注** | 检测-重估-决策-恢复四段闭环 |
| IP-B1613/14/15/16 | 深化 | B1614=B1683 S1；B1615=预取调度+双臂相位 |
| IP-B1654 榜单后案例库 | 待解锁 | — |
| 修剪项（in-hand / RGBD 移植 / 每任务专家 / 头部主动视觉） | 修剪·不做 | — |

## 9. 来源清单（累计）

1-15 同 Iter7。本轮新增（检索日期均 2026-12-05）：
16. 官网首页/Challenges/Leaderboard：https://unibot.unitree.com （愿景「robust to disturbances」；榜单 Coming Soon）
17. unibot_submission README §2/§3/§5/§6：https://github.com/unitreerobotics/unibot_submission （4 路 RGB、动作目录、N 端口、可信度）
18. HF G1_Dex1_HangCup 数据卡片：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （head_stereo rectified；Dex1 Hand Convention）
19. HF UniBot-V1 Challenge Dataset collection（32 任务全名单）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
20. OMNI-PoseX: arXiv:2604.02759（2026-04）
21. FoundationStereo: Zero-Shot Stereo Matching（2025-01）；Fast-FoundationStereo: Real-Time Zero-Shot Stereo Matching（2025-12）（arXiv 检索确认标题与日期）
22. WorldAug: arXiv:2611.40282（2026-11）；ReViSE（2026-12）；Regularized Online Residual RL for High-Dimensional Action Chunks（2026-12）
23. Benchmarking the Effects of Object Pose Estimation and Reconstruction on Robotic Grasping Success（2026-02）；Generalizable 6D Pose Estimation of Textureless Objects with Planar-based Gaussian Splatting（2026-09）；UA-Depth（2026-11）

## 10. 本轮最大风险（一句话）

最大风险：B1681 立体深度在官方任务典型物品（试管、金属充电器、透明杯）上的弱纹理/反光失效，可能让 6D 位姿锚点在最需要的任务上最不可靠——三层防御（不确定性门控→单目度量深度降级→拒绝修正保底）保证「最坏不伤害基线」，并须先以 F28 协议标定「位姿精度—抓取容差 τ_g」再启用修正。
<!-- ARTIFACT:END -->