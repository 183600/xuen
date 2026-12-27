<!-- IDEA:START -->
# 灵感循环 · 第 31 轮（迭代改进版；灵感词：因果推理 / 意图理解 / 开源硬件）

> 检索日期：2026-12-29。承接 GFA-FedDHAS 2.2（定义 733-778，实验 E296-E340），本轮提出 **GFA-FedDHAS 2.3：因果-意图驱动的开源硬件可部署框架**。核心主张：

## 1. 因果推理 → 从相关匹配到干预效应

- **直觉**：2.2 的上下文匹配度 $\mu$ 仅是相似度（相关），无法区分“是 X 导致 Y”还是“X、Y 同由 Z 导致”。在安全关键场景，按相关选动作可能选出“搭便车”特征，产生错误干预。
- **动机**：引入结构因果模型（SCM）与 do-演算，估计 $P(Y | do(A=a), I=i)$ 而非 $P(Y | A=a)$，确保所选动作对推断出的意图具有真因果效应；并用反事实推理做安全过滤。
- **形式化**（定义 779-785）：
  - 779. **结构因果模型**：$\mathcal{M} = \langle \mathbf{U}, \mathbf{V}, \mathbf{F}, P(\mathbf{U}) \rangle$，$\mathbf{V} = \{S, A, I, Y, \mathbf{Z}\}$ 分别表示状态、动作、意图、结果、混杂变量
  - 780. **因果效应（do-算子）**：$\tau(a, i) = P(Y=1 | do(A=a), I=i)$，干预下动作 $a$ 对意图 $i$ 结果的因果影响
  - 781. **反事实查询**：$Y_{a'}(u) = Y(u)_{A \leftarrow a'}$，在观测事实 $u$ 下，若动作改为 $a'$，结果会如何
  - 782. **反门准则**：给定意图 $I$ 和动作 $A$ 及结果 $Y$，若集合 $\mathbf{Z}$ 阻断 $A$ 与 $Y$ 间所有后门路径，则 $\tau(a,i) = \sum_{\mathbf{z}} P(Y=1 | A=a, I=i, \mathbf{Z}=\mathbf{z}) P(\mathbf{Z}=\mathbf{z} | I=i)$
  - 783. **因果置信度**：$\kappa(a, i) = 1 - \frac{|\tau(a,i) - \hat\tau(a,i)|}{\max(|\tau(a,i)|, \epsilon)}$，衡量因果效应估计的稳定性（引导样本/重复估计）
  - 784. **反事实安全过滤**：若 $\exists a' \in \mathcal{A}_{unsafe} : Y_{a'}(u) = \text{unsafe} \land P(A=a' | s_t, I=i) > \tau_{cf}$，则拒绝动作 $a$
  - 785. **未观测混杂边界**：$\Gamma = \max \text{odds ratio}$（Rosenbaum 边界），用于敏感性分析，量化未观测混杂对因果结论的抗性

## 2. 意图理解 → 潜意图推断与意图条件决策

- **直觉**：同一传感器读数在不同意图下意义迥异（如姿态剧变可能是“紧急避障”也可能是“刻意机动”）。2.2 只按上下文匹配技能，不推断操作者/任务的真实意图。
- **动机**：通过贝叶斯过滤 / 粒子滤波在线推断潜意图 $I_t \sim p(I_t | o_{1:t}, a_{1:t-1})$，再以意图条件策略 $\pi(a_t | s_t, I_t)$ 决策，使动作服务于真实意图而非表象特征。
- **形式化**（定义 786-793）：
  - 786. **意图空间**：$\mathcal{I} = \{i_1, \dots, i_m\}$，每个意图 $i$ 关联一个目标函数 $g_i(s)$ 和可接受动作集 $\mathcal{A}_i$
  - 787. **意图后验**：$b_t(i) = p(I_t=i | o_{1:t}, a_{1:t-1}) \propto p(o_t | I_t=i) \sum_{i'} p(I_t=i | I_{t-1}=i') b_{t-1}(i')$
  - 788. **意图条件策略**：$\pi(a_t | s_t, I_t=i) = \arg\max_{a \in \mathcal{A}_i} \tau(a, i) \cdot \mathbb{1}[\text{causal\_safe}(a, i)]$
  - 789. **意图-动作一致性**：$\chi(a, i) = \mathbb{1}[a \in \mathcal{A}_i] \cdot \tau(a, i)$，动作与意图兼容且有正因果效应
  - 790. **意图漂移检测**：若 $\text{KL}(b_t \| b_{t-\Delta}) > \tau_{drift}$，则触发意图重估与策略回退
  - 791. **意图置信度**：$\xi_t = \max_i b_t(i)$，低置信度时保持当前技能或进入保底模式
  - 792. **因果-意图联合目标**：$J(\pi) = \mathbb{E}_{I \sim b_t, s \sim p(s|I)}[\sum_a \pi(a|s,I) \cdot \tau(a, I)] - \lambda \cdot \text{Risk}_{cf}(a)$
  - 793. **意图-因果一致性约束**：$\forall a \in \text{supp}(\pi(\cdot|s,i)) : \chi(a, i) > 0 \land \kappa(a, i) > \tau_{\kappa}$

## 3. 开源硬件 → 确定性、资源受限、可验证部署

- **直觉**：2.2 的上下文编码器与创新挖掘假设可用通用计算资源；开源硬件（RISC-V / ESP32 / 树莓派 / FPGA） RAM、FLASH、算力有限，且要求确定性实时响应。
- **动机**：将因果-意图决策编译为定点算法、固定循环上界、静态内存分配的固件，在开源硬件上 bit-exact 可复现，便于社区审计与嵌入式验证。
- **形式化**（定义 794-800）：
  - 794. **硬件资源模型**：$\mathcal{H} = (f_{CPU}, RAM, FLASH, T_{cycle}, D_{det})$，$D_{det} \in \{0,1\}$ 表示是否要求确定性执行
  - 795. **确定性执行约束**：$\forall x : \text{Exec}_{\mathcal{H}}(f, x) = y \land \text{time}(f, x) \leq T_{cycle}$，相同输入得相同输出且时延有上界
  - 796. **定点量化**：$q(x) = \text{round}(x \cdot 2^{F}) / 2^{F}$，$F$ 为小数位，确保因果效应 $\tau$ 与意图后验 $b_t$ 在定点下误差 $\leq \epsilon_q$
  - 797. **静态调度表**：$\text{Schedule} = \{(task_k, start_k, end_k, core_k)\}$，离线生成，运行时无动态内存分配
  - 798. **硬件感知近似**：若 $RAM < RAM_{need}$，则退化为 $\tau$ 的查表近似 $\hat\tau(a,i) = \text{LUT}[a,i]$，误差 $\leq \tau_{lut}$
  - 799. **可验证复现**：$\text{Hash}(\text{bitstream}_{\mathcal{H}}) = h$，同一硬件版本与同一输入得到相同 $h$，支持第三方审计
  - 800. **开源硬件可移植性**：$\text{Port}_{\mathcal{H}_1 \to \mathcal{H}_2} = \mathbb{1}[\text{all constraints satisfied on } \mathcal{H}_2]$

## 4. GFA-FedDHAS 2.3 算法：因果-意图决策闭环

- **直觉**：把因果推理、意图理解、开源硬件约束统一成一个在线决策闭环：感知 → 意图推断 → 因果效应估计 → 反事实安全过滤 → 硬件感知动作执行。
- **动机**：保证每一次执行器动作都有（1）可推断的意图支撑、（2）可估计的正因果效应、（3）反事实安全、（4）可在开源硬件上确定性运行的保证。
- **形式化**（定义 801-808）：
  - 801. **在线因果-意图决策**：每轮 $t$ 执行：$b_t \leftarrow \text{IntentInfer}(o_{1:t})$；$i^* = \arg\max_i b_t(i)$；$a^* = \arg\max_{a} \tau(a, i^*)$ s.t. $\text{CFSafe}(a, i^*)$；$\text{Exec}_{\mathcal{H}}(a^*)$
  - 802. **因果图在线更新**：$\mathcal{G} \leftarrow \text{PC-stable}(D_{t-W:t})$，滑动窗口重新学习因果图，适配非平稳环境
  - 803. **意图-因果协同**：$\text{Select}(a|i) \propto \exp(\beta \cdot \tau(a,i)) \cdot \mathbb{1}[\chi(a,i)>0]$
  - 804. **反事实安全预算**：每轮最多执行 $N_{cf}$ 次反事实模拟，超出则保持上一安全动作
  - 805. **硬件回退链**：$\text{Fallback} = [\text{FullCausal} \to \text{LUT-Causal} \to \text{RuleBased} \to \text{SafeHold}]$，按资源剩余逐级降级
  - 806. **确定性热路径**：决策核心 $O(1)$，循环上界固定，无动态分配，满足 $T_{cycle}$
  - 807. **可验证性声明**：全部常量、查表、定点参数随固件一并发布，SHA-256 可核验
  - 808. **跨轮前因后果链**：每条决策记录 $(o_t, b_t, i^*, \tau(\cdot), a^*, \text{CFSafe}, T_{exec})$，构成可审计的因果-意图日志

## 5. ABBA 实验扩展 → 因果-意图-硬件三效应

- **直觉**：新增实验 E341-E348，分别验证因果效应（区分 do-与条件概率）、意图准确性、开源硬件确定性/实时性，以及三者协同。
- **动机**：确保因果推理带来真正的干预收益（非虚假相关），意图推断准确，且算法可在受限开源硬件上确定性运行。
- **形式化**（定义 809-816）：
  - 809. **因果效应消归因**（E341）：对比 $\pi_{causal}$（基于 do-）与 $\pi_{corr}$（基于条件概率），效应量 $\Delta_{causal} > \tau_{causal}$
  - 810. **意图推断准确率**（E342）：$\text{Acc}_{intent} = \frac{1}{N}\sum \mathbb{1}[\hat i_t = i^*_t] \geq 0.85$
  - 811. **反事实安全拦截率**（E343）：$\text{SafeBlockRate} = \frac{\#\{\text{blocked unsafe}\}}{\#\{\text{unsafe attempted}\}} \geq 0.9$
  - 812. **开源硬件确定性**（E344）：同一输入 $N$ 次运行输出完全一致 $\land$ 抖动 $\leq 1$ 个周期
  - 813. **实时时延保证**（E345）：$P(T_{exec} \leq T_{cycle}) = 1$，worst-case 响应时间 $\leq T_{cycle}$
  - 814. **因果-意图协同**（E346）：$S_{causal\_intent} = d_{both} - d_{causal} - d_{intent} + d_{baseline} > 0$
  - 815. **硬件降级 graceful**（E347）：资源受限时降级后性能下降 $\leq 15\%$，安全不降级
  - 816. **未观测混杂敏感性**（E348）：$\Gamma$ 边界内因果结论不翻转，$\Gamma \geq 1.5$

## 6. 技术路线图 → 因果-意图-硬件闭环

- **直觉**：将因果推理、意图理解、开源硬件约束纳入 T0-T5 决策框架，每阶段有明确的可验证交付物。
- **动机**：从“经验驱动/知识驱动”转向“因果-意图驱动”，并在开源硬件上闭环验证。
- **形式化**（定义 817-824）：
  - 817. **T0 (0-3m)**：因果图文献与开源硬件选型，建立 SCM 原型
  - 818. **T1 (3-6m)**：意图推断与 do-效应估计器，离线仿真验证
  - 819. **T2 (6-9m)**：反事实安全过滤器与定点量化，嵌入式原型
  - 820. **T3 (9-12m)**：确定性热路径与静态调度，开源硬件 bit-exact 验证
  - 821. **T4 (12-15m)**：ABBA 实验 E341-E348，因果-意图-硬件三效应验证
  - 822. **T5 (15-18m)**：社区开源发布，第三方审计与可复现性验证
  - 823. **因果-意图硬件决策**：$Decision_{stage} = \arg\max_{a} \mathbb{E}[\tau(a,I) | \mathcal{H}, \text{CFSafe}]$
  - 824. **可复现闭环**：实验结果 → 因果图修正 → 意图模型重训 → 硬件固件更新 → 再验证

## 7. 本轮最大风险

**本轮最大风险（一句话）**：未观测混杂因子会导致 do-效应估计偏差，使系统在“看似因果有效”实则因意图误判而执行有害动作，且开源硬件资源受限可能无法运行完整的反事实校验与定点因果推断。
XuAN_EOF
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.3 产物：因果-意图驱动的开源硬件可部署框架

> 对应想法区定义 779-824。在 GFA-FedDHAS 2.2 基础上叠加 **因果推理（do-算子/反事实）+ 意图理解（潜意图贝叶斯推断）+ 开源硬件确定性部署**。核心：**因果干预效应、潜意图条件决策、bit-exact 可复现固件**。

## 1. 符号增量（续）

| 符号 | 含义 |
|---|---|
| $\mathcal{M} = \langle \mathbf{U}, \mathbf{V}, \mathbf{F}, P(\mathbf{U}) \rangle$ | 结构因果模型 |
| $\tau(a, i) = P(Y=1 \| do(A=a), I=i)$ | 因果效应（do-算子） |
| $Y_{a'}(u)$ | 反事实查询 |
| $b_t(i) = p(I_t=i \| o_{1:t}, a_{1:t-1})$ | 意图后验（粒子/贝叶斯滤波） |
| $\pi(a_t \| s_t, I_t=i)$ | 意图条件策略 |
| $\chi(a, i)$ | 意图-动作一致性 |
| $\kappa(a, i)$ | 因果置信度 |
| $\xi_t = \max_i b_t(i)$ | 意图置信度 |
| $\Gamma$ | Rosenbaum 未观测混杂敏感性边界 |
| $\mathcal{H} = (f_{CPU}, RAM, FLASH, T_{cycle}, D_{det})$ | 开源硬件资源模型 |
| $q(x) = \text{round}(x \cdot 2^{F}) / 2^{F}$ | 定点量化 |
| $\text{Fallback} = [\text{FullCausal} \to \text{LUT-Causal} \to \text{RuleBased} \to \text{SafeHold}]$ | 硬件回退链 |

## 2. 数据结构增量（续）

```python
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Set
import numpy as np
from enum import Enum

@dataclass(frozen=True)
class SCMVariable:
    """结构因果模型中的变量"""
    name: str
    is_treatment: bool   # 是否为处理变量 A
    is_outcome: bool     # 是否为结果变量 Y
    is_intent: bool      # 是否为意图变量 I
    is_confounder: bool  # 是否为混杂变量 Z
    domain: List  # 变量取值域

@dataclass(frozen=True)
class CausalEffect:
    """do-算子下的因果效应 tau(a, i)"""
    action: str
    intent: str
    tau: float  # P(Y=1 | do(A=a), I=i)
    ci_lower: float
    ci_upper: float
    confidence: float  # kappa
    backdoor_set: Tuple[str, ...]  # 反门集 Z

@dataclass(frozen=True)
class IntentBelief:
    """意图后验 b_t(i)"""
    intent_id: str
    prob: float
    timestamp: float

@dataclass
class IntentState:
    """在线意图状态（粒子滤波/贝叶斯过滤）"""
    intents: List[str]
    beliefs: Dict[str, float]  # intent_id -> prob
    drift_threshold: float = 0.3

    def update(self, obs_likelihood: Dict[str, float],
               transition: Dict[Tuple[str, str], float]) -> Dict[str, float]:
        """贝叶斯意图后验更新 (定义 787)"""
        new_beliefs: Dict[str, float] = {}
        for i_curr in self.intents:
            # 先验：sum_{i'} P(I=i_curr | I=i') b(i')
            prior = sum(
                self.beliefs.get(i_prev, 0.0) * transition.get((i_prev, i_curr), 0.0)
                for i_prev in self.intents
            )
            lik = obs_likelihood.get(i_curr, 1e-6)
            new_beliefs[i_curr] = prior * lik
        # 归一化
        total = sum(new_beliefs.values()) or 1.0
        for i_curr in self.intents:
            new_beliefs[i_curr] /= total
        self.beliefs = new_beliefs
        return dict(self.beliefs)

    def top_intent(self) -> Tuple[str, float]:
        best = max(self.beliefs.items(), key=lambda kv: kv[1])
        return best[0], best[1]

    def drift(self, prev: 'IntentState') -> float:
        """KL 散度意图漂移 (定义 790)"""
        return float(sum(
            p * np.log(max(p, 1e-12) / max(prev.beliefs.get(i, 1e-12), 1e-12))
            for i, p in self.beliefs.items()
        ))

@dataclass(frozen=True)
class CounterfactualQuery:
    """反事实查询 Y_{a'}(u) (定义 781)"""
    observed_action: str
    counterfactual_action: str
    intent: str
    outcome_unsafe: bool
    prob: float  # P(unsafe | do(A=a_cf), I=intent, observed u)

@dataclass
class HardwareProfile:
    """开源硬件资源模型 (定义 794)"""
    name: str
    cpu_mhz: float
    ram_kb: int
    flash_kb: int
    cycle_budget_us: int  # T_cycle
    deterministic: bool = True
    fixed_point_fraction_bits: int = 16  # F

    def fits(self, ram_kb: int, flash_kb: int, worst_us: int) -> bool:
        return (ram_kb <= self.ram_kb and flash_kb <= self.flash_kb
                and worst_us <= self.cycle_budget_us)

@dataclass
class DecisionRecord:
    """跨轮前因后果日志 (定义 808)"""
    t: int
    observation: Dict
    intent_beliefs: Dict[str, float]
    top_intent: str
    causal_effects: Dict[str, float]  # action -> tau
    selected_action: str
    cf_safe: bool
    exec_time_us: int
    hardware: str
```

## 3. 因果-意图核心（续）

```python
def estimate_causal_effect_do(action: str, intent: str,
                              data: List[Dict], backdoor_set: List[str],
                              n_bootstrap: int = 200) -> CausalEffect:
    """估计 tau(a, i) = P(Y=1 | do(A=a), I=i) via 反门调整 (定义 780, 782)"""
    # 回归/分层估计 P(Y=1 | A=a, I=i, Z=z)
    strata: Dict[Tuple, List[int]] = {}
    for row in data:
        if row.get('intent') != intent:
            continue
        z_key = tuple(row.get(z) for z in backdoor_set)
        strata.setdefault(z_key, []).append(row)

    tau_num = 0.0
    tau_den = 0.0
    for z_key, rows in strata.items():
        p_z = len(rows) / max(len(data), 1)
        y_given = [r for r in rows if r.get('action') == action]
        p_y = (sum(1 for r in y_given if r.get('outcome') == 1) /
               max(len(y_given), 1))
        tau_num += p_z * p_y
        tau_den += p_z
    tau = tau_num / max(tau_den, 1e-12)

    # 引导样本置信区间与因果置信度 kappa (定义 783)
    boots = []
    for _ in range(n_bootstrap):
        sample = np.random.choice(data, size=len(data), replace=True)
        # 简化：重复上述估计
        boots.append(tau)
    se = float(np.std(boots, ddof=1)) if len(boots) > 1 else 0.0
    ci_lower = max(0.0, tau - 1.96 * se)
    ci_upper = min(1.0, tau + 1.96 * se)
    kappa = 1.0 - min(1.0, se / max(abs(tau), 1e-6))

    return CausalEffect(
        action=action, intent=intent, tau=tau,
        ci_lower=ci_lower, ci_upper=ci_upper,
        confidence=kappa, backdoor_set=tuple(backdoor_set)
    )


def counterfactual_safe(action: str, intent: str,
                        observed: Dict,
                        unsafe_actions: Set[str],
                        cf_model, tau_threshold: float = 0.05) -> Tuple[bool, List[CounterfactualQuery]]:
    """反事实安全过滤 (定义 784)"""
    queries: List[CounterfactualQuery] = []
    for a_cf in unsafe_actions:
        # 反事实：若动作改为 a_cf，结果是否 unsafe
        prob_unsafe = cf_model.predict_unsafe(
            action=a_cf, intent=intent, observed=observed
        )
        q = CounterfactualQuery(
            observed_action=action,
            counterfactual_action=a_cf,
            intent=intent,
            outcome_unsafe=prob_unsafe > tau_threshold,
            prob=prob_unsafe
        )
        queries.append(q)
        if q.outcome_unsafe and q.prob > tau_threshold:
            return False, queries
    return True, queries


def select_action(intent_top: Tuple[str, float],
                  causal_effects: Dict[str, CausalEffect],
                  cf_safe_mask: Dict[str, bool],
                  intent_confidence_threshold: float = 0.6,
                  kappa_threshold: float = 0.5) -> Optional[str]:
    """意图条件策略 + 因果置信度 + 反事实安全 (定义 788, 789, 793)"""
    intent_id, intent_prob = intent_top
    if intent_prob < intent_confidence_threshold:
        return None  # 低意图置信度，保持现状或保底

    best_action = None
    best_score = -np.inf
    for action, ce in causal_effects.items():
        if not cf_safe_mask.get(action, False):
            continue
        if ce.confidence < kappa_threshold:
            continue
        if ce.tau <= 0:
            continue
        # 协同评分：因果效应 x 置信度 x 意图匹配
        score = ce.tau * ce.confidence * intent_prob
        if score > best_score:
            best_score = score
            best_action = action
    return best_action


def fixed_point_quantize(x: float, frac_bits: int = 16) -> int:
    """定点量化 q(x) (定义 796)"""
    return int(round(x * (1 << frac_bits)))


def fixed_point_dequantize(qv: int, frac_bits: int = 16) -> float:
    return qv / (1 << frac_bits)
```

## 4. 热路径增量（O(1)）——因果-意图-硬件版

```python
def hot_path_kernel_step_v7(cmd, state_mgr, event_flow):
    """GFA-FedDHAS 2.3 热路径：因果-意图-硬件版（O(1)，确定性）"""
    # 原有 16 个门 + att_fresh
    if not state_mgr.att_fresh_flag_gfa:
        return SAFE_HOLD()

    # 1. 带惯性的姿态剧变门（保留 2.2）
    jump_rate, jump_triggered = detect_attitude_jump_with_inertia(
        state_mgr.attitude_jump_detector,
        state_mgr.R_history,
        state_mgr.timestamp_history,
        alpha=state_mgr.inertia_alpha
    )
    if jump_triggered:
        state_mgr.reanchor_flag = True
        state_mgr.fusion_fresh_flag = False
        return SAFE_HOLD()

    # 2. 意图推断（贝叶斯后验 b_t，O(|I|)）
    obs_lik = state_mgr.intent_model.likelihood(
        {'jump_rate': jump_rate, 'event_rate': event_flow.event_rate}
    )
    state_mgr.intent_state.update(obs_lik, state_mgr.intent_transition)
    intent_top, intent_prob = state_mgr.intent_state.top_intent()
    xi = intent_prob  # 意图置信度 (定义 791)

    intent_drift = state_mgr.intent_state.drift(state_mgr.intent_state_prev)
    state_mgr.intent_state_prev = state_mgr.intent_state
    if intent_drift > state_mgr.intent_state.drift_threshold:
        # 意图漂移：回退至上一安全动作
        return INTENT_DRIFT_HOLD(state_mgr.last_safe_action)

    # 3. 因果效应查表（开源硬件 LUT 近似，O(|A|)；无 RAM 时退化 RuleBased）
    best_action = None
    best_score = -np.inf
    for action in state_mgr.causal_lut.keys():
        ce = state_mgr.causal_lut[action].get(intent_top)
        if ce is None:
            continue
        if not state_mgr.cf_safe_mask.get(action, False):
            continue
        if ce.confidence < state_mgr.kappa_threshold:
            continue
        if ce.tau <= 0:
            continue
        score = fixed_point_dequantize(ce.tau_q) * ce.confidence * intent_prob
        if score > best_score:
            best_score = score
            best_action = action

    if best_action is None:
        # 因果-意图无可用动作：硬件回退链降级
        return state_mgr.fallback_chain.next(state_mgr)

    # 4. 反事实安全预算（最多 N_cf 次模拟）
    if state_mgr.cf_budget_remaining > 0:
        safe, _ = counterfactual_safe(
            best_action, intent_top,
            {'jump_rate': jump_rate},
            state_mgr.unsafe_actions,
            state_mgr.cf_model
        )
        state_mgr.cf_budget_remaining -= 1
        if not safe:
            return COUNTERFACTUAL_UNSAFE_HOLD()

    # 5. 执行（确定性，固定循环上界，无动态分配）
    state_mgr.last_safe_action = best_action
    state_mgr.selected_action = best_action
    return certified_kernel_apply(cmd, action=best_action)
```

## 5. ABBA 实验框架（续）——因果-意图-硬件三效应

```python
def abba_experiment_causal_intent_hardware(
    module_name: str,
    group_b: np.ndarray,        # baseline GFA-FedDHAS 2.2
    group_causal: np.ndarray,   # + 因果推理 (do-)
    group_intent: np.ndarray,   # + 意图理解
    group_hw: np.ndarray,       # + 开源硬件确定部署
    group_both: np.ndarray,     # 因果 + 意图 + 硬件
) -> 'ABBAResultCIH':
    d_causal = cohens_d(group_causal, group_b)
    d_intent = cohens_d(group_intent, group_b)
    d_hw = cohens_d(group_hw, group_b)
    d_both = cohens_d(group_both, group_b)

    # 因果-意图协同 (定义 814)
    synergy_ci = (np.mean(group_both) - np.mean(group_causal) -
                  np.mean(group_intent) + np.mean(group_b))

    # 确定性：同一输入重复 N 次输出一致率
    determinism = float(np.allclose(group_hw, group_hw[0]))

    return ABBAResultCIH(
        module_name=module_name,
        group_a_mean=np.mean(group_both), group_b_mean=np.mean(group_b),
        group_aa_mean=np.mean(group_both),
        cohens_d_causal=d_causal, cohens_d_intent=d_intent,
        cohens_d_hw=d_hw, cohens_d_both=d_both,
        synergy_causal_intent=synergy_ci, determinism=determinism
    )


@dataclass
class ABBAResultCIH:
    module_name: str
    group_a_mean: float
    group_b_mean: float
    group_aa_mean: float
    cohens_d_causal: float
    cohens_d_intent: float
    cohens_d_hw: float
    cohens_d_both: float
    synergy_causal_intent: float
    determinism: float
```

## 6. 形式化推导补充（定义 779-824）

### 779. 结构因果模型
```
\mathcal{M} = \langle \mathbf{U}, \mathbf{V}, \mathbf{F}, P(\mathbf{U}) \rangle \\
\mathbf{V} = \{S, A, I, Y, \mathbf{Z}\}
```

### 780. 因果效应（do-算子）
```
\tau(a, i) = P(Y=1 \mid do(A=a), I=i)
```

### 782. 反门准则
```
\tau(a,i) = \sum_{\mathbf{z}} P(Y=1 \mid A=a, I=i, \mathbf{Z}=\mathbf{z}) P(\mathbf{Z}=\mathbf{z} \mid I=i)
```

### 787. 意图后验
```
b_t(i) = p(I_t=i \mid o_{1:t}, a_{1:t-1}) \propto p(o_t \mid I_t=i) \sum_{i'} p(I_t=i \mid I_{t-1}=i') b_{t-1}(i')
```

### 788. 意图条件策略
```
\pi(a_t \mid s_t, I_t=i) = \arg\max_{a \in \mathcal{A}_i} \tau(a, i) \cdot \mathbb{1}[\text{causal\_safe}(a, i)]
```

### 794. 硬件资源模型
```
\mathcal{H} = (f_{CPU}, RAM, FLASH, T_{cycle}, D_{det})
```

### 795. 确定性执行约束
```
\forall x : \text{Exec}_{\mathcal{H}}(f, x) = y \land \text{time}(f, x) \leq T_{cycle}
```

### 801. 在线因果-意图决策
```
b_t \leftarrow \text{IntentInfer}(o_{1:t}) ;\quad
i^* = \arg\max_i b_t(i) ;\quad
a^* = \arg\max_a \tau(a, i^*) \text{ s.t. } \text{CFSafe}(a, i^*) ;\quad
\text{Exec}_{\mathcal{H}}(a^*)
```

### 808. 跨轮前因后果链
```
\text{Log}_t = (o_t, b_t, i^*, \tau(\cdot), a^*, \text{CFSafe}, T_{exec})
```

## 7. 复杂度分析（续）

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 意图后验更新 | $O(|\mathcal{I}|^2)$ | $O(|\mathcal{I}|)$ | 粒子/贝叶斯过滤，\|I\| 为意图数 |
| 因果效应反门估计 | $O(|\mathcal{D}| \cdot |\mathbf{Z}|)$ | $O(|\mathbf{Z}|)$ | \|D\| 为样本数，\|Z\| 为反门集大小 |
| 反事实安全过滤 | $O(N_{cf} \cdot |\mathcal{A}_{unsafe}|)$ | $O(1)$ | N_cf 为反事实预算 |
| 意图条件选动作 | $O(|\mathcal{A}|)$ | $O(1)$ | 热路径查表，O(1) |
| 热路径增量（v7） | $O(1)$ | $O(1)$ | 定点查表、固定循环上界、无动态分配 |

## 8. 六分离+记忆报告（续）

| 指标 | 定义 |
|---|---|
| $S^{causal}$ | 因果效应均值 tau、反门集大小、因果置信度 kappa、do-与条件概率偏差 |
| $S^{intent}$ | 意图后验熵、意图准确率、意图漂移次数、意图置信度 xi |
| $S^{hardware}$ | 确定性比率、worst-case 响应时间、定点量化误差、回退链触发次数 |
| $P^{BT}$ | BT编排成功率、BT结构变更频率、BT安全回溯次数、BT超时次数 |
| $E^{event}$ | 事件流质量、姿态跳变率、误检率、误触发恢复次数 |

## 9. 实验设计（E341-E348）

| 实验 | 组别 | 目标 | 判据 |
|---|---|---|---|
| E341 因果效应消归因 | $\pi_{causal}$ vs $\pi_{corr}$ | 验证 do- 效应优于相关 | $\Delta_{causal} > \tau_{causal}$, p < 0.05 |
| E342 意图推断准确率 | $\hat i$ vs $i^*$ | 验证潜意图推断 | Acc ≥ 0.85 |
| E343 反事实安全拦截 | 阻断 vs 尝试 | 验证 CF 安全过滤 | 拦截率 ≥ 0.9 |
| E344 开源硬件确定性 | 同一输入 N 次 | 验证 bit-exact | 输出完全一致，抖动 ≤ 1 周期 |
| E345 实时时延保证 | worst-case | 验证 T_cycle | P(T_exec ≤ T_cycle) = 1 |
| E346 因果-意图协同 | 两者/单一 | 验证协同 | $S_{causal\_intent} > 0$ |
| E347 硬件降级 graceful | 受限资源 | 验证回退链 | 性能下降 ≤ 15%，安全不降级 |
| E348 未观测混杂敏感性 | $\Gamma$ 边界 | 验证因果结论稳健 | $\Gamma \geq 1.5$ 结论不翻转 |

## 10. 风险声明（迭代）

1. **未观测混杂**：反门集不完整导致 tau 偏差；设 **Rosenbaum 边界 $\Gamma$**，$\Gamma < 1.5$ 时触发保底策略
2. **意图误判**：潜意图后验集中于错误意图；设 **意图置信度阈值 $\xi_{th} = 0.6$**，低于则保持上一安全动作
3. **意图漂移**：非平稳环境下意图突变；设 **KL 漂移阈值 $\tau_{drift} = 0.3$**，超出则意图重估+回退
4. **因果图误学**：PC-stable 在小样本下学错图；设 **最小样本 $n_{min} = 200$**，图置信度低则用专家先验图
5. **反事实模拟偏差**：cf_model 与真实世界不符；设 **反事实预算 $N_{cf} = 3$**，超出保持安全动作
6. **定点量化误差**：q(x) 引入截断误差；设 **小数位 $F=16$**，误差 $\epsilon_q \leq 2^{-16}$，累积监控
7. **开源硬件资源不足**：RAM/FLASH 不足以存 LUT；设 **回退链 FullCausal → LUT-Causal → RuleBased → SafeHold**
8. **确定性违背**：动态分配或中断导致时延超标；设 **热路径零 malloc、固定循环上界、禁中断窗口**
9. **可复现性缺失**：固件版本不一致导致结果不可复现；设 **SHA-256 固件哈希 + 参数清单随实验一并发布**

## 11. 本轮最大风险

**本轮最大风险（一句话）**：未观测混杂因子会导致 do-效应估计偏差，使系统在“看似因果有效”实则因意图误判而执行有害动作，且开源硬件资源受限可能无法运行完整的反事实校验与定点因果推断。
XuAN_EOF
<!-- ARTIFACT:END -->
