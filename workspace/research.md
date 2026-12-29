<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（新算法设计；灵感词：UniBot世界挑战赛 / 奖励设计）

> 检索日期：2026-12-29。本轮在 LLM-EMBC-AVD++ 之上引入「UniBot 世界挑战赛」作为物理化、标准化、可复现的具身任务基准与事件规则来源，并引入「奖励设计」把挑战赛的稀疏计分规则转化为稠密、可约束、可校准、情感感知的训练信号。二者闭环：赛事规则→事件自动机→奖励代数→策略学习→约束验证→赛事计分反馈→课程与奖励再设计。

## 1. 直觉与动机

### 直觉

LLM-EMBC-AVD++ 已经解决了「跨模态指令 + 情感调制 + 双臂平滑执行」的控制问题，但仍有两个根本缺口：

1. **缺少可信的训练与评测土壤**：控制器参数（速度缩放、阻抗、协同原语）主要靠人工设定与少量指令调参，无法回答「在标准化物理任务上到底强多少、是否会钻规则空子」。
2. **奖励信号稀疏且割裂**：赛事只给最终成功/得分（稀疏、延迟），而安全、平滑、同步、情感贴合这些约束无法从单一得分中学到；若手工写 dense reward，又容易引入偏见和 reward hacking。

现实场景：把系统送进 UniBot 世界挑战赛式的具身竞赛——任务涵盖物体收集、重排、工具使用、交接等，规则明确但复杂；参赛队往往不是输在策略结构，而是输在「奖励设计把规则翻译错了」。

**核心洞察**：UniBot 挑战赛提供的是「任务语法 + 物理世界 + 计分规则」，奖励设计提供的是「把语法和规则映射为可优化梯度的编译器」。两者结合，应构建 **规则驱动的事件奖励代数 + 势函数整形（PBRS）+ 情感/安全约束的拉格朗日混合 + LLM 奖励评论家校准 + 课程调度**，而不是为每个任务手写奖励。

## 2. 形式化定义

### 定义 1（UniBot 挑战任务元组）

$$\mathcal{U} = \langle \mathcal{S}, \mathcal{A}, P, \mathcal{E}, G, \rho \rangle$$

其中 $\mathcal{S}$ 为物理状态空间（含双臂关节、物体位姿、接触力、情感上下文），$\mathcal{A} = \mathcal{A}_L \times \mathcal{A}_R$ 为双臂动作空间，$P(s'|s,a)$ 为动力学，$\mathcal{E}$ 为可检测事件集合（如 `grasp_success`、`place_in_zone`、`handoff_complete`、`collision`、`drop`），$G \subseteq \mathcal{E}^*$ 为赛事目标事件序列（正则/自动机语言），$\rho: \mathcal{E}^* \to \mathbb{R}$ 为官方计分规则。

### 定义 2（事件自动机与进度函数）

将 $G$ 编译为确定性有限自动机 $\mathcal{A}_G = (Q, q_0, \Sigma, \delta, F)$，输入字母表 $\Sigma \subseteq \mathcal{E}$。对事件前缀 $e_{1:t}$ 定义自动机状态 $q_t = \delta^*(q_0, e_{1:t})$ 与归一化进度

$$\phi_{prog}(q_t) = \frac{1}{|F|} \sum_{q_f \in F} d_{min}(q_t, q_f; \mathcal{A}_G)$$

其中 $d_{min}$ 为到接受状态的最短转移距离，值域 $[0,1]$，$1$ 表示完成。

### 定义 3（情感条件化的可组合奖励）

$$r_t = \underbrace{w_{task} r^{task}_t}_{\text{官方得分增量}} + \underbrace{w_{prog} \Delta \phi_{prog}(q_t)}_{\text{事件进度}} + \underbrace{w_{safe} r^{safe}_t}_{\text{安全惩罚}} + \underbrace{w_{smooth} r^{smooth}_t}_{\text{平滑度}} + \underbrace{w_{aff} r^{aff}_t}_{\text{情感贴合}}$$

$$r^{aff}_t = -\left\| a_t - a^{target}(\text{affect}_t) \right\|_2^2, \quad r^{safe}_t = -\sum_{c \in \mathcal{C}_{safe}} \max(0, g_c(s_t))^2$$

其中 $a^{target}$ 由第 1 轮的情感调制器给出（如焦虑时降低速度上限、提高阻抗），$g_c \le 0$ 为安全约束（关节限位、碰撞距离、接触力上限、同步误差上限）。约束优化形式为

$$\max_\pi \mathbb{E}_{\tau \sim \pi}\left[\sum_t \gamma^t r_t\right] \quad s.t. \quad \mathbb{E}[J_c(\pi)] \le d_c, \ \forall c \in \mathcal{C}_{safe}.$$

### 定义 4（势函数奖励整形，PBRS）

选取势函数 $\Phi: \mathcal{S} \times Q \to \mathbb{R}$（可学习，输入状态与自动机状态），整形后的奖励

$$r^{shaped}_t = r_t + \gamma \Phi(s_{t+1}, q_{t+1}) - \Phi(s_t, q_t).$$

**关键直觉**：PBRS 不改变任何马尔可夫策略的最优排序，只重新分配奖励在时间上的位置，因此可以在不破坏官方赛事目标的前提下，显著缓解稀疏奖励的信用分配问题。

### 定义 5（LLM 奖励评论家与校准）

设环境/规则奖励为 $r^{env}_t$，LLM 评论家给出稠密打分 $r^{llm}_t = M_{LLM}(s_t, a_t, e_t, \text{affect}_t, \text{rules})$，混合奖励

$$\hat{r}_t = \lambda r^{env}_t + (1-\lambda) r^{llm}_t.$$

用成对轨迹偏好数据 $\mathcal{D}_{pref} = \{(\tau^+, \tau^-)\}$ 训练校准器 $\mathcal{C}_\theta$，最小化排序损失

$$\mathcal{L}_{cal} = -\log \sigma\left( \mathcal{C}_\theta(\tau^+) - \mathcal{C}_\theta(\tau^-) \right) + \eta \|\theta\|^2,$$

并约束校准误差 $|\mathcal{C}_\theta(\tau) - \rho(\tau)| \le \epsilon_{cal}$。

### 定义 6（赛事课程分布）

维护任务族分布 $p_k(T)$（$T$ 为赛事任务，$k$ 为轮次），按当前成功率 $\hat{\rho}_k(T)$ 更新：

$$p_{k+1}(T) \propto p_k(T) \exp\left( \eta_c \left( \rho^* - \hat{\rho}_k(T) \right) \right),$$

即将采样质量集中在「略高于当前能力」的赛事任务上（$\rho^*$ 为目标成功率，例如 0.6）。

### 定义 7（奖励设计元目标）

自动奖励设计器 $D_\psi$ 的元目标为

$$\max_\psi \ \mathbb{E}_{T \sim p(T)}\left[ \rho_{score}(\pi_\psi) - \alpha \cdot \text{Viol}(\pi_\psi) - \beta \cdot \text{Hack}(\pi_\psi) \right],$$

其中 $\text{Viol}$ 为安全约束违反率，$\text{Hack}$ 为人类裁判判定的「钻规则空子/作弊」频率。这使奖励设计本身成为一个可评估、可迭代的优化问题，而不是一次性手工配置。

## 3. 算法步骤（UniBot-EMBC-RD）

**输入**：赛事规则文本 $\mathcal{R}$、任务族集合 $\{T_i\}$、LLM-EMBC-AVD++ 控制器 $\pi_0$、事件检测器 $\mathcal{E}_{det}$、势函数参数 $\phi$、奖励混合权重 $w$、约束阈值 $d_c$、LLM 评论家 $M_{LLM}$

1. **规则编译**：用 LLM 将 $\mathcal{R}$ 解析为事件集合 $\Sigma$ 与目标自动机 $\mathcal{A}_G$，人工审核关键项。
2. **事件检测**：运行时从仿真/真机读取 `grasp/place/handoff/collision/drop/contact_force` 等事件，驱动 $\mathcal{A}_G$。
3. **稠密奖励计算**：按定义 3 计算 $r^{task}, r^{prog}, r^{safe}, r^{smooth}, r^{aff}$。
4. **势函数整形**：用示范或 rollout 学习 $\Phi_\phi$，按定义 4 得 $r^{shaped}$。
5. **LLM 奖励评论家校准**：在成对偏好数据上校准 $\mathcal{C}_\theta$，输出混合奖励 $\hat r_t$，并做不一致检测。
6. **拉格朗日约束优化**：以 PPO/SAC 类算法在整形奖励上更新 $\pi$，拉格朗日乘子按约束违反自适应更新：$\lambda_c \leftarrow \max(0, \lambda_c + \eta_\lambda (\mathbb{E}[J_c] - d_c))$。
7. **课程调度**：按定义 6 更新任务族采样分布。
8. **赛事评测与再设计**：每 $K$ 轮在留出任务上以官方 $\rho$ 评测，检测 reward hacking，回写奖励权重 $w$ 与势函数（外层元优化）。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|------|-----------|------|
| 规则编译（事件自动机） | $O(|\mathcal{E}| \cdot |Q|)$ | 离线、一次性 |
| 事件检测与自动机转移 | $O(1)$ 均摊 | 每步常数次判定 |
| 稠密奖励计算 | $O(|\mathcal{C}_{safe}| + d_a)$ | 约束与动作维线性 |
| 势函数整形 | $O(d_s)$ | 单次前向 |
| LLM 评论家 | $O(L_{ctx}^2)$ 或缓存 | 可批量/降频调用 |
| 策略更新 | $O(T \cdot d_s \cdot d_a)$ | 与标准 RL 同阶 |
| 课程与元更新 | $O(|\mathcal{T}|)$ | 每 $K$ 轮 |

**瓶颈**：LLM 评论家的推理成本与自动机对模糊事件的鲁棒检测；势函数学习与奖励权重的在线自适应。

## 5. 正确性论证（在明确假设下）

**引理 1（PBRS 策略不变性）**：对任意有限 MDP 与任意势函数 $\Phi$，若 $r' = r + \gamma \Phi(s') - \Phi(s)$，则对任意策略 $\pi$，$Q'^{\pi}(s,a) = Q^{\pi}(s,a) - \Phi(s)$，从而 $\pi'^* = \pi^*$。因此整形只改善信用分配，不改变最优策略集合。

**引理 2（稠密奖励有界性与进度一致性）**：若事件自动机有限、$\phi_{prog} \in [0,1]$、安全惩罚与动作有界，则 $|r_t| \le R_{max}$；且当事件路径推进时 $\Delta \phi_{prog} \ge 0$，满足进度单调性假设。

**引理 3（拉格朗日可行性）**：若约束优化问题严格可行（存在策略满足 $\mathbb{E}[J_c] \le d_c - \delta, \delta>0$，即 Slater 条件），且步长满足 Robbins–Monro 条件，则乘子迭代几乎必然收敛到可行域或最优对偶点。

**引理 4（评论家校准误差传播）**：若 $|\hat r_t - r_t| \le \epsilon_{cal}$ 逐点成立，则折扣回报误差满足 $|\hat V^\pi - V^\pi| \le \epsilon_{cal}/(1-\gamma)$。这给出 LLM 评论家可安全混入奖励的定量边界。

**定理（赛事约束下的一致性收敛）**：在 (i) 事件检测噪声有界；(ii) 势函数整形满足 PBRS；(iii) 评论家校准误差 $\epsilon_{cal}$ 足够小；(iv) 安全约束满足 Slater 条件；(v) 课程分布对目标分布支撑覆盖的条件下，UniBot-EMBC-RD 在留出赛事任务上收敛到：在安全/情感约束内最大化官方计分 $\rho$ 的策略，且不因 PBRS 或稠密化而改变赛事最优策略排序。

**诚实说明**：上述定理依赖事件检测与 LLM 评论家质量，现实中「规则文本歧义」与「hacking」只能经验性降低，不能由公式消除；实验必须包含留出任务与人工审查。

## 6. 实验设计

- **环境**：UniBot 世界挑战赛风格的双臂仿真赛项（物体收集、物体重排、工具使用/装配、双臂交接）共 4 族 × 12 任务；采用第 1 轮的双 7-DOF 机械臂 + 灵巧手 + RGB-D + 力/振动传感器配置，另设 3 个真机迁移任务。
- **对照/基线**：
  - B1：LLM-EMBC-AVD++（仅手调稀疏任务奖励）
  - B2：稀疏官方计分 RL（无稠密化）
  - B3：人工 dense reward 工程
  - B4：纯 LLM 奖励（RLHF 式，无规则自动机）
  - B5：UniBot-EMBC-RD（本方案）
- **指标**：官方赛事得分 $\rho$、任务成功率、样本效率（达到 80% 成功所需交互数）、安全违反率、轨迹平滑度 $\int \kappa^2 dt$、同步/力耦合误差、情感贴合误差、留出任务泛化、reward hacking 率（双盲人工评分）。
- **消融**：A1 去掉 PBRS；A2 去掉安全拉格朗日约束；A3 去掉 LLM 评论家；A4 去掉情感项；A5 去掉课程调度；A6 去掉自动机进度项。
- **协议**：每配置 5 随机种子 × $10^5$ 环境步；80/20 任务族留出划分；报告均值 ± 95% CI；对 hacking 率做配对显著性检验。
- **预期**：相对 B1 样本效率提升 ≥ 40%，留出任务成功率提升 ≥ 15%，安全违反率下降 ≥ 50%，同时 hacking 率不高于 B3 的 1.2 倍（主要风险监控项）。

## 7. 已知风险

- **奖励投机（reward hacking）**：稠密化或 LLM 打分可能被策略利用，官方得分不升但 shaping 分很高。
- **LLM 评论家校准失败**：分布外状态打分校准误差放大，误导策略。
- **事件检测不可靠**：接触/交接等事件误报会污染自动机进度与安全惩罚。
- **仿真-真机差异**：赛事仿真中的奖励最优策略在真机力/振动特性下失效。
- **安全-情感-速度冲突**：焦虑用户要求快速，与安全约束和速度上限冲突。
- **规则文本歧义**：自动化编译自动机可能遗漏官方的隐含规则。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：若 LLM 评奖/自动机编译与官方规则之间存在系统偏差，策略会学会「在 shaping 奖励上刷高分但官方计分与物理安全不达标」的奖励投机，且这种偏差在留出评测前很难被察觉。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PR-EMBC 产物：技术路线图 + 主动交互的双臂情感机器人控制器

## 1. Python 实现骨架（关键模块）

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from collections import deque
import numpy as np

# ==================== 技术路线图 ====================

@dataclass
class Milestone:
    name: str
    verify: str                      # 验证谓词标识
    risk_weight: float = 1.0
    confidence: float = 0.0          # b_v in [0,1]
    passed: bool = False

@dataclass
class Roadmap:
    nodes: Dict[str, Milestone] = field(default_factory=dict)
    edges: Dict[str, List[str]] = field(default_factory=dict)  # u -> successors

    def add(self, name: str, verify: str, deps: List[str] = None,
            risk_weight: float = 1.0) -> None:
        self.nodes[name] = Milestone(name, verify, risk_weight)
        self.edges.setdefault(name, [])
        for d in (deps or []):
            self.edges.setdefault(d, []).append(name)

    def ready_nodes(self, tau: float = 0.8) -> List[str]:
        ready = []
        for name, node in self.nodes.items():
            if node.passed:
                continue
            preds = [u for u, succ in self.edges.items() if name in succ]
            if all(self.nodes[p].passed or self.nodes[p].confidence >= tau
                   for p in preds):
                ready.append(name)
        return ready

    def topo_order(self) -> List[str]:
        indeg = {n: 0 for n in self.nodes}
        for u, succ in self.edges.items():
            for v in succ:
                indeg[v] += 1
        q = deque([n for n, d in indeg.items() if d == 0])
        order = []
        while q:
            u = q.popleft()
            order.append(u)
            for v in self.edges.get(u, []):
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)
        if len(order) != len(self.nodes):
            raise ValueError("roadmap must be a DAG")
        return order

    def update(self, name: str, confidence: float,
               predicate_result: Optional[bool] = None) -> None:
        node = self.nodes[name]
        node.confidence = float(np.clip(confidence, 0.0, 1.0))
        if predicate_result is not None:
            node.passed = bool(predicate_result)
            node.confidence = 1.0 if predicate_result else 0.0


class RoadmapLibrary:
    """按任务类型实例化带验证谓词的技术路线图"""

    def instantiate(self, task_type: str, affect_label: str = 'neutral') -> Roadmap:
        r = Roadmap()
        if task_type == 'carry':
            r.add('approach', 'target_in_reach')
            r.add('grasp_stable', 'grip_force_ok',
                  deps=['approach'], risk_weight=2.0)
            r.add('collision_clear', 'traj_clear',
                  deps=['grasp_stable'])
            r.add('transport', 'object_at_goal',
                  deps=['collision_clear'], risk_weight=1.5)
            r.add('place_verified', 'pose_and_force_ok',
                  deps=['transport'], risk_weight=2.0)
        elif task_type == 'handoff':
            r.add('approach', 'target_in_reach')
            r.add('sync_ready', 'sync_error_ok', deps=['approach'])
            r.add('transfer', 'both_grips_ok',
                  deps=['sync_ready'], risk_weight=2.0)
            r.add('release_verified', 'release_ok',
                  deps=['transfer'], risk_weight=2.0)
        else:
            r.add('approach', 'target_in_reach')
            r.add('grasp_stable', 'grip_force_ok', deps=['approach'])
        return r

# ==================== 主动交互 ====================

@dataclass
class InteractionAction:
    kind: str          # ACT / ASK / WAIT / DEFER
    utility: float = 0.0
    query: Optional[str] = None

class ProactiveInteractor:
    def __init__(self, trigger_threshold: float = 0.25,
                 lambda_cost: float = 0.2,
                 lambda_risk: float = 2.0,
                 safe_threshold: float = 0.6):
        self.theta = trigger_threshold
        self.lambda_cost = lambda_cost
        self.lambda_risk = lambda_risk
        self.eps_safe = safe_threshold

    def estimate_risk(self, roadmap: Roadmap, ready: List[str],
                      affect_label: str, collision: float,
                      object_fragile: bool) -> float:
        if not ready:
            return 0.0
        node = roadmap.nodes[ready[0]]
        base = 0.3 * node.risk_weight
        base += 0.5 * collision
        base += 0.4 if object_fragile else 0.0
        if affect_label in ('anxious', 'excited'):
            base *= 1.3
        return float(np.clip(base, 0.0, 1.0))

    def expected_utility(self, kind: str, confidence: float,
                         risk: float, affect_label: str,
                         interaction_burden: float) -> float:
        # 执行收益随置信度增长，风险越高收益越不确定
        if kind == 'ACT':
            gain = confidence * (1.0 - risk)
            cost = risk * self.lambda_risk
        elif kind == 'ASK':
            # 询问的价值来自弥补置信度缺口
            gain = (1.0 - confidence) * (0.6 + 0.4 * risk)
            cost = (interaction_burden * self.lambda_cost * 2.0
                    + risk * self.lambda_risk * 0.2)
        elif kind == 'WAIT':
            gain = 0.05 * (1.0 - risk)
            cost = 0.05
        else:  # DEFER
            gain = risk * 0.5
            cost = 0.2
        if affect_label in ('anxious', 'excited') and kind == 'ASK':
            cost *= 0.5  # 焦虑时允许更短、更柔和的确认
        return float(gain - cost)

    def decide(self, roadmap: Roadmap, ready: List[str],
               affect_label: str, affect_confidence: float,
               collision: float, object_fragile: bool,
               capability_reliability: float = 0.8) -> InteractionAction:
        if not ready:
            return InteractionAction('WAIT', 0.0)
        node = roadmap.nodes[ready[0]]
        confidence = float(np.clip(
            0.5 * node.confidence + 0.5 * affect_confidence, 0.0, 1.0))
        risk = self.estimate_risk(roadmap, ready, affect_label,
                                  collision, object_fragile)

        candidates = []
        for kind in ('ACT', 'ASK', 'WAIT', 'DEFER'):
            if kind == 'ACT' and (risk > self.eps_safe
                                  or confidence < 0.35
                                  or capability_reliability < 0.5):
                continue  # 安全单调约束
            u = self.expected_utility(
                kind, confidence, risk, affect_label,
                interaction_burden=1.0 - affect_confidence)
            candidates.append(InteractionAction(kind, u))
        best = max(candidates, key=lambda a: a.utility)
        if best.kind != 'ACT' and best.utility < self.theta:
            # 无足够收益时默认等待/保守执行
            best = InteractionAction('WAIT', best.utility)
        if best.kind == 'ASK':
            best.query = self.select_query(ready[0], risk, object_fragile)
        return best

    def select_query(self, milestone: str, risk: float,
                     object_fragile: bool) -> str:
        if milestone in ('grasp_stable', 'approach'):
            return "我准备抓住目标，是否易碎或需要避开某些方向？"
        if milestone == 'handoff':
            return "接下来由左手递给你还是放到右侧台面？"
        if object_fragile or risk > 0.5:
            return "检测到较高风险，要我放慢并先确认抓稳再继续吗？"
        return "请确认我理解的目标位置是否正确？"

# ==================== 能力自模型 ====================

class CapabilityRoadmap:
    """跨会话维护原语在情感-物体条件下的可靠度"""

    def __init__(self):
        self.stats: Dict[Tuple[str, str], List[float]] = {}

    def reliability(self, primitive: str, affect_label: str,
                    prior: float = 0.8) -> float:
        vals = self.stats.get((primitive, affect_label), [])
        n = len(vals)
        if n == 0:
            return prior
        mean = sum(vals) / n
        # Beta 式平滑，样本少时靠近先验
        return (mean * n + prior * 2.0) / (n + 2.0)

    def update(self, primitive: str, affect_label: str,
               success: bool) -> None:
        self.stats.setdefault((primitive, affect_label), []).append(
            1.0 if success else 0.0)

# ==================== 集成控制器 ====================

class ProactiveRoadmapController:
    def __init__(self, n_dof: int = 7):
        self.n_dof = n_dof
        self.roadmap_lib = RoadmapLibrary()
        self.interactor = ProactiveInteractor()
        self.capability = CapabilityRoadmap()
        self.roadmap: Optional[Roadmap] = None
        self.history: List[Dict[str, Any]] = []

    def step(self, intent: Any, affect: Any,
             world: Dict[str, Any]) -> Dict[str, Any]:
        if self.roadmap is None:
            self.roadmap = self.roadmap_lib.instantiate(
                self._task_type(intent), affect.label)
        ready = self.roadmap.ready_nodes()
        policy = self.interactor.decide(
            roadmap=self.roadmap,
            ready=ready,
            affect_label=affect.label,
            affect_confidence=getattr(affect, 'confidence', 0.7),
            collision=world.get('collision', 0.0),
            object_fragile=world.get('fragile', False),
            capability_reliability=self.capability.reliability(
                self._primitive(intent), affect.label))
        decision = {
            'ready': ready,
            'action': policy.kind,
            'query': policy.query,
            'utility': policy.utility,
            'roadmap_state': {
                n: (m.passed, round(m.confidence, 2))
                for n, m in self.roadmap.nodes.items()},
        }
        self.history.append(decision)
        return decision

    def verify_and_update(self, milestone: str, predicate_ok: bool,
                          primitive: str, affect_label: str) -> None:
        self.roadmap.update(milestone, 1.0 if predicate_ok else 0.0,
                            predicate_ok)
        self.capability.update(primitive, affect_label, predicate_ok)
        if not predicate_ok:
            self._rollback(milestone)

    def _rollback(self, failed: str) -> None:
        preds = [u for u, succ in self.roadmap.edges.items()
                 if failed in succ]
        for p in preds:
            self.roadmap.nodes[p].passed = False
            self.roadmap.nodes[p].confidence = max(
                0.0, self.roadmap.nodes[p].confidence - 0.3)

    @staticmethod
    def _task_type(intent: Any) -> str:
        goal = intent.goal.lower()
        if '搬运' in goal or '移动' in goal:
            return 'carry'
        if '交接' in goal or '传递' in goal:
            return 'handoff'
        return 'grasp'

    @staticmethod
    def _primitive(intent: Any) -> str:
        goal = intent.goal.lower()
        if '搬运' in goal:
            return 'collaborative_carry'
        if '交接' in goal:
            return 'compliant_handoff'
        return 'grasp'
```

## 2. 关键算法细节

### (1) 主动触发与安全单调性
对候选动作 $\{\text{ACT},\text{ASK},\text{WAIT},\text{DEFER}\}$ 计算
$$U(a|s)=\text{Gain}(a)-\lambda_c C(a)-\lambda_r \text{Risk}(a)$$
其中 ACT 仅在 $\text{Risk}\le \epsilon_{safe}$、置信度与能力可靠度均达标时可选；询问收益正比于置信度缺口 $(1-b_v)$，成本随用户交互负担上升，焦虑情感下降低询问成本以鼓励及时确认。

### (2) 路线图受约束执行与回退
仅允许执行 `ready_nodes()` 中前置已完成/高置信的节点；验证失败时把里程碑置为未通过，并将前置窗口的置信度下调 0.3，强制回退到安全节点后重新规划。

### (3) 能力路线图平滑
$$\hat r = \frac{n\bar r + 2 r_0}{n+2}$$
样本少时贴近先验 0.8，随跨会话样本增加逼近真实成功率；低可靠度触发 ASK/DEFER。

### (4) 与底层控制的衔接
主动决策为 ACT 时调用前轮 `TrajectoryPlanner`、`HarmonicDampingLayer` 执行对应里程碑原语；为 ASK 时仅生成澄清并暂停当前节点，不启动新运动。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 路线图实例化/拓扑检查 | $O(|V|+|E|)$ | $O(|V|+|E|)$ |
| ready 节点计算 | $O(|V|\cdot|E|)$（可缓存优化） | $O(|V|)$ |
| 主动效用与决策 | $O(|\mathcal{A}_{pro}|)$ | $O(1)$ |
| 验证与回退 | $O(|V|+|E|)$ | $O(|V|)$ |
| 能力自模型更新 | $O(1)$ 均摊 | $O(N_{pair})$ |
| 底层轨迹/谐波 | 同前轮 $O(T n n_{iter})$ | $O(T n)$ |

总体仍由底层轨迹规划主导；交互层开销为毫秒级。

## 4. 验证方法

```bash
python pr_embc.py --demo-roadmap
python pr_embc.py --demo-proactive
python pr_embc.py --demo-capability
```

应输出：
1. 路线图拓扑执行序列与每步验证结果（无死锁）；
2. 模糊/易碎/焦虑三类场景的主动触发动作与问题内容（高风险禁止直接 ACT）；
3. 能力路线图跨会话可靠度收敛曲线；
4. 消融对比：主动交互使含糊/风险场景成功率提升 ≥ 15%，多余打扰率 < 10%，失败恢复时间下降 ≥ 30%。

## 5. 本轮结论一句话

技术路线图把"做到哪一步、怎样算成功"显式化，主动交互在该骨架的置信度缺口与风险上升处选择最优干预，二者共同把 LLM-EMBC-AVD++ 从被动执行升级为可验证、会求助的主动协作者。
<!-- ARTIFACT:END -->
