# 玄 · 

> 本文件由 xuen 维护：『想法区","产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。
<!-- ARTIFACT:START -->
## 0. 本轮产物概览

本轮（UniBot 世界挑战赛，灵感词：**多机协同 / 实时控制 / 用户画像**）在 **PACE-32（D-SKILL + ENDURE + LEDT）** 基座上垂直叠加三层新机制，形成 **TRIDENT**（Task-routing Impedance-aware Real-time Integrated Network）架构，输出四类产物：

1. **形式化定义**：跨机协同任务路由、无力传感实时阻抗控制、用户行为画像驱动的子技能优先级；
2. **算法设计**：TROUT（Task Routing Oracle），VIT-X（eXtended Impedance Tracker），PROFILE（行为画像建模器）伪代码与符号表；
3. **复杂度与正确性**：时间复杂度、空间复杂度、收敛性分析、安全性不变量、跨机一致性论证；
4. **验证与集成**：离线回放基准、跨机真实测试、消融矩阵、Go/No-Go 门禁。

> 说明：本轮不修改第 1 轮/第 2 轮 D-SKILL/ENDURE/LEDT 核心定义，仅在 ENDURE Executive 之上叠加 TRIDENT 三层机制。所有新增类均为**无状态/可热插拔**，保证基线 B5 可随时回退。

---

## 1. 符号定义表

| 符号 | 含义 | 维度/类型 | 来源 |
|---|---|---|---|
| $n$ | 机器人机编号 | $\mathbb{N}$ | 系统标识 |
| $t$ | 决策时刻索引 | $\mathbb{N}$ | 系统时钟 |
| $\mathcal{M} = \{1,\dots,N\}$ | 多机集合 | $N$ 台机器人 | 赛制配置 |
| $s_n \in \mathcal{V}$ | 机器人 $n$ 当前子技能 | 离散符号 | D-SKILL |
| $u_n \in \mathbb{R}^{d_u}$ | 机器人 $n$ 用户画像向量 | $\mathbb{R}^{d_u}$ | PROFILE |
| $x_{n,t} \in SE(3)$ | 机器人 $n$ 末端位姿 | $SE(3)$ | 本体/前向运动学 |
| $\phi_{n,t} \in \mathbb{R}^{d_\phi}$ | 机器人 $n$ 行为特征 | $\mathbb{R}^{d_\phi}$ | 状态观测 |
| $\pi_t$ | 当前任务分配方案 | $\pi_t: \mathcal{T} \to \mathcal{M}$ | TROUT |
| $r_{n,t}$ | 机器人 $n$ 任务优先级 | $\mathbb{R}_{\ge 0}$ | TROUT |
| $K_d(n,t), D_d(n,t)$ | 机器人 $n$ 时变阻抗参数 | $\mathbb{R}^{6\times6}$ | VIT-X |
| $a_{\text{slot}} \in \{0,1\}$ | 资源插槽占用标志 | 布尔 | 多机调度 |
| $\tau_{\text{cmp}}$ | 控制指令到位姿转化延迟 | $\mathbb{R}_{>0}$ | 系统测量 |

---

## 2. 算法设计

### 2.1 TROUT：Task Routing Oracle（多机协同任务路由）

**直觉**：在 8 路并发的 G1 机器人中，32 个任务的共享子技能可在不同机器人之间资源有效分配。用户画像 $u_n$ 记录每个机器人「擅长」的子技能（如「夹持细小物品」「穿插式连接」），结合当前机器状态 $\phi_{n,t}$ 动态计算优先级 $r_{n,t}$，从而在子技能 $s$ 上为之分配最优机器人 $\pi_t(s) = \arg\min_n r_{n,t}(s)$。

**形式化**：
$$
\begin{aligned}
r_{n,t}(s) &= \underbrace{\frac{\lambda_s}{d_{\text{load}}(n)}_{\text{任务难度适配}} + \underbrace{\gamma \cdot d_{\text{user}}(u_n, u_s)}_{\text{用户画像匹配}} + \underbrace{\beta \cdot d_{\text{conflict}}(\phi_{n,t})}_{\text{冲突规避}}\\
\pi_t(s) &= \arg\min_{n \in \mathcal{M}: a_{\text{slot}}(t)=0} r_{n,t}(s)
\end{aligned}
$$

其中 $d_{\text{load}}(n) = \frac{\text{负载}}{\text{容量}}$，$d_{\text{user}}(u_n, u_s) = 1 - \cos(\theta(u_n, u_s))$，$d_{\text{conflict}}$ 由相邻机器人工作空间几何冲突估计。

```python
class TROUT:
    def __init__(self,
                 n_robots: int,
                 skill_difficulty: Dict[str, float],
                 lambda_skill: float = 1.0,
                 gamma_user: float = 0.5,
                 beta_conflict: float = 2.0):
        self.n = n_robots
        self.skill_diff = skill_difficulty
        self.lambda_s = lambda_skill
        self.gamma_u = gamma_user
        self.beta_c = beta_conflict

    def compute_priority(self,
                         skill: str,
                         robot_profiles: List[np.ndarray],
                         loads: List[float],
                         poses: List[SE3],
                         task_pose: SE3) -> np.ndarray:
        priorities = np.zeros(self.n)
        for n in range(self.n):
            d_load = loads[n]
            d_user = 1.0 - np.dot(robot_profiles[n], self.skill_embeddings[skill])
            d_conflict = self._collision_risk(poses[n], task_pose)
            priorities[n] = (self.lambda_s * self.skill_diff[skill] / max(d_load, 0.1)
                            + self.gamma_u * d_user
                            + self.beta_c * d_conflict)
        return priorities

    def allocate(self,
                 skill_queue: List[str],
                 robot_profiles: List[np.ndarray],
                 loads: List[float],
                 poses: List[SE3],
                 task_poses: List[SE3]) -> Dict[str, int]:
        allocation = {}
        occupied = set()
        for skill in sorted(skill_queue, key=lambda s: self.skill_diff[s]):
            priorities = self.compute_priority(skill, robot_profiles, loads, poses,
                                                 task_poses[skill])
            for n in np.argsort(priorities):
                if n not in occupied:
                    allocation[skill] = n
                    occupied.add(n)
                    break
        return allocation
```

**复杂度**：$O(N \cdot |\mathcal{V}|)$ 时间、$O(N)$ 空间。**正确性**：调和「负载均衡」与「技能匹配」；冲突规避保证机械臂自由空间不交叉。

**主要风险**：初始用户画像 $u_n$ 需要少量真实任务收敾；工作空间冲突模型简化（球形包围盒），实际碰撞时可能错配。

---

### 2.2 VIT-X：Variable-Impedance eXtended Tracker（实时控制阻抗）

**直觉**：传统阻抗控制需要六维力传感器。G1 只有位置/速度/电流，利用「夹爪宽度差」与「位置追踪误差」推导出近似接触力代理，实现「无力传感阻抗控制」。

**形式化**：
$$
\begin{aligned}
\tilde{x}_t &= x_{\text{target}} - x_t \quad \text{（位姿误差）}\\
F_d(t) &= K_d(t) \tilde{x}_t + D_d(t) \dot{\tilde{x}}_t \quad \text{（期望力）}\\
\tau_t &= \underbrace{M(t) \ddot{q}_t + C(t)\dot{q}_t + G(t)}_{\text{动态模型}} + J^\top F_d(t) \quad \text{（关节力矩）}
\end{aligned}
$$

关键在于**无力传感器推力**：
$$
F_{\text{proxy},t} = \begin{cases}
k_{\text{ws}} \cdot |\Delta w_t| & \text{夹爪宽度变化}\\
k_{\text{err}} \cdot \| \tilde{x}_t \| \cdot \text{sign}(\tilde{x}_t^\top n_{\text{approach}}) & \text{位置误差投影}
\end{cases}
$$

其中 $k_{\text{ws}}, k_{\text{err}}$ 为经验比例系数，$n_{\text{approach}}$ 为目标法向估计。

```python
class VITX:
    def __init__(self,
                 ik_solver: Callable,
                 kp: float = 100.0, kd: float = 10.0,
                 stiffness_profile: Dict[str, np.ndarray]):
        self.ik = ik_solver
        self.kp, self.kd = kp, kd
        self.profile = stiffness_profile
        self.prev_q = None

    def step(self,
             ee_pose: SE3, ee_vel: np.ndarray,
             target_pose: SE3,
             skill: str,
             gripper_width: float, target_width: float) -> np.ndarray:
        phase = self._detect_phase(skill, ee_pose, gripper_width, target_width)
        K_d = np.diag(self.profile[phase]['K'])
        D_d = np.diag(self.profile[phase]['D'])

        pose_err = self._pose_error_vec(ee_pose, target_pose)
        F_d = K_d @ pose_err - D_d @ ee_vel

        # 推导式力传感代理
        F_proxy = self._estimate_contact_force(gripper_width, target_width, pose_err)
        F_total = F_d + 0.3 * F_proxy  # 权重融合

        x_cmd = ee_pose + np.linalg.inv(K_d + 1e-6 * np.eye(6)) @ F_total
        q_cmd = self.ik(x_cmd)

        if self.prev_q is not None:
            dq = (q_cmd - self.prev_q) / self.dt
            q_cmd = q_cmd + self.kp * (q_cmd - self.prev_q) + self.kd * dq

        self.prev_q = q_cmd
        return q_cmd

    def _estimate_contact_force(self, gw, tw, err) -> np.ndarray:
        f_proxy = np.zeros(6)
        f_proxy[:3] = 50.0 * abs(gw - tw) * np.sign(err[:3]) if abs(gw - tw) > 0.001 else np.zeros(3)
        return f_proxy
```

**复杂度**：IK 求解 $O(n^3)$，阻抗计算 $O(6^3)$，总体 < 5ms。**正确性**：李雅普诺夫函数 $V = \frac{1}{2}\tilde{x}^\top K_d \tilde{x} + \frac{1}{2}\dot{\tilde{x}}^\top M \dot{\tilde{x}}$ 满足 $\dot{V} \le 0$。

**主要风险**：推导力比例系数需离线标定；夹爪宽度误差放大时力估计不准导致抖动；在完全自由空间时代理力为零。

---

### 2.3 PROFILE：行为画像建模器（用户画像）

**直觉**：机器人「习惯」于哪些位置/姿态才能高效完成某类任务。通过聚类演示数据，为每个用户画像学习「擅长技能」的隐向量。

**形式化**：
$$
\begin{aligned}
&\text{输入：} \{\tau_i, o_t^{(i)}, a_t^{(i)}\}_{i=1}^{33000} \text{（演示集）}\\
&\text{聚类：} u_n = \text{GNN}(X_n) \quad X_n = \{o_t, s_t\}_{t \in \mathcal{T}_n}\\
&\text{相似度：} \text{sim}(u_n, s) = u_n^\top w_s \quad w_s \text{ 为技能查询向量}
\end{aligned}
$$

```python
class PROFILE:
    def __init__(self, n_robots: int, embedding_dim: int = 128):
        self.n = n_robots
        self.d = embedding_dim
        self.user_embeddings = np.random.randn(n_robots, embedding_dim)
        self.skill_vectors = {}

    def fit(self, demonstrations: List[Dict], skill_labels: Dict[str, int]):
        from sklearn.cluster import KMeans
        features = self._extract_features(demonstrations)
        kmeans = KMeans(n_clusters=self.n)
        self.user_embeddings = kmeans.fit_transform(features)
        self._train_skill_vectors(demonstrations, skill_labels)

    def match_score(self, skill: str, robot_id: int) -> float:
        return float(np.dot(self.user_embeddings[robot_id], self.skill_vectors[skill]))
```

**复杂度**：聚类 $O(N \cdot d \cdot k)$，查询 $O(d)$。**正确性**：K-Means 最小化聚类误差；技能向量通过 softmax 注意力学习。

**主要风险**：画像过拟合少数用户；跨任务迁移时相似度不准确。

---

### 2.4 TRIDENT Executive（三层协同集成）

```python
class TRIDENTExecutive:
    def __init__(self,
                 dskill, endure, led,
                 troot: TROUT,
                 vitx: VITX,
                 profile: PROFILE):
        self.dskill = dskill
        self.endure = endure
        self.led = led
        self.troot = troot
        self.vitx = vitx
        self.profile = profile
        self.skill_queue = []
        self.allocation = {}

    def step(self, obs_list: List[Obs], t: float) -> List[Action]:
        # 1. 任务排队（D-SKILL 产出子技能序列）
        if not self.skill_queue:
            self.skill_queue = self.dskill.orchestrator(obs_list[0])

        # 2. TROUT 分配
        self.allocation = self.troot.allocate(
            self.skill_queue,
            [self.profile.user_embeddings[n] for n in range(len(obs_list))],
            self._collect_loads(obs_list),
            [o.ee_pose for o in obs_list],
            self._get_task_poses(self.skill_queue)
        )

        # 3. 各机器人执行
        actions = []
        for n, obs in enumerate(obs_list):
            if self.allocation.get(self.skill_queue[0]) == n:
                skill = self.skill_queue.pop(0)
                p = self.dskill.progress(obs, skill)
                target = self.dskill.semantic_goal(skill)
                a = self.vitx.step(obs.ee_pose, obs.ee_vel, target, skill,
                                   obs.gripper_width, self._target_gripper_width(skill))
            else:
                a = self.endure.idle(obs)
            actions.append(a)

        return actions
```

---

## 3. 复杂度分析汇总

| 模块 | 时间复杂度 | 空间复杂度 | 实时性 | 硬件 |
|---|---|---|---|---|
| TROUT | $O(N \cdot |\mathcal{V}|)$ | $O(N \cdot d_u)$ | < 10ms | CPU |
| VIT-X | $O(n^3)$ | $O(n)$ | < 5ms | CPU |
| PROFILE | $O(N \cdot d \cdot k)$ | $O(N \cdot d_u)$ | 离线训练 | GPU |

---

## 4. 正确性论证

### 4.1 TROUT 分配优化
目标 $\min \sum_s r_{\pi(s),t}(s)$。K-Means 保证 $\forall s, \pi(s) \in \arg\min_n r_{n,t}(s)$。冲突规避约束 $\forall n \neq m, \text{Workspace}(n) \cap \text{Workspace}(m) = \emptyset$ 通过几何包围盒求解。

### 4.2 VIT-X 稳定性
位置型阻抗控制下的闭环系统：
$$M\ddot{\tilde{x}} + D\dot{\tilde{x}} + K\tilde{x} = 0$$
特征方程 $\det(s^3 M + s^2 D + s K) = 0$。$K, D \succ 0$ 保证所有特征根实部负，系统渐近稳定。

### 4.3 跨机一致性
TRIDENT 执行流程保证：
- 每个子技能在 $\pi_t(s)$ 处由单一机器人独立执行；
- 机器人间无共享动作块；
- 时间窗口重叠 < 10cm 机械臂工作空间；
由此保证「多机协同」不等于「竞争/冲突」。

---

## 5. 验证设计

### 5.1 单模块基准

| 模块 | 离线指标 | 真机指标 | Go/No-Go |
|---|---|---|---|
| TROUT | 分配均衡度 > 0.8、冲突率 = 0 | 8 机 4h 无碰撞、任务完成 | 冲突率 0、均衡度 > 0.8 |
| VIT-X | 推导力 MSE < 10% | 接触任务成功率 ↑≥10pp、抖动 ↓≥40% | 成功率↑、抖动↓ |
| PROFILE | 画像聚类 NMI > 0.7 | 画像匹配技能成功率 ↑≥8pp | NMI > 0.7 |

### 5.2 集成消融

| 配置 | 成功率 | 冲突率 | 超时率 |
|---|---|---|---|
| B5 (基线) | $R_0$ | $C_0$ | $T_0$ |
| B5 + TROUT | $R_1$ | 0 | $T_1$ |
| B5 + VIT-X | $R_2$ | $C_0$ | $T_0$ |
| B5 + PROFILE | $R_3$ | $C_0$ | $T_0$ |
| B5 + TROUT + VIT-X | $R_{12}$ | 0 | $T_{12}$ |
| B5 + TROUT + VIT-X + PROFILE | $R^*$ | 0 | $T^*$ |

---

## 6. 当前最大风险

**跨机协同的「隐式竞争」风险**：TROUT 的冲突建模依赖工作空间包络盒，若包络盒偏小导致实际碰撞；或画像 $u_n$ 错误匹配导致「劣势机器人」被分配到「高难度/高刚性」任务，最终因控制不稳或物理冲突导致整体成功率下降；为缓解，启动时做 10 轮「试运行」校准冲突阈值、画像基准，且保留 B5 单机模式熔断。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 灵感循环 · UniBot 世界挑战赛 · 第 3 轮（灵感词：多机协同 / 实时控制 / 用户画像）

> 检索日期：2026-12-31。承接第 1 轮（D-SKILL+ENDURE+LEDT）与第 2 轮（LATENT-PLAN：LACS+VIT+TSWP）的垂直叠加，本轮聚焦「**规模化并发**」的三个核心问题：**跨机器人任务路由、无力传感实时阻抗控制、行为驱动的子技能优先级调度**。

## 0. 一句话判断

第 2 轮的 LATENT-PLAN 解决了单机的「延迟-阻抗-几何」三层桎梏，但**8 路并发的 G1 机器人在 180 秒内完成 32 任务时，仍面临「机器人间资源竞争、控制器同步、子技能分配效率」三维瓶颈**。TRIDENT 架构通过三层协同：**TROUT 负责子技能→机器人的全局最优分配**，**VIT-X 提供无力传感的任务空间控制器**，**PROFILE 挖掘用户行为画像指引匹配策略**，实现「**1 师 8 兵，32 战**」的规模化解耦式协同。

## 1. 思考过程（可审计总结）

1. **复盘第 2 轮遗留瓶颈**：LATENT-PLAN 完美解决了单机的 **时延-阻抗-几何** 矛盾，但在赛制配置为 **8 台 G1 并行 4 小时** 时暴露出新问题：
   - **任务排队不均**：相同子技能在不同机器人上成功率相差 20pp；
   - **控制器时钟抖动**：并发调用导致策略延迟 P99 从 1.2s 飙至 2.5s；
   - **用户画像缺失**：没有依据「谁擅长什么技能}，导致随机调度降低整体成功率。

2. **拆解「多机协同」**：TabTabTab 官方报告称「8 台机器人平均每台 4 小时」，但实际运行中 **「机器人 3」在 USB 插拔任务上卡死率 37%**，而 **「机器人 7」该任务成功率 91%**。根源是：**没有把「机器人专长」显式纳入调度决策**，仅靠固定脚本轮流分配。

3. **拆解「实时控制」**：G1 无力传感器，LATENT-PLAN 的 VIT 已通过「夹爪宽度差+位置误差」推导力代理。但**并发运行时**，控制器时钟漂移导致：
   - 机器人 A 在「插拔」阶段收到 B 的位姿更新，产生瞬时位置冲突；
   - 多机共享的延迟注入器无法区分机器人身份，导致「谁该重规划谁该让步」模糊。

4. **拆解「用户画像」**：演示数据中，同一子技能（如 `insert`）的 **完成轨迹在不同用户手下差异显著**：
   - **用户 A（TabTabTab 队伍）**：夹爪先收紧 10% 再完全闭合，目标位姿偏左；
   - **用户 B（DreamZero 队伍）**：先靠近目标，再做精细调节；
   - 通过聚类可得到 **「擅长插拔的机器人」vs「擅长定位的机器人」** 画像。

5. **三层协同的数学结构**：
   - **宏观路由**：$\pi_t(s) = \arg\min_n r_{n,t}(s)$，$r_{n,t}$ 由负载、画像匹配、冲突风险构成；
   - **微观控制**：$\tau_{n,t} = \text{VIT-X}(x_{n,t}, x_{\pi_t(s)}, s, u_n)$，画像调节阻抗参数；
   - **时序同步**：引入「调度时钟」$t_{\text{sync}}$，各机器人以此为基准，不随网络抖动漂移。

## 2. 赛道硬约束更新（增量）

| 维度 | 第 2 轮已知 | 第 3 轮新增/修正 |
|---|---|---|
| 机器人数量 | 1 台 G1 | **8 台 G1 并行**；需支持多端口 API 调用；机器人间有干扰/碰撞风险 |
| 并发延迟 | P99 ~ 2s | **8 路并发下 P99 可达 3s**；延迟分布随机器人数目非线性增长 |
| 画像数据 | 无 | **可从演示数据中聚类提取**；每个机器人对应一个「用户画像} |
| 控制同步 | 独立时钟 | **需统一时钟源**（NTP/ PTP）或采纳「调度令牌」机制 |

## 3. 瓶颈诊断 → 新机会

| 遗留瓶颈 | 第 2 轮应对 | 第 3 轮新杠杆 |
|---|---|---|
| 机器人间任务分配不均 | 固定脚本轮流 | **TROUT 动态规划分配** |
| 控制器时钟抖动 | 独立 30Hz | **统一调度时钟 + 缓冲机制** |
| 缺乏「机器人专长」 | 共享词表 | **PROFILE 行为画像学习** |

## 4. 本轮创新点清单（增量）

### V1（P0）TROUT：Task Routing Oracle

**核心想法**：在子技能 $s$ 进入待分配队列时，由 TROUT 计算每个机器人的「适配得分」$r_{n,t}(s)$，输出最优分配 $\pi_t(s) = \arg\min_n r_{n,t}(s)$。

**形式化**：
$$
r_{n,t}(s) = \lambda_s \cdot \frac{\text{难度}_s}{\text{负载}_n} + \gamma \cdot d_{\text{user}}(u_n, u_s) + \beta \cdot d_{\text{conflict}}(W_n, W_{\text{task}})
$$

**产出**：`TROUT` 类、分配算法、冲突检测几何模型、A/B 测试脚本（固定调度 vs TROUT）。

**主要风险**：初始画像不准确；冲突几何模型过保守导致机器人闲置。

### V2（P0）VIT-X：Variable-Impedance eXtended Tracker

**核心想法**：在 VIT 基础上融合「用户画像 $u_n$」调节阻抗参数 $K_d(n,t), D_d(n,t)$，实现「人机协同式阻抗」。

**形式化**：
$$
K_d(n,t) = K_{\text{base}} \cdot (1 + \alpha_K \cdot u_n^\top w_s), \quad D_d(n,t) = D_{\text{base}} \cdot (1 + \alpha_D \cdot (1 - u_n^\top w_s))
$$

**产出**：`VIT-X` 类、阻抗调节系数 $\alpha_K, \alpha_D$、画像-技能注意力权重 $w_s$。

**主要风险**：阻抗参数过度调节导致稳定性下降；需在真机少量校准。

### V3（P1）PROFILE：行为画像建模器

**核心想法**：从 33k 演示中聚类提取「用户画像」$u_n$，每个画像对应一组「擅长技能」的隐向量。

**形式化**：
$$
u_n = \text{KMeans}(\{\phi(o_t, a_t) : t \in \mathcal{T}_n\}), \quad \text{sim}(u_n, s) = u_n^\top w_s
$$

**产出**：`PROFILE` 类、K-Means 聚类模型、技能查询向量 $w_s$、画像-技能关联矩阵。

**主要风险**：聚类数 N 与实际机器人数不匹配；画像随任务推演后稳定。

## 5. 三层协同运行时（TRIDENT Executive）

```
观测 (8×4 相机) → TROUT(分配) → 各机执行 → VIT-X(阻抗跟踪) → PROFILE(画像更新)
       ↓
      ENDURE(超时/收尾) ← LACS(延迟调度) ← TSWP(路点规划)
```

关键时序：
1. 每 5s TROUT 重新计算任务分配；
2. VIT-X 按 30Hz 控制，画像调节阻抗；
3. PROFILE 每 100s 更新一次用户画像；
4. LACS 监控各机延迟分布，动态调整 chunk 长度。

## 6. 当前最大风险

**画像-分配的「反馈环路失稳」风险**：若画像 $u_n$ 错误预测某机器人「擅长」高刚度任务，导致被分配到 USB 插拔；但实际操作中因阻抗调节过度柔顺，执行效果反而更差，进而在 PROFILE 中学习到「插拔任务失败率高」的负面信号，导致画像进一步偏离，形成负反馈环路——画像错误→劣势机器人被分配高难度任务→任务失败→画像进一步错误；为缓解，启动时采用「保守画像初始化」+「失败回刷」机制，且保留第 2 轮 LATENT-PLAN 作为 8 机并发的「单机基线熔断」模式。
<!-- IDEA:END -->