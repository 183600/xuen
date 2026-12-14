# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区\",\"产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- IDEA:START -->
# 想法区 · U22（灵感词：人机协作 / 力矩控制 / 大语言模型）

> 灵感驱动研究循环 · U22（2026-12-14）
>
> **直觉驱动**：看一个人类协作者怎么帮你插网线——他手上的力觉告诉他「碰到了」，他的语言告诉你「我帮你扶着插口」，你们共享的任务语义让他在你插好之后不再碰网线、在你被人拔掉插头之后知道该重插而不是继续拧。UniBot 把这三条协作信道**全部拿走**：本轮复抓确认提交接口 12 个观测键全部是图像/位置/位姿/单一语言指令、8 个动作键全部是目标位置——**没有力、没有力矩、没有电流**；`observation.language` 是一个全程不变的字符串，**没有对话**；干扰者**不说话**，其行为只存在于赛前的 `human_1_note / human_4_note` 文字预案里。于是本轮的问题是：**能不能用「4 路 RGB + 关节位置 + 一个永不进入 30Hz 回路的 LLM」，把这条被拿走的协作信道重建出来？**
>
> 三个灵感词恰好是三个器官：**人机协作**给回路——感知人→推断影响→自适应（turn-taking：让手、让路、让步）；**力矩控制**给接触的语言——没有力传感器，就把「力」变成可合成的柔顺行为与可学习的代理量；**大语言模型**给语义引擎——把任务文档与物证日志编译成决策，但**只在事件时刻被唤醒**（v22 物证层的关系带跳变就是天然触发器）。与 U21/v22 的关系：重入状态机（I53）、实例物证（I58）、双速运行时（I60）骨架原样保留；本轮装上三样新器官（仲裁器、柔顺层、干扰自博弈），并修正 v22 的两处事实错误（任务时长范围、超时上限推断）——修剪先于新增。

---

## 0. 本轮新证据（2026-12-14 实抓，链接见产物区 §12）

1. **接口无力觉（复抓确认，README 未变）**：§2 观测目录（4 路 RGB 480×640 + 双臂 7 维 + 双 EEF 6 维 + 夹爪 1 维 + 下身 15 维 + language）与 §3 动作目录（夹爪目标开度 + `action.pivot` 7 维 + joint/ee 互斥二选一）**无任何 effort/torque/current 通道**；§6 只采集逐步响应时延及其波动、返回动作的统计规律性。→「力矩控制」只能以**合成柔顺**形态进入（作用于位置指令的后处理），而非请求底层阻抗。
2. **数据集也无力觉（本轮字段级新核验，此前从未查过）**：HF collection `unitreerobotics/unibot-v1-challenge-dataset`（2026-09-11 更新；LeRobot 格式，robotType=Unitree G1，30fps，4 路相机含 rectified `head_stereo_left/right`）中 G1_Dex1_HangCup 的 parquet 特征全列（datasets-server API）：state 侧全部为位置/位姿（含 `state_d435` 6 维、legs 6 维×2、waist 3 维、`recomputed_ee_valid` int8），action 侧含 `pivot`(7)、`gripper_controls`(4)、`base_command`(4)、`action_d435`(6)——**零 effort/current/force 字段**。→ 力代理只能来自几何先验/跨模态蒸馏/仿真，不能来自遥操作数据本身。
3. **本体有力矩、赛事不给用**：unitree_sdk2 存在 `example/g1/low_level` 例程与 go2 idl 的 `LowCmd_/LowState_` 消息（本轮核验目录与文件名；tau/kp/kd 逐字段见官方开发者文档，未逐字核验处已标注）。**本体是力矩机，接口是位置机**——柔顺必须在动作块上合成。
4. **榜单明细修订 v22 两处事实**（本轮首次拿到 8 模型 × 32 任务全量明细，手工核算）：
   - v22 写「8×32 任务时长全部落在 49.7–66.9s」**不准确**：任务级时长实际范围 **23.2–66.9s**（最短 WALL-OSS·Stack Bowls 23.2s）；
   - v22 推断「上限 ~60s」修订为 **~67s**：>60s 仅 16/256（6.3%），最大 66.93s（DreamZero·Syringe Water）；63–67s 聚集 8 例（63.0/63.1/63.4/64.2/64.3/64.9/65.8/66.9）、60–63s 8 例、>65s 仅 2 例——更像硬截断在 ~67s。`T_cap` 参数化（默认 65s，测试时段实测校准）。
   - 不变的结论：8 模型平均时长 43.74–45.19s ≫ 训练中位 16.3s，「失败 episode 吃满预算」的推断仍成立。
5. **精细接触与持握失守是两个可分离的失败簇**（榜单核算）：插入/对准带全体最低——Plug In Ethernet 均值 17.7（8 模型最低 PI-0.5 9.2，最高也仅 MolmoAct2 27.5）、Unlock 20.1（GR00T 6.3）、Open Pill Bottle 22.7、Zip Up 23.4；而**同构但无需对准**的 Disconnect Ethernet 均值 26.8（拔比插容易 9pp）。持握-扰动方差极大：Remove Pinned Note 极差 27pp（DM0 13.3 ↔ WALL 40.3）、Hang the Cup Spirit 9.0 ↔ WALL 32.9、Open Pill Bottle Spirit 11.7 ↔ WALL 30.1——**「持握中被拉走怎么反应」是方案间分差最大的单一行为**。
6. **文献带正好补齐三个灵感词的对标物**（arXiv API 实抓，全部 2026-07 之后）：**CompVLA**（2609.23614）"existing VLAs output purely kinematic commands… jointly predicts motion and a stiffness matrix"——柔顺×VLA 是真实痛点，但它需要执行器接受刚度指令（本赛事没有）；**VidForce**（2611.32967）从第三方 RGB 视频估计交互力剖面——力代理的跨模态监督可行；**FORGE**（2611.17142）人形力感知多粒度控制（底层有力觉）；**ReCaP**（2612.17848，3 天前）"embedding LLMs directly in the control loop… ties inference cost linearly to routine steps, whereas compiled Code-as-Policy… is fragile under unexpected mid-episode disturbances"——**LLM 在环的时延-鲁棒两难与本研究判据完全同构**，其解法是可恢复代码，我们的解法是受限决策；**STeP**（2607.18580）把信号时序逻辑规格作为 LLM↔执行接口——需求编译器的形式化背书；**RoboPRO**（2611.26971）扰动韧性基准（评测侧）；**Modeling What Changes**（2609.02046）"只建模变化"的稀疏残差世界模型——干扰检测的表征学版本；**AffectiveVLA**（2611.07712）**就在 Unitree G1 上**做意图门控的人机接触（"intent-gated VLA pipeline deployed on a Unitree G1"）。
7. **UniBot 无学术泄漏**：arXiv 全库 "UniBot" 检索仅命中一篇金融学论文（2611.35851），赛事无公开技术报告——竞品信息仍以官方 teaser + 公开 fork 为限（性质继承 U21 判断）。

## 1. 问题归纳（在 U21/v22 之上新增/改写）

1. **协作语义缺失**：干扰者是一个「不说话的协作者」，其行为类型学（6 类状态反转 + 4 向位姿扰动 + 未见物替换）已完整写在 32 份任务元数据的 `generalization` 字段里；头部方案把它当噪声，应把它当**可编译的对手策略**。
2. **接触失聪**：无任何力觉；插入/对准类末步（权重均值 39.8%）全体落在最低分带；「挤过猛→撞倒目标→该步重来」在位置指令策略里不可感知、也不可恢复。
3. **持握失守**：被拉走时位置策略会**跟拉**（继续朝旧目标走）而不是**让手**（松爪+后退+重抓）；榜单方差证明这是方案间分差最大的行为之一。
4. **规则监督器的长尾**：v22 的 10 类谓词模板对 94 步中的歧义少数（形变、复合动词）会失配；证据矛盾/多步同时 undone/预算耗尽时的取舍超出规则能力——需要**只在长尾时刻工作**的语义推理器。
5. **训练侧无人**：33k episodes 全部是无干扰专家演示；策略从未见过干扰者。鲁棒性只能靠两条腿：(a) 干扰脚本的对抗增广（训练侧）、(b) 验证重入（部署侧，v22 已有）。
6. （继承）跨物体泛化、时延合规、teaser 性质、计分序无关性待手册核验（飞书链接需登录，本轮未能抓取）。

## 2. 解法构想（三器官装在 v22 骨架上）

- **器官 A · 事件触发 LLM 仲裁器**：物证层发出「关系带跳变 / unknown 连续 n 块 / 预算告急」事件时，把**证据日志**（关系带序列+时间戳+置信+双相机投票+剩余预算+步骤 DAG 状态）交给 LLM，LLM 在**受限动作空间** $A_{ARB}=\{\text{continue, verify}(s_j), \text{reentry}(s_i), \text{reorder}(\text{next}), \text{yield}, \text{concede}(s_i)\}$ 内提议；规则层持**否决权**（提案必须落在编译器可行集内，否则回退 v22 纯规则行为）。LLM 每 episode ≤2 次、每次 ≤1.5s，等待期执行 park 姿态（保持+夹爪保压），时间计入预算。
- **器官 B · 虚拟柔顺层**：三个纯指令后处理原语——**guard**（接近相逐点速率限制，防撞倒）、**yield**（非转运相被持物被拉走→让手反射：松爪+后退+触发 regrasp）、**grasp-band**（夹爪开度 vs 实例宽度失配 + 视觉形变线索 → firm/slip/lost 质量带，喂给验证谓词）。监督来源诚实清单：几何先验（免训练，首发）→ VidForce 式跨模态蒸馏（离线，二期）→ 仿真接触标签（可选）。
- **器官 C · 干扰者自博弈**：LLM 把 32 任务的文字预案编译成**可执行干扰脚本**（对象/时刻分布/类型/幅度），只允许官方列出的 10 类、不发明新干扰；注入到自建评测台/仿真中对抗训练恢复技能库（v22 I54 的恢复片段从「专家失误自恢复」扩为「对抗注入-恢复」），同时自动化 v22 的 E73 干扰集。
- **骨架继承**：I57 编译器（LLM 起草+人工终审不变）、I58 物证（+grasp-band 通道）、I59 需求索引数据（恢复片段供给扩容）、I60 双速运行时（三速化 + `T_cap` 修订 65s 可配置）。

## 3. 形式化定义

**定义 1（干扰者模型）**：动作集 $A_h=\{\text{move}(o,d),\ \text{remove}(o),\ \text{reverse}(r),\ \text{wait}\}$，$d\in\{\text{L,R,U,F}\}\times$幅度带；到达过程为**带不应期的更新过程**（v21 齐次泊松的升级——`human_4_note` 表明每任务干扰有限次且有类型），先验从文字预案编译，在线由物证事件更新 $\hat\lambda_h$。

**定义 2（证据日志）**：$\mathcal E_t=[(t_k,\ s_i,\ \text{band}(r_{k-1}\!\to\! r_k),\ \sigma_{inst},\ \text{双相机投票},\ \text{grasp-band},\ R(t))]$——LLM 仲裁的唯一动态输入（连同静态 spec）。

**定义 3（受限仲裁）**：$\pi_{LLM}:(\mathcal E_t,\ \text{spec},\ R(t))\mapsto a\in A_{ARB}\cap\text{Feasible}(\text{spec})$；可行性由编译器 DAG（前置谓词成立）与时间预算检查给出；规则否决器 $\text{veto}(a)=\mathbb 1[a\notin\text{Feasible}]$；连续两次被否决则本 episode 关闭仲裁（防震荡）。

**定义 4（虚拟柔顺原语）**：
- guard：$\|\Delta p_j\|\leftarrow\min(\|\Delta p_j\|,\ v_{max}\Delta)$ 当 $\text{dist}(\text{gripper}, \text{target inst})<\epsilon_g$（接近相逐点收缩）；
- yield：$\phi_t\ne\text{transport}$ ∧ 夹爪闭合 ∧ $\|\Delta p_{\text{held}}\|>\delta_y$ ∧ $\Delta p_{\text{held}}\cdot\hat v_{cmd}<0$（位移与指令反向）→ 输出[松爪, 后退 $K_y$ 步] 并置 reentry 标志；
- grasp-band：$\text{sign}(q_{open}-w_{inst})$（开度-宽度失配）与视觉形变线索 $c_{def}$ 融合为 $\{\text{firm},\text{slip},\text{lost}\}$。

**定义 5（换序可行性）**：步骤 DAG $G=(S,\prec)$（编译器产出），当前 undone 集 $U$；换序值 $V(\text{reorder})=\sum_{j\in\text{Feasible}\setminus U} w_j P_j^{(\text{余时})}$ 对比卡死值 $V(\text{stuck})=w_i P_i^{\text{retry}}$；保守平价：仅当 $V(\text{reorder})>V(\text{stuck})+\eta$ **且官方确认计分序无关**时启用（feature flag φ_ORDER）。

**定义 6（事件预算）**：$N_{ARB}\le 2$/episode，$T_{ARB}\le 3$s 累计，park 期间时间计入 $R(t)=T_{cap}-t$（$T_{cap}$ 默认 65s，配置化）；LLM 超时/网络失败 → 默认 `continue`（最安全动作）。

**定义 7（时延契约·事件层修订）**：φ_LAT/φ_ISOLATE 原文继承；新增约束：LLM 调用**不得进入 `get_action` 调用路径**（只在块间/事件窗口执行），guard/yield 作为指令后处理零前向开销——§6 的动作统计规律性契约不受损（guard 只收缩指令，异常值率单调不升）。

## 4. 关键推导

**命题 1（让手反射的期望价值）**：设状态反转类任务中「被持物被拉走/拿走」的条件概率 $q$（对 remove/reverse 类预案 $q\approx 0.25\text{–}0.35$），被拉后跟随旧目标的成功率 $P_{follow}\approx 0.05\text{–}0.15$，让手后重抓成功率 $P_{regrasp}\approx 0.5\text{–}0.7$（v22 命题 2 口径），该步权重 $w$，时间成本 $\tau_{yield}+\tau_{regrasp}\approx 5\text{–}10$s：
$$\Delta V \approx q\,w\,(P_{regrasp}-P_{follow}) - \tfrac{\tau}{T_{cap}}\cdot\bar w$$
数值例：$q=0.3,\ w=40,\ P_{regrasp}=0.6,\ P_{follow}=0.1,\ \tau=6$s, $\bar w=33$ → $\Delta V\approx 0.3\cdot 40\cdot 0.5-0.09\cdot 33\approx +3.0$ 分/任务（teaser 头部 29.7 的 **+10% 相对**），且上界随 $w$（末步 40–50%）放大。标注：$q,P$ 均为待实测参数（E82 门），推导仅给量级与方向。

**命题 2（事件触发是可行性条件而非优化）**：干扰到达率 $\lambda_h\approx 0.02\text{–}0.05$/s（30/32 任务有干扰；评测 episode ~45s），期望事件数 $\lambda_h T\approx 1\text{–}2$。事件触发：LLM 总开销 $\approx 2\times1.5\text{s}=3$s ≈ 预算 5%。对照：每块 VLM/LLM 监督（块长 8 步=0.27s/块，每次 ≥0.5s）→ **>65% 时间预算，不可行**。ReCaP 摘要中的两难（在环=贵 / 编译=脆）在本赛事预算下只剩一种解：**事件触发 + 编译谓词兜底**。

**命题 3（换序的收益与前提）**：plug_in_ethernet（30/30/40）：设「抓住网线」被卡（网线被移开，重找 $\tau_r\approx10$s 且 $P_{redo}\approx0.5$），换序先取「抓住网口」（$w_2=30$，$P_2\approx\pi_0\approx0.5$）再回头：保守增益 $\approx w_2P_2(1-P_{\text{stuck}\le\text{timeout}})\approx 30\cdot0.5\cdot0.7\approx+10$ 分。**前提：官方计分序无关**（待手册核验）——若序相关，该原语收益归零，器官 A 退化为 {verify, reentry, concede}（仍保留命题 1/2 的价值）。已设 feature flag（φ_ORDER）。

**命题 4（guard 与合规的相容性）**：guard 逐点收缩 $\|\Delta p\|$ 到 $v_{max}\Delta$，不产生新的高频成分；相对 EEF 增量下表现为速度上限——与 GR00T N1.7 式相对控制（U21 选型）叠加后，动作分布支撑集缩小、离群值单调不升。**官方 §6 采集的动作统计规律性从约束变成收益**。

## 5. 算法框架（部署期三速）

```
30Hz 动作层:  VLA(相对EEF增量, 块长K(c_t)) → guard(v_max|ε_g) → yield门控 → 指令
块间物证层:  I58 实例跟踪(12ms) + 谓词(I57) + 状态机(ζ) + grasp-band → 正常时不出手
事件层:     事件∈{带跳变, unknown×n, 预算告急} → E_t 打包 → LLM(≤1.5s)
            → 提案 a∈A_ARB → veto(spec) → 执行; 等待期 park(保持+夹爪保压)
离线层:     I57 编译器(LLM起草+终审) | I64 干扰脚本 | 力代理蒸馏(二期) | I59 重标注
```

伪代码（仲裁事件处理器）：

```
def on_event(E_t, zeta):
    if zeta.n_arb >= 2 or R(t) < 8: return rule_fallback(zeta)   # 预算保护
    zeta.park()                                                  # 保持+夹爪保压
    a = llm.arbitrate(E_t, spec, R(t), schema=A_ARB)             # ≤1.5s, 超时=continue
    if veto(a, spec): zeta.n_veto += 1; a = rule_fallback(zeta)
    if zeta.n_veto >= 2: zeta.arb_closed = True                  # 防震荡
    zeta.n_arb += 1; return execute(a)
```

## 6. 风险

1. **LLM 幻觉/超时**：受限动作空间 + 规则否决 + 超时默认 continue + 两次否决关闭仲裁；本地 7B 级小模型兜底，外部 API 仅算力富余时用（N 端口并发下每端口独享实例，I55 隔离不变）。
2. **yield 误触发**：转运相正常位移是常态——相位门控 + 「位移方向与指令反向」双重条件（定义 4）；误触发率 E82 验收 ≤2%。
3. **换序被规则禁止**：手册核验前 feature flag 关闭；器官 A 的 verify/reentry/concede 不依赖换序。
4. **干扰脚本失真**：只编译官方 10 类，人工抽验 20%；从不发明官方未列的干扰。
5. **力代理标签弱**：首发只用几何先验（免训练）；VidForce 式蒸馏与仿真标签都是二期，失败不影响 guard/yield（它们不依赖学习）。
6. **teaser 性质**（继承）：全部竞品数值仍是随机生成 teaser；只作方向性线索。
7. **手册不可得**（飞书需登录）：计分序无关性、时长上限等以测试时段实测为准，参数全部配置化。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v23 · COLLAB-ARBITER-COMPLIANCE（创新点清单 v2）

> 本轮主题：**人机协作（干扰者自博弈与让手协议） / 力矩控制（虚拟柔顺层与力代理） / 大语言模型（事件触发仲裁）**
> 检索日期：2026-12-14　|　上轮：v22 · INSTANCED-REQUIREMENT-STATE-MACHINE（I57–I60 / E71–E78 / R112–R118）

---

## 0. 总体方案与上轮取舍

### 0.1 一句话方案

**在 v22 的「需求编译器 + 实例物证 + 重入状态机 + 双速运行时」骨架上，加装三个器官：事件触发 LLM 仲裁器（只在干扰事件/unknown/预算告急时被唤醒，受限动作空间 + 规则否决，每 episode ≤2 次 × ≤1.5s）；虚拟柔顺层（guard 速率限制 / yield 让手反射 / grasp-band 握持质量带，全部作用于位置指令空间、零前向开销）；干扰者自博弈（LLM 把官方 10 类文字预案编译成可执行干扰脚本，训练恢复技能库并自动化干扰评测集）——把「干扰者当噪声」的头部方案无法处理的持握失守与规则长尾，变成可得分点。**

### 0.2 系统架构（三速 + 三器官）

```
┌──────────── 离线（一次性）────────────────────────────────────────────┐
│ I57 需求编译器(LLM起草+人工终审): 94步DAG+权重+谓词+可行性集 Feasible   │
│ I64 干扰脚本编译器: human_1/4_note+unseen → 10类可执行脚本(官方范围)    │
│ I59 需求索引重标注: 步骤边界+恢复片段(专家自恢复 ∪ 对抗注入-恢复)        │
│ (可选二期) 力代理蒸馏: VidForce式跨模态/仿真接触标签 → grasp-band       │
└──────────────────────────────────────────────────────────────────────┘
┌──────────── 部署期（4路RGB+本体+语言，30Hz，N端口）────────────────────┐
│ 30Hz 动作层:  基座VLA(相对EEF增量, K(c_t)) → I63 guard → yield门控     │
│ 块间物证层:  I58 实例跟踪(12ms)+谓词+ζ状态机+grasp-band（≤15ms 预算）   │
│ 事件层:     {带跳变, unknown×n, 预算告急} → E_t → I62 LLM(≤1.5s,≤2次)  │
│             提案∈A_ARB → veto(Feasible∩R(t)) → 执行; 等待期 park 姿态   │
│ V=undone → I54 恢复技能库(U20 LoRA) → 重入 s_î；R(t)=T_cap−t (65s配置) │
│ N 端口确定性服务（φ_LAT/φ_ISOLATE 继承 U21 I55）                        │
└──────────────────────────────────────────────────────────────────────┘
```

### 0.3 对 v22（及其继承的 U21/U20 资产）的继承、升级、修正与修剪

| 上轮资产 | 本轮决定 | 理由 |
|---|---|---|
| I57 需求编译器 | **保留，升级** | LLM 起草（人工终审 φ_REQ 不变）；谓词模板 10 类 → 12 类（补形变/复合动词）；新增「可行性集 Feasible(spec)」作为仲裁否决器输入 |
| I58 实例物证跟踪 | **保留，升级** | +grasp-band 通道（开度-宽度失配+形变线索）；物证层消费者从谓词扩展到 guard/yield |
| I59 需求索引数据 | **保留** | 恢复片段供给从「专家失误自恢复」扩展为「对抗注入-恢复」（I64 供给）；步骤平衡采样与原语共享结论不变 |
| I60 双速运行时 | **保留，改写为三速** | 新增事件层；**事实修正 1**：`T_cap` 由 60s 改为可配置、默认 65s（新证据：63–67s 聚集、最大 66.93s，见 §11.2）；**事实修正 2**：v22「8×32 任务时长全部落在 49.7–66.9s」不准确，实际 23.2–66.9s |
| I53 重入状态机 / I54 恢复技能库（U20） | **保留为骨架** | 收益结构（末步权重 39.8%）不变；yield 反射成为 regrasp 的新触发器 |
| I55 时延契约 | **保留+新增事件层条款** | LLM 不进 `get_action` 路径；guard 单调降低动作异常值率（§6 从约束变收益） |
| U21 I51 特权几何蒸馏 | **维持降级（离线工具+可选精化）** | 与 v22 一致；本轮力代理首发走免训练几何先验，不依赖它 |
| U21 I52 接触相 | **保留（实例化）** | grasp-band 并入其输出；毫米级对准残差仍为可选精化 |
| U21 pivot 主动扫视 | **维持兜底** | 仅「实例丢失 >3 块」时触发，不变 |
| v22 命题 2 的时长参数 | **修正重算** | 见 §6 命题 2'；收益结论方向不变、数值略升（预算更宽） |
| 修剪 | v22 的固定 60s 预算叙事 → 参数化 `T_cap`；「10 类谓词全覆盖」表述 → 「12 类 + 歧义步人工映射」 | 诚实性修剪 |

---

## 1. I62 Event-Triggered LLM Arbiter 事件触发 LLM 仲裁器 ★ 新增（大语言模型落点）

**动机**：v22 的纯规则监督器在两类场景失能：(a) **证据长尾**——94 步中形变（fold_towel）与复合动词步的谓词会失配，双相机投票矛盾时规则无法取舍；(b) **全局取舍**——多步同时 undone、预算耗尽时「救哪步/弃哪步」是语义决策。头部方案把语言压成一个静态字符串喂给 VLA；π0.5 式高层推理在主干内**每推理周期**发生（teaser 均值时长 43.9s 的构成里，这类开销与 6–38s 的训练 episode 分布严重不匹配）。本赛事 30/32 任务有人为干扰、期望事件数仅 1–2 次/episode——**事件触发是唯一同时满足鲁棒与时延两难的粒度**（ReCaP 2612.17848 摘要明确陈述了同一两难，其解法是可恢复代码；本方案用受限决策，因为代码执行环境在 N 端口评测机上风险更高）。

**形式化**：
- 触发器：$\text{trig}_t=\mathbb 1[\text{band}(r_t)\ne\text{band}(r_{t-1})] \lor \mathbb 1[\mathcal V=\text{unknown 连续 } n_u\text{ 块}] \lor \mathbb 1[R(t)<B_{low}]$；
- 输入：$\mathcal E_t$（定义 2）+ 静态 spec（步骤 DAG、权重、谓词语义、干扰预案）+ $R(t)$；
- 输出：JSON schema 约束的 $a\in A_{ARB}=\{\text{continue, verify}(s_j), \text{reentry}(s_i), \text{reorder}(\text{next}), \text{yield}, \text{concede}(s_i)\}$，附一句理由（入日志）；
- 否决器：$\text{veto}(a)=\mathbb 1[a\notin\text{Feasible(spec)}]\lor\mathbb 1[\text{cost}(a)>R(t)]$；两次否决 → 本 episode 关闭仲裁；
- 超时/失败：默认 `continue`；等待期 park（保持位置+夹爪保压），时间计入 $R(t)$。

**伪代码**：
```
# 离线一次性
spec      = compile(tasks_json)                    # v22 I57
feasible  = {s: preconditions(s) for s in spec.steps}
# 在线事件窗口（不占用 get_action 路径）
prompt = f"你是机器人监督器。证据:{E_t} 规格:{spec.summary} 剩余预算:{R(t)}s.
        只能从 {A_ARB} 中选择且必须满足可行性:{feasible}. 输出 JSON."
a = llm(prompt, schema=ARB_SCHEMA, timeout=1.5, fallback="continue")
if veto(a): a = rule_fallback(zeta)              # v22 规则层兜底
```

**与现有方案的差异**：ReCaP（2612.17848）按需恢复但生成**代码**（需执行环境与恢复点管理）；STeP（2607.18580）用 STL 规格但规格来自自然语言指令（本方案规格来自官方机读 `score_steps`，94 步带分值）；RoboJev/RoboProgress/SAVER（v22 §5）为学习式评分/VLM 前向（秒级、需训练数据）；π0.5（2504.16054）语言推理内嵌主干。本方案：**决策粒度=事件、动作空间=受限枚举、接地=官方分值、安全=规则否决+默认 continue、开销=≤3s/episode**。可核验空白：teaser 8 模型与公开 fork（caiyueliang/khanhthanhdev 等）无任何等价机制（继承 U21/v22 复核结论，2026-12-14 复查未变）。
**技术可行性**：7B 级本地模型 JSON 模式输出 1.5s 内可达；prompt 全部为结构化摘要（无图像）；LLM 不感知 30Hz 回路，故不影响 φ_LAT。
**所需资源**：单卡并发 N 实例（每端口一份，I55 隔离）；若无算力则退化为纯规则（系统仍成立）。
**落地步骤**：(1) 定义 ARB_SCHEMA 与否决器单测（20 个构造案例）；(2) 用 v22 E73 干扰集回放物证日志，离线评测 LLM 决策 vs 规则决策；(3) 接入事件层与 park 姿态，压测时延；(4) feature flag φ_ORDER 控制换序原语。
**风险**：LLM 幻觉（否决器+默认 continue+两次关闭）；本地模型质量不足（离线评测 E79 不达标则不启用，纯规则仍可交付）。

## 2. I63 Virtual Compliance Layer & Force Proxy 虚拟柔顺层与力代理 ★ 新增（力矩控制落点）

**动机**：接口与数据集**双双无力觉**（本轮字段级核验：obs 目录 12 键、parquet 全部 state/action 特征均无 effort/current/force）。但榜单显示精细接触与持握失守正是两个最低分/最大方差带（§11.2）：插入类末步 39.8% 权重全在 17–23 分带；「持握中被拉走」的方案间极差达 24–27pp。本体是力矩机（G1 SDK low_level 例程存在）、接口是位置机——**柔顺必须在指令空间合成**。CompVLA（2609.23614）证明「VLA 联合输出运动+刚度」是真实方向，但其执行器需接受刚度指令；本赛事没有，因此做**指令后处理的弱化版**：guard/yield/grasp-band 三原语，零前向开销、免训练首发。

**形式化与伪代码**：
```
# guard：接近相速率限制（对动作块逐点后处理，O(K) <0.1ms）
for j in range(K):
    if dist(inst_gripper, inst_target) < eps_g:
        v = clip(v[j], vmax_guard*delta)         # 只收缩不放大
# yield：让手反射（相位门控+方向一致性双条件）
if phase != TRANSPORT and gripper_closed and |d_held| > delta_y \
   and dot(d_held, v_cmd_hat) < 0:
    emit([gripper_open, back_off(K_y)]); raise REENTRY(s_cur)
# grasp-band：免训练力代理（并入物证层 12ms 预算）
b_g = fuse(sign(q_open - w_inst), c_def(deformation_cue))   # firm/slip/lost
V(s_i) = Phi_v(r_t) AND (b_g != lost)          # 谓词加握持质量门
```

**力代理监督的诚实清单**（数据集无力觉 → 三条路线按成本排序）：
1. **几何先验（首发，免训练）**：实例宽度（I58 掩膜）vs 夹爪开度（obs）失配 + 腕部图像形变线索（软物体）→ 质量带；阈值在 5 个官方示例视频上标定（E85）。
2. **VidForce 式跨模态蒸馏（二期）**：VidForce（2611.32967）证明从第三方 RGB 估计力剖面可行；用其模型或思想为 33k episodes 离线补力代理标签，蒸馏学生头。
3. **仿真接触标签（可选）**：MuJoCo/Isaac 重放关键片段取接触力；成本高、仅覆盖插入类末步。

**与现有方案的差异**：CompVLA/FORGE（2611.17142）都以**底层力觉/刚度接口**为前提；本方案在纯位置接口上以「视觉实例距离 + 几何先验」合成等效行为，且 guard 单调降低动作异常值率（把官方 §6 的统计规律性采集从合规负担变成展示收益）。
**技术可行性**：guard/yield 是纯指令后处理（<0.1ms）；grasp-band 复用 I58 输出（<1ms）；三者均不增加任何模型前向。
**所需资源**：无新算力；标注量 = 5 任务示例视频 + 阈值网格搜索。
**落地步骤**：(1) 在官方示例视频上标定 eps_g/delta_y/质量带阈值；(2) guard+yield 接入动作后处理链（run_server 模板内）；(3) grasp-band 并入谓词与 ζ 状态机；(4) E81/E82/E85 消融验收。
**风险**：yield 误触发（转运相正常位移）→ 相位+方向双门控（定义 4），E82 验收 ≤2%；形变线索对反光/细长物体失效 → 质量带退化为 unknown（不判 lost，继承 v22 unknown 原则）。

## 3. I64 Interference Self-Play Compiler 干扰者自博弈编译器 ★ 新增（人机协作落点）

**动机**：33k episodes 全部为无干扰专家演示——策略从未见过干扰者；部署期的鲁棒性全押在验证重入上。人机协作视角：干扰者行为**有类型学且已公开**（`human_1_note / human_4_note / unseen_object_3`：6 类状态反转——拿走/拔/拧回/拉开/翻开/移开，+4 向位姿扰动，+未见物替换）。RoboPRO（2611.26971）把「扰动韧性」做成基准（评测侧）；AutoEval（2503.24278）注入扰动做评测——**都没把它做成训练信号**。把官方文字预案编译成可执行对抗脚本，是对抗增广最便宜且最不会跑偏的来源。

**形式化**：
- 脚本 $\sigma=(o, \text{type}\in A_h, \text{time}\sim\text{Renewal}(\hat\lambda_h, \text{不应期}), \text{amp})$；类型与幅度带从 `generalization` 字段编译，**不发明官方未列的干扰**；
- 注入点三选一（成本升序）：(α) 自建评测台人工/脚本执行（真机对抗，最真实）；(β) 仿真中按脚本驱动被扰动物体（恢复技能训练主通道）；(γ) 回放视频上的生成式物体位移增广（重，暂缓）；
- 产物：恢复片段库扩容（对抗注入-恢复轨迹，供 I54 LoRA 训练）+ E73 干扰集自动化版本 + $\hat\lambda_h$ 先验表（喂 I62/I60 预算）。

**与现有方案的差异**：RoboPRO/AutoEval 只做评测；SAVER 用成功示范库诊断异常（学习所得）；本方案监督源=官方预案文本（零歧义）+ 编译=LLM 一次性 + 人工抽验 20%。
**技术可行性**：32 任务 × 2–3 类干扰 ≈ 80 个脚本模板；β 通道需仿真资产（G1 桌面场景已有开源 MuJoCo 模型可改造）。
**所需资源**：LLM 编译一次性；仿真训练算力与 v22 I59/I54 共用。
**落地步骤**：(1) 编译 32 任务脚本并人工抽验（E84 前置）；(2) β 通道在 6 个高末步权重任务（zip_up/unlock/open_pill_bottle/plug_in_ethernet/syringe_water/fold_towel）先跑通；(3) 对抗-恢复片段 ≥2k 条入库 I54；(4) E84 对照实验。
**风险**：脚本分布与真人干扰分布偏移 → 只用官方 10 类 + 幅度/时刻随机化 + 干净数据混训（防过拟合到脚本）；仿真-真机恢复技能迁移不确定 → 恢复技能以「策略提示/子目标」形式迁移而非直接动作（继承 U20 SkillBank 的组合接口）。

## 4. v22 清单修订（逐条改写点）

- **I57**：编译流程加「LLM 起草 → 单元测试（每谓词 3 正 2 反例）→ 人工终审」；谓词模板 10 → 12 类（+形变序数类、+复合动词类）；输出新增 `Feasible(spec)` 可行性集（供 I62 否决器）。
- **I58**：新增 grasp-band 通道（I63）；物证日志 $\mathcal E_t$ 增加「双相机投票 + 质量带」字段（供 I62）；π_v≈0.93（双通道）结论继承，新增 E85/E87 复测。
- **I59**：恢复片段来源扩展（I64 对抗注入）；其余（步骤平衡采样、原语共享、末步饥饿验证）不变。
- **I60**：三速化（30Hz / 块间 12ms / 事件层 ≤1.5s×≤2 次）；`T_cap` 60→65s 可配置（§11.2 修正）；park 姿态入预算；φ_LAT 新增「事件层不进 get_action 路径」条款。命题 2 数值以 $T_{cap}=65$s 重算：$n_{max}(t)\ge 2$ 对 $t\le 45$s 成立（v22 为 $t\le40$s）——重入容量**更大**。

## 5. 竞品与文献矩阵（2026-12-14 更新）

### 5.1 teaser 8 模型 × 本轮三器官透镜（可核验空白）

| 模型（teaser 名次/sr） | LLM 事件仲裁 | 位置空间柔顺 | 干扰对抗训练 |
|---|---|---|---|
| MolmoAct2（1/29.7） | 无公开证据（depth-token 为像素几何，U21 已核验 README） | 无 | 无 |
| WALL-OSS-0.5（2/28.5） | 无公开材料 | 无 | 无 |
| DreamZero（3/27.9） | 无（世界模型+DiT caching） | 无 | 无 |
| Spirit-v1.5（4/25.9） | 无 | 无（60 步开环块=陈旧暴露最大） | 无 |
| DM0（5/23.5） | 无公开材料 | 无 | 无 |
| PI-0.5（6/22.8） | 语言推理在主干内（非事件触发、非计分接地） | 无 | 无 |
| GigaBrain-0（7/22.6） | 无公开材料 | 无 | 无 |
| GR00T N1.5（8/20.5） | 无（双系统 System2 为 VLM 常驻） | 无 | 无 |

（依据：U21/v22 对公开 README 的复核 + 本轮 arXiv 检索无 UniBot 相关论文【S18】；性质继承「teaser=随机生成」判断，空白论证限于公开材料可核验范围。）

### 5.2 新文献诚实差异矩阵（全部 2026-12-14 arXiv API 实抓）

| 工作 | ID/日期 | 核心机制 | 与本方案（I62/I63/I64）的差异 |
|---|---|---|---|
| ReCaP | 2612.17848 / 12-11 | 按需 LLM 恢复（可恢复代码策略） | 其恢复=生成代码（需执行环境）；本方案=受限枚举决策+规则否决+官方计分接地 |
| STeP | 2607.18580 / 07-20 | STL 规格作为 LLM↔执行接口 | 其规格来自自然语言；本方案来自官方机读 score_steps（带分值权重） |
| CompVLA | 2609.23614 / 09-20 | VLA 联合预测运动+刚度矩阵 | 其需执行器接受刚度指令；本方案在纯位置接口合成柔顺（guard/yield） |
| VidForce | 2611.32967 / 11-24 | 第三方 RGB 视频→力剖面 | 借鉴为二期力代理标签路线；本方案首发免训练几何先验 |
| FORGE | 2611.17142 / 11-12 | 人形力感知多粒度控制 | 其底层有力觉；本方案为无力觉接口的弱化版（视觉实例距离做 guard 阈） |
| RoboPRO | 2611.26971 / 11-20 | 扰动+障碍感知基准 | 其为评测基准；本方案把扰动类型学转为训练时对抗增广（I64） |
| Modeling What Changes | 2609.02046 / 09-02 | 稀疏残差世界模型（变化门控） | 借鉴：I58 关系带跳变=免训练「变化门控」；二期可学习化 |
| AffectiveVLA | 2611.07712 / 11-05 | G1 上意图门控人机接触 | 同本体佐证；其意图门控思想与本研究事件触发器同构 |
| PLAMI | 2612.19034 / 12-11 | 长时程操作高效智能体 | 通用 agent 框架 vs 本方案决策接地于官方分值与时间预算 |
| π0.5 | 2504.16054 / 2025-04-22 | 开放世界泛化 VLA（异构共训） | 其语言推理每周期发生；本方案事件摊销+分值接地（teaser 第 6 名） |
| Harness VLA | 2607.08448 / 07-09 | 冻结 VLA+记忆引导智能体 | 其记忆非官方需求索引；开销模型不同（常驻 agent vs 事件触发） |
| SAVER/RoboProgress/AutoEval | v22 §5 已录 | 继承 | 继承结论：方向被学界确证，teaser 8 模型无等价机制 |

（LabFixer、Agentic Progress Estimation、Lento 等为题名检索命中、ID 未逐条核验，不列入证据。）

## 6. 正确性论证（命题→实验映射；修正重算）

**命题 1'（yield 价值，数值例）**：$q=0.3, w=40, P_{regrasp}=0.6, P_{follow}=0.1, \tau=6$s → $\Delta V\approx+3.0$ 分/任务（teaser 头部 29.7 的 +10% 相对）；持握-方差任务（HangCup/OpenPillBottle/RemovePinnedNote 的 24–27pp 极差）提示 $q$ 与 $P_{follow}$ 的真实值可能更利于本命题。→ **E82/E81 验收**；参数全部实测标注。
**命题 2'（事件触发预算，$T_{cap}=65$s 重算）**：期望事件 1–2 次 × 1.5s ≈ 3–5% 预算；每块式监督 >65% 不可行；$n_{max}(t)\ge 2$ 对 $t\le 45$s 成立（较 v22 放宽 5s）。→ E80/E86 验收。
**命题 3'（换序，条件收益）**：plug_in_ethernet 数值例 +10 分（保守）；**前置条件=官方计分序无关**（φ_ORDER flag；手册不可得时不启用，收益计 0）。→ E83（仅 flag 开启后执行）。
**命题 4'（guard 合规相容）**：指令收缩不升异常值率；p99 增幅 ≤20ms（继承 E78 口径）。→ E80 验收。
**命题 5（I62 相对纯规则的增量下界）**：在 v22 E73 干扰集上，规则监督器对「证据矛盾/多步 undone」类长尾的决策由 LLM 接管；设长尾占事件 15–25%、LLM 决策优于规则 Tie-break 的比例 60%（E79 离线评测实测），则端到端步骤分增量 ≈ 事件类收益（v22 命题 2 的 +10–15 分/任务上界）× 长尾占比 × 60% ≈ **+1.5–2.5 分/任务**——I62 是增量优化器，不是替代品；v22 骨架（I53/I57/I58）承担主收益，三器官在其上叠加。**这一分解是本轮对上轮「押注结构」的修剪结论：先骨架后器官，器官按 E79/E82 验收顺序启用。**

**已知假设与局限**：(a) teaser 全部数值仍为随机生成（官方自标注）；(b) $q/P_{follow}/P_{regrasp}$ 为待实测参数；(c) 计分序无关性未核验（飞书手册需登录，【S7】）；(d) 仿真-真机恢复技能迁移未证实；(e) LLM 本地部署质量依赖 E79 离线评测，不达标则器官 A 不启用（纯规则可交付）。

## 7. 复杂度汇总

| 环节 | 复杂度 | 预算（目标） |
|---|---|---|
| I62 事件层 LLM | ≤2 次 × ≤1.5s / episode | ≤3s（≈4.6% of 65s）；park 期时间计入 R(t) |
| I62 否决器+状态 | O(1) | <0.1ms |
| I63 guard/yield | O(K) 指令逐点后处理 | <0.1ms，零前向 |
| I63 grasp-band | O(\|O_t\|)，\|O_t\|≤4 | <1ms（并入物证层 12ms 预算） |
| I57/I64 编译（离线） | LLM 一次性 + 人工审核 | 1–2 天人工 + 抽验 20% |
| I59/I64 重标注与对抗训练（离线） | 18.3M 帧 × 11ms + 仿真 | A100 2–3 天（与 v22 共用） |
| I54 检索+组合（继承） | O(log\|B\|) | <5ms |
| N 端口服务（继承 I55） | 进程隔离 | p99 ≤200ms/块 |

## 8. 规格契约（继承 U19–v22；新增 5 条 + 改写 2 条）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_COMPOSE / φ_TRUST / φ_FORGET / φ_OOD / φ_INST / φ_VERIFY / φ_REENTRY / φ_LAT / φ_ISOLATE / φ_REQ / φ_EVLOG | 继承原文 | v22 §8 全部保留；φ_LAT 增补：**事件层调用不得进入 get_action 路径** |
| φ_LAT（改写） | $\square(\text{Lat}_{p}(t)\le L_{max}\wedge\text{Jit}\le J_{max}\wedge\text{LLM}\notin\text{action-path})$ | 事件层时间计入 R(t)，不计入步时延 |
| φ_REENTRY（改写） | $\square(\mathcal V(s_i)=\text{undone}\Rightarrow \text{reenter}\lor\text{abort},\ \text{count}\le R_{max},\ R(t)=T_{cap}-t,\ T_{cap}\in[45,70]\text{ 可配置})$ | T_cap 参数化（v22 修正） |
| φ_ARB（新增） | $\square(a_{LLM}\Rightarrow a\in A_{ARB}\cap\text{Feasible(spec)}\ \lor\ \text{veto}\to\text{rule\_fallback})$ | LLM 提案必须过规则否决 |
| φ_EVENT（新增） | $\square(N_{ARB}\le 2\wedge T_{ARB}\le 3\text{s}\wedge\text{timeout}\to\text{continue})$ | 事件预算与安全默认 |
| φ_GUARD（新增） | $\square(\text{dist}<\epsilon_g\Rightarrow \|\Delta p\|\le v_{max}\Delta)$；异常值率单调不升 | guard 不可放大指令 |
| φ_YIELD（新增） | $\square(\text{yield}\Rightarrow \phi_t\ne\text{transport}\wedge \text{gripper\_closed}\wedge \Delta p_{\text{held}}\cdot\hat v_{cmd}<0)$ | 双门控防误触发 |
| φ_ORDER（新增） | $\square(\text{reorder enabled}\Rightarrow \text{manual-confirmed order-free scoring})$ | 换序 feature flag，默认关闭 |

## 9. 实验设计 E-U23（E79–E88；E71–E78 中开放项继续有效）

| 门 | 指标 | 阈值 |
|---|---|---|
| E79 | LLM 仲裁 vs 纯规则：v22 E73 干扰集回放物证日志上的决策质量（步骤分增量、幻觉/否决率） | 步骤分 +5pp（相对，限长尾子集）；否决率 ≤5%；否决后回退无损 |
| E80 | 事件层合规：全程 p50/p99 时延、动作异常值率（guard/yield 启用前后） | p99 增幅 ≤20ms；异常值率 ≤1% 且不高于关闭态 |
| E81 | guard 消融：4 个插入类任务（plug_in_ethernet/plug_charger/syringe_water/arrange_test_tubes）撞倒率与末步成功率 | 撞倒率 −30%（相对）；末步成功率 +5pp（相对） |
| E82 | yield 反射：6 个状态反转任务被拉走情形恢复成功率、误触发率 | 恢复成功率 ≥50%；误触发 ≤2% |
| E83 | 换序：plug_in_ethernet 有/无换序对照（仅 φ_ORDER 开启后） | 任务分 +8 分（绝对）；无谓重入次数不升 |
| E84 | 对抗自博弈：E73 干扰集上对抗增广训练 vs 干净训练（I54 消融） | π_v 不降、π_r +10pp（相对）；挖掘片段 ≥2k |
| E85 | grasp-band 标定：夹爪开度-宽度失配阈值 ROC（firm/slip/lost 三分） | held 判别 AUC ≥0.85；lost 误报 ≤2% |
| E86 | LLM 事件窗口时延：本地 7B JSON 模式 p50/p99、park 时长会计 | p99 ≤1.5s/次；预算会计误差 ≤0.5s |
| E87 | π_v 复测（含 grasp-band 门）：v22 E73 口径 | ≥0.93 维持 |
| E88 | T_cap 实测：测试时段失败 episode 时长分布 → 校准 T_cap | 分布上界与 65±5s 一致性确认 |

**评测方法学**：继承 U21/v22（自建评测复现官方协议：token/N 端口/分步计分；teaser 仅对照）；E79/E84 的干扰集由 I64 脚本自动生成 + 人工抽验 20%。

## 10. 风险登记（R119–R126）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R119 LLM 幻觉/超时污染决策 | 步骤分损失 | 中 | 受限动作空间+φ_ARB 否决+超时默认 continue+两次否决关闭；本地小模型，外部 API 可选 |
| R120 yield 误触发（转运相正常位移） | 无谓松爪掉分 | 中 | 相位+方向双门控（φ_YIELD）；E82 验收；误触发率超标则关闭 yield 只留 regrasp 触发 |
| R121 计分序相关使换序失效 | E83 收益归零 | 中 | φ_ORDER 默认关闭；器官 A 不依赖换序；手册到手先核验 |
| R122 N 端口并发下 LLM 算力/抖动 | φ_LAT 违约 | 中 | 每端口独立实例（I55 隔离）；事件层不进 action 路径；算力不足则器官 A 关闭 |
| R123 对抗脚本失真/过拟合 | 恢复技能迁移差 | 中 | 仅官方 10 类+幅度/时刻随机化+干净数据混训；β 通道先 6 任务验证 |
| R124 力代理标签弱→质量带失准 | 谓词误判 | 中高 | 首发免训练几何先验；band 只做门控不做动作；低置信→unknown（继承 v22 原则） |
| R125 手册不可得→规则假设错误 | 预算/换序失准 | 中 | 参数全部配置化（T_cap/φ_ORDER）；E88 测试时段实测校准 |
| R126 teaser 误导（继承） | 方向误判 | 高 | 所有竞品数值标注 teaser 性质；实验以自建评测为准 |

## 11. 数据与任务事实底稿（2026-12-14 实抓更新）

### 11.1 32 任务清单（本轮自榜单 JSON 核实英文名；难度标签继承 U21）

Hang the Cup / Fruit Basket Collection / Pack the Doll / Fruit Sorting / Disconnect Ethernet / Color Arrangement / Place Photo Frames / Organize Bookshelf / Toolbox Storage / Plug Charger / Pick Out Battery / Unlock / Arrange Test Tubes / Open Pill Bottle / Organize Tools / Fold Towel / Organize Stationery / Pack Bag / Zip Up / Paper Cup Stacking / Clear Plates / Spell robot / Store Racket / Conveyor Food Sorting / Stack Cups / Plug In Ethernet / Stack Bowls / Store Earphones / Pack Phone / Remove Pinned Note / Organize Pencil Case / Syringe Water Transfer（specialist 赛道榜单仍为空数组）。

### 11.2 榜单任务级统计（本轮手工核算自【S2】；性质=随机生成 teaser）

| 指标 | 数值 | 含义 |
|---|---|---|
| 任务级时长范围（8×32=256 值） | 23.2–66.9s | **修正 v22 的「49.7–66.9」** |
| >60s 占比 / >65s 占比 | 16/256（6.3%） / 2/256 | 63–67s 聚集 8 例 → 硬截断推断 ~67s（v22 的 60s 修订） |
| 8 模型平均时长 | 43.74–45.19s | ≫训练中位 16.3s；失败吃满预算推断不变 |
| 插入/对准带均值 | PlugInEthernet 17.7 / Unlock 20.1 / OpenPillBottle 22.7 / ZipUp 23.4 / SyringeWater 24.6 | 最低分带；最好模型也仅 27.5 |
| 同构对照 | DisconnectEthernet 26.8（拔，无对准） | 拔比插易 9pp → 对准是瓶颈非抓取 |
| 持握-扰动方差 | RemovePinnedNote 13.3↔40.3 / HangCup 9.0↔32.9 / OpenPillBottle 11.7↔30.1 | 方案间极差 24–27pp → 持握失守是最大分差行为 |

### 11.3 接口与数据集（本轮复抓/新核验）

- 提交接口（【S4】复抓，与 U21 一致无变化）：`metadata`（control_space=joint/ee 互斥、obs_delta_indices、image_resize、action_chunk_size、token）+ `get_action` + `reset`；N 端口自 8765 起；§6 时延/抖动/动作统计采集。**obs 目录 12 键、action 目录 8 键均无力觉通道**。
- HF collection（【S5】，lastUpdated 2026-09-11）：LeRobot 格式、robotType=Unitree G1、30fps、4 路相机（head_stereo_left/right, wrist_left/right, 640×480, AV1）；示例集 G1_Dex1_HangCup：1043 episodes / 194,564 frames。
- G1_Dex1_HangCup parquet 特征全列（【S5】datasets-server）：state：left/right_arm(7)、left/right_gripper(1)、lower_body(15)、left/right_leg(6)、left/right_ee_pose_gripper_base(6)、state_torso(6)、state_d435(6)、left/right_ee_pose_gripper_torso(6)、waist_state_joint(3)、recomputed_ee_valid(int8)；action：left/right_arm(7)、left/right_gripper(1)、lower_body(15)、pivot(7)、gripper_controls(4)、left/right_leg(6)、base_command(4)、left/right_ee_pose_gripper_base(6)、action_torso(6)、action_d435(6)、left/right_ee_pose_gripper_torso(6)、waist_action_joint(3)。**零 effort/current/force**。
- 任务元数据（【S3】，本轮 WAF 未拦，直抓成功）：plug_in_ethernet：difficulty=中等；score_steps=抓住网线 30 / 抓住网口 30 / 插入 40；generalization：unseen_object_3=不同的网线跟端口、human_1_note=把网线移开、human_4_note=把插口移开；附 5 个官方示例视频。
- G1 SDK（【S6】）：example/g1/{low_level, g1d, dex3, high_level…} 与 idl/go2 的 LowCmd_/LowState_ 存在（目录级核验）；tau/kp/kd 逐字段见官方开发者文档（未逐字核验，标注待查）。
- 参赛手册（【S7】）：飞书链接需登录，本轮未能抓取——计分序无关性、episode 上限、N 值等以手册/测试时段实测为准。

## 12. 来源与检索日期（全部 2026-12-14 实抓；标注获取通道）

| # | 来源 | 链接 | 性质/通道 |
|---|---|---|---|
| S1 | 官网挑战赛页（32 任务/32000 eps/169h/流程） | https://unibot.unitree.com/challenges.html | 官方；webfetch 成功 |
| S2 | 榜单数据（gen_leaderboard.py、8×32 全量明细） | https://unibot.unitree.com/leaderboard_data.json | 官方 teaser；webfetch 成功，curl 3 次均被 WAF 拦（间歇性） |
| S3 | 任务元数据 plug_in_ethernet | https://unibot.unitree.com/tasks_v2/plug_in_ethernet/info.json?v=2026-07 | 官方；webfetch 成功 |
| S4 | 提交模板 README（接口/§6/N 端口，未变） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 官方 |
| S5 | HF collection API + G1_Dex1_HangCup datasets-server info（字段级） | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset · https://datasets-server.huggingface.co/info?dataset=unitreerobotics/G1_Dex1_HangCup | 官方数据集（collection README 页 401 gated，API 可用） |
| S6 | unitree_sdk2 仓库（g1/low_level、idl 目录） | https://github.com/unitreerobotics/unitree_sdk2 | 官方 SDK（GitHub API） |
| S7 | 参赛手册（中/英） | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 官方；**未能抓取（需登录）** |
| S8 | CompVLA | https://arxiv.org/abs/2609.23614 | 学术（arXiv API，含摘要） |
| S9 | VidForce | https://arxiv.org/abs/2611.32967 | 学术（含摘要） |
| S10 | FORGE | https://arxiv.org/abs/2611.17142 | 学术（含摘要） |
| S11 | RoboPRO | https://arxiv.org/abs/2611.26971 | 学术（含摘要） |
| S12 | ReCaP | https://arxiv.org/abs/2612.17848 | 学术（含摘要；2026-12-11 发布） |
| S13 | STeP | https://arxiv.org/abs/2607.18580 | 学术（含摘要） |
| S14 | Modeling What Changes | https://arxiv.org/abs/2609.02046 | 学术（含摘要） |
| S15 | AffectiveVLA | https://arxiv.org/abs/2611.07712 | 学术（含摘要；Unitree G1 本体） |
| S16 | PLAMI | https://arxiv.org/abs/2612.19034 | 学术（题名级） |
| S17 | π0.5 | https://arxiv.org/abs/2504.16054 | 学术（含摘要） |
| S18 | arXiv "UniBot" 检索（无相关论文，仅 2611.35851 金融学误命中） | https://export.arxiv.org/api/query?search_query=all:%22UniBot%22 | 检索记录 |
| S19 | Harness VLA | https://arxiv.org/abs/2607.08448 | 学术（题名+ID） |
| S20 | U22 继承来源（v22 的 S1–S11 / U21 §13） | 见 v22 产物区 §12 | 混合 |

## 13. 最值得押注

**I62 事件触发 LLM 仲裁器（受限动作空间 + 规则否决 + 官方计分接地）**：它是本轮三个灵感词的交汇点（LLM 给决策语义、人机协作给事件定义、力矩/柔顺给它 yield 与 park 两类原语）、直接装在 v22 已有重入骨架上（增量收益 +1.5–2.5 分/任务，风险被否决器与「不达标即关闭」兜底）、且 ReCaP（2026-12-11）刚证明「按需 LLM 恢复」方向成立而 teaser 8 模型与公开 fork 可核验地全都没有等价机制——**先骨架后器官：I57+I58 驱动 I53 重入仍是主收益，I62 是在 60s 预算与 N 端口约束下唯一可行的大模型加入方式。**
<!-- ARTIFACT:END -->
