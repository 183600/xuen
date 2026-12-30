#!/usr/bin/env python3
"""CURE-MW: Curriculum-REgulated intent MiddleWare (第 7 轮，承接 DIM-MW)

承接第 6 轮 DIM-MW（演示先验 + 意图中间件 + 在线贝叶斯意图推断），
引入本轮灵感词「论文创新点」「课程学习」，提出 CURE-MW：

N1 难度温度化演示先验 DTP (Difficulty-Tempered Prior)
   —— 用课程难度 d(φ) 将演示先验向均匀先验回火，难/稀有意图少信演示先验。
N2 能力门控鲁棒融合 CGF (Competence-Gated Fusion)
   —— 中间件载荷带能力 c_i/stage；融合强度 β(c) 先本地后协作，
      同伴权重按能力与 JS 一致性加权并截断，抵抗对抗/丢包。
N3 课程调度协同控制 CSC (Curriculum-Scheduled Control)
   —— 修正 R6 中 τ 与熵的符号不一致：不确定性高 → 风险阈值 τ 高；
      再用课程上限 τ_cap(stage) 防止“熵陷阱”使共享池永久过小。
N4 创新点阶梯消融 (Novelty Ladder)
   —— 每个创新点对应一个可证伪的消融对照 B0/B1/B2/B3。

零第三方依赖，运行 `python cure_mw_v7.py` 复现实验结论。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

K = 5
D = 2
N_AGENTS = 3
EPS = 1e-12

# 仿真真值（真实部署）与演示数据（存在 sim-to-real 偏移）
TRUE_MEANS = [[2.0, 0.0], [0.0, 2.0], [-2.0, 0.0], [-1.55, 0.85], [1.05, -1.65]]
DEMO_MEANS = [[2.0, 0.0], [0.0, 2.0], [-1.90, 0.10], [-1.35, 0.65], [1.35, -1.35]]
TRUE_PRIOR = [0.24, 0.20, 0.22, 0.18, 0.16]
DEMO_PRIOR = [0.45, 0.32, 0.12, 0.07, 0.04]
SIGMA = [0.35, 0.40, 0.55, 0.70, 0.80]
AGENT_QUALITY = [0.95, 0.85, 0.62]
BASE_COST = [1.00, 1.05, 0.82]  # 对抗/低质代理看起来更便宜


def normalize(v: List[float]) -> List[float]:
    s = sum(v)
    if s <= EPS:
        return [1.0 / len(v)] * len(v)
    return [x / s for x in v]


def entropy(b: List[float]) -> float:
    return -sum(p * math.log(p + EPS) for p in b if p > 0)


def entropy_norm(b: List[float]) -> float:
    return entropy(b) / math.log(len(b))


def kl(p: List[float], q: List[float]) -> float:
    return sum(a * math.log((a + EPS) / (b + EPS)) for a, b in zip(p, q) if a > 0)


def js_divergence(p: List[float], q: List[float]) -> float:
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (kl(p, m) + kl(q, m))


def one_hot(k: int, n: int = K) -> List[float]:
    v = [0.0] * n
    v[k] = 1.0
    return v


def loglinear_pool(beliefs: List[List[float]], weights: List[float]) -> List[float]:
    if not beliefs:
        return [1.0 / K] * K
    log_b = [0.0] * K
    for w, b in zip(weights, beliefs):
        for k in range(K):
            log_b[k] += w * math.log(b[k] + EPS)
    mx = max(log_b)
    return normalize([math.exp(x - mx) for x in log_b])


# ==================== 1. 难度与课程先验 DTP ====================

def compute_difficulty(means: List[List[float]], prior: List[float],
                       sigma: List[float]) -> List[float]:
    sep = [min(math.dist(means[k], means[j]) for j in range(K) if j != k)
           for k in range(K)]
    amb = [math.exp(-sep[k] / (2.0 * sigma[k] + EPS)) for k in range(K)]
    sn = [s / max(sigma) for s in sigma]
    rn = [1.0 - p / max(prior) for p in prior]
    am = [a / max(amb) for a in amb]
    raw = [0.40 * sn[k] + 0.30 * rn[k] + 0.30 * am[k] for k in range(K)]
    mn, mx = min(raw), max(raw)
    return [(x - mn) / (mx - mn + EPS) for x in raw]


DIFFICULTY = compute_difficulty(DEMO_MEANS, DEMO_PRIOR, SIGMA)


def effective_prior(use_demo: bool, eta: float) -> List[float]:
    """DTP: 对难意图把演示先验向均匀先验几何回火。

    即 log P_0(φ_k) = (1-η d_k) log P_demo(φ_k) + η d_k log(1/K)。
    """
    if not use_demo:
        return [1.0 / K] * K
    logp = [(1.0 - eta * DIFFICULTY[k]) * math.log(DEMO_PRIOR[k])
            + eta * DIFFICULTY[k] * math.log(1.0 / K) for k in range(K)]
    mx = max(logp)
    return normalize([math.exp(x - mx) for x in logp])


# ==================== 2. 中间件（丢包 + 对抗） ====================

class IntentBus:
    def __init__(self, loss: float = 0.15, ttl: int = 4,
                 adversarial: bool = True, adv_agent: int = 2,
                 rng: Optional[random.Random] = None):
        self.loss = loss
        self.ttl = ttl
        self.adversarial = adversarial
        self.adv_agent = adv_agent
        self.rng = rng or random.Random(0)
        self.cache: Dict[int, Tuple[List[float], float, int]] = {}
        self.messages = 0
        self.dropped = 0

    def publish(self, agent: int, belief: List[float], conf: float,
                step: int, deadband: float = 0.0,
                prev: Optional[List[float]] = None) -> None:
        if prev is not None and deadband > 0.0:
            if sum(abs(a - b) for a, b in zip(prev, belief)) < deadband:
                return
        self.messages += 1
        if self.rng.random() < self.loss:
            self.dropped += 1
            return
        sent = belief[:]
        if self.adversarial and agent == self.adv_agent:
            # 恶意同伴：以 0.55 概率发送反转信念并伪造高置信
            if self.rng.random() < 0.55:
                sent = normalize([max(0.0, 1.0 - x) for x in belief])
                conf = 0.98
        self.cache[agent] = (sent, conf, step)

    def subscribe(self, agent: int, step: int) -> Dict[int, Tuple[List[float], float]]:
        out: Dict[int, Tuple[List[float], float]] = {}
        for j, (b, conf, ts) in self.cache.items():
            if j == agent:
                continue
            if step - ts <= self.ttl:
                out[j] = (b, conf)
        return out


# ==================== 3. 智能体：局部更新 / 能力 / 融合 ====================

@dataclass
class Config:
    name: str
    use_demo: bool = True
    eta: float = 0.0              # DTP 难度回火强度
    robust_fusion: bool = False   # CGF 能力-一致性加权
    curriculum_gate: bool = False # 融合强度/τ 课程门控
    tau_anneal: bool = False      # 课程上限 τ_cap，防熵陷阱
    tau_fix_sign: bool = False    # 修正 τ 对熵的符号


class Agent:
    def __init__(self, idx: int):
        self.idx = idx
        self.belief = [1.0 / K] * K
        self.comp = 0.25
        self.lam = 0.0

    def reset(self, prior: List[float]) -> None:
        self.belief = prior[:]
        self.comp = 0.25

    def local_update(self, prior: List[float], obs: List[float]) -> List[float]:
        ll = []
        for k in range(K):
            d2 = sum((obs[d] - DEMO_MEANS[k][d]) ** 2 for d in range(D))
            ll.append(-0.5 * d2 / (SIGMA[k] ** 2 + EPS))
        mx = max(ll)
        b_loc = normalize([self.belief[k] * math.exp(ll[k] - mx) for k in range(K)])
        # 能力：后验预测拟合度（无需真标签），越接近校准噪声水平越高
        d2_exp = 0.0
        for k in range(K):
            d2k = sum((obs[d] - DEMO_MEANS[k][d]) ** 2 for d in range(D))
            d2_exp += b_loc[k] * d2k / (D * SIGMA[k] ** 2 + EPS)
        fit = math.exp(-0.5 * max(0.0, d2_exp - 1.0))
        self.comp = 0.85 * self.comp + 0.15 * fit
        self.belief = b_loc
        return b_loc


def fuse_agent(own: List[float], peers: Dict[int, Tuple[List[float], float]],
               config: Config, comps: Dict[int, float], own_comp: float,
               reps: Optional[Dict[int, float]] = None) -> List[float]:
    if not peers:
        return own[:]
    if not config.robust_fusion:
        # R6 DIM-MW：等权对数线性池（自身 + 全部同伴）
        beliefs = [own] + [b for b, _ in peers.values()]
        weights = [1.0 / len(beliefs)] * len(beliefs)
        return loglinear_pool(beliefs, weights)
    # CURE CGF：能力² × 信誉 × JS 一致性，截断单同伴最大影响
    weights = []
    beliefs = []
    for j, (b, published_conf) in peers.items():
        js = js_divergence(own, b)
        cj = comps.get(j, published_conf)
        rj = reps.get(j, 0.7) if reps is not None else 0.7
        eff_c = cj * (0.15 + 0.85 * rj)
        w = (max(eff_c, 0.05) ** 2) * math.exp(-4.0 * js)
        weights.append(w)
        beliefs.append(b)
    s = sum(weights)
    if s <= EPS:
        return own[:]
    weights = [w / s for w in weights]
    weights = [min(w, 0.45) for w in weights]
    weights = normalize(weights)
    peer_pool = loglinear_pool(beliefs, weights)
    if config.curriculum_gate:
        beta = 0.92 + 0.08 * max(0.0, min(1.0, own_comp))
    else:
        beta = 1.0
    log_b = [(1.0 - beta) * math.log(own[k] + EPS)
             + beta * math.log(peer_pool[k] + EPS) for k in range(K)]
    mx = max(log_b)
    return normalize([math.exp(x - mx) for x in log_b])


# ==================== 4. 课程调度协同（τ / 共享池 / CCG / GAM） ====================

def compute_tau(config: Config, h_norm: float, c_team: float,
                step: int, T: int) -> float:
    tau_base, gamma = 0.85, 0.35
    if config.tau_fix_sign:
        tau = tau_base * (1.0 + gamma * h_norm)
    else:
        tau = tau_base * (1.0 - gamma * h_norm)
    if config.curriculum_gate:
        delta = 0.25
        tau *= (1.0 + delta * (1.0 - c_team))
    if config.tau_anneal:
        stage = min(1.0, 0.5 * c_team + 0.5 * step / max(1, T - 1))
        tau_cap = 0.85 - 0.18 * stage
        tau = min(tau, tau_cap)
    return max(0.40, min(0.95, tau))


class MemoryBank:
    """意图条件姿态记忆：记忆带难度标签，课程阶段控制可用难度。"""

    def __init__(self, rng: random.Random, n_per_intent: int = 4):
        self.mems = []
        for k in range(K):
            for _ in range(n_per_intent):
                pose = [TRUE_MEANS[k][d] + rng.gauss(0.0, 0.30) for d in range(D)]
                self.mems.append((pose, k, DIFFICULTY[k]))

    def query(self, pose: List[float], belief: List[float],
              config: Config, stage: float) -> int:
        best, best_score = 0, -1e18
        for mem_pose, k, dmem in self.mems:
            dp = sum((pose[d] - mem_pose[d]) ** 2 for d in range(D))
            score = -0.5 * dp / 0.55 - kl(belief, one_hot(k))
            if config.curriculum_gate:
                score -= 1.5 * max(0.0, dmem - stage)
            if score > best_score:
                best_score, best = score, k
        return best


@dataclass
class Metric:
    acc: float = 0.0
    cold_acc: float = 0.0
    ent: float = 0.0
    tau: float = 0.0
    tau_early: float = 0.0
    pool: float = 0.0
    pool_early: float = 0.0
    unsafe: float = 0.0
    cost: float = 0.0
    success: float = 0.0
    gam: float = 0.0
    msgs: float = 0.0
    eps: float = 0.0


def run_config(config: Config, seeds: int = 12, episodes: int = 4,
               T: int = 40, noise_mult: float = 1.15,
               loss: float = 0.15, adversarial: bool = True) -> Metric:
    acc = cold_acc = ent = tau_s = tau_e = pool_s = pool_e = 0.0
    unsafe_s = cost_s = succ_s = gam_s = msg_s = 0.0
    n_steps = n_cold = 0
    n_eps = 0
    prior = effective_prior(config.use_demo, config.eta)

    for seed in range(seeds):
        rng = random.Random(2000 + seed)
        bus = IntentBus(loss=loss, adversarial=adversarial, rng=rng)
        agents = [Agent(i) for i in range(N_AGENTS)]
        bank = MemoryBank(random.Random(900 + seed))
        rep_score = {i: 0.0 for i in range(N_AGENTS)}
        reps = {i: 0.5 for i in range(N_AGENTS)}
        for ep in range(episodes):
            for ag in agents:
                ag.reset(prior)
            P = rng.choices(range(K), weights=TRUE_PRIOR, k=1)[0]
            prev_pub: List[Optional[List[float]]] = [None] * N_AGENTS
            for t in range(T):
                # 观测与局部更新
                locals_ = []
                for i, ag in enumerate(agents):
                    sig_true = SIGMA[P] * noise_mult
                    obs = [TRUE_MEANS[P][d] + rng.gauss(0.0, sig_true)
                           for d in range(D)]
                    locals_.append(ag.local_update(prior, obs))
                # 发布到中间件（CURE 带死区降低带宽）
                deadband = 0.01 if config.curriculum_gate else 0.0
                for i, ag in enumerate(agents):
                    bus.publish(i, ag.belief, ag.comp, t, deadband=deadband,
                                prev=prev_pub[i])
                    prev_pub[i] = ag.belief[:]
                # 订阅消息 + 信誉更新（CURE 的创新点 N2）
                comps = {i: agents[i].comp for i in range(N_AGENTS)}
                peer_msgs = {i: bus.subscribe(i, t) for i in range(N_AGENTS)}
                if config.robust_fusion:
                    agree_sum = {j: 0.0 for j in range(N_AGENTS)}
                    agree_n = {j: 0 for j in range(N_AGENTS)}
                    for i in range(N_AGENTS):
                        for j, (b_j, _) in peer_msgs[i].items():
                            agree_sum[j] += math.exp(
                                -3.0 * js_divergence(agents[i].belief, b_j))
                            agree_n[j] += 1
                    for j in range(N_AGENTS):
                        if agree_n[j] > 0:
                            a = agree_sum[j] / agree_n[j]
                            rep_score[j] = max(-3.0, min(3.0,
                                rep_score[j] + 0.25 * (a - 0.55)))
                    reps = {j: 1.0 / (1.0 + math.exp(-rep_score[j]))
                            for j in range(N_AGENTS)}
                # 融合
                for i, ag in enumerate(agents):
                    ag.belief = fuse_agent(ag.belief, peer_msgs[i], config,
                                           comps, ag.comp, reps)

                b_team = agents[0].belief
                correct = 1.0 if max(range(K), key=lambda k: b_team[k]) == P else 0.0
                h_norm = entropy_norm(b_team)
                c_team = sum(agents[i].comp * (0.5 + 0.5 * reps[i])
                             for i in range(N_AGENTS)) / N_AGENTS
                tau = compute_tau(config, h_norm, c_team, t, T)

                # 共享池与 CCG 分配
                if config.robust_fusion:
                    rels = [0.35 + 0.60 * (0.5 * comps[i] + 0.5 * reps[i])
                            for i in range(N_AGENTS)]
                else:
                    rels = [0.35 + 0.60 * comps[i] for i in range(N_AGENTS)]
                pool = [i for i in range(N_AGENTS) if rels[i] >= tau]
                if not pool:
                    pool = [max(range(N_AGENTS), key=lambda i: rels[i])]
                best_i, best_cost = pool[0], 1e18
                for i in pool:
                    js = js_divergence(b_team, agents[i].belief)
                    beta_c = 0.5 + (0.4 * c_team if config.curriculum_gate else 0.0)
                    rel_bonus = 0.4 * c_team if config.curriculum_gate else 0.0
                    rep_pen = 1.5 * (1.0 - reps[i]) if config.robust_fusion else 0.0
                    c = BASE_COST[i] * (1.0 + agents[i].lam + beta_c * js
                                        + rel_bonus * (1.0 - agents[i].comp)
                                        + rep_pen)
                    if c < best_cost:
                        best_i, best_cost = i, c
                    if i == best_i:
                        best_cost = c
                report_cost = (BASE_COST[best_i] * (1.0 + agents[best_i].lam
                                                    + 0.5 * js_divergence(b_team, agents[best_i].belief))
                               + 0.6 * (1.0 if AGENT_QUALITY[best_i] < 0.75 else 0.0))
                # 成功率：真质量 × 意图正确性 × 池容量因子
                pool_factor = 0.75 + 0.25 * len(pool) / N_AGENTS
                p_succ = AGENT_QUALITY[best_i] * (0.45 + 0.55 * correct) * pool_factor
                unsafe = 1.0 if AGENT_QUALITY[best_i] < 0.75 else 0.0

                # GAM 检索
                pose = [TRUE_MEANS[P][d] + rng.gauss(0.0, SIGMA[P] * 0.8)
                        for d in range(D)]
                stage = min(1.0, 0.5 * c_team + 0.5 * t / max(1, T - 1))
                hit = 1.0 if bank.query(pose, b_team, config, stage) == P else 0.0

                acc += correct
                ent += h_norm
                tau_s += tau
                pool_s += len(pool) / N_AGENTS
                unsafe_s += unsafe
                cost_s += report_cost
                succ_s += p_succ
                gam_s += hit
                msg_s += bus.messages
                bus.messages = 0
                n_steps += 1
                if t < 4:
                    cold_acc += correct
                    tau_e += tau
                    pool_e += len(pool) / N_AGENTS
                    n_cold += 1
                # 拉格朗日乘子更新
                for i in range(N_AGENTS):
                    agents[i].lam = max(0.0, min(2.0, agents[i].lam
                                             + 0.05 * (tau - rels[i])))
            n_eps += 1

    m = Metric()
    m.acc = acc / n_steps
    m.cold_acc = cold_acc / max(1, n_cold)
    m.ent = ent / n_steps
    m.tau = tau_s / n_steps
    m.tau_early = tau_e / max(1, n_cold)
    m.pool = pool_s / n_steps
    m.pool_early = pool_e / max(1, n_cold)
    m.unsafe = unsafe_s / n_steps
    m.cost = cost_s / n_steps
    m.success = succ_s / n_steps
    m.gam = gam_s / n_steps
    m.msgs = msg_s / n_steps
    m.eps = float(n_eps)
    return m


def entropy_trap_run(config: Config, seeds: int = 12, T: int = 60) -> Metric:
    """熵陷阱压力测试：中途 20 步高噪声使意图长期模糊。"""
    acc = ent = tau_s = pool_s = unsafe_s = cost_s = succ_s = 0.0
    n_steps = 0
    prior = effective_prior(config.use_demo, config.eta)
    for seed in range(seeds):
        rng = random.Random(5000 + seed)
        bus = IntentBus(loss=0.10, adversarial=False, rng=rng)
        agents = [Agent(i) for i in range(N_AGENTS)]
        for ag in agents:
            ag.reset(prior)
        P = rng.choices(range(K), weights=TRUE_PRIOR, k=1)[0]
        prev_pub: List[Optional[List[float]]] = [None] * N_AGENTS
        for t in range(T):
            sig_mult = 2.2 if 20 <= t < 40 else 1.15
            locals_ = []
            for i, ag in enumerate(agents):
                obs = [TRUE_MEANS[P][d] + rng.gauss(0.0, SIGMA[P] * sig_mult)
                       for d in range(D)]
                locals_.append(ag.local_update(prior, obs))
            for i, ag in enumerate(agents):
                bus.publish(i, ag.belief, ag.comp, t)
                prev_pub[i] = ag.belief[:]
            comps = {i: agents[i].comp for i in range(N_AGENTS)}
            peer_msgs = {i: bus.subscribe(i, t) for i in range(N_AGENTS)}
            reps = {i: 0.65 for i in range(N_AGENTS)}
            for i, ag in enumerate(agents):
                ag.belief = fuse_agent(ag.belief, peer_msgs[i], config, comps,
                                       ag.comp, reps)
            b_team = agents[0].belief
            correct = 1.0 if max(range(K), key=lambda k: b_team[k]) == P else 0.0
            h_norm = entropy_norm(b_team)
            c_team = sum(agents[i].comp for i in range(N_AGENTS)) / N_AGENTS
            tau = compute_tau(config, h_norm, c_team, t, T)
            rels = [0.35 + 0.60 * agents[i].comp for i in range(N_AGENTS)]
            pool = [i for i in range(N_AGENTS) if rels[i] >= tau]
            if not pool:
                pool = [max(range(N_AGENTS), key=lambda i: rels[i])]
            sel = min(pool, key=lambda i: BASE_COST[i] * (1.0 + 0.5 * js_divergence(b_team, agents[i].belief)))
            acc += correct
            ent += h_norm
            tau_s += tau
            pool_s += len(pool) / N_AGENTS
            qlist = [0.95, 0.85, 0.80]
            unsafe_s += 1.0 if qlist[sel] < 0.75 else 0.0
            cost_s += BASE_COST[sel] * (1.0 + 0.5 * js_divergence(b_team, agents[sel].belief))
            succ_s += qlist[sel] * (0.45 + 0.55 * correct) * (0.75 + 0.25 * len(pool) / N_AGENTS)
            n_steps += 1
    m = Metric()
    m.acc, m.ent = acc / n_steps, ent / n_steps
    m.tau, m.pool = tau_s / n_steps, pool_s / n_steps
    m.unsafe = unsafe_s / n_steps
    m.cost = cost_s / n_steps
    m.success = succ_s / n_steps
    return m


def make_configs() -> List[Config]:
    return [
        Config("B0 DIM-MW (R6, 原样)", use_demo=True, eta=0.0,
               robust_fusion=False, curriculum_gate=False,
               tau_anneal=False, tau_fix_sign=False),
        Config("B1 DIM-MW-no-demo", use_demo=False, eta=0.0,
               robust_fusion=False, curriculum_gate=False,
               tau_anneal=False, tau_fix_sign=False),
        Config("B2 CURE-robust (无课程门控)", use_demo=True, eta=0.65,
               robust_fusion=True, curriculum_gate=False,
               tau_anneal=False, tau_fix_sign=True),
        Config("B3 CURE-MW (full)", use_demo=True, eta=0.65,
               robust_fusion=True, curriculum_gate=True,
               tau_anneal=True, tau_fix_sign=True),
    ]


def main() -> None:
    print("CURE-MW: Curriculum-REgulated intent MiddleWare (v7)")
    print("难度 d(φ):", [round(x, 3) for x in DIFFICULTY])
    print("演示先验  :", [round(x, 3) for x in DEMO_PRIOR])
    print("DTP 先验  :", [round(x, 3) for x in effective_prior(True, 0.65)])
    print("真实先验  :", TRUE_PRIOR)

    results = {}
    print("\n=== 主实验：仿真到现实偏移 + 15%丢包 + 对抗队友 ===")
    print(f"{'方法':<26} {'Acc':>6} {'冷启动':>6} {'H_norm':>6} {'τ':>6} {'τ早':>6} "
          f"{'共享池':>6} {'错误协作':>7} {'代价J':>6} {'成功率':>6} {'GAM':>5} {'消息':>5}")
    for cfg in make_configs():
        m = run_config(cfg)
        results[cfg.name] = m
        print(f"{cfg.name:<26} {m.acc:>6.3f} {m.cold_acc:>6.3f} {m.ent:>6.3f} "
              f"{m.tau:>6.3f} {m.tau_early:>6.3f} {m.pool:>6.3f} {m.unsafe:>7.3f} "
              f"{m.cost:>6.3f} {m.success:>6.3f} {m.gam:>5.3f} {m.msgs:>5.2f}")

    print("\n=== 消融：去掉单个创新点（相对 B3 完整版） ===")
    ablations = [
        Config("A1 无 DTP (η=0)", use_demo=True, eta=0.0,
               robust_fusion=True, curriculum_gate=True,
               tau_anneal=True, tau_fix_sign=True),
        Config("A2 无鲁棒融合", use_demo=True, eta=0.65,
               robust_fusion=False, curriculum_gate=True,
               tau_anneal=True, tau_fix_sign=True),
        Config("A3 无 τ 退火", use_demo=True, eta=0.65,
               robust_fusion=True, curriculum_gate=True,
               tau_anneal=False, tau_fix_sign=True),
        Config("A4 无课程门控", use_demo=True, eta=0.65,
               robust_fusion=True, curriculum_gate=False,
               tau_anneal=False, tau_fix_sign=True),
    ]
    for cfg in ablations:
        m = run_config(cfg)
        print(f"{cfg.name:<26} {m.acc:>6.3f} {m.cold_acc:>6.3f} {m.ent:>6.3f} "
              f"{m.tau:>6.3f} {m.tau_early:>6.3f} {m.pool:>6.3f} {m.unsafe:>7.3f} "
              f"{m.cost:>6.3f} {m.success:>6.3f} {m.gam:>5.3f}")

    print("\n=== 熵陷阱压力测试（t=20..39 高噪声，无对抗） ===")
    print(f"{'方法':<26} {'Acc':>6} {'H_norm':>6} {'τ':>6} {'共享池':>6} "
          f"{'错误协作':>7} {'成功率':>6}")
    for cfg in make_configs():
        m = entropy_trap_run(cfg)
        print(f"{cfg.name:<26} {m.acc:>6.3f} {m.ent:>6.3f} {m.tau:>6.3f} "
              f"{m.pool:>6.3f} {m.unsafe:>7.3f} {m.success:>6.3f}")

    b0, b3 = results["B0 DIM-MW (R6, 原样)"], results["B3 CURE-MW (full)"]
    print("\n=== 一句话结论 ===")
    print(f"CURE-MW 相比 DIM-MW：Acc {b0.acc:.3f}→{b3.acc:.3f}，"
          f"错误协作 {b0.unsafe:.3f}→{b3.unsafe:.3f}，"
          f"成功率 {b0.success:.3f}→{b3.success:.3f}，"
          f"消息/步 {b0.msgs:.2f}→{b3.msgs:.2f}。")


if __name__ == "__main__":
    main()
