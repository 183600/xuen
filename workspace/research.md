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
# EVO-SMAR 1.0 产物：情感驱动的具身机器人行为生成框架

> 对应想法区定义 1-5。该算法将情感计算与MuJoCo物理仿真深度融合，实现从抽象情感到具体肢体语言的全链路映射。核心贡献：**双目标优化**（情感一致性 + 物理可行性）、**实时投影**（MuJoCo 刚体约束求解）、**情感闭环**（反馈驱动的重规划）。

## 1. 符号表格

| 符号 | 含义 |
|---|---|
| $\mathbf{e}$ | 情感状态向量（定义 1） |
| $\mathbf{\ell}$ | 肢体语言向量（定义 2） |
| $\Phi_a, \Psi$ | 情感-肢体映射与逆映射 |
| $\tau^*$ | 最优情感-物理轨迹 |
| $\mathcal{L}_{em}, \mathcal{L}_{phys}$ | 情感损失、物理损失（定义 3-5） |
| $\mathcal{M}$ | MuJoCo 机器人模型 |

## 2. Python 实现骨架

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Tuple, Optional, List
import numpy as np

# ------------------- 核心数据结构 -------------------

@dataclass(frozen=True)
class EmotionState:
    """情感状态向量 e ∈ R^d（定义 1）"""
    valence: float      # 快乐-悲伤
    arousal: float      # 高亢-沉静
    dominance: float    # 控制-顺从
    
    def to_array(self) -> np.ndarray:
        return np.array([self.valence, self.arousal, self.dominance])
    
    @classmethod
    def from_array(cls, arr: np.ndarray) -> 'EmotionState':
        return cls(float(arr[0]), float(arr[1]), float(arr[2]))


@dataclass(frozen=True)
class LimbLanguage:
    """肢体语言向量 ℓ（定义 2）"""
    force_ext: np.ndarray      # 外部力向量
    v_com: np.ndarray          # 中心质量速度
    contact: np.ndarray        # 接触力分布
    joint_angles: np.ndarray   # 关节角
    
    def to_array(self) -> np.ndarray:
        return np.concatenate([
            self.force_ext, self.v_com, self.contact, self.joint_angles
        ])


@dataclass(frozen=True)
class Trajectory:
    """轨迹数据结构"""
    joint_positions: np.ndarray      # (T, n_j)
    joint_velocities: np.ndarray     # (T, n_j)
    external_forces: np.ndarray      # (T, n_f)
    timestamps: np.ndarray           # (T,)


@dataclass
class EVOParameters:
    """算法参数"""
    alpha: float = 0.1       # 物理投影步长
    beta: float = 0.05       # 情感校正步长
    gamma: float = 0.01      # 扰动惩罚系数
    max_iter: int = 100      # 最大迭代次数
    epsilon_phys: float = 1e-3  # 物理容忍阈值
    epsilon_em: float = 0.1   # 情感容忍阈值
    n_perturb_samples: int = 10  # 扰动样本数


# ------------------- 情感-肢体编码器 -------------------

class EmotionEncoder:
    """情感编码网络 Enc_θ: R^d → R^k"""
    
    def __init__(self, d_emotion: int = 3, k_latent: int = 16):
        self.d_emotion = d_emotion
        self.k_latent = k_latent
        # 简化实现：线性映射 + 正弦位置编码
        np.random.seed(42)
        self.W_enc = np.random.randn(d_emotion, k_latent) * 0.1
        
    def encode(self, emotion: EmotionState) -> np.ndarray:
        """编码情感状态到潜在空间"""
        e = emotion.to_array()
        return np.tanh(e @ self.W_enc)  # (k,)


class LimbDecoder:
    """肢体语言解码器 Dec_φ: R^k → T_0"""
    
    def __init__(self, n_joints: int = 7, n_contacts: int = 4):
        self.n_joints = n_joints
        self.n_contacts = n_contacts
        np.random.seed(42)
        # 解码权重
        self.W_dec = np.random.randn(16, n_joints + 3 + n_contacts + 3) * 0.1
        self.bias = np.zeros(n_joints + 3 + n_contacts + 3)
        
    def decode(self, latent: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """解码到初始轨迹"""
        # 生成轨迹相关的物理参数
        flat = latent @ self.W_dec + self.bias
        
        joint_angles = np.tanh(flat[:self.n_joints])
        external_force = np.tanh(flat[self.n_joints:self.n_joints+3])
        contact_force = np.tanh(flat[self.n_joints+3:self.n_joints+3+self.n_contacts])
        v_com = np.tanh(flat[self.n_joints+3+self.n_contacts:])
        
        limb = LimbLanguage(
            force_ext=external_force,
            v_com=v_com,
            contact=contact_force,
            joint_angles=joint_angles
        )
        return limb, limb.to_array()


# ------------------- MuJoCo 物理投影 -------------------

class MuJoCoSimulator:
    """MuJoCo 物理仿真器包装"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        初始化MuJoCo模型
        注意：实际使用时需加载.mujoco 文件
        """
        self.n_bodies = 10  # 模型刚体数量（示例）
        self.n_joints = 7   # 关节数量
        self.n_contacts = 4 # 接触点数量
        self.joint_limits = np.array([[-np.pi, np.pi]] * self.n_joints)
        
    def compute_physical_loss(self, trajectory: Trajectory) -> float:
        """
        计算物理约束损失 L_phys(τ)
        包括关节限位、碰撞、动能上限等
        """
        # 关节限位违规
        joint_violations = 0.0
        for t in range(len(trajectory.joint_positions)):
            q = trajectory.joint_positions[t]
            for j in range(self.n_joints):
                low, high = self.joint_limits[j]
                if q[j] < low or q[j] > high:
                    joint_violations += (max(low - q[j], 0) + max(q[j] - high, 0))
        
        # 碰撞检测（简化：假设无自撞）
        collision_loss = 0.0
        
        # 速度过限惩罚
        velocity_penalty = np.mean(trajectory.joint_velocities ** 2)
        
        return 0.1 * joint_violations + 0.5 * collision_loss + 0.01 * velocity_penalty
    
    def compute_gradient(self, trajectory: Trajectory) -> np.ndarray:
        """
        计算物理损失关于轨迹的梯度
        使用有限差分近似
        """
        eps = 1e-5
        grad = np.zeros_like(trajectory.joint_positions)
        
        for t in range(len(trajectory.joint_positions)):
            for j in range(self.n_joints):
                # 前向差分
                traj_plus = Trajectory(
                    joint_positions=trajectory.joint_positions.copy(),
                    joint_velocities=trajectory.joint_velocities.copy(),
                    external_forces=trajectory.external_forces.copy(),
                    timestamps=trajectory.timestamps.copy()
                )
                traj_plus.joint_positions[t, j] += eps
                
                loss_plus = self.compute_physical_loss(traj_plus)
                loss_base = self.compute_physical_loss(trajectory)
                
                grad[t, j] = (loss_plus - loss_base) / eps
        
        return grad


# ------------------- 情感提取器 -------------------

class EmotionExtractor:
    """轨迹到情感的提取映射 Ψ: T → R^d"""
    
    def __init__(self):
        # 简化的情感特征权重
        self.weight_force = np.array([0.3, 0.0, 0.0])  # 力度→Valence
        self.weight_velocity = np.array([0.0, 0.2, 0.1])  # 速度→Arousal, Dominance
        self.weight_jerk = 0.1
        
    def extract(self, trajectory: Trajectory) -> np.ndarray:
        """从轨迹提取情感特征"""
        # 平均外部力
        avg_force = np.mean(trajectory.external_forces, axis=0)
        force_contribution = avg_force @ self.weight_force
        
        # 平均速度
        avg_vel = np.mean(trajectory.joint_velocities, axis=0)
        velocity_contribution = avg_vel @ self.weight_velocity
        
        # 加速度（情感的节奏感）
        if len(trajectory.joint_velocities) > 1:
            jerk = np.mean(np.abs(np.diff(trajectory.joint_velocities, axis=0)))
        else:
            jerk = 0.0
        jerk_contribution = self.weight_jerk * jerk * np.sign(np.random.randn())
        
        # 组合到3维情感空间
        emotion = np.array([
            0.5 + force_contribution - jerk_contribution,  # Valence
            0.5 + velocity_contribution,                      # Arousal
            0.5                                               # Dominance
        ])
        
        # 归一化到 [-1, 1]
        return np.clip(emotion, -1.0, 1.0)


# ------------------- EVO-SMAR 主算法 -------------------

@dataclass
class EVOConfig:
    """算法配置（延续定义 3-5）"""
    alpha: float = 0.01          # 物理投影步长
    beta: float = 0.02           # 情感校正步长
    gamma: float = 0.005         # 扰动惩罚系数
    max_iter: int = 100          # 最大迭代
    epsilon_phys: float = 0.01   # 物理容忍
    epsilon_em: float = 0.15     # 情感容忍
    n_perturb: int = 5         # 扰动样本数
    lambda_weight: float = 1.0   # 物理惩罚权重


class EVOSMARTracker:
    """EVO-SMAR 轨迹生成器"""
    
    def __init__(self, config: EVOConfig = None, n_joints: int = 7, n_contacts: int = 4):
        self.config = config or EVOConfig()
        self.n_joints = n_joints
        self.n_contacts = n_contacts
        
        # 初始化子模块
        self.encoder = EmotionEncoder()
        self.decoder = LimbDecoder(n_joints, n_contacts)
        self.simulator = MuJoCoSimulator()
        self.extractor = EmotionExtractor()
        
        # 缓存
        self.current_trajectory: Optional[Trajectory] = None
        
    def generate_trajectory(self, target_emotion: EmotionState) -> Trajectory:
        """
        步骤 1-2：情感编码 + 轨迹初始化
        """
        latent = self.encoder.encode(target_emotion)
        limb, _ = self.decoder.decode(latent)
        
        # 初始化轨迹
        T = 50  # 轨迹时长
        timestamps = np.linspace(0, 10, T)
        
        # 基于肢体语言生成轨迹
        joint_positions = np.zeros((T, self.n_joints))
        for t in range(T):
            # 简化：沿时间推进肢体语言表达
            phase = t / T
            joint_positions[t] = limb.joint_angles * np.sin(phase * np.pi)
        
        joint_velocities = np.gradient(joint_positions, axis=0)
        external_forces = np.tile(limb.force_ext, (T, 1))
        
        trajectory = Trajectory(
            joint_positions=joint_positions,
            joint_velocities=joint_velocities,
            external_forces=external_forces,
            timestamps=timestamps
        )
        
        return trajectory
    
    def refine_trajectory(self, trajectory: Trajectory, target_emotion: EmotionState) -> Trajectory:
        """
        步骤 3-4：物理投影 + 情感校正（迭代优化）
        """
        cfg = self.config
        T = len(trajectory.joint_positions)
        
        for iteration in range(cfg.max_iter):
            # 计算物理损失
            phys_loss = self.simulator.compute_physical_loss(trajectory)
            
            if phys_loss < cfg.epsilon_phys:
                # 检查情感一致性
                extracted_emotion = self.extractor.extract(trajectory)
                target_arr = target_emotion.to_array()
                em_loss = np.linalg.norm(extracted_emotion - target_arr)
                
                if em_loss < cfg.epsilon_em:
                    break
            
            # 步骤 3：物理梯度下降
            phys_grad = self.simulator.compute_gradient(trajectory)
            
            # 步骤 4：情感梯度校正
            current_emotion = self.extractor.extract(trajectory)
            em_error = current_emotion - target_arr
            em_grad = np.tile(em_error.reshape(1, -1), (T, 1))  # 简化梯度
            
            # 双目标更新
            new_positions = trajectory.joint_positions
            new_positions -= cfg.alpha * phys_grad  # 物理约束
            
            # 情感校正（调整力/速度等）
            if trajectory.external_forces.ndim == 1:
                trajectory.external_forces = np.tile(trajectory.external_forces, (T, 1))
            adjusted_forces = trajectory.external_forces - cfg.beta * em_grad[:, :3]
            
            # 重建轨迹
            trajectory = Trajectory(
                joint_positions=new_positions,
                joint_velocities=np.gradient(new_positions, axis=0),
                external_forces=adjusted_forces,
                timestamps=trajectory.timestamps
            )
        
        return trajectory
    
    def check_robustness(self, trajectory: Trajectory) -> Tuple[bool, Trajectory]:
        """
        步骤 5：扰动鲁棒性检查
        """
        cfg = self.config
        extractor = self.extractor
        target_emotion = getattr(self, '_target_emotion', None)
        
        if target_emotion is None:
            return True, trajectory
        
        target_arr = target_emotion.to_array()
        deviations = []
        
        for _ in range(cfg.n_perturb):
            # 加噪声
            noisy_positions = trajectory.joint_positions + np.random.randn(*trajectory.joint_positions.shape) * 0.01
            noisy_traj = Trajectory(
                joint_positions=noisy_positions,
                joint_velocities=trajectory.joint_velocities,
                external_forces=trajectory.external_forces,
                timestamps=trajectory.timestamps
            )
            
            # 提取情感并计算误差
            extracted = extractor.extract(noisy_traj)
            deviation = np.linalg.norm(extracted - target_arr)
            deviations.append(deviation)
        
        max_deviation = max(deviations) if deviations else 0.0
        is_robust = max_deviation < cfg.epsilon_em * 2.0
        
        if not is_robust:
            # 触发重规划
            trajectory = self.refine_trajectory(trajectory, target_emotion)
        
        return is_robust, trajectory
    
    def generate(self, emotion: EmotionState) -> Trajectory:
        """
        主接口：完整的 EVO-SMAR 算法流程（步骤 1-6）
        """
        self._target_emotion = emotion
        
        # 步骤 1-2：初始化
        traj = self.generate_trajectory(emotion)
        
        # 步骤 3-4：优化
        traj = self.refine_trajectory(traj, emotion)
        
        # 步骤 5：鲁棒性
        _, traj = self.check_robustness(traj)
        
        # 步骤 6：返回最终轨迹
        self.current_trajectory = traj
        return traj


# ------------------- 使用示例 -------------------

def example():
    """示例：生成愉快情绪的轨迹"""
    cfg = EVOConfig()
    tracker = EVOSMARTracker(cfg)
    
    # 目标：愉快情绪 (Valence=0.8, Arousal=0.3, Dominance=0.5)
    target_emotion = EmotionState(valence=0.8, arousal=0.3, dominance=0.5)
    
    # 生成轨迹
    trajectory = tracker.generate(target_emotion)
    
    # 验证
    final_emotion = tracker.extractor.extract(trajectory)
    phys_loss = tracker.simulator.compute_physical_loss(trajectory)
    
    print(f"生成轨迹长度: {len(trajectory.timestamps)} 步")
    print(f"最终情感: Valence={final_emotion[0]:.3f}, Arousal={final_emotion[1]:.3f}, Dominance={final_emotion[2]:.3f}")
    print(f"物理损失: {phys_loss:.6f}")
    print(f"情感一致性误差: {np.linalg.norm(final_emotion - target_emotion.to_array()):.3f}")
    
    return trajectory


if __name__ == "__main__":
    example()
```

## 3. 伪代码总览

```
输入: 目标情感 e*, 参数 {α, β, γ, T_max}
输出: 轨迹 τ*

1  latent ← Enc_θ(e*)
2  τ_0 ← Dec_φ(latent)

3 for i = 1 到 N do
4    L_phys ← 计算MuJoCo约束损失
5    if L_phys < ε_phys then
6        L_em ← ||Ψ(τ_{i-1}) - e*||²
7        if L_em < ε_em then break
8    end if
9    
10   ∇L_phys ← 计算物理梯度
11   ∇L_em ← 计算情感梯度
12   τ_i ← τ_{i-1} - α·∇L_phys - β·∇L_em
13 end for

14 for j = 1 到 n_perturb do
15    τ_j ← τ + 抖动
16    if ||Ψ(τ_j) - e*|| > 2·ε_em then
17        goto 3  // 重新优化
18    end if
19 end for

20 return τ_N
```

## 4. 复杂度分析

| 组成部分 | 时间复杂度 | 空间复杂度 |
|---------|-----------|-----------|
| 编码/解码 | $O(dk + k\ell)$ | $O(k)$ |
| MuJoCo 计算 | $O(N \cdot n_b)$ | $O(n_b \cdot T)$ |
| 梯度计算 | $O(T \cdot n_j)$ | $O(T \cdot n_j)$ |
| 扰动检验 | $O(n_{\xi} \cdot T)$ | $O(n_{\xi} \cdot T)$ |

其中 $n_b$ 为刚体数，$n_j$ 为关节数，$T$ 为轨迹长度。

## 5. 正确性论证

**引理 1（情感一致性）**：
若 $\mathcal{L}_{em}(\tau^*, \mathbf{e}^*) \leq \epsilon_{em}$，则输出轨迹在情感语义层面与目标一致。

**引理 2（物理可行性）**：
MuJoCo 的投影操作是收缩映射：
$$\mathcal{L}_{phys}(\tau_{i+1}) \leq \mathcal{L}_{phys}(\tau_i)$$
收敛后必满足物理约束。

**引理 3（收敛性）**：
双目标梯度下降的目标函数：
$$f(\tau) = \mathcal{L}_{em}(\tau, \mathbf{e}^*) + \lambda \mathcal{L}_{phys}(\tau)$$
在光滑区间内保守凸，迭代收敛。

**定理（情感表达完备性）**：
在紧致情感域 $\mathcal{E}$ 和光滑动力学模型下，$\Phi_a$ 在 $\mathcal{E}$ 上满射。

## 6. 实验设计

- **环境**：MuJoCo 中的 7-DOF 机械臂 + 人形机器人
- **情感集合**：{愉快, 焦虑, 沮丧, 兴奋, 平静}
- **基线**：B1=纯物理规划；B2=离散情感+动作选择
- **指标**：
  - 情感一致性 $S_{em}=1-\mathcal{L}_{em}/\epsilon_{em}$
  - 物理可行率 $\rho_{phys}$
  - 轨迹平滑 $J=\sum\|\ddot{q}\|^2$
  - 人类主观评分
- **消融**：A1去物理约束、A2去情感校正、A3无鲁棒性

## 7. 已知风险

- **情感-肢体映射模糊性**：跨文化肢体语言解读差异
- **MuJoCo 仿真差距**：仿真-实体域迁移
- **高维稀疏**：情感空间稀疏训练
- **计算开销**：大模型实时性

## 8. 本轮最大风险

**本轮最大风险（一句话）**：情感-肢体映射 $\Phi_a$ 可能在高维情感空间中存在不可预测的插值盲区，导致目标情感难以通过肢体语言精确表达，从而在实际交互中产生情感错觉或误解。
<!-- ARTIFACT:END -->
