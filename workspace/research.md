<!-- IDEA:START -->
### 第 1 轮灵感驱动研究记录（UniBot 赛道 · 灵感词：Isaac Sim / 对比实验）

**本轮性质**：灵感驱动循环新一轮（本轮灵感词与状态文件上一份「桌面操作 / 长程任务 / 预训练」不同）。按要求整体覆盖想法区。产物区**不推倒重来**：继承 IP-U1~U12 骨架，新增 U13~U16。本轮不把旗舰从 EPSM 换成另一个"更性感"的模型，而是给 EPSM 补上它最缺的两样东西——**可判定的真值**与**可因果归因的实验**。

**0. 先厘清上一轮留下的真正缺口**

上一轮已经把"该做什么"讲得很满（EPSM / DPP / PRDS / BACS / FDF），但有三个硬缺口没有被解决：

- **真值缺口**：94 个得分点里大量是软真值（"盖合上了吗""折叠到位了吗"）。判据 F1 未知，回滚标签靠合成或人工，评测与训练都建立在"我们相信判据是对的"之上。
- **归因缺口**：上一轮 E3 是 A→B→C→D→E→F 的**顺序单因素（OFAT）消融**。它把"先加谁"的顺序效应、模块间交互、以及"多加算力 / 挑到好种子"的收益混在一起，无法回答"U8 的回滚模块到底贡献了多少分"。
- **迁移缺口**：没有榜单、真机样本少（E4 只有 8×4×10×3）。任何结论都可能只是这台桌面、这批种子的偶然，却会被当成普遍规律写进方案。

本轮两个灵感词正好一一对上：**Isaac Sim 补真值与反事实**，**对比实验补归因与迁移**。

**1. 直觉一：Isaac Sim 不是"数据工厂"，而是"可执行的计分协议"**

直觉上大家把 Isaac Sim 当"生成更多训练数据"的仿真器。但本赛更值钱的用法是反过来：**把官方 94 个得分点写成 Isaac Sim 里的可执行谓词**。一旦每个节点都能在场景状态上求值（物体位姿、接触集合、关节角、容器占据、拉链缝隙、插孔相对位姿），仿真轨迹就自带逐节点真值、逐时刻回滚事件、以及"同一场景只改一个因素"的反事实分支。这同时解决了三件事：判据的监督标签、回滚的正样本、以及 unseen-item 所要求的"与身份无关"的几何判据。

工程可行性也比想象中高：宇树官方已开源 `unitree_sim_isaaclab`（Isaac Lab 3.0 / Isaac Sim 6.2，支持 G1-D 与 G1-29DoF + Dex1），而且**与真机使用同一套 DDS 话题**。这意味着同一个提交客户端可以同时打仿真和真机——这正是配对对比实验需要的"同一策略、同一接口、两个保真度"。

**2. 直觉二：对比实验不是"多跑几组"，而是"把混杂因素一个个钉死"**

大部分机器人消融是 OFAT：加模块 A 跑一次，加模块 B 跑一次，谁涨分谁留下。它有三个系统性错误：① 漏掉交互（两个模块单独都小、合起来才大）；② 把"多花的算力 / 参数 / 挑到的种子"误当成结构收益；③ 用同一小评测集调参又评测，产生选择偏差。

严谨的做法是**因果实验设计**：用配对种子 / 公共随机数消除场景方差；用因子设计估计主效应与交互；用计算量匹配的安慰剂对照隔离结构；用预注册 + 多重比较校正 + 效应量置信区间控制"研究者的自由度"；用多保真（仿真大 N 筛选、真机小 N 确认）并以实测的 sim-real 排序相关决定"能不能信仿真"。

**3. 两词交汇：把 EPSM 从"信念"变成"可证伪的因果主张"**

- Isaac Sim 给 EPSM 提供：节点真值（判据的监督与评测）、反事实回放（官方 h1/h4 的位移 / 替换 / 回滚 / 移除 / 占据 / 复位剧本）、以及可复现的成对实验台。
- 对比实验给 EPSM 提供：每个模块的因果效应、模块间交互、以及在 sim-real 排序迁移率约束下的上线规则。
- 合起来一句话：**先把 94 个得分点编译成可执行谓词，再用反事实分支造出成对数据，最后用计算匹配的因子实验判定"哪个模块、在什么条件下、以多大置信度、值多少分"。**

**4. 严谨定义（把上面的直觉钉死）**

- **定义 1（检查点谓词）**：任务 τ 的节点 i 对应谓词 `P_i: S → {0,1}`，S 为仿真状态（对象 6D 位姿、接触集合、关节角、容器占据体素、铰链角、拉链缝隙、插孔相对位姿等）。节点完成定义为 `P_i` 在稳定窗口内持续为 1（带迟滞）。任务分 `S(ξ)=Σ_i w_i·1[∃t, P_i(s_t)=1 且其后不回滚]`。谓词不含物体类别名，只含几何 / 关系量。
- **定义 2（反事实分支）**：给定事实轨迹 ξ 与分支点 t（节点 k 完成时刻），对官方干扰 `do(X=x)`，`x ∈ {位移, 实例替换, 回滚, 移除, 占据, 复位}`，反事实轨迹 `ξ^{do(x)}` 由 `s_t ← I_x(s_t)` 后以同一策略 π 续演得到。节点 j 的配对因果效应 `Δ_j(x)=E[P_j(ξ^{do(x)})]−E[P_j(ξ)]`，用公共随机数使两臂共享同一场景与噪声。
- **定义 3（计算匹配安慰剂）**：对照模块 `φ_⊥` 与处理模块 `φ` 在参数量、FLOPs、延迟、训练 token 上相同，但输入 / 标签被随机化（信息被摧毁）。结构效应 `Δ_struct=E[score(π+φ)]−E[score(π+φ_⊥)]`；它才是"结构本身"的因果贡献。
- **定义 4（仿真-现实排序迁移）**：对 M 个候选，sim 分数 `s^sim` 与 real 分数 `s^real` 的 Kendall τ（或 Spearman ρ）即保真度。上线规则：仅当 ① sim 配对效应置信区间不含 0 且超过最小实用效应 `δ_min`，② 真机校准面板上符号一致，③ 实测 ρ 足以支持该决策时，才推广。

**5. 自我批判（本轮主动否掉的路子）**

- 否掉"用 Isaac Sim 大规模生成数据直接训练动作头"：仿真接触 / 柔性 / 透明物体与真机有系统偏差，直接进动作回归会把伪影学进策略。→ 仿真只进**判据 / 表征 / 反事实**通道，动作头仍以真机 32k + 同构池为主。
- 否掉"用仿真绝对分数预测榜单"：REALM（Isaac-Sim 系）在 VLA 排序上的平均 ρ≈0.70，且 vision / language 维度只有 0.60；绝对分数不可迁移。→ 只用**同策略的配对差值**与**排序**，并实测迁移率。
- 否掉"继续 OFAT 消融"：见 §2，交互与算力混杂会把结论带偏。→ 升级为因子 + 安慰剂 + 配对。
- 保留的风险：仿真场景重建与官方真机桌面 / 物体 / 人手干扰不一致；谓词可能被"投机满足"（从高处丢进容器也算占据）。

**6. 本轮的可证伪验证计划**

- 本周：完成 32 任务 × 94 节点的谓词表与 `nodes_sim.json`；抽 20 条 / 任务做谓词-人工一致率。
- 下周：搭 8 任务仿真面板，跑因子实验的统计功效模拟（已做，见产物区 §6）与 8×3×5 真机校准面板。
- 判读规则：若谓词一致率 <0.85 或 sim-real 行为维度 τ<0.5，则 U13/U16 降级为"仅离线诊断"，不进入上线决策；否则 U15 升为所有后续实验的强制协议。

**7. 本轮最大风险**

最大的风险不是仿真跑不起来，而是**仿真把"错误的东西"排对了序**——一旦 sim-real 迁移率低而我们又用它做上线决策，实验台会以科学的名义放大错误。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点清单（第 1 轮 · Isaac Sim / 对比实验版）

> 迭代规则：继承 IP-U1~U12（只做状态更新与合并），新增 IP-U13~U16；不推倒重来。
> 全部外部信息检索日期 **2026-11-28**。本轮**未运行 Isaac Sim**（本机无 GPU、未安装 `isaacsim`），因此文中所有"实验结果"均为**统计方法学模拟**（合成数据，脚本可复现，见 §6.2），不冒充真机 / 仿真结论；Isaac Sim 复现列为 E0。

## 0. 事实底座（本轮新增 / 更新的部分）

| 事实 | 内容 | 来源 |
|---|---|---|
| **官方仿真平台** | `unitree_sim_isaaclab`：基于 Isaac Lab，支持 G1-D / G1-29DoF + Dex1/Dex3；**与真机同一套 DDS 话题（domain 1）**；支持数据采集、回放、生成、模型验证，可接 VR 遥操作 | [unitreerobotics/unitree_sim_isaaclab](https://github.com/unitreerobotics/unitree_sim_isaaclab)（2026-11-28） |
| 仿真版本 | Isaac Sim 6.2.0 / Isaac Lab 3.0.0 / Python 3.12 / PyTorch 2.11（cu130）；另有 Isaac Sim 4.5/5.0/5.1 分支 | 同上 README（2026-11-28） |
| 仿真能力 | USD 场景图、PhysX 5 刚体 / 接触、RTX 渲染、GPU 并行环境、Replicator 域随机化；可任意设置对象位姿 / 关节状态 → **支持反事实分支与状态回放** | [Isaac Sim 文档](https://docs.isaacsim.omniverse.nvidia.com/latest/)；同上（2026-11-28） |
| **sim-real 排序可迁移但有条件** | SIMPLER（Li et al., PMLR 270, 2025）在 2 embodiment / 8 任务族、1500+ 配对 sim-real 上显示强相关；H2RBench（arXiv 2609.24778）报告 Spearman ρ=0.85（robot-only 0.94）；但 REALM（Isaac-Sim 系）在 VLA 排序上平均 ρ≈0.70，**vision 0.60 / language 0.60 / layout 0.90 / behavior 0.70** | [SIMPLER](https://proceedings.mlr.press/v270/li25c.html)、[H2RBench](https://arxiv.org/abs/2609.24778)、[2606.10366](https://arxiv.org/html/2606.10366)（2026-11-28） |
| 配对 sim-real 协议先例 | arXiv 2606.10366：9 个桌面任务 × 4 类扰动（vision/language/layout/behavior），每格 20 次仿真 + 5 次真机，共 11,800 sim + 1,115 real；仿真后训练把排序 ρ 从 0.700 提到 0.875 | [2606.10366](https://arxiv.org/html/2606.10366)（2026-11-28） |
| 赛事规模（继承） | 32 任务 / 32,000 eps / 169 h / 单模型完成全部任务；94 个得分点；难度 12 易 / 12 中 / 8 难 | [challenges.html](https://unibot.unitree.com/challenges.html)、官网 `tasks_v2/<slug>/info.json`（2026-11-28） |
| 得分结构（继承） | 每任务满分 100：2 步=50+50、3 步=30+30+40、4 步=25×4、5 步=20×5；首 / 终 / 中间节点均权 35.5 / 39.8 / 26.3 | 32 份 info.json（2026-11-28） |
| 干扰结构（继承） | 30 个有 h4 的任务中 **9 个（30%）** 的最高档干扰是回滚 / 移除 / 占据 / 复位；含 h1 回滚共 **10/30** | 同上 `generalization{}`（2026-11-28） |
| 同构预训练池（继承） | HF `UnifoLM_G1_Dex1_Dataset` 约 120 个同 embodiment 数据集；官方 VLA-Base README 只列 12 个 | [HF collection](https://huggingface.co/collections/unitreerobotics/unifolm-g1-dex1-dataset)（2026-11-28） |
| 部署默认（继承） | `action_horizon 16 / exe_steps 16 / observation_horizon 2 / control_freq 15` → 单块开环 ≈1.07 s | [unifolm-world-model-action](https://github.com/unitreerobotics/unifolm-world-model-action)（2026-11-28） |
| 榜单状态（继承） | leaderboard / runs 仍「即将发布」；2026-07 报道称首批结果原定 Q3 | [leaderboard.html](https://unibot.unitree.com/leaderboard.html)（2026-11-28） |
| 外部锚点（继承） | RoboColosseum（arXiv 2611.02497）：G1 上 5 个微调策略 0/5 任务完成，只有 partial progress 13.3%–23.2% | [arXiv 2611.02497](https://arxiv.org/abs/2611.02497)（2026-11-28） |

> 结论：**Isaac Sim 足以做"同策略、同接口、可反事实、可大 N"的配对实验台；但它的绝对分数与 vision/language 维度的排序不可全信**。这决定了本轮方案的角色分工——仿真只做真值、反事实与相对排序，不做榜单预测。

## 1. 继承项状态（U1–U12）

| 编号 | 名称 | 本轮状态 | 本轮变化 |
|---|---|---|---|
| U1 | DADM 难度感知配比 | 保留 | 配比实验改用 U15 的因子 / 配对协议，不再用 OFAT |
| U2 | WM-Aug 泛化增广 | 保留 | 与 U14 分工：WM 生成像素 / 视频，U14 生成**状态级**反事实 |
| U3 | RSW 反应式安全层 | 保留 | 仍为 U8 快路插件 |
| U4 | FRP 冻结-重感知-恢复 | 已并入 U8-R | 不再单列 |
| U5 | CAP 步骤分对齐 | 已并入 U8-T | 不再单列 |
| U6 | TTR 测试时重排 | 默认关 | 仅作低置信度交叉校验 |
| U7 | DEP 接口部署 | 保留并扩展 | 新增"同一客户端打 sim / real 双后端"（DDS 相同） |
| U8 | EPSM 事件预训练检查点状态机 | **旗舰保留** | 由 U13 提供真值、U14 提供反事实、U15 提供归因 |
| U9 | DPP 桌面物理事件预训练 | 保留 | 判据标签改用 U13 真值 + 真机小样本校准 |
| U10 | PRDS 协议逆向合成 | 保留 | 时序分支后端升级为 U14 |
| U11 | BACS 预算感知调度 | 保留 | 转移概率由 U14 的因果鲁棒性图提供 |
| U12 | FDF 失败驱动飞轮 | 保留 | 失败地图改为 U13 自动真值统计，去掉人工打标 |

## 2. 瓶颈更新（在 B1–B7 上新增 B8–B10）

| # | 推断瓶颈 | 证据 / 机理 | 对应创新点 |
|---|---|---|---|
| B1–B7 | 动作块开环 / 均匀配比 / 目标错位 / 无搜索 / 无进度 / 算力错配 / 预训练语料闲置 | 上一轮 §3 | U1–U12 |
| **B8** | **真值缺口**：软真值节点无标签，判据 F1 与回滚召回不可测 | 94 节点中大量"盖 / 折叠 / 对齐"类；官方只给文字得分点 | **U13** |
| **B9** | **归因缺口**：OFAT 消融混淆顺序、交互与算力；小评测集上挑种子产生选择偏差 | 上一轮 E3 为 A→F 顺序臂；§6.2 S2/S3 量化 | **U15** |
| **B10** | **迁移缺口**：无榜单，真机样本少；仿真绝对分数与 vision/language 排序不可全信 | REALM ρ≈0.70（vision/language 0.60）；RoboColosseum 跨 embodiment 排序几乎不迁移 | **U16** |

## 3. 新增创新点

### IP-U13 协议可执行化的检查点沙盒（PECS, Protocol-Executable Checkpoint Sandbox）

- **动机**：把官方 94 个得分点从"文字"编译成 Isaac Sim 中可求值的谓词。它一次性产出三样东西：① 逐节点 ground truth（判据的监督与评测标签）；② 逐时刻回滚事件（`P_i` 由 1 变 0）；③ 与物体身份无关的几何 / 关系监督（对应 unseen-object 轴）。
- **与现有方案差异**：官方仿真平台只提供少量 pick/place/stack 场景；本方案不追求"复刻 32 个任务的全部视觉"，而是**只复刻与计分相关的状态变量**（位姿、接触、占据、开合、插孔），把"保真度"从像素级降到**谓词级**——这是能用有限人力换来确定性真值的关键取舍。
- **技术可行性**：高。`unitree_sim_isaaclab` 已给 G1+Dex1 与同 DDS 接口；USD 场景图可直接查询位姿 / 关节 / 接触；谓词表人工写 32×1 h 可完成。
- **所需资源**：1 台带 GPU 的工作站（Isaac Sim 6.2 建议 RTX 4090/A6000 级）；8 任务场景重建 1–2 人周；谓词校验 3 人日。
- **落地步骤**：
  1. 写 `nodes_sim.json`：每任务每节点 → `{predicate, args, hysteresis, stable_window, weight}`。
  2. 实现谓词库：`in_container`, `grasped`, `peg_in_hole`, `lid_angle`, `zipper_gap`, `stacked`, `on_shelf`, `poured`, `inserted`, `aligned`。
  3. 用官方 `human_*` / `unseen_object_3` 文本生成场景变体（与 U14 共用解析器）。
  4. 抽 20 条 / 任务，比较谓词判定与人工标注，报告一致率与边界误差。
  5. 将谓词作为 U9 判据的标签源、U8 的离线评测器、U11 的节点状态机输入。
- **风险**：
  - **谓词投机**（从高处丢进容器也满足 `in_container`）→ 谓词加过程约束：接触力上限、释放高度、稳定窗口、最小接触时长。
  - **重建偏差**（真机物体尺寸 / 摩擦 / 柔性不同）→ 谓词只用**相对 / 关系量**，并对每个谓词单独报告 sim-real 一致率，而不是假设整体保真。

### IP-U14 反事实检查点回放（CFR, Counterfactual checkpoint Replay）

- **动机**：官方最强的一档干扰（30% 的 h4）是"撤销 / 移除 / 占据 / 复位"，而这些恰恰是最难在真机上重复、最贵采集的样本。Isaac Sim 可以**在任意检查点冻结、施加一次干预、再以同一策略续演**，得到与事实轨迹共享场景的成对反事实。
- **与现有方案差异**：U10 的协议逆向合成主要改**初始分布**（位置 / 实例）；CFR 改的是**轨迹中途的状态**，因而能做**逐节点因果归因**：`Δ_j(x)` 回答"若在节点 k 完成后施加干扰 x，节点 j 的完成概率变化多少"。
- **技术可行性**：中高。需要策略可重放（确定性 / 固定种子）、状态可写回（USD + PhysX）、以及"续演时策略不变"的封装。
- **所需资源**：与 U13 共用仿真台；每个任务 3–5 个分支点 × 6 类干预 × N 条，预计 10^4–10^5 条仿真 rollout（E0 实测吞吐）。
- **落地步骤**：
  1. 从 `info.json` 解析 `{displace, replace, undo, remove, occupy, reset}` 为结构化干预脚本。
  2. 记录成功轨迹的节点完成时刻 `t_k` 与状态快照。
  3. 在 `t_k` 施加 `I_x`，续演至终止，记录每个 `P_j` 的翻转。
  4. 生成**配对数据** `(ξ, ξ^{do(x)})`：同一场景、同一随机数、只差一个因素 → 直接训练 U9 的 h5 回滚头。
  5. 汇总为"任务 × 节点 × 干预"的因果鲁棒性图，供 U11 的 DP 转移概率使用。
- **风险**：
  - 续演时策略进入训练分布外的状态，rollout 可能崩溃 → 用**短视野续演**（只关心干预后 2–5 s 的节点翻转），并加安全裁剪。
  - 状态写回破坏接触流形 → 写回后先做若干步物理松弛，再判定 `P_j`。

### IP-U15 因果对比实验协议（XCP, eXperimental Comparison Protocol）

- **动机**：把"哪个创新有用"从叙事变成可复现的因果估计。上一轮的 E3 是 OFAT，无法处理交互与算力混杂；本轮升级为**因子 + 配对 + 安慰剂 + 预注册 + 多保真**的协议。
- **与现有方案差异**：多数机器人论文只报"我们的完整系统 vs baseline"；本方案要求每个模块都有**计算匹配的安慰剂**、每个结论都有**效应量与置信区间**、每个实验都有**预注册的主终点**，并用真机校准面板检验仿真排序是否可迁移。
- **技术可行性**：高（主要是实验工程与统计脚本，不需要新模型）。
- **所需资源**：CPU 级分析脚本；仿真算力见 E2；真机 360 条校准 rollout（8 任务 × 3 条件 × 5 次 × 3 策略）。
- **落地步骤**：
  1. **筛选阶段**：对 5 个因子（U1 配比、U8-T 节点条件、U8-R 回滚、U9 DPP、U10 协议合成）做 `2^(5-1)` 部分因子设计（生成元 `E=ABCD`，resolution V，16 格），估计主效应与二阶交互。
  2. **对照阶段**：加 3 个安慰剂臂——`P1` 计算匹配随机判据、`P2` 标签打乱判据、`P3` 预言机判据（正对照，验证管线有功效）。
  3. **确认阶段**：取效应最大的 3 个因子做全 `2^3=8` 格，估计三阶交互。
  4. **真机阶段**：取前 2 个创新，在 8 任务 × 4 条件上与 baseline 配对确认。
  5. **分析**：配对差值 → bootstrap 10k CI；15 个检验用 Holm–Bonferroni；报告 Cohen's `d_z` 与成功率风险差；预注册主终点为平均步骤分。
- **风险**：
  - 因子过多导致每格样本不足 → 用部分因子先筛，再全因子确认。
  - 仿真与真机的效应方向不一致 → 由 U16 的上线闸门拦截，不进入结论。

### IP-U16 保真度校准的排序迁移（FCRT, Fidelity-Calibrated Rank Transfer）

- **动机**：仿真能跑不等于仿真可信。REALM（Isaac-Sim 系）平均 ρ≈0.70，vision/language 只有 0.60；RoboColosseum 也显示跨 embodiment 排序几乎不迁移（Kendall W=0.24）。必须**实测**迁移率，而不是假设。
- **与现有方案差异**：常规做法直接用仿真排名选模型；本方案把"迁移率"本身作为一等指标，并用它决定"仿真结论能否上线"。
- **技术可行性**：高（统计 + 小规模真机面板）。
- **所需资源**：真机 8 任务 × 3 条件（clean / 位置 / 回滚）× 5 次 × 3 策略 = 360 条；仿真对应格大 N。
- **落地步骤**：
  1. 在 8 任务面板上测每维度的 sim-real Kendall τ / Spearman ρ（behavior / vision / layout）。
  2. 若 `ρ < ρ_min`，对 sim 效应做**衰减校正**：标准化后 `E[real|sim]=ρ·sim`，故 sim 效应需除以 ρ 才近似 real 效应。
  3. 上线闸门：`promote(φ) ⇔ CI(sim Δ_struct) 不含 0 ∧ |Δ|>δ_min ∧ sign(Δ_real)=sign(Δ_sim) ∧ ρ≥ρ_min`。
  4. 每次新增仿真条件，都重测 ρ；ρ 下降则回退相关结论。
- **风险**：校准面板太小导致 ρ 估计不稳 → 用 bootstrap CI 报 ρ，并把"ρ 的置信下界"用于闸门（悲观原则）。

## 4. 系统结构与伪代码

### 4.1 节点谓词表（`nodes_sim.json` 节选）

```json
{
  "task": "T19", "slug": "zip_up", "difficulty": "Medium",
  "nodes": [
    {"i": 0, "type": "ALIGN", "score": 50, "stable_window_s": 0.5,
     "predicate": "aligned(bag.axis, table.edge, tol_deg=8) && contact(bag, table)"},
    {"i": 1, "type": "ZIP_CLOSE", "score": 50, "stable_window_s": 0.5,
     "predicate": "zipper_gap(bag) < 0.002 && min_contact_dur(slider) > 0.2",
     "undo_by": ["human_4: 拉上之后拉开"]}
  ],
  "interventions": [
    {"id": "h1", "op": "translate", "target": "bag", "delta": [-0.05, 0, 0]},
    {"id": "h4", "op": "undo", "node": 1}
  ]
}
```

### 4.2 反事实分支回放

```python
def branch_replay(env, policy, ep, node_idx, intervention):
    t = ep.node_done_time[node_idx]
    env.set_state(ep.snapshot[t])                 # 写回仿真状态
    env.step_physics(relax_steps=10)              # 物理松弛，恢复接触流形
    intervention.apply(env)                       # do(X=x)
    with env.fixed_rng(ep.rng_state):             # 公共随机数
        for _ in range(env.horizon_after_branch):
            a = policy.act(env.obs())
            env.step(a)
            yield env.predicate_vector()          # P_0..P_{K-1}
```

### 4.3 对比实验分析（XCP）

```python
def analyze(design, scores, alpha=0.05):
    # design: (n_episodes, n_factors) in {-1,+1}; scores: paired differences vs baseline
    X = np.column_stack([np.ones(len(design)), design,
                         pairwise_products(design)])          # 主效应 + 二阶交互
    beta, *_ = np.linalg.lstsq(X, scores, rcond=None)
    se = bootstrap_se(X, scores, B=10_000)                    # 配对 bootstrap
    p = 2 * (1 - norm.cdf(np.abs(beta / se)))
    reject = holm(p, alpha)                                   # 15 个检验
    return dict(effects=beta, ci=1.96 * se, reject=reject)
```

### 4.4 上线闸门（FCRT）

```python
def promote(sim_effect, sim_ci, real_effect, rho, delta_min=3.0, rho_min=0.5):
    return (sim_ci[0] > 0
            and sim_effect > delta_min
            and np.sign(real_effect) == np.sign(sim_effect)
            and rho >= rho_min)
```

## 5. 推导

### 5.1 配对设计为什么能省 64% 的样本

设单条 episode 分数 = 场景效应 `b_s ~ N(0, σ_b²)` + 处理效应 + 噪声 `ε ~ N(0, σ_w²)`。非配对比较的差方差为 `2(σ_b²+σ_w²)`；同一场景配对（公共随机数）的差方差为 `2σ_w²`。取 `σ_b=20, σ_w=15`（总 σ=25），方差比 `σ_w²/(σ_b²+σ_w²)=0.36`，故**配对只需 36% 的样本**。§6.2 S1 用 Monte-Carlo 验证了这一点：检测 Δ=5 时，非配对需 393/臂，配对只需 142 对，实测功效 0.807 / 0.798。

### 5.2 OFAT 会漏掉交互，因子设计不会

设真值 `score = 50 + 3A + 2B + 8AB`（A、B 单独都小，合起来大）。§6.2 S2 的 2×2 实验（每格 n=60，σ=10）给出：OFAT 看到 `A|B=0 = +1.37`、`B|A=0 = +3.79`，于是可能只加 B；但因子设计给出主效应 `A=+5.78`、`B=+8.19`、交互 `AB=+8.81`（t=3.5），并指出 `A+B` 合计约 +13。**结论：上一轮 E3 的 A→F 顺序臂会系统性低估"组合创新"的价值。**

### 5.3 计算匹配安慰剂能剥掉"多花算力 / 挑种子"的假增益

§6.2 S3：真实结构效应为 0，但处理与安慰剂各多花一份算力（+4），每配置跑 5 个种子取最好。5000 次重复后，`treatment − baseline = +3.86 ± 0.21`，看起来像"结构有效"；而 `treatment − placebo = −0.03 ± 0.21`，真实结构效应为 0。**best-of-seeds 的选择偏差约 +3.9 分，与很多论文声称的模块增益同量级。**

### 5.4 仿真排序何时不足以决定上线

§6.2 S4：8 个创新、真机效应 `[1,2,3,4,6,8,10,12]`，sim 与 real 的生成相关为 ρ。实测 Kendall τ 与"sim 第一名落在真机前三"的概率：

| 生成相关 ρ | Kendall τ | P(sim#1 ∈ real top3) | top-3 精度 |
|---|---|---|---|
| 0.20 | 0.14 | 0.52 | 0.47 |
| 0.50 | 0.37 | 0.76 | 0.62 |
| 0.80 | 0.64 | 0.96 | 0.81 |
| 0.95 | 0.82 | 1.00 | 0.93 |

→ 当 ρ<0.5 时，仿真排序接近抛硬币，**不能单独决定"上线哪个创新"**。这正是 U16 存在的理由。

### 5.5 多保真总成本

设仿真单条成本 `c_s`、真机单条成本 `c_r ≈ 10^3 c_s`（含人时 / 复位 / 风险）。筛选阶段用仿真 16 格 × 96 场景 × 3 seeds ≈ 4.6k 条 / 任务；确认阶段用真机 8 任务 × 4 条件 × 10 eps × 3 seeds = 960 条。相比"直接在真机上做全因子"，成本降两个数量级，同时用 U16 保证结论不是仿真幻觉。

## 6. 实验设计（预注册）与已完成的方法学结果

### 6.1 实验矩阵

| 编号 | 目的 | 设定 | 指标 | 通过 / 判读阈值 | 预算 |
|---|---|---|---|---|---|
| E0 | 仿真台重建与吞吐 | `unitree_sim_isaaclab` + G1-D/Dex1；8 任务场景；同 DDS 客户端联调 | 谓词可求值率、rollout 吞吐、DDS 连通 | 32 任务谓词可求值；客户端 sim/real 同一二进制 | 1 人周 + 1 GPU |
| E1 | 谓词真值校验 | 32 任务 × 20 条人工标注 vs 谓词 | 节点一致率、边界误差 | ≥0.85 | 3 人日 |
| E2 | 因子筛选（仿真） | `2^(5-1)`（E=ABCD）+ 3 安慰剂 + baseline；每格 96 场景 × 3 seeds | 平均步骤分、成功率、节点 F1 | 安慰剂 CI 含 0；正对照显著 | 1–2 GPU × 3 天 |
| E3 | 反事实鲁棒性图 | 32 任务 × 节点 × 6 干预 × 50 分支 | `Δ_j(x)`、回滚检出率 | 回滚召回 ≥0.7；误报 ≤0.1 | 1 GPU × 2 天 |
| E4 | 全因子确认（仿真） | 3 个最大因子 `2^3`，每格 192 场景 × 3 seeds | 主效应 + 交互 + Holm | 效应 CI 不含 0 | 2 GPU × 2 天 |
| E5 | 真机校准 + 确认 | 8 任务 × 3 条件 × 5 次 × 3 策略；前 2 创新 × 4 条件 × 10 eps × 3 seeds | sim-real τ / ρ；配对步骤分 | ρ_behavior ≥0.5；步骤分 +≥5 且 CI 不含 0 | 真机 4 天 |
| E6 | 判读规则 | 若 E1 一致率 <0.85 或 E5 的 ρ_behavior <0.5 | — | U13/U16 降级为离线诊断；U15 仍强制用于所有后续实验 | — |

### 6.2 本轮实际完成的统计方法学模拟（非真机 / 非 Isaac Sim）

脚本：`/tmp/opencode/method_sim.py`（固定种子 `20261128`，numpy 2.5.4 / scipy 1.18.1，可复现）。四个模拟对应 §5.1–§5.4：

- **S1（配对功效）**：Δ=5 → 非配对 393/臂、配对 142 对；实测功效 0.807 / 0.798。Δ=8 → 154 / 56。
- **S2（OFAT vs 2×2）**：格均值 base=49.74, A=51.12, B=53.53, AB=63.72；OFAT `A|B=0=+1.37`、`B|A=0=+3.79`；因子主效应 `A=+5.78`、`B=+8.19`、交互 `+8.81 (t=3.5)`。
- **S3（安慰剂）**：naive `+3.86 ± 0.21`；placebo `+3.89`；corrected `−0.03 ± 0.21`。
- **S4（排序迁移）**：ρ=0.20/0.50/0.80/0.95 时，Kendall τ=0.14/0.37/0.64/0.82，P(sim#1∈real top3)=0.52/0.76/0.96/1.00。

> 这些数字只验证**统计协议**的性质（功效、混杂、选择偏差、排序迁移），**不代表任何机器人成功率或 Isaac Sim 结果**。它们的作用是给 E2–E5 的样本量与判读阈值提供依据，避免"拍脑袋定 n"。

## 7. 优先级与资源

| 编号 | 预期贡献 | 成本 | 风险 | 依赖 | 建议 |
|---|---|---|---|---|---|
| IP-U13 PECS | **高**（真值 + 判据标签） | 中 | 中 | 1 GPU + 场景重建 | 第 1–2 周，先做 8 任务 |
| IP-U15 XCP | **高**（因果归因，防止自欺） | 低中 | 低 | E0/E2 | 第 2 周起强制 |
| IP-U14 CFR | 中高（回滚正样本 + 鲁棒性图） | 中 | 中 | U13 | 第 2–3 周 |
| IP-U16 FCRT | 高（决定仿真能否上线） | 中 | 中 | E5 真机面板 | 第 3–4 周 |
| IP-U8 EPSM | 高（旗舰） | 中高 | 中 | U13/U14/U15 | 主线，第 2–5 周 |
| IP-U9 DPP | 中高 | 中 | 中 | U13 标签 | 第 3–5 周 |
| IP-U1/U10/U11/U12 | 中 | 低中 | 低 | 上述 | 并行 |

资源总览（1 台 GPU 工作站 + 8×A100 训练 + 真机 4 天）：E0/E1 1.5 周；E2–E4 仿真 1 周；U8/U9 训练 3 周；E5 真机 4 天；分析 3 天。

## 8. 修剪与继承记录

- **继承**：U1–U12 全部保留；U4/U5 继续并入 U8；U6 默认关；U7 增加"同 DDS 双后端"。
- **新增**：U13（PECS 真值）、U14（CFR 反事实）、U15（XCP 因果对比）、U16（FCRT 迁移闸门）。
- **本轮否掉**：① 用仿真数据直接训练动作头（伪影风险）；② 用仿真绝对分数预测榜单（ρ 不够）；③ 继续 OFAT 消融（交互 / 算力混杂）。
- **下轮必查**：① E0 的谓词一致率与仿真吞吐；② E5 的 sim-real ρ（尤其 vision / behavior）；③ 官方是否允许在提交物内包含仿真训练 / 评测脚本（规则解释权）；④ leaderboard 是否上线（上线后把 E2 的仿真效应与真实分数做外部校准）。

## 9. 一句话押注

**本轮最值得押注的不是再加一个模块，而是把 U13（可执行真值）+ U15（因果对比协议）做成所有后续工作的"实验仪器"：它让 EPSM 的每个主张都变成带置信区间、可被真机校准、可被反例杀死的主张——在一个没有榜单、真机样本稀缺、软真值泛滥的赛道上，这比再多一个未经验证的模块更能提高最终排名。**

## 10. 参考文献（2026-11-28 检索）

**仿真 / 迁移**
- Unitree 官方仿真：[unitree_sim_isaaclab](https://github.com/unitreerobotics/unitree_sim_isaaclab)
- Isaac Sim 文档：[docs.isaacsim.omniverse.nvidia.com](https://docs.isaacsim.omniverse.nvidia.com/latest/)
- SIMPLER：Li et al., *Evaluating Real-World Robot Manipulation Policies in Simulation*, [PMLR v270](https://proceedings.mlr.press/v270/li25c.html)
- H2RBench：arXiv [2609.24778](https://arxiv.org/abs/2609.24778)
- 配对 sim-real VLA 评测：arXiv [2606.10366](https://arxiv.org/html/2606.10366)
- RoboColosseum：arXiv [2611.02497](https://arxiv.org/abs/2611.02497)

**赛事 / 数据（继承）**
- [challenges.html](https://unibot.unitree.com/challenges.html)、[leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html)
- 32 份 `https://unibot.unitree.com/tasks_v2/<slug>/info.json`
- [unibot_submission](https://github.com/unitreerobotics/unibot_submission)、[unifolm-vla](https://github.com/unitreerobotics/unifolm-vla)、[unifolm-world-model-action](https://github.com/unitreerobotics/unifolm-world-model-action)
- [UniBot-V1 collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、[UnifoLM_G1_Dex1 collection](https://huggingface.co/collections/unitreerobotics/unifolm-g1-dex1-dataset)

**方法学（继承 + 本轮）**
- Data Mixing Laws：arXiv 2403.16952
- Grana（组合式奖励 / 进度）：arXiv 2611.24926
- WAM（BEHAVIOR-1K 亚军）：arXiv 2611.13818
- ReSTEP（进度监测）：arXiv 2610.39125
- Not All Actions Contribute Equally：arXiv 2610.23769
- 失败驱动数据飞轮：arXiv 2611.34698
- WorldReforge：arXiv 2611.33925
<!-- ARTIFACT:END -->
