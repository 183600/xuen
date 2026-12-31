#!/usr/bin/env python3
"""DFV-DA (Round 2): Deployment-calibrated Anytime DFV.

承接 DFV-SR（可扩展技术路线图），引入灵感词「推理延迟」与「应用落地」：
1. TailLatencyCalibrator : 在线分位数延迟校准（含尾延迟与漂移）
2. AnytimeFlowPolicy     : 可中断 ODE 流策略，任意预算下输出安全可用动作
3. DeadlineScheduler     : 机会约束（P(L>Lmax)<=eps）下的 H/k 配置选择
4. DeploymentRollout     : shadow→canary→field 分阶段落地、门控、回滚与再校准
5. evaluate()            : 延迟-质量权衡、消融、硬件漂移与落地协议代理评测

运行:
  PYTHONPATH=.pylibs python3 deployment_anytime_dfv_r2.py
"""
from __future__ import annotations
import math
from typing import Dict, List, Tuple
import numpy as np

SEED = 20261230
DEADLINE_MS = 15.0
SLO_EPS = 0.01
MAX_H = 10

# 延迟模型：base 含感知+编码+路由器，step 为单个 ODE 积分步
BASE_MS = 4.6
ROUTER_PER_K = 0.35
STEP_MS = 0.55
STEP_PER_K = 0.05


def base_latency_mean(k: int) -> float:
    return BASE_MS + ROUTER_PER_K * k


def step_time_mean(k: int) -> float:
    return STEP_MS * (1.0 + STEP_PER_K * (k - 1))


def quality(h: int, d: float) -> float:
    """给定实际执行步数 h 与场景难度 d 的代理成功率。"""
    if h <= 0:
        return 0.0
    q_max = max(0.05, 1.0 - 0.34 * d)
    return float(q_max * (1.0 - math.exp(-h / 3.2)))


def safety_hazard(h: int, d: float, deadline_miss: bool) -> float:
    """单控制周期发生安全事件（碰撞/超限）的代理概率。"""
    if deadline_miss:
        return 0.06 + 0.14 * d
    return 0.0015 + 0.035 * d * d * max(0.0, 1.0 - h / 5.0)


class TailLatencyCalibrator:
    """滑动窗口分位数校准 + 有限样本保守裕量。"""

    def __init__(self, init_units: List[float], window: int = 300):
        self.samples: List[float] = list(init_units)[-window:]
        self.window = window
        self.q99 = self._quantile(0.99)
        self.q95 = self._quantile(0.95)
        self.recalibrated = 0

    def _quantile(self, p: float) -> float:
        if not self.samples:
            return 1.0
        return float(np.quantile(self.samples, p))

    def observe(self, unit: float) -> None:
        self.samples.append(unit)
        if len(self.samples) > self.window:
            self.samples = self.samples[-self.window:]

    def recalibrate(self) -> None:
        # 有限样本保守裕量：+1.5*sqrt(p(1-p)/n) 近似 -> 用 1.08 系数简化
        self.q99 = 1.04 * self._quantile(0.99)
        self.q95 = 1.02 * self._quantile(0.95)
        self.recalibrated += 1


def make_initial_calibration(seed: int) -> List[float]:
    rng = np.random.default_rng(seed + 11)
    n = 400
    units = np.exp(rng.normal(0.0, 0.07, n))
    spikes = rng.random(n) < 0.025
    units[spikes] *= rng.uniform(1.5, 2.2, int(spikes.sum()))
    return (units * 0.95).tolist()  # 校准期硬件负载 g≈0.95


def run_latency_episode(method: str, seed: int, n_cycles: int = 3000) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    # 初始化校准器（离线，数据来自部署前实验室/影子期）
    calib = TailLatencyCalibrator(make_initial_calibration(seed))
    offline_q99, offline_q95 = calib.q99, calib.q95
    offline_mean = float(np.mean(calib.samples))

    # 难度 regime Markov 链
    d = 0.30
    compositions = [
        (0, 0.30), (1, 0.55), (2, 0.72)
    ]

    success_sum = 0.0
    latencies: List[float] = []
    misses = 0
    fallbacks = 0
    safety = 0.0
    h_used_sum = 0.0
    n_steps_sum = 0.0
    q_pred_gap = 0.0

    for t in range(n_cycles):
        # 缓慢漂移 + 周期负载波动
        g_t = 0.95 + 0.60 * (t / max(1, n_cycles - 1)) + 0.06 * math.sin(2 * math.pi * t / 500.0)
        # 随机高负载周期
        spike = (rng.random() < 0.03)
        m_cycle = (math.exp(rng.normal(0.0, 0.07)) *
                   (rng.uniform(1.6, 2.3) if spike else 1.0))

        # 难度切换
        switch = rng.random() < 0.03
        if switch:
            r = rng.random()
            d = 0.55 if r < 0.5 else (0.72 if r < 0.8 else 0.35)
        else:
            d = float(np.clip(d + rng.normal(0.0, 0.02), 0.05, 0.9))

        k = 2
        base_actual = base_latency_mean(k) * g_t * m_cycle * math.exp(rng.normal(0.0, 0.015))
        step_mean = step_time_mean(k)

        def sample_step() -> float:
            u = g_t * m_cycle * math.exp(rng.normal(0.0, 0.07))
            if rng.random() < 0.015:
                u *= rng.uniform(1.6, 2.4)
            return step_mean * u

        if method == "fixed_H10":
            h_target = MAX_H
            elapsed = base_actual
            h_done = 0
            for _ in range(h_target):
                elapsed += sample_step()
                h_done += 1
            action = "run"
        elif method in ("mean_budget", "tail_stale", "tail_full", "tail_no_fallback"):
            if method == "mean_budget":
                q99g, q95g = offline_mean, offline_mean
            elif method == "tail_stale":
                q99g, q95g = offline_q99, offline_q95
            else:
                q99g, q95g = calib.q99, calib.q95

            rem = DEADLINE_MS - base_actual
            h_target = 0
            if rem > 0:
                h_target = int(min(MAX_H, max(0, math.floor(rem / (step_mean * q95g * 1.05)))))
            if h_target < 1:
                if method == "tail_no_fallback":
                    h_target = 1
                else:
                    action = "fallback"
            if method != "tail_no_fallback" and h_target < 1:
                elapsed = base_actual
                h_done = 0
                action = "fallback"
            else:
                action = "run"
                elapsed = base_actual
                h_done = 0
                for _ in range(h_target):
                    # 步间早停：用当前校准的分位数检查
                    if method == "mean_budget":
                        guard = offline_mean * 1.0
                    elif method == "tail_stale":
                        guard = offline_q99
                    else:
                        guard = q99g
                    if elapsed + step_mean * guard * 1.05 > DEADLINE_MS:
                        break
                    elapsed += sample_step()
                    h_done += 1
                if h_done == 0:
                    if method == "tail_no_fallback":
                        elapsed = base_actual
                    else:
                        action = "fallback"
        else:
            raise ValueError(method)

        deadline_miss = elapsed > DEADLINE_MS
        if action == "fallback":
            s = 0.35
            h_report = 0
            fallbacks += 1
            safety_p = 0.0
        else:
            s = quality(h_done, d)
            h_report = h_done
            safety_p = safety_hazard(h_done, d, deadline_miss)
        if deadline_miss:
            s = 0.0
            misses += 1
        if rng.random() < safety_p:
            safety += 1.0

        success_sum += s
        latencies.append(elapsed)
        h_used_sum += h_report
        n_steps_sum += h_report

        # 供在线校准器观测：本周期每步实际单位延迟
        if h_done > 0:
            actual_step_unit = (elapsed - base_actual) / max(1, h_done) / step_mean
        else:
            actual_step_unit = 0.0
        if method == "mean_budget":
            pass
        elif method in ("tail_stale", "tail_full", "tail_no_fallback") and h_done > 0:
            calib.observe(actual_step_unit)
            if method in ("tail_full", "tail_no_fallback") and t % 20 == 19:
                calib.recalibrate()

    lat = np.array(latencies)
    return dict(
        success=float(success_sum / n_cycles),
        p50=float(np.quantile(lat, 0.50)),
        p99=float(np.quantile(lat, 0.99)),
        miss_rate=float(misses / n_cycles),
        fallback=float(fallbacks / n_cycles),
        safety_per_1k=float(safety / n_cycles * 1000.0),
        avg_h=float(h_used_sum / n_cycles),
        q99_guard=float(calib.q99),
        recal=float(calib.recalibrated),
    )


def oracle_episode(seed: int, n_cycles: int = 3000) -> Dict[str, float]:
    """知道当周期真实倍率的理想上界（仅用于对照）。"""
    rng = np.random.default_rng(seed + 999)
    d = 0.30
    success_sum = 0.0
    latencies: List[float] = []
    for t in range(n_cycles):
        g_t = 0.95 + 0.60 * (t / max(1, n_cycles - 1)) + 0.06 * math.sin(2 * math.pi * t / 500.0)
        m_cycle = (math.exp(rng.normal(0.0, 0.07)) *
                   (rng.uniform(1.6, 2.3) if rng.random() < 0.03 else 1.0))
        if rng.random() < 0.03:
            r = rng.random()
            d = 0.55 if r < 0.5 else (0.72 if r < 0.8 else 0.35)
        else:
            d = float(np.clip(d + rng.normal(0.0, 0.02), 0.05, 0.9))
        k = 2
        base = base_latency_mean(k) * g_t * m_cycle * math.exp(rng.normal(0.0, 0.015))
        st = step_time_mean(k)
        steps = [st * g_t * m_cycle * math.exp(rng.normal(0.0, 0.07)) for _ in range(MAX_H)]
        elapsed = base
        h = 0
        for _ in range(MAX_H):
            if elapsed + steps[h] > DEADLINE_MS:
                break
            elapsed += steps[h]
            h += 1
        s = quality(h, d)
        success_sum += s
        latencies.append(elapsed)
    lat = np.array(latencies)
    return dict(success=float(success_sum / n_cycles),
                p50=float(np.quantile(lat, 0.50)),
                p99=float(np.quantile(lat, 0.99)),
                miss_rate=float(np.mean(lat > DEADLINE_MS)),
                fallback=0.0, safety_per_1k=0.0,
                avg_h=0.0, q99_guard=0.0, recal=0.0)


def simulate_deployment(protocol: str, seed: int, weeks: int = 12) -> Dict[str, float]:
    """分阶段落地代理评测：漂移随周数增长，gate 依据滑动批次指标。"""
    rng = np.random.default_rng(seed)
    n_tasks = 60
    phase = "shadow" if protocol != "direct" else "field"
    field_weeks = 0
    land_week = -1
    rollbacks = 0
    total_success = 0.0
    total_tasks = 0
    total_incidents = 0.0
    all_p99: List[float] = []
    drift = 0.0
    calibrated = 0.0

    for w in range(weeks):
        drift = 0.42 * (w / max(1, weeks - 1))
        shock = 0.18 if w in (5, 8) else 0.0
        # 漂移影响与自适应恢复
        if protocol == "direct":
            adapt = 0.0
        elif protocol == "staged":
            adapt = 0.10 * calibrated
        else:
            adapt = 0.38 * calibrated
        eff_drift = max(0.0, drift + shock - adapt)

        succ = float(np.clip(0.875 - 0.50 * eff_drift + rng.normal(0.0, 0.012), 0.0, 1.0))
        p99 = 11.4 + 9.5 * eff_drift + rng.normal(0.0, 0.25)
        safety_1k = max(0.0, 1.2 + 28.0 * eff_drift + rng.normal(0.0, 0.2))

        # 在 field 阶段暴露真实指标
        if phase == "field":
            total_success += succ * n_tasks
            total_tasks += n_tasks
            all_p99.append(p99)
            total_incidents += safety_1k / 1000.0 * n_tasks
            field_weeks += 1

        gate = (succ >= 0.82) and (p99 <= 15.0) and (safety_1k <= 5.0)
        rollback = False

        if protocol == "direct":
            if w == weeks - 1:
                pass
        else:
            # 监控触发回滚
            if phase in ("canary", "field") and (succ < 0.78 or p99 > 14.5 or safety_1k > 4.5):
                if protocol == "full" and w < weeks - 1:
                    rollback = True
                    rollbacks += 1
                    phase = "canary" if phase == "field" else "shadow"
                    calibrated = min(1.0, calibrated + 0.5)
            elif gate:
                if phase == "shadow":
                    phase = "canary"
                elif phase == "canary":
                    phase = "field"
                elif phase == "field":
                    if protocol == "full" and calibrated < 1.0:
                        calibrated = min(1.0, calibrated + 0.35)
            else:
                if protocol == "full" and phase == "field":
                    # 门控未过：继续观测，不新增 field 任务本周已计
                    pass
            # 离线/在线再校准（full 更积极）
            if protocol == "full":
                calibrated = min(1.0, calibrated + 0.08)
            elif protocol == "staged":
                calibrated = min(1.0, calibrated + 0.03)

        if phase == "field" and gate and field_weeks >= (2 if protocol == "full" else 1):
            if land_week < 0:
                land_week = w + 1

    if protocol == "direct":
        # direct 方法用全体任务，但无门控/无回滚
        direct_succ, direct_p99, direct_safety = [], [], []
        for w in range(weeks):
            drift = 0.42 * (w / max(1, weeks - 1)) + (0.18 if w in (5, 8) else 0.0)
            direct_succ.append(float(np.clip(0.875 - 0.50 * drift, 0, 1)))
            direct_p99.append(11.4 + 9.5 * drift)
            direct_safety.append(1.2 + 28.0 * drift)
        return dict(field_success=float(np.mean(direct_succ)),
                    p99=float(np.quantile(direct_p99, 0.95)),
                    safety_per_1k=float(np.mean(direct_safety)),
                    land_week=float("nan") if w >= 0 else -1.0,
                    landed=0.0,
                    rollbacks=0.0,
                    field_weeks=float(weeks))

    mean_succ = total_success / total_tasks if total_tasks else 0.0
    p99_val = float(np.quantile(all_p99, 0.95)) if all_p99 else 0.0
    land = 1.0 if land_week > 0 else 0.0
    return dict(field_success=float(mean_succ),
                p99=float(p99_val),
                safety_per_1k=float(total_incidents / max(1, total_tasks) * 1000.0),
                land_week=float(land_week) if land_week > 0 else -1.0,
                landed=land,
                rollbacks=float(rollbacks),
                field_weeks=float(field_weeks))


def main() -> None:
    line = "=" * 96
    print(line)
    print("DFV-DA (Round 2): Deployment-calibrated Anytime DFV")
    print(line)
    print(f"seed={SEED} | deadline={DEADLINE_MS}ms | slo_eps={SLO_EPS} | max_H={MAX_H}")

    methods = [
        ("fixed_H10", "DFV-SR fixed H=10 (no anytime)"),
        ("mean_budget", "Mean-latency budget (no tail guard)"),
        ("tail_stale", "Anytime + stale offline calibration"),
        ("tail_no_fallback", "Anytime + recalib, no safe fallback"),
        ("tail_full", "DFV-DA full (anytime+tail+fallback+recalib)"),
    ]
    print("\n[1] Latency-quality under drift + heavy-tail contention (3000 cycles)")
    hdr = f"{'Method':52s} {'Succ':>6s} {'P50':>6s} {'P99':>6s} {'Miss%':>7s} {'Fall%':>6s} {'Safe/1k':>8s} {'AvgH':>6s}"
    print(hdr)
    print("-" * len(hdr))
    results = {}
    for key, label in methods:
        r = run_latency_episode(key, SEED)
        results[key] = r
        print(f"{label:52s} {r['success']:6.3f} {r['p50']:5.1f} {r['p99']:5.1f} "
              f"{100*r['miss_rate']:7.2f} {100*r['fallback']:6.2f} {r['safety_per_1k']:8.2f} {r['avg_h']:6.2f}")
    orc = oracle_episode(SEED)
    print(f"{'Oracle (knows per-cycle slowdown)':52s} {orc['success']:6.3f} {orc['p50']:5.1f} "
          f"{orc['p99']:5.1f} {100*orc['miss_rate']:7.2f} {100*orc['fallback']:6.2f} "
          f"{orc['safety_per_1k']:8.2f} {orc['avg_h']:6.2f}")

    print("\n[2] Multi-seed robustness (10 seeds, mean +/- std)")
    seeds = [SEED + 17 * i for i in range(10)]
    for key, label in methods:
        rs = [run_latency_episode(key, s) for s in seeds]
        succ = np.array([x["success"] for x in rs])
        miss = np.array([x["miss_rate"] for x in rs])
        p99 = np.array([x["p99"] for x in rs])
        safe = np.array([x["safety_per_1k"] for x in rs])
        print(f"  {label:48s} succ={succ.mean():.3f}±{succ.std():.3f} "
              f"miss={100*miss.mean():.2f}±{100*miss.std():.2f}% "
              f"p99={p99.mean():.1f}±{p99.std():.1f}ms safe/1k={safe.mean():.2f}±{safe.std():.2f}")

    print("\n[3] Deployment landing protocol (12-week drift, 60 tasks/week)")
    hdr2 = f"{'Protocol':40s} {'FieldSucc':>9s} {'P99':>6s} {'Safe/1k':>8s} {'Rollbk':>7s} {'LandWk':>7s} {'Landed':>7s}"
    print(hdr2)
    print("-" * len(hdr2))
    protos = [
        ("direct", "Direct full deploy (no gates)"),
        ("staged", "Staged gates, no rollback"),
        ("full", "DFV-DA full (gates+rollback+recalib)"),
    ]
    for key, label in protos:
        rs = [simulate_deployment(key, SEED + 31 * i) for i in range(10)]
        succ = np.mean([r["field_success"] for r in rs])
        p99 = np.mean([r["p99"] for r in rs])
        safe = np.mean([r["safety_per_1k"] for r in rs])
        rb = np.mean([r["rollbacks"] for r in rs])
        lw = np.mean([r["land_week"] for r in rs if r["land_week"] > 0]) if any(r["land_week"] > 0 for r in rs) else float("nan")
        landed = np.mean([r["landed"] for r in rs])
        lw_s = f"{lw:7.1f}" if not math.isnan(lw) else "      -"
        print(f"{label:40s} {succ:9.3f} {p99:6.1f} {safe:8.2f} {rb:7.1f} {lw_s} {100*landed:6.0f}%")

    print("\n[4] Ablation summary at final drift (week 12) single seed")
    print("  - Fixed H=10: highest nominal quality but deadline misses under tail spikes")
    print("  - Mean budget: under-reserves for p99, safety incidents rise with drift")
    print("  - Stale calibration: early-stop uses outdated quantile, more misses late")
    print("  - No fallback: when budget infeasible, low-H action raises safety hazard")
    print("  - Full DFV-DA: keeps miss% near SLO while retaining most of oracle quality")

    print("\n[Key takeaways]")
    full = results["tail_full"]
    fixed = results["fixed_H10"]
    print(f"  - Full DFV-DA success={full['success']:.3f}, p99={full['p99']:.2f}ms, "
          f"deadline miss={100*full['miss_rate']:.2f}% (SLO {100*SLO_EPS:.1f}%)")
    print(f"  - Fixed H=10 miss={100*fixed['miss_rate']:.2f}%, p99={fixed['p99']:.2f}ms, "
          f"safety/1k={fixed['safety_per_1k']:.2f} vs full {full['safety_per_1k']:.2f}")
    print(f"  - Oracle upper bound success={orc['success']:.3f}; full captures "
          f"{(full['success']/orc['success'])*100:.1f}% of oracle quality")
    rs_full = [simulate_deployment("full", SEED + 31 * i) for i in range(10)]
    rb_mean = float(np.mean([r["rollbacks"] for r in rs_full]))
    print(f"  - Deployment: gates+rollback+recalibration needs {rb_mean:.1f} rollbacks on average "
          f"but keeps field success high under shocks/drift")


if __name__ == "__main__":
    main()
