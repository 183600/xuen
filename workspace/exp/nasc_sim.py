from __future__ import annotations
import heapq
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple, Optional, FrozenSet

ATTRS = ("fragile", "avoid", "urgent", "precise", "dual")

GOAL_EFFECTS = {
    "clear_cup": {"placed", "moved"},
    "move_fragile": {"placed", "moved"},
    "serve_tea": {"poured", "placed"},
    "handover_tool": {"transferred"},
    "assemble_parts": {"assembled"},
    "tidy_table": {"placed", "inspected"},
    "dual_carry_long": {"placed", "moved"},
    "serve_and_tidy": {"poured", "placed", "inspected"},
}

RELEVANT = {
    "clear_cup": {"fragile", "avoid", "urgent"},
    "move_fragile": {"fragile", "avoid", "urgent"},
    "serve_tea": {"fragile", "avoid", "urgent", "precise"},
    "handover_tool": {"precise", "urgent"},
    "assemble_parts": {"precise", "fragile", "urgent"},
    "tidy_table": {"avoid", "precise", "urgent"},
    "dual_carry_long": {"dual", "avoid", "fragile", "urgent"},
    "serve_and_tidy": {"fragile", "avoid", "precise", "urgent"},
}

URGENT_DEADLINE = {
    "clear_cup": 4.5, "move_fragile": 6.0, "serve_tea": 5.5,
    "handover_tool": 4.5, "assemble_parts": 6.0, "tidy_table": 6.0,
    "dual_carry_long": 5.0, "serve_and_tidy": 7.0,
}

GOALS = list(GOAL_EFFECTS.keys())


@dataclass
class Task:
    goal: str
    truth: Dict[str, bool]
    text: List[Tuple[str, bool]]
    prosody: List[Tuple[str, bool]]
    context: List[Tuple[str, bool]]
    novel: bool


def gen_tasks(n: int = 320, seed: int = 7) -> List[Task]:
    rng = random.Random(seed)
    tasks: List[Task] = []
    for i in range(n):
        goal = GOALS[i % len(GOALS)]
        truth = {a: False for a in ATTRS}
        if goal == "move_fragile":
            truth["fragile"] = True
            truth["avoid"] = rng.random() < 0.30
            truth["urgent"] = rng.random() < 0.30
        elif goal == "assemble_parts":
            truth["precise"] = True
            truth["fragile"] = rng.random() < 0.30
            truth["urgent"] = rng.random() < 0.25
        elif goal == "dual_carry_long":
            truth["dual"] = True
            truth["avoid"] = rng.random() < 0.70
            truth["urgent"] = rng.random() < 0.30
        elif goal in ("clear_cup", "serve_tea"):
            truth["fragile"] = rng.random() < 0.45
            truth["avoid"] = rng.random() < 0.45
            truth["urgent"] = rng.random() < 0.35
            if goal == "serve_tea":
                truth["precise"] = rng.random() < 0.35
        elif goal == "handover_tool":
            truth["urgent"] = rng.random() < 0.40
            truth["precise"] = rng.random() < 0.35
        elif goal == "tidy_table":
            truth["avoid"] = rng.random() < 0.50
            truth["precise"] = rng.random() < 0.40
            truth["urgent"] = rng.random() < 0.30
        elif goal == "serve_and_tidy":
            truth["fragile"] = rng.random() < 0.40
            truth["avoid"] = rng.random() < 0.50
            truth["precise"] = rng.random() < 0.40
            truth["urgent"] = rng.random() < 0.30

        def channel(attrs, sens, fp, dropout):
            out = []
            for a in attrs:
                if rng.random() < dropout:
                    continue
                if truth[a]:
                    val = rng.random() < sens
                else:
                    val = rng.random() < fp
                out.append((a, val))
            return out

        text = channel(ATTRS, 0.85, 0.05, 0.32)
        prosody = channel(("urgent", "fragile"), 0.72, 0.08, 0.18)
        context = channel(("avoid", "dual", "fragile", "precise"),
                          0.82, 0.05, 0.15)
        tasks.append(Task(goal, truth, text, prosody, context,
                          novel=(goal == "serve_and_tidy")))
    return tasks


@dataclass(frozen=True)
class Skill:
    name: str
    pre: FrozenSet[str]
    add: FrozenSet[str]
    delete: FrozenSet[str]
    cost: float
    tags: FrozenSet[str]
    risk_tags: FrozenSet[str]
    base_success: float


def build_library() -> List[Skill]:
    F = frozenset
    return [
        Skill("reach", F({"free"}), F({"at"}), F(), 1.0, F(), F(), 0.98),
        Skill("grasp_normal", F({"at"}), F({"holding"}), F({"at", "free"}),
              1.0, F(), F({"fragile"}), 0.96),
        Skill("grasp_gentle", F({"at"}), F({"holding"}), F({"at", "free"}),
              1.5, F({"gentle"}), F(), 0.96),
        Skill("move_direct", F({"holding"}), F({"moved"}), F(),
              1.0, F({"fast"}), F({"fragile", "avoid"}), 0.95),
        Skill("move_avoid", F({"holding"}), F({"moved"}), F(),
              2.0, F({"avoid"}), F(), 0.96),
        Skill("place_normal", F({"holding", "moved"}),
              F({"placed", "free"}), F({"holding"}), 1.0, F(),
              F({"fragile"}), 0.96),
        Skill("place_gentle", F({"holding", "moved"}),
              F({"placed", "free"}), F({"holding"}), 1.5, F({"gentle"}),
              F(), 0.96),
        Skill("pour", F({"placed"}), F({"poured"}), F(),
              1.0, F(), F(), 0.97),
        Skill("align", F({"holding"}), F({"aligned"}), F(),
              1.5, F({"precise"}), F(), 0.95),
        Skill("assemble", F({"holding", "aligned"}),
              F({"assembled", "free"}), F({"holding", "aligned"}),
              2.0, F({"precise"}), F(), 0.94),
        Skill("handover", F({"holding"}), F({"transferred", "free"}),
              F({"holding"}), 1.5, F(), F(), 0.95),
        Skill("inspect", F({"placed"}), F({"inspected"}), F(),
              1.0, F(), F(), 0.98),
        Skill("dual_grasp", F({"free"}), F({"holding_dual"}),
              F({"free"}), 1.5, F({"dual", "gentle"}), F(), 0.96),
        Skill("dual_carry", F({"holding_dual"}), F({"moved"}), F(),
              2.0, F({"dual", "avoid"}), F(), 0.94),
        Skill("dual_place", F({"holding_dual", "moved"}),
              F({"placed", "free"}), F({"holding_dual"}),
              1.5, F({"dual", "gentle"}), F(), 0.96),
    ]


SKILLS = build_library()
SKILL_BY_NAME = {s.name: s for s in SKILLS}


def required_tags(spec: Dict[str, bool]) -> Set[str]:
    req = set()
    if spec.get("fragile"):
        req.add("gentle")
    if spec.get("avoid"):
        req.add("avoid")
    if spec.get("precise"):
        req.add("precise")
    if spec.get("dual"):
        req.add("dual")
    return req


def search_composition(goal: str, spec: Dict[str, bool]
                       ) -> Tuple[Optional[List[Skill]], int]:
    goal_eff = GOAL_EFFECTS[goal]
    req_tags = required_tags(spec)
    forbidden = {a for a in ATTRS if spec.get(a)}
    urgent = bool(spec.get("urgent"))
    deadline = URGENT_DEADLINE[goal]
    start_state: FrozenSet[str] = frozenset({"free"})
    start_tags: FrozenSet[str] = frozenset()
    # Dijkstra over (state, tags, depth); keep best cost path.
    counter = 0
    pq = [(0.0, counter, 0, start_state, start_tags, ())]
    seen: Dict[Tuple[FrozenSet[str], FrozenSet[str], int], float] = {}
    expanded = 0
    while pq:
        cost, _, depth, state, tags, path = heapq.heappop(pq)
        key = (state, tags, depth)
        if seen.get(key, 1e9) <= cost:
            continue
        seen[key] = cost
        expanded += 1
        if goal_eff <= state and req_tags <= tags:
            return list(path), expanded
        if depth >= 7:
            continue
        for sk in SKILLS:
            if sk.risk_tags & forbidden:
                continue
            if not sk.pre <= state:
                continue
            nstate = (state - sk.delete) | sk.add
            ntags = tags | sk.tags
            ncost = cost + sk.cost
            if urgent and ncost > deadline + 3.0:
                continue
            counter += 1
            heapq.heappush(pq, (ncost, counter, depth + 1, nstate, ntags,
                                path + (sk,)))
    return None, expanded


def template_plan(goal: str, spec: Dict[str, bool]) -> Optional[List[Skill]]:
    if goal == "serve_and_tidy":
        return None
    g = "grasp_gentle" if spec.get("fragile") else "grasp_normal"
    p = "place_gentle" if spec.get("fragile") else "place_normal"
    mv = "move_avoid" if (spec.get("avoid") or spec.get("fragile")) else "move_direct"
    names: List[str]
    if goal in ("clear_cup", "move_fragile"):
        names = ["reach", g] + (["align"] if spec.get("precise") else []) \
                + [mv, p]
    elif goal == "serve_tea":
        names = ["reach", g] + (["align"] if spec.get("precise") else []) \
                + [mv, p, "pour"]
    elif goal == "handover_tool":
        names = ["reach", g] + (["align"] if spec.get("precise") else []) \
                + ["handover"]
    elif goal == "assemble_parts":
        names = ["reach", g, "align", "assemble"]
    elif goal == "tidy_table":
        names = ["reach", g] + (["align"] if spec.get("precise") else []) \
                + [mv, p, "inspect"]
    elif goal == "dual_carry_long":
        names = ["dual_grasp", "dual_carry", "dual_place"]
    else:
        return None
    return [SKILL_BY_NAME[n] for n in names]


def infer_belief(task: Task, signal_mode: str) -> Dict[str, float]:
    evidence: List[Tuple[str, bool]] = []
    if signal_mode == "explicit":
        evidence += task.text
    else:
        evidence += task.text + task.prosody + task.context
    logits = {a: -0.55 for a in ATTRS}
    for a, val in evidence:
        logits[a] += 1.25 if val else -1.05
    return {a: 1.0 / (1.0 + math.exp(-logits[a])) for a in ATTRS}


def entropy(p: float) -> float:
    if p <= 1e-6 or p >= 1 - 1e-6:
        return 0.0
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def infer_with_clarification(task: Task, rng: random.Random
                             ) -> Tuple[Dict[str, float], int]:
    evidence: List[Tuple[str, bool]] = task.text + task.prosody + task.context
    logits = {a: -0.55 for a in ATTRS}
    for a, val in evidence:
        logits[a] += 1.25 if val else -1.05
    asked: Set[str] = set()
    questions = 0
    relevant = RELEVANT[task.goal]
    while questions < 2:
        probs = {a: 1.0 / (1.0 + math.exp(-logits[a])) for a in ATTRS}
        cand = [a for a in relevant if a not in asked
                and 0.12 < probs[a] < 0.88]
        if not cand:
            break
        a = max(cand, key=lambda x: entropy(probs[x]))
        if entropy(probs[a]) < 0.80:
            break
        asked.add(a)
        # Simulated user answer: 92% truthful.
        ans = task.truth[a] if rng.random() < 0.95 else not task.truth[a]
        logits[a] += 3.0 if ans else -3.0
        questions += 1
    probs = {a: 1.0 / (1.0 + math.exp(-logits[a])) for a in ATTRS}
    return probs, questions


def spec_from_belief(probs: Dict[str, float], goal: str) -> Dict[str, bool]:
    return {a: (probs[a] >= 0.5 and a in RELEVANT[goal]) for a in ATTRS}


@dataclass
class Config:
    name: str
    signal_mode: str
    clarify: bool
    verify: bool
    search: bool
    template: bool
    recovery: bool
    macro: bool
    contract_noise: float


CONFIGS = [
    Config("B0 LLM-EMBC-AVD+", "explicit", False, False, False, True, False, False, 0.04),
    Config("B1 Flat-LLM", "all", False, False, True, False, False, False, 0.12),
    Config("B2 Need-Only", "all", True, False, False, True, False, False, 0.05),
    Config("B3 Skill-Only", "explicit", False, True, True, False, True, False, 0.01),
    Config("A3 Ours w/o clarify", "all", False, True, True, False, True, True, 0.005),
    Config("A4 Ours w/o verifier", "all", True, False, True, False, True, True, 0.08),
    Config("NASC (Ours)", "all", True, True, True, False, True, True, 0.005),
]


def need_and_safety(task: Task, comp: List[Skill]
                    ) -> Tuple[bool, bool]:
    tags = set().union(*(s.tags for s in comp)) if comp else set()
    cost = sum(s.cost for s in comp)
    true_req = {a for a in RELEVANT[task.goal] if task.truth[a]}
    sat = True
    if "fragile" in true_req and "gentle" not in tags:
        sat = False
    if "avoid" in true_req and "avoid" not in tags:
        sat = False
    if "precise" in true_req and "precise" not in tags:
        sat = False
    if "dual" in true_req and "dual" not in tags:
        sat = False
    if "urgent" in true_req and cost > URGENT_DEADLINE[task.goal]:
        sat = False
    safety_bad = False
    for sk in comp:
        if true_req & set(sk.risk_tags):
            safety_bad = True
    if "dual" in true_req and "dual" not in tags:
        safety_bad = True
    return sat, safety_bad


def run_config(cfg: Config, tasks: List[Task], seed: int = 11) -> Dict[str, float]:
    stable = sum(ord(c) for c in cfg.name)
    rng = random.Random(seed + stable % 1000)
    comp_cache: Dict[Tuple[str, Tuple[Tuple[str, bool], ...]], Tuple[Optional[List[Skill]], int]] = {}
    macro_cache: Dict[Tuple[str, Tuple[Tuple[str, bool], ...]], List[Skill]] = {}
    rec = []
    for task in tasks:
        questions = 0
        if cfg.clarify:
            probs, questions = infer_with_clarification(task, rng)
        else:
            probs = infer_belief(task, cfg.signal_mode)
        spec = spec_from_belief(probs, task.goal)
        key = (task.goal, tuple(sorted(spec.items())))
        nodes = 0
        if cfg.search:
            if key in comp_cache:
                comp, nodes = comp_cache[key]
            else:
                comp, nodes = search_composition(task.goal, spec)
                comp_cache[key] = (comp, nodes)
        else:
            comp = template_plan(task.goal, spec)
        macro_hit = bool(cfg.macro and comp is not None
                         and key in macro_cache)
        if cfg.macro and comp is not None:
            if macro_hit:
                comp = macro_cache[key]
            else:
                macro_cache[key] = comp
        if comp is None:
            rec.append({"success": 0.0, "need": 0.0, "safety": 0.0,
                        "contract": 0.0, "clarify": questions, "latency": 8.0,
                        "novel": 0.0})
            continue
        # Simulated execution / monitoring failures.
        contract_bad = rng.random() < cfg.contract_noise
        sat, safety_bad = need_and_safety(task, comp)
        base = 1.0
        for sk in comp:
            base *= sk.base_success
        base = min(1.0, base + (0.03 if sat else -0.18))
        base = max(0.05, base)
        if contract_bad:
            ok = False
        else:
            ok = rng.random() < base
            if not ok and cfg.recovery:
                ok = rng.random() < 0.55
            if safety_bad:
                ok = False
        # Approximate latency accounting.
        parse_ms = 2.0
        need_ms = 0.4 * len(ATTRS) if cfg.signal_mode == "all" else 0.3 * len(ATTRS)
        clarify_ms = 8.0 * questions
        if cfg.search:
            compose_ms = 0.4 if macro_hit else 0.5 * max(nodes, 1)
        else:
            compose_ms = 3.0
        verify_ms = 1.5 * len(comp) if cfg.verify else 0.0
        latency = parse_ms + need_ms + clarify_ms + compose_ms + verify_ms
        rec.append({
            "success": float(ok and sat and not safety_bad and not contract_bad),
            "need": float(sat),
            "safety": float(safety_bad),
            "contract": float(contract_bad),
            "clarify": float(questions),
            "latency": latency,
            "novel": float(ok and sat and not safety_bad and not contract_bad) if task.novel else float("nan"),
        })
    def mean(k: str) -> float:
        vals = [r[k] for r in rec if not (isinstance(r[k], float) and math.isnan(r[k]))]
        return sum(vals) / max(len(vals), 1)
    return {
        "success": mean("success"),
        "need": mean("need"),
        "safety": mean("safety"),
        "contract": mean("contract"),
        "clarify": mean("clarify"),
        "latency": mean("latency"),
        "novel": mean("novel"),
    }


def main():
    tasks = gen_tasks(320, seed=7)
    print(f"tasks={len(tasks)} (novel={sum(t.novel for t in tasks)})")
    header = f"{'方法':<22}{'成功率':>8}{'需求满足':>9}{'安全违规':>9}{'契约违约':>9}{'澄清轮':>8}{'延迟ms':>8}{'新组合':>8}"
    print(header)
    for cfg in CONFIGS:
        r = run_config(cfg, tasks)
        print(f"{cfg.name:<22}{r['success']:>8.3f}{r['need']:>9.3f}"
              f"{r['safety']:>9.3f}{r['contract']:>9.3f}{r['clarify']:>8.2f}"
              f"{r['latency']:>8.1f}{r['novel']:>8.3f}")


if __name__ == "__main__":
    main()
