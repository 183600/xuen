<!-- ARTIFACT:START -->
# 产物区 · R6 UniBot-V1 方案 v7 · 新循环第 1 轮（继承 v6）· 2026-12-20 · 灵感词：**预训练 / 人机协作 / 视觉定位**

> 继承说明：保留 v6 的 C0–C20 台账、安全纪律与实验体系。本轮官方排行榜 JSON 首次出现 8 个真实模型（榜首 29.7%），据此重排优先级：新增 C21–C26；**主押注从 C18 切换到 C22 POM + C23 HAIR 组成的 GMRH 监督层**；C24 作为接触密集任务的定点补强；C19/C20 降为 P2；C25 因 A6、算力与本体不匹配而归档。所有外部信息标注来源与检索日期（2026-12-20）。

## 0. 结论先行

1. **排行榜已从“占位”变为可分析数据（页面仍有残留）**：`leaderboard_data.json` 现有 8 个通才模型 × 32 任务；榜首 MolmoAct2/DexHacker 29.7% 成功、39.0 步骤分；WALL-OSS-0.5 28.5%、DreamZero 27.9%；末位 GR00T N1.5 20.5%。`leaderboard.html` 表头已显示 “Ranking · Live”，但表格仍写“即将发布 Coming Soon”；本轮以 JSON 为分析对象，待页面完全更新后复核。[S1][S2]
2. **“不到 30%”是真实天花板，且不是单一原因**：8 模型平均成功率 20.5–29.7%，步骤分/成功率均值约 1.34；模型间任务成功率平均相关仅 0.0975，task×model 交互方差占 60.2%，per-task oracle 仅比最佳单模型高 4.26pp——失败高度任务特异，靠“换更大模型 / 任务路由 / 集成”收益有限。[S1][S3]
3. **延迟不是本轮最显眼的杠杆**：8 模型平均 episode 时长 43.74–45.19s（总均值 44.4s），任务级“时长-成功率”相关仅 0.039；没有证据表明跑得快的模型得分更高。C19 保留为待 E12 验证的工程项，降为 P2，不再作为主押注的一部分。
4. **最低分任务集中在接触密集/精细定位与杂乱场景**：Plug In Ethernet 均值 17.7%、Unlock 20.1%、Spell robot 21.8%、Organize Stationery 22.5%、Open Pill Bottle 22.7%、Hang the Cup 22.9%、Pick Out Battery 23.3%、Zip Up 23.4%。这直接支撑 **C24（最后厘米视觉伺服）** 与 **C22（对象级持久记忆/重定位）**。[S1]
5. **人机协作有强证据但现有策略几乎不做**：Tripwire 真机 π0.5 单独在“人挡路 / 人移走目标”下 0–1/10，训练-free harness 把 mug 提升到 6/10（挡路）和 5/10（移走）、towel 7/7；HARP-Bench 最佳学习策略仅 0.19，恢复类失败占 60–66%、碰撞占 22–27%。UniBot 五泛化轴含“人为干扰”，因此 **C23 HAIR** 是低成本、正交的补强。[S4][S5]
6. **视觉定位/记忆有可迁移的强证据**：MolmoSpaces-CommonSense 中所有通才策略 object permanence ≈0%，5+ 干扰物使成功率下降 >50%；Ledger 外部对象账本把 Permanence 从 56.2% 提到 86.7%；WholeBodyMem 在 Unitree G1 真机从 36.7% 提到 88.3%；RoboStream 用 training-free 几何锚定在真实积木任务 44.4% vs 11.1%。这支撑 **C22**，并说明“外部记忆 + 重定位”不必重训大模型。[S6][S7][S8][S9]
7. **预训练证据很强，但不能照搬**：EgoScale 用 20,854h 人类第一视角视频得到 log-linear scaling、相对无预训练 +54–55%；但它是外部数据、20k 小时量级、22-DoF 手，与 UniBot 的 A6 规则、算力、1-DoF 夹爪不匹配。本轮只把预训练作为 **C21 AWM-PT / C26 CrossView-Cal** 的小规模支撑（官方 169.28h 上的辅助目标/跨视角预测），不押“堆人类视频”。[S10]
8. **本轮主押注：C22 + C23 = GMRH（Grounded Memory & Recovery Harness，定位-记忆-恢复监督层）**。它包在任意基座策略外面：用 4 路相机维护对象级持久记忆与目标重定位，检测人进入/移动目标时暂停-重定位-续作；用 C18/C14 的相位信号决定何时干预；用 C15/C17v2 保证动作合法与 N 端口隔离；不改基座权重也能先验证。C24 对 Plug/Unlock/Zip 等最后厘米做视觉伺服；C21/C26 只在有训练窗口时做支撑。
9. **剪枝/降级**：C18 从主押注降为 P1 相位信号（仍有用，但不再承担“提分主引擎”）；C19 降 P2；C20 降 P2（小 pilot）；C25 归档（A6/算力/本体不匹配）；C6/C7/C9/C10/C16 维持 P2；C0/C13/C15/C17v2 维持 P0。
10. **硬事实与未决点**：官方数据 33,276 eps / 18,282,246 帧 / 169.28h @30fps；32 任务；N 端口参数化；A2 相机映射、A6 外部数据/权重、A18 `score_steps`、A20 阻塞语义、A21 人为干扰条件语义（是否罚碰撞/允许暂停）、A22 是否提供深度/标定，均未关闭。任何新机制未过门槛只留日志，不影响动作合法性。

## 1. 本轮事实核查（2026-12-20）

### 1.1 排行榜：从占位到真实数据

来源：`https://unibot.unitree.com/leaderboard_data.json`（2026-12-20 抓取；`generated_from: gen_leaderboard.py`；8 模型 × 32 任务）。页面：`https://unibot.unitree.com/leaderboard.html`（表头 “Ranking · Live”，表格仍 “即将发布 Coming Soon”）、`https://unibot.unitree.com/challenges.html`（模板，数据“加载中”）。[S1][S2]

| 排名 | 模型 | 团队 | 平均成功率 | 步骤分 | 平均时长 |
|---:|---|---|---:|---:|---:|
| 1 | MolmoAct2 | DexHacker | 29.7 | 39.0 | 44.02s |
| 2 | WALL-OSS-0.5 | Generalist Robotics | 28.5 | 38.9 | 43.74s |
| 3 | DreamZero | World Model Lab | 27.9 | 37.9 | 44.59s |
| 4 | Spirit-v1.5 | VLAGO | 25.9 | 34.4 | 45.19s |
| 5 | DM0 | Embodied AI Institute | 23.5 | 31.7 | 45.11s |
| 6 | PI-0.5 | RoboReasoner | 22.8 | 30.6 | 43.88s |
| 7 | GigaBrain-0 | xembody | 22.6 | 29.5 | 43.76s |
| 8 | GR00T N1.5 | Humanoid Dynamics | 20.5 | 28.1 | 44.71s |

- 32 个任务名与 JSON `tasks` 完全一致；`specialist` 为空；所有模型 `is_multitask: true`。
- 与 v6 的差异：v6 时官方榜仍是“即将公开/占位”；本轮第一次有真实模型与任务级数字。这是本轮重排优先级的核心依据。
- 解释边界：JSON 只有任务级聚合，没有 5 类 condition 的分解、没有 CI/样本数；不能把任务均值差直接当作机制优劣。页面表格仍为占位，引用时需注明“JSON 数据源”。

### 1.2 排行榜统计分析（8 模型 × 32 任务）

本地复算与缓存：`exp/r16/leaderboard_analysis.json`、`exp/r17/leaderboard_analysis_v2.json`（基于 S1；2026-12-20）。[S3]

- **一致性**：报告均值与任务级重算均值最大差 0.0009pp，数据自洽。
- **方差分解**：task 16.4% / model 23.3% / interaction 60.2%；模型间平均相关 0.0975（最低 -0.208，最高 0.353）。→ 失败主要是“某模型在某任务上的特异性”，不是普遍难度或普遍模型强弱。
- **Oracle 路由**：per-task 最佳模型平均 33.96%，仅比最佳单模型 29.7% 高 4.26pp；per-task 最差平均 16.03%，跨模型平均 25.17%。→ 任务条件路由/集成的理论上限有限，且测试时只有单个提交模型。
- **步骤分**：模型级 step/success 1.305–1.371（均值 1.341），任务级中位 1.346；步骤分基本是成功率的线性放大，未提供独立的“过程质量”信号。
- **时长**：模型均值 43.74–45.19s，任务均值 29.3–59.7s；任务级时长-成功率相关 0.039。→ 时长主要由任务/终止条件决定，不是速度差异；不能从榜单证明“延迟是主要瓶颈”，但也不能排除 per-chunk 阻塞（A20）。
- **低分任务（8 模型均值）**：Plug In Ethernet 17.73、Unlock 20.11、Spell robot 21.82、Organize Stationery 22.47、Open Pill Bottle 22.73、Hang the Cup 22.95、Pick Out Battery 23.31、Zip Up 23.39、Pack Phone 23.88、Fold Towel 24.08。
- **高分任务**：Stack Cups 30.32、Conveyor Food Sorting 29.12、Paper Cup Stacking 28.05、Place Photo Frames 27.98、Store Earphones 27.88、Fruit Basket Collection 27.79、Remove Pinned Note 27.30、Color Arrangement 27.12。
- **任务内跨度**：Hang the Cup 9.03–38.43（spread 29.4pp）、Remove Pinned Note 13.31–40.28（27.0pp）、Place Photo Frames 17.57–42.0（24.4pp）、Organize Stationery 9.09–33.06（24.0pp）——同一任务上模型差异极大，说明“任务×模型”匹配与失败模式比平均能力更重要。

### 1.3 人机协作证据

- **Tripwire**（arXiv 2611.27182，v3 2026-12-03）[S4]：training-free、event-driven harness；tripwire 是轻量、有状态的 Python 程序，可在策略执行中查询小 VLM（定位人、测距）、决定继续/中断；中断时先 hold 再唤醒 agent。真机 π0.5（mug/towel 各 10 setups）：policy alone 5/10、0/10（block）、0–1/10（move target）；agentic harness 6/10、0/10、2–3/10；TRIP 6/10、6/10、5/10（mug），towel 7/7/7。→ 关键不是“更频繁调用大模型”，而是**在执行中插入轻量中断条件 + 安全 hold + 事后重规划**。
- **HARP-Bench**（arXiv 2611.11123，2026-11-08）[S5]：37 任务、4 类 human-present 条件（Cueing/Contribution/Interruption/Co-presence）；最佳学习策略 π0 仅 0.19，ACT 0.10、DP 0.09、SmolVLA 0.06；失败中 Manipulation/recovery 60–66%、Collision 22–27%；匹配的 human-present 训练数据把 ACT 从 0.10 提到 0.15（真机 Contribution 0.13→0.33，Interruption 仍 0）。→ 人机条件需要专门数据/机制；训练-free 的安全/恢复层可以先用。
- **对 UniBot 的含义**：官方五轴含“人为干扰”，但 JSON 不分解；我们不知道评测是否罚碰撞、人是否会移动目标、是否允许暂停。C23 先做“检测-暂停-重定位-续作”的最小闭环，并用 A21 向官方确认语义；若评测的人为干扰只是“人在旁边走动”，C23 的收益会下降，但仍可作安全层。

### 1.4 视觉定位/记忆证据

- **MolmoSpaces-CommonSense**（arXiv 2610.41377，2026-10-30）[S6]：8 个任务、5 个通才策略；所有策略 object permanence ≈0%（≤0.3%），containment 0%，5+ 干扰物成功率下降 >50%；高杂乱下“抓错干扰物”几乎解释了全部下降；模块化记忆基线（Gemini Robotics ER 1.6 + CAP）28.2% vs random 17.3%。→ 单帧 VLA 没有对象恒存；外部记忆/重定位有空间。
- **Ledger**（arXiv 2609.34554，2026-09-28）[S7]：对象账本（SAM3 跟踪 + 文本描述 + 停留区间 + 覆盖时间）通过语言子目标喂给 π0.5；Permanence 86.7% vs MemER 56.2%，Reference 60.7% vs 40.3%；结论是“长期对象记忆应放在策略外，短时感知记忆可留在策略内”。
- **WholeBodyMem**（arXiv 2610.31166，2026-10-22）[S8]：Unitree G1（29 DoF、Dex3、头戴 D435）上的对象引导感知记忆；HuMeGo 6 仿真 + 6 真机任务；真机 36.7%→88.3%（22/60→53/60），仿真 29.1%→72.6%。→ 与 UniBot 同本体家族，说明 G1 上的对象记忆可行；但它是全身体操/头部相机，UniBot 是桌面双臂，需简化。
- **RoboStream**（arXiv 2603.12939，ECCV 2026）[S9]：training-free 几何锚定 + 因果时空图；RLBench 90.5%，真实积木 44.4% vs SoFar/VoxPoser 11.1%；需要 RGB-D。→ 几何锚定 + 持久对象身份是核心，深度是加分项；UniBot 若无深度，可用 2D 拓扑记忆 + 腕部视角替代。
- **视觉伺服**（ICRA 2026 [S11]；DDCLS 2026 [S12]；SkilledVLA [S19]）：LLM 引导的立体自适应视觉伺服在 peg-in-hole 上平均 >90%、稳态误差 1.8–2.8 px；coarse-to-fine（YOLOv8+ICP+平面视觉伺服+螺旋搜索）在 0.5/1.0mm 间隙下 100%；SkilledVLA 把经典技能（含插入）作为 VLA 的辅助分类/目标头。→ 对 Plug/Unlock/Zip/Syringe 这类“最后厘米”任务，视觉伺服是成熟且可解释的补强；UniBot 无六维力，位置控制下更难，但图像空间伺服仍可做。

### 1.5 预训练证据与边界

- **EgoScale**（arXiv 2602.16710，2026-02-18）[S10]：20,854h egocentric human video、22-DoF hand、log-linear scaling（L=0.024-0.003 ln D，R²=0.9983）、相对无预训练 +54–55%、可迁移到低 DoF 手；但需要外部人类视频、巨大算力、手部重定向。
- **头部模型路线**：MolmoAct2（自适应 depth token + flow-matching action expert）[S13]、WALL-OSS-0.5（4B、20+ 具身、梯度桥接预训练）[S14]、DreamZero（14B World Action Model、视频扩散、7Hz、human video transfer +42%）[S15]、Spirit-v1.5（Qwen3-VL-4B+DiT）、DM0（2B 具身原生 + spatial CoT）、GigaBrain-0（world-model 生成数据 + RGBD + CoT）[S16]。
- **结论**：顶级模型都在“大规模预训练/世界模型/数据生成”上重投入，我们无法在同等算力上赢；可做的是**用官方数据做小规模辅助预训练/跨视角表示**（C21/C26），把“预训练”转化为对定位/记忆/泛化的支撑，而不是主押注。EgoScale 式人类视频路线因 A6/算力/本体不匹配，归档为 C25。

## 2. 本轮剪枝与优先级调整（v7 vs v6）

| v6 项 | v7 处理 | 理由 |
|---|---|---|
| C18 LiteSkill Router（主押注） | **降为 P1 相位信号** | 排行榜时长/相关性数据削弱“编排延迟是主瓶颈”；人机/对象恢复证据更强；C18 仍为 C22/C23/C24 提供相位/触发信号，但不再单独承担提分。 |
| C19 LADR（P0） | **降为 P2** | 8 模型时长 44s、与成功率相关 0.039；先做 E12，只有实测阻塞才投入；不进入主押注。 |
| C20 RDDR（P1） | **降为 P2** | 真机增强仍有价值，但算力/收益不确定；只保留 6 任务小 pilot，不占主线。 |
| C25 Human2Robot 预训练（新增） | **归档（P3/watch）** | A6 外部数据未确认、20k 小时算力不可得、22-DoF 手 vs 1-DoF 夹爪；保留为观察项，不在本轮投入。 |
| C22/C23/C24（新增） | **P0** | 直接对应最低分任务与五泛化轴；训练-free 可先验证，模型无关。 |
| C21/C26（新增） | **P1** | 预训练/跨视角是支撑项；只在有训练窗口和 A6 允许时做小规模实验。 |
| C17v2/C15/C0/C13 | **维持 P0** | 零错服务壳与数据预算仍是基础。 |
| C3/C4/C5/C8/C14 | **维持 P1（C14 可升 P0 作为相位信号）** | 与 C22/C23/C24 的触发/安全相关。 |
| C6/C7/C9/C10/C16 | **维持 P2** | 无新证据；不分散主线。 |

## 3. 全量创新点台账 v7（C0–C26）

### 3.1 继承与更新（C0–C20）

> 规则不变：每项保留“动机/差异/技术可行性/资源/落地步骤/风险与回退”。本轮只改优先级与依赖，不重写已验证部分。

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C0 协议适配** P0 | 接口小错即零分 | 只做协议语义层，不改模型 | README + 示例可复刻 | CPU | 冻结 schema → PV-A' → E17 | A1/A2/A8 未决；回退：joint 保守输出 + 官方邮件确认 |
| **C1 多时域 chunk 动作头** P1 | 整块执行降低边界误差 | 联合预测多 horizon 动作 | 公开 VLA/flow matching 可行 | 1–2 GPU；官方数据 | pilot 6 任务 → E1 选 T_a/λ_h | 延迟/误差；回退：固定 T_a=16 单 horizon |
| **C2 延迟/批处理** P2（并入 C19/N-PIS） | 同步调用下延迟吞噬占空比 | 先量测再共享微批/缓存 | 工程成熟 | CPU/GPU profiling | E12 压测 → C19 接入 | batch 过大/抖动；回退：逐端口单请求 |
| **C3 verifier** P1 | 候选间选更可能成功者 | C14 门控的候选筛选 | PV-B 离线排序可先验证 | GPU；PV-B 数据 | E2 AUC；高置信跳过 | 代理分布偏；回退：N=1/固定基线 |
| **C4 边界监控** P1 | 检测阶段切换/失败 | 前后观测+动作预测边界 | PV-B 可做 | GPU/CPU | E3 标定 FPR/AUC | 误报/漏报；回退：日志 only |
| **C5 动作空间** P1 | joint/ee 语义安全 | 仅在 A8 验证后启用 ee | 官方接口支持 | debug/邮件 | 先 joint；debug 验证 ee | 误读零分；回退：永久 joint |
| **C6 检索** P2 | 复用相似成功动作/技能 | latent top-k 检索 | 数据索引可构建 | CPU/内存 | 主押注后可选 E4 | 分布偏移/延迟；回退：不启用 |
| **C7 恢复对** P2 | 成功演示缺失败/恢复样本 | 状态匹配合成恢复对 | 需 PV-B 与过滤 | GPU | 仅在主押注后小规模离线试点 | 物理不可行/仿真不迁移；回退：r_rec=0 |
| **C8 评分步 prompt** P1 | 评分步提供任务语义 | 用 `score_steps` 做结构化提示/弱标签 | 任务卡可解析（待 A18） | CPU | 解析任务卡 → C18/C14 监督 | 模板泄漏/措辞过拟合；回退：只用任务名 |
| **C9 外部数据/权重** P2 | 若规则允许可补强 | 合规前提的外部来源 | **待 A6 规则确认** | 外部数据/许可 | 先发邮件确认，默认关闭 | 违规风险；回退：只用官方数据 |
| **C10 长线学习** P2 | 跨轮离线复盘改进 | 轮间复盘，不做在线更新 | 多轮结果后可做 | 日志/评测 | 只保留统一日志字段 | 分散主线；回退：冻结 |
| **C11 历史空号** | — | — | — | — | 不重开 | — |
| **C12 归档项** P2 | 旧低优先候选 | 无新证据 | 未评估 | 不分配 | 仅保留编号 | 注意力分散；默认不做 |
| **C13 MiX-32 v2** P0 | 数据配比决定上限 | 33,276 eps / 18.28M 帧真实预算；5 语言；样本排除；√N 采样先验 | 纯 CPU 可落地 | CPU <30min；~0.2GB 索引 | 审计 → pilot → 全量 | 弱标签/示例泄漏；回退：均匀采样 |
| **C14 EPCH 阶段-接触-进展头** P0 | 知道任务进行到哪/是否抓稳 | 小校准头输出相位/advance/hold/done 概率；本轮新增为 C22/C23/C24 的触发信号 | 弱监督 1–5M 小头，<10ms | 1 GPU 数小时–1 天 | 自动分段 → 校准 → E8；M0 只记录 | 标签噪声/过自信；回退：只记录，不门控 |
| **C15 CAAG 可信动作治理层** P0 护栏 | 零接口错、零 NaN、N 端口隔离 | preflight + 动作防火墙 + per-port 状态隔离；对 C23 的 hold/retreat 做合法性检查 | 纯工程 | CPU | E0/E17 全量 chaos | 过度裁剪伤动作；回退：仅修非法，不裁剪合法动作 |
| **C16 健康/热看门狗** P2 | 服务崩溃/热降频会断崖失败 | 只监控/告警/重启，不做 lean/survival 降质 | 工程成熟 | CPU；无训练 | E9 soak；仅丢弃非关键日志 | 误重启；回退：关闭看门狗 |
| **C17 v2 N-PIS 多端口共享推理服务** P0 | N 端口必须稳定、共享权重/算力 | 精确 N 端口、per-port state/KV/缓存隔离、共享模型微批、健康/重连；不做跨机器人调度 | 工程 + 轻量服务层 | CPU/GPU；mock 8 端口 | E11 功能隔离 → E12 容量/4h soak | 跨端口串扰/队列膨胀；回退：逐端口独立副本，隔离优先 |
| **C18 LiteSkill Router** **P1（原主押注）** | 子任务提示收益大，但在线 9B 编排贵且慢 | 5–30M 时序小模型，冻结视觉特征 + 本体状态 + 语言 + 上一子任务；输出子任务/边界/done/置信度；离线教师与弱标签蒸馏 | 特征可缓存；训练/推理均可行 | 1 GPU 训练 1–3 天；共享推理 ≤1 GPU 或 CPU | E13 离线训练/校准 → E14 debug 闭环 → 低置信回退 | 标签噪声/分布漂移/子任务策略不兼容；回退：整任务提示基线 |
| **C19 LADR 延迟感知双频推理** **P2（原 P0）** | 1s 调用可能压低占空比 | 先测阻塞语义；32/64 步计划双频缓存；C14/C18 阶段感知缓存深度 | 无需重训即可做 v1 | CPU/GPU profiling；服务代码 | E12 量测 → E15 离线/闭环 A/B → 达标才上线 | 缓存过期/人为干扰/阻塞语义误判；回退：每次重算 |
| **C20 RDDR 标签一致的真机数据域随机化** **P2（原 P1）** | 真机数据少且布局/背景变化不足 | 只对真机数据做遮罩外增强；颜色变化必须与语言一致；充分性遮罩保护抓取/接触区 | PIL/渲染/轻量模型可做；不依赖仿真 | 1 GPU few days；数据管线 | E16 在 6 任务 pilot 上验证“干净无回归 + 扰动有增益” | 破坏指令一致性/伤害关键区；回退：关闭增强，保持真机基线 |

### 3.2 本轮新增（C21–C26）

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C21 AWM-PT 官方数据自监督/世界模型预训练** P1 | 顶级模型都重预训练；官方 169.28h 未被充分利用 | 不引入外部人类视频；在官方数据上加 masked future latent、inverse dynamics、action-conditioned future、cross-view 辅助目标；小模型/LoRA，不重训 7B | 1–2 GPU 天可做小模型；官方数据可缓存特征 | 1–2 GPU；169.28h 数据；特征缓存 | E22：6 任务 pilot + 线性探针；有增益才扩展 | 算力/目标不匹配/无增益；回退：标准 BC |
| **C22 POM 对象级持久记忆与重定位** **P0 主押注（与 C23）** | object permanence ≈0%、杂乱抓错、目标被移走/遮挡；Ledger/WholeBodyMem/RoboStream 证据 | 策略外对象账本 + 4 路相机跟踪 + 目标重定位；2D 拓扑记忆优先、深度可选；通过语言提示/视觉 overlay 喂给任意基座策略；训练-free 先验证 | SAM2/GroundingDINO/轻量 VLM 成熟；CPU/1 GPU 可跑；无需重训基座 | 1 GPU 推理或 CPU；1–2 GPU 天做跟踪/校准；无大训练 | E18 失败分类 → E19 离线回放（合成遮挡/移动）→ E20 集成 A/B | A2 相机映射/检测漂移/overlay OOD/延迟；回退：关闭记忆，基座策略原样 |
| **C23 HAIR 人机干扰感知的暂停-重定位-续作** **P0 主押注（与 C22）** | Tripwire/HARP 证明人进入/移物时策略崩溃；UniBot 五轴含人为干扰 | 轻量人检测 + 安全 hold + C22 重定位 + 相位重置续作；不依赖大模型在线推理；滞回/驻留防抖动 | YOLO/RT-DETR/GroundingDINO + 规则；CPU/1 GPU；无需训练 | CPU/1 GPU；debug slot；A21 语义确认 | E20 仿真/回放 + debug；A21 邮件 | 误暂停/漏检/人移目标/接触罚则未知；回退：只监控不暂停 |
| **C24 VS-Fine 最后厘米视觉伺服** **P0 定点补强** | Plug In Ethernet 17.7%、Unlock 20.1%、Open Pill Bottle 22.7%、Zip Up 23.4%；经典视觉伺服成熟 | 基座 VLA + 腕部 IBVS/关键点伺服；仅最后厘米触发；无六维力也可做图像空间对齐；相位触发/失败交还 | 关键点/模板 + OpenCV + IK；1 GPU 天训练小模型；CPU 伺服 | 1 GPU 天；任务模板；bench/仿真 | E21：Plug/Unlock/Zip 三任务 bench → 集成 | 无力控/标定/交接/任务特异；回退：VLA-only |
| **C25 H2R-PT 人类第一视角预训练** **归档（P3/watch）** | EgoScale 20,854h、log-linear、+54–55% | 与 C21 不同，走外部人类视频；与 UniBot 1-DoF 夹爪/规则/算力不匹配 | 技术上可行但不可落地（A6 未确认；20k 小时算力） | 20k 小时视频 + 大规模 GPU | 仅在 A6 允许且算力出现时重开 | 违规/算力/本体差距；回退：不做 |
| **C26 CrossView-Cal 跨视角预测预训练 + 在线自标定** P1 | A2 相机映射未决；4 路视角可利用 | head↔wrist 跨视角预测 + 相机无关增强；在线用特征匹配/运动学自标定；与 C21 共享训练管线 | 1–2 GPU 天小模型；可用官方数据 | 1–2 GPU；标定动作 | E22 与 C21 合并 pilot；先离线映射检查 | 标定动作耗时/匹配失败；回退：固定映射 |

## 4. 新机制详细设计

### 4.1 C22 · POM 对象级持久记忆与重定位（主押注之一）

**目标**：在策略外维护“任务相关对象”的持久记录；当目标被遮挡、被移动、或场景杂乱时，重新定位目标并把“目标在哪”以低延迟、低侵入的方式提供给基座策略；先训练-free，不改基座权重。

**输入**：4 路 RGB（`cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist`，A2 映射待确认）、语言指令、本体状态、C18/C14 的相位/接触信号；可选深度/立体（A22）。

**对象记录**：`id / label / appearance_embedding / per-camera 2D track / last_seen / stationary_intervals / relations(on/in/left-of) / confidence / source(initial|redetect)`。初始化用任务语言 + open-vocab 检测（GroundingDINO）+ SAM2；不只记目标，也记容器、干扰物、放置区。

**跟踪与重定位**：
1. 每路相机 SAM2/ByteTrack 跟踪；track 丢失时用 appearance（DINO/CLIP）+ 空间关系 + 最后位置做 top-k 重检测；
2. 若立体/深度可用（A22），三角化到 3D；否则用 2D 拓扑图 + 腕部相机接近度 + 运动学映射，不假设深度；
3. 人为干扰（C23）或目标位移触发“记忆脏标记”，在人离开后重新检测/匹配；
4. 多目标同外观时用空间关系与任务语义消歧；置信度低时弃权，不做错误切换。

**喂给基座策略（分阶段）**：
- v1（训练-free）：语言提示追加（“target moved to the left of the plate”）；
- v2（训练-free）：在 head/wrist 图像上画目标框/十字（视觉 prompt），离线验证 VLA 是否响应；若 OOD 则关闭；
- v3（P1，需微调）：对象 token/attention（Ledger/WholeBodyMem 路线），仅在 v1/v2 有正信号后做。

**触发**：C18/C14 相位（接近目标/接触前）、track 丢失、策略停滞（EE 位移与动作不一致）、C23 人移目标事件。

**通过线（E19）**：离线回放（官方 episode + 合成遮挡/移动/干扰物）top-1 重定位 ≥80%、错误切换 <5%、P95 <50ms/帧（GPU）；debug A/B：干净条件无回归，遮挡/移动条件有增益。达不到则只保留监控，不进入动作路径。

**风险与回退**：A2 映射错误、检测/跟踪漂移、overlay 分布外、延迟、记忆污染；回退：关闭记忆与 overlay，基座策略原样。

### 4.2 C23 · HAIR 人机干扰感知的暂停-重定位-续作（主押注之一）

**目标**：在人进入工作区、遮挡目标、或移动目标时，先安全 hold，避免碰撞；人离开后用 C22 重定位并续作；不依赖在线大模型，延迟可控。

**人检测**：head 相机的轻量人检测（YOLO/RT-DETR）或 open-vocab（GroundingDINO “person”）；bbox + 可选深度/运动学估计与工作区重叠；滞回（进入/离开阈值、驻留时间）防抖动；可选小 VLM 判断“人是否正在碰目标”，但不在关键路径。

**状态机**：`NORMAL → HUMAN_NEAR（人进入工作区/接近）→ HOLD（保持当前关节位置；过近则小幅后退；不朝人伸手）→ HUMAN_MOVED_TARGET（C22 重定位）→ RESUME（相位重置/重新规划）→ NORMAL`。人一直在则持续 hold；超时则安全 hold/放弃，不冒险。

**集成**：C15 对 hold/retreat 动作做合法性检查；C17 每端口独立状态；C18/C14 在 resume 后重置相位；C22 提供重定位结果。

**通过线（E20）**：仿真/回放（人挡路、移走目标、旁边走动）0 碰撞；resume 成功率 ≥ 无干扰基线；干净 episode 误暂停 <5%；检测+状态机 P95 <100ms；debug：干净条件无回归，人为干扰条件有增益。A21 未确认前，只做“监控 + hold”，不做复杂重规划。

**风险与回退**：误暂停浪费预算、漏检、人移目标后找不到、接触罚则未知；回退：关闭暂停，只保留人检测日志/告警。

### 4.3 C24 · VS-Fine 最后厘米视觉伺服（P0 定点补强）

**目标**：对接触密集/精细定位任务，在基座策略接近目标后，用腕部相机的图像空间视觉伺服完成最后厘米对齐/插入/解锁；不依赖六维力。

**任务**：Plug Charger、Plug In Ethernet、Unlock、Zip Up、Syringe Water Transfer、Open Pill Bottle；Hang the Cup 视情况。

**方法**：腕部相机；关键点/模板跟踪（socket/plug/key/hole）；IBVS 对齐 2D 特征；小步插入 + 螺旋/回退搜索；位置控制（joint/EE）；失败/超时交还基座策略。训练：从官方示教自监督跟踪关键点，或模板匹配；1 GPU 天；伺服 CPU。

**触发/交接**：C18/C14 相位接近目标 + 基座策略动作接近目标；对齐误差低于阈值时切换；插入成功/失败后交还；C15 检查动作合法性。

**通过线（E21）**：bench/仿真 3 任务（Plug In Ethernet、Unlock、Zip Up）成功率 +10pp 或 2×；无回归；伺服 P95 <20ms；debug A/B。若无力控导致插入卡死，则只保留“对准”阶段，不强行插入。

**风险与回退**：无力控、标定误差、交接失败、任务特异；回退：VLA-only。

### 4.4 C21 · AWM-PT 官方数据自监督/世界模型预训练（P1 支撑）

**目标**：在官方 169.28h 上做小规模辅助预训练，提升表示/泛化，而不是追求大模型规模。

**目标函数**：masked future latent（t→t+k）、inverse dynamics（o_t,o_{t+1}→a）、action-conditioned future latent、cross-view prediction（head↔wrist）；与 BC 联合训练或两阶段。

**模型/资源**：小 VLA 或基座 + 辅助头；LoRA/适配器；1–2 GPU 天；特征缓存；不重训 7B。

**通过线（E22）**：6 任务 pilot 下游 +2pp 或更高样本效率；线性探针优于基线；无回归；否则停止，只保留分析。

**风险**：算力、目标不匹配、无增益；回退：标准 BC。

### 4.5 C26 · CrossView-Cal 跨视角预测 + 在线自标定（P1 支撑）

**目标**：用跨视角预测学习相机无关表示，缓解 A2 映射不确定；在线用特征匹配/运动学做轻量自标定。

**方法**：head↔wrist 互相预测 latent；相机顺序/名称扰动增强；在线标定用已知运动 + 特征匹配估计相对位姿；与 C21 共享管线。

**通过线**：映射误差降低、下游无回归；若 A2 已解决，降为 P2。**风险**：标定动作耗时、匹配失败；回退：固定映射。

### 4.6 C18/C19/C20 的 v7 更新

- **C18（P1）**：保留 LiteSkill Router 作为相位/边界/done 信号，为 C22/C23/C24 提供触发；不再作为主押注。E13/E14 通过线不变；低置信回退整任务提示。
- **C19（P2）**：先 E12 测阻塞/延迟；只有实测 duty 损失显著才投入；接触/人为干扰段禁止深缓存。
- **C20（P2）**：只做 6 任务真机增强小 pilot；干净 holdout 无回归 + 扰动集有增益才扩；不重开仿真 DR。

## 5. GMRH 架构

```
[evaluator N ports]
   -> [C17v2 N-PIS: 精确 N 端口 / per-port state / 共享推理池]
        -> [C15 CAAG: schema / token / pivot / action firewall]
        -> [GMRH supervisor]
             -> [C22 POM: 对象记忆 / 重定位 / 语言提示或 overlay]
             -> [C23 HAIR: 人检测 / hold / resume]
             -> [C24 VS-Fine: 最后厘米 IBVS（接触密集任务）]
             -> [C18 LiteSkill Router: 相位/边界/done（P1）]
             -> [C14 EPCH: 相位/接触/advance]
        -> [base policy VLA/WAM: 7B 或更小] -> action chunk + meta.token
        -> [C3 verifier（可选）] -> [C15] -> 返回端口
```

- **在线延迟预算**：C22 跟踪 <50ms/帧（GPU；CPU 另测）、C23 检测 <30ms、C24 伺服 <20ms、C18 <20ms；基座策略仍是主要延迟。
- **训练期**：C13 数据审计/配比 + C21/C26 小规模辅助预训练 + C20 小 pilot；C22/C24 只训练小模型（跟踪/关键点）；基座策略是否微调取决于 A6。
- **评测顺序**：E0/E17 接口 → E12 延迟 → E18 失败分类 → E19 C22 离线 → E20 C23 仿真/debug → E21 C24 bench → E22 C21/C26 → E23 集成 A/B → E7/E10 scored。

## 6. 实验计划 v7（E0–E24）

| ID | 内容 | 通过线 | 依赖/备注 |
|---|---|---|---|
| E0=PV-A' | 动态 N 端口、chaos、10k episodes、语言、token/pivot、重连 | 0 拒绝/0 NaN/0 串扰；恰好 N 端口；fallback=0 nominal | 任何提交前 |
| E1 | C1/C13 多 horizon 与数据审计 | 多时域不劣于单时域；示例排除 holdout | A5/A9/A13 |
| E1.5=PV-B | latent 保真门与候选排序 | 门通过后才用排序；不报绝对值 | — |
| E2 | C3 verifier（C14/C18 门控） | AUC≥基线且不增 P99 | E1.5 |
| E3 | C4 边界监控 | FPR<5%、AUC>0.8（数据标定） | PV-B |
| E4 | C6 检索（P2 可选） | 优于基线且 <10ms | 可选 |
| E5 | C15/C2 服务压测 + 3.5h soak + 断连重连 | 无崩溃/泄漏；P99 稳定；重连恢复 | N 参数化；mock 8 端口 |
| E6=PV-C' | debug-first 首提交（能抢 unscored 则先 debug，否则 scored） | 拿到 A1/A2/A4/A8 实测结论；零接口错 | T-1 网络测试 |
| E7 | scored 单变量 A/B（每次只改一个因子） | 相对基线正收益且可复现；否则回退 | E6 后 |
| E8=C14 | 阶段/接触/推进离线 + pilot | 边界 F1≥0.8；advance AUC≥0.85；ECE≤0.1；<10ms | 失败只留日志 |
| E9=C16 看门狗 | 压力/热/内存/worker 故障注入 | 不改变动作质量；可恢复；无误重启风暴 | 纯看护，不做降质 |
| E10 | 结果矩阵复盘（task×condition 视频） | 每格有结论与下一轮修复项 | 每次 scored/debug 后 |
| E11=C17 v2 | N-PIS 功能隔离与 chaos（mock 8 端口） | 0 拒绝/0 串扰；per-port reset/重连正确；恰好 N 端口 | 先用 mock，再接模型 |
| E12 | 延迟/容量/N-PIS 4h soak | 测出 P50/P95、队列、占空比、GPU/CPU 开销；无泄漏；可支撑 8 端口 | **C19 的前提，先测 d 与阻塞语义** |
| E13=C18 离线 | 标签审计、路由器训练、校准、覆盖率-准确率、OOD 弃权 | 准确率≥93%、F1≥0.85、边界/切换≥90%、ECE≤0.05、P95<20ms | 6 任务 pilot 起；A18 决定标签路线 |
| E14=C18 闭环 | C18 vs 整任务提示的 debug A/B（无 slot 则回放/日志） | 无回归且有增益才进 scored；否则回退 | 依赖 policy 支持子任务提示 |
| E15=C19 | 双频缓存/相位感知 vs 每次重算 | duty 提升 ≥1.3×；成功率无回归；缓存丢弃安全 | 依赖 E12 的阻塞语义（A20） |
| E16=C20 | 真机增强 pilot（6 任务） | 干净 holdout 无回归；扰动集有增益；否则关闭 | 只用真机数据；轻量微调 |
| E17 | 集成 soak/故障注入/T-1 网络测试 | 8 端口 4h soak 无异常；T-1 checklist 完成 | 进入 scored 前 |
| **E18** | **排行榜失败分类 + 官方 episode 回放框架** | 低分任务聚成“接触密集/杂乱/可变形”三类；回放可复现基座失败 | 基于 S1/S3；先做 6 任务 |
| **E19** | **C22 POM 离线：跟踪/重定位/合成遮挡与移动** | top-1 ≥80%、错误切换 <5%、P95 <50ms/帧；干净无回归 | 先 2D；A2/A22 后再 3D |
| **E20** | **C23 HAIR 仿真/回放 + debug 安全测试** | 0 碰撞；resume ≥基线；干净误暂停 <5%；P95 <100ms | A21 语义；先 hold/监控 |
| **E21** | **C24 VS-Fine bench：Plug In Ethernet / Unlock / Zip Up** | +10pp 或 2×；无回归；伺服 P95 <20ms | 无力控则只做对准 |
| **E22** | **C21/C26 小规模预训练/跨视角 pilot** | 6 任务 +2pp 或样本效率提升；无回归 | 1–2 GPU 天；A6 |
| **E23** | **GMRH 集成 A/B（debug 或 scored）** | 低分任务/人为干扰条件有增益；干净无回归；否则回退 | 单变量；配对分析 |
| **E24** | **结果矩阵复盘 + 下一轮剪枝** | 每格结论；明确保留/砍掉 | 每次 scored 后 |

**决策门**：E12 先于 C19；A2/A22 先于 C22 的 3D/overlay；A21 先于 C23 的暂停策略；E18/E19/E20/E21 先于 E23；A6 先于基座权重选择与 C21/C26 的规模。

## 7. 资源与时间表 v7（6 周，按实际 slot 调整）

- **C22**：1 GPU 推理（SAM2/GroundingDINO）或 CPU 回退；1–2 GPU 天做跟踪/阈值校准；无大训练。
- **C23**：CPU/1 GPU 人检测；无训练；debug slot 做安全测试。
- **C24**：1 GPU 天关键点/模板；CPU 伺服；bench 或仿真台架。
- **C21/C26**：1–2 GPU 天小模型/LoRA；特征缓存；仅 A6 允许时做。
- **基座策略**：取决于 A6。若允许外部权重，选一个强开源 VLA（MolmoAct2 / π0.5 / GR00T N1.5 等）做轻量微调；若不允许，用官方数据训练小模型，GMRH 仍可外挂但上限下降。基座预算上限 1–2 GPU 周，不追 8×H100×21 天。
- **Week 1**：E18 失败分类；E12 延迟；A2/A6/A18/A20/A21/A22 邮件；T-1 网络测试；冻结 C0/C15。
- **Week 2**：C22 离线跟踪/重定位（E19）；C23 人检测 + 状态机（E20 仿真）；C24 三任务 bench（E21）。
- **Week 3**：E19/E20/E21 迭代；C22 overlay/语言提示 A/B；C23 与 C22 联调；基座策略选择与最小提交。
- **Week 4**：GMRH 集成（E23）；debug/scored 单变量 A/B；E10 矩阵复盘；修 A2/C15。
- **Week 5**：C21/C26 pilot（若时间/规则允许）；C24 扩展；鲁棒性/尾延迟；C18 相位信号接入。
- **Week 6**：冻结与回退配置（C22/C23/C24 可独立关闭；C19/C20 关闭；C18 回退整任务提示）；T-1；最终 scored；E24 复盘。

## 8. 风险登记与待核实清单

### 8.1 风险登记（增量）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| A2 相机映射错误导致记忆/伺服失效 | 高/高 | 先 2D 拓扑记忆 + 腕部伺服；debug 校准；邮件确认 | 关闭 3D/overlay；固定保守映射 |
| 检测/跟踪漂移导致错误重定位 | 中/高 | appearance+空间关系+置信度弃权；错误切换监控 | 关闭 C22 动作干预，只记录 |
| overlay/语言提示对 VLA 是 OOD | 中/高 | 离线 A/B；先语言提示后 overlay；不假设有效 | 关闭提示；基座策略原样 |
| 人检测误报导致过度暂停 | 中/中 | 滞回/驻留；只在工作区重叠时 hold；监控暂停率 | 关闭暂停，只保留日志 |
| A21 人为干扰语义未知（是否罚碰撞/移物） | 高/中 | 邮件；先做安全 hold；不依赖复杂重规划 | 只做安全层，不承诺增益 |
| C24 无力控导致插入失败 | 高/中 | 只做对准/预插入；螺旋/回退；失败交还 | 只保留对准，不强行插入 |
| C21/C26 无增益/算力不足 | 中/中 | 小模型/LoRA；线性探针先验；1–2 GPU 天止损 | 停止预训练，保留分析 |
| 基座权重规则（A6）不允许 | 中/高 | 默认官方数据；邮件；GMRH 模型无关 | 小模型 + GMRH；降低预期 |
| 统计噪声（任务级聚合/无 CI） | 中/中 | 跨任务/条件汇总；配对；不因小差异下结论 | 增加重复/降级为观察 |
| 主押注分散（C22/C23/C24 同时做） | 中/高 | 按 E19→E20→E21 顺序；每项独立 kill switch | 保留 C24 + 基座策略最小系统 |

### 8.2 待核实假设（A1–A23）

| ID | 假设/问题 | 状态（2026-12-20） | 最便宜验证 | 若伪的回退 |
|---|---|---|---|---|
| A1 | 数据集 pivot 语义/数值被评测端接受 | 未决 | debug 动作 + 官方邮件 | 用任务先验/上一有效值，禁止全零 |
| A2 | API 相机键与数据集相机左右/高低/手腕映射一致 | **未决，高风险** | debug 视频/动作对照；邮件；先固定保守映射 | 修正映射；不把错误映射当策略问题 |
| A3 | 评测端无预取/无隐藏缓冲 | 未决 | 读文档/问官方/E12 时间线观测 | 若预取，重算 C19 预算与 cache 语义 |
| A4 | 语言措辞与 API 一致且鲁棒 | 5 条同义改写已知；API 未决 | 变体输入 debug/结果 | 加强改写增广/回退模板 |
| A5 | 控制频率/时间戳与评测一致（30fps?） | 数据 30fps；API 待确认 | 官方文档/邮件 | 重标 E1/T_a |
| A6 | 允许外部数据/模型/权重 | 未决（飞书规则不可读；公开复盘用了外部模型，不等于我方获准） | 邮件 | 只用官方数据/权重 |
| A7 | 排行榜 JSON 是真实数据而非占位 | **部分更新**：JSON 有 8 模型；页面表格仍 Coming Soon | 页面更新后复核；与用户提示交叉 | 若为占位，撤回所有榜单推论，只保留方法 |
| A8 | ee 动作语义理解正确 | 未决 | debug/邮件 | 永久 joint 模式 |
| A9 | 示例 episode 不在训练集 | **HangCup 已确认在训练集；其余 31 待脚本** | HF meta parquet 核对 | 从 holdout 排除；示例不当验证 |
| A10 | T_a 最优在 8–16 | 未决（公开复盘用 16/32） | E1 曲线/E12 | 重选 T_a |
| A11 | 固定 N=4 或有固定 N | **撤回；观测 8 台但官方 N 待公告** | 运行时读取 N；E12 压测 | 精确 N 端口参数化，不硬编码 |
| A12 | 配比 (α,γ)/任务采样 (√N) 有增益 | 未决 | PV-B/pilot；不盲从 | 均匀采样+无 boost |
| A13 | 55h vs 169h 数据预算 | **已解决：33,276 eps / 18.28M 帧 / 169.28h** | HF info 审计 | 按实测重标 |
| A14 | C14 阶段/接触信念可迁移并提分 | 未决 | E8 离线 + debug | 只记录不门控 |
| A15 | 3.5h 内换电/重连是常态且可恢复 | 未决 | 硬件支持 + E5 soak | 保留重连代码；不依赖持久状态 |
| A16 | debug-first 可拿到 unscored 且优于直接 scored | 未决（capacity=1） | E6 对比 | 无 debug 直接最小 scored |
| A17 | N 台机器人可互换并安全跨机重派/换电重排 | **已剪枝（不适用）** | 无（超出参赛控制面） | C17 v2 不做跨机任务分配，只做 N-PIS |
| A18 | 任务卡 `score_steps`/子任务边界可解析并生成可靠弱标签 | 未决 | 6 任务人工抽检 + 脚本 | 用规则/教师/整任务阶段替代；不可靠则 C18 降级 |
| A19 | unscored/debug 结果 viewer/视频是否开放 | 未决 | 首个 debug 提交查看 profile | 不依赖；用本地回放/首个 scored 矩阵 |
| A20 | 评测端是否串行阻塞、是否允许返回缓存计划/重复动作、并发语义 | 未决（C19 关键） | E12 mock + 文档/邮件 | 按实测重算；不可缓存则关闭 C19 |
| **A21** | **人为干扰条件是否罚碰撞、人是否移动目标、是否允许暂停/重试** | **未决（新，C23 关键）** | 邮件 + debug 视频 | 只做安全 hold/监控，不承诺增益 |
| **A22** | **API 是否提供深度/立体标定；4 路相机内外参是否可得** | **未决（新，C22/C24 关键）** | debug 观测/邮件 | 2D 拓扑记忆 + 腕部 IBVS；不用深度 |
| **A23** | **对象记忆/重定位在 4 路视角下的延迟与遮挡鲁棒性** | **未决（新）** | E19 离线回放 | 只记录，不进入动作路径 |

## 9. 来源清单（检索日期 2026-12-20）

- [S1] 官方排行榜数据：`https://unibot.unitree.com/leaderboard_data.json`（2026-12-20 抓取；`generated_from: gen_leaderboard.py`；8 模型 × 32 任务）。
- [S2] 官方页面：`https://unibot.unitree.com/leaderboard.html`（表头 “Ranking · Live”，表格 “即将发布 Coming Soon”）、`https://unibot.unitree.com/challenges.html`（模板，数据加载中）、`https://unibot.unitree.com/api/schedule/week`（时段）。
- [S3] 本地分析：`exp/r16/leaderboard_analysis.json`、`exp/r17/leaderboard_analysis_v2.json`（基于 S1 的复算；2026-12-20）。
- [S4] Tripwire: Robot Agents that Program Their Own Interrupts under Human Disturbance：`https://arxiv.org/abs/2611.27182`（v3 2026-12-03；项目页 `https://umass-embodied-agi.github.io/TripwireAgent/`）。
- [S5] HARP-Bench: Benchmarking Robot Manipulation Around Active Humans：`https://arxiv.org/abs/2611.11123`（2026-11-08）。
- [S6] MolmoSpaces-CommonSense: Evaluating Commonsense in Robotic Manipulation Policies：`https://arxiv.org/abs/2610.41377`（2026-10-30）。
- [S7] Where Memory Belongs: Ledger, an Object Ledger for Memory-Augmented VLAs：`https://arxiv.org/abs/2609.34554`（2026-09-28）。
- [S8] Memory before Goal: Role of Pre-History Memory for Humanoid Loco-Manipulation：`https://arxiv.org/abs/2610.31166`（2026-10-22；HuMeGo `https://huggingface.co/datasets/ChenyuanC/HuMeGo`）。
- [S9] RoboStream: Weaving Spatio-Temporal Reasoning with Memory in Vision-Language Models for Robotics：`https://arxiv.org/abs/2603.12939`（ECCV 2026）。
- [S10] EgoScale: Scaling Dexterous Manipulation with Diverse Egocentric Human Data：`https://arxiv.org/abs/2602.16710`（2026-02-18；`https://research.nvidia.com/labs/gear/egoscale/`）。
- [S11] LLM-Guided Semantic Stereo Adaptive Visual Servoing for Precise Peg-in-Hole：`https://ieeexplore.ieee.org/document/11697080`（ICRA 2026）。
- [S12] A Robust Coarse-to-Fine Peg-in-Hole Assembly Strategy via Visual Servoing and Compliance Control：`https://doi.org/10.1109/ddcls71227.2026.11610467`（2026-05-01）。
- [S13] MolmoAct2：`https://arxiv.org/abs/2605.02881`；`https://github.com/allenai/molmoact2`。
- [S14] WALL-OSS-0.5：`https://arxiv.org/abs/2605.30877`（PRNewswire 2026-05-28）。
- [S15] DreamZero：`https://arxiv.org/abs/2602.15922`。
- [S16] GigaBrain-0：`https://arxiv.org/abs/2510.19430`；`https://github.com/open-gigaai/giga-brain-0/`。
- [S17] RoboMME: Benchmarking and Understanding Memory for Robotic Generalist Policies：`https://arxiv.org/abs/2603.04639`。
- [S18] 官方提交/数据/规则：`https://github.com/unitreerobotics/unibot_submission`；`https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup`；飞书规则文档（webfetch 仅 tracking pixel，待登录）；`challenge_support@unitree.com`。
- [S19] SkilledVLA: Integrating Classical Skills into Vision-Language-Action Models：`https://arxiv.org/abs/2611.41634`（2026-11-30）。
- [S20] 本地数据审计（v6 已记录，本轮复核）：33,276 episodes / 18,282,246 frames / 169.28h @30fps；32 任务；HangCup 示例 episode 在训练集；`action.pivot` 7D 非零；API 与数据集相机键名不一致（A2）。
- 说明：官方页面 curl 曾返回 HTTP 567 人机验证；本文件以 webfetch/可核验快照为准。公开复盘与论文数字均为其特定条件下的观察，最终以官方规则、官方榜单与自身结果矩阵为准。

## 10. 下轮迭代与一句话押注

**下轮立刻做**：
1. 发邮件确认 A6（外部权重/数据）、A18（任务卡 `score_steps`）、A20（阻塞/缓存语义）、A21（人为干扰语义）、A22（深度/标定）与 N/重连规则；预约 T-1 网络测试。
2. 跑 E18：用官方 8 模型 × 32 任务数据做失败分类，锁定 6 个 pilot 任务（Plug In Ethernet、Unlock、Open Pill Bottle、Zip Up、Spell robot、Pick Out Battery）。
3. 跑 E19：C22 的 2D 跟踪/重定位离线回放；先不依赖深度；同时做 A2 相机映射核对。
4. 跑 E20：C23 的检测-hold-状态机仿真/回放；A21 未确认前只做安全层。
5. 跑 E21：C24 在 Plug In Ethernet/Unlock/Zip Up 上的 bench；无力控则只做对准。
6. 基座策略按 A6 选型；若允许外部权重，冻结一个强开源 VLA 做最小提交，否则用官方数据小模型 + GMRH。
7. C21/C26 只在 E19–E21 有正信号且算力允许时做 1–2 GPU 天 pilot；C18 只作相位信号；C19/C20 不占主线。

**一句话押注**：**押注 C22 POM + C23 HAIR 组成的 GMRH 定位-记忆-恢复监督层——用 4 路相机的对象级持久记忆与目标重定位、以及人进入/移动目标时的暂停-重定位-续作，包住任意基座 VLA，并用 C24 的最后厘米视觉伺服补接触密集任务；C21/C26 只做官方数据上的小规模预训练支撑，C18 降为相位信号，C19/C20 降为 P2。**

**最大风险**：A2 相机映射、A21 人为干扰语义、检测/overlay 的分布外失效；三者任一不成立，C22/C23 的增益会显著缩水。因此先用 E18/E19/E20/E21 的廉价离线/仿真/bench 验证，保留“关闭 GMRH 回到基座策略”的一键回退；未过门槛的机制只留日志，绝不牺牲动作合法性。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 9. 灵感链：预训练 × 人机协作 × 视觉定位（R6 · 新循环第 1 轮 / 继承 v6）

> 本区保留第一人称的公开思考轨迹：从检索起点、意外发现、放弃的念头，到新机制如何从证据中长出来。不是内部逐字思维记录，而是可供团队复核的推理日志。检索日期：2026-12-20；完整来源链接见产物区 §9（S1–S20）。

## 9.0 起点：排行榜终于有数了，但“不到 30%”不是一句话

这一轮我打开 `leaderboard_data.json` 时，第一反应是“终于不是占位了”：8 个模型、32 个任务、每个任务都有 success rate / step score / duration。榜首 MolmoAct2 29.7%，WALL-OSS-0.5 28.5%，DreamZero 27.9%，末位 GR00T N1.5 20.5%。页面 `leaderboard.html` 的表头已经变成 “Ranking · Live”，但表格里仍写着“即将发布 Coming Soon”；`challenges.html` 也还是模板。这个不一致让我先做了两件事：一是把 JSON 里每个模型的报告均值用任务级数据重算，最大差只有 0.0009pp，数据自洽；二是提醒自己，不能把“页面没更新”当成“数据是假的”，也不能把“JSON 有数”当成“官方最终榜单”。本轮把它当作**官方 JSON 数据源**分析，并在产物里标注页面残留。[S1][S2][S3]

确认数据可用后，问题就变成了：**70% 的失败到底来自哪里？** 我把 8 个模型在 32 个任务上的均值排了个序，最低的十个任务是 Plug In Ethernet 17.7%、Unlock 20.1%、Spell robot 21.8%、Organize Stationery 22.5%、Open Pill Bottle 22.7%、Hang the Cup 22.9%、Pick Out Battery 23.3%、Zip Up 23.4%、Pack Phone 23.9%、Fold Towel 24.1%。它们不是随机分布的：一类是接触密集/精细定位（插网线、开锁、开药瓶、拉拉链、挂杯子、装手机），一类是杂乱/小物体定位（拼字、整理文具、取电池），还有一类是可变形体（叠毛巾）。这个聚类，比“平均成功率低”这句话有用得多。

## 9.1 数字先说话：延迟、路由、集成都不是主杠杆

我先算了几组数：

- **步骤分/成功率**：模型级 1.305–1.371，均值 1.341；任务级中位 1.346。步骤分基本是成功率的线性放大，不是独立的“过程质量”信号。
- **时长**：8 个模型的平均 episode 时长 43.74–45.19s，总均值 44.4s；任务级“时长-成功率”相关只有 0.039。没有证据表明跑得快的模型得分更高。
- **模型多样性**：模型间任务成功率平均相关 0.0975，最低 -0.208，最高 0.353；task×model 交互方差占 60.2%，task 16.4%，model 23.3%。
- **Oracle 路由**：per-task 最佳模型平均 33.96%，只比最佳单模型 29.7% 高 4.26pp；per-task 最差平均 16.03%，跨模型平均 25.17%。

这四组数让我做了一个不舒服的决定：**把 v6 的主押注 C18 从“主引擎”降为“相位信号”**。v6 的故事是：公开复盘里 9B 编排器每 0.5s 切一次子任务、7B 策略调用约 1s，所以“编排+延迟”是最大在线变量。但新榜单里，模型平均时长几乎一样（43.7–45.2s），时长与成功率不相关；如果延迟/占空比是主因，至少应该看到“更快的模型更容易成功”或“时长与成功率负相关”，但没有。更重要的是，interaction 方差 60.2% 说明失败是“某模型在某任务上的特异性”，不是普遍性的编排瓶颈。一个通用的路由器，很难同时修好“插网线”和“拼字”这两种完全不同的失败。

我也提醒自己不要过度解读：44s 是 episode 时长，不是策略调用延迟；相关 0.039 只是弱证据，不是“延迟不重要”的证明。A20（评测端是否 per-chunk 阻塞）仍未关闭，所以 C19 不砍死，只降 P2，先跑 E12 拿真实延迟。**但主押注不能继续压在“编排延迟”上了。**

## 9.2 预训练：我很想押 EgoScale，但规则/算力/本体把我拉回来

“预训练”这个词最容易让人兴奋。EgoScale（arXiv 2602.16710，2026-02-18）用 20,854 小时人类第一视角视频做 VLA 预训练，得到非常干净的 log-linear scaling（L=0.024-0.003 ln D，R²=0.9983），相对无预训练基线 +54–55%，22-DoF 手学到的表示还能迁移到低 DoF 手。这个结果太漂亮了，我第一反应是“我们也可以找人类视频预训练”。[S10]

然后三个现实把我拉回来：

1. **A6 未决**：飞书规则文档 webfetch 只返回 tracking pixel，外部数据/权重是否允许仍未确认。公开复盘里其他队用了外部模型，不等于我方获准。
2. **算力**：20,854 小时视频的预训练不是 1–2 张 GPU 能碰的；我们连 7B 全量重训 8×H100×21 天都没有。
3. **本体不匹配**：EgoScale 是 22-DoF 手，UniBot 是 1-DoF 夹爪 + 双臂位置控制；手部重定向的复杂度远高于夹爪开合。

所以 **C25（人类第一视角预训练）归档为 P3/watch**，不在本轮投入。这不是说预训练没用，而是说：**预训练在我们这里必须是手术刀，不是锤子。**

那还剩什么？官方 169.28h 数据其实没有被充分利用。头部模型都在重预训练：MolmoAct2 用自适应 depth token + flow-matching action expert；WALL-OSS-0.5 用 4B、20+ 具身、梯度桥接预训练；DreamZero 是 14B World Action Model、视频扩散、7Hz；Spirit-v1.5 是 Qwen3-VL-4B+DiT；DM0 是 2B 具身原生 + spatial CoT；GigaBrain-0 用 world-model 生成数据 + RGBD + CoT。我们不可能在同等算力上赢他们的预训练。所以我把“预训练”改成两个小支撑：

- **C21 AWM-PT**：在官方 169.28h 上加 masked future latent、inverse dynamics、action-conditioned future、cross-view 辅助目标；小模型/LoRA，1–2 GPU 天，6 任务 pilot，没增益就停。
- **C26 CrossView-Cal**：head↔wrist 跨视角预测 + 在线自标定，顺便缓解 A2 相机映射不确定。

它们只做支撑，不占主押注。**“预训练”在本轮的正确用法，是让定位/记忆/泛化的表示更好，而不是去追 20k 小时人类视频的规模。**

## 9.3 人机协作：Tripwire 让我看到“中断”比“更频繁调用”更重要

“人机协作”这个词，我一开始想到的是“让 VLM agent 一直盯着人、频繁决策”。Tripwire（arXiv 2611.27182，v3 2026-12-03）把我纠正了。[S4]

它的做法是：每次调用策略时，agent 写一个轻量、有状态的 Python tripwire，跟策略一起跑；tripwire 可以查询小 VLM（比如定位人、测距），决定“继续”还是“中断”。中断时先让机器人 hold 住，再把控制权交回 agent，agent 看到原因后重规划、改写 tripwire。真机 π0.5 的结果很硬：mug 任务，policy alone 在“人挡路”下 0/10、“人移走目标”下 0/10；agentic harness 也只有 0/10 和 2/10；TRIP 做到 6/10 和 5/10。towel 任务，TRIP 在 original/block/move target 三种条件下是 7/7/7。关键不是“更频繁调用大模型”，而是**在执行中插入轻量中断条件 + 安全 hold + 事后重规划**。

HARP-Bench（arXiv 2611.11123，2026-11-08）从另一个角度给了同样的信号：37 个任务、4 类 human-present 条件，最佳学习策略 π0 只有 0.19；失败中 Manipulation/recovery 占 60–66%，Collision 占 22–27%。匹配的 human-present 训练数据能把 ACT 从 0.10 提到 0.15（真机 Contribution 0.13→0.33），但 Interruption 仍然 0。这说明人机条件确实需要专门机制，而且“恢复”是主失败模式。[S5]

UniBot 的五泛化轴里明确有“人为干扰”。我不知道 A21：评测是否罚碰撞？人是否会移动目标？是否允许暂停？如果只是“人在旁边走动”，C23 的收益会小很多。所以我把 C23 设计成**安全层优先**：先做人检测 + hold + 人离开后续作；A21 确认后再做更复杂的“人移目标→C22 重定位→重规划”。这样即使 A21 不利，C23 也不会伤害干净条件。

## 9.4 视觉定位：object permanence 0% 是我这轮最震惊的数字

“视觉定位”这个词，我原以为会落到“6D 位姿估计/手眼标定”。但 MolmoSpaces-CommonSense（arXiv 2610.41377，2026-10-30）给了我一个更基础的冲击：**所有被测通才策略在 object permanence 任务上都是 0%**（π0.5 0.3%、DreamZero 0.3%、MolmoAct2 0%，基本是噪声）；containment 0%；5+ 干扰物让成功率下降 >50%；高杂乱场景下“抓错干扰物”几乎解释了全部下降。模块化的记忆基线（Gemini Robotics ER 1.6 指向 + CAP 抓取）能到 28.2%，random 只有 17.3%。[S6]

这直接对应 UniBot 的“干扰物/未见物体/目标被移走”轴。后续证据也一致：

- **Ledger**（arXiv 2609.34554）：对象账本 + SAM3 跟踪，把 Permanence 从 MemER 的 56.2% 提到 86.7%，Reference 从 40.3% 提到 60.7%；结论是“长期对象记忆应放在策略外”。[S7]
- **WholeBodyMem**（arXiv 2610.31166）：Unitree G1 真机 36.7%→88.3%（22/60→53/60），仿真 29.1%→72.6%；同本体家族，说明 G1 上可行。[S8]
- **RoboStream**（arXiv 2603.12939）：training-free 几何锚定 + 因果时空图，真实积木 44.4% vs SoFar/VoxPoser 11.1%；需要 RGB-D。[S9]

但我也要诚实：UniBot 的任务大多是“桌面上目标可见”的操作，长程 object permanence 可能没有 MolmoSpaces 那么关键；真正相关的是**杂乱中的目标定位、目标被移动/遮挡后的重定位、以及人移目标后的恢复**。所以我把 C22 命名为“对象级持久记忆与重定位”，而不是“长期记忆”；先做 2D 拓扑记忆 + 4 路相机跟踪，深度可选，不假设立体。

接触密集任务的“视觉定位”则是另一个落点：Plug In Ethernet 17.7%、Unlock 20.1%、Open Pill Bottle 22.7%、Zip Up 23.4%。经典视觉伺服已经很成熟：ICRA 2026 的 LLM 引导立体自适应视觉伺服在 peg-in-hole 上平均 >90%、稳态误差 1.8–2.8 px；coarse-to-fine 在 0.5/1.0mm 间隙下 100%；SkilledVLA 把经典技能（含插入）作为 VLA 的辅助头。UniBot 没有六维力，位置控制下更难，但图像空间伺服仍可做“对准/预插入”，失败就交还 VLA。这就是 C24。[S11][S12][S19]

## 9.5 把三个词拼成一个监督层：GMRH

三个词单独看，容易变成三个分散的项目：预训练一个大模型、做一个 VLM agent、做一个位姿估计器。我把它们拼成一个**包在基座策略外面的监督层**：

- **C22 POM**：对象级持久记忆 + 目标重定位；输出语言提示或视觉 overlay；训练-free 先验证。
- **C23 HAIR**：人检测 + 安全 hold + 人离开后 C22 重定位 + 相位重置续作。
- **C24 VS-Fine**：接触密集任务的最后厘米 IBVS；相位触发，失败交还。
- **C18/C14**：提供相位/接触/进展信号，决定何时干预；C18 不再是主引擎。
- **C15/C17v2**：动作合法性、per-port 隔离、N 端口服务壳。
- **C21/C26**：预训练/跨视角支撑，只在有训练窗口时做。

为什么这个组合比“把 C18 做得更好”更值得押？因为 C18 只告诉策略“现在处于哪个子阶段”，它不解决“目标被移走了”“人挡住路了”“插头差 2mm”这些具体失败。榜单的低分任务和 HARP/Tripwire/MolmoSpaces 的证据，恰好指向这些具体失败。而且 GMRH 是**模型无关**的：8 个头部模型的任务相关只有 0.0975，没有哪个架构全面占优；一个外挂监督层可以坐在任意基座策略上，不需要我们先在预训练上赢过 MolmoAct2。

“预训练”也没有消失：C22 用的 SAM2/GroundingDINO、C23 用的人检测器，都是预训练模型；C21/C26 是我们自己在官方数据上的小规模预训练。只是我们不把“预训练”当成主押注，而当成**可复用的表示/工具**。

## 9.6 剪枝时最不舒服的决定

- **C18 从主押注降为 P1**：v6 的故事是围绕 9B 编排器写的，承认“它不是最大杠杆”有点不甘心。但新榜单的时长/相关/interaction 数据不支持继续把它当主引擎。保留它作为相位信号，仍然服务 C22/C23/C24。
- **C19 降为 P2**：1s 延迟的故事来自单个参赛队的复盘，不是官方协议；榜单时长数据也不支持“延迟是主因”。E12 仍然要做，但不再占主押注的算力和注意力。
- **C20 降为 P2**：真机增强仍然合理，但它是“数据侧的小补丁”，不是这轮的主矛盾；只保留 6 任务小 pilot。
- **C25 归档**：EgoScale 很诱人，但 A6/算力/本体三个约束都不满足；把它留在 watch 列表，不在本轮投入。
- **C21/C26 只做 P1 支撑**：不让预训练吃掉主押注的时间；1–2 GPU 天止损。
- 我也考虑过“直接微调一个更大的 VLA”——但头部模型已经在做这件事，我们的算力更小；与其在同一个维度上输，不如在“失败恢复/定位”这个维度上做他们没有做好的事。

## 9.7 我还不能确定的数字与风险

- **A2 相机映射**：如果 `head_stereo_left/right` 不是 API 的 `cam_left_high/right_high`，C22 的 3D 记忆和 C24 的腕部伺服都会受影响。所以 C22 先做 2D 拓扑记忆，C24 先做腕部单目 IBVS；A2 核对是第一优先。
- **A6 外部权重**：如果规则不允许外部权重，基座策略的上限会下降；GMRH 仍然能外挂，但增益可能变小。默认只用官方数据，同时发邮件确认。
- **A21 人为干扰语义**：如果评测不罚碰撞、人也不移动目标，C23 的收益会缩水；它仍然可以当安全层，但不要承诺大幅提分。
- **A22 深度/标定**：如果没有深度/立体，C22 的 3D 和 C24 的伺服都要降级；先按 2D/单目设计，不假设硬件。
- **A18 `score_steps`**：C18 的相位标签仍受它影响；但 C18 已降为 P1，不再是生死线。
- **A20 阻塞语义**：E12 会给答案；C19 只做 P2。
- **统计**：8 个模型、任务级聚合、没有 CI；不能因为某个任务差 1–2pp 就下结论。低分任务的聚类跨多个模型/任务，方向是稳的，但具体增益不确定。
- **算力**：C21/C26 只做 1–2 GPU 天；基座微调上限 1–2 GPU 周；不做 7B 全量预训练。
- **最大的未知**：基座 VLA 是否响应语言提示/视觉 overlay？如果不响应，C22 的训练-free 路径就失败，只能走对象 token 微调（P1）或脚本化恢复。这个必须先用离线 A/B 验证，不能假设。

## 9.8 一句话押注与最大风险

**押注 C22 POM + C23 HAIR 组成的 GMRH 定位-记忆-恢复监督层——用 4 路相机的对象级持久记忆与目标重定位、以及人进入/移动目标时的暂停-重定位-续作，包住任意基座 VLA，并用 C24 的最后厘米视觉伺服补接触密集任务；C21/C26 只做官方数据上的小规模预训练支撑，C18 降为相位信号，C19/C20 降为 P2。**

**最大风险**：A2 相机映射、A21 人为干扰语义、检测/overlay 的分布外失效；三者任一不成立，C22/C23 的增益会显著缩水。所以下一步不是先训大模型，而是先跑 E18/E19/E20/E21 的廉价离线/仿真/bench 验证，保留“关闭 GMRH 回到基座策略”的一键回退；未过门槛的机制只留日志，绝不牺牲动作合法性。
<!-- IDEA:END -->
