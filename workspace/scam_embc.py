"""SCAM-EMBC: 可扩展材料选型与块策略图（合成自检 + 规模扫描）。

纯标准库实现，可直接 `python scam_embc.py` 运行。
"""
from __future__ import annotations

import itertools
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

CHUNK_TYPES = ["approach", "grasp", "carry", "place", "handoff", "navigate"]
AFFECTS = ["calm", "anxious", "excited", "fatigued"]
MARGIN_BOOST = {"calm": 0.05, "anxious": 0.18, "excited": 0.08, "fatigued": 0.12}
SPEED_CAP = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: Set[str]
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other_name: str) -> float:
        return self.switch_cost.get(other_name, 0.5)

    def covers(self, ctype: str) -> bool:
        return ctype in self.applies_to or "any" in self.applies_to


def margin_of(m: Material, state: Dict[str, float]) -> float:
    pen = (
        0.1 * state.get("slope_deg", 0.0) / 30.0
        + 0.1 * state.get("roughness", 0.1)
        + 0.05 * state.get("arm_reach", 0.0)
        + 0.04 * state.get("speed_norm", 0.5)
        + 0.1 * m.risk
    )
    return max(0.0, min(1.0, 0.95 - pen))


def base_materials() -> List[Material]:
    return [
        Material("soft_gripper", "gripper", 0.4, 0.2, True,
                 {"grasp", "handoff", "place"},
                 {"hard_gripper": 0.8, "magnetic_gripper": 0.6}),
        Material("hard_gripper", "gripper", 0.6, 0.4, True,
                 {"grasp", "carry", "place"},
                 {"soft_gripper": 0.8, "magnetic_gripper": 0.5}),
        Material("magnetic_gripper", "gripper", 0.3, 0.3, False,
                 {"carry", "place"},
                 {"soft_gripper": 0.6, "hard_gripper": 0.5}),
        Material("low_impedance", "impedance", 0.3, 0.2, True,
                 {"approach", "grasp", "handoff", "place"}),
        Material("high_impedance", "impedance", 0.5, 0.3, True, {"carry"}),
        Material("wheel", "locomotion", 0.2, 0.1, True, {"navigate", "carry"}),
        Material("leg", "locomotion", 0.7, 0.3, True, {"navigate", "carry"}),
    ]


def synth_library(n: int, seed: int = 7) -> List[Material]:
    """生成 n 个材料：基础集 + 占优副本 + 随机 Pareto 候选。"""
    rng = random.Random(seed)
    mats = base_materials()
    base_fto = [m for m in mats if m.fto]
    names = [m.name for m in mats]
    dom_src: Dict[str, str] = {}
    while len(mats) < n:
        i = len(mats)
        name = f"syn_{i}"
        names.append(name)
        if i % 5 < 3:
            src = rng.choice(base_fto)
            dom_src[name] = src.name
            mats.append(Material(
                name, src.kind,
                energy=src.energy * rng.uniform(1.05, 1.35),
                risk=min(1.0, src.risk * rng.uniform(1.05, 1.35)),
                fto=True,
                applies_to=set(src.applies_to),
            ))
        else:
            ct = rng.sample(CHUNK_TYPES, rng.randint(1, 3))
            if rng.random() < 0.3:
                ct.append("any")
            mats.append(Material(
                name, rng.choice(["gripper", "impedance", "locomotion"]),
                energy=rng.uniform(0.15, 0.85),
                risk=rng.uniform(0.05, 0.5),
                fto=True,
                applies_to=set(ct),
            ))
    by_name = {m.name: m for m in mats}
    for m in mats:
        for nname in names:
            if nname == m.name:
                continue
            if nname not in m.switch_cost:
                m.switch_cost[nname] = rng.uniform(0.2, 0.8)
    # 让占优副本在出/入开关成本上均不优于其源材料
    for copy_name, src_name in dom_src.items():
        copy = by_name[copy_name]
        src = by_name[src_name]
        for nname in names:
            if nname == copy_name:
                continue
            copy.switch_cost[nname] = max(
                copy.switch_cost[nname], src.switch_cost_to(nname) * 1.05)
            other = by_name[nname]
            other.switch_cost[copy_name] = max(
                other.switch_cost_to(copy_name),
                other.switch_cost_to(src_name) * 1.05)
    return list(by_name.values())


def dominates(a: Material, b: Material, lib: List[Material]) -> bool:
    if not a.fto or not b.fto or a.name == b.name:
        return False
    if not (b.applies_to <= a.applies_to):
        return False
    if a.energy > b.energy + 1e-12 or a.risk > b.risk + 1e-12:
        return False
    for p in lib:
        if p.name in (a.name, b.name):
            continue
        if a.switch_cost_to(p.name) > b.switch_cost_to(p.name) + 1e-12:
            return False
        if p.switch_cost_to(a.name) > p.switch_cost_to(b.name) + 1e-12:
            return False
    return True


def prune_dominated(lib: List[Material]) -> Tuple[List[Material], Dict[str, str]]:
    fto = [m for m in lib if m.fto]
    kept: List[Material] = []
    dom_by: Dict[str, str] = {}
    for b in fto:
        found = None
        for a in fto:
            if dominates(a, b, lib):
                found = a
                break
        if found is not None:
            dom_by[b.name] = found.name
        else:
            kept.append(b)
    return kept, dom_by


class EagerSelector:
    """扁平扫描基线：O(|M_ct|) 每次选材。"""

    def __init__(self, lib: List[Material], le=1.0, lr=2.0, ls=0.5):
        self.lib = lib
        self.le, self.lr, self.ls = le, lr, ls
        self.evals = 0

    def cost(self, m: Material, state, prev: Optional[Material]) -> float:
        marg = margin_of(m, state)
        sw = (0.0 if prev is None or prev.name == m.name
              else prev.switch_cost_to(m.name))
        return self.le * m.energy + self.lr * m.risk * (1.0 - marg) + self.ls * sw

    def select(self, ctype: str, state, req: float,
               prev: Optional[Material]) -> Tuple[Optional[Material], float]:
        best, best_c = None, float("inf")
        for m in self.lib:
            if not m.fto or not m.covers(ctype):
                continue
            self.evals += 1
            if state.get("battery", 1.0) <= 0.1:
                continue
            if margin_of(m, state) < req:
                continue
            c = self.cost(m, state, prev)
            if c < best_c:
                best, best_c = m, c
        return best, best_c


class IndexedLazySelector:
    """按块类型分桶 + 支配剪枝 + 下界堆惰性求值。"""

    def __init__(self, pruned: List[Material], le=1.0, lr=2.0, ls=0.5):
        self.le, self.lr, self.ls = le, lr, ls
        self.index: Dict[str, List[Material]] = {ct: [] for ct in CHUNK_TYPES}
        for m in pruned:
            for ct in CHUNK_TYPES:
                if m.covers(ct):
                    self.index[ct].append(m)
        self.evals = 0
        self.pops = 0

    def cost(self, m: Material, state, prev: Optional[Material]) -> float:
        marg = margin_of(m, state)
        sw = (0.0 if prev is None or prev.name == m.name
              else prev.switch_cost_to(m.name))
        return self.le * m.energy + self.lr * m.risk * (1.0 - marg) + self.ls * sw

    def select(self, ctype: str, state, req: float,
               prev: Optional[Material]) -> Tuple[Optional[Material], float]:
        if state.get("battery", 1.0) <= 0.1:
            return None, float("inf")
        heap: List[Tuple[float, str, Material]] = []
        for m in self.index[ctype]:
            sw = (0.0 if prev is None or prev.name == m.name
              else prev.switch_cost_to(m.name))
            lb = self.le * m.energy + self.ls * sw
            heap.append((lb, m.name, m))
        heap.sort(key=lambda x: (x[0], x[1]))
        best, best_c = None, float("inf")
        for lb, _, m in heap:
            if lb > best_c + 1e-12:
                break
            if self.le != 0.0:  # 仍按实际成本下界停止
                pass
            if best is not None and lb >= best_c - 1e-12:
                break
            self.pops += 1
            self.evals += 1
            if margin_of(m, state) < req:
                continue
            c = self.cost(m, state, prev)
            if c < best_c:
                best, best_c = m, c
        return best, best_c


def cell_covered(m: Material, ctype: str, affect: str) -> bool:
    if not m.fto or not m.covers(ctype):
        return False
    state = {"slope_deg": 10.0, "roughness": 0.2, "arm_reach": 0.2,
             "speed_norm": 0.4, "battery": 0.9}
    return margin_of(m, state) >= 0.30 + MARGIN_BOOST[affect]


def portfolio_utility(subset: List[Material]) -> float:
    cov = set()
    for m in subset:
        for ct in CHUNK_TYPES:
            for aff in AFFECTS:
                if cell_covered(m, ct, aff):
                    cov.add((ct, aff))
    return float(len(cov))


def greedy_portfolio(lib: List[Material], budget: int) -> Tuple[List[Material], float, List[float]]:
    pool = [m for m in lib if m.fto]
    chosen: List[Material] = []
    gains: List[float] = []
    for _ in range(budget):
        best, best_gain = None, -1.0
        cur = portfolio_utility(chosen)
        for m in pool:
            if m in chosen:
                continue
            g = portfolio_utility(chosen + [m]) - cur
            if g > best_gain:
                best, best_gain = m, g
        if best is None or best_gain <= 0:
            break
        chosen.append(best)
        gains.append(best_gain)
    return chosen, portfolio_utility(chosen), gains


def brute_portfolio(lib: List[Material], budget: int) -> Tuple[float, Tuple[str, ...]]:
    pool = [m for m in lib if m.fto]
    best_u, best_s = -1.0, ()
    for k in range(1, budget + 1):
        for comb in itertools.combinations(pool, k):
            u = portfolio_utility(list(comb))
            if u > best_u:
                best_u, best_s = u, tuple(m.name for m in comb)
    return best_u, best_s


def random_state(rng: random.Random) -> Dict[str, float]:
    return {
        "slope_deg": rng.uniform(0, 25),
        "roughness": rng.uniform(0.0, 0.5),
        "arm_reach": rng.uniform(0.0, 0.5),
        "speed_norm": rng.uniform(0.0, 0.9),
        "battery": rng.uniform(0.2, 1.0),
    }


def run_benchmark() -> None:
    print("=" * 74)
    print("[1] 支配剪枝正确性与规模扫描（200 次随机选材查询/规模）")
    rng = random.Random(11)
    queries = []
    for _ in range(200):
        queries.append((
            rng.choice(CHUNK_TYPES),
            random_state(rng),
            0.30 + MARGIN_BOOST[rng.choice(AFFECTS)],
        ))

    header = f"{'N':>5} {'|P|':>6} {'eager_ev':>9} {'lazy_ev':>8} {'speedup':>8} {'eager_ms':>9} {'lazy_ms':>8} {'cost_ok':>8}"
    print(header)
    for n in (7, 40, 150, 400, 800):
        lib = synth_library(n)
        t0 = time.perf_counter()
        pruned, dom = prune_dominated(lib)
        prune_ms = (time.perf_counter() - t0) * 1000.0
        eager = EagerSelector(lib)
        lazy = IndexedLazySelector(pruned)

        ok = True
        prev = None
        t0 = time.perf_counter()
        eager_res = []
        for ct, st, req in queries:
            m, c = eager.select(ct, st, req, prev)
            eager_res.append((m.name if m else None, c))
        eager_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        lazy_res = []
        for ct, st, req in queries:
            m, c = lazy.select(ct, st, req, prev)
            lazy_res.append((m.name if m else None, c))
        lazy_ms = (time.perf_counter() - t0) * 1000.0

        for (en, ec), (_, lc) in zip(eager_res, lazy_res):
            if abs(ec - lc) > 1e-9:
                ok = False
        print(f"{n:>5} {len(pruned):>6} {eager.evals/len(queries):>9.1f} "
              f"{lazy.evals/len(queries):>8.1f} {eager.evals/max(1,lazy.evals):>8.1f}x "
              f"{eager_ms:>9.2f} {lazy_ms:>8.2f} {str(ok):>8}  (prune {prune_ms:.1f}ms)")

    print()
    print("=" * 74)
    print("[2] 子模材料组合（预算 B=3）：贪心 vs 暴力最优 vs 随机")
    base = base_materials()
    chosen, u, gains = greedy_portfolio(base, 3)
    opt_u, opt_s = brute_portfolio(base, 3)
    rng = random.Random(3)
    fto = [m for m in base if m.fto]
    rnd_scores = []
    for _ in range(500):
        sub = rng.sample(fto, 3)
        rnd_scores.append(portfolio_utility(sub))
    print(f"  greedy set={[m.name for m in chosen]} utility={u:.0f} marginal_gains={gains}")
    print(f"  brute optimum={opt_u:.0f} set={opt_s} ratio={u/opt_u:.3f}")
    print(f"  random mean={sum(rnd_scores)/len(rnd_scores):.3f}")

    print()
    print("=" * 74)
    print("[3] 块参数检索规模扫描：扁平扫描 vs 类型×人像分桶")
    print(f"{'N_chunks':>9} {'flat_probes/task':>17} {'bucketed/task':>14} {'reduction':>10}")
    for n_chunks in (10, 50, 200, 800):
        bank = [(f"c{i}", CHUNK_TYPES[i % len(CHUNK_TYPES)], AFFECTS[i % len(AFFECTS)])
                for i in range(n_chunks)]
        buckets: Dict[Tuple[str, str], List[int]] = {}
        for idx, (_, ct, aff) in enumerate(bank):
            buckets.setdefault((ct, aff), []).append(idx)
        task = [(CHUNK_TYPES[i % len(CHUNK_TYPES)], AFFECTS[i % len(AFFECTS)])
                for i in range(6)]
        flat = sum(len(bank) for _ in task)
        bucketed = sum(len(buckets.get(k, [])) for k in task)
        print(f"{n_chunks:>9} {flat:>17} {bucketed:>14} {flat/max(1,bucketed):>9.1f}x")

    print()
    print("=" * 74)
    print("[4] 端到端回放：新增材料库 -> 剪枝 -> 组合 -> 选材（与上轮块序列一致）")
    lib = synth_library(150, seed=5)
    pruned, dom = prune_dominated(lib)
    chosen, u, _ = greedy_portfolio(lib, 3)
    sel = IndexedLazySelector(pruned)
    state = {"slope_deg": 8.0, "roughness": 0.2, "arm_reach": 0.2,
             "speed_norm": 0.4, "battery": 0.9}
    seq = [("approach", "calm", None),
           ("grasp", "anxious", None),
           ("carry", "anxious", None),
           ("place", "calm", None),
           ("handoff", "anxious", None)]
    prev = None
    sw = 0
    names = []
    for ct, aff, _ in seq:
        req = 0.30 + MARGIN_BOOST[aff]
        m, c = sel.select(ct, state, req, prev)
        if m is None:
            print(f"  {ct:<9s} -> NO_MATERIAL")
            continue
        names.append(m.name)
        prev = m
        print(f"  {ct:<9s} aff={aff:<8s} -> {m.name:<14s} cost={c:.3f}")
    for i in range(1, len(names)):
        if names[i] != names[i - 1]:
            sw += 1
    print(f"  pruned={len(pruned)}/{len(lib)}  portfolio={[m.name for m in chosen]} "
          f"coverage={u:.0f}/24 switches={sw}")


if __name__ == "__main__":
    run_benchmark()
