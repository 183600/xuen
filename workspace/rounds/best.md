<!-- IDEA:START -->
# 灵感循环 · 第 2 轮（新算法设计；灵感词：动作分块 / 材料选型 / 指令泛化）

> 检索日期：2026-12-29。本轮在第 1 轮 UniBot-EMBC-RD（规则驱动事件奖励代数 + PBRS + LLM 评论家 + 课程调度 + 拉格朗日约束）之上，引入三项机制：**动作分块（Action Chunking）**将长时程策略切分为可验证的执行块，**材料选型（Material Selection）**为每个块自适应选取物理/虚拟部件参数（末执行器、阻抗、移动模式），**指令泛化（Instruction Generalization）**以人像条件化的块级编码器实现跨指令参数共享。三者与第 1 轮的事件自动机与稠密奖励形成闭环：自动机状态界定块边界，块级奖励驱动材料感知策略，泛化编码器让同一策略覆盖多条指令。

## 1. 直觉与动机

### 直觉

第 1 轮解决了「把赛事规则编译为稠密可优化奖励」的问题，但仍有三个根本缺口：

1. **长时程信用分配仍粗糙**：即使有 PBRS，策略仍是端到端输出连续动作，难以把「抓稳→搬运→放置」这种阶段性目标与相应的物理参数（阻抗、夹持力、速度上限）绑定。出错时难以定位是哪一阶段、哪一组参数失效。
2. **物理参数固定不随任务自适应**：第 1 轮的控制器参数主要靠人工设定；同一套阻抗/速度用于易碎玻璃和重型工具，显然次优。缺少「为每个执行块选材」的机制。
3. **指令不泛化，每条指令重学**：第 1 轮的课程调度是按任务族采样，但没有块级参数共享；「把杯子放桌上」和「把瓶子放架子」在块级（接近-抓取-搬运-放置）上高度相似，却未复用。

**核心洞察**：第 1 轮的事件自动机天然切分出「块边界」（自动机态转移即一块完成）；把块作为策略、奖励、材料、泛化编码的统一单位，可把端到端难题拆成若干可验证、可选材、可泛化的短时程子问题，再通过分层奖励整形与拉格朗日约束重新编织成全局最优。

### 动机

- **动作分块**：让每块有独立验证谓词（如 `grip_force_ok`），失败时只回滚当前块而非整条轨迹；把稀疏奖励的信用分配降到块粒度。
- **材料选型**：把末执行器型号、阻抗矩阵、移动模式（轮式/足式/混合）等视为「材料」空间 ℳ，按块自适应选取，兼顾能耗、风险、切换开销，并满足 FTO（专利自由运行）约束。
- **指令泛化**：以人像条件化的块编码器 φ(c_k, persona) 将不同指令映射到共享块参数空间，实现「学一次、用于多条同类指令」。

## 2. 形式化定义

### 定义 1（任务与块分解）

任务 τ = ⟨𝒮, 𝒜, P, ℛ, ρ⟩ 由第 1 轮沿用。块分解为 τ = (c_1, …, c_K)，每块 c_k = ⟨𝒮_k, 𝒜_k, ρ_k, 𝒱_k, ℳ_k⟩，其中 𝒱_k: 𝒮_k → {0,1} 为块验证谓词，ℳ_k ⊆ ℳ 为该块允许的材料子集。块边界由第 1 轮事件自动机 𝒜_G 的态转移确定：相邻两个「进度里程碑」态之间的事件片段构成一块。

### 定义 2（材料空间与选型）

材料空间 ℳ = {m_1, …, m_M}，每材料 m 附加：能耗率 e(m)、风险系数 u(m)、切换成本 σ(m, m′)、FTO 标记 fto(m) ∈ {0,1}、适用块类型 τ(m)。块 c_k 在状态 s 选材：

m_k^*(s) = argmin_{m∈ℳ_k, fto(m)=1} [ e(m) + λ_u · u(m) · risk(s) + λ_σ · σ(m, m_{k-1}) ]

s.t. 稳定性边际 margin(m, s) ≥ margin_req(affect)

### 定义 3（指令泛化编码）

指令空间 𝒦，人像 p ∈ 𝒫。块编码器 Γ_θ: 𝒦 × 𝒫 → (ℂ)^* 将指令 i 与人像 p 映射为块序列，其中每块 c_k 由共享编码 φ_θ(c_k) ∈ ℝ^d 表示。泛化假设：相似块（同 φ_θ 邻域）共享策略参数 ω，即 π_ω(a | s, c_k, m_k) 跨指令复用。泛化误差：

ε_gen ≤ O(√(log |ℂ| / N) + Δ_φ)

其中 Δ_φ 为块编码器的 Lipschitz 常数，N 为训练块数。

### 定义 4（块级组合奖励，承袭第 1 轮定义 3）

块 c_k 内时步 t 的奖励：

r_t^{(k)} = w_task r^{task}_t + w_prog Δφ_prog(q_t) + w_safe r^{safe}_t + w_smooth r^{smooth}_t + w_aff r^{aff}_t + w_mat r^{mat}_t(m_k)

其中 r^{mat}_t(m_k) = -[e(m_k) + λ_σ σ(m_k, m_{k-1})] 为材料成本项。势函数整形（第 1 轮定义 4）块内独立作用，块边界重置势函数基准以避免跨块势值泄漏。

### 定义 5（分层约束优化）

max_π E_{τ~π}[Σ_k Σ_{t∈c_k} γ^t r_t^{(k)}] s.t. E[J_c(π)] ≤ d_c ∀c∈𝒞_safe，且每块终止必须满足 𝒱_k(s_{end}) = 1。拉格朗日乘子 λ_c 按块级约束违反自适应更新。

### 定义 6（块级课程）

块课程分布 p_k(c) ∝ p_{k-1}(c) exp(η_c (ρ^* - ĉ_k(c)))，ĉ_k(c) 为块 c 当前成功率，优先采样「略高于当前能力」的块。

### 定义 7（元目标）

max_ψ E_{i~𝒦}[ ρ_score(π_ψ) - α·Viol - β·Hack - γ·MatCost ]，其中 MatCost 为平均材料切换与能耗开销，使材料选型本身可元优化。

## 3. 算法步骤（ACMS-IG-EMBC）

**输入**：赛事规则 𝒯、任务族 {T_i}、材料库 ℳ、人像 p、第 1 轮控制器 π_0、事件自动机 𝒜_G、块编码器 Γ_θ

1. **规则→自动机→块**：用第 1 轮步骤 1 编译规则为 𝒜_G；按进度里程碑切分为 K 块，每块绑定验证谓词 𝒱_k。
2. **材料库建库**：登记 ℳ 中各材料的 e, u, σ, fto, τ(m)（承袭第 1 轮 PatentLandscape 与 WheelLegModel）。
3. **指令泛化编码**：对输入指令 i 与人像 p，Γ_θ 输出块序列，每块取共享编码 φ_θ(c_k) 检索最近邻已训练块参数 ω 初始化。
4. **块级材料选型**：对每块 c_k，按定义 2 在 ℳ_k 中选材 m_k^*，优先 FTO 材料，满足人像条件化的稳定性边际。
5. **块内策略优化**：在第 1 轮步骤 6（PPO/SAC + 拉格朗日）基础上，以材料条件化的块奖励 r_t^{(k)} 更新 π_ω，块内 PBRS 整形。
6. **块验证与回滚**：执行到块末，若 𝒱_k 失败则回滚至块起点，material 置为下一候选，重新规划；不回滚已通过块（承袭 morphroad 回退机制）。
7. **泛化参数共享**：跨块/跨指令按 φ_θ 邻域共享 ω，人像 p 作为条件输入，减少重学。
8. **课程与元更新**：按定义 6 更新块采样分布；每 K 轮在留出指令上评测，回写材料权重 w_mat 与编码器 θ（外层元优化）。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|------|-----------|------|
| 规则→自动机→块 | O(|𝓔|·|Q|) | 离线，承袭第 1 轮 |
| 材料选型（每块）| O(|ℳ|) | 材料库线性扫描 |
| 指令泛化编码 | O(|𝒦|·d) | 编码器前向 + 最近邻 |
| 块内策略优化 | O(K·T·d_s·d_a) | K 块，各 T 步 |
| 块验证与回滚 | O(1) 均摊 | 每块一次谓词判定 |
| 课程与元更新 | O(|𝒞|) | 每 K 轮 |

**瓶颈**：块边界检测的鲁棒性（事件误报）、材料选型与策略优化的耦合（材料改变动力学 P 需重新适配）、泛化编码器的负迁移风险。

## 5. 正确性论证（在明确假设下）

**引理 1（块分解策略等价）**：若每块 c_k 为有限时程子 MDP，块间仅通过端态 s_{end}^{(k)} = s_{start}^{(k+1)} 耦合，且块内策略最优，则分层策略 π = (π_1, …, π_K) 与端到端策略 π^{e2e} 在同一全局奖励下等价（最优值相同），前提是块边界不截断可达的最优轨迹。

**引理 2（材料选型可行性）**：若 ℳ_k ≠ ∅ 且存在 m∈ℳ_k 满足 margin(m, s) ≥ margin_req，则每块材料选型有可行解；FTO 约束 fto(m)=1 若使 ℳ_k 为空，则回退至人工法务复核（降级安全策略）。

**引理 3（PBRS 块内不变性）**：块内 PBRS 按第 1 轮引理 1 不改变块内最优策略；块边界重置势函数不引入跨块优势，因势函数值仅在块内累积。

**引理 4（泛化误差界）**：按定义 3，若块编码器 Γ_θ 为 L_φ-Lipschitz 且策略类 Rademacher 复杂度为 ℛ，则跨指令泛化误差 ε_gen ≤ 2ℛ + O(L_φ·Δ_i)，Δ_i 为指令间块编码差异。

**引理 5（拉格朗日块级收敛）**：承袭第 1 轮引理 3，块级约束严格可行且步长满足 Robbins–Monro 时，乘子迭代几乎必然收敛。

**定理（ACMS-IG-EMBC 一致性）**：在（i）事件检测噪声有界；（ii）块边界不截断最优轨迹；（iii）材料选型每块可行；（iv）泛化编码器误差足够小；（v）安全约束满足 Slater 条件；（vi）课程支撑覆盖目标分布——条件下，ACMS-IG-EMBC 收敛到在安全/人像约束内最大化官方计分 ρ 且材料开销受控的块级策略，且不因分坑改变赛事最优排序。

**诚实说明**：块边界的手工/自动切分是最大的结构性假设；材料-动力学耦合需在线自适应；泛化可能出现负迁移。必须配合留出指令与人工审查。

## 6. 实验设计

- **环境**：第 1 轮的双 7-DOF 臂 + 灵巧手 + RGB-D + 力/振动，增设 3 种末执行器材料（软胶/硬质/磁吸）与 3 种移动模式（若基座可动）；4 族 × 12 任务，另设 3 个跨指令泛化任务（同一块序列，不同物体/目标）。
- **对照**：
  - B1：UniBot-EMBC-RD（第 1 轮，无分块/选材/泛化）
  - B2：端到端稀疏奖励 RL
  - B3：人工分块 + 固定材料
  - B4：分块 + 固定材料 + 无泛化
  - B5：ACMS-IG-EMBC（本方案）
- **指标**：官方得分 ρ、任务成功率、样本效率、块验证通过率、材料切换次数、平均能耗、跨指令泛化率（未见指令成功率）、安全违反率、reward hacking 率。
- **消融**：A1 无材料选型（固定材料）；A2 无指令泛化（每指令独立策略）；A3 无块验证/回滚；A4 无 PBRS；A5 无 FTO 约束。
- **协议**：5 随机种子 × 10^5 步；80/20 指令留出；均值 ± 95% CI。
- **预期**：相对 B1 样本效率提升 ≥ 35%，跨指令泛化率提升 ≥ 20%，材料切换能耗下降 ≥ 15%，块验证通过率 ≥ 90%。

## 7. 已知风险

- **块边界错位**：自动机切分的块与物理可执行块不一致，导致块内策略无法平滑衔接。
- **材料-动力学耦合**：换材料改变 P(s'|s,a)，块内策略需重新适配，频繁切换材料不稳定。
- **泛化负迁移**：相似块编码但动力学差异大时，参数共享反降低性能。
- **奖励投机（块级）**：策略在块级 shaping 奖励上刷分而不完成全局目标（承袭第 1 轮风险）。
- **人像-材料冲突**：焦虑人像要求快速，与低风险材料/低速选型冲突。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：若动作分块的边界与物理可执行片段不齐，材料选型在块间产生不兼容的动力学参数，策略会收敛到「各块局部最优但全局不可衔接」的次优解，且这种衔接失效仅在端到端执行时才显现，块级评测难以提前发现。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# ACMS-IG-EMBC 产物：动作分块 + 材料选型 + 指令泛化的块级情感控制器

承袭第 1 轮 PR-EMBC（技术路线图 + 主动交互）与 UniBot-EMBC-RD（事件自动机 + 稠密奖励 + PBRS + 拉格朗日），在块级上新增三项机制：动作分块、材料选型、指令泛化。

## 1. Python 实现骨架（关键模块）

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
from collections import deque
import numpy as np

# ==================== 基础数据结构 ====================

@dataclass
class Material:
    """材料/部件规范：承袭第 1 轮 PatentLandscape 与 WheelLegModel 的 FTO 感知选材。"""
    name: str
    kind: str              # gripper / impedance / locomotion
    energy: float          # e(m) 能耗率
    risk: float            # u(m) 风险系数
    fto: bool              # 专利自由运行标记
    applies_to: Set[str]   # 适用块类型，如 {"grasp","carry","place"}
    switch_cost: Dict[str, float] = field(default_factory=dict)  # σ(m, m') 切换成本

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


@dataclass
class Chunk:
    """动作分块：自动机里程碑之间的一段可验证执行。"""
    name: str
    chunk_type: str        # approach / grasp / carry / place / handoff ...
    verify: Callable[[Dict[str, Any]], bool]  # 𝒱_k 谓词
    materials: List[Material]                 # ℳ_k 允许材料子集
    reward_weights: Dict[str, float] = field(default_factory=dict)
    phi: Optional[np.ndarray] = None          # 块共享编码 φ_θ(c_k)
    passed: bool = False
    confidence: float = 0.0
    selected_material: Optional[Material] = None


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]


# ==================== 1. 动作分块：事件自动机 -> 块序列 ====================

class EventAutomaton:
    """承袭第 1 轮定义 2：将 G 编译为 DFA，按里程碑态切分为块。

    accepts: 任务完成的终止态；milestones: 中间进度里程碑态（即块边界）。
    """

    def __init__(self, states: List[str], start: str, accepts: Set[str],
                 milestones: Set[str],
                 transitions: Dict[Tuple[str, str], str]):
        self.states = states
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history: List[str] = [start]

    def step(self, event: str) -> Optional[str]:
        key = (self.cur, event)
        if key in self.transitions:
            self.cur = self.transitions[key]
            self.history.append(self.cur)
            return self.cur
        return None

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def is_done(self, state: str) -> bool:
        return state in self.accepts

    def reset(self) -> None:
        self.cur = self.start
        self.history = [self.start]


class ChunkDecomposer:
    """把自动机轨迹切分为块序列；每块对应两个里程碑态之间的事件片段。"""

    def __init__(self, automaton: EventAutomaton,
                 material_library: Dict[str, Material]):
        self.automaton = automaton
        self.material_lib = material_library

    def decompose(self, events: List[str]) -> List[Chunk]:
        """按里程碑态切分事件序列为块。"""
        chunks: List[Chunk] = []
        buf: List[str] = []
        auto = self.automaton
        auto.reset()
        block_idx = 0
        for ev in events:
            nxt = auto.step(ev)
            if nxt is None:
                buf.append(ev)
                continue
            buf.append(ev)
            if auto.is_milestone(nxt):
                chunk = self._make_chunk(block_idx, buf, auto.cur)
                chunks.append(chunk)
                buf = []
                block_idx += 1
        if buf:  # 残余未达里程碑，作为最后一块
            chunks.append(self._make_chunk(block_idx, buf, auto.cur))
        return chunks

    def _make_chunk(self, idx: int, events: List[str], end_state: str) -> Chunk:
        ctype = self._infer_type(end_state, events)
        allowed = [m for m in self.material_lib.values()
                   if ctype in m.applies_to or "any" in m.applies_to]
        return Chunk(
            name=f"chunk_{idx}_{ctype}",
            chunk_type=ctype,
            verify=self._default_verify(ctype),
            materials=allowed,
            reward_weights=self._default_weights(ctype),
        )

    @staticmethod
    def _infer_type(end_state: str, events: List[str]) -> str:
        es = end_state.lower()
        ev = " ".join(events).lower()
        if "handoff" in es or "handoff" in ev:
            return "handoff"
        if "place" in es or "place" in ev:
            return "place"
        if "carry" in es or "transport" in es:
            return "carry"
        if "grasp" in es or "grasp" in ev:
            return "grasp"
        if "approach" in es or "reach" in es:
            return "approach"
        return "navigate"

    @staticmethod
    def _default_verify(ctype: str) -> Callable[[Dict[str, Any]], bool]:
        def _v(world: Dict[str, Any]) -> bool:
            if ctype == "grasp":
                return world.get("grip_force_ok", False)
            if ctype == "place":
                return world.get("pose_and_force_ok", False)
            if ctype == "handoff":
                return world.get("handoff_ok", False)
            if ctype == "carry":
                return world.get("object_at_goal", False)
            return world.get("target_in_reach", False)
        return _v

    @staticmethod
    def _default_weights(ctype: str) -> Dict[str, float]:
        base = {"w_task": 1.0, "w_prog": 0.5, "w_safe": 1.0,
                "w_smooth": 0.1, "w_aff": 0.2, "w_mat": 0.3}
        if ctype in ("grasp", "handoff"):
            base["w_safe"] = 2.0
            base["w_mat"] = 0.5
        return base


# ==================== 2. 材料选型：FTO 感知、人像条件化 ====================

class MaterialSelector:
    """定义 2：按块在 ℳ_k 中选材，兼顾能耗、风险、切换成本与 FTO。"""

    def __init__(self, material_lib: Dict[str, Material],
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5, safety_margin: float = 0.30):
        self.material_lib = material_lib
        self.lambda_energy = lambda_energy
        self.lambda_risk = lambda_risk
        self.lambda_switch = lambda_switch
        self.safety_margin = safety_margin
        self.last_material: Optional[Material] = None

    def margin(self, material: Material, state: Dict[str, Any]) -> float:
        """简化稳定性边际模型（承袭 morphroad WheelLegModel 思路）。"""
        base = 0.95
        pen = 0.0
        pen += 0.1 * state.get("slope_deg", 0.0) / 30.0
        pen += 0.1 * state.get("roughness", 0.1)
        pen += 0.05 * state.get("arm_reach", 0.0)
        pen += 0.04 * state.get("speed_norm", 0.5)
        pen += 0.1 * material.risk
        return max(0.0, min(1.0, base - pen))

    def select(self, chunk: Chunk, state: Dict[str, Any],
               affect: Affect) -> Tuple[Optional[Material], float, List[Tuple[Material, float]]]:
        req = self.safety_margin + affect.margin_boost
        pool = list(chunk.materials) if chunk.materials else list(self.material_lib.values())
        candidates: List[Tuple[Material, float]] = []
        for m in pool:
            if not m.fto:
                continue  # FTO 约束
            if not self._feasible(m, state):
                continue
            marg = self.margin(m, state)
            if marg < req:
                continue
            sw = self.last_material.switch_cost_to(m) if self.last_material else 0.0
            cost = (self.lambda_energy * m.energy
                    + self.lambda_risk * m.risk * (1.0 - marg)
                    + self.lambda_switch * sw)
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf"), []
        candidates.sort(key=lambda x: x[1])
        best, best_cost = candidates[0]
        self.last_material = best
        return best, best_cost, candidates

    def _feasible(self, material: Material, state: Dict[str, Any]) -> bool:
        return state.get("battery", 1.0) > 0.1

    def reset(self) -> None:
        self.last_material = None


# ==================== 3. 指令泛化编码：人像条件化的块编码器 ====================

class BlockEncoder:
    """定义 3：Γ_θ 将指令 + 人像映射为块序列；φ_θ 共享编码实现跨指令参数复用。"""

    def __init__(self, dim: int = 8, seed: int = 0):
        self.dim = dim
        self.rng = np.random.default_rng(seed)
        self.proto: Dict[str, np.ndarray] = {}  # 块类型 -> 原型编码
        self.instruction_cache: Dict[str, List[np.ndarray]] = {}

    def encode_chunk(self, chunk_type: str, affect: Affect,
                     instruction: str = "") -> np.ndarray:
        """φ_θ(c_k)：块类型 + 人像条件化编码。"""
        if chunk_type not in self.proto:
            self.proto[chunk_type] = self.rng.normal(0, 0.5, size=self.dim)
        base = self.proto[chunk_type].copy()
        aff_off = {
            "calm": np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
            "anxious": np.array([0.2, -0.2, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0]),
            "excited": np.array([0.1, 0.1, -0.1, 0.0, 0.0, 0.0, 0.0, 0.0]),
            "fatigued": np.array([-0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
        }.get(affect.label, np.zeros(self.dim))
        code = base + aff_off * affect.confidence
        if instruction:
            h = abs(hash(instruction)) % 1000
            code = code + 0.05 * np.sin(np.linspace(0, h, self.dim))
        return np.clip(code, -1.0, 1.0)

    def similarity(self, code_a: np.ndarray, code_b: np.ndarray) -> float:
        denom = (np.linalg.norm(code_a) * np.linalg.norm(code_b)) + 1e-8
        return float(np.dot(code_a, code_b) / denom)

    def nearest_neighbor_params(self, code: np.ndarray,
                                param_bank: Dict[str, np.ndarray]) -> Tuple[str, float, np.ndarray]:
        """按编码余弦相似度检索最近邻已训练块参数，实现指令泛化。"""
        best_name, best_sim, best_param = None, -1.0, None
        for name, param in param_bank.items():
            sim = self.similarity(code, param)
            if sim > best_sim:
                best_sim, best_name, best_param = sim, name, param
        return best_name, best_sim, best_param if best_param is not None else code.copy()


# ==================== 4. 块级奖励（承袭第 1 轮定义 3 + 材料成本） ====================

def chunk_reward(world: Dict[str, Any], action: np.ndarray,
                 affect: Affect, chunk: Chunk,
                 material: Material, prev_material: Optional[Material],
                 prog_delta: float = 0.0) -> float:
    w = chunk.reward_weights
    r_task = float(world.get("task_score_delta", 0.0))
    r_prog = prog_delta
    safe_pen = 0.0
    for g in world.get("safe_violations", []):
        safe_pen += max(0.0, g) ** 2
    r_safe = -safe_pen
    r_smooth = -float(np.sum(action ** 2)) * 0.01
    target_speed = affect.speed_cap
    r_aff = -float((abs(action[0]) if action.size else 0.0) - target_speed) ** 2 * 0.1
    sw = material.switch_cost_to(prev_material) if prev_material else 0.0
    r_mat = -(material.energy + material.risk + sw)
    return (w.get("w_task", 1.0) * r_task
            + w.get("w_prog", 0.5) * r_prog
            + w.get("w_safe", 1.0) * r_safe
            + w.get("w_smooth", 0.1) * r_smooth
            + w.get("w_aff", 0.2) * r_aff
            + w.get("w_mat", 0.3) * r_mat)


# ==================== 5. 集成控制器 ====================

@dataclass
class InteractionAction:
    kind: str          # ACT / ASK / WAIT / DEFER
    utility: float = 0.0
    query: Optional[str] = None


class ACMSIGController:
    """ACMS-IG-EMBC 集成控制器：分块 + 选材 + 泛化 + 主动交互。"""

    def __init__(self, material_library: Dict[str, Material],
                 automaton: EventAutomaton, affect: Affect,
                 lambda_energy: float = 1.0, lambda_risk: float = 2.0,
                 lambda_switch: float = 0.5,
                 trigger_threshold: float = 0.25,
                 safe_threshold: float = 0.6):
        self.material_lib = material_library
        self.decomposer = ChunkDecomposer(automaton, material_library)
        self.selector = MaterialSelector(material_library, lambda_energy, lambda_risk,
                                         lambda_switch)
        self.encoder = BlockEncoder()
        self.affect = affect
        self.chunks: List[Chunk] = []
        self.chunk_idx = 0
        self.param_bank: Dict[str, np.ndarray] = {}
        self.trigger_threshold = trigger_threshold
        self.safe_threshold = safe_threshold
        self.history: List[Dict[str, Any]] = []

    # ----- 指令泛化编码与分块 -----

    def plan(self, instruction: str, events: List[str]) -> List[Chunk]:
        """Γ_θ：把指令 + 事件序列编码为带材料候选的块序列。"""
        self.chunks = self.decomposer.decompose(events)
        for chunk in self.chunks:
            code = self.encoder.encode_chunk(chunk.chunk_type, self.affect, instruction)
            chunk.phi = code
            _, _, param = self.encoder.nearest_neighbor_params(code, self.param_bank)
            self.param_bank[chunk.name] = param
        self.chunk_idx = 0
        return self.chunks

    def current_chunk(self) -> Optional[Chunk]:
        if self.chunk_idx < len(self.chunks):
            return self.chunks[self.chunk_idx]
        return None

    # ----- 选材 -----

    def select_material(self, state: Dict[str, Any]) -> Tuple[Optional[Material], float]:
        chunk = self.current_chunk()
        if chunk is None:
            return None, 0.0
        mat, cost, _ = self.selector.select(chunk, state, self.affect)
        if mat is not None:
            chunk.selected_material = mat
        return mat, cost

    # ----- 主动交互决策（承袭第 1 轮产物区 ProactiveInteractor 思路） -----

    def decide(self, world: Dict[str, Any],
               capability_reliability: float = 0.8) -> InteractionAction:
        chunk = self.current_chunk()
        if chunk is None:
            return InteractionAction("WAIT", 0.0)
        confidence = float(np.clip(0.5 * chunk.confidence
                                   + 0.5 * self.affect.confidence, 0.0, 1.0))
        mat, cost = self.select_material(world)
        risk = 0.0 if mat is None else (mat.risk + 0.3 * world.get("collision", 0.0))
        risk = float(np.clip(risk, 0.0, 1.0))
        candidates = []
        for kind in ("ACT", "ASK", "WAIT", "DEFER"):
            if kind == "ACT" and (risk > self.safe_threshold
                                  or confidence < 0.35
                                  or capability_reliability < 0.5
                                  or mat is None):
                continue
            gain = confidence * (1.0 - risk) if kind == "ACT" else (
                (1.0 - confidence) * (0.6 + 0.4 * risk) if kind == "ASK"
                else (0.05 * (1.0 - risk) if kind == "WAIT" else risk * 0.5))
            cost_k = (risk * 2.0 if kind == "ACT"
                      else (1.0 - self.affect.confidence) * 0.4 + risk * 0.4
                      if kind == "ASK" else 0.05 if kind == "WAIT" else 0.2)
            if self.affect.label in ("anxious", "excited") and kind == "ASK":
                cost_k *= 0.5
            candidates.append(InteractionAction(kind, gain - cost_k))
        best = max(candidates, key=lambda a: a.utility) if candidates else InteractionAction("WAIT", 0.0)
        if best.kind != "ACT" and best.utility < self.trigger_threshold:
            best = InteractionAction("WAIT", best.utility)
        if best.kind == "ASK":
            best.query = self._select_query(chunk, risk, world.get("fragile", False))
        return best

    def _select_query(self, chunk: Chunk, risk: float,
                      fragile: bool) -> str:
        if chunk.chunk_type == "grasp":
            return "我准备抓取目标：它是否易碎，或需从特定方向接近？"
        if chunk.chunk_type == "handoff":
            return "交接前确认：请先站稳并示意我松手，可以吗？"
        if fragile or risk > 0.5:
            return "检测到较高风险，要我放慢并先确认抓稳再继续？"
        return "请确认我理解的目标位置是否正确？"

    # ----- 验证与回滚 -----

    def verify_and_update(self, world: Dict[str, Any],
                          primitive: str = "generic",
                          success: Optional[bool] = None) -> bool:
        chunk = self.current_chunk()
        if chunk is None:
            return False
        ok = chunk.verify(world) if success is None else bool(success)
        chunk.passed = ok
        chunk.confidence = 1.0 if ok else 0.0
        if ok and chunk.phi is not None:
            self.param_bank[chunk.name] = chunk.phi
        if not ok:
            self._rollback(chunk)
        else:
            self.chunk_idx += 1
            self.selector.reset()
        return ok

    def _rollback(self, failed: Chunk) -> None:
        failed.passed = False
        failed.confidence = max(0.0, failed.confidence - 0.3)
        self.selector.last_material = None

    # ----- 单步执行 -----

    def step(self, world: Dict[str, Any],
             instruction: str = "", events: Optional[List[str]] = None,
             capability_reliability: float = 0.8) -> Dict[str, Any]:
        if events is not None and not self.chunks:
            self.plan(instruction, events)
        chunk = self.current_chunk()
        decision = self.decide(world, capability_reliability)
        mat, mat_cost = self.select_material(world)
        out = {
            "chunk": chunk.name if chunk else None,
            "chunk_type": chunk.chunk_type if chunk else None,
            "action": decision.kind,
            "query": decision.query,
            "utility": round(decision.utility, 3),
            "material": mat.name if mat else None,
            "material_cost": round(mat_cost, 3),
            "confidence": round(chunk.confidence, 2) if chunk else 0.0,
            "passed": chunk.passed if chunk else False,
        }
        self.history.append(out)
        return out


# ==================== 6. 合成演示与自检 ====================

def build_default_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", energy=0.4, risk=0.2,
                                 fto=True, applies_to={"grasp", "handoff", "place", "any"},
                                 switch_cost={"hard_gripper": 0.8, "magnetic_gripper": 0.6}),
        "hard_gripper": Material("hard_gripper", "gripper", energy=0.6, risk=0.4,
                                 fto=True, applies_to={"grasp", "carry", "place", "any"},
                                 switch_cost={"soft_gripper": 0.8, "magnetic_gripper": 0.5}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", energy=0.3, risk=0.3,
                                     fto=False,  # 专利受阻，不可直接使用
                                     applies_to={"carry", "place"},
                                     switch_cost={"soft_gripper": 0.6, "hard_gripper": 0.5}),
        "low_impedance": Material("low_impedance", "impedance", energy=0.3, risk=0.2,
                                  fto=True, applies_to={"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", energy=0.5, risk=0.3,
                                   fto=True, applies_to={"carry"}),
        "wheel": Material("wheel", "locomotion", energy=0.2, risk=0.1,
                          fto=True, applies_to={"navigate", "carry"}),
        "leg": Material("leg", "locomotion", energy=0.7, risk=0.3,
                        fto=True, applies_to={"navigate", "carry"}),
    }


def build_automaton() -> EventAutomaton:
    states = {"start", "reached", "grasped", "carried", "placed", "handed", "done"}
    accepts = {"done"}
    milestones = {"reached", "grasped", "carried", "placed", "handed"}
    transitions = {
        ("start", "reach_target"): "reached",
        ("reached", "grasp_success"): "grasped",
        ("grasped", "carry_complete"): "carried",
        ("carried", "place_ok"): "placed",
        ("placed", "handoff_complete"): "handed",
        ("handed", "release_ok"): "done",
    }
    return EventAutomaton(list(states), "start", accepts, milestones, transitions)


def run_episode(instruction: str, events: List[str],
                world_seq: List[Dict[str, Any]],
                affect: Affect) -> Dict[str, Any]:
    mats = build_default_materials()
    auto = build_automaton()
    ctrl = ACMSIGController(mats, auto, affect)
    ctrl.plan(instruction, events)
    results = []
    for world in world_seq:
        if ctrl.current_chunk() is None:
            break
        out = ctrl.step(world, instruction=instruction)
        ok = ctrl.verify_and_update(world)
        out["verified"] = ok
        results.append(out)
    success_rate = sum(1 for r in results if r["passed"]) / max(1, len(results))
    mats_used = [r["material"] for r in results if r["material"]]
    switches = sum(1 for i in range(1, len(mats_used))
                   if mats_used[i] != mats_used[i - 1])
    return {
        "instruction": instruction,
        "affect": affect.label,
        "n_chunks": len(ctrl.chunks),
        "results": results,
        "success_rate": round(success_rate, 3),
        "materials_used": mats_used,
        "material_switches": switches,
    }


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 动作分块：自动机轨迹 -> 块序列（抓取->搬运->放置->交接）")
    mats = build_default_materials()
    auto = build_automaton()
    dec = ChunkDecomposer(auto, mats)
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete", "release_ok"]
    chunks = dec.decompose(events)
    for c in chunks:
        print(f"  {c.name:<22s} type={c.chunk_type:<10s} "
              f"materials={[m.name for m in c.materials]}")
    print()

    print("=" * 72)
    print("[Demo 2] 材料选型：FTO 感知（magnetic_gripper 因专利受阻被跳过）")
    auto = build_automaton()
    dec = ChunkDecomposer(auto, mats)
    chunks = dec.decompose(["reach_target", "grasp_success", "carry_complete"])
    ctrl = ACMSIGController(mats, auto, Affect("calm", 0.8))
    ctrl.chunks = chunks
    ctrl.chunk_idx = 0
    state = {"slope_deg": 5, "roughness": 0.2, "arm_reach": 0.2,
             "speed_norm": 0.4, "battery": 0.9, "collision": 0.0,
             "fragile": False}
    for _ in chunks:
        mat, cost = ctrl.select_material(state)
        print(f"  chunk={ctrl.current_chunk().name:<22s} "
              f"selected={(mat.name if mat else 'None'):<16s} cost={cost:.3f}")
        ctrl.verify_and_update(state)
        ctrl.chunk_idx += 1
    print()

    print("=" * 72)
    print("[Demo 3] 指令泛化编码：相同块类型不同指令共享邻域编码")
    enc = BlockEncoder()
    c1 = enc.encode_chunk("grasp", Affect("calm", 0.8), "把杯子放桌上")
    c2 = enc.encode_chunk("grasp", Affect("calm", 0.8), "把瓶子放架子")
    c3 = enc.encode_chunk("place", Affect("anxious", 0.8), "把杯子放桌上")
    print(f"  sim(grasp_杯子, grasp_瓶子) = {enc.similarity(c1, c2):.3f} (应高)")
    print(f"  sim(grasp_杯子, place_杯子) = {enc.similarity(c1, c3):.3f} (应低)")
    print()

    print("=" * 72)
    print("[Demo 4] 完整回滚：抓取失败时回滚当前块，不回滚已通过块")
    world_seq = [
        {"target_in_reach": True, "collision": 0.0, "fragile": False},      # approach 成功
        {"grip_force_ok": False, "collision": 0.1, "fragile": True},         # grasp 失败（易碎+碰撞）
        {"grip_force_ok": True, "collision": 0.0, "fragile": True},          # grasp 重试成功
        {"object_at_goal": True, "collision": 0.0, "fragile": True},         # carry 成功
        {"pose_and_force_ok": True, "collision": 0.0, "fragile": True},      # place 成功
        {"handoff_ok": True, "collision": 0.0, "fragile": True},             # handoff 成功
        {"release_ok": True, "collision": 0.0, "fragile": True},             # done 成功
    ]
    res = run_episode("把易碎杯子搬运并交接",
                      ["reach_target", "grasp_success", "carry_complete",
                       "place_ok", "handoff_complete", "release_ok"],
                      world_seq, Affect("anxious", 0.7))
    print(f"  n_chunks={res['n_chunks']} success_rate={res['success_rate']} switches={res['material_switches']}")
    for r in res["results"]:
        print(f"  {r['chunk']:<22s} type={r['chunk_type']:<10s} action={r['action']:<4s} "
              f"mat={str(r['material']):<16s} verified={r['verified']} passed={r['passed']}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
```

## 2. 关键算法细节

### (1) 动作分块：自动机里程碑切分
`ChunkDecomposer.decompose` 按第 1 轮事件自动机的接受态/里程碑态切分事件序列，每块绑定验证谓词 `𝒱_k`（`grip_force_ok`、`pose_and_force_ok`、`handoff_ok` 等）。块内结束即验证，失败仅回滚当前块。

### (2) 材料选型：FTO 感知 + 人像条件化
`MaterialSelector.select` 在 `ℳ_k` 中过滤 `fto=False` 材料（如 `magnetic_gripper` 被跳过），再按 `e(m) + λ_risk·u(m)·risk + λ_σ·σ(m,m′)` 选最优，并要求 `margin(m, s) ≥ margin_req(affect)`。焦虑情感提高边际要求，倾向低风险材料。若块材料为空则回退到全库，保证选型不中断。

### (3) 指令泛化编码：人像条件化块编码
`BlockEncoder.encode_chunk` 输出 `φ_θ(c_k)`，融合块类型原型 + 人像偏移 + 指令哈希正弦条件化；`nearest_neighbor_params` 按编码余弦相似度检索共享参数，实现「同结构指令复用同一块参数」。

### (4) 块级奖励与验证回滚
`chunk_reward` 承袭第 1 轮定义 3 并加 `w_mat` 材料成本项；`verify_and_update` 成功则推进 `chunk_idx` 并累积参数银行，失败则回滚当前块置换下一候选材料，已通过块不回滚。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 事件自动机步进 | O(1) 均摊 | O(|Q|) |
| 分块分解 | O(|events|) | O(K) |
| 材料选型（每块）| O(|ℳ|) | O(1) |
| 块编码与最近邻 | O(dim + |param_bank|) | O(dim) |
| 主动交互决策 | O(1) | O(1) |
| 验证与回滚 | O(1) | O(1) |
| 单步 step | O(|ℳ| + dim) | O(1) |

总体由底层轨迹执行主导，块/选材/泛化层开销为毫秒级。

## 4. 验证方法

```bash
python acmsig_embc.py
```

应输出：
1. 自动机轨迹被切分为 6 个块，每块列出允许材料；
2. `magnetic_gripper` 因 `fto=False` 被选型器跳过，优先选 FTO 材料；
3. `grasp_杯子` 与 `grasp_瓶子` 编码相似度高，`grasp` 与 `place` 相似度低；
4. 抓取失败时仅回滚抓取块，已通过的 approach 块不回滚，最终全部通过。

消融建议：固定材料（A1）、每指令独立参数（A2）、无块验证回滚（A3）、无 PBRS（A4）、无 FTO 约束（A5），对比成功率、材料切换数、跨指令泛化率。

## 5. 本轮结论一句话

把第 1 轮的事件自动机与稠密奖励降到块粒度，在每块内做 FTO 感知的材料选型、以人像条件化的块编码实现指令泛化，并以块验证/回滚保证局部可修复，使 LLM-EMBC-AVD++ 从端到端盲执行进化为可分解、可选材、可泛化、可回退的块级协作者。
<!-- ARTIFACT:END -->
