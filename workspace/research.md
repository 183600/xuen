<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：力觉传感 / 容错控制 / 大语言模型）

> 灵感驱动研究循环 · 第 7 轮 · 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 **2026-12-19**
> 承接说明：状态文件已有第 1–6 轮（上一轮为 I-13 TQR-VLA）；本轮提示虽写“第 1 轮”，按状态连续性记为 **第 7 轮**。不推倒重来：先按官方 submission README 与最新公开信息**修剪 I-13 的不可行假设**，再收敛为 **I-14 SFFT-VLA（Sensorless-Force & Fault-Tolerant VLA，LLM 离线编译）**。

## 1. 直觉与动机（先校正事实，再谈创新）

**先承认上一轮押得过猛。** 官方提交 README（https://github.com/unitreerobotics/unibot_submission ，2026-12-19 检索）明确：

- 观测只有 4 路 RGB（head left/right、wrist left/right）+ 双臂关节位置 7+7 + EE 位姿 6+6 + 夹爪开度 1+1 + lower_body 15 + language；**没有力矩、电流、加速度、F/T、触觉、音频**。
- 动作只有 `control_space` 二选一：`joint`（双臂关节位置 7+7）或 `ee`（双臂 EE 位姿 6+6），外加 gripper、pivot；**没有 torque 动作空间，也没有 1 kHz 快时标回路**。
- `action_chunk_size = T_a` 是 metadata 里的固定整数，每步 `get_action` 返回 `(T_a, ...)` 位置目标，由评测端按序执行到下一次调用；**运行期没有函数调用协议，也没有 Agora 式工具结果通道**。

因此 I-13 的 `control_space="torque"`、1 kHz 力矩/阻抗环、两时标 watchdog、把技能做成在线 function-calling，在 UniBot-V1 上都**不是可实现对象**，应删除或降级。保留下来的只有三条洞察：接触需要物理信号、技能需要显式语义、推理必须受时延约束。

再看三句新的灵感词：

1. **力觉传感**：不能新增传感器，也拿不到 G1 电机估计力矩（不在官方 observation catalog）。但可用的“免费力觉线索”其实比上一轮更多：关节指令-到位残差 `Δq`、夹爪指令-到位残差 `Δg`（Dex1 读数 5.5→0 表示 open→close，https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup ，2026-12-19 检索）、EE 位姿残差 `Δx`、以及腕/头相机里的接触、滑移、遮挡、目标位移等视觉证据。把它们融合成**API 原生多线索无传感器力觉代理**，用于“接触门控、卡阻/滑移/执行器异常检测”，而不是冒充校准过的牛顿力传感器。
2. **容错控制**：真实评测已经出现过“右夹爪被命令闭合但观测始终不动”的执行器故障（TabTabTab 参赛复盘，2026-12-18，https://tabtabtab.ai/blog/unibot-challenge ，2026-12-19 检索），更多见的是人为干扰、对象移位、掉落、遮挡、未见物体、机构卡死。单模型策略遇到这些不能继续开环执行错误计划，需要**故障检测→隔离→重构（FDIR）**：快诊断 + 行为冗余（换手、重抓、重定向、重试、等待、安全退让）+ 安全包络 + 时间预算。
3. **大语言模型**：TabTabTab 明确说 agentic LLM 的“思考时间太长，3 分钟（180 s）内跑不完”；官方 README 还提醒会记录每步 `get_action` 时延与波动、动作统计规律性，可能影响成绩可信度。因此**主路径不跑在线 LLM**。但“语言”依然值钱：同一篇复盘里，32 任务规模下用**子任务提示**相对整任务提示，pi0.5 的 100 次成功从 0 提到 31、进度从 0.19 到 0.76（注意：子任务序列由脚本喂入，且 10 任务时反而更差，是重要 caveat）。所以让 LLM **离线**做共享子任务语法、前置/后置条件、接触先验和恢复提示的编译，再蒸馏进一个毫秒级策略；运行时由策略自己预测阶段。

一句话的直觉：**把“力觉”做成无传感器代理，把“容错”做成 FDIR 监督器，把“大语言模型”关在离线编译室里——三者合成一个可塞进远程 API 的单模型方案。**

## 2. 形式化定义

### 2.1 符号与可观测量

- 慢时标 `k`：每次 `get_action(obs_k)`；数据 30 fps，评测调用频率官方未写死，按 30 Hz 设计并实测。
- 可观测：`I_k = {I_k^HL, I_k^HR, I_k^WL, I_k^WR}` 4 路 RGB；`q_k ∈ ℝ^14` 关节位置；`x_k ∈ ℝ^12` 双臂 EE 位姿（各 6D）；`g_k ∈ ℝ^2` 夹爪开度（Dex1 5.5 开→0 闭）；`q̇_k, ẋ_k` 由历史差分；任务语言 `ℓ`。
- 上一轮已发出的动作 chunk 给命令参考：`q^cmd_k, x^cmd_k, g^cmd_k`（取上一 chunk 最后一个已执行/最近意图；实现时按实际执行步对齐）。
- 残差：`Δq_k = q^cmd_k − q_k`；`Δg_k = g^cmd_k − g_k`；`Δx_k = x^cmd_k − x_k`。
- 自由段基线：`b_q, b_g` 由 episode 初段/低速段滑动中位数估计；归一化残差 `η_q = (Δq − b_q)/range_q`，`η_g = (Δg − b_g)/range_g`。
- 力觉代理：`z_k = f_ψ(O_{k−W:k})`，窗口 `W≈8–16`，输出
  `z_k = (p_contact, f̂_k∈ℝ³, p_slip, p_drop, p_jam, p_act, p_cam, σ_k)`，
  其中 `f̂` 是 EE 局部系下的力方向/大小代理（序数或相对量，带不确定度 `σ`），不宣称 calibrated Newtons。
- 接触门：`γ_k = 1[p_contact>θ_c ∧ σ_k<θ_σ]`，带 N-of-M 滞回（避免单帧噪声）。
- 故障码：`F_k ∈ {NONE, OBJ_SHIFT, SLIP, DROP, JAM, OCCLUDE, HUMAN, ACTUATOR, CAMERA, TIME}`。
- 监督状态：`S_k ∈ {NOMINAL, SUSPECT, RECOVER, SAFE_HOLD, DONE}`。
- 离线编译的子任务图：`G=(V,E)`，节点 `v` 有共享名称、参数签名、`pre_v/post_v`、接触先验 `κ_v`（方向/阶段/易损性）、预算 `B_v`、风险与恢复集 `R_v`。
- 内部时间预算：`B=180 s`（公开规则；博客口径，官方规则页不可读）；用 chunk 计数估算 `T_rem = B − elapsed`，不读取隐藏状态。

### 2.2 无传感器力觉代理（SMFE）

```
η_q(t) = normalize(q_cmd(t−1) − q(t) − b_q)
η_g(t) = normalize(g_cmd(t−1) − g(t) − b_g)
η_x(t) = normalize(x_cmd(t−1) − x(t))
v_t    = VisEnc(I_{t−W:t}^{wrist}, I_{t−W:t}^{head})     # 接触/滑移/遮挡/变形/目标位移
z_t    = MLP_TCN([η_q, η_g, η_x, q̇, ẋ, v_t, subtask_emb, κ_v], hist=W)
```

- 接触检测：`c_t = Hysteresis(||η_q||_W > θ_q ∨ ||η_g||_W > θ_g ∨ c_vis, n=3/5)`。
- 卡阻：`p_jam↑ ∧ (进度增量≈0) ∧ (γ=1)` 持续 `τ_jam` 帧（如 3–5 个 chunk）。
- 滑移/掉落：视觉目标相对夹爪位移 + 夹爪闭合阻力变化 + 物体下落/脱离；掉落通常伴随 `p_contact` 突降或目标轨迹异常。
- 执行器故障（如夹爪卡死）：连续多个 chunk 发出明显开合变化而 `g_obs` 变化≈0，或关节命令持续饱和/跟踪残差单调不收敛；相机冻结用帧差≈0 + 跨视角不一致。
- 物理依据（只在准静态/阻抗直觉下成立，不能当标定模型用）：
  `τ_ext ≈ K_p(q_cmd − q) + K_d(q̇_cmd − q̇)`，`Δq ≈ K_p⁻¹ τ_ext`；但 `K_p` 未知且含跟踪滞后/摩擦/重力补偿误差，故用**自由段基线 + 夹爪/视觉独立锚点 + 学习估计 + 不确定度门控**，并只把它当事件/相对信号。

### 2.3 容错控制（FDIR 监督器）

按下式在策略前向内决定执行模式：

```
a_k^nom = π_θ(o_k, h_k, v̂_k, z_{k−W:k})       # 同一 VLA 输出：当前子任务 + 位置 chunk
F_k, conf = Diagnose(S_k, z_k, history, T_rem, plan)
if S_k ∈ {NOMINAL}:
    a_k = a_k^nom
elif S_k == SUSPECT:
    a_k = slow_or_hold_subtask(a_k^nom)       # 降速/短步/保持，不立刻大改
elif S_k == RECOVER:
    a_k = Recovery_{F_k}(o_k, h_k, z_k)        # 换手/重抓/退避/重插/等待/重定向
elif S_k == SAFE_HOLD:
    a_k = hold_or_retract(o_k)                 # 退到安全姿态/松开/保持
elif S_k == DONE or T_rem ≤ 0:
    a_k = hold_last_safe()
a_k = SafetyShape(a_k, q_k, q_prev_cmd)        # 关节限位、速度/加速度/ jerk 约束、平滑
```

状态机约束：`NOMINAL → SUSPECT` 需证据累积（滞回）；`SUSPECT → RECOVER` 需 `P(fault|history)>λ` 且排除单帧噪声；每个子任务最多 `K=2` 次恢复，每次恢复有时限 `B_v`；两次失败或时间不足进入 `SAFE_HOLD`/部分进度提交；禁止无限重试。

### 2.4 大语言模型离线编译（LC-SG）

离线：

```
demos + 任务语言 + 视频/动作分段
  → 事件/分段候选（夹爪事件、速度归零、接触区间）
  → VLM 描述片段 + LLM 对齐到共享子任务词表（reach/grasp/lift/transport/align/
    insert/twist/pull/push/zip/pour/press/regrasp/handoff/retract/wait/place/safe_hold）
  → 每个子任务生成 pre/post、接触先验 κ_v、可恢复故障 R_v、规范化提示
  → 人工抽检 + 在数据/仿真上验证（拒绝幻觉技能与先验）
  → 训练：子任务条件化 SFT + 阶段/验证头 + 恢复头（同一 checkpoint）
```

运行时：不调用外部 LLM；策略由子任务嵌入/提示条件化，阶段由验证头与 SMFE 推进；若阶段预测不确定，回退到上一稳定阶段或确定性安全动作。评估时必须同时报告“oracle 子任务序列”上界与“策略自预测阶段”真实值，避免把脚本喂序列的收益误当模型收益。

## 3. 算法步骤

```
reset():
  清空 last_cmd, last_chunk, Δ/η 历史, 图像特征缓冲, 子任务状态, FDIR 状态机,
  恢复计数, 时间计数, 验证器缓存; 确保跨 episode 零泄漏

get_action(obs_k):
  1) 读取并校验 obs；更新 q/g/x 历史；计算 Δq/Δg/Δx 与基线 b_q/b_g
  2) SMFE: z_k = f_ψ(历史窗口) → p_contact/f̂/p_slip/p_jam/p_act/σ
  3) 取当前子任务 v_k（由策略/验证头推进），κ_v 注入
  4) 基座 VLA: (v_k 候选, 动作 chunk a_k^nom, 验证特征) = π_θ(obs, z, subtask_state)
  5) FDIR Diagnose: 结合 z、残差、进度、恢复次数、T_rem → S_k/F_k
  6) 若 RECOVER: 选 R_{F_k}（换手/重抓/重定向/退避/重插/等待/安全保持）
     若 SAFE_HOLD: 退到安全姿态并保持
     若 TIME 临界: 优先完成可提交的部分进度子任务（释放/放置），不再开新尝试
  7) SafetyShape: 关节限位 + 速度/加速度/jerk 限 + 接触门控柔顺/小步探针
  8) 组动作 dict（joint 或 ee + gripper + pivot + meta.token）
  9) 记录命令与状态，返回 chunk
```

## 4. 复杂度分析

- 基座 VLA（3–4B，bf16，4 路图像缩放后）≈ 30–60 ms/次；受远程接口与固定 `T_a` 约束，p95 必须稳定。
- SMFE（因果 TCN/GRU 编码 4 路小分辨率特征 + 低维残差）≈ 1–3 ms；若共享视觉骨干则额外开销接近 0。
- 验证头/恢复选择：轻量 MLP/head ≈ 0.5–5 ms；确定性 FDIR 与安全整形 <0.5 ms。
- 离线 LLM 编译与数据生成不进入在线时延；推理期零 LLM 调用，避免秒级尖峰与“交互不规律”风险。
- 空间：VLA 权重 7–9 GB + 历史缓冲（W×观测特征）可忽略；多端口共用一个后端时，代价只是 batch/并发加深，不复制权重。

## 5. 正确性论证

**安全（Safety）**：动作始终经过关节限位、速度/加速度/jerk 裁剪与平滑；恢复动作从有限技能库选择且有幅值上界；SAFE_HOLD 有界且确定；无需力矩/低层控制假设，因而不会因接口不支持的力矩命令失效。

**容错完备性（FDIR Coverage）**：对每类可观测故障给定理化签名：对象移位（视觉目标位姿突变/抓空）、滑移/掉落（目标相对夹爪位移 + 接触代理变化）、卡阻（接触高 + 进度停滞）、人为干扰/遮挡（人手/遮挡 + 视觉可见性下降）、执行器故障（命令变化而观测不跟随）、相机冻结（帧差≈0 与跨视角矛盾）、时间耗尽（T_rem≤阈值）。监督器对每类故障有至少一个恢复技能或安全终态；每次恢复有预算，最多 K 次，故不会无限重试。

**活性（Liveness）**：监督状态机有限，SUSPECT/RECOVER 有最大停留；恢复技能有时限；超时或失败两次进入 SAFE_HOLD/DONE；时间预算保证 episode 内终止并优先提交已达到的部分进度。⇒ 不会卡死在错误子任务或无限重试。

**力觉代理的可信边界（Identifiability）**：仅当多个独立线索一致时提高置信度（接触门 + 不确定度门），不作为大动作的直接闭环指令；在自由段用基线扣除跟踪滞后与摩擦偏置；当视觉被遮挡或残差噪声大时退化到 Δq/Δg 规则门控，再退化到 I-12 的 Δ + 技能语法。

**与 I-12 的一致性**：I-12 的 `Δ=q_cmd−q_obs` 是 SMFE 的第一个通道；单模型 skill-MoE/技能语法是子任务嵌入的前身；铰接轴原语是恢复/接触阶段的一类执行器；接触残差 RL 改为在接触门控与故障注入下训练。I-12 的所有模块均可作为退化路径保留。

**LLM 离线编译的边界**：LLM 只生成数据标签、提示、先验与恢复候选，不直接连到动作；所有产物经人工抽检、数据统计与仿真筛选，版本化保存；运行期不依赖外部服务，因此其错误只会影响训练数据质量，不会造成在线时延/可用性风险。

## 6. 已知风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| 无传感器力觉代理不成立/误检 | 虚假接触、错误恢复 | 自由段基线；多线索一致 + 不确定度门控；N-of-M 滞回；退化到 Δq/Δg 规则；只作事件检测 |
| 夹爪刚性/Dex1 无形变信息 | 视觉力线索弱 | 以 Δg 与视觉目标位移/滑移为主；不依赖夹爪形变；仿真里也只用位置控制接口 |
| 故障误报浪费 180 s | 进度下降 | 滞回、恢复预算、先观察后行动、只有持续证据才恢复；报告误报成本 |
| 恢复技能分布外/二次破坏 | 掉落、卡死更严重 | 有限恢复库 + 仿真故障注入筛选 + 有界动作 + 两次失败回安全 |
| 子任务分割/LLM 标签错误 | 阶段错位、路由错 | 事件+视觉双分段、人工抽检、共享词表对齐、数据统计验证接触先验；不依赖 oracle 序列 |
| 子任务提示收益被高估 | 误判路线 | 强制区分 oracle 序列与策略自推进；留出任务/对象；消融整任务提示 vs 子任务提示 |
| 单模型合规解释风险 | 被判多模型/多 checkpoint | 全部学习模块封装在同一策略类/checkpoint 内；LLM 只离线；提供单头回退（子任务嵌入+规则监督） |
| 远程接口时延/波动与动作异常 | 成绩可信度受损/超时 | 运行时零 LLM；固定计算图与 `T_a`；共享后端并发隔离；p50/p95/p99 监控；动作平滑与限幅 |
| 评测调用频率/时序未知 | 时间计数、chunk 假设偏差 | 用实际调用间隔在线估计；不硬依赖 30 Hz；用 `T_a=4/8` 消融；本地 stub + 真机校准 |
| 规则页不可读、榜单口径不一 | 违规或误读排名 | 以官方 README 为准，保存规则页快照；赛前向组委会确认单模型/外部模型/时延口径 |

## 7. 本轮最大风险

**最大风险是“无传感器力觉代理 + 故障验证器”的可辨识性与单模型合规性同时受限**：如果官方判定任何额外验证模型/外部调用都违反“one model”，且位置残差在高摩擦/快运动下无法稳定区分“接触/卡阻”与“跟踪滞后”，I-14 的力觉/容错增益会缩水。缓解：所有学习模块蒸馏进同一 checkpoint 的条件头；SMFE 只作相对事件信号并保留不确定度；任何时刻可退化为 I-12 的 Δ 门控 + 规则 FDIR（夹爪/关节命令-观测不一致、进度停滞、超时）而不损失基线。

**当前最值得押注的一句话**：把“无传感器力觉代理（Δq + Δg + 视觉接触）”作为故障第一信号，配合同一 checkpoint 内的容错监督器（换手/重抓/退避/时间预算），并用 LLM 离线编译的共享子任务语法训练基座——这是不新增传感器、不违反单模型与远程 API 约束下，最可能同时抬升 32 任务成功率与步骤分的杠杆。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-14 SFFT-VLA 完整设计 · 第 7 轮（2026-12-19）

> 名称：**SFFT-VLA**（**S**ensorless-**F**orce & **F**ault-**T**olerant VLA，LLM 离线编译共享子任务语法）
> 定位：在 **Unitree UniBot World Challenge** 官方远程策略接口（仅位置目标、无 F/T、无力矩/电流、单模型、32 任务、每任务 10 次 ×180 s、五类泛化）上，做“**无传感器力觉代理 → 故障检测/隔离/重构 → 单 checkpoint 容错 VLA**”，并用 LLM **离线**编译共享子任务词表、接触先验与恢复数据。
> 状态：**第 7 轮方案**，承接状态文件第 1–6 轮（I-12 JD-SC-VLA → I-13 TQR-VLA）；本轮先修剪 I-13，再把 I-12 的 Δ/技能/残差/时延工程升级为 I-14。未做真机/训练验证，所有数字目标均为待检假设。
> 继承/修剪说明见 §3；来源与检索日期见 §12。

---

## 1. 本轮事实基线（官方/公开，检索日期 2026-12-19）

| # | 事实 | 数值/结论 | 来源（检索 2026-12-19） | 置信度/备注 |
|---|---|---|---|---|
| F1 | 官方观测接口 | 4 路 RGB（`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist`）+ 双臂关节位置 7+7 + 夹爪 2 + EE 位姿 6+6 + `lower_body` 15 + `language`；**无 audio、无 F/T、无力矩/电流/加速度** | 官方 README https://github.com/unitreerobotics/unibot_submission ；示例 `example/example_env.py` | 高（官方仓库） |
| F2 | 官方动作/元数据 | 动作仅 joint（7+7）或 ee（6+6）位置目标 + gripper 2 + pivot + `meta.token`；`control_space` 二选一、互斥；`action_chunk_size = T_a` 为固定 metadata；**无 torque 控制、无低层力矩环、无运行期工具调用协议** | 同上 | 高（官方仓库） |
| F3 | 评审时延/动作统计 | README 说明评测全程通过网络逐步调用 `get_action`，每步响应时延与内容会被记录；评估成绩可信度时**可能**综合每步时延及波动、返回动作的统计规律性，并要求每步推理时延稳定、动作格式规范、无异常离群值、交互模式规律 | 官方 README.zh §6 https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md | 高（官方措辞）；具体扣分公式未知 |
| F4 | 多端口共享部署 | 每个 robot 一个 port；共享一个模型需并发服务与每端口状态隔离 | 同上 | 高（工程要求） |
| F5 | 任务与规模 | 32 项真实桌面任务；官方挑战页称 32,000 条演示、169 小时；数据集索引显示 32 个 LeRobot v3 仓库、约 33,276 episodes / 18,282,246 frames / 811 GB；五类泛化：位置、干扰物、背景、未见物体、人为干扰 | https://unibot.unitree.com/challenges.html ；https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge ；https://tech.ifeng.com/c/8ueO0H1KMK7 | 高；32k 与 33,276 为四舍五入/采集口径差 |
| F6 | 数据格式 | 4 相机 AV1 480×640×3、30 fps；观测含双臂 7+7、夹爪、lower_body 15、EE pose、legs、language 等；动作含双臂 7+7、夹爪、lower_body、legs、waist、EE；Apache-2.0；LeRobot v3.0 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （另有 31 个单任务仓库） | 高（单任务卡示例） |
| F7 | Dex1 夹爪范围 | **5.5（open）→ 0.0（close）**；纠正上一轮记录 `0–4.5` | 同上 | 高；方向相反，归一化时须保留符号或按“闭合阻力”定义 |
| F8 | 官方任务形态（博客列举） | 键盘锁扣/拔插头/插网线/写字母块拼词/果盘分配/工具长程/手机入盒/针筒液体；细接触、铰接、长程、未见物体、推理并存 | https://tabtabtab.ai/blog/unibot-challenge | 中（参赛者复盘，非官方任务说明书） |
| F9 | 官方规则文档 | Feishu 规则页客户端渲染，curl/webfetch 取不到正文；EN https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ，CN https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 同上链接 | 不可读；单模型边界、频率、时延硬阈值未证实 |
| F10 | 排行榜现状 | `leaderboard.html` 本轮直连被 EdgeOne/前端渲染阻隔（上一轮记录 HTTP 567），未确认当前榜单；**上一轮（2026-12-18）状态快照**：MolmoAct 29.7%/39.0；WALLOSS 28.5/38.9；DreamZero 27.9/37.9；spirit 25.9/34.4；DM 23.5/31.7；PI 22.8/30.6；GigaBrain 22.6/29.5；gr00t 20.5/28.1 | 状态文件前轮；https://unibot.unitree.com/leaderboard.html | 中低（历史快照，未复核） |
| F11 | 参赛者自述成绩 | TabTabTab 自述平均成功率 **31.6%**、平均任务进度分 **52.1**；32 任务中 19 项至少成功一次；每任务 10 次 ×180 s；8 台 G1 并发；曾出现右夹爪指令闭合但观测不动，经现场监控发现并报修 | https://tabtabtab.ai/blog/unibot-challenge （2026-12-18 发布） | 中（自述，非官方榜单；细节经搜索索引，正文 JS 受限） |
| F12 | 子任务提示与推理成本 | 32 任务下 pi0.5：整任务提示约 0.19 进度、0/100 成功；子任务提示约 0.76、31/100；但子任务由脚本喂给正确序列（oracle），10 任务对照反转为整任务 0.76/53 vs 子任务 0.60/16；agentic LLM 思考过慢，180 s 内跑不完；场景翻转率 17%，20 episodes 单次照运气可摆动约 15 分 | 同上 | 中低（oracle 脚本 + 搜索摘要；必须看原文表与 checkpoint 差异） |
| F13 | 学术故障恢复 | FLARE（CVPR 2026）：失败感知重试/重置 + 扰动桥接 + 离线 MLLM 失败分析/在线监控，比 pi0.5 +11.8，平均 84.0%；VLA-Corrector（2609.06508）：阶段验证器 + 恢复提示，验证器 p50 0.457 ms/p95 0.589 ms，失败检测 AUROC 0.902，恢复成功 75–77%；FRAMES（2609.22538，Unitree G1）：VLM 监控 100 trials 94% 准确率 | https://openaccess.thecvf.com/content/CVPR2026/html/Zhao_FLARE_A_Failure-Aware_Framework_for_Autonomous_Correction_and_Recovery_in_CVPR_2026_paper.html ；https://arxiv.org/html/2609.06508 ；https://arxiv.org/html/2609.22538v1 | 中高（论文摘要/网页） |
| F14 | 视觉/无传感器力估计证据 | Forces for Free：腕相机视觉力估计误差 0.15–0.38 N/2.5 N；Visual Predicted Force：Fin Ray 形变 MAE 0.91 N vs 4.20 N；NoContactNoWorries：视觉+本体接触 F1 0.82–0.84；IROS 2026 F/T–视觉扩散融合报告相对最强基线 +14% 成功率；RoboFAC 提供接触分类评测 | https://www.science.org/doi/10.1126/scirobotics.adq5046 ；https://arxiv.org/html/2610.04741v1 ；https://arxiv.org/html/2606.24450v2 ；https://ieeexplore.ieee.org/document/11776267 ；https://arxiv.org/html/2505.12224v5 | 中高；力估计多依赖形变/专用视觉，UniBot 不可直接假设 |
| F15 | 无传感器力估计的接口依赖 | 基于遥操作状态的无传感器力估计（JFR 2026）用机器人关节位置/速度/力矩的 RNN；Force-Aware RL（2609.13779）用广义动量观测器 + 力矩/电流/执行器模型；**UniBot 只暴露位置与夹爪，无法直接照搬** | https://onlinelibrary.wiley.com/doi/10.1002/rob.70330 ；https://arxiv.org/html/2609.13779v1 | 高（方法接口限制） |

**要点**：官方 API 让“力觉”必须走**无传感器代理**；“容错控制”必须落在**位置 chunk + 安全整形 + 行为重选**；“LLM”必须离开在线主环，否则违反时延稳定性与 180 s 预算。TabTabTab 的 31.6%/52.1 与上一轮榜单 29.7%/39.0 不可直接比较（不同时间/口径/自述），但都说明成功率 < 35%、进度分仍有大空间。

---

## 2. 头部方法与本轮瓶颈

- **头部形态**：上一轮快照头部以强 VLA/世界动作模型（MolmoAct、WALLOSS、DreamZero、pi0.5 系等）为主，成功率 ~20–30%、步骤分 ~28–39%。参赛复盘显示，强基座 + 子任务提示可较高，但受 **180 s**、未见物体、干扰物和硬件故障限制。
- **本轮确认/新增瓶颈（创新应打这里）**：
  1. **接触末段无物理反馈**：插拔/锁扣/扭转/针筒/拉链等靠位置误差不足以判定卡阻/到位；API 无 F/T、无力矩/电流，模型“盲插”易卡死或因未见物体错配。
  2. **长期故障恢复缺失**：掉物、移位、滑移、遮挡、人为推搡、夹爪/相机异常会破坏整个 chunk 计划；纯 VLA 继续执行错误计划，浪费 180 s 预算。真实评测现场已观察到夹爪指令不跟随。
  3. **子任务结构有效但不可用 oracle 脚本**：32 任务规模下子任务提示提升显著（F12），但评测时没有正确子任务脚本；必须由策略/轻量验证器自己推进，且 10 任务反转提示不能假设普适。
  4. **运行期 LLM 不现实**：agentic LLM 思考时间超过 180 s；官方还可能因时延波动/不规律交互判低可信度（F3）。LLM 的价值应转为离线数据/语法/恢复提示编译。
  5. **未见物体/背景/干扰物**：依赖浅层背景相关或单一视角；需要物体相对位移、接触/滑移证据和跨视角一致性，而非过拟合场景。
  6. **单模型与远程时延约束**：不能为每个任务/监督器堆独立模型；共享后端多端口需状态隔离与稳定 p95，避免不规则 chunk 和离群动作。

---

## 3. 继承、修剪与理由（优先深化修剪，不推倒重来）

| 上轮内容 | I-14 处置 | 理由 |
|---|---|---|
| I-12 关节空间 `Δ=q_cmd−q_obs` 接触代理 | **保留并升级**为多线索 SMFE 的第一通道（加 Δg、Δx、视觉、基线、不确定度） | 接口兼容；仍有自由段跟踪滞后/摩擦歧义 |
| I-12 单模型技能语法 + skill-MoE + router | **保留并改造**为共享子任务图 + 阶段/验证头 + 子任务嵌入；全部同 checkpoint | 子任务提示有效（F12），但必须自预测阶段 |
| I-12 铰接轴/螺旋/棱柱原语 | **保留**为 insert/twist/unlock 等子任务的接触先验与恢复基础 | 预测器不可靠时仍可用几何先验 |
| I-12 接触残差监督 + 仿真 RL + 蒸馏 | **升级**为接触门控、故障注入下的残差/恢复 RL（CG-RRL），零初始化、有界、蒸馏回同模型 | 位置接口只能通过小幅修正/行为重选影响物理交互 |
| I-12 技能级 RL + 恢复 | **升级**为 FDIR 监督器（检测→隔离→重构→时间预算）训练独立恢复头 | 现场故障证明需要显式容错状态机与有限恢复库 |
| I-12 时延/端口工程 | **保留并强化**：共享后端、每端口隔离、固定 `T_a`、p50/p95 监控、动作平滑/离群抑制 | F3/F4 官方明确可能看时延波动与动作统计规律 |
| I-13 `control_space="torque"`、1 kHz 力矩/阻抗环 | **删除** | 官方无 torque 动作空间、无 1 kHz 低层回路；远程逐次调用 |
| I-13 `τ_ext ≈ K_pΔ + K_dΔ̇` 力矩/阻抗控制 | **降级**为 SMFE 的物理直觉，不作为控制律，不输出牛顿力承诺 | `K_p` 未知、含滞后/摩擦/重力误差；只能做相对事件 |
| I-13 在线 function-calling/工具协议 | **删除并替换**为离线共享子任务语法/提示与内部阶段图 | API 无工具反馈通道；运行期外部调用拖慢且时延不规则 |
| I-13 两时标 30 Hz/1 kHz | **删除**；保留单一慢时标 + 轻量同步前向（可选事件触发等待，但不是 1 kHz） | 接口只接受 chunk；事件触发仍需恒定计算图以稳时延 |
| 运行期 LLM/外部 VLM 大模型主管 | **删除**；LLM 仅离线编译与数据生成；在线只用同 checkpoint 小头 | 180 s 不够 + F3 时延稳定/动作规律可信度 |
| TabTabTab 式“脚本喂正确子任务序列” | **不继承**为在线方案；仅作为评估上界/诊断 | 评测无 oracle 序列；必须测自预测阶段 |

---

## 4. 创新点清单（I-14.1–I-14.7）

| ID | 名称 | 做法（新在哪） | 动机/对应瓶颈 | 技术可行性 | 资源/落地步 | 主要风险 | 优先级 |
|---|---|---|---|---|---|---|---|
| **I-14.1** | **API-SFE 多线索无传感器力觉代理** | 融合 `Δq/Δg/Δx + 基线 + q̇/ẋ + 腕/头视觉接触/滑移/遮挡/目标位移`，因果 TCN/GRU 输出 `p_contact, f̂(相对), p_slip, p_drop, p_jam, p_act, p_cam, σ`；自由段校准 + 不确定度门控 + N-of-M 滞回 | 无 F/T/力矩/电流；单一 Δ 有跟踪滞后歧义；接触末段失败多 | 高：输入皆官方可见；2–5 ms 头；仿真有力标签 | W1 校验残差/基线；W3 仿真预训练；W4 真机弱标注校准；消融视觉/Δg 通道 | 代理不具物理可辨识性；Dex1 刚性夹爪视觉弱；误报 | **P0** |
| **I-14.2** | **FTS-FDIR 容错监督器** | 故障码 `OBJ_SHIFT/SLIP/DROP/JAM/OCCLUDE/HUMAN/ACTUATOR/CAMERA/TIME`；证据累积与状态机 NOMINAL→SUSPECT→RECOVER→SAFE_HOLD/DONE；行为冗余：换手、重抓、重定向、退避、重插、等待、安全保持；每子任务最多 2 次恢复、有时限 | 掉物/移位/人为干扰/执行器故障；纯 chunk 继续执行会恶化 | 高：规则+轻量学习验证器；恢复库可脚本/RL 混合；可并在同 checkpoint | W3 规则与故障库；W4 恢复头训练；W5 真机/仿真门控 | 误报浪费预算；恢复动作 OOD；安全退化 | **P0** |
| **I-14.3** | **LC-SG LLM 离线共享子任务编译器** | 离线用 LLM 把 32 任务演示/语言对齐到共享子任务词表（≤20 类），生成 pre/post、接触先验（方向/阶段/易损性）、恢复候选、规范化提示；抽检/仿真筛选后蒸馏进单模型；运行期零 LLM；强制区分 oracle 序列 vs 自预测阶段 | 子任务提示有信号（F12）但评测无脚本；在线 LLM 太慢/时延不稳；跨任务共享迁移 | 中高：LLM 离线仅数据/标签，不需新评测接口；SFT 可消化 | W2 分段+LLM 编译+QA；W2–W3 SFT/头；W7 消融 | LLM 幻觉先验/标签噪声；oracle 误报；共享词表不匹配 | **P1** |
| **I-14.4** | **FIRE 故障注入与恢复数据引擎** | 仿真 + 演示 replay 增广：对象移位、滑脱/掉落、卡片、遮挡、人手推/挡、关节滞后、夹爪卡死（指令-观测脱离）、相机冻结、网络抖动；自动打故障/恢复/进度标签；仿真真值供 SMFE | 故障数据稀缺；真实评测已见夹爪执行器异常；可比对 FLARE 失效桥接 | 中高：MuJoCo/Isaac + 回放；造数据并行度高；真机只做小规模验证 | W1 环境/接口 stub；W3 生成/训练；W4 评估 | Sim2real 差距；故障注入不真实；标签偏差 | **P1** |
| **I-14.5** | **CG-RRL 接触门控残差 RL** | 基座输出冻结/低 lr，残差从 0 初始化且有界（位置/夹爪小幅调、接触时降速/小步/退让）；仅在 `γ=1` 或需故障恢复时激活；Sim RL 后蒸馏；保留 `T_a=4/8` | 位置 chunk 无法 1 kHz 力控，但可做接触相小修正与防卡 | 中高：小残差/动作空间；仿真并行；蒸馏可行 | W4 训练/消融；W5 真机 | 残差破坏稳定/离群；sim2real；延迟 | **P2** |
| **I-14.6** | **DAS 截止时间感知 anytime 调度** | 依据 chunk 的预计时长/阶段 DAG/`T_rem`；`score(v)=P_success(v)·ΔV(v)/T̂(v)`；临近 180 s 优先完成可落地/释放/放置的部分进度，不做无限重试；释放/放置结构化 | 180 s 硬限制；排名先成功率再步骤分；长程任务易在前段耗尽 | 高：确定性/小型学习调度头；不读隐藏状态 | W2 进度价值定义；W5 评测；W6 消融 | 子任务价值/时长不准；过早放弃；避免针对评分器博弈 | **P2** |
| **I-14.7** | **CL-RI 恒定低抖动远程接口工程** | 固定计算图与 `T_a`、共享后端并发、每端口状态/缓存隔离、`reset()` 全清、安全平滑/离群抑制、p50/p95/p99/抖动/动作离群监控；拒在线 LLM；事件恢复也走同计算图 | F3/F4 明确可能看时延波动/动作规律；多机器人并发 | 高：纯工程；对推理服务可压测 | W1 stub+压测；W6 实测；全程 | 外部网络抖动不可控；GPU 排队；状态泄漏 | **P1**（横切基座） |

**建议组合**：P0（I-14.1 + I-14.2）是差异化核心；P1（I-14.3 + I-14.4 + I-14.7）是数据/合规/时延支撑；P2（I-14.5 + I-14.6）视前两层有效后加。若资源紧，先做 **I-14.1 + 规则版 I-14.2 + I-14.7**，再训练恢复头与 I-14.3。

---

## 5. 领域与学术定位

- **故障恢复**：FLARE（CVPR 2026）强调离线 MLLM 失败分析、重试/重置与扰动桥接；VLA-Corrector 用 stage-aware 验证器 + 冻结 VLA 的 prompt 恢复（低至毫秒级）；FRAMES 在 Unitree G1 上用 VLM 监控 94% 准确率。I-14 与它们的差别：**不接外部大模型/VLM 在线**，验证器/SMFE 蒸馏为同一 checkpoint 小头；主信号是**位置残差 + 夹爪残差 + 视觉接触**，而非只凭视频；恢复执行由**有限 FDIR + 行为冗余**完成。
- **无传感器力估计**：JFR 2026 与 Force-Aware RL 使用力矩/电流/动量观测器，UniBot 不可得；Forces for Free / Visual Predicted Force / NoContactNoWorries 依赖专用视觉或形变夹爪，UniBot 的 Dex1 为刚性平行夹爪。I-14 的差别：**只做 API 残差 + 普通 RGB 的相对事件/不确定度代理**，不声称绝对力。
- **LLM 用法**：与把 LLM 作为在线 supervisor/agent 不同，I-14 只离线编译共享子任务语义与故障数据；运行期保持恒定低时延，符合官方“时延稳定/交互规律”导向（F3）。
- **单模型**：FLARE/style 往往外挂 MLLM 监控与独立恢复器；I-14 明确将所有学习模块放同一 checkpoint 的条件头/适配器，训练期可用 LLM/独立教师，部署统一蒸馏。

---

## 6. 架构与数据流

```
                     ┌──────────────────── 同一策略类（单 checkpoint） ────────────────────┐
obs_k: 4×RGB, q(14), EE(12), g(2), lower_body(15), lang
 + 历史窗口 W + 上一 chunk 的 q_cmd/g_cmd/x_cmd
                     │                                                                     │
                     ├─► [SMFE 头]  ηq/ηg/ηx + 基线 + q̇/ẋ + 腕/头视觉接触特征              │
                     │        └─► z_k = (p_contact, f̂, p_slip, p_drop, p_jam, p_act, p_cam, σ)│
                     │                                                                     │
 共享基座 (3–4B VLA, 冻结或 LoRA) ─► v_k 候选(子任务嵌入) + a_k^nom 位置 chunk            │
                     │        ▲                                                           │
                     │   [阶段/验证头] 预测当前子任务阶段/进度（替代 oracle 脚本）             │
                     │                                                                     │
                     ├─► [FTS-FDIR 监督器] 规则+学习验证器：F_k、conf、S_k、T_rem           │
                     │        ├─ NOMINAL → 基座 chunk                                      │
                     │        ├─ SUSPECT → 降速/小步/保持观察                              │
                     │        ├─ RECOVER → 恢复头/库：换手/重抓/重定向/退避/重插/等待        │
                     │        ├─ SAFE_HOLD → 退到安全姿态/松开/保持                        │
                     │        └─ DONE/TIME → 保持并优先提交部分进度                         │
                     │                                                                     │
                     └─► [安全整形] 关节限位、dq/ddq/jerk 限、动作平滑、接触门控残差/小步探针  │
                                     │                                                       │
                                     ▼                                                       │
       action dict: (T_a, joint 7+7 或 ee 6+6), gripper 2, pivot, meta.token ───────────────┘
```

- **动作空间**：主选 `joint`（与 I-12 一致，便于限位/平滑/残差；避免 IK 奇异）；若某些任务 ee 更稳，允许按任务配置切 `ee`，但 `control_space` 在 episode 内不变。
- **固定 chunk**：默认 `T_a=8`（30 Hz 下约 267 ms 规划步长；网络评测调用可按实际节拍执行）；消融 `T_a=4/8/12`。不能用 metadata 动态改 `T_a`（官方是固定配置），所以所有时间感知与恢复在每 chunk 边界决策。
- **状态与并发**：每端口独立 `PolicyState`：`last_cmd, last_chunk, 基线 b_q/b_g, 残差缓冲, 视觉特征缓冲, 子任务阶段, FDIR 状态机, 恢复次数, 时间计数, 验证器缓存`；`reset()` 清空；共享权重只读。禁止跨端口共享统计/缓存。
- **推理稳定**：固定输入 resize、固定序列长度、固定前向路径；不做动态早退/可变步数搜索；事件恢复用同一小头一次前向，不追加秒级模型调用。

---

## 7. 形式化与算法

### 7.1 SMFE（API 原生无传感器力觉估计）

输入窗口 `O_{k−W:k}`：

```
ηq_t = clip((q_cmd_{t−1} − q_t − b_q) / range_q, −1, 1)
ηg_t = clip((g_cmd_{t−1} − g_t − b_g) / range_g, −1, 1)   # Dex1: close 方向为 g 减小；保留符号
ηx_t = clip((x_cmd_{t−1} − x_t − b_x) / scale_x, −1, 1)
u_t  = [ηq_t, ηg_t, ηx_t, q̇_t, ẋ_t, ΔI-wrist-flow, ΔI-head-flow, contact-visual-embed, subtask_embed, κ_v]
z_t  = Heads(TCN(u_{t−W+1:t}))   # 每个量一项，σ_t 校准
```

- 基线 `b_q, b_g, b_x`：episode 前段自由运动/低速段滑动中位数；或按机械臂姿态分箱的离线基线。避免把重力下垂静态偏差误作接触。
- 接触逻辑：`c_t = Hysteresis((||ηq||>θq ∨ ||ηg||>θg ∨ c_vis) ∧ σ_t<θσ, on=3/5, off=2/5)`。
- 卡阻逻辑：`jam_t = 1[p_jam>θjam ∧ (phase_progress_t − progress_{t−τ} < ε) ∧ c_t]`。
- 滑移/掉落：`slip_t = 1[p_slip>θslip ∧ object_gripper_relative_motion_t > δ_rel]`；`drop_t = 1[p_drop>θdrop ∧ contact_lost]`。
- 执行器/相机异常：夹爪 `|Δg_cmd|>δc` 持续 2 chunk 且 `|Δg_obs|≈0`；关节命令持续接近限位/饱和但 `ηq` 单向累积；`frame_diff≈0` 且跨视角估计矛盾 → `p_act/p_cam` 高。
- **不输出绝对牛顿值**：`f̂` 为相对/序数/方向代理（训练时用仿真真力做排序/分类蒸馏与尺度归一化，可带 `σ`）；真实部署只以概率/门控使用。
- **训练**：仿真接触真值（MuJoCo/Isaac）预训练；HF 演示用动作/夹爪事件 + 人工/VLM 弱标签；真机/回放小样本校准概率；按任务留出评估。

### 7.2 FTS-FDIR（容错监督）

故障表（可观测签名 → 隔离 → 恢复）：

| 故障码 | 可观测签名（无传感器） | 隔离/确认 | 恢复/重构候选 |
|---|---|---|---|
| OBJ_SHIFT | 视觉目标位姿/位置突变、抓空、接近后无接触 | 跨视角 + 目标跟踪 | 重新定位/再接近/改抓取点/换手 |
| SLIP | 目标相对夹爪滑移、Δg/视觉接触变化、姿态偏 | 连续 2 chunk 证据 | 加大/调整抓取位、重新抓取、放回重放 |
| DROP | 接触代理骤降、目标下落/脱离视野 | 接触+视觉+EE 稳定 | 若目标仍在台面：重抓；否则 `SAFE_HOLD`/放弃该子任务、优先其他可完成进度 |
| JAM | `p_jam` 高 + 进度停滞 + 接触高 | 持续 `τ_jam` 且非纯滞后 | 小幅退避（1–2 mm/小角）→ 重对准 → 小步重试 → 重定向/换手；最多 2 次 |
| OCCLUDE/HUMAN | 遮挡/人手检测、视觉可见性骤降、非预期外力代理尖峰 | 视觉 + 残差一致性 | 暂停/退避等待、保持抓取/保持安全距、恢复后重验证目标 |
| ACTUATOR | 夹爪命令变而观测不变；关节长期不跟随/饱和 | 执行器专项检查 2–3 chunk | 标记该臂不可用 → 换另一臂/改计划/安全保持；禁止无效重试 |
| CAMERA | 冻结帧、跨视角不一致、图像异常 | 帧差 + 跨视角 | 用可用视角/本体代理继续保守运行或安全保持；避免盲目动作 |
| TIME | `T_rem < B_remaining_subtask` 或总恢复预算耗尽 | 内部时钟 | 停止开新尝试；完成并提交当前可落地部分进度；放置/释放后保持 |

- 概率与代价决策：`recover if P(F_k|hist)>λ_F`，λ 由误报代价（浪费时间/扰动）与漏报代价（卡死/掉落）在仿真/回放调；使用滞回避免抖动；低置信度先 `SUSPECT` 观察。
- 恢复预算：每子任务总恢复次数 `K≤2`、总恢复时间 `≤0.3·B_v`；两次失败或 `T_rem` 不足 → `SAFE_HOLD` 或按 DAS 切换。
- 安全包络：任何恢复动作都经同一 `SafetyShape`（关节限位、速度/加速度/jerk、幅值/时长限制）。不依赖低层力矩指令。

### 7.3 LC-SG 离线编译与子任务语法

**共享子任务词表（初版 ≤20 类，可增删）**：`reach, grasp, lift, transport, align, insert, twist, pull, push, zip, pour, press, regrasp, handoff, retract, wait, place, release, safe_hold, recover_to_home`。

每个子任务记录：
- `pre_v`（可见/已抓/位姿就绪/空隙）；
- `post_v`（稳定抓稳/插入到位/夹爪开合完成/释放）；
- `κ_v` 接触先验：预期接触阶段（接近-接触-推入-扭转）、方向（轴向/横向/旋转）、易损性（湿/软/细）、失败模式；
- `R_v` 对应故障与恢复候选；
- 规范化语言提示（供 SFT 和子任务嵌入，不要求在线 LLM）。

**离线流程**：
1. 演示分段：夹爪开合事件 + EE/关节速度变化 + 视频镜头变化；VLM 生成片段描述。
2. LLM 将片段对齐到共享词表，输出结构化 JSON（子任务名、参数、pre/post、κ_v、R_v、提示）；拒绝词表外技能。
3. 自动校验：κ_v 与数据统计（接触期残差/夹爪事件/速度）对齐；抽检 10–20%；人工修正高价值/高风险任务。
4. 训练：子任务条件化 SFT/提示 + 阶段/验证头 + 恢复头；LLM 不参与在线。
5. 可选合成恢复数据：LLM 生成恢复候选文本/参数 → 仿真执行筛选（成功/安全）→ 蒸馏进恢复头。
6. 评估：对照 (a) 整任务提示；(b) oracle 子任务序列（上界）；(c) 策略自预测阶段（真实设置）；并做留一任务/对象/背景泛化。

### 7.4 DAS 截止时间感知（180 s）

- `T_rem = 180 − Σ chunk 执行估计`（用实际调用间隔更新，避免假设恒 30 Hz）。
- 子任务 DAG 以阶段与对象为节点，每节点估计 `P_success(v)`、价值 `ΔV(v)`（完成/放置/释放/插入到位等可提交进度）、时长 `T̂(v)`。
- 规划选择：`v* = argmax_{feasible v} P_success(v)·ΔV(v)/max(T̂(v), ε)`；临近截止预留安全收尾时间，优先锁住已验证的部分进度（例如已抓住/已放置/已插入的物件稳定释放），不开启预计无法完成的新长程子任务。
- 训练：用演示/仿真轨迹拟合时长与成功预测；规则作为兜底。**不读取隐藏分数，不针对评分器做投机**；只使用公开成功率+步骤分目标与内部状态。

### 7.5 伪代码

```python
class SFFTPolicy:
    def reset(self):
        self.hist.clear(); self.smfe_state = None; self.fts = FTSState()
        self.subtask = SubtaskState(); self.cmd_hist.clear(); self.clock = Clock(180.0)

    def get_action(self, obs):
        self.clock.tick(); self._validate(obs)
        q, g, x = obs.joints, obs.gripper, obs.ee_pose
        cmd_ref = self.cmd_hist.last()                  # 上一 chunk 末命令（按执行对齐）
        eta = self._residuals(q, g, x, cmd_ref)         # Δq/Δg/Δx + 基线
        vis = self.encoder(obs.images)                  # 腕/头视觉特征
        z = self.smfe.head(self.smfe_buf.push(eta, vis, obs))  # z_k
        # 基座 VLA（同 checkpoint）+ 阶段/验证头
        subtask_emb, phase_logits, valid = self.base_vla(
            obs, z, self.subtask.embed, self.subtask.history)
        v, advance = self.subtask.step(phase_logits, z, valid)   # 自推进，不读 oracle
        a_nom = self.base_vla.act(obs, z, v, self.subtask.embed)
        # FDIR
        F, conf = self.fts.diagnose(z, eta, a_nom, v, self.clock.rem,
                                    self.subtask.attempts, self.subtask.progress)
        mode = self.fts.state_machine(F, conf, self.clock.rem)
        if mode == "RECOVER":
            a = self.recovery_head.act(obs, z, F, v, self.fts.budget)
        elif mode == "SAFE_HOLD":
            a = self.safe_hold(obs)
        elif mode == "NOMINAL":
            a = self.contact_shaped(a_nom, z, v)        # γ 门控小残差/降速
        else:  # SUSPECT
            a = self.slow_or_observe(a_nom, z, v)
        if self.clock.rem <= self.clock.reserve or v is done:
            a = self.commit_partial_or_hold(a, obs, v)
        a = self.safety_shape(a, obs, z)                # 限位/速度/加速度/jerk/平滑
        self.cmd_hist.record(a, obs); self.subtask.maybe_advance(advance, v)
        return self.to_action_dict(a, obs)              # joint 或 ee + gripper + pivot + token
```

---

## 8. 数据集与实验设计

### 8.1 数据切分与任务分组

- **全量**：32 任务 LeRobot v3 数据（约 811 GB、33k episodes；4 相机 30 fps）。优先抽 8–12 个有代表性的接触/铰接/长程/干扰任务做高频迭代，再扩到 32 任务。
- **接触丰富子集**：Unlock、ZipUp、PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、RemovePinnedNote、插拔/扭转/锁扣类（按官方任务表最终确认）。
- **长程/干扰/背景子集**：长序列、未见物体、目光/人干扰、背景变化任务。
- **留出**：留一任务（32 中留 3–4 个）、留一对象实例、留一背景、按五类泛化轴分别评估；防止子任务词表泄漏标签。
- **故障数据**：仿真注入 + 演示 replay 增广；真机小规模（安全故障如故意错位/遮挡/夹爪空闭，不制造硬件损坏）。
- **样本与检验**：根据 TabTabTab 17% 场景翻转率/±15 分波动（F12），任何单任务比较不能只看单次；用多 episode、多 seed、固定评测顺序，报告置信区间与最小可检测效应。

### 8.2 基座与实现选择

- 基座候选：3–4B VLA（MolmoAct2 系 / WALL-OSS-0.5 / DM0 等，按官方基线/可获取权重与推理成本选择；若 7B+ 延迟超预算，叠蒸馏到 3B 学生）。所有模块共用一个 checkpoint；LoRA/Adapter 也封装在同一模型加载路径。
- 输入：4 路 RGB 统一 resize/裁剪（保留腕部细节），language，前 W 帧本体/残差；`T_a=8` 默认；动作规范化在官方范围/limb 限位内。
- 推理：bf16，批量=1/端口；共享服务可并发；固定计算图；p50/p95/p99 与抖动记录。
- 动作安全：连续 chunk 平滑、末帧与下一 chunk 首帧衔接、速度/加速度/jerk 限幅、异常值裁剪/丢弃重算（保持固定计算步数，避免时延尖峰）。

### 8.3 基线/消融

1. B0：整任务提示 SFT 基座 VLA（无 SMFE/FTS）。
2. B1：I-12 Δ 门控 + 技能语法（上一轮基线，估计）。
3. B2：B1 + 多线索 SMFE（无 FTS 学习恢复，仅规则）。
4. B3：B2 + FTS-FDIR（规则/验证器 + 恢复库，无 LLM 离线语法）。
5. B4：B3 + LC-SG 共享子任务提示/阶段预测。
6. B5：B4 + FIRE 故障注入训练/恢复头。
7. B6：B5 + CG-RRL 接触门控残差 RL。
8. B7：B6 + DAS 截止调度 + CL-RI 时延/多端口工程（完整 I-14）。
- 消融：去视觉通道；去 Δg/夹爪残差；去前段基线；SMFE→单一 Δq；无不确定度门控；FTS 只规则 vs 学习验证；恢复预算 1/2/3；`T_a=4/8/12`；oracle 子任务 vs 自预测阶段；每模块独立模型 vs 同 checkpoint 蒸馏；在线时延注入（人为 jitter）对成功率/离群动作影响。

### 8.4 指标

- **任务指标**：平均成功率、平均步骤分（progress）、分五类泛化轴、按任务族（接触/铰接/长程/未见/干扰）。
- **故障与恢复**：SMFE 接触事件 AUROC/F1、夹爪卡死/滑移/卡阻检测 P/R/F1、误报率、恢复触发正确率、恢复后子任务成功提升、误报导致的预算损失；`time-to-detect`、`time-to-recover`。
- **规划/预算**：子任务阶段准确率/边界 F1、oracle 与自预测差距、180 s 内完成率、超时/安全保持率、部分进度提交率。
- **子任务提示**：整任务 vs 共享子任务预测 vs oracle 序列差距。
- **系统工程**：p50/p95/p99 时延、抖动方差、动作 jerk/离群率、关节限位违规数、跨端口串扰/状态泄漏测试。
- **安全**：安全保持次数、越界/异常动作数、恢复导致二次掉落率。

### 8.5 评测门槛（Go/No-Go，目标而非既得结果）

- **G0 离线诊断**：接触事件检测 AUROC≥0.85（接触子集）；夹爪执行器异常召回≥0.90、误报≤0.05；SMFE 延迟 <5 ms；子任务词表覆盖≥95%，人工抽检一致率≥90%。
- **G1 回放/故障注入**：FTS 规则+验证器把注入故障后的子任务恢复成功率相对无恢复提升≥5–8 pp；误报造成的额外超时/进度损失<1 pp；对比 FLARE 式 retry/reset 基线不劣。
- **G2 仿真/全任务扩展**：故障注入试验诊断准确率≥90%（参照 FRAMES 的 94% 目标但不用其数字作保证），恢复后成功率提升≥8 pp，超时率不升；跨种子稳定。
- **G3 真机/官方任务**：在 5–10 个代表任务上成功率相对 B0/B1 提升≥5 pp 或步骤分提升≥5 分；p95 时延稳定（相对基线 jitter 不增）；动作离群显著下降；全 32 任务复测保持增益且无严重安全事件。
- **失败降级**：若 SMFE 视觉增益不成立，退回 Δq/Δg 规则 + I-12；若在线恢复头超时，退回确定性安全保持 + oracle-free 规则；若单模型合规限制学习头，退回同模型提示/规则，不用外挂模型。

---

## 9. 训练计划、资源与 8 周排期

- **数据与存储**：32 任务约 811 GB；预处理帧/特征缓存另计 ~0.5–1.5 TB；故障仿真/回放数据 1–3 TB（可滚动生成）。
- **算力估算**（粗）：基座 SFT/LoRA 8×A100/H100 约 3–5 天；SMFE 2×A100 约 1–2 天；恢复/验证头 2–4×A100 约 1–2 天；仿真 RL 8×A100 约 3–5 天；消融与复测按 2–3 周累计。推理 3–4B bf16 需 ≥8–10 GB 显存/实例，可 1 实例多端口并发；边缘/服务器 CPU 小头 <5 ms。**以实际集群/模型基线复核。**
- **排期（8 周）**：
  - W1：接口审计与本地 stub；补齐 `reset`/多端口隔离/超时测试；残差/基线统计与 Δg 方向确认；演示分段与任务子集；复现基座推理与 p95 基线。
  - W2：LC-SG 词表/分段/LLM 离线编译 + QA；基座整任务 vs 子任务提示 SFT 对照；阶段/验证头初版。
  - W3：FIRE 仿真故障注入与 SMFE 预训练；规则 FDIR + 恢复库；准备离线/回放评测。
  - W4：SMFE 真机弱标定；FTS 验证器/恢复头训练；CG-RRL 小规模；G0/G1 门控。
  - W5：代表任务真机/评测底座；G2 仿真；调参恢复预算与不确定度阈值；时延压测。
  - W6：DAS 截止调度与部分进度；CL-RI 多端口压测；注入网络抖动；G3 试点。
  - W7：全 32 任务扩展、消融与五类泛化分组；失败案例归因。
  - W8：合规封装/模型卡/复现实验；最终评测；决定是否上报/发布。

---

## 10. 风险登记（R24–R35）与缓解

| 风险 | 概率 | 影响 | 缓解/触发降级 |
|---|---|---|---|
| R24 SMFE 无传感器代理不可辨识（滞后≈接触） | 中 | 高 | 基线+多线索一致+不确定度门控；只做事件；降级 I-12 Δ 规则 |
| R25 Dex1 无形变/视觉力线索弱 | 中高 | 中 | 以 Δg/目标位移/遮挡为主；仿真与实测校验；不依赖形变 |
| R26 误报导致恢复过度、浪费预算 | 中 | 高 | 滞回、λ 调优、恢复预算上限、先观察再动作；记录误报成本 |
| R27 恢复动作分布外/二次破坏 | 中 | 高 | 有限恢复库、仿真注入筛选、有界动作、安全保持兜底 |
| R28 子任务分割/LLM 先验错误 | 中 | 中高 | 事件+视觉分段、人工抽检、数据统计对齐；不盲信 LLM；保守先验 |
| R29 oracle 脚本收益误当真实收益 | 中 | 高 | 强制三组对照（整任务/自推进/oracle）；以自推进报告主结果 |
| R30 Sim2real 故障注入不真实 | 中高 | 中高 | 真机安全小规模验证；域随机化；回放统计；保留真机微调 |
| R31 单模型合规被判违规 | 中 | 高 | 同一 checkpoint/策略类；LLM 离线；规则回退；赛前询问规则口径 |
| R32 远程时延抖动/动作离群被判低可信 | 中 | 中高 | 固定图/固定 T_a/无在线 LLM；共享后端；平滑与离群抑制；监控 p95 |
| R33 评测频率/时序未知导致时钟偏差 | 中 | 中 | 在线测调用间隔；T_a 4/8 消融；不依赖 30 Hz；保留安全余量 |
| R34 排行榜/规则口径变化 | 中 | 中 | 保存规则/榜单访问快照；以官方 README 为准；向组委会邮件确认 |
| R35 多端口状态串扰/吞吐不足 | 中 | 高 | 每端口隔离状态；并发压测；缓存绑定 port；reset 测试；横向扩容 |

---

## 11. 合规与单模型检查清单

- [ ] 严格使用官方 API：仅 4 RGB、关节/EE/夹爪/lower_body/language；不假定 F/T、力矩、电流、加速度、音频、额外触觉。
- [ ] 动作仅 `joint` 或 `ee` 位置目标 + gripper + pivot + `meta.token`；不发送 torque 指令，不依赖 1 kHz 低层环。
- [ ] **一个 policy 类/单 checkpoint 部署**：SMFE、阶段/验证头、恢复头、子任务适配器均在同一模型文件/加载路径；LLM 仅离线用于数据/词表/提示与筛选，不在评测期调用。
- [ ] 未修改官方观测/动作语义；`T_a`/metadata 固定配置，不动态改 `action_chunk_size`。
- [ ] 每端口独立状态；`reset()` 完整清空（历史、基线、缓冲、状态机、时间、缓存）；跨 episode/端口无泄漏。
- [ ] 动作在官方关节/EE 限位与速度/加速度/jerk 安全范围内；平滑无异常离群；异常时安全保持。
- [ ] 不读取/针对隐藏评分器或测试集标签；DAS 只用公开 180 s 与内部可观测进度；训练/调参只用公开演示/自有仿真/安全 pilot。
- [ ] 推理时延稳定：无在线 LLM、无动态分支搜索；记录 p50/p95/p99/抖动并做网络抖动压测；多端口并发隔离测试。
- [ ] 规则待确认项：单模型是否允许同 checkpoint 条件头/蒸馏头；是否允许离线使用 LLM 生成数据；是否允许外部数据；调用频率/超时/发送失败处理；赛前通过官方渠道确认并保存回复/规则快照。
- [ ] 可复现：数据版本、prompt/词表版本、仿真配置、随机种子、故障注入参数、评测脚本与结果表全部归档。

---

## 12. 来源与检索记录（全部检索日期 2026-12-19）

- [S1] UniBot 官方挑战赛页：https://unibot.unitree.com/challenges.html
- [S2] 官方提交仓库（README / README.zh / example）：https://github.com/unitreerobotics/unibot_submission ；https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md
- [S3] 官方 Feishu 规则（正文客户端渲染，不可读）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh ；中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
- [S4] 官方排行榜（本轮直连被 EdgeOne/前端拦截，当前状态未确认）：https://unibot.unitree.com/leaderboard.html
- [S5] UniBot-V1 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- [S6] G1_Dex1_HangCup 数据集卡（Dex1 5.5→0；LeRobot v3；4 相机 30 fps）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- [S7] Kinetic Blocks 数据集画像（33,276 episodes / 18.28M frames / 811 GB / Apache-2.0）：https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge
- [S8] 凤凰网报道（2026-07-10；32 任务、五类泛化、32k/169h）：https://tech.ifeng.com/c/8ueO0H1KMK7
- [S9] TabTabTab 参赛复盘（2026-12-18；31.6%/52.1、子任务提示、夹爪故障、agentic LLM 慢）：https://tabtabtab.ai/blog/unibot-challenge
- [S10] FLARE, CVPR 2026：https://openaccess.thecvf.com/content/CVPR2026/html/Zhao_FLARE_A_Failure-Aware_Framework_for_Autonomous_Correction_and_Recovery_in_CVPR_2026_paper.html
- [S11] VLA-Corrector, arXiv:2609.06508：https://arxiv.org/html/2609.06508
- [S12] FRAMES, arXiv:2609.22538v1：https://arxiv.org/html/2609.22538v1
- [S13] Forces for Free, Science Robotics（2025-06-25）：https://www.science.org/doi/10.1126/scirobotics.adq5046
- [S14] Robot Learning with Visual Predicted Force, arXiv:2610.04741：https://arxiv.org/html/2610.04741v1
- [S15] NoContactNoWorries, arXiv:2606.24450v2：https://arxiv.org/html/2606.24450v2
- [S16] IROS 2026 F/T–视觉扩散融合：https://ieeexplore.ieee.org/document/11776267
- [S17] Sensorless Force Estimation Based on Teleoperation Robot State Information, Journal of Field Robotics（2026-08-24）：https://onlinelibrary.wiley.com/doi/10.1002/rob.70330
- [S18] Force-Aware RL with Hybrid Sensorless Force Estimation, arXiv:2609.13779：https://arxiv.org/html/2609.13779v1
- [S19] RoboFAC, arXiv:2505.12224v5：https://arxiv.org/html/2505.12224v5
- [S20] FPC-VLA（2026）：https://www.sciencedirect.com/science/article/pii/S095741742600655X
- 上一轮状态文件内部记录（2026-12-18 榜单快照）与 I-12/I-13 设计文本（本文件覆盖前状态）。

**本轮结论（一句话）**：在不新增任何传感器且遵守官方位置动作接口的前提下，最值得押注的是 **I-14.1 无传感器多线索力觉代理 + I-14.2 单 checkpoint 内 FDIR 容错（换手/重抓/退避/安全保持/时间预算）**，并用 **I-14.3 LLM 离线共享子任务编译**放大其跨 32 任务泛化；在线保持恒定低时延、无 LLM、无 torque/1 kHz 假设。
<!-- ARTIFACT:END -->

