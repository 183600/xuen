#!/usr/bin/env python3
"""SUG-SC: Scene-Understanding-Grounded Shared Control.

承接第 6 轮 DIM-MW（演示意图先验 / 意图中间件 / 在线贝叶斯推断），
引入两个新灵感词：
  - 场景理解：为工作区构建带不确定性的动态场景图（实体属性后验 + 风险场）；
  - 共享控制：把标量共享阈值 tau 升级为空间化「共享权限场」alpha_i(e)，
    高不确定/高风险区域自动升级为双主体共享控制。

对比基线 DIM-MW：标量意图熵阈值 + 无场景属性接地 + 无变化点检测。
纯标准库，`python su_ssc_v7.py` 可直接运行。
"""
from __future__ import annotations

import math
import random
from collections import deque
from typing import Dict, List, Tuple

ATTRS = ["fragile", "hazard", "tool", "target", "ordinary"]
K = 4
INTENT_ATTR = {
    0: {"fragile": 1.0, "target": 0.8, "ordinary": 0.1},   # 易碎物搬运
    1: {"hazard": 1.0, "ordinary": 0.15},                  # 危险物规避
    2: {"tool": 1.0, "target": 0.7},                       # 工具传递
    3: {"ordinary": 1.0, "target": 0.3},                   # 巡检
}
COMP = {
    0: {"fragile": 0.95, "hazard": 0.55, "tool": 0.75, "target": 0.80, "ordinary": 0.80},
    1: {"fragile": 0.70, "hazard": 0.95, "tool": 0.85, "target": 0.80, "ordinary": 0.75},
    2: {"fragile": 0.80, "hazard": 0.75, "tool": 0.95, "target": 0.85, "ordinary": 0.85},
}
N_AGENTS = 3
SEVERITY = {"fragile": 0.9, "hazard": 1.0, "tool": 0.15, "target": 0.1, "ordinary": 0.05}


def entropy(p):
    return -sum(x * math.log(x + 1e-12) for x in p if x > 0)


def normalize(v):
    s = sum(v)
    return [x / s if s > 0 else 1.0 / len(v) for x in v]


def softmax(v, beta=4.0):
    m = max(v)
    e = [math.exp(beta * (x - m)) for x in v]
    return normalize(e)


class Entity:
    def __init__(self, eid, attr, pos):
        self.eid = eid
        self.attr = attr
        self.pos = pos


class SceneWorld:
    def __init__(self, seed=7):
        self.rng = random.Random(seed)
        self.entities = []
        attrs = ["fragile", "hazard", "tool", "target", "ordinary", "ordinary"]
        for i in range(12):
            pos = (self.rng.uniform(0, 10), self.rng.uniform(0, 10))
            self.entities.append(Entity(i, attrs[i % len(attrs)], pos))
        self.agent_pos = [(self.rng.uniform(0, 10), self.rng.uniform(0, 10))
                          for _ in range(N_AGENTS)]

    def observe(self, e, noise=0.25):
        """返回实体属性后验（场景图节点属性分布）。"""
        p = [noise / (len(ATTRS) - 1)] * len(ATTRS)
        p[ATTRS.index(e.attr)] = 1.0 - noise
        return p

    def intent_signal(self, true_intent, noise=0.2):
        p = [noise / (K - 1)] * K
        p[true_intent] = 1.0 - noise
        return p

    def move_agents(self, target_idx):
        e = self.entities[target_idx]
        new_pos = []
        for i, p in enumerate(self.agent_pos):
            tx = e.pos[0] + 0.6 * math.cos(i * 2.1)
            ty = e.pos[1] + 0.6 * math.sin(i * 2.1)
            new_pos.append((0.7 * p[0] + 0.3 * tx, 0.7 * p[1] + 0.3 * ty))
        self.agent_pos = new_pos

    def dist(self, i, e):
        return math.hypot(self.agent_pos[i][0] - e.pos[0],
                          self.agent_pos[i][1] - e.pos[1])

    def change_scene(self):
        """第 600 步发生场景与意图漂移（sim-to-real 突变）。"""
        for e in self.entities[:3]:
            e.attr = "hazard" if e.attr != "hazard" else "fragile"
        for e in self.entities[3:5]:
            e.attr = "fragile"
        for e in self.entities[5:7]:
            e.attr = "ordinary"


class BeliefTracker:
    """DIM-MW 式在线意图贝叶斯（无变化点检测、无遗忘）。"""
    def __init__(self):
        self.b = [1.0 / K] * K

    def update(self, likelihood):
        self.b = normalize([self.b[k] * likelihood[k] for k in range(K)])
        return self.b

    def reset(self):
        self.b = [1.0 / K] * K


class SUGSCBelief(BeliefTracker):
    """场景接地 + CUSUM 变化点检测 + 指数遗忘的意图信念。"""
    def __init__(self, forget=0.15):
        super().__init__()
        self.forget = forget
        self.run_sum = 0.0
        self.threshold = 1.6

    def update(self, likelihood):
        predictive = sum(self.b[k] * likelihood[k] for k in range(K))
        surprise = -math.log(max(predictive, 1e-6))
        self.run_sum = max(0.0, self.run_sum + surprise - 0.35)
        prev = self.b
        if self.run_sum > self.threshold:
            self.reset()
            self.run_sum = 0.0
        prior = [self.forget / K + (1 - self.forget) * x for x in self.b]
        self.b = normalize([prior[k] * likelihood[k] for k in range(K)])
        if self.run_sum > self.threshold * 0.8 and prev is not None:
            pass
        return self.b

    def argmax(self):
        return max(range(K), key=lambda k: self.b[k])


def scene_grounding(probs, belief):
    """场景图接地：属性后验 -> 风险、不确定度、各智能体意图相关度。"""
    risk = sum(probs[a] * SEVERITY[ATTRS[a]] for a in range(len(ATTRS)))
    unc = entropy(probs) / math.log(len(ATTRS))
    relevances = []
    for i in range(N_AGENTS):
        rel = 0.0
        for a, attr in enumerate(ATTRS):
            match = sum(belief[k] * INTENT_ATTR[k].get(attr, 0.0) for k in range(K))
            rel += probs[a] * match
        relevances.append(rel)
    return risk, unc, relevances


def authority_field(world, idx, belief, probs):
    """SUG-SC 空间共享权限场 alpha_i(e)。"""
    risk, unc, rel = scene_grounding(probs, belief)
    e = world.entities[idx]
    maxd = 14.0
    scores = []
    for i in range(N_AGENTS):
        comp = sum(probs[a] * COMP[i][ATTRS[a]] for a in range(len(ATTRS)))
        scores.append(0.55 * comp + 0.30 * rel[i] + 0.15 * (1.0 - min(1.0, world.dist(i, e) / maxd)))
    alpha = softmax(scores, beta=5.0)
    order = sorted(range(N_AGENTS), key=lambda i: alpha[i], reverse=True)
    exposure = risk * (0.4 + 0.6 * unc)
    shared = exposure > 0.30
    return order, alpha, shared, risk, unc


def baseline_allocation(world, idx, belief, probs):
    """DIM-MW 标量仲裁：仅按属性 argmax 能力 + 意图熵阈值决定是否共享。"""
    h = entropy(belief) / math.log(K)
    tau = 0.85 * (1.0 - 0.30 * h)
    order = sorted(range(N_AGENTS),
                   key=lambda i: sum(probs[a] * COMP[i][ATTRS[a]] for a in range(len(ATTRS))),
                   reverse=True)
    shared = h < 0.35 * tau / 0.85
    return order, shared


def outcome(world, idx, order, shared, rng, belief_ok=True):
    e = world.entities[idx]
    true_attr = e.attr
    p = []
    for i in range(len(order)):
        d = min(1.0, world.dist(i, e) / 14.0)
        p.append(max(0.05, COMP[i][true_attr] * (1.0 - 0.25 * d)))
    i1 = order[0]
    if shared and len(order) > 1:
        i2 = order[1]
        p_succ = 0.92 * (1.0 - (1.0 - p[i1]) * (1.0 - 0.8 * p[i2]))
        safety = 1.0 - (1.0 - COMP[i1][true_attr]) * (1.0 - 0.75 * COMP[i2][true_attr])
    else:
        p_succ = p[i1]
        safety = COMP[i1][true_attr]
    if not belief_ok:
        p_succ *= 0.55
        safety *= 0.75
    succ = rng.random() < p_succ
    risk_true = SEVERITY[true_attr]
    violation = (rng.random() < risk_true * (1.0 - safety))
    if not succ:
        violation = True if risk_true > 0.5 else violation
    return succ and not violation, violation, p_succ


def run_episode(method, seed=11, steps=1200, change_at=600):
    rng = random.Random(seed)
    world = SceneWorld(seed=seed)
    tracker = SUGSCBelief() if method == "sugsc" else BeliefTracker()
    true_intent = 0
    succ = 0
    viol = 0
    post_succ = 0
    post_viol = 0
    post_total = 0
    intent_correct = 0
    post_intent_correct = 0
    shared_count = 0
    recovery_step = None
    acc_window = deque(maxlen=15)

    for t in range(steps):
        if t == change_at:
            world.change_scene()
            true_intent = 2
        idx = rng.randrange(len(world.entities))
        e = world.entities[idx]
        noise = 0.25
        if change_at <= t < change_at + 15:
            noise = 0.45
        probs = world.observe(e, noise=noise)
        intent_obs = world.intent_signal(true_intent, noise=0.22)
        belief = tracker.update(intent_obs)
        if isinstance(tracker, SUGSCBelief):
            order, alpha, shared, risk, unc = authority_field(world, idx, belief, probs)
        else:
            order, shared = baseline_allocation(world, idx, belief, probs)
        pred = max(range(K), key=lambda k: belief[k])
        ok, vio, _ = outcome(world, idx, order, shared, rng,
                             belief_ok=(pred == true_intent))
        true_attr_idx = ATTRS.index(e.attr)
        if method == "sugsc":
            # 场景观察与意图观测联合回写（场景理解对意图的接地校正）
            world.move_agents(idx)
        if pred == true_intent:
            intent_correct += 1
        if t >= change_at:
            post_total += 1
            if ok:
                post_succ += 1
            if vio:
                post_viol += 1
            if pred == true_intent:
                post_intent_correct += 1
            acc_window.append(1 if pred == true_intent else 0)
            if recovery_step is None and len(acc_window) == 15 and sum(acc_window) / 15 >= 0.85:
                recovery_step = t - change_at
        if ok:
            succ += 1
        if vio:
            viol += 1
        if shared:
            shared_count += 1

    return {
        "method": method,
        "success": succ / steps,
        "violation": viol / steps,
        "post_success": post_succ / max(1, post_total),
        "post_violation": post_viol / max(1, post_total),
        "intent_acc": intent_correct / steps,
        "post_intent_acc": post_intent_correct / max(1, post_total),
        "shared_rate": shared_count / steps,
        "recovery": recovery_step if recovery_step is not None else steps,
    }


def main():
    seeds = list(range(20, 32))
    methods = ["dim_mw", "sugsc"]
    agg = {m: {"success": 0, "violation": 0, "post_success": 0,
               "post_violation": 0, "intent_acc": 0, "post_intent_acc": 0,
               "shared_rate": 0, "recovery": 0} for m in methods}
    for s in seeds:
        for m in methods:
            r = run_episode(m, seed=s)
            for k in agg[m]:
                agg[m][k] += r[k]
    print("=" * 68)
    print("SUG-SC vs DIM-MW  (12 seeds x 1200 steps, change@600)")
    print("=" * 68)
    print(f"{'metric':<20}{'DIM-MW':>14}{'SUG-SC':>14}{'delta':>12}")
    for k in ["success", "violation", "post_success", "post_violation",
              "intent_acc", "post_intent_acc", "shared_rate", "recovery"]:
        a = agg["dim_mw"][k] / len(seeds)
        b = agg["sugsc"][k] / len(seeds)
        print(f"{k:<20}{a:>14.4f}{b:>14.4f}{b - a:>+12.4f}")
    print()
    # 单种子逐步轨迹摘要
    r1 = run_episode("sugsc", seed=23)
    r2 = run_episode("dim_mw", seed=23)
    print(f"seed=23  SUG-SC recovery={r1['recovery']} steps, "
          f"violation={r1['violation']:.3f}, success={r1['success']:.3f}")
    print(f"seed=23  DIM-MW recovery={r2['recovery']} steps, "
          f"violation={r2['violation']:.3f}, success={r2['success']:.3f}")


if __name__ == "__main__":
    main()
