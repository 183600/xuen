# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（UniBot-V1 挑战赛 · G1 桌面泛化操作）· 灵感循环轮 2

**本轮随机灵感词**：移动底盘、指标体系、快速原型

## 0. 赛事核实与事实更新（检索日期 2026-12-04）

### 0.1 新增事实（本轮检索，编号接轮 1 的 F1-F10）

| # | 事实 | 来源 | 备注 |
|---|---|---|---|
| F11 | **`action.pivot` `[7]` 是 shared 动作键**：无论 control_space 选 joint 还是 ee，每次 get_action **都必须返回**，评测器执行之；官方描述为 "Lower-body / pivot target" | unibot_submission README §3（raw 抓取全文核实） | **「移动底盘」的接口入口真实存在**，这是本轮最重要发现 |
| F12 | G1_Dex1 数据集特征维度全表：state 侧含 lower_body[15]、left_leg[6]、right_leg[6]、waist_state_joint[3]、state_torso[6]、state_d435[6]、ee_pose_gripper_{base,torso}[6]、recomputed_ee_valid；action 侧另含 pivot[7]、base_command[4]、waist_action_joint[3]、action_torso[6]、gripper_controls[4] | HF datasets-server /info + /first-rows API（G1_Dex1_HangCup） | **lower_body[15] = 左腿6 + 右腿6 + 腰3**（维度精确对上） |
| F13 | 数据证据（HangCup + OrganizeBookshelf 双任务抽查）：`action.pivot` 恒为 `[0,0,0, 0, 0.15, 0, 0.74]`；`pivot[6]=0.74 与 base_command[3] 相同`（躯干高度量纲，m），`pivot[4]=0.15`（前倾角量纲，rad）；而 `waist_action_joint` 在数据中随操作**微动**（yaw 0.155→0.173 等，±0.02~0.05 rad） | HF datasets-server /rows API 两数据集多偏移抽样 | pivot 是**躯干位姿类高层指令**且在演示中恒定；腰部真实微动但不可在线直接命令 |
| F14 | `action.base_command[4]`（行走底盘指令）存在于数据集，但**评测 API 动作目录无对应键**——底盘行走被赛制排除 | F11 动作目录 vs F12 数据特征交叉比对 | 「移动底盘」只能落在**躯干/腰**这一层，不能落在轮式/步行底盘 |
| F15 | 官方 ExamplePolicy 参考实现返回**全零动作 chunk**（含全零 pivot） | unibot_submission README §4 代码示例 | 与 F13 数据常量 `[0,0,0,0,0.15,0,0.74]` **不一致**——照抄官方模板的参赛者可能集体踩坑（若评测器执行 pivot） |
| F16 | unitreerobotics 名下 G1_Dex1_* 数据集共 100 个（含 sim 与 DiverseManip 系列），官方 32 任务为其子集；含 WBT（全身遥操作） Washing Machine 数据集 | HF API /datasets?author=unitreerobotics | 任务分层素材；WBT 暗示官方有全身移动操作管线（前瞻观察项） |
| F17 | 榜单复核：仍「Coming Soon」，综合排序口径为 "ranked by average success rate and step score, filterable by user, model and task" | leaderboard.html 渲染页（本轮重抓） | F2 维持；**综合公式（成功率与步骤分的权重）未知**——指标体系创新的直接输入缺口 |

### 0.2 战略态势（轮 1 结论的保持与更新）

轮 1 四瓶颈（长尾偏科、步骤分激励、延迟可信度、贫观测无触觉兜底）全部维持。本轮「移动底盘」灵感词催生第五瓶颈：**⑤下身自由度的处理是接口级的集体盲区**——官方模板教全零、数据里是 0.74m+0.15rad 常量、评测器必收必执行，三方信息从未在同一处被对照。F17 的「综合排序公式未知」则意味着指标体系必须做**双目标对冲**而非单目标优化。

## 1. 修剪记录（本轮：无剪除，一轮结构性继承）

轮 1 已完成大清理（剪 1611/1612、降级 1610、收编 1609）。本轮三个灵感词全部为**增量深化**，不做剪除；仅做两处**合并声明**：
- IP-B1613 吸收「动作统计规律整形」子项（F4/§6 的 well-formed 要求 → 输出限幅/平滑 CI 断言），与 IP-B1615 的机构整形共用一套 chunk 后处理管道；
- IP-B1615 的兜底层扩展为两级：G_0（通用构型）之下再挂「骨架回放兜底」（数据先验，见 2.3 快速原型产物），使失败模式的最后防线从「乱试」变为「回放已知成功轨迹」。

## 2. 三个灵感词的映射（直觉 → 严格转译）

### 2.1 移动底盘 → 「躯干即底盘」：pivot 合规 + 躯干微动补偿（最大意外发现）

底盘行走被赛制排除（F14），但转译链条完整：**评测必收 pivot[7]（F11）→ 数据证明合法 pivot 是 0.74m/0.15rad 常量而非零（F13）→ 官方模板教全零（F15）→ 全零与数据的差异可能触发下身控制器异常**。由此三层递进：
1. **防守层（零成本免费期权）**：输出数据常量 pivot 而非全零。成本≈一行代码，收益依赖评测器行为（不可在线验证，但「与训练数据一致」在分布意义上严格优于「全零」）；
2. **补偿层（低风险纯增益）**：lower_body[15] 在线观测可得（F3/F12）。腰部微摆 = 头部相机与 base 系之间**时变外参漂移**——用 lower_body 做前向运动学补偿，提升立体深度重建与 EE 控制精度；这是「移动底盘」的观测侧正确用法（把躯干微动当里程计漂移补偿）；
3. **探索层（高风险，默认关闭）**：pivot 非零控制（躯干升降/前倾/偏航）扩展工作空间 + 主动视觉。数据无「下身运动+操作」演示（F13 pivot 恒定），学不出协调，且有失稳摔倒风险（评测中断=任务失败）——必须仿真先行、真机单步验证后才考虑开启。

### 2.2 指标体系 → 分数分解树 + 边际分数成本（把「评分」变成可优化的对象）

F9（得分点分步给分）+ F17（成功率×步骤分综合排序、权重未知）联合推出：参赛者真正的优化对象是一个**未知的双目标函数在 32×得分点粒度上的分解**。创新：把官方指标逆向工程为内部代理指标树——
- **失败模式分桶**：每个失败 episode 记录「最后达成的得分点」，得 32 任务 × m 得分点的失败矩阵；迭代优先级 = Δ分数潜力 ÷ 修复成本，而非「哪个任务最难」；
- **边际分数成本曲线**：每个模块（伪触觉/构型库/干扰调度）给出（期望Δ分, 真机时段消耗, 方差风险）三元组，真机时段只在 L0-L2 证据全过且失败模式无法离线复现时消耗；
- **安全降级设计**：对完成概率低的回合，主动锁定已达成得分点后安全收手（避免甩飞导致后续得分点全灭）——做成可配置开关，对冲 F17 综合公式未知的风险。

### 2.3 快速原型 → 评测镜像三级火箭 + MVP 骨架回退（基础设施即创新）

真机时段稀缺（预约制）+ 官方已提供 example_env 桩（README §5）+ 数据集与评测观测同构（F7/F8）——三者拼起来就是一个完整的离线评测镜像。创新：
- **L0 数据回放 / L1 官方桩 / L2 仿真 / L3 真机** 四级证据门槛，任何模块必须逐级通过才消耗更贵的一级；
- **提交前 CI 检查单**：接口字段校验、延迟 p99<0.9B、状态隔离断言、全零基线逐位一致性、动作统计白名单（F4 的 well-formed 要求变成自检断言）；
- **MVP 骨架回退（新想法）**：从 32k episodes 中按任务聚类提取 2-3 条成功动作骨架（approach→pregrasp→grasp→lift→transport→place 关键帧序列），作为策略的最终兜底——路由低置信 + 视觉场景与训练分布匹配时回放骨架。**第 0 周即可拥有一个可上真机的提交**（纯检索+轨迹跟踪，零训练），先拿保底分再谈模型；泛化场景下骨架误触发由「路由置信度 × 场景相似度」双门控把守。

### 一句话动机

三个灵感词分别命中：一个被官方模板亲手埋下、所有对手都可能踩的接口暗坑（pivot 全零 vs 数据常量）；一个把盲目的「修任务」变成有成本收益纪律的「修得分点」（指标体系）；一个让真机时段稀缺的赛制下迭代速度不被锁死（评测镜像+MVP）。

## 3. 新主线直觉与动机

### 3.1 IP-B1617：躯干-腰微底盘三层栈（TrunkPivotStack）

直觉见 2.1。防守层与补偿层合计 ≤0.5 人日、零真机消耗；探索层单列观察项（PivotExplore），不进主线承诺。与 IP-B1614 协同：躯干补偿直接改善立体深度质量（相机外参更准）；与 IP-B1613 协同：lower_body 是第 11 个观测键，声明它有传输成本，需进延迟预算核算。

### 3.2 IP-B1618：分数分解与边际分数成本体系（ScoreDecomposition）

直觉见 2.2。它是「元创新」——不直接加分数，而是决定所有其他创新的资源分配顺序。产物是三张表：失败模式矩阵（真机/仿真回填）、模块 Δ分-成本三元组表（每轮更新）、真机时段预算账本。

### 3.3 IP-B1619：评测镜像三级火箭（EvalMirror）

直觉见 2.3。两级产出：短期是 CI 检查单（防止接口级送分失误，与 1617 防守层互补）；中期是 MVP 骨架回退（第一个可上真机的完整策略，也是所有 A/B 实验的共同基线）。骨架提取本身是纯数据工程（LeRobot parquet + 聚类），一周内可完成。

## 4. 风险表（新增主线级）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R-C8 | pivot 语义未知，非数据常量值可能触发下身异常/摔倒 | 防守层只用数据常量；探索层默认关闭；仿真验证 + 真机单步试探后才评估开启 |
| R-C9 | 全零 pivot 行为未知（官方模板本身如此） | 用 example_env 桩验证其对 pivot 的校验逻辑；首轮真机提交一律用数据常量 |
| R-C10 | 骨架回退在泛化场景（移位/未见物/干扰）误触发，回放错位轨迹 | 路由置信度 × 视觉相似度双门控；回放首步后校验跟踪残差，超阈立即切回 VLA |
| R-C11 | 综合排序公式未知导致成功率/步骤分权重押错 | 双目标对冲 + 安全降级做成配置开关；榜单发布后立即拟合权重 |
| R-C12 | lower_body 声明增加传输与解析开销，侵蚀延迟预算 | 计入 E3 压测；若超预算，降频采样（obs_delta_indices 历史堆叠仅需单帧） |

## 5. 实验设计（增量）

- **E0（新增）MVP 骨架提取与回放**：32 数据集聚类提骨架 → L0 回放器开环一致性（动作与数据重放误差）+ L1 桩闭环冒烟；指标：骨架覆盖 32/32 任务、开环重放均误差 < 数据集动作步长、L1 桩全程无 ACTION REJECTED。
- **E1（继承+扩展）**：伪触觉校准协议不变；新增 lower_body 躯干补偿消融（立体深度误差 with/without 补偿）。
- **E2（继承）**：仿真 A/B 不变；新增 pivot 探索层的安全边界测试（躯干指令幅值扫描，找失稳阈值）。
- **E3（继承+扩展）**：接口压测不变；新增第 11 观测键（lower_body）与动作统计白名单断言。
- **E4（新增）pivot 桩行为验证**：example_env 对全零/常量/越界 pivot 的处理差异，输出行为对照表。

## 6. 创新点清单状态（持续迭代表，本轮：新增 3 主线、合并 2 处、探索项 1）

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1617 躯干-腰微底盘三层栈 | F11/F13/F15：pivot 集体盲区 + 躯干微动外参漂移 | 从「忽略下身」到「合规常量+运动学补偿+可选探索」 | 高（防守/补偿）/低（探索） | 0.5 人日 | ①pivot 常量 ②lower_body 声明 ③FK 补偿 ④探索项隔离 | R-C8/9/12 | **新增·主线** |
| IP-B1618 分数分解与边际成本体系 | F9/F17：评分粒度+综合公式未知 | 从「修任务」到「修得分点×成本纪律」 | 高 | 0.5 人日 | ①失败矩阵 ②Δ分-成本表 ③时段账本 | R-C11 | **新增·主线** |
| IP-B1619 评测镜像三级火箭 | 真机稀缺+官方桩+数据同构 | 从「直接上真机试」到「四级证据门槛+MVP 保底」 | 高 | 1 人日 | ①CI 检查单 ②骨架提取 ③回放器 ④MVP | R-C10 | **新增·主线** |
| IP-B1613 延迟确定性服务层 | （继承） | +动作统计白名单断言 | 高 | 已计 | 合并机构整形管道 | R-C4 | 深化 |
| IP-B1614 立体-本体伪触觉栈 | （继承） | +躯干补偿改善立体质量 | 中-高 | 已计 | 吸收 1617 补偿层输出 | R-C1/2 | 深化 |
| IP-B1615 软机构库 | （继承） | +两级兜底（G_0→骨架回放） | 中 | 已计 | 骨架回退挂接 | R-C3/10 | 深化 |
| IP-B1616 人因多样性引擎 | （继承） | 不变 | 中 | 已计 | - | R-C5 | 保留 |
| IP-B1610 离线因果审计 | （继承） | 不变 | 高 | 已计 | - | - | 保留 |
| PivotExplore 躯干主动控制 | 工作空间/主动视觉扩展 | 数据无演示支撑，纯仿真先行 | 低 | 待估 | E2 安全边界→单步真机 | R-C8 | **观察项·默认关闭** |
| IP-B1611/1612 | - | - | - | - | - | - | 剪除（轮 1） |

## 7. 来源清单（本轮新增，检索日期 2026-12-04）

1. unibot_submission README 全文（raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md）——F11/F14/F15、§6 动作统计条款
2. HF datasets-server /info 与 /first-rows（dataset=unitreerobotics/G1_Dex1_HangCup）——F12 特征维度全表
3. HF datasets-server /rows（G1_Dex1_HangCup offset=100/3000；G1_Dex1_OrganizeBookshelf offset=0/3000）——F13 pivot 恒定与腰部微动证据
4. HF API /datasets?author=unitreerobotics&search=G1_Dex1——F16 的 100 数据集清单
5. leaderboard.html 重抓——F17 综合排序口径
6. 轮 1 来源 1-11 全部继承

## 8. 本轮最大风险（一句话）

最大风险：pivot 的评测器侧行为不可在线验证——防守层（数据常量）的收益依赖「评测器真的执行 pivot」这一无法本地证伪的假设，须把 E4 桩验证 + 首轮真机对照设计成最小可证伪实验。

## 9. 押注结论（一句话）

当前最值得押注的创新点：**IP-B1617 防守+补偿层**——用一行代码避开官方模板亲手埋下的 pivot 全零暗坑、用 lower_body 运动学补偿白捡立体深度精度，合计 ≤0.5 人日零真机消耗，是期望值/成本比压倒性占优的免费期权（主仓位仍维持轮 1 押注的 IP-B1614 伪触觉栈）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-C2 产物：UB-P-LPS v2（Latency-deterministic Pseudo-haptic Soft-mechanism system + TrunkPivot / ScoreDecomposition / EvalMirror）

> 承接 UB-B16-C1。本轮新增三主线：**IP-B1617 躯干-腰微底盘三层栈**（移动底盘的严格转译）、**IP-B1618 分数分解与边际成本体系**（指标体系）、**IP-B1619 评测镜像三级火箭 + MVP 骨架回退**（快速原型）。四条既有主线（1613/1614/1615/1616）深化合并。全部新增设计以本轮 raw 抓取的 unibot_submission README 全文与 HF datasets-server 实测数据为证据基线（检索日期 2026-12-04）。

## 0. 事实底座 v2（新增 F11-F17，F1-F10 继承轮 1）

| # | 事实 | 来源 | 对设计的影响 |
|---|---|---|---|
| F11 | action.pivot[7] 为 shared 动作键，必返回、评测器执行；描述 "Lower-body / pivot target" | unibot_submission README §3 | 下身目标在线可控（语义待定标） |
| F12 | lower_body[15]=左腿6+右腿6+腰3；数据集另有 waist_state_joint[3]、state_torso[6]、state_d435[6]、ee_pose_gripper_{base,torso}[6]、base_command[4]、recomputed_ee_valid | HF datasets-server /info+rows 实测 | 躯干 FK 补偿的观测基础 |
| F13 | pivot 恒为 [0,0,0,0,0.15,0,0.74]（HangCup+OrganizeBookshelf 双任务多偏移抽查）；pivot[6]=0.74=base_command[3]（高度量纲 m）；pivot[4]=0.15（前倾 rad）；waist_action_joint 随操作微动 ±0.02~0.05 rad | 同上 | pivot 合法常量≠0；腰部微动真实存在 |
| F14 | base_command（行走）不在评测动作目录 | F11 目录 vs F12 特征交叉 | 底盘行走被赛制排除 |
| F15 | ExamplePolicy 参考实现返回全零 chunk（含 pivot） | README §4 代码 | 官方模板与数据常量不一致的集体暗坑 |
| F16 | G1_Dex1_* 共 100 数据集，32 任务为其子集；含 WBT 全身遥操作数据 | HF API | 任务分层素材；移动操作前瞻观察项 |
| F17 | 榜单综合排序 "average success rate and step score"，权重未知；仍 Coming Soon | leaderboard.html 重抓 | 双目标对冲设计 |

**评测形态→设计约束直译表 v2（增量行）**：

| 评测事实 | 设计约束 | 对应模块 |
|---|---|---|
| F11 pivot 必收必执行 | pivot 输出必须有依据，不可拍脑袋置零 | IP-B1617 防守层 |
| F13 数据 pivot 常量 | 合法值已知：[0,0,0,0,0.15,0,0.74] | IP-B1617 防守层 |
| F12 lower_body 可选观测 | 躯干 FK 补偿免费可得（+1 观测键成本） | IP-B1617 补偿层 |
| F15 官方模板全零 | CI 必查「pivot ≠ 全零」防抄模板失误 | IP-B1619 CI |
| F9+F17 评分粒度+权重未知 | 失败分桶+双目标对冲 | IP-B1618 |
| 真机预约稀缺 | 四级证据门槛+MVP 保底 | IP-B1619 |

## 1. IP-B1617：躯干-腰微底盘三层栈（TrunkPivotStack）

### 1.1 防守层（默认开启，一行代码）

```
PIVOT_CONST = np.array([0.0, 0.0, 0.0, 0.0, 0.15, 0.0, 0.74], dtype=np.float32)
# 依据：F13 双任务抽查恒定值；与 base_command[3]=0.74（躯干高度）及
# state_torso 姿态分量自洽。输出该常量而非全零（F15 暗坑规避）。
# 诚实边界：pivot 逐维语义（Δx,Δy,Δyaw,?,pitch,roll,height）为量纲推断，
# 待 E4 桩验证 + 真机单步对照定标；在语义定标前只用整段常量，不拼装。
```

### 1.2 补偿层（默认开启，≤0.1ms CPU）

躯干微动（腰 yaw/roll/pitch ±0.02~0.05 rad，F13）使头部相机系相对 base 系产生时变外参。立体深度在相机系测量，EE 控制在 base 系——不补偿则深度→base 投影有系统性漂移。

```
Algorithm TrunkCompensation(lower_body_t, camera_extrinsic_static):
  # lower_body[15] = [L_leg(6), R_leg(6), waist(3)]（F12 维度证实）
  q_waist ← lower_body[12:15]
  # 躯干位姿前向运动学（G1 躯干链：waist 3-DoF）：
  T_torso_base ← FK_waist(q_waist)          # 3×3 旋转 + 平移，查表/解析
  # 头部双目相机刚连躯干：静态外参 T_cam_torso 由数据集标定值先验
  T_cam_base(t) ← T_torso_base(q_waist_t) · T_cam_torso
  # 对 IP-B1614 的稀疏深度 Z_s（相机系）做系间变换：
  Z_base ← T_cam_base(t) ⊕ Z_s              # 点级变换，N≤120 点，<0.1ms
  # 同时对 EE 目标做逆向补偿（目标在 base 系 → 相机系投影一致）：
  target_cam ← T_cam_base(t)⁻¹ ⊕ target_base
  return Z_base, target_cam
校准来源：state_torso[6]（躯干位姿真值）+ waist_state_joint[3] 在 32k episodes
上回归 FK 参数（最小二乘，离线一次性）；残差 >2σ 的 episode 剔除。
```

### 1.3 探索层（PivotExplore，默认关闭，观察项）

数据无「下身运动+操作」演示（F13），学不出协调 → 不训练、只测边界：
- E2 仿真中扫描躯干指令幅值（pitch∈[0,0.3]rad、height∈[0.70,0.78]m），找失稳阈值与工作空间增益曲线；
- 仅当「某任务族在通用躯干位姿下物理不可达」时才对该族评估开启，且需真机单步验证通过；
- 摔倒=评测中断=该回合归零，故默认关闭是唯一理性选择。

**改进动机**：全市场方案都从官方模板出发（F15），大概率集体输出全零 pivot、集体忽略躯干微动——这是一个不依赖任何榜单情报、纯靠公开材料交叉比对发现的**免费分**。

## 2. IP-B1618：分数分解与边际分数成本体系（ScoreDecomposition）

### 2.1 分数分解模型

```
设任务 t ∈ {1..32}，得分点序列 (s_t1..s_tm_t)，权重 w_ti，Σ_i w_ti = 100（F9）
步骤分_t = Σ_i w_ti · 1{点 i 达成}；  成功率_t = 1{任务完成}
榜单综合 S = f( (1/32)Σ_t 成功率_t , (1/32)Σ_t 步骤分_t/100 )，f 权重未知（F17）
内部代理：期望分 E[S] ≈ (1/32)Σ_t Σ_i w_ti · P_i(t)
其中 P_i(t) = P(点 i 达成 | 前序点达成) —— 由失败模式矩阵估计
```

### 2.2 失败模式矩阵与迭代优先级

```
M[t, i] = # episodes of task t whose last achieved score point = i  （真机/仿真回填）
迭代优先级:  i* = argmax_{t,i}  w_ti · ΔP_i(t) / C_fix(t,i)
  ΔP_i(t): 修复该失败模式后 P_i 的估计增量（E1/E2 证据）
  C_fix:   修复成本（人日 + GPU 时 + 是否需真机时段）
纪律：每轮迭代只做 top-3 优先级项；「哪个任务最难」不是有效排序依据，
「哪个得分点 × 修复成本最低」才是。
```

### 2.3 边际真机时段账本

```
真机时段预算 B_week（预约制，次数有限）：
消耗门槛（同时满足才允许预约）：
  ① L0 数据回放通过（开环一致性）
  ② L1 官方桩通过（接口/延迟/隔离断言）
  ③ L2 仿真通过（该改动在其目标失败模式上有净正效应）
  ④ 该失败模式无法在 L0-L2 复现（真机信息增益 > 0）
每次真机回填 → 更新 M 与 ΔP 校准 → 重排优先级
```

### 2.4 安全降级与双目标对冲（R-C11 对冲）

```
switch(gate_mode):
  case "success_first":   # 假设 f 以成功率为主
      低完成概率回合 → 保守执行（慢速、大幅安全边距），绝不冒险甩掷
  case "step_first":      # 假设 f 含独立步骤分权重
      P(完成) < p* 时 → 锁定已达成得分点后安全收手（放稳、撤手、停）
  判定：榜单发布后用少量真机数据拟合 f 的权重，再固化 gate_mode。
  默认 success_first（与任务描述口径一致）。
```

**改进动机**：把「创新点值多少钱」变成可计算的对象——1614/1615/1616/1617 每个模块都要在 Δ分-成本三元组表里领工资，领不到的模块降级或剪除。

## 3. IP-B1619：评测镜像三级火箭（EvalMirror）

### 3.1 四级证据门槛

```
L0 数据回放（分钟级/配置）：
  LeRobot parquet → 按评测 schema 生成 obs dict → policy(obs) vs dataset action
  开环一致性误差 = 骨架/策略输出与专家动作的步间偏差（BC 代理指标）
L1 官方桩（分钟级）：
  example_env.py + run_client.py：接口字段、token 双处携带、chunk 形状、
  延迟分布、状态隔离、ACTION REJECTED=0（README §5 全流程）
L2 仿真（小时级）：
  G1 MuJoCo/Isaac 桌面场景：泛化网格（位置×物体×干扰）上的成功率 A/B
L3 真机（预约制）：
  按 2.3 账本门槛消耗
```

### 3.2 提交前 CI 检查单（L1 硬断言，任何提交前必须全绿）

```
CI-1  obs_delta_indices 键全部合法（§2 目录）且 offset ≤0 严格递增
CI-2  language 的 offset list == [0]（README 明文特例）
CI-3  image_resize 键 ⊆ obs_delta_indices 键（README 明文约束）
CI-4  get_action 返回含 meta.token + 全部 shared 键 + 所选空间双臂键
CI-5  所有 action 数组首维 == action_chunk_size
CI-6  pivot != 全零向量（防模板抄袭暗坑，F15）——本方案输出 F13 常量
CI-7  p99(D) < 0.9·B 且 σ(D) < 15ms（N=3 并发压测）
CI-8  状态隔离断言：双端口交叉 reset 后互相无泄漏（F6）
CI-9  动作统计白名单：幅值上界、步间增量上界、无高频振荡（F4/§6
      "well-formed, free of anomalous outliers" 的自检形式化）
CI-10 全开关关闭模式与纯基线逐位一致（回退单调性回归）
```

### 3.3 MVP 骨架提取与回放（第 0 周即可上真机的完整策略）

```
离线提取（一次性，纯数据工程）：
  for task t in 32:
    episodes ← G1_Dex1_{t} 成功 episodes（约 1000/任务，F7）
    以 EE 轨迹分段聚类（approach→pregrasp→grasp→lift→transport→place）
    取簇中心轨迹 + 分位带（±1σ）→ 骨架 B_t^(1..3)
    记录每骨架的抓取位姿分布与物体检测模板（首帧匹配用）
在线回放（作为 IP-B1615 兜底链的末级）：
  路由链：L 置信 ≥ τ_r → 构型族 G_k（VLA 主路）
         τ_r > conf ≥ τ_s 且场景相似度 sim(v, B_t 场景模板) ≥ τ_v
                            → 骨架回放（首帧定位 → 轨迹跟踪，跟踪残差超阈即弃）
         conf < τ_s 或 回放失配 → VLA 通用构型 G_0
  防御（R-C10）：骨架首步执行后校验 ‖s_ee − B_t[0]‖ < ε；物体模板匹配置信度
  低于阈值（未见物体/位置大移）立即切 VLA——泛化场景下骨架只做「场景确实
  像训练分布」时的保底，不做盲回放。
MVP 配置（第 0 周提交物）：
  骨架回放为主 + VLA 小模型为辅 + 1613 服务层 + 1617 防守层
  → 首轮真机时段即可拿到「保底基线分」，同时校准全部 CI 参数与延迟分布 D。
```

**改进动机**：预约制赛制下，「首个可上真机的东西」决定信息获取速度——MVP 让第一笔真机时段投资买到的是：基线分、延迟分布 D 的真值、评分行为样本、CI 参数校准，而非裸模型的风险验证。

## 4. 集成：UnibotPolicyWrapper v2（增量部分）

```python
class UnibotPolicy:
    PIVOT_CONST = np.array([0.,0.,0.,0.,0.15,0.,0.74], np.float32)   # 1617 防守层

    def __init__(self):
        # ... v2 新增/变更：
        self.trunk = TrunkCompensator(calib="fk_waist_reg.npz")   # 1617 补偿层
        self.ci = PreSubmissionCI()                                # 1619 CI-1..10
        self.fallback = SkeletonReplay("skeletons_32t/")           # 1619 MVP 兜底

    @property
    def metadata(self):
        md = super().metadata
        md["obs_delta_indices"]["observation.state.lower_body"] = [0]  # +1 键
        # CI-1..5 在构造期自检，不合法直接 raise（防部署期静默错误）
        self.ci.validate_metadata(md)
        return md

    def get_action(self, obs):
        lb = obs.get("observation.state.lower_body")               # [15]（F12）
        st = self.stacks.get(obs, trunk=self.trunk.feed(lb))       # 补偿后的 Z_base
        k, conf = self.mech.route(obs["observation.language"], st.scene)
        if conf < self.mech.tau_s and self.fallback.match(st.scene, obs_lang):
            chunk = self.fallback.replay(st)          # 骨架回放（MVP 兜底）
        else:
            chunk = self.backend.infer(obs, k, st.scalars)
        chunk = self.mech.shape(chunk, k, st)
        chunk = self.sched.scale(chunk, st)
        out = self._wrap_actions(chunk)
        out["action.pivot"] = np.tile(self.PIVOT_CONST, (self.T_a, 1))  # F11/F13
        self.ci.assert_actions(out, obs)                          # CI-4/5/6/9
        return out
```

## 5. 形式化与论证（本轮增量）

**命题 1（躯干补偿的误差缩减）** 设头部相机系到 base 系的静态外参误差为 δR, δt（未补偿），腰关节扰动 q̃ = q − q̄ 引起的外参时变项 T(q̃)。若 |δR| ≤ ε_r、|T(q̃) − I| ≤ ε_q，则未补偿的深度→base 投影误差上界为 ε_r·‖Z‖ + ε_q·‖Z‖；补偿后残余为标定残差 ε_c ≪ ε_q（F13 显示 q̃ 幅值 0.02–0.05 rad，桌面尺度 ‖Z‖≈0.6m 下 ε_q·‖Z‖ 量级为 12–30mm，而手眼标定残差 ε_c·‖Z‖ 可达 <2mm）。故补偿在抓取容差（典型 ±10mm）边缘任务上是净增益。∎

**命题 2（骨架回放的安全条件）** 骨架回放在回合内不造成状态恶化的充分条件：(i) 首帧物体定位置信度 ≥ τ_v；(ii) 首步跟踪残差 ‖s_ee(1) − B_t[1]‖ < ε_t；(iii) 回放期间任一步残差超阈即终止回放切 VLA。三条件均只依赖在线可观测信号（F3 观测目录），故可执行。∎

**诚实边界**：(i) 命题 1 的 ε_q 量级基于两数据集抽查，全 32 任务分布待 E1 全量统计；(ii) pivot 逐维语义是量纲推断（0.74m/0.15rad 自洽），E4+真机对照前不用于控制；(iii) F17 综合权重未知，gate_mode 默认保守。

## 6. 复杂度/延迟预算增量（B≈267ms @ T_a=8）

| 新增模块 | 耗时 | 备注 |
|---|---|---|
| 躯干 FK 补偿 | <0.1ms CPU | 3×3 变换 × ≤120 点 |
| lower_body 观测传输 | +~60B/步 | 可忽略（4 张 JPEG 才是大头） |
| 骨架匹配（仅低置信时） | 2-5ms CPU | 首帧模板匹配 + 相似度；高置信路径零开销 |
| CI 断言 | <0.5ms | 标量检查，不进热路径热点 |

延迟预算表其余行继承 v1（§5），p99 目标不变 <240ms。

## 7. 风险表 v2

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-C1..C7 | （继承 v1 全表） | 不变 | 不变 |
| R-C8 | pivot 非常量值致下身异常/摔倒 | 只用数据常量；探索层默认关闭；E2 扫边界 | 恒常量输出 |
| R-C9 | 全零 pivot 行为未知 | E4 桩对照 + 首轮真机 A/B（常量 vs 全零，各 1 回合） | 官方模板行为 |
| R-C10 | 骨架回放泛化失配 | 双门控+首步残差校验+单步即弃 | 纯 VLA G_0 |
| R-C11 | 综合权重未知 | 双目标对冲 + gate_mode 可配置 | success_first |
| R-C12 | lower_body 增观测成本 | E3 计入；obs_delta_indices 仅 [0] 单帧 | 撤键（补偿退化为静态外参） |

## 8. 实验设计 v2（E0/E4 新增，E1-E3 扩展）

- **E0 MVP 骨架**：32 任务骨架覆盖率 32/32；L0 开环重放误差 < 专家动作步间增量；L1 桩全程 ACTION REJECTED=0；骨架 vs 随机初始化 VLA 在 L2 仿真基线对比。
- **E1（+补偿消融）**：伪触觉指标继承（接触 AUC≥0.90、滑移 AUC≥0.85、误报≤1%/回合）；新增：躯干补偿 on/off 的深度投影误差对比（预期 −10mm 量级）与 32 任务 q̃ 全量分布统计。
- **E2（+pivot 边界）**：继承项不变；新增躯干指令幅值扫描（失稳阈值、工作空间增益曲线），输出 PivotExplore 的 go/no-go 报告。
- **E3（+CI 断言）**：继承 p50/p99/σ/隔离断言；新增 CI-9 动作统计白名单在 N=3 并发下的误报率（目标 0）。
- **E4 pivot 桩行为对照**：example_env 对 {全零, F13 常量, 越界} pivot 的校验与回显差异表；输出「评测器是否校验 pivot 取值」的结论，直接决定 R-C9 的真机 A/B 是否必要。
- **真机首战（L3）**：MVP（骨架+1613+1617 防守层）优先；同时段内若允许多配置，插入常量-vs-全零 pivot 单回合对照（R-C9 最小可证伪实验）。

## 9. 创新点清单状态 v2

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1617 TrunkPivotStack | F11/F13/F15 pivot 集体盲区+躯干微动 | 常量合规+FK 补偿+隔离探索 | 高 | 0.5 人日 | ①常量 ②+键 ③FK 回归 ④E4 | R-C8/9/12 | **新增·主线** |
| IP-B1618 ScoreDecomposition | F9/F17 评分粒度+权重未知 | 修得分点×成本纪律 vs 修任务 | 高 | 0.5 人日 | ①M 矩阵 ②优先级 ③账本 ④gate_mode | R-C11 | **新增·主线** |
| IP-B1619 EvalMirror | 预约稀缺+官方桩+数据同构 | 四级证据门槛+MVP 保底 | 高 | 1 人日 | ①CI-1..10 ②骨架 ③回放器 ④MVP | R-C10 | **新增·主线** |
| IP-B1613 延迟服务 | 继承 | +CI-9 动作白名单 | 高 | 已计 | 合并整形管道 | R-C4 | 深化 |
| IP-B1614 伪触觉栈 | 继承 | +躯干补偿输入 | 中-高 | 已计 | 补偿消融 | R-C1/2 | 深化 |
| IP-B1615 软机构库 | 继承 | +骨架末级兜底 | 中 | 已计 | 挂接 fallback 链 | R-C3 | 深化 |
| IP-B1616 人因多样性 | 继承 | 不变 | 中 | 已计 | - | R-C5 | 保留 |
| IP-B1610 离线因果审计 | 继承 | 不变 | 高 | 已计 | - | - | 保留 |
| PivotExplore | 工作空间/主动视觉 | 数据无支撑，仿真先行 | 低 | 待估 | E2 边界→单步真机 | R-C8 | 观察项·关 |
| IP-B1611/1612 | - | - | - | - | - | - | 剪除（轮 1） |

## 10. 来源清单 v2（本轮新增均检索于 2026-12-04）

1. unibot_submission README 全文: https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md （F11/F14/F15、§6 动作统计）
2. HF datasets-server /info、/first-rows、/rows（G1_Dex1_HangCup、G1_Dex1_OrganizeBookshelf）: https://datasets-server.huggingface.co （F12/F13 特征与数值证据）
3. HF API 数据集清单: https://huggingface.co/api/datasets?author=unitreerobotics&search=G1_Dex1 （F16）
4. leaderboard.html 重抓（F17）: https://unibot.unitree.com/leaderboard.html
5. 轮 1 来源 1-11 全部继承（官网/challenges/飞书手册/HF 卡片/Page 1954/RAFT-Stereo 等）

## 11. 本轮最大风险（一句话）

最大风险：pivot 评测器侧行为不可本地证伪——防守层收益依赖「评测器执行 pivot」假设，必须用 E4 桩对照 + 首轮真机单回合 A/B 把它变成最小可证伪实验，而非当作既定事实。

## 12. 押注结论（一句话）

当前最值得押注的创新点：**IP-B1617 防守+补偿层**——一行常量规避官方模板埋下的全零 pivot 暗坑、一个 3-DoF FK 补偿白捡立体深度精度，合计 ≤0.5 人日零真机消耗（期望值/成本比全场最高；重仓位维持 IP-B1614 伪触觉栈，迭代纪律交由 IP-B1618 指标体系执掌）。
<!-- ARTIFACT:END -->