"""VIVE-EMBC synthetic prototype: Visual-encoder + Iterative-verification EMBC.

Pure standard library. Self-checks:
  [A] visual-head calibration (ECE before/after temperature scaling) + OOD drift
  [B] anytime-valid e-process vs naive sequential verification (optional stopping)
  [C] shadow early verification vs end-of-chunk verification (deadline/rollback)
  [D] cost-accuracy of iterative verification cascade (vision -> fusion -> probe)
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 1. Calibrated visual encoder head
# ---------------------------------------------------------------------------

def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _logit(p: float) -> float:
    p = min(max(p, 1e-9), 1 - 1e-9)
    return math.log(p / (1 - p))


def sigmoid_calibrated(logit: float, temp: float) -> float:
    return _sigmoid(logit / temp)


def brier(probs: List[float], labels: List[int]) -> float:
    return sum((p - y) ** 2 for p, y in zip(probs, labels)) / max(1, len(probs))


def ece(probs: List[float], labels: List[int], bins: int = 10) -> float:
    buckets: List[List[Tuple[float, int]]] = [[] for _ in range(bins)]
    for p, y in zip(probs, labels):
        b = min(bins - 1, int(p * bins))
        buckets[b].append((p, y))
    n = max(1, len(probs))
    out = 0.0
    for b in buckets:
        if not b:
            continue
        conf = sum(p for p, _ in b) / len(b)
        acc = sum(y for _, y in b) / len(b)
        out += (len(b) / n) * abs(conf - acc)
    return out


def fit_temperature(logits: List[float], labels: List[int]) -> float:
    best_t, best_nll = 1.0, float("inf")
    for step in range(1, 200):
        t = 0.2 + step * 0.02
        nll = 0.0
        for z, y in zip(logits, labels):
            p = min(max(sigmoid_calibrated(z, t), 1e-9), 1 - 1e-9)
            nll -= y * math.log(p) + (1 - y) * math.log(1 - p)
        if nll < best_nll:
            best_nll, best_t = nll, t
    return best_t


def make_visual_data(rng: random.Random, n: int, signal: float = 2.2,
                     noise: float = 1.0) -> Tuple[List[float], List[int]]:
    logits, labels = [], []
    for _ in range(n):
        y = 1 if rng.random() < 0.5 else 0
        raw = rng.gauss(0.0, noise)
        z = signal * (1 if y == 1 else -1) + raw
        # overconfident head: scale logit up before calibration
        logits.append(3.0 * z)
        labels.append(y)
    return logits, labels


def experiment_calibration() -> Dict[str, float]:
    rng = random.Random(11)
    z_cal, y_cal = make_visual_data(rng, 2000, noise=1.0)
    z_test, y_test = make_visual_data(rng, 4000, noise=1.0)
    t = fit_temperature(z_cal, y_cal)
    p_before = [_sigmoid(z) for z in z_test]
    p_after = [sigmoid_calibrated(z, t) for z in z_test]
    # OOD drift: noise increases 1.0 -> 1.8
    z_ood, y_ood = make_visual_data(rng, 2000, noise=1.8)
    p_ood = [sigmoid_calibrated(z, t) for z in z_ood]
    # OOD monitor: average predictive entropy above calibration-set 95th pct
    def entropy(p: float) -> float:
        p = min(max(p, 1e-9), 1 - 1e-9)
        return -(p * math.log(p) + (1 - p) * math.log(1 - p))
    ent_cal = sorted(entropy(sigmoid_calibrated(z, t)) for z in z_cal)
    thr = ent_cal[int(0.95 * len(ent_cal))]
    ood_flag_mid = sum(1.0 for z in z_test
                       if entropy(sigmoid_calibrated(z, t)) > thr) / len(z_test)
    ood_flag_ood = sum(1.0 for z in z_ood
                       if entropy(sigmoid_calibrated(z, t)) > thr) / len(z_ood)
    return {
        "temperature": round(t, 3),
        "ece_before": round(ece(p_before, y_test), 4),
        "ece_after": round(ece(p_after, y_test), 4),
        "brier_before": round(brier(p_before, y_test), 4),
        "brier_after": round(brier(p_after, y_test), 4),
        "ece_ood": round(ece(p_ood, y_ood), 4),
        "ood_flag_id": round(ood_flag_mid, 3),
        "ood_flag_ood": round(ood_flag_ood, 3),
    }


# ---------------------------------------------------------------------------
# 2. Anytime-valid sequential verifier (mixture e-process)
# ---------------------------------------------------------------------------

@dataclass
class VerifierConfig:
    alpha: float = 0.05          # false-accept budget
    beta: float = 0.10           # false-reject budget
    p0: float = 0.40             # conservative null support rate
    p1: float = 0.80             # alternative support rate
    max_steps: int = 12


class EProcessVerifier:
    """Sequential test H0: predicate false vs H1: predicate true.

    e_t = prod_i [p1/p0 if x_i=1 else (1-p1)/(1-p0)] ; accept if e >= 1/alpha.
    By Ville's inequality P(ever accept | H0) <= alpha for ANY stopping rule.
    """

    def __init__(self, cfg: VerifierConfig):
        self.cfg = cfg
        self.log_e = 0.0
        self.steps = 0
        self.cfg_ll1 = math.log(cfg.p1 / cfg.p0)
        self.cfg_ll0 = math.log((1 - cfg.p1) / (1 - cfg.p0))
        self.accept_thr = math.log(1.0 / cfg.alpha)
        self.reject_thr = math.log(cfg.beta)

    def update(self, x: int) -> str:
        self.steps += 1
        self.log_e += self.cfg_ll1 if x == 1 else self.cfg_ll0
        if self.log_e >= self.accept_thr:
            return "accept"
        if self.log_e <= self.reject_thr:
            return "reject"
        if self.steps >= self.cfg.max_steps:
            return "undecided"
        return "continue"


def experiment_optional_stopping() -> Dict[str, float]:
    cfg = VerifierConfig(alpha=0.05, beta=0.10, p0=0.40, p1=0.80, max_steps=12)
    rng = random.Random(23)
    n = 20000
    # Under H0 (predicate false): supporting observations with p=0.20
    false_accept_ep = 0
    naive_false_accept = 0
    for _ in range(n):
        v = EProcessVerifier(cfg)
        xs = [1 if rng.random() < 0.20 else 0 for _ in range(cfg.max_steps)]
        accept = False
        for x in xs:
            st = v.update(x)
            if st == "accept":
                accept = True
                break
            if st in ("reject", "undecided"):
                break
        false_accept_ep += int(accept)
        # naive: accept once running mean >= 0.65 with >= 2 obs
        s = 0
        naive_acc = False
        for i, x in enumerate(xs, 1):
            s += x
            if i >= 2 and s / i >= 0.65:
                naive_acc = True
                break
        naive_false_accept += int(naive_acc)
    # Under H1 (predicate true): supporting p=0.85; measure steps to accept
    steps_list = []
    for _ in range(4000):
        v = EProcessVerifier(cfg)
        for t in range(1, cfg.max_steps + 1):
            x = 1 if rng.random() < 0.85 else 0
            st = v.update(x)
            if st == "accept":
                steps_list.append(t)
                break
            if st in ("reject", "undecided"):
                break
    return {
        "fpr_eprocess": round(false_accept_ep / n, 4),
        "fpr_naive": round(naive_false_accept / n, 4),
        "alpha_bound": cfg.alpha,
        "mean_steps_accept_true": round(sum(steps_list) / max(1, len(steps_list)), 2),
    }


# ---------------------------------------------------------------------------
# 3. Shadow (iterative) verification over chunks vs end-of-chunk verification
# ---------------------------------------------------------------------------

@dataclass
class ChunkOutcome:
    makespan: float
    success: bool
    false_aborts: int
    failed_time_wasted: float
    deadline_met: bool


def simulate_chunks(mode: str, rng: random.Random, n_episodes: int = 1500,
                    n_chunks: int = 6, chunk_dur: float = 1.0,
                    check_dt: float = 0.1, p_ok: float = 0.88,
                    deadline: float = 8.0) -> Dict[str, float]:
    """Modes: end_only, shadow_anytime, shadow_naive."""
    cfg = VerifierConfig(alpha=0.05, beta=0.10, p0=0.40, p1=0.80, max_steps=12)
    makespans, succ, false_aborts, wasted, dl = [], 0, 0, [], 0
    for _ in range(n_episodes):
        t_total = 0.0
        ok_all = True
        ep_false = 0
        for c in range(n_chunks):
            attempts = 0
            chunk_done = False
            while not chunk_done and t_total < deadline * 3:
                attempts += 1
                truly_ok = rng.random() < p_ok
                if mode == "end_only":
                    t_total += chunk_dur
                    if truly_ok:
                        chunk_done = True
                    else:
                        wasted.append(chunk_dur)
                    continue
                # shadow: checks every check_dt during execution
                if mode == "shadow_anytime":
                    v = EProcessVerifier(cfg)
                # naive state
                s, cnt = 0, 0
                aborted = False
                t_chunk = 0.0
                steps = 0
                while t_chunk + 1e-9 < chunk_dur:
                    # check occurs after each interval
                    t_chunk += check_dt
                    steps += 1
                    if truly_ok:
                        x = 1 if rng.random() < 0.85 else 0
                    else:
                        x = 1 if rng.random() < 0.20 else 0
                    if mode == "shadow_anytime":
                        st = v.update(x)
                        if st == "reject":
                            aborted = True
                            break
                        if st == "accept":
                            # early commit only after half chunk, else keep monitoring
                            pass
                    else:
                        s += x
                        cnt += 1
                        if cnt >= 3 and s / cnt <= 0.35:
                            aborted = True
                            break
                t_total += t_chunk
                if aborted:
                    if truly_ok:
                        ep_false += 1
                    else:
                        wasted.append(t_chunk)
                    # retry same chunk (attempts+=1 loop)
                    continue
                # end-of-chunk check: perfect predicate check (system of record)
                if truly_ok:
                    chunk_done = True
                else:
                    wasted.append(t_chunk)
            if not chunk_done:
                ok_all = False
                break
        succ += int(ok_all)
        makespans.append(t_total)
        false_aborts += ep_false
        dl += int(ok_all and t_total <= deadline)
    return {
        "success_rate": round(succ / n_episodes, 3),
        "deadline_met_rate": round(dl / n_episodes, 3),
        "mean_makespan": round(sum(makespans) / len(makespans), 3),
        "false_aborts_per_ep": round(false_aborts / n_episodes, 3),
        "wasted_time_on_failures": round(sum(wasted) / n_episodes, 3),
    }


def experiment_shadow() -> Dict[str, Dict[str, float]]:
    out = {}
    for mode in ("end_only", "shadow_naive", "shadow_anytime"):
        out[mode] = simulate_chunks(mode, random.Random(31))
    return out


# ---------------------------------------------------------------------------
# 4. Iterative verification cascade: vision -> fusion -> physical probe
# ---------------------------------------------------------------------------

def experiment_cascade() -> Dict[str, Dict[str, float]]:
    """Each stage check returns x in {0,1} supporting the true label with acc_stage.
    Policies:
      cheap_only : single vision check (cost 1)
      always_probe: physical probe (cost 12, acc .995)
      cascade    : up to 3 vision checks via e-process; if undecided -> fusion (cost 4);
                   if still undecided -> probe (cost 12).
      3-sigma checker: average of 3 vision votes thresholded at majority (cost 3).
    """
    rng = random.Random(47)
    n = 12000
    accs = {"vision": 0.80, "fusion": 0.93, "probe": 0.995}
    costs = {"vision": 1.0, "fusion": 4.0, "probe": 12.0}
    cfg = VerifierConfig(alpha=0.02, beta=0.10, p0=0.45, p1=0.85, max_steps=3)

    def sample(stage: str, truth: int) -> int:
        a = accs[stage]
        return int(truth if rng.random() < a else 1 - truth)

    stats = {k: {"correct": 0, "cost": 0.0} for k in
             ("cheap_only", "vote3", "always_probe", "cascade")}
    for _ in range(n):
        truth = 1 if rng.random() < 0.5 else 0
        # cheap_only
        votes = [sample("vision", truth) for _ in range(3)]
        pred = votes[0]
        stats["cheap_only"]["correct"] += int(pred == truth)
        stats["cheap_only"]["cost"] += costs["vision"]
        # vote3
        pred = int(sum(votes) >= 2)
        stats["vote3"]["correct"] += int(pred == truth)
        stats["vote3"]["cost"] += 3 * costs["vision"]
        # always_probe
        pred = sample("probe", truth)
        stats["always_probe"]["correct"] += int(pred == truth)
        stats["always_probe"]["cost"] += costs["probe"]
        # cascade
        cost = 0.0
        v = EProcessVerifier(cfg)
        decision = None
        for x in votes:
            cost += costs["vision"]
            st = v.update(x)
            if st == "accept":
                decision = 1
                break
            if st == "reject":
                decision = 0
                break
        if decision is None:
            x = sample("fusion", truth)
            cost += costs["fusion"]
            if x == truth and truth == 1:  # fusion supports ok
                decision = 1
            elif x == truth and truth == 0:
                decision = 0
            else:
                decision = x  # wrong support
            # if still ambiguous: escalate when fusion disagrees with vision vote majority
            maj = int(sum(votes) >= 2)
            if decision != maj:
                decision = sample("probe", truth)
                cost += costs["probe"]
        stats["cascade"]["correct"] += int(decision == truth)
        stats["cascade"]["cost"] += cost

    out = {}
    for k, v in stats.items():
        out[k] = {
            "accuracy": round(v["correct"] / n, 4),
            "avg_cost": round(v["cost"] / n, 2),
        }
    return out


def demo() -> None:
    print("=" * 78)
    print("[A] 视觉编码器校准（过自信 head -> 温度缩放 + 分布漂移监测）")
    a = experiment_calibration()
    for k, v in a.items():
        print(f"  {k:<18s}: {v}")
    print("\n  OOD 监测：ID 低置信度比例 vs OOD 低置信度比例 =",
          a["ood_flag_id"], "vs", a["ood_flag_ood"])

    print("\n" + "=" * 78)
    print("[B] 迭代验证：anytime-valid e-process vs 朴素序贯早停（H0 下误接收率）")
    b = experiment_optional_stopping()
    for k, v in b.items():
        print(f"  {k:<26s}: {v}")

    print("\n" + "=" * 78)
    print("[C] 影子迭代验证 vs 块末验证（6 块/回合，deadline=8s，1500 回合）")
    c = experiment_shadow()
    for mode, m in c.items():
        print(f"  {mode:<16s}: {m}")

    print("\n" + "=" * 78)
    print("[D] 多级迭代验证级联：视觉 -> 多模态融合 -> 物理探针（n=12000）")
    d = experiment_cascade()
    for k, v in d.items():
        print(f"  {k:<16s}: acc={v['accuracy']:.4f}  avg_cost={v['avg_cost']:.2f}")
    print("=" * 78)


if __name__ == "__main__":
    demo()
