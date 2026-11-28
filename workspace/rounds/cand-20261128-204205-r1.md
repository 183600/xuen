# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
### 第 9 轮灵感驱动研究记录

**灵感词**：抓取、语言指令、UniBot

**继承关系**：第 8 轮 EFA-v8（IP-501~IP-508）确立「可重构机构 + 情感语音 + 痛点韧性」框架：DIM/DRC/DAC 需求三角、RIF 模块重构、ESI 多模态情感、PPRA 动态阈值、七硬门 + 软因子链。本轮遵循「硬门不增」原则，聚焦「**抓取-语言指令-UniBot 三环落地**」：把语言指令真正落到物理可行的抓取上，用统一潜空间抑制数据集偏差，并把 GGC 廉价几何过滤精化为力闭合硬检验。七硬门记号原样复用；本轮新增的只有：
- IP-509 LGA（Language-Grounded Grasp Affordance，语言接地抓取可供性），
- IP-510 UGP（UniBot Unified Grasp Policy，统一抓取策略），
- IP-511 FCE（Force-Closure Examiner，力闭合检验器），
- IP-512 EFA-v9（Evidence Forging Assembler v9，七硬门 + 九项软因子链）

**直觉与动机**：

1. **从「语义一致」到「物理落地」——抓取是语言指令的试金石**。第 8 轮的 η_demand 只验证「指令与需求意图一致」，但从未验证「指令能否落成一个物理上站得住的抓取」。「拿起红色马克杯」与手指真正合拢之间隔着语义-物理鸿沟：指令里往往隐含抓取约束（"轻轻拿起"、"握住把手"、"从上面拿"），这些约束在 v8 中被当作普通语义特征，从未显式进入轨迹提议与门检验。引入 LGA：把指令解析为抓取约束元组 C_g = ⟨o*, R_grip, f_level, φ_pref⟩，映射为工作空间上的语言条件可供性场 A_g，并让语言场的"话语权"由 η_demand 指数调制——需求一致性越高语言场越锐利，越低则退化为几何先验，语义幻觉无法凭空制造抓取点。关键洞见：**语言不是抓取的替代品，而是抓取的偏置项；偏置的强度必须与需求一致性挂钩**。

2. **从「每物体一策」到「UniBot 统一潜空间」**。v8 的 LMEM 按物体实例存储经验，跨物体泛化差，且 PPRA 最大的 risk 项 dataset_bias（λ=0.25）正是在实例层面放大：见过这个杯子 ≠ 会抓所有杯子。引入 UniBot 理念：把接触图（接触点+法向）编码为统一潜表示 z_g，与语言嵌入 q_L 做对比对齐，抓取结构（接触模式、接近方向、力参数）跨物体、跨具身（e_bot token）共享。关键洞见：**统一潜空间把假设类从「实例条件化」压缩到「结构条件化」，统计强度共享天然稀释实例偏差；同时潜空间对齐距离 d_ali 是免费的 OOD 检测器，可直接反馈 PPRA 的 dataset_bias 风险在线更新**——这是把 v8 的静态风险权重变成闭环的机会。

3. **从「廉价过滤」到「硬门精化」——对症 v8 的最大风险**。第 8 轮结尾自陈最大风险是「错误的轨迹通过七硬门检验」。GGC.filter 只做碰撞与简单几何检查，能通过它的抓取未必力闭合：三个接触点全部落在摩擦锥边缘、ε 指标趋近于零的抓取照样"合法"。与其新增硬门（违背门数不增），不如把既有几何门精化：FCE 用线性化摩擦锥 + Ferrari-Canny ε 指标 + μ 集合鲁棒化替换粗糙检查，使 fail-closed 边界**变严而不是变松**。关键洞见：**硬门不增原则约束的是门的「数量」，不约束门的「精度」；fail-closed 的正确进化方向是可行集单调收缩**。

**关键洞见**：第 8 轮回答「如何在可重构+多模态+韧性框架下维持 fail-closed 边界」；第 9 轮回答「如何让语言指令落地为物理可行的抓取，并用统一潜空间闭环抑制数据集偏差」。七硬门记号原样复用（kc_grasp 为 GGC 几何门的精化，非新增）；本轮新增的只有：
- IP-509 LGA（语言接地抓取可供性场），
- IP-510 UGP（UniBot 统一抓取策略 + OOD 反馈），
- IP-511 FCE（力闭合硬检验，GGC 精化），
- IP-512 EFA-v9（七硬门 + 九项软因子链 + 抓取感知回退链）

**形式化目标（增量）」：

1. **LGA（Language-Grounded Grasp Affordance）**：<br>
   - 约束解析：C_g = Parse(L) = ⟨o*, R_grip, f_level, φ_pref⟩，f_level ∈ {delicate, normal, firm}；接地置信 s_ground = sim(E_obj(o*), 实例嵌入)；<br>
   - 语言条件可供性场：A_g(p, d) = σ(w_a^T[ψ_geo(p, o*), ψ_lang(q_L), φ_feat(d)] - b_a)，p ∈ ∂o*，d ∈ S² 接近方向；<br>
   - 复合可供性：A(p, d) = A_g(p, d)^{η_demand} · A_uni(p, d)；η_demand → 0 时语言场退化为均匀偏置；<br>
   - 软因子：η_grasp = (1/|R_grip|)·∫_{R_grip} max_d A(p, d) dp ∈ [0, 1]，软门 ks_grasp：η_grasp ≥ τ_grasp（默认 0.6，非硬门）。

2. **UGP（UniBot Unified Grasp Policy）**：<br>
   - 接触图嵌入：M ∈ {0,1}^{n_c×6}（接触点+法向），z_g = E_geo(M) ∈ ℝ^u；<br>
   - 对比对齐：L_UGP = -log[exp(cos(q_L, z_g⁺)/τ_c) / Σ_j exp(cos(q_L, z_g^j)/τ_c)] + λ_r·L_recon(z_g → M)；<br>
   - 跨具身解码：D_uni(z_g, e_bot) → (p, d, 张开宽度, 力参数)；<br>
   - OOD 信号：d_ali = 1 - cos(q_L, z_g*)，o_uni = 𝟙[d_ali > d_τ]；在线风险更新 Risk_db^new = clip(ρ_e·Risk_db + (1-ρ_e)·o_uni, 0, 1)，反馈 PPRA。

3. **FCE（Force-Closure Examiner，硬门精化）**：<br>
   - 接触集 P = {(p_i, n_i)}_{i=1..m}，摩擦锥线性化 k 边；力旋量凸包 W = conv(∪_i cone(p_i, n_i, μ))；<br>
   - 力闭合：0 ∈ int(conv(W))（L1/QP 检验）；<br>
   - ε 指标（Ferrari-Canny）：ε = min_{‖ω‖=1} max{t : t·ω ∈ conv(W)}（G⁻¹ 度量归一）；<br>
   - 精化门：kc_grasp := 无碰撞 ∧ 可达 ∧ 力闭合 ∧ [ε ≥ ε_min(f_level)] ∧ 力上限 f ≤ f_max(f_level, 材质)；μ ∈ {μ_lo, μ_hi} 双点鲁棒化；kc_grasp(x)=1 ⟹ ggc.filter(x)=1（单调精化，门数不增）。

4. **EFA-v9（七硬门 + 九项软因子链）**：<br>
   - 软因子链显式计数（修复 v8 计数歧义）：Π_factor^v9 = η_g·η_topo·η_interp·η_cmd·η_demand·η_affect^new·η_RIF·η_grasp·η_construct（9 项；v8 公式实列 8 项 + 新增 η_grasp）；<br>
   - ECS_v9 = ECS_v8 · η_grasp；τ_i^v9 = clamp(γ_i·τ_i^v8·Π_factor^v9, τ_i^min, 1)；<br>
   - 阈值继承：τ_demand^v9 = τ_demand^v7·(1 - ρ_resilience·δ)，其中 Risk_dataset_bias 由 o_uni 在线更新；<br>
   - 回退链：FCE/软门失败 → v8 需求导向回退（c_demand 并入 C_g 与 A 场）→ DEMAND_FALLBACK_FAILED，终点不变。

**本轮最大风险**：**语义相似掩盖物理相异**——UGP 的对比对齐可能把「语言几乎相同但物理本质迥异」的物体（瓷马克杯 vs 生鸡蛋，同为"轻轻拿起"）压入相邻嵌入使 η_grasp 高估，而 FCE 的刚体摩擦锥假设在柔性/易碎物体上失真（μ 误估、接触面形变），二者叠加可能形成「软门全绿 + 精化硬门全绿、真实世界却压碎目标」的新型 fail-open 通道，且该失败模式在 Gazebo 刚体仿真中天然不可见。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-501~IP-508/EFA-v8 基础上扩展）

### 0.1 新增核心模块

| 编号 | 名称 | 类型 | 关键改进（相对 EFA-v8） |
|---|---|---|---|
| IP-509 | Language-Grounded Grasp Affordance (LGA) | 语言-抓取接地 | 指令 → 约束元组 C_g → 语言条件可供性场 A_g；η_demand 作指数调制语言场话语权；η_grasp 软因子 + ks_grasp 软门 |
| IP-510 | UniBot Unified Grasp Policy (UGP) | 统一抓取策略 | 接触图↔语言对比对齐的统一潜空间；跨具身 token e_bot；d_ali → o_uni 反馈 PPRA dataset_bias 在线更新 |
| IP-511 | Force-Closure Examiner (FCE) | 硬门精化 | GGC 廉价几何过滤 → 摩擦锥线性化 + L1 力闭合 + Ferrari-Canny ε + μ 集合鲁棒化；门数不增，可行集单调收缩 |
| IP-512 | Evidence Forging Assembler v9 (EFA-v9) | 证据融合 | 七硬门不变 + 九项软因子链（显式计数）+ 抓取感知回退链；ECS_v9 = ECS_v8·η_grasp |

### 0.2 v8 模块适配表（只改接口，不推翻）

| v8 模块 | v9 适配 |
|---|---|
| IP-501 DIM | 接口扩展：η_demand 同时注入 LGA 的 A_g 指数调制与 EFA-v9 软链；ρ_demand 仍供 RIF |
| IP-502 DRC | 接口扩展：新增结构化输出 parse_grasp_constraint(L) → (C_g, s_ground)；约束解析依据并入推理链可解释输出 |
| IP-503 DAC / IP-506 ESI | 原样继承：η_affect^new 照常进入九项软链 |
| IP-505 RIF | 原样继承；s_ground < τ_ground 时按既有逻辑处理（接地存疑 → η_demand 折减 0.85 → 交给 v8 回退判定，不绕行） |
| IP-507 PPRA | 接口扩展：risk['dataset_bias'] 由 UGP 的 o_uni 做 EMA 在线更新（ρ_e=0.9），其余 risk 项与 δ ∈ [0, 0.1] 上界继承 |
| IP-504 EFA-v8 | 升级为 EFA-v9：软链延长至 9 项（显式计数，修复 v8「七软因子链实列 8 项」的计数歧义）；回退链终点不变 |
| GGC (GraspGeometryCutter) | filter 保留为廉价预过滤；其几何子检查升级为 FCE 精化门 kc_grasp（ggc.filter(x)=1 ⟸ kc_grasp(x)=1） |
| FMPP / LMEM / MCTM / STM / VACK / BCK / FAMK | 原样继承；FMPP 上下文并入 C_g 与 A 场采样偏置 |

## 1. 增量符号体系（定义 2501–2600）

| 符号 | 含义 |
|---|---|
| C_g = ⟨o*, R_grip, f_level, φ_pref⟩ | 抓取约束元组：目标物体、可抓区域、力等级、朝向偏好（定义 2501） |
| f_level ∈ {delicate, normal, firm} | 力等级（2502） |
| s_ground ∈ [0,1]，τ_ground = 0.55 | 指派接地置信与阈值（2503） |
| A_g(p, d) ∈ [0,1] | 语言条件可供性场，p ∈ ∂o*，d ∈ S²（2504） |
| ψ_geo, ψ_lang, φ_feat | 几何/语言/方向特征编码（2505） |
| A_uni(p, d) | UGP 可供性头输出（2506） |
| A(p, d) = A_g^{η_demand}·A_uni | 复合可供性场（2507） |
| η_grasp = (1/\|R_grip\|)∫_{R_grip} max_d A(p,d) dp | 抓取软因子 ∈ [0,1]（2508） |
| τ_grasp = 0.6 | 软门 ks_grasp 阈值（2509） |
| M ∈ {0,1}^{n_c×6} | 接触图：n_c 个接触点 × 位置/法向（2510） |
| z_g = E_geo(M) ∈ ℝ^u，u=128 | 统一潜表示（2511） |
| q_L ∈ ℝ^u | STM(L) 投影后的语言嵌入（2512） |
| L_UGP = InfoNCE + λ_r·L_recon，τ_c=0.07 | 对比对齐损失（2513） |
| e_bot | 具身 token（平行爪/灵巧手）（2514） |
| d_ali = 1 - cos(q_L, z_g*) | 语言-抓取对齐距离（2515） |
| o_uni = 𝟙[d_ali > d_τ]，d_τ=0.45 | OOD 信号（2516） |
| Risk_db^new = clip(ρ_e·Risk_db + (1-ρ_e)·o_uni, 0, 1)，ρ_e=0.9 | dataset_bias 风险在线更新（2517） |
| P = {(p_i, n_i)}_{i=1..m}，m ≤ 6 | 接触点集（2518） |
| G ∈ ℝ^{6×6m} | 抓取矩阵（2519） |
| W = conv(∪_i cone(p_i, n_i, μ))，k=8 锥边 | 线性化力旋量凸包（2520） |
| force-closure ⟺ 0 ∈ int(conv(W)) | L1/QP 力闭合检验（2521） |
| ε = min_{‖ω‖=1} max{t : t·ω ∈ W} | Ferrari-Canny 指标，G⁻¹ 度量归一（2522） |
| ε_min：delicate/normal/firm = {0.02, 0.05, 0.09} | 力闭合下界（2523） |
| μ ∈ {0.4, 0.7} | 鲁棒摩擦系数集合（2524） |
| f_max(f_level, mat) | 力上限（防压碎，材质分层）（2525） |
| kc_grasp = 无碰撞 ∧ 可达 ∧ 力闭合 ∧ ε≥ε_min ∧ f≤f_max | 精化硬门（GGC 精化，非新增）（2526） |
| Π_factor^v9 = η_g·η_topo·η_interp·η_cmd·η_demand·η_affect^new·η_RIF·η_grasp·η_construct | 九项软因子链（2527） |
| ECS_v9 = ECS_v8·η_grasp | 软评分（2528） |
| τ_i^v9 = clamp(γ_i·τ_i^v8·Π_factor^v9, τ_i^min, 1) | 门阈值继承 + 非退化钳位（2529） |

## 2. 关键算法骨架

### IP-509 LGA：语言接地抓取可供性

```python
@dataclass
class LanguageGroundedGraspAffordance:
    \"\"\"IP-509 LGA：把语言指令解析为抓取约束元组，并构建语言条件可供性场。
    语言场的话语权由 η_demand 指数调制：一致性低时退化为均匀偏置\"\"\"
    drc: DemandReasoningChain
    surface_encoder: nn.Module   # ψ_geo：局部曲率 + 法向 + 实例分割特征
    lang_proj: nn.Module         # ψ_lang：q_L → d_lang
    dir_proj: nn.Module          # φ_feat：S² → d_dir
    field_head: nn.Module        # σ(w_a^T[·] - b_a)
    tau_ground: float = 0.55

    def parse(self, L: str, scene: SceneContext) -> tuple:
        \"\"\"C_g = Parse(L) = ⟨o*, R_grip, f_level, φ_pref⟩，附接地置信\"\"\"
        c_g, s_ground = self.drc.parse_grasp_constraint(L, scene.instances)
        return c_g, s_ground

    def build_field(self, c_g: GraspConstraint, obj_pc: torch.Tensor,
                    q_L: torch.Tensor) -> callable:
        \"\"\"A_g(p, d) = σ(w_a^T[ψ_geo(p), ψ_lang(q_L), φ_feat(d)] - b_a)\"\"\"
        surf = self.surface_encoder(obj_pc)                  # (m_s, d_geo)
        lang = self.lang_proj(q_L)                           # (d_lang,)
        def A_g(p_idx: torch.Tensor, d: torch.Tensor) -> torch.Tensor:
            geo = surf[p_idx]
            feat = torch.cat([geo, lang.expand(geo.shape[0], -1),
                              self.dir_proj(d.expand(geo.shape[0], -1))], dim=-1)
            return torch.sigmoid(self.field_head(feat)).squeeze(-1)
        return A_g

    def compose(self, A_g: callable, A_uni: callable,
                eta_demand: float) -> callable:
        \"\"\"A(p, d) = A_g^{η_demand} · A_uni：η_demand→0 时语言场退化为均匀偏置\"\"\"
        def A(p_idx, d):
            return torch.pow(A_g(p_idx, d).clamp(1e-4, 1.0), eta_demand) * A_uni(p_idx, d)
        return A

    def grasp_factor(self, A: callable, R_grip_idx: torch.Tensor,
                     d_samples: torch.Tensor) -> float:
        \"\"\"η_grasp = (1/\|R_grip\|) Σ_p max_d A(p, d)；软门 ks_grasp：η_grasp ≥ τ_grasp\"\"\"
        vals = torch.stack([A(p_idx, d_samples).max() for p_idx in R_grip_idx])
        return float(vals.mean().clamp(0.0, 1.0))
```

### IP-510 UGP：UniBot 统一抓取策略

```python
@dataclass
class UniBotUnifiedGraspPolicy:
    \"\"\"IP-510 UGP：接触图↔语言对比对齐的统一抓取策略。
    跨物体共享抓取结构；d_ali 兼作 OOD 检测器反馈 PPRA\"\"\"
    E_geo: nn.Module            # 接触图 M → z_g ∈ ℝ^u
    D_uni: nn.Module            # (z_g, e_bot) → (p, d, 张开宽度, 力参数)
    affordance_head: nn.Module  # A_uni(p, d)
    tau_c: float = 0.07
    d_ood: float = 0.45
    rho_ema: float = 0.9

    def loss(self, q_L: torch.Tensor, z_pos: torch.Tensor,
             Z_neg: torch.Tensor) -> torch.Tensor:
        \"\"\"L_UGP = -log[exp(sim(q_L, z⁺)/τ_c) / Σ_j exp(sim(q_L, z_j)/τ_c)]\"\"\"
        pos = torch.exp(torch.cosine_similarity(q_L, z_pos, dim=0) / self.tau_c)
        neg = torch.exp(torch.cosine_similarity(
            q_L.unsqueeze(0), Z_neg, dim=1) / self.tau_c).sum()
        return -torch.log(pos / (pos + neg))

    def propose(self, q_L: torch.Tensor, obj_pc: torch.Tensor,
                e_bot: torch.Tensor, N_c: int = 24) -> tuple:
        \"\"\"接触图先验采样 → 统一嵌入 → 按 d_ali 排序解码；返回候选与 o_uni\"\"\"
        M_cands = self.sample_contact_maps(obj_pc, N_c)
        Z = self.E_geo(M_cands)                              # (N_c, u)
        d_ali = 1.0 - torch.cosine_similarity(q_L.unsqueeze(0), Z, dim=1)
        o_uni = float(d_ali.min().item() > self.d_ood)
        order = torch.argsort(d_ali)[:8]
        cands = [self.D_uni(Z[i], e_bot) for i in order]
        return cands, o_uni

    def update_bias_risk(self, risk_db: float, o_uni: float) -> float:
        \"\"\"Risk_db^new = clip(ρ_e·Risk_db + (1-ρ_e)·o_uni, 0, 1)，EMA 防跳变\"\"\"
        return float(min(1.0, max(0.0,
            self.rho_ema * risk_db + (1.0 - self.rho_ema) * o_uni)))
```

### IP-511 FCE：力闭合检验器（硬门精化）

```python
@dataclass
class ForceClosureExaminer:
    \"\"\"IP-511 FCE：把 GGC 廉价几何过滤精化为力旋量闭合硬检验。
    门数不增：kc_grasp(x)=1 ⟹ ggc.filter(x)=1，可行集单调收缩\"\"\"
    n_cone_edges: int = 8
    mu_set: tuple = (0.4, 0.7)     # 鲁棒集合：两个 μ 下都须闭合
    eps_min: dict = field(default_factory=lambda:
        {'delicate': 0.02, 'normal': 0.05, 'firm': 0.09})

    def wrench_hull(self, contacts: list, mu: float) -> torch.Tensor:
        \"\"\"W = conv(∪_i cone(p_i, n_i, μ))，锥边线性化 k=n_cone_edges\"\"\"
        rows = []
        for p, n in contacts:
            for f in frcone_edges(n, mu, self.n_cone_edges):    # (k, 3)
                rows.append(torch.cat([f, torch.cross(p, f)]))  # (f, τ)
        return torch.stack(rows)                                # (m·k, 6)

    def force_closure(self, W: torch.Tensor) -> bool:
        \"\"\"L1 检验（QP）：min Σ‖f_i‖₁ s.t. Gf = 0，存在严格正内点 ⟹ 闭合\"\"\"
        return l1_closure_test(W)

    def eps_metric(self, W: torch.Tensor) -> float:
        \"\"\"Ferrari–Canny ε：原点内切球半径（G⁻¹ 度量归一，射线法）\"\"\"
        return ray_shooting_radius(W, n_dir=256)

    def check(self, cand: GraspCandidate, f_level: str) -> tuple:
        \"\"\"μ 集合鲁棒化：所有 μ 下都力闭合且 ε ≥ ε_min(f_level)\"\"\"
        ok, eps = True, float('inf')
        for mu in self.mu_set:
            W = self.wrench_hull(cand.contacts, mu)
            ok = ok and self.force_closure(W)
            eps = min(eps, self.eps_metric(W))
        return (ok and eps >= self.eps_min[f_level]), eps
```

### IP-512 EFA-v9：七硬门 + 九项软因子链 + 抓取感知回退链

```python
@dataclass
class EvidenceForgingAssemblerV9:
    \"\"\"EFA-v9：七硬门不变（kc_grasp 为 GGC 精化）+ 九项软因子链；回退链终点与 v8 一致\"\"\"
    v8: EvidenceForgingAssemblerV8   # 完整继承 v8 主干
    lga: LanguageGroundedGraspAffordance
    ugp: UniBotUnifiedGraspPolicy
    fce: ForceClosureExaminer
    tau_grasp: float = 0.6
    tau_ground: float = 0.55

    def select(self, L: str | None, t_now, context) -> tuple:
        # 0. 继承 v8 前置：双模态情感 + RIF 重构 + η_demand
        affect, affect_speech, eta_affect_new = self.v8.capture_affect(context)
        rho_demand, eta_rif = self.v8.rif_step(context)
        eta_demand = self.v8.eta_demand_step(L, rho_demand)

        # 1. LGA 约束解析（新）：接地存疑 → η_demand 折减，交给既有回退判定
        c_g, s_ground = (None, 1.0) if L is None else self.lga.parse(L, context.scene)
        if c_g is not None and s_ground < self.tau_ground:
            eta_demand *= 0.85

        # 2. UGP 统一候选 + OOD 反馈 PPRA（新）
        q_L = self.v8.stm.forward(L) if L else self.v8.dim.query(rho_demand)
        uni_cands, o_uni = self.ugp.propose(q_L, context.scene.pc, context.e_bot)
        ppra = self.v8.ppras
        ppra.risk['dataset_bias'] = self.ugp.update_bias_risk(
            ppra.risk['dataset_bias'], o_uni)
        tau_demand_v9 = ppra.adjust_threshold(
            self.v8.tau_demand, ppra.compute_pain_index(ppra.risk))

        # 3. 既有 v8 回退判定不变（fail-closed 边界继承）
        if L is None or eta_demand < tau_demand_v9:
            return self.v8._demand_guided_fallback(
                rho_demand, t_now, context, grasp_ctx=(c_g, None))

        # 4. LGA 复合可供性场 + 软门 ks_grasp（新）
        A_g = self.lga.build_field(c_g, context.scene.pc, q_L)
        A = self.lga.compose(A_g, self.ugp.affordance_head, eta_demand)
        eta_grasp = self.lga.grasp_factor(A, c_g.R_grip_idx, self.dir_samples)
        if eta_grasp < self.tau_grasp:
            return self.v8._demand_guided_fallback(
                rho_demand, t_now, context, grasp_ctx=(c_g, A))

        # 5. FMPP 提议（上下文并入 C_g 与 A 场）+ GGC 廉价预过滤
        c = with_grasp(self.v8.build_ctx(context, q_L), c_g, A)
        cheap = [x for x in self.v8.fmpp.propose(c, K=self.v8.fmpp.K)
                 if self.v8.ggc.filter(x)]

        # 6. FCE 精化硬门 + 九项软因子链（新）
        eta_construct = self.v8._compute_construct_factor()
        surv = []
        for x in cheap:
            g = self._grasp_pose_on(x)                    # 轨迹上的抓取位姿
            ok, _ = self.fce.check(g, c_g.f_level)
            if not ok or not self._force_cap_ok(g, c_g.f_level):
                continue
            eta_total = (self.v8.ggc.quality_factor(x) * self.v8.eta_topo *
                         self.v8.eta_interp * self.v8.eta_cmd * eta_demand *
                         eta_affect_new * eta_rif * eta_grasp * eta_construct)
            surv.append((x, eta_total))
        if not surv:
            return self.v8._demand_guided_fallback(
                rho_demand, t_now, context, grasp_ctx=(c_g, A))

        # 7. VACK → BCK 级联（原样继承 v8）
        surv.sort(key=lambda x_e: x_e[1], reverse=True)
        finals = [x for x, _ in surv[:3] if self.v8.cascade(x, context)]
        if not finals:
            return self.v8._demand_guided_fallback(
                rho_demand, t_now, context, grasp_ctx=(c_g, A))
        best = max(finals, key=lambda x: self.v8._margin(x))
        return True, best, 'FORGED_CGE_V9'

    def ecs_v9(self, x: Trajectory, n_flow: float, s_emo, eta_factors: dict) -> float:
        \"\"\"ECS_v9 = ECS_v8 · η_grasp\"\"\"
        return self.v8.ecs_v8(x, n_flow, s_emo, eta_factors) * eta_factors.get('grasp', 1.0)
```

## 3. 端到端算法步骤

输入：指令 L（可空）、场景观测（点云/RGB-D/实例分割）、面部 F、语音 S、当前位姿 x_t、具身标识 e_bot。输出：执行轨迹 x* 与证据标签，或回退。

1. **感知与继承前置（v8 原样）**：DAC/ESI → desire_affect^combined → η_affect^new；DIM → ρ_demand；RIF 健康评估 → ρ_demand^new, η_RIF。
2. **语义 grounding（LGA）**：STM(L) → q_L；DRC 结构化解析 → (C_g, s_ground)；若 s_ground < τ_ground=0.55，则 η_demand ← 0.85·η_demand（接地存疑不采信，交由既有阈值判定处理）。
3. **统一候选生成（UGP）**：采样 N_c=24 接触图 → z_g → 按 d_ali 排序解码 top-8 抓取参数；o_uni = 𝟙[min d_ali > 0.45]。
4. **风险闭环（PPRA 扩展）**：Risk_db ← clip(0.9·Risk_db + 0.1·o_uni)；重算 Π_pain；τ_demand^v9 = τ_demand^v7·(1 - ρ_resilience·δ)。
5. **v8 回退判定（不变）**：L 为空或 η_demand < τ_demand^v9 → 需求导向回退（c_demand 并入 C_g、A 场）。
6. **可供性场与软门（LGA）**：A = A_g^{η_demand}·A_uni；η_grasp = mean_{R_grip} max_d A；η_grasp < 0.6 → 回退。
7. **轨迹提议与预过滤**：FMPP.propose(含 C_g/A 采样偏置, K=16) → GGC.filter 廉价预过滤。
8. **精化硬门与软链（FCE + EFA-v9）**：对每条存活轨迹上的抓取位姿 g：μ ∈ {0.4, 0.7} 双点力闭合 ∧ ε ≥ ε_min(f_level) ∧ f ≤ f_max；通过者按九项软链 Π_factor^v9 打分排序。
9. **级联与输出**：VACK → BCK（v8 原样）→ max margin → 输出 FORGED_CGE_V9；任何一步失败 → v8 需求导向回退 → 仍失败 → DEMAND_FALLBACK_FAILED。

## 4. 复杂度分析

设表面样本 m_s=512，接触图候选 N_c=24，嵌入维度 u=128，接触数 m≤6，锥边 k=8，射线方向 r=256，轨迹候选 K=16，方向采样 n_d=64。

| 环节 | 复杂度 | 说明 |
|---|---|---|
| LGA 解析 | O(\|L\| + n_inst) | 1 次 LLM 结构化调用 |
| A 场构建/评估 | O(m_s·d_f) + O(\|R_grip\|·n_d) | 构建 + η_grasp 评估 |
| UGP 推理 | O(N_c·n_c·u) + O(N_c log N_c) | 编码主导，排序次之 |
| FCE 每候选 | O(m·k) 构造 + QP 变量 6mk ≤ 288 + 射线 O(r·m·k) | 内点法最坏 O((6mk)³)，m、k 小，实际毫秒级 |
| FCE 全候选 | O(K·r·m·k) ≈ 2×10⁵ 浮点运算 | 占单决策预算 < 5%（实验 E4 验证） |
| 软链与排序 | O(K) | 逐候选乘法 |
| VACK/BCK | 继承 v8 | 主导项为 flow 采样 O(K·n_flow) |
| 风险 EMA | O(1) | 单次更新 |

结论：新增模块理论开销占单决策预算 < 5%，瓶颈仍在 v8 继承的 flow 采样与级联验证；FCE 可向量化批量评估 K 个候选。

## 5. 正确性论证

**命题 1（可行集单调收缩，fail-closed 保持）**：kc_grasp 的每个合取项或在 ggc.filter 的检查范围内更严，或为其新增物理检查，且 kc_grasp(x)=1 ⟹ ggc.filter(x)=1（碰撞与几何检查是 FCE 的前置条件）；EFA-v9 未新增任何硬门、未新增任何绕过 v8 回退判定的接受路径，故 Accept_v9 ⊆ Accept_v8，回退链终点与 v8 一致。∎（构造性论证，实验 E3 以 fail-open 率交叉验证）

**命题 2（语义幻觉抑制）**：A_g^{η_demand} 在 [0,1] 上对 η_demand 单调递增；η_demand→0 时 A_g 项趋于常数 1，复合场完全由几何先验 A_uni 主导；接地存疑路径先经 0.85 折减再过 v8 的 τ_demand 判定，无新增绕行通道。因此语义错误指引的影响被 η_demand 连续压缩而非二值切换。∎

**命题 3（软链非退化）**：τ_i^v9 的 clamp(·, τ_i^min, 1) 与 PPRA 的 δ ∈ [0, 0.1] 继承自 v8；o_uni 只进入 risk 的 EMA（ρ_e=0.9），单次误检至多使 Risk_db 偏移 0.1，再经 δ 上界限制，对阈值的实际影响不超过 0.1·Risk_db 量级，不存在单帧跳变通道。∎

**命题 4（鲁棒力闭合保守性）**：μ 集合 {μ_lo, μ_hi} 双点检验要求两个摩擦系数下都闭合，等价于对 μ 误估的最坏情形保守；ε_min(f_level) 随 delicate→firm 单调递增，与力上限 f_max(f_level, mat) 共同构成双向防御（防滑 + 防压碎）。∎

**前提与局限**：刚体假设（柔性物体接触形变未建模）、准静态抓取（不含动态封装/抛接）、接触点检测误差 ≤ 2mm 时 ε 下界才有效。这些前提的失效方式已在风险表 R70/R71 登记。

## 6. 实验设计

- **平台**：Gazebo（延续 v8 的 gazebo_gap 风险线）+ Isaac Sim 交叉验证；真机 1 台机械臂 × 2 种末端（平行爪、5 指灵巧手）验证 e_bot 跨具身迁移。
- **数据**：约 200 物体（120 seen / 80 novel），按材质三分层（刚性/易碎/柔性各 1/3）；指令 100 条模板，覆盖约束类型 {区域 30%、力度 30%、朝向 25%、交付方向 15%}。
- **基线**：(a) EFA-v8（无抓取接地）；(b) Contact-GraspNet（几何最优、无语言）；(c) VLM-grasp（语言条件、无力闭合门）；(d) v8 + 实例库检索（无 UGP 统一空间）。
- **指标**：抓取成功率（seen/novel × 材质三分层）、约束满足率（区域/力度/朝向分项）、fail-open 率（门通过但压碎/滑落）、回退率、单决策时延、o_uni 的 OOD AUROC。
- **消融**：-LGA（A_g 退化为均匀场）、-UGP（退回实例库）、FCE→v8 廉价过滤、η_demand 指数固定为 1、μ 单点（标称 0.5）。
- **假设**：H1 novel 物体成功率 +8pt（UGP）；H2 约束满足率 +15pt（LGA）；H3 fail-open 率减半且时延增幅 <5%（FCE）；H4 o_uni AUROC ≥ 0.8。
- **协议**：sim 全量 + 真机每配置 50 次，随机种子 ×5 报均值±标准差；μ 在 {0.3, 0.5, 0.7} 扫描做敏感性分析。

## 7. 已知风险与缓解（续 v8 风险表 R53~R69）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R70 | 语义相似≠物理相异（瓷杯 vs 生鸡蛋同被「轻轻拿起」），UGP 嵌入相邻、η_grasp 高估 | d_ali 仅作 OOD 信号不设硬门；材质估计分支单独进入 f_max；易碎类强制 delicate 力等级 |
| R71 | μ 误估 + 摩擦锥线性化误差 → FCE 通过但真实打滑 | μ 集合 {0.4, 0.7} 双点鲁棒化；ε_min 保守下界；真机 μ 标定回流 |
| R72 | DRC 约束解析幻觉（把「拿起」解析成「把手抓取」） | s_ground < τ_ground 时 η_demand 折减 0.85 进入既有回退；解析依据进 DRC 推理链可解释输出 |
| R73 | UGP 训练语料本身有偏（家居刚性物体为主），统一空间继承偏差 | o_uni → PPRA 在线补偿；novel 物体分层评估；长期漂移纳入监控面板 |

**本轮最大风险**：语义相似掩盖物理相异——UGP 对比对齐可能把语言几乎相同但物理本质迥异的物体压入相邻嵌入使 η_grasp 高估，与 FCE 刚体摩擦锥假设在柔性/易碎物体上的失真相叠加，形成「软门全绿 + 精化硬门全绿、真实世界却压碎目标」的新型 fail-open 通道，且该失败模式在 Gazebo 刚体仿真中天然不可见。
<!-- ARTIFACT:END -->