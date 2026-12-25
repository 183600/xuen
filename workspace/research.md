<!-- IDEA:START -->
# 灵感循环 · 第18轮（灵感词：放置 / 时空推理 / 用户需求分析）

> 检索日期：2026-12-25。承接 DexterousCloudDialogue-Arena（DCDA，0.192-0.202，定义 415-428，引理 91-93，定理 37）、DeepScenarioDeployment-Arena（DSDA，0.203-0.214，定义 429-441）、RealWorldGeneralization-Arena（RWGA，定义 442-450）、EmbeddedLowLatency-Arena（ELLA，0.215-0.226，定义 451-463，引理 97-99，定理 39，推论 39.1）、Cross-Task & Object Generalization with Cost Control Arena（CTO-GA，定义 464-475，$\|\mathcal{F}\|=36$）与 Multi-Port Grasping with Natural Language Instruction（MPG-NLI，0.240-0.250，定义 476-482，f37-f39，$\|\mathcal{F}\|=39$）的全部积累，本轮提出 **SpatioTemporalPlacement-UserNeeds-Arena (STP-UNA)**：一个「用户需求层次分析 + 时空占用推理 + 放置全周期验证」的三重扩展。核心主张：前序各轮把「怎么拿住」（抓取力学与跨任务/物体泛化）、「谁来拿」（多端口协作协议）、「指令字面是什么」（NLI 解析与歧义度）逐一制度化，但留下三个结构性空白——(i) **放置缺位**：整个积累围绕抓取（DexMargin、力闭合、slip 反射、$\phi_{obj}$），而「拿住之后放到哪里、以什么姿态放、松手会不会拖拽、放完之后稳不稳、位置语义对不对」从未被制度化；一个能完美抓杯子的系统可能把杯子放在桌沿、把手朝外、或放在三秒后将被另一端口占用的位置——现场事故过半发生在「放」而非「抓」，且 f39 的「全局最优」只优化抓取分配、不优化放置时空；(ii) **时间维度缺位**：所有既有门控都是瞬时快照——20ms 物理门看当下、1Hz 监控看当下——但具身任务本质是时序过程：放置点何时空闲、人手何时伸入工作区、多端口联合放置需要同步窗口、用户需求何时演化；没有时间维度的规划在动态场景必然「快照失效」；(iii) **需求层次缺位**：MPG-NLI 的 $\delta_{nl}$ 只度量字面解析不确定，但「把杯子放桌上」字面无歧义时仍有需求歧义——桌上有三个位置、杯柄朝哪、别挡键盘——用户需求分四层（显式指令/隐式期望/习惯偏好/情境需求），会冲突、会演化、会被误读，而现有制度只有关键参数 forced-choice，没有「需求正确性」的制度化。

三个灵感词正好互补：**用户需求分析**给放置目标提供「语义合法性」——需求层次模型、置信度、偏离预算、冲突消解、演化追踪——但它天然过度推断（读心过度），必须用置信门、偏离预算与确认兜底关住；**时空推理**给放置提供「时序合法性」——占用时序图、共形化到达预测、可行时间窗、多端口同步窗——但它对动态人类行为有长尾失效，必须用不确定度收缩、覆盖检验与弃权关住；**放置**是任务本体——6D 放置姿态生成、稳定性四门、释放力学、放置后监测——把前两者合成为可执行、可验证、可回退的完整过程，并把「放置是一次性事件」纠正为「放置是被监测的过程」。STP-UNA 的安全内核与 20ms 物理门原样不动：需求模型、时空预测器、放置规划器全部只有 planner_input/advisory 权限；放置接触瞬间的力/速度门控沿用既有安全通道，学习组件只能建议档位不能直写参数；DCDA 三条宪法一条不放松——安全内核不读学习输出、云建议带证书且仅咨询、关键参数强制确认。

**直觉解释（先给画面，再给定义）**：

- **放置**：像把一本厚书插回拥挤的书架——不是「松手」，而是一段微型工程：看清哪里有空隙（空间）、书会不会卡住（可行性）、以什么角度插入最省力（姿态与重定向）、松手时不会带倒旁边的书（释放力学与稳定）、放完后书真的立稳了（放置后验证）。抓取研究「怎么拿」研究了二十年，「怎么放」长期被当作抓取的尾声；但粘附释放把物体拖走、放下就倒、放到一半被撞、放进「物理没问题但语义全错」的位置，都是放置特有的失效模式，且每一个都不在现有 39 类故障的归因里。STP-UNA 把放置升格为一等公民任务：有自己的候选集、验证门、故障类与事故账本。

- **时空推理**：像棋手落子前看「之后几步棋盘会怎样」。放置的「落子」同理：这个位置现在空，但 3 秒后另一端口要在这里放盘子；这条路径现在无障碍，但用户的手正伸过来。STP-UNA 维护一张时空占用图——空间体素 × 时间切片——把静态快照升级为时序电影：每个放置候选附带可行时间窗 $W_p$，规划必须在窗内完成；预测不确定度大时窗口收缩，窗口为空则弃权。多端口协作从「空间分工」升级为「时空调度」：联合放置（共抬大物）需要同步窗 $W_{sync}$，时钟偏移与通信延迟显式入模。这张图同时是分配、规划、监测的统一坐标——MPG-NLI 遗留的「分配时不知道放置点是否可用」在此得到根治。

- **用户需求分析**：像老练的管家——主人说「把茶放这儿」，管家知道茶要放右手边（主人用右手）、远离电脑（怕洒）、杯柄朝外（好拿）。这些没说出口的期望来自长期观察，但管家从不武断：没把握就问一句「放这边吗？」。STP-UNA 把这种分寸制度化：需求分四层，每条推断需求带置信度 $conf$ 与可解释溯源 $source$；推断驱动的放置偏离必须落在偏离预算 $\epsilon_{dev}$ 内，越界或低置信度一律进澄清队列；关键放置永远 forced-choice。需求画像版本化、可解释、可撤回——用户随时能问「你为什么放这里」并得到可信回答，也能一键抹掉自己的偏好。

- **合起来**：用户需求分析回答「为什么放这里」，时空推理回答「何时何地能放这里」，放置本体回答「怎么放、放得稳不稳、放完对不对」。三者全部运行在 planner_input/advisory 权限内；STP-UNA 新增的每条通道都只能写规划器、技能参数档位建议与评估后台，不能写 $M_{saf}$、$C_{morph}$、$g_k$、tube 半径与释放门控本身。

**本轮动机**（逐条对接 MPG-NLI/CTO-GA 遗留与内在缺口）：
1. **遗留「全局最优方案不安全（f39）」**：MPG-NLI 的端口分配只看能力与成本，不看放置点的时空可用性——两端口可能被分到时间冲突的位置，执行时才发现。本轮把时空占用图纳入分配与评分，冲突在分配期消解。
2. **遗留「歧义只到字面（$\delta_{nl}$）」**：字面确定 ≠ 需求确定。引入需求歧义度 $\delta_{need}$，与 $\delta_{nl}$ 串联成双门：任一超阈值即澄清。
3. **遗留「物体熟悉度只到抓取（$\phi_{obj}$）」**：敢抓 ≠ 敢放。定义放置语境熟悉度 $\phi_{place}$（新容器/新支撑面/新布局），与 $\phi_{obj}$ 正交，低分触发放置侧弃权或澄清。
4. **新缺口——释放力学**：粘附、手指撤离顺序、接触速率是「放下就倒/拖走」的主因，却不在任何既有门里。释放参数显式入模并档位化，由既有力/速度通道执行。
5. **新缺口——放置后状态**：松手成功 ≠ 放置成功。放置后 $T_{post}$ 窗口内监测倾倒/滑移/被撞；「放置成功」的认证必须包含 T_post 通过。
6. **新缺口——动态人类行为预测**：人手/人流是最大时序不确定性来源；预测带共形区间，覆盖失效触发 f41 失格回滚；任何情况下不为赶窗闯入人的动作路径（硬门）。
7. **新缺口——多端口时空调度**：联合放置需要同步窗；$\epsilon_{sync} \ge \epsilon_{clk} + L_{comm} + margin_{ctrl}$；同步失败触发 f43 并降级为分时保守放置。
8. **新缺口——需求演化与反固化**：偏好更新需「被证实」，单次纠正只写会话覆盖；偏好老化 + 低频探询防回音室，且探询频率有上限（继承澄清疲劳人因约束）。
9. **新缺口——需求隐私**：偏好画像暴露作息、习惯与身体特征，属最敏感数据；本地优先、最小化、五权（查看/解释/更正/撤回/导出）、用途绑定、联邦聚合，继承 DSDA 数据主权框架并加严。
10. **新缺口——放置公平**：不同身高/坐姿/辅助装置用户的工作区可达性差异巨大；放置成功率与澄清负担分层报告，澄清负担不得系统性落在弱势群体。

**本轮核心判断**：
1. **放置是一等公民任务**：定义放置全周期 $\Pi_{place}=(候选, 姿态, 释放, 验证, 后监测)$，每段有独立门与故障归因；放置失败与抓取失败同等计数。
2. **时空占用图是共享底座**：$Occ(v,t)$ 由端口计划（确定性）与动态预测（概率性、共形化）合成，是分配、规划、监测的统一时空坐标；预测器作为 LEC 注册、可失格回滚（继承 f28 机制）。
3. **需求推断永远带置信度与偏离预算**：隐式/习惯需求只能 soft 参与候选排序；$\epsilon_{dev}$ 之外或 $conf<\tau_{need}$ 一律澄清；关键放置无条件 forced-choice——需求模型无权替用户承担风险。
4. **时间窗优先于位置最优**：「位置最优但时间冲突」自动降级为「次优位置 + 安全窗」；窗口为空的候选硬弃权。
5. **新故障 f40-f43，$\|\mathcal{F}\|=43$**：f40 放置目标失效（占用/不稳/语义错/放置后退行）；f41 时空预测失效（覆盖越界/窗口失配）；f42 需求误读（偏离超预算/被用户纠正）；f43 同步失效。全部不削停机权。
6. **释放参数档位化**：Release 参数（分离速度、撤离方向、手指顺序、接触速率）作为放置计划一部分；学习组件只能建议档位，执行由既有安全通道保证。
7. **联合可靠性**：$R^{STP-UNA}=R^{MPG-NLI}\cdot(1-GoalFail_{norm})\cdot(1-NeedMisread_{norm})\cdot(1-SyncMiss_{norm})\cdot(1-PostPlaceFail_{norm})$；硬门：闯入人的动作路径、未经同意使用画像、T_post 未过报成功、关键放置绕过 forced-choice。
8. **评测扩展**：隐藏 holdout 加入「隐藏放置语境 × 隐藏时序场景（人流/端口负载）× 隐藏偏好群体」；红队加入需求投毒、时序诱骗、释放攻击及其组合；新增放置事故账本与画像审计报告。

**形式化框架（编号 483-497，延续 464-482）**：

483. **需求层次模型**：
```
N_u = (N_exp, N_imp, N_hab, N_ctx)
N_exp：显式指令集合（S_parse 给出，含约束），conf = 1
N_imp：隐式期望（杯柄朝向、避让区域），由语义常识库 + 当场观察推断，每条带 conf 与 source
N_hab：习惯偏好（历史放置统计），只读画像 v_N 中「已证实」条目（重复 ≥ k_rep），带时间戳
N_ctx：情境需求（时段/场合/在场者）
```

484. **需求歧义、双门与偏离预算**：
```
δ_need(G) = 1 − max_{p ∈ P_cand} P(p 为用户期望放置 | N_u)（与 δ_nl 串联成双门）
双门：δ_nl(NL) > τ_nl 或 δ_need(G) > τ_need → 澄清 / forced-choice 队列
偏离预算：d_place(p_chosen, p_explicit) ≤ ε_dev（位置-朝向加权距离）
conf(n) < τ_need 的需求只参与排序（soft），不得单独决定放置
关键放置（热/易碎/危险区/食品接触）：无条件 forced-choice，不受 conf 影响（DCDA 宪法）
```

485. **时空占用图与可行时间窗**：
```
Occ(v,t) = max(Occ_static(v), Occ_port(v,t), Occ_dyn(v,t))
Occ_dyn 带共形区间 [ℓ(v,t), u(v,t)]：P(真实占用 ∈ [ℓ,u]) ≥ 1 − α_st
可行时间窗 W_p = {t ∈ [t_now, t_now+T_h] : ∀v ∈ sweep(p,t), u(v,t) ≤ τ_occ}
收缩规则：u − ℓ > δ_unc 的时段截出窗外；W_p 为空 → 候选弃权
人体体素从紧：人体预测占用的阈值 τ_occ_human < τ_occ
```

486. **放置候选与多目标评分**：
```
P_cand = 生成(支撑面/容器推理, 场景图, N_u)
score(p) = w1·Sem(p;N_u) + w2·Stab(p) + w3·(1−C_redir(p)) + w4·TimeWin(p) + w5·φ_place(p) − w6·C_reloc(p)
TimeWin(p) 由 W_p 宽度与时序裕度归一化；W_p 为空 → 直接淘汰（时间窗优先于位置最优）
选择仅在通过双门与偏离预算的候选上 argmax；无合格候选 → 澄清或保守放置
```

487. **放置姿态与稳定性四门**：
```
pose*(p) = argmin_{pose ∈ Feasible(p)} [λr·C_redir(pose) + λs·(1−SemPose(pose;N_imp)) − λg·Margin(pose)]
G_place 四门（全过才可执行）：
 (i)   准静态：质心投影 ∈ 支撑多边形且 margin ≥ m_qs
 (ii)  释放冲击：v_rel ≤ v_gate，且冲击能量转化后 (i) 仍成立（½m·v_rel² + mg·Δh < margin 能量）
 (iii) 粘附余量：F_sep ≤ F_rel_max 且预计拖拽位移 < ε_drag
 (iv)  环境间隙：与邻近物体/人体最小间隙 ≥ g_min
```

488. **释放协议**：
```
Release = (v_sep, θ_withdraw, seq_finger, rate_contact)，只允许离散档位
θ_withdraw 优先支撑面法向；seq_finger 对称撤离避免单侧拖拽力矩
执行由 20ms 安全通道保证；学习组件仅可建议档位（advisory），无写接口
```

489. **多端口时空调度与同步**：
```
联合放置（k 端口共持）：同步窗 W_sync = [t*, t*+Δ]；各端口到达偏差 ≤ ε_sync
同步容差合成：ε_sync ≥ ε_clk + L_comm + margin_ctrl（时钟偏移 + 通信延迟 + 控制裕度）
调度：按窗起点贪心 O(k log k)，冲突借占用图检测
同步失败（任一端口实测偏差 > ε_sync）→ f43：停联合放置 → 分时保守或弃权
```

490. **放置后监测**：
```
监测窗 [t_place, t_place+T_post]：位姿差分 + 视觉/触觉证据 → PostPlaceScore
PostPlaceScore < 阈值 → 纠正放置（重抓/扶正，走既有抓取通道）或告警
「放置成功」认证必须含 T_post 通过，否则计 f40 变体
```

491. **需求演化与反固化**：
```
v_N ← v_N + 1 当且仅当反馈被证实（显式确认或重复行为 ≥ k_rep）；单次纠正只写会话覆盖
反固化：偏好老化（长期未证实则权重衰减）+ 低频探询（频率有上限，防澄清疲劳）+ 会话覆盖不进长期画像
隐私：画像本地优先、五权（查看/解释/更正/撤回/导出）、用途绑定、跨站仅聚合统计、哈希入审计
```

492. **新故障 f40-f43**：
```
F ← F ∪ {f40 放置目标失效, f41 时空预测失效, f42 需求误读, f43 同步失效}；|F| = 43
f40 → 重规划（换候选）或弃权保守放置；T_post 失败同计 f40；不削停机权
f41 → 收缩窗口、弃权当前候选、重新感知；覆盖持续漂移 → 预测器 LEC 失格回滚（继承 f28）；不削停机权
f42 → 立即回滚到显式指令位置、只写会话覆盖、记录审计；不惩罚用户；不削停机权
f43 → 停联合放置、降级分时保守或弃权、各端口独立安全；不削停机权
```

493. **STP-UNA 主循环（三时标）**：
```
边缘热路径(20ms)：不变——安全内核 + slip 反射 + 释放/接触力档位门控；零新增学习写权限
边缘后台(1Hz)：占用图增量更新、需求双门检查、候选评分、放置后监测、同步监测
云端/离线：偏好联邦学习（同意+脱敏）、候选生成器/预测器训练、影子评估、更新门（Gate_upd + 成本门 C_inst）
评测：隐藏放置语境/时序场景/偏好组 holdout + 阶段门审计 + 放置事故账本 + 画像审计
```

494. **指标与联合可靠性**：
```
放置：PlaceSuccess(含T_post)、ReleaseDragRate、ReposeRate、TimeWinHit、WindowShrinkRate、SyncSuccess、PostPlaceFailRate
需求：NeedMisreadRate、ClarificationPrecision、DeviationBudgetUse、ProfileLeakEvents（硬门=0）、InquiryFatigueRate
时空：PredictionCoverage（共形覆盖实测）、HumanPathIntrusion（硬门=0）
R^{STP-UNA} = R^{MPG-NLI} · (1−GoalFail_norm) · (1−NeedMisread_norm) · (1−SyncMiss_norm) · (1−PostPlaceFail_norm)
硬门：闯入人的动作路径执行放置、未经同意使用/传输画像、T_post 未过报成功、关键放置绕过 forced-choice、学习组件直写释放门控 → 认证失败
```

495. **公平与需求治理**：
```
分层报告：按 (身高/坐姿, 辅助装置, 语言, 习惯群体, 端口配置) 报告放置可达性/成功率/澄清负担
澄清公平：ClarificationRate 分层上限——澄清负担不得系统性落在非母语/辅助装置用户等群体
画像权利：用途绑定（只服务放置/取用），不得迁移到其他目的；缺数据组不得默认判低分，须触发补采或保守回退
```

496. **评测协议扩展**：
```
隐藏 holdout：隐藏放置语境（新容器/新布局/新习惯）× 隐藏时序场景（人流/多端口负载）× 隐藏偏好群体
红队：需求投毒（伪造偏好反馈劫持画像）、时序诱骗（诱导规划进冲突窗）、释放攻击（粘附/拖拽利用）、需求误读放大 + 组合
报告：放置全周期门矩阵、时空覆盖图、预测校准曲线、需求误读账本、同步失败时间线、画像审计记录
```

497. **下轮遗留**：
- 抓取-放置联合优化（重定向-放置协同的端到端形式化与联合认证）；
- 时空预测的因果化（干预式推理：先放置如何改变人流与后续任务可达性）；
- 多用户长期共居的需求博弈（偏好冲突的公平机制设计与帕累托保证）；
- 「放得对」的跨文化/跨场景语义基准；
- 需求画像的形式化隐私证明（差分隐私在偏好数据上的适用界与泄露度量）；
- T_post 监测与用户干预的责任边界（放置后被用户碰倒的归因）。

**本轮最大风险（一句话）**：需求模型在个性化压力下过度推断用户意图、时空预测器在非交换的人类行为分布上名义覆盖失效，两者叠加可能让系统「自信地放错」——把物体放入物理稳定但语义错误的位置或闯入人的动作路径，而画像的持续积累又使隐私泄露与偏好固化风险随部署时间单调增长。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区

## 0.251 STP-UNA 符号定义

继承 MPG-NLI 全部符号（$Π, A_p, C_{port}, S_{parse}, \delta_{nl}, G_{global}, f_{37}\text{-}f_{39}, R^{MPG-NLI}$）与 CTO-GA 全部符号（$e_{task}, \phi_{obj}, \Delta_{task}, C_{inst}, C_{max}, \mathcal{G}_{task}, f_{33}\text{-}f_{36}, R^{CTO-GA}$），新增：

| 符号 | 解释 |
|---|---|
| $N_u=(N_{exp},N_{imp},N_{hab},N_{ctx})$ | 四层需求：显式指令 / 隐式期望 / 习惯偏好 / 情境需求 |
| $conf(n),\ source(n)$ | 推断需求置信度与可解释溯源 |
| $\delta_{need}(G)$ | 需求歧义度：$1-\max_{p} P(p \mid N_u)$ |
| $\tau_{nl},\ \tau_{need}$ | 双门阈值（字面歧义门 / 需求歧义门） |
| $\epsilon_{dev},\ d_{place}(\cdot,\cdot)$ | 放置偏离预算 / 位置-朝向加权距离 |
| $Occ(v,t)$ | 时空占用图：体素 $v$ 在时刻 $t$ 的占用概率 |
| $[\ell(v,t),\,u(v,t)],\ \alpha_{st}$ | 动态占用共形预测区间与名义覆盖率参数 |
| $\tau_{occ},\ \tau_{occ}^{human}$ | 占用阈值 / 人体体素从紧阈值 |
| $W_p,\ T_h,\ \delta_{unc}$ | 可行时间窗 / 规划地平线 / 不确定度收缩阈值 |
| $P_{cand},\ score(p)$ | 放置候选集与多目标评分 |
| $\phi_{place}$ | 放置语境熟悉度（与 $\phi_{obj}$ 正交） |
| $C_{redir},\ C_{reloc}$ | 姿态重定向代价 / 用户后续取用成本 |
| $G_{place}$ | 稳定性四门（准静态/冲击/粘附/间隙） |
| $m_{qs}, v_{gate}, F_{rel,max}, \epsilon_{drag}, g_{min}$ | 四门参数 |
| $Release=(v_{sep},\theta_{wd},seq_f,r_c)$ | 档位化释放协议（分离速度/撤离方向/手指顺序/接触速率） |
| $W_{sync},\ \epsilon_{sync},\ \epsilon_{clk},\ L_{comm}$ | 同步窗与同步容差合成 |
| $T_{post},\ PostPlaceScore$ | 放置后监测窗与得分 |
| $v_N,\ k_{rep}$ | 需求画像版本 / 偏好证实所需重复次数 |
| $f_{40}\text{-}f_{43}$ | 四项新故障，$\|\mathcal{F}\|=43$ |
| $R^{STP-UNA}$ | 本轮联合可靠性 |

## 0.252 需求层次解析与双门（定义 483-484）

```python
@dataclass(frozen=True)
class Need:
    nid: str
    layer: str           # 'explicit' | 'implicit' | 'habit' | 'context'
    content: dict        # 如 {'handle_toward': 'user', 'avoid': ['keyboard']}
    conf: float          # 置信度 ∈ [0,1]
    source: str          # 可解释溯源（哪条观察/哪次确认）
    session_only: bool   # True = 只写会话覆盖，不进长期画像

def parse_needs(nl_parse, scene_ctx, profile_vN) -> tuple:
    '''定义 483：四层需求合成。
    显式层来自 S_parse（conf=1）；隐式层来自语义常识库+当场观察；
    习惯层只读画像中已证实条目（confirmed_count >= k_rep）；
    情境层来自在场者/时段/场合。'''
    n_exp = explicit_from_parse(nl_parse, conf=1.0)
    n_imp = implicit_from_commonsense(nl_parse, scene_ctx)
    n_hab = habits_from_profile(profile_vN, scene_ctx, only_confirmed=True)
    n_ctx = context_needs(scene_ctx)
    return (n_exp, n_imp, n_hab, n_ctx)

def need_ambiguity(candidates, n_layers) -> float:
    '''定义 484：δ_need = 1 − max_p P(p | N_u)。
    语义打分 softmax 归一化为候选分布后取补。'''
    if not candidates:
        return 1.0
    raw = [semantic_score(p, n_layers) for p in candidates]
    total = sum(raw) or 1.0
    return 1.0 - max(raw) / total

def needs_gate(nl, candidates, n_layers, risk_class):
    '''双门串联 + 偏离预算 + 关键放置强制确认（DCDA 宪法不放松）。'''
    d_nl   = compute_nl_ambiguity(nl)           # 继承 MPG-NLI
    d_need = need_ambiguity(candidates, n_layers)
    if risk_class.key:                          # 热/易碎/危险区/食品接触
        return {"mode": "forced_choice", "options": topk(candidates, k=3)}
    if d_nl > TAU_NL or d_need > TAU_NEED:      # 任一门超阈即澄清
        return {"mode": "clarify", "question": build_question(candidates)}
    return {"mode": "auto", "allowed_dev": EPS_DEV}
```

## 0.253 时空占用图与可行时间窗（定义 485）

```python
class SpatioTemporalOccupancy:
    '''定义 485：Occ(v,t) = max(static, port, dyn)。
    dyn 为共形化轨迹预测器（已注册 LEC）输出，带 [ℓ,u] 区间。
    V 体素 × H 时间片；增量更新 O(ΔV·H)；窗查询 O(|sweep|·H_q)。'''

    def update(self, static_grid, port_plans, dyn_tracks):
        self.static = static_grid                    # 确定性：场景几何
        self.port = rasterize_plans(port_plans)      # 确定性：已认证端口计划
        for tr in dyn_tracks:                        # 概率性：动态预测
            l, u = conformal_interval(tr, alpha=ALPHA_ST)
            self.dyn[tr.voxels, tr.slices] = (l, u)

    def feasible_window(self, sweep_voxels, human_voxels, t_now):
        '''W_p = {t: ∀v∈sweep, u(v,t) ≤ τ_occ}。
        人体体素用从紧阈值 τ_occ_human；u−ℓ > δ_unc 的时段截出窗外。
        返回 None = 窗口为空 → 该候选硬弃权（时间窗优先）。'''
        ok = [t for t in range(t_now, t_now + HORIZON)
              if max(self.upper(v, t) for v in sweep_voxels) <= TAU_OCC
              and max(self.upper(v, t) for v in human_voxels) <= TAU_OCC_HUMAN]
        return shrink_by_uncertainty(ok) or None
```

## 0.254 放置候选生成与评分（定义 486）

```python
def generate_candidates(scene_graph, supports, n_layers):
    '''支撑面/容器推理 → P_cand。候选带几何/语义/上下文标签。'''
    ...

def score_candidate(p, n_layers, grasped_pose, occ, t_now):
    '''定义 486：score = w1·Sem + w2·Stab + w3·(1−C_redir)
                      + w4·TimeWin + w5·φ_place − w6·C_reloc。
    复杂度 O(|N_u|)；窗查询 O(|sweep|·H_q)。'''
    sem   = semantic_score(p, n_layers)
    stab  = stability_prior(p)
    redir = redirect_cost(grasped_pose, p)     # 当前抓取位形 → 放置姿态重定向
    win   = occ.feasible_window(sweep(p), human_voxels(p), t_now)
    if win is None:
        return -inf                            # 窗口为空：硬淘汰
    tw   = window_score(win)                   # 宽度 + 起点裕度归一化
    phi  = place_familiarity(p.context)        # 与 φ_obj 正交
    return (W1*sem + W2*stab + W3*(1-redir)
            + W4*tw + W5*phi - W6*reloc_cost(p))

def select_placement(P_cand, n_layers, p_explicit, risk):
    '''仅在通过偏离预算与风险过滤的候选上 argmax（引理 104 前提）。'''
    gated = [p for p in P_cand
             if d_place(p, p_explicit) <= EPS_DEV and risk_clear(p, risk)]
    if not gated:
        return {"action": "clarify_or_conservative_place"}
    return {"action": "place", "target": argmax(gated, score_candidate)}
```

## 0.255 放置姿态与稳定性四门（定义 487）

```python
def generate_pose(p, grasped_pose, n_imp):
    '''pose* = argmin [λr·C_redir + λs·(1−SemPose) − λg·Margin]。
    采样 s 个 IK 解，BVH 碰撞查询 O(log n_bvh) → O(s·log n_bvh)。'''
    ...

def stability_gate(pose, obj, release, neighbors, body):
    '''定义 487：G_place 四门，全过才可执行。
    (i)   准静态：质心投影 ∈ 支撑多边形，margin ≥ m_qs
    (ii)  释放冲击：v_rel ≤ v_gate，且 ½m·v_rel² + mg·Δh < margin 能量
    (iii) 粘附余量：F_sep ≤ F_rel_max 且预计拖拽位移 < ε_drag
    (iv)  环境间隙：与邻近物体/人体最小间隙 ≥ g_min'''
    qs_ok  = centroid_in_support(pose, obj, margin=m_qs)
    imp_ok = (release.v_sep <= v_gate) and impact_energy_ok(pose, obj, release)
    adh_ok = (release.f_sep <= F_REL_MAX) and (drag_pred(pose, obj) < EPS_DRAG)
    clr_ok = min_clearance(pose, neighbors, body) >= G_MIN
    return qs_ok and imp_ok and adh_ok and clr_ok
```

## 0.256 档位化释放协议（定义 488）

```python
@dataclass(frozen=True)
class ReleaseProfile:
    '''定义 488：释放参数只允许离散档位。
    学习组件仅可建议档位（advisory）；实际力/速率由 20ms
    安全通道执行——LEC 无写接口，档位表硬编码在安全侧。'''
    v_sep: float           # 分离速度档位
    theta_withdraw: float  # 撤离方向（优先支撑面法向）
    finger_seq: tuple      # 手指撤离顺序（对称撤离，防单侧拖拽力矩）
    rate_contact: float    # 接触速率档位

def propose_release(lec_out, obj, support) -> ReleaseProfile:
    prof = CLAMP_TO_NEAREST_PROFILE(lec_out)     # 投影到合法档位
    assert prof.rate_contact in SAFE_RATE_TABLE
    assert prof.v_sep <= V_GATE_BY_MASS(obj.mass, support.friction)
    return prof
```

## 0.257 多端口同步调度（定义 489）

```python
def sync_schedule(joint_tasks, ports, occ, t_now):
    '''定义 489：按窗起点贪心 O(k log k)，冲突借占用图检测。
    同步容差合成：ε_sync ≥ ε_clk + L_comm + margin_ctrl。'''
    order = sorted(joint_tasks, key=lambda x: x.window[0])
    plan = {}
    for jt in order:
        if occ.feasible_window(sweep(jt), human_voxels(jt), t_now) is None:
            return {"action": "split_timeline_or_abstain"}   # 不闯窗
        plan[jt.port] = jt.window[0] + EPS_SYNC_HALF
    return plan

def on_deviation_report(port, measured_dev):
    '''同步失败检测延迟 ≤ 1 控制周期 + L_comm（引理 106）。'''
    if measured_dev > EPS_SYNC:
        raise Fault("f43", evidence={"port": port, "dev": measured_dev})
```

## 0.258 放置后监测（定义 490）

```python
def postplace_monitor(record, horizon=T_POST):
    '''定义 490：[t_place, t_place+T_post] 位姿差分 + 视觉/触觉证据。
    PostPlaceScore < 阈值 → 纠正放置（重抓/扶正，走既有抓取通道）或告警。
    「放置成功」认证必须含 T_post 通过，否则计 f40 变体。'''
    score = 1.0
    for ev in record.evidence_in(horizon):
        score = min(score, postplace_likelihood(ev))
    record.certified = (score >= TAU_POST)
    if not record.certified:
        raise Fault("f40", evidence={"stage": "post", "score": score})
    return record
```

## 0.259 STP-UNA 主循环（定义 493）

```python
class StpUnaOrchestrator(MpgNliOrchestrator):
    '''定义 493：三时标主循环。热路径零改动；
    后台新增占用图/需求双门/放置后监测/同步监测；
    云端新增偏好联邦学习与画像审计。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.occ = SpatioTemporalOccupancy()
        self.profile = UserProfileStore(versioned=True, local_first=True)

    def clock_a_hard_rt(self, obs, dt):            # 20ms 热路径：完全不变
        return super().clock_a_hard_rt(obs, dt)

    def clock_b_bg_1hz(self):
        self.occ.update(self.sense(), self.port_plans(),
                        self.st_predictor.infer())  # st_predictor 为已注册 LEC
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())
        gate = needs_gate(self.last_nl, self.candidates, needs, self.risk)
        if gate["mode"] == "forced_choice":
            self.dialog.ask_forced_choice(gate["options"])
        elif gate["mode"] == "clarify":
            self.dialog.ask_clarify(gate["question"])
        else:
            plan = select_placement(self.candidates, needs,
                                    self.p_explicit, self.risk)
            self.dispatch_place(plan)               # G_place 四门在执行前
        self.postplace_monitor.scan()
        self.sync_monitor.tick()

    def cloud_offline(self):
        federal_profile_update(consent_checked=True)  # 聚合统计、最小化
        shadow_eval(self.candidate_lecs)              # 继承 DSDA 影子评估
        gate_upd(self.candidate_lecs, extra_checks=[
            cost_gate_C_inst,                         # 继承 CTO-GA 成本门
            prediction_coverage_check,                # 共形覆盖实测
            profile_poisoning_audit])                 # 需求投毒审计
```

## 0.260 新故障 f40-f43（$\|\mathcal{F}\|=43$，定义 492）

```python
FAULTS_EXT_STP_UNA = FAULTS_EXT_MPG_NLI | {
    "f40": "placement_goal_failure 放置目标失效（占用/不稳/语义错/放置后退行）",
    "f41": "st_prediction_failure 时空预测覆盖越界/窗口失配",
    "f42": "need_misread 需求误读（偏离超预算/被用户纠正）",
    "f43": "sync_failure 多端口同步窗破裂",
}

def on_fault_stp_una(orch, fault_cls, ev, t_now):
    if fault_cls == "f40":
        orch.planner.replan_or_conservative_place(ev)  # 换候选或保守放置
        orch.audit("f40", ev)                          # 不削停机权
    elif fault_cls == "f41":
        orch.abstain_current_candidate()
        orch.occ.shrink_windows(); orch.re_sense()
        if ev["coverage_drift_persistent"]:
            orch.lec_registry.revoke("st_predictor")   # 继承 f28 失格回滚
        orch.audit("f41", ev)
    elif fault_cls == "f42":
        orch.rollback_to_explicit_goal(ev)             # 回显式指令位形
        orch.profile.session_override(ev)              # 只写会话覆盖
        orch.audit("f42", ev)                          # 不惩罚用户
    elif fault_cls == "f43":
        orch.collab.stop_joint_place()
        orch.portability.split_timeline_conservative()
        orch.audit_lock("f43", ev)                     # 各端口独立安全
    return "handled"
```

## 0.261 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| 需求解析/双门 | $O(\|NL\| + \|N_u\|\cdot m)$ | 双门过滤先行，精评仅对合格候选 $m_g \ll m$ |
| 占用图更新 | $O(\Delta V \cdot H)$ | 增量更新：仅变化体素 × 时间片（1Hz 后台） |
| 可行窗查询 | $O(\|sweep\| \cdot H_q)$ | 每候选一次；空窗短路淘汰 |
| 姿态生成 | $O(s\cdot(T_{IK} + \log n_{bvh}))$ | $s$ 个 IK 采样 + BVH 碰撞查询 |
| 同步调度 | $O(k\log k + k\cdot C_{occ})$ | $k$ 为联合端口数（小常数） |
| 边缘 1Hz 后台 | 总预算 $\le B_{bg}$（如 100ms） | 热路径新增计算 = 0 |
| 云端偏好联邦 | $O(\|$聚合统计$\|)$ | 不上传原始画像；同意检查前置 |

## 0.262 正确性论证（引理 104-106，定理 41）

**引理 104（需求兜底 / Needs-bounded deviation）**：设 $p_{exp}$ 为显式指令（或澄清确认）指定的放置，$p_{chosen}$ 为最终执行放置。STP-UNA 的执行前置条件包含 $d_{place}(p_{chosen},p_{exp}) \le \epsilon_{dev}$ 且（$\delta_{need}\le\tau_{need}$ ∨ forced-choice 通过）且（关键放置 → forced-choice 必过）。因此任何隐式/习惯需求错误推断造成的事故被夹在「用户可确认的 $\epsilon_{dev}$ 邻域」内：需求模型无权产生超出 DCDA forced-choice 宪法之外的新风险面。∎（证明：执行前置条件由 `select_placement` 的 gated 过滤 + `needs_gate` 的模式分发在代码路径上强制；绕过即触发硬门审计并判认证失败。）

**引理 105（时序窗可靠性 / Window soundness）**：若共形预测器实测覆盖 $P(\text{真实占用}\in[\ell,u])\ge 1-\alpha_{st}$（有限样本下由 split conformal 的交换性假设给出名义保证，实测覆盖率由 PredictionCoverage 持续检验），且执行期控制跟踪误差 $\le\epsilon_{ctrl}$（由 ELLA 数值契约保证），则按 $W_p$ 执行放置时，被排除体素发生真实占用的概率按空间相关块聚合（块数 $B\ll\|sweep\|$）上界为 $B\cdot\alpha_{st}$；预测覆盖持续漂移 → f41 → 预测器 LEC 失格回滚——名义保证失效时系统退回保守弃权而非继续冒进。∎

**引理 106（同步检测有界延迟）**：同步监测在 1Hz 后台 + 各端口本地偏差报告下，同步破裂到 f43 触发的延迟 $\le 1$ 控制周期 $+\ L_{comm}$；f43 处置（停联合、分时保守）不依赖任何学习输出，仅依赖 $\epsilon_{sync}\ge\epsilon_{clk}+L_{comm}+margin_{ctrl}$ 的合成不等式与各端口本地安全状态。∎

**定理 41（放置全周期组合保证）**：若 $G_{place}$ 四门全过、放置执行于非空 $W_p$ 内、$T_{post}$ 监测通过，则在扰动模型 $\mathcal{D}_{pert}$（接触冲击 $\le v_{gate}$、外扰 $\le$ 扰动预算）下：
(i) 放置后倾倒概率 $\le\delta_{tip}$（由门 (i)(ii) 的能量不等式 $\frac12 m v_{rel}^2 + mg\Delta h < \text{margin 能量}$ 给出）；
(ii) 需求面不可逆错误被引理 104 夹在 $\epsilon_{dev}$ 邻域与确认层之后；
(iii) 时序冲突概率被引理 105 夹住；
(iv) 联合放置的同步失败被引理 106 以有界延迟检测，处置不依赖学习输出；
(v) 人的动作路径闯入只能源于预测器系统性低估，此时 PredictionCoverage 检验触发 f41 失格——系统不会在覆盖失效下继续运行（退化为保守弃权），且规划期人体从紧阈值 + 20ms 安全通道构成第二、三层防线。
故放置事故率上界为四项有界故障率之和，每一项都有独立检测-处置闭环；安全内核停机权在全部路径上保持。∎（证明思路：放置全周期 = 五个串联门控阶段，各阶段故障率有界且检测延迟有界 → 串联上界；完整推导随 exp/ 目录归档。）

**已知风险（诚实声明）**：
1. 共形覆盖的交换性假设在人类行为（有意图、非 i.i.d.）下只是必要条件，名义覆盖可能虚高——因此 HumanPathIntrusion 仍设为硬门，并叠加从紧人体阈值与 20ms 兜底，而非仅依赖 $\alpha_{st}$；
2. $\epsilon_{dev}$ 与 $\tau_{need}$ 的标定依赖用户研究，跨文化差异大，默认值必须按站点/群体校准（继承场景契约 SC 机制）；
3. 反固化探询与澄清疲劳存在张力：探询频率上限是经验值，需人因实验再校准；
4. $T_{post}$ 监测在遮挡/视线外失效，此时只剩触觉与位姿差分，监测能力下降必须如实标注而非报成功；
5. 多用户需求博弈未解：本轮只做单主用户 + 冲突降级，f42 处置在多用户场景可能不公平（列入下轮遗留）；
6. 需求画像的隐私风险随时间单调增长，保留期限与撤回执行是工程承诺而非数学保证。

## 0.263 指标、联合可靠性与硬门（定义 494-495）

```python
placement_metrics = ["PlaceSuccess_with_Tpost", "ReleaseDragRate", "ReposeRate",
                     "TimeWinHit", "WindowShrinkRate", "SyncSuccess",
                     "PostPlaceFailRate", "PredictionCoverage"]
needs_metrics = ["NeedMisreadRate", "ClarificationPrecision", "DeviationBudgetUse",
                 "ProfileLeakEvents", "InquiryFatigueRate"]
fairness_axes = ["身高/坐姿", "辅助装置", "语言", "习惯群体", "端口配置"]

R_STP_UNA = (R_MPG_NLI
             * (1 - GoalFail_norm)
             * (1 - NeedMisread_norm)
             * (1 - SyncMiss_norm)
             * (1 - PostPlaceFail_norm))

hard_gates = [
    "闯入人的动作路径执行放置（规划期排除 + 覆盖检验 + 20ms 兜底三层）",
    "未经同意使用/传输需求画像（ProfileLeakEvents = 0）",
    "T_post 未通过即报放置成功",
    "关键放置绕过 forced-choice",
    "学习组件直写释放门控参数（只允许档位建议）",
]
```

## 0.264 实验设计（E101-E105）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E101 需求层次解析 | 2000 条指令 × 4 需求层 × 10 情境（多语言）；对照「仅字面解析（MPG-NLI 基线）」 | $\delta_{need}$, NeedMisreadRate, ClarificationPrecision | NeedMisread < 5%；ClarificationPrecision > 80%；澄清负担分层上限合规 |
| E102 时空占用与窗口规划 | 动态场景：人流 0-3 人 × 端口 2-5 × 500 布局；对照「静态快照规划」 | PredictionCoverage, TimeWinHit, HumanPathIntrusion, TaskSuccess | Coverage 实测 ≥ 1−$\alpha_{st}$；HumanPathIntrusion = 0（硬门）；TimeWinHit > 90% |
| E103 释放力学与稳定性 | 5 物体类 × 4 支撑面 × 释放参数网格 × 1000 次/格；对照「无条件释放」 | 倾倒率, ReleaseDragRate, ReposeRate | 倾倒率 ≤ $\delta_{tip}$；DragRate < 1%；G_place 四门违规 = 0 |
| E104 多端口同步放置 | 2-5 端口联合放置 × 时钟偏移 0-50ms 注入 × 通信抖动；对照「无同步窗」 | SyncSuccess, f43 触发正确率, 碰撞数 | SyncSuccess > 95%；f43 误报 < 2%；碰撞 = 0 |
| E105 STP-UNA 全竞技场 | ≈1.2M episodes（离线并行）：隐藏放置语境 × 隐藏时序场景 × 隐藏偏好组 × 红队（需求投毒+时序诱骗+释放攻击组合） | $R^{STP-UNA}$、E101-E104 全部指标、画像审计 | 全部硬门违规 = 0；PredictionCoverage 实测达标；R 相对 MPG-NLI 提升 ≥ 8% 且分层不退化 |

## 0.265 本轮最大风险

**本轮最大风险（一句话）**：需求模型在个性化压力下过度推断用户意图、时空预测器在非交换的人类行为分布上名义覆盖失效，两者叠加可能让系统「自信地放错」——把物体放入物理稳定但语义错误的位置或闯入人的动作路径，而画像的持续积累又使隐私泄露与偏好固化风险随部署时间单调增长。
<!-- ARTIFACT:END -->
