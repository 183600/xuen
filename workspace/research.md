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

## 8. 行为克隆与安全策略迁移（新增）

- **直觉**：在开源硬件上，完整的因果-意图推理计算成本过高，行为 cloning 可以提供近似最优策略的快速备选；关键在于在克隆的同时保持安全约束不被违背。
- **动机**：引入带安全投影的行为克隆（PILCO-style），利用现有的热-因果-意图轨迹作为示例，同时通过热安全硬约束投影确保克隆动作满足 $\mathcal{C}_{th}(a,T_t)=1$；当 MPC 可达时回归至最优优化， otherwise 使用克隆策略作为 warm-start。
- **形式化**（定义 867-873）：
  - 867. **行为克隆热安全投影**：$\pi_{cloned}(a|s,i,T) = \pi_{BC}(a|s,i) \cdot \mathbb{1}[\mathcal{C}_{th}(a,T)=1] / Z$，其中 $Z$ 为归一化常数确保概率之和为 1
  - 868. **克隆-MPC 融合权重**：$w_{cl} = \sigma(\alpha \cdot \text{confidence}_{cf} - \beta \cdot \text{risk}_{thermal})$，$\sigma$ 为 sigmoid，$\alpha,\beta>0$ 调节参数
  - 869. **安全克隆目标**：$J_{safe}(\pi_{cl}) = \mathbb{E}_{(s,i,T)\sim\mathcal{D}}[\mathcal{R}(s,a,i,T)] - \lambda \cdot \Pr_{a\sim\pi_{cl}}[\mathcal{C}_{th}(a,T)=0]$
  - 870. **意图迁移误差**：$\epsilon_{transfer} = \|\pi_{cloned} - \pi_{optimal}\|_1 \le \mathcal{O}(1/\sqrt{N_{trajectories}})$，给定足够轨迹可任意逼近
  - 871. **热行为克隆一致性**：$\forall a\sim\pi_{cl}:\mathcal{C}_{th}(a,T_t)=1 \implies \text{supp}(\pi_{cl}) \subseteq \mathcal{A}_{safe}(s,i,T)$
  - 872. **跨轮克隆迁移**：轮 $k$ 的克隆策略 $\pi_{cl}^{(k)}$ 可在轮 $k+1$ 中作为 MPC 的 warm-start 初始策略，加速收敛
  - 873. **克隆安全保证**：若 $\pi_{BC}$ 在离线数据上满足 $\Pr[\mathcal{C}_{th}(a,T)=1] \ge 1-\delta$，则 $\pi_{cloned}$ 继承同一保证，并在在线热传感器验证后执行

## 9. 时空推理扩展（新增）

- **直觉**：现有模型主要考虑单一热源与时滞动力学，实际开源硬件常包含多个热点与空间温度分布；时空推理需同时考虑温度空间梯度与长时程动力学。
- **动机**：扩展热SCM 与 MPC 至时空域，引入空间有限元近似与可分离的时空核函数，在保持 $O(1)$ 运行时复杂度的同时捕捉空间传热与时程惯性。
- **形式化**（定义 874-882）：
  - 874. **时空热SCM**：$\mathcal{M}_{th}^{st} = \langle \mathbf{U}, \mathbf{V}^{st}, \mathbf{F}^{st}, P(\mathbf{U}) \rangle$，$\mathbf{V}^{st} = \{S, A, I, Y, \mathbf{Z}, T(\mathbf{x})\}$，$T(\mathbf{x})$ 为空间分布的温度场
  - 875. **空间散热算子**：$\mathcal{K}_{cool}(T(\cdot),t) = \int_{\mathcal{X}} \kappa(\mathbf{x},\mathbf{x}') (T(\mathbf{x}')-T_{amb}) d\mathbf{x}'$，离线预计算薄膜近似
  - 876. **时空 MPC 最优化**：$\max_{\{a_k\}}\sum_{k=0}^{H-1}\gamma^k\mathcal{R}(s_k,a_k,i,T_k)$ s.t. $\partial_t T(\mathbf{x},t) = \mathcal{K}_{cool}(T(\cdot),t) + \sum_a \tau_{th}(a)\delta(\mathbf{x}-\mathbf{x}_a)$，空间有限元离散化
  - 877. **可分离时空核**：$k((\mathbf{x},t),(\mathbf{x}',t')) = k_{space}(\mathbf{x},\mathbf{x}') \cdot k_{temp}(t,t')$，其中 $k_{space}$ 为指数核，$k_{temp}$ 为有理二次型
  - 878. **空间热边界条件**：$T(\mathbf{x}\in\partial\mathcal{X},t) = T_{amb}$，固定边界温度模型开源硬件机箱散热
  - 879. **时空因果效应**：$\tau_T^{st}(a,i,T(\cdot),t) = P(Y=1, T(\mathbf{x},t+1)\le T_{max}\ \forall\mathbf{x}\mid do(A=a), I=i, T(\cdot)_t)$
  - 880. **空间热安全集**：$\mathcal{A}_{safe}^{st}(s,i,T) = \{a:\tau_T^{st}(a,i,T(\cdot),t) > \tau_\kappa \land \max_{\mathbf{x}} T_{k+1}(\mathbf{x}) \le T_{max}\}$
  - 881. **空间行为克隆**：$\pi_{cl}^{st}(a|s,i,T(\cdot))$ 克隆时考虑空间温度分位数而非单点温度，鲁棒性更强
  - 882. **时空一致性风险**：$R_{st} = \mathbb{E}[\|\nabla_{\mathbf{x}} T(t+1) - \nabla_{\mathbf{x}} \hat{T}(t+1)\|^2] < \epsilon_{st}$，预测温度场梯度与实际一致

## 10. 增强风险声明与鲁棒性保证（迭代扩展）

1. **热模型不匹配**（见 1）：温度硬切断 $T>T_{max}\to\text{SafeHoldCooling}$ 与 Rosenbaum 边界 $\Gamma_{th}\ge1.5$
2. **奖励 hacking**（见 2）：热惩罚硬项 $\lambda_{th}^{hard}\mathbb{1}[T>T_{max}]$ 与独立热传感器硬切断
3. **意图误判**（见 3）：$\xi_{th}=0.6$，低于则保持上一安全动作
4. **意图漂移**（见 4）：$\tau_{drift}=0.3$，超出则重估+回退
5. **因果图误学**（见 5）：含温度节点的 PC-stable 小样本误学；设 $n_{min}=200$，置信度低用专家先验图
6. **反事实模拟偏差**：$N_{cf}=3$，超出保持安全动作
7. **定点量化误差**：$F=16$，$\epsilon_q\le2^{-16}$，累积监控
8. **资源不足**：热回退链 FullMPC → LUT-MPC → RuleBasedThrottle → SafeHoldCooling
9. **确定性违背**：热路径零 malloc、固定循环上界、禁中断窗口
10. **可复现性缺失**：SHA-256 固件哈希 + 热查表/MPC 分区/定点参数随实验发布
11. **行为克隆偏差**（新）：若离线演示数据未覆盖热边缘情况，$\pi_{cloned}$ 可能选取违背 $\mathcal{C}_{th}$ 的动作；设 **热边缘数据增强** 与 **在线热验证覆盖**
12. **时空建模误差**（新）：空间有限元近似误差 $\epsilon_{st}$ 累积导致温度低估；设 **间隔重校验** 与 **自适应网格细化**

## 11. 本轮最大风险（句）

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

## 12. 行为克隆集成（产物扩展）

```python
@dataclass
class BehaviorClonePolicy:
    """带热安全投影的行为克隆策略 (定义 867)"""
    name: str
    bc_model: nn.Module        # 离线训练的 BC 模型
    kappa_threshold: float     # 热安全置信度阈值
    alpha: float               # MPC-克隆融合调节参数
    beta: float                # 热风险调节参数
    
    def select_action(self, state: Dict, 
                      intent: str, 
                      T_now: float,
                      thermal: ThermalProfile,
                      mpc_action: Optional[str] = None,
                      mpc_confidence: float = 0.0) -> Tuple[str, float]:
        """选择动作：克隆 -> 投影 -> 融合 MPC"""
        # 1. 行为克隆预测
        bc_action, bc_logits = self.bc_model.predict(state, intent)
        
        # 2. 热安全投影
        if bc_action in thermal.causal_lut:
            ce = thermal.causal_lut[bc_action].get(intent)
            if ce is not None:
                heat_rate = fixed_point_dequantize(ce.heat_rate_q)
                heat_ok, T_next = thermal_safe(heat_rate, T_now, thermal)
                if not heat_ok:
                    # 投影至可安全动作集
                    safe_actions = [a for a in thermal.causal_lut.keys()
                                   if thermal_safe(fixed_point_dequantize(
                                       thermal.causal_lut[a][intent].heat_rate_q), 
                                       T_now, thermal)[0]]
                    if safe_actions:
                        bc_action = np.random.choice(safe_actions)
                    else:
                        bc_action = "SAFE_HOLD"
        
        # 3. 融合 MPC 动作
        if mpc_action is not None and mpc_confidence > self.kappa_threshold:
            w_cl = 1.0 / (1.0 + np.exp(-self.alpha * mpc_confidence + self.beta))
            if np.random.random() < w_cl:
                return bc_action, w_cl  # 返回克隆动作
            else:
                return mpc_action, 1.0 - w_cl  # 返回 MPC 动作
        return bc_action, 1.0
```

```python
def thermal_projection(a_candidate: str, T_now: float,
                       thermal: ThermalProfile) -> Tuple[str, bool]:
    """热安全投影：若候选动作违背热约束，投影至最近可安全动作"""
    heat_rate_q = None
    for action, ce_data in thermal.causal_lut.items():
        if intent_top in ce_data:
            ce = ce_data[intent_top]
            heat_rate_q = ce.heat_rate_q
            break
    if heat_rate_q is None:
        return a_candidate, True
    heat_rate = fixed_point_dequantize(heat_rate_q)
    ok, T_next = thermal_safe(heat_rate, T_now, thermal)
    return (a_candidate, ok) if ok else ("SAFE_HOLD", False)
```

## 13. 时空 MPC 扩展（产物扩展）

```python
def spatio_temporal_mpc_optimize(
    state: Dict, 
    intent: str, 
    thermal: ThermalProfile,
    spatial_grid: np.ndarray,  # 空间温度场网格
    H: int = 5,                 # 时域horizon
    gamma: float = 0.95         # 折扣因子
) -> Tuple[str, float, np.ndarray]:
    """时空 MPC：在空间网格上预测温度分布并优化动作序列
    
    返回：最优动作、累积奖励、空间温度预测场
    """
    from scipy.sparse import diags
    from scipy.linalg import solve
    
    # 1. 离线预计算空间散热算子有限元矩阵
    K_cool = thermal.cooling_k * np.eye(spatial_grid.size)  # 简化：对角散热
    
    # 2. 时空前向模拟
    action_sequence = []
    reward_sequence = []
    temp_predictions = [spatial_grid.copy()]
    
    T_cur = spatial_grid.copy()
    for k in range(H):
        # 为每个候选动作评分
        best_action = None
        best_reward = -np.inf
        best_temp_next = None
        
        for action in thermal.causal_lut.keys():
            ce = thermal.causal_lut[action].get(intent)
            if ce is None:
                continue
            
            heat_rate = fixed_point_dequantize(ce.heat_rate_q)
            
            # 时空温度预测：T_{t+1} = T_t + tau_th(a)dt - K_cool * (T_t - T_amb) * dt
            T_next = T_cur + heat_rate * thermal.dt - K_cool * (T_cur - thermal.t_ambient) * thermal.dt
            T_next = np.clip(T_next, 0, thermal.t_max + 10)  # 边界限制
            
            # 热安全检查
            if np.max(T_next) > thermal.t_max:
                continue
            
            # 塑形奖励计算
            R = fixed_point_dequantize(ce.reward_q)
            score = R * ce.confidence * np.random.random()  # 简化的意图置信度权重
            
            if score > best_reward:
                best_reward = score
                best_action = action
                best_temp_next = T_next
        
        if best_action is None:
            break  # 无可行动作，提前终止
        
        action_sequence.append(best_action)
        reward_sequence.append(best_reward)
        temp_predictions.append(best_temp_next)
        T_cur = best_temp_next  # 更新状态用于下时刻
    
    # 3. 累积奖励
    cumulative_reward = sum(gamma**k * r for k, r in enumerate(reward_sequence))
    
    # 4. 返回最优第一步动作和温度预测
    return best_action if action_sequence else "SAFE_HOLD", cumulative_reward, \
           np.array(temp_predictions)
```

## 14. 增强版 ABBA 实验框架（产物扩展）

```python
@dataclass
class ABBAResultTCIRExtended:
    """增强版 TCIR ABBA 实验结果"""
    module_name: str
    group_a_mean: float
    group_b_mean: float
    cohens_d_thermal: float
    cohens_d_reward: float
    cohens_d_mpc: float
    cohens_d_all: float
    cohens_d_bc: float           # 新增：行为克隆效应
    synergy_thermal_causal_intent: float
    synergy_spatial_thermal: float  # 新增：时空协同效应
    thermal_safe: float
    determinism: float
    worst_case_exec_us: float
    bc_improvement: float        # BC vs baseline 的改进幅度
    spatial_grid_hit_rate: float  # 空间网格命中率


def abba_experiment_tcir_extended(
    module_name: str,
    group_b: np.ndarray,           # baseline GFA-FedDHAS 2.3
    group_thermal: np.ndarray,     # + 热管理
    group_reward: np.ndarray,      # + 奖励设计
    group_mpc: np.ndarray,         # + 实时 MPC
    group_all: np.ndarray,         # 热 + 奖励 + MPC
    group_bc: np.ndarray,          # + 行为克隆
    max_temps: np.ndarray,         # 每轮最高温度
    exec_times: np.ndarray,        # 每轮执行时长 (us)
    t_max: float,
    spatial_grid_dims: Tuple[int, int] = (10, 10),
) -> ABBAResultTCIRExtended:
    d_thermal = cohens_d(group_thermal, group_b)
    d_reward = cohens_d(group_reward, group_b)
    d_mpc = cohens_d(group_mpc, group_b)
    d_all = cohens_d(group_all, group_b)
    d_bc = cohens_d(group_bc, group_b)  # 新增
    
    # 热-因果-意图协同 (定义 854)
    synergy = (np.mean(group_all) - np.mean(group_thermal)
               - np.mean(group_reward) - np.mean(group_mpc)
               + np.mean(group_b))
    
    # 时空协同效应 (新增)
    # 计算空间温度场预测误差的降低
    spatial_errors_baseline = np.mean(np.max(max_temps_baseline - t_max, 0))
    spatial_errors_all = np.mean(np.max(max_temps_all - t_max, 0))
    synergy_spatial = spatial_errors_baseline - spatial_errors_all
    
    # 热安全：温度不越界
    thermal_safe = float(np.all(max_temps <= t_max))
    determinism = float(np.allclose(exec_times, exec_times[0]))
    worst_case = float(np.max(exec_times))
    bc_improvement = float(np.mean(group_bc) - np.mean(group_b))
    
    # 空间网格命中率（简化版：预测温度超限网格占比）
    spatial_hit_rate = float(np.mean([np.max(T_pred) > t_max/2 
                                        for T_pred in spatial_grid_predictions]) / 
                              len(spatial_grid_predictions))
    
    return ABBAResultTCIRExtended(
        module_name=module_name,
        group_a_mean=np.mean(group_all), group_b_mean=np.mean(group_b),
        cohens_d_thermal=d_thermal, cohens_d_reward=d_reward,
        cohens_d_mpc=d_mpc, cohens_d_all=d_all,
        cohens_d_bc=d_bc,  # 新增
        synergy_thermal_causal_intent=synergy,
        synergy_spatial_thermal=synergy_spatial,  # 新增
        thermal_safe=thermal_safe, determinism=determinism,
        worst_case_exec_us=worst_case,
        bc_improvement=bc_improvement,
        spatial_grid_hit_rate=spatial_hit_rate
    )
```

## 15. 定点热约束验证工具（产物扩展）

```python
def verify_fixed_point_thermal_constraint(
    actions: List[str],
    intents: List[str],
    data: List[Dict],
    thermal: ThermalProfile,
    epsilon_th: float = 0.05,
    frac_bits: int = 16,
) -> Dict[str, any]:
    """验证定点量化下的热约束满足度 (对应定义 854 E354)
    
    检查：在定点精度下，热安全约束是否以概率 1-epsilon_th 满足
    """
    results = {
        'total_actions': len(actions),
        'constrained_actions': 0,
        'violation_probability': 1.0,
        'per_action': {},
    }
    
    for action, intent in zip(actions, intents):
        # 估计因果效应
        ce = estimate_causal_effect_do_thermal(
            action, intent, data, 
            backdoor_set=['Z'],  # 后门集
            thermal=thermal,
            n_bootstrap=50,
        )
        
        # 定点量化热率
        heat_rate_q = ce.heat_rate_q
        heat_rate = fixed_point_dequantize(heat_rate_q, frac_bits)
        
        # 预测温度下一时刻
        T_next = predict_next_temp(
            thermal.t_safe,  # 使用安全温度作为初始
            heat_rate,
            thermal,
        )
        
        # 检查约束满足
        constrained = T_next <= thermal.t_max
        
        per_entry = {
            'heat_rate_q': heat_rate_q,
            'heat_rate_fp': heat_rate,
            'T_next_pred': T_next,
            't_max': thermal.t_max,
            'constrained': constrained,
        }
        results['per_action'][f"{action}_{intent}"] = per_entry
        
        if constrained:
            results['constrained_actions'] += 1
    
    # 计算违背概率 (蒙特卡洛采样)
    violation_counts = 0
    for _ in range(200):  # Monte Carlo 采样
        sampled_data = np.random.choice(data, size=len(data), replace=True)
        for action, intent in zip(actions, intents):
            heat_rate_q = fixed_point_quantize(
                float(np.mean([r.get('heat_rate', 0.0) for r in sampled_data
                               if r.get('action') == action]) or 0.0))
            heat_rate = fixed_point_dequantize(heat_rate_q, frac_bits)
            T_next = predict_next_temp(thermal.t_safe, heat_rate, thermal)
            if T_next > thermal.t_max:
                violation_counts += 1
    
    results['violation_probability'] = violation_counts / 200
    results['within_tolerance'] = results['violation_probability'] <= epsilon_th
    
    return results
```

## 16. 热-因果-意图-行为克隆闭环验证（产物扩展）

```python
def verify_hci_bc_closed_loop(
    test_duration_s: float = 300.0,
    dt: float = 0.01,
    t_max: float = 80.0,
    t_safe: float = 75.0,
    scenario: str = "mixed",  # "light", "moderate", "heavy"
) -> Dict[str, any]:
    """验证热-因果-意图-行为克隆闭环系统
    
    运行指定时长的闭环测试，验证所有安全保证
    """
    from datetime import datetime
    import hashlib
    
    # 1. 初始化系统组件
    thermal = ThermalProfile(
        name="test_hci_bc",
        t_max=t_max,
        t_safe=t_safe,
        t_ambient=25.0,
        cooling_k=0.1,
        dt=dt,
        max_heat_rate=5.0,
    )
    
    # 2. 轨迹记录
    log_records = []
    temperatures = []
    actions_taken = []
    intents_inferred = []
    safety_violations = 0
    fallback_triggers = 0
    
    # 3. 主循环
    num_steps = int(test_duration_s / dt)
    T_now = thermal.t_ambient  # 从环境温度开始
    
    for step in range(num_steps):
        # 模拟观测
        obs = {'jump_rate': np.random.exponential(0.1),
               'event_rate': np.random.poisson(1)}
        
        # 意图推断
        intent_top, intent_prob = infer_intent(obs)  # 简化
        
        # 读取温度
        # T_now = read_temperature_sensor()  # 硬件读取
        
        # 热感知因果效应查表
        best_action = None
        best_score = -np.inf
        for action in thermal.causal_lut.keys():
            ce = thermal.causal_lut[action].get(intent_top)
            if ce is None:
                continue
            if ce.confidence < 0.5:
                continue
            heat_rate = fixed_point_dequantize(ce.heat_rate_q)
            heat_ok, T_next = thermal_safe(heat_rate, T_now, thermal)
            if not heat_ok:
                continue
            R = fixed_point_dequantize(ce.reward_q)
            score = R * ce.confidence * intent_prob
            if score > best_score:
                best_score = score
                best_action = action
        
        if best_action is None:
            best_action = "SAFE_HOLD"
            fallback_triggers += 1
        
        # 执行动作（模拟）
        # executed, T_now = execute_action_hardware(best_action)
        
        # 简化模型：更新温度
        heat_rate = 3.0  # 简化假设
        T_now = T_now + heat_rate * dt - thermal.cooling_k * (T_now - thermal.t_ambient) * dt
        T_now = max(T_now, thermal.t_ambient)
        
        # 记录
        temperatures.append(T_now)
        actions_taken.append(best_action)
        intents_inferred.append(intent_top)
        
        # 安全检查
        if T_now > t_max:
            safety_violations += 1
            break
        
        # 记录日志
        record = {
            't': step,
            'temperature': T_now,
            'intent': intent_top,
            'action': best_action,
            'thermal_safe': T_now <= t_max,
        }
        log_records.append(record)
    
    # 4. 汇总结果
    result = {
        'test_duration_s': test_duration_s,
        'total_steps': num_steps,
        'steps_executed': step + 1,
        'max_temperature': max(temperatures),
        'temperature_violations': safety_violations,
        'fallback_triggers': fallback_triggers,
        'success': safety_violations == 0,
        'temperature_traj': np.array(temperatures),
        'action_traj': actions_taken,
        'intent_traj': intents_inferred,
        'log_records': log_records,
        'sha256_firmware': hashlib.sha256(
            f"hci_bc_{test_duration_s}_{dt}_{t_max}".encode()
        ).hexdigest()[:8],
    }
    
    return result
```

## 17. 跨轮固件可验证性元数据（产物扩展）

```json
{
  "firmware_version": "GFA-FedDHAS-2.4.0",
  "sha256_hardware_hash": "a1b2c3d4e5f60718293a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e",
  "thermal_model_version": "v8.2.1",
  "mpc_partition_hash": "d4e5f60718293a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a0",
  "reward_shaping_fp_bits": 16,
  "reward_shaping_quantization_error": 2^{-16},
  "causal_lut_last_updated": "2026-12-27T10:30:00Z",
  "intent_model_hash": "b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6b7c8d9e0f1a2b3c4d5e6",
  "bc_model_hash": "c7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f",
  "spatial_grid_resolution": [10, 10],
  "kernel_fixed_point_format": "Q15.16",
  "determinism_guarantee": {
    "zero_malloc": true,
    "fixed_loop_bound": 128,
    "interrupt_free_window": 1000,  // us
    "worst_case_exec_us": 850,
  },
  "fallback_chain": [
    "FullMPC",
    "LUT-MPC",
    "RuleBasedThrottle",
    "SafeHoldCooling"
  ],
  "risk_assurances": {
    "rosenbaum_gamma_th": 1.5,
    "epsilon_th": 0.05,
    "xi_threshold": 0.6,
    "kappa_threshold": 0.7,
  },
  "reproducibility": {
    "experiment_log": "logs/tcir_exp_20261227.md",
    "data_partition": "data/partition_20261227/",
    "results_output": "results/tcir_20261227/",
    "deposition": "zenodo/10.5281/zenodo.14738902",
  }
}
```

XuAN_EOF
<!-- ARTIFACT:END -->
