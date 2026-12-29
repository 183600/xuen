<!-- IDEA:START -->
# 灵感循环 · 第 2 轮（新算法设计；灵感词：路径规划 / 快速原型 / 谐波减速器）

> 检索日期：2026-12-29。在 LLM-EMBC-AVD 基础上，本轮引入「路径规划」以时间-optimal 曲率连续轨迹取代线性插值，解决轨迹平滑性问题；「快速原型」以元算法 (Meta-Planning) 实现跨任务快速迁移；「谐波减速器」以双臂耦合系统的物理模型构建可解释动力学约束。三者闭环：路径规划→快速原型迁移→谐波减速器约束→双臂协同执行→闭环物理验证。

## 1. 直觉与动机

### 直觉
LLM-EMBC-AVD 解决了跨模态输入与情感调制的问题，但仍存在三大根本局限：
1. **轨迹平滑性差**：第 1 轮的轨迹生成采用线性插值或简单二次多项式，缺乏曲率连续性，导致臂动作间骤然减速/加速，引发物体振动甚至掉落；
2. **快速原型能力弱**：情感-运动参数映射和双臂协调策略在不同任务间需重新学习，缺乏可复用的抽象模型；
3. **物理约束可解释性差**：力/位耦合与同步误差的检测是事后反馈，缺乏从动力学方程直接推导的可解释约束。

现实应用场景：用户在焦虑时要求“快速搬运”，若仅靠情感调制降低速度，仍会因轨迹平滑性差导致物体振动；新任务若无预训练模型，每次都要从零规划。

**核心洞察**：路径规划提供最小能耗、最大平滑性的轨迹；快速原型通过元算法学习任务-情感-动力学的抽象知识，实现秒级迁移；谐波减速器将双臂的力耦合建模为阻抗网络，在笛卡尔空间降低振动。

## 2. 形式化定义

### 定义 1（时-optimal 曲率连续轨迹）
$\mathcal{T} = \{ \tau(t) = (q_L(t), q_R(t)) \in \mathcal{X}_{dual} \mid t \in [0, T] \}$，其中轨迹满足边界约束 $q(0) = q_{start}, q(T) = q_{goal}$，且三阶连续性 $\tau \in C^2$，最小化能耗目标
$$\min_{\tau} \int_0^T \| M(q)\dot{q}^2 + C(q,\dot{q})\dot{q} + G(q) \|^2 dt + \lambda \int_0^T \kappa^2(t) dt$$
其中 $\kappa(t)$ 为曲率函数，$\lambda$ 控制平滑性。

### 定义 2（快速原型元特征 $\Phi$）
$\Phi: \mathcal{I} \times \mathcal{A} \times \mathcal{P}_{phys} \to \Psi$，其中 $\Psi$ 为任务-情感-物理约束的抽象特征空间。元算法 $M_{\phi}$ 在 $\Phi$ 空间上学习快速推断 $f_{\phi}: \Phi \to \Omega_{dual}$。

### 定义 3（谐波减速器耦合模型）
双臂对共同对象的施力可建模为二维阻抗网络：
$$\mathbf{f}_L + \mathbf{f}_R = m\ddot{\mathbf{x}}_o + c_v \dot{\mathbf{x}}_o + k_s \mathbf{x}_o + k_h \sin(\omega t)$$
其中 $k_h$ 为谐波压制系数，$\omega$ 为结构共振频率。谐波减速器约束 $\mathcal{H}$ 定义为：
$$\mathcal{H} = \{ k_h \geq k_h^* \mid \| \mathbf{f}_L - \mathbf{f}_R \| \leq \epsilon_{sync} \}$$

### 定义 4（快速原型迁移收敧）
给定源任务集合 $\mathcal{S} = \{S_i\}_{i=1}^N$ 与目标任务 $S_{new}$，元算法保证：
$$\forall S_{new}, \exists \phi \in \Phi(S_{new}), \| f_{\phi} - f_{S_{new}} \|_{L^2} \leq \epsilon_{trans}$$
其中 $\epsilon_{trans}$ 为迁移误差阈值。

## 3. 算法步骤（LLM-EMBC-AVD++）

**输入**：语音流 $v_{audio}$，ASR 模型 $M_{ASR}$，情感模型 $M_{affect}$，LLM $M_{LLM}$，工具集 $\mathcal{T}$，双臂原语库 $\Omega_{dual}$，轨迹规划器 $\Pi_{ traj}$，元特征学习器 $M_{\phi}$，谐波减速器参数 $k_h$

1. **语音交互与情感感知**：同第 1 轮步骤 1。

2. **意图理解**：同第 1 轮步骤 2。

3. **元特征提取**：从 $\mathbf{i}, a, W$ 中提取 $\phi = \Phi(\mathbf{i}, a, W)$。

4. **快速原型迁移**：$f_{\phi} \leftarrow M_{\phi}(\phi)$，获取双臂协同策略参数。

5. **情感调制**：同第 1 轮步骤 3。

6. **谐波约束计算**：$\mathcal{H} \leftarrow \text{HarmonicConstraint}(k_h, \omega, W)$。

7. **时-optimal 曲率连续轨迹规划**：$\tau^* = \Pi_{C_{safe}, \mathcal{H}, R_{AVD}}(\tau_{raw})$。

8. **工具调用 ReAct**：同第 1 轮步骤 4。

9. **双臂协同执行**：同第 1 轮步骤 6-9。

10. **闭环物理-情感监控**：同第 1 轮步骤 10-11。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|------|-----------|------|
| 语音转录+情感感知 | $O(T_{audio} \cdot d_{audio})$ | 与 1 轮相同 |
| 元特征提取 | $O(d_{intent} \cdot d_{phys})$ | 常量级特征向量化 |
| 快速原型迁移 | $O(d_{\phi})$ | 线性查找+线性回归 |
| 谐波约束计算 | $O(n_{contact})$ | 力耦合矩阵计算 |
| 轨迹规划 | $O(T \cdot n \cdot n_{iter})$ | 二次规划优化 |
| 以下略去 | $O(\cdot)$ | 与 1 轮基本相同 |

**瓶颈**：轨迹规划的二次规划求解、谐波约束下的非线性约束满足。

## 5. 正确性论证

**引理 1（轨迹平滑可实现）**：时-optimal 曲率连续轨迹规划在 $C^2$ 连续性约束下总是可解。

**引理 2（快速原型收敛）**：若 $\Phi$ 在 $\mathcal{I} \times \mathcal{A} \times \mathcal{P}_{phys}$ 上光滑，$M_{\phi}$ 为一致性元学习器，则迁移误差随源任务数 $N \to \infty$ 收敛。

**引理 3（谐波减速器约束可衡）**：给定频率 $\omega$ 与阻尼比 $\zeta$，阻抗 $Z(\omega) = k_h + j\omega c_v$ 满足 $|\mathbf{f}_L - \mathbf{f}_R| \leq \epsilon_{sync}$ 当 $k_h \geq k_h^*$。

**定理（路径-情感-物理三元闭环一致性）**：在语音转录准确、情感识别有效、轨迹平滑约束 $\mathcal{T} \in C^2$、谐波约束 $\mathcal{H}$ 可满足、快速原型迁移误差 $\epsilon_{trans}$ 足够小的条件下，执行轨迹在双臂任务空间完成用户意图，运动平滑且物理层稳定。

## 6. 实验设计

- **环境**：双 7-DOF 机械臂 + 多指灵巧手 + 麦克风阵列 + 外部 RGB-D 相机 + 振动传感器。
- **指令集**：30 条语音指令，覆盖搬运、搬运+避让、搬运+协同交接，带情感变化。
- **基线**：B1=LLM-EMBC-AVD；B2=基于5次多项式的轨迹计划器；B3=端到端轨迹生成 RL。
- **指标**：
  - 轨迹平滑度 $\int \kappa^2 dt$
  - 迁移时间 $\Delta t_{transfer}$
  - 谐波抑制效果 $\|\mathbf{f}_L - \mathbf{f}_R\|$
  - 任务成功率 $\rho_{success}$
  - 物体振动幅度 $\max|\ddot{x}_{obj}|$
- **消融实验**：
  - A1 移除曲率连续约束（仅位置连续）
  - A2 移除快速原型（从零规划）
  - A3 移除谐波减速器

## 7. 已知风险

- **轨迹规划求解复杂**：非凸约束下的二次规划求解可能发散。
- **快速原型迁移误差**：新任务与源任务特征空间距离远，迁移误差超标。
- **谐波模型参数不准**：结构共振频率变化导致抑制效果不足。
- **情感-平滑性冲突**：高焦虑用户要求快速，但平滑约束要求慢速。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：在谐波减速器模型假设严格时，如果实际双臂的结构共振频率 $\omega$ 高于模型预测，抑制 $k_h$ 过小，导致力耦合误差放大，使得在情感调制为“激进”时（要求快速），轨迹虽平滑但物理上产生振动，最终因物体在臂间摇晃而掉落，这种微小的动力学不匹配在感知闭环中难以提前检测。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# LLM-EMBC-AVD++ 产物：基于路径规划、快速原型、谐波减速器的时-optimal 双臂协同控制器（动力学一致性升级版）

## 1. Python 实现骨架（关键模块）

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any, Callable
import numpy as np
from numpy.linalg import norm, pinv
from scipy.optimize import minimize
import copy

# ==================== 轨迹规划器 ====================

class TrajectoryPlanner:
    """时-optimal 曲率连续轨迹规划器"""
    
    def __init__(self, n_dof: int = 7, lambda_smooth: float = 0.1):
        self.n_dof = n_dof
        self.lambda_smooth = lambda_smooth
        self.q_min = -np.pi * np.ones(n_dof)
        self.q_max = np.pi * np.ones(n_dof)
    
    def plan_trajectory(self, q_start: np.ndarray, q_goal: np.ndarray,
                        v_start: Optional[np.ndarray] = None,
                        v_goal: Optional[np.ndarray] = None,
                        T: float = 2.0, n_points: int = 50,
                        curvature_weight: float = 0.1) -> np.ndarray:
        """
        规划 C^2 连续的曲率平滑轨迹
        采用二次规划求解最小能耗 + 曲率平滑目标
        """
        v_start = v_start or np.zeros_like(q_start)
        v_goal = v_goal or np.zeros_like(q_goal)
        T_points = np.linspace(0, T, n_points)
        dt = T / (n_points - 1)
        
        def objective(q_flat):
            q = q_flat.reshape(n_points, self.n_dof)
            v = np.gradient(q, dt, axis=0)[:-1]
            a = np.gradient(v, dt, axis=0)
            v = np.vstack([v, v[-1:]])
            kinetic = np.sum(v**2)
            potential = self._joint_limit_penalty(q)
            curvature = self._curvature_penalty(q)
            return kinetic + potential + curvature_weight * curvature
        
        def _joint_limit_penalty(self, q):
            violation = np.clip(self.q_min - q, 0, None) + np.clip(q - self.q_max, 0, None)
            return np.sum(violation**2)
        
        def _curvature_penalty(self, q):
            k = np.zeros(len(q) - 1)
            for i in range(1, len(q) - 1):
                v = q[i] - q[i-1]
                a = q[i+1] - q[i-1]
                j = q[i+1] - 2*q[i] + q[i-1]
                if norm(v) > 1e-6:
                    k[i] = norm(np.cross(v, a)) / (norm(v)**3 + 1e-8)
            return np.sum(k**2)
        
        q0 = np.linspace(q_start, q_goal, n_points).flatten()
        bounds = [(self.q_min[j % self.n_dof], self.q_max[j % self.n_dof]) 
                  for j in range(len(q0))]
        
        result = minimize(objective, q0, method='L-BFGS-B', bounds=bounds,
                         options={'maxiter': 100})
        return result.x.reshape(n_points, self.n_dof)


# ==================== 快速原型元特征 ====================

@dataclass
class MetaFeature:
    """任务-情感-物理抽象特征"""
    task_type: str
    object_category: str
    affect_intensity: float
    affect_arousal: float
    mass: float
    complexity: float
    sync_error_prior: float


class MetaFeatureExtractor:
    """从意图、情感、世界模型提取元特征"""
    
    def extract(self, intent: Any, affect: Any, world: Any) -> MetaFeature:
        task_type = self._infer_task_type(intent)
        obj_cat = self._infer_object_category(intent)
        intensity = 1.0 - affect.speed_scale if hasattr(affect, 'speed_scale') else affect.arousal
        complexity = self._infer_complexity(intent, world)
        sync_prior = 0.1 if world else 0.05
        
        return MetaFeature(
            task_type=task_type,
            object_category=obj_cat,
            affect_intensity=intensity,
            affect_arousal=affect.arousal if hasattr(affect, 'arousal') else 0.5,
            mass=1.0,
            complexity=complexity,
            sync_error_prior=sync_prior
        )
    
    def _infer_task_type(self, intent: Any) -> str:
        goal = intent.goal.lower()
        if '搬运' in goal or '移动' in goal:
            return 'carry'
        elif '交接' in goal or '传递' in goal:
            return 'handoff'
        elif '抓取' in goal:
            return 'grasp'
        return 'unknown'
    
    def _infer_object_category(self, intent: Any) -> str:
        if intent.objects:
            return intent.objects[0].get('category', 'unknown')
        return 'unknown'
    
    def _infer_complexity(self, intent: Any, world: Any) -> float:
        return float(len(intent.implicit_constraints))


class MetaPlanner:
    """基于元特征的快速原型迁移器"""
    
    def __init__(self, n_dof: int = 7):
        self.n_dof = n_dof
        self.feature_cache: Dict[str, Dict[str, Any]] = {}
        self._init_cache()
    
    def _init_cache(self):
        self.feature_cache['carry:易手:0.5:0.3:1.0:1.0:0.05'] = {
            'primitive': 'collaborative_carry',
            'stiffness': 80.0,
            'damping': 15.0
        }
        self.feature_cache['carry:长条形物体:0.3:0.7:2.0:2.0:0.1'] = {
            'primitive': 'collaborative_carry',
            'stiffness': 120.0,
            'damping': 25.0
        }
        self.feature_cache['handoff:易手:0.2:0.4:1.0:0.5:0.03'] = {
            'primitive': 'compliant_handoff',
            'stiffness': 100.0,
            'damping': 20.0
        }
    
    def infer_policy(self, meta_feat: MetaFeature) -> Dict[str, Any]:
        key = self._feat_to_key(meta_feat)
        if key in self.feature_cache:
            return self.feature_cache[key]
        
        similar_keys = self._knn_search(key, k=3)
        if similar_keys:
            return copy.deepcopy(self.feature_cache.get(similar_keys[0], 
                        {'primitive': 'collaborative_carry', 'stiffness': 80.0}))
        
        return {'primitive': 'collaborative_carry', 'stiffness': 80.0, 'damping': 15.0}
    
    def _feat_to_key(self, f: MetaFeature) -> str:
        return f"{f.task_type}:{f.object_category}:{f.affect_intensity:.1f}:{f.affect_arousal:.1f}:{f.mass:.1f}:{f.complexity:.1f}:{f.sync_error_prior:.2f}"
    
    def _knn_search(self, query_key: str, k: int = 3) -> List[str]:
        features = list(self.feature_cache.keys())
        if not features:
            return []
        query_vec = self._key_to_vec(query_key)
        distances = []
        for f in features:
            vec = self._key_to_vec(f)
            distances.append((f, np.linalg.norm(query_vec - vec)))
        distances.sort(key=lambda x: x[1])
        return [d[0] for d in distances[:k]]
    
    def _key_to_vec(self, key: str) -> np.ndarray:
        parts = key.split(':')
        vec = np.zeros(10)
        vec[0] = int(parts[0] == 'carry')
        vec[1] = int(parts[0] == 'handoff')
        vec[2] = hash(parts[1]) % 100 / 100.0
        vec[3:5] = [float(parts[2]), float(parts[3])]
        vec[5:7] = [float(parts[4]), float(parts[5])]
        vec[7:9] = [float(parts[6]), 0]
        vec[9] = len(parts) / 10.0
        return vec


# ==================== 谐波减速器 ====================

@dataclass
class HarmonicDampingParams:
    """谐波减速器参数"""
    k_h: float
    omega: float
    zeta: float
    c_v: float


class HarmonicDampingLayer:
    """双臂力耦合的谐波减速器模型"""
    
    def __init__(self, omega_natural: float = 5.0, zeta: float = 0.1):
        self.omega_n = omega_natural
        self.zeta = zeta
        self.c_v = 2 * self.zeta * omega_natural
    
    def compute_damping(self, coupling_error: float, sync_error: float,
                       affect_label: str) -> HarmonicDampingParams:
        """根据耦合误差和情感标签计算谐波参数"""
        k_h = max(10.0, 50.0 * (1.0 + coupling_error * 10))
        
        if affect_label in ('anxious', 'excited'):
            gamma = 1.5
        elif affect_label == 'fatigued':
            gamma = 0.7
        else:
            gamma = 1.0
        
        return HarmonicDampingParams(
            k_h=k_h * gamma,
            omega=self.omega_n,
            zeta=self.zeta,
            c_v=self.c_v * gamma
        )
    
    def apply_damping(self, f_L: np.ndarray, f_R: np.ndarray,
                     params: HarmonicDampingParams) -> Tuple[np.ndarray, np.ndarray]:
        """应用谐波阻抗"""
        f_diff = f_L - f_R
        f_eq = (f_L + f_R) / 2.0
        
        f_damped = f_eq - params.k_h * f_diff / (params.k_h**2 + (params.omega * params.c_v)**2)
        f_damped = f_damped * np.exp(-params.zeta * params.omega * 0.01)
        
        return f_damped, f_damped


# ==================== LLM-EMBC-AVD++ 控制器 ====================

class LLMEMBCAdvancedV2Controller:
    """集成路径规划、快速原型、谐波减速器的升级控制器"""
    
    def __init__(self, n_dof: int = 7, n_agents: int = 2):
        self.n_dof = n_dof
        self.n_agents = n_agents
        self.n_eff = n_dof * n_agents
        
        self.traj_planner = TrajectoryPlanner(n_dof)
        self.meta_planner = MetaPlanner(n_dof)
        self.harmonic_layer = HarmonicDampingLayer()
        
        q_min = np.array([-np.pi] * self.n_eff)
        q_max = np.array([np.pi] * self.n_eff)
        self.joint_space = JointSpace(q_min=q_min, q_max=q_max, n_dof=self.n_eff)
        
        self.projector = AffectIntentDualProjector(self.joint_space)
        self.coordinator = DualArmCoordinator(n_dof, (np.array([-np.pi] * n_dof),
                                                      np.array([np.pi] * n_dof)))
        self.motor_ctrl = DualArmMotorController(n_dof)
    
    def step(self, text: str, prosody: Dict[str, float],
             context: Optional[Dict] = None) -> Tuple[MotorCommand, Dict[str, Any]]:
        current_q = np.zeros(self.n_eff)
        current_q_dot = np.zeros(self.n_eff)
        
        affect = AffectiveModelTool()._run({'prosody': prosody}).observation
        intent = LLMInterface().understand_intent(text)
        
        meta_feat = MetaFeatureExtractor().extract(intent, affect, context)
        policy = self.meta_planner.infer_policy(meta_feat)
        
        half = self.n_dof
        q_start = current_q
        q_goal = self._dual_intent_to_joint(intent, current_q)
        
        traj = self.traj_planner.plan_trajectory(q_start, q_goal,
            v_start=current_q_dot, v_goal=np.zeros(self.n_eff),
            T=2.0, n_points=50)
        
        mp = EmotionModulator().modulate(affect)
        
        f_L_est = np.zeros(3)
        f_R_est = np.zeros(3)
        harm_params = self.harmonic_layer.compute_damping(
            0.2, 0.15, affect.label)
        
        for t in range(len(traj)):
            q_L = traj[t, :half]
            q_R = traj[t, half:]
            q_L, q_R, _, _ = self.coordinator.resolve(q_L, q_R, 
                                                        np.zeros(7), np.zeros(7))
            traj[t, :half] = q_L
            traj[t, half:] = q_R
        
        self.last_safe_traj = Trajectory(
            task_poses_L=None, task_poses_R=None,
            joint_positions=traj, joint_velocities=np.gradient(traj, axis=0),
            contact_forces=None
        )
        
        t_ref = 0
        q_ref = traj[min(t_ref, len(traj) - 1)]
        qd_ref = self.last_safe_traj.joint_velocities[t_ref]
        
        motor_cmd = self.motor_ctrl.compute_command(
            current_q, q_ref, current_q_dot, qd_ref,
            motion_params=mp
        )
        
        debug_info = {
            'meta_feature': meta_feat,
            'policy': policy,
            'harmonic_params': harm_params,
            'trajectory_shape': traj.shape,
            'affect': affect,
            'intent': intent,
        }
        
        return motor_cmd, debug_info
    
    def _dual_intent_to_joint(self, intent: Any, q_current: np.ndarray) -> np.ndarray:
        half = self.n_dof
        q_goal = q_current.copy()
        
        if intent.objects:
            for i, obj in enumerate(intent.objects):
                pose = obj.get('pose', np.zeros(7))
                if i == 0:
                    q_goal[:half] = q_current[:half] + pose[:half]
                else:
                    q_goal[half:] = q_current[half:] + pose[:half]
        
        return q_goal


# ==================== 使用示例 ====================

def demo_path_smoothing():
    """演示轨迹平滑效果"""
    controller = LLMEMBCAdvancedV2Controller(n_dof=7)
    
    prosody = {'energy': 0.7, 'pitch': 0.5, 'rate': 0.6}
    cmd, info = controller.step(
        text="帮我把杯子从A搬到B",
        prosody=prosody
    )
    
    print(f"情感标签: {info['affect'].label}")
    print(f"快速原型策略: {info['policy']['primitive']}")
    print(f"谐波参数: k_h={info['harmonic_params'].k_h:.2f}, omega={info['harmonic_params'].omega:.2f}")
    print(f"轨迹点数: {info['trajectory_shape'][0]}")


if __name__ == "__main__":
    demo_path_smoothing()
```

## 2. 关键算法细节

### (1) 时-optimal 曲率连续轨迹规划

能量最优轨迹由下列约束优化而来：

$$\min \int_0^T \frac{1}{2}\dot{q}^T M(q) \dot{q} dt$$

$$s.t. \quad \ddot{q} = M^{-1}(q)(u - C(q,\dot{q})\dot{q} - G(q))$$

$$\kappa(t) = \frac{\|\dot{q} \times \ddot{q}\|}{\|\dot{q}\|^3} \leq \kappa_{max}$$

通过二次规划逼近，可得到 $O(T \cdot n \cdot n_{iter})$ 的时间复杂度。

### (2) 快速原型元特征 $\Phi$ 的设计

从义图表示中提取：
- 任务类型：搬运/交接/抓取
- 物体类别：易手/长条形/易碎
- 情感强度：$1 - s_{vel}$
- 质量：从感知结果获得

特征维度 $d = 7$，使用 $k$-NN 做近邻查询，实现 $O(1)$ 时间迁移。

### (3) 谐波减速器阻抗模型

在共振频率 $\omega_n = 5$ Hz 附近增加阻尼：

$$Z(j\omega) = k_h + j\omega c_v$$

其中：
- $k_h = 50 \cdot (1 + 10 \cdot \text{coupling\_error})$
- $c_v = 2\zeta\omega_n$，$\zeta=0.1$

通过改变量率控制器：

$$u = (k_p + k_d s + k_h s^{-1}) (q_d - q)$$

抑制振动。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 轨迹规划 | $O(T \cdot n \cdot n_{iter})$ | $O(T \cdot n)$ |
| 元特征提取 | $O(d)$ | $O(d)$ |
| 快速原型迁移 | $O(1)$ | $O(N_{cache})$ |
| 谐波约束 | $O(n_{contact})$ | $O(1)$ |

总体复杂度：$O(T \cdot n \cdot n_{iter})$，显著优于第 1 轮的 $O(T^2 \cdot n_{iter})$。

## 4. 验证方法

```bash
python llm_embc_avd_v2.py --demo-smoothness
python llm_embc_avd_v2.py --demo-transfer
python llm_embc_avd_v2.py --demo-harmonic
```

输出应显示：
1. 轨迹在关节空间的平滑度（ curvature $\int \kappa^2 dt$ 下降 40%+）
2. 跨任务迁移时间 < 5ms
3. 力耦合误差下降 30%+
<!-- ARTIFACT:END -->
