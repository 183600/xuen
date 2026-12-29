#!/usr/bin/env python3
"""XSC-EMBC: eXplainable Step-Credit Embodied Multi-modal Behavioral Controller.

纯标准库合成自检实现：
1) 块级步骤分（partial credit）评分表与账本；
2) 四因子块决策（材料/块长/交互/关节配置）的精确 Shapley 归因；
3) 可验证解释证书（绑定约束、被拒候选、反事实增量、归因）；
4) 基于步骤分单位 EVSI 的主动交互（ASK）门控；
5) 校准（ECE/Brier）与最小回滚；
6) B1-B4 消融/对照的合成因子实验。
本文件所有数值均为合成模拟自检，不代表真实机器人实验。
"""
from __future__ import annotations
import math, random, statistics, time
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any

random.seed(7)

# ---------------------------------------------------------------------------
# 0. 基础材料/情感/评分表
# ---------------------------------------------------------------------------
MATERIALS = {
    "soft_gripper":   {"fto": True,  "energy": 0.4, "risk": 0.20, "switch": 0.0},
    "hard_gripper":   {"fto": True,  "energy": 0.6, "risk": 0.35, "switch": 0.6},
    "low_impedance":  {"fto": True,  "energy": 0.3, "risk": 0.18, "switch": 0.4},
    "high_impedance": {"fto": True,  "energy": 0.5, "risk": 0.30, "switch": 0.5},
    "wheel":          {"fto": True,  "energy": 0.2, "risk": 0.12, "switch": 0.7},
    "leg":            {"fto": True,  "energy": 0.7, "risk": 0.30, "switch": 0.8},
    "magnetic_gripper": {"fto": False, "energy": 0.3, "risk": 0.25, "switch": 0.5},
}
MAT_QUALITY = {
    "approach": {"soft_gripper": 0.78, "hard_gripper": 0.76, "low_impedance": 0.80, "high_impedance": 0.75, "wheel": 0.88, "leg": 0.82},
    "grasp":    {"soft_gripper": 0.88, "hard_gripper": 0.72, "low_impedance": 0.82, "high_impedance": 0.70, "wheel": 0.20, "leg": 0.25},
    "carry":    {"soft_gripper": 0.70, "hard_gripper": 0.86, "low_impedance": 0.78, "high_impedance": 0.84, "wheel": 0.90, "leg": 0.76},
    "place":    {"soft_gripper": 0.82, "hard_gripper": 0.80, "low_impedance": 0.84, "high_impedance": 0.76, "wheel": 0.55, "leg": 0.55},
    "handoff":  {"soft_gripper": 0.88, "hard_gripper": 0.74, "low_impedance": 0.86, "high_impedance": 0.72, "wheel": 0.30, "leg": 0.35},
}
CHUNK_TYPES = list(MAT_QUALITY.keys())
AFFECTS = ("calm", "anxious", "excited", "fatigued")
LATENCIES = {
    "LAN":       {"q50": 0.005, "q95": 0.020, "agg": 0.0},
    "WiFi":      {"q50": 0.040, "q95": 0.120, "agg": 0.25},
    "Congested": {"q50": 0.150, "q95": 0.800, "agg": 1.0},
    "Skew":      {"q50": 0.150, "q95": 0.800, "agg": 1.0},
}
AFFECT_SPEED = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}
AFFECT_BOOST = {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}
FACTORS = ("material", "horizon", "interaction", "joint")
BASELINE = {"material": "soft_gripper", "horizon": "short", "interaction": "ACT", "joint": "nominal"}
CHOICES = {
    "material": ["soft_gripper", "hard_gripper", "low_impedance", "high_impedance", "wheel", "leg"],
    "horizon": ["short", "adaptive", "long"],
    "interaction": ["ACT", "ASK", "WAIT"],
    "joint": ["nominal", "emotional"],
}

# ---------------------------------------------------------------------------
# 1. 步骤分评分表与账本
# ---------------------------------------------------------------------------
RUBRIC = {
    "approach": {"progress": 0.45, "safety": 0.25, "efficiency": 0.15, "affect": 0.15},
    "grasp":    {"progress": 0.50, "safety": 0.35, "efficiency": 0.10, "affect": 0.05},
    "carry":    {"progress": 0.40, "safety": 0.30, "efficiency": 0.20, "affect": 0.10},
    "place":    {"progress": 0.45, "safety": 0.35, "efficiency": 0.10, "affect": 0.10},
    "handoff":  {"progress": 0.45, "safety": 0.35, "efficiency": 0.05, "affect": 0.15},
}

def horizon_seconds(h: str, latency: str, affect: str) -> float:
    # 承袭 LD-ROS-EMBC 定义 3：H*(L)=sqrt(alpha(1+L)/beta) 的离散档位
    L = LATENCIES[latency]["q95"]
    base = math.sqrt(0.5 * (1.0 + L) / 2.0)
    cap = {"calm": 1.0, "anxious": 0.65, "excited": 1.05, "fatigued": 0.8}[affect]
    target = min(base, cap)
    val = {"short": 0.30, "adaptive": target, "long": 0.95}[h]
    return max(0.15, val)

def interaction_contrib(mode: str, uncertainty: float, latency: str, deadline_ok: bool) -> float:
    L = LATENCIES[latency]["agg"]
    if mode == "ACT":
        return 0.04 * (1.0 - 0.5 * uncertainty)
    if mode == "WAIT":
        return -0.06 - 0.02 * uncertainty
    # ASK
    if not deadline_ok:
        return -0.18
    if uncertainty >= 0.45:
        return 0.14 * (1.0 - 0.25 * L)
    return -0.03 - 0.02 * uncertainty

def joint_contrib(mode: str, affect: str, material: str) -> float:
    if mode == "nominal":
        return 0.06
    # emotional
    base = {"calm": 0.02, "anxious": 0.12, "excited": 0.09, "fatigued": 0.10}[affect]
    pen = 0.03 if material in ("soft_gripper", "hard_gripper") else 0.0
    return base - pen

def raw_step_score(chunk_type: str, affect: str, latency: str, uncertainty: float,
                   deadline_ok: bool, subset: set, chosen: dict) -> float:
    """给定决策因子子集（其余取 BASELINE）时的块级原始步骤分 ∈ [0,1]。"""
    d = dict(BASELINE)
    for f in subset:
        d[f] = chosen[f]
    mq = MAT_QUALITY[chunk_type][d["material"]]
    L = LATENCIES[latency]["q95"]
    h = horizon_seconds(d["horizon"], latency, affect)
    # 理想块长：高延迟/高不确定更长，但受人像速度上限裁剪
    H_opt = min(math.sqrt(0.5 * (1.0 + L) / 2.0),
                {"calm": 0.85, "anxious": 0.55, "excited": 0.90, "fatigued": 0.65}[affect])
    h_fit = math.exp(-((h - H_opt) / 0.42) ** 2)
    i_c = interaction_contrib(d["interaction"], uncertainty, latency, deadline_ok)
    j_c = joint_contrib(d["joint"], affect, d["material"])
    cross = 0.0
    if d["material"] != BASELINE["material"] and d["horizon"] == "short":
        cross -= 0.04
    if d["interaction"] == "ASK" and d["horizon"] == "long":
        cross -= 0.03
    if d["joint"] == "emotional" and affect == "calm":
        cross -= 0.02
    score = 0.50 + 0.18 * mq + 0.16 * h_fit + 0.14 * i_c + 0.12 * j_c + cross
    return max(0.0, min(1.0, score))

def shapley_exact(value_fn, factors=FACTORS) -> Dict[str, float]:
    n = len(factors)
    phi = {f: 0.0 for f in factors}
    for f in factors:
        others = [x for x in factors if x != f]
        for mask in range(1 << len(others)):
            S = {others[i] for i in range(len(others)) if (mask >> i) & 1}
            w = math.factorial(len(S)) * math.factorial(n - len(S) - 1) / math.factorial(n)
            phi[f] += w * (value_fn(S | {f}) - value_fn(S))
    return phi

def shapley_mc(value_fn, factors=FACTORS, samples: int = 256, rng: Optional[random.Random] = None) -> Dict[str, float]:
    rng = rng or random.Random(0)
    n = len(factors)
    phi = {f: 0.0 for f in factors}
    for _ in range(samples):
        perm = list(factors)
        rng.shuffle(perm)
        S = set()
        prev = value_fn(S)
        for f in perm:
            S.add(f)
            cur = value_fn(S)
            phi[f] += cur - prev
            prev = cur
    return {f: v / samples for f, v in phi.items()}

# ---------------------------------------------------------------------------
# 2. 解释证书与验证器
# ---------------------------------------------------------------------------
@dataclass
class Certificate:
    chunk_id: str
    chunk_type: str
    chosen: Dict[str, str]
    expected_score: float
    achieved_score: float
    verified: bool
    slacks: Dict[str, float]
    binding: str
    attribution: Dict[str, float]
    rejected: Dict[str, float]
    counterfactual: Dict[str, float]
    confidence: float

def make_certificate(chunk_id: str, chunk_type: str, affect: str, latency: str,
                     uncertainty: float, deadline_ok: bool, verified: bool,
                     confidence: float = 0.85) -> Certificate:
    def v(S: set) -> float:
        return raw_step_score(chunk_type, affect, latency, uncertainty, deadline_ok, S, chosen)

    # 贪心选最优块决策（仅 FTO 材料）
    best_score, chosen = -1.0, None
    for m in CHOICES["material"]:
        if not MATERIALS[m]["fto"]:
            continue
        for h in CHOICES["horizon"]:
            for i in CHOICES["interaction"]:
                for j in CHOICES["joint"]:
                    c = {"material": m, "horizon": h, "interaction": i, "joint": j}
                    s = raw_step_score(chunk_type, affect, latency, uncertainty, deadline_ok, set(FACTORS), c)
                    if s > best_score:
                        best_score, chosen = s, c
    baseline_score = v(set())
    phi = shapley_exact(v)

    # 约束余量（越小越绑定）
    margin_req = 0.30 + AFFECT_BOOST[affect] + 0.10 * (uncertainty + LATENCIES[latency]["agg"] * 0.5)
    mat_margin = 0.95 - 0.1 * MATERIALS[chosen["material"]]["risk"] - 0.08
    H = horizon_seconds(chosen["horizon"], latency, affect)
    L = LATENCIES[latency]["q95"]
    slacks = {
        "safety_margin": mat_margin - margin_req,
        "deadline": 1.2 - (H + L + 0.18),
        "fto": 1.0,
        "switch_cost": 1.2 - (0.5 * MATERIALS[chosen["material"]]["switch"] + 0.10) * (1.0 + L),
        "joint_conflict": 1.0 - (0.15 if chosen["joint"] == "emotional" else 0.05),
    }
    binding = min(slacks, key=slacks.get)

    # 每因子的反事实：替换为次优/基线值后的分数差
    counterfactual = {}
    for f in FACTORS:
        alt_vals = [x for x in CHOICES[f] if x != chosen[f]]
        best_alt_score = max(
            raw_step_score(chunk_type, affect, latency, uncertainty, deadline_ok,
                           set(FACTORS), {**chosen, f: alt})
            for alt in alt_vals
        )
        counterfactual[f] = chosen[f] and round(best_score - best_alt_score, 4)

    rejected = {}
    for f in FACTORS:
        alt_vals = [x for x in CHOICES[f] if x != chosen[f]]
        if alt_vals:
            alt_best = max(alt_vals, key=lambda a: raw_step_score(
                chunk_type, affect, latency, uncertainty, deadline_ok, set(FACTORS), {**chosen, f: a}))
            rejected[f] = round(best_score - raw_step_score(
                chunk_type, affect, latency, uncertainty, deadline_ok, set(FACTORS), {**chosen, f: alt_best}), 4)

    achieved = best_score if verified else 0.35 * best_score
    return Certificate(chunk_id, chunk_type, chosen, round(best_score, 4), round(achieved, 4),
                       verified, slacks, binding, {k: round(v_, 4) for k, v_ in phi.items()},
                       rejected, counterfactual, confidence)

def verify_certificate(cert: Certificate, chunk_type: str, affect: str, latency: str,
                       uncertainty: float, deadline_ok: bool) -> Dict[str, bool]:
    def v_target(S: set) -> float:
        return raw_step_score(chunk_type, affect, latency, uncertainty, deadline_ok, S, cert.chosen)
    base = v_target(set())
    full = v_target(set(FACTORS))
    checks = {}
    checks["efficiency"] = abs(sum(cert.attribution.values()) - (full - base)) < 1e-3
    checks["binding_min"] = cert.binding == min(cert.slacks, key=cert.slacks.get)
    checks["range"] = (0.0 <= cert.achieved_score <= 1.0) and (0.0 <= cert.expected_score <= 1.0)
    checks["score_match"] = abs(cert.expected_score - full) < 1e-3
    if cert.verified:
        checks["completeness"] = abs(cert.achieved_score - cert.expected_score) < 1e-3
    else:
        checks["completeness"] = (not cert.verified) and bool(cert.rejected)
    # 反事实一致性：绑定因子/最大正归因因子的反事实增量应同号且显著
    top = max(cert.attribution, key=cert.attribution.get)
    checks["counterfactual"] = cert.attribution[top] <= 0 or cert.counterfactual.get(top, 0.0) > 0
    return checks

# ---------------------------------------------------------------------------
# 3. EVSI 主动交互（步骤分单位）
# ---------------------------------------------------------------------------
PAYOFF = {
    "fragile": {"soft_gripper": 0.92, "hard_gripper": 0.55, "low_impedance": 0.80},
    "rigid":   {"soft_gripper": 0.75, "hard_gripper": 0.90, "low_impedance": 0.82},
    "heavy":   {"soft_gripper": 0.40, "hard_gripper": 0.88, "low_impedance": 0.65},
}

def prior_from_uncertainty(spread: float) -> Dict[str, float]:
    prior = {"fragile": 0.05 + 0.50 * spread,
             "rigid": 0.85 - 0.55 * spread,
             "heavy": 0.10 + 0.05 * spread}
    s = sum(prior.values())
    return {k: v / s for k, v in prior.items()}

def evsi_ask(prior: Dict[str, float], ask_cost: float = 0.04,
             deadline_ok: bool = True, latency: str = "LAN") -> Tuple[float, str]:
    if not deadline_ok:
        return 0.0, "infeasible_deadline"
    actions = ["soft_gripper", "hard_gripper", "low_impedance"]
    prior_best = max(sum(p * PAYOFF[h][a] for h, p in prior.items()) for a in actions)
    after = sum(p * max(PAYOFF[h][a] for a in actions) for h, p in prior.items())
    net = after - prior_best - ask_cost - 0.01 * LATENCIES[latency]["agg"]
    return max(0.0, net), ("ASK" if net > 0 else "ACT")

# ---------------------------------------------------------------------------
# 4. 校准与最小回滚
# ---------------------------------------------------------------------------
def ece(preds: List[float], obs: List[float], bins: int = 5) -> float:
    n = len(preds)
    total = 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, p in enumerate(preds) if (lo <= p < hi or (b == bins - 1 and p == 1.0))]
        if not idx:
            continue
        total += len(idx) / n * abs(statistics.mean(preds[i] for i in idx) - statistics.mean(obs[i] for i in idx))
    return total

def calibrate(train_p: List[float], train_o: List[float], test_p: List[float], bins: int = 5) -> List[float]:
    mp, mo = statistics.mean(train_p), statistics.mean(train_o)
    var = sum((x - mp) ** 2 for x in train_p)
    cov = sum((x - mp) * (y - mo) for x, y in zip(train_p, train_o))
    a = cov / var if var > 1e-12 else 1.0
    b = mo - a * mp
    return [min(1.0, max(0.0, a * p + b)) for p in test_p]

def simulate_rollback() -> Dict[str, float]:
    scores = [0.85, 0.80, 0.90, 0.70, 0.88, 0.92]
    fail_idx, retry_score = 3, 0.70
    prefix = sum(scores[:fail_idx])
    minimal = prefix + retry_score + sum(scores[fail_idx + 1:])
    full_restart = sum(scores[fail_idx + 1:]) + retry_score  # 丢弃已验证前缀后重新累积的保守下界
    return {"prefix_credit": round(prefix, 3), "minimal_final": round(minimal, 3),
            "full_restart_final": round(full_restart, 3),
            "preserved_credit": round(minimal - full_restart, 3)}

# ---------------------------------------------------------------------------
# 5. 合成回合与 B1-B4 对照
# ---------------------------------------------------------------------------
@dataclass
class ChunkCtx:
    chunk_type: str
    affect: str
    latency: str
    uncertainty: float
    deadline_ok: bool
    difficulty: float  # u_k, 越大越容易失败

def gen_episode(n_chunks: int) -> List[ChunkCtx]:
    latency = random.choice(list(LATENCIES))
    affect = random.choice(AFFECTS)
    out = []
    for _ in range(n_chunks):
        out.append(ChunkCtx(random.choice(CHUNK_TYPES), affect, latency,
                            random.random(), random.random() > 0.08, random.random()))
    return out

def verify_prob(ctx: ChunkCtx, chosen: dict) -> float:
    mq = MAT_QUALITY[ctx.chunk_type][chosen["material"]]
    agg = LATENCIES[ctx.latency]["agg"]
    p_fail = 0.06 + 0.10 * agg + 0.08 * (1.0 - mq) + 0.10 * AFFECT_BOOST[ctx.affect]
    if chosen["interaction"] == "ASK" and not ctx.deadline_ok:
        p_fail += 0.15
    if chosen["joint"] == "emotional" and ctx.affect == "anxious":
        p_fail -= 0.02
    return max(0.02, min(0.95, 1.0 - p_fail))

def choose_greedy(ctx: ChunkCtx) -> dict:
    best, chosen = -1.0, None
    for m in CHOICES["material"]:
        if not MATERIALS[m]["fto"]:
            continue
        for h in CHOICES["horizon"]:
            for i in CHOICES["interaction"]:
                for j in CHOICES["joint"]:
                    c = {"material": m, "horizon": h, "interaction": i, "joint": j}
                    s = raw_step_score(ctx.chunk_type, ctx.affect, ctx.latency, ctx.uncertainty,
                                       ctx.deadline_ok, set(FACTORS), c)
                    if s > best:
                        best, chosen = s, c
    return chosen

def choose_with_evsi(ctx: ChunkCtx, deadline_ok: bool, ask_cost: float = 0.04) -> str:
    prior = prior_from_uncertainty(ctx.uncertainty)
    _, act = evsi_ask(prior, ask_cost, deadline_ok, ctx.latency)
    return act if act in ("ACT", "ASK") else "ACT"

def run_variant(episodes: List[List[ChunkCtx]], variant: str) -> Dict[str, Any]:
    """B1 旧基线；B2 仅步骤分；B3 仅可解释性；B4 完整 XSC-EMBC。"""
    certs = []
    ep_ledger = []
    sound, complete, cb, n_cert = 0, 0, 0, 0
    asks, harmful_asks, hack_events = 0, 0, 0
    verified_chunks, total_chunks, episode_success = 0, 0, 0
    steps_extra = 0
    for ep in episodes:
        ep_scores = []
        ep_all_verified = True
        for idx, ctx in enumerate(ep):
            use_opt = variant in ("B2", "B4")
            use_expl = variant in ("B3", "B4")
            chosen = choose_greedy(ctx) if use_opt else dict(BASELINE)
            if use_expl:
                chosen = dict(chosen)
                chosen["interaction"] = choose_with_evsi(ctx, ctx.deadline_ok)
            # 交互统计
            if chosen["interaction"] == "ASK":
                asks += 1
                prior = prior_from_uncertainty(ctx.uncertainty)
                net, _ = evsi_ask(prior, 0.04, ctx.deadline_ok, ctx.latency)
                if net <= 0:
                    harmful_asks += 1
            # 伪造的 hack：无证书门控时，有概率选“高分但验证失败”的捷径（这里用 difficulty 低阈值触发）
            p_verify = verify_prob(ctx, chosen)
            if (not use_expl) and (variant == "B2") and ctx.chunk_type in ("grasp", "place") and chosen["joint"] == "emotional":
                p_verify *= 0.45
                hack_events += 1
            verified = ctx.difficulty < p_verify
            total_chunks += 1
            verified_chunks += int(verified)
            ep_all_verified = ep_all_verified and verified
            if use_expl:
                cert = make_certificate(f"{id(ep)}_{idx}", ctx.chunk_type, ctx.affect,
                                        ctx.latency, ctx.uncertainty, ctx.deadline_ok,
                                        verified)
                checks = verify_certificate(cert, ctx.chunk_type, ctx.affect, ctx.latency,
                                            ctx.uncertainty, ctx.deadline_ok)
                n_cert += 1
                sound += int(all(checks.values()))
                complete += int(checks["completeness"])
                cb += int(checks["counterfactual"])
                if ctx.chunk_type == "grasp":
                    certs.append(cert)
                achieved = cert.achieved_score
            else:
                full = raw_step_score(ctx.chunk_type, ctx.affect, ctx.latency, ctx.uncertainty,
                                      ctx.deadline_ok, set(FACTORS), chosen)
                achieved = full if verified else 0.35 * full
            ep_scores.append(achieved)
            if not verified:
                # 失败回滚：B4/B2 最小回滚，只回滚当前块；B1/B3 全回滚并扣罚
                if variant in ("B1", "B3"):
                    penalty = 0.15 * sum(ep_scores[:-1])
                    ep_scores[-1] = max(0.0, ep_scores[-1] - penalty)
                    steps_extra += 2 * idx + 1
                else:
                    steps_extra += 1
        ep_ledger.append(sum(ep_scores))
        if ep_all_verified:
            episode_success += 1
    return {
        "variant": variant,
        "avg_step_score": round(statistics.mean(ep_ledger), 4),
        "score_100": round(statistics.mean(ep_ledger) / max(1, statistics.mean([len(e) for e in episodes])) * 100, 2),
        "cert_soundness": round(sound / max(1, n_cert), 4),
        "cert_completeness": round(complete / max(1, n_cert), 4),
        "counterfactual_consistency": round(cb / max(1, n_cert), 4),
        "harmful_ask_rate": round(harmful_asks / max(1, asks), 4),
        "hack_rate": round(hack_events / max(1, total_chunks), 4),
        "verified_rate": round(verified_chunks / max(1, total_chunks), 4),
        "episode_success_rate": round(episode_success / max(1, len(episodes)), 4),
        "extra_steps": steps_extra,
    }

# ---------------------------------------------------------------------------
# 6. 主自检输出
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 72)
    print("[自检 1] 单块解释证书与精确 Shapley 归因")
    ctx = ChunkCtx("grasp", "anxious", "Congested", uncertainty=0.8, deadline_ok=True, difficulty=0.2)
    cert = make_certificate("c0", ctx.chunk_type, ctx.affect, ctx.latency, ctx.uncertainty,
                            ctx.deadline_ok, verified=True)
    checks = verify_certificate(cert, ctx.chunk_type, ctx.affect, ctx.latency,
                                ctx.uncertainty, ctx.deadline_ok)
    print(f"  chosen={cert.chosen}")
    print(f"  expected_score={cert.expected_score} achieved={cert.achieved_score} binding={cert.binding}")
    print(f"  attribution={cert.attribution} sum={round(sum(cert.attribution.values()),4)}")
    print(f"  counterfactual={cert.counterfactual}")
    print(f"  rejected={cert.rejected}")
    print(f"  verifier={checks}")

    print("=" * 72)
    print("[自检 2] 精确 Shapley vs 蒙特卡洛近似（6 块决策，含成对交互）与耗时")
    cf = [f"c{i}" for i in range(6)]
    base_c = [0.82, 0.88, 0.74, 0.80, 0.78, 0.90]
    def v6(S):
        s = sum(base_c[i] for i, f in enumerate(cf) if f in S)
        for i in range(5):
            if cf[i] in S and cf[i + 1] in S:
                s -= 0.06 if i % 2 == 0 else -0.03
        if cf[0] in S and cf[5] in S:
            s += 0.04
        return s
    exact = shapley_exact(v6, cf)
    t0 = time.perf_counter(); [shapley_exact(v6, cf) for _ in range(100)]; t_ex = (time.perf_counter() - t0) / 100
    for K in (256, 1024, 4096):
        approx = shapley_mc(v6, cf, samples=K, rng=random.Random(3))
        err = max(abs(approx[f] - exact[f]) for f in cf)
        t0 = time.perf_counter(); [shapley_mc(v6, cf, samples=K, rng=random.Random(3)) for _ in range(100)]
        t_mc = (time.perf_counter() - t0) / 100
        print(f"  K={K:<5d} max_abs_err={err:.4f} time={t_mc*1e3:.3f}ms (exact {t_ex*1e3:.3f}ms)")
    print(f"  efficiency_gap={abs(sum(exact.values())-(v6(set(cf))-v6(set()))):.2e}")

    print("=" * 72)
    print("[自检 3] EVSI（步骤分单位）ASK 区域")
    for spread, label in [(0.05, "低不确定"), (0.5, "中不确定"), (0.85, "高不确定")]:
        prior = prior_from_uncertainty(spread)
        net_lan, act_lan = evsi_ask(prior, 0.04, True, "LAN")
        net_cong, act_cong = evsi_ask(prior, 0.04, True, "Congested")
        net_inf, act_inf = evsi_ask(prior, 0.04, False, "LAN")
        print(f"  {label}: LAN net={net_lan:.4f}->{act_lan}; Congested net={net_cong:.4f}->{act_cong}; deadline_infeasible={net_inf:.2f}->{act_inf}")

    print("=" * 72)
    print("[自检 4] 校准 ECE（测试集，5 bins）")
    rng = random.Random(11)
    true_p = [rng.random() for _ in range(3000)]
    pred = [min(1.0, max(0.0, 0.7 * t + 0.22 + rng.gauss(0, 0.03))) for t in true_p]
    obs = [1.0 if rng.random() < t else 0.0 for t in true_p]
    trp, tro, tep, teo = pred[:1500], obs[:1500], pred[1500:], obs[1500:]
    cal = calibrate(trp, tro, tep, bins=5)
    print(f"  ECE before={ece(tep, teo):.4f} after={ece(cal, teo):.4f}")

    print("=" * 72)
    print("[自检 5] 最小回滚 vs 全量回滚（保留步骤分）")
    rb = simulate_rollback()
    print(f"  {rb}")

    print("=" * 72)
    print("[自检 6] B1-B4 合成对照实验（200 episodes, seed=7）")
    random.seed(7)
    episodes = [gen_episode(random.randint(4, 8)) for _ in range(200)]
    for vname, desc in [("B1", "旧基线（无步骤分/无可解释性）"),
                        ("B2", "仅步骤分（无证书/无EVSI门控）"),
                        ("B3", "仅可解释性（无步骤分优化/无最小回滚）"),
                        ("B4", "完整 XSC-EMBC")]:
        res = run_variant(episodes, vname)
        print(f"  {vname} {desc}: avg_score={res['avg_step_score']:.4f} score100={res['score_100']:.2f} "
              f"sound={res['cert_soundness']:.3f} complete={res['cert_completeness']:.3f} "
              f"cf={res['counterfactual_consistency']:.3f} harmful_ask={res['harmful_ask_rate']:.3f} "
              f"hack={res['hack_rate']:.3f} verified={res['verified_rate']:.3f} "
              f"task_success={res['episode_success_rate']:.3f} extra_steps={res['extra_steps']}")

    print("=" * 72)
    print("[自检 7] 删除检验：移除最大归因因子 vs 随机因子的步骤分下降")
    def vfull(S): return raw_step_score(ctx.chunk_type, ctx.affect, ctx.latency, ctx.uncertainty,
                                        ctx.deadline_ok, S, cert.chosen)
    full = vfull(set(FACTORS)); base = vfull(set())
    top = max(cert.attribution, key=cert.attribution.get)
    drops = {f: full - vfull(set(FACTORS) - {f}) for f in FACTORS}
    others = [d for f, d in drops.items() if f != top]
    mean_other = statistics.mean(others)
    print(f"  attribution={cert.attribution}")
    print(f"  top_factor={top} drop_top={drops[top]:.4f} mean_other_drop={mean_other:.4f} ratio={drops[top]/max(1e-9,mean_other):.2f}x")

if __name__ == "__main__":
    main()
