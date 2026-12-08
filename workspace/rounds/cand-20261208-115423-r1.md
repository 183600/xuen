# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V1 参赛创新研究（r6 · 第 6 轮）

**本轮灵感词**：通用机器人平台 / 跨任务泛化 / 产学研合作
**一句话结论**：三个灵感词的字面版全部落不进计分面（跨本体无数据、签约合作不改变任何评分输入、换大基座被 N 端口显存与延迟预算卡死），但降维后指向同一条主线——**把"通用"从口号变成结构**：32 个任务先聚成 **3+1 任务族**（13 放置收纳 / 10 排列挑选 / 9 插接机构，Kinetic Blocks 任务分类佐证），在 PRC-VLA v2 上叠加五个跨任务模块——**SKL 共享技能词表**（HTP 节点类型化，subgoal 从自由文本收成 ~16 技能槽）、**MTR 多任务训练配方**（SuGA 的"噪声级梯度冲突"直接映射到粗放族 vs 细插族）、**RAM-CX 跨任务检索**（未见物品借相似技能的跨族近邻）、**TFE 任务族专家**（动作专家 FFN 内稀疏 MoE，路由隐式、合规）、**XPD 外部预训练**（"产学研"降维成借力开源数据与 MR0 三阶段配方）+ **WBX 全身通道**（`action.pivot` 7D = 底盘速度+高度，评测端真实可动——v2 完全没用上的平台能力）。
**与上一轮的关系**：v2 的 S3P/PES/HTP/LWA/RAM/LAG/OCP 全部保留；本轮不换骨架，把"跨任务"这个 v2 只做了隐式假设的维度展开成显式结构与训练配方，并新增事实 F14–F25。

## 0. 本轮先做减法：三个灵感词的"字面版"为什么被剪

| 灵感词字面版 | 判定 | 依据（检索 2026-12-08） |
|---|---|---|
| 跨本体通用模型（12 本体联合训练、跨机器人零样本迁移，MR0/ReEmbody 式） | **剪** | 评测端 obs/action 目录只有 G1+Dex1 平行夹爪一套本体（README §2–§3，本轮全文复读）；数据集 32 个仓库全部是 G1 本体（[HF collection](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset)）；跨本体收益无法落进本赛接口。 |
| 产学研合作字面版（签协议/联合实验室/共办评测） | **剪（非计分项）** | 成绩只由"单模型 × N 台评测机 × 标准化接口"产生（README §5–§6）；合作不改变任何评分输入。降维成"借力"：开源数据、开源配方、开源工具（§2.3）。 |
| 换更大基座（7B+ 级 VLA） | **降级** | 部署硬约束：N 个端口要么各挂一份模型副本、要么共享后端自担并发与状态隔离（README §5）；叠加 §6 逐步延迟+动作统计可能公示——**参数量在计分面内是负资产**。增益必须来自结构化条件化与数据配方。 |
| 在线适配/测试时微调/跨 episode 学习 | **剪（规则）** | 跨 episode 持久记忆与在线学习默认禁止（r4 FAQ 记录，F 事实边界不变）；RAM-CX 检索库必须是训练期建好的静态资产。 |

**结论**：沿用 r4"三问"过滤器（① 只依赖 obs 与 `get_action`？② 固定 chunk、30Hz 串行下能工作？③ 180s/10 trials 内可验证？）。三个灵感词都被"降维后落在某一层"吸收：平台→全身通道+技能生态，泛化→显式任务族结构，合作→数据与配方的借力。

## 1. 事实更新（检索日 2026-12-08，GitHub API 限流处改用页面/raw 直读）

| # | 更新 | 来源 |
|---|---|---|
| F14 | 榜单页与运行记录页直连仍显示"Coming Soon"（页面结构含"按平均成功率与步骤分综合排序、可按用户/模型/任务筛选"的字样，但无数据行）。 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html) |
| F15 | 接口 README 全文复读，与 r5 记录一致（§6 延迟/动作统计公示条款原文未变）；**新提取的关键细节**：观测含 `observation.state.lower_body`[15]（双腿+腰 yaw/roll/pitch），动作含 `action.pivot`[7]（Lower-body / pivot target）——**评测端可下发底盘速度与高度**；`control_space` joint/ee 互斥、双臂键二选一；gripper 1 通道。 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读 2026-12-08） |
| F16 | 数据规模精确值：**33,276 episodes / 169 小时 / 18,282,246 帧@30fps / 约 811 GB / 32 仓库（均 ~25 GB）**；rectified 头部立体对 + 双腕相机；Dex1 平行夹爪（5.5–0.0，开→闭）；第三方对 32 仓库 meta 汇总。32 个数据集 lastModified 均为 2026-10-14，无新增。 | [Kinetic Blocks 索引页](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)、[HF collection API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset) |
| F17 | 官方启动报道（2026-07-10）：赛事基于 G1，"**DAPTO 2**"挑战任务集，32 项真实桌面任务（抓取/放置/双手协调），**32,000 演示样本、累计 169 小时**，评分维度=五类泛化场景（位置变化/干扰物存在/桌面背景差异/未见物品/人为干扰），按**平均成功率+平均步骤分**计分。 | [凤凰网/腾讯新闻](https://news.qq.com/rain/a/20260710A09S2Q00)（2026-07-10） |
| F18 | 基线 unifolm-vla 最后提交仍为 2026-01-29（GitHub commits 页直读），无官方更新。 | [commits 页](https://github.com/unitreerobotics/unifolm-vla/commits/main) |
| F19 | 外部证据一：**SmolVLA-MoE**（[arXiv 2610.30732](https://arxiv.org/abs/2610.30732)，2026-10-22）——在 VLA 动作专家的 FFN 层引入稀疏 MoE + token 级路由，多任务能力提升且计算预算受限下有效。直接支撑 TFE（任务族专家）的架构选型与合规性（路由在模型内部，无显式任务切换）。 | arXiv 2610.30732 |
| F20 | 外部证据二：**SuGA**（[arXiv 2612.06289](https://arxiv.org/abs/2612.06289)，2026-12-03）——多任务后训练的梯度冲突分析：①迁移收益在动作去噪**不同噪声级上会翻转符号**（高噪声级互利的任务在低噪声级（精细控制）互相干扰）；②冲突是**模块局部**的（视觉/语言/动作模块各自不同，大模块梯度掩盖局部冲突）。直接支撑 MTR 配方。 | arXiv 2612.06289 |
| F21 | 外部证据三：**MARS**（[arXiv 2611.19324](https://arxiv.org/abs/2611.19324)，2026-11-14）——冻结通才 VLA + 动态路由 RL 原子技能，专攻抓取/对准/插入等关键阶段。支撑 SKL（技能类型化）与"通才+技能路由"混合形态。 | arXiv 2611.19324 |
| F22 | 外部证据四：**CoSTA**（[arXiv 2612.10306](https://arxiv.org/abs/2612.10306)，2026-12-07）——多任务多场景组合泛化：**任务知识与场景知识应当分离参数化**，才能泛化到未见组合。支撑 S3P（场景轴）与 SKL（任务轴）的解耦设计。 | arXiv 2612.10306 |
| F23 | 外部证据五：**Meituan-Robotics-0 / MR0**（[arXiv 2611.08577](https://arxiv.org/abs/2611.08577)，2026-11-05）——工业界桌面操作 VLA 基座：1.47 亿视觉语言样本 + 15,060 小时真机轨迹（12 本体），三阶段配方（离散动作 token 预训练 → flow-matching 中训练 → 真机后训练），Rollback+CFG-DAgger 数据引擎。"产"方路线图可直接借力；**未见公开权重发布**（DDG 检索 2026-12-08 无果），只能借配方不能借权重。 | arXiv 2611.08577 |
| F24 | 外部证据六（簇）：**Robustness as a Transferable Skill**（[2611.18702](https://arxiv.org/abs/2611.18702)，2026-11-06，鲁棒性可跨任务迁移——支撑 S3P 共享）；**SPARE**（[2611.39458](https://arxiv.org/abs/2611.39458)，2026-11-29，阶段锚定原语吸收）；**Beyond Expert Replay**（[2611.31903](https://arxiv.org/abs/2611.31903)，2026-11-24，跨指令锚定持续学习）；**Inline Memory Meets Reusable Skills**（[2609.39794](https://arxiv.org/abs/2609.39794)，2026-09-30，记忆×可复用技能）；**HuGEM**（[2612.05026](https://arxiv.org/abs/2612.05026)，2026-12-03，人形操作数据集+成对目标级/执行级指令——XPD 外部数据候选）。 | arXiv（摘要直读 2026-12-08） |

**事实边界不变**：总榜未开、逐任务步骤分权重未拿到、N/标定/GPU 未公布、跨 episode 持久记忆默认禁止。

## 2. 三个灵感词的接口化转译

### 2.1 「通用机器人平台」→ 两层降维：全身通道 WBX + 技能生态 SKL

"平台"字面是"多机器人"，但真正的平台语义有两层可用：

1. **本体层（WBX）**：G1 不只是双臂——评测接口里 `action.pivot`[7]（含 vx/vy/angle_z/height）与 `observation.state.lower_body`[15]（含腰关节）真实存在，数据集动作流里 pivot = vx,vy,angle_z,…,height、另有 base_command/waist_action_joint 等通道（F15/F16）。放置收纳族 13 个任务（挂杯/书架收纳/放相框）大概率含**高位放置需要腰部/高度参与**。v2 全程没碰这条通道——这是"平台"送上门的免费自由度。安全钳位 + 演示统计先验即可，不需要新数据。
2. **生态层（SKL）**：平台之"通用"的兑现处不在本体而在**技能生态**——32 个任务复用同一套技能原语（接近/抓取/搬运/对准/插入/放置…）。把 HTP 的每任务自由文本 subgoal 收编成**共享技能词表**，任务知识（族）与技能知识（原语）分离参数化（CoSTA，F22）。这是"跨任务泛化"的结构基础，见 2.2。

平台无关工程纪律（配置驱动的 obs/action 映射、控制空间适配器）并入 LAG 既有工作，不单列。

### 2.2 「跨任务泛化」→ 本轮主轴：任务族结构 + 训练配方 + 跨任务检索

通才赛道本来就要求单模型全任务，泛化的增量不在"更通用"的口号，而在三件具体的事：

1. **显式任务族结构**：32 个任务按名称与操作语义聚成 **3+1 族**——放置收纳 13（HangCup/StoreCups/StoreEarphones/StorePaddle/ToolboxStorage/OrganizeBookshelf/OrganizePencilCase/OrganizeStationery/OrganizeTools/PlacePhotoFrame/PackDoll/PackBag/PackPhone）、排列挑选 10（ArrangePlates/ArrangeTestTubes/ColorArrangement/StackBowls/PaperCupStacking/SpellRobot/FruitSorting/FruitCollection/ConveyorSorting/PickOutBatteries）、插接机构 9（PlugCharger/PlugInEthernet/DisconnectEthernet/Unlock/SyringeWaterTransfer/ZipUp/RemovePinnedNote/PourOutMedicine/FoldTowel）——Kinetic Blocks 的任务分类（Pick & place / Tidying & put-away / Sorting & packing / Laundry & folding / Assembly / Electrical work，F16）独立佐证了这个粒度。族是"先验"，最终以演示统计（物体尺寸/抓取类型/DAG 形状）校准。
2. **多任务训练配方（MTR）**：SuGA（F20）的核心发现与本赛任务族精确对上——"粗运动在高噪声级互利、精细控制在低噪声级互扰"＝放置收纳/排列族与插接机构族的关系。配方：族平衡采样＋按难度过采样难任务＋噪声条件化的族间损失权重＋动作专家模块级冲突监控。训练期成本，推理零成本。
3. **跨任务检索（RAM-CX）**：v2 的 RAM 按任务索引；升级为全任务单一索引＋技能/相位过滤＋族内优先门控——未见物品 trial 检索不到同任务近邻时，跨族"相似技能+相似物体"的近邻仍能提供行为先验（RAGu F11 + Reusable Skills F24）。

架构层的任务族专家（TFE，稀疏 MoE）作为 P1 选项，排在 MTR/SKL 验证之后。

### 2.3 「产学研合作」→ 借力清单 XPD + 开源配方

签约合作不进计分面，但"产/学"两边各有一条可借的力：

1. **学（数据/论文）**：XPD——外部操作语料（AgiBot World/RoboMind/DROID/OXE 子集、HuGEM 人形成对指令数据 F24）做阶段-0 预训练，然后 UniBot 33,276 episodes 做阶段-3 后训练；参照 MR0 三阶段配方（F23）。门控：仅当 UniBot-only 训练在留出集上平台化时启用。
2. **产（工具/配方）**：MR0 的 Rollback+CFG-DAgger、SmolVLA-MoE 的负载均衡路由、LeRobot v3 数据栈——全部开源可用。自研演示的"人工修正片段"将来也可按 Rollback 方式回灌。

**继续不做**：跨本体训练、签约合作、更大基座、在线学习、跨 episode 记忆、物理仿真、事件相机硬件、LLM 在线规划（理由同 r5 §0 + 本轮 §0）。

## 3. 创新点清单 v6（在 r5 基础上增删改，每项含动机/差异/可行性/资源/步骤/风险）

| ID | 创新点 | 动机（瓶颈） | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 优先级 |
|---|---|---|---|---|---|---|---|---|
| **SKL**（HTP 升级） | 共享技能词表：~16 技能原语，DAG 节点=(族,技能,物体槽)，subgoal=技能槽 token，技能分类头跨任务共享 | 通才赛道平均成功率被 32 任务独立性拖累；任务知识与场景知识需分离（F22） | r5 HTP 的 subgoal 是每任务自由文本（32 套词表，易漂移）；SKL 收成共享词表，技能头一次训练全任务复用，DAG 变成"族级图+任务实例化" | 高 | 词表设计+演示统计聚类 1 人×1 周；与 HTP 注入合并重训 8 卡×3–5 天 | ① 演示统计聚类校准任务族 ② 词表定义 ③ 节点类型化 ④ 技能头+subgoal 重训 ⑤ 跨任务消融 | 聚类边界任务（FoldTowel 兼具 F3 特征）归错族→词表设计留"通用技能"并允许跨族边 | **P0** |
| **MTR**（新增） | 多任务训练配方：族平衡采样+难度过采样+噪声条件化族间权重+模块级冲突监控 | SuGA：精细控制任务（插接族）在低噪声级被粗任务梯度干扰（F20）；平均成功率分母是 32 任务 | 现有训练是均匀混合；MTR 是首个把"噪声级梯度冲突"引入本赛配方的设计，纯训练期改动 | 高 | 零新数据；重训 8 卡×3–5 天；冲突监控脚本 1 人×3 天 | ① 族/难度采样权重 ② 噪声级损失权重曲线 ③ 动作专家梯度冲突监控 ④ 课程（粗族→细族+回放） ⑤ 消融 | 权重过拟合留出集→每档权重固定网格+单任务 debug 验证 | **P0** |
| **RAM-CX**（RAM 升级） | 跨任务检索：全任务单一索引+技能/相位过滤+族内优先门控+指令锚定 | 未见物品 trial 同任务无近邻；低数据任务受益于相似技能任务的近邻（F11/F24） | v2 RAM 按任务隔离；RAM-CX 全局索引，族内优先、跨族置信折扣，防任务混淆 | 中高 | FAISS 跨任务重建 1–2 卡×1 天；门控 1 人×3 天 | ① 全局索引（键=特征+族+技能+相位） ② 族过滤门控 ③ 未见物品留出评测 | 跨族污染（检索回错误任务行为）→ 族折扣+相位过滤+距离门不变 | P1 |
| **TFE**（新增） | 任务族专家：动作专家 FFN 稀疏 MoE（8 选 2，token 级路由+负载均衡） | 单一稠密动作专家承载 32 任务互相牵制（F19 SmolVLA-MoE） | MoE 路由在模型内部隐式发生（无显式任务 ID 切换），合规于"单模型"条款；关闭路由=稠密回退 v2 | 中 | 动作专家改造+重训 8 卡×5–7 天；1 人×1.5 周 | ① FFN 复制为 8 专家 ② token 级路由+负载均衡损失 ③ MTR 权重叠加 ④ 密集/稀疏消融 | 路由塌缩到单专家→负载均衡+专家 dropout；延迟+~10%→预算内复核 | P1 |
| **XPD**（新增） | 外部预训练：阶段-0 外部操作语料 → UniBot 后训练，MR0 三阶段配方 | 33k episodes 对 32 任务偏少，语言/视觉先验可借外部语料（F23/F24） | "产学研"的功能等价物：借学界数据+工业配方；只在 UniBot-only 平台化后启用 | 中 | 外部数据清洗映射 2 人×1 周；预训练 200–500 GPU 时（门控后） | ① 选集（桌面操作优先，映射到 G1+Dex1 空间） ② 阶段-0 预训练 ③ UniBot 后训练 ④ 留出对比 | 本体/相机差距大→只借 VLM/视觉编码器先验或弃用；许可证核查 | P1 |
| **WBX**（新增） | 全身通道：pivot 7D（底盘速度+高度）训练利用+安全钳位+下位肢观测接入 | 放置收纳族高位任务需要腰部/高度；v2 完全没用（F15） | v2 只输出臂+夹爪；WBX 补上平台送的自由度，零新数据 | 高 | pivot 统计+钳位 1 人×2 天 | ① 演示 pivot 通道统计（多少任务真在动） ② 训练含 pivot 输出 ③ 速度/高度钳位 ④ 消融（开/关 pivot） | 演示中 pivot 几乎不动→该通道退化为先验输出，无害但无益；底盘误动有风险→钳位+幅度先验 | P2 |
| S3P（保留） | 场景扰动引擎 | 同 r5 | 新证据 F24（鲁棒性跨任务迁移）：S3P 语法按族共享训练更省 | 同 r5 | 同 r5 | 同 r5；语法按族绑定 | 同 r5 | **P0** |
| PES（保留） | 伪事件流 | 同 r5 | — | 同 r5 | 同 r5 | 同 r5 | 同 r5 | **P0** |
| HTP（保留，被 SKL 吸收节点定义） | 分层任务图 | 同 r5 | 节点由 SKL 类型化 | 同 r5 | 并入 SKL | 同 r5 | 同 r5 | **P0** |
| LWA（保留） | 潜变量前向模型仲裁 | 同 r5 | — | 同 r5 | 同 r5 | 同 r5 | 同 r5 | P1 |
| LAG（保留） | 延迟感知部署+平台无关配置纪律 | 同 r5+F15（N 端口） | 吸收"平台"词的工程纪律半边 | 高 | 同 r5 | 同 r5；+配置驱动适配器 | 同 r5 | **P0** |
| OCP（保留） | 对象中心感知+语言重述 | 同 r5 | — | 同 r5 | 同 r5 | 同 r5 | 同 r5 | P1 |

**剪除记录**：跨本体训练、签约合作、更大基座、在线适配（本轮 §0）；无 v5 项被删，SKL/HTP 合并、RAM→RAM-CX 为升级。

## 4. 交叉合成：PRC-VLA v3 一页图

```text
数据层  S3P（场景轴，按族绑定语法） × XPD（任务轴，外部语料阶段-0）
            │ 训练分布：族平衡 + 难度过采样 + 噪声条件化权重【MTR】
感知层  PES（伪事件） + OCP（对象中心） + lower_body[15]（腰/腿状态）【WBX】
            │ 观测增强
决策层  HTP-SKL：任务族 × 共享技能词表的 DAG（推进/跳步/重复/中止/重入）
            │ subgoal = 技能|物体槽 token；族级图 + 任务实例化
架构层  TFE（可选）：动作专家稀疏 MoE，token 级隐式路由（关闭=稠密 v2）
            │
仲裁层  LWA（试滚） ←→ RAM-CX（跨任务检索，族内优先门控）
            │
执行层  v1/v2 不变 + WBX：臂/夹爪 + pivot 钳位 → 30Hz 串行 → 180s 预算
部署层  LAG：N 端口隔离/共享后端、延迟与动作统计监控（README §5–§6）
```

一句串联：**族是结构，技能是词汇，配方是规则，检索是记忆，平台是自由度——五件事合起来才把"通用"两个字从赛道名称变成模型内部的组织方式。**

## 5. 一句话押注

**本轮最值得押注的是 SKL+MTR 组合——用 3+1 任务族和 ~16 技能词表把 32 个任务的"平均成功率"从一个分数变成三个可分别优化的分数，再用噪声条件化训练配方保住插接族的精细控制不被粗放族淹没：两者都是训练期改动、推理零延迟成本、有 SuGA/SmolVLA-MoE/CoSTA 三篇 2026 年 10–12 月论文直接背书，且是 HTP/PES 一切下游模块的地基。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PRC-VLA v3 产物：任务族 × 技能词表 × 训练配方（r6）

## 0. 版本定位与一句话

**PRC-VLA v3 = v2（S3P/PES/HTP/LWA/RAM/LAG/OCP）+ 跨任务维度的显式化**：决策层节点由 **SKL** 类型化（共享技能词表），训练分布由 **MTR** 配方治理（族平衡+噪声条件化），检索升级为 **RAM-CX**（跨任务），架构可选 **TFE**（动作专家稀疏 MoE），数据可选 **XPD**（外部预训练），执行层补上 **WBX**（pivot 全身通道）。v2 的相位条件化、扰动引擎、伪事件、延迟部署全部保留。

一句话：**32 个任务在 v3 里不再是 32 个独立问题，而是 3 个族 × 1 套技能词表 × 1 套训练配方——结构与配方代替参数量去赢"平均成功率"。**

## 1. 事实依据（复核日 2026-12-08）

| 事实 | 对 v3 的影响 | 来源 |
|---|---|---|
| 接口 README 全文复读：obs 含 `lower_body`[15]（双腿+腰），action 含 `action.pivot`[7]（Lower-body/pivot target）；joint/ee 互斥；N 端口（8765…）两种部署形态；§6 延迟/动作统计公示条款原文未变 | WBX 有真实接口落点；模型规模受 N 副本显存与延迟约束 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读 2026-12-08） |
| 数据集动作流含 pivot=vx,vy,angle_z,…,height、base_command[4]、waist_action_joint[3]；Dex1 夹爪 5.5–0.0（开→闭）；rectified 头部立体对+双腕相机；30fps | pivot 语义可从数据统计直接标定 | [G1_Dex1_HangCup README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)、[Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge) |
| 数据规模：33,276 episodes / 169h / 18.28M 帧 / ~811GB；32 仓库 lastModified 2026-10-14；官方公告 32,000 样本、DAPTO 2 任务集、五类泛化轴、平均成功率+步骤分 | 每任务均值 ~1,040 episodes——跨任务共享结构（SKL/MTR）的必要性成立 | [Kinetic Blocks](https://kineticblocks.com/open-data/unitree-unibot-v1-challenge)、[凤凰网/腾讯](https://news.qq.com/rain/a/20260710A09S2Q00)、[HF API](https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset) |
| 榜单/Runs 仍 Coming Soon；unifolm-vla 最后提交 2026-01-29 | 无新官方信号；按 r5 路线推进 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[commits](https://github.com/unitreerobotics/unifolm-vla/commits/main) |
| SmolVLA-MoE（2610.30732）：动作专家 FFN 稀疏 MoE+token 级路由有效 | TFE 架构选型+合规性 | arXiv 2610.30732（2026-10-22） |
| SuGA（2612.06289）：迁移收益在去噪噪声级间翻转符号；冲突模块局部 | MTR 配方核心依据 | arXiv 2612.06289（2026-12-03） |
| MARS（2611.19324）：冻结通才+原子技能路由（抓取/对准/插入） | SKL+HTP 混合形态佐证 | arXiv 2611.19324（2026-11-14） |
| CoSTA（2612.10306）：任务知识与场景知识分离参数化 | S3P（场景轴）×SKL（任务轴）解耦 | arXiv 2612.10306（2026-12-07） |
| MR0（2611.08577）：15,060h/12 本体三阶段配方；Rollback+CFG-DAgger；未见公开权重 | XPD 配方模板（只借配方） | arXiv 2611.08577（2026-11-05）；DDG 权重检索 2026-12-08 无果 |
| 鲁棒性跨任务迁移（2611.18702）；SPARE 原语吸收（2611.39458）；跨指令锚定（2611.31903）；记忆×可复用技能（2609.39794）；HuGEM 人形成对指令数据（2612.05026） | S3P 按族共享、SKL、RAM-CX、XPD 选集 | arXiv 摘要直读 2026-12-08 |

## 2. 任务族聚类与技能词表（SKL 离线部分）

### 2.1 32 → 3+1 任务族（名称先验，最终以演示统计校准）

| 族 | 任务（n） | 操作语义 | 关键技能 | 难点 |
|---|---|---|---|---|
| **F1 放置收纳** | HangCup, StoreCups, StoreEarphones, StorePaddle, ToolboxStorage, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, PlacePhotoFrame, PackDoll, PackBag, PackPhone（13） | 抓 X → 放入/挂上/摆到 Y | approach, grasp, transport, place_in/on, hang, release | 高位放置（书架/挂钩）→ 需 WBX；容器开口小 |
| **F2 排列挑选** | ArrangePlates, ArrangeTestTubes, ColorArrangement, StackBowls, PaperCupStacking, SpellRobot, FruitSorting, FruitCollection, ConveyorSorting, PickOutBatteries（10） | 多物体有序排列/堆叠/分拣/挑拣 | approach, grasp, transport, align, stack, place_on, sequence | 精确位姿（对齐/堆叠）；多物体记忆（序列） |
| **F3 插接机构** | PlugCharger, PlugInEthernet, DisconnectEthernet, Unlock, SyringeWaterTransfer, ZipUp, RemovePinnedNote, PourOutMedicine, FoldTowel（9） | 插入/拔出/解锁/倒液/拉链/折叠 | approach, grasp, align, insert, twist, pull, pour, press | **接触丰富精细控制**——SuGA 的低噪声级冲突重灾区；FoldTowel 为软物边界任务 |
| （跨族） | — | 双手协调任务散布各族 | handover, bimanual_hold | 族标签不改变双手处理方式（v2 已有） |

校准脚本（离线，1 天）：对 32 数据集各抽 50 episodes，统计物体包围盒、抓取类型（顶抓/侧捏）、episode 时长、相位 DAG 形状相似度（图编辑距离）→ 层次聚类；与名称先验不一致的任务（预计 1–3 个，如 FoldTowel）人工裁决。**族的用途只有两个：采样权重与检索过滤——错了也只是次优权重，不会像硬路由那样毁掉任务。**

### 2.2 共享技能词表（16 项）

| # | 技能 | 定义 | 主要族 | 在线检测信号（HTP 退出条件用） |
|---|---|---|---|---|
| 1 | approach | EE 从自由空间接近物体 | 全部 | EE-物体像素距离 < 阈（OCP） |
| 2 | grasp | 闭合夹爪抓取 | 全部 | PES 接触峰 + 夹爪命令 5.5→<1 |
| 3 | regrasp | 松开重抓 | F1/F2 | 夹爪重开事件 |
| 4 | transport | 载物平移 | 全部 | EE 位移朝目标分量单调 |
| 5 | handover | 双手交接 | 跨族 | 双夹爪状态交替 |
| 6 | align | 位姿对准（插入/堆叠前） | F2/F3 | EE 姿态误差 < 阈 |
| 7 | insert | 插入/插接 | F3 | 力觉代理：腕部帧差持续小振荡+深度推进 |
| 8 | twist | 旋转拧动 | F3 | EE rpy 单调旋转 |
| 9 | pull | 直线拔出/拉链 | F3 | EE 位移沿轴 |
| 10 | pour | 倾倒 | F3 | EE pitch 越过阈 + 目标容器变化 |
| 11 | press | 按压/卡扣 | F3/F1 | 深度回弹特征 |
| 12 | place_in | 放入容器/袋 | F1 | OCP 物体-容器包含关系 |
| 13 | place_on | 放到面上 | F1/F2 | 物体静止+支撑面接触 |
| 14 | hang | 挂上钩/架 | F1 | 释放瞬间物体静止于钩位 |
| 15 | stack | 堆叠 | F2 | 新接触对出现 |
| 16 | release | 松爪撤离 | 全部 | 夹爪命令→5.5 + EE 回退 |

**节点 schema（替代 v2 的自由文本 subgoal）**：`node = (family, skill_id, object_slot, preconditions, exit_conditions, duration_stats)`；subgoal token = `"<skill_id>|<object_slot>"`（如 `"insert|charger"`），语言前缀 = `"task: <instruction> ; step: <skill> <object>"`。技能分类头跨任务共享（一次训练 32 任务复用），相位→技能是一对一映射的特例。DAG 变成**族级模板图 + 任务实例化**（F1 的 13 个任务共享同一模板，只换 object_slot 与退出阈值）——这是"步骤分"在每个族内复用的杠杆。

## 3. MTR：多任务训练配方（P0，推理零成本）

### 3.1 采样权重

```python
def sample_weight(task):                  # 每 episode 采样权重
    w = 1.0 / family_size[task.family]    # 族平衡（F1=13, F2=10, F3=9）
    w *= 1.0 + beta * difficulty[task]    # 难度过采样：留出集步骤分越低 beta 越大
    return w                              # β∈[0.5, 1.0] 网格；difficulty 用基线单任务评测
```

### 3.2 噪声条件化的族间损失权重（SuGA 映射）

流匹配/扩散头按去噪噪声级 t 分桶。经验设置（网格搜索校准）：

| 噪声级 t | 高（粗运动包络） | 中 | 低（精细控制） |
|---|---|---|---|
| F1 权重 | 1.0 | 1.0 | 0.8 |
| F2 权重 | 1.0 | 1.0 | 1.0 |
| F3 权重 | 1.0 | 1.2 | **1.5**（保精细控制不被稀释） |

依据：SuGA 发现"高噪声级互利的任务对，在低噪声级互扰"——粗放族帮学包络、害精细控制；F3 在低噪声级加权对冲。**只调动作专家的损失权重，视觉/语言模块不动**（F20：冲突是模块局部的）。

### 3.3 课程与监控

- 课程：前 25% step 均匀混合 → 中期加难度权重 → 后 25% F3 低噪声级权重升至 1.5 并回放 F1/F2 20%（防遗忘，F24 跨指令锚定思想）。
- 监控：每 1k step 记录动作专家内各族梯度余弦（逐层，PCGrad 式投影只做告警不默认启用）；冲突率骤升 → 回退上一档权重。
- Go/No-Go（E13）：插接族留出成功率 ≥ 均匀混合 +3pp 且 F1/F2 不回退 >1pp。

## 4. RAM-CX：跨任务检索（RAM 升级，P1）

### 4.1 索引与查询

```python
# 建库（离线，1–2 卡×1 天）：33,276 episodes 全部入一个索引
# key = [DINOv3 特征(4 路池化) ‖ 技能 embedding ‖ 相位 one-hot]，value = 动作 chunk + (task, family, phase)
def retrieve_cx(x, node, instruction):
    cands = faiss.search(x.key, k=32)
    same_task = [c for c in cands if c.task == instruction.task]
    same_fam  = [c for c in cands if c.family == instruction.task.family and c.task != instruction.task]
    cross_fam = [c for c in cands if c.family != instruction.task.family]
    pool = same_task[:8] + same_fam[:8] + cross_fam[:4]      # 族内优先
    pool  = [c for c in pool if c.skill == node.skill_id]     # 技能过滤（TVH：指令锚定族）
    return rank_by_distance(pool)                             # v1 距离门不变
```

- **未见物品轴**：同任务检索命中的是"同指令+新物体"演示仍为第一优先；无命中时跨任务同技能近邻（如把 F1 的 place_in 经验借给未见容器）兜底。
- **任务混淆防线（TVH）**：检索库的 task 标签只用于过滤，episode 任务身份以 `observation.language` 指令锚定（指令→32 任务原型 embedding 最近邻，reset 时算一次）；族判断错误时退化为纯同技能过滤。
- 规则合规：检索库为训练期静态资产，无跨 episode 状态（r4 边界不变）。

## 5. TFE：动作专家稀疏 MoE（P1，MTR/SKL 验证后）

- 结构：动作专家每层 FFN 复制 8 份 → token 级 router（输入=该 token 特征）top-2 加权，负载均衡辅助损失（SmolVLA-MoE 配方，F19）。
- 初始化：8 专家 = 稠密 FFN 复制 + 微小扰动；路由器零初始化 → 起点等价稠密模型，训练自然分化。
- **合规性**：路由在模型前向内部隐式发生，无显式"任务→模型"切换，仍是单 checkpoint 单模型；部署前确认 FAQ 对"单模型"的措辞（TODO：与组委会核实一次）。
- 回退：路由熵超阈或延迟 +>10% → 冻结 router 为均匀平均（退化为稠密 v2）。
- Go/No-Go（E15）：平均成功率 ≥ 稠密 +2pp 或 步骤分 +3，且 p99 延迟增量 ≤10%。

## 6. XPD：外部预训练（P1，门控后启用）

| 阶段 | 数据 | 目标 | 冻结 |
|---|---|---|---|
| 阶段-0 预训练 | 桌面操作优先：AgiBot World / RoboMind / DROID / OXE 子集 + HuGEM（人形成对指令，F24），映射到统一 (视觉,语言,动作) token | 学"操作先验"（物体交互、语言-动作对齐） | 无 |
| 阶段-1 UniBot 后训练 | 33,276 episodes + S3P 扰动 + MTR 权重 | 任务适配 | VLM 骨干冻结前 50% 步 |
| 阶段-2 蒸馏/量化 | 自蒸馏 + FP8 | 部署延迟 | — |

- **映射约束**：外部动作空间 ≠ G1+Dex1（夹爪 5.5–0.0、pivot 7D）——只对齐视觉-语言-EE 位移层面的先验，末端控制层不迁移；许可证逐库核查（Apache/MIT 优先）。
- **MR0 配方借力点**（F23）：三阶段顺序、Rollback 式"人工修正片段"回灌（自采演示时的修正对）、CFG-DAgger。权重未公开，只借配方。
- 门控（E16）：先跑 UniBot-only 完整配方至平台化（连续 3 次评估 <1pp 提升）→ 才启动阶段-0；XPD 后留出集 +≥2pp 才并入主线。

## 7. WBX：全身通道（P2，零新数据）

```python
# metadata 不变（joint/ee 照旧）；get_action 返回里补 pivot 通道
def pivot_out(self, a_arm, x, node):
    v = self.pivot_head(x)                       # 小头：从特征回归 7D pivot
    v[:3] = np.clip(v[:3], -0.25, 0.25)          # 底盘速度钳位 (m/s, rad/s)
    v[6]  = np.clip(v[6],  *self.height_range)   # 高度范围 = 演示统计 [p01, p99]
    if not node.allow_locomotion:                # 非高位任务族锁零（保守）
        v[:] = self.pivot_prior[node.family]     # 演示先验（近零）
    return v
```

- 第一步是**统计**：对 32 数据集统计 pivot 通道实际活动度（多少任务真的在动底盘/高度）——预期 F1 高位任务（HangCup/OrganizeBookshelf/PlacePhotoFrame）显著活跃；若整体近零，则 pivot 退化为先验输出（无害）。
- `observation.state.lower_body`[15]（含腰 yaw/roll/pitch）接入特征：腰姿态是 EE 可达域的隐变量，对 F1 退出条件（挂上/放到）有判别力。
- 安全：底盘速度钳位 ±0.25 m/s；episode 内 pivot 累计位移超演示 p99 → 强制回零并告警（LAG 监控面板新增一行）。

## 8. 集成伪代码：get_action（v2 → v3 diff）

```python
class PRCPolicyV3(PRCPolicyV2):
    # v2 全部保留：PES 帧差、HTP 图决策、LWA 仲裁、LAG 部署
    def get_action(self, obs):
        x = self.preprocess(obs)                    # + lower_body[15] 并入特征【WBX】
        pes = self.pes(x)
        x.feat = concat(x.feat, pes.sig, x.lower_body_feat)

        if self.episode_start:                      # TVH：指令锚定任务/族（reset 后一次）
            self.task, self.family = self.anchor_task(obs["observation.language"])

        decision, node = self.htp_decide(x, pes, t_ratio=self.time_ratio())
        # node 已是 SKL 类型化节点：(family, skill_id, object_slot, pre, exit)
        if decision != "advance": return self.dispatch(decision, node, x)

        a_vla = self.model.predict(x, phase=node.skill_id,
                                   subgoal=f"{node.skill_id}|{node.object_slot}")
                                   # 动作专家内部为 TFE MoE（router 隐式；可冻结退化稠密）

        cands = [a_vla]
        if self.retrieval_enabled(node):
            pool = self.retrieve_cx(x, node, self.task)      # 【RAM-CX】跨任务+族过滤
            if pool: cands.append(self.ram_gate(x, pool))

        a = cands[0] if len(cands) == 1 else self.arbitrate(x, node, cands)  # LWA 门不变
        a = self.smooth_and_clip(a, x)
        return self.assemble(a, pivot=self.pivot_out(a, x, node))            # 【WBX】
```

**延迟预算复核（T_a=25，r5 基础上）**：新增项全部近零——SKL token 替换文本（0ms）、TVH 每 episode 一次（~5ms/episode）、RAM-CX 同量级 FAISS 查询（~10ms）、MoE 前向 +≤10%（预算内）、pivot 头（<1ms）。p99 目标维持 <300ms（LAG 门不变）。

## 9. 实验矩阵（v3 新增 E12–E17；E1–E11 同 r5）

| # | 实验 | 目的 | Go/No-Go 门 |
|---|---|---|---|
| E12a | 任务族校准 | 演示统计聚类 vs 名称先验 | 族内 DAG 形状相似度（图编辑距离）≥ 80%；边界任务人工裁决记录在案 |
| E12b | SKL 技能头 | 跨任务技能分类 | 留出任务上技能分类 ≥90%；subgoal 注入后单任务 debug 步骤分 +3 |
| E13 | MTR 配方 | 噪声条件化权重 vs 均匀混合 | F3 留出成功率 +≥3pp 且 F1/F2 回退 ≤1pp；梯度冲突监控曲线附档 |
| E14 | RAM-CX | 跨任务检索 vs 同任务检索 | 未见物品轴留出成功率 +≥3pp；同任务轴不回退；跨族污染率 <5% |
| E15 | TFE MoE | 稀疏 vs 稠密动作专家 | 平均成功率 +≥2pp 或步骤分 +3，且 p99 延迟增量 ≤10%；不过门冻结 router |
| E16 | XPD | 外部预训练增量 | UniBot-only 平台化后才启动；留出集 +≥2pp 才并入主线 |
| E17 | WBX | pivot 通道开/关 | F1 高位子集成功率 +≥2pp；全程无底盘越界事件（LAG 告警为 0） |

**消融顺序更新**：基线 → +MTR（先调配方，零推理成本）→ +SKL/HTP（节点类型化）→ +S3P → +PES → +RAM-CX → +LWA → +TFE（过门才开）→ +WBX → +LAG 调优。每步留 checkpoint，不过门即回退（r4 §9.3 不变）。

## 10. 风险与回退（v3 增量）

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| 任务族聚类错误 | 采样权重次优 | 族只用于权重与检索过滤，不做硬路由；E12a 校准 | 退回均匀混合 |
| MTR 权重过拟合留出集 | 上线退化 | 固定小网格 + 单任务 debug + 每日时段 A/B 取最佳完整轮次 | 均匀混合 |
| SKL 词表漏技能 | 节点无处安放 | 词表设计预留 `misc` 通用技能；DAG 未知转移兜底（r5） | 该节点退回自由文本 |
| RAM-CX 跨族污染 | 检索回错误任务行为 | 指令锚定（TVH）+ 技能过滤 + 族折扣 + 距离门 | 关跨族层，仅族内 |
| MoE 路由塌缩 | 多任务退化 | 负载均衡损失 + 专家 dropout + 路由熵监控 | 冻结 router=稠密 v2 |
| XPD 本体差距 | 负迁移 | 只借视觉-语言-EE 位移先验；阶段-0 后必须过 E16 门 | 弃用 XPD |
| pivot 误动 | 碰撞/失稳 | 钳位 + 非高位族锁零 + 累计位移告警 | 全局锁零 |
| "单模型"条款解读 | 合规风险 | MoE 为模型内部路由非外挂切换；赛前向组委会书面确认一次 | 关 TFE |

## 11. 资源与时间增量

| 项 | 估算 |
|---|---|
| MTR | 1 人 × 3 天（脚本）+ 8 卡 × 3–5 天（重训）；零新数据 |
| SKL | 1 人 × 1 周（聚类校准+词表+标签自动生成）；与 HTP 注入合并重训 8 卡 × 3–5 天 |
| RAM-CX | 1–2 卡 × 1 天建库 + 1 人 × 3 天门控 |
| TFE | 1 人 × 1.5 周 + 8 卡 × 5–7 天；排 MTR/SKL 之后 |
| XPD | 2 人 × 1 周选集映射 + 200–500 GPU 时（门控后才启动） |
| WBX | 1 人 × 2 天（统计+钳位+消融） |
| 与 r5 路线图合并 | S2 数据引擎 → S3P；S3 相位/恢复 → HTP-SKL+PES；S4 检索/延迟 → RAM-CX+LWA+LAG；MTR 并入 S2 训练配置；总周期 6–8 周不变 |

## 12. 来源（检索日 2026-12-08）

- 官网/榜单/Runs：https://unibot.unitree.com/ 、…/leaderboard.html 、…/runs.html（仍 Coming Soon）
- 提交接口 README 全文（§1–§6，obs/action 目录、N 端口、延迟与动作统计公示）：https://github.com/unitreerobotics/unibot_submission （raw 直读）
- 数据集合（32 仓库，lastModified 2026-10-14）：https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset
- 数据集结构示例（pivot/base_command/waist 通道、Dex1 夹爪约定）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- 数据规模第三方索引（33,276 episodes / 169h / 18.28M 帧 / ~811GB）：https://kineticblocks.com/open-data/unitree-unibot-v1-challenge
- 官方启动报道（DAPTO 2、32,000 样本、五类泛化轴、计分方式，2026-07-10）：https://news.qq.com/rain/a/20260710A09S2Q00
- 基线（最后提交 2026-01-29）：https://github.com/unitreerobotics/unifolm-vla/commits/main
- SmolVLA-MoE：https://arxiv.org/abs/2610.30732（2026-10-22）
- SuGA：https://arxiv.org/abs/2612.06289（2026-12-03）
- MARS：https://arxiv.org/abs/2611.19324（2026-11-14）
- CoSTA：https://arxiv.org/abs/2612.10306（2026-12-07）
- Meituan-Robotics-0：https://arxiv.org/abs/2611.08577（2026-11-05；权重公开性 DDG 检索 2026-12-08 无果）
- 鲁棒性跨任务迁移：https://arxiv.org/abs/2611.18702（2026-11-06）
- SPARE：https://arxiv.org/abs/2611.39458（2026-11-29）；Beyond Expert Replay：https://arxiv.org/abs/2611.31903（2026-11-24）；Inline Memory×Reusable Skills：https://arxiv.org/abs/2609.39794（2026-09-30）；HuGEM：https://arxiv.org/abs/2612.05026（2026-12-03）

## 13. 一句话押注

**v3 的胜负手是 SKL+MTR——把 32 任务重组为"3 族 × 16 技能 × 噪声条件化配方"：训练期一次改动、推理零延迟成本、直接决定平均成功率的分子分母结构，且是 HTP/PES/RAM-CX 全部下游模块的地基；若 E13 过门，这是性价比最高的确定性增量。**
<!-- ARTIFACT:END -->