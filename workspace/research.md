# 玄 · 

> 本文件由 xuen 维护：「想法区","产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 4 轮（灵感词：电池管理 / 视觉问答 / 行为克隆）

> 检索日期：2027-01-01。编号说明：指令称本轮为「第 1 轮」，但状态文件显示已有第 1–3 轮完整遗产（C1–C70：GRASP 粗到细配准 / LACAI 双模判别 / RLSC 调度 / VALC GateCol / UNKNOWN 兜底 / Δ_floor ≥ 0，及 IVAS C65–C70；C71–C73：SMD-IVAS 红队场景生成 / 多任务共享干骨 / AoI 延迟补偿；C74–C76：CERT-IVAS 三证书安全栈——时间碰撞证书 / VLA 语义脆弱度先验 / 预算包络）。按「每轮在前人基础上改进、不推倒重来」铁律，本轮定位为**总第 4 轮**，C 编号续 **C77–C79**，框架名 **CARE-IVAS：自我证书安全栈**（续航证书 / 主动问答证据协议 / 克隆行为信任证书）。Δ_floor ≥ 0 硬底线、100 Hz / 15 ms 快回路、LACAI 双模、RLSC、VALC、C65–C76 全部原样保留。

## 0. 一句话判断

**在 CERT-IVAS 的「世界层三证书」（时间碰撞 / 语义脆弱 / 延迟预算）之上，本轮把证书栈从外向内下沉到系统自身：C77 用单调保守记账 + 双通道电量计 + 滞后闩锁给「兜底动作本身」发续航证书（不能证明够电回家 → 立即返航，堵住全体系唯一不可恢复的失效——滞留）；C78 用 VoI 配额 + 非对称证据门把 C75 的被动语义先验升级为主动问答补证（能让系统变激进的证据通道必须比让系统变保守的通道窄）；C79 用 DAgger 聚合 + 分歧预测 + 信任域把 C76 降级链的终点从「固定停」升级为「带证书的克隆专家行为」——三者复用第 3 轮确立的元规则「不能证明 X，就按 ¬X 处理」与工程模板「大模型异步、小模型在线、校准门控、失效回退」。**

## 1.1 直觉与动机：从「证书世界」到「证书自我」

第 1–3 轮回答了「在哪儿保守、保守多少由谁说了算、证据多旧多保守、安全如何从实测变证书」，但三个隐含假设从未被证明，恰好对应本轮三个灵感词：

1. **兜底动作本身没有证书（对应「电池管理」）**：现有体系的一切兜底——β=1 回退、UNKNOWN 兜底、C74 分级反应、C76 降级链——都隐含假设「系统还有电继续兜底」，但没有一张证书证明这件事。滞留（stranding）是全体系唯一**不可恢复**的失效：碰撞可以避免、延迟可以降级、语义可以置零，电量归零不能回滚；而降级链的终点「原地停」在动态环境里还会滞留耗电、并把自己变成障碍。电池管理的核心洞察与本体系既有原理逐一同构：(a) 库仑计 = **单调保守记账**——不确定度随时间线性增长、标定即重置，正是 C73 AoI 的能量版，于是定义能量证据年龄 AoI_E；(b) weakest cell = **min 聚合**——最弱电芯决定整包证书，与走廊预筛的 min_s TOI_lb 同构；(c) 能量保留 = **预算包络**——C76 把 15 ms 分解为 B_ccd+B_query+B_ctrl+B_slack，C77 把剩余电量分解为 E_RTB+E_rescue+ε_E。真正的新结构只有一条：**能量失效的兜底动作本身耗能**（返航不是「停」，是「继续动」），所以证书必须配不可逆目标的滞后闩锁 + 返航途中每秒滚动重证 + ε_E 分级应急——这是 C76 降级链没有的构造。

2. **被动语义先验不会追问（对应「视觉问答」）**：C75 的 VLA 先验是「被动等关键帧」——看到什么说什么，对高不确定对象（半开的门后是玻璃还是木门？推车上是不是热汤？气球在谁手里？）没有追问能力，只能靠 α4 膨胀硬扛。VQA 的洞察：语义获取可以闭环——**不确定什么就问什么**，而问题本身是可预算的资源（问答与 VLA 校准共享异步线程，需要 VoI 配额 + 反饥饿规则）。但答案是一把双刃剑：回答「安全」会让系统更激进，这正是全体系最忌讳的方向，也是 C74 教训（模型信任型证书是唯一可能错标安全的路径）的直接延伸。设计原则：**非对称证据**——上调（更保守）单门即入；下调（更激进）需七重门（高置信 p_hi、被动 VLA 低值一致、答案新鲜、模板 ECE 合格、双视图不同源、扰动一致性通过、被动低值前提），且下调后仍取双源低值的 max、绝不归零。门失效 → 回退 σ_passive（C75 逐位一致）；C75 门也失效 → 置零（C1–C76 基线）。降级阶梯：C78 主动 → C75 被动 → 0，每一级的失效都恰好落到上一轮的行为。

3. **降级链终点「固定停」在僵局里不够用（对应「行为克隆」）**：C76 的降级链终于「cached 证书 + 强制减速」，最终手段是停。但门口对峙、人群围滞、独木桥场景里，停住本身制造僵局（且滞留耗电，C77 会来敲门）。行为克隆提供第三种终点：从专家（CERT-IVAS 完整栈的轨迹决策）蒸馏的轻量策略 π_BC（紧凑状态输入、<0.1 ms、无干骨依赖），深降时代打。但 BC 的两大经典病——分布偏移（compounding error）与因果混淆（锚定伪相关线索，如语义头毛刺）——意味着克隆体不能无条件信任。于是复用 C75 的成熟模式：**大模型异步、小模型在线、校准门控、失效回退**——语义头蒸馏的是「看」，π_BC 蒸馏的是「动」；校准门从 KL 漂移换成分歧率（专家晚到输出 vs 克隆实时输出的滚动分歧 + 分歧预测器 g_agr + 离线验证信任域 R_trust），行为证据同样带年龄（AoI_BC）。信任门内放行（单 tick 错误指令的净距侵蚀以 ε_BC 并入 ε_TOI 构造吸收），门外固定保守停——克隆体成为「带证书的行为缓存」。

统一主题：第 3 轮给**世界**发证书（时间 / 语义 / 延迟），第 4 轮给**自我**发证书（能量 / 知识缺口 / 技能后备）——证书栈从外向内闭环。元规则不变：「不能证明 X，就按 ¬X 处理」：不能证明够电回家 → 按不够电（返航）；不能证明物体无害 → 按有害（维持被动脆弱度）；不能证明克隆体像专家 → 按不可信（固定停）。工程模式收敛为一个可复用模板：「大模型异步、小模型在线、校准门控、失效回退」（C75 语义、C78 问答证据、C79 行为全部套用）。三层新机制正交且互锁：C77 给其余一切机制的兜底动作提供「兜得起」的证明（并把 C76 的算力降档与省电联动记账）；C78 给 C75 装上主动补证通道（默认方向保守）；C79 给 C76 的降级终点从「停」升级为「像专家一样动」。快回路预算不动：C77 快拍 O(1) 功率 watchdog（与 C76 watchdog 同一模式，时间预算 + 功率预算双表）、C78 全在慢回路、C79 仅深降时 <0.1 ms——15 ms 包络与 Δ_floor ≥ 0 构造保持。

## 1.2 C77–C79 核心创新点（叠加 C1–C76）

- **C77 续航证书（Energy Endurance Certificate, EEC）**：
  - 保守电量下界：库仑计通道 $\mathrm{SoC}_{cc}(t)=\mathrm{SoC}_{meas}(t_{cal})-\varepsilon_{meas}-\dfrac{\int_{t_{cal}}^t(I+\varepsilon_I)\,d\tau+\varepsilon_Q}{C_{lb}}$，$C_{lb}=C_{nom}\cdot\mathrm{SoH}_{lb}$（SoH 下界带退化裕量）；OCV 电压交叉通道新鲜时取 min（双通道冗余互为纠错，单通道退行时下界更松即更保守）。
  - 能量证据年龄 $\mathrm{AoI}_E=t-t_{cal}$，超龄 $A^E_{hard}$ → SoC 视为 UNKNOWN → 立即 L2（UNKNOWN 兜底的能量版：能量也是证据，也有年龄，也单调保守）。
  - 需求能量 $E_{need}=\kappa_{detour}\cdot d_{HB}\cdot\bar e_{max}(\beta_{eff},T_{cell},\text{坡度包络})+E_{rescue}$；证书 $\mathrm{Cert}_E\iff\mathrm{SoC}_{lb}\ge E_{need}+\varepsilon_E$ ∧ 功率包络 $P_{meas}\le P_{max}(T_{cell})$。
  - 能量阶梯 L0 正常 → L1 限功率/限速/断非关键负载（含算力降档，与 C76 预算联动记账，省电部分仅按实测保守入账）→ L2 目标闩锁=返航（β 提档前置**能耗可行性门** $E_{need}(\beta')\le\mathrm{SoC}_{lb}-\varepsilon_E$，防死亡螺旋）→ L3 最近安全点/原地受控停+信标；L2/L3 滞后闩锁不可自动回退；返航途中每慢拍滚动重证，margin 分级（ε_E/2 → L2、ε_E/4 → L3）。
  - 最弱电芯主导：整包 $\mathrm{SoC}_{lb}=\min_i$ 电芯级下界；失衡超阈打维护标记并收紧 SoH_lb（最弱者决定证书，与 min_s TOI 同构）。

- **C78 主动问答证据协议（Active VQA Evidence, AVE）**：
  - VoI 问题选择：score(o)=u(o)·a(o)（语义不确定度 × 走廊暴露度），贪心 TopK ≤ q_max 题/s；校准前向优先于新问题（反饥饿：饥饿即暂停下调通道，回退 C75）。
  - 受约束模板问答：模板化问题（脆弱/惊扰/载热/生物四族），模板级滚动 ECE 审计，不合格模板整体下线（该族上/下调通道同时关闭）。
  - 非对称融合：上调事件（ŷ=风险 ∧ p≥p_lo ∧ 模板ECE OK ∧ CalOK_75，三门）→ $\sigma_{AVE}=\max(\sigma_{passive},\hat\sigma_{ans})$；下调门 D(s)（七重门合取）→ 下调至双源低值之 max、不归零；默认 → σ_passive（C75 逐位一致）。
  - 答案即证据：带 AoI_ans 超龄丢弃；双视图分离（被动=场景级广角、问答=对象级裁剪）压共享主干的相关幻觉；下调率遥测 + 离线诱导性提问红队评测门控模板上线。

- **C79 克隆行为信任证书（Behavior-clone Trust Certificate, BTC）**：
  - 专家 = CERT-IVAS 完整栈决策；π_BC 输入紧凑状态 s_compact（自身运动学 + 缓存危险图最近邻距离 + Cert_TOI 状态 + β_eff + SoC 档 + 目标方位），<0.1 ms，无干骨依赖。
  - DAgger 聚合训练（π_BC 自身 rollout 由专家标注入池）+ 输入消融增强（随机遮蔽各头，抗因果混淆）+ 离线验证信任域 R_trust（状态 bin 上经验分歧 ≤ δ_agr 且覆盖 ≥ n_min）。
  - 在线信任门 $\mathcal T_{BC}=\mathbf 1[s\in R_{trust}\wedge g_{agr}(s)\le\delta_{agr}\wedge\mathrm{AoI}_{BC}\le A^{BC}_{hard}\wedge d_{roll}\le\bar\delta_{agr}]$（d_roll = 专家可用即浅降时的滚动单 tick 分歧率，超阈闩锁 T_latch ticks）；门内放行（ε_BC 并入 ε_TOI），门外固定保守停（与最深降级逐位一致）。
  - 触发位：C76 深降（干骨/头失效、GPU 掉线）或 C72 门控全红时作为 L3 级行为源——π_BC 只可能在「专家也会这么做」的状态里代替专家。

## 1.3 形式化定义

### 1.3.1 C77 保守电量下界与续航证书

$$\mathrm{SoC}_{lb}(t)=\min\Big(\underbrace{\mathrm{SoC}_{meas}(t_{cal})-\varepsilon_{meas}-\tfrac{\int_{t_{cal}}^t(I+\varepsilon_I)\,d\tau+\varepsilon_Q}{C_{lb}}}_{\text{库仑计通道}},\ \underbrace{\mathrm{SoC}_{OCV}(V_{ocv},T_{cell})-\varepsilon_{meas}}_{\text{OCV 通道（新鲜时）}}\Big),\qquad C_{lb}=C_{nom}\cdot\mathrm{SoH}_{lb}$$
$$E_{need}(t)=\kappa_{detour}\,d_{HB}(t)\,\bar e_{max}(\beta_{eff},T_{cell})+E_{rescue},\qquad
\mathrm{Cert}_E\iff\mathrm{SoC}_{lb}\ge E_{need}+\varepsilon_E\ \wedge\ P_{meas}\le P_{max}(T_{cell})$$
$\mathrm{AoI}_E>A^E_{hard}\Rightarrow$ SoC 视为 UNKNOWN → 强制 L2。阶梯 L0→L1（限功率/断非关键）→L2（目标闩锁=返航，β 提档前置能耗可行性门 $E_{need}(\beta')\le\mathrm{SoC}_{lb}-\varepsilon_E$ 才允许提档，否则直接 L2）→L3（最近安全点/受控停+信标）；L2/L3 滞后闩锁，重证 margin ≥ 2ε_E 才可解除 L1（构造防振荡）；返航中每慢拍滚动重证。

### 1.3.2 C78 非对称证据融合

$$\sigma_{AVE}(s)=\begin{cases}\max\big(\sigma_{passive}(s),\ \hat\sigma_{ans}(o)\big) & \text{上调事件（}\hat y=\text{风险}\wedge p\ge p_{lo}\wedge\text{ECE OK}\wedge\text{CalOK}_{75}\text{）}\\[2pt] \max\big(\sigma_{passive}^{low}(s),\ \hat\sigma_{ans}^{low}(o)\big) & D(s)\ \text{（下调，不归零）}\\[2pt] \sigma_{passive}(s) & \text{默认（C75 逐位一致）}\end{cases}$$
$$D(s)=\{\hat y=\text{安全}\}\wedge\{p\ge p_{hi}\}\wedge\{\sigma_{passive}<\theta_{low}\}\wedge\{\mathrm{AoI}_{ans}\le A^{ans}_{hard}\}\wedge\{\mathrm{ECE}^{tpl}\le\bar\epsilon_{tpl}\}\wedge\{\text{双视图不同源}\}\wedge\{\text{扰动一致性通过}\}$$
$p_{hi}>p_{lo}$、七门严于三门；CalOK_75 失效 → σ_AVE≡0（继承引理 13）；Δ(s) 第四项改为 $\alpha_4\,\sigma_{AVE}(s)$，$\alpha_4\ge0$ 不变。

### 1.3.3 C79 克隆信任门

$$\mathcal T_{BC}=\mathbf 1\big[s_{compact}\in R_{trust}\wedge g_{agr}(s_{compact})\le\delta_{agr}\wedge\mathrm{AoI}_{BC}\le A^{BC}_{hard}\wedge d_{roll}\le\bar\delta_{agr}\big]$$
$\mathcal T_{BC}=1$（且深降）→ $a=\pi_{BC}(s_{compact})$，单 tick 分歧概率 ≤ δ_agr+δ_cal，净距侵蚀 ≤ ε_BC 并入 ε_TOI（构造吸收）；$\mathcal T_{BC}=0$（深降时）→ 固定保守停（β=1），与 C1–C76 最深降级逐位一致；d_roll 超阈 → 信任门闩锁 T_latch ticks。

### 1.3.4 继承核（不变式）

Δ_floor、胶囊校验、ρ_total、I_hard、UNKNOWN 兜底、LACAI/RLSC/VALC、C71 红队库、C72 一骨多头 + 门控、C73 AoI + 降级阶梯、C74 证书 gate、C75 语义四项（σ_sem 记为 σ_passive，成为 C78 的回退层）、C76 预算包络全部不变；本轮仅把第四项的来源从被动 σ_sem 换成 σ_AVE（无问答时 ≡ σ_sem）、在系统层追加能量预算与功率 watchdog、在降级链末端追加 π_BC 信任门——引理 3–14 与命题 5 的前提全部保持。

## 2. 复杂度与部署速览（增量）

能量记账 O(M) @ 1 Hz（M=电芯数，pack 级 min 聚合）、快拍功率 watchdog O(1)/tick；E_need 重算 O(1)（d_HB 缓存于规划器）；VoI 问题选择 O(|O| log |O|) @ 1 Hz（≤ q_max 题/s）；π_BC 前向 + 信任门 O(d_in·d_h) < 0.1 ms（仅深降触发）；DAgger 聚合 / SoH 重估 / 模板 ECE 审计全在离线。快回路总计仍 ≤ 15 ms（构造保证）：新增快拍行仅 O(1) 功率 watchdog 与查表，C78/C79 全部慢回路或深降隔离；完整表见产物区。

## 3. 符号表（第 4 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathrm{SoC}_{lb},\mathrm{SoH}_{lb},C_{lb}$ | 荷电态下界 / 健康度下界 / 有效容量下界 | $[0,1]$ / $[0,1]$ / $\mathbb R_{>0}$ |
| $\varepsilon_I,\varepsilon_Q,\varepsilon_{meas}$ | 电流偏置界 / 库仑计积分误差 / 标定测量误差 | $\mathbb R_{\ge0}$ |
| $\mathrm{AoI}_E,A^E_{hard}$ | 能量证据年龄 / 硬陈旧阈值 | $\mathbb R_{\ge0}$ |
| $\bar e_{max},\kappa_{detour},\varepsilon_E$ | 单位里程能耗包络 / 绕行因子 / 能量裕量 | $\mathbb R_{>0}$ / $\mathbb R_{\ge1}$ / $\mathbb R_{>0}$ |
| $E_{need},E_{rescue},E_{RTB}$ | 需求能量 / 处置窗口能量 / 返航能量 | $\mathbb R_{\ge0}$ |
| $\mathrm{Cert}_E,\mathrm{Ladder}_E$ | 续航证书 / 能量阶梯 L0–L3 | $\{0,1\}$ / 级别 |
| $T_{cell},P_{max}(T),P_{meas}$ | 电芯温度 / 功率包络 / 实测功率 | — |
| $q_{max},p_{lo},p_{hi},\theta_{low}$ | 问答配额 / 上调门限 / 下调门限 / 被动低值阈 | $\mathbb N$ / $[0,1]$ |
| $\mathrm{AoI}_{ans},A^{ans}_{hard}$ | 答案年龄 / 硬陈旧阈值 | $\mathbb R_{\ge0}$ |
| $D(s),\sigma_{AVE}$ | 下调门事件 / 非对称融合语义脆弱度 | $\{0,1\}$ / $[0,1]$ |
| $\pi_{BC},g_{agr},\delta_{agr},\bar\delta_{agr}$ | 克隆策略 / 分歧预测器 / 区内分歧阈 / 滚动分歧阈 | — / $\mathbb R_{\ge0}$ |
| $R_{trust},\mathrm{AoI}_{BC},A^{BC}_{hard},\mathcal T_{BC},T_{latch}$ | 信任域 / 克隆证据年龄 / 硬阈值 / 信任门 / 闩锁时长 | — / $\{0,1\}$ / $\mathbb N$ |
| $\varepsilon_{BC},d_{roll},\gamma_{regen}$ | 单 tick 克隆偏差净距侵蚀裕量 / 滚动分歧率 / 再生入账系数 | $\mathbb R_{\ge0}$ / $[0,1]$ |
| CARE-IVAS / C77–C79 | 自我证书安全栈 / 三新机制 | 框架 / 机制 |

## 4. 正确性论证（骨架）

**引理 15（续航证书可靠性）**：设 (a) 标定真值 $\mathrm{SoC}_{true}(t_{cal})\ge\mathrm{SoC}_{meas}(t_{cal})-\varepsilon_{meas}$；(b) 电流偏置 $|b_I|\le\varepsilon_I$、积分误差 $\le\varepsilon_Q$；(c) $C_{lb}$ 成立（$\mathrm{SoH}_{true}\ge\mathrm{SoH}_{lb}$）；(d) $\mathrm{AoI}_E\le A^E_{hard}$ 且期间无未认证充电（再生仅按 $\gamma_{regen}\le1$ 认证入账）。则 $\forall t\in[t_{cal},t_{cal}+A^E_{hard}]$：$\mathrm{SoC}_{true}(t)\ge\mathrm{SoC}_{lb}(t)$（双通道取 min 保号）。又设 (e) $\bar e_{max}$ 覆盖速度/坡度/负载/温度最坏单耗，$\kappa_{detour}\ge$ 实际路径/直线距离，ε_E 覆盖一个重证周期的消耗与决策延迟。则 Cert_E ⟹ 存在返航（或原地处置）计划且完成后剩余能量 ≥ 0，且途中每秒滚动重证 + 分级应急（margin < ε_E/2 → L2、< ε_E/4 → L3）在耗尽前触发。∎

**引理 16（非对称证据下调刚性）**：σ_AVE 的任何下调事件 D(s) 是七重门合取，每一重单独蕴含「证据已校准且新鲜」；下调结果取双源低值之 max（不归零）。任一门失效 → σ_passive（C75 逐位）；CalOK_75 失效 → 0（C1–C76 逐位）。故下调通道的放行条件严格强于上调通道（p_hi > p_lo、七门 vs 三门），单源失效或相关性异常（扰动一致性不过）都落入 {C75 逐位行为, 更保守}。∎

**引理 17（克隆信任与预算吸收）**：$\mathcal T_{BC}=1$ 时单 tick 分歧概率 $P(a_{BC}\ne a_{expert})\le\delta_{agr}+\delta_{cal}$；单 tick 错误指令对净距的最大侵蚀 $\le(\hat v+\bar a_{max}\tau_{tick})\tau_{tick}+\tfrac12\bar a_{max}\tau_{tick}^2\equiv\varepsilon_{BC}$，并入 ε_TOI 后引理 12 的前提仍成立（τ_tick=10 ms 时 ε_BC 为毫米量级）。$\mathcal T_{BC}=0$（深降时）→ 固定保守停（β=1），与 C1–C76 最深降级逐位一致；d_roll 在专家可用（浅降）时持续校验，超阈闩锁关门。∎

**命题 6（保守-能耗无死亡螺旋）**：死亡螺旋需要「E_need 随保守化增长」与「目标持续外扩」同时发生：前者被 β 提档的能耗可行性门切断（$E_{need}(\beta')\le\mathrm{SoC}_{lb}-\varepsilon_E$ 才许提档，否则直接 L2）；后者被 L2 目标闩锁切断（返航目标确定后 d_HB 沿规划路径单调不增，重规划仅允许在 κ_detour 裕量内绕障）。两通道构造性互斥，故不存在「越保守越耗电、越耗电越保守」的极限环。∎

**定理 5（自我证书三联的端到端安全）**：在继承核（引理 3–14、命题 5）+ 引理 15–17 + 命题 6 下：任意单点失效——电量计单通道漂移（被 OCV 交叉通道 min 捕获）、VQA 单源失效（回退 C75）、克隆体信任门失效（回退固定停）、算力深降（π_BC 或固定停）——均落入 {前轮等价行为, 更保守行为}；新增的不可逆风险（能量耗尽）被双通道冗余 + AoI_E 强制重标定 + 滞后闩锁 + 滚动重证压到「自我模型系统性偏差超过双通道冗余」的剩余情形；15 ms、Δ_floor ≥ 0、UNKNOWN 兜底在所有条件下构造保持。∎

## 5. 当前最大风险

**C77 把第 3 轮的「模型信任型」风险从外部世界（C74 的对端机动）搬进了系统自身：SoH 老化与电流传感器偏置在两次标定之间的慢漂移会让 SoC_lb 系统性虚高，产生「自以为能回家」的假阴性续航证书，而返航本身不可逆——这是三机制中唯一以「不可恢复失效」为代价的错误方向（C78 下调有七重门且不归零、C79 门外即固定停，均非不可逆）；防线是双通道电量计取 min + AoI_E 强制重标定 + 返航滚动重证 + ε_E 分级应急阶梯，但「自我模型错而证书成立、直到下一次标定前无外部证据可纠正」仍是本轮 principal risk。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 4 轮设计产物（CARE-IVAS：自我证书安全栈，C77–C79 续航证书 / 主动问答证据协议 / 克隆行为信任证书，叠加 C1–C76）

## 0. 算法伪代码

### 算法 36：CARE-IVAS 双时间尺度主循环（C77–C79，外层包装算法 35/34/31/32）

```
输入：算法 35 全部输入 ++ 电量计流 {(I_m,V_m,T_cell,m)}, 标定事件流 {(t_cal,SoC_meas)},
      机型档案 (C_nom,ε_I,ε_Q,ε_meas,ē_max 表,κ_detour,P_max(T)), VQA 模板库 Q,
      问答配额 q_max, 克隆策略 π_BC, 分歧预测器 g_agr, 信任域 R_trust, 专家决策日志
输出：算法 35 全部输出 ++ Cert_E, 能量阶梯级别, σ_AVE, T_BC 可用标志

  // 慢回路（1 Hz，独立线程；漂移/意图突变/链路事件触发）
 1: …（算法 35 行 1–21 全部继承：干骨 / 头门控 / 元策略 / 配准 / 延迟补偿 /
       AoI / 膨胀 / 保守速度界 / 突变监控 / UNKNOWN；σ_sem 在此记为 σ_passive）
 2: SoC_lb ← EnergyLB(I_m,V_m,T_cell; t_cal, ε_I, ε_Q, C_lb)       // C77 库仑计通道
 3: if OCV 通道新鲜: SoC_lb ← min(SoC_lb, SoC_OCV(V_ocv,T_cell) − ε_meas)  // 双通道取 min
 4: AoI_E ← t − t_cal;  if AoI_E > A^E_hard: SoC 视为 UNKNOWN → 强制 L2   // 能量版兜底
 5: d_HB ← HomingPathLen(当前位姿, κ_detour)                       // 闩锁后单调不增
 6: E_need ← κ_detour·d_HB·ē_max(β_eff, T_cell) + E_rescue
 7: Cert_E ← (SoC_lb ≥ E_need + ε_E) ∧ (P_meas ≤ P_max(T_cell))
 8: if ¬Cert_E: 能量阶梯（A77）：L1 限功率/断非关键 → 可行性门不过 → L2 目标闩锁=返航
 9: Q_sel ← TopK_{≤q_max} u(o)·a(o)                               // C78 VoI 问题选择
10: if 校准前向排队 > 阈: 跳过本轮提问（反饥饿 → 下调通道随之挂起，回退 C75）
11: AsyncAsk(模板(Q_sel), 对象裁剪视图); 答案入证据表（带 AoI_ans）  // 与 VLA 校准共享线程
12: σ_AVE ← AsymmetricFuse(σ_passive, 答案表; p_lo, p_hi, θ_low, 模板ECE)   // 引理 16
13: Δ(s) 第 4 项 ← α4·σ_AVE(s)（其余项不变）                       // 无问答时 ≡ C75
14: if 深降(干骨/头失效/GPU 掉线):
15:     if T_BC ← (s_compact ∈ R_trust ∧ g_agr ≤ δ_agr ∧ AoI_BC ≤ A^BC_hard ∧ d_roll ≤ δ̄_agr):
16:         action_source ← π_BC                                   // C79 信任门内放行
17:     else: action_source ← 固定保守停（β=1）                     // 与最深降级逐位一致
18: publish Cert_E, 阶梯级别, σ_AVE, T_BC, (β_eff, Δ_floor)

  // 快回路（100 Hz，算法 35 骨架 + 证书 gate + 预算 watchdog 全部继承）
19: 功率 watchdog: P_meas > P_max(T_cell)? → 立即降速档（能量域 watchdog，O(1)）
20: 执行闩锁的速度/功率档（查表 O(1)）；Cert_TOI gate / I_hard / 降级链不变
21: if action_source = π_BC: a ← π_BC(s_compact)                   // <0.1 ms；ε_BC 已并入 ε_TOI
22: watchdog 双表记账（时间预算 + 功率预算）→ 遥测

  // 离线管线（每部署周期 / 每夜，集群）
23: SoH_lb ← 重估计(退化模型 + 裕量); 台架标定 ē_max/κ_detour/ε_E（全包络：坡度/风/低温）
24: VQA 模板 ECE 滚动审计；不合格模板下线（该族上/下调通道同时关闭）
25: DAgger 第 k 轮：聚合 π_BC 自身 rollout → 专家标注 → 重训 π_BC, g_agr, R_trust
26: 红队新增族：「自我模型漂移」「诱导性提问」「因果混淆」「滞留救援」
```

### 算法 A77：能量下界记账与续航证书

```
输入：电流/电压/温度流, 标定事件 (t_cal, SoC_meas), 机型档案, SoH_lb,
      位置与闩锁目标, ē_max 表, κ_detour, ε_E, E_rescue(T_rescue)
 1: C_lb ← C_nom·SoH_lb
 2: Q_hi ← ∫ I_meas dτ + ε_I·(t−t_cal) + ε_Q                      // 保守累计消耗
 3: SoC_cc ← SoC_meas − ε_meas − Q_hi/C_lb                         // 库仑计通道
 4: if OCV 新鲜（|I| 小或带修正表）: SoC_lb ← min(SoC_cc, SoC_OCV(V,T) − ε_meas)
 5: else: SoC_lb ← SoC_cc                                         // 单通道退行（下界更松=更保守）
 6: P_max ← PowerEnvelope(T_cell)                                  // 温度功率包络
 7: E_need ← κ_detour·d_HB·ē_max(β_eff,T_cell) + E_rescue
 8: Cert_E ← SoC_lb ≥ E_need + ε_E
 9: if ¬Cert_E: 阶梯 → L1（限功率/限速/断非关键负载，含算力降档→C76 预算收紧）
10:    if β 提档可行性门 E_need(β')≤SoC_lb−ε_E 不过 ∨ margin < ε_E/2: → L2
11:    （L2：目标闩锁=返航；重算 E_need；返航中每慢拍滚动重证本行 7–12）
12:    if margin < ε_E/4: → L3（最近安全点 / 原地受控停 + 信标）
13: 闩锁：L2/L3 不可自动回退；重证 margin ≥ 2ε_E 才可解除 L1（防振荡滞回）
14: return SoC_lb, Cert_E, 阶梯级别
```

### 算法 A78：主动问答非对称证据融合

```
输入：对象集 {o,u(o),a(o)}, 被动 σ_passive(s), 答案表 {(o,ŷ,p,t_ans)}, 模板 ECE 表, q_max
 1: Q_sel ← TopK_{≤q_max} u(o)·a(o)；若校准前向排队 > 阈: 跳过提问（防饥饿）
 2: for 答案 (o,ŷ,p,t_ans): AoI_ans ← t − t_ans; 过龄 → 丢弃
 3: for s ∈ VoxelProject(答案对象 o):
 4:     上调事件 ← (ŷ=风险 ∧ p ≥ p_lo ∧ 模板ECE OK ∧ CalOK_75)          // 三门
 5:     下调门 D(s) ← (ŷ=安全 ∧ p ≥ p_hi ∧ σ_passive(s) < θ_low ∧ AoI_ans OK
 6:                    ∧ 模板ECE OK ∧ 被动视图≠问答视图 ∧ 扰动一致性通过) // 七重门
 7:     σ_AVE(s) ← 上调 ? max(σ_passive(s), p·ŝ_ans(o))
 8:              : D(s)   ? max(σ_passive^low(s), ŝ_ans^low(o))          // 下调不归零
 9:              : σ_passive(s)                                          // 默认回退 C75
10: CalOK_75 失效 → σ_AVE ≡ 0（继承引理 13，行为回到 C1–C76）
11: return σ_AVE, 遥测（下调率 / 模板 ECE 轨迹 / 提问配额占用）
```

### 算法 A79：克隆策略信任门

```
输入：π_BC, s_compact, g_agr, R_trust, AoI_BC, d_roll, δ_agr, δ̄_agr, 深降标志
 1: if ¬深降: 正常专家路径；专家晚到输出到达时: d_roll ← 滚动更新(a_expert vs a_BC)
 2: T_BC ← (s_compact ∈ R_trust) ∧ (g_agr(s_compact) ≤ δ_agr)
 3:          ∧ (AoI_BC ≤ A^BC_hard) ∧ (d_roll ≤ δ̄_agr)
 4: if 深降 ∧ T_BC: a ← π_BC(s_compact)           // <0.1 ms；ε_BC 并入 ε_TOI（构造吸收）
 5: elif 深降: a ← 固定保守停（β=1）               // 与 C1–C76 最深降级逐位一致
 6: if d_roll > δ̄_agr: 信任门闩锁 T_latch ticks（超阈分歧后不立即重开）
 7: return a, T_BC, d_roll 遥测
```

### C77 续航证书要点

1. **单调保守记账**：库仑计误差随 AoI_E 线性增长、标定即重置——C73 AoI 的能量版；双通道（库仑计 ⊥ OCV 电压）取 min 互为纠错，单通道退行时下界更松（更保守）；最弱电芯主导整包证书。
2. **不可逆兜底的特殊结构**：返航不是「停」而是「继续动」——故证书必须配滞后闩锁 + 滚动重证 + ε_E 分级应急（ε_E/2 → L2、ε_E/4 → L3），这是 C76 降级链没有的构造。
3. **保守化要「买得起」**：β 提档前置能耗可行性门（含 κ_detour 绕行因子），不可行直接 L2——命题 6 的死亡螺旋双通道切断；算力降档省电仅按实测保守入账。

### C78 主动问答证据协议要点

1. **问题即预算资源**：VoI 贪心（不确定度 × 走廊暴露度）+ q_max 配额 + 校准前向优先（反饥饿）——问答与校准共享异步线程，饥饿即暂停下调通道。
2. **非对称门**：上调三门（p_lo / 模板ECE / CalOK_75），下调七重门（p_hi、被动一致、新鲜、ECE、双视图、扰动一致性、被动低值）——能让系统变激进的通道必须更窄；下调不归零。
3. **答案也是证据**：带 AoI_ans 超龄丢弃；模板不合格整体下线——失效回退阶梯 C78 → C75 → 0，每级恰为前一轮行为。

### C79 克隆行为信任证书要点

1. **蒸馏即缓存、校准即证书、失效即回退**：C75 的模式原样搬到行为层——语义头蒸馏「看」，π_BC 蒸馏「动」；校准门从 KL 漂移换成分歧率（d_roll + g_agr + R_trust）。
2. **信任域内才放行**：离线验证 R_trust（经验分歧 ≤ δ_agr 且覆盖 ≥ n_min）+ 在线 g_agr + AoI_BC + 滚动分歧四重门；单 tick 错误指令的净距侵蚀以 ε_BC 并入 ε_TOI 构造吸收。
3. **门外即固定停**：与 C1–C76 最深降级逐位一致——π_BC 只可能在「专家也会这么做」的状态里代替专家。

## 2. 形式化定义

### 2.1 C77 保守电量下界与续航证书

$$\mathrm{SoC}_{lb}(t)=\min\big(\mathrm{SoC}_{cc}(t),\ \mathrm{SoC}_{OCV}-\varepsilon_{meas}\big),\quad
\mathrm{SoC}_{cc}(t)=\mathrm{SoC}_{meas}(t_{cal})-\varepsilon_{meas}-\tfrac{\int_{t_{cal}}^t(I+\varepsilon_I)d\tau+\varepsilon_Q}{C_{nom}\mathrm{SoH}_{lb}}$$
$$E_{need}=\kappa_{detour}\,d_{HB}\,\bar e_{max}(\beta_{eff},T_{cell})+E_{rescue},\qquad
\mathrm{Cert}_E\iff\mathrm{SoC}_{lb}\ge E_{need}+\varepsilon_E\ \wedge\ P_{meas}\le P_{max}(T_{cell})$$
$\mathrm{AoI}_E>A^E_{hard}\Rightarrow$ UNKNOWN → 强制 L2；阶梯 L0→L1→L2（闩锁+可行性门）→L3；重证 margin ≥ 2ε_E 才可解除（滞回）。

### 2.2 C78 非对称证据融合

$$\sigma_{AVE}(s)=\begin{cases}\max(\sigma_{passive},\hat\sigma_{ans}) & \text{上调（三门）}\\ \max(\sigma_{passive}^{low},\hat\sigma_{ans}^{low}) & D(s)\ \text{（七重门，不归零）}\\ \sigma_{passive} & \text{默认}\end{cases},\qquad
\Delta(s)\ \text{第四项}=\alpha_4\,\sigma_{AVE}(s),\ \alpha_4\ge0$$
CalOK_75 失效 → σ_AVE≡0；下调结果 ≥ 双源低值之 max（构造上不弱于「无下调」时的被动低值证据）。

### 2.3 C79 克隆信任门

$$\mathcal T_{BC}=\mathbf 1\big[s\in R_{trust}\wedge g_{agr}(s)\le\delta_{agr}\wedge\mathrm{AoI}_{BC}\le A^{BC}_{hard}\wedge d_{roll}\le\bar\delta_{agr}\big],\qquad
\varepsilon_{BC}\ge(\hat v+\bar a_{max}\tau_{tick})\tau_{tick}+\tfrac12\bar a_{max}\tau_{tick}^2$$
$\mathcal T_{BC}=1$ → π_BC 代打（ε_TOI ← ε_TOI + ε_BC）；$\mathcal T_{BC}=0$（深降）→ 固定保守停（β=1）；d_roll 超阈闩锁 T_latch。

### 2.4 继承核（不变式）

Δ_floor、胶囊六元组校验、ρ_total（A68/A69）、I_hard、UNKNOWN 兜底、LACAI/RLSC/VALC、C71 场景库、C72 一骨多头 + 门控、C73 AoI + 降级阶梯、C74 证书 gate + 突变监控、C75 语义先验（σ_passive）、C76 预算包络全部原样；本轮仅追加：第四项来源升级（σ_sem → σ_AVE，无问答时逐位相等）、能量/功率双预算 watchdog、深降末端 π_BC 信任门——引理 3–14 与命题 5 前提不变。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| 能量记账 pack min 聚合（C77） | $O(M)$，M=电芯数 | $O(M)$ | 1 Hz |
| E_need 重算 + 滚动重证 | $O(1)$（d_HB 缓存于规划器） | $O(1)$ | 1 Hz + 返航中 |
| 功率 watchdog + 双表记账（C77/C76） | $O(1)$/tick | $O(1)$ | 100 Hz |
| 能量阶梯决策 + 闩锁 | $O(1)$ | $O(1)$ | 事件触发 |
| VoI 问题选择（C78） | $O(\lvert O\rvert\log\lvert O\rvert)$ | $O(\lvert O\rvert)$ | 1 Hz，≤ q_max 题/s |
| 非对称融合（C78） | $O(\lvert O_{ans}\rvert\cdot$投影体素$)$ | $O(\lvert O_{ans}\rvert)$ | 1 Hz |
| π_BC 前向 + 信任门（C79） | $O(d_{in}\cdot d_h)$ < 0.1 ms | $O(d_h)$ | 仅深降，100 Hz |
| d_roll 滚动分歧更新 | $O(1)$ | $O(1)$ | 专家晚到时 |
| DAgger 聚合 / SoH 重估 / 模板 ECE 审计（离线） | 集群 | — | 离线 |
| 走廊预筛 + 保守推进（继承 C74） | $O(K_{rel})$，$K_{rel}\le32$（受 $B_{ccd}$ 强制） | $O(K_{rel})$ | 100 Hz |
| VLA 全量前向（继承 C75） | 80–150 ms，**异步线程** | $O(1)$ 峰值 | 1 Hz |
| 共享干骨 + 多头 + 门控 / 配准 + AoI 场（继承 C72/C73） | 同 R3 | 同 R3 | 1 Hz |
| 软模（UEMB + RLSC + VALC，继承） | 同 R3 | 同 R3 | 10 Hz |
| **控制回路总计** | **≤ 15 ms @ 100 Hz（C76 构造保证不变；新增快拍行仅 O(1)）** | — | — |

## 4. 正确性论证（论证骨架）

**引理 15（续航证书可靠性）**：设 (a) 标定真值 $\mathrm{SoC}_{true}(t_{cal})\ge\mathrm{SoC}_{meas}(t_{cal})-\varepsilon_{meas}$；(b) 电流偏置 $|b_I|\le\varepsilon_I$、积分误差 $\le\varepsilon_Q$；(c) $C_{lb}$ 成立；(d) $\mathrm{AoI}_E\le A^E_{hard}$ 且无未认证充电（再生按 $\gamma_{regen}\le1$）。则 $\forall t\in[t_{cal},t_{cal}+A^E_{hard}]$：$\mathrm{SoC}_{true}\ge\mathrm{SoC}_{lb}$——库仑计误差被 $(\varepsilon_I,\varepsilon_Q)$ 线性界定，容量下界放大分母保守，双通道 min 保号。又设 (e) $\bar e_{max}$ 覆盖最坏单耗、$\kappa_{detour}$ 覆盖绕行、ε_E 覆盖一个重证周期。则 Cert_E ⟹ 返航（或原地处置）完成后剩余能量 ≥ 0；滚动重证 + 分级应急（ε_E/2 → L2、ε_E/4 → L3）保证 margin 穿零前触发更低阶梯。∎

**引理 16（非对称证据下调刚性）**：下调事件 D(s) 是七重门合取，每重单独蕴含「证据已校准且新鲜」；下调结果为双源低值之 max（不归零）。任一门失效 → σ_passive（C75 逐位）；CalOK_75 失效 → 0（C1–C76 逐位）。p_hi > p_lo、七门严于三门，故下调通道放行条件严格强于上调通道；单源失效或相关异常（扰动一致性不过）落入 {C75 逐位, 更保守}。∎

**引理 17（克隆信任与预算吸收）**：$\mathcal T_{BC}=1$ 时 $P(a_{BC}\ne a_{expert})\le\delta_{agr}+\delta_{cal}$（g_agr 校准误差 δ_cal 由滚动 ECE 界定）；单 tick 错误指令对净距侵蚀 $\le(\hat v+\bar a_{max}\tau_{tick})\tau_{tick}+\tfrac12\bar a_{max}\tau_{tick}^2\equiv\varepsilon_{BC}$（毫米量级 @ τ_tick=10 ms），并入 ε_TOI 后引理 12 前提仍成立。$\mathcal T_{BC}=0$（深降）→ 固定保守停，与 C1–C76 最深降级逐位一致；d_roll 超阈闩锁防「刚关就开」。∎

**命题 6（保守-能耗无死亡螺旋）**：死亡螺旋需「E_need 随保守化增长」∧「目标持续外扩」；前者被能耗可行性门切断（提档须 $E_{need}(\beta')\le\mathrm{SoC}_{lb}-\varepsilon_E$，否则直接 L2），后者被 L2 目标闩锁切断（返航后 d_HB 沿规划路径单调不增，重规划限于 κ_detour 裕量）。两通道构造性互斥，无极限环。∎

**定理 5（自我证书三联的端到端安全）**：在继承核（引理 3–14、命题 5）+ 引理 15–17 + 命题 6 下：任意单点失效——电量计单通道漂移（OCV 交叉通道 min 捕获）、VQA 单源失效（回退 C75）、克隆信任门失效（回退固定停）、算力深降（π_BC 或固定停）——均落入 {前轮等价行为, 更保守行为}；不可逆风险（能量耗尽）被双通道冗余 + AoI_E 强制重标定 + 滞后闩锁 + 滚动重证压到「自我模型系统性偏差超过双通道冗余」的剩余情形；15 ms、Δ_floor ≥ 0、UNKNOWN 兜底在所有条件下构造保持。∎

**已知失效模式（非上述论证覆盖，接第 3 轮 7–11）**：
12. **SoC 下界虚高（自我模型慢漂移）→ 假阴性续航证书**（principal risk，见第 7 节）：SoH 老化 + 电流偏置在两次标定间系统性偏置 SoC_lb；缓解：双通道取 min、AoI_E 强制重标定、返航滚动重证、ε_E 分级应急；残余：标定间隔内的系统性偏差无外部证据可纠正。
13. **共享主干的相关幻觉（C78 双源非独立）**：被动 VLA 与问答头同源，可能相关地错判「安全」放行下调。缓解：双视图分离（场景级 vs 裁剪级）、扰动一致性检验、下调不归零、下调率遥测 + 离线诱导性红队门控模板上线；残余：真相关幻觉只能靠「下调后仍保有双源低值」兜底。
14. **克隆体因果混淆**：π_BC 锚定伪相关线索（如语义头毛刺、特定纹理），g_agr 同源盲区检测不到。缓解：DAgger 聚合 + 输入消融训练（随机遮蔽各头）+ 因果混淆红队族 + d_roll 在线分歧 + 门外固定停；残余：信任域内未被离线覆盖的相关性。
15. **能量-保守耦合误配**：ē_max/κ_detour/ε_E 台架标定过松 → 返航中途 margin 穿零。缓解：滚动重证每秒、应急阶梯（断非关键负载→最近安全点→原地受控停+信标）、滞后闩锁防振荡、全包络台架标定（坡度/风/低温）。
16. **问答配额挤占校准**：VQA 与 VLA 校准共享异步线程，校准饥饿 → ECE 滚动失真 → 门失效。缓解：校准前向优先级高于新问题、饥饿超阈暂停下调通道（回退 C75）、配额占用遥测。

## 5. 符号表（第 4 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathrm{SoC}_{lb},\mathrm{SoH}_{lb},C_{lb}$ | 荷电态下界 / 健康度下界 / 有效容量下界 | $[0,1]$ / $[0,1]$ / $\mathbb R_{>0}$ |
| $\varepsilon_I,\varepsilon_Q,\varepsilon_{meas}$ | 电流偏置界 / 积分误差 / 标定测量误差 | $\mathbb R_{\ge0}$ |
| $\mathrm{AoI}_E,A^E_{hard}$ | 能量证据年龄 / 硬陈旧阈值 | $\mathbb R_{\ge0}$ |
| $\bar e_{max},\kappa_{detour},\varepsilon_E$ | 单位里程能耗包络 / 绕行因子 / 能量裕量 | $\mathbb R_{>0}$ / $\mathbb R_{\ge1}$ / $\mathbb R_{>0}$ |
| $E_{need},E_{rescue},E_{RTB}$ | 需求能量 / 处置窗口能量 / 返航能量 | $\mathbb R_{\ge0}$ |
| $\mathrm{Cert}_E,\mathrm{Ladder}_E$ | 续航证书 / 能量阶梯 L0–L3 | $\{0,1\}$ / 级别 |
| $T_{cell},P_{max}(T),P_{meas}$ | 电芯温度 / 功率包络 / 实测功率 | — |
| $q_{max},p_{lo},p_{hi},\theta_{low}$ | 问答配额 / 上调门限 / 下调门限 / 被动低值阈 | $\mathbb N$ / $[0,1]$ |
| $\mathrm{AoI}_{ans},A^{ans}_{hard},D(s)$ | 答案年龄 / 硬阈值 / 下调门事件 | $\mathbb R_{\ge0}$ / $\{0,1\}$ |
| $\sigma_{AVE},\sigma_{passive}$ | 非对称融合语义脆弱度 / C75 被动值（=σ_sem） | $[0,1]$ |
| $\pi_{BC},g_{agr},\delta_{agr},\bar\delta_{agr},\delta_{cal}$ | 克隆策略 / 分歧预测器 / 区内分歧阈 / 滚动分歧阈 / 预测器校准误差 | — / $\mathbb R_{\ge0}$ |
| $R_{trust},\mathrm{AoI}_{BC},A^{BC}_{hard},\mathcal T_{BC},T_{latch},d_{roll}$ | 信任域 / 克隆证据年龄 / 硬阈值 / 信任门 / 闩锁时长 / 滚动分歧率 | — / $\{0,1\}$ / $\mathbb N$ / $[0,1]$ |
| $\varepsilon_{BC},\gamma_{regen},n_{min}$ | 克隆偏差净距裕量 / 再生入账系数 / 信任域最小覆盖 | $\mathbb R_{\ge0}$ / $[0,1]$ / $\mathbb N$ |
| CARE-IVAS / C77–C79 | 自我证书安全栈 / 三新机制 | 框架 / 机制 |

## 6. 实验设计

### 6.1 平台

继承第 1–3 轮全部（跨场景点云库、意图标注库、价值偏好评测舱、域随机化集群、多机通信试验台、红队管线、多任务框架、薄障碍隧道测试集、开放词汇语义场景集、VLA 推理台、负载注入台）+ **电池台架**（可编程电池模拟器：放电曲线、SoH 0.6–1.0 注入、电流偏置 ±5% 注入、低温 −10 °C 仓、再生入账认证）+ **滞留/救援场景库**（门口对峙、人群围滞、独木桥往返、窄走廊掉头，接入 C71 红队管线）+ **VQA 问答评测集**（每模板族 ≥ 200 题：脆弱/惊扰/载热/生物，含对抗相似物与诱导性提问「这不是玻璃对吧？」）+ **克隆行为数据管线**（专家 = CERT-IVAS 完整栈轨迹：仿真 10^7 tick + 实机遥操 50 h；DAgger 3 轮聚合；输入消融增强）+ **算力深降注入台**（干骨不可用、多头失效、GPU 掉线——把第 3 轮负载注入推到极限）。

### 6.2 任务与预期结果

- **T71（续航证书，C77）**：注入电流偏置 ±5%、SoH 0.7、低温 −10 °C 下：$\mathrm{SoC}_{true}-\mathrm{SoC}_{lb}\ge0$ 全程违例数 = 0；滞留事件 = 0；返航成功率 ≥ 99.9%；margin 穿零后应急阶梯触达率 100%；滞后闩锁无极限环（振荡计数 = 0）；β 提档可行性门拦截行为与命题 6 一致；单通道注入漂移被 OCV 通道 min 捕获率 ≥ 99%。
- **T72（主动问答，C78）**：低置信对象子集上脆弱物识别 F1 相对 C75 提升 ≥ 15 pt；下调错误率（下调后真实脆弱比例）≤ 0.5%；诱导性提问命中率 ≤ 1%；问答配额遵守率 100%；C78 断供/过龄注入时 T69 指标逐位一致（引理 16 验证）；α4 全开时 T54–T70 零回退。
- **T73（克隆信任，C79）**：信任区内单 tick 分歧率 ≤ δ_agr；OOD 注入下 raw π_BC（无门）事故率 > 0 vs 门控 π_BC 100% 拦截为固定停；注入扰动被 d_roll 在 ≤ 3 tick 内捕获；π_BC 路径延迟 < 0.1 ms；深降场景（干骨失效）僵局通过率相对「固定停」基线提升 ≥ 30%（门口对峙族）。
- **端到端不回退**：T54–T70 全部指标零回退；能量/功率双预算下 15 ms 与 Δ_floor ≥ 0 构造保持；L1 算力降档实测省电与记账一致。

### 6.3 基线

B108 = CERT-IVAS 完整（C71–C76）；B109 = +C77（续航）；B110 = +C78（问答）；B111 = +C79（克隆）；B112 = CARE-IVAS 完整；B113 = −非对称门（对称证据更新，预期下调错误率飙升，验证引理 16 必要性）；B114 = −信任门（raw BC fallback，预期 OOD 注入下事故，验证引理 17 必要性）；B115 = −双通道电量计（单库仑计，预期偏置注入下 SoC 下界违例，验证引理 15 条件 (b) 必要性）。

### 6.4 评估指标

继承全部 + 新增：SoC 下界违例数与 $(\mathrm{SoC}_{true}-\mathrm{SoC}_{lb})$ 分布、滞留率、返航成功率、margin 时序、闩锁振荡计数、应急阶梯触达时延；问答价值（每次下调释放的 Δ 余量）、下调错误率、模板 ECE 轨迹、配额占用率；π_BC 区内/区外分歧率、信任门拦截率、OOD 事故率、深降僵局通过率；计算能耗（J/tick）随降级链变化曲线。

## 7. 当前最大风险

**C77 是继 C74 之后第二张「模型信任型」证书，且错误代价升级为全体系唯一不可逆方向：SoH 老化与电流偏置在两次标定之间的慢漂移会让 SoC_lb 系统性虚高，产生「自以为能回家」的假阴性续航证书，而返航途中无外部证据可纠正自我模型——防线是双通道电量计取 min（互为纠错）+ AoI_E 强制重标定 + 返航每秒滚动重证 + ε_E 分级应急（ε_E/2 → L2、ε_E/4 → L3）+ 滞后闩锁，把错误证书的存续与后果压到「双通道冗余同时失真」的剩余情形，但该情形（如温度相关的系统性容量高估同时骗过库仑计与 OCV 查表）仍是本轮 principal risk。**
<!-- ARTIFACT:END -->