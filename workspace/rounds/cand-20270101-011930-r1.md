# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 6 轮（灵感词：轮足机器人 / 力觉传感 / 自主导航）

> 检索日期：2027-01-01。注：用户消息称「第 1 轮」，但状态文件已含第 5 轮成果；按「迭代优先、不推倒重来」原则，本轮记为**第 6 轮**，承接 CEPH-G-H-S-ST-SML-UMLI-CRTM-CRTM-DP-IL-FSE-VCDFC-D^4RTC-FSTAR-ASTRA。本轮先做**事实重锚定**（§0，全部一手来源），据此**修剪**第 5 轮的底盘超配，再叠加「API 内力觉重构、自主恢复状态机、重定位即探试」，合称 **FORGE**（Force-reconstruction, Operational Recovery & Guided-repositioning Engine）。**不推翻 ASTRA 的 DRO 门控与信任阶梯，只把它们的信号源换成 API 内可得的力觉重构量，并把「移动即辨识」从底盘域搬到基座重定位域。**

## 0. 事实核查（本轮一手检索，日期 2027-01-01）

| 事实 | 来源 |
|---|---|
| 赛事：32 项真机桌面任务（抓取/放置/双手协调），32000 episodes，169 h 数据，按平均成功率+步骤分综合排名 | unibot.unitree.com 首页/挑战赛页 |
| 榜单页与运行记录页均显示「Coming Soon」——**「榜首成功率 <30%」无法从官网核实**，按用户侧情报作为工作假设采用 | unibot.unitree.com/leaderboard.html, /runs.html |
| 提交接口：obs 目录 = 4 相机（头双目 L/R + 双腕，480×640）+ 双臂 7 关节状态 + EE 位姿(6) + 夹爪开度(1) + lower_body(15) + 语言；**无任何力/力矩/触觉/电流/速度通道**；action = joint 或 ee + 双夹爪 + **pivot(7)**（vx,vy,angle_z,…,height——基座可动）；obs 支持任意负偏移帧堆叠；每步延迟被记录并可能随成绩公示；N 台机器人需暴露 N 个连续端口 | github.com/unitreerobotics/unibot_submission（README.md、example_policy.py、example_env.py） |
| 数据：LeRobot v3.0，30 fps，AV1；任务含大量接触密集型（PlugCharger / PlugInEthernet / DisconnectEthernet / ZipUp / FoldTowel / PourOutMedicine / SyringeWaterTransfer / StackBowls…32 项，每项约 1k episodes）；数据集 action 目录含 base_command/pivot/torso | huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup 及 unibot-v1-challenge-dataset 集合页 |
| 硬件与基座：Dex1-1 = 单 M4010 电机平行夹爪（DDS 状态含力矩但 API 不透传）；官方开源 UnifoLM-VLA-0（2026-01，训练/推理/权重）与 UnifoLM-WMA-0（2025-09，世界模型+动作头）——榜单头部方案大概率是其微调变体 | github.com/unitreerobotics/dex1_1_service、unifolm-vla、unifolm-world-model-action |
| 详细规则手册在飞书（JS 门禁，curl 无法抓正文）——5 类泛化场景等细节沿用用户给定描述，标注「待核实」 | scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh |

## 1. 思考过程（直觉 → 修剪 → 形式化）

### 1.1 三个灵感词的诚实映射

1. **轮足机器人 → 修剪而非堆叠**：宇树的轮足谱系（如 B2-W，公开资料）并不在评测平台上；UniBot-V1 的 G1-Dex1 是「双足底盘 + 可 pivot 重定位」的桌面作业体。第 5 轮为移动底盘扩的 ξ_nav 8 维、navigate-to-probe 调度、T3/T4 巡逻任务对本届赛事是**超配**——果断修剪，保留其解耦原则（策略提意图、稳定交底层）与「被动运动即激励」思想，搬家到基座重定位域。
2. **力觉传感 → 最大的信息差即最大的机会**：观测目录里没有任何力通道，但我们在闭环里**同时握有命令与状态**——这正是「无传感器力估计」的经典条件。命令-状态残差（API 只回位置 ⇒ q̇ 由帧堆叠差分）+ 夹爪开度残差「力签名」+ 腕相机视触线索，三者可重构可用的力/接触/滑动观测器；纯视觉 VLA 方案（榜单主流≈UnifoLM-VLA-0 微调）大概率完全没用它。32 项任务里插入、倾倒、拉链、叠碗等接触密集类恰是 <30% 成功率的主要失分点（工作假设）。
3. **自主导航 → 回合内自主性**：评测不考导航，考回合内的失败检测→重试→干扰恢复→重定位。第 5 轮 UCB 调度器骨架保留，动作集从 {continue, probe, navigate, recal} 改写为 {continue, re-perceive, reposition(u*), recover}。

### 1.2 三个新创新点（C8–C10；清单全表见产物区 §0）

- **C8 力觉重构（KFR, Kinematic Force Reconstruction）**：以我方 action chunk 的命令 q_c 与回传 q、q̇ 重构内环力矩 τ_cmd，喂入广义动量观测器得 τ̂_ext → 末端 wrench 估计 ŵ（旋转分量因位置残差法秩亏而只保平动+标量强度）；叠加夹爪力签名做抓取确认/滑动检测；腕相机小网络以本地 F/T 台标签蒸馏出视触代理。融合为力 token（FiLM）注入 VLA 动作头，并把接触置信 p^c 输出给 C9/C10。
- **C9 自主恢复状态机（SRS）**：抓起后「力签名 + 视觉核验」双重验证；失败即按签名从重试库切换（换抓点/加闭合/重感知/重定位）；人为干扰 = 外力分类器（推撞 vs 任务接触）触发让步-复归。步骤分视角：每一步失败的自动回收都是步骤分的直接增益。
- **C10 重定位即探试（RAP）**：pivot/base_command 合法（评测 API action 目录 + 官方数据集 action 目录双重实证），基座平移/升降/转角同时改善 IK 余量、视角与到达性，自由空间还构成对臂端负载/柔顺的激励——「移动即辨识」的固定基座版；是否允许大幅移动待规则手册核实，预案为小幅调整。

### 1.3 与第 5 轮的衔接

- Ξ 参数族**瘦身**：删除 ξ_nav 8 维，新增内环增益（K_p, K_d）与有效负载质量 3 维 → p: 24 → 19；FSTAR 的 EKF / D-最优探试 / 残差超网络 g_ψ、ASTRA 的 DRO 椭圆与信任阶梯原样保留，只是输入信号从「假设存在的 F/T」换成 KFR 重构量。
- HRT 实时层**重锚**：API 主循环 ≈30 Hz（数据集口径）+ 网络逐调用延迟，第 4 轮 100 Hz 内环假设失效；快反应改为「自适应 chunk」——自由空间大 chunk、接触相位自动缩到 T_a≈1–2 并以力门控提前截断。
- 第 3 轮对抗增强样本新角色：为 KFR 接触分类器与 SRS 重试策略提供域内对抗训练数据（推撞/遮挡/未知物体/滑动）。

## 2. 形式化定义（叠加 FSTAR/ASTRA 符号）

### 2.1 KFR 动量观测器（C8）

命令重构力矩（内环 PD 假设，增益入 Ξ 在线辨识）：
$$\hat\tau^{cmd}_t = K_p(q^c_t - q_t) + K_d(\dot q^c_t - \dot q_t) + \hat G(q_t)\quad(\dot q\ 由帧堆叠差分)$$

广义动量观测器（无 F/T 传感器版，输入用 τ̂^cmd）：
$$r_t = K_O\Big(p_t - \int_0^t (\hat\tau^{cmd}_s + C^\top\dot q_s - r_s)\,ds\Big),\quad p_t = \hat M(q,\xi_m)\dot q_t;\qquad \hat w_t = J^{+\top}\,\mathrm{LPF}(r_t)\in\mathbb{R}^{3+1}$$

夹爪力签名（Dex1-1 单电机位置控制 ⇒ 载荷造成开度残差）：
$$s^{grip}_t = c^{cmd}_t - o_t;\quad \text{夹持确认}: s^{grip}\in[s_{lo},s_{hi}] \wedge \dot o_t\approx 0;\quad \text{滑动}: \dot o_t > \nu_s \wedge s^{grip}\downarrow$$

力 token 与门控注入：$z^f_t = \mathrm{MLP}(\hat w_t, s^{grip}_t, v^{tact}_t)$（FiLM）；$p^c_t = \sigma(w_f^\top z^f_t)$，低置信时 token 置零。

### 2.2 自适应 chunk（F2）

$$T_a(t) = T_{free}=8\ (p^c_t<\epsilon_c),\ \text{否则}\ \mathrm{clamp}(\lceil T_c(1-p^c_t)\rceil, 1, 4)；\ \text{chunk 内 } \Delta\hat w_t \text{ 越带即作废余量并上抛}$$

接触反应延迟上界 = chunk 剩余长度/f_api + RTT（命题 72）。

### 2.3 重定位效用与外力分类（C10/C9）

$$Score(s)=\hat g_{task}(s)+\hat g_{info}(s)+c\sqrt{\ln T/n_s}-c_r Risk(s),\ s\in\{continue, re\text{-}perceive, reposition(u^*), recover\}$$
$$u^*=\arg\max_u\big[\Delta P_{succ}(u;\text{IK余量},\text{视角})+\beta\,\Delta\log\det F(u)\big];\quad (\hat w,\dot{\hat w},\text{空间位置})\to\{free, task\text{-}contact, push, slip\}$$

## 3. 当前最大风险（一句话）与本轮押注

**风险：KFR 的校准传递性——动量观测器依赖的内环增益、传动刚度与滤波特性只能在本地同构 G1-Dex1 台上带 F/T 真值标定，评测机器人上没有任何真值可供校验；若内环参数漂移或命令通道有未知低通，τ̂_ext 系统性偏差且方向部分不可观测，偏置的力 token 会同时污染策略、外力分类与调度。缓解链 = Ξ 在线辨识内环增益 → ASTRA DRO 椭圆鲁棒化 → 低置信门控自动降权 → 每步自由空间自洽性自检；本质是把第 5 轮的「集合校准可靠性」问题搬进了力觉域，剥洋葱仍在继续。**

**本轮押注：C8 力觉重构——它是唯一同时命中接触密集失分点、人为干扰轴与步骤分，且头部纯视觉方案大概率不具备的信息差。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 6 轮设计产物（FORGE：API 内力觉重构 × 自主恢复 × 重定位调度，承接 ASTRA）

## 0. 持续迭代的创新点清单（第 6 轮版：3 新增、2 修剪/搬家、5 保留）

| # | 创新点 | 状态 | 动机（与现有方案差异） | 可行性 | 资源（数据/算力/接口） | 落地步骤 | 风险 |
|---|---|---|---|---|---|---|---|
| C1 | 元域差通才底座（CEPH/VCDFC/D^4RTC 全栈） | 保留 | 榜单头部≈官方基座微调（UnifoLM-VLA-0），泛化轴无系统设计 | 栈内已验证 | 官方 32 任务集 + 生成增强 | 按第 1–4 轮管线微调 | 数据分布偏移 |
| C2 | 对抗增强泛化样本 | 保留→转产 | 干扰/未见物品轴需尾部覆盖 | 成熟 | 渲染+域随机化 | 产出 KFR/SRS 训练料 | 仿真-真实缝隙 |
| C3 | 分层实时保障 HRT | **修剪重锚** | 原 100 Hz 假设失效（API≈30 Hz+网络逐调用） | 需重测 | — | 按 §2 延迟预算重划层 | 网络抖动 |
| C4 | FSTAR 分解-探试-门控 | 保留 | sim2real 适配骨架 | 已验证 | — | 输入信号换 KFR 重构量 | 结构外域差 |
| C5 | DRO 门控 | 保留 | 集合信任防高置信错误适配 | 已验证 | — | 直接复用于 ŵ | 椭圆覆盖 |
| C6 | 信任阶梯 | 保留 | 分级授权 | 已验证 | — | 与 SRS 事件对接升降级 | 误升级 |
| C7 | 移动即辨识 + 探试调度 | **修剪/搬家** | 底盘参数族与导航探试对桌面评测超配 | — | — | ξ_nav(8 维)删除、p 24→19；调度器骨架移交 C10 | — |
| C8 | KFR 力觉重构 | **新增** | 观测目录无力通道，但闭环握有命令+状态——纯视觉方案无此信息差 | 高（经典观测器+蒸馏） | 本地 G1-Dex1 + F/T 标定夹具；单卡可训 | 见算法 F1/F2 | 校准传递性（§6） |
| C9 | SRS 自主恢复状态机 | **新增** | 步骤分=部分分；纯 VLA 无失败回收 | 高 | C2 对抗数据 | 见算法 F3 | 误检死循环 |
| C10 | RAP 重定位即探试 | **新增** | pivot 合法（API+数据集双重实证）；同时改善作业与辨识 | 中 | IK/可达性模型 | 见算法 F4 | 规则限制待核实 |

## 1. 算法伪代码

### 算法 13：FORGE 部署主循环（UniBot-V1 API 原生，≈30 Hz）

```
输入：D^4RTC+ASTRA 全栈（VLA_θ, HRT 重锚版, g_ψ, DRO 椭圆, 信任阶梯），
     FORGE 增量（KFR F1、自适应 chunk F2、SRS F3、RAP F4），
     内环先验 (K_p0, K_d0)、T_free=8、接触阈值 ε_c
输出：每步 action chunk {action.left_arm/right_arm（或 ee 位姿）, action.*_gripper, action.pivot}

 1: reset(): 清空环形缓冲 q/q̇/q_c/ŵ/s_grip；SRS 置 IDLE；信任阶梯 L=0（继承 A8）
 2: loop 每次 evaluator 调用 get_action(obs):
 3:   缓冲更新：q ← obs.state.*_arm, o ← obs.state.*_gripper
      （obs_delta_indices 申报 [-12,-8,-4,0] 等宽窗堆叠，q̇ 由差分得到）
 4:   (τ̂_ext, ŵ, s_grip, p^c) ← KFR(q, q̇, q_c, o; K̂_p, K̂_d)               // 算法 F1，O(n=14)
 5:   每 N_e=10 步：Ξ 在线辨识（EKFUpdate 吸收 K_p/K_d/载荷；DRO 椭圆与 L_t 更新，继承 A7/A8）
 6:   c_t ← 外力分类(ŵ 历史, p^c, 阶段) ∈ {free, task, push, slip}
 7:   if c_t == push: 即时返回 T_a=1 让步动作 Δa^yield ∝ −ŵ                  // 干扰让步最高优先级
 8:   (phase, retry) ← SRS(任务图状态, 夹持签名, 视觉核验, c_t)               // 算法 F3
 9:   (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State ⊕ L_t ⊕ phase)     // 继承，输入重锚
10:   z_f ← 力token(ŵ, s_grip, v^tact)（FiLM 注入动作头；低置信自动置零）
11:   T_a ← AdaptiveChunk(p^c, phase)                                          // 算法 F2
12:   chunk ← VLA_θ(I, 状态, 语言; z_f) 截断至 T_a
13:   if retry 或 reposition 被调度: chunk ← SRS/RAP 覆写（继任动作 + pivot 指令）
14:   q_c ← 正运动学展开(chunk)（供下一轮 KFR 残差；ee 模式先 IK）
15:   return chunk（含 meta.token）
```

### 算法 F1：KFR 力觉重构（每步 O(n)，n=14）

```
 1: τ̂_cmd ← K̂_p⊙(q_c − q) + K̂_d⊙(q̇_c − q̇) + Ĝ(q)            // 命令重构力矩
 2: p ← M̂(q, ξ_m)·q̇（含载荷参数的回归式惯量）；r ← K_O(p̂ − p)  // 经典动量观测器闭环
 3: τ̂_ext ← LPF(r)；ŵ ← J^{+T} τ̂_ext（3 平动 + 标量强度；旋转分量秩亏，掩码标记不可观测）
 4: s_grip ← c_cmd − o；滑动 ← (d o/dt > ν_s) ∧ (s_grip 递减)；夹持确认 ← s_grip 带内 ∧ 开度稳定
 5: v^tact ← 腕相机中心裁剪 224×224 → 微型 CNN（训练期以本地 F/T 台标签蒸馏）
 6: p^c ← σ(MLP([ŵ, s_grip, v^tact]))；置信不足 → 力 token 置零（门控注入）
 7: return τ̂_ext, ŵ, s_grip, p^c
```

### 算法 F2：自适应 chunk（接触门控）

```
 1: T_a ← 8 if p^c < ε_c else clamp(⌈T_c·(1−p^c)⌉, 1, 4)
 2: chunk 执行期：ŵ 突变越带（新接触/脱力）→ 即时作废余量并上抛 SRS
 3: 接触相位反应延迟 ≤ T_a/f_api + RTT；自由相位大 chunk 保持延迟平滑（README §6 信誉审计口径）
```

### 算法 F3：SRS 自主恢复状态机

```
状态: IDLE → APPROACH → GRASP? → LIFT? → TRANSFER → PLACE? → DONE
 1: GRASP?: s_grip 带内 ∧ 视觉核验（目标自场景消失/腕相机在握）→ 通过进入 LIFT?
 2: 失败: 重试库 R = {换抓点(±2cm 网格), 加大闭合行程, re-perceive, reposition(u*)}
    按 (失败签名, 历史尝试) 选 R 项；上限 n_retry=3；超限 → re-perceive 重启子任务
 3: c_t == push: 让步 Δa^yield → 平静窗 0.5 s → 从最近验证点复归
 4: c_t == slip: 闭合增益 + 减速；视觉核验失败 → 回 GRASP? 重试
 5: 每次事件写入 epi 日志（复盘步骤分损失来源；离线反事实统计重试库收益）
```

### 算法 F4：RAP 重定位调度（承接 A9b 改写）

```
 1: 动作集 S = {continue, re-perceive, reposition(u*), recover}
 2: u* ← argmax_u [ΔP_succ(u; IK余量, 视角) + β·Δlogdet F(u)]      // 作业+辨识双目标
 3: Score(s) = ĝ_task + ĝ_info + c√(lnT/n_s) − c_r·Risk；lookahead=2
 4: reposition = 小步幅 pivot 序列 {vx, vy, angle_z, height}，每步后 KFR 继续吸收激励
 5: 触发绑定 SRS：不可达 / 低视角 / 连续失败 n≥2 时强制入队；每回合 reposition ≤ n_rep 次
```

## 2. 接口工程事实与延迟预算

| 项 | 事实/取值 | 来源 |
|---|---|---|
| 主循环频率 | ≈30 Hz（数据集 30 fps 口径；逐调用延迟被记录） | unibot_submission README/example_env（Hz 未明示，按数据口径假设，待核实） |
| obs 帧堆叠 | 任意负偏移窗口（如 [-12,-8,-4,0]），正好承载 KFR 滑窗与差分求 q̇ | README §2 |
| chunk | T_a≥1 自由申报；接触期缩至 1–2 | 算法 F2 |
| 端口 | N 台机器人 = N 个连续端口（8765+i）；共享后端需并发 + 每端口状态隔离 | README §5 |
| 信誉审计 | 每步延迟与动作统计可能随成绩公示——禁止用不稳定行为换分 | README §6 |

**每步新增延迟**：KFR O(14) < 0.02 ms + 分类器 < 0.1 ms + SRS O(1) + 力 token MLP < 0.3 ms + 调度 1 Hz 摊销 ≈ **< 0.5 ms**，远小于 VLA 推理（数十 ms 量级）——推理才是主瓶颈：3 端口共享后端 + 连续批处理，状态按端口严格隔离。

## 3. 正确性论证（命题 70–73）

**命题 70（命令重构力矩的误差界）**：设真实内环 τ* = K_p*(q_c−q) + K_d*(q̇_c−q̇) + G*(q) + δ（δ=未建模项）。自由空间中，动量观测器输入误差 ‖K̂−K*‖ 有界时输出 τ̂_ext = τ_ext^true + O(e^{−λ_O t}) + O(‖δ‖)；接触准静态时 O(‖δ‖) 成常值偏置，由 Ξ 在线辨识（EKF 吸收 K_p/K_d/ξ_m）压缩至可门控水平。位置残差法对力方向秩亏（n 个测量对 n 个参数），故只保 3 平动 + 标量强度，旋转分量标记不可观测并交由视觉。

**命题 71（夹爪签名检测界）**：Dex1-1 单电机位置控制下，夹持力 f 使开度残差 s_grip ≈ f/k_g（k_g=传动刚度，本地 F/T 台标定）。滑动准则（F1 行 4）在开度白噪声 σ_o 下检测概率 ≥ 1−β、误报率 ≤ α，阈值 ν_s 由 Neyman–Pearson 给定。

**命题 72（自适应 chunk 的接触反应界）**：chunk 内开环执行使接触反应延迟 ≤ T_a/f_api + RTT；T_a(p^c) 单调下降保证接触相位延迟 ≤ T_c/f_api ≈ 2 控制周期；申报的 chunk 分布（自由 8 / 接触 1–2）保持延迟平滑，属规则允许的自适应行为。

**命题 73（RAP 调度遗憾界）**：继承命题 61（logdet 次模）与命题 67（UCB 遗憾 O(√(ST ln T))）；ΔP_succ 由本地遍历标定（IK 余量→成功率单调性经验验证）；lookahead-2 偏差 O(L_g·d_rep)。

## 4. 实验设计（锚定官方基准）

**平台**：本地同构 G1-Dex1 台（自购；夹爪串口侧加 F/T 标定夹具，仅训练期用）；评测侧无传感器（KFR 纯 API 信号）；仿真 Isaac/MuJoCo 双后端（第 4 轮继承）。

**数据**：官方 32 任务集（32000 episodes，LeRobot v3.0，30 fps，4 相机）微调 C1 底座；C2 对抗增强产 KFR/SRS 训练料（推撞、遮挡、未知物体；滑动标签由 F/T 夹具自监督）。

**基线**：B0 = UnifoLM-VLA-0 官方权重微调（预期榜单主流）；B1 = WMA-0 微调；B2 = B0+D^4RTC+ASTRA（第 5 轮全栈）；B3 = B2+FORGE 去力觉；B4 = 去 SRS；B5 = 去 RAP；B6 = FORGE 完整。

**评测**：5 泛化轴（位置/干扰物/背景/未见物品/人为干扰）× 分任务类（插入/变形/双手/拾放）成功率矩阵；官方双指标（平均成功率+步骤分）；滑动检出 AUC、干扰恢复率、重定位耗时占比、每步延迟均值/方差。

**预注册假设**：
- H1：接触密集子集（插入/变形类 ≥10 项）B6 ≥ B0 + 12 pt（力觉信息差主兑现点）；
- H2：人为干扰轴上干扰后复归成功率 B6 ≥ B0 + 15 pt；
- H3：SRS 使平均步骤分 ≥ B2 + 8%；
- H4：RAP 使不可达/超视野失败率下降 ≥ 50%；
- H5：KFR 滑动检出 AUC ≥ 0.90、误报率 ≤ 5%；
- H6：每步延迟方差 ≤ B0（信誉审计口径）。

## 5. 风险表（含监控指标）

| 风险 | 触发条件 | 监控 | 缓解 |
|---|---|---|---|
| KFR 校准传递失败 | 评测机内环漂移/未知滤波 | 自由空间 ŵ 自洽性自检（应≈0） | Ξ 在线辨识 + DRO 椭圆 + 低置信门控降权 |
| 力方向秩亏误判 | 旋转外力主导场景 | 分类器不确定度 | 只保平动+标量；旋转事件交由视觉 |
| SRS 误检死循环 | 抓取确认误报 | 重试次数分布、epi 日志 | 力+视觉双重验证、重试上限、re-perceive 兜底 |
| 规则对基座移动限制未核实 | feishu 手册未抓取 | 官方答疑 | 预案：pivot 限小幅调整；若禁止则 C10 退化为调度探试/重感知 |
| 重定位超时扣分 | pivot 步数过多 | 重定位耗时占比 | 小步幅 + 每回合 ≤ n_rep 次 |
| chunk 缩短致延迟方差 | 接触期 T_a=1 | 每步延迟记录 | 批处理 + 推理预算重锚（HRT 重锚版） |
| （继承）模型偏差/椭圆覆盖 | 残差不降/覆盖率不足 | 残差斜率、经验覆盖率 | 第 4/5 轮闭环保留 |

## 6. 当前最大风险

**KFR 的校准传递性：动量观测器的全部标定（内环增益 K_p/K_d、传动刚度 k_g、滤波与延迟特性）只能在本地带 F/T 真值的同构台上完成，而评测机器人上不存在任何真值信号可供校验——若评测机内环参数与本地漂移或命令通道有未知低通，τ̂_ext 将系统性偏差，且位置残差法对力方向天然秩亏，偏置的力 token 会同时污染策略、外力分类与调度三处。缓解链（Ξ 在线辨识 → DRO 椭圆鲁棒化 → 低置信门控自动降权 → 每步自由空间自洽性自检）把风险从「缺传感器」转移到「重构量校准可信度」——本质是把第 5 轮的「集合校准可靠性」问题搬进了力觉域，剥洋葱仍在继续。**
<!-- ARTIFACT:END -->