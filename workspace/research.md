<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 行为克隆 / 数字孪生 / 泛化能力）· session r1 · 第 6 轮

**本轮随机灵感词**：行为克隆、数字孪生、泛化能力（任务模板标「第 1 轮」，按状态文件实际进度记为第 6 轮）
**上一轮基础**：SC2M-5 全量继承——两条公理化管线、GRC 参数分层、SGP'/BPM'（hazard 折减与预测止损）、三主动层 DRG（免疫）/PHM（前瞻）/DRT（恢复），全部零 arm/grip 写入且带零等价关闭点；地基 P-01–P-17 规格不变。**灵感词复用规则**：三词均为新词，各立一项。本轮定位为「来源补全」轮：R5 建立的三个主动层，其输入信号全部来自同两处（32k 演示日志 + 自家 replay）——本轮为其补三个正交的**来源层**：数字孪生→**P-22 STW 场景孪生预演**（先验来源：第一性原理几何先验，直解 R5 最大风险 R-V122 的迁移假设）；泛化能力→**P-23 TTA 确定性测试时增广 + 泛化轴探针**（分布来源：推理端鲁棒化，R-V121 预留的「纯推理端 TTA」回退位转正为常设组件）；行为克隆→**P-21 SIL 自模仿恢复学习**（数据来源：把恢复宏从人工枚举升级为自我经验聚合）。新增组件仍全部零 arm/grip 通道写入（命题 7 继续免重证）。UB-G2 维持封存。

## 0. 赛事核实 v6（本轮为新鲜检索，非承前）

| # | 已核实事实 | 来源 / 检索日期 |
|---|---|---|
| F1–F14 | 全部承第 4–5 轮。要点回顾：F1 32 任务（抓取/放置/双手协调）/ F5 延迟计入 / F6a 单模型 / F6c 180s / F8–F9 底座与后处理同源开源 / F10 UNICALIB / F13 成功率+步骤分双通道实时计分 | 承想法区 R5 §0 |
| F15 | **榜单页与 Runs 页仍为「Coming Soon」**（index/challenges/leaderboard/runs 四页 2026-12-05 实测）：公开渠道暂无头部方案实测数据；「榜首 <30%」维持任务简报给定值，标记待公开验证。challenges 页确认 32 任务/32k 演示/169 小时与七步参赛流程（注册→提交模型→预约时段→API 服务→真机评测→实时计分） | unibot.unitree.com 四页实测，2026-12-05 |
| F16 | **HF org 两条此前轮次未覆盖的官方资产**：① UnifoLM-WMA-0-Base / -Dual（2026-09-13，Apache-2.0；模型卡仅有 tags，「世界模型」为命名推断未获卡片证实）；② unitree_sim_isaaclab_usds 仿真数据集（modality:3d + image，1K–10K 条，2026-12-03 更新，3647 下载）——官方仿真/世界模型资产存在的直接信号；另有 8+ 个 G1_Dex1 新任务数据集 2026-11-16~12-03 密集更新（Assemble_Stool/Fold_Clothes/Wash_Cherries 等，超出挑战赛合集清单） | HF API 实测，2026-12-05 |
| F17 | unibot_submission 无新 commit（edd0a1c9 @2026-08-21 维持）；README 再确认：`obs_delta_indices` 的**键决定哪些观测会被传输**——观测集由选手 metadata 声明，是接口侧少数可自控自由度之一；接口三件套 metadata/get_action/reset 维持 | GitHub API + README 实测，2026-12-05 |
| — | 动态假设维持：规则手册 §2.3–§6 缺口、§5 条款闸门（F6）未解——P-05/SIL 合规检查点 C-SIL 依赖其原文 | 承前 |

## 1. 赛制洞察 v6（洞察 1–12 承第 5 轮；新增）

13. **泛化是计分主轴，也是头部的共同天花板**：5 类泛化场景（位置/干扰物/背景/未见物品/人为干扰）意味着评测分布被刻意拉离演示分布；32k 演示上的 BC 可以拟合得很好，但「内插」是 BC 的本性——分布一偏即崩。头部 <30% 的缺口主要是**分布外泛化**缺口而非模仿缺口；而 F8/F9 同源栈无任何推理端鲁棒化配套——泛化层的差异化空间在推理端尚无人占据。
14. **数字孪生是唯一免费的分布外先验**：评测 obs（4 相机 + EE pose）+ F10 UNICALIB URDF 使场景几何孪生在每次观测上零成本可重构；它不预测「策略会不会成功」（那需要学习），只预测「这个动作物理上是否可行」（碰撞/可达/视锥）——恰是 m6/m7 类硬失败的第一前兆类。F16 显示官方已放仿真与世界模型资产，「孪生谱系」可分层取用：**几何孪生**（运行时、0 GPU、确定性）→ **学习孪生**（WMA-0，离线批量）→ **仿真孪生**（USDS，离线数据）。R5 的 hazard 纯日志迁移假设（R-V122 根因）由此有了不依赖训练分布的第一性先验兜底。
15. **行为克隆的终点是自模仿**：演示者不犯错，自己的黄金 replay 里「犯错后成功恢复」的片段才是含恢复知识的行为库——把 ρ1–ρ9 从人工枚举升级为「宏优先 + 检索兜底长尾」的两级恢复是纯增量（覆盖集只增不减）；数据全部自产（dry-run/官方开源数据集 rollout），是所有数据来源中合规面最小的；且 SIL 与 DRG ν_ctx rollout 天然共享基建。

## 2. 头部方案画像与瓶颈假设 v6

**画像 v6 = v5 + 推理端零鲁棒化**：裸 chunk 执行 + 被动恢复 + 无增广微调之上，新增三个确认维度：推理端对未见物品/背景轴无自适应（同源栈无 TTA 配套）、无第一性失败先验、恢复宏为有限枚举集。

瓶颈新增：
- **B16 推理端零鲁棒化**：VLA 对分布偏移敏感，未见物品/背景轴上头部裸奔；推理端增广/集成是唯一不动训练、不动单模型合规的提升位。
- **B17 hazard 无第一性先验**（R-V122 根因显式化）：R5 的 hazard 全部来自日志学习，分布外失败面前瞻层失明；孪生预演提供不依赖训练分布的先验。
- **B18 恢复宏长尾缺口**：ρ1–ρ9 是人工枚举的有限集，长尾失败模式无对应恢复；检索式自模仿可覆盖宏未枚举的模式。
（B1–B15 承第 1–5 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-6）

- **数字孪生（词 2）→ P-22 STW 场景孪生预演层**：运行时几何孪生 $\mathcal T_t=(\mathcal O_t,\mathcal K)$（BEV obb 集 + UNICALIB 运动链）上定义预演算子 Π：对候选 chunk 的 $T_a$ 个 EE 位姿做 FK 扫掠 + 膨胀 obb 碰撞（SAT 距离 ≥ margin_c）+ IK 可达余量 + 视锥检查。三个消费点：① **预演前置拒绝**——违例 chunk 在 CAS 之前被替换为{重采样、降速、回退}（CAS 从「末位拦截」前移为「预演拒绝」，命题 7 结构不变）；② **孪生先验 hazard** $h_v^{\rm tw}$（初始位姿抖动蒙特卡洛预演失败率 + 间隙余量分布）与日志 hazard 噪声或融合并带上限 cap（由 E18 实测孪生误报率设定），w_tw=0 关闭点逐点回 SC2M-5；③ **oracle Ω 升级**——E15 模糊测试的 FK 间隙检查扩为场景级碰撞检查（EE 轨迹 vs 孪生 obb）。离线侧：WMA-0（如确为世界模型）批量预演给 PHM 提供先验训练信号；USDS 评估通过后接入 ν_vis（DRG 训练轨合成数据）与 SIL rollout。全部零 arm/grip 写入。
- **泛化能力（词 3）→ P-23 TTA + 泛化轴探针**：K 视图**确定性**增广（恒等/水平翻转+外参镜像修正/光度 γ 抖动，固定 seed 逐 bit 可重放）→ VLA K 次前向 → **medoid 聚合**（选与增广视图族最一致的 chunk 而非逐元素平均——保 chunk 内动作相干性，tie-break 取最小视图序，浮点固定归约序）；门控触发（κ 低 ∨ 未见属性 ∨ 人为干扰事件）控延迟（F5）：触发率 E[g]≤0.3、K=3、t_fwd≤40ms ⟹ 期望增量 ≤12ms，episode 级 TTA 次数上限 n_max 硬保 p99。泛化轴探针：会话级统计（检测置信分布/背景相似度/干扰物密度/EE 漂移/人形事件计数）归因五轴（位置/干扰/背景/未见/人为）→ 条件化 SIG θ、TTA 触发、DRT 策略与 SGP q 修正。A4 兼容性是设计核心：增广固定 + 聚合确定 ⟹ 同输入双跑逐 bit 相等（并入 E15 双跑检验）。K=1 或 g≡0 逐点等价。
- **行为克隆（词 1）→ P-21 SIL 自模仿恢复学习**：从黄金 replay + DRG ν_ctx rollout 中筛「oracle 通过 ∧ 子目标最终完成」的恢复片段，构 (失败上下文 → 成功恢复) 对；v0 = **检索式恢复**（失败模式 embedding → 最近邻成功恢复轨迹，CAS 间隙过滤后实例化为参数化宏），v1 = 策略头蒸馏（可选，2×A100×1 天，评测前并入单权重）；接线为 ρ10 学习型恢复——**手写宏优先，检索只兜长尾**（覆盖集单调不减，命题 17 增量下界 ≥0）；u_SIL=0 关闭点 = 纯手写宏。合规检查点 C-SIL：训练数据仅用本地 dry-run 与官方开源数据集产生的 rollout，评测期 replay 只在线统计不入训练，直至 §5 条款原文解锁（与 P-05 同门管理）。
- **统一命题（SC2M-6）**：SC2M-5 三层（免疫/前瞻/恢复）之上补三个**来源层**——**先验来源**（STW：第一性原理，不依赖训练分布）、**分布来源**（TTA：推理端鲁棒化，不动训练）、**数据来源**（SIL：自我经验聚合，不依赖外部演示）。三者零 arm/grip 写入（命题 7 继续免重证），零等价回退（w_tw=0 / K=1∧g≡0 / u_SIL=0 ⟹ SC2M-5，链式 ⟹ SC2M-4）。三灵感词各占一源：数字孪生=先验、泛化能力=分布、行为克隆=数据。

## 4. 创新点清单（持续迭代 · 第 6 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-22 STW 场景孪生预演层 STW：Scene Twin Rehearsal（数字孪生）【本轮新增 · 本轮押注】
- **动机**：洞察 14；B17；R5 最大风险（hazard 迁移假设）需要不依赖训练分布的先验兜底；CAS 拦截前移的结构性机会。
- **差异**：世界模型/数字孪生文献几乎全部走「学习式孪生」（训练成本、延迟、幻觉风险）；本方案把孪生砍到**第一性原理最小核**（obb+FK 的碰撞/可达/视锥，0 GPU、<1ms、确定性），学习式（WMA-0）与仿真式（USDS）只作离线上游——「运行时孪生应该是几何的，学习孪生应该在离线」是与 VLA+世界模型路线的根本分叉。
- **可行性**：高。复用 P-02 obb、UNICALIB FK、CAS 间隙缓存；SAT/OBB 为成熟几何原语。
- **资源**：0 GPU；1 人周。
- **步骤**：① 孪生重构器（reset 期全量建、观测期 10Hz 增量更新，track 年龄→膨胀不确定度）；② Π 预演算子（margin_c 自适应）；③ 三消费点接线（预演拒绝 / h^tw 融合 / Ω 升级）；④ E18 校准与收益——E18 先于消费点②接线。
- **风险**：BEV 2.5D 对软物/堆叠接触不可精建 → 误报风暴；缓解：预演只拒绝不重排 + margin 自适应 + E18 误报门 <5% + h^cap + w_tw=0 一键回退。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-23 TTA 确定性测试时增广与泛化轴探针 TTA：Deterministic Test-Time Augmentation（泛化能力）【本轮新增】
- **动机**：洞察 13；B16；R-V121 已预留「纯推理端 TTA」回退位，本轮转正为常设组件（门控触发）。
- **差异**：TTA 文献（TENT 类）几乎全部更新在线统计或权重（破坏确定性，违反 A4）；本方案限定**无状态确定性增广 + medoid 聚合**，把「测试时适应」降级为「测试时增广」以换取 A4 可检验性与零等价回退——用接口公理换泛化增益，是两难中的第三解。泛化轴探针（五轴归因→条件化）为净新增。
- **可行性**：高。K=3 瞬时 +2×t_fwd；门控触发控期望与 p99。
- **资源**：0 训练 GPU；0.5–1 人周。
- **步骤**：① 增广族与 medoid 聚合实现（含确定性检验）；② 门控（κ/未见属性/人为干扰）与 n_max 延迟预算门；③ 五轴探针统计 + 条件化接线；④ E19 收益与延迟验证。
- **风险**：聚合漂移破坏 chunk 相干性 → medoid 而非逐元素均值；延迟超预算 → 触发率门 + 仅抓取接近段启用 + n_max 硬上限；K=1/g≡0 回退。
- **状态**：本轮立项。

### P-21 SIL 自模仿恢复学习 SIL：Self-Imitation Recovery Learning（行为克隆）【本轮新增】
- **动机**：洞察 15；B18；ρ1–ρ9 有限集对长尾失败无覆盖；与 DRG 共享 rollout 基建。
- **差异**：BC 文献克隆演示者（不犯错的数据）；本方案克隆**自己被验证的成功恢复**（犯错后回正的数据）——DAgger 式聚合但数据全自产；两级恢复（宏优先 + 检索兜底）保证覆盖集单调不减。与 P-05（评测数据飞轮）的差别：SIL 不依赖评测方数据回流，合规面最小。
- **可行性**：高（v0 检索式 0 GPU）；v1 蒸馏可选。
- **资源**：v0 0 GPU + 1 人周；v1 2×A100×1 天（可选）。
- **步骤**：① C-SIL 合规检查点先于一切数据工作；② 成功恢复片段筛选器（oracle ∧ 完成标注）；③ 失败模式 embedding（SIG/OCG 特征）+ kNN 检索库；④ ρ10 接线（宏优先、检索兜底、限频 1/5s）；⑤ E20 长尾对照。
- **风险**：分布自指（只学自己会恢复的模式）→ ν_ctx rollout 注入新失败模式 + 宏优先 + 只保留 p_nn>p_def 的项；评测数据合规未解 → C-SIL 门。
- **状态**：本轮立项。

### P-01…P-20 承接（关键增量摘录；完整规格见 R5 产物区）
- **P-19 PHM（深化）**：hazard 从纯日志升级为「日志 + 孪生先验」融合（定义 18），R-V122 的迁移假设由第一性先验兜底，风险等级下调；h≡0 关闭点不变。
- **P-15 AMP / E15（深化）**：oracle Ω 从 FK 间隙扩展为场景级碰撞（孪生 obb vs EE 轨迹）；TTA 双跑确定性检验并入 E15。
- **P-18 DRG（接口扩展）**：USDS 评估通过后接入 ν_vis 作合成数据源；WMA-0 离线批量预演信号入 PHM 训练集；本体 ν_ctx/ν_vis 规格不变。
- **P-08 VCR（扩容）**：恢复宏 ρ1–ρ10（新增 ρ10 学习型恢复，SIL 接线，宏优先）。
- **P-12 SIG（深化）**：五轴泛化探针归因输出新增消费者（TTA 门控 / SGP q 修正 / DRT 策略）。
- **P-05（深化）**：与 C-SIL 同门管理，§5 条款原文解锁前评测数据不入训练。
- 其余 P-01/02/03/04/06/07/09/10/11/13/14/16/17/20 维持 R5 状态。

**修剪记录（第 6 轮）**：无删除、无归并；P-23 吸收 R-V121 的「纯推理端 TTA」回退位（转正，非归并——E14 的回退语义原样保留）。本轮为「来源补全」增量轮：先验、分布、数据三个正交轴，全部零通道写入。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 17–19、命题 15–18；定义 1–16 与命题 1–14 承第 1–5 轮）

### 定义 17（场景孪生与预演算子）
$\mathcal T_t=(\mathcal O_t,\mathcal K)$：$\mathcal O_t$=当前 BEV obb 集（P-02，含障碍/干扰物/目标实例，track 年龄→膨胀不确定度），$\mathcal K$=UNICALIB 运动链。预演算子 $\Pi(\mathcal T_t,\text{chunk})\to(\text{ok},m,\mu)$：对 chunk 的 $T_a$ 个 EE 位姿逐点检查 ①IK 可达余量 $\ge\mu_{\rm ik}$ ②碰撞（EE+前臂采样胶囊 vs $\mathcal O_t$ 中 obb 膨胀 $b_c$，SAT 距离 $\ge{\rm margin}_c$）③视锥（抓取位姿落在某相机视锥内）。违例返回最小裕量维 $m$ 与裕量 $\mu$；margin 随 obb 溯源不确定度（track 年龄）自适应收缩。

### 定义 18（孪生先验融合 hazard）
$h_{\rm tw}^{\rm cap}=\min(h_v^{\rm tw},h^{\rm cap})$，$h^{\rm cap}=1-{\rm FP}_{\rm tw}$（E18 实测孪生误报率的补）；$h_v^{\rm fused}=1-(1-h_v^{\rm log})(1-w_{\rm tw}\,h_{\rm tw}^{\rm cap})$，$w_{\rm tw}\in[0,1]$。$w_{\rm tw}=0\Rightarrow h_v^{\rm fused}=h_v^{\rm log}$（逐点回 SC2M-5）；$h^{\rm fused}\ge h^{\rm log}$（只折减不放大方向不变），最坏折减由 $h^{\rm cap}$ 封顶。$h^{\rm tw}$ 由 Π 在当前孪生上对初始位姿抖动 J=8 次取失败率，聚合到子目标级。

### 定义 19（确定性测试时增广）
增广族 $A=\{a_1,\dots,a_K\}$（恒等 / 水平翻转+外参镜像修正 / 光度 γ 抖动；**固定 seed、逐 bit 可重放**）；聚合 $\text{Agg}(c_1..c_K)=c_{j^*}$，$j^*=\arg\min_j\sum_l d(c_j,c_l)$（medoid；$d$=EE 位姿逐步 L2 + 夹爪 L1；tie-break 取最小 j；浮点固定归约序）。门控 $g({\rm obs})\in\{0,1\}$（κ 低于阈值 ∨ 未见属性命中 ∨ 人为干扰事件）；执行 $K'=g\,?\,K:1$；episode 级触发上限 $n_{\max}$。$K=1\vee g\equiv0\Rightarrow$ 基座逐点等价。

### 命题 15（预演前置过滤的安全性与代价界）
Π 拒绝只发生在后置管线（CAS）之前，且替换动作仅限 {重采样、降速、回退}——不新增 arm/grip 写者，安全末位保持（命题 7 证明前提不变，零重证）。误拒的期望代价 $\le {\rm FP}\cdot\tau_{\rm one}$（一个 chunk 的重采样时间），且无级联（拒绝不改 SGP 主序、不触发恢复宏）；捕获收益 = 被拦截真违例数 × 期望事故代价（m6/m7 修复 5–15s 级）。E18 门 ${\rm FP}<5\%$ 使期望代价/收益为正。∎

### 命题 16（TTA 的确定性与延迟预算）
(i) 确定性：增广固定 seed + medoid argmin 带确定 tie-break + 浮点归约固定序 ⟹ 同输入双跑逐 bit 相等（A4 保持，经验检验并入 E15 双跑）。(ii) 延迟：期望增量 $=E[g](K-1)t_{\rm fwd}$；门控校准 $E[g]\le0.3$、$K=3$、$t_{\rm fwd}\le40{\rm ms}$ ⟹ 期望 $\le24{\rm ms}$；瞬时 $+80{\rm ms}$ 在 p99 150ms 内但紧，由 $n_{\max}$（episode 级次数上限）硬保证尾部。(iii) $K=1\vee g\equiv0$ ⟹ 逐点等价。∎

### 命题 17（SIL 两级恢复的增量下界）
恢复触发时：宏命中（失败模式 ∈ 枚举集）⟹ 行为与 R5 严格一致；长尾（无宏）⟹ 原为「默认重试」，现为「检索 top-1 成功恢复轨迹（CAS 间隙过滤后实例化执行）」。增量 $=\mathbb 1[\text{长尾}]\cdot(p_{\rm nn}-p_{\rm def})^+$（只保留 $p_{\rm nn}>p_{\rm def}$ 的检索项，E20 门）——逐点不劣，增量 = 长尾质量 × $(p_{\rm nn}-p_{\rm def})^+$。误触发由限频 1/5s + 模式匹配阈值控制（E20 <1%）。u_SIL=0 ⟹ 纯宏，逐点等价。∎

### 命题 18（零等价元命题 v6）
在 $u^6=(w_{\rm tw}{=}0,\ K{=}1\wedge g{\equiv}0,\ u_{\rm SIL}{=}0)$ 下，SC2M-6 运行时决策函数逐点等于 SC2M-5；与 R5 的 $u^5$ 链式复合 ⟹ SC2M-6 在 $u^5\cup u^6$ 下等于 SC2M-4。golden replay 在关闭配置下输出 hash 逐位相等（抽查门）。∎

### 定义 13–16、命题 10–14（承第 5 轮）；定义 1–12、命题 1–9（承第 1–4 轮）
全部维持；命题 11 的 $\varepsilon_h$ 语义扩展为「日志+孪生融合后的总校准误差」（E16+E18 联合门）；**命题 7 本轮继续零重证**（STW/TTA/SIL 均无 arm/grip 写者）——公理红利第二轮兑现。

## 6. 本轮最大风险

**一句话**：孪生的几何保真是本轮一切收益的根——BEV 2.5D obb 对软物体/堆叠接触/遮挡内物体不可精建，若 E18 误报率压不进 <5%，预演拒绝会把可行 chunk 系统性拒掉（时间耗尽型回退），且 $h^{\rm tw}$ 融合会把 SGP 密度带偏；因此 STW 采取「只拒绝不重排、只折减带 cap、w_tw=0 一键回退」三重保守设计，且 E18 必须先于消费点②接线——孪生是先验不是真值，它的输出永远要过校准门。

## 7. 外部信息来源

1. unibot.unitree.com 四页（index/challenges/leaderboard/runs）实测：32 任务/32k 演示/169 小时、榜单与 Runs「Coming Soon」、七步参赛流程——检索日期 2026-12-05（本轮新鲜检索）。
2. GitHub API：unitreerobotics/unibot_submission（edd0a1c9 @2026-08-21 无新 commit；README policy interface + obs_delta_indices 键控观测集语义）；unitreerobotics/unifolm-wla（0a1aa87b @2026-09-29 维持）——检索日期 2026-12-05。
3. HF API：collections unibot-v1-challenge-dataset（G1_Dex1_HangCup：1043 episodes/fps30/头立体双目等相机结构）；models UnifoLM-WMA-0-Base/-Dual（2026-09-13，Apache-2.0，卡仅 tags）；datasets unitree_sim_isaaclab_usds（modality:3d，2026-12-03 更新）；8+ G1_Dex1 新任务数据集 2026-11~12 密集更新——检索日期 2026-12-05。
4. 规则手册 §1–§2.2 承 R2/R4（§2.3–§6 仍未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. 理论锚点（公开文献，仅作方法定位）：自模仿学习 SIL（Oh et al. 2018）、DAgger（Ross et al. 2011）、TTA/TENT（Wang et al. 2021，本方案有意不取其在线更新）、medoid 聚合、SAT/OBB 碰撞检测（Gottschalk et al. 1996）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R6 产物：SC2M-6 = SC2M-5 ⊕ STW ⊕ TTA ⊕ SIL（先验来源 + 分布来源 + 数据来源）

> **灵感循环**：行为克隆 / 数字孪生 / 泛化能力（session r1 · 第 6 轮）
> **算法名称**：SC2M-6（SC2M-5 的来源补全增量：两管线 / GRC 分层 / 三主动层规格不变，叠加三个零通道写入的来源层）
> **核心思想**：R5 建立的三个主动层（免疫/前瞻/恢复）输入全部来自同一处（演示 + replay 日志），本轮为其补三个正交来源——**先验来源 STW**（几何孪生预演：碰撞/可达/视锥的第一性先验；预演拒绝 + h^tw 融合 + oracle 升级）、**分布来源 TTA**（无状态确定性增广 + medoid 聚合 + 五轴泛化探针，A4 兼容）、**数据来源 SIL**（自模仿恢复：宏优先 + 检索兜底长尾，C-SIL 合规门）；全部零 arm/grip 写入（命题 7 继续免重证），零等价回退链 SC2M-6 ⇢ SC2M-5 ⇢ SC2M-4。三灵感词各占一源：数字孪生=先验、泛化能力=分布、行为克隆=数据。
> **对接赛事**：Unitree UniBot-V1。F15–F17 本轮新鲜核实（2026-12-05）：榜单/Runs 仍「Coming Soon」；官方 HF 新放 UnifoLM-WMA-0 与 IsaacLab 仿真资产（孪生谱系上游信号）；obs_delta_indices 键控观测集（TTA/探针的接口自由度）。关键锚点承前：F5 延迟计入、F6a 单模型、F8/F9 底座同源、F13 双通道计分。

---

## 0. 赛事事实 → 设计决策映射（第 6 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F16：官方放 WMA-0（命名疑似世界模型，卡未证实）与 USDS 仿真资产 | 洞察 14：孪生谱系分层取用——几何孪生进运行时（STW 核心）、学习/仿真孪生留离线（PHM 先验训练信号 + ν_vis 合成数据）；运行时不依赖任何未证实资产 |
| F15：榜单/Runs 仍未公开 | 「榜首 <30%」维持简报给定值；洞察 10（差异化=可靠性工程）判断不变；B16（推理端零鲁棒化）为画像新增维度 |
| F17：obs_delta_indices 键决定观测传输集 | TTA 增广只用已声明 4 相机，零接口改动；五轴探针输入全部来自已传输观测 |
| F5 延迟计入 | TTA 触发率门 E[g]≤0.3 + episode 级 n_max 硬上限（命题 16-ii p99 保证） |
| F6a 单模型 | TTA 是同一权重 K 次前向（非模型集成）；SIL v1 蒸馏产物评测前并入单权重；无合规冲突 |
| F8/F9 底座同源 | 洞察 13：泛化层差异化在推理端尚无人占据（B16）——TTA/探针的卡位依据 |

## 1. 系统总览（SC2M-6）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 × 180s）
   │  obs: 4×RGB(头立体+双腕) + 双臂 7-DOF + EE pose + 夹爪(1ch) + lower_body[15] + language
   ▼
┌──────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 + 三来源层 · 单模型合规）────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                        │
│  [A] 自标定与典范化（reset 1–2s；PHM 漂移触发的维护窗口承 R5）                                   │
│  [B] 感知闭环 10Hz → M_t(obb/宽度/方位)    [I] SIG → (G_s, β, κ, frontier, ★五轴探针)           │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                           │
│  │ [S] STW 孪生预演：Π(chunk) 拒绝/降级 + h^tw 先验 + Ω 数据  〔R6 新增〕                         │
│  │ [M] PHM：h = h_log ⊕ h_tw（定义 18 融合带 cap）→ m10      〔R6 深化〕                          │
│  │ [P-f] SGP'（融合 hazard 折减）→ BPM'（预测止损 θ*）        〔承 R5〕                            │
│  └────────────────────────┬──────────────────────────────────────┘                           │
│                           ▼                                                                     │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径 → chunk                                             │
│      [T] ★TTA 门控：K' 视图确定性增广 → medoid 聚合（g≡0/K=1 关闭）〔R6 新增〕                   │
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                            │
│  │ [P-a] CCM(m8) → LCM → AGC(m7) → CAS(m6, 安全末位)        〔R4/R5 零变更〕                      │
│  └────────────────────────┬──────────────────────────────────────┘                            │
│                           ▼                                                                     │
│  [H'''] VCR：m1–m10 → 滞回仲裁 → ρ1–ρ9 + ★ρ10 学习型恢复（宏优先+检索兜底）〔R6 扩容〕           │
└────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]

离线（不占运行时）：
┌──────────── DRG 双轨（承 R5）+ ★孪生离线上游 + ★SIL（R6 扩展） ────────────┐
│ 训练轨：ν_vis 3D 一致增广（+★USDS 合成数据，评估通过后）→ 对照重训 → E14                    │
│ 验证轨：ν_ctx 模糊测试(N=1000) × Ω（FK 间隙 + ★场景碰撞 + 双跑 hash + 零门控）→ E15        │
│ ★SIL：成功恢复片段筛选 → 检索库(v0)/蒸馏(v1) → ρ10 → E20（C-SIL 合规门先决）                │
│ ★WMA-0 评估：如为世界模型 → 离线批量预演信号入 PHM 训练集                                   │
└────────────────────────────────────────────────────────────────────────────┘
```

## 2. 模块规格

### 模块 P-s（新增）：STW 场景孪生预演层
| 项 | 规格 |
|---|---|
| 孪生重构 | $\mathcal T_t=(\mathcal O_t,\mathcal K)$：M_t obb 集（track 年龄→膨胀不确定度）+ UNICALIB FK 链；reset 期全量建、观测期 10Hz 增量更新（与 B 同环） |
| 预演算子 Π | chunk 的 $T_a$ 个 EE 位姿：IK 余量 ≥ μ_ik；EE+前臂采样胶囊 vs 膨胀 obb 的 SAT 距离 ≥ margin_c（自适应）；抓取位姿视锥检查。输出 (ok, m, μ) |
| 消费点① | 预演违例 → CAS 前替换：{重采样（VLA 重前向 1 次）、降速、回退}；不重排 SGP、不触发恢复宏；m9 归因记 tw_reject |
| 消费点② | $h^{\rm tw}$：当前孪生上 J=8 次初始位姿抖动蒙特卡洛失败率 → 子目标级 → 定义 18 融合（cap=1−FP_tw）；仅子目标切换时计算 |
| 消费点③ | oracle Ω 升级：E15 的 FK 间隙检查扩为场景碰撞（EE 轨迹 vs 孪生 obb）；E18 校准先决 |
| 关闭点 | w_tw=0 + 预演旁路 ⟹ SC2M-5 逐点等价（hash 抽查） |
| 成本 | <0.8ms/chunk（SAT 查表，\|O\|≤30）；twin_hazard <1.5ms（仅子目标切换） |

### 模块 P-t（新增）：TTA 确定性增广与五轴探针
| 项 | 规格 |
|---|---|
| 增广族 | A={恒等, 水平翻转+外参镜像修正, 光度 γ 抖动}（K=3 上限，固定 seed 逐 bit 可重放）；K' = g?K:1 |
| 聚合 | medoid：$j^*=\arg\min_j\sum_l d(c_j,c_l)$（EE 逐步 L2 + 夹爪 L1；tie-break 最小视图序；浮点固定归约序） |
| 门控 g | κ<θ_low ∨ 未见属性命中 ∨ 人为干扰事件；E[g]≤0.3 校准；episode 级 n_max=60 硬上限 |
| 五轴探针 | 会话统计：检测置信分布（未见轴）/背景相似度（背景轴）/干扰物密度（干扰轴）/EE 漂移（位置轴）/人形事件计数（人为轴）→ 条件化 SIG θ、TTA 触发、DRT 策略、SGP q |
| 关闭点 | K=1 或 g≡0 ⟹ 基座逐点等价 |
| 成本 | 期望 +≤24ms（命题 16-ii）；瞬时 +≤80ms（p99 150ms 内，n_max 兜底） |

### 模块 P-q（新增）：SIL 自模仿恢复学习（离线）
| 项 | 规格 |
|---|---|
| 合规 | C-SIL 检查点先决：训练数据仅用本地 dry-run 与官方开源数据集产生的 rollout；评测期 replay 只在线统计不入训练（与 P-05 同门） |
| 数据 | 黄金 replay + DRG ν_ctx rollout 中「oracle 通过 ∧ 子目标最终完成」的恢复片段；失败上下文向量 = (m 模式, κ, obb 属性, EE 误差, 局部遮挡比) |
| v0 检索式 | 失败模式 embedding（SIG/OCG 特征拼接）→ kNN k=1 → CAS 间隙过滤 → 实例化为参数化宏（目标/方位/幅度由检索项给定） |
| v1 蒸馏（可选） | 恢复策略头（条件于失败上下文），2×A100×1 天，评测前并入单权重（F6a 合规） |
| 接线 | ρ10 学习型恢复：宏命中→宏（严格 R5 行为）；长尾→检索（仅保留 p_nn>p_def 项）；限频 1/5s |
| 关闭点 | u_SIL=0 ⟹ 纯手写宏 ρ1–ρ9 |

### 模块 P-m'（深化）：PHM 融合 hazard
h_log（R5 单调 GBDT）⊕ h_tw（孪生先验）按定义 18 融合；溢出头/维护窗口/实例级 h_i 不变；校准门扩为 E16（ECE≤0.05）+ E18（FP<5%）联合。

### 模块 H'''（扩容）：VCR
ρ1–ρ10（新增 ρ10，SIL 接线，宏优先）；m9 归因新增 tw_reject / tta_hit / sil_fallback 标签；其余承 R5。

### 承接模块
A/B/C/F/I'/L/P-a 及 DRG/SGP'/BPM'/DRT：R5 规格零变更；DRG 的 USDS/WMA-0 为离线接口扩展；E-pivot 维持。

## 3. 伪代码（STW / TTA / SIL / 主策略）

```python
# ===== 先验来源：STW 场景孪生预演（模块 P-s）=====
class SceneTwin:
    def rebuild(self, M, fk):                 # 10Hz 与感知同环
        self.obbs = [(o.obb, inflate(o.obb, margin_by_track_age(o)))
                     for o in M.objects]      # 溯源不确定度 → 膨胀自适应
        self.k = fk                           # UNICALIB 运动链
    def rehearse(self, chunk, grasp_pose):
        for ee in fk_sweep(self.k, chunk):            # T_a 个 EE 位姿
            if ik_margin(self.k, ee) < MU_IK:
                return (False, "ik", ik_margin(self.k, ee))
            for obb, b in self.obbs:                  # 采样胶囊 vs 膨胀 obb
                d = sat_dist(capsule(ee), b)
                if d < MARGIN_C:
                    return (False, "coll", d)
        if not in_fov(grasp_pose):
            return (False, "fov", 0.0)
        return (True, None, None)
    def twin_hazard(self, chunk, J=8):        # 蒙特卡洛初始抖动 → 失败率
        fails = sum(not self.rehearse(jitter(chunk, s), s_grasp(s))[0]
                    for s in fixed_seeds(J))  # 固定 seed：确定性
        return fails / J

# ===== 分布来源：TTA 确定性增广（模块 P-t）=====
def tta_act(vla, obs, ctx, K=3):
    if not ctx.tta_gate:                      # κ 低/未见/人为干扰才触发
        return vla.act(obs, ...)              # K'=1：逐点基座
    views  = [deterministic_aug(obs, i) for i in range(K)]   # 固定 seed
    chunks = [vla.act(v, ...) for v in views]
    j = argmin_index([sum_l(dist(chunks[j], chunks[l])) for j in range(K)])
    return chunks[j]                          # medoid：保 chunk 相干，逐 bit 确定

# ===== 数据来源：SIL 检索恢复（模块 P-q，运行时侧）=====
def rho10_recovery(mode, ctx, sil):
    macro = sil.macro_for(mode)
    if macro is not None:
        return macro                          # 宏优先：严格 R5 行为
    nn = sil.knn(embed(ctx.failure_ctx), k=1) # 长尾兜底
    if nn and nn.p_nn > nn.p_def and cas_clearance(nn.pose) > 0:
        return instantiate(nn, ctx)           # 检索项实例化（限频 1/5s）
    return default_retry()                    # 全兜底：默认重试（R5 行为）

# ===== 主策略（SC2M-6）=====
class SC2M6Policy(SC2M5Policy):
    def get_action(self, obs):
        ctx = self.ctx()                                   # 统一上下文（A4 单调）
        M = self.maps[ctx.pid].latest()
        g = self.sig.update(obs.language, M)               # (G_s, β, κ, frontier, 五轴)
        self.twin.rebuild(M, self.fk)                      # ★孪生与感知同环
        ctx = self.phm.tick(ctx, self.verifier.drain_events(),
                            h_tw=self.twin.twin_hazard)    # ★融合 hazard（定义 18）
        ctx = plan_front(ctx, g, self.scores[ctx.pid])     # SGP'/BPM'（承 R5）
        stage, mode, conf = self.verifier(M, obs, ctx)     # m1–m10
        if ctx.events.has("m10") and self._rho9_ok():
            chunk = self._preemptive_backoff(ctx)          # ρ9（承 R5）
        elif mode != "ok" and self._hyst_ok(stage, mode) \
           and ctx.retries[stage] < 2 and ctx.t_rem > 40:
            ctx.retries[stage] += 1
            chunk = self._recovery_chunk(mode, M, obs, ctx,
                        target=self.drt.select_target(ctx, stage))   # DRT（承 R5）
            if mode in ctx.sil_longtail_modes:
                chunk = rho10_recovery(mode, ctx, self.sil)          # ★ρ10 兜底
        else:
            chunk = tta_act(self.vla, obs, ctx, K=3)       # ★TTA 门控增广
        ok, m, mu = self.twin.rehearse(chunk, ctx.grasp_pose)
        if not ok:                                         # ★预演拒绝（CAS 前移）
            chunk = self._resample_or_slow(ctx, m)         # 重采样/降速/回退
            self.verifier.register(("tw_reject", m))
        chunk, events = self.pipeline.run(chunk, ctx)      # 后置管线：零变更
        self.verifier.register(events)
        return self._pack(chunk)
```

## 4. 形式化要点（定义 17–19、命题 15–18 见想法区 §5；正确性论证与复杂度）

- **命题 7 继续零重证**：STW/TTA/SIL 均无 arm/grip 写者——STW 只把 chunk 替换为{重采样/降速/回退}（CAS 语义不变），TTA 只改 VLA 输入与输出聚合方式，SIL 离线。公理红利第二轮兑现：新增三来源层不触碰管线安全结构。
- **命题 15（预演拒绝）**：前置过滤器 + 误拒代价有界 $\le {\rm FP}\cdot\tau_{\rm one}$、无级联；捕获收益 5–15s 级；E18 门 FP<5% 保证期望代价/收益为正。
- **命题 16（TTA）**：medoid + 固定 tie-break + 固定归约序 ⟹ A4 保持（E15 双跑检验）；E[g]≤0.3 ⟹ 期望 +≤24ms，n_max 硬保 p99。
- **命题 17（SIL）**：宏优先 ⟹ 覆盖集单调不减、逐点不劣；长尾增量 = 长尾质量 × $(p_{\rm nn}-p_{\rm def})^+$。
- **命题 18（零等价链）**：$u^5\cup u^6$ 下 SC2M-6 ≡ SC2M-4；golden replay hash 抽查。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| STW rebuild+rehearse | <0.8ms/chunk（SAT 查表，\|O\|≤30） |
| twin_hazard（J=8） | <1.5ms（仅子目标切换时计算） |
| TTA（门控内） | 瞬时 +(K−1)t_fwd ≤ +80ms；期望 +≤24ms；n_max=60/episode 硬上限 |
| SIL 检索 | kNN 查表 <0.1ms |
| PHM 融合 | +0.01ms（标量融合，承 R5 <0.2ms） |
| 后置管线（CCM/LCM/AGC/CAS） | <1.3ms（承 R4/R5 零变更） |
| 管线合计（非 TTA 路径） | <2.3ms/chunk（R5 <1.5 + STW 0.8），p99 150ms 预算内余量充足 |

## 5. 实验设计（E1–E17 承前；新增 E18–E20）

### E18 STW 孪生校准与收益（本轮第一优先级）
golden replay（32 任务 × ~30 episodes）上孪生预演判违 vs 实际结局：(a) 误报率（预演违例但任务成功）<5%；(b) 捕获率（m6/m7 硬失败被预演提前标红）≥30%；(c) h^tw reliability 曲线 + h^cap 设定；(d) w_tw=0 + 预演旁路 hash 等价抽查。判定门：(a)(b) 双过才接消费点②（h^tw 融合）；任一不过 → 仅保留消费点③（oracle 强化，无运行时行为变更）与消费点①的「降速」子集（不拒绝）。

### E19 TTA 收益与延迟
未见物品/背景轴 replay 对照：{K=1, K=2, K=3} × {门控开/关}。指标：泛化轴成功率 +≥2pp、p99 延迟 ≤150ms、双跑 hash 全等（A4）、触发率 ≤0.3、medoid vs 逐元素均值消融（chunk 相干性/轨迹平滑度）。判定门：不过 → 仅抓取接近段启用 / K=2 / 关闭。

### E20 SIL 长尾恢复对照
失败注入 replay（显式构造无对应宏的长尾失败模式 ×20）：宏 vs 宏+ρ10。指标：长尾二次成功率 +≥3pp、误触发率 <1%、步骤分、u_SIL=0 hash 等价。判定门：不过 → 检索项阈值上调 / 关闭 ρ10。

### 承接
E14/E15/E16/E17 承 R5（E15 oracle 扩容为场景碰撞；E16 加融合 hazard 校准联测）；E1–E13 承前；USDS/WMA-0 评估报告挂在 E14/E16 的离线附录。

## 6. 资源预算（第 6 轮增量）

| 项 | 量 |
|---|---|
| STW runtime（孪生重构器 + Π + 三消费点接线） | 0 GPU；1 人周 |
| STW 离线（WMA-0 / USDS 评估） | 0 GPU（调研 + 试跑）；0.5 人周 |
| TTA（增广族 + medoid + 门控 + 五轴探针） | 0 训练 GPU（推理端）；0.5–1 人周 |
| SIL v0（C-SIL + 筛选器 + 检索库 + ρ10 接线） | 0 GPU；1 人周；v1 蒸馏 2×A100×1 天（可选） |
| 推理延迟 | 非 TTA 路径 <2.3ms/chunk；TTA 期望 +≤24ms；p99 150ms 不变 |

## 7. 创新点状态表（跨轮维护 · 第 6 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | (ε_R,ε_t) 实测 + 维护窗口联调 |
| P-02 | BEV 语义地图 | 深化 | 字段接口冻结（STW obb 溯源依赖） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → DRG 增广数据 → stage-2 GRC |
| P-04 | 3D 一致增广（并入 P-18 训练轨） | 深化 | ν_vis 管线 + E14（+USDS 评估） |
| P-05 | 评测数据飞轮 | 条件启用 | §5 条款原文（与 C-SIL 同门） |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot） | 立项 | E-pivot |
| P-08 | VCR（m1–m10, ρ1–ρ10） | 深化 | E5 + ρ10 统计 |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6 |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学 | 立项 | E7 dry-run |
| P-12 | SIG（+κ 传播 + 五轴探针） | 深化 | 切分脚本 + E9（+TTA/DRT 消费） |
| P-13 | AGC | 深化（归并 P-15） | v0 挖掘 + E10 |
| P-14 | CAS | 深化（归并 P-15） | E8 |
| P-15 | AMP 动作中间件管线 | 深化（结构零变更） | E15（oracle 扩容后复跑） |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | 深化（融合 hazard 折减） | E13 + E16/E18 联测 |
| P-18 | DRG 域随机化程序（训练轨+验证轨） | 深化（R5 押注） | E15/E14（+USDS/WMA-0 接口评估） |
| P-19 | PHM 在线风险预测 | 深化（融合 hazard） | E16 + E18 联测 |
| P-20 | DRT 差异化重试定位 | 深化 | E17 |
| P-21 | SIL 自模仿恢复学习 | **本轮立项** | C-SIL 门 → 筛选器 + 检索库 + E20 |
| P-22 | STW 场景孪生预演 | **本轮立项 · 押注** | 孪生重构器 + Π + E18 |
| P-23 | TTA 确定性增广与泛化轴探针 | **本轮立项** | medoid 聚合 + 门控 + E19 |

## 8. 风险表（新增 R-V124–R-V126；R-V101–123 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V124 | 孪生几何保真不足（BEV 2.5D、软物/堆叠接触）→ 预演误报风暴 / h^tw 带偏 SGP | 预演只拒绝不重排 + margin 随 track 年龄自适应 + E18 FP<5% 门 + h^cap 封顶 + E18 先于消费点② | w_tw=0 + 预演旁路（SC2M-5 逐点等价，hash 抽查） |
| R-V125 | TTA 聚合漂移破坏 chunk 相干性 / 延迟超 p99 | medoid 而非逐元素均值 + 触发率门 E[g]≤0.3 + n_max 硬上限 + E19 消融 | K=1 / g≡0（逐点等价） |
| R-V126 | SIL 分布自指（只学自己会恢复的模式）/ 评测数据合规未解 | C-SIL 合规门（评测期数据不入训练）+ ν_ctx 注入新失败模式 + 宏优先 + 只保留 p_nn>p_def 项 | u_SIL=0（纯宏，R5 行为） |
| （承）R-V121–123 | DRG 广度-深度 / PHM 失准 / DRT 误关联 | 同 R5（R-V122 的迁移假设根因由 STW 先验兜底，风险等级下调） | 同 R5 |
| （承）R-V101–120 | 同前（AMP 通道泄漏 / LCL 漂移 / SGP 误剪 / CAS 白名单 / §5 条款未核实等） | 同前（E15 覆盖扩为场景碰撞） | 同前 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-22 STW**——它是唯一同时命中三件事的组件：直解 R5 最大风险（给 hazard 一个不依赖训练分布的第一性先验）、把 CAS 从「末位拦截」前移为「预演拒绝」（结构性抢跑，误拒代价有界而捕获收益 5–15s 级）、并给 E15 oracle 补上场景级碰撞维度；0 GPU、<1ms、确定性、可一键回退，而 F16 显示官方孪生谱系（WMA-0/USDS）正在成形——先把几何孪生做扎实，学习式上游可用时即可无损接入。次级押注 P-23 TTA：泛化是计分主轴而推理端无人设防（B16），medoid+门控设计把 A4 确定性与延迟风险都钉死，加错也回得去。

## 10. 来源（检索日期 2026-12-05，本轮新鲜检索）

1. unibot.unitree.com index/challenges/leaderboard/runs 四页实测（榜单与 Runs「Coming Soon」；32 任务/32k 演示/169h；七步参赛流程）
2. GitHub API：unitreerobotics/unibot_submission（edd0a1c9 @2026-08-21；README policy interface + obs_delta_indices 键控观测集）；unitreerobotics/unifolm-wla（0a1aa87b @2026-09-29）
3. HF API：collections unibot-v1-challenge-dataset（G1_Dex1_HangCup：1043 episodes/fps30/头立体双目相机结构）；models UnifoLM-WMA-0-Base/-Dual（2026-09-13，Apache-2.0）；datasets unitree_sim_isaaclab_usds（modality:3d，2026-12-03 更新）；G1_Dex1 新任务数据集 2026-11~12 密集更新
4. 规则手册 §1–§2.2（承 R2/R4；§2.3–§6 未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. 理论锚点：SIL（Oh et al. 2018）、DAgger（Ross et al. 2011）、TTA/TENT（Wang et al. 2021，本方案有意不取在线更新）、OBB SAT（Gottschalk et al. 1996）
<!-- ARTIFACT:END -->