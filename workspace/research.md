# 玄 · 

> 本文件由 xuen 维护：「想法区」「产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B16（灵感循环 · 桌面泛化操作 / 接口工程 / 快慢控制）· 迭代轮 5

**本轮随机灵感词**：跌倒恢复、用户共创、服务设计

## 0. 本轮先核实赛事：检索摘要与赛道确认

每轮先搜索核实（全部检索日期 2026-12-04）。F1-F8 与 Iter4 一致：官网确认 32 任务 / 32000 episodes / 169h / 每任务得分点满分 100 / 按平均成功率+步骤分综合排序；榜单与运行记录页仍「Coming Soon」；提交接口（metadata 四字段+token、obs_delta_indices 双职能、块内开环执行、reset 每 episode）未变。本轮增量事实：

| # | 事实 | 来源 |
|---|---|---|
| F9 | 评测跨 N 台机器人**以随机顺序**运行，确切 N「另行公布」；须开放 N 个连续端口（8765 起）且**数量精确匹配**；官方两种部署：每端口独立进程（最稳）或共享模型+自实现并发与状态隔离 | github unibot_submission README §5 |
| F10 | example_env.py 是「与生产评测器相同校验逻辑」的本地 stub → 可作合规回归与 Δ 标定的官方等价物；帧堆叠历史不足时**缺失帧以首帧填充**；offsets 须 ≤0 且严格递增 | 同上 §2/§5 |
| F11 | 可信度评估原文：每步响应的**延迟及其变异性**、返回动作的**统计规律**都可能被记录并随结果公布；官方建议延迟平稳、动作格式良好无离群、避免不规则交互模式 | 同上 §6 |
| F12 | 32 任务名全集确认（HangCup / StackBowls / PaperCupStacking / StoreCups / PourOutMedicine / FruitCollection / PlugCharger / ZipUp / FoldTowel / DisconnectEthernet…各约 1k episodes，更新 2025-10-14）——任务名可离线推断任务结构与「掉落可恢复性」分层 | HF collection unibot-v1-challenge-dataset |
| F13 | 动作目录含 **action.pivot [7]**（shared key，下身/pivot 目标）——桌面任务下语义未文档化，正确回显方式（回显当前值 / 保持初值 / 零）须以 example_env 实测确认 | github README §3 |
| F14 | runs 页文案确认未来公开**全部队伍的完整评测视频**（按用户/模型/任务过滤）——榜单解锁后即公共失败案例库 | unibot.unitree.com/runs.html |

赛道维持 Iter4 重锚定结论（桌面泛化操作、单模型多任务、真机、无人在回路），本轮不修正方向，只做深化与实装。

## 1. 承接瓶颈 + 本轮三个「无主之地」

Iter4 五条瓶颈（块内开环 / 残差虚拟力觉 / 伪事件流 / 步骤分低估 / 延迟可信度）全部成立。本轮精读仓库与数据集后，发现三块规则明确允许、却几乎无人占位的区域：

1. **掉落无专治**：Dex1 二指 1 自由度夹爪 + 任务目录大量杯/碗/球状物（StoreCups、StackBowls、PaperCupStacking、FruitCollection、HangCup）→ 抓取中掉落是高频失败；裸 VLA 掉落后通常继续「对空放置」或僵死。32k 官方 episodes 为遥操作采集，**天然含大量「掉落→再抓」自然恢复段**，无人挖掘。
2. **失败状态无监督**：微调数据全为成功演示，模型在自身失败状态附近零监督（DAgger 空洞）；而 5 轴泛化评测的失败恰恰集中在这些状态。
3. **提交服务裸奔**：仓库仅 2 commits / 7 stars，多数队伍按「能跑就行」提交；而 §6 把延迟稳定性与动作统计纳入可信度评估、§5 的 N 端口并发/状态隔离是显式设计题。服务可靠性 = **免费的差异化分**。

## 2. 三个灵感词的落点

- **跌倒恢复 → 内核移植，字面休眠**：字面义（G1 双足跌倒-爬起）在桌面评测中无收益且耗时分 → 休眠。内核义（从失稳状态恢复到可控规范态）三条映射：① 物体掉落-再抓（主线 IP-B1651）；② 操作态复位 manipulation get-up（回规范态+重定位+FSM 重入，并入 B1651）；③ 任务可恢复性分层驱动风险偏好（PourOutMedicine/SyringeWaterTransfer 等液体/精密任务宁可慢抓不赌恢复）。
- **用户共创 → 评测期无人在回路，共创发生在训练期**：与官方数据共创（挖掘自然恢复段）、与模型共创（DAgger 式失败状态 + 脚本专家纠正）、与人共创（预算制遥操作兜底残差难例）→ IP-B1652 三方共创数据引擎。另记「与同场竞技者共创知识」：榜单解锁后系统研究公开评测视频（IP-B1654，待解锁）。
- **服务设计 → 提交物就是字面意义的服务**：把 Iter4 的接口工程层升级为完整服务蓝图（IP-B1653）：顾客旅程图 + SLO 分解 + 熔断降级阶梯 + 失败模式手册 + 混沌测试。核心洞见：**快层即熔断器**——VLA 卡死时服务仍须在预算内必答，p99 由设计保证而非靠运气。

**修剪清单（含理由）**：字面跌倒恢复/双足 get-up（桌面任务无收益、耗时分）；「抄头部方案」类动作在榜单解锁前无可执行对象（F3/F14）→ 修剪为待解锁观察项。沿用 Iter4 休眠区（IP-B1611 / IP-B1612 / 行走模块 / 硬件事件相机 / 在线 do-探针）。修剪不删除记录，规则变化可唤醒。

## 3. 创新点清单（动机/差异/可行性/资源/步骤/风险）

| 点 | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1651 DropRecover 掉落-再抓+操作态复位 | 掉落高频且无专治；失败毁进度 | 从「失败即终局」到「三信号检测签名→下落追踪→落点再抓→FSM 重入」+ 规范态复位脚本 | 高（感知/仲裁模块 Iter4 已就位，只缺执行技能） | 官方数据挖掘 + 2 GPU 天 | ①三取二签名 ②下落 blob 追踪 ③伺服再抓 ④复位脚本 ⑤任务可恢复性分层 | 误检打断正常任务→三信号融合+恢复预算 | **新增·主线·最值得押注** |
| IP-B1652 CoCreateDataEngine 失败状态定向共创 | 成功演示无失败状态监督 | 从「均匀增广」到「μ_fail 加权定向补样：挖掘+rollout+脚本专家+人工兜底」 | 中高（脚本专家=运动基元+伺服，无需新模型） | 2 GPU 天 + ≤200 episodes 遥操作预算 | ①挖掘规则 ②失败 rollout ③脚本纠正 ④两轮 DAgger | 脚本专家域差；挖掘标注噪声→人工抽检 5% | **新增·主线** |
| IP-B1653 EvalServiceBlueprint 服务蓝图 | 可信度入评 + 服务裸奔 | 从「p99 预算」升级为「旅程图+SLO 分解+熔断阶梯+失败手册+混沌测试」 | 高（纯工程） | 1 人周 | ①SLO 分解 ②熔断 ③手册 ④混沌矩阵 ⑤pivot 标定 | 过度工程→预算封顶 1 人周 | **升级·底座**（自 Iter4 接口工程层） |
| IP-B1613/14/15（JointGuard/SoftEvent/StepScorePlanner） | 承接 Iter4 | B1615 恢复策略库由 B1651 实装；B1614 增下落追踪；B1613 增掉落残差签名 | 高 | 已立项 | 与 B1651 集成联调 | 同 Iter4 | **深化·主线** |
| IP-B1616 CausalAugDataEngine | 承接 Iter4 | 与 B1652 互补：B1616 铺 5 轴广度，B1652 补失败深度 | 中高 | 已立项 | 训练管线合并 | 同 Iter4 | **保留·主线** |
| IP-B1654 榜单后失败案例库 | F14：评测视频将公开 | 从「闭门造车」到「头部队伍失败模式按 5 轴分类→反推自己优先级」 | —（无数据） | 0 | 榜单解锁即启动 | 解锁时间未知 | **新增·待解锁** |
| 字面跌倒恢复（双足 get-up） | — | — | — | — | — | — | **修剪·休眠**（桌面任务无收益） |

## 4. 本轮最大风险（一句话）

最大风险：DropRecover 的三信号检测阈值与 action.pivot 的正确回显方式全部压在「example_env 实测标定」这一尚未发生的动作上——若生产评测器与 stub 有出入（步频、帧填充、校验细节），恢复时机与服务 SLO 都要现场重标，须在赛前用官方预约测试窗完成「以真机标定」的闭环。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B16-Iter5 产物：UB-P-JED-R 服务化快慢闭环操作栈（JED + Recovery + ServiceBlueprint）

> 承接 UB-B16-Iter4 的 UB-P-JED。本轮三词落点：**IP-B1651 DropRecover**（跌倒恢复 → 物体掉落-再抓 + 操作态复位）、**IP-B1652 CoCreateDataEngine**（用户共创 → 训练期三方共创数据）、**IP-B1653 EvalServiceBlueprint**（服务设计 → 提交即服务）。迭代而非重建：B1613/14/15/16 全部保留；B1615 的恢复策略库由 B1651 实装；接口工程层升级为 B1653。所有模块可独立关闭，全关时退化为「微调 VLA + 固定 T_a 块执行」朴素基线（回归测试项）。

## 0. 事实底座（检索日期均为 2026-12-04）

| # | 事实 | 来源 |
|---|---|---|
| F1 | UniBot-V1：真实硬件泛化操作评测，抓取/放置/双手协调，单模型多任务，平均成功率+步骤分综合排序 | https://unibot.unitree.com |
| F2 | 32 任务 / 32000 episodes / 169 小时；每任务「得分点（满分 100）」；提交=本地 obs→action API 服务，评测系统预约后连 N 台真机 | https://unibot.unitree.com/challenges.html |
| F3 | 榜单/运行记录 2026-12-04 仍「Coming Soon」；「榜首<30%」为用户先验，无法在线核实 | https://unibot.unitree.com/leaderboard.html, /runs.html |
| F4 | 接口：metadata{control_space: joint\|ee, obs_delta_indices, image_resize, action_chunk_size, token}；get_action(obs)→T_a 步动作块，块内开环；reset() 每 episode；每步延迟与动作统计记录并用于可信度评估；N 机器人=N 连续端口（8765 起） | https://github.com/unitreerobotics/unibot_submission |
| F5 | 观测：4 路 RGB 480×640（双头高+双腕）、双臂 7 关节、EE 位姿、夹爪开度、下身 15 维、语言指令（episode 内不变）；**无力觉通道** | 同 F4 |
| F6 | 数据：32 个 G1_Dex1_* 数据集各约 1k episodes；LeRobot v3.0；30fps；640×480 AV1；Dex1 夹爪 1 自由度（5.5→0.0 开→合） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F7 | 官方基线：UnifoLM-VLA-0（UnifoLM-VLM-Base 8B / VLA-Base / VLA-Libero） | https://huggingface.co/collections/unitreerobotics/unifolm-vla-0 |
| F8 | ACT 块执行在扰动下脆弱（动机 1 方法学依据）；π0/OpenVLA 为当前 VLA 代表范式；DAgger 为交互式模仿学习原型 | arXiv:2304.13705 / 2410.24164 / 2406.09246 / 1011.0686 |
| **F9** | **评测跨 N 台机器人以随机顺序运行，确切 N「另行公布」**；须开放 N 个连续端口且数量精确匹配；官方两种部署（每端口独立进程=最稳 / 共享模型+自实现并发与状态隔离） | unibot_submission README §5 |
| **F10** | **example_env.py 为「与生产评测器相同校验逻辑」的本地 stub**（合规回归与 Δ 标定的官方等价物）；帧堆叠历史不足时以首帧填充；offsets ≤0 且严格递增 | 同上 §2/§5 |
| **F11** | 可信度评估：每步响应**延迟及其变异性**、返回动作的**统计规律**可能随结果公布；建议延迟平稳、动作无离群、避免不规则交互模式 | 同上 §6 |
| **F12** | 32 任务名全集（HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine） | HF collection（2025-10-14 更新） |
| **F13** | 动作目录含 **action.pivot [7]**（shared key）——桌面任务下语义未文档化，回显方式须以 example_env 实测确认 | unibot_submission README §3 |
| **F14** | runs 页确认未来公开**全部队伍完整评测视频**（可按用户/模型/任务过滤）——榜单解锁后即公共失败案例库 | https://unibot.unitree.com/runs.html |

## 1. 符号总表（本轮新增）

| 符号 | 含义 | 备注 |
|---|---|---|
| p_f | 失败模式 f 的发生率 | 掉落≈每任务 10-30%（待实测） |
| (P_r, R_r, ρ_r, τ_r) | 恢复技能的触发精度/召回/执行成功率/耗时 | 定义 5 |
| V_f | 恢复成功后可继续获取的期望剩余分 | 挽回价值 |
| κ | 恢复失败造成的额外恶化代价 | 碰倒已完成物品等 |
| s*, π_rec | 规范态（home 位+夹爪开+工作区在视野）与操作态复位技能 | 定义 4 |
| B, ε | 每步响应预算与安全余量 | 初值 160ms，标定后修正 |
| μ_fail | 策略失败状态分布 | 命题 1 |
| D_off / D_mine / D_roll / D_exp / D_teleop | 官方 / 挖掘恢复段 / rollout 失败态 / 脚本专家纠正 / 人工兜底 | 五源数据（B1652） |
| G1..G6 | 服务蓝图旅程阶段：握手→reset→步循环→多机并发→异常注入→结果回传 | B1653 |
| L0-L3 | 降级阶梯：全功能→队列续发→纯守卫+队列→安全冻结 | B1653 |
| mode 扩展 | {run, freeze, retract, regrasp, **recover_drop, reset_pose**, resume} | B1615 仲裁器输出扩展 |
| T_r(τ) | 任务可恢复性分层：recoverable / fragile / precise | F12 任务名先验 |

## 2. 系统架构（五层 + 训练侧）

```
Layer0 EvalServiceBlueprint（B1653，升级自 Iter4 接口工程层）
       SLO 预算分配 + 熔断降级阶梯 + 失败模式手册 + N 端口进程池 + 混沌/合规 CI
Layer1 JointGuard（B1613 保留）残差虚拟力觉；新增「掉落残差签名」（闭合完成+卸载脉冲）
Layer2 SoftEvent（B1614 保留）object_slip 事件；新增下落 blob 追踪与落点判定
Layer3 VLA 基座（保留）块提议器；训练侧由 B1652+ B1616 联合供给数据
Layer4 StepScorePlanner（B1615 深化）恢复仲裁器实装，调度 B1651 技能；读取任务分层 T_r(τ)
Layer5 DropRecover（B1651 新增）再抓伺服 + 操作态复位（确定性技能，~0 推理）
训练侧 CoCreateDataEngine（B1652 新增）五源数据 + 两轮 DAgger
```

关键设计决策（对照接口规则）：
- **熔断器 = 快层**（F11）：VLA 异步化。get_action 先答「队列续发+守卫修正」（≤25ms 全链），VLA 结果在下一调用边界并入。响应延迟 ≤ B 以概率 1 成立，p99 由设计保证而非运气——直接回应官方「延迟及其变异性入评」。
- **N 端口进程池**（F9）：N 未知 → 端口进程从配置池动态拉起，每端口独立 episode 上下文（状态隔离 by construction），共享 VLA 后端做请求级并发；N 公布当天只改一个配置项。
- **example_env = 官方等价物**（F10）：合规回归（metadata/shape/dtype/token 全链校验）+ Δ 标定 + pivot 回显方式标定（F13）都在 stub 上先跑通，再上真机预约窗。
- **reset() 即回合初始化**：继承 Iter4（指令→里程碑阶梯+目标接地）；本轮增加「任务分层查表」T_r(τ)。
- **合规红线不变**：不做跨 episode 适应；不做测试集在线学习；端口间状态零泄漏（混沌 CI 断言）。

## 3. 核心算法

### 3.1 IP-B1651 DropRecover（跌倒恢复落点：物体掉落-再抓 + 操作态复位）

```
Algorithm DropRecover(buf, ev, e_q, fsm):
  # A. 掉落检测签名（三取二；降低误检是本模块生死线）
  S1 夹爪空闭合: g_cmd 收敛至闭合位 ∧ ‖g_obs−g_cmd‖<ε_g（闭合完成）
     ∧ 200ms 内腕相机「目标在夹爪区」检测由真转假
  S2 卸载脉冲: 闭合瞬间 ‖e_q‖ 出现「先增后骤降」签名
     （有载荷→无载荷的动力学突变；复用 JointGuard CUSUM）
  S3 滑落事件: SoftEvent g_t == object_slip（目标 blob 从夹爪区快速下移）

  # B. 下落追踪与落点判定（SoftEvent 扩展）
  1. 触发即冻结 VLA 队列，切腕相机帧差 blob 流
  2. 追踪质心 c_t 与速度 v_t；落点判定: ‖v_t‖→0 ∧ 质心稳定 ≥3 帧
     ∧ 头/腕双相机共定位（质心 y 进入桌面平面带）
  3. 歧义处理: 球状滚动（FruitCollection）→ 速度方向外推 + 追踪窗扩展

  # C. 再抓伺服（确定性技能，~0 推理延迟）
  regrasp_servo(target):
    while not in_grasp_radius: P 控制伺服 + 速度限幅 + 接近段低通（继承 B1613 柔顺化）
    open → approach(2cm) → close → 载荷验证（S2 反向签名: 闭合后出现加载脉冲）
    失败（无加载脉冲 ×2）→ 交还仲裁器（换策略 / 冻结保分）

  # D. 操作态复位（manipulation get-up）
  reset_pose(): 双夹爪张开 → 双臂回 home（速度限幅）→ head 确认桌面视野
    → 重定位未完成里程碑目标 → FSM 重入最高已确认里程碑
    触发: 连续 k_stall 无进展 ∧ 无接触事件（「状态迷失」而非接触异常）

  # E. 任务可恢复性分层 T_r(τ)（F12 任务名先验，Planner 读取）
  recoverable: cups/bowls/plates/tools 等硬质桌面物 → 掉落后积极再抓
  fragile:     PourOutMedicine / SyringeWaterTransfer → 不赌恢复；接近段加倍柔顺
  precise:     PlugCharger / ZipUp / PlugInEthernet / SyringeWaterTransfer → 残差阈值收紧，
               提前冻结（精密插入是接触异常重灾区，B1613 价值最高区）
```

### 3.2 IP-B1652 CoCreateDataEngine（用户共创落点：训练期三方共创）

```
五源数据:
  D_off    官方 32k episodes（唯一合法真机分布锚点）
  D_mine   挖掘「自然恢复段」: 规则 =（EE 高度先降后升）∧（夹爪开→闭重序列）
           ∧（wrist 帧差下落 blob）→ 切 (掉落前, 掉落, 再抓) 三段，标注为恢复技能数据
  D_roll   基座 VLA 在回放场景/仿真的 rollout 失败状态（按 μ_fail 采样，5 轴归因标注）
  D_exp    脚本专家纠正: 视觉伺服 + 运动基元 + 复位技能（与 B1651 同一套技能库）
  D_teleop 人工兜底: 脚本专家覆盖不了的难例，预算 ≤200 episodes

循环（两轮 DAgger 式）:
  1. D_off+D_mine 微调基座 → M0
  2. M0 rollout → 采失败状态 s_fail（μ_fail 加权）
  3. 脚本专家生成 (s_fail → s_next) 纠正标签（可执行比例 η）; 不可执行 → 入 D_teleop 队列
  4. D_off+D_mine+D_exp+D_teleop 联合训练 → M1; 重复一轮
  5. 与 B1616 合并: 同一次微调中同时施加 5 轴 do-干预增强（铺广度）与 D_exp（补深度）

共创语义: 官方数据（组织方）× 模型自身失败（机器）× 脚本/人工纠正（人）三方共创;
          开源社区预训练基座为第四方「无偿共创者」（选型注记，不单列）。
合规红线: 全部训练期; 挖掘仅用官方训练数据; 评测期 reset 全清、零在线学习。
```

### 3.3 IP-B1653 EvalServiceBlueprint（服务设计落点：提交即服务）

```
A. 顾客旅程与接触点验收（评测系统 = 顾客）:
  G1 握手   metadata+token 一次性校验        验收: ≤1s, 格式合法
  G2 reset  episode 开始                     验收: 原子清空, 幂等, ≤100ms
  G3 步循环 obs→get_action                   验收: 每步必答, 格式合法, 延迟 ≤ B
  G4 多机   N 端口随机顺序并发               验收: 端口间状态零泄漏, 互不阻塞
  G5 异常   评测端网络/时序波动              验收: 降级不降格式
  G6 回传   延迟与动作统计被记录             验收: p99 ≤ B, 无离群动作

B. SLO 分解（B=160ms 初值, example_env 标定后修正; ε=25ms 安全余量）:
  buf 2ms → guard 1ms → event 5ms → progress 15ms → 仲裁 1ms → 应答
  VLA ≤ 120ms 异步执行; 超过 B−ε 未返回 → 熔断（见 3.4）

C. 失败模式手册（每项 = 触发 → 响应 → 恢复）:
  1 obs 迟到      → 用缓存帧 + 队列续发        → 正常后追步
  2 obs 缺 key    → 该模态沿用上一帧, 日志标记  → 不拒答
  3 图像超尺寸    → 服务端再缩至声明分辨率      → 记录一次
  4 token 不匹配  → 快速失败 + 明确日志        → 人工介入
  5 websocket 断连 → 自动重连, 状态保持         → episode 上下文不丢
  6 reset 中断执行 → 原子清空（先停队列再清缓存）→ 重复 reset 幂等
  7 VLA 超时      → 熔断: 队列续发+守卫修正     → 结果下边界并入
  8 VLA 输出越界  → NaN/超限裁剪 + 计数报警     → 连续超限降级 L2
  9 端口串扰自检  → 每 episode 前后校验上下文指纹→ 异常即告警
  10 pivot 语义未定(F13) → 回显当前下身状态投影  → example_env 标定后固化

D. 混沌测试矩阵（CI 常驻, 全部经 example_env 的生产级校验, F10）:
  注入: obs 延迟 2× / 丢 key / 乱序 / 断连 / 双端口交替 reset / VLA 随机挂起 500ms
  断言: 不崩溃; 每步必答且格式合法; reset 原子性; 端口状态零泄漏
        （双端口交替 reset 后动作序列逐位一致于单端口基线）; 故障下 p99 ≤ B
```

### 3.4 集成 Wrapper（熔断版 get_action）

```python
def get_action(self, obs):                          # B1653 熔断版
    self.buf.push(obs)                              # ~2ms
    ev = self.event.update(self.buf)                # ~5ms（含下落追踪）
    e_q = self.guard.residual(self.buf)             # ~1ms
    ms = self.planner.progress(self.buf)            # ~15ms
    mode = self.planner.arbitrate(ev, e_q, ms)      # ~1ms; 扩展 recover_drop/reset_pose
    if mode == "recover_drop":
        acts = self.recover.step(self.buf, ev)      # 确定性伺服, ~0 推理
    elif mode == "reset_pose":
        acts = self.recover.reset_pose_step()
    else:
        if self.vla.ready():                        # 异步 VLA 已完成 → 并入
            self.queue.load(self.vla.result())
        elif self.queue.empty():
            self.vla.submit(self.buf, ms)           # 异步提交, 不阻塞
            self.vla.wait(deadline=B - 25e-3)       # 熔断: 超时则本步续发
        acts = self.queue.next(self.T_A)            # T_A=2~4, 不足重复末步
    acts = self.guard.modify(acts, e_q, ev, mode)   # 冻结/回撤/柔顺化
    return {**acts, "meta.token": self.token}

def reset(self):                                    # 原子清空（手册 #6）
    self.queue.halt(); self.vla.drop_pending()
    self.buf.clear(); self.event.reset()
    self.guard.reset(); self.recover.reset(); self.planner.reset()
    self.planner.on_reset(self.buf.last)            # 指令→里程碑阶梯+任务分层查表
    return {"ok": True}
```

## 4. 形式化与论证

**定义 4（规范态与操作态复位）** 规范态 s* = (q_home, 夹爪开, 工作区在头相机视野内)。复位技能 π_rec: s → s* 为确定性脚本，时长 ≤ T_rec，不与环境不确定物交互（成功概率 ≥ 1−δ_rec 由脚本性质保证）。复位后重定位不确定性 ≤ 相机视野覆盖误差 ε_loc，FSM 以 m(s*) = 最高已确认里程碑重入。类比人形 get-up：先回到可控规范姿态，再继续任务。∎

**定义 5（恢复价值密度）** 对失败模式 f（发生率 p_f）与恢复技能 r（触发精度/召回 P_r/R_r、执行成功率 ρ_r、耗时 τ_r）：
ΔS(f,r) = p_f·R_r·[ρ_r·V_f − (1−ρ_r)·κ − c·τ_r]，
其中 V_f 为恢复成功后可继续获取的期望剩余分，κ 为恢复失败的额外恶化，c 为时间机会成本。技能按密度 [ρ_r·V_f − (1−ρ_r)·κ − c·τ_r]/τ_r 排序实装。**掉落-再抓四元组 (p_f 高, ρ_r 高, V_f 高——仅回退一个里程碑、完整阶梯保留, τ_r≈2-3s) 占优 → 优先实装**。液体/易碎任务 V_f≈0 → 分层为「不赌恢复」（3.1-E）。∎

**定义 6（熔断保证）** 设模块链延迟 L = L_buf+L_ev+L_prog+L_vla+L_arb，每步预算 B。若执行策略为「L_vla 超过 B−L_rest−ε 即以队列续发+守卫修正应答」，则响应延迟 ≤ B 以概率 1 成立（而非 1−p_tail）；熔断步使用陈旧建议的质量由定理 1（小 T_a）与定义 3（进度单调）兜底。∎（直接回应 F11 的延迟变异性入评）

**命题 1（定向补样优于均匀增广）** 设策略失败集中于 μ_fail（经验上 VLA 桌面失败集中于抓取瞬间/放置对准/精密插入少数状态簇）。同等数据预算下，μ_fail 加权补样对弱区的期望覆盖增益 = ∫_weak dμ_fail，均匀增广 = ∫_weak dμ_uniform ≪ 前者（当 P_weak(μ_fail) ≫ P_weak(μ_uniform)）。故 B1652 定向补样对失败率下降速率严格更快；B1616 的 5 轴增广负责「未失败但脆弱」区域，两者不冗余。∎

**诚实边界**：p_f、ρ_r、V_f、得分点结构均未由官方公布，定义 5 的排序须实测标定；熔断 deadline B 取决于 Δ（example_env 标定 F10）；若官方评分点与假设里程碑错位，B1651 的 FSM 重入仍保单调性收益（继承 Iter4 定义 3）。

## 5. 延迟预算（熔断后最坏路径，目标 p50 ≤ 25ms 应答、p99 ≤ B 由设计保证）

| 路径 | 耗时 | 备注 |
|---|---|---|
| 快层全链（buf+guard+event+progress+仲裁+队列出队） | ~25ms | 每步必答路径 |
| DropRecover 伺服步 | ~2ms（CPU） | 纯控制，无推理 |
| VLA 块提议（异步） | ~80-150ms | 熔断 deadline = B−ε；完成则下边界并入 |
| 带宽 | ~0.9MB/调用 | 4 路 240×320，声明 [0]+服务端缓存（F10 帧填充规则支持该方案） |

## 6. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1651 | 滑落误检 → 无故再抓打断正常任务 | 三信号取二 + 恢复预算 ≤3 次/episode + 载荷验证闭环 | 关闭 DropRecover，冻结保分 |
| R-B1651b | 球状物滚动追踪失败 | 速度外推 + 双相机共定位 | 放弃追踪，复位后重定位 |
| R-B1652 | 脚本专家域差；挖掘段标注噪声 | 联合训练占比控制（D_exp ≤ 20%）；人工抽检 5% | 仅 D_off+D_mine |
| R-B1653 | 过度工程挤占模型研发 | 预算封顶 1 人周；手册/混沌矩阵 CI 化一次建成 | 保留熔断+原子 reset 两项最小集 |
| R-IF | N 公布过晚（F9）导致端口方案返工 | 进程池动态拉起，N 只改配置 | 退化为 N=1 单端口全功能 |
| R-CAL | example_env 与生产评测器行为出入 | 赛前官方预约测试窗真机标定 Δ/pivot/得分结构 | 保守参数（更早熔断、更晚触发恢复） |
| 承接 | R-B1613/14/15/16 同 Iter4 | 同 Iter4 | 同 Iter4 |
| R-COMP | 跨 episode 记忆违规 | reset 全清 + 审计日志 | —（红线，不做） |

## 7. 实验设计

- **e-B1651 掉落恢复效应**：仿真/本地 G1 注入掉落（抓取中途释放）×{有/无 DropRecover}×{有/无 D_mine 微调}。假设：恢复成功率 ≥80%、恢复耗时 ≤3s、失败 episode 步骤分 +25%、误触发 <2%/episode、D_mine 消融对 ρ_r 贡献 ≥10pt。指标：恢复成功率/耗时/挽回分/再掉落率/误触发率。
- **e-B1652 共创数据效应**：两轮 DAgger。假设：弱区任务（按失败簇划分）SR 相对基线微调 +10pt；脚本专家可执行比例 η ≥60%；≤200 episodes 人工预算覆盖 ≥80% 残余难例。指标：失败簇覆盖率、弱区 SR、η 曲线、人工样本边际收益。
- **e-B1653 服务可靠性效应**：混沌矩阵 12 项全过；故障下 p99 ≤ B；端口零泄漏断言；与「裸奔基线服务」对比可信度画像（延迟方差、离群动作数、故障存活率）。指标：故障注入通过率、p99、状态泄漏检测（应为 0）。
- **消融与合规回归**：六层逐层关闭；全关时与朴素基线输出逐位一致（example_env 生产级校验全绿，F10）；熔断开/关对比延迟 p99 分布。

## 8. 创新点清单状态

| 点 | 状态 | 本轮动作 |
|---|---|---|
| IP-B1651 DropRecover | **新增·主线·最值得押注** | 三信号签名+下落追踪+再抓伺服+操作态复位+任务分层 |
| IP-B1652 CoCreateDataEngine | **新增·主线** | 五源数据+两轮 DAgger；与 B1616 合并训练管线 |
| IP-B1653 EvalServiceBlueprint | **升级·底座** | 旅程图+SLO+熔断+手册+混沌 CI；pivot 标定项（F13） |
| IP-B1613 JointGuard | **深化** | 增掉落卸载脉冲签名；precise 任务阈值收紧 |
| IP-B1614 SoftEvent | **深化** | 增下落 blob 追踪与落点判定 |
| IP-B1615 StepScorePlanner | **深化** | 恢复策略库由 B1651 实装；读 T_r(τ) 分层 |
| IP-B1616 CausalAugDataEngine | **保留** | 与 B1652 合并（广度+深度） |
| 接口工程层（Iter4） | **被吸收** | 升级为 B1653 |
| IP-B1654 榜单后失败案例库 | **新增·待解锁** | F14；解锁即启动 |
| IP-B1611 / IP-B1612 / 行走模块 / 硬件事件相机 / 在线 do-探针 | **休眠**（沿用） | 理由同前轮 |
| 字面跌倒恢复（双足 get-up） | **修剪·休眠** | 桌面任务无收益、耗时分 |

## 9. 来源清单

1. UniBot 官网首页: https://unibot.unitree.com （2026-12-04）
2. 挑战赛页（32 任务/32000 episodes/169h/得分点满分 100/参赛流程）: https://unibot.unitree.com/challenges.html （2026-12-04）
3. 排行榜/运行记录（Coming Soon；runs 页确认将公开评测视频）: https://unibot.unitree.com/leaderboard.html ; /runs.html （2026-12-04）
4. 提交模板与接口规范（§2 观测/§3 动作含 pivot/§5 N 端口与 N 另行公布/example_env 生产级校验/§6 可信度评估原文）: https://github.com/unitreerobotics/unibot_submission （2026-12-04）
5. 官方数据集集合（32 数据集任务名全集，2025-10-14 更新）: https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （2026-12-04）
6. 数据结构样例: https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （2026-12-04）
7. 官方基线: https://huggingface.co/collections/unitreerobotics/unifolm-vla-0 （2026-12-04）
8. 规则手册（飞书，需登录，未能在线读取）: https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （2026-12-04）
9. 方法学: ACT arXiv:2304.13705；π0 arXiv:2410.24164；OpenVLA arXiv:2406.09246；DAgger arXiv:1011.0686；事件相机综述 arXiv:1904.08405；因果混淆 arXiv:1905.11979；域随机化 arXiv:1710.06437；阻抗控制 Hogan 1985；人形跌倒恢复（字面路线休眠依据）arXiv:2203.01446；服务蓝图 G. Shostack HBR 1984；混沌工程 Netflix Chaos Monkey（方法论引用）
10. 用户先验「榜首成功率不到 30%」（榜单未发布，未核实）: 用户 prompt（2026-12-04）

## 10. 本轮最大风险（一句话）

最大风险：DropRecover 的三信号阈值与 action.pivot 回显方式全部压在「example_env 实测标定」这一未发生的动作上——若生产评测器与 stub 有出入（步频、帧填充、校验细节），恢复时机与服务 SLO 须现场重标，必须用赛前官方预约测试窗完成真机标定闭环。
<!-- ARTIFACT:END -->