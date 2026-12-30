#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""USM-Stack v1 — UniBot 新一轮（灵感词：多传感器融合 / 语义建图）机制自检

F 层 FusionGate：可靠性门控融合 vs 等权/静态权重；模态失配与过度自信压力测试；
                 成本感知的模态阶梯 + 推理侧升级策略（只在cheap模态不确定时才跑视觉编码器）。
M 层 SemanticMap：不确定性感知的目标中心语义地图（存在log-odds + 类别投票 + 位置贝叶斯更新
                 + 遮挡感知的漏检处理） vs 逐帧接地 / EMA 记忆；遮挡、移动、掉落、杂波、混合干扰。

纯机制级自检（参数化生成模型 + 蒙特卡洛），非真机结果。
"""
from __future__ import annotations
import numpy as np

SEED = 20261230


# ============================================================================
# F 层：多传感器融合（可靠性门控 + 成本阶梯）
# ============================================================================

MODS = ["vision", "proprio", "language", "contact"]
SCEN = ["normal", "lighting", "background", "occlusion", "moved", "interference", "blind"]

# 各泛化场景下各模态对同一潜变量（K=4 候选假设）的可靠度（参数化假设）
P_REL = {
    "normal":       {"vision": 0.95, "proprio": 0.78, "language": 0.88, "contact": 0.72},
    "lighting":     {"vision": 0.55, "proprio": 0.78, "language": 0.88, "contact": 0.72},
    "background":   {"vision": 0.70, "proprio": 0.78, "language": 0.88, "contact": 0.72},
    "occlusion":    {"vision": 0.25, "proprio": 0.78, "language": 0.88, "contact": 0.72},
    "moved":        {"vision": 0.82, "proprio": 0.68, "language": 0.68, "contact": 0.86},
    "interference": {"vision": 0.45, "proprio": 0.70, "language": 0.70, "contact": 0.80},
    "blind":        {"vision": 0.08, "proprio": 0.80, "language": 0.88, "contact": 0.75},
}
LAT_MS = {"vision": 35.0, "proprio": 2.0, "language": 1.0, "contact": 4.0}
BW_MBS = {"vision": 36.9, "proprio": 0.0, "language": 0.0, "contact": 0.0}
K = 4
N_F = 20000


def _logit(p: float) -> float:
    p = float(np.clip(p, 0.02, 0.98))
    return float(np.log(p / (1.0 - p)))


def _gen_votes(p: dict, rng: np.random.Generator, n: int, conf_mode: str):
    """生成 n 个 trial：真值均匀，各模态按可靠度 p 独立投票。
    conf_mode: 'cal' 置信度围绕真实可靠度；'over' 始终过度自信（分布漂移压力）。"""
    true = rng.integers(0, K, n)
    votes = np.zeros((n, len(MODS)), dtype=np.int64)
    conf = np.zeros((n, len(MODS)), dtype=np.float64)
    for j, m in enumerate(MODS):
        correct = rng.random(n) < p[m]
        wrong = rng.integers(0, K, n)
        wrong = np.where(wrong == true, (wrong + 1) % K, wrong)
        votes[:, j] = np.where(correct, true, wrong)
        if conf_mode == "cal":
            center = p[m]
            conf[:, j] = np.clip(center + rng.normal(0.0, 0.08, n), 0.05, 0.95)
        else:
            center = 0.90
            conf[:, j] = np.clip(center + rng.normal(0.0, 0.05, n), 0.05, 0.95)
    return true, votes, conf


def _fuse(votes: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """加权投票；weights: n x M，返回 n 维 argmax。"""
    n = votes.shape[0]
    score = np.zeros((n, K), dtype=np.float64)
    for j in range(votes.shape[1]):
        np.add.at(score, (np.arange(n), votes[:, j]), weights[:, j])
    return score.argmax(axis=1), score


def _agreement_weights(votes: np.ndarray, base: np.ndarray) -> np.ndarray:
    """一致性门：每个模态的有效权重 = base_w * 其他模态按 base_w 加权后与它同票的比例。"""
    n, m = votes.shape
    out = np.zeros((n, m), dtype=np.float64)
    for j in range(m):
        agree = np.zeros(n)
        denom = np.zeros(n)
        for k in range(m):
            if k == j:
                continue
            agree += base[:, k] * (votes[:, j] == votes[:, k])
            denom += base[:, k]
        a = agree / np.maximum(denom, 1e-9)
        out[:, j] = base[:, j] * (0.20 + 0.80 * a)
    return out


def _run_fusion(rng: np.random.Generator, conf_mode: str = "cal"):
    rows = []
    for s in SCEN:
        true, votes, conf = _gen_votes(P_REL[s], rng, N_F, conf_mode)
        one = np.ones_like(conf)
        static = np.tile(np.array([_logit(P_REL["normal"][m]) for m in MODS]), (N_F, 1))
        w_cal = np.vectorize(_logit)(conf)
        w_rob = _agreement_weights(votes, w_cal)
        preds = {
            "equal": _fuse(votes, one)[0],
            "static": _fuse(votes, static)[0],
            "rgf_cal": _fuse(votes, w_cal)[0],
            "rgf_robust": _fuse(votes, w_rob)[0],
        }
        row = {k: float((v == true).mean()) for k, v in preds.items()}
        rows.append((s, row))
    return rows


def part_fusion() -> None:
    rng = np.random.default_rng(SEED)
    print("=" * 78)
    print("[F] 多传感器可靠性门控融合（K=4 候选假设，每场景 n=20000）")
    for mode, title in (("cal", "校准置信度（置信度随真实可靠度漂移）"),
                        ("over", "过度自信压力（所有场景置信度均 ~0.90）")):
        rows = _run_fusion(rng, mode)
        print(f"  -- {title} --")
        print(f"    {'场景':<12s}" + "".join(f"{k:<13s}" for k in ["equal", "static", "rgf_cal", "rgf_robust"]))
        for s, r in rows:
            print(f"    {s:<12s}" + "".join(f"{r[k]:<13.3f}" for k in ["equal", "static", "rgf_cal", "rgf_robust"]))
        means = {k: np.mean([r[k] for _, r in rows]) for k in ["equal", "static", "rgf_cal", "rgf_robust"]}
        worst = {k: np.min([r[k] for _, r in rows]) for k in ["equal", "static", "rgf_cal", "rgf_robust"]}
        print("    " + "均值: " + ", ".join(f"{k}={means[k]:.3f}" for k in means)
              + " | 最差场景: " + ", ".join(f"{k}={worst[k]:.3f}" for k in worst))

    # 模态子集阶梯：全场景平均准确率 vs 平均推理延迟 / 原始像素带宽
    print("  -- 模态阶梯（全场景平均准确率 vs 成本）--")
    true_by_s = {}
    votes_by_s = {}
    conf_by_s = {}
    for s in SCEN:
        t, v, c = _gen_votes(P_REL[s], rng, N_F, "cal")
        true_by_s[s], votes_by_s[s], conf_by_s[s] = t, v, c
    subsets = [("vision_only", (0,)), ("cheap3", (1, 2, 3)),
               ("vision+proprio", (0, 1)), ("vision+proprio+contact", (0, 1, 3)),
               ("all4", (0, 1, 2, 3))]
    for name, idx in subsets:
        accs = []
        for s in SCEN:
            t = true_by_s[s]; v = votes_by_s[s][:, idx]; c = conf_by_s[s][:, idx]
            w = np.vectorize(_logit)(c)
            accs.append(float((_fuse(v, w)[0] == t).mean()))
        lat = sum(LAT_MS[MODS[i]] for i in idx)
        bw = sum(BW_MBS[MODS[i]] for i in idx)
        print(f"    {name:<24s} mean_acc={np.mean(accs):.3f} worst={np.min(accs):.3f} "
              f"lat={lat:5.1f}ms bw={bw:5.1f}MB/s")

    # 推理侧升级：先融合 cheap3；若后验最大概率 < tau 才调用视觉编码器
    print("  -- 成本感知升级策略（cheap3 先行；置信度不足才跑视觉）--")
    for tau in (0.55, 0.65, 0.75, 0.85, 1.01):
        accs, vrates = [], []
        for s in SCEN:
            t, v, c = true_by_s[s], votes_by_s[s], conf_by_s[s]
            # cheap 后验概率（softmax over score）
            idx = (1, 2, 3)
            w = np.vectorize(_logit)(c[:, idx])
            sc = _fuse(v[:, idx], w)[1]
            sc = sc - sc.max(axis=1, keepdims=True)
            prob = np.exp(sc) / np.exp(sc).sum(axis=1, keepdims=True)
            mconf = prob.max(axis=1)
            use_v = mconf < tau
            pred = _fuse(v[:, idx], w)[0]
            if use_v.any():
                vv = v[use_v][:, [0, 1, 2, 3]]
                cc = c[use_v][:, [0, 1, 2, 3]]
                ww = np.vectorize(_logit)(cc)
                pred[use_v] = _fuse(vv, ww)[0]
            accs.append(float((pred == t).mean()))
            vrates.append(float(use_v.mean()))
        print(f"    tau={tau:<5.2f} mean_acc={np.mean(accs):.3f} worst={np.min(accs):.3f} "
              f"avg_vision_call={np.mean(vrates):.1%} "
              f"avg_lat={(1 - np.mean(vrates)) * 7.0 + np.mean(vrates) * (7.0 + 35.0):.1f}ms")


# ============================================================================
# M 层：目标中心语义地图（存在 log-odds + 类别 + 位置贝叶斯 + 遮挡感知漏检）
# ============================================================================

N_OBJ = 6
T = 80
MEAS_VAR = 0.025 ** 2
GATE2 = 0.18 ** 2

SCEN_M = {
    "normal":       dict(det=0.90, label=0.95, fp=0.05, events=[]),
    "occlusion":    dict(det=0.90, label=0.92, fp=0.05, events=[("occlude", 20, 35)]),
    "clutter":      dict(det=0.85, label=0.65, fp=0.50, events=[]),
    "moved":        dict(det=0.90, label=0.90, fp=0.05, events=[("move", 30), ("move", 60)]),
    "dropped":      dict(det=0.90, label=0.95, fp=0.05, events=[("drop", 30)]),
    "interference": dict(det=0.80, label=0.75, fp=0.30, events=[("move", 25), ("drop", 55)]),
    "occlude_drop": dict(det=0.90, label=0.92, fp=0.05, events=[("occlude", 20, 35), ("drop", 24)]),
}


def _sim_detections(true_pos, exists, cfg, t, occluded, rng):
    dets = []
    det_p = cfg["det"] * (0.04 if occluded else 1.0)
    for i in range(N_OBJ):
        if not exists[i]:
            continue
        if rng.random() < det_p:
            pos = true_pos[i] + rng.normal(0.0, 0.025, 2)
            lab = i if rng.random() < cfg["label"] else int(rng.integers(0, N_OBJ))
            dets.append((pos, lab))
    n_fp = rng.poisson(cfg["fp"] * (0.2 if occluded else 1.0))
    for _ in range(n_fp):
        pos = rng.uniform(0.0, 1.0, 2)
        lab = int(rng.integers(0, N_OBJ))
        dets.append((pos, lab))
    return dets


class EMA:
    def __init__(self, alpha=0.30, gate=0.15, max_age=10):
        self.alpha, self.gate, self.max_age = alpha, gate, max_age
        self.pos = None
        self.age = 0
        self.present = False

    def step(self, dets):
        cand = [(p, l) for p, l in dets if l == 0]
        if self.pos is not None and cand:
            d = np.linalg.norm(np.array([p for p, _ in cand]) - self.pos, axis=1)
            j = int(d.argmin())
            if d[j] < self.gate:
                self.pos = (1 - self.alpha) * self.pos + self.alpha * cand[j][0]
                self.age = 0
                self.present = True
                return self.present, self.pos
        if not self.present and cand:
            self.pos = cand[0][0].copy()
            self.age = 0
            self.present = True
            return self.present, self.pos
        self.age += 1
        if self.age > self.max_age:
            self.present = False
        return self.present, self.pos


class SemanticMap:
    """对象槽：存在 log-odds、类别票数、位置均值/方差、最近观测时刻。"""
    def __init__(self, hit=1.73, miss=0.80, init_l=-0.40, q=0.0004,
                 thresh=1.0, occl_vis=0.35, max_slots=40):
        self.hit, self.miss, self.init_l = hit, miss, init_l
        self.q, self.thresh, self.occl_vis, self.max_slots = q, thresh, occl_vis, max_slots
        self.slots = []

    def _new_slot(self, pos, lab):
        counts = np.zeros(N_OBJ)
        counts[lab] = 1.0
        return dict(mu=np.array(pos, dtype=float).copy(), var=np.full(2, MEAS_VAR),
                    l=self.init_l, counts=counts, seen=0)

    def step(self, dets):
        # 预测
        for s in self.slots:
            s["var"] = s["var"] + self.q
        # 估计全局可见度（用地图中已确认槽的匹配比例）
        active = [s for s in self.slots if s["l"] > 0.0]
        assoc = {}       # slot_idx -> det_idx
        matched_slots = set()
        pairs = []
        for si, s in enumerate(self.slots):
            for di, (pos, lab) in enumerate(dets):
                d2 = float(np.sum((np.array(pos) - s["mu"]) ** 2) / (s["var"].mean() + MEAS_VAR))
                cat_mass = s["counts"] / max(s["counts"].sum(), 1.0)
                # 类别只作为软门限：新槽类别未稳时允许改判；错的 FP 类别增加代价
                cost = d2 + (0.0 if cat_mass[lab] >= 0.25 else 6.0)
                if cost < 12.0:
                    pairs.append((cost, si, di))
        pairs.sort(key=lambda x: x[0])
        used_d = set()
        for cost, si, di in pairs:
            if si in assoc or di in used_d:
                continue
            assoc[si] = di
            used_d.add(di)
            matched_slots.add(si)
        visibility = len(matched_slots) / max(len(active), 1) if active else 1.0
        occluded = visibility < self.occl_vis and len(active) >= 2
        miss_pen = 0.02 if occluded else self.miss
        # 更新槽 / 漏检
        for si, s in enumerate(self.slots):
            if si in assoc:
                pos, lab = dets[assoc[si]]
                K_gain = s["var"] / (s["var"] + MEAS_VAR)
                s["mu"] = s["mu"] + K_gain * (np.array(pos) - s["mu"])
                s["var"] = (1.0 - K_gain) * s["var"]
                s["counts"][lab] += 1.0
                s["l"] = float(np.clip(s["l"] + self.hit, -6.0, 4.0))
                s["seen"] = 0
            else:
                s["l"] = float(np.clip(s["l"] - miss_pen, -6.0, 6.0))
                s["seen"] += 1
        # 未关联检测 -> 新槽（延迟确认，避免一次 FP 即污染地图）
        for di, (pos, lab) in enumerate(dets):
            if di in used_d:
                continue
            if len(self.slots) < self.max_slots:
                self.slots.append(self._new_slot(pos, lab))
            else:
                # 替换存在度最低的槽
                si_min = int(np.argmin([s["l"] for s in self.slots]))
                if self.slots[si_min]["l"] < -2.0:
                    self.slots[si_min] = self._new_slot(pos, lab)
        self.slots = [s for s in self.slots if s["l"] > -4.0]
        return self.query()

    def query(self):
        best = None
        for s in self.slots:
            if s["l"] < self.thresh:
                continue
            total = s["counts"].sum()
            if total <= 0 or s["counts"][0] / total < 0.55:
                continue
            if best is None or s["l"] > best["l"]:
                best = s
        if best is None:
            return False, None
        return True, best["mu"].copy()


def _run_episode(scenario: str, method: str, rng: np.random.Generator, return_events=False):
    cfg = SCEN_M[scenario]
    true_pos = rng.uniform(0.12, 0.88, (N_OBJ, 2))
    exists = np.ones(N_OBJ, dtype=bool)
    occl_start, occl_end = (None, None)
    for ev in cfg["events"]:
        if ev[0] == "occlude":
            occl_start, occl_end = ev[1], ev[2]

    if method == "frame":
        obj = None
    elif method == "ema":
        obj = EMA()
    else:
        obj = SemanticMap()

    # 记录 step 级指标
    n_true_present = 0
    n_correct_present = 0
    n_absent = 0
    n_false_present = 0
    n_wrong_loc = 0
    errs = []
    move_steps = []
    post_move = {}   # move_step -> latency tracking
    reacq_lat = []
    last_correct = 0
    for t in range(T):
        # 事件：移动 / 丢弃
        for ev in cfg["events"]:
            if ev[0] == "move" and ev[1] == t:
                true_pos[0] = rng.uniform(0.12, 0.88, 2)
                move_steps.append(t)
                post_move[t] = None
            if ev[0] == "drop" and ev[1] == t:
                exists[0] = False
        occluded = (occl_start is not None and occl_start <= t < occl_end)
        dets = _sim_detections(true_pos, exists, cfg, t, occluded, rng)

        if method == "frame":
            cand = [(p, l) for p, l in dets if l == 0]
            if cand:
                # 无记忆：取第一个（随机顺序由生成顺序决定）
                pred, pos = True, cand[0][0]
            else:
                pred, pos = False, None
        elif method == "ema":
            pred, pos = obj.step(dets)
        else:
            pred, pos = obj.step(dets)

        true_present = bool(exists[0])
        err = None
        if true_present:
            n_true_present += 1
            if pred and pos is not None:
                e = float(np.linalg.norm(pos - true_pos[0]))
                err = e
                if e < 0.12:
                    n_correct_present += 1
                    for m in post_move:
                        if post_move[m] is None:
                            post_move[m] = t - m
                else:
                    n_wrong_loc += 1
        else:
            n_absent += 1
            if pred:
                n_false_present += 1
        if err is not None:
            errs.append(err)

    recall = n_correct_present / max(n_true_present, 1)
    ghost = n_false_present / max(n_absent, 1) if n_absent else np.nan
    wrong_loc = n_wrong_loc / max(n_true_present, 1)
    mean_err = float(np.mean(errs)) if errs else np.nan
    for m in post_move:
        reacq_lat.append(post_move[m] if post_move[m] is not None else T - m)
    return dict(recall=recall, ghost=ghost, wrong_loc=wrong_loc,
                mean_err=mean_err, reacq=(float(np.mean(reacq_lat)) if reacq_lat else np.nan))


def part_map() -> None:
    rng = np.random.default_rng(SEED + 1)
    E = 300
    print("=" * 78)
    print("[M] 目标中心语义地图 vs 逐帧/EMA（6 物体俯视平面，80 步，300 episodes/场景）")
    print(f"    {'场景':<12s} {'方法':<7s} {'目标召回':>8s} {'错误位置':>8s} {'幽灵存在':>8s} "
          f"{'平均误差':>8s} {'移动重获':>8s}")
    methods = ["frame", "ema", "map"]
    all_res = {}
    for s in SCEN_M:
        res = {m: [] for m in methods}
        for _ in range(E):
            for m in methods:
                res[m].append(_run_episode(s, m, rng))
        all_res[s] = res
        for m in methods:
            r = res[m]
            recall = np.mean([x["recall"] for x in r])
            wrong = np.mean([x["wrong_loc"] for x in r])
            ghost = np.nanmean([x["ghost"] for x in r]) if s in ("dropped", "interference", "occlude_drop") else np.nan
            err = np.nanmean([x["mean_err"] for x in r])
            reacq = np.nanmean([x["reacq"] for x in r]) if s in ("moved", "interference") else np.nan
            ghost_s = f"{ghost:8.3f}" if not np.isnan(ghost) else "       -"
            reacq_s = f"{reacq:8.1f}" if not np.isnan(reacq) else "       -"
            print(f"    {s:<12s} {m:<7s} {recall:8.3f} {wrong:8.3f} {ghost_s} {err:8.3f} {reacq_s}")
    print("=" * 78)


if __name__ == "__main__":
    part_fusion()
    part_map()
