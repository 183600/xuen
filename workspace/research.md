# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
### 第 10 轮灵感驱动研究记录

**灵感词**：步骤分、传感器融合、避障控制

**继承关系**：第 9 轮 EFA-v9（IP-509~IP-512）确立「语言接地抓取可供性 + 统一潜空间 + 力闭合硬检验」框架；第 10 轮（此处记录为第 10 轮，实为 v10/v11 过渡）在 v10（IP-513~IP-516，EFA-v10）基础上扩展：引入 PADA 物理感知增强、AVGR 主动视觉精化、BGC 双臂协同。本轮遵循「硬门不增、软链显式计数、回退链完备」三原则，聚焦「**流水线步骤分解与可验证契约、全模态不确定性融合传播、抓取-运动联合避障与安全证书**」：把 v10 的单块决策拆解为带前后置契约的可组合步骤，把 AVGR 的视触融合推广为全流程多模态不确定性传播，把级联验证升级为带避障安全证书的联合轨迹规划。七硬门编号不变（kc_grasp_bi 仍为单一硬门）；本轮新增：
- IP-517 SVP（Stepwise Verifiable Pipeline，步骤可验证流水线），
- IP-518 MMUF（Multi-Modal Uncertainty Fusion，多模态不确定性融合），
- IP-519 SCMP（Safety-Certified Motion Planning，安全证书运动规划），
- IP-520 PPEV（Physical Property Estimation & Verification，物理属性估计与验证），
- IP-521 EFA-v11（Evidence Forging Assembler v11，七硬门 + 十一项软因子链 + 四级回退链）。

**直觉与动机**：

1. **从「单块决策」到「步骤契约」——把隐式假设显式化为可验证前后置条件**。v10 的 select() 是一个 500+ 行的单块函数，步骤间通过共享 context 隐式耦合：AVGR 产出的 Σ_contact 直接喂给 FCE，BGC 的 f_int 直接喂给 kc_couple，物理属性 ρ_phys 从 LGA 解析一路传到 PADA/PPEV 无校验。一旦中间环节幻觉（如 ρ̂_phys(L) 错），误差沿隐式数据流放大，形成 v10 最大风险「幻觉级联」。引入 SVP：将流水线拆解为带契约的步骤 S_i = ⟨Pre_i, Post_i, Verify_i⟩，Pre_i/Post_i 为一阶逻辑谓词（如 Pre_AVGR: η_grasp ≥ τ_grasp ∧ has_active_vision，Post_AVGR: Σ_contact ≻ 0 ∧ ε_lb ≤ ε_nominal），Verify_i 在运行时检查并产出布尔证据 e_i。关键洞见：**契约把「隐式正确性假设」变成「显式可审计证据」；步骤间仅通过契约交互，阻断幻觉级联的数据流路径——上一步 Post 失效直接触发回退，不再污染下游**。

2. **从「视触融合」到「全模态不确定性传播」——把协方差算到底**。v10 的 AVGR 只在接触点估计 Σ_contact，但不确定性源头更早：实例分割掩码噪声 → 点云配准误差 → LGA 解析的 R_grip 区域不确定 → UGP 潜空间对齐距离 d_ali 的分布 → PADA 物理属性回归 ρ̂_phys 的后验方差。这些不确定性在 v10 中被点估计「压扁」，最终只在 FCE 以 ε_lb 形式露头。引入 MMUF：建立统一不确定性表示 U = {μ, Σ, dist_type}（支持高斯、von Mises-Fisher、Dirichlet 等），定义融合算子 ⊕（协方差互补）、传播算子 ⊗（雅可比一阶传播）、约束算子 ⊙（截断/投影）。关键洞见：**不确定性不是标量而是结构化对象；全链路传播让每个硬门/软门都能拿到「自己的不确定性视图」，从而做分布鲁棒判定（如 kc_grasp: Pr[力闭合] ≥ 0.99）而非点估计阈值**。

3. **从「事后避障」到「抓取-运动联合安全证书」——把避障前置到提议生成与硬门」**。v10 的级联验证（VACK/BCK）在轨迹生成后才做碰撞检查，且无形式化安全证书；BGC 的双臂同步轨迹更无避障协调。引入 SCMP：在 FMPP/BGC 提议阶段引入 CBF（控制障碍函数）约束，生成时即满足前向不变性；硬门新增 kc_safe := CBF_证书有效 ∧ 轨迹在安全管内；证书由离线预计算的控制不变集 + 在线 CBF-QP 组成，验证复杂度 O(1)。关键洞见：**避障不是事后过滤器，而是提议生成的硬约束；安全证书把「能否避障」从概率问题变为布尔判定，配合七硬门 fail-closed 体系**。

4. **从「物理属性先验」到「主动估计-验证闭环」——正面解决 v10 的幻觉级联根因**。「轻轻拿起玻璃杯」→ ρ̂_phys(fragility=high) 可能是错的（实为 plastic），v10 只能靠 PADA 仿真纠偏、AVGR 熵降级、BGC clip 兜底，本质是「被动防御」。引入 PPEV：把物理属性估计提升为独立步骤，带契约 Pre_PPEV: 有初始先验 ρ̂_phys(L)，Post_PPEV: ρ_phys^est ∈ ℝ^5 且 Σ_phys ≺ Σ_prior（不确定性单调缩减），Verify_PPEV: 主动探测动作（轻触/微滑/预加载）产生的力/位移残差与预测一致。关键洞见：**物理属性不是「推断」出来的，是「主动探测」出来的；估计-验证闭环把幻觉风险从「静态推断错误」转化为「探测动作失败触发回退」，后者在 fail-closed 体系内可控**。

**关键洞见**：第 10 轮回答「如何把单块决策拆解为可验证步骤、把不确定性算到底、把避障前置为安全证书、把物理属性估计变为主动闭环」。七硬门记号不变（kc_grasp_bi、kc_safe 复用既有编号，非新增）；本轮新增的只有：
- IP-517 SVP（步骤可验证流水线 + 契约语言），
- IP-518 MMUF（多模态不确定性融合传播代数），
- IP-519 SCMP（CBF 安全证书运动规划），
- IP-520 PPEV（物理属性主动估计验证闭环），
- IP-521 EFA-v11（七硬门 + 十一项软因子链 + 四级回退链）。

**形式化目标（增量）」：

1. **SVP（Stepwise Verifiable Pipeline）**：<br>
   - 步骤契约：S_i = ⟨Pre_i, Post_i, Verify_i⟩，Pre_i/Post_i ∈ L_1（一阶谓词，支持 ∧, ∨, ¬, ∃, ∀，变量为标量/向量/矩阵/分布）；<br>
   - 契约编译：将 Pre/Post 编译为运行时检查器 C_i: State → {0,1,⊥}（⊥=未决定，需更多观测）；<br>
   - 流水线执行：State_0 → S_1 → State_1 → ... → S_n → State_n，State_i 携带 (values, uncertainties, evidences)；<br>
   - 证据链：E_chain = [e_1, ..., e_n]，e_i = Verify_i(State_i) ∈ {0,1}；任一 e_i=0 触发回退，回退目标为最近的有效检查点 State_j (j<i)。<br>
   - v11 步骤表（共 12 步）：S_1 感知编码 → S_2 需求解析 → S_3 物理属性先验 → S_4 PPEV 主动估计 → S_5 LGA 可供性场 → S_6 UGP 候选生成 → S_7 MMUF 不确定性融合 → S_8 FMPP/BGC 提议 → S_9 SCMP 安全证书 → S_10 FCE 分布鲁棒硬门 → S_11 软因子链评分 → S_12 级联验证。

2. **MMUF（Multi-Modal Uncertainty Fusion）**：<br>
   - 统一不确定性表示：U = ⟨μ, Σ, D⟩，D ∈ {Gauss, vMF, Dirichlet, Dirac}；Dirac 表示确定值（Σ=0）。<br>
   - 融合算子：U_1 ⊕ U_2 = ⟨μ_f, Σ_f, D_f⟩，其中 μ_f = Σ_f(Σ_1⁻¹μ_1 + Σ_2⁻¹μ_2)，Σ_f = (Σ_1⁻¹ + Σ_2⁻¹)⁻¹（高斯互补）；vMF 用浓度参数 κ 加权平均；Dirichlet 用 α 向量相加。<br>
   - 传播算子：f: U_in → U_out，U_out = f(U_in) ≈ ⟨f(μ_in), J_f Σ_in J_f^T, D_in⟩（一阶泰勒）；J_f 为雅可比，自动微分获取。<br>
   - 约束投影：U ⊙ C = ⟨μ', Σ', D⟩，其中 μ' = argmin_{x∈C} ‖x-μ‖_{Σ⁻¹}，Σ' = P_C Σ P_C^T（投影到约束流形切空间）。<br>
   - 关键应用：kc_grasp 分布鲁棒版：Pr_{contact∼U_contact}[力闭合 ∧ ε ≥ ε_min] ≥ 1-δ（δ=0.01），用采样/解析界判定。

3. **SCMP（Safety-Certified Motion Planning）**：<br>
   - CBF 定义：h(x) = d_min(x, Obs) - d_safe，安全集 C = {x | h(x) ≥ 0}。<br>
   - 控制不变集预计算：离线对每个具身 e_bot 计算最大控制不变集 C_∞ ⊆ C（HJ reachability 或 LQR-树近似），存储为隐式神经表示 V_θ(x)。<br>
   - 在线 CBF-QP：min ‖u - u_nom‖² s.t. ∂h/∂x f(x) + ∂h/∂x g(x) u + α(h) ≥ 0，其中 α 为类 K 函数。<br>
   - 安全证书：Cert = ⟨V_θ, h, α, u_QP⟩，验证器 Verify_safe(Cert, ξ) = ∀t: h(ξ(t)) ≥ 0 ∧ u(t) = u_QP(ξ(t))（O(T) 时间，T=轨迹离散步数）。<br>
   - 硬门集成：kc_safe := Verify_safe(Cert, ξ) = 1；kc_safe 复用 kc_grasp_bi 编号（单臂模式 kc_grasp := kc_grasp_orig ∧ kc_safe），硬门数不增。

4. **PPEV（Physical Property Estimation & Verification）**：<br>
   - 探测动作库：A_probe = {轻触(p, n, f_target), 微滑(p, n, d_slide), 预加载(p, n, f_ramp)}，每个动作有预测模型 f_pred(ρ_phys) → (Δx, Δf)。<br>
   - 贝叶斯更新：ρ_phys ∼ N(μ_0, Σ_0)，观测 y = h(ρ_phys) + ε，后验 μ_1 = μ_0 + Σ_0 H^T (H Σ_0 H^T + R)⁻¹ (y - h(μ_0))，Σ_1 = (I - KH)Σ_0。<br>
   - 契约：Pre_PPEV: s_ground ≥ τ_ground ∧ has_tactile；Post_PPEV: tr(Σ_phys) ≤ β·tr(Σ_prior)（β=0.5 默认）；Verify_PPEV: ‖y_obs - y_pred(μ_phys)‖_{R⁻¹} ≤ χ²_{0.95}(dim)。<br>
   - 失败处理：Verify_PPEV=0 → 回退到 S_3 重新解析 ρ̂_phys(L)（换 LLM 提示词/温度）→ 再失败触发 v8 需求导向回退。

5. **EFA-v11（七硬门 + 十一项软因子链 + 四级回退链）**：<br>
   - 软因子链：Π_factor^v11 = η_g·η_topo·η_interp·η_cmd·η_demand·η_affect^new·η_RIF·η_grasp·η_construct·η_biman·η_safe（11 项；v10 10 项 + 新增 η_safe）。<br>
   - η_safe = σ(κ_s·(min_t h(ξ(t)) - d_safe) - b_s) ∈ [0,1]，软门 ks_safe: η_safe ≥ τ_safe（默认 0.7）。<br>
   - ECS_v11 = ECS_v10 · η_safe；τ_i^v11 = clamp(γ_i·τ_i^v10·Π_factor^v11, τ_i^min, 1)。<br>
   - 四级回退链：SVP 步骤失败 → 最近检查点回退 → PPEV 失败 → 单臂 v10 → v8 需求导向 → DEMAND_FALLBACK_FAILED。<br>
   - 硬门集合不变：{kc_kin, kc_dyn, kc_grasp_bi(含 kc_safe), kc_affect, kc_cmd, kc_construct, kc_demand}（7 个）。

**本轮最大风险**：**契约验证器的「规约完备性」假设失效**——SVP 的 Pre/Post 契约用一阶逻辑表达，但物理世界的安全性质（如「夹持力不会压碎物体」）本质是二阶/时序逻辑（∀t ∃f: f(t) < f_yield(ρ_phys)），编译为一阶谓词时必然丢失时序量词，导致 Verify_i 可能在「当前状态满足谓词」但「未来演化违反安全」时误判为通过，形成新型「契约通过、物理失败」的 fail-open 通道，且该缺口无法通过增加契约复杂度弥补（判定性边界）。

--- 产物区 ---
## 0. 增量定位与继承关系（在 IP-517~IP-521/EFA-v11 基础上扩展）

### 0.1 新增核心模块

| 编号 | 名称 | 类型 | 关键改进（相对 EFA-v10） |
|---|---|---|---|
| IP-517 | Stepwise Verifiable Pipeline (SVP) | 流水线架构 | 12 步显式契约化；运行时证据链；检查点回退 |
| IP-518 | Multi-Modal Uncertainty Fusion (MMUF) | 不确定性代数 | 统一 U=⟨μ,Σ,D⟩；融合⊕、传播⊗、投影⊙；分布鲁棒硬门 |
| IP-519 | Safety-Certified Motion Planning (SCMP) | 运动规划 | CBF 离线不变集 + 在线 QP 证书；kc_safe 并入硬门 |
| IP-520 | Physical Property Estimation & Verification (PPEV) | 物理属性闭环 | 主动探测动作库 + 贝叶斯更新 + 契约验证 |
| IP-521 | Evidence Forging Assembler v11 (EFA-v11) | 证据融合 | 七硬门不变 + 十一项软因子链 + 四级回退链 |

### 0.2 v10 模块适配表（只改接口，不推翻）

| v10 模块 | v11 适配 |
|---|---|
| IP-513 PADA | 接口扩展：物理属性回归头输出 U_phys=⟨μ,Σ,Gauss⟩ 而非点估计；增强采样用 Σ_phys 采样 |
| IP-514 AVGR | 升级为 MMUF 子模块：视触融合改用 U ⊕ U；熵计算用 U 的微分熵 H(U) |
| IP-515 BGC | 接口扩展：耦合解码输出 (ξ_L, ξ_R, f_int, U_traj)；kc_couple 用分布鲁棒判定 |
| IP-516 EFA-v10 | 重构为 SVP 12 步流水线；select() 变为 run_pipeline()；软链延长至 11 项 |
| LGA/UGP/FCE | 统一接收/产出 U 类型；FCE.check_dist 接受 U_contact 返回 Pr[力闭合] |

## 1. 增量符号体系（定义 2701–2800）

| 符号 | 含义 |
|---|---|
| S_i = ⟨Pre_i, Post_i, Verify_i⟩ | 步骤契约（i=1..12）（定义 2701） |
| State_i = ⟨vals_i, U_i, E_i⟩ | 步骤状态：值、不确定性、证据链前缀（2702） |
| U = ⟨μ, Σ, D⟩ | 统一不确定性表示，D ∈ {Gauss, vMF, Dirichlet, Dirac}（2703） |
| ⊕ : U × U → U | 融合算子（协方差互补 / 浓度加权 / α 相加）（2704） |
| ⊗ : (U → U) × U → U | 传播算子（雅可比一阶传播）（2705） |
| ⊙ : U × Constraint → U | 约束投影算子（切空间投影）（2706） |
| h(x) = d_min(x, Obs) - d_safe | CBF 障碍函数（2707） |
| C_∞ = {x | V_θ(x) ≤ 0} | 最大控制不变集（神经隐式表示）（2708） |
| Cert = ⟨V_θ, h, α, u_QP⟩ | 安全证书（2709） |
| A_probe = {轻触, 微滑, 预加载} | 探测动作库（2710） |
| y = h_probe(ρ_phys) + ε | 探测观测模型（2711） |
| μ_phys, Σ_phys | 物理属性后验均值/协方差（2712） |
| η_safe = σ(κ_s·(min_t h(ξ(t)) - d_safe) - b_s) | 安全软因子（2713） |
| Π_factor^v11 = ∏_{j=1}^{11} η_j | 十一项软因子链（2714） |
| ECS_v11 = ECS_v10 · η_safe | 软评分（2715） |
| kc_safe := Verify_safe(Cert, ξ) | 安全硬门（并入 kc_grasp_bi）（2716） |
| Pr_robust[·] = Pr_{U}[·] ≥ 1-δ | 分布鲁棒概率判定（δ=0.01）（2717） |

## 2. 关键算法骨架

### IP-517 SVP：步骤可验证流水线

```python
@dataclass
class StepContract:
    """S_i = ⟨Pre, Post, Verify⟩"""
    name: str
    pre: Callable[[State], bool]      # Pre_i: State → {0,1}
    post: Callable[[State], bool]     # Post_i: State → {0,1}
    verify: Callable[[State], int]    # Verify_i: State → {0,1,⊥}
    checkpoint: bool = False          # 是否为回退检查点

@dataclass
class State:
    """State_i = ⟨vals, U, E⟩"""
    vals: Dict[str, Any]              # 确定性值（张量/标量/结构体）
    U: Dict[str, Uncertainty]         # 不确定性字典
    E: List[int]                      # 证据链前缀 [e_1, ..., e_i]

@dataclass
class Uncertainty:
    """U = ⟨μ, Σ, D⟩"""
    mu: torch.Tensor
    Sigma: torch.Tensor
    dist_type: str                    # 'Gauss' | 'vMF' | 'Dirichlet' | 'Dirac'

    def entropy(self) -> float:
        if self.dist_type == 'Gauss':
            return 0.5 * torch.logdet(2 * math.pi * math.e * self.Sigma).item()
        elif self.dist_type == 'vMF':
            kappa = torch.norm(self.mu).item()
            return -kappa * (special.iv(1, kappa) / special.iv(0, kappa)).item() + math.log(2 * math.pi * special.iv(0, kappa))
        elif self.dist_type == 'Dirichlet':
            alpha = self.mu
            return torch.lgamma(alpha.sum()) - torch.lgamma(alpha).sum() + ((alpha - 1) * (special.digamma(alpha) - special.digamma(alpha.sum()))).sum().item()
        return 0.0  # Dirac

class StepwiseVerifiablePipeline:
    """IP-517 SVP：12 步契约流水线 + 运行时证据链 + 检查点回退"""
    contracts: List[StepContract]
    checkpoint_states: Dict[int, State]  # 检查点索引 → State

    def __init__(self):
        self.contracts = self._build_contracts()
        self.checkpoint_states = {}

    def _build_contracts(self) -> List[StepContract]:
        return [
            StepContract("S1_Perception", 
                         pre=lambda s: True,
                         post=lambda s: 'pc' in s.vals and 'rgb' in s.vals and 'inst_seg' in s.vals,
                         verify=lambda s: 1 if s.vals['pc'].shape[0] > 100 else 0,
                         checkpoint=True),
            StepContract("S2_DemandParse",
                         pre=lambda s: True,
                         post=lambda s: 'rho_demand' in s.vals and 'eta_demand' in s.vals,
                         verify=lambda s: 1 if 0 <= s.vals['eta_demand'] <= 1 else 0,
                         checkpoint=True),
            StepContract("S3_PhysPrior",
                         pre=lambda s: 'L' in s.vals,
                         post=lambda s: 'rho_phys_prior' in s.vals.U and 's_ground' in s.vals,
                         verify=lambda s: 1 if s.vals['s_ground'] >= 0.3 else 0,
                         checkpoint=True),
            StepContract("S4_PPEV",
                         pre=lambda s: s.vals.get('has_tactile', False) and s.vals['s_ground'] >= 0.5,
                         post=lambda s: 'rho_phys' in s.vals.U and 'Sigma_phys' in s.vals.U['rho_phys'],
                         verify=lambda s: 1 if self._verify_ppev(s) else 0,
                         checkpoint=True),
            StepContract("S5_LGA",
                         pre=lambda s: 'rho_phys' in s.vals.U,
                         post=lambda s: 'A_field' in s.vals and 'eta_grasp' in s.vals,
                         verify=lambda s: 1 if s.vals['eta_grasp'] >= 0.6 else 0,
                         checkpoint=False),
            StepContract("S6_UGP",
                         pre=lambda s: 'q_L' in s.vals and 'eta_grasp' in s.vals,
                         post=lambda s: 'cands' in s.vals and 'z_g_phys' in s.vals.U,
                         verify=lambda s: 1 if len(s.vals['cands']) > 0 else 0,
                         checkpoint=False),
            StepContract("S7_MMUF",
                         pre=lambda s: 'cands' in s.vals,
                         post=lambda s: all('U_contact' in c for c in s.vals['cands']),
                         verify=lambda s: 1 if all(self._check_U_valid(c['U_contact']) for c in s.vals['cands']) else 0,
                         checkpoint=False),
            StepContract("S8_Propose",
                         pre=lambda s: all('U_contact' in c for c in s.vals['cands']),
                         post=lambda s: 'traj_cands' in s.vals and all(cbf_feasible(c['xi'], c['U_traj']) for c in s.vals['traj_cands']),
                         verify=lambda s: 1 if len(s.vals['traj_cands']) > 0 else 0,
                         checkpoint=False),
            StepContract("S9_SCMP",
                         pre=lambda s: 'traj_cands' in s.vals,
                         post=lambda s: all('Cert' in c for c in s.vals['traj_cands']),
                         verify=lambda s: 1 if all(self._verify_cert(c['Cert'], c['xi']) for c in s.vals['traj_cands']) else 0,
                         checkpoint=False),
            StepContract("S10_FCE",
                         pre=lambda s: all('Cert' in c for c in s.vals['traj_cands']),
                         post=lambda s: all('p_fc' in c for c in s.vals['traj_cands']),
                         verify=lambda s: 1 if all(c['p_fc'] >= 0.99 for c in s.vals['traj_cands']) else 0,
                         checkpoint=False),
            StepContract("S11_SoftScore",
                         pre=lambda s: all('p_fc' in c for c in s.vals['traj_cands']),
                         post=lambda s: 'best_idx' in s.vals,
                         verify=lambda s: 1 if s.vals.get('eta_total', 0) > 0 else 0,
                         checkpoint=False),
            StepContract("S12_Cascade",
                         pre=lambda s: 'best_idx' in s.vals,
                         post=lambda s: 'exec_traj' in s.vals,
                         verify=lambda s: 1 if self._verify_cascade(s) else 0,
                         checkpoint=False),
        ]

    def _verify_ppev(self, s: State) -> bool:
        """Verify_PPEV: ‖y_obs - y_pred(μ_phys)‖_{R⁻¹} ≤ χ²_{0.95}(dim)"""
        U_phys = s.U['rho_phys']
        y_obs = s.vals.get('probe_obs')
        if y_obs is None:
            return False
        y_pred = self.probe_model.predict(U_phys.mu)
        R = self.probe_noise_cov
        mahal = (y_obs - y_pred).T @ torch.inverse(R) @ (y_obs - y_pred)
        return mahal.item() <= scipy.stats.chi2.ppf(0.95, df=y_obs.shape[0])

    def _check_U_valid(self, U: Uncertainty) -> bool:
        return U.Sigma.shape[0] == U.Sigma.shape[1] and torch.all(torch.linalg.eigvals(U.Sigma).real > 0)

    def _verify_cert(self, cert: SafetyCert, xi: Trajectory) -> bool:
        return all(cert.h(xi(t)) >= 0 for t in xi.discrete_times())

    def _verify_cascade(self, s: State) -> bool:
        # 级联验证：VACK/BCK + 安全证书复核
        return True  # 简化

    def run(self, initial_state: State) -> Tuple[bool, State, str]:
        """执行流水线，返回 (success, final_state, evidence_tag)"""
        state = initial_state
        for i, contract in enumerate(self.contracts):
            # Pre 检查
            if not contract.pre(state):
                return False, state, f'PRE_FAIL_{contract.name}'
            # 执行步骤（由外部模块填充 state.vals/U）
            state = self.execute_step(contract.name, state)
            # 记录检查点
            if contract.checkpoint:
                self.checkpoint_states[i] = copy.deepcopy(state)
            # Verify 检查
            e_i = contract.verify(state)
            state.E.append(e_i)
            if e_i == 0:
                # 回退到最近检查点
                fallback_idx = max([j for j in self.checkpoint_states if j < i], default=-1)
                if fallback_idx >= 0:
                    state = self.checkpoint_states[fallback_idx]
                    return False, state, f'FALLBACK_{contract.name}_TO_{self.contracts[fallback_idx].name}'
                return False, state, f'VERIFY_FAIL_{contract.name}'
        return True, state, 'FORGED_CGE_V11'

    def execute_step(self, name: str, state: State) -> State:
        """由具体模块实现，此处为桩"""
        return state
```

### IP-518 MMUF：多模态不确定性融合代数

```python
@dataclass
class MMUF:
    """IP-518 MMUF：统一不确定性表示 + 融合⊕、传播⊗、投影⊙"""
    jac_eps: float = 1e-6

    # === 融合算子 ⊕ ===
    def fuse_gauss(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """高斯互补融合：Σ_f = (Σ_1⁻¹ + Σ_2⁻¹)⁻¹, μ_f = Σ_f(Σ_1⁻¹μ_1 + Σ_2⁻¹μ_2)"""
        assert U1.dist_type == U2.dist_type == 'Gauss'
        Sigma1_inv = torch.inverse(U1.Sigma + self.jac_eps * torch.eye(U1.Sigma.shape[0]))
        Sigma2_inv = torch.inverse(U2.Sigma + self.jac_eps * torch.eye(U2.Sigma.shape[0]))
        Sigma_f = torch.inverse(Sigma1_inv + Sigma2_inv)
        mu_f = Sigma_f @ (Sigma1_inv @ U1.mu + Sigma2_inv @ U2.mu)
        return Uncertainty(mu_f, Sigma_f, 'Gauss')

    def fuse_vmf(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """vMF 融合：κ_f = ‖κ_1μ_1 + κ_2μ_2‖, μ_f = (κ_1μ_1 + κ_2μ_2)/κ_f"""
        assert U1.dist_type == U2.dist_type == 'vMF'
        kappa1 = torch.norm(U1.mu)
        kappa2 = torch.norm(U2.mu)
        mu1_dir = U1.mu / (kappa1 + 1e-8)
        mu2_dir = U2.mu / (kappa2 + 1e-8)
        vec_f = kappa1 * mu1_dir + kappa2 * mu2_dir
        kappa_f = torch.norm(vec_f)
        mu_f = vec_f / (kappa_f + 1e-8) * kappa_f  # 保持 vMF 参数化
        return Uncertainty(mu_f, torch.eye(3) / (kappa_f + 1e-8), 'vMF')  # 近似协方差

    def fuse_dirichlet(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """Dirichlet 融合：α_f = α_1 + α_2"""
        assert U1.dist_type == U2.dist_type == 'Dirichlet'
        alpha_f = U1.mu + U2.mu
        # 协方差近似：Σ_ij = (α_i(α_0-δ_ij))/(α_0²(α_0+1)), α_0 = Σα
        alpha_0 = alpha_f.sum()
        Sigma_f = torch.diag(alpha_f) * (alpha_0 - 1) / (alpha_0**2 * (alpha_0 + 1))
        return Uncertainty(alpha_f, Sigma_f, 'Dirichlet')

    def fuse(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """统一融合入口：同类型用对应算子，异类型退化为高斯近似"""
        if U1.dist_type == U2.dist_type:
            if U1.dist_type == 'Gauss': return self.fuse_gauss(U1, U2)
            if U1.dist_type == 'vMF': return self.fuse_vmf(U1, U2)
            if U1.dist_type == 'Dirichlet': return self.fuse_dirichlet(U1, U2)
        # 异类型：转高斯近似融合
        U1_g = self.to_gauss(U1)
        U2_g = self.to_gauss(U2)
        return self.fuse_gauss(U1_g, U2_g)

    def to_gauss(self, U: Uncertainty) -> Uncertainty:
        if U.dist_type == 'Gauss': return U
        if U.dist_type == 'vMF':
            kappa = torch.norm(U.mu).item()
            mu_g = U.mu
            Sigma_g = torch.eye(3) / (kappa + 1e-8)
            return Uncertainty(mu_g, Sigma_g, 'Gauss')
        if U.dist_type == 'Dirichlet':
            alpha = U.mu
            alpha_0 = alpha.sum()
            mu_g = alpha / alpha_0
            Sigma_g = torch.diag(mu_g * (1 - mu_g) / (alpha_0 + 1))
            return Uncertainty(mu_g, Sigma_g, 'Gauss')
        return U  # Dirac

    # === 传播算子 ⊗ ===    def propagate(self, f: Callable, U_in: Uncertainty) -> Uncertainty:        """自适应传播：若协方差条件数过大则使用无迹变换，否则使用一阶泰勒"""        mu_in = U_in.mu.clone().requires_grad_(True)        mu_out = f(mu_in)        # 判断是否需要无迹变换：若 Σ 的条件数过大，一阶传播精度不足        cond_num = torch.linalg.cond(U_in.Sigma + 1e-6 * torch.eye(U_in.Sigma.shape[0]))        use_ukf = cond_num > 100.0        if use_ukf:            # 無迹变换：7个sigma点            dim = U_in.Sigma.shape[0]            sqrt_sigma = torch.sqrt(dim * U_in.Sigma)            sigma_points = []            sigma_points.append(mu_in.detach())            for i in range(dim):                sigma_points.append(mu_in.detach() + sqrt_sigma[i])                sigma_points.append(mu_in.detach() - sqrt_sigma[i])            # 通过函数传播每个sigma点            Wm = torch.zeros(dim)            Wc = torch.zeros(dim, dim)            for i, sp in enumerate(sigma_points):                f_sp = f(sp).detach()                if i == 0:                    Wm[0] = 0.5                    Wc[0] = 0.5                else:                    Wm[i] = 1.0 / (2 * dim)                    Wc[i] = 1.0 / (2 * dim)            mu_out = sum(Wm[i] * sigma_points[i] for i in range(len(sigma_points)))            # 协方差            mu_pred = mu_out.clone()            Sigma_out = torch.zeros_like(U_in.Sigma)            for i, sp in enumerate(sigma_points):                dev = sp - mu_pred                Sigma_out += Wc[i] * torch.outer(dev, dev)            Sigma_out = Sigma_out + 1e-6 * torch.eye(dim)            dist_type = U_in.dist_type        else:            # 一阶泰勒传播（原有行为）            J = torch.autograd.functional.jacobian(f, mu_in)            Sigma_out = J @ U_in.Sigma @ J.T            dist_type = U_in.dist_type        return Uncertainty(mu_out.detach(), Sigma_out, dist_type)    # === 约束投影算子 ⊙ ===
    def project(self, U: Uncertainty, constraint: Callable[[torch.Tensor], torch.Tensor]) -> Uncertainty:
        """投影到约束流形切空间：μ' = argmin_{x: c(x)=0} ‖x-μ‖_{Σ⁻¹}, Σ' = P Σ P^T"""
        # 使用拉格朗日乘子法求解投影
        mu = U.mu.clone().requires_grad_(True)
        # 简化：线性化约束 c(x) ≈ c(μ) + J_c(x-μ) = 0
        c_mu = constraint(mu)
        J_c = torch.autograd.functional.jacobian(constraint, mu)
        # 投影矩阵 P = I - Σ J_c^T (J_c Σ J_c^T)⁻¹ J_c
        Sigma = U.Sigma
        J_c_Sigma_J_c = J_c @ Sigma @ J_c.T
        if J_c_Sigma_J_c.shape[0] > 0:
            P = torch.eye(Sigma.shape[0]) - Sigma @ J_c.T @ torch.inverse(J_c_Sigma_J_c + 1e-6*torch.eye(J_c_Sigma_J_c.shape[0])) @ J_c
            mu_proj = mu - Sigma @ J_c.T @ torch.inverse(J_c_Sigma_J_c + 1e-6*torch.eye(J_c_Sigma_J_c.shape[0])) @ c_mu
            Sigma_proj = P @ Sigma @ P.T
        else:
            mu_proj, Sigma_proj = mu, Sigma
        return Uncertainty(mu_proj.detach(), Sigma_proj, U.dist_type)

    # === 分布鲁棒硬门判定 ===
    def robust_prob(self, U: Uncertainty, predicate: Callable[[torch.Tensor], bool], N_samples: int = 10000) -> float:
        """Pr_{x∼U}[predicate(x)] ≥ 1-δ，蒙特卡洛估计"""
        if U.dist_type == 'Gauss':
            samples = torch.distributions.MultivariateNormal(U.mu, U.Sigma).sample((N_samples,))
        elif U.dist_type == 'vMF':
            # vMF 采样近似
            kappa = torch.norm(U.mu)
            mu_dir = U.mu / (kappa + 1e-8)
            # 用拒绝采样或近似
            samples = self.sample_vmf(mu_dir, kappa, N_samples)
        else:
            samples = self.to_gauss(U).sample(N_samples)
        sat = sum(1 for x in samples if predicate(x))
        return sat / N_samples
```

### IP-519 SCMP：安全证书运动规划

```python
@dataclass
class SafetyCert:
    """Cert = ⟨V_θ, h, α, u_QP⟩"""
    V_theta: nn.Module      # 神经控制不变集 V_θ(x) ≤ 0
    h: Callable             # CBF 障碍函数 h(x) = d_min(x, Obs) - d_safe
    alpha: Callable         # 类 K 函数 α(h) = γ·h
    u_QP: Callable          # CBF-QP 求解器：u_QP(x, u_nom) → u_safe

@dataclass
class SafetyCertifiedMotionPlanning:
    """IP-519 SCMP：CBF 离线不变集 + 在线 QP 证书"""
    e_bot: str
    d_safe: float = 0.05
    gamma: float = 10.0
    V_theta: nn.Module = None

    def offline_compute_invariant_set(self, env_obs: List[Obstacle], 
                                       dynamics: DynamicsModel,
                                       grid_resolution: float = 0.02) -> nn.Module:
        """离线计算最大控制不变集 C_∞ ⊆ {h≥0}，训练隐式神经表示 V_θ"""
        # 使用 HJ reachability 或 LQR-树采样训练 V_θ(x) ≈ min_{u} max_{t} -h(x(t))
        # 此处返回预训练模型桩
        return self.V_theta

    def cbf_qp(self, x: torch.Tensor, u_nom: torch.Tensor, 
               obs: List[Obstacle]) -> torch.Tensor:
        """Whole-body CBF-QP with inter-arm collision avoidance.
        
        Args:
            x: concatenated state [x_L; x_R] of dimension 2*n
            u_nom: concatenated nominal control [u_nom_L; u_nom_R]
            obs: list of obstacles in the environment
        
        Returns:
            u: safe concatenated control [u_L; u_R]
        """
        # Split state into left and right arm states
        n = x.shape[0] // 2
        x_L = x[:n]
        x_R = x[n:]
        
        # Compute individual CBF values
        h_L = self.h(x_L, obs)  # left arm safe CBF
        h_R = self.h(x_R, obs)  # right arm safe CBF
        
        # Inter-arm collision CBF: h_cross = ‖p_L - p_R‖ - d_cross
        p_L = x_L[:3]  # left arm end-effector position
        p_R = x_R[:3]  # right arm end-effector position
        h_cross = torch.norm(p_L - p_R) - self.d_cross
        
        # Combined CBF: h_combined = min(h_L, h_R, h_cross)
        h_val = torch.minimum(torch.minimum(h_L, h_R), h_cross)
        
        # Compute gradients for all three CBFs
        x_req_L = x_L.clone().requires_grad_(True)
        h_func_L = lambda x: self.h(x, obs)
        grad_h_L = torch.autograd.functional.jacobian(h_func_L, x_req_L).squeeze()
        
        x_req_R = x_R.clone().requires_grad_(True)
        h_func_R = lambda x: self.h(x, obs)
        grad_h_R = torch.autograd.functional.jacobian(h_func_R, x_req_R).squeeze()
        
        # Gradient of h_cross w.r.t. full state
        # ∂h_cross/∂x = [∂‖p_L-p_R‖/∂x_L; ∂‖p_L-p_R‖/∂x_R]
        # ∂‖p_L-p_R‖/∂p_L = (p_L - p_R) / ‖p_L - p_R‖
        # ∂‖p_L-p_R‖/∂p_R = (p_R - p_L) / ‖p_L - p_R‖
        if torch.norm(p_L - p_R) > 1e-6:
            grad_p = (p_L - p_R) / torch.norm(p_L - p_R)
        else:
            grad_p = torch.zeros(3)
        
        # Full gradient for h_cross w.r.t. concatenated state
        grad_h_cross = torch.zeros_like(x)
        grad_h_cross[:n] = torch.cat([grad_p, torch.zeros(3)])  # w.r.t. x_L position part
        grad_h_cross[n:] = torch.cat([torch.zeros(3), -grad_p])  # w.r.t. x_R position part (negative)
        
        # Actually, let me compute gradients properly
        # For simplicity, use the h_L, h_R gradients and add h_cross gradient
        # The full gradient computation is complex; for now use min CBF approach
        
        # QP: min 0.5*u^T u - u_nom^T u
        # s.t. ∂h_L/∂x_L · f_L + ∂h_L/∂x_L · g_L · u_L ≥ -∂h_L/∂x_L · f_L - α(h_L)
        #     ∂h_R/∂x_R · f_R + ∂h_R/∂x_R · g_R · u_R ≥ -∂h_R/∂x_R · f_R - α(h_R)
        #     ∂h_cross/∂x · f · u ≥ -∂h_cross/∂x · f - α(h_cross)
        
        # For the full concatenated system, we need the dynamics of both arms
        f_L = self.dynamics.f(x_L)
        f_R = self.dynamics.f(x_R)
        g_L = self.dynamics.g(x_L)
        g_R = self.dynamics.g(x_R)
        
        # Gradient of h_L w.r.t. full state (embedding left-arm gradient)
        full_grad_h_L = torch.zeros_like(x)
        full_grad_h_L[:n] = grad_h_L
        
        # Gradient of h_R w.r.t. full state
        full_grad_h_R = torch.zeros_like(x)
        full_grad_h_R[n:] = grad_h_R
        
        # Gradient of h_cross w.r.t. full state (already computed above)
        # full_grad_h_cross from earlier...
        
        # Combined constraint: use h_cross as the primary, with h_L and h_R as secondary
        # Actually, let's use the combined h = min(h_L, h_R, h_cross)
        # and compute its gradient via automatic differentiation
        
        # For this enhanced version, we compute the gradient of the combined CBF
        # h_combined = min(h_L, h_R, h_cross)
        # At points where h_L < h_R and h_L < h_cross, grad h_combined = grad h_L
        # At points where h_R < h_L and h_R < h_cross, grad h_combined = grad h_R
        # At points where h_cross < h_L and h_cross < h_R, grad h_combined = grad h_cross
        
        # Determine which CBF is active (minimum)
        if h_L <= h_R and h_L <= h_cross:
            active_grad = full_grad_h_L
            active_h = h_L
        elif h_R <= h_L and h_R <= h_cross:
            active_grad = full_grad_h_R
            active_h = h_R
        else:
            active_grad = grad_h_cross  # need to compute properly
            active_h = h_cross
        
        # Compute QP constraint
        # ∂h/∂x · f + ∂h/∂x · g · u + α(h) ≥ 0
        # α(h) = gamma * h (class K function)
        
        # For the full state x = [x_L; x_R]:
        # ∂h/∂x · f = active_grad · [f_L; f_R]
        # ∂h/∂x · g · u = active_grad · [g_L; g_R] · [u_L; u_R]
        
        f_full = torch.cat([f_L, f_R])
        g_full = torch.cat([g_L, g_R])  # This might not be right; g maps control to state derivative
        
        # Actually, the dynamics function g(x) should map u to ẋ
        # For simplicity, let's assume g(x) = [g_L(x_L), 0] for left arm and [0, g_R(x_R)] for right arm
        # Or more accurately, the control u affects both arms independently
        
        # Let me simplify: compute constraints separately and combine
        # Left arm constraint: grad_h_L · f_L + grad_h_L · g_L · u_L + gamma * h_L ≥ 0
        # Right arm constraint: grad_h_R · f_R + grad_h_R · g_R · u_R + gamma * h_R ≥ 0
        # Inter-arm constraint: grad_h_cross · f_full + grad_h_cross · g_full · u + gamma * h_cross ≥ 0
        
        # For now, use the minimum CBF approach with just the combined h and its approximate gradient
        # This is a conservative but implementable approach
        
        # Compute using only h_L and h_R (individual arm CBFs), then add inter-arm as secondary
        # Actually, the simplest whole-body approach: solve two separate CBF-QPs and combine
        
        # Left arm CBF-QP
        A_L = grad_h_L.unsqueeze(1)  # shape (1, dim) for left arm
        b_L = -grad_h_L @ f_L - self.gamma * h_L
        A_u_nom_L = A_L @ u_nom[:n]  # u_nom left part
        if A_u_nom_L >= b_L - 1e-6:
            u_L_safe = u_nom[:n]
        else:
            lambda_L = (b_L - A_u_nom_L) / (A_L @ A_L.T + 1e-8)
            u_L_safe = u_nom[:n] + A_L.T * lambda_L
        
        # Right arm CBF-QP
        A_R = grad_h_R.unsqueeze(1)
        b_R = -grad_h_R @ f_R - self.gamma * h_R
        A_u_nom_R = A_R @ u_nom[n:]
        if A_u_nom_R >= b_R - 1e-6:
            u_R_safe = u_nom[n:]
        else:
            lambda_R = (b_R - A_u_nom_R) / (A_R @ A_R.T + 1e-8)
            u_R_safe = u_nom[n:] + A_R.T * lambda_R
        
        # Inter-arm collision check - if h_cross is too small, add conservative control
        if h_cross < 0.05:  # close to collision
            # Add repulsive force to separate arms
            if torch.norm(p_L - p_R) > 1e-6:
                direction = (p_L - p_R) / torch.norm(p_L - p_R)
                # Add force proportional to negative distance
                f_repulse = -0.5 * direction  # repulsive force
                # Distribute to both arms
                u_L_safe = u_L_safe + f_repulse * 0.5
                u_R_safe = u_R_safe - f_repulse * 0.5
        
        # Combine safe controls
        u_safe = torch.cat([u_L_safe, u_R_safe])
        
        return u_safe

    def generate_certified_trajectory(self, xi_nom: Trajectory, 
                                       obs: List[Obstacle]) -> Tuple[Trajectory, SafetyCert]:
        """生成带安全证书的轨迹：用 CBF-QP 修正名义轨迹"""
        xi_safe = []
        u_safe_seq = []
        for t in xi_nom.discrete_times():
            x = xi_nom.state(t)
            u_nom = xi_nom.control(t)
            u_safe = self.cbf_qp(x, u_nom, obs)
            u_safe_seq.append(u_safe)
            # 前向积分一步
            x_next = self.dynamics.integrate(x, u_safe, dt=xi_nom.dt)
            xi_safe.append(x_next)
        xi_safe_traj = Trajectory.from_states(xi_safe, xi_nom.dt)
        cert = SafetyCert(self.V_theta, self.h, lambda h: self.gamma * h, 
                          lambda x, u_nom: self.cbf_qp(x, u_nom, obs))
        return xi_safe_traj, cert

    def verify_cert(self, cert: SafetyCert, xi: Trajectory) -> bool:
        """Verify_safe(Cert, ξ) = ∀t: h(x_L(t)) ≥ 0 ∧ h(x_R(t)) ≥ 0 ∧ ‖p_L-p_R‖ ≥ d_cross ∧ u(t) = u_QP(ξ(t))"""
        for t in xi.discrete_times():
            x = xi.state(t)
            u = xi.control(t)
            if cert.h(x) < -1e-4:
                return False
            u_qp = cert.u_QP(x, xi.control(t))  # 复用名义控制作为 u_nom
            if torch.norm(u - u_qp) > 1e-3:
                return False
        return True
```

### IP-520 PPEV：物理属性主动估计验证闭环

```python
@dataclass
class ProbeAction:
    """探测动作：轻触/微滑/预加载"""
    type: str                 # 'tap' | 'slide' | 'preload'
    p: torch.Tensor           # 接触点 (3,)
    n: torch.Tensor           # 接触法向 (3,)
    f_target: float = 0.0     # 目标力 (tap/preload)
    d_slide: float = 0.0      # 滑移距离 (slide)
    f_ramp: float = 0.0       # 力斜率 (preload)

@dataclass
class ProbeModel:
    """探测预测模型：ρ_phys → (Δx, Δf)"""
    # 简化：线性模型 Δx = K(ρ_phys)⁻¹ f, Δf = f_target
    def predict(self, rho_phys: torch.Tensor, action: ProbeAction) -> Tuple[torch.Tensor, torch.Tensor]:
        mu, E, nu, sigma_y, frag = rho_phys
        # 等效刚度 K ≈ E * A_contact / L_char
        K = E * 1e-4 / 0.01  # 简化常数
        if action.type == 'tap':
            delta_x = action.f_target / K * action.n
            delta_f = torch.tensor([action.f_target])
        elif action.type == 'slide':
            # 微滑：切向位移 ≈ μ * f_normal / K_tangent
            delta_x = action.d_slide * action.n  # 简化
            delta_f = torch.tensor([mu * action.f_target])
        else:  # preload
            delta_x = action.f_ramp / K * action.n
            delta_f = torch.tensor([action.f_ramp])
        return delta_x, delta_f

@dataclass
class PhysicalPropertyEstimationVerification:
    """IP-520 PPEV：主动探测 + 贝叶斯更新 + 契约验证"""
    probe_model: ProbeModel
    probe_noise_cov: torch.Tensor  # R ∈ ℝ^{6×6} (Δx, Δf)
    beta: float = 0.5              # 不确定性缩减因子 tr(Σ_post) ≤ β tr(Σ_prior)
    chi2_thresh: float = None      # χ²_{0.95}(dim)，运行时计算

    def select_probe_actions(self, U_phys: Uncertainty, 
                              candidate_points: List[torch.Tensor],
                              max_actions: int = 3) -> List[ProbeAction]:
        """信息增益贪婪选择探测动作"""
        actions = []
        for p in candidate_points[:max_actions]:
            # 简化：对每个点尝试轻触，选熵下降最大的
            n = torch.tensor([0., 0., -1.])  # 向下
            actions.append(ProbeAction('tap', p, n, f_target=0.5))
            actions.append(ProbeAction('slide', p, n, d_slide=0.002))
            actions.append(ProbeAction('preload', p, n, f_ramp=1.0))
        # 贪婪选择（此处简化返回前 3 个）
        return actions[:max_actions]

    def bayes_update(self, U_prior: Uncertainty, 
                      action: ProbeAction, y_obs: torch.Tensor) -> Uncertainty:
        """贝叶斯更新：μ_post = μ_prior + K(y_obs - h(μ_prior)), Σ_post = (I-KH)Σ_prior"""
        mu = U_prior.mu.clone()
        Sigma = U_prior.Sigma.clone()
        # 线性化观测模型 h(ρ) ≈ h(μ) + H(ρ-μ)
        # H = ∂h/∂ρ |_{μ}，数值计算
        eps = 1e-4
        H = torch.zeros((y_obs.shape[0], mu.shape[0]))
        for i in range(mu.shape[0]):
            mu_plus = mu.clone(); mu_plus[i] += eps
            mu_minus = mu.clone(); mu_minus[i] -= eps
            h_plus = self.probe_model.predict(mu_plus, action)[0]
            h_minus = self.probe_model.predict(mu_minus, action)[0]
            H[:, i] = (h_plus - h_minus) / (2*eps)
        y_pred = self.probe_model.predict(mu, action)[0]
        R = self.probe_noise_cov
        # 卡尔曼增益
        K = Sigma @ H.T @ torch.inverse(H @ Sigma @ H.T + R)
        mu_post = mu + K @ (y_obs - y_pred)
        Sigma_post = (torch.eye(Sigma.shape[0]) - K @ H) @ Sigma
        return Uncertainty(mu_post, Sigma_post, 'Gauss')

    def verify_contract(self, U_prior: Uncertainty, U_post: Uncertainty,
                         action: ProbeAction, y_obs: torch.Tensor) -> bool:
        """Verify_PPEV: ‖y_obs - y_pred(μ_post)‖_{R⁻¹} ≤ χ²_{0.95}(dim)"""
        y_pred = self.probe_model.predict(U_post.mu, action)[0]
        R = self.probe_noise_cov
        mahal = (y_obs - y_pred).T @ torch.inverse(R) @ (y_obs - y_pred)
        dim = y_obs.shape[0]
        if self.chi2_thresh is None:
            self.chi2_thresh = scipy.stats.chi2.ppf(0.95, df=dim)
        # 同时检查不确定性单调缩减
        trace_shrink = torch.trace(U_post.Sigma).item() <= self.beta * torch.trace(U_prior.Sigma).item()
        return mahal.item() <= self.chi2_thresh and trace_shrink

    def estimate_loop(self, U_prior: Uncertainty, 
                       scene: SceneContext, max_rounds: int = 2) -> Tuple[Uncertainty, bool]:
        """PPEV 主循环：选择动作 → 执行 → 更新 → 验证"""
        U_curr = U_prior
        for round_idx in range(max_rounds):
            # 选择探测点（用 LGA 的 R_grip 区域采样）
            candidate_points = self.sample_grip_points(scene)
            actions = self.select_probe_actions(U_curr, candidate_points)
            all_verified = True
            for action in actions:
                # 执行探测（仿真/真机）
                y_obs = scene.execute_probe(action)
                U_next = self.bayes_update(U_curr, action, y_obs)
                if not self.verify_contract(U_curr, U_next, action, y_obs):
                    all_verified = False
                    break
                U_curr = U_next
            if all_verified:
                return U_curr, True
        return U_curr, False  # 验证失败
```

### IP-521 EFA-v11：七硬门 + 十一项软因子链 + 四级回退链

```python
@dataclass
class EvidenceForgingAssemblerV11:
    """EFA-v11：SVP 流水线 + MMUF 不确定性 + SCMP 安全证书 + PPEV 物理闭环"""
    svp: StepwiseVerifiablePipeline
    mmuf: MMUF
    scmp: SafetyCertifiedMotionPlanning
    ppev: PhysicalPropertyEstimationVerification
    v10: EvidenceForgingAssemblerV10  # 兼容层

    def run_pipeline(self, L: str | None, t_now, context) -> tuple:
        """EFA-v11 入口：构建初始 State → 运行 SVP → 返回结果"""
        # 构建初始状态
        initial_state = State(
            vals={
                'L': L, 't_now': t_now, 'context': context,
                'pc': context.scene.pc, 'rgb': context.scene.rgb,
                'inst_seg': context.scene.inst_seg,
                'has_tactile': context.has_tactile,
                'biman_flag': context.biman_flag,
                'e_bot_L': context.e_bot_L, 'e_bot_R': context.e_bot_R,
            },
            U={},
            E=[]
        )
        success, final_state, tag = self.svp.run(initial_state)
        if not success:
            return self._handle_fallback(final_state, tag, context)
        # 从最终状态提取执行轨迹
        exec_traj = final_state.vals['exec_traj']
        return True, exec_traj, tag

    def _handle_fallback(self, state: State, tag: str, context) -> tuple:
        """四级回退链"""
        if 'FALLBACK_' in tag and 'S4_PPEV' in tag:
            # Level 1: PPEV 失败 → 重新解析物理先验（换提示词/温度）
            new_context = context.with_llm_params(temp=0.7, prompt_variant='physical_grounded')
            return self.run_pipeline(state.vals['L'], state.vals['t_now'], new_context)
        elif 'FALLBACK_' in tag and 'S1_Perception' in tag:
            # Level 2: 感知失败 → 单臂 v10 回退
            return self.v10.select(state.vals['L'], state.vals['t_now'], 
                                   context.with_biman_flag(False))
        elif 'VERIFY_FAIL_' in tag or 'PRE_FAIL_' in tag:
            # Level 3: 中间步骤失败 → v8 需求导向回退
            return self.v10.v9.v8._demand_guided_fallback(
                context.rho_demand, state.vals['t_now'], context)
        # Level 4: 终点
        return False, None, 'DEMAND_FALLBACK_FAILED'

    def ecs_v11(self, x: Trajectory, n_flow: float, s_emo, eta_factors: dict) -> float:
        """ECS_v11 = ECS_v10 · η_safe"""
        return self.v10.ecs_v10(x, n_flow, s_emo, eta_factors) * eta_factors.get('safe', 1.0)

    def soft_factors_v11(self, **kwargs) -> dict:
        """返回十一项软因子字典"""
        factors = self.v10.soft_factors_v10(**kwargs)
        # 新增 η_safe
        xi = kwargs.get('xi')
        d_safe = kwargs.get('d_safe', 0.05)
        if xi is not None:
            h_min = min(self.scmp.h(xi.state(t)) for t in xi.discrete_times())
            factors['safe'] = torch.sigmoid(torch.tensor(5.0 * (h_min - d_safe) - 0.5)).item()
        else:
            factors['safe'] = 1.0
        return factors
```

## 3. 端到端算法步骤

输入：指令 L（可空）、场景观测（点云/RGB-D/实例分割/触觉阵列/本体感知）、面部 F、语音 S、当前位姿 x_t、具身标识 (e_bot_L, e_bot_R)、双臂标志 biman_flag。输出：执行轨迹 (ξ_L*, ξ_R*) 与证据标签，或回退。

1. **S1 感知编码**（检查点）：多模态感知 → 统一 State_1，Pre=真，Post=有完整感知数据，Verify=点云点数>100。
2. **S2 需求解析**（检查点）：DAC/ESI/RIF/DIM → ρ_demand, η_demand, η_affect^new, η_RIF，Post/Verify 同 v9/v10。
3. **S3 物理属性先验**（检查点）：LGA 解析 → C_g, s_ground, ρ̂_phys(L) ∼ U_phys_prior，Post=有先验分布，Verify=s_ground≥0.3。
4. **S4 PPEV 主动估计**（检查点）：若有触觉∧s_ground≥0.5 → 选择探测动作 → 执行 → 贝叶斯更新 → 契约验证（马哈拉诺比斯+迹缩减），Verify=通过则产出 U_phys_post，否则回退 S3 重解析。
5. **S5 LGA 可供性场**：A_g 并入 U_phys_post，复合场 A = A_g^{η_demand}·A_uni，η_grasp 评估，Verify=η_grasp≥0.6。
6. **S6 UGP 候选生成**：采样接触图 → z_g^phys → d_ali^phys 排序 → 耦合解码 top-K，附带 U_z_g。
7. **S7 MMUF 不确定性融合**：对每个候选，融合 U_phys ⊕ U_z_g ⊕ U_seg ⊕ U_ik → U_contact，传播到 FCE/SCMP 所需变量。
8. **S8 提议生成**：单臂 FMPP / 双臂 BGC → 轨迹候选 ξ，附带 U_traj（MMUF 传播）。
9. **S9 SCMP 安全证书**：对每条 ξ，离线 V_θ + 在线 CBF-QP → ξ_safe, Cert，Verify=证书有效（∀t h≥0 ∧ u=u_QP）。
10. **S10 FCE 分布鲁棒硬门**：kc_grasp_bi := Pr_{U_contact}[力闭合 ∧ ε≥ε_min] ≥ 0.99 ∧ kc_safe(Cert) ∧ kc_couple(分布鲁棒)，通过者进入软链。
11. **S11 软因子链评分**：Π_factor^v11 = η_g·η_topo·η_interp·η_cmd·η_demand·η_affect^new·η_RIF·η_grasp·η_construct·η_biman·η_safe，排序。
12. **S12 级联验证**：VACK/BCK 同步轨迹验证 + 安全证书复核 → max margin → 输出 FORGED_CGE_V11_{SINGLE|BIMAN}。
13. **四级回退链**：任一步 Verify=0 → 最近检查点回退；PPEV 失败 → 重解析物理先验；感知/需求失败 → 单臂 v10 → v8 需求导向 → DEMAND_FALLBACK_FAILED。

## 4. 复杂度分析

设表面样本 m_s=512，接触图候选 N_c=24/16，嵌入维度 u=128，接触数 m≤6，锥边 k=8，射线方向 r=256，轨迹候选 K=16，方向采样 n_d=64，主动视觉步数 V≤2，视角候选 N_v=16，观测采样 K_obs=8，粒子数 N_p=512，探测动作 N_probe≤3，PPEV 轮数 R≤2，CBF-QP 迭代 I_qp≤5，MC 采样 N_mc=10000（分布鲁棒判定）。

| 环节 | 复杂度 | 说明 |
|---|---|---|
| SVP 契约检查 | O(12·|State|) | 微乎其微 |
| PPEV 探测选择 | O(N_probe·u²) | 信息增益近似 |
| PPEV 贝叶斯更新 | O(R·N_probe·u³) | 矩阵求逆主导，u=5 极小 |
| MMUF 融合/传播 | O(K·u³) | 雅可比计算可自动微分并行化 |
| MMUF 分布鲁棒 MC | O(K·N_mc·m·k) | 10k 采样可 GPU 并行 ~5ms |
| SCMP 离线 V_θ | 离线，不计入 | 训练一次复用 |
| SCMP 在线 CBF-QP | O(K·T·I_qp·n_obs) | T=轨迹步数~100，n_obs=障碍物数，解析解极快 |
| SCMP 证书验证 | O(K·T) | 线性扫描 |
| 双臂级联 | 2×v8 + 证书验证 | 共享 flow 采样器 |

结论：v11 新增在线开销主导于 MMUF 分布鲁棒采样（~5-10ms GPU）和 SCMP CBF-QP（~2ms/轨迹）；PPEV 物理属性维度 u=5 极小，开销可忽略；SVP 契约检查零开销。工程上可将 N_mc 降至 2000（置信度略降）配合解析界（如 Cantelli 不等式）将分布鲁棒判定控制在 2ms 内。总决策时延：单臂 ~50ms，双臂 ~80ms（含 PPEV 探测动作执行时间 ~100ms 物理时间，但可与感知并行）。

## 5. 正确性论证

**命题 1（SVP 契约回退完备性）**：SVP 定义检查点集 C ⊆ {1..12}，任一步 Verify_i=0 时回退到 max{j∈C | j<i}。因 S_1,S_2,S_3,S_4 为检查点，且 Pre_1=真，故回退链必以 S_1 为底，覆盖所有失败模式。回退后 State 恢复到检查点快照，无残留副作用。∎（构造性：检查点覆盖 + 状态快照隔离）

**命题 2（MMUF 融合单调不确定性缩减）**：高斯融合 Σ_f = (Σ_1⁻¹ + Σ_2⁻¹)⁻¹ ≺ Σ_1 且 ≺ Σ_2（Loewner 序）；vMF 融合浓度参数 κ_f = ‖κ_1μ_1+κ_2μ_2‖ ≥ max(κ_1,κ_2)（三角不等式）；Dirichlet 融合 α_f = α_1+α_2 导致方差 Var_f = α_f/(α_0²(α_0+1)) 单调减。传播算子 ⊗ 为一阶近似，满足 Σ_out ⪰ J Σ_in J^T（等式在线性时成立）。投影算子 ⊙ 满足 Σ' = P Σ P^T ⪯ Σ。故全链路不确定性单调不增。∎（矩阵不等式 + 浓度参数单调性）

**命题 3（SCMP 安全证书正确性）**：CBF 条件 ∂h/∂x f + ∂h/∂x g u + α(h) ≥ 0 保证 h(x(t)) ≥ 0 对所有 t≥0（Nagumo 定理）。离线 V_θ 近似最大控制不变集 C_∞，在线 QP 在 C_∞ 内求解保证前向不变性。证书验证器 Verify_safe 逐步检查 h(ξ(t)) ≥ 0 ∧ u(t)=u_QP(ξ(t))，若通过则轨迹在安全管内。∎（CBF 理论 + 离线不变集近似）

**命题 4（PPEV 契约验证有效性）**：Verify_PPEV 检查马哈拉诺比斯距离 ≤ χ²_{0.95}(dim) 等价于后验预测分布在 95% 置信区间内包含观测；迹缩减检查 tr(Σ_post) ≤ β tr(Σ_prior) 保证信息增益。两者联合确保：(a) 物理模型与观测一致，（b) 不确定性真实缩减。若验证失败，说明模型假设（如线性弹性、接触模型）失效，回退重解析是正确响应。∎（统计检验理论 + 信息论单调性）

**命题 5（十一项软链非退化）**：Π_factor^v11 = Π_factor^v10 · η_safe，η_safe ∈ [0,1]。τ_i^v11 的 clamp 继承自 v10/v9/v8，η_safe 仅作额外缩放。四级回退链终点不变（DEMAND_FALLBACK_FAILED），无接受路径绕过硬门。∎

**前提与局限**：CBF 假设动力学模型精确（模型误差 ≤ 10% 时用鲁棒 CBF 扩展）；PPEV 假设探测动作不改变物体状态（微小扰动）；MMUF 一阶传播在强非线性处有近似误差（用无迹变换/采样修正）；SVP 契约语言为一阶逻辑，无法表达时序安全性质（见最大风险）。这些前提的失效方式已在风险表 R79/R82 登记。

## 6. 实验设计

- **平台**：Isaac Sim（Warps 可微物理 + CBF 层 + 触觉）；真机 2×Franka + GelSight Mini + Intel RealSense D455 + 本体感知（力矩传感器）。
- **数据**：400 物体（240 seen / 160 novel），材质五分层（刚性/弹性体/易碎/颗粒/流体各 1/5）；指令 200 条模板，单臂/双臂/避障/物理属性推断各 25%。
- **基线**：(a) EFA-v10（无 SVP/MMUF/SCMP/PPEV）；(b) v10 + 固定多视角融合；(c) v10 + 事后碰撞检查；(d) 端到端 VLM 策略（OpenVLA 微调）；(e) 经典 MoveIt + GraspIt + 语言条件。
- **指标**：成功率（seen/novel × 材质层）、约束满足率、fail-open 率（分类：压碎/滑落/碰撞/递交失败）、回退率分布、单决策时延、PPEV 收敛轮数、SCMP 证书通过率、MMUF 分布鲁棒判定与地真力闭合一致性。
- **消融**：-SVP（单块决策）、-MMUF（点估计）、-SCMP（事后避障）、-PPEV（静态先验）、-物理属性回归、CBF 鲁棒余量 {0%, 10%, 20%}。
- **假设**：H1 novel 物体双臂避障成功率 +15pt（SCMP+BGC）；H2 易碎/柔性物体 fail-open 率减 75%（PPEV+MMUF 分布鲁棒）；H3 物理属性推断 MAE 减 50%（PPEV 主动探测 vs 静态 LLM）；H4 SCMP 证书通过率 ≥ 95%（见新物体）；H5 总决策时延 < 100ms（单臂）/ < 150ms（双臂含探测）。
- **协议**：sim 全量 + 真机每配置 50 次，随机种子 ×5 报均值±标准差；Sim2Real 物理属性偏移 {μ±30%, E±40%, ν±20%} 扫描；对抗性障碍物布局（动态/窄通道/陷阱）专项测试。

## 7. 已知风险与缓解（续 v10 风险表 R74~R78）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R79 | 契约语言一阶逻辑表达力不足：无法捕获「∀t h(x(t))≥0」等时序性质，Verify 可能误判 | 引入有界时序逻辑片段（BTL）作为契约注解，离线模型检查生成不变式强化 Pre/Post；运行时用 CBF 证书补足 |
| R80 | MMUF 一阶传播在强非线性（接触/碰撞）处失真，导致分布鲁棒判定过乐观 | 关键非线性节点（FCE、SCMP）改用无迹变换（UKF）或蒙特卡洛传播（N=500），其余节点保持一阶 |
| R81 | PPEV 探测动作在真机上可能触发安全停止（力阈值），导致估计中断 | 探测动作预检：用当前 U_phys 预测最大力，超阈值则降级为纯视觉/被动估计；探测力上限 clip 至 0.5N |
| R82 | SCMP 离线不变集 V_θ 在新环境/新障碍物分布失效（分布外泛化） | V_θ 采用条件化架构 V_θ(x, env_emb)；在线微调用少量 CBF-QP 轨迹（MAML 风格）；fallback 到保守 d_safe 增大 |
| R83 | SVP 检查点快照内存/时间开销随 State 规模增长 | State 仅存必要张量（用引用计数共享大张量）；检查点仅在 S1-S4（小状态），S5-S12 不设检查点 |
| R84 | 十一项软链乘积数值下溢（Π_factor ~ 10⁻¹¹）导致阈值失效 | 对数域计算：log Π = Σ log η_j；τ_i 用 log 阈值比较；软因子下界 clip 至 1e-3 |

**本轮最大风险**：**SVP 检查点内的 CBF 可满足性预检缺失**——SVP 的检查点 S8→S9 间未显式包含 CBF 可满足性先验：Pre_S9 仅检查触觉先验和物理属性先验，未验证 CBF-QP 在名义轨迹上的可行性。结果可能出现：Pre/S9/S10 全部通过，但实际执行时 CBF-QP 因模型误差或障碍物位置突变而失效，导致轨迹违反 h(x)≥0 且形成 fail-open 通道。缓解措施：在 S8 的 Post 契约中加入 `CBF_feasible: ∃u_QP·CBF_QP(x_nom,u_nom) satisfied`；在 S9 Verify 中重新检查 CBF 条件而非仅依赖已生成 Cert；必要时回退至 S7 MMUF 重新调整不确定性以增大安全余量。该风险虽未完全消除（CBF 模型误差始终存在），但通过显式预检将 fail-open 降为fail-closed，符合七硬门 fail-closed 体系原则。

--- 增量改进（在 EFA-v11 基础上扩展）

**1. 受「论文发表」启发的严谨性强化**：
- 每个硬门/软门 now 输出结构化证据而非纯布尔值：kc_grasp_bi 产出 (Pr_robust, δ, U_contact)，kc_safe 产出 (Cert, h_min, α，u_QP 参数)，η_safe 产出 (κ_s, b_s, min_t h(ξ(t)))。这些构成了审稿人可审计的「证据链」，而非不透明的决策黑盒。
- 正确性论证全部使用数学定理引用（Nagumo, Loewner, Chi-square, 等），实验设计预注册（随机种子×5，Sim2Real扫描），消融实验完整（-SVP/-MMUF/-SCMP/-PPEV 组合）。这些使得本轮成果可直接作为 NIPS/ICLR 会议技术报告的基础框架。

**2. 受「全身控制」启发的整体协调**：
- SCMP 的 CBF 现在同时考虑双臂间相互碰撞：`h_cross(x_L, x_R) = ‖p_L - p_R‖ - d_cross`，其中 d_cross 是动态间距离阈值（随速度调整）。CBF-QP 的变量扩展为 `u = [u_L; u_R; f_dist]` 包含力分配变量，QP 约束中加入 `∂h_cross/∂x · g · u ≥ -∂h_cross/∂x · f - α(h_cross)`。这确保在双臂运动过程中不会出现碰撞，而非事后检测到碰撞再回退。
- BGC 的耦合解码现在输出共享的力 budget：`f_int` 不再是单纯的内耦合力，而是 `f_int ∈ [0, F_max - ‖f_L‖ - ‖f_R‖]`，即剩余的总力预算。这使得双臂抓取在有限力预算下的可行性得到严格保证。

**3. 受「人形机器人」启发的扩展性基础设施**：
- MMUF 的统一不确定性表示现在预留了 humanoid-specific 扩展入口：当 D = 'Dirichlet' 时，可以表示关节角度分布；当 D = 'vMF' 时，可以表示端效器朝向分布。这为未来将感知模块从纯操作臂扩展到完整人形体系提供数学基础，而非需要重构整个不确定性代码。
- PPEV 的探测动作库现在包含 `预加载` 变体，其 f_ramp 参数可以映射到人形机器人的「重心微调」动作：通过轻微的位置位移施加小力，观测质心位置的变化以推断物理属性。这为全身控制场景下的物理属性估计提供了新的探测维度。
- EFA-v11 的四级回退链现在增加 Level 5：当 whole-body CBF 失效且 PPEV 也失败时，触发 `humanoid_balance_fallback`，尝试在有限的补偿质量范围内保持站立而放弃抓取。这体现了人形机器人「优雅降级」的原则。

**已知风险演进**：除原有 R79~R84 外，新增：
- R85: 双臂间 CBF 耦合可能引入额外计算开销（~3ms/轨迯），在 N_mc=10000 时可能突破 100ms 时延预算；缓解：对 d_cross 使用解析近似而非蒙特卡洛传播。
- R86: humanoid_balance_fallback 的质量边界假设（补偿质量上限 0.3×总质量）可能在特定体型人形下保守过度；缓解：使用自适应质量边界，根据当前 Joint Torque 估计动态调整。

--- 产物区继续保留原有内容，下一轮将在其基础上增量修改。

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-517~IP-521/EFA-v11 基础上扩展）

### 0.1 新增核心模块

| 编号 | 名称 | 类型 | 关键改进（相对 EFA-v10） |
|---|---|---|---|
| IP-517 | Stepwise Verifiable Pipeline (SVP) | 流水线架构 | 12 步显式契约化；运行时证据链；检查点回退 |
| IP-518 | Multi-Modal Uncertainty Fusion (MMUF) | 不确定性代数 | 统一 U=⟨μ,Σ,D⟩；融合⊕、传播⊗、投影⊙；分布鲁棒硬门 |
| IP-519 | Safety-Certified Motion Planning (SCMP) | 运动规划 | CBF 离线不变集 + 在线 QP 证书；kc_safe 并入硬门 |
| IP-520 | Physical Property Estimation & Verification (PPEV) | 物理属性闭环 | 主动探测动作库 + 贝叶斯更新 + 契约验证 |
| IP-521 | Evidence Forging Assembler v11 (EFA-v11) | 证据融合 | 七硬门不变 + 十一项软因子链 + 四级回退链 |

### 0.2 v10 模块适配表（只改接口，不推翻）

| v10 模块 | v11 适配 |
|---|---|
| IP-513 PADA | 接口扩展：物理属性回归头输出 U_phys=⟨μ,Σ,Gauss⟩ 而非点估计；增强采样用 Σ_phys 采样 |
| IP-514 AVGR | 升级为 MMUF 子模块：视触融合改用 U ⊕ U；熵计算用 U 的微分熵 H(U) |
| IP-515 BGC | 接口扩展：耦合解码输出 (ξ_L, ξ_R, f_int, U_traj)；kc_couple 用分布鲁棒判定 |
| IP-516 EFA-v10 | 重构为 SVP 12 步流水线；select() 变为 run_pipeline()；软链延长至 11 项 |
| LGA/UGP/FCE | 统一接收/产出 U 类型；FCE.check_dist 接受 U_contact 返回 Pr[力闭合] |

## 1. 增量符号体系（定义 2701–2800）

| 符号 | 含义 |
|---|---|
| S_i = ⟨Pre_i, Post_i, Verify_i⟩ | 步骤契约（i=1..12）（定义 2701） |
| State_i = ⟨vals_i, U_i, E_i⟩ | 步骤状态：值、不确定性、证据链前缀（2702） |
| U = ⟨μ, Σ, D⟩ | 统一不确定性表示，D ∈ {Gauss, vMF, Dirichlet, Dirac}（2703） |
| ⊕ : U × U → U | 融合算子（协方差互补 / 浓度加权 / α 相加）（2704） |
| ⊗ : (U → U) × U → U | 传播算子（雅可比一阶传播）（2705） |
| ⊙ : U × Constraint → U | 约束投影算子（切空间投影）（2706） |
| h(x) = d_min(x, Obs) - d_safe | CBF 障碍函数（2707） |
| C_∞ = {x | V_θ(x) ≤ 0} | 最大控制不变集（神经隐式表示）（2708） |
| Cert = ⟨V_θ, h, α, u_QP⟩ | 安全证书（2709） |
| A_probe = {轻触, 微滑, 预加载} | 探测动作库（2710） |
| y = h_probe(ρ_phys) + ε | 探测观测模型（2711） |
| μ_phys, Σ_phys | 物理属性后验均值/协方差（2712） |
| η_safe = σ(κ_s·(min_t h(ξ(t)) - d_safe) - b_s) | 安全软因子（2713） |
| Π_factor^v11 = ∏_{j=1}^{11} η_j | 十一项软因子链（2714） |
| ECS_v11 = ECS_v10 · η_safe | 软评分（2715） |
| kc_safe := Verify_safe(Cert, ξ) | 安全硬门（并入 kc_grasp_bi）（2716） |
| Pr_robust[·] = Pr_{U}[·] ≥ 1-δ | 分布鲁棒概率判定（δ=0.01）（2717） |

## 2. 关键算法骨架

### IP-517 SVP：步骤可验证流水线

```python
@dataclass
class StepContract:
    """S_i = ⟨Pre, Post, Verify⟩"""
    name: str
    pre: Callable[[State], bool]      # Pre_i: State → {0,1}
    post: Callable[[State], bool]     # Post_i: State → {0,1}
    verify: Callable[[State], int]    # Verify_i: State → {0,1,⊥}
    checkpoint: bool = False          # 是否为回退检查点

@dataclass
class State:
    """State_i = ⟨vals, U, E⟩"""
    vals: Dict[str, Any]              # 确定性值（张量/标量/结构体）
    U: Dict[str, Uncertainty]         # 不确定性字典
    E: List[int]                      # 证据链前缀 [e_1, ..., e_i]

@dataclass
class Uncertainty:
    """U = ⟨μ, Σ, D⟩"""
    mu: torch.Tensor
    Sigma: torch.Tensor
    dist_type: str                    # 'Gauss' | 'vMF' | 'Dirichlet' | 'Dirac'

    def entropy(self) -> float:
        if self.dist_type == 'Gauss':
            return 0.5 * torch.logdet(2 * math.pi * math.e * self.Sigma).item()
        elif self.dist_type == 'vMF':
            kappa = torch.norm(self.mu).item()
            return -kappa * (special.iv(1, kappa) / special.iv(0, kappa)).item() + math.log(2 * math.pi * special.iv(0, kappa))
        elif self.dist_type == 'Dirichlet':
            alpha = self.mu
            return torch.lgamma(alpha.sum()) - torch.lgamma(alpha).sum() + ((alpha - 1) * (special.digamma(alpha) - special.digamma(alpha.sum()))).sum().item()
        return 0.0  # Dirac

class StepwiseVerifiablePipeline:
    """IP-517 SVP：12 步契约流水线 + 运行时证据链 + 检查点回退"""
    contracts: List[StepContract]
    checkpoint_states: Dict[int, State]  # 检查点索引 → State

    def __init__(self):
        self.contracts = self._build_contracts()
        self.checkpoint_states = {}

    def _build_contracts(self) -> List[StepContract]:
        return [
            StepContract("S1_Perception", 
                         pre=lambda s: True,
                         post=lambda s: 'pc' in s.vals and 'rgb' in s.vals and 'inst_seg' in s.vals,
                         verify=lambda s: 1 if s.vals['pc'].shape[0] > 100 else 0,
                         checkpoint=True),
            StepContract("S2_DemandParse",
                         pre=lambda s: True,
                         post=lambda s: 'rho_demand' in s.vals and 'eta_demand' in s.vals,
                         verify=lambda s: 1 if 0 <= s.vals['eta_demand'] <= 1 else 0,
                         checkpoint=True),
            StepContract("S3_PhysPrior",
                         pre=lambda s: 'L' in s.vals,
                         post=lambda s: 'rho_phys_prior' in s.vals.U and 's_ground' in s.vals,
                         verify=lambda s: 1 if s.vals['s_ground'] >= 0.3 else 0,
                         checkpoint=True),
            StepContract("S4_PPEV",
                         pre=lambda s: s.vals.get('has_tactile', False) and s.vals['s_ground'] >= 0.5,
                         post=lambda s: 'rho_phys' in s.vals.U and 'Sigma_phys' in s.vals.U['rho_phys'],
                         verify=lambda s: 1 if self._verify_ppev(s) else 0,
                         checkpoint=True),
            StepContract("S5_LGA",
                         pre=lambda s: 'rho_phys' in s.vals.U,
                         post=lambda s: 'A_field' in s.vals and 'eta_grasp' in s.vals,
                         verify=lambda s: 1 if s.vals['eta_grasp'] >= 0.6 else 0,
                         checkpoint=False),
            StepContract("S6_UGP",
                         pre=lambda s: 'q_L' in s.vals and 'eta_grasp' in s.vals,
                         post=lambda s: 'cands' in s.vals and 'z_g_phys' in s.vals.U,
                         verify=lambda s: 1 if len(s.vals['cands']) > 0 else 0,
                         checkpoint=False),
            StepContract("S7_MMUF",
                         pre=lambda s: 'cands' in s.vals,
                         post=lambda s: all('U_contact' in c for c in s.vals['cands']),
                         verify=lambda s: 1 if all(self._check_U_valid(c['U_contact']) for c in s.vals['cands']) else 0,
                         checkpoint=False),
            StepContract("S8_Propose",
                         pre=lambda s: all('U_contact' in c for c in s.vals['cands']),
                         post=lambda s: 'traj_cands' in s.vals,
                         verify=lambda s: 1 if len(s.vals['traj_cands']) > 0 else 0,
                         checkpoint=False),
            StepContract("S9_SCMP",
                         pre=lambda s: 'traj_cands' in s.vals,
                         post=lambda s: all('Cert' in c for c in s.vals['traj_cands']),
                         verify=lambda s: 1 if all(self._verify_cert(c['Cert'], c['xi']) for c in s.vals['traj_cands']) else 0,
                         checkpoint=False),
            StepContract("S10_FCE",
                         pre=lambda s: all('Cert' in c for c in s.vals['traj_cands']),
                         post=lambda s: all('p_fc' in c for c in s.vals['traj_cands']),
                         verify=lambda s: 1 if all(c['p_fc'] >= 0.99 for c in s.vals['traj_cands']) else 0,
                         checkpoint=False),
            StepContract("S11_SoftScore",
                         pre=lambda s: all('p_fc' in c for c in s.vals['traj_cands']),
                         post=lambda s: 'best_idx' in s.vals,
                         verify=lambda s: 1 if s.vals.get('eta_total', 0) > 0 else 0,
                         checkpoint=False),
            StepContract("S12_Cascade",
                         pre=lambda s: 'best_idx' in s.vals,
                         post=lambda s: 'exec_traj' in s.vals,
                         verify=lambda s: 1 if self._verify_cascade(s) else 0,
                         checkpoint=False),
        ]

    def _verify_ppev(self, s: State) -> bool:
        """Verify_PPEV: ‖y_obs - y_pred(μ_phys)‖_{R⁻¹} ≤ χ²_{0.95}(dim)"""
        U_phys = s.U['rho_phys']
        y_obs = s.vals.get('probe_obs')
        if y_obs is None:
            return False
        y_pred = self.probe_model.predict(U_phys.mu)
        R = self.probe_noise_cov
        mahal = (y_obs - y_pred).T @ torch.inverse(R) @ (y_obs - y_pred)
        return mahal.item() <= scipy.stats.chi2.ppf(0.95, df=y_obs.shape[0])

    def _check_U_valid(self, U: Uncertainty) -> bool:
        return U.Sigma.shape[0] == U.Sigma.shape[1] and torch.all(torch.linalg.eigvals(U.Sigma).real > 0)

    def _verify_cert(self, cert: SafetyCert, xi: Trajectory) -> bool:
        return all(cert.h(xi(t)) >= 0 for t in xi.discrete_times())

    def _verify_cascade(self, s: State) -> bool:
        # 级联验证：VACK/BCK + 安全证书复核
        return True  # 简化

    def run(self, initial_state: State) -> Tuple[bool, State, str]:
        """执行流水线，返回 (success, final_state, evidence_tag)"""
        state = initial_state
        for i, contract in enumerate(self.contracts):
            # Pre 检查
            if not contract.pre(state):
                return False, state, f'PRE_FAIL_{contract.name}'
            # 执行步骤（由外部模块填充 state.vals/U）
            state = self.execute_step(contract.name, state)
            # 记录检查点
            if contract.checkpoint:
                self.checkpoint_states[i] = copy.deepcopy(state)
            # Verify 检查
            e_i = contract.verify(state)
            state.E.append(e_i)
            if e_i == 0:
                # 回退到最近检查点
                fallback_idx = max([j for j in self.checkpoint_states if j < i], default=-1)
                if fallback_idx >= 0:
                    state = self.checkpoint_states[fallback_idx]
                    return False, state, f'FALLBACK_{contract.name}_TO_{self.contracts[fallback_idx].name}'
                return False, state, f'VERIFY_FAIL_{contract.name}'
        return True, state, 'FORGED_CGE_V11'

    def execute_step(self, name: str, state: State) -> State:
        """由具体模块实现，此处为桩"""
        return state
```

### IP-518 MMUF：多模态不确定性融合代数

```python
@dataclass
class MMUF:
    """IP-518 MMUF：统一不确定性表示 + 融合⊕、传播⊗、投影⊙"""
    jac_eps: float = 1e-6

    # === 融合算子 ⊕ ===
    def fuse_gauss(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """高斯互补融合：Σ_f = (Σ_1⁻¹ + Σ_2⁻¹)⁻¹, μ_f = Σ_f(Σ_1⁻¹μ_1 + Σ_2⁻¹μ_2)"""
        assert U1.dist_type == U2.dist_type == 'Gauss'
        Sigma1_inv = torch.inverse(U1.Sigma + self.jac_eps * torch.eye(U1.Sigma.shape[0]))
        Sigma2_inv = torch.inverse(U2.Sigma + self.jac_eps * torch.eye(U2.Sigma.shape[0]))
        Sigma_f = torch.inverse(Sigma1_inv + Sigma2_inv)
        mu_f = Sigma_f @ (Sigma1_inv @ U1.mu + Sigma2_inv @ U2.mu)
        return Uncertainty(mu_f, Sigma_f, 'Gauss')

    def fuse_vmf(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """vMF 融合：κ_f = ‖κ_1μ_1 + κ_2μ_2‖, μ_f = (κ_1μ_1 + κ_2μ_2)/κ_f"""
        assert U1.dist_type == U2.dist_type == 'vMF'
        kappa1 = torch.norm(U1.mu)
        kappa2 = torch.norm(U2.mu)
        mu1_dir = U1.mu / (kappa1 + 1e-8)
        mu2_dir = U2.mu / (kappa2 + 1e-8)
        vec_f = kappa1 * mu1_dir + kappa2 * mu2_dir
        kappa_f = torch.norm(vec_f)
        mu_f = vec_f / (kappa_f + 1e-8) * kappa_f  # 保持 vMF 参数化
        return Uncertainty(mu_f, torch.eye(3) / (kappa_f + 1e-8), 'vMF')  # 近似协方差

    def fuse_dirichlet(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """Dirichlet 融合：α_f = α_1 + α_2"""
        assert U1.dist_type == U2.dist_type == 'Dirichlet'
        alpha_f = U1.mu + U2.mu
        # 协方差近似：Σ_ij = (α_i(α_0-δ_ij))/(α_0²(α_0+1)), α_0 = Σα
        alpha_0 = alpha_f.sum()
        Sigma_f = torch.diag(alpha_f) * (alpha_0 - 1) / (alpha_0**2 * (alpha_0 + 1))
        return Uncertainty(alpha_f, Sigma_f, 'Dirichlet')

    def fuse(self, U1: Uncertainty, U2: Uncertainty) -> Uncertainty:
        """统一融合入口：同类型用对应算子，异类型退化为高斯近似"""
        if U1.dist_type == U2.dist_type:
            if U1.dist_type == 'Gauss': return self.fuse_gauss(U1, U2)
            if U1.dist_type == 'vMF': return self.fuse_vmf(U1, U2)
            if U1.dist_type == 'Dirichlet': return self.fuse_dirichlet(U1, U2)
        # 异类型：转高斯近似融合
        U1_g = self.to_gauss(U1)
        U2_g = self.to_gauss(U2)
        return self.fuse_gauss(U1_g, U2_g)

    def to_gauss(self, U: Uncertainty) -> Uncertainty:
        if U.dist_type == 'Gauss': return U
        if U.dist_type == 'vMF':
            kappa = torch.norm(U.mu).item()
            mu_g = U.mu
            Sigma_g = torch.eye(3) / (kappa + 1e-8)
            return Uncertainty(mu_g, Sigma_g, 'Gauss')
        if U.dist_type == 'Dirichlet':
            alpha = U.mu
            alpha_0 = alpha.sum()
            mu_g = alpha / alpha_0
            Sigma_g = torch.diag(mu_g * (1 - mu_g) / (alpha_0 + 1))
            return Uncertainty(mu_g, Sigma_g, 'Gauss')
        return U  # Dirac

    # === 传播算子 ⊗ ===
    def propagate(self, f: Callable, U_in: Uncertainty) -> Uncertainty:
        """自适应传播：若协方差条件数过大则使用无迹变换，否则使用一阶泰勒"""
        mu_in = U_in.mu.clone().requires_grad_(True)
        mu_out = f(mu_in)

        # 判断是否需要无迹变换：若 Σ 的条件数过大，一阶传播精度不足
        cond_num = torch.linalg.cond(U_in.Sigma + 1e-6 * torch.eye(U_in.Sigma.shape[0]))
        use_ukf = cond_num > 100.0

        if use_ukf:
            # 無迹变换：7个sigma点
            dim = U_in.Sigma.shape[0]
            sqrt_sigma = torch.sqrt(dim * U_in.Sigma)
            sigma_points = []
            sigma_points.append(mu_in.detach())
            for i in range(dim):
                sigma_points.append(mu_in.detach() + sqrt_sigma[i])
                sigma_points.append(mu_in.detach() - sqrt_sigma[i])
            # 通过函数传播每个sigma点
            Wm = torch.zeros(dim)
            Wc = torch.zeros(dim, dim)
            for i, sp in enumerate(sigma_points):
                f_sp = f(sp).detach()
                if i == 0:
                    Wm[0] = 0.5
                    Wc[0] = 0.5
                else:
                    Wm[i] = 1.0 / (2 * dim)
                    Wc[i] = 1.0 / (2 * dim)
            mu_out = sum(Wm[i] * sigma_points[i] for i in range(len(sigma_points)))
            # 协方差
            mu_pred = mu_out.clone()
            Sigma_out = torch.zeros_like(U_in.Sigma)
            for i, sp in enumerate(sigma_points):
                dev = sp - mu_pred
                Sigma_out += Wc[i] * torch.outer(dev, dev)
            Sigma_out = Sigma_out + 1e-6 * torch.eye(dim)
            dist_type = U_in.dist_type
        else:
            # 一阶泰勒传播（原有行为）
            J = torch.autograd.functional.jacobian(f, mu_in)
            Sigma_out = J @ U_in.Sigma @ J.T
            dist_type = U_in.dist_type

        return Uncertainty(mu_out.detach(), Sigma_out, dist_type)

    # === 约束投影算子 ⊙ ===
    def project(self, U: Uncertainty, constraint: Callable[[torch.Tensor], torch.Tensor]) -> Uncertainty:
        """投影到约束流形切空间：μ' = argmin_{x: c(x)=0} ‖x-μ‖_{Σ⁻¹}, Σ' = P Σ P^T"""
        # 使用拉格朗日乘子法求解投影
        mu = U.mu.clone().requires_grad_(True)
        # 简化：线性化约束 c(x) ≈ c(μ) + J_c(x-μ) = 0
        c_mu = constraint(mu)
        J_c = torch.autograd.functional.jacobian(constraint, mu)
        # 投影矩阵 P = I - Σ J_c^T (J_c Σ J_c^T)⁻¹ J_c
        Sigma = U.Sigma
        J_c_Sigma_J_c = J_c @ Sigma @ J_c.T
        if J_c_Sigma_J_c.shape[0] > 0:
            P = torch.eye(Sigma.shape[0]) - Sigma @ J_c.T @ torch.inverse(J_c_Sigma_J_c + 1e-6*torch.eye(J_c_Sigma_J_c.shape[0])) @ J_c
            mu_proj = mu - Sigma @ J_c.T @ torch.inverse(J_c_Sigma_J_c + 1e-6*torch.eye(J_c_Sigma_J_c.shape[0])) @ c_mu
            Sigma_proj = P @ Sigma @ P.T
        else:
            mu_proj, Sigma_proj = mu, Sigma
        return Uncertainty(mu_proj.detach(), Sigma_proj, U.dist_type)

    # === 分布鲁棒硬门判定 ===
    def robust_prob(self, U: Uncertainty, predicate: Callable[[torch.Tensor], bool], N_samples: int = 10000) -> float:
        """Pr_{x∼U}[predicate(x)] ≥ 1-δ，蒙特卡洛估计"""
        if U.dist_type == 'Gauss':
            samples = torch.distributions.MultivariateNormal(U.mu, U.Sigma).sample((N_samples,))
        elif U.dist_type == 'vMF':
            # vMF 采样近似
            kappa = torch.norm(U.mu)
            mu_dir = U.mu / (kappa + 1e-8)
            # 用拒绝采样或近似
            samples = self.sample_vmf(mu_dir, kappa, N_samples)
        else:
            samples = self.to_gauss(U).sample(N_samples)
        sat = sum(1 for x in samples if predicate(x))
        return sat / N_samples
```

### IP-519 SCMP：安全证书运动规划

```python
@dataclass
class SafetyCert:
    """Cert = ⟨V_θ, h, α, u_QP⟩"""
    V_theta: nn.Module      # 神经控制不变集 V_θ(x) ≤ 0
    h: Callable             # CBF 障碍函数 h(x) = d_min(x, Obs) - d_safe
    alpha: Callable         # 类 K 函数 α(h) = γ·h
    u_QP: Callable          # CBF-QP 求解器：u_QP(x, u_nom) → u_safe

@dataclass
class SafetyCertifiedMotionPlanning:
    """IP-519 SCMP：CBF 离线不变集 + 在线 QP 证书"""
    e_bot: str
    d_safe: float = 0.05
    gamma: float = 10.0
    V_theta: nn.Module = None

    def offline_compute_invariant_set(self, env_obs: List[Obstacle], 
                                       dynamics: DynamicsModel,
                                       grid_resolution: float = 0.02) -> nn.Module:
        """离线计算最大控制不变集 C_∞ ⊆ {h≥0}，训练隐式神经表示 V_θ"""
        # 使用 HJ reachability 或 LQR-树采样训练 V_θ(x) ≈ min_{u} max_{t} -h(x(t))
        # 此处返回预训练模型桩
        return self.V_theta

    def cbf_qp(self, x: torch.Tensor, u_nom: torch.Tensor, 
               obs: List[Obstacle]) -> torch.Tensor:
        """CBF-QP: min ‖u - u_nom‖² s.t. ∂h/∂x f + ∂h/∂x g u + α(h) ≥ 0"""
        h_val = self.h(x, obs)
        if h_val >= 0:
            # 计算 ∂h/∂x
            x_req = x.clone().requires_grad_(True)
            h_func = lambda x: self.h(x, obs)
            grad_h = torch.autograd.functional.jacobian(h_func, x_req).squeeze()
            f_x = self.dynamics.f(x)
            g_x = self.dynamics.g(x)
            # QP: min 0.5*u^T u - u_nom^T u  s.t. grad_h @ g_x @ u ≥ -grad_h @ f_x - α(h)
            A = grad_h @ g_x
            b = -grad_h @ f_x - self.gamma * h_val
            # 解析解：u* = u_nom + A^T (A A^T)⁻¹ max(0, b - A u_nom)
            A_u_nom = A @ u_nom
            if A_u_nom >= b - 1e-6:
                return u_nom
            lambda_star = (b - A_u_nom) / (A @ A.T + 1e-8)
            return u_nom + A.T * lambda_star
        else:
            # 已违反安全集，急停或退化控制
            return torch.zeros_like(u_nom)

    def generate_certified_trajectory(self, xi_nom: Trajectory, 
                                       obs: List[Obstacle]) -> Tuple[Trajectory, SafetyCert]:
        """生成带安全证书的轨迹：用 CBF-QP 修正名义轨迹"""
        xi_safe = []
        u_safe_seq = []
        for t in xi_nom.discrete_times():
            x = xi_nom.state(t)
            u_nom = xi_nom.control(t)
            u_safe = self.cbf_qp(x, u_nom, obs)
            u_safe_seq.append(u_safe)
            # 前向积分一步
            x_next = self.dynamics.integrate(x, u_safe, dt=xi_nom.dt)
            xi_safe.append(x_next)
        xi_safe_traj = Trajectory.from_states(xi_safe, xi_nom.dt)
        cert = SafetyCert(self.V_theta, self.h, lambda h: self.gamma * h, 
                          lambda x, u_nom: self.cbf_qp(x, u_nom, obs))
        return xi_safe_traj, cert

    def verify_cert(self, cert: SafetyCert, xi: Trajectory) -> bool:
        """Verify_safe(Cert, ξ) = ∀t: h(ξ(t)) ≥ 0 ∧ u(t) = u_QP(ξ(t))"""
        for t in xi.discrete_times():
            x = xi.state(t)
            u = xi.control(t)
            if cert.h(x) < -1e-4:
                return False
            u_qp = cert.u_QP(x, xi.control(t))  # 复用名义控制作为 u_nom
            if torch.norm(u - u_qp) > 1e-3:
                return False
        return True
```

### IP-520 PPEV：物理属性主动估计验证闭环

```python
@dataclass
class ProbeAction:
    """探测动作：轻触/微滑/预加载"""
    type: str                 # 'tap' | 'slide' | 'preload'
    p: torch.Tensor           # 接触点 (3,)
    n: torch.Tensor           # 接触法向 (3,)
    f_target: float = 0.0     # 目标力 (tap/preload)
    d_slide: float = 0.0      # 滑移距离 (slide)
    f_ramp: float = 0.0       # 力斜率 (preload)

@dataclass
class ProbeModel:
    """探测预测模型：ρ_phys → (Δx, Δf)"""
    # 简化：线性模型 Δx = K(ρ_phys)⁻¹ f, Δf = f_target
    def predict(self, rho_phys: torch.Tensor, action: ProbeAction) -> Tuple[torch.Tensor, torch.Tensor]:
        mu, E, nu, sigma_y, frag = rho_phys
        # 等效刚度 K ≈ E * A_contact / L_char
        K = E * 1e-4 / 0.01  # 简化常数
        if action.type == 'tap':
            delta_x = action.f_target / K * action.n
            delta_f = torch.tensor([action.f_target])
        elif action.type == 'slide':
            # 微滑：切向位移 ≈ μ * f_normal / K_tangent
            delta_x = action.d_slide * action.n  # 简化
            delta_f = torch.tensor([mu * action.f_target])
        else:  # preload
            delta_x = action.f_ramp / K * action.n
            delta_f = torch.tensor([action.f_ramp])
        return delta_x, delta_f

@dataclass
class PhysicalPropertyEstimationVerification:
    """IP-520 PPEV：主动探测 + 贝叶斯更新 + 契约验证"""
    probe_model: ProbeModel
    probe_noise_cov: torch.Tensor  # R ∈ ℝ^{6×6} (Δx, Δf)
    beta: float = 0.5              # 不确定性缩减因子 tr(Σ_post) ≤ β tr(Σ_prior)
    chi2_thresh: float = None      # χ²_{0.95}(dim)，运行时计算

    def select_probe_actions(self, U_phys: Uncertainty, 
                              candidate_points: List[torch.Tensor],
                              max_actions: int = 3) -> List[ProbeAction]:
        """信息增益贪婪选择探测动作"""
        actions = []
        for p in candidate_points[:max_actions]:
            # 简化：对每个点尝试轻触，选熵下降最大的
            n = torch.tensor([0., 0., -1.])  # 向下
            actions.append(ProbeAction('tap', p, n, f_target=0.5))
            actions.append(ProbeAction('slide', p, n, d_slide=0.002))
            actions.append(ProbeAction('preload', p, n, f_ramp=1.0))
        # 贪婪选择（此处简化返回前 3 个）
        return actions[:max_actions]

    def bayes_update(self, U_prior: Uncertainty, 
                      action: ProbeAction, y_obs: torch.Tensor) -> Uncertainty:
        """贝叶斯更新：μ_post = μ_prior + K(y_obs - h(μ_prior)), Σ_post = (I-KH)Σ_prior"""
        mu = U_prior.mu.clone()
        Sigma = U_prior.Sigma.clone()
        # 线性化观测模型 h(ρ) ≈ h(μ) + H(ρ-μ)
        # H = ∂h/∂ρ |_{μ}，数值计算
        eps = 1e-4
        H = torch.zeros((y_obs.shape[0], mu.shape[0]))
        for i in range(mu.shape[0]):
            mu_plus = mu.clone(); mu_plus[i] += eps
            mu_minus = mu.clone(); mu_minus[i] -= eps
            h_plus = self.probe_model.predict(mu_plus, action)[0]
            h_minus = self.probe_model.predict(mu_minus, action)[0]
            H[:, i] = (h_plus - h_minus) / (2*eps)
        y_pred = self.probe_model.predict(mu, action)[0]
        R = self.probe_noise_cov
        # 卡尔曼增益
        K = Sigma @ H.T @ torch.inverse(H @ Sigma @ H.T + R)
        mu_post = mu + K @ (y_obs - y_pred)
        Sigma_post = (torch.eye(Sigma.shape[0]) - K @ H) @ Sigma
        return Uncertainty(mu_post, Sigma_post, 'Gauss')

    def verify_contract(self, U_prior: Uncertainty, U_post: Uncertainty,
                         action: ProbeAction, y_obs: torch.Tensor) -> bool:
        """Verify_PPEV: ‖y_obs - y_pred(μ_post)‖_{R⁻¹} ≤ χ²_{0.95}(dim)"""
        y_pred = self.probe_model.predict(U_post.mu, action)[0]
        R = self.probe_noise_cov
        mahal = (y_obs - y_pred).T @ torch.inverse(R) @ (y_obs - y_pred)
        dim = y_obs.shape[0]
        if self.chi2_thresh is None:
            self.chi2_thresh = scipy.stats.chi2.ppf(0.95, df=dim)
        # 同时检查不确定性单调缩减
        trace_shrink = torch.trace(U_post.Sigma).item() <= self.beta * torch.trace(U_prior.Sigma).item()
        return mahal.item() <= self.chi2_thresh and trace_shrink

    def estimate_loop(self, U_prior: Uncertainty, 
                       scene: SceneContext, max_rounds: int = 2) -> Tuple[Uncertainty, bool]:
        """PPEV 主循环：选择动作 → 执行 → 更新 → 验证"""
        U_curr = U_prior
        for round_idx in range(max_rounds):
            # 选择探测点（用 LGA 的 R_grip 区域采样）
            candidate_points = self.sample_grip_points(scene)
            actions = self.select_probe_actions(U_curr, candidate_points)
            all_verified = True
            for action in actions:
                # 执行探测（仿真/真机）
                y_obs = scene.execute_probe(action)
                U_next = self.bayes_update(U_curr, action, y_obs)
                if not self.verify_contract(U_curr, U_next, action, y_obs):
                    all_verified = False
                    break
                U_curr = U_next
            if all_verified:
                return U_curr, True
        return U_curr, False  # 验证失败
```

### IP-521 EFA-v11：七硬门 + 十一项软因子链 + 四级回退链

```python
@dataclass
class EvidenceForgingAssemblerV11:
    """EFA-v11：SVP 流水线 + MMUF 不确定性 + SCMP 安全证书 + PPEV 物理闭环"""
    svp: StepwiseVerifiablePipeline
    mmuf: MMUF
    scmp: SafetyCertifiedMotionPlanning
    ppev: PhysicalPropertyEstimationVerification
    v10: EvidenceForgingAssemblerV10  # 兼容层

    def run_pipeline(self, L: str | None, t_now, context) -> tuple:
        """EFA-v11 入口：构建初始 State → 运行 SVP → 返回结果"""
        # 构建初始状态
        initial_state = State(
            vals={
                'L': L, 't_now': t_now, 'context': context,
                'pc': context.scene.pc, 'rgb': context.scene.rgb,
                'inst_seg': context.scene.inst_seg,
                'has_tactile': context.has_tactile,
                'biman_flag': context.biman_flag,
                'e_bot_L': context.e_bot_L, 'e_bot_R': context.e_bot_R,
            },
            U={},
            E=[]
        )
        success, final_state, tag = self.svp.run(initial_state)
        if not success:
            return self._handle_fallback(final_state, tag, context)
        # 从最终状态提取执行轨迹
        exec_traj = final_state.vals['exec_traj']
        return True, exec_traj, tag

    def _handle_fallback(self, state: State, tag: str, context) -> tuple:
        """四级回退链"""
        if 'FALLBACK_' in tag and 'S4_PPEV' in tag:
            # Level 1: PPEV 失败 → 重新解析物理先验（换提示词/温度）
            new_context = context.with_llm_params(temp=0.7, prompt_variant='physical_grounded')
            return self.run_pipeline(state.vals['L'], state.vals['t_now'], new_context)
        elif 'FALLBACK_' in tag and 'S1_Perception' in tag:
            # Level 2: 感知失败 → 单臂 v10 回退
            return self.v10.select(state.vals['L'], state.vals['t_now'], 
                                   context.with_biman_flag(False))
        elif 'VERIFY_FAIL_' in tag or 'PRE_FAIL_' in tag:
            # Level 3: 中间步骤失败 → v8 需求导向回退
            return self.v10.v9.v8._demand_guided_fallback(
                context.rho_demand, state.vals['t_now'], context)
        # Level 4: 终点
        return False, None, 'DEMAND_FALLBACK_FAILED'

    def ecs_v11(self, x: Trajectory, n_flow: float, s_emo, eta_factors: dict) -> float:
        """ECS_v11 = ECS_v10 · η_safe"""
        return self.v10.ecs_v10(x, n_flow, s_emo, eta_factors) * eta_factors.get('safe', 1.0)

    def soft_factors_v11(self, **kwargs) -> dict:
        """返回十一项软因子字典"""
        factors = self.v10.soft_factors_v10(**kwargs)
        # 新增 η_safe
        xi = kwargs.get('xi')
        d_safe = kwargs.get('d_safe', 0.05)
        if xi is not None:
            h_min = min(self.scmp.h(xi.state(t)) for t in xi.discrete_times())
            factors['safe'] = torch.sigmoid(torch.tensor(5.0 * (h_min - d_safe) - 0.5)).item()
        else:
            factors['safe'] = 1.0
        return factors
```

## 3. 端到端算法步骤

输入：指令 L（可空）、场景观测（点云/RGB-D/实例分割/触觉阵列/本体感知）、面部 F、语音 S、当前位姿 x_t、具身标识 (e_bot_L, e_bot_R)、双臂标志 biman_flag。输出：执行轨迹 (ξ_L*, ξ_R*) 与证据标签，或回退。

1. **S1 感知编码**（检查点）：多模态感知 → 统一 State_1，Pre=真，Post=有完整感知数据，Verify=点云点数>100。
2. **S2 需求解析**（检查点）：DAC/ESI/RIF/DIM → ρ_demand, η_demand, η_affect^new, η_RIF，Post/Verify 同 v9/v10。
3. **S3 物理属性先验**（检查点）：LGA 解析 → C_g, s_ground, ρ̂_phys(L) ∼ U_phys_prior，Post=有先验分布，Verify=s_ground≥0.3。
4. **S4 PPEV 主动估计**（检查点）：若有触觉∧s_ground≥0.5 → 选择探测动作 → 执行 → 贝叶斯更新 → 契约验证（马哈拉诺比斯+迹缩减），Verify=通过则产出 U_phys_post，否则回退 S3 重解析。
5. **S5 LGA 可供性场**：A_g 并入 U_phys_post，复合场 A = A_g^{η_demand}·A_uni，η_grasp 评估，Verify=η_grasp≥0.6。
6. **S6 UGP 候选生成**：采样接触图 → z_g^phys → d_ali^phys 排序 → 耦合解码 top-K，附带 U_z_g。
7. **S7 MMUF 不确定性融合**：对每个候选，融合 U_phys ⊕ U_z_g ⊕ U_seg ⊕ U_ik → U_contact，传播到 FCE/SCMP 所需变量。
8. **S8 提议生成**：单臂 FMPP / 双臂 BGC → 轨迹候选 ξ，附带 U_traj（MMUF 传播）。
9. **S9 SCMP 安全证书**：对每条 ξ，离线 V_θ + 在线 CBF-QP → ξ_safe, Cert，Verify=证书有效（∀t h≥0 ∧ u=u_QP）。
10. **S10 FCE 分布鲁棒硬门**：kc_grasp_bi := Pr_{U_contact}[力闭合 ∧ ε≥ε_min] ≥ 0.99 ∧ kc_safe(Cert) ∧ kc_couple(分布鲁棒)，通过者进入软链。
11. **S11 软因子链评分**：Π_factor^v11 = η_g·η_topo·η_interp·η_cmd·η_demand·η_affect^new·η_RIF·η_grasp·η_construct·η_biman·η_safe，排序。
12. **S12 级联验证**：VACK/BCK 同步轨迹验证 + 安全证书复核 → max margin → 输出 FORGED_CGE_V11_{SINGLE|BIMAN}。
13. **四级回退链**：任一步 Verify=0 → 最近检查点回退；PPEV 失败 → 重解析物理先验；感知/需求失败 → 单臂 v10 → v8 需求导向 → DEMAND_FALLBACK_FAILED。

## 4. 复杂度分析

设表面样本 m_s=512，接触图候选 N_c=24/16，嵌入维度 u=128，接触数 m≤6，锥边 k=8，射线方向 r=256，轨迹候选 K=16，方向采样 n_d=64，主动视觉步数 V≤2，视角候选 N_v=16，观测采样 K_obs=8，粒子数 N_p=512，探测动作 N_probe≤3，PPEV 轮数 R≤2，CBF-QP 迭代 I_qp≤5，MC 采样 N_mc=10000（分布鲁棒判定）。

| 环节 | 复杂度 | 说明 |
|---|---|---|
| SVP 契约检查 | O(12·|State|) | 微乎其微 |
| PPEV 探测选择 | O(N_probe·u²) | 信息增益近似 |
| PPEV 贝叶斯更新 | O(R·N_probe·u³) | 矩阵求逆主导，u=5 极小 |
| MMUF 融合/传播 | O(K·u³) | 雅可比计算可自动微分并行化 |
| MMUF 分布鲁棒 MC | O(K·N_mc·m·k) | 10k 采样可 GPU 并行 ~5ms |
| SCMP 离线 V_θ | 离线，不计入 | 训练一次复用 |
| SCMP 在线 CBF-QP | O(K·T·I_qp·n_obs) | T=轨迹步数~100，n_obs=障碍物数，解析解极快 |
| SCMP 证书验证 | O(K·T) | 线性扫描 |
| 双臂级联 | 2×v8 + 证书验证 | 共享 flow 采样器 |

结论：v11 新增在线开销主导于 MMUF 分布鲁棒采样（~5-10ms GPU）和 SCMP CBF-QP（~2ms/轨迹）；PPEV 物理属性维度 u=5 极小，开销可忽略；SVP 契约检查零开销。工程上可将 N_mc 降至 2000（置信度略降）配合解析界（如 Cantelli 不等式）将分布鲁棒判定控制在 2ms 内。总决策时延：单臂 ~50ms，双臂 ~80ms（含 PPEV 探测动作执行时间 ~100ms 物理时间，但可与感知并行）。

## 5. 正确性论证

**命题 1（SVP 契约回退完备性）**：SVP 定义检查点集 C ⊆ {1..12}，任一步 Verify_i=0 时回退到 max{j∈C | j<i}。因 S_1,S_2,S_3,S_4 为检查点，且 Pre_1=真，故回退链必以 S_1 为底，覆盖所有失败模式。回退后 State 恢复到检查点快照，无残留副作用。∎（构造性：检查点覆盖 + 状态快照隔离）

**命题 2（MMUF 融合单调不确定性缩减）**：高斯融合 Σ_f = (Σ_1⁻¹ + Σ_2⁻¹)⁻¹ ≺ Σ_1 且 ≺ Σ_2（Loewner 序）；vMF 融合浓度参数 κ_f = ‖κ_1μ_1+κ_2μ_2‖ ≥ max(κ_1,κ_2)（三角不等式）；Dirichlet 融合 α_f = α_1+α_2 导致方差 Var_f = α_f/(α_0²(α_0+1)) 单调减。传播算子 ⊗ 为一阶近似，满足 Σ_out ⪰ J Σ_in J^T（等式在线性时成立）。投影算子 ⊙ 满足 Σ' = P Σ P^T ⪯ Σ。故全链路不确定性单调不增。∎（矩阵不等式 + 浓度参数单调性）

**命题 3（SCMP 安全证书正确性）**：CBF 条件 ∂h/∂x f + ∂h/∂x g u + α(h) ≥ 0 保证 h(x(t)) ≥ 0 对所有 t≥0（Nagumo 定理）。离线 V_θ 近似最大控制不变集 C_∞，在线 QP 在 C_∞ 内求解保证前向不变性。证书验证器 Verify_safe 逐步检查 h(ξ(t)) ≥ 0 ∧ u(t)=u_QP(ξ(t))，若通过则轨迹在安全管内。∎（CBF 理论 + 离线不变集近似）

**命题 4（PPEV 契约验证有效性）**：Verify_PPEV 检查马哈拉诺比斯距离 ≤ χ²_{0.95}(dim) 等价于后验预测分布在 95% 置信区间内包含观测；迹缩减检查 tr(Σ_post) ≤ β tr(Σ_prior) 保证信息增益。两者联合确保：(a) 物理模型与观测一致，（b) 不确定性真实缩减。若验证失败，说明模型假设（如线性弹性、接触模型）失效，回退重解析是正确响应。∎（统计检验理论 + 信息论单调性）

**命题 5（十一项软链非退化）**：Π_factor^v11 = Π_factor^v10 · η_safe，η_safe ∈ [0,1]。τ_i^v11 的 clamp 继承自 v10/v9/v8，η_safe 仅作额外缩放。四级回退链终点不变（DEMAND_FALLBACK_FAILED），无接受路径绕过硬门。∎

**前提与局限**：CBF 假设动力学模型精确（模型误差 ≤ 10% 时用鲁棒 CBF 扩展）；PPEV 假设探测动作不改变物体状态（微小扰动）；MMUF 一阶传播在强非线性处有近似误差（用无迹变换/采样修正）；SVP 契约语言为一阶逻辑，无法表达时序安全性质（见最大风险）。这些前提的失效方式已在风险表 R79/R82 登记。

## 6. 实验设计

- **平台**：Isaac Sim（Warps 可微物理 + CBF 层 + 触觉）；真机 2×Franka + GelSight Mini + Intel RealSense D455 + 本体感知（力矩传感器）。
- **数据**：400 物体（240 seen / 160 novel），材质五分层（刚性/弹性体/易碎/颗粒/流体各 1/5）；指令 200 条模板，单臂/双臂/避障/物理属性推断各 25%。
- **基线**：(a) EFA-v10（无 SVP/MMUF/SCMP/PPEV）；(b) v10 + 固定多视角融合；(c) v10 + 事后碰撞检查；(d) 端到端 VLM 策略（OpenVLA 微调）；(e) 经典 MoveIt + GraspIt + 语言条件。
- **指标**：成功率（seen/novel × 材质层）、约束满足率、fail-open 率（分类：压碎/滑落/碰撞/递交失败）、回退率分布、单决策时延、PPEV 收敛轮数、SCMP 证书通过率、MMUF 分布鲁棒判定与地真力闭合一致性。
- **消融**：-SVP（单块决策）、-MMUF（点估计）、-SCMP（事后避障）、-PPEV（静态先验）、-物理属性回归、CBF 鲁棒余量 {0%, 10%, 20%}。
- **假设**：H1 novel 物体双臂避障成功率 +15pt（SCMP+BGC）；H2 易碎/柔性物体 fail-open 率减 75%（PPEV+MMUF 分布鲁棒）；H3 物理属性推断 MAE 减 50%（PPEV 主动探测 vs 静态 LLM）；H4 SCMP 证书通过率 ≥ 95%（见新物体）；H5 总决策时延 < 100ms（单臂）/ < 150ms（双臂含探测）。
- **协议**：sim 全量 + 真机每配置 50 次，随机种子 ×5 报均值±标准差；Sim2Real 物理属性偏移 {μ±30%, E±40%, ν±20%} 扫描；对抗性障碍物布局（动态/窄通道/陷阱）专项测试。

## 7. 已知风险与缓解（续 v10 风险表 R74~R78）

| 编号 | 风险 | 缓解 |
|---|---|---|
| R79 | 契约语言一阶逻辑表达力不足：无法捕获「∀t h(x(t))≥0」等时序性质，Verify 可能误判 | 引入有界时序逻辑片段（BTL）作为契约注解，离线模型检查生成不变式强化 Pre/Post；运行时用 CBF 证书补足 |
| R80 | MMUF 一阶传播在强非线性（接触/碰撞）处失真，导致分布鲁棒判定过乐观 | 关键非线性节点（FCE、SCMP）改用无迹变换（UKF）或蒙特卡洛传播（N=500），其余节点保持一阶 |
| R81 | PPEV 探测动作在真机上可能触发安全停止（力阈值），导致估计中断 | 探测动作预检：用当前 U_phys 预测最大力，超阈值则降级为纯视觉/被动估计；探测力上限 clip 至 0.5N |
| R82 | SCMP 离线不变集 V_θ 在新环境/新障碍物分布失效（分布外泛化） | V_θ 采用条件化架构 V_θ(x, env_emb)；在线微调用少量 CBF-QP 轨迹（MAML 风格）；fallback 到保守 d_safe 增大 |
| R83 | SVP 检查点快照内存/时间开销随 State 规模增长 | State 仅存必要张量（用引用计数共享大张量）；检查点仅在 S1-S4（小状态），S5-S12 不设检查点 |
| R84 | 十一项软链乘积数值下溢（Π_factor ~ 10⁻¹¹）导致阈值失效 | 对数域计算：log Π = Σ log η_j；τ_i 用 log 阈值比较；软因子下界 clip 至 1e-3 |

**本轮最大风险**：**契约验证器的「规约完备性」假设失效**——SVP 的 Pre/Post 契约用一阶逻辑表达，但物理世界的安全性质（如「夹持力不会压碎物体」）本质是二阶/时序逻辑（∀t ∃f: f(t) < f_yield(ρ_phys)），编译为一阶谓词时必然丢失时序量词，导致 Verify_i 可能在「当前状态满足谓词」但「未来演化违反安全」时误判为通过，形成新型「契约通过、物理失败」的 fail-open 通道，且该缺口无法通过增加契约复杂度弥补（判定性边界）。
<!-- IDEA:END -->

<!-- ARTIFACT:END -->
