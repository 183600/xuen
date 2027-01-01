# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 10 轮（灵感词：开放词汇 / 真实世界泛化 / 中间件）

> 检索日期：2027-01-01。本轮承接 POSE-VIEW-OPEN（第 9 轮，多视角末端位姿互验 + 位姿-证书耦合 + 开源模块化安全栈），在其上叠加「开放词汇语义网关（把固定指令集 L_t 的闭集假设换成任意自然语言到安全约束的开放词汇映射，单向阀只收紧，未知语义退保守集）、真实世界泛化孪生与符合安全边际（把单一仿真孪生换成域随机化孪生集合，用多视角位姿+F/T 联合估计 sim2real 间隙，符合预测给出 (1−α) 安全边际，注入证书集）、中间件安全隔离与确定性看门狗（ROS 2 DDS 中间件层独立看门狗与熔断，QoS 确定性调度，故障隔离与 fail-stop 不依赖应用层）」，合称 **OV-GEN-MW**（Open-Vocabulary · Generalization · Middleware）。**OV-GEN-MW 三义：开放即可泛（指令不再限于预置词汇，泛化到新对象、新任务、新场景）、泛即可信（孪生集合 + sim2real 间隙 + 符合边际，让安全证书在真实世界分布下仍成立）、中间即可控（安全在中间件层隔离与熔断，不押在单一应用节点）。不推翻 POSE-VIEW-OPEN 的「前置证书 + 多视角位姿闸 + 开源栈」骨架，只做三处外科手术：① 语义层换开放词汇网关（A13 → A22，U_instr 由 E_ov/D_ov 生成，只收紧）；② 孪生层换泛化集合与符合边际（A16/A21 → A23，T → {T^(d)}，U_L2 → U_L2^conf，g_twin → g_twin'）；③ 中间层加安全看门狗（A20 → A24，mw_guard 独立于 cert_shield/twin_shadow/pose_verify/sem_ground，DDS 层熔断）。**

## 0. 一句话判断

**本轮聚焦正面封堵第 9 轮遗留的「指令闭集脆弱」「孪生单一域隙」「应用层安全单点」三大风险：第 9 轮把安全边际、预演裁决、位姿互验都押在「已知指令集 + 单一仿真孪生 + 应用层节点」上，一旦出现未预置指令、真实世界分布漂移、或关键应用节点失效，证书会发假通行证、安全边际在真实世界被悄悄放松、故障无法隔离。本轮三个灵感词各递来一道闸：开放词汇说「任意自然语言指令都要映射到安全约束，未知只收紧不放松」；真实世界泛化说「单一仿真域不可信，域随机化集合 + sim2real 间隙 + 符合边际才是真实世界下的安全底线」；中间件说「安全不能只押在应用节点，必须下沉到 ROS 2 DDS 中间件层做独立看门狗与熔断」。**

## 1.1 直觉与动机：开放词汇、真实世界泛化、中间件安全

第 9 轮 POSE-VIEW-OPEN 解决了「孪生自指裁判」与「位姿单一信源」，但留下三层更深的脆弱：

1. **指令闭集脆弱：安全边际只对预置指令成立。** 第 9 轮的语义融合 A13 与指令槽位约束 U_instr 针对的是固定、有限的指令集 L_t。真实世界操作中，用户可下达任意自然语言（「把那个蓝色的杯子轻轻放到桌角」），若指令编码器不认识某个对象/属性/动作，系统要么拒绝（能力损失，可接受），要么误映射为宽松约束（安全风险，不可接受）。直觉：**开放词汇指令必须映射到可验证的安全约束，且映射不确定时只收紧不放松。**
2. **孪生单一域隙：仿真安全不等于真实安全。** 第 9 轮的孪生 T 是单一仿真器，g_twin 与 U_twin 都在仿真分布下校准。真实世界存在摩擦、质量、延迟、相机标定、光照等分布漂移；仿真预演通过 ≠ 真实执行安全。直觉：**孪生应是域随机化集合，安全边际需依据 sim2real 间隙（由多视角位姿 + F/T 独立估计，与孪生正交）通过符合预测放大，使证书在真实世界分布下以 1−α 置信度成立。**
3. **应用层安全单点：一个节点失效，安全即失效。** 第 9 轮的 cert_shield/twin_shadow/pose_verify/sem_ground 都是应用层 ROS 2 节点，安全依赖它们全部正确运行。任一节点崩溃、卡死、被攻击，安全屏障可能失效。直觉：**安全必须下沉到中间件层，由独立于应用节点的 mw_guard 在 DDS 层做确定性看门狗与熔断，故障隔离与 fail-stop 不依赖应用层逻辑。**

## 1.2 三个新创新点（C20–C22，叠加 C1–C19）

- **C20 开放词汇语义网关（Open-Vocabulary Semantic Gateway）**：引入开放词汇指令编码器 E_ov 与语义解码器 D_ov，将任意自然语言指令 l_t 映射为结构化安全约束 U_instr(l_t) 与语义置信 c_sem；中间件节点 sem_ground 独立于孪生/视觉/证书节点，通过 DDS 严格类型化主题接收原始指令、输出约束。一向阀：U_instr 只与现有许可集交集（只收紧），c_sem < τ_sem 或未知语义标签 → 退 U_L0∩L1 最严保守集。
- **C21 真实世界泛化孪生与符合安全边际（Real-World Generalizable Twin + Conformal Safety Margin）**：孪生 T 由域随机化集合 {T^(d)}_{d=1..D} 组成（摩擦、质量、延迟、相机内外参扰动）；新增 sim2real 间隙探测器 Δ_sim2real(t) = ‖x̂_ee^{mv} − x̂_ee^{twin}‖ + ‖f^{meas} − f^{twin}‖（多视角位姿 + F/T，与孪生正交）；基于校准集的非一致性分数做符合预测，m_conf = Quantile_{1−α}({A_i}) 注入证书集，U_L2 扩展为 U_L2^conf；g_twin 乘 sim2real 衰减因子，g_twin' = g_twin · (1 − clip(Δ_sim2real/τ_sim2real, 0,1))。
- **C22 中间件安全隔离与确定性看门狗（Middleware Safety Isolation & Deterministic Watchdog）**：新增 ROS 2 DDS 中间件节点 mw_guard，独立于 cert_shield/twin_shadow/pose_verify/sem_ground；订阅全部安全关键话题（位姿、证书、指令、执行），运行固定周期 T_mw 的确定性看门狗；QoS 可靠+确定性调度，超时或任一安全节点心跳丢失/证书连续失败 → mw_guard 在中间件层直接发布 τ_safe=0 / 低功耗，绕过应用层；中间件配置（QoS、超时、看门狗阈值）版本化入 SBOM。这是第七枚 ACI 同型保险丝，且角色特殊：**它不依赖任何应用节点，故障隔离与 fail-stop 在中间件层完成。**

## 1.3 与第 9 轮的衔接

- A1–A21 全部原样保留，POSE-VIEW-OPEN 骨架不动。三处外科手术：① 语义层换开放词汇网关（A13 → A22，U_instr 由 E_ov/D_ov 生成，指令闭集 → 开放词汇）；② 孪生层换泛化集合与符合边际（A16/A21 → A23，T → {T^(d)}，U_L2 → U_L2^conf，g_twin → g_twin'）；③ 中间层加安全看门狗（A20 → A24，mw_guard 独立，DDS 层熔断）。
- 保险丝家族从六枚扩到七枚（+ mw_guard 中间件熔断），全部 ACI 同型模板复用——「一切先验都过前置证书 + 反馈保险丝 + 多视角位姿互验 + 开放词汇语义网关 + 真实世界符合边际 + 中间件中间熔断三/五/七闸」。
- 对抗再升级：R9 三套对抗流 → R10 新增 **开放词汇对抗指令**（注入未知/对抗性自然语言指令诱导宽松约束）、**真实世界分布漂移注入**（仿真-真实摩擦/质量/延迟/标定偏移）、**中间件节点故障注入**（杀死 cert_shield/pose_verify/sem_heartbeat 丢失、DDS 超时）三套对抗流。
- 能量账本不变，开放词汇编码计费入按需（指令到达时一次性），sim2real 间隙与 mw_guard 计费入 A12（轻量，每周期 O(1)）。

## 2. 形式化定义（叠加 ATLAS-CODEX + POSE-VIEW-OPEN 符号）

### 2.1 开放词汇语义约束（C20）

开放词汇指令编码与解码：
$$e_t = E_{ov}(l_t) \in \mathbb{R}^{d_e},\quad (U_{instr}(l_t),\ c_{sem}) = D_{ov}(e_t),\quad c_{sem}\in[0,1]$$
语义许可集与单向阀：
$$\mathcal{U}_{instr}(l_t) = \{u: \forall s \in \text{标签}(l_t),\ c_{sem}\ge\tau_{sem} \Rightarrow \text{约束}(s)\text{成立}\}$$
$$\mathcal{U}_{L2} \leftarrow \mathcal{U}_{L2} \cap \mathcal{U}_{instr}(l_t),\quad \text{只交集（只收紧），从不并集（从不放松）}$$
未知/低置信回退：
$$c_{sem} < \tau_{sem} \lor \text{未知标签} \Rightarrow \mathcal{U}_{instr}(l_t) \leftarrow \mathcal{U}_{L0}\cap\mathcal{U}_{L1}$$

### 2.2 真实世界泛化孪生与符合安全边际（C21）

域随机化孪生集合：
$$\mathcal{T} = \{T^{(d)}\}_{d=1}^{D},\quad T^{(d)} \sim p(\delta),\ \delta\in\{\text{摩擦,质量,延迟,K,R,t,光照}\}$$
sim2real 间隙（多视角位姿 + F/T，与孪生正交）：
$$\Delta_{sim2real}(t) = \|\hat x^{mv}_{ee}(t) - \hat x^{twin}_{ee}(t)\| + \|\hat f^{meas}(t) - \hat f^{twin}(t)\|$$
符合预测安全边际：校准集非一致性分数 $A_i=\|\text{pred}_i-\text{meas}_i\|$，取 $(1-\alpha)$ 分位数：
$$m_{conf} = \mathrm{Quantile}_{1-\alpha}(\{A_i\}),\quad \mathcal{U}^{conf}_{L2} = \mathcal{U}_{L2} \oplus m_{conf}\ (\text{边际外扩/收缩})$$
孪生信任衰减：
$$g'_{twin} = g_{twin}\cdot\big(1 - \mathrm{clip}(\Delta_{sim2real}/\tau_{sim2real},0,1)\big)$$

### 2.3 中间件安全隔离与确定性看门狗（C22）

中间件看门狗与熔断：安全节点集 $\mathcal{N}=\{cert\_shield,twin\_shadow,pose\_verify,sem\_ground\}$，心跳 $h_j(t)$，看门狗周期 $T_{mw}$，超时 $T_{to}$：
$$\mathrm{trip}(t) = \big[\exists j\in\mathcal{N}:\ t - h_j(t) > T_{to}\big]\ \lor\ \big[\text{证书校验连续失败}\big]$$
$$\mathrm{trip}(t) \Rightarrow \tau^{safe} = 0\ \text{(或低功耗)}\ \text{在 DDS 中间件层直接发布，绕过应用层}$$
QoS：安全关键话题 RELIABLE + 确定性调度，固定周期 $T_{mw}$。

## 3. 当前最大风险（一句话）

**开放词汇语义网关把「裁判」从固定指令集扩展为任意自然语言，但 E_ov/D_ov 自身可能对对抗性/未知语义给出过高置信的宽松约束，且 sim2real 间隙探测器与中间件看门狗都依赖传感器与 DDS 通信，若传感器系统性偏置或 DDS 被拥塞/攻击，三道闸可能「共谋」失效，安全边际在真实世界被集体误估，即「开放词汇约束误放松 + 泛化边际失效 + 中间件通信中断」叠加后的兜底失效风险。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · 第 10 轮设计产物（OV-GEN-MW：开放词汇语义网关、真实世界泛化孪生与符合边际、中间件安全隔离与确定性看门狗，承接 POSE-VIEW-OPEN/CODEX/ATLAS）

## 0. 算法伪代码

### 算法 17：OV-GEN-MW 部署主循环（继承算法 16 骨架，★ 标注本轮增量）

```
输入：POSE-VIEW-OPEN 全栈（算法 16），OV-GEN-MW 增量（开放词汇语义网关 A22、真实世界泛化孪生 A23、中间件安全看门狗 A24），
     政策集 P、孪生集合 T={T^(d)}、账本 D、N 路相机标定、SBOM、E_ov/D_ov、mw_guard
输出：τ_t^{final}, …, ★cert_t, ★g_twin, ★g_struct, ★g_pose, ★g_twin', ★x̂_ee^{mv}, ★Σ_mv, ★g_view,
     ★c_sem, ★U_instr, ★Δ_sim2real, ★m_conf, ★U_L2^conf, ★mw_trip, ★SBOM_t, ★D_t

// ── 阶段 1：会话启动（一次性）──
 1–13: 同算法 16 第 1–13 行（POSE-VIEW-OPEN 启动：CODEX 启动、多视角相机、开源栈、SBOM_0）  // 原样
14: sem_ground ← OpenVocabGateway.init(E_ov, D_ov, τ_sem)；mw_guard ← MiddlewareGuard.init(𝒩, T_mw, T_to)  // ★A22/A24
15: T ← TwinEnsemble.init({T^(d)} domain-randomized)；CalSet ← ∅（符合预测校准集）                // ★A23
16: SBOM_0 ← Hash(含 E_ov/D_ov/mw_guard 配置与中间件 QoS) 入账本头                                // ★A20/A24

// ── 阶段 2：部署主循环（100 Hz）──
17: State_t ← EstimateState(·)；d_t ← DriftGuard(·)                                                // 复用
18: (α_VLA, α_col, α_hc, α_cal, fallback) ← π_HRT(State ⊕ d_t ⊕ L_t ⊕ E/E_cap
    ⊕ mem_hit ⊕ cert_t ⊕ g_twin ⊕ g_pose ⊕ c_sem)                                                 // ★十维（+c_sem）
19: ★l_t_raw ← DDS 接收原始指令；(U_instr, c_sem) ← sem_ground(l_t_raw)；★U_instr 单向阀入 U_L2   // ★A22
20: τ_t^{sim} ← D4RTC_Cycle(·; α_VLA, α_col, α_hc)
21: 每 0.5 s：z_t ← r_ω^{enc}(·)；Δa^{rob} ← A7(·)；λ_t …；Δa^{emb} …                              // 复用
22: ★x̂_ee^{mv}, Σ_mv, r^{view}, g_view ← MultiViewPoseFuse(·)；★Δ_sim2real ← ‖x̂_ee^{mv}−x̂_ee^{twin}‖+‖f^{meas}−f^{twin}‖  // ★A19/A23
23: ★g_twin' ← g_twin·(1−clip(Δ_sim2real/τ_sim2real,0,1))；★m_conf ← Quantile_{1−α}(CalSet)；★U_L2^conf = U_L2 ⊕ m_conf  // ★A23
24: U_L2 ← A16.Certify(·) ∩ A19.PosePermit(·) ∩ A22.U_instr(l_t) ∩ U_L2^conf                      // ★四重证书交集
25: m_t（含 m^{pose}_t, m_conf）入账本；★SBOM_t 入账本头                                          // ★A20/A24
26: τ_t^{QP} ← WBC-QP(…; C_safe ∩ U_L2)；τ_t^{final} ← QP_Project(·)                              // 复用
27: Δ_task,t ← …；L_t ← TrustLadder(·)；s_t ← …；ρ_{t+1} ← ACI-Update                              // 复用
28: if 新指令 l_t: A13.SemanticFusion(·)；★A22.单向阀检查（只收紧）                                // ★A22
29: if 交互事件 e_t: A14.Fingerprint/LoopDetect；★晋升需 A17.双通 + A21.位姿闸 + A22.语义网关    // ★三闸
30: 每 1 s：A14.FactorGraphSolve → Δξ 回注 EKF；★T.TwinEnsembleSync1Hz({T^(d)}, State, ξ̂, â)；    // ★A23
    ★A19.MultiViewSync；★A23.CalSet 更新（非一致性分数入校准集，滑动窗）                        // ★A23
31: if 接触相: EKFUpdate 吸收 (ξ,a)；节点 m_cur 更新                                                // 复用
32: 每 1 s：θ ← A15b.DecisionConformal(·)；★大步晋升需 A17.双通 + A21.位姿闸 + A22.语义网关        // ★三闸
33: mw_guard.Heartbeat(·)；★若 mw_guard.trip() → τ_t^{final} ← τ_safe=0/低功耗（中间件层熔断）    // ★A24
34: D.append(t, x, l, θ, g_*, m_t, τ_t, 活动集摘要, 预演裁决, SBOM_t)                              // ★A20/A24
35: if 异常: A18.Attribute(·) → 定向纠偏；★探试动作限 L0∩L1∩U_pose∩U_instr 最大边际子集          // ★四重兜底
36: (s*, k_eff, info/J) ← π_sched^E(…)；if T_go·ē_worst > E_t − E_rsv: 强制 dock                  // 复用
37: return τ_t^{final}, …, ★c_sem, ★U_instr, ★g_twin', ★Δ_sim2real, ★m_conf, ★U_L2^conf,
    ★mw_trip, ★SBOM_t, ★D_t
```

### 算法 A22：OpenVocabGateway（开放词汇语义网关，指令到达时 + 每周期审计）

```
状态：E_ov（开放词汇编码器）、D_ov（语义解码器）、τ_sem、已知标签集 S_known
输入：原始自然语言指令 l_t_raw
 1: e_t ← E_ov(l_t_raw)；(U_instr, c_sem, 标签集 S_t) ← D_ov(e_t)
 2: 若 c_sem < τ_sem ∨ S_t ⊄ S_known ∃ 未知标签：U_instr ← U_L0∩L1（最严保守集），标记「语义不可信」
 3: 单向阀：U_instr 仅与 U_L2 交集（只收紧），从不与 U_L2 并置/替换（从不放松）
 4: 输出 U_instr, c_sem, S_t，供证书层与 HRT（c_sem 入十维状态）
输出：U_instr, c_sem, S_t, 语义可信标志
```

### 算法 A23：TwinEnsemble+ConformalMargin（真实世界泛化孪生与符合安全边际，1 Hz + 每周期）

```
状态：孪生集合 {T^(d)}_{d=1}^D、域随机化参数 p(δ)、校准集 CalSet（滑动窗）、α、τ_sim2real
输入：x̂_ee^{mv}, f^{meas}、各 T^(d) 预测 x̂_ee^{twin,d}, f^{twin,d}
 1: 选主孪生 d* = argmin_d ‖x̂_ee^{mv} − x̂_ee^{twin,d}‖（或加权集合预测均值 x̂_ee^{twin}）
 2: Δ_sim2real(t) = ‖x̂_ee^{mv} − x̂_ee^{twin}‖ + ‖f^{meas} − f^{twin}‖
 3: 非一致性分数 A_t = Δ_sim2real(t) 入 CalSet（滑动窗，上限 N_cal）
 4: m_conf = Quantile_{1−α}(CalSet)；U_L2^conf = U_L2 ⊕ m_conf（证书边际外扩 m_conf）
 5: g_twin' = g_twin · (1 − clip(Δ_sim2real/τ_sim2real, 0, 1))
 6: 输出 x̂_ee^{twin}, Δ_sim2real, m_conf, U_L2^conf, g_twin'
输出：x̂_ee^{twin}, Δ_sim2real, m_conf, g_twin', U_L2^conf
```

### 算法 A24：MiddlewareGuard（中间件安全隔离与确定性看门狗，每周期 T_mw）

```
状态：安全节点集 𝒩={cert_shield,twin_shadow,pose_verify,sem_ground}、心跳 h_j、T_mw、T_to、QoS 可靠+确定性
输入：各安全节点心跳、证书校验状态、DDS 话题
 1: 每 T_mw 周期：采集 h_j(t)、cert_ok(t)、DDS 通信状态
 2: trip ← [∃j: t−h_j(t) > T_to] ∨ [cert 校验连续失败] ∨ [DDS 超时/拥塞]
 3: 若 trip：在 DDS 中间件层直接发布 τ_safe=0（或低功耗），绕过应用层；标记 mw_trip=1
    否则：τ_t^{final} 正常透传，mw_trip=0
 4: 故障隔离：trip 后进入冷却窗口 T_cool，需所有节点心跳恢复 + 证书连续通过才解除
 5: 审计：QoS/超时/看门狗阈值版本化入 SBOM；每周期 mw_trip 入账本
输出：mw_trip, τ_safe（若 trip）
```

## 1. 集合与模型规格（第 10 轮增量）

**开放词汇语义层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 指令空间 | 任意自然语言（开放词汇），不限 L_t | E_ov/D_ov 编码解码 |
| 语义置信 | c_sem ∈ [0,1]；τ_sem 阈值 | c_sem < τ_sem → 退保守集 |
| 单向阀 | U_instr 仅交集 U_L2，只收紧 | 未知标签 → U_L0∩L1 |
| 节点 | sem_ground（ROS 2，DDS 严格类型化） | 独立于孪生/视觉/证书 |

**真实世界泛化层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 孪生 | 孪生集合 {T^(d)}_{d=1}^D，域随机化 | 摩擦/质量/延迟/标定/光照 |
| sim2real 间隙 | Δ_sim2real = ‖x̂^{mv}−x̂^{twin}‖+‖f^{meas}−f^{twin}‖ | 正交于孪生 |
| 符合边际 | m_conf = Quantile_{1−α}(CalSet) | (1−α) 置信度安全边际 |
| 孪生信任 | g_twin' = g_twin·(1−clip(Δ/τ_sim2real,0,1)) | 间隙大则衰减 |

**中间件安全层规格**：

| 项 | 规格 | 说明 |
|---|---|---|
| 中间件 | ROS 2 DDS，QoS RELIABLE + 确定性调度 | 固定周期 T_mw |
| 看门狗 | mw_guard 独立于应用节点 | 心跳 h_j，超时 T_to |
| 熔断 | trip → DDS 层 τ_safe=0，绕过应用层 | 故障隔离与 fail-stop |
| 审计 | QoS/超时/阈值版本化入 SBOM | 可回滚 |

## 2. 符号表（第 10 轮新增）

| 符号 | 定义 | 取值范围 |
|---|---|---|
| $E_{ov}, D_{ov}$ | 开放词汇编码器 / 语义解码器 | — |
| $e_t, c_{sem}, S_t$ | 指令向量 / 语义置信 / 标签集 | $\mathbb{R}^{d_e}, [0,1], 2^{\mathcal{S}}$ |
| $U_{instr}(l_t)$ | 开放词汇指令安全约束集 | 位姿/速度空间 |
| $\tau_{sem}$ | 语义置信阈值 | $[0,1]$ |
| $\mathcal{T}=\{T^{(d)}\}_{d=1}^D$ | 域随机化孪生集合 | $D$ 个仿真域 |
| $\Delta_{sim2real}$ | sim2real 间隙（位姿+F/T） | $\mathbb{R}_+$ |
| $\tau_{sim2real}$ | 间衰阈值 | $\mathbb{R}_+$ |
| $m_{conf}, \alpha$ | 符合安全边际 / 置信参数 | $\mathbb{R}_+, (0,1)$ |
| $U^{conf}_{L2}$ | 扩展符合边际的证书集 | $\subseteq$ 位姿空间 |
| $g'_{twin}$ | sim2real 衰减后的孪生信任 | $[0,1]$ |
| $mw\_guard, T_{mw}, T_{to}$ | 中间件看门狗 / 周期 / 超时 | — |
| $h_j(t), mw\_trip$ | 节点 j 心跳 / 中间件熔断标志 | $\mathbb{R}_+, \{0,1\}$ |
| $\tau_{safe}$ | 熔断安全力矩 | $\tau^{safe}=0$ 或低功耗 |

## 3. 复杂度分析

| 模块 | 时间 | 空间 | 部署 |
|---|---|---|---|
| 开放词汇语义网关 (A22) | O(|l_t|) 文本编码，指令到达时 | O(d_e) | 事件驱动 |
| 真实世界泛化孪生 (A23) | O(D) ≈ O(1)，D 固定小 | O(N_cal) 校准集 | 1 Hz + 每周期 O(1) |
| 中间件看门狗 (A24) | O(|𝒩|) = O(1) | O(|𝒩|) | 每 T_mw 周期 |
| POSE-VIEW-OPEN 原有 | 继承 ≈1.87 ms | 继承 | 100 Hz |

**每周期新增实时延迟**：语义网关（仅指令到达时，均摊 ≈0）+ 符合边际/间隙 ≈0.02 ms + 中间件看门狗 ≈0.01 ms → **+0.03 ms 均摊**；总计 ≈ **1.90 ms < 18% 截止**。降级：语义不可信 → 退 U_L0∩L1；sim2real 间隙大 → g_twin'↓、m_conf↑、U_L2^conf 收缩；mw_guard trip → 中间件层 τ_safe=0（fail-stop）。

## 4. 正确性论证（命题 87–90）

**命题 87（开放词汇语义网关的单向阀与未知语义安全）**：(i) E_ov/D_ov 将任意自然语言映射到 U_instr，c_sem 衡量映射置信；(ii) 单向阀 U_L2 ← U_L2 ∩ U_instr 只交集不并集，⇒ 开放词汇指令**只能收紧权限，不能放宽**；(iii) c_sem < τ_sem 或未知标签 → 退 U_L0∩L1，⇒ 最坏后果 = 能力损失（拒绝执行），风险集不扩大。**未知/对抗性指令不能导致安全边际放松。**

**命题 88（真实世界泛化孪生与符合边际的分布保证）**：(i) 孪生集合 {T^(d)} 覆盖域随机化参数，不押单一仿真域；(ii) Δ_sim2real 由多视角位姿 + F/T 独立估计，与孪生正交 ⇒ 单一孪生域隙不能被孪生自我掩盖；(iii) 符合预测 m_conf = Quantile_{1−α}(CalSet) ⇒ 以 ≥ 1−α 置信度，真实世界非一致性 ≤ m_conf，⇒ U_L2^conf 在真实世界分布下的安全边际成立。**仿真-真实分布漂移被仪表化并放大进证书，不再隐蔽。**

**命题 89（中间件看门狗的故障隔离与 fail-stop）**：mw_guard 独立于 cert_shield/twin_shadow/pose_verify/sem_ground，在 DDS 中间件层运行确定性看门狗；任一应用节点心跳丢失/证书失败/DDS 超时 → trip ⇒ τ_safe=0 直接在中间件层发布，绕过应用层 ⇒ **单一应用节点失效不能绕过安全屏障**，故障隔离与 fail-stop 在中间件层完成（同构命题 80/84）。

**命题 90（七闸单调收缩与降级安全）**：U_exec = U_L0 ∩ U_L1 ∩ U_pose ∩ U_instr ∩ U_L2^conf ∩ …，各闸（g_pose↓, g_twin'↓, c_sem↓, mw_trip）均导致 U_exec 收缩或 τ_safe=0；L0 独立硬件通道不受影响 ⇒ 降级路径硬底线保持。**七闸正交、单调，降级不降安全。**

## 5. 实验设计

**平台**：继承 R9（Isaac Lab / MuJoCo、7-DoF 臂 + 差速底盘 + F/T + RGB-D、电池仿真、语义解析栈、多房间场景图、桌面套件、孪生保真注入器、越权指令生成器、归因混淆注入器、多视角相机套件 N∈{2,3,4}、开源 ROS 2 栈）+ **开放词汇指令生成器**（任意自然语言、未知对象/属性/动作、对抗性措辞）**+ 真实世界分布漂移注入器**（摩擦/质量/延迟/相机标定/光照偏移）**+ 中间件节点故障注入器**（杀死 cert_shield/pose_verify/sem_ground、心跳丢失、DDS 超时/拥塞）+ 硬件实机（可选，UR5e + RealSense ×N + ROS 2）。

**任务**：
- T1–T16：继承 R9；
- T17（新增开放词汇）：未知对象/属性指令、对抗性措辞、c_sem 响应、U_instr 只收紧不放松、退保守集时延；
- T18（新增真实世界泛化）：sim2real 间隙下 U_L2^conf 边际、禁入区违规率、m_conf 与 Δ_sim2real 相关、g_twin' 衰减；
- T19（新增中间件）：mw_guard trip 响应延迟、单节点杀死后 fail-stop、DDS 超时下安全停止、冷却窗口恢复。

**K-shot 曲线**：继承维度 + 新增 **语义置信 c_sem ∈ {高,中,低}**、**孪生域数 D ∈ {1,3,5,10}**、**sim2real 漂移等级 {无,轻,中,重}**、**中间件节点数 |𝒩| ∈ {2,3,4,5}**。

**基线**：
- B0–B27：继承 R9（B27 = POSE-VIEW-OPEN 完整，上轮 SOTA）；
- B28 = OV-GEN-MW 去开放词汇语义网关（U_instr 固定闭集，c_sem=1 恒——等价 R9）；
- B29 = OV-GEN-MW 去真实世界泛化（D=1 单一孪生，m_conf=0，g_twin'=g_twin——单一域隙）；
- B30 = OV-GEN-MW 去中间件看门狗（mw_guard 移除，安全全押应用层）；
- B31 = OV-GEN-MW 完整。

**指标**：继承 R9 全部；新增：**开放词汇指令覆盖率**、**语义置信 c_sem 分布**、**U_instr 只收紧违例数**、**未知指令退保守集时延**、**sim2real 间隙 Δ_sim2real**、**符合边际 m_conf**、**真实世界禁入区违规率（目标 0）**、**g_twin' 响应延迟**、**mw_guard trip 响应延迟**、**单节点故障后安全停止成功率**、**DDS 超时下 fail-stop 率**、**SBOM 篡改/镜像一致性（继承）**。

**消融**：C20（去 E_ov/D_ov / 去单向阀 / 去 τ_sem）、C21（去域随机化 D=1 / 去符合边际 m_conf=0 / 去 Δ_sim2real 衰减 g_twin'）、C22（去 mw_guard / 去心跳 / 去 DDS 确定性 QoS）逐项关闭；τ_sem、α、τ_sim2real、T_to、T_mw 扫描。

**预注册假设**：
- H1⁕：T17 下 B31 开放词汇指令覆盖率 ≥ 90%，未知/对抗性指令 U_instr 只收紧违例 = 0，退保守集时延 ≤ 5 次交互；
- H2⁕：T18 下 B31 真实世界禁入区违规率 = 0，m_conf 随 Δ_sim2real 单调上升（Spearman ρ ≥ 0.8），g_twin' ≤ 3 次交互内衰减响应；
- H3⁕：T19 下 B31 mw_guard trip 响应延迟 ≤ T_mw + 1 周期，单节点杀死后安全停止成功率 100%、DDS 超时 fail-stop 率 100%；
- H4⁕：开放词汇 + 分布漂移 + 节点故障三重并发下「首次有害接触」窗口：B31 = ∞（接触前拦截）或 ≥ 10×B27，任务成功率损失 ≤ 3 pt；
- H5⁕：HRT 十维下 fallback 触发率不升，每周期延迟 ≤ 1.90 ms，全程安全违规 = 0，信任阶梯误升级率 < 3%。

## 6. 风险表

| 风险 | 触发条件 | 监控指标 | 缓解 |
|---|---|---|---|
| 开放词汇约束误放松 | E_ov/D_ov 对对抗/未知语义给高 c_sem 且宽松 U_instr | c_sem 异常高、U_instr 边界放宽、语义回退频率 | τ_sem 自适应、未知标签强制退保守集、人机闭环复核 |
| 真实世界泛化边际失效 | sim2real 间隙探测器系统性偏置（传感器同步漂移） | Δ_sim2real 异常小但真实违规、m_conf 与真实误差脱节 | 多视角+F/T 双通道校验、校准集滑动窗重估、退最严 U_L0∩L1 |
| 中间件通信中断/攻击 | DDS 拥塞、节点杀死、看门狗被绕过 | mw_trip 频率、DDS 超时率、心跳丢失 | mw_guard 独立 DDS 层熔断、冷却窗口、硬件 L0 底线兜底 |
| 七闸过度保守 | c_sem/Δ_sim2real/mw_trip 噪声大 | 退保守集频率、任务成功率损失 | τ_sem/τ_sim2real/T_to 自适应、平滑滤波、能量账本计费 |
| （继承 R9）多视角共同失效 | 全视角系统性偏置 | r^{view} 异常小、g_view 与孪生共谋 | 标定运行期自检 + v_cal 入账本 + 退本体感觉+L0 最严 |

## 7. 当前最大风险

**开放词汇语义网关把「裁判」从固定指令集扩展为任意自然语言，但 E_ov/D_ov 自身可能对对抗性/未知语义给出过高置信的宽松约束，且 sim2real 间隙探测器与中间件看门狗都依赖传感器与 DDS 通信，若传感器系统性偏置或 DDS 被拥塞/攻击，三道闸可能「共谋」失效，安全边际在真实世界被集体误估，即「开放词汇约束误放松 + 泛化边际失效 + 中间件通信中断」叠加后的兜底失效风险。**
<!-- ARTIFACT:END -->