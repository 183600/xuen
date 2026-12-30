from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any, FrozenSet
import itertools
import math
import numpy as np

# ============================================================
# 1. 轻量化结构 I：最小 DFA + 因果序列屏障（不依赖时钟同步）
# ============================================================

@dataclass(frozen=True)
class Event:
    src: int
    seq: int
    kind: str
    ts_recv: float = 0.0


def minimize_dfa(states: List[str], start: str, accepts: set, milestones: set,
                 transitions: Dict[Tuple[str, str], str]) -> Dict[str, Any]:
    """Hopcroft 风格迭代细化；同时删除不可达状态，压缩块模板状态数。"""
    out_edges: Dict[str, Dict[str, str]] = {s: {} for s in states}
    for (s, e), t in transitions.items():
        out_edges.setdefault(s, {})[e] = t
    reachable = {start}
    frontier = [start]
    while frontier:
        s = frontier.pop()
        for e, t in out_edges.get(s, {}).items():
            if t not in reachable:
                reachable.add(t)
                frontier.append(t)
    R = [s for s in states if s in reachable]
    part = [set(R) & accepts, set(R) - accepts]
    part = [p for p in part if p]
    changed = True
    while changed:
        changed = False
        new_part: List[set] = []
        for block in part:
            groups: Dict[tuple, set] = {}
            for s in block:
                sig = tuple(sorted((e, next(i for i, b in enumerate(part) if t in b))
                                   for e, t in out_edges.get(s, {}).items()))
                groups.setdefault(sig, set()).add(s)
            if len(groups) > 1:
                changed = True
            new_part.extend(groups.values())
        part = new_part
    state_to_block = {s: i for i, b in enumerate(part) for s in b}
    min_trans: Dict[Tuple[int, str], int] = {}
    for s in R:
        bs = state_to_block[s]
        for e, t in out_edges.get(s, {}).items():
            min_trans[(bs, e)] = state_to_block[t]
    min_accepts = {state_to_block[s] for s in accepts if s in state_to_block}
    min_milestones = {state_to_block[s] for s in milestones if s in state_to_block}
    return {
        "n_states_raw": len(states),
        "n_states_reachable": len(R),
        "n_states_min": len(part),
        "start": state_to_block[start],
        "accepts": min_accepts,
        "milestones": min_milestones,
        "transitions": min_trans,
    }


class CausalBarrier:
    """按 (src, seq) 连续栅栏提交事件；不依赖跨机时钟，内存受 max_reorder 限制。"""

    def __init__(self, max_reorder: int = 8):
        self.max_reorder = max_reorder
        self.next_seq: Dict[int, int] = {}
        self.buf: Dict[int, Dict[int, Event]] = {}
        self.resyncs = 0
        self.peak_buffer = 0

    def push(self, e: Event) -> List[Event]:
        nxt = self.next_seq.get(e.src, 0)
        if e.seq < nxt:
            return []
        b = self.buf.setdefault(e.src, {})
        if e.seq - nxt > self.max_reorder:
            self.resyncs += 1
            b.clear()
            self.next_seq[e.src] = e.seq
            nxt = e.seq
        b[e.seq] = e
        self.peak_buffer = max(self.peak_buffer, sum(len(v) for v in self.buf.values()))
        out: List[Event] = []
        while nxt in b:
            out.append(b.pop(nxt))
            nxt += 1
        self.next_seq[e.src] = nxt
        return out


def decompose_chunks(kinds: List[str], trans: Dict[Tuple[int, str], int],
                     start: int, milestones: set) -> Tuple[int, List[str]]:
    """给定事件类型序列，返回 (正确块数, 每块终点状态)。无法迁移的事件被忽略。"""
    cur = start
    chunks: List[str] = []
    for k in kinds:
        if (cur, k) in trans:
            cur = trans[(cur, k)]
            if cur in milestones:
                chunks.append(k)
    return len(chunks), chunks


def barrier_experiment(tasks_events: List[List[str]], profile: str,
                       n_streams: int = 200, seed: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    delay_hi = {"LAN": 0.02, "WiFi": 0.12, "Congested": 0.32, "Skew": 0.32}[profile]
    spacing = 0.08
    max_reorder = 8
    naive_ok = 0
    barrier_ok = 0
    total_resync = 0
    total_events = 0
    for _ in range(n_streams):
        ev_kinds: List[str] = []
        for task in tasks_events:
            ev_kinds.extend(task)
        n = len(ev_kinds)
        delays = rng.uniform(0.0, delay_hi, size=n)
        if profile == "Skew":
            # 不同节点的时钟偏差只会污染 ts_src，因果屏障只看 (src, seq)
            delays = np.clip(delays + rng.normal(0.0, 0.02, size=n), 0.0, delay_hi + 0.05)
        arrival = np.arange(n) * spacing + delays
        order = [int(x) for x in np.argsort(arrival)]
        naive_kinds = [ev_kinds[i] for i in order]
        barrier = CausalBarrier(max_reorder=max_reorder)
        delivered: List[Event] = []
        for t, idx in enumerate(order):
            delivered.extend(barrier.push(Event(0, idx, ev_kinds[idx], float(arrival[idx]))))
        delivered_kinds = [e.kind for e in delivered]
        expected_n, expected_chunks = decompose_chunks(ev_kinds, DFA_TRANS, DFA_START, DFA_MILESTONES)
        naive_n, naive_chunks = decompose_chunks(naive_kinds, DFA_TRANS, DFA_START, DFA_MILESTONES)
        barrier_n, barrier_chunks = decompose_chunks(delivered_kinds, DFA_TRANS, DFA_START, DFA_MILESTONES)
        naive_ok += int(naive_n == expected_n and naive_chunks == expected_chunks)
        barrier_ok += int(barrier_n == expected_n and barrier_chunks == expected_chunks)
        total_resync += barrier.resyncs
        total_events += n
    return {
        "naive_boundary_acc": naive_ok / n_streams,
        "barrier_boundary_acc": barrier_ok / n_streams,
        "resync_rate": total_resync / max(1, total_events),
    }


# ============================================================
# 2. 指标体系：原子指标 -> 子指标 -> 非补偿复合指数 ELPI
# ============================================================

@dataclass
class Module:
    name: str
    cpu: float
    mem: float
    comm: float
    d_task: float = 0.0
    d_safe: float = 0.0
    d_time: float = 0.0
    d_aff: float = 0.0


MODULES: Dict[str, Module] = {
    "core": Module("core", 0.15, 0.10, 0.05),
    "material": Module("material", 0.12, 0.08, 0.02, d_task=0.10, d_safe=0.16, d_time=0.04, d_aff=0.02),
    "learned": Module("learned", 0.25, 0.30, 0.10, d_task=0.16, d_safe=0.05, d_time=0.05, d_aff=0.05),
    "emotion": Module("emotion", 0.28, 0.25, 0.10, d_task=0.04, d_safe=0.06, d_time=0.02, d_aff=0.30),
    "latency": Module("latency", 0.15, 0.12, 0.08, d_task=0.04, d_safe=0.05, d_time=0.22, d_aff=0.01),
    "interaction": Module("interaction", 0.10, 0.05, 0.05, d_task=0.03, d_safe=0.02, d_time=0.03, d_aff=0.14),
}
OPTIONAL = ["material", "learned", "emotion", "latency", "interaction"]
REF_CPU = sum(m.cpu for m in MODULES.values())
REF_MEM = sum(m.mem for m in MODULES.values())
REF_COMM = sum(m.comm for m in MODULES.values())
BUDGET = 0.52
SAFE_GATE = 0.85
WEIGHTS = {"task": 0.18, "safe": 0.22, "time": 0.22, "aff": 0.20, "light": 0.15, "gen": 0.03}


def footprint(active: List[str]) -> Tuple[float, float, float, float]:
    cpu = sum(MODULES[m].cpu for m in active) / REF_CPU
    mem = sum(MODULES[m].mem for m in active) / REF_MEM
    comm = sum(MODULES[m].comm for m in active) / REF_COMM
    scalar = (cpu + mem + comm) / 3.0
    return cpu, mem, comm, scalar


def light_index(active: List[str]) -> float:
    return 1.0 / (1.0 + footprint(active)[3])


@dataclass(frozen=True)
class Context:
    affect: str
    latency: str
    fragile: bool
    novel: bool


def affect_demand(a: str) -> float:
    return {"calm": 0.35, "anxious": 1.0, "excited": 0.60, "fatigued": 0.80}[a]


def latency_demand(l: str) -> float:
    return {"LAN": 0.20, "WiFi": 0.60, "Congested": 1.0}[l]


def predict_rates(ctx: Context, active: List[str]) -> Dict[str, float]:
    ad = affect_demand(ctx.affect)
    ld = latency_demand(ctx.latency)
    frag = 1.20 if ctx.fragile else 1.0
    novel = 1.0 if ctx.novel else 0.0
    task = 0.58
    safe = 0.70
    ttime = 0.90 - 0.20 * ld
    aff = 0.95 - 0.40 * ad
    for n in active:
        m = MODULES[n]
        if n == "material":
            task += m.d_task * frag
            safe += m.d_safe * frag
            ttime += m.d_time
            aff += m.d_aff
        elif n == "learned":
            task += m.d_task * (1.35 if novel else 0.75)
            safe += m.d_safe
            ttime += m.d_time
            aff += m.d_aff
        elif n == "emotion":
            task += m.d_task * ad
            safe += m.d_safe * ad
            ttime += m.d_time
            aff += m.d_aff * ad
        elif n == "latency":
            task += m.d_task * (0.6 + 0.4 * ld)
            safe += m.d_safe * (0.6 + 0.4 * ld)
            ttime += m.d_time * ld
            aff += m.d_aff * ad
        elif n == "interaction":
            task += m.d_task
            safe += m.d_safe
            ttime += m.d_time
            aff += m.d_aff * ad
    return {
        "task": float(np.clip(task, 0.02, 0.99)),
        "safe": float(np.clip(safe, 0.02, 0.99)),
        "time": float(np.clip(ttime, 0.02, 0.99)),
        "aff": float(np.clip(aff, 0.02, 0.99)),
    }


def composite(idx: Dict[str, float]) -> float:
    if idx["safe"] < SAFE_GATE:
        return 0.0
    val = 1.0
    for d, w in WEIGHTS.items():
        val *= max(idx[d], 1e-9) ** w
    return float(val)


def linear_score(idx: Dict[str, float]) -> float:
    return float(0.75 * idx["task"] + 0.10 * idx["safe"] + 0.10 * idx["time"] + 0.05 * idx["aff"])


def feasible_subsets(always: List[str] = ["core"], budget: float = BUDGET) -> List[List[str]]:
    out = []
    for r in range(len(OPTIONAL) + 1):
        for comb in itertools.combinations(OPTIONAL, r):
            active = always + list(comb)
            if footprint(active)[3] <= budget + 1e-12:
                out.append(active)
    return out


def predict_index(ctx: Context, active: List[str]) -> Dict[str, float]:
    rates = predict_rates(ctx, active)
    idx = dict(rates)
    idx["light"] = light_index(active)
    idx["gen"] = rates["task"] if ctx.novel else 0.85 * rates["task"]
    return idx


def select_modules(ctx: Context, mode: str) -> List[Tuple[str, ...]]:
    if mode == "full":
        return [tuple(["core"] + OPTIONAL)]
    if mode == "fixed_light":
        return [("core", "material")]
    if mode == "static_mix":
        return [("core", "material", "emotion")]
    cands = feasible_subsets()
    if mode == "index_guided":
        best = max(cands, key=lambda a: composite(predict_index(ctx, a)))
        return [tuple(best)]
    if mode == "linear_no_gate":
        best = max(cands, key=lambda a: linear_score(predict_index(ctx, a)))
        return [tuple(best)]
    raise ValueError(mode)


def run_controller(mode: str, profiles: List[str], n_seeds: int = 5,
                   chunks_per_episode: int = 6, seed: int = 0) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    affects = ["calm", "anxious", "excited", "fatigued"]
    episodes = []
    for prof in profiles:
        for aff in affects:
            for frag in (False, True):
                for novel in (False, True):
                    ctx = Context(aff, prof, frag, novel)
                    active = list(select_modules(ctx, mode)[0])
                    rates = predict_rates(ctx, active)
                    for s in range(n_seeds):
                        succ = safe = ontime = 0
                        aff_dev = 0.0
                        for _ in range(chunks_per_episode):
                            succ += int(rng.random() < rates["task"])
                            safe += int(rng.random() < rates["safe"])
                            ontime += int(rng.random() < rates["time"])
                            aff_dev += float(np.clip(rng.normal(rates["aff"], 0.05), 0, 1))
                        episodes.append({
                            "ctx": ctx, "active": active,
                            "task": succ / chunks_per_episode,
                            "safe": safe / chunks_per_episode,
                            "time": ontime / chunks_per_episode,
                            "aff": aff_dev / chunks_per_episode,
                            "foot": footprint(active)[3],
                            "novel": novel,
                            "succ_count": succ,
                        })
    n = len(episodes)
    idx = {
        "task": float(np.mean([e["task"] for e in episodes])),
        "safe": float(np.mean([e["safe"] for e in episodes])),
        "time": float(np.mean([e["time"] for e in episodes])),
        "aff": float(np.mean([e["aff"] for e in episodes])),
        "light": float(np.mean([1.0 / (1.0 + e["foot"]) for e in episodes])),
    }
    novel_eps = [e for e in episodes if e["novel"]]
    idx["gen"] = float(np.mean([e["task"] for e in novel_eps])) if novel_eps else idx["task"]
    idx["elpi"] = composite(idx)
    active_sets = sorted({tuple(e["active"]) for e in episodes})
    mean_foot = float(np.mean([e["foot"] for e in episodes]))
    return {
        "index": idx,
        "elpi": idx["elpi"],
        "mean_footprint": mean_foot,
        "budget_feasible": mean_foot <= BUDGET + 1e-9,
        "mean_modules": float(np.mean([len(e["active"]) for e in episodes])),
        "active_sets": active_sets,
        "episodes": episodes,
    }


# ============================================================
# 3. 指标质量检验：bootstrap CI、权重扰动稳健性、抗刷分探针
# ============================================================

def kendall_tau(rank_a: List[str], rank_b: List[str]) -> float:
    pos_b = {name: i for i, name in enumerate(rank_b)}
    pairs = list(itertools.combinations(range(len(rank_a)), 2))
    conc = disc = 0
    for i, j in pairs:
        a = rank_a[i] < rank_a[j]
        b = pos_b[rank_a[i]] < pos_b[rank_a[j]]
        conc += int(a == b)
        disc += int(a != b)
    return (conc - disc) / max(1, conc + disc)


def bootstrap_ci_elpi(result: Dict[str, Any], n_boot: int = 100, seed: int = 0) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    eps = result["episodes"]
    vals = []
    for _ in range(n_boot):
        ids = rng.integers(0, len(eps), len(eps))
        sel = [eps[i] for i in ids]
        idx = {
            "task": float(np.mean([e["task"] for e in sel])),
            "safe": float(np.mean([e["safe"] for e in sel])),
            "time": float(np.mean([e["time"] for e in sel])),
            "aff": float(np.mean([e["aff"] for e in sel])),
            "light": float(np.mean([1.0 / (1.0 + e["foot"]) for e in sel])),
        }
        nov = [e for e in sel if e["novel"]]
        idx["gen"] = float(np.mean([e["task"] for e in nov])) if nov else idx["task"]
        vals.append(composite(idx))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def weight_perturbation_stability(results: Dict[str, Dict[str, Any]],
                                   target: str = "index_guided",
                                   n_draws: int = 100, seed: int = 0) -> Dict[str, float]:
    """权重 ±35% 扰动下：target 对每个基线的成对胜率（比脆弱的完整排序更稳健）。"""
    rng = np.random.default_rng(seed)
    names = [n for n in results if n != target]
    wins = {n: 0 for n in names}
    for _ in range(n_draws):
        w = {k: max(0.01, v * (1 + rng.uniform(-0.35, 0.35))) for k, v in WEIGHTS.items()}
        s = sum(w.values())
        w = {k: v / s for k, v in w.items()}
        val_t = composite_with_weights(results[target]["index"], w)
        for n in names:
            if val_t > composite_with_weights(results[n]["index"], w):
                wins[n] += 1
    out = {f"winrate_vs_{n}": wins[n] / n_draws for n in names}
    out["min_winrate"] = float(min(out.values()))
    return out


def composite_with_weights(idx: Dict[str, float], weights: Dict[str, float]) -> float:
    if idx["safe"] < SAFE_GATE:
        return 0.0
    val = 1.0
    for d, w in weights.items():
        val *= max(idx[d], 1e-9) ** w
    return float(val)


def fragmentation_probe() -> List[Dict[str, float]]:
    """把每块拆成 f 个子块：朴素吞吐指标线性上升，ELPI 不升反降。"""
    rows = []
    base_active = ["core", "material"]
    for f in (1, 2, 4):
        naive_throughput = 6.0 * f
        overhead_foot = footprint(base_active)[3] * f * 0.35 + footprint(base_active)[3] * 0.65
        idx = {"task": 0.72, "safe": 0.88, "time": 0.85, "aff": 0.78,
               "light": 1.0 / (1.0 + overhead_foot), "gen": 0.70}
        rows.append({"fragments": f, "naive_chunk_count": naive_throughput,
                     "elpi": composite(idx), "footprint": overhead_foot})
    return rows


# ============================================================
# 4. 主程序与自检
# ============================================================

STATES = ["start", "reached", "reached_alt", "grasped", "carried", "placed", "handed", "done", "unreachable_error"]
TRANS_LIST = {
    ("start", "reach_target"): "reached",
    ("start", "reach_target_fast"): "reached_alt",
    ("reached", "grasp_success"): "grasped",
    ("reached_alt", "grasp_success"): "grasped",
    ("grasped", "carry_complete"): "carried",
    ("carried", "place_ok"): "placed",
    ("placed", "handoff_complete"): "handed",
    ("handed", "release_ok"): "done",
}
MIN = minimize_dfa(STATES, "start", {"done"}, {"reached", "reached_alt", "grasped", "carried", "placed", "handed"}, TRANS_LIST)
DFA_TRANS = MIN["transitions"]
DFA_START = MIN["start"]
DFA_MILESTONES = MIN["milestones"]


def demo_main() -> None:
    print("=" * 72)
    print("[1] 轻量化结构：DFA 最小化 + 因果序列屏障（无时钟同步依赖）")
    print(f"  states raw={MIN['n_states_raw']} reachable={MIN['n_states_reachable']} "
          f"minimized={MIN['n_states_min']}")
    tasks_events = [
        ["reach_target", "grasp_success", "carry_complete", "place_ok", "handoff_complete", "release_ok"],
        ["reach_target", "grasp_success", "carry_complete", "place_ok", "handoff_complete", "release_ok"],
    ]
    for prof in ["LAN", "WiFi", "Congested", "Skew"]:
        r = barrier_experiment(tasks_events, prof, n_streams=120, seed=1)
        print(f"  {prof:10s} naive_boundary_acc={r['naive_boundary_acc']:.3f} "
              f"barrier_boundary_acc={r['barrier_boundary_acc']:.3f} "
              f"resync_rate={r['resync_rate']:.3f}")

    print("=" * 72)
    print("[2] 轻量化结构 II：预算内按索引增益激活模块")
    results = {}
    for mode in ["full", "fixed_light", "static_mix", "linear_no_gate", "index_guided"]:
        results[mode] = run_controller(mode, ["LAN", "WiFi", "Congested"], n_seeds=5, seed=7)
        idx = results[mode]["index"]
        print(f"  {mode:15s} ELPI={idx['elpi']:.4f} task={idx['task']:.3f} safe={idx['safe']:.3f} "
              f"time={idx['time']:.3f} aff={idx['aff']:.3f} light={idx['light']:.3f} "
              f"gen={idx['gen']:.3f} foot={results[mode]['mean_footprint']:.3f} "
              f"mods={results[mode]['mean_modules']:.2f} "
              f"feasible={results[mode]['budget_feasible']}")
    print("  index_guided active sets:")
    for s in results["index_guided"]["active_sets"]:
        print(f"    {s} (foot={footprint(list(s))[3]:.3f})")

    print("=" * 72)
    print("[3] 指标体系质量：bootstrap CI 与权重扰动排序稳健性")
    for mode in ["full", "fixed_light", "static_mix", "linear_no_gate", "index_guided"]:
        lo, hi = bootstrap_ci_elpi(results[mode], n_boot=80, seed=3)
        print(f"  {mode:15s} ELPI 95%CI=[{lo:.4f}, {hi:.4f}]")
    feasible_results = {k: v for k, v in results.items() if v["budget_feasible"]}
    stab = weight_perturbation_stability(feasible_results, target="index_guided", n_draws=100, seed=5)
    for k, v in stab.items():
        print(f"  weight perturbation {k} = {v:.3f}")

    print("=" * 72)
    print("[4] 非补偿性与抗刷分探针")
    unsafe = {"task": 0.97, "safe": 0.81, "time": 0.90, "aff": 0.88, "light": 0.75, "gen": 0.90}
    print(f"  unsafe-but-high-task: linear={linear_score(unsafe):.3f} ELPI={composite(unsafe):.3f} (safe gate={SAFE_GATE})")
    for row in fragmentation_probe():
        print(f"  fragmentation f={row['fragments']}: naive_chunks={row['naive_chunk_count']:.1f} "
              f"ELPI={row['elpi']:.4f} foot={row['footprint']:.3f}")
    print("=" * 72)


if __name__ == "__main__":
    demo_main()
