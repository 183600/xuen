<!-- IDEA:START -->
# 灵感循环 · 第 28 轮（迭代改进版；灵感词：对比实验 / 事件相机 / 技术路线图）

> 检索日期：2026-12-27。承接 GFA-FedDHAS（定义 666-683，实验 E276-E295），本轮提出 **GFA-FedDHAS 2.0：事件驱动动态鲁棒联邦动作空间**。核心主张：

## 1. 对比实验 → ABBA 效应量评估

- **直觉**：现有实验E276-E295侧重“验证”，但未量化每个子模块的实际贡献。传统p值易受样本量依赖，而算法改进的价值应以 **效应量 (Cohen's d)** 衡量。
- **动机**：要证明GFA比切空间方案的实际提升是多少？引入 **ABBA 对照框架**：
  - **A组**（增量组）：仅保留该子模块
  - **B组**（基线）：ACL-FedDHAS
  - **AA组**（协同组）：子模块间协同
  - **判据**：$\text{Cohen's } d = \frac{\mu_A - \mu_B}{\sigma_{pooled}} \geq 0.8$ 视为大效应

- **形式化**（定义 689-692）：
  - 689. **ABBA 实验设计**：对每个假设模块 $\mathcal{M}_i$，构造 $\{A_i, B, AA_i\}$ 三组实验
  - 690. **效应量度量**：$d_i = \frac{\mu_{A_i} - \mu_B}{\sqrt{\frac{\sigma_{A_i}^2 + \sigma_B^2}{2}}}$
  - 691. **消归因判据**：若 $\sum_{i \in I} d_i < \sum_{i} d_{AA_i}$，则存在协同效应 $S > 0$
  - 692. **风险转移**：若 $d_i < 0.2$（无效），则该模块应在 **T1** 前优化或放弃

## 2. 事件相机 → 姿态剧变指数

- **直觉**：事件相机在 $\mu$s 级响应，能捕获姿态突变时的事件流。传统姿态传感器的带宽受限，难以检测 $\dot{\omega}$ 大的突变。
- **动机**：磁场突变、碰撞冲击、快速翻滚等场景下，$\rho_t$ 可能“卡在警戒线外却不触发”，导致误判。用事件相机检测 **姿态剧变指数** $\Delta_{att}$，在检测到瞬时剧变时，主动触发 **姿态重锚**，而非仅靠 $\gamma_{min}$ 退潮。
- **形式化**（定义 693-697）：
  - 693. **事件流模型**：事件相机输出 $E = \{(x, y, t, p)\}$，其中 $p \in \{-1, +1\}$ 为极性
  - 694. **姿态跳变率**：$\Delta_{att}(t) = \frac{\|R(t) - R(t-\Delta t)\|_F}{\Delta t}$
  - 695. **剧变门**：$G_{jump}(t) = \mathbb{1}\left[\Delta_{att}(t) > \tau_{jump}\right]$
  - 696. **姿态重锚**：若 $G_{jump}(t) = 1$，则 $\mathcal{M} \gets \mathcal{M} \setminus \{\text{本次查询}\}$，并强制重做 $\mathcal{T}_t^{GFA}$
  - 697. **事件相机协同**：$\mathcal{T}_t^{GFA}$ 的协方差融合中，加入事件流的 **动力学一致性门**，权重由 $G_{jump}$ 动态调节

## 3. 技术路线图 → 阶段性风险转移

- **直觉**：把“风险声明”从事后诊断，转化为 **T0-T2 的里程碑式风险消解**。
- **动机**：第 27 轮的风险是“若磁场异常...”。但我们可以设计 **T0 实现磁场异常的快速检测与自愈**，将该风险在 T0 阶段转移。
- **形式化**（定义 698-705）：
  - 698. **技术路线图**：
    - T0 (0-3m)：事件相机+姿态剧变检测，验证 $\Delta_{att}$ 有效性
    - T1 (3-6m)：记忆库压缩 + 动态K检索，验证内存 ≤ 10MB，时延 ≤ 3ms
    - T2 (6-12m)：联邦特征协同+场景突变缓冲，验证跨域成功率 ≥ 85%
  - 699. **风险转移原则**：每阶段最大风险必须在下一阶段被消解；若未消解，则延迟该阶段
  - 700. **A-B 测试**：T0 与 T-1 进行对照实验，用效应量验证改进
  - 701. **故障播种**：在仿真中注入磁场突变、事件丢失、域特征漂移
  - 702. **自愈回路**：$\mathcal{F}_{ref}$ 由重力-地磁固定 → **多参考系自愈**：$\mathcal{F}_{ref}^{(k+1)} = \mathcal{F}_{ref}^{(k)} \oplus \text{Events}^{(k)}$
  - 703. **记忆库可压缩性**：$\mathcal{M}$ 采用 **随机投影 + 码本压缩**，保持 $\epsilon$-保真
  - 704. **场景突变缓冲**：定义 $\tau_{buffer} = 2\text{s}$，在场景突变 $\mathcal{S}_{prev} \neq \mathcal{S}_{curr}$ 时，暂缓记忆检索 $\kappa$ 切换
  - 705. **退出安全边界**：若 $|{\Gamma}| < \Gamma_{min}$（$\Gamma$ 为当前置信度集合），系统进入 **优雅退出模式**，仅保留最保守 $\kappa$

## 4. 核心形式化框架（693-705，延续 666-692）

### 693. 事件流模型
```
事件相机观测：E_t = {(x,y,t,p)} \\
姿态跳变率：Δ_att(t) = ||R(t) - R(t-Δt)||_F / Δt \\
剧变门：G_jump(t) = 1[Δ_att(t) > τ_jump]
```

### 694. 姿态重锚机制
```
若 G_jump(t) = 1：
    1. 暂停记忆检索 κ^{retrieved}
    2. 重新计算 T_t^{GFA}，ρ_t ← ρ_max
    3. 等待稳定 0.5s 后继续
```

### 695. 动态协方差融合
```
Σ_t^{GFA} = (1 - G_jump) · Σ_t^{standard} + G_jump · Σ_t^{conservative}
```

## 5. ABBA 实验设计（E296-E315）

| 实验 | 组别 | 目标 | 效应量阈值 | 判据 |
|---|---|---|---|---|
| E296 GFA 效应量 | A/B/AA | 验证 GFA 实际提升 | d ≥ 0.8 | 静态+倾斜场景下姿态 RMSE 改善 |
| E297 记忆检索消归因 | A/B/AA | 验证记忆检索贡献 | d ≥ 0.5 | 未知域成功率提升 |
| E298 意图门消归因 | A/B/AA | 验证意图门贡献 | d ≥ 0.3 | 任务完成率提升 |
| E299 事件相机验证 | 事件/无事件 | 验证姿态剧变检测 | d ≥ 0.7 | 突变场景下的恢复时间 |
| E300-ABBA 综合 | 全部ABBA | 证明协同优于总和 | S > 0 | 各模块协同效应 |

## 6. 技术路线图详解

| 阶段 | 时间 | 任务 | 成功判据 | 风险 |
|---|---|---|---|---|
| T0 | 0-3m | 事件相机集成，姿态剧变检测 | E299 d ≥ 0.7 | 事件噪声误检 |
| T1 | 3-6m | 记忆库压缩，动态K检索 | E297 d ≥ 0.5，内存 ≤ 10MB | 压缩失真 |
| T2 | 6-12m | 联邦特征协同，场景缓冲 | E296,E300 全过，跨域成功率 ≥ 85% | 特征漂移 |

## 7. 本轮最大风险

**本轮最大风险（一句话）**：若事件相机在高速撞击场景下产生误判的剧变检测，导致频繁触发姿态重锗，反而引发 **“惊慌失措式保守”**（持续停机），使实际安全性能下于纯GFA方案。

## 3. 基线复现与夹爪控制 → 状态估计鲁棒化

### 3.1 基线复现协议
- **直觉**：实验重复性是算法验证的基石。随机种子固定、环境参数冻结、分片感知一致性是可复现性的三要素。
- **动机**：证明本轮改进在不同运行条件下的可复现性，而非仅在单次运行中表现良好。
- **形式化**：定义基线复现评分 $R_{rep} = 1 - \frac{\text{Var}(\text{results})}{\mathbb{E}[\text{results}]}$，若 $R_{rep} \geq 0.9$ 视为可复现。

### 3.2 夹爪控制 → 状态估计的“抓取与锁定”
- **直觉**：当状态估计的不确定性超过阈值时，系统应“抓取”一个可靠的基准状态，防止漂移。这如同机械臂的夹爪在抓取物体时的力反馈机制。
- **动机**：在磁场突变、传感器丢失等异常情况下，单纯的估计可能发散。夹爪控制提供“紧急锁定”机制。
- **形式化**：定义夹爪锁定状态 $C_t \in \{0, 1\}$，当 $\text{tr}(\Sigma_t) > \sigma_{threshold}^2$ 时，$C_t \leftarrow 1$，状态转为 $\hat{x}_t \leftarrow \mathcal{B}_{ref}$（基准状态），并锁定持续 $\tau_{clamp}$ 秒。

### 3.3 状态估计鲁棒性框架
- **直觉**：将夹爪控制作为状态估计的“最后一道防线”，在估计失效时介入。
- **动机**：形成估计-抓取-恢复的闭环，而非单纯的发散-报警。
- **形式化**：观测可观测性指数 $\mathcal{O}_t = \frac{\|\mathcal{H}_t\|_F}{\|\mathcal{R}_t\|_F}$，当 $\mathcal{O}_t < \theta_{obs}$ 时触发夹爪锁定。

**本轮最大风险（一句话）**：夹爪控制过度触发导致系统长期锁定基准状态，丢失有用动态信息，使态估计范围收缩，降低在动态场景下的检测灵敏度。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# GFA-FedDHAS 2.0 产物：事件驱动动态鲁棒联邦动作空间

> 对应想法区定义 689-705。在 GFA-FedDHAS 基础上叠加 **事件相机动力学检测 + ABBA 效应量评估 + 技术路线图风险转移**。核心：**突变检测、消归因、阶段性风险转移**。

## 1. 符号增量

| 符号 | 含义 |
|---|---|
| $E_t$ | 事件相机事件流 |
| $p$ | 事件极性 |
| $\Delta_{att}(t)$ | 姿态跳变率 |
| $\tau_{jump}$ | 剧变阈值 |
| $G_{jump}(t)$ | 姿态剧变门 |
| $d_i$ | Cohen's 效应量 |
| $S$ | 协同效应 |
| $\tau_{buffer}$ | 场景突变缓冲时间 |
| $\Gamma$ | 当前置信度集合 |
| $\Gamma_{min}$ | 退出安全边界 |

## 2. 数据结构增量

```python
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np

@dataclass(frozen=True)
class EventFlow:
    events: List[Tuple[float, float, int]]  # (x_norm, y_norm, polarity)
    timestamps: List[float]
    t_start: float
    t_end: float

    @property
    def event_rate(self) -> float:
        dt = max(self.t_end - self.t_start, 1e-6)
        return len(self.events) / dt

@dataclass(frozen=True)
class AttitudeJumpDetector:
    tau_jump: float = 0.1  # rad/s 阈值
    dt_window: float = 0.01  # 观测窗口

    def compute_jump_rate(self, R_current: np.ndarray, R_next: np.ndarray, dt: float) -> float:
        R_err = self._so3_log(R_next @ R_current.T)
        return float(np.linalg.norm(R_err)) / max(dt, 1e-9)

    def _so3_log(self, R: np.ndarray) -> np.ndarray:
        cos_theta = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
        cos_theta = np.clip(cos_theta, -1.0, 1.0)
        theta = float(np.arccos(cos_theta))
        if theta < 1e-6:
            return np.zeros(3)
        return theta / (2.0 * np.sin(theta)) * np.array([
            R[2, 1] - R[1, 2],
            R[0, 2] - R[2, 0],
            R[1, 0] - R[0, 1]
        ])

@dataclass(frozen=True)
class ABBAExperimentResult:
    module_name: str
    group_a_mean: float
    group_b_mean: float
    group_aa_mean: float
    group_a_std: float
    group_b_std: float
    group_aa_std: float
    cohens_d_a: float  # vs B
    cohens_d_aa: float  # vs B
    synergy: float  # S = AA - A - B + baseline

@dataclass(frozen=True)
class TechRoadmapStage:
    name: str
    duration_months: Tuple[float, float]
    tasks: List[str]
    success_criteria: List[str]
    risk: str
    mitigation: str
```

## 3. 事件相机集成核心

```python
def detect_attitude_jump(detector: AttitudeJumpDetector,
                         R_history: List[np.ndarray],
                         timestamps: List[float]) -> Tuple[float, bool]:
    """计算姿态跳变率并返回是否触发剧变门"""
    if len(R_history) < 2:
        return 0.0, False
    R_curr = R_history[-1]
    R_next = R_history[-2]
    dt = timestamps[-1] - timestamps[-2]
    jump_rate = detector.compute_jump_rate(R_curr, R_next, dt)
    triggered = jump_rate > detector.tau_jump
    return jump_rate, triggered

def integrate_event_flow(event_flow: EventFlow, dt: float) -> bool:
    """事件流动力学特征：若事件率骤升，可能伴随姿态剧变"""
    recent_rate = event_flow.event_rate
    # 简单启发式：若事件率 > 5x 历史均值，触发警报
    threshold = 5.0  # 可调
    return recent_rate > threshold
```

## 4. 热路径增量（O(1)）

```python
def hot_path_kernel_step_v2(cmd, state_mgr, event_flow):
    """GFA-FedDHAS 2.0 热路径：加入事件剧变检测"""
    # 原有 16 个门...
    if not state_mgr.att_fresh_flag_gfa:
        return SAFE_HOLD()

    # 新增：事件剧变门
    jump_rate, jump_triggered = detect_attitude_jump(
        state_mgr.attitude_jump_detector,
        state_mgr.R_history,
        state_mgr.timestamp_history
    )
    if jump_triggered:
        # 触发姿态重锚
        state_mgr.reanchor_flag = True
        state_mgr.fusion_fresh_flag = False
        return SAFE_HOLD()

    # 新增：事件流质量监控
    event_quality = integrate_event_flow(event_flow, state_mgr.dt)
    if event_quality:
        # 事件流异常，增大协方差
        state_mgr.Sigma_gfa *= 1.5

    return certified_kernel_apply(cmd)
```

## 5. ABBA 实验框架

```python
import numpy as np
from scipy import stats

def cohens_d(group1: np.ndarray, group2: np.ndarray) -> float:
    """计算 Cohen's d 效应量"""
    n1, n2 = len(group1), len(group2)
    var1, var2 = np.var(group1, ddof=1), np.var(group2, ddof=1)
    pooled_std = np.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2))
    if pooled_std < 1e-10:
        return 0.0
    return float(np.mean(group1) - np.mean(group2)) / pooled_std

def abba_experiment(module_name: str,
                    group_b: np.ndarray,    # baseline ACL-FedDHAS
                    group_a: np.ndarray,    # only this module
                    group_aa: np.ndarray,   # module + others
                    sigma_threshold: float = 0.1) -> ABBAExperimentResult:
    d_a = cohens_d(group_a, group_b)
    d_aa = cohens_d(group_aa, group_b)
    synergy = np.mean(group_aa) - np.mean(group_a) - np.mean(group_aa) + np.mean(group_b)
    
    return ABBAExperimentResult(
        module_name=module_name,
        group_a_mean=np.mean(group_a), group_b_mean=np.mean(group_b), group_aa_mean=np.mean(group_aa),
        group_a_std=np.std(group_a), group_b_std=np.std(group_b), group_aa_std=np.std(group_aa),
        cohens_d_a=d_a, cohens_d_aa=d_aa, synergy=synergy
    )
```

## 6. 技术路线图执行器

```python
from enum import Enum

class StageStatus(Enum):
    BLOCKED = "BLOCKED"
    IN_PROGRESS = "IN_PROGRESS"
    PASSED = "PASSED"
    FAILED = "FAILED"

class TechRoadmap:
    def __init__(self, stages: List[TechRoadmapStage]):
        self.stages = {s.name: s for s in stages}
        self.status = {name: StageStatus.BLOCKED for name in self.stages}
        self.results = {}

    def advance(self, stage_name: str, abba_result: ABBAExperimentResult, min_d: float):
        """检查阶段通过标准，若效应量达标则推进"""
        if abba_result.cohens_d_a < min_d:
            self.status[stage_name] = StageStatus.FAILED
            raise RuntimeError(f"Stage {stage_name} failed: d={abba_result.cohens_d_a:.3f} < {min_d}")
        self.status[stage_name] = StageStatus.PASSED
        
        next_stage = self._next_stage(stage_name)
        if next_stage:
            self.status[next_stage] = StageStatus.IN_PROGRESS

    def _next_stage(self, current: str) -> str:
        order = ["T0_EventCamera", "T1_MemoryCompression", "T2_FederatedBuffer"]
        if current not in order:
            return None
        idx = order.index(current)
        if idx + 1 < len(order):
            return order[idx + 1]
        return None

    def check_exit_boundary(self, Gamma: float, Gamma_min: float) -> bool:
        """退出安全边界检查"""
        return Gamma < Gamma_min
```

## 7. 形式化推导补充（定义 693-705）

### 693. 事件流模型
```
事件相机观测：E_t = {(x,y,t,p)} \\
姿态跳变率：Δ_att(t) = ||R(t) - R(t-Δt)||_F / Δt \\
剧变门：G_jump(t) = 1[Δ_att(t) > τ_jump]
```

### 694. 姿态重锚机制
```
若 G_jump(t) = 1：
    1. 暂停记忆检索 κ^{retrieved}
    2. 重新计算 T_t^{GFA}，ρ_t ← ρ_max
    3. 等待稳定 0.5s 后继续
```

### 695. 动态协方差融合
```
Σ_t^{GFA} = (1 - G_jump) · Σ_t^{standard} + G_jump · Σ_t^{conservative}
```

## 8. 复杂度分析

| 阶段 | 时间复杂度 | 空间 | 说明 |
|---|---|---|---|
| 事件剧变检测 | $O(1)$ | $O(1)$ | 仅比较最新两帧姿态 |
| ABBA 统计 | $O(n)$ 后场 | $O(n)$ | n 为实验样本数 |
| 热路径增量 | $O(1)$ | $O(1)$ | 新增 2 个布尔标志位 |

## 9. 六分离+记忆报告（更新）

| 指标 | 定义 |
|---|---|
| $M^{mem}$ | 记忆检索准确率、KNN 响应时延、特征分布饱和度、迁移后置信度、回退至$\kappa^{max}$次数 |
| $P^{GFA}$ | 姿态 RMSE、$\mathcal{T}_t^{GFA}$ 经验覆盖率、坐标漂移率、$G_{att}^{GFA}$ 触发率、$G_{jump}$ 触发率 |
| $C^{cult}$ | 域识别准确率、记忆检索收紧次数、无放宽违规数 |
| $E^{event}$ | 事件流质量、姿态跳变率、误检率、误触发恢复次数 |

## 10. 实验设计（E296-E315）

| 实验 | 组别 | 目标 | 效应量阈值 | 判据 |
|---|---|---|---|---|
| E296 GFA 效应量 | A/B/AA | 验证 GFA 实际提升 | d ≥ 0.8 | 静态+倾斜场景下姿态 RMSE 改善 |
| E297 记忆检索消归因 | A/B/AA | 验证记忆检索贡献 | d ≥ 0.5 | 未知域成功率提升 |
| E298 意图门消归因 | A/B/AA | 验证意图门贡献 | d ≥ 0.3 | 任务完成率提升 |
| E299 事件相机验证 | 事件/无事件 | 验证姿态剧变检测 | d ≥ 0.7 | 突变场景下的恢复时间 |
| E300-ABBA 综合 | 全部ABBA | 证明协同优于总和 | S > 0 | 各模块协同效应 |
| E301 记忆库压缩 | T0→T1 | 验证记忆压缩 | 存储 ≤ 10MB | 误差 ≤ 1% |
| E302 场景缓冲 | 突变/稳态 | 验证缓冲机制 | τ_buffer = 2s | 突变后 3s 内恢复正确 κ |
| E303 退出边界 | 紧张/放松 | 验证退出边界 | Γ < Γ_min | 触发退出 ≤ 0.5s |
| E304 事件噪声鲁棒 | 噪声/干净 | 验证事件噪声容错 | d ≥ 0.5 | 噪声下跳变检测误报率 ≤ 10% |
| E305 协同效应 | T0+T1+T2 | 完全联邦协同 | S_total ≥ 0.5 | 端到端成功率 ≥ 90% |
| E306 磁场突变自愈 | 突变→恢复 | 验证自愈机制 | τ_recovery ≤ 1s | 磁场异常后 1s 内恢复 |
| E307 多机器人协同 | 1→4机器人 | 验证横向扩展 | 通信降 ≥ 30% | 多机 FP 成功率 ≥ 85% |
| E308 极端倾覆 | 60°倾覆 | 验证 GFA 广度 | ρ ≤ ρ_max | 60° 倾覆下覆盖率 ≥ 95% |
| E309 场景突变 | 室内→室外 | 验证缓冲机制 | 正确率 ≥ 90% | 3s 内识别正确场景 |
| E310 资源边界 | 超负载 | 验证优雅退出 | 触发 ≤ 0.5s | 超负载 1.5x 时触发 |

## 11. 风险声明（迭代）

1. **事件相机噪声**：误判的剧变检测可能导致频繁重锚；设 **τ_buffer = 2s** 防止连锁反应
2. **记忆库压缩失真**：随机投影压缩后检索失真；监控 $\epsilon$，失真 ≥ 2% 时触发 **记忆回滚**
3. **磁场突变自愈**：若磁场持续异常，$\mathcal{F}_{ref}$ 自愈可能收敛到错误参考系；设 **最大自愈次数 $N_{heal}^{max} = 3$**
4. **ABBA 统计功效**：若样本量不足，效应量估计不稳；采用 **预注册分析计划**，确保 $n \geq 100$
5. **联邦特征漂移**：特征空间随时间漂移；引入 **特征均值回归**，每周校准一次

## 12. 本轮最大风险

**本轮最大风险（一句话）**：若事件相机在高速撞击场景下产生误判的剧变检测，导致频繁触发姿态重锚，反而引发 **“惊慌失措式保守”**（持续停机），使实际安全性能下于纯GFA方案。

## 13. 基线复现与夹爪控制增量

### 13.1 Claw Control Dataclass
```python
@dataclass(frozen=True)
class ClawControl:
    """夹爪控制：在状态估计不确定性过大时锁定基准状态"""
    clamp_threshold: float  # 协方差踪迹阈值
    clamp_duration: float   # 锁定持续时间(秒)
    max_clamp_count: int    # 最大锁定次数
    
    def should_clamp(self, cov_trace: float, clamp_count: int) -> bool:
        return clamp_count < self.max_clamp_count and cov_trace > self.clamp_threshold
    
    def clamp_state(self, state_estimate: np.ndarray, baseline: np.ndarray) -> np.ndarray:
        """将状态估计锁定到基准状态，温和混合"""
        return baseline + (state_estimate - baseline) * 0.1
```

### 13.2 热路径夹爪增强
```python
def hot_path_kernel_step_v3(cmd, state_mgr, event_flow):
    """GFA-FedDHAS 2.1 热路径：夹爪控制增强版"""
    # 原有 16 个门...
    if not state_mgr.att_fresh_flag_gfa:
        return SAFE_HOLD()

    # 新增：姿态剧变门（沿用 2.0 版本）
    jump_rate, jump_triggered = detect_attitude_jump(
        state_mgr.attitude_jump_detector,
        state_mgr.R_history,
        state_mgr.timestamp_history
    )
    if jump_triggered:
        state_mgr.reanchor_flag = True
        state_mgr.fusion_fresh_flag = False
        return SAFE_HOLD()

    # 新增：夹爪控制检查
    claw = state_mgr.claw_control
    cov_trace = np.trace(state_mgr.Sigma_gfa)
    if claw.should_clamp(cov_trace, state_mgr.clamp_count):
        state_mgr.clamp_count += 1
        state_mgr.R_estimate = claw.clamp_state(state_mgr.R_estimate, state_mgr.R_baseline)
        state_mgr.att_fresh_flag_gfa = False
        return CLAW_LOCKED()

    # 新增：事件流质量监控
    event_quality = integrate_event_flow(event_flow, state_mgr.dt)
    if event_quality:
        state_mgr.Sigma_gfa *= 1.5

    return certified_kernel_apply(cmd)
```

### 13.3 更新后的实验设计（补充 E311-E315）
| 实验 | 组别 | 目标 | 效应量阈值 | 判据 |
|---|---|---|---|---|
| E311 基线复现 | A/A' | 验证实验可复现性 | $R_{rep} \geq 0.9$ | 5次独立运行RMSE方差 < 5% |
| E312 夹爪锁定次数 | 无/有 | 验证锁定机制频率 | 辅助指标 | 突变场景下锁定次数 ≥ 1且 ≤ 3 |
| E313 夹爪过度锁定 | 过度/正常 | 验证锁定不频繁 | 辅助指标 | 锁定次数/小时 < 10 |
| E314 状态恢复时间 | 锁定→释放 | 验证从锁定中恢复 | τ_recovery ≤ 0.5s | 锁定后 0.5s 内恢复正常估计 |
| E315 完整闭环 | T0+T1+T2 | 验证端到端 | S_total ≥ 0.6 | 端到端成功率 ≥ 92% |

### 13.4 更新后的风险声明（在原有 5 条后补充）
6. **夹爪过度锁定**：若 $C_t$ 频繁触发，可能导致系统长期锁定基准状态，丢失有用信息；设最大锁定次数 $N_{clamp}^{max} = 3$
7. **基线偏移**：基准状态 $\mathcal{B}_{ref}$ 可能随时间漂移；每 $N$ 个周期重新校准一次

**本轮最大风险（一句话）**：夹爪控制过度触发导致系统长期锁定基准状态，丢失有用动态信息，使态估计范围收缩，降低在动态场景下的检测灵敏度。
<!-- ARTIFACT:END -->
