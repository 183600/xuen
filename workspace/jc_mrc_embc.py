from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import heapq
import numpy as np

# ============================================================
# 0. 人像 / 关节空间安全边际
# ============================================================

AFFECT_BETA = {"calm": 0.0, "anxious": -0.3, "excited": 0.2, "fatigued": -0.1}
AFFECT_SPEED = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}
AFFECT_MARGIN = {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}


@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def beta(self) -> float:
        return AFFECT_BETA[self.label]

    @property
    def speed_cap(self) -> float:
        return AFFECT_SPEED[self.label]

    @property
    def margin_boost(self) -> float:
        return AFFECT_MARGIN[self.label]


def affect_nominal(robot: "RobotModel", affect: Affect, margin_req: float) -> np.ndarray:
    """定义 9/10 承袭：Φ_p(q_nom) = q_nom ⊙ (1 + κ·β_p·conf)，投影到带边际的关节限位内。"""
    kappa = 0.5
    q = robot.q_nom * (1.0 + kappa * affect.beta * affect.confidence)
    lo = robot.q_lower + margin_req
    hi = robot.q_upper - margin_req
    return np.clip(q, lo, hi)


def joint_margin_req(affect: Affect, latency: float = 0.0, base: float = 0.20) -> float:
    return base + 0.5 * affect.margin_boost + 0.10 * min(1.0, max(0.0, latency))


# ============================================================
# 1. 机器人模型
# ============================================================


class RobotModel:
    """简化 7-DOF 关节空间模型：p(q) = base + B q，J = B。

    base 被校准使得 q=q_nom 时末端位于 init_pos，从而 q_nom 可非零，
    便于考察情感调制的 nominal 配置与零空间冗余利用。
    """

    def __init__(self, name: str, init_pos: Tuple[float, float],
                 dof: int = 7, seed: int = 0,
                 q_limits: float = 1.2, v_max: float = 0.9):
        self.name = name
        self.dof = dof
        rng = np.random.default_rng(seed)
        self.B = rng.normal(size=(2, dof)) * 0.24
        # 保证至少 2 维任务可控且存在 5 维零空间
        self.q_lower = np.full(dof, -q_limits)
        self.q_upper = np.full(dof, q_limits)
        self.q_nom = rng.uniform(-0.30, 0.30, size=dof)
        self.base = np.asarray(init_pos, float) - self.B @ self.q_nom
        self.v_max = v_max

    def position(self, q: np.ndarray) -> np.ndarray:
        return self.base + self.B @ q

    def jacobian(self, q: Optional[np.ndarray] = None) -> np.ndarray:
        return self.B

    def joint_margin(self, q: np.ndarray) -> float:
        return float(np.min(np.minimum(q - self.q_lower, self.q_upper - q)))

    def manipulability(self, q: Optional[np.ndarray] = None) -> float:
        JJt = self.B @ self.B.T
        return float(np.sqrt(max(0.0, np.linalg.det(JJt))))


def block_diag(mats: List[np.ndarray]) -> np.ndarray:
    r0 = sum(m.shape[0] for m in mats)
    c0 = sum(m.shape[1] for m in mats)
    out = np.zeros((r0, c0))
    r = c = 0
    for m in mats:
        out[r:r + m.shape[0], c:c + m.shape[1]] = m
        r += m.shape[0]
        c += m.shape[1]
    return out


# ============================================================
# 2. 事件自动机 + 多源水位线（承袭 LD-ROS-EMBC）
# ============================================================


@dataclass
class TimedMessage:
    event: str
    src_ts: float
    seq: int
    recv_ts: float
    robot: str = "r0"


class EventAutomaton:
    def __init__(self, states: List[str], start: str, accepts: set,
                 milestones: set, transitions: Dict[Tuple[str, str], str]):
        self.states = states
        self.start = start
        self.accepts = accepts
        self.milestones = milestones | accepts
        self.transitions = transitions
        self.cur = start
        self.history = [start]

    def step(self, event: str) -> Optional[str]:
        key = (self.cur, event)
        if key in self.transitions:
            self.cur = self.transitions[key]
            self.history.append(self.cur)
            return self.cur
        return None

    def is_milestone(self, state: str) -> bool:
        return state in self.milestones

    def reset(self) -> None:
        self.cur = self.start
        self.history = [self.start]


class WatermarkReorderer:
    """按 (源时间, seq) 重排；仅当 src_ts <= now-(L_max+skew) 时出队。"""

    def __init__(self, l_max: float, skew: float = 0.0):
        self.l_max = l_max
        self.skew = skew
        self.buf: List[Tuple[float, int, TimedMessage]] = []
        self.last_src_ts = -float("inf")
        self.rejected = 0

    def push(self, msg: TimedMessage) -> None:
        heapq.heappush(self.buf, (msg.src_ts, msg.seq, msg))

    def advance(self, now: float) -> List[TimedMessage]:
        w = now - (self.l_max + self.skew)
        out: List[TimedMessage] = []
        while self.buf and self.buf[0][0] <= w:
            _, _, msg = heapq.heappop(self.buf)
            if msg.src_ts < self.last_src_ts:
                self.rejected += 1
                continue
            self.last_src_ts = msg.src_ts
            out.append(msg)
        return out


def run_watermark_demo() -> Dict[str, Any]:
    events = ["reach_target", "grasp_success", "carry_complete",
              "place_ok", "handoff_complete", "release_ok"]
    src_ts = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
    delays = [0.90, 0.05, 0.70, 0.02, 0.60, 0.01]  # 制造严重乱序
    msgs = [TimedMessage(e, t, i, t + d) for i, (e, t, d) in enumerate(zip(events, src_ts, delays))]

    def transitions():
        states = ["start", "reached", "grasped", "carried", "placed", "handed", "done"]
        return EventAutomaton(
            states, "start", {"done"},
            {"reached", "grasped", "carried", "placed", "handed"},
            {("start", "reach_target"): "reached",
             ("reached", "grasp_success"): "grasped",
             ("grasped", "carry_complete"): "carried",
             ("carried", "place_ok"): "placed",
             ("placed", "handoff_complete"): "handed",
             ("handed", "release_ok"): "done"})

    # 朴素：按接收时间顺序驱动
    naive_auto = transitions()
    naive_chunks = 0
    naive_events = []
    for m in sorted(msgs, key=lambda m: (m.recv_ts, m.seq)):
        nxt = naive_auto.step(m.event)
        naive_events.append(m.event)
        if nxt is not None and naive_auto.is_milestone(nxt):
            naive_chunks += 1

    # 水位线：按事件时间顺序驱动
    wm = WatermarkReorderer(l_max=max(delays) + 1e-9, skew=0.0)
    for m in sorted(msgs, key=lambda m: (m.recv_ts, m.seq)):
        wm.push(m)
    wm_auto = transitions()
    wm_chunks = 0
    wm_events = []
    now = max(m.recv_ts for m in msgs) + max(delays) + 0.1
    for m in wm.advance(now):
        nxt = wm_auto.step(m.event)
        wm_events.append(m.event)
        if nxt is not None and wm_auto.is_milestone(nxt):
            wm_chunks += 1
    return {
        "naive_chunks": naive_chunks,
        "watermark_chunks": wm_chunks,
        "naive_order": naive_events,
        "watermark_order": wm_events,
        "rejected_late": wm.rejected,
    }


# ============================================================
# 3. 耦合关节空间 QP 控制器
# ============================================================


@dataclass
class ControllerConfig:
    rho: float = 0.25          # 零空间 nominal 吸引
    damping: float = 0.05      # 速度正则
    lam_col: float = 160.0     # 碰撞软屏障权重
    kp: float = 3.5            # 末端位置增益
    v_ee_max: float = 0.45     # 末端速度上限
    d_min: float = 0.24        # 最小间距
    d_safe: float = 0.36       # 屏障激活距离
    iters: int = 70
    coupled: bool = True
    enforce_margin: bool = True


class JointSpaceCollaborativeController:
    """定义 3：团队耦合关节空间控制。

    min_{q̇} Σ_i ||J_i q̇_i - v_i^des||²
          + ρ Σ_i ||q_i + Δt q̇_i - Φ_p(q_nom_i)||²
          + λ_d Σ_i ||q̇_i||²
          + λ_c Σ_{i<j} max(0, d_safe - ||p_i(q_i+Δq_i)-p_j(q_j+Δq_j)||)²
    s.t. |q̇_i| ≤ v_cap(p)，q_i+Δt q̇_i ∈ [q^- + m_req, q^+ - m_req]
    """

    def __init__(self, cfg: Optional[ControllerConfig] = None):
        self.cfg = cfg or ControllerConfig()

    def solve(self, robots: List[RobotModel], qs: List[np.ndarray],
              goals: List[np.ndarray], affect: Affect, dt: float,
              latency: float = 0.0) -> np.ndarray:
        cfg = self.cfg
        N = len(robots)
        dof = robots[0].dof
        n = N * dof
        margin_req = joint_margin_req(affect, latency)
        q = np.concatenate(qs)
        qnom_aff = np.concatenate([affect_nominal(r, affect, margin_req) for r in robots])
        J = block_diag([r.jacobian() for r in robots])
        xs = np.concatenate([r.position(qi) for r, qi in zip(robots, qs)])
        v_des = []
        for i, r in enumerate(robots):
            x = r.position(qs[i])
            v = cfg.kp * (goals[i] - x)
            nv = np.linalg.norm(v)
            if nv > cfg.v_ee_max:
                v = v * (cfg.v_ee_max / nv)
            v_des.append(v)
        v_des = np.concatenate(v_des)

        rho, lam, dt2 = cfg.rho, cfg.damping, dt * dt
        H = 2.0 * (J.T @ J + (rho * dt2 + lam) * np.eye(n))
        g = 2.0 * (rho * dt * (q - qnom_aff) - J.T @ v_des)

        v_cap = affect.speed_cap * min(r.v_max for r in robots)
        lo = np.full(n, -v_cap)
        hi = np.full(n, v_cap)
        if cfg.enforce_margin:
            for i, r in enumerate(robots):
                sl = slice(i * dof, (i + 1) * dof)
                lo[sl] = np.maximum(lo[sl], (r.q_lower + margin_req - qs[i]) / dt)
                hi[sl] = np.minimum(hi[sl], (r.q_upper - margin_req - qs[i]) / dt)
                # 若初始/扰动使当前配置在边际内，保持至少可停在边界内
                lo[sl] = np.minimum(lo[sl], hi[sl])
        lo = np.minimum(lo, 0.0)
        hi = np.maximum(hi, 0.0)

        # 预计算桌面约束所需的 A 映射（相对末端速度对 qd 的线性映射）
        pair_data = []
        if cfg.coupled and N > 1:
            for i in range(N):
                for j in range(i + 1, N):
                    A = np.zeros((2, n))
                    A[:, i * dof:(i + 1) * dof] = robots[i].B
                    A[:, j * dof:(j + 1) * dof] = -robots[j].B
                    d0 = robots[i].position(qs[i]) - robots[j].position(qs[j])
                    pair_data.append((A, d0))

        # 估计 Lipschitz 用于投影梯度
        eigmax = float(np.linalg.eigvalsh(H)[-1])
        L_est = eigmax
        if pair_data:
            As = np.vstack([p[0] for p in pair_data])
            L_est += 4.0 * cfg.lam_col * dt * dt * (np.linalg.norm(As, 2) ** 2)
        step = 1.0 / max(L_est, 1e-6)

        x = np.zeros(n)
        # 从闭式无约束解热启动
        try:
            x_un = np.linalg.solve(H, -g)
            x = np.clip(x_un, lo, hi)
        except np.linalg.LinAlgError:
            x = np.zeros(n)

        for _ in range(cfg.iters):
            grad = H @ x + g
            for A, d0 in pair_data:
                pred = d0 + dt * (A @ x)
                dist = float(np.linalg.norm(pred))
                if dist < 1e-9:
                    dist = 1e-9
                viol = max(0.0, cfg.d_safe - dist)
                if viol > 0.0:
                    grad += -2.0 * cfg.lam_col * viol * dt * (A.T @ (pred / dist))
            x = np.clip(x - step * grad, lo, hi)
        return x


def simulate_reach(robots: List[RobotModel], goals: List[np.ndarray],
                   affect: Affect, cfg: ControllerConfig,
                   dt: float = 0.05, max_steps: int = 120,
                   latency: float = 0.0) -> Dict[str, Any]:
    ctrl = JointSpaceCollaborativeController(cfg)
    qs = [r.q_nom.copy() for r in robots]
    qnom_aff = [affect_nominal(r, affect, joint_margin_req(affect, latency)) for r in robots]
    traj = []
    min_dist = float("inf")
    coll_steps = 0
    min_jmargin = float("inf")
    energy = 0.0
    nom_dev = 0.0
    for step in range(max_steps):
        xs = [r.position(qi) for r, qi in zip(robots, qs)]
        # 记录当前间距
        if len(robots) > 1:
            for i in range(len(robots)):
                for j in range(i + 1, len(robots)):
                    d = float(np.linalg.norm(xs[i] - xs[j]))
                    min_dist = min(min_dist, d)
                    if d < cfg.d_min:
                        coll_steps += 1
        for r, qi in zip(robots, qs):
            min_jmargin = min(min_jmargin, r.joint_margin(qi))
            nom_dev += float(np.sum((qi - qnom_aff[robots.index(r)]) ** 2))
        qd = ctrl.solve(robots, qs, goals, affect, dt, latency)
        energy += float(np.sum(qd ** 2) * dt)
        for i, r in enumerate(robots):
            qs[i] = np.clip(qs[i] + dt * qd[i * r.dof:(i + 1) * r.dof],
                            r.q_lower, r.q_upper)
        traj.append([r.position(qi).copy() for r, qi in zip(robots, qs)])
        if step % 10 == 0:
            errs = [float(np.linalg.norm(r.position(qi) - g))
                    for r, qi, g in zip(robots, qs, goals)]
            if max(errs) < 0.02:
                break
    final_errs = [float(np.linalg.norm(r.position(qi) - g))
                  for r, qi, g in zip(robots, qs, goals)]
    if len(robots) > 1:
        for i in range(len(robots)):
            for j in range(i + 1, len(robots)):
                min_dist = min(min_dist, float(np.linalg.norm(robots[i].position(qs[i]) -
                                                              robots[j].position(qs[j]))))
    tol = 0.04
    margin_req_final = joint_margin_req(affect, latency)
    success = (max(final_errs) < tol and coll_steps == 0 and
               min_jmargin >= margin_req_final - 1e-6)
    # 归一化为每关节每步的平均偏差
    denom = max(1, (step + 1) * sum(r.dof for r in robots))
    return {
        "success": success,
        "final_error": max(final_errs),
        "collision_steps": coll_steps,
        "min_dist": min_dist,
        "min_joint_margin": min_jmargin,
        "margin_required": margin_req_final,
        "energy": energy,
        "nominal_deviation": nom_dev / denom,
        "steps": step + 1,
        "final_positions": [r.position(qi).tolist() for r, qi in zip(robots, qs)],
    }


# ============================================================
# 4. 任务分配（联盟形成）
# ============================================================


@dataclass
class Task:
    name: str
    pos: np.ndarray
    n_agents: int = 1
    precedence: Optional[str] = None


def task_allocation_cost(robots: List[RobotModel], tasks: List[Task],
                         cost_matrix: np.ndarray, assignment: Dict[str, List[int]]) -> float:
    total = 0.0
    for t_idx, t in enumerate(tasks):
        ids = assignment.get(t.name, [])
        if len(ids) < t.n_agents:
            return float("inf")
        total += sum(float(cost_matrix[i, t_idx]) for i in ids[:t.n_agents])
        if len(ids) > 1:
            # 联盟内关节空间相容性惩罚：基座越近，共享工作空间冲突风险越高
            for a in range(len(ids)):
                for b in range(a + 1, len(ids)):
                    d = float(np.linalg.norm(robots[ids[a]].base - robots[ids[b]].base))
                    total += 0.05 / max(0.1, d)
    return total


def allocate_optimal(robots: List[RobotModel], tasks: List[Task],
                     cost_matrix: np.ndarray) -> Tuple[float, Dict[str, List[int]]]:
    N = len(robots)
    T = len(tasks)
    best_cost = float("inf")
    best_assign: Dict[str, List[int]] = {}
    # 枚举每个机器人去向：0..T-1 任务，T 表示空闲
    for code in range((T + 1) ** N):
        c = code
        buckets: List[List[int]] = [[] for _ in range(T)]
        for i in range(N):
            t = c % (T + 1)
            c //= (T + 1)
            if t < T:
                buckets[t].append(i)
        if any(len(buckets[t]) < tasks[t].n_agents for t in range(T)):
            continue
        assign = {tasks[t].name: buckets[t][:tasks[t].n_agents] for t in range(T)}
        cost = task_allocation_cost(robots, tasks, cost_matrix, assign)
        if cost < best_cost:
            best_cost = cost
            best_assign = assign
    return best_cost, best_assign


def allocate_greedy(robots: List[RobotModel], tasks: List[Task],
                    cost_matrix: np.ndarray) -> Tuple[float, Dict[str, List[int]]]:
    N = len(robots)
    used = set()
    assign: Dict[str, List[int]] = {}
    for t_idx, t in enumerate(tasks):
        avail = [i for i in range(N) if i not in used]
        avail.sort(key=lambda i: cost_matrix[i, t_idx])
        if len(avail) < t.n_agents:
            return float("inf"), {}
        chosen = avail[:t.n_agents]
        assign[t.name] = chosen
        used.update(chosen)
    cost = task_allocation_cost(robots, tasks, cost_matrix, assign)
    return cost, assign


def run_allocation_demo() -> Dict[str, Any]:
    robots = [RobotModel(f"r{i}", (0.0 + 0.2 * i, 0.0), seed=i + 10)
              for i in range(4)]
    tasks = [Task("heavy_carry", np.array([0.0, 0.0]), n_agents=2),
             Task("delicate_place", np.array([0.1, 0.0]), n_agents=2)]
    # 构造一个贪心（按任务顺序）会抢占 T2 专用专家机器人的场景
    # 列：T1, T2；行：r0..r3
    C = np.array([
        [0.10, 0.00],
        [0.10, 0.00],
        [0.20, 1.00],
        [0.20, 1.00],
    ])
    opt_cost, opt_assign = allocate_optimal(robots, tasks, C)
    greedy_cost, greedy_assign = allocate_greedy(robots, tasks, C)
    return {
        "optimal_cost": round(opt_cost, 4),
        "optimal_assignment": opt_assign,
        "greedy_cost": round(greedy_cost, 4),
        "greedy_assignment": greedy_assign,
        "optimality_gap": round(greedy_cost - opt_cost, 4),
    }



# ============================================================
# 4b. 分布式 ADMM 一致性求解（交接/协同搬运的 EE 速度共识）
# ============================================================


def run_admm_demo(iters_checkpoint: Tuple[int, ...] = (5, 20, 100)) -> Dict[str, Any]:
    """两个机器人协作交接：要求 EE 速度一致 (J1 qd1 = J2 qd2)，但各自局部目标不同。

    局部目标承袭定义 3（不含碰撞项），用 ADMM 在 EE 速度层做共识；
    与等式约束 KKT 精确解比较，验证收敛性。
    """
    robots, _ = build_swap_scenario(0)
    affect = Affect("calm", 0.8)
    dt = 0.05
    rho, lam = 0.25, 0.05
    qs = [r.q_nom.copy() for r in robots]
    v_des = [np.array([0.20, 0.05]), np.array([0.15, -0.05])]
    margin_req = joint_margin_req(affect, 0.0)
    qnom_aff = [affect_nominal(r, affect, margin_req) for r in robots]

    Hs, gs, Js = [], [], []
    for i, r in enumerate(robots):
        J = r.jacobian()
        H = 2.0 * (J.T @ J + (rho * dt * dt + lam) * np.eye(r.dof))
        g = 2.0 * (rho * dt * (qs[i] - qnom_aff[i]) - J.T @ v_des[i])
        Hs.append(H)
        gs.append(g)
        Js.append(J)

    # 集中式 KKT：min 0.5 x^T H x + g^T x  s.t. J1 x1 - J2 x2 = 0
    H_full = block_diag(Hs)
    g_full = np.concatenate(gs)
    A = np.hstack([Js[0], -Js[1]])
    K = np.block([[H_full, A.T], [A, np.zeros((A.shape[0], A.shape[0]))]])
    rhs = np.concatenate([-g_full, np.zeros(A.shape[0])])
    sol = np.linalg.solve(K, rhs)
    x_star = sol[:H_full.shape[0]]
    obj_star = 0.5 * x_star @ H_full @ x_star + g_full @ x_star

    mu = 2.0
    x = [np.zeros(r.dof) for r in robots]
    z = np.zeros(2)
    u = [np.zeros(2), np.zeros(2)]
    records = {}
    for it in range(1, max(iters_checkpoint) + 1):
        for i, r in enumerate(robots):
            M = Hs[i] + mu * Js[i].T @ Js[i]
            b = -gs[i] + mu * Js[i].T @ (z - u[i])
            x[i] = np.linalg.solve(M, b)
        ys = [Js[i] @ x[i] for i in range(2)]
        z = 0.5 * ((ys[0] + u[0]) + (ys[1] + u[1]))
        for i in range(2):
            u[i] = u[i] + ys[i] - z
        if it in iters_checkpoint:
            x_cat = np.concatenate(x)
            obj = 0.5 * x_cat @ H_full @ x_cat + g_full @ x_cat
            records[it] = {
                "consensus_residual": float(np.linalg.norm(ys[0] - ys[1])),
                "primal_error": float(np.linalg.norm(x_cat - x_star)),
                "objective_gap": float(abs(obj - obj_star)),
            }
    return {"records": records, "admm_mu": mu,
            "optimal_objective": float(obj_star)}


# ============================================================
# 5. 合成实验：交换任务、情感、消融
# ============================================================


def build_swap_scenario(seed: int = 0):
    a = RobotModel("armA", (-0.30, 0.02), seed=seed + 1)
    b = RobotModel("armB", (0.30, -0.02), seed=seed + 2)
    # 目标交换位置：直线相向运动必冲突，耦合控制器应绕行
    goals = [b.position(b.q_nom).copy(), a.position(a.q_nom).copy()]
    return [a, b], goals


def run_swap_comparison(affect: Affect = Affect("calm", 0.8),
                        seed: int = 0) -> Dict[str, Any]:
    robots, goals = build_swap_scenario(seed)
    cfg_coupled = ControllerConfig(coupled=True)
    cfg_indep = ControllerConfig(coupled=False)
    res_c = simulate_reach(robots, goals, affect, cfg_coupled)
    res_i = simulate_reach(robots, goals, affect, cfg_indep)
    return {"coupled": res_c, "independent": res_i}


def run_ablation(seed: int = 0) -> Dict[str, Dict[str, Any]]:
    robots, goals = build_swap_scenario(seed)
    anxious = Affect("anxious", 0.8)
    configs = {
        "A0_full": (ControllerConfig(coupled=True), anxious),
        "A1_no_coupling": (ControllerConfig(coupled=False), anxious),
        "A2_no_margin": (ControllerConfig(coupled=True, enforce_margin=False), anxious),
        "A3_no_redundancy": (ControllerConfig(coupled=True, rho=0.0), anxious),
        "A4_no_affect": (ControllerConfig(coupled=True), Affect("calm", 0.8)),
    }
    out = {}
    for name, (cfg, aff) in configs.items():
        out[name] = simulate_reach(robots, goals, aff, cfg)
    return out


def run_swap_sweep(n_seeds: int = 5) -> Dict[str, Any]:
    out = {"coupled": {"success": [], "collision_steps": [], "min_dist": [],
                       "energy": [], "steps": [], "nominal_deviation": []},
           "independent": {"success": [], "collision_steps": [], "min_dist": [],
                           "energy": [], "steps": [], "nominal_deviation": []}}
    for seed in range(n_seeds):
        comp = run_swap_comparison(Affect("calm", 0.8), seed)
        for k in ("coupled", "independent"):
            for metric in out[k]:
                out[k][metric].append(comp[k][metric])
    summary = {}
    for k, vals in out.items():
        summary[k] = {
            "success_rate": float(np.mean([1.0 if v else 0.0 for v in vals["success"]])),
            "mean_collision_steps": float(np.mean(vals["collision_steps"])),
            "mean_min_dist": float(np.mean(vals["min_dist"])),
            "mean_energy": float(np.mean(vals["energy"])),
            "mean_steps": float(np.mean(vals["steps"])),
            "mean_nominal_deviation": float(np.mean(vals["nominal_deviation"])),
        }
    return summary


def run_affect_comparison(seed: int = 0) -> Dict[str, Any]:
    robots, goals = build_swap_scenario(seed)
    res = {}
    for label in ("calm", "anxious", "excited", "fatigued"):
        aff = Affect(label, 0.8)
        r = simulate_reach(robots, goals, aff, ControllerConfig(coupled=True))
        res[label] = {
            "success": r["success"],
            "energy": round(r["energy"], 4),
            "nominal_deviation": round(r["nominal_deviation"], 4),
            "min_joint_margin": round(r["min_joint_margin"], 4),
            "margin_required": round(r["margin_required"], 4),
            "min_dist": round(r["min_dist"], 4),
        }
    return res


def run_all_demos() -> None:
    print("=" * 72)
    print("[Demo 1] 多源乱序事件：朴素接收序 vs 水位线重排")
    wm = run_watermark_demo()
    print(f"  朴素提交块数={wm['naive_chunks']}  水位线提交块数={wm['watermark_chunks']}  "
          f"迟到拒收={wm['rejected_late']}")
    print(f"  朴素顺序={wm['naive_order']}")
    print(f"  水位线顺序={wm['watermark_order']}")
    print()

    print("=" * 72)
    print("[Demo 2] 双机械臂交换位置：独立 Cartesian vs 耦合关节空间 QP")
    comp = run_swap_comparison()
    for k, r in comp.items():
        print(f"  {k:12s}: success={r['success']} min_dist={r['min_dist']:.3f} "
              f"collision_steps={r['collision_steps']} err={r['final_error']:.3f} "
              f"energy={r['energy']:.2f} steps={r['steps']} "
              f"jmargin={r['min_joint_margin']:.3f}")
    print()

    print("=" * 72)
    print("[Demo 3] 情感调制的关节空间 nominal / 速度上限")
    aff = run_affect_comparison()
    for k, v in aff.items():
        print(f"  {k:10s}: success={v['success']} energy={v['energy']:.3f} "
              f"nom_dev={v['nominal_deviation']:.4f} "
              f"jmargin={v['min_joint_margin']:.3f} (req={v['margin_required']:.3f}) "
              f"min_dist={v['min_dist']:.3f}")
    print()

    print("=" * 72)
    print("[Demo 3b] 5-seed 交换场景统计")
    sweep = run_swap_sweep(5)
    for k, v in sweep.items():
        print(f"  {k:12s}: success_rate={v['success_rate']:.2f} "
              f"coll_steps={v['mean_collision_steps']:.1f} "
              f"min_dist={v['mean_min_dist']:.3f} energy={v['mean_energy']:.2f} "
              f"steps={v['mean_steps']:.1f} nom_dev={v['mean_nominal_deviation']:.4f}")
    print()

    print("=" * 72)
    print("[Demo 3c] 分布式 ADMM：双机 EE 速度共识收敛（对比 KKT 精确解）")
    admm = run_admm_demo()
    print(f"  optimal_objective={admm['optimal_objective']:.4f}  mu={admm['admm_mu']}")
    for it, rec in admm["records"].items():
        print(f"  iter={it:3d}: residual={rec['consensus_residual']:.3e} "
              f"primal_err={rec['primal_error']:.3e} obj_gap={rec['objective_gap']:.3e}")
    print()

    print("=" * 72)
    print("[Demo 4] 联盟任务分配：贪心 vs 穷举最优")
    alloc = run_allocation_demo()
    print(f"  optimal={alloc['optimal_cost']} assign={alloc['optimal_assignment']}")
    print(f"  greedy ={alloc['greedy_cost']} assign={alloc['greedy_assignment']} "
          f"gap={alloc['optimality_gap']}")
    print()

    print("=" * 72)
    print("[Demo 5] 消融实验（交换场景）")
    abl = run_ablation()
    for k, r in abl.items():
        print(f"  {k:18s}: success={r['success']} coll_steps={r['collision_steps']} "
              f"min_dist={r['min_dist']:.3f} "
              f"jmargin={r['min_joint_margin']:.3f}(req={r['margin_required']:.3f}) "
              f"energy={r['energy']:.2f} nom_dev={r['nominal_deviation']:.4f}")
    print("=" * 72)


if __name__ == "__main__":
    run_all_demos()
