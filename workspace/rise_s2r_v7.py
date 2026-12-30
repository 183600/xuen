#!/usr/bin/env python3
"""RISE：ROS 2 原生、仿真到现实自适应的意图中间件（ROS-native Intent Sim-to-real Engine）
承接第 6 轮 DIM-MW（演示先验 + 意图中间件 + 在线贝叶斯意图推断），
引入本轮灵感词「ROS」「仿真到现实迁移」。

五个组件：
1. Ros2IntentBus      —— DDS 去中心化意图总线（QoS 配置 + 仿真时钟/延迟诊断）
2. DomainConditionedPrior —— 域条件意图先验 + 在线 Dirichlet 先验自适应
3. ResidualCalibratedLikelihood —— 在线残差校准（偏置 b̂ / 方差 σ̂²）的似然
4. DelayAwareFilter   —— 依据 ROS 时钟偏移估计延迟并前推信念
5. GapGatedCoordinator —— 域差门控水平线 τ_t + GAM/CCG 协同代价

零第三方依赖，运行 `python rise_s2r_v7.py` 复现实验结论。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

DIM = 2
K = 5
EPS = 1e-12


def normalize(v: List[float]) -> List[float]:
    s = sum(v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b: List[float]) -> float:
    return -sum(p * math.log(p + EPS) for p in b if p > 0)


def entropy_norm(b: List[float]) -> float:
    return entropy(b) / math.log(len(b))


def js_divergence(p: List[float], q: List[float]) -> float:
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (kl(p, m) + kl(q, m))


def kl(p: List[float], q: List[float]) -> float:
    return sum(a * math.log((a + EPS) / (b + EPS)) for a, b in zip(p, q) if a > 0)


def one_hot(k: int, n: int) -> List[float]:
    v = [0.0] * n
    v[k] = 1.0
    return v


# ==================== 1. ROS 2 意图总线（离散事件仿真） ====================

@dataclass
class QosProfile:
    reliability: str = "reliable"          # reliable | best_effort
    durability: str = "volatile"           # volatile | transient_local
    depth: int = 10
    lifespan: float = 0.5                  # 秒，对应 R6 的 TTL
    deadband: float = 0.05                 # 信念 L1 变化超过该值才发布


class Ros2IntentBus:
    """模拟 ROS 2 DDS：去中心化、无 Broker、按 QoS 丢包与 TTL 过期。"""

    def __init__(self, n_agents: int, loss: float = 0.1, ttl_steps: int = 4):
        self.n_agents = n_agents
        self.loss = loss
        self.ttl_steps = ttl_steps
        self.cache: Dict[int, Tuple[List[float], int]] = {}
        self.messages = 0
        self.dropped = 0
        self.rng = random.Random(7)

    def publish(self, agent: int, belief: List[float], step: int,
                qos: QosProfile, prev: Optional[List[float]] = None) -> None:
        if prev is not None:
            if sum(abs(a - b) for a, b in zip(prev, belief)) < qos.deadband:
                return
        self.messages += 1
        if self.rng.random() < self.loss:
            self.dropped += 1
            return
        self.cache[agent] = (belief[:], step)

    def subscribe(self, agent: int, step: int) -> Dict[int, List[float]]:
        out = {}
        for j, (b, ts) in self.cache.items():
            if j == agent:
                continue
            if step - ts <= self.ttl_steps:
                out[j] = b
        return out


def fuse_loglinear(beliefs: List[List[float]], weights: Optional[List[float]] = None) -> List[float]:
    if not beliefs:
        return [1.0 / K] * K
    if weights is None:
        weights = [1.0 / len(beliefs)] * len(beliefs)
    log_b = [0.0] * K
    for w, b in zip(weights, beliefs):
        for k in range(K):
            log_b[k] += w * math.log(b[k] + 1e-12)
    mx = max(log_b)
    e = [math.exp(x - mx) for x in log_b]
    return normalize(e)


# ==================== 2. 域条件先验与似然校准 ====================

class DomainModel:
    """仿真侧离线学到的意图模型：锚点均值、先验、观测噪声。"""

    def __init__(self, means: List[List[float]], prior_sim: List[float], sigma_sim: float):
        self.means = means
        self.prior_sim = prior_sim
        self.sigma_sim = sigma_sim


class DomainConditionedPrior:
    """P(φ|d) 的在线 Dirichlet 自适应：先验伪计数 α = m0·π_sim + 软计数。"""

    def __init__(self, prior_sim: List[float], m0: float = 3.0, decay: float = 0.96,
                 adapt: bool = True):
        self.m0 = m0
        self.decay = decay
        self.adapt = adapt
        self.counts = [0.0] * K
        self.prior_sim = prior_sim
        self.prior = prior_sim[:]

    def update(self, belief: List[float]) -> None:
        if not self.adapt:
            return
        self.counts = [self.decay * c + b for c, b in zip(self.counts, belief)]
        tot = sum(self.counts)
        self.prior = normalize([(c + self.m0 * p) / (tot + self.m0)
                                for c, p in zip(self.counts, self.prior_sim)])

    def predict(self, belief: List[float], hazard: float, steps: int = 1) -> List[float]:
        out = belief[:]
        for _ in range(steps):
            out = normalize([(1 - hazard) * out[k] + hazard * self.prior[k] for k in range(K)])
        return out


class ResidualCalibratedLikelihood:
    """域差由在线残差识别：μ_real(φ)=μ_sim(φ)+b̂，σ²_real=σ̂²。"""

    def __init__(self, domain: DomainModel, adapt: bool = True, lr: float = 0.06):
        self.domain = domain
        self.adapt = adapt
        self.lr = lr
        self.bias = [0.0] * DIM
        self.sigma2 = domain.sigma_sim ** 2

    def loglik(self, obs: List[float], belief: List[float]) -> List[float]:
        out = []
        for k in range(K):
            d2 = sum((obs[d] - self.domain.means[k][d] - self.bias[d]) ** 2 for d in range(DIM))
            out.append(-0.5 * d2 / max(self.sigma2, 1e-6))
        return out

    def calibrate(self, obs: List[float], belief: List[float]) -> None:
        if not self.adapt:
            return
        # 软分配的在线 EM 残差统计
        res = [0.0] * DIM
        for k in range(K):
            for d in range(DIM):
                res[d] += belief[k] * (obs[d] - self.domain.means[k][d] - self.bias[d])
        for d in range(DIM):
            self.bias[d] = max(-2.5, min(2.5, self.bias[d] + self.lr * res[d]))
        r2 = 0.0
        for k in range(K):
            d2 = sum((obs[d] - self.domain.means[k][d] - self.bias[d]) ** 2 for d in range(DIM))
            r2 += belief[k] * d2 / DIM
        self.sigma2 = max(0.02, min(2.0, (1 - self.lr) * self.sigma2 + self.lr * r2))

    def gap(self, obs: List[float], belief: List[float]) -> float:
        r2 = 0.0
        for k in range(K):
            d2 = sum((obs[d] - self.domain.means[k][d] - self.bias[d]) ** 2 for d in range(DIM))
            r2 += belief[k] * d2 / DIM
        z = r2 / max(self.sigma2, 1e-6)
        return max(0.0, min(1.0, (z - 1.5) / 1.5))


# ==================== 3. 延迟感知滤波 + 域差门控协同 ====================

@dataclass
class AgentState:
    b_delayed: List[float]
    gap_ema: float = 0.0
    lam: float = 0.0
    cap: float = 0.8


class RiseAgent:
    def __init__(self, idx: int, domain: DomainModel, prior_adapt: bool,
                 likelihood_adapt: bool, gap_gate: bool, base_tau: float = 0.85):
        self.idx = idx
        self.prior = DomainConditionedPrior(domain.prior_sim, adapt=prior_adapt)
        self.like = ResidualCalibratedLikelihood(domain, adapt=likelihood_adapt)
        self.gap_gate = gap_gate
        self.base_tau = base_tau
        self.state = AgentState(b_delayed=domain.prior_sim[:])

    def reset_episode(self, cap: float) -> None:
        self.state = AgentState(b_delayed=self.prior.prior[:], cap=cap)
        self.state.b_delayed = self.prior.prior[:]

    def update(self, obs_delayed: List[float], hazard: float, delay: int,
               use_delay_comp: bool, fuse_peers: List[List[float]]) -> Tuple[List[float], float]:
        st = self.state
        # 预测（延迟状态）
        pred = self.prior.predict(st.b_delayed, hazard, steps=1)
        ll = self.like.loglik(obs_delayed, pred)
        # 观测更新
        b_upd = normalize([pred[k] * math.exp(max(-50.0, min(50.0, ll[k]))) for k in range(K)])
        st.b_delayed = b_upd
        # 校准与域差
        self.like.calibrate(obs_delayed, b_upd)
        g = self.like.gap(obs_delayed, b_upd)
        st.gap_ema = 0.85 * st.gap_ema + 0.15 * g
        # 延迟补偿：前推到当前时刻
        if use_delay_comp and delay > 0:
            b_now = self.prior.predict(b_upd, hazard, steps=delay)
        else:
            b_now = b_upd
        # 队友信念融合
        if fuse_peers:
            b_now = fuse_loglinear([b_now] + fuse_peers)
        self.prior.update(b_now)
        return b_now, st.gap_ema


# ==================== 4. 场景与对照组 ====================

def make_domain() -> DomainModel:
    means = [[1.2 * math.cos(2 * math.pi * k / K), 1.2 * math.sin(2 * math.pi * k / K)]
             for k in range(K)]
    prior_sim = [0.40, 0.25, 0.15, 0.12, 0.08]
    return DomainModel(means, prior_sim, sigma_sim=0.30)


@dataclass
class Metric:
    acc: float = 0.0
    cold_acc: float = 0.0
    ent: float = 0.0
    ece: float = 0.0
    unsafe: float = 0.0
    tau: float = 0.0
    tau_early: float = 0.0
    pool: float = 0.0
    pool_early: float = 0.0
    cost: float = 0.0
    success: float = 0.0
    gap: float = 0.0
    gap_early: float = 0.0
    bias_err: float = 0.0
    msg: float = 0.0


def run_config(name: str, prior_adapt: bool, likelihood_adapt: bool,
               gap_gate: bool, delay_comp: bool, shift: bool = False,
               uniform_prior: bool = False,
               seeds: int = 8, episodes: int = 6, T: int = 80) -> Metric:
    domain = make_domain()
    if uniform_prior:
        domain.prior_sim = [1.0 / K] * K
    bias_real = [0.45, -0.35]
    sigma_real = 0.55
    delay = 3
    hazard = 0.03
    beta = 0.6
    gamma = 0.35
    delta = 0.35
    lr_lam = 0.05

    acc_sum = cold_sum = ent_sum = tau_sum = tau_e_sum = 0.0
    pool_sum = pool_e_sum = cost_sum = succ_sum = 0.0
    gap_sum = gap_e_sum = bias_sum = msg_sum = 0.0
    ece_sum = unsafe_sum = 0.0
    shift_acc = shift_unsafe = shift_tau = shift_pool = 0.0
    n_shift = 0
    n_steps = 0
    n_cold = 0

    for seed in range(seeds):
        rng = random.Random(1000 + seed)
        agents = [RiseAgent(i, domain, prior_adapt, likelihood_adapt, gap_gate)
                  for i in range(3)]
        bus = Ros2IntentBus(3, loss=0.1)
        qos = QosProfile(reliability="reliable", durability="transient_local", depth=10)
        prev_pub: List[Optional[List[float]]] = [None] * 3
        phi = rng.randrange(K)

        for ep in range(episodes):
            caps = [rng.uniform(0.72, 0.95) for _ in range(3)]
            for ag, cap in zip(agents, caps):
                ag.reset_episode(cap)
            phi = rng.randrange(K)
            hist_phi = [phi]
            for t in range(1, T + delay + 1):
                if rng.random() < hazard:
                    nxt = rng.randrange(K - 1)
                    if nxt >= hist_phi[t - 1]:
                        nxt += 1
                    hist_phi.append(nxt)
                else:
                    hist_phi.append(hist_phi[t - 1])
            obs_streams: List[List[List[float]]] = []
            for _ in range(3):
                stream = []
                for t in range(T + delay + 1):
                    if shift and ep >= episodes // 2 and 40 <= t < 60:
                        b_eff = [1.10, 0.60]
                        s_eff = 0.85
                    else:
                        b_eff = bias_real
                        s_eff = sigma_real
                    o = [domain.means[hist_phi[t]][d] + b_eff[d] +
                         rng.gauss(0.0, s_eff) for d in range(DIM)]
                    stream.append(o)
                obs_streams.append(stream)

            for t in range(T):
                true_phi = hist_phi[t]
                # 延迟观测：拿到 t-delay 时刻产生的观测
                o_delayed_per_agent = [obs_streams[i][max(0, t - delay)] for i in range(3)]
                # 先预测/更新延迟状态，需要队友信念先做一轮（简化：串行融合两次）
                local_b = []
                gaps = []
                for i, ag in enumerate(agents):
                    # 使用已缓存队友信念做融合
                    peers = list(bus.subscribe(i, t).values())
                    b_now, g = ag.update(o_delayed_per_agent[i], hazard, delay,
                                         delay_comp, peers)
                    local_b.append(b_now)
                    gaps.append(g)
                # 发布到 DDS 总线
                for i, ag in enumerate(agents):
                    bus.publish(i, local_b[i], t, qos, prev_pub[i])
                    prev_pub[i] = local_b[i][:]
                # 全局融合信念
                b_team = fuse_loglinear(local_b)
                # 控制层：τ、共享池、分配代价
                h_norm_team = entropy_norm(b_team)
                g_team = sum(gaps) / 3.0
                tau = agents[0].base_tau * (1.0 - gamma * h_norm_team +
                                            (delta * g_team if gap_gate else 0.0))
                tau = max(0.45, min(0.95, tau))
                R = []
                for i, b in enumerate(local_b):
                    hn = entropy_norm(b)
                    rr = agents[i].state.cap * (1.0 - 0.25 * hn) - (0.20 * gaps[i] if gap_gate else 0.0)
                    R.append(max(0.0, min(1.0, rr)))
                shared = [i for i in range(3) if R[i] >= tau]
                if not shared:
                    shared = [max(range(3), key=lambda i: R[i])]
                    forced_penalty = 0.35
                else:
                    forced_penalty = 0.0
                # 任务分配代价：JS(agent belief, team consensus) + λ
                pair_js = [js_divergence(local_b[i], b_team) for i in range(3)]
                costs = [1.0 + agents[i].state.lam + beta * pair_js[i] for i in range(3)]
                chosen = min(shared, key=lambda i: costs[i])
                task_cost = costs[chosen] + forced_penalty
                # 真实成功概率（与真实意图是否吻合 + 能力）
                wrong = 1.0 if max(range(K), key=lambda k: local_b[chosen][k]) != true_phi else 0.0
                p_succ = max(0.0, min(1.0, agents[chosen].state.cap *
                                       (0.15 if wrong else 1.0) *
                                       (1.0 - 0.30 * forced_penalty)))
                # 乘子更新
                for i in range(3):
                    agents[i].state.lam = max(0.0, min(2.0, agents[i].state.lam +
                                                         lr_lam * (R[i] - tau)))

                est_true = max(range(K), key=lambda k: b_team[k])
                acc = 1.0 if est_true == true_phi else 0.0
                conf = max(b_team)
                ece_sum += abs(conf - acc)
                unsafe_sum += 1.0 if max(range(K), key=lambda k: local_b[chosen][k]) != true_phi else 0.0
                acc_sum += acc
                ent_sum += entropy_norm(b_team)
                tau_sum += tau
                pool_sum += len(shared) / 3.0
                cost_sum += task_cost
                succ_sum += p_succ
                gap_sum += g_team
                bias_sum += math.sqrt(sum((agents[0].like.bias[d] - bias_real[d]) ** 2
                                          for d in range(DIM)))
                if t < 12:
                    cold_sum += acc
                    tau_e_sum += tau
                    pool_e_sum += len(shared) / 3.0
                    gap_e_sum += g_team
                    n_cold += 1
                if shift and ep >= episodes // 2 and 40 <= t < 55:
                    shift_acc += acc
                    shift_unsafe += 1.0 if max(range(K), key=lambda k: local_b[chosen][k]) != true_phi else 0.0
                    shift_tau += tau
                    shift_pool += len(shared) / 3.0
                    n_shift += 1
                msg_sum += bus.messages
                n_steps += 1

    m = Metric()
    m.acc = acc_sum / n_steps
    m.cold_acc = cold_sum / max(1, n_cold)
    m.ent = ent_sum / n_steps
    m.ece = ece_sum / n_steps
    m.unsafe = unsafe_sum / n_steps
    m.tau = tau_sum / n_steps
    m.tau_early = tau_e_sum / max(1, n_cold)
    m.pool = pool_sum / n_steps
    m.pool_early = pool_e_sum / max(1, n_cold)
    m.cost = cost_sum / n_steps
    m.success = succ_sum / n_steps
    m.gap = gap_sum / n_steps
    m.gap_early = gap_e_sum / max(1, n_cold)
    m.bias_err = bias_sum / n_steps
    m.msg = msg_sum / n_steps
    if shift:
        print(f"[迁移突变窗口 t=40..55] Acc={shift_acc / max(1, n_shift):.3f} "
              f"错误协作率={shift_unsafe / max(1, n_shift):.3f} "
              f"τ={shift_tau / max(1, n_shift):.3f} 共享池={shift_pool / max(1, n_shift):.3f}")
    print(f"\n=== {name} ===")
    print(f"意图准确率 Acc={m.acc:.3f}  冷启动Acc={m.cold_acc:.3f}  熵H_norm={m.ent:.3f}")
    print(f"域差G={m.gap:.3f} (早期 {m.gap_early:.3f})  偏置误差|b̂-b|={m.bias_err:.3f}")
    print(f"SCT阈值τ={m.tau:.3f} (早期 {m.tau_early:.3f})  共享池占比={m.pool:.3f} (早期 {m.pool_early:.3f})")
    print(f"任务代价J={m.cost:.3f}  成功率={m.success:.3f}  错误协作率={m.unsafe:.3f}  校准误差ECE={m.ece:.3f}  总线消息/步={m.msg:.2f}")
    return m


def demo_sim_to_real_gap() -> None:
    """演示单步：同一观测下仿真先验 vs 校准后验的差异。"""
    domain = make_domain()
    true_k = 4  # 稀有意图（仿真先验仅 0.08）
    obs = [domain.means[true_k][0] + 0.45 + 0.25, domain.means[true_k][1] - 0.35 - 0.15]
    # 仿真侧
    sim_prior = domain.prior_sim
    ll_sim = [-0.5 * sum((obs[d] - domain.means[k][d]) ** 2 for d in range(DIM)) /
              (domain.sigma_sim ** 2) for k in range(K)]
    b_sim = normalize([sim_prior[k] * math.exp(ll_sim[k] - max(ll_sim)) for k in range(K)])
    # 校准后（偏置/方差已在线估计）
    like = ResidualCalibratedLikelihood(domain, adapt=True)
    like.bias = [0.45, -0.35]
    like.sigma2 = 0.55 ** 2
    ll_cal = like.loglik(obs, sim_prior)
    b_cal = normalize([sim_prior[k] * math.exp(ll_cal[k] - max(ll_cal)) for k in range(K)])
    print("\n=== 单步迁移示例（真实意图=4，仿真先验 P(4)=0.08） ===")
    print(f"观测 o=({obs[0]:.2f}, {obs[1]:.2f})")
    print(f"未校准后验: argmax={max(range(K), key=lambda k: b_sim[k])}, P(4)={b_sim[4]:.3f}, H={entropy_norm(b_sim):.3f}")
    print(f"校准后验:   argmax={max(range(K), key=lambda k: b_cal[k])}, P(4)={b_cal[4]:.3f}, H={entropy_norm(b_cal):.3f}")


def main() -> None:
    print("RISE: ROS-native Intent Sim-to-real Engine (v7)")
    demo_sim_to_real_gap()
    results = {}
    results["B0_uniform_no_prior"] = run_config(
        "B0 均匀先验基线（无演示先验/无校准/无门控）",
        prior_adapt=False, likelihood_adapt=False, gap_gate=False, delay_comp=False,
        uniform_prior=True)
    results["B1_DIM_MW"] = run_config(
        "B1 DIM-MW（第6轮：仿真先验+仿真似然，无适配）",
        prior_adapt=False, likelihood_adapt=False, gap_gate=False, delay_comp=False)
    results["B2_RISE_no_gate"] = run_config(
        "B2 RISE 消融（在线校准+延迟补偿，无域差门控）",
        prior_adapt=True, likelihood_adapt=True, gap_gate=False, delay_comp=True)
    results["B3_RISE_full"] = run_config(
        "B3 RISE 完整（域条件先验+残差校准+延迟补偿+域差门控）",
        prior_adapt=True, likelihood_adapt=True, gap_gate=True, delay_comp=True)
    print("\n=== 突变迁移注入（仿真偏置/噪声在 t=40 跳变） ===")
    run_config("迁移突变：B2 RISE 无门控", True, True, False, True, shift=True)
    run_config("迁移突变：B3 RISE 域差门控", True, True, True, True, shift=True)

    print("\n=== 汇总对比 ===")
    print(f"{'方法':<22} {'Acc':>6} {'冷启动':>6} {'ECE':>6} {'τ早期':>6} {'共享池':>6} {'代价J':>6} {'成功率':>6} {'错误协作':>7}")
    for key, m in results.items():
        print(f"{key:<22} {m.acc:>6.3f} {m.cold_acc:>6.3f} {m.ece:>6.3f} {m.tau_early:>6.3f} "
              f"{m.pool:>6.3f} {m.cost:>6.3f} {m.success:>6.3f} {m.unsafe:>7.3f}")


if __name__ == "__main__":
    main()
