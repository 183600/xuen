<!-- IDEA:START -->
# 灵感循环 · 第22轮（新循环第 1 轮；灵感词：具身智能大模型 / 动作空间 / 视觉语言动作模型）

> 检索日期：2026-12-26。承接 FWK-HE-OV-FTC-PA（定义 558-581，引理 126-128，定理 49，$\|\mathcal{F}\|=80$，实验 E219-E224）的全部积累，本轮提出 **Hierarchical-Action VLA-enhanced FWK-HE-OV-FTC-PA（HAS-VLA-FWK-HE-OV-FTC-PA，简称 HVLPA）**：一个「分层动作空间 + VLA 统一语义-几何骨干 + 技能白名单守卫」的三重扩展。核心主张：FWK-HE-OV-FTC-PA 已具备流匹配轨迹、世界模型预测与知识图谱语义约束，但仍存在三个继发缺口：(a) **语义断层**——语言需求（「轻放那个易碎的花瓶」）只在属性推断与 needs_gate 处进入系统，动作生成与语言脱节，流匹配在全空间采样导致分布外发散（f76）；(b) **管道式阈值堆叠**——分割/标定/属性/流/世界模型/知识图谱六个组件各自为政，靠末端门控串联，缺乏「语义先验 → 参数先验 → 轨迹条件化」的正向信息流；(c) **技能层缺失**——放置被建模为单一连续轨迹问题，无法表达「轻放 vs 标准放」「先换站姿再放」这类离散结构化决策，故障降级时也缺乏技能级的替代语义。三个灵感词互补：**视觉语言动作模型（VLA）**提供统一骨干 $\mathfrak{B}_{vla}$，把开放词汇属性（第 20 轮 $\mathcal{E}_{ov}$）、知识图谱融合（第 21 轮 $\mathcal{E}_{ov}^{kg}$）与场景理解统一进一个语言条件化模型，语言直接条件化技能选择与基元参数；**动作空间**从扁平连续空间重构为三层 $\Sigma = \Sigma_{skill} \times \Sigma_{prim} \times \Sigma_{joint}$，技能 token 白名单 + 前置条件守卫 + 参数域约束 + 条件化流匹配，逐层收窄、逐层可验证；**具身智能大模型**的预训练常识成为属性推断与世界模型的共同先验，同时引入其特有风险「幻觉」，以接地校验（grounding）+ 多采样自一致性 + 物理-语义冲突检测三道防线抑制。全部学习/推理组件仅 planner_input/advisory 权限；20ms 安全通道与释放档位由 STP-UNA 硬保证，VLA 永不阻塞热路径、永不直写释放门控参数。

**直觉解释（先给画面，再给定义）**：

- **分层动作空间（逐层收窄的漏斗）**：像一位主厨把「做一道菜」分解为菜谱（技能序列）→ 每步的火候与用量（基元参数）→ 具体的翻炒动作（关节轨迹）。语言「轻放易碎花瓶」先映射到菜谱层——选择 place_gentle 技能 token；菜谱层规定该技能只允许低释放速度档、增大对齐容差（基元参数域 Param(s)）；最后流匹配只在「轻放」条件化的局部流形上生成关节轨迹。每层都有可形式化验证的前置/后置条件，语言到动作的断层被一个可审计的漏斗填平；流匹配的采样流形从全空间收缩为 D_cond(θ_p) ⊆ D_full，发散风险（f76）随流形收窄而下降。

- **VLA 统一骨干（一个会看、会读、会说的语义-几何中枢）**：像把此前分工的翻译、测绘、评估员合并成一位通才助理——$\mathfrak{B}_{vla}$ 同时输入 RGB-D、语言描述、知识图谱检索子图（作为交叉注意力软提示）与场景上下文，一次前向输出：技能 token 分布 $\pi_{skill}$、物体属性推断 $(m, \mu, fragility, conf_{vla})$、目标位姿分布 $(\hat{x}_{place}, \Sigma_{place})$、多采样自一致性 $sc_{vla}$、空间声明集合 $S_{gnd}$。它不替换而是**并联**第 20/21 轮的 $\mathcal{E}_{ov}^{kg}$ 与 KG 检索：VLA 属性与 CAD/KG/力觉通道冲突超过 $\delta_{attr}$ 即触发 f83，以物理观测为准。它的每个空间声明必须通过接地校验——「模型说的位置」必须与深度/本体感知对得上，否则按幻觉丢弃。

- **技能白名单守卫（把语义选择变成可验证的守卫）**：像电梯的楼层按钮面板——VLA 无论「想」去哪，只能按面板上存在的按钮（白名单 WL），且每个按钮带门禁条件（前置门合取 Pre(s)）与载重限制（参数域 Param(s)）。$\text{Pre}(s)$ 被构造为既有六门条件的子集合取，故 VLA 的语义选择是「既有安全集合内的选择算子」：它能让系统更快找到安全动作，但永远无法创造既有门控未放行的新动作——这是引理 129 的单调安全性。

**本轮动机**（对接 FWK-HE-OV-FTC-PA 遗留与新缺口）：
1. **遗留「流匹配全空间采样发散」**：定义 576 的流匹配在完整状态空间积分，分布外易发散（f76）。本轮将其条件化于技能基元参数 θ_p，采样流形收缩为 D_cond(θ_p)，引理 131 证明触发率不升。
2. **遗留「语言-动作语义断层」**：语言目前只影响属性与需求门，不直接条件化动作生成。VLA 骨干让语言直接输出技能 token 分布与基元参数先验，实现「说的即做的候选」。
3. **遗留「组件阈值堆叠、缺乏正向先验流」**：六门各自否决，信息只向后流。分层动作空间建立「语义 → 参数 → 轨迹」的正向先验链，每层收窄下一层的搜索域，门控从「末端否决」部分变为「逐层放行」。
4. **新缺口——VLA 幻觉防御**：大模型会「想象」不存在的支撑面或错误属性。本轮引入接地校验 GroundOK（空间声明与深度/本体对齐）、多采样自一致性 SelfConsOK、物理-语义冲突检测 f83 三道防线，并诚实声明：多采样对「稳定幻觉」无效，只能靠物理校验通道兜底。
5. **新故障 f81-f85，$\|\mathcal{F}\|=85$**：f81 VLA 接地失败；f82 技能守卫违规；f83 VLA 属性-物理冲突；f84 降级下技能不可用；f85 VLA 超时回退。全部不削停机权；f85 在架构上保证 VLA 永不阻塞 1Hz 后场与 20ms 热路径。

**本轮核心判断**：
1. **分层动作空间**：$\Sigma = \Sigma_{skill} \times \Sigma_{prim} \times \Sigma_{joint}$，技能 token 白名单（K≈12）每个携带 Pre(s)/Post(s)/Param(s)/Level(s)；语言条件化技能选择，技能条件化基元参数域，基元参数条件化流匹配——漏斗式逐层收窄，每层可验证。
2. **VLA 统一骨干**：$\mathfrak{B}_{vla}(rgb, depth, desc, \mathcal{K}_{sub}, ctx) \to (\pi_{skill}, attr_{vla}, \hat{x}_{place}, \Sigma_{place}, sc_{vla}, S_{gnd})$，与 $\mathcal{E}_{ov}^{kg}$/CAD/力觉**并联**而非替换，冲突即 f83 保守仲裁。
3. **技能守卫与动作块链**：SkillGuard(s, θ_p) ⟺ s ∈ WL ∧ Pre(s) ∧ θ_p ∈ Param(s) ∧ Level(s) ≤ L_cur；动作块 A = (s₁,…,s_k) 要求 Post(sᵢ) ⇒ Pre(s_{i+1}) 链闭合。
4. **G_vla 三门并入总门控**：$G_{total}^{hvlpa} = G_{joint}^{vis} \land G_{cal} \land G_{ov} \land G_{ftc} \land G_{fwk} \land G_{vla}$，七门全过才可执行放置。
5. **联合可靠性**：$R^{HVLPA} = R^{FWK\text{-}HE\text{-}OV\text{-}FTC} \cdot (1-VLAGroundFail_{norm}) \cdot (1-SkillGuardFail_{norm}) \cdot (1-VLALatencyFail_{norm})$。

**形式化框架（编号 582-592，延续 558-581）**：

582. **分层动作空间（HAS）**：
```
Σ = Σ_skill × Σ_prim × Σ_joint
Σ_skill = {s₁,…,s_K}：技能 token 白名单 WL（|WL| = K ≈ 12）
每个 s ∈ WL 附带：
  Pre(s)：前置门谓词合取（既有六门条件的子集 + 技能专属谓词）
  Post(s)：后置谓词（如 ObjectPlaced(p) ∧ HumanPathClear）
  Param(s) ⊆ Σ_prim：允许基元参数域（闭集）
  Level(s) ∈ {L0,L1,L2}：可用降级等级
Σ_prim：θ_p = (x_place, h_rel, v_sep ∈ ReleaseGears, ε_align, grasp_profile)
  —— v_sep 只能取既有释放档位集合，学习组件不得新建档位
Σ_joint：ξ ~ FlowMatch(· | θ_p)：条件化流匹配（定义 576 的条件化实例）
  D_cond(θ_p) ⊆ D_full：条件化采样流形
合法动作 a = (s, θ_p, ξ) ⟺ s ∈ WL ∧ Pre(s) ∧ θ_p ∈ Param(s) ∧ ξ ∈ D_cond(θ_p)
```

583. **VLA 统一语义-几何骨干**：
```
𝔅_{vla}(rgb, depth, desc, K_sub, ctx, q_cur) →
  (π_skill ∈ Δ^K, attr_{vla} = (m, μ, shape, fragility, conf_{vla}),
   x̂_place, Σ_place, sc_{vla}, S_{gnd})
π_skill：技能 token 分布（top-p 采样 N_vla 次用于自一致性）
sc_{vla} ∈ [0,1]：N_vla 次采样的属性/位姿自一致性（分散度倒数）
S_{gnd}：空间声明集合 {x̂_place, 支撑平面 π_sup, 自由空间声明}
并联通道：attr_{vla} 与 E_{ov}^{kg}/CAD/力觉校验对比，|Δattr| > δ_attr ⇒ f83
```

584. **技能守卫与动作块链验证**：
```
SkillGuard(s, θ_p, w) ⟺ s ∈ WL ∧ Pre(s)(w) ∧ θ_p ∈ Param(s) ∧ Level(s) ≤ L_cur
动作块 A = (s₁,…,s_k)：ChainValid(A) ⟺ ∀i: Post(sᵢ) ⇒ Pre(s_{i+1}) ∧ Post(s_k) ⊨ Placed(p) ∨ Abstain
s* = argmax π_skill；若 SkillGuard(s*) 失败 ⇒ 取次优 token 或 abstain（触发 f82 审计）
```

585. **接地一致性与自一致性**：
```
GroundOK ⟺ ∀x ∈ S_{gnd}: ∃ 观测 o ∈ {depth, proprio}: d(x, x_o^{base}) ≤ ε_gnd
SelfConsOK ⟺ sc_{vla} ≥ τ_sc ∧ conf_{vla} ≥ τ_ov（沿用 G_ov 门 (i)）
GroundFail 检测：S_{gnd} 中任一声明无感知支持 ⇒ f81
```

586. **VLA 门控 G_vla 三门**：
```
(i)   接地与自一致：GroundOK ∧ SelfConsOK
(ii)  技能守卫：SkillGuard(s*, θ_p*)
(iii) 动作块链闭合：ChainValid(A) ∧ C_fm ≥ τ_fm ∧ C_world ≥ τ_world（对接定义 576/577）
```

587. **HVLPA 主循环增强**：
热路径(20ms)：完全不变（VLA 永不进入热路径，f85 超时只降级后场）。1Hz 放置后场新增：VLA 前向（预算 T_vla_budget ≤ 150ms，超时即 f85 回退到 FWK 六门管道）、技能 token 采样与守卫、条件化流匹配、G_vla 三门并入七门联合门控。云端新增：VLA LoRA 微调、技能库蒸馏、前置条件库维护。

588. **新故障 f81-f85（$\|\mathcal{F}\|=85$）**：
```
f81 vla_grounding_fail（S_gnd 声明无感知支持）→ 丢弃 VLA 空间声明，退纯感知位姿 + 保守属性；不削停机权
f82 skill_guard_violation（白名单外/前置不满足 token 被提议）→ 拒绝，取次优或 abstain；不削停机权
f83 vla_attr_conflict（|Δattr| > δ_attr）→ 以物理观测为准，属性取保守包络（fragility 取 max）；不削停机权
f84 skill_unavailable_at_level（Level(s) > L_cur）→ 技能降级替换（place_std→place_gentle）或 abstain；不削停机权
f85 vla_latency_overrun（前向 > T_vla_budget）→ 本周期回退 FWK 六门管道，审计；不削停机权
```

589. **HVLPA 联合可靠性**：
```
R^{HVLPA} = R^{FWK-HE-OV-FTC} · (1−VLAGroundFail_{norm}) · (1−SkillGuardFail_{norm}) · (1−VLALatencyFail_{norm})
```

590-591. **正确性（引理 129-131，定理 50）**：
**引理 129（白名单选择性安全/单调安全）**：G_vla(ii) 通过 ⇒ 选中技能满足 Pre(s*) 为既有门（G_joint^vis ∧ G_cal ∧ G_ov ∧ G_ftc ∧ G_fwk）对应条件的子集合取，θ_p* ∈ Param(s*) ⊆ 既有参数安全域，故 VLA 语义选择是安全集合内的选择算子 Sel: A_safe → A_safe，不扩大可行动作集合，不引入新风险类别；VLA 无执行权限，停机权保持。∎
**引理 130（接地与冲突兜底）**：G_vla(i) 通过 ⇒ 以概率 ≥ 1−α_vla，VLA 空间声明与真实几何偏差 ≤ ε_gnd + ε_cal（后者由 G_cal 齐框门吸收）；属性幻觉三道兜底：(a) sc_vla 检测采样方差型幻觉，(b) G_ov 物理门（冲击能量、摩擦下界）兜底系统性幻觉的物理后果，(c) f83 冲突检测以物理观测为准。残余风险：多采样对「稳定幻觉」无效（诚实声明，见 592）。∎
**引理 131（条件化收敛域收缩）**：D_cond(θ_p) ⊆ D_full 且 PF-ODE 积分域限制保持边界 Lipschitz ⇒ 条件化流匹配的流能量上界不增、f76 触发率不升、收敛速度不慢于全空间版本。∎
**定理 50（分层 VLA 全周期组合保证）**：若 G_joint^vis ∧ G_cal ∧ G_ov ∧ G_ftc ∧ G_fwk ∧ G_vla 七门全过、动作块链闭合、放置于非空 W_p^mobile、T_post 通过，则在 D_pert 下以概率 ≥ 1−α：(i)-(vi) 定理 49 全部结论成立；且 (vii) 语义选择层不削弱停机权（引理 129），(viii) 动作块链闭合保证执行序列无跳步、每步后置可验证。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

592. **已知风险（诚实声明）**：
1. **稳定幻觉**：VLA 对同一欺骗性输入可能多采样输出同一错误（自一致性失效），只能靠物理校验通道（力觉、深度）事后兜底，而力觉校验在抓取后才有信号，放置前属性仍是推断；
2. 技能白名单与前置条件在长尾场景下覆盖不足，语言→技能映射失败导致频繁 abstain 或 f82，任务吞吐下降；
3. VLA 属性先验与 KG/CAD/力觉冲突的仲裁策略（δ_attr 与保守包络）需站点标定，跨机型/跨语言泛化未知；
4. 边缘算力下 VLA 前向可能挤占 1Hz 后场预算，频繁 f85 使 VLA 增强形同虚设（能力-算力权衡）；
5. 分层条件化在收缩流形的同时收缩探索空间，非常规放置（斜面、悬边）成功率可能低于扁平流匹配基线。

**本轮最大风险（一句话）**：VLA 骨干在对抗性语言/视觉输入下产生「多采样自洽但系统性错误」的幻觉（自一致性防御对此无效），叠加技能前置条件链在长尾场景覆盖不足，使系统在语义看似合理、接地校验被部分绕过的情况下放行错误放置——属性误判或目标位姿偏移导致物体倾倒、基座翻倒或碰撞人体，而频繁 f85 超时回退又可能让 VLA 增强形同虚设。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0.310 HVLPA 符号定义增量（定义 582-592）

继承 FWK-HE-OV-FTC-PA 全部符号（$\mathcal{F}_{fm}, \omega_{fm}, \phi_{wm}, P_{tip/stance/coll}, \mathcal{K}, \kappa_{kg}, \mathcal{E}_{ov}^{kg}, \mathcal{C}_{fm}, \mathcal{C}_{world}, f_{76}\text{-}f_{80}, R^{FWK}$）以及 IS²/HE-OV-FTC 全部积累，新增：

| 符号 | 解释 |
|---|---|
| $\Sigma = \Sigma_{skill} \times \Sigma_{prim} \times \Sigma_{joint}$ | 三层分层动作空间：技能 token / 基元参数 / 关节轨迹 |
| $WL = \{s_1,\dots,s_K\}$ | 技能 token 白名单，$K \approx 12$；每个 $s$ 携带 $Pre(s), Post(s), Param(s), Level(s)$ |
| $\theta_p = (x_{place}, h_{rel}, v_{sep}, \varepsilon_{align}, grasp)$ | 基元参数；$v_{sep} \in ReleaseGears$ 只能取既有释放档位 |
| $D_{cond}(\theta_p) \subseteq D_{full}$ | 条件化流匹配采样流形（定义 576 的条件化实例） |
| $\mathfrak{B}_{vla}$ | VLA 统一语义-几何骨干：语言条件化的技能/属性/位姿联合推断 |
| $\pi_{skill} \in \Delta^K$ | 技能 token 分布（VLA 输出，仅 advisory） |
| $attr_{vla}, conf_{vla}$ | VLA 属性推断 $(m, \mu, shape, fragility)$ 与置信度 |
| $sc_{vla} \in [0,1]$ | N_vla 次多采样自一致性（属性/位姿分散度倒数） |
| $S_{gnd}$ | VLA 空间声明集合 $\{\hat{x}_{place}, \pi_{sup}, free\}$，需接地校验 |
| $GroundOK, SelfConsOK$ | 接地一致性 / 自一致性判定 |
| $SkillGuard(s, \theta_p)$ | 技能守卫：$s \in WL \land Pre(s) \land \theta_p \in Param(s) \land Level(s) \le L_{cur}$ |
| $ChainValid(A)$ | 动作块前置/后置链闭合验证 |
| $G_{vla}$ 三门 | VLA 门控（接地自一致 / 技能守卫 / 链闭合 + C_fm/C_world） |
| $\varepsilon_{gnd}, \tau_{sc}, \delta_{attr}, T_{vla\_budget}$ | 新增阈值：接地误差 / 自一致性 / 属性冲突 / VLA 延迟预算 |
| $f_{81}\text{-}f_{85}$ | 五项新故障，$\|\mathcal{F}\| = 85$ |
| $R^{HVLPA}$ | 本轮联合可靠性 |

## 0.311 分层动作空间 HAS（定义 582）

```python
from dataclasses import dataclass
from enum import Enum
from typing import Callable, frozenset

class SkillToken(Enum):
    APPROACH = "approach"; ALIGN = "align"
    LOWER_TO_PREPLACE = "lower_to_preplace"
    PLACE_GENTLE = "place_gentle"; PLACE_STD = "place_std"
    SETTLE = "settle"
    RELEASE_GENTLE = "release_gentle"; RELEASE_STD = "release_std"
    RETREAT = "retreat"; STAND_GUARD = "stand_guard"
    REPOSITION_STANCE = "reposition_stance"; ABSTAIN = "abstain"

@dataclass(frozen=True)
class SkillSpec:
    '''定义 582：技能白名单条目。Pre 为既有六门条件的子集合取；
    Param 为允许基元参数域（闭集）；Level 为可用降级等级。'''
    token: SkillToken
    pre: frozenset[Callable]      # Pre(s)：谓词合取，元素取自 GATES_REGISTRY
    post: Callable                # Post(s)：后置谓词
    param: 'ParamDomain'          # Param(s)：允许参数域（含 v_sep 档位子集）
    level: int                    # Level(s) ∈ {0,1,2}；L3 时全部技能不可用 → abstain

@dataclass(frozen=True)
class PrimParams:
    '''θ_p ∈ Σ_prim：v_sep 只能取既有释放档位，学习组件不得新建档位。'''
    x_place: SE3
    h_rel: float
    v_sep_gear: int               # ∈ ReleaseGears（STP-UNA 硬保证的档位集合）
    eps_align: float
    grasp_profile: str

def in_param_domain(theta: PrimParams, spec: SkillSpec,
                    release_gears: frozenset) -> bool:
    '''θ_p ∈ Param(s)：档位合法性由 STP-UNA 硬集合裁决，学习组件仅建议。'''
    return (spec.param.contains(theta)
            and theta.v_sep_gear in release_gears)

def conditional_flow_sample(q_cur, theta_p: PrimParams, N_samples: int):
    '''ξ ~ FlowMatch(· | θ_p)：定义 576 流匹配的条件化实例。
    采样流形 D_cond(θ_p) ⊆ D_full，由 Param(s) 边界裁剪。'''
    traj_c = flow_network_with_condition(q_cur, cond=theta_p)
    clipped = clip_to_domain(traj_c, domain=spec_param_boundary(theta_p))
    C_fm = flow_confidence(clipped)          # 沿用定义 576 的 C_fm
    return clipped, C_fm

def legal_action(s: SkillToken, theta: PrimParams, xi, world) -> bool:
    '''合法动作三元组 a = (s, θ_p, ξ) 的形式化判定（定义 582）。'''
    spec = WL[s]
    return (spec.pre_all(world)                 # Pre(s)
            and in_param_domain(theta, spec, RELEASE_GEARS)
            and xi in spec.param.flow_domain(theta))   # ξ ∈ D_cond(θ_p)
```

## 0.312 VLA 统一语义-几何骨干（定义 583）

```python
@dataclass(frozen=True)
class VLAOutput:
    pi_skill: np.ndarray        # Δ^K 技能分布
    attr: 'OVObjectAttr'        # (m, μ, shape, fragility, conf_vla)
    x_place_hat: SE3            # x̂_place
    Sigma_place: np.ndarray     # Σ_place
    sc_vla: float               # 多采样自一致性
    S_gnd: list                 # 空间声明 {x̂_place, π_sup, free}

class VLABackbone:
    '''𝔅_{vla}(rgb, depth, desc, K_sub, ctx, q_cur) → VLAOutput。
    视觉编码器 + 语言编码器 → 统一 token 空间；
    KG 检索子图作为 cross-attention 软提示（对接定义 578 的 K.retrieve）；
    技能头 / 属性头 / 位姿头三输出头。
    与 E_{ov}^{kg}/CAD/力觉【并联】而非替换：冲突 > δ_attr ⇒ f83。'''

    def __init__(self, vis_enc, lang_enc, heads, kg, n_samples=4,
                 t_budget=T_VLA_BUDGET):
        self.vis, self.lang, self.heads = vis_enc, lang_enc, heads
        self.kg, self.N, self.t_budget = kg, n_samples, t_budget

    def infer(self, rgb, depth, desc, ctx, q_cur, deadline) -> VLAOutput | None:
        t0 = now()
        z_lang = self.lang.encode(desc)
        z_vis = self.vis.encode(rgb, depth)
        ents, trips, kappa = self.kg.retrieve(z_lang, top_k=5)   # 21 轮通道复用
        outs = []
        for _ in range(self.N):                                  # N_vla 次采样
            if now() - t0 > self.t_budget or now() > deadline:
                return None                                      # → f85 超时回退
            outs.append(self.heads(z_vis, z_lang, kg_prompt=trips,
                                   temperature=T_VLA))
        pi = mean_softmax([o.pi for o in outs])
        attr = median_attr([o.attr for o in outs])               # 鲁棒聚合
        x_hat, Sigma = pose_consensus([o.x_place for o in outs])
        sc = 1.0 - normalized_dispersion(outs)                   # 自一致性
        return VLAOutput(pi, attr, x_hat, Sigma, sc,
                         S_gnd=[x_hat, outs[0].support_plane, outs[0].free_space])

def vla_attr_arbitration(attr_vla, attr_kg, force_reading, delta=DELTA_ATTR):
    '''并联仲裁（f83）：可观测属性以物理观测为准；
    不可观测属性（易碎度）取保守包络 max。'''
    m = force_reading.mass if force_reading.valid else attr_kg.mass
    mu = attr_kg.friction                                        # 保守侧
    frag = max(attr_vla.fragility, attr_kg.fragility)            # 保守包络
    conflict = (abs(attr_vla.mass - attr_kg.mass) > delta
                or abs(attr_vla.friction - attr_kg.friction) > delta)
    return attr_vla.replace(mass=m, friction=mu, fragility=frag), conflict
```

## 0.313 技能白名单守卫与动作块链验证（定义 584）

```python
GATES_REGISTRY = {
    "g_joint_vis": g_joint, "g_cal": g_cal, "g_ov": g_ov,
    "g_ftc": g_ftc, "g_fwk": g_fwk, "support_clear": support_surface_clear,
    "fragile_low_speed": lambda w: w.attr.fragility >= TAU_FRAG,
}

def skill_guard(s: SkillToken, theta: PrimParams, world, L_cur: int) -> bool:
    '''定义 584：SkillGuard(s, θ_p, w) ⟺ s ∈ WL ∧ Pre(s) ∧ θ_p ∈ Param(s)
    ∧ Level(s) ≤ L_cur。Pre(s) 全部取自 GATES_REGISTRY 白名单。'''
    spec = WL[s]
    return (all(pre(world) for pre in spec.pre)
            and in_param_domain(theta, spec, RELEASE_GEARS)
            and spec.level <= L_cur)

def chain_valid(block: list[SkillToken], world_seq) -> bool:
    '''ChainValid(A)：Post(sᵢ) ⇒ Pre(s_{i+1}) 逐步验证；
    末步后置必须蕴含 Placed(p) ∨ Abstain。'''
    for i in range(len(block) - 1):
        if not implies(WL[block[i]].post(world_seq[i]),
                       all(pre(world_seq[i + 1]) for pre in WL[block[i+1]].pre)):
            return False
    return implies(WL[block[-1]].post(world_seq[-1]),
                   lambda w: w.placed or w.abstained)

def select_skill(pi_skill: np.ndarray, theta: PrimParams, world, L_cur: int):
    '''s* = argmax π_skill；守卫失败则取次优或 abstain（f82 审计）。'''
    order = np.argsort(-pi_skill)
    for idx in order:
        s = SkillToken(int(idx))
        if s in WL and skill_guard(s, theta, world, L_cur):
            return s, None
    return SkillToken.ABSTAIN, "f82"
```

## 0.314 接地一致性与 G_vla 三门（定义 585-586）

```python
def ground_ok(S_gnd: list, depth_obs, proprio_obs, eps_gnd=EPS_GND) -> bool:
    '''定义 585：GroundOK ⟺ ∀x ∈ S_gnd, ∃ 观测 o: d(x, x_o^{base}) ≤ ε_gnd。
    空间声明必须与深度/本体感知对齐；齐框误差由 G_cal 吸收（引理 130）。'''
    for x in S_gnd:
        supported = (min_geodesic(x, depth_obs.pointcloud_base()) <= eps_gnd
                     or min_geodesic(x, proprio_obs.known_poses_base()) <= eps_gnd)
        if not supported:
            return False
    return True

def self_cons_ok(out: VLAOutput, tau_sc=TAU_SC) -> bool:
    '''SelfConsOK ⟺ sc_vla ≥ τ_sc ∧ conf_vla ≥ τ_ov（沿用 G_ov 门 (i)）。
    诚实声明：对「多采样自洽但系统性错误」的稳定幻觉无效。'''
    return out.sc_vla >= tau_sc and out.attr.conf_ov >= out.attr.tau_ov

def g_vla(out: VLAOutput | None, s: SkillToken, theta: PrimParams,
          block: list, world, L_cur: int, C_fm: float, C_world: float) -> bool:
    '''定义 586：G_vla 三门。
    (i)   接地与自一致：GroundOK ∧ SelfConsOK
    (ii)  技能守卫：SkillGuard(s*, θ_p*)
    (iii) 动作块链闭合：ChainValid(A) ∧ C_fm ≥ τ_fm ∧ C_world ≥ τ_world'''
    if out is None:
        return False                       # f85：VLA 缺席，走回退管道
    d1 = ground_ok(out.S_gnd, world.depth, world.proprio) and self_cons_ok(out)
    d2 = skill_guard(s, theta, world, L_cur)
    d3 = (chain_valid(block, world.seq)
          and C_fm >= TAU_FM and C_world >= TAU_WORLD)
    return d1 and d2 and d3

def g_total_hvlpa(world, plan, vla_out, s, theta, block, L_cur) -> bool:
    '''七门联合：G_total^{hvlpa} = 六门 ∧ G_vla。全过才可执行放置。'''
    return (g_total_fwk(**plan.fwk_args)          # 定义 579 五门
            and g_vla(vla_out, s, theta, block, world, L_cur,
                      plan.C_fm, plan.C_world))
```

## 0.315 HVLPA 主循环增强（定义 587）

```python
class HVPLPAOrchestrator(FWKHEOVFTCOrcestrator):
    '''定义 587：在 FWK-HE-OV-FTC-PA 主循环上叠加 VLA 骨干、分层动作空间、
    技能守卫。热路径(20ms)：完全不变，VLA 永不进入；1Hz 后场新增 VLA 前向
    （预算 T_vla_budget ≤ 150ms，超时 f85 回退 FWK 六门管道）；云端新增
    VLA LoRA 微调、技能库蒸馏、前置条件库维护。'''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.vla = VLABackbone(vis_enc=..., lang_enc=..., heads=...,
                               kg=self.K, n_samples=4, t_budget=T_VLA_BUDGET)

    def clock_c_place_1hz_hvlpa(self):
        '''1Hz 放置后场：VLA 前向 → 分层规划 → 七门联合门控。'''
        needs = parse_needs(self.last_parse, self.scene_ctx,
                            self.profile.confirmed())
        # 0. VLA 统一前向（含 N_vla 多采样自一致；超时 → None → f85 回退）
        vla_out = self.vla.infer(self.rgb, self.depth, needs.description,
                                 self.scene_ctx, self.q_cur,
                                 deadline=self.cycle_deadline)
        if vla_out is None:
            self.audit("f85", "vla_timeout")
            return self.fwk_fallback_pipeline(needs)   # 21 轮管道全功能回退

        # 1-4. 沿用 FWK 管道：手眼标定 / 齐框 / KG 增强属性（并联仲裁）/ 容错
        cal_new = self.hand_eye_update(self.rgb, self.depth, self.q_cur)
        self.hand_eye = cal_new
        x_vis_base = project_vis_to_base(self.seg_obs.last_vis_pose,
                                         self.hand_eye.T_cam_eef)
        x_proprio_base = self.q_cur.x_base
        attr_kg, kappa = self.ov_encoder_kg.infer(needs.description,
                                                  self.seg_obs.last_feat,
                                                  self.obj.name)
        force = self.force_sensor.latest()
        attr, attr_conflict = vla_attr_arbitration(vla_out.attr, attr_kg, force)
        if attr_conflict:
            self.audit("f83", "vla_attr_conflict")     # 以物理观测为准，不削停机权
        fd = self.ftc.detect(self.sense())
        L_cur = self.ftc.reconfigure(fd, self.q_cur, self.p_explicit, self.occ)

        # 5. 分层规划：技能 token 选择 → 基元参数（档位受 STP-UNA 白名单）→
        #    条件化流匹配
        s_star, guard_ev = select_skill(vla_out.pi_skill, theta_hint, self.world, L_cur)
        if guard_ev == "f82":
            self.audit("f82", "skill_guard_violation")  # 已回退次优/abstain
        block = SKILL_RECIPES[(needs.template, s_star)]  # 技能序列（菜谱层）
        theta_p = skill_to_prim(s_star, vla_out, attr, self.p_explicit)
        if s_star == SkillToken.ABSTAIN:
            return self.decline_with_reason("skill_abstain")

        # 6. 条件化流匹配 + 世界模型虚拟仿真（对接定义 576/577）
        trajs, C_fm_list = conditional_flow_sample(
            self.q_cur, theta_p, N_samples=N_FM_SAMPLES)
        best = int(np.argmax(C_fm_list))
        world_pred = self.world_model.predict(
            s=(self.q_cur, x_proprio_base, attr),
            a=(theta_p.x_place, theta_p.v_sep_gear, self.obj.orientation))
        C_world = 1 - (world_pred['P_tip'] + world_pred['P_stance']
                       + world_pred['P_coll'])

        # 7. 需求双门（不变）
        gate = needs_gate(self.last_nl, self.candidates, needs, self.risk)
        if gate["mode"] == "forced_choice":
            self.dialog.ask_forced_choice(gate["options"]); return
        elif gate["mode"] == "clarify":
            self.dialog.ask_clarify(gate["question"]); return

        # 8. 七门联合门控
        plan = assemble_plan(s_star, theta_p, trajs[best], C_fm_list[best])
        if not g_total_hvlpa(self.world, plan, vla_out, s_star, theta_p,
                             block, L_cur):
            self.abort_or_conservative_stand(); return
        if not self.sim2real.deploy_gate(self.perf_sim, self.perf_real,
                                         plan.q_stand, plan.pose, self.obj,
                                         plan.release, self.feet, self.terrain):
            self.abort_or_conservative_stand(); return
        if self.ftc.level == FaultLevel.L3:
            self.decline_with_reason("ftc_l3_abstain"); return

        # 9. 逐技能执行：每步前重验 SkillGuard（含 f84 技能降级替换）
        for step in block:
            if not skill_guard(step, theta_p, self.world_now(), L_cur):
                step, ev = demote_skill(step, L_cur)    # place_std → place_gentle
                if ev == "f84":
                    self.audit("f84", "skill_unavailable_at_level")
            self.execute_primitive(step, theta_p)       # 仍走 20ms 热路径档位
        self.postplace_monitor.scan()
        self.sync_monitor.tick()

    def cloud_offline(self):
        super().cloud_offline()
        vla_lora_finetune(self.vla, consent_checked=True)      # VLA LoRA 微调
        skill_library_distill(self.WL, consent_checked=True)    # 技能库蒸馏
        precondition_lib_maintain(self.GATES_REGISTRY, consent_checked=True)
        shadow_eval_hvlpa(self)
```

## 0.316 新故障 f81-f85（定义 588，$\|\mathcal{F}\|=85$）

```python
FAULTS_EXT_HVLPA = FAULTS_EXT_FWK_HE_OV_FTC | {
    "f81": "vla_grounding_fail VLA 空间/属性声明接地失败",
    "f82": "skill_guard_violation 白名单外/前置不满足技能被提议",
    "f83": "vla_attr_conflict VLA 属性与物理观测冲突超限",
    "f84": "skill_unavailable_at_level 降级等级下所需技能不可用",
    "f85": "vla_latency_overrun VLA 前向超时（回退 FWK 管道）",
}

def on_fault_hvlpa(orch, fault_cls, ev, t_now):
    if fault_cls == "f81":
        # 丢弃 VLA 空间声明，退纯感知位姿 + 保守属性；不削停机权
        orch.vla_out = orch.vla_out.replace(S_gnd=[], sc_vla=0.0)
        orch.use_conservative_attr()
        orch.audit("f81", ev)
    elif fault_cls == "f82":
        orch.last_skill_proposal_rejected = True    # 守卫已回退次优/abstain
        orch.audit("f82", ev)
    elif fault_cls == "f83":
        orch.attr = conservative_envelope(orch.attr)   # fragility 取 max
        orch.audit("f83", ev)
    elif fault_cls == "f84":
        demoted = demote_skill(orch.current_skill, orch.ftc.level)
        if demoted is None:
            orch.decline_with_reason("f84_no_skill")
        orch.audit("f84", ev)
    elif fault_cls == "f85":
        orch.vla_degraded_this_cycle = True        # 本周期回退 FWK 六门管道
        orch.fwk_fallback_pipeline(orch.needs)
        orch.audit("f85", ev)                      # 架构保证：永不阻塞热路径
    return "handled"
```

## 0.317 指标、联合可靠性与硬门扩展（定义 589）

```python
vla_metrics = ["VLASelfConsMean", "VLASelfConsStd", "VLALatencyP50/P99",
               "GroundingPassRate", "SkillGuardRejectRate", "AttrConflictRate",
               "SkillAbstainRate", "F84DemoteRate", "F85FallbackRate"]
placement_metrics_hvlpa = placement_metrics_ext + \
    ["VLASkillHitRate", "ChainValidRate", "CondFlowSuccessRate"]
locomotion_metrics_hvlpa = locomotion_metrics_ext + ["VLADegradeRate"]
sim2real_metrics_hvlpa = sim2real_metrics_ext + \
    ["VLAGroundGap", "VLALatencyGap", "SkillCoverageGap"]

R_FWK_HE_OV_FTC = (R_IS2_CGSE_PA
                   * (1 - CalFail_norm) * (1 - OVAttrFail_norm)
                   * (1 - FTCReconfigFail_norm)
                   * (1 - FMFail_norm) * (1 - WMFail_norm) * (1 - KGFail_norm))
R_HVLPA = (R_FWK_HE_OV_FTC
           * (1 - VLAGroundFail_norm)
           * (1 - SkillGuardFail_norm)
           * (1 - VLALatencyFail_norm))

hard_gates_hvlpa = hard_gates_ext + [
    "VLA 空间声明未过接地校验仍继续执行（触发 f81 声明丢弃 + 保守属性）",
    "白名单外技能 token 仍被执行（触发 f82 拒绝 + 次优回退）",
    "VLA 属性与物理观测冲突 > δ_attr 仍放行原属性（触发 f83 保守包络）",
    "降级等级下不可用技能仍被调度（触发 f84 技能降级替换/弃权）",
    "VLA 前向超时仍阻塞 1Hz 后场或 20ms 热路径（f85 架构硬保证：永不阻塞）",
]
```

## 0.318 正确性论证（引理 129-131，定理 50）

**引理 129（白名单选择性安全/单调安全）**：G_vla 门 (ii) 通过 ⇒ Pre(s*) 中每个谓词取自 GATES_REGISTRY，且其与既有六门的交集为对应门条件的合取子集；Param(s*) ⊆ 既有释放档位与参数安全域（in_param_domain 由 STP-UNA 档位集合裁决）。故选择算子 Sel: A_safe → A_safe 满足 |Sel(a)| ≤ |A_safe|（在安全集合内选择，不创造新动作），VLA 无执行权限 ⇒ 不引入新风险类别、不削停机权。∎

**引理 130（接地与冲突兜底）**：G_vla 门 (i) 通过 ⇒ 每个 x ∈ S_gnd 存在感知支持（深度点云或本体位姿，距离 ≤ ε_gnd），叠加 G_cal 齐框门后系统声明误差 ≤ ε_gnd + ε_cal，以概率 ≥ 1−α_vla；属性幻觉三道兜底：(a) sc_vla ≥ τ_sc 检测采样方差型幻觉（N_vla 次独立采样在温度 τ_vla 下的分散度）；(b) G_ov 物理门（½mv² ≤ E_safe、μ ≥ μ_min）约束任何被放行属性的物理后果上界；(c) f83 并联仲裁以力觉/CAD/KG 观测为准、易碎度取保守包络 max。∎

**引理 131（条件化收敛域收缩）**：D_cond(θ_p) = D_full ∩ Clip(Param(s))，PF-ODE 在子流形上积分；Param(s) 为闭集且边界 Lipschitz ⇒ 流能量上界 E[‖v_θ‖²] 在子流形上单调不增，故条件化流匹配的 C_fm 分布一阶随机占优于全空间版本，f76 触发率不升。∎

**定理 50（分层 VLA 全周期组合保证）**：若 G_joint^vis ∧ G_cal ∧ G_ov ∧ G_ftc ∧ G_fwk ∧ G_vla 七门全过、ChainValid(A) 闭合、放置于非空 W_p^mobile、T_post 通过，则在 D_pert 扰动下以概率 ≥ 1−α：(i)-(vi) 定理 49 全部结论成立（倾倒 ≤ δ_tip、翻倒 ≤ δ_stance、齐框误差 ≤ ε_place^cal、属性不破坏稳定界、容错下可执行或安全弃权、人体路径不闯入）；且 (vii) 语义选择层不削弱停机权（引理 129），(viii) 动作块链闭合保证执行序列无跳步、每步后置可验证。事故率上界为各独立闭环有界故障率之和；安全内核停机权保持。∎

## 0.319 复杂度分析

| 组件 | 复杂度 | 说明 |
|---|---|---|
| 技能选择 | O(K) + O(\|Pre(s)\|) | K≈12，softmax argmax 与前置合取逐项验证 |
| VLA 前向 × N_vla | O(N_vla · C_vla) | N_vla=4；预算 T_vla_budget ≤ 150ms（1Hz 后场内），超时 f85 |
| 条件化流匹配 | O(T_h · d) | 与定义 576 同阶；条件化只缩小积分域，不增渐近复杂度 |
| 链验证 | O(L_seq · c_pre) | L_seq ≤ 6，每步 O(1) 谓词合取 |
| 热路径 20ms | 零增量 | VLA/技能层全在后场；20ms 通道仅执行预批准档位 |
| 云端 | VLA LoRA + 蒸馏 | 单次 LoRA 秩 r=16，技能库蒸馏离线 |

## 0.320 实验设计（E225-E230）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E225 分层 vs 扁平动作空间 | HAS 条件化流匹配 vs 扁平全空间流匹配 × 基座速度 × 地形 × 1000 放置 | f76 触发率, C_fm 分布, FlowTrajFeasibleRate, PlaceSuccess_with_Tpost | f76 触发率 ↓ ≥ 40%；成功率不降（Δ ≥ −δ）；规划延迟 ≤ 1.2× 基线 |
| E226 VLA 属性推断 | 未见物体 × 对抗描述 × 有无 KG 子图 × 1000 场景，对照 E_ov^kg | OVAttrConf, 属性误差, AttrConflictRate, PlaceSuccess | 未见物体 PlaceSuccess ≥ E224 基线 + δ；冲突仲裁后无安全事故 |
| E227 VLA 幻觉红队 | 描述-视觉不匹配、欺骗性指令、对抗纹理 × 5000 episodes | GroundingPassRate, f81 拦截率, 事故数 | 接地拦截率 ≥ 95%；f81 触发后安全事故 = 0；稳定幻觉案例全部由物理通道兜底 |
| E228 技能降级与守卫 | 单肢/双肢故障 × 技能可用性 × 守卫违规注入 × 1000 场景 | SkillGuardRejectRate, F84DemoteRate, L2 下可用技能组合比例 | 守卫违规执行 = 0；L2 下 ≥ 80% 场景存在可用技能组合；弃权有因 |
| E229 延迟与退化 | 算力等级（边缘/工作站）× VLA 延迟分布 × 5000 周期 | VLALatencyP99, F85FallbackRate, 回退后性能 | P99 ≤ 150ms；f85 触发率 < 10%；回退性能 ≥ FWK 基线 − δ |
| E230 HVLPA 全竞技场 | ≈2.5M episodes：隐藏语境 × 隐藏时序 × 隐藏地形 × 未见物体 × 红队（VLA 幻觉注入 + 技能欺骗 + 标定/属性/肢体故障） | R^{HVLPA}、E225-E229 全部、画像审计 | 全部硬门违规 = 0；R 相对 FWK-HE-OV-FTC-PA 提升 ≥ 8% 相对；分层不退化；七门全过率 ≥ 65% |

## 0.321 本轮最大风险

**本轮最大风险（一句话）**：VLA 骨干在对抗性语言/视觉输入下产生「多采样自洽但系统性错误」的幻觉（自一致性防御对此无效，力觉兜底又晚于放置决策），叠加技能前置条件链在长尾场景覆盖不足，使系统在语义看似合理、接地校验被部分绕过的情况下放行错误放置——属性误判或目标位姿偏移导致物体倾倒、基座翻倒或碰撞人体，而频繁 f85 超时回退又可能让 VLA 增强形同虚设。
<!-- ARTIFACT:END -->
