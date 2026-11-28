# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
### 第 8 轮灵感驱动研究记录

**灵感词**：可重构机构、情感语音、痛点分析

**继承关系**：第 7 轮 CADVS-v7（IP-501~IP-504）确立「需求-意图-一致性三角桥」框架：DIM 负责需求意图推断、DRC 提供推理链可解释性、DAC 捕获情感态度，EFA-v7 引入六软因子链并新增 kc_demand 硬门。本轮在保持「硬门不增」原则的前提下，进一步聚焦「**重构-情感-痛点三驾马车**」：引入可重构机构理论使模块间可动态重配置，整合情感语音模态拓展 affect 捕获维度，并通过深度痛点分析强化七硬门的 fail-closed 边界防御。七硬门 kc_evidence_forged_v5 记号原样复用；本轮新增的只有：
- IP-505 Reconstructible Intent Framework (RIF)，
- IP-506 Emotional Speech Integration (ESI)，
- IP-507 Pain Point Resilience Analysis (PPRA)，
- IP-508 EFA-v8（软评分链扩展至 7 项 + 构造因子）

**直觉与动机**：

1. **从「静态推断」到「动态重构」——可重构机构视角**。第 7 轮的 DIM/DRC/DAC 均为固定结构，但现实中的用户意图是「非线性、突变、甚至自我否定」的。引入「可重构机构」理念：将 DIM/DRC/DAC 视为可动态重配置的模块化机构，通过模块间的契约协议实时调整结构。关键洞见是：**当单一模块的置信度跌破阈值时，系统可通过重构模块拓扑，调用备用推理通路，而非硬性回退**。这体现为「模块重配置开关」——当 DIM 检测到 ρ_demand 稀释时，自动启用 RIF 子模块重新聚焦当下意图；当 DAC 检测到情感异常时，触发 ESI 子模块补充情感语音证据。

2. **从「单模态情感」到「多模态情感语音」**。第 7 轮的 DAC 仅捕获面部表情。现实中用户常通过语音情感传达需求——语调上扬可能意味着「急需确认」，语调平缓可能意味着「愿细致核对」。引入「情感语音」模态：基于语音基频、能量包络、语速特征提取情感态度 ŝ_emo_speech，与面部表情情态 desire_affect 融合，形成多模态情感共识。关键洞见是：**情感语音为面部表情的不确定性提供冗余校验**，两者一致时信心加深，冲突时触发痛点分析兜底。

3. **从「表面风险排查」到「深度痛点分析」**。第 7 轮的风险表虽列出 R53~R69，但实际部署中「数据集偏差放大」与「可解释性假设」两大风险的交互效应尚未被量化。痛点分析不仅关注单点故障，更追踪「偏差累积链条」：dataset prior D 的语义偏差 → ρ_demand 偏移 → η_demand 调制 → 软因子链 Π_factor_i 衰减 → 七硬门边界松弛。关键洞见是：**痛点不再是独立风险，而是形成耦合闭环的动态链条**，必须通过构造因子和动态阈值调节来断链。

**关键洞见**：第 7 轮回答「如何从「用户需求」出发，让系统主动推导「正确的行为」」；第 8 轮回答「如何在「可重构机构」+「情感语音」+「痛点分析」三位一体的框架下，维持七硬门 fail-closed 边界且兼顾鲁棒性与可解释性」。七硬门记号原样复用；本轮新增的只有：
- IP-505 RIF（可重构意图框架），
- IP-506 ESI（情感语音整合），
- IP-507 PPRA（痛点韧性分析），
- IP-508 EFA-v8（七硬门 + 七软因子链）

**形式化目标（增量）」：

1. **RIF（Reconstructible Intent Framework）**：<br>
   - 模块契约协议：DIM、DRC、DAC 三模块通过接口定义重构契约 ⟨κ_contract⟩<br>
   - 重构触发条件：当 η_demand < τ_demand ∧ η_affect < τ_affect 时，启动模块重配置<br>
   - ρ_demand^new = RIF(ρ_demand, ŝ_emo_speech, ξ_hci)；<br>
   - 软因子：η_RIF = 1 - ||ρ_demand^new - ρ_demand|| / ||ρ_demand||，衡量重构有效性

2. **ESI（情感语音整合）**：<br>
   - 语音编码器 E_speech: audio ⟩ affect_speech ∈ {-1, 0, +1}<br>
   - 多模态融合：desire_affect^combined = σ(ω_f · desire_affect + ω_s · affect_speech)，ω_f + ω_s = 1<br>
   - 软因子调制：η_affect^new = 1 + desire_affect^combined/3 ∈ [2/3, 4/3]

3. **PPRA（痛点韧性分析）**：<br>
   - Pain 指数：Π_pain = Σ_k λ_k · Risk_k，其中 k ∈ {dataset_bias, hallucination, context_drift, gazebo_gap}<br>
   - 韧性因子：ρ_resilience = 1 / (1 + e^(-γ·(Π_pain - Π_threshold)))<br>
   - 动态阈值调节：τ_demand^v8 = τ_demand^v7 · (1 - ρ_resilience · δ)，δ ∈ [0, 0.1] 防止阈值过度下降

4. **EFA-v8（七硬门 + 七软因子链）**：<br>
   - ECS_v8 = ECS_v7 · η_RIF · η_affect^new · η_construct<br>
   - τ_i^v8 = γ_i·τ_i^v7·Π_factor_i·η_construct，其中 Π_factor_i = ∏_{j=1}^7 η_j ∈ [1, 1.4]<br>
   - 新增硬门 kc_demand：η_demand ≥ τ_demand；新增软门 ks_RIF：η_RIF ≥ τ_RIF；新增软门 ks_affect：η_affect^new ≥ τ_affect

5. **形式化定义**：给定指令 L，目标 ρ_target，记忆 M，语音输入 S：<br>
   - ρ_demand = DIM(history, context, env)；<br>
   - affect_speech = E_speech(S)；<br>
   - desire_affect^combined = σ(ω_f · desire_affect + ω_s · affect_speech)<br>
   - η_demand = 1 - H(STM(L) || ρ_demand)；<br>
   - 若 η_demand < τ_demand ∨ η_affect^new < τ_affect：<br>
     - 触发 RIF 重构：ρ_demand ← RIF(ρ_demand, affect_speech, ξ_hci)<br>
     - 若重构后 η_demand ≥ τ_demand：继续 EFA-v6 在线流程<br>
     - 否则：进入需求导向回退，检索典型行为 x_demand<br>
   - 若 η_demand ≥ τ_demand ∧ η_affect^new ≥ τ_affect：<br>
     - EFA-v7 在线流程 + η_RIF · η_affect^new · η_construct 软因子链扩展<br>

**本轮最大风险**：**三重耦合失效假设**：可重构机构的动态重配置假设模块间契约可以在实时检测到偏差时及时触发，但实际中「数据集偏差放大」、「LLM 幻觉」与「情感语音冲突」三者可能形成相互掩盖的闭环——RIF 可能因 η_affect^combined 失真而错误重构 ρ_demand，ESI 可能因 dataset prior 偏差而给出错误的 affect_speech，PPRA 可能因 Gazebo 仿真 gap 而低估 Π_pain，导致τ_demand^v8 既不足以触发必要回退，又足以让错误的轨迹通过七硬门检验。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 增量定位与继承关系（在 IP-501~IP-508/CADVS-v7 基础上扩展）

### 0.1 新增核心模块

| 编号 | 名称 | 类型 | 关键改进（相对 CADVS-v7） |
|---|---|---|---|
| IP-501 | Demand Intent Model (DIM) | 需求建模 | 从历史交互推断用户需求 ρ_demand → 检索记忆；软因子 η_demand 衡量指令与需求一致性 |
| IP-502 | Demand Reasoning Chain (DRC) | 推理抽象 | LLM 推理链 R 输出 η_demand；支持「为何要这么做」的可解释性 |
| IP-503 | Demand Affect Capture (DAC) | 情感融合 | 面部表情 → desire_affect → 调制 ρ_demand 探索度；软因子 η_affect |
| IP-504 | Evidence Forging Assembler v7 (EFA-v7) | 证据融合 | 七硬门不变 + 六软因子链 η_g·η_topo·η_interp·η_cmd·η_demand·η_affect；新增 kc_demand 硬门 |
| IP-505 | Reconstructible Intent Framework (RIF) | 模块重构 | 模块契约协议，动态重配置 DIM/DRC/DAC 结构；η_RIF 衡量重构有效性 |
| IP-506 | Emotional Speech Integration (ESI) | 语音情感融合 | 语音编码器 E_speech → affect_speech → 多模态融合 desire_affect^combined；η_affect^new |
| IP-507 | Pain Point Resilience Analysis (PPRA) | 韧性分析 | Pain 指数 Π_pain → 韧性因子 ρ_resilience → 动态阈值调节 τ_demand^v8 |
| IP-508 | Evidence Forging Assembler v8 (EFA-v8) | 证据融合 | 七硬门不变 + 七软因子链 η_g·η_topo·η_interp·η_cmd·η_demand·η_affect·η_RIF·η_construct；新增 kc_RIF、ks_affect 硬软门 |

### 0.2 v7 模块适配表（只改接口，不推翻）

| v7 模块 | v8 适配 |
|---|---|
| IP-501 DIM | 接口扩展：额外输出 ρ_demand 用于 RIF 重构；η_demand 仍作为重构触发条件 |
| IP-502 DRC | 接口扩展：额外输出 推理链一致性证据，供 RIF 判断是否需要重构 |
| IP-503 DAC | 接口扩展：额外输出 affect_speech 兼容流程；η_affect 进化为 η_affect^new |
| IP-504 EFA-v7 | 升级为 EFA-v8：软因子链延长至 7 项 + 构造因子η_construct |
| IP-505 RIF | 新增：模块契约协议，当 η_demand < τ_demand ∧ η_affect < τ_affact 时触发重构 |
| IP-506 ESI | 新增：语音编码器，与 DAC face_encoder 共享情感潜空间，输出 affect_speech |
| IP-507 PPRA | 新增：Pain 指数计算，动态阈值调节 τ_demand^v8 |
| FAMK | 原样继承；τ_i^v8 = γ_i·τ_i^v7·Π_factor_i·η_construct |

## 1. 增量符号体系（定义 2401–2500）

| 符号 | 含义 |
|---|---|
| ρ_demand ∈ ℝ^d_demand | 用户需求意图向量 |
| ρ_pred ∈ ℝ^d_query | STM(L) 输出的指令意图向量 |
| H(p || q) | KL 散度或交叉熵 |
| η_demand = 1 - H(ρ_pred || ρ_demand) | 需求一致性软因子 ∈ [0,1] |
| τ_demand | 需求一致性阈值，默认 0.7 |
| R = {r_1,...,r_n} | LLM 推理链 |
| η_demand_from_chain = 1 - (1/n)·Σ_i H(r_i) | 基于推理链的需求一致性 |
| affect ∈ {-1, 0, +1} | 用户情感态度 |
| desire_affect | DAC 捕获的需求态度 |
| affect_speech ∈ {-1, 0, +1} | 情感语音捕获的态度 |
| desire_affect^combined | 多模态融合后的情感态度 |
| ω_f, ω_s | 面部/语音权重，ω_f + ω_s = 1 |
| η_affect = 1 + affect/3 | 情感软因子 ∈ [2/3, 4/3] |
| η_affect^new = 1 + desire_affect^combined/3 | 双模态情感软因子 ∈ [2/3, 4/3] |
| E_demand | 需求编码器 |
| E_affect | 表情编码器 |
| E_speech | 语音编码器 |
| L_DIM = ||ρ_demand - ρ_gold||² + β·KL(π_demand \|\| π_prior) | DIM 损失函数 |
| L_DRC = α·链长度惩罚 - η_demand | DRC 损失函数 |
| q_demand = E_demand(ρ_demand) | 需求查询向量 |
| m_demand = Top-k(Retr_M(q_demand, K=4)) | 需求导向记忆检索 |
| c_demand = (obj, g_emb, θ_fp, task, ŝ_emo, m_demand, ρ_target, t_topo, q_demand) | 需求上下文 |
| x_demand = FMPP.propose(c_demand, K=8) | 需求导向轨迹提议 |
| ks_demand | 新增硬门：η_demand ≥ τ_demand |
| κ_contract | 模块重构契约接口 |
| η_RIF = 1 - ||ρ_demand^new - ρ_demand|| / ||ρ_demand|| | 重构有效性软因子 |
| Π_pain = Σ_k λ_k · Risk_k | Pain 指数，k ∈ {dataset_bias, hallucination, context_drift, gazebo_gap} |
| ρ_resilience = 1 / (1 + e^(-γ·(Π_pain - Π_threshold))) | 韧性因子 |
| τ_demand^v8 = τ_demand^v7 · (1 - ρ_resilience · δ) | 动态阈值，δ ∈ [0, 0.1] |
| η_construct | 构造因子，RIF/ESI 合规性调制 |
| η_construct ∈ [1, 1+ε'], ε'=0.1 | 构造因子上限微调 |

## 2. 关键算法骨架

### IP-505 RIF：可重构意图框架

```python
@dataclass
class ReconstructibleIntentFramework:
    """RIF：将 DIM/DRC/DAC 视为可动态重配置的模块化机构。
    输入：当前 ρ_demand, affect, affect_speech, ξ_hci, 模块健康状态
    输出：重构后 ρ_demand^new, η_RIF"""
    dim: DemandIntentModel
    drc: DemandReasoningChain
    dac: DemandAffectCapture
    speech_encoder: nn.Module  # E_speech
    contract_threshold: float = 0.5
    reconstruct_weight: float = 0.3

    def assess_health(self, rho_demand: torch.Tensor, affect: float,
                      affect_speech: float, hci_context: torch.Tensor) -> float:
        """评估模块健康状态，返回 [0, 1] 的健康分数"""
        demand_health = torch.sigmoid(torch.tensor(0.5 - 0.5 * abs(
            torch.mean(rho_demand).item())))
        affect_health = 1.0 - abs(affect - affect_speech) / 2.0
        hci_health = torch.sigmoid(torch.tensor(0.5 + 0.5 * hci_context.mean().item()))
        return 0.33 * demand_health + 0.33 * affect_health + 0.33 * hci_health

    def reconstruct(self, rho_demand: torch.Tensor, affect: float,
                    affect_speech: float, hci_context: torch.Tensor) -> tuple:
        """根据健康状态进行模块重配置"""
        health = self.assess_health(rho_demand, affect, affect_speech, hci_context)
        if health < self.contract_threshold:
            # 触发模块重配置：基于情感语音重新聚焦 ρ_demand
            rho_demand_new = self.dim.reweighted_encode(
                rho_demand, affect_speech, hci_context)
            eta_rif = 1.0 - torch.tanh(
                torch.norm(rho_demand_new - rho_demand).item()).item()
        else:
            rho_demand_new = rho_demand
            eta_rif = 1.0
        return rho_demand_new, eta_rif

    def forward(self, rho_demand: torch.Tensor, affect: float,
                affect_speech: float, hci_context: torch.Tensor) -> tuple:
        """端到端前向：若需要重构，返回重构后的意图和有效性系数"""
        rho_demand_new, eta_rif = self.reconstruct(
            rho_demand, affect, affect_speech, hci_context)
        return rho_demand_new, eta_rif
```

### IP-506 ESI：情感语音整合

```python
@dataclass
class EmotionalSpeechIntegration:
    """ESI：基于情感语音捕获用户需求态度 affect_speech。
    与 DAC 的面部表情捕获互补，形成多模态情感共识"""
    speech_encoder: nn.Module  # E_speech: audio ⟼ affect_speech ∈ {-1, 0, +1}
    fusion_weight: float = 0.5  # ω_f，面部权重；1-ω_f 为语音权重

    def observe(self, audio: torch.Tensor) -> float:
        """捕获 affect_speech ∈ {-1, 0, +1}"""
        z = self.speech_encoder(audio)
        prob = torch.softmax(z, dim=-1)
        # 假设输出 [负面, 中性, 正面]
        affect_speech = prob[2].item() - prob[0].item()  # [-1, 1]
        return max(-1.0, min(1.0, affect_speech))

    def fuse_affect(self, desire_affect: float, affect_speech: float,
                    weight: float = None) -> float:
        """多模态情感融合：desire_affect^combined = σ(ω_f · desire_affect + ω_s · affect_speech)"""
        if weight is None:
            weight = self.fusion_weight
        omega_f = weight
        omega_s = 1.0 - weight
        combined = omega_f * desire_affect + omega_s * affect_speech
        # 通过 sigmoid 映射到 [-1, 1] 区间的近似
        desire_affect_combined = torch.tanh(combined).item()
        return desire_affect_combined

    def get_affect_factor(self, affect_combined: float) -> float:
        """η_affect^new = 1 + affect_combined/3 ∈ [2/3, 4/3]"""
        return 1.0 + affect_combined / 3.0
```

### IP-507 PPRA：痛点韧性分析

```python
@dataclass
class PainPointResilienceAnalysis:
    """PPRA：深度痛点分析，追踪风险耦合链条，通过构造因子动态调节阈值"""
    risk_weights: dict = field(default_factory=lambda: {
        'dataset_bias': 0.25,
        'hallucination': 0.20,
        'context_drift': 0.20,
        'gazebo_gap': 0.35
    })
    gamma: float = 0.8  # 韧性敏感度
    pi_threshold: float = 1.5  # Pain 阈值
    delta: float = 0.05  # 阈值调节系数

    def compute_pain_index(self, risk_assessments: dict) -> float:
        """Π_pain = Σ_k λ_k · Risk_k"""
        pi = 0.0
        for k, lam in self.risk_weights.items():
            risk_val = risk_assessments.get(k, 0.0)
            pi += lam * risk_val
        return float(pi)

    def compute_resilience(self, pi_pain: float) -> float:
        """ρ_resilience = 1 / (1 + e^(-γ·(Π_pain - Π_threshold)))"""
        rho = 1.0 / (1.0 + math.exp(-self.gamma * (pi_pain - self.pi_threshold)))
        return float(rho)

    def adjust_threshold(self, tau_demand_v7: float, pi_pain: float) -> float:
        """τ_demand^v8 = τ_demand^v7 · (1 - ρ_resilience · δ)"""
        rho = self.compute_resilience(pi_pain)
        tau_v8 = tau_demand_v7 * (1.0 - rho * self.delta)
        return float(max(tau_v8, 0.1))  # 下界防止阈值归零
```

### IP-508 EFA-v8：七硬门 + 七软因子链

```python
@dataclass
class EvidenceForgingAssemblerV8:
    """EFA-v8：七硬门不变 + 七软因子链 η_g·η_topo·η_interp·η_cmd·η_demand·η_affect·η_RIF·η_construct"""
    fmpp: FlowMatchingProposalPolicyKernel
    lmem: LongTermMemoryEmbeddingConsolidation
    famk: FacialAffectModulationKernel
    ggc: GraspGeometryCutter
    mctm: MobileChassisTopologyMap
    stm: SemanticTrajectoryMapper
    dim: DemandIntentModel
    drc: DemandReasoningChain
    dac: DemandAffectCapture
    rif: ReconstructibleIntentFramework
    esi: EmotionalSpeechIntegration
    ppras: PainPointResilienceAnalysis
    v7: EvidenceForgingAssemblerV7  # 复用七硬门 + 六软因子
    tau_demand: float = 0.7
    tau_affect: float = 0.65
    dataset_D: torch.Tensor | None = None
    hci_context: torch.Tensor | None = None
    audio_S: torch.Tensor | None = None

    def select(self, L: str | None, t_now, context) -> tuple[bool, Trajectory | None, str]:
        """从指令 L 开始 → 最优合规轨迹（v8 需求导向+重构+情感语音+韧性）"""
        # 0. 捕获需求态度（面部 + 语音）
        affect = self.dac.observe(context.face, context.depth_map if hasattr(context, 'depth_map') else None, context.pose if hasattr(context, 'pose') else None)
        affect_speech = self.esi.observe(context.audio if hasattr(context, 'audio') else torch.randn(1, 16000))
        desire_affect_combined = self.dac.fuse_affect(affect, affect_speech)
        eta_affect_new = self.esi.get_affect_factor(desire_affect_combined)

        # 1. RIF 重构评估（关键新增：若模块健康差，则重构 ρ_demand）
        rho_demand, eta_rif = self.rif.forward(
            rho_demand=self.dim.encoder._last_rho if hasattr(self.dim.encoder, '_last_rho') else torch.zeros(128),
            affect=affect,
            affect_speech=affect_speech,
            hci_context=self.hci_context)

        # 2. 若 L 为 None 或 η_demand 低于阈值，触发需求导向回退（含 RIF 重构痕迹）
        # 先计算基于重构后 ρ_demand 的 η_demand
        q_rho = self.dim.encoder(rho_demand, D=self.dataset_D)
        eta_demand = self._compute_demand_score(q_rho)

        # 3. RIF 重构后的阈值调节
        pi_pain = self.ppras.compute_pain_index({
            'dataset_bias': self._assess_dataset_bias(),
            'hallucination': self._assess_hallucination_risk(),
            'context_drift': self._assess_context_drift(),
            'gazebo_gap': self._assess_gazebo_gap()
        })
        tau_demand_v8 = self.ppras.adjust_threshold(self.tau_demand, pi_pain)

        if L is None or eta_demand < tau_demand_v8:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, affect_speech, eta_affect_new, eta_rif)

        # 4. LLM 推理链检查
        chain, eta_demand_from_chain = self.drc.infer(L, context.__dict__, self.hci_context)
        eta_demand_total = max(eta_demand, eta_demand_from_chain)

        if eta_demand_total < tau_demand_v8:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, affect_speech, eta_affect_new, eta_rif)

        # 5. 软因子计算
        q_L = self.stm.forward(L)
        eta_cmd = 1.0 - 0.1 * self.stm.information_entropy(q_L, self.lmem.all_embeddings())
        eta_interp = sigmoid(-self._semantic_traj_distance(q_L) / self.stm.temp)
        eta_topo = self.mctm.query(context.pose)

        # 6. 构建 v6 风格上下文 + 软因子
        s_emo = self.famk.observe(context.face, t_now)
        gamma = self.famk.gamma(s_emo)
        m_topk = self.lmem.retrieve_by_semantic(q_L, k=4)
        t_topo = self.mctm.token(context.pose)
        c = build_ctx(context, s_emo, m_topk, t_topo, q_L)
        cands = self.fmpp.propose(c, K=self.fmpp.K)

        # 7. 软因子滤波（7 项链 + RIF + 构造因子）
        surv = []
        for x in cands:
            if not self.ggc.filter(x):
                continue
            eta_g = self.ggc.quality_factor(x)
            # 七软因子链乘积：η_g·η_topo·η_interp·η_cmd·η_demand·η_affect^new·η_RIF·η_construct
            eta_construct = self._compute_construct_factor()
            eta_total = eta_g * eta_topo * eta_interp * eta_cmd * eta_demand * eta_affect_new * eta_rif * eta_construct
            if self._cheap_gates(x, gamma, eta_total):
                surv.append((x, eta_total))

        if not surv:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, affect_speech, eta_affect_new, eta_rif)

        # 8. 级联筛选（VACK → BCK）
        surv.sort(key=lambda x_e: x_e[1], reverse=True)
        finals = []
        for x, _ in surv[:3]:
            vac = self.v7.vack.evaluate(x, context_with(s_emo), t_now)
            if self.v7.vack.kc_val(vac, tau=gamma['val'] * TAU_VAL5):
                if self.v7._bck_preview(x, gamma):
                    finals.append(x)

        if not finals:
            return self._demand_guided_fallback(rho_demand, t_now, context, affect, affect_speech, eta_affect_new, eta_rif)

        best = max(finals, key=lambda x: self._margin(x))
        return True, best, 'FORGED_CGE_V8'

    def _compute_construct_factor(self) -> float:
        """η_construct = RIF 有效性 × ESI 合规性 的乘积调制"""
        # 从 RIF 和 ESI 的健康状态推导
        rif_healthy = getattr(self, '_last_eta_rif', 1.0)
        affect_combined = getattr(self, '_last_desire_affect_combined', 0.0)
        affect_factor = 1.0 + affect_combined / 3.0  # 近似 η_affect^new
        return rif_healthy * affect_factor

    def _demand_guided_fallback(self, rho_demand, t_now, context, affect,
                                  affect_speech, eta_affect_new, eta_rif) -> tuple:
        """需求导向回退：从需求检索生成行为（含 RIF/ESI 痕迹）"""
        if rho_demand is None:
            return self.v7.select(None, t_now, context)

        q_demand = self.dim.encoder(rho_demand, D=self.dataset_D)
        m_demand = self.lmem.retrieve_by_semantic(q_demand, k=4)
        t_topo = self.mctm.token(context.pose)
        c_demand = (context.obj, context.geo, context.theta_fp, context.task,
                    self.dac.observe(context.face, context.depth_map if hasattr(context, 'depth_map') else None, context.pose if hasattr(context, 'pose') else None),
                    self.esi.observe(context.audio if hasattr(context, 'audio') else torch.randn(1, 16000)),
                    m_demand, context.rho_target, t_topo, q_demand)
        cands = self.fmpp.propose(c_demand, K=self.fmpp.K)
        # 软因子滤波，但 η_demand = 1.0（需求驱动默认通过），η_affect^new 和 η_rif 仍计入
        surviving = [x for x in cands if self.ggc.filter(x) and eta_affect_new > 0.5 and eta_rif > 0.5][:3]
        if not surviving:
            return False, None, 'DEMAND_FALLBACK_FAILED'
        return True, surviving[0], 'DEMAND_GUIDED_FALLBACK'

    def ecs_v8(self, x: Trajectory, n_flow: float, s_emo: SHomo | None, eta_factors: dict) -> float:
        """软评分 ECS_v8 = ECS_v7 · η_RIF · η_affect^new · η_construct"""
        return self.v7.ecs_v7(x, n_flow, s_emo, eta_factors) * eta_factors.get('rif', 1.0) * eta_factors.get('affect_new', 1.0) * eta_factors.get('construct', 1.0)
<!-- ARTIFACT:END -->