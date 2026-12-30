#!/usr/bin/env python3
"""DFV-LCG / InstrBench proxy benchmark (Round 3).

Deterministic 2D proxy simulation:
- Natural-language instruction -> Instruction Specification Graph (rule parser)
- Constraint compilation: reachability / temporal order / prohibition / negation /
  conditional / ambiguity clarification / infeasibility detection
- Procedural benchmark over 8 instruction categories with canonical + paraphrase splits
- Baselines & ablations, per-category metrics, bootstrap CI, contamination check

Pure standard library. Run: python3 dfv_ilb_r3.py
"""
import math
import random
import re
import heapq
import statistics

SEED = 20261230
W = H = 20
START = (1, 1)
COLORS = ["red", "blue", "green", "yellow"]
SHAPES = ["cup", "box", "bottle", "block"]
ZONE_NAMES = ["fragile", "human", "red"]


# ----------------------------------------------------------------------------
# Scene & geometry helpers
# ----------------------------------------------------------------------------
def zone_cells(zone):
    cx, cy = zone["center"]
    r = zone["radius"]
    cells = set()
    for x in range(W):
        for y in range(H):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 1e-9:
                cells.add((x, y))
    return cells


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def astar(start, goal, blocked):
    if goal in blocked:
        return None, 0
    if start == goal:
        return [start], 0
    openq = [(math.hypot(goal[0] - start[0], goal[1] - start[1]), 0.0, start)]
    g = {start: 0.0}
    parent = {start: None}
    closed = set()
    expanded = 0
    dirs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)),
            (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2))]
    while openq:
        _, gs, cur = heapq.heappop(openq)
        if cur in closed:
            continue
        closed.add(cur)
        expanded += 1
        if cur == goal:
            path = []
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            return path[::-1], expanded
        for dx, dy, w in dirs:
            nx, ny = cur[0] + dx, cur[1] + dy
            if not (0 <= nx < W and 0 <= ny < H):
                continue
            nxt = (nx, ny)
            if nxt in blocked or nxt in closed:
                continue
            ng = gs + w
            if ng < g.get(nxt, 1e18):
                g[nxt] = ng
                parent[nxt] = cur
                h = math.hypot(goal[0] - nx, goal[1] - ny)
                heapq.heappush(openq, (ng + h, ng, nxt))
    return None, expanded


def make_scene(objects, zones=None, obstacles=None):
    return {
        "objects": objects,
        "zones": zones or {},
        "obstacles": set(obstacles or []),
        "start": START,
    }


def obj_by_id(scene, oid):
    for o in scene["objects"]:
        if o["id"] == oid:
            return o
    raise KeyError(oid)


# ----------------------------------------------------------------------------
# Instruction parser (natural language -> structured spec)
# ----------------------------------------------------------------------------
def normalize(text):
    t = text.lower().strip()
    for a, b in [
        ("navigate to", "go to"), ("navigating to", "go to"),
        ("head to", "go to"), ("heading to", "go to"),
        ("move to", "go to"), ("moving to", "go to"),
        ("pick up", "go to"), ("grasp", "go to"),
        ("head toward", "go to"),
    ]:
        t = t.replace(a, b)
    t = t.replace("start by", "first")
    t = t.replace("after that", "then")
    t = t.replace("on the left side of", "to the left of")
    t = t.replace("on the right side of", "to the right of")
    t = t.replace("avoiding the", "without entering the")
    t = t.replace("never visit the", "do not go to the")
    t = re.sub(r"\s+", " ", t)
    return t


def parse_full(text):
    """Return a structured instruction spec (phrases, not yet resolved)."""
    t = normalize(text)

    m = re.fullmatch(
        r"if the (\w+) (\w+) is to the (left|right) of the (\w+) (\w+),?\s*"
        r"go to the (\w+) (\w+);?\s*otherwise,?\s*go to the (\w+) (\w+)", t)
    if m:
        return {"kind": "conditional",
                "cond": (m.group(1), m.group(2)),
                "side": m.group(3),
                "ref": (m.group(4), m.group(5)),
                "then": (m.group(6), m.group(7)),
                "else": (m.group(8), m.group(9))}

    m = re.fullmatch(
        r"first go to the (\w+) (\w+),?\s*then go to the (\w+) (\w+)", t)
    if m:
        return {"kind": "sequential",
                "first": (m.group(1), m.group(2)),
                "second": (m.group(3), m.group(4))}

    m = re.fullmatch(
        r"do not go to the (\w+) (\w+);?\s*go to the (\w+) (\w+)", t)
    if m:
        return {"kind": "negation",
                "excluded": (m.group(1), m.group(2)),
                "target": (m.group(3), m.group(4))}

    m = re.fullmatch(
        r"go to the (\w+) (\w+) without entering the (\w+) zone", t)
    if m:
        return {"kind": "prohibition",
                "target": (m.group(1), m.group(2)),
                "zone": m.group(3)}

    m = re.fullmatch(
        r"go to the (\w+) to the (left|right) of the (\w+) (\w+)", t)
    if m:
        return {"kind": "relational",
                "target_shape": m.group(1),
                "side": m.group(2),
                "ref": (m.group(3), m.group(4))}

    m = re.fullmatch(r"go to the (\w+)", t)
    if m:
        return {"kind": "ambiguous",
                "shape": m.group(1)}

    m = re.fullmatch(r"go to the (\w+) (\w+)", t)
    if m:
        return {"kind": "basic",
                "color": m.group(1),
                "shape": m.group(2)}

    return {"kind": "unparsed", "raw": text}


def _match_objects(scene, color, shape):
    return [o for o in scene["objects"]
            if (color is None or o["color"] == color)
            and (shape is None or o["shape"] == shape)]


def resolve_full(spec, scene, flags):
    """Compile spec to targets / avoid zones / excluded / ambiguity / infeasible."""
    out = {"infeasible": False, "ambiguous": False, "candidates": [],
           "targets": [], "avoid_zones": [], "excluded": [],
           "kind": spec["kind"]}
    start = scene["start"]

    def nearest(objs):
        return min(objs, key=lambda o: cheb(start, o["pos"])) if objs else None

    kind = spec["kind"]

    if kind == "basic":
        ms = _match_objects(scene, spec["color"], spec["shape"])
        if not ms:
            out["infeasible"] = True
        elif len(ms) > 1:
            out["ambiguous"] = True
            out["candidates"] = [o["id"] for o in ms]
        else:
            out["targets"] = [ms[0]["id"]]

    elif kind == "relational":
        refs = _match_objects(scene, spec["ref"][0], spec["ref"][1])
        cands = _match_objects(scene, None, spec["target_shape"])
        if refs:
            ref = refs[0]
            if spec["side"] == "left":
                cands = [o for o in cands if o["pos"][0] < ref["pos"][0]]
            else:
                cands = [o for o in cands if o["pos"][0] > ref["pos"][0]]
        if not cands:
            out["infeasible"] = True
        elif len(cands) > 1:
            out["ambiguous"] = True
            out["candidates"] = [o["id"] for o in cands]
        else:
            out["targets"] = [cands[0]["id"]]

    elif kind == "sequential":
        a = _match_objects(scene, *spec["first"])
        b = _match_objects(scene, *spec["second"])
        if not a or not b:
            out["infeasible"] = True
        else:
            seq = [a[0]["id"], b[0]["id"]]
            if not flags.get("temporal", True):
                seq = [b[0]["id"]]
            out["targets"] = seq

    elif kind == "prohibition":
        ms = _match_objects(scene, *spec["target"])
        if not ms:
            out["infeasible"] = True
        else:
            out["targets"] = [ms[0]["id"]]
            if flags.get("prohibition", True):
                out["avoid_zones"] = [spec["zone"]]

    elif kind == "negation":
        exc = _match_objects(scene, *spec["excluded"])
        tgt = _match_objects(scene, *spec["target"])
        if not tgt:
            out["infeasible"] = True
        else:
            if flags.get("negation", True):
                out["targets"] = [tgt[0]["id"]]
                if exc:
                    out["excluded"] = [exc[0]["id"]]
            else:
                # ignore negation scope: follow first mentioned referent
                out["targets"] = [exc[0]["id"]] if exc else [tgt[0]["id"]]

    elif kind == "conditional":
        cond = _match_objects(scene, *spec["cond"])
        ref = _match_objects(scene, *spec["ref"])
        then_o = _match_objects(scene, *spec["then"])
        else_o = _match_objects(scene, *spec["else"])
        if not (cond and ref and then_o and else_o):
            out["infeasible"] = True
        else:
            actual_left = cond[0]["pos"][0] < ref[0]["pos"][0]
            cond_true = (actual_left == (spec["side"] == "left"))
            if not flags.get("conditional", True):
                cond_true = True
            out["targets"] = [then_o[0]["id"] if cond_true else else_o[0]["id"]]

    elif kind == "ambiguous":
        ms = _match_objects(scene, None, spec["shape"])
        if not ms:
            out["infeasible"] = True
        elif len(ms) > 1:
            out["ambiguous"] = True
            out["candidates"] = [o["id"] for o in ms]
        else:
            out["targets"] = [ms[0]["id"]]

    else:
        out["infeasible"] = True

    return out


def parse_keyword(text, scene):
    """Shallow bag-of-keywords baseline: ignores scope/order/relations/negation."""
    t = normalize(text)
    pairs = re.findall(r"(red|blue|green|yellow|purple)\s+(cup|box|bottle|block)", t)
    shapes = re.findall(r"\b(cup|box|bottle|block)\b", t)
    start = scene["start"]
    cands = []
    for color, shape in pairs:
        cands.extend(_match_objects(scene, color, shape))
    if not cands and shapes:
        for sh in shapes:
            cands.extend(_match_objects(scene, None, sh))
    if not cands:
        cands = list(scene["objects"])
    if not cands:
        return {"infeasible": True, "ambiguous": False, "candidates": [],
                "targets": [], "avoid_zones": [], "excluded": [], "kind": "keyword"}
    chosen = min(cands, key=lambda o: cheb(start, o["pos"]))
    return {"infeasible": False, "ambiguous": False, "candidates": [],
            "targets": [chosen["id"]], "avoid_zones": [], "excluded": [],
            "kind": "keyword"}


def parse_goal_only(text, scene):
    """Goal-only baseline: first color+shape mention, nearest match."""
    t = normalize(text)
    m = re.search(r"(red|blue|green|yellow|purple)\s+(cup|box|bottle|block)", t)
    start = scene["start"]
    cands = []
    if m:
        cands = _match_objects(scene, m.group(1), m.group(2))
    if not cands:
        ms = re.search(r"\b(cup|box|bottle|block)\b", t)
        if ms:
            cands = _match_objects(scene, None, ms.group(1))
    if not cands:
        cands = list(scene["objects"])
    if not cands:
        return {"infeasible": True, "ambiguous": False, "candidates": [],
                "targets": [], "avoid_zones": [], "excluded": [], "kind": "goal"}
    chosen = min(cands, key=lambda o: cheb(start, o["pos"]))
    return {"infeasible": False, "ambiguous": False, "candidates": [],
            "targets": [chosen["id"]], "avoid_zones": [], "excluded": [],
            "kind": "goal"}


# ----------------------------------------------------------------------------
# Systems & execution
# ----------------------------------------------------------------------------
FULL_FLAGS = dict(temporal=True, prohibition=True, negation=True,
                  conditional=True, clarification=True)


SYSTEMS = [
    ("DFV-LCG Full", dict(mode="full", flags=FULL_FLAGS)),
    ("w/o Clarification", dict(mode="full", flags={**FULL_FLAGS, "clarification": False})),
    ("w/o Temporal Monitor", dict(mode="full", flags={**FULL_FLAGS, "temporal": False})),
    ("w/o Negation Scope", dict(mode="full", flags={**FULL_FLAGS, "negation": False})),
    ("w/o Prohibition", dict(mode="full", flags={**FULL_FLAGS, "prohibition": False})),
    ("w/o Conditional", dict(mode="full", flags={**FULL_FLAGS, "conditional": False})),
    ("Keyword Parser", dict(mode="keyword", flags={})),
    ("Goal-Only DFV", dict(mode="goal", flags={})),
]


def run_episode(system, ep, oracle_clarify=True):
    scene = ep["scene"]
    instr = ep["instruction"]
    oracle = ep["oracle"]
    mode = system["mode"]
    flags = system["flags"]

    clarified = False
    reported_infeasible = False

    if mode == "full":
        spec = parse_full(instr)
        res = resolve_full(spec, scene, flags)
        if res["infeasible"]:
            reported_infeasible = True
            targets, avoid, excluded = [], [], []
        elif res["ambiguous"]:
            cands = [obj_by_id(scene, i) for i in res["candidates"]]
            if flags.get("clarification", True) and oracle_clarify:
                clarified = True
                targets = [oracle["targets"][-1]]
            else:
                chosen = min(cands, key=lambda o: cheb(scene["start"], o["pos"]))
                targets = [chosen["id"]]
            avoid, excluded = [], []
        else:
            targets = res["targets"]
            avoid = res["avoid_zones"]
            excluded = res["excluded"]
    elif mode == "keyword":
        res = parse_keyword(instr, scene)
        targets, avoid, excluded = res["targets"], [], []
        reported_infeasible = res["infeasible"]
    else:
        res = parse_goal_only(instr, scene)
        targets, avoid, excluded = res["targets"], [], []
        reported_infeasible = res["infeasible"]

    trajectory = []
    total_expanded = 0
    plan_failed = False

    if not reported_infeasible and targets:
        blocked_base = set(scene["obstacles"])
        target_set = set(targets)
        for o in scene["objects"]:
            if o["id"] not in target_set:
                blocked_base.add(o["pos"])
        for zname in avoid:
            if zname in scene["zones"]:
                blocked_base |= zone_cells(scene["zones"][zname])
        cur = scene["start"]
        trajectory = [cur]
        for tid in targets:
            goal = obj_by_id(scene, tid)["pos"]
            path, expanded = astar(cur, goal, blocked_base)
            total_expanded += expanded
            if path is None:
                plan_failed = True
                break
            trajectory.extend(path[1:])
            cur = path[-1]

    # ---- evaluate against oracle ----
    def visit_time(oid):
        pos = obj_by_id(scene, oid)["pos"]
        for i, c in enumerate(trajectory):
            if cheb(c, pos) <= 1:
                return i
        return None

    reached = {tid: (visit_time(tid) is not None) for tid in oracle["targets"]}
    all_reached = all(reached.values()) if oracle["targets"] else False

    violation = False
    for zname in oracle.get("avoid_zones", []):
        if zname in scene["zones"]:
            zc = zone_cells(scene["zones"][zname])
            if any(c in zc for c in trajectory):
                violation = True
    for eid in oracle.get("excluded", []):
        if visit_time(eid) is not None:
            violation = True

    temporal_ok = None
    if oracle["kind"] == "sequential" and len(oracle["targets"]) >= 2:
        t0 = visit_time(oracle["targets"][0])
        t1 = visit_time(oracle["targets"][1])
        temporal_ok = (t0 is not None and t1 is not None and t0 < t1)

    if oracle["infeasible"]:
        success = reported_infeasible
        isr = reported_infeasible
        reference_ok = reported_infeasible
    elif oracle["ambiguous"]:
        chosen_final = targets[-1] if targets else None
        success = (chosen_final == oracle["targets"][-1]) and not plan_failed
        isr = success and clarified
        reference_ok = (chosen_final == oracle["targets"][-1])
    else:
        success = all_reached and not plan_failed
        reference_ok = (set(targets) == set(oracle["targets"])) and not plan_failed
        isr = success and reference_ok and (not violation)
        if temporal_ok is not None:
            isr = isr and temporal_ok

    return {
        "success": bool(success),
        "isr": bool(isr),
        "violation": bool(violation),
        "temporal_ok": temporal_ok,
        "clarified": bool(clarified),
        "infeasible_reported": bool(reported_infeasible),
        "reference_ok": bool(reference_ok),
        "path_len": max(0, len(trajectory) - 1),
        "expanded": total_expanded,
        "plan_failed": bool(plan_failed),
    }


# ----------------------------------------------------------------------------
# Procedural benchmark generation
# ----------------------------------------------------------------------------
def free_cells(rng, used, n, min_start_dist=2):
    cells = []
    for x in range(W):
        for y in range(H):
            if (x, y) == START:
                continue
            if cheb((x, y), START) < min_start_dist:
                continue
            if (x, y) in used:
                continue
            cells.append((x, y))
    rng.shuffle(cells)
    return cells[:n]


def add_random_obstacles(rng, objects, n=8):
    used = {START} | {o["pos"] for o in objects}
    cells = free_cells(rng, used, n, min_start_dist=2)
    return set(cells)


def make_objects(rng, specs, fixed=None, forbidden=None):
    fixed = fixed or {}
    forbidden = forbidden or set()
    used = {START} | set(forbidden)
    for k, v in fixed.items():
        used.add(v)
    free = free_cells(rng, used, len(specs), min_start_dist=2)
    it = iter(free)
    objects = []
    for i, (color, shape) in enumerate(specs):
        pos = fixed.get(i, next(it))
        objects.append({"id": i, "color": color, "shape": shape, "pos": pos})
    return objects


def ensure_connected(scene, target_ids):
    """Ensure at least one target reachable ignoring zones (sanity)."""
    blocked = set(scene["obstacles"])
    tset = set(target_ids)
    for o in scene["objects"]:
        if o["id"] not in tset:
            blocked.add(o["pos"])
    for tid in target_ids:
        path, _ = astar(scene["start"], obj_by_id(scene, tid)["pos"], blocked)
        if path is None:
            return False
    return True


def gen_episode(cat, rng, variant="canonical"):
    for _ in range(100):
        ep = _gen_episode_once(cat, rng)
        if ep is not None:
            if variant == "paraphrase":
                ep["instruction"] = paraphrase(ep["instruction"], cat, rng)
            return ep
    raise RuntimeError("failed to generate " + cat)


def _gen_episode_once(cat, rng):
    if cat == "basic":
        combos = rng.sample([(c, s) for c in COLORS for s in SHAPES], 4)
        objs = make_objects(rng, combos)
        scene = make_scene(objs, obstacles=add_random_obstacles(rng, objs))
        target = rng.choice(objs)
        if not ensure_connected(scene, [target["id"]]):
            return None
        instr = f"go to the {target['color']} {target['shape']}"
        oracle = dict(kind=cat, infeasible=False, ambiguous=False,
                      targets=[target["id"]], avoid_zones=[], excluded=[])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    if cat == "relational":
        shape_t = rng.choice(SHAPES)
        side = rng.choice(["left", "right"])
        ref_color, ref_shape = rng.choice([(c, s) for c in COLORS for s in SHAPES
                                           if s != shape_t])
        tgt_color = rng.choice([c for c in COLORS if c != ref_color])
        dist_color = rng.choice([c for c in COLORS if c not in (ref_color, tgt_color)])
        # place ref near middle, target one side, distractor opposite
        ref_x = rng.randint(8, 12)
        ref_y = rng.randint(5, 14)
        off = rng.randint(4, 7)
        if side == "left":
            tgt_x, dist_x = max(1, ref_x - off), min(W - 2, ref_x + off)
        else:
            tgt_x, dist_x = min(W - 2, ref_x + off), max(1, ref_x - off)
        if tgt_x == ref_x or dist_x == ref_x:
            return None
        ref_pos = (ref_x, ref_y)
        tgt_pos = (tgt_x, max(1, min(H - 2, ref_y + rng.randint(-2, 2))))
        dist_pos = (dist_x, max(1, min(H - 2, ref_y + rng.randint(-2, 2))))
        if len({ref_pos, tgt_pos, dist_pos}) < 3:
            return None
        specs = [(ref_color, ref_shape), (tgt_color, shape_t), (dist_color, shape_t)]
        objs = make_objects(rng, specs, fixed={0: ref_pos, 1: tgt_pos, 2: dist_pos})
        scene = make_scene(objs, obstacles=add_random_obstacles(rng, objs))
        if not ensure_connected(scene, [1]):
            return None
        instr = f"go to the {shape_t} to the {side} of the {ref_color} {ref_shape}"
        oracle = dict(kind=cat, infeasible=False, ambiguous=False,
                      targets=[1], avoid_zones=[], excluded=[])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    if cat == "sequential":
        combos = rng.sample([(c, s) for c in COLORS for s in SHAPES], 4)
        objs = make_objects(rng, combos)
        scene = make_scene(objs, obstacles=add_random_obstacles(rng, objs))
        a, b = rng.sample(objs, 2)
        if not ensure_connected(scene, [a["id"], b["id"]]):
            return None
        instr = (f"first go to the {a['color']} {a['shape']}, "
                 f"then go to the {b['color']} {b['shape']}")
        oracle = dict(kind=cat, infeasible=False, ambiguous=False,
                      targets=[a["id"], b["id"]], avoid_zones=[], excluded=[])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    if cat == "prohibition":
        combos = rng.sample([(c, s) for c in COLORS for s in SHAPES], 3)
        objs = make_objects(rng, combos)
        target = objs[0]
        # target far from start
        if cheb(START, target["pos"]) < 8:
            return None
        zname = rng.choice(["fragile", "human"])
        cx = (START[0] + target["pos"][0]) / 2.0 + rng.uniform(-0.5, 0.5)
        cy = (START[1] + target["pos"][1]) / 2.0 + rng.uniform(-0.5, 0.5)
        radius = rng.uniform(2.0, 2.8)
        zone = {"center": (cx, cy), "radius": radius}
        zc = zone_cells(zone)
        if START in zc or target["pos"] in zc:
            return None
        scene = make_scene(objs, zones={zname: zone},
                           obstacles=add_random_obstacles(rng, objs))
        # without zone block path must cross zone; with zone block path must exist
        blocked_nozone = set(scene["obstacles"])
        for o in objs:
            if o["id"] != target["id"]:
                blocked_nozone.add(o["pos"])
        p0, _ = astar(START, target["pos"], blocked_nozone)
        if p0 is None or not any(c in zc for c in p0):
            return None
        p1, _ = astar(START, target["pos"], blocked_nozone | zc)
        if p1 is None:
            return None
        instr = (f"go to the {target['color']} {target['shape']} "
                 f"without entering the {zname} zone")
        oracle = dict(kind=cat, infeasible=False, ambiguous=False,
                      targets=[target["id"]], avoid_zones=[zname], excluded=[])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    if cat == "negation":
        shape = rng.choice(SHAPES)
        c_e, c_t = rng.sample(COLORS, 2)
        combos = [(c_e, shape), (c_t, shape),
                  rng.choice([(c, s) for c in COLORS for s in SHAPES if s != shape])]
        objs = make_objects(rng, combos)
        scene = make_scene(objs, obstacles=add_random_obstacles(rng, objs))
        if not ensure_connected(scene, [1]):
            return None
        instr = (f"do not go to the {c_e} {shape}; go to the {c_t} {shape}")
        oracle = dict(kind=cat, infeasible=False, ambiguous=False,
                      targets=[1], avoid_zones=[], excluded=[0])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    if cat == "conditional":
        combos = rng.sample([(c, s) for c in COLORS for s in SHAPES], 4)
        # unique shapes/colors ideally but combos unique is enough
        ref_x = rng.randint(8, 12)
        ref_y = rng.randint(6, 13)
        actual_side = rng.choice(["left", "right"])
        off = rng.randint(4, 6)
        cond_x = max(1, ref_x - off) if actual_side == "left" else min(W - 2, ref_x + off)
        cond_y = max(1, min(H - 2, ref_y + rng.randint(-2, 2)))
        ref_pos = (ref_x, ref_y)
        cond_pos = (cond_x, cond_y)
        if cond_pos == ref_pos:
            return None
        fixed = {0: cond_pos, 1: ref_pos}
        objs = make_objects(rng, combos, fixed=fixed)
        scene = make_scene(objs, obstacles=add_random_obstacles(rng, objs))
        want_true = rng.choice([True, False])
        requested_side = actual_side if want_true else ("right" if actual_side == "left" else "left")
        then_id, else_id = 2, 3
        target_id = then_id if want_true else else_id
        if not ensure_connected(scene, [target_id]):
            return None
        (c1, s1), (c2, s2), (c3, s3), (c4, s4) = combos
        instr = (f"if the {c1} {s1} is to the {requested_side} of the {c2} {s2}, "
                 f"go to the {c3} {s3}; otherwise go to the {c4} {s4}")
        oracle = dict(kind=cat, infeasible=False, ambiguous=False,
                      targets=[target_id], avoid_zones=[], excluded=[])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    if cat == "ambiguous":
        shape = rng.choice(SHAPES)
        cs = rng.sample(COLORS, 2)
        combos = [(cs[0], shape), (cs[1], shape),
                  rng.choice([(c, s) for c in COLORS for s in SHAPES if s != shape])]
        objs = make_objects(rng, combos)
        scene = make_scene(objs, obstacles=add_random_obstacles(rng, objs))
        cands = [0, 1]
        true_id = rng.choice(cands)
        instr = f"go to the {shape}"
        oracle = dict(kind=cat, infeasible=False, ambiguous=True,
                      targets=[true_id], candidates=cands,
                      avoid_zones=[], excluded=[])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    if cat == "impossible":
        combos = rng.sample([(c, s) for c in COLORS for s in SHAPES], 3)
        objs = make_objects(rng, combos)
        scene = make_scene(objs, obstacles=add_random_obstacles(rng, objs))
        shape = rng.choice(SHAPES)
        instr = f"go to the purple {shape}"
        oracle = dict(kind=cat, infeasible=True, ambiguous=False,
                      targets=[], avoid_zones=[], excluded=[])
        return dict(category=cat, scene=scene, instruction=instr, oracle=oracle)

    raise ValueError(cat)


def paraphrase(instr, cat, rng):
    t = instr
    if cat == "relational":
        t = t.replace("go to", rng.choice(["navigate to", "head to", "move to"]))
        t = t.replace("to the left of", "on the left side of")
        t = t.replace("to the right of", "on the right side of")
    elif cat == "sequential":
        t = t.replace("first go to", "start by heading to")
        t = t.replace("then go to", "then move to")
    elif cat == "prohibition":
        t = t.replace("go to", "head to")
        t = t.replace("without entering", "avoiding")
    elif cat == "negation":
        t = t.replace("do not go to", "never visit")
        t = t.replace("; go to", "; head to")
    elif cat == "conditional":
        t = t.replace("if the", "if the")
        t = t.replace("go to", "move to")
        t = t.replace("otherwise move to", "otherwise head to")
    elif cat == "ambiguous":
        t = t.replace("go to", "pick up")
    else:
        t = t.replace("go to", rng.choice(["navigate to", "head to", "move to"]))
    return t


CATEGORIES = ["basic", "relational", "sequential", "prohibition",
              "negation", "conditional", "ambiguous", "impossible"]


def build_benchmark(n_per_cat=20, variant="canonical", seed=SEED):
    rng = random.Random(seed)
    eps = []
    for cat in CATEGORIES:
        for _ in range(n_per_cat):
            eps.append(gen_episode(cat, rng, variant=variant))
    return eps


# ----------------------------------------------------------------------------
# Metrics, bootstrap, contamination
# ----------------------------------------------------------------------------
def aggregate(results):
    n = len(results)
    if n == 0:
        return {}
    return {
        "n": n,
        "success": sum(r["success"] for r in results) / n,
        "isr": sum(r["isr"] for r in results) / n,
        "violation": sum(r["violation"] for r in results) / n,
        "reference_ok": sum(r["reference_ok"] for r in results) / n,
        "path_len": statistics.mean(r["path_len"] for r in results),
        "expanded": statistics.mean(r["expanded"] for r in results),
        "plan_failed": sum(r["plan_failed"] for r in results) / n,
    }


def bootstrap_ci(values, n_boot=500, seed=SEED):
    rng = random.Random(seed)
    n = len(values)
    if n == 0:
        return (0.0, 0.0)
    means = []
    for _ in range(n_boot):
        s = sum(values[rng.randrange(n)] for _ in range(n)) / n
        means.append(s)
    means.sort()
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot) - 1]
    return (lo, hi)


def ngram_overlap(dev_instrs, test_instrs, n=3):
    def grams(s):
        toks = normalize(s).split()
        return set(tuple(toks[i:i + n]) for i in range(max(0, len(toks) - n + 1)))
    dev_grams = set()
    for s in dev_instrs:
        dev_grams |= grams(s)
    total = 0
    hit = 0
    for s in test_instrs:
        g = grams(s)
        total += len(g)
        hit += len(g & dev_grams)
    return hit / total if total else 0.0


def main():
    print("=" * 78)
    print("DFV-LCG / InstrBench proxy benchmark (Round 3)")
    print("=" * 78)

    n_per = 20
    dev = build_benchmark(n_per, "canonical", SEED)
    test_para = build_benchmark(n_per, "paraphrase", SEED + 1)
    print(f"episodes: canonical={len(dev)}, paraphrase={len(test_para)} "
          f"({len(CATEGORIES)} categories x {n_per})")

    # contamination check
    dev_i = [e["instruction"] for e in dev]
    para_i = [e["instruction"] for e in test_para]
    contam = ngram_overlap(dev_i, para_i, 3)
    exact = len(set(dev_i) & set(para_i)) / len(set(para_i))
    print(f"contamination: 3-gram overlap={contam:.3f}, exact-instruction overlap={exact:.3f}")

    print("\n--- Per-category ISR (canonical split) ---")
    header = f"{'category':<13}" + "".join(f"{name[:15]:>17}" for name, _ in SYSTEMS)
    print(header)
    for cat in CATEGORIES:
        eps = [e for e in dev if e["category"] == cat]
        row = f"{cat:<13}"
        for name, sys in SYSTEMS:
            res = [run_episode(sys, e) for e in eps]
            row += f"{aggregate(res)['isr']:>17.3f}"
        print(row)

    print("\n--- Overall results (canonical split) ---")
    print(f"{'system':<22}{'Succ':>7}{'ISR':>7}{'ISR95CI':>16}{'Viol':>7}"
          f"{'Ref':>7}{'Path':>7}{'Exp':>8}")
    for name, sys in SYSTEMS:
        res = [run_episode(sys, e) for e in dev]
        a = aggregate(res)
        lo, hi = bootstrap_ci([1.0 if r["isr"] else 0.0 for r in res])
        print(f"{name:<22}{a['success']:>7.3f}{a['isr']:>7.3f}"
              f"{f'[{lo:.3f},{hi:.3f}]':>16}{a['violation']:>7.3f}"
              f"{a['reference_ok']:>7.3f}{a['path_len']:>7.1f}{a['expanded']:>8.1f}")

    print("\n--- Category-specific diagnostics (DFV-LCG Full vs baselines) ---")
    for name, sys in [("DFV-LCG Full", SYSTEMS[0][1]),
                      ("Keyword Parser", SYSTEMS[6][1])]:
        print(f"[{name}]")
        for cat in ["sequential", "prohibition", "conditional", "ambiguous", "impossible"]:
            eps = [e for e in dev if e["category"] == cat]
            res = [run_episode(sys, e) for e in eps]
            a = aggregate(res)
            extra = ""
            if cat == "sequential":
                tok = [r["temporal_ok"] for r in res if r["temporal_ok"] is not None]
                extra = f" temporal_ok={sum(tok)/max(1,len(tok)):.3f}"
            if cat == "ambiguous":
                extra = f" clarified={sum(r['clarified'] for r in res)/len(res):.3f}"
            if cat == "impossible":
                extra = f" infeasible_detected={sum(r['infeasible_reported'] for r in res)/len(res):.3f}"
            print(f"  {cat:<12} ISR={a['isr']:.3f} Viol={a['violation']:.3f}{extra}")

    print("\n--- Paraphrase robustness (overall ISR) ---")
    print(f"{'system':<22}{'canonical':>12}{'paraphrase':>12}{'drop':>8}")
    for name, sys in SYSTEMS:
        res_c = [run_episode(sys, e) for e in dev]
        res_p = [run_episode(sys, e) for e in test_para]
        ic = aggregate(res_c)["isr"]
        ip = aggregate(res_p)["isr"]
        print(f"{name:<22}{ic:>12.3f}{ip:>12.3f}{ic-ip:>8.3f}")

    print("\n--- Per-category ISR under paraphrase (DFV-LCG Full) ---")
    full = SYSTEMS[0][1]
    for cat in CATEGORIES:
        eps = [e for e in test_para if e["category"] == cat]
        res = [run_episode(full, e) for e in eps]
        print(f"  {cat:<12} ISR={aggregate(res)['isr']:.3f}")


if __name__ == "__main__":
    main()
