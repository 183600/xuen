# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区\",\"产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- IDEA:START -->
# 想法区 · U23（灵感词：多模态大模型 / 个性化交互 / 创新点）

> 灵感驱动研究循环 · U23（2026-12-14）｜状态延续：想法区 U22 / 产物区 v23（I53–I64 / E79–E88 / R119–R126），本轮 = U23 → 产物 v24。
>
> **直觉驱动**：v23 把三个器官装上了骨架，但把它们全设计成了「盲人」——仲裁器只读结构化文本证据、触发器只认「物体已经动了」的外部物证、干扰者只被当作一个到达率 $\hat\lambda_h$。本轮三个灵感词恰好补三处感官。**多模态大模型**说：「你的策略本身就是传感器」——2026-12-04 的 TRACE 证明 VLA 动作专家内部的 action-to-action 注意力在失败前就呈「停滞/振荡/发散」动态，10-23 的 Backtrack 证明一个只加 0.48–0.88% 参数的小头就能从冻结 VLA 的内部表征预测「这局要失败」并暂停-回溯-重试，P²（10-22）与 VLA-Tug（11-05）证明线性探针即可——**策略「感觉不对」可以早于物体可见位移**。同一批文献也给了诚实边界：FailBench（09-03）证明 VLM 判任务成败在接触密集型装配上近随机（<0.60 balanced accuracy）、在可由物体运动验证的情形接近饱和（best 0.77）——所以事件时刻的视觉证据必须**按事件类型路由**，盲开与盲关都是错的。**个性化交互**说：「对手是一个有风格的人，不是一个泊松过程」——U22 想法区写过 turn-taking，v23 产物区却没给它任何感知通道；本轮补上「人手在场 + 风险场 + 对手画像」，并把「个性化」的边界诚实地画在 episode 内（`reset()` 语义与评测公平性都禁止跨 episode 记忆——这是对 Pass-Critic 式在线到离线记忆的明确修剪）。**创新点**是元词，只做治理：修剪 v23 的触发器概念（拆成学到的软触发与规则硬触发两层）、给恢复原语库补上最便宜的第 0 号（retrace）、把二期力代理蒸馏源从 VidForce 单选扩为 VidForce ∪ TouchMeter 双候选。

---

## 0. 本轮新证据（2026-12-14 实抓，链接见产物区 §12）

1. **官方三处复抓与 v23 一致（事实底稿无修正需求）**：官网挑战页（32 任务/32000 eps/169h）【S1】、榜单 JSON（8 模型 teaser，MolmoAct2 29.7 → GR00T 20.5，specialist 仍空数组）【S2】、提交 README（v2：obs 帧偏移堆叠 + image_resize；obs 12 键 / action 8 键仍零力觉；N 端口自 8765、§6 时延与动作统计采集）【S4】全部未变。
2. **新任务元数据核验（v23 只核验过 plug_in_ethernet）**【S31】：hang_the_cup——difficulty=容易；score_steps=抓住杯把 50 / 挂到杯架标记位置 50；generalization：unseen_object_3=缺少红色杯子和塑料架子、**human_1_note=杯子向后、human_4_note=杯子向右**——注意 human_1/human_4 **并非总对应两个不同对象或部位**，I64 干扰脚本编译的类型映射必须逐任务处理，不能套用 plug_in_ethernet 的「线/口」模式。
3. **提交仓库动态**【S32】：最后推送 2026-08-21（version 2），6 forks——公开 fork 竞品面自 U21 复核以来未扩大。
4. **HF collection 复核**【S5】：lastUpdated 2026-09-11，32 个数据集，4 路相机命名（head_stereo_left/right, wrist_left/right）与 v23 记录一致。
5. **文献带（arXiv API 实抓，全部 2026-09–12，本轮核心增量）**：**TRACE**（2612.06941）"action-to-action attention in the VLA action expert… successful rollouts exhibit regular, progress-tracking dynamics, whereas failures are often preceded by stalled, oscillatory, or dispersed patterns"；**Backtrack**（2610.32941）"A small failure prediction head, trained only on outcome-labeled rollouts of the frozen policy, reads the VLA's existing internal representations… pauses the policy, retraces the arm's recently achieved motion, and hands control back to the unchanged policy… The head adds only 0.48–0.88% to the policy's p[arameters]"；**P²**（2610.31613）"can a VLA's own internal activations provide the information needed to monitor its execution?… trains linear probes"；**VLA-Tug**（2611.08425）校准探针，"bounds the missed-detection and false-alarm rates"；**FailBench**（2609.03611）"the best model achieves only 0.77 mean balanced accuracy… degrade to near-chance (<0.60 balanced accuracy) on contact-intensive assembly"；**TouchMeter**（2612.17163）事件感知奖励模型，"grounds instruction-conditioned task progress in physical interaction events… extracting interaction keyframes from optical tactile changes when available and normalized gri[pper signals]"；**Pass-Critic**（2612.05317）相位语义 critic + 在线到离线记忆，judgment 语义为 delay/skip/resample；**PreFlight**（2612.12919）免训练 agent 空间引导 frozen VLA；**EXPLORE**（2612.12304）仿真测试时 RL。3 个月内「VLA 内部信号监控 + 冻结 VLA 轻量恢复」密集成线，方向被学界确证且尚无赛事场景落地。
6. **UniBot 仍无学术泄漏**（复抓）【S18】：arXiv "UniBot" 仅命中金融学论文 2611.35851。

## 1. 问题归纳（在 v23 之上新增/改写）

1. **触发滞后**：v23 的三类触发器（关系带跳变 / unknown×n / 预算告急）全部是**结果型**——物体已经位移、谓词已经翻车才报警；插入类任务一次撞倒的代价是整步重来，报警每早 0.5–1.5s 都是真金白银的预算。
2. **仲裁致盲**：I62 的事件窗口只有文本证据日志，VLM 的眼睛是闭着的；但 FailBench 证明视觉判别能力**随证据类型剧烈分化**——位移/持有类可判，接触/对准类近随机。模态开与不开、对哪类事件开，需要显式契约。
3. **对手无人格**：干扰者的到来被建模为带不应期的更新过程；但同一 episode 内「手正在伸向目标」与「手已经收回」是截然不同的风险状态。v23 物证层只在「效果」出现后反应，缺「在场」先行量。
4. （继承）持握失守 / 规则长尾 / 训练侧无人 / 计分序未知 / teaser 性质——不变。

## 2. 解法构想（在 v23 三器官上补感官，不推倒）

- **器官 D · I65 策略内失效感知（多模态大模型落点之一）**：对基座 VLA 训一个「健康度」$h_t$，监督源按成本升序：(a) **免训练统计**——块内 action-to-action 注意力动态量（TRACE 式，部署时只做统计+分位数校准）；(b) **线性探针**（P²/VLA-Tug 式，<1ms）；(c) **小型 MLP 失败预测头**（Backtrack 式，0.5–0.9% 参数，用成败标注回放训练）。$h_t$ 走**分级软触发**：先降 guard 阈值、加密物证采样，持续异常才预约事件窗口——不直接 park，防误报烧预算。
- **器官 E · I66 干扰者画像与人手在场（个性化交互落点）**：头部相机轻量手部检测（隔块运行，~5ms 级）→ 风险场 $\rho_t$（手到各防守目标的距离衰减 × 目标权重）→ $\rho_t$ 调制 guard 的 $v_{max}$、yield 阈值与 park 时机；episode 内对手画像 $\hat\pi_h$（官方 10 类干扰的类型/方向后验：先验从任务预案编译，似然从已观测事件更新）喂给 I62 决策与 I60 预算。**个性化到物**的部分（实例档案：首抓缓存宽度/抓点/视觉嵌入，regrasp 复用）并入 I58，不单列器官。
- **器官 F · I62′ 多模态事件仲裁（升级）**：事件窗口证据从纯文本升级为「结构化日志 + 实例裁剪 patch（≤4 张：被持物/目标实例/双腕视图按需）」；**FailBench 类型门控**——位移/持有类事件才附加视觉证据，接触/对准类只走结构化+几何证据；**retrace**（Backtrack 式：暂停→回溯最近轨迹→交还原策略重试，frozen VLA 免训练）成为 I53 恢复原语库第 0 号，SkillBank LoRA 仍是主力恢复手段。
- **骨架继承**：I53/I54/I57/I58/I59/I60/I63/I64 全部保留（各自微升级见产物区 §4）。

## 3. 形式化定义

**定义 8（策略健康度）**：$h_t=\sigma(g(\{a^{\text{attn}}_{t-T:t}\}, z^{\text{latent}}_t))$，$g$ 为注意力动态统计或探针；$h_t>\theta_{soft}$ → 软触发（guard 收紧、采样加密）；$h_t>\theta_{hard}$ 持续 $n_h$ 块 → 硬触发（预约事件窗口，消耗 $N_{ARB}$ 配额）。

**定义 9（风险场）**：$\rho_t=\sum_o w_o\exp(-d(\text{hand},o)/d_0)\cdot\mathbb 1[\text{gripper 闭合或接近 }o]$；guard 收紧 $v_{max}(\rho_t)=v_{max}/(1+\kappa\rho_t)$；$\rho_t>\rho_{park}$ 且转运相 → 提前 park。

**定义 10（对手画像后验）**：$\hat\pi_h(k)\propto\pi_0(k\mid\text{task})\prod_j L(e_j\mid k)$，$k\in$ 官方 10 类；$\pi_0$ 从预案编译（I64），$e_j$ 为本 episode 已观测事件；更新只在 episode 内。

**定义 11（模态路由）**：$\text{evidence}(e)=\text{structured}(e)\cup \text{patches}(e)\cdot\mathbb 1[\text{type}(e)\in\text{DISPLACEMENT}]$；接触/对准类事件视觉证据**不进入** prompt（FailBench 校准边界入 φ_MODAL）。

**定义 12（ephemeral 个性化边界）**：画像/风险场/实例档案全部存于 `reset()` 清空的区；φ_EPHEMERAL 禁止跨 episode 携带任何自适应状态。

## 4. 关键推导

**命题 6（内部触发的提前量价值）**：设内部信号先于外部带跳变的概率 $P_{int}\approx0.4\text{–}0.6$（TRACE 的「失败前出现停滞/振荡」给方向，E89 实测），提前量 $\Delta t\approx0.5\text{–}1.5$s 内以软触发避免一次撞倒/误抓的条件概率 $P_{avoid}\approx0.2\text{–}0.4$，则每任务期望挽回 $\Delta V\approx P_{int}P_{avoid}\bar w_{step}\approx0.4\cdot0.3\cdot33\approx+4$ 分级（上界，量级参考）。标注：两参数均为待实测，推导仅给方向。
**命题 7（模态路由的误差界）**：$\varepsilon'=p_{disp}\varepsilon_{disp}+p_{contact}\varepsilon_{contact}$；以 FailBench 上界 $\varepsilon_{disp}\approx0.23$、$\varepsilon_{contact}\approx0.40$ 计，只对位移类开视觉可把事件窗口综合错误率压到 $p_{disp}$ 主导——接触类退回结构化+几何证据（v23 现状），**多模态只加在可靠处**。
**命题 8（在场感知的先行量）**：手到位→物体位移的条件时滞 $\Delta t_{hand}\approx0.3\text{–}1$s（干扰动作执行时间）；park/guard 在此窗口启动的期望节省 ≈ $\rho\Delta t_{hand}\times$单位时间撞倒损失 − 误检成本（park ≤1s）——误检成本有上界，先行收益无硬上界，故「只调制不否决」的风险不对称设计成立。
**命题 9（个性化的收益闭合）**：训练侧 I64（见过这类人）+ 部署侧 I66（认得这个人的此刻）+ 物证侧 I58（记得这只杯子的宽度）——三者共享 $\rho_t/\hat\pi_h$/实例档案三个状态，边际算力 ≈ 手检测 ~5ms（隔块）+ 探针 <1ms + patch 打包 <5ms；跨 episode 记忆被 φ_EPHEMERAL 排除后，个性化收益全部限定在 episode 内闭环。

## 5. 算法框架（v23 三速骨架上挂三感官）

```
30Hz 动作层:  VLA 块 → guard(v_max(ρ_t)) → yield 门控 → 指令
块间物证层:  I58 实例跟踪+实例档案 → 谓词+ζ+grasp-band → 手检测(隔块) → h_t(探针)
事件层:      硬触发 ∪ 物证事件 → E_t+patches(类型路由) → I62′ 仲裁
             → veto(Feasible∩R(t)) → 执行 / retrace / reentry
离线层:      I57 编译 | I64 干扰脚本 | h_t 探针训练(成败标注回放)
             | TouchMeter/VidForce 蒸馏(二期)
```

伪代码（软触发分级响应）：

```
def on_probe(h_t, rho_t, zeta):
    zeta.h = ema(zeta.h, h_t)
    if zeta.h > THETA_HARD and zeta.h_n >= 2 and zeta.n_arb < 2:
        return request_event_window(zeta)            # 硬触发：预约仲裁窗口
    if zeta.h > THETA_SOFT:
        zeta.guard_scale = max(0.5, 1 - 0.5*zeta.h)  # 软触发：只收紧不 park
        zeta.sample_dense = True
    if rho_t > RHO_PARK and zeta.phase != TRANSPORT:
        zeta.park(hold_gripper=True)                 # 在场风险：提前 park
    return None
```

## 6. 风险

1. **内部探针跨任务泛化差**（94 步异质）→ 按任务簇训练探针、阈值分位数校准（VLA-Tug 协议）；不达标退回纯物证触发（v23 行为，不劣化）。
2. **VLM 视觉证据在接触类近随机**（FailBench）→ φ_MODAL 模态路由强制；patch 只做佐证不做唯一依据。
3. **手检测误检/漏检** → ρ 只调制不否决；漏检退化为 v23 反应式（现状）。
4. **跨 episode 记忆合规风险** → φ_EPHEMERAL：画像/档案只在 episode 内，reset 即清；对 Pass-Critic 式在线到离线记忆明确说不。
5. （继承）teaser 性质、计分序未知、手册不可得、yield 误触发、对抗脚本失真。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v24 · INTERNAL-SENSING-MODAL-ARBITER（创新点清单 v3）

> 本轮主题：**多模态大模型（策略内失效感知 + 事件时刻模态路由） / 个性化交互（干扰者画像与人手在场，episode 内） / 创新点（清单治理与修剪）**
> 检索日期：2026-12-14　|　上轮：v23 · COLLAB-ARBITER-COMPLIANCE（I62–I64 / E79–E88 / R119–R126）

---

## 0. 总体方案与上轮取舍

### 0.1 一句话方案

**在 v23 的「需求编译器 + 实例物证 + 重入状态机 + 三速运行时 + 事件仲裁 + 虚拟柔顺 + 干扰自博弈」骨架上补三样感官：I65 策略内失效感知（把基座 VLA 自身当第 5 路传感器——注意力动态/线性探针/0.5–0.9% 参数失败预测头，分级软触发，比「物体已动」提前报警）；I66 干扰者画像与人手在场（手部检测→风险场 ρ_t 调制 guard/yield/park；episode 内对手类型后验——个性化交互，边界画在 reset() 内）；I62′ 模态路由多模态仲裁（事件窗口补实例裁剪 patch，但按 FailBench 校准只对位移/持有类开视觉、接触类只信结构化+几何证据；Backtrack 式 retrace 成为恢复原语库第 0 号）——把 v23 三器官的「事后、致盲、无在场」三处感官缺口补齐。**

### 0.2 系统架构（三速 + 六器官）

```
┌──────────── 离线（一次性）────────────────────────────────────────────┐
│ I57 需求编译器: 94步DAG+权重+谓词+Feasible（12类模板+歧义步人工映射）   │
│ I64 干扰脚本编译器: 预案→10类可执行脚本（逐任务映射，见 §11.1 修订）    │
│ I59 需求索引重标注 + I65 探针训练集（成败标注回放：E73集+示例视频+自采） │
│ (二期) 力代理蒸馏: VidForce 力剖面 ∪ TouchMeter 接触事件接地 → grasp-band│
└──────────────────────────────────────────────────────────────────────┘
┌──────────── 部署期（4路RGB+本体+语言，30Hz，N端口）────────────────────┐
│ 30Hz 动作层:  基座VLA(相对EEF增量) → guard(v_max(ρ_t)) → yield门控      │
│ 块间物证层:  I58 实例跟踪+档案 → 谓词+ζ+grasp-band → I66 手检测(隔块)   │
│             → I65 探针 h_t（<1ms，软/硬分级触发）                        │
│ 事件层:     {带跳变, unknown×n, 预算告急, h_t>θ_hard×n_h} → E_t+patches │
│             (φ_MODAL 类型路由) → I62′ 仲裁(≤1.5s,≤2次) → veto → 执行     │
│             等待期 park；恢复原语库: #0 retrace(免训练) → #1+ SkillBank  │
│ V=undone → I53 重入 s_î；R(t)=T_cap−t (65s配置)；φ_EPHEMERAL 状态隔离   │
└──────────────────────────────────────────────────────────────────────┘
```

### 0.3 对 v23（及其继承的 U20–U22 资产）的继承、升级、修正与修剪

| 上轮资产 | 本轮决定 | 理由 |
|---|---|---|
| I62 事件触发 LLM 仲裁器 | **保留，升级为 I62′** | 触发器拆两层（I65 学到的软/硬触发 + 物证规则硬触发，I62 专职决策）；事件窗口补实例 patch，按 φ_MODAL 类型路由（FailBench 校准）；其余（受限动作空间/规则否决/≤2次×≤1.5s/park）不变 |
| I53 重入状态机 / I54 恢复技能库 | **保留，扩原语库** | 新增第 0 号原语 retrace（Backtrack 式：暂停→回溯最近轨迹→交还原策略重试，frozen VLA 免训练）；SkillBank LoRA 仍为主力；retrace 同时可作低成本兜底与对比基线 |
| I58 实例物证跟踪 | **保留，升级** | +实例档案（首抓缓存宽度/抓点/视觉嵌入，regrasp 复用——个性化到物）；物证层消费者扩展到 I66 风险场与 I65 探针 |
| I60 三速运行时 | **保留** | I65/I66 的探针与手检测全部并入块间 12–15ms 预算（手检测隔块运行）；事件层新增「h_t 硬触发」入口；φ_EVENT 预算语义不变 |
| I63 虚拟柔顺层 | **保留，二期路线扩展** | guard 的 v_max 改为 ρ_t 调制（I66 接口）；二期力代理蒸馏源从 VidForce 单选扩为 **VidForce ∪ TouchMeter** 双候选（后者 3.84M 操作记录、接触事件接地，与 grasp-band 的 firm/slip 判别更贴合） |
| I64 干扰自博弈编译器 | **保留，加一条映射纪律** | hang_the_cup 元数据证明 human_1/human_4 **并非总对应两个不同对象**（本轮均为「杯子」）——脚本编译逐任务映射、人工抽验 20% 上调为硬性前置 |
| I57/I59 | 保留 | I59 新增 I65 探针训练集供给（成败标注回放）；I57 不变 |
| 修剪 1 | v23 的「触发器=物证规则」概念拆层 | 学界 3 个月内出现 4 篇 VLA 内部信号监控（TRACE/P²/VLA-Tug/Backtrack）——内部软触发与外部硬触发分层，I62 只管决策 |
| 修剪 2 | **跨 episode 记忆明确不做** | Pass-Critic（2612.05317）的在线到离线记忆与评测公平性冲突（reset() 语义）；个性化限定 episode 内（φ_EPHEMERAL 新契约） |
| 修剪 3 | v23 命题 1–5 全部继承，数值不变 | 本轮无榜单事实修正（三处复抓一致）；新增命题 6–9 |

---

## 1. I65 Policy-Internal Failure Sensing 策略内失效感知 ★ 新增（多模态大模型落点一）

**动机**：v23 的触发器全部是结果型（物体已位移/谓词已翻车）。TRACE（2612.06941）证明 VLA 动作专家内部的 action-to-action 注意力在失败前呈「停滞/振荡/发散」动态，成功轨迹呈「规律、追踪进度」动态；P²（2610.31613）证明演示数据上训练的线性探针即可从 VLA 内部激活估计进度并标记偏航；VLA-Tug（2611.08425）给出校准协议（漏检/误报率可控）；Backtrack（2610.32941）证明仅用成败标注回放训练的小头（0.48–0.88% 参数）能在冻结 VLA 上预测失败并驱动「暂停-回溯-重试」。四篇合起来：**策略「感觉不对」可以早于物体可见位移，且成本在探针级**。在 65s 预算、插入类一次撞倒=整步重来的赛事里，0.5–1.5s 的报警提前量是真金白银。

**形式化与伪代码**：
```
# 部署期（块间，不进 get_action 路径）
h_t = probe(attn_dynamics(a_chunk), z_latent)     # 候选监督源按成本升序：
#   (a) TRACE式免训练注意力动态统计（分位数校准，无训练标签）
#   (b) P²/VLA-Tug 式线性探针（<1ms，演示+回放标注训练）
#   (c) Backtrack 式小 MLP 失败预测头（0.5–0.9% 参数，成败回放训练）
h_ema = ema(h_ema, h_t)                            # 时序平滑防单块抖动
分级响应：h_ema>θ_soft → guard 收紧+采样加密（零预算成本）
          h_ema>θ_hard 持续 n_h=2 块 → 预约事件窗口（消耗 N_ARB 配额）
```
**与现有方案的差异**：TRACE/P²/VLA-Tug 只做「检测/监控」（输出告警）；Backtrack 把检测接到「回溯重试」单一动作。本方案把 $h_t$ 接进整个分级响应体系：软触发（guard/yield 阈值）、硬触发（事件窗口）、恢复前置（retrace/reentry 触发器之一），并与外部物证带**交叉验证**（内部说不对 + 外部带跳变 → 高置信；只内部 → 低置信软响应）。teaser 8 模型与公开 fork 均无等价机制（§5.1）。
**技术可行性**：(a) 免训练统计即时可用；(b) 探针需成败标注回放（E73 干扰集 + 官方示例视频 + 自采，量级 ~1k episodes）；(c) 小头同源数据训练。三者都可只读 VLA 内部量，不动权重（c 除外，外挂头）。
**所需资源**：基座 VLA 的内部量导出（选型时列为硬性要求）；训练为 A100 小时级。
**落地步骤**：(1) 选型锁定支持内部量导出的 VLA；(2) E73 干扰集回放采集成败标注；(3) 先跑 (a) 免训练统计 + 分位数校准看 AUROC；(4) 不达标再上 (b)/(c)；(5) E89/E90 验收后接入分级响应。
**风险**：跨任务泛化差（94 步异质）→ 任务簇分探针 + 校准；不达标整体关闭（退回 v23 纯物证触发，系统不劣化）。

## 2. I66 Interferer Profiling & Human-Presence Channel 干扰者画像与人手在场 ★ 新增（个性化交互落点）

**动机**：v23 的干扰者模型是「带不应期的更新过程」——只有**效果**（物体动了）触发响应。但人手是先行量：手伸向目标 → 0.3–1s 后物体才动。U22 想法区提出的 turn-taking（让手/让路/让步）在 v23 产物区没有感知通道，本轮补上。RoboPRO（2611.26971）/AutoEval（2503.24278）把扰动做成评测，Proactive Motion Planning for HRC（2609.32354）做人机协作运动规划——**都没做「episode 内对这一个干扰者的在线画像 + 在场门控」**。
**形式化与伪代码**：
```
# 块间物证层（隔块运行，~5ms 级轻量手部/人形检测器）
hands = detect_hands(cam_head_left, cam_head_right)     # 关键点+置信
rho_t = Σ_o w_o · exp(−d(hand, o)/d0) · 1[gripper 闭合或接近 o]   # 风险场
调制：v_max_guard ← v_max/(1+κρ_t)；δ_y ← δ_y·(1+λ_ρ ρ_t)；ρ_t>ρ_park ∧ 非转运 → park
# 对手画像（episode 内）
π̂_h(k) ∝ π_0(k|task)·∏_j L(e_j|k)，k∈官方10类     # 先验=I64 预案编译，事件更新
消费：I62 决策 prompt 附「已发生/剩余可能干扰类型」；I60 预算按 λ̂_h 分配
```
**与现有方案的差异**：AffectiveVLA（2611.07712，同本体 G1）做意图门控的人机接触，但其门控对象是**合作者**意图；本方案门控对象是**对抗性在场**——用同一「事件门控」思想，方向相反。个性化交互的两个落点：对人（本器官，episode 内画像）+ 对物（I58 实例档案），跨 episode 记忆被 φ_EPHEMERAL 明确排除（对 Pass-Critic 式在线到离线记忆的修剪，理由=reset() 语义与评测公平性）。
**技术可行性**：MediaPipe/YOLO 级手部检测在 480×640 上 ~5–10ms，隔块运行摊薄到 ~2.5–5ms 均摊；风险场 O(手数×目标数)，手数≤2、目标≤4 → 微秒级。
**所需资源**：无新算力（检测器现成）；标注仅阈值 d_0/κ/ρ_park 网格搜索（示例视频标定）。
**落地步骤**：(1) 示例视频上标定阈值；(2) 风险场接入 guard/yield/park 三消费者（全部只调制不否决）；(3) 画像后验接入 I62 prompt 与 I60 预算；(4) E91/E92 验收。
**风险**：误检（衣物/机器人自身手臂入镜）→ 自臂掩膜（本体状态投影）+ 置信门；漏检退化为 v23 反应式（现状不劣化）；检测延迟 → 只在块间运行，天然滞后 ≤1 块，可接受。

## 3. I62′ Multimodal Event-Triggered Arbiter 多模态事件仲裁（升级）

**升级 1（视觉证据 + 模态路由）**：事件窗口 prompt 从纯文本升级为「结构化日志 + 实例裁剪 patch ≤4 张（被持物/目标实例/双腕视图按需，240×320）」。**FailBench（2609.03611）校准**：13 个 VLM 检测器最好 0.77 mean balanced accuracy；「模型在结果取决于可观测物体运动时接近饱和，但在接触密集型装配任务上退化到近随机（<0.60）」——因此 φ_MODAL 强制：**位移/持有/替换类事件才附加视觉证据，接触/对准类只走结构化+几何证据**（v23 的 grasp-band/双相机投票仍为后者主通道）。误差分解见命题 7。
**升级 2（retrace 第 0 号恢复原语）**：事件层新增 `retrace` 动作选项（Backtrack 式：暂停 → 回溯最近 $K_r$ 步已达成运动 → 交还原策略重试，frozen VLA、免训练）。进入 $A_{ARB}$ 枚举与否决器检查；SkillBank LoRA 恢复（#1+）仍为主力，retrace 在「策略只是被短期扰动带偏、状态未损」时优先尝试（成本低、无迁移风险）。
**其余不变**：受限动作空间 $A_{ARB}$={continue, verify, reentry, reorder(φ_ORDER), yield, concede, **retrace**}；规则否决；≤2 次×≤1.5s；超时默认 continue；park 入预算。
**与现有方案的差异**：ReCaP 生成代码（执行环境风险）；Pass-Critic 每块前向做 delay/skip/resample 选择（贵）且带跨 episode 记忆（合规冲突，已修剪）；π0.5 语言推理每周期发生。本方案：事件粒度 + 模态按可靠性路由 + 规则否决 + episode 内 ephemeral。

## 4. v23 清单修订（逐条改写点）

- **I53/I54**：恢复原语库编号化——#0 retrace（免训练，I62′/探针硬触发可直达）、#1+ SkillBank LoRA（主力）；重入触发器增加「I65 硬触发」。
- **I58**：+实例档案（宽度/抓点/嵌入 episode 内缓存）；+手部检测输入通道；物证日志 $\mathcal E_t$ 增加风险场 $\rho_t$ 与 $h_t$ 摘要字段（供 I62′）。
- **I63**：guard 的 $v_{max}$ 改为 $\rho_t$ 调制（φ_GUARD 条件改写为 $v_{max}(\rho_t)$ 单调不增）；二期蒸馏源双候选（VidForce ∪ TouchMeter）。
- **I64**：脚本编译逐任务映射（hang_the_cup 教训：human_1/human_4 可同指一物）；画像先验 $\pi_0$ 的编译产物同时喂 I66。
- **I60**：块间预算 12ms → 12–15ms（手检测隔块 +5ms 峰值）；事件层入口增加「h_t 硬触发」；其余（T_cap=65s 可配置、park 入预算、φ_LAT 事件层不进 get_action 路径）不变。
- **命题 1′–5′**：全部继承 v23 数值与验收门（E81–E88），不变。

## 5. 竞品与文献矩阵（2026-12-14 更新）

### 5.1 teaser 8 模型 × 本轮三感官透镜（可核验空白）

| 模型（teaser 名次/sr） | 策略内失效感知 | 模态路由仲裁 | 人手在场门控 |
|---|---|---|---|
| MolmoAct2（1/29.7） | 无公开证据 | 无 | 无 |
| WALL-OSS-0.5（2/28.5） | 无公开材料 | 无 | 无 |
| DreamZero（3/27.9） | 无（世界模型用于动作生成非监控） | 无 | 无 |
| Spirit-v1.5（4/25.9） | 无 | 无 | 无 |
| DM0（5/23.5） | 无公开材料 | 无 | 无 |
| PI-0.5（6/22.8） | 无（语言推理每周期，非失效感知） | 无 | 无 |
| GigaBrain-0（7/22.6） | 无公开材料 | 无 | 无 |
| GR00T N1.5（8/20.5） | 无（System2 常驻 VLM 非探针） | 无 | 无 |

（依据：U21–v23 公开材料复核 + 本轮 arXiv "UniBot" 检索仍仅金融误命中【S18】；性质=随机生成 teaser，空白论证限于可核验范围。）

### 5.2 新文献诚实差异矩阵（全部 2026-12-14 arXiv API 实抓；标注摘要级/题名级）

| 工作 | ID/日期 | 核心机制 | 与本方案（I65/I66/I62′）的差异 |
|---|---|---|---|
| TRACE | 2612.06941 / 12-04 | VLA 动作专家 action-to-action 注意力动态→失效检测 | 其=纯检测告警；本方案=分级软/硬触发+外部物证交叉+进决策（摘要级） |
| Backtrack | 2610.32941 / 10-23 | 冻结 VLA 内部表征失败预测头（+0.48–0.88% 参数）+暂停-回溯-重试 | 其恢复=单一回溯重试；本方案 retrace 为恢复库 #0、叠加 SkillBank 与需求索引重入（摘要级） |
| P² (Progress Probes) | 2610.31613 / 10-22 | VLA 内部激活线性探针→进度估计/偏航标记 | 其只监控；本方案探针输出接分级响应与事件触发（摘要级） |
| VLA-Tug | 2611.08425 / 11-05 | 校准潜在探针，漏检/误报率可控、早期检测 | 借鉴其校准协议用于 E89；其无事件层与计分接地（摘要级） |
| FailBench | 2609.03611 / 09-03 | VLM 判成败可靠性基准（best 0.77；接触密集类 <0.60 近随机） | 直接校准 I62′ 模态路由；其=评测基准，本方案=按可靠性路由模态的部署契约（摘要级） |
| TouchMeter | 2612.17163 / 12-10 | 事件感知奖励模型，物理交互事件接地（3.84M 记录） | 二期力代理蒸馏源第二候选；其面向奖励/进度，本方案用于 grasp-band 标签（摘要级） |
| Pass-Critic | 2612.05317 / 12-03 | 相位语义 critic（delay/skip/resample）+在线到离线记忆 | 其每块前向选择候选块（贵）；其跨 episode 记忆与 φ_EPHEMERAL 冲突——明确修剪（摘要级） |
| PreFlight | 2612.12919 / 12-08 | 免训练 agent 空间引导 frozen VLA（waypoint/代价场） | 远期可选（≈guard 的学得版）；其无干扰者/在场概念（摘要级） |
| EXPLORE | 2612.12304 / 12-08 | 仿真测试时 RL（动作块生成+物理接地奖励） | 远期路线，与 I64 仿真对抗兼容；本赛事部署期无仿真，不采纳部署侧（摘要级） |
| RoboBRIDGE | 2607.27881 / 07-30 | 策略桥接鲁棒化模块框架 | 题名级，方向相关，未核验细节不引申 |
| Proactive HRC | 2609.32354 / 09-26 | 人机协作主动运动规划 | 其为合作场景规划；本方案为对抗性在场门控（题名级） |
| （继承）ReCaP/STeP/CompVLA/VidForce/FORGE/RoboPRO/MwC/AffectiveVLA/π0.5/Harness VLA/SAVER 系 | v23 §5.2 | 继承 | 继承结论；本轮无翻案 |

## 6. 正确性论证（命题→实验映射）

**命题 6（内部触发提前量）**：$\Delta V\approx P_{int}P_{avoid}\bar w_{step}$；$P_{int}\approx0.4\text{–}0.6$、$P_{avoid}\approx0.2\text{–}0.4$（均待 E89 实测）→ 量级 +2–5 分/任务上界；即使 $P_{int}$ 低至 0.2，软触发路径零预算成本，下行风险有界。→ **E89 验收**（AUROC/提前量分布/误报率）。
**命题 7（模态路由误差界）**：$\varepsilon'=p_{disp}\varepsilon_{disp}+p_{contact}\varepsilon_{contact}$，$\varepsilon_{disp}\approx0.23$、$\varepsilon_{contact}\approx0.40$（FailBench 上界口径）→ 只对位移类开视觉把综合错误率压向 $p_{disp}$ 主导；接触类退回结构化证据（=v23 现状，无回退损失）。→ **E90 验收**（分事件类型对照）。
**命题 8（在场先行量）**：期望节省 ≈ $\rho\Delta t_{hand}\times$撞倒单位损失 − 误检 park 成本（≤1s 有上界）→ 风险不对称，故「只调制不否决」。→ **E91 验收**。
**命题 9（个性化 episode 内闭环）**：I64（训练侧见人）+I66（部署侧识人此刻）+I58 档案（识物）共享 $\rho/\hat\pi_h$/档案三状态，边际算力 ≈10ms 级；φ_EPHEMERAL 保证不与评测公平性冲突。→ **E92/E87 验收**。
**命题 1′–5′**：继承 v23（yield +3.0 分/任务数值例、事件触发预算、换序条件收益、guard 合规相容、I62 增量分解）——数值与验收门不变。

**已知假设与局限**：(a) teaser 数值=随机生成（官方自标注）；(b) $P_{int}/P_{avoid}/\Delta t_{hand}$ 待实测；(c) 探针跨任务泛化未证实（E89 门）；(d) FailBench 的 0.77/0.60 为其 14 源基准上的分布，直接外推到本赛事 patch 域有偏（方向性使用）；(e) 计分序未知（φ_ORDER 关闭）；(f) 手册不可得。

## 7. 复杂度汇总

| 环节 | 复杂度 | 预算（目标） |
|---|---|---|
| I65 探针 h_t | 线性探针/注意力统计 O(块内) | <1ms/块；失败预测头前向 <1ms |
| I65 训练（离线） | 成败标注回放 ~1k eps | A100 小时级（与 I59 共用） |
| I66 手检测 | 隔块运行，480×640 | 均摊 ~2.5–5ms（并入块间 12–15ms 预算） |
| I66 风险场/画像 | O(手数×目标数) ≤2×4 | 微秒级；后验更新 O(10 类) |
| I62′ patch 打包 | ≤4 张 240×320 裁剪 | <5ms（事件窗口内） |
| I62′ VLM 窗口 | ≤2 次 × ≤1.5s / episode | ≤3s ≈ 4.6% of 65s（不变） |
| retrace | 回溯 K_r 步指令重放 | <1ms；重试时间计入 R(t) |
| guard/yield/grasp-band（继承） | O(K)/O(\|O_t\|) | 不变（guard 阈值多一次乘法） |

## 8. 规格契约（继承 U19–v23；新增 4 条 + 改写 2 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_COMPOSE/φ_TRUST/φ_FORGET/φ_OOD/φ_INST/φ_VERIFY/φ_REENTRY/φ_LAT/φ_ISOLATE/φ_REQ/φ_EVLOG/φ_ARB/φ_EVENT/φ_GUARD/φ_YIELD/φ_ORDER | 继承 v23 §8 | 语义不变 |
| φ_GUARD（改写） | $\square(\|\Delta p\|\le v_{max}(\rho_t)\Delta,\ v_{max}(\rho_t)=v_{max}/(1+\kappa\rho_t)\ \text{单调不增于}\rho)$ | guard 阈值受风险场调制，仍只收缩不放大 |
| φ_EVENT（改写） | $\square(N_{ARB}\le2\wedge T_{ARB}\le3s\wedge\text{timeout}\to\text{continue}\wedge h_t\text{ 硬触发同受 }N_{ARB}\text{ 约束})$ | 探针硬触发与物证事件共享配额 |
| φ_MODAL（新增） | $\square(\text{type}(e)\notin\text{DISPLACEMENT}\Rightarrow \text{patches}(e)=\emptyset)$ | 接触/对准类事件视觉证据不入 prompt（FailBench 校准） |
| φ_PROBE（新增） | $\square(h_t>\theta_{soft}\Rightarrow\text{只调制 guard/采样};\ h_t>\theta_{hard}\Rightarrow\text{须持续 }n_h\text{ 块且配额可用方触发})$ | 分级响应，软触发零预算成本 |
| φ_PRESENCE（新增） | $\square(\rho_t\Rightarrow\text{只调制 }v_{max}/\delta_y/park\text{，不否决动作})$ | 在场风险只调制不否决 |
| φ_EPHEMERAL（新增） | $\square(\text{reset}()\Rightarrow \hat\pi_h=\pi_0\wedge\rho=0\wedge\text{实例档案}=\emptyset)$ | 禁止跨 episode 携带任何自适应状态 |

## 9. 实验设计 E-U24（E89–E93 新增；E79–E88 开放项继续有效）

| 门 | 指标 | 阈值 |
|---|---|---|
| E89 | I65 探针质量：E73 干扰集+自采回放上的 AUROC、相对物证带跳变的报警提前量 Δt 分布、误报率（分监督源 a/b/c 报告） | AUROC ≥0.75；Δt 中位数 ≥0.5s；误报率 ≤5%（软触发路径）；不达标→探针关闭 |
| E90 | I62′ 模态路由：位移类/接触类事件分别的仲裁正确率（视觉证据 on/off 对照），回放口径 | 位移类 on −off ≥5pp；接触类 on≈off（路由生效判据=接触类不劣化） |
| E91 | I66 在场门控：手检测 P/R（示例视频+真机），ρ 门控启用前后撞倒率/park 误触发 | 撞倒率 −20%（相对）；误 park ≤2% |
| E92 | 对手画像：剩余干扰类型的 episode 内预测准确率（top-1/top-2） | top-2 ≥60%（相对 π_0 基线提升） |
| E93 | retrace：有/无 #0 原语的恢复成功率与时间成本（短期扰动型失败子集） | 该子集恢复成功率 +10pp（相对）；无谓 retrace ≤2 次/episode |
| E79–E88 | 继承 v23（LLM 仲裁/事件层合规/guard/yield/换序/自博弈/grasp-band/LLM 时延/π_v 复测/T_cap 实测） | 阈值不变 |

**评测方法学**：继承（自建评测复现官方协议）；E89 的成败标注来自 E73 干扰集回放 + 官方示例视频 + 真机自采；E90 的分类金标人工标注 100 事件。

## 10. 风险登记（R127–R131 新增；R119–R126 继承）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R127 VLM 视觉证据在接触类事件近随机（FailBench） | 错误仲裁、掉分 | 中 | φ_MODAL 类型路由强制；patch 只佐证不唯一依据；E90 门 |
| R128 探针误报/跨任务不泛化 | 频繁软触发→guard 过紧拖慢；硬触发浪费配额 | 中 | 分级响应（软触发零预算成本）+EMA+任务簇校准；E89 不达标整体关闭（退回 v23，不劣化） |
| R129 手检测误检（衣物/自臂）/漏检 | 误 park 耗预算 / 先行量失效 | 中 | 自臂掩膜+置信门；ρ 只调制不否决；漏检=现状反应式 |
| R130 画像后验过拟合到自建干扰分布 | 决策偏置 | 中 | π_0 只来自官方预案；更新仅限本 episode；φ_EPHEMERAL |
| R131 探针训练数据量不足 | AUROC 不达标→器官 D 关闭 | 中 | 先跑免训练注意力统计（a 路线）验证信号存在性，再决定是否投入 (b)/(c) |
| R119–R126 | 继承 v23 | — | 继承缓解措施（含 teaser 性质、计分序、手册不可得、yield 误触发等） |

## 11. 数据与任务事实底稿（2026-12-14 增量更新）

### 11.1 任务元数据增量

- **hang_the_cup（新核验）**【S31】：difficulty=容易；score_steps=抓住杯把 50 / 挂到杯架标记位置 50；generalization：unseen_object_3=缺少红色杯子和塑料架子、human_1_note=**杯子向后**、human_4_note=**杯子向右**。→ **映射纪律**：human_1/human_4 并非总对应两个不同对象/部位（对比 plug_in_ethernet 的「网线/插口」），I64 编译必须逐任务处理；「方向类」干扰（向后/向右）属 4 向位姿扰动，画像先验按方向编码。
- 其余 31 任务元数据：plug_in_ethernet 已核验（v23）；另 30 个待批量核验（不阻塞主线，I64 编译前完成）。

### 11.2 官方渠道复抓结论（无事实修正）

- 官网挑战页【S1】：32 任务/32000 eps/169h/提交流程——与 v23 一致。
- 榜单 JSON【S2】：8 模型（MolmoAct2 29.7 / WALL-OSS-0.5 28.5 / DreamZero 27.9 / Spirit-v1.5 25.9 / DM0 23.5 / PI-0.5 22.8 / GigaBrain-0 22.6 / GR00T N1.5 20.5），specialist 仍空数组——任务级统计继承 v23 §11.2（23.2–66.9s、插入带最低、持握-扰动方差最大）。
- 提交 README【S4】：v2 接口（obs 帧偏移堆叠/image_resize/control_space 互斥/N 端口自 8765/§6 时延与动作统计）——零力觉结论不变。
- HF collection【S5】：lastUpdated 2026-09-11、32 个数据集、4 路相机命名确认。
- 提交仓库【S32】：pushed_at=2026-08-21（version 2），6 forks——公开 fork 面未扩大。

## 12. 来源与检索日期（全部 2026-12-14 实抓；标注获取通道与核验级别）

| # | 来源 | 链接 | 性质/通道 |
|---|---|---|---|
| S1 | 官网挑战赛页（复抓一致） | https://unibot.unitree.com/challenges.html | 官方；webfetch 成功 |
| S2 | 榜单数据（复抓一致，8×32 全量） | https://unibot.unitree.com/leaderboard_data.json | 官方 teaser；webfetch 成功 |
| S4 | 提交模板 README（复抓一致） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 官方 |
| S5 | HF collection API（lastUpdated 2026-09-11、32 数据集） | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset | 官方数据集 |
| S18 | arXiv "UniBot" 检索（仍仅 2611.35851 金融误命中） | https://export.arxiv.org/api/query?search_query=all:%22UniBot%22 | 检索记录 |
| S31 | hang_the_cup 任务元数据（新核验） | https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json?v=2026-07 | 官方；webfetch 成功 |
| S32 | unibot_submission 仓库动态（pushed_at 2026-08-21） | https://api.github.com/repos/unitreerobotics/unibot_submission | 官方仓库；GitHub API |
| S21 | TRACE（摘要级） | https://arxiv.org/abs/2612.06941 | 学术（arXiv API） |
| S22 | Backtrack（摘要级） | https://arxiv.org/abs/2610.32941 | 学术（含摘要） |
| S23 | Progress Probes P²（摘要级） | https://arxiv.org/abs/2610.31613 | 学术（含摘要） |
| S24 | FailBench（摘要级） | https://arxiv.org/abs/2609.03611 | 学术（含摘要） |
| S25 | TouchMeter（摘要级） | https://arxiv.org/abs/2612.17163 | 学术（含摘要） |
| S26 | VLA-Tug / Calibrated Latent Probing（摘要级） | https://arxiv.org/abs/2611.08425 | 学术（含摘要） |
| S27 | Pass-Critic（摘要级） | https://arxiv.org/abs/2612.05317 | 学术（含摘要） |
| S28 | PreFlight（摘要级） | https://arxiv.org/abs/2612.12919 | 学术（含摘要） |
| S29 | EXPLORE / Test-Time RL for VLA（摘要级） | https://arxiv.org/abs/2612.12304 | 学术（含摘要） |
| S30 | RoboBRIDGE（题名级） | https://arxiv.org/abs/2607.27881 | 学术（题名+ID） |
| S20 | U23 继承来源（v23 的 S1–S19 / U21–U22 §12–13） | 见 v23 产物区 §12 | 混合 |

（本轮沿用 http→https 跳转教训：arXiv API 一律 https 直连；v23 其余来源复抓一致，未列出处不重复。）

## 13. 最值得押注

**I65 策略内失效感知 + I62′ 模态路由仲裁（作为一对出现）**：把基座 VLA 自身当作第 5 路传感器——免训练注意力统计起步（探针级成本、失败预测头 ≤0.9% 参数封顶），让「策略感觉不对」比「物体已动」提前半个块报警；再让 VLM 只在它被证明可靠的事件类型（位移/持有类，FailBench 0.77 带）上看图、在接触类闭眼走结构化证据——三个月内 TRACE/Backtrack/P²/VLA-Tug/FailBench 五篇同时给齐了可行性证据与能力边界，而 teaser 8 模型与公开 fork 在两条机制上可核验地全部空白；先骨架后器官的次序不变（I57+I58 驱动 I53 重入仍是主收益），I65/I62′ 是在 65s 预算与 N 端口约束下「多模态大模型」唯一既便宜又诚实的进入方式。
<!-- ARTIFACT:END -->
