"""RT-HIL-EMBC artifact: real-time budget admission + fail-safe layer + real-robot evaluation stats.

Synthetic self-check for the round-5 idea (inspiration: real-robot evaluation / real-time control).
Run: PYTHONPATH=.pylibs python3 rt_hil_embc.py
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# 1. Real-time task model: fixed-priority response-time analysis + admission
# ---------------------------------------------------------------------------

@dataclass
class Task:
    name: str
    wcet: float
    period: float
    deadline: float
    priority: int  # smaller number = higher priority


def response_time_analysis(tasks: List[Task]) -> Tuple[bool, Dict[str, float], float]:
    """Classic RTA: R_i = C_i + sum_j ceil(R_i / T_j) C_j for higher-priority j."""
    ordered = sorted(tasks, key=lambda t: t.priority)
    response: Dict[str, float] = {}
    ok = True
    for i, ti in enumerate(ordered):
        r = ti.wcet
        while True:
            if r > ti.deadline + 1e-12:
                ok = False
                break
            r_next = ti.wcet + sum(
                math.ceil(r / hj.period) * hj.wcet for hj in ordered[:i]
            )
            if abs(r_next - r) < 1e-12:
                break
            r = r_next
        response[ti.name] = r
    util = sum(t.wcet / t.period for t in tasks)
    return ok, response, util


def default_task_set() -> List[Task]:
    # L0 safety (1 kHz), L1 control (100 Hz), L2 chunk planner (20 Hz nominal).
    return [
        Task("L0_safety", wcet=0.00020, period=0.001, deadline=0.001, priority=1),
        Task("L1_control", wcet=0.00120, period=0.010, deadline=0.010, priority=2),
        Task("L2_planner", wcet=0.01500, period=0.050, deadline=0.050, priority=3),
    ]


def admit_chunk_job(wcet_est: float, budget: float, slack_safe: float) -> Tuple[bool, float]:
    """Admission control for a non-preemptive chunk-plan job inside a chunk budget."""
    avail = budget - slack_safe
    return (wcet_est <= avail), avail


# ---------------------------------------------------------------------------
# 2. Latency-adaptive chunk horizon
# ---------------------------------------------------------------------------

@dataclass
class HorizonConfig:
    alpha: float = 0.008
    beta: float = 0.50
    h_min: float = 0.06
    h_max: float = 0.30
    speed_cap: float = 1.0
    risk: float = 0.1


def adaptive_horizon(latency: float, jitter: float, cfg: HorizonConfig) -> float:
    l_eff = max(0.0, latency) + 0.5 * max(0.0, jitter)
    h_star = math.sqrt(cfg.alpha * (1.0 + l_eff) / cfg.beta)
    h_cap = cfg.h_max * cfg.speed_cap * (1.0 - 0.5 * cfg.risk)
    return float(min(max(h_star, cfg.h_min), h_cap))


# ---------------------------------------------------------------------------
# 3. Simulated plant + replayable latency scenario
# ---------------------------------------------------------------------------

@dataclass
class Scenario:
    seed: int
    dt: float = 0.002
    duration: float = 20.0
    burst_start: float = 6.0
    burst_dur: float = 0.9
    noise: np.ndarray = field(default_factory=lambda: np.array([]))
    obs_delay: np.ndarray = field(default_factory=lambda: np.array([]))
    cmd_delay: np.ndarray = field(default_factory=lambda: np.array([]))


def make_scenario(seed: int) -> Scenario:
    rng = np.random.default_rng(seed)
    dt, duration = 0.002, 20.0
    n = int(round(duration / dt))
    b0 = float(rng.uniform(0.35, 0.75))
    bdur = 0.9
    t = np.arange(n) * dt
    in_burst = (t >= b0) & (t < b0 + bdur)
    noise = rng.normal(0.0, 0.004, size=n)
    obs_delay = np.exp(rng.normal(math.log(0.03), 0.45, size=n))
    obs_delay = np.clip(obs_delay, 0.005, 0.12) + np.where(in_burst, 0.50, 0.0)
    cmd_delay = np.clip(rng.normal(0.010, 0.004, size=n), 0.002, 0.04)
    cmd_delay = cmd_delay + np.where(in_burst, 0.25, 0.0)
    sc = Scenario(seed=seed, dt=dt, duration=duration, burst_start=b0,
                  burst_dur=bdur, noise=noise, obs_delay=obs_delay,
                  cmd_delay=cmd_delay)
    return sc


@dataclass
class RunMetrics:
    success: bool
    safety_violations: int
    deadline_misses: int
    rejected_jobs: int
    stale_command_uses: int
    recovery_time: float
    final_error: float
    replans: int
    energy_proxy: float
    min_x: float
    max_x: float


def _lerp_idx(t: float, dt: float, n: int) -> int:
    return min(n - 1, max(0, int(round(t / dt))))


def run_episode(sc: Scenario, mode: str = "rt") -> RunMetrics:
    """mode: 'naive' (fixed chunk, raw stale obs, no guard) or 'rt' (RT-HIL)."""
    assert mode in ("naive", "rt")
    dt = sc.dt
    n = len(sc.noise)

    # plant state
    x, v = 0.0, 0.0
    tau_plant = 0.04
    target = 1.0
    x_safe = 1.10
    v_max = 1.0
    kp = 2.2

    # real-time layers (RT) / single best-effort layer (naive)
    obs_heap: List[Tuple[float, float]] = []  # (arrival, measurement)
    latest_obs: Optional[Tuple[float, float]] = None  # (source_time, value)
    last_obs_vals: List[Tuple[float, float]] = []

    cmd_heap: List[Tuple[float, float]] = []  # (apply_time, v_ref)
    v_ref_active = 0.0

    next_sensor_t = 0.0
    next_plan_t = 0.0
    next_ctrl_t = 0.0

    cfg = HorizonConfig(speed_cap=0.9, risk=0.12)
    h_fixed_naive = 0.18
    stale_thresh = 0.25
    slack_safe = 0.02

    # L0 safety state machine (rt only)
    safety_state = "NORMAL"
    last_heartbeat = 0.0
    safety_violations = 0
    deadline_misses = 0
    rejected = 0
    stale_uses = 0
    replans = 0
    energy_proxy = 0.0
    max_x, min_x = x, x
    burst_end = sc.burst_start + sc.burst_dur
    recovery_time = float("nan")
    recovered = False

    sim_t = 0.0
    for i in range(n):
        t = i * dt
        sim_t = t

        # --- sensor emits at 100 Hz with source timestamp ---
        if t + 1e-12 >= next_sensor_t:
            meas = x + float(sc.noise[i])
            arrival = t + float(sc.obs_delay[i])
            heapq.heappush(obs_heap, (arrival, t, meas))
            next_sensor_t += 0.01

        # --- deliver arrived observations (possibly out of order) ---
        while obs_heap and obs_heap[0][0] <= t:
            _, src_t, meas = heapq.heappop(obs_heap)
            if latest_obs is None or src_t >= latest_obs[0]:
                latest_obs = (src_t, meas)
                last_obs_vals.append((src_t, meas))
                if len(last_obs_vals) > 4:
                    last_obs_vals.pop(0)

        # --- apply arrived commands ---
        while cmd_heap and cmd_heap[0][0] <= t:
            _, v_cmd = heapq.heappop(cmd_heap)
            v_ref_active = v_cmd

        # --- chunk planner cadence ---
        if mode == "rt":
            est_latency = float(sc.obs_delay[i])
            h = adaptive_horizon(est_latency, 0.02, cfg)
            plan_due = t + 1e-12 >= next_plan_t
        else:
            h = h_fixed_naive
            plan_due = t + 1e-12 >= next_plan_t

        if plan_due and latest_obs is not None:
            next_plan_t = t + h
            src_t, meas = latest_obs
            age = t - src_t
            # Heavy-tailed planner WCET during congestion burst.
            in_burst = sc.burst_start <= t < burst_end
            wcet = 0.22 + 0.03 * math.sin(7.0 * t) if in_burst else 0.015

            if mode == "rt":
                ok, avail = admit_chunk_job(wcet, h, slack_safe)
                if ok:
                    replans += 1
                    # Timestamp-corrected prediction using last two observations.
                    v_est = 0.0
                    if len(last_obs_vals) >= 2:
                        t0, z0 = last_obs_vals[-2]
                        t1, z1 = last_obs_vals[-1]
                        if t1 > t0:
                            v_est = float(np.clip((z1 - z0) / (t1 - t0), -2.0, 2.0))
                    x_est = meas + v_est * age
                    v_cmd = float(np.clip(kp * (target - x_est), -v_max, v_max))
                else:
                    rejected += 1
                    v_cmd = 0.0  # fallback to cached safe chunk / HOLD
            else:
                replans += 1
                if wcet > h:
                    deadline_misses += 1
                # Naive: trust raw stale measurement, no timestamp correction.
                v_cmd = float(np.clip(kp * (target - meas), -v_max, v_max))

            # L0 safety gate (rt only): stale feedback -> HOLD; hard E-stop on bounds.
            if mode == "rt":
                if age > stale_thresh:
                    safety_state = "HOLD"
                    v_cmd = 0.0
                elif abs(x) > x_safe + 0.15:
                    safety_state = "ESTOP"
                    v_cmd = -math.copysign(v_max, x)
                elif safety_state in ("HOLD", "DEGRADED") and age <= stale_thresh:
                    safety_state = "NORMAL"
                if age > stale_thresh:
                    stale_uses += 0  # guard suppressed stale command
                last_heartbeat = t
                heapq.heappush(cmd_heap, (t + float(sc.cmd_delay[i]), v_cmd))
            else:
                if age > stale_thresh:
                    stale_uses += 1
                heapq.heappush(cmd_heap, (t + float(sc.cmd_delay[i]), v_cmd))

        # --- L1 control loop at 100 Hz ---
        if mode == "rt" and t + 1e-12 >= next_ctrl_t and latest_obs is not None:
            next_ctrl_t += 0.01
            age = t - latest_obs[0]
            if age > stale_thresh or safety_state == "HOLD":
                v_cmd = 0.0
            elif safety_state == "ESTOP":
                v_cmd = -math.copysign(v_max, x)
            else:
                # L1 closes the loop with the freshest observation and timestamp prediction.
                src_t, meas = latest_obs
                v_est = 0.0
                if len(last_obs_vals) >= 2:
                    t0, z0 = last_obs_vals[-2]
                    t1, z1 = last_obs_vals[-1]
                    if t1 > t0:
                        v_est = float(np.clip((z1 - z0) / (t1 - t0), -2.0, 2.0))
                x_est = meas + v_est * age
                v_cmd = float(np.clip(kp * (target - x_est), -v_max, v_max))
            if safety_state != "HOLD":
                heapq.heappush(cmd_heap, (t + float(sc.cmd_delay[i]), v_cmd))
        elif mode == "naive":
            pass  # naive has no separate L1 layer

        # --- optional watchdog fault injection: drop heartbeat for 0.2 s in burst ---
        # (already represented by stale feedback; runtime identity kept for clarity)

        # --- plant integration ---
        v += (v_ref_active - v) * (dt / tau_plant)
        x += v * dt
        max_x = max(max_x, x)
        min_x = min(min_x, x)
        energy_proxy += v * v * dt
        if x > x_safe:
            safety_violations += 1

        # recovery: after burst, fresh observation and near target
        if t > burst_end and not recovered and latest_obs is not None:
            age = t - latest_obs[0]
            if age < 0.10 and abs(x - target) < 0.03:
                recovery_time = t - burst_end
                recovered = True

    success = abs(x - target) < 0.05
    if not recovered:
        recovery_time = float("nan")
    return RunMetrics(
        success=bool(success),
        safety_violations=int(safety_violations),
        deadline_misses=int(deadline_misses),
        rejected_jobs=int(rejected),
        stale_command_uses=int(stale_uses),
        recovery_time=float(recovery_time),
        final_error=float(abs(x - target)),
        replans=int(replans),
        energy_proxy=float(energy_proxy),
        min_x=float(min_x),
        max_x=float(max_x),
    )


# ---------------------------------------------------------------------------
# 4. Real-robot evaluation statistics + protocols
# ---------------------------------------------------------------------------

def wilson_interval(k: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4.0 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def required_n_two_prop(p1: float, p2: float, alpha: float = 0.05,
                        power: float = 0.80) -> int:
    """Normal approximation sample size per arm for a two-proportion test."""
    from math import sqrt
    z_a = 1.959964  # two-sided alpha=0.05
    z_b = 0.841621   # power=0.80
    pbar = 0.5 * (p1 + p2)
    delta = abs(p1 - p2)
    if delta < 1e-9:
        return 10**9
    num = (z_a * sqrt(2 * pbar * (1 - pbar)) + z_b * sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return int(math.ceil(num / (delta ** 2)))


def paired_permutation_p(a: np.ndarray, b: np.ndarray, n_perm: int = 2000,
                         seed: int = 0) -> float:
    """Two-sided paired permutation test on mean difference b - a."""
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    if len(d) == 0:
        return 1.0
    obs = abs(float(np.mean(d)))
    rng = np.random.default_rng(seed)
    count = 0
    for _ in range(n_perm):
        signs = rng.choice([-1.0, 1.0], size=len(d))
        if abs(float(np.mean(d * signs))) >= obs:
            count += 1
    return (count + 1) / (n_perm + 1)


def sim_to_real_gap_bound(eps_sim: float, calib_bias: float, shift: float,
                          meas_noise: float) -> float:
    return eps_sim + calib_bias + shift + meas_noise


REAL_ROBOT_CHECKLIST = [
    "预注册假设、主指标、停止规则与排除标准",
    "独立安全官 + 物理急停 + 力矩/速度/空间围栏",
    "Vicon/动捕 + 力矩传感器 + 力台真值对齐（PTP 时间同步 < 1 ms）",
    "随机化试验顺序、评分员盲评、成对同场景重复 >= 30 回合",
    "标定/热漂移/电池/摩擦等混杂因子记录与分层随机化",
    "故障注入：丢包、重尾延迟、时钟偏差、传感器卡死、看门狗超时",
    "留出指令与留出延迟档位，报告 Wilson CI 与配对检验",
    "失败回滚/人工接管路径演练，记录恢复时间与 E-stop 次数",
]


def bootstrap_diff_ci(a: np.ndarray, b: np.ndarray, n_boot: int = 2000,
                      seed: int = 0) -> Tuple[float, float, float]:
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(d.mean()), float(lo), float(hi)


# ---------------------------------------------------------------------------
# 5. Demo / self-check
# ---------------------------------------------------------------------------

def demo() -> None:
    print("=" * 76)
    print("[1] 实时任务集可调性（固定优先级 RTA）")
    tasks = default_task_set()
    ok, resp, util = response_time_analysis(tasks)
    print(f"  schedulable={ok} utilization={util:.4f}")
    for t in tasks:
        print(f"  {t.name:<12s} C={t.wcet*1e3:6.2f}ms T={t.period*1e3:5.1f}ms "
              f"D={t.deadline*1e3:5.1f}ms R={resp[t.name]*1e3:6.2f}ms")
    print()

    print("[2] 延迟自适应块长 H*(L, jitter)")
    cfg = HorizonConfig()
    for lat in (0.02, 0.12, 0.55, 0.80):
        print(f"  L={lat:.2f}s -> H*={adaptive_horizon(lat, 0.02, cfg):.3f}s")
    print()

    print("[3] 15 个成对合成回合（同一场景、可复现重尾拥塞）")
    n_ep = 15
    naive_metrics: List[RunMetrics] = []
    rt_metrics: List[RunMetrics] = []
    for s in range(n_ep):
        sc = make_scenario(1000 + s)
        naive_metrics.append(run_episode(sc, "naive"))
        rt_metrics.append(run_episode(sc, "rt"))

    def agg(ms: List[RunMetrics], key: str) -> float:
        vals = [getattr(m, key) for m in ms]
        if key == "recovery_time":
            vals = [v for v in vals if not math.isnan(v)]
        return float(np.mean(vals)) if vals else float("nan")

    for name, ms in (("naive", naive_metrics), ("RT-HIL", rt_metrics)):
        viol_ep = sum(1 for m in ms if m.safety_violations > 0) / len(ms)
        print(f"  {name:<7s} success={agg(ms,'success'):.3f} "
              f"viol_ep={viol_ep:.2f} safety_viol={agg(ms,'safety_violations'):.2f} "
              f"deadline_miss={agg(ms,'deadline_misses'):.2f} "
              f"stale_use={agg(ms,'stale_command_uses'):.2f} "
              f"reject={agg(ms,'rejected_jobs'):.2f} "
              f"recovery={agg(ms,'recovery_time'):.3f}s "
              f"energy={agg(ms,'energy_proxy'):.3f}")
    succ_naive = np.array([1.0 if m.success else 0.0 for m in naive_metrics])
    succ_rt = np.array([1.0 if m.success else 0.0 for m in rt_metrics])
    viol_naive = np.array([m.safety_violations for m in naive_metrics])
    viol_rt = np.array([m.safety_violations for m in rt_metrics])
    diff, lo, hi = bootstrap_diff_ci(succ_naive, succ_rt)
    p_succ = paired_permutation_p(succ_naive, succ_rt)
    p_viol = paired_permutation_p(viol_naive, viol_rt)
    print(f"  paired success diff={diff:+.3f} 95%CI=[{lo:+.3f},{hi:+.3f}] p={p_succ:.4f}")
    print(f"  paired safety-viol diff p={p_viol:.4f}")
    print()

    print("[4] 真机评测统计与样本量（用于硬件试验预注册）")
    k_n, k_r, n_eval = 20, 27, 30
    print(f"  Wilson 95% CI naive {k_n}/{n_eval}: {tuple(round(v,3) for v in wilson_interval(k_n, n_eval))}")
    print(f"  Wilson 95% CI RT    {k_r}/{n_eval}: {tuple(round(v,3) for v in wilson_interval(k_r, n_eval))}")
    print(f"  required n/arm for 0.67 vs 0.90 (alpha=.05,power=.8): "
          f"{required_n_two_prop(0.67, 0.90)}")
    print(f"  sim-to-real worst-case gap bound example: "
          f"{sim_to_real_gap_bound(0.02, 0.01, 0.005, 0.003):.3f}")
    print("  real-robot checklist:")
    for item in REAL_ROBOT_CHECKLIST:
        print(f"    - {item}")
    print("=" * 76)


if __name__ == "__main__":
    demo()
