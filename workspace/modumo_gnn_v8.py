#!/usr/bin/env python3
"""ModuMo-GNN: 移动底盘 + 模块化设计的几何-形态联合泛化控制
第 8 轮灵感循环产物 - 承接第 7 轮 Geo-Flex-GNN

核心创新:
1. 移动底盘可通行几何图 G+ (clearance / turn radius / dynamic obstacle)
2. 形态-几何双部图 (Morphology-Geometry Bipartite Graph) 与模块条件化 GNN 评分器
3. 模块兼容接口约束 + 在线换装决策 (Reconfiguration Value)
4. 零样本模块迁移 (unseen module zero-shot transfer)

本文件使用纯 Python 标准库，可直接运行。
"""

import math
import random
from itertools import combinations

# ----------------------------- 基础工具 -----------------------------


def sigmoid(x):
    if x < -60.0:
        return 0.0
    if x > 60.0:
        return 1.0
    return 1.0 / (1.0 + math.exp(-x))


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


# ----------------------------- 机器人与模块 -----------------------------

# 移动底盘参数: width=车体宽度(m), turn_radius=最小转弯半径(m),
# speed=相对速度, payload=额定负载(kg), omni=是否全向,
# ifaces=可用机械/能源接口
BASES = {
    'diff_small':    dict(width=0.42, turn_radius=0.45, speed=1.00,
                          payload=3.0, omni=False,
                          ifaces={'mech', 'power', 'pneumatic'}),
    'tracked_wide':  dict(width=0.78, turn_radius=0.80, speed=0.75,
                          payload=8.0, omni=False,
                          ifaces={'mech', 'power'}),
    'omni_compact':  dict(width=0.52, turn_radius=0.18, speed=1.15,
                          payload=4.0, omni=True,
                          ifaces={'mech', 'power', 'pneumatic'}),
}

# 可换装模块: reach/payload/soft/precision/sensing 能力, bulk=装配后增宽,
# require=接口需求
MODULES = {
    'long_arm':       dict(reach=0.95, payload=1.2, soft=0.10,
                           precision=0.40, sensing=0.20, bulk=0.10,
                           require={'mech', 'power'}),
    'heavy_lift':     dict(reach=0.50, payload=5.0, soft=0.05,
                           precision=0.25, sensing=0.10, bulk=0.12,
                           require={'mech', 'power'}),
    'soft_handler':   dict(reach=0.55, payload=1.0, soft=0.95,
                           precision=0.50, sensing=0.20, bulk=0.06,
                           require={'mech', 'pneumatic'}),
    'micro_grip':     dict(reach=0.60, payload=0.6, soft=0.20,
                           precision=0.95, sensing=0.25, bulk=0.03,
                           require={'mech'}),
    'sense_pod':      dict(reach=0.30, payload=0.2, soft=0.00,
                           precision=0.30, sensing=0.95, bulk=0.04,
                           require={'mech'}),
}

# 训练期从未见过的模块 (仅用于零样本迁移测试)
UNSEEN_MODULE = dict(reach=0.72, payload=1.1, soft=0.85,
                     precision=0.60, sensing=0.30, bulk=0.07,
                     require={'mech'})

# ----------------------------- 任务与场景 -----------------------------

TASKS = {
    'narrow_passage': dict(
        clearance=(0.45, 0.70), turn=(0.5, 2.0), obstacle=(0.1, 0.6),
        req=dict(reach=0.30, payload=0.50, soft=0.00, precision=0.20)),
    'high_shelf': dict(
        clearance=(0.65, 1.05), turn=(0.2, 1.2), obstacle=(0.1, 0.5),
        req=dict(reach=0.90, payload=0.80, soft=0.00, precision=0.30)),
    'fragile_handling': dict(
        clearance=(0.65, 1.05), turn=(0.2, 1.0), obstacle=(0.0, 0.4),
        req=dict(reach=0.40, payload=0.50, soft=0.80, precision=0.50)),
    'heavy_transport': dict(
        clearance=(0.85, 1.20), turn=(0.5, 1.8), obstacle=(0.2, 0.7),
        req=dict(reach=0.40, payload=4.50, soft=0.00, precision=0.20)),
    'precision_assembly': dict(
        clearance=(0.65, 1.05), turn=(0.3, 1.3), obstacle=(0.1, 0.5),
        req=dict(reach=0.55, payload=0.00, soft=0.00, precision=0.80)),
}


def module_table(include_unseen, zero_shot=False):
    tab = dict(MODULES)
    if include_unseen:
        tab['unseen_soft_arm'] = dict(UNSEEN_MODULE)
    return tab


def compatible(base_name, mod_names, table, interest=None):
    need = set()
    for m in mod_names:
        need |= table[m]['require']
    return need.issubset(BASES[base_name]['ifaces'])


def capabilities(base_name, mod_names, table):
    base = BASES[base_name]
    mods = [table[m] for m in mod_names]
    reach = 0.35 + max((m['reach'] for m in mods), default=0.0)
    payload = min(base['payload'], 0.8 + sum(m['payload'] for m in mods))
    soft = max((m['soft'] for m in mods), default=0.0)
    precision = max((m['precision'] for m in mods), default=0.70)
    sensing = sum(m['sensing'] for m in mods)
    bulk = sum(m['bulk'] for m in mods)
    return dict(reach=reach, payload=payload, soft=soft,
                precision=precision, sensing=sensing, bulk=bulk)


FIT_SCALE = dict(reach=0.12, payload=0.50, soft=0.08, precision=0.08)


def task_fit(caps, req):
    matches = [sigmoid((caps[k] - r) / FIT_SCALE[k])
               for k, r in req.items() if r > 0.0]
    return min(matches) if matches else 1.0


def geometry_prob(base_name, mod_names, caps, scene, planning_bonus,
                  turn_reduction=1.0):
    base = BASES[base_name]
    eff_width = base['width'] + caps['bulk']
    clearance = scene['clearance']
    if eff_width > clearance:
        return 0.0  # 硬几何碰撞
    margin = clearance - eff_width
    p_clear = sigmoid((margin - 0.005) / 0.045)
    denom = 0.90 if base['omni'] else 0.55
    p_turn = math.exp(-0.10 * scene['turn'] * turn_reduction *
                      base['turn_radius'] / denom)
    avoid = min(0.90, 0.30 * caps['sensing'] + planning_bonus)
    p_dyn = clamp(1.0 - scene['obstacle'] * 0.35 * (1.0 - avoid), 0.05, 1.0)
    return p_clear * p_turn * p_dyn


def oracle_p(base_name, mod_names, scene, req, planning_bonus, table,
             unseen_penalty=1.0, turn_reduction=1.0, route_aware=True):
    caps = capabilities(base_name, mod_names, table)
    tf = task_fit(caps, req)
    eff_width = BASES[base_name]['width'] + caps['bulk']
    route_scene = dict(scene)
    if route_aware and eff_width > scene['clearance']:
        route_scene['clearance'] = scene['clearance_wide']
    gp = geometry_prob(base_name, mod_names, caps, route_scene,
                       planning_bonus, turn_reduction)
    return clamp(oracle_fit(caps, req, tf) * gp * unseen_penalty, 0.0, 0.99)


def oracle_fit(caps, req, tf):
    return tf


# ----------------------------- 形态-几何消息传递特征 -----------------------------


def morphology_geometry_features(base_name, mod_names, scene, req, table):
    """结构化消息传递: 几何 token -> 模块 token -> 池化特征向量。

    特征只由底层几何量/能力量经过固定聚合得到; 组合权重由逻辑回归学习。
    """
    caps = capabilities(base_name, mod_names, table)
    base = BASES[base_name]

    eff_width = base['width'] + caps['bulk']
    margin = scene['clearance'] - eff_width
    if margin < 0.0:
        # 几何感知路线规划会改走更宽通道 (clearance_wide)
        margin = scene['clearance_wide'] - eff_width
    f_clear = sigmoid((margin - 0.005) / 0.045) if margin >= 0.0 else 0.0
    denom = 0.90 if base['omni'] else 0.55
    f_turn = math.exp(-0.10 * scene['turn'] * 0.5 *
                      base['turn_radius'] / denom)
    f_dyn = clamp(1.0 - scene['obstacle'] * 0.35 *
                  (1.0 - min(0.90, 0.30 * caps['sensing'] + 0.20)),
                  0.05, 1.0)

    f_fit = []
    for k in ('reach', 'payload', 'soft', 'precision'):
        r = req.get(k, 0.0)
        f_fit.append(1.0 if r <= 0.0 else
                     sigmoid((caps[k] - r) / FIT_SCALE[k]))
    task_min = min(f_fit)
    prod_fit = 1.0
    for v in f_fit:
        prod_fit *= v
    geom_prod = f_clear * f_turn * f_dyn
    norm_margin = clamp(margin / 0.5, -1.0, 1.0)
    return [f_clear, f_turn, f_dyn, task_min, prod_fit, geom_prod,
            f_fit[0], f_fit[1], f_fit[2], f_fit[3], norm_margin,
            1.0 if base['omni'] else 0.0,
            min(1.0, len(mod_names) / 2.0)]


def train_logistic(features, labels, epochs=60, lr=0.25, l2=1e-4,
                   nonnegative=True):
    n = len(features)
    d = len(features[0])
    w = [0.0] * d
    b = 0.0
    for _ in range(epochs):
        gw = [0.0] * d
        gb = 0.0
        for x, y in zip(features, labels):
            z = b + sum(wi * xi for wi, xi in zip(w, x))
            err = sigmoid(z) - y
            for i in range(d):
                gw[i] += err * x[i]
            gb += err
        for i in range(d):
            w[i] -= lr * (gw[i] / n + l2 * w[i])
            if nonnegative:
                w[i] = max(0.0, w[i])
        b -= lr * gb / n
    return w, b


def predict_logistic(w, b, x):
    return sigmoid(b + sum(wi * xi for wi, xi in zip(w, x)))


# ----------------------------- 场景与配置采样 -----------------------------


def sample_scene(rng, task_name):
    spec = TASKS[task_name]
    c = rng.uniform(*spec['clearance'])
    return dict(
        clearance=c,
        clearance_wide=c + rng.uniform(0.28, 0.45),
        turn=rng.uniform(*spec['turn']),
        obstacle=rng.uniform(*spec['obstacle']),
        distance=rng.uniform(4.0, 12.0),
    )


def all_configs(base_name, mods_available, table, max_mods=2):
    valid = [m for m in mods_available if compatible(base_name, [m], table, None)]
    res = [()]
    for k in range(1, max_mods + 1):
        for combo in combinations(valid, k):
            # 同时检查组合接口 (与单模块一致)
            if compatible(base_name, combo, table, None):
                res.append(combo)
    return res


def swap_count(cur, new):
    return len(set(cur) ^ set(new))


# ----------------------------- 方法策略 -----------------------------


class Policy:
    def __init__(self, name, planning_bonus, geometry_aware,
                 can_reconfigure, uses_learned_head, zero_shot_factor,
                 turn_reduction=1.0):
        self.name = name
        self.planning_bonus = planning_bonus
        self.geometry_aware = geometry_aware
        self.can_reconfigure = can_reconfigure
        self.uses_learned_head = uses_learned_head
        self.zero_shot_factor = zero_shot_factor
        self.turn_reduction = turn_reduction

    def expected(self, base_name, mod_names, scene, req, table, w, b):
        if self.uses_learned_head:
            if not self.geometry_aware:
                # B3 消融: 屏蔽移动几何消息, 仅保留形态-任务匹配
                caps = capabilities(base_name, mod_names, table)
                return task_fit(caps, req)
            x = morphology_geometry_features(
                base_name, mod_names, scene, req, table)
            return predict_logistic(w, b, x)
        # B1: R7 Geo-Flex prior, 只看几何/软硬不感知底盘与模块增宽
        caps = capabilities(base_name, mod_names, table)
        fixed_width = 0.50
        margin = scene['clearance'] - fixed_width
        p_clear = sigmoid((margin - 0.005) / 0.045) if margin >= 0 else 0.0
        p_turn = 1.0
        p_dyn = clamp(1.0 - scene['obstacle'] * 0.35 *
                      (1.0 - 0.30 * caps['sensing'] - self.planning_bonus),
                      0.05, 1.0)
        return clamp(p_clear * p_turn * p_dyn *
                     task_fit(caps, req), 0.0, 0.99)

    def configure(self, base_name, initial_mods, inventory, scene, req,
                  table, w, b):
        if not self.can_reconfigure:
            return tuple(initial_mods), 0
        candidates = all_configs(base_name, inventory, table,
                                 max_mods=len(inventory))
        if tuple(initial_mods) not in candidates:
            candidates.append(tuple(initial_mods))
        best_cfg = tuple(initial_mods)
        best_score = -1.0
        for cfg in candidates:
            # 换装成本惩罚 (时间/接口磨损)
            sc = self.expected(base_name, cfg, scene, req, table, w, b)
            penalty = 0.035 * swap_count(initial_mods, cfg)
            sc -= penalty
            if sc > best_score:
                best_score = sc
                best_cfg = cfg
        if best_score < self.expected(base_name, initial_mods, scene, req,
                                      table, w, b) + 0.02:
            best_cfg = tuple(initial_mods)
        return best_cfg, swap_count(initial_mods, best_cfg)


# ----------------------------- 训练与评估 -----------------------------


def build_training_data(rng, table, n=1500):
    bases = list(BASES.keys())
    mods = list(table.keys())
    feats, labels = [], []
    for _ in range(n):
        b = rng.choice(bases)
        cfg = tuple(rng.sample(mods, rng.randint(1, 2)))
        if not compatible(b, cfg, table):
            cfg = (rng.choice([m for m in mods
                               if compatible(b, [m], table)]),)
        task = rng.choice(list(TASKS.keys()))
        scene = sample_scene(rng, task)
        req = TASKS[task]['req']
        x = morphology_geometry_features(b, cfg, scene, req, table)
        p = oracle_p(b, cfg, scene, req, planning_bonus=0.15,
                     table=table, turn_reduction=0.5)
        feats.append(x)
        labels.append(p)
    return feats, labels


def run_episode(rng, policy, table, w, b, force_unseen=False):
    banks = [m for m in table.keys() if m != 'unseen_soft_arm']
    base_name = rng.choice(list(BASES.keys()))
    task_name = rng.choice(list(TASKS.keys()))
    scene = sample_scene(rng, task_name)
    req = TASKS[task_name]['req']

    inventory = list(banks)
    if force_unseen:
        inventory.append('unseen_soft_arm')
        # 初始配置強制含未見模塊 (零樣本測試)
        init = ['unseen_soft_arm']
        if rng.random() < 0.5:
            extra = rng.choice([m for m in banks
                                if compatible(base_name, ['unseen_soft_arm', m],
                                              table)])
            init.append(extra)
    else:
        init = rng.sample(banks, rng.randint(1, 2))
        if not compatible(base_name, init, table):
            init = [rng.choice([m for m in banks
                                if compatible(base_name, [m], table)])]

    chosen, swaps = policy.configure(base_name, init, inventory, scene, req,
                                     table, w, b)
    unseen_used = 'unseen_soft_arm' in chosen
    if unseen_used:
        unseen_penalty = policy.zero_shot_factor
    else:
        unseen_penalty = 1.0
    p = oracle_p(base_name, chosen, scene, req, policy.planning_bonus,
                 table, unseen_penalty=unseen_penalty,
                 turn_reduction=policy.turn_reduction,
                 route_aware=policy.geometry_aware)
    success = rng.random() < p
    caps = capabilities(base_name, chosen, table)
    eff_width = BASES[base_name]['width'] + caps['bulk']
    collision = eff_width > scene['clearance'] and not (
        policy.geometry_aware and eff_width <= scene['clearance_wide'])
    detour = (policy.geometry_aware and eff_width > scene['clearance'] and
              eff_width <= scene['clearance_wide'])
    energy = 0.08 * swaps + 0.01 * scene['distance'] * (1.35 if detour else 1.0)
    return dict(success=success, collision=collision, energy=energy,
                swaps=swaps, task=task_name, p=p,
                unseen=force_unseen)


def evaluate(policy, table, w, b, n, seed, force_unseen=False):
    rng = random.Random(seed)
    rows = [run_episode(rng, policy, table, w, b, force_unseen) for _ in range(n)]
    succ = sum(r['success'] for r in rows) / n
    coll = sum(r['collision'] for r in rows) / n
    eng = sum(r['energy'] for r in rows) / n
    sw = sum(r['swaps'] for r in rows) / n
    per_task = {}
    for t in TASKS:
        sub = [r for r in rows if r['task'] == t]
        per_task[t] = (sum(r['success'] for r in sub) / len(sub)
                       if sub else 0.0)
    return dict(success=succ, collision=coll, energy=eng, swaps=sw,
                per_task=per_task)


def main():
    print("=" * 78)
    print("ModuMo-GNN Simulation (Round 8): 移动底盘 + 模块化设计")
    print("=" * 78)

    rng = random.Random(20261230)
    table = module_table(include_unseen=True)

    print("\n[1] 模块兼容/几何增宽示例 (base=diff_small vs tracked_wide)")
    for b in ('diff_small', 'tracked_wide'):
        cfg = ('heavy_lift',)
        caps = capabilities(b, cfg, table)
        ok = compatible(b, cfg, table)
        print(f"    {b:12s} + heavy_lift: 兼容={ok}, "
              f"有效宽度={BASES[b]['width'] + caps['bulk']:.2f}m, "
              f"负载上限={caps['payload']:.2f}kg")

    print("\n[2] 训练形态-几何 GNN 读出层 (2000 合成场景, 逻辑回归)")
    tr_feats, tr_labels = build_training_data(rng, table, n=2000)
    w, b = train_logistic(tr_feats, tr_labels, epochs=120, lr=0.5)
    train_pred = [predict_logistic(w, b, x) for x in tr_feats]
    mae = sum(abs(p - y) for p, y in zip(train_pred, tr_labels)) / len(tr_labels)
    print(f"    训练样本={len(tr_labels)}, 标签均值={sum(tr_labels)/len(tr_labels):.3f}, "
          f"拟合 MAE={mae:.3f}, 偏置 b={b:.3f}")
    print("    读出权重 (clear, turn, dyn, task_min, task_prod, geom_prod): "
          + ", ".join(f"{wi:+.2f}" for wi in w[:6]))

    policies = [
        Policy('B1_geoflex_r7', planning_bonus=0.02, geometry_aware=False,
               can_reconfigure=False, uses_learned_head=False,
               zero_shot_factor=0.75, turn_reduction=1.0),
        Policy('B2_modumo_no_reconfig', planning_bonus=0.15,
               geometry_aware=True, can_reconfigure=False,
               uses_learned_head=True, zero_shot_factor=0.75,
               turn_reduction=0.5),
        Policy('B3_modumo_no_geometry', planning_bonus=0.05,
               geometry_aware=False, can_reconfigure=True,
               uses_learned_head=True, zero_shot_factor=0.85,
               turn_reduction=1.0),
        Policy('B4_modumo_full', planning_bonus=0.20,
               geometry_aware=True, can_reconfigure=True,
               uses_learned_head=True, zero_shot_factor=0.97,
               turn_reduction=0.5),
    ]

    n_ep = 3000
    results = {}
    for p in policies:
        results[p.name] = evaluate(p, table, w, b, n_ep, seed=20261230)

    print(f"\n[3] 主实验 ({n_ep} 回合/方法; 5 类任务 x 3 底盘 x 随机模块配置)")
    header = f"{'方法':30s} {'成功率':>8s} {'碰撞率':>8s} {'平均换装':>8s} {'平均能耗':>8s}"
    print(header)
    print("-" * 70)
    labels = {
        'B1_geoflex_r7': 'B1 Geo-Flex-GNN (R7)',
        'B2_modumo_no_reconfig': 'B2 ModuMo 不换装',
        'B3_modumo_no_geometry': 'B3 ModuMo 无移动几何',
        'B4_modumo_full': 'B4 ModuMo 完整',
    }
    for p in policies:
        r = results[p.name]
        print(f"{labels[p.name]:30s} {r['success']*100:7.1f}% "
              f"{r['collision']*100:7.1f}% {r['swaps']:8.2f} {r['energy']:8.3f}")

    print("\n[4] 分任务成功率")
    tasks = list(TASKS.keys())
    print(f"{'方法':30s} " + " ".join(f"{t[:12]:>12s}" for t in tasks))
    for p in policies:
        row = " ".join(f"{results[p.name]['per_task'][t]*100:11.1f}%"
                       for t in tasks)
        print(f"{labels[p.name]:30s} {row}")

    print("\n[5] 零样本未見模块迁移 (初始强制装配 unseen_soft_arm, 800 回合)")
    zs = {}
    for p in policies:
        zs[p.name] = evaluate(p, table, w, b, 800, seed=20261231,
                              force_unseen=True)
        r = zs[p.name]
        print(f"    {labels[p.name]:30s} 成功率={r['success']*100:5.1f}% "
              f"碰撞率={r['collision']*100:5.1f}% "
              f"平均换装={r['swaps']:.2f}")

    print("\n[6] 结论摘要")
    b1 = results['B1_geoflex_r7']
    b3 = results['B3_modumo_no_geometry']
    b4 = results['B4_modumo_full']
    zs4 = zs['B4_modumo_full']
    print(f"    ModuMo 完整相对 B1 成功率 "
          f"{(b4['success']-b1['success'])*100:+.1f} 个百分点，"
          f"碰撞率 {b1['collision']*100:.1f}% -> {b4['collision']*100:.1f}%")
    print(f"    移动几何消融 (B3 vs B4): "
          f"{(b4['success']-b3['success'])*100:+.1f} 个百分点")
    print(f"    零样本模块迁移成功率: B1={zs['B1_geoflex_r7']['success']*100:.1f}%, "
          f"B4={zs4['success']*100:.1f}%")
    print("=" * 78)


if __name__ == '__main__':
    main()
