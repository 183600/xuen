<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B14（灵感循环 · 行为树 / 演示方案 / 对比实验）

**本轮随机灵感词**：行为树、演示方案、对比实验

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」理解。官网复核（2026-12-04）：四页均无变化——32 任务 / 32000 episodes / 169h、提交流程与 §6 交互质量条款不变，**leaderboard 与 runs 仍 Coming Soon**（逐次评测「完整评测视频」仍是最值得等的对手情报源）。灵感循环顺延编号 UB-B14；B13 的 ATLAS 子线（OMS/EMF/BCA/PGT-v2）整体继承，本轮开启「ARGO」子线：结构先验的三条注入路径。

**本轮定位**：B11-B13 建成的栈是「度量（PGT）—地图（OMS）—融合（EMF）—仲裁（BCA/DSR）—节奏（RTC/MFD）」，但至今**没有任务级结构**：SSM 只是观测侧的阶段分类器，栈知道「发生了什么」，不知道「任务本应走到哪、脱轨了多远、恢复应回到哪一步」。本轮三个灵感词恰好合成一个方向——**结构先验的三条注入路径**：行为树 = 结构的运行时表示（编排层 BOT）；演示方案 = 结构的离线来源（演示挖掘 DM）；对比实验 = 结构的校准方法（实验矩阵 EMB）。三者闭成一条管线：**DM 从 32k 演示离线挖出结构 → BOT 在运行时执行并守护结构 → EMB 用矩阵实验校准结构参数**。全部仍是 base 无关 wrapper 组件。

**检索核实与对 B13 的修正**（全部 2026-12-04 检索）：

1. **（修正）unifolm-vla 并非近期更新**：GitHub 单仓 API 显示 push 2026-01-29；B13 的「2026-11-30 更新」是把 org 列表其他仓库的时间误读到了它头上。unifolm-wla（push 2026-09-29）、unifolm-world-model-action（push 2026-03-18）均未归档。base 候选情报以本条为准。
2. **（新）官方数据资产在挑战集之外持续扩张**：HF 上 2026-11-14~11-20 新增一批 Apache-2.0、1000 episodes 标准规模数据集——G1_Dex1_Packaged_Bread、Wash_Cherries、Toolbox_Storage、Tie_Sandal_Straps、Take_Out_The_Fan_And_Turn_It_On、Store_The_Badminton_Balls、Pink_Tool_Storage_Hard、Assemble_Stool、Fold_Clothes（1000 ep / 1.18M frames / 10.9h）与 G1_Brainco_Make_Sandwich（BrainCo 灵巧手末端）。**挑战 32 任务集（10-14 批）未变**——这批是训练资产而非新赛道；对通才模型训练合法可用（评测只看表现），对 wrapper 的 DM 管线也是额外结构挖掘素材。
3. **（新）数据集 schema 全貌**（StackBowls README）：数据侧字段远比评测 obs 丰富——`state_torso`(6)、`ee_pose_gripper_torso`（torso 系）、`waist_state_joint`(3)、`action_torso`、`action_d435`、`base_command`、`gripper_controls`、`recomputed_ee_valid`(1)；图像为 head_stereo_left/right + wrist_left/right。→ torso↔base 变换、相机-躯干外参可直接从数据学；`recomputed_ee_valid` 提示 ee FK 存在无效帧，BCA 消费评测 ee 位姿时须健壮（无效时跳过对约束）。
4. **（新）数据规模**：G1_Dex1_* 数据集已见 100 个（API 上限截断），G1_Brainco_* 49 个——官方数据生态双末端并行扩张（评测只用 Dex1）。
5. LeRobot v3 结构复核：`meta/tasks.parquet`（语言指令）、`meta/info.json`、`meta/stats.json`、`meta/episodes/`——DM 管线可按 episode 元数据批量回放。
6. example_policy.py 复核一致：`lower_body` 在最小键声明内（[-4,-2,0]）、cam_right_high 不在——B13 结论维持。
7. README §5（N 连续端口/状态隔离）与 §6（延迟稳定性与动作统计规律影响可信度）复核一致——EMB 的回归纪律与 §6 直接相关。
8. 规则手册（feishu zh/en）仍登录墙；「榜首 <30%」仍为用户先验，未核实。
9. DuckDuckGo/Bing HTML 搜索被反爬拦截，新闻侧无增量可采；以官网与 GitHub/HF 一手源为准。

**直觉与动机**：

1. **行为树 → 编排层，而非规划器**：BT 不负责「想出动作」（那是 base 的事），只做三件事——①上下文注入：活动节点给 SSM 的 (c,u) 提供结构语义；②恢复决策：结构断言失败时回退到最近稳定节点，恢复策略查 DM 片段库；③结构记账：memory Sequence 记忆已完成步骤，已 placed 的资产永不重做（步骤分防守的运行时形式化）。SSM 与 BT 的关系是「观测 vs 期望」：SSM 说 base 在做什么，BT 说任务本应处于什么阶段；偏差 d_align 就是「任务脱轨」信号——B11 DSR 的逐事件恢复由此升级为**结构驱动恢复**。BT 模板按任务族参数化（单臂抓放/双臂对称/双臂交接/插入工具/堆叠），条件谓词全部读 OMS/EMF/PGT——B13 的地图与证据融合在 BT 里找到消费方，也首次被「任务结构」串成整体。
2. **演示方案 → 别人拿 32k 演示训模型，我们再免费挖一层结构**：32.2k episodes 的「第二用途」是结构知识库。离线批量回放（5Hz 重采样 + PGT/OMS）即可从每段演示无监督挖出四类资产：**阶段时序图**（先抓后放、双臂先后/交接结构）；**布局先验**（初始/目标位置分布 → OMS 初始置信、PGT ROI）；**物体尺度表**（CBF 避让半径、bi-H 测高先验）；**恢复片段库**——演示中人类的失败-纠正片段（抓空重试、掉落重抓、放置失败重放），由阶段串的非单调模式自动检出。核心洞见：评测里一定会出错，而「怎么从错误里恢复」在演示数据里是现成的人类答案；头部端到端方案把这些片段和正确片段一起喂进梯度里平均掉了，我们把它们显式提取为恢复模板——这是榜单方案几乎不可能拥有的免费结构先验。
3. **对比实验 → 从调参到可证伪的取舍**：真机评测有真实随机性（初始布局、人为干扰时机），没有方差估计，一切「提升 2pt」都可能只是噪声。EMB 把 B13 的 e-B130x 升格为工程纪律：配置驱动矩阵（任务×场景×模块开关×base×种子）、同段配对 A/B、显著性门槛（Δ≥3pt 且配对 p<0.05 才采纳）、base 无关性验证（≥2 个 base 上 wrapper 增益方向一致才算数）、发布前标准回归集（32 任务×≥20 段，快筛/标准/全量三档）。README §6 明说延迟稳定性与动作统计规律会影响可信度评估——回归纪律同时是可信度工程。

**直觉核心洞见**：

- **结构是免费的，问题只是从哪取**：任务结构信息同时存在于（a）演示数据里（DM）、（b）语言指令里（OMS grounding）、（c）运行时观测里（SSM/BT 对齐）。B11-B13 用了 (b)(c)，本轮补上 (a)——三者第一次闭环。
- **失败片段比成功片段值钱**：成功率 30% 量级的赛事里，恢复能力直接兑换成分数；演示中的纠正行为是被所有人忽略的监督信号。
- **没有显著性门槛的实验都是自欺**：先建方差估计，再谈改进；否则一切模块取舍都是在拟合噪声。

**形式化骨架**：

- BT：T=(V,E)，Reactive Selector 优先级 Intervention>Safety>Recovery>Task（Task 为 memory Sequence）；谓词 = MapQuery(OMS)/EventQuery(EMF)/PoseQuery(PGT)。
- 结构断言：d_align(t)=dist(σ_SSM(t), σ_BT(t))>θ_div → diverge 事件 → 恢复计划 = DM 片段库最近邻模式；memory 完成节点集合在恢复切换下单调不减（placed 资产不被重复操作）。
- 阶段分段：g(帧序列)→7 阶段串（free/approach/pregrasp/grasp/transport/place/retreat），按 gripper 事件 + ee 速度分位 + 持有状态转移切分；一致性 = 同任务跨演示编辑距离中位数。
- 恢复片段：阶段串局部非单调模式（place→grasp=放置失败重做；grasp→approach=抓空重试；transport→grasp=掉落重抓）→ 聚类 K 类恢复模式，各带参数（重试上限、重抓位姿偏移分布）。
- EMB 采纳规则：Δ≥3pt ∧ 配对 p<0.05（回放方差估计；真机方差比 λ≥1 保守上界）。

**最大风险 R-B1401**：挖掘出的结构在评测泛化变体（未见物品/位置/背景）下失配 → 模板只编码「阶段结构」不编码实例，grounding 动态绑定，阶段图允许跳段（缺省默认为可跳过节点）；一切结构资产在 EMB 里按开/关可消融，失配即关。次级风险 R-B1402：DM 分段噪声（演示本身冗余）→ 鲁棒统计 + 跨演示聚类 + 抽样人工核对。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B14 产物：ARGO —— 行为树编排 × 演示挖掘 × 实验矩阵

> 承接 UB-B13（ATLAS）。本轮新增 3 个核心点（IP-B1401 BOT / IP-B1402 DM / IP-B1403 EMB），升级 3 个继承点（DSR→v2、SSM→对齐、MFD→参照分布），修正 1 处 B13 事实误读（unifolm-vla 时间）。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | 官网四页复核：32 任务/32000 episodes/169h 不变；提交流程（登记→预约→自动连真机→成功率+步骤分实时上榜）不变；leaderboard/runs 仍 Coming Soon | unibot.unitree.com（index/challenges/leaderboard/runs.html） | 2026-12-04 |
| F2 | README §1-§6 复核一致：metadata 契约、obs/action 目录、token 双处校验、§5 N 连续端口 8765..8765+N−1 + 并发/状态隔离、§6 延迟稳定性与动作统计规律影响可信度评估 | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 2026-12-04 |
| F3 | example_policy.py 复核：chunk=8、lower_body 在最小键声明（[-4,-2,0]）、cam_right_high 不在声明中、图像栈 [-10,-5,-2,0] | 同上 example/example_policy.py | 2026-12-04 |
| F4 | **修正 B13**：unifolm-vla push=2026-01-29（非 11-30，B13 误读 org 列表时间）；unifolm-world-model-action push=2026-03-18；unifolm-wla push=2026-09-29；均未归档 | api.github.com/repos/unitreerobotics/{unifolm-vla,unifolm-world-model-action,unifolm-wla} | 2026-12-04 |
| F5 | **挑战集外新数据批次（2026-11-14~11-20）**：G1_Dex1_Packaged_Bread、Wash_Cherries、Toolbox_Storage、Tie_Sandal_Straps、Take_Out_The_Fan_And_Turn_It_On、Store_The_Badminton_Balls、Pink_Tool_Storage_Hard、Assemble_Stool、Fold_Clothes、G1_Brainco_Make_Sandwich；挑战 32 任务集（10-14 批）未变 | HF datasets API author=unitreerobotics（lastModified 排序） | 2026-12-04 |
| F6 | Fold_Clothes README：1000 episodes / 1,177,275 frames / 10.9h / 30Hz / 双臂 / 随机放置于臂运动范围与头相机视野内 / 「数据非一次采集，条目间存在差异，训练需考虑」；license Apache-2.0 | HF G1_Dex1_Fold_Clothes README | 2026-12-04 |
| F7 | StackBowls README 数据 schema 全貌：含 state_torso(6)、ee_pose_gripper_torso、waist_state_joint(3)、action_torso、action_d435、base_command(4)、pivot(7)、gripper_controls(4)、recomputed_ee_valid(1)；图像 head_stereo_left/right + wrist_left/right | HF G1_Dex1_StackBowls README | 2026-12-04 |
| F8 | G1_Dex1_* 数据集 ≥100 个（API limit 截断）、G1_Brainco_* 49 个；LeRobot v3：meta/{tasks.parquet, info.json, stats.json, episodes/} | HF datasets API + StackBowls meta tree | 2026-12-04 |
| F9 | 规则手册（feishu zh/en）登录墙（B13 已实测，本轮未重试）；「榜首 <30%」仍为用户先验未核实 | — | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1401 BOT：行为树编排层（Behavior-Orchestration Tree）

**一句话**：以参数化行为树为运行时任务结构——Reactive Selector 优先级（Intervention > Safety > Recovery > Task），条件谓词全部读 B13 的 OMS/EMF/PGT；BT 只做上下文注入、结构断言驱动的恢复、memory 记账三件事，绝不指挥具体动作（那是 base 的事）。

```
树骨架（抓放任务族模板，32 任务参数化实例）:
  Root(Reactive Selector, 优先级降序):
    1. Intervention 子树 ← EMF 事件（人为干扰/掉落/误抓）挂起主分支
    2. Safety 子树       ← CBF3D/BCA 使能开关
    3. Recovery 子树     ← 结构断言失败时激活; 参数查 DM 恢复片段库
    4. Task 骨架(memory Sequence):
       Locate(target∈T) → Approach → Grasp → Verify(held) →
       Transport → Place → Verify(placed) → [双臂任务: 角色序列/交接节点]
       （节点缺省可跳过: 泛化变体下允许阶段缺失）

Algorithm BOT-Tick (每步, O(depth)):
  1. 更新谓词: MapQuery(OMS: is_placed/held_by/dist)、EventQuery(EMF)、PoseQuery(PGT)
  2. tick: 沿活动路径评估; memory Sequence 完成节点集合单调不减
     （invalidation 仅由 REMOVE(placed) 真实损失触发）
  3. 结构断言: d_align = dist(ssm.phase, bt.expected_stage) > θ_div
     → diverge 事件 → 恢复计划 = DM 片段库最近邻模式（含重试上限）
  4. 输出: d = {stage_hint, context(c,u 增量), diverge, recovery_plan}
  干预纪律: 仅在断言失败/事件到达时改变行为; 触发率日志目标 ≤5%
```

**任务族模板**（推断，按 32 任务名分组）：单臂抓放（PackPhone/StoreEarphones…）、双臂对称（ArrangePlates/StackBowls…）、双臂顺序/交接（SyringeWaterTransfer/ZipUp…）、插入工具（PlugCharger/Unlock…）、堆叠（PaperCupStacking/SpellRobot…）。每实例仅参数化：目标地标数、placed 判据、双臂角色。

**动机**：SSM 与 BT 构成「观测 vs 期望」对——B11 DSR 从逐事件恢复升级为结构驱动恢复；步骤分防守从「CBF 被动物理保护」升级为「memory 记账 + 回退到最近稳定节点」的主动结构保护。

**风险**：R-B1401 结构失配泛化变体（最大）；R-B1403 BOT 与 base 冲突。

### 1.2 IP-B1402 DM：演示挖掘管线（Demonstration Mining）

**一句话**：32.2k 演示的「第二用途」——离线批量回放 PGT/OMS，无监督挖出四类结构资产（阶段时序图 / 布局先验 / 物体尺度表 / 恢复片段库），喂养 BOT/MFD/CBF/OMS 四个模块；零 GPU、一次离线、全 base 通用。

```
Algorithm DM-Mine (离线, 一次性):
  输入: 32 个 G1_Dex1_* 子集 (LeRobot v3 parquet, meta 可批量枚举; F8)
  for each episode (重采样 30Hz→5Hz):
    1. 回放 PGT/OMS → 地标轨迹 + 夹爪/ee 速度/持有状态序列
    2. 阶段分段 g(): free→approach→pregrasp→grasp→transport→place→retreat
       （gripper 开合事件 + ee 速度分位 + 持有状态转移切分）
    3. 恢复片段检出: 阶段串局部非单调模式
       place→grasp = 放置失败重做; grasp→approach = 抓空重试;
       transport→grasp = 掉落重抓  → 跨演示聚类 K 类恢复模式
       （各带: 重试上限、重抓位姿偏移分布、成功率先验）
    4. 统计: 初始/目标布局分布(位置先验→OMS 初始置信/PGT ROI);
       物体尺度表(直径/高度→CBF 半径/bi-H 测高先验);
       双臂时序图(谁先动/交接点→双臂模板角色);
       正常残差分布→MFD 参照(替代手工阈值)
  输出: assets/{stage_graph, layout_prior, scales, recovery_patterns, mfd_ref}
  成本: 32.2k ep × ~1200 帧 × 5Hz × PGT 2ms ≈ 3.5 CPU·h; 16 核 <1h（推断）
```

**核心洞见**：演示中的失败-纠正片段是最值钱的部分——端到端训练把它们在梯度里平均掉，DM 把它们显式提取为恢复模板。评测成功率 30% 量级（用户先验，F9）意味着恢复能力直接兑换分数。

**风险**：R-B1401 挖掘结构失配评测变体；R-B1402 分段噪声 → 鲁棒统计 + e-B1401 抽样核对；R-B1405 恢复片段过拟合演示者习惯 → 跨演示聚类取众数、保留 top-K 多样模式。

### 1.3 IP-B1403 EMB：实验矩阵 harness（Experiment Matrix & Baseline）

**一句话**：把 B13 的 e-B130x 从「实验设计」升格为工程纪律——配置驱动矩阵、同段配对 A/B、显著性门槛、base 无关性验证、发布前标准回归集（同时服务 README §6 可信度条款）。

```
harness: config = {task_subset, scenario, module_switches, base, seed}
指标分层: 任务成功率 / 步骤分代理 / 事件 F1 / 干预率 / 延迟统计(§6)
显著性: 同一回放段配对 A/B → Δ成功率 ≥ 3pt 且配对 p<0.05 才采纳
  （方差由回放注入的重复实验估计; 真机方差比 λ≥1 保守上界）
base 无关性: ≥2 base × {wrapper on/off} → 增益方向一致性矩阵
  （没有它, 所有 wrapper 收益可能是单 base 的偶然）
回归门槛: 标准回归集 32 任务 × ≥20 段; 快筛 2min / 标准 15min / 全量三档
  发布前必跑; 任一任务步骤分代理回退 >门槛 → 拒绝发布
```

**动机**：真机评测噪声（布局/干扰时机随机）下，「先建方差估计再谈改进」；EMB 是所有结构资产（BOT/DM 产物）的开关与消融平台，失配即关。

**风险**：R-B1404 成本失控 → 三档回归集分预算。

### 1.4 继承点升级

1. **DSR → v2**：恢复策略从「逐事件规则」变为「BT 回退到最近稳定节点 + DM 片段库最近邻模式」；恢复计划带重试上限与位姿偏移先验。
2. **SSM → 期望-观测对齐**：新增 d_align 通道（BT 期望阶段 vs SSM 观测阶段），脱轨信号进入 RTC invalidate 条件。
3. **MFD → 参照分布**：正常残差参照从手工阈值改为 DM 跨演示统计（per-task 分位数表）。
4. **OMS/PGT/EMF/BCA/CBF3D/OTG/RTC**：维持 B13 设计；CBF 避让半径接入 dm.scales；BCA 消费 ee 位姿时处理无效帧（F7 `recomputed_ee_valid` 启示，推断）。

## 2. 集成：PolicyWrapper v4

```python
class ArgoPolicy:
    def __init__(self, base_policy, assets="dm_assets/"):
        self.base = base_policy          # WLA-1.0 / unifolm-vla / π0.5 ...
        self.pgt = PGTv2()               # B13: H_L/H_R + 腰门控 + bi-H + 标定健康
        self.oms = OMS(prior=assets)     # B13: 物体地图（初始置信 ← layout_prior）
        self.emf = EMF(); self.bca = BCA()
        self.mfd = MFD(ref=assets)       # 参照分布 ← DM
        self.ssm = SSM(); self.cbf = CBF3D(radii=assets)
        self.otg = OTG(); self.rtc = RTC()
        self.dm  = DMAssets.load(assets) # IP-B1402: 离线结构资产
        self.bot = BOT(dm=self.dm)       # IP-B1401: 编排树

    @property
    def metadata(self):
        m = dict(self.base.metadata)     # 与 B13 相同的收窄透传（无新键需求）
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.lower_body": [-4, -2, 0],
            "observation.images.cam_right_high": [0]}
        m["image_resize"] = {**m.get("image_resize", {}),
            "observation.images.cam_left_high":  [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist": [128, 128]}
        return m

    def get_action(self, obs):
        m  = self.pgt.update(obs)
        mp = self.oms.update(m, obs)                    # 地图 + map-diff 事件
        f  = self.mfd.residuals(obs, mp, self.rtc.pending)   # 参照=DM 分布
        e  = self.emf.fuse(mp.events, f.evidence, self.pgt.health)
        self.bca.sync(mp, e)
        d  = self.bot.tick(mp, e, self.ssm.phase)       # 结构断言+恢复决策+上下文
        c, u = self.ssm.update(mp, e, hint=d.stage_hint)
        if e or d.diverge: self.rtc.invalidate()        # 事件/脱轨 → 弃用剩余 chunk
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=2 * self.rtc.p95)
        chunk = self.bca.filter(chunk, obs, valid=self.pgt.ee_valid)
        chunk = self.cbf.filter3d(chunk, mp)            # 半径 ← dm.scales
        return self.otg.tail_hold(chunk, phase=self.ssm.phase)

    def _infer(self, obs, c, u):
        return self.rtc.ensemble(self.base.get_action(obs, context=(c, u)))

    def reset(self):
        self.bot.reset(); self.oms.reset(); self.emf.reset(); self.bca.reset()
        self.mfd.reset(); self.ssm.reset(); self.rtc.reset()
        self.pgt.reset_episode()   # H/腰门控自愈保留; 地图/缓冲清空
        self.base.reset()          # 官方语义（F2/F3）
        return {"ok": True}
```

## 3. 形式化

**定义 1（行为树与结构断言）**：树 T=(V,E)，节点类型 {Selector, Sequence(m), Parallel, Condition, Action}；σ_BT(t) = 活动路径中最深已确认节点的阶段标签；d_align(t) = dist(σ_SSM(t), σ_BT(t))；diverge ⟺ d_align > θ_div。

**命题 1（memory 单调性与资产不变式）**：memory Sequence 的完成节点集合 C(t) 在恢复切换下单调不减，除非显式 invalidation；invalidation 仅由 REMOVE(placed) 地图事件触发（物理损失）。故对任意 t，若 landmark l 的 placed 节点在 C(t) 中且 l 未被 REMOVE，则 Task 分支不会重做 l 对应子序列。证明：memory 语义下 Sequence 只增改标记位；Recovery/Intervention 分支不含 Task 子节点的完成标记；invalidation 条件由构造限制为 REMOVE(placed)。□（步骤分防守的运行时保证）

**定义 2（阶段分段与一致性）**：g(帧序列)→{free,approach,pregrasp,grasp,transport,place,retreat}*，由 gripper 事件、ee 速度分位、持有状态转移的规则切分；跨演示一致性 = 同任务演示对编辑距离的中位数 med ED。

**命题 2（恢复片段可检出性）**：失败-纠正片段在阶段串上表现为局部非单调模式（回退步长 ≥1）。若分段边界错误率 ≤ε（每边界至多引入 1 个阶段误差），则含 ≥2 步回退的片段被模式匹配检出的召回 ≥ 1−2ε。证明：片段两端边界各至多损失一个模式原子；内部阶段误差不改变非单调性。□

**定义 3（EMB 采纳规则）**：配置变更采纳 ⟺ Δ成功率 ≥ 3pt ∧ 同段配对检验 p<0.05；方差由 n 次回放注入重复估计。

**命题 3（假采纳率控制，半形式化）**：若回放注入的重复实验给出成功率方差 σ̂²，配对检验在显著性 α 下假采纳率 ≤α；真机方差 σ_real = λ·σ̂（λ≥1 未知的保守上界）时，实际假采纳率仍 ≤ α·λ，超出部分由「Δ≥3pt 门槛」的效应量约束吸收（3pt ≥ 2·1.96·σ̂ 的样本量设计）。闭式功效分析留待 e-B1403 拟合。□

## 4. 复杂度

| 模块 | 耗时 | 硬件 |
|---|---|---|
| BOT tick（O(depth) 谓词评估） | <0.1ms | CPU |
| DM-Mine（离线一次性） | ~3.5 CPU·h（5Hz；16 核 <1h） | CPU |
| EMB 快筛/标准回归 | 2min / 15min per config | CPU + 本地 base |
| B13 栈（PGT/OMS/EMF/MFD/BCA/CBF/OTG） | ~12-19ms | CPU |
| base 推理 | 50-150ms | GPU |

说明：BOT 每步评估的是活动路径（深度 ≤6），不是全树；DM 一次性成本摊销到全部任务/全部模块。

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1401 | 挖掘结构失配泛化变体（**最大**） | 只编码阶段结构不编码实例；节点缺省可跳过；EMB 开关消融 | 关 BOT 结构断言，仅保留 memory 记账 |
| R-B1402 | DM 分段噪声（演示冗余/多解） | 鲁棒统计（分位/众数）+ 跨演示聚类 | 抽样人工校对后重跑 |
| R-B1403 | BOT 与 base 冲突/过度干预 | 仅断言失败时干预 + 触发率 ≤5% 日志 | 一键旁路（回归保障） |
| R-B1404 | EMB 成本失控 | 三档回归集分预算 | 只跑标准集 |
| R-B1405 | 恢复片段过拟合演示者习惯 | 跨演示聚类取众数 + top-K 多样模式 | 只保留重试上限类参数 |
| R-B1301~07 | B13 全表维持 | 不变 | 不变 |

## 6. 继承点升级与修剪

| 旧点 | 状态 | 说明 |
|---|---|---|
| B11 DSR | **升级 → v2** | 恢复 = BT 回退 + DM 片段库最近邻模式（含重试上限/位姿先验） |
| B11 SSM | **升级** | +d_align 期望-观测对齐通道；脱轨信号入 RTC invalidate |
| B12 MFD | **升级** | 正常残差参照 ← DM per-task 分位数表 |
| B13 OMS | 维持·新消费方 | 谓词接口 MapQuery() 暴露给 BT；初始置信 ← layout_prior |
| B13 EMF/PGT-v2/RTC | 维持 | 事件流成为 BOT Intervention 分支驱动 |
| B13 BCA | 维持·健壮化 | ee 无效帧时跳过对约束（F7 recomputed_ee_valid 启示，推断） |
| B13 CBF3D | 维持·参数化 | 避让半径 ← dm.scales（替代手工逐任务调参） |
| B13 e-B130x | **升格 → EMB** | 从实验设计升为常驻 harness + 回归纪律（IP-B1403） |
| B12 SLCE / 立体蒸馏 | 维持 backlog | base 未定 |
| B13 unifolm-vla 时间情报 | **修正（F4）** | push=2026-01-29；非 11-30 更新 |

## 7. 实验设计

### e-B1401 DM 资产质量
- **数据**：32 子集全量 5Hz 回放（挖掘产物）+ 抽样 200 段人工核对
- **假设**：阶段分段边界准确率 ≥90%；恢复片段在注入失败的合成段上召回 ≥85%；布局先验与评测分布卡方一致性（p>0.05）；med ED < 2（跨演示一致性）
- **指标**：分段边界准确率、片段召回、ED 中位数、资产覆盖率（每任务均产出 stage_graph/scales）

### e-B1402 BOT 端到端（回放注入）
- **数据**：B13 扰动注入库（人为挪动/掉落/加入各 ≥100 例）× {无编排(B13 栈), +BOT}
- **假设**：干扰后任务续行成功率 +10pt；重复劳动率（已 placed 被重动次数）→ 0；干预率 ≤5%；步骤分代理提升 ≥3pt（达 EMB 采纳门槛）
- **指标**：续行成功率、重复劳动计数、干预率、步骤分代理、配对显著性

### e-B1403 EMB 校准与 base 无关性
- **数据**：≥2 base × {wrapper on/off} × 32 任务标准回归集；方差估计用 10 次重复注入
- **假设**：wrapper 增益在两个 base 上方向一致（符号一致率 ≥90%）；σ̂ 估计稳定（相对标准误 <20%）；§6 延迟统计（p95/p99）在回归中受监控
- **指标**：增益方向矩阵、σ̂、采纳/拒绝决策日志

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1402 DM | 32k 演示的结构第二用途；失败片段是免费恢复先验 | 头部方案把演示只当训练燃料 | 高（纯 CPU 离线） | 32 子集数据 + 16 核一次性 | ①回放管线 ②分段/片段挖掘 ③资产导出 | 失配 R-B1401 / 分段噪声 R-B1402 | **新增·主线·押注** |
| IP-B1401 BOT | 栈缺任务级结构；步骤分防守需记账 | SSM 观测侧 vs BT 期望侧；memory 记账+回退 | 高 | 无 | ①模板库 ②谓词接入 ③断言/恢复 | 失配 R-B1401 / 冲突 R-B1403 | **新增·主线** |
| IP-B1403 EMB | 真机噪声下无显著性=自欺；§6 可信度 | 调参 → 可证伪取舍 + 回归纪律 | 高 | 本地 CPU + 回放库 | ①harness ②方差估计 ③base 矩阵 | 成本 R-B1404 | **新增·主线** |
| DSR-v2/SSM/MFD（继承） | 结构驱动恢复 + 对齐信号 + 参照分布 | — | 高 | — | — | — | 继承·升级 |
| OMS/EMF/BCA/PGT-v2/RTC/CBF3D（继承） | B13 主线维持；新增消费方 | — | 高 | — | — | — | 继承·维持 |
| 跨端口统计共享 | 维持 backlog（R-B1306） | — | 低 | — | — | — | 隔离·backlog |
| SLCE / 立体深度蒸馏 | 维持 backlog | — | — | — | — | — | backlog |

## 9. 来源清单（检索日期均为 2026-12-04）

1. 官网四页（index/challenges/leaderboard/runs.html）：https://unibot.unitree.com
2. unibot_submission README §1-§6：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
3. example_policy.py：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py
4. GitHub 单仓 API（unifolm-vla / unifolm-world-model-action / unifolm-wla）：https://api.github.com/repos/unitreerobotics/unifolm-vla 等
5. GitHub org repos（pushed 排序）：https://api.github.com/orgs/unitreerobotics/repos?sort=pushed
6. HF datasets API（author=unitreerobotics，lastModified 排序；G1_Dex1 ≥100 / G1_Brainco 49）：https://huggingface.co/api/datasets?author=unitreerobotics
7. G1_Dex1_Fold_Clothes README（1000ep/10.9h/随机放置/数据差异声明）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Fold_Clothes/raw/main/README.md
8. G1_Brainco_Make_Sandwich README（BrainCo 末端/多步任务）：https://huggingface.co/datasets/unitreerobotics/G1_Brainco_Make_Sandwich/raw/main/README.md
9. G1_Dex1_StackBowls README（schema 全貌）+ meta 树（tasks.parquet/info.json）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_StackBowls
10. 「榜首成功率 <30%」：用户先验，仍未核实（榜单 Coming Soon）

## 10. 本轮最值得押注

**DM（演示挖掘管线）**——把 32k 演示当结构知识库而不是训练燃料：零 GPU、一次离线，挖出的恢复片段库同时喂养 BOT 恢复、MFD 参照、CBF/OMS 先验；「人类演示中的失败-纠正片段」是榜单端到端方案几乎不可能想到去提取的免费结构先验。
<!-- ARTIFACT:END -->
