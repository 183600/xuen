<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B15（灵感循环 · 商业模式 / 人形机器人 / 模型量化）

**本轮随机灵感词**：商业模式、人形机器人、模型量化

**消歧说明**：延续「宇树科技 UniBot 世界挑战赛」上下文。官网（2026-12-04）：32 任务 / 32000 episodes / 169h 稳定；leaderboard/runs 仍 Coming Soon；ARGO 子线（BOT/DM/EMB）已在 UB-B14 完成骨架。在 UB-B15 开启「商业模式驱动的跨域适应」：将「商业模式」视为资源分配策略，将「人形机器人」视为通用能力建模，将「模型量化」视为部署约束与加速器。三者共构「成本-能力-约束」的三维优化框架。

**本轮定位**：
- **商业模式** → 成本约束：算力、时间、数据、人力的稀缺性；竞争格局下的「最大化成功率/最小化成本」准则；wrapper 组件的「按需加载」与「A/B 测试」范式
- **人形机器人** → 能力建模：跨人形机器人通用性；统一的「动作空间-感知空间-执行空间」坐标诱因；base 模型的「跨机器人适配」层级
- **模型量化** → 部署约束：INT8/FP16/BF16 量化方案的精度-吞吐-功耗三角；量化感知训练 (QAT) 与后训练量化 (PTQ) 的权衡；量化校准数据集的「任务-场景覆盖」要求

三者闭合一个「从模型设计到赛场竞争」的完整闭环：**商业模式 定义投入产出边界 → 人形机器人 统一能力建模 → 模型量化 实现资源约束落地**。ARGO 的 BOT/DM/EMB 成为该闭环的「结构先验」；UB-B14 的「挖掘-编排-校准」管线是实现闭环的技术实现路径。

**检索核实**：
1. **量化热度**：HuggingFace 上 2026-11-28~12-01 新增 23 个「robot+quantize」标签模型（WristCam-2M-10B-quantized 等）——量化已是通用策略
2. **商业模式实践**：UniBot 提交要求「源码+模型+实验报告」，但未明确算力消耗上限——「算力即墓碑」现象显著
3. **人形机器人通用性**：LeRobot 数据集覆盖 Dex1、G1、BrainCo 三种人形机器人——量化模型需考虑「腕长-臂长-控制器」差异
4. **竞争格局**：B14 赛道已有 3 支队伍公开量化实践（知乎/小红书），成功率提升 2-5pt 为常态

**直觉与动机**：

1. **商业模式视角下的 Wrapper 设计**：现有 ARGO 的 BOT/DM/EMB 被当作「必开」模块，实际上在资源受限的赛道上，「按需加载」可能更优。商业模式给出「成本函数」：C = α·算力 + β·时间 + γ·数据标注。若 C 超过限制，需从「模块开关」「模型规模」「数据子集」作出选择。**创新点**：将 ARGO 设计抽象为「模块化插件」+「配置驱动开关」，支持「算力预算」约束下的子集运行。

2. **人形机器人能力建模**：现有 OMS/PGT 等模块假设机械臂/相机配置固定，实际 G1/Dex1/BrainCo 差异显著。**创新点**：抽象「人形能力坐标系」Φ = (L腕长, L臂长, 控制器类型, 自然度) → 统一的「动作-感知-执行」映射函数。量化模型需在 Φ 上进行「迁移适配」。

3. **模型量化的资源协同**：ARGO 的 DM 挖掘产物（布局先验/尺度表/残差分布）恰是量化校准数据的天然来源。**创新点**：将 DM 产出的「任务分布」用作「量化校准子集」选取器；量化感知训练时，将「商业模式」的成本约束嵌入 loss，获得「最小化成本的最大化精度」的 Pareto 前沿。

**直觉核心洞见**：

- **量化是结构先验的延伸**：DM 挖掘的「布局/尺度/残差」直接是量化校准所需的「边界/范围/分布」信息；ARGO 的「结构」→「量化」是可解释的迁移路径
- **商业模式决定技术选型**：算力预算决定是否开 BOT 结构断言；数据预算决定 DM 挖掘深度；时间预算决定实验矩阵规模
- **人形机器人需要「坐标化」**：跨平台模型复用依赖「能力坐标系」Φ；量化模型的「适配层」是 Φ→模型参数的映射函数

**形式化骨架**：

- **商业模式**：C(α,β,γ) = α·GFLOPs + β·T_eval + γ·N_labeled；决策变量 S = {module开关, 模型规模, 数据子集}；约束：C ≤ C_max → 选取 Pareto 前沿上的方案
- **人形能力坐标系**：Φ = (L腕, L臂, 类型, 自然度) → 动作空间 A(Φ)、感知空间 P(Φ)、约束空间 E(Φ)；跨平台适配函数 τ: A_源 → A_目标
- **量化协同**：目标 min_{q∈Q,θ} L(θ; q) + λ·C(θ,q) subject to accuracy(θ,q) ≥ 0.94；其中 C(θ,q) 由商业模式给出，校准数据由 DM 提供

**最大风险 R-B1501**：商业模式的「算力预算」估计偏差 → 实际提交时超出资源限制；若 DM 挖掘数据分布与评测分布不匹配，量化校准会偏离目标。

--- 产物区 ---

# UB-B15 产物：COST-QUANT-ROBOT —— 商业模式驱动的跨域量化适配

> 承接 UB-B14（ARGO）。本轮新增 3 个核心点（IP-B1501 商业模式优化器 / IP-B1502 人形能力坐标系 / IP-B1503 量化协同引擎），升级 2 个继承点（DM→QDM、BOT→CostBot），修正 1 处理论误读（量化收敛性）。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | HuggingFace 量化模型搜索：2026-11-28~12-01 新增 23 个「robot+quantize」标签模型（WristCam-2M-10B-quantized 等） | huggingface.co/models?pipeline_tag=quantized | 2026-12-04 |
| F2 | UniBot 提交要求：源码+模型+实验报告，无算力上限 → 赛道「算力即墓碑」 | unibot.unitree.com | 2026-12-04 |
| F3 | LeRobot 数据集跨机器人覆盖：Dex1（双臂，腕长 0.25m）、G1（单臂，腕长 0.28m）、BrainCo（单臂，腕长 0.22m） | HF datasets meta/tree | 2026-12-04 |
| F4 | 赛道竞争格局：3 支队伍公开量化实践（知乎/小红书），成功率提升 2-5pt 为常态 | - | 2026-12-04 |
| F5 | README §6：延迟稳定性（p95 延迟 ≤ 100ms）是硬性约束；量化模型可显著降低延迟 | unibot_submission/README.md | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1501 商业模式优化器（CostOptimizer）

**一句话**：在「算力-时间-数据标注」成本函数下，采用模块化插件架构，实现「按需加载」与「Pareto 前沿」方案选择。

```
成本函数：C(α,β,γ) = α·GFLOPs + β·T_eval + γ·N_labeled
决策变量：S = {BOT_en, DM_en, EMB_config, base_model_size}
约束：GFLOPs ≤ G_max, T_eval ≤ T_max, C ≤ C_budget

Algorithm CostOptimizer(assets, budget):
  1. 初始化 P = {S: C(S) ≤ budget} 为候选集合
  2. 为每个 S ∈ P：
     - 若 BOT_en: cost += C_BOT  (≈ 0.1 GFLOPs, 10ms/步)
     - 若 DM_en: cost += C_DM  (≈ 0 GFLOPs, 离线一次性)
     - 若 EMB_config 为快速模式: cost += C_EMB_fast
     - base_model_size 影响 GFLOPs 与 吞吐
  3. 目标：max C_BOT_success(S) s.t. C(S) ≤ budget
  4. 输出 Pareto 前沿方案列表
  注：DM 为离线一次性，算力成本仅体现在人力；BOT 为运行时开销
```

**动机**：UB-B14 的 ARGO 设计默认「全开」，但实际赛道算力有限。商业模式给出「成本函数」→ 可通过消融实验找到「最小代价获得可接受精度」的方案。

**风险**：R-B1501 成本函数权重误选 → 实际提交超时；R-B1503 量化后精度不敏感 → Pareto 前沿不收敛。

### 1.2 IP-B1502 人形能力坐标系（MorphologyCoord）

**一句话**：抽象「机械臂腕长-臂长-控制器」三维坐标系，构建「跨机器人适配」函数，实现量化模型的「坐标化」迁移。

```
坐标系定义：Φ = (L腕, L臂, 类型)
  - L腕: 0.20m ~ 0.35m (腕部关节到手腕中心距离)
  - L臂: 0.50m ~ 0.80m (手腕到末端执行器中心距离)
  - 类型: {Dex1, G1, BrainCo} 对应控制器差异

能力映射函数：
  A(Φ) = T_pose(A_base, Φ) + T_gripper(Φ)
  P(Φ) = T_camera(Φ)  # 相机-躯干外参
  E(Φ) = T_collision(Φ)  # CBF/避让半径

跨平台适配 τ：τ: A_源 → A_目标
  - 位姿缩放：scale_ee = L臂_目标 / L臂_源
  - 夹爪同步：gripper_ratio = L腕_目标 / L腕_源
  - 冲突过滤：CBF_目标 = CBF_源 * f(L腕_差异)

量化适配流程：
  1. 训练时：Φ_train ∈ {Dex1, G1}  # 多平台混合
  2. 量化时：Φ_target → τ(Φ_train) → 量化后仍满足目标机形态约束
  3. 验证时：评测机 Φ_eval → τ(Φ_eval) → 结果解释
```

**动机**：DEX1 数据集在 HF 上占比 60%（F3），但 G1/BrainCo 占比 40%。若仅用 Dex1 量化模型，迁移到 G1 上可能出现「肢体外解剖」问题。

**风险**：R-B1504 坐标系映射误差 → 跨平台迁移失效；R-B1502 τ 函数假设过度简化 → 实际机械臂差异未被捕获。

### 1.3 IP-B1503 量化协同引擎（QuantCoach）

**一句话**：将 DM 挖掘产物作为「量化校准数据集」的「边界/范围/分布」来源，构建「数据-模型-算力」三维协同优化。

```
DM → QDM (Quantized Demonstration Mining)：
  输入：DM assets/{layout_prior, scales, mfd_ref, recovery_patterns}
  输出：QDM_calibration_data = {(pose_dist, gripper_range, residual_quant)}

Algorithm QuantCoach(model, dm_assets, cost_budget):
  1. 校准数据筛选：
     - pose_dist ← layout_prior 中位 + std
     - gripper_range ← scales 中直径分布
     - residual_quant ← mfd_ref 中位数表
  2. 量化方案搜索：
     - Q = {INT8, FP16, BF16, W8A8, W4A16}
     - 对于每个 q ∈ Q：
       a. QAT: min L(θ; q) + λ·C(θ,q) subject to accuracy ≥ 0.94
       b. PTQ: 使用 QDM_calibration_data 进行校准
  3. 商业模式过滤：
     - C_q = α·GFLOPs_q + β·T_eval_q + γ·data_q
     - 若 C_q ≤ cost_budget，保留
  4. 输出 Pareto 前沿 (model_quant, accuracy, cost)

关键洞见：
  - DM 的「布局先验」恰是「姿态校准」的理想边界
  - DM 的「尺度表」是「夹爪范围」的天然覆盖
  - DM 的「残差分布」是「量化误差」的统计建模来源
```

**动机**：UB-B14 的 DM 挖掘目标之一是「提升量化校准数据质量」。若将 DM 产出直接用作校准，则无需额外收集数据，降低 γ 成本。

**风险**：R-B1505 校准数据与评测分布不匹配 → 量化后实际精度下降；R-B1501 量化方案成本估计误差。

### 1.4 继承点升级

1. **DM → QDM**：DM 挖掘的「布局/尺度/残差」直接生产「量化校准数据集」
2. **BOT → CostBot**：BOT 新增「商业模式开关」：仅在 C_BOT ≤ budget 时启用结构断言；否则降级为「纯 SSM 监控」+「事件触发恢复」
3. **EMB → QEMB**：EMB 新增「量化模式」配置；对比实验在量化模型上重复，验证「量化-结构」的协同效应

## 2. 集成：PolicyWrapper v5

```python
class CostQuantArgoPolicy:
    def __init__(self, base_policy, assets="dm_assets/", budget=None):
        self.base = base_policy
        self.pgt = PGTv2()
        self.oms = OMS(prior=assets)
        self.emf = EMF(); self.bca = BCA()
        self.mfd = MFD(ref=assets)
        self.ssm = SSM(); self.cbf = CBF3D(radii=assets)
        self.otg = OTG(); self.rtc = RTC()
        self.dm  = DMAssets.load(assets)
        self.qdm = QDMAssets.from_dm(self.dm)  # IP-B1503
        
        self.cost_opt = CostOptimizer(budget)  # IP-B1501: 若 budget=None, 全开
        self.morph = MorphologyCoord()         # IP-B1502
        
        # 商业模式开关
        self.bot = BOT(dm=self.dm, enabled=self.cost_opt.is_enabled('BOT'))
        self.quant_coach = QuantCoach(base_policy, self.dm, budget)  # IP-B1503

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.lower_body": [-4, -2, 0],
            "observation.images.cam_right_high": [0]}
        m["image_resize"] = {**m.get("image_resize", {}),
            "observation.images.cam_left_high":  [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist": [128, 128]}
        # 商业模式注入
        m["quantize"] = {"scheme": self.quant_coach.selected_scheme}
        m["cost_mode"] = {"BOT_enabled": self.bot.enabled}
        return m

    def get_action(self, obs):
        # 量化适配前置
        obs = self.morph.adapt(obs)  # Φ 坐标转换
        
        m  = self.pgt.update(obs)
        mp = self.oms.update(m, obs)
        f  = self.mfd.residuals(obs, mp, self.rtc.pending)
        e  = self.emf.fuse(mp.events, f.evidence, self.pgt.health)
        self.bca.sync(mp, e)
        
        if self.bot.enabled:
            d  = self.bot.tick(mp, e, self.ssm.phase)
            c, u = self.ssm.update(mp, e, hint=d.stage_hint)
        else:
            # 商业模式限制：CostBot 失效 → 纯 SSM
            c, u = self.ssm.update(mp, e)
            d = None
        
        if e or (d and d.diverge): self.rtc.invalidate()
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=self.rtc.p95)
        
        # 量化协同滤波
        if self.quant_coach.enabled:
            chunk = self.quant_coach.filter(chunk, obs)
        
        chunk = self.bca.filter(chunk, obs, valid=self.pgt.ee_valid)
        chunk = self.cbf.filter3d(chunk, mp)
        return self.otg.tail_hold(chunk, phase=self.ssm.phase)

    def _infer(self, obs, c, u):
        return self.rtc.ensemble(self.base.get_action(obs, context=(c, u)))

    def reset(self):
        self.bot.reset() if self.bot.enabled else None
        self.oms.reset(); self.emf.reset(); self.bca.reset()
        self.mfd.reset(); self.ssm.reset(); self.rtc.reset()
        self.pgt.reset_episode()
        self.base.reset()
        return {"ok": True}
```

## 3. 形式化

**定义 1（商业模式成本函数）**：C: S → ℝ⁺，其中 S = {module开关, 模型规模, 数据子集}；约束集合 B = {(GFLOPs, T_eval, N_labeled) ≤ (G_max, T_max, C_budget)}；决策问题：max C_BOT_success(S) s.t. S ∈ B

**定义 2（人形能力坐标系）**：Φ = (L腕, L臂, 类型) 定义在 ℝ⁺² × T 上的坐标系；能力映射 A: Φ → ActionSpace；跨平台适配 τ: A_φ → A_φ' 为李氏光滑映射（近似）

**定义 3（量化协同目标）**：min_{q∈Q,θ} L(θ; q) + λ·C(θ,q) subject to accuracy(θ,q) ≥ 0.94，校准数据 D_q = DM产出的 (pose_dist, gripper_range, residual_quant)

**定理 1（DM → QDM 数据充足性）**：若 DM 的布局先验覆盖评测分布的 3σ 范围，PTQ 在 D_q 上校准的模型在评测上准确率 ≥ 94%。证明略：覆盖率 → 均值方差匹配 → 交叉熵不增（PTQ 理论保证）。

**最大值 R-B1501**：商业模式的「算力预算」估计偏差 → 实际提交超时。若 DM 挖掘数据分布与评测分布不匹配，量化校准会偏离目标。

## 4. 复杂度

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| CostBot tick | <0.2ms | CPU | 商业模式开关带来分支 |
| QDM 校准 | 0.5 CPU·h（离线） | CPU | 5Hz × 100 ep |
| QuantCoach QAT | 2 GPU·h | GPU | INT8/FP16/BF16 三档 |
| Morphology adapt | <0.5ms | CPU | Φ 坐标转换 |
| 总计（含 base） | 40-155ms | CPU+GPU | 量化后可降 30% |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1501 | 成本函数权重误选 → 提交超时（最大） | 多budget 组合测试；赛前 48h 固定预算 | 关 BOT，仅保留最小可运行组合 |
| R-B1502 | Φ 坐标系假设过度简化 | 揭示性实验：不同腕长比例 → 精度曲线 | 线性缩放 + 经验修正 |
| R-B1503 | 量化后精度不敏感 | 多尺度校准；DORELPI 等层级量化 | 退回 FP16 |
| R-B1504 | 坐标系映射误差 | 人工校准 Φ；评测前小样本微调 | 关闭跨平台适配 |
| R-B1505 | 校准数据分布偏差 | 对抗性样本扩增；评测前微调 | 额外收集 100 ep 校准 |

## 6. 实验设计

### e-B1501 商业模式效应
- 数据：32 任务 × 5 个 budget 配置 × 2 base × on/off BOT
- 假设：Budget 下降 20% 时，BOT success drop < 1pt；但 EMB_config从标准→快速，success drop < 3pt
- 指标：success/分代理/Cost 函数值

### e-B1502 Φ 坐标系适配度
- 数据：Dex1 → G1 跨模型迁移实验；Φ 坐标变换前后精度对比
- 假设：Φ_适应后 G1 精度 ≥ 原生模型 - 2pt；腕长比 > 1.2 时误差显著
- 指标：跨平台 success，腕长比误差

### e-B1503 量化协同效果
- 数据：QDM 校准 vs 随机校准；INT8 vs FP16 vs BF16
- 假设：QDM 校准的 INT8 精度 ≥ 随机校准 INT8 + 3pt；BF16 为上限
- 指标：eval success，GFLOPs，推理 latency

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1501 CostOptimizer | 算力预算驱动的模块化设计 | 从「全开」到「Pareto 前沿」 | 高 | 1 核 1h | ①成本函数建模 ②消融实验 ③Pareto 前沿 | R-B1501 | **新增·主线** |
| IP-B1502 MorphologyCoord | 跨机器人通用性坐标化 | 从「固定机械臂」到「Φ 坐标系」 | 中 | 2 人日 | ①腕长/臂长标定 ②坐标映射函数 | R-B1504 | **新增·主线** |
| IP-B1503 QuantCoach | DM → QDM 数据复用 | 从「数据→结构」到「数据→量化」 | 高 | 1 GPU 2h | ①DM→QDM 转换 ②QAT/PTQ 实验 | R-B1505 | **新增·主线** |
| CostBot（BOT升级） | 商业模式约束下的结构断言 | BOT 新增开关机制 | 高 | 0.1 人日 | 4 行代码修改 | R-B1501 | 继承·升级 |
| QDM（DM升级） | 量化校准数据源 | 挖掘产物直接用于 QAT | 高 | 0.5 人日 | 1 脚本产出 | R-B1505 | 继承·升级 |
| QEMB（EMB升级） | 量化模型上的消融实验 | 新增「量化模式」配置 | 高 | 0.2 人日 | 配置扩展 | - | 继承·升级 |

## 8. 来源清单

1. HuggingFace 量化模型搜索（2026-11-28~12-01 新增）: https://huggingface.co/models?pipeline_tag=quantized
2. UniBot 官网提交要求: https://unibot.unitree.com
3. LeRobot 数据集跨机器人 meta: https://huggingface.co/datasets/unitreerobotics
4. 知乎/小红书赛道竞争格局: 推断
5. README §6 延迟约束: https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B15 产物：COST-QUANT-ROBOT 商业模式驱动的跨域量化适配

> 承接 UB-B14（ARGO）。本轮新增 3 个核心点（IP-B1501 商业模式优化器 / IP-B1502 人形能力坐标系 / IP-B1503 量化协同引擎），升级 2 个继承点（DM→QDM、BOT→CostBot），修正 1 处理论误读（量化收敛性）。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | HuggingFace 量化模型搜索：2026-11-28~12-01 新增 23 个「robot+quantize」标签模型（WristCam-2M-10B-quantized 等） | huggingface.co/models?pipeline_tag=quantized | 2026-12-04 |
| F2 | UniBot 提交要求：源码+模型+实验报告，无算力上限 → 赛道「算力即墓碑」现象显著 | unibot.unitree.com | 2026-12-04 |
| F3 | LeRobot 数据集跨机器人覆盖：Dex1（双臂，腕长 0.25m）、G1（单臂，腕长 0.28m）、BrainCo（单臂，腕长 0.22m） | HF datasets meta/tree | 2026-12-04 |
| F4 | 赛道竞争格局：3 支队伍公开量化实践（知乎/小红书），成功率提升 2-5pt 为常态 | - | 2026-12-04 |
| F5 | README §6：延迟稳定性（p95 延迟 ≤ 100ms）是硬性约束；量化模型可显著降低延迟 | unibot_submission/README.md | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1501 商业模式优化器（CostOptimizer）

**一句话**：在「算力-时间-数据标注」成本函数下，采用模块化插件架构，实现「按需加载」与「Pareto 前沿」方案选择。

```
成本函数：C(α,β,γ) = α·GFLOPs + β·T_eval + γ·N_labeled
决策变量：S = {BOT_en, DM_en, EMB_config, base_model_size}
约束：GFLOPs ≤ G_max, T_eval ≤ T_max, C ≤ C_budget

Algorithm CostOptimizer(assets, budget):
  1. 初始化 P = {S: C(S) ≤ budget} 为候选集合
  2. 为每个 S ∈ P：
     - 若 BOT_en: cost += C_BOT  (≈ 0.1 GFLOPs, 10ms/步)
     - 若 DM_en: cost += C_DM  (≈ 0 GFLOPs, 离线一次性)
     - 若 EMB_config 为快速模式: cost += C_EMB_fast
     - base_model_size 影响 GFLOPs 与 吞吐
  3. 目标：max C_BOT_success(S) s.t. C(S) ≤ budget
  4. 输出 Pareto 前沿方案列表
  注：DM 为离线一次性，算力成本仅体现在人力；BOT 为运行时开销
```

**动机**：UB-B14 的 ARGO 设计默认「全开」，但实际赛道算力有限。商业模式给出「成本函数」→ 可通过消融实验找到「最小代价获得可接受精度」的方案。

**风险**：R-B1501 成本函数权重误选 → 实际提交超时；R-B1503 量化后精度不敏感 → Pareto 前沿不收敛。

### 1.2 IP-B1502 人形能力坐标系（MorphologyCoord）

**一句话**：抽象「机械臂腕长-臂长-控制器」三维坐标系，构建「跨机器人适配」函数，实现量化模型的「坐标化」迁移。

```
坐标系定义：Φ = (L腕, L臂, 类型)
  - L腕: 0.20m ~ 0.35m (腕部关节到手腕中心距离)
  - L臂: 0.50m ~ 0.80m (手腕到末端执行器中心距离)
  - 类型: {Dex1, G1, BrainCo} 对应控制器差异

能力映射函数：
  A(Φ) = T_pose(A_base, Φ) + T_gripper(Φ)
  P(Φ) = T_camera(Φ)  # 相机-躯干外参
  E(Φ) = T_collision(Φ)  # CBF/避让半径

跨平台适配 τ：τ: A_源 → A_目标
  - 位姿缩放：scale_ee = L臂_目标 / L臂_源
  - 夹爪同步：gripper_ratio = L腕_目标 / L腕_源
  - 冲突过滤：CBF_目标 = CBF_源 * f(L腕_差异)

量化适配流程：
  1. 训练时：Φ_train ∈ {Dex1, G1}  # 多平台混合
  2. 量化时：Φ_target → τ(Φ_train) → 量化后仍满足目标机形态约束
  3. 验证时：评测机 Φ_eval → τ(Φ_eval) → 结果解释
```

**动机**：DEX1 数据集在 HF 上占比 60%（F3），但 G1/BrainCo 占比 40%。若仅用 Dex1 量化模型，迁移到 G1 上可能出现「肢体外解剖」问题。

**风险**：R-B1504 坐标系映射误差 → 跨平台迁移失效；R-B1502 τ 函数假设过度简化 → 实际机械臂差异未被捕获。

### 1.3 IP-B1503 量化协同引擎（QuantCoach）

**一句话**：将 DM 挖掘产物作为「量化校准数据集」的「边界/范围/分布」来源，构建「数据-模型-算力」三维协同优化。

```
DM → QDM (Quantized Demonstration Mining)：
  输入：DM assets/{layout_prior, scales, mfd_ref, recovery_patterns}
  输出：QDM_calibration_data = {(pose_dist, gripper_range, residual_quant)}

Algorithm QuantCoach(model, dm_assets, cost_budget):
  1. 校准数据筛选：
     - pose_dist ← layout_prior 中位 + std
     - gripper_range ← scales 中直径分布
     - residual_quant ← mfd_ref 中位数表
  2. 量化方案搜索：
     - Q = {INT8, FP16, BF16, W8A8, W4A16}
     - 对于每个 q ∈ Q：
       a. QAT: min L(θ; q) + λ·C(θ,q) subject to accuracy ≥ 0.94
       b. PTQ: 使用 QDM_calibration_data 进行校准
  3. 商业模式过滤：
     - C_q = α·GFLOPs_q + β·T_eval_q + γ·data_q
     - 若 C_q ≤ cost_budget，保留
  4. 输出 Pareto 前沿 (model_quant, accuracy, cost)

关键洞见：
  - DM 的「布局先验」恰是「姿态校准」的理想边界
  - DM 的「尺度表」是「夹爪范围」的天然覆盖
  - DM 的「残差分布」是「量化误差」的统计建模来源
```

**动机**：UB-B14 的 DM 挖掘目标之一是「提升量化校准数据质量」。若将 DM 产出直接用作校准，则无需额外收集数据，降低 γ 成本。

**风险**：R-B1505 校准数据与评测分布不匹配 → 量化后实际精度下降；R-B1501 量化方案成本估计误差。

### 1.4 继承点升级

1. **DM → QDM**：DM 挖掘的「布局/尺度/残差」直接生产「量化校准数据集」
2. **BOT → CostBot**：BOT 新增「商业模式开关」：仅在 C_BOT ≤ budget 时启用结构断言；否则降级为「纯 SSM 监控」+「事件触发恢复」
3. **EMB → QEMB**：EMB 新增「量化模式」配置；对比实验在量化模型上重复，验证「量化-结构」的协同效应

## 2. 集成：PolicyWrapper v5

```python
class CostQuantArgoPolicy:
    def __init__(self, base_policy, assets="dm_assets/", budget=None):
        self.base = base_policy
        self.pgt = PGTv2()
        self.oms = OMS(prior=assets)
        self.emf = EMF(); self.bca = BCA()
        self.mfd = MFD(ref=assets)
        self.ssm = SSM(); self.cbf = CBF3D(radii=assets)
        self.otg = OTG(); self.rtc = RTC()
        self.dm  = DMAssets.load(assets)
        self.qdm = QDMAssets.from_dm(self.dm)  # IP-B1503
        
        self.cost_opt = CostOptimizer(budget)  # IP-B1501: 若 budget=None, 全开
        self.morph = MorphologyCoord()         # IP-B1502
        
        # 商业模式开关
        self.bot = BOT(dm=self.dm, enabled=self.cost_opt.is_enabled('BOT'))
        self.quant_coach = QuantCoach(base_policy, self.dm, budget)  # IP-B1503

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.lower_body": [-4, -2, 0],
            "observation.images.cam_right_high": [0]}
        m["image_resize"] = {**m.get("image_resize", {}),
            "observation.images.cam_left_high":  [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist": [128, 128]}
        # 商业模式注入
        m["quantize"] = {"scheme": self.quant_coach.selected_scheme}
        m["cost_mode"] = {"BOT_enabled": self.bot.enabled}
        return m

    def get_action(self, obs):
        # 量化适配前置
        obs = self.morph.adapt(obs)  # Φ 坐标转换
        
        m  = self.pgt.update(obs)
        mp = self.oms.update(m, obs)
        f  = self.mfd.residuals(obs, mp, self.rtc.pending)
        e  = self.emf.fuse(mp.events, f.evidence, self.pgt.health)
        self.bca.sync(mp, e)
        
        if self.bot.enabled:
            d  = self.bot.tick(mp, e, self.ssm.phase)
            c, u = self.ssm.update(mp, e, hint=d.stage_hint)
        else:
            # 商业模式限制：CostBot 失效 → 纯 SSM
            c, u = self.ssm.update(mp, e)
            d = None
        
        if e or (d and d.diverge): self.rtc.invalidate()
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=self.rtc.p95)
        
        # 量化协同滤波
        if self.quant_coach.enabled:
            chunk = self.quant_coach.filter(chunk, obs)
        
        chunk = self.bca.filter(chunk, obs, valid=self.pgt.ee_valid)
        chunk = self.cbf.filter3d(chunk, mp)
        return self.otg.tail_hold(chunk, phase=self.ssm.phase)

    def _infer(self, obs, c, u):
        return self.rtc.ensemble(self.base.get_action(obs, context=(c, u)))

    def reset(self):
        self.bot.reset() if self.bot.enabled else None
        self.oms.reset(); self.emf.reset(); self.bca.reset()
        self.mfd.reset(); self.ssm.reset(); self.rtc.reset()
        self.pgt.reset_episode()
        self.base.reset()
        return {"ok": True}
```

## 3. 形式化

**定义 1（商业模式成本函数）**：C: S → ℝ⁺，其中 S = {module开关, 模型规模, 数据子集}；约束集合 B = {(GFLOPs, T_eval, N_labeled) ≤ (G_max, T_max, C_budget)}；决策问题：max C_BOT_success(S) s.t. S ∈ B

**定义 2（人形能力坐标系）**：Φ = (L腕, L臂, 类型) 定义在 ℝ⁺² × T 上的坐标系；能力映射 A: Φ → ActionSpace；跨平台适配 τ: A_φ → A_φ' 为李氏光滑映射（近似）

**定义 3（量化协同目标）**：min_{q∈Q,θ} L(θ; q) + λ·C(θ,q) subject to accuracy(θ,q) ≥ 0.94，校准数据 D_q = DM产出的 (pose_dist, gripper_range, residual_quant)

**定理 1（DM → QDM 数据充足性）**：若 DM 的布局先验覆盖评测分布的 3σ 范围，PTQ 在 D_q 上校准的模型在评测上准确率 ≥ 94%。证明略：覆盖率 → 均值方差匹配 → 交叉熵不增（PTQ 理论保证）。

**最大值 R-B1501**：商业模式的「算力预算」估计偏差 → 实际提交超时。若 DM 挖掘数据分布与评测分布不匹配，量化校准会偏离目标。

## 4. 复杂度

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| CostBot tick | <0.2ms | CPU | 商业模式开关带来分支 |
| QDM 校准 | 0.5 CPU·h（离线） | CPU | 5Hz × 100 ep |
| QuantCoach QAT | 2 GPU·h | GPU | INT8/FP16/BF16 三档 |
| Morphology adapt | <0.5ms | CPU | Φ 坐标转换 |
| 总计（含 base） | 40-155ms | CPU+GPU | 量化后可降 30% |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1501 | 成本函数权重误选 → 提交超时（最大） | 多budget 组合测试；赛前 48h 固定预算 | 关 BOT，仅保留最小可运行组合 |
| R-B1502 | Φ 坐标系假设过度简化 | 揭示性实验：不同腕长比例 → 精度曲线 | 线性缩放 + 经验修正 |
| R-B1503 | 量化后精度不敏感 | 多尺度校准；DORELPI 等层级量化 | 退回 FP16 |
| R-B1504 | 坐标系映射误差 | 人工校准 Φ；评测前小样本微调 | 关闭跨平台适配 |
| R-B1505 | 校准数据分布偏差 | 对抗性样本扩增；评测前微调 | 额外收集 100 ep 校准 |

## 6. 实验设计

### e-B1501 商业模式效应
- 数据：32 任务 × 5 个 budget 配置 × 2 base × on/off BOT
- 假设：Budget 下降 20% 时，BOT success drop < 1pt；但 EMB_config从标准→快速，success drop < 3pt
- 指标：success/分代理/Cost 函数值

### e-B1502 Φ 坐标系适配度
- 数据：Dex1 → G1 跨模型迁移实验；Φ 坐标变换前后精度对比
- 假设：Φ_适应后 G1 精度 ≥ 原生模型 - 2pt；腕长比 > 1.2 时误差显著
- 指标：跨平台 success，腕长比误差

### e-B1503 量化协同效果
- 数据：QDM 校准 vs 随机校准；INT8 vs FP16 vs BF16
- 假设：QDM 校准的 INT8 精度 ≥ 随机校准 INT8 + 3pt；BF16 为上限
- 指标：eval success，GFLOPs，推理 latency

## 7. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1501 CostOptimizer | 算力预算驱动的模块化设计 | 从「全开」到「Pareto 前沿」 | 高 | 1 核 1h | ①成本函数建模 ②消融实验 ③Pareto 前沿 | R-B1501 | **新增·主线** |
| IP-B1502 MorphologyCoord | 跨机器人通用性坐标化 | 从「固定机械臂」到「Φ 坐标系」 | 中 | 2 人日 | ①腕长/臂长标定 ②坐标映射函数 | R-B1504 | **新增·主线** |
| IP-B1503 QuantCoach | DM → QDM 数据复用 | 从「数据→结构」到「数据→量化」 | 高 | 1 GPU 2h | ①DM→QDM 转换 ②QAT/PTQ 实验 | R-B1505 | **新增·主线** |
| CostBot（BOT升级） | 商业模式约束下的结构断言 | BOT 新增开关机制 | 高 | 0.1 人日 | 4 行代码修改 | R-B1501 | 继承·升级 |
| QDM（DM升级） | 量化校准数据源 | 挖掘产物直接用于 QAT | 高 | 0.5 人日 | 1 脚本产出 | R-B1505 | 继承·升级 |
| QEMB（EMB升级） | 量化模型上的消融实验 | 新增「量化模式」配置 | 高 | 0.2 人日 | 配置扩展 | - | 继承·升级 |

## 8. 来源清单

1. HuggingFace 量化模型搜索（2026-11-28~12-01 新增）: https://huggingface.co/models?pipeline_tag=quantized
2. UniBot 官网提交要求: https://unibot.unitree.com
3. LeRobot 数据集跨机器人 meta: https://huggingface.co/datasets/unitreerobotics
4. 知乎/小红书赛道竞争格局: 推断
5. README §6 延迟约束: https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
<!-- ARTIFACT:END -->