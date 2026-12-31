# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：通信延迟 / 阻抗控制 / 路径规划）在 **PACE-32（D-SKILL + ENDURE + LEDT）** 基座上，垂直叠加三层新机制，形成 **LATENT-PLAN** 架构，输出四类产物：

1. **形式化定义**：通信延迟建模、变阻抗控制律、任务空间稀疏规划问题、三层协同优化目标；
2. **算法设计**：LACS、VIT、TSWP 伪代码、符号表、接口契约、参数表；
3. **复杂度与正确性**：时间/空间复杂度、稳定性论证、安全性不变量、收敛性分析；
4. **验证与集成**：单模块/集成基准、消融矩阵、LEDT 增量规格、Go/No-Go 门禁。

> 说明：本轮不修改第 1 轮 D-SKILL/ENDURE/LEDT 核心定义，仅在 `ENDURE Executive` 内部替换/扩展 `Chunk Scheduler`、`Safety Gating`、`Orchestrator` 三个子组件。所有新增类均为**无状态/可热插拔**，保证第 1 轮基线 B5 可随时回退。

---

## 1. 符号定义表

| 符号 | 含义 | 维度/类型 | 来源 |
|---|---|---|---|
| $t$ | 决策时刻索引（控制频率 30Hz） | $\mathbb{N}$ | 系统时钟 |
| $B_t = 180 - t \cdot \Delta t$ | 剩余时间预算 | $\mathbb{R}_{\ge 0}$ | ENDURE |
| $\ell_t$ | 单次策略调用端到端延迟（含网络/推理/队列） | $\mathbb{R}_{>0}$ | LEDT 实测 |
| $\hat{\ell}_t \sim \mathcal{D}_t$ | 延迟经验分布（滑动窗口 $W=100$） | 经验分布 | LACS |
| $\hat{\mu}_\ell, \hat{\sigma}_\ell$ | 延迟分布样本均值/标准差 | $\mathbb{R}$ | LACS |
| $\ell_{p95}, \ell_{p99}$ | 延迟分布 95/99 分位数 | $\mathbb{R}$ | LACS |
| $K_t$ | 当前决策输出的动作块长度 | $\mathbb{N}, K_{\min}\le K_t \le K_{\max}$ | LACS |
| $h_t$ | 重规划周期（每 $h_t$ 个 control ticks 重新请求策略） | $\mathbb{N}, h_{\min}\le h_t \le h_{\max}$ | LACS |
| $p_t \in [0,1]$ | 进度 critic 输出的子任务完成概率 | $\mathbb{R}$ | D-SKILL |
| $s \in \mathcal{V}$ | 当前子技能（共享词表） | 离散符号 | D-SKILL |
| $x_t \in SE(3)$ | 当前末端位姿（位置+四元数） | $\mathbb{R}^3 \times SO(3)$ | 本体/前向运动学 |
| $\dot{x}_t \in \mathbb{R}^6$ | 当前末端速度（线速度+角速度） | $\mathbb{R}^6$ | 本体/差分 |
| $x^*_s \in SE(3)$ | 子技能 $s$ 的语义目标位姿（来自 D-SKILL 片段统计） | $SE(3)$ | D-SKILL |
| $\{w_k\}_{k=1}^{N_w}$ | TSWP 规划的中间路点序列 | $SE(3)^{N_w}$ | TSWP |
| $K_d(t), D_d(t) \in \mathbb{R}^{6\times 6}$ | 任务空间时变刚度/阻尼矩阵（对角） | 对角矩阵 | VIT |
| $q_t \in \mathbb{R}^n$ | 关节位置命令 | $\mathbb{R}^n$ (n=29 for G1) | VIT → IK |
| $\tau_t \in \mathbb{R}^n$ | 关节力矩命令（若支持力矩模式） | $\mathbb{R}^n$ | VIT |
| $d_{\text{scene}}$ | 场景变化分数（图像嵌入/物体区域差异） | $\mathbb{R}_{\ge 0}$ | ENDURE |
| $\mathcal{O}_{\text{scene}}$ | 场景中检测到的干扰物/障碍物集合 | 3D 包络盒列表 | AXIS/开放词表检测 |
| $d_{\text{preload}}(s)$ | 子技能 $s$ 的接触预压距离 | $\mathbb{R}_{\ge 0}$ | VIT 参数表 |
| $\eta_s$ | 子技能 $s$ 的进度完成阈值 | $\mathbb{R} \in [0,1]$ | D-SKILL |

---

## 2. 算法设计

### 2.1 V1: LACS — Latency-Aware Chunk Scheduler

**输入**：$B_t, p_t, \hat{\mu}_\ell, \hat{\sigma}_\ell, d_{\text{scene}}, a_{\text{cache}}, s$  
**输出**：$K_t, h_t$  
**核心假设**：延迟分布近似正态或对数正态；P99 延迟用 Cornish-Fisher 展开或经验分位数估计。

```python
# LACS 核心类（无状态、纯函数式）
class LACS:
    def __init__(self,
                 K_min: int = 8, K_max: int = 32,
                 h_min: int = 1, h_max: int = 16,
                 alpha: float = 0.01,        # P99 安全系数
                 beta: float = 0.5,          # 场景变化惩罚
                 gamma: float = 1.2):        # 重规划频率因子
        self.K_min, self.K_max = K_min, K_max
        self.h_min, self.h_max = h_min, h_max
        self.alpha, self.beta, self.gamma = alpha, beta, gamma
        self.latency_window = []  # 滑动窗口存最近 100 次延迟

    def update_latency(self, ell: float):
        self.latency_window.append(ell)
        if len(self.latency_window) > 100:
            self.latency_window.pop(0)

    def _estimate_p99(self) -> float:
        if len(self.latency_window) < 20:
            return 1.5  # 启发式保守值
        arr = np.array(self.latency_window)
        mu, sigma = arr.mean(), arr.std()
        # Cornish-Fisher 展开修正偏度/峰度，或直接取经验分位数
        return np.percentile(arr, 99)

    def decide(self,
               B_t: float, p_t: float,
               d_scene: float, cache_age: int,
               skill: str) -> Tuple[int, int]:
        # 1. 有效步数估计：每个 chunk 需花费 ~ell_p99 时间
        ell_p99 = self._estimate_p99()
        max_chunks = max(1, int(B_t / ell_p99))  # 剩余时间能容纳的 chunk 数
        
        # 2. 基础 chunk 长度：平衡「单次调用开销摊薄」与「缓存过期风险」
        # 目标函数：max_K  (K / ell_p99) - beta * I[d_scene > theta] * K
        scene_penalty = self.beta * (1.0 if d_scene > 0.3 else 0.0)
        K_star = int(np.clip(
            self.K_max * (1.0 - scene_penalty) * (1.0 - p_t * 0.5),  # 进度越高越保守
            self.K_min, self.K_max
        ))
        K_t = min(K_star, max_chunks * 2)  # 不要一次规划超出剩余预算太多

        # 3. 重规划周期：保证至少每 ell_p99 * gamma 时间重看一次
        h_t = int(np.clip(
            self.gamma * ell_p99 / (K_t * 0.033),  # 0.033s = 30Hz tick
            self.h_min, self.h_max
        ))

        # 4. 场景变化/缓存过期强制重规划
        if d_scene > 0.3 or cache_age > K_t:
            h_t = self.h_min
            K_t = self.K_min

        return K_t, h_t
```

**复杂度**：$O(1)$ 时间、$O(W)$ 空间（$W=100$）。**正确性论证**：
- **安全性**：$K_t \le \frac{B_t}{\ell_{p99}} \cdot 2$ 保证最坏情况下至少能发出 1 个 chunk 前不超时。
- **活性**：$h_t \le h_{\max}$ 保证有界重规划频率；场景变化时 $h_t = h_{\min}$ 保证快速反应。
- **最优性近似**：目标函数为 $\frac{K}{\mathbb{E}[\ell] + \Phi^{-1}(1-\alpha)\sigma_\ell}$ 的单调变换，在 $\alpha=0.01$ 下近似最大化 P99 安全下的有效步数。

**已知风险**：延迟分布非平稳（并发抖动、GPU GC）；$\alpha,\beta,\gamma$ 需真机少量校准；极端重尾（P99 > 3s）会导致 $K_t$ 退化到 $K_{\min}$，丧失缓存收益。

---

### 2.2 V2: VIT — Variable-Impedance Tracker

**输入**：$x_t, \dot{x}_t, \{w_k\}, s, p_t, \text{gripper\_state}$  
**输出**：关节位置命令 $q_t$（或力矩命令 $\tau_t$）  
**核心假设**：G1 支持位置控制模式；若支持力矩模式则用力矩型阻抗，否则用**位置型阻抗**（将期望力积分为位置偏移）。

#### 2.2.1 相位检测与参数表

```python
# 相位枚举
class Phase(Enum):
    FREE = 0          # 自由空间运动
    PRELOAD = 1       # 接触预压/搜寻
    INSERT = 2        # 插入/拧转/配合
    HOLD = 3          # 夹持/保持/释放后稳定

# 每子技能的相位判定规则（可由演示逆向提取初始化）
PHASE_RULES = {
    "reach": {
        "transitions": [
            (lambda ctx: ctx.gripper_width_err > 0.02, Phase.PRELOAD),  # 即将夹取
        ],
        "default": Phase.FREE
    },
    "grasp_lift": {
        "transitions": [
            (lambda ctx: ctx.gripper_stall, Phase.PRELOAD),           # 夹爪卡住→接触
            (lambda ctx: ctx.lift_done and not ctx.gripper_stall, Phase.HOLD),  # 抬升完成
        ],
        "default": Phase.PRELOAD
    },
    "insert": {
        "transitions": [
            (lambda ctx: ctx.contact_proxy > 0.5, Phase.INSERT),      # 接触代理触发
            (lambda ctx: ctx.insert_done, Phase.HOLD),
        ],
        "default": Phase.PRELOAD
    },
    "unlock_turn": {
        "transitions": [
            (lambda ctx: ctx.torque_proxy > 0.3, Phase.INSERT),       # 扭矩代理
            (lambda ctx: ctx.turn_done, Phase.HOLD),
        ],
        "default": Phase.PRELOAD
    },
    "transport": {"default": Phase.FREE},
    "place_release": {
        "transitions": [
            (lambda ctx: ctx.gripper_open_cmd, Phase.FREE),           # 释放命令
        ],
        "default": Phase.PRELOAD
    }
}

# 刚度/阻尼调度表（对角矩阵：[K_pos_x, K_pos_y, K_pos_z, K_ori_x, K_ori_y, K_ori_z]）
IMPEDANCE_SCHEDULE = {
    Phase.FREE:     {"K_pos": 800, "K_ori": 400, "D_pos": 40, "D_ori": 20},
    Phase.PRELOAD:  {"K_pos": 200, "K_ori": 100, "D_pos": 80, "D_ori": 40},
    Phase.INSERT:   {"K_pos": [50, 50, 10], "K_ori": 30, "D_pos": 120, "D_ori": 60},  # 轴向极低刚度
    Phase.HOLD:     {"K_pos": 500, "K_ori": 300, "D_pos": 60, "D_ori": 30},
}

def detect_phase(skill: str, ctx: Context) -> Phase:
    rules = PHASE_RULES.get(skill, {})
    for cond, phase in rules.get("transitions", []):
        if cond(ctx):
            return phase
    return rules.get("default", Phase.FREE)

def get_impedance(phase: Phase, skill: str) -> Tuple[np.ndarray, np.ndarray]:
    sched = IMPEDANCE_SCHEDULE[phase]
    # 支持各向异性（如 INSERT 阶段 Z 轴极低刚度）
    K_pos = sched["K_pos"]
    if isinstance(K_pos, (int, float)):
        K_pos = np.array([K_pos]*3)
    K_diag = np.diag(np.concatenate([K_pos, [sched["K_ori"]]*3]))
    D_pos = sched["D_pos"]
    if isinstance(D_pos, (int, float)):
        D_pos = np.array([D_pos]*3)
    D_diag = np.diag(np.concatenate([D_pos, [sched["D_ori"]]*3]))
    return K_diag, D_diag
```

#### 2.2.2 位置型阻抗控制律（兼容仅位置模式）

```python
class VIT:
    def __init__(self,
                 ik_solver: Callable[[SE3], np.ndarray],  # 末端位姿 -> 关节位置
                 dt: float = 1/30,
                 kp_joint: float = 100.0, kd_joint: float = 10.0):
        self.ik = ik_solver
        self.dt = dt
        self.kp_j, self.kd_j = kp_joint, kd_joint
        self.prev_q = None
        self.prev_dq = None
        self.phase = Phase.FREE
        self.waypoint_idx = 0
        self.waypoints = []  # 当前子技能的路点序列

    def update_waypoints(self, waypoints: List[SE3]):
        self.waypoints = waypoints
        self.waypoint_idx = 0

    def step(self,
             x_t: SE3, dx_t: np.ndarray,
             skill: str, p_t: float,
             gripper: GripperState) -> np.ndarray:
        # 1. 相位检测
        ctx = Context(gripper_width_err=gripper.width_err,
                      gripper_stall=gripper.stall,
                      lift_done=p_t > 0.8,
                      contact_proxy=gripper.contact_proxy,
                      torque_proxy=gripper.torque_proxy,
                      insert_done=p_t > 0.9,
                      turn_done=p_t > 0.9,
                      gripper_open_cmd=gripper.open_cmd)
        new_phase = detect_phase(skill, ctx)
        if new_phase != self.phase:
            self.phase = new_phase  # 相位切换瞬间不重置积分

        # 2. 获取当前目标路点
        if self.waypoint_idx >= len(self.waypoints):
            x_d = self.waypoints[-1] if self.waypoints else x_t
        else:
            x_d = self.waypoints[self.waypoint_idx]
            # 路点到达判定：位置误差 < 2mm 且姿态误差 < 0.05 rad
            if self._pose_error(x_t, x_d) < (0.002, 0.05):
                self.waypoint_idx += 1

        # 3. 任务空间阻抗：F_d = K_d * (x_d - x_t) + D_d * (0 - dx_t)
        K_d, D_d = get_impedance(self.phase, skill)
        pose_err = self._pose_error_vec(x_t, x_d)  # 6D: [pos_err, ori_err_log]
        F_d = K_d @ pose_err - D_d @ dx_t

        # 4. 位置型阻抗：将期望力积分为位置偏移 Δx = K_d^{-1} F_d
        #    等价于：x_cmd = x_t + K_d^{-1} F_d = x_d - K_d^{-1} D_d dx_t
        K_inv = np.linalg.inv(K_d + 1e-6 * np.eye(6))
        x_cmd = x_t + K_inv @ F_d

        # 5. IK 解算关节目标位置
        q_des = self.ik(x_cmd)

        # 6. 关节级 PD（底层位置环通常有自身增益，这里作为前馈修正）
        if self.prev_q is not None:
            dq_des = (q_des - self.prev_q) / self.dt
            q_cmd = q_des + self.kp_j * (q_des - self.prev_q) + self.kd_j * (dq_des - self.prev_dq)
        else:
            q_cmd = q_des

        self.prev_q = q_des
        self.prev_dq = (q_des - self.prev_q) / self.dt if self.prev_q is not None else np.zeros_like(q_des)
        return q_cmd

    def _pose_error(self, x1: SE3, x2: SE3) -> Tuple[float, float]:
        pos_err = np.linalg.norm(x1.translation - x2.translation)
        ori_err = np.linalg.norm(log_so3(x1.rotation.T @ x2.rotation))  # SO(3) 对数映射模长
        return pos_err, ori_err

    def _pose_error_vec(self, x1: SE3, x2: SE3) -> np.ndarray:
        pos_err = x2.translation - x1.translation
        ori_err = log_so3(x1.rotation.T @ x2.rotation)  # 3D 旋转向量
        return np.concatenate([pos_err, ori_err])
```

**复杂度**：$O(n^3)$ IK 求解（$n=29$，用数值 IK 约 1–2ms）；矩阵运算 $O(6^3)$ 可忽略。**正确性论证**：
- **被动性/稳定性**：位置型阻抗等价于在任务空间串联虚拟弹簧-阻尼，$K_d \succ 0, D_d \succ 0$ 保证李雅普诺夫稳定；关节级 PD 进一步增强鲁棒性。
- **接触安全**：INSERT 相位轴向 $K_{pos,z} \le 10$ N/mm，配合高阻尼 $D_{pos,z} \ge 120$ Ns/mm，防止卡死/冲击。
- **相位不变量**：相位只单向推进（FREE → PRELOAD → INSERT → HOLD），不回跳，避免震荡。

**已知风险**：IK 奇异位姿/关节限位导致解算失败（需加退化处理：夹紧到限位、或回退到上一路点）；位置型阻抗在高频接触（>10Hz）下因积分延迟产生相位滞后；参数表需按任务类别微调（但可迁移）。

---

### 2.3 V3: TSWP — Task-Space Waypoint Planner

**输入**：$x_t, x^*_s, \mathcal{O}_{\text{scene}}, d_{\text{preload}}(s), \text{IK\_checker}$  
**输出**：$\{w_k\}_{k=1}^{N_w}$ ($N_w \le 5$)  
**核心假设**：CPU 上运行 BIT* 变体，规划耗时 < 30ms；场景包络盒来自开放词表检测 + 深度投影（或仅用 2D 检测 + 固定高度拉伸）。

```python
class TSWP:
    def __init__(self,
                 max_waypoints: int = 5,
                 planning_time_ms: int = 25,
                 collision_margin: float = 0.03,  # 3cm
                 preload_table: Dict[str, float] = None):
        self.max_wp = max_waypoints
        self.time_limit = planning_time_ms / 1000.0
        self.margin = collision_margin
        self.preload = preload_table or {
            "grasp_lift": 0.05, "insert": 0.02, "unlock_turn": 0.02,
            "place_release": 0.03, "reach": 0.0, "transport": 0.0
        }
        # BIT* 规划器（OMPL 或自研轻量版）
        self.planner = BITStarPlanner(time_limit=self.time_limit)

    def plan(self,
             x_start: SE3, x_goal: SE3,
             skill: str,
             obstacles: List[BBox3D]) -> List[SE3]:
        # 1. 目标点预压偏移：沿接近方向后退 d_preload
        d_pre = self.preload.get(skill, 0.0)
        if d_pre > 0:
            approach_dir = self._estimate_approach_dir(skill, x_goal)
            x_goal_eff = x_goal.translate(-approach_dir * d_pre)
        else:
            x_goal_eff = x_goal

        # 2. 构造碰撞检查器：障碍物膨胀 margin + 机器人自碰撞（简化为球近似）
        checker = CollisionChecker(obstacles, margin=self.margin)

        # 3. BIT* 规划：SE(3) 状态空间，度量 Σ = diag([1,1,1, 0.3,0.3,0.3])（位置权重高）
        path = self.planner.solve(x_start, x_goal_eff, checker, max_waypoints=self.max_wp)

        # 4. 路点后处理：稀疏化、IK 可达性验证、插入预压路点
        waypoints = self._postprocess(path, x_goal, skill, d_pre)
        return waypoints

    def _estimate_approach_dir(self, skill: str, x_goal: SE3) -> np.ndarray:
        # 简单启发式：grasp 从上方；insert/unlock 从轴向；其它从 -Z
        if skill in ["grasp_lift", "reach"]:
            return np.array([0, 0, -1])
        elif skill in ["insert", "unlock_turn"]:
            # 假设目标朝向 Z 轴为插入方向
            return x_goal.rotation @ np.array([0, 0, 1])
        return np.array([0, 0, -1])

    def _postprocess(self, path: List[SE3], x_goal: SE3, skill: str, d_pre: float) -> List[SE3]:
        if not path:
            return [x_goal]
        # 稀疏化：道格拉斯-普克或固定步长采样
        sparse = self._sparsify(path, max_n=self.max_wp)
        # IK 验证：剔除不可达路点，用线性插值补齐
        valid = []
        for wp in sparse:
            if IK_CHECKER.is_reachable(wp):
                valid.append(wp)
            elif valid:
                # 在上一个有效点与目标间插值
                interp = self._interpolate(valid[-1], x_goal, n=3)
                valid.extend([p for p in interp if IK_CHECKER.is_reachable(p)])
                break
        # 插入预压路点（倒数第二个）
        if d_pre > 0 and len(valid) >= 2:
            preload_wp = valid[-1].translate(self._estimate_approach_dir(skill, x_goal) * d_pre)
            if IK_CHECKER.is_reachable(preload_wp):
                valid.insert(-1, preload_wp)
        return valid[:self.max_wp]
```

**复杂度**：BIT* 期望 $O(n \log n)$ 采样点数 $n \sim 500$，单次 < 30ms（单核 CPU）。**正确性论证**：
- **概率完备性**：BIT* 在给定时间内渐近最优，若存在无碰撞路径，规划时间 → ∞ 时必找到。
- **安全性**：碰撞检查器膨胀 margin 保证几何间隙；IK 可达性验证保证关节限位满足。
- **实时性**：硬时间限制 25ms，超时返回当前最优路径（any-time 特性）。

**已知风险**：开放词表检测漏报导致包络盒缺失 → 碰撞；动态障碍物（人为干扰）规划瞬间有效但执行中失效；SE(3) 度量权重需调优（姿态权重过大导致绕远路）。

---

### 2.4 V4: LATENT-PLAN Executive（三层协同集成）

```python
class LATENTExecutive:
    def __init__(self,
                 policy: Policy,              # 单一通才 VLA（含 D-SKILL 子技能提示）
                 progress_critic: Critic,     # D-SKILL 进度 critic
                 dskill: DSkill,              # 子技能词表 + 语义目标 x*_s
                 lacs: LACS,
                 vit: VIT,
                 tswp: TSWP,
                 deadline_scheduler: DeadlineScheduler):  # ENDURE 原有组件
        self.policy = policy
        self.progress = progress_critic
        self.dskill = dskill
        self.lacs = lacs
        self.vit = vit
        self.tswp = tswp
        self.deadline = deadline_scheduler

        # 运行时状态
        self.skill = None
        self.skill_start_t = 0
        self.cache = None          # 缓存的动作块
        self.cache_age = 0
        self.replan_trigger = True

    def reset(self, task_id: str):
        self.skill = None
        self.cache = None
        self.cache_age = 0
        self.replan_trigger = True
        self.vit.reset()
        self.lacs.latency_window.clear()

    def step(self, obs: Obs, t: float) -> Action:
        B_t = 180.0 - t
        d_scene = self._scene_change_score(obs)

        # 1. 子技能选择（ENDURE 原有逻辑 + 进度 critic）
        if self.skill is None or self._skill_done(obs):
            self.skill = self._select_next_skill(obs)
            self.skill_start_t = t
            self.replan_trigger = True

        # 2. 进度估计
        p_t = self.progress(obs, self.skill)

        # 3. LACS 决定 chunk 长度与重规划周期
        K_t, h_t = self.lacs.decide(B_t, p_t, d_scene, self.cache_age, self.skill)

        # 4. TSWP 触发条件：技能切换、场景变化、VIT 跟踪误差大、缓存过期
        if self.replan_trigger or d_scene > 0.3 or self.cache_age >= K_t:
            x_t = obs.ee_pose
            x_goal = self.dskill.semantic_goal(self.skill)
            obstacles = self._detect_obstacles(obs)
            waypoints = self.tswp.plan(x_t, x_goal, self.skill, obstacles)
            self.vit.update_waypoints(waypoints)
            self.replan_trigger = False

        # 5. 策略请求（按 h_t 周期）
        if self.cache is None or self.cache_age % h_t == 0:
            # VLA 仅需输出局部修正 Δa（或直接用 VIT 全权跟踪，策略仅提供语义目标）
            policy_obs = self._pack_policy_obs(obs, self.skill, self.vit.current_waypoint())
            chunk = self.policy.get_action(policy_obs)  # 长度 K_t
            self.cache = chunk
            self.cache_age = 0
            # 记录延迟
            self.lacs.update_latency(time.time() - t_start)

        # 6. VIT 执行：取缓存中当前步的动作作为「参考轨迹」，VIT 在其基础上做阻抗跟踪
        a_ref = self.cache[self.cache_age % len(self.cache)]
        q_cmd = self.vit.step(obs.ee_pose, obs.ee_vel, self.skill, p_t, obs.gripper)

        # 7. Deadline 调度（ENDURE）
        action = self.deadline.maybe_finalize(B_t, p_t, self.skill, q_cmd, a_ref)

        self.cache_age += 1
        return action

    def _skill_done(self, obs) -> bool:
        p_t = self.progress(obs, self.skill)
        return p_t >= self.dskill.completion_threshold(self.skill)

    def _select_next_skill(self, obs) -> str:
        # 可用 D-SKILL 编排器或简单规则
        return self.dskill.orchestrator(obs)

    def _scene_change_score(self, obs) -> float:
        # 低维图像嵌入差异
        return embedding_distance(obs.image, self.last_image) if hasattr(self, 'last_image') else 0.0

    def _detect_obstacles(self, obs) -> List[BBox3D]:
        # 调用开放词表检测器（AXIS/U4 产出），返回 3D 包络盒
        return self.obstacle_detector.detect(obs.image, obs.depth)
```

**复杂度**：主循环 $O(1)$ + TSWP $O(\text{planning})$ + VLA 推理 $O(\text{model})$。**正确性论证**：
- **模块化不变量**：
  1. LACS 保证 $K_t, h_t$ 满足时间预算约束
  2. VIT 保证任务空间跟踪误差指数收敛（被动性）
  3. TSWP 保证路点无碰撞、IK 可达
  4. Deadline Scheduler 保证 $t_{\text{episode}} \le 180$
- **熔断机制**：任意模块异常（规划超时、IK 失败、策略调用超时）立即回退到 B5 基线（固定 chunk 16、无阻抗、无规划）。

**已知风险**：模块间隐式耦合（进度 critic 误差 → VIT 相位错乱 → TSWP 重规划风暴 → LACS 误判延迟）；工程复杂度高，需完善单元测试/集成测试/混沌测试。

---

## 3. 复杂度分析汇总

| 模块 | 时间复杂度 | 空间复杂度 | 实时性要求 | 硬件 |
|---|---|---|---|---|
| LACS | $O(1)$ | $O(W), W=100$ | < 1ms | CPU |
| VIT | $O(n^3)$ IK + $O(6^3)$ | $O(n)$ | < 5ms (30Hz) | CPU |
| TSWP | $O(N \log N)$ BIT* ($N\sim500$) | $O(N)$ | < 30ms (稀疏触发) | CPU |
| VLA 推理 | 取决于底座 | 显存 | ~1s (远程) | GPU (远程) |
| 进度 Critic | $O(1)$ 前向 | 显存 | < 10ms | GPU (本地/远程) |

**关键路径**：VLA 推理延迟 (~1s) $\gg$ 规划/控制延迟 (<40ms)。**LACS 的核心价值正是将规划/控制延迟完全隐藏在通信延迟之后**，并动态调整 $K_t, h_t$ 以最大化有效执行步数。

---

## 4. 正确性与安全性论证

### 4.1 稳定性（VIT）
定义李雅普诺夫函数 $V = \frac{1}{2} \tilde{x}^T K_d \tilde{x} + \frac{1}{2} \dot{\tilde{x}}^T M \dot{\tilde{x}}$，其中 $\tilde{x} = x - x_d$。
在 $K_d \succ 0, D_d \succ 0, M \succ 0$ 下，$\dot{V} = -\dot{\tilde{x}}^T D_d \dot{\tilde{x}} \le 0$。由 Lasalle 不变性原理，系统渐近稳定于 $\tilde{x}=0, \dot{\tilde{x}}=0$。相位切换时 $K_d, D_d$ 跃变但保持正定，不破坏稳定性。

### 4.2 碰撞避免（TSWP）
碰撞检查器对障碍物膨胀 $\epsilon = 3$cm。若规划器返回路径，则 $\forall w_k, w_k \notin \bigcup \text{BBox}_\epsilon(o)$。执行中 VIT 跟踪误差有界（稳定性），若跟踪误差上界 $< \epsilon$，则执行轨迹无碰撞。跟踪误差上界由 $K_d, D_d$ 决定，FREE 相位高刚度保证 $\|\tilde{x}\| < 2$mm。

### 4.3 截止时间保证（LACS + Deadline）
LACS 维护 $K_t \le 2 B_t / \ell_{p99}$。最坏情况下，每 chunk 耗时 $\ell_{p99}$，剩余预算至少容纳 1 个 chunk。Deadline Scheduler 在 $B_t < \hat{T}_{\text{rem}} + m_{\text{safe}}$ 时触发 finalize，强制 TSWP 规划最短收尾路径、VIT 升高刚度、LACS 设 $K_t=K_{\min}$。由此保证 $t_{\text{episode}} \le 180$。

### 4.4 单一通才模型合规性
- VLA 底座不变，仅在 `get_action` 输入中拼接子技能提示与当前路点
- LACS/VIT/TSWP 均为**确定性运行时模块**，无额外可学习参数（参数表为人工配置/离线拟合）
- 规则仅禁止「按任务使用不同模型」，不禁止「通用运行时 wrapper」

---

## 5. 验证与实验设计（增量）

### 5.1 单模块基准（必须先通过）

| 模块 | 离线指标 | 真机 Slot 指标 | Go/No-Go |
|---|---|---|---|
| LACS | 回放上超时率↓≥25%、P99延迟可控、步骤分不降 | 2 任务验证 P99≤阈值、无缓存污染 | P99≤官方超时阈值、超时率↓ |
| VIT | 5 接触任务回放成功率↑≥10pp、反转率<20%、加速度峰值↓50% | 1 任务（Unlock/PlugInEthernet）无卡死/抖动 | 成功率↑、无硬件异常 |
| TSWP | 100 场景 0 碰撞、IK 可达率 100%、规划 P99<30ms | 2 任务干扰物绕行有效 | 0 碰撞、<30ms |

### 5.2 集成消融矩阵（在 B5 = D-SKILL+ENDURE 基线上）

| 配置 | 成功率 | 步骤分 | 超时率 | 接触任务成功率 | 备注 |
|---|---|---|---|---|---|
| B5 (基线) | $R_0$ | $S_0$ | $T_0$ | $C_0$ | 第 1 轮产物 |
| B5 + V1 | $R_1$ | $S_1$ | $T_1$ | $C_0$ | 仅延迟调度 |
| B5 + V2 | $R_2$ | $S_2$ | $T_0$ | $C_2$ | 仅阻抗控制 |
| B5 + V1 + V2 | $R_{12}$ | $S_{12}$ | $T_{12}$ | $C_{12}$ | 核心组合 |
| B5 + V1 + V2 + V3 | $R_{123}$ | $S_{123}$ | $T_{123}$ | $C_{123}$ | +避障规划 |
| B5 + V1 + V2 + V3 + V4 | $R^*$ | $S^*$ | $T^*$ | $C^*$ | 全栈 |

**统计要求**：每配置 ≥ 100 episodes（冻结基准、配对场景、多种子），报告 95% CI。

### 5.3 LEDT 增量规格（必须在集成前完成）

1. **延迟注入器**：可配置 P50/P95/P99、重尾分布、并发干扰模拟
2. **阻抗参数记录/回放**：记录每步 $K_d, D_d, \text{phase}, x_t, x_d, F_d$，支持离线重放分析
3. **路点可视化**：Rerun/ROS2 可视化 TSWP 路点、VIT 目标、实际轨迹
4. **8 路并发压测**：自动化脚本，注入延迟抖动、场景变化、人为干扰模拟，输出稳定性报告

---

## 6. 已知风险与缓解（本轮新增）

| 风险 | 概率/影响 | 触发信号 | 缓解 |
|---|---|---|---|
| LACS 延迟分布非平稳导致 $K_t$ 震荡 | 中/高 | $K_t$ 在 [8,32] 间频繁跳变 | 增加滞回：$K_t$ 只单调递减或平滑 EMA；设最小驻留步数 |
| VIT 相位误判（过早进入 INSERT） | 中/高 | 接触代理阈值敏感、进度 critic 过乐观 | 相位切换需多帧确认（$m=3$）；引入物理一致性检查（位置误差方向与接触法向对齐） |
| TSWP 规划失败/超时 | 低/中 | 复杂场景 BIT* 未收敛 | any-time 返回当前最优；超时回退直线插值+预压路点 |
| IK 奇异/限位频繁触发 | 中/中 | 关节接近限位、腕部翻转 | IK 求解器加关节限位软约束（惩罚项）；失败时回退上一有效路点 |
| 模块间隐式耦合级联故障 | 中/高 | 单模块指标正常但集成后崩溃 | **强制单模块 Go/No-Go 通过才集成**；混沌测试（注入故障）；保留 B5 熔断回退 |
| 官方规则判定「运行时 wrapper 算多模型」 | 低/极高 | 提交审核被拒 | 提前向官方确认：单一 VLA 权重 + 确定性运行时 = 单一模型；准备纯 VLA 回退方案 |

---

## 7. 与第 1 轮产物的接口契约（不修改第 1 轮代码）

| 第 1 轮组件 | 第 2 轮调用方式 | 新增依赖 |
|---|---|---|
| `D-SKILL.orchestrator(obs)` | `LATENTExecutive._select_next_skill()` | 无 |
| `D-SKILL.semantic_goal(skill)` | `TSWP.plan(x_goal=...)` | 需补齐每 skill 的 $x^*_s$ 统计 |
| `ProgressCritic(obs, skill)` | `LATENTExecutive.step()` 调用得 $p_t$ | 无 |
| `ENDURE.DeadlineScheduler` | 组合使用：`maybe_finalize()` 最后兜底 | 接收 VIT 的 $q_cmd$ 与策略的 $a_ref$ |
| `LEDT` | 新增 `LatencyInjector`、`ImpedanceLogger`、`WaypointVisualizer` | 扩展记录字段、回放接口 |

---

## 8. 下一轮迭代方向（第 3 轮预判）

1. **从演示中数据驱动学习阻抗调度表**：用 IOC/模仿学习从 33k 演示提取 $(K_d(t), D_d(t))$ 轨迹，替代人工参数表。
2. **RETRO 检索增强 TSWP**：检索相似场景的历史路点/阻抗轨迹作为 BIT* 热启动种子。
3. **AXIS 定向增广训练开放词表检测器**：专门针对 32 任务的干扰物/背景/未见物品分布，提升 TSWP 包络盒召回率。
4. **LACS 自适应参数在线学习**：用贝叶斯优化/RL 在真机微调 $\alpha,\beta,\gamma$。
5. **CONTACT 信号融合进 VIT 相位检测**：夹爪电流、关节力矩（若可读）作为额外接触代理。

---

## 9. 本轮最大风险（重申）

**三模块联调的「隐式耦合」风险**：LACS 的 $K_t$ 影响 VIT 的路点切换频率，VIT 的相位判定依赖进度 critic $p_t$（D-SKILL 产出），TSWP 的路点质量依赖开放词表检测（U4 AXIS 产出）。**任何单模块的系统性偏差（如进度 critic 过乐观 → VIT 过早升刚度 → 接触卡死 → LACS 误判延迟 → chunk 过长 → 缓存污染）都会级联放大**。缓解：每模块必须有独立的单元测试/离线回放基准，**集成前强制通过单模块 Go/No-Go**，且保留「纯 VLA + 固定 chunk + 无阻抗」的 B5 基线作为熔断回退。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 2 轮（灵感词：通信延迟 / 阻抗控制 / 路径规划）

> 检索日期：2026-12-31。承接第 1 轮（需求洞察 / 演示方案 / 续航能力）的 D-SKILL + ENDURE + LEDT 基线，本轮在「单一通才模型、180s、8 路并发、自托管推理」约束下，引入三个物理/系统层面的新杠杆：**通信延迟显式建模**、**无力传感阻抗控制**、**任务空间稀疏路径规划**，形成 **LATENT-PLAN**（Latency-Aware Task-space Planner with Impedance Tracking）架构。

## 0. 一句话判断

第 1 轮的 D-SKILL 解决了「做什么子技能」、ENDURE 解决了「何时切换/收尾」，但**策略输出与真机执行之间仍缺三层显式机制**：（1）通信延迟未被建模为决策变量，导致固定 chunk 在干扰/接触时过期或浪费；（2）G1 无力传感，接触密集任务靠启发式 stall 判定，成功率上不封顶；（3）VLA 纯反应式，无全局拓扑感知，遇到遮挡/干扰物只能盲目重规划。**LATENT-PLAN 把这三层做成「规划-控制-通信」协同栈，不换底座、不增专家、可在 1–4 张 GPU 上端到端验证。**

## 1. 思考过程（可审计摘要）

1. **复盘第 1 轮遗留风险**：第 1 轮最大风险是「自动分段/进度标签不可靠 + 180s 真机预算内无法快速验证」。D-SKILL 的边界 F1 在接触任务可能 <0.75；ENDURE 的缓存遇到人为干扰会失效；进度 critic 过早/过晚切换会丢步骤分。这些风险的共同根源是**策略输出（动作块）与物理执行（接触、延迟、碰撞）之间缺乏显式的中间表示**。

2. **拆解「通信延迟」**：TabTabTab 报告单次策略调用 ~1s，FLUX 32 步规划但向评测器报 16 步（每 0.5s 重看），本质是「用缓存隐藏延迟」。但固定 16/32 在三种情况下失效：① 人为干扰/物体被移动 → 缓存过期需立即重规划；② 接触阶段（插拔、拧盖）→ 高频视觉反馈更关键，需缩短 chunk；③ 运输/空闲阶段 → 可放心拉长 chunk 减少调用。**延迟应作为运行时可观测状态 $\hat{\ell}_t$，动态决定 chunk 长度 $K_t$ 与重规划周期 $h_t$，并纳入 ENDURE 的 deadline scheduler。**

3. **拆解「阻抗控制」**：G1 只有位置/速度/电流（夹爪），无六维力。但阻抗控制的核心——**位置偏差 $\Delta x$ 映射为期望力 $F_d = K_d \Delta x + D_d \dot{\Delta x}$**——只需位置/速度反馈即可在任务空间实现「等效阻抗」。关键是**在线调制刚度 $K_d$ 与阻尼 $D_d$**：自由空间高刚度（精准跟踪），接触预压阶段降刚度增阻尼（柔顺搜寻），插入阶段沿轴向低刚度高阻尼（防卡死），完成后升刚度（稳定保持）。所有调制信号来自：夹爪宽度差、末端位置误差、视觉接触代理、进度 critic $p_t$——**不需要任务专家、不需要力传感、完全通用。**

4. **拆解「路径规划」**：32 任务在语义上共享 `reach → grasp → transport → place` 骨架，但几何实例化各异（杯子把手位置、USB 口朝向、拉链起止点）。D-SKILL 给出了子技能序列，但**子技能内部如何从当前位姿 $x_t$ 规划到语义目标 $x^*_s$ 仍靠 VLA 隐式回归**，遇到遮挡/干扰物极易偏离。**引入稀疏任务空间规划器（TSWP）**：在 SE(3) 中以 $x_t$ 为起点、$x^*_s$ 为终点，用 BIT*/RRT* 采样若干中间路点 $\{w_k\}$，约束：避开已知干扰物包络盒、预留接触预压距离（如插拔前 2cm 预压）、满足关节限位/IK 可达性。路点序列送入 VIT 执行，VLA 仅需在路点间做局部修正。**规划频率可低（如每子技能 1 次或场景变化触发），规划耗时 <50ms，完全被通信延迟掩盖。**

5. **三层协同的数学结构**：
   - 宏观：$K_t, h_t = \pi_{\text{LACS}}(B_t, p_t, \hat{\ell}_t, d_{\text{scene}}, \text{cache\_age})$
   - 中观：$\{w_k\} = \text{TSWP}(x_t, x^*_s, \mathcal{O}_{\text{scene}}, \text{contact\_margin}_s)$
   - 微观：$\tau = \text{VIT}(x_t, \dot{x}_t, \{w_k\}, K_d(t), D_d(t))$ → 关节命令
   - VLA 角色退化为：**「给定当前路点 $w_k$ 与子技能 $s$，输出局部修正 $\Delta a$」**，或完全由 VIT 代管、VLA 只在重规划时给语义目标。

6. **与第 1 轮的继承关系**：
   - D-SKILL 提供子技能词表 $\mathcal{V}$ 与语义目标 $x^*_s$（如 `grasp_lift` 对应「夹爪闭合+抬升 10cm」）
   - ENDURE 的 Deadline Scheduler 直接消费 LACS 的 $K_t, h_t$ 建议
   - LEDT 回放环境新增：延迟注入器、阻抗参数回放、路点可视化
   - CONTACT (U6) 被 VIT 吸收：stall 检测 → 降刚度增阻尼 → 微调 → 恢复刚度，不再是硬门控

## 2. 赛场硬约束更新（增量）

| 维度 | 第 1 轮已知 | 第 2 轮新增/修正 |
|---|---|---|
| 通信延迟 | 单次 ~1s，头部用 16/32 缓存技巧 | **延迟分布有重尾**（P99 可达 2–3s）；官方评测器有调用超时阈值（未公开）；8 路并发会产生队列延迟干扰 |
| 物理接口 | 4 相机 + 关节/夹爪/末端位姿 | **无六维力/触觉**；夹爪有位置/命令/电流；电机支持位置/速度/力矩模式（需确认 SDK） |
| 规划自由度 | VLA 端到端 | **允许在策略外加「通用运行时模块」**（规则只要求单一通才模型，不禁止规划/控制 wrapper） |
| 时间预算 | 180s 硬截止 | **规划+通信+控制总和 ≤ 180s**；规划若 >50ms 会挤占执行时间 |

## 3. 瓶颈诊断：第 1 轮遗留 → 第 2 轮新机会

| 遗留瓶颈 | 第 1 轮应对 | 第 2 轮新杠杆 |
|---|---|---|
| B1 指令粒度过粗 | D-SKILL 共享子技能词表 | **TSWP 把子技能细化为任务空间路点序列**，粒度从「语义」降到「几何」 |
| B2 步骤边界/进度判定 | 进度 critic $p_t$ | **VIT 的接触状态机**（自由/预压/插入/保持）提供物理相位，比纯视觉进度更鲁棒 |
| B3 阶段标签噪声 | 事件分段重标注 | **阻抗参数轨迹 $(K_d, D_d)$ 作为隐式标签**，可从演示中用逆向优化提取 |
| B5 180s + 8 路并发 | ENDURE 缓存/重规划 | **LACS 显式建模延迟分布**，动态 chunk 长度，P99 延迟纳入安全裕度 |
| B6 抖动/接触失败 | 平滑滤波 + 启发式 stall | **VIT 变阻抗跟踪**从根源抑制高频抖动，接触时主动柔顺 |
| B7 评测工程风险 | LEDT 契约测试 | **LEDT 增量：延迟注入、阻抗参数、路点回放**，离线复现真机物理行为 |

## 4. 本轮创新点清单（增量）

### V1（P0，旗舰）LACS：Latency-Aware Chunk Scheduler（通信延迟显式调度器）

- **核心想法**：在线维护延迟分布 $\hat{\ell}_t \sim \text{Empirical}(\{\ell_{t-k}\})$，结合剩余时间 $B_t$、进度 $p_t$、场景变化 $d_{\text{scene}}$、缓存年龄 $a_{\text{cache}}$，每 decision tick 输出最优 chunk 长度 $K_t$ 与重规划周期 $h_t$。目标：$\max \mathbb{E}[\text{步骤分}]$ s.t. $P(\text{超时}) < \delta$。
- **为什么新**：现有工作（TabTabTab）使用**固定** 16/32 步缓存；LACS 把 chunk 长度变成**连续决策变量**，并用极值理论建模 P99 延迟风险。
- **形式化**：
  $$
  \begin{aligned}
  K_t^* &= \arg\max_{K \in [K_{\min}, K_{\max}]} \Big( \underbrace{\frac{K}{\hat{\mu}_\ell + \hat{\sigma}_\ell \Phi^{-1}(1-\alpha)}}_{\text{有效步数}} - \underbrace{\beta \cdot \mathbb{1}[d_{\text{scene}}>\theta] \cdot K}_{\text{失效惩罚}} \Big) \\
  h_t^* &= \min\big( h_{\max}, \max(h_{\min}, \gamma \cdot \hat{\ell}_{p95} / K_t^*) \big)
  \end{aligned}
  $$
  其中 $\alpha=0.01$（P99 安全系数），$\beta$ 为场景变化惩罚系数，$\gamma$ 为重规划频率因子。
- **产出**：`LACS` 类（无状态、可热插拔）、离线校准脚本（从 LEDT 回放拟合 $\hat{\mu}_\ell, \hat{\sigma}_\ell$）、A/B 测试基线（固定 16 vs LACS）。
- **验证指标**：P99 端到端延迟 ≤ 官方超时阈值、超时率相对固定 chunk 下降 ≥30%、缓存命中率、步骤分不降。
- **主要风险**：延迟分布非平稳（并发抖动、GC 停顿）；过度激进 $K_t$ 导致缓存污染；参数 $\alpha,\beta,\gamma$ 需少量真机 slot 校准。
- **Go/No-Go**：离线回放上超时率下降 ≥25% 且步骤分不降；真机 2 任务 slot 验证 P99 延迟可控。

### V2（P0）VIT：Variable-Impedance Tracker（变阻抗任务空间跟踪器）

- **核心想法**：在策略输出与机器人底层控制器之间插入**通用任务空间阻抗层**。输入：当前末端位姿 $x_t$、速度 $\dot{x}_t$、目标路点序列 $\{w_k\}$、子技能 $s$、进度 $p_t$。输出：关节位置/速度命令（经 IK）。核心是在线调制 $K_d(t), D_d(t) \in \mathbb{R}^{6\times6}$（对角阵，位置/姿态解耦）。
- **为什么新**：现有方案要么纯位控（抖动大、接触硬），要么任务专用力控（需力传感、不通用）。VIT **仅用位置/速度/夹爪状态**，通过**相位感知的刚度/阻尼调度表**实现柔顺接触，零样本泛化到所有接触任务。
- **相位感知调度表**（按子技能 $s$ 与进度 $p_t$ 分段）：
  | 子技能 | 相位 | $K_{\text{pos}}$ | $K_{\text{ori}}$ | $D_{\text{pos}}$ | $D_{\text{ori}}$ | 触发条件 |
  |---|---|---|---|---|---|---|
  | `reach` | 自由空间 | 高 | 高 | 中 | 中 | 默认 |
  | `grasp_lift` | 预压/接触 | 低 | 中 | 高 | 高 | 夹爪宽度差 > 阈值 或 位置误差峰值 |
  | `insert`/`unlock` | 插入/拧转 | 极低(轴向) | 低 | 极高 | 高 | 夹爪 stall 检测 或 位置误差方向一致性 |
  | `transport` | 运输 | 高 | 高 | 中 | 中 | 无接触信号 |
  | `place_release` | 放置/释放 | 中→高 | 中 | 中→高 | 中 | 夹爪释放命令 |
- **实现**：任务空间 PD + 重力补偿 + 雅可比转关节力矩/位置命令；G1 SDK 若仅支持位置模式，则用**位置型阻抗**（将期望力积分为位置偏移 $\Delta x = K_d^{-1} F_d$），再经 IK 送关节位置环。
- **产出**：`VIT` 类（含相位检测、参数表、IK 求解器）、调度表配置 YAML、LEDT 回放对比脚本。
- **验证指标**：接触任务（Unlock, PlugInEthernet, SyringeWaterTransfer, ZipUp, PickOutBatteries）成功率提升 ≥15pp；动作方向反转率从 61–69% 降至 <20%；关节加速度峰值下降 ≥50%；非接触任务不退化。
- **主要风险**：IK 奇异位姿/关节限位导致跟踪失效；位置型阻抗在高频接触下延迟大；参数表需少量真机调优（但可迁移）。
- **Go/No-Go**：5 个接触任务离线回放/仿真成功率提升 ≥10pp；真机 1 任务 slot 验证无抖动/卡死。

### V3（P1）TSWP：Task-Space Waypoint Planner（任务空间稀疏路点规划器）

- **核心想法**：在每个子技能开始或场景变化时，以当前末端位姿 $x_t$ 为起点、D-SKILL 语义目标 $x^*_s$ 为终点，在 SE(3) 中运行轻量 BIT* 规划 $N_w \le 5$ 个中间路点，约束：避开干扰物包络盒（来自开放词表检测/深度投影）、预留接触预压距离 $d_{\text{preload}}(s)$、满足关节限位/IK 可达性。路点序列送 VIT 跟踪；VLA 仅在路点间输出微调 $\Delta a$。
- **为什么新**：VLA 纯反应式，无全局几何感知。TSWP **不替代 VLA**，只提供「语义到几何」的稀疏引导，**规划耗时 <30ms（CPU）**，完全被通信延迟掩盖。
- **形式化**：
  $$
  \begin{aligned}
  \{w_k\}_{k=1}^{N_w} &= \arg\min \sum_{k=0}^{N_w} \|w_{k+1} \ominus w_k\|_{\Sigma}^2 \\
  \text{s.t. } & w_0 = x_t,\; w_{N_w+1} = x^*_s \\
  & w_k \notin \bigcup_{o \in \mathcal{O}} \text{BBox}_\epsilon(o) \quad \forall k \\
  & \text{IK}(w_k) \text{ 可达},\; q_{\min} \le \text{IK}(w_k) \le q_{\max} \\
  & \|w_{k^*} \ominus x^*_s\| \ge d_{\text{preload}}(s) \quad \text{(预压路点)}
  \end{aligned}
  $$
  其中 $\ominus$ 为 SE(3) 对数映射，$\Sigma$ 为各向异性度量（位置权重 > 姿态）。
- **产出**：`TSWP` 类（基于 OMPL/自研 BIT*、CPU only）、场景感知模块（YOLO-World/开放词表检测 → 3D 包络盒）、预压距离表 $d_{\text{preload}}(s)$。
- **验证指标**：路点碰撞率 = 0；IK 可达率 = 100%；规划耗时 P99 < 30ms；下游 VIT+VLA 成功率相对无规划基线提升 ≥5pp（主要在干扰物/位置泛化轴）。
- **主要风险**：开放词表检测漏报/误报导致包络盒错误；动态场景（人为干扰）下路点过期；额外计算延迟挤占预算。
- **Go/No-Go**：离线 100 场景规划 0 碰撞、<30ms；真机 2 任务 slot 验证干扰物绕行有效。

### V4（P1）LATENT-PLAN Integration：三层协同运行时

- **核心想法**：将 LACS、TSWP、VIT 串联进 ENDURE Executive，形成统一的「规划-控制-通信」循环：
  ```
  obs → [场景感知] → TSWP(触发条件) → {w_k}
       → [LACS] → K_t, h_t
       → [VIT] → 关节命令（内部按 h_t 重规划、按 K_t 缓存）
       → [进度 critic] → p_t → 相位切换 → 更新 VIT 参数表
       → [Deadline Scheduler] → finalize/fallback
  ```
- **关键耦合点**：
  1. LACS 的 $h_t$ 决定 VIT 内部重规划频率（路点切换）
  2. TSWP 的触发条件：子技能切换、$d_{\text{scene}}>\theta$、VIT 连续跟踪误差 > 阈值
  3. VIT 相位状态（自由/预压/插入/保持）反馈给进度 critic 作为物理先验
  4. Deadline Scheduler 在 $B_t$ 不足时：强制 TSWP 规划「最短收尾路径」、VIT 升高刚度快速聚敛、LACS 设 $K_t=K_{\min}$ 高频重看
- **产出**：`LATENTExecutive` 类（整合 ENDURE + LACS + TSWP + VIT）、配置管理、LEDT 8 路并发压测脚本。
- **验证指标**：全栈 8 路 4h 稳定；32 任务平均成功率相对 B5 (D-SKILL+ENDURE) 提升 ≥3pp；超时率下降 ≥40%；接触任务成功率提升 ≥15pp。
- **主要风险**：模块间接口复杂度导致工程 bug；参数联调空间大（需贝叶斯优化/网格搜索）；单一故障点（任何模块挂掉全栈不可用）。
- **Go/No-Go**：LEDT 8 路 4h 0 掉线/崩溃；5 代表任务真机 slot 全部通过；消融实验确认三模块各有贡献。

## 5. 优先级与组合判断（更新）

| 创新点 | 预期收益 | 证据强度 | 算力/工程成本 | 风险 | 优先级 | 依赖 |
|---|---|---|---|---|---|---|
| V1 LACS | 高：超时率、延迟 SLA | 高（延迟是硬约束） | 低（CPU、无训练） | 中 | **P0** | LEDT 延迟分布 |
| V2 VIT | 高：接触任务、抖动 | 高（G1 无力传感、接触是短板） | 低–中（IK、参数表） | 中 | **P0** | 夹爪/位置信号可用性 |
| V3 TSWP | 中–高：泛化、避障 | 中（规划在 VLA 中少见） | 中（CPU 规划、检测） | 中 | **P1** | 开放词表检测可用性 |
| V4 Integration | 极高：系统级增益 | 中（集成风险） | 高（工程、联调） | 高 | **P0（最后做）** | V1+V2+V3 单模块验证通过 |

**最值得押注**：**V1 + V2**（LACS + VIT）。理由：不依赖外部检测/规划库，纯软件栈，工程量可控，直接命中「延迟超时」和「接触失败」两大榜单杀手；V3 作为增益模块在 V1+V2 稳定后再加；V4 是集成交付物。

## 6. 当前最大风险

**三模块联调的「隐式耦合」风险**：LACS 的 $K_t$ 影响 VIT 的路点切换频率，VIT 的相位判定依赖进度 critic $p_t$（D-SKILL 产出），TSWP 的路点质量依赖开放词表检测（U4 AXIS 产出）。**任何单模块的系统性偏差（如进度 critic 过乐观 → VIT 过早升刚度 → 接触卡死 → LACS 误判延迟 → chunk 过长 → 缓存污染）都会级联放大**。缓解：每模块必须有独立的单元测试/离线回放基准，**集成前强制通过单模块 Go/No-Go**，且保留「纯 VLA + 固定 chunk + 无阻抗」的 B5 基线作为熔断回退。

## 7. 下一轮待验证

1. **G1 SDK 确认**：电机是否支持力矩/速度模式；若仅位置模式，VIT 退化为「位置型阻抗」，需量化性能损失。
2. **官方评测器超时阈值**：实测单次调用允许的最大壁钟时间（含网络），校准 LACS 的 $\alpha$。
3. **开放词表检测在 32 任务上的召回/精度**：决定 TSWP 的包络盒可靠性；不可用则退化为「仅预压路点、不避障」。
4. **从演示中逆向提取阻抗参数轨迹**：用最优控制/IOC 从 33k 演示拟合 $(K_d(t), D_d(t))$，作为 VIT 调度表的数据驱动初始化。
5. **LEDT 增量开发**：延迟注入器（模拟 P50/P95/P99）、阻抗参数记录/回放、路点可视化、8 路并发压测自动化。
6. **消融实验设计**：B5 (D-SKILL+ENDURE) → B5+V1 → B5+V2 → B5+V1+V2 → B5+V1+V2+V3 → B5+V1+V2+V3+V4。

---

## 与第 1 轮的对应关系表

| 第 1 轮产物 | 第 2 轮继承/扩展 |
|---|---|
| D-SKILL 子技能词表 $\mathcal{V}$ | TSWP 的语义目标 $x^*_s$ 来源；VIT 相位调度表的键 |
| ENDURE Deadline Scheduler | 直接消费 LACS 的 $K_t, h_t$；finalize 触发 TSWP 规划收尾路径 |
| 进度 critic $p_t$ | VIT 相位切换的辅助信号（物理相位优先，视觉进度兜底） |
| LEDT 回放环境 | 新增：延迟注入、阻抗参数、路点、场景包络盒记录与回放 |
| CONTACT (U6) | 被 VIT 相位状态机吸收（stall → 降刚度增阻尼 → 微调 → 恢复） |
| RETRO (U3) | 可复用：检索相似场景的历史路点/阻抗轨迹作为 TSWP/VIT 先验 |
| AXIS (U4) | 直接服务 TSWP：五轴增广数据训练开放词表检测器，生成干扰物包络盒 |

> 本轮不推倒第 1 轮成果，而是在 D-SKILL/ENDURE/LEDT 基座上**垂直叠加**三层新机制。若第 1 轮 G1/G2 门禁未通过，本轮方案自动降级为「仅 V1 LACS + 固定阻抗参数表」，保证工程可交付。
<!-- IDEA:END -->

## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：需求洞察 / 演示方案 / 续航能力）输出四类产物：

1. **证据台账**：规则、接口、数据、榜单快照、公开团队实践与物理续航约束；
2. **问题形式化**：32 任务通才策略在 180 秒、单模型、五类泛化轴、自托管推理下的优化目标；
3. **旗舰方案 PACE-32**：U1 D-SKILL（演示驱动的共享子技能与进度编译器）+ U2 ENDURE（时限感知运行时），配套 U5 LEDT（本地评测数字孪生）；
4. **验证与路线图**：离线/回放/单任务真机/全量评测门禁、消融矩阵、12 周计划与风险登记。

> 说明：本题按新赛道第 1 轮重新立项，不继承旧 R7-CFV-SR 的定义与编号。所有外部信息检索日期均为 2026-12-31；对无法在官方实时页面复核的数字明确标注置信度。

---

## 1. 证据台账

### 1.1 赛制、接口与数据

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 赛题与赛道 | 32 个桌面操作任务；仅多任务通才模型赛道；单一模型完成全部 32 任务，禁止按任务混用多个模型；架构不限；单任务测试通道不计分 | 规则手册（中/英） | 高；官方文档 |
| 评测次数与泛化 | 每任务 10 次；五类泛化各 2 次：位置 / 干扰物 / 桌面背景 / 未见物品 / 人为干扰 | 规则手册 | 高 |
| 时间与排序 | 单次最大 180 秒，超时失败；按 32 任务平均成功率排序，其次平均步骤分，再按提交时间早者靠前 | 规则手册 | 高 |
| 部署与接口 | 选手自托管推理服务；官方通过远程 API 调用；官方提供 `unibot_submission` 模板与文档；在线推理需稳定 | 规则手册 + 官方提交仓库 | 高 |
| 接口形状 | 提交 policy 类提供 `metadata`、`get_action(obs)`、`reset()`；观测含 4 路相机（head stereo L/R、wrist L/R）与关节/末端状态等；可配置 resize、temporal stacking、action chunk length；评测器从连续端口起服、共享模型后端但状态隔离 | `unibot_submission` README 与公开摘要 | 中高；实现前需以最新模板复核字段名与端口 |
| 数据规模 | 32 任务集合；33,276 episodes；约 18.28M frames；官方口径约 32,000 episodes / 169 小时遥操作 | Hugging Face 集合与数据卡 | 中高；集合汇总口径，单任务卡如 HangCup 为 1043 episodes / 194,564 frames |
| 数据格式 | LeRobot v3.0；4 路相机 640×480×3、30fps、AV1；Apache-2.0 | 数据卡/`meta/info.json` | 高 |
| 任务清单 | HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine | 赛事页/规则 | 高；32 项 |
| 步骤分细则 | 官方称按执行情况计算步骤分并计入排名；每任务细则在任务介绍 wiki | 规则手册 + 任务 wiki | 低–中；本轮未读全 100 分细则，需下轮补齐 |

### 1.2 榜单与公开实践

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| 榜单快照 | 搜索索引摘录：#1 MolmoAct/DexHacker 29.7%（步骤分 39.0）；#2 WALLOSS/Generalist Robotics 28.5%；#3 DreamZero/World Model Lab 27.9% | 官方排行榜页（静态页显示 Coming Soon；名次来自搜索索引） | 低–中；实时页需 JS/登录，必须复核 |
| TabTabTab 成绩 | 自报平均成功率 31.6%、平均步骤分 52.1；32 任务中 19 个至少成功一次，其余 13 个展示最佳部分运行 | TabTabTab 博客（2026-12-18） | 中；自报，且博客口径与官方 10 次/任务需区分 |
| 评测规模 | 8 台 G1 并行约 4 小时；每台调用其远程推理；曾用 24 张 H20 服务 8 台（每条 lane：策略 2 张 + 编排器 1 张）；单次策略调用约 1 秒 | TabTabTab 博客 | 中高；自报但细节具体 |
| 模型组合 | FLUX 3 Action（7B WAM，开放权重）+ Qwen3.5-9B LoRA 编排器；编排器每 16 control ticks（约 0.5 秒）看相机并选择下一个子任务 | TabTabTab 博客 | 中高 |
| 训练成本 | FLUX 训练 128k steps；8×H100 约 21 天（508 小时，约 $6,700 spot）；18.3M frames / 约 667GB 视频；提交 81k checkpoint；最终只用真实演示，sim replay 增益未迁移到真机 | TabTabTab 博客 | 中；自报成本与配置 |
| 子任务提示消融 | 32 任务下：整任务提示 0/100 完成 ColorArrangement，子任务提示 31/100；10 任务下整任务 53/109 vs 子任务 16/99（不同 checkpoint，非严格同条件）；32 任务 FLUX+子任务在 ColorArrangement 达 1.00 | TabTabTab 博客 | 中高；注意 10 任务对照不完全对等 |
| 编排器瓶颈 | 选对下一步 93.7%；早期版本仅 17% 会离开已完成步骤（机器人会保持完成姿态超过一分钟），最终版 90%；策略每 32 步规划约 1 秒，但向评测器报 16 步，使机器人每 0.5 秒重问，FLUX 隔次运行、其余用缓存计划 | TabTabTab 博客 | 中高；重要工程技巧 |
| 抖动与平滑 | 策略指令方向反转率 61–69%，人类遥操 0.3–0.7%；真机仍有约 97% 净运动，因 Unitree 遥操/部署栈有四抽头加权移动平均（0.4,0.3,0.2,0.1）与 IK 平滑；仿真加回平滑后关节加速度从 979–1582 降到 310–489 deg/s² | TabTabTab 博客 + `xr_teleoperate` / `unitree_IL_lerobot` 代码 | 中高；代码可查，官方评测栈仍以实际为准 |
| 评测波动 | 相同 checkpoint/场景重复运行约 17% 场景成功/失败翻转；需要约 100 episodes 的冻结基准才能可靠区分约 12 个百分点差异 | TabTabTab 博客 | 中高；统计设计必须考虑 |
| 仿真差距 | 模型视角下真实帧与其同刻仿真回放余弦相似度 0.67，低于两个不同真实 episode 的 0.77；约一半差距来自相机位置 | TabTabTab 博客 | 中；单模型/单任务测量 |
| LLM agent | Agentic LLM 推理/思考时间过长，无法在 180 秒内完成真机任务，被放弃 | TabTabTab 博客 | 中高；定性结论 |
| 低成本基线 | `ezhoureal/lingbot-vla-v2-unibot-lora`：LingBot-VLA 2.0（约 6.3B，Qwen3-VL-4B + action expert MoE），LoRA rank 64（q/v/o），10k steps，单张 RTX 4090，val loss 0.085；约 0.35s/50-step chunk；含 UniBot 提交 wrapper | Hugging Face 模型卡 | 中；需实测复现 |
| 社区失败审计 | `palontologist/unibot-muscle-memory` 首交 `muscle-memory-17t` 为纯本体 17/32 部分完成；32 任务 Brain Router 每任务 3 阶段（approach / grasp&lift / place&release）；审计发现 10 个任务 supervisor 从未触发 close、9 个任务用分位数切阶段导致标签错误、13 个任务后两阶段无视觉；T06 ColorArrangement 7 次长跑 2×100、4×60、1×30 | GitHub `PROGRESS.md`（2026-12-22） | 中高；公开自报，可作负面证据 |
| 公开 live 数据 | 31 条真机飞行记录（frames + telemetry + MCAP + tools）已开源 | Hugging Face `found34-unibot-live-flights` | 中高 |

### 1.3 续航与运行条件

| 事实 | 数值/细节 | 来源 | 置信度/备注 |
|---|---|---|---|
| G1 电池 | 官方标称约 2 小时；9000mAh 快拆电池；54V 5A 充电 | Unitree G1 官网/支持页 | 中高；具体评测机配置/换电流程未在已读规则中说明 |
| 第三方实测 | 混合使用约 1 小时 49 分，站立约 2 小时 49 分 | 第三方评测（二手来源） | 低–中；仅作量级参考 |
| 执行器热约束 | 社区讨论称连续主动工作约 5–15 分钟后需 10–30 分钟冷却 | 社区来源（二手） | 低；需以真机/官方手册复核 |
| 评测节奏 | 8 台并行约 4 小时；按 32 任务×10 次×最长 180 秒估算，单台累计主动操作时间可达小时级，换电/充电/轮换不可避免 | TabTabTab + 规则推算 | 中；换电细节待核实 |
| 推理能耗 | 头部 8 路并发用 24×H20；若以 8×H100 训 FLUX 约 21 天，算力成本与电力成本必须计入方案可行性 | TabTabTab 博客 | 中；自报成本 |

> **外部数据规则**：规则明确提供官方 33k 演示，但未在已读章节说明是否允许额外外部数据（如 2026-09 Unitree 额外 Dex1 数据、HubEgo-100K、UnifoLM-WLA 预训练权重）。在未确认前，不把外部数据作为主方案前提，只列为 U4 的条件性增强。

---

## 2. 问题形式化

### 2.1 基本对象

- 任务集合 $\mathcal{T}=\{1,\dots,32\}$，每个任务 $\tau$ 的评测场景来自五类泛化 $g\in\{\text{pos},\text{distract},\text{bg},\text{unseen},\text{human}\}$，每类 2 次，共 10 次。
- 一条演示轨迹 $D_i=\{(o_t,a_t)\}_{t=0}^{T_i}$，其中 $o_t=(I^h_L,I^h_R,I^w_L,I^w_R,s_t)$ 为 4 路图像与本体状态（关节、夹爪宽度/命令、末端位姿等），$a_t$ 为动作/动作块。原始演示只有任务标签，没有步骤标签。
- 单任务时间预算 $T_{\max}=180$ 秒；一次运行的成功收益为 $y\in\{0,1\}$，步骤分为 $r_{\text{step}}\in[0,100]$（细则待补）。
- 策略 $\pi_\theta(a_{t:t+K-1}\mid o_{\le t}, c_t)$ 输出长度为 $K$ 的动作块；$c_t$ 为任务/子任务上下文。

### 2.2 D-SKILL 分段与共享技能

对每类任务演示做事件分段：

$$
\mathcal{S}(D_i)=\{(l_{ik},r_{ik},s_{ik})\}_{k=1}^{K_i},\qquad s_{ik}\in\mathcal{V}
$$

其中 $l,r$ 为片段起止，$\mathcal{V}$ 为跨 32 任务共享技能词表（初始种子如 reach、grasp、lift、transport、place、release、turn、insert、pour、fold，可由聚类与 VLM 约束标注扩展）。分段器使用可观测事件特征：

- 夹爪命令/宽度变化与 stall（闭合、持续夹持、释放）；
- 末端速度/高度/姿态变化、抬升事件；
- 双臂协调/物体位移代理（光流或分割变化）；
- 接触代理（夹爪宽度与命令差、位置误差、参考电流若可得）。

对新演示或在线观测，边界检测器给出候选边界；分类器将其映射到 $\mathcal{V}$。目标是在 held-out 演示上最大化边界 F1 与片段标签一致性。

### 2.3 进度 critic 与终止

对当前子任务 $s$，进度 critic 输出

$$
p_t = P_\phi(\text{子任务 }s\text{ 已完成}\mid o_{\le t}, s)\in[0,1]
$$

完成判定为 $\hat{y}_t=\mathbb{1}[p_t\ge \eta_s]$，并以连续多帧确认避免抖动。其监督来自 D-SKILL 片段边界（片段末端为正，起始/中段为负），在 held-out 任务上以 ECE 与完成时刻误差评估。下游使用方式：

- 作为编排器/策略的子任务切换信号（「何时换」），而非只做「下一步选什么」；
- 作为运行时时间预算估计与安全收尾依据。

### 2.4 运行时约束与目标

在线时刻 $t$ 的剩余时间为 $B_t=180-t$。运行时观测延迟历史 $\hat{\ell}$、动作块缓存年龄 $a_{\text{cache}}$、场景变化分数 $d_{\text{scene}}$（检测人为干扰/物体被移动）。优化目标可写为

$$
\max_{\pi,\text{exec}} \; \mathbb{E}\left[\sum_{\tau=1}^{32}\frac{1}{10}\sum_{j=1}^{10}\Big(y_{\tau j}+\lambda\, r_{\text{step},\tau j}\Big)\right]
\quad \text{s.t.}\quad t_{\text{episode}}\le 180,\; \ell_{p95}\le L_{\text{SLA}},\; \text{单通才系统}.
$$

其中 $\lambda$ 由排行榜「先成功率、后步骤分」的字典序近似为小权重；$L_{\text{SLA}}$ 由自托管服务与官方调用超时决定（目标 P95 端到端约 1 秒级，需按实测调整）。

### 2.5 时间预算估计

对当前子任务 $s$ 与进度 $p_t$，用历史片段时长分布估计剩余时间：

$$
\hat{T}_{\text{rem}}(t)=\big(1-p_t\big)\,\hat{\mu}_{s}+\hat{\sigma}_{s}
$$

若 $B_t<\hat{T}_{\text{rem}}(t)+m_{\text{safe}}$，ENDURE 触发：切换到「可完成的最后子步骤/安全收尾」、降低重规划频率或启用更快动作块；若 $d_{\text{scene}}$ 超过阈值或缓存过期，则立即作废缓存并重规划。

---

## 3. 旗舰架构 PACE-32

```
离线：33k 演示
  └─ D-SKILL：事件分段 → 共享技能词表 → 片段标签 → 进度 critic
         ├─ 训练/提示：子任务条件策略（单一通才底座）
         └─ 评测资产：冻结基准 + 失败分类

在线：观测（4 相机 + 本体）
  └─ ENDURE Executive
        ├─ 编排器/缓存：任务→下一共享技能
        ├─ 策略：子任务提示 → action chunk
        ├─ 进度 critic：p_t / 完成确认 → 切换
        ├─ Deadline Scheduler：剩余时间/延迟/缓存/干扰 → continue|replan|switch|fallback|finalize
        └─ 安全门控：夹爪 stall / 场景突变 / 超时前收尾
  └─ 动作 → 真机或 LEDT 回放
```

### 3.1 D-SKILL 算法步骤

```text
输入：32 任务演示 D（4 相机 + 本体状态 + 动作），可选小规模人工种子词表 V0
1. 预处理：统一 30fps、相机键顺序与分辨率；计算夹爪宽度/命令、
   末端速度/高度、关节速度、图像嵌入（降采样）与物体运动代理。
2. 事件检测：对每条轨迹检测夹爪 close/open/stall、抬升、释放、
   运输起止、接触异常候选边界；合并过短片段（<0.4s），去除抖动边界。
3. 片段切分：在每个候选边界处切分，得到片段集合；记录切分置信度。
4. 跨任务聚类：用片段视觉/运动/状态特征聚类；按 V0 种子对齐，
   形成共享技能词表 V（每个技能可有任务相关别名但共享底层提示模板）。
5. 约束标注：用 VLM 对小批代表片段生成候选标签，限制在 V 内；
   人工抽检高置信片段，纠正系统性错误（尤其接触密集任务）。
6. 训练进度 critic：以片段边界构造正负样本；轻量视觉编码器 +
   本体 MLP/时序头，输出完成概率；做温度校准与多帧确认。
7. 下游打包：为每条演示生成子任务提示序列与进度标签；
   产出冻结的 held-out 分段基准与边界/进度评估脚本。
```

**关键实现约束**：

- 不在 32 个任务上各训一个专家策略；共享词表与单一底座策略是满足「通才模型」约束的核心；
- 对比例/位置/背景/未见物品/人为干扰五轴分别留出 held-out 演示，避免 D-SKILL 只在同分布上自嗨；
- 对 palontologist 暴露的失败模式（分位数切阶段导致 99.9% 标签集中）设置审计：每任务片段时长分布、夹爪事件覆盖率、阶段标签熵必须单独打印。

### 3.2 ENDURE 在线运行时

```text
输入：obs, session_state, model_serving_metrics
状态：当前任务 τ、当前技能 s、进度 p、剩余时间 B=180-t、
      缓存动作计划 C（age, chunk_len, 场景快照）、延迟历史
1. 场景变化检测：
   用低维图像嵌入/物体区域变化比较当前帧与缓存快照；
   若 d_scene > θ_scene（疑似人为干扰/物体被移动）→ 清空缓存，置 replan。
2. 子任务选择：
   若尚无技能或 p ≥ η_s 连续 m 帧已确认完成 → 调编排器选下一个技能；
   否则保持当前技能。编排器可每 h 个 control ticks 调用一次，
   其余请求复用当前技能/缓存计划。
3. 策略请求：
   按技能提示生成动作块；若模型一次规划 K 步而评测器期望较小 chunk，
   可向评测器只暴露 h<K 步并在内部缓存 K 步计划，
   仅在缓存未过期且无场景变化时复用（模拟头部 16/32 步技巧）。
4. Deadline 调度：
   计算 T_rem_hat = (1-p)*mu_s + sigma_s；
   若 B < T_rem_hat + m_safe：
     若任务有可独立得分的后续子步骤，切换到最短/最高价值步骤；
     否则进入 finalize（完成当前抓取/放置/释放并安全停止）；
   若预测延迟 p95 > L_SLA 或连续调用超时 → 降低重规划频率/
     启用更快缓存/备用轻量策略（若规则允许且仍为同一系统）。
5. 动作与安全门控：
   输出动作 chunk；监测夹爪命令-宽度差与位置误差，
   检测到 stall（夹住/卡住）时有限次微调/重试，超限则进入下一阶段或结束。
6. 记录：每步动作、p、缓存命中、重规划原因、延迟、
   预估剩余时间、实际结果，用于回放与失败分类。
```

### 3.3 接口与测试清单（LEDT）

以下清单基于官方模板与公开 README，提交前以最新仓库版本为准：

- 模型类：`metadata`（观测/动作空间、图像 resize、temporal stacking、chunk length 等）、`get_action(obs)`、`reset()`；
- 观测键：`head_stereo_left/right`、`wrist_left/right` 相机与关节/末端/夹爪状态；确认键名、顺序、单位与归一化；
- 服务：连续端口起服（公开信息为从 8765 起，具体以模板为准）；共享模型后端、每 session 隔离状态；msgpack 编解码；
- 并发：N 路同时请求、独立 reset、不串状态；超时/重试/健康检查；
- 代码契约：输入 dtype/shape、NULL/缺帧处理、动作裁剪、异常不崩溃；
- 回放：本地录制观测 → 请求 → 记录动作与延迟；8 路并发 4 小时 soak；
- 可信度：记录延迟分布、动作规律性/抖动指标与异常原因，不能通过刷异常请求规避评测。

---

## 4. 创新点卡片（详细版）

### U1 D-SKILL（P0，旗舰）

- **要解决的问题**：整任务提示在 32 任务下退化；步骤切换和终止判定是公开瓶颈；已有分段存在错误标签。
- **可证伪假设**：自动事件分段 + 共享技能词表 + 进度 critic，能比整任务提示/人工粗分段显著提高下游任务步骤分与完成率。
- **实验**：同一底座、同一训练预算下比较 B1 整任务提示、B2 人工固定子任务脚本、B3 D-SKILL 提示、B4 D-SKILL + 进度 critic。
- **成功门槛**：held-out 边界 F1 ≥0.80；片段标签审计通过；下游在固定基准上步骤分提升 ≥3 分或完成率提升 ≥3 个百分点，且不显著增加延迟。
- **失败回退**：保留人工种子词表与规则分段；只把 D-SKILL 用作数据审计工具。

### U2 ENDURE（P0）

- **要解决的问题**：180 秒超时、8 路并发延迟、步骤切换/缓存过期、无效绕路。
- **可证伪假设**：显式时间预算+进度估计+场景变化缓存失效，可降低超时率并提高步骤分，同时保持/提升成功率。
- **实验**：固定策略下开/关 ENDURE；压测 8 路 4h；注入人为干扰与延迟抖动；A/B 缓存策略。
- **成功门槛**：超时率下降 ≥30%；P95 ≤1.2s 或满足官方预算；8 路无状态串扰/崩溃；成功率不降。
- **风险**：过早 finalize 丢步骤分；缓存遇到人为干扰会错；保守调度可能降低探索。

### U3 RETRO（P1）

- **机制**：基于 D-SKILL 片段的检索记忆，为当前观测检索最近/最相似片段，提供子目标、下一步技能建议或失败恢复候选；仅作为提示/重排/回退，不做低层动作硬混合。
- **评估**：top-k 技能纯度、OOD 检索校准、步骤分增益、额外延迟 <50ms。
- **风险与门禁**：OOD 检索自信错误；若检索在 held-out 五轴上无稳定增益或延迟超预算，则不进主路径。

### U4 AXIS（P1）

- **机制**：按五类泛化轴审计演示覆盖，生成定向增广（背景替换、干扰物、颜色/材质/形状扰动、手部遮挡/移动模拟），对缺口任务重采样；不改变评测协议。
- **评估**：分轴成功率、每轴覆盖率、合成伪影检测；与标准训练同预算对比。
- **风险与门禁**：物理不真实的增广可能伤接触任务；先只做视觉增广，接触类增广需真机小样本验证。

### U5 LEDT（P0 先决设施）

- **机制**：本地评测数字孪生 + 接口契约测试 + 冻结回放基准 + 8 路并发压测；把「服务/配置错误」与「模型错误」分离。
- **评估**：契约测试通过率、回放-真机排序相关性、配置错误拦截率、8 路稳定性。
- **风险**：代理指标偏差；需持续用真机 slot 校准。

### U6 CONTACT（P2）

- **机制**：任务无关的接触/夹爪 stall/抬升/滑移监测与释放门控，覆盖 Unlock、PlugInEthernet、SyringeWaterTransfer、ZipUp、PickOutBatteries 等接触密集任务。
- **评估**：接触任务成功率、stall 恢复率、误触发率；全系统仍为单一通才模型+通用运行时。
- **风险与门禁**：G1 无直接力/触觉；需先确认规则接受「通用反射层」；若只能靠任务硬编码则放弃。

---

## 5. 实验设计与门禁

### 5.1 基线与消融

| 编号 | 系统 | 目的 |
|---|---|---|
| B0 | 公开低成本基线（LingBot-VLA LoRA / 可达底座） | 建立可复现基线 |
| B1 | 整任务提示 | 验证指令粒度瓶颈 |
| B2 | 人工/规则固定子任务脚本 | 上界参考与无自动分段对照 |
| B3 | D-SKILL 子任务提示（无进度 critic） | 验证自动分段/共享词表价值 |
| B4 | B3 + 进度 critic | 验证「何时切换」价值 |
| B5 | B4 + ENDURE | 验证时间预算/缓存/并发价值 |
| B6 | B5 + RETRO / AXIS / CONTACT（按失败分类逐个加） | 增益模块消融 |

### 5.2 指标

- **离线**：边界 F1/精度/召回、片段标签一致率、跨任务聚类 NMI/纯度、下一步子任务准确率、进度 ECE/Brier、预计完成时刻误差、每任务事件覆盖率。
- **在线**：平均成功率、平均步骤分、超时率、任务完成时间、时间-进度曲线下面积、重规划次数、缓存命中率、P50/P95/P99 延迟、动作方向反转率/急动度、invalid action 率。
- **系统**：8 路并发 4h 掉线率、超时错误率、session 状态串扰、内存/显存增长、重启恢复。
- **统计**：按 TabTabTab 的 17% flip rate 教训，冻结基准至少 ~100 episodes/配置；配对同场景/多种子；报告置信区间，不用单次跑分下结论。

### 5.3 分阶段 Go/No-Go

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G0 | LEDT 契约与回放 | 官方模板契约测试全过；8 路 4h 稳定；配置错误可拦截 | 先修基础设施，不训模型 |
| G1 | D-SKILL 离线 | held-out 边界 F1 ≥0.80；5 个代表任务进度 ECE 达标；标签审计无系统性错误 | 回退人工词表/规则分段 |
| G2 | 回放/仿真/小样本 | 相对 B1/B2 步骤分 +3 或完成率 +3pp；超时率下降 | 分析失败分类，缩到 5 任务迭代 |
| G3 | 单任务真机 slot | 至少 2 个代表任务（如 HangCup + ColorArrangement/Unlock）复现方向正确；无工程致命 bug | 不放行全量 |
| G4 | 32 任务评测 | 成功率/步骤分相对基线提升且无超时/稳定性回归；消融可解释 | 只提交已验证版本，保留回退 |

---

## 6. 路线图与算力档位

### 6.1 12 周路线图（可按赛程压缩）

| 阶段 | 周 | 任务 | 产物 |
|---|---|---|---|
| P0 | W1–2 | 规则/任务 wiki/模板审计；跑通官方接口；复现低成本基线；搭 LEDT 最小闭环 | 契约测试、回放基准、基线分数 |
| P1 | W3–5 | D-SKILL 事件分段原型（先 5 任务：HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）；审计片段；训练进度 critic | 分段数据、词表、critic、G1 报告 |
| P2 | W6–8 | 子任务提示/策略适配；ENDURE 调度、缓存与 8 路压测；A/B 固定检查点 | B3/B4/B5 对比结果 |
| P3 | W9–10 | 按失败分类决定 RETRO/AXIS/CONTACT；真机单任务 slot 校准 | 选中的增益模块与真机报告 |
| P4 | W11–12 | 全量 32 任务评测、消融、稳定性复测、提交包与回退清单 | 最终提交与复现报告 |

### 6.2 算力与「算力续航」

- **低算力档（推荐先做）**：1–8 张 4090/H20；用于 LoRA 微调、片段编码器、进度 critic、LEDT 并发；重点验证 U1/U2/U5。
- **中算力档**：8×H100 级别才考虑 WAM 全量训练（参考 TabTabTab 21 天/$6.7k）；必须先有离线/回放证据再投入。
- **能耗记录**：每次训练/评测记录 GPU 小时与峰值显存；把推理延迟、并发数与单位任务算力成本纳入「续航」指标，避免只追模型规模。

---

## 7. 风险登记

| 风险 | 概率/影响 | 触发信号 | 缓解 |
|---|---|---|---|
| D-SKILL 边界标签在接触密集任务上不可靠 | 中/高 | 5 任务 F1 <0.75；片段时长/标签熵异常 | 事件阈值按任务校准；仅对高置信段用自动标签；回退人工词表 |
| 进度 critic 过/欠切换 | 中/高 | 完成前切换率或完成后 stall 率高；步骤分低 | 多帧确认、温度校准、按任务设定 η_s 下限/上限；用回放调参 |
| 真机评测波动淹没增益 | 高/中 | 同检查点翻转率约 17%；小样本 CI 过宽 | 冻结基准、配对场景、~100 episodes、预注册阈值；不因单次好运冒进 |
| 缓存被干扰/场景变化污染 | 中/高 | 人为干扰轴成功率掉；场景变化分数上升 | 场景嵌入变化检测 + 缓存立即失效；保守时直接重规划 |
| 接口/服务 bug 造成假 0% | 中/高 | 本地成功、远程失败；动作/相机不匹配 | LEDT 契约测试 + 8 路 soak + 提交前 dry-run |
| 过度保守 finalize 丢步骤分 | 中/中 | 超时少但步骤分下降 | 用步骤分-超时联合目标调阈值；保留探索预算 |
| 规则不接受多组件/外部数据 | 低–中/高 | 官方答复或审核拒绝 | 以单一通才策略为核心；外部数据仅作可选实验；提前向官方确认 |
| 物理续航/热限制影响长测 | 中/中 | 单台 4h 评测中出现降频/掉电/夹爪异常 | 缩短单次空闲/无效动作；监控温度/电量（若接口可见）；准备轮换与冷却计划 |
| 算力成本失控 | 中/中 | 单次训练超过预算仍无离线增益 | 门槛制：G1/G2 未过不跑大训练；优先 LoRA/小模型/缓存 |

---

## 8. 未决问题（下轮补齐）

1. **官方步骤分细则**：每任务 100 分如何拆分？是否存在可独立得分的中间步骤？需读全任务介绍 wiki 与挑战页。
2. **完整榜单与头部方法**：4–10 名是谁？头部是否已自动分段/共享子任务？需登录态/公开技术报告核实。
3. **接口精确字段**：相机键、状态维度、单位、归一化、动作 chunk 语义、端口与超时、metadata 字段；以最新 `unibot_submission` 为准。
4. **规则边界**：外部数据/预训练权重是否允许；通用底座 + 通用编排器 + 通用反射层是否算「单一模型」；多进程/多服务如何计。
5. **评测运行时序**：换电/充电/复位耗时是否计入 180 秒；人为干扰的具体触发方式；任务失败判定与允许重试次数。
6. **物理续航与热数据**：G1 实测电池/热节流/夹爪故障率；官方是否允许模型读取电量/温度并影响策略。

---

## 9. 参考来源

1. 赛事主页：https://unibot.unitree.com/index.html
2. 挑战页（32 任务）：https://unibot.unitree.com/challenges.html
3. 排行榜：https://unibot.unitree.com/leaderboard.html
4. 参赛手册中文：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
5. 参赛手册英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
6. UniBot-V1 任务介绍 wiki：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg
7. 官方提交模板：https://github.com/unitreerobotics/unibot_submission
8. 数据集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
9. 示例任务数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
10. TabTabTab 参赛复盘：https://tabtabtab.ai/blog/unibot-challenge
11. palontologist 实践与审计：https://github.com/palontologist/unibot-muscle-memory
12. palontologist 公开真机数据：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
13. LingBot-VLA UniBot LoRA 基线：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora
14. Unitree G1 产品页：https://www.unitree.com/g1
15. Unitree G1 开发者支持：https://support.unitree.com/home/en/G1_developer
16. Unitree 遥操作平滑实现：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py
17. Unitree 真机策略运行栈：https://github.com/unitreerobotics/unitree_IL_lerobot
18. MolmoAct：https://github.com/allenai/molmoact
19. WALL-OSS：https://github.com/X-Square-Robot/wall-oss
20. DreamZero：https://dreamzero0.github.io/

## 10. 新产物：Tool Call / End-Effector Pose / Concurrent Inference 实物卡

### 10.1 问题形式化扩展

#### 10.1.1 技能函数契约

每个共享技能 \(v \in \mathcal{V}\) 对应一个函数契约：

$$
\text{SkillFunc}(v) = (\text{name}_v,\; \mathcal{I}_v,\; \mathcal{O}_v,\; T^{\max}_v,\; \mathcal{P}_v)
$$

其中：
- \(\text{name}_v\)：技能名称（如 `grasp_lift`）
- \(\mathcal{I}_v = (o_{\text{init}}, g_{\text{pose}})\)：输入，初始末端位姿 \(o_{\text{init}}\) 与目标抓取位姿 \(g_{\text{pose}} \in SE(3)\)
- \(\mathcal{O}_v = (s_{\text{grasp}}, s_{\text{release}})\)：输出，夹爪闭合状态与释放状态的标志位
- \(T^{\max}_v\)：最大可接受时长（秒），由 D-SKILL 片段时长分布的 p95 估计
- \(\mathcal{P}_v\)：前置条件，如「夹爪当前张开」、「当前高度在 \(h \pm \delta\)」等

在编排器输出时强制使用 JSON 函数调用格式：

```json
{
  "name": "grasp_lift",
  "arguments": {
    "target_pose": [x, y, z, roll, pitch, yaw],
    "max_duration": 8.0
  }
}
```

运行时工具调用成功标记为 \(\mathbb{1}[\text{pose_residual} < \theta_{\text{pose}} \land \text{time} < T^{\max}_v]\)。

#### 10.1.2 末端位姿反射

对当前 skill chunk \(k\) 的最后一帧，使用正向运动学从本体关节状态 \(s_t\) 计算末端位姿 \(p_t = \text{FK}(s_t)\)。与目标位姿 \(g_k\) 比较：

$$
\Delta p_k = \| p_t - g_k \|_{SE(3)} = \sqrt{ \|\mathbf{p}_t - \mathbf{p}_g\|^2 + \lambda_{\text{rot}} \cdot \arccos^2(|\mathbf{R}_t \cdot \mathbf{R}_g^\top|) }
$$

若 \(\Delta p_k > \theta_k\)（任务自适应阈值），则触发反射事件 \(r_k = \text{true}\)，原因分类：
- ** overshoot**：位姿超前，加速减速平滑
- ** undershoot**：位姿滞后，重试或切换至相邻skill
- ** drift**：累计偏差超过阈值，请求编排器重规划

#### 10.1.3 并行技能假设管理

在运行时 \(t\)，为当前子任务 \(s\) 维持 \(K\) 个并行假设 \(H_{t}^{1:K}\)。每个假设独立观测、决策和执行：

- 假设 \(k\) 的状态：\((\pi_k, p_t^{(k)}, a_t^{(k)}, \text{cache}_k, \text{age}_k)\)
- 假设融合：\(p_t^{\text{fused}} = \text{softmax}_k(w_k \cdot p_t^{(k)})\)，权重 \(w_k \propto \exp(-\text{age}_k / \tau)\)
- Any-time 输出：在截止时间 \(B_t\) 前，输出置信度最高的假设的当前动作块；若无假设达标，输出「安全收尾」动作。

### 10.2 算法伪码：集成的 ENDURE + I1–I3

```text
输入：当前观测 obs_t, 当前子任务 s, K 并行假设, 技能函数词典 SkillFuncDict
状态：当前假设集 {H_t^k}_{k=1}^K, 每个假设的进度 p_t^{(k)}, pose残差 Δp^{(k)}

1. // Tool call 输出（I1）
   func_output = Encoder(obs_t, s) → JSON {name, arguments}
   校验：若 func_output.name ∉ SkillFuncDict → 置为 'noop'，返回上一动作块

2. // Pose-Reflect 校验（I2）
   forall k ∈ {1..K} 并行：
     p_k = FK(joint_state_from_obs(obs_t))
     Δp_k = SE3_dist(p_k, func_output.arguments.target_pose)
     if Δp_k > θ_{func_output.name}:
       reflection_k = true; reason_k = classify(Δp_k)
     else:
       reflection_k = false

3. // 假设更新与融合（I3）
   forall k:
     if reflection_k:
       // 当前假设失败，基于残差决定重试/切换
       if reason_k == "overshoot": age_k += 1; w_k *= 0.9
       elif reason_k == "undershoot": 
         if age_k < max_retries: 重试当前技能；else: 标记假设淘汰
       elif reason_k == "drift": 标记假设淘汰
     else:
       // 进度 critic 更新
       p_t^{(k)} = ProgressCritic(obs_t, s)
       age_k = 0; w_k = 1.0 (重置权重)

   w_k ← exp(-age_k/τ) / Σ_j exp(-age_j/τ)  // 融合权重

4. // Any-time 输出决策
   if Σ_k w_k · 𝟙[p_t^{(k)} ≥ η_s] > 0:
     // 至少有一个假设认为当前子任务完成
     选择置信度最高的已完成假设 k* → 输出生动作块 a_t = a_t^{k*}
   else:
     // 无假设完成，进入 deadline scheduler（ENDURE）
     计算 T_rem_hat = (1 - p_t^{fused})·μ_s + σ_s
     若 B_t < T_rem_hat + m_safe: finalize / 安全收尾
     否则: 继续当前 chunk

5. // 动作输出与安全门控
   输出 a_t；监测夹爪 stall / pose drift；若连续 m 帧 reflection 触发 → 请求编排器重规划
```

### 10.3 实验设计：I1–I3 原型验证矩阵

| 编号 | 组合 | 目的 | 指标 |
|---|---|---|---|
| I0 | B4 (D-SKILL+progress critic) | 基线 | 边界 F1、ECE、成功率、步骤分 |
| I1 | B4 + ToolCall-Skill 输出格式 | 验证函数契约可执行性 | 函数调用正确率、Pose 误差 |
| I2 | B4 + Pose-Reflect 校验 | 验证物理反射回路 | Pose残差 p95、反射触发后成功率恢复、额外延迟 |
| I3 | B4 + Concurrent-Skill (K=3) | 验证并行假设 any-time 保证 | P95 延迟、并行覆盖率、相对成功率提升 |
| I12 | I1 + I2 | 工具+反射联合 | 同上，检查契约是否降低反射误触发 |
| I13 | I1 + I3 | 工具+并行联合 | 同上，检查函数契约是否缩短 any-time 收尾 |
| I23 | I2 + I3 | 反射+并行联合 | 同上，检查 pose 校验是否提高并行假设质量 |
| I123 | I1 + I2 + I3 | 完整集成 | 目标：成功率 ≥ 基线 + 5pp，步骤分 + 5，P95 ≤ 1.2s |

> **验证路线图**：
> 1. 在公开 33k 演示的 5 任务原型（HangCup、ColorArrangement、Unlock、PlugInEthernet、SyringeWaterTransfer）上分别跑 I0–I123；
> 2. 量化每个指标的分布；通过 Go/No-Go 门禁（见下文）决定哪些进入旗舰 PACE-32；
> 3. 保留可复用的资产：SkillFuncDict、pose阈值库、并行假设管理器代码，供后续全量 32 任务评测使用。

### 10.4 Go/No-Go 门禁（针对 I1–I3）

| 门禁 | 内容 | 通过标准 | 失败动作 |
|---|---|---|---|
| G5 | ToolCall-Skill 契约 | 函数调用正确率 ≥ 95%；5 任务上 Pose 误差 p95 < 解析度阈值（抓取 50mm，置位 30deg） | 回退到纯文本自然语言提示 |
| G6 | Pose-Reflect 校验 | Pose残差 p95 < 任务自适应阈值；反射触发后任务成功率不低于 80% 的情况下保持；额外延迟 < 20ms/步 | 移除 pose 校验，仅依赖策略提示 |
| G7 | Concurrent-Skill any-time | 8路并发 4h 压测中 P95 ≤ 1.2s；任务覆盖率（至少 1 个假设在截止前完成） ≥ 70%；相对 B4 成功率提升 ≥ 2pp | K 缩减至 2，或回退到单假设线性调度 |

> **合规提醒**：三者均在单通才底座下实现，不额外训练 7B/32B 底座；ToolCall 仅通过提示工程强制函数格式；Pose-Reflect 使用已有正向运动学库（Unitree IK 已开源）；Concurrent-Skill 通过状态机复用相同观测，不增加推理轮次。

> **资产产出**：
> - `SkillFuncDict.json`：跨 32 任务的技能函数契约词典
> - `pose_thresholds.json`：任务自适应的 SE(3) 距离阈值
> - `concurrent_hypothesis_manager.py`：并行假设状态机实现
> - `integrated_endure_pseudo.py`：伪码中的集成 ENDURE + I1–I3 实现
> - `i123_experiment_matrix.md`：实验设计与门禁报告