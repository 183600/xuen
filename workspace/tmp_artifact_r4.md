# UniBot-V1 创新点研究 · 第 4 轮（灵感：可靠性 / 时空推理）

> 轮次说明：状态文件上一轮为第 3 轮（能耗优化 / 碰撞检测 / 产学研合作，IP-U-01~15）。本轮在其上「换靶心 + 补观测 + 收口」，不推倒重来。第 3 轮回答「怎样拿更多分、怎样不撞坏」，本轮回答「拿到的分怎样不丢、丢了怎样知道、知道后怎样用最小代价补回来」。

## 0. 本轮核查更新（F22~F38，均检索于 2026-11-30）

| # | 事实 | 来源 |
|---|---|---|
| F22 | 官网排行榜经 webfetch 仍为「即将发布 / Coming Soon」；榜单列结构不变：排名 / 模型·用户 / 平均成功率 / 步骤分 / 详情。截至本轮仍无任何公开成绩，F12 的「无成绩」结论继续成立。「无成绩」意味着所有可靠性收益目前只能在孪生 + 自建留出集上估计，不能对标 | [leaderboard](https://unibot.unitree.com/leaderboard.html) |
| F23 | **OCC4M**：object-centric 4D memory，在共享世界坐标系维护持久轨迹，显式表示时间、运动、包含关系；7 个仿真条件 / 350 episodes 上记忆成功 96.6%、端到端 88.9%，原始历史 VLM 基线为 54.6% / 57.7%；视角迁移后记忆 100%、端到端 98%，基线跌到近零；固定相机 Franka 20 episodes 记忆 85%、完整两阶段任务 45% | [arXiv 2609.28798](https://arxiv.org/abs/2609.28798) |
| F24 | **Object Permanence Filter (OPF)**：粒子滤波 + 遮挡检测 + 遮挡物推断 + 遮挡前动力学外推 + 协方差指数膨胀；`trace(Q)` 超阈值可触发停止 / 安全模式 / 告警；硬件 cups game 在持续完全遮挡下 8/10 成功 | [arXiv 2403.08231](https://arxiv.org/abs/2403.08231) |
| F25 | **RoboStream**：STF-Tokens 做几何锚定 + Causal Spatio-Temporal Graph 记录动作触发的状态迁移；长程 RLBench 90.5%、真实积木 44.4%，SoFar / VoxPoser 均为 11.1%；作者把增益归因于「持久状态跟踪 + 因果记忆」而非更大模型 | [arXiv 2603.12939](https://arxiv.org/abs/2603.12939) |
| F26 | **SERF**：把环境与机器人本体表示为共享潜空间神经点，在线更新后作为 VLA 的时空特征图；在 BEHAVIOR-1K 上更快到达子目标、对场景配置漂移更稳、能从物体掉落中恢复。⚠️ 依赖先验地图、仿真特权实例标签与 base pose，不能直接照搬到本赛题无标定评测域 | [arXiv 2606.12956](https://arxiv.org/abs/2606.12956) |
| F27 | **ActFovea**：用运动学 + 本体 + 近期动作构造 action-conditioned foveated 区域，检查视觉运动与 observation freshness 是否和几何 / 本体 / 动作迁移一致；局部视觉遮挡下 π0 成功率 49.3%→90.3%，动作漂移 +7.0pp、视觉延迟 +9.8pp，冻结观测回放 100% 触发安全失败 | [arXiv 2607.29169](https://arxiv.org/abs/2607.29169) |
| F28 | **ManiGuard**：用 LTLf 自动机监控物理谓词，安全规格与任务成功独立；6 个接触密集任务族、200 个锁定任务、1000 个评测场景；6–21% 的成功 rollout 违反安全规格；安全微调把 safe task completion 从近零提到 7.5–29.8%，engaged-and-safe 从 16–40% 提到 51–72%，但差距仍大 | [arXiv 2608.17386](https://arxiv.org/abs/2608.17386) |
| F29 | **Specola**：把 STL 规格接到 9 个仿真器（LIBERO、RoboCasa、Isaac Lab、RoboDojo 等）做在线监控与定量鲁棒度评估；明确指出真机部署的下一步是处理不同时间戳、不同延迟与感知失败 | [arXiv 2610.35730](https://arxiv.org/abs/2610.35730) |
| F30 | **Physics-Grounded STL Monitoring from Image Observations**：多视角共享潜表示 + 逐谓词解码器，再用 conformal prediction 校准解码误差；18 条未见公式上符号正确率 98.9%，96.9% 任务可被无错误认证；在线监控在完成帧即给出满足证书。⚠️ 全部为仿真，标签依赖特权状态 | [arXiv 2611.19688](https://arxiv.org/abs/2611.19688) |
| F31 | **CARE**：收集失败 rollout，建模 stage-conditioned 失败后偏差分布，合成代表失败态与纠正演示；推理时用 3D 几何 monitor 在原子技能层触发 adjust / re-operate，同时保留任务进度；仿真 +14.5 分、真机 +15.9 分 | [arXiv 2609.24118](https://arxiv.org/abs/2609.24118) |
| F32 | **VLA-Corrector**：用可观测的视觉-本体-动作历史训练 Learned Verifier，联合估计操作进度与执行风险；异常时保留原指令、生成 stage-conditioned recovery prompt，让同一个冻结 VLA 产生纠正动作；无需特权坐标，接近特权规则 verifier | [arXiv 2609.06508](https://arxiv.org/abs/2609.06508) |
| F33 | **CUSUM / Lorden 最优性**：在误报平均运行长度 `ARL ≥ γ` 约束下，CUSUM 最小化最坏情况条件平均检测延迟；渐近下界 `CADD ≥ log γ / D(f1‖f0)`。意义：检测延迟与可分辨的 KL 散度成反比——不是所有「撤销信号」都同样容易被快速发现 | [Moustakides 2004](https://doi.org/10.1214/aos/1079120138)；[Baron 2025](https://arxiv.org/abs/2502.09185) |
| F34 | **时间一致动作执行**：RTC（NeurIPS 2025）在执行当前 chunk 时生成下一 chunk，冻结已承诺动作并对剩余部分 inpainting；REMAC（ICLR 2026）指出除 chunk 间不连续外，还有 **intra-chunk inconsistency**（执行 chunk 与当前感知错位），用 masked action chunking 学习纠正；SEAM 在 LIBERO-10 + π0.5 上把边界 jerk 降 28%、chunk 迁移不连续降 27%，成功率保持；FreeBar 用 CBF 式一致性约束，相对朴素异步执行平均 +10–15% 成功率 | [RTC](https://proceedings.neurips.cc/paper_files/paper/2025/file/300ccb2187dedd4edcc07f7e76d8e553-Paper-Conference.pdf)；[REMAC](https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf)；[SEAM](https://arxiv.org/abs/2607.04609)；[FreeBar](https://arxiv.org/abs/2610.14997) |
| F35 | **连续碰撞检测（CCD）**：离散采样在步长 × 速度大于安全裕度时会「穿过」薄障碍；conservative advancement 用当前最近距离与运动速度上界反复推进，可在有限次距离查询内证明整段运动无碰；机器人轨迹优化中已用于动态环境。查询次数约等于路径长度 / 安全裕度 | [Tang, Kim & Manocha](https://gamma-web.iacs.umd.edu/papers/documents/articles/2009/tang09.pdf)；[Merkt et al., IROS 2019](https://doi.org/10.1109/iros40897.2019.8967641) |
| F36 | **可靠性评估统计**：SureSim 用 prediction-powered inference 把少量真机与大量仿真配对，校正仿真偏差并给出有限样本置信区间，节省 20–25% 真机评测；AnyRank 用顺序检验做 anytime 策略排名。两者共同支持「可靠性收益必须用置信界而非点估计验收」 | [SureSim](https://arxiv.org/abs/2510.04354)；[AnyRank](https://arxiv.org/abs/2610.14603) |
| F37 | **VLA 运行时失效检测**：SAFECAST 用 contrast-set 扰动 + conformal 校准提升 shift 下失败检测；SentryVLA 用 conformalized quantile regression 估计动作偏差 + 隐状态 Mahalanobis 异常分，工作空间边缘试验把保护性停止从 20/20 降到 4/20，并在 16/20 提前主动停下；PFD 用低秩权重扰动估计认知不确定性，LIBERO-PRO AUROC 0.866 | [SAFECAST](https://arxiv.org/abs/2608.04246)；[SentryVLA](https://arxiv.org/abs/2604.16677)；[PFD](https://arxiv.org/abs/2606.20754) |
| F38 | **触觉 / 力觉对照**：TacVLA 在「机器人已抓起物体后，人把物体放回盒子」的扰动下能重定位、重抓、继续；同一场景微调 π0.5 无法恢复。该结果反向支持本赛题的核心约束：**没有触觉时，必须用时空信念 + 契约监控补足接触验证**，不能假设 VLA 自带恢复能力 | [TacVLA](https://arxiv.org/abs/2603.12665) |

**上一轮结论的存废**：F1~F21 继续有效。需要标注三处：

- **F3（human 撤销已完成得分点）仍是未经手册正文核实的关键假设**。本轮全部可靠性收益都以它为杠杆；若实际 human 变体只移动物体、不撤销分数，则 IP-U-17 的「得分保全」部分降级为「进度纠错」，收益预期下调，但 IP-U-16/18/19/20 仍成立。
- **F14（无力/力矩/触觉）继续有效**，且 F38 说明这不是小事：没有触觉的策略在接触验证上天然弱于 TacVLA，必须用几何 + 时序 + 视觉替代。
- **F15（T_a 握手后固定）继续有效**。IP-U-19 的所有时间一致性必须在固定 T_a 的 chunk 内完成，不能靠动态改 chunk 长度。

## 1. 两个灵感词 → 赛题内可优化对象（先翻译，再创新）

| 灵感词 | 规则侧事实 | 赛题内的真实含义 | 本轮落点 |
|---|---|---|---|
| 可靠性 | 无「可靠性分」（F1/F12）；榜单为平均成功率 + 步骤分；评测 episode 少；human 变体可撤销得分（F3） | (a) **得分保全**：已得子目标不被撤销，撤销后可恢复；(b) **尾部风险**：一次碰撞 / 掉落 / 级联失败会吃掉整段分；(c) **报告置信**：少样本下均值本身有噪声，内部选择应最大化 LCB；(d) **可重复性**：时延、抖动、遮挡下行为稳定 | IP-U-17（契约验证）、IP-U-20（认证与选择性恢复）、IP-U-19（时间一致） |
| 时空推理 | 只有 4×RGB + 本体（F14）；无力觉；语言全程不变（F14）；human 在场移动物体（F3）；得分点有天然时序 | (a) **目标持续性**：遮挡 / 被移动后仍知道物体在哪、是否还是同一个；(b) **时序契约**：每个得分点是带时间界的事件，不是单帧分类；(c) **连续几何**：碰撞发生在采样点之间；(d) **观测新鲜度**：异步推理时执行的是旧世界 | IP-U-16（时空信念）、IP-U-17（STL 契约）、IP-U-18（连续时间安全）、IP-U-19（时间一致） |
| 交叉：不可验证暴露 | 上述两条的乘积 | `U = Σ Δt·(1−v_t)`：监控无法确认「状态未变且观测未过期」的时间。可靠性 ≈ 最小化 U；时空推理 ≈ 提高 v_t 的观测手段 | 统一目标函数（§2.3） |

**诚实的边界**：可靠性不是计分项，不能直接「刷可靠性分」。它的全部价值必须经过三条传导路径兑现：(1) 减少被撤销 / 级联失败造成的**均值损失**；(2) 降低方差，使少样本榜单的**实现均值**更可能靠近真实均值（随机占优）；(3) 通过 LCB / 顺序检验让**提交决策**更少犯错。若评测 episode 数其实很大、human 干扰率 λ≈0，则 (1)(2) 大幅缩水，只剩 (3) 与工程稳定性，本轮的收益预期必须下调。

### 1.1 可靠性失败的五个通道与本轮对应模块

| 通道 | 典型表现 | 无力觉下的可观测替代 | 对应模块 |
|---|---|---|---|
| 目标陈旧 / 幻影 | 人把物体移走或遮住，策略仍朝旧位置抓 | 多视角一致性、track 年龄、遮挡物推断、熵 | IP-U-16 |
| 撤销未察觉 | 已完成子目标被撤销，策略继续做下一步 | STL 鲁棒度由正转负、CUSUM 变点 | IP-U-17 |
| 采样点之间碰撞 | 薄杯沿 / 桌角在两帧之间被腕部扫过 | swept-volume / CCD、连续距离上界 | IP-U-18 |
| chunk 边界 / 旧观测 | 异步推理导致接缝抖动、执行与当前感知错位 | 观测年龄、边界 jerk、committed prefix 一致性 | IP-U-19 |
| 失败未检出 / 恢复失控 | 抓空后继续推、恢复动作反复重试 | 隐状态 probe、动作不确定性、选择性风险 | IP-U-20 |

## 2. 严谨定义与五条定量推导

### 2.1 时空状态信念与持久性

定义任务相关状态

```text
s_t = { (p_i, R_i, v_i, c_i, κ_i) }_{i=1..K}  ∪  h_t  ∪  g_t
```

其中 `(p_i,R_i)` 是物体 6D 位姿，`v_i` 速度，`c_i ∈ {free, grasped, contained, occluded}` 是接触 / 包含状态，`κ_i` 是 track 身份，`h_t` 是人体占据，`g_t` 是夹爪开合与关节状态。信念 `b_t(s_t)` 由预测—关联—遮挡更新维护：

```text
predict : b_t^- = ∫ T(s_t | s_{t-1}, a_{t-1}) b_{t-1}(s_{t-1}) ds_{t-1}
associate: Hungarian / Mahalanobis gate on { (p_i,R_i) } with 4-view triangulation
occlusion: if no measurement, OPF-style occluder inference + dynamics extrapolation
update   : b_t ∝ L(z_t | s_t) b_t^-
```

**持久性分数**定义为轨迹在遮挡下仍保持身份与位姿可信的联合度量：

```text
persist_i(t) = P(κ_i(t)=κ_i(0) ∧ ‖p_i(t)−p̂_i(t)‖ ≤ ε_p | z_{1:t})
              · exp(−max(0, age_i(t)−τ_0)/τ_1)
```

**可用性门控**：当 `H_i(t) = H[b_t(p_i)] > H_max` 或 `age_i > τ_age` 时，该物体进入 `uncertain` 集合，VLA 不得把它当作精确抓取目标；只能执行「先重感知 / 先靠近观察 / 先用腕相机确认」的动作。这一步是 IP-U-16 与第 3 轮 SSM 的本质区别：SSM 输出位置，SPBG 输出**位置 + 可用性**。

### 2.2 任务时空契约（STL/LTLf）

对每个任务的每个得分点 `k`，写成一个有界时序公式 `φ_k`。采用 STL 的定量语义（`ρ>0` 满足，`ρ<0` 违反，绝对值是裕度）：

```text
ρ(x, p, t)        = p(x_t)                                  # 原子谓词
ρ(x, ¬φ, t)       = −ρ(x, φ, t)
ρ(x, φ1 ∧ φ2, t)  = min(ρ(x,φ1,t), ρ(x,φ2,t))
ρ(x, F_[a,b] φ, t)= max_{t'∈[t+a,t+b]} ρ(x, φ, t')
ρ(x, G_[a,b] φ, t)= min_{t'∈[t+a,t+b]} ρ(x, φ, t')
ρ(x, φ1 U φ2, t)  = max_{t'≥t} min( ρ(x,φ2,t'),
                                    min_{t≤t''<t'} ρ(x,φ1,t'') )
```

示例（插件充电类任务的一个可能切分，仅示意）：

```text
φ_1 = F_[0,120] ( near(gripper, charger) < 0.03 ∧ closed(gripper) )
φ_2 = F_[0,200] G_[0,30] ( inside(charger, socket) ∧ aligned(charger, socket) < 0.01 )
φ_3 = F_[0,300] G_[0,60] ( plugged(charger, socket) )
φ   = φ_1 ∧ φ_2 ∧ φ_3
```

对每个得分点维护状态机：

```text
earned_k(t) = 1  iff  ∃ t'≤t : ρ_k(t') ≥ 0
held_k(t)   = 1  iff  earned_k(t) ∧ ρ_k(t) ≥ 0
lost_k(t)   = 1  iff  held_k(t−1) ∧ ρ_k(t) < 0          # 撤销候选
```

只有当 `lost_k` 被 CUSUM 确认，才把该点重新标为 `unearned` 并触发恢复；单帧 `ρ_k<0` 不足以判撤销（防抖动 / 防遮挡造成的假阴性）。这就是「可靠性」与「进度分类」的区别：**分类只看当前帧，契约看「曾经成立、现在是否仍成立」**。

### 2.3 不可验证暴露 → 期望得分损失

定义监控的验证指示

```text
v_t = 1  iff  (观测年龄 ≤ τ_age) ∧ (任务相关 track 熵 ≤ H_max)
             ∧ (无未解释遮挡) ∧ (STL 鲁棒度置信区间宽度 ≤ w_max)
U  = Σ_{t=1}^{N} Δt · (1 − v_t)
```

设人引发状态变化的速率为 `λ_u`（次 / 不可验证秒），每次变化撤销某个已完成子目标的概率为 `p`，被撤销点的级联价值为 `S_k^{casc}`（包含依赖它的后续点）。则

```text
E[loss] ≈ Σ_k λ_u · p_k · S_k^{casc} · U_k        (λ_u U_k ≪ 1)
```

**与第 3 轮的关系**：第 3 轮把 `U_k` 近似为「第 k 点完成后到 episode 结束的全部时间」；本轮把它细化为「其中监控无法确认的部分」。若监控完美（`v_t≡1`），理论上 `U=0`、撤销可在发生当步被发现；若监控全盲，则退回第 3 轮公式。因此 IP-U-16/17 的价值可以直接写成 `ΔE[loss] = λ_u p S̄ (U_old − U_new)`。

**可测化**：`λ_u` 与 `p_k` 不能从规则直接读出，必须在孪生和自建留出集上估计；`U` 可以在线计算并写入 IP-U-08 日志。这把「可靠性」变成一个可回归的实验指标，而不是口号。

### 2.4 撤销检测的延迟—误报下界（CUSUM）

把「撤销候选」构造成残差序列 `x_t`（例如：物体相对预测位置的三维位移、夹爪闭合状态翻转、STL 鲁棒度由正转负的幅度、人手分割与目标槽位的交叠变化）。设无撤销分布 `f0`、撤销后分布 `f1`，对数似然比增量 `ℓ_t = log(f1(x_t)/f0(x_t))`，CUSUM：

```text
S_t = max(0, S_{t−1} + ℓ_t),   alarm when S_t > h
```

Lorden 下界（`ARL ≥ γ` 约束下，任何检测器的渐近最坏情况延迟）：

```text
CADD ≥ log γ / D(f1 ‖ f0)        (γ → ∞)
```

CUSUM 在已知 `f0,f1` 时达到该下界（F33）。三条工程推论：

1. **别用单帧阈值**。单帧阈值等价于 `h=0` 的退化检测，误报高或延迟大；CUSUM 用累积证据把「弱但持续」的位移从噪声中拉出来。
2. **要设计高 KL 的信号**。把 3D 位移、夹爪状态、视觉人手交叠、STL 鲁棒度联合成一个残差，`D(f1‖f0)` 远大于任一单信号，检测延迟按 `1/D` 缩短。
3. **误报与延迟必须显式标价**。`h` 不是调参魔法，而是 `ARL` 与 `CADD` 的交换；本轮把 `h` 的选择写进 E21，并要求 `ARL ≥ 500 步` 下 `CADD ≤ 8 步`。

**恢复时窗**：设撤销发生在 `τ`，检测延迟 `d`，重做该点需 `r_k` 步，episode 上限 `N≈453`（F17）。可恢复条件 `τ+d+r_k ≤ N`。若把 `d` 近似为均值 `d̄` 的指数尾，则

```text
P(lose k) ≈ exp( −(N − τ − r_k) / d̄ )
```

⇒ 缩短检测延迟不是线性收益，而是**指数级买回尾部**；这正是「可靠性」在少样本榜单上比平均精度更值钱的原因。

### 2.5 连续时间安全：为什么逐帧检查不够

设 chunk 时域 `T_a=4`、控制 30Hz，则一个 chunk 覆盖 `Δt_chunk = 4/30 = 133 ms`。设腕部 / 末端最大笛卡尔速度 `v_max ≈ 1.5 m/s`（G1 桌面操作量级），安全裕度 `m = 5 mm`。离散采样要保证不穿透，必须

```text
v_max · Δt_sample ≤ m   ⇒   Δt_sample ≤ 5mm / 1.5m/s ≈ 3.3 ms
⇒ 每 133 ms chunk 至少需要 133/3.3 ≈ 40 个采样点
```

第 3 轮的 `CollisionShield` 只检查 `τ=1..T_a`，即 **4 个点**，在最坏情况下欠采样 10 倍；薄杯沿、桌角、对侧腕部完全可能被「跳过」。本轮改用连续碰撞检测（CCD）：

```text
for each pair (link i, obstacle j):
    certify [0,T_a] via conservative advancement:
        d_min ← lower bound of distance over interval
        μ     ← upper bound of relative approach speed
        advance by Δt ≤ d_min / μ
    if first contact τ_ij < T_a and pair ∉ whitelist:
        truncate / project chunk at τ_ij − margin
```

**不确定性管**：真机与 URDF 有误差、视觉位姿有方差，因此把每个碰撞体按

```text
ε_ij = z_{1−α} · sqrt(σ_track,i² + σ_calib,j²) + ε_urdf
```

膨胀。`z_{1−α}` 与 `ε_urdf` 用 conformal / 留出集校准，不拍脑袋。这样 `h(q(t)) ≥ 0` 才是对**真实机器人**的概率性保证，而不是对 URDF 的保证。

### 2.6 可靠性 → 排行榜下置信界（为什么方差也是分数）

设单 episode 得分 `S ∈ [0, S_max]`，`M` 个 episode 的样本均值 `μ̂`、样本方差 `σ̂²`。经验 Bernstein 置信下界（以概率 ≥1−δ）：

```text
LCB = μ̂ − sqrt( 2 σ̂² ln(3/δ) / M ) − 3 S_max ln(3/δ) / M
```

若一个可靠性干预把 `σ̂` 从 `σ` 降到 `σ' = rσ`，在相同置信宽度下所需样本数约降为 `r²M`。例如 `r=0.7`（方差降 51%）≈ 用一半评测预算达到同样置信度。**诚实说明**：榜单最终看均值，不看 LCB；但 (a) 少样本下均值本身是随机变量，低方差策略有更高概率实现高均值；(b) 我们自己的模型选择 / 提交决策应使用 LCB；(c) 降低尾部失败会直接抬高均值。因此 LCB 是**决策指标**，不是宣称榜单公式。

## 3. 创新点清单 v4（继承 IP-U-01~15；新增 IP-U-16~20；功能并入 2 项、重定位 3 项）

**优先级**：P0 = 本轮必须做；P1 = 验证后做；P2 = 储备 / 低优先。编号保留，避免跨轮失忆；被并入的编号作为接口名继续存在。

| 编号 | 名称 | 优先级 | v4 变化 |
|---|---|---|---|
| IP-U-01 | MVP 步分套利与任务分层 | P0 | 增加可靠性基线：均值 + 方差 + CVaR + LCB；MVP 同时是 IP-U-17 的规则基线 |
| IP-U-02 | 桌面语义槽位地图 SSM | P1 | 静态槽位成为 IP-U-16 的观测前端；新增 `contact / human / occluder` 槽位 |
| IP-U-03 | 失败挖掘 + 语言改写数据引擎 | P0 | 新增三类样本：遮挡、撤销、延迟；为 IP-U-20 产生恢复训练数据 |
| IP-U-04 | SSM 驱动干扰检测与 chunk 中断 | **P1↑** | 阈值式 ρ 升级为 CUSUM 变点检测；输出告警 + 延迟上界，喂 IP-U-17/20 |
| IP-U-05 | 接口 / 延迟 / 信用分工程 | P1 | **功能并入 IP-U-19**；保留为「延迟日志 + §6 合规」接口 |
| IP-U-06 | VLA + 位姿伺服抓取兜底 | P2 | 降为 IP-U-20 恢复层级的一级（cuRobo 关节轨迹），不再单独扩张 |
| IP-U-07 | 步分自评估器 | P2 | **重定位**：进度头只作为 STL 谓词的似然 / 先验，主判据交给 IP-U-17 |
| IP-U-08 | 排行榜贝叶斯估计与预算分配 | P0 | 增加 LCB / 顺序检验 / 方差缩减字段；IP-U-20 的阈值也在此校准 |
| IP-U-09 | 可回放数字孪生与多保真阶梯 | P1 | **升级为可靠性试验台**：故障注入 + 蒙特卡洛 + conformal 校准 |
| IP-U-10 | sim-to-real 排序风险控制与提交策略 | P1 | 验收仪器不变；新增「可靠性结论是否在真机留出集上复现」门 |
| IP-U-11 | 任务级 sim-to-real gap 预测器 | P2 | 新增特征：遮挡率、撤销率、延迟敏感度、接触密度 |
| IP-U-12 | 暴露时间最小化 + 步效塑形 | P1 | 重新解释为「恢复松弛」：省下的步数 = 检测 + 重做的预算 |
| IP-U-13 | 意图感知碰撞护栏 | P1 | **并入 IP-U-18**：语义白名单保留，几何引擎升级为连续时间 |
| IP-U-14 | 产学研生态杠杆 | P0（门） | 不变；新增用途：用对比扰动数据训练 IP-U-20 的失败检测 |
| IP-U-15 | 孪生内预演 | P2 | **收缩**：从「价值重排」收缩为「可靠性反事实 + 候选可行性过滤」 |
| **IP-U-16** | **★ 时空持久信念图（SPBG）** | **P1** | 新增（时空推理） |
| **IP-U-17** | **★ 任务时空契约运行时验证与得分保全** | **P0** | 新增（可靠性 × 时空推理） |
| **IP-U-18** | **★ 连续时空安全管（CCD + 不确定性管）** | **P1** | 新增（时空推理 → 可靠性） |
| **IP-U-19** | **★ 时间一致动作合成与延迟补偿** | **P1** | 新增（时空推理 → 可靠性） |
| **IP-U-20** | **★ 可靠性认证与选择性执行** | **P1** | 新增（可靠性 → 运行时决策） |

### IP-U-16 ★ 时空持久信念图 SPBG（新增，P1）

- **动机**：F14 无力觉 + F3 人移动物体 + 4 路 RGB 的遮挡；第 3 轮 SSM 是静态的，无法回答「物体被移走后现在在哪」「这还是同一个物体吗」「它是否被放进容器」。F23/F24/F25 证明：显式持久轨迹与遮挡推理比原始历史或纯端到端 VLA 更可靠。
- **核心表示**：世界坐标系下的 object-centric 4D 图。节点 = 物体 / 手 / 容器 / 机器人连杆；边 = 相对位姿、包含、接触、遮挡；每个节点带 `(μ,Σ,age,visibility,identity)`。**机器人本体也用 FK 进入同一张图**（F26 的 SERF 思路），这样「手遮挡物体」和「人遮挡物体」可以用同一套几何推理处理。
- **更新**：预测（常速度 + 学习动力学 + 人体运动预测）→ 4 视角三角化检测 → Mahalanobis / Hungarian 关联 → 遮挡时 OPF 式遮挡物推断与协方差膨胀（F24）→ 包含关系推断（物体消失于容器附近）→ 事件日志（运动开始 / 结束、抓取、放置、被移动）。
- **与现有方案差异**：OCC4M 用 VLM 查询记忆并交给 history-free executor（F23），但没有把不确定性回灌到低层控制；OPF 只做跟踪（F24），不接任务契约；SERF 依赖特权标签（F26）。本方案把**信念熵与轨迹年龄**作为一级控制信号：熵高时禁止精确抓取，先重感知。
- **技术可行性**：中高。数据集域可直接用 F16 的已校正双目；评测域无标定字段，需在线自标定或单目 + 腕部优先。1–5Hz 异步更新即可，控制回路仍用本体。
- **落地步骤**：①在官方 episodes 上跑通 4 视角三角化 + 2D 跟踪 + 世界系融合；②加入遮挡更新与身份保持，测 ID switch；③把 `H_i / age_i / persist_i` 暴露给 IP-U-17 与 IP-U-20；④在孪生中注入人手遮挡 / 物体位移做 E20。
- **风险**：R-U-25（遮挡下过自信 / 分割失败）、R-U-26（评测域标定缺失）、透明 / 细长物体。

### IP-U-17 ★ 任务时空契约运行时验证与得分保全（新增，P0）

- **动机**：`observation.language` 全程不变（F14），策略没有外部「下一步」信号；human 变体撤销已完成点（F3）。F28 证明「任务成功 ≠ 安全」，F29/F30 证明 STL 可以在线监控并给出定量裕度，F31/F32 证明 stage-aware monitor 能触发恢复。本方案把这三条合成：**监控的不是安全，而是「得分点是否仍然成立」**。
- **契约来源**：32 个任务的 `info.json` 已有 score_steps 文本（第 3 轮 F11/F16 使用过）。用 LLM 起草 STL/LTLf，再用规则模板 + 人工抽检固化：每个得分点必须映射到可观测谓词（物体位姿、夹爪开合、包含 / 接触、人体距离、时间界）。无法映射的谓词降级为学习谓词（IP-U-07 进度头输出概率，再转成鲁棒度）。
- **运行时**：每个控制步（或每 2–4 步）计算 `ρ_k(t)` 与置信区间；状态机 `earned/held/lost`；CUSUM 确认 `lost`；若确认，输出 `(k, t_lost, d, 级联风险)` 给 IP-U-20。**单帧不判撤销**，避免遮挡 / 抖动误报。
- **与现有方案差异**：ManiGuard 监控安全规格，不监控得分（F28）；Specola 是离线评测工具（F29）；F30 做 STL 从图像监控但没有得分保全状态机；IP-U-07 只做进度分类。本方案第一次把「得分点」写成**可在线验证、可撤销、可恢复**的时序契约。
- **技术可行性**：高（规则谓词 + 轻量监控），但**契约撰写是主要成本**。先用 5 个抓放任务做 MVP，再覆盖 32 个。
- **落地步骤**：①抽取 32 任务 score_steps，人工 / LLM 写成 STL 草案；②用官方成功轨迹验证 `ρ≥0`（不得对成功轨迹误报）；③用孪生注入撤销，测检测延迟 / 误报；④接入 IP-U-20 的恢复路由。
- **风险**：R-U-24（契约错 / 谓词不可观测）、R-U-30（恢复自身伤任务）、R-U-31（孪生到真机迁移）。

### IP-U-18 ★ 连续时空安全管（新增，P1；吸收 IP-U-13）

- **动机**：第 3 轮 `CollisionShield` 在 `τ=1..T_a` 四个点查胶囊距离；由 §2.5，最坏情况欠采样 10 倍。无力觉意味着撞上不会「喊疼」；撞坏 35kg 机器人是物理 DNF。F35 提供成熟的 CCD / conservative advancement 工具。
- **方法**：对 chunk 诱导的连续关节轨迹做分段插值（关节空间线性 / 最小 jerk），对每对 `(robot link, environment / human / self)` 做 swept-volume CCD；用 `d_min/μ` 推进直到覆盖 `[0,T_a]` 或找到首次接触。白名单来自 IP-U-17 的当前子目标接触物体（继承 IP-U-13 的意图感知）。发现非白名单接触时，在 `τ_contact − margin` 处截断、投影或请求重规划。
- **不确定性管**：每个碰撞体按 `ε_ij` 膨胀（§2.5），`ε` 由 SPBG 位姿方差 + URDF / 标定误差 + conformal 分位数组成；人体用预测占据（当前位置 + 速度锥），距离阈值 `0.15m` 沿用第 3 轮。
- **与现有方案差异**：cuRobo / CBF 做运动学安全但不接 VLA 任务语义；第 3 轮接语义但只做离散采样。本方案 = **语义白名单 × 连续时间几何 × 不确定性管**，仍是 policy 内部 action filter，接口合规（固定形状 chunk，F15）。
- **技术可行性**：高。胶囊 / SSV + BVH，40 次距离查询量级，单 chunk <5ms 可期；先只查上身 + 台沿，再扩到全身与人体。
- **落地步骤**：①FK + 胶囊 + CCD 原型；②白名单接口；③人体预测占据；④E22 对比离散 vs 连续；⑤与 IP-U-06 共享运动学。
- **风险**：R-U-27（URDF 误差 / 过膨胀 / 接触任务误报）、R-U-25（人体分割失败）。

### IP-U-19 ★ 时间一致动作合成与延迟补偿（新增，P1；吸收 IP-U-05）

- **动机**：T_a 固定（F15）+ 异步推理 + JPEG / resize（F20）⇒ 观测年龄不可忽略。F34 表明朴素异步执行会有 chunk 间不连续与 **intra-chunk inconsistency**：执行的动作 chunk 与当前感知错位。第 3 轮只测 p95 延迟，没有把「旧观测」变成动作层的修正。
- **方法**：①**承诺前缀**：新 chunk 必须以已执行 / 已承诺的动作为 via-point（B-spline 或 RTC 式 inpainting），保证 C¹ 连续；②**年龄补偿**：用 SPBG 把当前状态从观测时刻前推到执行时刻，条件到新 chunk；若 `age > τ_age` 或预测熵过高，则降速 / 重感知，而不是硬执行；③**一致性检查**：计算边界 jerk、执行 chunk 与新鲜感知的偏差、速度饱和次数；超阈值则拒绝该 chunk 或退回短视距重规划。
- **与现有方案差异**：IP-U-05 只做延迟测量与端口并发；RTC/REMAC/SEAM 不针对「语言固定 + 无力觉 + 人类干扰」的任务契约；本方案把**观测年龄与信念熵**作为解码条件，而不是只看推理耗时。
- **技术可行性**：高，纯推理期；不需要重训，可套在 π0 / RDT / 自研 backbone 上。
- **落地步骤**：①记录每步 `t_obs, t_infer, t_exec` 与图像年龄；②实现 via-point / B-spline 接缝；③注入 50–200ms 延迟与冻结观测，测成功率与 jerk；④与 IP-U-20 联动：过期严重时走重感知。
- **风险**：R-U-28（平滑牺牲反应性 / 混合偏离新预测）、R-U-05 的 §6 动作统计未知。

### IP-U-20 ★ 可靠性认证与选择性执行（新增，P1）

- **动机**：有了 SPBG 与契约监控，仍需一个**运行时决策器**回答：现在继续、重试、重感知、回退还是安全停？F37 证明 VLA 失败可以在运行时用 conformal / 隐状态 probe 检测；F31/F32 证明分层恢复有效；F36 证明可靠性必须用置信界验收。本方案把三者合成一个**选择性风险控制**层。
- **风险分数**：

```text
r_t = σ( w1·(1 − persist_target) + w2·H_target
       + w3·max(0, −min_k ρ_k) + w4·age_obs/τ_age
       + w5·disagreement(action candidates)
       + w6·probe_failure_score )
```

其中 `probe_failure_score` 来自隐状态线性 probe 或低秩扰动不确定性（F37），在留出集上校准。阈值 `τ_r` 由 conformal 选择，使 `P(failure | execute) ≤ α`（在交换性成立时）。若 `r_t > τ_r`，按代价从低到高选择恢复层级：

```text
L0 retry current primitive        （重发当前子目标指令）
L1 re-perceive                   （移动腕相机 / 等待新帧 / 清空遮挡）
L2 re-plan current subgoal       （cuRobo 或重新采样 chunk）
L3 backtrack to subgoal start    （只回退机器人构型，不重置物体）
L4 safe hold / safe stop         （人体过近、碰撞管无法certify、连续失败）
```

每级有预算（步数 / 次数），失败升级；同一子目标连续失败 N 次则放弃该点、转做其他点（若任务允许），避免「死磕一个点把时间耗光」。
- **与现有方案差异**：IP-U-04 只输出 ρ 并改 chunk 内容；IP-U-06 只做抓取兜底；本方案是**带校准的决策策略**，且恢复动作仍由同一个 VLA / 同一个 get_action 产生（合规）。
- **技术可行性**：中。需要校准集（孪生 + 自建真机日志）；conformal 在 human 对手下交换性可能被破坏，需用对比扰动 / 分组校准（F37 SAFECAST 的思路）。
- **落地步骤**：①在孪生中注入失败并标注，训练 / 校准 probe；②实现 L0–L4 路由与预算；③E24 测选择性风险、恢复成功、得分保全；④日志回灌 IP-U-08。
- **风险**：R-U-29（交换性破坏 / 阈值漂移）、R-U-30（恢复循环 / §6 惩罚）。

### 3.1 继承项的关键修订（只列变动）

- **IP-U-01**：MVP 不只报告成功率，还报告 `σ, CVaR_10%, LCB_95%`；同一 MVP 结构作为 IP-U-17 的规则基线（无学习监控）与 IP-U-20 的「无恢复」对照。
- **IP-U-02**：静态 SSM 继续存在，但只作为 SPBG 的观测前端；新增 `occluder` 与 `container` 槽位；`contact` 槽位改为概率，不再硬判。
- **IP-U-03**：失败挖掘新增「遮挡 / 撤销 / 延迟」三类受控扰动；`runs` 视频（F12）仍是最便宜的真实失败源。语言改写保留，但本轮不作为主杠杆。
- **IP-U-04**：检测条件改为「CUSUM on 联合残差」；原「槽位位移 > 阈值持续 W 帧」作为残差的一项。输出 `(alarm, t_change, delay_est, k)`，不再只输出 ρ。
- **IP-U-05**：保留延迟日志、N 端口并发、§6 合规；执行层的时间一致性交给 IP-U-19。
- **IP-U-06**：只作为 IP-U-20 的 L2 恢复执行器；不再单独承担「抓取兜底」的完整叙事。
- **IP-U-07**：进度头从「自评估器」降为「谓词似然 / 先验」；其输出 `p_t` 用于给 STL 谓词提供软证据，最终判定仍由 `ρ_k` 与 CUSUM 做。
- **IP-U-08**：日志 schema 增加 `U_t, ρ_k, CUSUM S_t, alarm, d_est, recovery_level, age_obs, boundary_jerk, LCB`；模型选择用 LCB + 顺序检验（F36）。
- **IP-U-09**：孪生新增故障注入 API（遮挡、位移、撤销、延迟、碰撞、人体接近）与蒙特卡洛 runner；所有可靠性结论必须给出置信区间。
- **IP-U-10**：验收门增加「孪生可靠性结论在真机留出集上方向一致」；不一致则冻结该模块。
- **IP-U-12**：步效塑形的收益重新表述为「为检测 + 重做争取松弛」；不改变训练方法，但把 `N−T_complete` 作为可靠性预算写进日志。
- **IP-U-13**：白名单与人体优先级保留；几何检查并入 IP-U-18。
- **IP-U-14**：生态杠杆不变；新增「对比集扰动」（视觉 / 语言 / 物体 / 布局）用于 IP-U-20 的失败检测训练与校准（F37 SAFECAST）。
- **IP-U-15**：不做事后价值重排；只做「候选可行性过滤」与「反事实可靠性估计」，为 IP-U-18/20 提供训练 / 校准数据。

## 4. 算法骨架（Policy_Step v4；★=本轮新增 / 改写）

```text
Algorithm: SPBG_Update（异步 1–5 Hz；IP-U-16/02）
Input : I_head_L/R, I_wrist_L/R, s_arm(7,7), lower(15), gripper, l_instr, B_{t-1}
Output: B_t, H_t (per-track entropy), persist_t, p_t (progress prior)
1.  D ← Depth(I_head_L/R)                         # 数据集域用 F16 已校正双目；评测域自标定 / 单目
2.  M ← OpenVocabSeg(I_head_L/R, I_wrist, l_instr_objects)
3.  Dets ← Triangulate(M, D)                      # 4 视角，输出 6D 候选
4.  B_t^- ← Predict(B_{t-1}, dynamics, human_motion)
5.  Match ← Hungarian(Mahalanobis(Dets, B_t^-))
6.  for unmatched track i:
7.      occluder ← InferOccluder(i, B_t^-)        # OPF 式（F24）
8.      B_t ← OcclusionUpdate(i, occluder)        # 外推 + Σ 膨胀
9.  for new detection:
10.     if near(container) ∧ disappeared: add containment edge
11. B_t ← Update(Match, Dets, containment, contact)
12. H_t, persist_t ← Entropy(B_t), Persistence(B_t)
13. p_t ← ProgressPrior(l_instr, B_t, hist)       # IP-U-07 降级为似然 / 先验
14. return B_t, H_t, persist_t, p_t

Algorithm: Contract_Monitor（每 1–2 步；IP-U-17）
Input : B_t, p_t, spec Φ = {φ_k}, CUSUM state S
Output: ρ_k(t), state_k ∈ {unearned, earned, held, lost}, alarm
1.  for k in 1..K:
2.      ρ_k ← STL_Robustness(φ_k, B_t, p_t)      # 定量语义（§2.2）
3.      if ρ_k ≥ 0 and state_k = unearned: state_k ← earned
4.      if state_k = earned and ρ_k ≥ 0: state_k ← held
5.      if state_k = held and ρ_k < −ε_ρ: mark lost_candidate
6.  x_t ← JointResidual(Δp_object, gripper_flip, hand_overlap, −Δρ)
7.  S ← max(0, S + log(f1(x_t)/f0(x_t)))          # CUSUM（F33）
8.  alarm ← (S > h) ∧ (lost_candidate exists) ∧ (M-of-N confirm)
9.  return ρ, state, alarm, t_change_est, cascade_risk

Algorithm: Policy_Step_v4（每个 get_action；T_a 握手时固定，F15）
Input : obs, B_t, H_t, persist_t, ρ_t, alarm, recovery_level
Output: 形状 (T_a, ...) 的动作 chunk（joint/ee 二选一，token 每步校验）
1.  s ← FK(lower[15], arms[7,7])                  # g1_29dof.xml（F19）
2.  age ← now − t_obs                            # 观测年龄（IP-U-19）
3.  if alarm ∨ H_target > H_max ∨ age > τ_age:
4.      chunk ← Recovery(B_t, ρ_t, level)          # ★ IP-U-20：L0–L4
5.  else:
6.      tokens ← SlotTokens(B_t, p_t, ρ_t)
7.      cand[1..n] ← VLA_Decode(obs, tokens, l_instr)   # 单次前向，多个解码头候选
8.      chunk ← TemporalConsistent_Decode(cand, committed_prefix, age, B_t)  # ★ IP-U-19
9.  chunk ← SafetyTube_CCD(chunk, s, whitelist(B_t, ρ_t)) # ★ IP-U-18
10. r_t ← ReliabilityScore(B_t, ρ_t, age, action_disagreement, probe)  # ★ IP-U-20
11. if r_t > τ_r: chunk ← Recovery(B_t, ρ_t, choose_level(r_t))
12. LogStep(U_t, ρ, S, alarm, age, jerk, latency, T_a, shield_events)
13. return chunk                                  # p95 受 §2.2 预算约束（IP-U-12）

Algorithm: ★TemporalConsistent_Decode（IP-U-19）
Input : cand[1..n], committed_prefix, age, B_t
Output: chunk
1.  s_now ← PredictState(B_t, age)               # 用 SPBG 前推到执行时刻
2.  for c in 1..n:
3.      c ← ConditionOnPrefix(c, committed_prefix)   # via-point / B-spline / RTC inpainting
4.      c ← ReanchorTo(c, s_now)                     # 修正 intra-chunk 感知错位
5.      jerk[c] ← BoundaryAndInteriorJerk(c)
6.  return argmin_c ( jerk[c] + λ·‖c − fresh_prediction‖ )  s.t. jerk ≤ J_max

Algorithm: ★SafetyTube_CCD（IP-U-18，<5ms）
Input : chunk(T_a × 29), s0, W(白名单), M_env, human_pred
Output: safe chunk / certify flag
1.  q(·) ← Interpolate(s0, chunk)                # 连续关节轨迹
2.  for pair in SelfPairs ∪ M_env ∪ HumanPairs:
3.      ε ← z_{1−α}·sqrt(σ_track² + σ_calib²) + ε_urdf
4.      τ_hit ← ConservativeAdvance(q, pair, ε)  # F35：d_min/μ 推进
5.      if τ_hit < T_a ∧ pair ∉ W:
6.          chunk ← TruncateOrProject(chunk, τ_hit − margin)
7.      if human_dist(q(t), human_pred(t)) < 0.15:
8.          chunk ← Brake(chunk, v_max=0.05 m/s)
9.  return chunk, certify

Algorithm: ★ReliabilityScore / Recovery（IP-U-20）
Input : B_t, ρ_t, age, action_disagreement, probe_score, budget
Output: r_t, recovery_level, chunk
1.  r_t ← σ(w·[1−persist, H, max(0,−min ρ), age/τ_age,
                disagreement, probe])
2.  if r_t ≤ τ_r: return r_t, none
3.  for L in [retry, re-perceive, re-plan, backtrack, safe-hold]:
4.      if budget[L] > 0 ∧ preconditions(L):
5.          budget[L] −= 1
6.          return r_t, L, ExecuteRecovery(L)
7.  return r_t, safe-hold, SafeHold(s)
```

**接口与合规性**：所有模块都在 `get_action` 内部完成；动作形状仍为 `(T_a, *spec)`（F15）；joint/ee 互斥、pivot / 夹爪共用键、token 每步校验均不变。孪生 / 监控 / 恢复不生成第二条「策略 API」，对外仍是同一个 policy。

## 5. 实验设计（E1~E18 继续有效；本轮新增 E19~E26）

| 实验 | 对应 | 方法 | 指标 | 通过判据 |
|---|---|---|---|---|
| E19 契约监控 | IP-U-17 | 32 任务 score_steps → STL 草案；官方成功轨迹验证；孪生注入撤销 | 成功轨迹误报率、撤销检测 recall / precision、检测延迟 | 成功轨迹误报 <2%；recall ≥0.9；precision ≥0.9；中位延迟 ≤5 步 |
| E20 时空信念 | IP-U-16 | 孪生 + 官方 episodes 注入遮挡 / 位移 / 人手；对比静态 SSM 与原始历史 | 跟踪成功率、ID switch、幻影目标率、位姿误差 | 跟踪 ≥0.85；ID switch <5%；幻影抓取 <2% |
| E21 CUSUM 标定 | IP-U-04/17 | 在撤销日志上扫 `h`，画 ARL–CADD 曲线；联合残差 vs 单信号 | ARL、CADD、误报 / episode | ARL ≥500 步时 CADD ≤8 步；联合残差优于单信号 ≥30% |
| E22 连续安全管 | IP-U-18 | 孪生回放演示 + 对抗扰动（薄障碍、末端外推、人体）；离散 vs CCD | 碰撞漏检率、误报率、certify 率、p95 耗时 | 漏检 0（对抗集）；误报 <2%；p95 <5ms/chunk |
| E23 时间一致执行 | IP-U-19 | 注入 0 / 50 / 100 / 200ms 延迟与冻结观测；对比朴素异步 / via-point / RTC 式 | 成功率、边界 jerk、接缝不连续、速度饱和 | 延迟下成功率 +≥10pp；jerk −≥50%；clean 不掉点 |
| E24 可靠性认证 | IP-U-20 | 孪生 + 留出真机日志；conformal 校准；选择性执行 | 覆盖率、选择性风险、恢复成功、得分保全 | 覆盖率 ≥1−α；选择性风险 ≤α；恢复成功 ≥60%；得分保全 +5pp |
| E25 统计验收 | IP-U-08/10 | 用 bootstrap / 顺序检验比较 base vs 各模块；方差缩减 vs 评测预算 | LCB 宽度、达到同宽度所需 episode 数、排名翻转率 | 同置信度节省 ≥20% episode；排名翻转率下降 |
| E26 闭环消融 | 全部 | 7 组：base / +SPBG / +契约 / +CUSUM / +CCD / +时间一致 / +认证恢复；在 32 任务 × 多扰动上跑 | 均值、方差、CVaR、human 变体得分、DNF、p95 | 至少一个组合在 human 变体 +≥10% 相对；方差 ↓；无 DNF 增加 |

**实验纪律**：①每个「可靠性」结论必须报告置信区间（F36），不能只报点估计；②所有孪生结论先在留出真机日志上验证方向，再进提交（IP-U-10）；③E19/E22/E23 的阈值必须在开发集上冻结，禁止在测试集上调参；④每加一个模块，必须报告它对**成功率**和**动作统计（§6）**的双面影响，避免「安全但做不完」。

## 6. 风险表 v4（R-U-01~23 见第 2/3 轮，继续有效；本轮新增 R-U-24~32）

| 编号 | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-U-24 | STL 契约错 / 谓词不可观测：把「抓住」写成「靠近」，或把「插入」写成「接触」 | 高 | 先 5 个任务 MVP；成功轨迹零误报门；LLM 起草 + 人工抽检；不可观测谓词降级为学习似然 |
| R-U-25 | 遮挡下信念过自信 / 人体分割失败 → 幻影目标或过度保守 | 高 | 熵 / 年龄门控；OPF 式协方差膨胀；多视角一致性；不确定时先重感知 |
| R-U-26 | 评测域无标定（F14 无 camera_params）→ SPBG 世界系漂移 | 中高 | 在线自标定 / 单目 + 腕部优先；所有几何阈值用相对量；conformal 膨胀 |
| R-U-27 | CCD 计算超预算 / URDF-真机误差 / 接触任务误报 | 中高 | 胶囊 + BVH + 早停；先只查上身 + 台沿；白名单；E22 误报 <2% 才启用 |
| R-U-28 | 时间一致平滑牺牲反应性；混合偏离新预测 | 中 | via-point 只固定接缝、不重写整段；年龄超阈值直接重感知；clean 成功率非劣门 |
| R-U-29 | conformal 交换性被 human 对手破坏 → 选择性风险保证失效 | 中高 | 对比集 / 分组校准（F37）；在线监测覆盖率；失效时退回保守阈值 |
| R-U-30 | 恢复动作反复重试 / backtrack 触发 §6 动作统计异常 | 中高 | 每级预算 + 升级；连续失败转做其他点；动作平滑；本地先建 §6 同构日志 |
| R-U-31 | 孪生可靠性结论不迁移真机（sim-to-real gap） | 高 | IP-U-10 方向一致性门；SureSim 式仿真 + 少量真机校正（F36）；只用相对排序不用绝对成功率 |
| R-U-32 | 过度保守：监控 / 安全 / 认证层层加码，任务做不完 | 高 | 每个模块设「clean 成功率非劣」门；LCB 同时看收益与代价；P0 只上 IP-U-17 轻量版 |

## 7. 开放问题（下轮验证钩子，按 ROI 排序）

1. **human 变体的精确语义**：是否真的撤销已完成得分点？撤销是永久还是可恢复？真人在场还是脚本？这是全轮收益的杠杆；若 λ≈0，IP-U-17 的「保全」降级为「纠错」。
2. **得分与 episode 终止规则**：分数是最终状态判定还是过程累计？episode 在全部得分点完成时立即结束，还是固定最大步数？超时 / 安全停是否算失败？这决定 §2.3/§2.4 的 N 与级联模型。
3. **控制周期与时延分布**：是否 30Hz？观测是否带时间戳？评测端是否保证固定延迟？没有时间戳，IP-U-19 的年龄补偿只能退化为「推理耗时 + 固定偏移」。
4. **评测域标定**：F14 无 camera_params；是否可通过首次观测自标定？4 路相机的相对外参是否固定？这决定 SPBG 能否在世界系工作。
5. **32 任务 score_steps 的机器可读性**：现有 info.json 的文本是否足以抽出「时间界 + 保持时长 + 接触谓词」？需要逐任务核对；这是 IP-U-17 的最大工程成本。
6. **「通才 / 单模型」评审口径**：policy 内部含 SPBG、STL 监控、恢复路由、SafetyTube 是否被接受？若严格，全部模块必须证明「不引入第二个策略模型」。
7. **§6 动作统计规律性**：恢复 / 回退 / 降速 / 保持型 chunk 是否被惩罚？量纲是什么？这是 R-U-30 的规则依据。
8. **评测 episode 数与任务抽样**：每任务几次？是否固定种子？这决定方差 / LCB 的实际价值与 IP-U-08 的预算分配。
9. **人体 / 物体可被移动的范围**：人能否拿走物体、放入容器、遮挡相机？这决定 SPBG 的遮挡模型与 IP-U-17 的撤销谓词。
10. **孪生保真度**：官方 g1_29dof.xml 是否含 Dex1 夹爪（第 3 轮开放问题 7）；接触参数能否从 30fps 演示辨识？这决定 E19–E24 的可信度。

## 8. 信息来源汇总（检索日期均为 2026-11-30；本轮新增以 ★ 标注）

- ★ 官网排行榜（仍 Coming Soon）：https://unibot.unitree.com/leaderboard.html
- ★ OCC4M（object-centric 4D memory）：https://arxiv.org/abs/2609.28798
- ★ Object Permanence Filter（OPF）：https://arxiv.org/abs/2403.08231
- ★ RoboStream（STF-Tokens + CSTG）：https://arxiv.org/abs/2603.12939
- ★ SERF（spatiotemporal environment + robot feature map）：https://arxiv.org/abs/2606.12956
- ★ ActFovea（spatiotemporal visual-action consistency safeguarding）：https://arxiv.org/abs/2607.29169
- ★ ManiGuard（LTLf runtime monitors）：https://arxiv.org/abs/2608.17386
- ★ Specola（STL evaluation）：https://arxiv.org/abs/2610.35730
- ★ Physics-Grounded STL Monitoring from Image Observations：https://arxiv.org/abs/2611.19688
- ★ CARE（stage-conditioned failure recovery）：https://arxiv.org/abs/2609.24118
- ★ VLA-Corrector（learned verifier + recovery prompt）：https://arxiv.org/abs/2609.06508
- ★ CUSUM / Lorden 最优性：https://doi.org/10.1214/aos/1079120138 ；https://arxiv.org/abs/2502.09185
- ★ RTC（NeurIPS 2025）：https://proceedings.neurips.cc/paper_files/paper/2025/file/300ccb2187dedd4edcc07f7e76d8e553-Paper-Conference.pdf
- ★ REMAC（ICLR 2026）：https://proceedings.iclr.cc/paper_files/paper/2026/file/c35834443b7881e782e52b3519fe27c7-Paper-Conference.pdf
- ★ SEAM：https://arxiv.org/abs/2607.04609 ；FreeBar：https://arxiv.org/abs/2610.14997
- ★ Conservative advancement / CCD：https://gamma-web.iacs.umd.edu/papers/documents/articles/2009/tang09.pdf ；https://doi.org/10.1109/iros40897.2019.8967641
- ★ SureSim：https://arxiv.org/abs/2510.04354 ；AnyRank：https://arxiv.org/abs/2610.14603
- ★ SAFECAST：https://arxiv.org/abs/2608.04246 ；SentryVLA：https://arxiv.org/abs/2604.16677 ；PFD：https://arxiv.org/abs/2606.20754
- ★ TacVLA（触觉对照 / human disturbance）：https://arxiv.org/abs/2603.12665
- 承前：UniBot 提交仓库 README / example_env.py、G1_Dex1_PlugCharger meta/info.json、unitree.com/g1、unitree_mujoco、openpi、droid_lerobot、cuRobo、MimicGen、Isaac-GR00T、OpenVLA-OFT、RDT-1B 见第 3 轮 §8；数据集合集 https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （仍 32 个）。

**本轮一句话押注**：押 **IP-U-16 × IP-U-17 × IP-U-20**——用 SPBG 把观测变成带不确定性的时序信念，用 STL 契约把每个得分点变成可在线验证 / 可撤销 / 可恢复的命题，再用校准过的选择性恢复在风险超阈值时做最小代价补救；IP-U-18/19 分别从连续几何与时间一致性保证「验证到的状态」能被安全、连续地执行。可靠性因此不再是赛后工程，而是**以「不可验证暴露」为货币的运行时得分保全系统**。
