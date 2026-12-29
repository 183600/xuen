from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import math
import random


# ==================== 1. 轻量检测器 Pareto 模型库 ====================

@dataclass
class DetectorTier:
    name: str
    params_m: float      # 参数量（百万）
    map50: float         # 精度代理
    latency_ms: float    # 单帧推理延迟
    energy_mj: float     # 单帧推理能耗
    recall: float        # 真阳检出率
    fp: float            # 无目标时的误报率


TIERS: List[DetectorTier] = [
    DetectorTier("yolov8l_heavy", 43.7, 0.53, 45.0, 900.0, 0.95, 0.010),
    DetectorTier("distill_m3",     3.2, 0.43, 12.0, 180.0, 0.88, 0.025),
    DetectorTier("nanodet_p1",     1.0, 0.38,  7.0,  90.0, 0.82, 0.035),
    DetectorTier("pruned_int8",    0.9, 0.41,  5.0,  55.0, 0.85, 0.030),
]

LABELS = ["none", "A", "grip", "B"]


# ==================== 2. 计算感知的块长与 deadline ====================

class ComputeAwareHorizon:
    """在延迟/计算成本上优化块长，并把检测时延计入块 deadline。

    J(H; L_comm, L_det) = alpha*(1 + L_comm + L_det)/H + beta*H + gamma*(L_comm + L_det)
    H* = sqrt(alpha*(1 + L_comm + L_det)/beta)
    """

    def __init__(self, alpha: float = 0.6, beta: float = 1.5, gamma: float = 0.05,
                 h_min: float = 0.08, h_max: float = 0.80):
        self.alpha, self.beta, self.gamma = alpha, beta, gamma
        self.h_min, self.h_max = h_min, h_max

    def horizon(self, l_comm: float, l_det: float, speed_cap: float = 1.0,
                risk: float = 0.2) -> float:
        h = math.sqrt(self.alpha * (1.0 + l_comm + l_det) / self.beta)
        return max(self.h_min, min(self.h_max, h * speed_cap * (1.0 - 0.5 * risk)))

    def deadline_ok(self, h: float, l_obs: float, l_det: float, l_cmd: float,
                    d_max: float, slack: float = 0.05) -> bool:
        return h + l_obs + l_det + l_cmd + slack <= d_max


# ==================== 3. 事件触发检测调度 + 序贯证据累积 ====================

PRIOR = [0.7, 0.1, 0.1, 0.1]  # none 先验更高；其余标签均分


class EventTriggeredDetector:
    """轻量检测器的事件触发调度器。

    - 仅当后验熵高、距上次检测过久或风险升高时运行检测；
    - 用带过程噪声的贝叶斯序贯证据累积抵消轻量模型的低召回；
    - 选择 Pareto 档位 m* 最小化 能耗+时延+漏检风险，受 deadline 约束。
    """

    def __init__(self, tiers: List[DetectorTier], horizon: ComputeAwareHorizon,
                 seed: int = 0, entropy_thresh: float = 0.80,
                 max_gap: int = 3, confirm_thresh: float = 0.65,
                 process_noise: float = 0.03, risk: float = 0.2,
                 comm_latency: float = 0.020, deadline: float = 0.40):
        self.tiers = tiers
        self.hz = horizon
        self.rng = random.Random(seed)
        self.entropy_thresh = entropy_thresh
        self.max_gap = max_gap
        self.confirm_thresh = confirm_thresh
        self.process_noise = process_noise
        self.risk = risk
        self.comm_latency = comm_latency
        self.deadline = deadline
        self.belief = PRIOR[:]
        self.since_detect = max_gap
        self.calls = 0
        self.energy = 0.0
        self.total_latency_ms = 0.0
        self.confirmed = "none"
        self.events: List[Tuple[int, str]] = []

    @staticmethod
    def _entropy(p: List[float]) -> float:
        return -sum(x * math.log(x + 1e-12) for x in p if x > 0)

    def _likelihood(self, tier: DetectorTier, obs: str, truth_not_used: bool = True
                    ) -> List[float]:
        """似然向量 P(obs | label) 建模（用于后验更新）。"""
        likes = []
        k = len(LABELS) - 1
        for lbl in LABELS:
            if lbl != "none":
                if obs == lbl:
                    likes.append(tier.recall)
                elif obs == "none":
                    likes.append((1.0 - tier.recall) * 0.7)
                else:
                    likes.append((1.0 - tier.recall) * 0.3 / max(1, k - 1))
            else:
                if obs == "none":
                    likes.append(1.0 - tier.fp)
                else:
                    likes.append(tier.fp / k)
        return likes

    def _simulate_obs(self, tier: DetectorTier, truth: str) -> str:
        k = len(LABELS) - 1
        if truth != "none":
            u = self.rng.random()
            if u < tier.recall:
                return truth
            u2 = self.rng.random()
            if u2 < 0.75:
                return "none"
            others = [l for l in LABELS[1:] if l != truth]
            return self.rng.choice(others)
        else:
            if self.rng.random() < tier.fp:
                return self.rng.choice(LABELS[1:])
            return "none"

    def _select_tier(self, enthusiasm: float = 1.0) -> DetectorTier:
        """按 能耗/时延/精度 的标量化代价选 Pareto 档位（高熵/高risk 偏精度）。"""
        importance = 1.0 / (1.0 + math.exp(-(self._entropy(self.belief) - 0.8) * 4.0))
        importance = max(importance, self.risk * enthusiasm)
        best, best_cost = None, float("inf")
        for t in self.tiers:
            latency_s = t.latency_ms / 1000.0
            if not self.hz.deadline_ok(0.0, 0.0, latency_s, self.comm_latency,
                                       self.deadline):
                continue
            cost = (0.05 * t.latency_ms / 10.0
                    + 0.02 * t.energy_mj / 100.0
                    + 3.0 * importance * (1.0 - t.map50))
            if cost < best_cost:
                best, best_cost = t, cost
        return best or self.tiers[-1]

    def step(self, truth: str, frame: int, force_run: bool = False,
             fixed_tier: Optional[DetectorTier] = None,
             scheduler_on: bool = True) -> Optional[str]:
        # 状态转移过程噪声（防止过自信）
        self.belief = [(1 - self.process_noise) * p + self.process_noise * PRIOR[i]
                       for i, p in enumerate(self.belief)]
        s = sum(self.belief)
        self.belief = [p / s for p in self.belief]
        ent = self._entropy(self.belief)
        trigger = force_run or (not scheduler_on) or \
            self.since_detect >= self.max_gap or ent > self.entropy_thresh
        obs = None
        if trigger:
            tier = fixed_tier or self._select_tier()
            obs = self._simulate_obs(tier, truth)
            likes = self._likelihood(tier, obs)
            post = [self.belief[i] * likes[i] for i in range(len(LABELS))]
            z = sum(post)
            self.belief = [p / z for p in post]
            self.calls += 1
            self.energy += tier.energy_mj
            self.total_latency_ms += tier.latency_ms
            self.since_detect = 0
        else:
            self.since_detect += 1
        # 置信确认与事件触发（带滞回）
        best_idx = max(range(len(LABELS)), key=lambda i: self.belief[i])
        best_lbl = LABELS[best_idx]
        if self.belief[best_idx] >= self.confirm_thresh and best_lbl != self.confirmed:
            self.confirmed = best_lbl
            self.events.append((frame, best_lbl))
        return obs

    def reset(self) -> None:
        self.belief = PRIOR[:]
        self.since_detect = self.max_gap
        self.confirmed = "none"
        self.events = []


# ==================== 4. 合成事件序列评测 ====================

TRUE_SEQUENCE = [10, 25, 40]       # 帧：A -> grip -> B
TRUE_LABELS = ["A", "grip", "B"]
EPISODE_LEN = 60
DEADLINE_FRAMES = 6


def truth_at(frame: int) -> str:
    if 10 <= frame < 25:
        return "A"
    if 25 <= frame < 40:
        return "grip"
    if 40 <= frame < 55:
        return "B"
    return "none"


def evaluate(mode: str, seed: int) -> Dict[str, float]:
    rng_seed = seed * 1000 + 7
    hz = ComputeAwareHorizon()
    tiers = TIERS
    det = EventTriggeredDetector(tiers, hz, seed=rng_seed)
    truth_events = [(10, "A"), (25, "grip"), (40, "B")]
    if mode == "B1_always_heavy":
        fixed = tiers[0]; sched = False
    elif mode == "B2_always_nano":
        fixed = tiers[2]; sched = False
    elif mode == "B3_et_fixed_nano":
        fixed = tiers[2]; sched = True
    elif mode == "B4_et_pareto":
        fixed = None; sched = True
    else:
        raise ValueError(mode)
    for f in range(EPISODE_LEN):
        det.step(truth_at(f), f, fixed_tier=fixed, scheduler_on=sched)
    # 事件检测评估：对每个真事件，在 [t, t+deadline) 内是否确认正确标签
    detected = 0
    latencies = []
    for (t, lbl) in truth_events:
        hit_frames = [af for (af, al) in det.events if af >= t and al == lbl and af < t + DEADLINE_FRAMES]
        if hit_frames:
            detected += 1
            latencies.append(min(hit_frames) - t)
    # 误报：确认了不属于真序列的标签转换（简单统计不同于真值的额外确认）
    false_events = 0
    last_true = "none"
    for (af, al) in det.events:
        # 找 af 对应真值
        tv = truth_at(af)
        if al != tv:
            false_events += 1
    # 计算感知块长：检测平均时延贡献
    avg_lat_ms = det.total_latency_ms / max(1, det.calls)
    l_det = avg_lat_ms / 1000.0
    h_comm = hz.horizon(0.020, l_det, speed_cap=1.0, risk=0.2)
    h_no_det = hz.horizon(0.020, 0.0, speed_cap=1.0, risk=0.2)
    return {
        "event_recall": detected / len(truth_events),
        "false_events": float(false_events),
        "avg_confirm_latency": float(sum(latencies) / len(latencies)) if latencies else float("nan"),
        "calls": float(det.calls),
        "energy_mj": det.energy,
        "avg_latency_ms": avg_lat_ms,
        "H_compute_aware": h_comm,
        "H_latency_only": h_no_det,
    }


def aggregate(mode: str, n_seeds: int = 25) -> Dict[str, float]:
    rows = [evaluate(mode, s) for s in range(n_seeds)]
    keys = [k for k in rows[0] if k not in ("H_compute_aware", "H_latency_only")]
    out = {}
    for k in keys:
        vals = [r[k] for r in rows if not math.isnan(r[k])]
        out[k] = sum(vals) / max(1, len(vals))
    out["H_compute_aware"] = rows[0]["H_compute_aware"]
    out["H_latency_only"] = rows[0]["H_latency_only"]
    return out


def build_automaton_events(det_events: List[Tuple[int, str]]) -> int:
    """把确认的检测事件喂给顺序自动机，返回正确完成的里程碑数。"""
    need = ["A", "grip", "B"]
    idx = 0
    completed = 0
    for (_, lbl) in det_events:
        if idx < len(need) and lbl == need[idx]:
            completed += 1
            idx += 1
    return completed


def run_demo() -> None:
    print("=" * 78)
    print("[1] 轻量检测器 Pareto 前沿（参数/精度/时延/能耗）")
    for t in TIERS:
        print(f"  {t.name:<16s} params={t.params_m:5.1f}M mAP={t.map50:.2f} "
              f"lat={t.latency_ms:5.1f}ms energy={t.energy_mj:6.1f}mJ "
              f"recall={t.recall:.2f} fp={t.fp:.3f}")
    print()
    print("[2] 计算感知块长：检测时延进入 J(H)")
    hz = ComputeAwareHorizon()
    for ldet in (0.005, 0.045, 0.120):
        h = hz.horizon(0.020, ldet)
        print(f"  L_comm=0.020s L_det={ldet:.3f}s -> H*={h:.3f}s")
    print()
    print("[3] 跨随机种子对比（25 seeds，60帧；真事件 A@grip@B）")
    modes = ["B1_always_heavy", "B2_always_nano", "B3_et_fixed_nano", "B4_et_pareto"]
    results = {}
    for m in modes:
        results[m] = aggregate(m)
        r = results[m]
        print(f"  {m:<20s} recall={r['event_recall']:.3f} false={r['false_events']:.2f} "
              f"lat={r['avg_confirm_latency']:.2f}f calls={r['calls']:.1f} "
              f"energy={r['energy_mj']:.0f}mJ avg_infer={r['avg_latency_ms']:.1f}ms")
    print()
    b1 = results["B1_always_heavy"]
    b4 = results["B4_et_pareto"]
    print(f"[4] 相对 always-heavy：能耗下降 "
          f"{(1 - b4['energy_mj'] / b1['energy_mj']) * 100:.1f}%，"
          f"推理时延下降 {(1 - b4['avg_latency_ms'] / b1['avg_latency_ms']) * 100:.1f}%，"
          f"事件召回 {b4['event_recall']:.3f} (vs {b1['event_recall']:.3f})")
    print(f"    H_compute_aware={b4['H_compute_aware']:.3f}s vs "
          f"H_latency_only={b4['H_latency_only']:.3f}s")
    # 自动机完整性自检
    hz2 = ComputeAwareHorizon()
    det = EventTriggeredDetector(TIERS, hz2, seed=42)
    for f in range(EPISODE_LEN):
        det.step(truth_at(f), f)
    completed = build_automaton_events(det.events)
    print(f"[5] 单回合事件序列 -> 自动机里程碑完成数 = {completed}/3, "
          f"确认事件={det.events}")
    print("=" * 78)


if __name__ == "__main__":
    run_demo()
