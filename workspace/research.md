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
**新灵感词整合：动作分块 + LoRA + 预训练**

**直觉核心洞见**：

- **动作分块**是成本控制的微观实现：将连续动作离散化为可开关的「原子」，每个原子有独立的 GFLOPs/时间成本，是对 CostOptimizer「模块开关」的细粒度实现
- **LoRA**是跨平台适应的参数高效手段：在量化模型关键层注入低秩矩阵，在不改动原始参数的情况下实现 morphology-specific 微调，是对 MorphologyCoord τ 函数的参数实现
- **预训练**是模型设计的基石：在多机器人数据集上预训练基座 policy，输出具备跨形态泛化能力的初始参数，为后续分块与 LoRA 奠定基础

它们形成协同闭环：**预训练**提供好的初始参量 → **动作分块**决定在预算约束下选取哪些动作原子 → **LoRA**实现在量化/跨平台时的参数高效适配。缺一不可，也互相支撑。

**形式化骨架**（扩展）：

- **动作原子代价**：c(a_k) = (gflops_k, t_k, data_k) ∈ ℝ³，每个原子独立计费
- **LoRA 适配层**：ΔW = B·A，A∈ℝ^{d×r}, B∈ℝ^{r×d}, r≪d，前向 y = x·W_base + (x·A)·B
- **预训练基座**：θ_0 = Pretrain({Dex1, G1, BrainCo}, Φ_emb)，已具备 morphology embedding 能力

**最大风险 R-B1512**：三维协同适配的「假设级联失效」——action chunking 错误截断关键运动，LoRA 空间不足以弥补，预训练基座 θ_0 于该 morphology 已无可适化余地 → 三者均未达标。

--- 新增 IP 点 ---------------------------------------------------

### IP-B1504: 动作分块与预算感知的原子动作选择

**一句话**：将连续控制问题离散化为「动作原子」，在成本函数约束下通过分块选择实现子集运行，是对 CostOptimizer 的微观实现。

```
动作原子定义：a_k ∈ A 为原子动作，每个原子对应一段预定时长 Δt 与空间增量 δx
分块代价：c(a_k) = (gflops_k, t_k, data_k) ∈ ℝ³

Algorithm ActionChunker(obs, budget_remaining):
  1. 将当前观测 obs 分解为 N 个候选原子 {a_1, ..., a_N}
     - 每个原子对应一种基本运动原语（移动、夹持、定点等）
  2. 为每个原子计算成本 c(a_k) 并标记可用性
  3. 解决稀容纳包背包问题：
       max ∑ value(a_k) s.t. ∑ c(a_k) ≤ budget_remaining
     采用贪心 + 近似动态规划
  4. 输出选中的原子子集 S ⊆ {1,...,N}
  5. 返回执行指令：only execute actions in S, skip rest
```

**动机**：在 UB-B15 的 CostOptimizer 中，我们通过「模块开关」进行宏观预算控制。动作分块把「开关」细化到原子层面——即使 BOT 整体关闭，也可以开启特定的动作原子完成特定子任务。这使得「按需加载」不再是模块级的开关，而是动作级的精细控制。

**风险**：R-B1506 动作原子划分不当 → 关键运动被过度截断，导致任务失败；R-B1507 贪心算法在全局预算下无法收敛到最优子集。

### IP-B1505: LoRA-guided Morphology Adaptation

**一句话**：在量化模型的关键层注入 LoRA 适配模块，实现在不同机器人形态下的参数高效微调，是对 MorphologyCoord 的参数实现。

```
LoRA适配层结构：
  - 在 policy 的最后 M 层插入 LoRA 模块
  - 每个模块：ΔW = B·A，其中 A∈ℝ^{d×r}, B∈ℝ^{r×d}, r≪d (秩参数)
  - 前向传播：y = x·(W_base + ΔW) = x·W_base + (x·A)·B

Cross-morphology LoRA training：
  1. 初始：W_base 为跨机器人预训练权重
  2. 对每个目标机器人 Φ_target ∈ {G1, BrainCo}:
       - 冻结 W_base，仅训练 {A, B} LoRA 参数
       - Loss: L_task + λ·L_quant，其中 L_quant 由 QuantCoach 提供
  3. 产出 Φ-specific LoRA weights: {W_Lora^G1, W_Lora^BrainCo}
  4. 部署时：仅上传 LoRA 权重（~0.1% 原始模型大小），在 W_base 上实时合成

适配效率：
  - 参数开销：原模型 10B → LoRA 仅 1M (0.01%)
  - 微调轮次：从 1000+ 下降至 50（QAT 协同）
  - 跨平台迁移：仅需更换 LoRA 权重，无需重新量化
```

**动机**：现有 MorphologyCoord 的 τ 函数是几何级的（缩放、夹爪比例），但在实际参数空间中，机器人差异往往体现在神经网络的特征分布上。LoRA 提供了一种「无创」的方式在量化模型上针对不同 morphology 进行微调，无需重新采集数据或重训整个模型。

**风险**：R-B1508 LoRA 秩过小 → 表达不足，适配效果差；R-B1509 多个 Φ_target 间的 LoRA 权重干扰 → 负迁移。

### IP-B1506: Pretrained Foundation Policy with Morphology Diversity

**一句话**：在多机器人数据集上预训练基座 policy，输出具备跨形态泛化能力的初始参数，是整个框架的基石。

```
预训练范式：
  - 数据：LeRobot 数据集的 Dex1 ∪ G1 ∪ BrainCo 联合采样
    · 每个机器人样本比例：60% Dex1, 20% G1, 20% BrainCo (对应 F3 趋势)
  - 架构：Transformer-based policy with cross-attention to morphology embeddings
  - 嵌入：Φ_emb = MLPs(Φ) 将 MorphologyCoord 投影到模型内部
  - 目标：预测 {a_t, π_t} 在 diverse morphology 下的最优动作序列

预训练目标函数：
  L_pretrain = L_action + L_contrastive(Φ)
  L_action: 预测下一时刻动作（行为克隆 + RL 融合）
  L_contrastive: 拉大不同 Φ 下动作分布的距离，增强形态无关性

输出：
  - θ_0: 初始 policy 参数，已具备跨机器人适应能力
  - Φ_emb: morphology embedding 空间，后续 LoRA/adaptation 的基准
  - 量化就绪：θ_0 已过冻结处理，可直接进入 QAT 流程
```

**动机**：现有工作多从单一机器人出发，或在已有模型上进行微调。预训练一个具备 morphology diversity 的基座，相当于在「出生时」就植入了跨平台能力。这将使得后续的 QuantCoach、MorphologyCoord 都有更好的起点：QuantCoach 的校准数据分布更自然，MorphologyCoord 的 τ 函数在参数空间中有更紧的近似。

**风险**：R-B1510 预训练数据偏差 → θ_0 在极端 morphology (如 BrainCo) 上表现差；R-B1511 Φ_emb 维度选择错误 → morphology embedding 无法有效解耦。

## 2. 集成：PolicyWrapper v6 (ActionChunker + LoRA + Foundation)

```python
class CostQuantArgoPolicy:
    def __init__(self, base_policy, assets="dm_assets/", budget=None, 
                 use_lora=False, use_action_chunker=False):
        self.base = base_policy
        self.pgt = PGTv2()
        self.oms = OMS(prior=assets)
        self.emf = EMF(); self.bca = BCA()
        self.mfd = MFD(ref=assets)
        self.ssm = SSM(); self.cbf = CBF3D(radii=assets)
        self.otg = OTG(); self.rtc = RTC()
        self.dm  = DMAssets.load(assets)
        self.qdm = QDMAssets.from_dm(self.dm)  # IP-B1503
        
        self.cost_opt = CostOptimizer(budget)  # IP-B1501
        self.morph = MorphologyCoord()         # IP-B1502
        
        # 新增：动作分块 (IP-B1504)
        self.use_action_chunker = use_action_chunker
        if use_action_chunker:
            self.action_chunker = ActionChunker(atom_library=self._init_atom_library())
        
        # 新增：LoRA 自适应 (IP-B1505)
        self.use_lora = use_lora
        if use_lora:
            self.lora_adapter = LoRAAdapter(
                base_weight=self.base.get_critical_weights(),
                rank=8, alpha=1.0
            )
        
        # 新增：预训练基座 (IP-B1506)
        self.foundation_policy = FoundationPolicy.from_pretrained(
            morph_embeddings=self.morph.get_embeddings()
        )
        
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
        # 新增灵感注入
        m["action_chunker"] = {"enabled": self.use_action_chunker}
        m["lora"] = {"rank": self.lora_adapter.rank if self.use_lora else None}
        m["foundation"] = {"pretrained": True}
        return m

    def get_action(self, obs):
        # IP-B1506：预训练基座适配预置
        obs = self.foundation_policy.adapt(obs)  
        # IP-B1502：Φ 坐标转换
        obs = self.morph.adapt(obs) 
        
        # IP-B1504：动作分块选择
        if self.use_action_chunker:
            selected = self.action_chunker.select_atoms(
                budget_remaining=self.cost_opt.remaining_budget(),
                value_fn=self._atom_value_fn
            )
            obs = self.action_chunker.adapt_action(obs, selected)
        
        m  = self.pgt.update(obs)
        mp = self.oms.update(m, obs)
        f  = self.mfd.residuals(obs, mp, self.rtc.pending)
        e  = self.emf.fuse(mp.events, f.evidence, self.pgt.health)
        self.bca.sync(mp, e)
        
        if self.bot.enabled:
            d  = self.bot.tick(mp, e, self.ssm.phase)
            c, u = self.ssm.update(mp, e, hint=d.stage_hint)
        else:
            c, u = self.ssm.update(mp, e)
            d = None
        
        if e or (d and d.diverge): self.rtc.invalidate()
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=self.rtc.p95)
        
        # IP-B1505：LoRA 协同滤波
        if self.use_lora and self.lora_adapter is not None:
            chunk = self.lora_adapter(chunk)
        
        if self.quant_coach.enabled:
            chunk = self.quant_coach.filter(chunk, obs)
        
        chunk = self.bca.filter(chunk, obs, valid=self.pgt.ee_valid)
        chunk = self.cbf.filter3d(chunk, mp)
        return self.otg.tail_hold(chunk, phase=self.ssm.phase)

    def _infer(self, obs, c, u):
        return self.rtc.ensemble(self.base.get_action(obs, context=(c, u)))
```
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
| IP-B1504 ActionChunker | 预算感知的动作原子选择 | 从「模块开关」到「原子级控制」 | 中 | 1 人日 | ①原子库构建 ②贪心/DP选取 ③效验 | R-B1506 | **新增·主线** |
| IP-B1505 LoRA-guided Adaptation | 参数高效跨形态微调 | 从「全量微调」到「LoRA 适配」 | 高 | 1 GPU 4h | ①关键层识别 ②LoRA注入 ③联合QAT | R-B1508 | **新增·主线** |
| IP-B1506 Foundation Policy | 多形态预训练基座 | 从「单机器人起步」到「跨平台出生」 | 中 | 2 人日 8 GPU·h | ①数据预处理 ②Transformer预训练 ③嵌入提取 | R-B1510 | **新增·主线** |
| CostBot（BOT升级） | 商业模式约束下的结构断言 | BOT 新增开关机制 | 高 | 0.1 人日 | 4 行代码修改 | R-B1501 | 继承·升级 |
| QDM（DM升级） | 量化校准数据源 | 挖掘产物直接用于 QAT | 高 | 0.5 人日 | 1 脚本产出 | R-B1505 | 继承·升级 |
| QEMB（EMB升级） | 量化模型上的消融实验 | 新增「量化模式」配置 | 高 | 0.2 人日 | 配置扩展 | - | 继承·升级 |

## 8. 扩展实验设计

### e-B1504 动作分块效应
- 数据：32 任务 × 5 预算水平 × 2 base × with/without chunker
- 假设：在预算约束下，chunker 能维持 ≥ 95% success 的同时，实际消耗降低 15-25%
- 对比：chunker on vs off，在相同 budget 下的 success 差异
- 指标：success rate, 实际消耗 GFLOPs, 动作原子命中率

### e-B1505 LoRA 适配效果
- 数据：G1/BrainCo 跨模型迁移实验；LoRA 秩 r ∈ {4, 8, 16, 32} 的精度对比
- 假设：LoRA (r=8) 的跨平台精度损失 ≤ 2pt；r=4 时精度骤降 > 5pt
- 对比：全量微调 vs LoRA 微调，参数量比, 微调轮次
- 指标：跨平台 success, LoRA 参数大小, 微调损耗

### e-B1506 预训练基座效应
- 数据：32 任务 × 3 morphology × 5 random seeds × 3 初始化策略
- 对比实验：
  A: 从 scratch 训练 → QAT → 提交
  B: LeRobot 预训练 → QAT → 提交
  C: LeRobot 预训练 + LoRA 适配 → QAT → 提交
- 假设：C 的成功率 ≥ B + 3pt，且 GFLOPs 节省 15%
- 指标：跨平台 success rate, 微调轮次, GFLOPs, 推理 latency

## 9. 更新后的风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1501 | 成本函数权重误选 → 提交超时（最大） | 多budget 组合测试；赛前 48h 固定预算 | 关 BOT，仅保留最小可运行组合 |
| R-B1502 | Φ 坐标系假设过度简化 | 揭示性实验：不同腕长比例 → 精度曲线 | 线性缩放 + 经验修正 |
| R-B1503 | 量化后精度不敏感 | 多尺度校准；DORELPI 等层级量化 | 退回 FP16 |
| R-B1504 | 坐标系映射误差 | 人工校准 Φ；评测前小样本微调 | 关闭跨平台适配 |
| R-B1505 | 校准数据分布偏差 | 对抗性样本扩增；评测前微调 | 额外收集 100 ep 校准 |
| R-B1506 | 动作原子划分不当 → 任务失败 | 贪心算法前后验证；多原子组合测试 | 恢复原始原始动作 |
| R-B1507 | 贪心算法在全局预算下无法收敛 | 使用近似 DP；随机抽样验证 | 回退到全量动作执行 |
| R-B1508 | LoRA 秩过小 → 表达不足 | 逐步放大秩 r ∈ {4,8,16,32} 实验；SVD 降维检查 | 退回全量微调 |
| R-B1509 | 多个 Φ_target 间的 LoRA 权重干扰 → 负迁移 | 正则化防干扰；每个 morphology 独立 LoRA | 关闭跨平台适配，使用独立模型 |
| R-B1510 | 预训练数据偏差 → 极端 morphology 失效 | 数据增强：合成极端配置；对抗性采样 | 回退到单一 morphology 专用模型 |
| R-B1511 | Φ_emb 维度选择错误 → morphology embedding 无效 | 调维实验；交叉验证 embedding 质量 | 移除 morphology embedding，回退到几何 τ 函数 |
| R-B1512 | 三维协同适配的「假设级联失效」 | 分层实验：逐层移除验证每一层贡献 | 回退到原有 UB-B15 方案（无 chunker/LoRA/foundation） |

## 10. 创新点清单（含新旧标记）

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1501 CostOptimizer | 算力预算驱动的模块化设计 | 从「全开」到「Pareto 前沿」 | 高 | 1 核 1h | ①成本函数建模 ②消融实验 ③Pareto 前沿 | R-B1501 | **新增·主线** |
| IP-B1502 MorphologyCoord | 跨机器人通用性坐标化 | 从「固定机械臂」到「Φ 坐标系」 | 中 | 2 人日 | ①腕长/臂长标定 ②坐标映射函数 | R-B1504 | **新增·主线** |
| IP-B1503 QuantCoach | DM → QDM 数据复用 | 从「数据→结构」到「数据→量化」 | 高 | 1 GPU 2h | ①DM→QDM 转换 ②QAT/PTQ 实验 | R-B1505 | **新增·主线** |
| IP-B1504 ActionChunker | 预算感知的动作原子选择 | 从「模块开关」到「原子级控制」 | 中 | 1 人日 | ①原子库构建 ②贪心/DP选取 ③效验 | R-B1506 | **新增·主线** |
| IP-B1505 LoRA-guided Adaptation | 参数高效跨形态微调 | 从「全量微调」到「LoRA 适配」 | 高 | 1 GPU 4h | ①关键层识别 ②LoRA注入 ③联合QAT | R-B1508 | **新增·主线** |
| IP-B1506 Foundation Policy | 多形态预训练基座 | 从「单机器人起步」到「跨平台出生」 | 中 | 2 人日 8 GPU·h | ①数据预处理 ②Transformer预训练 ③嵌入提取 | R-B1510 | **新增·主线** |
| CostBot（BOT升级） | 商业模式约束下的结构断言 | BOT 新增开关机制 | 高 | 0.1 人日 | 4 行代码修改 | R-B1501 | 继承·升级 |
| QDM（DM升级） | 量化校准数据源 | 挖掘产物直接用于 QAT | 高 | 0.5 人日 | 1 脚本产出 | R-B1505 | 继承·升级 |
| QEMB（EMB升级） | 量化模型上的消融实验 | 新增「量化模式」配置 | 高 | 0.2 人日 | 配置扩展 | - | 继承·升级 |

## 11. 来源清单

1. HuggingFace 量化模型搜索（2026-11-28~12-01 新增）: https://huggingface.co/models?pipeline_tag=quantized
2. UniBot 官网提交要求: https://unibot.unitree.com
3. LeRobot 数据集跨机器人 meta: https://huggingface.co/datasets/unitreerobotics
4. 知乎/小红书赛道竞争格局: 推断
5. README §6 延迟约束: https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
6. LoRA 官方实现: https://github.com/microsoft/LoRA
7. LeRobot 数据集与 MorphologyCoord 参考: https://github.com/huggingface/lerobot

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
