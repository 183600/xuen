<!-- ARTIFACT:START -->
# 产物区（UniBot 主题 · 第 3 轮迭代 · 编号 0.001+ 持续；本轮检索日期均为 2026-12-23）

## 0.001 赛事情报卡片 v4（**参赛手册攻破版**）

| # | 来源 | 链接 | 本轮发现 | 状态 |
|---|---|---|---|---|
| 1 | challenges 真页 | https://unibot.unitree.com/challenges.html （真页 42KB，存于 workspace/rounds/unibot_r3_intel/challenges_r3.html；本轮晚些 GET 已回 567——**拦截是间歇性的**，r2「部分解封」结论作废） | 赛事口径：32 任务 / 32000 episodes / 169 小时数据；「得分点（满分 100）Scoring Steps」由 JS 按任务动态加载；参赛流程七步（注册→登录→提交模型→预约→本地部署→真机测试→实时榜单）；**两条飞书手册链接**；HF 合集链接 | **新证据：手册入口** |
| 2 | 主手册（飞书 docx SSR 1.1MB 提取六章全文） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 全部关键规则落地（逐条见 0.002）：评分/排名/提交节奏/部署规范/泛化配比/异常处置/开源倡议/修订权 | **新证据：黑箱解除 80%** |
| 3 | 第二文档 | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （92KB 空壳，0 text chunk，需登录态） | 疑似 FAQ/任务得分点表（手册 FAQ 段提及「本FAQ文档将持续更新」） | 未破（需登录） |
| 4 | HF 官方合集 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset （200，32 items） | **32 数据集全名单**（G1_Dex1_*），与榜单 32 任务全对上；Open Pill Bottle ↔ PourOutMedicine（r2 修正）；Wipe_Table 不在合集；单任务计分单元=10 次 | **新证据：三方闭环** |
| 5 | HF 数据集全量 | https://huggingface.co/api/datasets?author=unitreerobotics （478 个，r2 记录 52） | G1_Dex1 149（合集 32 + DiverseManip Single/DualArm 128/256 仍在 + 大量新增）、G1_WBT 291、G1_Dex3 13、Brainco 9、其他 16（Z1_Dual ×5、R1 ×5、RoboCupFootball、sim_isaaclab_usds 等）；217 个 2026-12 更新；最早 2025-01、最新 2026-12-18 | **新证据：语料池暴涨** |
| 6 | 榜单数据 diff | https://unibot.unitree.com/leaderboard_data.json （本轮 GET 567；r3 存档与 r2 逐字节一致） | 8 模型 × 32 任务无变化——无新提交、specialist 仍空（手册确认不存在该赛道） | 零变化 |
| 7 | GitHub | https://api.github.com/repos/unitreerobotics/unibot_submission | 仍 2 commits（pushed 2026-08-21）、7 stars、issue #1（conformance 套件）0 回复 | 零变化 |
| 8 | 头部模型血统（HF 逐个核实） | 见 0.003 表 | MolmoAct / wall-oss / DreamZero / Spirit / GigaBrain / GR00T 全部找到真实开源仓库；GR00T-N1.7-3B 已发布（25.7k 下载）；PI-0.5 判 openpi 系待核；DM0 无法核实 | **新证据** |
| 9 | arXiv API（https，恢复可用） | https://export.arxiv.org/api/query?search_query=cat:cs.RO+AND+abs:%22vision-language-action%22 等 | VLA 新鲜批次 6 条（AT-RoPE/PipeKV/Speak-Plan-Switch/PER/COMET/ForceSteer）；「dialogue state tracking」×cs.RO 仅 2210.09518（DRC2022 推荐，不相关）——**TOD→操作为低竞争迁移区** | 本轮新增 |
| 10 | 失败尝试 | auth_r3.js（22KB，api/login、api/logout、api/me）；feishu 第二文档；DuckDuckGo 未再试 | 得分点明细表、N 台机器人数、obs 相机布置仍需登录态或 FAQ 文档 | 待办 |

## 0.002 参赛手册关键条款速查表（本轮核心资产；出处=主手册六章全文提取，检索日 2026-12-23）

| 条款 | 手册原文（节选） | 对我方设计的影响 |
|---|---|---|
| 计分单元 | 「每个任务的单次测试将包含 10 次真机执行，其中成功次数所占比例即为该任务成功率（保留两位小数）。每次执行中，即使未成功完成任务，依然会统计过程中完成的关键步骤，记为步骤分」 | 步骤分=关键步骤计数、无时间衰减项 → r2「步骤分-时间衰减」假设作废；失败也得分 → 恢复动作即使不逆转失败也不亏 |
| 执行上限 | 「每个任务单次真机执行最大允许执行时间为 180 秒，超时记为失败」 | 榜单均值 44s ≪ 180s → **时间预算富余 4 倍**：修复/重试收益被低估，SMDP 代价 w_t 改为仅超时尾部风险；OptimalStop λ→~0 |
| 排名规则 | 「总平均成功率 > 总平均步骤分 > 提交时间」；「榜单取 32 个任务总平均成功率最高的一次作为该队伍的最终成绩」（多次提交取最优） | EvalBandit 新增「提交日历」arm；成功率方差管理（多日重跑取最优）> 单日压榨 |
| 提交节奏 | 「每支队伍每日仅可预约一个测试时段」；「计分测试（Multitasks）：单次提测须包含同一机型的全部 32 个任务」；不计分单任务调试通道（10 次/任务） | 在线探针走调试通道（10 eps/日）；θ_cal、c_switch 等高杠杆超参每日至多一组探针——离线仿真为主 |
| 赛道 | 「比赛仅设置通才模型赛道，非单模型+全任务的测试结果不会纳入排名系统」；「不得混合使用多个模型一起进行测试，但对模型类型不作限制（World Model、VLA 均可）」 | specialist 赛道不存在（榜单空列表=遗留字段）；单模型硬约束 → C14 的「选择」必须发生在同一模型内部（候选采样），不能跨模型装配 |
| 泛化配比 | 「10 次运行中包含以下 5 种泛化类型，每种类型各出现 2 次」：位置泛化 / 干扰物泛化 / 桌面背景泛化（桌布颜色、桌面纹理）/ 未见物品泛化（同类异形替换）/ 人为干扰泛化（临时改变物品位置等） | E4 变体生成器按「每任务每类型 ≥2」配额；「同一任务的不同泛化场景将在同一台真机上评测，不同任务随机分布到各台机器」 |
| 部署规范 | 评测器连入 8765 起 N 个连续端口（N 由组委会另行通知），每端口一机器人；两种方案：每端口独立 server（最稳）或共享后端转发（须并发处理+状态隔离）；参赛者只改 example_policy.py；UNIBOT_CONTROL_SPACE=joint\|ee；本地 Mock（run_client 默认 5 步校验）必须先过 | PolicyService 多实例设计（r2）合规；**策略进程内 prompt 构造属于模型内部自由度**（接口只有 obs→action）→ r2「prompt 改写合规边界」风险降级 |
| 异常处置 | 参赛方原因（网络/超时/未接入/安全终止）不补测；平台侧原因重测；「24 小时内附全程回放录像」申诉 | 每日时段珍贵 → 服务守护（systemd）+ 断线自动重连为 C10 硬指标 |
| 数据资源 | 「每支参赛队伍可获得 32 个任务的全部真机采集数据」（=HF 合集 32 数据集） | 合集 32 必下；478 池中其余分级抽样 |
| 诚信/修订 | 排行榜展示开源状态；「组委会可对计分规则进行修订并据此对全部参赛成绩重新核算」 | 无套利空间，合规优先；规则修订风险 → EvalBandit 配置全部可追溯可重算 |

## 0.003 榜单分析 v3（零变化确认 + 头部血统卡；榜单数据 = r3 存档，与 r2 逐字节一致）

**8 模型血统卡（HF 核实，检索日 2026-12-23）**：

| 排名 | 榜单模型 | 队伍 | 成功率% | 开源血统（HF 仓库，下载量） | 机制标签 |
|---|---|---|---|---|---|
| 1 | MolmoAct2 | DexHacker | 29.7 | allenai/MolmoAct-7B-D-0812（535 dl，53 likes） | ARM：感知→推理链→动作，显式中间监督 |
| 2 | WALL-OSS-0.5 | Generalist Robotics | 28.5 | x-square-robot/wall-oss-flow（995 dl；另有 wall-oss-fast） | flow VLA，开源双变体 |
| 3 | DreamZero | World Model Lab | 27.9 | GEAR-Dreams/DreamZero-DROID（2672 dl）+ DreamZero-AgiBot | 世界模型系 VLA（DROID/AgiBot 预训练） |
| 4 | Spirit-v1.5 | VLAGO | 25.9 | Spirit-AI-robotics/Spirit-v1.5（266 dl；v1.8 已出） | VLA（厂商官方，榜单直接同名） |
| 5 | DM0 | Embodied AI Institute | 23.5 | 无法核实（HF 无对应） | 未知 |
| 6 | PI-0.5 | RoboReasoner | 22.8 | physical-intelligence/fast（0 dl）；π0.5 主权重未公开 → 判 openpi 系复现，待核 | flow VLA |
| 7 | GigaBrain-0 | xembody | 22.6 | open-gigaai/GigaBrain-0-3.5B-Base（161 dl）+ GigaBrain-0.1-3.5B | 世界模型蒸馏 VLA（3.5B） |
| 8 | GR00T N1.5 | Humanoid Dynamics | 20.5 | nvidia/GR00T-N1.5-3B（2235 dl）；**N1.6/N1.7-3B 已出（N1.7 25.7k dl）** | 双系统 System1/2 |

**结构性结论（r2 两条维持 + 新增两条）**：
1. **无霸主 + 选择空间维持**：装配上界 34.0 vs 榜首 29.7（+4.3pp）；但手册「不得混合多模型」→ 该上界只能作为**同模型内候选选择的动机**（C14），不能跨模型装配——C14 的合法性由手册正式背书（候选来自同一模型的不同采样/条件）。
2. **均匀水位配方维持**：MolmoAct2 std 4.0、无短板登顶。
3. **新增：显式中间监督信号强于世界模型容量**。榜首=ARM（推理链监督）、第 2=flow VLA、第 3/7=世界模型系、第 8=双系统——在 32 任务×32k episodes 的域内，「把状态/推理显式化」比「扩隐式容量」有效；我们的低成本对应物 = C15 DST 信念头（显式状态监督以小头形式加入）。
4. **新增：头部底盘更新风险**。GR00T 已迭代到 N1.7（榜单队伍用 N1.5 排名垫底）、Spirit 已到 v1.8、GigaBrain 已到 0.1——**榜单队伍普遍落后于底座官方最新版**；E2 底座选型卡应直接用最新开源版（N1.7-3B / wall-oss-flow / MolmoAct-7B-D / GigaBrain-0.1）重评。

## 0.004 创新点清单 v4（★主推 / ○候选 / ↓降权；变化：+新增 ↑升级 =维持 ⤴扩容 ↘拆并）

**C15 DST 信念头（对话状态跟踪器）+新增 ★（本轮主推）**
- 动机：UniBot episode 是任务型对话（开场白=language、系统回合=chunk、用户回合=观测、干扰=打断），TOD 五组件中唯独 DST（对话状态跟踪）我们没有可学习实现——现有 SSG 手工状态机是它的高噪声近似；手册证实「步骤分=官方关键步骤」→ DST 标签有官方定义；榜首 MolmoAct2 证明显式状态监督赢在「无短板」。
- 机制：VLA 视觉主干（冻结）+ 轻量头（GRU 或 2 层 transformer，≤30M）：输入 o_t 特征 ⊕ 关节态 ⊕ ℓ 嵌入 ⊕ 上一步信念 b_{t-1}，输出：任务相位（离散，按任务族状态机）、得分点完成度（多标签，对齐官方得分点表）、目标物体状态（在/被持/放置/丢失）、卡死分（连续）、P_success（连续）。每 chunk 决策点更新一次，在 chunk 执行窗口（异步）完成，不占响应时钟。
- 与现有方案差异：MolmoAct2 把推理链训练进策略主干（全量 ARM 训练，成本高）；GigaBrain 把世界模型蒸馏进策略；本项「策略冻结 + 外挂信念头」，是最便宜的显式监督——且其输出是 OC-Layer 的公共上游（C14 特征 / C5 P_success / C11 SMDP 状态 / 绊线阈值统一到同一信念源）。
- 训练：官方 32 数据集 episode 自动衍生标签（相位=得分点边界；得分点完成度=事件检测器输出；失败 episode 的卡死段做负例）；登录后以官方得分点表对齐替换。损失 = 相位 CE + 得分点 BCE + 进度回归。
- 资源：标签管线（E1 里程碑库扩展）+ 训练 ~40 GPU·h（冻结主干、只训头）+ 离线评测 E9 ~30 GPU·h；推理开销 <5ms（小头），显存可忽略。
- 落地步骤：E1 标签库 → E9 离线相位准确率评测 → 接入 C14/C5/C11 三下游逐一消融 → E2 训练时改为联合训练（可选升格）。
- 风险：标签噪声（衍生里程碑≠官方得分点；缓解=保守分箱+E9 先测+官方表对齐）；分布漂移（干净 episode 训练 vs 受扰评测；缓解=干扰段负例+E4 变体入标签集）。

**C11 → SceneKeeper-DM（TOD 化重构）↑**：五层=NLU（绊线检测）+DST（C15）+Dialogue Policy（Response-SMDP）+NLG（子目标/前缀重注入，协议内自由度）+对话记忆（episode 内已试动作史）。SMDP 修正：状态=(干扰类型 × b_t.phase × b_t.stuck_bin)，动作集补入 {重定位重观测（clarification）、修复重试（repair）}；代价 w_t 改「仅超时尾部风险」（180s 预算监视器），修复类动作收益上修；切换罚 c_switch 保留。E5 承担参数拟合（P 由官方干扰段+注入统计）。

**C5 chunk 与延迟工程 修正 =**：(a) OptimalStop 的 λ 重标定→趋零（手册后 pad 决策几乎纯按成功率；E7 按「180s 预算下 k↔P_success」重跑）；(b) P_success 估计器从查表升级为 DST 输出（C15 下游）；(c) 新增 180s 预算监视器（剩余时间分档报警，防呆滞超时）；(d) 首步连续性投影、异步感知不变。

**C6 任务家族条件化 ⤴**：新增指令 paraphrase 增强（评测指令措辞未知——语言是 episode 级标量、官方措辞不可见，对措辞变体鲁棒是零成本保险）；E1 核对 HF 数据集自带指令文本后定增强幅度。

**C13 EvalBandit 修订 =**：arms 增加「提交日历」（checkpoint × 计分日分配，多次提交取最优的方差管理）；在线探针改走不计分调试通道（每日 10 eps）；其余 arms（K/λ/c_switch/resize/模板）不变但在线预算重估（离线仿真为主）。

**C7 双臂协调先验 ↘ 拆并**：语料面并入 C1（Z1_Dual ×5、DiverseManip DualArm 加权）、状态面并入 C15（双臂相位进 DST 状态机）；PER（2612.37531）留参考。理由：DST 状态机已覆盖其「先验」职能，独立模块价值降低。

**其余维持**：C1（语料 478 分级侦察：合集 32 必下、G1_WBT/Dex3/Brainco 按任务族抽样、Z1_Dual 双臂加权；DiverseManip×4 仍在——r2 结论不变）、C2（背景泛化=桌布颜色/纹理，手册口径与 COMET/Ladder 2612.37227 对齐）、C3（RL 残差，收益上修）、C9 ↓（维持）、C10（+断线重连/进程守护为硬指标，issue #1 conformance 进 CI）、C14（候选生成=对话修复动作实例化：卡死时 repair 前缀入候选组；其余不变）、C4/C8 归档为 SceneKeeper-DM 组件。

## 0.005 主推方案 v3：GenAnchor ⊕ SceneKeeper-DM ⊕ OC-Layer ⊕ EvalBandit

（v3 变化：①SceneKeeper 内嵌 C15 DST 信念头，SSG 手工状态机降级为 DST 的校验器；②SMDP 代价按手册修正；③提交日历进 EvalBandit。）

```
                    ┌───────────────────────────────────────────────────┐
                    │              PolicyService（每端口一实例）             │
 obs(多cam+state) ─▶│ ①异步感知 → SceneKeeper-DM：                        │
   （get_action 时）  │     NLU绊线 → DST信念头(b_t:相位/得分点/卡死/P_s)     │
                    │ ②Dialogue Policy：Response-SMDP 查表(b_t) → 模式      │
                    │ ③VLA 部署头：K 候选 chunk（含 repair 前缀模板组）       │
                    │   → ChunkSelector 弃权切换（特征含 b_t）               │
                    │ ④OptimalStop hold（λ≈0）+ 连续性投影 + sanitize        │
                    │ ⑤180s 预算监视器（超时尾部风险报警）                    │
                    └───────────────────────────────────────────────────┘
 训练侧：合集32数据 + 分级抽样478池 → 阶段1模仿(SSG前缀+paraphrase+序位编码评估)
          → DST 信念头(冻结主干,~40 GPU·h) → 阶段2 RL-Spice(失败课程,5泛化类型配额)
          → 阶段3蒸馏
 评测侧：预订时段 → EvalBandit(arms=T_a/K/λ/c_switch/resize/模板/checkpoint/提交日历)
          在线探针走不计分单任务调试通道（10 eps/日）
```

**TOD ↔ UniBot 映射表（SceneKeeper-DM 的设计契约）**：

| TOD 组件 | UniBot 对应物 | 实现层 |
|---|---|---|
| user 开场白 | language（episode 级标量，评测者只说一次） | 协议输入 |
| 用户回合回复 | 每回合新观测（干扰=打断/改需求） | 协议输入 |
| 系统回合 | 执行一个 chunk | 协议输出 |
| NLU | 绊线检测（打断类型识别） | SceneKeeper-DM |
| DST | C15 信念头 b_t（相位/得分点/卡死/P_success） | C15（可学习） |
| Dialogue Policy | Response-SMDP 查表 | C11（离线求解） |
| NLG | 子目标/前缀重注入（进程内自由度，手册背书） | C11 reinject |
| turn-taking | OptimalStop hold（等环境说完再接话） | C5 |
| clarification | 重定位/重观测动作 | C11 动作集 |
| repair | 恢复模式库 + repair 前缀候选 | C3/C11/C14 |
| 对话记忆 | episode 内已试动作史 → DST/Selector 特征 | C15/C14 |

**PolicyService 伪代码 v3**（metadata 与 v1 一致）：
```python
def get_action(self, obs):
    self.ssg.enqueue(obs)                          # 异步感知（不占响应时钟）
    trip = self.ssg.tripwire()                     # NLU：打断类型
    b = self.dst.update(obs, self.b_prev, lang)    # C15：信念头（含得分点完成度）
    mode = self.smdp.lookup(trip, b)               # Dialogue Policy（修正代价的查表）
    conds = self.dm.reinject(mode, b, obs)         # NLG：子目标/repair 前缀（进程内自由度）
    cands = self.model.sample_batch(obs, conds, K=4)   # 含 repair 前缀模板组
    A = self.selector.pick(cands, b, self.ssg, self.last_chunk)  # 弃权式（特征含 b）
    A = sanitize(A)
    k = self.optimal_stop.k_star(b, A, t_left)     # λ≈0；180s 预算监视器供 t_left
    A[k:] = A[k-1]
    self.b_prev, self.last_chunk = b, A
    return pack(A, self.token)
```

**SMDP 代价修正（手册后）**：
```
c(a,s) = w_f·P_fail(a,s) + c_switch·1[a≠mode(s_prev)] + w_t·Risk_timeout(t_left)
# w_t 仅在剩余时间进入尾部分档时激活（180s 预算监视器），平时 ≈0
# 修复类动作（重抓/重定位/重试）的时间成本被下调 → 更激进的恢复策略
```

## 0.006 旧主题方法学遗产（压缩维持 3 条）

1. 相位/阶段分箱稳健标准化 → 现由 C15 DST 相位分布直接承载（绊线阈值按相位分箱维持）。
2. conformal 异常门控 → 绊线阈值、弃权阈值 θ_cal、DST 卡死分阈值统一校准框架。
3. 分层竞技场 → 5 泛化类型 × 32 任务 × 4 状态簇回归矩阵；**手册配比（每任务每类型 2 次）直接作为矩阵的评测配额**。

## 0.007 实验计划（第 4 轮执行，E1–E9；排序按「先零真机成本」）

| 编号 | 实验 | 产出/判据 |
|---|---|---|
| E1 | 数据侦察 v2：合集 32 全下 + 478 池分级抽样（G1_WBT/Dex3/Brainco/Z1_Dual 各抽 2–3 盘点）；**登录后抓官方每任务得分点表 + 第二文档（FAQ）**；指令模板表、里程碑库 v0（事件衍生）与官方得分点对齐；N 台机器人数/相机布置补全 | 得分点表×32；里程碑库 v1（官方对齐）；语料配比表 |
| E9 | **C15 DST 离线可行性（新增）**：冻结主干特征 + 小头，衍生标签训练 → 相位准确率/得分点检出率 | 相位准确率 >70%（不足则降级为连续进度分）为 go |
| E5 | SceneKeeper-DM 离线回放 + Response-SMDP 参数拟合（**修正代价**：w_t 尾部化） | 误报<5% & 状态机>80% 为 go |
| E7 | OptimalStop 校准 v2（λ→0 重跑；k↔P_success 按族 + 180s 预算分档） | pad 策略表；成功损失上界 <2% 为 go |
| E8A | ChunkSelector 离线可行性（执行 chunk vs 损坏 chunk 排序/弃权检索） | top-1 命中 >85% 为 go |
| E6 | EvalBandit dry-run + **提交日历仿真**（多次提交取最优的方差收益曲线）+ conformance CI | 每 arm trials 需求；日历策略收益 >+0.5pp 为 go |
| E2 | 基线复现 v2：底座选型卡（N1.7-3B / wall-oss-flow / MolmoAct-7B-D / GigaBrain-0.1-Base 四选二小规模试训）→ 官方数据微调 | 32 任务 sim 基线；选型卡打分表 |
| E3 | 仿真复刻 spike + C12 试点（SpellRobot 字母块） | Chamfer/重投误差 go/no-go |
| E4 | 变体生成器 v2（**按手册 5 类型 × 每任务 ≥2 配额**）+ 人形干扰注入 | 干扰变体库；P(s'|s,a) 转移统计表 |
| E8B | ChunkSelector 在线回放裁决（依赖 E2） | 弃权切换净增益 >0 为 go |

## 0.008 风险与开放问题（更新）

1. **C15 标签质量（本轮新增首要风险）**：官方得分点表在登录墙后，衍生里程碑是代理标签；缓解 = 保守分箱 + E9 先测 + 登录后对齐；降级路径 = DST 只输出连续进度分。
2. **规则黑箱残余（已大幅缩小）**：得分点明细表、N 台机器人数、obs 相机布置、FAQ 文档正文——全部需要注册账号（邮件申请）后获取；把「注册并拿 Token」列为 E1 前置待办。
3. **ChunkSelector 分布漂移（r2 遗留）**：缓解不变（损坏注入负样本 + 弃权保守默认 + E8B 裁决）；手册确认单模型约束后，候选必须同模型内生成——K 候选多样性来源 = 温度/模板/repair 前缀/子目标微扰。
4. **Response-SMDP sim2real gap（r2 遗留）**：代价修正后 w_t 尾部化，对 P 估计误差更不敏感（修复动作增多）——风险下降；c_switch 仍由调试通道在线微调。
5. **语料池暴涨的侦察成本**：478 数据集全下不现实；分级抽样策略已在 E1 定义；G1_WBT 291 个的性质（SMPL 全身遥操？）待查，可能与桌面操作相关性低。
6. **底座迭代风险**：榜单队伍普遍用旧版底座（N1.5 vs 已出 N1.7）；若官方底座近期大版本发布，E2 选型卡需重跑——选型卡设计为可替换模块。
7. 承接：hold pad 记账透明化、异步感知显存并发（N 端口共享后端须并发处理——手册明言）——维持待办。
8. 已解除：specialist 赛道（确认不存在）、评分公式（已落地）、prompt 改写合规（进程内自由度）、每日提交节奏（已落地）。

## 0.009 本轮检索日志（全部一手链接；检索日期 2026-12-23）

**官网（curl，浏览器 UA GET）**：
- 本轮主尝试：/ 、/leaderboard.html、/leaderboard_data.json、/challenges.html、/runs.html → **全部 567**（7351B EdgeOne 壳页）——拦截间歇性，r2「部分解封」作废。
- 本日早窗口存档（workspace/rounds/unibot_r3_intel/，notes.txt 记录）：challenges_r3.html（42KB 真页：32 任务/32000 eps/169h、参赛七步、两条飞书链接、HF 合集链接）、runs_r3.html（13KB 真页：Runs「即将发布 Coming Soon」——**评测视频将公开**，未来可挖失败模式，记为数据源储备）、unibot_home/lb_r3.html、auth_r3.js（22KB：api/login|logout|me）、leaderboard_data_r3.json（与 r2 逐字节一致）。

**参赛手册（主战场）**：
- 主手册 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （curl -L → 200，1.13MB SSR；从 `"text":{"0":"..."}` JSON 块提取 187 行正文，六章完整）——评分/排名/提交节奏/部署/泛化配比/异常/开源/修订权全部落地（0.002）。
- 第二文档 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （curl -L → 200，92KB，0 text chunk——需登录态，未破）。
- 手册内嵌两个「可参考：」链接（每任务得分点、每任务泛化设定）在 SSR 中为 bitmark 内链，匿名态无法解析——列 E1 登录后抓取。

**GitHub（api.github.com）**：repo 元数据（pushed 2026-08-21、7 stars、1 open issue）与 issues 列表（仅 #1，0 comments）——零变化。

**HuggingFace**：
- 合集 https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset → 200，32 items 全名单（0.001-4）。
- 全量 https://huggingface.co/api/datasets?author=unitreerobotics → 478 个（149 G1_Dex1 含 DiverseManip×4、291 G1_WBT、13 G1_Dex3、9 Brainco、16 其他含 Z1_Dual×5/R1×5/RoboCupFootball/sim_isaaclab_usds）；217 个 2026-12 更新。
- 数据集搜索：DiverseManip → 4 个官方 + 1 fork（均在，r2 结论不变）；Wipe_Table → 官方命名空间无（合集外数据，维持不押注）。
- 模型搜索：MolmoAct（allenai/MolmoAct-7B-D-0812 等 6 仓）、WALL-OSS（x-square-robot/wall-oss-flow 995dl + wall-oss-fast）、DreamZero（GEAR-Dreams/DreamZero-DROID 2672dl + AgiBot）、GigaBrain（open-gigaai/GigaBrain-0-3.5B-Base + 0.1-3.5B）、GR00T（N1.7-3B 25.7k dl、N1.6、N1.5-3B 2235dl、N1-2B、GR00T-H）、Spirit（Spirit-AI-robotics/Spirit-v1.5 266dl + v1.8-Franka/Moz1）、physical-intelligence（fast、libero 等——π0.5 主权重未公开，PI-0.5 判 openpi 系待核）；DM0 搜索无果（无法核实）。

**arXiv（API 本轮恢复：http 301 → https + -L 成功）**：
- cat:cs.RO AND abs:"vision-language-action"（按提交日降序 6 条）：2612.37738 AT-RoPE（r2 已录，列表页顶部再命中）、2612.37657 PipeKV（r2 已录）、**2612.37610 Speak, Plan, Switch（演化用户指令的交互代理 harness——本轮从「仅标题判读」升格为 SceneKeeper-DM 参照文献）**、2612.37531 PER（r2 已录）、2612.37227 COMET/Ladder（r2 已录）、2612.37085 ForceSteer（力觉引导 VLA RL——UniBot 无力觉通道，仅记录）。
- all:"dialogue state tracking" AND cat:cs.RO → 仅 2210.09518（DRC2022 旅行推荐，不相关）；abs:"task-oriented dialogue" AND cat:cs.RO → 仅 2210.09746（参与感，不相关）——**TOD→操作迁移无先例竞争，确认低竞争区**。
- cs.RO recent 列表页（98KB）本轮无 dialogue/VLA 新增命中。

**失败尝试**：feishu 第二文档（0 text chunk，登录墙）；手册内嵌 bitmark 链接（匿名不可解析）；http://export.arxiv.org（301，改 https 解决——记入方法论）。

**本轮一句话押注**：最值得押注的创新点 = **C15 DST 信念头 + SceneKeeper-DM**——手册证实「步骤分=官方关键步骤」使对话状态有官方标签定义，榜首 MolmoAct2 证明显式状态监督赢在无短板，TOD×cs.RO 无先例竞争，E9 零真机成本即可 go/no-go，且它是 OC-Layer 三件套（C14/C5/C11）的公共上游——深化而非推翻 r2 的主推。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 主题 第 3 轮（灵感词：对话管理 / 视觉语言动作模型 ×2）

> 检索日期：2026-12-23。承接第 2 轮（C1–C14 清单、OC-Layer、榜单基线），工作方式不变：先核实 → 翻译灵感词 → 深化/修剪 C 清单（不推倒重来）→ 主推方案 v3 与第 4 轮实验计划。本轮最大事件：**参赛手册全文攻破**（飞书 SSR 抓取成功，评分/排名/提交节奏/部署规范全部落地）+ 官方 32 数据集合集闭环 + 官方 HF 语料从 52 暴涨至 478。手册带来的评分事实（180s 上限、步骤分=关键步骤计数、多次提交取最优）直接修正了 OC-Layer 的代价函数——这是比灵感词本身更大的增量。

## 一、先核实：本轮六个情报状态变化（证据见产物区 0.001 / 0.002 / 0.010）

1. **参赛手册攻破（最高优先黑箱解除 80%）。** 拦截是间歇性的：本轮官网 GET 全量回到 567（上轮「部分解封」结论作废），但本日早些的抓取窗口里 challenges.html 真页（42KB）已被存入 workspace/rounds/unibot_r3_intel/，页面暴露两条飞书手册链接；主手册 docx（SSR 1.1MB）提取出六章全文，第二文档（92KB）仍空壳（需登录态）。评分公式、排名规则、提交流程、部署规范、泛化配比、异常处置全部落地（逐条见产物区 0.002）。**仍未破**：每任务得分点明细表（在登录墙后/第二文档）、N 台机器人数、obs 相机确切布置。
2. **评分事实颠覆 r2 的一个核心假设。** 手册原文：每任务 10 次执行、每次不同泛化设定（5 类各 2 次）；失败也计步骤分（=过程中完成的关键步骤计数）；单次执行上限 **180 秒**；排名 = 总平均成功率 → 总平均步骤分 → 提交时间；**可多次提交、取总平均成功率最高的一次**；每日仅可预约一个测试时段；另有不计分单任务调试通道。→ r2 的「步骤分-时间衰减」假设**作废**（步骤分无时间项）；榜单平均时长 44s ≪ 180s → **时间预算富余 4 倍，修复/重试动作的收益被系统性低估**——这直接改写 OC-Layer 代价函数（见二）。
3. **任务-数据-榜单三方闭环 + 两处 r2 修正。** 官方 HF 合集「UniBot-V1 Challenge Dataset」恰好 32 个数据集，与榜单 32 任务全对上；**「Open Pill Bottle」↔ PourOutMedicine**（r2「无数据集」结论修正——展示名强调开瓶、数据集名强调倒药，同一任务）；**Wipe_Table 不在合集**（场外数据定位确认，不押注维持）；specialist 赛道**确认不存在**（手册：「比赛仅设置通才模型赛道」——榜单 JSON 空列表为遗留字段，风险表删除该项）。
4. **官方语料池暴涨 9 倍。** author=unitreerobotics 现有 **478 个数据集**（r2 记录 52）：G1_Dex1 149（榜单 32 + DiverseManip×4 仍在 + 大量新增任务）、G1_WBT 291、G1_Dex3 13、Brainco 9、其他 16（Z1 双臂 ×5、R1 ×5、RoboCup、isaac sim 等），其中 217 个在 2026-12 更新过——官方在持续放量。E1 侦察池按「合集 32 必下、其余按任务族抽样」分级，防成本失控。
5. **榜单零变化 + 头部血统全部核实。** leaderboard_data.json 与 r2 存档逐字节一致（无新提交）；8 队模型血统在 HF 全部找到真实开源对应（MolmoAct-7B-D、wall-oss-flow、DreamZero-DROID、Spirit-v1.5、GigaBrain-0-3.5B-Base、GR00T-N1.5-3B——且 **N1.7-3B 已发布、25.7k 下载**；PI-0.5 判为 openpi 系待核、DM0 无法核实），头部方案分析升级见产物区 0.003。
6. **GitHub 零变化**（2 commits、pushed 2026-08-21、issue #1 conformance 套件零回复）；arXiv API 本轮恢复可用（https+跟随重定向），「对话管理×cs.RO」仅 1 条不相关旧文（2210.09518）——**对话管理→操作迁移是低竞争区**，无先例要绕开，也无对手在做。

## 二、灵感词翻译：从词到结构性缺口

- **对话管理 → 「UniBot episode 就是一场任务型对话（TOD over Actions），而我们还没有对话状态跟踪器。」** 逐项映射：user 开场白 = episode 级 language 标量（评测者只说一次话）；系统每回合 = 执行一个 chunk；用户的「回复」 = 每回合新观测（干扰 = 打断/改需求/放障碍）；**NLU** = 绊线检测（识别打断类型）；**DST（对话状态跟踪）** = 任务相位/得分点完成度/物体状态的信念跟踪——**我们目前的版本是 SSG 手工状态机，无学习成分（→ C15 主新增）**；**Dialogue Policy** = Response-SMDP（r2 已建，本轮接上 DST 信念状态）；**NLG** = 子目标/前缀重注入；**turn-taking（等对方说完再接话）** = OptimalStop hold 的另一种正当化；**clarification（澄清）** = 主动重定位/重观测动作；**repair（修复策略）** = 恢复模式库；**对话记忆** = episode 内已试动作史进 DST/选择器特征。TOD 组件全部有对应物，缺的只是「可学习的 DST」这一块——手工状态机是它的高噪声近似。**合规结论（手册后）**：接口只有 obs→action、参赛者只改 example_policy.py、模型类型不限 → 策略进程内如何构造/改写 prompt 属于模型内部自由度，r2 挂着的「prompt 改写合规边界」风险降级为低（真实硬约束只有：单模型、端口状态隔离、180s、每日一时段）。
- **VLA ×2（重复出现）→ 循环在提示回到模型本体，但榜单事实决定了只做「小切口」不重建。** 头部血统与名次的启示（产物区 0.003）：①榜首 MolmoAct2 ← AI2 MolmoAct-7B（ARM：感知→推理链→动作的**显式中间监督**），赢在「无短板」；②世界模型系（DreamZero 第 3、GigaBrain-0 第 7）未兑现「模型即仿真」；③双系统（GR00T N1.5 第 8）垫底——**32 任务 × 32k episodes 的域内，显式状态监督 > 隐式世界模型容量**。我们买不起 ARM 式全量推理链训练，但 DST 信念头是它的最便宜替代（冻结主干 + 小头 + 自动标签），方向与榜首信号一致。另两个小切口：C6 指令 paraphrase（评测指令措辞未知，免费保险）、C14 候选生成 = 对话修复动作的实例化。明确不做：世界模型主干（C9 维持 ↓）、推倒重训大 VLA、ARM 式长推理链部署（延迟不允许，DST 代理）。
- **手册三处修正直接改写 OC-Layer（本轮最重要的策略更新）：**
  (a) **代价函数**：180s 上限 + 步骤分无时间项 → SMDP 代价 w_t 从「每秒罚」改为「仅超时尾部风险」（预算监视器按剩余时间查表）；修复动作（重抓/重定位/重试）收益上调 → C3/C11 期望增益上修；OptimalStop 的 λ → 接近 0（pad 决策几乎纯按成功率），hold 更长、弃权更保守。
  (b) **评测配比已知**：每任务 10 次 × 5 泛化类型各 2 次 → 仿真变体生成器按「每任务每类型 ≥2 场景变体」配额生产（E4 配额表），训练分布与评测分布对齐；DST/SMDP 状态分布也按 5 类型均衡校准。
  (c) **提交节奏已知**：每日 1 时段 + 多次提交取最优 + 不计分单任务通道（10 episodes/次）→ EvalBandit 在线预算重估：计分日 = 32 任务 × 10 = 320 episodes 全量（成绩取最优），调试日 = 单任务 10 episodes 探针 → 在线只校准高杠杆超参（θ_cal、c_switch），其余离线仿真定；新增「提交日历」决策（哪些 checkpoint 上计分日）。

## 三、C 清单深化与修剪（v4）

1. **+C15 DST 信念头 ★（对话管理落地件，本轮主推）**：VLA 视觉主干冻结 + 轻量头（GRU/2 层 transformer，≤30M）预测任务相位、官方得分点完成度、目标物体状态、卡死分、成功概率；标签源 = E1 事件衍生里程碑库（先行）+ 官方每任务得分点表（登录后替换对齐，手册 4.2 明言步骤分=关键步骤，标签有官方定义）；一个信念状态喂四个下游（C14 特征、C5 k* 表、C11 SMDP 状态、绊线阈值），把 OC-Layer 三套手工特征统一为学出来的信念。
2. **C11 重构为 SceneKeeper-DM ★↑**：TOD 组件化（NLU/DST/policy/NLG 五层，DST 由 C15 供给）；SMDP 代价修正（w_t 尾部化）；clarification→重定位、repair→恢复模式库正式入动作集；C4/C8 由「↗ 并入」转正式组件归档。
3. **C5 修正 ★=**：λ 重标定（时间罚趋零）、pad 决策以 DST 的 P_success 为主、新增 180s 预算监视器（防超时呆滞）。
4. **C6 扩容 ○↑**：指令 paraphrase 增强（训练侧措辞鲁棒）；HF 数据集自带指令文本待 E1 核对。
5. **C7 拆并 ↘**：双臂协调先验不再单列——语料面并入 C1（Z1_Dual/DiverseManip DualArm 加权）、状态面并入 C15（双臂相位状态进 DST）；PER（2612.37531）留作参考。
6. **C13 修订 ★=**：arms 增加「提交日历」（checkpoint × 计分日分配）；在线探针改走不计分调试通道。
7. **其余维持**：C1（语料池 478 分级侦察）、C2（背景泛化=桌布颜色/纹理，手册口径与 COMET 对齐）、C3（收益上修）、C9 ↓、C10/C14 不变。**净变化：+1 新增、1 重构、1 修正、1 扩容、1 拆并、 specialist 风险删除。**

## 四、本轮最大风险（一句话）

C15 的标签质量：官方得分点表在登录墙后，E1 先用「观测事件衍生里程碑」（自动、噪声可控）训练 DST，登录后用官方得分点对齐替换；若衍生标签在 E9 离线评测中相位准确率 <70%，降级方案 = DST 只输出连续进度分（回归）不输出离散相位，下游特征照常可用。

## 五、一句话押注

**本轮最值得押注：C15 DST 信念头 + SceneKeeper-DM——把「对话管理」的信念状态做成 VLA 上最便宜的可学习模块，统一 OC-Layer 三件套的特征来源**：手册证实步骤分=官方关键步骤（DST 标签有官方定义）、榜首 MolmoAct2 证明显式状态监督赢在「无短板」、TOD×cs.RO 无先例竞争，且 E9 零真机成本即可 go/no-go。
<!-- IDEA:END -->
