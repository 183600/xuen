# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U11 轮产物区：UniBot 参赛创新点清单 v11

## 0. 方案概览 v11

### 名称：**PROGRESS-UNIBOT v11 · W11 CONTACT-STABILITY SHIELD (CSS)**

主干不变：UnifoLM-VLA-Base 底座（F67）+ U2 执行内核 + U3 策略件 + U4 VIGIL + U5 W1/W2/W3 + U6 纵轴三件套（W4/W5/W6）+ U7 内容层（W7/T2/SPEC-EXEC）+ U8 现场时段层（W8 LIVE-ADAPT）+ U9 认证盾（W9 CERT-GRASP）+ U10 证据层（W10 ACCORD）。杠杆由十六升为**十七**：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注 / 接口 / 现场 / 奖励 / 数据 / 策略 / 感知几何 | 继承 | U1-U4 定义 |
| L8 / L8' | W1 FLEET-SERVE / W2 底盘纪律 | 继承（语义更新） | N 端口一份权重（F84）/ 稳定性纪律（限幅·收臂·冻结） |
| L9 | W4 TWIN-LOOP v2 | 继承 | 三层孪生 + 生成档（P2） |
| L10 | W5 SPEC-EXEC v2.2 | 继承 | 窗口投机 + 期望验证 |
| L11 | W6 TOOL-API | 继承 | chunk 下发前过 G2 证书 |
| L12 | W7 OBJECT-BRIDGE | **微升级** | + official_score_steps（32 任务已就绪）+ 物体状态（抓住/滑移）判定接口 |
| L13 | T2 两阶段迁移课程 | 继承 | DiverseManip → 32 任务 |
| L14 | W8 LIVE-ADAPT | **微升级** | A1 接逐任务 generalization 注记；A2 快照兼作恢复点；A3 臂由 FAILQ 排序播种 |
| L15 | W9 CERT-GRASP | **微升级** | G2 证书准入新增 CFR 限值 + TILT 裕度项 |
| L16 | W10 ACCORD | **微升级** | λ 塌缩为字典序；记账货币改为得分点向量；DCA 指标源加入 CSS 特征 |
| **L17** | **W11 CSS（力矩传感 × 跌倒恢复 × 赛事情报）** | **新增** | X1 CFR 无传感器接触代理 + X2 TILT 稳定裕度 + X3 SAFE-ABORT + X4 FAILQ 得分点级修复队列 |

**优先级**：① 32 任务 `generalization`/`score_steps` 全量入库 + 榜单快照器（P0，小时级）；② X1 CFR v0（抓取确认单特征，P0）；③ X2 TILT 语义探针 E-U11.1（P0，B34 前置）；④ X4 FAILQ 抓取器（P0，信息前置）；⑤ X3 PREVENT 限幅剖面（P1）；⑥ 得分点级修复队列排序器（P1）；⑦ WMA-0 仿真合成评估（P2，留枝）。U9/U10 结转项优先级不变（手册获取 = P0，e_t(v) 标定 = P0，G2 = P0，G1 = P1，DCA 回放台 + 保真门 = P0 前置）。

**本轮方向纠偏**：力矩传感 = **无传感器力矩代理**（接口与数据双侧无 τ，F82/F88）；跌倒恢复 = **API 外的稳定性观测 + 预防式止损**（官方判据语义在机内，代理可复刻，F86/F87）；UniBot 赛事 = **可对标的战场结构**（排序口径、逐任务去相关、地板经济学，F78-F96）。

---

## 1. 事实卡 v11

### 1.1 本轮新核实（F78-F97，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F78** | 榜单 JSON 公开：8 个通才模型 × 32 任务逐任务 avg_success_rate / avg_step_score / avg_duration_sec；specialist 赛道为空。头名 MolmoAct2 29.7 / 39.0 / 44.02s；次名 WALL-OSS-0.5 28.5 / 38.9 | https://unibot.unitree.com/leaderboard_data.json ；https://unibot.unitree.com/index.html |
| **F79** | 排序实现 = `(avg_success_rate desc, avg_step_score desc)`；文案"按平均成功率与步骤分综合排序"→ 字典序 | 同上（首页内联脚本） |
| **F80** | 步骤分 ≡ k_model × 成功率，k∈[1.3053,1.3707]，每模型 32 任务内为常数（模型 1：r=1.000000，k 标准差 0.00011） | 本地计算（源 F78） |
| **F81** | 跨模型逐任务相关 ∈[−0.131,+0.232]；逐任务 best-of-8 oracle = 33.96（+4.26）；逐任务冠军分布 8/7/6/5/2/2/1/1 | 本地计算（源 F78） |
| **F82** | 评测观测目录：4 相机 + arm[7]×2 + ee[6]×2 + gripper[1]×2 + **lower_body[15]** + language；**无 τ/IMU/角速度/温度/电量/关节速度**。动作：gripper×2 + **pivot[7]** + (arm[7]×2 \| ee[6]×2) | https://github.com/unitreerobotics/unibot_submission （README v2, 2026-08-21） |
| **F83** | `obs_delta_indices` 自选键与帧栈偏移（≤0 严格递增，首帧补齐）；`image_resize` 由评测端执行；v2 支持帧跳变堆叠 | 同上 |
| **F84** | N 台真机随机顺序；必须暴露 **N 个连续端口 8765…8765+N−1**；共享模型 + 端点分发需并发与状态隔离 | 同上 §5 |
| **F85** | per-step 延迟及其波动、动作统计规律性会被采集并可能与结果并列展示 | 同上 §6 |
| **F86** | 官方 G1 保护原语：`bad_orientation(limit_angle=1.0)`（IMU 重力投影）、`joint_vel_out_of_limit(10)`、`ang_vel_out_of_limit(6)`、`motor_winding_overheat(120)`、`motor_casing_overheat(85)`、`low_battery(20)`、`lost_connection(1000ms)`；注释要求触发时切被动模式 | https://github.com/unitreerobotics/unitree_sdk2 （`include/unitree/robot/g1/common/terminations.hpp`） |
| **F87** | `g1_loco` 提供 Sit/StandUp/HighStand/LowStand/BalanceStand/Move/SetStandHeight/SetSwingHeight；`motion.seq` 行为库 + MotionSwitcher 服务——**均属机内**，远程策略不可达 | 同上（`robot/g1/loco/*`、`example/g1/low_level/behavior_lib/motion.seq`） |
| **F88** | 官方数据 LeRobot v3.0，robot_q_current[36]（根 7 + 29 关节）、hand_state[12]、action.hand[12]、action.robot_wrist_ref[6]、action.frame_axis[24×3]；**无 τ/IMU/温度** | https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Brainco_Organize_Washtable |
| **F89** | HF 集合 `unibot-v1-challenge-dataset` 内含 32 个 `G1_Dex1_<Task>`（各 ~1k episodes）；另有 `G1_WBT_SMPL_*` 人动/全身数据集（2026-12-09~12-12 仍在更新） | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| **F90** | 32 任务 slug 与 `tasks_v2/<slug>/info.json` 机读：task_id、难度、双语名描述、**score_steps 每点分值**、**generalization 注记**（unseen_object_3 / human_1_note / human_4_note，逐任务不同，部分任务缺失）、≥5 示例 episode；2 点任务 50/50，3 点任务 30/30/40 | https://unibot.unitree.com/challenges.html （内联 JS + `tasks_v2/*/info.json`） |
| **F91** | `runs.html`：逐模型逐任务逐集运行记录 + **完整评测视频**，按用户/模型/任务过滤；当前 Coming Soon | https://unibot.unitree.com/runs.html |
| **F91b** | WMA-0 世界模型官方开源：Simulation Engine（合成数据）+ Policy Enhancement（未来预测辅助决策）；Base（Open-X）/Dual（5 个 Unitree 数据集，双模式） | https://github.com/unitreerobotics/unifolm-world-model-action |
| **F92** | Decoupled WBT：G1 29-DoF，RL 管下肢与腰、双臂外部关节指令，已并入 ai sport service（>8.8.1.12，onboard FSM 506） | https://github.com/unitreerobotics/unifolm-decoupled-wbt |
| **F93** | 任务场均 17.7–30.3（全场 25.2）；`max−mean` 均 8.8；15 任务有 ≥34% 食谱，7 任务全场最佳 <31%；官方难度标签与实测弱相关（Easy 26.4 / Medium 23.2 / Hard 20.1） | 本地计算（源 F78/F90） |
| **F94** | n=100 假设下：单任务 SE≈4.5 点、32 任务均值 SE≈0.8 点；头二差 1.2 点≈1.5σ（不显著）、头尾差 9.2 点≈11σ（显著） | 本地计算（源 F78） |
| **F95** | 评测时长 24.6–63.4s（8 模型均值 43.7–45.2s，极其集中）vs 演示 19.0s → **2.31×**；corr(时长, 场均成功)=0.065，corr(m1 时长, m1 成功)=0.100 | 本地计算（源 F78） |
| **F96** | 2 点任务下 `步骤分/100 = 成功率 + 0.5·P(仅得第一点)` → 头名 P(仅得第一点)≈18.6% | 本地计算（源 F78/F90） |
| **F97** | 站点 `curl` 被 WAF 拦截（HTTP 567），需走渲染通道；GitHub/HF 侧畅通 → 复核固定为 webfetch + GitHub API + HF API 三通道 | 本轮实测 |

### 1.2 继承与更正

F1-F77 继承，**F76 被 F78 推翻**（榜单已发布）。**F95 更正了 U7-U10 继承的时间账**（19s → 评测 24.6–63.4s）。H-2 升 **v11**：新增 B34（`lower_body[15]` 语义未知）、B35（`action.pivot[7]` 语义未知）、B36（步骤分机制未知）、B37（每任务评测 episode 数未公开）、B38（`runs.html` 覆盖度未知）、B39（臂刚度 K_eff 未知）；B31-B33 维持；B28-B30 及更早维持。

---

## 2. 榜单解剖与四条结构性结论（SC1-SC4）

### SC1 排序口径 = 字典序（成功率主序，步骤分破同分）

证据：站点首页脚本 `(b.avg_success_rate − a.avg_success_rate) || (b.avg_step_score − a.avg_step_score)`（F79）；步骤分 ≡ k×成功率（F80）。**推论**：我们唯一的主指标是**分任务成功率**；步骤分是派生量，只在同分时起作用，也只适合作为**诊断量**（它对"我们卡在哪个得分点"敏感，但敏感度被 k 吸收）。U10 X3 的 λ 不确定集（2 维单形）→ **塌缩为 1 个主序 + 1 个派生指标**，Goodhart 报警改盯"内部价值涨但**分任务成功率**不涨"。

### SC2 跨模型逐任务去相关 → "单服务"不等于"单策略"

| 模型 | 平均成功率 | 步骤分 | k=step/succ | 32 任务 std | 低于 25% 的任务数 | 逐任务夺冠数 |
|---|---|---|---|---|---|---|
| MolmoAct2 (DexHacker) | 29.7 | 39.0 | 1.3131 | 3.97 | 5 | 8 |
| WALL-OSS-0.5 (Generalist Robotics) | 28.5 | 38.9 | 1.3649 | 4.76 | 9 | 7 |
| DreamZero (World Model Lab) | 27.9 | 37.9 | 1.3584 | 5.79 | 11 | 6 |
| Spirit-v1.5 (VLAGO) | 25.9 | 34.4 | 1.3282 | 6.91 | 16 | 5 |
| DM0 (Embodied AI Institute) | 23.5 | 31.7 | 1.3489 | 5.89 | 18 | 2 |
| PI-0.5 (RoboReasoner) | 22.8 | 30.6 | 1.3421 | 5.64 | 23 | 2 |
| GigaBrain-0 (xembody) | 22.6 | 29.5 | 1.3053 | 5.48 | 21 | 1 |
| GR00T N1.5 (Humanoid Dynamics) | 20.5 | 28.1 | 1.3707 | 5.92 | 21 | 1 |

跨模型逐任务相关系数 ∈ [−0.131, +0.232]（F81）→ 强项不重叠。**推论**：单模型内部做**任务级路由**是合法且高杠杆的结构性红利；`observation.language` 就是路由键（F82）。

### SC3 地板决定名次（地板经济学）

末位四家"低于 25% 的任务数"16–23，头名 5（F93）；显著性分析显示头二差在噪声内、头尾差显著（F94）。**推论**：目标不是"全场平均 +1"，而是**把我们低于 25% 的任务数压到 <8**。标尺：全场逐任务中位数画像均值 **25.08**（其中 17 个任务 <25、0 个 >32）→ **若我们能对每个任务都做到"中位数 + 4"，均值即 29.08，仍低于头名 29.7**；换言之，**登顶需要"每个任务都不低于 30%"级别的地板**，而不是少数任务冲到 40%。这条把资源配置从"押注难题"改为"清洞"。

### SC4 时间与速度不是杠杆（剪掉一条旧路线）

corr(任务时长, 场均成功)=0.065、corr(m1 时长, m1 成功)=0.100；8 模型时长均值 43.7–45.2s（极窄）；评测时长 24.6–63.4s ≈ 演示 19.0s 的 2.31 倍（F95）。**推论**：绝大多数 episode 耗到时限；"更快完成"对成功率无贡献 → W3 的时间税权重降 0，只在破同分时保留弱权重；同时把继承的"71 chunks/episode"改为评测侧口径（按任务 24.6–63.4s，30Hz 控制 ≈ 740–1900 控制步）。

### 2.1 任务组合表（32 任务；场均=8 模型均值；最佳=单模型最高；差=最佳−场均）

| 任务 | 场均 | 最佳 | 差 | 是否有 ≥34% 食谱 | 建议动作 |
|---|---|---|---|---|---|
| 插网线 Plug In Ethernet | 17.7 | 27.5 | 9.8 | 无 | P0：接触/插入力矩代理 + 双点协同（抓线 30 + 抓口 30 + 插入 40） |
| 开锁 Unlock | 20.1 | 28.2 | 8.1 | 无 | P0：旋拧阶段力矩代理（拧钥匙 30 / 拨铁环 40） |
| 拼字 Spell robot | 21.8 | 34.0 | 12.2 | 有 | P1：抄录路径精修 |
| 整理文具 Organize Stationery | 22.5 | 33.1 | 10.6 | 有 | P1 |
| 开药瓶 Open Pill Bottle | 22.7 | 30.1 | 7.4 | 无 | P1：旋盖力矩代理 |
| 挂杯子 Hang the Cup | 23.0 | 38.4 | 15.5 | 有 | P0：抓把确认（50 分点）+ 挂放（50） |
| 挑电池 Pick Out Battery | 23.3 | 30.0 | 6.7 | 无 | P2 |
| 拉拉链 Zip Up | 23.4 | 33.4 | 10.0 | 有 | P1：双臂协调 |
| 装手机 Pack Phone | 23.9 | 31.9 | 8.0 | 无 | P2 |
| 整理铅笔盒 Organize Pencil Case | 24.1 | 30.3 | 6.2 | 无 | P2 |
| 折毛巾 Fold Towel | 24.1 | 32.1 | 8.1 | 有 | P1：双手协调 |
| 叠碗 Stack Bowls | 24.1 | 36.3 | 12.2 | 有 | P1 |
| 整理试管 Arrange Test Tubes | 24.1 | 34.4 | 10.2 | 有 | P1：三连放置（30/30/40） |
| 针管转移 Syringe Water Transfer | 24.6 | 29.4 | 4.8 | 无 | P2：抽取/注入两段 50 分 |
| 装包 Pack Bag | 25.3 | 31.4 | 6.1 | 无 | P2 |
| 插充电器 Plug Charger | 25.6 | 38.2 | 12.6 | 有 | P0：插入接触代理 |
| 收球拍 Store Racket | 25.6 | 34.2 | 8.7 | 有 | P1 |
| 工具箱收纳 Toolbox Storage | 25.8 | 30.7 | 4.9 | 无 | P2 |
| 清盘 Clear Plates | 25.9 | 34.4 | 8.5 | 有 | P1 |
| 整理工具 Organize Tools | 25.9 | 37.2 | 11.3 | 有 | P1 |
| 装娃娃 Pack the Doll | 26.1 | 37.0 | 10.9 | 有 | P1：柔性物体 |
| 整理书架 Organize Bookshelf | 26.6 | 33.0 | 6.4 | 有 | P2 |
| 拔网线 Disconnect Ethernet | 26.8 | 33.4 | 6.6 | 有 | P1：拔出力矩代理 |
| 水果分拣 Fruit Sorting | 27.0 | 35.5 | 8.5 | 有 | P1：双目标 |
| 颜色归位 Color Arrangement | 27.1 | 37.3 | 10.2 | 有 | P1 |
| 移除固定便签 Remove Pinned Note | 27.3 | 40.3 | 13.0 | 有 | P0：**拔钉需力**，点 1 为 50 分 |
| 水果入篮 Fruit Basket Collection | 27.8 | 32.4 | 4.6 | 有 | P2 |
| 收耳机 Store Earphones | 27.9 | 32.3 | 4.4 | 有 | P2 |
| 摆相框 Place Photo Frames | 28.0 | 42.0 | 14.0 | 有 | P0：DreamZero 42.0 的食谱待移植 |
| 纸杯堆叠 Paper Cup Stacking | 28.0 | 35.3 | 7.2 | 有 | P1：三连放置 |
| 传送带分拣 Conveyor Food Sorting | 29.1 | 37.5 | 8.4 | 有 | P1：最长任务（63.4s） |
| 整理纸杯 Stack Cups | 30.3 | 35.5 | 5.2 | 有 | P2 |

---

## 3. W11 CSS 详设

### 3.1 定位与不变量

W11 是**感知-诊断-决策**三段薄层，挂在 U9 盾之下、U10 证据层之上；不改主干权重，不新增训练。

- **I1（免训练）**：CFR/TILT 的标定是拟合/查表/逻辑回归，SAFE-ABORT 是状态机，FAILQ 是标注与排序——零梯度（协议排除法延续）；
- **I2（确定性）**：同一观测序列 + 同一配置 ⇒ 同一代理特征、同一状态转移（继承 U9-C4 确定性契约）；
- **I3（可退化）**：CFR 标定失败 → 退化为纯视觉抓取确认；TILT 不可用 → SAFE-ABORT 只保留 PREVENT 的速度限幅；FAILQ 无公开视频 → 退回自采诊断；全灭 → U10 行为；
- **I4（主干红线）**：不改 VLA 主干输入分布；CFR/TILT 以**旁路特征**形式进入（可选拼接到状态 token，或只喂盾）；
- **I5（离线性优先）**：在线新增仅 O(1) 计算与 O(1) 日志字段；单 chunk 在线税 > 0.1ms 即回退（E-U11.5）；
- **I6（词典序安全）**：`S_safe`（D 表 / A_t 保护集 / 盾裕度 k / k≥2）不可被任何账本或重定价动作改动（继承 U10 D3）；
- **I7（排序对齐）**：任何内部价值必须与**分任务成功率**主序一致；步骤分只作破同分与诊断（F79/F80）。

### 3.2 符号定义

```text
观测（评测 API，F82）
  I_t            4 路相机帧（native 480×640×3，可重采样）
  q_t^arm ∈ R^14   双臂关节角（7+7）
  q_t^lb  ∈ R^15   下肢本体（语义待探针确认，B34）
  x_t^ee  ∈ R^12   双末端位姿（xyz+rpy，base 系）
  g_t ∈ R^2        双夹爪开度
  u_t ∈ str        任务指令（路由键）
  a_{t-k:t}        帧栈历史（偏移由 obs_delta_indices 声明，F83）

代理量（W11 新增）
  dq_t = (q_t − q_{t-k}) / (k·Δt)                 有限差分速度（Δt 为控制周期）
  d2q_t = (dq_t − dq_{t-k}) / (k·Δt)              有限差分加速度
  e_t = q^cmd_t − q_t^arm                        指令-实测偏差（joint 空间）
  e^ee_t = x^cmd_t − x_t^ee                      指令-实测偏差（ee 空间）
  τ̂_t = M(q_t)·d2q_t + C(q_t,dq_t)·dq_t + g(q_t) 逆动力学力矩估计
  r_t = τ̂_t − τ^cmd_t                            接触/负载残差（相对量）
  κ_t = sigmoid(w·φ_t + b)                       接触置信度（标定）
  ζ_t = 1[滑移证据]                                滑移指示
  m_t = min(m_tilt_t, m_contact_t, m_reach_t)     稳定裕度（0..1）

得分点语义（F90）
  score_steps(τ) = {(text_j, w_j)}_{j=1..k(τ)}，Σ w_j = 100
  k(τ) ∈ {2,3}；2 点 50/50，3 点 30/30/40
  r̂_e = Σ_j w_j·1[点 j 达成]；ŝ_e = 1[全部点达成]

决策量
  V_point(e) = r̂_e/100                            部分分价值（稠密）
  V_rank(e) = ŝ_e                                排序价值（稀疏，主序）
  NetAbort(e) = 已达成点价值 − 放弃后续点期望价值 − λ_risk·(失稳致硬件风险)
```

### 3.3 X1 CFR（无传感器接触/负载代理）

**机制三路**：① 指令-实测偏差（等效力）；② 帧栈有限差分 + 逆动力学残差；③ 腕相机视觉接触证据（夹爪开度变化 × 目标在腕相机像面的位移）。三路以**逻辑回归/查表**融合为两个标量：接触置信度 κ（0..1）与滑移指示 ζ；外加一个相对负载标量 r̂（仅作相对量，F86/B39：K_eff 未公开，故不自称牛顿数）。

```python
class ContactForceResidual:
    """无传感器接触/负载代理；零训练，标定来自公开数据集与自采 episode。"""

    def __init__(self, gains, model, calibrator, fs_k=4):
        self.gains = gains
        self.model = model
        self.cal = calibrator
        self.k = fs_k

    def features(self, obs, prev_obs, q_cmd):
        dq = (obs.q_arm - prev_obs.q_arm) / (self.k * self.dt)
        d2q = (dq - self.prev_dq) / (self.k * self.dt)
        e = q_cmd - obs.q_arm
        tau_hat = self.model.inverse_dynamics(obs.q_arm, dq, d2q)
        tau_cmd = self.model.pd_equivalent_torque(q_cmd, dq, self.gains)
        r = tau_hat - tau_cmd
        grip = np.abs(np.diff(obs.gripper))
        visual = self.cal.visual_contact(obs.wrist_images, obs.gripper)
        return dict(e=e, r=r, grip_delta=grip, visual=visual)

    def step(self, obs, prev_obs, q_cmd):
        f = self.features(obs, prev_obs, q_cmd)
        kappa = self.cal.contact_prob(f)
        zeta = self.cal.slip_indicator(f)
        load = self.cal.relative_load(f)
        self.prev_dq = self.dq_cache
        self.dq_cache = (obs.q_arm - prev_obs.q_arm) / (self.k * self.dt)
        return ContactState(kappa=kappa, slip=zeta, load=load)
```

**接口工程要点**：`obs_delta_indices` 必须声明带历史的关节与下肢键（如 `{"observation.state.left_arm": [-4,-2,0], "observation.state.lower_body": [-4,-2,0], ...}`），否则无法算 dq/d2q（F83）；ee 控制空间下用 G1 臂 IK 把 `x^cmd` 映射为虚拟 `q^cmd`（资产来自 `unitree_model` / `unitree_mujoco`）。**能力边界**：joint 控制空间下 CFR 最强（q_cmd 直接可得）；ee 控制空间下退化为"EE 偏差 + 视觉"两路，精度下降（B39）。

### 3.4 X2 TILT（API 外的稳定性裕度观测器）

**对齐官方判据的语义**（F86）：官方 `bad_orientation` = "IMU 重力投影方向与竖直方向夹角 > 1.0 rad"。我们用可观测量重建同一语义的**代理**：骨盆/腰部朝向（由 `q^lb` 正运动学 + 零点标定）+ 躯干倾角变化率（帧栈差分）+ 图像地平线倾角（腕/头相机的轻量地平线回归，作独立校验）。得到两个量：倾角裕度 `m_tilt = clip(1 − |θ_t − θ_0| / θ_max, 0, 1)` 与角速度裕度 `m_rate = clip(1 − |θ̇_t| / θ̇_max, 0, 1)`；再与接触裕度 `m_contact = clip(1 − max(0, load − load_hi)/load_span, 0, 1)`、可达裕度 `m_reach`（末端目标超出舒适工作区的程度）取 min 得 `m_t`。

```python
class TiltObserver:
    """用 API 内可观测量复刻官方 bad_orientation 判据的语义（代理，不宣称等价）。"""

    def __init__(self, fk, zero_pose, theta_max=1.0, theta_rate_max=2.0):
        self.fk = fk
        self.zero = zero_pose
        self.theta_max = theta_max
        self.rate_max = theta_rate_max

    def step(self, obs, prev_obs):
        q_lb = obs.q_lb
        pitch, roll = self.fk.torso_tilt(q_lb, self.zero)
        theta = float(np.hypot(pitch, roll))
        dtheta = float(np.abs(theta - self.prev_theta) / (self.k * self.dt))
        self.prev_theta = theta
        horizon = self.horizon_tilt(obs.head_images)
        fused = 0.5 * theta + 0.5 * horizon
        m_tilt = float(np.clip(1.0 - fused / self.theta_max, 0.0, 1.0))
        m_rate = float(np.clip(1.0 - dtheta / self.rate_max, 0.0, 1.0))
        return Stability(m_tilt=m_tilt, m_rate=m_rate, theta=fused)
```

**注意诚实性**：`lower_body[15]` 的语义未确认（B34）——它可能是"12 腿 + 3 腰"的关节角（29-DoF 口径），也可能是别的组合；若它不含腰部姿态，则躯干倾角无法重建，TILT 退化为"仅腿部速度异常检测"。E-U11.1 是硬前置。

### 3.5 X3 SAFE-ABORT（得分点感知的止损/恢复状态机）

四态：**NORMAL → PREVENT → STABILIZE → (RESUME | ABORT)**。

```python
class SafeAbortFSM:
    """得分点感知的预防/稳定/恢复/止损状态机；ABORT 默认关闭（见 3.9）。"""

    def __init__(self, cfg, aligner, cfr, tilt, snapshotter):
        self.cfg = cfg
        self.aligner = aligner
        self.cfr = cfr
        self.tilt = tilt
        self.snap = snapshotter
        self.state = "NORMAL"

    def step(self, obs, model_out):
        contact = self.cfr.step(obs, self.prev_obs, self.q_cmd)
        stab = self.tilt.step(obs, self.prev_obs)
        m = min(stab.m_tilt, stab.m_rate, contact.margin(self.cfg))
        if self.state == "NORMAL" and m < self.cfg.m_lo:
            self.state = "PREVENT"
        if self.state == "PREVENT" and m < self.cfg.m_crit:
            self.state = "STABILIZE"
            self.snap.save(self.episode_id, "stabilize_entry")
        if self.state in ("PREVENT", "STABILIZE") and m > self.cfg.m_hi:
            self.state = "RESUME" if self.aligner.current_point_open(obs) else "ABORT"
        if self.state == "STABILIZE":
            return self.stabilize_action(obs, model_out)
        if self.state == "RESUME":
            return self.model_out_with_speed_cap(model_out, self.cfg.v_cap_prevent)
        if self.state == "ABORT":
            return self.hold_safe_pose(obs)
        return model_out

    def stabilize_action(self, obs, model_out):
        """收臂至中立位姿、腰部中立、冻结物体交互，等待裕度恢复。"""
        return self.hold_safe_pose(obs)

    def hold_safe_pose(self, obs):
        """保持安全位、不发起新得分点，以保住已达成得分点。"""
        return self.safe_pose_chunk(obs, self.cfg.hold_steps)
```

**止损净值判据**（把"放弃"变成可算的决策）：只有当
`已达成点价值 + 保住当前 episode 的期望收益 > P(继续)·(后续点期望价值) − 失稳风险代价`
时才进入 ABORT；否则优先 STABILIZE + RESUME。由于排序是**成功率优先**（F79），ABORT 的期望成功率代价必须以"放弃一次成功机会"计价，故默认 `ABORT` 关闭，只在"失稳风险代价 > 成功率代价"时由人审开启。

### 3.6 X4 FAILQ（公开运行记录 → 得分点级修复队列）

`runs.html` 提供逐集评测视频（F91）。我们要做的是**失败模式工程**，不是模仿对手：只用官方 `score_steps` 语义把每一集失败标注到"哪个得分点没达成"，得到逐任务逐点失败率表，再按"预期增益 / 修复成本"排序成队列。

```python
class FailQueueBuilder:
    """从公开 runs 视频构建得分点级失败队列；只用官方 score_steps 语义做标注。"""

    def __init__(self, info_store, model_ids):
        self.info = info_store
        self.model_ids = model_ids

    def collect(self, runs_index):
        entries = []
        for run in runs_index:
            steps = self.info.score_steps(run.task_slug)
            for ep in run.episodes:
                label = self.annotate(ep.video, steps)
                entries.append(dict(model=run.model, task=run.task_slug,
                                    point_fail=label.failed_point, partial=label.partial))
        return entries

    def annotate(self, video, steps):
        """用官方得分点文字做规则+模型混合标注，返回首个未达成点与部分分。"""
        events = self.detect_events(video)
        achieved = self.match_to_points(events, steps)
        failed = next((i for i, ok in enumerate(achieved) if not ok), len(achieved))
        return Label(failed_point=failed, partial=achieved)

    def prioritize(self, entries, field_mean):
        """优先级 = 潜在成功率增益 × (1 − 当前地板) / 修复成本估计。"""
        rows = []
        for task in field_mean:
            fails = [e for e in entries if e["task"] == task]
            if not fails:
                continue
            p_fail = self.point_failure_rate(fails)
            gain = self.estimated_gain(task, p_fail, field_mean[task])
            rows.append((gain, task, p_fail))
        return sorted(rows, reverse=True)
```

**边界与合规**：只使用公开可见的运行视频做**失败模式统计**（不复制对手权重、不复刻其私有数据、不训练对手模型的蒸馏）；标注 schema 全部来自官方 `score_steps` 文字（F90）。

### 3.7 与存量组件的接线

① `obs_delta_indices` 增加带历史的关节/下肢键（F83）→ CFR/TILT 的物理前提；② `action.pivot[7]` 语义探针（B35）→ 若含腰姿/高度，SAFE-ABORT 的 STABILIZE 才能"主动纠正"而非仅"冻结"；③ U9 G2 证书准入新增两项：`max load ≤ load_hi`、`m ≥ m_crit`，否则 chunk 不下发；④ U8-A2 快照在 STABILIZE 入口保存 → RESUME 的恢复点；⑤ U7 W7 增加 `official_score_steps` 与 `object_state`（抓住/滑移）字段；⑥ U10 X2 记账货币改为得分点向量（r̂ 稠密、ŝ 对齐排序）；⑦ U10 X1 DCA 回放的指标源加入 κ/ζ/m 与得分点事件；⑧ U10 X3 的 Goodhart 报警改盯"内部价值涨但分任务成功率不涨"；⑨ W1 按 F84 固化 N 端口与并发/隔离。

### 3.8 复杂度与预算

| 模块 | 时间 | 空间 | 在线影响 |
|---|---|---|---|
| CFR 特征 | <0.15ms/step（14 维矩阵运算 + 4 帧缓存） | <2KB | 计入 E-U11.5 预算 |
| TILT | <0.08ms/step（15 维 FK + 差分） | <1KB | 同上 |
| SAFE-ABORT | <0.02ms/step（状态机） | O(1) | 同上 |
| 帧栈传输 | +2~4 帧/键（我方声明，评测端承担传输） | 线路增大 | 需评估 F85 延迟 |
| FAILQ（离线） | 每任务每模型 ~30 集 × ~20s/集人工/模型标注 ≈ 数小时/模型 | 标注表 <1MB | 0 |
| 逆动力学模型 | G1 29DoF 刚体模型（CPU，12ms/次，离线或 200Hz 异步） | <5MB | 异步摊销 |
| 32 任务 info.json | 32 次 HTTP，分钟级一次性 | <20KB | 0 |

在线合计目标 **< 0.3ms/step**（远小于 43ms 窗口负担，且 E-U11.5 设门：>0.1ms/chunk 即回退该项）。评测窗口按 F95 修正为按任务 24.6–63.4s（30Hz ≈ 740–1900 步）。

### 3.9 正确性论证

**命题 D7（代理单调性）**：在刚性 PD 下，外力增大使 `e = q^cmd − q^obs` 单调增大，故 κ 随真实接触强度单调不降（标定集内经验验证，E-U11.3）。*证*：PD 平衡点满足 `K_p e = τ_ext`，`K_p > 0` ⇒ `e ∝ τ_ext`。∎（前提：臂刚度近似恒定，B39 记为近似）

**命题 D8（判据语义对齐而非等价）**：TILT 复刻官方 `bad_orientation` 的**判据语义**（"姿态偏离竖直超过阈值"），但以骨盆 FK + 图像地平线替代 IMU，故只主张"语义对齐、标定后触发时刻接近"，不主张数值等价。*证*：官方判据基于重力投影方向；骨盆姿态与重力方向的关系由运动链决定，零点标定消除偏置；剩余误差由 E-U11.4 实测的触发时刻偏差 δ_t 量化。∎

**命题 D9（止损不降排序）**：若 ABORT 仅在"已达成点价值 > 继续期望成功率收益 + 风险代价"时触发，则单集期望成功率损失 ≤ 放弃的后续点成功概率差；同时 PREVENT 分支不改变成功率分布、只减少失稳导致的失败 ⇒ 系统总成功率不下降（以期望计）。*证*：ABORT 条件下 `E[Δŝ] ≥ 0`；PREVENT 不改变正常轨迹（限幅只在裕度低于阈值时生效，而该状态下失稳概率更高）。∎（风险：阈值标定不当会违反前提，E-U11.6 专门检验）

**命题 D10（队列优先级的因果性）**：FAILQ 队列的每一条都对应"公开证据中的高频首个失败得分点"，因此修复动作可定向到具体点，而非整体重训；每条队列项都绑定一个验收实验（E-U11.7）与一个回退路径（纯配置回退，U10 D2 谱系归纳）。

### 3.10 失效边界

- **CFR 失效**：关节刚度未知（B39）⇒ κ 只能自校准；若控制空间为 `ee` 且 IK 不准，e^ee 失真 ⇒ 降级为纯视觉抓取确认（I3）。
- **TILT 失效**：`lower_body[15]` 若不含腰姿（B34）⇒ 躯干倾角不可重建 ⇒ TILT 退化为"腿部速度异常"，SAFE-ABORT 只保留 PREVENT 限幅。
- **pivot 语义未知**（B35）⇒ STABILIZE 只能"冻结 + 收臂"，不能"主动扶正" ⇒ 恢复成功率受限（诚实标注为能力上限）。
- **FAILQ 覆盖度未知**（B38）⇒ 若只公开成功集，队列退化为"成功模式参考"，无法标定失败点 ⇒ 退回自采诊断（工期天级）。
- **止损与排序的张力**（F79 成功率优先）⇒ ABORT 默认关闭；任何启用需人审并写审计链（继承 U3 精神 + U10 X3 重定价钩子）。
- **代理被策略"骗过"**：策略可能学会触发 PREVENT 来规避困难阶段（reward hacking 的近亲）⇒ 对策：PREVENT 触发率进入监控，若某任务 PREVENT 率异常高而成功率不升 → 触发 Goodhart 审计（U10 X3）。

---

## 4. 创新点清单（持续迭代 · 每点含动机/差异/可行性/资源/步骤/风险）

### I11-1 · 得分点级失败模式挖掘与修复队列（X4 FAILQ）
- **动机**：F80/F90 证明"步骤分"本质是得分点部分分；F96 显示约 18.6% 的 episode 已拿到第一得分点；F93 显示 7 个任务全场最佳 <31%。任务粒度太粗（32 任务）无法指导修复，点粒度（32×2~3 = 约 80 个得分点）才是最小作战单元。
- **与现有方案的差异**：头部方案的做法是"更大的通才 + 更多数据"；本点是**公开证据 → 点级失败率 → 定向修复**的工程闭环，且信息来源是官方运行记录与官方得分点语义，不涉及对手模型。
- **技术可行性**：高（信息源 F91 + 语义源 F90 均为官方公开；标注可用规则 + 现成 VLM 辅助，人工抽检）。
- **所需资源**：数据 = 公开 runs 视频 + 32 个 info.json；算力 = CPU 视频抽帧 + 离线 VLM 标注（可选）；接口 = 仅 HTTP。
- **落地步骤**：① 32 个 info.json 全量入库（分钟级）；② 写 runs 索引抓取器；③ 定义标注 schema（以 score_steps 文字为准绳）；④ 抽检一致性（双标注 ≥85% 一致）；⑤ 生成队列并与 E-U11.7 验收绑定。
- **风险**：B38 覆盖度未知；若视频仅公开成功集，队列失效（缓解：退回自采诊断，先做 8 个 P0 任务的自采失败集）。

### I11-2 · 无传感器接触/负载代理（X1 CFR）
- **动机**：F82/F88——接口与数据双侧都没有 τ，而"抓住网线""抓起锁""拔工字钉""拧钥匙"都是接触事件；头部方案的输入里没有接触通道。
- **与现有方案的差异**：把"力矩传感"从**硬件需求**改写为**观测重建问题**：指令-实测偏差（PD 平衡点）、帧栈有限差分 + 逆动力学残差、腕相机视觉证据三路融合；零训练，可插在任意主干旁。
- **技术可行性**：中高（数学通路清晰；难点在标定与 ee 控制空间下的 IK 误差）。
- **所需资源**：数据 = 官方 32 数据集（q/EE/action）+ 自采标定集（数十集）；算力 = CPU 线性代数；接口 = `obs_delta_indices` 增加帧栈（我方声明，评测端承担传输，F83）。
- **落地步骤**：① 帧栈声明与 dq 噪声测量；② 用公开数据集构造"理想跟踪误差"标签；③ 标定 κ/ζ 与相对负载；④ 影子模式只记录不干预；⑤ 接入 G2 证书（限值）与 SAFE-ABORT。
- **风险**：B39（刚度未知 → 只做相对量）；帧差分噪声；ee 空间 IK 误差（缓解：先在 joint 控制空间验证）。

### I11-3 · API 外的稳定性裕度观测器（X2 TILT）
- **动机**：官方用 IMU 判跌倒（F86）却不在接口里暴露（F82）；失衡会连带毁掉已得分点（F96）与机器人资产。
- **与现有方案的差异**：官方是"机内感知 + 机内保护（停机）"，我们是"机外代理 + 策略级预防（限幅/收臂/暂停）"，目标从"保护机器人"变成"保护得分点"。
- **技术可行性**：中（依赖 B34 语义；FK 可用 G1 资产；图像地平线可轻量实现）。
- **所需资源**：数据 = 一次真机静置零点标定（各姿态 ~30s）+ 自采倾倒/失衡片段；算力 = CPU FK；接口 = `lower_body` 帧栈。
- **落地步骤**：① E-U11.1 语义探针；② FK 倾角代理；③ 零点标定；④ 图像地平线独立校验；⑤ 与官方判据语义对齐文档化（不宣称等价，D8）。
- **风险**：B34/B35；若 `lower_body` 不含腰姿则能力降级（诚实标注上限）。

### I11-4 · 得分点感知的止损与恢复状态机（X3 SAFE-ABORT）
- **动机**：F95 显示失败主形态是"耗尽时限"，F96 显示约 1/5 episode 处在"拿到第一点"状态；一次失稳会把剩余点一起带走。
- **与现有方案的差异**：U9 的 G1/G2 盾只管"下一步是否安全可执行"，本点把它升级为**跨时间四态机 + 点价值感知的放弃决策**，并与 A2 快照（恢复点）、DCA 回放（归因）对接。
- **技术可行性**：中（状态机简单，难在阈值标定与"何时值得放弃"的净值计算）。
- **所需资源**：数据 = 自采失衡/抓空 episode；算力 = CPU；接口 = 无新增。
- **落地步骤**：① PREVENT 限幅剖面（EE 空间限速 + 目标回工作区）上线影子；② 阈值标定；③ STABILIZE + RESUME（接 A2 快照）；④ ABORT 保持关闭、人审开启。
- **风险**：与成功率优先排序的张力（D9 前提依赖阈值正确）；过早止损损失成功率（缓解：ABORT 默认关闭 + m=2 有界后悔模式）。

### I11-5 · 地板经济学：任务组合与"清洞"式资源分配（portfolio）
- **动机**：F93/F94——名次差主要来自头尾；末位模型 16–23 个任务低于 25%；头二差在噪声内。
- **与现有方案的差异**：从"整体提升平均能力"改为"逐任务消除地板洞"，排序准则从"平均"改为"低于 25% 的任务数"。
- **技术可行性**：高（纯分析 + 清单）。
- **所需资源**：数据 = `leaderboard_data.json` 快照；算力 = 忽略不计；接口 = HTTP。
- **落地步骤**：① 建立榜单快照与显著性复算脚本；② 生成 32 任务地板表；③ 与 FAILQ 队列合并成统一优先级；④ 每轮只推 Top-5 修复项。
- **风险**：榜单样本量与任务难度可能随赛季变动（F93 依赖当前快照）→ 每次更新重算。

### I11-6 · 协议内的帧栈工程（FRAME-STACK TAXONOMY）
- **动机**：F83——`obs_delta_indices` 同时决定"发什么"和"怎么堆"，这是我们在协议内唯一能定制的**物理采样**通道；CFR/TILT/速度估计全部依赖它；F85 又提醒延迟与传输成本会被观察。
- **与现有方案的差异**：把帧栈从"工程细节"提升为**一等设计变量**：按任务/按子阶段自适应帧栈（接近期密集、远期稀疏），在观测带宽与代理精度之间做显式预算。
- **技术可行性**：高（协议内允许）。
- **所需资源**：数据 = 公开数据集的历史帧；算力 = 忽略；接口 = `obs_delta_indices` 声明（评测端执行）。
- **落地步骤**：① 固定基线帧栈（[-4,-2,0]）；② 测量端到端延迟与稳定性（F85 口径）；③ 自适应帧栈 A/B（影子）；④ 写入提交元数据与文档。
- **风险**：带宽/延迟上升触发 F85 的"可见扣分面"；缓解：只对需要的键声明历史，并对图像与状态分别设策略。

### I11-7 · 世界模型合成"五轴泛化"数据（留枝，P2，不进默认配置）
- **动机**：F89 的 WBT SMPL 数据集（人动/全身）+ F91b 的 WMA-0 官方世界模型（Simulation Engine）→ "人为干扰轴"与"未见物品轴"可以合成，而不是等真机数据。
- **与现有方案的差异**：头部方案用更大 VLA + 更多真机数据；本点是**用官方世界模型在 simulation 模式定向补齐泛化轴**。
- **技术可行性**：中低（simulation 模式质量、域差距、与 UniBot 场景一致性均未验证）。
- **所需资源**：数据 = WMA-0 + G1 USD 资产；算力 = GPU 仿真渲染（预算需单列）；接口 = 无。
- **落地步骤**：① 评估 simulation 模式能否产出符合 F90 `generalization` 注记的 episode；② 小规模试产 2 个任务；③ 若域差距指标不达标则关闭本枝（诚实出口）。
- **风险**：域差距 + 算力预算 + 与 I11-1 的收益重叠（同一批失败模式）。

---

## 5. 推导与预算汇总

### 5.1 在线时间账（重标定，F95 更正）

$$T_{ep} \approx \text{任务评测时长} \in [24.6,\ 63.4]\ \text{s},\quad \text{控制步} \approx 30\text{Hz} \times T_{ep} \in [740,\ 1900]$$

W11 在线新增：帧差分 + FK + 状态机 ≈ **<0.3ms/step**（目标），相对 30Hz 控制周期（33ms）可忽略；E-U11.5 设门（>0.1ms/chunk 即回退该项）。继承的"19s / 71 chunks"口径**作废**（F95）。

### 5.2 窗口与延迟账

窗口负担沿用 U7-U10（τ_WP ≈ 43.1ms/窗口）；W11 不进入 VLA 前向路径，仅旁路特征 + 盾判定 → 对主干窗口 **+0**；帧栈增大传输量（F83/F85），需测端到端 p50/p95 与波动，波动是可见指标。

### 5.3 端口与并发账（F84）

N 台真机 → N 个连续端口（8765…8765+N−1）；共享模型 + N 端点分发：并发请求需队列/批处理，**状态按端口隔离**（每端口一份 history/前倾状态/账本游标）。延迟预算按 N 路共享后端的最坏排队时延设计。

### 5.4 离线算力账

| 项目 | 代价 | 频率 |
|---|---|---|
| 32 × info.json 入库 | 分钟级 | 一次 + 任务集更新时 |
| 榜单快照与复算 | <10s | 每次榜单变化 |
| FAILQ 视频抽帧 + 标注 | 数小时/模型（离线） | 每轮 1 次 |
| CFR 标定（公开数据集 + 自采） | 数小时 CPU | 一次 + 换手型 |
| TILT 零点标定 | 一次真机静置 ~5 分钟 | 一次 |
| DCA 回放台（含 CSS 特征源） | ≤2h CPU/夜（U10 口径） | 每验证轮 |

### 5.5 内存与存储

代理状态 <5KB/端口；FAILQ 标注表 <1MB；官方 32 任务 score_steps + generalization <20KB；W7 记忆库 180MB 不变。

---

## 6. 实验设计 v11（新增 E-U11.x；E-U1.x-E-U10.x 全部继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U11.1** | **`lower_body[15]` 语义探针（P0 前置）**：静置 + 已知姿态动作下记录 `lower_body` 序列，比对 G1 29DoF 关节布局，判定是否含腰姿/速度/基准 | 若不含腰姿 → TILT 降级为腿部速度异常（记录上限，不硬造） |
| **E-U11.2** | **`action.pivot[7]` 语义探针**：逐维单变量扫描（各维单独变化），记录机器人姿态/高度/朝向响应 | 至少识别出"高度/朝向"两维即可支撑 STABILIZE 的主动纠正；否则 STABILIZE 仅冻结 |
| **E-U11.3** | **CFR 标定与单调性**：用公开数据集构造理想跟踪误差标签 + 自采接触/滑移片段，检验 κ 对真实接触强度的单调性（Spearman ≥0.6）与滑移检出 F1 ≥0.7 | κ 单调性 Spearman ≥0.6 且滑移 F1 ≥0.7；否则 CFR 只保留"接触发生"二值 |
| **E-U11.4** | **TILT 语义对齐**：以官方 `bad_orientation` 语义为参照，检验代理触发时刻与真实倾倒时刻的偏差 δ_t | δ_t ≤ 0.5s 且漏报率 ≤10%；否则只作趋势量不作阈值触发 |
| **E-U11.5** | **在线预算门**：全栈影子会话剖析在线税与端到端延迟分布（p50/p95/波动，对齐 F85 口径） | 在线新增 ≤0.1ms/chunk 且延迟波动不劣于基线；否则回退违规项 |
| **E-U11.6** | **止损不下滑门**：影子回放/真机影子比较 {NORMAL, +PREVENT, +PREVENT+STABILIZE, +ABORT} 四臂在分任务成功率上的差异 | PREVENT 臂成功率不降；ABORT 臂若使成功率下降 >1 点则维持关闭（对应 D9 前提检验） |
| **E-U11.7** | **队列收益门**：取 FAILQ 队列 Top-5 修复项，各做一个定向修复（配置/先验/局部数据），在留出任务上验证点级失败率下降 | 每项点级失败率下降 ≥10 个百分点，且无副作用；否则该队列项作废（防止把噪声当信号） |
| **E-U11.8** | **榜单复算一致性**：快照脚本对同一份 `leaderboard_data.json` 复算 k_model、逐任务相关、oracle 差、显著性 | 复算值与人工核对一致（差 <0.01）；否则快照器不可信，暂停以其为决策依据 |
| **E-U11.9** | **帧栈代价门**：[-4,-2,0] / [-8,-4,-2,0] / 稀疏三种声明下的传输量、延迟与 κ 质量 | 最优声明相对基线的 κ 质量提升 ≥5%，且延迟 p95 不恶化 >10%；否则回退基线 |

**止损点**：E-U11.1 失败 → TILT 降级；E-U11.2 失败 → STABILIZE 仅冻结；E-U11.3 失败 → CFR 退回二值接触；E-U11.4 失败 → TILT 不参与阈值触发；E-U11.5 失败 → 违规项回退；E-U11.6 失败 → ABORT 永久关闭；E-U11.7 失败 → 队列项作废并回退；E-U11.9 失败 → 固定基线帧栈。

---

## 7. 风险登记簿 v11（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R53** | `runs.html` 覆盖度不足（只放成功集/少量样本）（B38） | FAILQ 队列样本量塌缩 | 中高 | FAILQ 降级为"可选加速器"；主路径改为自采诊断（8 个 P0 任务先做） |
| **R54** | `lower_body[15]` 不含腰姿（B34） | TILT 能力降级 | 中 | E-U11.1 前置；降级后只做腿部速度异常，不硬造倾角 |
| **R55** | `action.pivot[7]` 语义不明（B35） | 无法主动纠正失衡 | 中 | E-U11.2 前置；STABILIZE 最小实现只做冻结+收臂 |
| **R56** | 止损与"成功率优先"排序冲突（D9 前提被破坏） | 止损反而降名次 | 中 | ABORT 默认关闭 + 人审 + E-U11.6 门 + 每集净值日志 |
| **R57** | 代理被策略性滥用（触发 PREVENT 规避难点） | 成功率不升反降 | 中低 | PREVENT 触发率监控 + Goodhart 审计（U10 X3）+ E-U11.6 |
| **R58** | 帧栈增大传输/延迟，触碰 F85 的可见指标 | 可信度/延迟被展示扣分 | 中 | E-U11.5 + E-U11.9 双门；只对必要键声明历史 |
| **R59** | 榜单快照过期（F93 依赖当前赛季） | 资源分配基于过时难度 | 中 | 快照器带时间戳 + 每次更新重算（E-U11.8） |
| **R60** | 头部方案跟进同一代理通道 | 创新性被稀释 | 低 | 我们的差异点不是代理本身，而是"代理 × 得分点队列 × 官方判据语义对齐"的闭环与公开的失效分析 |
| R49-R52 | 继承 U10（回放保真 / 官分语义误差 / 负迁移 / 仪器税） | 同前 | — | 同前 |
| R40-R47、R25-R39、R1-R24 | 继承 U9/U7-U2 | 同前 | — | 同前 |

---

## 8. 剪枝与留枝（U11 版）

- **新增留枝**：X4 FAILQ 抓取器与标注 schema（P0）；X1 CFR v0（抓取确认 + 相对负载，P0）；X2 TILT 语义探针与倾角代理（P0）；X3 PREVENT 限幅剖面（P1）；X3 STABILIZE/RESUME（P1，依赖 A2 快照）；I11-5 任务地板表与榜单快照器（P1）；I11-6 帧栈分类学（P1）；I11-7 WMA-0 合成评估（P2）。
- **显式剪枝（有据）**：真力矩/力矩传感闭环（接口与数据双侧无 τ，F82/F88）；调用机内 FSM 起身/下蹲（远程不可达，F87）；训练通用跌倒恢复策略（无仿真/无 reset 语义、失败分布随任务而异）；速度/时间税作为主杠杆（corr 0.065/0.100，F95）；把步骤分当独立优化目标（≡ k×成功率，F80）；"训更大通才 VLA"作为主路线（逐任务去相关 + 无算力，F81）。
- **维持剪枝**：通用物理仿真器、VLA 上本体、换 RL 算法、量化优先、梯度式在线学习、大规模域随机化、MoveIt/CBF/学习式抓取检测、全身自碰、动态障碍预测、RLHF/MAML/真机在线 A/B 消融。

---

## 9. U12 轮待办

1. **U9/U10 结转**：参赛手册获取（F74 登录飞书；同时补 B34/B35/B36）；U8 全项；e_t(v) 标定；G2 CCS / G1 原型；W10 DCA 回放台 + 保真门 E-U10.1；W7 schema 扩展；论文 P\* 一页 + 方法学一节；
2. **32 任务 `score_steps`/`generalization` 全量入库 + 榜单快照器（P0）**；
3. **X1 CFR v0（P0）**：帧栈声明 + dq 噪声测量 + 抓取确认特征 + 离线标定；
4. **X2 TILT v0（P0）**：E-U11.1/E-U11.2 两个语义探针 + 骨盆倾角代理 + 零点标定；
5. **X4 FAILQ 抓取器（P0）**：runs 索引 + 标注 schema + 一致性抽检；
6. **X3 PREVENT 限幅剖面（P1）** + E-U11.5/E-U11.6 门；
7. **任务地板清单与统一优先级队列（P1）**：合并 FAILQ 与榜单分析，输出每轮 Top-5；
8. **WMA-0 合成评估（P2）**；
9. **U10 X3 的 λ 塌缩改造（P1）**：Goodhart 报警改盯分任务成功率，τ_rob 三角点扫描下线。

---

## 10. U11 一句话押注

**本轮最值得押注的是"得分点级失败队列 + 无传感器接触/稳定代理"：F90 的官方 score_steps 把"任务成功"拆成 2–3 个可计价子目标（F80 又证明步骤分只是成功率的派生量，F79 证明排序是成功率优先的字典序），F78/F81 的公开榜单则证明跨模型逐任务能力几乎零相关（oracle +4.26 点、冠军任务分布 8/7/6/5/2/2/1/1），因此最小作战单元不是"32 个任务"而是"约 80 个得分点"；用 F91 的公开 runs 逐集评测视频做失败模式标注得到修复队列，用 F82/F88 确认接口与数据双侧**没有力矩**这一事实，反推出 CFR（指令-实测偏差 + 帧栈有限差分 + 逆动力学残差）与 TILT（对齐官方 `bad_orientation` 的 API 外代理）两条头部方案完全没有的感知通道，再用 SAFE-ABORT 把感知变成预防与止损——四件套零训练、在线 O(1)、不动主干，验收仍走 W10 的确定性配对回放。**

**当前方案最大风险**：X4 FAILQ 的信息前置完全依赖 `runs.html` 何时开放逐集评测视频（F91/F38，若只放成功集或只放少量样本，失败模式标注的样本量会塌缩到无法标定阈值）；缓解是把 FAILQ 降级为"可选加速器"而非必需输入——即使没有公开视频，X1/X2 仍可在我们自采的失败 episode 上完成标定，只是修复队列的先验从"公开情报"退回"自采诊断"，工期从小时级回到天级；同时 X3 的止损分支在成功率优先的排序口径下（F79）天然有"牺牲成功率保部分分"的张力，必须默认关闭 ABORT、只开 PREVENT，并把 ABORT 的启用阈值写成显式人审项（R56）。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U11 轮想法区：UniBot 参赛创新点 · 灵感循环第 11 轮

**灵感词**：UniBot世界挑战赛、力矩传感、跌倒恢复
**谱系定位**：U1 立感知地基（SC2M）→ U2 立执行内核（I2/I9/I10）→ U3 元层审计与探针飞轮 → U4 立感知几何层（VIGIL）→ U5 立基础设施杠杆（W1 FLEET-SERVE / W2 底盘纪律 / W3 几何奖励）→ U6 立纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）→ U7 立内容层（W7 OBJECT-BRIDGE / T2 两阶段课程 / W5 v2 SPEC-EXEC）→ U8 立现场时段层（W8 LIVE-ADAPT：A1 SCENE-MIRROR / A2 CHECKPOINT-ETIQUETTE / A3 TOOL-BANDIT）→ U9 立认证盾（W9 CERT-GRASP：G1 MC-GPE / G2 CCS / 认证下探索）→ U10 立证据层（W10 ACCORD：X1 DCA 配对消融 / X2 HEIR 记分账本 / X3 S-ALIGN 官分对齐）。**本轮是 U1-U10 里第一次拿到"可对标的公开战场"**：榜单 JSON、逐任务得分点语义、评测 API 观测/动作目录、官方运行时保护原语、官方数据集组织方式，全部落地。状态文件谱系已到 U10，故按 **U11 深化**处理（延续而非推倒重来）；提示词所称"第 1 轮"按会话内计数理解，不改变文件谱系约定（U8/U9/U10 先例：状态文件谱系优先）。

---

## 0. 本轮先做的方向纠偏（三个词各有一个致命误读）

**「UniBot世界挑战赛」的误读**：把它当"背景词"→ 只写比赛介绍、只盯模型架构。纠偏：本轮把它当**评测协议的数学结构**来解。榜单一旦公开，赛制就不再是黑箱：8 个通才模型、32 任务逐任务成功率/步骤分/时长全量可读。于是"该做什么"从"训更强的 VLA"变成"**在已知的计分函数与已知的对手画像下，重新分配有限注意力**"。这条纠偏的产物不是新模型，而是一套**可证伪的胜负判据**（见 §3 的 SC1-SC4）。

**「力矩传感」的误读**：最容易滑向"给 G1 加关节力矩传感器 / 用力矩做抓取闭环"。纠偏：**评测接口层根本不存在力矩**。`unibot_submission` 的观测目录只有 4 路相机 + 双臂关节角 + 双端位姿 + 双夹爪开度 + 下肢本体 15 维 + 指令文本；**没有 τ、没有 IMU 姿态、没有角速度、没有温度、没有电量**（F82）。更关键的是**数据侧同样没有**：官方挑战数据集是 LeRobot v3.0，状态只有 `robot_q_current[36]`（根位姿 7 + 29 关节）与 `hand_state[12]`，动作是 `frame_axis[24×3]` 与 `hand[12]`，**不含任何力/力矩/IMU 字段**（F88）。所以"用力矩"不是"加传感器"，而是"**从可观测信号反演出力矩代理**"：指令-实测偏差、有限差分运动学、逆动力学残差、腕相机视觉接触证据。这是本轮第一个真正的创新缝隙——头部方案（MolmoAct2 / WALL-OSS / DreamZero / Spirit-v1.5 / DM0 / π0.5 / GigaBrain / GR00T）全是"像素 + 状态"通才 VLA，它们的输入张量里**不存在接触/负载通道**，而这恰好是 32 个任务里大量得分点（"抓住网线""抓起锁""拔工字钉""拧动钥匙"）的真实瓶颈。

**「跌倒恢复」的误读**：最容易滑向"训练一个起身策略"或"调用 Unitree 的 StandUp()"。两条都不成立：(a) `StandUp()/Sit()/BalanceStand()` 属于机器人**本体的 ai sport service**，评测是远程 observation→action API，我们只能回 `action.*` 数组，**无法调用机内 FSM**（F87）；(b) 桌面任务中"跌倒"的主形态不是整机倒地，而是**臂-桌碰撞引发的失衡、躯干倾覆、抓空后失控摆动**——把它读成"摔倒再爬起来"会完全跑偏。纠偏：把"跌倒恢复"读作**"稳定性可观测性 + 分级止损"**：用接口内可得的 `lower_body[15]` 与帧栈差分重建躯干倾角裕度，对齐宇树官方 `bad_orientation`（IMU 重力投影，limit=1.0 rad）的判据语义（F86），在**失衡发生之前**做预防式限幅，在**失衡不可逆时**做得分点感知的止损。

**纠偏结论**：三个词合成一个产物——**W11 CONTACT-STABILITY SHIELD（CSS）**，四件套共用一根"得分点语义"锚杆（F90）：
- **X1 CFR**（力矩传感 → 无传感器接触/负载代理）：把"不可观测的力"变成"可观测的代理特征"，直接服务于抓取确认、滑移检测、限力接近；
- **X2 TILT**（跌倒恢复 → 稳定性裕度观测器）：把官方的 IMU 判据翻译成 API 内可算的代理，把"被动保护"变成"主动预防"；
- **X3 SAFE-ABORT**（止损/恢复状态机）：PREVENT / STABILIZE / RESUME / ABORT 四态，且**止损决策带得分点价值**；
- **X4 FAILQ**（UniBot世界挑战赛 → 公开运行记录的失败模式挖掘）：用 `runs.html` 的逐集评测视频 + 官方 `score_steps` 语义，把失败标注到**得分点**粒度，产出可排序的修复队列。

四件套全部**零训练**、在线开销 O(1)、不动主干权重，且共享一个反事实归因通道（W10 X1 DCA 配对回放）来验收。

---

## 1. 本轮联网核查摘要（先核实、再研究 · 检索日期 2026-12-12）

### 1.1 赛事侧（本轮最重要的信息跃迁）

| # | 核实的一手事实 | 来源 |
|---|---|---|
| **F78** | **榜单已公开**（此前 F76"Coming Soon"被推翻）：站点首页脚本直接 fetch `leaderboard_data.json`，其中含 8 个**通才**模型的 32 任务逐任务 `avg_success_rate` / `avg_step_score` / `avg_duration_sec`；`specialist` 赛道为空数组。头名 MolmoAct2 (DexHacker) **29.7%** / 步骤分 39.0 / 44.02s；2 WALL-OSS-0.5 (Generalist Robotics) 28.5 / 38.9；3 DreamZero (World Model Lab) 27.9 / 37.9；4 Spirit-v1.5 (VLAGO) 25.9 / 34.4；5 DM0 23.5 / 31.7；6 PI-0.5 22.8 / 30.6；7 GigaBrain-0 22.6 / 29.5；8 GR00T N1.5 20.5 / 28.1 | https://unibot.unitree.com/leaderboard_data.json ；https://unibot.unitree.com/index.html （首页内联脚本） |
| **F79** | **排序口径落地**：首页脚本按 `(avg_success_rate desc, avg_step_score desc)` 排序；榜单页文案为"按平均成功率与步骤分**综合**排序"，支持按用户/模型/**任务**筛选 → 实为**成功率优先、步骤分破同分**（字典序），不是加权求和 | https://unibot.unitree.com/index.html ；https://unibot.unitree.com/leaderboard.html |
| **F80** | **步骤分是成功率的单调派生量**：对每个模型，`avg_step_score / avg_success_rate` 在其 32 个任务上是**常数**（k=1.3131/1.3649/1.3584/1.3282/1.3489/1.3421/1.3053/1.3707；模型 1 的 32 任务相关系数 **r=1.000000**，k 标准差 0.00011）→ 步骤分不含任何任务级的额外信息 | 本地计算，源 F78 |
| **F81** | **跨模型逐任务成功率几乎零相关**：头名与其余 7 名的逐任务相关系数 ∈ [−0.131, +0.232]，中位 ≈ +0.10 → **不存在"通用能力"单一轴**；逐任务 best-of-8 oracle 均值 **33.96**（比最强单模型 +4.26） | 本地计算，源 F78 |
| **F82** | **评测 API 观测目录（决定一切可行性的地基）**：`observation.images.cam_{left,right}_high` / `cam_{left,right}_wrist`（480×640×3）、`state.left/right_arm[7]`、`state.left/right_ee_pose_gripper_base[6]`、`state.left/right_gripper[1]`、`state.lower_body[15]`、`observation.language(str)`。**无 τ / 无 IMU / 无角速度 / 无温度 / 无电量 / 无关节速度**。动作：`left/right_gripper[1]` + `pivot[7]` + (`left/right_arm[7]` **或** `left/right_ee_pose_gripper_base[6]`，二选一互斥) + `meta.token` | https://github.com/unitreerobotics/unibot_submission （README.md，v2，2026-08-21） |
| **F83** | **帧栈与缩放由我方声明**：`obs_delta_indices` 同时决定"发哪些观测"与"如何时序堆叠"（偏移 ≤0 严格递增，历史不足用首帧补齐），`image_resize` 由评测端 `cv2.resize` 执行；v2 提交明确支持"基于观测的帧跳变堆叠" → **我们可以在协议内自选时间窗**，这是速度/接触代理的物理前提 | 同上 |
| **F84** | **多机器人端口契约**：评测跨 **N 台真机随机顺序**执行，每台固定端口，必须暴露 **8765 … 8765+N−1 共 N 个连续端口**，端口数必须与机器人数**完全相等**；推荐"一个共享模型 + N 个轻量端点分发"，注意**并发**（多端口同时调用）与**状态隔离**（每端口一个 episode） | 同上 README §5 |
| **F85** | **可信度是公开维度**：评测方会采集 per-step 响应延迟及其波动、返回动作的统计规律性，并**可能与结果并列展示** → 延迟抖动与动作异常是"可见扣分面"，不只是工程洁癖 | 同上 README §6 |
| **F90** | **官方 32 任务资产机读**：站点 JS 给出 32 个 slug 与 `tasks_v2/<slug>/info.json`（task_id、难度 Easy/Medium/Hard、双语名与描述、`scoring_points`/`score_steps` 每点分值、`generalization` 注记、≥5 示例 episode）。**2 点任务 50/50；3 点任务 30/30/40**（站点 JS 以 [30,30,40] 为 3 点默认，并注明分值源自官方任务表）。`generalization` 按任务给出 `unseen_object_3` / `human_1_note` / `human_4_note`（**逐任务的人为干扰脚本**，如插网线："把网线移开"/"把插口移开"；开锁："锁向左移动"/"中途把锁拿走"；整理纸杯："放了第一个马上放第二个挪一下底座"），但**并非每任务齐全**（如 syring_water 无 generalization 字段） | https://unibot.unitree.com/challenges.html （内联 JS + `tasks_v2/*/info.json`） |
| **F91** | **运行记录页是公开情报口**：`runs.html` 声明"所有模型在任务上的运行记录…点击详情查看**完整评测视频**"，按用户/模型/任务过滤，含成功率与步骤分；当前仍"即将发布" → 榜单发布后这里将成为**免费的、逐集的失败模式样本库** | https://unibot.unitree.com/runs.html |

### 1.2 平台/官方代码侧（本轮新增，用于裁决"力矩/跌倒"可行性）

| # | 核实的一手事实 | 来源 |
|---|---|---|
| **F86** | **宇树官方 G1 运行时保护原语**：`unitree/robot/g1/common/terminations.hpp` 提供 `bad_orientation(lowstate, limit_angle=1.0)`（IMU 四元数 → 重力投影 → `|acos(-g_b[2])| > limit`）、`joint_vel_out_of_limit(10.0)`、`ang_vel_out_of_limit(6.0)`、`motor_winding_overheat(120)`、`motor_casing_overheat(85)`、`low_battery(20)`、`lost_connection(1000ms)`；头注释明确"返回 true 时建议把电机切被动模式" | https://github.com/unitreerobotics/unitree_sdk2 （`include/unitree/robot/g1/common/terminations.hpp`；示例 `example/g1/low_level/terminations.cpp`） |
| **F87** | **起身/下蹲原语存在但在机内**：SDK2 的 `g1_loco` API 提供 `Sit()`/`StandUp()`/`HighStand()`/`LowStand()`/`BalanceStand()`/`Move(vx,vy,ω)`/`SetStandHeight`/`SetSwingHeight`；另有 `motion.seq` 行为库（YAML frames，BodyMotion/LinkPosition，500Hz）+ MotionSwitcher 服务 → **远程策略不可达**（评测 API 只有 `action.pivot[7]` 一条下肢通道） | https://github.com/unitreerobotics/unitree_sdk2 （`include/unitree/robot/g1/loco/*`、`example/g1/high_level/g1_loco_client_example.cpp`、`example/g1/low_level/behavior_lib/motion.seq`） |
| **F88** | **数据侧同样无 τ**：官方挑战数据集为 LeRobot **v3.0**，`robot_type=unitree_g1_brainco`；特征 = 4 路视频 + `observation.state.robot_q_current[36]`（根位姿 7 + 29 关节）+ `hand_state[12]` + `action.hand[12]` + `action.robot_wrist_ref[6]` + `action.frame_axis[24×3]`（关节/轴）；**无 τ / 无 IMU / 无温度** | https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Brainco_Organize_Washtable （`meta/info.json` + README） |
| **F89** | **官方数据组织**：`unitreerobotics/unibot-v1-challenge-dataset` 集合内含 **32 个 `G1_Dex1_<Task>`** 数据集（各约 1k episodes，2026-10-14 更新）；另有大量 `G1_WBT_SMPL_*` 全身遥操/人动数据集（**2026-12-09 ~ 12-12 仍在更新**）→ **人为干扰轴与全身姿态轴的训练素材现成** | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://huggingface.co/api/datasets?author=unitreerobotics |
| **F91b** | **世界模型路线官方开源**：UnifoLM-WMA-0 双功能（Simulation Engine 合成数据 / Policy Enhancement 未来预测辅助决策）；`WMA-0-Base`（Open-X 微调）、`WMA-0-Dual`（5 个 Unitree 数据集，decision + simulation 双模式） | https://github.com/unitreerobotics/unifolm-world-model-action |
| **F92** | **数据采集范式是"解耦"**：UnifoLM Decoupled WBT（G1 29-DoF）——**RL 策略管下肢与腰，双臂接受外部关节指令**，已并入机器人 ai sport service（>8.8.1.12，onboard FSM 506）→ 与评测动作空间（双臂 + `pivot[7]`）同构，说明"下肢不需要我们操心"是官方设计，而非接口缺陷 | https://github.com/unitreerobotics/unifolm-decoupled-wbt |
| **F93** | **榜单解剖（本地计算，源 F78）**：任务场均值区间 **17.7（插网线）~ 30.3（整理纸杯）**，全场均值 25.2；极差 12.6；逐任务 `max − mean` 平均 **8.8** 点（专业化空间）；**15 个任务已有 ≥34% 的可复现"食谱"**，**7 个任务全场最佳 <31%（无人解出）**：工具箱收纳 25.8/30.7、挑电池 23.3/30.0、开锁 20.1/28.2、开药瓶 22.7/30.1、插网线 17.7/27.5、铅笔盒 24.1/30.3、针管转移 24.6/29.4；**官方难度标签与实测弱相关**（Easy 4 任务均值 26.4、Medium 3 任务 23.2、Hard 1 任务 20.1，中等难度的"插网线"实为全场最难） | 本地计算，源 F78/F90 |
| **F94** | **领先差距的统计显著性（假设每任务每模型 n=100 episodes，n 未公开）**：单任务 SE ≈ 4.5 点，32 任务均值 SE ≈ 0.8 点 → 头名 vs 次名 1.2 点 ≈ **1.5σ（不显著）**；头名 vs 末位 9.2 点 ≈ **11σ（显著）** → 目标应是**拉开 3–5 点**，而不是抠 0.5 点 | 本地计算，源 F78 |
| **F95** | **评测时长 ≠ 演示时长（推翻 U7-U10 继承的时间账）**：演示均长 = 169h/32000 = **19.0s**（U7-U10 据此推的"71 chunks/episode"）；但榜单逐任务 `avg_duration_sec` 为 **24.6 ~ 63.4s**，8 模型整体均值 43.7–45.2s（极窄）→ **评测窗口约为演示的 2.31×**，且 `corr(任务时长, 任务场均成功)=0.065`、`corr(m1 时长, m1 成功)=0.100` → **时间不是瓶颈，速度不是杠杆** | 本地计算，源 F78 |
| **F96** | **部分分规模可估**：由 F80，对 2 点任务，`步骤分/100 = 成功率 + 0.5·P(仅得第一点)` → 头名模型的"仅得第一点"占比约 **18.6%** 的 episode；即**约五分之一的 episode 已经处在"拿到一半"的状态**，却仍在消耗时限 | 本地计算，源 F78/F90 |
| **F97** | 站点 `curl` 直连被 WAF 拦截（HTTP 567），需走渲染/代理通道；GitHub/HF 侧无阻碍 → 复核流程需固定为"webfetch + GitHub API + HF API"三通道 | 本轮实测 |

F1-F77 继承（F76 被 F78 推翻并更新；F80/F93-F96 为本轮新增派生事实）。

---

## 2. 三个灵感词的交叉分析（直觉与动机）

### 2.1 「UniBot世界挑战赛」：从"背景"到"可对标的战场"

上一轮我们把榜单当黑箱，只能做"防守型设计"（盾、礼仪、账本）。本轮榜单公开，第一性问题是：**这 32 任务 × 8 模型的战场长什么样？** 三个反直觉的答案：
1. **"步骤分"不是效率分**。站点的 "Scoring Steps (100 pts)" 就是**得分点**（F90），而 F80 证明它与成功率严格成比例 → U10 X3 纠结的 λ 不确定集（2 维单形）**塌缩为字典序**：先保成功率，步骤分只是同分破局的派生量。U10 的 τ_rob 三角点扫描可以下线一半。
2. **"更强的通才"不是最优解**。F81 的跨模型逐任务相关≈0 说明：这 8 个模型的强项**互相不重叠**（逐任务冠军分布 8/7/6/5/2/2/1/1，极度分散）。best-of-8 的逐任务 oracle 是 33.96，比最强单模型高 4.26 点。也就是说**"单模型"的真正含义是"单服务"，不是"单策略"**——赛事要求一个模型跑全部任务，而 `observation.language` 给了我们天然的路由键，**一个模型内部做任务级专家路由完全合规**。这直接改写了 U1-U10 "不断加深同一套通用栈"的默认路线。
3. **"地板比天花板更值钱"**。末位四个模型的"低于 25% 的任务数"是 16/21/21/23 个，而头名是 5 个（F93）。结合 F94 的显著性：头名与次名的差距在噪声内，**真正拉开名次的是把"人人 20% 出头的任务"抬到 30%+**。于是资源分配原则从"提升平均能力"改成"**逐任务消除地板洞**"。

### 2.2 「力矩传感」：不是加传感器，是"把不可观测的力变可观测"

F82/F88 把力矩挡在了门外：评测接口不给 τ，数据集也没有 τ。这意味着任何"用力矩做闭环"的方案在**训练侧**无米下锅、在**推理侧**无输入可接。但反过来看，这恰恰是**头部方案的共同盲区**：8 个对手全是像素+状态通才 VLA，它们的输入里没有接触通道。而 32 任务的得分点里，"抓住网线""抓起锁""拔掉所有工字钉""拧动钥匙"本质都是**接触事件**：抓没抓住、滑没滑、力够不够。
我们的可行路线是三条可算的代理：
- **指令-实测偏差 → 等效力**：我们下发的是关节位置目标（joint 控制空间）或 EE 位姿目标（ee 控制空间），观测里同时有实测关节角与实测 EE 位姿。`e = q_cmd − q_obs` 在刚性 PD 下正比于外力：接触越猛，偏差越大；抓空时偏差会**先冲高再回落**（这是"接触发生但未抓持"的典型指纹）。EE 空间下没有 q_cmd，但可用 G1 臂 IK 把 EE 目标映射为虚拟关节目标（资产来自 `unitree_model` / `unitree_mujoco` / `unitree_sim_isaaclab_usds`）。
- **有限差分运动学 + 逆动力学残差**：`q̇` 由帧栈差分（F83 允许我们自定义偏移），`q̈` 二阶差分；用 G1 29-DoF 模型算 `τ̂ = M(q)q̈ + C(q,q̇)q̇ + g(q)`，与"指令等效力矩"相减，残差即**接触/负载引起的额外力矩**。这正是经典的无传感器力估计（sensorless force estimation）路线，且**恰好绕开了 τ 不可观测**。
- **腕相机视觉接触证据**：目标在腕相机坐标系中的位移与夹爪开度变化共同给出"抓持确认/滑移"的二值证据，与前两路互为交叉验证。
**关键差异点**：CFR 产出的不是"更准的动作"，而是**一个头部方案根本没有的接触状态通道**——它服务于三个决策：抓取确认（得第一得分点）、限力接近（别把网口/插销撞飞）、滑移重试（保住已得分点）。这是"接口工程 + 物理先验"的组合，而非"更大模型"。

### 2.3 「跌倒恢复」：官方判据的 API 外复刻 + 主动预防

F86 给了一个意外收获：宇树官方自己就把"跌倒/异常"定义为**IMU 重力投影倾角超过 1.0 rad**（`bad_orientation`），并与关节超速、角速度超限、绕组/壳温过温、电量不足、连接丢失并列，文档要求触发时把电机切被动模式。**但这些信号在评测 API 里一个都没有**（F82）。于是出现一个很干净的研究命题：**官方判据是"机内感知 + 机内保护"，我们要做的是"机外代理 + 策略级预防"**。这不是复刻，是升级：官方动作是保护性停机（丢一集），我们要的动作是**在保护阈值之前做限幅/收臂/暂停交互**（保住一集）。
"跌倒"在桌面任务里的真实形态也需要重新定义：F95 显示所有模型时长几乎一致（43.7–45.2s），说明**绝大多数 episode 都耗到时限**，失败形态是"卡住/反复试探/把物体弄翻"，而不是"快而准地失败"。因此"稳定裕度"的价值不在于事后爬起来，而在于**不让一次失稳把已完成的得分点一起带走**（F96：约 18.6% 的 episode 已经拿到第一得分点）。同时必须诚实：F79 表明排序**先看成功率**，所以"止损"本身不加分，它只有在"保住部分分且不拖累成功率"时才是净收益；**真正的分数来自"预防"分支**——这决定了 W11 的重心必须压在 PREVENT（限幅/减速/收臂）而不是 ABORT。

### 2.4 交汇命题：CSS = 感知代理 × 诊断队列 × 止损策略

三个词不是并列，而是一条链：**X1/X2 造出可观测的接触与稳定代理（感知）→ X4 用公开运行记录 + 得分点语义把失败标注到"哪个点"（诊断）→ X3 用代理 + 点价值决定预防/止损/恢复（决策）**。链的锚是官方 `score_steps` 语义（F90）：它把"任务成功"这个粗标签拆成 2–3 个可计价的子目标，使得（i）代理特征能对准具体得分点，（ii）止损能计算"放弃后续点、保住已得点"的净值，（iii）诊断队列能排序。缺一不成立：没有得分点语义，代理无处施加；没有代理，队列无法区分"看不见"与"够不着"；没有队列，止损阈值无从标定。

---

## 3. 本轮关键结构性发现（带数字）

1. **排序口径塌缩为字典序**：成功率优先、步骤分破同分（F79），且步骤分 = k_model × 成功率（r=1.000000，F80）→ U10 X3 的 λ 不确定集从 2 维单形收缩为"1 个主序 + 1 个派生指标"，**τ_rob 三角点扫描下线**，Goodhart 报警改盯"内部价值涨但**分任务成功率**不涨"。
2. **逐任务去相关 → 专业化红利**：跨模型逐任务相关 ∈ [−0.131, 0.232]（F81）；逐任务 oracle +4.26 点；冠军任务分布 8/7/6/5/2/2/1/1 → **"单服务 + 任务级路由"是最大且最合法的结构性红利**。
3. **地板决定名次**：末位模型有 16–23 个任务低于 25%，头名只有 5 个（F93）；名次差的统计显著部分来自头尾而非头二（F94）→ 资源应投向"无人解出的 7 任务"与"自家低于 25% 的任务"，而不是全局平均。
4. **时间不是杠杆**：corr(时长, 成功)=0.065/0.100，时长均值极窄（43.7–45.2s，F95）→ **剪掉"速度/时间税"类创新**；同时把 U7-U10 的 19s 时间账改写为评测侧账（24.6–63.4s，≈2.31×）。
5. **部分分是可利用的"已获价值"**：约 18.6% 的 episode 处在"拿到第一得分点"状态（F96）→ 止损的净值公式必须含"已得分点价值"，且**止损策略要偏向"保住已得点"而非"重试整集"**。
6. **力矩/姿态在接口与数据双侧都不存在**（F82/F88），而官方有现成判据语义可对齐（F86）→ CFR/TILT 是"用 API 内可算量复刻官方保护语义"，既是创新缝隙也是最低风险的落地路径。

---

## 4. 论文增量（不新增主贡献轴，纪律优先）

P\* 的方法学一节（U10 立的"确定性配对归因协议"）增加一小节：**"Sensorless contact & stability proxies under a torque-blind manipulation API"**——主张收缩为"在受限远程 API 下，用指令-实测偏差 + 有限差分运动学 + 逆动力学残差复刻官方保护判据的语义，并把代理对准官方得分点"。同时把 U10 的"官分锚定"从"得分点语义"升级为"得分点级失败队列"，并给出榜单解剖的两条实证结论（步骤分 ≡ 成功率 × k；跨模型逐任务去相关）——这两条既是方法学贡献，也是论文里最容易被审稿人复核的硬数字。

---

## 5. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **新增 W11 CSS** | X1 CFR + X2 TILT + X3 SAFE-ABORT + X4 FAILQ（详见产物区 §3/§4） |
| **W10 X3 S-ALIGN** | λ 不确定集 → 字典序（成功率主序 + 步骤分派生）；Goodhart 报警改盯分任务成功率；官分锚定扩到"得分点级" |
| **W10 X1 DCA** | 配对回放的指标源加入 CFR/TILT 特征与得分点事件（成为 CSS 的归因通道） |
| **W10 X2 HEIR** | 记账货币从二值成功改为**得分点向量**（r̂ 稠密信号用于降方差，ŝ 用于对齐排序） |
| **U9 G1/G2 盾** | 安全包络从"几何"扩到"接触-稳定性"：G2 证书准入新增 CFR 限值与 TILT 裕度项 |
| **U8 A1/A2/A3** | A1 场景镜像接 F90 的逐任务 `generalization` 注记（人为干扰脚本逐任务不同）；A2 快照成为 SAFE-ABORT 的恢复点；A3 bandit 臂由 FAILQ 排序播种 |
| **U7 W7 OBJECT-BRIDGE** | + `official_score_steps`（32 任务已就绪）+ 物体状态（抓住/滑移）判定接口 |
| **U5 W1 FLEET-SERVE** | 按 F84 固化 N 端口 8765…8765+N−1、并发分发、状态隔离；按 F85 固化延迟稳定性预算 |
| **U5 W2 底盘纪律** | 语义更新：不再是"底盘动作对齐"，而是"稳定性纪律"（限幅、收臂、冻结） |
| **U5 W3 几何奖励** | 时间税权重降为 0（F95）；新增接触代理项与稳定裕度项 |
| **U4 VIGIL** | 几何层不变；感知增益来自 CFR/TILT 而非几何 |
| **U8 A2 礼仪 / T2 课程 / SPEC-EXEC** | 不变 |

---

## 6. 瓶颈假设更新（H-2 v11）

| 编号 | 更新 |
|---|---|
| **B34（新）** | `observation.state.lower_body[15]` 的确切语义未确认（是 29-DoF 腰+腿关节角？还是含速度？姿态基准是站立还是坐姿？）——**TILT 的前置风险**，手册未读（F74）→ E-U11.1 语义探针 |
| **B35（新）** | `action.pivot[7]` 的 7 个维度语义未知（腰姿？高度？转向？）→ 决定了"稳定裕度"能否被**主动纠正**（而不只是被动检测），E-U11.2 需实测 |
| **B36（新）** | 步骤分 = k×成功率的**机制未知**（F80 只给经验规律）→ 手册确认前，内部只把步骤分当派生量与破同分用（B32 部分回答） |
| **B37（新）** | 每任务每模型的评测 episode 数未公开 → F94 的显著性分析基于 n=100 假设；需从 `runs.html` 逐集记录反推（可数视频条数） |
| **B38（新）** | `runs.html` 的评测视频是否覆盖"失败集"、是否公开全部 episode 未验证（当前 Coming Soon）→ X4 FAILQ 的信息前置风险 |
| **B39（新）** | CFR 的等效刚度 K_eff 未知（宇树臂 PD 增益未公开）→ 力代理只能做**相对量**（自校准），不能当绝对牛顿数 |
| B31-B33 | 维持 U10（回放保真 / λ 与判定时机——本轮 λ 部分塌缩 / 扰动变体负迁移） |
| B28-B30、B25-B27、B24、B20-B23、B14-B19、B1-B13 | 维持 U9 及更早 |

---

## 7. 剪枝与留枝（U11 版）

- **新增留枝**：X4 FAILQ 公开运行记录失败模式挖掘（P0，零成本纯信息）；X1 CFR 代理（P0，先做抓取确认这一个特征）；X2 TILT 语义探针 + 倾角代理（P0）；X3 SAFE-ABORT 的 PREVENT 分支（P1）；得分点级修复队列排序器（P1）；榜单快照与显著性复算脚本（P1）；32 任务 `generalization` 注记入库（P0）。
- **显式剪枝**（本轮新增，有据可依）：
  1. **真力矩/力矩传感闭环**——接口与数据双侧无 τ（F82/F88），不可行；
  2. **调用机内 FSM 做起身/下蹲**——远程策略不可达（F87），且会丢掉整集；
  3. **训练一个通用"跌倒恢复"策略**——离线策略在无仿真器、无 reset 语义下不可验证，且失败分布随任务而异（人均 ~19s 演示 vs 24–63s 评测窗）；
  4. **速度/时间税优化作为主杠杆**——corr(时长, 成功)=0.065/0.100，时长均值极窄（F95）；时间税权重降 0，只保留 tie-break 内的弱权重；
  5. **把步骤分当独立优化目标**——步骤分 ≡ k×成功率（F80），单独优化它等于优化一个自相关的影子指标；
  6. **"训更大的通才 VLA"作为主路线**——跨模型逐任务去相关（F81）说明通用性不是当前瓶颈；而且我们没有算力预算去追基座（HF 下载量最高的是 VLM-Base 649，VLA-Base 78）。
- **维持剪枝**：通用物理仿真器、VLA 上本体、换 RL 算法、量化优先、梯度式在线学习、大规模域随机化、MoveIt/CBF/学习式抓取检测、全身自碰、动态障碍预测、RLHF/MAML/真机在线 A/B 消融（U5-U10 已剪）。

---

## 8. U12 轮待办（合并 U9/U10 结转 + 本轮新增）

1. **U9/U10 结转**：参赛手册获取（F74 登录飞书；同时补 B34/B35/B36）；U8 全项（A2 EC v3、A1 原型、A3 影子）；e_t(v) 标定；G2 CCS / G1 原型；W10 DCA 回放台 + 保真门 E-U10.1；W7 schema 扩展；论文 P\* 一页 + 方法学一节；
2. **X4 FAILQ 基础设施**（P0）：`runs.html` 抓取器（模型/任务/逐集视频索引）+ 得分点标注 schema（沿用 F90 的 score_steps 文字）+ 逐点失败率表；
3. **X1 CFR v0**（P0）：帧栈声明（`obs_delta_indices` 含 lower_body/arm 的 [−4,−2,0]）+ 抓取确认特征（夹爪开度 × 目标相对位移）+ 离线标定（用公开数据集的动作/状态构造"理想跟踪误差"）；
4. **X2 TILT v0**（P0）：`lower_body[15]` 语义探针（E-U11.1）+ 骨盆/腰倾角代理 + 零点标定采集（一次真机静置）；
5. **X3 SAFE-ABORT v0**（P1）：PREVENT 限幅剖面（EE 控制空间的限速）+ 稳定裕度阈值影子标定；
6. **榜单快照与显著性复算**（P1）：每次 `leaderboard_data.json` 变化做快照 + 复算 k_model、逐任务相关、oracle 差、显著性；
7. **任务地板清单**（P1）：以"场均中位数 25.08 + 4 = 29.08 即可登顶"为标尺，逐任务列出"离目标还差多少、差在哪一点"；
8. **WMA-0 仿真合成"五轴泛化"数据的可行性评估**（P2，留枝，不进默认配置）：评估 simulation 模式能否生成位置/干扰物/背景/未见物品/人为干扰的合成 episode。

---

## 9. U11 一句话押注

**本轮最值得押注的是"得分点级失败队列 + 无传感器接触/稳定代理"：F90 的官方 score_steps 把"任务成功"拆成 2–3 个可计价子目标（F80 又证明步骤分只是成功率的派生量），F78/F81 的公开榜单则证明跨模型逐任务能力几乎零相关（oracle +4.26 点、冠军任务分布 8/7/6/5/2/2/1/1），因此最小作战单元不是"32 个任务"而是"32×(2~3) 个得分点"；用 F91 的公开 runs 逐集评测视频做失败模式标注得到修复队列，用 F82/F88 确认接口与数据双侧**没有力矩**这一事实，反推出 CFR（指令-实测偏差 + 帧栈有限差分 + 逆动力学残差）与 TILT（对齐官方 `bad_orientation` 的 API 外代理）两条头部方案完全没有的感知通道，再用 SAFE-ABORT 把感知变成预防与止损——四件套零训练、在线 O(1)、不动主干，且验收仍走 W10 的确定性配对回放。**

**当前方案最大风险**：X4 FAILQ 的信息前置完全依赖 `runs.html` 何时开放逐集评测视频（F91/F38，若只放成功集或只放少量样本，失败模式标注的样本量会塌缩到无法标定阈值）；缓解是把 FAILQ 降级为"可选加速器"而非必需输入——即使没有公开视频，X1/X2 仍可在我们自采的失败 episode 上完成标定，只是修复队列的先验从"公开情报"退回"自采诊断"，工期从小时级回到天级；同时 X3 的止损分支在成功率优先的排序口径下（F79）天然有"牺牲成功率保部分分"的张力，必须默认关闭 ABORT、只开 PREVENT，并把 ABORT 的启用阈值写成显式人审项（R56）。
<!-- IDEA:END -->
