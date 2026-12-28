<!-- IDEA:START -->
# 灵感循环 · 第 5 轮（新算法设计；灵感词：自主导航 / 用户体验 / 创新点）

> 检索日期：2027-01-01。承接第 4 轮 EVL-FR 2.8（定义 1001-1024），本轮提出 **GFA-FedDHAS 2.9：自主导航式舒适巡航框架 (Autonomous-Navigation Comfort Cruise, ANCC)**。核心洞察：2.6-2.8 依次回答了"动作安不安全"（DDR 投影）、"意图是什么 / 该不该做"（VITI + 伦理审查）、"出了错怎么办"（失败恢复），但整个系统仍是**无时间维度的逐帧反应式控制**——它不知道"何时到达、走哪条路径、路上体验如何"。自主导航恰好提供了一整套成熟范式可整体移植：**定位**（我在哪）→ **建图**（地形与动力学场）→ **全局规划**（带 ETA 的路线）→ **跟踪控制**（循线 + 护栏）→ **重路由**（遇阻改道而非硬闯）。用户体验则把散落各轮的指标统一为**乘车质量协议**：平顺性、超调、ETA 兑现率、打扰率、解释透明度。核心主张：**意图是目的地，热安全是车道护栏，伦理是禁行区，失败恢复是重路由与救援，而 UX 协议是这趟旅程的计分板——从"隐形空调"升级为"给用户一条看得见、说到做到的舒适路线"。**

## 43. 舒适空间与定位 → 把楼宇当作可导航地形

- **直觉**：导航器永远先回答"我在哪"。热系统同理：M 个分区的温度/湿度/变化率/功率构成高维"位置"；传感器噪声与视觉失效（2.8 定义 1008）之下，没有带置信度的定位，一切规划都是空中楼阁。
- **动机**：2.8 的 VLM grounding 依赖视觉回答"哪里"，但视觉通道本身会失效；把多传感器（温度计、湿度计、功率计、红外占用）滤波融合为带协方差的舒适状态，让"我在哪"拥有不依赖单一模态的退路。
- **形式化**（定义 1025-1029）：
  - 1025. **舒适状态向量**：$\mathbf{x}_c = (\mathbf{T}, \mathbf{RH}, \dot{\mathbf{T}}, \mathbf{P}) \in \mathcal{X}_c \subset \mathbb{R}^{4M}$，分区温度、湿度、温度变化率、功率。
  - 1026. **个人舒适场**：$\kappa(\mathbf{x}_c, p) = \exp\left(-\|\mathbf{T} - \mathbf{T}^*(p)\|^2_{\Sigma_p^{-1}} - \eta_{rh}\,|\overline{RH} - RH^*| - \eta_{\dot T}\,\|\dot{\mathbf{T}}\|_1\right) \in [0,1]$，$p$ 为个人舒适画像（偏好温度 $\mathbf{T}^*$、容忍带宽 $\Sigma_p$、对变化率的敏感度）。
  - 1027. **舒适地形图**：$\hat\Phi_\theta(\mathbf{x}_c, \mathbf{a}, \Delta t) \mapsto \mathbf{x}_c'$ 为学习的热动力学模型（"地形"），训练数据来自 2.6 DDR 历史轨迹与 2.8 失败日志（定义 1024），并在线用预测残差修正。
  - 1028. **舒适定位**：EKF/粒子滤波融合多传感器得 $(\hat{\mathbf{x}}_c, \Sigma_c)$；视觉失效（定义 1008）时自动降权视觉通道。
  - 1029. **定位退化条件**：$\mathcal{L}_{deg} = \mathbb{1}[\mathrm{tr}(\Sigma_c) > \sigma^2_{max}]$；成立时不做任何规划，直接移交 2.8 的 SafeHold（定义 1023）。

## 44. 目的地与舒适路线规划 → 带禁区的动力学规划

- **直觉**：用户说"卧室 24 度、一小时内"就是导航目的地；规划器在学到的地形图上找一条省油（能耗）、平稳（不忽冷忽热）、守交规（不越热安全线、不进伦理禁区）的路线，并承诺 ETA。
- **动机**：2.7 的意图接地只回答"做什么"，没有回答"何时、以何路径、多久到达"；把意图翻译成**目标集合 + 截止时间 + 巡航模式**，控制才从"逐帧最优"升级为"可解释、可承诺的服务"。
- **形式化**（定义 1030-1035）：
  - 1030. **目的地集合**：$G = \{\mathbf{x} : \kappa(\mathbf{x}, p) \ge \kappa_{goal}\}$，由 2.7 接地意图（定义 955-982）经槽位解析生成，附带截止步数 $t_{goal}$ 与巡航模式 $m_{cruise} \in \{eco, standard, fast\}$。
  - 1031. **路线代价泛函**：$J(\tau) = \sum_{t=0}^{H-1}\left[w_E E_t + w_\kappa (1-\kappa(\mathbf{x}_t, p)) + w_j \|\mathbf{a}_t - \mathbf{a}_{t-1}\|_2^2\right] + w_T \max(0, TTC(\tau) - t_{goal})$。
  - 1032. **规划问题**：$\tau^* = \arg\min_\tau J(\tau)$ s.t. $\mathbf{x}_t \notin \mathcal{O}$（定义 1035）、$T_m \le T_{max}\ \forall m$（定义 950 硬约束）、执行器限幅；采样式动力学规划 + 上一轮路线暖启动。
  - 1033. **ETA 与诚实余量**：$TTC(\tau) = \min\{t : \kappa(\mathbf{x}_t, p) \ge \kappa_{goal}\}$；对外报告 $\mathrm{ETA}_{rep} = \lceil TTC \cdot (1 + c_\sigma \mathrm{tr}(\Sigma_c)) \rceil$——**宁可承诺宽，不可承诺假**。
  - 1034. **重路由触发**：$\mathcal{R}_{re} = \mathbb{1}[\|\hat{\mathbf{x}}_c - \tau^*_t\|_{Q_r} > \delta_{off}] \lor$ 持续扰动（定义 1044）$\lor$ 地图残差超阈；受每小时预算 $K_{replan}$ 约束。
  - 1035. **三类禁区（伦理约束地图化）**：$\mathcal{O} = \mathcal{O}_{th} \cup \mathcal{O}_{fair} \cup \mathcal{O}_{priv}$：热危险区（$T_m > T_{max} - \delta$）、公平禁区（对 2.8 定义 1011 中 $\psi_{fair}$ 持续低分的区域禁止再加热）、隐私禁区（未授权摄像头/语音区域，来自定义 1014）。

## 45. 用户体验度量 → 乘车质量协议

- **直觉**：乘客评价旅程用"稳不稳、多久到、有没有绕路、司机烦不烦人"；热系统同理：温度不抖、说到做到、少打扰、解释得清。
- **动机**：2.7 用意图熵决定"问不问"，2.8 用伦理分决定"做不做"，但缺少**统一体验计分板**做离线评测与在线调参；本节补齐，让后续每轮迭代有可比较的 UX 基线（回应本轮灵感词"用户体验"）。
- **形式化**（定义 1036-1041）：
  - 1036. **平顺性**：$jerk = \frac{1}{H-2}\sum_t \|\ddot{\mathbf{T}}_t\|_2$（热晕车）；执行器抖动 $\frac{1}{H}\sum_t \|\Delta\mathbf{a}_t - \Delta\mathbf{a}_{t-1}\|_2$。
  - 1037. **超调量**：$over = \max_{t,m}(T_{m,t} - T_m^*(p))_+$。
  - 1038. **ETA 兑现率**：$\eta_{honest} = \mathrm{freq}\left[\,|TTC_{rep} - TTC_{act}| \le \epsilon_{eta}\,\right]$ 的滑动窗口估计；导航产品的信任来自"说到做到"。
  - 1039. **打扰率**：每日确认提示次数（复用 2.7 确认流）；目标：仅在意图熵 $H(I|u,\mathbf{v})$（定义 1006）高时打扰。
  - 1040. **解释透明度**：路线解释 = ETA + 代价前三贡献项 + 伦理绕行原因（复用 2.8 定义 1009-1016 的拒绝理由）。
  - 1041. **体验综合分**：$UX = \alpha_1 \bar\kappa + \alpha_2(1-\overline{over}) + \alpha_3(1-\overline{jerk}) + \alpha_4 \overline{\eta_{honest}} - \alpha_5 \overline{n_{int}}$。

## 46. 舒适巡航跟踪 → 创新点核心：贴线 + 护栏 + 横风

- **直觉**：规划出路线只是开始；开车做三件事：贴线（跟踪 MPC）、护栏（CBF 与 2.6 投影兜底）、感知横风（扰动观测：开窗、来客、日晒），横风太猛就改道而不是硬扛。
- **动机**：2.6 的 DDR 投影保证瞬时动作安全，但那是"贴线"的极限情形——它没有路线概念；本节让 MPC 以路线为参考、以投影为护栏、以扰动观测决定"改道还是硬扛"，三者各司其职。
- **形式化**（定义 1042-1046）：
  - 1042. **跟踪 MPC**：$\mathbf{a}_t = \arg\min_{\mathbf{a}} \sum_{k=1}^{N_p}\|\hat{\mathbf{x}}_{t+k}(\mathbf{a}) - \tau^*_{t+k}\|_Q^2 + \|\mathbf{a}_{t+k}\|_R^2 + \rho\|\mathbf{a}_{t+k} - \mathbf{a}^{ddr}\|^2$，$\mathbf{a}^{ddr}$ 为 2.6 学生策略原生动作（正则项保住蒸馏优势）。
  - 1043. **CBF 护栏**：$h(\mathbf{x}) = T_{max} - \max_m T_m \ge 0$，要求 $\dot h \ge -\gamma h$；在 2.6 投影之外再叠一阶安全滤波，双保险。
  - 1044. **扰动观测器**：$\hat d_t = \|\hat{\mathbf{x}}_{t+1}^{meas} - \hat\Phi_\theta(\hat{\mathbf{x}}_t, \mathbf{a}_t)\|$ 的滑动统计；持续判定 $\mathbb{1}[\hat d > \delta_d\ \text{持续}\ n_d\ \text{步}]$。
  - 1045. **巡航模式**：$eco$（放宽 $t_{goal}$、$w_E\uparrow$）/ $standard$ / $fast$（收紧 $t_{goal}$、$w_T\uparrow$），由 2.7 意图的紧急度槽位驱动。
  - 1046. **扰动-重路由联动**：持续扰动成立才触发定义 1034 重路由（如"开窗 → 提示关窗 + 修改路线补冷"）；非持续扰动在护栏内硬扛，避免频繁改道伤体验。

## 47. 与 2.6/2.7/2.8 的集成与前向保证

- **直觉**：ANCC 不替换任何前轮组件，而是给它们发"驾照"：VITI 当方向盘（目的地输入），DDR 当底盘（安全投影），EVL-FR 当交规与故障救援，UX 协议当年检。
- **动机**："在前人基础上改进"是本循环的纪律；显式列出职责矩阵与安全论证链，避免集成后的责任真空（谁都不再检查热安全）。
- **形式化**（定义 1047-1050）：
  - 1047. **职责矩阵**：2.7 VITI → 目的地/紧急度/确认流；2.9 ANCC → 定位/建图/规划/跟踪/ETA/UX；2.6 DDR → 动作级热安全投影（定义 950）；2.8 EVL-FR → 伦理禁区（定义 1035）与失败重路由（定义 1019-1024）。
  - 1048. **路线可行性（后向可达集近似）**：$\mathrm{Feas}(\tau) = \mathbb{1}[\forall t: \mathbf{x}_t \in \mathcal{B}_{safe}]$，$\mathcal{B}_{safe}$ 由 $\hat\Phi_\theta$ 加不确定性余量回推；不可行路线在规划器内直接剪枝，绝不交给执行层。
  - 1049. **重路由有界性**：每小时重规划 $\le K_{replan}$，且进度势函数 $\Phi_{prog}(t) = \mathrm{dist}(\kappa(\mathbf{x}_t, p), \kappa_{goal})$ 在成功重路由后非增（暖启动 + 预算限制防震荡）。
  - 1050. **画像在线更新**：以 2.7 语音反馈（"太冷了/正好"）为臂的上下文 bandit：$\theta_p \leftarrow \theta_p + \alpha_{ls}\,\nabla_{\theta_p}\hat\kappa$，学习率随样本量 $1/\sqrt{n}$ 衰减。

## 48. ANCC 算法完整步骤

**输入**：控制域 $\Omega$、分区 $\{\Omega_m\}_{m=1}^M$、DDR 2.6 控制器、VITI 2.7 交互栈、EVL-FR 2.8 控制器、初始画像 $p_0$、地形模型 $\hat\Phi_\theta$、配置 $(K_{replan}, \delta_{off}, \kappa_{goal}, \sigma^2_{max}, \epsilon_{eta}, N_p, H)$。

1. **定位**：多传感器融合得 $(\hat{\mathbf{x}}_c, \Sigma_c)$（定义 1028）；若 $\mathcal{L}_{deg}$（定义 1029）→ 转步骤 7。
2. **目的地获取**：调用 2.7 接地意图（定义 955-982、1001-1008）解析 $G, t_{goal}, m_{cruise}$（定义 1030、1045）；无新指令沿用现行路线。
3. **建图更新**：用一步预测残差在线修正 $\hat\Phi_\theta$（定义 1027）；刷新禁区 $\mathcal{O}$（定义 1035，含 2.8 伦理状态）。
4. **全局规划**：采样式动力学规划（定义 1032）+ 后向可达剪枝（定义 1048）产出 $\tau^*$；报告 $\mathrm{ETA}_{rep}$（定义 1033）与路线解释（定义 1040）。
5. **跟踪巡航**：跟踪 MPC（定义 1042）→ CBF 滤波（定义 1043）→ DDR 投影兜底（定义 950）；扰动观测（定义 1044）持续 → 触发重路由（定义 1046、1034，预算 1049）。
6. **交规与救援**：每步先过 2.8 伦理审查（定义 1015）与失败监测（定义 1019）；恢复动作作为"应急车道"，其样本仍入 $\mathcal{D}_{new}$（定义 1021）。
7. **降级与终止**：定位退化、恢复超轮（定义 1023）或重路由超预算 → 全局 SafeHold 并上报用户/人工。
8. **体验结算与画像更新**：滚动计算 UX 五指标（定义 1036-1041）；语音反馈驱动 bandit 更新 $p$（定义 1050）；UX 超阈 → 调权 / 触发重蒸馏（接 2.6）。

## 49. 复杂度分析

- 定位：EKF 协方差传播 $O(M^2)$，对角近似 $O(M)$；$M \le 16$ 时可忽略。
- 建图更新：每步 $O(1)$（在线梯度）。
- 全局规划：$N_s$ 条候选 × 视界 $H$：$O(N_s H M)$；暖启动 + 增量修复常态近 $O(HM)$；预算 $K_{replan}$ 封顶最坏情况。
- 跟踪 MPC：$N_p$ 步 QP，ADMM 暖启动 $O(N_p \cdot n_{iter} \cdot M)$；双层视界（路线级 $H{=}24$@5min + 跟踪级 $N_p{=}8$@30s）解耦计算。
- UX 结算与 ETA：滑动统计 $O(1)$ 每步；解释为 $O(1)$ 模板文本。

## 50. 正确性论证

**引理 1（安全性保持）**：规划器只输出 $\mathrm{Feas}(\tau)=1$ 的路线（定义 1048 剪枝）；执行层依次叠加 CBF 滤波（定义 1043）与 DDR 投影（定义 950）。三者均为集合不变性滤波，按 CBF 标准论证，闭环轨迹前向不变于安全集——ANCC 的规划层不引入任何新的热违规路径。

**引理 2（收敛与 ETA 诚实）**：无持续扰动且地图误差有界 $\epsilon_\Phi$ 时，跟踪误差以 $O(\epsilon_\Phi)$ 放大（标准 MPC 扰动界），故 $TTC_{act} \le TTC_{rep} \le TTC_{plan}(1 + c_\sigma \mathrm{tr}(\Sigma_c)) + O(\epsilon_\Phi)$；在定义 1033 的余量下，定义 1038 的兑现率以概率 $\ge 1-\delta$ 成立。

**引理 3（终止性）**：重路由预算（定义 1049）+ 进度势函数非增 + 2.8 恢复轮数上界（定义 1023）⇒ 算法要么有限步到达 $G$，要么落入 SafeHold；无死循环。

**定理（ANCC 安全-体验）**：在引理 1-3 条件下，ANCC 轨迹始终热安全；在画像收敛（定义 1050）与地图误差有界假设下，其 UX 综合分（定义 1041）在期望意义上不低于无规划的反应式基线（2.8 EVL-FR），且打扰率不增（确认仅在意图熵高时发出，定义 1039）。

## 51. 已知风险

- **地形图模型偏差**：$\hat\Phi_\theta$ 学错（季节漂移、楼宇改造、设备老化）会让 ETA 系统性失真、路线"带进死胡同"。
- **画像冷启动**：新用户样本稀少，bandit（定义 1050）前期可能给出偏离偏好的 $\kappa_{goal}$，初期体验受损。
- **双层视界延迟**：路线级 + 跟踪级计算叠加，低端网关可能超 WCET，反而触发 2.8 恢复路径（自食其尾）。
- **打扰率与安全的张力**：为压低打扰率抬高确认门槛，可能在意图歧义时误执行，与 2.7 的保守确认原则冲突。
- **UX 权重主观性**：$\alpha_{1:5}$ 与 PMV 参数仍需人工标定；跨用户不可比。

## 52. 本轮最大风险

**本轮最大风险（一句话）**：学到的舒适地形图 $\hat\Phi_\theta$ 一旦存在未被察觉的模型偏差，规划路线的可行性与 ETA 承诺将系统性背离现实（导航式"死胡同"），跟踪层被迫高频重路由，把本轮赖以为卖点的时间维度体验（ETA 兑现、平顺）变成最大的体验负资产。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.9 产物：自主导航式舒适巡航框架 (ANCC)

> 对应想法区定义 1025-1050。在 2.8 EVL-FR 之上叠加**定位-建图-规划-跟踪-重路由**的导航范式与**UX 计分板**。复用关系：**2.7 VITI = 目的地输入，2.6 DDR = 底盘与安全投影，2.8 EVL-FR = 交规（伦理禁区）+ 救援（失败重路由），2.9 ANCC = 导航仪 + 司机 + 体验仪表盘**。以下代码为可执行骨架：热动力学与 DDR/VLM 组件按 2.5-2.8 的接口以占位实现，接口签名与各轮定义一一对应。

## 1. 符号增量（续 1025-1050）

| 符号 | 含义 |
|---|---|
| $\mathbf{x}_c$ | 舒适状态向量（定义 1025） |
| $\kappa(\mathbf{x}_c, p)$ | 个人舒适场（定义 1026） |
| $\hat\Phi_\theta$ | 舒适地形图 / 学习动力学（定义 1027） |
| $(\hat{\mathbf{x}}_c, \Sigma_c)$ | 滤波定位与置信度（定义 1028-1029） |
| $G, t_{goal}, m_{cruise}$ | 目的地集合 / 截止 / 巡航模式（定义 1030、1045） |
| $J(\tau), \tau^*$ | 路线代价与最优路线（定义 1031-1032） |
| $TTC, \mathrm{ETA}_{rep}$ | 到达时间与诚实余量报告值（定义 1033） |
| $\mathcal{O}$ | 三类禁区：热/公平/隐私（定义 1035） |
| $jerk, over, \eta_{honest}, n_{int}, UX$ | 乘车质量五指标（定义 1036-1041） |
| $h(\mathbf{x}), \gamma$ | CBF 护栏与裕度（定义 1043） |
| $\hat d_t, \delta_d, n_d$ | 扰动观测与持续判定（定义 1044） |
| $K_{replan}, \delta_{off}$ | 重路由预算与偏航阈值（定义 1034、1049） |
| $\mathcal{B}_{safe}, \mathrm{Feas}(\tau)$ | 后向可达集近似与路线可行性（定义 1048） |

## 2. 数据结构增量

```python
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Sequence, Tuple
from enum import Enum

import numpy as np

# 复用 2.5/2.6/2.7/2.8：ThermalProfile, DDROnlineController（定义 950），
# GroundedIntent / IntentRiskAssessment（定义 955-982），
# EVLFRController / FailureLog（定义 1001-1024）。本轮新增：


class CruiseMode(str, Enum):
    "巡航模式（定义 1045）：eco 省能 / standard 均衡 / fast 抢时间"
    ECO = "eco"
    STANDARD = "standard"
    FAST = "fast"


@dataclass(frozen=True)
class ComfortProfile:
    "个人舒适画像 p（定义 1026、1050）"
    target_temp: Tuple[float, ...]            # T*(p)：各区偏好温度
    sigma: Tuple[float, ...]                  # Σ_p：容忍带宽（对角）
    eta_rh: float = 0.02                      # 湿度敏感度
    eta_rate: float = 0.50                    # 变化率敏感度（热晕车体质）


@dataclass(frozen=True)
class ComfortState:
    "舒适状态（定义 1025、1028）：滤波后的 x̂_c 与置信度"
    temps: np.ndarray
    humidity: np.ndarray
    rates: np.ndarray
    power: np.ndarray
    cov_norm: float                           # tr(Σ_c)
    localized: bool                           # 未退化（定义 1029）

    def kappa(self, p: ComfortProfile) -> float:
        "舒适场值 κ（定义 1026）"
        d_t = (np.asarray(self.temps) - np.asarray(p.target_temp)) / (np.asarray(p.sigma) + 1e-6)
        shape = float(np.sum(d_t ** 2))
        rh_dev = float(np.mean(np.abs(self.humidity - 0.5)))
        return float(np.exp(-shape - p.eta_rh * rh_dev - p.eta_rate * float(np.abs(self.rates).sum())))

    def flat(self) -> np.ndarray:
        return np.concatenate([self.temps, self.humidity, self.rates, self.power])


@dataclass(frozen=True)
class GoalSet:
    "目的地（定义 1030）：κ 目标带 + 截止步数 + 巡航模式"
    kappa_goal: float
    deadline_step: Optional[int]
    mode: CruiseMode


@dataclass(frozen=True)
class ObstacleSet:
    "禁区集合（定义 1035）：热危险区 + 公平/隐私禁区（2.8 伦理约束的地图化）"
    t_max: float
    thermal_margin: float = 1.0
    fairness_zones: Tuple[int, ...] = ()      # ψ_fair 持续低分的区域（2.8 定义 1011）
    privacy_zones: Tuple[int, ...] = ()       # 未授权感知区域（2.8 定义 1014）

    def blocked(self, temps: np.ndarray, action: Optional[np.ndarray] = None) -> bool:
        "热危险区：超 T_max 即禁行；公平禁区：接近上限时禁止对该区继续加热"
        if float(np.max(temps)) > self.t_max:
            return True
        if action is not None:
            for z in self.fairness_zones:
                if action[z] > 0 and temps[z] > self.t_max - self.thermal_margin:
                    return True
        return False


@dataclass(frozen=True)
class ComfortRoute:
    "舒适路线 τ（定义 1031-1033）"
    states: Tuple[ComfortState, ...]
    actions: Tuple[np.ndarray, ...]
    eta_steps: int                            # TTC（规划器内部）
    eta_reported: int                         # ETA_rep（诚实余量，定义 1033）
    cost: float
    feasible: bool
    explanation: Tuple[str, ...]              # 定义 1040


@dataclass(frozen=True)
class ANCCConfig:
    "ANCC 配置（定义 1032-1046、1048-1049）"
    horizon: int = 24                         # 路线级视界 H（5 min/步 ≈ 2 h）
    n_samples: int = 64                       # 采样候选数 N_s
    n_mpc: int = 8                            # 跟踪级视界 N_p
    w_energy: float = 1.0
    w_comfort: float = 2.0
    w_jerk: float = 0.5
    w_late: float = 3.0
    off_track_thresh: float = 0.15            # δ_off（定义 1034）
    replan_budget_per_hour: int = 4           # K_replan（定义 1049）
    sigma_max: float = 2.0                    # σ²_max（定义 1029）
    eta_honest_eps: float = 5                 # ε_eta（步）
    c_sigma: float = 0.5                      # ETA 诚实余量系数
    dist_delta: float = 0.1                   # δ_d（定义 1044）
    dist_persist_steps: int = 3               # n_d
    cbf_gamma: float = 0.5                    # γ（定义 1043）
    t_max: float = 28.0


@dataclass(frozen=True)
class RideMetrics:
    "乘车质量（定义 1036-1041）"
    jerk: float
    overshoot: float
    eta_honesty: float
    interruptions: int
    comfort_avg: float
    ux_score: float


@dataclass(frozen=True)
class ANCCStepResult:
    "ANCC 单步结果（算法步骤 1-8）"
    action: np.ndarray
    source: str                               # cruise / ethics_throttled / evlfr_recover / safe_hold
    route_feasible: bool
    eta_reported: int
    disturbance: float
    disturbance_persistent: bool
    replanned: bool
    ride: RideMetrics
    note: str


# ---- 定位与建图（定义 1027-1029）----

def localize_comfort_state(
    prior_mean: np.ndarray,
    prior_cov: np.ndarray,
    readings: np.ndarray,
    noise_cov: np.ndarray,
    visual_ok: bool,
    sigma_max: float,
) -> ComfortState:
    "舒适定位（定义 1028）：标量化 EKF；视觉失效（2.8 定义 1008）时膨胀先验协方差降权"
    cov = prior_cov * 2.0 if not visual_ok else prior_cov
    gain = cov / (cov + noise_cov + 1e-9)
    mean = prior_mean + gain * (readings - prior_mean)
    cov_post = float(np.mean((1.0 - gain) * cov))
    m = max(1, len(mean) // 4)
    return ComfortState(
        temps=mean[:m],
        humidity=mean[m:2 * m],
        rates=mean[2 * m:3 * m],
        power=mean[3 * m:4 * m],
        cov_norm=cov_post,
        localized=bool(cov_post <= sigma_max),
    )


def comfort_dynamics(
    x: ComfortState, action: np.ndarray, dt: float, map_bias: np.ndarray
) -> ComfortState:
    "地形图 Φ̂（定义 1027）：一阶热模型 + 在线学习偏置；部署时替换为学习模型"
    m = x.temps.shape[0]
    rc = 0.08 + 0.02 * np.sin(np.linspace(0.0, np.pi, m))   # 各区热惯性（占位）
    next_temps = x.temps + dt * (rc * (action[:m] - x.temps) + 0.01 * map_bias[:m])
    return ComfortState(next_temps, x.humidity, next_temps - x.temps, x.power,
                        x.cov_norm, x.localized)


# ---- 目的地与规划（定义 1030-1035、1048）----

def build_goal_set(intent: Dict[str, float]) -> GoalSet:
    "目的地构建（定义 1030、1045）：解析 2.7 接地意图的槽位"
    mode = CruiseMode(str(intent.get("mode", CruiseMode.STANDARD.value)))
    deadline = intent.get("deadline_steps")
    return GoalSet(
        kappa_goal=float(intent.get("kappa_goal", 0.8)),
        deadline_step=int(deadline) if deadline is not None else None,
        mode=mode,
    )


def compute_ttc(states: Sequence[ComfortState], p: ComfortProfile, kappa_goal: float) -> int:
    "ETA（定义 1033）：首次 κ ≥ κ_goal 的步数，达不到则返回视界末尾"
    for t, s in enumerate(states):
        if s.kappa(p) >= kappa_goal:
            return t
    return len(states) - 1


def rollout_feasible(
    x0: ComfortState,
    actions: np.ndarray,
    dt: float,
    map_bias: np.ndarray,
    obstacles: ObstacleSet,
) -> Optional[List[ComfortState]]:
    "可行性 rollout（定义 1048）：后向可达集近似——任何一步触禁区即整条剪枝"
    x = x0
    states = [x]
    for t in range(actions.shape[0]):
        x = comfort_dynamics(x, actions[t], dt, map_bias)
        if obstacles.blocked(x.temps, actions[t]):
            return None
        states.append(x)
    return states


def route_cost(
    states: Sequence[ComfortState],
    actions: np.ndarray,
    p: ComfortProfile,
    cfg: ANCCConfig,
    goal: GoalSet,
    dt: float,
) -> float:
    "路线代价 J（定义 1031），巡航模式（定义 1045）调制迟到惩罚"
    energy = float(np.abs(actions).sum()) * dt
    discomfort = float(sum(1.0 - s.kappa(p) for s in states[1:]))
    jerk = float(np.abs(np.diff(actions, axis=0)).sum()) if actions.shape[0] >= 2 else 0.0
    late_scale = {"eco": 0.5, "standard": 1.0, "fast": 3.0}[goal.mode.value]
    late = 0.0
    if goal.deadline_step is not None:
        late = max(0, compute_ttc(states, p, goal.kappa_goal) - goal.deadline_step)
    return (cfg.w_energy * energy + cfg.w_comfort * discomfort
            + cfg.w_jerk * jerk + cfg.w_late * late_scale * late)


def sample_actions(
    m: int, horizon: int, warm_start: Optional[ComfortRoute], scale: float, rng: np.random.Generator
) -> np.ndarray:
    "候选动作采样：第一条候选 = 纯暖启动（上轮路线，定义 1049 防震荡）"
    if warm_start is not None and len(warm_start.actions) == horizon:
        base = np.stack(warm_start.actions)
    else:
        base = np.zeros((horizon, m))
    return np.clip(base + rng.normal(0.0, scale, size=base.shape), -1.0, 1.0)


def explain_route(cost_terms: Dict[str, float], eta_reported: int) -> Tuple[str, ...]:
    "解释透明度（定义 1040）：ETA + 代价前三贡献；伦理绕行原因由 2.8 追加"
    top3 = sorted(cost_terms.items(), key=lambda kv: -kv[1])[:3]
    return (f"ETA≈{eta_reported} 步",) + tuple(f"{k}≈{v:.2f}" for k, v in top3)


def plan_comfort_route(
    x0: ComfortState,
    goal: GoalSet,
    p: ComfortProfile,
    cfg: ANCCConfig,
    map_bias: np.ndarray,
    dt: float,
    obstacles: ObstacleSet,
    warm_start: Optional[ComfortRoute] = None,
    seed: int = 0,
) -> Optional[ComfortRoute]:
    "采样式动力学规划（定义 1032）：CRS 采样 + 禁区剪枝 + 暖启动"
    rng = np.random.default_rng(seed)
    m = x0.temps.shape[0]
    best, best_cost = None, float("inf")
    for k in range(cfg.n_samples):
        cand = sample_actions(m, cfg.horizon, warm_start, 0.0 if k == 0 else 1.0, rng)
        states = rollout_feasible(x0, cand, dt, map_bias, obstacles)
        if states is None:
            continue
        cost = route_cost(states, cand, p, cfg, goal, dt)
        if cost < best_cost:
            best_cost = cost
            eta = compute_ttc(states, p, goal.kappa_goal)
            eta_rep = int(np.ceil(eta * (1.0 + cfg.c_sigma * x0.cov_norm)))
            terms = {
                "energy": cfg.w_energy * float(np.abs(cand).sum()) * dt,
                "discomfort": cfg.w_comfort * float(sum(1.0 - s.kappa(p) for s in states[1:])),
                "jerk": cfg.w_jerk * float(np.abs(np.diff(cand, axis=0)).sum()) if cfg.horizon >= 2 else 0.0,
            }
            best = ComfortRoute(tuple(states), tuple(cand), eta, eta_rep,
                                float(cost), True, explain_route(terms, eta_rep))
    return best


# ---- 跟踪巡航（定义 1042-1044）----

def cbf_filter(action: np.ndarray, temps: np.ndarray, t_max: float, gamma: float) -> np.ndarray:
    "CBF 护栏（定义 1043）：h = T_max - max_m T_m ≥ 0 的一阶不变性收缩；真实实现为 QP"
    h = t_max - float(np.max(temps))
    if h <= 0.0:
        return np.zeros_like(action)
    return action * min(1.0, gamma * h)


def track_route_mpc(
    x: ComfortState, route: ComfortRoute, t: int, cfg: ANCCConfig, ddr_action: np.ndarray
) -> np.ndarray:
    "跟踪 MPC（定义 1042）：参考路线 + 拉向 2.6 原生动作的正则项（保住蒸馏优势）"
    idx = min(t + 1, len(route.states) - 1)
    err = route.states[idx].temps - x.temps
    a = 0.7 * np.tanh(err) + 0.3 * ddr_action   # 一步解析近似（真实为 N_p 步 QP）
    return np.clip(a, -1.0, 1.0)


def disturbance_observer(
    residuals: Sequence[float], window: int, delta_d: float, persist_steps: int
) -> Tuple[float, bool]:
    "扰动观测器（定义 1044）：滑动统计 + 持续性判定（横风 vs 阵风）"
    if len(residuals) < window:
        return 0.0, False
    recent = np.asarray(residuals[-window:])
    d_hat = float(np.mean(np.abs(recent)))
    persistent = bool(
        d_hat > delta_d
        and bool(np.all(np.abs(recent[-persist_steps:]) > delta_d))
    )
    return d_hat, persistent


def reroute_needed(
    x: ComfortState, route: Optional[ComfortRoute], t: int,
    persistent: bool, d_hat: float, cfg: ANCCConfig,
) -> bool:
    "重路由触发（定义 1034、1046）：偏航 / 持续扰动 / 地图残差超阈"
    if route is None:
        return True
    idx = min(t, len(route.states) - 1)
    off = float(np.mean(np.abs(x.temps - route.states[idx].temps)))
    return bool(off > cfg.off_track_thresh or persistent or d_hat > cfg.dist_delta)


# ---- 体验结算（定义 1036-1041、1050）----

def ride_metrics(
    comfort_hist: Sequence[float],
    temps_hist: Sequence[np.ndarray],
    eta_log: Sequence[Tuple[int, int]],
    interruptions: int,
    p: ComfortProfile,
    cfg: ANCCConfig,
) -> RideMetrics:
    "乘车质量五指标（定义 1036-1041）与综合分（定义 1041）"
    t_hist = np.asarray(temps_hist)
    jerk = float(np.abs(np.diff(t_hist, 2, axis=0)).mean()) if len(t_hist) >= 3 else 0.0
    over = float(np.max(np.maximum(t_hist - np.asarray(p.target_temp), 0.0))) if len(t_hist) else 0.0
    honest = (float(np.mean([abs(a - b) <= cfg.eta_honest_eps for a, b in eta_log]))
              if eta_log else 1.0)
    comfort_avg = float(np.mean(comfort_hist)) if comfort_hist else 0.0
    ux = (0.4 * comfort_avg + 0.2 * (1.0 - min(1.0, over))
          + 0.2 * (1.0 - min(1.0, jerk)) + 0.2 * honest
          - 0.1 * min(1.0, interruptions / 10.0))
    return RideMetrics(jerk, over, honest, interruptions, comfort_avg, float(ux))


def update_profile(p: ComfortProfile, feedback_shift: Sequence[float], lr: float = 0.1) -> ComfortProfile:
    "画像 bandit 更新（定义 1050）：语音反馈（如『太冷了』→ +0.5℃/区）以 1/√n 衰减"
    new_targets = tuple(t + lr * s for t, s in zip(p.target_temp, feedback_shift))
    return replace(p, target_temp=new_targets)


# ---- 核心组件：ANCC 控制器（算法步骤 1-8）----

@dataclass
class ANCCController:
    "ANCC 主控制器：组合 2.6 DDR（底盘）、2.7 VITI（目的地）、2.8 EVL-FR（交规/救援）"
    cfg: ANCCConfig
    ddr: object                               # DDROnlineController（2.6，定义 950）
    evlfr: object                             # EVLFRController（2.8，定义 1001-1024）
    profile: ComfortProfile
    m: int = 8                                # 分区数
    map_bias: np.ndarray = field(default_factory=lambda: np.zeros(8))
    state: Optional[ComfortState] = None
    route: Optional[ComfortRoute] = None
    goal: Optional[GoalSet] = None
    t: int = 0
    replans_this_hour: int = 0                # 整点由外部归零（预算定义 1049）
    residuals: List[float] = field(default_factory=list)
    comfort_hist: List[float] = field(default_factory=list)
    temps_hist: List[np.ndarray] = field(default_factory=list)
    eta_log: List[Tuple[int, int]] = field(default_factory=list)
    interruptions: int = 0
    last_action: Optional[np.ndarray] = None

    def run_step(
        self,
        readings: np.ndarray,
        visual_ok: bool,
        dt: float,
        new_intent: Optional[Dict[str, float]] = None,
        voice_feedback: Optional[Sequence[float]] = None,
    ) -> ANCCStepResult:
        # ── 1. 定位（定义 1028-1029）──
        prior = self.state.flat() if self.state is not None else np.asarray(readings, dtype=float)
        prior_cov = 0.5 * np.ones_like(prior)
        x_hat = localize_comfort_state(prior, prior_cov, readings,
                                       0.2 * np.ones_like(prior), visual_ok,
                                       self.cfg.sigma_max)
        if not x_hat.localized:
            return self._safe_hold("localization_degraded")   # 定义 1029 → 2.8 SafeHold

        # ── 2. 目的地（定义 1030、1045）：新意图覆盖现行目标 ──
        if new_intent is not None:
            self.goal = build_goal_set(new_intent)
        if self.goal is None:
            self.goal = build_goal_set({})

        # ── 3. 建图更新（定义 1027）：预测残差在线修正 ──
        residual = 0.0
        if self.state is not None and self.last_action is not None:
            pred = comfort_dynamics(self.state, self.last_action, dt, self.map_bias)
            residual = float(np.mean(np.abs(x_hat.temps - pred.temps)))
        self.residuals.append(residual)
        self.map_bias = self.map_bias + 0.05 * residual

        # ── 4. 规划 / 重路由（定义 1032-1035、1046、1049）──
        d_hat, persistent = disturbance_observer(
            self.residuals, 6, self.cfg.dist_delta, self.cfg.dist_persist_steps)
        obstacles = ObstacleSet(t_max=self.cfg.t_max)   # 公平/隐私禁区由 2.8 伦理状态填充
        need = reroute_needed(x_hat, self.route, self.t, persistent, d_hat, self.cfg)
        replanned = False
        if need and self.replans_this_hour < self.cfg.replan_budget_per_hour:
            self.route = plan_comfort_route(x_hat, self.goal, self.profile, self.cfg,
                                            self.map_bias, dt, obstacles,
                                            warm_start=self.route, seed=self.t)
            self.replans_this_hour += 1
            replanned = True
            if self.route is not None:
                self.eta_log.append((self.route.eta_steps, self.route.eta_reported))
        if self.route is None:
            return self._safe_hold("no_feasible_route_or_budget_exhausted")

        # ── 5. 跟踪巡航（定义 1042-1043）──
        ddr_action = self._ddr_action()
        a_ref = track_route_mpc(x_hat, self.route, self.t, self.cfg, ddr_action)
        a_safe = cbf_filter(a_ref, x_hat.temps, self.cfg.t_max, self.cfg.cbf_gamma)

        # ── 6. 交规与救援（复用 2.8：伦理审查 + 失败恢复作为应急车道）──
        source = "cruise"
        if self.evlfr is not None:
            evl = self.evlfr.run_step(
                region_id=0,
                state=x_hat.flat(),
                temperature=float(np.max(x_hat.temps)),
                exec_time_us=0,
                audio=np.zeros(1),
                visual_frames=np.zeros(1),
                roi_features=np.zeros(1),
                mpc_action=int(np.clip(np.argmax(np.abs(a_safe)), 0, 999)),
            )
            if evl.action_source == "recover":
                source = "evlfr_recover"          # 2.8 安全重构接管（定义 1020）
                a_safe = np.zeros_like(a_safe)
            elif not evl.c_eth:
                source = "ethics_throttled"       # 伦理禁行 → 最小干预（定义 1013、1016）
                a_safe = 0.1 * a_safe

        # ── 7/8. 体验结算（定义 1036-1041）与画像更新（定义 1050）──
        self.comfort_hist.append(x_hat.kappa(self.profile))
        self.temps_hist.append(x_hat.temps.copy())
        ride = ride_metrics(self.comfort_hist, self.temps_hist, self.eta_log,
                            self.interruptions, self.profile, self.cfg)
        if voice_feedback is not None:
            self.profile = update_profile(self.profile, voice_feedback)
        self.last_action = a_safe
        self.state = x_hat
        self.t += 1
        return ANCCStepResult(a_safe, source, self.route.feasible,
                              self.route.eta_reported, d_hat, persistent,
                              replanned, ride, note="")

    def _ddr_action(self) -> np.ndarray:
        "2.6 DDR 学生策略动作（示意）：部署时调用 DDROnlineController.select_action（定义 950）"
        return np.zeros(self.m)

    def _safe_hold(self, reason: str) -> ANCCStepResult:
        "降级路径（定义 1029、1023、1049）：全局 SafeHold 并上报"
        ride = RideMetrics(0.0, 0.0, 1.0, self.interruptions, 0.0, 0.0)
        return ANCCStepResult(np.zeros(self.m), "safe_hold", False, -1,
                              0.0, False, False, ride, note=reason)
```

## 3. 主循环伪代码（算法步骤 1-8）

```text
初始化: 画像 p₀, 地图偏置 θ̂=0, 路线 τ=None, 预算计数 K_h=K_replan
每个整点: K_h ← K_replan（预算 1049）
每个控制步:
  1  x̂, Σ ← 定位(多传感器, visual_ok)            # 定义 1028
     if tr(Σ) > σ²_max: SafeHold; 上报; continue  # 定义 1029
  2  if 新意图 g: (G, t_goal, mode) ← VITI 槽位解析  # 定义 1030/1045
  3  θ̂ ← θ̂ + η·residual(Φ̂, 观测)                # 建图更新, 定义 1027
  4  d̂, persis ← 扰动观测(残差滑窗)               # 定义 1044
     if 偏航 ∨ persis ∨ 残差超阈:
        if K_h > 0: τ ← 规划(x̂, G, O; 暖启动 τ)   # 定义 1032/1048
                    K_h -= 1; 报告 ETA_rep + 解释  # 定义 1033/1040
     if τ = None: SafeHold; continue              # 定义 1049
  5  a ← CBF(跟踪MPC(x̂, τ), T_max, γ)             # 定义 1042/1043
  6  a, source ← EVL-FR 审查(a)                   # 2.8 伦理/恢复: 应急车道
  7  执行 a; if 失败超 K_recover 轮: SafeHold      # 2.8 定义 1023
  8  UX ← 结算(κ̄, over, jerk, η_honest, n_int)    # 定义 1036-1041
     if 语音反馈: p ← bandit 更新(p)               # 定义 1050
```

## 4. 实验设计

- **环境**：多区楼宇仿真（M=8；跟踪步长 30 s、路线粒度 5 min；24 h × 30 天）；扰动注入：t=2 h 开窗、t=4 h 聚会（+5 人）、t=6 h 传感器漂移、t=8 h 摄像头遮挡（触发 2.8 定义 1008 视觉失效）。
- **基线**：B0 规则 PID；B1 = 2.6 DDR（反应式蒸馏策略）；B2 = 2.8 EVL-FR（伦理 + 恢复，无路线）；ANCC（本轮）。
- **指标**：UX 综合分（定义 1041）、TTC 与 ETA 兑现率（定义 1038）、超调（1037）、平顺 jerk（1036）、打扰率（1039）、能耗 kWh、热违规次数（必须为 0，引理 1）、重路由次数、WCET。
- **消融**：A1 去规划（退化为 B2）；A2 ETA 无诚实余量（$c_\sigma=0$）；A3 去扰动观测器（扰动也硬扛）；A4 去画像更新（固定 $p_0$）；A5 去 CBF（仅 DDR 投影）。
- **预期（可证伪）**：(i) ANCC 相对 B2：ETA 兑现率 +≥15 pt、超调 −≥30%、UX +≥10%，打扰率不增；(ii) 全程热违规 = 0（验证引理 1）；(iii) A2 显著降低兑现率（验证定义 1033 设计）、A3 显著增大超调（验证定义 1044）、A4 的 UX 增益随天数衰减（验证定义 1050）。若 (i)(ii) 不成立，则本轮方案证伪，回退 B2 并仅保留 UX 计分板。

## 5. 正确性论证落点（对应想法区 50 节）

- **安全性链**：可行性剪枝（定义 1048）→ CBF 滤波（1043）→ DDR 投影（950），三重前向不变性，规划层不引入新违规路径。
- **ETA 诚实链**：$TTC_{act} \le TTC_{rep}$ 在地图误差有界与跟踪扰动界下成立（引理 2），兑现率由定义 1038 滑窗度量并受 1050 的画像更新间接影响。
- **终止链**：重路由预算（1049）+ 进度势函数非增 + 2.8 恢复上界（1023）⇒ 到达 $G$ 或 SafeHold，无死循环（引理 3）。
<!-- ARTIFACT:END -->
