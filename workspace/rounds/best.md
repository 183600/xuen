<!-- IDEA:START -->
# 灵感循环 · UniBot 赛道 · 第 4 轮（新循环第 1 轮；灵感词：遥操作 / 模仿学习 / 双臂协作）

> 检索日期：2026-12-29。本轮基线沿用第 3 轮产物 I1–I14（本清单以外的并行改写不采信）。三个灵感词的交点：**遥操作数据里最贵的信号不是成功演示本身，而是近失败之后的修正段；双臂不是 14 维联合动作，而是两个带角色与相位的耦合智能体；模仿学习要学的不是固定动作块，而是相位条件化、可重定时、对延迟鲁棒的技能。** 由此给出第 4 轮三点：I15（遥操作纠错段挖掘与恢复课程，主押注 P0）、I16（双臂角色-相位因子化，吸收 I13，P1）、I17（动作块相位条件化与重定时增广，P1）。外部数字（榜单/32 任务）来自搜索索引快照，官网实况仍为 Coming Soon，**全部标为待下轮复核**。

## 0. 本轮检索与赛事快照（2026-12-29）

### 0.1 榜单快照（搜索索引快照，非官方实况；官网 leaderboard.html 仍「即将发布 Coming Soon」，curl 被 EdgeOne 拦截）

| 排名 | 模型 / 用户 | 成功率 | 步骤分 | 步骤分−成功率 |
|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | +9.3 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | +10.4 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | +10.0 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | +8.5 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | +8.2 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | +7.8 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | +6.9 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | +7.6 |

- **步骤分−成功率均值 8.6（6.9–10.4）**：胜负不在「能不能开始做」，而在「能不能收尾」——近完成损失占主导。
- **前 3 名分属三种架构家族**（action-reasoning VLA / 统一自回归 VLA / 视频 world-action model），彼此仅差 1.8 分 → 主矛盾在数据覆盖与学习目标，不在 backbone。
- **runs 抽样**（8 条）：Place Photo Frames 34.2/45.5、Fruit Sorting 32.2/42.8、Hang the Cup 27.3/35.8、Toolbox Storage 25.1/33.9 高；Fold Towel 18.9/25.9、Organize Tools 20.9/28.6、Plug In Ethernet 22.9/31.3、Pack Bag 24.2/32.1 低 → 可变形物体、接触密集、双手协调是步骤分低谷。
- **口径警告**：详情页 model=MolmoAct2 与榜单 MolmoAct 不一致，且视频为占位；实况页只有 Loading/Coming Soon → 以上只用作假设生成器，不写进训练目标。

### 0.2 32 任务与数据侧核实

- 快照给出 32 任务全名单：Hang the Cup、Fruit Basket Collection、Pack the Doll、Fruit Sorting、Disconnect Ethernet、Color Arrangement、Place Photo Frames、Organize Bookshelf、Toolbox Storage、Plug Charger、Pick Out Battery、Unlock、Arrange Test Tubes、Open Pill Bottle、Organize Tools、Fold Towel、Organize Stationery、Pack Bag、Zip Up、Paper Cup Stacking、Clear Plates、Spell robot、Store Racket、Conveyor Food Sorting、Stack Cups、Plug In Ethernet、Stack Bowls、Store Earphones、Pack Phone、Remove Pinned Note、Organize Pencil Case、Syringe Water Transfer [29]。HF collection API 确认 32 个 `G1_Dex1_*` 仓库 [31]；3 处仓名映射待核（Store Racket↔StorePaddle、Stack Cups↔StoreCups、Open Pill Bottle↔PourOutMedicine）。
- GitHub 复检：仓库 `pushed_at=2026-08-21`，接口无新提交；但 2026-12-22 新开 issue #1「Add policy interface conformance test suite」，提交 `tests/test_conformance.py`（stdlib unittest 9 测试，覆盖 metadata/obs/action/token/WebSocket 往返）[30][38] → 可直接作 CI 门，接口本身不变。
- HF `G1_Dex1_FoldTowel` 数据卡 [32]：动作是绝对目标；数据侧存在遥操作残留 `pivot`(7)、`gripper_controls`(4)、`base_command`(4)、`state_d435`/`action_d435`；评测 obs 无这些键 → **只能离线做标注器，不能做推理输入**；演示全部成功，无 success/phase/角色/纠错标签 [32][17]。
- 传感/接口约束不变（F1–F17）：obs 仅头立体 + 双腕 RGB + 本体，无深度键、无 IR、无点云；动作块 ≥1、N 端口、延迟被记录 [17][3]。

### 0.3 头部方法与监督约束（外部事实，非官方披露）

- **MolmoAct2**（arXiv:2605.02881）[33]：Molmo2-ER、3.3M 样本、720h BimanualYAM 遥操作、FAST tokenizer、KV 条件 flow 专家、MolmoThink；双臂较 π0-FAST +22.7%。
- **WALL-OSS-1.0** [34]：native VLA 预训练、X-Tokenizer、MoT flow 专家；零样本 312 任务 55.1%（bimanual 57.7%，自评口径）。
- **DreamZero**（arXiv:2602.15922）[35]：14B 视频扩散 WAM，联合预测视频与动作，7Hz 闭环，48 步/1.6s@30Hz。
- **UnifoLM-WLA-1.0** [36]：6B、约 2,500h、54 桌面 + 10 全身任务、ER-Flow≈4.45B、动态区域掩码 VQ-VAE、RVQ 动作 token；BitRobot HIW-500 525 episodes。
- **HanToken**（arXiv:2612.12561）[37]：双臂灵巧 107/160 vs GR00T N1.7 56/160。
- **共同事实**：头部方案都吃遥操作数据 + 模仿学习；公开资料均**未**显式挖掘轨迹内纠错段，也**未**在动作头显式建模双臂角色/相位与动作块相位/延迟鲁棒性 → 第 4 轮三个点均非跟随性复刻。

### 0.4 本轮约束

1. 榜单快照不可复核：所有「步骤分缺口 8.6 / 任务高低」只作动机，需下轮实况复核。
2. 演示全成功且无标签：纠错段、角色、相位都只能自动标注 + 抽检，精度门先于训练收益。
3. 遥操作残留字段（pivot/gripper_controls/d435）只可在离线标注与数据加载器中使用，推理路径断言禁止。
4. 不做在线 DAgger（评测只读 API、无真机）、不复刻 14B/4B+ 新 backbone。

## 1. 三个直觉与问题定义

- **直觉 1（遥操作）**：33k 演示是成功遥操作，但轨迹内天然含滑移、重抓、回退、停顿、换手。这些「近失败→纠正」段正是步骤分最贵、且现有训练当成同质专家轨迹丢掉的数据。把它挖出来做恢复监督，等于零新采集拿到 on-policy 失败的近似专家纠错——这是本轮主押注 I15。
- **直觉 2（双臂协作）**：双手任务的困难不在「两个夹爪都动」，而在角色不对称与相位耦合（一手 hold、一手 move/grasp、换手）。把 14 维联合输出分解成角色-相位 token 慢层 + per-arm 头 + 相对位姿不变量 + hold 稳定器，是架构无关的修正——I16（吸收 I13 的慢层思想）。
- **直觉 3（模仿学习）**：固定动作块、固定起点、固定时长的模仿学习在评测延迟（F7 有记录）和干扰下必然相位漂移。训练侧做相位条件化 + 随机起点 + 重定时增广，并用 chunk size × 延迟矩阵验收——I17。

## 2. 定义 14–17

**定义 14（纠错段与恢复样本对）**：设演示轨迹 $\tau$ 的运动学特征序列 $x_t$（夹爪开合、EE 速度/角速度、相对历史目标的回退、停滞、重定向、换手事件），事件检测器 $\mathcal{E}$ 在任务条件白/黑名单下输出纠错区间 $[t_a,t_b]$ 与起点状态 $s_{t_a}$、纠正目标 $g_{t_b}$；构造恢复样本 $(s_{t_a}, g_{t_b}, a_{t_a:t_b})$。$D_{rec}=\{(\text{纠错段},\text{任务条件})\}$；精度验收以人工抽检 200 段的段级精确率 ≥0.8 为门。

**定义 15（恢复加权目标与 last-mile 优先）**：总损失
$$\mathcal{L}_{v4}=\mathcal{L}_{BC}+\lambda_{rec}\sum_{(s,g,a)\in D_{rec}}\rho(s)\,w(s,g)\,\ell(a,\hat a)+L_{role}+L_{\Delta T}+L_{phase}$$
其中 $\rho(s)=\exp(-\beta\cdot \text{剩余进度})$ 为 last-mile 权重（越接近完成、越靠近收尾步权重越高），$w(s,g)$ 为纠错段内按时间递增的恢复权重；$D_{rec}$ 样本以比例 $\alpha_{rec}\in[0.1,0.3]$ 混入且与同任务干净演示同批采样。

**定义 16（双臂角色-相位标注与相对位姿不变量）**：每帧 $t$ 用离线运动学标注每臂角色 $z^{role}_{t,i}\in\{\text{move},\text{grasp},\text{hold},\text{release},\text{idle}\}$ 与全局相位 $z^{phase}_t\in\{\text{approach},\text{engage},\text{manipulate},\text{transfer},\text{place},\text{retreat}\}$，换手事件 $e_t$。建模为慢层离散 token $z_t=(z^{role}_t,z^{phase}_t)$（吸收 I13 的 plan token，词表换成角色/相位）驱动 per-arm flow 头；辅助损失含相对位姿不变量 $\Delta T_t = T^{-1}_{ee,L(t)}\,T_{ee,R(t)}$ 的预测项 $L_{\Delta T}=\|\log(\hat{\Delta T}_t^{-1}\Delta T_t)\|$、换手同步惩罚 $L_{hand}$、以及对 hold 臂的锚点稳定器 $\hat a_{arm}\leftarrow \hat a_{arm}+\mu(a^{hold}_{t-1}-\hat a_{arm})$。

**定义 17（动作块相位随机化与重定时增广）**：对长度 $H$ 的专家块 $a_{0:H}$，采样相位偏移 $\delta\sim U\{0,\dots,H-1\}$、重定时因子 $\eta\in[0,1]$（时长乘 $(1\pm\eta)$）、以及执行起点随机化，得到 $\tilde a_{k}=\text{Retime}(a_{\delta:H},1+\epsilon)$（关节线性、SE(3) SLERP），并以相位嵌入 $\psi(k;H,\delta)$ 作为训练条件。测试时同一模型需在 chunk $\{8,16,32,48\}$ × 延迟 $\{0,50,100,200\}$ms × 干扰下保持步骤分不塌。

## 3. 算法 v4（I15 + I16 + I17 的训练/推理改动）

1. **D0 离线事件与角色标注**：对 33k 演示跑运动学检测器：① 纠错段（回退/重抓/滑移修复/停顿后重定向，任务条件白黑名单，多抓任务单列）；② 角色/相位/换手；③ 输出 $D_{rec}$ 与 $z_t$。200 段人工审计为先导，段级精度 ≥0.8 与角色逐帧准确率 >90%、换手 F1>0.8 为门；所有使用残留字段处做推理禁入断言。
2. **训练**（接 I7 四阶段）：阶段 1 在 BC 上加 $L_{role}$ 与 $L_{\Delta T}$（I16）；阶段 2 在增广共训上加 $D_{rec}$ 恢复损失 $\lambda_{rec}$、last-mile 权重 $\rho$（I15）与相位/重定时增广与相位嵌入（I17），原分布权重 ≥70%；阶段 3 RLPD 种子池加入 $D_{rec}$ 代表状态。
3. **推理**：角色/相位慢层 → per-arm 头 → 双空间一致投影（I5）→ 输出接口动作；hold 臂走锚点稳定器（看门狗 $\tau_{hold}$ 超时释放）；换手做同步；双臂碰撞屏障；角色/相位低置信时走 I10 保守回退；相位条件化使任意 chunk 长度/起始偏移可用；块重叠与延迟缓冲由 I9 处理。
4. **验收**：E10（纠错标注与恢复收益）、E11（双臂角色 A/B）、E12（chunk×延迟×重定时矩阵）、E13（跨 backbone）、E14（接口 conformance + N 端口 + 故障注入）；失败即按各项止损退化为轻量子集。

## 4. 复杂度与资源

- D0：18.3M 帧运动学扫描约 1 CPU-day；VLM 抽检 1k 段约数 GPU-hour；人工审计 200 段约 1 人日。
- I15 训练：3B 级 LoRA 1×A6000 先导；全量 8×A100×3–5 天；无在线成本。
- I16：辅助头 <2M 参数；在线增量 <2% FLOPs、hold 稳定器 <0.2 ms；短微调 8×A100×1 周。
- I17：离线增广 CPU；推理仅相位嵌入、零额外延迟；E12 扫描小规模 GPU。
- 总增量预算控制在主训练 1.2× 以内，不新增 backbone。

## 5. 正确性与引理 7/8/定理 3

- **引理 7（纠错段可辨识性）**：在任务条件白/黑名单与运动学事件定义 14 下，若一段内存在「回退-重定向-成功」三事件且不触发合理多抓黑名单，则它被 $\mathcal{E}$ 以概率 ≥p 检出；误检主要来自合理多抓，故用白/黑名单与抽检把段级精确率压到 ≥0.8。
- **引理 8（角色-相位分解不损失表达力）**：联合动作分布 $p(a_t|o_{\le t})$ 可分解为 $p(z_t|o_{\le t})\prod_i p(a_{t,i}|o_{\le t},z_t)$；引入离散瓶颈只改变参数化与样本效率，不缩小可达策略类（在 $z$ 足够细时等号成立），故 E11 若能过门，收益应来自结构化归纳偏置而非容量。
- **定理 3（恢复课程对步骤分的下界改进条件）**：设评测步骤分 = 成功率 × 里程碑完成度，近完成失败占失败比例 q、$D_{rec}$ 精确率 p、恢复样本覆盖该失败模式比例 c，则当 $\lambda_{rec}$ 与 $\rho$ 使近完成失败率相对下降 $\Delta q$ 且不伤正常执行率（回归门），步骤分期望提升 $\ge q\cdot p\cdot c\cdot \Delta q - \epsilon_{reg}$；当 p<0.8 或 $\epsilon_{reg}$ 过大时收益被抵消 → 这是把人工审计与回归门设为前置的理论依据。

## 6. 实验 E10–E14

- **E10（纠错标注与恢复收益）**：抽检 200 段报段级精确率/召回；对比 BC vs +$D_{rec}$ vs +last-mile 权重 vs 两者，指标为成功率、步骤分、近完成失败率；前置门精确率 ≥0.8，回归门原分布不掉点。
- **E11（双臂角色-相位 A/B）**：在双手子集（约 9–14 任务）对比联合头、per-arm、+相对位姿损失、+hold 稳定器、+换手同步、+碰撞屏障；报角色准确率/换手 F1/步骤分/失败类型；止损门角色准确率 <90% 或换手 F1<0.8 则只保留相对位姿损失与 hold 稳定器。
- **E12（动作块相位/延迟/重定时矩阵）**：chunk {8,16,32,48} × 延迟 {0,50,100,200}ms × η {0,0.1,0.2,0.3} × 有无相位嵌入；报步骤分均值/最坏/方差与重规划次数。
- **E13（跨 backbone 与池化）**：在至少 2 个骨干（小/中）复验 I15/I16/I17 增益是否可迁移；E0 审计通过时加入 149 池预训练对照。
- **E14（接口与系统工程）**：`tests/test_conformance.py` 入 CI；N 端口隔离、metadata 越界、历史堆叠、resize、token、故障注入、进程崩溃恢复；延迟抖动下稳态延迟与动作统计合规。

## 7. 风险与止损

| 风险 | 触发信号 | 止损 / 缓解 |
|---|---|---|
| 榜单快照不可复核 | 下轮实况无此榜或数字不同 | 只当假设生成器；不写进训练；先做 E10/E11 内部收益再谈名次 |
| 纠错段误标（合理多抓/换手被判偏差） | 200 段审计精确率 <0.8 | 任务条件白黑名单 + 仅用审计通过子集；I15 退化为 last-mile 加权 |
| 角色标签错误导致错误 hold | 角色准确率 <90% / 换手 F1<0.8 | 低置信回退 + $\tau_{hold}$ 看门狗；I16 缩为相对位姿损失 + hold 稳定器 |
| 过拟合 32 任务 / 灾难性遗忘 | 原分布回归门失败、E13 跨骨干不迁移 | 共享主干 + LoRA + KL 回放；原分布权重 ≥70% |
| 重定时失真 / 相位嵌入泄露 | 重定时块失真、原分布掉点 | 截断对照 + 原分布硬门；η 上限 0.3 |
| 残留字段越界入推理 | 推理路径访问 pivot/d435 | 数据加载器断言隔离 + E14 接口测试 |
| 延迟抖动使稳态延迟超标 | 稳态延迟抬升、步骤分下降 | I9 事件触发支路不侵入稳态预算；I17 重规划兜底 |
| 标签共享误差（I15/I16 共线） | 同一抽检集两者同时变差 | 共用 D0 抽检集与失败归因；统一审计口径 |

## 8. 本轮最大风险（一句话）

若榜单快照只是预览数据、且自动标注把任务自身的合理多抓与换手误判为「偏差」，I15/I16 会放大错误监督；因此第一优先级是下轮实况复核 + 先建 200 段人工审计的标签精度下限（≥0.8）再谈训练收益。

## 9. 本轮来源（新增 [29]–[38]；F1–F28 见产物区）

[29] 搜索引擎索引快照（2026-12-29 检索 unibot.unitree.com 首页/leaderboard.html/runs.html/details.html）：8 行榜单、8 条 runs、32 任务 details（model=MolmoAct2&user=DexHacker）；实况仍 Coming Soon，待复核
[30] GitHub API issue #1（2026-12-22，open）：Add policy interface conformance test suite；`tests/test_conformance.py` 9 测试、stdlib unittest、WebSocket 往返
[31] HF collections API `unitreerobotics/unibot-v1-challenge-dataset`（2026-12-29：32 个 `G1_Dex1_*` 仓库）
[32] HF 数据卡 `unitreerobotics/G1_Dex1_FoldTowel` README（2026-12-29：绝对目标动作、pivot/gripper_controls/base_command/state_d435/action_d435、30fps、无成功/角色标签）
[33] MolmoAct arXiv:2508.07917（ICRA 2026）；MolmoAct2 arXiv:2605.02881（2026-05-04）
[34] WALL-OSS-1.0 博客 https://x2robot.com/blogs/wall-oss-1-en/（2026-11-23）；WALL-OSS arXiv:2509.11766；`x-square-robot/wall-oss-0.5` 模型卡
[35] DreamZero arXiv:2602.15922（2026-02-17）与 https://dreamzero0.github.io
[36] Embodied AI 101 文字实录《UnifoLM: Predict the Interaction, Not the Whole World》（2026-09-12，transistor.fm）
[37] HanToken arXiv:2612.12561（2026-12-08）
[38] GitHub API repo metadata（2026-12-29：pushed_at=2026-08-21，open_issues=1）

## 本轮押注（一句话）

本轮最值得押注的是 **I15「遥操作纠错段挖掘与恢复课程」**：零新采集、零推理成本，把 33k 遥操作演示里的近失败—纠正段变成恢复监督，直击步骤分−成功率约 8.6 分的近完成损失，并对任意 backbone 可加；以 E10 精度门（≥0.8）与下轮实况复核为前置，I16/I17 作为同一数据底座上的双手与时序乘数。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot-V1 参赛创新点清单（持续迭代产物 · 第 4 轮 / 新循环第 1 轮）

> 维护规则：跨轮保留，每轮优先「深化/修剪」（改状态、补证据、调优先级），不推倒重来。检索日期：第 1 轮 2026-12-28，第 2 轮 2026-12-29，第 3 轮 2026-12-29，第 4 轮 2026-12-29（榜单/32 任务快照首次出现；灵感词：遥操作 / 模仿学习 / 双臂协作）。★=本轮深化，＋=本轮新增，〔修〕=本轮修订。

## 0. 赛事核实摘要

### 0.1 已核实事实表（F1–F21；F2/F10/F14/F16 修订，F18–F21 新增）

| # | 事实 | 数值/细节 | 来源 |
|---|------|-----------|------|
| F1 | 赛事定位与平台 | 宇树「物理AI UniBot 世界挑战赛」，Unitree G1 + Dex1，通才模型赛道（单模型、32 任务） | [1][7][19] |
| F2 | 任务集 | 32 项真实桌面任务（抓取/放置/双手协调），代号 DAPTO 2；官网 32 / 32,000 / 169h；**第 4 轮快照首次给出 32 任务全名单与 32 HF 仓对应（3 处名称映射待核，见 F19）** | [1][7][19][29][31] |
| F3 | 数据规模 | 官网口径 32,000 演示 / 169 h；32 任务子集逐仓汇总 33,276 episodes / 1,828 万帧 / 约 811 GB | [1][4][6] |
| F4 | 数据格式 | LeRobot v3.0，AV1 480×640@30fps，Apache-2.0，2026-10-15 开源 | [5][6][8][24] |
| F5 | 传感器构成 | 头部左右校正立体对（raw+rec）+ 双腕 RGB + 双腕各 2 路 IR；7-DOF 双臂、Dex1（5.5→0.0）、下肢 15 维（含腰 yaw/roll/pitch）、EE 位姿（base/torso）、state_torso、state_d435；数据卡确认 head stereo rectified + wrist color 30fps [32] | [5][24][32] |
| F6 | 评测接口 | joint/ee 互斥；obs 仅 4 路 RGB + 本体（7+7 臂、6+6 EE base、1+1 夹爪、15 下肢）+ 英文指令（**无深度键、无 IR 流、无 state_torso/state_d435/无底盘位姿键**）；obs_delta_indices 历史堆叠、image_resize 评测端执行、动作块 ≥1；N 连续端口 8765 起 | [17][26][38] |
| F7 | 信用条款 | 逐步响应延迟与动作统计被记录，可能随成绩公示 | [3] §6 |
| F8 | 评分 | 平均成功率 + 平均步骤分；每任务「得分点（满分 100）」 | [1][2][7][19] |
| F9 | 五类泛化场景 | 位置变化 / 干扰物存在 / 桌面背景差异 / 未见物品 / 人为干扰 | [7][27] |
| F10 | 官网/榜单状态 | **第 4 轮修订**：实况页仍「即将发布 Coming Soon」（webfetch 可读、curl 被 EdgeOne 拦）；**搜索索引快照首次出现 8 行榜单 + 8 条 runs + 32 任务 details**；榜首 29.7% 与用户「<30%」先验吻合；但快照与实况不一致（details 实况仅 Loading、视频占位），**待实况复核**；官网资源维持飞书手册/Discord/邮箱 | [18][19][21][25][29] |
| F11 | 第二赛道形态 | 232 个 `G1_WBT_SMPL_*`：`action.frame_axis`(24,3)=SMPL 24 节点轴角人类运动 + `robot_wrist_ref`(6) + 手指指令；obs=root(7)+29 关节 → 人类动捕→人形全身模仿（行走底盘+第三方灵巧手） | [12][23][22] |
| F12 | HF 任务池全集 | 全量枚举 478 数据集：**G1_Dex1_ 149**、G1_WBT_ 291（含 SMPL 232）、G1_Dex3_ 13、G1_Brainco_ 9、其他 16；11-12~11-20 新增 43 个精细操作任务 + Make_Sandwich/Fold_Clothes/Assemble_Stool；12-03 `unitree_sim_isaaclab_usds`（README 空，待查）；官方 32 任务 ⊂ 149 池 | [22] |
| F13 | G1 物理传感器 | 标配深度相机 + Livox Mid-360 雷达（360°/−7°~52°/70 m）；接口与数据集均无点云键 → 「物理有、接口不送」 | [15][16][17][5] |
| F14 | 接口版本 | **第 4 轮修订**：无新提交（repo `pushed_at=2026-08-21`、open issues=1）；但 2026-12-22 新增 issue #1：`tests/test_conformance.py`（stdlib unittest 9 测试，覆盖 metadata/obs/action/token/WebSocket 往返，因 live policy 集成失败而写）→ 可直接作 CI 门，接口本身不变 | [13][26][30][38] |
| F15 | WBT_SMPL 数据结构 | `action.frame_axis`(24,3) + `action.robot_wrist_ref`(6) + hand_state（Inspire 12/手、Dex1 2 维、BrainCo 12/手，0.0–1.0 开→合）；obs `robot_q_current`(36)=root+29 关节 | [23] |
| F16 | 腕部 IR 与遥操作残留 | 双腕各 2 路 IR + `infrared_valid`；`state_d435`/`action_d435`(6+6)、`pivot`(7)、`gripper_controls`(4)、`base_command`(4)（FoldTowel 数据卡复核）；**均为数据侧、评测 obs 不含** → 近距深度真值 + 离线意图/相位标注可用，推理输入禁用 | [24][32][17] |
| F17 | 第三手型与仿真仓 | 13 个 `G1_Dex3_*`（Unitree Dex3 三指手）→ 跨手映射源；`unitree_sim_isaaclab_usds`（Isaac Lab 仿真，数据卡空缺，内容待查） | [22][28] |
| F18 | 榜单快照（2026-12-29，待实况复核） | 8 行：MolmoAct/DexHacker 29.7/39.0；WALLOSS/Generalist Robotics 28.5/38.9；DreamZero/World Model Lab 27.9/37.9；spirit/VLAGO 25.9/34.4；DM/Embodied AI Institute 23.5/31.7；PI/RoboReasoner 22.8/30.6；GigaBrain/xembody 22.6/29.5；gr00t/Humanoid Dynamics 20.5/28.1；**步骤分−成功率均值 8.6（6.9–10.4）；前 3 分属三种架构家族、差 1.8 分**；runs 抽样：Place Photo Frames 34.2/45.5、Fruit Sorting 32.2/42.8、Hang the Cup 27.3/35.8、Toolbox Storage 25.1/33.9、Pack Bag 24.2/32.1、Plug In Ethernet 22.9/31.3、Organize Tools 20.9/28.6、Fold Towel 18.9/25.9 | [29] |
| F19 | 32 任务全名单（快照） | Hang the Cup、Fruit Basket Collection、Pack the Doll、Fruit Sorting、Disconnect Ethernet、Color Arrangement、Place Photo Frames、Organize Bookshelf、Toolbox Storage、Plug Charger、Pick Out Battery、Unlock、Arrange Test Tubes、Open Pill Bottle、Organize Tools、Fold Towel、Organize Stationery、Pack Bag、Zip Up、Paper Cup Stacking、Clear Plates、Spell robot、Store Racket、Conveyor Food Sorting、Stack Cups、Plug In Ethernet、Stack Bowls、Store Earphones、Pack Phone、Remove Pinned Note、Organize Pencil Case、Syringe Water Transfer；3 处仓名映射待核（Store Racket↔StorePaddle、Stack Cups↔StoreCups、Open Pill Bottle↔PourOutMedicine） | [29][31] |
| F20 | 头部方法外部事实（同名开源系列，非官方披露） | MolmoAct2：action reasoning、Molmo2-ER 3.3M 样本、720h BimanualYAM 遥操作、FAST tokenizer、KV 条件 flow 专家、MolmoThink；WALL-OSS-1.0：native VLA 预训练、X-Tokenizer、MoT flow 专家、零样本 312 任务 55.1%（bimanual 57.7%，自评口径）；DreamZero：14B 视频扩散 WAM、7Hz、48 步/1.6s@30Hz、异步、视频-only 10–20min +42%；UnifoLM-WLA-1.0：6B、约 2,500h、54 桌面+10 全身、ER-Flow≈4.45B、动态区域掩码 VQ-VAE、RVQ 动作 token + MMDiT；HanToken：DINOv3 冻结 + 紧凑双臂 54 关节 32 步预测、107/160 vs GR00T N1.7 56/160；遥操作数据规模：BimanualYAM 720h、HIW-500 525 ep/30Hz/16 维 | [33][34][35][36][37] |
| F21 | 数据监督约束 | 32 仓演示均为**成功遥操作**；无成功/阶段/角色/纠错标签；`pivot`/`gripper_controls`/`state_d435`/`action_d435` 只在数据侧存在（推理不可用）→ 纠错段与角色标签必须自动标注 + 抽检 | [32][17] |

**本轮补充约束（非外部事实）**：榜单快照数字（F18）仅作结构性信号，不写进训练目标；所有依赖步骤分缺口的先验都标注「待实况复核」；I15/I16 的标签只来自离线成功演示，不宣称覆盖灾难性失败。

**来源**：
[1] 官网首页/挑战赛页 https://unibot.unitree.com（第 1–3 轮口径；第 4 轮快照 [29]）
[2] 官网排行榜/运行记录页（实况 Coming Soon；快照 [29]）
[3] GitHub 提交模板 https://github.com/unitreerobotics/unibot_submission（README §1–§6）
[4] HF 集合 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
[5] HF 数据卡 https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
[6] Kinetic Blocks https://kineticblocks.com/open-data/unitree-unibot-v1-challenge
[7] 腾讯新闻（2026-07-10）https://news.qq.com/rain/a/20260710A09S2Q00
[8] Superdata RobotAI https://superdata-robotai.com/datasets/unibot-v1-challenge/
[9] 微博 @新浪科技 https://www.weibo.com/1642634100/R83W119ij
[10] 用户简报先验「榜首成功率 <30%」（第 4 轮快照 29.7% 吻合，待实况复核）
[11] HF API（第 2 轮口径，已被 [22] 修订）
[12] HF 数据卡 G1_WBT_Brainco/Inspire/Dex1 系（第 2 轮）
[13] GitHub atom feed（第 2–3 轮；第 4 轮 [38] 复检）
[14] Tencent Cloud EdgeOne 拦截页（第 2 轮实测；第 3 轮解封 [18]；第 4 轮 curl 再现）
[15] Stokes Robotics https://stokesrobotics.com/accessories/g1-mid-360-lidar/
[16] Global Drone HQ https://globaldronehq.com/products/unitree-g1-mid360-lidar
[17] GitHub README raw https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（第 1–4 轮复检；接口不变）
[18] 官网 leaderboard.html 实况抓取（2026-12-29：Coming Soon）
[19] 官网 challenges.html 抓取（2026-12-29：32/32000/169h、飞书手册、提交流程）
[20] 官网 index.html 抓取（2026-12-29：Discord、邮箱、微信二维码）
[21] 官网 runs.html 实况抓取（2026-12-29：Coming Soon）
[22] HF API limit=1000 全量枚举（2026-12-29：478 数据集与前缀计数、11–12 月新增）
[23] HF 数据卡 G1_WBT_SMPL_Inspire_Wipe_Mirror_With_Pink_Towel（2026-12-29）
[24] HF 数据卡 G1_Dex1_Assemble_Mouse（2026-12-29）
[25] 飞书参赛手册 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（本环境仅空壳，待浏览器复核）
[26] GitHub atom feed 复检（2026-12-29：最后提交 2026-08-21 不变）
[27] DDG 检索（2026-12-29：五场景名、官方演示、无榜单新闻）
[28] HF unitree_sim_isaaclab_usds（2026-12-29：README 仅 license）
[29] 搜索引擎索引快照（2026-12-29 检索 unibot.unitree.com 首页/leaderboard.html/runs.html/details.html）：8 行榜单、8 条 runs、32 任务 details（model=MolmoAct2&user=DexHacker）；实况仍 Coming Soon → **待复核**
[30] GitHub API issue #1（2026-12-22，open）：Add policy interface conformance test suite；`tests/test_conformance.py` 9 测试、stdlib unittest、WebSocket 往返
[31] HF collections API `unitreerobotics/unibot-v1-challenge-dataset`（2026-12-29：32 个 G1_Dex1_* 仓库）
[32] HF 数据卡 `unitreerobotics/G1_Dex1_FoldTowel` README（2026-12-29：绝对目标动作、pivot/gripper_controls/base_command/state_d435/action_d435、30fps、无成功/角色标签）
[33] MolmoAct arXiv:2508.07917（ICRA 2026）；MolmoAct2 arXiv:2605.02881（2026-05-04）
[34] WALL-OSS-1.0 博客 https://x2robot.com/blogs/wall-oss-1-en/（2026-11-23）；WALL-OSS arXiv:2509.11766；`x-square-robot/wall-oss-0.5` 模型卡
[35] DreamZero arXiv:2602.15922（2026-02-17）与 https://dreamzero0.github.io
[36] Embodied AI 101 文字实录《UnifoLM: Predict the Interaction, Not the Whole World》（2026-09-12，transistor.fm）
[37] HanToken arXiv:2612.12561（2026-12-08）
[38] GitHub API repo metadata（2026-12-29：pushed_at=2026-08-21，open_issues=1）

### 0.2 修剪记录（累计）

| 轮次 | 线索 | 处置 | 理由 |
|------|------|------|------|
| 第 1 轮 | 语音交互（LLM-EMBC-AVD+） | 移除 | 评测协议无音频通道 [17] |
| 第 1 轮 | 情感计算（首次） | 转化为 I4 | 「察言观色」对象从用户改为干扰者 |
| 第 1 轮 | 双臂协调 | 保留为 I1 重点子集 | 双手协调是直接计分任务族 |
| 第 2 轮 | 语音合成 | 不恢复语音通道；降维为技术迁移（I12/I13/印证 I9） | F6 接口无音频维持 |
| 第 2 轮 | 激光雷达 | 不追物理雷达；降维为方法论移植（并入 I3/I4） | obs/数据集均无点云键 |
| 第 2 轮 | 用户测试 | 新增为 I11 基础设施 | 全部创新点的验证前置 |
| 第 3 轮 | I6 潜空间世界模型 | 修剪，并入 I10（可选项） | 多视角冗余 + 占用差分 + 腕 IR/时序立体已覆盖其职能且便宜一个量级 |
| 第 3 轮 | 情感计算（重复词） | 修剪为「意图几何」：效价/唤醒/表情识别正式出局 | 远距小脸表情信号弱且跨人不稳；接近意图几何更可 3D 化 |
| 第 3 轮 | I2 的真人第三人称视频注入 | 修订为 SMPL 驱动合成人 | 官方 232 个 WBT_SMPL 提供真实人类运动真值；隐私+许可双规避 |
| 第 3 轮 | 「33 vs 32 任务收录差异」待办 | 作废 | F12 修订：官方 32 任务 ⊂ HF 149 任务池 |
| 第 4 轮 | **复刻 DreamZero/WALL-OSS 级新 backbone** | **不立项** | 前 3 名分属三种架构而分差仅 1.8 分（快照）；重训 14B/4B+ 成本高、收益未证；改投 I15/I16/I17 学习侧修正 |
| 第 4 轮 | **在线 DAgger / 真机遥操作纠错** | **不立项** | 评测只给只读 API、无真机；用 I15 离线挖掘遥操作纠错段替代 |
| 第 4 轮 | **I13 独立 plan-token 项** | **并入 I16**（角色-相位 token 作慢层） | 通用技能 token 与双臂角色/相位高度重叠；合并减少一个达标门，统一走 E11 |
| 第 4 轮 | **I14 动作水印红队** | 移出；I14 收缩为 I4/I11 合规子清单（≤0.5 人周） | 无可检场景、无直接计分；保留无脸特征/日志卫生/人物素材最小化 |
| 第 4 轮 | **I3+ 腕上时序立体** | 降为 E7 备选；范围收缩为「头立体 + 腕 IR 蒸馏 + 高度图差分」；P0→P1 | 榜首同族以 RGB 预测深度即居首（快照待核）；优先用数据侧 IR 真值（零新增推理传感器） |

### 0.3 榜单快照结构解读（非官方披露；检索日期 2026-12-29）

| 排名 | 模型/用户（快照标签） | 成功率 | 步骤分 | 步骤分−成功率 |
|---|---|---|---|---|
| 1 | MolmoAct / DexHacker | 29.7% | 39.0 | +9.3 |
| 2 | WALLOSS / Generalist Robotics | 28.5% | 38.9 | +10.4 |
| 3 | DreamZero / World Model Lab | 27.9% | 37.9 | +10.0 |
| 4 | spirit / VLAGO | 25.9% | 34.4 | +8.5 |
| 5 | DM / Embodied AI Institute | 23.5% | 31.7 | +8.2 |
| 6 | PI / RoboReasoner | 22.8% | 30.6 | +7.8 |
| 7 | GigaBrain / xembody | 22.6% | 29.5 | +6.9 |
| 8 | gr00t / Humanoid Dynamics | 20.5% | 28.1 | +7.6 |

- **头部方案做法**：MolmoAct 系 = action reasoning（深度 token + 2D 末端 trace + 动作 token；MolmoAct2 加 Molmo2-ER、FAST、KV 条件 flow 专家、变化区域重算深度）[33]；WALLOSS 系 = 统一自回归 VLA（native VLA 预训练 + X-Tokenizer 动作 token + MoT flow 专家）[34]；DreamZero 系 = world-action model（14B 视频扩散，联合预测视频与动作，7Hz 闭环）[35]。三条路线都吃遥操作数据 + 模仿学习，且公开资料均**未**显式挖掘纠错段/双臂角色 token。
- **共性瓶颈**：① 步骤分−成功率 ≈8.6 → 近完成损失主导；② 任务分化（抽样：Fold Towel 18.9/25.9、Plug In Ethernet 22.9/31.3 vs Place Photo Frames 34.2/45.5、Fruit Sorting 32.2/42.8）→ 可变形/接触密集/双手协调难；③ 长动作块 + 评测延迟记录（F7）→ 相位/延迟鲁棒性未被头部方案显式处理；④ 架构家族分差 1.8 → 主矛盾在数据覆盖与学习目标，不在 backbone。
- **快照/实况差异说明**：实况首页/榜单仍是 Coming Soon、details 仅 Loading；快照 model 标签（MolmoAct2）与榜单（MolmoAct）不一致，视频为占位 → 以上仅作假设生成器，下轮必须实况复核。

## 1. 创新点清单（I1–I17；I13 已并入 I16）

每项含：动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险 / 优先级（P0>P1>P2）。

### A. 数据维度

**★I1 · 任务池预训练 + 跨任务技能共享 + 里程碑课程（双臂重点）** — **P0（维持）**
- 动机：F12 的 **149 个同构 G1_Dex1_ 任务**（其中 43 个精细操作任务）是零 retargeting 成本的确定性语料红利；榜单快照三架构分差小进一步说明数据/训练目标比 backbone 更关键。
- 差异：常规只在 32 任务上训练；本项「149 池预训练 → 32 微调 → 技能聚类课程」三段式；149 池中的精细操作/双手子集同时为 I16 提供切片。
- 可行性：高（同构数据）。资源：8×A100×1–2 周预训练 + CPU 标注管道；E0 抽样审计（10/149 仓）为前置门。
- 步骤：① E0 审计（键同构、episodes 规模、质量分层）；② 池预训练；③ 32k 子集微调；④ 技能聚类 + 双臂过采样课程（I16 角色标签可复用）；⑤ 少样本新任务验证。
- 风险：任务池用途官方未说明；灾难性遗忘由微调+KL+回归门防；episodes 规模未逐仓核实。
- 来源：[22][4][24][1][29]

**★I2 · 五泛化轴数据增广（SMPL 驱动 + 真实近失败回流）** — P1（维持；增两类素材）
- 动机：五类泛化即评测扰动轴 [7]；演示分布固定，增广是最低成本泛化杠杆。
- 本轮修订：① SMPL/合成人注入维持；② 新增由 I15 的 $D_{rec}$ 回流的**真实近失败片段**作扰动种子（真实而非合成）；③ 新增**左右臂镜像增广**（交换左右臂 + 镜像 workspace/相机视角），仅对左右对称任务启用，E11 校验，防止破坏角色语义。
- 可行性：中高。资源：单机 2D 合成 + SMPL 重定向 ~1 人周。
- 步骤：① 素材库（SMPL + $D_{rec}$）；② 增广管道（兼容 LeRobot v3）；③ 强度扫描（防本体-视觉对齐破坏）；④ 镜像增广先做任务对称性清单。
- 风险：过度增广→幻影物体误抓；SMPL 重定向保真度；镜像对非对称任务有害（需清单门控）。
- 来源：[7][22][23][32]

**I12 · 指令改写与槽位增广（灵感词：语音合成，第 2 轮）** — P1（维持）
- 维持第 2 轮：LLM 改写 + 物品名槽位替换，混训 α≈0.3 + 表示对齐正则；E3 原指令回归硬门；零推理成本。未见物品名可取自 149 池。
- 来源：[17][7][22]

**I8 · 跨具身共训（Dex3/Brainco/Inspire/WBT_SMPL 全家桶）** — P2（维持）
- 维持第 3 轮：映射源按重定向成本升序：WBT-Dex1 → Dex3 → BrainCo/Inspire → SMPL 手臂抽取 → 外部。
- 风险：负面迁移；SMPL 动作语义是「模仿人类」而非任务成功。
- 来源：[6][11][12][22][23][24]

**＋I15 · 遥操作纠错段挖掘与恢复课程（灵感词：遥操作 / 模仿学习，第 4 轮新增）** — **P0（本轮主押注；E10 精度门前置）**
- **动机**：① 榜单快照步骤分−成功率均值 8.6（F18）指向「近完成未收尾」，现有训练把 33k 遥操作演示当同质专家轨迹，丢掉了最贵的「近失败→纠正」信息；② 评测只给只读 API、无真机，无法在线要专家纠错；③ 数据卡显示演示均为成功遥操作，但轨迹内天然含滑移/重抓/回退/停顿/换手（F21）→ 这是唯一零新采集、零推理成本的 on-policy 近似纠错数据。
- **与现有方案的差异**：I4 恢复针对**外部**干扰（人碰/物体被移，评测时发生）；I15 针对**策略内部**偏差（训练数据内发生）；I2 用合成扰动；I15 用真实遥操作轨迹中的修正段。公开头部方案（MolmoAct2/WALL-OSS/DreamZero）未显式挖掘纠错段；本轮把遥操作残留字段 `pivot`/`gripper_controls`/`state_d435` 当**离线标注器**而非输入（F16/F21）。
- **技术可行性**：高——运动学事件检测（定义 14）+ 任务条件规则 + VLM/人工抽检；纠错段提取可并发跑；不改变推理接口；与 I11 的恢复压力轴、I7 的阶段训练直接衔接。难点是多抓任务的合理松手（Clear Plates、Pack Bag、Syringe Water Transfer 等）会假阳，必须任务条件 + 抽检。
- **所需资源**：D0 离线管道（18.3M 帧运动学 ~1 CPU-day；VLM 抽检 1k 段 ~数 GPU-hour；200 段人工审计 ~1 人日）；训练 LoRA 3B 级 1×A6000 先导，全量 8×A100×3–5 天；无在线成本。
- **落地步骤**：① 定义 14 事件检测器 + 32 任务条件白/黑名单（多抓任务单列）；② 全量标注 + 抽检，精度 ≥0.8 才建 $D_{rec}$；③ 构建恢复样本 + last-mile 权重（定义 15）；④ 阶段 1/2 加 $\lambda_{rec}$、$\rho$ 与课程（E10 扫描）；⑤ UniBench-X 恢复压力轴 + 全量回归；⑥ E10 过门后进 I7 RLPD 种子池。止损：精度<0.8 或回归失败 → 仅用人工审计子集 / 退化为 last-mile 加权。
- **风险**：合理多抓被误标（最大风险）；成功演示内纠错≠灾难性失败恢复；过度加权伤害正常执行；与 I16 标签共享误差传播（用同一抽检集验收）；残留字段越界（数据加载器断言隔离）。
- **来源**：[29][30][32][33][36][17]

### B. 模型架构维度

**〔修〕I3+ · 多视角几何（收缩版：头立体深度 + 腕 IR 蒸馏 + 高度图差分）** — P1（第 4 轮由 P0 收缩）
- 维持第 3 轮核心：头立体自供深度 + 数据侧双腕 IR 立体真值蒸馏 + 跨视角一致性门控（定义 16）+ 高度图差分（定义 11）+ 视角丢弃训练。
- 本轮修剪：① **腕上时序运动立体降为 E7 备选**（接触任务运动模糊+AR 风险，主范围收缩）；② 感知优先级降低（快照榜首同族以 RGB 预测深度即居首；待实况复核）；③ 若 E7 收益显著再恢复 P0。
- 资源：1×消费级 GPU 离线蒸馏 + IR 数据管道；风险：AV1 伪影、IR 部分无效（infrared_valid）、接口无 IR/d435。
- 来源：[17][24][5][32][29]

**★I4 · 人为干扰预判与恢复（意图几何）** — P1（维持；与 I15 互补）
- 维持第 3 轮：多视角 3D 意图雷达（定义 17）、表情/效价出局、SMPL 多演员行为库、身份不变特征（定义 18，与 I14 共有）、位移检测 + trimmed ICP 重定位恢复（定义 11）。
- 本轮衔接：I4 = 外部扰动恢复，I15 = 策略内部近失败恢复；两者共享 I11 回放器与失败归因（定义 9），但数据源、触发条件不同；不要互相替代。
- 风险：误冻结；干扰者出画；SMPL 重定向保真度；腰 yaw FK 误差。
- 来源：[7][10][17][22][23]

**★I5 · 双空间（joint/ee）动作头** — P0（维持）
- 维持第 2–3 轮：接口强制二选一 [17]；单模型双头 + SE(3) 一致性损失 + 置信门控；接触密集族（PlugCharger/PlugInEthernet/ZipUp…）→ joint，搬运放置族（PackBag/StackBowls/HangCup…）→ ee；对外预期 joint。
- 本轮衔接：I16 的 per-arm 输出经本项一致性投影转接口动作；I15 不改变动作空间。
- 来源：[17][5][11][22]

**〔修〕I10 · 测试时一致性自校验（吸收原 I6）** — P2（维持）
- 维持：① 双空间分歧度；② 跨视角一致性 $\kappa_t$；③（可选待定）轻量潜空间前向预测-校正；共用「不确定 → 保守动作（减速/小步/停顿）」出口，与 I9 降级、I17 重规划共用机制。
- 本轮衔接：I16 的角色低置信回退、hold 超时释放也走本项出口。
- 风险：过度保守拉低步骤分（净收益验证前置）。
- 来源：[17]

**＋I16 · 双臂角色-相位因子化（吸收 I13；灵感词：双臂协作，第 4 轮新增）** — **P1（E11 过门→P0）**
- **动机**：① 双手任务占 32 任务约半（§0.2 F19 初判），且快照抽样中 Fold Towel 18.9/25.9、Pack Bag 24.2/32.1、Plug In Ethernet 22.9/31.3 明显低于单臂放置（Place Photo Frames 34.2/45.5）→ 双手协调/接触是步骤分低谷；② 现有顶层输出把 14 维双臂 + 2 夹爪当联合向量，未显式表示「一手 hold、一手 move/grasp、换手」的角色不对称；③ 角色/换手可从遥操作状态自动标注（零新数据）。
- **与现有方案的差异**：头部方案（MolmoAct2/WALL-OSS-1.0/DreamZero）均为单 VLM/视频主干 + 联合动作块（公开资料未见角色-相位 token 或相对位姿耦合）；本项在共享主干上插入**角色-相位 token 慢层**（吸收 I13 的两级生成，弃用通用 skill-token）、**相对位姿不变量 $\Delta T$ 辅助损失**、**hold 锚点稳定器**、**换手同步惩罚**与**置信门控回退**；架构无关，可挂任意 flow/动作头。
- **技术可行性**：高——角色标签运动学自动标注（定义 16）+ 300 段抽检；辅助头 <2M 参数；hold 稳定器/碰撞屏障 <0.2ms；不改变接口/端口；风险在分类学覆盖（双 move/空中换手用软标签 + 低置信回退）。
- **所需资源**：角色标签 CPU（可复用 I15 的 D0 管道）；头 <2M 参数；LoRA/短微调 8×A100×1 周；在线增量 <2% FLOPs、<0.2ms。
- **落地步骤**：① 复用 D0 自动标注 $z^{role}_t$、换手事件、$\Delta T_t$，人工抽检 300 段；② 角色头 + per-arm flow 头 + 相对位姿辅助头（定义 16 损失）；③ 换手事件过采样 + 里程碑课程（I1）；④ 推理：hold 稳定器（$\tau_{hold}$ 看门狗）+ 换手同步 + 双臂碰撞屏障 + 低置信回退；⑤ E11 A/B（联合头 vs per-arm vs +rel vs +hold vs +屏障）与定性失败分析；⑥ 止损：角色准确率<90% 或换手 F1<0.8 或回归门失败 → 只保留「相对位姿损失 + hold 稳定器」两件小工具，或完全回退。
- **风险**：分类学不全（双 move/交接边界）；角色误判导致错误 hold（门控/超时兜底）；额外头过拟合 32 任务（共享主干 + E13 跨 backbone）；数据标签噪声与 I15 共线（统一抽检）；E11 成本（双手子集 9–14 任务）。
- **来源**：[29][31][32][33][34][35][37]

**I13 · 两级「计划 token → 运动」生成** — **已并入 I16（第 4 轮）**
- 原方案（VQ 技能词表 + plan 头 + $L_{plan}$ + E4 达标门）保留其思想：慢层离散 token + 快层连续块；慢层词表改为双臂角色-相位 token，达标门合并进 E11（角色逐帧准确率 >90%、换手 F1 >0.8），不再单独占用 E4/独立预算。
- 来源：[17][6][29]

### C. 训练策略维度

**★I7 · 四阶段训练（任务池预训练 → BC → 增广共训 → 里程碑 RLPD）** — P1（维持；接入 I15/I16/I17）
- 阶段 0：149 池预训练（E0 门）→ 阶段 1：32 任务 BC（+I12 指令增广 + 多视角一致性损失 + 身份对抗正则 + **I16 角色/相对位姿辅助损失**）→ 阶段 2：五轴增广共训（I2，含 SMPL 干扰 + 镜像 + **I15 $D_{rec}$ 恢复损失 + last-mile 加权 + I17 相位/重定时**）→ 阶段 3：里程碑 RLPD 精修（种子池加 $D_{rec}$ 代表状态）。
- 本轮纪律：原分布样本权重 ≥70%；E10/E11/E12 分别设门，门未过不向阶段 3 扩散；版本合入走 UniBench-X 回归门（定义 8）。
- 风险：灾难性遗忘（KL+回放+回归门）；I15 采样偏差/标签噪声；I16 额外头过拟合；I17 重定时失真。
- 来源：[1][7][22][29]

**＋I17 · 动作块相位条件化、重定时增广与延迟鲁棒模仿学习（灵感词：模仿学习，第 4 轮新增）** — **P1（低成本；E12 过门）**
- **动机**：① 动作块长度是唯一自由 meta 参数，头部方案用长块（DreamZero 48 步=1.6s@30Hz）；② 评测记录每步延迟及波动（F7），且人为干扰/未见物会让长块过期；③ 标准训练固定 chunk 起点/时长，测试时相位、延迟、块大小漂移无鲁棒性；④ 与 I9 的块重叠执行互补（训练侧 vs 系统侧）。
- **与现有方案的差异**：不换 backbone；在既有 flow/BC 训练中加入相位嵌入 + 随机起点 + ±10–30% 重定时增广（关节线性、SE(3) SLERP），并以 chunk size × 延迟抖动矩阵验收；公开头部方案未报告该鲁棒性。
- **技术可行性**：高——离线预处理 + 一个嵌入；不改接口；风险是重定时改变接触动力学与相位泄露任务长度（用截断对照 + 原分布回归门控制）。
- **所需资源**：CPU 预处理；小幅微调（LoRA/短训，1×A6000 可先导）；推理零额外成本（仅相位嵌入）。
- **落地步骤**：① 生成相位/重定时变体（η∈{0,0.1,0.2,0.3}，原分布权重 ≥70%）；② 加相位嵌入 $\psi(k)$（定义 17）并入阶段 2；③ E12：chunk {8,16,32,48} × 延迟 {0,50,100,200}ms × η 扫描，报步骤分均值/最坏/variance；④ 与 I9 重叠执行联调；⑤ 原指令/原分布回归硬门，失败即回退标准训练。
- **风险**：插值命令不是物理重放；相位嵌入泄露轨迹长度/任务身份；与 I9 块重叠耦合的调参；E12 成本。
- **来源**：[17][3][29][35]

### D. 接口工程维度

**★I9 · 部署与延迟工程** — P0（维持；接 issue #1 CI 门）
- 维持第 2–3 轮：N 端口共享推理后端、块重叠执行、image_resize 降带宽、CUDA 图预热、格式白名单、看门狗、故障注入；事件触发支路不侵入稳态延迟预算。
- 本轮深化：① 把 2026-12-22 的 `tests/test_conformance.py`（9 测试）[30] 挂 CI 门，再加 fuzz（metadata 越界/历史 padding/resize/token/N 端口隔离）；② 增加延迟抖动（$\Delta\tau$ 0–200ms）与 chunk size 扫描基准（与 I17 共用）；③ 角色/相对位姿头 <2% FLOPs、hold 稳定器 <0.2ms，异常/超时回退 base 动作。
- 来源：[17][3][30][38]

### E. 基础设施维度

**★I11 · UniBench-X 对抗评测台与失败归因（灵感词：用户测试，第 2 轮）** — P0（维持；加内部压力轴 + CI）
- 维持第 2–3 轮：五轴单变量注入、bootstrap CI、回归门、失败热图（定义 9）、E1 负控/正控；P_human 由 SMPL 多演员驱动 + 演员变化子轴；扰动参数表外置待飞书/Discord 对齐。
- 本轮升级：① 新增三个**内部压力轴**：恢复（物体被移/抓走/策略偏差注入，供 I15 与 I4）、双手（F19 双手子集）、延迟（chunk size×$\Delta\tau$，供 I17）——仅作开发归因，**不冒充官方五轴**；② 失败热图按「任务×轴×里程碑×角色相位」四维聚合；③ CI 挂 conformance 测试 [30]。
- 来源：[3][17][7][22][23][29][30]

**〔修〕I14 · 隐私与身份最小化（收缩为合规子清单）** — P2（成本上限 0.5 人周）
- 第 4 轮修剪：动作水印红队与查询异常红队移出清单（无可检场景/无直接计分）；保留：① 日志卫生（不留存原始帧；调试快照人脸模糊 + 30 天删除；CI 断言）；② 人本特征最小化（无脸 embedding，与 I4 共有，定义 18）；③ 人类素材一律 SMPL/合成人（I2）；④ 遥操作残留字段只离线用、推理层断言隔离（I15/I16 共用）。
- 风险：隐私项无直接计分回报（成本上限 0.5 人周）；身份对抗可能损失判别力（E8 净收益验证）。
- 来源：[3][7][17][22][23][32]

## 2. 优先级与预算（第 4 轮更新）

| 优先级 | 项 | 理由 | 预期步骤分影响面 |
|--------|----|------|------------------|
| P0 | **I11 评测台**、**I15 遥操作纠错挖掘（新，主押注）**、**I1 任务池预训练**、I5 双空间、I9 接口 | I11 是验证前置；I15 用零新采集数据直击步骤分缺口 8.6；I1 为确定性语料红利；I5/I9 为接口必选项 | 近失败恢复 + 全任务稳定性 + 接触精度 + 迭代速度 |
| P1 | **I16 双臂角色-相位（新，E11→P0）**、**I17 动作块相位/重定时（新）**、I3+ 多视角几何（收缩）、I4 意图雷达、I2 增广、I7 四阶段、I12 指令增广 | I16 直击双手/接触低谷，I17 低成本补时序鲁棒性；I3+ 因感知非主矛盾降权；I4 不确定性最高；I2/I7/I12 为乘数 | 双手任务 + 延迟/相位鲁棒 + 四类泛化 + 全任务 |
| P2 | I8 跨具身、I10 自校验、I14 隐私（收缩） | 成本高/收益不确定/合规；I13 已并入 I16 | 边际改进 + 合规 |

算力基线：任务池预训练 ~8×A100×1–2 周（E0 通过后）；3B 级全量微调 8×A100×1–2 周；I15 D0 全离线（1 CPU-day + 数 GPU-hour VLM + 1 人日审计）；I16 辅助头 <2M、在线 <2% FLOPs；I17 离线增广 + 小改主干；E10–E12 先导在 1×A6000/4090；I11/I14 低算力。

## 3. 集成路线图（第 4 轮更新）

- **M1（第 1–2 周）**：**实况复核榜单/榜单快照** + E0 任务池审计 + **I11 骨架 + 三个内部压力轴** + **I15 D0 原型**（FoldTowel/PackBag/PlugInEthernet 三条任务先跑事件检测）+ `tests/test_conformance.py` 挂 CI + BC/flow 基线与 chunk-phase 基线。
- **M2（第 3–5 周）**：I15 全量标注 + 200 段审计（精度门 0.8）+ **E10**；I17 相位/重定时 + **E12**；I3+ 收缩版（头立体 + 腕 IR 蒸馏 + 高度图差分）；I5 双空间 + I12；E0 过则并行启动 149 池预训练。
- **M3（第 6–8 周）**：I16 角色标签 + per-arm 头 + 相对位姿损失 + hold 稳定器 + **E11**（止损门）；I4 意图雷达 + 恢复管线（E2，与 I15 共用回放器）；I7 集成 I15/I16/I17 + 阶段 3 RLPD；I2 SMPL + 镜像增广。
- **M4（第 9–10 周）**：I9 延迟抖动/多端口/CI 全绿 + I14 合规最小检查 + **E13（跨 backbone）/E14（接口）** + 全量回归门 → 首次官方提交演练。
- **持续**：实况榜单与飞书/Discord 对齐；维护「测试台假设 vs 官方事实」差异清单（含 F18 快照复核、任务名映射、双手/纠错标签定义）。

## 4. 迭代日志

- **第 1 轮（2026-12-28）**：重建清单为 UniBot 赛道基线版，共 10 项（I1–I10）；修剪 LLM-EMBC-AVD+ 三条线索。
- **第 2 轮（2026-12-29）**：灵感词「用户测试/激光雷达/语音合成」。新增 I11/I12/I13；I3→I3+；I4 恢复原语落地；I8 修订；I6 降权待裁。
- **第 3 轮（2026-12-29，灵感词「多视角视觉/情感计算〔重复〕/隐私保护」）**：检索重大新事实——官网解封（排行榜仍 Coming Soon）、HF 任务池 478 数据集（Dex1 149 / WBT 291〔SMPL 232〕/ Dex3 13 / BrainCo 9）、腕部 IR 立体对（F16）、SMPL 人类动捕结构（F15）、飞书手册与 Discord 资源（F10）。清单变化：I1 升 P0（149 任务池预训练 + E0 审计门）；I3+ 升级为多视角几何；I4 深化为意图几何；I2 人类注入改 SMPL；I7 四阶段；I6 并入 I10；新增 I14；I8 扩为全家桶。
- **第 4 轮（2026-12-29，新循环第 1 轮，灵感词「遥操作 / 模仿学习 / 双臂协作」）**：**检索新事实**——搜索索引快照首次出现 8 行榜单（榜首 29.7%）、8 条 runs、32 任务全名单（F18/F19；实况仍 Coming Soon，待复核）；GitHub issue #1（2026-12-22）conformance test suite（F14/F20）；FoldTowel 数据卡确认遥操作残留字段与无标签成功演示（F16/F21）；头部方法外部事实（MolmoAct2/WALL-OSS-1.0/DreamZero/UnifoLM-WLA-1.0/HanToken，F20）。**清单变化**：新增 **I15（遥操作纠错段挖掘，P0）**、**I16（双臂角色-相位因子化，P1；吸收 I13）**、**I17（动作块相位/重定时，P1）**；I3+ 收缩为 P1（头立体+腕IR+高度图，腕时序立体降为备选）；I14 收缩为合规子清单（≤0.5 人周）；I1/I2/I7 挂接 I15/I16/I17；修剪记录新增 5 条（不复刻大 backbone、不做在线 DAgger、I13 合并、I14 水印移出、I3+ 收缩）。**待办更新**：① 下轮必须实况复核榜单快照（当前快照/实况不一致）；② 飞书手册浏览器复核（规则/扰动口径/得分点）；③ E0 任务池审计先于预训练；④ unitree_sim_isaaclab_usds 内容待查；⑤ Discord 信息对齐；⑥ **新增 E10/E11/E12/E13/E14**（纠错标注精度、双臂角色门、块相位/延迟、跨 backbone、接口 conformance）；⑦ 3 处任务名映射待核；⑧ 残留字段推理禁用断言。

## 5. 本轮押注（一句话）

本轮最值得押注的是 **I15「遥操作纠错段挖掘与恢复课程」**：它用零新采集、零推理成本的方式把 33k 遥操作演示里的近失败—纠正段变成恢复监督，直接对准步骤分−成功率约 8.6 分的近完成损失，并对任意 backbone 可加；只需以 E10 的 200 段人工审计精度门（≥0.8）与下轮榜单实况复核为前置，I16/I17 作为同一数据底座上的双手与时序乘数。

## 6. 本轮最大风险（一句话）

若榜单快照只是预览数据、且纠错/角色自动标注把任务自身的合理多抓与换手误标为「偏差」，I15/I16 会放大错误监督——所以第一优先级是下轮实况复核 + 先建 200 段人工审计的标签精度下限（≥0.8）再谈训练收益。
<!-- ARTIFACT:END -->