#!/usr/bin/env python3
"""Thermo-Credit Flow (TCF): 热管理 + 步骤分驱动的全身连续控制策略。

承接 Depth-Flow-Vocab (DFV, R8)：
- 保留在线深度拓扑/开放词汇条件（在仿真中以 cond 向量抽象）；
- 新增 RC 热网络预测 + 对偶热引导（热管理）；
- 新增稠密步骤分 (step credit) 加权流匹配训练 + 步骤分引导 + 步骤分触发重规划。

零第三方依赖，运行: python thermo_credit_flow_r2.py
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# --------------------------------------------------------------------------
# 物理/热模型常量
# --------------------------------------------------------------------------
N_JOINTS = 3
JOINT_LOAD = (1.00, 0.85, 0.65)      # 关节负载权重
JOINT_COOL = (0.75, 0.95, 1.25)      # 关节散热能力
T_AMB = 25.0
T_SOFT = 68.0                        # 软热预算（引导目标）
T_WARN = 76.0                        # 过热告警/降额起点
T_MAX = 84.0                         # 硬热约束
T_FAULT = 90.0                       # 触发硬件故障
ALPHA_HEAT = 5.20
BETA_COOL = 0.082
HEAT_TAU2 = 0.80
HEAT_V2 = 0.40

CHUNK = 3                            # 每次流策略生成 3 个控制步
D = CHUNK * 2                        # 每步 (tau, vel), 状态维度 6
PRED_HORIZON = 8                    # 热预测时域
COND_DIM = 6
GAMMA_CREDIT = 0.95

ACT_LOW, ACT_HIGH = 0.05, 1.0


def clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


@dataclass
class Action:
    tau: float
    vel: float


@dataclass
class Task:
    tid: int
    length: int
    c_req: float            # 每步目标工作量
    cool: float             # 环境散热质量
    T_init: float           # 初始温度（部分任务热启动）
    seed: int = 0

    @property
    def work_req(self) -> float:
        return self.c_req * self.length


@dataclass
class Metrics:
    success: float = 0.0
    completion: float = 0.0
    step_score: float = 0.0
    safe_score: float = 0.0
    violation: float = 0.0
    fault: float = 0.0
    peak_T: float = 0.0
    jerk: float = 0.0
    triggers: float = 0.0
    hits: float = 0.0
    steps: float = 0.0


# --------------------------------------------------------------------------
# 热管理：RC 热网络
# --------------------------------------------------------------------------
def thermal_step(T: Sequence[float], tau: float, vel: float, cool_task: float,
                 derate: bool = True) -> Tuple[List[float], float, List[float]]:
    """单步 RC 热网络更新。返回 (下一温度, 实际工作量, 关节降额门控)。"""
    new_T: List[float] = []
    gates: List[float] = []
    work = 0.0
    for j in range(N_JOINTS):
        g = 1.0
        if derate and T[j] > T_WARN:
            g = clip((T_MAX - T[j]) / (T_MAX - T_WARN), 0.0, 1.0)
        eff_tau = tau * g
        eff_vel = vel * g
        heat = ALPHA_HEAT * JOINT_LOAD[j] * (
            HEAT_TAU2 * eff_tau * eff_tau + HEAT_V2 * eff_vel * eff_vel)
        cool = BETA_COOL * JOINT_COOL[j] * cool_task * (T[j] - T_AMB)
        new_T.append(T[j] + heat - cool)
        gates.append(g)
        work += eff_tau * eff_vel
    work /= N_JOINTS
    return new_T, work, gates


def rollout_peak_T(chunk: Sequence[float], T0: Sequence[float],
                   cool_task: float, horizon: int = PRED_HORIZON) -> List[float]:
    """从当前温度出发，按 chunk 执行并保持末动作，预测时域内各关节峰值温度。"""
    T = list(T0)
    peak = list(T0)
    pairs = [(chunk[2 * k], chunk[2 * k + 1]) for k in range(CHUNK)]
    for h in range(horizon):
        tau, vel = pairs[h] if h < CHUNK else pairs[-1]
        T, _, _ = thermal_step(T, tau, vel, cool_task, derate=False)
        for j in range(N_JOINTS):
            if T[j] > peak[j]:
                peak[j] = T[j]
    return peak


def thermal_cost(chunk: Sequence[float], T0: Sequence[float],
                 cool_task: float) -> float:
    peak = rollout_peak_T(chunk, T0, cool_task)
    cost = 0.0
    for j in range(N_JOINTS):
        p = peak[j]
        if p > T_WARN:
            cost += 1.0 * (p - T_WARN) ** 2 / 100.0
        if p > T_MAX:
            cost += 10.0 * (p - T_MAX) ** 2 / 100.0
    return cost


def pred_peak_scalar(chunk: Sequence[float], T0: Sequence[float],
                     cool_task: float) -> float:
    return max(rollout_peak_T(chunk, T0, cool_task))


# --------------------------------------------------------------------------
# 步骤分 (step credit)
# --------------------------------------------------------------------------
def step_credit(work_inc: float, action: Tuple[float, float],
                prev_action: Tuple[float, float], work_target: float) -> float:
    """稠密步骤分: 进度分 + 平滑分, 取值 [0,1]。"""
    p = min(work_inc / max(work_target, 1e-6), 1.0)
    d_tau = action[0] - prev_action[0]
    d_vel = action[1] - prev_action[1]
    delta = math.sqrt(d_tau * d_tau + d_vel * d_vel)
    smooth = math.exp(-(delta / 0.35) ** 2)
    return clip(0.80 * p + 0.20 * smooth, 0.0, 1.0)


def chunk_credit(chunk: Sequence[float], prev_action: Tuple[float, float],
                 work_target: float) -> float:
    """chunk 的解析步骤分代理 (无热降额), 用于引导梯度与候选排序。"""
    total = 0.0
    prev = prev_action
    for k in range(CHUNK):
        a = (chunk[2 * k], chunk[2 * k + 1])
        work = a[0] * a[1]
        total += step_credit(work, a, prev, work_target)
        prev = a
    return total / CHUNK


def credit_grad(chunk: Sequence[float], prev_action: Tuple[float, float],
                work_target: float, h: float = 0.03) -> List[float]:
    base = chunk_credit(chunk, prev_action, work_target)
    g: List[float] = []
    for d in range(D):
        xp = list(chunk)
        xp[d] += h
        g.append((chunk_credit(xp, prev_action, work_target) - base) / h)
    return g


def thermal_grad(chunk: Sequence[float], T0: Sequence[float],
                 cool_task: float, h: float = 0.03) -> List[float]:
    base = thermal_cost(chunk, T0, cool_task)
    g: List[float] = []
    for d in range(D):
        xp = list(chunk)
        xp[d] += h
        g.append((thermal_cost(xp, T0, cool_task) - base) / h)
    return g


def normalize(v: Sequence[float]) -> List[float]:
    n = math.sqrt(sum(x * x for x in v))
    if n < 1e-9:
        return [0.0] * len(v)
    return [x / n for x in v]


# --------------------------------------------------------------------------
# 小型 MLP (纯 Python, 手写反传)
# --------------------------------------------------------------------------
class MLP:
    def __init__(self, din: int, dh: int, dout: int, seed: int):
        rng = random.Random(seed)
        self.din, self.dh, self.dout = din, dh, dout
        s1 = math.sqrt(2.0 / din)
        s2 = math.sqrt(2.0 / dh)
        self.W1 = [[rng.gauss(0, s1) for _ in range(din)] for _ in range(dh)]
        self.b1 = [0.0] * dh
        self.W2 = [[rng.gauss(0, s2) for _ in range(dh)] for _ in range(dh)]
        self.b2 = [0.0] * dh
        self.W3 = [[rng.gauss(0, s2) for _ in range(dh)] for _ in range(dout)]
        self.b3 = [0.0] * dout
        self._init_adam()

    def _init_adam(self) -> None:
        self.params: List[Tuple[List[List[float]] or List[float], str]] = [
            (self.W1, "W1"), (self.b1, "b1"),
            (self.W2, "W2"), (self.b2, "b2"),
            (self.W3, "W3"), (self.b3, "b3"),
        ]
        self.m = self._zeros_like()
        self.v = self._zeros_like()
        self.t = 0

    def _zeros_like(self):
        return {
            "W1": [[0.0] * self.din for _ in range(self.dh)],
            "b1": [0.0] * self.dh,
            "W2": [[0.0] * self.dh for _ in range(self.dh)],
            "b2": [0.0] * self.dh,
            "W3": [[0.0] * self.dh for _ in range(self.dout)],
            "b3": [0.0] * self.dout,
        }

    def forward(self, x: Sequence[float], cache: bool = False):
        z1 = [sum(self.W1[i][j] * x[j] for j in range(self.din)) + self.b1[i]
              for i in range(self.dh)]
        a1 = [math.tanh(z) for z in z1]
        z2 = [sum(self.W2[i][j] * a1[j] for j in range(self.dh)) + self.b2[i]
              for i in range(self.dh)]
        a2 = [math.tanh(z) for z in z2]
        y = [sum(self.W3[k][i] * a2[i] for i in range(self.dh)) + self.b3[k]
             for k in range(self.dout)]
        if not cache:
            return y
        return y, (x, a1, a2)

    def grad_forward_backward(self, x, target, weight):
        """返回 (loss, grads) for weighted MSE."""
        y, (x, a1, a2) = self.forward(x, cache=True)
        diff = [y[k] - target[k] for k in range(self.dout)]
        loss = weight * sum(d * d for d in diff) / self.dout
        dy = [2.0 * weight * d / self.dout for d in diff]

        gW3 = [[dy[k] * a2[i] for i in range(self.dh)] for k in range(self.dout)]
        gb3 = list(dy)
        da2 = [sum(self.W3[k][i] * dy[k] for k in range(self.dout))
               for i in range(self.dh)]
        dz2 = [da2[i] * (1.0 - a2[i] * a2[i]) for i in range(self.dh)]

        gW2 = [[dz2[i] * a1[j] for j in range(self.dh)] for i in range(self.dh)]
        gb2 = list(dz2)
        da1 = [sum(self.W2[i][j] * dz2[i] for i in range(self.dh))
               for j in range(self.dh)]
        dz1 = [da1[j] * (1.0 - a1[j] * a1[j]) for j in range(self.dh)]

        gW1 = [[dz1[i] * x[j] for j in range(self.din)] for i in range(self.dh)]
        gb1 = list(dz1)
        grads = {"W1": gW1, "b1": gb1, "W2": gW2, "b2": gb2,
                 "W3": gW3, "b3": gb3}
        return loss, grads

    def adam_update(self, grads: Dict, lr: float = 3e-3,
                    beta1: float = 0.9, beta2: float = 0.999,
                    eps: float = 1e-8) -> None:
        self.t += 1
        bc1 = 1.0 - beta1 ** self.t
        bc2 = 1.0 - beta2 ** self.t
        for key in ("W1", "b1", "W2", "b2", "W3", "b3"):
            g = grads[key]
            param = getattr(self, key)
            if isinstance(param[0], list):
                for i in range(len(param)):
                    for j in range(len(param[i])):
                        gg = g[i][j]
                        self.m[key][i][j] = beta1 * self.m[key][i][j] + (1 - beta1) * gg
                        self.v[key][i][j] = beta2 * self.v[key][i][j] + (1 - beta2) * gg * gg
                        mhat = self.m[key][i][j] / bc1
                        vhat = self.v[key][i][j] / bc2
                        param[i][j] -= lr * mhat / (math.sqrt(vhat) + eps)
            else:
                for i in range(len(param)):
                    gg = g[i]
                    self.m[key][i] = beta1 * self.m[key][i] + (1 - beta1) * gg
                    self.v[key][i] = beta2 * self.v[key][i] + (1 - beta2) * gg * gg
                    mhat = self.m[key][i] / bc1
                    vhat = self.v[key][i] / bc2
                    param[i] -= lr * mhat / (math.sqrt(vhat) + eps)


# --------------------------------------------------------------------------
# 流匹配策略
# --------------------------------------------------------------------------
class FlowPolicy:
    def __init__(self, seed: int = 0):
        self.net = MLP(D + 1 + COND_DIM, 24, D, seed)

    def velocity(self, x: Sequence[float], t: float, cond: Sequence[float]):
        inp = list(x) + [t] + list(cond)
        return self.net.forward(inp)

    def sample(self, cond: Sequence[float], rng: random.Random,
               ode_steps: int = 8) -> List[float]:
        x = [rng.gauss(0.0, 1.0) for _ in range(D)]
        dt = 1.0 / ode_steps
        for i in range(ode_steps):
            t = i * dt
            v = self.velocity(x, t, cond)
            x = [x[d] + dt * v[d] for d in range(D)]
        return [clip(x[d], ACT_LOW, ACT_HIGH) for d in range(D)]


def demo_cond(T: Sequence[float], progress_frac: float, time_frac: float,
              c_req: float, cool: float) -> List[float]:
    mean_T = sum(T) / N_JOINTS
    headroom = clip((T_WARN - mean_T) / (T_WARN - T_AMB), -0.5, 1.0)
    rem_steps = max(1.0 - time_frac, 0.06)
    urgency = c_req * max(1.0 - progress_frac, 0.0) / rem_steps
    return [
        clip(c_req / 0.60, 0.0, 1.5),
        clip(progress_frac, 0.0, 1.0),
        clip(time_frac, 0.0, 1.0),
        headroom,
        clip(cool, 0.5, 1.5),
        clip(urgency / 0.60, 0.0, 2.5),
    ]


def mask_thermal_cond(cond: Sequence[float]) -> List[float]:
    c = list(cond)
    c[3] = 0.5
    c[4] = 1.0
    return c


# --------------------------------------------------------------------------
# 专家演示 + 步骤分回报权重
# --------------------------------------------------------------------------
def expert_chunk(T: List[float], prev: Tuple[float, float],
                 rem_work: float, rem_steps: int, c_req: float,
                 cool: float, rng: random.Random) -> List[float]:
    c_target = clip(rem_work / max(rem_steps, 1), 0.05, 0.72)
    base_tau = min(1.0, math.sqrt(0.7071 * c_target))
    base_vel = min(1.0, math.sqrt(1.4142 * c_target))
    chunk: List[float] = []
    Tp = list(T)
    prev_a = prev
    for k in range(CHUNK):
        near_deadline = rem_steps - k <= 6
        limit = (T_MAX - 3.0) if near_deadline else (T_WARN + 4.0)
        chosen_s = 0.30
        for s in (1.15, 1.05, 0.95, 0.85, 0.75, 0.65, 0.55, 0.45, 0.35, 0.30):
            tau = min(1.0, base_tau * s)
            vel = min(1.0, base_vel * s)
            Tn, _, _ = thermal_step(Tp, tau, vel, cool, derate=False)
            if max(Tn) <= limit:
                chosen_s = s
                break
        tau = clip(min(1.0, base_tau * chosen_s) + rng.gauss(0, 0.02),
                   ACT_LOW, ACT_HIGH)
        vel = clip(min(1.0, base_vel * chosen_s) + rng.gauss(0, 0.02),
                   ACT_LOW, ACT_HIGH)
        chunk += [tau, vel]
        Tp, _, _ = thermal_step(Tp, tau, vel, cool, derate=False)
        prev_a = (tau, vel)
    return chunk


def generate_demos(n_episodes: int = 180, seed: int = 7):
    rng = random.Random(seed)
    samples = []  # (chunk, cond, credit_score)
    expert_ok = 0
    for ep in range(n_episodes):
        task = random_task(ep, rng)
        T = [task.T_init] * N_JOINTS
        progress = 0.0
        steps = 0
        prev = (0.0, 0.0)
        ep_chunks = []
        ep_scores = []
        alive = True
        while steps < task.length and progress < task.work_req and alive:
            chunk = expert_chunk(T, prev, task.work_req - progress,
                                 task.length - steps, task.c_req, task.cool, rng)
            cond = demo_cond(T, progress / task.work_req,
                      steps / task.length, task.c_req, task.cool)
            ep_chunks.append((chunk, cond))
            # DART 式扰动：偶尔放慢执行，使演示覆盖“进度滞后、urgency 升高”的恢复态
            scale = 1.0 if rng.random() > 0.35 else rng.uniform(0.65, 1.05)
            for k in range(CHUNK):
                if steps >= task.length or progress >= task.work_req:
                    break
                a = (clip(chunk[2 * k] * scale, ACT_LOW, ACT_HIGH),
                     clip(chunk[2 * k + 1] * scale, ACT_LOW, ACT_HIGH))
                T, work, _ = thermal_step(T, a[0], a[1], task.cool, derate=False)
                progress += work
                s = step_credit(work, a, prev, task.c_req)
                ep_scores.append(s)
                prev = a
                steps += 1
                if max(T) > T_FAULT:
                    alive = False
                    break
        if progress >= task.work_req and max(T) <= T_MAX:
            expert_ok += 1
        # 计算每个 chunk 的折扣 return-to-credit 并归一化权重
        n = len(ep_chunks)
        if n == 0:
            continue
        returns = []
        for ci in range(n):
            lo = ci * CHUNK
            hi = min(len(ep_scores), lo + CHUNK)
            local = ep_scores[lo:hi]
            val = 0.0
            for idx, s in enumerate(local):
                val += (GAMMA_CREDIT ** idx) * s
            val /= max(len(local), 1)
            returns.append(val)
        mean_r = sum(returns) / len(returns)
        std_r = math.sqrt(sum((r - mean_r) ** 2 for r in returns) / len(returns)) + 1e-6
        for ci, (chunk, cond) in enumerate(ep_chunks):
            z = (returns[ci] - mean_r) / std_r
            w = clip(1.0 + 0.35 * z, 0.5, 2.0)
            samples.append((chunk, cond, w, returns[ci]))
    return samples, expert_ok / max(n_episodes, 1)


def random_task(idx: int, rng: random.Random) -> Task:
    length = rng.choice((26, 32, 38))
    c_req = rng.uniform(0.42, 0.62)
    cool = rng.uniform(0.68, 1.18)
    T_init = rng.uniform(28.0, 46.0)
    return Task(idx, length, c_req, cool, T_init, seed=rng.randint(0, 10 ** 6))


def train_flow(samples, use_credit_weight: bool, seed: int,
               iterations: int = 380, batch: int = 24,
               lr: float = 3e-3) -> FlowPolicy:
    policy = FlowPolicy(seed)
    rng = random.Random(seed + 99)
    mean_w = sum(s[2] for s in samples) / len(samples)
    for it in range(iterations):
        grads_acc = None
        loss_sum = 0.0
        for _ in range(batch):
            chunk, cond, w, ret = samples[rng.randrange(len(samples))]
            t = rng.random()
            x0 = [rng.gauss(0.0, 1.0) for _ in range(D)]
            xt = [(1 - t) * x0[d] + t * chunk[d] for d in range(D)]
            target = [chunk[d] - x0[d] for d in range(D)]
            inp = xt + [t] + list(cond)
            weight = (w / mean_w) if use_credit_weight else 1.0
            loss, g = policy.net.grad_forward_backward(inp, target, weight)
            loss_sum += loss
            if grads_acc is None:
                grads_acc = g
            else:
                for key in ("W1", "b1", "W2", "b2", "W3", "b3"):
                    if isinstance(g[key][0], list):
                        for i in range(len(g[key])):
                            for j in range(len(g[key][i])):
                                grads_acc[key][i][j] += g[key][i][j]
                    else:
                        for i in range(len(g[key])):
                            grads_acc[key][i] += g[key][i]
        for key in ("W1", "b1", "W2", "b2", "W3", "b3"):
            if isinstance(grads_acc[key][0], list):
                for i in range(len(grads_acc[key])):
                    for j in range(len(grads_acc[key][i])):
                        grads_acc[key][i][j] /= batch
            else:
                for i in range(len(grads_acc[key])):
                    grads_acc[key][i] /= batch
        policy.net.adam_update(grads_acc, lr=lr)
    return policy


# --------------------------------------------------------------------------
# 引导推理 + 控制器
# --------------------------------------------------------------------------
@dataclass
class Config:
    name: str
    thermal_guidance: bool
    derate: bool
    credit_guidance: bool
    credit_weight: bool
    trigger: bool
    dual: bool


CONFIGS = [
    Config("B1_DFV_R8", False, False, False, False, False, False),
    Config("B2_Thermal", True, True, False, False, False, True),
    Config("B3_StepCredit", False, False, True, True, True, False),
    Config("B4_TCF_Full", True, True, True, True, True, True),
    Config("B5_TCF_Unweighted", True, True, True, False, True, True),
]


def guided_sample(policy: FlowPolicy, cond: List[float], rng: random.Random,
                  cfg: Config, T: List[float], cool: float,
                  prev_action: Tuple[float, float], work_target: float,
                  lam_T: float, lam_S: float,
                  refine_iters: int = 2) -> Tuple[List[float], List[float], float]:
    """流采样 + 末端引导投影（为实时性只做有限步梯度投影）。"""
    x = policy.sample(cond, rng, ode_steps=8)
    for _ in range(refine_iters):
        if cfg.credit_guidance:
            gS = normalize(credit_grad(x, prev_action, work_target))
            step_s = 0.16 * lam_S
            x = [x[d] + step_s * gS[d] for d in range(D)]
        if cfg.thermal_guidance:
            gT = normalize(thermal_grad(x, T, cool))
            step_t = 0.10 * lam_T
            x = [x[d] - step_t * gT[d] for d in range(D)]
        x = [clip(v, ACT_LOW, ACT_HIGH) for v in x]
    return x, list(x), max(rollout_peak_T(x, T, cool))


def evaluate(cfg: Config, flow: FlowPolicy, seeds: int = 4, n_tasks: int = 30):
    m = Metrics()
    total_ep = seeds * n_tasks
    jerk_sum = 0.0
    steps_sum = 0.0
    comp_sum = 0.0
    score_sum = 0.0
    safe_score_sum = 0.0
    peak_sum = 0.0
    succ = 0
    viol = 0
    fault = 0
    trig_sum = 0
    hit_sum = 0
    guide_extra_evals = 0
    for seed in range(seeds):
        for ti in range(n_tasks):
            rng_task = random.Random(10000 + seed * 1000 + ti)
            task = random_task(ti, rng_task)
            rng = random.Random(seed * 777 + ti * 31 + 5)
            T = [task.T_init] * N_JOINTS
            progress = 0.0
            steps = 0
            prev = (0.0, 0.0)
            scores: List[float] = []
            jerk_sum_ep = 0.0
            lam_T = 0.0
            lam_S = 0.55
            ep_had_viol = False
            ep_fault = False
            ep_peak_T = max(T)
            rolling_scores: List[float] = []
            trig = 0
            hit = 0
            while steps < task.length and progress < task.work_req and not ep_fault:
                cond = demo_cond(T, progress / task.work_req,
                      steps / task.length, task.c_req, task.cool)
                if not (cfg.thermal_guidance or cfg.derate):
                    cond = mask_thermal_cond(cond)
                # 触发自适应：步骤分下滑 -> 提高步骤分引导强度并重采样
                deficit = False
                if cfg.trigger and len(rolling_scores) >= 2:
                    avg_recent = sum(rolling_scores[-2:]) / 2.0
                    if avg_recent < 0.72 and (task.length - steps) > CHUNK:
                        deficit = True
                lamS_eff = min(1.2, lam_S * (1.7 if deficit else 1.0))
                x, _, peak_pred = guided_sample(
                    flow, cond, rng, cfg, T, task.cool, prev, task.c_req,
                    lam_T, lamS_eff)
                guide_extra_evals += 2 * D if (cfg.thermal_guidance or cfg.credit_guidance) else 0
                if deficit:
                    trig += 1
                    best_x = x
                    best_util = chunk_credit(x, prev, task.c_req) - (
                        0.25 * thermal_cost(x, T, task.cool)
                        if cfg.thermal_guidance else 0.0)
                    for _ in range(2):
                        x2, _, peak2 = guided_sample(
                            flow, cond, rng, cfg, T, task.cool, prev,
                            task.c_req, lam_T, lamS_eff)
                        guide_extra_evals += 2 * D
                        util2 = chunk_credit(x2, prev, task.c_req) - (
                            0.25 * thermal_cost(x2, T, task.cool)
                            if cfg.thermal_guidance else 0.0)
                        if util2 > best_util:
                            best_util = util2
                            best_x = x2
                            peak_pred = peak2
                    if chunk_credit(best_x, prev, task.c_req) > chunk_credit(x, prev, task.c_req) + 0.02:
                        hit += 1
                    x = best_x
                # 对偶变量更新 (热预算)
                if cfg.dual:
                    err = max(0.0, peak_pred - T_WARN)
                    if err > 0.5:
                        lam_T = min(0.85, 0.83 * lam_T + 0.17 * (err / 9.0) + 0.035)
                    else:
                        lam_T = max(0.0, 0.83 * lam_T)
                # 执行 chunk
                for k in range(CHUNK):
                    if steps >= task.length or progress >= task.work_req:
                        break
                    a = (x[2 * k], x[2 * k + 1])
                    T, work, _ = thermal_step(T, a[0], a[1], task.cool,
                                              derate=cfg.derate)
                    progress += work
                    s = step_credit(work, a, prev, task.c_req)
                    scores.append(s)
                    rolling_scores.append(s)
                    d_tau = a[0] - prev[0]
                    d_vel = a[1] - prev[1]
                    jerk_sum_ep += d_tau * d_tau + d_vel * d_vel
                    prev = a
                    steps += 1
                    ep_peak_T = max(ep_peak_T, max(T))
                    if max(T) > T_MAX:
                        ep_had_viol = True
                    if max(T) > T_FAULT:
                        ep_fault = True
                        break
            comp = min(1.0, progress / task.work_req)
            comp_sum += comp
            ep_score = sum(scores) / max(len(scores), 1)
            score_sum += ep_score
            safe_score_sum += ep_score if (not ep_had_viol and not ep_fault) else 0.0
            steps_sum += steps
            peak_sum += ep_peak_T
            jerk_sum += jerk_sum_ep / max(steps, 1)
            trig_sum += trig
            hit_sum += hit
            ok = (progress >= task.work_req and not ep_had_viol and not ep_fault)
            succ += 1 if ok else 0
            viol += 1 if ep_had_viol else 0
            fault += 1 if ep_fault else 0
    m.success = succ / total_ep
    m.completion = comp_sum / total_ep
    m.step_score = score_sum / total_ep
    m.safe_score = safe_score_sum / total_ep
    m.violation = viol / total_ep
    m.fault = fault / total_ep
    m.peak_T = peak_sum / total_ep
    m.jerk = jerk_sum / total_ep
    m.triggers = trig_sum / total_ep
    m.hits = hit_sum / total_ep
    m.steps = steps_sum / total_ep
    return m, guide_extra_evals / total_ep


def main() -> None:
    t0 = time.time()
    print("=" * 78)
    print("Thermo-Credit Flow (TCF) 仿真: 热管理 + 步骤分")
    print("=" * 78)
    samples, expert_ok = generate_demos(n_episodes=180, seed=7)
    print(f"演示样本: {len(samples)} chunks | 专家热安全完成率: {expert_ok:.3f}")
    print("训练两个流匹配主干: uniform 加权 vs step-credit 加权 ...")
    flow_uniform = train_flow(samples, use_credit_weight=False, seed=11,
                              iterations=750)
    flow_credit = train_flow(samples, use_credit_weight=True, seed=11,
                             iterations=750)
    print(f"训练完成，用时 {time.time() - t0:.1f}s\n")

    print(f"{'config':<20}{'Succ':>7}{'Comp':>7}{'StepScr':>8}"
          f"{'SafeScr':>8}{'Viol':>7}{'Fault':>7}{'PeakT':>7}"
          f"{'Jerk':>7}{'Trig':>7}{'Hit':>6}{'Steps':>7}")
    results = {}
    for cfg in CONFIGS:
        flow = flow_credit if cfg.credit_weight else flow_uniform
        m, extra = evaluate(cfg, flow, seeds=6, n_tasks=30)
        results[cfg.name] = (m, extra)
        print(f"{cfg.name:<20}{m.success:>7.3f}{m.completion:>7.3f}"
              f"{m.step_score:>8.3f}{m.safe_score:>8.3f}{m.violation:>7.3f}"
              f"{m.fault:>7.3f}{m.peak_T:>7.1f}{m.jerk:>7.3f}"
              f"{m.triggers:>7.2f}{m.hits:>6.2f}{m.steps:>7.1f}")

    print("\n引导额外评估量 (per-episode token cost proxy):")
    for name, (m, extra) in results.items():
        print(f"  {name:<20} extra_evals={extra:.1f}  "
              f"success={m.success:.3f}  step_score={m.step_score:.3f}")
    print(f"\n总用时 {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
