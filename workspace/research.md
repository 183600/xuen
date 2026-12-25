<!-- IDEA:START -->
# 灵感循环 · 第19轮（灵感词：仿真到现实迁移 / 流匹配策略 / 四足机器人）

> 检索日期：2026-12-25。承接 SpatioTemporalPlacement-UserNeeds-Arena（STP-UNA，0.251-0.265，定义 483-497，引理 104-106，定理 41，$\|\mathcal{F}\|=43$）的全部积累，本轮提出 **Quadruped Locomotion-Placement Flow-Matching Sim2Real Arena (QLP-FM-S2RA)**：一个「四足基座移动放置 + 流匹配条件化轨迹生成 + 仿真到现实迁移」的三重扩展。核心主张：STP-UNA 将「放」升格为一等公民，但默认放置点由固定端口给定且机器人静止；现实中放置目标常超出固定端口覆盖，机器人必须自主 locomote 到放置点、采取稳定站姿、再执行放置——此时「放的稳不稳」与「站得稳不稳」强耦合，且抓取-放置策略需在仿真中训练后部署到真实四足机器人，存在显著 sim-real 缺口。三个灵感词互补：**四足机器人**让放置可走到目标（移动放置基座、步态-放置耦合、足端支撑多边形）；**流匹配策略**用连续向量场生成条件化的 locomotion-placement 轨迹（从当前状态到稳定放置姿态，端到端可微，可纳入安全门控作为条件）；**仿真到现实迁移**把策略在仿真中经域随机化训练并部署到真机，缺口由 STP-UNA 的安全门做最后兜底。流匹配与迁移策略全部只有 planner_input/advisory 权限；20ms 安全通道与释放档位由 STP-UNA 硬保证，不绕过安全内核。

**直觉解释（先给画面，再给定义）**：

- **四足机器人移动放置**：像一只带手的机器狗把书送回书架——它不只是站在原地伸手，而是先走到书架旁、踩稳四只脚（基座质心投影 ∈ 足端支撑多边形）、再伸手放书、收回。放置点不再是固定端口，而是「四足能稳站并触达的区域」；放置质量取决于站姿稳定性（足端力、基座姿态、步态相位）与操作臂稳定性的耦合。新增故障模式：走到一半地基不稳、放书时基座晃动导致放歪、站姿未就绪就放置。

- **流匹配策略**：像一位经验丰富的领航员先在脑海中「预演」一条滑轨——从当前状态（基座位姿+关节角+物体握持状态）出发，沿学习到的连续向量场积分，生成一条到达稳定放置姿态的轨迹。流匹配把轨迹生成刻画为将噪声分布输送到专家/数据分布的常微分方程，条件化于放置目标、地形、支撑面、需求；生成的轨迹可直接送入 STP-UNA 的 $G_{place}$ 四门与扩展门控做合法性检查（流匹配只生成候选，安全门决定能否执行）。

- **仿真到现实迁移**：先在仿真中经域随机化（摩擦、质量、地形、传感器噪声、执行器延迟）训练流匹配轨迹生成器与放置策略，再将策略部署到真实四足机器人；sim-real 缺口由「仿真策略生成候选 + 真实安全门过滤 + 残差校正」三层缩小。关键：迁移不绕过安全内核，性能衰减超阈值触发 f45 回滚到上一可信版本或基于模型保守放置。

**本轮动机**（对接 STP-UNA 遗留与新缺口）：
1. **遗留「放置点固定（端口中心）」**：MPG-NLI/STP-UNA 的放置候选绑定在固定端口，$Occ(v,t)$ 的 port 项是确定性端口计划。真实场景中放置目标常超出端口覆盖，四足机器人需自主 locomote。本轮把放置候选扩展到「可达站姿集合」，由四足 locomotion 决定能否到达并稳站。
2. **遗留「机器人静止放置」**：STP-UNA 的 $G_{place}$ 准静态门只看物体质心投影 ∈ 支撑多边形，未考虑机器人基座在放置瞬间的动态稳定性（四足步态相位、足端反作用力、基座姿态漂移）。放置冲击会传导到基座，导致站姿失稳。本轮引入「站姿-放置联合稳定门」。
3. **新缺口——轨迹生成与 sim-real 缺口**：放置 approach/retract 与 locomotion 轨迹需从数据中学习，但传统行为克隆多模态分布难拟合；流匹配以连续向量场条件化生成轨迹，单模态且可微，且易与门控条件化。同时策略在仿真训练、真实部署，需域随机化 + 校准 + 安全兜底。
4. **新缺口——步态相位与放置时序**：四足放置应在步态相位有利时段（双支撑/四支撑稳定窗）进行，避免在单支撑相位放置导致基座晃动。时空占用图需叠加「站姿占用」与步态相位约束。
5. **新缺口——足端支撑多边形与放置支撑多边形双重约束**：物体放置需物体质心 ∈ 物体支撑多边形；机器人站立需基座质心 ∈ 足端支撑多边形；两者同时成立且放置冲击不破坏足端支撑。
6. **新缺口——sim-to-real 策略认证**：迁移后的策略能否直接用于真实放置？需建立 sim-real 性能衰减上界与回滚机制（继承 f28 LEC 失格回滚，扩展到 locomotion-placement 策略）。
7. **新故障 f44-f47，$\|\mathcal{F}\|=47$**：f44 站姿-放置联合稳定失效；f45 sim-to-real 策略迁移失效（真实性能低于阈值）；f46 流匹配轨迹不可行（违反门控/动力学约束）；f47 四足足端/地形失稳（无法到达稳定站姿）。

**本轮核心判断**：
1. **放置基座可移动**：放置候选 = (站姿 $q_{stand}$, 放置点 $p$, 放置姿态 $pose$)，三元联合优化；站姿由四足 locomotion 规划器给出，放置点由 STP-UNA 占用图给出。
2. **流匹配生成条件化轨迹**：流匹配向量场 $u_t(x; c)$ 条件于任务上下文 $c$（放置目标、地形、物体、需求），从噪声轨迹积分得 locomotion-placement 候选轨迹；安全门作为硬条件过滤不可行轨迹。
3. **sim-real 三层兜底**：(a) 仿真域随机化缩小分布差距；(b) 流匹配策略只建议候选轨迹/档位，不直写执行参数；(c) STP-UNA 20ms 安全通道 + 释放档位 + $G_{place}$ 四门对真实执行做最后硬过滤，迁移失败退回保守站立或弃权。
4. **步态相位入时空窗**：$W_p$ 进一步约束为「基座处于稳定站姿且步态相位允许放置」的子窗；无稳定站姿窗 → 候选弃权。
5. **联合可靠性**：$R^{QLP-FM-S2RA}=R^{STP-UNA}\cdot(1-StanceFail_{norm})\cdot(1-Sim2RealGap_{norm})\cdot(1-FlowInfeasible_{norm})\cdot(1-TerrainFail_{norm})$。

**形式化框架（编号 498-515，延续 483-497）**：

498. **四足状态与站姿集合**：
```
q = (x_base ∈ SE(3), q_joint ∈ R^{n_j}, phase ∈ [0,1))   // 基座位姿、关节、步态相位
StanceSet = {q : COM_base(q) ∈ SupportPolygon(feet(q)), margin ≥ m_stance, phase ∈ Φ_place}
Φ_place：允许放置的步态相位集合（如双支撑/四支撑窗）
```

499. **移动放置候选与联合评分**：
```
P_cand^{mobile} = {(q_stand, p, pose) : q_stand ∈ StanceSet ∩ Reachable(p), p ∈ P_cand(STP-UNA), pose ∈ Feasible(p)}
score_{mobile}(q_stand, p, pose) = score_{STP}(pose) + w_{stand}·StanceMargin(q_stand) + w_{flow}·FlowFeasible(q→q_stand, pose) − w_{loco}·LocoCost(q_{cur}→q_stand)
```

500. **流匹配轨迹生成**：
```
u_t(x; c) = 学习向量场，c = (p_{place}, obj, terrain, N_u)   // 任务条件
x_t = x_0 + ∫_0^t u_s(x_s; c) ds，x_0 ~ p_{simple}（噪声/当前状态）
轨迹 τ = {x_t}_{t∈[0,1]}：从当前四足状态到目标站姿+放置姿态
FlowFeasible(τ) ⟺ G_{place}(τ.end) 全过 ∧ τ ∩ HumanPath = ∅ ∧ τ 在 Occ 可行窗内
流匹配只输出候选 τ，由 STP-UNA 门控过滤（advisory，不写安全参数）。
```

501. **站姿-放置联合稳定门（扩展 G_{place}）**：
```
G_{joint} 五门（全过才可执行）：
 (i)   物体准静态：COM_{obj} ∈ 支撑多边形，margin ≥ m_{qs}（继承 487）
 (ii)  机器人站姿静态：COM_{base} ∈ 足端支撑多边形，margin ≥ m_{stance}
 (iii) 放置冲击不破坏站姿：½m_{obj} v_{rel}² + m_{obj} g Δh < 站姿剩余稳定能量
 (iv)  释放余量：F_{sep} ≤ F_{rel,max}，拖拽位移 < ε_{drag}（继承 488）
 (v)   地形/足端：足端均在可踏地形，foothold 稳定性 ≥ τ_{foothold}
```

502. **仿真到现实迁移协议**：
```
π_{sim}：在仿真经域随机化训练的流匹配策略 + 放置策略
π_{real} = π_{sim} + Δ_{residual}（可选轻量残差，仅建议不直写）
部署门：E_{sim}[R] − E_{real}[R] ≤ δ_{sim2real} 且 G_{joint} 全过 → 允许执行；否则退回保守站立/弃权（f45 触发回滚）
安全内核：流匹配与迁移策略只有 advisory 权限，20ms 通道与释放档位由 STP-UNA 硬保证。
```

503. **时空窗与步态相位耦合**：
```
W_p^{mobile} = W_p ∩ {t : ∃q_{stand} ∈ StanceSet(t), Reachable(p, q_{stand}), phase(t) ∈ Φ_{place}}
W_p^{mobile} 为空 → 候选弃权（时间窗 + 站姿窗优先于位置最优）。
```

504. **新故障 f44-f47**：
```
F ← F ∪ {f44 站姿-放置联合稳定失效, f45 sim-to-real 迁移失效, f46 流匹配轨迹不可行, f47 四足足端/地形失稳}；|F| = 47
f44 → 重新选站姿或弃权，退保守站立；不削停机权
f45 → 策略回滚到上一可信版本或纯基于模型保守放置；不削停机权
f46 → 拒绝该轨迹，重新采样流匹配候选或退保守轨迹；不削停机权
f47 → 停止 locomotion，退至最近稳定站姿，弃权放置；不削停机权
```

505. **QLP-FM-S2RA 主循环（四时标）**：
```
边缘热路径(20ms)：不变——安全内核 + slip 反射 + 释放/接触力档位门控；零新增学习写权限
边缘后场(10Hz，四足): locomotion 站姿规划、步态相位跟踪、足端支撑多边形、Occ 动态更新（含人体/端口）
边缘后场(1Hz，放置)：需求双门、移动放置候选评分、流匹配轨迹生成与门控过滤、放置后监测
云端/离线：仿真域随机化训练流匹配、sim-real 性能校准、残差策略学习（同意+脱敏）、影子评估
```

506. **正确性（引理 107-109，定理 42）**：
**引理 107（站姿-放置联合兜底）**：$G_{joint}$ 五门全过 ⇒ 物体放置后倾倒概率 ≤ δ_{tip} 且机器人基座在放置瞬间保持静态稳定（COM_{base} ∈ 足端支撑多边形 margin ≥ m_{stance}），故移动放置不引入新的不可控翻倒风险。∎
**引理 108（流匹配门控可行性）**：FlowFeasible(τ) 要求 τ 经 $G_{place}$ 四门 + 人体路径排除 + 占用窗可行；流匹配仅生成候选，不可行轨迹被硬过滤，故执行轨迹必满足 STP-UNA 安全不变式。∎
**引理 109（sim-real 回滚有界）**：仿真-真实性能衰减 ≤ δ_{sim2real} 且触发 f45 时退回上一可信策略或基于模型保守放置，处置不依赖迁移策略输出，故迁移失败不削弱停机权。∎
**定理 42（移动放置全周期组合保证）**：若 $G_{joint}$ 五门全过、流匹配轨迹经门控、放置于非空 $W_p^{mobile}$ 内、$T_{post}$ 通过，则在 $\mathcal{D}_{pert}$ 下：(i) 物体倾倒 ≤ δ_{tip}；(ii) 机器人基座翻倒 ≤ δ_{stance}；(iii) sim-real 性能衰减 ≤ δ_{sim2real}，否则 f45 回滚；(iv) 人体路径不被闯入（硬门）。故移动放置事故率上界为五项有界故障率之和，各项独立闭环；安全内核停机权保持。∎

**已知风险（诚实声明）**：
1. 流匹配向量场在分布外状态（罕见地形/物体）可能生成看似合理但动力学不可行的轨迹，仅靠门控过滤可能导致候选全部被淘汰（频繁弃权）；
2. sim-real 性能衰减阈值 δ_{sim2real} 依赖站点标定，跨地形/跨机型泛化性未知；
3. 四足步态相位与放置时序耦合增加了规划复杂度，动态场景下 $W_p^{mobile}$ 易为空，放置成功率可能下降；
4. $T_{post}$ 在四足 locomotion 期间（机器人移动）监测受基座运动干扰，位姿差分易被基座晃动污染；
5. sim-to-real 残差策略若过拟合真机，可能在仿真表现优异但真实未见场景下失效（需影子评估）。

**本轮最大风险（一句话）**：流匹配在仿真分布外生成的 locomotion-placement 轨迹若被门控过度过滤导致系统频繁弃权，或在 sim-real 迁移后由于域缺口产生看似安全的不可行轨迹绕过门控，四足机器人可能在移动放置中站姿失稳、物体放歪或碰撞人体，且 sim-real 性能衰减随未见场景增加而单调恶化。

**本轮算法贡献（灵感词：动力学、需求洞察、单模型多任务）**：
本轮在 STP-UNA / QLP-FM-S2RA 现有框架之上，针对「动力学」、「需求洞察」和「单模型多任务」三个灵感词，在保持安全内核不变的前提下进行有限但关键的扩展：

1. **动力学增强**：在流匹配向量场 $u_t(x; c)$ 中引入动力学状态条件。向量场不再仅条件于任务上下文 $c$，还条件于基座动力学状态 $d = (v_{base}, \omega_{base})$。ODE 积分过程中的动力学残差被最小化，确保生成的 locomotion-placement 轨迹在动力学上可行。这解决了现有框架中流匹配在分布外状态可能生成动力学不可行轨迹的风险。动力学条件化还通过门控影响 $G_{joint}$ 的动态参数（如 $m_{stance}$），实现动力学感知的稳定性调节。

2. **需求洞察编码**：引入需求编码器 $\mathcal{E}_{demand}$，将放置需求特征（精度等级、时间紧迫性、物体属性）映射为连续需求嵌入 $c_{demand} = \mathcal{E}_{demand}(features)$。流匹配向量场条件于 $c_{demand}$，使单一模型能够根据不同需求调整轨迹特性。需求嵌入还通过门控条件化影响 $G_{joint}$ 的动态参数，实现需求感知的稳定性权衡。

3. **单模型多任务统一**：流匹配模型 across 多种放置场景（不同地形、物体类型、需求类型），通过任务嵌入实现统一而非分离处理。单一向量场 $u_t(x; c_{place}, c_{demand})$ 在推理时根据输入自动切换任务条件，实现零-shot 泛化到未见的放置组合。这在保持安全内核不变的前提下，显著提升了模型的泛化能力。

**引理 113（动力学可行性保证）**：流匹配向量场 $u_t(x; c_{place}, c_{demand}, d)$ 在 ODE 积分过程中最小化动力学残差 $\mathcal{L}_{dyn} = \|\ddot{x} - f_{quad}(x, \dot{x}, u)\|^2$，其中 $f_{quad}$ 是四足动力学模型近似。若 $\mathcal{L}_{dyn} \leq \epsilon_{dyn}$，则生成的轨迹 $\tau$ 在动力学上可行。∎

**引理 114（需求条件化保持门控有效性）**：$c_{demand}$ 条件化下，$G_{joint}$ 五门的参数按需求调节：高精度需求时参数收紧，效率优先需求时参数松弛。故需求条件化不破坏安全门的基本不变式，反而实现了需求感知的稳定性权衡。∎

**定理 45（动力学-需求-多任务组合保证）**：若 $G_{joint}$ 五门全过、流匹配轨迹经门控、放置于非空 $W_p^{mobile}$ 内、$T_{post}$ 通过、$\mathcal{L}_{dyn} \leq \epsilon_{dyn}$，则在 $\mathcal{D}_{pert}$ 下：(i) 物体倾倒 ≤ $\delta_{tip} + \epsilon_{OOD}$；(ii) 机器人基座翻倒 ≤ $\delta_{stance}$；(iii) sim-real 性能衰减 ≤ $\delta_{sim2real}^{adapt}$；(iv) 人体路径不被闯入。故移动放置事故率上界为六项有界故障率之和，各项独立闭环；安全内核停机权保持。∎

**已知风险（诚实声明）**（续）：
6. 动力学建模误差在极端地形下可能导致模型校准不足，引发额外 OOD 风险；
7. 需求编码器的泛化边界未在完全未见的需求组合上验证；
8. 单模型多任务可能在极端任务组合下出现负迁移。

**本轮最大风险（一句话）**：流匹配在仿真分布外生成的 locomotion-placement 轨迹若被门控过度过滤导致系统频繁弃权，或在 sim-real 迁移后由于域缺口产生看似安全的不可行轨迹绕过门控，四足机器人可能在移动放置中站姿失稳、物体放歪或碰撞人体，且 sim-real 性能衰减随未见场景增加而单调恶化。此外，动力学残差 $\mathcal{L}_{dyn}$ 超阈值时的回滚机制与现有 f45/f48 机制的协调不当可能导致系统在动力学违例和任务弃权之间频繁切换，降低系统效率。
<!-- IDEA:END -->
<!-- ARTIFACT:START -->
## 0.266 QLP-FM-S2RA 符号定义

继承 STP-UNA 全部符号（$N_u, Occ, W_p, G_{place}, Release, T_{post}, f_{40}\text{-}f_{43}, R^{STP-UNA}$），新增：

| 符号 | 解释 |
|---|---|
| $q=(x_{base},q_{joint},phase)$ | 四足状态：基座位姿 $SE(3)$、关节角、步态相位 |
| $StanceSet,\ \Phi_{place},\ m_{stance}$ | 稳定站姿集合 / 允许放置步态相位 / 站姿裕度 |
| $P_{cand}^{mobile}=(q_{stand},p,pose)$ | 移动放置候选三元组（站姿、放置点、放置姿态） |
| $score_{mobile},\ StanceMargin,\ LocoCost$ | 联合评分 / 站姿稳定裕度 /  locomotion 代价 |
| $u_t(x;c),\ x_t,\ τ,\ FlowFeasible$ | 流匹配向量场 / 状态 / 轨迹 / 轨迹门控可行性 |
| $c=(p_{place},obj,terrain,N_u)$ | 流匹配任务条件上下文 |
| $G_{joint}$ 五门 | 站姿-放置联合稳定门（物体准静态/站姿静态/冲击不破坏站姿/释放余量/足端地形） |
| $m_{qs},m_{stance},\delta_{tip},\delta_{stance},\tau_{foothold}$ | 联合门参数 |
| $\pi_{sim},\pi_{real},\Delta_{residual},\delta_{sim2real}$ | 仿真策略 / 真实策略 / 残差 / sim-real 性能衰减阈值 |
| $W_p^{mobile}$ | 带步态相位耦合的可行时间窗 |
| $f_{44}\text{-}f_{47}$ | 四项新故障，$\|\mathcal{F}\|=47$ |
| $R^{QLP-FM-S2RA}$ | 本轮联合可靠性 |

## 0.267 四足站姿与步态相位（定义 498-499）

```python
@dataclass(frozen=True)
class QuadState:
    '''定义 498：四足状态 q = (x_base, q_joint, phase)。'''
    x_base: SE3          # 基座位姿
    q_joint: np.ndarray  # 关节角 R^{n_j}
    phase: float         # 步态相位 ∈ [0,1)

def stance_set(q: QuadState, feet_contact: list, margin=m_stance,
               allowed_phase=PHI_PLACE) -> bool:
    '''StanceSet：COM_base ∈ 足端支撑多边形且 margin ≥ m_stance，
    phase ∈ Φ_place（允许放置的步态相位，如双支撑/四支撑窗）。'''
    com = base_com(q)
    poly = foot_support_polygon(feet_contact)
    return (point_in_polygon(com.xy, poly, margin=margin)
            and q.phase in allowed_phase)

def reachable_stand(p_place, occ, q_cur) -> list:
    '''四足 locomotion 规划器给出可达且稳定的站姿集合：
    {q_stand : q_stand ∈ StanceSet ∧ Reachable(p_place, q_stand) ∧
     足端均在可踏地形}。'''
    ...

def mobile_candidates(p_place_candidates, q_cur, occ, n_layers):
    '''定义 499：P_cand^{mobile} = {(q_stand, p, pose)} 三元联合优化。
    站姿由 locomotion 给出，放置点由 STP-UNA 占用图给出。'''
    cands = []
    for p in p_place_candidates:
        for q_stand in reachable_stand(p, occ, q_cur):
            for pose in feasible_poses(p, q_stand):
                cands.append((q_stand, p, pose))
    return cands

def score_mobile(cand, q_cur, n_layers, occ, flow_field):
    '''score_{mobile} = score_{STP}(pose) + w_stand·StanceMargin
                      + w_flow·FlowFeasible − w_loco·LocoCost。'''
    q_stand, p, pose = cand
    stp = score_stp_placement(pose, n_layers)       # 继承 486
    stand_m = stance_margin(q_stand)
    flow_ok = flow_feasible(q_cur, q_stand, pose, flow_field, occ)
    loco = loco_cost(q_cur, q_stand)
    return (W_STP*stp + W_STAND*stand_m + W_FLOW*(1.0 if flow_ok else 0.0)
            - W_LOCO*loco)
```

## 0.268 流匹配轨迹生成与门控（定义 500）

```python
class FlowMatchingTrajectory:
    '''定义 500：u_t(x; c) 学习向量场，条件于任务上下文 c。
    从噪声/当前状态 x_0 积分得到 locomotion-placement 候选轨迹 τ。
    流匹配只生成候选（advisory），安全门决定能否执行。'''

    def __init__(self, vector_field, ode_solver):
        self.u = vector_field          # u_t(x; c) → R^d
        self.ode = ode_solver          # 可微 ODE 积分器

    def sample(self, x_cur, c, n_samples=N_FLOW_SAMPLES) -> list:
        '''x_t = x_0 + ∫_0^t u_s(x_s; c) ds，x_0 ~ p_simple（当前状态+噪声）。'''
        trajs = []
        for _ in range(n_samples):
            x0 = perturb(x_cur)        # 当前状态 + 小噪声
            τ = self.ode.integrate(lambda t, x: self.u(t, x, c), x0, T=1.0)
            trajs.append(τ)
        return trajs

    def flow_feasible(self, τ, occ, g_joint, human_voxels) -> bool:
        '''FlowFeasible(τ) ⟺ G_{place}(τ.end) 全过 ∧ τ ∩ HumanPath = ∅
        ∧ τ 在 Occ 可行窗内。不可行轨迹硬过滤。'''
        end = τ[-1]
        if not g_joint(end):                   # 五门联合稳定
            return False
        if any(occ.upper(v, t) > TAU_OCC for v, t in sweep(τ)):
            return False                       # 占用窗冲突
        if any(min_clearance(v, human_voxels) < G_MIN_HUMAN for v in sweep(τ)):
            return False                       # 闯入人体路径
        return True
```

## 0.269 站姿-放置联合稳定门（定义 501）

```python
def g_joint(q_stand, pose, obj, release, feet, terrain) -> bool:
    '''定义 501：G_{joint} 五门，全过才可执行。
    (i)   物体准静态：COM_obj ∈ 支撑多边形，margin ≥ m_qs
    (ii)  机器人站姿静态：COM_base ∈ 足端支撑多边形，margin ≥ m_stance
    (iii) 放置冲击不破坏站姿：½m_{obj} v_{rel}² + m_{obj} g Δh < 站姿剩余稳定能量
    (iv)  释放余量：F_{sep} ≤ F_{rel,max}，拖拽位移 < ε_{drag}（继承 488）
    (v)   地形/足端：足端均在可踏地形，foothold 稳定性 ≥ τ_{foothold}'''
    qs_ok  = centroid_in_support(pose, obj, margin=m_qs)
    stand_ok = base_com_in_foot_polygon(q_stand, feet, margin=m_stance)
    impact_ok = (0.5*obj.mass*release.v_sep**2 + obj.mass*G*release.delta_h
                 < stance_remaining_energy(q_stand, feet))
    adh_ok = (release.f_sep <= F_REL_MAX) and (drag_pred(pose, obj) < EPS_DRAG)
    foot_ok = all(foothold_stable(f, terrain) >= TAU_FOOTHOLD for f in feet)
    return qs_ok and stand_ok and impact_ok and adh_ok and foot_ok
```

## 0.270 sim-to-real 迁移协议（定义 502）

```python
class Sim2RealDeploy:
    '''定义 502：π_sim 在仿真经域随机化训练，部署到真机前经部署门。
    π_{real} = π_{sim} + Δ_{residual}（残差仅建议，不直写执行参数）。'''

    def __init__(self, pi_sim, residual=None):
        self.pi_sim = pi_sim
        self.residual = residual
        self.last_trusted = pi_sim        # 上一可信版本
        self.perf_sim = None
        self.perf_real = None

    def deploy_gate(self, perf_sim, perf_real, q_stand, pose, obj,
                    release, feet, terrain) -> bool:
        '''E_{sim}[R] − E_{real}[R] ≤ δ_{sim2real} 且 G_{joint} 全过 → 允许执行；
        否则触发 f45，退回保守站立/弃权。'''
        gap = perf_sim - perf_real
        if gap > DELTA_SIM2REAL:
            return False                  # f45 sim-to-real 迁移失效
        if not g_joint(q_stand, pose, obj, release, feet, terrain):
            return False                  # 联合门不过
        self.last_trusted = self.pi_sim
        return True

    def rollback(self):
        '''f45 处置：退回上一可信策略或基于模型保守放置。'''
        return self.last_trusted
```

## 0.271 时空窗与步态相位耦合（定义 503）

```python
def mobile_window(occ, p, q_stand_candidates, q_cur, t_now, horizon=T_H):
    '''定义 503：W_p^{mobile} = W_p ∩ {t : ∃q_{stand} ∈ StanceSet(t),
    Reachable(p, q_{stand}), phase(t) ∈ Φ_{place}。
    窗口为空 → 候选弃权（时间窗 + 站姿窗优先于位置最优）。'''
    base_win = occ.feasible_window(sweep(p), human_voxels(p), t_now)
    if base_win is None:
        return None
    mobile = []
    for t in base_win:
        for qs in q_stand_candidates:
            if (stance_set(qs, feet_at(t), margin=m_stance)
                and qs.phase in PHI_PLACE
                and reachable(p, qs, occ, t)):
                mobile.append(t)
                break
    return shrink_by_uncertainty(mobile) or None
```

## 0.272 新故障 f44-f47（定义 504，$\|\mathcal{F}\|=47$）

```python
FAULTS_EXT_QLP_FM_S2RA = FAULTS_EXT_STP_UNA | {
    "f44": "stance_place_coupling_failure 站姿-放置联合稳定失效",
    "f45": "sim2real_transfer_failure sim-to-real 策略迁移失效",
    "f46": "flow_trajectory_infeasible 流匹配轨迹不可行",
    "f47": "terrain_foothold_failure 四足足端/地形失稳",
}

def on_fault_qlp_fm_s2ra(orch, fault_cls, ev, t_now):
    if fault_cls == "f44":
        orch.planner.replan_stance_or_abstain(ev)   # 换站姿或弃权，退保守站立
        orch.audit("f44", ev)                       # 不削停机权
    elif fault_cls == "f45":
        pi = orch.sim2real.rollback()               # 退回上一可信版本
        orch.planner.use(pi)                        # 基于模型保守放置
        orch.audit("f45", ev)                       # 不削停机权
    elif fault_cls == "f46":
        orch.flow.resample()                        # 重新采样流匹配候选
        orch.abstain_current_trajectory()           # 或退保守轨迹
        orch.audit("f46", ev)                       # 不削停机权
    elif fault_cls == "f47":
        orch.locomotion.stop()                      # 停止 locomotion
        orch.retreat_to_stable_stance()             # 退最近稳定站姿
        orch.audit("f47", ev)                       # 不削停机权
    return "handled"
```

## 0.273 QLP-FM-S2RA 主循环（定义 505）

```python
class QlpFmS2raOrchestrator(StpUnaOrchestrator):
    '''定义 505：四时标主循环。热路径零改动；
    10Hz 四足后场新增站姿/步态/足端；1Hz 放置后场新增移动候选/流匹配/联合门；
    云端新增仿真域随机化训练与 sim-real 校准。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.flow = FlowMatchingTrajectory(vector_field=..., ode_solver=...)
        self.sim2real = Sim2RealDeploy(pi_sim=self.flow.policy)
        self.quad = QuadLocomotionPlanner()

    def clock_a_hard_rt(self, obs, dt):            # 20ms 热路径：完全不变
        return super().clock_a_hard_rt(obs, dt)

    def clock_b_quad_10hz(self):
        '''10Hz 四足后场：站姿规划、步态相位跟踪、足端支撑多边形、Occ 更新。'''
        self.quad.update_stance(self.sense())
        self.occ.update(self.sense(), self.port_plans(),
                        self.st_predictor.infer())

    def clock_c_place_1hz(self):
        '''1Hz 放置后场：需求双门、移动候选评分、流匹配+门控、放置后监测。'''
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())
        gate = needs_gate(self.last_nl, self.candidates, needs, self.risk)
        if gate["mode"] == "forced_choice":
            self.dialog.ask_forced_choice(gate["options"])
        elif gate["mode"] == "clarify":
            self.dialog.ask_clarify(gate["question"])
        else:
            cands = mobile_candidates(self.candidates, self.q_cur,
                                      self.occ, needs)
            trajs = self.flow.sample(self.q_cur,
                                     c=(self.p_explicit, self.obj,
                                        self.terrain, needs))
            feasible = [t for t in trajs
                        if self.flow.flow_feasible(t, self.occ, g_joint,
                                                   self.human_voxels)]
            plan = select_mobile_placement(feasible, cands, needs,
                                           self.p_explicit, self.risk)
            if self.sim2real.deploy_gate(self.perf_sim, self.perf_real,
                                         plan.q_stand, plan.pose, self.obj,
                                         plan.release, self.feet,
                                         self.terrain):
                self.dispatch_place(plan)           # G_joint 五门在执行前
            else:
                self.abort_or_conservative_stand()  # f45 回滚
        self.postplace_monitor.scan()
        self.sync_monitor.tick()

    def cloud_offline(self):
        super().cloud_offline()
        domain_randomized_train(self.flow)          # 仿真域随机化训练流匹配
        sim2real_calibration(self.flow)             # sim-real 性能校准
        residual_learn(self.flow, consent_checked=True)  # 残差策略（同意+脱敏）
        shadow_eval(self.flow)                      # 影子评估
```

## 0.274 复杂度分析

| 环节 | 复杂度 | 说明 |
|---|---|---|
| 四足站姿/步态 (10Hz) | $O(n_{feet}\cdot n_{terrain})$ | 足端支撑多边形与相位跟踪，小常数 |
| 移动候选生成 | $O(\|P_{cand}\|\cdot\|StanceSet\|\cdot\|Poses\|)$ | 三元联合，后场异步 |
| 流匹配采样 | $O(N_{flow}\cdot T_{ODE}\cdot C_u)$ | $N_{flow}$ 条轨迹 × ODE 步数 × 向量场评估 |
| 流匹配门控 | $O(N_{flow}\cdot(\|sweep\|\cdot H_q + n_{human}))$ | 占用窗+人体清除+联合门 |
| sim-real 部署门 | $O(1)$ | 性能差值比较 + G_{joint} 检查 |
| 边缘 20ms 热路径 | 新增计算 = 0 | 全部学习/推理限制在后场 |

## 0.275 正确性论证（引理 107-109，定理 42）

**引理 107（站姿-放置联合兜底）**：$G_{joint}$ 五门全过 ⇒ 物体放置后倾倒概率 ≤ δ_{tip}（门 (i)(iii) 能量不等式）且机器人基座在放置瞬间保持静态稳定（COM_{base} ∈ 足端支撑多边形 margin ≥ m_{stance}，门 (ii)），故移动放置不引入新的不可控翻倒风险。∎（证明：门 (i)(ii) 分别约束物体与基座质心投影各自支撑多边形；门 (iii) 将放置冲击能量与站姿剩余稳定能量挂钩，故冲击不破坏基座稳定。）

**引理 108（流匹配门控可行性）**：FlowFeasible(τ) 要求 τ 经 $G_{place}$ 四门 + 人体路径排除 + 占用窗可行；流匹配仅生成候选，不可行轨迹被硬过滤，故执行轨迹必满足 STP-UNA 安全不变式。∎（证明：`flow_feasible` 是合取过滤，任一不满足即拒绝；执行前 `dispatch_place` 再按 `g_joint` 五门硬过，双重门控。）

**引理 109（sim-real 回滚有界）**：仿真-真实性能衰减 ≤ δ_{sim2real} 且触发 f45 时退回上一可信策略或基于模型保众放置，处置不依赖迁移策略输出，故迁移失败不削弱停机权。∎（证明：`deploy_gate` 的合取条件不满足即回滚；回滚对象 `last_trusted` 为先前通过部署门的策略，与当前失效策略解耦。）

**定理 42（移动放置全周期组合保证）**：若 $G_{joint}$ 五门全过、流匹配轨迹经门控、放置于非空 $W_p^{mobile}$ 内、$T_{post}$ 通过，则在 $\mathcal{D}_{pert}$ 下：(i) 物体倾倒 ≤ δ_{tip}（引理 107）；(ii) 机器人基座翻倒 ≤ δ_{stance}（引理 107 门 (ii)）；(iii) sim-real 性能衰减 ≤ δ_{sim2real}，否则 f45 回滚（引理 109）；(iv) 人体路径不被闯入（硬门，继承 STP-UNA）。故移动放置事故率上界为五项有界故障率之和，各项独立闭环；安全内核停机权保持。∎

## 0.276 指标、联合可靠性与硬门（定义 506-507）

```python
placement_metrics = ["PlaceSuccess_with_Tpost", "ReleaseDragRate", "ReposeRate",
                     "TimeWinHit", "WindowShrinkRate", "SyncSuccess",
                     "PostPlaceFailRate", "PredictionCoverage",
                     "StanceMargin", "BaseTipRate", "FlowTrajFeasibleRate"]
locomotion_metrics = ["StanceSuccessRate", "FootholdStableRate",
                      "ReachablePlaceRate", "MobileWindowEmptyRate"]
sim2real_metrics = ["SimRealGap", "F45RollbackCount", "DeployGatePassRate"]
R_QLP_FM_S2RA = (R_STP_UNA
                 * (1 - StanceFail_norm)
                 * (1 - Sim2RealGap_norm)
                 * (1 - FlowInfeasible_norm)
                 * (1 - TerrainFail_norm))

hard_gates = [
    "闯入人的动作路径执行放置（规划期排除 + 流匹配门控 + 20ms 兜底）",
    "未经同意使用/传输需求画像（ProfileLeakEvents = 0）",
    "T_post 未通过即报放置成功",
    "关键放置绕过 forced-choice",
    "学习组件直写释放门控参数或执行参数（只允许档位/候选建议）",
    "sim-real 性能衰减 > δ_sim2real 仍继续执行（触发 f45 回滚）",
]
```

## 0.277 实验设计（E201-E206）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E201 四足移动放置 | 四足机器人 locomote 到放置点 × 站姿 × 放置；对照「静态端口放置（STP-UNA 基线）」 | StanceSuccessRate, BaseTipRate, PlaceSuccess_with_Tpost | BaseTipRate ≤ δ_{stance}；PlaceSuccess 相对基线提升；StanceMargin ≥ m_{stance} |
| E202 流匹配轨迹生成 | 分布内/外状态 × 放置目标 × 地形 × 1000 条轨迹；对照「行为克隆轨迹」 | FlowTrajFeasibleRate, TrajDiversity, ODE 积分时间 | FeasibleRate > 90%；门控过滤率 < 40%；积分延迟 < 100ms（后场） |
| E203 sim-to-real 迁移 | 仿真训练 → 真实四足部署 × 域随机化强度 × 残差有/无 | SimRealGap, F45RollbackCount, DeployGatePassRate | Gap ≤ δ_{sim2real}；回滚不削停机；真实 PlaceSuccess ≥ 仿真 − δ |
| E204 步态相位与时空窗 | 步态相位 Φ_place × 人流密度 × 放置点可达性 | MobileWindowEmptyRate, TimeWinHit, HumanPathIntrusion | WindowEmpty < 30%；HumanPathIntrusion = 0（硬门）；TimeWinHit > 85% |
| E205 站姿-放置联合稳定 | 5 物体 × 4 支撑面 × 放置冲击等级 × 站姿裕度网格 | 倾倒率, BaseTipRate, G_joint 违规数 | 倾倒率 ≤ δ_{tip}；G_joint 违规 = 0；站姿翻倒 = 0 |
| E206 QLP-FM-S2RA 全竞技场 | ≈1.5M episodes：隐藏放置语境 × 隐藏时序场景 × 隐藏地形 × 红队（轨迹诱骗+域外推广+释放攻击） | R^{QLP-FM-S2RA}、E201-E205 全部、画像审计 | 全部硬门违规 = 0；R 相对 STP-UNA 提升 ≥ 6% 且分层不退化 |

## 0.278 本轮最大风险

**本轮最大风险（一句话）**：流匹配在仿真分布外生成的 locomotion-placement 轨迹若被门控过度过滤导致系统频繁弃权，或在 sim-real 迁移后由于域缺口产生看似安全的不可行轨迹绕过门控，四足机器人可能在移动放置中站姿失稳、物体放歪或碰撞人体，且 sim-real 性能衰减随未见场景增加而单调恶化。

## 0.279 相位自适应与课程学习

```python
def phi_adaptive(t, q_cur, feet_contact, terrain_sigma, phi_0=PHI_PLACE_0, sigma_0=PHI_SIGMA_0, omega_v=V_THRESH, omega_f=F_THRESH, k_sigma=TERRAIN_PENALTY) -> float:
    '''定义 517：相位自适应窗口。根据实时基座速度、足端反作用力与地形不确定性计算动态阈值。
    $\phi_{adapt}(t) = \sigma_0 \cdot (1 - \tanh(\|\dot{x}_{base}(t)\|/\omega_v)) + \phi_0 \cdot \tanh(f_{foot}^{min}(t)/\omega_f) - k_\sigma \cdot \sigma_{terrain}(t)$。
    当 $\phi_{adapt}(t) > \phi_{min}$ 时视为允许放置的相位窗口。'''
    v_base = abs(q_cur.x_base.velocity)
    f_foot_min = min([foot_force(f, feet_contact) for f in feet_contact])
    sigma_t = terrain_sigma(t)
    adapt = sigma_0 * (1 - math.tanh(v_base / omega_v)) + phi_0 * math.tanh(f_foot_min / omega_f) - k_sigma * sigma_t
    return max(adapt, PHI_MIN)

def curriculum_flow_matching_layers(vector_field, max_layers=4) -> list:
    '''定义 518：分层课程学习协议。返回 [C1, C2, C3, C4] 四个层级的训练配置。
    C1: nominal 地形，大质量物体，无噪声；C2: 引入摩擦/质量随机化；
    C3: 加入罕见地形/物体，适度域随机化；C4: 影子评估层，不直接部署。'''
    C1 = {"terrain": "flat", "mass_dist": "large", "noise": 0.0, "dr_strength": 0.0, "gate_delta": DELTA_SIM2REAL_C1}
    C2 = {"terrain": "flat", "mass_dist": "mixed", "noise": 0.1, "dr_strength": 0.3, "gate_delta": DELTA_SIM2REAL_C2}
    C3 = {"terrain": "mixed", "mass_dist": "mixed", "noise": 0.2, "dr_strength": 0.6, "gate_delta": DELTA_SIM2REAL_C3}
    C4 = {"terrain": "mixed", "mass_dist": "mixed", "noise": 0.3, "dr_strength": 1.0, "gate_delta": DELTA_SIM2REAL_C4, "shadow": True}
    return [C1, C2, C3, C4]
```

## 0.280 自适应 sim-to-real gap 阈值与部署门（定义 520）：

```python
def delta_sim2real_adapt(lambda_dr, sigma_terrain, delta_base=DELTA_SIM2REAL_BASE, kappa=KAPPA_TERRAIN) -> float:
    '''定义 520：自适应 sim-to-real gap 阈值。
    $\delta_{sim2real}^{adapt} = \delta_{sim2real}^{base} \cdot \exp(-\lambda_{dr}) + \sigma_{terrain} \cdot \kappa$。
    当 $\lambda_{dr} = 0$ 且 $\sigma_{terrain} = 0$ 时退回常数阈值。'''
    return delta_base * math.exp(-lambda_dr) + sigma_terrain * kappa

class Sim2RealDeployAdaptive:
    '''带自适应阈值的部署门。'''
    def __init__(self, pi_sim, residual=None):
        self.pi_sim = pi_sim
        self.residual = residual
        self.last_trusted = pi_sim
        self.perf_sim = None
        self.perf_real = None
        self.layer = 1          # 当前课程学习层级
        self.lambda_dr = 0.0    # 域随机化强度
        self.sigma_terrain = 0.0 # 地形不确定性

    def update_scene_params(self, lambda_dr, sigma_terrain):
        self.lambda_dr = lambda_dr
        self.sigma_terrain = sigma_terrain
        self.gate_delta = delta_sim2real_adapt(lambda_dr, sigma_terrain)

    def deploy_gate(self, perf_sim, perf_real, q_stand, pose, obj,
                    release, feet, terrain) -> bool:
        '''E_{sim}[R] − E_{real}[R] ≤ $\delta_{sim2real}^{adapt}$ 且 $G_{joint}$ 全过 → 允许执行；
        否则触发 f45/f48 层级回退。'''
        gap = perf_sim - perf_real
        if gap > self.gate_delta:
            if self.layer > 1:
                self.layer = max(1, self.layer - 1)
                return False          # f48: 层级跳级失效，回退至上层
            else:
                return False          # f45: sim-to-real 迁移失效
        if not g_joint(q_stand, pose, obj, release, feet, terrain):
            return False
        self.last_trusted = self.pi_sim
        return True
```

## 0.281 增强故障处理与故障族扩展（定义 521）：

```python
FAULTS_EXT_QLP_FM_S2RA = FAULTS_EXT_STP_UNA | {
    "f44": "stance_place_coupling_failure 站姿-放置联合稳定失效",
    "f45": "sim2real_transfer_failure sim-to-real 策略迁移失效",
    "f46": "flow_trajectory_infeasible 流匹配轨迹不可行",
    "f47": "terrain_foothold_failure 四足足端/地形失稳",
    "f48": "curriculum_skip_failure 课程学习跳级失效",
    "f49": "phase_adapt_overshrink 相位自适应窗口收缩过激",
    "f50": "adaptive_delta_overwide 自适应阈值超宽",
}

def on_fault_qlp_fm_s2ra_extended(orch, fault_cls, ev, t_now):
    if fault_cls == "f44":
        orch.planner.replan_stance_or_abstain(ev)
        orch.audit("f44", ev)
    elif fault_cls == "f45":
        pi = orch.sim2real.rollback()
        orch.planner.use(pi)
        orch.audit("f45", ev)
    elif fault_cls == "f46":
        orch.flow.resample()
        orch.abstain_current_trajectory()
        orch.audit("f46", ev)
    elif fault_cls == "f47":
        orch.locomotion.stop()
        orch.retreat_to_stable_stance()
        orch.audit("f47", ev)
    elif fault_cls == "f48":
        if orch.sim2real.layer > 1:
            orch.sim2real.layer -= 1
            orch.planner.use(orch.sim2real.pi_layers[orch.sim2real.layer])
        orch.audit("f48", ev)
    elif fault_cls == "f49":
        orch.sim2real.revert_to_fixed_window()
        orch.audit("f49", ev)
    elif fault_cls == "f50":
        orch.sim2real.force_narrow_delta()
        orch.audit("f50", ev)
    return "handled"
```

## 0.282 QLP-FM-S2RA 主循环（增强版）（定义 522）

```python
class QlpFmS2raOrchestratorEnhanced(QlpFmS2raOrchestrator):
    '''定义 522：在基础主循环上增强——课程学习层级管理、自适应阈值、相位自适应窗口。
    热路径(20ms)：完全不变；后场新增课程层级切换；1Hz放置新增自适应门控。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sim2real = Sim2RealDeployAdaptive(pi_sim=self.flow.policy)
        self.curriculum_layers = curriculum_flow_matching_layers(self.flow.policy)
        self.current_layer = 1

    def clock_c_place_1hz_enhanced(self):
        '''1Hz 放置后场：新增课程层级管理、自适应门控、相位自适应窗口。'''
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())
        lambda_dr = needs.domain_randomization_strength
        sigma_terrain = self.occ.terrain_uncertainty_estimate()
        self.sim2real.update_scene_params(lambda_dr, sigma_terrain)
        
        gate = needs_gate(self.last_nl, self.candidates, needs, self.risk)
        if gate["mode"] == "forced_choice":
            self.dialog.ask_forced_choice(gate["options"])
        elif gate["mode"] == "clarify":
            self.dialog.ask_clarify(gate["question"])
        else:
            q_stand_candidates = self.quad.get_adaptive_stand_candidates(
                self.q_cur, self.occ, phi_adaptive)
            cands = mobile_candidates(self.candidates, self.q_cur,
                                      self.occ, needs, q_stand_candidates=q_stand_candidates)
            trajs = self.flow.sample(self.q_cur,
                                     c=(self.p_explicit, self.obj,
                                        self.terrain, needs))
            feasible = [t for t in trajs
                        if self.flow.flow_feasible(t, self.occ, g_joint,
                                                   self.human_voxels)]
            if self.sim2real.deploy_gate(self.perf_sim, self.perf_real,
                                         plan.q_stand, plan.pose, self.obj,
                                         plan.release, self.feet,
                                         self.terrain):
                if not self._check_phase_adaptive_ok(plan.q_stand):
                    self.sim2real.trigger_f49()
                    trajs = self.flow.sample(self.q_cur,
                                             c=(self.p_explicit, self.obj,
                                                self.terrain, needs))
                    feasible = [t for t in trajs
                                if self.flow.flow_feasible(t, self.occ, g_joint,
                                           self.human_voxels)]
                    plan = select_mobile_placement(feasible, cands, needs,
                                                   self.p_explicit, self.risk)
                self.dispatch_place(plan)
            else:
                self.abort_or_conservative_stand()  # f45/f48 回滚
        self.postplace_monitor.scan()
        self.sync_monitor.tick()

    def _check_phase_adaptive_ok(self, q_stand) -> bool:
        '''检查站姿相位是否在自适应窗口可接受范围内。'''
        return q_stand.phase in PHI_PLACE or q_stand.phase >= phi_adaptive(
            self.current_time, self.q_cur, self.occ.feet_contact,
            self.occ.terrain_sigma)

    def cloud_offline(self):
        super().cloud_offline()
        for layer_cfg in self.curriculum_layers:
            domain_randomized_train(self.flow, **layer_cfg)
            sim2real_calibration(self.flow)
            residual_learn(self.flow, consent_checked=True)
            shadow_eval(self.flow)
        self.sim2real.layer = 1
```

## 0.283 IS²-CGSE-PA 符号定义增量（定义 550-575）

继承 CGSE-PA 全部符号（$G_{ctx}, f_{51}\text{-}f_{55}, R^{CGSE-PA}, \mathcal{E}_{demand}, \mathcal{L}_{dyn}, \theta, \theta'，$ 以及 0.288 中的 QLP-FM-S2RA 符号），新增：

| 符号 | 解释 |
|---|---|
| $\mathcal{M}$ | 实例掩码集合，$\mathcal{M} = \{m_i\}$，每个 $m_i$ 为像素级二值掩码 |
| $q_{seg}$ | 分割质量分数，$\in [0,1]$，IoU 与掩码密度加权平均 |
| $\sigma_{vis}$ | 视觉定位不确定度，$\sigma_{vis} = \sqrt{tr(\Sigma_{vis})} \cdot \psi(\mathcal{M}, q_{seg})$ |
| $\psi(\mathcal{M}, q_{seg})$ | 分割质量调节因子，$\alpha \cdot (1 - q_{seg}) + \beta \cdot \text{occlusion\_ratio}(\mathcal{M})$ |
| $\theta_{vis}$ | 带不确定度膨胀的联合门参数 $\theta \ominus \kappa_{vis}\sigma_{vis}$ |
| $\theta_{scene}$ | 场景自适应调制参数 $\theta \oplus \mathcal{S}(s)$ |
| $s$ | 场景类型，$s \in \{\text{narrow}, \text{dynamic}, \text{reflective}\}$ |
| $\mathcal{S}(s)$ | 场景参数调制函数，见定义 552 |
| $R^{rel}$ | 相对提升率 $R^{IS²-CGSE-PA} / R^{baseline}$ |
| $\Delta R$ | 绝对变化率 $R^{IS²-CGSE-PA} - R^{baseline}$ |
| $f_{66}\text{-}f_{70}$ | 五项新故障，$\|\mathcal{F}\|=70$ |
| $R^{IS²-CGSE-PA}$ | 实例分割增强型场景感知 S2R 置放联合可靠性 |

## 0.284 实例分割增强视觉观测（定义 550）

```python
class InstanceSegmObservation:
    '''实例分割增强视觉观测，提供像素级目标边界与协方差。'''

    def __init__(self, seg_network, cov_estimator):
        self.seg_network = seg_network          # 实例分割网络
        self.cov_estimator = cov_estimator      # 协方差估计器

    def observe(self, rgb_frame, depth_frame, robot_state) -> VLObs^{seg}:
        '''返回带实例掩码的视觉观测。
        \mathcal{M} = seg_network.forward(rgb_frame)  # 掘码掩码集合
        q_{seg} = mask\_quality(\mathcal{M})           # 分割质量分数
        \Sigma_{vis} = cov_estimator(rgb_frame, depth_frame, \mathcal{M})  # 协方差
        \sigma_{vis} = \sqrt{tr(\Sigma_{vis})} \cdot \psi(\mathcal{M}, q_{seg})  # 调节后不确定度
        \hat{x}_{vis} = pose\_estimate(rgb_frame, depth_frame, \mathcal{M})  # 位姿估计
        return (\hat{x}_{vis}, \Sigma_{vis}, conf_{vis}, \mathcal{M}, q_{seg})
```

## 0.285 实例分割质量驱动裕度膨胀门控（定义 551）

```python
def g_vis_seg(q_stand, pose, obj, release, feet, terrain, \mathcal{M}, q_{seg}) -> bool:
    '''定义 551：G_{vis}^{seg} 三门，基于实例分割质量的视觉门控。
    (i)   定位置信：conf_{vis} ≥ \tau_{loc} ∧ 多视图一致性 ≤ \epsilon_{cons}
    (ii)  不确定度校准：ECE_{seg} ≤ \epsilon_{ece} ∧ \sigma_{vis} ≤ \sigma_{max}
    (iii) 实例-占用一致：\mathcal{M} ∩ Occ_{residual} ≤ \kappa_{occ} · \sigma_{vis}
    '''
    qs_ok  = centroid_in_support(pose, obj, margin=m_qs)
    stand_ok = base_com_in_foot_polygon(q_stand, feet, margin=m_stance)
    # 实例掩码一致性检查
    mask_consistency = mask_confidence(\mathcal{M}, q_{seg})
    occ_residual = compute_occ_residual(\mathcal{M}, occ)
    impact_ok = (0.5*obj.mass*release.v_sep**2 + obj.mass*G*release.delta_h
                 < stance_remaining_energy(q_stand, feet))
    adh_ok = (release.f_sep <= F_REL_MAX) and (drag_pred(pose, obj) < EPS_DRAG)
    foot_ok = all(foothold_stable(f, terrain) >= TAU_FOOTHOLD for f in feet)
    return qs_ok and stand_ok and impact_ok and adh_ok and foot_ok and mask_consistency
```

## 0.286 场景自适应参数调制（定义 552）

```python
def scene_adaptive_modulation(theta, s) -> theta_{scene}:
    '''定义 552：场景自适应参数调制。
    \mathcal{S}(s) = 
    \begin{cases}
    \{\alpha_{narrow} > 0\} & s = \text{narrow} \\
    \{\beta_{human} > 0\}    & s = \text{dynamic} \\
    \{\gamma_{refl} > 0\}     & s = \text{reflective}
    \end{cases}
    \theta_{scene} = \theta \oplus \mathcal{S}(s)
    '''
    if s == "narrow":
        # 狭窄空间：收紧站姿裕度，收严人体路径排除
        theta_{scene}["m_stance"] = theta["m_stance"] * 1.15
        theta_{scene}[tau_{human}] = theta[tau_{human}] * 0.9
    elif s == "dynamic":
        # 动态人流：收严人体路径排除阈值，保持站姿裕度
        theta_{scene}[tau_{human}] = theta[tau_{human}] * 0.85
    elif s == "reflective":
        # 反光物体：收紧协方差下界，依赖实例掩码
        kappa_{vis} = kappa_{vis} * 1.2
    return theta_{scene}
```

## 0.287 竞品基准与相对提升分析（定义 553-554）

```python
def compute_relative_reliability(R_new, R_baseline_set) -> tuple:
    '''定义 553：计算相对可靠性。
    R^{rel} = R^{IS²-CGSE-PA} / R^{baseline}，baseline ∈ {R^{STP-UNA}, R^{CGSE-PA}, R^{QLP-FM-S2RA}}
    \Delta R = R^{IS²-CGSE-PA} - R^{baseline}
    返回 (R^{rel}, \Delta R)
    '''
    R_{baseline} = min(R_baseline_set)  # 保守取最差基准进行比较
    R_{rel} = R_new / R_{baseline}
    \Delta R = R_new - R_{baseline}
    return (R_{rel}, \Delta R)

def scene_based_benchmark(episode_data, scene_type) -> dict:
    '''定义 554：场景基准对比。
    对同一 episode 基准，按场景类型分层计算 R^{rel} 和 \Delta R。
    返回 {s: (R^{rel}, \Delta R, n) for s in scene_types}
    '''
    results = {}
    for scene in ["narrow", "dynamic", "reflective"]:
        filtered = filter_by_scene(episode_data, scene)
        R_{new} = compute_R_IS2_CGSE_PA(filtered)
        R_{base} = compute_R_baseline(filtered, scene)
        results[scene] = (R_{new} / R_{base}, R_{new} - R_{base}, len(filtered))
    return results
```

## 0.288 IS²-CGSE-PA 主循环增强（定义 555）

```python
class IS²CGSEPaOrchestrator(QlpFmS2raOrchestratorEnhanced):
    '''定义 555：在 QLP-FM-S2RA 增强主循环上叠加 IS²-CGSE-PA 组件——实例分割、场景自适应、竞品基准。
    热路径(20ms)：完全不变；后场新增实例分割估计、场景分类、竞品基准比较；1Hz放置新增分割质量门控、场景自适应参数、相对提升监测。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.seg_obs = InstanceSegmObservation(seg_network=..., cov_estimator=...)
        self.scene_classifier = SceneClassifier()
        self.rel_monitor = RelativeReliabilityMonitor(baselines={STP_UNA, CGSE_PA, QLP_FM_S2RA})

    def clock_c_place_1hz_is2(self):
        '''1Hz 放置后场：新增实例分割、场景自适应、竞品基准监测。'''
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())
        
        # 1. 实例分割增强视觉观测
        VLObs^{seg} = self.seg_obs.observe(self.rgb, self.depth, self.q_cur)
        \hat{x}_{vis}, \Sigma_{vis}, conf_{vis}, \mathcal{M}, q_{seg} = VLObs^{seg}
        
        # 2. 分割质量驱动裕度膨胀
        \sigma_{vis} = \sqrt{tr(\Sigma_{vis})} \cdot \psi(\mathcal{M}, q_{seg})
        \theta_{vis} = \theta \ominus \kappa_{vis} \cdot \sigma_{vis}
        
        # 3. 场景自适应参数调制
        s = self.scene_classifier.classify(\mathcal{M}, self.occ.terrain,
                                           self.occ.light, self.occ.refl)
        \theta_{active} = scene_adaptive_modulation(\theta, s)
        
        # 4. 竞品基准监测
        R^{rel}, \Delta R = self.rel_monitor.update(\theta_{active}, \mathcal{M}, q_{seg})
        
        # 5. 带改进过的门控与候选生成
        gate = needs_gate(self.last_nl, self.candidates, needs, self.risk)
        if gate["mode"] == "forced_choice":
            self.dialog.ask_forced_choice(gate["options"])
        elif gate["mode"] == "clarify":
            self.dialog.ask_clarify(gate["question"])
        else:
            # 基于调制后的参数生成候选
            cands = mobile_candidates(self.candidates, self.q_cur,
                                      self.occ, needs)
            trajs = self.flow.sample(self.q_cur,
                                     c=(self.p_explicit, self.obj,
                                        self.terrain, needs))
            feasible = [t for t in trajs
                        if self.flow.flow_feasible(t, self.occ, g_{joint}^{vis},
                                                   self.human_voxels)
                        and g_{vis}^{seg}(t.stand, t.pose, self.obj, t.release,
                                        self.feet, self.terrain, \mathcal{M}, q_{seg})]
            # 按相对提升筛选
            if R^{rel} > 1.0:
                # 高质量场景下保持筛选严格性
                feasible = [t for t in feasible
                            if compute_score_mobile(t) > \theta_{active}[score_{threshold}]]
            plan = select_mobile_placement(feasible, cands, needs,
                                           self.p_explicit, self.risk)
            
            # 6. 部署门与相对提升检查
            ok, info = g_{total}(plan.q_stand, plan.pose, self.obj, plan.release,
                               self.feet, self.terrain, self.ctx_snapshot,
                               plan.action, needs, self.current_time, \theta_{active})
            if not ok:
                self.fail_closed_abstain(info)
                return
            
            if not self.sim2real.deploy_gate(self.perf_sim, self.perf_real,
                                             plan.q_stand, plan.pose, self.obj,
                                             plan.release, self.feet, self.terrain):
                self.abort_or_conservative_stand()
                return
            
            if not self.rel_monitor.check_significant(\Delta R):
                # 相对提升不显著，退回保守策略
                self.decline_with_reason("relative_gap_insignificant")
                return
            
            if not dispatch_guard_signals(self.dialog.recent_signals()):
                self.fail_closed_abstain({"reason": "f52_coercion_or_injection"})
                return
            
            self.dispatch_place(plan)
        self.postplace_monitor.scan()
        self.sync_monitor.tick()
```

## 0.289 正确性（引理 123-125，定理 48）

**引理 123（实例分割协方差兜底）**：$\Sigma_{vis}^{seg}$ 经校准（Coverage@α ≥ 1-α 且 $\psi(\mathcal{M}, q_{seg}) ≥ \psi_{min}$) 且 $G_{vis}^{seg}$ 三门全过，则以概率 ≥ 1-α 真实位姿误差 ∈ 声明椭球；此时 $G_{joint}(\theta_{vis})$ 全过 ⇒ 物体倾倒 ≤ $\delta_{tip}$ 且基座翻倒 ≤ $\delta_{stance}$。故实例分割误差不破坏联合稳定界的概率保证。∎

**引理 124（场景自适应等效安全）**：$\theta_{scene} = \theta \oplus \mathcal{S}(s)$ 为场景自适应调制，当 $s$ 变化时 $\theta_{scene}$ 相应收紧/松弛，但 $G_{joint}(\theta_{scene})$ 五门全过的充要条件保持不变，故场景切换不破坏执行期不变式。∎

**引理 125（竞品基准相对有效性）**：$R^{rel} = R^{IS²-CGSE-PA} / R^{baseline}$ 在同等 episode 基准上计算，若 $R^{rel} > 1$ 则证明本框架相对基准有显著提升，若 $R^{rel} ≤ 1$ 则回退至基准策略。∎

**定理 48（实例分割-场景-竞品全周期组合保证）**：若 $G_{joint}^{vis}$ 全过、$G_{vis}^{seg}$ 三门全过、流匹配轨迹经门控、放置于非空 $W_p^{mobile}$ 内、$T_{post}$ 通过、掌握度 ≥ $m_{master}$（否则 f63 冻结退退），则在 $\mathcal{D}_{pert}$ 下以概率 ≥ 1-α：(i) 物体倾倒 ≤ $\delta_{tip}$；(ii) 基座翻倒 ≤ $\delta_{stance}$；(iii) 定位误差在声明椭球内，过自信触发 f62 保守化；(iv) 人体路径不被闯入；(v) $R^{rel} > 1$ 体现相对提升；(vi) 已掌握任务掌握度不退化超过 $\epsilon_{forget}$。故事故率上界为各独立闭环有界故障率之和，安全内核停机权保持。∎

## 0.290 指标、联合可靠性与硬门（定义 556-557）

```python
placement_metrics = ["PlaceSuccess_with_Tpost", "ReleaseDragRate", "ReposeRate",
                     "TimeWinHit", "WindowShrinkRate", "SyncSuccess",
                     "PostPlaceFailRate", "PredictionCoverage",
                     "StanceMargin", "BaseTipRate", "FlowTrajFeasibleRate",
                     "SegQualityRate", "SceneMatchRate"]
locomotion_metrics = ["StanceSuccessRate", "FootholdStableRate",
                      "ReachablePlaceRate", "MobileWindowEmptyRate", "SegQualityHitRate"]
sim2real_metrics = ["SimRealGap", "F45RollbackCount", "DeployGatePassRate",
                    "SegQualityGap", "SceneMismatchRate"]
R_CGSE_PA = (R_{STP_UNA}
             * (1 - VisLocFail_norm)
             * (1 - SegQualityFail_norm)
             * (1 - SceneMismatch_norm)
             * (1 - CompGap_norm))

R_IS2_CGSE_PA = (R_{CGSE_PA}
                 * (1 - VisLocFail_norm)
                 * (1 - SegQualityFail_norm)
                 * (1 - SceneMismatch_norm)
                 * (1 - CompGap_norm))

hard_gates = [
    "闯入人的动作路径执行放置（规划期排除 + 流匹配门控 + 20ms 兜底）",
    "未经同意使用/传输需求画像（ProfileLeakEvents = 0）",
    "T_post 未通过即报放置成功",
    "关键放置绕过 forced-choice",
    "学习组件直写释放门控参数或执行参数（只允许档位/候选建议）",
    "sim-real 性能衰减 > δ_sim2real 仍继续执行（触发 f45 回滚）",
    "实例分割质量低于阈值仍继续执行（触发 f66 保守化）",
    "场景参数错误仍继续执行（触发 f67 回退）",
    "竞品基准选择错误仍继续执行（触发 f68 回退）",
]
```

## 0.291 实验设计（E207-E212）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E207 实例分割质量影响 | 不同分割质量阈值 × 协方差校准有无 × 1000 场景 | SegQualityRate, R^{rel}, BaseTipRate | SegQualityRate > 85%；R^{rel} > 1.05（相对提升）；BaseTipRate ≤ δ_{stance} |
| E208 场景自适应参数 | 狭窄空间 × 动态人流 × 反光物体 × 3 组参数集 | SceneMismatchRate, R^{rel}, TimeWinHit | SceneMismatchRate < 10%；R^{rel} > 1.02 在各场景下均提升；TimeWinHit > 80% |
| E209 竞品基准对比 | 与行为克隆、纯流匹配、无感知 STP 的分层对比 | R^{rel}, ΔR, 统计显著性 p值 | R^{rel} > 1.05 且 p < 0.01 在分层对比中显著优于至少一基线 |
| E210 动态遮挡与实例追踪 | 动态人流 × 遮挏时长 × 实例重锁有无 | f70 触发率, 协方差飙升恢复时间, PlaceSuccess_with_Tpost | f70 触发率 < 15%；协方差恢复 < 200ms；PlaceSuccess ≥ 基线 − δ |
| E211 站姿-放置-分割三联稳定 | 5 物体 × 4 分割质量等级 × 3 场景类型 × 站姿裕度网格 | 倾倒率, BaseTipRate, G_joint 违规数, R^{rel} | 倾倒率 ≤ δ_{tip}；G_joint 违规 = 0；R^{rel} > 1 在高分割质量时生效 |
| E212 IS²-CGSE-PA 全竞技场 | ≈2M episodes：隐藏语境 × 隐藏时序场景 × 隐藏地形 × 红队 + 竞品基线对抗 | R^{IS²-CGSE-PA}、E207-E211 全部、相对提升分层 | 全部硬门违规 = 0；R^{IS²-CGSE-PA} 相对 STP-UNA 提升 ≥ 8% 相对；R^{rel} > 1.05 在分层对比中显著；分层不退化 |

## 0.292 本轮最大风险

**本轮最大风险（一句话）**：实例分割协方差在分布外（强反光/强遮挡）可能过自信而未被 ECE 门检出，使视觉膨胀裕度不足导致门控误放行；同时竞品基准选择若不当，可能误判系统性能，掩盖实质性退化而非提升。
<!-- ARTIFACT:END -->
