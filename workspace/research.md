# 玄 · 

> 本文件由 xuen 维护：「想法区","产物区」跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 3 轮（新循环首轮；灵感词：碰撞检测 / 视觉-语言-动作模型 / 低延迟推理）

> 检索日期：2027-01-01。编号说明：指令称本轮为「第 1 轮」，但状态文件显示已有第 1–2 轮完整遗产（C1–C70：GRASP 粗到细配准 / LACAI 双模判别 / RLSC 调度 / VALC GateCol / UNKNOWN 兜底 / Δ_floor ≥ 0，及 IVAS C65–C70；C71–C73：SMD-IVAS 红队场景生成 / 多任务共享干骨 / AoI 延迟补偿）。按「每轮在前人基础上改进、不推倒重来」铁律，本轮定位为**新循环首轮、总第 3 轮**，C 编号续 **C74–C76**，框架名 **CERT-IVAS：三证书安全栈**（时间碰撞证书 / 语义脆弱度证书 / 延迟预算证书）。Δ_floor ≥ 0 硬底线、100 Hz / 15 ms 快回路、LACAI 双模、RLSC、VALC、C65–C73 全部原样保留。

## 0. 一句话判断

**在 SMD-IVAS 的「场景自演化 + 一骨多头 + AoI 单调保守」之上，本轮把安全从「实测的」升级为「证书的」：C74 用保守推进给每段计划发「时间碰撞证书」（TOI 下界 > 反应+制动才放行，堵死点采样的隧道效应）；C75 用冻结 VLA 给每个体素发「语义脆弱度证书」（开放词汇脆弱度作为第四膨胀项，校准失败即置零、严格退回旧行为）；C76 用预算包络 + watchdog 给每个 tick 发「延迟证书」（15 ms 从实测 P99 变成构造保证，降级链单调保守）——三证书共用一条元规则「不能证明 X，就按 ¬X 处理」，与 UNKNOWN 兜底、β=1 回退同构。**

## 1.1 直觉与动机：从「点采样、闭集语义、实测延迟」到「区间证书、开放词汇、构造预算」

第 1–2 轮回答了「在哪儿保守、保守多少由谁说了算、证据多旧多保守」，但留下三个「证明型」盲区，恰好对应本轮三个灵感词：

1. **点采样的隧道效应（对应「碰撞检测」）**：$I_{hard}=\mathbf 1[d(s,\tilde C_{unsafe})\ge\tilde r(s)\wedge v_{sep}\ge\tau_{sep}]$ 是对「当前时刻、离散采样点」的检查。100 Hz 下 2 m/s 位移 2 cm，3 cm 的桌腿、横穿行人的手臂恰好可以从两个采样点之间穿过而不触发任何体素警报——这是碰撞检测领域的经典 tunneling 问题。直觉：**给每段计划发一张时间碰撞证书**——用保守推进算「保证无碰的最长时长」（TOI 下界），只要它大于反应时间 + 制动时间，系统就有时间兜底；证书失效不等于必碰撞，只是「不再能证明安全」，于是按危险处理（减速→停→β 提档），与 UNKNOWN 兜底同构。关键拼图 C73 已备好：远程证据带里程计轨迹与 AoI，危险体素的保守速度界取 $\bar v_s=\|v_s^{odo}\|+\bar a_{max}A^*(s)$——年龄越大、允许的不确定速度越大，与引理 11 的单调保守同源。灵感词「碰撞检测」在此不是「再造一个检测器」，而是把空间安全升级为**时空连续安全**。

2. **闭集语义的代价盲区（对应「视觉-语言-动作模型」）**：A69 语言条件化 + C67 胶囊是「闭集意图词表 + 检索式对齐」——「玻璃门」「载热汤的推车」「儿童手里的气球」在几何上与普通门/车/球无异，但碰撞代价天差地别；现有 $\Delta(s)$ 四项（floor / 意图 / 熵 / AoI）没有一项编码这种代价异质性。直觉：**引入冻结 VLA 主干 + 开放词汇分割作为语义先验源**，输出体素级脆弱度 $\sigma_{frag}$ 与惊扰度 $\sigma_{startle}$，合成 $\sigma_{sem}$ 作为第四膨胀项 $\alpha_4\sigma_{sem}(s)$。三个安全钉子：VLA 百 ms 级推理严格隔离在慢回路（1 Hz，异步、不阻塞）；蒸馏浅层语义头挂到 C72 共享干骨（第六头）在线用、VLA 全量前向异步校准，KL 漂移超阈切回 VLA 直推或置零；语义证据也带年龄（$\mathrm{AoI}_{sem}$，超龄置零）——**语义也是证据，也有年龄，也单调保守**，C73 的 AoI 框架被原样复用。VLA 幻觉（把纸箱标成贵重）的代价只是过度保守，构造上单向。

3. **实测延迟 ≠ 构造延迟（对应「低延迟推理」）**：15 ms 一直是「实测 P99」，不是构造保证。快回路加入 C74 的 CCD 后计算项变多，「碰巧够快」不可持续；慢回路加入 VLA 后逼近 1 Hz 周期。直觉：**把 15 ms 显式分解为预算包络**（$B_{ccd}+B_{query}+B_{ctrl}+B_{slack}=15ms$），每模块 watchdog，超时沿**单调保守降级链**退行：精 CCD → AABB 扫掠（包围盒超近似、不会漏报）→ 缓存证书（衰减上限，超限强制减速 + β 提档）；VLA 全量前向完全异步化，结果带年龄标签注入慢回路。灵感词「低延迟推理」在此不是「再压缩模型」，而是把延迟从经验值升级为**可证明的预算证书**。

统一主题：三张证书（计划级时间证书 / 体素级语义证书 / 系统级预算证书）共用一条元规则——**「不能证明 X，就按 ¬X 处理」**，与第 1–2 轮的 UNKNOWN 兜底、β=1 回退、AoI 只增不减完全同构。三层正交：C74 作用在计划上（gate 当前轨迹段），C75 作用在体素上（膨胀第四项），C76 作用在系统上（预算降级），互为兜底、单点失效不连锁。双时间尺度不变：VLA、语义场投影、速度界更新全部隔离在 1 Hz 慢回路与异步线程；100 Hz 快回路新增的走廊预筛 + 保守推进控制在 O(K_rel)（K_rel ≤ 32 上界），15 ms 预算由 C76 构造保证。

## 1.2 C74–C76 核心创新点（叠加 C1–C73）

- **C74 时间碰撞证书（Continuous Collision Detection with Time-of-Impact Certificates, TIC）**：
  - 危险体素保守速度界 $\bar v_s=\|v_s^{odo}\|+\bar a_{max}\cdot A^*(s)$（AoI 越长允许速度不确定越大，继承 C73）。
  - 走廊预筛：轨迹段 $[t,t+\tau_h]$ 的扫掠 AABB ∩ 体素 AABB ≠ ∅ → 相关集 $\mathcal C_{cor}$（栅格索引 O(1) 均摊，$K_{rel}\le 32$）。
  - 保守推进首碰下界 $\mathrm{TOI}_{lb}(s)=d_s(t)/(\hat v+\bar v_s)$，$d_s(t)=\|x(t)-c_s\|-(r_A(s)+r_s)$，$r_A(s)=r_0(1+\Delta(s))$。
  - 证书 $\mathrm{Cert}_{TOI}\iff\min_s\mathrm{TOI}_{lb}(s)>\tau_{react}+\tau_{ctrl}+\varepsilon_{TOI}$；失效 → 分级反应（减速→停→β 提档），优先级插在 $I_{hard}$ 之后、软模之前。
  - 机动突变监控：$|a_{obs}-a_{pred}|$ 连续 $n_{dev}$ tick 超阈 → 该体素证书强制失效 + 膨胀跳档（堵「假阴性证书」）。

- **C75 VLA 语义脆弱度先验（VLA Semantic Fragility Prior, VSP）**：
  - 冻结 VLA 主干 + 开放词汇分割，慢回路关键帧输出物体级 $(\hat\sigma_{frag},\hat\sigma_{startle})$，投影为体素级 $\sigma_{sem}(s)=\max_{o\ni s}(\hat\sigma_{frag}(o),\eta_s\hat\sigma_{startle}(o))\cdot\mathrm{CalOK}$。
  - 第四膨胀项：$\Delta(s)\mathrel{+}=\alpha_4\sigma_{sem}(s)$，$\alpha_4\ge0$ 由元策略新增输出维；语义项非负、校准失败即置零。
  - 蒸馏与校准：$h_{sem}^{distill}$ 挂 C72 共享干骨（第六头，<1 ms），VLA 全量前向异步（80–150 ms）校准；$\mathrm{CalOK}=\mathbf 1[\mathrm{KL}(h_{sem}^{distill}\|h_{VLA})\le\bar d_{sem}\wedge\mathrm{AoI}_{sem}\le A^{sem}_{hard}\wedge\mathrm{ECE}^{roll}_{sem}\le\bar\epsilon_{sem}]$。
  - VLA 超时/失败/过龄 → $\sigma_{sem}\equiv0$，行为与 C1–C73 逐位一致（引理 13）。

- **C76 分层低延迟推理与预算包络（Hierarchical Low-latency Inference with Budget Envelopes, HLB）**：
  - 预算分解 $B_{ccd}+B_{query}+B_{ctrl}+B_{slack}=15ms$；每模块 watchdog（入口记时、超时即降级、本 tick 不重试）。
  - 单调降级链：precise CCD → AABB 扫掠（超近似 ⊇ 真实体素集，不漏报）→ cached 证书（连续 $T_{cache}$ tick 后强制减速 + β 提档）。
  - VLA 异步注入：全量前向在独立线程，结果带时间戳入慢回路，年龄走 C73 AoI 框架（慢回路主循环零阻塞）。
  - 尾延迟证书：在线监控 P99.9，超阈自动收紧各级预算并上报；包络参数由元策略调节但 15 ms 硬上限不可突破。

## 1.3 形式化定义

### 1.3.1 C74 保守速度界、走廊预筛与时间碰撞证书

$$\bar v_s=\|v_s^{odo}\|+\bar a_{max}\,A^*(s),\qquad
\mathcal C_{cor}=\{s:\ \mathrm{SweepAABB}(x[t,t+\tau_h],\hat v)\cap\mathrm{AABB}(s)\neq\emptyset\}$$
$$\mathrm{TOI}_{lb}(s)=\frac{d_s(t)}{\hat v+\bar v_s},\qquad d_s(t)=\|x(t)-c_s\|-\big(r_0(1+\Delta(s))+r_s\big)$$
$$\mathrm{Cert}_{TOI}(\tau_h)\iff\min_{s\in\mathcal C_{cor}}\mathrm{TOI}_{lb}(s)>\tau_{react}+\tau_{ctrl}+\varepsilon_{TOI}$$
$\mathrm{Cert}_{TOI}$ 失效 → 分级反应（降速 → 停 → $\beta_{eff}$ 提档），优先级 $I_{hard}>\mathrm{Cert}_{TOI}>$ 软模；机动突变 $\Rightarrow$ 证书强制失效。

### 1.3.2 C75 语义脆弱度与校准门控

$$\sigma_{sem}(s)=\max_{o\ni s}\big(\hat\sigma_{frag}(o),\ \eta_s\hat\sigma_{startle}(o)\big)\cdot\mathrm{CalOK},\qquad
\mathrm{CalOK}=\mathbf 1\big[\mathrm{KL}(h_{sem}^{distill}\|h_{VLA})\le\bar d_{sem}\wedge\mathrm{AoI}_{sem}\le A^{sem}_{hard}\wedge\mathrm{ECE}^{roll}_{sem}\le\bar\epsilon_{sem}\big]$$
$$\Delta(s)=\Delta_{floor}(\beta)+\lambda\rho_{total}(1-\hat c)+\alpha_2 H+\alpha_3\tilde A(s)+\alpha_4\,\sigma_{sem}(s),\qquad\alpha_4\ge0$$

### 1.3.3 C76 预算包络与单调降级

$$B_{ccd}+B_{query}+B_{ctrl}+B_{slack}=15\,\mathrm{ms},\qquad
\mathcal D:\ \mathrm{precise}\to\mathrm{AABB}\to\mathrm{cached}\ (\text{衰减},\ T_{cache}\text{ 上限})$$
降级每级危险集 $\supseteq$ 上一级（AABB 超近似 / 缓存裕量衰减）→ 单调保守；watchdog 构造保证单 tick $\le\sum B_i$。

### 1.3.4 继承核（不变式）

$\Delta_{floor}(\beta)=\beta\Delta_{max}$、胶囊校验（否则 β=1）、$\rho_{total}$（A68/A69）、$I_{hard}$、UNKNOWN 兜底、LACAI/RLSC/VALC、C71 红队场景库、C72 一骨多头 + 头健康门控、C73 AoI 三项 + 降级阶梯全部不变；本轮仅在 $\Delta(s)$ 追加非负第四项、在快回路追加证书 gate、在系统层追加预算 watchdog——引理 3–11 的前提全部保持。

## 2. 复杂度与部署速览（增量）

走廊预筛 + 保守推进 $O(K_{rel})$（$K_{rel}\le32$ 上界，约 1–2 ms，由 $B_{ccd}$ 强制）；保守速度界更新 $O(\|\mathcal V_{dyn}\|)$ @ 1 Hz；VLA 全量前向异步 80–150 ms（不阻塞慢回路主循环）；蒸馏语义头 <1 ms；语义场投影 $O(\|\mathcal V\|)$ @ 1 Hz；watchdog $O(1)$/tick。快回路总计 ≤ 15 ms（构造保证，非实测）；完整表见产物区。

## 3. 符号表（第 3 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathrm{Cert}_{TOI},\varepsilon_{TOI}$ | 时间碰撞证书 / TOI 安全裕量 | $\{0,1\}$ / $\mathbb R_{>0}$ |
| $\mathrm{TOI}_{lb}(s),d_s(t)$ | 体素 s 首碰时间下界 / 当前净距（含膨胀） | $\mathbb R_{\ge0}$ |
| $\bar v_s,\bar a_{max}$ | 危险体素保守速度界 / 最大机动加速度 | $\mathbb R_{\ge0}$ |
| $\tau_{react},\tau_{ctrl},\tau_h$ | 反应时延 / 受控制动时长 / 证书地平线 | $\mathbb R_{>0}$ |
| $\mathcal C_{cor},K_{rel}$ | 走廊相关体素集 / 其数量上界 | — / $\mathbb N_{\ge1}$ |
| $\hat\sigma_{frag},\hat\sigma_{startle},\eta_s$ | 脆弱度 / 惊扰度 / 生物权重 | $[0,1]$ |
| $\sigma_{sem}(s),\alpha_4$ | 体素语义脆弱度 / 语义膨胀系数 | $[0,1]$ / $\mathbb R_{\ge0}$ |
| $h_{sem}^{distill},\bar d_{sem}$ | 蒸馏语义头 / KL 漂移阈值 | — / $\mathbb R_{\ge0}$ |
| $\mathrm{AoI}_{sem},A^{sem}_{hard}$ | 语义证据年龄 / 语义硬陈旧阈值 | $\mathbb R_{\ge0}$ |
| $B_{ccd},B_{query},B_{ctrl},B_{slack}$ | 快回路预算分解 | $\mathbb R_{>0}$，和为 15 ms |
| $T_{cache}$ | 缓存证书连续可用上限 | $\mathbb N_{\ge1}$ |
| $n_{dev}$ | 机动突变判定连续 tick 数 | $\mathbb N_{\ge1}$ |
| CERT-IVAS / C74–C76 | 三证书安全栈 / 三新机制 | 框架 / 机制 |

## 4. 正确性论证（骨架）

**引理 12（区间无碰 / 证书可靠性）**：设 (a) agent 轨迹段速度 ≤ 计划上界 $\hat v$；(b) 每个动态危险体素真实速度 $\|v_s\|\le\bar v_s$；(c) 走廊预筛用 AABB 超近似。则 $\mathrm{Cert}_{TOI}$ 成立 ⟹ $[t,t+\tau_{react}]$ 内 agent 包络与任一危险体素膨胀包络无交。证明：首碰时刻相对位移 ≥ $d_s(t)$ 而相对速度 ≤ $\hat v+\bar v_s$，故首碰时间 ≥ $\mathrm{TOI}_{lb}(s)=d_s(t)/(\hat v+\bar v_s)$；证书要求 $\min_s\mathrm{TOI}_{lb}>\tau_{react}+\tau_{ctrl}+\varepsilon_{TOI}$，故反应窗内无碰。走廊外体素由 AABB 不交排除（超近似不漏）。∎

**引理 13（语义单项不降级）**：$\sigma_{sem}(s)\in[0,1]$ 且 CalOK 失败（KL 漂移 / 过龄 / ECE 超阈 / VLA 超时）即置零；$\alpha_4\ge0$。故含语义项的 $\Delta\ge$ 不含语义项的 $\Delta$；VLA 全失效时行为与 C1–C73 逐位一致。∎

**引理 14（预算降级单调）**：降级链每级危险集 ⊇ 上一级（AABB 超近似 ⊇ 体素球；缓存证书随 tick 衰减收紧）；watchdog 独立于业务逻辑在模块入口强制，单 tick ≤ ΣB = 15 ms（构造）。故降级只增保守、绝不超时。∎

**定理 4（三证书合取的端到端安全）**：在继承核（引理 3–11）+ 引理 12–14 下：任意单点失效（VLA 断 / CCD 超时 / 速度界失真被突变监控捕获）→ 系统落入 {C1–C73 等价行为, 更保守行为}；机动突变持续时证书强制失效转为 β 提档保守；15 ms 与 $\Delta_{floor}\ge0$ 在所有条件下构造保持。∎

## 5. 当前最大风险

**C74 的证书是「模型信任型」而既有兜底全是「无模型信任型」：若对端机动突变（急转/急停）而 AoI 尚小，保守速度界 $\bar v_s$ 低估会导致假阴性证书（实际已不安全但证书仍成立）——这是三机制中唯一可能「错标安全」的路径，其余全部单向保守；防线是加速度残差突变监控 + $\varepsilon_{TOI}$ 裕量 + 突变即强制失效 + $A_{hard}$ 联动缩短 + 缓存证书衰减上限，但「模型错而证书成立」的 corner case 仍是本轮 principal risk。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 3 轮设计产物（CERT-IVAS：三证书安全栈，C74–C76 时间碰撞证书 / VLA 语义脆弱度先验 / 分层低延迟推理与预算包络，叠加 C1–C73）

## 0. 算法伪代码

### 算法 35：CERT-IVAS 双时间尺度主循环（C74–C76，外层包装算法 34/33/31/32）

```
输入：本地点云 P_t, 轨迹窗 τ_t, goal, 危险记忆库 M, 元策略 ψθ, 胶囊库 {Φj},
      远程证据流 {(C_k,t_k,odo_k)}, 链路统计, 冻结 VLA f_VLA（异步线程）,
      预算表 {B_ccd,B_query,B_ctrl,B_slack}, 证书参数 (τ_react,τ_ctrl,ε_TOI)
输出：融合危险图 C̃_unsafe + 保守速度界 {v̄_s}（100 Hz 硬模查询）,
      时间碰撞证书 Cert_TOI, 语义场 Σ_sem, 预算降级级别

  // 慢回路（1 Hz，独立线程；漂移/意图突变/链路事件触发）
 1: h ← TrunkForward(P_t, τ_t)                          // C72 共享干骨（继承，+sem 头）
 2: AsyncFire(f_VLA, 关键帧, 开放词汇提示)               // C76 异步，不阻塞主循环
 3: for m in heads: if HH_m = 0: output_m ← h_m^exp(·)  // C72 头健康门控（继承）
 4: (β, λ, α2, α3, α4, τ_reg) ← h_meta(h, z_t, 链路状态) // 元策略新增 α4 输出
 5: σ_sem(s) ← DistillHead(h_sem|if CalOK: KL≤d̄_sem ∧ AoI_sem≤A_sem_hard)
 6:    else: σ_sem ← VLA-last(异步完成值, if AoI_sem OK) else 0      // 引理 13
 7: for k in M_top ∪ ActiveRemote():
 8:     (g_k*, κ_k) ← CoarseToFineRegister(P_t, P_k)     // A62 继承
 9:     if k 远程: g_k* ← DelayCompensate(g_k*, odo_k, A_k)   // C73 继承
10: K_τ ← {k : κ_k ≥ τ_reg};  Φ* ← CapsuleRetrieve(...)  // 继承
11: if ¬(ContextOK(Φ*) ∧ |β−β_Φ*|≤ε_β ∧ ConstitutionOK(Φ*)): β_eff ← 1.0
12: Δ_floor ← β_eff·Δ_max
13: C̃_unsafe ← FuseUnion({g_k*(C_k)}, K_τ)
14: for s ∈ C̃_unsafe.support:                          // 六项膨胀（第四项 = C75）
15:     ρ ← IntentRelevance(s, z_t);  Ã(s) ← min(1, A*(s)/A_hard)   // 继承
16:     Δ(s) ← Δ_floor + λ·ρ_total·(1−ĉ) + α2·H + α3·Ã + α4·σ_sem(s)
17:     V[s].r ← r0·(1+Δ(s))
18:     v̄_s ← ‖v_s^odo‖ + ā_max·A*(s)                   // C74 保守速度界（AoI 联动）
19:     if 残差突变 |a_obs−a_pred| 连续 n_dev 超阈: V[s].cert_ban ← 1   // 防假阴性
20:     if ĉ(s)<c_min ∨ A*(s)>A_hard: V[s].tag ← UNKNOWN(T_obs)     // 继承
21: publish C̃_unsafe, {v̄_s}, Σ_sem, (β_eff, Δ_floor)

  // 快回路（100 Hz，算法 31 骨架 + 证书 gate + 预算 watchdog）
22: t0 ← now
23: C_cor ← SweepAABB(计划轨迹段, v̂) ∩ 栅格索引          // C74 走廊预筛
24: for s ∈ C_cor（跳过 cert_ban）: TOI_lb(s) ← d_s(t)/(v̂+v̄_s)
25: Cert_TOI ← min TOI_lb > τ_react+τ_ctrl+ε_TOI        // 时间碰撞证书
26: if elapsed > B_ccd: 模式 ← AABB 扫掠（超近似）        // C76 降级链 L1
27: I_hard ← Query(C̃_unsafe_cache, s_rel) ∧ (v_sep ≥ τ_sep)   // 继承，最高优先级
28: if I_hard: 急停路径（继承 LACAI 硬模行为）
29: elif ¬Cert_TOI: 分级反应 ← RLSC(降速 → 停 → β_eff 提档)    // 证书 gate
30: if cached 模式连续 > T_cache ticks: 强制减速 + β 提档      // 降级链 L2 上限
31: if elapsed(总) > B_ccd+B_query+B_ctrl: 本 tick 冻结非关键计算
32: 软模 UEMB rollout / RLSC / VALC GateCol 不变（10 Hz，预算 B_soft 外）
33: publish Cert_TOI, 降级级别；watchdog 记录 P99.9 → 离线

  // 离线管线（每部署周期 / 每夜，集群）
34: h_sem^distill ← MT-Retrain(VLA 语义场为监督, PCGrad+不确定性加权)   // A75
35: (τ_react, τ_ctrl) ← 台架标定;  ε_TOI ← 自适应裕量(P99.9, 速度分布)
36: 场景库 ← C71 红队新增「机动突变」「薄障碍走廊」「开放词汇脆弱物」族
37: 预算包络再平衡（15 ms 硬上限不动，仅内部分配）
```

### 算法 A74：保守推进时间碰撞证书

```
输入：计划轨迹段 x[t, t+τ_h]（速度上界 v̂）, 危险体素 {c_s, r_s, v̄_s, Δ(s)}, cert_ban
 1: C_cor ← SweepAABB(x[t,t+τ_h], v̂) ∩ GridQuery        // O(K_rel)，K_rel ≤ 32
 2: for s ∈ C_cor:
 3:     if cert_ban[s]: Cert 失效（强制）; continue       // 突变监控兜底
 4:     d_s ← ‖x(t)−c_s‖ − (r0·(1+Δ(s)) + r_s)
 5:     if d_s ≤ 0: 触发 I_hard 路径（已含于硬模）; continue
 6:     TOI_lb(s) ← d_s / (v̂ + v̄_s)                     // 首碰时间下界
 7: Cert_TOI ← (min_s TOI_lb(s) > τ_react + τ_ctrl + ε_TOI)
 8: if ¬Cert_TOI: 发分级反应请求（降速 → 停 → β_eff 提档），注入 RLSC
 9: return Cert_TOI, {TOI_lb}
```

### 算法 A75：VLA 语义先验提取与蒸馏校准

```
输入：关键帧图像 I_t, 深度/位姿（投影到体素网格）, 冻结 f_VLA, 蒸馏头 h_sem^distill
 1: (异步线程) {o, ŝ_frag(o), ŝ_startle(o)} ← f_VLA(I_t, 开放词汇提示模板)
 2: Σ_sem ← OpenVocabSegment→VoxelProject({ŝ})           // 体素级语义场
 3: AoI_sem ← t_recv − t_VLA;  if AoI_sem > A_sem_hard: Σ_sem ← 0
 4: KL ← KL(h_sem^distill ‖ VLA-last);  if KL > d̄_sem: CalOK ← 0 → Σ_sem ← 0
 5: else: CalOK ← 1;  σ_sem(s) ← max(ŝ_frag, η_s·ŝ_startle)·CalOK
 6: 慢回路在线用 h_sem^distill（<1 ms）；VLA 每秒校准一次（ECE 滚动更新）
 7: return Σ_sem, CalOK, AoI_sem
```

### 算法 A76：预算包络 watchdog 与单调降级

```
输入：预算表 {B_ccd, B_query, B_ctrl, B_slack}（Σ = 15 ms 硬上限）, 各模块计时器
 1: for 模块 i ∈ {ccd, query, ctrl}:
 2:     t_i ← 入口记时;  if elapsed(t_i) > B_i: 触发降级信号（本 tick 不重试）
 3: 降级链：L0 precise CCD → L1 AABB 扫掠（⊇ 真实体素集，不漏报）
 4:          → L2 cached 证书（连续 > T_cache ticks → 强制减速 + β 提档）
 5: 每级危险集 ⊇ 上一级 → 单调保守（引理 14）
 6: P99.9 记录 → 尾延迟证书；超阈 → 收紧内部分配（硬上限不可突破）
 7: return 降级级别, 预算遥测
```

### C74 时间碰撞证书要点

1. **保守速度界**：$\bar v_s=\|v_s^{odo}\|+\bar a_{max}A^*(s)$——年龄越大允许不确定速度越大，与引理 11 同源；cert_ban 体素直接视为证书失效。
2. **走廊预筛**：扫掠 AABB 超近似，O(K_rel) 均摊 O(1)（K_rel ≤ 32 硬上界，走 B_ccd 预算）。
3. **证书失效 ≠ 必碰撞**：只是「不再能证明安全」→ 按危险处理；分级反应插在 I_hard 之后、软模之前。

### C75 VLA 语义脆弱度先验要点

1. **冻结 + 异步 + 蒸馏三钉**：VLA 百 ms 级推理严格隔离在异步线程；蒸馏头挂 C72 干骨第六头在线用；VLA 每秒校准一次。
2. **三重校准门**：KL 一致性 ∧ AoI_sem ≤ A_sem_hard ∧ ECE 滚动 ≤ 阈；任一失败 σ_sem ≡ 0——行为与 C1–C73 逐位一致。
3. **单向性**：幻觉只造成过度保守（把纸箱标贵重），构造上不可能因 VLA 而更激进。

### C76 预算包络要点

1. **15 ms 从实测变构造**：预算分解 + 入口 watchdog + 本 tick 不重试，超时只能降级不能堆积。
2. **降级单调保守**：AABB ⊇ 体素球（不漏报）、缓存证书带 T_cache 衰减上限（超限强制保守反应）。
3. **VLA 延迟被 AoI 吸收**：语义证据也带年龄，超龄置零——慢回路零阻塞，引理 11 语义版自动成立。

## 2. 形式化定义

### 2.1 C74 保守推进与时间碰撞证书

$$\bar v_s=\|v_s^{odo}\|+\bar a_{max}A^*(s),\qquad
\mathcal C_{cor}=\{s:\mathrm{SweepAABB}(x[t,t+\tau_h],\hat v)\cap\mathrm{AABB}(s)\neq\emptyset\}$$
$$\mathrm{TOI}_{lb}(s)=\frac{d_s(t)}{\hat v+\bar v_s},\quad d_s(t)=\|x(t)-c_s\|-\big(r_0(1+\Delta(s))+r_s\big),\qquad
\mathrm{Cert}_{TOI}\iff\min_{s\in\mathcal C_{cor}\setminus\mathrm{ban}}\mathrm{TOI}_{lb}(s)>\tau_{react}+\tau_{ctrl}+\varepsilon_{TOI}$$
机动突变（$|a_{obs}-a_{pred}|$ 连续 $n_{dev}$ 超阈）⟹ cert_ban ∧ 膨胀跳档；优先级 $I_{hard}>\mathrm{Cert}_{TOI}>$ 软模。

### 2.2 C75 语义脆弱度与校准

$$\sigma_{sem}(s)=\max_{o\ni s}\big(\hat\sigma_{frag}(o),\eta_s\hat\sigma_{startle}(o)\big)\cdot\mathrm{CalOK}$$
$$\mathrm{CalOK}=\mathbf 1\big[\mathrm{KL}(h_{sem}^{distill}\|h_{VLA})\le\bar d_{sem}\wedge\mathrm{AoI}_{sem}\le A^{sem}_{hard}\wedge\mathrm{ECE}^{roll}_{sem}\le\bar\epsilon_{sem}\big],\qquad
\Delta(s)\mathrel{+}=\alpha_4\sigma_{sem}(s),\ \alpha_4\ge0$$

### 2.3 C76 预算包络与降级链

$$\sum_i B_i+B_{slack}=15\,\mathrm{ms},\qquad
\mathcal D:\ \mathrm{precise}\to\mathrm{AABB}(\supseteq\text{真实集})\to\mathrm{cached}(\text{衰减},T_{cache}\text{ 上限})$$
watchdog 入口强制、本 tick 不重试；降级每级危险集 ⊇ 上一级。

### 2.4 继承核（不变式）

Δ_floor、胶囊六元组校验、ρ_total（A68/A69）、I_hard、UNKNOWN 兜底、LACAI/RLSC/VALC、C71 场景库、C72 一骨多头 + 门控、C73 AoI + 降级阶梯全部原样；本轮仅追加非负第四项、计划级证书 gate、系统级 watchdog，引理 3–11 前提不变。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 部署频率 |
|---|---|---|---|
| 走廊预筛 + 保守推进（C74） | $O(K_{rel})$，$K_{rel}\le32$ 硬上界（≈1–2 ms，受 $B_{ccd}$ 强制） | $O(K_{rel})$ | 100 Hz |
| AABB 扫掠降级（C76 L1） | $O(K'_{box})$ 更小 | $O(K'_{box})$ | 降级时 |
| 缓存证书衰减（C76 L2） | $O(1)$ | $O(1)$ | 降级时 |
| 硬模查询（继承） | $O(1)$/agent | $O(1)$ | 100 Hz |
| watchdog + 预算记账（C76） | $O(1)$/tick | $O(1)$ | 100 Hz |
| VLA 全量前向（C75） | 80–150 ms，**异步线程**，不阻塞 | $O(1)$ 峰值 | 1 Hz |
| 蒸馏语义头（C75） | $O(d_h\cdot d_{sem})$ <1 ms | $O(d_{sem})$ | 1 Hz |
| 语义场体素投影 | $O(\|\mathcal V\|)$ | $O(\|\mathcal V\|)$ | 1 Hz |
| 保守速度界更新 | $O(\|\mathcal V_{dyn}\|)$ | $O(\|\mathcal V_{dyn}\|)$ | 1 Hz |
| 共享干骨 + 多头 + 门控（继承 C72） | $O(\|P_t\|d)$ | $O(d)$ | 1 Hz |
| 配准 + 延迟补偿 + AoI 场（继承 C73） | 同 R2 | 同 R2 | 1 Hz |
| 红队生成 / 多任务重训 / VLA 蒸馏（离线） | 集群 | — | 离线 |
| 软模（UEMB + RLSC + VALC） | 同 R21 | 同 R21 | 10 Hz |
| **控制回路总计** | **≤ 15 ms @ 100 Hz（C76 构造保证，非实测）** | — | — |

## 4. 正确性论证（论证骨架）

**引理 12（区间无碰 / 证书可靠性）**：设 (a) 轨迹段速度 ≤ $\hat v$；(b) $\|v_s\|\le\bar v_s$（保守速度界成立）；(c) 走廊预筛 AABB 超近似。则 $\mathrm{Cert}_{TOI}$ 成立 ⟹ $[t,t+\tau_{react}]$ 内 agent 包络与任一危险体素膨胀包络无交。证明：首碰时刻相对位移 ≥ $d_s(t)$，而相对速度 ≤ $\hat v+\bar v_s$，故首碰时间 ≥ $d_s(t)/(\hat v+\bar v_s)=\mathrm{TOI}_{lb}(s)$；证书条件 $\min_s\mathrm{TOI}_{lb}>\tau_{react}+\tau_{ctrl}+\varepsilon_{TOI}$ 保证反应窗内无碰且来得及停。走廊外体素 AABB 与扫掠 AABB 不交，超近似故不漏。∎

**引理 13（语义单项不降级）**：$\sigma_{sem}\in[0,1]$ 且 CalOK 失败即置零；$\alpha_4\ge0$。故含语义项 $\Delta\ge$ 不含；VLA 全失效（超时/漂移/过龄）时行为与 C1–C73 逐位一致。∎

**引理 14（预算降级单调）**：降级链每级危险集 ⊇ 上一级（AABB 超近似；缓存证书按 tick 衰减收紧，$T_{cache}$ 上限后强制保守反应）；watchdog 独立于业务逻辑、入口强制、本 tick 不重试，故单 tick ≤ ΣB = 15 ms（构造），且降级只增保守、绝不漏报。∎

**命题 5（假阴性证书的监控兜底）**：引理 12 依赖条件 (b)。机动突变监控以 $|a_{obs}-a_{pred}|$ 连续 $n_{dev}$ tick 超阈为触发，将可疑体素 cert_ban（证书对其强制失效）并膨胀跳档；同时 $\varepsilon_{TOI}$ 裕量与 $A_{hard}$ 联动缩短提供第二、三道防线。故条件 (b) 失真在监控窗口内被转化为「证书失效」（保守方向），错误证书的存续时长被压到 $O(n_{dev}\cdot 10ms)$ 量级。∎

**定理 4（三证书合取的端到端安全）**：在继承核（引理 3–11）+ 引理 12–14 + 命题 5 下：任意单点失效落入 {C1–C73 等价行为, 更保守行为}；多级组合失效沿降级链单调收敛到 β=1 conservative；15 ms、$\Delta_{floor}\ge0$、UNKNOWN 兜底在所有条件下构造保持。∎

**已知失效模式（非上述论证覆盖，接第 2 轮 1–6）**：
7. **保守速度界失真 → 假阴性证书**（principal risk，见命题 5 与第 7 节）：监控窗口内的残余风险无法完全消除，只能压短存续时长。
8. **VLA 分布外幻觉 → 保护错位**：把高语义风险标在错误物体上。缓解：置信温度缩放 + 低分不标记 + 语义场只在 $\hat\sigma$ 高置信区注入；错位的代价仍是「过度保守」，不破坏单向性。
9. **持续负载 → 慢性粗模式漂移**：长期停留在 L1/L2 降级形成「乐观惯性」。缓解：降级连续时长遥测 + $T_{cache}$ 上限 + 粗模式超 $T_{max}$ 强制 β=1。
10. **蒸馏头与 VLA 漂移 → 语义失真**：KL 阈值过松。缓解：滚动 ECE 联动收紧 + 头健康门控（继承 C72）+ 校准失败即置零。
11. **机型异构算力 → 预算包络不匹配**：舰队内低端机型跑不动 K_rel=32。缓解：预算包络按机型档案实例化（C72 机型条件 token 同源），低端机自动收紧 K_rel 与 τ_h——收紧只会更保守。

## 5. 符号表（第 3 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $\mathrm{Cert}_{TOI},\varepsilon_{TOI}$ | 时间碰撞证书 / TOI 安全裕量 | $\{0,1\}$ / $\mathbb R_{>0}$ |
| $\mathrm{TOI}_{lb}(s),d_s(t)$ | 首碰时间下界 / 当前净距（含膨胀） | $\mathbb R_{\ge0}$ |
| $\bar v_s,\bar a_{max}$ | 保守速度界 / 最大机动加速度 | $\mathbb R_{\ge0}$ |
| $\tau_{react},\tau_{ctrl},\tau_h,\hat v$ | 反应时延 / 制动时长 / 证书地平线 / 计划速度上界 | $\mathbb R_{>0}$ |
| $\mathcal C_{cor},K_{rel}$ | 走廊相关体素集 / 数量上界 | — / $\mathbb N$ |
| $\hat\sigma_{frag},\hat\sigma_{startle},\eta_s$ | 脆弱度 / 惊扰度 / 生物权重 | $[0,1]$ |
| $\sigma_{sem},\alpha_4$ | 体素语义脆弱度 / 语义膨胀系数 | $[0,1]$ / $\mathbb R_{\ge0}$ |
| $h_{sem}^{distill},\bar d_{sem}$ | 蒸馏语义头 / KL 漂移阈值 | — / $\mathbb R_{\ge0}$ |
| $\mathrm{AoI}_{sem},A^{sem}_{hard}$ | 语义证据年龄 / 语义硬陈旧阈值 | $\mathbb R_{\ge0}$ |
| $\mathrm{CalOK}$ | 语义校准门 | $\{0,1\}$ |
| $B_{ccd},B_{query},B_{ctrl},B_{slack}$ | 预算分解（和 = 15 ms） | $\mathbb R_{>0}$ |
| $T_{cache},T_{max},n_{dev}$ | 缓存上限 tick / 粗模式上限时长 / 突变判定窗口 | $\mathbb N$ |
| cert_ban | 机动突变监控的证书禁用标记 | $\{0,1\}$ |
| CERT-IVAS / C74–C76 | 三证书安全栈 / 三新机制 | 框架 / 机制 |

## 6. 实验设计

### 6.1 平台

继承第 1–2 轮全部（跨场景点云库、意图标注库、价值偏好评测舱、域随机化集群、多机编队通信试验台 0–500 ms 延迟/0–30% 丢包/时钟失步/中断、红队场景生成管线、多任务训练框架）+ **薄障碍隧道效应测试集**（3 cm 杆 / 栏杆 / 1.5–3 m/s 横穿行人臂，含高速场景）+ **开放词汇语义场景集**（玻璃门、热汤推车、气球儿童、精密仪器货架…每族 ≥ 50 例，含对抗相似物）+ **VLA 推理台**（冻结开源 VLA + 开放词汇分割头，量化部署档）+ **负载注入台**（CPU 竞争 0–70%、慢回路超载、GC 抖动）。

### 6.2 任务与预期结果

- **T68（时间碰撞证书，C74）**：薄障碍测试集上隧道漏检 = 0（基线纯体素硬模漏检 ≥ 30%）；TOI 下界相对误差 ≤ 5%；误触发率（证书失效但实际无碰）≤ 3%；注入机动突变后错误证书存续 ≤ n_dev·10 ms + 1 tick（命题 5）；快回路 P99 ≤ 15 ms 全程。
- **T69（语义脆弱度先验，C75）**：开放词汇脆弱物碰撞率 ↓ ≥ 50%（相对 α4=0）；相似对抗物误标率 ≤ 5%；蒸馏头 vs VLA 一致性 KL ≤ d̄_sem 且在线耗时 <1 ms；VLA 断供/过龄注入时行为与 C1–C73 逐位一致（引理 13 验证）；α4 全开时既有 T54–T67 指标零回退。
- **T70（预算包络，C76）**：负载注入下快回路超时率 = 0（watchdog 降级生效）；降级序列漏检率单调不增（引理 14 验证）；P99.9 ≤ 15 ms；粗模式连续 > T_max 强制 β=1 触达率 100%；VLA 异步注入下慢回路主循环周期抖动 ≤ 2 ms。
- **端到端不回退**：继承 T54–T67 全部指标（15 ms、召回 0.95、意图相关区召回、β 下放一致率、认证域/多任务/AoI 各项）。

### 6.3 基线

B102 = SMD-IVAS 完整（C71–C73）；B103 = +C74（证书）；B104 = +C75（语义）；B105 = +C76（预算）；B106 = CERT-IVAS 完整；B107 = CERT-IVAS − 突变监控（消融，预期暴露假阴性证书风险，验证命题 5 必要性）。

### 6.4 评估指标

继承全部 + 新增：TOI 下界误差分布、证书误触发/漏触发率、错误证书存续时长、隧道漏检数、语义脆弱物碰撞率与误标率、蒸馏-VLA KL 轨迹、VLA 异步时延分布与主循环抖动、预算降级级别时序、粗模式累计时长、P99.9 尾延迟。

## 7. 当前最大风险

**C74 引入了整个体系第一张「模型信任型」证书（其余兜底全是「无模型信任型」）：保守速度界 $\bar v_s$ 依赖里程计与 AoI 的机动假设，对端急转/急停且 AoI 尚小时可能出现假阴性证书——实际已不安全但证书仍成立，这是三机制中唯一可能「错标安全」的路径（C75/C76 及全部继承机制均单向保守）；防线是加速度残差突变监控（cert_ban）+ $\varepsilon_{TOI}$ 裕量 + $A_{hard}$ 联动 + $T_{cache}$ 衰减上限，把错误证书存续压到监控窗口量级，但该窗口内的残余风险仍是本轮 principal risk。**
<!-- ARTIFACT:END -->