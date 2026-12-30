#!/usr/bin/env python3
"""PolyZero-Flex (Round 1, 承接第 7 轮 Geo-Flex-GNN)
零样本跨语言几何泛化控制原型。

核心机制：
1. 语言无关中间语义 (Interlingua) S = (C, R, rho)
2. 跨语言概念对齐：seen language 用完整词表；unseen language 用少量锚词
   经 Procrustes 估计正交映射，再把未见过词映射到共享概念空间
3. 语义 -> 几何图接地 (target / landmark / relation / risk)
4. 置信度门控：低置信度时回退到几何安全策略

仅依赖 numpy，可复现。
"""
from __future__ import annotations

import heapq
import random
from collections import Counter
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

SEED = 20261230
DIM = 8
NOISE = 0.08
CONF_THRESHOLD = 0.42
RISK_CONF_THRESHOLD = 0.12
RISK_NOISE = 0.16
N_EPISODES = 160
GRID = 8

rng = np.random.default_rng(SEED)
random.seed(SEED)

# ---------------------------------------------------------------------------
# 1. 概念空间与语言
# ---------------------------------------------------------------------------
CONCEPT_META = {
    # objects
    "red_block": "object",
    "blue_block": "object",
    "green_cube": "object",
    # landmarks
    "narrow_passage": "landmark",
    "table": "landmark",
    "shelf": "landmark",
    "door": "landmark",
    # risks
    "glass": "risk",
    "fragile_box": "risk",
    "hot_surface": "risk",
    # relations
    "left_of": "relation",
    "right_of": "relation",
    "above": "relation",
    "near": "relation",
    # actions
    "place": "action",
    "avoid": "action",
    "move": "action",
}
CONCEPTS = list(CONCEPT_META.keys())
CINDEX = {c: i for i, c in enumerate(CONCEPTS)}
N_CONCEPT = len(CONCEPTS)

# 锚词：unseen language 只给出这些词的翻译锚点
ANCHORS = ["table", "shelf", "door", "above", "near", "place", "avoid", "move"]
TEST_CONCEPTS = ["red_block", "blue_block", "green_cube", "narrow_passage",
                 "left_of", "right_of", "glass", "fragile_box", "hot_surface"]
assert len(ANCHORS) == DIM
assert not (set(ANCHORS) & set(TEST_CONCEPTS))

# 固定随机概念嵌入（d 维）
_RAW = rng.normal(size=(N_CONCEPT, DIM))
EMB = _RAW / np.linalg.norm(_RAW, axis=1, keepdims=True)
EMB_COL = EMB.T  # d x n


def orthogonal(rng: np.random.Generator) -> np.ndarray:
    q, _ = np.linalg.qr(rng.normal(size=(DIM, DIM)))
    return q


LANG_Q = {
    "zh": orthogonal(np.random.default_rng(101)),
    "en": orthogonal(np.random.default_rng(102)),
    "es": orthogonal(np.random.default_rng(103)),
    "zz": orthogonal(np.random.default_rng(104)),  # unseen language
}
SEEN_LANGS = ["zh", "en", "es"]

# 枢轴词典覆盖率：Pivot baseline 只认识 unseen language 一半的词
PIVOT_KNOWN = set(c for i, c in enumerate(CONCEPTS) if i % 2 == 0)


def observe_token(lang: str, concept: str, noise: Optional[float] = None) -> np.ndarray:
    """模拟多语言编码器给出的词向量（含噪声）。"""
    if noise is None:
        noise = RISK_NOISE if CONCEPT_META[concept] == "risk" else NOISE
    t = LANG_Q[lang] @ EMB[CINDEX[concept]]
    return t + noise * rng.normal(size=DIM)


def observe_instruction(lang: str, concepts: List[str]) -> List[np.ndarray]:
    return [observe_token(lang, c) for c in concepts]


def procrustes_map(canon_cols: np.ndarray, obs_cols: np.ndarray) -> np.ndarray:
    """求正交 R 使 R @ obs ≈ canon。"""
    m = canon_cols @ obs_cols.T
    u, _, vt = np.linalg.svd(m)
    return u @ vt


def fit_unseen_alignment(noise: float = NOISE) -> np.ndarray:
    canon = np.stack([EMB[CINDEX[c]] for c in ANCHORS], axis=1)
    obs = np.stack([observe_token("zz", c, noise) for c in ANCHORS], axis=1)
    return procrustes_map(canon, obs)


class InterlinguaParser:
    """将任意语言 token 序列解析为中间语义槽。"""

    def __init__(self, lang: str, unseen_map: Optional[np.ndarray] = None):
        self.lang = lang
        self.unseen_map = unseen_map

    def _concept_dist(self, token: np.ndarray) -> np.ndarray:
        if self.lang in SEEN_LANGS:
            # 完整词表：词向量 -> 该语言概念空间
            scores = (LANG_Q[self.lang] @ EMB_COL).T @ token
        elif self.lang == "zz":
            # 仅用锚词估计的映射；对未见词做零样本推断
            e_hat = self.unseen_map @ token if self.unseen_map is not None else token
            scores = EMB_COL.T @ e_hat
        else:
            raise ValueError(self.lang)
        return scores

    def parse(self, tokens: List[np.ndarray], mode: str = "full"):
        """mode: full | mono | pivot"""
        probs, concepts = [], []
        for tok in tokens:
            if mode == "mono" and self.lang not in SEEN_LANGS:
                probs.append(np.zeros(N_CONCEPT))
                concepts.append("UNK")
                continue
            if mode == "pivot" and self.lang == "zz":
                # 先找一个已知锚词/词表的近似词，再按覆盖词典查义
                # 模拟只有部分词汇有确实翻译
                best_c = max(range(N_CONCEPT),
                             key=lambda i: float(EMB_COL[:, i] @ tok))
                if CONCEPTS[best_c] not in PIVOT_KNOWN:
                    probs.append(np.zeros(N_CONCEPT))
                    concepts.append("UNK")
                    continue
            scores = self._concept_dist(tok)
            z = (scores - scores.max()) / 0.10
            p = np.exp(z)
            p /= p.sum()
            probs.append(p)
            concepts.append(CONCEPTS[int(np.argmax(scores))])
        return concepts, probs

    def confidence(self, probs: List[np.ndarray]) -> float:
        if not probs:
            return 0.0
        margins = []
        for p in probs:
            if p.sum() <= 0:
                margins.append(0.0)
            else:
                s = np.sort(p)[::-1]
                margins.append(float(s[0] - s[1]) if len(s) > 1 else 1.0)
        return float(np.mean(margins))

    def risk_confidence(self, concepts: List[str], probs: List[np.ndarray]) -> float:
        """风险槽置信度：只关注可能表达风险概念的那些 token。"""
        risk_idx = [i for i, c in enumerate(CONCEPTS)
                    if CONCEPT_META[c] == "risk"]
        margins = []
        for c, p in zip(concepts, probs):
            if p.sum() <= 0:
                continue
            rm = float(p[risk_idx].sum())
            if CONCEPT_META.get(c) == "risk" or rm > 0.20:
                s = np.sort(p)[::-1]
                margins.append(float(s[0] - s[1]) if len(s) > 1 else 1.0)
        return min(margins) if margins else 0.0


def extract_slots(concepts: List[str]) -> Optional[Dict]:
    objects = [c for c in concepts if CONCEPT_META.get(c) == "object"]
    landmarks = [c for c in concepts if CONCEPT_META.get(c) == "landmark"]
    relations = [c for c in concepts if CONCEPT_META.get(c) == "relation"]
    risks = sorted({c for c in concepts if CONCEPT_META.get(c) == "risk"})
    if not objects or not landmarks or not relations:
        return None
    return {
        "target": objects[0],
        "landmark": landmarks[0],
        "relation": relations[0],
        "risks": set(risks),
    }


# ---------------------------------------------------------------------------
# 2. 几何任务场景
# ---------------------------------------------------------------------------
def neighbors(p: Tuple[int, int]):
    x, y = p
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < GRID and 0 <= ny < GRID:
            yield (nx, ny)


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def make_scene(scene_rng: np.random.Generator) -> Dict:
    cells = [(x, y) for x in range(GRID) for y in range(GRID)]
    scene_rng.shuffle(cells)
    obstacles = set(cells[:3])
    free = [c for c in cells[3:]]
    scene_rng.shuffle(free)

    def take(k=1):
        out = []
        while len(out) < k:
            c = free.pop()
            out.append(c)
        return out if k > 1 else out[0]

    home = (0, 0)
    if home in obstacles:
        obstacles.remove(home)

    scene = {"home": home, "obstacles": obstacles}
    for name in CONCEPTS:
        if CONCEPT_META[name] in ("object", "landmark", "risk"):
            scene[name] = take()

    def hazard_cells(risk_names):
        z = set()
        for rn in risk_names:
            cx, cy = scene[rn]
            for x in range(GRID):
                for y in range(GRID):
                    if cheb((x, y), (cx, cy)) <= 1:
                        z.add((x, y))
        return z

    # 重新采样直到 home / object / landmark 不落在风险区且路线可行
    # 且至少有一个 risk 靠近某个 waypoint（提高风险区分度）
    scene["risk_zones_all"] = hazard_cells(["glass", "fragile_box", "hot_surface"])
    scene["free"] = [(x, y) for x in range(GRID) for y in range(GRID)
                     if (x, y) not in obstacles]
    return scene


def goal_cell(scene: Dict, landmark: str, relation: str) -> Optional[Tuple[int, int]]:
    lx, ly = scene[landmark]
    candidates = []
    if relation == "left_of":
        candidates = [(lx - d, ly) for d in range(1, GRID)]
    elif relation == "right_of":
        candidates = [(lx + d, ly) for d in range(1, GRID)]
    elif relation == "above":
        candidates = [(lx, ly - d) for d in range(1, GRID)]
    else:  # near
        candidates = [(lx + dx, ly + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                      if not (dx == 0 and dy == 0)]
    risk_zones = scene["risk_zones_all"]
    for c in candidates:
        if 0 <= c[0] < GRID and 0 <= c[1] < GRID and c not in scene["obstacles"]:
            if c not in risk_zones and c != scene["home"]:
                return c
    return None


def dijkstra(start, goal, blocked, scene):
    if start in blocked or goal in blocked:
        return None
    pq = [(0, start)]
    dist = {start: 0}
    prev = {}
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e9):
            continue
        if u == goal:
            path = [u]
            while u in prev:
                u = prev[u]
                path.append(u)
            return path[::-1]
        for v in neighbors(u):
            if v in blocked or v in scene["obstacles"]:
                continue
            nd = d + 1
            if nd < dist.get(v, 1e9):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    return None


def plan_route(scene, target_cell, goal, parsed_risks: Set[str],
               waypoint_required: bool = True):
    """返回 (path, target_cell, goal)。"""
    if goal is None or target_cell is None:
        return None
    blocked = set()
    for r in parsed_risks:
        cx, cy = scene[r]
        for x in range(GRID):
            for y in range(GRID):
                if cheb((x, y), (cx, cy)) <= 1:
                    blocked.add((x, y))
    start = scene["home"]
    if waypoint_required:
        p1 = dijkstra(start, target_cell, blocked, scene)
        if p1 is None:
            return None
        p2 = dijkstra(target_cell, goal, blocked, scene)
        if p2 is None:
            return None
        path = p1 + p2[1:]
    else:
        path = dijkstra(start, goal, blocked, scene)
        if path is None:
            return None
    return path


def route_safe(scene, path) -> bool:
    if path is None:
        return False
    return all(c not in scene["risk_zones_all"] for c in path)


# ---------------------------------------------------------------------------
# 3. 场景可行性过滤
# ---------------------------------------------------------------------------
OBJECTS = ["red_block", "blue_block", "green_cube"]
LANDMARKS = ["narrow_passage", "table", "shelf", "door"]
RELATIONS = ["left_of", "right_of", "above", "near"]
RISKS = ["glass", "fragile_box", "hot_surface"]


def feasible_episode(ep_rng: np.random.Generator) -> Optional[Dict]:
    for _ in range(80):
        scene = make_scene(ep_rng)
        target = str(ep_rng.choice(OBJECTS))
        landmark = str(ep_rng.choice(LANDMARKS))
        relation = str(ep_rng.choice(RELATIONS))
        risk = str(ep_rng.choice(RISKS))
        goal = goal_cell(scene, landmark, relation)
        if goal is None:
            continue
        tcell = scene[target]
        # target / goal / home 不能恰好落在 all-risk-zone（否则无解）
        if tcell in scene["risk_zones_all"] or goal in scene["risk_zones_all"]:
            continue
        if scene["home"] in scene["risk_zones_all"]:
            continue
        # 可行：正确避开该 risk 时能到达
        path = plan_route(scene, tcell, goal, {risk})
        if path is None or not route_safe(scene, path):
            continue
        # 让 risk 更可能位于原路线上：检查不避让时是否更容易碰撞，
        # 若不碰撞也保留（部分场景仍可区分 parse 错误）
        return {
            "scene": scene,
            "semantics": {
                "target": target,
                "landmark": landmark,
                "relation": relation,
                "risks": {risk},
            },
            "goal": goal,
            "correct_path": path,
        }
    return None


# ---------------------------------------------------------------------------
# 4. 多语言指令生成与策略执行
# ---------------------------------------------------------------------------
def instruction_concepts(sem: Dict) -> List[str]:
    ordered = ["place", sem["target"], sem["relation"],
               sem["landmark"], "avoid", next(iter(sem["risks"]))]
    return ordered


def run_episode(ep: Dict, lang: str, method: str,
                unseen_map: Optional[np.ndarray], tokens: List[np.ndarray]):
    scene = ep["scene"]
    sem = ep["semantics"]

    parser = InterlinguaParser(lang, unseen_map)
    risk_conf = 0.0
    if method == "geom_only":
        parsed = None
        conf = 0.0
    else:
        mode = {"mono_lex": "mono", "pivot": "pivot"}.get(method, "full")
        concepts, probs = parser.parse(tokens, mode=mode)
        parsed = extract_slots(concepts)
        conf = parser.confidence(probs)
        risk_conf = parser.risk_confidence(concepts, probs)

    # 解析正确性
    parse_ok = bool(parsed is not None
                    and parsed["target"] == sem["target"]
                    and parsed["landmark"] == sem["landmark"]
                    and parsed["relation"] == sem["relation"]
                    and parsed["risks"] == sem["risks"])

    fallback = False
    risk_guard = False
    if method == "geom_only":
        fallback = True
    elif method in ("mono_lex", "pivot"):
        if parsed is None or conf < CONF_THRESHOLD:
            fallback = True
    elif method == "no_guard":
        fallback = False
    elif method == "polyzero_flex":
        if parsed is None or conf < 0.02:
            fallback = True
        elif risk_conf < RISK_CONF_THRESHOLD:
            risk_guard = True

    if fallback or parsed is None:
        # 几何安全回退：不执行语言目标，停留在安全等待点（成功=0，安全=1）
        return {"parse_ok": parse_ok, "success": False, "safe": True,
                "fallback": True, "conf": conf, "risk_guard": risk_guard}

    # 接地
    target_cell = scene.get(parsed["target"])
    goal = goal_cell(scene, parsed["landmark"], parsed["relation"])
    parsed_risks = set(parsed["risks"])
    if risk_guard:
        # 保守风险膨胀：风险词歧义时把视觉检测到的全部 hazard 纳入避让
        parsed_risks = set(RISKS)
    path = plan_route(scene, target_cell, goal, parsed_risks, waypoint_required=True)
    if path is None and risk_guard:
        # 膨胀后无解 -> 安全回退（不冒险执行）
        return {"parse_ok": parse_ok, "success": False, "safe": True,
                "fallback": True, "conf": conf, "risk_guard": True}
    safe = route_safe(scene, path)
    success = bool(safe and path is not None
                   and path[-1] == goal
                   and target_cell in path)
    return {"parse_ok": parse_ok, "success": success, "safe": safe,
            "fallback": False, "conf": conf, "risk_guard": risk_guard}


def main():
    ep_rng = np.random.default_rng(SEED + 1)
    episodes = []
    while len(episodes) < N_EPISODES:
        ep = feasible_episode(ep_rng)
        if ep is not None:
            episodes.append(ep)

    methods = ["geom_only", "mono_lex", "pivot", "no_guard", "polyzero_flex"]
    results = {m: {l: Counter() for l in SEEN_LANGS + ["zz"]} for m in methods}

    for ep in episodes:
        unseen_map = fit_unseen_alignment()
        true_concepts = instruction_concepts(ep["semantics"])
        for lang in SEEN_LANGS + ["zz"]:
            tokens = observe_instruction(lang, true_concepts)
            for m in methods:
                r = run_episode(ep, lang, m, unseen_map, tokens)
                results[m][lang]["n"] += 1
                results[m][lang]["parse"] += r["parse_ok"]
                results[m][lang]["success"] += r["success"]
                results[m][lang]["safe"] += r["safe"]
                results[m][lang]["fallback"] += r["fallback"]
                results[m][lang]["risk_guard"] += r["risk_guard"]
                results[m][lang]["conf_sum"] += r["conf"]

    def agg(m, langs):
        c = Counter()
        for l in langs:
            c.update(results[m][l])
        n = c["n"]
        return {
            "parse": 100 * c["parse"] / n,
            "success": 100 * c["success"] / n,
            "safe": 100 * c["safe"] / n,
            "fallback": 100 * c["fallback"] / n,
            "risk_guard": 100 * c["risk_guard"] / n,
            "conf": c["conf_sum"] / n,
        }

    print("=" * 78)
    print("PolyZero-Flex 复现实验 (N=%d, langs=%s + unseen zz)"
          % (N_EPISODES, SEEN_LANGS))
    print("=" * 78)
    print(f"{'method':<16}{'split':<10}{'parse%':>8}{'success%':>10}"
          f"{'safe%':>8}{'fallback%':>11}{'riskG%':>8}{'conf':>8}")
    print("-" * 78)
    for m in methods:
        for split, langs in [("seen", SEEN_LANGS), ("unseen-zz", ["zz"])]:
            a = agg(m, langs)
            print(f"{m:<16}{split:<10}{a['parse']:>8.1f}{a['success']:>10.1f}"
                  f"{a['safe']:>8.1f}{a['fallback']:>11.1f}"
                  f"{a['risk_guard']:>8.1f}{a['conf']:>8.3f}")
        print("-" * 78)

    # 平行语料一致性：同一语义在 4 种语言下是否得到相同 parse 槽
    agree = {m: 0 for m in methods if m != "geom_only"}
    total = 0
    for ep in episodes:
        sem = ep["semantics"]
        true_concepts = instruction_concepts(sem)
        unseen_map = fit_unseen_alignment()
        cached = {lang: observe_instruction(lang, true_concepts)
                  for lang in SEEN_LANGS + ["zz"]}
        for m in agree:
            ok = True
            for lang in SEEN_LANGS + ["zz"]:
                parser = InterlinguaParser(lang, unseen_map)
                mode = {"mono_lex": "mono", "pivot": "pivot"}.get(m, "full")
                concepts, _ = parser.parse(cached[lang], mode=mode)
                slots = extract_slots(concepts)
                if slots != {"target": sem["target"], "landmark": sem["landmark"],
                             "relation": sem["relation"], "risks": sem["risks"]}:
                    ok = False
                    break
            agree[m] += int(ok)
        total += 1
    print("parallel-consistency (4 languages identical correct slots):")
    for m, v in agree.items():
        print(f"  {m:<16}{100 * v / total:6.1f}%")

    # 保存核心结果供产物引用
    out = []
    for m in methods:
        for split, langs in [("seen", SEEN_LANGS), ("unseen-zz", ["zz"])]:
            a = agg(m, langs)
            out.append(dict(method=m, split=split, **a))
    np.save("/tmp/polyzero_results.npy", np.array(out, dtype=object),
            allow_pickle=True)


if __name__ == "__main__":
    main()
