# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 1 轮（灵感词：抓取 / 检索增强生成 / UniBot 世界挑战赛）

> 检索日期：2027-01-01（下文所有外部信息均标注来源链接与当日检索结论）。
> 承接：状态文件累积的第 18 轮 C1–C50 清单。本轮按赛事实证完成一次「大修剪 + 重定位」：与真实赛制错配的旧枝全部移入冷存储，可用内核收敛进新清单 C1–C9。

## 0. 一句话判断

**头部方案的真实瓶颈不在「模型不够大」，而在三件被手工硬扛的工程事实：① 抓取接触校准（found34 审计：32 任务中 10 个监督器完全失灵、3 个零确认抓握、6 个宽度标定错位）；② 阶段标签质量（9/32 任务用轨迹百分位切分而非真实接触事件，错误率最高 99.9%）；③ 视觉接地与放置验证（13/32 任务抓取-放置相位仍无视觉，颜色任务曾因三色共用一套记忆而放错）。三个灵感词各指一扇门：「抓取」说把接触事件做成一等公民；「检索增强生成」说把 32 个公开任务数据集变成可检索的非参数记忆；「UniBot 挑战赛」说得分函数是平均成功率 × 步骤分、接口是延迟敏感的远程 API——先赢工程分，再谈泛化。**

## 1. 赛事事实核查（本轮检索结论）

| 事实 | 内容 | 来源（检索 2027-01-01） |
|---|---|---|
| 赛事定位 | 宇树 UniBot 世界挑战赛（2026），Unitree G1 人形平台，围绕抓取/放置/双手协调的桌面任务，单模型多任务通才评测，真实硬件统一评测 | https://unibot.unitree.com |
| 排行榜状态 | 官网榜单「Coming Soon」，尚无公开成功率数字；**用户前提「榜首成功率 < 30%」本轮无法从官方核实**。旁证：found34 自述其无视觉版本「期望成功率接近 0」，其在单任务 T06 上经重度任务定制后 7 回合步骤分为 100×2、60×4、30×1 | unibot.unitree.com 首页；https://github.com/palontologist/unibot-muscle-memory PROGRESS.md |
| 提交接口 | 单一 policy 类：`metadata` / `get_action(obs)` / `reset()`；control_space 二选一 `joint` 或 `ee`；每步返回 action chunk（长度 T_a ≥ 1）；token 握手 + 每步校验 | https://github.com/unitreerobotics/unibot_submission README §1–§4 |
| 观测 | 4×480×640 RGB（左高/右高/左腕/右腕）+ 双臂 7 关节 + 双 ee pose(6) + 双夹爪(1) + 下肢(15) + 语言指令（整回合不变的字符串）；`obs_delta_indices` 决定传哪些键与时间堆叠（偏移 ≤0、严格递增）；`image_resize` 由评测端先缩放 | 同上 §2 |
| 部署 | N 台测试机器人 → 必须暴露 8765..8765+N−1 共 N 个连续端口；可 N 进程（最稳）或共享后端（须处理并发与端口间状态隔离） | 同上 §5 |
| 信誉分 | 评测全程记录每步响应延迟及其波动、返回动作的统计规律，可能随成绩公布；官方建议延迟稳定、动作格式无异常 | 同上 §6 |
| 32 任务清单 | 与 HF 上 32 个公开 `unitreerobotics/G1_Dex1_*` 数据集一一对应：HangCup、ArrangePlates、ArrangeTestTubes、ZipUp、Unlock、ColorArrangement、ConveyorSorting、DisconnectEthernet、FoldTowel、FruitCollection、FruitSorting、OrganizeBookshelf、OrganizePencilCase、SpellRobot、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackBag、StoreEarphones、PackDoll、PackPhone、StorePaddle、ToolboxStorage、PaperCupStacking、PickOutBatteries、SyringeWaterTransfer、PlugCharger、PlacePhotoFrame、PlugInEthernet、PourOutMedicine、RemovePinnedNote | https://huggingface.co/unitreerobotics 数据列表 + found34 MODEL.md/artifacts 命名交叉验证 |
| 官方数据集 | `unitreerobotics/unibot-v1-challenge` 未登录 API 返回 401（gated）；官方集合页挂在官网 Footer；但上述 32 个 G1_Dex1_* 底层数据集公开可下（LeRobot 格式；found34 汇总 17 集 = 17,320 回合 / 670 万帧，每集约 5 条改写指令） | HF API（401）；HF org 列表 |
| 步骤分机制 | T06 ColorArrangement 实测：100 分 = 红→最右 30 + 绿→中 30 + 黄→最左 40，**按子目标给部分分**；任务内分 approach / grasp_and_lift / place_and_release 三相位 | found34 PROGRESS.md |
| 泛化轴 | found34 MODEL.md：官方刻意扰动物体位姿、移除物体（各任务描述列明）；与赛题 5 类泛化（位置/干扰物/背景/未见物品/人为干扰）相容 | found34 MODEL.md |
| 归一化陷阱 | 评测端只给指令不给任务 id → 必须全局 z-score（按帧数加权汇各集 stats.json）；action.pivot 需发池化均值而非 0（demo 各维均值 0.15/0.74，发 0 会摆出数据里从未出现的姿态） | found34 MODEL.md |

同名消歧：GitHub/HF 上另有多个「UniBot」（校园助手、群服机器人等），与赛题无关；已按用户指定锚定宇树 UniBot 世界挑战赛展开，官网、提交仓库、数据集三处证据互洽。

## 2. 竞争格局：已知方案与瓶颈

**公开情报池很小（榜单未开），已知参赛样本：**

| 方案 | 架构 | 覆盖 | 已知结果 / 瓶颈 |
|---|---|---|---|
| found34「Muscle Memory」v1 | 80 万参数 looped-transformer，纯本体+语言（无视觉），BC 于 17/32 任务，CPU 3–5 ms/chunk，joint，chunk=8 | 17 任务 | 自述「成功率接近 0，靠回放轨迹片段博步骤分」——无视觉即无接地，上限被输入锁死 |
| found34 v2「Brain Router」 | 32 任务路由 + 每任务 aim_adapter + 三相位视觉 engram（128/96px）+ BimanualGraspSupervisor + T06 HSV 伺服 | 32 任务 | T06 实测步骤分 60–100；32 任务审计暴露三大瓶颈；7/32 任务连飞行数据都没有 |
| ezhoureal/lingbot-vla-v2-unibot-lora | 6B VLA（robbyant/lingbot-vla-v2-6b）LoRA 微调 | 未知 | 无公开成绩；代表「大 VLA + 参数高效微调」路线 |
| guomeng0820/unibot_ee17_v1 | ee 控制空间方案 | 未知 | 无公开成绩 |

**瓶颈 → 机会映射（均有实证出处）：**
1. 接触事件缺失 → 抓取不可验证 → 「抓取」灵感：接触事件一等公民（C1/C2）。
2. 阶段标签错误（百分位切分，最高 99.9% 冲突）→ BC 学到错时序 → 数据侧统一修复（C1）。
3. 每任务手工适配（32 套 engram/校准）不可持续且 OOD 脆弱 → 「检索增强」灵感：非参数案例库替代参数化路由（C3/C4）。
4. 指令措辞漂移（每任务 9–11 种说法）→ 指令接地检索（C6）。
5. 步骤分按子目标给分 → 调度即收益（C5）。
6. 信誉分盯延迟抖动 → 接口工程（C8）。

## 3. 继承清单审计与修剪（C1–C50 → 本轮 C1–C9）

修剪原则：与「单台 G1、桌面任务、远程 API、成功率×步骤分」赛制直接相关者保留内核并重述；其余移入冷存储（标注 Pruned，不删除）。

| 继承内核 | 处置 | 去向 |
|---|---|---|
| 32 枚保险丝/熔断链 | 压缩为 6 闸（形状/延迟/接触/接地/归一化/回放） | 产物区算法 7 |
| UCLC 闭环抓取 | 内核保留，落地为接触事件监督器 | C2 |
| HCIG 指令泛化 | 内核保留，落地为 paraphrase 检索接地 | C6 |
| UBL 排行榜 | 内核保留，落地为本地回放评测器（赛前自测） | 产物区 §4 |
| UMMSE/DAUP 不确定性 | 保留为置信度门控（接地/回放闸输入） | C4 |
| HRI 可用性五维、多机协同、状态隔离、NASA-TLX、Elo 锦标、场景可用性坐标系 | **Pruned**：赛制中无人机交互/无多机评测，属错配 | 冷存储 |

## 4. 本轮创新点清单（C1–C9）

> 每条含：动机（实证出处）/ 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险。

### C1 接触事件再分割（Contact-Event Re-segmentation）
- **动机**：found34 审计 9/32 任务阶段标签由轨迹百分位切分而来，ArrangeTestTubes/PaperCupStacking/PourOutMedicine 冲突率 ≥99.8%；错误标签直接毒化 BC 训练。
- **差异**：found34 是事后逐任务手工修；本方案做成可复用离线流水线，对 32 个公开数据集统一重建相位边界并发布 v2 标签。
- **可行性**：高。夹爪宽度 w(t) 与指令 c(t) 在数据中齐备；closing = c 上穿每任务 2-means 阈值，contact = |Δw|<ε 持续 6 帧；CUSUM 变点检测即够。
- **资源**：CPU 即可全量重切 32 集；零新采集。
- **步骤**：① 逐集估计 close_cmd_max（2-means）与 open_cmd；② 变点检测切三相位；③ 与原百分位标签 diff 出高冲突子集优先重训；④ 发布 v2 标签。
- **风险**：连续形变任务（FoldTowel 等）无明确接触事件——保留百分位兜底做混合切分。

### C2 自校准双手抓取监督器（GCS）
- **动机**：10 任务监督器失灵源于 close_cmd_max 手工默认值 0.5 与真实指令分布（0.4–4.7）脱节；6 任务宽度标定错位。抓取确认是「抓取-放置」任务的第一断点。
- **差异**：found34 靠逐任务 2-means + 人工审计；GCS 做**每回合在线自校准**：回合内滑动窗估计该物体/布局的指令分布与宽度尺度，随数据收敛。
- **可行性**：高。腕相机 + 夹爪宽度可训小型接触分类器（伪标签来自 C1 变点）。
- **资源**：单张消费级 GPU 训分类器；推理 <1 ms。
- **步骤**：① C1 标签训 contact classifier（腕图 + w,c 序列输入）；② 在线 EWMA 校准 close_cmd_max 与宽度比例；③ verified-carry 预算（确认抓稳才允许 carry/release）；④ 盲升级路径（无视觉时退化本体规则）。
- **风险**：反光/半透明物体（试管、药瓶）视觉失效——保留宽度 stall 兜底（found34 已证明有效）。

### C3 检索增强操作策略（RAMP，本轮主押注）
- **动机**：头部方案用 32 套参数化 engram/适配器硬扛多任务，维护成本与 OOD 脆性高；5 类泛化轴（位姿扰动/干扰物/背景/未见物品/人为干扰）下参数路由失效。32 个任务数据集公开可得，是天然案例库。
- **差异**：与 ezhoureal 的整模型 LoRA（参数化）不同，RAMP 在推理时做**非参数检索**：阶段级片段（物体中心视觉嵌入 + 本体历史 + 动作片段）入向量库。RoboDB（arXiv:2612.48582）/ RegICL（arXiv:2612.46574）证明检索式机器人上下文学习正在兴起，但均非 UniBot 桌面双臂闭环场景。
- **可行性**：中高。索引规模 17 集 ≈ 670 万帧 → 按相位聚合后数十万条 case；FAISS 毫秒级检索。
- **资源**：1×A100 建嵌入索引（DINOv2/SigLIP 腕+高相机嵌入）；索引驻 RAM；每端口独立副本或共享（见 C8）。
- **步骤**：① C1 相位切分后构建 case 库；② 查询键 =（指令句向量，物体中心相对位姿嵌入，相位进度）；③ 检索 k=8 注入策略（拼接 token 或动作先验混合）；④ 置信度低 → 回退参数化主干。
- **风险**：规则风险（案例库是否被认定为「携带训练数据上考场」，须向 challenge_support@unitree.com / Discord 书面确认）；检索键在位姿扰动下漂移（用物体中心相对位姿而非绝对像素嵌入缓解）。

### C4 检索即世界模型：chunk 回放验证
- **动机**：开环 chunk 执行漂移是 T06 放错根因（三色共用记忆、无接地）；训练生成式 world model 成本高、周期长。
- **差异**：不做生成模型，用**检索片段的经验分布**当验证器：候选 chunk 与检索参考的未来观测嵌入对齐度 + GCS 接触可行性打分；仅在「闭合夹爪」「释放放置」两个高危时刻触发，其余直通策略输出（保护延迟）。
- **可行性**：中。观测嵌入对齐可离线校准；无需训练生成模型。
- **资源**：复用 C3 索引；每回合额外 ≤5 次检索。
- **步骤**：① 定义对齐分 d(future_pred_emb, retrieved_ref_emb)；② 阈值门控：不达标 → 回退保守 chunk（减速/提前开爪）；③ 回放评测器量化收益。
- **风险**：检索参考本身错误引入二次失败——设「双路一致才放行」。

### C5 步骤分感知的子目标调度
- **动机**：T06 分值结构 30/30/40 是部分分实证；found34 实测 4/7 回合只完成 2/3 子目标——**失败回合并不得零分，排序即收益**。
- **差异**：学术界普遍优化 0/1 成功率，竞赛计分是加权部分分；把「先做哪只手、先放哪个物体」形式化为期望步骤分最大化（贪心指数 = p_g·credit_g/T̂_g），p_g 来自 C3 检索的同布局历史基率。
- **可行性**：高，纯调度层，不动模型。
- **资源**：零训练。
- **步骤**：① 每任务标注子目标分值结构（任务描述 + 公开实测推定）；② 回合开始检索历史基率；③ 在线按指数重排子目标，超时前强制「落袋为安」。
- **风险**：子目标物理耦合（双手争桌面）使贪心次优——加耦合惩罚项。

### C6 指令接地：paraphrase 检索
- **动机**：每任务 9–11 种指令措辞，评测端句式未必在训练分布内；指令→任务 id 是归一化、调度、案例库键控的共同前置。
- **差异**：found34 v1 用哈希 12 token（对未见识措辞脆弱）；本方案用句向量检索（多 paraphrase 质心 + 余弦），输出任务 id + 相位结构 + 归一化统计的软选择，带拒识阈值。
- **可行性**：高；句编码器一次前向 <5 ms，且指令整回合不变——每回合只算一次，天然零延迟压力。
- **资源**：≤1 亿参数级句嵌入模型。
- **步骤**：① 对 32×(5 改写 + 官方描述) 建质心库；② 拒识阈值：低于阈值走通用策略兜底；③ 与 C3 共享索引服务。
- **风险**：官方评测句式与数据集改写集差异大——用 LLM 离线扩写 paraphrase 池。

### C7 开放词汇视觉伺服与放置验证（T06 泛化）
- **动机**：found34 的 HSV 伺服只救一个任务；13/32 任务抓取-放置相位仍盲。
- **差异**：以开放词汇检测/分割替代逐任务 HSV，输出「物体—目标槽位」对应关系，通用于全部 place 类任务；放置成功以「目标区域差分 + 物体消失于夹爪」双证据确认。
- **可行性**：中。开放词汇模型在 480×640 输入上约 30–80 ms，须与 chunk=8 步执行时间摊平（异步触发式，非逐步）。
- **资源**：GPU 推理 + 检测模型权重。
- **步骤**：① 每 chunk 执行期后台跑一次接地；② 结果写回 C3 键控；③ 放置验证反馈给 C5。
- **风险**：桌面小物体漏检——把开放词汇提示词闭集化为 32 任务物品清单。

### C8 接口工程：N 端口共享后端 + 延迟信誉
- **动机**：官方明确「延迟及其波动、动作统计规律」影响结果可信度评估；N 端口共享后端要处理并发与状态隔离——这是纯工程失分点。
- **差异**：found34 用 N 进程（内存 ×N）；共享后端 + 单模型多流推理更省显存且延迟更稳；动作输出做统计规整（去离群、限幅、形状断言）。
- **可行性**：高。
- **资源**：一台多 GPU 服务器 + websockets 服务。
- **步骤**：① 单后端 + N 监听端口，按端口显式 session 表隔离回合状态；② 延迟预算表与 p99 监控；③ token 常量驻内存；④ 断线重连与告警。
- **风险**：共享后端单点故障——保留 N 进程模式为降级路径（官方推荐的最稳做法）。

### C9 多样性预训练（HubEgo-100K → G1_Dex1）
- **动机**：HubEgo-100K（arXiv:2611.21938；10,124 小时第一视角 + 100 Hz IMU，15,548 环境）与已发表缩放律一致：泛化随环境/物体多样性而非单环境演示数增长；found34 亦将其列为下一步。
- **差异**：不做端到端模仿（第一视角人手 ≠ G1 夹爪），只做**表征预训练**（视觉/本体编码器），再在 32 任务数据上微调——规避 embodiment gap。
- **可行性**：中。预训练算力是本轮唯一重项。
- **资源**：8×A100 × 数天；可降级为冻结 DINOv2 直接用（成本 ≈0）。
- **步骤**：先测「冻结通用视觉编码器」基线，再决定是否预训练（预注册：若冻结版在回放评测器上已达 C3 收益的 80%，跳过预训练）。
- **风险**：投入产出不确定——故排在最后、条件触发。

## 5. 与现有方案差异总表

| 维度 | found34 | lingbot-LoRA | 本轮 RAMP-G1 |
|---|---|---|---|
| 多任务机制 | 32 套参数化 engram + 路由 | 单模型全参/LoRA | 非参数检索案例库 + 参数主干兜底 |
| 抓取确认 | 逐任务手工校准 | 未知 | 在线自校准 GCS |
| 数据标签 | 百分位切分（有缺陷） | 原始 | 接触事件再分割 |
| 得分策略 | 隐式 | 未知 | 步骤分子目标调度 |
| 接地 | T06 专用 HSV | 未知 | 开放词汇触发式 |
| 未见物品 | 路由 OOD 失效 | 视 VLA 泛化 | 检索近邻 + 开放词汇 |
| 接口 | N 进程 ×N 内存 | 未知 | 共享后端 + 降级预案 + 延迟信誉工程 |

## 6. 当前最大风险（一句话）

**RAMP 案例库的规则合规性与检索键在位姿扰动下的漂移是双开门：前者若被主办方认定为「携带基准答案」则整条路线报废（须赛前书面确认），后者若检索置信度门控失效会在 5 类泛化场景同时退化——两者都只能靠「参数主干兜底 + 拒识回退」对冲，不能假设检索总可用。**

## 7. 本轮押注

**最值得押注：C1+C2+C3 打包的「接触事件 → 案例库 → 检索条件化」流水线——它同时命中实证最硬的三大瓶颈（接触校准、标签质量、每任务手工适配），数据全部公开可得、无需真机，且每一条都可独立验证、独立回滚。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 1 轮设计产物（RAMP-G1：检索增强操作策略 × 抓取接触监督 × 步骤分调度）

> 承接想法区 C1–C9。所有赛事接口事实以 github.com/unitreerobotics/unibot_submission README（检索 2027-01-01）为准；头部方案实证以 palontologist/unibot-muscle-memory（README / PROGRESS.md / MODEL.md / docs/supervisor-audit-20261222.md，检索 2027-01-01）为准。

## 0. 系统总览

**数据流（每次 get_action 调用）：**

```
obs(msgpack) → g1 形状闸 → g5 归一化闸（全局 z-score，pivot 发池化均值）
  → 指令接地（每回合 1 次，reset 时缓存）→ 任务 id + 相位结构
  → 检索器 R（FAISS-RAM 案例库）→ k=8 邻居（参考动作片段 + 观测嵌入）
  → 主干策略 π（80 万参数 looped-transformer 起步，可换 VLA）
  → chunk 候选 = (1−α)·π 输出 + α·检索先验（α 由检索置信度门控）
  → [仅闭合/释放高危时刻] 回放验证 V + GCS 接触可行性 → 保守回退
  → 调度器 S（子目标重排）→ 期望步骤分最优 chunk
  → g2 延迟闸 / g3 接触闸 / g4 接地闸 / g6 回放闸 → action dict(含 meta.token)
```

**模块表：**

| 模块 | 对应创新点 | 触发频率 | 延迟预算 |
|---|---|---|---|
| 形状/归一化闸 g1/g5 | C8 | 每步 | < 0.2 ms |
| 指令接地 | C6 | 每回合 1 次（摊销 ≈0） | < 5 ms |
| 检索器 | C3/C4 | 每步（缓存命中则 0） | 1–3 ms |
| 主干策略 π | C3 | 每 chunk | 3–5 ms（found34 同量级实测） |
| GCS 监督器 | C2 | 每步（轻量） | < 0.5 ms |
| 回放验证 V | C4 | 仅闭合/释放时刻 | ≤ 5 ms/回合摊销 |
| 子目标调度 S | C5 | 每 chunk | < 0.1 ms |

## 1. 算法伪代码

### 算法 1：RAMP 主服务（PolicyService 适配，N 端口共享后端）

```
状态：CaseBase（FAISS-RAM）、session[p] = {phase, subgoal_order, gcs_state,
      lang_emb, retrieval_cache}（按端口 p 隔离）、stats_global（池化 z-score）
输入：obs, 端口 p
 1: raw ← msgpack.decode(obs)
 2: g1.verify(raw.shape, raw.dtype, raw["meta.token"])        // 形状闸 + token
 3: x ← g5.normalize(raw, stats_global)                        // 全局 z-score；不得用逐任务归一化
 4: if session[p].lang_emb is None:                            // 指令整回合不变
 5:     session[p].lang_emb ← Enc_lang(raw.observation.language)
 6:     (task_id, conf_lang, phase_struct) ← ParaphraseKNN(lang_emb, CentroidLib32)
 7:     if conf_lang < τ_lang: task_id ← None                  // g4 拒识回退
 8: k_feat ← EncVisObjCentric(x.images.wrist ‖ x.images.high)  // 物体中心相对位姿嵌入
 9: (cases, r_conf) ← CaseBase.search(lang_emb, k_feat, session[p].phase, k=8)
10: a_cand ← π_main(x, cases.tokens)                           // 检索条件化主干
11: a_prior ← SoftmaxMix(cases.actions, T=τ_s)
12: α ← σ(r_conf − τ_r);  a_cand ← (1−α)·a_cand + α·a_prior
13: if GCS.HighStakes(session[p]):                             // 闭合/释放时刻
14:     a_cand ← ReplayVerify(a_cand, cases, session[p].gcs_state)   // 算法 5
15: a_cand ← Scheduler.Reorder(a_cand, session[p])             // 算法 6
16: g2.verify_latency(now, p99_budget);  g3.verify_contact(a_cand, gcs_state)
17: g4.verify(conf_lang, r_conf);  g6.verify(divergence_log)
18: return {meta.token, action.left_arm, action.right_arm,
            action.left_gripper, action.right_gripper, action.pivot(pooled_mean)}
```

### 算法 2：离线建库（C1 接触事件再分割 → 相位案例库）

```
输入：32 个公开 unitreerobotics/G1_Dex1_* 数据集（LeRobot 格式）
 1: for task in Tasks32:
 2:     c_cmds ← CollectGripperCommands(task)
 3:     (τ_close, τ_open) ← TwoMeans(c_cmds).midpoint, task_open_cmd
 4:     for ep in task.episodes:
 5:         E ← CUSUM_Derivative(w(t))                          // 宽度变点
 6:         closing ← first t: c(t) > τ_close
 7:         contact ← first t>closing: (max_{i∈[1,6]}|w_{t−i}−w_t| < ε)
 8:         release ← first t>contact: c(t) < τ_close ∧ ẇ(t) > 0
 9:         lift_apex ← argmax_t z_ee(t)  (contact < lift_apex < release)
10:         phases ← {approach:[0,contact), grasp_and_lift:[contact,lift_apex),
                      place_and_release:[lift_apex,T)}
11:         if LabelConflict(phases, original_percentile) > δ: 标记 v2 重训子集
12:         for φ in phases:
13:             case ← {lang_emb, obj_centric_emb(keyframe), proprio_hist, a_fragment, φ}
14:             CaseBase.insert(case)                            // FAISS IVF-PQ
15: Baseline ← CaseBase.subgoal_base_rates()                    // 供算法 6 先验
输出：CaseBase、v2 标签、高冲突任务清单、子目标基率表
```

### 算法 3：GCS 自校准抓取监督器（C2）

```
状态：EWMA(τ_close, width_scale)；contact_clf（腕图 + w,c → p_contact）
输入：每步 (w, c, wrist_img)
 1: if 回合内样本 < K: τ_close ← TwoMeans(滑动窗 c_cmds); else τ_close ← EWMA 更新
 2: p ← contact_clf(wrist_img, w, c)
 3: if c > τ_close ∧ stall(w, 6 帧, ε) ∧ p > τ_p: state ← CONTACT_VERIFIED
 4: if state == CONTACT_VERIFIED ∧ w_drift > θ: state ← SLIP → 触发再抓（regrasp）
 5: if c > τ_close ∧ ¬stall 超 max_stall: raise g3（禁止 carry，回退 approach）
 6: 无视觉流：退化宽度规则兜底（盲升级路径，found34 验证有效）
输出：state ∈ {OPEN, CLOSING, CONTACT_VERIFIED, SLIP}
```

### 算法 4：检索与条件化（C3，已并入算法 1 第 4–12 行）

键控 =（句向量，物体中心相对位姿嵌入，相位）；混合权重 α = σ(r_conf − τ_r)；r_conf 低于阈值时 α→0（纯主干），实现「检索可用则增广，不可用则无损」。

### 算法 5：chunk 回放验证（C4，检索即世界模型）

```
输入：候选 chunk a_cand, 检索 cases, GCS state
 1: f_pred ← KinematicExtrapObsEmb(a_cand, H)      // 运动学外推未来观测差分嵌入，免生成模型
 2: for case in cases[phase]: f_ref[i] ← case.next_emb
 3: d ← min_i ‖f_pred − f_ref[i]‖₂                  // 对齐分
 4: feasible ← GCS.Feasible(a_cand)                 // 接触可行性（算法 3）
 5: if d > τ_d ∨ ¬feasible: return ConservativeChunk(a_cand)   // 减速 / 提前开爪
 6: g6.log(divergence=d)
输出：放行原 chunk 或保守 chunk（双路一致才放行）
```

### 算法 6：步骤分子目标调度（C5）

```
状态：子目标集 G（每任务标注 credit_g，如 T06={30,30,40}），剩余时间预算 T_rem
 1: p_g ← Baseline[task_id][g]                       // 检索历史基率（N≥30 时 binomial 区间收窄）
 2: idx_g ← p_g·credit_g / T̂_g − λ·Coupling(g, G∖g)  // 贪心指数（背包贪心近似）
 3: G_order ← argsort_desc(idx_g)
 4: if T_rem < Σ_{g∈G} T̂_g: 仅保留前 m 个可落袋子目标（落袋为安）
输出：子目标执行顺序 → chunk 级偏好掩码（优先分配该子目标涉及臂/物体）
```

### 算法 7：六闸保险丝（继承 32 闸压缩，全部单调收缩 + 预定义降级）

| 闸 | 触发条件 | 动作（降级路径） |
|---|---|---|
| g1 形状 | dtype/shape/token 不符 | 重建默认动作（池化均值 + 开爪） |
| g2 延迟 | p99 超预算或抖动超阈 | 降 chunk 长度 → 关检索 → 关回放验证 |
| g3 接触 | 命令闭合但无宽度 stall | 禁止 carry，触发再抓 |
| g4 接地 | 指令/检索置信度低 | 拒识 task_id，回退通用主干 |
| g5 归一化 | 统计漂移检测（KL） | 冻结上版 stats_global |
| g6 回放 | 双路（策略 vs 检索）分歧 | 保守 chunk（减速/提前开爪） |

## 2. 形式化定义

**接触事件**：宽度信号 w_t，指令 c_t。任务级闭合阈值取指令分布双峰 2-means 中点 τ_close = (μ₁+μ₂)/2（found34 审计建议值域 0.7–4.4，逐任务差异 >8 倍，故必须自校准）。接触确认：

P(contact | w_{t−5:t}) = 1[ max_{i∈[1,5]} |w_{t−i} − w_t| < ε ∧ c_t > τ_close ]，持续 verified_frames = 6 帧（found34 实测有效值）。

**检索**：案例库 D = {(ℓ_i, v_i, φ_i, a_i)}，查询 q = (ℓ, v, φ)。s_i = cos(ℓ, ℓ_i) + β₁ cos(v, v_i) + β₂ 1[φ_i = φ]；Top-k 软先验 a_prior = Σ_i softmax(s_i/τ_s)·a_i；混合 a = (1−α)a_π + α·a_prior，α = σ(r_conf − τ_r)。拒识保证检索失效时 α→0，主干性能下界不受损。

**步骤分期望**：回合得分 R = Σ_g credit_g·1[g achieved]。调度问题 max E[R] s.t. Σ_g T̂_g ≤ T_rem 为背包问题，贪心指数 idx_g = p_g·credit_g/T̂_g 给出 1/2-近似界；p_g 由检索基率估计，历史回合数 N≥30 时二项置信区间半宽 ≤ 0.18。

**回放对齐分**：d = min_i ‖f_pred − f_ref^(i)‖₂（观测嵌入空间）；τ_d 在回放评测器上按 ROC 校准，目标保守回退误报率 ≤ 5%（防「验证器比策略更胆小」）。

**延迟预算**：get_action 端到端目标 p99 ≤ 8 ms（主干 3–5 ms + 检索 1–3 ms + 闸 <0.7 ms）；接地与开放词汇检测在 chunk=8 步执行期内摊销（异步触发式）。

## 3. 接口实现规格（对照官方 §1–§6）

| 项 | 建议值 | 依据 |
|---|---|---|
| control_space | `joint`（起步；ee 留作 C2 抓取先验扩展） | found34 数据/主干同构；官方两空间互斥 |
| obs_delta_indices | 语言 [0]；双腕图 [−10,−5,−2,0]；左高 [−10,−5,−2,0]；关节/ee/夹爪 [−4,−2,0]；下肢 [0] | 对齐示例策略与数据帧率 |
| image_resize | 腕 128×128、高相机 240×320 | found34 engram 同规格，减带宽 |
| action_chunk_size | 8 | found34 实测有效 |
| 部署 | 8765..8765+N−1 共享后端（算法 1 session 表隔离）；N 进程模式为降级预案 | 官方 §5 两种模式 |
| 信誉分 | p99 延迟监控 + 动作限幅去 NaN + 统计规整 | 官方 §6 |
| 归一化 | 全局 z-score（按帧数加权汇 17+ 集 stats.json）；pivot 发池化均值 | found34 MODEL.md 陷阱记录 |

## 4. 实验设计（本地回放评测器优先，真机零依赖）

**回放评测器**：以官方 `run_client` 校验器 + found34 公开的 31 回合实飞数据（found34-unibot-live-flights，CC BY 4.0，含逐帧观测/遥测/MCAP）构建离线回放：输入存档观测序列 → 重放策略动作 → 对照其步骤分事件日志（T06 子目标结构 30/30/40 可校准打分器）。

**实验任务**：
- E1 数据侧：C1 再分割标签 vs 原百分位标签 → 同一主干 BC 的验证 MAE / 回放成功率；
- E2 抓取：C2 在线自校准 vs 静态校准 → 在 found34 审计的 13 个失灵/错配任务上 verified-hold 率、误抓率；
- E3 检索：C3 开/关 → 全 32 任务回放平均步骤分；索引规模扫描（1 万/10 万/全量 case）；
- E4 验证：C4 在闭合/释放时刻的拦截收益 vs 误报率（ROC 定 τ_d）；
- E5 调度：C5 贪心指数 vs 顺序执行 → 部分分期望（T06 结构复现）；
- E6 接地：C6 留出 paraphrase 的拒识率与跨措辞鲁棒；
- E7 接口：C8 N=3 端口并发 p99 延迟与抖动 SD；
- E8 泛化：合成位姿扰动 / 物品移除 / 背景替换下的检索键漂移率与拒识兜底率。

**消融**：逐创新点关闭（C1/C2/C3/C4/C5 各一档）；α 门控与 τ_lang/τ_d/τ_r 阈值扫描；主干规模 {0.8M, 25M}（验证检索增益是否随主干变大而稀释）。

**预注册假设**：
- H1：C1 再分割使 9 个高冲突任务的相位标签一致性 ≥ 90%（现状最低 0.1%）；
- H2：C2 在 found34 审计的 13 个失灵/错配任务上恢复 verified-hold ≥ 60%；
- H3：C3 使回放器平均步骤分相对纯主干 +15%；
- H4：C5 在部分分结构任务上期望步骤分 +8%；
- H5：全链路 p99 ≤ 8 ms、抖动 SD ≤ 1.5 ms、信誉分异常动作 = 0。

**资源预算**：嵌入索引 + 训练 1×A100 × 3 天（C9 若触发另加 8×A100 × 3 天）；真机 0 小时（回放器 + 本地 stub）；人力主线 2 人 × 2 周：第 1 周 C1/C2/C6 并行 + 回放评测器搭建，第 2 周 C3/C4/C5 集成 + C8 压测。

## 5. 风险与合规表

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| 案例库合规 | 主办方认定推理期检索 = 携带基准数据 | 赛前向 challenge_support@unitree.com / Discord 书面确认；备选方案：仅检索「任务结构 + 归一化统计 + 相位边界」，不检索原始动作片段 |
| 检索键漂移 | 位姿扰动 / 背景变化 / 未见物品 | 物体中心相对位姿嵌入 + g4 拒识回退主干 |
| 反光物体接触失效 | 试管 / 药瓶 / 试剂量杯 | 宽度 stall 兜底（盲升级路径） |
| 共享后端单点故障 | 进程崩溃 / 显存溢出 | N 进程降级 + 心跳自愈 + 每端口独立 session |
| 信誉分处罚 | 延迟抖动 / 异常动作统计 | g2 降级链（关检索 → 关回放验证 → 降 chunk）优先于一切新功能 |
| 官方数据集 gated | 未登录 401 | 公开 G1_Dex1_* 子集先行（found34 已验证 17 集可汇总）；并行申请官方访问 |
| 阶段语义含糊 | FoldTowel 等连续形变任务 | 混合切分（变点 + 百分位兜底），单独评测 |

## 6. 来源清单（全部检索于 2027-01-01）

1. UniBot 官网（赛事定位 / 榜单 Coming Soon / 联系方式）：https://unibot.unitree.com
2. 提交规范与接口：https://github.com/unitreerobotics/unibot_submission
3. 头部方案全套文档：https://github.com/palontologist/unibot-muscle-memory（README / PROGRESS.md / MODEL.md / docs/supervisor-audit-20261222.md）；权重与模型卡 https://huggingface.co/palontologist/found34-muscle-memory
4. 实飞评测数据（31 回合，CC BY 4.0）：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
5. 32 任务公共数据集：https://huggingface.co/unitreerobotics （G1_Dex1_* 系列，恰 32 个）
6. 官方挑战数据集（gated，未登录 401）：https://huggingface.co/datasets/unitreerobotics/unibot-v1-challenge
7. 多样性数据集论文：HubEgo-100K，arXiv:2611.21938（2026-11-16）；https://huggingface.co/datasets/HubLabs/HubEgo-100K
8. 检索式机器人学习近作：RoboDB arXiv:2612.48582；RegICL arXiv:2612.46574
9. 基础模型参照：π0 arXiv:2410.24164；RDT-1B arXiv:2410.07864；GR00T N1 arXiv:2503.14734；AnyGrasp arXiv:2212.08333
10. 其他参赛痕迹：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora ；https://huggingface.co/guomeng0820/unibot_ee17_v1
<!-- ARTIFACT:END -->