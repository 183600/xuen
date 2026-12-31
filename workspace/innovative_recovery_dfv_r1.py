#!/usr/bin/env python3
"""DFV-ICR (Round 1): Innovation-Certified and Failure-Recoverable DFV.

承接 DFV-SR（可扩展技术路线图），引入灵感词「创新点」与「失败恢复」：
1. InnovationCertificate     : 置信下界 + 行为新颖度 + 几何可行性三重门控
2. FailureRecoveryController : 检测-诊断-恢复-验证闭环 + 预算护栏
3. InnovationLedger          : 创新点账本与回滚指针
4. simulate_deployment()     : 故障注入下的恢复策略对比
5. simulate_innovation_stream(): 候选技能流的认证门控对比
6. simulate_sequential_loop(): 创新-失败-回滚联合闭环

运行:
  PYTHONPATH=.pylibs python3 innovative_recovery_dfv_r1.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import numpy as np

SEED = 20261230
FAILURE_MODES = ("perception", "semantic", "dynamics", "embodiment", "routing")
MODE_PROB = np.array([0.28, 0.22, 0.20, 0.16, 0.14])
P_MATCHED_ACTION = dict(perception=0.90, semantic=0.86, dynamics=0.78,
                        embodiment=0.70, routing=0.84)
LAT_ACTION = dict(perception=3.5, semantic=4.0, dynamics=5.0,
                  embodiment=6.0, routing=3.0)
RECOVERY_BUDGET_MS = 30.0
P_FAILURE_EVENT = 0.20


@dataclass
class InnovationCertificate:
    """创新点证书：一个可验证、可复现、可回滚的能力增量声明。"""
    candidate_id: int
    gain_mean: float
    gain_lcb: float
    novelty: float
    feasibility_lcb: float
    certified: bool

    def as_dict(self) -> Dict[str, float]:
        return dict(id=self.candidate_id, gain=self.gain_mean,
                    gain_lcb=self.gain_lcb, novelty=self.novelty,
                    feas_lcb=self.feasibility_lcb, certified=self.certified)


def certify_candidate(cid: int, gain_obs: float, gain_std: float, nov: float,
                      feas_mean: float, feas_std: float,
                      n_eval: int = 16, n_feas: int = 20,
                      min_gain: float = 0.02, min_nov: float = 0.25,
                      min_feas: float = 0.85, z: float = 1.96) -> InnovationCertificate:
    """Hoeffding/正态近似下的单侧置信下界三重认证。"""
    gain_lcb = gain_obs - z * gain_std / math.sqrt(n_eval)
    feas_lcb = feas_mean - z * feas_std / math.sqrt(n_feas)
    ok = (gain_lcb >= min_gain) and (nov >= min_nov) and (feas_lcb >= min_feas)
    return InnovationCertificate(cid, gain_obs, gain_lcb, nov, feas_lcb, ok)


def simulate_deployment(seed: int = SEED, n_tasks: int = 8000,
                        base_success: float = 0.84,
                        fail_event: float = P_FAILURE_EVENT) -> List[Dict]:
    """故障注入下比较无恢复、盲重试、诊断恢复与无预算护栏。"""
    rng = np.random.default_rng(seed)
    methods = ["no_recovery", "blind_retry", "blind_retry_noguard",
               "diagnosis_guard", "diagnosis_noguard"]
    out = []
    for method in methods:
        success = 0
        failure_events = 0
        recovered = 0
        lat_sum = 0.0
        violations = 0
        safe_aborts = 0
        for _ in range(n_tasks):
            # 任务本身可解的概率
            if rng.random() >= base_success:
                lat_sum += 0.0
                continue
            # 可解任务上注入瞬态失败
            if rng.random() >= fail_event:
                success += 1
                continue
            failure_events += 1
            mode_idx = int(rng.choice(len(FAILURE_MODES), p=MODE_PROB))
            mode = FAILURE_MODES[mode_idx]
            ok, lat, viol, abort = _recover(method, mode, rng)
            lat_sum += lat
            violations += int(viol)
            safe_aborts += int(abort)
            if ok:
                success += 1
                recovered += 1
        out.append(dict(
            method=method,
            task_success=success / n_tasks,
            failure_events=failure_events,
            recovery_rate=recovered / max(failure_events, 1),
            mean_recovery_latency_ms=lat_sum / max(failure_events, 1),
            deadline_violation_rate=violations / max(failure_events, 1),
            safe_abort_rate=safe_aborts / max(failure_events, 1),
        ))
    return out


def _recover(method: str, mode: str, rng: np.random.Generator
             ) -> Tuple[bool, float, bool, bool]:
    if method == "no_recovery":
        return False, 0.0, False, False
    if method in ("blind_retry", "blind_retry_noguard"):
        attempts = 2 if method == "blind_retry" else 8
        lat = 0.0
        for _ in range(attempts):
            lat += 4.0
            if method == "blind_retry" and lat > RECOVERY_BUDGET_MS:
                return False, lat, False, True
            if rng.random() < 0.34:
                return True, lat, lat > RECOVERY_BUDGET_MS, False
        return False, lat, lat > RECOVERY_BUDGET_MS, method == "blind_retry"
    # diagnosis family
    lat = 0.0
    guard = method == "diagnosis_guard"
    max_attempts = 3 if guard else 5
    detected = rng.random() < 0.95
    chosen = None
    if detected:
        lat += 1.5
        if rng.random() < 0.92:
            chosen = mode
        else:
            others = [m for m in FAILURE_MODES if m != mode]
            chosen = str(rng.choice(others))
    for _ in range(max_attempts):
        if chosen is not None:
            action_lat = LAT_ACTION[chosen]
            p = P_MATCHED_ACTION[chosen] if chosen == mode else 0.30
        else:
            action_lat = 4.0
            p = 0.25
        if guard and lat + action_lat > RECOVERY_BUDGET_MS:
            return False, lat, False, True
        lat += action_lat
        if rng.random() < p:
            return True, lat, lat > RECOVERY_BUDGET_MS, False
    return False, lat, lat > RECOVERY_BUDGET_MS, guard


@dataclass
class Candidate:
    cid: int
    category: str
    true_gain: float
    gain_obs: float
    novelty: float
    feas_mean: float
    feas_lcb: float
    gain_lcb: float


def sample_candidates(seed: int, n: int = 2000) -> List[Candidate]:
    rng = np.random.default_rng(seed)
    cat_p = np.array([0.40, 0.35, 0.25])
    cats = ("true", "redundant", "unsafe")
    gain_mu = dict(true=0.080, redundant=0.028, unsafe=0.060)
    gain_sd = dict(true=0.015, redundant=0.012, unsafe=0.020)
    nov_mu = dict(true=0.55, redundant=0.14, unsafe=0.45)
    nov_sd = dict(true=0.08, redundant=0.05, unsafe=0.10)
    feas_mu = dict(true=0.95, redundant=0.92, unsafe=0.52)
    feas_sd = dict(true=0.02, redundant=0.03, unsafe=0.08)
    out = []
    for cid in range(n):
        cat = str(rng.choice(cats, p=cat_p))
        g = float(rng.normal(gain_mu[cat], gain_sd[cat]))
        obs = g + float(rng.normal(0.0, 0.015))  # n_eval=16, task std=0.06
        nov = float(np.clip(rng.normal(nov_mu[cat], nov_sd[cat]), 0.0, 1.0))
        feas = float(np.clip(rng.normal(feas_mu[cat], feas_sd[cat]), 0.0, 1.0))
        feas_lcb = feas - 1.96 * feas_sd[cat] / math.sqrt(20)
        gain_lcb = obs - 1.96 * 0.06 / math.sqrt(16)
        out.append(Candidate(cid, cat, g, obs, nov, feas, feas_lcb, gain_lcb))
    return out


def gate_accept(method: str, c: Candidate) -> bool:
    if method == "naive":
        # DFV-SR 的原始门控：只看单次测试增益，缺少可行性与新颖度硬门
        return c.gain_obs >= 0.012
    if method == "gain_lcb":
        return c.gain_lcb >= 0.02
    if method == "gain_feas":
        return c.gain_lcb >= 0.02 and c.feas_lcb >= 0.85
    if method == "full":
        return (c.gain_lcb >= 0.02 and c.novelty >= 0.25
                and c.feas_lcb >= 0.85)
    raise ValueError(method)


def simulate_innovation_stream(cands: List[Candidate]) -> List[Dict]:
    out = []
    for method in ("naive", "gain_lcb", "gain_feas", "full"):
        accepted = [c for c in cands if gate_accept(method, c)]
        n_acc = len(accepted)
        n_true = sum(c.category == "true" for c in accepted)
        n_unsafe = sum(c.category == "unsafe" for c in accepted)
        n_true_all = sum(c.category == "true" for c in cands)
        out.append(dict(
            method=method,
            accepted=n_acc,
            accept_rate=n_acc / len(cands),
            precision=n_true / max(n_acc, 1),
            false_innovation_rate=1.0 - n_true / max(n_acc, 1),
            unsafe_accept_share=n_unsafe / max(n_acc, 1),
            true_recall=n_true / max(n_true_all, 1),
            mean_true_gain=float(np.mean([c.true_gain for c in accepted]))
            if accepted else 0.0,
            mean_novelty=float(np.mean([c.novelty for c in accepted]))
            if accepted else 0.0,
        ))
    return out


@dataclass
class Ledger:
    modules: List[Candidate] = field(default_factory=list)
    rollbacks: int = 0

    def add(self, c: Candidate) -> None:
        self.modules.append(c)

    def rollback_unsafe(self) -> int:
        before = len(self.modules)
        self.modules = [m for m in self.modules if m.category != "unsafe"]
        removed = before - len(self.modules)
        self.rollbacks += removed
        return removed


def simulate_sequential_loop(cands: List[Candidate], seed: int = SEED,
                             epochs: int = 16, n_tasks_per_epoch: int = 250
                             ) -> List[Dict]:
    """联合闭环：候选认证 -> 模块增长 -> 故障恢复 -> 隐漂移回滚。"""
    configs = [
        ("DFV-SR (naive + no recovery)", "naive", False, False, False),
        ("+ blind retry", "naive", True, False, False),
        ("+ certified innovation", "full", False, False, False),
        ("+ diagnosis recovery", "naive", True, True, False),
        ("DFV-ICR w/o rollback", "full", True, True, False),
        ("DFV-ICR Full", "full", True, True, True),
    ]
    out = []
    for label, gate, use_recovery, use_diag, rollback in configs:
        rng = np.random.default_rng(seed + 17)
        modules: Dict[int, Candidate] = {}
        regressed: set = set()
        pool = list(cands)
        ptr = 0
        base_success = 0.78
        drift = 0.0
        total_success = 0
        total_tasks = 0
        failure_events = 0
        recovered = 0
        incidents = 0
        rollbacks = 0
        lat_sum = 0.0
        violations = 0
        next_id = 0
        for epoch in range(epochs):
            batch = pool[ptr:ptr + 6]
            ptr += 6
            accepted = [c for c in batch if gate_accept(gate, c)]
            if accepted:
                c = accepted[0]
                modules[next_id] = c
                next_id += 1
            # 隐性分布漂移：任何已认证模块都可能随环境变化而退化
            for mid, m in list(modules.items()):
                if mid in regressed:
                    continue
                if rng.random() < 0.08:
                    regressed.add(mid)
                    if rollback:
                        del modules[mid]
                        rollbacks += 1
                    else:
                        drift = min(0.25, drift + 0.03)
                        incidents += 1
            # 未通过可行性硬门的模块会诱发真实风险事件
            if any(m.category == "unsafe" for m in modules.values()):
                if rng.random() < 0.18:
                    incidents += 1
                    if rollback:
                        for mid in [k for k, m in modules.items()
                                    if m.category == "unsafe"]:
                            del modules[mid]
                            rollbacks += 1
                    else:
                        drift = min(0.25, drift + 0.06)
            drift = min(0.25, drift + 0.004 + 0.0008 * len(modules))
            gain_raw = sum(m.true_gain for mid, m in modules.items()
                           if m.category == "true" and mid not in regressed)
            gain_effect = min(0.18, 0.30 * gain_raw)
            p_eff = float(np.clip(base_success + gain_effect - drift,
                                  0.05, 0.99))
            for _ in range(n_tasks_per_epoch):
                total_tasks += 1
                if rng.random() >= p_eff:
                    continue
                if rng.random() >= P_FAILURE_EVENT:
                    total_success += 1
                    continue
                failure_events += 1
                mode = str(rng.choice(FAILURE_MODES, p=MODE_PROB))
                if not use_recovery:
                    continue
                method = "diagnosis_guard" if use_diag else "blind_retry"
                ok, lat, viol, _ = _recover(method, mode, rng)
                lat_sum += lat
                violations += int(viol)
                if ok:
                    recovered += 1
                    total_success += 1
        n_true = sum(m.category == "true" for m in modules.values())
        n_unsafe_final = sum(m.category == "unsafe"
                             for m in modules.values())
        out.append(dict(
            label=label,
            modules=len(modules),
            true_modules=n_true,
            unsafe_modules=n_unsafe_final,
            rollbacks=rollbacks,
            task_success=total_success / total_tasks,
            recovery_rate=recovered / max(failure_events, 1),
            incident_epochs=incidents,
            mean_latency_ms=lat_sum / max(failure_events, 1),
            deadline_violations=violations / max(failure_events, 1),
            final_drift=drift,
        ))
    return out


def main() -> None:
    np.random.seed(SEED)
    print("=" * 100)
    print("DFV-ICR (Round 1): Innovation-Certified + Failure-Recoverable DFV")
    print("=" * 100)
    print(f"seed={SEED} | control deadline={RECOVERY_BUDGET_MS:.0f}ms recovery budget "
          f"| failure modes={FAILURE_MODES}")

    print("\n[1] Deployment with transient failures (8000 tasks, base success 0.84)")
    print(f"{'Method':24s} {'TaskSucc':>9s} {'FailEvt':>8s} {'RecRate':>8s} "
          f"{'MeanLat':>9s} {'DLViol':>8s} {'SafeAbort':>10s}")
    print("-" * 84)
    dep = simulate_deployment(SEED)
    for r in dep:
        print(f"{r['method']:24s} {r['task_success']:9.3f} {r['failure_events']:8d} "
              f"{r['recovery_rate']:8.3f} {r['mean_recovery_latency_ms']:8.2f}ms "
              f"{r['deadline_violation_rate']:8.4f} {r['safe_abort_rate']:10.4f}")

    print("\n[2] Innovation-certificate gate comparison (2000 candidates)")
    print(f"{'Gate':12s} {'Acc':>5s} {'AccRate':>8s} {'Precision':>10s} "
          f"{'FalseInn':>9s} {'UnsafeShr':>10s} {'TrueRec':>8s} "
          f"{'Gain':>7s} {'Novelty':>8s}")
    print("-" * 88)
    cands = sample_candidates(SEED + 5)
    inn = simulate_innovation_stream(cands)
    for r in inn:
        print(f"{r['method']:12s} {r['accepted']:5d} {r['accept_rate']:8.3f} "
              f"{r['precision']:10.3f} {r['false_innovation_rate']:9.3f} "
              f"{r['unsafe_accept_share']:10.3f} {r['true_recall']:8.3f} "
              f"{r['mean_true_gain']:7.4f} {r['mean_novelty']:8.3f}")

    print("\n[3] Joint innovation-failure-rollback loop (16 epochs x 250 tasks)")
    print(f"{'Variant':34s} {'Mod':>4s} {'True':>5s} {'Unsafe':>7s} {'RollBk':>7s} "
          f"{'TaskSucc':>9s} {'RecRate':>8s} {'IncEp':>6s} {'Drift':>6s} {'DLViol':>7s}")
    print("-" * 104)
    loop = simulate_sequential_loop(cands, SEED)
    for r in loop:
        print(f"{r['label']:34s} {r['modules']:4d} {r['true_modules']:5d} "
              f"{r['unsafe_modules']:7d} {r['rollbacks']:7d} {r['task_success']:9.3f} "
              f"{r['recovery_rate']:8.3f} {r['incident_epochs']:6d} "
              f"{r['final_drift']:6.3f} {r['deadline_violations']:7.4f}")

    # 汇总
    d = {r["method"]: r for r in dep}
    i = {r["method"]: r for r in inn}
    s = {r["label"]: r for r in loop}
    print("\n[Key takeaways]")
    print(f"  - 诊断+预算护栏恢复率 {d['diagnosis_guard']['recovery_rate']:.3f} "
          f"(盲重试 {d['blind_retry']['recovery_rate']:.3f}), "
          f"延迟违约率 {d['diagnosis_guard']['deadline_violation_rate']:.4f}, "
          f"任务成功率 {d['diagnosis_guard']['task_success']:.3f}")
    print(f"  - 三重认证门控假创新率 {i['full']['false_innovation_rate']:.3f} "
          f"(朴素门控 {i['naive']['false_innovation_rate']:.3f}), "
          f"危险模块占比 {i['full']['unsafe_accept_share']:.3f} "
          f"(朴素 {i['naive']['unsafe_accept_share']:.3f})")
    print(f"  - 联合闭环 Full 任务成功率 "
          f"{s['DFV-ICR Full']['task_success']:.3f} vs DFV-SR "
          f"{s['DFV-SR (naive + no recovery)']['task_success']:.3f}; "
          f"危险事件回合 {s['DFV-ICR Full']['incident_epochs']} vs "
          f"w/o rollback {s['DFV-ICR w/o rollback']['incident_epochs']}")


if __name__ == "__main__":
    main()
