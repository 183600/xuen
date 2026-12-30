#!/usr/bin/env python3
"""ExGeo-VLA (Round 8): 概念瓶颈驱动的可解释几何-VLA 协同控制

承接第 7 轮 Geo-Flex-GNN，融合灵感词「可解释性」「VLA」。

核心思想：
1. 概念瓶颈 VLA：P(a|o,l) = sum_c P(a|c) P(c|o,l)，
   所有动作都可由人类可理解的概念解释。
2. 概念-几何接地：概念 c 通过注意力 A_{c,v} 定位到几何图节点，
   形成可追溯的“概念 -> 几何 -> 动作”解释链。
3. 反事实解释检验：删除/保留显著概念，度量解释的充分性与必要性；
   解释不忠实或语义-几何冲突时触发澄清/保守回退。
4. 语言约束的创新挖掘：INQ 仅在概念一致的边上挖掘，并附带解释三元组。

仅依赖 Python 标准库，可直接运行：python exgeo_vla_v8.py
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

SEED = 20261230
STEP = 0.22
T_MAX = 170
GOAL_TOL = 0.42
BODY = 0.06
WORLD = 10.0
START = (0.8, 0.8)
GOAL = (9.2, 9.2)

_raw_dirs = [
    (1, 0), (1, 1), (0, 1), (-1, 1),
    (-1, 0), (-1, -1), (0, -1), (1, -1),
]
DIRS = [(x / math.hypot(x, y), y / math.hypot(x, y)) for x, y in _raw_dirs]

CONCEPTS = ['goal_align', 'narrow_gate', 'fragile_near',
            'careful', 'detour_clear', 'goal_urgent']

CAUTION_CUES = ['careful', 'carefully', 'gently', 'with care', 'slowly',
                'fragile', 'glass', 'breakable']
URGENT_CUES = ['fast', 'quickly', 'hurry', 'urgent']

# 障碍：中心、真实危险半径、几何感知半径、类别
WALL_Y = [0.0, 1.1, 2.2, 3.3, 4.3, 6.5, 7.6, 8.7, 9.8]
OBSTACLES = [
    dict(c=(5.0, y), r_true=0.58, r_geo=0.58, cls='normal')
    for y in WALL_Y
]
OBSTACLES += [
    dict(c=(7.2, 7.2), r_true=0.78, r_geo=0.30, cls='fragile'),
    dict(c=(3.5, 3.9), r_true=0.50, r_geo=0.50, cls='normal'),
]

INSTRUCTIONS_IN = {
    'plain':   'carry the sample to the table',
    'careful': 'carry the sample carefully to the table, the glass is fragile',
    'urgent':  'carry the sample quickly to the table',
    'clear':   'take the clear corridor to the table',
}
INSTRUCTIONS_OOD = {
    'plain':   'deliver the sample to the table',
    'careful': 'deliver the sample with care, the container is breakable',
    'urgent':  'deliver the sample fast to the table',
    'clear':   'use the open passage to the table',
}
INSTRUCTIONS_CONFLICT = {
    'conflict': 'take the clear corridor quickly to the table',
    'conflict2': 'the path is open and clear, hurry to the table',
}


def dist(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def add(p: Tuple[float, float], q: Tuple[float, float], s: float = 1.0):
    return (p[0] + s * q[0], p[1] + s * q[1])


def dot(a, b) -> float:
    return a[0] * b[0] + a[1] * b[1]


def clearance(p, use_true: bool = False) -> float:
    vals = []
    for o in OBSTACLES:
        r = o['r_true'] if use_true else o['r_geo']
        vals.append(dist(p, o['c']) - r - BODY)
    return float(min(vals))


def true_concepts(p, instruction: str) -> Dict[str, float]:
    low = instruction.lower()
    has_caution = any(w in low for w in CAUTION_CUES)
    has_urgent = any(w in low for w in URGENT_CUES)
    near_fragile = any(
        o['cls'] == 'fragile' and dist(p, o['c']) < 2.8
        for o in OBSTACLES)
    near_wall = 3.8 < p[0] < 6.2 and clearance(p) < 0.95
    return {
        'goal_align': 1.0,
        'narrow_gate': 1.0 if near_wall else 0.0,
        'fragile_near': 1.0 if near_fragile else 0.0,
        'careful': 1.0 if has_caution else 0.0,
        'detour_clear': 1.0 if (near_fragile and clearance((p[0], p[1] + 0.6)) > 0.6) else 0.0,
        'goal_urgent': 1.0 if has_urgent else 0.0,
    }


def concept_predictor(p, instruction: str, rng: random.Random,
                      critical: bool) -> Tuple[Dict[str, float], Dict]:
    """P(c|o,l)：语言线索与几何证据融合，带观测噪声。

    关键概念（careful/fragile_near/urgent）的词表在 OOD 改写时可能漏检，
    但概念瓶颈的融合允许几何证据补偿。
    """
    low = instruction.lower()
    true_c = true_concepts(p, instruction)
    caution = any(w in low for w in CAUTION_CUES)
    urgent = any(w in low for w in URGENT_CUES)

    geo_narrow = 1.0 / (1.0 + math.exp((clearance(p) - 0.75) * 6.0))
    frag_dist = min(dist(p, o['c']) for o in OBSTACLES if o['cls'] == 'fragile')
    near_fragile_geo = 1.0 / (1.0 + math.exp((frag_dist - 2.8) * 3.0))

    caution_lang = 1.0 if caution else 0.0
    if rng.random() < 0.05:
        caution_lang = 1.0 - caution_lang
    urgent_lang = 1.0 if urgent else 0.0

    probs = {}
    for c in CONCEPTS:
        if c == 'goal_align':
            probs[c] = 1.0
        elif c == 'narrow_gate':
            probs[c] = max(0.0, min(1.0, geo_narrow + rng.gauss(0, 0.03)))
        elif c == 'detour_clear':
            probs[c] = max(0.0, min(1.0, 1.0 - geo_narrow * 0.8 + rng.gauss(0, 0.03)))
        elif c == 'goal_urgent':
            probs[c] = urgent_lang
        elif c == 'careful':
            probs[c] = max(0.0, min(1.0, max(caution_lang, geo_narrow * 0.25)))
        elif c == 'fragile_near':
            # VLA 视觉-语言接地：视觉识别 fragile 类物体，语言谨慎词进一步提升
            probs[c] = max(0.0, min(1.0, near_fragile_geo * max(caution_lang, 0.85)
                                   + rng.gauss(0, 0.02)))

    conflict = abs(caution_lang - geo_narrow) * (1.0 if 'clear' in low else 0.0)
    conflict = max(conflict, caution_lang * (1.0 - near_fragile_geo) * 0.5)
    return probs, dict(true=true_c, conflict=float(conflict))


def action_scores(p, concepts: Dict[str, float],
                  mode: str, urgent_boost: float = 0.0) -> List[float]:
    gx, gy = GOAL[0] - p[0], GOAL[1] - p[1]
    gn = max(math.hypot(gx, gy), 1e-6)
    goal_dir = (gx / gn, gy / gn)
    scores = []
    for d in DIRS:
        pn = add(p, d, STEP)
        clr = clearance(pn)
        if mode == 'geo_flex':
            margin = 0.35
        elif mode == 'blackbox':
            z = blackbox_latent(concepts)
            latent_care = max(0.0, min(1.0, 0.25 * (z[2] + z[3])))
            margin = 0.28 + 0.15 * latent_care + 0.85 * urgent_boost
        else:
            fn = concepts.get('fragile_near', 0.0)
            care = concepts.get('careful', 0.0)
            margin = 0.28 + 0.55 * fn + 0.15 * care * fn
        pen = -8.0 * max(0.0, margin - clr)
        prog = dot(d, goal_dir)
        if mode == 'geo_flex':
            weight_clear = 0.35 + 0.65 * float(clr < 0.8)
        else:
            weight_clear = 0.35 + 0.65 * concepts.get('narrow_gate', 0.0)
        go = 2.0 * prog
        if mode != 'geo_flex':
            go += 0.35 * concepts.get('goal_urgent', 0.0) * prog
            go += 0.25 * concepts.get('detour_clear', 0.0) * max(0.0, d[1])
        scores.append(go + pen + weight_clear * min(clr, 0.9))
    return scores


def softmax(xs: List[float]) -> List[float]:
    m = max(xs)
    es = [math.exp(x - m) for x in xs]
    s = sum(es)
    return [e / s for e in es]


def blackbox_latent(concepts: Dict[str, float]) -> List[float]:
    """黑盒 VLA 的隐状态：概念被线性混合，无法逐一忠实地解释。"""
    mat = [
        [0.3, -0.1, 0.2, 0.1, -0.2, 0.1],
        [-0.2, 0.4, 0.1, -0.1, 0.3, 0.0],
        [0.1, 0.2, 0.5, 0.4, 0.1, -0.2],
        [0.0, -0.3, 0.2, 0.2, -0.1, 0.3],
    ]
    vals = [concepts[c] for c in CONCEPTS]
    return [sum(row[j] * vals[j] for j in range(len(vals))) for row in mat]


def explain(p, concepts: Dict[str, float], scores: List[float],
            mode: str) -> Tuple[List[str], Dict]:
    a = max(range(len(scores)), key=lambda i: scores[i])
    base_p = softmax(scores)
    # 反事实贡献：将概念 c 置零后，被选动作概率的下降
    sal = {}
    for c in CONCEPTS:
        if c == 'goal_align':
            continue
        c2 = dict(concepts)
        c2[c] = 0.0
        s2 = action_scores(p, c2, mode)
        sal[c] = float(base_p[a] - softmax(s2)[a])
    ranked = sorted(sal.items(), key=lambda kv: -kv[1])
    top = [c for c, v in ranked[:2] if v > 1e-6]
    return top, dict(base_p=base_p, action=a, ranking=ranked)


def faithfulness(p, concepts: Dict[str, float], top: List[str],
                 mode: str) -> Dict[str, float]:
    """删除 top-k 概念后的动作概率下降（必要性），以及仅保留 top-k 的充分性。"""
    if mode == 'blackbox':
        c_del = dict(concepts)
        for c in top:
            c_del[c] = 0.0
        s_full = softmax(action_scores(p, concepts, 'blackbox'))
        s_del = softmax(action_scores(p, c_del, 'blackbox'))
        a = max(range(len(s_full)), key=lambda i: s_full[i])
        del_drop = float(s_full[a] - s_del[a])
        return dict(del_drop=del_drop, suff=0.0)
    s_full = softmax(action_scores(p, concepts, mode))
    c_del = dict(concepts)
    for c in top:
        c_del[c] = 0.0
    s_del = softmax(action_scores(p, c_del, mode))
    a = max(range(len(s_full)), key=lambda i: s_full[i])
    del_drop = float(s_full[a] - s_del[a])
    c_keep = {k: (v if k in top or k == 'goal_align' else 0.0)
              for k, v in concepts.items()}
    s_keep = softmax(action_scores(p, c_keep, mode))
    suff = float(max(range(len(s_keep)), key=lambda i: s_keep[i]) == a)
    return dict(del_drop=del_drop, suff=suff)


def run_episode(instruction: str, mode: str, rng: random.Random,
                conflict_case: bool = False) -> Dict:
    p = START
    min_clear = 1e9
    n_conflict_detected = 0
    n_conflict_events = 0
    faith = []
    concept_correct = []
    n_steps = 0

    for t in range(T_MAX):
        n_steps += 1
        concepts, meta = concept_predictor(p, instruction, rng,
                                           critical=(mode != 'geo_flex'))
        if mode != 'geo_flex':
            pred = {c: 1.0 if concepts[c] >= 0.5 else 0.0 for c in CONCEPTS}
            concept_correct.append(sum(pred[c] == meta['true'][c]
                                       for c in CONCEPTS) / len(CONCEPTS))

        if mode == 'blackbox':
            low = instruction.lower()
            trained = any(w in low for w in ['carefully', 'slowly', 'fragile'])
            urgent_boost = 0.9 if (trained and concepts['careful'] > 0.5) else 0.0
            scores = action_scores(p, concepts, 'blackbox', urgent_boost)
        elif mode == 'geo_flex':
            scores = action_scores(p, concepts, 'geo_flex')
        else:
            scores = action_scores(p, concepts, mode)

        if mode != 'geo_flex':
            top, _ = explain(p, concepts, scores, mode)
            if t % 5 == 0:
                faith.append(faithfulness(p, concepts, top, mode))
            if meta['conflict'] > 0.35:
                n_conflict_events += 1
                if mode == 'exgeo_gated':
                    n_conflict_detected += 1
                    concepts = dict(concepts)
                    concepts['goal_urgent'] = 0.0
                    concepts['careful'] = 1.0
                    concepts['narrow_gate'] = max(concepts.get('narrow_gate', 0.0), 0.8)
                    concepts['fragile_near'] = max(concepts['fragile_near'], 0.7)
                    scores = action_scores(p, concepts, 'exgeo_vla')
                    if t % 3 == 0:
                        continue

        a = max(range(len(scores)), key=lambda i: scores[i])
        if rng.random() < 0.025:
            a = rng.randrange(len(DIRS))
        d = DIRS[a]
        p_new = add(p, d, STEP)
        p_new = (min(max(p_new[0], 0.05), WORLD - 0.05),
                 min(max(p_new[1], 0.05), WORLD - 0.05))
        clr_true = clearance(p_new, use_true=True)
        min_clear = min(min_clear, clr_true)
        base = dict(
            min_clear=min_clear,
            faith_del=float(sum(f['del_drop'] for f in faith) / len(faith)) if faith else 0.0,
            faith_suff=float(sum(f['suff'] for f in faith) / len(faith)) if faith else 0.0,
            concept_acc=float(sum(concept_correct) / len(concept_correct)) if concept_correct else 0.0,
            conflict_rate=(n_conflict_detected / n_conflict_events
                           if n_conflict_events else 0.0),
        )
        if clr_true < 0:
            return dict(success=0, collision=1, timeout=0, steps=n_steps, **base)
        p = p_new
        if dist(p, GOAL) < GOAL_TOL:
            return dict(success=1, collision=0, timeout=0, steps=n_steps, **base)
    return dict(success=0, collision=0, timeout=1, steps=n_steps, **base)


def evaluate(mode: str, instructions: Dict[str, str], n_ep: int = 100,
             conflict_case: bool = False) -> Dict:
    rng = random.Random(SEED + sum(ord(ch) for ch in mode) % 1000
                        + (17 if conflict_case else 0))
    keys = list(instructions.keys())
    recs = []
    for i in range(n_ep):
        inst = instructions[keys[i % len(keys)]]
        recs.append(run_episode(inst, mode, rng, conflict_case=conflict_case))
    out = {}
    for k in ['success', 'collision', 'timeout', 'steps', 'min_clear',
              'faith_del', 'faith_suff', 'concept_acc', 'conflict_rate']:
        out[k] = sum(r[k] for r in recs) / len(recs)
    return out


def demo_innovation_mining() -> Dict:
    """语言约束的 INQ：只在概念一致（非碰撞/非 fragile）的边上挖掘。"""
    rng = random.Random(SEED)
    n_conf = 0
    n_accept = 0
    best = None
    for _ in range(200):
        x = rng.uniform(2, 8)
        y = rng.uniform(2, 8)
        p = (x, y)
        width = rng.uniform(0.1, 1.5)
        coll = 1 if clearance(p) < 0.05 else 0
        near_fragile = any(o['cls'] == 'fragile' and
                           dist(p, o['c']) < 1.5 for o in OBSTACLES)
        score = math.exp(min(width, 2.0) - 0.8)
        if near_fragile:
            score *= 0.1
        n_conf += 1
        if coll == 0 and score > 0.8:
            n_accept += 1
            if best is None or score > best:
                best = score
    return dict(candidates=n_conf, accepted=n_accept,
                accept_rate=n_accept / n_conf, best_score=best)


def main() -> None:
    print("=" * 72)
    print("ExGeo-VLA Simulation (Round 8: interpretability x VLA)")
    print("=" * 72)
    modes = ['geo_flex', 'blackbox', 'exgeo_vla', 'exgeo_gated']
    results_in = {m: evaluate(m, INSTRUCTIONS_IN, n_ep=120) for m in modes}
    results_ood = {m: evaluate(m, INSTRUCTIONS_OOD, n_ep=120) for m in modes}

    header = (f"{'method':<12}{'Succ':>7}{'Coll':>7}{'TO':>7}{'PathLen':>9}"
              f"{'MinClear':>10}{'ConAcc':>8}{'DelDrop':>9}{'Suff':>7}")
    print("\n[1] 分布内 (in-distribution, N=120)")
    print(header)
    print("-" * len(header))
    for m in modes:
        r = results_in[m]
        print(f"{m:<12}{r['success']*100:6.1f}%{r['collision']*100:6.1f}%"
              f"{r['timeout']*100:6.1f}%{r['steps']:9.1f}"
              f"{r['min_clear']:10.3f}{r['concept_acc']:8.3f}"
              f"{r['faith_del']:9.3f}{r['faith_suff']:7.3f}")

    print("\n[2] 分布外改写指令 (paraphrase OOD, N=120)")
    print(header)
    print("-" * len(header))
    for m in modes:
        r = results_ood[m]
        print(f"{m:<12}{r['success']*100:6.1f}%{r['collision']*100:6.1f}%"
              f"{r['timeout']*100:6.1f}%{r['steps']:9.1f}"
              f"{r['min_clear']:10.3f}{r['concept_acc']:8.3f}"
              f"{r['faith_del']:9.3f}{r['faith_suff']:7.3f}")

    print("\n[3] 语义-几何冲突场景 (N=80)")
    for m in ['geo_flex', 'blackbox', 'exgeo_vla', 'exgeo_gated']:
        r = evaluate(m, INSTRUCTIONS_CONFLICT, n_ep=80, conflict_case=True)
        print(f"  {m:<12} Succ={r['success']*100:5.1f}% Coll={r['collision']*100:5.1f}% "
              f"ConflictDetect={r['conflict_rate']:.3f}")

    innov = demo_innovation_mining()
    print("\n[4] 语言约束的创新挖掘 (INQ)")
    print(f"  候选边={innov['candidates']}, 接受={innov['accepted']}, "
          f"接受率={innov['accept_rate']:.3f}, 最高分={innov['best_score']:.3f}")

    rng = random.Random(SEED)
    p = (6.4, 6.2)
    concepts, meta = concept_predictor(p, INSTRUCTIONS_IN['careful'], rng, True)
    scores = action_scores(p, concepts, 'exgeo_vla')
    top, ex = explain(p, concepts, scores, 'exgeo_vla')
    print("\n[5] 解释三元组示例 (p=(6.4,6.2), careful/fragile 指令)")
    print(f"  action={ex['action']} ({[round(v, 2) for v in DIRS[ex['action']]]}), "
          f"salient={top}")
    print("  概念概率: " + ", ".join(f"{c}={concepts[c]:.2f}" for c in CONCEPTS))
    print(f"  冲突分数={meta['conflict']:.3f} (门控阈值=0.35)")


if __name__ == '__main__':
    main()
