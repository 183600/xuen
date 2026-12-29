from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple, Optional
import numpy as np

FACETS = ("target", "destination", "fragile", "constraint", "history", "affect")
CRITICAL_FACETS = {"target", "destination", "fragile"}


# ==================== 1. 上下文条目与子模选择 ====================

@dataclass
class ContextItem:
    cid: str
    kind: str                 # instruction/constraint/affect/observation/history/dialog
    tokens: int
    relevance: float          # 与当前决策的相关度 r_i
    cover: Set[str]           # 覆盖的语义 facet
    critical: bool = False
    stamp: int = 0            # 上下文版本戳
    age_s: float = 0.0


def greedy_context_select(items: List[ContextItem], budget: int,
                          weights: Dict[str, float]) -> Tuple[List[ContextItem], Dict[str, float], int]:
    """子模覆盖贪心：在 token 预算内最大化 U(S)=Σ_f w_f max_i r_i·[f∈cover_i]。"""
    selected: List[ContextItem] = []
    covered: Dict[str, float] = {}
    remaining = list(range(len(items)))
    used = 0
    while True:
        best, best_score = None, -1.0
        for i in remaining:
            it = items[i]
            if used + it.tokens > budget:
                continue
            gain = 0.0
            for f in it.cover:
                if it.relevance > covered.get(f, 0.0):
                    gain += weights.get(f, 1.0) * (it.relevance - covered.get(f, 0.0))
            if it.critical:
                gain += 1.5 * sum(1 for f in it.cover
                                  if f in CRITICAL_FACETS and covered.get(f, 0.0) < 0.8)
            score = gain / max(1, it.tokens)
            if score > best_score:
                best_score, best = score, i
        if best is None:
            break
        it = items[best]
        selected.append(it)
        used += it.tokens
        for f in it.cover:
            covered[f] = max(covered.get(f, 0.0), it.relevance)
        remaining.remove(best)
    return selected, covered, used


def understanding(cov: Dict[str, float], weights: Dict[str, float]) -> Tuple[float, int]:
    total = sum(weights[f] for f in FACETS)
    got = sum(weights[f] * min(1.0, cov.get(f, 0.0)) for f in FACETS)
    miss_crit = sum(1 for f in CRITICAL_FACETS if cov.get(f, 0.0) < 0.6)
    return max(0.0, got / total - 0.35 * miss_crit), miss_crit


# ==================== 2. 推理延迟模型 ====================

@dataclass
class Tier:
    name: str
    base_ms: float
    prefill_ms_per_tok: float
    decode_ms_per_tok: float
    quality: float
    jitter_cv: float


TIERS = {
    "small":  Tier("small",  35.0, 0.015, 0.30, 0.74, 0.18),
    "medium": Tier("medium", 110.0, 0.045, 0.80, 0.89, 0.15),
    "large":  Tier("large",  280.0, 0.110, 1.80, 0.97, 0.12),
}
Z = {0.5: 0.0, 0.9: 1.28, 0.95: 1.645, 0.99: 2.33}


def predict_latency_ms(tier: Tier, ctx_tokens: int, out_tokens: int = 40,
                       q: float = 0.95, cache_hit: float = 0.0) -> float:
    prefill = tier.prefill_ms_per_tok * ctx_tokens * (1.0 - 0.65 * cache_hit)
    mean = tier.base_ms + prefill + tier.decode_ms_per_tok * out_tokens
    return mean * (1.0 + tier.jitter_cv * Z[q])


# ==================== 3. 上下文-延迟联合规划 ====================

BUDGETS = [250, 400, 600, 900, 1300, 2000, 4000]
ASK_COST_MS = 320.0     # 提问推理 + 人响应 + 通信 p95


def _pack(sel, cov, used, tier, lat, total, deadline_ms, ambiguous, ask,
          weights, miss_crit=None) -> dict:
    u, mc = understanding(cov, weights)
    if miss_crit is None:
        miss_crit = mc
    return {"feasible": True, "tier": tier.name, "tokens": used,
            "latency_ms": round(lat, 1), "total_ms": round(total, 1),
            "util": round(u, 3), "miss_crit": miss_crit, "ask": ask,
            "within_deadline": total <= deadline_ms, "hold": False,
            "selected": sel, "cov": cov, "tier_quality": tier.quality}


def plan_inference(task: dict, deadline_ms: float, strategy: str,
                   cache_hit: float = 0.55) -> dict:
    items, weights = task["items"], task["weights"]
    ambiguous = task["ambiguous"]
    full_tokens = sum(it.tokens for it in items)

    if strategy == "full_large":
        cov: Dict[str, float] = {}
        for it in items:
            for f in it.cover:
                cov[f] = max(cov.get(f, 0.0), it.relevance)
        tier = TIERS["large"]
        lat = predict_latency_ms(tier, full_tokens, 40, 0.95, 0.0)
        total = lat + (ASK_COST_MS if ambiguous else 0.0)
        return _pack(items, cov, full_tokens, tier, lat, total,
                     deadline_ms, ambiguous, ask=ambiguous, weights=weights)

    if strategy in ("small_fixed", "medium_fixed"):
        budget = 450 if strategy == "small_fixed" else 850
        tier = TIERS["small"] if strategy == "small_fixed" else TIERS["medium"]
        sel, cov, used = greedy_context_select(items, budget, weights)
        lat = predict_latency_ms(tier, used, 40, 0.95, 0.0)
        total = lat + (ASK_COST_MS if ambiguous else 0.0)
        return _pack(sel, cov, used, tier, lat, total,
                     deadline_ms, ambiguous, ask=ambiguous, weights=weights)

    # ours: 联合搜索 (tier, budget)，把延迟硬约束、缓存、歧义 ASK 计入
    best, best_val = None, -1.0
    for tier_name in ("small", "medium", "large"):
        tier = TIERS[tier_name]
        for budget in BUDGETS:
            if budget > full_tokens + 50:
                continue
            sel, cov, used = greedy_context_select(items, budget, weights)
            if not sel:
                continue
            u, miss_crit = understanding(cov, weights)
            lat = predict_latency_ms(tier, used, 40, 0.95, cache_hit)
            ask = ambiguous
            total = lat + (ASK_COST_MS if ask else 0.0)
            if total > deadline_ms:
                continue
            val = tier.quality * u
            val -= 1e-4 * total + 1e-6 * used
            if val > best_val:
                best_val = val
                best = _pack(sel, cov, used, tier, lat, total, deadline_ms,
                             ambiguous, ask=ask, weights=weights,
                             miss_crit=miss_crit)
    if best is None:
        return {"feasible": False, "tier": "hold", "tokens": 0, "latency_ms": 0.0,
                "total_ms": 0.0, "util": 0.0, "miss_crit": 3, "ask": False,
                "within_deadline": True, "hold": True, "selected": [],
                "tier_quality": 0.0}
    return best


# ==================== 3.5 推测式块规划 + 版本戳验证 ====================

@dataclass
class DraftPlan:
    chunk: str
    version: int
    latency_ms: float
    accepted: bool = False


class SpeculativeExecutor:
    """小模型起草下一块，验证/执行前检查上下文版本戳；过期草稿一律取消。"""

    def __init__(self, draft_tier: str = "small", verify_tier: str = "medium"):
        self.draft_tier = TIERS[draft_tier]
        self.verify_tier = TIERS[verify_tier]

    def draft(self, chunk: str, version: int, ctx_tokens: int) -> DraftPlan:
        lat = predict_latency_ms(self.draft_tier, ctx_tokens, 30, 0.9, 0.4)
        return DraftPlan(chunk, version, round(lat, 1))

    def verify(self, draft: DraftPlan, current_version: int,
               ctx_tokens: int, remaining_ms: float) -> dict:
        if draft.version != current_version:
            return {"status": "CANCEL_STALE", "committed": False,
                    "reason": "context_version_changed"}
        ver_lat = predict_latency_ms(self.verify_tier, ctx_tokens, 20, 0.95, 0.5)
        if ver_lat > remaining_ms:
            return {"status": "HOLD_DEADLINE", "committed": False,
                    "reason": "verifier_exceeds_deadline"}
        return {"status": "COMMIT", "committed": True,
                "verify_ms": round(ver_lat, 1)}


# ==================== 4. 场景生成与蒙特卡洛评测 ====================

def make_task(rng, idx: int, ambiguous: bool, n_noise: int = 26) -> dict:
    items = [
        ContextItem(f"ins{idx}", "instruction", int(rng.integers(60, 120)), 1.0,
                    {"target", "destination"}, True, stamp=idx),
        ContextItem(f"frag{idx}", "constraint", int(rng.integers(25, 60)), 1.0,
                    {"fragile"}, True, stamp=idx),
        ContextItem(f"cons{idx}", "constraint", int(rng.integers(25, 55)), 0.9,
                    {"constraint"}, False, stamp=idx),
        ContextItem(f"aff{idx}", "affect", int(rng.integers(20, 40)), 0.8,
                    {"affect"}, False, stamp=idx),
    ]
    for k in range(n_noise):
        kind = str(rng.choice(["observation", "history", "object", "dialog"]))
        cover = set()
        if rng.random() < 0.25:
            cover.add(str(rng.choice(FACETS)))
        items.append(ContextItem(
            f"{kind}{idx}_{k}", kind, int(rng.integers(30, 200)),
            float(rng.uniform(0.05, 0.45)), cover, False, stamp=idx))
    if ambiguous:
        items.append(ContextItem(f"amb{idx}", "dialog", int(rng.integers(30, 70)),
                                 0.7, {"target"}, False, stamp=idx))
    weights = {f: float(rng.uniform(0.6, 1.4)) for f in FACETS}
    return {"items": items, "weights": weights, "ambiguous": ambiguous, "idx": idx}


def eval_strategies(n_episodes: int = 400, seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    strategies = ["full_large", "small_fixed", "medium_fixed", "ours"]
    stats = {s: {"success": 0, "deadline_miss": 0, "ask_ok": 0, "ask_total": 0,
                 "stale": 0, "tokens": [], "latency": [], "hold": 0}
             for s in strategies}
    for ep in range(n_episodes):
        ambiguous = bool(rng.random() < 0.25)
        task = make_task(rng, ep, ambiguous)
        deadline = float(rng.uniform(350, 900))
        for s in strategies:
            plan = plan_inference(task, deadline, s)
            st = stats[s]
            st["tokens"].append(plan["tokens"])
            st["latency"].append(plan["total_ms"])
            if plan.get("hold"):
                st["hold"] += 1
                if ambiguous:
                    st["ask_total"] += 1
                continue
            miss_dl = plan["total_ms"] > deadline
            if miss_dl:
                st["deadline_miss"] += 1
            if ambiguous:
                st["ask_total"] += 1
                if plan.get("ask") and not miss_dl:
                    st["ask_ok"] += 1
            lat = plan["latency_ms"]
            p_change = 1.0 - math.exp(-lat / 900.0)
            changed = rng.random() < p_change
            stale_action = False
            if changed and s != "ours":
                stale_action = True
                st["stale"] += 1
            u = plan["util"]
            miss_crit = plan["miss_crit"]
            prob = plan["tier_quality"] * (0.55 + 0.45 * u)
            if miss_crit:
                prob *= 0.4
            if ambiguous and not plan.get("ask"):
                prob *= 0.4
            if stale_action:
                prob *= 0.55
            success = (not miss_dl) and (rng.random() < prob)
            if success:
                st["success"] += 1
    out = {}
    for s in strategies:
        st = stats[s]
        n = n_episodes
        out[s] = {
            "success_rate": round(st["success"] / n, 3),
            "deadline_miss_rate": round(st["deadline_miss"] / n, 3),
            "stale_rate": round(st["stale"] / n, 3),
            "ask_recall": round(st["ask_ok"] / max(1, st["ask_total"]), 3),
            "avg_tokens": round(float(np.mean(st["tokens"])), 0),
            "avg_latency_ms": round(float(np.mean(st["latency"])), 1),
            "hold_rate": round(st["hold"] / n, 3),
        }
    return out


# ==================== 5. 演示与自检 ====================

def demo():
    rng = np.random.default_rng(0)
    print("=" * 72)
    print("[Demo 1] 上下文选择：完整上下文 vs 子模预算选择")
    task = make_task(rng, 0, ambiguous=False)
    full_tokens = sum(it.tokens for it in task["items"])
    sel, cov, used = greedy_context_select(task["items"], 600, task["weights"])
    u, mc = understanding(cov, task["weights"])
    print(f"  full={full_tokens} tokens; greedy={used} tokens ({used/full_tokens:.0%})")
    print(f"  selected kinds={sorted({it.kind for it in sel})}, "
          f"understanding={u:.3f}, miss_critical={mc}")

    print("=" * 72)
    print("[Demo 2] 推理延迟与截止时间：不同 deadline 下的 (tier, budget, tokens)")
    task2 = make_task(rng, 1, ambiguous=False)
    for dl in (350, 500, 750, 1200):
        p = plan_inference(task2, dl, "ours")
        print(f"  deadline={dl:4d}ms -> tier={p['tier']:<6s} tokens={p['tokens']:<5d} "
              f"p95={p['total_ms']:6.1f}ms util={p['util']:.3f} feasible={p['feasible']}")

    print("=" * 72)
    print("[Demo 3] 歧义任务：ASK 是否在 deadline 内可行")
    task3 = make_task(rng, 2, ambiguous=True)
    for dl in (400, 700):
        p = plan_inference(task3, dl, "ours")
        print(f"  deadline={dl}ms -> feasible={p['feasible']} ask={p.get('ask')} "
              f"total={p['total_ms']}ms hold={p.get('hold')}")

    print("=" * 72)
    print("[Demo 4] 推测式块规划：版本戳检测过期草稿")
    ex = SpeculativeExecutor()
    d = ex.draft("grasp_chunk", version=3, ctx_tokens=600)
    print(f"  draft={d.chunk} version={d.version} draft_latency={d.latency_ms}ms")
    print(f"  no-change verify -> {ex.verify(d, current_version=3, ctx_tokens=600, remaining_ms=200)}")
    print(f"  changed   verify -> {ex.verify(d, current_version=4, ctx_tokens=600, remaining_ms=200)}")

    print("=" * 72)
    print("[Demo 5] 400 回合蒙特卡洛对比")
    res = eval_strategies(400, 7)
    for s, m in res.items():
        print(f"  {s:<13s} success={m['success_rate']:.3f} "
              f"deadline_miss={m['deadline_miss_rate']:.3f} "
              f"stale={m['stale_rate']:.3f} ask_recall={m['ask_recall']:.3f} "
              f"tokens={m['avg_tokens']:.0f} latency={m['avg_latency_ms']:.0f}ms "
              f"hold={m['hold_rate']:.3f}")
    print("=" * 72)


if __name__ == "__main__":
    demo()
