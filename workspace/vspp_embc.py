"""VSPP-EMBC: Voice-Spatial Path-Planning Embodied Multi-modal Behavioral Controller.

Synthetic prototype (numpy + stdlib only):
  1. streaming voice n-best hypotheses -> belief over structured intents;
  2. grid path-planning oracle maps each intent to a geometrically feasible path;
  3. plan-space disagreement + expected plan regret (VOI) drives clarification;
  4. path-milestone event automaton with chunk commit points and barge-in revisions;
  5. comparative synthetic benchmark: greedy / entropy-ASK / disagreement / VOI / oracle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple, Set
import heapq
import math
import numpy as np

Cell = Tuple[int, int]


# ---------------------------------------------------------------------------
# 1. Structured intents and belief
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Intent:
    id: str
    goal: Cell
    goal_id: str
    side: Optional[str] = None          # "upper" / "lower" spatial-homotopy constraint
    hard_avoid: frozenset = frozenset()  # cells that must not be traversed
    manner: str = "normal"
    text: str = ""


def entropy(p: Dict[str, float]) -> float:
    s = 0.0
    for v in p.values():
        if v > 1e-12:
            s -= v * math.log2(v)
    return s


def normalize(p: Dict[str, float]) -> Dict[str, float]:
    z = sum(max(0.0, v) for v in p.values())
    if z <= 0:
        n = len(p)
        return {k: 1.0 / n for k in p} if n else {}
    return {k: max(0.0, v) / z for k, v in p.items()}


class IntentBelief:
    """Posterior over structured intents updated by ASR n-best and grounding cues."""

    def __init__(self, intents: Sequence[Intent], prior: Optional[Dict[str, float]] = None):
        self.intents: Dict[str, Intent] = {it.id: it for it in intents}
        if prior is None:
            prior = {it.id: 1.0 for it in intents}
        self.post: Dict[str, float] = normalize(prior)
        self.revision_count = 0

    def update_likelihood(self, likelihood: Dict[str, float]) -> None:
        self.post = normalize({
            k: self.post.get(k, 0.0) * max(1e-9, likelihood.get(k, 0.0))
            for k in self.intents
        })

    def update_asr(self, nbest: Sequence[Tuple[str, float]], confuse: Optional[Dict[str, Set[str]]] = None) -> None:
        """n-best strings are matched to intent ids via text keyword cues; `confuse`
        optionally maps observed text -> set of plausible intent ids."""
        lik = {k: 1e-3 for k in self.intents}
        for text, w in nbest:
            matched = set()
            for iid, it in self.intents.items():
                if it.text and (it.text in text or text in it.text):
                    matched.add(iid)
            if confuse:
                for key, s in confuse.items():
                    if key in text:
                        matched |= s
            for iid in matched:
                lik[iid] += w
        self.update_likelihood(lik)

    def update_answer(self, allowed_ids: Set[str]) -> None:
        self.post = normalize({k: (v if k in allowed_ids else 1e-9)
                               for k, v in self.post.items()})
        self.revision_count += 1

    def map_id(self) -> str:
        return max(self.post, key=self.post.get)

    def distribution(self) -> Dict[str, float]:
        return dict(self.post)

    def entropy(self) -> float:
        return entropy(self.post)


# ---------------------------------------------------------------------------
# 2. Grid world and constrainable path planner
# ---------------------------------------------------------------------------
@dataclass
class World:
    h: int = 17
    w: int = 17
    obstacle: np.ndarray = field(default_factory=lambda: np.zeros((17, 17), dtype=bool))
    soft_penalty: np.ndarray = field(default_factory=lambda: np.zeros((17, 17), dtype=float))

    def in_bounds(self, c: Cell) -> bool:
        r, k = c
        return 0 <= r < self.h and 0 <= k < self.w

    def blocked(self, c: Cell) -> bool:
        return (not self.in_bounds(c)) or bool(self.obstacle[c])


@dataclass
class PlannedPath:
    cells: List[Cell]
    goal: Cell
    goal_id: str
    length: float
    side: Optional[str] = None
    avoid_fraction: float = 0.0

    def cell_set(self) -> Set[Cell]:
        return set(self.cells)


def _neighbors(c: Cell, h: int, w: int):
    r, k = c
    for dr, dk, mult in ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                         (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)),
                         (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2))):
        nr, nk = r + dr, k + dk
        if 0 <= nr < h and 0 <= nk < w:
            yield (nr, nk), mult


def classify_side(path_cells: Sequence[Cell], split_row: int, start: Cell, goal: Cell) -> Optional[str]:
    """Homotopy side relative to a horizontal split line; ignores endpoints."""
    if len(path_cells) < 4:
        return None
    mid = path_cells[2:-2]
    if not mid:
        mid = path_cells[1:-1]
    upper = sum(1 for r, _ in mid if r < split_row)
    lower = sum(1 for r, _ in mid if r > split_row)
    if upper == lower:
        return None
    return "upper" if upper > lower else "lower"


def plan_path(world: World, start: Cell, intent: Intent, split_row: Optional[int] = None,
              side_pref_weight: float = 8.0) -> Optional[PlannedPath]:
    """A* with hard-avoid cells and homotopy side preference baked into cell cost."""
    if world.blocked(start) or world.blocked(intent.goal):
        return None
    avoid = set(intent.hard_avoid)
    if start in avoid or intent.goal in avoid:
        return None

    def h(c: Cell) -> float:
        return math.hypot(c[0] - intent.goal[0], c[1] - intent.goal[1])

    def cell_cost(c: Cell) -> float:
        cost = 1.0 + float(world.soft_penalty[c])
        if split_row is not None and intent.side is not None:
            r = c[0]
            if intent.side == "upper" and r > split_row:
                cost += side_pref_weight * (r - split_row)
            elif intent.side == "lower" and r < split_row:
                cost += side_pref_weight * (split_row - r)
        return cost

    open_heap = [(h(start), 0.0, start)]
    g: Dict[Cell, float] = {start: 0.0}
    parent: Dict[Cell, Optional[Cell]] = {start: None}
    while open_heap:
        _, gc, cur = heapq.heappop(open_heap)
        if gc > g.get(cur, float("inf")) + 1e-9:
            continue
        if cur == intent.goal:
            cells: List[Cell] = []
            node: Optional[Cell] = cur
            while node is not None:
                cells.append(node)
                node = parent[node]
            cells.reverse()
            length = g[cur]
            side = classify_side(cells, split_row, start, intent.goal) if split_row is not None else None
            viol = sum(1 for c in cells if c in avoid) / max(1, len(cells))
            return PlannedPath(cells, intent.goal, intent.goal_id, length, side, viol)
        for nb, mult in _neighbors(cur, world.h, world.w):
            if world.blocked(nb) or nb in avoid:
                continue
            ng = gc + mult * cell_cost(nb)
            if ng < g.get(nb, float("inf")) - 1e-9:
                g[nb] = ng
                parent[nb] = cur
                heapq.heappush(open_heap, (ng + h(nb), ng, nb))
    return None


# ---------------------------------------------------------------------------
# 3. Path-cost under intent, plan disagreement, and VOI clarification
# ---------------------------------------------------------------------------
GOAL_MISMATCH_COST = 100.0
AVOID_COST = 25.0
SIDE_MISMATCH_COST = 15.0


def path_side(path: PlannedPath) -> Optional[str]:
    return path.side


def plan_cost(path: PlannedPath, intent: Intent) -> float:
    """Cost of executing `path` if the true intent is `intent`."""
    if path.goal != intent.goal or path.goal_id != intent.goal_id:
        return GOAL_MISMATCH_COST + path.length
    avoid = set(intent.hard_avoid)
    viol = sum(1 for c in path.cells if c in avoid) / max(1, len(path.cells))
    c = path.length + AVOID_COST * viol
    if intent.side is not None and path.side != intent.side:
        c += SIDE_MISMATCH_COST
    return c


def plan_disagreement(belief: IntentBelief, plans: Dict[str, PlannedPath]) -> float:
    """Weighted mean pairwise Jaccard distance between intent-conditioned plans."""
    ids = list(belief.post)
    total = 0.0
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            pa, pb = plans.get(a), plans.get(b)
            if pa is None or pb is None:
                continue
            sa, sb = pa.cell_set(), pb.cell_set()
            u = len(sa | sb)
            d = 1.0 - (len(sa & sb) / u if u else 0.0)
            total += belief.post[a] * belief.post[b] * d
    return 2.0 * total


def expected_cost(plans: Dict[str, PlannedPath], belief: Dict[str, float],
                  intents: Dict[str, Intent]) -> Dict[str, float]:
    out = {}
    for pid, path in plans.items():
        out[pid] = sum(belief.get(iid, 0.0) * plan_cost(path, intents[iid])
                       for iid in belief)
    return out


def best_plan(plans: Dict[str, PlannedPath], belief: Dict[str, float],
              intents: Dict[str, Intent]) -> Tuple[str, float]:
    ec = expected_cost(plans, belief, intents)
    pid = min(ec, key=ec.get)
    return pid, ec[pid]


@dataclass
class Question:
    name: str
    attribute: str            # "goal_id" / "side" / "hard_avoid" / "manner"
    partition: Dict[str, Set[str]]  # answer -> set of intent ids
    text: str = ""


def build_questions(intents: Dict[str, Intent], plans: Optional[Dict[str, PlannedPath]] = None) -> List[Question]:
    """Candidate clarification questions, each partitioning hypotheses by an attribute."""
    qs: List[Question] = []
    attrs = {
        "goal_id": {it.id: it.goal_id for it in intents.values()},
        "side": {it.id: (it.side or "any") for it in intents.values()},
        "manner": {it.id: it.manner for it in intents.values()},
        "avoid": {it.id: ("avoid" if it.hard_avoid else "free") for it in intents.values()},
    }
    labels = {"goal_id": "哪一个目标？", "side": "从哪一侧绕行？",
              "manner": "速度/方式偏好？", "avoid": "是否避开该区域？"}
    for attr, mapping in attrs.items():
        groups: Dict[str, Set[str]] = {}
        for iid, val in mapping.items():
            groups.setdefault(str(val), set()).add(iid)
        if len(groups) > 1:
            qs.append(Question(f"q_{attr}", attr, groups, labels.get(attr, attr)))
    return qs


def bayes_risk_after(question: Question, plans: Dict[str, PlannedPath],
                     belief: Dict[str, float], intents: Dict[str, Intent]) -> float:
    total = 0.0
    for ans, ids in question.partition.items():
        p_a = sum(belief.get(i, 0.0) for i in ids)
        if p_a <= 1e-9:
            continue
        cond = {i: belief.get(i, 0.0) / p_a for i in ids}
        # best plan if only `ids` remain possible
        best = min(sum(cond[i] * plan_cost(paths, intents[i]) for i in cond)
                   for paths in plans.values())
        total += p_a * best
    return total


def decide_clarify(belief: IntentBelief, plans: Dict[str, PlannedPath],
                   ask_cost: float = 2.5, method: str = "voi",
                   entropy_threshold: float = 0.75, disagreement_threshold: float = 0.15,
                   feasible: bool = True) -> Tuple[Optional[Question], Dict[str, float]]:
    """Return question to ask (or None) plus diagnostics."""
    intents = belief.intents
    questions = build_questions(intents, plans)
    b = belief.post
    r_act_pid, r_act = best_plan(plans, b, intents)
    diag = {
        "r_act": r_act,
        "entropy": belief.entropy(),
        "disagreement": plan_disagreement(belief, plans),
        "best_plan_id": r_act_pid,
    }
    if len(questions) == 0 or not feasible:
        diag["ask"] = 0.0
        return None, diag
    chosen, best_score = None, -1e9
    info_gains = {}
    for q in questions:
        r_ask = bayes_risk_after(q, plans, b, intents)
        voi = r_act - r_ask - ask_cost
        # mutual information of the question
        h0 = entropy(b)
        h_after = 0.0
        for ans, ids in q.partition.items():
            p_a = sum(b.get(i, 0.0) for i in ids)
            if p_a <= 1e-9:
                continue
            cond = normalize({i: b.get(i, 0.0) for i in ids})
            h_after += p_a * entropy(cond)
        mi = h0 - h_after
        info_gains[q.name] = mi
        if method == "voi":
            score = voi
        elif method == "entropy":
            score = mi
        elif method == "disagreement":
            score = mi if diag["disagreement"] > disagreement_threshold else -1e9
        elif method == "always":
            score = mi
        else:
            score = voi
        if score > best_score:
            best_score, chosen = score, q
    diag["best_score"] = best_score
    diag["mi"] = info_gains.get(chosen.name, 0.0) if chosen else 0.0
    diag["voi"] = (r_act - bayes_risk_after(chosen, plans, b, intents) - ask_cost
                   if chosen else 0.0)
    if method == "voi":
        should_ask = best_score > 0.0
    elif method == "entropy":
        should_ask = belief.entropy() > entropy_threshold and diag["mi"] > 0.05
    elif method == "disagreement":
        should_ask = diag["disagreement"] > disagreement_threshold and best_score > 0.0
    elif method == "always":
        should_ask = best_score > 0.0
    else:
        should_ask = False
    if should_ask and chosen is not None and len(chosen.partition) > 1:
        diag["ask"] = 1.0
        return chosen, diag
    diag["ask"] = 0.0
    return None, diag


# ---------------------------------------------------------------------------
# 4. Synthetic scene family generators
# ---------------------------------------------------------------------------
@dataclass
class Scenario:
    world: World
    start: Cell
    split_row: int
    intents: List[Intent]
    prior: Dict[str, float]
    nbest: List[Tuple[str, float]]
    confuse: Dict[str, Set[str]]
    true_id: str
    answer_accuracy: float = 0.95
    ask_feasible: bool = True
    family: str = ""
    seed: int = 0


def _make_world(obstacles: Sequence[Cell], soft_risk: Sequence[Cell] = (),
                h: int = 17, w: int = 17) -> World:
    obs = np.zeros((h, w), dtype=bool)
    for r, c in obstacles:
        if 0 <= r < h and 0 <= c < w:
            obs[r, c] = True
    soft = np.zeros((h, w), dtype=float)
    for r, c in soft_risk:
        if 0 <= r < h and 0 <= c < w and not obs[r, c]:
            soft[r, c] = 0.35
    return World(h, w, obs, soft)


def gen_scenario(family: str, rng: np.random.Generator, seed: int) -> Scenario:
    h = w = 17
    if family == "referent":
        # Three cups at distinct regions; noisy ASR can confuse "上面/下面".
        start = (8, 1)
        goals = {"top": (3, 14), "mid": (8, 15), "bot": (13, 14)}
        texts = {"top": "把上面的杯子拿给我", "mid": "把中间杯子拿给我", "bot": "把下面杯子拿给我"}
        obstacles = [(7, 7), (8, 7), (9, 7), (7, 8), (9, 8)]  # central block, corridors both sides
        world = _make_world(obstacles, soft_risk=[(8, 8)])
        intents = [Intent(f"top", goals["top"], "top", text=texts["top"]),
                   Intent(f"mid", goals["mid"], "mid", text=texts["mid"]),
                   Intent(f"bot", goals["bot"], "bot", text=texts["bot"])]
        prior = normalize({"top": 0.45, "mid": 0.25, "bot": 0.30})
        true_id = str(rng.choice(["top", "mid", "bot"], p=[prior["top"], prior["mid"], prior["bot"]]))
        # noisy n-best: truth often top, with occasional upper/lower confusion
        p_top = float(rng.uniform(0.45, 0.85))
        nbest = [(texts[true_id], p_top)]
        others = [k for k in ("top", "mid", "bot") if k != true_id]
        for k in others:
            if rng.random() < 0.75:
                nbest.append((texts[k], (1 - p_top) * float(rng.uniform(0.3, 0.7))))
        confuse = {"上面": {"top"}, "下面": {"bot"}, "中间": {"mid"}}
        ask_feasible = bool(rng.random() > 0.1)
        return Scenario(world, start, 8, intents, prior, nbest, confuse, true_id, 0.95, ask_feasible, family, seed)

    if family == "homotopy":
        # Wall with upper/lower corridors; voice names the side to pass.
        start, goal = (8, 1), (8, 15)
        obstacles = [(r, 8) for r in range(3, 14)]
        # crowd risk in one corridor
        crowd = [(1, 9), (1, 10), (2, 10), (14, 9), (15, 9), (15, 10)]
        world = _make_world(obstacles, soft_risk=crowd)
        intents = [Intent("upper", goal, "goal", side="upper", text="从上面绕过去"),
                   Intent("lower", goal, "goal", side="lower", text="从下面绕过去")]
        prior = normalize({"upper": float(rng.uniform(0.35, 0.65)), "lower": 0.5})
        prior = normalize(prior)
        true_id = str(rng.choice(["upper", "lower"], p=[prior["upper"], prior["lower"]]))
        p_top = float(rng.uniform(0.45, 0.8))
        nbest = [(intents[0].text if true_id == "upper" else intents[1].text, p_top),
                 (intents[1].text if true_id == "upper" else intents[0].text, 1 - p_top)]
        confuse = {"上面": {"upper"}, "下面": {"lower"}}
        return Scenario(world, start, 8, intents, prior, nbest, confuse, true_id,
                        0.95, bool(rng.random() > 0.1), family, seed)

    if family == "manner":
        # Two paraphrases/intents whose optimal path is identical -> no plan disagreement.
        start, goal = (8, 1), (8, 15)
        obstacles = [(7, 8), (8, 8), (9, 8)]
        world = _make_world(obstacles)
        intents = [Intent("slow", goal, "goal", manner="slow", text="请慢一点过去"),
                   Intent("normal", goal, "goal", manner="normal", text="正常速度过去")]
        prior = normalize({"slow": 0.5, "normal": 0.5})
        true_id = str(rng.choice(["slow", "normal"]))
        p_top = float(rng.uniform(0.5, 0.8))
        nbest = [(intents[0].text if true_id == "slow" else intents[1].text, p_top),
                 (intents[1].text if true_id == "slow" else intents[0].text, 1 - p_top)]
        confuse = {"慢": {"slow"}, "正常": {"normal"}}
        return Scenario(world, start, 8, intents, prior, nbest, confuse, true_id,
                        0.95, bool(rng.random() > 0.1), family, seed)

    if family == "avoid":
        # Same goal, one route must avoid a crowd zone, the other may pass through.
        start, goal = (8, 1), (8, 15)
        obstacles = [(r, 8) for r in range(3, 14)]
        crowd = frozenset((r, c) for r in range(6, 11) for c in (7, 8, 9))
        world = _make_world(obstacles)
        intents = [Intent("avoid", goal, "goal", hard_avoid=crowd, text="绕过人群去目标"),
                   Intent("free", goal, "goal", text="直接穿过大厅去目标")]
        prior = normalize({"avoid": 0.5, "free": 0.5})
        true_id = str(rng.choice(["avoid", "free"]))
        p_top = float(rng.uniform(0.45, 0.8))
        nbest = [(intents[0].text if true_id == "avoid" else intents[1].text, p_top),
                 (intents[1].text if true_id == "avoid" else intents[0].text, 1 - p_top)]
        confuse = {"人群": {"avoid"}, "直接": {"free"}}
        return Scenario(world, start, 8, intents, prior, nbest, confuse, true_id,
                        0.95, bool(rng.random() > 0.1), family, seed)

    if family == "clear":
        start, goal = (8, 1), (8, 15)
        obstacles = [(r, 8) for r in range(4, 13)]
        world = _make_world(obstacles)
        intents = [Intent("go", goal, "goal", text="去目标位置")]
        prior = {"go": 1.0}
        true_id = "go"
        nbest = [("去目标位置", 0.9)]
        return Scenario(world, start, 8, intents, prior, nbest, {}, true_id,
                        0.95, bool(rng.random() > 0.1), family, seed)

    raise ValueError(family)


def _prepare(sc: Scenario):
    """Compute one path per intent and the belief after ASR/grounding."""
    intents = {it.id: it for it in sc.intents}
    plans: Dict[str, PlannedPath] = {}
    for iid, it in intents.items():
        p = plan_path(sc.world, sc.start, it, split_row=sc.split_row)
        if p is not None:
            plans[iid] = p
    belief = IntentBelief(sc.intents, sc.prior)
    belief.update_likelihood({it.id: 1.0 for it in sc.intents})
    belief.update_asr(sc.nbest, sc.confuse)
    return intents, plans, belief


def _oracle_plan(plans: Dict[str, PlannedPath], true_id: str) -> PlannedPath:
    return plans[true_id]


def _ask_answer(sc: Scenario, q: Question, rng: np.random.Generator,
                intents: Dict[str, Intent]) -> Set[str]:
    truth = sc.true_id
    for ans, ids in q.partition.items():
        if truth in ids:
            true_group = ids
            break
    else:
        return set(intents)
    # answer may be noisy
    if rng.random() < sc.answer_accuracy:
        return set(true_group)
    others = [ids for ans, ids in q.partition.items() if truth not in ids]
    if other_groups := others:
        k = int(rng.integers(0, len(other_groups)))
        return set(other_groups[k])
    return set(true_group)


def run_episode(sc: Scenario, method: str, rng: np.random.Generator) -> Dict[str, float]:
    intents, plans, belief = _prepare(sc)
    if not plans:
        return {"success": 0.0, "cost": 1e6, "regret": 1e6, "questions": 0.0,
                "over_question": 0.0, "entropy": 0.0, "disagreement": 0.0}
    true_intent = intents[sc.true_id]
    h0 = belief.entropy()
    dis0 = plan_disagreement(belief, plans)
    asked = 0
    diag = {}
    if method == "oracle":
        chosen_pid = sc.true_id
        diag = {"disagreement": dis0}
    else:
        if method == "greedy":
            chosen_pid = belief.map_id()
            diag = {"disagreement": dis0}
        else:
            q, diag = decide_clarify(
                belief, plans, ask_cost=2.5, method=method,
                entropy_threshold=0.75, disagreement_threshold=0.15,
                feasible=sc.ask_feasible)
            if q is not None:
                asked = 1
                ans_ids = _ask_answer(sc, q, rng, intents)
                belief.update_answer(ans_ids)
                # optionally one more question if still uncertain and feasible
                q2, diag2 = decide_clarify(
                    belief, plans, ask_cost=2.5, method=method,
                    entropy_threshold=0.75, disagreement_threshold=0.15,
                    feasible=sc.ask_feasible)
                if q2 is not None and len(belief.post) > 1:
                    asked += 1
                    ans_ids2 = _ask_answer(sc, q2, rng, intents)
                    belief.update_answer(ans_ids2)
            chosen_pid = belief.map_id()
    path = plans.get(chosen_pid)
    if path is None:
        path = min(plans.values(), key=lambda p: plan_cost(p, true_intent))
    c = plan_cost(path, true_intent)
    opt_cost = plan_cost(_oracle_plan(plans, sc.true_id), true_intent)
    avoid = set(true_intent.hard_avoid)
    viol = sum(1 for cell in path.cells if cell in avoid) / max(1, len(path.cells))
    side_ok = (true_intent.side is None) or (path.side == true_intent.side)
    success = (path.goal == true_intent.goal and path.goal_id == true_intent.goal_id
               and viol == 0.0 and side_ok)
    # "over-question": all hypotheses' optimal paths give same outcome/cost under truth
    all_costs = [plan_cost(p, true_intent) for p in plans.values()]
    over_q = 1.0 if (asked > 0 and max(all_costs) - min(all_costs) < 1e-6) else 0.0
    return {
        "success": 1.0 if success else 0.0,
        "cost": float(c),
        "regret": float(max(0.0, c - opt_cost)),
        "questions": float(asked),
        "over_question": over_q,
        "entropy": float(h0),
        "disagreement": float(dis0),
        "avoid_violation": 1.0 if viol > 0 else 0.0,
        "side_violation": 0.0 if side_ok else 1.0,
    }


def run_benchmark(n_per_family: int = 80, seed: int = 0) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(seed)
    families = ["referent", "homotopy", "manner", "avoid", "clear"]
    methods = ["oracle", "greedy", "entropy", "disagreement", "voi", "always"]
    scenarios = []
    for fam in families:
        for i in range(n_per_family):
            scenarios.append(gen_scenario(fam, rng, seed * 100000 + i))
    agg: Dict[str, Dict[str, List[float]]] = {m: {} for m in methods}
    for m in methods:
        for sc in scenarios:
            out = run_episode(sc, m, rng)
            for k, v in out.items():
                agg[m].setdefault(k, []).append(v)
    summary = {}
    for m in methods:
        summary[m] = {k: float(np.mean(v)) for k, v in agg[m].items()}
    return summary


# ---------------------------------------------------------------------------
# 5. Path-milestone event automaton + chunk commitment / barge-in
# ---------------------------------------------------------------------------
@dataclass
class Chunk:
    chunk_id: int
    start_wp: Cell
    end_wp: Cell
    reversible_until: float   # fraction of chunk progress after which revision must defer
    verify_ok: bool = False
    preempted: bool = False
    deferred_revision: Optional[str] = None


class PathEventAutomaton:
    """Waypoint milestones define chunk boundaries; barge-in revisions preempt before
    the commitment point, otherwise queue until the next milestone."""

    def __init__(self, waypoints: Sequence[Cell], reversible_until: float = 0.6):
        self.waypoints = list(waypoints)
        self.reversible_until = reversible_until
        self.idx = 0
        self.progress = 0.0
        self.chunks: List[Chunk] = []
        self.log: List[str] = []

    def current_chunk(self) -> Optional[Chunk]:
        if self.idx < len(self.waypoints) - 1:
            if len(self.chunks) <= self.idx:
                self.chunks.append(Chunk(self.idx, self.waypoints[self.idx],
                                         self.waypoints[self.idx + 1],
                                         self.reversible_until))
            return self.chunks[self.idx]
        return None

    def advance(self, frac: float) -> None:
        ch = self.current_chunk()
        if ch is None:
            return
        self.progress += frac
        if self.progress >= 1.0 - 1e-9:
            ch.verify_ok = True
            self.log.append(f"chunk {ch.chunk_id} verified at wp {ch.end_wp}")
            self.idx += 1
            self.progress = 0.0
            nxt = self.current_chunk()
            if nxt is not None and ch.deferred_revision is not None:
                self.log.append(f"deferred revision '{ch.deferred_revision}' applied at chunk boundary")
                self.replan_from_milestone(ch.deferred_revision, nxt)
                ch.deferred_revision = None

    def voice_revision(self, new_intent_id: str) -> str:
        ch = self.current_chunk()
        if ch is None:
            return "ignored_terminal"
        if self.progress < ch.reversible_until:
            ch.preempted = True
            self.log.append(
                f"barge-in '{new_intent_id}' at progress {self.progress:.2f} < "
                f"{ch.reversible_until}: preempt and replan immediately")
            self.progress = 0.0
            return "preempt_now"
        ch.deferred_revision = new_intent_id
        self.log.append(
            f"barge-in '{new_intent_id}' at progress {self.progress:.2f} >= "
            f"{ch.reversible_until}: defer to next milestone")
        return "defer_to_milestone"

    def replan_from_milestone(self, new_intent_id: str, ch: Chunk) -> None:
        self.log.append(f"replan chunk {ch.chunk_id} for '{new_intent_id}' from {ch.start_wp}")
        ch.preempted = True


# ---------------------------------------------------------------------------
# 6. Demos and self-checks
# ---------------------------------------------------------------------------
def demo_plan_disagreement() -> None:
    print("=" * 72)
    print("[Demo 1] 语义熵高但路径分歧低（同路径改写）vs 路径分歧高（不同目标/绕行）")
    rng = np.random.default_rng(7)
    for fam in ("manner", "referent", "homotopy"):
        sc = gen_scenario(fam, rng, 1)
        intents, plans, belief = _prepare(sc)
        dis = plan_disagreement(belief, plans)
        print(f"  family={fam:9s} H={belief.entropy():.3f} bits "
              f"Δ_path={dis:.3f} plans={list(plans)}")
        q, diag = decide_clarify(belief, plans, ask_cost=2.5, method="voi")
        q_ent, diag_ent = decide_clarify(belief, plans, ask_cost=2.5, method="entropy",
                                         entropy_threshold=0.75)
        q_dis, _ = decide_clarify(belief, plans, ask_cost=2.5, method="disagreement")
        print(f"    VOI_ask={q.name if q else None} | entropy_ask={q_ent.name if q_ent else None} "
              f"| disagreement_ask={q_dis.name if q_dis else None} | VOI={diag.get('voi', 0):.3f}")


def demo_latency_gating() -> None:
    print("=" * 72)
    print("[Demo 2] 延迟可行交互门控：ASK 是否能在块 deadline 内完成")
    L_cmd, L_tts, L_obs = 0.08, 0.15, 0.05
    for label, L_human, slack in (("LAN/acute", 0.4, 2.5), ("Congested", 1.6, 1.2)):
        need = L_cmd + L_tts + L_human + L_obs
        feasible = need <= slack
        print(f"  {label:10s}: ask_roundtrip={need:.2f}s deadline_slack={slack:.2f}s "
              f"feasible={feasible}")
        sc = gen_scenario("homotopy", np.random.default_rng(3), 4)
        intents, plans, belief = _prepare(sc)
        q, diag = decide_clarify(belief, plans, ask_cost=2.5, method="voi",
                                 feasible=feasible)
        print(f"    -> action={'ASK ' + q.name if q else 'ACT ' + belief.map_id()}")


def demo_barge_in() -> None:
    print("=" * 72)
    print("[Demo 3] 路径里程碑块 + 语音打断（提交点前后行为）")
    auto = PathEventAutomaton([(8, 1), (8, 8), (8, 15)], reversible_until=0.6)
    auto.advance(0.5)
    print("  before commit:", auto.voice_revision("goal_right"))
    auto.advance(0.2)  # progress 0.7 -> deferred
    print("  after commit :", auto.voice_revision("goal_right"))
    auto.advance(0.5)
    for line in auto.log:
        print("   ", line)


def demo_benchmark() -> Dict[str, Dict[str, float]]:
    print("=" * 72)
    print("[Demo 4] 合成基准：5 类场景 × 80 = 400 episodes（含 ASR n-best 噪声与提问可行性门控）")
    summary = run_benchmark(n_per_family=80, seed=42)
    hdr = f"{'method':14s} {'succ':>7s} {'regret':>8s} {'cost':>8s} {'ask#':>7s} {'overQ':>7s}"
    print(hdr)
    print("-" * len(hdr))
    for m, s in summary.items():
        print(f"{m:14s} {s['success']:7.3f} {s['regret']:8.2f} {s['cost']:8.2f} "
              f"{s['questions']:7.2f} {s['over_question']:7.3f}")
    return summary


def main() -> None:
    demo_plan_disagreement()
    demo_latency_gating()
    demo_barge_in()
    demo_benchmark()
    print("=" * 72)


if __name__ == "__main__":
    main()
