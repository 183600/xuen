#!/usr/bin/env python3
"""DFV-CC (Round 1): Co-Created Claim-gated DFV.

承接 DFV-SR（可扩展路线图），引入灵感词「论文创新点」与「用户共创」：
1. InnovationClaim       : 把论文创新点形式化为可证伪、预注册的主张对象
2. ClaimGate             : 主张证据门（效应量 + Holm 多重校正 + 消融特异性 + 盲测用户验证）
3. CoCreationLedger      : 含来源/贡献/信任权的用户共创账本与偏好聚合
4. DeploymentBranch      : 候选可扩展部署分支与六维（性能/实时/成本）效用
5. evaluate()            : 主张验证、偏好聚合、任务覆盖、路线图与消融代理评测

运行:
  PYTHONPATH=.pylibs python3 cocreate_claim_dfv_r1.py
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Set, Tuple

import numpy as np

sys.path.insert(0, ".")
import scalable_roadmap_dfv_r1 as sr  # noqa: E402

SEED = 20261230
METRIC_NAMES = sr.METRIC_NAMES
METRIC_CN = sr.METRIC_CN
STAGES = sr.STAGES
DEADLINE_MS = sr.DEADLINE_MS
CRITERIA = list(METRIC_NAMES) + ["realtime", "efficiency"]


# ---------------------------------------------------------------------------
# 1. 创新主张：可证伪、预注册、机制可消融、用户可验证
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class InnovationClaim:
    cid: str
    name: str
    metric: str
    truth: str              # supported / technical / confounded / null
    effect: float           # 真实效应（confounded 情形存在混杂效应）
    ablation_ratio: float   # 消融机制后效应损失比例（因果特异性）
    user_pass: float        # 盲测用户接受概率
    preregistered: bool = True


CLAIMS: List[InnovationClaim] = [
    InnovationClaim("C1",  "深度增量拓扑感知",     "zero",      "supported",  0.078, 0.86, 0.72),
    InnovationClaim("C2",  "矩流匹配低抖动轨迹",   "dynamic",   "supported",  0.065, 0.82, 0.78),
    InnovationClaim("C3",  "开放词汇语义锚定",     "cross",     "supported",  0.088, 0.88, 0.74),
    InnovationClaim("C4",  "稀疏MoFE容量延迟解耦", "dynamic",   "technical",  0.070, 0.80, 0.42),
    InnovationClaim("C5",  "形态适配器跨本体迁移", "cross",     "supported",  0.075, 0.84, 0.68),
    InnovationClaim("C6",  "域随机化实域鲁棒",     "cross",     "confounded", 0.062, 0.16, 0.62),
    InnovationClaim("C7",  "经验回放抑制遗忘",     "zero",      "supported",  0.055, 0.78, 0.66),
    InnovationClaim("C8",  "可用性评估器提升人感", "usability", "confounded", 0.058, 0.12, 0.60),
    InnovationClaim("C9",  "语义创新发现开放任务", "zero",      "confounded", 0.050, 0.17, 0.57),
    InnovationClaim("C10", "路线图调度降本",       "dynamic",   "null",       0.000, 0.05, 0.50),
    InnovationClaim("C11", "缩放律外推提升精度",   "cross",     "null",       0.000, 0.04, 0.48),
    InnovationClaim("C12", "共创加权提升用户接受", "usability", "supported",  0.052, 0.76, 0.80),
]

CLAIM_BY_ID = {c.cid: c for c in CLAIMS}
SUPPORTED_IDS = {c.cid for c in CLAIMS if c.truth == "supported"}
STAGE_CLAIMS: Dict[str, List[str]] = {
    "S0 Simulation":  ["C1", "C3"],
    "S1 Tabletop":    ["C2", "C4", "C5"],
    "S2 Clutter":     ["C6", "C7", "C9"],
    "S3 Open-world":  ["C8", "C10", "C11", "C12"],
}


@dataclass
class ClaimObservation:
    cid: str
    effect_hat: float
    p_value: float
    ablation_hat: float
    user_pass_hat: float
    user_lb: float
    p_holm: float = 1.0

    def evidence_score(self) -> float:
        z = max(0.0, math.log(max(self.p_value, 1e-12) / 0.05))
        return float(np.clip(0.35 * min(self.effect_hat / 0.08, 1.0)
                             + 0.30 * self.ablation_hat
                             + 0.25 * self.user_lb
                             + 0.10 * (1.0 - math.exp(-z)), 0.0, 1.0))


def wilson_lower(successes: int, n: int, z: float = 1.645) -> float:
    if n <= 0:
        return 0.0
    phat = successes / n
    denom = 1.0 + z * z / n
    center = phat + z * z / (2.0 * n)
    margin = z * math.sqrt(phat * (1.0 - phat) / n + z * z / (4.0 * n * n))
    return max(0.0, (center - margin) / denom)


def holm_adjust(pvals: Sequence[float]) -> List[float]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adjusted = [1.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * pvals[idx])
        running = max(running, val)
        adjusted[idx] = running
    return adjusted


def simulate_claim_observations(seed: int, n_users: int = 60,
                                effect_se: float = 0.014,
                                ablation_se: float = 0.08) -> List[ClaimObservation]:
    rng = np.random.default_rng(seed)
    obs: List[ClaimObservation] = []
    for c in CLAIMS:
        effect_hat = float(rng.normal(c.effect, effect_se))
        z = effect_hat / effect_se
        p = 0.5 * math.erfc(z / math.sqrt(2.0))
        ablation_hat = float(np.clip(rng.normal(c.ablation_ratio, ablation_se), 0.0, 1.0))
        successes = int(rng.binomial(n_users, c.user_pass))
        pass_hat = successes / n_users
        lb = wilson_lower(successes, n_users)
        obs.append(ClaimObservation(c.cid, effect_hat, p, ablation_hat, pass_hat, lb))
    adj = holm_adjust([o.p_value for o in obs])
    for o, pa in zip(obs, adj):
        o.p_holm = pa
    return obs


def classify_claims(obs: Sequence[ClaimObservation], mode: str) -> Set[str]:
    accepted: Set[str] = set()
    for o in obs:
        if mode == "narrative":
            ok = True
        elif mode == "uncorrected":
            ok = o.p_value < 0.05
        elif mode == "ablation_only":
            ok = o.effect_hat > 0.02 and o.ablation_hat > 0.35
        elif mode == "holm_ablation":
            ok = o.p_holm < 0.05 and o.effect_hat > 0.02 and o.ablation_hat > 0.35
        elif mode == "user_only":
            ok = o.user_lb > 0.50
        elif mode == "no_holm_full":
            ok = (o.p_value < 0.05 and o.effect_hat > 0.02
                  and o.ablation_hat > 0.35 and o.user_lb > 0.50)
        elif mode == "full":
            ok = (o.p_holm < 0.05 and o.effect_hat > 0.02
                  and o.ablation_hat > 0.35 and o.user_lb > 0.50)
        else:
            raise ValueError(mode)
        if ok:
            accepted.add(o.cid)
    return accepted


def claim_gate_metrics(seed_count: int = 200) -> Dict[str, Dict[str, float]]:
    modes = ["narrative", "uncorrected", "ablation_only", "holm_ablation",
             "no_holm_full", "full"]
    accum = {m: dict(tp=0.0, fp=0.0, accepted=0.0, fw=0.0, recall=0.0)
             for m in modes}
    n_supported = len(SUPPORTED_IDS)
    n_unsupported = len(CLAIMS) - n_supported
    for s in range(seed_count):
        obs = simulate_claim_observations(SEED + 1000 + s)
        truth_unsupported = set(CLAIM_BY_ID) - SUPPORTED_IDS
        for m in modes:
            acc = classify_claims(obs, m)
            tp = len(acc & SUPPORTED_IDS)
            fp = len(acc & truth_unsupported)
            accum[m]["tp"] += tp
            accum[m]["fp"] += fp
            accum[m]["accepted"] += len(acc)
            accum[m]["fw"] += 1.0 if fp > 0 else 0.0
            accum[m]["recall"] += tp / n_supported
    out: Dict[str, Dict[str, float]] = {}
    for m, a in accum.items():
        accepted = a["accepted"] / seed_count
        precision = a["tp"] / max(a["accepted"], 1e-9)
        recall = a["recall"] / seed_count
        fpr = (a["fp"] / seed_count) / n_unsupported
        fwer = a["fw"] / seed_count
        out[m] = dict(precision=precision, recall=recall, false_report_rate=fpr,
                      fwer=fwer, claimed=accepted,
                      supported=n_supported, unsupported=n_unsupported)
    return out


# ---------------------------------------------------------------------------
# 2. 用户共创：来源、知情同意、信任与群体配额聚合
# ---------------------------------------------------------------------------
GROUPS: Dict[str, Tuple[int, List[float]]] = {
    # 顺序: zero, cross, dynamic, usability, realtime, efficiency
    "industry": (7, [0.04, 0.06, 0.30, 0.30, 0.15, 0.15]),
    "research": (5, [0.55, 0.33, 0.07, 0.03, 0.01, 0.01]),
    "field":    (6, [0.03, 0.07, 0.32, 0.28, 0.15, 0.15]),
    "novice":   (6, [0.05, 0.05, 0.05, 0.55, 0.15, 0.15]),
}
# 学术合作者因代码/实验贡献获得高信任，若直接按信任加权会形成精英俘获
GROUP_TRUST_MULT = {"industry": 1.0, "research": 15.0, "field": 0.85, "novice": 0.65}
RESEARCHER_WEIGHTS = np.array([0.55, 0.33, 0.07, 0.03, 0.01, 0.01])


@dataclass
class CoCreator:
    uid: int
    group: str
    true_w: np.ndarray
    reported_w: np.ndarray
    trust: float


@dataclass
class CoCreationLedger:
    participants: List[CoCreator] = field(default_factory=list)

    @classmethod
    def sample(cls, seed: int) -> "CoCreationLedger":
        rng = np.random.default_rng(seed)
        people: List[CoCreator] = []
        uid = 0
        for g, (n, w) in GROUPS.items():
            base = np.array(w, dtype=float)
            for _ in range(n):
                noisy = base * np.exp(rng.normal(0.0, 0.45, len(base)))
                reported = noisy / noisy.sum()
                trust = float(np.clip(rng.lognormal(0.0, 0.35), 0.2, 4.0)
                              * GROUP_TRUST_MULT[g])
                people.append(CoCreator(uid, g, base.copy(), reported, trust))
                uid += 1
        return cls(people)

    def aggregate(self, mode: str, eta: float = 0.35) -> np.ndarray:
        if mode == "researcher_only":
            return RESEARCHER_WEIGHTS.copy()
        if mode == "mean_reported":
            return np.mean([u.reported_w for u in self.participants], axis=0)
        trusts = np.array([u.trust for u in self.participants])
        if mode == "trust_only":
            tw = trusts / trusts.sum()
            return sum(wi * u.reported_w for wi, u in zip(tw, self.participants))
        if mode == "quota_consensus":
            gsize: Dict[str, int] = {}
            for u in self.participants:
                gsize[u.group] = gsize.get(u.group, 0) + 1
            n_groups = len(gsize)
            tw = trusts / trusts.sum()
            weights = []
            for i, u in enumerate(self.participants):
                quota = 1.0 / (n_groups * gsize[u.group])
                weights.append((1.0 - eta) * quota + eta * tw[i])
            weights = np.array(weights) / np.sum(weights)
            return sum(wi * u.reported_w for wi, u in zip(weights, self.participants))
        raise ValueError(mode)

    def true_user_utilities(self, criterion_vec: np.ndarray,
                            accept_thresh: float = 0.75
                            ) -> Tuple[float, Dict[str, float], float, float]:
        vals = np.array([float(u.true_w @ criterion_vec) for u in self.participants])
        group_means: Dict[str, float] = {}
        for g in GROUPS:
            idx = [i for i, u in enumerate(self.participants) if u.group == g]
            group_means[g] = float(vals[idx].mean())
        gap = max(group_means.values()) - min(group_means.values())
        acceptance = float(np.mean(vals >= accept_thresh))
        return float(vals.mean()), group_means, float(gap), acceptance


# ---------------------------------------------------------------------------
# 3. 候选部署分支：均满足 S3 里程碑，但在性能-实时-成本上存在权衡
# ---------------------------------------------------------------------------
CANDIDATES: Dict[str, Dict[str, float]] = {
    "C_Default": dict(N=355.6, D=972.0, M=32.0, E=18.0),   # DFV-SR 路线图默认解
    "C_Lab":     dict(N=754.0, D=2016.0, M=62.0, E=32.0),  # 精度优先/高成本高延迟
    "C_Field":   dict(N=291.0, D=1022.0, M=41.0, E=15.0),  # 现场实时/动态优先
    "C_Novice":  dict(N=243.0, D=1053.0, M=48.0, E=16.0),  # 可用性优先/低延迟
}


def deploy_cost(x: Dict[str, float]) -> float:
    return (0.16 * (x["N"] - 128.0) + 0.12 * (x["D"] - 128.0)
            + 1.8 * (x["M"] - 12.0) + 2.4 * (x["E"] - 4.0))


def criterion_vector(x: Dict[str, float], extra_cost: float = 0.0,
                     laws: Dict[str, sr.FittedLaw] | None = None) -> np.ndarray:
    metrics = sr.metrics_at(x, laws) if laws is not None else sr.metrics_at(x)
    lat = sr.latency_mofe(x)
    cost = deploy_cost(x) + extra_cost
    return np.array([metrics[k] for k in METRIC_NAMES]
                    + [1.0 - lat / DEADLINE_MS, 1.0 - cost / 1000.0])


def candidate_table(laws: Dict[str, sr.FittedLaw]) -> Dict[str, Dict]:
    table: Dict[str, Dict] = {}
    target = STAGES[-1][2]
    for name, x in CANDIDATES.items():
        metrics = sr.metrics_at(x)
        ok = (all(metrics[m] >= target[m] for m in METRIC_NAMES)
              and sr.latency_mofe(x) <= DEADLINE_MS)
        table[name] = dict(
            x=x, metrics=metrics, latency=sr.latency_mofe(x),
            cost=deploy_cost(x), feasible=ok,
            crit_est=criterion_vector(x, laws=laws),
            crit_true=criterion_vector(x),
        )
    return table


def select_branch(wvec: np.ndarray, table: Dict[str, Dict],
                  extra_cost: float = 0.0) -> str:
    feasible = {k: v for k, v in table.items() if v["feasible"]}
    return max(feasible, key=lambda k: float(
        wvec @ (feasible[k]["crit_est"] - np.array([0, 0, 0, 0, 0, extra_cost / 1000.0]))
    ))


def proposal_coverage(seed: int) -> Tuple[float, float, float, float]:
    """返回 (researcher_only覆盖率, 共创配额覆盖率, 研究池任务族数, 共创池任务族数)。"""
    rng = np.random.default_rng(seed)
    n_families = 12
    proposals: List[Tuple[int, int]] = []
    uid_group: Dict[int, str] = {}
    group_fav = {"industry": [0, 1, 2], "research": [0, 1, 3, 4],
                 "field": [2, 5, 6], "novice": [7, 8, 9]}
    uid = 0
    for g, (n, _) in GROUPS.items():
        fav = group_fav[g]
        for _ in range(n):
            uid_group[uid] = g
            for _k in range(2):
                fam = int(rng.choice(fav)) if rng.random() < 0.75 else int(rng.integers(n_families))
                proposals.append((uid, fam))
            uid += 1
    researcher_pool = {0, 1, 2, 3}
    counts = np.zeros(n_families, dtype=int)
    for _, fam in proposals:
        counts[fam] += 1
    co_pool: Set[int] = set(np.argsort(-counts)[:4].tolist())
    for g in GROUPS:
        gcounts = np.zeros(n_families, dtype=int)
        for u, fam in proposals:
            if uid_group[u] == g:
                gcounts[fam] += 1
        if gcounts.sum() > 0:
            co_pool.add(int(np.argmax(gcounts)))
    n = len(proposals)
    cov_research = sum(1 for _, f in proposals if f in researcher_pool) / n
    cov_co = sum(1 for _, f in proposals if f in co_pool) / n
    return cov_research, cov_co, float(len(researcher_pool)), float(len(co_pool))


# ---------------------------------------------------------------------------
# 4. 主张门控路线图（用于论文创新点验证成本/精度评测）
# ---------------------------------------------------------------------------
def verify_overhead(verified_claims: Set[str] | None,
                    stages: Sequence[str]) -> float:
    if verified_claims is None:
        return 0.0
    extra_total = 0.0
    for sname in stages:
        req = STAGE_CLAIMS[sname]
        verified_here = [cid for cid in req if cid in verified_claims]
        extra = 5.0 + 4.0 * len(req) + 3.0 * (len(req) - len(verified_here))
        if not verified_here:
            extra += 18.0
        extra_total += extra
    return extra_total


def claimed_claims_for_stages(stages: Sequence[str]) -> Set[str]:
    out: Set[str] = set()
    for s in stages:
        out.update(STAGE_CLAIMS[s])
    return out


def run_roadmap(laws: Dict[str, sr.FittedLaw]) -> Dict:
    x = dict(sr.BASELINE)
    cost = 0.0
    stage_idx = 0
    step = 0
    while stage_idx < len(STAGES) and step < 320:
        step += 1
        sname, budget, targets = STAGES[stage_idx]
        metrics = sr.metrics_at(x, laws)
        if sr.milestone_met(metrics, targets, x):
            stage_idx += 1
            continue
        if cost > budget:
            break
        feasible = [(n, s, c) for n, s, c in sr.next_actions(x)
                    if sr.latency_mofe(s) <= DEADLINE_MS]
        if not feasible:
            break
        w = np.array([max(0.0, targets.get(m, 0.0) - metrics[m]) + 0.015
                      for m in METRIC_NAMES])

        def score(item):
            _, s, c = item
            newm = sr.metrics_at(s, laws)
            delta = np.array([newm[m] - metrics[m] for m in METRIC_NAMES])
            return float(w @ delta) / max(c, 1e-6)

        _, nx, inc = max(feasible, key=score)
        x = nx
        cost += inc
    return dict(x=x, cost=cost, stage_reached=stage_idx,
                reached_stages=[s[0] for s in STAGES[:stage_idx]])


# ---------------------------------------------------------------------------
# 5. 评测
# ---------------------------------------------------------------------------
def evaluate() -> None:
    np.random.seed(SEED)
    laws = sr.fit_scaling_laws(SEED + 1)
    table = candidate_table(laws)
    print("=" * 104)
    print("DFV-CC (Round 1): Co-Created Claim-gated DFV")
    print("=" * 104)
    print(f"seed={SEED} | claims={len(CLAIMS)} | users={sum(n for n,_ in GROUPS.values())} "
          f"| deadline={DEADLINE_MS}ms")

    # ---- [0] 候选部署分支 ----
    print("\n[0] Candidate deployment branches (all satisfy S3 targets & latency)")
    print(f"{'Branch':12s} {'Cost':>7s} {'Lat(ms)':>8s} {'Zero':>6s} {'Cross':>6s} {'Dyn':>6s} {'Usab':>6s} {'Feasible':>9s}")
    print("-" * 68)
    for name, info in table.items():
        m = info["metrics"]
        print(f"{name:12s} {info['cost']:7.1f} {info['latency']:8.2f} "
              f"{m['zero']:6.3f} {m['cross']:6.3f} {m['dynamic']:6.3f} {m['usability']:6.3f} "
              f"{str(info['feasible']):>9s}")

    # ---- [1] 主张验证与多重校正 ----
    cg = claim_gate_metrics(200)
    print("\n[1] Innovation-claim verification over 200 noisy experiment realizations")
    labels = {
        "narrative": "Narrative only (claim all)",
        "uncorrected": "p<0.05, no ablation/user",
        "ablation_only": "Effect+ablation, no Holm/user",
        "holm_ablation": "Holm+ablation (no blind user)",
        "no_holm_full": "Full gate w/o Holm",
        "full": "Claim gate (Holm+abl+user)",
    }
    hdr = f"{'Policy':34s} {'Prec':>6s} {'Recall':>7s} {'FPR':>6s} {'FWER':>6s} {'Claimed':>8s}"
    print(hdr)
    print("-" * len(hdr))
    for m in ["narrative", "uncorrected", "ablation_only", "holm_ablation",
              "no_holm_full", "full"]:
        r = cg[m]
        print(f"{labels[m]:34s} {r['precision']:6.3f} {r['recall']:7.3f} "
              f"{r['false_report_rate']:6.3f} {r['fwer']:6.3f} {r['claimed']:8.2f}")
    print(f"  Ground truth: {len(SUPPORTED_IDS)} supported, "
          f"{sum(c.truth=='technical' for c in CLAIMS)} technical (real but no user value), "
          f"{sum(c.truth=='confounded' for c in CLAIMS)} confounded, "
          f"{sum(c.truth=='null' for c in CLAIMS)} null")

    # ---- [2] 用户共创偏好聚合与部署分支选择 ----
    print("\n[2] Co-creation preference aggregation & branch selection (40 replications)")
    agg_modes = ["researcher_only", "mean_reported", "trust_only", "quota_consensus"]
    agg_labels = {
        "researcher_only": "Researcher-only weights",
        "mean_reported": "Mean of user reports",
        "trust_only": "Trust-weighted reports",
        "quota_consensus": "Quota+trust consensus",
    }
    agg_rows = {m: dict(util=0.0, worst=0.0, gap=0.0, accept=0.0, cost=0.0,
                        lat=0.0, branch_counts={}) for m in agg_modes}
    n_rep = 40
    for t in range(n_rep):
        ledger = CoCreationLedger.sample(SEED + 50 + t)
        for mode in agg_modes:
            wvec = ledger.aggregate(mode)
            chosen = select_branch(wvec, table)
            info = table[chosen]
            util, gm, gap, accept = ledger.true_user_utilities(info["crit_true"])
            r = agg_rows[mode]
            r["util"] += util / n_rep
            r["worst"] += min(gm.values()) / n_rep
            r["gap"] += gap / n_rep
            r["accept"] += accept / n_rep
            r["cost"] += info["cost"] / n_rep
            r["lat"] += info["latency"] / n_rep
            r["branch_counts"][chosen] = r["branch_counts"].get(chosen, 0) + 1 / n_rep
    hdr2 = (f"{'Aggregation':28s} {'ChosenBranch':22s} {'UserUtil':>9s} {'WorstGrp':>9s} "
            f"{'Gap':>7s} {'Accept':>7s} {'Cost':>7s} {'Lat':>7s}")
    print(hdr2)
    print("-" * len(hdr2))
    for m in agg_modes:
        r = agg_rows[m]
        modal = max(r["branch_counts"], key=r["branch_counts"].get)
        branch_str = f"{modal} ({r['branch_counts'][modal]*100:.0f}%)"
        print(f"{agg_labels[m]:28s} {branch_str:22s} {r['util']:9.4f} {r['worst']:9.4f} "
              f"{r['gap']:7.4f} {r['accept']:7.3f} {r['cost']:7.1f} {r['lat']:6.2f}ms")
    cov_r, cov_c, fam_r, fam_c = proposal_coverage(SEED + 9)
    print(f"  Co-created task-pool coverage: researcher-only={cov_r:.3f} "
          f"({fam_r:.0f} families) -> co-created quota={cov_c:.3f} ({fam_c:.0f} families)")

    # ---- [3] 主张门控 + 共创选择组合对照 ----
    print("\n[3] Claim-gated roadmap + co-created deployment (40 seeds, 12 claims/paper)")
    configs = [
        ("DFV-SR baseline", False, None),
        ("+ Claim gate", True, None),
        ("+ Co-creation selection", False, "quota_consensus"),
        ("DFV-CC Full", True, "quota_consensus"),
    ]
    claim_obs = [simulate_claim_observations(SEED + 300 + t) for t in range(40)]
    verified_sets = [classify_claims(o, "full") for o in claim_obs]
    exp_rows = []
    for label, gate, mode in configs:
        acc = dict(deploy=0.0, verify=0.0, total=0.0, stages=0.0,
                   util=0.0, worst=0.0, gap=0.0, prec=0.0, recall=0.0,
                   claims=0.0, lat=0.0)
        for t in range(40):
            ledger = CoCreationLedger.sample(SEED + 50 + t)
            verified = verified_sets[t] if gate else None
            stages = [s[0] for s in STAGES]
            vcost = verify_overhead(verified, stages)
            if mode:
                wvec = ledger.aggregate(mode)
                chosen = select_branch(wvec, table, extra_cost=vcost)
            else:
                chosen = "C_Default"
            info = table[chosen]
            crit = criterion_vector(CANDIDATES[chosen], extra_cost=vcost)
            util, gm, gap, _ = ledger.true_user_utilities(crit)
            claimed = claimed_claims_for_stages(stages)
            if gate:
                claimed = claimed & verified
            tp = len(claimed & SUPPORTED_IDS)
            prec = tp / len(claimed) if claimed else 1.0
            recall = tp / len(SUPPORTED_IDS)
            acc["deploy"] += info["cost"] / 40.0
            acc["verify"] += vcost / 40.0
            acc["total"] += (info["cost"] + vcost) / 40.0
            acc["stages"] += len(stages) / 40.0
            acc["util"] += util / 40.0
            acc["worst"] += min(gm.values()) / 40.0
            acc["gap"] += gap / 40.0
            acc["prec"] += prec / 40.0
            acc["recall"] += recall / 40.0
            acc["claims"] += len(claimed) / 40.0
            acc["lat"] += info["latency"] / 40.0
        exp_rows.append((label, acc))
    hdr3 = (f"{'Configuration':26s} {'Deploy':>7s} {'Verify':>7s} {'Total':>7s} {'Stages':>6s} "
            f"{'Lat':>7s} {'UserUtil':>9s} {'Worst':>7s} {'ClaimPrec':>10s} {'ClaimRec':>8s} {'Claims':>7s}")
    print(hdr3)
    print("-" * len(hdr3))
    for label, r in exp_rows:
        print(f"{label:26s} {r['deploy']:7.1f} {r['verify']:7.1f} {r['total']:7.1f} "
              f"{r['stages']:6.2f} {r['lat']:6.2f}ms {r['util']:9.4f} {r['worst']:7.4f} "
              f"{r['prec']:10.3f} {r['recall']:8.3f} {r['claims']:7.2f}")

    # ---- [4] 组件消融（在 40 seeds 上聚合）----
    print("\n[4] Component ablation (means over 40 seeds)")
    ablation = [
        ("Full DFV-CC", "full", "quota_consensus"),
        ("w/o Claim gate", "none", "quota_consensus"),
        ("w/o Blind user test", "holm_ablation", "quota_consensus"),
        ("w/o Multiplicity (Holm)", "no_holm_full", "quota_consensus"),
        ("w/o Ablation specificity", "user_only", "quota_consensus"),
        ("w/o Co-creation (research w)", "full", "researcher_only"),
        ("w/o Consensus weighting", "full", "trust_only"),
        ("w/o Branch selection (default)", "full", None),
    ]
    hdr4 = (f"{'Variant':30s} {'Chosen':12s} {'Deploy':>7s} {'Verify':>7s} {'Total':>7s} "
            f"{'UserUtil':>9s} {'Worst':>7s} {'Gap':>7s} {'ClaimPrec':>10s} {'FWER':>6s}")
    print(hdr4)
    print("-" * len(hdr4))
    for label, policy, mode in ablation:
        acc = dict(deploy=0.0, verify=0.0, total=0.0, util=0.0, worst=0.0,
                   gap=0.0, prec=0.0, fwer=0.0)
        chosen_counts: Dict[str, float] = {}
        for t in range(40):
            ledger = CoCreationLedger.sample(SEED + 50 + t)
            obs = claim_obs[t]
            if policy == "none":
                verified = None
            else:
                verified = classify_claims(obs, policy)
            stages = [s[0] for s in STAGES]
            vcost = verify_overhead(verified, stages)
            if mode:
                wvec = ledger.aggregate(mode)
                chosen = select_branch(wvec, table, extra_cost=vcost)
            else:
                chosen = "C_Default"
            chosen_counts[chosen] = chosen_counts.get(chosen, 0.0) + 1 / 40.0
            info = table[chosen]
            crit = criterion_vector(CANDIDATES[chosen], extra_cost=vcost)
            util, gm, gap, _ = ledger.true_user_utilities(crit)
            claimed = claimed_claims_for_stages(stages)
            if verified is not None:
                claimed = claimed & verified
            else:
                claimed = claimed_claims_for_stages(stages)
            tp = len(claimed & SUPPORTED_IDS)
            fp = len(claimed - SUPPORTED_IDS)
            # 无 claim gate 时所有主张都被写进论文，按 narrative 口径计精度
            if policy == "none":
                claimed = set(CLAIM_BY_ID)
                tp = len(claimed & SUPPORTED_IDS)
                fp = len(claimed - SUPPORTED_IDS)
            acc["deploy"] += info["cost"] / 40.0
            acc["verify"] += vcost / 40.0
            acc["total"] += (info["cost"] + vcost) / 40.0
            acc["util"] += util / 40.0
            acc["worst"] += min(gm.values()) / 40.0
            acc["gap"] += gap / 40.0
            acc["prec"] += (tp / len(claimed) if claimed else 1.0) / 40.0
            acc["fwer"] += (1.0 if fp > 0 else 0.0) / 40.0
        modal = max(chosen_counts, key=chosen_counts.get)
        print(f"{label:30s} {modal:12s} {acc['deploy']:7.1f} {acc['verify']:7.1f} "
              f"{acc['total']:7.1f} {acc['util']:9.4f} {acc['worst']:7.4f} "
              f"{acc['gap']:7.4f} {acc['prec']:10.3f} {acc['fwer']:6.3f}")

    # ---- [5] 盲测用户样本量标定 ----
    print("\n[5] Blind user-test sample size calibration (single realization / per-claim rates)")
    print(f"{'n_users':>8s} {'support_pass':>12s} {'technical_pass':>14s} "
          f"{'confounded_pass':>15s} {'null_pass':>9s}")
    print("-" * 64)
    for n in (20, 40, 60, 100):
        a = simulate_claim_observations(SEED + 777, n_users=n)
        vals = {}
        for cat in ("supported", "technical", "confounded", "null"):
            obs = [o for o, c in zip(a, CLAIMS) if c.truth == cat]
            vals[cat] = sum(o.user_lb > 0.50 for o in obs) / max(len(obs), 1)
        print(f"{n:8d} {vals['supported']:12.3f} {vals['technical']:14.3f} "
              f"{vals['confounded']:15.3f} {vals['null']:9.3f}")

    # ---- [6] 关键结论 ----
    full_claim = cg["full"]
    base_exp = exp_rows[0][1]
    co_exp = exp_rows[2][1]
    full_exp = exp_rows[3][1]
    rc = agg_rows["researcher_only"]
    qc = agg_rows["quota_consensus"]
    tc = agg_rows["trust_only"]
    print("\n[Key takeaways]")
    print(f"  - Claim gate precision {full_claim['precision']:.3f} vs narrative "
          f"{cg['narrative']['precision']:.3f}; recall {full_claim['recall']:.3f}; "
          f"FWER {full_claim['fwer']:.3f} <= 0.05")
    print(f"  - Co-creation consensus selects {max(qc['branch_counts'], key=qc['branch_counts'].get)}; "
          f"user utility {qc['util']:.4f} vs researcher-only {rc['util']:.4f} "
          f"(worst group {qc['worst']:.4f} vs {rc['worst']:.4f})")
    print(f"  - Trust-only aggregator utility {tc['util']:.4f}, worst {tc['worst']:.4f}; "
          f"task-pool coverage {cov_r:.3f} -> {cov_c:.3f}")
    print(f"  - DFV-CC total cost {full_exp['total']:.1f} (verify {full_exp['verify']:.1f}) "
          f"vs DFV-SR {base_exp['total']:.1f}; claims precision "
          f"{base_exp['prec']:.3f} -> {full_exp['prec']:.3f}; "
          f"user utility {base_exp['util']:.4f} -> {full_exp['util']:.4f}")


if __name__ == "__main__":
    evaluate()
