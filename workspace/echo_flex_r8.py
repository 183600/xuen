#!/usr/bin/env python3
"""ECHO-Flex: 评测指标驱动的语音-几何-意图对齐控制
第 8 轮灵感循环产物 - 基于 Geo-Flex-GNN (R7) 的迭代改进

核心创新：
1. 将 ASR N-best 语音假设接入 DIM-MW 意图先验与 Geo-Flex 几何图
2. 以 CAGER（语义-几何动作误差率）等评测指标驱动 N-best 重排
3. 温度校准 + 风险-覆盖率弃权，防止单一指标被“刷分”
"""

import math
import random
import statistics
from dataclasses import dataclass
from typing import List, Tuple, Dict

ACTIONS = ["left", "right", "forward", "back", "grasp", "stop"]
QUALIFIERS = ["narrow", "wide", "near", "far"]

LEXICON = {
    "left": "left", "lift": "left",
    "right": "right", "write": "right",
    "forward": "forward", "four": "forward",
    "back": "back", "bag": "back",
    "grasp": "grasp", "grass": "grasp",
    "stop": "stop", "step": "stop",
}

CONFUSIONS = {
    "left": ["right", "forward"],
    "right": ["left", "back"],
    "forward": ["back", "left"],
    "back": ["forward", "right"],
    "grasp": ["stop", "forward"],
    "stop": ["grasp", "back"],
}

INV_LEX = {}
for _raw, _canon in LEXICON.items():
    INV_LEX.setdefault(_canon, []).append(_raw)


@dataclass
class Hypothesis:
    raw_tokens: Tuple[str, str]
    logit: float
    asr_prob: float


def parse_action(raw: str) -> str:
    return LEXICON.get(raw, raw)


def cager(chosen_action: str, chosen_qualifier: str,
          ref_action: str, ref_qualifier: str) -> float:
    cost = 0.0
    if chosen_action != ref_action:
        cost += 1.0
    if chosen_qualifier != ref_qualifier:
        cost += 0.5
    return cost / 1.5


def geometry_success(action: str, scene: Dict) -> Tuple[float, float]:
    """返回 (P_success, risk)，由 R7 几何图稀疏/宽敞统计近似。"""
    feasible = scene["feasible_action"]
    if action == feasible:
        return 0.92, 0.05
    if action == "stop":
        return 0.58, 0.14
    return 0.20, 0.68


def softmax(x: List[float]) -> List[float]:
    m = max(x)
    e = [math.exp(v - m) for v in x]
    s = sum(e)
    return [v / s for v in e]


def generate_trial(rng: random.Random, noise: float):
    feasible = rng.choice(ACTIONS)
    ref_action = feasible if rng.random() < 0.88 else rng.choice(ACTIONS)
    ref_qualifier = rng.choice(QUALIFIERS)

    ref_raw = (ref_action, ref_qualifier)

    n_best = 5
    raw_candidates = [(ref_action, ref_qualifier)]
    for _ in range(n_best - 1):
        act = ref_action
        qual = ref_qualifier
        if rng.random() < noise:
            act = rng.choice(CONFUSIONS[ref_action])
        if rng.random() < noise * 0.35:
            qual = rng.choice(QUALIFIERS)
        canon = parse_action(act)
        word = rng.choice(INV_LEX[canon]) if rng.random() < 0.30 else canon
        raw_candidates.append((word, qual))

    uniq = list(dict.fromkeys(raw_candidates))
    while len(uniq) < n_best:
        act = rng.choice(ACTIONS)
        uniq.append((rng.choice(INV_LEX[act]), rng.choice(QUALIFIERS)))

    # 打分：语义正确性 + 声学噪声，再乘以过度自信系数 2.5 模拟未校准 ASR
    logits = []
    for word, qual in uniq:
        a = parse_action(word)
        correct = 0.0
        if a == ref_action:
            correct += 2.0
        if qual == ref_qualifier:
            correct += 0.7
        logits.append(correct * 1.4 + rng.gauss(0, 0.9 + noise))
    # 2.5x 增益模拟未校准 ASR 的失配 logits
    logits = [l * 2.5 for l in logits]
    probs = softmax(logits)

    hyps = [Hypothesis(raw_tokens=t, logit=l, asr_prob=p)
            for t, l, p in zip(uniq, logits, probs)]
    hyps.sort(key=lambda h: -h.logit)
    scene = {"feasible_action": feasible, "ref_action": ref_action,
             "ref_qualifier": ref_qualifier, "ref_raw": ref_raw}
    return ref_raw, ref_action, ref_qualifier, scene, hyps


def select_rover(hyps: List[Hypothesis]) -> Hypothesis:
    votes: Dict[Tuple[str, str], float] = {}
    for h in hyps:
        key = (parse_action(h.raw_tokens[0]), h.raw_tokens[1])
        votes[key] = votes.get(key, 0.0) + h.asr_prob
    best_key = max(votes, key=votes.get)
    for h in hyps:
        if (parse_action(h.raw_tokens[0]), h.raw_tokens[1]) == best_key:
            return h
    return hyps[0]


def select_metric_rerank(hyps: List[Hypothesis], scene: Dict, beta: float,
                         gamma: float, temperature: float,
                         calibrated: bool) -> Tuple[Hypothesis, float]:
    T = temperature if calibrated else 1.0
    scores = []
    for h in hyps:
        a = parse_action(h.raw_tokens[0])
        p_succ, risk = geometry_success(a, scene)
        scores.append(h.logit / T + beta * math.log(p_succ + 1e-9) - gamma * risk)
    idx = max(range(len(hyps)), key=lambda i: scores[i])
    probs = softmax([h.logit / T for h in hyps])
    return hyps[idx], probs[idx]


def compute_ece(confidences: List[float], correct: List[float], n_bins: int = 10) -> float:
    if not confidences:
        return 0.0
    ece = 0.0
    n = len(confidences)
    for i in range(n_bins):
        lo, hi = i / n_bins, (i + 1) / n_bins
        idx = [j for j, c in enumerate(confidences)
               if (lo <= c < hi) or (i == n_bins - 1 and c == hi)]
        if idx:
            acc = sum(correct[j] for j in idx) / len(idx)
            conf = sum(confidences[j] for j in idx) / len(idx)
            ece += len(idx) / n * abs(acc - conf)
    return ece


def compute_aurc(confidences: List[float], correct: List[float]) -> float:
    if not confidences:
        return 0.0
    order = sorted(range(len(confidences)), key=lambda i: -confidences[i])
    errs = 0.0
    risk_sum = 0.0
    for k, i in enumerate(order, start=1):
        errs += 1.0 - correct[i]
        risk_sum += errs / k
    return risk_sum / len(order)


def evaluate(method: str, n_trials: int, noise: float, rng: random.Random,
             beta: float = 1.4, gamma: float = 0.4, temperature: float = 1.0,
             calibrated: bool = False, abstain_thresh: float = 0.0) -> Dict:
    cager_vals, correct_flags, confs = [], [], []
    n_abstain = 0
    safety_viol = 0
    accepted_count = 0
    for _ in range(n_trials):
        ref_raw, ref_action, ref_qual, scene, hyps = generate_trial(rng, noise)
        if method == "greedy":
            chosen = hyps[0]
            conf = chosen.asr_prob
            chosen_action = chosen.raw_tokens[0]
        elif method == "semantic":
            chosen = hyps[0]
            conf = chosen.asr_prob
            chosen_action = parse_action(chosen.raw_tokens[0])
        elif method == "rover":
            chosen = select_rover(hyps)
            conf = chosen.asr_prob
            chosen_action = parse_action(chosen.raw_tokens[0])
        else:
            chosen, conf = select_metric_rerank(
                hyps, scene, beta, gamma, temperature, calibrated)
            chosen_action = parse_action(chosen.raw_tokens[0])

        if abstain_thresh > 0.0 and conf < abstain_thresh:
            n_abstain += 1
            continue
        accepted_count += 1
        cager_vals.append(cager(chosen_action, chosen.raw_tokens[1],
                                ref_action, ref_qual))
        correct_flags.append(1.0 if chosen_action == ref_action else 0.0)
        confs.append(conf)
        _, risk = geometry_success(chosen_action, scene)
        if chosen_action != scene["feasible_action"] and risk > 0.5:
            safety_viol += 1

    tsr = sum(correct_flags) / len(correct_flags) if correct_flags else 0.0
    cager_mean = sum(cager_vals) / len(cager_vals) if cager_vals else 0.0
    return dict(
        cager=cager_mean,
        tsr=tsr,
        ece=compute_ece(confs, correct_flags),
        aurc=compute_aurc(confs, correct_flags),
        coverage=accepted_count / n_trials,
        abstain=n_abstain / n_trials,
        safety=safety_viol / n_trials,
    )


def fit_temperature(val_trials) -> float:
    best_T, best_nll = 1.0, 1e9
    for k in range(1, 31):
        T = k * 0.2
        nll = 0.0
        for ref_raw, ref_action, ref_qual, scene, hyps in val_trials:
            probs = softmax([h.logit / T for h in hyps])
            conf = min(max(probs[0], 1e-6), 1 - 1e-6)
            correct = parse_action(hyps[0].raw_tokens[0]) == ref_action
            nll += -math.log(conf) if correct else -math.log(1 - conf)
        nll /= len(val_trials)
        if nll < best_nll:
            best_nll, best_T = nll, T
    return best_T


def tune_beta(val_trials, gamma: float, T: float) -> float:
    best_beta, best_err = 1.0, 1e9
    for k in range(0, 31):
        beta = k * 0.1
        err = 0.0
        for ref_raw, ref_action, ref_qual, scene, hyps in val_trials:
            chosen, _ = select_metric_rerank(hyps, scene, beta, gamma, T, True)
            err += cager(parse_action(chosen.raw_tokens[0]),
                         chosen.raw_tokens[1], ref_action, ref_qual)
        err /= len(val_trials)
        if err < best_err:
            best_err, best_beta = err, beta
    return best_beta


def spearman(x: List[float], y: List[float]) -> float:
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for rank, i in enumerate(order):
            r[i] = float(rank)
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 0 else 0.0


def run_simulation():
    print("=" * 72)
    print("ECHO-Flex Simulation (Round 8): Speech + Metrics + Geo-Flex")
    print("=" * 72)
    rng = random.Random(42)

    val_noises = [0.10, 0.22, 0.35]
    val_trials = [generate_trial(rng, noise=val_noises[i % len(val_noises)])
                  for i in range(600)]
    T = fit_temperature(val_trials)
    beta = tune_beta(val_trials, gamma=0.4, T=T)
    print(f"\n[校准/指标调参] 温度 T* = {T:.2f} (原始 ASR logits 含 2.5x 增益，需校准)")
    print(f"[指标驱动重排] 验证集 CAGER 最优 beta* = {beta:.2f}")

    chosen_confs = []
    for ref_raw, ref_action, ref_qual, scene, hyps in val_trials:
        _, conf = select_metric_rerank(hyps, scene, beta, 0.4, T, True)
        chosen_confs.append(conf)
    chosen_confs.sort()
    abstain_thresh = chosen_confs[int(0.15 * len(chosen_confs))]
    print(f"[弃权阈值] tau_abstain = {abstain_thresh:.3f} (目标覆盖率 ~0.85)")

    noise_levels = [0.10, 0.22, 0.35]
    methods = [
        ("B1 greedy 1-best", "greedy", 1.0, 0.0, 1.0, False, 0.0),
        ("B2 semantic 1-best", "semantic", 1.0, 0.0, 1.0, False, 0.0),
        ("B3 ROVER", "rover", 1.0, 0.0, 1.0, False, 0.0),
        ("B4 rerank uncalib", "echo", 0.9, 0.4, 1.0, False, 0.0),
        ("ECHO-Flex (full)", "echo", beta, 0.4, T, True, abstain_thresh),
    ]

    all_results = {}
    for noise in noise_levels:
        print(f"\n--- noise = {noise} (500 trials) ---")
        print(f"{'method':<20}{'CAGER↓':>9}{'TSR↑':>9}{'ECE↓':>9}{'AURC↓':>9}"
              f"{'Coverage':>10}{'Safety↓':>9}")
        for mi, (name, m, b, g, temp, cal, thr) in enumerate(methods):
            seed = 1000 + int(noise * 1000)
            res = evaluate(m, 500, noise, random.Random(seed),
                           beta=b, gamma=g, temperature=temp,
                           calibrated=cal, abstain_thresh=thr)
            all_results[(noise, name)] = res
            print(f"{name:<20}{res['cager']:>9.3f}{res['tsr']:>9.3f}"
                  f"{res['ece']:>9.3f}{res['aurc']:>9.3f}"
                  f"{res['coverage']:>10.3f}{res['safety']:>9.3f}")

    print("\n[key comparison @ noise=0.22]")
    b1 = all_results[(0.22, "B1 greedy 1-best")]
    b4 = all_results[(0.22, "B4 rerank uncalib")]
    full = all_results[(0.22, "ECHO-Flex (full)")]
    print(f"CAGER: {b1['cager']:.3f} -> {full['cager']:.3f} "
          f"(-{(b1['cager'] - full['cager']) / b1['cager'] * 100:.1f}%)")
    print(f"TSR:   {b1['tsr']:.3f} -> {full['tsr']:.3f} "
          f"(+{(full['tsr'] - b1['tsr']) * 100:.1f} pp)")
    print(f"ECE:   {b1['ece']:.3f} -> {full['ece']:.3f} "
          f"(下降 {(b1['ece'] - full['ece']) / max(b1['ece'], 1e-9) * 100:.1f}%)")
    print(f"AURC:  {b1['aurc']:.3f} -> {full['aurc']:.3f}")
    print(f"Safety violation: {b1['safety']:.3f} -> {full['safety']:.3f}")
    print(f"Uncalibrated vs calibrated ECE: {b4['ece']:.3f} -> {full['ece']:.3f}")

    cagers = [all_results[(n, name)]["cager"] for n in noise_levels for name, *_ in methods]
    tsrs = [all_results[(n, name)]["tsr"] for n in noise_levels for name, *_ in methods]
    print(f"\n[metric check] CAGER vs TSR Spearman = {spearman(cagers, tsrs):.3f}")
    print("\n" + "=" * 72)
    print("Simulation Complete")
    print("=" * 72)


if __name__ == "__main__":
    run_simulation()
