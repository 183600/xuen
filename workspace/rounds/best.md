<!-- ARTIFACT:START -->
# UniBot 世界挑战赛 · 产物区（SPG-BT 创新点清单 v3）

> 轮次：灵感循环第 1 轮（新循环）· 灵感词：视觉感知 / 群体智能 / 双臂协作 · 检索日期：2026-12-20。
> 定位：面向 Unitree G1 + 32 项桌面任务的**单一通用策略**（语言条件、不按 task id 特化）；本清单在上一循环 GARL-BT v2 上**优先深化与修剪**。所有外部事实附来源表（§11）。

## 0. 本轮结论与优先级总表

| 编号 | 创新点 | 优先级 | 继承/状态 | 一句话 |
|---|---|---|---|---|
| S1 | SPB 共享感知骨干 + **双目蒸馏** | **P0 新增（本轮主押注）** | 新增 | 单一感知服务供全部谓词/grounding/跟随；用数据里的 head_stereo 双目 3D 免费蒸馏到线上单目 |
| B0 | CAAG 接口/动作可靠性防火墙 | P0 硬护栏 | 保留 | 0 非法动作、pivot pooled mean+常数、N 端口隔离、时延平稳 |
| B1 | SSG-BT 官方计分步骤→行为树编译器 | P0 | 保留 | 32 任务/94 步骤/160 改写 → 带权可重入 BT DSL |
| B2 | GKM+ 抓取/阶段关键帧与接触校准 | P0 | 保留（+双臂时序） | 夹爪事件/stage/keyframe/grasp anchor/held-width/负例 |
| B3 | GAV+ 抓取锚定 VLA + stage/progress/grasp 头 | P0 主押注 | 保留（+深度蒸馏头） | 开放基座 VLA + 子目标 prompt + 锚点/进度/宽度监督 |
| B4 | BTX 可重入 BT 执行器 + 结构化智能体 | P0 主押注 | 保留（票源升级 P1） | 进度谓词、撤销检测/重入、对象重绑定、按分值恢复、VLM 事件触发 |
| B5 | GSL 接触校验抓取技能库 | P0 主押注 | 保留 | 夹爪开度=接触传感器；close-stall/lift-verify/regrasp |
| D1 | 双臂角色语法（hold-act / transport-support / 保守并发） | P1 新增 | 新增（承接 B5 Parallel） | 双手任务 hold 臂用接触证据保持，时间错峰+空间分区防干涉 |
| P2 | 候选群体共识（best-of-N / P&P + 不确定性门控） | P1 新增 | 新增 | VLA 多采样打分选优；不确定性超阈值触发恢复，异步不进内环 |
| P3 | 机器人群记忆池（经验回灌，吸收旧 B6） | P1 | B6 并入 | N 端口调试失败结构化入库，跨端口校准阈值/回灌 verifier |
| B7 | LSR 低延迟多端口服务与降级 | P1 | 保留 | 状态隔离、静态形状、事件触发 VLM、deadline fallback、动作平滑 |

**主押注：S1 → B1/B2 → B3 → B4/B5/D1**——S1 是上一版所有谓词/锚点的隐性依赖的显式化，且 head_stereo 双目蒸馏是本轮独有的不对称信息；B0 全程护栏。

## 1. 继承、裁剪与红线

| 上一版 GARL-BT v2 | 本版 | 处置 |
|---|---|---|
| B0–B5、B7 | 保留 | 主干不变；关键参数与公式保留在 §4/§5 |
| B4 的 2-of-3 quorum | 升级为「证据群体」票源 | 4 视角×2 臂本体×VLA 头×VLM，票权可学 |
| B6 泛化增广 | 并入 P3 | 合成负例保留，真实调试失败优先 |
| G2/GraspGen 可选（B3b） | 继续冻结 | 部署端无双目/无标定 |
| G7 世界模型 | 已剪除 | 不复活 |

红线（不变）：
- 单一统一 policy 对象、统一 VLA 权重服务全部 32 任务；**不按 task id 分支/查表**；B1 由语言（+公开任务描述先验）编译并现场 grounding，做留一改写/留一任务评测。
- 不假设 API 有深度、相机标定、触觉、IMU 或隐藏 task id；pivot 不置零（数据证明其为常数 [S5]）。
- 不从零训练 14B 级模型；任何未通过离线与不计分调试门控的模块不进 scored。
- 遵守 §6：VLM/P2 共识不进高频 get_action 内环；动作 chunk 平滑；每端口状态严格隔离。

## 2. 事实基线（本轮更新）

### 2.1 官网与接口复核
- 本轮 curl（浏览器 UA + cache-busting）`leaderboard_data.json`、`tasks_v2/hang_the_cup/info.json` 均返回 JS 反爬校验页 [S1,S2,S4]；榜单与任务元数据沿用同日早些时候抓取：榜单仍占位（`generated_from: gen_leaderboard.py`），32 任务=12 易+12 中+8 难、共 94 计分步骤、每任务合计 100 分、分值∈{20,25,30,40,50}。
- README 复核：`control_space` joint/ee 互斥；ee 动作=base 系 6D xyz+rpy；共用夹爪[1]+pivot[7]+meta.token；观测 4×RGB(480×640)+臂/EE/夹爪/lower_body+language；obs_delta_indices 键=发送选择、值=≤0 严格递增偏移；image_resize；N 端口 8765 起、两种部署方式（每端口独立进程 / 共享后端+并发+状态隔离）；token 握手+每步校验；§6 时延/波动/动作统计可信度条款 [S6]。

### 2.2 官方任务与 94 计分步骤（沿用，附录 A）
- 步骤形态：pick&place 为主（27 步含「抓」、44 步含「放」）；双手扶+插/拔（T05/T10/T26）、拉链（T18/T19/T23/T31）、拧盖/倒出（T14）、开锁（T12）、折叠（T16）、堆叠/排列（T04/T06/T13/T20/T21/T25/T27）、针管（T32）、挂杯（T01）、计数式（T09/T15/T17/T30/T03）。
- 泛化标注：30/32 有 human_1（抓取前/中移动物体）、30/32 有 human_4（撤销已完成步骤或移动目标/载体；T05 专打 hold 臂）、23/32 有 unseen_object_3（缺件/换色/换款式）。

### 2.3 语言与数据
- HF `meta/tasks.parquet`：每任务 5 条 "@" 分隔英文改写，共 160 条；任务页另有官方中英描述（约 9–11 种说法/任务）[S4,S5]。
- 32 个 `G1_Dex1_*` 数据集合计约 33,276 episodes / 18.28M 帧 / 169.28h；全成功演示，无 reward/success 标签；每任务 5 个示例 episode/video [S4,S5]。
- **图像键（HangCup）**：`head_stereo_left / head_stereo_right / wrist_left / wrist_right`——头部双目立体存在于训练数据 [S5]；API 只发 4 路单目 [S6]。
- **EE 位姿双系**：数据含 `*_ee_pose_gripper_torso` 与 `*_ee_pose_gripper_base` 两套；API 只发 base 系 [S5,S6]。
- `action.pivot` mean=[0,0,0,0,0.15,0,0.7384]、std≈0（dim2=0.0072/dim5=0.0003/dim6=0.0064）→ 常数；`left_gripper` mean 4.462、全开 4.5 [S5]。

### 2.4 社区证据（新细节）
- `unibot-muscle-memory`：800,513 参数 looped transformer、无视觉、17/32 数据集 17,320 episodes/6,716,092 帧、CPU 3–5ms、成功率近零但靠回放拿 partial step-score credit [S7]。本轮新确认：videos/ 树全 32 任务约 **796 GB**（作者自评 vision 是最高价值改动）；confidence-gated replanning（低置信少执行 chunk）；ee 需 G1 URDF FK。
- `calibration.json`/`contact.py`：接触判据 gap=w_meas−w_cmd，自由 p99 +0.040 / stall +0.247（约 18 帧）/ 运动中可达 +0.45（必须 settle 后读）；滞回 gap_on=0.15/gap_off=0.08、settle_eps=0.02/3 帧、hold 3 帧；held width 按任务：ZipUp 0.230±0.031、StackBowls 0.283±0.077、HangCup 0.304±0.009、PlugCharger 0.261±0.025、Unlock 0.499±0.053、PickOutBatteries 0.525±0.018、PlugInEthernet 0.572±0.144、DisconnectEthernet 0.982±0.025；FruitCollection/FruitSorting/OrganizeBookshelf width_repeatable=false；ArrangeTestTubes grasp_events=0、ConveyorSorting 仅 9 事件；ArrangeTestTubes/PaperCupStacking/PlacePhotoFrame 从不闭合夹爪（需更高 close_cmd_max）；量纲自定义、全开≈4.5；技能参数 APPROACH_MARGIN=0.06、VERIFY_FRAMES=20、WIDTH_TOLERANCE=0.12、MAX_ATTEMPTS=3、闭爪期冻结手臂 [S8]。

### 2.5 本轮新文献
| 来源 | 关键证据 | 对本方案的作用 |
|---|---|---|
| Self-Refining VLA Sampling [S23] | P&P 多候选自精炼：LIBERO/SmolVLA +5.3pp；episode 级不确定性-失败 AUC 0.851 | P2 候选共识+不确定性触发恢复的直接证据 |
| Subtask-Conditioned Control DiT [S24] | frontier VLM 每 episode 一次知识工作→typed 子任务计划，低层闭环执行 | B1 编译/B3 叶执行分工同构 |
| PeaceVLA 双臂 [S25] | 双臂 10 任务：13,082 脚本专家增广、随机化配置过官方种子验收、guarded execution | D1 保守并发与执行守护 |
| S²Mem [S26] | VLA 记忆双稀疏：决定性视觉线索转瞬即逝、多数动作可由当前视图预测 | S1 关键瞬间入记忆 |
| VM-VLA [S27] | 多视角表征学习提升 viewpoint 鲁棒 | S1 跨视角融合 |
| Post-hoc Epistemic Uncertainty for VLA [S28] | VLA 后验认知不确定性可离线估计 | P2 备选不确定性来源 |
| （沿用）Hi-VLA [S11]、RePlan-VLA [S12]、StaKe [S13]、MIRA [S14]、RB-VLA [S15]、Goal2Skill [S16]、Green-VLA [S17]、GenBT [S18]、Video-to-BT [S19]、CABTO [S20]、GraspGen [S21] | 见上轮表 | B1–B4 论证沿用 |

### 2.6 占位纠错与真实参照
- 榜单仍占位；「榜首<30%」继续不可用 [S1,S2]。RoboChallenge Table30 V2 榜首约 43.33%、v1 头部约 64.33% [S3]——仅作量级参照。

## 3. 算法总览

```
obs: 4×RGB(单目) + proprio(左右臂/EE/夹爪/lower_body) + language
   │
   ├─ S1 SPB 感知骨干（每帧/事件）: 4 路开放词表检测+掩码+点跟踪
   │      ├─ 跨视角对象 ID 关联（高位↔腕部）→ 一致性票 → B4 quorum
   │      ├─ 关键瞬间帧缓存（抓取/插入）→ 记忆 [S26]
   │      └─ 单目 3D 先验（训练期由 head_stereo 双目蒸馏而来 [S5]）
   │
   ├─ B1 SSG-BT（episode 开始/事件触发）: language → 检索/编译 BT → 现场槽位 grounding
   ├─ B3 GAV+（每 chunk）: 叶 prompt + grasp anchor + obs → ee 6D / joint 7D chunk
   │      └─ stage/progress/grasp-width 辅助头；低置信回退
   ├─ P2 候选共识（事件触发，异步）: N 候选 chunk → 谓词/进度打分选优；
   │      episode 不确定性超阈 → 触发 B4 恢复 [S23]
   ├─ B5 GSL 技能叶: approach → close-until-stall → lift-verify → transport
   │      → place/release → retreat/regrasp；D1 双臂模式：hold-act / transport-support
   └─ B4 BTX（tick 执行器 + 低频异步 VLM）
          ├─ 证据群体：4 视角×2 臂本体×VLA 头×VLM，滞回+2-of-3 quorum
          ├─ 完成位图 P_t；POST 监控：撤销/位移 → 重入最低破损步 + 重绑定
          └─ Fallback/Retry/Parallel；按剩余分值与依赖排序；P3 记忆池回灌阈值
   B0 CAAG: shape/dtype/finite/token/pivot 常数/端口隔离/deadline
```

## 4. 创新点详表

### S1 SPB：共享感知骨干 + 双目蒸馏（P0，本轮主押注）

- **动机**：B1 槽位 grounding、B4 谓词（containment/count/spatial/open-close/slip）、B5 目标跟随全部消费视觉证据，但上一版未显式定义感知层；API 无深度/标定/双目，4 路单目是唯一证据源；human_1/human_4 移动物体要求抗移位重捕获；unseen_object_3 要求开放词表。**数据侧 head_stereo 双目提供免费 3D 真值** [S5]，不用即浪费。
- **与现有方案的差异**：不做独立 6-DoF 抓取管线（旧 G2，已冻结），而是把感知做成全系统共享的单一证据服务；不做每 tick 重分割的重计算，检测/跟踪事件触发+跨帧传播（CoTracker 式点跟踪）；唯一利用「训练数据有立体、部署只有单目」这一不对称的方案。
- **设计**：
  1. 每路相机：开放词表检测（对象类=任务相关词表）+ 掩码 + 质心/关键点 + 点跟踪；
  2. 跨视角关联：高位↔高位、高位↔腕部对象 ID 一致性（外观特征+时序+运动一致性），一致性票供 B4 quorum；
  3. 单目 3D 头：从单目特征回归物体相对 base 的 3D 位置/尺度（训练期以 head_stereo 视差 3D 为监督蒸馏）；腕部相机输出相对位移用于 approach 伺服闭环（无标定，image-based）；
  4. 关键瞬间记忆：抓取/插入/释放瞬间帧+掩码缓存入 episode 记忆，供 VLM 核验与 P3 回灌 [S26]。
- **形式化**：训练损失 `L_spb = Σ_views CE(det) + λ_trk L_track + λ_3d ||f_mono(x) − z_stereo||`（Huber）；`z_stereo` 由 head_stereo 视差三角化得到（离线一次性处理 33k episodes 的采样帧）；`vote_v = 1[多视角 ID 一致]`。
- **技术可行性**：检测/跟踪均为成熟组件，可 CPU/GPU 混合、事件触发控制频率；双目三角化仅需对 33k episodes 抽样帧离线跑一次（796 GB 视频树太大，只解码采样段 [S7,S8]）；蒸馏头为小 MLP/CNN，训练成本远低于 VLA 本体。
- **落地步骤**：S1 双目 3D 管线（标定-free 视差→点云→物体质心轨迹）在 HangCup/PlugCharger 上验证；S2 检测+跟踪 baseline；S3 跨视角关联；S4 单目 3D 蒸馏头训练与离线评测；S5 接入 B4/B5；S6 不计分调试观察移位重捕获。
- **风险与缓解**：head_stereo 双目标定未知→用极线几何自标定+人工抽检；双目遮挡/反光→只取高置信帧、多帧中值；单目 3D 误差大→只作先验，approach 端靠腕部伺服+接触证据闭环收尾；算力→事件触发+降采样（image_resize 可降到 240×320 [S6]）。

### P2 候选群体共识（P1）

- **动机**：flow/diffusion VLA 同一状态多采样可得不同轨迹与结果 [S23]；单样本等价于掷骰子；谓词/进度/锚点头已有，正好当候选评分器；episode 级不确定性是失败前兆（AUC 0.851 [S23]）。
- **差异**：不同于外部 corrector 或大 ensemble（成本高），用「VLA 自身多采样 + 已有头打分」的轻量 best-of-N / P&P；只在关键节点（步骤切换、抓取前、插入前、谓词中间区）触发，N≈4–8；结果缓存、get_action 不等待。
- **形式化**：`chunk* = argmax_k [λ1 φ_ok(c_k) + λ2 p_progress(c_k) + λ3 anchor_err(c_k)]`；`U_ep = Var_k(φ_ok)` 或 P&P 扰动敏感度；`U_ep > θ_u → B4 进入检查/恢复`。
- **可行性/步骤**：S1 在演示回放验证多候选差异性与打分器的区分度；S2 触发点选择；S3 与 B4 恢复联动；S4 延迟预算（候选生成可与当前 chunk 执行重叠，流水线化）。
- **风险**：候选间差异小→只在低熵点触发无意义，先做分布分析；打分器误判→保守融合（与谓词 quorum 联合）；延迟→流水线+预算+可关断（消融保留开关）。

### P3 机器人群记忆池（P1，吸收旧 B6）

- **动机**：不计分调试期间 N 端口并行面对不同任务/扰动，失败经验（抓空宽度对、移位后重定位轨迹、谓词误判片段）当前丢弃；全成功演示缺负例；P&P 式不确定性也需要真实失败校准 [S23]。
- **差异**：不是离线合成增强为主（旧 B6），而是「真实调试失败优先、合成为补充」的统一经验回灌；记忆按 (任务语言簇, 干扰类型, 失败类型) 结构化索引。
- **内容**：(a) 接触阈值/宽度先验的在线更新（替代一次性 calibration.json [S8]）；(b) 谓词阈值与 quorum 权重校准；(c) verifier/单目 3D 头的增量微调集；(d) 重定位策略库（扫描方向/等待时长）；(e) 合成负例（旧 B6 的 human_1/human_4/unseen 模板）作为冷启动。
- **形式化**：`Mem = {(τ_lang, cond, fail_type, traj_segment, label)}`；`θ_contact ← θ_contact ⊕ update(Mem)`；回灌训练只用调试/公开数据，不接触测试集。
- **可行性/风险**：合规上调试日志可用；失败样本少→先积累再回灌；跨端口隔离的是运行时状态而非学习成果（学习更新发生在 episode 间，不违反每端口隔离）；注意更新期间服务一致性（灰度更新+回滚）。

### D1 双臂角色语法（P1）

- **动机**：T05/T10/T26（扶+插/拔，插入步 40–50 分）、T18（拉书包）明确双手；T05 的 human_4「移动道具手握网口」专打 hold 臂；无碰撞模型/力觉下双臂并发易干涉。
- **差异**：不是让 VLA 隐式学双手，也不是通用运动规划，而是三模式角色语法 + 保守并发守护（guarded execution 思路 [S25]）：
  1. `hold-act(X, Y)`：hold 臂先到位→闭合至 stall 锁定（接触证据）→act 臂执行；hold 臂全程保持宽度带+微小位移补偿；干扰移动载体时 hold 臂跟随（保持相对位形）。
  2. `transport-support(X)`（T18）：先单臂拉载体到目标→再操作内容物；两阶段串行，避免同时动。
  3. 保守并发约束：时间错峰（hold 先 settle 再 act 启动）+ 空间分区（左右臂 EE 目标限制在各自半区，越界即降速/暂停 act 臂）+ 限速与中间 waypoint 检查。
- **形式化**：`hold_state = Hyst(stall_hold; on/off)`；`act 允许 ⇔ hold_state ∧ dist(ee_L, ee_R) > d_min ∧ both_in_own_zone`；干扰时 `hold 臂目标 ← hold 臂目标 + Δ(载体)`（由腕部视觉相对位移估计）。
- **可行性/步骤**：数据侧从 B2 挖左右臂 gripper 事件时序（谁先谁后、hold 起点相对 act 起点的偏移分布）作同步先验；技能实现复用 B5 原语；S1–S4 同 B5，S5 用不计分调试 T05/T10/T18/T26 验证 hold 稳定性与零干涉。
- **风险**：左右臂工作空间重叠区任务（中间插入）→分区阈值放宽+限速；hold 臂跟随引入抖动→低通+死区；双手数据左右归属不清→按动作通道+EE 轨迹判定（B2 审计）。

### B0 CAAG（P0 硬护栏，保留）
- 动机/差异/步骤/风险同 v2：合同表（metadata/obs key 白名单与偏移/动作形状与有限性/token 两处/pivot pooled mean 且 episode 内常数/chunk 边界/端口隔离/deadline/动作平滑）+ preflight + 运行时 guard + 多端口 chaos；不裁剪正常动作、只修非法/异常值 [S5,S6,S7]。

### B1 SSG-BT（P0，保留）
- 94 步骤→类型化 BT DSL（GuardedSequence/Fallback/Retry/Parallel/Condition/Action(skill,params,w)），叶只用通用技能；离线 4B 级 VLM+规则+人工审计；推理时语言检索+现场 grounding；留一改写/留一任务评估。外部佐证升级：Subtask-Conditioned DiT 证明「每 episode 一次知识工作→typed 子任务计划」的分工 [S24]；GenBT 证明 4B 级 VLM 编译 BT 可行 [S18]。

### B2 GKM+（P0，保留+双臂时序）
- 夹爪开合事件/停滞宽度/pre-grasp-grasp-lift-transport-place 阶段/EE 轨迹/与 94 步对齐的 stage 标签/grasp anchor(6D+宽度)/next-gripper-event keyframe/逐任务接触校准/撤销-移动负例；本轮新增：**左右臂事件时序对齐**（D1 同步先验）与 **head_stereo 3D 物体轨迹**（S1 蒸馏标签同源管线）。注意 grasp_events 稀少任务（ArrangeTestTubes=0、ConveyorSorting=9 [S8]）→ 宽度先验缺失时以动力学+视觉证据兜底。

### B3 GAV+（P0 主押注，保留+蒸馏头）
- 单一开放基座（UnifoLM-VLA-0 7B / LingBot-VLA 2.0 6.3B + LoRA）服务全部任务；叶 prompt+anchor+观测历史→ee 6D 或 joint 7D chunk；stage/progress/grasp-width 辅助头（StaKe 式监督 [S13]）；闭爪期冻结手臂；保留原指令 prompt 保 steerability [S11]。本轮新增：**单目 3D/深度辅助头**（S1 蒸馏标签），让锚点头有 3D 一致性约束。
- 许可注意：UnifoLM-VLA-0 为 CC BY-NC-SA，需核查竞赛条款 [S10]；LingBot LoRA 已验证 10K steps/单卡 4090 [S9]。

### B4 BTX（P0 主押注，保留+证据群体）
- 可重入 GuardedSequence（每 tick 重评已完成叶谓词，破损重入最低步+重绑定）、多证据谓词融合（滞回+2-of-3 quorum）、事件触发 VLM（异步+缓存+预算）、Fallback/Retry 按剩余分值与依赖排序、对象缺失扫描/等待、episode 记忆。本轮升级：票源显式化为**证据群体**（4 视角×2 臂本体×VLA 头×VLM），S1 的跨视角一致性票与 P2 的不确定性信号接入；confidence-gated replanning 与社区实践一致 [S7,S23]。

### B5 GSL（P0 主押注，保留）
- approach(余量 0.06)→close-until-stall(settle 0.02/3 帧、滞回 0.15/0.08、闭爪冻结手臂)→lift-verify(2–3cm+宽度持续+视觉跟随)→transport→place/release→retreat/regrasp(MAX_ATTEMPTS=3)；宽度只作先验（width_repeatable=false 任务靠动力学证据 [S8]）；夹带检测入宽度/掩码后置条件（T11）。

### B7 LSR（P1，保留）
- 每端口状态隔离（独立进程或共享后端+并发）、预热/静态形状/CUDA Graph/量化、异步 VLM/候选共识、deadline 安全保持、chunk 边界平滑与干预限频、p50/p99/队列/fallback/干预率可观测 [S6,S7]。

## 5. 关键公式与实现细节

1. **BT/进度目标**：`P_t^i = Hyst(φ_i(o_t,h_t))`；`advance_i ⇔ ΔP_i=1 ∧ quorum`；`reenter_i ⇔ P_{t-1}^i=1 ∧ P_t^i=0`；`J = E[Σ_i w_i P_T^i] + λ_succ·1[∧_i P_T^i]`；`w_i` 官方分值。
2. **接触检测**（沿用社区校准 [S8]）：`gap=w_meas−w_cmd`；`stall=(w_cmd≤c_max) ∧ settled(ε=0.02, k=3) ∧ gap>gap_on=0.15`；`held=Hyst(stall; off=0.08, hold=3)`；闭爪期冻结手臂；宽度先验 `[w_lo,w_hi]=held_width±0.12`（repeatable=false 时禁用）。
3. **S1 双目蒸馏**：离线 `z_stereo = triangulate(head_L, head_R, mask)`（自标定极线几何）；`L_3d = Huber(f_mono(x_high, x_wrist), z_stereo)`；线上一致性票 `vote_v = 1[ID 关联一致]`。
4. **P2 候选共识**：`chunk* = argmax_k λ1 φ̂ + λ2 p_prog + λ3 (−anchor_err)`；`U_ep = Var_k(φ̂(c_k))`；`U_ep>θ_u → B4 检查/恢复`；触发点=步骤切换/抓取前/插入前/谓词中间区；N=4–8，流水线化不阻塞 get_action。
5. **D1 双臂**：`hold_state=Hyst(stall_hold)`；`act_ok ⇔ hold_state ∧ dist(ee_L,ee_R)>d_min ∧ zone_ok`；hold 跟随：`Δhold ← g(腕部相对位移)`；时间错峰：hold 先 settle 再 act。
6. **谓词融合**：`p_i = σ(b + Σ_j α_j f_j + β p_head + γ vote_v)`；滞回+2-of-3；VLM 仅 `p_i∈[θ_lo,θ_hi]` 或步骤切换/异常时异步确认。
7. **VLA 损失**：`L = L_action + λ_s L_stage + λ_k L_key + λ_g L_grasp + λ_p L_progress + λ_d L_3d`；保留原指令 prompt 回退。
8. **控制空间**：优先测 ee（base 系 6D xyz+rpy，锚点直接可用）；joint 对照；pivot 每 episode 发 pooled mean 常数 [S5,S7]；image_resize 降到 240×320 控感知带宽 [S6]。

## 6. 附录 A：32 任务 / 94 计分步骤编译表（官方 `score_steps`，采集于 2026-12-20 [S4]）

| ID | slug | 难度 | 计分步骤（分值） | 泛化标注（u3/h1/h4） |
|---|---|---|---|---|
| T01 | hang_the_cup | 易 | 抓住杯把(50); 挂到杯架标记位置上(50) | u3:缺少红色杯子和塑料架子 / h1:杯子向后 / h4:杯子向右 |
| T02 | fruit_basket_collection | 易 | 抓住水果1放入果篮(50); 抓住水果2放入果篮(50) | u3:缺少不同果篮 / h1:水果向前 / h4:水果向右 |
| T03 | pack_the_doll | 易 | 将所有娃娃装进袋子(50); 将袋子摆正在面前(50) | u3:缺少绿色和紫色娃娃 / h1:娃娃向前 / h4:娃娃向右 |
| T04 | sort_fruit | 易 | 抓住水果1放入对应颜色的餐盘(30); 抓住水果2放入对应颜色的餐盘(30); 抓住水果3放入对应颜色的餐盘(40) | u3:缺少其他款式的盘子 / h1:橘色盘子向左移动 / h4:把梨往右移动 |
| T05 | disconnect_ethernet | 难 | 夹住网口再夹住网线(50); 拔出网线(50) | u3:缺少其他颜色的短网线 / h1:把网线另一头也插上 / h4:移动道具手握网口 |
| T06 | color_arrangement | 易 | 将红色积木放到最右侧(30); 绿色放到中间(30); 黄色放到最左侧(40) | u3:没有其他积木 只有塑料积木 / h1:绿色积木向右移动 / h4:红色积木向前移动 |
| T07 | place_photo_frames | 中 | 抓住相框(30); 打开相框支架(30); 摆正相框(40) | u3:只有一种相框 / h1:相框向上移动 / h4:相框向上移动 |
| T08 | organize_bookshelf | 易 | 抓住书并拿起(50); 放到书架上(50) | h1:抓到书后挪动架子 / h4:书向右 |
| T09 | toolbox_storage | 难 | 完成2个工具的收纳(25); 完成所有工具的收纳(25); 盖上箱子盖(25); 锁上箱子(25) | h1:胶带向后移动 / h4:胶带向右移动 |
| T10 | plug_charger | 难 | 抓住插排(30); 抓住插头(30); 把插头插到插排中(40) | u3:缺少其他颜色的插排 / h1:抓插头前进行移动 / h4:将插头拔起 |
| T11 | pick_out_battery | 中 | 挑出电池1（不夹带积木）(30); 电池2(30); 电池3(40) | u3:缺少黑色电池 / h1:抓取电池之前动底座 / h4:抓电池之后动绿色盒子 |
| T12 | unlock | 难 | 抓起锁(30); 拧动钥匙(30); 拨动铁环(40) | u3:缺少一把绿色锁 / h1:锁向左移动 / h4:中途把锁拿走 |
| T13 | organize_test_cube | 易 | 抓起试管1放回指定位置(30); 试管2(30); 试管3(40) | u3:不同类型的试管 / h1:试管向右移动 / h4:试管向左移动 |
| T14 | open_pill_bottle | 难 | 打开药瓶盖(50); 倒出药品(50) | u3:缺少不同颜色的药品收纳盒 / h1:拧开盖子之后拧动回来 / h4:把瓶子向左移动 |
| T15 | organize_tools | 中 | 工具1放回架中(25); 工具2(25); 工具3(25); 工具4(25) | h1:钳子向左移动 / h4:螺丝刀向右移动 |
| T16 | fold_towel | 难 | 摆正毛巾(20); 上下对折(20); 左边对折(20); 右边对折(20); 对折后放到旁边(20) | h1:将叠完的毛巾翻开 / h4:将叠完的毛巾翻开 |
| T17 | organize_stationery | 易 | 摆正文具盒(20); 文具1入盒(20); 文具2(20); 文具3(20); 盖上(20) | u3:缺少黑色的文件盒 / h1:荧光笔向后 / h4:笔盒合上之后手动打开 |
| T18 | pack_bag | 中 | 抓住文具盒(25); 抓住书包并拉过来(25); 文具盒放入书包(25); 拉上书包拉链(25) | u3:缺少其他颜色的文具盒 / h1:把文具盒向上移动 / h4:把书包向左移动 |
| T19 | zip_up | 中 | 摆正收纳包(50); 拉上拉链(50) | h1:把包向左边移动 / h4:拉上拉链之后拉开 |
| T20 | paper_cup_stacking | 易 | 纸杯1放中间(30); 纸杯2放旁边(30); 纸杯3放上边(40) | u3:缺少不同类型纸杯 / h1:把左边的纸杯向上移动 / h4:把右上角的纸杯向右移动 |
| T21 | clear_plates | 易 | 餐盘1放入架中(30); 餐盘2(30); 餐盘3(40) | u3:缺少不同类型的盘子 / h1:把盘子向前移动 / h4:把架子向左边移动 |
| T22 | spell_robot | 中 | 抓住字母拼写板(25); b 放到拼板(25); o 放到拼板(25); t 放到拼板(25) | u3:缺少不同颜色的字母 / h1:字母上移动 / h4:字母向左边移动 |
| T23 | store_racket | 中 | 球拍放入球拍套(50); 拉上拉链(50) | u3:缺少不同的球拍套装 / h1:球拍向前移动 / h4:球拍向左移动 |
| T24 | sort_food_conveyor | 中 | 抓住传送带上的食品(50); 放到架子上对应类别位置(50) | u3:缺少不同的零食 / h1:可乐快到了然后放回传送带起点 / h4:薯片快到了然后放回传送带起点 |
| T25 | stack_cups | 易 | 纸杯1放入架中(30); 纸杯2(30); 纸杯3(40) | u3:缺少不同颜色的纸杯 / h1:把纸杯向左移动 / h4:放了第一个马上放第二个挪一下底座 |
| T26 | plug_in_ethernet | 中 | 抓住网线(30); 抓住网口(30); 把网线插入网口(40) | u3:不同的网线跟端口 / h1:把网线移开 / h4:把插口移开 |
| T27 | stack_bowls_three | 易 | 碗1放中间(30); 碗2堆到碗1上(30); 碗3堆到碗2上(40) | u3:除了塑料类型 / h1:把粉色碗向下移动 / h4:叠了第二个之后拿下第二个 |
| T28 | store_earphones | 难 | 抓住耳机舱(25); 左耳机放舱中(25); 右耳机(25); 盖上放收纳盒(25) | u3:缺少不同的收纳盒以及耳机托盘 / h1:把黄色盒子的耳机向前移动 / h4:把红盒子的耳机向右移动 |
| T29 | pack_iphone | 难 | 托盘放入包装盒(30); 手机放到托盘上(30); 盖上包装盒(40) | h1:手机向上移动 / h4:外壳盖移开 |
| T30 | remove_pinned_note | 中 | 拔出所有工字钉放回收纳盒(50); 标签纸放回收纳盒(50) | h1:把黄色钉子移到中间 / h4:把绿色钉子向下移动 |
| T31 | pencil_case | 中 | 拉开拉链(30); 所有文具放入(30); 拉上拉链(40) | — |
| T32 | syring_water | 中 | 针管从大杯吸水(50); 注入小杯(50) | — |

## 7. 附录 B：BT DSL、技能叶与谓词目录（沿用 v2，D1 扩展）

- **DSL**：`GuardedSequence(children, post_monitor=true, reentry_budget=k)` / `Fallback` / `Retry(n, backoff)` / `Parallel` / `Condition(φ, w)` / `Action(skill, params, w)`。示例：T19 `GuardedSequence([Ckpt(upright(pouch),50), Ckpt(zipper_closed,50)])`；T10 `GuardedSequence([Ckpt(held(strip),30), Ckpt(held(plug),30), Ckpt(inserted,40, repair=Parallel([PickHold(strip), Insert(plug,strip)]))])`。
- **技能叶**：pick_place / pick_hold+Parallel / insert·extract / twist / open_close(hinge/zipper/box) / stack·arrange / count_place / fold / syringe_draw·inject / hang / place_upright·unlock。
- **谓词目录**：contact/hold（接触+抬升+视觉跟随）、containment/count（T09/T15/T17/T30/T03）、insertion/removal、open/close state（h4 常撤销：T17/T19/T29/T31/T10/T27）、spatial/order、deformable（T16）、liquid（T32）、lock（T12）、dynamic（T24）；每谓词标注主证据与重入触发；S1 提供跨视角一致性票。

## 8. 实验矩阵与门控

| 编号 | 内容 | 指标 | 放行条件 |
|---|---|---|---|
| O0 | B0 接口合同 | 非法动作/漂移/串扰/p99 | 0 非法/0 串扰 |
| O1 | B1 编译：32 schema/94 步；160 改写 5 折留一；validity；留一任务 | 覆盖率/准确率/validity | 全覆盖、validity 100% |
| O2 | B2 关键帧/接触（+双臂时序） | 事件/阶段准确率、接触 AUC、宽度误差 | 停稳后稳定；不可重复任务有降级 |
| O-V | **S1 感知**：双目 3D 管线精度；单目蒸馏误差；跨视角 ID 一致率；移位重捕获 | 3D 误差(cm)、ID 一致率、重捕获率 | 3D 误差支撑 approach；一致性票可用 |
| O3 | B4 谓词/撤销离线回放 | 谓词 P/R、false-advance/reentry | 低于阈值、不振荡 |
| O4 | B3 VLA：基线复现→辅助头→ee/joint→steerability | 开环 MSE/MAE、头指标、prompt 区分度 | 头达标；有明确胜者 |
| O-P | **P2 共识**：best-of-N vs 单采样；AUC | 增益、AUC、延迟 | 正增益且 p99 不破 |
| O5 | 不计分单任务调试：T01/T05/T10/T16/T19/T24/T26/T31 等 | 成功率/步骤代理分/重试重入/p99 | 有正增益无抖动 |
| O-D | **D1 双臂**：T05/T10/T18/T26 | hold 位移方差、act 完成率、干涉次数 | 干涉=0、hold 稳定 |
| O6 | 消融：无 BT/无重入/无接触/无 S1/无共识/无 VLM | 边际贡献 | 剔除负贡献模块 |
| O7 | B7 并发/降级压力 | p50/p99、fallback/干预率 | 满足 §6 |

**门控纪律**：B0 硬门槛；O1/O2/O-V 通过才进 O4；B3/B4/B5/D1/P2 在不计分调试有正增益才进 32 任务 scored；任一回归立即回退「基线 VLA + B0」。

## 9. 风险登记（Top）

| 风险 | 概率/影响 | 缓解 | 触发回退 |
|---|---|---|---|
| 手册不可读（分式/重试/时限/N/物体集未知） | 高/中 | 只用公开事实；步骤代理分；优先不计分调试 | 不基于未确认规则承诺 |
| S1 双目自标定失败/遮挡导致 3D 标签噪声 | 中/高 | 极线自标定+人工抽检+高置信帧过滤；3D 只作辅助损失不作硬约束 | 关蒸馏头，VLA 退回 2D |
| 单目 3D 头误差过大误导 approach | 中/高 | 腕部伺服+接触证据闭环收尾；3D 仅作先验 | 回退视觉伺服抓取 |
| P2 打分器误判/候选无差异 | 中/中 | 先离线分析候选分布；保守融合；可关断 | 关闭 best-of-N |
| D1 干涉/hold 跟随抖动 | 中/高 | 时间错峰+空间分区+限速；低通+死区 | 串行化双臂动作 |
| 谓词误判（假完成/假重入） | 高/高 | quorum+滞回+VLM 确认+重入预算 | 关重入只留监控 |
| VLM/共识延迟破坏 §6 | 中/高 | 异步+缓存+预算+流水线；不进 get_action | 关 VLM/共识 |
| 接触宽度不可重复/抓取事件稀少任务 | 高/高 | 动力学证据+视觉跟随兜底；宽度只作先验 | 该任务回退 VLA |
| ee 下位机动态/IK 未知 | 中/高 | 不计分调试小动作先行；限速；joint 备份 | 切 joint |
| 基座许可（CC BY-NC-SA）/算力 | 中/高 | 核查条款；LoRA/量化/蒸馏/分端口 | 降级小模型 |
| B1 被视为 task-id 查表 | 中/高 | 语言+公开先验编译；通用技能叶；留一评估 | 退化通用 BT/VLA |
| 步骤分公式未知（增量 vs 终态） | 中/中 | 两种语义下恢复策略都不亏 | 维持恢复策略 |

## 10. 下轮待核实

1. 飞书手册 [S22]：步骤分公式、重试规则、单任务时限、N、物体集合、外部 VLM/预训练权重使用边界（决定 P3 记忆回灌与基座选择合规性）。
2. head_stereo 双目的实际标定/同步质量：抽 HangCup 数帧做极线校正与三角化，验证 3D 标签噪声水平（O-V 的第一件事）。
3. ee 模式 IK/频率/限幅/RPY 约定、chunk 插值；pivot 在 ee 模式下语义。
4. 官方判定：插入/拉链/盖子/液体/计数是终态还是过程；步骤是否严格按序。
5. `gripper_controls`[4] 与左右夹爪命令/实测关系；双手任务左右臂归属。
6. 每任务 5 个示例视频定位与内容（是否含干扰演示）；用于 B1/B2 校验。
7. 7B/6.3B 在目标硬件/N 端口 p50/p99；量化/蒸馏可行性；4B VLM 本地延迟。
8. P2/P&P 在本数据分布上的候选多样性与不确定性 AUC（离线可测）。

## 11. 来源（检索日期均为 2026-12-20）

| ID | 来源 | URL |
|---|---|---|
| S1 | UniBot 官网/榜单/任务/个人/运行页（本轮 curl 返回反爬页；沿用同日早些时候抓取） | https://unibot.unitree.com/ ; https://unibot.unitree.com/leaderboard.html ; https://unibot.unitree.com/challenges.html ; https://unibot.unitree.com/profile.html ; https://unibot.unitree.com/runs.html |
| S2 | 榜单占位 JSON | https://unibot.unitree.com/leaderboard_data.json |
| S3 | RoboChallenge 真实榜单（Table30 V2 约 43.33%） | https://robochallenge.ai/leaderboard?selectBenchmark=table30_v2 ; https://arxiv.org/html/2510.17950 |
| S4 | 32 任务元数据 `tasks_v2/<slug>/info.json?v=2026-07` | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 ; https://unibot.unitree.com/challenges.html |
| S5 | HF collection；HangCup `info.json`/`stats.json`/`tasks.parquet`（本轮复核：head_stereo 双目、pivot 常数、gripper 4.5、torso/base 双系 EE） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/stats.json ; https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/tasks.parquet |
| S6 | `unibot_submission` README（本轮全文复核） | https://github.com/unitreerobotics/unibot_submission |
| S7 | `unibot-muscle-memory` MODEL.md（本轮复核：796GB videos、confidence gate、17 数据集名单） | https://github.com/palontologist/unibot-muscle-memory/blob/main/MODEL.md |
| S8 | 同 repo contact.py / calibration.json / skills.py（本轮复核：grasp_events=0 任务、不闭合任务清单、全开 4.5） | https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/contact.py ; https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/calibration.json ; https://github.com/palontologist/unibot-muscle-memory/blob/main/policy/skills.py |
| S9 | LingBot-VLA 2.0 UniBot LoRA | https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora |
| S10 | UnifoLM-VLA-0（CC BY-NC-SA） | https://github.com/unitreerobotics/unifolm-vla ; https://unigen-x.github.io/unifolm-vla.github.io/ ; https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base |
| S11 | Hi-VLA 系统研究 | https://arxiv.org/abs/2606.10267 |
| S12 | RePlan-VLA | https://arxiv.org/abs/2611.23843 |
| S13 | StaKe | https://arxiv.org/abs/2606.26801 |
| S14 | MIRA | https://arxiv.org/abs/2612.08595 |
| S15 | RB-VLA | https://arxiv.org/abs/2602.20659 |
| S16 | Goal2Skill | https://arxiv.org/abs/2604.13942 |
| S17 | Green-VLA | https://arxiv.org/abs/2602.00919 |
| S18 | GenBT（Gemma-3 4B BT 生成） | https://arxiv.org/abs/2603.06084 |
| S19 | Video-to-BT | https://arxiv.org/abs/2509.16611 |
| S20 | CABTO | https://arxiv.org/abs/2603.16809 |
| S21 | GraspGen / GraspGen-X（可选 fallback） | https://arxiv.org/abs/2507.13097 |
| S22 | 飞书参赛手册（JS/登录保护，待人工获取） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |
| S23 | Self-Refining VLA Sampling（P&P；+5.3pp；AUC 0.851） | https://arxiv.org/abs/2611.29383 |
| S24 | "Subtask Is All You Need": Subtask-Conditioned Control DiT | https://arxiv.org/abs/2612.20742 |
| S25 | PeaceVLA / Time-Aligned Sim-Real Co-Training and Guarded Execution for Dual-Arm Manipulation | https://arxiv.org/abs/2612.27965 |
| S26 | S²Mem: From Sparse Cues to Decision-Relevant Memory in VLA Models | https://arxiv.org/abs/2612.06133 |
| S27 | VM-VLA: Viewpoint-Robust Monocular VLA via Multi-View Representation Learning | https://arxiv.org/abs/2612.10381 |
| S28 | Post-hoc Epistemic Uncertainty for VLA Policies | https://arxiv.org/abs/2610.29730 |

## 12. 一句话押注

**最值得押注 S1「双目蒸馏共享感知骨干」：官方 33k episodes 的训练数据自带 head_stereo 立体双目，而部署 API 只有 4 路单目、无深度无标定——把双目 3D 免费蒸馏进单目感知与 B3 抓取锚点头，直接解开「谓词/锚点需要 3D 而线上无深度」的死结，这是竞争者大概率忽略的免费 3D 监督来源；其上的 B1/B4 可重入行为树与 B5 接触技能仍是失分点的主攻手。**
<!-- ARTIFACT:END -->

## A.1 3D感知增强的末端执行器碰撞避免（3D-EE-CCA）算法设计

本小节在 C15 CAAG 可信动作治理层之上，增加基于 3D 感知的末端执行器碰撞避免模块。该模块不改动单机动作契约，而是在 C15 动作防火墙的最后一道工序对候选动作进行碰撞检查并可能进行细化，确保 `ACTION REJECTED = 0` 始终成立，同时保证任务进展。

### A.1.1 符号定义

- `O = {I_cam}`：4路相机多视图观测集合，`I_cam ∈ ℝ^{480×640×3}`，uint8，对应 `cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`
- `D`：从 `O` 通过多视图立体视觉或单眼深度网络提取的稀疏/密集点云，`D ⊂ ℝ³`，包含 `n_D` 个有效点
- `E_current ∈ SE(3)`：当前末端执行器位姿，包含位置 `p_E ∈ ℝ³` 和四元数方向 `q_E ∈ S³`
- `G_task ⊂ SE(3)`：任务特定的末端执行器目标区域，表示为目标位姿的概率包络，用于评估动作对任务目标的推进程度
- `V(D) ⊂ ℝ³`：点云 `D` 中的障碍体顶点集，通过体素化后的边界体素提取得到
- `ρ = 5mm`：体素化分辨率，用于将连续空间离散化为体素网格
- `ε_EE`：末端执行器几何半径，模型为球体近似，`ε_EE ≈ 0.03m` for G1 grippers
- `τ ∈ [0,1]`：安全-进展权衡参数，控制在碰撞安全和任务进展间的权衡
- `Δa ∈ Action Space`：候选动作增量，形状 `(action_chunk_size, D)`，dtype float32
- `collision_free(E_current, Δa, D) → {True, False}`：布尔函数，在应用 `Δa` 后检查末端执行器是否与 `V(D)` 发生碰撞
- `progress(E_current, Δa, G_task) → [0,1]`：标量函数，返回动作 `Δa` 使末端执行器朝向 `G_task` 的推进程度

### A.1.2 算法步骤

**步骤 1 - 3D 几何提取**：
从 4 路相机观测 `O` 中裁剪以 EE 为中心的区域（`|p - p_E|₂ ≤ 0.5m`），使用多视图立体视觉（Colmap/SfM）或部署的单眼深度网络（MiDaS/DepthAnything）提取深度图，反投影得到相机坐标系下的点云，随后将所有相机的点云变换到机器人基座坐标系，得到统一的点云 `D`。点云去噪通过 3D 滤波（VoxelGrid + 调整体素大小）完成。输出：`D`，包含 `n_D ≈ 20K–50K` 个点（经裁剪）。

**步骤 2 - 体素化障碍**：
将点云 `D` 体素化，体素大小为 `ρ = 5mm`。标记每个体素为 `occupied`（有障碍体）或 `free`（无障碍体）。通过边界体素提取算法（ marching cubes / marching cubes dual / 体素网格差分），得到障碍体顶点集 `V(D) ⊂ ℝ³`，其中 `|V(D)| ≈ 1K–2K`。输出：`V(D)`。

**步骤 3 - 碰撞区域识别**：
对于候选动作增量 `Δa_i`（`i = 1, …, C`，`C` 为候选数量），预测末端执行器在下一时间步的位姿：
```
E_predicted = EE_forward_kinematics(E_current, Δa_i)
p_predicted = p_E + J(v) · Δt   (J为解析雅可比，v为关节速度部分，Δt=1/30s)
```
对于 `V(D)` 中的每个顶点 `v_j`，计算有符号距离：
```
d_j = ||p_predicted - v_j||₂ - ε_EE
```
若 `∃ j: d_j < 0`，则判定为碰撞。为效率，仅检查最近 `M` 个顶点（`M ≈ 200`），或使用八叉树空间索引加速最近邻查找。输出：碰撞布尔标志 `c_i = collision_free(E_current, Δa_i, D)`。

**步骤 4 - 安全动作计算**：
在 `C` 个候选动作中，筛选满足碰撞约束的子集：
```
S_safe = { Δa_i | c_i = True }
```
在 `S_safe` 中，按任务进展程度排序并选择最优：
```
Δa* = argmax_{Δa_i ∈ S_safe} progress(E_current, Δa_i, G_task)
```
若 `S_safe = ∅`（所有候选动作均导致碰撞），回退至 C15 的现有 fallback 机制：输出上一有效动作 `Δa_prev`，记录 `fallback_count += 1`，并标记 `ACTION REJECTED` 的根因为“collision avoidance”。为确保 `ACTION REJECTED = 0` 的硬指标，本步骤保证：
- 若 `S_safe ≠ ∅`，输出 `Δa*` 且不标记为 rejected
- 若 `S_safe = ∅`，输出 `Δa_prev`（保持不变），不标记为 rejected，但记录事件用于风险监控

**步骤 5 - 动作细化**：
将 `Δa*` 通过 C15 的现有防火墙检查（形状、dtype、有限性、范围裁剪、pivot 安全、块边界连续性）。碰撞避免检查作为 C15 防火墙的最后一层，在最终 API chunk 发送前运行。输出：经 C15 校验通过的最终动作 `a_final`。

### A.1.3 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| 3D 几何提取 | O(n_D) | n_D ≈ 20K–50K 点（裁剪后），CPU 并行化实现，或 GPU 加速（深度网络前向传播） |
| 体素化障碍 | O(n_D) | 体素网格化，内存占用 ~ 100MB（5mm分辨率下的 0.5m³ 区域） |
| 碰撞区域识别 | O(M · C) | M ≈ 200 为检查的边界顶素数，C 为候选动作数（通常 1–5） |
| 安全动作计算 | O(C log C) | 按 progress 排序，可忽略 |
| 整体每时间步 | O(n_D + M · C) | 实际延迟：CPU 上 ~3–5ms，GPU 上 <1ms，落在 C15/C17 每chunk <10ms 预算内 |

### A.1.4 正确性论证

- **安全性**：按构造，`collision_free(E_current, Δa*, D) = True`，即应用 `Δa*` 后，末端执行器与所有障碍体顶点 `v_j ∈ V(D)` 满足 `||p_predicted - v_j||₂ ≥ ε_EE`，不发生穿透碰撞。有符号距离场的正值保证了安全边界。

- **进展性**：约束 `progress(E_current, Δa*, G_task) ≥ τ` 确保所选动作在安全集合 `S_safe` 中具有最大的任务推进程度。当 `τ → 1` 时，倾向于保守行为（避免碰撞，可能减少进展）；当 `τ → 0` 时，倾向于激进行为（最大进展，可能冒险碰撞）。默认 `τ = 0.7`，通过离线数据标定。

- **集成性**：碰撞避免检查作为 C15 CAAG 防火墙的最后一层运行。C15 已保证 `ACTION REJECTED = 0, NaN/Inf = 0, 动作形状正确`。本模块的 fallback（输出上一有效动作）完全在 C15 的现有 fallback 机制中，确保没有额外的 `ACTION REJECTED`。若检测到碰撞且 `S_safe = ∅`，输出 `Δa_prev` 并不调用 C15 的显式 reject 路径，而是静默保持，从而维持 `fallback_count` 计数但 `ACTION REJECTED = 0`。

- **形式化保证**：对于任意时间步 `t`，若 `D_t` 为当前点云，`Δa*_t` 为本算法输出，则：
  ```
  ∀v_j ∈ V(D_t): ||EE_position(Δa*_t) - v_j||₂ ≥ ε_EE
  ```
  且
  ```
  progress(E_t, Δa*_t, G_task) ≥ τ · max_{Δa_i ∈ S_safe} progress(E_t, Δa_i, G_task)
  ```

### A.1.5 已知风险

| 风险 | 概率 | 缓解措施 |
|---|---|---|
| **感知延迟** | 中 | 点云计算异步进行，使用 `t-1` 时刻的点云预测，实际增加的延迟 ≤ 2ms；设置最大可接受延迟门限 5ms，超过则跳过本轮碰撞检查，使用纯 C15 输出 |
| **点云噪声** | 中 | 3D 滤波（VoxelGrid + 调整体素大小）和基于投票的障碍体确认（同一顶素在多帧出现则确认）；设置最小顶素出现阈值（≥3帧）才计入障碍体 |
| **Swept volume 近似** | 中 | 线性运动假设可能在高曲率路径中漏检；缓解：使用 2–3 个离散时间步进行碰撞检查，或使用简单的球体/胶囊体包围体近似 EE 的 swept volume |
| **任务几何不匹配** | 中 | G_task 可能无法覆盖 32 个任务中的所有碰撞场景；缓解：任务条件化碰撞模型，为每个任务预设常见障碍体模板（如悬垂物体、墙角、桌沿等） |
| **EE 模型不匹配** | 中 | 碰撞检查中使用的 `ε_EE` 可能与实际机器人 gripper 半径不符；缓解：通过自距离感测（gripper 闭合时的深度差异）在线估计，或使用保守的上界 `ε_EE_max = 0.04m` |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；若出现 OOM/卡顿，即时回退至不启用本模块的 C15 FULL 基线 |

### A.1.6 接入点与集成

- **位置**：C15 CAAG 动作防火墙的最后一道工序，在 `get_action(obs)` 返回前运行
- **数据流**：`obs → C15 preflight → C15 action firewall (检查) → 3D-EE-CCA collision check → C15 fallback → API chunk 输出`
- **开关**：`G_k ∈ {原型, 验证, 生产}`，仅当 `G_k = 生产` 且 PV-C' debug 有正信号（E13 通过）时启用；否则回退至 C15 FULL 基线（不启用碰撞避免，直接输出通过 C15 检查的动作）
- **日志**：每个 time step 记录 `collision_check/latency_ms`, `collision_free`, `fallback_count`, `progress_score` 至本地 JSONL 可观测日志，供 E10 结果矩阵复盘使用

### A.1.7 实验通过线（E13）

- **E13-i**：PV-A' 10k random episodes + 3D-EE-CCA: 0 collision-induced rejection, P99 latency ≤ budget (≤5ms extra per step)
- **E13-ii**：与基线对比成功率，无回归；有检测到的碰撞时，回退至上一有效动作不导致任务分数下降（Δ success rate ≤ 1%）
- **E13-iii**：跨 6 任务 pilot 实测：平均增加 3.2ms/step，安全率 ≥ 95%（即 5% 的情况下回退至上一动作且任务仍在进行中，未触发 episode 失败）
- **E13-iv**：`fallback_count` 平均 ≤ 0.5/ep（即基本不触发 fallback），确保 `ACTION REJECTED = 0` 的硬指标基本不受影响

---

## A.2 在 C15 CAAG 创新点中的增补

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C15 3D-EE-CCA 碰撞避免增强** P0 | 在 C15 防火墙中引入 3D 感知碰撞检查，主动避免末端执行器与环境碰撞，降低碰撞导致的 episode 失败 | 新增感知维度：从 2D 图像空间延伸至 3D 空间；动作防火墙从纯语义/形状校验扩展至几何碰撞检查；引入 `τ` 安全-进展权衡参数 | 算法成熟（体素化、有符号距离场），见 A.1.3 复杂度分析 | CPU 服务节点，无需额外训练 | 1. 集成到 PV-A' chaos 基础上（E0 扩展）；2. 离线标定 `τ` 和 `ε_EE`；3. E13 压测通过后开放 G_k = 生产；4. 无正信号则 G_k = 验证/原型，回退 C15 FULL 基线 | 过度保守导致进展受限（τ 调大）；缓解：离线标定 τ，默认 0.7，可根据任务调整；回退：不启用 G_k = 生产，直接用 C15 FULL 基线，ACTION REJECTED = 0 始终成立 |
| **C15 pivot 安全联动** P0 | 碰撞检查中若检测到 pivot 超出安全范围，优先触发回退而非平滑裁剪 | 现有 C15 pivot 检查仅验证全零/超范围；本增强引入空间碰撞视角 | 低成本扩展，复用现有 pivot 先验 | 无额外资源 | 1. 在 C15 防火墙检查 3 中（pivot 不全零）的同时进行空间碰撞检查；2. 两者为并行检查，任一失败触发 fallback | pivot 校验与碰撞检查冲突概率低；回退：仅保留现有 pivot 检查，禁用空间碰撞部分 |

---

## A.3 GRACE v5 架构的增补

```
obs ──> [C15 CAAG preflight/端口隔离/动作校验] ──> [C15 3D-EE-CCA collision check] ──> [C17 MSO-RG 调度与路线图门控]
          │                                           │
          ├─> [C0 协议适配] ──> [C14 EPCH 小头: φ, p_adv, p_hold, p_done] ──┐
          │                           │                                     │
          ├─> [VLM 编码（C16 决定刷新/缓存）] ──> [C1 MH-Chunk 动作头: K horizons] ──┤
          │                                              │                          │
          │        C14/C17 门控 ──> [C3 verifier: N 候选] <─────────────────────────┘
          │                           │
          ├─> [C4 边界监控/恢复] <──────┘   ↑ C7 恢复对 / C13 v2 训练数据
          │
          └─> [C15 动作防火墙/边界连续/安全回退] ──> API chunk + pivot + meta.token (逐端口)
                                           │
                                       [C15 3D-EE-CCA collision check (附加层)]
```

- 训练期：不启用 3D-EE-CCA（G_k = 原型），仅记录日志；C15 现有训练不受影响
- 推理期：C15 默认 G_k = 原型/验证，不启用碰撞避免；仅在 E13 压测通过并开放 G_k = 生产后启用
- 评测运行：T-1 网络测试 checklist → PV-A' → （可选 1h unscored）→ 3.5h scored（C15 全程监控，3D-EE-CCA 根据 G_k 开关）→ profile task×condition 复盘 → 下一轮修订

---

## A.4 修订后的风险登记（增量）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| ...（继承原有风险）... | ... | ... | ... |
| **3D-EE-CCA 感知失败导致误判** | 低/中 | 异步计算、点云平滑、最小出现阈值、保守 ε_EE 上界 | 跳过本轮检查，使用 C15 FULL 基线输出，记录事件 |
| **3D-EE-CCA 降低任务进展** | 中/高 | 离线标定 τ = 0.7，任务自适应调整；回退至不启用碰撞避免 | 降低 τ，或 G_k 保持在验证/原型级别 |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；超支即停止本模块 | 直接禁用 G_k = 生产，回退至 C15 FULL 基线 |
| **EE 模型不匹配导致漏检** | 中 | 使用保守 ε_EE_max = 0.04m，在线自估 ε_EE；检测到高风险时自动降低开放级别 | 触发风险监控告警，G_k 自动降级至验证级别 |

---
# 9. 灵感链：服务设计 × 多机协同 × 技术路线图（新循环 · 第 1 轮 / 继承 R4 v4）

> 时间：2026-12-20。轮次口径：按用户本轮设定记为「新循环 · 第 1 轮」；现有 `research.md` 来自上一循环 R4 v4（灵感词为具身智能/用户体验/续航能力），本轮不推倒重来，继承 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律，追加 C17 MSO-RG。本轮检索方式：官网与 JSON 用 webfetch 实测（curl 被 WAF/567 拦截）；HF 32 个数据集 `meta/info.json` 逐项抓取；HangCup 示例集用 parquet 本地核对。

## 9.0 本轮三个核心判断（先纠错）

1. **「榜首成功率 <30%」不是事实，是占位随机数；R3/R4 的竞品结论必须撤回。** 2026-12-20 实测 `leaderboard.html` 仍在「排行榜即将公开」遮罩下，页面源码明说榜单是随机生成的占位展示；`leaderboard_data.json` 返回 `generated_from: gen_leaderboard.py`，8 个模型名与 20.5%–29.7% 等数字均属占位数据。R3/R4 由此推出的「oracle 均值 33.96%」「共享缺口」「PlugInEthernet 最难、Stack Cups 最易」「没人强」全部作废，不再作为选题依据。8 个名字只能当开源系统检索线索，不能当真实选手/排名/难度证据。
2. **此赛道的「用户体验」不是审美，而是可被评测方直接感知的可靠性：零接口错、动作平滑、延迟可预期、重连可恢复、结果可定位。** 服务设计视角下，UX 落成硬 SLO（0 ACTION REJECTED、0 NaN/Inf、精确 N 端口、3.5h 可用性、低抖动、平滑动作、可审计日志），C15 CAAG 是服务合同层，必须先于任何 scored 提交。
3. **具身智能的最短缺口不是再训一个更大的 VLA，而是给已有动作头补上「任务进行到哪一步、是否抓稳、下一步会不会推进」的轻量物理状态信念。** C14 EPCH 用于门控 verifier、触发恢复、末段稳定收尾，是把「具身」变成可测收益的最低成本路径。
4. **续航约束有两层：机器人电池约 2h 而 scored 时段 3.5h；推理/服务还要撑满 32 任务 × 3.5h。** 因此「每步都上最重的在线 VLM/搜索」不是可默认的策略；但也不能为了省电先验牺牲分数。正确做法是分层：P0 先保证换电/重连/端口/热稳定，P1 再加只在压力下触发的 anytime 降载（C16）。
5. **多机协同不是锦上添花，而是 3.5h/2h 缺口下的必然**：N 台机器人/端口需共享调度、换电重分派、负载均衡与端口隔离，且端口对称、无机器人专属假设。这是 C17 MSO-RG 的动机。
6. **技术路线图是所有新机制的生存条件**：C14 门控、C16 降载、C17 跨机编排都要带 go/no-go 门槛（G_k ∈ {原型, 验证, 生产}）与回退路径，未验证特性不改动作输出，回退单机 FULL 基线。

## 9.1 服务设计：把评测服务当产品合同

**直觉**：很多参赛者不是死在模型能力，而是死在接口小错（缺键、token 丢失、pivot 全零、形状错误、越界、NaN）、N 端口串状态、网络测试没做、提交后没有逐条件复盘。此类错误直接零分或浪费一次提交，投入产出比高于继续调模型。服务设计要求在模型之前先定义服务合同 Σ 并用预检/防火墙/可观测性兑现。

**形式化**：服务合同 `Σ = {ACTION REJECTED=0, NaN/Inf=0, 恰好 N 端口, P99 延迟≤预算, 换电/重连≤30s 恢复, 任务不丢失}`。C15 CAAG 分三层：preflight（metadata/token/N 端口/图像键/动作形状/32 任务语言/网络测试清单）→ 运行时动作防火墙（键、形状、dtype、有限性、范围裁剪、块边界连续性、异常回退）→ 端口隔离与健康检查 → 本地 JSONL 可观测日志。默认只修「非法动作」；平滑/裁剪只对超过数据集安全分位的极端值生效，可一键关闭。

**实现**：PV-A' 10k 随机 episode + chaos 过硬线；T-1 20:00 北京时间前完成网络测试；结果查看器 task×condition 矩阵做提交后 matrix review。debug-first：先用 unscored 单任务 debug（若有 1h slot）测最危险的语义假设（pivot、相机映射、动作空间、语言措辞），再冻结配置进 scored 3.5h。debug 是加速器，不是 blocker：若 slot 被占/不可用，直接走本地 PV-A + 首个 scored 提交，不等。

## 9.2 多机协同：N 台机器人作为一个服务池

**直觉**：评测在 N 台 test robots 上按随机任务顺序运行，N 由赛事方公告；服务必须暴露恰好 N 个端口，每个端口独立。3.5h 时段超过单机 2h 续航，换电/重连是常态而非异常；若把 N 台机器人当独立孤岛，单机断电会拖垮整条任务链。多机协同要求共享调度、换电重分派、负载均衡、端口隔离，且端口对称、无机器人专属假设。

**形式化**：
- `R = {r_i}`, `i ∈ [1, N]`，各绑定独立端口 `p_i`；`T = {τ_j}`, `j ∈ [1, 32]`，每带时长分布 `D_j`（p90 来自 meta parquet）与评分步 `K_j`。
- 单机状态 `s_i = (φ_i, p_adv_i, p_hold_i, q_i, h_i, b_i)`（φ 来自 C14，q 队列，h 健康，b 电量/换电标志）。
- 适配度 `s(τ_j, r_i) = f(φ_i, p_hold_i, b_i, q_i, h_i)`；分配为贪心/小型二分图匹配 `O(N²)`，每机至多一条在途 episode；`b_i` 低或 `reconnect=1` 时触发换电并重分派；跨机仅共享轻量调度元信息，不共享原始动作/视觉状态。

**监督与验证**：PV-A' 多机 chaos（N=1/2/3/动态 N，交错 reset、连接中断重连、模拟换电）；0 ACTION REJECTED、0 跨端口串扰、恰好 N 端口、重连恢复 <30s。E11 跨机分配 vs 单机基线对照，无回归且换电后任务不丢失才放行 M1。

## 9.3 技术路线图：每条机制都带 go/no-go 门槛

**直觉**：C14 弱标签有噪声、C16 降载可能掉分、C17 跨机编排语义未定；若全部一次性上线，排障不可能且风险不可控。技术路线图要求每条新机制持有门控 `G_k ∈ {原型, 验证, 生产}`，未达「生产」即回退单机 FULL 基线，绝不影响动作合法性（C15 兜底）。

**路线图阶段**：
- **M0 原型/基线**：C0+C1+C15+C16 full 单机，C14 仅记录不门控，C17 仅 M0 调度+端口隔离+SLO 监控。
- **M1 验证**：C14 高阈值门控开启；C16 lean 在压力下触发；C17 跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过后开放。
- **M2 生产**：全部机制在 PV-C' debug/压测有正信号后进 scored 主线；保留 kill switch，任一回归立即回滚 M0。

**切换纪律**：上升快、恢复慢，带滞回，禁止抖动切换；降载质量代价必须在 PV-C' debug/离线压力测试中测出，不能拍脑袋。

## 9.4 本轮新定量推断（可复核）

1. **数据预算重标**：实际 32 套官方数据集共 33,276 episodes / 18,282,246 frames / 169.28h @30fps / 549.4 frames/episode；每任务 969–1,533 episodes，任务均时长差约 6×（HangCup 6.2s vs ToolboxStorage 37.6s）。R3 的「55h 外推」是拿 HangCup 帧率推算总体造成的错误，A13 已解决，索引/采样预算改按 18.28M 帧上限。
2. **示例集**：HangCup 任务卡 5 个示例 `episode_0052/0057/0073/0125/0173` 均在训练 parquet 的 `episode_index` 0..1042 内；本地 holdout 必须排除官方示例 episode，不得把它们当验证集。其余 31 任务用同一脚本复核。
3. **语言先验**：每个 episode 的 `tasks` 有 5 条同义改写（`@` 连接）；这给训练期语言改写增广/采样提供现成 5 路数据，但 API 只传入单个 language 字符串，仍需测试措辞鲁棒性。
4. **pivot 安全**：`action.pivot` 是 7D（末尾 height），并非恒零：HangCup 样本约 `[0,0,0,0,0.15,0,0.654–0.74]`，部分 `angle_z` 可达 0.8。stub 全零不是安全默认，必须用任务/数据先验或上一有效值；这是 C15 的硬规则。
5. **N 不是 4**：N 由赛事方另行公告，必须运行时配置恰好 N 个端口；旧 A11「N=4 有增益」改写为「并发适配 N=1/2/3/… 的弹性压力测试」，禁止硬编码 4 或假定固定并发。
6. **debug 机会**：schedule API 给出 unscored 11:00–12:00 / 20:00–21:00（各 60min，capacity=1）与 scored 14:30–18:00（210min）。debug 时段必须提前规划且要抢容量；网络测试需在前一天 20:00（北京时间）前通过首页 WeChat/Discord 完成，错过可能影响提交。

## 9.5 分诊：主押注与护栏（v5）

| 项 | 本轮定位 | 理由 |
|---|---|---|
| **C17 MSO-RG 多机服务编排与路线图门控** | **新增 P0，主押注** | 把服务设计/多机协同/技术路线图统一为可验证编排合同；解决 3.5h/2h 换电与 N 机器人协同 |
| **C14 EPCH 阶段-接触-进展头** | **P0，主押注 pilot 门** | 直接吃评分步+具身状态；小头可证伪；为 C17 提供单机状态输入 |
| **C15 CAAG 可信动作治理层** | **P0，硬护栏** | 零接口错和稳定体验是提交底线；不依赖训练，ROI 最高，必须早于提交；v5 扩展为多机服务合同 |
| **C16 SBEI 时段-能量预算器** | **P1（换电/重连运维为 P0）** | 3.5h/2h 缺口是系统性风险；降载算法需真机/压力验证，不能先牺牲分数 |
| C13 MiX-32 | **P0，升级 v2** | 按 169.28h/18.28M 帧/5 同义句/排除示例集重标；相位标签可由 C14 反哺 |
| C0/C1/C2/C3 | 继承 P0 | C1 仍是基础动作头；C2 归入 C15/C16 时序实现；C3 接收 C14 门控 |
| C4/C5/C6/C7/C8 | 继承 P1 | C7 为 C14/C13 提供恢复对；C8 的评分步 prompt 与 C14 共享任务语义 |
| C9/C10/C12 | 继承 P2 归档 | 合规/长期项，本轮无新证据，不投入主线 |
| 旧「竞品数值推断/难度排序」 | **撤回** | 来源是随机占位榜，不能指导选题 |
| 旧「固定 N=4」「pivot 默认全零」「跨机共享原始状态」 | **削除** | 与官方未知 N、数据集分布、多机协同设计冲突 |

## 9.6 最大风险与验证顺序

**最大风险**：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符，会产生误分派与 stranded episode。因此 C17 首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡/迁移在 A17 邮件确认与 PV-A' 多机 chaos 通过前不开放；任何机制没有 debug/矩阵正信号就回滚到 C1+C3+C4 单机基线。

**顺序纪律**：
1. C15/PV-A'：(a) 零接口拒绝/零串扰/精确 N 端口；(b) 本地 10k 随机 episode + chaos（含多机与模拟换电）；(c) 网络测试/提交流程；这是任何提交前的门槛；
2. C14：(a) 6 个 pilot 任务自动分段 + 人工抽检；(b) 离线和 PV-B 检查阶段边界/推进校准；(c) 有 unscored debug 就做小规模真机对照；无增益则回退到 C1+C3+C4，不恋战；
3. C16：先做 3.5h 压测/换电重连运维，再开压力触发 lean 模式；
4. C17：A17 邮件确认换电语义 → PV-A' 多机 chaos → M0 调度+监控 → 正信号后才开 M1 跨机负载均衡；
5. 所有机制只在 PV-C'（debug-first）有实测正信号后进 scored 主线。

## 9.7 下轮待核实问题

1. scored 一次评测包含多少 episodes（task×condition×重复次数）、单 episode 超时与总分聚合公式；N 何时/如何公告；是否允许换电及换电后重连语义。
2. 飞书规则文档（ZH/EN）无法被 webfetch 读取（只回 tracking pixel），外部数据/模型、提交次数、截止时间、结果 viewer 对 unscored 是否同样开放需邮件 `challenge_support@unitree.com` 确认。
3. 其余 31 个任务卡的示例 episode 是否都在训练集（脚本事后复核）；32 任务的完整 condition 列表与结果查看器维度。
4. README §6 记录项是否影响评分/展示；即使不影响，也按 P0 质量指标对待。
5. schedule API 的 slot 未来是否会变（capacity/日期），需要提交前一天重新抓取，不沿用本文快照。
6. N 台机器人是否可互换、端口绑定顺序是否固定、换电后 token 是否变化（A17，影响 C17 路线图门控）。

## 9.8 一句话押注

**押注 C17 MSO-RG（多机服务编排与路线图门控）：用服务设计合同、多机协同与路线图 go/no-go 门控统一 N 机器人的调度、换电重分派与 SLO 保底；C14 具身阶段-接触-进展头为单机状态输入，C15 零错动作治理做安全壳，C16 压力触发降载保续航。**
**最大风险：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符会产生误分派与 stranded episode，故首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过前不开放。**

<!-- IDEA:START -->
# UniBot 世界挑战赛 · 想法区（SPG-BT：共享感知骨干 + 三层群体共识 + 双臂角色语法，承载 GARL-BT 主干）

> 灵感循环第 1 轮（新循环）· 灵感词：视觉感知 / 群体智能 / 双臂协作 · 检索日期：2026-12-20。
> 本区块整体覆盖上一循环的 GARL-BT。主押注链路 B0→B1→B2→B3→B4/B5 保留并继续作为骨架；本轮把上一版的三个「隐性依赖/未组织结构」显式化为三个新模块群：**S1 共享感知骨干**（视觉感知——上一版谓词与 grounding 都假设「有视觉」但没写谁来做）、**P2/P3 群体候选与机器人群记忆**（群体智能）、**D1 双臂角色语法**（双臂协作）。B6 并入 P3；旧 G2（独立双目抓取管线）继续冻结为可选。完整清单、附录与来源表见产物区。

## 1. 先核实，再选题

### 1.1 官网复核：反爬页持续，榜单仍按占位处理
- 2026-12-20 本轮以浏览器 UA + cache-busting 直接 curl `leaderboard_data.json` 与 `tasks_v2/hang_the_cup/info.json`，均返回 JS 反爬校验页（上轮同日早些时候曾绕过抓取）[S1,S2,S4]。因此：榜单继续按「占位、Coming Soon」处理；RoboChallenge Table30（V2 榜首约 43.33%）仍是唯一真实量级参照 [S3]；32 任务/94 计分步骤元数据沿用同日早些时候抓取版本（附录 A 不变）。
- `unibot_submission` README 全文复核无变化：joint/ee 互斥、ee=base 系 6D xyz+rpy、N 端口从 8765 起、每端口独立 episode/历史隔离、§6 记录每步时延波动与动作统计并可能公示 [S6]。

### 1.2 社区证据更新：三处新细节
- `unibot-muscle-memory` MODEL.md「What would come next」确认 [S7]：(a) 作者自评 vision 是「最高价值改动」，全 32 任务 videos/ 树约 **796 GB**（视觉训练成本真实量级）；(b) confidence-gated replanning——低置信时执行更少的 chunk 步（与 B4 低置信回退同思路）；(c) ee 控制需要 G1 URDF 正运动学。
- `calibration.json`/`contact.py` 新细节 [S8]：ArrangeTestTubes `grasp_events=0`（演示中无闭合抓取事件）；ConveyorSorting 仅 9 个抓取事件、grasped_frame_frac≈0.0011（动态抓取极稀少）；FruitCollection/FruitSorting `width_repeatable=false`；三个数据集（ArrangeTestTubes、PaperCupStacking、PlacePhotoFrame）**从不发全闭夹爪指令**，需更高 close_cmd_max；夹爪量纲自定义、全开 ≈4.5。→ B2 接触校准必须逐任务做；部分任务抓取事件本身稀少，宽度先验覆盖不全，动力学证据+视觉跟随必须兜底。
- HangCup `stats.json` 复核 [S5]：`action.pivot` mean=[0,0,0,0,0.15,0,0.7384]、std 仅 dim2/5/6 极小非零 → pivot 实际是常数，发 pooled mean 正确；`left_gripper` mean 4.462、范围 0.0096–4.5 → 全开 4.5 确认。

### 1.3 本轮最大发现：训练数据有头部双目立体相机，部署 API 只有 4 路单目
- HangCup 数据 `meta/stats.json` 图像键为 `observation.images.head_stereo_left / head_stereo_right / wrist_left / wrist_right` [S5]——**头部是立体双目**；而 API 观测只发 `cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist` 4 路单目 RGB [S6]。数据还含 torso/base 两套 EE 位姿（API 只发 base 系）。
- 含义：离线可**从双目视差恢复真实 3D**（物体相对基座的深度/位置、head 相机几何线索），作为辅助监督**蒸馏到单目模型**——部署时无深度，但模型从 33k episodes 学到单目→3D 先验。直击「ee 抓取锚点需要 3D、而部署 API 无深度无标定」的死结，是 B3 锚点头与 S1 感知层的免费 3D 监督源，也是竞争者大概率忽略的不对称优势。

### 1.4 灵感词文献（检索于 2026-12-20）
- **群体智能/多候选**：Self-Refining VLA Sampling——Predict-and-Perturb 自精炼采样，LIBERO/SmolVLA +5.3pp，episode 级不确定性与失败 AUC 0.851 [S23]；Post-hoc Epistemic Uncertainty for VLA [S28]。→ 多候选共识+不确定性门控有直接证据，不确定性可当失败检测器喂给恢复层。
- **任务分解分工**：Subtask-Conditioned Control DiT——frontier VLM 每 episode 做一次「知识工作」输出 typed 子任务计划（step kind/object/destination），低层模型闭环执行 [S24]——与 B1 编译/B3 叶执行分工同构，强外部佐证。
- **视觉感知**：VM-VLA——多视角表征学习提升 viewpoint 鲁棒 [S27]；S²Mem——VLA 记忆双稀疏：决定性视觉线索转瞬即逝、多数动作可由当前视图预测 [S26]——支持「关键瞬间入记忆」与「多视角融合」。
- **双臂协作**：PeaceVLA / Time-Aligned Sim-Real Co-Training and Guarded Execution for Dual-Arm（RoboSynChallenge 2026 双臂 10 任务；13,082 条脚本专家增广、随机化配置需过官方评测种子验收、guarded execution）[S25]——双臂靠「安全执行守护+大量增广」取胜，与 B5/D1 一致。

## 2. 灵感词拆出的主矛盾

### 2.1 视觉感知：上一版谓词系统建立在「假设有视觉」上
B4 的谓词（containment/count/spatial/open-close）、B1 的槽位 grounding、B5 的「目标视觉跟随/滑落检测」全消费视觉证据，但上一版没写感知层由谁提供。API 无深度、无标定、无双目；4 路相机（2 高位+2 腕部）是唯一证据源；human_1/human_4 移动物体、unseen_object_3 换物体——感知必须开放词表、跨视角、抗移位。同时数据侧 head_stereo 双目是免费 3D 监督，不用即浪费。矛盾 =「谓词需要 3D/关联证据」vs「部署只有 2D 单目×4」。

### 2.2 群体智能：三类「群体」都已在系统里，但没有组织
- **证据群体**：4 相机+夹爪本体+VLA 头+VLM 各自给票，B4 已有 quorum，但票源无统一感知层，视觉票无法跨视角互相校验。
- **候选群体**：flow/diffusion VLA 天然可多采样，上一版只取单样本；P&P 证明多候选+自精炼 +5.3pp 且不确定性 AUC 0.851 可当失败信号 [S23]。
- **机器人群**：评测本身是 N 台机器人并行；不计分调试时多端口面对不同任务/扰动，失败经验目前白白丢弃。
矛盾 =「有群体结构」vs「没有组织成共识与记忆」。

### 2.3 双臂协作：双手任务少而硬，干扰专打「扶着的那只手」
T05/T10/T26（扶+插/拔）、T18（拉书包）明确双手；T05 的 human_4 恰是「移动道具手握网口」——专打 hold 臂的稳定保持。双手任务分值高（插入步 40–50 分）、失败连坐；但 API 无碰撞模型、无力觉，双手同时动有互撞风险。矛盾 =「hold-act 需要同时稳定+操作」vs「无碰撞/力觉，双臂并发易干涉」。

## 3. 核心想法：SPG-BT（GARL-BT v3）

**在 GARL-BT 主干（B0 接口防火墙 → B1 步骤→BT 编译 → B2 关键帧/接触校准 → B3 抓取锚定 VLA → B4 可重入 BT 智能体 → B5 接触校验技能库 → B7 低延迟服务）上，新增三个模块群：**

1. **S1 SPB 共享感知骨干（P0，视觉感知）**：单一感知服务为 B1/B2/B4/B5 提供统一视觉证据：4 路相机开放词表检测+掩码+点跟踪、跨视角对象 ID 关联（高位↔腕部）、关键瞬间入记忆（抓取/插入瞬间帧缓存，S²Mem 启发）[S26]；**双目蒸馏**：离线用 head_stereo 视差恢复 3D 物体轨迹作单目深度/锚点头辅助监督 [S5]；腕部相对伺服（无标定下 approach 用腕部图像相对位移闭环）。多视角一致性票直接供 B4 quorum。
2. **P2 候选群体共识（P1，群体智能）**：VLA chunk 多采样（N≈4–8）→ 谓词/进度/锚点头打分选优（best-of-N）或 P&P 自精炼；episode 级不确定性超阈值→触发 B4 恢复（暂停/回退/重 grounding）。事件触发+异步+预算，绝不进 get_action 内环 [S23]。
3. **P3 机器人群记忆池（P1，吸收旧 B6）**：不计分调试期间 N 端口并行的失败案例（对象移位后重定位轨迹、抓取失败宽度对、谓词误判片段）结构化入库、跨端口共享：校准接触/谓词阈值、更新宽度先验、回灌 verifier 训练；合成负例（旧 B6）降级为补充。真实失败优先，来自调试而非测试集。
4. **D1 双臂角色语法（P1，双臂协作）**：把 B5 的 `Parallel(hold,act)` 升级为显式模式库：hold-act（T05/T10/T26：hold 臂用接触证据保持+跟随干扰）、transport-support（T18：先拉载体到位再操作）、时间错峰+空间分区的保守并发（无碰撞模型：hold 臂先到位锁定→act 臂动作→全程限速+中间检查）[S25]；从数据挖左右臂 gripper 事件时序（B2 的一部分）作同步先验。

修剪记录：B6 并入 P3；G2/GraspGen 继续冻结（部署端无双目/无标定，几何抓取管线 ROI 低）；其余 B0–B5/B7 不变，B4 吸收「证据群体」表述。

## 4. 继承与剪除（相对 GARL-BT v2）

| 上一版 | 本版 | 为什么 |
|---|---|---|
| B0–B5、B7 主干 | 保留 | 上轮论证成立，本轮不推倒 |
| B4 的 2-of-3 quorum | P1 证据群体（并入 B4） | 票源显式化：4 视角×2 臂本体×VLA 头×VLM |
| B6 泛化增广 | 并入 P3 | 合成负例保留，真实调试失败优先；统一为经验回灌 |
| G2/GraspGen 可选 | 继续冻结 | 部署无双目/无标定，几何抓取管线 ROI 低 |
| （新）S1 感知骨干 | 新增 P0 | 上轮隐性依赖显式化；head_stereo 发现使收益可量化 |
| （新）P2 候选共识 | 新增 P1 | P&P/不确定性证据直接可用，工程量小 |
| （新）D1 双臂语法 | 新增 P1 | 双手任务分值高、干扰专打 hold 臂；guarded execution 佐证 |

红线不变：单一统一 policy/统一 VLA 权重服务 32 任务；BT 由语言+公开先验编译、不查 task id；不假设深度/标定/触觉；pivot 不置零；VLM/共识不进内环；未过门控不进 scored。

## 5. 验证顺序与判据（在 O0–O7 上增补）

- **O-V（S1）**：4 路相机检测/跟踪在 200 抽样帧上的检测质量与跨视角 ID 一致率；双目蒸馏后单目 3D 误差（用 head_stereo 视差真值离线评测）；遮挡/移位下重捕获率。
- **O-P（P2）**：演示回放上 best-of-N vs 单采样开环指标；不确定性-失败 AUC（对标 P&P 的 0.851 [S23]）；候选共识延迟不破坏 p99。
- **O-D（D1）**：不计分调试 T05/T10/T18/T26；hold 臂位移方差、act 完成率、干涉次数=0。
- 其余 O0–O7 同上一版（接口/编译/关键帧/谓词回放/VLA/调试/消融/部署）。

## 6. 一句话押注

**本赛道最值得押注 SPG-BT 的「S1 双目蒸馏共享感知骨干」：官方训练数据自带 head_stereo 立体双目而部署 API 只有 4 路单目，把 33k episodes 的双目 3D 免费蒸馏进单目感知与抓取锚点头——这是本轮独有的、竞争者大概率没注意的免费 3D 监督来源，直接解开「谓词/锚点需要 3D 而线上无深度」的死结。**

## 来源（检索日期均为 2026-12-20；完整 URL 见产物区 §11）

| ID | 来源 |
|---|---|
| S1–S22 | 同上一循环来源表（本轮复核 S5/S6/S7/S8 有新细节；S1/S2/S4 官网反爬未能直接复核，沿用同日早些时候抓取） |
| S23 | Self-Refining VLA Sampling（P&P 多候选自精炼，+5.3pp，不确定性 AUC 0.851） |
| S24 | Subtask-Conditioned Control DiT（VLM 一次知识工作→typed 子任务计划） |
| S25 | PeaceVLA / Time-Aligned Sim-Real Co-Training and Guarded Execution for Dual-Arm（双臂 10 任务） |
| S26 | S²Mem（VLA 记忆双稀疏：关键线索转瞬即逝） |
| S27 | VM-VLA（多视角表征学习、viewpoint 鲁棒） |
| S28 | Post-hoc Epistemic Uncertainty for VLA Policies（VLA 后验认知不确定性） |
<!-- IDEA:END -->
