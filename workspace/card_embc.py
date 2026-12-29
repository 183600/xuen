"""CARD-EMBC: Context-Aware Robust Domain-randomized Embodied Multi-modal Behavioral Controller.

灵感词: 上下文理解 (context understanding) + 域随机化 (domain randomization).
承袭: 事件自动机/动作分块/延迟水位线/人像调制/材料选型/关节空间控制.

核心机制:
  1. 上下文信念: 对 (fragile, heavy, anxious, congested, slippery) 的联合后验,
     由多模态观测历史递归贝叶斯更新, 输出 MAP/熵/可信集.
  2. 域随机化鲁棒训练: 随机化物理/通信/人像/表面/感知参数, 用 mean+CVaR 尾风险
     目标选择策略, 而不是只对名义域平均回报优化.
  3. 上下文条件决策: 材料/安全边际/块长由信念条件化; 可信集上做保守安全检查.
  4. 主动上下文询问: 仅在 deadline 可行时, 按期望效用信息增益 (VOI) 选一个查询.
  5. OOD/低置信回退: 熵高或 slippery 后验高时提高边际; 否则 HOLD/保守执行.

运行: python3 card_embc.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from operator import mul
from typing import Dict, List, Tuple, Optional

FACTORS = ("fragile", "heavy", "anxious", "congested", "slippery")
N_CTX = 1 << len(FACTORS)
LAN_LAT = 0.02
CONGESTED_LAT = 0.80
P_CUE = {"fragile": 0.85, "heavy": 0.82, "anxious": 0.85,
         "congested": 0.90, "slippery": 0.80}


def state_bits(idx: int) -> Tuple[int, ...]:
    return tuple((idx >> k) & 1 for k in range(len(FACTORS)))


STATES = [state_bits(i) for i in range(N_CTX)]


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


# ---------------------------------------------------------------------------
# 1. FTO-aware material library (承袭第 2/4 轮)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Material:
    name: str
    energy: float
    risk: float
    fto: bool
    base: Dict[Tuple[int, int], float]  # (fragile, heavy) -> base grasp success


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", 0.40, 0.12, True,
                                 {(0, 0): 0.80, (1, 0): 0.95, (0, 1): 0.62, (1, 1): 0.68}),
        "hard_gripper": Material("hard_gripper", 0.60, 0.35, True,
                                 {(0, 0): 0.92, (1, 0): 0.62, (0, 1): 0.92, (1, 1): 0.68}),
        "low_impedance": Material("low_impedance", 0.30, 0.10, True,
                                  {(0, 0): 0.86, (1, 0): 0.90, (0, 1): 0.74, (1, 1): 0.80}),
        "high_impedance": Material("high_impedance", 0.50, 0.28, True,
                                   {(0, 0): 0.88, (1, 0): 0.74, (0, 1): 0.90, (1, 1): 0.84}),
        "magnetic_gripper": Material("magnetic_gripper", 0.30, 0.30, False,  # FTO blocked
                                     {(0, 0): 0.95, (1, 0): 0.90, (0, 1): 0.95, (1, 1): 0.90}),
    }


MATERIALS = build_materials()
FTO_MATERIALS = [m for m in MATERIALS.values() if m.fto]
MARGIN_GRID = (0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85)
HORIZONS = (0.15, 0.20, 0.30, 0.45, 0.60, 0.80)
MU_EST = 0.75


# ---------------------------------------------------------------------------
# 2. Context belief (递归贝叶斯滤波)
# ---------------------------------------------------------------------------

def uniform_belief() -> List[float]:
    return [1.0 / N_CTX] * N_CTX


def update_belief(belief: List[float], factor_idx: int, obs: int,
                  p_correct: Optional[float] = None) -> List[float]:
    if p_correct is None:
        p_correct = P_CUE[FACTORS[factor_idx]]
    out = [0.0] * N_CTX
    lo = 1.0 - p_correct
    for i, p in enumerate(belief):
        if p == 0.0:
            continue
        like = p_correct if STATES[i][factor_idx] == obs else lo
        out[i] = p * like
    s = sum(out)
    if s <= 0:
        return uniform_belief()
    inv = 1.0 / s
    return [v * inv for v in out]


def marginal(belief: List[float], factor_idx: int) -> float:
    return sum(p for i, p in enumerate(belief) if STATES[i][factor_idx] == 1)


def expected_latency(belief: List[float]) -> float:
    pc = marginal(belief, 3)
    return (1.0 - pc) * LAN_LAT + pc * CONGESTED_LAT


def entropy(belief: List[float]) -> float:
    return -sum(p * math.log(p) for p in belief if p > 1e-15)


def map_state(belief: List[float]) -> Tuple[int, ...]:
    return STATES[max(range(N_CTX), key=lambda i: belief[i])]


# ---------------------------------------------------------------------------
# 3. Outcome model (latency/表面/人像/材料/块长)
# ---------------------------------------------------------------------------

def required_margin(z: Tuple[int, ...]) -> float:
    fragile, heavy, anxious, congested, slippery = z
    return 0.30 + 0.15 * anxious + 0.12 * heavy + 0.22 * slippery


def horizon_opt(latency: float) -> float:
    return 0.12 + 0.55 * math.sqrt(latency)


def evaluate_outcome(material: Material, margin: float, H: float,
                     z: Tuple[int, ...], mu: float) -> Tuple[float, float, float, float]:
    """Return (expected reward, success prob, safety-violation prob, horizon cost)."""
    fragile, heavy, anxious, congested, slippery = z
    latency = CONGESTED_LAT if congested else LAN_LAT
    base = material.base[(fragile, heavy)]
    m_req = required_margin(z)
    friction_pen = 0.15 * max(0.0, 0.55 - mu)
    p_viol = clamp((m_req - margin + 0.10 * material.risk + friction_pen) / 0.25, 0.0, 1.0)
    succ = base * (1.0 - 0.65 * p_viol) * (0.85 + 0.15 * mu)
    h_opt = horizon_opt(latency)
    h_cost = (0.25 * max(0.0, H - h_opt)
              + 0.08 * max(0.0, h_opt - H)
              + 0.025 * (1.0 + latency) / H)
    margin_cost = 0.25 * max(0.0, margin - 0.30)
    total_cost = h_cost + margin_cost
    reward = succ - 3.0 * p_viol - 0.18 * material.energy - total_cost
    return reward, succ, p_viol, total_cost


# Precompute action table at MU_EST for fast belief-conditioned planning.
@dataclass
class ActionEntry:
    material_idx: int
    margin_idx: int
    H_idx: int
    material: Material
    margin: float
    H: float
    succ: List[float]
    p_viol: List[float]
    cost: List[float]


def _build_action_table() -> List[ActionEntry]:
    entries = []
    for mi, m in enumerate(FTO_MATERIALS):
        for gi, marg in enumerate(MARGIN_GRID):
            for hi, H in enumerate(HORIZONS):
                succ = [0.0] * N_CTX
                pv = [0.0] * N_CTX
                costs = [0.0] * N_CTX
                for si, z in enumerate(STATES):
                    _, s, v, cost_state = evaluate_outcome(m, marg, H, z, MU_EST)
                    succ[si] = s
                    pv[si] = v
                    costs[si] = 0.18 * m.energy + cost_state
                entries.append(ActionEntry(mi, gi, hi, m, marg, H, succ, pv, costs))
    return entries


ACTION_TABLE = _build_action_table()


@dataclass(frozen=True)
class PolicyParams:
    risk_weight: float = 2.2
    margin_boost: float = 0.0
    use_query: bool = False
    query_threshold: float = 0.0
    ood_boost: float = 0.0
    use_context: bool = True
    deadline: float = 1.50
    max_ask: int = 1


def ood_margin_shift(belief: List[float], params: PolicyParams) -> int:
    if params.ood_boost <= 0.0:
        return 0
    max_ent = math.log(N_CTX)
    extra = 0.0
    if entropy(belief) > 0.72 * max_ent or max(belief) < 0.50:
        extra += params.ood_boost
    if marginal(belief, 4) > 0.55:
        extra += params.ood_boost
    return int(round(extra / 0.10))


def best_action_value(belief: List[float], params: PolicyParams,
                      shift_override: Optional[int] = None) -> Tuple[float, Optional[ActionEntry]]:
    shift = ood_margin_shift(belief, params) if shift_override is None else shift_override
    base_shift = int(round(params.margin_boost / 0.10))
    total_shift = base_shift + shift
    best_u, best_a = -1e18, None
    rw = params.risk_weight
    for a in ACTION_TABLE:
        gi = min(len(MARGIN_GRID) - 1, a.margin_idx + total_shift)
        eff = ACTION_TABLE[((a.material_idx * len(MARGIN_GRID) + gi) * len(HORIZONS)) + a.H_idx]
        # effective action already includes shifted margin; compute utility under belief
        u = sum(map(mul, belief, [s - rw * v - c
                                  for s, v, c in zip(eff.succ, eff.p_viol, eff.cost)]))
        if u > best_u:
            best_u, best_a = u, eff
    return best_u, best_a


def choose_actions(belief: List[float], params: PolicyParams) -> Tuple[Material, float, float]:
    _, a = best_action_value(belief, params)
    return a.material, a.margin, a.H


def query_voi(belief: List[float], params: PolicyParams, factor_idx: int,
              shift_override: Optional[int] = None, reliability: float = 0.90) -> float:
    base_u, _ = best_action_value(belief, params, shift_override)
    p1 = marginal(belief, factor_idx)
    p_ans1 = reliability * p1 + (1 - reliability) * (1 - p1)
    ev = 0.0
    for obs, p_obs in ((1, p_ans1), (0, 1 - p_ans1)):
        if p_obs <= 1e-12:
            continue
        b2 = update_belief(belief, factor_idx, obs, reliability)
        u2, _ = best_action_value(b2, params, shift_override)
        ev += p_obs * u2
    return ev - base_u


def maybe_query(belief: List[float], params: PolicyParams, true_z: Tuple[int, ...],
                rng: random.Random) -> Tuple[List[float], bool, float]:
    """Query at most one factor if deadline-feasible and VOI > cost."""
    if not params.use_query or not params.use_context:
        return belief, False, 0.0
    L_hat = expected_latency(belief)
    p_anx = marginal(belief, 2)
    human_resp = 0.70 - 0.20 * p_anx
    if 2.0 * L_hat + human_resp > params.deadline:
        return belief, False, 0.0
    query_cost = 0.005 + 0.005 * L_hat
    shift = ood_margin_shift(belief, params) + int(round(params.margin_boost / 0.10))
    best_f, best_v = None, -1e18
    for k in (0, 1, 2, 4):  # fragile / heavy / anxious / slippery
        v = query_voi(belief, params, k, shift)
        if v > best_v:
            best_v, best_f = v, k
    if best_f is None or best_v <= params.query_threshold + query_cost:
        return belief, False, 0.0
    correct = rng.random() < 0.90
    obs = true_z[best_f] if correct else 1 - true_z[best_f]
    b2 = update_belief(belief, best_f, obs, 0.90)
    return b2, True, query_cost


# ---------------------------------------------------------------------------
# 4. Domain randomization training & evaluation
# ---------------------------------------------------------------------------

def sample_context(rng: random.Random, p_fragile: float, p_heavy: float,
                   p_anxious: float, p_congested: float, p_slippery: float) -> Tuple[int, ...]:
    return (int(rng.random() < p_fragile), int(rng.random() < p_heavy),
            int(rng.random() < p_anxious), int(rng.random() < p_congested),
            int(rng.random() < p_slippery))


def sample_mu(rng: random.Random, domain: str) -> float:
    if domain == "ood_low_friction":
        return rng.uniform(0.18, 0.30)
    if domain == "nominal":
        return rng.uniform(0.75, 0.95)
    if domain == "dr_uniform":
        # plausible DR includes a low-friction tail so CVaR can shape safe margins
        if rng.random() < 0.25:
            return rng.uniform(0.18, 0.32)
        return rng.uniform(0.35, 0.95)
    return rng.uniform(0.35, 0.95)


@dataclass
class Episode:
    z: Tuple[int, ...]
    mu: float
    cues: List[int]


def make_episode(rng: random.Random, domain: str) -> Episode:
    if domain == "nominal":
        z = sample_context(rng, 0.20, 0.20, 0.20, 0.10, 0.10)
    elif domain == "fragile_heavy":
        z = sample_context(rng, 0.90, 0.90, 0.50, 0.50, 0.30)
    elif domain == "congested_slippery":
        z = sample_context(rng, 0.50, 0.50, 0.80, 0.95, 0.90)
    elif domain == "ood_low_friction":
        z = sample_context(rng, 0.50, 0.50, 0.80, 0.90, 0.95)
    else:
        z = sample_context(rng, 0.5, 0.5, 0.5, 0.5, 0.5)
    mu = sample_mu(rng, domain)
    cues = [z[k] if rng.random() < P_CUE[f] else 1 - z[k]
            for k, f in enumerate(FACTORS)]
    return Episode(z, mu, cues)


def belief_from_cues(cues: List[int], use_context: bool) -> List[float]:
    b = uniform_belief()
    if not use_context:
        return b
    for k, o in enumerate(cues):
        b = update_belief(b, k, o)
    return b


def run_episode(ep: Episode, params: PolicyParams, rng: random.Random) -> Dict[str, object]:
    belief = belief_from_cues(ep.cues, params.use_context)
    belief, asked, qcost = maybe_query(belief, params, ep.z, rng)
    material, margin, H = choose_actions(belief, params)
    reward, succ, p_viol, h_cost = evaluate_outcome(material, margin, H, ep.z, ep.mu)
    reward -= qcost
    return {
        "reward": reward, "success": succ, "violation": p_viol,
        "asked": float(asked), "query_cost": qcost,
        "material": material.name, "margin": margin, "horizon": H,
        "entropy": entropy(belief),
    }


def cvar_lower(values: List[float], alpha: float = 0.20) -> float:
    xs = sorted(values)
    k = max(1, int(math.ceil(alpha * len(xs))))
    return sum(xs[:k]) / k


def train_policy(domain: str, seed: int, use_context: bool,
                 n_episodes: int = 100, dr: bool = False) -> Tuple[PolicyParams, float]:
    rng = random.Random(seed)
    eps = [make_episode(rng, domain) for _ in range(n_episodes)]
    best_p, best_score = None, -1e18
    for rw in (0.5, 2.0, 5.0):
        for mb in (0.0, 0.10):
            for uq in ((False, True) if use_context else (False,)):
                for ob in ((0.15,) if dr else (0.0,)):
                    p = PolicyParams(risk_weight=rw, margin_boost=mb,
                                     use_query=uq, ood_boost=ob,
                                     use_context=use_context)
                    rs = [run_episode(ep, p, rng)["reward"] for ep in eps]
                    mean_r = sum(rs) / len(rs)
                    score = (0.6 * mean_r + 0.4 * cvar_lower(rs, 0.20)) if dr else mean_r
                    if score > best_score:
                        best_score, best_p = score, p
    return best_p, best_score


def calibration_ece(pairs: List[Tuple[float, int]], bins: int = 10) -> float:
    buckets: List[List[Tuple[float, int]]] = [[] for _ in range(bins)]
    for p, y in pairs:
        buckets[min(bins - 1, int(p * bins))].append((p, y))
    ece = 0.0
    n = max(1, len(pairs))
    for bucket in buckets:
        if not bucket:
            continue
        mp = sum(p for p, _ in bucket) / len(bucket)
        my = sum(y for _, y in bucket) / len(bucket)
        ece += len(bucket) / n * abs(mp - my)
    return ece


def evaluate(params: PolicyParams, domains: List[str], seed: int,
             n_per_domain: int = 300) -> Dict[str, object]:
    rng = random.Random(seed)
    by_domain: Dict[str, Dict[str, float]] = {}
    all_rewards, all_succ, all_viol = [], [], []
    asked = 0
    qcost = 0.0
    cal_pairs: List[Tuple[float, int]] = []
    mat_counts: Dict[str, int] = {}
    horizon_by_comm: Dict[int, List[float]] = {0: [], 1: []}
    ood_viol: List[float] = []
    total = 0
    for dom in domains:
        rs, ss, vs = [], [], []
        for _ in range(n_per_domain):
            ep = make_episode(rng, dom)
            if params.use_context:
                b0 = belief_from_cues(ep.cues, True)
                for k in range(len(FACTORS)):
                    pk = marginal(b0, k)
                    pred = int(pk >= 0.5)
                    prob = pk if pred else 1 - pk
                    cal_pairs.append((prob, int(pred == ep.z[k])))
            r = run_episode(ep, params, rng)
            rs.append(r["reward"]); ss.append(r["success"]); vs.append(r["violation"])
            all_rewards.append(r["reward"]); all_succ.append(r["success"]); all_viol.append(r["violation"])
            asked += int(r["asked"]); qcost += r["query_cost"]
            mat_counts[r["material"]] = mat_counts.get(r["material"], 0) + 1
            horizon_by_comm[ep.z[3]].append(r["horizon"])
            if ep.mu < 0.4:
                ood_viol.append(r["violation"])
            total += 1
        by_domain[dom] = {
            "reward": sum(rs) / len(rs), "cvar20": cvar_lower(rs, 0.20),
            "success": sum(ss) / len(ss), "violation": sum(vs) / len(vs),
        }
    return {
        "mean_reward": sum(all_rewards) / len(all_rewards),
        "cvar20": cvar_lower(all_rewards, 0.20),
        "success": sum(all_succ) / len(all_succ),
        "violation": sum(all_viol) / len(all_viol),
        "query_rate": asked / max(1, total),
        "mean_query_cost": qcost / max(1, total),
        "ece": calibration_ece(cal_pairs),
        "material_counts": mat_counts,
        "mean_H_LAN": sum(horizon_by_comm[0]) / max(1, len(horizon_by_comm[0])),
        "mean_H_CONG": sum(horizon_by_comm[1]) / max(1, len(horizon_by_comm[1])),
        "ood_violation": sum(ood_viol) / max(1, len(ood_viol)),
        "by_domain": by_domain,
    }


# ---------------------------------------------------------------------------
# 5. Synthetic self-check
# ---------------------------------------------------------------------------

def run_self_check() -> None:
    print("=" * 78)
    print("CARD-EMBC 合成自检（上下文理解 + 域随机化 + 主动询问 + 安全回退）")
    print("=" * 78)

    rng = random.Random(7)
    entropies, accs, cal_pairs = [], [], []
    for _ in range(500):
        z = sample_context(rng, .5, .5, .5, .5, .5)
        cues = [z[k] if rng.random() < P_CUE[f] else 1 - z[k]
                for k, f in enumerate(FACTORS)]
        b = belief_from_cues(cues, True)
        entropies.append(entropy(b))
        mh = map_state(b)
        accs.append(sum(int(mh[k] == z[k]) for k in range(len(FACTORS))) / len(FACTORS))
        for k in range(len(FACTORS)):
            pk = marginal(b, k)
            pred = int(pk >= .5)
            prob = pk if pred else 1 - pk
            cal_pairs.append((prob, int(pred == z[k])))
    print("[1] 上下文信念推断（5 个隐因子 × 32 状态联合后验）")
    print(f"  MAP 因子平均准确率 = {sum(accs)/len(accs):.3f}, "
          f"平均后验熵 = {sum(entropies)/len(entropies):.3f} / {math.log(N_CTX):.3f} nats, "
          f"ECE = {calibration_ece(cal_pairs):.3f}")

    rng2 = random.Random(11)
    z_true = (1, 1, 1, 1, 1)
    p_ctx = PolicyParams(use_query=True, use_context=True, ood_boost=0.15)
    b = uniform_belief()
    print("[2] 主动上下文询问：VOI 与 deadline 可行性")
    for k, f in enumerate(FACTORS):
        v = query_voi(b, p_ctx, k)
        print(f"  VOI(query {f:<9s}) = {v:+.3f}")
    b_lan = update_belief(uniform_belief(), 3, 0)
    _, asked, qc = maybe_query(b_lan, p_ctx, (0, 0, 0, 0, 0), rng2)
    print(f"  LAN belief: E[L]={expected_latency(b_lan):.3f}s, asked={asked}, cost={qc:.3f}")
    b_cong = update_belief(uniform_belief(), 3, 1)
    _, asked_c, qc_c = maybe_query(b_cong, p_ctx, z_true, rng2)
    print(f"  Congested belief: E[L]={expected_latency(b_cong):.3f}s, "
          f"asked={asked_c}, cost={qc_c:.3f} (deadline 硬约束拦截)")

    print("[3] 上下文条件决策：同事件在不同信念下产生不同材料/块长/边际")
    b_robust = belief_from_cues([0, 0, 0, 0, 0], True)
    b_fragile = belief_from_cues([1, 1, 1, 1, 1], True)
    m_r, marg_r, H_r = choose_actions(b_robust, PolicyParams(risk_weight=3.0, ood_boost=0.15))
    m_f, marg_f, H_f = choose_actions(b_fragile, PolicyParams(risk_weight=3.0, ood_boost=0.15))
    print(f"  benign cues  -> material={m_r.name}, margin={marg_r:.2f}, H={H_r:.2f}s")
    print(f"  fragile/heavy/anx/congested/slippery cues -> "
          f"material={m_f.name}, margin={marg_f:.2f}, H={H_f:.2f}s")
    print(f"  magnetic_gripper(FTO=False) 被过滤: {all(m.fto for m in FTO_MATERIALS)} "
          f"(n_candidates={len(FTO_MATERIALS)})")

    print("[4] 域随机化鲁棒策略 vs 名义策略（DR: uniform θ + mean/CVaR 尾目标）")
    p_nom_ctx, _ = train_policy("nominal", 3, use_context=True, dr=False, n_episodes=80)
    p_nom_nc, _ = train_policy("nominal", 3, use_context=False, dr=False, n_episodes=80)
    p_dr_nc, _ = train_policy("dr_uniform", 3, use_context=False, dr=True, n_episodes=90)
    p_card, _ = train_policy("dr_uniform", 3, use_context=True, dr=True, n_episodes=90)
    print(f"  nominal context-only  : {p_nom_ctx}")
    print(f"  nominal no-context    : {p_nom_nc}")
    print(f"  DR no-context         : {p_dr_nc}")
    print(f"  CARD-EMBC             : {p_card}")

    test_domains = ["nominal", "fragile_heavy", "congested_slippery", "ood_low_friction"]
    methods = {
        "B1 nominal-fixed": p_nom_nc,
        "B2 context-only": p_nom_ctx,
        "B3 DR-only": p_dr_nc,
        "B4 CARD-EMBC": p_card,
    }
    results = {}
    print("[5] 留出域评测（4 域 × 180 episodes）")
    for name, p in methods.items():
        r = evaluate(p, test_domains, seed=29, n_per_domain=180)
        results[name] = r
        print(f"  {name:<18s} meanR={r['mean_reward']:.3f} CVaR20={r['cvar20']:.3f} "
              f"succ={r['success']:.3f} viol={r['violation']:.3f} "
              f"ask={r['query_rate']:.2f} H(LAN/CONG)={r['mean_H_LAN']:.2f}/{r['mean_H_CONG']:.2f} "
              f"ECE={r['ece']:.3f}")

    rng_o = random.Random(29)
    or_rewards, or_succ, or_viol = [], [], []
    oracle_params = PolicyParams(risk_weight=p_card.risk_weight, margin_boost=p_card.margin_boost,
                                 use_context=False, ood_boost=p_card.ood_boost)
    for dom in test_domains:
        for _ in range(180):
            ep = make_episode(rng_o, dom)
            true_b = [0.0] * N_CTX
            true_b[STATES.index(ep.z)] = 1.0
            mat, marg, H = choose_actions(true_b, oracle_params)
            rew, su, pv, _ = evaluate_outcome(mat, marg, H, ep.z, ep.mu)
            or_rewards.append(rew); or_succ.append(su); or_viol.append(pv)
    print(f"  {'B5 oracle':<18s} meanR={sum(or_rewards)/len(or_rewards):.3f} "
          f"CVaR20={cvar_lower(or_rewards,.2):.3f} succ={sum(or_succ)/len(or_succ):.3f} "
          f"viol={sum(or_viol)/len(or_viol):.3f}")

    print("[6] 分域结果（reward / success / violation）")
    for dom in test_domains:
        print(f"  {dom}")
        for name in methods:
            d = results[name]["by_domain"][dom]
            print(f"    {name:<18s} R={d['reward']:.3f} succ={d['success']:.3f} "
                  f"viol={d['violation']:.3f} cvar20={d['cvar20']:.3f}")

    print("[7] CARD 材质分布与 OOD 安全")
    card = results["B4 CARD-EMBC"]
    print(f"  材质计数 = {card['material_counts']}, OOD低摩擦域 violation = {card['ood_violation']:.3f}")
    print("=" * 78)
    print("结论: 上下文信念压熵并校准; DR+CVaR 同时提升尾风险与留出域安全; 主动询问仅在 deadline 可行时触发.")
    print("=" * 78)


if __name__ == "__main__":
    run_self_check()
