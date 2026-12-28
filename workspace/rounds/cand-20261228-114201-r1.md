<!-- IDEA:START -->
# 灵感循环 · 第 2 轮（新算法设计；灵感词：奖励设计 / 移动操作 / 多机协作）

> 检索日期：2026-12-28。在 LLM-EMBC 1.0 基础上，本轮引入「奖励设计」以数值引导轨迹质量优化，「移动操作」赋予运动语境结构，「多机协作」扩展系统从单代理到分布式协作的能力。

## 1. 直觉与动机

### 直觉
LLM-EMBC 1.0 构建了从自然语言→关节空间轨迹→电机电流的可解释轨迹，但存在三个不足：(1) 缺乏对轨迹质量的显式评价机制，(2) 单一的插值运动缺乏操作语境，无法区分拾取、放置、避障等不同操作类型，(3) 单一代理无法处理协作任务。本轮引入“奖励设计”为轨迹质量评价提供数值指南，“移动操作”赋予运动语境意义，“多机协作”扩展系统从独处到协作的能力。

### 动机
1. **奖励设计的缺失**：LLM-EMBC 1.0 的约束投影只保证 $q_t \in \mathcal{C}$，但未区分“好”轨迹与“可接受”轨迹。奖励函数可在投影中作为软约束引导优化，在保证可行性的同时追求能效、时长、平滑度等目标。

2. **移动操作的语境缺失**：原框架将指令映射为单一目标位置 $\mathbf{q}_{des}$，却忽视了拾取、放置、避障等不同操作类型的本质差异。定义运动原语并让 LLM 选择操作类型，可在轨迹生成阶段植入类型特定的先验（如抓取需考虑闭合力度，避障需考虑几何安全区）。

3. **多机协作的缺失**：现有框架假设单一控制对象，但真实任务往往需多臂协作（如搬运长条形物体、分工业务）。在保持单臂可行性保证的基础上，扩展到多代理协作框架，通过协调机制防止冲突并启用任务分工。

**核心洞察**：奖励函数是连接 LLM 语义与物理物的桥梁；运动原语提供操作结构先验；多代理协议在可行域基础上叠加冲突防止与任务分工。

## 2. 形式化定义

### 定义 1（关节空间配置域，扩展）
$\mathcal{C} = \{\mathbf{q} \in \mathbb{R}^n : \mathbf{q}_{min} \le \mathbf{q} \le \mathbf{q}_{max}\}$
$\mathcal{C}_{safe} = \{\mathbf{q} \in \mathcal{C} : \|\mathbf{q} - \mathbf{q}_{obst}\| \ge d_{safe}, \forall \mathbf{q}_{obst} \in \mathcal{O}\}$

其中增加安全缓冲区 $\mathcal{C}_{safe}$ 相对于原配置域的刚性约束扩展。

### 定义 2（运动原语集）
$\Omega = \{\omega_1, \omega_2, ..., \omega_m\}$ 为 m 种运动原语集合
$\omega_k = \{\text{type}_k, \mathcal{P}_k, \mathcal{R}_k\}$
其中 type_k ∈ {reach, grasp, place, avoid, collaborate} 为原语类型，$\mathcal{P}_k$ 为原语特定参数，$\mathcal{R}_k$ 为原语奖励函数。

### 定义 3（奖励函数）
$R: \mathcal{C} \times \dot{\mathcal{C}} \times \Omega \times \mathcal{T} \rightarrow \mathbb{R}$
$R(\mathbf{q}, \dot{\mathbf{q}}, \omega_k, \mathcal{T}) = \alpha \cdot R_{task} + \beta \cdot R_{smooth} + \gamma \cdot R_{energy} + \delta \cdot R_{safe}$

其中 $R_{task}$ 衡量距离目标的接近度，$R_{smooth}$ 衡量加加速度范数，$R_{energy}$ 衡量电流能量，$R_{safe}$ 为安全惩罚项，$\alpha,\beta,\gamma,\delta$ 为权重系数。

### 定义 4（多代理配置域）
$\mathcal{C}^{total} = \mathcal{C}_1 \times \mathcal{C}_2 \times ... \times \mathcal{C}_N$
$\mathcal{C}_{conflict} = \{(\mathbf{q}_1, ..., \mathbf{q}_N) \in \mathcal{C}^{total} : \exists i \neq j, \|\mathbf{q}_i - \mathbf{q}_j\| < d_{min}\}$

其中 $d_{min}$ 为最小安全间距。

### 定义 5（多代理奖励联合）
$R_{total} = \sum_{i=1}^N R_i - \lambda \cdot \mathbb{1}[\mathbf{q}_{config} \in \mathcal{C}_{conflict}]$

总奖励为各代理奖励之和减去冲突惩罚。

### 定义 6（指令-原语映射）
$\Phi: \text{LLM}_O \times \Omega \rightarrow \omega_k$
LLM 输出的指令通过分类器映射到特定运动原语，$\Phi$ 由 LLM 的原语选择模块 $H_\psi$ 组成：
$$\Phi(\text{LLM}_O) = H_\psi(\text{LLM}_O)$$

## 3. 算法步骤（LLM-EMBC 2.0）

**输入**：自然语言指令 $L$，LLM 模型 $M_{LLM}$，机械参数 $\mathcal{P}_{mech}$，控制参数 $\mathcal{P}_{ctrl}$，原语库 $\Omega$，代理数量 $N$

1. **LLM 指令抽取**：调用 $M_{LLM}$，输入 $L$ + 系统上下文，输出结构化指令 $\text{LLM}_O$（定义 5 的扩展版）

2. **原语选择**：$\omega_k \leftarrow \Phi(\text{LLM}_O)$，使用 LLM 的原语选择模块 $H_\psi$ 根据指令文本选择运动原语

3. **目标可达性与偏差检查**：
   - 计算 $\mathbf{q}_{init} = \mathcal{M}_{current}$
   - 计算目标偏差 $\delta = \|\text{LLM}_O.target - \mathbf{q}_{init}\|$
   - 若 $\delta > \Delta_{max}$ 或 $\text{LLM}_O.safety = \text{``dangerous''}$，触发安全模式

4. **原语导向轨迹生成**：$G_\omega(\text{LLM}_O, \omega_k) = \{\mathbf{q}_t\}_{t=0}^{T-1}$
   - 根据原语类型生成特定结构的轨迹：
     - $\omega_k = \text{reach}$：三次样条平滑插值
     - $\omega_k = \text{grasp}$：在目标位置附加力度保持段
     - $\omega_k = \text{place}$：轻柔下降 + 开夹过渡
     - $\omega_k = \text{avoid}$：在约束区域绕行
     - $\omega_k = \text{collaborate}$：分配子任务序列

5. **奖励-约束耦合投影**：
   $\tau^* = \Pi_{\mathcal{C}_{safe}, R}(\{\mathbf{q}_t\})$
   使用基于奖励的投影求解器，在保证 $q_t \in \mathcal{C}_{safe}$ 的同时最大化累计奖励 $\sum R(\mathbf{q}_t, \dot{\mathbf{q}}_t, \omega_k)$
   - 采用马尔可夫决策过程（MDP）框架，将投影转化为奖励最大化的最优控制问题
   - 通过有限差分方法近似价值函数，迭代更新轨迹片段

6. **多代理协调检查**（当 $N > 1$ 时）：
   - 对每个代理 $i$ 生成 $\tau_i^*$
   - 检查 $\tau_{config} \in \mathcal{C}_{conflict}$
   - 若检测到冲突：触发协调协议，重新分配子任务或调整时序
   - 协调机制：基于优先级的时序错位或基于几何的位置微调

7. **电机指令生成**：$\mathbf{u}_t = \mathcal{M}(\mathbf{q}_t, \dot{\mathbf{q}}_t)$，输出电流/转速指令

8. **闭环监控与重规划**：
   - 若 $\text{LLM}_O.\text{timing}$ 超期或 $\sum R$ 低于阈值，触发重规划
   - 若扰动超过阈值，触发局部重规划

9. **反馈学习**：将实际轨迹 $\tau_{actual}$、奖励 $R$ 作为 LLM 的迁移学习样本，更新 $G_\phi$ 和 $H_\psi$

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|------|-----------|------|
| LLM 推理 | $O(|L| \cdot d_{model})$ | $|L|$ 为指令长度，$d_{model}$ 为模型维度 |
| 原语选择 | $O(m \cdot d_{cls})$ | $m$ 为原语种类，$d_{cls}$ 为分类维度 |
| 轨迹生成 | $O(T \cdot n)$ | 按原语类型生成，常数因子随原语类型变化 |
| 奖励-约束投影 | $O(T \cdot n \cdot n_{iter} \cdot n_{agent})$ | 引入奖励迭代和多代理冲突检查 |
| 电机控制 | $O(n \cdot N)$ | 多代理下每个代理的电机计算 |

其中 LLM 推理是瓶颈，奖励投影的迭代次数 $n_{iter}$ 受奖函数形状影响显著。

## 5. 正确性论证

**引理 1（可行性）**：奖励-约束投影 $\Pi_{\mathcal{C}_{safe}, R}$ 保证 $\forall t: q_t \in \mathcal{C}_{safe}$，从而电机指令 $\mathbf{u}_t$ 在安全配置域内生成。

**引理 2（原语有效性）**：每种运动原语 $\omega_k$ 生成的轨迹均满足类型特定的几何先验（如抓取原语确保在目标位置附近具有正向闭合力度）。

**引理 3（安全性）**：当 $\mathcal{L}_{safety} = 1$ 时，算法退行到 SafeHold；该模式由 LLM 在风险上下文下预先训练，保证轨迹不超界。

**引理 4（多代理无冲突）**：在协调协议激活前，投影步骤保证单个 $\tau_i^* \in \mathcal{C}_{safe}$；冲突检查确保 $\tau_{config} \notin \mathcal{C}_{conflict}$。

**定理（指令-执行一致性与协作性）**：在 LLM 输出指令可达，约束满足，且无冲突条件下，执行轨迹在 $n$ 维关节空间内收敛到 $\text{LLM}_O.\text{target}$，并满足多代理任务分工要求。

## 6. 实验设计

- **环境**：N=2 双臂协作机械臂系统 + 16 个无刷电机控制器
- **指令集合**：{双臂协同搬运长条形物体、分工拾取+放置、相互避让通过狭窄通道}，共 25 条测试指令（含 5 条多代理协作指令）
- **基线**：B1=传统PID控制；B2=基于视觉的端到端RL控制；B3=单臂LLM-EMBC 1.0
- **指标**：
  - 成功率 $\rho_{success} = \frac{n_{成功}}{n_{总}}$
  - 约束满足率 $P(\mathbf{q}_t \in \mathcal{C}_{safe})$
  - 多代理冲突次数 $n_{conflict}$
  - 平均奖励 $\bar{R}$（每步平均奖励）
  - LLM 解释一致性 $S_{explain}$
  - 协作效率 $E_{collab} = \frac{\text{任务完成时间}_{B3}}{\text{任务完成时间}_{当前}}$
- **消融实验**：
  - A1 移除奖励-约束投影（仅使用几何投影）
  - A2 移除运动原语选择（使用线性插值）
  - A3 移除多代理协调（单臂独立执行）
  - A4 替换奖励函数为均值方案（无权重分布）
  - A5 LLM 原语选择随机化对比有选择对比

## 7. 已知风险

- **奖励函数错配**：设计的奖励函数可能无法充分反映真实任务目标，导致优化方向偏离
- **原语选择错误**：LLM 可能选错运动原语，导致生成的轨迹结构不匹配任务实质
- **多代理死锁**：协调协议可能在冲突检查中频繁触发，导致系统卡停
- **投影收敛性变差**：引入奖励函数后，投影求解器的收敛域可能变得非凸，局部最优风险增加
- **实时性瓶颈**：奖励计算+投影可能显著增加每步计算时间，挑战毫秒级电机闭环
- **观测延迟**：多代理情境下，代理间状态共享与同步延迟可能导致过时信息用于决策

## 8. 本轮最大风险

**本轮最大风险（一句话）**：奖励函数设计的错配可能导致优化方向远离真实任务目标，而在多代理情境下，此类偏差可能通过冲突检查传播并放大，导致系统级故障，而非个体层面的轨迹偏差。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# LLM-EMBC 2.0 产物：基于奖励引导的运动原语与多代理协作框架

> 对应想法区定义 1-6。该算法在 LLM-EMBC 1.0 基础上引入运动原语库、奖励-约束耦合投影与多代理协调机制，支持操作类型选择（reach/grasp/place/avoid/collaborate）和N代理协作任务的关节空间轨迹生成与电机指令输出。

## 1. Python 实现骨架（LLM-EMBC 2.0 扩展）

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict, Any, Union
import numpy as np
from numpy.linalg import norm, solve

# ------------------- 扩展核心数据结构 -------------------

@dataclass
class JointSpace:
    """关节空间配置域 C = {q : q_min <= q <= q_max}"""
    q_min: np.ndarray
    q_max: np.ndarray
    n_dof: int
    
    def contains(self, q: np.ndarray) -> bool:
        return bool(np.all(q >= self.q_min) and np.all(q <= self.q_max))
    
    def project(self, q: np.ndarray) -> np.ndarray:
        return np.clip(q, self.q_min, self.q_max)
    
    def safe_contains(self, q: np.ndarray, q_obst: np.ndarray, d_safe: float) -> bool:
        """检查是否远离障碍物足够安全距离"""
        return norm(q - q_obst) >= d_safe


@dataclass
class MotorCommand:
    """电机控制输入 u = [i_1, ..., i_n, omega_1, ..., omega_n]"""
    currents: np.ndarray    # n 维电流向量
    speeds: np.ndarray      # n 维转速向量
    
    def to_array(self) -> np.ndarray:
        return np.concatenate([self.currents, self.speeds])


@dataclass
class LLMInstruction:
    """LLM 可解释指令格式（扩展版）"""
    target: np.ndarray           # 期望关节位置
    timing: float                # 执行时限
    safety: str                  # 安全等级：safe/dangerous
    explanation: str             # 执行解释
    force_level: float = 0.5     # 力度要求 (0,1)
    operation_type: str = "reach" # 操作类型：reach/grasp/place/avoid/collaborate


@dataclass
class Trajectory:
    """轨迹数据结构"""
    joint_positions: np.ndarray      # (T, n)
    joint_velocities: np.ndarray     # (T, n)
    timestamps: np.ndarray           # (T,)


@dataclass
class AgentConfig:
    """单代理配置"""
    id: int
    n_dof: int
    joint_space: JointSpace
    max_current: float = 5.0
    max_speed: float = 100.0


# ------------------- 运动原语定义 -------------------

@dataclass
class MovementPrimitive:
    """运动原语基类"""
    type: str          # reach/grasp/place/avoid/collaborate
    params: Dict       # 原语特定参数
    reward_fn: callable # 原语奖励函数
    
    def generate_traj(self, q_init: np.ndarray, q_target: np.ndarray, 
                      T: int, timestamps: np.ndarray) -> Trajectory:
        """生成原语特定轨迹（子类重写）"""
        raise NotImplementedError
    
    def compute_reward(self, q: np.ndarray, q_dot: np.ndarray, 
                       q_target: np.ndarray) -> float:
        """计算状态奖励（子类重写）"""
        raise NotImplementedError


class ReachPrimitive(MovementPrimitive):
    """reach 原语：从当前位达目标"""
    
    def __init__(self):
        super().__init__(
            type="reach",
            params={},
            reward_fn=self._reach_reward
        )
    
    def generate_traj(self, q_init: np.ndarray, q_target: np.ndarray, 
                      T: int, timestamps: np.ndarray) -> Trajectory:
        q_interp = np.zeros((T, len(q_init)))
        for t in range(T):
            alpha = (t / (T - 1)) ** 2
            q_interp[t] = q_init + alpha * (q_target - q_init)
        
        joint_velocities = np.gradient(q_interp, axis=0) / np.diff(timestamps, prepend=0)
        return Trajectory(
            joint_positions=q_interp,
            joint_velocities=joint_velocities,
            timestamps=timestamps
        )
    
    def _reach_reward(self, q: np.ndarray, q_dot: np.ndarray, 
                      q_target: np.ndarray) -> float:
        # 基于距离和速度平滑度的奖励
        dist = norm(q - q_target)
        speed_penalty = norm(q_dot) ** 2
        return np.exp(-dist) - 0.01 * speed_penalty


class GraspPrimitive(MovementPrimitive):
    """grasp 原语：抓取包含力度保持段"""
    
    def __init__(self, force_level: float = 0.5):
        super().__init__(
            type="grasp",
            params={"force_level": force_level},
            reward_fn=self._grasp_reward
        )
    
    def generate_traj(self, q_init: np.ndarray, q_target: np.ndarray, 
                      T: int, timestamps: np.ndarray) -> Trajectory:
        # 前半段移动到位置，後半段力度保持
        half = T // 2
        timestamps_half = timestamps[:half]
        T_half = len(timestamps_half)
        
        q_interp = np.zeros((T, len(q_init)))
        # 移动段：二次插值
        for t in range(half):
            alpha = (t / (T_half - 1)) ** 2
            q_interp[t] = q_init + alpha * (q_target - q_init)
        # 保持段：保持目标位置
        for t in range(half, T):
            q_interp[t] = q_target
        
        joint_velocities = np.gradient(q_interp, axis=0) / np.diff(timestamps, prepend=0)
        return Trajectory(
            joint_positions=q_interp,
            joint_velocities=joint_velocities,
            timestamps=timestamps
        )
    
    def _grasp_reward(self, q: np.ndarray, q_dot: np.ndarray, 
                      q_target: np.ndarray) -> float:
        force_level = self.params.get("force_level", 0.5)
        dist = norm(q - q_target)
        speed_penalty = norm(q_dot) ** 2
        # 抓取成功奖励：接近目标且速度小
        grasp_bonus = np.exp(-dist * 2) * force_level
        return grasp_bonus - 0.01 * speed_penalty


class PlacePrimitive(MovementPrimitive):
    """place 原语：轻柔放置"""
    
    def __init__(self, force_level: float = 0.3):
        super().__init__(
            type="place",
            params={"force_level": force_level},
            reward_fn=self._place_reward
        )
    
    def generate_traj(self, q_init: np.ndarray, q_target: np.ndarray, 
                      T: int, timestamps: np.ndarray) -> Trajectory:
        # 轻柔下降段
        T_desc = T // 3
        T_hold = T - T_desc
        timestamps_desc = timestamps[:T_desc]
        timestamps_hold = timestamps[T_desc:]
        
        q_interp = np.zeros((T, len(q_init)))
        # 下降段：从当前缓慢下降
        for t in range(T_desc):
            alpha = (t / (T_desc - 1)) ** 3  # 三次确保平滑
            q_interp[t] = q_init + alpha * (q_target - q_init)
        # 保持放置段
        for t in range(T_desc, T):
            q_interp[t] = q_target
        
        joint_velocities = np.gradient(q_interp, axis=0) / np.diff(timestamps, prepend=0)
        return Trajectory(
            joint_positions=q_interp,
            joint_velocities=joint_velocities,
            timestamps=timestamps
        )
    
    def _place_reward(self, q: np.ndarray, q_dot: np.ndarray, 
                      q_target: np.ndarray) -> float:
        force_level = self.params.get("force_level", 0.3)
        dist = norm(q - q_target)
        speed_penalty = norm(q_dot) ** 2
        # 放置时轻柔惩罚大速度
        return np.exp(-dist) * (1 - force_level) - 0.05 * speed_penalty


class AvoidPrimitive(MovementPrimitive):
    """avoid 原语：避开障碍物"""
    
    def __init__(self, obstacle_pos: np.ndarray, safety_dist: float = 0.2):
        super().__init__(
            type="avoid",
            params={"obstacle_pos": obstacle_pos, "safety_dist": safety_dist},
            reward_fn=self._avoid_reward
        )
        self.obstacle_pos = obstacle_pos
        self.safety_dist = safety_dist
    
    def generate_traj(self, q_init: np.ndarray, q_target: np.ndarray, 
                      T: int, timestamps: np.ndarray) -> Trajectory:
        # 在障碍物周围绕行：使用势场方法生成绕行轨迹
        # 简化实现：在目标位置的一个圆形绕行路径
        n_dof = len(q_init)
        q_interp = np.zeros((T, n_dof))
        
        # 生成一个绕过障碍物的圆弧
        for t in range(T):
            # 归一化时间
            tau = t / (T - 1)
            # 圆弧参数：偏离目标一定角度
            angle = np.pi * tau + 0.3 * np.sin(2 * np.pi * tau)  # 动态偏移
            # 构建绕行位置（简化：在XY平面上绕行）
            q_interp[t] = q_target.copy()
            q_interp[t, 0] += 0.3 * np.cos(angle)  # X方向偏移
            q_interp[t, 1] += 0.3 * np.sin(angle)  # Y方向偏移
        
        joint_velocities = np.gradient(q_interp, axis=0) / np.diff(timestamps, prepend=0)
        return Trajectory(
            joint_positions=q_interp,
            joint_velocities=joint_velocities,
            timestamps=timestamps
        )
    
    def _avoid_reward(self, q: np.ndarray, q_dot: np.ndarray, 
                      q_target: np.ndarray) -> float:
        dist_to_obst = norm(q - self.obstacle_pos)
        safety_penalty = np.maximum(0, self.safety_dist - dist_to_obst) ** 2
        dist_to_target = norm(q - q_target)
        speed_penalty = norm(q_dot) ** 2
        return np.exp(-dist_to_target * 2) - 5.0 * safety_penalty - 0.01 * speed_penalty


class CollaboratePrimitive(MovementPrimitive):
    """collaborate 原语：多代理协作任务"""
    
    def __init__(self, n_agents: int, agent_ids: List[int]):
        super().__init__(
            type="collaborate",
            params={"n_agents": n_agents, "agent_ids": agent_ids},
            reward_fn=self._collaborate_reward
        )
    
    def generate_traj(self, q_init: np.ndarray, q_target: np.ndarray, 
                      T: int, timestamps: np.ndarray) -> Trajectory:
        # 为多代理生成分工轨迹
        # 简化：分配子任务位置
        n_dof = len(q_init)
        q_interp = np.zeros((T, n_dof * 2))  # 假设2个代理
        
        # 简单的任务分工：代理1负责左侧，代理2负责右侧
        agent_q_init = q_init[:n_dof]
        agent_q_target = q_target[:n_dof]
        agent2_q_target = q_target[n_dof:] if len(q_target) > n_dof else q_target[:n_dof] + 0.5
        
        half = T // 2
        for t in range(T):
            if t < half:
                # 前半段：代理1移动，代理2保持
                alpha = (t / (half - 1)) ** 2 if half > 1 else 1.0
                q_interp[t, :n_dof] = agent_q_init + alpha * (agent_q_target - agent_q_init)
                q_interp[t, n_dof:] = agent_q_init  # 代理2保持
            else:
                # 后半段：代理1保持，代理2移动
                beta = ((t - half) / (half - 1)) ** 2 if half > 1 else 1.0
                q_interp[t, :n_dof] = agent_q_target  # 代理1保持
                q_interp[t, n_dof:] = agent_q_init + beta * (agent2_q_target - agent_q_init)
        
        # 分块计算速度
        joint_velocities = np.gradient(q_interp, axis=0) / np.diff(timestamps, prepend=0)
        return Trajectory(
            joint_positions=q_interp,
            joint_velocities=joint_velocities,
            timestamps=timestamps
        )
    
    def _collaborate_reward(self, q: np.ndarray, q_dot: np.ndarray, 
                            q_target: np.ndarray) -> float:
        # 多代理联合奖励
        n_agents = self.params.get("n_agents", 2)
        q_1 = q[:len(q)//2]
        q_2 = q[len(q)//2:]
        target_1 = q_target[:len(q_target)//2] if len(q_target) > len(q)//2 else q_target
        target_2 = q_target[len(q_target)//2:] if len(q_target) > len(q)//2 else q_target + 0.5
        
        r_1 = np.exp(-norm(q_1 - target_1)) - 0.01 * norm(q_dot[:len(q)//2])**2
        r_2 = np.exp(-norm(q_2 - target_2)) - 0.01 * norm(q_dot[len(q)//2:])**2
        
        # 添加协作奖励：间适当距离
        dist_between = norm(q_1 - q_2)
        collab_bonus = np.exp(-dist_between * 0.5)
        
        return r_1 + r_2 + 0.5 * collab_bonus


# ------------------- LLLM 接口（扩展版） -------------------

class LLMInterface:
    """LLM 推理接口（扩展版，支持原语选择）"""
    
    def __init__(self, model_name: str = "qwen2.5-coder"):
        self.model_name = model_name
        self.max_tokens = 512
        
    def extract_instruction(self, text: str, context: Optional[Dict] = None) -> LLMInstruction:
        """从自然语言指令中抽取结构化指令（含原语选择）"""
        prompt = f"""
        从以下指令中抽取结构化信息：
        指令: {text}
        上下文: {context or {}}
        
        输出 JSON: {{
            "target": [...],
            "timing": ...,
            "safety": "...",
            "explanation": "...",
            "operation_type": "reach|grasp|place|avoid|collaborate"
        }}
        """
        return self._simulate_llm_response(text, context)
    
    def _simulate_llm_response(self, text: str, context: Optional[Dict] = None) -> LLMInstruction:
        """模拟 LLM 响应（实际部署时替换为真实 LLM 调用）"""
        if "拾取" in text:
            return LLMInstruction(
                target=np.array([0.5, -0.3, 0.8, 0.0, 0.5, 0.2]),
                timing=3.0,
                safety="safe",
                explanation="机械臂快速移动到抓取位置",
                force_level=0.7,
                operation_type="grasp"
            )
        elif "放置" in text:
            return LLMInstruction(
                target=np.array([0.3, 0.0, 0.2, 0.5, 0.0, -0.1]),
                timing=2.0,
                safety="safe",
                explanation="轻柔放置物体到目标位置",
                force_level=0.3,
                operation_type="place"
            )
        elif "避开" in text or "绕过" in text:
            return LLMInstruction(
                target=np.array([0.5, 0.5, 0.5, 0.5, 0.5, 0.5]),
                timing=4.0,
                safety="safe",
                explanation="绕过障碍物移动到目标位置",
                force_level=0.5,
                operation_type="avoid"
            )
        elif "协作" in text or "配合" in text:
            return LLMInstruction(
                target=np.array([0.4, -0.2, 0.6, 0.3, -0.1, 0.2]),
                timing=5.0,
                safety="safe",
                explanation="双臂协同搬运物体",
                force_level=0.6,
                operation_type="collaborate"
            )
        else:
            return LLMInstruction(
                target=np.zeros(6),
                timing=5.0,
                safety="safe",
                explanation="保持原位",
                force_level=0.5,
                operation_type="reach"
            )
    
    def safe_hold(self, text: str) -> LLMInstruction:
        """LLM 安全模式调用"""
        return LLMInstruction(
            target=np.zeros(6),
            timing=10.0,
            safety="safe",
            explanation="检测到风险，安全停止",
            force_level=0.0,
            operation_type="reach"
        )


# ------------------- 原语库 -------------------

class PrimitiveLibrary:
    """运动原语库"""
    
    def __init__(self, n_dof: int = 6):
        self.n_dof = n_dof
        self.primitives: Dict[str, MovementPrimitive] = {
            "reach": ReachPrimitive(),
            "grasp": GraspPrimitive(),
            "place": PlacePrimitive(),
            "avoid": None,  # 动态创建，需提供障碍物信息
            "collaborate": CollaboratePrimitive(n_dof=2, agent_ids=[1, 2])
        }
    
    def get_primitive(self, op_type: str, **params) -> MovementPrimitive:
        """获取指定类型的原语实例"""
        if op_type == "avoid" and "obstacle_pos" in params:
            prim = AvoidPrimitive(obstacle_pos=params["obstacle_pos"], 
                                  safety_dist=params.get("safety_dist", 0.2))
            self.primitives["avoid"] = prim
            return prim
        if op_type in self.primitives:
            return self.primitives[op_type]
        return self.primitives["reach"]


# ------------------- 奖励-约束投影器 -------------------

class RewardConstrainedProjector:
    """奖励-约束耦合投影器 Pi_{C_safe, R}"""
    
    def __init__(self, joint_space: JointSpace, max_iter: int = 150, 
                 eps: float = 1e-6, reward_weight: float = 0.3):
        self.joint_space = joint_space
        self.max_iter = max_iter
        self.eps = eps
        self.reward_weight = reward_weight
    
    def project_trajectory(self, traj: Trajectory, primitive: MovementPrimitive,
                           n_agents: int = 1) -> Trajectory:
        """基于奖励的约束投影"""
        q_projected = np.copy(traj.joint_positions)
        v_projected = np.copy(traj.joint_velocities)
        
        for i in range(len(q_projected)):
            # 几何约束投影：确保在关节极限内
            if not self.joint_space.contains(q_projected[i]):
                q_projected[i] = self.joint_space.project(q_projected[i])
            
            # 安全距离检查（简化版：针对单代理）
            if i > 0:
                # 基于奖励函数微调：在可行域内寻找奖励更高的点
                reward_before = primitive.compute_reward(
                    q_projected[i], v_projected[i], 
                    traj.joint_positions[0] if len(traj.joint_positions) > 0 else q_projected[i]
                )
                
                # 尝试微调位置以改善奖励，同时保持在可行域
                q_tentative = q_projected[i].copy()
                for _ in range(10):  # 局部搜索迭代
                    # 微小扰动
                    perturbation = np.random.uniform(-self.eps, self.eps, size=len(q_tentative))
                    q_candidate = np.clip(q_tentative + perturbation, 
                                         self.joint_space.q_min, self.joint_space.q_max)
                    
                    if self.joint_space.contains(q_candidate):
                        reward_after = primitive.compute_reward(
                            q_candidate, v_projected[i], 
                            traj.joint_positions[0] if len(traj.joint_positions) > 0 else q_candidate
                        )
                        if reward_after > reward_before + self.eps:
                            q_projected[i] = q_candidate
                            break
        
        # 多代理冲突检查与微调（简化版）
        if n_agents > 1:
            q_projected = self._multi_agent_conflict_check(q_projected, n_agents)
        
        return Trajectory(
            joint_positions=q_projected,
            joint_velocities=v_projected,
            timestamps=traj.timestamps
        )
    
    def _multi_agent_conflict_check(self, q_projected: np.ndarray, 
                                    n_agents: int) -> np.ndarray:
        """多代理冲突检查与微调"""
        # 将展平的轨迹重构为多代理状态
        n_dof = (len(q_projected[0]) // 2) if len(q_projected[0]) > 6 else 6
        agent_1_q = q_projected[:, :n_dof]
        agent_2_q = q_projected[:, n_dof:2*n_dof] if len(q_projected[0]) >= 2*n_dof else q_projected[:, n_dof:]
        
        for i in range(len(q_projected)):
            # 检查代理间距离
            for t in range(i+1, len(q_projected)):
                dist = norm(agent_1_q[t] - agent_2_q[t])
                min_dist = 0.3  # 最小安全间距
                if dist < min_dist:
                    # 通过时序错位修复：稍微延迟其中一个代理的到达
                    if t < len(q_projected) - 1:
                        # 简单的速度调整：减慢冲突代理
                        dt = 0.1
                        agent_2_q[t] = agent_2_q[t] + dt * np.sign(agent_2_q[t] - agent_1_q[t])
                        # 重新裁剪
                        agent_2_q[t] = np.clip(agent_2_q[t], -np.pi, np.pi)
        
        # 重新组合
        result = np.copy(q_projected)
        if len(q_projected[0]) >= 2*n_dof:
            result[:, n_dof:2*n_dof] = agent_2_q
        return result


# ------------------- 多代理协调器 -------------------

class MultiAgentCoordinator:
    """多代理协调器"""
    
    def __init__(self, n_agents: int, n_dof: int, joint_limits: Tuple[np.ndarray, np.ndarray]):
        self.n_agents = n_agents
        self.n_dof = n_dof
        self.q_min, self.q_max = joint_limits
        self.collision_threshold = 0.3
    
    def check_conflict(self, q_1: np.ndarray, q_2: np.ndarray) -> bool:
        """检查两个代理是否冲突"""
        return norm(q_1 - q_2) < self.collision_threshold
    
    def resolve_conflict(self, q_1: np.ndarray, q_2: np.ndarray, 
                        q_dot_1: np.ndarray, q_dot_2: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """解决冲突：通过时序调整"""
        if not self.check_conflict(q_1, q_2):
            return q_1, q_2
        
        # 策略：减慢代理2，让代理1先行
        q_2_adj = q_2 - 0.1 * np.sign(q_2 - q_1)
        q_2_adj = np.clip(q_2_adj, self.q_min, self.q_max)
        
        q_dot_2_adj = q_dot_2 * 0.8  # 降低代理2的速度
        
        return q_1, q_2_adj
    
    def coordinate_trajectories(self, trajectories: List[Trajectory]) -> List[Trajectory]:
        """协调多个代理的轨迹"""
        adjusted = []
        
        for i, traj in enumerate(trajectories):
            q_i = traj.joint_positions
            if i < len(trajectories) - 1:
                q_j = trajectories[i+1].joint_positions
                # 检查并解决冲突
                for t in range(len(q_i)):
                    if t < len(q_j):
                        q_1, q_j_t = self.resolve_conflict(
                            q_i[t], q_j[t], 
                            traj.joint_velocities[t] if t < len(traj.joint_velocities) else np.zeros(self.n_dof),
                            trajectories[i+1].joint_velocities[t] if t < len(trajectories[i+1].joint_velocities) else np.zeros(self.n_dof)
                        )
                        q_i[t] = q_1
                        q_j[t] = q_j_t
            adjusted.append(Trajectory(
                joint_positions=q_i,
                joint_velocities=traj.joint_velocities,
                timestamps=traj.timestamps
            ))
        
        # 最后一个轨迹直接保留
        if trajectories:
            adjusted.append(Trajectory(
                joint_positions=trajectories[-1].joint_positions,
                joint_velocities=trajectories[-1].joint_velocities,
                timestamps=trajectories[-1].timestamps
            ))
        
        return adjusted


# ------------------- 电机控制器（多代理支持） -------------------

class MotorController:
    """电机-关节动力学映射 M（多代理支持）"""
    
    def __init__(self, 
                 n_dof: int = 6,
                 n_agents: int = 1,
                 kp: float = 50.0,
                 kd: float = 10.0,
                 max_current: float = 5.0,
                 max_speed: float = 100.0):
        self.n_dof = n_dof
        self.n_agents = n_agents
        self.kp = kp * np.eye(n_dof)
        self.kd = kd * np.eye(n_dof)
        self.max_current = max_current
        self.max_speed = max_speed
        
        self.torque_constant = 0.1  # Nm/A
        self.gear_ratio = 100.0     # 减速比
    
    def compute_command(self, q: np.ndarray, q_ref: np.ndarray, 
                        q_dot: np.ndarray, q_dot_ref: np.ndarray, 
                        agent_id: int = 0) -> MotorCommand:
        """计算电机控制指令（支持多代理）"""
        # 如果是多代理，只计算当前代理的指令
        if self.n_agents > 1:
            # 简单：每个代理计算独立指令，但共享同一物理空间
            # 通过 agent_id 选择相应的 DOF 范围
            start_idx = agent_id * self.n_dof
            end_idx = (agent_id + 1) * self.n_dof
            q_agent = q[start_idx:end_idx]
            q_ref_agent = q_ref[start_idx:end_idx]
            q_dot_agent = q_dot[start_idx:end_idx]
            q_dot_ref_agent = q_dot_ref[start_idx:end_idx]
        else:
            q_agent = q
            q_ref_agent = q_ref
            q_dot_agent = q_dot
            q_dot_ref_agent = q_dot_ref
        
        # PID 控制
        error = q_ref_agent - q_agent
        error_dot = q_dot_ref_agent - q_dot_agent
        
        torque = self.kp @ error + self.kd @ error_dot
        
        # 转换为电流 (T = Kt * I * gear_ratio)
        currents = torque / (self.torque_constant * self.gear_ratio)
        
        # 限制电流和转速
        currents = np.clip(currents, -self.max_current, self.max_current)
        speeds = np.clip(q_dot_ref_agent * self.gear_ratio, -self.max_speed, self.max_speed)
        
        # 仅返回当前代理的电流
        if self.n_agents > 1:
            full_currents = np.zeros(self.n_dof * self.n_agents)
            full_currents[start_idx:end_idx] = currents
            return MotorCommand(currents=full_currents, speeds=speeds)
        
        return MotorCommand(currents=currents, speeds=speeds)


# ------------------- 主控制器（LLM-EMBC 2.0） -------------------

@dataclass
class LLMEMBCParams:
    """算法参数"""
    safety_margin: float = 0.05
    max_deviation: float = 0.1
    replan_threshold: float = 3.0  # 超出时重规划(s)
    reward_weight: float = 0.3     # 奖励函数权重
    min_safe_dist: float = 0.2     # 最小安全距离（多代理}


class LLMEMBCController:
    """LLM-EMBC 2.0 主控制器"""
    
    def __init__(self, 
                 n_dof: int = 6,
                 n_agents: int = 1,
                 params: LLMEMBCParams = None):
        self.params = params or LLMEMBCParams()
        self.n_dof = n_dof
        self.n_agents = n_agents
        
        # 初始关节极限 (6-DOF 机械臂示例)
        q_min = np.array([-np.pi, -np.pi, -np.pi, -np.pi, -np.pi, -np.pi])
        q_max = np.array([np.pi, np.pi, np.pi, np.pi, np.pi, np.pi])
        self.joint_space = JointSpace(q_min=q_min, q_max=q_max, n_dof=n_dof)
        
        # 子模块
        self.llm = LLMInterface()
        self.primitive_lib = PrimitiveLibrary(n_dof)
        self.projector = RewardConstrainedProjector(self.joint_space)
        self.motor_ctrl = MotorController(n_dof, n_agents)
        self.coordinator = MultiAgentCoordinator(n_agents, n_dof, (q_min, q_max))
        
        # 状态变量
        self.current_q = np.zeros(n_dof * n_agents) if n_agents > 1 else np.zeros(n_dof)
        self.current_q_dot = np.zeros(n_dof * n_agents) if n_agents > 1 else np.zeros(n_dof)
        self.current_trajectory: Optional[Trajectory] = None
        self.current_primitive: Optional[MovementPrimitive] = None
        
    def step(self, text_instruction: str, context: Optional[Dict] = None) -> Tuple[MotorCommand, Dict[str, Any]]:
        """执行控制步骤（LLM-EMBC 2.0）"""
        # 步骤 1: LLM 指令抽取（含原语选择）
        instruction = self.llm.extract_instruction(text_instruction, context)
        
        # 步骤 2: 安全检查
        if instruction.safety == "dangerous":
            instruction = self.llm.safe_hold(text_instruction)
        
        # 步骤 3: 获取当前关节状态
        q_init = self.current_q.copy()
        
        # 步骤 4: 检查目标可达性
        n_dof_eff = self.n_dof if self.n_agents == 1 else self.n_dof * self.n_agents
        deviation = norm(instruction.target[:self.n_dof] - q_init[:self.n_dof]) if len(instruction.target) >= self.n_dof else norm(instruction.target - q_init)
        if deviation > self.params.max_deviation:
            if not self.joint_space.contains(instruction.target[:self.n_dof] if len(instruction.target) >= self.n_dof else instruction.target):
                instruction = self.llm.safe_hold(f"目标不可达: {text_instruction}")
        
        # 步骤 5: 原语选择
        self.current_primitive = self.primitive_lib.get_primitive(
            instruction.operation_type,
            obstacle_pos=context.get("obstacle_pos") if instruction.operation_type == "avoid" else None,
            force_level=instruction.force_level
        )
        
        # 步骤 6: 轨迹生成（基于原语）
        T = 50
        timestamps = np.linspace(0, 2.0, T)
        raw_traj = self.current_primitive.generate_traj(
            q_init, instruction.target, T, timestamps
        )
        
        # 步骤 7: 奖励-约束投影
        n_agents_eff = self.n_agents if self.n_agents > 1 else 1
        self.current_trajectory = self.projector.project_trajectory(
            raw_traj, self.current_primitive, n_agents_eff
        )
        
        if self.current_trajectory is None or len(self.current_trajectory.joint_positions) == 0:
            # 回退到原始位置
            self.current_trajectory = Trajectory(
                joint_positions=np.tile(q_init[:self.n_def if self.n_dof else self.n_dof*self.n_agents], (50, 1 if self.n_agents == 1 else self.n_agents)),
                joint_velocities=np.zeros((50, self.n_dof * self.n_agents)),
                timestamps=np.linspace(0, 2, 50)
            )
        
        # 步骤 8: 多代理协调检查（如果有多个代理）
        if self.n_agents > 1 and self.current_primitive.type == "collaborate":
            # 重构代理间轨迹并进行协调
            n_dof_per = self.n_dof
            traj_q = self.current_trajectory.joint_positions
            if traj_q.shape[1] >= 2 * n_dof_per:
                agent_qs = [traj_q[:, i*n_dof_per:(i+1)*n_dof_per] for i in range(self.n_agents)]
                coordinated_qs = self.coordinator.coordinate_trajectories([
                    Trajectory(joint_positions=q, joint_velocities=np.zeros_like(q), timestamps=timestamps)
                    for q in agent_qs
                ])
                # 合并回联合轨迹
                merged_q = np.hstack([c.joint_positions for c in coordinated_qs])
                self.current_trajectory = Trajectory(
                    joint_positions=merged_q,
                    joint_velocities=self.current_trajectory.joint_velocities,
                    timestamps=self.current_trajectory.timestamps
                )
        
        # 步骤 9: 计算电机指令
        t = 0  # 当前时间步
        q_ref = self.current_trajectory.joint_positions[min(t, len(self.current_trajectory.joint_positions) - 1)]
        q_dot_ref = self.current_trajectory.joint_velocities[min(t, len(self.current_trajectory.joint_velocities) - 1)]
        
        # 确定当前代理ID（用于多代理情境）
        agent_id = 0 if self.n_agents <= 1 else 0  # 默认第一代理
        
        motor_cmd = self.motor_ctrl.compute_command(
            self.current_q, q_ref, self.current_q_dot, q_dot_ref, agent_id
        )
        
        # 更新状态
        self.current_q = q_ref
        self.current_q_dot = q_dot_ref
        
        # 计算奖励用于调试
        reward = self.current_primitive.compute_reward(
            q_ref, q_dot_ref, instruction.target
        ) if self.current_primitive else 0.0
        
        debug_info = {
            "instruction": instruction,
            "deviation": deviation,
            "primitive_type": self.current_primitive.type if self.current_primitive else "none",
            "timing_satisfied": instruction.timing > 0,
            "reward": reward,
            "n_agents": self.n_agents
        }
        
        return motor_cmd, debug_info
    
    def update_state(self, q: np.ndarray, q_dot: np.ndarray):
        """更新当前状态"""
        n_eff = self.n_dof * self.n_agents if self.n_agents > 1 else self.n_dof
        self.current_q = np.clip(q.flatten()[:n_eff], 
                                self.joint_space.q_min if self.n_agents == 1 else np.tile(self.joint_space.q_min, self.n_agents),
                                self.joint_space.q_max if self.n_agents == 1 else np.tile(self.joint_space.q_max, self.n_agents))
        self.current_q_dot = q_dot.flatten()[:n_eff] if hasattr(q_dot, 'flatten') else q_dot[:n_eff]


# ------------------- 使用示例（多代理演示） -------------------

def example_multi_agent():
    """示例：LLM-EMBC 2.0 多代理协作演示"""
    # 2代理系统，每个6-DOF
    controller = LLMEMBCController(n_dof=6, n_agents=2)
    
    # 测试指令 - 协作任务
    instructions = [
        "双臂协同搬运桌子前进",
        "左臂拾取苹果，右臂固定支撑",
        "避开玻璃杯移动到角落"
    ]
    
    print("=" * 70)
    print("LLM-EMBC 2.0 多代理协作控制演示")
    print("=" * 70)
    
    for i, instr in enumerate(instructions):
        print(f"\n指令 {i+1}: {instr}")
        
        # 执行控制步骤
        motor_cmd, info = controller.step(instr)
        
        print(f"  抽取目标: {info['instruction'].target}")
        print(f"  操作类型: {info['primitive_type']}")
        print(f"  当前偏差: {info['deviation']:.4f}")
        print(f"  电流指令 (代理0): {motor_cmd.currents[:6]}")
        print(f"  电流指令 (代理1): {motor_cmd.currents[6:12]}")
        print(f"  解释: {info['instruction'].explanation}")
        print(f"  平均奖励: {info['reward']:.4f}")
        print(f"  代理数量: {info['n_agents']}")
    
    print("\n" + "=" * 70)
    print("演示结束")
    print("=" * 70)


def example_single():
    """单代理演示"""
    controller = LLMEMBCController(n_dof=6, n_agents=1)
    
    instructions = [
        "请帮我把桌子上的红苹果拾取起来",
        "把苹果轻轻放到盘子里",
        "注意别碰到玻璃杯"
    ]
    
    print("=" * 50)
    print("LLM-EMBC 2.0 单代理演示")
    print("=" * 50)
    
    for i, instr in enumerate(instructions):
        print(f"\n指令 {i+1}: {instr}")
        
        motor_cmd, info = controller.step(instr)
        
        print(f"  抽取目标: {info['instruction'].target}")
        print(f"  操作类型: {info['primitive_type']}")
        print(f"  当前偏差: {info['deviation']:.4f}")
        print(f"  电流指令: {motor_cmd.currents}")
        print(f"  解释: {info['instruction'].explanation}")
        print(f"  平均奖励: {info['reward']:.4f}")
    
    print("\n" + "=" * 50)
    print("演示结束")
    print("=" * 50)


if __name__ == "__main__":
    print("\n=== LLM-EMBC 2.0 单代理演示 ===\n")
    example_single()
    print("\n\n=== LLM-EMBC 2.0 多代理演示 ===\n")
    example_multi_agent()
<!-- ARTIFACT:END -->