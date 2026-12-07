# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V4 / CARE-VLA v2 参赛创新研究（灵感循环 · 人形机器人 / Gazebo / 专利布局）· session r5 · 第 1 轮

**本轮随机灵感词**：人形机器人、Gazebo、专利布局
**上一轮基础**：UniBot-V3 / CARE-VLA v1（评分点里程碑进度头 RGPM + 腕眼跨视角一致性 W-XVC + 逻辑云边分层推理 LCES + 五轴定向增广 GS + 兼容性 harness COMPAT）。本轮不推倒重来：先核查事实（官网榜单/运行记录当前均为空快照；接口重读出两个关键新信号），再用三个灵感词对 v1 做深化、补强与剪枝，收敛为 **CARE-VLA v2**。

## 0. 本轮思考过程（先测量，再下注）

1. **榜单状态变化（重要）**：今天直接抓取排行榜页与新增的「运行记录 / Runs」页，两者当前均为空表 + "即将发布 Coming Soon"；上一轮（r4）记录的 8 条快照（榜首 MolmoAct/DexHacker 29.7% SR / 39.0 步骤分）已无法在公开页面复现。处理：把 29.7% 降级为**历史快照参考**，排名目标改为**绝对增益目标**；同时 Runs 页承诺"点击详情查看完整评测视频"——一旦上线，这就是**免费的对手失败视频诊断数据源**，列入监控清单。[leaderboard](https://unibot.unitree.com/leaderboard.html)、[runs](https://unibot.unitree.com/runs.html)（2026-12-07）
2. **接口重读出的两个新信号**（[README](https://github.com/unitreerobotics/unibot_submission)，2026-12-07）：
   - **`action.pivot[7]` 是每次 `get_action` 必须返回的 "shared" 动作键，官方语义 "Lower-body / pivot target"**。人形机器人全身通道其实存在：骨盆/下半身目标就是 pivot。r4 统计显示 pivot 近似恒定（HangCup 仅高度维 0.006 std）→ 演示里几乎没人挪身体；若位置泛化把物体放远，模型大概率没学过"挪骨盆够远处的物体"。机会：保守限幅的 pivot 调制（默认关闭）。
   - **README §6 明确：官方记录每步时延、波动、以及"返回动作的统计规律性"（statistical regularity of returned actions）用于结果可信度评估**。这直接打击 best-of-K 候选选择（K>1 引入动作方差与不规则模式）——v1 §4.5 的 K=2~4 默认值降级为 K=1，K>1 只留离线消融。
3. **数据特征级核查**：用 HF datasets-server 拉取 HangCup 特征表：`observation.state` 含 left/right_arm[7]、left/right_gripper[1]、**lower_body[15]**、left/right_leg[6]、left/right_ee_pose_gripper_base[6]、state_torso[6]、state_d435[6]、left/right_ee_pose_gripper_torso[6]、**waist_state_joint[3]**、recomputed_ee_valid。3+6+6=15 强烈提示 **lower_body[15] = 腰(3)+双腿(12)**——挑战观测里的 lower_body 很可能就是腰腿关节状态，可作为"被撞/失稳/干扰"的本体异常检测信号（人形机器人灵感的直接落点）。[features](https://datasets-server.huggingface.co/info?dataset=unitreerobotics%2FG1_Dex1_HangCup)（2026-12-07）
4. **任务卡复核**：HangCup `info.json` 复核成功：T01/Easy，评分点"抓住杯把 50 分 / 挂到杯架标记位置 50 分"；泛化字段具体到物体与方向（unseen_object_3"缺少红色杯子和塑料架子"、human_1"杯子向后"、human_4"杯子向右"）。RGPM 的原料不变。[info.json](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json)（2026-12-07）
5. **专利灵感的第一铲子**：Google Patents XHR 被反爬，改用 DuckDuckGo html 端点（`site:patents.google.com`），检索到一篇高度相关的在审申请：**US20260094437A1 / WO2026075893A1，GDM Holding LLC（Google DeepMind），"Systems and methods for task progress estimation using a generative model with shuffled video inputs"**，优先权 2024-10-01，公开 2026-04-02，发明人含 Danny Driess、Ted Xiao、Fei Xia、Dorsa Sadigh 等。内容：用 VLM 对乱序视频帧输出 0–100% 任务进度，用途含数据质控、成功检测、策略训练。**这是"视频任务进度估计用于机器人"的直接现有技术**——RGPM 若泛泛表述为"用模型估计任务进度"即撞车，差异化钉死三点：①监督源=**官方 32 任务评分点**（离散、有序、带权重、任务特定），不是通用连续进度；②弱标注=**本体事件（夹爪指令-观测残差、开合事件、语言-视频对齐）**，不依赖大 VLM 提示工程；③用途=**固定 chunk 远程 API 上的在线控制决策**（成功即停/停滞重规划/回退检测），不是离线数据质控。[US20260094437A1](https://patents.google.com/patent/US20260094437A1/en)（2026-12-07）
6. **Gazebo 落点核查**：官方**不提供仿真接口**（提交=真机远程 API），仿真只能离线用。生态核查：Unitree 官方 `unitree_ros` 提供 `g1_description` / `g1_d_description` / `g1_with_brainco_hand` URDF；DeepMind MuJoCo Menagerie 收录官方级 `unitree_g1`（含 MJX 与含灵巧手版本）；社区已有 Gazebo+G1 桌面操作先例（`sudo-apt-life-update/Gazebo-Manipulation` 螺丝刀托盘操作、`yangyang1978-1/g1-parcel-sorting-sim` 双手分拣）。结论：**仿真不进在线链路**（时延与视觉域都不允许），只做离线**数字孪生**：数据回放校验、候选块几何预检的标定来源、干扰剧本回放、位置轴增广的可达性投影；在线侧用无仿真的轻量运动学预检（Pinocchio FK/IK+自碰）承接孪生成果。[unitree_ros](https://github.com/unitreerobotics/unitree_ros)、[menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1)、[Gazebo-Manipulation](https://github.com/sudo-apt-life-update/Gazebo-Manipulation)（2026-12-07）
7. **专利布局的合规面**：底座 UnifoLM-WLA-1.0-Base 在 HF 标注 **Apache-2.0**（可商用/可修改），FTO 无障；r4 榜单前 8（MolmoAct、WALL-OSS-0.5、DreamZero、Spirit-v1.5、DM0、PI-0.5、GigaBrain-0、GR00T N1.5）几乎全是公开 VLA 基线 → 本赛事实质是"开源底座微调 + 系统工程"锦标赛，**可主张的空白在系统层**：评分点弱监督、夹爪残留事件、rubric 条件化的块评分。云边机器人推理专利密集（大厂多年布局）→ LCES 坚持**单机多端口**部署（官方 Approach 1/2 均在同一台机器上），不触碰跨网云编排专利域，作为工程实现而非创新点主张。[WLA-Base](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base)（2026-12-07）
8. **剪枝**：见 §2。最大一条：best-of-K 候选选择降级为 K=1 默认（README §6 动作统计规律性审查）；其次：榜单排名目标 → 绝对增益目标；RGPM 表述全面差异化以避开 GDM 专利。

## 1. 本轮核实事实（2026-12-07，接续 r4 F1–F12，重新编号）

| # | 事实 | 来源/备注 |
|---|---|---|
| F13 | 排行榜与运行记录页当前均为空表+Coming Soon；r4 的 8 条快照不可再复现，29.7%/39.0 降级为历史参考 | [leaderboard](https://unibot.unitree.com/leaderboard.html)、[runs](https://unibot.unitree.com/runs.html)，2026-12-07 |
| F14 | Runs 页承诺按 run 提供完整评测视频（"点击详情查看完整评测视频"）→ 上线后是头部模型失败诊断的免费数据源 | runs.html，2026-12-07 |
| F15 | `action.pivot[7]` 为必返回的 shared 动作键，官方语义 "Lower-body / pivot target"；joint/ee 互斥；动作目录含 left/right_gripper 指令 | [README §3](https://github.com/unitreerobotics/unibot_submission)，2026-12-07 |
| F16 | README §6：官方记录每步时延、波动、返回动作的统计规律性，用于结果可信度评估 → K>1 采样/路由有合规暴露 | README §6，2026-12-07 |
| F17 | HangCup 特征表：lower_body[15]；数据集另有 left/right_leg[6]+waist_state_joint[3]（3+6+6=15，指向腰+双腿）、state_torso[6]、state_d435[6]、*_ee_pose_gripper_torso、recomputed_ee_valid | [datasets-server info](https://datasets-server.huggingface.co/info?dataset=unitreerobotics%2FG1_Dex1_HangCup)，2026-12-07 |
| F18 | HangCup 评分点 50/50（抓杯把/挂上）；泛化扰动具体到物体与方向（缺少红色杯子、杯子向后/向右） | [info.json](https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json)，2026-12-07 |
| F19 | US20260094437A1/WO2026075893A1（GDM）：VLM+乱序帧的通用任务进度估计，在审（优先权 2024-10-01）；用途含数据质控/成功检测/策略训练 → RGPM 需按 §0.5 三点差异化 | [Google Patents](https://patents.google.com/patent/US20260094437A1/en)，2026-12-07 |
| F20 | G1 仿真资产齐备：unitree_ros g1_description/g1_d_description/g1_with_brainco_hand；menagerie unitree_g1（MJX、含手版本）；社区已有 Gazebo+G1 桌面操作/分拣项目 | GitHub API + 仓库页，2026-12-07 |
| F21 | UnifoLM-WLA-1.0-Base license = Apache-2.0（FTO 无障） | [HF](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base)，2026-12-07 |
| F22 | 32 任务/32k 演示/169h 再确认；提交流程=注册→登记模型→预约时段→平台连接真机评测 | [challenges](https://unibot.unitree.com/challenges.html)，2026-12-07 |
| F23 | 通用视觉伺服/抓取成功检测的专利检索本轮未完成（DDG 限流），列为下周 TODO；GDM 进度专利已核实 | 方法记录见产物 §9 |

## 2. 剪枝与纠错（r4 → r5）

| r4 | r5 处理 | 理由 |
|---|---|---|
| best-of-K 候选选择（K=2~4 默认） | **降级为 K=1 默认**，K>1 仅离线消融 | README §6 审查"动作统计规律性"；采样方差=合规暴露（F16） |
| 榜单排名目标（对标 29.7%） | 改为**绝对增益目标**（相对自建基线 +2~5 pts） | 榜单已清空，快照失效（F13） |
| RGPM 表述"进度头" | 全面差异化：评分点序数头 + 本体弱标注 + 在线控制用途 | 避开 GDM 专利（F19） |
| pivot=常数输出 | 升级为 **PMG 保守调制**（限幅残差、默认关闭、消融后启用） | pivot 是全身通道（F15），演示分布没学过挪身体 |
| LCES 云边分层 | 保留，明确**单机多端口**边界，FTO 通过 | 云边编排专利密集，不碰跨网域 |
| GS 五轴增广 | 保留，位置轴加 GDT 可达性投影 | Gazebo 灵感落地 |
| W-XVC | 保留（门控+最后一步伺服），评估挂到 GDT 干扰剧本 | — |

## 3. 痛点与机会（主线不变 + 本轮增量）

- **B1 最后一公里**（不变，最大）：接触密集的最后一步（插/挂/拉链/锁/合盖）是失分重灾区。本轮回填两个新杠杆：**GRE 抓取成败检测（失败即重抓）**与 **KPF 运动学预检（不可行块拦截）**。
- **B2 长程/双手**（不变）：RGPM 承接，标签源升级为 GRE 事件驱动。
- **B3 人为干扰**（不变+强化）：lower_body[15] 腰腿状态是"被撞/拉扯"的本体信号（F17）；干扰剧本在 GDT 里可复现（human_1"杯子向后"→ 脚本化推物）。
- **B4 时延**（不变）：LCES 单机多端口；K=1 后方差更低、调度更简单。
- **B5 五类泛化**（不变）：GS 承接，位置轴用 GDT 投影保证可达性。
- **B6 新增——演示分布缺口**：pivot 近恒定（r4 stats）说明演示里没有"挪身体够远处物体"的示范；位置泛化轴撞上模型没见过的行为。PMG 是唯一低风险补法（限幅+可关）。

## 4. 创新点清单（持续迭代，r5 版）

> 每点：动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险。I1–I2 主注，I3–I4 本轮新增，I5–I8 承接。

### I1 GRE 夹爪残留事件（新增 · 高优先）
- **动机**：抓取失败（空抓/滑脱）是 Easy/Medium 任务成功率损失的直接原因；观测有 `left/right_gripper`（实际开度）、动作有 `action.*_gripper`（指令开度），指令-观测残差是免费的抓取成败信号。
- **差异**：工业上抓取检测多用电流/力矩（专利密集）；我们不加任何传感器，只用接口内已有指令/观测对；且在 VLA 框架里一鱼两吃：①在线重抓触发器，②RGPM 里程碑弱标签（"抓住杯把"50 分的自动化标注）。
- **可行性**：纯规则+阈值；先 COMPAT 验证语义（指令是位置目标还是速度、单位、归一化）；无训练成本。
- **资源**：无 GPU；1 人日 + E0 验证。
- **步骤**：①E0 核对 gripper 指令/观测语义与单位；②统计 32 任务"闭合指令后残差分布"定阈值；③实现重抓原语（张开→回退 2–3cm→腕视修正→再闭合）；④接入 RGPM 标签源；⑤离线回放消融（注入失败→恢复率）。
- **风险**：指令与观测单位/时序不同步（E0 先行）；柔性物体（毛巾）残差语义弱 → 按任务类型开关。

### I2 RGPM 评分点里程碑进度头（承接 · 差异化强化）
- **动机**：官方评分点是免费的任务特定稠密监督；成功优先、步骤分 tie-break；长程任务需要阶段切换/停滞/回退信号。
- **差异（对 GDM 专利 F19）**：监督源=官方 32 任务评分点 vs 通用连续进度；标注=本体事件（GRE、夹爪开合、EE 位移、语言-视频 DTW）+160 例人工校准 vs 大 VLM 提示；用途=固定 chunk API 在线控制决策 vs 离线数据质控；结构=共享 backbone 的小序数头（单调约束）vs VLM 逐帧生成。
- **可行性**：32 info.json 解析脚本 + 弱标注管线（r4 已设计），本轮加 GRE 标签源。
- **资源**：1 GPU；1–2 人周标注校准。
- **步骤**：r4 §5.4 流程不变，第②步改为 GRE+开合事件优先、DTW 兜底。
- **风险**：弱标注噪声（人工子集校准）；跨任务过拟合（共享任务嵌入+正则）。

### I3 GDT 数字孪生离线环 + KPF 在线预检（新增 · 中优先）
- **动机**：官方无仿真接口，但候选 EE 块的可达性/自碰/桌碰是纯几何问题，不该占用真机评测时段；干扰剧本（杯子向后/向右）可在孪生里低成本复现。
- **差异**：不把仿真当训练主域（视觉域差大），只做几何/运动学级：①数据回放 FK 一致性校验；②KPF 预检参数标定；③干扰剧本回放生成"检测→重规划"评估对；④位置轴增广可达性投影。在线侧 KPF 只做 Pinocchio FK/IK+自碰（<1ms 级），不跑物理引擎。
- **可行性**：官方 URDF + menagerie MJX 模型 + 社区 Gazebo 先例（F20）；MuJoCo 起步更快（menagerie 原生），Gazebo 作为 URDF-first 备选。
- **资源**：CPU 起步；1–2 人周；无真机。
- **步骤**：①导入 G1 URDF+桌面/杯子占位几何；②回放 HangCup 数据对齐 FK；③实现 chunk 预检（IK 可达、自碰、桌碰）；④干扰剧本 YAML（对齐任务卡 human_note）；⑤预检蒸馏成 KPF 接入在线链路（只拦硬违规，其余打日志）。
- **风险**：URDF 与真机差异（KPF 只拦明显违规，误杀率进消融）；仿真工程量失控（只做 3 个代表任务）。

### I4 PMG pivot 保守调制（新增 · 低优先/默认关）
- **动机**：pivot[7] 是唯一全身通道（F15）；位置泛化可能把物体放到单臂舒适域边缘；演示里 pivot 近恒定 → 模型没学过挪身体。
- **差异**：不重训全身策略（危险），只做输出侧保守调制：pivot 输出=任务统计均值+限幅残差（水平 ≤2cm、高度 ≤1cm、姿态 ≤2°），残差由"进度+可达缺口"小头产生；lower_body 观测异常（腰/腿速度尖峰）→ 冻结 pivot 并 hold。
- **可行性**：输出侧改动小；平衡风险靠限幅+menagerie MJX 离线检查。
- **资源**：1 GPU（小头）；MJX 离线平衡检查。
- **步骤**：①统计各任务 pivot 均值；②限幅残差头离线训练；③MJX 检查骨盆小位移稳定性；④真机单任务灰度；⑤消融"开/关 PMG × 位置泛化轴"。
- **风险**：真机失稳（默认关闭、灰度先行）；收益不确定（演示无此类示范）。

### I5 W-XVC 腕眼跨视角一致性（承接，无变化）
门控+最后一步伺服；本轮仅把评估挂到 GDT 干扰剧本上。动机/步骤/风险见 r4。

### I6 GS 五轴定向增广（承接 + GDT 投影）
位置轴增广先经 GDT 可达性投影，剔除/拉回不可达标签；其余四轴不变（r4 §5.6）。

### I7 LCES 单机多端口调度（承接 + 合规边界）
坚持单机多端口（Approach 1/2）；不涉及跨网云端编排（专利域规避）；K=1 后调度更简单，尾延迟更低。

### I8 IPS 知识产权护栏（新增 · 流程项）
- **动机**：专利布局的落地：①FTO——底座 Apache-2.0（F21）；②现有技术——GDM 进度专利（F19）已迫使 RGPM 差异化；③防御性公开——评分点弱监督、GRE 事件、rubric 条件化块评分，组合成赛后技术报告（时间戳留痕）；④监控——官方 Runs 页上线即抓取头部模型失败视频做诊断；每周一次专利/官网复查。
- **资源**：0.5 人周建立流程，之后每周 0.5 小时。
- **风险**：检索覆盖不足（方法与 TODO 记录在产物 §9）；比赛保密义务优先于一切公开。

## 5. 统一命题：UniBot-V4 / CARE-VLA v2

**CARE-VLA v2** = v1（C 腕眼一致性 + A 评分点里程碑 + R 干扰恢复 + E 单机云边）**+ GRE 夹爪残留事件（失败即重抓+弱标签） + GDT/KPF 数字孪生离线环与运动学预检 + PMG pivot 保守调制（默认关） + IPS 护栏**；K=1 默认，绝对增益为目标。

一句话：**还是那一个 UnifoLM-WLA-1.0 检查点，但让它在最后一步"知道自己抓没抓住"（GRE）、"知道进行到哪一步"（RGPM）、"知道这个动作够不够得着"（KPF）；抓不住就重抓、卡住就重规划、够不着才（可选）挪身体（PMG）。**

预期增益（待验证）：成功率 +3–6 绝对点（重抓 + 里程碑 + 预检）；步骤分 +3–8；p95 时延 < H/30；无合规告警。

## 6. 本轮结论

**最值得押注的一句话**：官方评分点弱监督的里程碑进度头（RGPM）+ 夹爪指令-观测残差的抓取成败检测（GRE）驱动的"失败即重抓"——两者都只消耗接口内已有的观测/动作通道，零新增硬件、完全合规，是冲击 30%+ 成功率最直接可验证的杠杆；Gazebo 孪生与全身调制（PMG）只做辅助，不上主注。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V4 / CARE-VLA v2 产物：评分点里程碑 + 夹爪残留事件 + 数字孪生预检 + 保守全身调制

## 0. 版本与继承（v1 → v2 delta）

**版本**：UniBot-V4 / CARE-VLA v2（session r5 · 第 1 轮；从 CARE-VLA v1 增量演化，不推倒重来）。
**保留**：RGPM / W-XVC / LCES / GS / COMPAT（r4 设计不变）。
**修改**：K=1 默认（合规）；RGPM 差异化 + GRE 标签源；GS 位置轴加 GDT 投影。
**新增**：GRE（夹爪残留事件）；GDT（Gazebo/MuJoCo 数字孪生离线环）；KPF（在线运动学预检）；PMG（pivot 保守调制，默认关）；IPS（知识产权护栏）。
**剪除**：best-of-K 默认值（README §6 动作统计规律性审查）；榜单排名目标（快照失效）。
**来源约定**：外部事实来自 §10 链接，检索日期 2026-12-07；未标注的量化结论为基于这些来源的推算/假设，需真机验证。

## 1. 本轮核实事实（F13–F23，接 r4 F1–F12）

| # | 事实 | 来源（检索 2026-12-07） |
|---|---|---|
| F13 | 排行榜/运行记录页当前空表+Coming Soon；r4 快照（8 条、榜首 29.7%/39.0）不可复现，降级为历史参考 | unibot.unitree.com/leaderboard.html, /runs.html |
| F14 | Runs 页将提供逐 run 完整评测视频（上线后=免费失败诊断数据） | unibot.unitree.com/runs.html |
| F15 | action.pivot[7] 必返回，语义 "Lower-body / pivot target"；joint/ee 互斥；动作含 left/right_gripper 指令 | github.com/unitreerobotics/unibot_submission §3 |
| F16 | 官方记录每步时延/波动/动作统计规律性用于可信度评估 | 同上 §6 |
| F17 | HangCup 特征：lower_body[15]；数据集 left/right_leg[6]+waist[3]（3+6+6=15）、state_torso[6]、state_d435[6] | datasets-server.huggingface.co info |
| F18 | HangCup 评分点 50/50；泛化：unseen_object_3"缺少红色杯子和塑料架子"、human_1"杯子向后"、human_4"杯子向右" | unibot.unitree.com/tasks_v2/hang_the_cup/info.json |
| F19 | GDM 专利申请 US20260094437A1/WO2026075893A1：VLM+乱序帧通用任务进度估计（在审，优先权 2024-10-01） | patents.google.com/patent/US20260094437A1/en |
| F20 | G1 仿真资产：unitree_ros g1_description/g1_d_description/g1_with_brainco_hand；menagerie unitree_g1（MJX+手）；社区 Gazebo+G1 桌面操作先例 | GitHub |
| F21 | UnifoLM-WLA-1.0-Base = Apache-2.0 | huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base |
| F22 | 32 任务/32k 演示/169h；提交=登记模型→预约→平台连真机 | unibot.unitree.com/challenges.html |
| F23 | 视觉伺服/抓取检测专利细查未完成（DDG 限流），TODO | §9 方法记录 |

## 2. RGPM vs 现有技术差异化表（对应 F19）

| 维度 | GDM US20260094437A1 | CARE-VLA v2 RGPM |
|---|---|---|
| 监督源 | 通用 VLM 提示（乱序帧→0–100%） | 官方 32 任务 info.json 评分点（离散、有序、带权重） |
| 标注 | VLM 生成/数据质控 | 本体事件（GRE 残差、夹爪开合、EE 位移）+ 语言-视频 DTW + 160 例人工校准 |
| 形式 | 通用值函数 V(o)=t/T | 序数里程碑累积概率（单调约束）+ 成功头 + 双手角色 token |
| 用途 | 离线数据质控、策略训练 | 固定 chunk 远程 API 在线控制：成功即停/停滞重规划/回退检测/候选评分 |
| 部署 | 大 VLM（离线） | <50M 小头共享 backbone（在线，时延预算内） |

## 3. 形式化补充（v2 新增模块）

### 3.1 GRE 夹爪残留事件

设指令开度 \(g^{\text{cmd}}_t\)（`action.*_gripper`）、实际开度 \(g^{\text{obs}}_t\)（`observation.state.*_gripper`），归一化到 [0,1]（0=全闭）。残差 \(e_t = g^{\text{cmd}}_{t-1} - g^{\text{obs}}_t\)。

事件定义（单臂，双臂独立）：
- 抓取尝试 \(A_t\)：\(g^{\text{cmd}}_{t-1} > \theta_o\) 且 \(g^{\text{cmd}}_t < \theta_c\)（从开到闭）；
- 抓取成功 \(S_t\)：\(A_t\) 后 \(\tau\) 步内 \(\theta_l \le g^{\text{obs}}_{t+\tau} \le \theta_h\)（夹爪停在物体宽度处，未到底）；
- 抓取失败（空抓/穿透）\(F_t\)：\(A_t\) 后 \(g^{\text{obs}}_{t+\tau} < \theta_b\)（到底：夹空或物体过薄/过软）；
- 滑脱 \(D_t\)：曾 \(S_t\)，随后 \(g^{\text{obs}}\) 向 0 漂移超过 \(\delta_d\)。

触发逻辑：
- \(F_t\) 或 \(D_t\)，且 RGPM 未过"放置/操作"类里程碑 → **重抓原语**：张开 → 沿 -approach 回退 2–3cm → 腕部视觉目标修正（W-XVC 精度模式）→ 再闭合；每 episode 重抓上限 2 次，超限 hold。
- 事件流 \((A,S,F,D)_t\) 作为 RGPM 弱标签：里程碑"抓住杯把" \(\Leftarrow S_t\)，依任务映射表推广到 32 任务。

参数：\(\theta_o,\theta_c,\theta_l,\theta_h,\theta_b,\delta_d,\tau\) 从 32 任务数据统计 + 每任务 5 例人工核对得到（E0）。

### 3.2 KPF 运动学预检（在线，无仿真）

对候选块 \(\hat a_{t:t+H}\)（ee 模式：绝对 EE 位姿序列）：
1. IK：\(\exists q:\ \text{FK}(q)=T^{\text{cmd}}_{t+k},\ q \in [q_{\min},q_{\max}]\)，初值取当前 `observation.state.*_arm`；
2. 关节限速：\(\|q_{k+1}-q_k\|_\infty \le \dot q_{\max}/30\)；
3. 自碰：胶囊体近似双臂+躯干，检查穿透；
4. 桌碰：EE/gripper 与桌面 \(z=z_{\text{table}}\) 距离 < 5mm 且非"接触密集最后一步"标记 → 警告不拦截。

输出 `(ok, reason)`；`ok=False` 仅拦"IK 无解 / 限速超限 / 硬自碰"，其余降级为日志（防误杀）。实现用 Pinocchio（<1ms/步）；桌高、胶囊半径、限速等参数由 GDT 孪生离线标定。

### 3.3 PMG pivot 保守调制（默认关）

\[
\text{pivot}_t = \bar p_k + \Delta p_t,\qquad
\Delta p_t = \mathrm{clip}\big(h_\psi(\rho_t, \text{reach\_deficit}_t),\ \Delta p_{\max}\big)
\]

- \(\Delta p_{\max}\)：水平 0.02m、竖直 0.01m、rpy 2°；\(\bar p_k\) 为任务 k 演示统计均值（HangCup：仅高度维有 0.006 std，r4）。
- \(\text{reach\_deficit}\)：目标 EE 与当前可达球半径之差。
- 异常冻结：\(\|\text{lower\_body}_t-\text{lower\_body}_{t-5}\|_1 > \eta\) 或腰/腿关节速度尖峰 → \(\Delta p_t \leftarrow 0\) 并 hold（疑似被撞/失稳；F17 下 lower_body≈腰+双腿）。
- 启用条件：MJX 离线平衡检查通过 + 单任务真机灰度 + 消融显示位置轴增益 > 回退损失；否则保持关闭。

### 3.4 GDT 数字孪生（离线）

- 资产：`unitree_ros/g1_description` URDF（或 `g1_d_description`）；MuJoCo Menagerie `unitree_g1.xml`（MJX/含手版本）；桌面 0.75m 假设 + 任务占位几何（杯/架/插头等，先做 HangCup、PlugCharger、ToolboxStorage 三个代表任务）。
- 功能：①回放校验：数据集关节序列 FK vs `*_ee_pose_gripper_base` 一致性（COMPAT 映射验证的副产品）；②KPF 参数标定（桌高/限速/胶囊）；③干扰剧本：YAML 驱动，对齐任务卡 human_note；④位置轴投影：GS 生成的目标位置若 IK 无解/超工作空间则剔除或拉回边界内。
- 选型：MuJoCo（menagerie 原生）为主线；Gazebo（gz-sim）为 URDF-first 备选（社区先例见 F20）。两者都不进在线链路。

## 4. 推理伪代码（v2 delta）

```python
class CAREVLAPolicyV2:
    """delta vs v1: K=1; GRE events; KPF pre-flight; PMG (default off)."""

    def __init__(self, cfg):
        ...
        self.gre = GRE(cfg.gre)              # per-arm residual event detector
        self.kpf = PreFlight(cfg.kpf)        # pinocchio FK/IK + capsule self-collision
        self.pmg = PMG(cfg.pmg)              # enabled=False by default
        self.regrasp_budget = 2

    def get_action(self, obs):
        x = self.preprocess(obs)
        self.buf.append(x)

        # 1) events: grasp residual + progress
        ev = self.gre.update(obs, self.last_action)      # {attempt, success, fail, slip}
        rho, p_succ = self.rgpm(x, self.z_plan, ev)
        c = self.wxvc(x, self.last_action)

        if self.should_refresh(rho, c, x, ev):
            self.z_plan = self.model.vlm_plan(x, obs["observation.language"])

        # 2) success-hold (unchanged from v1)
        if p_succ > self.cfg.tau_success:
            self.hold_count += 1
            if self.hold_count >= 2:
                return self.hold_chunk(obs)
        else:
            self.hold_count = 0

        # 3) grasp failure -> scripted regrasp (budget-limited)
        if (ev.fail or ev.slip) and self.regrasp_used < self.regrasp_budget \
           and not self.rgpm.past_final_milestone():
            self.regrasp_used += 1
            return self.gre.regrasp_chunk(obs, ev)   # open -> retreat 2-3cm -> re-close

        # 4) action chunk, K=1 (compliance: stable action statistics, F16)
        chunk = self.model.action_expert(x, self.z_plan, K=1)

        # 5) kinematic pre-flight: hard-reject only
        ok, reason = self.kpf.check(chunk, x)
        if not ok:
            self.log.warning("kpf_reject", reason)
            chunk = self.kpf.safe_clip(chunk, x)     # clip to last feasible step + hold
            if chunk is None:
                return self.hold_chunk(obs)

        # 6) conservative pivot modulation (default disabled)
        chunk = self.pmg.apply(chunk, x, rho)        # no-op when disabled

        self.last_action = chunk
        return self.to_action_dict(chunk, obs)
```

```python
class GRE:
    """gripper command-vs-observation residual events (per arm)."""
    def __init__(self, th):
        self.th = th; self.prev_cmd = None; self.state = "idle"; self.t = 0

    def update(self, obs, last_action):
        g_obs = obs["observation.state.left_gripper"][-1]
        g_cmd = last_action["action.left_gripper"][-1] if last_action else None
        ev = Event()
        if g_cmd is None:
            self.t += 1
            return ev
        if self.state == "idle" and g_cmd < self.th.close and self.prev_cmd > self.th.open:
            self.state, self.t_close = "closing", self.t          # attempt
        if self.state == "closing" and self.t - self.t_close >= self.th.tau:
            if g_obs < self.th.bottom:
                ev.fail = True                     # bottomed out: nothing in gripper
            elif self.th.low <= g_obs <= self.th.high:
                ev.success = True                  # stopped on an object
            self.state = "idle"
        if ev.success and g_obs < self.th.slip:
            ev.slip = True                         # drifted toward closed after success
        self.prev_cmd, self.t = g_cmd, self.t + 1
        return ev

    def regrasp_chunk(self, obs, ev):
        traj = build_retraj(obs, retreat=0.025, wrist_fix=True)  # open->retreat->close
        return pad_to_T(traj, self.cfg.H)
```

```python
# gdt/preflight.py — offline twin calibrates; online checker is engine-free
class PreFlight:
    def check(self, chunk, obs):
        q = stack(obs["observation.state.left_arm"][-1],
                  obs["observation.state.right_arm"][-1])
        for ee in chunk_ee_pose(chunk):                 # ee control space
            ok, qk = self.ik(ee, q_init=q)
            if not ok:                  return False, "ik_no_solution"
            if self.vel_exceeds(q, qk): return False, "joint_velocity"
            if self.self_collision(qk): return False, "self_collision"
            q = qk
        return True, None
```

```yaml
# gdt/interference/hang_the_cup.yaml — scripts mirror task-card human notes
hang_the_cup:
  table_height: 0.75
  props: [cup, rack]
  interference:
    - at_progress: 0.50        # human_1_note: 杯子向后
      action: push_object { obj: cup, dxyz: [-0.05, 0, 0] }
    - at_progress: 0.80        # human_4_note: 杯子向右
      action: push_object { obj: cup, dxyz: [0, -0.05, 0] }
```

## 5. 服务端（不变）

v1 §7 的 SharedBackend / PortSession 原样保留；v2 变化仅在 policy 内部（K=1、GRE、KPF、PMG）。合规重申：单 checkpoint、辅助头可关断、每端口独立 session/reset、p50/p95/p99 与 fallback 监控、动作统计规律性报告（F16）。

## 6. 实验矩阵（v2）

| 编号 | 实验 | 目的 | 指标/判据 |
|---|---|---|---|
| E0 | COMPAT 回放（含 gripper 语义验证） | 指令/观测单位、时序、映射、时延基线 | GRE 参数可标定；latency_baseline.json |
| E1 | WLA SFT 底座 | 离线动作质量 | 动作 L1/旋转误差 |
| E2 | RGPM 训练与校准 | 里程碑头可用性 | 里程碑 F1、成功 AUC、回退检测 P/R |
| E3 | W-XVC | 一致性门控 | 流误差、正/负样本 AUC |
| E4 | GRE 重抓消融 | 失败注入→恢复率 | 离线回放：失败检出率、重抓成功率、误触发率 |
| E5 | GDT/KPF | 预检有效性 | 拦截的不可行块比例、误杀率（真机抽查） |
| E6 | GS+GDT 投影 | 五轴增广 | 按轴 held-out 表现 |
| E7 | 时延/多端口 | p95 < H/30 | p50/p95/p99、fallback |
| E8 | 真机 32×10 | 最终指标 | 成功率、步骤分、泛化轴分解 |
| E9 | PMG 灰度（若 E5+MJX 通过） | pivot 调制收益/风险 | 位置轴成功率、失稳次数（默认关） |
| E10 | 合规审计 | 单模型/动作规律性 | 检查点 hash、动作统计报告 |

**成功标准**：相对自建最强基线 +3% 绝对成功率（重抓+里程碑+预检合计）；步骤分 +3；p95 < H/30；无合规告警。

## 7. 风险与回退（v2 增量）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R13 | pivot 调制致失稳 | 限幅、MJX 离线检查、单任务灰度 | PMG 默认关闭 |
| R14 | KPF 误杀可行块 | 只拦硬违规、其余打日志、误杀率进 E5 | 关闭 KPF |
| R15 | gripper 指令/观测语义不符预期 | E0 先行、按任务开关 GRE | 关闭 GRE |
| R16 | 专利图景变化/检索盲区 | 每周复查、差异化记录留痕 | 赛后技术报告防御性公开 |
| R17 | Runs 视频上线打乱诊断结论 | 视频诊断做成增量更新而非推翻 | 维持自建基线路线 |

（v1 R1–R12 继续有效。）

## 8. 交付物（v2 目录树增量）

```text
care_vla/
├── compat/          # + gripper_semantics.py（GRE 语义验证）
├── gre/
│   ├── events.py        # GRE 检测器
│   ├── regrasp.py       # 重抓原语
│   └── calib_stats.py   # 32 任务残差统计
├── gdt/
│   ├── twin/            # URDF/MJX 导入 + 桌面场景
│   ├── preflight.py     # KPF 在线预检（pinocchio）
│   ├── interference/    # 干扰剧本 YAML
│   └── projection.py    # GS 位置轴可达性投影
├── pmg/
│   └── pivot_head.py    # 限幅残差头（默认 off）
├── ip/
│   ├── fto_license.md   # Apache-2.0 等许可审计
│   ├── prior_art.md     # 专利扫描记录（GDM 等）
│   └── monitoring.md    # Runs 视频/官网/专利周检流程
├── train/ serve/ eval/ reports/   # 同 v1
```

里程碑：W1 COMPAT+GRE 语义 → W2 SFT → W3 RGPM（GRE 标签）→ W4 GDT+KPF → W5 W-XVC → W6 LCES 压测 → W7 GS+消融 → W8 真机 32×10 → W9 IPS 报告。

## 9. 专利/情报扫描方法与 TODO（F23）

- 方法：Google Patents XHR 被反爬 → DuckDuckGo html 端点 `site:patents.google.com` 检索（本轮限流，仅完成"任务进度估计"方向）；补充通道：Espacenet classic、USPTO PatFT/AppFT、FreePatentsOnline。
- TODO（下周）：①eye-in-hand 视觉伺服专利族（US/EP/CN 主要申请人）；②抓取成功检测（电流/位置残差）专利族；③动作分块（action chunk）推理相关专利；④云端机器人推理 FTO 复核；⑤runs.html 上线监控（失败视频诊断）。
- 防御性公开清单（赛后）：评分点弱监督序数头、GRE 指令-观测残差事件、rubric 条件化块评分、干扰剧本孪生回放。

## 10. 参考来源（检索日期 2026-12-07）

1. UniBot 官网：https://unibot.unitree.com/ ；任务页 https://unibot.unitree.com/challenges.html ；排行榜（当前空快照）https://unibot.unitree.com/leaderboard.html ；运行记录（空，承诺评测视频）https://unibot.unitree.com/runs.html
2. 参赛手册（中）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；（英）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
3. 提交模板与接口（§3 动作目录、§6 交互质量）：https://github.com/unitreerobotics/unibot_submission
4. 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
5. HangCup 任务卡：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json
6. HangCup 特征表：https://datasets-server.huggingface.co/info?dataset=unitreerobotics%2FG1_Dex1_HangCup
7. UnifoLM-WLA-1.0-Base（Apache-2.0）：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
8. WLA 项目页/训练文档：https://unigen-x.github.io/unifolm-wla.github.io/ ；https://github.com/unitreerobotics/unifolm-wla
9. GDM 专利申请（任务进度估计）：https://patents.google.com/patent/US20260094437A1/en （WO2026075893A1 同族）
10. unitree_ros（g1_description 等）：https://github.com/unitreerobotics/unitree_ros
11. MuJoCo Menagerie unitree_g1：https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1
12. 社区 Gazebo+G1 先例：https://github.com/sudo-apt-life-update/Gazebo-Manipulation ；https://github.com/yangyang1978-1/g1-parcel-sorting-sim ；https://github.com/shaoxiang/awesome-unitree-robots
13. r4 历史快照（榜单 8 条、29.7%/39.0）：r4 轮记录，现不可公开复现（F13）
<!-- ARTIFACT:END -->
