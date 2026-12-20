<!-- ARTIFACT:START -->
# 产物区 · R7 UniBot-V1 方案 v8 · 灵感驱动研究循环（用户口径第 2 轮，内部 R7）（2026-12-20）· 灵感词：**力觉传感 / 场景落地 / 竞品分析**

> 继承与口径：继承 v7 全部内容（C0–C24、MiX-32 v2、PV 栈、A1–A26、接口/部署纪律、任务卡实查记录）；本轮新增 **C25 PFP**，深化 **C22 v2 / C23 v2 / C24 v2**，修正 **A23/A25/A24**；主押注调整为「**C25 PFP 无传感器力通道**」P0，C22 v2 为评测主线，C18 仍为模型侧上限主线（M0/M2 优先）。检索日期：**2026-12-20**；来源见 §10。

## 0. 结论先行

1. **榜单是合成占位（本轮最重要事实）**：`leaderboard.html`/`runs.html` 仍「Coming Soon」；`leaderboard_data.json` 可访问，但页面 JS 注释明确写 “The real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the '排行榜即将公开' overlay”，`generated_from: gen_leaderboard.py`；每模型 `step_score = success_rate × 常数`（1.3053–1.3707，逐任务 std ≤ 0.0002），跨模型任务成功率相关均值 ≈ 0.10（范围 −0.21–+0.35）。用户提到的「榜首 29.7%」即 MolmoAct2 占位值，不能用于架构/调参决策；真实榜单未公布。
2. **32 任务 slug 全解析（E17 的 slug 猎取解决）**：challenges.html 的 `TASKS` 数组给出 32 个真实 slug（见 §1.2；如 `organize_test_cube`=Arrange Test Tubes、`stack_bowls_three`=Stack Bowls、`sort_food_conveyor`、`pack_iphone`、`pencil_case`、`syring_water`）。已实查 14/32 张任务卡（本轮新增 4 + 上轮 10）；评分结构确认：3 步任务 30/30/40；2 步 50/50；4 步 25×4；5 步 20×5；末步接触密集操作占 40% 且 gate 成功。
3. **排序规则修正（A25 更新）**：占位页榜单 JS 先按 `avg_success_rate` 降序、再按 `avg_step_score` 降序 tie-break → **成功率优先、步骤分次级**（真实公式待邮件确认）。C22 的 EpsS 从「主目标」降为「辅助稠密训练信号」；主目标改为 full-task success；末步有效价值 = 40 + 100·1[success]（远高于名义 40），是本轮最大杠杆。
4. **力觉传感新事实**：挑战 API/数据 schema 只有标量夹爪开合（Dex1 range **5.5 open → 0.0 close**），**没有力/力矩/触觉观测**；Dex1-1 硬件本身无触觉（官方页只列电机角度/角速度/力矩/温度反馈与控制，5–120N 可调抓力），且挑战接口不暴露力。数据集同步提供 `action.*` 与 `observation.state.*`（30fps、4 相机 480×640、同帧对齐）→ 可离线/在线计算 **action-state residual**，是免费力代理。
5. **实证（官方 HF parquet，file-000 抽样）**：HangCup 719 eps/130,565 帧（6.05s/ep；全量 1,043 eps/194,564 帧）；PlugCharger 269 eps/130,958 帧（16.23s/ep）。夹爪 blocked（cmd<1 且 state>0.5）：HangCup 右夹爪 1,891 帧 = 闭合帧 3.6%，719/719 episodes 出现；PlugCharger 左 38.2%（70/269 eps）、右 14.8%（8/269 eps）。PlugCharger 右臂/右 EE 的 late20 vs early20 residual 明显升高（同帧：arm 0.1026 vs 0.0611 rad；EE 27.4 vs 13.6mm；next-frame：arm 0.0959 vs 0.0517；EE 26.1 vs 12.8mm），ep21 f438–447 持续 ~112–114mm（cmd 1.101/state 1.452），ep22 f321–330 峰值 ~142mm。**关键校正**：raw residual 受运动速度混淆（next-frame 最大残差出现在开爪快速运动帧，如 ep221 f347 187.9mm/cmd=state=4.5；blocked 帧反而低速、raw 残差较小）→ 必须用 motion-conditioned innovation + blocked 二值信号，不能把 raw residual 直接当力。
6. **新增 P0：C25 PFP（Proprioceptive Force Proxy，无传感器力通道）**：motion-conditioned residual innovation（由上一帧动作/速度预测下一帧状态，残差=观测创新）+ gripper blocked（cmd<1 & state>0.5）+ C18 潜残差；零接口成本、零硬件、可离线从 32k demos 预训练/标定；部署计算 `r_t = s_t − f(a_{t-1}, o_t)`（简化 `a_{t-1} − s_t` 按速度分层标准化），作为 force token / 门控 / 恢复触发（C19/C21）。
7. **竞品分析**：公开规格（AY-Robots Arena，2026-12-20 实查）：MolmoAct2 5.5B/10GB/16GB卡/180ms/Apache-2.0；WALL-OSS-0.5 4B/7.5GB/12GB/Apache-2.0；LingBot-VLA 2.0 6B/11GB/16GB/130ms/Apache-2.0；π0.5 3.6B/8GB/Apache-2.0 code+Gemma weights；GR00T N1.5 2.7B/5.1GB/8GB/NVIDIA OneWay NC；DreamZero 14B/26GB/40GB/150ms/CC BY-NC；UnifoLM-VLA-0 参数未公布/CC BY-NC-SA。结论：3–6B 开源 VLA 是可行前沿；14B DreamZero 权重 26GB × N 放不下单卡（N≥2），且 CC BY-NC；外部材料默认 P2，A6 允许才启用。力觉文献（摘要级）：ForceVLA2（CVPR 2026，+48.0% vs π0/+35.0% vs π0.5，需力信号）、FD-VLA（ICRA 2026，无传感器推理但训练需力标签）、TaF-VLA（需触觉/F-T）、FR-VLA（CoRL 2026，外置 tokenized force pathway）→ PFP 的差异是**训练/推理均无力标签、仅用本体残差+夹爪阻塞**。
8. **优先级**：P0 = C0/C1 v7/C2/C3 v2/C13 v3/C14/C15/C17(M0)/C18(M0+M2)/C19/C20/C22 v2/C24/C25/PV 栈；P1 = C4/C5/C6/C7/C8/C16/C21/C23 v2；P2 = C9/C10/C12；修剪：按占位榜单选架构、14B WAM 主线、EpsS 作为主排序目标。
9. **一句话：力觉传感给「接触真相」，场景落地给「成功优先」，竞品分析给「部署约束」——三者把 C25 PFP 推成主线，C22 v2 负责把接触能力兑换成成功率，C23 v2 负责确保它能落地。**

## 1. 本轮事实核查（检索日期 2026-12-20）

### 1.1 榜单与访问通道

| 项 | 本轮实查 | 含义 |
|---|---|---|
| leaderboard.html（webfetch html） | 仍「Coming Soon」；JS 注释 “randomly-generated leaderboard … blurred … overlay”；`fetch("leaderboard_data.json")` | 占位数据只用于 UI 预览，不进决策 |
| leaderboard_data.json | `generated_from: gen_leaderboard.py`；32 tasks/8 models/generalist 8/specialist 0；任务成功率跨模型相关均值 0.098 | 合成结构直接证据 |
| 排序 JS | `ranked.sort((a,b)=>(b.avg_success_rate-a.avg_success_rate)||(b.avg_step_score-a.avg_step_score))` | 占位页显示成功率优先、步骤分 tie-break；A25 更新，真实公式待确认 |
| runs.html / schedule | runs 仍占位；schedule.html 404（上轮 schedule API 可通、本轮全 567） | 真实运行记录/时段不可得 |
| challenges.html | 32 任务/32,000 eps/169h；TASKS 数组 32 个 slug；数据集合链接；参赛 6 步 | E17 的 slug 猎取解决 |
| 访问通道 | curl 官网页面/tasks_v2 返回 567 EdgeOne；webfetch 可读页面/JSON；带浏览器 UA 的 curl 可读 leaderboard_data.json | 需要 webfetch/浏览器 UA |
| 飞书规则文档 | 不可读（仅 LinkedIn pixel） | 规则/公式仍以官网/邮件为准 |

**占位数字（仅记录，不作证据）**：generalist top-8：MolmoAct2/DexHacker 29.7/39.0；WALL-OSS-0.5/Generalist Robotics 28.5/38.9；DreamZero/World Model Lab 27.9/37.9；Spirit-v1.5/VLAGO 25.9/34.4；DM0/Embodied AI Institute 23.5/31.7；PI-0.5/RoboReasoner 22.8/30.6；GigaBrain-0/xembody 22.6/29.5；GR00T N1.5/Humanoid Dynamics 20.5/28.1。step/success 比值 1.3053–1.3707；逐任务标准差 ≤0.0002；跨模型任务成功率相关均值 0.098（−0.208–0.353）。用户 names 亦为占位/展示名，不当作真实团队。

### 1.2 32 任务 slug 与评分结构（E17 交付）

**TASKS 数组（challenges.html 实查，2026-12-20）**：`hang_the_cup`、`fruit_basket_collection`、`pack_the_doll`、`sort_fruit`、`disconnect_ethernet`、`color_arrangement`、`place_photo_frames`、`organize_bookshelf`、`toolbox_storage`、`plug_charger`、`pick_out_battery`、`unlock`、`organize_test_cube`、`open_pill_bottle`、`organize_tools`、`fold_towel`、`organize_stationery`、`pack_bag`、`zip_up`、`paper_cup_stacking`、`clear_plates`、`spell_robot`、`store_racket`、`sort_food_conveyor`、`stack_cups`、`plug_in_ethernet`、`stack_bowls_three`、`store_earphones`、`pack_iphone`、`remove_pinned_note`、`pencil_case`、`syring_water`。

**slug ↔ 榜单名映射（关键差异）**：`sort_fruit`=Fruit Sorting；`organize_test_cube`=Arrange Test Tubes（T13，30/30/40，zh_name 整理试管）；`sort_food_conveyor`=Conveyor Food Sorting（T24，50/50）；`stack_bowls_three`=Stack Bowls（T27，30/30/40）；`pack_iphone`=Pack Phone（T29，30/30/40）；`pencil_case`=Organize Pencil Case；`syring_water`=Syringe Water Transfer；`stack_bowls` 不是有效 slug（上轮 404 原因）。

**已实查任务卡（本轮新增 4 + 上轮 10 = 14/32）**：
- 本轮：`organize_test_cube` T13 30/30/40（抓试管1/2/3 放回架）；`stack_bowls_three` T27 30/30/40（碗1放中间/碗2叠碗1/碗3叠碗2）；`sort_food_conveyor` T24 50/50（抓传送带食品/按类放右侧架）；`pack_iphone` T29 30/30/40（放托盘/放手机/盖盒）。
- 上轮：50/50（hang_the_cup、disconnect_ethernet、zip_up、syring_water）；30/30/40（plug_charger、place_photo_frames、color_arrangement、paper_cup_stacking、plug_in_ethernet、unlock）；25×4（toolbox_storage、organize_tools）；20×5（fold_towel）。
- **结论**：32 张卡的评分结构可按 step 数分族；E17 仍需在提交前逐一解析其余 18 张卡（建议按 32 slug 批拉 info.json，webfetch/带 UA）。任务卡 `generalization.human_*_note` 继续用于 PRS 参数化。

### 1.3 接口力觉盲区与 Dex1-1

| 项 | 实查 | 对设计含义 |
|---|---|---|
| 挑战 schema（数据卡/info.json） | `observation.state.*` 只有关节/EE 位姿/夹爪标量/躯干/相机位姿；无 force/torque/tactile 键；`action.*` 同理 | **API 力觉盲区**；力信息只能从动作-状态关系推断；加装硬件传感器也不进策略输入 |
| G1_Dex1_HangCup 数据卡 | Dex1 gripper range **5.5 – 0.0, open → close**；4 cameras head stereo L/R + wrist L/R；30fps；480×640；1.04k eps/194,564 rows | 夹爪方向 A23 解决：大=开、小=关；全量 HF 数据规模 |
| Dex1-1 官方规格（unitree.com/Dex1-1；support.unitree.com） | 行程 85/90mm；夹力 5–120N 可调；速度 50–375mm/s；位置分辨率 0.1mm；电机反馈 角度/角速度/力矩/温度；控制 角度/角速度/力矩/刚度/阻尼；**无触觉传感器** | 硬件内部有力矩，但挑战 API 不暴露；PFP 只能走外部可观测的 action/state |
| UnifoLM 数据处理规范（继承） | 30fps、chunk_size=30、夹爪 minmax q01/q99、EE SE(3) 相对动作、G1 腿顺序 | PFP 的归一化/对齐沿用官方口径 |

### 1.4 PFP 实证：动作-状态残差与夹爪阻塞（官方 HF parquet）

**口径说明**：
- `same-frame residual`：`|a_t − s_t|`（数据标签/状态同帧差，离线诊断用；臂为 7 关节 L2，EE 为 xyz 位置误差 mm）。
- `next-frame residual`：`|a_{t-1} − s_t|`（部署可计算：上一帧动作 vs 当前帧状态；PFP 线上默认口径）。
- `blocked`：`action.gripper < 1.0` 且 `state.gripper > 0.5`（命令闭合但未闭合到阈值，接触/阻塞代理；按任务校准）。

| 数据集/file-000 | HangCup | PlugCharger |
|---|---|---|
| rows / episodes / 平均时长 | 130,565 / 719 / 6.05s | 130,958 / 269 / 16.23s |
| 臂残差 same-frame L2 均值（L/R） | 0.063 / 0.090 rad；p99 0.17 / 0.31 | 0.066 / 0.084 rad；p99 0.23 / 0.29 |
| 臂残差 next-frame L2 均值（L/R） | 0.053 / 0.067 rad；p99 0.13 / 0.22 | 0.055 / 0.071 rad；p99 0.16 / 0.23 |
| 右 EE 残差 same-frame 均值 / p99 | 18.8 / 56.7 mm | 18.5 / 76.3 mm |
| 右 EE 残差 next-frame 均值 / p99 | 16.9 / 45.8 mm | 17.6 / 76.6 mm |
| blocked（右夹爪） | 1,891 帧；闭合帧 3.6%；719/719 eps | 39 帧；闭合帧 14.8%；8/269 eps |
| blocked（左夹爪） | 7 帧；闭合帧 6.4%；3/719 eps | 1,389 帧；闭合帧 38.2%；70/269 eps |
| 右臂 late20 vs early20（same-frame L2） | — | 0.1026 vs 0.0611 rad（×1.68） |
| 右臂 late20 vs early20（next-frame L2） | — | 0.0959 vs 0.0517 rad（×1.86） |
| 右 EE late20 vs early20（same-frame） | — | 27.4 vs 13.6 mm（×2.01） |
| 右 EE late20 vs early20（next-frame） | — | 26.1 vs 12.8 mm（×2.03） |
| 极端帧 | — | ep21 f438–447：~112–114mm，cmd 1.101/state 1.452（持续阻塞）；ep22 f321–330：峰值 ~142mm；ep221 f347：187.9mm 但 cmd=state=4.5（开爪快速运动，**非接触**） |

**解释（必须写进 PFP 设计）**：
1. **blocked 信号可靠且极便宜**：HangCup 3.6% 闭合帧、PlugCharger 左 38.2% 闭合帧，且 HangCup 719/719 eps 都出现；说明「命令闭合但状态未闭合」是跨任务反复出现的接触/阻塞事件。
2. **raw residual 被运动混淆**：next-frame 最大残差多在开爪快速运动（cmd=state=4.5）；blocked 帧因机器人低速，raw 残差反而小（HangCup blocked EE 14.4mm vs closed-notblocked 19.0mm；PlugCharger 右 blocked 11.4mm vs 17.2mm）。因此 PFP 必须做 **motion-conditioned**：先由 `a_{t-1}`/速度预测期望 `s_t`，用 innovation `s_t − f(a_{t-1}, o_t)`，或按速度分层标准化；不能把 raw residual 直接当力。
3. **接触阶段 residual 升高**：PlugCharger 右臂/右 EE late20 比 early20 翻倍；ep21 持续 ~114mm 与 cmd/state 差吻合，是插入/接触受阻的直接证据。
4. **blocked 帧的 EE z 方向残差（same-frame，mm）**：HangCup blocked +12.3 vs open +11.2（差 ~1.1mm，弱）；PlugCharger +7.1 vs +2.4（差 ~4.7mm，强）→ residual 的增量信息在插入类任务更强；HangCup 主要靠 blocked 信号。
5. **结论**：PFP = `blocked`（鲁棒、跨任务）+ `motion-conditioned residual`（方向/强度/阶段信息）+ `C18 latent residual`（预测创新，可选）。三者互补，零接口成本。

### 1.5 竞品与力觉文献（2026-12-20 摘要级实查）

**竞品规格（AY-Robots Arena；数字为公开页面口径）**：

| 模型/机构 | 参数 | 权重/卡 | 延迟 | 许可证 | 备注 |
|---|---|---|---|---|---|
| MolmoAct2 / AI2 | 5.5B | 10GB / 16GB | 180ms | Apache-2.0 | 100% LIBERO；44.3% RoboEval |
| WALL-OSS-0.5 / X Square | 4B | 7.5GB / 12GB | n/a | Apache-2.0 | 96.5% LIBERO；61.1% real 15-task |
| LingBot-VLA 2.0 / Robbyant | 6B | 11GB / 16GB | 130ms | Apache-2.0 | 66.2% GM-100；93.52% RoboTwin 2.0 |
| π0.5 / Physical Intelligence | 3.6B | 8GB reported | n/a | Apache-2.0 code, Gemma terms weights | 98.8% LIBERO；SO-100 92/100 |
| GR00T N1.5 / NVIDIA | 2.7B | 5.1GB / 8GB | n/a | NVIDIA OneWay NC | 93.3% real GR-1 |
| DreamZero / NVIDIA | 14B | 26GB / 40GB | 150ms | CC BY-NC | 62.2% real AgiBot（论文协议） |
| UnifoLM-VLA-0 / Unitree | 未公布 | 未公布 | 未公布 | CC BY-NC-SA | 100% LIBERO；官方底座 |
| Spirit-v1.5、DM0、PI-0.5、GigaBrain-0 | 待查 | — | — | — | 仅出现在占位榜单，规格待核实 |

**显存×N 粗算（权重 bf16；不含激活/KV）**：N=3 时 MolmoAct2 30GB、WALL-OSS 22.5GB、LingBot 33GB、π0.5 24GB、GR00T N1.5 15.3GB、DreamZero 78GB。若评测机为单卡 40–48GB，DreamZero×3 放不下；4–6B 开源模型可行（需实测激活/并发）。**结论：14B WAM 不作主线；3–6B Apache-2.0 + 小动作专家是可行前沿。**

**力觉 VLA 文献（arXiv 摘要实查）**：
- **ForceVLA2**（arXiv:2603.15169，CVPR 2026）：force-aware hybrid force-position control；在 5 个接触密集任务上优于 π0 +48.0%、π0.5 +35.0%；需力信号/ForceVLA2-Dataset。
- **FD-VLA**（arXiv:2602.02142，ICRA 2026）：Force Distillation Module 从视觉+状态查询蒸馏 force token，对齐真实力 latent；推理无需力传感器，但训练需要真实力信号；摘要称蒸馏 token 优于直接传感器力测量。
- **TaF-VLA**（arXiv:2601.20321）：tactile-force alignment；需要触觉阵列+6轴 F/T+TaF-Dataset（>10M tactile observations）。
- **FR-VLA**（arXiv:2610.25981，CoRL 2026）：外置 tokenized force pathway + force admission signal；需要力通道。
- 其他（待深读）：FAVLA 2602.23648、CRAFT 2602.12532、TORL-VLA 2606.09337、LIFT 2607.14236、TAO-Force 2609.18497。
- **定位**：已有方法要么需要力/触觉硬件（ForceVLA2/TaF-VLA/FR-VLA），要么需要训练期真实力标签（FD-VLA）；**PFP 的训练与推理都只用本体 action/state 残差+夹爪阻塞，适配 UniBot 的力盲 API**。

### 1.6 数据集/文献/方差算术更新

| 项 | 结果 | 来源/日期 |
|---|---|---|
| HF G1_Dex1 系列 | 162 个数据集；2026-10-14 修改批次 85 个；挑战 32 个 | HF API，2026-12-20 |
| 挑战集 | 32,000 eps / 169h → 平均 19.0s/ep；HangCup 全量 1,043 eps/194,564 帧（数据卡）；file-000 719 eps（6.05s/ep）；PlugCharger file-000 269 eps（16.23s/ep） | HF 数据卡/文件，2026-12-20 |
| 真实 episode 时长 vs 占位 | 占位 board 平均 44s 是合成值；真实 6–16s（任务间差异大） | 对比 |
| 方差算术（A24 更新） | 210min×N÷160 格÷15–30s ≈ **5–15 rollouts/格**（此前 2–5 偏悲观）；p=0.25 时 n=5/10/15 的格级 std ≈ 0.19/0.14/0.11 | 估算；A24 仍待官方确认 |
| rliable/LIBERO | 继承 v7；少 rollout 用 IQM/bootstrap CI；LIBERO 协议数十次/任务 | arXiv:2108.13264；2306.03310 |

**含义**：n_g 比上轮估计多，但仍不足以让单轮小差异可靠；C24 确定性档/内 IQM 仍必要，但「按 n=2 最坏设计」改为「按 n=5–15 估计、以 A24 为准」。

## 2. 创新点清单 v8（全量台账）

> 规则同 v7：每项含「动机/差异/可行性/资源/步骤/风险回退」。C0–C24 继承并压缩；**C25 新增；C22/C23/C24 为本轮 v2 更新**。

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C0 协议适配** P0 | 接口错零分 | 继承 v2 README 双 token/历史帧语义 | README 可复刻 | CPU | schema 冻结→PV-A'→gate | A1/A2/A8 未决；回退 joint 保守输出 |
| **C1 v7 多时域动作头 + horizon/T_a 解耦** P0 | 官方 chunk=30；部署小盲窗 | 内部 H=30；metadata T_a∈{4,8} 只暴露前 T_a；历史帧 `[-3,0]/[-10,-5,-2,0]` | 标准做法；带宽待测 | 1–4 GPU | pilot→E1→E15 | 历史帧带宽/延迟；回退无堆叠 |
| **C2 延迟/批处理** P0 | §6 记录延迟变异性 | 并入 C24：固定路径/逐请求批/下采样 | 工程成熟 | profiling | E5/E12/E18 | 抖动；回退 N=1/关 M1 |
| **C3 v2 verifier** P0 | 候选择优 | **本轮改 `S(a)=ΔP(success)+λ·ΔEpsS`（λ小；成功率优先）** | 同 v7 | GPU | E2/E12 | 同 v7 |
| **C4 边界监控** P1 | 异常检测 | 不变 | 同 v7 | GPU/CPU | E3 | 同 v7 |
| **C5 动作空间** P1 | joint/ee | 不变；默认 joint | API 支持 | 邮件/debug | A8 前不上 ee | 同 v7 |
| **C6 检索** P1 | C21 重定位辅助 | 不变 | 可构建 | CPU | E4 | 同 v7 |
| **C7 恢复对** P1 | 无失败数据 | 合成受 PRS 幅度约束；+PFP blocked 触发 | 缝合可行 | GPU/CPU | 生成→守门→C13 | 同 v7 |
| **C8 评分步 prompt** P1 | 任务语义 | score_steps 解析器（32 slug 已得） | 解析可行 | CPU | E17 | E17 |
| **C9 外部数据/权重** P2 | A6 未决 | 默认关闭；外部 3–6B 仅 A6 允许 | 待 A6 | 授权 | 邮件 | 同 v7 |
| **C10 长线学习** P2 | 跨轮改进 | 不变 | 需日志 | 日志 | 冻结字段 | 同 v7 |
| **C12 归档** P2 | — | 不重开 | — | — | 仅编号 | — |
| **C13 v3 MiX-32（分值密度 + 弱格重分配）** P0 | EpsS 目标落到数据 | 帧权 ∝ w_s/n_s；按 ΔP(success)/成本 与 ΔEpsS/成本 弱格加权；**success 主、EpsS 辅** | 纯 CPU | <30min | E17 解析→pilot→全量 | 阶段标签噪声；回退均匀 |
| **C14 EPCH 阶段-接触-进展** P0 | 阶段感知 | 阶段标签挂 score_steps；+PFP blocked 作为接触标签 | 同 v7 | 1 GPU | E8→M0→M1 | 同 v7 |
| **C15 CAAG 动作治理** P0 | 零接口错 | 继承 + C24 健康度 + PFP blocked 统计 | 纯工程 | CPU | PV-A' | 同 v7 |
| **C16 SBEI 时段能量** P1 | 3.5h 运维 | 不变 | profiling | 监控 | E5/E9 | 同 v7 |
| **C17 MSO-RG 多机编排 M0** P0 | N 端口随机顺序 | 继承；N 台机器人随机顺序+恰 N 端口 | 纯工程 | CPU | 预检→监控→E11 | A26 待定 |
| **C18 BiSafe-WM** P0 模型主线 | 未来预测/残差 | 继承；Δprogress 输出挂 success+EpsS；**latent residual 进 C25** | 同 v7 | 1–2 GPU-days pilot | E12 | 同 v7 |
| **C19 HACS chunk 级人因安全** P0 | 人因干扰轴 | 继承；PRS 回归；PFP 阻塞/高残差触发降速/回退 | 同 v7 | 感知 10–30ms | §v7 3.2+PRS | 同 v7 |
| **C20 BRPC 双臂角色协调** P0 | hold+act 任务 | 继承 | 同 v7 | 1 GPU | E14 | 同 v7 |
| **C21 HIRD 扰动重做** P1 | T1/T3 扰动 | 继承；PRS 标定；PFP blocked 触发重做 | 同 v7 | 复用 C18/C14 | E16 | 同 v7 |
| **C22 v2 DP2 双画像（成功优先版）** **P0** | 榜单成功率优先；EpsS 易把资源错配到前序抓取 | v7 的 EpsS 目标改：**主目标 P(success)，EpsS 为辅助稠密信号**；末步有效价值 `40+100·1[success]`；PRS 保留 | 解析 14/32 已验证；改 loss 系数 | CPU+GPU pilot | §3.2：E17 全卡→success loss→PRS→C13/C14/C3 | A25 真实公式未知；回退双指标报告 |
| **C23 v2 MMS 选材决策矩阵** P1 | 显存×N、延迟、A6、许可 | **竞品规格更新：3–6B 开源前沿；14B WAM 修剪；默认 M-A 小专家** | 矩阵+实测 | profiling | §3.3：A6/A26 后定→E5 实测 | A6 拒绝→锁 M-A；实测不达标→降参/量化/下采样 |
| **C24 v2 DRI 确定性推理与方差管理** P0 | §6 延迟变异性；n_g=5–15 仍高噪声 | 继承 L0–L3；**方差算术按真实时长更新；PFP blocked 进健康度** | 工程可控 | CPU/GPU profiling | §3.4：L0→L3→E18 | 确定性伤性能→回退低温度随机 |
| **C25 PFP 无传感器力通道（新）** **P0 本轮主押注** | API 无力/触觉；Dex1 无 tactile；接触任务末步 40%+gate 成功 | 与 ForceVLA2/TaF-VLA/FR-VLA（需硬件）、FD-VLA（训练需力标签）不同：**训练/推理均仅用 action-state motion-conditioned residual + 夹爪 blocked**；零接口、零硬件 | 32k demos 可离线；部署一次减法；blocked 规则已实证 | CPU 离线标定；可选小 head GPU | §3.1：E19 离线统计→阈值/标定→force token/gating→C19/C21 恢复集成 | residual 受运动/摩擦/负载混淆；blocked 误报（空抓/闭合）→ 必须 motion-conditioned+分层校准；回退只用 blocked/只日志 |
| **PV-A' 接口 mock** P0 | 本地拦截 | +C25 残差/blocked 计算与日志、C22 v2 标签、C23 部署形态 | README v2 可复刻 | CPU | E0 | 回退 PV-C |
| **PV-B+ latent 代理** P0 | C18 离线门 | 继承（+C25 特征） | 同 v7 | GPU 1–2 天 | E12 | 同 v7 |
| **PV-C' 分阶段提交** P0 | debug-first | V0 基线（C0+C1 v7+C13 v3+C15+C17M0）；V1 +C18M0+C19+C22 v2+C24 L1/L2+C25a(Log)；V2 +C20/C21+C25b(Gate/Recover)+C18M2/M1 | 同 v7 | slot | E6→E7→E10 | 同 v7 |

**本轮修剪/降级**：
- 按占位榜单数据选架构/调参 → **剪除**（合成数据）。
- 14B WAM 作为主线 → **修剪**（26GB×N 放不下；CC BY-NC；A6 风险）；仅作 C23 对照。
- EpsS 作为主排序目标 → **降级**为辅助稠密训练信号；主目标 P(success)。
- 从零训练 6B+、触发式可变延迟 verifier 维持禁止；C11 空号；外部通用 VLA 默认 P2（A6 允许才启用）。

## 3. 本轮新机制完整设计

### 3.1 C25 · PFP：无传感器力通道（Proprioceptive Force Proxy）

**问题**：UniBot API 只有位置/速度/夹爪开合，无力/力矩/触觉；但 32 任务中抓取、插入、盖章、拉链、拧瓶盖等接触密集步骤决定成功；C22 v2 的成功优先使末步接触更关键。即使加装硬件力传感器，挑战 API 的观测 schema 不含 force 字段，策略也收不到；所以必须从 API 可见的 action/state 反推。需要一种**零接口成本**的力/接触代理。

**定义（部署时可计算）**：
- 状态 `s_t`：`observation.state.*`（左右臂 7 关节、EE 6D、夹爪标量、躯干/腰）。
- 上一帧动作 `a_{t-1}`：服务端返回 chunk 的上一步（或当前执行块的第 1 步）。
- 残差：`r_t = s_t − f(a_{t-1}, o_t)`，其中 `f` 是**运动条件预测器**（一阶/二阶速度模型，或小 MLP/GRU，输入上一帧动作、上一帧状态、当前视觉特征，预测无接触下的 `s_t`）。简化版：`r_t = a_{t-1} − s_t` 再按速度/动作幅值分层标准化。
- 夹爪阻塞：`b_t = 1[action.gripper_{t-1} < θ_cmd and state.gripper_t > θ_state]`（本轮实证用 `<1.0` 与 `>0.5`，按任务校准；Dex1 5.5 open → 0 close）。
- 力代理 token：`φ_t = [r_t^{arm}, r_t^{EE}, b_t, r_t^{gripper} = action.gripper_{t-1} − state.gripper_t, ||v_t||]`，归一化后作为策略输入 token 或门控标量。
- 可选：C18 latent residual（预测未来潜 vs 实际观测）作为 `φ_t` 的预测创新分量。

**三档使用（逐档可开）**：
1. **PFP-Log（V1 必开）**：只记录 `φ_t` 与 blocked 统计，不改变动作；用于 E19 标定/可视化/健康度。
2. **PFP-Gate（V2 候选）**：用 `φ_t` 做门控：高残差+blocked → 降速/增大夹持/暂停推进；低残差 → 正常执行。门控参数由离线分位数确定，保守。
3. **PFP-Recover（V2 候选）**：与 C21 联动：持续 blocked/高残差 → 触发重定位/重抓/回退重做（限 2 次）；与 C19 安全层共享接触信号。

**离线标定（E19）**：
- 32k demos（32 任务）计算 `φ_t` 分布；按任务/阶段分层；用 score_steps 阶段标签和 blocked 事件做弱标签；HangCup/PlugCharger file-000 先做 pilot。
- 证据（本轮）：HangCup blocked 3.6% 闭合帧、719/719 eps；PlugCharger 左 38.2%/70 eps、右 14.8%/8 eps；PlugCharger 右 EE late20 26.1–27.4mm vs early20 12.8–13.6mm；ep21 持续 ~114mm 与 blocked 重合；raw residual 最大出现在开爪快速运动（ep221 187.9mm/cmd=state=4.5）→ 验证 motion-conditioned 必要。
- 生成 `φ_t` 的 per-task 阈值表（分位数）和小型力代理 head（可选，CPU/GPU 轻量），不上传额外接口字段。

**为什么不是「另一个力传感器」**：PFP 不测真实牛顿，只测「跟踪误差/阻塞」——但它与接触/插入/抓取失败高度相关，且是唯一能在 UniBot 力盲 API 上部署的信号；C22 v2 的成功优先使「接触失败检测」比「精确力数值」更重要。若需力控，API 也无力控指令，PFP 只做门控/恢复/降速，不做力闭环。

**资源**：离线 CPU（32k 轨迹统计 <30min；head 可选 1 GPU 小模型）；部署 CPU 每步 <1ms；零硬件；无新 API 字段。

**风险与回退**：
- 运动混淆：必须 motion-conditioned；否则 raw residual 会在快速自由运动误报。回退只用 blocked。
- blocked 误报：空抓/物体滑动/夹爪到限位；用状态变化率和任务阶段过滤；标定阈值。
- 负载/摩擦差异：不同物体残差尺度不同；per-task 分位数/归一化；留出任务验证。
- 若 E19 证明 blocked 与失败无相关 → 关闭 PFP-Gate/Recover，只保留日志（不影响 V0/V1）。

### 3.2 C22 v2 · DP2：成功优先 + EpsS 辅助 + PRS

**目标函数修正（相对 v7）**：
- 主目标：`P(success)`（full-task，全部 score_steps 达成）。
- 辅助：`EpsS = Σ_s w_s·p_s`（部分得分），λ 小（tie-break/稠密信号）。
- 训练 loss：`L = L_BC + λ_succ·L_success + λ_step·L_step`；λ_step 仅用于早期/稀疏阶段，且不压过 success。
- 验证报告：success、EpsS、per-step 完成率；task×condition 矩阵；bootstrap CI。
- 战略规则：末步有效价值 `V_final = w_final + 100·ΔP(success)`；以 plug_charger 30/30/40 为例，末步名义 40 但 gate 100 成功，故末步失败=0 success；资源优先保前序 60 分（稳定抓取）再攻末步 40+gate。不要为了步骤分牺牲成功（例如「抓稳但不插入」得 60 分却 0 success）。

**PRS（继承）**：4 类扰动（T1 抓前位移、T2 执行中位移、T3 完成后撤销、T4 手握部件）参数化；E13/E15/E16 回归；PFP blocked 可作为人因接触信号（C19/C21）。

**E17**：32 slug 已得；批拉 32 张 info.json，产出完整 score_steps 表；缺失字段的卡列入邮件 A25。

### 3.3 C23 v2 · MMS：选材决策矩阵（竞品更新）

- 硬约束：显存×N；延迟平稳（§6）；A6；双臂 14 关节+夹爪+pivot 输出；T_a 固定。
- 候选：M-A 自训小动作专家（0.3–1B，1–2GB，默认）；M-B UnifoLM-WLA-1.0-Base 6B+LoRA（~12–14GB；官方同平台）；M-C ER-Flow 模块化；M-D 外部 3–6B 开源（MolmoAct2/WALL-OSS/π0.5/LingBot 2.0，需 A6）；**M-E 14B WAM（DreamZero）→ 修剪/P2**。
- 决策树：A6 未决→M-A+官方数据处理规范；A6 允许→M-B/M-C/M-D 过 E5 延迟/显存/许可门后 IQM 择优；N≥4 且显存不够→共享后端（必须过并发抖动测试）或降级 M-A/M-D-small。
- 结论：3–6B Apache-2.0 开源是可行前沿；14B 26GB 权重 ×N 与 CC BY-NC 双重不利；外部模型必须适配双臂/夹爪/输出结构，默认 P2。

### 3.4 C24 v2 · DRI：确定性推理与方差管理

- L0 防御 / L1 确定性（种子、temperature=0、确定性 ODE、eval、禁触发分支）/ L2 平稳（逐请求 batch、固定路径、下采样）/ L3 统计（SLO mean≤120ms、P99≤300ms、CV≤0.25；动作健康度 + PFP blocked 统计；IQM/bootstrap 选型）。
- 方差算术更新：n_g ≈ 5–15（真实 6–16s/ep；210min×N÷160 格÷15–30s）；p=0.25 时 std 0.19/0.14/0.11。仍建议内 IQM + CI，单轮 CI 内不推翻机制。
- 若共享后端：并发抖动是新增方差源，必须 E5 测；否则 N 副本（显存×N）。

### 3.5 C1 v7 / C13 v3（继承，微调）

- C1 v7：H=30；T_a∈{4,8}；历史帧；bandwidth 5.5MB/调用估；E5 实测。
- C13 v3：帧权 `∝ w_s/n_s`；success 主目标 + EpsS 辅；弱格按 ΔP(success)/成本 与 ΔEpsS/成本 排序；PFP blocked 帧可作为接触阶段采样加权候选（不改变标签，只加权）。

## 4. PV 栈与提交节奏（V0→V2）

- PV-A'（E0）：v7 基础 + PFP-Log 计算/日志（`r_t`、blocked、per-task 阈值表）、C22 v2 标签管线、部署形态；10k episodes 0 拒绝/0 串扰/0 NaN；同输入两次调用逐位一致。
- PV-B+（E12 门）：C18 潜/排序/残差（success+EpsS 刻度）；PFP 特征接入 C18/C14；不过则 C18 仅 M0。
- PV-C'（E6/E7/E10）：V0 = C0+C1 v7+C13 v3+C15+C17M0；V1 = +C18M0+C19+C22 v2+C24 L1/L2+C25a(Log)；V2 = +C20+C21+C25b(Gate/Recover)+C18M2/M1。
- T-1 20:00 网络测试固定项；curl 被挡用 webfetch/浏览器 UA。

## 5. GRACE v8 架构（增量）

```
[离线画像层 Task-Card Parser] → score_steps(32 slug) + human PRS + PFP 标定表(per-task)
        │
        ▼
obs ─> [C15 preflight/端口隔离] ─> [C17 M0 调度/SLO/换电重连]
  ├─> [C0 协议适配] ─> [共享主干 + C13 v3 加权训练 (success 主, EpsS 辅)]
  │      ├─ C18 BiSafe-WM（H=30 潜预测 / Δprogress / latent residual）
  │      ├─ C14 EPCH（阶段标签 ↔ score_steps / blocked 接触标签）
  │      └─ C1 动作头（H=30）+ C20 角色 token
  ├─> [PFP: r_t=s_t−f(a_{t-1},o_t), b_t=blocked] ─> [C19 HACS 门控/降速] ─┐
  ├─> [C3 v2 verifier: ΔP(success)+λΔEpsS, 固定K] ─┐                      ├─> [C15 防火墙] ─> chunk(前 T_a 步)+token
  └─> [C21 HIRD: 残差/blocked→重定位/重做] ─────────┴─> [C19/C25] ────────┘
  [C24 DRI: L1 确定性 / L2 平稳 / L3 IQM+健康度] 贯穿全链
```

回退链：`C25 Gate/Recover 关(保留 PFP-Log) → C21 关 → C20 关 → C18 M1/M2 关 → C19 只记录 → C24 L2/L1 关 → C22 success-only → V0 基线`。

## 6. 实验计划 v8（E0–E19；通过线为设计目标）

| ID | 内容 | 通过线/判据 | 依赖 |
|---|---|---|---|
| E0=PV-A' | 接口/结构/确定性/PFP-Log/部署形态 | 0 拒绝/0 串扰；逐位一致；PFP 日志完整 | 任何提交前 |
| E1 | 动作头 + H/T_a/分辨率/历史帧联合消融 | 多时域不劣；选定 T_a/分辨率 | A9 |
| E2 | C3 v2（ΔP(success)+λΔEpsS，固定 K） | 成功率排序提升且 P99 不增 | E12 |
| E3 | C4 残差 FPR/AUC | FPR<5%/AUC>0.8 | C18M2 |
| E4 | C6 检索 top-1 | <10ms 且优于基线 | 可选 |
| E5 | 服务压测 + 3.5h soak + 延迟分解（含历史帧/PFP） | P99≤300ms/CV≤0.25（目标）；0 串扰；共享后端并发测试 | N=3+ |
| E6=PV-C' | V0 首提交（debug→scored） | 零接口错；A1/A2/A4/A8/A18/A23/A24/A25/A26 有实测/答复 | T-1 |
| E7 | scored 单变量 A/B | 正收益且复现 | E6 |
| E8=C14 | 阶段标签（score_steps） | 边界 F1≥0.8/AUC≥0.85/ECE≤0.1 | A20 |
| E9=C16 | lean/survival 压力 | 不显著丢步骤分 | — |
| E10 | 矩阵复盘（task×condition×video） | 每格有结论；单轮噪声认知 | 每次 scored |
| E11=C17 | 多机 chaos/M0 监控 | 0 串扰/换电不丢任务 | A26 |
| E12 | C18 离线（未来潜/排序/残差/延迟） | acc≥0.8/反转AUC≥0.85/误报≤5%/M2<20ms | A20 |
| E13 | C19 安全（PRS 回放+真机 debug） | PRS 0 硬违规；步骤分不回归；非法动作 0 | A21 |
| E14 | C20 角色抽检+双臂 A/B | 一致≥0.85；双臂子集不劣 | A23 |
| E15 | T_a∈{4,8}×PRS 安全交互扫描 | 选无成功率回归且违规最低的 T_a | E1/E13 |
| E16 | C21 扰动重做（PRS 集） | 召回≥0.8/误报≤5%/重做后 EpsS 上升 | A19 |
| E17 | 32/32 任务卡全解析 + PRS + 成功优先审计 | 32/32 卡结构表；≥30 卡阶段标签一致≥0.9；PRS 12+ 脚本 | C8/C22 |
| E18 | 确定性/可靠性消融（随机 vs ODE；逐请求 vs 并发；480 vs 240） | 确定性 IQM 不降且延迟 CV 降≥30%；健康度绿 | E5 |
| **E19** | **PFP 离线标定+在线消融**：motion-conditioned residual/blocked/阈值；PFP-Log→Gate→Recover | 离线：blocked 与接触阶段 AUROC≥0.8（pilot 任务，设计目标）；在线：PFP-Gate 不降 success、接触失败恢复率↑；延迟增量 <2ms | E0/E17/C18 |

## 7. 资源与时间表 v8（6 周）

- 资源：1–4 GPU；E17 解析 CPU<1h；C18 pilot 1–2 GPU-days；E19 离线 CPU 数小时（head 1 GPU）；C23 实测半天；slot 以 API 为准。
- Week 1：邮件 A6/A18/A19/A21/A24/A25/A26；**E17 32 卡全解析**；C0/C15/PV-A' + C17M0；C24 L1；C25 PFP-Log 原型（在 file-000 上复现 residual/blocked 统计）；C18 数据对采样。
- Week 2：E17 完成（32 卡表 + PRS v1 + 成功优先审计）；C22 success-loss pilot；C18 pilot+E12；C23 v2 矩阵（A6 答复后定）；C25 motion-conditioned 预测器/阈值表。
- Week 3：V0 提交（unscored 校准）；C19 日志；C22 全量训练；C24 L1/L2；E19 离线标定完成。
- Week 4：E18；C19 逐级启用（PRS）；E15 扫描；C21 原型（A19）；C25 PFP-Gate pilot（E19）；E14。
- Week 5：C3 v2 接入；E16（PRS）；全量训练；E19 Gate/Recover 在线 A/B；E17 权重重分配。
- Week 6：冻结 V2 或回退 V1/V0；最终 scored；E10+E19 复盘；下轮只留正信号。

## 8. 风险登记 v8

| 风险 | 概率/影响 | 缓解 | 回退 |
|---|---|---|---|
| 占位榜单被误当真实数据 | 高/高（认知） | 本轮明确标注 synthetic；只信官网真实榜/邮件；不进决策 | 训练前复核 leaderboard overlay 是否移除 |
| C25 raw residual 运动混淆/误报 | 中高/中 | motion-conditioned；blocked 优先；分层阈值；E19 AUROC 门 | 只用 blocked 或关闭 Gate/Recover |
| blocked 语义混淆（空抓/限位/滑动） | 中/中 | 阶段过滤+状态变化率+per-task 校准；真机 debug 抽检 | 只记录不门控 |
| A25 真实公式可能非 success-first | 中/中 | JS 证据仅占位页；邮件确认；双指标报告 | 若真实公式含步骤分权重，λ 调大（C22 v2 已保留 EpsS） |
| A24 n_g 仍不确定 | 中/中 | 按 5–15 估；内 IQM/CI；E10 纪律 | 若 n 更少，方差更大，C24 更重要 |
| A6 外部权重不允许 | 中/高（选材） | 默认 M-A；官方规范数据处理；A6 允许才上 M-D | M-A/M-C |
| 14B WAM/大模型显存×N 放不下 | 中/中 | C23 v2 已修剪；共享后端并发测试 | 3–6B/M-A |
| C18/C19/C20 继承风险 | 同 v7 | 同 v7 | 同 v7 |
| **当前最大风险** | — | **C25 的力代理是相关信号而非真实力；若 E19 证明 motion-conditioned residual/blocked 与接触失败相关性不足，PFP 退化为日志；但 C22 成功优先目标与 C23 选材约束不依赖 PFP，仍成立。** | PFP 只保留 Log |

## 9. 待核实清单更新（A18–A28；A1–A17 继承）

| ID | 假设/问题 | 关键性 | 最便宜验证 | 若伪回退 |
|---|---|---|---|---|
| A18 | 头部双目标定可用深度 | C19 3D | 同 v7 | 2D 膨胀+限速 |
| A19 | episode 终止/重做窗口 | C21 | 邮件+debug | 仅中途重定位 |
| A20 | score_steps 阶段标签可靠度 | C22/C14 | 6 任务 pilot 一致性 | 线性时间标签+保守加权 |
| A21 | 安全违规判罚 | C19 | 邮件/debug | 安全为约束不牺牲分数 |
| A22 | C18/C19/PFP 延迟预算 | M1 | E5/E12/E19 | 关 M1/Gate |
| **A23（更新/解决）** | 夹爪方向 | C20/C15/PFP | 数据卡：**5.5 open → 0.0 close**（大=开）；Dex1 无 tactile | 已解决；如真机反向，按 dataset 方向一致原则重标 |
| **A24（更新）** | 每格 rollout 数、时长、超时 | 方差算术 | 邮件+真实 runs；真实时长 6–16s → 估计 5–15/格 | 按 n=5 保守 |
| **A25（更新）** | 综合排序公式/权重 | C22 目标 | 占位页 JS success 优先、step tie-break；真实公式邮件确认 | 双指标报告；EpsS 权重 λ 可调 |
| **A26（未决）** | 机器人数量 N、公布时机 | 部署/显存×N | 邮件/公告 | 按 N=3 最坏 |
| **A27（新）** | PFP 的 motion-conditioned residual 与接触失败相关性 | C25 | E19：blocked 事件+score_steps 接触阶段 AUROC；真机 debug 抽检 | 只保留 blocked 日志 |
| **A28（新）** | 官方真实榜单/运行记录何时解封 | 所有决策 | 官网/邮件；当前占位不进决策 | 继续用本地验证与官方邮件 |

## 10. 来源清单（检索日期 2026-12-20）

- 官网页面（webfetch html/text 实查）：`https://unibot.unitree.com/leaderboard.html`（JS 注释 “randomly-generated leaderboard … blurred … overlay”；排序 success 降序/step tie-break）；`https://unibot.unitree.com/challenges.html`（32 任务/32,000 eps/169h；TASKS 32 slug；参赛 6 步）；`https://unibot.unitree.com/leaderboard_data.json`（generated_from=gen_leaderboard.py；8 models/32 tasks；合成比值 1.3053–1.3707）。
- 任务卡（webfetch 实查）：`https://unibot.unitree.com/tasks_v2/plug_charger/info.json`、`unlock`、`plug_in_ethernet`、`paper_cup_stacking`（均 30/30/40）；本轮新增 `organize_test_cube`（T13 30/30/40）、`stack_bowls_three`（T27 30/30/40）、`sort_food_conveyor`（T24 50/50）、`pack_iphone`（T29 30/30/40）；上轮 `hang_the_cup` 等 10 卡。
- 提交仓库：`https://github.com/unitreerobotics/unibot_submission`（README v2：obs_delta_indices/image_resize/N 端口/§6 可信度）；官方底座 `https://github.com/unitreerobotics/unifolm-wla`；`docs/robot_action_state_processing_en.md`（fps30/chunk30/夹爪/EE/腿顺序）。
- 数据：`https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup`（数据卡：range 5.5–0.0 open→close；4 cameras；30fps；480×640；1.04k episodes/194,564 rows）；`G1_Dex1_PlugCharger`；HF datasets-server parquet file-000 下载（/tmp/opencode/hangcup.parquet、plug.parquet）。
- Dex1-1 规格：`https://www.unitree.com/Dex1-1/`；`https://support.unitree.com/home/en/dex1-1_gripper`（5–120N、力矩/角度/速度/温度反馈与控制、无触觉）。
- 竞品：`https://www.ay-robots.com/arena`（MolmoAct2 5.5B/10GB/16GB/180ms/Apache-2.0；WALL-OSS-0.5 4B/7.5GB/12GB/Apache-2.0；LingBot-VLA 2.0 6B/11GB/16GB/130ms/Apache-2.0；π0.5 3.6B/8GB/Apache-2.0 code+Gemma；GR00T N1.5 2.7B/5.1GB/8GB/OneWay NC；DreamZero 14B/26GB/40GB/150ms/CC BY-NC；UnifoLM-VLA-0 未公布/CC BY-NC-SA）。
- 力觉文献（arXiv 摘要实查）：ForceVLA2 `https://arxiv.org/abs/2603.15169`（CVPR 2026；+48.0% vs π0/+35.0% vs π0.5）；FD-VLA `https://arxiv.org/abs/2602.02142`（ICRA 2026；无传感器力蒸馏但训练需力信号）；TaF-VLA `https://arxiv.org/abs/2601.20321`（触觉+6轴F/T）；FR-VLA `https://arxiv.org/abs/2610.25981`（CoRL 2026；tokenized force pathway）；其他待深读：FAVLA 2602.23648、CRAFT 2602.12532、TORL-VLA 2606.09337、LIFT 2607.14236、TAO-Force 2609.18497。
- 继承：rliable `https://arxiv.org/abs/2108.13264`；LIBERO `https://arxiv.org/abs/2306.03310`；SafeVLA-Bench/TwinVLA/CUBic/Co-VLA/VeriVLA/TapSampling/GigaWorld/H1 等沿用 v6/v7 2026-12-20 快照。
- 访问限制/不可核实：curl 官网/tasks_v2 返回 567 EdgeOne；飞书规则文档不可读；schedule.html 404；`open_pill_bottle` 522；`stack_bowls` 404（正确 slug 为 `stack_bowls_three`）；Ed-gjd/unibot-challenge repo/raw 404。

## 11. 下轮迭代计划

1. **E17 完成 32/32 卡解析**：按 32 slug 批拉 info.json（webfetch/浏览器 UA），建立 score_steps 全表 + 真实 success 公式确认（A25 邮件）。占位榜单不再作为任何证据。
2. **E19 PFP 离线标定**：32 任务全量统计 motion-conditioned residual；blocked 规则（cmd<1/state>0.5 或 per-task 阈值）；按 score_steps 阶段标注接触段，计算 blocked/residual 对接触/插入的 AUROC；产出 per-task 阈值表。
3. **C22 v2 训练目标落地**：success 主 + EpsS 辅；末步 gate 分析；PRS 保留。
4. **C23 v2 选材**：A6/A26 答复后更新矩阵；默认 M-A；3–6B Apache-2.0 作为 A6 允许候选；14B 只作对照。
5. **C24 v2**：按 n_g≈5–15 更新验证协议；PFP blocked 进健康度；确定性档 + SLO。
6. **下轮灵感词**由用户给出；保持「深化优先于新增」，每个正信号单变量晋级。

## 12. 一句话押注 + 当前最大风险

**押注：C25 PFP——把「动作-状态残差 + 夹爪阻塞」变成 UniBot 力盲 API 上的无传感器力/接触通道：motion-conditioned residual innovation（部署一次减法/轻量预测）+ blocked 二值信号，零接口成本、离线可从 32k demos 标定，作为 force token/门控/C19-C21 恢复触发；再由 C22 v2 以成功率为主目标、末步 gate 为杠杆把接触能力兑换成 success，C23 v2 用 3–6B 开源/部署约束保证可落地。**

**当前最大风险：PFP 的残差/阻塞只是接触与失败的相关代理，不是真实力；raw residual 已被证明被快速自由运动混淆，必须靠 motion-conditioning 与 blocked 校准。若 E19 证明相关性不足，PFP 退化为日志——但 C22 v2 的成功优先与 C23 v2 的部署约束独立成立；全部机制按内 IQM/CI 单变量晋级，单轮高噪声结果不推翻机制。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 想法区 · R7 · 灵感词：**力觉传感 / 场景落地 / 竞品分析**（2026-12-20）

> 口径：用户侧第 2 轮，内部 R7（与 R6/v7 区分）；继承 C0–C24、MiX-32 v2、PV 栈、A1–A26、接口/部署纪律与 32 任务事实。本轮把三个直觉词压到 UniBot 的「力盲接口、成功优先排名、部署约束」上：新增 **C25 PFP**，修正 **C22 v2/C23 v2/C24 v2**，更新 **A23/A25/A24**；完整设计、实证与实验见产物区 v8。外部事实均为 2026-12-20 检索。

## 1. 三个灵感词各自的机制映射

**力觉传感 → 给无力觉 API 造一条免费力通道（C25 PFP）。** 挑战 API/数据 schema 只有标量夹爪开合（Dex1 range 5.5 open → 0.0 close；[数据卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)，2026-12-20 实查），没有力/力矩/触觉；Dex1-1 电机内部有力矩反馈/控制但不暴露（[官方规格](https://www.unitree.com/Dex1-1/)、[文档](https://support.unitree.com/home/en/dex1-1_gripper)），且硬件无触觉。**即使加装力传感器，挑战 API 的观测 schema 不含 force 字段，策略也收不到**——这是本轮最重要的接口约束。可用的只有同步的 `action.*` 与 `observation.state.*`（30fps、4 相机 480×640）：HangCup file-000 719 eps/130,565 帧（6.05s/ep；全量 1,043 eps/194,564 帧）右夹爪 blocked（cmd<1 且 state>0.5）1,891 帧=闭合帧 3.6%，719/719 eps 出现；PlugCharger file-000 269 eps/130,958 帧（16.23s/ep）左 blocked 38.2%/70 eps、右 14.8%/8 eps；PlugCharger 右臂/右 EE 的 late20 residual 是 early20 的 1.68×/2.01×（same-frame）或 1.86×/2.03×（next-frame），ep21 f438–447 持续 ~112–114mm 与 cmd 1.101/state 1.452 重合。**关键校正**：raw residual 被速度混淆——next-frame 最大 187.9mm 出现在开爪 cmd=state=4.5 的快速运动帧（ep221 f347），blocked 帧因低速 raw 残差反而小（HangCup blocked EE 14.4mm vs closed-notblocked 19.0mm）→ PFP 必须是 **motion-conditioned residual innovation + blocked**，不是 raw residual。与力觉 VLA 文献对比：ForceVLA2（CVPR 2026，+48.0% vs π0/+35.0% vs π0.5，需力信号）、TaF-VLA（需触觉/6轴F/T）、FR-VLA（CoRL 2026，外置 tokenized force pathway）都要硬件；FD-VLA（ICRA 2026）能无传感器推理但训练仍需真实力标签；**PFP 训练/推理都只用本体残差+阻塞，零接口、零硬件**。

**场景落地 → 把「成功优先」落到排名与末步接触（C22 v2）。** 占位页榜单 JS 明确先按 `avg_success_rate` 降序、再按 `avg_step_score` 降序 tie-break（[leaderboard.html](https://unibot.unitree.com/leaderboard.html)，2026-12-20 实查；真实公式待 A25 邮件确认）→ 排名机制应以成功率为先、步骤分次级。任务卡评分结构（已实查 14/32；本轮新增 organize_test_cube/stack_bowls_three 30/30/40、sort_food_conveyor 50/50、pack_iphone 30/30/40）：3 步任务末步接触密集操作占 40%，且 gate 全部成功。所以末步有效价值 = 40 + 100·1[success]，远高于名义 40。v7 的 EpsS 主目标会把资源错配到易得的前序 60 分（「抓稳但不插入」=60 分但 0 success）；v8 改为 **主目标 P(success)、EpsS 仅作辅助稠密信号**，资源先保前序稳定抓取、再攻末步接触；这也与部署一致：半成品不算成功。PRS 扰动回放继续作为人因轴回归集（C19/C21/E13/E15/E16）。

**竞品分析 → 用「显存×N + 许可 + 延迟」筛出 3–6B 开源前沿（C23 v2）。** 榜单 8 模型族是占位数据（用户 names 也是展示名，仅作名字参考）；公开规格（[AY-Robots Arena](https://www.ay-robots.com/arena)，2026-12-20 实查）：MolmoAct2 5.5B/10GB/16GB卡/180ms/Apache-2.0；WALL-OSS-0.5 4B/7.5GB/12GB/Apache-2.0；LingBot-VLA 2.0 6B/11GB/16GB/130ms/Apache-2.0；π0.5 3.6B/8GB/Apache-2.0 code+Gemma；GR00T N1.5 2.7B/5.1GB/8GB/NVIDIA OneWay NC；DreamZero 14B/26GB/40GB/150ms/CC BY-NC；UnifoLM-VLA-0 未公布/CC BY-NC-SA。N=3 时 DreamZero 权重 78GB 放不下单卡 40–48GB，且非商用；4–6B 开源可行。结论：默认 M-A 自训小动作专家；A6 允许时 3–6B Apache-2.0（MolmoAct2/WALL-OSS/π0.5/LingBot 2.0）优先；14B WAM 修剪为对照；UnifoLM 6B 作为官方同平台候选但许可/延迟待 A6。**「竞品分析」的落点不是追最大，而是找能塞进 N 份、许可清楚、延迟可测的接触能力载体。**

## 2. 本轮事实更新（细节与链接见产物区 §1）

1. **榜单是合成占位**：leaderboard.html 仍「Coming Soon」，页面 JS 注释称 “The real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the overlay”，leaderboard_data.json 的 `generated_from=gen_leaderboard.py`；每模型 step_score/success_rate 为常数比 1.3053–1.3707（逐任务 std≤0.0002），跨模型任务成功率相关均值 0.10（−0.21–+0.35）。用户提到的「榜首 29.7%」是 MolmoAct2 占位值，不作为决策证据。
2. **32 slug 全解析（E17 的 slug 部分解决）**：challenges.html 的 TASKS 数组给出 32 个真实 slug；`organize_test_cube`=Arrange Test Tubes、`stack_bowls_three`=Stack Bowls、`sort_food_conveyor`、`pack_iphone`、`pencil_case`、`syring_water`；上轮 404 因用了 `stack_bowls` 等错误 slug。任务卡已实查 14/32（本轮 4 + 上轮 10），E17 的卡解析仍剩 18 张。
3. **排序修正**：占位页 JS 先 success 降序、再 step 降序 tie-break → C22 v2 成功优先；A25 更新（真实公式仍待邮件确认）。
4. **夹爪方向解决**：数据卡明确 Dex1 gripper **5.5 → 0.0 (open → close)**；Dex1-1 无 tactile；A23 从先验变已证（仍以真机方向一致为准）。
5. **数据集规模/时长**：HangCup 全量 1,043 eps/194,564 帧；file-000 719 eps/130,565 帧（6.05s/ep）；PlugCharger file-000 269 eps/130,958 帧（16.23s/ep）；挑战 32k/169h → 平均 19s/ep。占位 board 的 44s 平均是合成值。
6. **方差算术更新**：210min×N÷160 格÷15–30s ≈ **5–15 rollouts/格**（上轮 2–5 偏悲观）；p=0.25 时 n=5/10/15 的格级 std ≈ 0.19/0.14/0.11；仍建议内 IQM/CI，但 C24 的「最坏 n=2」改为「按 A24 实测」。
7. **力觉文献定位**：ForceVLA2（CVPR 2026，需力信号，+48.0% vs π0/+35.0% vs π0.5）、FD-VLA（ICRA 2026，推理无力传感器但训练需力标签）、TaF-VLA（触觉/6轴F/T）、FR-VLA（CoRL 2026，tokenized force pathway）；PFP 的差异是训练/推理均零力标签、零硬件。

## 3. 三者如何收敛（以及「力觉传感」在本环境中的可执行含义）

- **力觉传感不是加传感器，而是把 API 里已有的 action/state 关系变成可部署的接触代理**（C25 PFP）：`r_t = s_t − f(a_{t-1}, o_t)`（motion-conditioned innovation，或按速度分层的 `a_{t-1}−s_t`）+ `b_t = 1[cmd_close 且 state_open]` + C18 latent residual。零接口、零硬件；部署一次减法级计算，离线可从 32k demos 标定。
- **场景落地把接触代理的价值定位在末步**：3 步任务末步 40% + 成功 gate；排名成功优先。C22 v2 将目标改为 `P(success)+λEpsS`，把 C25/PFP 的接触检测用在「末步 gate、失败早停/重试、C19 降速、C21 重做」上，而不是追求前序步骤分。
- **竞品分析把选材拉回可部署范围**：3–6B Apache-2.0（MolmoAct2/WALL-OSS-0.5/π0.5/LingBot 2.0）或官方 6B UnifoLM + 小动作专家；14B DreamZero 因 26GB×N、CC BY-NC 降为对照；外部权重须待 A6。
- **共同约束**：观测只允许 `observation.*`（含 `observation.state`）与内置图像；PFP 不新增 API 字段，不传意识/状态文本；推理延迟 P99≤300ms；N 端口随机顺序、不硬编码；外部依赖仅 A6 允许后 P2；每轮单变量晋级。

## 4. 新增 / 深化 / 修剪

- **新增 P0：C25 PFP**（三档：PFP-Log → PFP-Gate → PFP-Recover；E19 离线标定 + 在线消融；A27 新假设；修 A23 夹爪方向）。这是本轮主押注。
- **深化 P0：C22 v2**（成功优先 + EpsS 辅助 + 末步 gate 分析；A25 更新；E17 32 slug 解析继续同类解析）；**C23 v2**（竞品矩阵：3–6B 开源前沿、14B 对照、自动选材下限 M-A、A6/A26 未决）；**C24 v2**（方差算术 5–15/格、blocked 进健康度、share-backend 并发测试）；**C13 v3**（success 主、EpsS 辅的帧权 ×PFP blocked 阶段加权候选）。
- **微调**：C1 v7（H=30、T_a∈{4,8}、历史帧、延迟）；C14/C18/C19/C20/C21 纳入 PFP 特征/健康度；PV-C' 的 V1 必开 PFP-Log、V2 才开 Gate/Recover。
- **修剪/降级**：按占位榜单数值选架构/调参、14B WAM 主线、把 EpsS 作为主排序目标、从零训练 6B+、触发式可变延迟 verifier；保持 C11 空号、C0 协议优先、V0 先 debug 后 scored。
- **优先级**：P0 = C0/C1 v7/C2/C3 v2/C13 v3/C14/C15/C17(M0)/C18(M0+M2)/C19/C20/C22 v2/C24/C25/PV 栈；P1 = C4/C5/C6/C7/C8/C16/C21/C23 v2；P2 = C9/C10/C12。

## 5. 一句话押注 + 当前最大风险

**押注：C25 PFP——把「动作-状态残差 + 夹爪阻塞」变成 UniBot 力盲 API 上的无传感器力通道（motion-conditioned innovation + blocked + C18 latent residual），再用 C22 v2 的成功优先目标把它兑换成末步 gate 的成功率。**

**最大风险：PFP 是接触/失败的相关代理而非真实力，raw residual 已实证被快速运动混淆（ep221 f347 187.9mm/cmd=state=4.5；blocked 帧因低速 raw 残差反而更小）——必须 motion-conditioned、分层阈值、blocked 优先。若 E19 证明相关性不足，PFP 退化为日志；但 C22 v2 与 C23 v2 独立成立，全部机制按内 IQM/CI 单变量晋级。**
<!-- IDEA:END -->
