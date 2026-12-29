from __future__ import annotations

from dataclasses import dataclass, field
from collections import deque
from typing import Dict, List, Optional, Tuple, Any
import math
import numpy as np


# ==================== 0. Affect / latency / contact primitives ====================

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}[self.label]

    @property
    def slip_gain(self) -> float:
        return {"calm": 10.0, "anxious": 16.0, "excited": 12.0, "fatigued": 9.0}[self.label]


def u_pred(L: float, v_norm: float = 0.35, a_norm: float = 0.15) -> float:
    """第 3 轮定义 4 的预测不确定性上界，夹在 [0,1]。"""
    L = max(0.0, float(L))
    return float(min(1.0, v_norm * L + 0.5 * a_norm * L * L))


def margin_requirement(affect: Affect, L: float, base: float = 0.30,
                        kappa: float = 0.25) -> float:
    """延迟/情感共同决定的力闭合边际要求。"""
    return float(min(0.90, base + affect.margin_boost + kappa * u_pred(L)))


def force_closure_margin(f_n: float, f_t: float, mu: float) -> float:
    """摩擦锥力闭合边际：m_fc = (mu*f_n - |f_t|) / (mu*f_n + eps)。

    m_fc >= req 等价于 f_n >= |f_t| / (mu * (1 - req))。
    """
    denom = mu * max(float(f_n), 1e-9)
    return float((denom - abs(float(f_t))) / (denom + 1e-9))


def required_normal_force(f_t: float, mu: float, req: float) -> float:
    if req >= 1.0:
        return float("inf")
    return abs(float(f_t)) / max(1e-9, mu * (1.0 - req))


# ==================== 1. Delay-aware gripper control ====================

@dataclass
class ObjectSpec:
    name: str
    mass: float
    mu: float
    f_max: float
    fragile: bool = False
    fto_ok: bool = True


@dataclass
class GripperCommand:
    f_n: float
    mode: str = "hold"          # hold / boost / limit / hold_fail
    margin_req: float = 0.0
    margin_pred: float = 0.0
    feasible: bool = True


class DelayAwareGripperController:
    """GM-MT-EMBC 夹爪控制：延迟/情感感知的力闭合 + 滑移前馈。"""

    def __init__(self, obj: ObjectSpec, affect: Affect, L_est: float,
                 base_margin: float = 0.30, kappa: float = 0.25):
        self.obj = obj
        self.affect = affect
        self.L_est = float(L_est)
        self.base_margin = base_margin
        self.kappa = kappa
        self.req = margin_requirement(affect, L_est, base_margin, kappa)

    def command(self, f_load: float, slip_est: float = 0.0) -> GripperCommand:
        # 静态力闭合所需法向力 + 滑移前馈增力
        f_static = required_normal_force(f_load, self.obj.mu, self.req)
        f_boost = self.affect.slip_gain * max(0.0, float(slip_est))
        f_n = min(self.obj.f_max, max(0.0, f_static + f_boost))
        m_pred = force_closure_margin(f_n, f_load, self.obj.mu)
        feasible = m_pred >= self.req - 1e-9
        mode = "hold" if feasible else "hold_fail"
        if f_boost > 1e-6 and feasible:
            mode = "boost"
        if f_n >= self.obj.f_max - 1e-9 and f_static > self.obj.f_max:
            mode = "limit" if feasible else "hold_fail"
        return GripperCommand(f_n, mode, self.req, m_pred, feasible)


def simulate_grasp(obj: ObjectSpec, affect: Affect, L_cmd: float, L_obs: float,
                   adaptive: bool = True, fixed_force: float = 20.0,
                   disturbance: float = 0.6, disturbance_time: float = 0.4,
                   T: float = 1.6, dt: float = 0.02) -> Dict[str, Any]:
    """合成抓取动力学：延迟指令 + 延迟滑移反馈 + 扰动负载。"""
    ctrl = DelayAwareGripperController(obj, affect, L_obs)
    F_nom = obj.mass * 9.81
    F_load = F_nom

    if adaptive:
        init_cmd = ctrl.command(F_nom, 0.0)
        current_f = init_cmd.f_n
    else:
        init_cmd = None
        current_f = fixed_force

    cmd_delay = max(0, int(round(L_cmd / dt)))
    obs_delay = max(0, int(round(L_obs / dt)))
    pending: deque = deque()             # (arrive_step, f_n)
    slip_hist: deque = deque()           # 历史滑移速度，用于延迟观测
    slip_v = 0.0
    slip_disp = 0.0
    max_slip = 0.0
    max_force = current_f
    margins: List[float] = []
    infeasible = 0
    n_steps = int(round(T / dt))

    for step in range(n_steps):
        t = step * dt
        # 扰动在 disturbance_time 施加
        F_load = F_nom * (1.0 + disturbance if t >= disturbance_time else 1.0)

        # 应用到达的延迟指令
        while pending and pending[0][0] <= step:
            _, current_f = pending.popleft()
        max_force = max(max_force, current_f)

        # 延迟观测的滑移速度
        slip_hist.append(slip_v)
        if len(slip_hist) > obs_delay + 1:
            slip_hist.popleft()
        slip_obs = slip_hist[0] if len(slip_hist) > obs_delay else 0.0

        # 滑移动力学
        m = force_closure_margin(current_f, F_load, obj.mu)
        margins.append(m)
        if m < 0.0:
            a_slip = (F_load - obj.mu * current_f) / max(obj.mass, 1e-6)
            slip_v = min(2.0, slip_v + a_slip * dt)
        else:
            slip_v = max(0.0, slip_v - 20.0 * dt)
        slip_disp += slip_v * dt
        max_slip = max(max_slip, slip_v)

        # 控制器按延迟观测更新指令
        if adaptive and t >= disturbance_time:
            cmd = ctrl.command(F_load, slip_obs)
            if not cmd.feasible:
                infeasible += 1
            arrive = step + 1 + cmd_delay
            if not pending or pending[-1][1] != cmd.f_n:
                pending.append((arrive, cmd.f_n))

    # 成功判据：不滑脱（最大滑速/位移小）且不夹碎（不超过 f_max）
    success = (max_slip < 0.8 and slip_disp < 0.25 and max_force <= obj.f_max + 1e-6)
    return {
        "object": obj.name,
        "adaptive": adaptive,
        "L_cmd": L_cmd,
        "L_obs": L_obs,
        "max_slip": round(max_slip, 3),
        "slip_disp": round(slip_disp, 3),
        "max_force": round(max_force, 2),
        "min_margin": round(min(margins), 3),
        "infeasible_steps": infeasible,
        "success": bool(success),
    }


# ==================== 2. Watermarked event automaton / hybrid gripper ====================

@dataclass
class TimedEvent:
    src_time: float
    seq: int
    name: str
    recv_time: float
    delay: float


TASK_TRANSITIONS = {
    ("start", "reach_target"): "reached",
    ("reached", "grasp_success"): "grasped",
    ("grasped", "carry_complete"): "carried",
    ("carried", "place_ok"): "placed",
    ("placed", "handoff_complete"): "handed",
    ("handed", "release_ok"): "done",
}

GRIPPER_TRANSITIONS = {
    ("open", "touch"): "contact",
    ("contact", "close"): "closing",
    ("closing", "force_closure"): "holding",
    ("holding", "slip"): "slip_recovery",
    ("slip_recovery", "force_closure"): "holding",
    ("slip_recovery", "slip"): "slip_recovery",
    ("holding", "release"): "released",
}


def run_task_automaton(events: List[TimedEvent], mode: str = "watermark",
                       L_max: Optional[float] = None) -> Dict[str, Any]:
    """mode='naive' 按接收顺序驱动；mode='watermark' 按事件时间重排。"""
    if mode == "naive":
        ordered = sorted(events, key=lambda e: (e.recv_time, e.seq))
        skipped = 0
        states = ["start"]
        cur = "start"
        for e in ordered:
            nxt = TASK_TRANSITIONS.get((cur, e.name))
            if nxt is None:
                skipped += 1
                continue
            cur = nxt
            states.append(cur)
        return {"mode": mode, "states": states, "chunks": len(states) - 1,
                "skipped": skipped, "late_rejected": 0}

    # 事件时间水位线：W(t) = t - (L_max + delta)，delta=0
    if L_max is None:
        L_max = max(e.delay for e in events)
    arrivals = sorted(events, key=lambda e: (e.recv_time, e.seq))
    buf: List[TimedEvent] = []
    ordered: List[TimedEvent] = []
    last_processed_src = -1e9
    late_rejected = 0
    for ev in arrivals:
        buf.append(ev)
        W = ev.recv_time - L_max
        ready = [x for x in buf if x.src_time <= W + 1e-12]
        buf = [x for x in buf if x.src_time > W + 1e-12]
        ready.sort(key=lambda x: (x.src_time, x.seq))
        for r in ready:
            if r.src_time < last_processed_src - 1e-12:
                late_rejected += 1
                continue
            ordered.append(r)
            last_processed_src = max(last_processed_src, r.src_time)
    buf.sort(key=lambda x: (x.src_time, x.seq))
    for r in buf:
        if r.src_time < last_processed_src - 1e-12:
            late_rejected += 1
        else:
            ordered.append(r)
            last_processed_src = max(last_processed_src, r.src_time)

    cur = "start"
    states = ["start"]
    skipped = 0
    for e in ordered:
        nxt = TASK_TRANSITIONS.get((cur, e.name))
        if nxt is None:
            skipped += 1
            continue
        cur = nxt
        states.append(cur)
    return {"mode": mode, "states": states, "chunks": len(states) - 1,
            "skipped": skipped, "late_rejected": late_rejected}


def run_gripper_hybrid_automaton(events: List[TimedEvent],
                                 L_max: Optional[float] = None) -> Dict[str, Any]:
    """把夹爪接触事件接入事件时间水位线，输出接触阶段序列。"""
    if L_max is None:
        L_max = max(e.delay for e in events)
    arrivals = sorted(events, key=lambda e: (e.recv_time, e.seq))
    buf: List[TimedEvent] = []
    ordered: List[TimedEvent] = []
    for ev in arrivals:
        buf.append(ev)
        W = ev.recv_time - L_max
        ready = sorted([x for x in buf if x.src_time <= W + 1e-12],
                       key=lambda x: (x.src_time, x.seq))
        buf = [x for x in buf if x.src_time > W + 1e-12]
        ordered.extend(ready)
    buf.sort(key=lambda x: (x.src_time, x.seq))
    ordered.extend(buf)

    cur = "open"
    phases = ["open"]
    holding_chunks = 0
    for e in ordered:
        nxt = GRIPPER_TRANSITIONS.get((cur, e.name))
        if nxt is None:
            continue
        if cur == "slip_recovery" and nxt == "holding":
            holding_chunks += 1
        cur = nxt
        phases.append(cur)
    return {"phases": phases, "final": cur, "recoveries": holding_chunks}


# ==================== 3. Multi-task learning: shared trunk + adapters + PCGrad ====================

def make_multitask_data(seed: int = 0, n_train: int = 80, n_test: int = 300,
                        d: int = 6):
    rng = np.random.default_rng(seed)

    def sample(n: int) -> Tuple[np.ndarray, np.ndarray]:
        x = rng.normal(0.0, 1.0, size=(n, d))
        u = x[:, 0] + 0.8 * x[:, 1]
        v = x[:, 2] - 0.6 * x[:, 3]
        y = np.stack([
            np.maximum(0.0, u),
            np.maximum(0.0, -u),
            np.maximum(0.0, v),
            np.maximum(0.0, -v),
        ], axis=1)
        y = y + 0.08 * rng.normal(size=y.shape)
        return x, y

    xtr, ytr = sample(n_train)
    xte, yte = sample(n_test)
    return xtr, ytr, xte, yte


class SharedTrunkAdapters:
    """GMT-MT：共享编码器 E_θ + 每任务非线性 adapter；可选 PCGrad。"""

    def __init__(self, d: int, h: int, tasks: int, seed: int = 0,
                 use_adapter: bool = True, use_pcgrad: bool = False,
                 independent: bool = False):
        rng = np.random.default_rng(seed)
        self.d, self.h, self.tasks = d, h, tasks
        self.use_adapter = use_adapter
        self.use_pcgrad = use_pcgrad
        self.independent = independent
        # 共享编码器 W (d x h)；独立基线则为每任务一个 W_t
        if independent:
            self.W = rng.normal(0.0, 0.4, size=(tasks, d, h))
        else:
            self.W = rng.normal(0.0, 0.4, size=(d, h))
        if use_adapter or independent:
            self.U = rng.normal(0.0, 0.3, size=(tasks, h, h))
            self.b = np.zeros((tasks, h))
            self.v = rng.normal(0.0, 0.3, size=(tasks, h))
            self.c = np.zeros(tasks)
        else:
            self.v = rng.normal(0.0, 0.3, size=(tasks, h))
            self.c = np.zeros(tasks)
        self.params = self._pack()
        self.m = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.vv = {k: np.zeros_like(v) for k, v in self.params.items()}
        self.t = 0

    def _pack(self) -> Dict[str, np.ndarray]:
        p = {"W": self.W, "v": self.v, "c": self.c}
        if hasattr(self, "U"):
            p["U"] = self.U
            p["b"] = self.b
        return p

    def _forward_task(self, x: np.ndarray, t: int):
        if self.independent:
            z = x @ self.W[t]
        else:
            z = x @ self.W
        if self.use_adapter or self.independent:
            pre = z @ self.U[t] + self.b[t]
            a = np.tanh(pre)
            y = a @ self.v[t] + self.c[t]
            return y, (x, z, pre, a)
        y = z @ self.v[t] + self.c[t]
        return y, (x, z, None, z)

    def _backward_task(self, t: int, y_pred: np.ndarray, y_true: np.ndarray,
                       cache) -> Tuple[float, Dict[str, np.ndarray]]:
        x, z, pre, a = cache
        n = x.shape[0]
        dLdy = 2.0 * (y_pred - y_true) / n  # (n,)
        grads: Dict[str, np.ndarray] = {}
        if self.use_adapter or self.independent:
            grads["v"] = a.T @ dLdy
            grads["c"] = np.array(dLdy.sum())
            dLda = np.outer(dLdy, self.v[t])
            dpre = dLda * (1.0 - a * a)
            grads["U"] = z.T @ dpre
            grads["b"] = dpre.sum(axis=0)
            dz = dpre @ self.U[t].T
        else:
            grads["v"] = z.T @ dLdy
            grads["c"] = np.array(dLdy.sum())
            dz = np.outer(dLdy, self.v[t])
        if self.independent:
            grads["W_t"] = x.T @ dz
        else:
            grads["W"] = x.T @ dz
        loss = float(np.mean((y_pred - y_true) ** 2))
        return loss, grads

    def loss_and_grads(self, x: np.ndarray, y: np.ndarray,
                       tasks: Optional[List[int]] = None):
        tasks = list(range(self.tasks)) if tasks is None else tasks
        losses = []
        task_grads: List[Dict[str, np.ndarray]] = []
        for t in tasks:
            yp, cache = self._forward_task(x, t)
            loss, g = self._backward_task(t, yp, y[:, t], cache)
            losses.append(loss)
            task_grads.append(g)

        total: Dict[str, np.ndarray] = {}
        # 共享编码器 W 的梯度（可 PCGrad）
        if not self.independent:
            ws = [g["W"] for g in task_grads]
            if self.use_pcgrad and len(ws) > 1:
                proj_ws = []
                for i, g in enumerate(ws):
                    gp = g.copy()
                    for j, gj in enumerate(ws):
                        if i == j:
                            continue
                        dot = float(np.sum(gp * gj))
                        denom = float(np.sum(gj * gj)) + 1e-12
                        if dot < 0.0:
                            gp = gp - (dot / denom) * gj
                    proj_ws.append(gp)
                total["W"] = np.mean(proj_ws, axis=0)
            else:
                total["W"] = np.mean(ws, axis=0)
        # 非共享参数：逐任务累加
        for key in ("v", "c", "U", "b"):
            if any(key in g for g in task_grads):
                arr = np.zeros_like(self.params[key])
                for t, g in zip(tasks, task_grads):
                    if key in g:
                        arr[t] = g[key]
                total[key] = arr
        if self.independent:
            arr = np.zeros_like(self.W)
            for t, g in zip(tasks, task_grads):
                arr[t] = g["W_t"]
            total["W"] = arr
        return float(np.mean(losses)), total

    def adam_step(self, grads: Dict[str, np.ndarray], lr: float = 0.02,
                  beta1: float = 0.9, beta2: float = 0.999, eps: float = 1e-8):
        self.t += 1
        for k, g in grads.items():
            self.m[k] = beta1 * self.m[k] + (1 - beta1) * g
            self.vv[k] = beta2 * self.vv[k] + (1 - beta2) * (g * g)
            mhat = self.m[k] / (1 - beta1 ** self.t)
            vhat = self.vv[k] / (1 - beta2 ** self.t)
            self.params[k] -= lr * mhat / (np.sqrt(vhat) + eps)
        self.W, self.v, self.c = self.params["W"], self.params["v"], self.params["c"]
        if "U" in self.params:
            self.U, self.b = self.params["U"], self.params["b"]

    def fit(self, x: np.ndarray, y: np.ndarray, steps: int = 900,
            lr: float = 0.02, weight_decay: float = 1e-4) -> List[float]:
        hist = []
        for _ in range(steps):
            loss, grads = self.loss_and_grads(x, y)
            grads["W"] = grads["W"] + weight_decay * self.W
            self.adam_step(grads, lr=lr)
            hist.append(loss)
        return hist

    def predict(self, x: np.ndarray) -> np.ndarray:
        preds = []
        for t in range(self.tasks):
            yp, _ = self._forward_task(x, t)
            preds.append(yp)
        return np.stack(preds, axis=1)

    def test_mse(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        pred = self.predict(x)
        return np.mean((pred - y) ** 2, axis=0)


def gradient_conflict_rate(model: SharedTrunkAdapters, x: np.ndarray,
                           y: np.ndarray) -> float:
    """统计共享编码器各任务梯度对之间的负余弦比例。"""
    gs = []
    for t in range(model.tasks):
        yp, cache = model._forward_task(x, t)
        _, g = model._backward_task(t, yp, y[:, t], cache)
        gs.append((g["W"] if "W" in g else g["W_t"]).ravel())
    conflicts = 0
    total = 0
    for i in range(len(gs)):
        for j in range(i + 1, len(gs)):
            ni, nj = np.linalg.norm(gs[i]), np.linalg.norm(gs[j])
            if ni > 1e-9 and nj > 1e-9:
                total += 1
                if np.dot(gs[i], gs[j]) / (ni * nj) < 0.0:
                    conflicts += 1
    return conflicts / max(1, total)


def run_multitask_benchmark(seeds: List[int] = [0, 1, 2],
                            n_train: int = 80, steps: int = 900) -> Dict[str, Any]:
    configs = {
        "independent": dict(use_adapter=True, use_pcgrad=False, independent=True),
        "naive_shared": dict(use_adapter=False, use_pcgrad=False, independent=False),
        "pcgrad_shared": dict(use_adapter=False, use_pcgrad=True, independent=False),
        "gmt_shared_adapter": dict(use_adapter=True, use_pcgrad=False, independent=False),
        "gmt_shared_adapter_pcgrad": dict(use_adapter=True, use_pcgrad=True, independent=False),
    }
    out: Dict[str, List[np.ndarray]] = {k: [] for k in configs}
    conflicts: Dict[str, List[float]] = {k: [] for k in configs}
    for seed in seeds:
        xtr, ytr, xte, yte = make_multitask_data(seed=seed, n_train=n_train)
        for name, cfg in configs.items():
            model = SharedTrunkAdapters(d=xtr.shape[1], h=4, tasks=ytr.shape[1],
                                        seed=seed, **cfg)
            model.fit(xtr, ytr, steps=steps)
            out[name].append(model.test_mse(xte, yte))
            conflicts[name].append(gradient_conflict_rate(model, xtr, ytr))
    summary = {}
    for name in configs:
        mse = np.mean(np.stack(out[name], axis=0), axis=0)
        summary[name] = {
            "per_task_mse": [round(float(v), 4) for v in mse],
            "avg_mse": round(float(np.mean(mse)), 4),
            "conflict_rate": round(float(np.mean(conflicts[name])), 3),
        }
    return summary


# ==================== 4. Synthetic self-check demo ====================

def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 水位线重排 vs 朴素接收序（乱序源事件）")
    names = ["reach_target", "grasp_success", "carry_complete",
             "place_ok", "handoff_complete", "release_ok"]
    delays = [1.5, 0.1, 1.4, 0.15, 0.05, 0.2]
    events = [TimedEvent(float(i), i, names[i], i + delays[i], delays[i])
              for i in range(6)]
    naive = run_task_automaton(events, mode="naive")
    wm = run_task_automaton(events, mode="watermark")
    print(f"  naive:     chunks={naive['chunks']} states={naive['states']}")
    print(f"  watermark: chunks={wm['chunks']} states={wm['states']} late={wm['late_rejected']}")

    print("=" * 72)
    print("[Demo 2] 夹爪混合接触自动机（touch/close/closure/slip/recovery/release）")
    gnames = ["touch", "close", "force_closure", "slip", "force_closure", "release"]
    gdelays = [0.05, 0.1, 0.2, 1.2, 0.05, 0.1]
    gevents = [TimedEvent(0.2 + i, i, gnames[i], 0.2 + i + gdelays[i], gdelays[i])
               for i in range(len(gnames))]
    gh = run_gripper_hybrid_automaton(gevents)
    print(f"  phases={gh['phases']}")
    print(f"  final={gh['final']} slip_recoveries={gh['recoveries']}")

    print("=" * 72)
    print("[Demo 3] 夹爪力闭合 + 延迟滑移反馈：固定力 vs 延迟/情感感知自适应")
    fragile = ObjectSpec("fragile_cup", mass=0.3, mu=0.6, f_max=25.0, fragile=True)
    slippery = ObjectSpec("slippery_heavy", mass=1.5, mu=0.45, f_max=75.0)
    for obj, fixed in [(fragile, 30.0), (slippery, 22.0)]:
        for L in (0.02, 0.80):
            aff = Affect("anxious", 0.8)
            r_fixed = simulate_grasp(obj, aff, L, L, adaptive=False, fixed_force=fixed)
            r_adap = simulate_grasp(obj, aff, L, L, adaptive=True)
            print(f"  {obj.name:<14s} L={L:.2f} | fixed: success={r_fixed['success']} "
                  f"max_slip={r_fixed['max_slip']} disp={r_fixed['slip_disp']} "
                  f"max_f={r_fixed['max_force']} | adaptive: success={r_adap['success']} "
                  f"max_slip={r_adap['max_slip']} disp={r_adap['slip_disp']} "
                  f"max_f={r_adap['max_force']} min_margin={r_adap['min_margin']} "
                  f"infeasible_steps={r_adap['infeasible_steps']}")

    print("=" * 72)
    print("[Demo 4] 多任务学习：冲突梯度任务族上的共享/适配器/PCGrad")
    mt = run_multitask_benchmark()
    for name, stats in mt.items():
        print(f"  {name:<28s} avg_mse={stats['avg_mse']:.4f} "
              f"per_task={stats['per_task_mse']} conflict={stats['conflict_rate']}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
