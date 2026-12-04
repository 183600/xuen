<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B12（灵感循环 · 需求洞察 / 多语言支持 / 知识图谱）

**本轮随机灵感词**：需求洞察、多语言支持、知识图谱

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」（unibot.unitree.com，UniBot-V1，Unitree G1 + Dex1 夹爪，32 项真机桌面任务，五类泛化场景，平均成功率 + 步骤分双指标）理解；不是 Telegram 上的 UniBot 交易机器人。本轮为灵感循环新实例的第 1 轮，但研究状态跨实例连续，顺延编号 UB-B12；承接 UB-B11（DISC：DIP 扰动交互 × SC-CBF 语义安全 × CSE 持续扩展 × SSM 步骤账本 × IIC 接口协同）。本轮不新增执行器，而是给 B11 的符号层换一个统一底座——**UniBot 任务知识图谱**，并用「需求洞察」把优化目标从模糊的「做得好」改为官方评分元数据反推的「期望步骤分」。

**本轮定位与继承关系**：B11 留下三个未闭环缺口：①DIP 的 event→step 矩阵是手写的、不带权重、遇到变体组合就失效；②SSM 的步骤谓词阈值需要在真机标定，而官方其实已经公布了每任务 5 个示例 episode 的具体 ID；③B11 明确承认 wrapper 没有覆盖「未见物品」轴（原话：背景/未见物体主要靠 base/数据，不指望 wrapper）。三个灵感词正好补位：需求洞察→REQ（评分需求逆向工程 + 期望步骤分优先级）；多语言支持→LINGO（指令改写鲁棒 + 指令-场景接地——**实测发现语料是 1 任务 × 5 条英文改写，「多语言」的真身是改写鲁棒性，不是中英文**）；知识图谱→UniBot-KG（把 32 个 info.json、32 个 tasks.parquet、160 个示例 episode、扰动注解全部结构化成一张可查询图，DIP/SSM/SC-CBF/LINGO/UGT 全部从图上取数）。另立 UGT（未见/缺失物体的可供性继承）作为 wrapper 对「未见物品」轴的第一次正面回答。

**本轮实时核实（检索日期 2026-12-04；live 抓取，HTTP 状态诚实登记）**：

- **F-B1201（接口无变化 + 语言观测确认）**：README 仍为 v2（最新 commit `edd0a1c`，2026-08-21；仓库历史仅 2 个 commit，issues 数 0）。完整观测目录确认存在 `observation.language`：标量 str，「当前回合的任务自然语言指令」，回合内不变，须在 `obs_delta_indices` 中声明 `[0]` 才会下发；README 示例指令为英文（"move the block to the target position."）。§6 可信度条款不变（每步响应延迟、延迟变异性、动作统计规律可并入结果可信度评估并随成绩展示）。来源：raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（live 全文）+ GitHub API commits/issues（2026-12-04）。
- **F-B1202（榜单今日仍关闭）**：leaderboard.html 今日 live 显示「即将发布 Coming Soon」，页面文案确认双指标（按平均成功率与步骤分综合排序、可按用户/模型/任务筛选）；challenges 页 32 任务/32,000 episodes/169h 口径不变。官方榜单与真实头部方案依旧不可核实；「榜首 <30%」继续只作用户侧先验。来源：unibot.unitree.com/leaderboard.html、/challenges.html（live）。
- **F-B1203（32/32 数据集全量核实 + 指令改写发现，本轮最重要）**：HF collection 32 个 per-task 数据集全部可访问；逐个抓取 `meta/info.json`（32/32 成功），total_episodes 合计 **33,276**（每任务 969–1533）；逐个抓取 `meta/tasks.parquet`（32/32 成功）：**每个数据集恰 1 条任务，其 task 字段为 5 条语义等价的英文改写指令以 `@` 拼接**（如 HangCup："Hang the cup on the marked spot on the cup rack.@Hang the cup on the marked position of the cup rack.@…"；Unlock："Unlock the lock using the key.@Use the key to open the lock.@…"）。32 个任务全部只有英文指令，无中文。数据集 README 确认：head_stereo_left/right 为**已矫正立体对**（rectified），Dex1 夹爪开合区间 5.5→0.0（开→闭），Apache-2.0，LeRobot v3.0。来源：huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset + 各数据集 meta/*（live 全抓）。
- **F-B1204（任务页 info.json 结构全文拿到）**：`tasks_v2/<slug>/info.json` 的 slug 为小写（`unlock` 命中 T12；hang_cup 等带下划线/驼峰形式 404，其余 31 个 slug 沿用 B11 的 32/32 抓取记录）。以 T12 为例：`difficulty=Hard`、中英名/描述、`scoring_points`（中文原文："1. 抓起锁（30分）2. 拧动钥匙（30分）3. 拨动铁环（40分）"）与 `score_steps` 结构化数组（zh/en/score 三字段）、`generalization` 注解：`unseen_object_3: 缺少一把绿色锁`、`human_1_note: 锁向左移动`、`human_4_note: 中途把锁拿走`、5 个示例 episode 的**具体 ID**（episode_0006/0030/0097/0140/0209——可直接在 HF 公开数据集中按 episode_index 精确定位下载）。来源：unibot.unitree.com/tasks_v2/unlock/info.json（live 全文）。
- **F-B1205（立体标定免费送）**：`camera_params.head_stereo` 内含左右内参、畸变系数、R/T（基线 ≈58.25mm，`rectified: true`），以及双腕相机完整内参/外参（RealSense 风格，含 IR 对）。B11 的 R-B1103（标定误差）风险等级显著下调：**SGBM 管道零标定成本**。来源：G1_Dex1_HangCup meta/info.json（live）。
- **F-B1206（未见物体变体的真实形态）**：T12 的 unseen 注解是「**缺少一把绿色锁**」——即 unseen_object 变体不仅是「新物体」，还包括「物体集合被修改（缺失）」，且指令不变。这是指令-场景接地问题，不是纯识别问题；并与 human_4（中途把锁拿走）同属 REMOVE 型状态变化——**同一事件处理机制横跨「人为干扰」与「未见物品」两类变体**。来源：tasks_v2/unlock/info.json（live）。
- **F-B1207（组织仓库无 UniBot 新动态）**：unitreerobotics org 按 pushed 排序，无新 UniBot 评测/榜单相关仓库；unifolm-wla 最后推送 2026-09-29（283★）；unitree_sim_isaaclab 活跃（582★，2026-12-03 推送），可作 PerturbBench 仿真底座；另有 uni_calib 相机标定工具。来源：api.github.com/orgs/unitreerobotics/repos（2026-12-04）。
- **F-B1208（新闻口径复核）**：2026-07-10 发布报道（凤凰网/新浪/腾讯）：物理 AI UniBot 世界挑战赛、DAPTO 2 任务集、32 任务/32,000 样本/169h、五类泛化、双指标；第三方数据集页标注数据集 2026-10-15 开源。榜单至今未公开。来源：news.qq.com/rain/a/20260710A09S2Q00、superdata-robotai.com/datasets/unibot-v1-challenge/（DuckDuckGo 检索，2026-12-04）。

**继承修正（诚实登记）**：
1. **「多语言支持」是伪需求里的真需求**：语料 32/32 全英文（F-B1203）、评测指令大概率也是英文（F-B1201 示例）——中英文翻译管道可以直接修剪；但「1 任务 × 5 条改写」说明**指令随机改写是官方设计的一部分**，指令过拟合是真风险。B12 把 LINGO 定义为「改写鲁棒 + 接地」，而不是「翻译」。
2. **B11 的「unseen 物体靠 base/数据」判断被部分推翻**：F-B1206 表明 unseen 变体含物体缺失、指令不变——这恰恰是客户端接地 + KG 可供性继承能处理的形态；UGT 由此立项。
3. **B11 的 R-B1103（标定误差）降级**：官方给全 stereo 标定且已矫正（F-B1205），SGBM 从「需自标定」变为「零标定」。
4. **B11 的手写 event→step 矩阵被官方元数据替代**：info.json 的 score_steps + 变体注解足以自动生成带权重的影响矩阵（WKG），不再手写。
5. **SSM 标定数据有着落**：每任务 5 个示例 episode 的具体 ID 已公布（F-B1204），可在公开数据集精确下载用于谓词阈值标定——B11 的「1 天完成 32 任务谓词表初稿」从估计变成可执行。
6. 数据口径维持：官方 32,000/169h vs HF 实测 33,276（B11 F-B1109 沿用）；训练/回放以各 meta/info.json 为准。

**三个灵感词的转译**：

- **需求洞察 → REQ（评分需求逆向工程）**：评分需求全部是公开结构化数据：每任务 2–5 个 score_steps（带权重，如 T12 = 30/30/40）、难度注解、五类变体的具体注解文本、可信度的延迟/动作统计要求。REQ 把它们编译成：①32 任务需求矩阵；②期望步骤分优先级模型（权重 × 脆弱度 × wrapper 杠杆，决定 CSE 课程与 PerturbBench 任务选择）；③SSM 的账本直接按官方权重记分——**优化目标从「成功率」精确到「每一步的期望分」**。
- **多语言支持 → LINGO（指令改写鲁棒 + 指令-场景接地）**：三层。L1 训练侧：共享 LoRA 微调时把每任务 5 条官方改写 + 自动增强（同义/句式/回译）全部混入，杜绝指令过拟合；L2 推理侧：句子编码器把任意指令嵌入后对 32×5=160 条原型做最近邻，输出任务节点 ID（<1ms，符号层，供 BT/SSM 使用，不改 VLA 权重）；L3 接地：指令实体（物体/颜色/容器/方位）链接到 KG 物体类，用开放词汇检测/ER-1 在首 2–3 帧验证存在性，缺失实体 → 预期 REMOVE 型变体（F-B1206 的「缺少绿色锁」）→ 提前进入 UGT 分支。**注意：指令由评测端下发、策略不可改写；LINGO 只读不写。**
- **知识图谱 → UniBot-KG（任务知识图谱）**：5 类节点（Task/Step/ObjectClass/Event+Recovery/Variant）+ 7 类边；构建管道 ≥90% 自动：info.json → 任务/步骤/权重/变体注解；tasks.parquet → 160 条指令改写；指令 NER → 物体类与可供性；160 个示例 episode 离线跑 ER-1/规则 → 谓词标定与接触时刻；存 JSON + SQLite + 嵌入索引，运行时查询 <1ms。DIP/SSM/SC-CBF/CSE/LINGO/UGT 全部改为从图上取数——B11 的符号层从「分散手写」收敛为「单一事实源」。

**直觉与动机**：

1. **tasks.parquet 的「5 条改写」是官方设计意图的强信号**。如果评测只用固定一条指令，没必要在数据里放 5 条语义等价的改写；最合理的解释是评测端按 episode 随机下发其一（与「每回合一条 observation.language」的接口设计吻合）。一个只在单一指令上微调的 VLA，在改写下可能出现意外的成功率方差——这是全行业都会踩的坑，而规避它的成本几乎是零（训练数据本来就带 5 条）。
2. **T12 的信息密度极高**：Hard 难度 + 30/30/40 权重 + 「缺少绿色锁 / 锁左移 / 拿走锁」三个注解 + 5 个示例 episode ID。它一个任务就把本轮四个新点全串起来了：权重传播（40 分的铁环最值得保）、REMOVE 双场景（human 与 unseen 共用同一事件处理）、接地（指令说 unlock the lock，场景里锁可能没了/位置变了）、KG（这些全是结构化字段）。
3. **期望步骤分是比成功率更细的优化目标**。官方双指标里步骤分对部分完成敏感；人为干扰会撤销已完成步骤。把「恢复优先级」定义为被撤销步骤的权重和（而不是步骤个数），恢复动作才会先救高价值步骤——这是 WKG 与 B11 DIP 的本质区别。
4. **KG 的价值不在「图」而在「单一事实源」**。B11 的 DIP/SSM/SC-CBF 各自维护规则表，一致性靠人肉；KG 把 32×5 谓词、32×K 权重、接触集、事件影响、指令改写全部从官方元数据自动生成，脚本可重跑（元数据若更新，1 天内重建）。工程上这是从「手艺」到「管道」的升级。
5. **未见物品轴终于有了 wrapper 答案**：指令接地（发现物体缺失）+ 可供性最近邻（新物体继承最相似已知类的抓取模板/接触集/谓词参数）+ 保守 margin。不指望它打过 base 模型的开放词汇能力，但它是廉价的第一层，且缺失类变体（F-B1206）是纯客户端可解的。
6. **0 issues + 榜单未发布 = 信息战仍处于「元数据就是情报」阶段**。官方公开的 info.json/tasks.parquet/示例 episode 是目前唯一可核实的「考纲」；谁把考纲结构化得越彻底，谁的每一步优化越有据。这就是「需求洞察」在本赛事的具体形态。

**关键洞见**：
- **A-B1201（REQ）**：评分需求逆向 = 把 100 分拆成 2–5 个带权步骤 + 变体注解 + 可信度约束的完整需求矩阵；所有训练/评测/恢复决策以期望步骤分为唯一货币。
- **A-B1202（KG）**：UniBot-KG 是 B11 全部符号层的单一事实源；≥90% 自动构建、可重跑、运行时 <1ms。
- **A-B1203（LINGO）**：改写鲁棒（训练侧增强 + 推理侧最近邻任务识别）+ 指令-场景接地（缺失实体 → REMOVE 预期 → UGT 分支）。
- **A-B1204（UGT）**：未见/缺失物体 = 接地检测 + 可供性 NN 继承（抓取模板/接触集/谓词参数）+ 保守 margin + 重抓许可。
- **A-B1205（WKG-DIP/SSM）**：事件影响矩阵带权重传播，恢复优先级 = 被撤销权重和；SSM 阈值在 160 个官方示例 episode 上标定。
- **A-B1206（示例 episode 即标定集）**：官方公布每任务 5 个示例 episode 的 ID——免费、精确、与考纲对齐的标定/回放资产。

**本轮最大风险：R-B1201（对「评测指令 = 5 条官方改写之一」的假设过度下注）**。若评测下发的是改写集之外的指令（如变体专属指令、未见物体名注入），嵌入最近邻的任务识别仍会工作（语义近似），但 L3 接地的实体链接可能错配。缓解：①L2 用语义最近邻而非字符串精确匹配，天然容忍新改写；②CSE 训练混入自动增强改写（目标 ≥20 条/任务），不只依赖官方 5 条；③接地失败一律降级为「不干预 + 记录」，绝不因接地错误触发破坏性恢复。次要风险 R-B1202：KG 把任务特定结构编码进代码路径，合规上沿用 B11 Q-B1101 的「元数据驱动 + 统一代码路径 + 无逐任务权重」论证；若被认定逐任务调优，退化为仅用通用步骤模板（grasp/place/articulate/insert/stack-fold/pour/dynamic/done 八类）+ 官方权重账本（权重本身来自考纲而非我们发明）。

**子轮预告与灵感词预案**：①「长程/记忆/任务图」→ KG 上的步骤图搜索与回滚规划深化；②「检索/向量库/数据管理」→ 160 改写 + 33K episodes 的检索式数据引擎（失败检索→定向增数据）；③「评测/基准/元学习」→ PerturbBench-32 按 KG 变体注解全量落地；④「世界模型/预测」→ ER-Flow 与 KG 动态物体节点（传送带）联动预测；⑤「仿真/域随机化」→ unitree_sim_isaaclab 活跃度高（F-B1207），KG 变体注解可直接编译成仿真扰动脚本。

**结尾一句话**：本轮最值得押注的创新点是「**UniBot-KG × REQ：把官方元数据（score_steps 权重、5 条指令改写、变体注解、160 个示例 episode）编译成一张带权重传播的任务知识图谱**」——以纯离线 3–5 天、零真机、零模型风险的成本，把 B11 手写的 DIP/SSM 规则升级为单一事实源 + 期望步骤分优先级，并用指令接地 + 可供性继承首次给 wrapper 补上「未见物品」泛化轴的答案。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B12 产物：RKG —— 需求逆向 × 指令接地 × 任务知识图谱（Requirement-inversion × instruction Grounding × Knowledge-graph）

> 承接 UB-B11（DISC）。本轮不新增执行器：DIP/SC-CBF/SSM/IIC/CSE 全部保留，但把它们的规则与参数统一挂到 **UniBot-KG（任务知识图谱）** 单一事实源上；优化目标由官方评分元数据反推（REQ）；「多语言支持」落地为 LINGO（改写鲁棒 + 接地）；新增 UGT 攻「未见物品」轴。新增 5 点（IP-B1201–05），修剪 5 项，B11 项全部保留或升级，不推倒重来。事实均标注来源与检索日期 2026-12-04；未核实处标「先验/推断」。

## 0. 本轮增量与持续迭代创新点清单

### 0.1 新增核心点（按优先级）

#### IP-B1201 REQ：评分需求逆向工程与期望步骤分优先级模型（Requirement inversion）

- **一句话**：把 32 个任务的官方元数据（score_steps 权重、难度、五类变体注解、可信度条款）编译成需求矩阵与「期望步骤分」目标函数，所有训练/恢复/资源决策以期望步骤分为唯一货币。
- **动机**：官方双指标 = 平均成功率 + 平均步骤分；步骤分把 100 分拆成每任务 2–5 个带权步骤（实测 T12 开锁 = 抓起锁 30 / 拧动钥匙 30 / 拨动铁环 40，`tasks_v2/unlock/info.json`，live）。B11 的 SSM 只是「账本」，缺一个把权重 × 脆弱度 × wrapper 杠杆组合起来决定**钱花在哪**的模型；B11 的 PerturbBench-8 任务选择也是经验拍板。
- **与 B11 的差异**：B11 IP-B1106（SSM）是执行器；REQ 是目标函数与资源分配器。B11 的 event→step 矩阵不带权重；REQ 提供权重层。
- **需求矩阵 schema**（每任务一行）：

```
ReqRow = { task_id, slug, difficulty, K, w[1..K]（来自 score_steps）,
           step_class[1..K] ∈ {grasp, place, articulate, insert, stack/fold, pour, dynamic, done},
           variants: {position, distractor, background, unseen, human}（官方注解原文）,
           instr_variants: 5 条英文改写（tasks.parquet）,
           fragility_prior: f(step_class, difficulty, variant notes),
           wrapper_leverage[1..K] ∈ [0,1]（SSM/DIP/SC-CBF 能否影响该步）}
```

- **期望步骤分**：E[S] = Σ_k w_k · P(步骤 k 到达 ∧ P_k 保持到回合末 | π, 变体分布)；人为干扰下 P 含「不被撤销」项，恢复的价值 = 被撤销步骤的 w 之和（→ WKG）。
- **优先级**：Priority(task) = Σ_k w_k · F_k · L_k；用于 ①CSE 课程排序 ②PerturbBench 任务选择 ③IIC 观测/延迟预算分配（高优先任务允许更大观测子集）。
- **可行性/资源**：纯离线解析 + 统计，1 人 1 天；无算力。
- **步骤**：①写解析器（info.json + tasks.parquet）②生成 32 行矩阵 ③人工抽查 8 任务对齐 ④输出优先级表 ⑤接 CSE/PerturbBench/IIC。
- **风险**：score_steps 文本与实际判分有出入（先验）；缓解：SSM 账本 + 回放校验，误差进入 F_k 估计。

#### IP-B1202 UniBot-KG：任务知识图谱（单一事实源）

- **一句话**：5 类节点（Task / Step / ObjectClass / Event+Recovery / Variant）+ 7 类边，≥90% 从官方公开元数据自动构建；DIP/SSM/SC-CBF/LINGO/UGT/CSE 全部从图上取数；运行时查询 <1ms。
- **动机**：B11 的符号层分散在四个模块各写各的规则，一致性靠人肉；官方把考纲结构化地公开了（info.json + tasks.parquet + 示例 episode ID），不结构化利用等于弃权。
- **与 B11 的差异**：B11 的 TaskSpec 是每任务手写结构体；KG 是自动管道产物 + 可重跑（元数据若变，1 天重建）+ 带权重 + 带指令改写 + 带可供性。
- **Schema**：

```
节点：
  Task     {task_id, slug, zh/en name+desc, difficulty, n_episodes, example_episode_ids[5]}
  Step     {order, zh/en text, weight w_k, class, predicate_template, evidence, threshold(标定)}
  Object   {class_name, affordances ⊆ {grasp, pour, insert, fold, articulate, stack, transfer, press},
            contact_class ∈ {rigid, deformable, articulated, transparent, liquid, hazard},
            visual_anchors（颜色/形状词）, grasp_template(接近轴/开度先验)}
  Event    {type ∈ {MOVE, REMOVE, UNDO, MOVE_ENV, MOVE_BASE, OCCLUDE}, preconditions, severity}
  Recovery {action, preconditions, effects_on_steps, cost, bounded}
  Variant  {axis ∈ {position, distractor, background, unseen, human}, note(官方原文), source_task}
边：
  hasStep(Task→Step, ordered)      involvesObject(Step→Object)
  affectedBy(Event→Step, p)        recoveredBy(Event→Recovery)
  contactPhase(Step→allowed/forbidden 集引用)
  paraphraseOf(Variant→Task, 5 条/任务)   affordanceNN(Object→Object, 余弦 Top-k)
```

- **构建管道**：①info.json ×32 → Task/Step/权重/难度/变体注解；②tasks.parquet ×32 → 160 条改写（paraphraseOf）；③指令 NER（颜色/物体/容器/方位）→ Object 类与 involvesObject；④160 个示例 episode（官方 ID 精确定位）离线跑 ER-1/规则 → 谓词阈值标定 + 接触时刻 + 物体出现确认；⑤冲突人工复核（预期 <10%）。存储：JSON + SQLite + 384d 嵌入索引（np/FAISS）。
- **消费方映射**：SSM←Step 谓词/阈值/权重；DIP←Event/affectedBy；SC-CBF←contactPhase；LINGO←paraphraseOf；UGT←affordanceNN/grasp_template；CSE←REQ 优先级 + 覆盖缺口（任务×物体类×变体轴稀疏格）。
- **可行性/资源**：2–3 人天 + 1×A100 半天（VLM 抽取）；运行时 CPU <1ms。
- **风险**：VLM 抽取污染 → 置信字段 + 关键边人工抽检；官方元数据变动 → 管道重跑。

#### IP-B1203 LINGO：指令改写鲁棒与指令-场景接地

- **一句话**：训练侧把每任务 5 条官方改写 + ≥20 条自动增强全部混入共享 LoRA 微调；推理侧用句子编码器最近邻做任务识别（<1ms，符号层）；首帧做指令-场景实体接地，缺失实体 → 预期 REMOVE 变体 → UGT 分支。
- **动机（本轮核心事实）**：32/32 数据集的 tasks.parquet 都是 **1 条任务 × 5 条英文改写**（`@` 分隔，F-B1203）；API 有 `observation.language`（每回合一条、回合内不变，F-B1201）。5 条改写 + 每回合下发的设计强烈暗示**评测端按 episode 随机下发改写**（推断，Q-B1201 待确认）；只训单条指令的 VLA 在改写下会有成功率方差（VLA 指令过拟合是已知现象）。
- **与 B11 的差异**：B11 未处理指令层（隐含任务已知）；LINGO 是指令→KG 的入口，也是本轮「多语言支持」灵感词的正确落点。
- **三层设计**：
  - L1 训练：5 官方改写全保留 + 同义/句式/中↔英回译增强（增广只用于训练，评测期只读不改）。
  - L2 识别：e = φ(instr)；task* = argmin_t min_{v∈paraphraseOf(t)} d(e, φ(v))；margin 检查 (d2−d1)/d1 < τ → 走 L3 复核。
  - L3 接地：指令实体（物体/颜色/容器/方位）链接 Object 类 → 开放词汇检测/ER-1 在首 2–3 帧验证存在性 → 缺失 → 标记预期 REMOVE/unseen → UGT。
- **可行性/资源**：1–2 人天；φ 用蒸馏多语言模型 CPU 1–3ms；检测器复用 ER-1（异步）。
- **风险**：评测指令在 5 条之外（Q-B1201）→ L2 语义最近邻天然容忍；接地误报 → 只降级不干预。

#### IP-B1204 UGT：未见/缺失物体的可供性继承（Unseen-object Grounded transfer）

- **一句话**：对指令提及但场景缺失的实体 → 预期变体并调整 SSM（预标 unreachable 候选，不判失败）；对场景中的未知物体 → 视觉+名称可供性嵌入对 KG Object 类做 Top-k 最近邻，继承抓取模板/接触集/谓词参数，margin ×1.5 + 允许重抓。
- **动机**：F-B1206：T12 的 unseen 注解 =「**缺少一把绿色锁**」——未见物品变体含**物体集合修改（缺失）**，且指令不变。这是接地问题（指令说 unlock the lock，场景里少了一把），不是纯识别问题；B11 承认 wrapper 没覆盖该轴。
- **与 B11 的差异**：新增；SC-CBF 的接触集从「已知任务手写」变为「UGT 继承 + KG」。
- **可行性/资源**：2–3 人天；回放 + 仿真（unitree_sim_isaaclab）验证；无新硬件。
- **风险**：可供性误继承（新物体易滑/不可夹）→ 保守 margin + 重抓 ≤2 + 超时安全收尾；不指望打过 base 开放词汇能力，目标是「不掉点 + 捡回缺失场景的分」。

#### IP-B1205 WKG：权重传播的事件-步骤影响与恢复优先级（Weighted KG-DIP/SSM）

- **一句话**：把 B11 DIP 的 event→step 矩阵改为从 KG affectedBy 边自动生成并带权重传播；确认事件后按「期望损失 = Σ 被撤销 w_k」排序恢复动作；SSM 阈值在 160 个官方示例 episode 上标定。
- **动机**：B11 手写矩阵不可泛化且无权重；human_4 型 REMOVE（拿走锁）期望损失可达 100 分，恢复优先级必须按分值而非步骤数排。
- **与 B11 的差异**：升级 IP-B1101/IP-B1106；检测器（残差 + 人手轨迹 + 两帧确认 + 迟滞）不变，变的是影响定位与优先级。
- **可行性/资源**：1–2 人天；运行时开销不变（<1ms）。
- **风险**：矩阵生成错误 → 用 5 示例 episode 回放校验 + 保守回退 B11 行为（双路径保留）。

### 0.2 继承点状态表（持续迭代清单）

| 编号 | 点名 | 本轮状态 | 说明 |
|---|---|---|---|
| B11 IP-B1101 | DIP 扰动事件语法 | **升级（WKG）** | 检测器不变；event→step 矩阵改 KG 自动生成 + 权重传播排序恢复 |
| B11 IP-B1102 | SC-CBF 语义接触避障 | **保留+扩展** | allowed/forbidden 集改由 KG contactPhase + UGT 继承提供；SGBM 零标定（F-B1205） |
| B11 IP-B1103 | CSE 共享适配器持续学习 | **保留+扩展** | 课程按 REQ 优先级排序；anchor 集纳入 5 官方示例 episode；覆盖缺口由 KG 审计驱动 |
| B11 IP-B1104 | IIC 接口协同设计 | **保留** | 本轮不动；新增：高优先任务允许更大观测预算（REQ 驱动） |
| B11 IP-B1105 | PerturbBench-32 | **保留+扩展** | 扰动种子改用官方变体注解原文（如「锁向左移动」）；任务选择按 REQ 优先级 |
| B11 IP-B1106 | SSM 步骤状态监视器 | **升级** | 谓词/阈值来自 KG + 160 示例 episode 标定；记分账本按官方权重 w_k |
| B10 IP-B1001..1006 | 意图/融合/BT/预取/训练/归因 | **维持 B11 状态** | 本轮不动 |
| B9/B8/B7/B6/B5 各项 | 技能库/安全/先验/立体/评测 | **维持 B11 状态** | B6 立体标定风险下调（F-B1205）；B5 评测协议并入 PerturbBench-32 新种子 |

### 0.3 优先深化与修剪清单

**优先深化（本轮/下轮）**：
1. REQ 需求矩阵 + 优先级表（1 天，纯离线，直接决定后续所有资源分配）。
2. UniBot-KG 构建管道 + 覆盖审计（2–3 天，本子线的底座）。
3. LINGO L2/L3（任务识别 + 首帧接地；评测日零干预保险层）。
4. WKG 权重传播恢复（B11 DIP 的直接升级）。
5. UGT 在 T12 式缺失变体上的最小闭环（回放 + 仿真）。

**修剪/暂缓（新增 5 项；B11 十项全部维持有效）**：
1. **中英文翻译/多语种管道**：语料 32/32 全英文（F-B1203）、API 示例英文（F-B1201）——「多语言」的真身是改写鲁棒；翻译是伪需求。
2. **可微 KG / GNN 端到端联合训练**：数据不足、延迟高、合规边界模糊；KG 保持符号 + 嵌入索引。
3. **指令改写生成/回写与 per-task prompt 库人工膨胀**：指令由评测端下发、策略只读（F-B1201）；自动增强 + 官方 5 条足够。
4. **任务识别用字符串精确匹配**：官方 5 条之外即失效；一律用嵌入最近邻。
5. **B11 手写 event→step 矩阵**：被 WKG（自动生成 + 带权）替代，仅作回退路径保留。

## 1. 事实核查与竞争分析

### 1.1 本轮事实表

| 编号 | 事实 | 来源（检索 2026-12-04） | 状态 |
|---|---|---|---|
| F-B1201 | README 仍 v2（commit `edd0a1c` 2026-08-21；仓库共 2 commits；issues=0）；观测目录含 `observation.language`（标量 str、回合内不变、须声明 `[0]`）；示例指令英文；可信度条款不变 | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（live 全文）；api.github.com repos/commits/issues | 已核实 |
| F-B1202 | leaderboard.html 今日仍「Coming Soon」；文案确认双指标综合排序、可筛选；challenges 页 32 任务/32,000/169h 口径不变 | unibot.unitree.com/leaderboard.html、/challenges.html（live） | 已核实 |
| F-B1203 | HF collection 32/32 数据集可访问；meta/info.json 32/32 成功，total_episodes 合计 33,276（969–1533/任务）；meta/tasks.parquet 32/32 成功：**每任务 1 条 × 5 条英文改写（@ 分隔），无中文**；数据集 README：stereo 已矫正、Dex1 开合 5.5→0.0（开→闭）、Apache-2.0、LeRobot v3.0 | huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset；各数据集 meta/*（live 全抓） | 已核实 |
| F-B1204 | tasks_v2/<slug>/info.json slug 小写（`unlock`=T12 命中；带下划线/驼峰 404）；含 difficulty、中英名/描述、scoring_points（30/30/40）、score_steps 结构化数组、generalization 注解原文、5 个示例 episode 具体 ID（episode_0006/0030/0097/0140/0209） | unibot.unitree.com/tasks_v2/unlock/info.json（live 全文） | 已核实 |
| F-B1205 | camera_params.head_stereo 提供左右内参/畸变/R/T（基线 ≈58.25mm、rectified: true）与双腕内参/外参（RealSense 风格含 IR） | G1_Dex1_HangCup meta/info.json（live） | 已核实 |
| F-B1206 | T12 unseen 注解 =「缺少一把绿色锁」：未见物品变体含**物体集合修改（缺失）**，指令不变；与 human_4「中途把锁拿走」同属 REMOVE 型状态变化 | tasks_v2/unlock/info.json（live） | 已核实 |
| F-B1207 | unitreerobotics org 无 UniBot 新仓库；unifolm-wla 最后推送 2026-09-29；unitree_sim_isaaclab 活跃（582★，2026-12-03）可作仿真底座；另有 uni_calib | api.github.com/orgs/unitreerobotics/repos | 已核实 |
| F-B1208 | 发布报道口径复核（2026-07-10：物理 AI UniBot、DAPTO 2、五类泛化、双指标）；第三方页标注数据集 2026-10-15 开源；榜单至今未公开 | news.qq.com/rain/a/20260710A09S2Q00；superdata-robotai.com/datasets/unibot-v1-challenge/（DuckDuckGo 检索） | 已核实 |

### 1.2 竞争分析与瓶颈（可核实范围内）

- **榜单仍未公开**（F-B1202）：「榜首 <30%」继续只作用户侧先验；头部方案不可核实，竞争分析沿用 B11 四条可核实线索（官方模型栈 / 公开数据 / 公开 fork / BEHAVIOR 冠军工程经验）。
- **新可核实盲区：指令改写**。社区 fork（ACT/SmolVLA/π0.5，B11 F-B1107）多用 LeRobot 默认加载，常见做法是取 tasks 列表第一条或弱化语言条件（推断）——若评测随机下发 5 条改写，这是全行业盲区；我们的 L1/L2 成本近零。
- **元数据即情报**：info.json（权重/难度/变体注解）+ tasks.parquet（5 改写）+ 示例 episode ID 是当前唯一可核实的「考纲」。把考纲编译成 KG 的队伍，其 SSM/DIP/恢复/课程全部有据可依；不编译的队伍等于只用了考纲的一句话摘要。
- **可能的头部画像（推断）**：WLA-1.0/π0.5/GR00T 级 base + 大规模多任务 LoRA + 任务条件；瓶颈不变（非单调状态、接触精度、动态/液体、开放集、延迟、步骤分）；新增一条：**指令改写方差**（若其训练只覆盖单条指令）。

## 2. 设计含义与接口/数据要点

- **D-B1201（language 键的工程含义）**：`observation.language` 须在 obs_delta_indices 声明 `[0]`；回合内不变 → reset 后解析一次、缓存 KG TaskSpec；payload 增量可忽略。若 reset 时 language 尚不可用（Q-B1205），退化到首个 get_action 的 obs 解析。
- **D-B1202（5 改写假设的行动含义）**：训练侧无条件混入 5 条（本来就在数据里，成本零）；识别侧用嵌入最近邻兜底——该假设即使不成立（评测固定一条），L1/L2 也无副作用。
- **D-B1203（不等权重的决策含义）**：T12 = 30/30/40：最后一步（拨铁环 40 分）权重最高且最脆弱（Hard、铰接、易被 UNDO/REMOVE 打断）。REMOVE 型事件的期望损失最高 100 分 → 检测时延每降 100ms，挽回的期望分以 w/回合时长计；恢复预算（B11 干预有界）应优先分配给高 w 步骤的回滚。
- **D-B1204（缺失变体的接地时序）**：首 2–3 帧做实体存在性检查（ER-1 异步 + 开放词汇检测）；缺失 → SSM 预标 `unreachable` 候选 + UGT 激活；**不得因缺失立即判失败**（可能只是位置变了——human_1 型 MOVE）。
- **D-B1205（SGBM 零标定）**：f≈282px、B≈58.25mm、480×640 已矫正 → 深度 z=fB/d；桌面 0.4–0.8m 对应视差 ≈20–41px，SGBM 精度充足；B11 R-B1103 降级为「透明/反光物体深度缺失」单点风险，腕部兜底不变。
- **D-B1206（示例 episode 精确下载）**：info.json episodes[].episode（如 episode_0006）对应 HF 数据集 episode_index → 可精确抽取 160 个示例 episode 做谓词标定/回放评测，无需全量下载（先下 meta + 对应 parquet 分片）。
- **D-B1207（CSE 课程）**：按 REQ Priority 排序任务进入课程；anchor 集每任务必须含 5 官方示例 episode（与考纲对齐）；覆盖缺口 = 任务 × 物体类 × 变体轴稀疏格 → 定向增广。
- **D-B1208（合规设计）**：KG 内容 100% 来自官方公开元数据；谓词是 8 类模板 + 官方注解参数；统一代码路径、无逐任务权重、无逐任务模块。若被认定逐任务调优（Q-B1203）：退化为通用模板 + 仅保留权重账本（权重本身来自考纲）。

## 3. 形式化与算法

### 3.1 符号（在 B11 基础上新增）

- `V_t = {v_1..v_5}`：任务 t 的 5 条官方指令改写；`φ(·)`：句子嵌入（384d）。
- `G = (N, E)`：UniBot-KG；`M ∈ R^{6×K}`：事件-步骤影响矩阵（KG 自动生成，M[e,k] = 事件 e 影响/撤销步骤 k 的程度 × w_k 权重因子）。
- `g(·)`：指令实体接地函数；`A(o)`：物体可供性嵌入。
- 期望步骤分 `E[S] = Σ_k w_k · P(k done ∧ 不被撤销 | π, variant dist)`；其余符号沿 B11。

### 3.2 优化目标（B11 目标的 KG 化重述）

\[
\max_{\pi,\text{DIP},\text{SC-CBF},\text{SSM},\text{IIC}} \; E[S] + \lambda_s\,\mathbb{1}[\text{success}] - \eta\,\text{wasted} - \mu\,\text{collision} - \nu\,\text{jitter}
\]
\[
\text{s.t.}\quad \text{KG 为单一事实源（官方元数据派生）};\; \text{one policy, one shared LoRA};\; L_{p95}\le 150\text{ms};\; \text{reset/port isolation}
\]

REQ 的作用：把 32 任务总期望 Σ_t E[S_t] 的改进量分配给各模块（课程、恢复预算、观测预算）。

### 3.3 UniBot-KG 构建（伪代码）

```
Build-KG:
  for slug in 32 slugs:
    info  = fetch(tasks_v2/<slug>/info.json)            # 官方考纲
    dset  = fetch(HF <map[slug]>/meta/info.json)        # episodes/fps/camera
    tpq   = read(meta/tasks.parquet)                    # 1 task × 5 改写
    T = Task(info, dset, example_episode_ids=info.episodes[*].episode)
    for k, s in enumerate(info.score_steps):
        cls = classify_step(s.en)                       # 8 类模板
        th  = calibrate(cls, T, example_episodes)       # 160 episode 标定（ER-1/规则）
        Step(k, s, w=s.score, cls, th) -> G;  hasStep(T, Step_k)
    for v in tpq.task.split('@'):
        Variant(v) -> G; paraphraseOf(Variant_v, T)
        for obj in NER(v): Object(obj) -> G; involvesObject(Step_k, Object)
    for note in info.generalization:
        Variant(axis, note) -> G; variantOf(note, T)
        e = map_note_to_event(note)                     # 「拿走」→REMOVE、「移动」→MOVE…
        for k in steps_affected(note, cls):
            affectedBy(e, Step_k, p=estimate_p(note, cls)); recoveredBy(e, Recovery_template)
  for o in Object nodes: affordanceNN(o) = Top-k cosine in affordance space
  persist(G: JSON + SQLite + np embedding index)
```

人工复核点：note→event 映射、跨任务 Object 同名合并、谓词阈值异常值（预期 <10% 边）。

### 3.4 REQ 优先级（伪代码）

```
Priority(T) = Σ_k w_k · F(k) · L(k)
F(k) = f(cls_k, difficulty, |variants touching step k|)      # 脆弱度先验
L(k) = normalize( [SSM 有谓词] + [DIP 事件可达] + [SC-CBF 有接触约束] )
E[S](T) = Σ_k w_k · P_k_done · (1 − Σ_e P(e)·M[e,k]/w_k)     # 干扰下的期望保持
```
输出：32 行需求矩阵 + Top-8 PerturbBench 任务 + CSE 课程顺序 + 观测预算分级。

### 3.5 LINGO（伪代码）

```
L2-Identify(instr):
  e = φ(instr)
  (d1,(t1,v1)) = min over {(d(e, φ(v)), (t,v)) : v ∈ paraphraseOf(t), t ∈ Tasks}
  d2 = second min
  if (d2−d1)/max(d1,ε) < τ: return L3-verify(e)              # 歧义 → 接地复核
  return t1

L3-Ground(instr, first_frames):
  ents = NER(instr)        # {object, color, container, count, spatial}
  for obj in ents.object:
      present = OVD_detect(obj+color, first_frames) or ER1_async(...)
      if not present:
          SSM.mark_unreachable_candidate(obj); expect REMOVE; UGT.arm()
  return grounding_report                                    # 只标记不判失败

L1-Train: D_r 中每任务指令字段以 {5 官方改写} ∪ {≥20 自动增强} 均匀采样；官方 5 条恒在（anchor）
```

### 3.6 UGT（伪代码）

```
UGT(o_new, instr_mention):
  a_new = affordance_embed(visual_feat(o_new), text_embed(instr_mention))
  C = Top-k affordanceNN(o_new)                              # KG 检索
  inherit: grasp_template(C[0])、contact set、predicate params
  margin ← 1.5×; allow re-grasp ≤2; timeout → safe-partial（保已完成步骤分）
  # 若为指令实体缺失（D-B1204）：SSM 预标 unreachable 候选；不判失败（可能 MOVE）
```

### 3.7 WKG 恢复优先级（伪代码）

```
on_confirmed(e, attribution=human):
  loss(e) = Σ_k M[e,k] · (1 − c_k)                # 只算「已得可能被撤」的
  order recoveries by (loss(e), Recovery.cost); execute top-1 within bounded budget
  UNDO(k) → c_k=0, BT.reenter(k)；REMOVE → SECURE_PARTIAL（保 Σ done w_k）
SSM.update 阈值全部来自 KG.th（160 示例 episode 标定）；回退判定沿用 B11 迟滞
```

### 3.8 主循环（B11 DISC-Online 增量）

```
on_reset(session s, first obs with language):
  t = L2-Identify(obs.language); s.TaskSpec = KG[t]          # <1ms，回合内缓存
  schedule L3-Ground(obs.language, first 2–3 frames)         # 异步，不阻塞
per get_action:            # B11 步骤 1–15 不变，其中
  DIP:   残差基线改用 s.TaskSpec.th（KG 标定值）
  SSM:   谓词/权重/阈值读 KG；记分账本按 w_k
  SC-CBF: allowed/forbidden 读 KG.contactPhase（UGT 继承可注入）
  e 处理: WKG 优先级替换 B11 手写矩阵
```

### 3.9 复杂度与延迟预算（增量部分）

| 模块 | 规模 | 延迟 | 备注 |
|---|---|---|---|
| L2 识别（φ+NN） | 160 条 × 384d | 1–3ms CPU | 回合内一次，缓存 |
| KG 查询（TaskSpec/谓词/接触集） | O(K+邻接) | <1ms | 常驻内存 |
| L3 接地（ER-1/开放词汇） | 首 2–3 帧 | 异步 200–800ms | 不阻塞动作 |
| UGT 继承 | Top-k 检索 | <1ms | 事件触发 |
| WKG 影响矩阵 | 6×K | <0.1ms | 预计算 |
| B11 原有 wrapper | — | ~10–25ms | 不变 |

总预算仍按 B11：p95 ≤150ms；KG 层增量 <5ms。

### 3.10 风险表（新增）

| 编号 | 风险 | 触发 | 影响 | 缓解 | 回退 |
|---|---|---|---|---|---|
| R-B1201 | 「评测=5 官方改写」假设错误 | 评测用其他指令/变体注入 | L2 歧义、L3 错配 | 语义 NN + margin + L1 增强 + 接地失败只降级 | 关闭 L3，仅记录 |
| R-B1202 | KG 合规争议 | 任务特定谓词/权重被认定逐任务调优 | 成绩无效 | 元数据派生 + 统一代码路径 + 无逐任务权重（Q-B1203） | 通用模板 + 仅权重账本 |
| R-B1203 | 可供性误继承 | 新物体不可夹/易滑 | 失败/掉物 | margin×1.5 + 重抓≤2 + 超时安全收尾 | 通用抓取模板 |
| R-B1204 | VLM 抽取污染 KG | 遮挡/误检 | 谓词/矩阵错误 | 置信字段 + 160 示例回放校验 + 关键边人工抽检 | 回退 B11 手写值 |
| R-B1205 | 接地误报缺失 | 遮挡/首帧视角 | 误入 UGT/过度保守 | 多帧确认 + 只标记不判失败 + 消融门禁 | 关闭接地 |
| R-B1206 | 官方元数据变动 | info.json/数据集更新 | KG 过期 | 管道可重跑（≤1 天）；版本戳 | 旧版 KG + 差异审计 |

## 4. 实验设计（本轮未跑；数字为假设/判定线）

### e-B120 REQ 矩阵与优先级（1 天，离线）
- 假设：32/32 解析成功率 100%；步骤 8 模板覆盖率 ≥95%；与 difficulty 注解一致（Hard 任务的后置步骤 w 更高或脆弱类更多）。
- 指标：解析覆盖率、人工抽查 8 任务对齐率 ≥90%。
- 产出：需求矩阵 CSV、Top-8 PerturbBench 任务表、CSE 课程顺序。
- 失败判据：对齐率 <70% → 人工修订模板。

### e-B121 KG 构建与覆盖审计（2–3 天）
- 假设：实体 ~32 Task / ~100 Step / 60–90 ObjectClass / 6 Event / ~10 Recovery / 160 指令变体 + ~96 变体注解；谓词自动标定率 ≥80%（160 示例 episode）。
- 指标：节点/边数、标定率、冲突率（<10%）。
- 失败判据：标定率 <60% → 模板补齐 + 缩小 KG 承诺范围。

### e-B122 指令改写鲁棒（1–2 天，需已训策略）
- 设定：8 任务 × {5 官方改写, 20 增强改写} × 10 episode（回放/仿真）。
- 假设：官方 5 条成功率极差 ≤5pt；L2 识别 top-1 = 100%；增强改写极差 ≤10pt。
- 判定：官方极差 >5pt → L1 增强转正；L2 <100% → 加大 margin τ + L3 复核转正。

### e-B123 接地与 UGT（2–3 天，回放 + 仿真）
- 设定：T12 式缺失变体（移除一把锁）、新物体替换（未见几何体）、human_1 型移动。
- 指标：接地准确率 ≥90%；缺失场景步骤分保持 ≥85%（vs 无接地基线）；继承抓取成功率 ≥ 通用抓取 +10pt；误干预 ≤5%。
- 失败判据：误干预 >10% → 降级「只标记不干预」。

### e-B124 WKG vs B11 手写矩阵（1–2 天）
- 设定：PerturbBench-8，事件 × 严重度（B11 协议）+ 新增缺失类变体。
- 假设：seen 组合步骤分持平（±1pt）；带权恢复净增 +2–4pt（高 w 步骤回滚优先）；缺失类恢复率 ≥60%。
- 失败判据：净增 ≤0 → 回退 B11 矩阵（保留为 fallback）。

### e-B125 端到端五场景回归（沿用 B11 e-B115 协议）
- 假设：全栈在 unseen_object 轴首次拿到 +2–3pt 步骤分（UGT + 接地）；human 轴维持 B11 预期（+8pt）；其他轴不掉。
- 失败判据：任一场景掉 >1pt → 模块降级（同 B11 门禁）。

## 5. 资源预算（工程 6–9 人天，4–5 人并行）

| 工作 | 人天 | 算力 | 产出 |
|---|---|---|---|
| REQ 矩阵 | 1 | 无 | 需求矩阵 + 优先级表 |
| KG 构建管道 + 审计 | 2–3 | 1×A100 半天（VLM 抽取） | KG v1 + 审计报告 |
| LINGO（L1 数据/L2/L3） | 1–2 | CPU 为主；ER-1 已有 | 识别/接地模块 + 增强数据配方 |
| UGT | 2–3 | 回放/仿真（unitree_sim_isaaclab） | 继承模块 + T12 变体闭环 |
| WKG 升级 | 1–2 | 无 | 带权恢复 + 回放校验 |
| 评测（e-B120…125） | 2 | 2–4×A100 | 五场景回归报告 |
| 合计 | 6–9 天 | 峰值 4×A100 | KG v1 转正 + 各模块门禁 |

（CSE 训练预算沿用 B11：8×A100 × 1–2 天/轮，独立排期。）

## 6. 官方测试节奏与上线门禁（在 B11 基础上增量）

1. **T-3**：契约测试（沿 B11）+ KG 数据版本戳与 32/32 解析校验。
2. **T-2**：LINGO L2 shadow（识别准确率日志）；L3 接地 shadow（只记录）；WKG 与 B11 矩阵并行对拍。
3. **T-1**：UGT 小流量转正（缺失变体回放通过后）；门禁：干净成功率不掉 >0.5pt、误干预 ≤5%。
4. **T 日**：只允许「记录 + 安全急停 + 规则恢复」；KG 只读；语言解析在 reset 后一次完成。
5. **回滚**：任一 KG 驱动模块导致干净场景掉 >0.5pt 或误干预超标 → 回退 B11 手写值（双路径保留）。
6. **日志**：新增 `instruction_text`、`L2 task id + margin`、`grounding report`、`WKG loss 估计` 字段。

## 7. 待澄清问题

- **Q-B1201**：评测端 `observation.language` 是否严格取自 tasks.parquet 的 5 条官方改写之一？变体回合（unseen/human）是否使用不同指令文本？
- **Q-B1202**：unseen「缺少一把绿色锁」回合的指令是否与正常回合相同（F-B1206 接地逻辑的前提）？
- **Q-B1203**：合规（沿 B11 Q-B1101）：由官方 info.json/tasks.parquet 派生的步骤谓词、权重账本、接触集是否属于「单一策略」允许的元数据使用？
- **Q-B1204**：leaderboard/runs 公开时间表（沿 Q-B1106）？
- **Q-B1205**：`reset()` 之时/首个 get_action 之前，`observation.language` 是否已可用？决定接地时序。

## 8. 来源清单（检索日期 2026-12-04）

**接口/任务页**
- https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md （v2 全文；observation.language 目录；可信度条款）
- https://api.github.com/repos/unitreerobotics/unibot_submission （commits：edd0a1c 2026-08-21 / caa0f38 2026-07-10；issues=0）
- https://unibot.unitree.com/challenges.html 、https://unibot.unitree.com/leaderboard.html （live：32 任务口径；Coming Soon）
- https://unibot.unitree.com/tasks_v2/unlock/info.json （T12 全文：30/30/40、变体注解、示例 episode ID）

**数据集（本轮全量核实）**
- https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset （32/32 数据集列表）
- https://huggingface.co/datasets/unitreerobotics/<G1_Dex1_*>/resolve/main/meta/info.json （32/32：total_episodes 合计 33,276；camera_params.head_stereo rectified）
- https://huggingface.co/datasets/unitreerobotics/<G1_Dex1_*>/resolve/main/meta/tasks.parquet （32/32：1 任务 × 5 条英文改写）
- https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/README.md （schema/Dex1 约定/Apache-2.0）

**模型/工具/新闻**
- https://api.github.com/orgs/unitreerobotics/repos （unifolm-wla 2026-09-29；unitree_sim_isaaclab 582★；uni_calib）
- https://news.qq.com/rain/a/20260710A09S2Q00 （2026-07-10 发布报道）
- https://superdata-robotai.com/datasets/unibot-v1-challenge/ （数据集 2026-10-15 开源口径）
- B11 来源清单全部继续有效（github.com/unitreerobotics/unifolm-wla；tech.ifeng.com/c/8ueO0H1KMK7；公开 fork khanthanhdev/caiyueliang/tanjun8802 等）。

**访问限制**：官网直连偶发 HTTP 567（webfetch 可用）；飞书参赛手册 JS 渲染未抽正文；榜单/runs 未公开；tasks_v2 slug 命名不规律（本轮仅 unlock 命中，其余 31 个沿用 B11 的 32/32 抓取记录）；meta/tasks.jsonl 404（LeRobot v3.0 改用 tasks.parquet）。

## 9. 下轮预告与押注

**本轮结论**：
- **主投注：UniBot-KG × REQ**——官方元数据是唯一可核实的考纲，把它编译成带权重、带指令改写、带变体注解的知识图谱，B11 全部符号层（DIP/SSM/SC-CBF）改为从图取数；纯离线 3–5 天、零真机、零模型风险。
- **支撑投注：LINGO**（改写鲁棒 + 接地，成本近零的保险层）+ **UGT**（unseen 轴的 wrapper 首答）。
- **慢变量：CSE** 沿用 B11；课程/anchor 由 REQ/KG 驱动。
- **明确不押**：翻译管道、可微 KG、指令生成回写、字符串匹配识别、依赖未公开榜单。

**下轮优先动作**：
1. REQ 解析器 + 32 行需求矩阵（1 天）。
2. KG 构建管道 + 160 示例 episode 标定（2–3 天）。
3. L2 识别 + L3 接地 shadow 接入 B11 主循环。
4. WKG 带权恢复与 B11 矩阵对拍。
5. T12 缺失变体的 UGT 最小闭环（回放 + unitree_sim_isaaclab）。

**一句话押注**：**UniBot-KG × REQ——把官方考纲（score_steps 权重、5 条指令改写、变体注解、160 个示例 episode）编译成带权重传播的任务知识图谱，让恢复按期望损失排序、谓词按官方示例标定、未见物体按可供性继承**：这是当前信息下最便宜（3–5 人天、零真机）、最可复用（全模块单一事实源）、且首次补上「未见物品」泛化轴的创新组合。
<!-- ARTIFACT:END -->
