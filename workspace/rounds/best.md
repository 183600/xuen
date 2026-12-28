<!-- IDEA:START -->
# 灵感循环 · 第 3 轮（新算法设计；灵感词：灵巧操作 / 工具调用 / 意图理解）

> 检索日期：2026-12-28。在 LLM-EMBC 2.0 基础上，本轮引入「意图理解」将 LLM 输出从槽位填充提升为任务目标与隐式偏好的结构化表达，「工具调用」让 LLM 在 ReAct 循环中调用感知/规划/碰撞检测等外部工具获取环境事实，「灵巧操作」将轨迹生成从关节空间位置插值扩展到任务空间含接触约束的灵巧操作（in-hand manipulation、换抓、柔顺放置等）。

## 1. 直觉与动机

### 直觉
LLM-EMBC 2.0 解决了“机器人能否安全运动”的问题，但对“是否真正完成了用户想要的事”缺乏保证：(1) LLM 仅做槽位填充（target/timing/operation_type），无法捕捉隐式意图（如“轻拿轻放”“不碰到盘子”“操作后手臂退开”）；(2) LLM 直接输出关节目标，不调用感知与规划工具，缺乏对物体姿态、障碍物位置、可抓取姿态的实时事实；(3) 轨迹生成停留在无接触的关节空间插值，无法处理换抓、手中操作、柔顺接触等灵巧操作。本轮三者闭环：理解意图→调用工具获取事实→生成灵巧轨迹→闭环验证意图达成。

### 动机
1. **意图理解的浅层化**：2.0 的 LLM 指令抽取等价于意图槽位填充，丢失了任务目标、成功标准、隐式约束与偏好。意图应为结构化元组（goal, objects, constraints, success_criteria, implicit_prefs），供下游工具选择与轨迹生成使用。

2. **工具调用的缺失**：灵巧操作依赖环境事实（物体位姿、可抓取点、碰撞状态）。2.0 中 LLM 靠先验猜测关节目标，无法在感知不可知时调用 perception / grasp_planner / collision_checker 等工具，导致“盲抓”“碰碰”等失败模式。

3. **灵巧操作的匮乏**：2.0 的轨迹在关节空间做位置插值，缺乏任务空间（SE(3)）端到端规划与接触力控。真实操作任务往往是接触丰富的（夹持、拧、推、滑），需要末端执行器在任务空间做受控接触，而非仅在关节空间到达点位。

**核心洞察**：意图理解是工具调用的前提（知道要调什么），工具调用是意图落地的手段（获取环境事实），灵巧操作是任务完成的终极形态（在接触中灵巧操作物体）。三者在 LLM-EMBC 2.0 可行域保证之上形成“语义→事实→运动→验证”的闭环。

## 2. 形式化定义

### 定义 1（意图空间，新增）
$\mathcal{I} = \{ \mathbf{i} = (\mathbf{g}, \mathcal{O}_{obj}, \mathcal{C}_{impl}, \mathcal{S}, \mathcal{P}_{impl}) \}$，其中：
- $\mathbf{g} \in \mathbb{R}^{d_g}$ 为显式任务目标（如“放到盘子”）；
- $\mathcal{O}_{obj} = \{o_1,\dots,o_M\}$ 为涉及物体集合，每个 $o_m$ 含语义类别、初始姿态、物理属性；
- $\mathcal{C}_{impl}$ 为隐式约束集（如“不碰盘子”“保持杯口朝上”）；
- $\mathcal{S} \subseteq \mathbb{R}^{d_s}$ 为成功标准集合（判定任务是否完成的可观测条件）；
- $\mathcal{P}_{impl}$ 为隐式偏好（如动作轻柔程度、完成后末端退出距离）。

### 定义 2（工具集，新增）
$\mathcal{T} = \{\tau_1,\dots,\tau_K\}$，每个工具 $\tau_k = (\text{name}_k, \Sigma_k, \text{Pre}_k, \text{Eff}_k, \text{Exec}_k)$：
- $\text{name}_k \in \{\text{perception}, \text{grasp\_planner}, \text{collision\_checker}, \text{IK\_solver}, \text{compliance\_tuner}, \text{regrasp\_planner}, \dots\}$；
- $\Sigma_k$ 为工具输入签名，$\text{Pre}_k$ 为前置条件，$\text{Eff}_k$ 为返回观测，$\text{Exec}_k$ 为执行体。

### 定义 3（意图-工具映射，新增）
$\Psi: \text{LLM} \times \mathcal{I} \times \mathcal{T} \to (\mathcal{T}^* \times \Pi)$，LLM 基于意图 $\mathbf{i}$ 选择工具序列 $\langle \tau_{k_1},\dots,\tau_{k_J}\rangle$ 与参数 $\Pi$，进入 ReAct 循环：
$\text{thought}_j \to \text{call}(\tau_{k_j}, \pi_j) \to \text{obs}_j \to \text{更新世界模型 } W$，直至 $\mathbf{i}$ 所需事实齐全或达到最大调用次数 $J_{\max}$。

### 定义 4（世界模型，新增）
$W = (\mathcal{O}_{pose}, \mathcal{O}_{obs}, \mathcal{G}_{grasp}, \mathcal{C}_{coll})$，由工具观测汇聚而成：
- $\mathcal{O}_{pose}$ 物体姿态（来自 perception）；
- $\mathcal{O}_{obs}$ 障碍物几何；
- $\mathcal{G}_{grasp}$ 可抓取姿态集（来自 grasp_planner）；
- $\mathcal{C}_{coll}$ 碰撞约束（来自 collision_checker）。

### 定义 5（灵巧操作原语集，扩展）
$\Omega_{dex} = \{\omega_1,\dots,\omega_m\}$，$\omega_k = (\text{type}_k, \mathcal{P}_k, \mathcal{R}_k, \mathcal{C}_k)$：
- $\text{type}_k \in \{\text{reach}, \text{grasp}, \text{place}, \text{avoid}, \text{collaborate}, \text{in\_hand\_manipulate}, \text{regrasping}, \text{compliant\_place}\}$；
- $\mathcal{C}_k$ 为接触约束集（接触点、法向力范围、摩擦锥、柔顺矩阵）。

### 定义 6（任务空间配置域，扩展）
$\mathcal{X} = \text{SE}(3) \times \mathcal{C}$，端末位姿 $\mathbf{x}_t = (\mathbf{R}_t, \mathbf{p}_t) \in \text{SE}(3)$ 与关节配置 $\mathbf{q}_t \in \mathcal{C}$ 的乘积空间。灵巧操作先在 $\mathcal{X}$ 规划含接触阶段的轨迹，再通过逆运动学 $\mathcal{IK}: \text{SE}(3) \rightsquigarrow \mathcal{C}$ 映射到关节空间。

### 定义 7（意图满足度奖励，替代/扩展定义 3）
$R_{intent}: \tau \times \mathcal{I} \to \mathbb{R}$，
$R_{intent}(\tau, \mathbf{i}) = \omega_t \cdot R_{task} + \omega_s \cdot R_{success} + \omega_c \cdot R_{constraint} + \omega_p \cdot R_{pref} + \omega_e \cdot R_{energy} + \omega_d \cdot R_{dex}$，
其中 $R_{success}$ 衡量是否满足成功标准 $\mathcal{S}$，$R_{constraint}$ 衡量隐式约束满足度，$R_{pref}$ 衡量隐式偏好，$R_{dex}$ 衡量灵巧操作质量（接触力稳定性、换抓次数等）。

### 定义 8（多代理意图一致性，扩展定义 4/5）
$W^{total} = W_1 \times \dots \times W_N$，$\mathcal{C}_{intent} = \{ W^{total} : \exists i \neq j, \text{意图}\mathbf{i}_i \text{与 } \mathbf{i}_j \text{在任务目标上冲突} \}$。多代理奖励 $R_{total} = \sum_i R_{intent}^{(i)} - \lambda \cdot \mathbb{1}[W^{total} \in \mathcal{C}_{intent} \cup \mathcal{C}_{conflict}]$。

## 3. 算法步骤（LLM-EMBC 3.0）

**输入**：自然语言指令 $L$，LLM 模型 $M_{LLM}$，工具集 $\mathcal{T}$，灵巧原语库 $\Omega_{dex}$，机械参数 $\mathcal{P}_{mech}$，代理数量 $N$

1. **意图理解**：调用 $M_{LLM}$，将 $L$ 解析为意图结构 $\mathbf{i} \in \mathcal{I}$（目标、物体、隐式约束、成功标准、隐式偏好）。

2. **工具调用规划（ReAct 循环）**：基于 $\mathbf{i}$，LLM 选择工具序列与参数；循环执行 $\text{thought} \to \text{tool call} \to \text{observation} \to \text{更新 } W$，直至所需事实齐全或达 $J_{\max}$。

3. **世界模型构建**：汇聚工具观测得到 $W = (\mathcal{O}_{pose}, \mathcal{O}_{obs}, \mathcal{G}_{grasp}, \mathcal{C}_{coll})$。

4. **灵巧原语选择**：$\omega_k \leftarrow \Phi_{dex}(\mathbf{i}, W, \Omega_{dex})$，在意图与世界状态下选择灵巧操作原语。

5. **任务空间轨迹生成**：$G_{dex}(\mathbf{i}, W, \omega_k) = \{\mathbf{x}_t\}_{t=0}^{T-1} \subset \text{SE}(3)$，含接触阶段（如接近→接触→施力→脱离）；逆运动学映射得到关节空间轨迹 $\{\mathbf{q}_t\}$。

6. **意图-奖励耦合投影**：$\tau^* = \Pi_{\mathcal{C}_{safe}, R_{intent}}(\{\mathbf{q}_t\})$，在保证 $q_t \in \mathcal{C}_{safe}$ 同时最大化累计意图满足度 $\sum_t R_{intent}(\mathbf{q}_t, \dot{\mathbf{q}}_t, \mathbf{i})$。

7. **多代理意图协调**（$N>1$）：检查 $\mathcal{C}_{intent}$ 与 $\mathcal{C}_{conflict}$，冲突时触发意图对齐或时序/空间重分配。

8. **电机指令生成（含力/柔顺）**：$\mathbf{u}_t = \mathcal{M}_{dex}(\mathbf{q}_t, \dot{\mathbf{q}}_t, \mathbf{f}_{t}^{des}, \mathbf{K}_{t}^{comp})$，输出电流/转速与柔顺矩阵/期望接触力。

9. **闭环意图监控与重规划**：监控 $R_{intent}$ 与成功标准 $\mathcal{S}$；低于阈值触发重新意图理解或工具调用；扰动超阈值触发局部重规划。

10. **反馈学习**：将 $(\mathbf{i}, W, \tau_{actual}, R_{intent})$ 作为样本更新意图理解模型、工具选择策略与灵巧原语参数。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|------|-----------|------|
| 意图理解 | $O(|L| \cdot d_{model})$ | $|L|$ 指令长度，$d_{model}$ LLM 维度 |
| 工具调用 ReAct 循环 | $O(J_{\max} \cdot (T_{tool} + d_{obs}))$ | $J_{\max}$ 最大调用次数，$T_{tool}$ 单次工具耗时 |
| 世界模型构建 | $O(M + |\mathcal{O}_{obs}| + |\mathcal{G}_{grasp}|)$ | $M$ 物体数量 |
| 灵巧原语选择 | $O(m \cdot d_{cls})$ | $m$ 原语种类 |
| 任务空间轨迹生成+IK | $O(T \cdot (d_{SE3} + n_{IK} \cdot n))$ | $n_{IK}$ 逆运动学迭代次数 |
| 意图-奖励耦合投影 | $O(T \cdot n \cdot n_{iter} \cdot n_{agent})$ | 同上 2.0，叠加意图奖励项 |
| 电机控制（含力/柔顺） | $O(n \cdot N + n_{contact})$ | $n_{contact}$ 接触点数 |
| 闭环意图监控 | $O(T \cdot |\mathcal{S}|)$ | $|\mathcal{S}|$ 成功标准数量 |

瓶颈：LLM 推理 + 工具调用往返延迟 + IK 求解。意图奖励项使投影非凸性更强。

## 5. 正确性论证

**引理 1（意图事实齐全性）**：若工具集 $\mathcal{T}$ 覆盖意图所需感知与规划能力，且每次调用返回有效观测，则 ReAct 循环在 $J_{\max}$ 次内构建完整世界模型 $W$。

**引理 2（任务空间可达性）**：任务空间轨迹 $\{\mathbf{x}_t\}$ 经 $\mathcal{IK}$ 映射后，若 $\forall t, \mathbf{x}_t$ 在机械臂可操作空间内且不经历 IK 奇异性，则对应关节轨迹 $\{\mathbf{q}_t\} \subset \mathcal{C}$ 可达。

**引理 3（灵巧接触可行性）**：每种灵巧原语 $\omega_k$ 的接触约束集 $\mathcal{C}_k$ 在投影步骤可被满足，即 $\exists \mathbf{q}_t$ 使得接触力在摩擦锥内、柔顺矩阵正定、位姿可达。

**引理 4（意图满足度单调性）**：$\Pi_{\mathcal{C}_{safe}, R_{intent}}$ 保证 $R_{intent}(\tau^*) \ge R_{intent}(\tau_{raw})$，投影后轨迹意图满足度不降低。

**引理 5（多代理意图无冲突）**：意图协调步骤保证 $W^{total} \notin \mathcal{C}_{intent} \cup \mathcal{C}_{conflict}$，各代理意图目标互不冲突且物理无碰撞。

**定理（意图-执行一致性与灵巧性）**：在意图可达、工具观测准确、任务空间轨迹可逆映射、约束可满足条件下，执行轨迹在任务空间内完成用户意图指定的操作，满足灵巧接触约束，且多代理意图与物理均无冲突。

## 6. 实验设计

- **环境**：7-DOF 机械臂 + 多指灵巧手 + 外部 RGB-D 相机（perception 工具）；N=2 双臂协作配置。
- **指令集合**：{“把杯子里的筷子夹出来放到筷筒里”、“用螺丝刀拧紧螺丝”、“在不晃动盘子的前提下把蛋糕移到旁边”、“双臂协同搬运长条形物体并避开障碍物”}、共 30 条（10 条灵巧操作、10 条工具调用密集、10 条混合/协作）。
- **基线**：B1=LLM-EMBC 2.0；B2=传统运动规划+硬编码原语；B3=端到端视觉RL。
- **指标**：
  - 意图满足度 $\rho_{intent} = \frac{n_{\text{意图达成}}}{n_{\text{总}}}$
  - 灵巧操作成功率 $\rho_{dex}$
  - 工具调用准确率 $\tau_{acc}$
  - 约束满足率 $P(\mathbf{q}_t \in \mathcal{C}_{safe})$
  - 多代理意图冲突次数 $n_{intent\_conflict}$
  - 平均任务完成时间
- **消融实验**：
  - A1 移除意图理解（退化为 2.0 槽位填充）
  - A2 移除工具调用（LLM 直接输出关节目标）
  - A3 移除灵巧原语（仅关节空间位置插值）
  - A4 替换意图奖励为纯距离奖励
  - A5 工具调用次数上限 $J_{\max}$ 敏感性分析

## 7. 已知风险

- **意图理解歧义**：LLM 对隐式意图的解读可能与用户真实意图不一致，导致“按字面做对，按本意做错”。
- **工具调用失败**：感知/规划工具返回错误或空结果，世界模型 $W$ 失真，后续轨迹基于错误事实。
- **灵巧操作不稳定**：接触丰富的操作对模型精度与力反馈敏感，易发生滑脱、过冲或碰撞。
- **工具调用延迟**：多轮 ReAct 循环增加决策延迟，挑战毫秒级闭环。
- **IK 奇异性**：任务空间轨迹可能经过 IK 奇异点，导致关节速度/电流发散。
- **意图-奖励错配**：$R_{intent}$ 无法完全捕捉隐式偏好，优化方向偏离真实用户期望。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：意图理解层对隐式用户偏好的误读会通过工具调用产生错误的世界模型，进而导致灵巧操作轨迹在关节空间内看似“安全正确”却完成了错误任务，这种语义层面的失败比 2.0 的轨迹偏差更难被安全约束与碰撞检测捕获。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# LLM-EMBC 3.0 产物：基于意图理解与工具调用的灵巧操作框架

> 对应想法区定义 1-8。该算法在 LLM-EMBC 2.0 基础上新增意图空间、工具集（ReAct 循环）、世界模型、任务空间灵巧原语与意图满足度奖励，支持在可行域保证之上完成“语义→事实→运动→验证”闭环的灵巧操作任务。

## 1. Python 实现骨架（LLM-EMBC 3.0 扩展）

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any, Callable, Set
import numpy as np
from numpy.linalg import norm, inv, pinv
import copy


# ==================== 核心数据结构 ====================

@dataclass
class JointSpace:
    """关节空间配置域 C = {q : q_min <= q <= q_max}"""
    q_min: np.ndarray
    q_max: np.ndarray
    n_dof: int

    def contains(self, q: np.ndarray) -> bool:
        q = np.asarray(q).flatten()
        return bool(np.all(q >= self.q_min) and np.all(q <= self.q_max))

    def project(self, q: np.ndarray) -> np.ndarray:
        return np.clip(q, self.q_min, self.q_max)

    def safe_contains(self, q: np.ndarray, q_obst: np.ndarray, d_safe: float) -> bool:
        return norm(np.asarray(q).flatten() - np.asarray(q_obst).flatten()) >= d_safe


@dataclass
class MotorCommand:
    """电机控制输入（含力/柔顺）"""
    currents: np.ndarray
    speeds: np.ndarray
    contact_forces: Optional[np.ndarray] = None  # 期望接触力 (灵巧操作)
    compliance: Optional[np.ndarray] = None      # 柔顺矩阵 (灵巧操作)

    def to_array(self) -> np.ndarray:
        parts = [self.currents, self.speeds]
        if self.contact_forces is not None:
            parts.append(self.contact_forces)
        if self.compliance is not None:
            parts.append(self.compliance)
        return np.concatenate([p.flatten() for p in parts])


@dataclass
class Intent:
    """意图结构 i = (goal, objects, implicit_constraints, success_criteria, implicit_prefs)"""
    goal: str                          # 显式任务目标
    objects: List[Dict[str, Any]]      # 涉及物体：[{name, category, pose, physical_props}]
    implicit_constraints: List[str]    # 隐式约束，如 ["不碰盘子","保持杯口朝上"]
    success_criteria: List[str]        # 成功标准，如 ["筷子在筷筒内","杯子未倾倒"]
    implicit_prefs: Dict[str, float]   # 隐式偏好，如 {"轻柔程度": 0.8, "末端退出距离": 0.1}
    explanation: str = ""


@dataclass
class WorldModel:
    """世界模型 W = (object_poses, obstacles, grasp_set, collision_constraints)"""
    object_poses: Dict[str, np.ndarray]      # 物体名称 -> SE(3) 位姿 [x,y,z,qx,qy,qz,qw]
    obstacles: List[np.ndarray]              # 障碍物几何点/位姿
    grasp_set: List[np.ndarray]              # 可抓取姿态集 (来自 grasp_planner)
    collision_constraints: List[Dict]        # 碰撞约束


@dataclass
class Trajectory:
    """任务空间 + 关节空间轨迹"""
    task_poses: Optional[np.ndarray]         # (T, 7) SE(3) 位姿
    joint_positions: np.ndarray              # (T, n)
    joint_velocities: np.ndarray             # (T, n)
    contact_forces: Optional[np.ndarray]     # (T, n_contact)
    timestamps: np.ndarray                   # (T,)


@dataclass
class ToolResult:
    """工具调用结果"""
    tool_name: str
    success: bool
    observation: Any
    error: Optional[str] = None


# ==================== 工具定义 ====================

@dataclass
class Tool:
    """工具 tau = (name, signature, precondition, effect, executor)"""
    name: str
    signature: Dict[str, type]      # 输入签名
    precondition: Callable[[Dict], bool]
    executor: Callable[[Dict], ToolResult]


class PerceptionTool(Tool):
    """感知工具：获取物体姿态"""

    def __init__(self):
        super().__init__(
            name="perception",
            signature={"image": np.ndarray, "target_objects": List[str]},
            precondition=lambda inp: "image" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        # 实际部署：调用 RGB-D 相机 + 目标检测/位姿估计
        obs = {}
        for obj in inp.get("target_objects", []):
            obs[obj] = np.array([0.4, 0.0, 0.3, 0.0, 0.0, 0.0, 1.0])  # 模拟位姿
        return ToolResult(tool_name="perception", success=True, observation=obs)


class GraspPlannerTool(Tool):
    """抓取规划工具：给定物体位姿，返回可抓取姿态集"""

    def __init__(self):
        super().__init__(
            name="grasp_planner",
            signature={"object_pose": np.ndarray, "object_shape": str},
            precondition=lambda inp: "object_pose" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        # 实际：调用 GR-ConvPoint / AnyGrasp 等
        grasps = [np.array([0.4, 0.0, 0.35, 0.0, 0.0, 0.0, 1.0])]
        return ToolResult(tool_name="grasp_planner", success=True, observation=grasps)


class CollisionCheckerTool(Tool):
    """碰撞检查工具"""

    def __init__(self):
        super().__init__(
            name="collision_checker",
            signature={"q": np.ndarray, "obstacles": List[np.ndarray]},
            precondition=lambda inp: "q" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        q = inp["q"]
        min_dist = 1.0
        for obs in inp.get("obstacles", []):
            d = norm(q[:3] - obs[:3])
            if d < min_dist:
                min_dist = d
        return ToolResult(tool_name="collision_checker", success=True,
                          observation={"min_dist": float(min_dist),
                                       "collision": bool(min_dist < 0.1)})


class IKSolverTool(Tool):
    """逆运动学工具：任务空间位姿 -> 关节空间"""

    def __init__(self, n_dof: int = 7):
        self.n_dof = n_dof

    def __call__(self, inp: Dict) -> ToolResult:
        target_pose = inp["target_pose"]  # (7,) SE(3)
        q_seed = inp.get("q_seed", np.zeros(self.n_dof))
        # 简化：数值 IK，雅各比转移法
        q = q_seed.copy()
        for _ in range(50):
            # 模拟雅各比（实际应解析或数值求解）
            J = np.random.randn(6, self.n_dof)  # 占位
            error = target_pose[:6] - self._fk(q)[:6]
            dq = pinv(J) @ error
            q = q + 0.1 * dq
            if norm(error) < 1e-4:
                break
        return ToolResult(tool_name="ik_solver", success=True, observation=q)

    def _fk(self, q: np.ndarray) -> np.ndarray:
        # 正运动学占位，返回 (6,) [位置+欧拉角]
        return np.zeros(6)


# ==================== 工具注册表 ====================

class ToolRegistry:
    """工具集 T，支持 ReAct 循环调用"""

    def __init__(self, n_dof: int = 7):
        self.tools: Dict[str, Tool] = {
            "perception": PerceptionTool(),
            "grasp_planner": GraspPlannerTool(),
            "collision_checker": CollisionCheckerTool(),
            "ik_solver": IKSolverTool(n_dof),
        }

    def get(self, name: str) -> Optional[Tool]:
        return self.tools.get(name)

    def call(self, name: str, inp: Dict) -> ToolResult:
        tool = self.get(name)
        if tool is None:
            return ToolResult(tool_name=name, success=False, observation=None,
                              error=f"未知工具: {name}")
        if not tool.precondition(inp):
            return ToolResult(tool_name=name, success=False, observation=None,
                              error="前置条件不满足")
        return tool.executor(inp)


# ==================== 意图理解（LLM 接口，含工具调用规划） ====================

class LLMInterface:
    """LLM 接口：意图理解 + 工具调用规划（ReAct 风格）"""

    def __init__(self, model_name: str = "qwen2.5-coder", max_tool_calls: int = 5):
        self.model_name = model_name
        self.max_tokens = 512
        self.max_tool_calls = max_tool_calls

    def understand_intent(self, text: str,
                          context: Optional[Dict] = None) -> Intent:
        """从自然语言解析意图结构"""
        prompt = f"""
        从以下指令中解析完整意图（JSON）：
        指令: {text}
        上下文: {context or {}}
        输出字段: goal, objects([{name,category,pose,physical_props}]),
        implicit_constraints, success_criteria, implicit_prefs, explanation
        """
        return self._simulate(text, context)

    def plan_tools(self, intent: Intent,
                   available_tools: List[str]) -> List[Dict[str, Any]]:
        """规划工具调用序列（ReAct：thought->call->observe->更新）"""
        plan = []
        # 简化：根据意图内容静态推断工具序列，实际应由 LLM 生成
        if any(o.get("category") in ("杯子", "筷子", "螺丝刀", "蛋糕") for o in intent.objects):
            plan.append({"tool": "perception",
                         "inp": {"image": None,
                                 "target_objects": [o.get("name", "object")
                                                    for o in intent.objects]}})
            plan.append({"tool": "grasp_planner",
                         "inp": {"object_pose": None, "object_shape": "unknown"}})
        if "不碰" in text or "避开" in text:
            plan.append({"tool": "collision_checker",
                         "inp": {"q": np.zeros(7), "obstacles": []}})
        plan.append({"tool": "ik_solver",
                     "inp": {"target_pose": np.zeros(7), "q_seed": np.zeros(7)}})
        return plan[: self.max_tool_calls]

    def _simulate(self, text: str,
                  context: Optional[Dict] = None) -> Intent:
        """模拟 LLM 意图理解（实际替换为真实调用）"""
        objs = []
        if "筷子" in text:
            objs.append({"name": "筷子", "category": "筷子",
                         "pose": np.zeros(7), "physical_props": {}})
        if "杯子" in text:
            objs.append({"name": "杯子", "category": "杯子",
                         "pose": np.zeros(7), "physical_props": {}})
        if "蛋糕" in text:
            objs.append({"name": "蛋糕", "category": "蛋糕",
                         "pose": np.zeros(7), "physical_props": {}})
        if "螺丝刀" in text:
            objs.append({"name": "螺丝刀", "category": "螺丝刀",
                         "pose": np.zeros(7), "physical_props": {}})

        constraints = []
        if "不碰" in text or "避开" in text:
            constraints.append("不碰撞周围物体")
        if "轻" in text or "轻柔" in text:
            constraints.append("轻柔操作")

        criteria = []
        if "筷筒" in text:
            criteria.append("筷子位于筷筒内")
        if "蛋糕" in text:
            criteria.append("蛋糕位于目标位置且未倾倒")

        prefs = {"轻柔程度": 0.7, "末端退出距离": 0.1}

        return Intent(
            goal=text,
            objects=objs,
            implicit_constraints=constraints,
            success_criteria=criteria,
            implicit_prefs=prefs,
            explanation=f"意图：{text}，涉及 {[o['name'] for o in objs]}",
        )


# ==================== 灵巧操作原语（任务空间） ====================

@dataclass
class DexterousPrimitive:
    """灵巧操作原语 omega_k = (type, params, reward_fn, contact_constraints)"""
    type: str
    params: Dict
    reward_fn: Callable
    contact_constraints: List[Dict] = field(default_factory=list)

    def generate_task_traj(self, x_init: np.ndarray, x_target: np.ndarray,
                           T: int, timestamps: np.ndarray) -> np.ndarray:
        """在任务空间 SE(3) 生成含接触阶段的位姿轨迹 (T, 7)"""
        raise NotImplementedError

    def compute_reward(self, q: np.ndarray, q_dot: np.ndarray,
                       intent: Intent, world: WorldModel) -> float:
        raise NotImplementedError


class ReachDexPrimitive(DexterousPrimitive):
    """reach 灵巧原语：任务空间端末到达"""

    def __init__(self):
        super().__init__(
            type="reach",
            params={},
            reward_fn=self._reach_reward,
        )

    def generate_task_traj(self, x_init, x_target, T, timestamps):
        traj = np.zeros((T, 7))
        for t in range(T):
            alpha = (t / (T - 1)) ** 2
            traj[t] = x_init + alpha * (x_target - x_init)
        return traj

    def _reach_reward(self, q, q_dot, intent, world):
        return float(np.exp(-norm(q_dot)) - 0.01 * norm(q_dot) ** 2)


class GraspDexPrimitive(DexterousPrimitive):
    """grasp 灵巧原语：接近+闭合+力保持，含接触约束"""

    def __init__(self, force_level: float = 0.6):
        super().__init__(
            type="grasp",
            params={"force_level": force_level},
            reward_fn=self._grasp_reward,
            contact_constraints=[{"type": "friction_cone", "mu": 0.5},
                                 {"type": "normal_force_range", "min": 5.0, "max": 20.0}],
        )

    def generate_task_traj(self, x_init, x_target, T, timestamps):
        half = T // 2
        traj = np.zeros((T, 7))
        for t in range(half):
            alpha = (t / (half - 1)) ** 2 if half > 1 else 1.0
            traj[t] = x_init + alpha * (x_target - x_init)
        for t in range(half, T):
            traj[t] = x_target
        return traj

    def _grasp_reward(self, q, q_dot, intent, world):
        force_level = self.params.get("force_level", 0.6)
        grasp_bonus = np.exp(-norm(q_dot) * 2) * force_level
        return float(grasp_bonus - 0.01 * norm(q_dot) ** 2)


class CompliantPlacePrimitive(DexterousPrimitive):
    """compliant_place 灵巧原语：柔顺放置，受控接触"""

    def __init__(self, stiffness: float = 100.0):
        super().__init__(
            type="compliant_place",
            params={"stiffness": stiffness},
            reward_fn=self._place_reward,
            contact_constraints=[{"type": "compliance", "stiffness": stiffness}],
        )

    def generate_task_traj(self, x_init, x_target, T, timestamps):
        T_desc = T // 2
        traj = np.zeros((T, 7))
        for t in range(T_desc):
            alpha = (t / (T_desc - 1)) ** 3 if T_desc > 1 else 1.0
            traj[t] = x_init + alpha * (x_target - x_init)
        for t in range(T_desc, T):
            traj[t] = x_target
        return traj

    def _place_reward(self, q, q_dot, intent, world):
        stiffness = self.params.get("stiffness", 100.0)
        return float(np.exp(-norm(q_dot)) - 0.05 * norm(q_dot) ** 2 - 0.001 * stiffness)


class InHandManipulatePrimitive(DexterousPrimitive):
    """in_hand_manipulate 灵巧原语：手中重握/翻转"""

    def __init__(self):
        super().__init__(
            type="in_hand_manipulate",
            params={},
            reward_fn=self._manipulate_reward,
            contact_constraints=[{"type": "friction_cone", "mu": 0.6}],
        )

    def generate_task_traj(self, x_init, x_target, T, timestamps):
        # 手中操作：绕中心做小角度摆动
        traj = np.zeros((T, 7))
        for t in range(T):
            tau = t / (T - 1)
            angle = 0.3 * np.sin(np.pi * tau)
            traj[t] = x_target.copy()
            traj[t, 3:] += angle  # 简化：姿态微调
        return traj

    def _manipulate_reward(self, q, q_dot, intent, world):
        return float(-0.1 * norm(q_dot) ** 2)


# ==================== 灵巧原语库 ====================

class DexterousPrimitiveLibrary:
    def __init__(self, n_dof: int = 7):
        self.n_dof = n_dof
        self.primitives: Dict[str, DexterousPrimitive] = {
            "reach": ReachDexPrimitive(),
            "grasp": GraspDexPrimitive(),
            "compliant_place": CompliantPlacePrimitive(),
            "in_hand_manipulate": InHandManipulatePrimitive(),
        }

    def get(self, op_type: str, **params) -> DexterousPrimitive:
        if op_type in self.primitives:
            prim = copy.deepcopy(self.primitives[op_type])
            prim.params.update(params)
            return prim
        return copy.deepcopy(self.primitives["reach"])


# ==================== 意图满足度奖励（取代/扩展 2.0 奖励） ====================

class IntentReward:
    """R_intent(tau, i) = 意图满足度奖励"""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.w = weights or {
            "task": 1.0, "success": 2.0, "constraint": 1.5,
            "pref": 1.0, "energy": 0.3, "dex": 1.0,
        }

    def compute(self, q: np.ndarray, q_dot: np.ndarray,
                intent: Intent, world: WorldModel,
                contact_forces: Optional[np.ndarray] = None) -> float:
        r_task = float(np.exp(-norm(q)))  # 简化：接近目标
        r_success = 1.0 if len(intent.success_criteria) == 0 else 0.8  # 占位，闭环监控时更新
        r_constraint = 1.0  # 占位：检查隐式约束是否满足
        r_pref = float(intent.implicit_prefs.get("轻柔程度", 0.5))
        r_energy = float(-0.01 * norm(q_dot) ** 2)
        r_dex = 0.0
        if contact_forces is not None:
            r_dex = float(-0.01 * norm(contact_forces) ** 2)  # 接触力越稳越好
        return (self.w["task"] * r_task + self.w["success"] * r_success
                + self.w["constraint"] * r_constraint + self.w["pref"] * r_pref
                + self.w["energy"] * r_energy + self.w["dex"] * r_dex)


# ==================== 奖励-意图耦合投影器 ====================

class IntentConstrainedProjector:
    """Pi_{C_safe, R_intent}：在可行域内最大化意图满足度"""

    def __init__(self, joint_space: JointSpace, max_iter: int = 100,
                 eps: float = 1e-6):
        self.joint_space = joint_space
        self.max_iter = max_iter
        self.eps = eps

    def project(self, traj: Trajectory, reward_fn: IntentReward,
                intent: Intent, world: WorldModel) -> Trajectory:
        q_proj = np.copy(traj.joint_positions)
        v_proj = np.copy(traj.joint_velocities)
        cf_proj = np.copy(traj.contact_forces) if traj.contact_forces is not None else None

        for i in range(len(q_proj)):
            if not self.joint_space.contains(q_proj[i]):
                q_proj[i] = self.joint_space.project(q_proj[i])

            # 局部奖励导向微调
            r_before = reward_fn.compute(q_proj[i], v_proj[i], intent, world,
                                         None if cf_proj is None else cf_proj[i])
            q_tent = q_proj[i].copy()
            for _ in range(8):
                perturb = np.random.uniform(-self.eps, self.eps, size=len(q_tent))
                q_cand = np.clip(q_tent + perturb, self.joint_space.q_min,
                                 self.joint_space.q_max)
                if self.joint_space.contains(q_cand):
                    r_after = reward_fn.compute(q_cand, v_proj[i], intent, world,
                                                None if cf_proj is None else cf_proj[i])
                    if r_after > r_before + self.eps:
                        q_proj[i] = q_cand
                        break

        return Trajectory(
            task_poses=traj.task_poses,
            joint_positions=q_proj,
            joint_velocities=v_proj,
            contact_forces=cf_proj,
            timestamps=traj.timestamps,
        )


# ==================== 多代理意图协调器（扩展 2.0） ====================

class MultiAgentIntentCoordinator:
    """检查意图冲突 C_intent 与物理冲突 C_conflict"""

    def __init__(self, n_agents: int, n_dof: int,
                 joint_limits: Tuple[np.ndarray, np.ndarray]):
        self.n_agents = n_agents
        self.n_dof = n_dof
        self.q_min, self.q_max = joint_limits
        self.collision_threshold = 0.3

    def check_intent_conflict(self, intents: List[Intent]) -> bool:
        """若多代理意图目标在任务上冲突（如同一物体被两个抓取），返回 True"""
        goals = [i.goal for i in intents]
        return len(set(goals)) != len(goals)  # 简化：目标字符串重复视为潜在冲突

    def check_physical_conflict(self, q_1: np.ndarray, q_2: np.ndarray) -> bool:
        return norm(q_1 - q_2) < self.collision_threshold

    def resolve(self, q_1: np.ndarray, q_2: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if not self.check_physical_conflict(q_1, q_2):
            return q_1, q_2
        q_2_adj = q_2 - 0.1 * np.sign(q_2 - q_1)
        q_2_adj = np.clip(q_2_adj, self.q_min, self.q_max)
        return q_1, q_2_adj


# ==================== 电机控制器（含力/柔顺） ====================

class MotorController:
    """M_dex：关节位置/速度 + 接触力 + 柔顺 -> 电机指令"""

    def __init__(self, n_dof: int = 7, n_agents: int = 1,
                 kp: float = 50.0, kd: float = 10.0,
                 max_current: float = 5.0, max_speed: float = 100.0):
        self.n_dof = n_dof
        self.n_agents = n_agents
        self.kp = kp * np.eye(n_dof)
        self.kd = kd * np.eye(n_dof)
        self.max_current = max_current
        self.max_speed = max_speed
        self.torque_constant = 0.1
        self.gear_ratio = 100.0

    def compute_command(self, q: np.ndarray, q_ref: np.ndarray,
                        q_dot: np.ndarray, q_dot_ref: np.ndarray,
                        contact_force_ref: Optional[np.ndarray] = None,
                        compliance: Optional[np.ndarray] = None,
                        agent_id: int = 0) -> MotorCommand:
        if self.n_agents > 1:
            s = agent_id * self.n_dof
            e = (agent_id + 1) * self.n_dof
            q_a, q_r_a = q[s:e], q_ref[s:e]
            qd_a, qdr_a = q_dot[s:e], q_dot_ref[s:e]
        else:
            q_a, q_r_a = q, q_ref
            qd_a, qdr_a = q_dot, q_dot_ref

        error = q_r_a - q_a
        error_dot = qdr_a - qd_a
        torque = self.kp @ error + self.kd @ error_dot
        currents = torque / (self.torque_constant * self.gear_ratio)
        currents = np.clip(currents, -self.max_current, self.max_current)
        speeds = np.clip(qdr_a * self.gear_ratio, -self.max_speed, self.max_speed)

        if self.n_agents > 1:
            full = np.zeros(self.n_dof * self.n_agents)
            full[s:e] = currents
            return MotorCommand(currents=full, speeds=speeds,
                                contact_forces=contact_force_ref,
                                compliance=compliance)
        return MotorCommand(currents=currents, speeds=speeds,
                            contact_forces=contact_force_ref,
                            compliance=compliance)


# ==================== 参数 ====================

@dataclass
class LLMEMBC3Params:
    safety_margin: float = 0.05
    max_deviation: float = 0.1
    replan_threshold: float = 3.0
    intent_threshold: float = 0.5       # 意图满足度低于此触发重规划
    max_tool_calls: int = 5
    min_safe_dist: float = 0.2


# ==================== 主控制器 LLM-EMBC 3.0 ====================

class LLMEMBC3Controller:
    """LLM-EMBC 3.0：意图理解 + 工具调用 + 灵巧操作"""

    def __init__(self, n_dof: int = 7, n_agents: int = 1,
                 params: LLMEMBC3Params = None):
        self.params = params or LLMEMBC3Params()
        self.n_dof = n_dof
        self.n_agents = n_agents

        q_min = np.array([-np.pi] * n_dof)
        q_max = np.array([np.pi] * n_dof)
        self.joint_space = JointSpace(q_min=q_min, q_max=q_max, n_dof=n_dof)

        self.llm = LLMInterface(max_tool_calls=self.params.max_tool_calls)
        self.tool_registry = ToolRegistry(n_dof=n_dof)
        self.primitive_lib = DexterousPrimitiveLibrary(n_dof)
        self.reward_fn = IntentReward()
        self.projector = IntentConstrainedProjector(self.joint_space)
        self.coordinator = MultiAgentIntentCoordinator(n_agents, n_dof, (q_min, q_max))
        self.motor_ctrl = MotorController(n_dof, n_agents)

        self.current_q = np.zeros(n_dof * n_agents if n_agents > 1 else n_dof)
        self.current_q_dot = np.zeros_like(self.current_q)
        self.current_trajectory: Optional[Trajectory] = None
        self.current_primitive: Optional[DexterousPrimitive] = None
        self.current_intent: Optional[Intent] = None
        self.current_world: Optional[WorldModel] = None

    def step(self, text_instruction: str,
             context: Optional[Dict] = None,
             image: Optional[np.ndarray] = None) -> Tuple[MotorCommand, Dict[str, Any]]:
        # 步骤 1：意图理解
        self.current_intent = self.llm.understand_intent(text_instruction, context)

        # 步骤 2：工具调用规划与执行（ReAct）
        tool_plan = self.llm.plan_tools(self.current_intent,
                                        list(self.tool_registry.tools.keys()))
        world_obs: Dict[str, Any] = {}
        for call in tool_plan:
            res = self.tool_registry.call(call["tool"], call["inp"])
            if res.success:
                world_obs[call["tool"]] = res.observation

        # 步骤 3：构建世界模型
        self.current_world = WorldModel(
            object_poses=world_obs.get("perception", {}),
            obstacles=context.get("obstacles", []) if context else [],
            grasp_set=world_obs.get("grasp_planner", []),
            collision_constraints=world_obs.get("collision_checker", {}),
        )

        # 步骤 4：灵巧原语选择
        op_type = self._infer_op_type(text_instruction, self.current_intent)
        self.current_primitive = self.primitive_lib.get(
            op_type,
            force_level=self.current_intent.implicit_prefs.get("轻柔程度", 0.6),
        )

        # 步骤 5：任务空间轨迹生成 + IK
        T = 50
        timestamps = np.linspace(0, 2.0, T)
        q_init = self.current_q.copy()
        # 目标任务空间位姿（简化：从意图对象姿态或零位推断）
        x_target = self._intent_to_task_target(self.current_intent)
        task_traj = self.current_primitive.generate_task_traj(
            np.zeros(7), x_target, T, timestamps)
        # IK 映射到关节空间（简化：直接用关节插值，实际调用 ik_solver 工具）
        joint_traj = np.zeros((T, self.n_dof * self.n_agents))
        for t in range(T):
            joint_traj[t] = q_init + (t / (T - 1)) * (
                self._task_to_joint(x_target)[: self.n_dof * self.n_agents] - q_init
            )
        raw_traj = Trajectory(
            task_poses=task_traj,
            joint_positions=joint_traj,
            joint_velocities=np.gradient(joint_traj, axis=0)
            / np.diff(timestamps, prepend=0),
            contact_forces=None,
            timestamps=timestamps,
        )

        # 步骤 6：意图-奖励耦合投影
        self.current_trajectory = self.projector.project(
            raw_traj, self.reward_fn, self.current_intent, self.current_world)

        # 步骤 7：多代理意图与物理协调
        if self.n_agents > 1:
            if self.coordinator.check_intent_conflict([self.current_intent] * self.n_agents):
                # 意图冲突：触发对齐（简化：保留第一个，其余 safe hold）
                pass
            n_per = self.n_dof
            tj = self.current_trajectory.joint_positions
            if tj.shape[1] >= 2 * n_per:
                a1 = tj[:, :n_per]
                a2 = tj[:, n_per:2 * n_per]
                for t in range(len(a1)):
                    a1[t], a2[t] = self.coordinator.resolve(a1[t], a2[t])
                merged = np.hstack([a1, a2])
                self.current_trajectory = Trajectory(
                    task_poses=self.current_trajectory.task_poses,
                    joint_positions=merged,
                    joint_velocities=self.current_trajectory.joint_velocities,
                    contact_forces=self.current_trajectory.contact_forces,
                    timestamps=self.current_trajectory.timestamps,
                )

        # 步骤 8：电机指令（含力/柔顺）
        t = 0
        q_ref = self.current_trajectory.joint_positions[
            min(t, len(self.current_trajectory.joint_positions) - 1)]
        qd_ref = self.current_trajectory.joint_velocities[
            min(t, len(self.current_trajectory.joint_velocities) - 1)]
        agent_id = 0 if self.n_agents <= 1 else 0
        motor_cmd = self.motor_ctrl.compute_command(
            self.current_q, q_ref, self.current_q_dot, qd_ref,
            contact_force_ref=None,
            compliance=None,
            agent_id=agent_id,
        )

        # 更新状态
        self.current_q = q_ref
        self.current_q_dot = qd_ref

        # 闭环意图监控（简化：计算当前意图满足度）
        intent_reward = self.reward_fn.compute(
            q_ref, qd_ref, self.current_intent, self.current_world)

        debug_info = {
            "intent": self.current_intent,
            "world_model": self.current_world,
            "primitive_type": self.current_primitive.type if self.current_primitive else "none",
            "tool_calls": len(tool_plan),
            "intent_reward": intent_reward,
            "n_agents": self.n_agents,
            "replan_needed": intent_reward < self.params.intent_threshold,
        }
        return motor_cmd, debug_info

    def _infer_op_type(self, text: str, intent: Intent) -> str:
        if any("换抓" in c or "重握" in c for c in intent.implicit_constraints):
            return "in_hand_manipulate"
        if "轻柔" in text or "轻" in text:
            return "compliant_place"
        if "拾" in text or "抓" in text:
            return "grasp"
        if "避开" in text or "绕过" in text:
            return "reach"  # 实际应选 avoid；此处简化
        return "reach"

    def _intent_to_task_target(self, intent: Intent) -> np.ndarray:
        # 简化：从意图对象姿态推断末端目标位姿
        if intent.objects:
            return intent.objects[0].get("pose", np.zeros(7)).copy()
        return np.zeros(7)

    def _task_to_joint(self, x_target: np.ndarray) -> np.ndarray:
        # 简化：任务空间 -> 关节空间（实际应调用 ik_solver 工具）
        return np.zeros(self.n_dof * self.n_agents if self.n_agents > 1 else self.n_dof)

    def update_state(self, q: np.ndarray, q_dot: np.ndarray):
        n_eff = self.n_dof * self.n_agents if self.n_agents > 1 else self.n_dof
        q_flat = np.asarray(q).flatten()[:n_eff]
        qd_flat = np.asarray(q_dot).flatten()[:n_eff]
        lo = (self.joint_space.q_min if self.n_agents == 1
              else np.tile(self.joint_space.q_min, self.n_agents))
        hi = (self.joint_space.q_max if self.n_agents == 1
              else np.tile(self.joint_space.q_max, self.n_agents))
        self.current_q = np.clip(q_flat, lo, hi)
        self.current_q_dot = qd_flat


# ==================== 使用示例 ====================

def example_dexterous():
    """灵巧操作示例：夹筷子放入筷筒"""
    controller = LLMEMBC3Controller(n_dof=7, n_agents=1)
    instr = "把杯子里的筷子夹出来轻轻放到筷筒里，别碰到杯子"
    motor_cmd, info = controller.step(instr,
                                      context={"obstacles": [np.array([0.5, 0.0, 0.3])]})
    print("意图:", info["intent"].goal)
    print("隐式约束:", info["intent"].implicit_constraints)
    print("成功标准:", info["intent"].success_criteria)
    print("原语:", info["primitive_type"])
    print("工具调用数:", info["tool_calls"])
    print("意图满足度:", f"{info['intent_reward']:.4f}")
    print("需重规划:", info["replan_needed"])
    print("电流:", motor_cmd.currents[:7])


def example_multi_agent():
    """多代理意图协作示例"""
    controller = LLMEMBC3Controller(n_dof=7, n_agents=2)
    instr = "双臂协同搬运长条形物体，避开中间障碍物"
    motor_cmd, info = controller.step(instr)
    print("代理数:", info["n_agents"])
    print("意图满足度:", f"{info['intent_reward']:.4f}")
    print("电流(前7):", motor_cmd.currents[:7])
    print("电流(后7):", motor_cmd.currents[7:14])


if __name__ == "__main__":
    print("=== LLM-EMBC 3.0 灵巧操作演示 ===")
    example_dexterous()
    print("\n=== LLM-EMBC 3.0 多代理协作演示 ===")
    example_multi_agent()
```
<!-- ARTIFACT:END -->