#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KDR-TaskKG v1 — UniBot 第 2 轮（灵感词：域随机化 / 知识图谱）机制自检

K 层 TaskKG   ：32 任务异构知识图谱（任务-对象-技能-相位-事件-泛化轴）的
                覆盖统计 + KG 约束采样 vs 盲采样的语义有效率 / 覆盖效率。
D 层 K-DR     ：统一 300 次训练回合预算下，无 DR / 均匀 DR / KG 过滤均匀 DR /
                KG 先验+失败自适应 K-DR / K-DR+盲覆盖对冲 五种策略在
                「结构化泛化评测」「均匀评测」「逆分布多轴极端压力评测」上的
                均值 / 最差组 / CVaR10。

纯机制级自检（解析响应面 + 蒙特卡洛），参数是显式假设，非真机结果。
"""
from __future__ import annotations

import numpy as np

# ================= K 层：32 任务知识图谱（schema 级示例实例） =================

SKILLS = ["approach", "grasp", "lift", "carry", "place", "insert",
          "stabilize", "recover"]
PHASES = ["approach", "grasp", "transport", "place", "verify", "recover"]
OBJECTS = ["cup", "bottle", "charger", "box", "drawer", "cloth", "hammer", "button"]
EVENTS = ["OCCL", "OBJ_MOVED", "PUSH", "FALL", "DROPPED", "VERIFY_FAIL"]
AXES = ["light", "background", "object_attr", "pose", "perturb", "latency"]
LEVELS = 3

# 每相位允许被 KG 注入的事件（与上一轮 V2_SUBS 的订阅语义对齐）
PHASE_EVENTS = {
    "approach": {"OCCL", "PUSH", "FALL"},
    "grasp": {"OBJ_MOVED", "PUSH", "VERIFY_FAIL"},
    "transport": {"OCCL", "DROPPED", "PUSH", "FALL"},
    "place": {"OBJ_MOVED", "VERIFY_FAIL"},
    "verify": {"OCCL", "VERIFY_FAIL"},
    "recover": {"FALL", "PUSH"},
}

# 4 个相位模板 x 8 组对象组合 = 32 任务（组合式生成，验证 KG 复用的结构）
TEMPLATES = [
    ("pick_place", ["approach", "grasp", "lift", "carry", "place", "recover"]),
    ("insert", ["approach", "grasp", "lift", "carry", "insert", "recover"]),
    ("stabilize_use", ["approach", "grasp", "stabilize", "lift", "carry", "place", "recover"]),
    ("uncover", ["approach", "stabilize", "grasp", "lift", "place", "recover"]),
]
SKILL_PHASE = {
    "approach": "approach", "grasp": "grasp", "lift": "transport",
    "carry": "transport", "place": "place", "insert": "place",
    "stabilize": "verify", "recover": "recover",
}
# 任务对各泛化轴的敏感度（KG 边上附的 schema 先验，计数即轴先验来源）
AXIS_SENSITIVITY = {
    "pick_place": ["light", "background", "object_attr", "pose", "perturb"],
    "insert": ["light", "object_attr", "pose", "perturb"],
    "stabilize_use": ["background", "object_attr", "pose", "perturb"],
    "uncover": ["light", "background", "object_attr", "pose"],
}


def build_kg():
    tasks = []
    for i in range(32):
        tname, seq = TEMPLATES[i % len(TEMPLATES)]
        objs = (OBJECTS[i % 8], OBJECTS[(i * 3 + 1) % 8])
        tasks.append((f"T{i + 1:02d}", tname, objs, seq))
    edges = set()
    for tid, tname, objs, seq in tasks:
        for o in objs:
            edges.add(("has_object", tid, o))
        for k, s in enumerate(seq):
            edges.add(("uses_skill", tid, s))
            edges.add(("in_phase", s, SKILL_PHASE[s]))
        for ax in AXIS_SENSITIVITY[tname]:
            edges.add(("varies_on", tid, ax))
    for ph, evs in PHASE_EVENTS.items():
        for e in evs:
            edges.add(("can_observe", ph, e))
    nodes = (set(t[0] for t in tasks) | set(SKILLS) | set(PHASES)
             | set(OBJECTS) | set(EVENTS) | set(AXES))
    return tasks, edges, nodes


# ================= D 层：域随机化响应面模拟 =================

A, L = len(AXES), LEVELS
GRID = np.indices((L,) * A).reshape(A, -1).T.astype(np.float64)  # (729, 6)
N_CELLS = GRID.shape[0]

# KG 兼容性谓词：一次评测场景至多沿 1 个泛化轴取极端档（= 5 个泛化类型
# 各自只压一个主轴的 schema 先验）。其余 65% 格子属"多轴同时极端"
# 的语义越界组合，KG 过滤掉它们。这是显式假设，非官方规则。
VALID = (GRID == 2).sum(axis=1) <= 1
VALID_FRAC = VALID.mean()


def make_eval_weights():
    """5 个泛化类型各自以一条主轴为极端（level 2），其余轴轻微扰动。"""
    def group_probs(axis_dist):
        w = np.ones(N_CELLS)
        for a, p in enumerate(axis_dist):
            w *= np.asarray(p)[GRID[:, a].astype(int)]
        return w / w.sum()

    base = [(0.70, 0.22, 0.08)] * 6
    groups = []
    # G1 光照：light 极端；G2 背景：background 极端；G3 物体外观：object_attr 极端；
    # G4 位姿/位置：pose 极端；G5 扰动/人为干扰：perturb 极端（其中含 human 混合）
    for main in range(5):
        d = list(base)
        d[main] = (0.15, 0.35, 0.50)
        # 每个泛化组里相邻轴有轻度耦合变化
        if main == 4:
            d[3] = (0.50, 0.35, 0.15)
        groups.append(group_probs(d))
    w_struct = np.mean(groups, axis=0)
    w_struct /= w_struct.sum()
    w_uniform = np.ones(N_CELLS) / N_CELLS
    w_stress = (~VALID).astype(float)
    w_stress /= w_stress.sum()
    return groups, w_struct, w_uniform, w_stress


def weighted_cvar10(p, w):
    """按权重分布 w 的最差 10% 质量上的平均成功率。"""
    w = w / w.sum()
    order = np.argsort(p)
    m = 0.10
    acc = 0.0
    used = 0.0
    for idx in order:
        take = min(w[idx], m - used)
        if take <= 0:
            break
        acc += take * p[idx]
        used += take
        if used >= m - 1e-12:
            break
    return acc / used if used > 0 else np.nan


def kernel_matrix(sigma):
    diff = GRID[:, None, :] - GRID[None, :, :]
    d2 = (diff ** 2).sum(axis=2)
    return np.exp(-d2 / (2.0 * sigma ** 2))


def run_method(method, seed, K, budget=300, pairing=False):
    rng = np.random.default_rng(seed)
    # 每 seed 随机化轴敏感度（真实评测域未知）
    base_s = np.array([0.85, 0.75, 1.05, 1.00, 1.10, 0.70])
    s = base_s * rng.lognormal(0.0, 0.20, A)
    # 难度响应面：主轴档位二次 + 相邻扰动轴交互项
    lv = GRID / 2.0
    d = (lv ** 2 * s[None, :]).sum(axis=1) * 1.15
    d += 0.35 * s[4] * lv[:, 4] * lv[:, 3]          # 扰动 x 位姿交互
    d += 0.20 * s[2] * lv[:, 2] * lv[:, 0]         # 外观 x 光照交互
    b0 = -0.65                                      # 未训练名义成功率 ~24%
    gmax, u0 = 3.0, 1.6                            # 训练收益饱和曲线

    def p_true(u):
        return 1.0 / (1.0 + np.exp(-(b0 + gmax * (1.0 - np.exp(-u / u0)) - d)))

    # KG 先验：轴权重来自 32 任务 varies_on 计数（latency 归 Watchtower，先验低）
    axis_prior = np.array([0.95, 0.85, 1.15, 1.05, 1.10, 0.20])
    lvl_fac = np.array([1.0, 1.08, 1.15])
    cell_prior = np.ones(N_CELLS)
    for a in range(A):
        cell_prior *= axis_prior[a] ** (GRID[:, a] > 0)
        cell_prior *= lvl_fac[GRID[:, a].astype(int)]
    cell_prior /= cell_prior.sum()

    cnt = np.zeros(N_CELLS)
    u = np.zeros(N_CELLS)
    fail_num = np.zeros(N_CELLS)
    fail_den = np.zeros(N_CELLS)
    valid_idx = np.flatnonzero(VALID)

    for step in range(budget):
        if method == "no_dr":
            c = 0  # 名义格 (0,0,0,0,0,0)
        elif method == "uniform":
            c = int(rng.integers(N_CELLS))
        elif method == "kg_uniform":
            c = int(rng.choice(valid_idx))
        elif method in ("kdr", "kdr_hedge"):
            if method == "kdr_hedge" and rng.random() < 0.25:
                c = int(rng.integers(N_CELLS))       # 盲覆盖对冲
            else:
                f_loc = (fail_num + 0.15) / (fail_den + 0.30)
                unc = 1.0 / np.sqrt(1.0 + u)
                score = cell_prior * (0.15 + f_loc + 0.55 * unc)
                score[~VALID] = 0.0
                score /= score.sum()
                c = int(rng.choice(N_CELLS, p=score))
        else:
            raise ValueError(method)

        p = float(np.asarray(p_true(u))[c])        # 训练前本回合成功率
        y = rng.random() < p
        cnt[c] += 1.0
        u += K[:, c]                               # 局部泛化覆盖
        fail_num += (1.0 - y) * K[:, c]
        fail_den += K[:, c]

    p_after = p_true(u)
    return p_after, cnt


def summarize(p, weights_list, groups):
    out = {"mean": float(np.sum(p * weights_list[0])),
           "worst_group": float(min(np.sum(p * g) for g in groups)),
           "cvar10": float(weighted_cvar10(p, weights_list[0]))}
    return out


def part_kg(tasks, edges, nodes):
    print("=" * 76)
    print("[K] 32 任务知识图谱 TaskKG（schema 级示例实例）")
    type_counts = {}
    for rel, s, t in edges:
        type_counts[rel] = type_counts.get(rel, 0) + 1
    n_tasks = len(tasks)
    skill_sets = {tid: {t for (rel, s, t) in edges
                        if rel == "uses_skill" and s == tid}
                  for tid, *_ in tasks}
    obj_sets = {tid: {t for (rel, s, t) in edges
                      if rel == "has_object" and s == tid}
                for tid, *_ in tasks}
    seq_counts = {}
    for tid, tname, objs, seq in tasks:
        seq_counts[tuple(seq)] = seq_counts.get(tuple(seq), 0) + 1
    print(f"    节点 {len(nodes)}（任务{len([n for n in nodes if n.startswith('T')])}"
          f"+技能{len(SKILLS)}+相位{len(PHASES)}+对象{len(OBJECTS)}"
          f"+事件{len(EVENTS)}+泛化轴{len(AXES)}），边 {len(edges)}")
    print(f"    关系分布: " + ", ".join(f"{k}={v}" for k, v in sorted(type_counts.items())))
    print(f"    32 任务共享 {len(seq_counts)} 个相位模板（模板复用率 "
          f"{(n_tasks - len(seq_counts)) / n_tasks:.0%}），"
          f"平均每任务技能数 {np.mean([len(v) for v in skill_sets.values()]):.2f}，"
          f"对象数 {np.mean([len(v) for v in obj_sets.values()]):.2f}")

    # 留 8 个任务（每模板 2 个）做组合泛化覆盖：技能/对象/技能-对象对
    held = {f"T{i:02d}" for i in (1, 5, 9, 13, 17, 21, 25, 29)}  # 每模板 2 个
    train = [f"T{i:02d}" for i in range(1, 33) if f"T{i:02d}" not in held]
    train_skills = set().union(*(skill_sets[t] for t in train))
    train_objs = set().union(*(obj_sets[t] for t in train))
    train_pairs = {(sk, ob) for t in train for sk in skill_sets[t]
                   for ob in obj_sets[t]}
    cov_skill = np.mean([skill_sets[t] <= train_skills for t in held])
    cov_obj = np.mean([obj_sets[t] <= train_objs for t in held])
    cov_pairs = np.mean([{(sk, ob) for sk in skill_sets[t]
                          for ob in obj_sets[t]} <= train_pairs for t in held])
    print(f"    留出 8 任务（每模板 2 个）对训练集的组合覆盖："
          f"技能 {cov_skill:.0%} / 对象 {cov_obj:.0%} / 技能-对象对 {cov_pairs:.0%}")

    # KG 约束采样 vs 盲采样（场景 = 任务 x 对象 x 相位 x 事件 x 轴 x 档位）
    rng = np.random.default_rng(5)
    n_samples = 3000
    valid_space = 0
    for tid, tname, objs, seq in tasks:
        phases = sorted({SKILL_PHASE[s] for s in seq})
        axes = AXIS_SENSITIVITY[tname]
        for ph in phases:
            valid_space += (len(objs) * len(PHASE_EVENTS[ph])
                            * len(axes) * LEVELS)

    def blind_sample():
        tid, tname, objs, seq = tasks[int(rng.integers(len(tasks)))]
        ob = OBJECTS[int(rng.integers(len(OBJECTS)))]
        ph = PHASES[int(rng.integers(len(PHASES)))]
        ev = EVENTS[int(rng.integers(len(EVENTS)))]
        ax = AXES[int(rng.integers(len(AXES)))]
        lv_ = int(rng.integers(LEVELS))
        ok = (ob in objs and ph in {SKILL_PHASE[s] for s in seq}
              and ev in PHASE_EVENTS[ph] and ax in AXIS_SENSITIVITY[tname])
        return ok, (tid, ob, ph, ev, ax, lv_)

    def kg_sample():
        tid, tname, objs, seq = tasks[int(rng.integers(len(tasks)))]
        ob = objs[int(rng.integers(len(objs)))]
        phases = sorted({SKILL_PHASE[s] for s in seq})
        ph = phases[int(rng.integers(len(phases)))]
        ev = sorted(PHASE_EVENTS[ph])[int(rng.integers(len(PHASE_EVENTS[ph])))]
        axes = AXIS_SENSITIVITY[tname]
        ax = axes[int(rng.integers(len(axes)))]
        lv_ = int(rng.integers(LEVELS))
        return True, (tid, ob, ph, ev, ax, lv_)

    blind_ok = blind_unq = kg_unq = 0
    blind_seen = set()
    kg_seen = set()
    for _ in range(n_samples):
        ok, sc = blind_sample()
        if ok:
            blind_ok += 1
            blind_seen.add(sc)
        _, sc2 = kg_sample()
        kg_seen.add(sc2)
    blind_valid_rate = blind_ok / n_samples
    print(f"    KG 语义有效场景空间 = {valid_space}（盲采样空间 = "
          f"{len(tasks) * len(OBJECTS) * len(PHASES) * len(EVENTS) * len(AXES) * LEVELS}）")
    print(f"    {n_samples} 次采样：盲采样语义有效率 {blind_valid_rate:.1%}"
          f"（{blind_ok} 有效 / {len(blind_seen)} 个去重有效场景）；"
          f"KG 约束采样有效率 100.0%（{len(kg_seen)} 个去重有效场景）")
    print("=" * 76)


def part_dr():
    print("[D] 域随机化课程：统一 300 回合训练预算，5 种策略 x 20 seeds")
    print(f"    域空间 = {len(AXES)} 轴 x {LEVELS} 档 = {N_CELLS} 格；"
          f"KG 兼容格 {int(VALID.sum())}（{VALID_FRAC:.1%}；"
          f"谓词 = 至多 1 轴取极端档）")
    groups, w_struct, w_unif, w_stress = make_eval_weights()
    print("    评测分布 A=结构化 5 泛化类型（各 0.20）；B=全格均匀；"
          "C=逆分布压力（KG 判为多轴极端的越界格均匀，用于风险披露）")
    methods = [("no_dr", "无DR(名义格)"), ("uniform", "均匀DR(全格)"),
               ("kg_uniform", "KG过滤均匀DR"), ("kdr", "K-DR(KG先验+失败自适应)"),
               ("kdr_hedge", "K-DR+25%盲覆盖对冲")]
    K = kernel_matrix(0.45)
    n_seeds = 20
    results = {m: {"struct": [], "unif": [], "stress": []} for m, _ in methods}
    for seed in range(n_seeds):
        for m, _ in methods:
            p, _cnt = run_method(m, 1000 + seed, K, budget=300)
            results[m]["struct"].append(summarize(p, [w_struct], groups))
            results[m]["unif"].append(summarize(p, [w_unif],
                                                [np.ones(N_CELLS) / N_CELLS]))
            results[m]["stress"].append(summarize(p, [w_stress],
                                                  [w_stress]))
    for m, label in methods:
        print(f"    {label:<22s}")
        for key, name in (("struct", "结构化评测"), ("unif", "均匀评测"),
                          ("stress", "逆分布压力(多轴极端)")):
            rows = results[m][key]
            mean = np.mean([r["mean"] for r in rows])
            wg = np.mean([r["worst_group"] for r in rows])
            cv = np.mean([r["cvar10"] for r in rows])
            sd = np.std([r["mean"] for r in rows])
            print(f"      {name}: 均值 {mean:5.1%}±{sd:4.1%}  "
                  f"最差组 {wg:5.1%}  CVaR10 {cv:5.1%}")
    print("=" * 76)


def main():
    tasks, edges, nodes = build_kg()
    part_kg(tasks, edges, nodes)
    part_dr()


if __name__ == "__main__":
    main()
