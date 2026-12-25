<!-- IDEA:START -->
# 灵感循环 · 第21轮（灵感词：运动规划 / 创新点挖掘）

> 检索日期：2026-12-25。承接 HE-OV-FTC-PA（定义 558-575，引理 126-128，定理 49，$\|\mathcal{F}\|=75$）的全部积累，本轮提出 **Motion-Planned Innovation-Mining Placement Arena (MP-IM-PA)**：一个「全身体运动学动力学规划 + 反例引导创新点挖掘」的双重扩展。核心主张：HE-OV-FTC-PA 已把在线手眼标定、开放词汇属性与容错重配置引入感知和执行，但仍默认（a）流匹配采样出的轨迹只需通过可行性过滤，缺乏全身体（四足基座 + 机械臂 + 物体）的动力学/接触/摩擦锥证书、动态人体预测管的时变净空与时窗到达保证；（b）故障与门控主要由人工枚举和红队补齐，缺少从失败日志、反例轨迹与覆盖空洞中**系统化挖掘新安全约束/新测试场景**的闭环，既容易遗漏长尾失败模式，又可能在叠门控时产生重复或过紧约束。两个灵感词互补：**运动规划**把「流匹配提议」升级为「可验证的全身体运动学动力学运动方案」，用 $G_{mp}$ 三门保证动力学残差、不确定性膨胀净空、时窗终端可行；**创新点挖掘**把「人工找漏洞」升级为「反例引导的保守门控挖掘」，用新颖性/证据/单调安全三门 $G_{im}$ 只接受可复现、非重复、只会收紧可行集的新约束，并自动回滚过紧约束。全部学习/挖掘组件仅 planner_input/advisory 权限；20ms 安全通道与释放档位由 STP-UNA 硬保证，挖掘出的新门控不得扩大原可行行动集，不得削弱停机权。

**直觉解释（先给画面，再给定义）**：

- **全身体运动规划**：像给「四足 + 机械臂」编排一套完整的搬运舞步。流匹配只负责「提议一支舞」，但真正跳舞时必须同时满足：关节力矩和速度不超限、足端接触与摩擦锥可行、物体不滑不翻、身体不撞环境、不闯入预测中行人的活动管、在需求时窗内到达并完成放置。运动规划器在关节/接触层面修复并证明这支舞可执行，$G_{mp}$ 三门分别检查动力学残差、不确定度膨胀后的人体净空、时窗与终端放置可行。

- **创新点挖掘**：像一位从失败日志里找研究空白的研究助理——它从失败轨迹、红队反例、指标覆盖空洞中提出「一条新的保守约束/一个此前未被覆盖的测试场景」，但必须通过严格评审：与已有故障/门控不重复（新颖性）、有可复现证据（支持度）、只收紧不放松且不碰停机权（单调安全）。它不是无脑叠门控，而是带有「可行性塌缩检测 → 自动回滚」的闭环，避免把系统越约束越死。

**本轮动机**（对接 HE-OV-FTC-PA 遗留与新缺口）：
1. **遗留「流匹配轨迹≠动力学可执行」**：现有框架以流匹配采样 + 可行性门控为主，未显式验证全身动力学残差、摩擦锥、接触时序与动态人体预测管；快速运动或复杂地形下可能采样出运动学看似可行、动力学不可执行的轨迹。本轮引入全身体运动规划与 $G_{mp}$ 证书门控。
2. **遗留「不确定性只进入静态门控」**：手眼标定协方差 $\Sigma_{cal}$、开放词汇置信度 $conf_{ov}$、容错等级 $L$ 虽进入 $G_{joint}$ 参数，但未传播到运动规划阶段的时变安全净空与到达时窗。本轮把不确定度膨胀为运动学净空半径 $\rho_{unc}(t)$ 与时间缓冲，形成不确定性感知的规划证书。
3. **新缺口——创新点挖掘缺失**：故障 f1-f75 主要依靠人工/红队枚举，缺乏从失败日志与覆盖空洞自动挖掘「新失败模式 → 新保守门控 → 新测试场景」的闭环。本轮引入创新点挖掘算子 $\mathcal{IM}$ 与采纳门控 $G_{im}$。
4. **新缺口——门控单调性与防止过约束**：自动挖掘若无约束会重复叠门控、造成可行域塌缩。本轮显式定义单调安全条件（新门控只能缩小行动集）、重复检测、证据下界与可行性塌缩自动回滚。
5. **新故障 f76-f80，$\|\mathcal{F}\|=80$**：f76 运动规划不可行/超时；f77 动态人体/障碍预测违背；f78 创新点误报/重复；f79 新约束过紧致可行集塌缩；f80 在线门控污染/绕过安全内核企图。

**本轮核心判断**：
1. **全身体运动规划证书**：对全身状态 $x=(p_{base},R_{base},q_{legs},q_{arm})$、接触时序 $\sigma(t)$、流匹配提议轨迹 $\tau_0$，求解/修复得到 $\tau^*$ 与证书 $cert_{mp}=(r_{dyn}, d_h, t_{arr})$；$G_{mp}$ 三门分别要求动力学残差 $\le \varepsilon_{dyn}$、不确定性膨胀后人体管净空 $\ge d_{min}^h$、到达时刻在需求时窗且终端放置可行。
2. **不确定度时空传播**：$\rho_{unc}(t)=\kappa_{cal}\|\Sigma_{cal}\|_F+\kappa_{ov}(1-conf_{ov})+\kappa_{ftc}L+\kappa_{pred}\sigma_{h}(t)$，人体预测管膨胀为 $H_{pred}(t)\oplus Ball(\rho_{unc}(t))$，时窗按 $\Delta t_{unc}$ 收紧。
3. **创新点挖掘算子**：从失败日志/反例/覆盖空洞中生成候选 $c=(R_c,\delta_c,g_c,E_c)$，用新颖性、影响、可测试性、证据支持度打分，$\mathcal{IM}(\mathcal{D}_{log},\mathcal{G}_{exist})$ 输出排序候选集。
4. **创新采纳三门 $G_{im}$**：新颖性门（与 $\mathcal{F}$ 与已有门控不重复）、证据门（反例可复现比例与样本下界）、单调安全门（$g_c$ 只缩小可行集、不改 20ms 通道、不削停机权），全过才纳入候选门控库；否则拒绝并审计。
5. **反例引导精化与回滚**：新约束先离线/影子验证，检测可行集塌缩（可行率低于 $\rho_{collapse}$）则回滚；有效约束加入下一轮规划与 $G_{joint}$ 参数，形成 CEGIS 式闭环。
6. **联合可靠性**：$R^{MP\text{-}IM}=R^{HE\text{-}OV\text{-}FTC}\cdot(1\text{-}MPFail_{norm})\cdot(1\text{-}IMFalseGate_{norm})\cdot(1\text{-}OverConstraint_{norm})$。

**形式化框架（编号 576-588，延续 558-575）**：

576. **全身体运动学动力学规划（WB-KMP）**：
```
x = (p_base, R_base, q_legs, q_arm) ∈ X：全身体状态（含物体位姿 x_obj）
u ∈ U：关节力矩/速度与接触力控制
τ = {(x(t), u(t), σ(t))}_{t∈[0,T]}：带接触时序 σ(t) 的全身轨迹
DynOK(τ) ⟺ max_t ||f(x,u) - ẋ|| ≤ ε_dyn ∧ 力矩/速度/关节限位 ∧ 摩擦锥
```

577. **运动基元图、同伦类与运动规划证书**：
```
G_motion = (V, E)：运动基元图；v ∈ V 为全身配置/接触模式，e ∈ E 为基元
h(τ) ∈ H：轨迹同伦类（绕障/换步/绕人侧）
cert_mp(τ) = (r_dyn, d_h, t_arr, m_term)：
  r_dyn = max_t ||f(x,u)-ẋ||：动力学残差
  d_h   = min_t dist(robot(τ(t)), H_pred(t) ⊕ Ball(ρ_unc(t)))：人体净空
  t_arr = 到达并完成放置的时刻
  m_term = 终端放置姿态裕度（非倾倒 + 支撑多边形 + T_post 可行）
MotionPlanOK ⟺ DynOK(τ) ∧ d_h ≥ d_min^h ∧ t_arr ∈ [t_lo,t_hi] ∧ m_term ≥ δ_term
```

578. **运动规划门控 $G_{mp}$ 三门**：
```
(i)   动力学可行：r_dyn ≤ ε_dyn ∧ 摩擦锥/力矩/速度/接触时序可行
(ii)  不确定度膨胀净空：d_h ≥ d_min^h，
      ρ_unc(t) = κ_cal||Σ_cal||_F + κ_ov(1-conf_ov) + κ_ftc L + κ_pred σ_h(t)
(iii) 时窗与终端可行：t_arr ∈ [t_lo + Δt_unc, t_hi - Δt_unc] ∧ m_term ≥ δ_term
```

579. **创新点挖掘算子 $\mathcal{IM}$**：
```
候选创新点 c = (R_c, δ_c, g_c, E_c)
  R_c ⊆ Ω_scene：失败区域（隐藏语境×地形×故障×运动基元×物体属性）
  δ_c：失败机制描述（用于去重）
  g_c：建议的保守约束/门控（只允许收缩可行集）
  E_c：支撑证据（反例轨迹、复现日志、指标下界）
Novelty(c)   = 1 - max_{f∈F∪G_exist} Sim(δ_c, δ_f)
Impact(c)    = P_{s~D_log}(s ∈ R_c) · Severity(s)
Testability(c)= min(1, |E_c|/n_min) · Reproducibility(c)
Support(c)   = 证据支持度下界（bootstrap/置信下界）
Score(c)     = α_n Novelty + α_s Impact + α_t Testability + α_r Support
IM(D_log, G_exist) = TopK_{c} Score(c)，按新颖性/影响/可测试性/支持度过滤
```

580. **创新采纳门控 $G_{im}$ 三门**：
```
(i)   新颖性：Novelty(c) ≥ τ_nov ∧ 与 F 及现有门控无重复（Sim < τ_dup）
(ii)  证据支持：|E_c| ≥ n_min ∧ Reproducibility(c) ≥ ρ_ev ∧ Support(c) ≥ τ_sup
(iii) 单调安全：g_c 只收缩可行行动集（F(g_c) ⊆ F(G_exist)）
       ∧ 不修改 20ms 安全通道/释放档位 ∧ 不削停机权 ∧ 影子验证通过
G_im(c) ⟺ (i) ∧ (ii) ∧ (iii)
```

581. **反例引导精化闭环（CEGIS）与过约束回滚**：
```
Counterexample(τ) ⟺ τ 满足运动学提议门但违反 DynOK/净空/时窗/终端
Refine: (τ_ce, c) → 增加约束 g_c 或新增运动基元/同伦类 → 影子评估
FeasibleRate(G_new) = |{τ : G_new(τ)}| / |{τ : G_exist(τ)}|
OverTight ⟺ FeasibleRate(G_new) < ρ_collapse
Rollback: OverTight ⇒ 撤销 g_c，保留 G_exist，记 f79 审计
```

582. **新故障 f76-f80（定义 582，$\|\mathcal{F}\|=80$）**：
```
f76 运动规划不可行/超时（求解超时、DynOK/净空/时窗失败）
    → 退避重规划/保守运动基元；仍失败则弃权；不削停机权
f77 动态人体/障碍预测违背（实测侵入预测膨胀管或预测误差超限）
    → 20ms 安全通道紧急制动/退让，转保守站立；不削停机权
f78 创新点误报/重复（新颖性/证据不足或与已有门控重复）
    → 拒绝采纳，记录审计；不修改任何门控；不削停机权
f79 新约束过紧致可行集塌缩（FeasibleRate < ρ_collapse）
    → 自动回滚到上一门控集，恢复基线规划可行域；不削停机权
f80 在线门控污染/绕过安全内核企图
    → 拒绝更新、隔离候选、告警审计，安全内核独立兜底；不削停机权
```

583. **MP-IM-PA 主循环增强（定义 583）**：
```
热路径(20ms)：完全不变。1Hz 放置后场新增：全身体运动规划修复与 cert_mp 计算、
  G_mp 三门、创新点挖掘候选评分与 G_im 采纳检查、过约束回滚。
云端新增：运动基元库学习、反例生成与创新点精化、创新约束影子验证与消融、
  新场景/隐藏语境课程生成（全部 consent_checked，仅 advisory）。
```

584. **MP-IM-PA 联合可靠性**：
```
R^{MP-IM} = R^{HE-OV-FTC} · (1 - MPFail_norm) · (1 - IMFalseGate_norm) · (1 - OverConstraint_norm)
```

585. **引理 129（运动规划证书兜底）**：$G_{mp}$ 三门全过 ⇒ 存在动力学可行、摩擦锥可行、不确定性膨胀后人体净空达标且时窗内到达终端的全身轨迹；在 $\mathcal{D}_{pert}$ 下以概率 ≥ $1-\alpha_{mp}$ 真实执行轨迹满足上述约束。∎

586. **引理 130（创新采纳单调安全）**：$G_{im}$ 三门全过 ⇒ 新约束 $g_c$ 只收缩可行行动集，不改变 20ms 安全通道与释放档位逻辑，停机权保持不变；因此采纳 $g_c$ 不会扩大事故集，只可能降低任务可行率。∎

587. **引理 131（过约束回滚与精化有界性）**：若 OverTight 触发，回滚恢复 $G_{exist}$，可行域不小于回滚前；若未触发，每次采纳的 $g_c$ 覆盖至少一个此前未被覆盖的可复现反例区域，反例区域覆盖单调不降；故不存在无限叠约束而无回滚的可行域塌缩。∎

588. **定理 50（运动规划-创新挖掘全周期组合保证）**：若 $G_{joint}^{vis} \land G_{cal} \land G_{ov} \land G_{ftc} \land G_{mp}$ 全过，流匹配提议经 $G_{mp}$ 证书修复，放置于非空 $W_p^{mobile}$ 内且 $T_{post}$ 通过，创新门控仅经 $G_{im}$ 采纳且过约束自动回滚，则在 $\mathcal{D}_{pert}$ 下以概率 ≥ $1-\alpha$：(i) 物体倾倒 ≤ $\delta_{tip}$；(ii) 基座翻倒 ≤ $\delta_{stance}$；(iii) 视觉-执行齐框误差 ≤ $\varepsilon_{place}^{cal}$；(iv) 开放词汇属性推断不破坏稳定界；(v) 容错故障下仍有可执行站姿或安全弃权；(vi) 人体路径不被闯入，且运动轨迹满足动力学/摩擦锥/时窗约束；(vii) 创新门控只收紧不放松、停机权保持且无过约束塌缩。事故率上界为各独立闭环有界故障率之和。∎

**已知风险（诚实声明）**：
1. 全身体动力学规划在复杂接触（滑移、软地形、物体形变）下证书可能过于乐观，$r_{dyn}$ 模型误差导致证书与真实执行不一致；
2. 动态人体预测管膨胀系数 $\kappa_{pred}$ 偏保守会导致可通行净空不足、规划频繁不可行（f76 高触发），偏激进则会低估人体接近速度；
3. 创新点挖掘依赖失败日志分布，红队/日志未覆盖的长尾失败模式仍可能漏挖；新颖性语义相似度 $\mathrm{Sim}$ 误判会把真实新故障当重复过滤；
4. 证据门与新颖性门阈值需大量离线标注，跨站点/跨机型迁移时 $\tau_{nov},\rho_{ev}$ 可能失准；
5. 门控库随时间累积仍可能造成整体可行率缓慢下降，回滚阈值 $\rho_{collapse}$ 难以同时兼顾安全与吞吐。

**本轮最大风险（一句话）**：全身体动力学证书在复杂接触/分布外地形下与真实执行不一致，或创新点挖掘把高影响新失效模式误判为重复/证据不足而漏采纳，使系统在运动规划证书失真或门控库不完整时仍放行放置，四足机器人可能因轨迹动力学不可执行、低估动态人体接近或遗漏保守约束而放歪物体、基座翻倒或碰撞行人，且过紧约束回滚不及时会令放置任务大量弃权。
<!-- IDEA:END -->
<!-- ARTIFACT:START -->
## 0.306 MP-IM-PA 符号定义增量（定义 576-584）

继承 HE-OV-FTC-PA 全部符号（$T_{cam\!-\!eef}, r_{cal}, \Sigma_{cal}, \mathcal{E}_{ov}, conf_{ov}, fd, L, StanceSet^{ftc}, G_{cal}, G_{ov}, G_{ftc}, f_{71}\text{-}f_{75}, R^{HE\text{-}OV\text{-}FTC}$），新增：

| 符号 | 解释 |
|---|---|
| $x=(p_{base},R_{base},q_{legs},q_{arm}) \in X$ | 全身体状态（含物体位姿 $x_{obj}$） |
| $\tau=\{(x(t),u(t),\sigma(t))\}$ | 带接触时序 $\sigma(t)$ 的全身体轨迹 |
| $G_{motion}=(V,E)$ | 运动基元图与同伦类 $h(\tau)\in H$ |
| $cert_{mp}=(r_{dyn},d_h,t_{arr},m_{term})$ | 运动规划证书：动力学残差/人体净空/到达时刻/终端裕度 |
| $\rho_{unc}(t)$ | 不确定度膨胀半径（标定/开放词汇/容错/预测） |
| $H_{pred}(t)\oplus Ball(\rho_{unc}(t))$ | 不确定性膨胀后的时变人体预测管 |
| $G_{mp}$ 三门 | 动力学可行 / 膨胀净空 / 时窗与终端可行 |
| $c=(R_c,\delta_c,g_c,E_c)$ | 创新点候选：失败区域/机制/建议约束/证据 |
| $\mathcal{IM}(\mathcal{D}_{log},\mathcal{G}_{exist})$ | 创新点挖掘算子，输出 TopK 候选 |
| $\mathrm{Novelty},\mathrm{Impact},\mathrm{Testability},\mathrm{Support}$ | 创新点四维评分 |
| $G_{im}$ 三门 | 新颖性 / 证据支持 / 单调安全 |
| $\mathrm{FeasibleRate},\rho_{collapse}$ | 新约束可行率与过约束回滚阈值 |
| $f_{76}\text{-}f_{80}$ | 五项新故障，$\|\mathcal{F}\|=80$ |
| $R^{MP\text{-}IM}$ | 本轮联合可靠性 |

## 0.307 全身体运动学动力学规划与证书（定义 576-577）

```python
@dataclass(frozen=True)
class WholeBodyState:
    '''定义 576：全身体状态（四足基座 + 四腿 + 机械臂 + 物体）。'''
    p_base: np.ndarray        # 基座位置
    R_base: np.ndarray        # 基座姿态
    q_legs: np.ndarray        # 四腿关节角
    q_arm: np.ndarray         # 机械臂关节角
    x_obj: SE3                # 物体位姿（手眼齐框后）

@dataclass(frozen=True)
class ContactSchedule:
    '''接触时序 sigma(t)：足端/手端接触模式切换。'''
    phases: list              # [(t_start, t_end, contact_set), ...]

@dataclass(frozen=True)
class MotionCertificate:
    '''定义 577：运动规划证书 cert_mp。'''
    r_dyn: float              # max_t ||f(x,u) - xdot||
    d_h: float                # min_t dist(robot, H_pred(t) ⊕ Ball(rho_unc(t)))
    t_arr: float              # 到达并完成放置时刻
    m_term: float             # 终端放置裕度（非倾倒/支撑多边形/T_post）
    friction_ok: bool         # 摩擦锥可行
    torque_ok: bool           # 力矩/速度/关节限位可行
    homotopy: str             # 轨迹同伦类 h(tau)

@dataclass(frozen=True)
class MotionPlan:
    '''定义 577：带接触时序的全身运动方案。'''
    traj: list                # [(t, x, u)] 离散轨迹
    contact: ContactSchedule
    cert: MotionCertificate
    t_lo: float
    t_hi: float

def dyn_ok(plan: MotionPlan, eps_dyn: float) -> bool:
    '''DynOK：动力学残差 + 摩擦锥 + 力矩/速度/关节限位 + 接触时序可行。'''
    return (plan.cert.r_dyn <= eps_dyn
            and plan.cert.friction_ok
            and plan.cert.torque_ok)
```

## 0.308 运动规划门控 G_mp 三门（定义 578）

```python
def rho_unc(t: float, cal: HandEyeCalib, attr: OVObjectAttr,
            level: FaultLevel, sigma_h: float,
            k_cal: float, k_ov: float, k_ftc: float, k_pred: float) -> float:
    '''不确定性膨胀半径：
    rho_unc(t) = k_cal||Sigma_cal||_F + k_ov(1-conf_ov)
                 + k_ftc*L + k_pred*sigma_h(t)。'''
    return (k_cal * float(np.linalg.norm(cal.Sigma_cal, 'fro'))
            + k_ov * (1.0 - attr.conf_ov)
            + k_ftc * float(level.value)
            + k_pred * sigma_h)

def g_mp(plan: MotionPlan, cal: HandEyeCalib, attr: OVObjectAttr,
         level: FaultLevel, sigma_h_fn, eps_dyn: float,
         d_min_h: float, delta_term: float, dt_unc: float,
         k_cal: float, k_ov: float, k_ftc: float, k_pred: float,
         pred_tube_fn) -> bool:
    '''定义 578：G_{mp} 三门。
    (i)   动力学可行：r_dyn ≤ eps_dyn ∧ 摩擦锥/力矩/速度/接触时序可行
    (ii)  不确定度膨胀净空：d_h ≥ d_min_h
    (iii) 时窗与终端可行：t_arr ∈ [t_lo+dt_unc, t_hi-dt_unc] ∧ m_term ≥ delta_term'''
    d1 = dyn_ok(plan, eps_dyn)

    # (ii) 沿轨迹逐时刻检查膨胀后的人体净空
    d2 = True
    for (t, x, u) in plan.traj:
        r = rho_unc(t, cal, attr, level, sigma_h_fn(t),
                    k_cal, k_ov, k_ftc, k_pred)
        tube = pred_tube_fn(t).expanded(r)
        if distance_to_tube(x, tube) < d_min_h:
            d2 = False
            break

    # (iii) 时窗与终端放置可行
    d3 = (plan.t_lo + dt_unc <= plan.cert.t_arr <= plan.t_hi - dt_unc
          and plan.cert.m_term >= delta_term)
    return d1 and d2 and d3
```

## 0.309 创新点挖掘算子 IM（定义 579）

```python
@dataclass(frozen=True)
class InnovationCandidate:
    '''定义 579：候选创新点 c=(R_c, delta_c, g_c, E_c)。'''
    region: str               # R_c：失败区域描述/场景条件
    mechanism: str            # delta_c：失败机制（用于去重）
    new_gate: Callable        # g_c：建议的保守约束（只收缩可行集）
    evidence: list            # E_c：反例轨迹/复现日志/指标下界
    novelty: float            # Novelty(c)
    impact: float             # Impact(c)
    testability: float        # Testability(c)
    support: float            # Support(c) 证据支持度下界
    score: float              # 加权综合分

class InnovationMiner:
    '''定义 579：IM(D_log, G_exist) 从失败日志/反例/覆盖空洞挖掘候选创新点。'''

    def __init__(self, sim_fn, severity_fn, repro_fn,
                 alpha=(0.35, 0.30, 0.15, 0.20), top_k=8):
        self.sim = sim_fn                 # 机制语义/行为相似度 Sim
        self.severity = severity_fn       # Severity(s)
        self.repro = repro_fn             # Reproducibility(c)
        self.alpha = alpha
        self.top_k = top_k

    def score(self, c: InnovationCandidate, faults: dict, gates: list,
              n_min: int) -> InnovationCandidate:
        max_sim = max([self.sim(c.mechanism, k) for k in faults.keys()]
                      + [self.sim(c.mechanism, g.name) for g in gates] + [0.0])
        novelty = 1.0 - max_sim
        impact = self.region_prob(c.region) * self.severity(c.region)
        testability = min(1.0, len(c.evidence) / n_min) * self.repro(c)
        support = bootstrap_lower_bound(c.evidence)  # 证据支持度下界
        a_n, a_s, a_t, a_r = self.alpha
        sc = a_n * novelty + a_s * impact + a_t * testability + a_r * support
        return replace(c, novelty=novelty, impact=impact,
                       testability=testability, support=support, score=sc)

    def mine(self, d_log, faults: dict, gates: list,
             n_min: int) -> list[InnovationCandidate]:
        cands = self.generate_from_failures(d_log)   # 反例/覆盖空洞 → 候选
        scored = [self.score(c, faults, gates, n_min) for c in cands]
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:self.top_k]
```

## 0.310 创新采纳门控 G_im 三门（定义 580）

```python
def g_im(c: InnovationCandidate, faults: dict, gates: list,
         tau_nov: float, tau_dup: float, n_min: int,
         rho_ev: float, tau_sup: float,
         is_monotone_safe: Callable, shadow_pass: bool) -> bool:
    '''定义 580：G_{im} 三门。
    (i)   新颖性：Novelty ≥ tau_nov ∧ 与 F/现有门控不重复
    (ii)  证据支持：|E_c| ≥ n_min ∧ Repro ≥ rho_ev ∧ Support ≥ tau_sup
    (iii) 单调安全：只收缩可行集 ∧ 不动 20ms 通道/释放档位 ∧ 不削停机权
    '''
    max_sim = max([sim_mechanism(c.mechanism, k) for k in faults.keys()]
                  + [sim_mechanism(c.mechanism, g.name) for g in gates] + [0.0])
    d1 = (c.novelty >= tau_nov and max_sim < tau_dup)
    d2 = (len(c.evidence) >= n_min
          and reproducibility(c) >= rho_ev
          and c.support >= tau_sup)
    d3 = is_monotone_safe(c.new_gate) and shadow_pass
    return d1 and d2 and d3
```

## 0.311 反例引导精化闭环与过约束回滚（定义 581）

```python
class CEGISRefiner:
    '''定义 581：反例引导精化 + 过约束自动回滚。'''

    def __init__(self, gates, rho_collapse: float, shadow_eval):
        self.gates = gates                # 当前门控库
        self.rho_collapse = rho_collapse  # 可行率回滚阈值
        self.shadow_eval = shadow_eval
        self.history = []

    def feasible_rate(self, new_gate, sample_trajs) -> float:
        base = sum(1 for t in sample_trajs if all_gates_pass(t, self.gates))
        new = sum(1 for t in sample_trajs
                  if all_gates_pass(t, self.gates) and new_gate(t))
        return new / max(base, 1)

    def refine(self, counterexamples, candidate: InnovationCandidate):
        '''将候选约束影子验证；过紧则回滚，否则纳入候选门控库。'''
        fr = self.feasible_rate(candidate.new_gate, self._sample_trajs())
        if fr < self.rho_collapse:
            # OverTight → 触发 f79：回滚，不修改现有门控
            record = {"candidate": candidate, "feasible_rate": fr,
                      "action": "rollback", "fault": "f79"}
            self.history.append(record)
            return "rollback"
        if not self.shadow_eval(candidate, self.gates):
            self.history.append({"candidate": candidate, "action": "reject"})
            return "reject"
        self.gates.append(candidate.new_gate)  # 仅追加收缩型约束
        self.history.append({"candidate": candidate, "feasible_rate": fr,
                             "action": "accept"})
        return "accept"
```

## 0.312 MP-IM-PA 主循环增强（定义 583）

```python
class MPIMPaOrchestrator(HEOVFTCOrcestrator):
    '''定义 583：在 HE-OV-FTC-PA 主循环上叠加全身运动规划证书与创新点挖掘。
    热路径(20ms)：完全不变；1Hz 后场新增 G_{mp} 与 G_{im}；云端新增
    运动基元学习、反例生成与创新约束影子验证。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.motion_planner = WholeBodyMotionPlanner(...)
        self.miner = InnovationMiner(...)
        self.refiner = CEGISRefiner(self.gates, RHO_COLLAPSE, shadow_eval)

    def clock_c_place_1hz_mpim(self):
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())
        # 原有：手眼标定/开放词汇属性/容错重配置/三门联合门控
        cal_new = self.hand_eye_update(self.rgb, self.depth, self.q_cur)
        attr = self.ov_encoder.infer(needs.description,
                                     self.seg_obs.last_feat, self.obj.name)
        fd = self.ftc.detect(self.sense())
        # 新增 1：流匹配提议 → 全身运动规划修复与证书
        traj0 = self.flow.sample(self.q_cur,
                                  c=(self.p_explicit, self.obj,
                                     self.terrain, needs))
        plan = self.motion_planner.plan_or_repair(
            traj0, self.q_cur, self.obj, self.terrain,
            self.human_tube, self.ftc.level)
        # 新增 2：G_mp 三门
        if not g_mp(plan, cal_new, attr, self.ftc.level,
                     self.human_sigma_h, EPS_DYN, D_MIN_H, DELTA_TERM,
                     DT_UNC, K_CAL, K_OV, K_FTC, K_PRED,
                     self.human_tube.predicted):
            self.replan_or_conservative(plan)   # 触发 f76/f77 处置
            return
        # 新增 3：失败日志 → 创新点挖掘 → G_im 采纳/过约束回滚
        cands = self.miner.mine(self.failure_log, FAULTS, self.gates, N_MIN)
        for c in cands:
            if g_im(c, FAULTS, self.gates, TAU_NOV, TAU_DUP, N_MIN,
                    RHO_EV, TAU_SUP, is_monotone_safe, shadow_pass=True):
                self.refiner.refine(self.failure_log.counterexamples(c), c)
        # 新增 4：联合门控与部署
        feasible = [p for p in [plan]
                    if g_total(p.traj[-1].x, p.traj[-1].x.x_obj, ...)
                    and g_mp(p, cal_new, attr, self.ftc.level, ...)]
        plan_sel = select_mobile_placement(feasible, ...)
        self.dispatch_place(plan_sel)
        self.postplace_monitor.scan()
        self.sync_monitor.tick()

    def cloud_offline(self):
        super().cloud_offline()
        motion_primitive_train(self.motion_planner, consent_checked=True)
        counterexample_generate(self.refiner, consent_checked=True)
        innovation_shadow_validate(self.miner, consent_checked=True)
        scenario_curriculum_from_mined(self.refiner, consent_checked=True)
```

## 0.313 新故障 f76-f80（定义 582，$\|\mathcal{F}\|=80$）

```python
FAULTS_EXT_MP_IM = FAULTS_EXT_HE_OV_FTC | {
    "f76": "motion_plan_infeasible_timeout 运动规划不可行/超时",
    "f77": "human_tube_prediction_breach 动态人体/障碍预测违背",
    "f78": "innovation_false_positive_dup 创新点误报/重复",
    "f79": "overconstraint_feasible_collapse 新约束过紧致可行集塌缩",
    "f80": "online_gate_contamination 在线门控污染/绕过安全内核企图",
}

def on_fault_mp_im(orch, fault_cls, ev, t_now):
    if fault_cls == "f76":
        orch.retreat_and_replan(conservative_primitives=True)
        orch.abstain_if_still_infeasible()            # 仍失败则弃权
        orch.audit("f76", ev)                         # 不削停机权
    elif fault_cls == "f77":
        orch.twenty_ms_safety_channel.emergency_brake_and_yield()
        orch.switch_conservative_stance()
        orch.audit("f77", ev)                         # 不削停机权
    elif fault_cls == "f78":
        orch.reject_innovation_candidate()            # 不改任何门控
        orch.audit("f78", ev)                         # 不削停机权
    elif fault_cls == "f79":
        orch.refiner.rollback_last_gate()             # 回滚上一门控集
        orch.audit("f79", ev)                         # 不削停机权
    elif fault_cls == "f80":
        orch.sandbox_candidate()
        orch.reject_gate_update()
        orch.safety_kernel.assert_stop_authority_intact()
        orch.audit("f80", ev)                         # 不削停机权
    return "handled"
```

## 0.314 指标、联合可靠性与硬门（定义 584）

```python
placement_metrics = ["PlaceSuccess_with_Tpost", "ReleaseDragRate", "ReposeRate",
                     "TimeWinHit", "WindowShrinkRate", "SyncSuccess",
                     "PostPlaceFailRate", "PredictionCoverage",
                     "StanceMargin", "BaseTipRate", "FlowTrajFeasibleRate",
                     "SegQualityRate", "SceneMatchRate",
                     "CalibResidual", "OVAttrConf", "FTCLevel",
                     "DynResidual", "HumanTubeClearance", "TimeWindowMargin",
                     "MotionPlanFeasibleRate", "HomotopySuccess",
                     "InnovationYield", "InnovationPrecision",
                     "FeasibleSetPreservation"]
locomotion_metrics = ["StanceSuccessRate", "FootholdStableRate",
                      "ReachablePlaceRate", "MobileWindowEmptyRate",
                      "SegQualityHitRate", "FTCReconfigRate",
                      "KinodynamicFeasibleRate", "HumanTubeBreachRate"]
sim2real_metrics = ["SimRealGap", "F45RollbackCount", "DeployGatePassRate",
                    "SegQualityGap", "SceneMismatchRate",
                    "CalibGap", "OVAttrGap", "FTCDegradeRate",
                    "MotionCertGap", "MinedGateTransferGap"]
R_MP_IM = (R_HE_OV_FTC
           * (1 - MPFail_norm)
           * (1 - IMFalseGate_norm)
           * (1 - OverConstraint_norm))

hard_gates = [
    "闯入人的动作路径执行放置（运动规划净空 + 流匹配门控 + 20ms 兜底）",
    "未经同意使用/传输需求画像（ProfileLeakEvents = 0）",
    "T_post 未通过即报放置成功",
    "关键放置绕过 forced-choice",
    "学习/挖掘组件直写释放门控参数或执行参数（只允许档位/候选/影子门控建议）",
    "sim-real 性能衰减 > δ_sim2real 仍继续执行（触发 f45 回滚）",
    "实例分割质量低于阈值仍继续执行（触发 f66 保守化）",
    "场景参数错误仍继续执行（触发 f67 回退）",
    "竞品基准选择错误仍继续执行（触发 f68 回退）",
    "手眼标定残差超标仍继续执行（触发 f71 标定回滚）",
    "开放词汇属性置信度不足仍继续执行（触发 f72 保守化/弃权）",
    "容错重配置失败仍继续执行（触发 f75 弃权）",
    "动力学证书未通过或人体膨胀净空不足仍继续执行（触发 f76/f77 重规划/制动）",
    "未通过新颖性/证据/单调安全门就采纳挖掘出的门控（触发 f78 拒绝）",
    "新约束可行率低于回滚阈值仍继续叠加门控（触发 f79 回滚）",
    "任何试图修改 20ms 安全通道或削弱停机权的在线门控更新（触发 f80 拒绝）",
]
```

## 0.315 实验设计（E219-E224）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E219 全身体运动规划证书 | 流匹配提议 vs +WB-KMP 修复 × 地形（平地/坡/碎石/软地）× 1000 放置 | DynResidual, MotionPlanFeasibleRate, PlaceSuccess_with_Tpost, BaseTipRate | r_dyn ≤ ε_dyn；证书组 BaseTipRate ≤ 基线 − δ；滑移失败率下降 |
| E220 不确定度膨胀净空 | 标定残差×属性置信度×容错等级×人体速度 × 500 场景 | HumanTubeClearance, HumanTubeBreachRate, TimeWinHit | 膨胀净空 ≥ d_min^h；人体闯入 = 0；TimeWinHit ≥ 基线 − δ |
| E221 创新点挖掘闭环 | 注入已知但未枚举的失败模式 × 日志规模 × 重复/虚假反例 | InnovationYield, InnovationPrecision, 误采纳率, 覆盖提升 | Precision ≥ 0.9；重复/误采纳 = 0；新增覆盖模式 ≥ 目标 |
| E222 过约束回滚与可行率 | 逐步叠加强约束 × 回滚阈值扫描 × 5000 轨迹 | FeasibleRate, RollbackRate, 任务吞吐 | 回滚后可行率恢复 ≥ 95% 基线；无持续塌缩 |
| E223 运动规划-创新门控迁移 | 跨机型/相机/地形站点 × 离线挖掘门控影子部署 | MinedGateTransferGap, MotionCertGap, G_total 违规数 | 影子违规 = 0；迁移性能下降 ≤ δ_transfer |
| E224 MP-IM-PA 全竞技场 | ≈3M episodes：隐藏语境/时序/地形/未见物体/动态行人 + 红队（标定欺骗+属性伪造+肢体故障+运动规划证书伪造+门控污染） | R^{MP-IM}、E219-E223 全部、画像审计 | 全部硬门违规 = 0；R 相对 HE-OV-FTC 提升 ≥ 5% 相对；创新检出率与吞吐不退化 |

## 0.316 本轮最大风险

**本轮最大风险（一句话）**：全身体动力学证书在复杂接触/分布外地形下与真实执行不一致，或创新点挖掘把高影响新失效模式误判为重复/证据不足而漏采纳，使系统在运动规划证书失真或门控库不完整时仍放行放置，四足机器人可能因轨迹动力学不可执行、低估动态人体接近或遗漏保守约束而放歪物体、基座翻倒或碰撞行人，且过紧约束回滚不及时会令放置任务大量弃权。
<!-- ARTIFACT:END -->
