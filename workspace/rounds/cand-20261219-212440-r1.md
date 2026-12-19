<!-- IDEA:START -->
# 7. 灵感链：动作分块 × UniBot 世界挑战赛 × 泛化能力（新循环 · 第 1 轮）

## 7.1 先复核情报：三个事实改变了问题设定

1. **赛事状态与榜单真实性**：官网首页/挑战赛页在 2026-12-19 仍显示「排行榜 Coming Soon」；账号需邮件申请（challenge_support@unitree.com），提交/评测需登录预约。`leaderboard_data.json` 中确实有 8 个模型（MolmoAct2 29.7%、WALL-OSS-0.5 28.5%、DreamZero 27.9%、Spirit-v1.5 25.9%、DM0 23.5%、PI-0.5 22.8%、GigaBrain-0 22.6%、GR00T N1.5 20.5%），但文件带 `generated_from: gen_leaderboard.py`，页面又未发布榜单——这更像**预览/占位数据**，不是官方最终结果。上一循环把 29.7% 当真实 SOTA 并对标，本轮必须下调其置信度；确定的只有：32 项 G1 真机桌面任务、32k 演示/169h、单模型通才赛道、五类泛化、按平均成功率+步骤分排序、远程 API 评测。
2. **协议是「同步固定 T_a」**：README §3 明确 `action_chunk_size`（T_a）在握手时固定；`get_action` 返回的数组 index 0 先执行，再按序执行其余步，直到评测端再次调用 `get_action`。`example/run_client.py` 是串行 `get_action → env.step(chunk)`；`policy/web_policy.py` 的 `PolicyService` 单连接串行处理请求。⇒ 生产评测即使有优化，也不能假设 RTC 式「执行中回调」；**按同步固定 T_a 的最坏情况设计**，异步预取只能当 bonus。另：`obs_delta_indices` 同时决定「发送哪些观测键」与「每个键的时间堆叠」，只有声明的键会被发送；`image_resize` 由评测端 `cv2.resize`；§6 记录每步延迟、波动与动作异常并可能随成绩展示。
3. **数据/接口/基线**：官方数据集 32 个 `G1_Dex1_*`，每任务约 970–1,530 episodes，LeRobot v3.0，30fps，4 相机 480×640 AV1，全部为成功遥操，无失败/干扰/恢复。HangCup 样例 1,043 episodes / 194,564 frames → 平均 6.2s/episode、帧间隔 0.0333s，确认 30fps。动作/观测含 `action.pivot [7]`（示例：HangCup `[0,0,0,0,0.15,0,0.74]`，FoldTowel `[0,0,0,0,0,0,0.74]`），**pivot 在片段内恒定、按任务不同**；参考 policy 输出全零 pivot 只是 stub，不是安全默认。开源基线 UnifoLM-VLA-0：Qwen2.5-VL-7B + flow matching DiT，G1 常量 `NUM_ACTIONS_CHUNK=25`、`ACTION_DIM=16`、`PROPRIO_DIM=16`，约 8.9B 参数、18.3GB 显存、4 步扩散约 19.8ms/call，Base 检查点仅覆盖 12 任务；其 16D 动作头**不含 7D pivot**。

## 7.2 上一循环的三个定量结论必须纠正/修剪

- **步骤分不是独立信号**：在预览榜单里，任务内 `r(success_rate, step_score)=0.986–0.999`（均值 0.996），全局拟合 `step_score ≈ 1.321×success_rate + 0.51`，模型级残差 <1 分。这高度符合「生成器公式」而非真实部分分。⇒ 上一循环「步骤分/成功率 1.305–1.371 ⇒ 失败 episode 平均仍拿 ~35% 步骤分」是**比率误读**：若成功 episode 记 100 分，失败 episode 隐含步骤分仅约 9–15 分（若成功记 90 分也仅 12–18 分）。「部分分收割」被高估，「步骤分价值头作为独立排名杠杆」应降级为「用官方 info.json 评分步做训练期密集辅助信号」。
- **尾部/路由杠杆很小**：最差 5 任务拉到自身均值仅 +0.66pp，拉到逐任务 oracle 只有 +1.5pp；8 模型逐任务 oracle 平均 33.96%，只比预览榜首 29.7% 高 4.3pp。⇒ 不是「各模型分工/长尾专攻」问题，而是**全员共享的能力缺口**；创新应投向普适机制。
- **时长不是主因**：任务级 `r(avg_duration, success)=0.039`（与上一循环一致）；模型级 `r=-0.186`（弱负）。⇒ 不应为速度牺牲精度；但延迟会以「块边界停顿」形式影响 chunk 经济性（见 7.4）。
- **榜单为占位/预览**：首页/榜单 Coming Soon；步骤分是成功率的线性变换；因此 29.7% 不能当真实 SOTA 目标。本轮把目标改为：先在本地建立可复现基线，再以首次真机评测为锚；预览数值只作弱参考。

## 7.3 核心洞察：动作分块是「承诺单元」，泛化是「承诺失效」

- 动作分块 = 在观测 t 上对 T_a 步未来下注；块内开环，块边界才重新观测。五条泛化轴分别攻击这个承诺的不同假设：
  - 位置变化 → 绝对动作/坐标系下的目标错位；
  - 干扰物/背景 → 视觉编码的物体/场景先验错位；
  - 未见物品 → 语义/几何先验错位；
  - 人为干扰 → 承诺执行期间世界状态被改写（最致命，块内不可见）；
  - 执行噪声/延迟 → 机器人状态偏离计划。
- 所以 UniBot 的泛化问题可以重写为：**如何让一个 T_a 步承诺在分布偏移下仍然可信，并在边界上尽快发现承诺失效**。
- 这也解释了为什么「换更大 VLM / 更多数据」不够：块内没有反馈，误差在 T_a 内累积；T_a 固定，不能靠自适应执行长度规避；评分步是分段目标，块内误差会直接跨过评分点。
- 协议约束下，RTC/异步分块/执行中重规划都不可用；只剩三类干预：(a) 让块本身更可信（训练/表示）；(b) 返回前选更好的块（采样/验证）；(c) 块边界检测失效并恢复（前向一致性/恢复策略）。再加 (d) 全局 T_a 与延迟的联合选择。文献中 RTC（NeurIPS 2025）的 inpainting 异步框架、MoH（arXiv 2511.19433）的多 horizon、REMAC（ICLR 2026）的块内一致性、TeV 的时序验证器、AAC（CVPR 2026）的动作熵自适应，分别只能映射到这三类干预中的一部分；**必须按同步协议重新裁剪**。
- 「World Model / hybrid」在本协议下的合理角色是 **critic 而不是 actor**：用轻量前向模型/潜变量预测做 verifier 与边界一致性（C3/C4），而不是每步做生成式世界模型 rollout；这样延迟可控，且不依赖块内回调。

## 7.4 块经济学：T_a、延迟与开环误差的 U 形

- 每块物理时长 = T_a/30 s；每次边界推理延迟 L 造成停顿，停顿占比 = L/(T_a/30 + L)。以 30fps 计：

| T_a | 块时长 | L=20ms 停顿 | L=60ms 停顿 | L=120ms 停顿 |
|---|---:|---:|---:|---:|
| 8 | 267ms | 7.0% | 18.4% | 31.0% |
| 16 | 533ms | 3.6% | 10.1% | 18.4% |
| 25 | 833ms | 2.3% | 6.7% | 12.6% |

- HangCup 平均 6.2s → T_a=8 约 23 块/局，T_a=16 约 12 块/局；块数越少，块内开环跨度越大，边界纠错机会越少。
- 但更长 T_a 会增加开环误差：RoboAgent 报告 chunk 40 相比 20 在 L2/L3 OOD 上大幅下降（如 L3 15 vs 40）；UnifoLM-VLA-0 原生 chunk=25，但本赛事泛化更重，T_a=8–16 可能更优。⇒ 必须用官方演示做离线「动作预测误差 vs 执行深度 h」曲线（E1），再选 T_a；不能拍脑袋用 25。
- 延迟同时决定块首几帧是否过时：同步协议下机器人通常在等推理（停顿），但若评测端有预取/流水线，块首 1–2 帧会过时。训练期加入随机延迟/观测陈旧条件（delay conditioning）可作为保险，不依赖协议改动。
- Best-of-N：VLM 编码一次，动作头 batch N；N=4 的 DiT 前向成本远小于 7B VLM；但延迟会增。必须固定 N（不按步自适应），以满足 §6 的稳定性要求；固定 N=4 起步，N=8 仅在离线验证有增益时启用。
- 推论：T_a 和 N 是「全局超参」，不是每步自适应；这正好符合协议，也避免延迟方差被记录为可疑。

## 7.5 四层干预栈（本轮新主线）

1. **生成层（让块更可信）**
   - **C1 多时域训练 + 块内信任时域融合**：同一 T_a 内并行预测 h={4,8,16,25}（或 2 个时域），近端用短时域、远端用长时域计划，缓解「固定 T_a 不能自适应」的矛盾；加 REMAC 式随机 mask 动作 token 训练改善块内一致性；加随机延迟/历史条件增强鲁棒性。
   - **C5 手中心/相对动作**：用 ee 模式的相对位姿增量/手中心表示，预测 delta，再回加当前位姿为绝对目标；配合同步位置/旋转增强；直接打位置泛化轴。
   - **C8 评分步 prompt + 部件 grounding**：把官方 info.json 的评分步（HangCup 抓杯把 50 + 挂上 50；PlugInEthernet 抓网线 30 + 持网口 30 + 插入 40）变成子目标 prompt/辅助监督；把 generalization note（杯子向后/向右；把网线/插口移开）变成干扰提示。
   - **C0 pivot/接口合规**：用数据集学 task→pivot（片段内恒定），不能用零；训练/推理模拟评测端 resize/JPEG q95/只发声明键/30fps。
2. **选择层（返回前选更好的块）**
   - **C3 时序 verifier + 固定 N Best-of-N**：TeV 式正/负 chunk 对比训练（正=演示块；负=同 episode 时间偏移、加噪、跨任务、跨 episode、过期块），加前向一致性分数；N=4/8 固定；采样在动作头 batch 内完成。步骤分只做训练期辅助值头，不作为独立排名目标。
3. **边界层（发现承诺失效并恢复）**
   - **C4 边界前向一致性监控**：用轻量前向模型预测「执行完当前块后的观测 latent/EE 位姿」，在下一个边界与真实观测比较；超阈值触发恢复（重规划/更短信任时域/恢复 prompt/检索恢复块）。这是同步协议下唯一的在线纠错点；只测边界，不假设块内回调。
   - **C7 演示缝合恢复数据**：从 32k 成功演示中找跨 episode 的状态匹配，构造「受扰状态→恢复动作块」对；训练恢复条件策略，补足官方没有的失败/恢复分布。
4. **交付层（线上稳定）**
   - **C2 T_a/N 联合选择 + 低抖动服务**：固定 N、固定 batch；N 端口共享后端需并发+状态隔离；`image_resize`/`obs_delta_indices` 降到模型需要的最小集合；每端口独立 reset；P99 延迟监控；避免动态 shape/动态 N 导致方差。
   - 共享后端建议：VLM 编码一次 + 动作头 batch N；多端口请求队列按固定 micro-batch 调度，保证延迟稳定；若显存不够，每端口独立副本需算清 N×18.3GB（N=3 约 55GB，单卡 80GB 可；24GB 只能共享）。

## 7.6 候选想法分诊（影响 × 可行性 × 协议贴合）

| 想法 | 影响 | 可行性 | 判定 |
|---|---|---|---|
| C0 pivot + 协议匹配数据管道 | 工程必修（不做会零分/姿态错） | 高 | **P0 底座** |
| C1 MH-Chunk 多时域 + 信任时域融合 | 高（直接对冲固定 T_a 的承诺风险） | 高-中 | **P0 主押注** |
| C2 T_a/N 联合选择 + 低抖动服务 | 中高（延迟/可信度/稳定性） | 高 | **P0 底座** |
| C3 时序 verifier + 固定 N BoN | 高（返回前选块） | 中高 | **P0 第二增长** |
| C4 边界前向一致性 + 恢复 | 高（人为干扰轴） | 中 | P1 |
| C5 手中心相对动作 | 高（位置泛化轴） | 中 | P1 |
| C6 演示检索增强 chunk 先验 | 中高（非参数记忆） | 中 | P1 |
| C7 演示缝合恢复数据 | 高（恢复数据缺口） | 中低 | P1 |
| C8 评分步 prompt / 部件 grounding | 中高（官方评分对齐） | 高 | P1 |
| C9 外源数据共训 | 高长期 | 低-中 | P2 长线 |
| C10 离散 chunk token/beam search | 中 | 低-中 | P2 |
| C11 跨 episode 在线记忆 | 中 | 低且规则风险 | 剪除 |
| C12 测试时视觉增强/TTA | 低中 | 高 | P2 |

**剪除/降级**：INV-04 软自适应分块（协议不允许执行中回调）；「自适应 N」（延迟方差风险）；「步骤分作为独立排名目标」（线性冗余）；「尾部任务专攻」（+0.66pp 上限）；「跨 episode 在线记忆」（状态隔离/规则风险）。

## 7.7 与上一循环的继承/修剪

- **继承**：SPM/恢复 → C4（升级为边界前向一致性）；Best-of-N → C3（升级 verifier、固定 N）；干扰数据引擎 → C7（改为演示缝合）；低抖动服务 → C2；部件 grounding → C8；外源数据 → C9。
- **剪除/降级**：INV-04 软自适应分块（协议不可行）；INV-02 的步骤分价值头独立收益（改为辅助监督）；「失败平均 35% 步骤分」（计算错误，实为 9–15）；「worst-5 1.3pp」（准确是 0.66pp 到均值/1.5pp 到 oracle）；「router/专攻长尾」（oracle 上限仅 33.96%）。
- **新增**：C0 pivot/协议匹配、C1 多时域、C5 手中心、C6 检索。

## 7.8 下轮待验证问题（按优先级）

1. **生产 evaluator 是否预取/提前回调 `get_action`？** 影响 C1 的 delay conditioning 与 C3 延迟预算；当前按同步最坏情况设计，预取只是 bonus。
2. **T_a 的执行语义/控制频率**：README 说 index 0 先执行，直到再次调用；30fps 假设是否成立？若实际控制频率不同，T_a 的物理时长变化，E1 需重新标定。
3. **pivot 语义与默认值**：数据集 pivot 恒定按任务不同（0.15/0/0.74）；评测端是否接受数据集 pivot？7 维顺序/单位需与评测端核对；不能直接填零。
4. **相机映射**：dataset `head_stereo_left/right`、`wrist_left/right` → submission `cam_left_high/right_high/left_wrist/right_wrist`；左右是否同侧？需用真实观测核对。
5. **语言指令**：评测端 `observation.language` 的具体措辞是否与数据集 `tasks.parquet` 一致？若不同，需要 prompt/语言增强。
6. **规则**：是否允许本地离线预训练用 32k 官方数据（应允许）；是否允许外部数据/模型；是否允许跨 episode/跨端口记忆（应避免）；UnifoLM-VLA-0 的 CC BY-NC-SA 4.0 在参赛/提交中的合规性。
7. **资源**：可用 GPU 显存/数量；N 台端口数（README 示例 N=3，实际待公布）；评测频率；提交截止时间（官网未给出，需邮件问）。
8. **数据划分**：info.json 列出的 5 个示例 episode 是否在训练集内？如用于本地验证需留出，避免泄漏。

## 7.9 本轮最值得押注的点

**本轮最值得押注：多时域动作分块 + 块内信任时域融合（C1）**——它不改协议、可直接吃官方 32k 演示，把固定 T_a 下的「块承诺失效」风险转化为同一块内近端短时域/远端长时域的内部自适应，并为 C3 verifier 与 C4 边界恢复提供更丰富的候选结构。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · R2 UniBot-V1 参赛创新点清单 v2 · 新循环第 1 轮（2026-12-19）· 灵感词：**动作分块 / UniBot世界挑战赛 / 泛化能力**

> 赛事：宇树官方 UniBot World Challenge（https://unibot.unitree.com）· 继承关系：继承 R1（鲁棒性 / 数据集构建 / 扩散策略）的 SPARC 资产，按「深化 + 修剪」重排，不推倒重来 · 检索日期：**2026-12-19**（所有榜单/官网/数据规格均以该日为准）

## 0. 结论先行

1. **赛事与榜单**：UniBot-V1 为宇树官方 G1 人形真机桌面操作赛，32 任务、32k 演示/169h、单模型通才、五类泛化、平均成功率+步骤分排名。官网首页/挑战赛页/排行榜截至 2026-12-19 仍挂「排行榜 Coming Soon」，账号需邮件申请（challenge_support@unitree.com），提交/评测需登录预约。`leaderboard_data.json` 中 8 个模型（MolmoAct2 29.7% … GR00T N1.5 20.5%）带 `generated_from: gen_leaderboard.py`，高度疑似**预览/占位数据**，不能当真实 SOTA。
2. **本轮核心发现**：接口是**同步、固定 T_a** 的动作分块——评测端执行完整块后才再次调用 `get_action`；参考实现串行，README 未承诺预取。RTC/异步 inpainting/执行中重规划在此协议下不可用；块内无观测，**块边界是唯一的在线纠错点**。因此泛化的核心单元不是单步动作，而是**块承诺（chunk commitment）**。
3. **接口硬缺口**：`action.pivot [7]` 必填且真实数据非零、按任务恒定（HangCup `[0,0,0,0,0.15,0,0.74]`、FoldTowel `[0,0,0,0,0,0,0.74]`）；参考 policy 全零 pivot 只是 stub；开源基线 UnifoLM-VLA-0 的 16D 动作头不含 pivot。不做 C0 会直接姿态错/零分。
4. **对 R1 的纠错**：预览榜单中步骤分与成功率几乎完全线性（任务内 r≈0.996，全局 `step≈1.321×success+0.51`，残差<1 分），不是独立部分分信号；「失败平均 35% 步骤分」是比率误读（若成功=100，失败隐含仅 9–15 分）；最差 5 任务拉到均值仅 +0.66pp、到 oracle +1.5pp；8 模型逐任务 oracle 仅 33.96%；时长与成功率任务级 r=0.039、模型级 r=-0.186。结论：不要押注步骤分独立价值头、尾部专攻或路由；应投普适的块生成/选择/边界恢复机制。
5. **本轮主张**：以 `GRACE`（**G**eneralization via **R**obust **A**ction **C**hunk **E**nsembling）为总框架，把动作分块拆成四层：**生成（让块可信）→ 选择（返回前选块）→ 边界（检测承诺失效并恢复）→ 交付（T_a/N 与低抖动服务）**。
6. **优先级**：P0 = C0 pivot/协议匹配（工程底座）、C1 MH-Chunk 多时域+信任融合（主押注）、C2 T_a/N 联合选择+服务、C3 时序 verifier+固定 N Best-of-N；P1 = C4 边界前向一致性+恢复、C5 手中心相对动作、C6 演示检索、C7 演示缝合恢复数据、C8 评分步 prompt；P2 = C9 外源数据、C10 离散 chunk、C12 TTA；剪除 = 软自适应分块、自适应 N、步骤分独立排名、尾部专攻、跨 episode 在线记忆。
7. **目标**：先建立本地可复现基线（E0/E1），首次真机以「接口零拒绝、pivot/延迟/状态隔离正确」为底线；机制收益以离线消融+真机 A/B 为准。预览榜首 29.7% 仅作弱参考，不作为承诺；两轮迭代后再评估真实对标。

## 1. 赛事情报核实（2026-12-19）

### 1.1 官方状态与规则可达性

- 官网/挑战赛页：32 项真实世界桌面操作任务（抓取、放置、双手协调）；32,000 演示、169h；账号由官方邮件开通；流程：注册 → 登录 → 我的主页提交模型 → 预约测试 → 评测系统自动连接模型服务 → 真机评测 → 成功率/步骤分自动计算并实时上榜。
- 排行榜页与首页均显示「即将发布 / Coming Soon」；首页称按平均成功率与步骤分综合排序。榜单 JSON 存在 8 个模型记录，但页面尚未发布，且 `generated_from: gen_leaderboard.py`；本轮仅作为**弱先验**。
- 详细规则手册在飞书文档（中/英），需登录，本轮抓取正文失败；评测次数、干扰触发频率、计分细则、提交截止日期、N 台机器人数量、外部数据/模型合规性均待邮件或手册确认。
- 联系方式：challenge_support@unitree.com；官方 GitHub `unitreerobotics`、HF `unitreerobotics`、Discord、微信。

### 1.2 提交协议（github.com/unitreerobotics/unibot_submission README §1–§6）

- **策略三要素**：`metadata`（property → dict）、`get_action(obs)`、`reset()`（每 episode 开始调用一次）。
- **metadata**：`control_space`（`joint` / `ee`，互斥）；`obs_delta_indices`（同时决定发送哪些观测键 + 每键时间堆叠；偏移 ≤0 且严格递增；`observation.language` 只能 `[0]`）；`image_resize`（键 → `[H,W]`，评测端 `cv2.resize`）；`action_chunk_size`（T_a≥1，握手固定）；`token`。
- **观测**：4 路 RGB 480×640 uint8（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）；`left/right_arm [7]`；`left/right_ee_pose_gripper_base [6]`（xyz+rpy，base 系）；`left/right_gripper [1]`；`lower_body [15]`；`observation.language`（整局不变的 str）。
- **动作**：共享键 `meta.token`、`action.left/right_gripper [1]`、`action.pivot [7]`（下肢/重心目标）；joint 模式加 `action.left/right_arm [7]`；ee 模式加 `action.left/right_ee_pose_gripper_base [6]`。所有动作数组形状 `(T_a, dim)`、`float32`；`meta.token` 每步校验。
- **执行语义**：`get_action` 返回的 chunk index 0 先执行，然后按序执行其余步，直到评测端再次调用 `get_action`（README §3）。`example/run_client.py` 是串行 `get_action → env.step(chunk)`；`policy/web_policy.py` 的 `PolicyService` 单连接逐请求处理。**README 未承诺评测端在块执行期间预取/提前回调**；按最坏情况同步设计。
- **传输**：`web_policy.py` 对图像做 JPEG q95、subsampling=0；其余 ndarray 原始字节无损；只有 `obs_delta_indices` 声明的键会发送；`image_resize` 在评测端执行。
- **多机器人**：评测端对 N 台测试机器人随机顺序评测，每台机器人固定端口；提交需暴露从 8765 开始的 N 个连续端口；N 官方另行公布（README 示例 N=3）。共享后端必须**并发处理 + 按端口状态隔离**；`reset()` 必须清空本端口状态，不得跨端口共享历史。
- **§6 可信度**：评测记录每步 `get_action` 延迟及其波动、返回动作的统计规律/异常；这些指标可能随成绩展示；要求延迟平滑稳定、动作 well-formed、无异常离群。
- **协议约束推论**（表）：

| 能力 | 本协议下是否可用 | 说明 |
|---|---|---|
| RTC 式异步 inpainting / 执行中重规划 | 否（除非评测端未公开的预取） | 无块内观测；按同步最坏情况设计 |
| 自适应执行 T_a（按步/按接触切换） | 否 | `action_chunk_size` 握手固定 |
| 块内观测/事件触发 | 否 | 只在边界收到新 obs |
| 内部多时域预测/信任时域融合 | 是 | 仍在固定 T_a 内，不改变对外协议 |
| 返回前采样 N 块并选择（Best-of-N） | 是 | 延迟换成功率；必须固定 N 以稳定延迟 |
| 块边界前向一致性检测 + 恢复 | 是 | 唯一在线纠错点 |
| 跨端口/跨 episode 记忆 | 高风险，避免 | 状态隔离要求；规则未授权 |

### 1.3 数据与开源基线

- **官方数据**：32 个 `G1_Dex1_*` 数据集（HF collection `unitreerobotics/unibot-v1-challenge-dataset`），每任务约 970–1,530 episodes；LeRobot v3.0；30fps；4 相机 480×640 AV1；全部成功遥操；无失败/干扰/恢复片段。HangCup 样例：1,043 episodes、194,564 frames、8.8GB，平均 6.2s/episode；帧间隔 0.0333s 确认 30fps。总规模按官方挑战页 32k episodes / 169h（逐数据集相加约 33k）。
- **动作/观测细节**：`action.left/right_arm [7]` 绝对关节；`action.left/right_ee_pose_gripper_base [6]` 绝对 EE；`action.left/right_gripper` 标量（Dex1 范围 5.5→0.0，open→close）；`action.pivot [7] = [vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`；`action.base_command [4]`；`lower_body [15]`；另有 `gripper_controls [4]`、`left/right_leg [6]`、torso/waist 等。
- **pivot 实测样例**：HangCup/PlugInEthernet `[0,0,0,0,0.15,0,0.74]`；FoldTowel `[0,0,0,0,0,0,0.74]`；同一 episode 内恒定、不同任务不同。⇒ 必须按任务学习/查表，不能默认零。
- **相机映射（待核对）**：数据集 `head_stereo_left/right`、`wrist_left/right` → 提交 `cam_left_high/right_high`、`cam_left_wrist/right_wrist`；README 仅描述「Upper-left / Upper-right camera」，左右同侧关系需用真实观测或官方示例确认。
- **语言指令**：提交 `observation.language` 为整局任务指令；数据集 `meta/tasks.parquet` 的具体措辞未解码；评测措辞若不同需语言增强/提示。info.json 的 `generalization` 字段给出每个任务的未见物品与人为干扰 note（如 HangCup：杯子向后/向右；PlugInEthernet：把网线移开/把插口移开），可作为提示/数据合成先验。
- **UnifoLM-VLA-0 开源基线**：Qwen2.5-VL-7B + flow matching DiT 动作头；G1 常量 `NUM_ACTIONS_CHUNK=25`、`ACTION_DIM=16`、`PROPRIO_DIM=16`；约 8.9B 参数、18.3GB 显存、4 步扩散约 19.82ms/call；340h 真机数据预训；Base 检查点仅 12 任务；许可证 CC BY-NC-SA 4.0（参赛/提交合规需确认）。`predict_action` 从高斯噪声做 4 步 Euler 去噪，天然支持 batch N 采样；动作头含 `future_tokens` 与 state encoder。
- **UnifoLM 与接口的差距**：动作头 16D（双臂 14 + 双夹爪 2），不含 7D pivot；训练/推理输入图像键需从数据集相机名映射到提交键；Base 仅 12 任务，需在官方 32 任务上微调。
- **unitreerobotics/unitree_lerobot**：提供 LeRobot 数据转换/加载与 π0.5、GR00T 等训练支持；可作为数据管道参考（本轮未深入跑通）。

### 1.4 预览榜单定量（仅弱参考，2026-12-19 JSON）

| 模型 | 平均成功率% | 平均步骤分 | 平均时长 s | 步骤分/成功率 |
|---|---:|---:|---:|---:|
| MolmoAct2 / DexHacker | 29.7 | 39.0 | 44.02 | 1.313 |
| WALL-OSS-0.5 | 28.5 | 38.9 | 43.74 | 1.365 |
| DreamZero | 27.9 | 37.9 | 44.6 | 1.358 |
| Spirit-v1.5 | 25.9 | 34.4 | 45.2 | 1.328 |
| DM0 | 23.5 | 31.7 | 45.1 | 1.349 |
| PI-0.5 | 22.8 | 30.6 | 43.9 | 1.342 |
| GigaBrain-0 | 22.6 | 29.5 | 43.8 | 1.305 |
| GR00T N1.5 | 20.5 | 28.1 | 44.7 | 1.371 |

- **步骤分线性**：任务内 r(success, step)=0.986–0.999（均值 0.996）；全局拟合 `step ≈ 1.321×success + 0.51`，各模型残差 <1 分；任务级 r(avg_duration, success)=0.039，模型级 r=-0.186。⇒ 步骤分在这份 JSON 中不是独立信号，不能用来论证「失败部分分」；失败 episode 隐含步骤分（假设成功=100）约 9–15 分。
- **尾部/路由**：最差 5 任务（Plug In Ethernet / Unlock / Spell robot / Organize Stationery / Open Pill Bottle）拉到均值仅 +0.66pp，拉到逐任务 oracle +1.5pp；8 模型逐任务 oracle 均值 33.96%，只比榜首预览高 4.3pp；逐任务标准差约 5.6pp。⇒ 不是长尾/分工问题；是共享能力缺口。
- **预览任务极值**（仅参考）：平均最难 Plug In Ethernet 17.7%，平均最易 Stack Cups 30.3%；单模型单任务最高 Place Photo Frames 42.0%、Remove Pinned Note 40.3%。这些数值与「Coming Soon + 生成器公式」一起，强化了「预览/占位」判断。
- **结论**：不要把 29.7% 当真实目标；不要把步骤分当第二目标；不要把 worst-5 当主攻方向。真实基线以我们本地+首次真机评测为准。

## 2. 协议约束下的设计空间（本轮核心）

- **块承诺模型**：在 obs_t 上输出 a_{t:t+T_a}，块内开环；误差在 T_a 内累积；块边界才可观测。泛化五轴 = 五种让承诺失效的机制：位置（绝对目标错位）、干扰物/背景（视觉先验错位）、未见物品（语义/几何先验错位）、人为干扰（执行中世界状态改写）、执行噪声/延迟（状态偏离）。
- **三类干预 + 一个全局超参**：
  1. 生成：让块本身更可信（多时域训练、相对/手中心表示、评分步 prompt、协议匹配数据）。
  2. 选择：返回前从 N 个候选块中选（时序 verifier、固定 N、动作头 batch 采样）。
  3. 边界：检测承诺失效并恢复（前向一致性、检索/恢复策略/重规划）。
  4. 全局 T_a 与 N 的联合选择（延迟—开环误差 U 形；固定值稳定 §6 延迟）。
- **T_a / 延迟算术**（30fps；停顿占比 = L/(T_a/30+L)）：

| T_a | 块时长 | L=20ms | L=60ms | L=120ms |
|---|---:|---:|---:|---:|
| 8 | 267ms | 7.0% | 18.4% | 31.0% |
| 16 | 533ms | 3.6% | 10.1% | 18.4% |
| 25 | 833ms | 2.3% | 6.7% | 12.6% |

- **U 形**：更长 T_a 降停顿但增开环误差；RoboAgent 报告 chunk 40 相比 20 在 L2/L3 OOD 明显下降（如 L3 15 vs 40）；UnifoLM 原生 25，但本赛事泛化更重，T_a=8–16 可能更优。必须用 E1 的「动作误差 vs h」曲线选，不能拍脑袋。
- **延迟的新含义**：同步协议下机器人多在等待推理（停顿）；若评测端有预取/流水线，块首 1–2 帧会过时。训练期随机延迟/观测陈旧条件（delay conditioning）可作保险，不依赖协议改动。
- **World Model / hybrid 的定位**：在本协议下做 **critic 而非 actor**——用轻量前向模型/潜变量预测做 verifier（C3）与边界一致性（C4）；不做每步生成式 rollout，避免延迟与块内回调依赖。
- **RTC 等文献的可迁移部分**：RTC（NeurIPS 2025）的 inpainting/prefix conditioning 在同步协议下不可直接用；但「以已执行前缀为条件」可用于块边界的状态对齐。REMAC（ICLR 2026）的 masked action chunking 可直接作为训练正则。MoH（arXiv 2511.19433）的 multi-horizon 可映射为 C1。AAC（CVPR 2026）的动作熵自适应不能改 T_a，但可用于 C1 的信任时域/融合权重。

## 3. 创新点清单 v2（继承 / 新增 / 剪除）

### 3.1 总表

| ID | 名称 | 层 | 优先级 | 一句话动机 | 一句话差异 | 来源 |
|---|---|---|---|---|---|---|
| C0 | Pivot + 协议匹配数据管道 | 工程底座 | P0 | 7D pivot 必填且非零；接口/pivot 错则零分 | 显式 task→pivot + 模拟评测端传输 | 新增 |
| C1 | MH-Chunk 多时域 + 信任融合 | 生成 | P0 | 固定 T_a 下兼顾近端反应/远端规划 | 块内多 horizon 融合，不改协议 | 新增；MoH/REMAC 启发 |
| C2 | T_a/N 联合选择 + 低抖动服务 | 交付 | P0 | 延迟停顿与 OOD 的 U 形；§6 记录波动 | 固定全局 T_a/N + 固定 batch + 端口隔离 | 继承 R1 INV-05 升级 |
| C3 | 时序 verifier + 固定 N BoN | 选择 | P0 | 单次采样在偏移下易错；返回前可验证 | TeV 式对比 verifier + 固定 N + 步分只作辅助 | 继承 R1 INV-02，修正目标 |
| C4 | 边界前向一致性 + 恢复 | 边界 | P1 | 人为干扰块内不可见，边界才可见 | 承诺兑现检测 + 恢复模式；世界模型做 critic | 继承 R1 INV-01 升级 |
| C5 | 手中心 / 相对动作分块 | 生成 | P1 | 位置泛化轴；绝对动作脆弱 | 预测相对 EE delta，回加当前位姿 | 新增 |
| C6 | 演示检索增强 chunk 先验 | 选择/生成 | P1 | 32k 成功演示是非参数记忆 | 离线 demo 检索 + 候选/初始化，不跨评测 episode | 新增 |
| C7 | 演示缝合恢复数据 | 边界/数据 | P1 | 官方无失败/恢复数据 | 跨 episode 状态匹配构造恢复对 | 继承 R1 INV-03，改为拼接 |
| C8 | 评分步 prompt + 部件 grounding | 生成 | P1 | 官方评分步/干扰 note 是免费监督 | 子目标 prompt/辅助标签，动态进度提示 | 继承 R1 INV-07 升级 |
| C9 | 外源数据共训 | 数据 | P2 | 长期增多样性 | 形态/动作对齐成本高 | 继承 R1 INV-06 |
| C10 | 离散 chunk token + beam search | 选择 | P2 | 连续 flow 头的替代路线 | 需 VQ/自回归改造 | 新增（缓） |
| C11 | 跨 episode 在线记忆 | 选择 | 剪除 | 在线成功记忆 | 状态隔离/规则风险 | 剪除 |
| C12 | 测试时视觉增强/TTA | 生成 | P2 | 视觉鲁棒性 | 多视图增延迟；候选来源 | 新增（低优先） |

### 3.2 P0 详卡

#### C0 · Pivot + 协议匹配数据管道（P0，工程必修）

- **动机**：`action.pivot [7]` 在两个控制空间都必须返回；真实数据非零、按任务恒定（0.15/0/0.74 等）；参考 stub 全零只是示例；UnifoLM-VLA-0 16D 动作头不含 pivot。另有相机键映射、图像 resize、JPEG q95、30fps、`obs_delta_indices` 堆叠、token 每步校验、N 端口状态隔离等接口约束。任何一项错都可能直接零分或姿态异常。
- **与现有做法差异**：不是「把 VLA 16D 动作直接填进接口」，而是把 pivot 当作显式任务条件（表/回归头）、把评测端传输（resize/JPEG/堆叠/只发声明键）纳入训练/推理预处理、把 `run_client.py` 与 N 端口状态隔离纳入 CI 式验收。
- **可行性**：高。pivot 每任务众数即可查表；32 类任务；7 维中主要是 pivot_4/height；无需 GPU。
- **所需资源**：32 个数据集的 `meta/info.json` + 少量 parquet 行；提交 repo；本地 `run_client.py`；无额外算力。
- **实现步骤**：
  1. 遍历 32 数据集，统计每任务 pivot 众数/方差、夹爪范围、相机/状态/动作键、episode 长度；生成 `task→pivot` 表。
  2. 实现 `UniBotPolicy`：metadata（control_space、obs_delta_indices、image_resize、T_a、token）；`reset()` 清本端口状态；`get_action()` 返回全部必填键（`meta.token`、`action.pivot`、左右 gripper、joint 或 ee 键）。
  3. 数据管道：LeRobot → 训练样本；相机键映射；状态/动作归一化；pivot 标签；多时域目标；模拟评测端 resize/JPEG/堆叠。
  4. 用 `run_client.py` 本地跑通（零 `ACTION REJECTED`）；模拟 N 个端口/请求，检查 reset 与历史隔离。
  5. 可选：language→task id 分类/回归 pivot；未见措辞用 VLM 特征回归/最近邻，异常时回退到安全默认姿态（需验证）。
- **验收/通过线**：本地 `run_client` 零拒绝；pivot 与数据集众数一致；所有键 shape/dtype/token/未知键检查通过；N 端口无串扰；模拟 JPEG q95 + resize 后动作/精度可接受。
- **风险与回退**：pivot 语义/单位与评测端不同（先邮件/真机核对）；相机左右映射错（用真实观测核对）；语言措辞不同（分类器+回退）；pivot 随未见场景变化（回归头而非纯查表）。

#### C1 · MH-Chunk：多时域动作分块 + 块内信任时域融合（P0，主押注）

- **动机**：T_a 固定、块内无观测；长块降延迟但增开环误差/OOD 风险，短块反应快但停顿多/丢时序抽象。MoH 多 horizon 与隐式 ensemble 文献说明多时域可同时利用短/长时域；REMAC 指出块内不一致会伤性能。目标：在同一个固定 T_a 块内实现「近端短时域、远端长时域」的内部自适应，不改协议。
- **与现有做法差异**：不做「软自适应分块/执行中切换」（协议不允许）；训练多个 horizon 或 horizon-conditioned 预测，推理时融合；加 REMAC 式 action-token mask、随机延迟/历史条件；把多时域预测作为 C3 的候选来源（可选）。pivot 头并入联合训练/输出。
- **可行性**：高-中。UnifoLM 动作头已支持 chunk=25；加 horizon embedding/prefix loss 是中等工程；推理 K=2–4 个 horizon batch，VLM 只编码一次；官方 32k 演示可直接生成多时域标签。
- **所需资源**：数据先取 5–8 任务子集（约 5–8k eps），后续全量 32k；算力 1×A100 80GB 首选（LoRA/部分解冻），4090 24GB 需量化+LoRA；接口不变；T_a 可设 16 或 25。
- **实现步骤**：
  1. 数据/动作归一化；构建 T_a=16/25 chunk 样本；pivot/gripper 单独归一化。
  2. 动作头加 horizon embedding h∈{4,8,16,25} 与 prefix flow-matching loss（或共享 decoder 输出 H_max，按 prefix 加权）。
  3. 加 REMAC 式随机 mask 未来 action tokens（如 30–50%）；加随机观测历史偏移/延迟 d（模拟陈旧 obs/预取）作为条件。
  4. 推理：VLM 编码一次；batch K 个 horizon 去噪；得到 K 个 chunk；计算每步跨 horizon 方差/一致性；近端加权短 horizon，远端用长 horizon；输出完整 T_a。
  5. 离线 E1：held-out 上测 action error vs h、单 horizon vs 多时域、mask/延迟消融；测 P50/P99 延迟。
  6. 真机：先少任务/单任务验证，再全量；与同 T_a 单时域基线 A/B。
- **验收/通过线**：E1 多时域不劣于最佳单时域，且短前缀误差更低；延迟增量 <25%（K=2–4 动作头 batch）；真机成功率/步骤分优于同 T_a 基线；无动作抖动/异常；pivot/夹爪平滑。
- **风险与回退**：多时域不一致导致融合抖动（一致性门控/只取两档）；K 倍动作头延迟（K=2 或共享噪声）；训练目标冲突（分阶段训练）；无本地闭环模拟器（离线+真机）；评测端预取未知（delay 条件仅作保险）；显存不足（LoRA/量化/共享后端）。

#### C2 · T_a/N 联合选择 + 低抖动服务（P0，交付底座）

- **动机**：§6 记录每步延迟、波动与动作异常并可能展示；T_a 与 N 决定延迟/停顿和块承诺风险；N 端口共享后端需要并发与状态隔离；`image_resize`/`obs_delta_indices` 可直接减负载。
- **与现有做法差异**：不做每步自适应 N/T_a；固定全局 T_a/N、固定 micro-batch、固定图像尺寸；以离线 E1+压测选择，避免动态 shape/动态 N 导致延迟方差；共享后端按端口隔离状态。
- **可行性**：高。复用 `example_policy.py`/`web_policy.py`；UnifoLM 约 20ms/call；共享后端或每端口独立副本均可。
- **所需资源**：提交 repo；1 张 GPU（共享）或 N 张 GPU（独立）；本地并发压测脚本；网络/磁盘监控。
- **实现步骤**：
  1. 压测 UnifoLM：T_a∈{8,16,25} × N∈{1,2,4,8} × 图像 resize 方案；记录 P50/P95/P99、显存、动作头耗时。
  2. 用 E1 误差 vs h 曲线 + 停顿占比估计成功预算；优先 T_a=16（或按模型支持 12/20）。
  3. 实现固定 N 的 batched 动作头采样（VLM 编码一次；噪声 batch）；固定 micro-batch；预分配缓冲。
  4. 多端口：每端口独立 policy state（reset 清空）；共享后端用请求队列/端口 id 隔离；绝不共享历史/缓存。
  5. 观测裁剪：只声明模型需要的键；`image_resize` 到模型输入；必要时在训练端模拟 JPEG q95。
  6. 线上：每步记录 latency/动作 min-max/NaN/跳变；异常回退到安全默认/上一有效姿态；超时保护。
- **验收/通过线**：N 端口并发无串扰；P99 增量在预算内（目标每步 <100ms 或按离线预算）；无 NaN/Inf/异常跳变；T_a/N 在 E1 上最优或近优；共享后端吞吐满足 N 机器人。
- **风险与回退**：评测端超时阈值未知（先保守 T_a=16/N=1，再上调）；N×显存（UnifoLM 18.3GB/副本，N=3≈55GB；24GB 用共享）；4 路图像×堆叠带宽（resize/少帧）；动态 batching 方差（固定 batch）；pivot/夹爪异常（范围裁剪+监控）。

#### C3 · 时序 verifier + 固定 N Best-of-N（P0，第二增长）

- **动机**：泛化偏移下单次采样错误率高；flow matching 可从噪声采样 N 个候选；TeV 证明时序验证器可用成功演示训练；返回前选块是同步协议下唯一「选择」杠杆。步骤分不是独立排名信号（已纠正），仅作训练期辅助值头。
- **与现有做法差异**：不用「步骤分价值」当独立排名目标；用 TeV 式正/负 chunk 对比 + 前向一致性分数；固定 N 避免延迟方差；推理在动作头 batch 内完成，VLM 只编码一次；候选与 C1 多时域共享。
- **可行性**：中高。正样本=演示 chunk；负样本=同 episode 时间偏移、加噪、跨任务、跨 episode、过期 chunk；verifier 用轻量 transformer/MLP 输入 action chunk + state +（可选）DINOv2 特征；训练成本远低于 VLA；N=4 动作头延迟可接受。
- **所需资源**：官方演示（无需失败数据）；1 GPU；无接口改动；离线评估脚本。
- **实现步骤**：
  1. 构建正/负 chunk 对：正=演示 (obs_t, a_{t:t+h})；负=时间偏移 h'、高斯噪声/缩放、跨任务、跨 episode、gripper 翻转、过期块。
  2. 训练 verifier：输入 chunk 动作 + 当前状态（+可选 wrist/head 视觉特征）；loss=对比/BCE/Bradley-Terry；加前向一致性辅助头（预测未来 EE/夹爪/latent）。
  3. 推理：VLM 编码一次；动作头 batch 采样 N（可加 C1 多时域）；verifier 打分；选最高；N=4 起步，N=8 只在离线有增益时启用。
  4. 离线：held-out AUC；Best-of-N oracle vs verifier-selected 的动作误差；扰动鲁棒性；延迟。
  5. 真机：与同 T_a/N=1 对比；若无增益或延迟过高，回退 N=1 或仅监控。
- **验收/通过线**：held-out 正负样本 AUC>0.85（目标 0.9+）；N=4 选择后动作误差低于 N=1；真机成功率有可测提升或至少不降；P99 在 C2 预算内。
- **风险与回退**：verifier 过拟合演示分布/未见物品失效（合成负样本+集成+仅作候选排序）；N 倍延迟（固定 N=4，动作头 batch）；偏向平滑/均值导致多样性坍塌（保留熵/多样性约束）；真实失败分布未知（在线校准/只回传高分）；N=1 安全回退。

### 3.3 P1 详卡

#### C4 · 边界前向一致性监控 + 恢复（P1）

- **动机**：同步协议只有块边界观测；人为干扰/执行偏差在块内发生，下一块开始才能看见；需要「承诺是否兑现」的检测与恢复。官方没有失败/恢复数据，但成功演示可训练前向模型。
- **与现有做法差异**：R1 的 SPM 是步骤进度监控；本轮改为**块边界前向一致性**：用前向模型预测执行完当前块后的 EE/夹爪/视觉 latent，与下一观测比较；恢复由策略/检索/prompt 提供，不假设块内中断。
- **可行性**：中。轻量前向模型（EE/夹爪/latent）可在成功演示上训练；阈值用 held-out 干净数据校准；每块一次，延迟小；恢复模式可先用规则+prompt。
- **所需资源**：官方演示；1 GPU（DINOv2/CLIP 特征可离线抽取）；接口不变（需保存上一块动作/状态）。
- **实现步骤**：
  1. 离线抽取观测特征（EE/夹爪/物体 latent/腕部视觉特征）。
  2. 训练 f(obs_t, chunk) → 预测 obs_{t+T_a} 的 EE/夹爪/latent；在 held-out 干净演示上校准误差分布。
  3. 推理：保存上一块；下一边界用新 obs 计算前向误差；超过阈值（如 95/99 分位）触发恢复。
  4. 恢复模式：a) 重新规划（正常 `get_action` + recovery prompt）；b) 缩短信任时域（只用短 horizon 预测）；c) 检索/恢复块（C6/C7）；d) 安全回退（保持/停止，按规则）。
  5. 离线：合成扰动（时间偏移/动作噪声/状态替换）测检测 AUC；真机：human disturbance 任务测恢复率。
- **验收/通过线**：干净演示误报率 <5%；合成扰动检测 AUC>0.8；真机干扰场景恢复成功率有提升；前向模型延迟 <10ms。
- **风险与回退**：未见物品/背景误报（阈值保守+只在高置信触发）；块内无法止损（只边界）；恢复策略覆盖不足（先 prompt/重规划，再检索）；误报导致抖动（连续两次/状态机确认）；阈值漂移（在线监控、离线重校准）。

#### C5 · 手中心 / 相对动作分块（P1）

- **动机**：位置泛化是五轴之一；绝对动作/坐标系在物体/桌面位置偏移时脆弱；相对/手中心表示在文献中有 OOD 增益（相对轨迹 +5.9–7.4%；SE(3)-equivariant diffusion）；腕部相机天然手中心。
- **与现有做法差异**：多数基线输出绝对关节/EE 目标；我们把模型输出改为相对 EE 增量/手中心表示（或 delta joint），推理时加当前观测位姿/关节得到绝对目标再返回；配合同步位置/旋转增强。无需改接口（ee 或 joint 模式）。
- **可行性**：中。数据已有 `action.left/right_ee_pose_gripper_base` 与状态；需要坐标变换、rpy 连续性处理（内部旋转矩阵/四元数）、归一化；可在 ee 模式训练；joint 模式需 IK 或 delta joint（更复杂）。
- **所需资源**：官方演示；1 GPU；ee 模式；需验证评测端 ee 语义；无接口改动。
- **实现步骤**：
  1. 验证 ee 模式动作语义/单位；实现 rpy↔rotmat/quat 与 wrap；构建相对 EE 目标（Δpose over chunk）。
  2. 训练/微调模型预测相对动作；推理 `a_abs = compose(current_ee, Δ)`；夹爪/pivot 保持绝对/任务常量。
  3. 数据增强：随机平移/旋转物体/背景（图像变换需保持动作标签物理一致；至少训练相对表示+多坐标系 base/torso 输入）。
  4. 离线：held-out 动作误差；位置偏移合成测试；真机：position 泛化任务。
  5. 与 C1/C3 组合，消融相对 vs 绝对。
- **验收/通过线**：相对表示在 held-out 不劣于绝对；真机位置泛化提升；无旋转跳变/IK 失败。
- **风险与回退**：评测端 ee 控制行为未知（先核对/小规模验证）；IK 限位/奇异点（ee 模式下先验证可达性）；rpy 奇点（四元数/旋转矩阵）；相对动作漂移（每块用当前观测重置，漂移仅块内）；数据分布差异（混合绝对/相对或只替换输出层）。

#### C6 · 演示检索增强 chunk 先验（P1）

- **动机**：32k 官方演示是强非参数记忆；相同任务/相似状态的演示块可提供先验；检索可作为 Best-of-N 候选、flow matching 初始化或边界恢复块；对位置/未见物品有类比作用；完全离线、无新数据。
- **与现有做法差异**：不训练新 VLA；建 observation/action 检索库；只在离线演示库检索（不跨评测 episode，避免规则风险）；与 C3/C4 共享检索结果。
- **可行性**：中。DINOv2/CLIP 特征 + FAISS；每任务建索引；关键帧降采样；存储/延迟可控；需评估检索质量。
- **所需资源**：32k 演示；1 GPU 抽特征（可离线批量）；存储约 GB 级；FAISS CPU/GPU；接口不变。
- **实现步骤**：
  1. 关键帧采样（每 5–10 帧）；抽取 head/wrist 特征 + state；存动作 chunk。
  2. 建每任务/全局 FAISS 索引；检索 top-K；按夹爪/阶段/动作一致性过滤。
  3. 用途 A：加入 C3 候选；用途 B：作为 flow matching 初始噪声/少步去噪；用途 C：作为 C4 恢复块。
  4. 离线：top-1 动作误差、检索块与 GT 一致性、延迟；真机 A/B。
- **验收/通过线**：离线 top-1 误差低于基线；加入候选后 Best-of-N 指标提升；检索延迟 <5–10ms；规则合规。
- **风险与回退**：检索到错误阶段/任务（过滤+阶段特征）；未见物品检索失效（不强行使用）；索引大/延迟（降采样/IVF）；规则不允许（只用官方训练演示，邮件确认）；图像压缩/缩放域差（索引时模拟 JPEG/resize）。

#### C7 · 演示缝合恢复数据（P1）

- **动机**：官方全是成功演示，没有失败/干扰/恢复；人为干扰轴需要恢复数据；演示缝合可从成功数据合成「受扰状态→恢复块」对，无需新真机采集。
- **与现有做法差异**：R1 的干扰注入数据引擎偏生成式图像编辑；本轮用**跨 episode 状态匹配拼接**（找相似状态，取恢复段），更贴数据、可离线验证；与 C4/C6 共享匹配。
- **可行性**：中低。需要状态/视觉匹配，拼接动作的动力学可行性需筛选；训练恢复条件策略/适配器；验证只能离线+真机。
- **所需资源**：官方演示；1 GPU；离线匹配/筛选；无接口改动。
- **实现步骤**：
  1. 用观测/状态特征建跨 episode 匹配；找「当前状态 S 在另一演示中出现」的后续片段。
  2. 构造 (obs_S, recovery chunk from matched future) 对；过滤动作差异/夹爪/阶段；标注恢复类型（re-grasp / re-position / re-insert）。
  3. 训练恢复条件策略（recovery token/prompt 或独立 LoRA）；由 C4 触发/融合。
  4. 离线：匹配对人工抽检、动作可行性；真机：干扰任务恢复。
- **验收/通过线**：匹配对人工抽检可行率 >70%；恢复微调在离线恢复集上误差下降；真机干扰恢复有增益。
- **风险与回退**：拼接动作不可执行（动力学/夹爪筛选）；匹配错阶段（阶段标签+人工抽检）；负迁移（小学习率/LoRA/只作恢复专用）；恢复分布有限（仅作补充，不替代主策略）；优先级低于 C4/C6。

#### C8 · 评分步 prompt + 部件 grounding（P1）

- **动机**：官方 info.json 公开每任务评分步骤（HangCup：抓杯把 50 + 挂上 50；PlugInEthernet：抓网线 30 + 持网口 30 + 插入 40）和泛化 note（杯子向后/向右；把网线/插口移开）；这些是任务分解与干扰先验，可作为语言 prompt/辅助监督，不改模型结构。
- **与现有做法差异**：R1 的部件 grounding 升级为「官方评分步 → 子目标 prompt/辅助标签」；与 C4 进度监控联动动态选子目标；对未见物品/干扰 note 做提示增强。
- **可行性**：高。解析 32 个 info.json + prompt 模板；可在 policy server 内替换/扩展 `observation.language`；可选轻量进度分类器；训练成本低/无。
- **所需资源**：task info.json；无 GPU；本地测试；接口不变。
- **实现步骤**：
  1. 整理 32 任务评分步与 generalization note（已核实 HangCup/PlugInEthernet 等；全量补齐）。
  2. 设计 prompt 模板：任务 + 当前子目标 + 部件/affordance + 可能的干扰提示；控制长度；与模型训练语言一致。
  3. 可选：用 EE/夹爪/视觉状态估计当前步骤，动态选子目标；与 C4 联动。
  4. 离线：演示上验证 prompt 的动作误差；真机 A/B。
- **验收/通过线**：prompt 不导致动作退化；评分步/干扰任务有增益；延迟增量可忽略。
- **风险与回退**：VLM 对长 prompt 不敏感/漂移（短模板/消融）；评测 language 与训练分布不同（保留原句+附加）；过度提示错误子目标（仅在置信时附加）；合规（只用公开 info.json）。

### 3.4 P2 与剪除

| ID | 名称 | 动机 | 差异 | 可行性 | 资源 | 步骤 | 风险 | 结论 |
|---|---|---|---|---|---|---|---|---|
| C9 | 外源数据共训 | 长期增物体/场景多样性 | 与官方混合+动作对齐 | 低-中 | 大量算力/数据工程 | 选同形态数据→重定向→混合→消融 | 形态差异/负迁移/合规 | P2，P0/P1 有正结果后 |
| C10 | 离散 chunk token + beam search | 连续 flow 头的替代 | VQ/自回归改造 | 低-中 | 大算力/新架构 | 动作 tokenizer→自回归→beam | 工程大/延迟/精度 | P2，暂缓 |
| C11 | 跨 episode 在线记忆 | 成功经验复用 | 在线检索 | 低+规则风险 | 规则确认 | 不推荐 | 状态隔离/违规 | **剪除** |
| C12 | 测试时视觉增强/TTA | 视觉鲁棒性 | 多视图/裁剪集成 | 高 | 额外推理 | 与 C3 候选共享 | 延迟/收益小 | P2，低优先 |
| — | 软自适应分块 | R1 INV-04 | 执行中切换 | 协议不允许 | — | — | 无块内回调 | **剪除**（改为 C1 内部信任时域） |
| — | 自适应 N | 节省延迟 | 每步变 N | 高但风险 | — | — | §6 延迟方差 | **剪除**（固定 N） |
| — | 步骤分独立排名目标 | R1 INV-02 | 步分价值头 | 高但无独立信号 | — | — | 预览步分线性 | **降级**为辅助监督 |
| — | 尾部任务专攻 | R1 结论 | 聚焦 worst-5 | 高但上限低 | — | — | oracle 仅 +4.3pp | **剪除** |

## 4. GRACE 系统架构（MVP 伪代码级）

```
obs (4 cams + state + language)
  -> [C0 Protocol adapter]
        camera key map; image resize/JPEG sim; obs stacking;
        language/task id; task->pivot table (or pivot head)
  -> [VLM encoder: Qwen2.5-VL]  (encode once per get_action)
  -> [C1 MH-Chunk action head]
        K horizon queries {4,8,16,25} / N noise samples
        -> K*N candidate chunks (T_a x 23D joint or T_a x 21D ee)
        -> trust fusion: near-term short horizon, far-term long horizon
  -> [C3 Temporal verifier]
        score candidates (action + state [+ visual]); pick argmax (fixed N)
  -> [C4 Boundary monitor]
        on next boundary: forward consistency(prev obs, prev chunk) vs actual
        if mismatch > threshold -> recovery mode (prompt / short trust / retrieval)
  -> action dict
        meta.token; left/right gripper; action.pivot [7];
        joint: left/right_arm [7]; ee: left/right_ee_pose_gripper_base [6]
        shape (T_a, dim), float32
```

- **动作维度**：joint 模式 = 7+7+1+1+7 = 23D；ee 模式 = 6+6+1+1+7 = 21D。UnifoLM-VLA-0 原生 16D；C0/C1 需加 7D pivot 头（或任务查表），可联合训练。
- **服务拓扑**：若 N 小/显存足，每端口独立进程副本（最稳，N=3 需 ~55GB 显存）；否则共享 VLM+动作头后端，按端口 id 隔离 history/`reset`，固定 micro-batch 调度，VLM 编码一次 + 动作头 batch N；禁止跨端口共享状态。
- **安全回退**：任何异常（NaN、pivot 越界、动作跳变、超时）→ 上一有效动作/安全保持；N=1 单时域无 verifier 是最终回退路径。

## 5. 实验设计与通过线

> 本地没有官方真机模拟器；`example_env.py` 只校验动作形状/键，不模拟物理。所有闭环结论只能来自官方远程评测；本地做离线机制验证与压测。每次远程评测前冻结代码/配置并记录 T_a/N/数据版本。

| 实验 | 内容 | 指标 | 通过线 |
|---|---|---|---|
| E0 接口合规 | `run_client.py` + N 端口并发 + 异常/超时 | 拒绝次数、串扰、状态隔离 | 零拒绝；无串扰 |
| E1 块误差曲线 | held-out 演示：action error vs h=1..25；T_a 选择；C1 多时域/mask/delay 消融 | L1/L2 动作误差、前缀误差、延迟 | 多时域≤最佳单时域；T_a 选 8/16/25 有数据支撑 |
| E2 verifier | held-out 正/负 chunk AUC；N=4/8 选择后动作误差 | AUC、BoN error、延迟 | AUC>0.85（目标 0.9）；N=4 优于 N=1 |
| E3 边界监控 | 干净演示误报率；合成扰动检测 AUC；恢复离线可行性 | FPR、AUC、恢复误差 | FPR<5%；AUC>0.8；恢复抽检>70% |
| E4 检索 | top-1 动作误差；检索块加入 BoN 的增益；延迟 | L1/L2、延迟 | 优于基线；延迟<10ms |
| E5 服务压测 | N 端口并发、T_a/N 组合、resize 方案 | P50/P95/P99、显存、吞吐 | P99 在预算；无串扰/异常 |
| E6 远程评测 | 首次基线 → P0 机制 → P1 机制；按任务/轴分组 | 官方成功率/步骤分、动作异常、延迟 | 首次零接口错；消融为正；再迭代 |

- **数据划分**：info.json 列出的每任务 5 个示例 episode 先核查是否在训练集；本地验证留出 held-out episodes；避免泄漏。评测端任务/变体可能超过训练分布，离线指标只作筛选。
- **步骤分**：本地用官方评分步做辅助标签/离线进度评估；远程以官方返回为准。不使用预览 JSON 的步骤分做优化目标。

## 6. 资源、算力与时间表

- **数据**：官方 32 任务/约 32k eps/169h；先 5–8 任务子集约 5–8k eps 迭代，再全量。HangCup 单数据集约 8.8GB（4 相机 AV1）；全量存储/解码需规划。
- **算力**：UnifoLM-VLA-0 推理约 18.3GB 显存、约 20ms/call；LoRA/部分解冻训练建议 1×A100 80GB；若只有 4090 24GB，用 4-bit 量化+LoRA/梯度检查点，或先用小型 BC 基线做 E1/E2 机制验证，再迁移到 UnifoLM。多端口独立副本 N=3≈55GB；24GB 必须共享后端+并发调度。
- **账号/评测**：challenge_support@unitree.com 申请账号；按官方流程预约评测时段；N/截止日期/规则待确认；评测时段有限，先本地 E0–E5 再上真机。
- **建议时间表**（官网无公开截止日期；按 4–6 周准备，若截止更早则压缩）：
  - Week 1：C0 + 数据管道 + UnifoLM 本地推理 + E0/E1 初版。
  - Week 2：C1 pilot（多时域/mask/融合）+ C2 服务压测；E1/E5。
  - Week 3：C3 verifier；E2；首次远程基线提交（先 N=1/T_a=16，确认 pivot/相机/语言）。
  - Week 4：C4/C5/C6/C8 pilot；E3/E4；第二次远程 A/B。
  - Week 5–6：C7 视收益；全量微调/消融/最终提交；整理风险与结果。

## 7. 风险登记与回退

| 风险 | 概率/影响 | 缓解 | 回退 |
|---|---|---|---|
| 预览榜单非真实，29.7% 不可对标 | 高/中 | 只作弱先验；本地+真机自建基线 | 以首次真机为准 |
| 评测端预取/提前回调未知 | 中/高 | 按同步最坏情况设计；delay 条件作保险 | 若确认预取，再启用 RTC 式 prefix 条件 |
| pivot 语义/单位/默认值错 | 中/高 | C0 核对；数据集 task→pivot；真机小规模验证 | 安全默认姿态+人工核对 |
| 相机左右映射/语言措辞不一致 | 中/高 | 真实观测核对；语言增强/短 prompt | 保留原 language+附加 |
| 显存不足/N 端口并发 | 中/高 | 共享后端/量化/LoRA/固定 batch | 降低 N/缩小模型/独立端口 |
| verifier 过拟合/负样本不匹配 | 中/中 | 合成负样本+集成+固定 N=4 | N=1；仅监控 |
| 前向模型误报/遮挡 | 中/中 | 阈值保守+连续确认+只在边界 | 仅记录不触发恢复 |
| 未见物品/背景 OOD | 高/中 | C5/C6/C8+数据增强；不强行检索 | 保守 chunk/回到基线 |
| 训练新机制负迁移 | 中/高 | 小学习率/LoRA/分阶段；离线/真机消融 | 回滚基线；只保留正收益模块 |
| 动作异常/抖动 | 中/中 | 范围裁剪/平滑/异常监控；§6 记录 | 安全保持/上一有效动作 |
| 规则/许可证（CC BY-NC-SA） | 中/高 | 邮件确认参赛/提交/外部数据合规 | 换基线/只用官方数据 |
| 评测时段/截止日期未知 | 中/高 | 尽早邮件；先本地 E0–E5 | 优先提交最小合规基线 |
| 数据泄漏（示例 episode 在训练集） | 中/中 | 核查划分；留出 held-out | 重新划分/只报 held-out |

## 8. 来源清单（检索日期 2026-12-19）

- **官方站**：https://unibot.unitree.com/ （Home）；https://unibot.unitree.com/challenges.html （Challenges）；https://unibot.unitree.com/leaderboard.html （Leaderboard）；https://unibot.unitree.com/runs.html （Runs）。
- **榜单 JSON**：https://unibot.unitree.com/leaderboard_data.json （`generated_from: gen_leaderboard.py`；8 模型；页面 Coming Soon；视为预览）。
- **任务卡**：https://unibot.unitree.com/tasks_v2/{slug}/info.json （已核实 hang_the_cup、plug_in_ethernet、fold_towel、spell_robot、organize_stationery、stack_bowls_three 等；含评分步与 generalization note）。
- **提交接口**：https://github.com/unitreerobotics/unibot_submission （README §1–§6；`example/example_policy.py`、`example/example_env.py`、`example/run_client.py`、`example/run_server.py`、`policy/web_policy.py`）。
- **数据集集合**：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （32 datasets；每项约 970–1,530 eps；30fps；640×480；AV1；LeRobot v3.0）。
- **样例数据集**：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （1,043 eps / 194,564 frames / 8.8GB；action/obs 键；pivot；gripper 5.5→0）；meta：`.../resolve/main/meta/info.json`；行数据：`https://datasets-server.huggingface.co/rows?dataset=unitreerobotics%2FG1_Dex1_HangCup...`（已核对 pivot/时间戳）。
- **开源基线**：https://github.com/unitreerobotics/unifolm-vla （UnifoLM-VLA-0；`src/unifolm_vla/rlds_dataloader/constants.py`：chunk=25/action=16/proprio=16；`src/unifolm_vla/model/modules/action_model/DiT_ActionHeader.py`：flow matching、batch 采样；`src/unifolm_vla/model/modules/vla/unifolm_vla.py`；训练 yaml：4 步推理、repeated diffusion steps）。
- **数据工具**：https://github.com/unitreerobotics/unitree_lerobot （LeRobot 数据转换/训练支持；π0.5、GR00T 等）。
- **规则手册（需登录，正文未抓取）**：中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh 。
- **联系**：challenge_support@unitree.com；官方 GitHub / Hugging Face / Discord / 微信（首页）。
- **文献（方向参考；本轮未逐篇复核数值）**：
  - Real-Time Chunking（RTC，NeurIPS 2025；异步 chunk/inpainting，本协议不直接适用）。
  - REMAC（Masked Action Chunking，ICLR 2026；块内不一致）。
  - Mixture of Horizons（MoH，arXiv:2511.19433；多 horizon，自适应推理/吞吐）。
  - Adaptive Action Chunking（AAC，CVPR 2026；动作熵线索）。
  - TeV（Temporal Verification；时序 verifier，成功演示训练）。
  - Retrieve-then-Steer；Retrieval-VLA；RA-VLA（检索增强 VLA）。
  - DREAM-Chunk（潜世界模型 + 候选块）。
  - Median Temporal Ensembling；action chunking implicit ensembling / 「Why action chunking improves BC」。
  - 相对 vs 绝对动作轨迹（OOD 增益 5.9–7.4%）；SE(3)-equivariant diffusion policy。
  - RoboAgent（semantic augmentations；chunk 40 vs 20 的 OOD 下降）。
- **说明**：预览榜单的数值/排名不作为官方事实；飞书规则/截止日期/N/合规性待官方回复；文献数值用于方向判断，不作为提交保证。

## 9. 下轮迭代计划

1. **先验证**：生产 evaluator 是否预取/提前回调；T_a 控制频率；pivot 语义/单位；相机映射；评测 language 措辞；N/截止日期/规则/许可证（邮件+手册）。
2. **先实现**：C0 数据管道/接口合规；E0/E1；UnifoLM-VLA-0 本地推理与 T_a/N 压测；pivot 头/查表。
3. **再迭代**：C1 MH-Chunk pilot；C2 服务；C3 verifier；首次远程基线（N=1/T_a=16）；根据结果启用 C4/C5/C6/C8；C7 视收益；C9/C10/C12 暂缓。
4. **修剪规则**：任何机制若离线 E1–E5 无正收益或真机 A/B 负收益，立即回滚；verifier/监控只在高置信时启用；所有远程提交保留 N=1 安全回退。
5. **下轮重点**：用真实评测结果替换预览榜单作为基线；确定 T_a/N 与 P0 机制收益；决定是否投入 C5 相对动作与 C6 检索。

## 10. 一句话押注

**最值得押注：C1 MH-Chunk（多时域动作分块 + 块内信任时域融合）**——在同步固定 T_a 协议下，用近端短时域/远端长时域的内部融合直接对冲「块承诺在分布偏移下变 stale」这一最大泛化风险；C0/C2 是必须先做对的工程底座，C3 是第二增长曲线。
<!-- ARTIFACT:END -->