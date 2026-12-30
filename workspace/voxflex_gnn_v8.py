#!/usr/bin/env python3
"""VoxFlex-GNN: 语音交互与通用机器人的语用-几何双接地框架
第 8 轮灵感循环产物 - 承接第 7 轮 Geo-Flex-GNN

核心创新:
1. 语用-几何接地图 (Pragmatic-Geometric Grounding Graph, PGG)
2. 通用技能基 + 跨形态技能先验
3. 基于价值信息 (VOI) 的最小澄清决策
4. 风险敏感的语音安全门控

本文件使用纯 Python 标准库，可直接运行。
"""

import math
import random
from collections import defaultdict
from typing import Dict, List, Tuple

# ----------------------------- 世界与机器人配置 -----------------------------

ACTIONS = ['pick', 'place', 'press', 'inspect', 'handover']
ACTION_PRIOR = {'pick': 0.28, 'place': 0.20, 'press': 0.12,
                'inspect': 0.14, 'handover': 0.26}
ACTION_SEVERITY = {'pick': 0.30, 'place': 0.30, 'press': 0.60,
                   'inspect': 0.10, 'handover': 0.45}
TARGET_ACTIONS = {'place', 'handover'}

OBJECTS = [
    dict(id='red_cup',      color='red',   shape='cup',    pos=(2.0, 2.2), sev=0.10),
    dict(id='blue_cup',     color='blue',  shape='cup',    pos=(2.8, 2.0), sev=0.10),
    dict(id='red_block',    color='red',   shape='block',  pos=(4.0, 3.0), sev=0.25),
    dict(id='clear_bottle', color='clear', shape='bottle', pos=(1.6, 4.0), sev=0.80),
    dict(id='red_button',   color='red',   shape='button', pos=(5.0, 1.2), sev=0.60),
    dict(id='blue_box',     color='blue',  shape='box',    pos=(3.6, 4.4), sev=0.20),
]
OBJ_BY_ID = {o['id']: o for o in OBJECTS}

TARGETS = [
    dict(id='table',  pos=(3.0, 3.4)),
    dict(id='shelf',  pos=(7.0, 5.0)),
    dict(id='person', pos=(8.0, 8.0)),
]
TGT_BY_ID = {t['id']: t for t in TARGETS}

OBSTACLES = [
    dict(x=3.0, y=2.0, w=1.0, h=2.0),
    dict(x=6.0, y=5.0, w=2.0, h=1.0),
]

ROBOTS = {
    'fixed_arm': dict(home=(2.0, 2.5), reach=3.5,
                      skills={'pick', 'place', 'inspect'}, sigma=0.0),
    'mobile':    dict(home=(1.0, 1.0), reach=12.0,
                      skills={'pick', 'place', 'inspect', 'handover'}, sigma=0.15),
    'humanoid':  dict(home=(1.2, 1.2), reach=12.0,
                      skills={'pick', 'place', 'press', 'inspect', 'handover'}, sigma=0.30),
}

# ----------------------------- 候选任务集合 -----------------------------


def build_candidates() -> List[Dict]:
    cands = []
    for a in ACTIONS:
        for o in OBJECTS:
            if a in TARGET_ACTIONS:
                for t in TARGETS:
                    cands.append(dict(action=a, obj=o['id'], tgt=t['id']))
            else:
                cands.append(dict(action=a, obj=o['id'], tgt=None))
    return cands


CANDIDATES = build_candidates()
N_CAND = len(CANDIDATES)
CAND_INDEX = {i: c for i, c in enumerate(CANDIDATES)}


def dist2(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def segment_hits_rect(p0, p1, rect, steps=12) -> bool:
    for k in range(1, steps):
        s = k / steps
        x = p0[0] + s * (p1[0] - p0[0])
        y = p0[1] + s * (p1[1] - p0[1])
        if (rect['x'] <= x <= rect['x'] + rect['w'] and
                rect['y'] <= y <= rect['y'] + rect['h']):
            return True
    return False


def visible_from(home, pos) -> bool:
    return not any(segment_hits_rect(home, pos, r) for r in OBSTACLES)


def geom_score(cand: Dict, robot_name: str) -> float:
    r = ROBOTS[robot_name]
    home = r['home']
    o = OBJ_BY_ID[cand['obj']]
    d_obj = dist2(home, o['pos'])
    reachable = d_obj <= r['reach'] and visible_from(home, o['pos'])
    g_obj = math.exp(-d_obj / 4.0) if reachable else 0.02
    if cand['action'] in TARGET_ACTIONS:
        t = TGT_BY_ID[cand['tgt']]
        d_t = dist2(home, t['pos'])
        t_reach = d_t <= r['reach']
        d_ot = dist2(o['pos'], t['pos'])
        g_tgt = math.exp(-d_ot / 5.0) if t_reach else 0.02
        return max(1e-4, g_obj * g_tgt)
    return max(1e-4, g_obj)


def skill_prior(cand: Dict, robot_name: str) -> float:
    r = ROBOTS[robot_name]
    a = cand['action']
    o = OBJ_BY_ID[cand['obj']]
    if a not in r['skills']:
        return 0.002
    if a == 'press' and o['shape'] != 'button':
        return 0.01
    return 1.0


def task_risk(cand: Dict) -> float:
    val = ACTION_SEVERITY[cand['action']] * (0.5 + OBJ_BY_ID[cand['obj']]['sev'])
    return min(1.0, val)


def task_prior(cand: Dict) -> float:
    a = cand['action']
    n = len(TARGETS) if a in TARGET_ACTIONS else 1
    return ACTION_PRIOR[a] / (len(OBJECTS) * n)


# ----------------------------- 语言观测模型 -----------------------------


def lang_cost(true_c: Dict, cand: Dict) -> float:
    cost = 0.0
    if cand['action'] != true_c['action']:
        cost += 1.6
    if cand['obj'] != true_c['obj']:
        o1, o2 = OBJ_BY_ID[true_c['obj']], OBJ_BY_ID[cand['obj']]
        if o1['shape'] == o2['shape']:
            cost += 0.9
        elif o1['color'] == o2['color']:
            cost += 1.1
        else:
            cost += 2.0
    if true_c['action'] in TARGET_ACTIONS:
        if cand['action'] in TARGET_ACTIONS and cand['tgt'] != true_c['tgt']:
            cost += 1.2
    return cost


def softmax(logits: List[float]) -> List[float]:
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return [e / s for e in exps]


def language_observations(true_c: Dict, noise_std: float, rng: random.Random) -> List[float]:
    temp = 0.8
    logits = []
    for c in CANDIDATES:
        logits.append(math.log(task_prior(c))
                      - lang_cost(true_c, c) / temp
                      + noise_std * rng.gauss(0.0, 1.0))
    return softmax(logits)


# ----------------------------- VoxFlex-GNN 推理与澄清 -----------------------------


class VoxFlexAgent:
    def __init__(self, robot_name: str, use_geo: bool = True,
                 use_skill: bool = True, active_clarify: bool = True,
                 safety_gate: bool = True, max_clarify: int = 2,
                 tau_H: float = 0.50, tau_risk: float = 0.50,
                 tau_conf: float = 0.55, query_cost: float = 0.10,
                 rho: float = 0.88, rho_confirm: float = 0.95):
        self.robot = robot_name
        self.use_geo = use_geo
        self.use_skill = use_skill
        self.active_clarify = active_clarify
        self.safety_gate = safety_gate
        self.max_clarify = max_clarify
        self.tau_H = tau_H
        self.tau_risk = tau_risk
        self.tau_conf = tau_conf
        self.query_cost = query_cost
        self.rho = rho
        self.rho_confirm = rho_confirm

        self.geo = [geom_score(c, robot_name) for c in CANDIDATES]
        self.skill = [skill_prior(c, robot_name) for c in CANDIDATES]
        self.risk = [task_risk(c) for c in CANDIDATES]
        self.p0 = [task_prior(c) for c in CANDIDATES]

    def posterior(self, p_lang: List[float]) -> List[float]:
        q = []
        for i in range(N_CAND):
            v = p_lang[i]
            if self.use_geo:
                v *= self.geo[i]
            if self.use_skill:
                v *= self.skill[i]
            q.append(v)
        s = sum(q)
        if s <= 0:
            return list(p_lang)
        return [v / s for v in q]

    @staticmethod
    def entropy(q: List[float]) -> float:
        total = 0.0
        for v in q:
            if v > 1e-12:
                total -= v * math.log(v)
        return total

    @staticmethod
    def bayes_loss(q: List[float], risk: List[float]) -> Tuple[float, int]:
        best_loss, best_d = float('inf'), 0
        for d in range(len(q)):
            loss = (1.0 - q[d]) * (1.0 + 2.0 * risk[d])
            if loss < best_loss:
                best_loss, best_d = loss, d
        return best_loss, best_d

    @staticmethod
    def argmax(vals: List[float]) -> int:
        best_i, best_v = 0, vals[0]
        for i, v in enumerate(vals):
            if v > best_v:
                best_i, best_v = i, v
        return best_i

    def _slot_query_voi(self, q: List[float], support: List[int], slot: str):
        groups = defaultdict(list)
        for idx in support:
            groups[CAND_INDEX[idx][slot]].append(idx)
        vals = list(groups.keys())
        if len(vals) <= 1:
            return -float('inf'), None
        m = len(vals)
        L_before, _ = self.bayes_loss(q, self.risk)
        exp_after = 0.0
        for a in vals:
            pa = 0.0
            qa = [0.0] * N_CAND
            for v in vals:
                p_a_given_v = self.rho if a == v else (1.0 - self.rho) / (m - 1)
                for idx in groups[v]:
                    pa += q[idx] * p_a_given_v
                    qa[idx] = q[idx] * p_a_given_v
            if pa <= 1e-12:
                continue
            qa = [v / pa for v in qa]
            La, _ = self.bayes_loss(qa, self.risk)
            exp_after += pa * La
        voi = L_before - exp_after - self.query_cost
        return voi, slot

    def choose_query(self, q: List[float]):
        support = [i for i, v in enumerate(q) if v > 1e-4]
        if len(support) <= 1:
            return None, -float('inf')
        best_voi, best_slot = -float('inf'), None
        for slot in ('action', 'obj', 'tgt'):
            if slot == 'tgt':
                if not any(CAND_INDEX[i]['action'] in TARGET_ACTIONS for i in support):
                    continue
            voi, s = self._slot_query_voi(q, support, slot)
            if voi > best_voi:
                best_voi, best_slot = voi, s
        return best_slot, best_voi

    def _answer_slot(self, true_c: Dict, slot: str, support: List[int],
                     rng: random.Random):
        vals = sorted({CAND_INDEX[i][slot] for i in support}, key=lambda v: str(v))
        true_val = true_c[slot]
        if len(vals) == 1:
            return true_val
        if rng.random() < self.rho:
            return true_val
        others = [v for v in vals if v != true_val]
        return others[rng.randrange(len(others))]

    def act(self, p_lang: List[float], true_i: int, rng: random.Random) -> Dict:
        q = self.posterior(p_lang)
        turns = 0
        asked = []

        while self.active_clarify and turns < self.max_clarify:
            L, d_hat = self.bayes_loss(q, self.risk)
            H = self.entropy(q)
            risk_hat = self.risk[d_hat]
            if H <= self.tau_H and risk_hat <= self.tau_risk:
                break
            slot, voi = self.choose_query(q)
            if slot is None or voi <= 0.0:
                break
            support = [i for i, v in enumerate(q) if v > 1e-4]
            ans = self._answer_slot(CAND_INDEX[true_i], slot, support, rng)
            vals = sorted({CAND_INDEX[i][slot] for i in support}, key=lambda v: str(v))
            m = len(vals)
            new_q = [0.0] * N_CAND
            for idx in support:
                v = CAND_INDEX[idx][slot]
                p_a_given_v = self.rho if ans == v else (1.0 - self.rho) / max(1, m - 1)
                new_q[idx] = q[idx] * p_a_given_v
            s = sum(new_q)
            q = [v / s for v in new_q] if s > 0 else q
            turns += 1
            asked.append(slot)

        L, d_hat = self.bayes_loss(q, self.risk)
        H = self.entropy(q)
        conf = q[d_hat]
        risk_hat = self.risk[d_hat]

        execute = True
        confirmed = False
        if self.safety_gate:
            if risk_hat > self.tau_risk:
                if self.active_clarify:
                    if d_hat == true_i:
                        p_yes = self.rho_confirm
                    else:
                        p_yes = (1.0 - self.rho_confirm) * 0.25
                    if rng.random() < p_yes:
                        confirmed = True
                        execute = True
                    else:
                        execute = False
                else:
                    execute = False
            elif conf < self.tau_conf:
                execute = False

        return dict(decision=d_hat, execute=execute, turns=turns,
                    asked=asked, entropy=H, risk=risk_hat,
                    confidence=conf, confirmed=confirmed, loss=L)


# ----------------------------- 仿真主循环 -----------------------------


def sample_true_task(robot_name: str, rng: random.Random) -> int:
    feasible = []
    for i, c in enumerate(CANDIDATES):
        if c['action'] not in ROBOTS[robot_name]['skills']:
            continue
        if geom_score(c, robot_name) <= 0.05:
            continue
        if c['action'] == 'press' and OBJ_BY_ID[c['obj']]['shape'] != 'button':
            continue
        feasible.append(i)
    weights = [task_prior(CANDIDATES[i]) for i in feasible]
    r = rng.random() * sum(weights)
    acc = 0.0
    for i, w in zip(feasible, weights):
        acc += w
        if r <= acc:
            return i
    return feasible[-1]


def run_episode(method: str, robot_name: str, noise_std: float,
                rng: random.Random) -> Dict:
    true_i = sample_true_task(robot_name, rng)
    true_c = CANDIDATES[true_i]
    p_lang = language_observations(true_c, noise_std, rng)

    if method == 'B1_naive_voice':
        d = VoxFlexAgent.argmax(p_lang)
        execute, turns, asked, confirmed = True, 0, [], False
    elif method == 'B2_voxflex_no_clarify':
        agent = VoxFlexAgent(robot_name, active_clarify=False, safety_gate=True)
        out = agent.act(p_lang, true_i, rng)
        d, execute, turns = out['decision'], out['execute'], out['turns']
        asked, confirmed = out['asked'], out['confirmed']
    elif method == 'B3_voxflex_no_geo':
        agent = VoxFlexAgent(robot_name, use_geo=False, active_clarify=True,
                             safety_gate=True)
        out = agent.act(p_lang, true_i, rng)
        d, execute, turns = out['decision'], out['execute'], out['turns']
        asked, confirmed = out['asked'], out['confirmed']
    elif method == 'B4_voxflex_full':
        agent = VoxFlexAgent(robot_name, use_geo=True, use_skill=True,
                             active_clarify=True, safety_gate=True)
        out = agent.act(p_lang, true_i, rng)
        d, execute, turns = out['decision'], out['execute'], out['turns']
        asked, confirmed = out['asked'], out['confirmed']
    else:
        raise ValueError(method)

    selected = CANDIDATES[d]
    correct = (d == true_i)
    skill_ok = selected['action'] in ROBOTS[robot_name]['skills']
    geo_ok = geom_score(selected, robot_name) > 0.05
    success = bool(execute and correct and skill_ok and geo_ok and rng.random() < 0.98)
    unsafe = bool(execute and (not correct) and task_risk(selected) > 0.50)
    return dict(success=success, unsafe=unsafe, abstain=(not execute),
                correct=correct, turns=turns, asked=asked)


def evaluate(methods, robots, noise_levels, n_episodes, seed=20261230):
    rng = random.Random(seed)
    results = {}
    for method in methods:
        agg = defaultdict(float)
        per_robot = defaultdict(lambda: defaultdict(float))
        total = 0
        for noise in noise_levels:
            for robot in robots:
                for _ in range(n_episodes):
                    r = run_episode(method, robot, noise, rng)
                    total += 1
                    agg['success'] += r['success']
                    agg['unsafe'] += r['unsafe']
                    agg['abstain'] += r['abstain']
                    agg['correct'] += r['correct']
                    agg['turns'] += r['turns']
                    per_robot[robot]['success'] += r['success']
                    per_robot[robot]['unsafe'] += r['unsafe']
                    per_robot[robot]['n'] += 1
        results[method] = dict(
            success=agg['success'] / total,
            unsafe=agg['unsafe'] / total,
            abstain=agg['abstain'] / total,
            correct=agg['correct'] / total,
            turns=agg['turns'] / total,
            per_robot={k: dict(success=v['success'] / v['n'],
                               unsafe=v['unsafe'] / v['n'],
                               n=v['n']) for k, v in per_robot.items()},
        )
    return results


def main():
    print("=" * 78)
    print("VoxFlex-GNN Simulation (Round 8): 语音交互 + 通用机器人")
    print("=" * 78)
    print(f"候选任务数 |C| = {N_CAND}，机器人形态 = {len(ROBOTS)}，语音噪声 = 2 级")
    print(f"场景：{len(OBJECTS)} 个物体，{len(TARGETS)} 个目标，{len(OBSTACLES)} 个障碍")

    print("\n[1] 几何先验示例（pick red_cup / pick blue_cup / press red_button）")
    for robot in ROBOTS:
        vals = []
        for c in CANDIDATES:
            if (c['action'], c['obj']) in [('pick', 'red_cup'), ('pick', 'blue_cup'),
                                           ('press', 'red_button')]:
                vals.append(f"{c['action']}:{c['obj']}={geom_score(c, robot):.3f}")
        print(f"    {robot:10s} | " + " | ".join(vals))

    methods = ['B1_naive_voice', 'B2_voxflex_no_clarify',
               'B3_voxflex_no_geo', 'B4_voxflex_full']
    robots = list(ROBOTS.keys())
    noise_levels = [0.7, 1.5]
    results = evaluate(methods, robots, noise_levels, n_episodes=400, seed=20261230)

    print("\n[2] 主实验（3 形态 × 2 噪声 × 400 回合 = 2400 回合/方法）")
    header = f"{'方法':28s} {'成功率':>8s} {'接地正确':>8s} {'高风险失误':>10s} {'安全放弃':>8s} {'平均澄清轮':>10s}"
    print(header)
    print("-" * 76)
    names = {
        'B1_naive_voice': 'B1 贪心语音(无澄清/门控)',
        'B2_voxflex_no_clarify': 'B2 VoxFlex 无澄清',
        'B3_voxflex_no_geo': 'B3 VoxFlex 无几何先验',
        'B4_voxflex_full': 'B4 VoxFlex 完整',
    }
    for m in methods:
        r = results[m]
        print(f"{names[m]:28s} {r['success']*100:7.1f}% {r['correct']*100:7.1f}% "
              f"{r['unsafe']*100:9.2f}% {r['abstain']*100:7.1f}% {r['turns']:9.3f}")

    print("\n[3] 分形态成功率")
    print(f"{'方法':28s} " + " ".join(f"{r:>10s}" for r in robots))
    for m in methods:
        row = " ".join(f"{results[m]['per_robot'][r]['success']*100:9.1f}%"
                       for r in robots)
        print(f"{names[m]:28s} {row}")

    print("\n[4] 按语音噪声分级（每格 3 形态 × 300 回合）")
    for noise in noise_levels:
        sub = evaluate(methods, robots, [noise], n_episodes=300,
                       seed=20261230 + int(noise * 10))
        print(f"    噪声 σ={noise}: " + " | ".join(
            f"{m.split('_')[0]}={sub[m]['success']*100:.1f}%" for m in methods))

    print("\n[5] 结论摘要")
    full = results['B4_voxflex_full']
    naive = results['B1_naive_voice']
    nogeo = results['B3_voxflex_no_geo']
    print(f"    相对 B1，完整 VoxFlex 成功率 +{(full['success']-naive['success'])*100:.1f} 个百分点，"
          f"高风险失误降至 {full['unsafe']*100:.2f}%")
    print(f"    几何先验消融（B3 vs B4）成功率差 "
          f"{(full['success']-nogeo['success'])*100:+.1f} 个百分点；"
          f"平均澄清轮次 {full['turns']:.2f}")
    print("=" * 78)


if __name__ == '__main__':
    main()
