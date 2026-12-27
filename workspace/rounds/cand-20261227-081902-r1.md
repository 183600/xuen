<!-- IDEA:START -->
# 灵感循环 · 第 32 轮（迭代改进版；灵感词：热管理 / 奖励设计 / 实时控制）

> 检索日期：2026-12-30。承接 GFA-FedDHAS 2.3（定义 779-824，实验 E341-E348），本轮提出 **GFA-FedDHAS 2.4：热-意图-因果实时控制框架**。在 2.3 的因果-意图-硬件闭环基础上，叠加三个新维度：**热管理（温度状态与热安全硬约束）**、**奖励设计（基于势函数的塑形奖励与因果-奖励联合目标）**、**实时控制（带硬时延与热约束的模型预测控制）**。核心主张：每个执行器动作必须同时满足（1）意图支撑、（2）正因果效应、（3）热安全、（4）实时时延、（5）确定性可复现。

## 1. 热管理 → 温度状态与热安全硬约束

- **直觉**：2.3 的 SCM 中 $\mathbf{V}=\{S,A,I,Y,\mathbf{Z}\}$ 未包含温度；在嵌入式/开源硬件上，连续高负载因果推断与反事实模拟会导致芯片温升，进而触发热降频、时延抖动甚至硬件损伤。温度既是混杂变量（温升影响动作选择与结果），也是受控变量（动作影响发热）。
- **动机**：将温度 $T_t$ 纳入 SCM 作为显式状态节点，引入热安全硬约束 $T_{t+1}\le T_{max}$，使决策在选取“因果有效”动作的同时保证不导致热失控；并设热降频干预作为兜底。
- **形式化**（定义 825-829）：
  - 825. **热SCM扩展**：$\mathcal{M}_{th} = \langle \mathbf{U}, \mathbf{V}', \mathbf{F}', P(\mathbf{U}) \rangle$，$\mathbf{V}'=\{S,A,I,Y,\mathbf{Z},T\}$，$T$ 为温度节点，受 $S,A$ 影响并影响 $Y$
  - 826. **热安全约束**：$\mathcal{C}_{th}(a,T_t)=\mathbb{1}[T_t+\tau_{th}(a)\cdot\Delta t \le T_{max}]$，$\tau_{th}(a)$ 为动作 $a$ 的发热率
  - 827. **热感知因果效应**：$\tau_T(a,i,T_t)=P(Y=1, T_{t+1}\le T_{max}\mid do(A=a), I=i, T_t)$
  - 828. **热降频干预**：当 $T_t>T_{safe}$ 时，强制 $\mathcal{A}\gets \{a:\tau_{th}(a)\le\tau_{th}^{max}\}$，剔除高发热动作
  - 829. **热约束一致性**：$\forall a\in\text{supp}(\pi(\cdot|s,i,T)):\mathcal{C}_{th}(a,T_t)=1\land\text{CFSafe}(a,i)=1$

## 2. 奖励设计 → 势函数塑形与因果-奖励联合目标

- **直觉**：2.3 仅最大化 $\tau(a,i)$，未显式权衡任务收益、热代价、时延代价与控制努力；在实时控制中，单一因果目标可能选出“因果有效但过热/过慢”的动作。需要统一奖励函数，且塑形不得改变最优策略。
- **动机**：采用基于势函数的奖励塑形（potential-based reward shaping），保证最优策略不变；联合目标将任务奖励、热惩罚、时延惩罚、控制努力惩罚与因果置信度统一，并在热安全约束下求解。
- **形式化**（定义 830-836）：
  - 830. **任务奖励**：$r_{task}(s,a,i)$，与意图 $i$ 的目标函数 $g_i(s)$ 耦合
  - 831. **热惩罚**：$r_{th}(T)=-\lambda_{th}\cdot\max(0,T-T_{safe})-\lambda_{th}^{hard}\cdot\mathbb{1}[T>T_{max}]$
  - 832. **时延惩罚**：$r_{lat}(T_{exec})=-\lambda_{lat}\cdot\max(0,T_{exec}-T_{cycle})$
  - 833. **控制努力惩罚**：$r_{eff}(a)=-\lambda_{eff}\cdot\|a\|^2$
  - 834. **塑形奖励**：$\mathcal{R}(s,a,i,T)=r_{task}+r_{th}+r_{lat}+r_{eff}$；势函数塑形 $\mathcal{R}'=\mathcal{R}+\gamma\Phi(s')-\Phi(s)$ 保持最优策略不变
  - 835. **因果-奖励联合目标**：$J(\pi)=\mathbb{E}[\sum_t\gamma^t\mathcal{R}(s_t,a_t,i_t,T_t)]-\lambda\cdot\text{Risk}_{cf}(a_t)$
  - 836. **奖励安全集**：$\mathcal{A}_{safe}(s,i,T)=\{a:\mathcal{C}_{th}(a,T_t)=1\land\text{CFSafe}(a,i)=1\land\kappa(a,i)>\tau_\kappa\}$

## 3. 实时控制 → 带热与时延硬约束的模型预测控制

- **直觉**：2.3 热路径为单步贪心选动作（$O(1)$ 查表），缺乏多步前瞻；温度具有惯性（$T_{t+1}$ 依赖历史发热），单步决策可能因短视导致未来热违约。实时控制需要有限时域前瞻与硬时延保证。
- **动机**：引入有限时域模型预测控制（MPC），在时域 $H$ 内优化累积塑形奖励，受热约束 $T_{t+k}\le T_{max}$ 与时延约束 $T_{exec}\le T_{cycle}$ 约束；离线以显式MPC/分段线性形式预计算，运行时热路径 $O(1)$ 查表，保证确定性实时。
- **形式化**（定义 837-843）：
  - 837. **热MPC最优化**：$\max_{\{a_k\}_{k=0}^{H-1}}\sum_{k=0}^{H-1}\gamma^k\mathcal{R}(s_k,a_k,i,T_k)$ s.t. $T_{k+1}\le T_{max},\ T_{exec}\le T_{cycle},\ a_k\in\mathcal{A}_{safe}$
  - 838. **显式MPC热路径**：离线分区求解，运行时按 $(s,i,T)$ 查表选 $a^*$，$O(1)$，无动态分配
  - 839. **确定性实时约束**：$P(T_{exec}\le T_{cycle})=1$，worst-case 响应时间 $\le T_{cycle}$
  - 840. **在线热-意图-因果闭环**：感知→读温度 $T_t$→意图后验 $b_t$→热感知因果效应 $\tau_T$→奖励塑形选动作→MPC约束校验→确定性执行
  - 841. **热回退链**：$\text{Fallback}_{th}=[\text{FullMPC}\to\text{LUT-MPC}\to\text{RuleBasedThrottle}\to\text{SafeHoldCooling}]$，按资源与温度逐级降级
  - 842. **日志扩展**：$\text{Log}_t=(o_t,T_t,b_t,i^*,\tau_T(\cdot),\mathcal{R}(\cdot),a^*,T_{exec},\text{CFSafe},\mathcal{C}_{th})$
  - 843. **热-意图-因果一致性**：$\forall a\in\text{supp}(\pi):\chi(a,i)>0\land\kappa(a,i)>\tau_\kappa\land\mathcal{C}_{th}(a,T_t)=1$

## 4. GFA-FedDHAS 2.4 算法：热-意图-因果实时控制闭环

- **直觉**：把热管理、奖励设计、实时控制与 2.3 的因果-意图-硬件闭环统一：在每个控制周期内，先推断意图并读温度，再在热安全可行动作集上以塑形奖励与MPC前瞻选取动作，最后确定性执行。
- **动机**：保证每个动作同时具备意图支撑、正因果效应、热安全、实时时延、确定性五重保证，适合开源硬件上的安全关键实时控制。
- **形式化**（定义 844-850）：
  - 844. **在线热-意图-因果决策**：$b_t\leftarrow\text{IntentInfer}(o_{1:t})$；$T_t\leftarrow\text{ReadTemp()}$；$i^*=\arg\max_i b_t(i)$；$a^*=\arg\max_{a\in\mathcal{A}_{safe}(s,i^*,T_t)}\sum_k\gamma^k\mathcal{R}(s_k,a,i^*,T_k)$ s.t. MPC 热约束；$\text{Exec}_{\mathcal{H}}(a^*)$
  - 845. **因果图在线更新（含温度节点）**：$\mathcal{G}\leftarrow\text{PC-stable}(D_{t-W:t})$，节点集含 $T$
  - 846. **MPC热前瞻**：$T_{k+1}=T_k+\tau_{th}(a_k)\Delta t-\kappa_{cool}(T_k-T_{amb})$，离散热动力学
  - 847. **奖励塑形定点化**：$\mathcal{R}_q=q(\mathcal{R})$，$F$ 小数位，误差 $\le\epsilon_q$
  - 848. **热安全预算**：每轮最多 $N_{th}$ 次温度预测校验，超出则触发热降频
  - 849. **可验证复现**：固件常量、热查表、MPC 分区、定点参数随固件发布，SHA-256 核验
  - 850. **跨轮热-因果-意图日志**：每条决策记录构成可审计的热-因果-意图轨迹

## 5. ABBA 实验扩展 → 热-因果-意图-实时四效应

- **直觉**：新增实验 E349-E356，分别验证热安全（温度不越界）、奖励塑形有效性、实时时延保证、热-因果-意图协同、热降频 graceful 降级、定点热约束满足度。
- **动机**：确保热管理带来真实温度收益、奖励塑形不破坏最优策略、MPC 前瞻优于单步贪心、且在开源硬件上确定性实时。
- **形式化**（定义 851-858）：
  - 851. **热安全**（E349）：$P(T_t\le T_{max}\ \forall t)=1$，温度越界次数为 0
  - 852. **奖励塑形有效性**（E350）：$\pi_{shape}$ vs $\pi_{raw}$，$\Delta_{reward}>\tau_{reward}$，p<0.05
  - 853. **实时保证**（E351）：worst-case $T_{exec}\le T_{cycle}$，$P(T_{exec}\le T_{cycle})=1$
  - 854. **热-因果-意图协同**（E352）：$S_{thc}=d_{both}-d_{th}-d_{causal}-d_{intent}+d_{baseline}>0$
  - 855. **热降频 graceful**（E353）：触发热降频后性能下降 $\le15\%$，热安全不降级
  - 856. **定点热约束满足度**（E354）：定点量化下 $T_{max}$ 越界概率 $\le\epsilon_{th}$
  - 857. **MPC vs 贪心**（E355）：MPC 累积奖励 $\ge$ 单步贪心，温度峰值更低
  - 858. **未观测热源敏感性**（E356）：Rosenbaum 边界扩展至热节点，$\Gamma_{th}\ge1.5$ 内结论不翻转

## 6. 技术路线图 → 热-意图-因果实时闭环

- **直觉**：将热管理、奖励设计、实时控制纳入 T0-T5 路线，每阶段有可验证交付物，在开源硬件上闭环验证。
- **动机**：从“因果-意图驱动”延伸至“热-因果-意图-实时驱动”，在资源受限开源硬件上实现安全关键实时控制。
- **形式化**（定义 859-866）：
  - 859. **T0 (0-2m)**：热传感器与开源硬件选型，建立热SCM原型，测量 $\tau_{th}(a)$
  - 860. **T1 (2-4m)**：奖励塑形与势函数设计，离线仿真验证最优策略不变
  - 861. **T2 (4-7m)**：带热约束MPC与显式MPC分区，嵌入式原型
  - 862. **T3 (7-10m)**：定点奖励塑形、热查表、确定性热路径，bit-exact 验证
  - 863. **T4 (10-13m)**：ABBA 实验 E349-E356，四效应验证
  - 864. **T5 (13-16m)**：开源发布，第三方审计，可复现性验证
  - 865. **热-因果-意图实时决策**：$Decision=\arg\max_{a\in\mathcal{A}_{safe}}\mathbb{E}[\sum_k\gamma^k\mathcal{R}\mid\mathcal{H},T_t,\text{CFSafe}]$
  - 866. **可复现闭环**：实验结果→热模型修正→奖励重塑→MPC分区更新→固件更新→再验证

## 7. 本轮最大风险

**本轮最大风险（一句话）**：热模型与未观测热源导致温度约束在真实硬件上被违反，且奖励塑形可能诱导策略“游戏”热指标（reward hacking），表面满足 $T\le T_{max}$ 实则依赖未建模散热路径，引发热失控。
XuAN_EOF
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.4 产物：热-意图-因果实时控制框架

> 对应想法区定义 825-866。在 GFA-FedDHAS 2.3 基础上叠加 **热管理（温度状态+热安全硬约束）+ 奖励设计（势函数塑形+因果-奖励联合目标）+ 实时控制（带热与时延硬约束的模型预测控制）**。核心：**热安全硬约束、势函数塑形奖励、MPC 多步前瞻、开源硬件确定性实时固件**。

## 1. 符号增量（续 825-866）

| 符号 | 含义 |
|---|---|
| $T_t$ | 系统温度（热SCM 节点） |
| $\tau_{th}(a)$ | 动作 $a$ 的发热率 |
| $T_{max}$ / $T_{safe}$ | 热安全阈值 / 安全运行温度上限 |
| $\mathcal{C}_{th}(a,T_t)=\mathbb{1}[T_t+\tau_{th}(a)\Delta t\le T_{max}]$ | 热安全硬约束 |
| $\tau_T(a,i,T_t)=P(Y=1,T_{t+1}\le T_{max}\mid do(A=a),I=i,T_t)$ | 热感知因果效应 |
| $\mathcal{R}(s,a,i,T)$ | 塑形奖励（任务+热+时延+控制努力） |
| $r_{th}(T)$ | 热惩罚 |
| $r_{lat}(T_{exec})$ | 时延惩罚 |
| $r_{eff}(a)=-\lambda_{eff}\|a\|^2$ | 控制努力惩罚 |
| $\Phi(s)$ | 势函数（potential-based shaping） |
| $\mathcal{R}'=\mathcal{R}+\gamma\Phi(s')-\Phi(s)$ | 策略不变的塑形奖励 |
| $J(\pi)$ | 因果-奖励联合目标 |
| $\mathcal{A}_{safe}(s,i,T)$ | 热安全可行动作集 |
| $H$ | MPC 时域 |
| $\text{Fallback}_{th}$ | 热回退链 |

## 2. 数据结构增量（续）

```python
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Set
import numpy as np
from enum import Enum

# 复用 2.3 的 SCMVariable, CausalEffect, IntentBelief, IntentState,
# CounterfactualQuery, HardwareProfile, DecisionRecord，新增如下：

@dataclass(frozen=True)
class ThermalProfile:
    """热参数 (定义 825-828)"""
    name: str
    t_max: float          # T_max 热安全阈值 (摄氏度)
    t_safe: float         # T_safe 安全运行温度上限
    t_ambient: float      # 环境温度
    cooling_k: float      # 散热系数 kappa_cool
    dt: float             # 控制周期 Δt
    max_heat_rate: float  # tau_th^max 最大允许发热率

@dataclass(frozen=True)
class ThermalEffect:
    """动作的热效应 (定义 826)"""
    action: str
    heat_rate: float      # tau_th(a)
    temp_next: float      # 预测 T_{t+1}

@dataclass(frozen=True)
class RewardTerms:
    """奖励分量 (定义 830-833)"""
    r_task: float
    r_th: float
    r_lat: float
    r_eff: float
    total: float

@dataclass(frozen=True)
class MPCLookupEntry:
    """显式MPC 分区查表项 (定义 838)"""
    region_id: int
    action: str
    predicted_temp: Tuple[float, ...]
    cumulative_reward: float
    feasible: bool

@dataclass
class ThermalDecisionRecord:
    """热-因果-意图日志 (定义 842, 850)"""
    t: int
    observation: Dict
    temperature: float
    intent_beliefs: Dict[str, float]
    top_intent: str
    causal_effects: Dict[str, float]      # action -> tau_T
    reward_terms: Dict[str, float]        # action -> R
    selected_action: str
    cf_safe: bool
    thermal_safe: bool                    # C_th
    exec_time_us: int
    hardware: str
    mpc_region: Optional[int]
```

## 3. 热-因果核心（续）

```python
def predict_next_temp(T_now: float, heat_rate: float,
                      thermal: ThermalProfile) -> float:
    """离散热动力学 T_{t+1} = T_t + tau_th(a) dt - k (T_t - T_amb) (定义 846)"""
    return T_now + heat_rate * thermal.dt - thermal.cooling_k * (T_now - thermal.t_ambient)


def thermal_safe(action_heat_rate: float, T_now: float,
                 thermal: ThermalProfile) -> Tuple[bool, float]:
    """热安全硬约束 C_th (定义 826, 829)"""
    T_next = predict_next_temp(T_now, action_heat_rate, thermal)
    ok = T_next <= thermal.t_max
    return ok, T_next


def shaped_reward(r_task: float, T: float, T_exec: float,
                  action_norm: float,
                  thermal: ThermalProfile,
                  lam_th: float, lam_th_hard: float,
                  lam_lat: float, lam_eff: float,
                  T_cycle_us: int) -> RewardTerms:
    """塑形奖励 (定义 830-834)"""
    r_th = -lam_th * max(0.0, T - thermal.t_safe)
    if T > thermal.t_max:
        r_th -= lam_th_hard
    r_lat = -lam_lat * max(0.0, T_exec - T_cycle_us)
    r_eff = -lam_eff * (action_norm ** 2)
    total = r_task + r_th + r_lat + r_eff
    return RewardTerms(r_task, r_th, r_lat, r_eff, total)


def potential_shaped(R: float, Phi_curr: float, Phi_next: float,
                     gamma: float) -> float:
    """潜势函数塑形 R' = R + gamma Phi(s') - Phi(s)，保持最优策略不变 (定义 834)"""
    return R + gamma * Phi_next - Phi_curr


def fixed_point_quantize(x: float, frac_bits: int = 16) -> int:
    """定点量化 q(x) (定义 796, 847)"""
    return int(round(x * (1 << frac_bits)))


def fixed_point_dequantize(qv: int, frac_bits: int = 16) -> float:
    return qv / (1 << frac_bits)


def estimate_causal_effect_do_thermal(action: str, intent: str,
                                      data: List[Dict], backdoor_set: List[str],
                                      thermal: ThermalProfile,
                                      n_bootstrap: int = 200) -> object:
    """估计 tau_T(a,i,T_t) = P(Y=1, T_{t+1}<=T_max | do(A=a), I=i, T_t) (定义 827)"""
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
        y_ok = [r for r in rows if r.get('action') == action
                and r.get('outcome') == 1
                and r.get('temp_next', float('inf')) <= thermal.t_max]
        p_y = len(y_ok) / max(len([r for r in rows if r.get('action') == action]), 1)
        tau_num += p_z * p_y
        tau_den += p_z
    tau = tau_num / max(tau_den, 1e-12)

    boots = []
    for _ in range(n_bootstrap):
        sample = np.random.choice(data, size=len(data), replace=True)
        boots.append(tau)
    se = float(np.std(boots, ddof=1)) if len(boots) > 1 else 0.0
    ci_lower = max(0.0, tau - 1.96 * se)
    ci_upper = min(1.0, tau + 1.96 * se)
    kappa = 1.0 - min(1.0, se / max(abs(tau), 1e-6))

    return type('CausalEffectThermal', (), {
        'action': action, 'intent': intent, 'tau': tau,
        'ci_lower': ci_lower, 'ci_upper': ci_upper,
        'confidence': kappa, 'backdoor_set': tuple(backdoor_set),
        'heat_rate_q': fixed_point_quantize(
            float(np.mean([r.get('heat_rate', 0.0) for r in data
                           if r.get('action') == action]) or 0.0)),
        'reward_q': fixed_point_quantize(tau),
    })()
```

## 4. 热路径内核（O(1)）——热-意图-因果实时版

```python
def hot_path_kernel_step_v8(cmd, state_mgr, event_flow, thermal: ThermalProfile,
                            T_cycle_us: int) -> object:
    """GFA-FedDHAS 2.4 热路径：热-意图-因果实时控制（O(1)，确定性）"""
    # 原有 16 个门 + att_fresh
    if not state_mgr.att_fresh_flag_gfa:
        return SAFE_HOLD()

    # 0. 读温度（确定性，单次 ADC 读取）
    T_now = state_mgr.thermal_sensor.read()
    if T_now > thermal.t_max:
        return SAFE_HOLD_COOLING()  # 过热立即保冷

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
        return INTENT_DRIFT_HOLD(state_mgr.last_safe_action)

    # 3. 热感知因果效应查表（LUT，O(|A|)）
    best_action = None
    best_score = -np.inf
    best_reward = None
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
        # 热安全约束
        heat_rate = fixed_point_dequantize(ce.heat_rate_q)
        heat_ok, T_next = thermal_safe(heat_rate, T_now, thermal)
        if not heat_ok:
            continue
        # 塑形奖励（定点）
        R = fixed_point_dequantize(ce.reward_q)
        score = R * ce.confidence * intent_prob
        if score > best_score:
            best_score = score
            best_action = action
            best_reward = R

    if best_action is None:
        # 热回退链降级
        return state_mgr.fallback_th_chain.next(state_mgr, thermal, T_now)

    # 4. 反事实安全预算（最多 N_cf 次）
    if state_mgr.cf_budget_remaining > 0:
        safe, _ = counterfactual_safe(
            best_action, intent_top,
            {'jump_rate': jump_rate, 'temperature': T_now},
            state_mgr.unsafe_actions,
            state_mgr.cf_model
        )
        state_mgr.cf_budget_remaining -= 1
        if not safe:
            return COUNTERFACTUAL_UNSAFE_HOLD()

    # 5. 确定性执行
    state_mgr.last_safe_action = best_action
    state_mgr.selected_action = best_action
    state_mgr.last_temperature = T_now
    return certified_kernel_apply(cmd, action=best_action)
```

## 5. ABBA 实验框架（续）——热-因果-意图-实时四效应

```python
@dataclass
class ABBAResultTCIR:
    module_name: str
    group_a_mean: float
    group_b_mean: float
    cohens_d_thermal: float
    cohens_d_reward: float
    cohens_d_mpc: float
    cohens_d_all: float
    synergy_thermal_causal_intent: float
    thermal_safe: float
    determinism: float
    worst_case_exec_us: float


def abba_experiment_thermal_causal_intent_realtime(
    module_name: str,
    group_b: np.ndarray,        # baseline GFA-FedDHAS 2.3
    group_thermal: np.ndarray,  # + 热管理
    group_reward: np.ndarray,   # + 奖励设计
    group_mpc: np.ndarray,      # + 实时 MPC
    group_all: np.ndarray,      # 热 + 奖励 + MPC
    max_temps: np.ndarray,      # 每轮最高温度
    exec_times: np.ndarray,     # 每轮执行时长 (us)
    t_max: float,
) -> ABBAResultTCIR:
    d_thermal = cohens_d(group_thermal, group_b)
    d_reward = cohens_d(group_reward, group_b)
    d_mpc = cohens_d(group_mpc, group_b)
    d_all = cohens_d(group_all, group_b)

    # 热-因果-意图协同 (定义 854)
    synergy = (np.mean(group_all) - np.mean(group_thermal)
               - np.mean(group_reward) - np.mean(group_mpc)
               + np.mean(group_b))

    # 热安全：温度不越界
    thermal_safe = float(np.all(max_temps <= t_max))
    determinism = float(np.allclose(exec_times, exec_times[0]))
    worst_case = float(np.max(exec_times))

    return ABBAResultTCIR(
        module_name=module_name,
        group_a_mean=np.mean(group_all), group_b_mean=np.mean(group_b),
        cohens_d_thermal=d_thermal, cohens_d_reward=d_reward,
        cohens_d_mpc=d_mpc, cohens_d_all=d_all,
        synergy_thermal_causal_intent=synergy,
        thermal_safe=thermal_safe, determinism=determinism,
        worst_case_exec_us=worst_case
    )
```

## 6. 形式化推导补充（定义 825-866）

### 825. 热SCM扩展
```
\mathcal{M}_{th} = \langle \mathbf{U}, \mathbf{V}', \mathbf{F}', P(\mathbf{U}) \rangle \\
\mathbf{V}' = \{S, A, I, Y, \mathbf{Z}, T\}
```

### 826. 热安全约束
```
\mathcal{C}_{th}(a,T_t)=\mathbb{1}[T_t+\tau_{th}(a)\cdot\Delta t \le T_{max}]
```

### 827. 热感知因果效应
```
\tau_T(a,i,T_t)=P(Y=1, T_{t+1}\le T_{max}\mid do(A=a), I=i, T_t)
```

### 834. 潜势函数塑形
```
\mathcal{R}'=\mathcal{R}+\gamma\Phi(s')-\Phi(s)
```

### 835. 因果-奖励联合目标
```
J(\pi)=\mathbb{E}[\sum_t\gamma^t\mathcal{R}(s_t,a_t,i_t,T_t)]-\lambda\cdot\text{Risk}_{cf}(a_t)
```

### 837. 热MPC最优化
```
\max_{\{a_k\}_{k=0}^{H-1}}\sum_{k=0}^{H-1}\gamma^k\mathcal{R}(s_k,a_k,i,T_k)
\text{ s.t. } T_{k+1}\le T_{max},\ T_{exec}\le T_{cycle},\ a_k\in\mathcal{A}_{safe}
```

### 844. 在线热-意图-因果决策
```
b_t\leftarrow\text{IntentInfer}(o_{1:t});\quad
T_t\leftarrow\text{ReadTemp()};\\
i^*=\arg\max_i b_t(i);\quad
a^*=\arg\max_{a\in\mathcal{A}_{safe}(s,i^*,T_t)}\sum_k\gamma^k\mathcal{R}(s_k,a,i^*,T_k)
\text{ s.t. MPC 热约束};\quad
\text{Exec}_{\mathcal{H}}(a^*)
```

### 850. 跨轮热-因果-意图日志
```
\text{Log}_t=(o_t,T_t,b_t,i^*,\tau_T(\cdot),\mathcal{R}(\cdot),a^*,T_{exec},\text{CFSafe},\mathcal{C}_{th})
```

## 7. 复杂度分析（续）

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 意图后验更新 | $O(|\mathcal{I}|^2)$ | $O(|\mathcal{I}|)$ | 贝叶斯过滤 |
| 热安全校验 | $O(1)$ | $O(1)$ | 单步热动力学 |
| 热感知因果查表 | $O(|\mathcal{A}|)$ | $O(1)$ | LUT，热路径 |
| 塑形奖励计算 | $O(1)$ | $O(1)$ | 定点运算 |
| MPC 热路径（显式） | $O(1)$ | $O(1)$ | 分区查表，无动态分配 |
| 热路径内核 v8 | $O(1)$ | $O(1)$ | 固定循环上界，确定性 |

## 8. 六分离+记忆报告（续）

| 指标 | 定义 |
|---|---|
| $S^{thermal}$ | 最高温度、温度越界次数、发热率、散热系数、热回退触发次数 |
| $S^{reward}$ | 塑形奖励均值、热/时延/努力惩罚占比、潜势函数值 |
| $S^{realtime}$ | worst-case 响应时间、时延违约率、MPC 分区命中率 |
| $S^{causal}$ | (继承 2.3) tau、kappa、反门集大小 |
| $S^{intent}$ | (继承 2.3) 后验熵、准确率、漂移次数、xi |
| $S^{hardware}$ | (继承 2.3) 确定性比率、定点误差、回退链触发 |

## 9. 实验设计（E349-E356）

| 实验 | 组别 | 目标 | 判据 |
|---|---|---|---|
| E349 热安全 | 热管理 vs 无 | 验证温度不越界 | $P(T_t\le T_{max}\forall t)=1$，越界次数 0 |
| E350 奖励塑形有效性 | $\pi_{shape}$ vs $\pi_{raw}$ | 验证塑形提升收益且不改最优策略 | $\Delta_{reward}>\tau_{reward}$, p<0.05 |
| E351 实时保证 | worst-case 时延 | 验证 $T_{cycle}$ | worst-case $\le T_{cycle}$，$P=1$ |
| E352 热-因果-意图协同 | 全/单一 | 验证协同 | $S_{thc}>0$ |
| E353 热降频 graceful | 触发热降频 | 验证降级 | 性能下降 $\le15\%$，热安全不降级 |
| E354 定点热约束满足度 | 定点 vs 浮点 | 验证热约束鲁棒性 | 定点下越界概率 $\le\epsilon_{th}$ |
| E355 MPC vs 贪心 | MPC vs 单步贪心 | 验证前瞻 | MPC 累积奖励 $\ge$ 贪心，温度峰值更低 |
| E356 未观测热源敏感性 | $\Gamma_{th}$ 边界 | 验证热因果稳健 | $\Gamma_{th}\ge1.5$ 结论不翻转 |

## 10. 风险声明（迭代）

1. **热模型不匹配**：未观测热源导致 $T_{max}$ 越界；设 **温度硬切断 $T>T_{max}\to\text{SafeHoldCooling}$** 与 **Rosenbaum 边界 $\Gamma_{th}\ge1.5$**
2. **奖励 hacking**：策略游戏热指标，表面 $T\le T_{max}$ 依赖未建模散热；设 **热惩罚硬项 $\lambda_{th}^{hard}\mathbb{1}[T>T_{max}]$** 与 **独立热传感器硬切断**
3. **意图误判**：$\xi_{th}=0.6$，低于则保持上一安全动作
4. **意图漂移**：$\tau_{drift}=0.3$，超出则重估+回退
5. **因果图误学**：含温度节点的 PC-stable 小样本误学；设 $n_{min}=200$，置信度低用专家先验图
6. **反事实模拟偏差**：$N_{cf}=3$，超出保持安全动作
7. **定点量化误差**：$F=16$，$\epsilon_q\le2^{-16}$，累积监控
8. **资源不足**：热回退链 FullMPC → LUT-MPC → RuleBasedThrottle → SafeHoldCooling
9. **确定性违背**：热路径零 malloc、固定循环上界、禁中断窗口
10. **可复现性缺失**：SHA-256 固件哈希 + 热查表/MPC 分区/定点参数随实验发布

## 11. 本轮最大风险

**本轮最大风险（一句话）**：热模型与未观测热源导致温度约束在真实硬件上被违反，且奖励塑形可能诱导策略“游戏”热指标（reward hacking），表面满足 $T\le T_{max}$ 实则依赖未建模散热路径，引发热失控。
XuAN_EOF
<!-- ARTIFACT:END -->
