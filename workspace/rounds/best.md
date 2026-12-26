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
## 1.0 PRGPS 符号定义增量（定义 1-12）

继承前轮积累（若无则从零）以及常用的 SE(3) 位姿表示、概率分布记号，新增：

| 符号 | 解释 |
|---|---|
| $q \in \text{SE}(3)$ | 机械臂端气腿位姿 |
| $o \in \text{SE}(3)$ | 物体位姿 |
| $x_t \in \text{SE}(3)$ | SLAM时刻 $t$ 的机器人位姿 |
| $\hat{o}, \Sigma$ | 物体位姿的均值与协方差（全息先验） |
| $\mathcal{I}_{1:t} = \{I_t, D_t\}_{t=1:T}$ | RGB-D观测序列 |
| $p(z|o, x)$ | 深度重投影概率 |
| $\phi(\alpha)$ | 位姿-动作能量函数（Pose-Action Bridge） |
| $\alpha = (T_{obj}, (p_{contact}, n_{contact}), F_{wrench})$ | 抓取动作参数 |
| $Q$ | 抓取质量函数 |
| $GUP$ | Grasp Uncertainty Propagation |
| $\sigma_Q^2$ | 抓取质量的置信度方差 |
| $\mathcal{A}_{candidate}$ | 抓取候选集 |
| $I_t$ | SLAM置信度 |

## 1.1 全息位姿先验（Pose-Refinement Module）

```python
def slam_pose_refinement(observations: list[RGBD], 
                         init_poses: dict,
                         max_iter: int = 100) -> tuple[np.ndarray, np.ndarray]:
    '''
    PRM: 从SLAM优化中提取物体的位姿后验。
    返回 (mean_pose, covariance) 形状为 (6,) 和 (6,6) 的矩阵。
    '''
    pose_graph = PoseGraph()
    
    for t, obs in enumerate(observations):
        z = obs.depth
        T_robot = init_poses['robot'][t]
        T_obj = init_poses['object'][t]
        
        energy = reprojection_energy(z, T_robot, T_obj)
        pose_graph.add_node(t, {'robot': T_robot, 'obj': T_obj, 'z': z})
        pose_graph.add_edge(t, energy)
    
    optimized = pose_graph.optimize(max_iter=max_iter)
    
    mean_pose = optimized[-1]['obj']
    info_matrix = -pose_graph.hessian()
    covariance = np.linalg.inv(info_matrix)
    
    return mean_pose, covariance
```

## 1.2 位姿-抓取映射（Pose-Action Bridge）

```python
def pose_action_bridge(alpha: GraspParams, T_obj: SE3) -> float:
    '''
    φ(α): 位姿-动作能量函数。
    衡量抓取动作在给定物体位姿下的“自然度”。
    '''
    p_contact, n_contact = alpha.contact_points, alpha.contact_normals
    surface_points = sample_surface(T_obj, n_samples=100)
    
    contact_error = np.min(np.linalg.norm(
        surface_points - p_contact[:, np.newaxis], axis=-1), axis=0
    )
    
    wrench_error = np.linalg.norm(alpha.wrench - nominal_wrench())
    
    return contact_error + 0.1 * wrench_error

def grad_pose_action_bridge(alpha: GraspParams, T_obj: SE3) -> np.ndarray:
    '''
    ∇_a φ : SLAM误差对抓取动作的敏感度。
    用于驱动抓取微调。
    '''
    eps = 1e-6
    grad = np.zeros_like(alpha.to_vector())
    
    base_val = pose_action_bridge(alpha, T_obj)
    for i in range(len(grad)):
        alpha_plus = alpha.from_vector(alpha.to_vector() + eps * np.eye(len(grad))[i])
        val_plus = pose_action_bridge(alpha_plus, T_obj)
        grad[i] = (val_plus - base_val) / eps
    
    return grad
```

## 1.3 抓取不确定性传递（GUP）

```python
def grasp_uncertainty_propagation(Q_func, grad_Q: np.ndarray, 
                                Sigma: np.ndarray) -> float:
    '''
    计算抓取质量的置信度方差。
    σ_Q² = ∇_ô Qᵀ Σ ∇_ô Q
    '''
    return grad_Q.T @ Sigma @ grad_Q

def uncertainty_constraint(alpha: GraspParams, 
                          T_obj: SE3, Sigma: np.ndarray,
                          eps_max: float = 0.01) -> bool:
    '''
    检查GUP约束：σ_Q² ≤ ε_max
    '''
    grad_Q = grad_pose_action_bridge(alpha, T_obj)
    sigma_sq = grasp_uncertainty_propagation(Q_func, grad_Q, Sigma)
    return sigma_sq <= eps_max
```

## 1.4 多模态约束优化

```python
def multimodal_quality(alpha: GraspParams, T_obj: SE3,
                       rgb: np.ndarray, force: np.ndarray,
                       Sigma: np.ndarray) -> float:
    '''
    Q = α_v·I_vis + α_f·I_force + α_s·I_slam
    '''
    I_vis = visual_grasp_quality(alpha, rgb)
    I_force = force_grasp_quality(alpha, force)
    I_slam = slam_constraint_quality(alpha, T_obj, Sigma)
    
    return 0.4 * I_vis + 0.3 * I_force + 0.3 * I_slam

def slam_constraint_quality(alpha: GraspParams, T_obj: SE3,
                          Sigma: np.ndarray) -> float:
    '''
    L_slam(α) = ‖φ(α) - φ̂‖²_{Σ⁻¹}
    返回约束能量（越小越好）。
    '''
    phi_alpha = pose_action_bridge(alpha, T_obj)
    phi_hat = pose_action_bridge(nominal_alpha(), T_obj)
    
    diff = phi_alpha - phi_hat
    precision = np.linalg.inv(Sigma + 1e-6 * np.eye(6))
    
    return diff.T @ precision @ diff
```

## 1.5 动态SLAM抓取协同

```python
def dynamic_slambase_grasping(I_seq: list[RGBD], 
                             T_curr: SE3,
                             tau_I: float = 0.8) -> GraspAction:
    '''
    动态调节抓取策略：
    - I_t ≥ τ_I 时：确定性抓取
    - I_t < τ_I 时：采样候选集
    '''
    T_obj, Sigma = slam_pose_refinement(I_seq, init_poses={...})
    
    I_t = 1.0 / np.trace(Sigma)
    
    if I_t >= tau_I:
        return deterministic_grasp(T_obj)
    else:
        return stochastic_grasp_with_candidates(T_obj, Sigma)

def stochastic_grasp_with_candidates(T_obj: SE3, 
                                     Sigma: np.ndarray,
                                     n_samples: int = 100) -> GraspAction:
    '''
    在高不确定性下采样候选集。
    '''
    candidates = []
    
    for _ in range(n_samples):
        T_obj_sample = sample_pose_from_gaussian(T_obj, Sigma)
        alpha_sample = sample_initial_grasp(T_obj_sample)
        
        if uncertainty_constraint(alpha_sample, T_obj_sample, Sigma):
            Q = multimodal_quality(alpha_sample, T_obj_sample, 
                                  rgb, force, Sigma)
            candidates.append((alpha_sample, Q))
    
    return max(candidates, key=lambda x: x[1])[0]
```

## 1.6 主算法流程

```python
def prgps_main(rgb_seq: list[np.ndarray],
               depth_seq: list[np.ndarray],
               q_start: SE3,
               object_category: str) -> GraspAction:
    '''
    PRGPS完整算法流程。
    '''
    observations = [RGBD(rgb, depth) for rgb, depth in zip(rgb_seq, depth_seq)]
    
    T_obj, Sigma = slam_pose_refinement(observations, 
                                         init_poses={'robot': q_start})
    
    candidates = []
    for _ in range(100):
        alpha = sample_grasp_candidate(T_obj)
        
        if not uncertainty_constraint(alpha, T_obj, Sigma):
            continue
            
        Q = multimodal_quality(alpha, T_obj, observations[-1].rgb,
                               force_sensor_reading(), Sigma)
        candidates.append((alpha, Q, Sigma))
    
    best_alpha = max(candidates, key=lambda x: x[1])[0]
    
    refined_alpha = refine_with_gradient(best_alpha, T_obj, Sigma)
    
    return execute_grasp(refined_alpha)

def refine_with_gradient(alpha: GraspParams, T_obj: SE3, 
                        Sigma: np.ndarray,
                        learning_rate: float = 0.01) -> GraspParams:
    '''
    用梯度下降微调抓取参数。
    '''
    for _ in range(20):
        grad = grad_pose_action_bridge(alpha, T_obj)
        sigma_sq = grasp_uncertainty_propagation(Q_func, grad, Sigma)
        
        if sigma_sq > 0.01:
            alpha = alpha.from_vector(alpha.to_vector() - learning_rate * grad)
        else:
            break
    
    return alpha
```

## 1.7 复杂度分析

| 阶段 | 时间复杂度 | 说明 |
|---|---|---|
| SLAM优化 | $O(T \cdot F \cdot \log N_{map})$ | $T$：时间步数，$F$：特征点数 |
| 位姿后验推断 | $O(d^2)$ | $d=6$（SE(3)维数） |
| 采样候选 | $O(N_{samples} \cdot d)$ | $N_{samples}=100$ |
| 约束筛选 | $O(N_{valid})$ | 有效候选数 |
| 梯度微调 | $O(20 \cdot d^2)$ | 固定迭代次数 |
| **总计** | $O(T \cdot F \cdot \log N_{map} + N_{samples} \cdot d)$ | 实时要求：≤100ms |

## 1.8 正确性论证

**引理 1（SLAM-PRM收敛）**：PoseGraph优化的高斯新博尔祖基准则保证：若初始位姿误差 $\epsilon_0 < \pi/6$，则迭代收敛于局部最小值 $\hat{o}^*$。

**引理 2（GUP凸性）**：给定$\Sigma \succ 0$，函数 $\sigma_Q^2(\hat{o}) = \nabla Q^\top \Sigma \nabla Q$ 为正定二次型，约束 $\sigma_Q^2 \leq \epsilon_{max}$ 定义了一个凸可行域。

**引理 3（梯度下降收敛）**：refine_with_gradient的学习率 $\eta < 1/\lambda_{max}(H)$ 时，收敛到 $\|\nabla \phi\| \leq \delta$。

**定理 1（PRGPS全局质量保证）**：若SLAM位姿收敛（引理1），且GUP约束可满足，则PRGPS输出的抓取动作 $\tau^*$ 满足：
$$
P(\text{抓取成功}|\tau^*, \Sigma) \geq P(\text{基线方法}|\tau_{base}) \cdot (1 - \epsilon_{slam})
$$
其中 $\epsilon_{slam} = O(\|\Sigma\|)$。

## 1.9 实验设计（E1-E5）

| 实验 | 说明 | 指标 | 阈值/对照 |
|---|---|---|---|
| E1 SLAM位姿漂移校正 | 人工标定板 + 动态场景 | 位姿误差 RMSE (mm) | 改善 ≥ 30% |
| E2 GUP约束有效性 | 人工制造不确定性 | 抓取成功率 ↑ | 提升 ≥ 15% |
| E3 动态协同实验 | 未知物体 + 部分遮挡 | 成功抓取数 / 总数 | ≥ 85% |
| E4 实时性能 | Intel i7 + RTX 3060 | 算法总耗时 | ≤ 100ms |
| E5 对抗场景 | 光照变化 + 动态目标 | 鲁棒性得分 | ≥ 0.8 |

## 1.10 本轮最大风险

**本轮最大风险（一句话）**：SLAM的累积漂移在长时程场景下可能导致位姿协方差严重高估，从而使GUP约束过于严格，导致抓取候选集几乎为空，机械臂仅能执行保守的"观察-等待"策略，失去抓取的主动性。
<!-- ARTIFACT:END -->
