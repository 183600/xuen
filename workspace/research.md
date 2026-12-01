<!-- IDEA:START -->
**灵感词**：放置、分布外泛化、UniBot世界挑战赛

**继承关系**：状态文件上一轮为第 8 轮（灵感词：深度学习/知识图谱，新增 IP-U-21/22、并入 IP-U-07/12，有效 17 项）。本轮为「灵感驱动研究循环」新循环第 2 轮（研究进程第 9 轮），在其上「深化+修剪」：

1. **新增 IP-U-23「放置闭环原语 PLC：偏置补偿 + drop-and-nudge 自检」（P1，执行层）**：本轮把 32 任务名单逐项拉出（F75），place-dominant 任务 ≈ 16/32（Store×3 / Organize×4 / Pack×3 / Stack×2 / ColorArrangement / FruitCollection·Sorting / ToolboxStorage / PlacePhotoFrame）——放置是「平均成功率」的最大单一杠杆；且放置有抓取没有的两个性质：无力觉释放是开环（弱点），但**结果可自检**（免费闭环信号，F75/F77：obs 四相机覆盖目标区）。范式从「更准的开环」换成「闭环自检 + 微修正」。
2. **新增 IP-U-24「OOD 感知路由与跨集边际化」（P0，运行时）**：官方五轴泛化（位置/干扰物/背景/未见物品/人为干扰）= 把 OOD 方向写在规则里；推理侧把「泛化」转化为「已知终点的边际化」：每任务多集 ⇒ 首集 OOD、随后每集经 L1 记忆喂一个新样本，OOD 程度指数衰减 m_k = m₀·exp(−λ(k−1))（§2.23）；新颖度路由（§5）决定每集用「记忆先验 / 保守 / 激进」哪档行为。
3. **IP-U-03 升格**：「失败挖掘 + 语言改写」→「失败挖掘 + **五轴协议对齐增广**数据引擎」——语言改写只是第五轴之外的附赠；五轴各自有工程可行的增广实现（§2.24），训练侧把官方声明的评测分布当作增广配方。
4. **修剪 2 处**：IP-U-16 的「图条件化嵌入（GNN z_G cross-attn/prefix）」降级入假设区（E34 成本高、R-U-41 未除），OG-KG 保留 L2 schema+谓词+查表三用，**放置关系 schema（store/stack/insert 的 affordance 与目标关系）升为首批具体化对象**，直接服务 IP-U-23；IP-U-10（sim-to-real 排序风险控制）并入 IP-U-08（排序风险=后验估计+提交预算的同一段账）。新增 2、修剪 1（退役），有效 **18 项**。
5. **深化**：IP-U-21 找到增广-巩固共振——协议对齐增广正是 CLS「离线交错回放」的工程实现（新轴样本与 ID 样本按 λ_mix 交错，防 R-U-44）；IP-U-22 落地收窄：place post-condition 自检是 SRS 谓词族中**最可验证的子集**（RGB 可判读、无接触推断），升为第一谓词族；IP-U-20 补上 OOD→IID 边际化的定量形式（承前 E30 分段统计获得理论对接）。

**直觉（先给直觉）**：

1. **「放置」——抓取成功不等于任务成功，而榜单只认任务成功。** 32 任务里一半以上以「物体进入目标关系」收尾（容器内/堆叠上/成行排列/装袋入盒），这些任务的失败往往发生在抓取成功之后：释放时机、开爪宽度、下压量、目标点偏置——全是无力觉下的开环决策。但放置和抓取有个本质区别：**放置的结果写在整个场景里**（物体最终在哪，四相机看得一清二楚），而抓取结果只写在夹爪里（无力觉看不见）。所以放置不该模仿抓取走「更准的开环」，而应走「释放 → 看一眼 → 推一下」的闭环；这个闭环每一步用的都是官方接口已经给的东西（SSM 跟踪、ee 位姿通道、L1 记忆）。
2. **「分布外泛化」——五轴不是考题，是考试大纲。** 别人把 5 类泛化当「泛化难题」硬扛，官方其实把偏移方向提前印在了规则里：既然知道考「位置/干扰物/背景/未见物品/人为干扰」五个方向，训练时就可以按这五个方向定向增广（而不是无差别 domain randomization），推理时就可以按新颖度路由（已知场景激进、未知场景保守）。更关键的是协议结构：**每任务多集评测 ⇒ 测试分布本身非稳态**——第一集面对的是 OOD，第二集起它就是「我见过的分布」；把 OOD→IID 的转换交给服务级记忆（官方 reset() 钩子承认的合法生命周期），泛化问题就被边际化了。
3. **「UniBot世界挑战赛」——榜单 UI 已 Live、数据未上、头部无人可见 ⇒ 空白窗口期。** 榜单「Ranking · Live」骨架已上线（F72），说明评测管道在运转；数据集 2026-10-14 批量更新、下载量 2-3k/任务（F75）说明头部选手已在用官方数据+底座。此时押注点不在「更好的模型」（WLA-1.0-Base gated=False 人人可得），而在**没人系统做过协议结构套利**：放置闭环（§2.21）、五轴对齐增广（§2.24）、跨集边际化（§2.23）——三件事都写在规则与数据里。反面警示（F76：2611.33398 Best-of-N steering → reward hacking）：测试时优化过猛会把评测器特有的偶然当规律，MDL 准入与跨轴留出是对冲。

**严谨定义（再给定义）**：

1. **放置闭环**：place 阶段 = (p*, w, t_rel, T_check, nudge)。p* = p_goal − μ̂_b（系统偏置预补偿，μ̂_b 来自 L1 按instruction_hash × 容器类 × 物体类 检索的偏置统计）；w = 开爪宽度（物体尺寸先验）；t_rel = 释放时机（高度门 + 速度门）；T_check = 释放后 SSM 跟踪 + post-condition 判别器 c_place ∈ [0,1]；nudge = |b| ∈ (r_tol, r_tol+r_nudge] 且 c_place < c_th 时，ee 模式一次接触式微调（安全门 = 碰撞校验 + 限位，IP-U-13 梯1 共享）。成功判据：‖b‖₂ < r_tol，b ~ N(μ_b, σ_b²I)。
2. **OOD 边际化**：设第 k 集的「有效分布距离」d_k，则 d_k ≈ d_∞ + d_0·exp(−λ(k−1))，λ 由记忆吸收速率决定（L1 命中率 × 先验质量）；平均成功率 S̄(n 集) = S_IID − Δ_OOD·(1/n)·Σ_k exp(−λ(k−1)) ⇒ 提升 = Δ_OOD·(1−e^{−λn})/(n(1−e^{−λ}))，随 n 与 λ 单调增——**每任务集数越多，记忆杠杆越大**。
3. **新颖度路由**：n_t = softmax 融合(视觉 NN 距离, 语言 embedding 距离, SSM 场景向量马氏距离)；n_t > n_hi ⇒ 保守档（低速+纯先验+禁 nudge），n_lo < n_t ≤ n_hi ⇒ 正常档（记忆先验+PLC），n_t ≤ n_lo ⇒ 激进档（L3 预演剧本+满速）。

**关键洞见**：第 6~8 轮依次证明「服务架构就是模型」「元数据也是模型」「训练信号可设计」；本轮补上第四块拼图——**评测协议本身是可对齐的分布**：五轴=官方印在规则里的 OOD 方向（训练侧定向增广），多集结构=官方给定的适应窗口（推理侧边际化），放置判据=官方定义在场景里的可自检信号（执行侧闭环）。三轮拼起来：权重开放（F57）之后，榜差的来源是「对协议结构的利用深度」，而不是模型本身。

**一句话押注**：押 **IP-U-23（放置闭环 PLC）× IP-U-24（五轴对齐 + OOD 边际化）**——place-dominant 任务占 32 项的一半（F75 名单实证）而文献里「无力觉精细放置」直接先例为零（F76 检索）；五轴方向官方已声明、多集结构官方已给定，但没有任何工作把「协议结构」同时当作训练增广配方与测试时边际化通道——两头都是规则里的免费信息，先做先得。

**本轮最大风险（一句话）**：r_tol（放置容差）与 c_place 判别器的假阳性直接决定 PLC 是「免费杠杆」还是「步分损耗器」——容差只能从手册/首日实测反推（开放问题 31），判别器必须用官方 32000 episodes 的 keyframe 训练并在孪生里过 E35 的误判率门（<3%），否则 nudge/retry 的每一步都在烧步分。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 创新点研究 · 第 9 轮（新灵感循环第 2 轮；灵感：放置 / 分布外泛化 / UniBot世界挑战赛）

> 轮次说明：上一轮为第 8 轮（深度学习/知识图谱，新增 IP-U-21/22、并入 IP-U-07/12，有效 17 项）。本轮「深化+修剪」：新增 IP-U-23（放置闭环 PLC）、IP-U-24（OOD 感知路由与边际化）；IP-U-03 升格（五轴协议对齐增广）；IP-U-16 图条件化降级入假设区（本体保留）；IP-U-10 并入 IP-U-08。新增 2、修剪 1，有效 **18 项**。§2.1~2.20、E1~E34、R-U-01~42 承前有效，不再重述。

## 0. 本轮核查更新（新增 F71~F77，检索日 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F71 | challenges.html 复查（webfetch 正常读取；curl 567 为反爬非站点故障）：32 任务 / 32000 episodes / 169h 不变，副标题明示「grasping, **placement** and bimanual coordination」；手册链接改为飞书 docx（scnhkkqlu12w.feishu.cn），七步参赛流程不变 | https://unibot.unitree.com/challenges.html |
| F72 | leaderboard.html：页面已挂「Ranking · Live」与筛选器骨架（用户/模型），表格仍「即将发布Coming Soon」——**榜单 UI 上线、数据未公开**，头部方案仍不可见 | https://unibot.unitree.com/leaderboard.html |
| F73 | 手册仍登录墙：curl -L 302 → accounts.feishu.cn（承 F55，中英文档均不可读） | curl 实测 |
| F74 | unibot_submission 无新提交：最新 commit edd0a1c9（2026-08-21）「version 2, support observation-based frame-skipping stacking」——**commit message 从提交层面证实 F60④ 的 obs 帧偏移堆叠语义**；7★/6 fork | GitHub API |
| F75 | **HF collections 增至 13 个**（+3：UnifoLM_R1_Dex1_Dataset、UnifoLM_G1_Table-top_Manipulation_Dataset、UnifoLM_WBT_SMPL_Dataset）；**UniBot-V1 Challenge Dataset 32 项任务全名单实证**（collection 详情逐项拉取）：ZipUp、ColorArrangement、Unlock、DisconnectEthernet、ConveyorSorting、FruitCollection、FoldTowel、OrganizeBookshelf、FruitSorting、SpellRobot、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlugCharger、SyringeWaterTransfer、PlugInEthernet、PlacePhotoFrame、RemovePinnedNote、PourOutMedicine 等——**place-dominant（收纳/整理/堆叠/打包/排列）≈ 16/32**；每任务 969~1067 episodes（≈1000，与 32000/32 吻合）、fps=30、4 相机（头双目左右+双腕）、640×480、AV1、hasState=False、gated=False；数据 lastModified 2026-10-14（批量更新）、下载 2-3k/任务 | HF collections API（owner=unitreerobotics） |
| F76 | **arXiv 检索（cat:cs.RO，2026-11-30）**：①Cairn 2611.34914（物体中心 3D 轨迹先验「驾驶」冻结 VLA——不动权重的外挂修正，轨迹先验参照）；②Verify2Act 2611.25243 / DiVeR 2610.04933 / PlanDiv 2611.20010（VLA 测试时验证器/扩展）；③**2611.33398：Best-of-N 测试时 steering 会导致 reward hacking**（反面警示）；④2610.05492（VLA 上下文检索何时有效——记忆检索适用条件）；⑤Intervention-Robust VLA 2611.28289（多样示范+安全过滤器→人为干扰轴参照）；⑥2610.12684（非抓取多物体放置、扩散轨迹规划）；⑦**「precise placement」+「release/grasp」直接检索无「无力觉精细放置闭环」先例**——放置是文献欠探索面 | arXiv API |
| F77 | WLA-1.0-Base 数据侧补充：dataset_statistics.json 覆盖 UnifoLM_G1_Dex1 动作/状态统计（F58 承前）；F75 的 hasState=False 与接口 obs 一致（图像+关节+EE 位姿+夹爪，无力/触觉通道） | HF API 承前 F57/F58/F60 |

**上一轮结论存废**：F54~F70 复查成立（F71~F75/F77）；F60④ 获 commit 级背书（F74）；榜单「Coming Soon」结论不变但 UI 已 Live（F72）；上轮 §2.17~2.20、E31~E34、R-U-39~42 全部保留。**IP-U-16 的图条件化（z_G）降级入假设区**，不推翻 OG-KG 本体。

## 1. 三个灵感词 → 赛题内可优化对象

| 灵感词 | 本轮新事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 放置 | place-dominant ≈16/32（F75 名单实证）；文献无力觉精细放置先例（F76）；place 结果可从四相机自检（F75/F77） | 放置=平均成功率最大杠杆 + 唯一「结果可自检」的原语；范式从开环精度改为闭环自检+微修正 | IP-U-23 新增；§2.21/2.22 |
| 分布外泛化 | 五轴=官方声明的评测分布方向（F71 承前）；每任务多集 ⇒ 测试分布非稳态（F60① reset 边界） | 训练侧：五轴定向增广配方；推理侧：新颖度路由 + OOD→IID 指数边际化 | IP-U-24 新增；IP-U-03 升格；§2.23/2.24 |
| UniBot世界挑战赛 | 榜单 UI Live/数据未上（F72）；数据集 10-14 更新、下载 2-3k/任务（F75）；WLA-Base 开放（F57 承前） | 头部不可见+模型人人可得 ⇒ 押注「协议结构套利」窗口期；Best-of-N reward hacking 警示（F76③） | §2.25；R-U-45；押注句 |

## 2. 定量推导（承前 §2.1~2.20；本轮 §2.21~2.25）

### 2.21 放置的偏置-容差模型：两个杠杆的定量账

```text
模型：放置成功 ⇔ ‖b‖₂ < r_tol，b ~ N(μ_b, σ_b²I)（2D 目标面）
  b = 释放偏置 = 系统部分 μ_b（可学习）+ 随机部分 ε~N(0,σ_b²)
零均值基准（Rayleigh）：P₀ = 1 − exp(−r_tol²/(2σ_b²))
杠杆 1（μ̂_b 预补偿，IP-U-23）：aim offset p* = p_goal − μ̂_b
  补偿后回到零均值模型；补偿前（μ_b=r_μ 方向对齐容差最坏）：
  P_bad ≈ 1 − exp(−(r_tol−r_μ)²/(2σ_b²))（一阶近似）
数字例：σ_b=3cm, r_tol=2cm：
  无偏：P₀ = 1−exp(−4/18) ≈ 0.20
  μ_b=1.5cm 未补偿：P ≈ 1−exp(−0.25/18) ≈ 0.014 ⇒ **14× 差距**
  ⇒ L1 记忆只需给每个 (instruction_hash, 容器类, 物体类) 桶攒 O(10) 次
    释放观测即可估 μ̂_b（样本均值，2 维），是最廉价的杠杆。
杠杆 2（nudge 救回，IP-U-23）：P_total = P₀ + P(r_tol<‖b‖<r_tol+r_nudge)·η
  η = nudge 成功率（接触式微调，ee 模式直改，安全门内）
  数字例：σ_b=3cm, r_nudge=1.5cm, η=0.6：
  P(r_tol<‖b‖<3.5cm) ≈ exp(−4/18)−exp(−12.25/18) ≈ 0.80−0.51 = 0.29
  ⇒ P_total ≈ 0.20 + 0.29×0.6 ≈ 0.37（**+17pt**，双杠杆合计 ≈ 26×）
约束：nudge 预算 ≤1 次/集（步分损耗上限）；|b|>r_tol+r_nudge 或安全门
  不过 ⇒ 直接失败签名入 L1/IP-U-03（重试由集级预算决定，不链式）。
风险：以上数字对 r_tol 敏感（r_tol=3cm 时 P₀≈0.39，杠杆变小但仍为正）
  ⇒ r_tol 与步分敏感度是 E35 第一扫描轴（开放问题 31）。
```

### 2.22 place-dominant 任务盘点：成功率杠杆的分布（更新 F66 原语分类）

```text
32 任务按收尾判据重分类（F75 名单）：
  place-dominant（收尾=物体进入目标关系）≈16：StoreCups/StoreEarphones/
    StorePaddle/ToolboxStorage/Organize{Bookshelf,PencilCase,Stationery,Tools}/
    StackBowls/PaperCupStacking/Pack{Doll,Bag,Phone}/ColorArrangement/
    FruitCollection/FruitSorting/PlacePhotoFrame
  grasp-transfer 混合（放置+交接/双臂）≈8：ConveyorSorting/FoldTowel/ZipUp/
    Unlock/DisconnectEthernet/PlugCharger/PlugInEthernet/RemovePinnedNote
  其他（倒/注/拼写/工具）≈8：PourOutMedicine/SyringeWaterTransfer/
    SpellRobot/PickOutBatteries…
推论：①平均成功率的 50% 权重压在 place 类收尾上——IP-U-01 任务分层的
  第一优先级从「步分便宜」升级为「place-dominant 且 r_tol 大」（如 ColorArrangement
  成行排列 vs StackBowls 精确堆叠，容差估计差 2~3×，先用孪生+keyframe 标定）；
  ②F66 的 8 类原语中 place 系应拆为 place-onto（面）/place-into（容器）/
  place-stack（堆叠）/place-row（排列）四子类——目标关系不同 ⇒ μ_b 结构不同
  （onto 主要垂直偏置，into 水平+入口偏置，stack 高度累积，row 间距漂移），
  L1 分桶键 = (instruction_hash, place 子类, 物体类)，桶数 O(1e2) 仍免费量级。
```

### 2.23 OOD→IID 边际化：多集评测的指数衰减模型

```text
设第 k 集有效分布距离 d_k = d_∞ + d_0·exp(−λ(k−1))
  d_0：首集新颖度（五轴偏移幅度）；d_∞：不可约随机性（场景重随机化）
  λ：记忆吸收速率 ≈ f(L1 命中率, 先验质量, 增广覆盖)
平均成功率（n 集等权）：
  S̄ = S_IID − Δ_OOD·(1/n)·Σ_{k=1..n} exp(−λ(k−1))
     = S_IID − Δ_OOD·(1−e^{−λn})/(n(1−e^{−λ}))
  n→∞ 时损失→0；λ 大（记忆好）⇒ 损失集中在前 1~2 集。
数字例：λ=0.8, Δ_OOD=25pt：n=1 ⇒ −25pt；n=3 ⇒ −12.4pt；n=5 ⇒ −8.4pt
  ⇒ 若评测每任务 3~5 集，仅边际化一项就价值 12~17pt 平均成功率。
设计推论：
  ①首集投入可以更激进（首集注定是最低分集，步分损耗在低基数上更便宜）；
  ②λ 的两个放大器：E30 分段统计已具备（第 1/3/5 集）→ E36 拟合 λ 并
    分轴报告（人为干扰轴 λ 可能≈0：干扰者非平稳，记忆帮助有限——诚实边界）；
  ③m_k 曲线是 IP-U-20 的「记分牌」：若第 3 集仍无显著回升 ⇒ L1 摘要键
    或检索粒度错误（诊断信号，而非继续堆记忆）。
```

### 2.24 五轴协议对齐增广：成本-收益预算（IP-U-03 升格）

```text
五轴增广配方（对 32000 episodes 离线增广，输入侧 only，不动动作标签）：
  轴1 位置：目标/物体空间抖动 ±σ_pos（SSM 坐标系内平移+裁剪外推）——便宜
  轴2 干扰物：检测+inpainting/复制粘贴插入非目标物体——中（需分割质量）
  轴3 背景：色彩迁移/混合替换头部相机背景区域——中
  轴4 未见物品：实例替换（分割+重渲染/纹理交换）+ 语言改写（原 IP-U-03）——贵
  轴5 人为干扰：WBT/全身数据的人形分割注入近臂轨迹——贵
预算：增广倍数 α（每 episode 生成 α 个变体）；交错回放比例 λ_mix=ID:(增广)
  （CLS 交错巩固，IP-U-21）：α=1、λ_mix=1:1 起测；OOM 时按轴 1>2>3>5>4 降级
  （性价比排序：位置最便宜最像官方随机化；未见物品最贵且可与「开放词表
  底座能力」互补）。
收益模型：OOD 轴 j 上 Δ_S_j ≈ g(评测偏移幅度 × 增广覆盖度)；
  E37 逐轴消融防 R-U-44（增广-ID 冲突）；判停判据：ID 成功率跌幅 >2pt 即
  回退该轴。
合规注意：官方数据集 license 待查（F57 只证模型 apache-2.0；数据 gated=False
  ≠ 可任意衍生增广）——开放问题 32。
```

### 2.25 放置自检判别器与路由的运行时预算

```text
c_place 判别器：输入=释放后 T_check 帧的目标区裁剪（4 相机中选 2）
  + 物体/目标关系 embedding；输出 c_place∈[0,1]
  训练数据：官方 32000 episodes 的 place keyframe（成功=正样本）+ 孪生
  注入负样本（偏置 b 注入，§2.21 反向生成）——正负比 1:1 校准
  推理：轻量 CNN/ViT-tiny，边缘核预算 ≤3ms（占 ≤10ms 的 1/3）；
  或云层预计算特征+边缘二元头（与 §2.11 双速一致）
新颖度路由 n_t（IP-U-24）：视觉 NN 距离（Faiss ≤1e3 条目 <1ms）+
  语言 embedding 距离 + SSM 马氏距离，softmax 融合——云层算、边缘用
  总账：PLC（判别器+nudge QP）+路由 ≈ ≤5ms，与避障梯1/CBF 共享边缘核
  预算时互斥调度（TTC 事件优先级 > PLC > 路由更新），仍满足 ≤10ms（§2.11）。
```

## 3. 研究空白矩阵 v6（新增放置/测试时 steering 簇；承前结论：无 ≥3 命中）

约束口径承前：**C1** 固定接口 chunk 评测；**C2** 无力/触觉；**C3** 桌面人形+pivot 通道；**C4** 官方 32 任务五轴泛化协议；**C5** 真机配额稀缺。◐=部分相关。

| 论文簇 | C1 | C2 | C3 | C4 | C5 | 一句话 |
|---|:--:|:--:|:--:|:--:|:--:|---|
| 放置/轨迹先验簇（Cairn 2611.34914 / 非抓取多物体放置 2610.12684 / Hi3R-VLA 2611.31535） | ✗ | ◐/✗ | ◐ | ✗ | ◐ | 轨迹先验/扩散放置规划——无固定接口、无力觉放置闭环先例 |
| 测试时验证/steering 簇（Verify2Act 2611.25243 / DiVeR 2610.04933 / PlanDiv 2611.20010 / Best-of-N 风险 2611.33398） | ✗ | ✗ | ◐ | ✗ | ◐ | 验证器/扩展在模型内或生成侧，无「官方判据可自检」的 place 闭环，且 2611.33398 揭示过拟合评测器风险 |
| 检索适应簇（2610.05492 检索何时有效） | ✗ | ✗ | ◐ | ✗ | ◐ | 给记忆检索适用条件提供依据，非评测协议方法 |
| 干扰鲁棒簇（Intervention-Robust VLA 2611.28289） | ✗ | ✗ | ◐ | ◐ | ◐ | 多样示范+安全过滤器——训练侧接近轴5 增广，但无跨集边际化 |
| 静态图/LLM 规划、模型内记忆、避障、跨具身簇（F69/F61/F62/F63 承前） | ✗ | ✗ | ◐ | ✗ | ◐ | 承前结论不变 |

**矩阵结论 v6**：仍无 ≥3 命中；C1∩C4、C2∩C4 依然为空。空白格更新为八个（承前①~⑥）：⑦**「无力觉放置闭环（偏置补偿+nudge 自检）×固定 chunk 接口」**——F75 证明 place 占半壁任务、F76 证明文献为零（IP-U-23 独占）；⑧**「官方五轴协议对齐的定向增广 + 跨集 OOD 边际化」**——五轴方向与多集结构都是官方给定的结构信息，无文献把「评测协议」同时当作训练配方与测试时适应窗口（IP-U-24/03/20 独占）。

## 4. 创新点清单 v9（18 项有效；★=本轮深化/改写/新增）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备。

| 编号 | 名称 | 优先级 | v9 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | ★ 分层依据升级：place-dominant 盘点（§2.22），首攻「place 且容差大」任务 |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 不变（放置自检复用 SSM 跟踪与位姿估计） |
| IP-U-03 | ★ 失败挖掘 + 五轴协议对齐增广数据引擎（升格） | P0 | 重写见下 |
| IP-U-04 | SSM 驱动干扰检测与内容级防御 | P1 | 不变（防御原语=避障梯2 承前） |
| IP-U-05 | 接口/延迟/信用分工程 | P1 | ★ 首日清单加：r_tol 探测（放置实验性任务上做偏置-成功曲线） |
| IP-U-08 | ★ 排行榜贝叶斯估计与预算分配（并入原 IP-U-10） | P0 | 排序风险控制并入：后验+提交预算同段账 |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | ★ 新增职责：E35 偏置注入/E36 边际化曲线/E37 增广回放的仿真底座 |
| IP-U-13 | 预测占据动态避障层 | P1 | ★ nudge 安全门与梯1 CBF 共享（互斥调度，§2.25） |
| IP-U-14 | 官方 UnifoLM 底座栈利用 | P0（门） | ★ 增广训练走官方 train_action_expert 配方（增广集作为额外语料） |
| IP-U-16 | ★ 跨任务操作知识图谱 OG-KG v2（收窄） | P1 | 图条件化（z_G）降级入假设区；保留 schema+谓词+查表；**place 四子类关系 schema（onto/into/stack/row）升为首批具体化**，供 IP-U-23 分桶与 IP-U-22 谓词 |
| IP-U-17 | 关节空间优先的混合执行层 | P1 | 不变（ee 模式=nudge 作用面承前） |
| IP-U-18 | 研究空白测绘与对标 | P0（方法） | ★ 矩阵 v6：新增空白格⑦⑧ |
| IP-U-19 | 云边协同双速服务架构 | P0 | 不变（PLC 判别器云预计算+边缘二元头走双速） |
| IP-U-20 | 服务级分层长期记忆系统 | P1 | ★ L1 分桶键升级为 (instruction_hash, place 子类, 物体类)；新增 μ̂_b 偏置统计与 m_k 记分牌职责 |
| IP-U-21 | KG 模式归纳-巩固引擎 SICE | P0 | ★ 协议对齐增广=CLS 离线交错回放的工程实现（λ_mix 进巩固队列）；MDL 准入防 R-U-45 评测器过拟合 |
| IP-U-22 | KG 编译的符号运行时监督器 SRS | P1 | ★ 落地收窄：place post-condition 自检=第一谓词族（RGB 可判读、最可验证），c_place 即 SRS 的首个校准信号 |
| IP-U-23 | ★ 放置闭环原语 PLC（新增） | **P1** | 重写见下 |
| IP-U-24 | ★ OOD 感知路由与跨集边际化（新增） | **P0** | 重写见下 |
| ~~IP-U-07~~（并入 22） / ~~IP-U-12~~（并入 19） / ~~IP-U-10~~（并入 08） | — | — | 承前+本轮退役 |

### IP-U-23 ★ 放置闭环原语 PLC：偏置补偿 + drop-and-nudge 自检（新增 P1）

- **动机**：F75（place-dominant≈16/32，官方副标题点名 placement）+ F76（文献零先例）+ place 结果可自检（四相机覆盖目标区，无力觉也可判读）。§2.21 定量账：μ̂_b 补偿 + nudge 在典型参数下合计 ≈26× 成功率提升潜力（对 r_tol 敏感，E35 扫描）。
- **与现有方案差异**：Cairn（2611.34914）给冻结 VLA 加轨迹先验但不做释放后闭环；Verify2Act/DiVeR 验证在生成侧、无「官方判据自检」；文献无「无力觉精细放置闭环 × 固定 chunk 接口」。本项全部用官方接口已有信号（SSM、ee 通道、L1 记忆）。
- **技术可行性**：高（判别器=keyframe 分类器；nudge=ee 目标直改 ≤1.5ms 承前）；核心不确定=r_tol 与 c_place 假阳性（R-U-43）。
- **所需资源**：keyframe 训练数据（官方 32000 episodes）、孪生 E35、边缘核 ≤3ms 预算；无新算力。
- **落地步骤**：①place 四子类 schema 定义（IP-U-16）；②c_place 判别器训练（正=官方成功 keyframe，负=孪生偏置注入）；③μ̂_b 检索+aim offset；④nudge 安全门（碰撞+限位+预算 1 次/集）；⑤E35 消融定 c_th/r_nudge。
- **风险**：R-U-43（判别器误判/容差未知）；nudge 物理安全（安全门硬约束）。

### IP-U-24 ★ OOD 感知路由与跨集边际化（新增 P0）

- **动机**：五轴=官方印在规则里的 OOD 方向（F71 承前）；多集结构=官方给定的适应窗口（F60① reset 边界）。§2.23：λ=0.8 时 3~5 集边际化价值 12~17pt——比任何单点模型改进都大。
- **与现有方案差异**：Intervention-Robust VLA（2611.28289）只做训练侧多样示范；检索适应（2610.05492）在模型内；本项把「协议结构」同时用作训练配方（IP-U-03 增广）与推理路由（新颖度三档），并用 L1 记忆做合法边际化通道（服务级、reset() 承认）。
- **技术可行性**：高（路由=距离融合+阈值；边际化=记忆既有能力）；核心不确定=人为干扰轴 λ≈0（非平稳，诚实边界，E36 分轴报告）。
- **所需资源**：Faiss 索引（承前 L1）、embedding 模型（底座自带）、孪生 E36；无新算力。
- **落地步骤**：①n_t 三信号融合与校准；②三档行为映射（保守/正常/激进）；③m_k 记分牌（诊断 L1 健康度）；④E36 逐轴拟合 λ 与阈值扫描。
- **风险**：R-U-45（评测器过拟合，Best-of-N 警示 F76③）——MDL 准入+跨轴留出对冲。

### IP-U-03 ★ 失败挖掘 + 五轴协议对齐增广数据引擎（升格 P0）

- **v9 变化**：原「失败挖掘+语言改写」扩展为五轴定向增广（§2.24 配方与预算）；语言改写并入轴4；失败签名（L1/IP-U-23 产生）仍是核心私有数据来源；增广与 ID 数据按 λ_mix 交错回放（衔接 IP-U-21 CLS 巩固）；判停：ID 跌幅 >2pt 回退该轴。

### 其余项 v9 修订摘要

- **IP-U-05**：首日清单加 r_tol 探测（合法实验任务上做「故意偏置-成功曲线」，锁赛末低风险时段，与替换语义探测同批）。
- **IP-U-16**：收窄但升焦——图条件化入假设区（开放问题 29 保留），place 四子类 schema 为首批；谓词模板按子类（into：入口对齐+深度；stack：高度累积+水平残差；row：间距漂移）。
- **IP-U-22**：c_place 与 SRS 谓词统一校准（一套可靠性图，双用：否决门与自检门），避免两套阈值漂移。

## 5. 算法骨架（Policy_Step v9；★=本轮新增/改写）

```text
Algorithm: ★PlacementCloser_v9（place 阶段钩子；边缘核 ≤5ms 内与避障互斥）
Input: SSM_t, p_goal, L1_bucket, c_place_head, safe_gate
1.  on SRS.place_phase_detected():                       # IP-U-22 谓词触发
2.    μ̂_b ← L1.bucket(instruction_hash, place_subtype, obj_class)   # <1ms
3.    p* ← p_goal − μ̂_b;  w ← gripper_width_prior(obj)   # aim offset
4.    execute(trajectory → p*, release at (h_gate, v_gate), width w)
5.    sleep(T_check); b ← SSM.track(obj) − p_goal        # 释放后跟踪
6.    c ← c_place_head(crop(b), rel_emb)                 # ≤3ms（§2.25）
7.    if c < c_th and r_tol < ‖b‖ ≤ r_tol+r_nudge and safe_gate(b):
8.        nudge(b);  recheck once                        # 预算 1 次/集
9.    if c < c_hard: log failure_signature → L1 / IP-U-03 queue
10.   LogStep(b, c, nudge_used, μ̂_b_source)              # IP-U-05/08

Algorithm: ★OODRouter_v9（reset 时全量 + 每 chunk 增量；云算边用）
1.  on reset(): n_0 ← fuse(视觉NN距离, 语言emb距离, SSM马氏)
2.    mode ← n_0>n_hi ? CONSERVATIVE : (n_0>n_lo ? NORMAL : AGGRESSIVE)
3.    CONSERVATIVE: 低速 + 纯先验 + 禁 nudge + 记忆只读不写首集
4.    NORMAL: 记忆先验 + PLC 全开（承前 IP-U-20 流程）
5.    AGGRESSIVE: L3 预演剧本 + 满速 + 允许探索性 retry
6.  每 chunk: m_k 记分牌更新（E36 拟合 λ；第 3 集无回升 ⇒ L1 诊断告警）

Algorithm: EdgeKernel_v9 / AsyncWorker_v9 / Consolidator_v8 / MemoryManager_v7
  承前 v8（避障阶梯/JointValidity/Resample/滚动计划/MDL 巩固），仅：
  ①梯1 CBF 与 PLC nudge 互斥调度（TTC > PLC > 路由更新，§2.25）；
  ②Consolidator 增广回放：D_replay ← mix(D_id, D_aug, λ_mix)（IP-U-21/03）。
# metadata 声明模板承前（T_a*、obs 最小键集、image_resize[240,320]）
```

## 6. 实验设计（E1~E34 承前；新增 E35~E37）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E35 放置偏置-补偿-救回消融 | IP-U-23/16 | 孪生注入系统偏置 μ_b∈{0,1,1.5,2}cm × σ_b∈{2,3,5}cm × place 子类 {onto, into, stack, row}（StoreCups/StackBowls/ColorArrangement 代表任务）；对比 {无补偿, μ̂_b 补偿, 补偿+nudge(η 扫描)}；r_tol∈{1,2,3}cm 敏感性 | 放置成功率、nudge 触发/成功率、c_place 假阳/假阴率、步分损耗 | 补偿+nudge 在 μ_b=1.5cm 档 ≥+10pt；c_place 假阳 <3%；步分损耗 <2% |
| E36 OOD 边际化曲线 | IP-U-24/20 | 孪生逐轴注入五轴偏移 × 集序 1..5 × 记忆 on/off；真机首日以实际集序复核前 2 点 | m_k 曲线、逐轴 λ、路由阈值 n_hi/n_lo 下成功率 | λ 可拟合并跨任务稳定（除干扰轴）；n=5 时边际化收益 ≥8pt；首集无负迁移 |
| E37 协议对齐增广训练 | IP-U-03/21 | 官方 32000 ID vs +逐轴增广（α=1, λ_mix=1:1）；骨干 WLA-Base+官方微调配方；留出按轴分层 | 各轴 OOD 成功率、ID 成功率、轴性价比排序 | 任一轴 OOD ≥+3pt 且 ID 跌幅 <2pt；否则该轴回退 |

## 7. 风险表 v9（R-U-01~42 承前；新增 R-U-43~45）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-43 | **容差未知与判别器误判**：r_tol 只能反推；c_place 假阳 ⇒ 误 nudge/误 retry 烧步分，假阴 ⇒ 漏救 | 中高 | E35 三档 r_tol 敏感性 + 假阳 <3% 门；nudge 预算 1 次/集 + 安全门硬约束；c_place 与 SRS 统一校准 |
| R-U-44 | **增广-ID 冲突**：五轴增广过强损伤 ID 性能（32000 episodes 的原始分布被稀释） | 中 | λ_mix 交错（CLS 承前）+ E37 逐轴消融 + 判停（ID 跌 >2pt 回退该轴）；轴优先级 1>2>3>5>4 |
| R-U-45 | **评测器过拟合（reward hacking）**：记忆/增广把评测协议特有的偶然（固定干扰脚本、固定物体实例）当规律，换分布即崩（F76③ 警示） | 中 | MDL 准入承前（R-U-39 三闸）+ 跨轴/跨任务留出 + 路由保守档首集只读 + L3 预演剧本仅存「可解释 schema」不存黑盒轨迹 |

## 8. 开放问题（承前 1~30；新增 31~33 按 ROI 排序）

31. **放置容差 r_tol 与步分敏感度**：官方对 place 收尾的位姿容差（±cm 量级？按子类不同？）与步分对精度的敏感曲线——手册 + E35 反向扫描 + 首日 r_tol 探测（锁赛末）。
32. **官方数据集衍生增广的合规性**：F57 只证模型 apache-2.0；UniBot-V1 数据集 license/条款是否允许离线增广与再训练——HF 数据卡片 + 手册（与开放问题 24 合并核查）。
33. **榜单开放时间与头部方案**：UI 已 Live（F72）但数据未上；开放后头部方案的平均成功率分布将直接校准 IP-U-08 后验与押注ROI——持续监控（每周）。

## 9. 信息来源汇总（检索日 2026-11-30；★=本轮新增）

- 官网复查：https://unibot.unitree.com/challenges.html（32/32000/169h、placement 副标题、飞书手册链接）· leaderboard.html（★ Ranking·Live UI + Coming Soon 数据）· runs.html（HTTP 567）
- ★ HF collections API（owner=unitreerobotics）：13 集合清单（+R1_Dex1 / G1_Table-top / WBT_SMPL）；UniBot-V1 Challenge Dataset 详情（32 任务全名单、每任务 ≈1000 episodes、4 相机 640×480 AV1、lastModified 2026-10-14、下载 2-3k/任务）
- GitHub API：unibot_submission 最新 commit edd0a1c9（2026-08-21 v2，frame-skipping stacking 语义）；unifolm-wla 承前（2026-09-29）
- ★ arXiv API（2026-11-30）：2611.34914 Cairn（轨迹先验驾驶冻结 VLA）；2611.25243 Verify2Act；2610.04933 DiVeR；2611.20010 PlanDiv；2611.33398（Best-of-N steering reward hacking）；2610.05492（检索何时有效）；2611.28289 Intervention-Robust VLA；2610.12684（非抓取多物体放置）；2611.31535 Hi3R-VLA
- 飞书手册：中英 docx 均 302 → accounts.feishu.cn 登录墙（承 F55/F73）
- 承前：F1~F70（官网四页、tasks_v2、WLA config、unibot_submission README、arXiv 记忆/避障/跨具身/神经符号簇）

**本轮一句话押注**：押 **IP-U-23（放置闭环 PLC：偏置补偿 + drop-and-nudge 自检）× IP-U-24（五轴协议对齐增广 + OOD→IID 边际化）**——place-dominant 任务占 32 项的一半且结果可从四相机自检（文献里「无力觉精细放置闭环」先例为零），五轴方向与多集结构是官方印在规则里的免费结构信息（增广配方 + λ≈0.8 时 12~17pt 的边际化价值）——两头都在规则与数据里写着，先做先得。
<!-- ARTIFACT:END -->
