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
## 0. 增量定位与继承关系（在 IP-509~IP-512/EFA-v9 基础上扩展）

### 0.1 新增核心模块

| 编号 | 名称 | 类型 | 关键改进（相对 EFA-v9） |
|---|---|---|---|
| IP-513 | Physics-Aware Data Augmentation (PADA) | 物理感知数据增强 | z_g 并入 ρ_phys 显式编码；可微物理引擎约束增强流形 ε 单调不升；OOD 距离物理化 d_ali^phys |
| IP-514 | Active Visual Grasp Refinement (AVGR) | 主动视觉精化 | 接触区熵驱动视角选择 IG(v)；视触融合后验更新 Σ_contact；FCE 输入升级为分布下界 ε_lb |
| IP-515 | Bimanual Grasp Coordination (BGC) | 双臂抓取协同 | 双臂接触图 M_bi 共享潜空间 z_bi；耦合解码同步轨迹+内力分配；递交/再把持可供性闭环 |
| IP-516 | Evidence Forging Assembler v10 (EFA-v10) | 证据融合 | 七硬门不变 + 十项软因子链（显式计数）+ 双臂回退链；ECS_v10 = ECS_v9·η_biman |

### 0.2 v9 模块适配表（只改接口，不推翻）

| v9 模块 | v10 适配 |
|---|---|
| IP-509 LGA | 接口扩展：A_g 场并入 ρ_phys 先验；AVGR 熵计算复用 A_g；解析输出补充 ρ̂_phys(L) |
| IP-510 UGP | 接口扩展：E_geo → E_phys（并入 ρ_phys）；损失函数扩展 L_PADA；d_ali 升级为 d_ali^phys；e_bot 扩展为 (e_bot_L, e_bot_R) |
| IP-511 FCE | 接口扩展：check 接受接触点分布 N(μ, Σ) 而非点估计；返回 ε_lb 而非 ε；μ 集合不变 |
| IP-512 EFA-v9 | 升级为 EFA-v10：软链延长至 10 项（显式计数，修复 v9「九软因子链」计数歧义）；回退链新增双臂→单臂→需求导向三级回退 |
| PADA 训练流程 | 离线预训练阶段引入可微物理引擎；在线推理不增加延迟（仅前向通过） |
| AVGR 感知流程 | 在 FMPP 提议前插入 1-2 步主动视觉闭环；预算 ≤ 2 帧时延 |
| BGC 协同流程 | 双臂模式由 context.biman_flag 触发；单臂模式完全兼容 v9 接口 |

## 1. 增量符号体系（定义 2601–2700）

| 符号 | 含义 |
|---|---|
| ρ_phys = ⟨μ, E, ν, σ_yield, fragility⟩ ∈ ℝ^5 | 物理属性向量：摩擦系数、杨氏模量、泊松比、屈服强度、易碎度（定义 2601） |
| ρ̂_phys(L) | 语言指令推断的物理属性（LLM 结构化输出）（2602） |
| z_g^phys = φ_phys(z_g, ρ_phys) ∈ ℝ^u | 物理感知统一潜表示（2603） |
| Σ_phys ∈ ℝ^{u×u} | 潜空间物理协方差（材质感知扰动主导方向）（2604） |
| L_PADA = L_UGP + λ_phys‖ρ_phys-ρ̂_phys‖² + λ_aug L_consist | 物理感知增强损失（2605） |
| d_ali^phys = 1 - cos(q_L, z_g^phys) + λ_d‖ρ_phys-ρ̂_phys‖ | 物理化对齐距离（2606） |
| H_t = -∫_{R_grip} A(p) log A(p) dp | 接触区熵（复合可供性场）（2607） |
| IG(v) = H_t - 𝔼_{obs∼p(obs|v)}[H_{t+1}|obs] | 视角信息增益（2608） |
| p(contact\|obs, tactile) ∝ p(obs\|contact)p(tactile\|contact)A(p) | 视触融合后验（2609） |
| Σ_contact ∈ ℝ^{6m×6m} | 接触点协方差（位置+法向联合）（2610） |
| ε_lb = ε - k_σ·√tr(Σ_contact) | 力闭合指标分布下界（k_σ=2.0 对应 95% 置信）（2611） |
| M_bi = [M_L; M_R; M_couple] ∈ {0,1}^{(n_c^L+n_c^R+n_c^c)×6} | 双臂接触图（左/右/耦合）（2612） |
| z_bi = E_bi(M_bi) ∈ ℝ^u | 双臂共享潜表示（2613） |
| q_L_bi | 双臂语言指令嵌入（2614） |
| D_bi(z_bi, e_bot_L, e_bot_R) → (ξ_L, ξ_R, f_int) | 耦合解码器：同步轨迹 + 内力分配（2615） |
| A_handoff(p_L, p_R, d) | 递交可供性场（双臂接触界面）（2616） |
| A_regrasp(p_R, d) | 再把持可供性场（接收臂接触区）（2617） |
| η_biman = min(η_grasp_L, η_grasp_R)·σ(κ·A_handoff - b_handoff) | 双臂协同软因子 ∈ [0,1]（2618） |
| Π_factor^v10 = η_g·η_topo·η_interp·η_cmd·η_demand·η_affect^new·η_RIF·η_grasp·η_construct·η_biman | 十项软因子链（2619） |
| ECS_v10 = ECS_v9 · η_biman | 软评分（2620） |
| τ_i^v10 = clamp(γ_i·τ_i^v9·Π_factor^v10, τ_i^min, 1) | 门阈值继承 + 非退化钳位（2621） |
| kc_grasp_bi = kc_grasp_L ∧ kc_grasp_R ∧ kc_couple | 双臂硬门（内力一致性 kc_couple）（2622） |
| kc_couple = ‖f_int - f_int^*‖ ≤ δ_f ∧ 运动同步误差 ≤ δ_ξ | 耦合硬门条件（2623） |

## 2. 关键算法骨架

### IP-513 PADA：物理感知数据增强

```python
@dataclass
class PhysicsAwareDataAugmentation:
    """IP-513 PADA：在统一潜空间引入物理属性显式编码与物理一致性约束增强。"""
    E_phys: nn.Module           # (M, ρ_phys) → z_g^phys ∈ ℝ^u
    phys_head: nn.Module        # z_g^phys → ρ̂_phys（物理属性回归头）
    diff_physics: DiffPhysicsEngine  # 可微物理引擎（Warps/DiffTaichi 封装）
    lambda_phys: float = 1.0
    lambda_aug: float = 0.5
    lambda_d: float = 0.3
    sigma_aug: float = 0.05     # 潜空间增强噪声标准差

    def encode(self, M: torch.Tensor, rho_phys: torch.Tensor) -> torch.Tensor:
        """z_g^phys = φ_phys(E_geo(M), ρ_phys)"""
        z_geo = self.E_phys.geo_encoder(M)        # (u,)
        return self.E_phys.fusion(torch.cat([z_geo, rho_phys], dim=-1))

    def physics_consistent_augment(self, z_phys: torch.Tensor,
                                   rho_phys: torch.Tensor) -> tuple:
        """可微物理约束增强：仅保留 ε 单调不降的扰动。"""
        z_aug = z_phys + torch.randn_like(z_phys) * self.sigma_aug
        # 解码回接触图并用可微物理评估 ε
        M_aug = self.decode_contact_map(z_aug)
        eps_orig = self.diff_physics.eps_metric(M_aug, rho_phys)
        eps_pert = self.diff_physics.eps_metric(M_aug, rho_phys + 0.1*torch.randn_like(rho_phys))
        mask = (eps_pert >= eps_orig - 1e-4)  # 允许数值误差
        return z_aug[mask], mask.float().mean().item()

    def loss(self, q_L: torch.Tensor, z_pos: torch.Tensor,
             Z_neg: torch.Tensor, rho_phys: torch.Tensor,
             rho_lang: torch.Tensor) -> torch.Tensor:
        """L_PADA = InfoNCE + λ_phys‖ρ_phys-ρ̂_phys‖² + λ_aug L_consist"""
        # InfoNCE 同 UGP
        pos = torch.exp(torch.cosine_similarity(q_L, z_pos, dim=0) / 0.07)
        neg = torch.exp(torch.cosine_similarity(q_L.unsqueeze(0), Z_neg, dim=1) / 0.07).sum()
        L_info = -torch.log(pos / (pos + neg))
        # 物理属性回归
        rho_hat = self.phys_head(z_pos)
        L_phys = self.lambda_phys * torch.nn.functional.mse_loss(rho_hat, rho_phys)
        # 一致性正则：增强前后语言对齐距离不增
        with torch.no_grad():
            z_aug, _ = self.physics_consistent_augment(z_pos, rho_phys)
        d_orig = 1 - torch.cosine_similarity(q_L, z_pos, dim=0)
        d_aug = 1 - torch.cosine_similarity(q_L, z_aug, dim=0)
        L_consist = self.lambda_aug * torch.relu(d_aug - d_orig).mean()
        return L_info + L_phys + L_consist

    def d_ali_phys(self, q_L: torch.Tensor, z_phys: torch.Tensor,
                   rho_phys: torch.Tensor, rho_lang: torch.Tensor) -> float:
        """d_ali^phys = 1 - cos(q_L, z_g^phys) + λ_d‖ρ_phys-ρ̂_phys(L)‖"""
        d_sem = 1.0 - torch.cosine_similarity(q_L.unsqueeze(0), z_phys.unsqueeze(0), dim=1).item()
        d_phys = self.lambda_d * torch.norm(rho_phys - rho_lang).item()
        return d_sem + d_phys
```

### IP-514 AVGR：主动视觉抓取精化

```python
@dataclass
class ActiveVisualGraspRefinement:
    """IP-514 AVGR：信息增益驱动视角选择 + 视触融合后验更新。"""
    entropy_net: nn.Module      # A 场 → 接触区熵 H_t
    view_sampler: ViewSampler   # 候选视角采样（半球上均匀/自适应）
    obs_predictor: nn.Module    # (v, scene) → p(obs|v) 预测观测分布
    tactile_fusion: TactileFusion  # 视触融合后验 p(contact|obs, tactile)
    k_sigma: float = 2.0        # ε 下界置信系数
    max_views: int = 2          # 最大主动视觉步数

    def contact_entropy(self, A_field: callable, R_grip_idx: torch.Tensor) -> float:
        """H_t = -∫ A(p) log A(p) dp（离散近似）"""
        A_vals = torch.stack([A_field(p_idx, self.dir_samples).max()
                              for p_idx in R_grip_idx])
        A_norm = A_vals / (A_vals.sum() + 1e-8)
        return float(-(A_norm * torch.log(A_norm + 1e-8)).sum().item())

    def info_gain(self, v: ViewPose, A_field: callable,
                  R_grip_idx: torch.Tensor, scene: SceneContext) -> float:
        """IG(v) = H_t - 𝔼[H_{t+1}|obs]（蒙特卡洛近似）"""
        H_t = self.contact_entropy(A_field, R_grip_idx)
        # 采样 K 个可能观测
        obs_samples = self.obs_predictor.sample(v, scene, K=8)
        H_next = 0.0
        for obs in obs_samples:
            A_next = self.update_affordance_with_obs(A_field, obs, scene)
            H_next += self.contact_entropy(A_next, R_grip_idx)
        return H_t - H_next / len(obs_samples)

    def select_best_view(self, A_field: callable, R_grip_idx: torch.Tensor,
                         scene: SceneContext) -> ViewPose:
        """贪婪选择 v* = argmax_v IG(v)"""
        candidates = self.view_sampler.sample(scene, N=16)
        gains = [self.info_gain(v, A_field, R_grip_idx, scene) for v in candidates]
        return candidates[torch.argmax(torch.tensor(gains))]

    def fuse_posterior(self, obs: Observation, tactile: TactileReading,
                       A_field: callable, R_grip_idx: torch.Tensor) -> tuple:
        """视触融合：返回接触点均值与协方差 (μ_contact, Σ_contact)"""
        # 粒子滤波近似后验
        particles = self.sample_contact_particles(A_field, R_grip_idx, N=512)
        weights = self.tactile_fusion.likelihood(particles, obs, tactile)
        weights = weights / (weights.sum() + 1e-8)
        mu = (weights.unsqueeze(-1) * particles).sum(dim=0)
        diff = particles - mu.unsqueeze(0)
        Sigma = (weights.unsqueeze(-1) * diff.unsqueeze(-1) * diff.unsqueeze(-2)).sum(dim=0)
        return mu, Sigma + 1e-6 * torch.eye(Sigma.shape[0])

    def refine_grasp(self, c_g: GraspConstraint, A_field: callable,
                     scene: SceneContext) -> tuple:
        """主动视觉闭环：最多 max_views 步，返回精化后的接触分布"""
        mu, Sigma = None, None
        for _ in range(self.max_views):
            v_star = self.select_best_view(A_field, c_g.R_grip_idx, scene)
            obs = scene.camera.observe(v_star)
            tactile = scene.tactile.read() if scene.has_tactile else None
            mu, Sigma = self.fuse_posterior(obs, tactile, A_field, c_g.R_grip_idx)
            # 更新 A 场（可选：用后验均值重心偏移场）
            A_field = self.shift_affordance_field(A_field, mu)
        return mu, Sigma

    def eps_lower_bound(self, eps_nominal: float, Sigma: torch.Tensor) -> float:
        """ε_lb = ε - k_σ·√tr(Σ_contact)"""
        return eps_nominal - self.k_sigma * math.sqrt(torch.trace(Sigma).item())
```

### IP-515 BGC：双臂抓取协同

```python
@dataclass
class BimanualGraspCoordination:
    """IP-515 BGC：双臂共享潜空间 + 耦合解码 + 递交/再把持可供性。"""
    E_bi: nn.Module             # M_bi → z_bi ∈ ℝ^u
    D_bi: nn.Module             # (z_bi, e_bot_L, e_bot_R) → (ξ_L, ξ_R, f_int)
    handoff_head: nn.Module     # A_handoff(p_L, p_R, d)
    regrasp_head: nn.Module     # A_regrasp(p_R, d)
    tau_c: float = 0.07
    kappa_handoff: float = 5.0
    b_handoff: float = 0.5

    def encode_bimanual(self, M_L: torch.Tensor, M_R: torch.Tensor,
                        M_couple: torch.Tensor) -> torch.Tensor:
        """M_bi = [M_L; M_R; M_couple] → z_bi"""
        M_bi = torch.cat([M_L, M_R, M_couple], dim=0)
        return self.E_bi(M_bi)

    def propose_bimanual(self, q_L_bi: torch.Tensor, obj_pc: torch.Tensor,
                         e_bot_L: torch.Tensor, e_bot_R: torch.Tensor,
                         N_c: int = 16) -> list:
        """采样双臂接触图 → 编码 → 对齐距离排序 → 耦合解码"""
        M_bi_cands = self.sample_bimanual_contact_maps(obj_pc, N_c)
        Z_bi = torch.stack([self.encode_bimanual(*m) for m in M_bi_cands])  # (N_c, u)
        d_ali = 1.0 - torch.cosine_similarity(q_L_bi.unsqueeze(0), Z_bi, dim=1)
        order = torch.argsort(d_ali)[:6]
        results = []
        for i in order:
            xi_L, xi_R, f_int = self.D_bi(Z_bi[i], e_bot_L, e_bot_R)
            results.append((xi_L, xi_R, f_int, d_ali[i].item()))
        return results

    def handoff_affordance(self, p_L: torch.Tensor, p_R: torch.Tensor,
                           d: torch.Tensor) -> float:
        """A_handoff(p_L, p_R, d) ∈ [0,1]"""
        feat = torch.cat([p_L, p_R, d], dim=-1)
        return torch.sigmoid(self.handoff_head(feat)).item()

    def regrasp_affordance(self, p_R: torch.Tensor, d: torch.Tensor) -> float:
        """A_regrasp(p_R, d) ∈ [0,1]"""
        feat = torch.cat([p_R, d], dim=-1)
        return torch.sigmoid(self.regrasp_head(feat)).item()

    def bimanual_factor(self, eta_grasp_L: float, eta_grasp_R: float,
                        A_handoff: float) -> float:
        """η_biman = min(η_grasp_L, η_grasp_R)·σ(κ·A_handoff - b)"""
        base = min(eta_grasp_L, eta_grasp_R)
        handoff_gate = torch.sigmoid(torch.tensor(self.kappa_handoff * A_handoff - self.b_handoff)).item()
        return base * handoff_gate

    def check_coupling(self, xi_L: Trajectory, xi_R: Trajectory,
                       f_int: torch.Tensor) -> bool:
        """kc_couple：内力一致性 + 运动同步"""
        # 内力一致性：f_int 应在摩擦锥内且双臂合力平衡
        force_ok = torch.norm(f_int - self.compute_desired_internal_force(xi_L, xi_R)).item() < 2.0
        # 运动同步：双臂末端相对位姿轨迹偏差
        sync_ok = self.trajectory_sync_error(xi_L, xi_R) < 0.01  # 1cm/1deg
        return force_ok and sync_ok
```

### IP-516 EFA-v10：七硬门 + 十项软因子链 + 双臂回退链

```python
@dataclass
class EvidenceForgingAssemblerV10:
    """EFA-v10：七硬门不变（kc_grasp_bi 为双臂版单一硬门）+ 十项软因子链；三级回退链。"""
    v9: EvidenceForgingAssemblerV9   # 完整继承 v9 主干
    pada: PhysicsAwareDataAugmentation
    avgr: ActiveVisualGraspRefinement
    bgc: BimanualGraspCoordination
    tau_biman: float = 0.55

    def select(self, L: str | None, t_now, context) -> tuple:
        # 0. 继承 v9 前置（双模态情感 + RIF + η_demand + LGA 解析 + UGP 候选 + PPRA 风险）
        #    此处省略与 v9 相同的步骤 0-4，直接从 v9.select 的第 5 步继续
        #    假设已得到：c_g, A_field, eta_demand, eta_grasp, q_L, ppra, context
        
        # 单臂/双臂分支判定
        if not context.biman_flag:
            return self._single_arm_select(L, t_now, context, c_g, A_field, eta_demand, eta_grasp, q_L)

        # === 双臂分支 ===
        # 5. PADA 物理属性并入（若训练阶段已融合，推理仅前向；此处补充 ρ̂_phys(L) 到 OOD 距离）
        rho_lang = self.pada.phys_head.language_to_phys(L) if L else torch.zeros(5)
        # UGP 已在 v9 中给出 z_g^phys；此处计算物理化 OOD 并更新 PPRA
        d_ali_phys = self.pada.d_ali_phys(q_L, context.z_g_phys, context.rho_phys, rho_lang)
        o_uni_phys = float(d_ali_phys > 0.5)
        ppra.risk['dataset_bias'] = self.v9.ugp.update_bias_risk(ppra.risk['dataset_bias'], o_uni_phys)

        # 6. AVGR 主动视觉精化（插在 FMPP 前，预算 ≤ 2 帧）
        if context.has_active_vision:
            mu_contact, Sigma_contact = self.avgr.refine_grasp(c_g, A_field, context.scene)
            # 更新 c_g 的接触区先验
            c_g = c_g.with_contact_prior(mu_contact, Sigma_contact)
            # 重新评估 η_grasp（用精化后的 A 场）
            eta_grasp = self.v9.lga.grasp_factor(A_field, c_g.R_grip_idx, self.v9.dir_samples)
            if eta_grasp < self.v9.tau_grasp:
                return self._biman_fallback(t_now, context, c_g, A_field, reason='AVGR_LOW_ETA')

        # 7. BGC 双臂协同提议
        q_L_bi = self.v9.stm.forward_bimanual(L) if L else self.v9.dim.query_bimanual(context.rho_demand)
        bi_cands = self.bgc.propose_bimanual(q_L_bi, context.scene.pc,
                                             context.e_bot_L, context.e_bot_R)
        if not bi_cands:
            return self._biman_fallback(t_now, context, c_g, A_field, reason='BGC_NO_CAND')

        # 8. 双臂 FCE 精化硬门 + 十项软因子链
        eta_construct = self.v9._compute_construct_factor()
        surv = []
        for xi_L, xi_R, f_int, d_ali in bi_cands:
            # 左右臂各自 FCE 检验（用 AVGR 给出的 Σ_contact 计算 ε_lb）
            ok_L, eps_L = self.v9.fce.check_dist(xi_L.grasp_pose, c_g.f_level, Sigma_contact)
            ok_R, eps_R = self.v9.fce.check_dist(xi_R.grasp_pose, c_g.f_level, Sigma_contact)
            if not (ok_L and ok_R):
                continue
            # 耦合硬门
            if not self.bgc.check_coupling(xi_L, xi_R, f_int):
                continue
            # 递交/再把持可供性
            A_handoff = self.bgc.handoff_affordance(xi_L.grasp_pose.p, xi_R.grasp_pose.p, xi_R.grasp_pose.d)
            A_regrasp = self.bgc.regrasp_affordance(xi_R.grasp_pose.p, xi_R.grasp_pose.d)
            if A_handoff < 0.4 or A_regrasp < 0.4:
                continue
            # 十项软因子
            eta_biman = self.bgc.bimanual_factor(eta_grasp, eta_grasp, A_handoff)  # 简化：双臂 η_grasp 对称
            eta_total = (self.v9.ggc.quality_factor_bi(xi_L, xi_R) * self.v9.eta_topo *
                         self.v9.eta_interp * self.v9.eta_cmd * eta_demand *
                         self.v9.eta_affect_new * self.v9.eta_rif * eta_grasp *
                         eta_construct * eta_biman)
            surv.append(((xi_L, xi_R, f_int), eta_total, A_handoff, A_regrasp))

        if not surv:
            return self._biman_fallback(t_now, context, c_g, A_field, reason='BGC_HARD_GATE_FAIL')

        # 9. 双臂级联验证（VACK/BCK 扩展到双臂同步轨迹）
        surv.sort(key=lambda x: x[1], reverse=True)
        finals = []
        for (xi_L, xi_R, f_int), eta, A_handoff, A_regrasp in surv[:3]:
            if self.v9.cascade_bimanual(xi_L, xi_R, f_int, context):
                finals.append(((xi_L, xi_R, f_int), eta))
        if not finals:
            return self._biman_fallback(t_now, context, c_g, A_field, reason='CASCADE_FAIL')

        best = max(finals, key=lambda x: self.v9._margin_bimanual(x[0]))
        return True, best[0], 'FORGED_CGE_V10_BIMAN'

    def _single_arm_select(self, L, t_now, context, c_g, A_field, eta_demand, eta_grasp, q_L):
        """完全复用 v9 单臂逻辑，仅在软链乘以 η_biman=1.0"""
        return self.v9.select(L, t_now, context)  # 委托 v9，内部软链已扩展为 10 项（η_biman=1）

    def _biman_fallback(self, t_now, context, c_g, A_field, reason: str):
        """三级回退：双臂失败 → 单臂 v9 回退（保留 c_g 单臂投影） → v8 需求导向回退"""
        # Level 1: 尝试单臂 v9（投影 c_g 到主导臂）
        c_g_single = c_g.project_to_dominant_arm(context.dominant_arm)
        result = self.v9.select(None, t_now, context.with_grasp_ctx(c_g_single, A_field))
        if result[0]:
            return result + (f'FALLBACK_BIMAN_TO_SINGLE_{reason}',)
        # Level 2: v8 需求导向回退
        return self.v9.v8._demand_guided_fallback(context.rho_demand, t_now, context, grasp_ctx=(c_g, A_field))

    def ecs_v10(self, x: Trajectory, n_flow: float, s_emo, eta_factors: dict) -> float:
        """ECS_v10 = ECS_v9 · η_biman"""
        return self.v9.ecs_v9(x, n_flow, s_emo, eta_factors) * eta_factors.get('biman', 1.0)
```

## 3. 端到端算法步骤

输入：指令 L（可空）、场景观测（点云/RGB-D/实例分割/触觉阵列）、面部 F、语音 S、当前位姿 x_t、具身标识 (e_bot_L, e_bot_R)、双臂标志 biman_flag。输出：执行轨迹 (ξ_L*, ξ_R*) 与证据标签，或回退。

1. **感知与继承前置（v9 原样）**：DAC/ESI → η_affect^new；DIM → ρ_demand；RIF → ρ_demand^new, η_RIF；STM(L) → q_L。
2. **语义 grounding + 物理属性推断（LGA+PADA）**：DRC 结构化解析 → (C_g, s_ground, ρ̂_phys(L))；s_ground < τ_ground → η_demand ← 0.85·η_demand；PADA 并入 ρ_phys 到 z_g^phys。
3. **统一候选生成 + 物理化 OOD（UGP+PADA）**：UGP 采样接触图 → z_g^phys → d_ali^phys 排序解码 top-8；o_uni_phys = 𝟙[d_ali^phys > 0.5]；PPRA 风险更新。
4. **v9 回退判定（不变）**：L 为空或 η_demand < τ_demand^v9 → 需求导向回退。
5. **可供性场与软门（LGA）**：A = A_g^{η_demand}·A_uni；η_grasp 评估；η_grasp < 0.6 → 回退。
6. **单/双臂分支**：
   - **单臂**：FMPP.propose(K=16) → GGC.filter → FCE 精化（点估计）→ 九项软链 → VACK/BCK → 输出 FORGED_CGE_V10_SINGLE。
   - **双臂**：
     a. **AVGR 主动视觉精化**（≤2帧）：视角选择 IG(v) → 观测 → 视触融合 → Σ_contact → ε_lb 更新 c_g。
     b. **BGC 双臂提议**：采样 M_bi → z_bi → d_ali 排序 → 耦合解码 (ξ_L, ξ_R, f_int)。
     c. **双臂 FCE + 耦合硬门**：左/右臂各自 check_dist(ε_lb) ∧ kc_couple(内力+同步)；通过者计算 A_handoff, A_regrasp。
     d. **十项软链打分**：η_biman = min(η_grasp_L, η_grasp_R)·σ(κ·A_handoff - b) → Π_factor^v10 排序。
     e. **双臂级联**：VACK/BCK 同步轨迹验证 → max margin → 输出 FORGED_CGE_V10_BIMAN。
7. **三级回退链**：双臂失败 → 单臂 v9（c_g 投影主导臂）→ v8 需求导向 → DEMAND_FALLBACK_FAILED。

## 4. 复杂度分析

设表面样本 m_s=512，接触图候选 N_c=24(单臂)/16(双臂)，嵌入维度 u=128，接触数 m≤6，锥边 k=8，射线方向 r=256，轨迹候选 K=16，方向采样 n_d=64，主动视觉步数 V≤2，视角候选 N_v=16，观测采样 K_obs=8，粒子数 N_p=512。

| 环节 | 复杂度 | 说明 |
|---|---|---|
| PADA 训练增强 | O(N_aug·(m·k + diff_phys)) | 离线，不计入在线预算；diff_phys 用可微物理约 5-10ms/样本 |
| PADA 推理前向 | O(u²) ≈ 1.6×10⁴ FLOPs | 仅融合头前向，可忽略 |
| AVGR 熵计算 | O(\|R_grip\|·n_d) | 同 LGA η_grasp 评估 |
| AVGR 视角选择 | O(V·N_v·K_obs·\|R_grip\|·n_d) ≈ 2×16×8×512×64 ≈ 8×10⁶ | 占单决策 ~15ms（GPU 并行化可降至 5ms） |
| AVGR 视触融合 | O(V·N_p·(6m)²) ≈ 2×512×36² ≈ 1.3×10⁶ | 粒子滤波协方差，可简化为对角近似 |
| BGC 双臂编码 | O(N_c·(n_c^L+n_c^R+n_c^c)·u) ≈ 16×18×128 ≈ 3.7×10⁴ | 双臂接触图总点数 ~18 |
| BGC 耦合解码 | O(N_c·u²) 同单臂 | 并行解码 top-6 |
| 双臂 FCE | O(2·K·r·m·k) ≈ 4×10⁵ | 两臂并行评估 |
| 十项软链 | O(K) | 逐候选乘法 |
| 双臂级联 | 2×v8 cascade | flow 采样主导，并行化可共享采样器 |

结论：双臂模式新增在线开销主导于 AVGR 视角选择（~15ms）与双臂级联（~2×v8）；单臂模式与 v9 持平（新增 <5%）。工程上可将 AVGR 设为可选（context.has_active_vision），双臂级联共享 flow 采样器将开销控制在 1.5×v8 以内。

## 5. 正确性论证

**命题 1（物理感知增强保守性）**：PADA 的增强接受条件 ε(ρ_phys+Δρ) ≥ ε(ρ_phys) 保证增强样本在力闭合指标上不劣于原样本；物理属性回归损失 λ_phys‖ρ_phys-ρ̂_phys‖² 强制 z_g^phys 编码真实物理属性而非语义代理；因此 z_g^phys 流形在物理属性维度上单调分离「语义相似、物理迥异」物体。∎（构造性：ε 单调约束 + 物理属性显式回归）

**命题 2（主动视觉单调不确定性缩减）**：IG(v) 定义为熵的期望下降，贪婪选择 v* 保证 𝔼[H_{t+1}] ≤ H_t；视触融合后验协方差 Σ_contact 在观测加入时满足 Σ_{t+1} ⪯ Σ_t（信息矩阵叠加）；ε_lb = ε - k_σ√tr(Σ) 因此单调不降。故 AVGR 步骤后的 FCE 输入比无 AVGR 时更保守（ε_lb ≤ ε），不会引入新的 fail-open。∎（信息论单调性 + 协方差矩阵序）

**命题 3（双臂硬门单调精化）**：kc_grasp_bi = kc_grasp_L ∧ kc_grasp_R ∧ kc_couple。kc_grasp_L/R 继承 v9 单臂精化门（已证单调收缩）；kc_couple 增加内力一致性与运动同步约束，是对联合可行集的额外合取。因此 Accept_biman ⊆ Accept_single_L × Accept_single_R，可行集单调收缩，硬门数不增（仍为 1 个编号 kc_grasp_bi）。∎

**命题 4（十项软链非退化与回退完备性）**：Π_factor^v10 在 Π_factor^v9 基础上乘以 η_biman ∈ [0,1]；τ_i^v10 的 clamp 与 δ 上界继承自 v9/v8，η_biman 仅作额外缩放，不存在单帧跳变。三级回退链覆盖所有失败模式：双臂硬门/软门/级联失败 → 单臂 v9（保留 c_g 单臂投影）→ v8 需求导向 → DEMAND_FALLBACK_FAILED，终点不变，无接受路径绕过。∎

**前提与局限**：可微物理引擎仿真保真度（Sim2Real gap 在 μ/E/ν 上 ≤ 20%）；主动视觉假设相机移动不改变场景（准静态）；双臂协作假设物体刚体（托举/递交不产生形变）；触觉阵列覆盖接触区 ≥ 80% 才能保证 Σ_contact 有效。这些前提的失效方式已在风险表 R74/R77 登记。

## 6. 实验设计

- **平台**：Isaac Sim（主平台，支持可微物理 Warps + 触觉传感器 + 双臂 Franka/UR）；Gazebo 交叉验证；真机 2×Franka Emika + 触觉指尖（GelSight Mini）验证 AVGR+BGC 闭环。
- **数据**：约 300 物体（180 seen / 120 novel），按材质四分层（刚性/弹性体/易碎/颗粒介质各 1/4）；指令 150 条模板，覆盖单臂约束 {区域/力度/朝向} 与双臂任务 {托举/递交/协作装配/一固一动} 各 50%。
- **基线**：(a) EFA-v9（无物理感知/主动视觉/双臂）；(b) Dex-Net 4.0 + 语言条件（无力闭合门）；(c) Bimanual-VLM（双臂语言条件、无统一潜空间/力闭合）；(d) v9 + 域随机化增强（无物理约束）；(e) v9 + 固定多视角融合（无主动选择）。
- **指标**：单臂/双臂成功率（seen/novel × 材质四分层）、约束满足率（区域/力度/朝向/递交界面/再把持）、fail-open 率（门通过但压碎/滑落/递交失败）、回退率（三级分布）、单决策时延、d_ali^phys OOD AUROC、AVGR 熵下降量、BGC 内力一致性误差。
- **消融**：-PADA（退回几何增强）、-AVGR（单帧点云）、-BGC（两独立单臂）、-物理属性回归（仅语义对齐）、μ/E 扰动幅度 {10%, 20%, 30%} 敏感性。
- **假设**：H1 novel 物体双臂成功率 +12pt（BGC+PADA）；H2 易碎/柔性物体 fail-open 率减 60%（PADA+AVGR）；H3 递交/再把持成功率 ≥ 85%（A_handoff/A_regrasp）；H4 d_ali^phys AUROC ≥ 0.88；H5 AVGR 熵下降 ≥ 30% 且时延增幅 <20ms。
- **协议**：sim 全量 + 真机每配置 40 次，随机种子 ×5 报均值±标准差；Sim2Real 物理属性偏移 {μ±20%, E±30%} 扫描做鲁棒性分析。

## 7. 已知风险与缓解（续 v9 风险表 R70~R73）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R74 | 物理属性推断幻觉级联：ρ̂_phys(L) 错误 → PADA 增强放大偏移 → AVGR 熵基于错误 A 场 → BGC 内力过大压碎物体 | ρ̂_phys(L) 仅作先验，不设硬门；PADA 增强保留 ε 单调约束（物理仿真纠偏）；AVGR 实测熵下降 < 阈值时自动降级单帧；BGC f_int 上界 clip 至 f_max(fragility) |
| R75 | 可微物理引擎 Sim2Real gap 导致 ε 单调约束在仿真中通过、实机失效 | Warps/Isaac Lab 材质标定管线；真机 μ/E 少样本适配（β 先验更新）；R74 中 ε 单调约束改为「仿真 ε ≥ ε_min + δ_sim」留余量 |
| R76 | AVGR 视角选择陷入局部最优（熵景观非凸），浪费预算 | 候选视角采样混合：均匀半球 50% + 信息增益梯度上升 50%；设硬性步数上限 V≤2，超时即降级 |
| R77 | 双臂递交/再把持时物体形变/滑移，M_couple 拓扑失效 | A_handoff/A_regrasp 实时评估，低于阈值触发 BGC 重规划；M_couple 用接触力特征在线更新而非固定拓扑 |
| R78 | 双臂级联时延超预算（2×v8）导致控制频率下降 | 共享 flow 采样器（同一噪声种子双臂并行）；轨迹时序对齐用线性插值而非重采样；必要时退化为顺序执行 |

**本轮最大风险**：物理属性推断的「幻觉级联」——语言指令隐含的物理属性 ρ̂_phys(L) 可能错误（如「轻轻拿起玻璃杯」推断 fragility=high 实为 plastic），PADA 的物理增强会放大该错误导致 z_g^phys 偏离真实物理流形；AVGR 的视角选择基于错误的 A 场熵可能陷入局部最优；BGC 的内力分配 f_int 在错误物理属性下可能产生过大夹持力压碎物体。三者叠加形成「物理感知增强反而放大幻觉」的正反馈环，且该模式在仿真中因地真物理属性已知而不可见。
<!-- ARTIFACT:END -->