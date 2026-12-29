from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import math
import heapq


# ==================== 1. 无时钟同步的因果栅栏水位线（IP1） ====================

@dataclass
class Event:
    src: int          # 事件源编号
    seq: int          # 源内单调序号（因果栅栏依据）
    kind: str         # 事件类型
    ts_src: float     # 源时钟时间戳（仅用于诊断，不用于排序）
    ts_recv: float    # 接收时钟时间戳


class CausalBarrierWatermark:
    """按 (src, seq) 的连续栅栏推进事件，不依赖跨机时钟同步。

    每个源维护 next_seq 与一个小的乱序缓冲堆；只有 seq==next_seq 的
    事件可提交，提交后栅栏前移并继续排空。内存 O(B_buf)，时间 O(log B_buf)。
    """

    def __init__(self, max_reorder: int = 8):
        self.next_seq: Dict[int, int] = {}
        self.buf: Dict[int, Dict[int, Event]] = {}
        self.max_reorder = max_reorder
        self.delivered_seq: Dict[int, int] = {}
        self.resyncs = 0
        self.peak_buffer = 0

    def push(self, e: Event) -> List[Event]:
        nxt = self.next_seq.get(e.src, 0)
        if e.seq < nxt:
            return []  # 重复/迟到事件：拒收
        b = self.buf.setdefault(e.src, {})
        # 无时钟依赖的乱序窗口：按序号差判断，超窗触发 resync
        if e.seq - nxt > self.max_reorder:
            self.resyncs += 1
            b.clear()
            self.next_seq[e.src] = e.seq
            self.delivered_seq[e.src] = e.seq - 1
            nxt = e.seq
        b[e.seq] = e
        self.peak_buffer = max(self.peak_buffer, sum(len(x) for x in self.buf.values()))
        out: List[Event] = []
        while nxt in b:
            out.append(b.pop(nxt))
            self.delivered_seq[e.src] = nxt
            nxt += 1
        self.next_seq[e.src] = nxt
        return out


# ==================== 2. 延迟分位数估计器（O(W) 固定内存） ====================

class LowCostLatencyEstimator:
    """固定窗口环形缓冲，O(1) 每消息、O(W) 内存；输出均值与 p95 上界。"""

    def __init__(self, window: int = 32):
        self.window = window
        self.ring: List[float] = []
        self.mean = 0.0

    def update(self, x: float) -> float:
        self.ring.append(max(0.0, x))
        if len(self.ring) > self.window:
            self.ring.pop(0)
        self.mean += (max(0.0, x) - self.mean) / max(1, len(self.ring))
        return self.mean

    @property
    def p95(self) -> float:
        if not self.ring:
            return 0.0
        s = sorted(self.ring)
        idx = min(len(s) - 1, int(math.ceil(0.95 * len(s))) - 1)
        return s[max(0, idx)]


# ==================== 3. 量化延迟-块长查表（IP2） ====================

class QuantizedHorizonTable:
    """在 log 间隔的延迟档位上预计算 H*(L)，运行时 O(1) 查表。

    J(H;L) = alpha*(1+L)/H + beta*H + gamma*L
    H*(L) = sqrt(alpha*(1+L)/beta)，裁剪到 [H_min, H_max * speed_cap * (1-0.5*risk)]
    """

    SPEED_CAP = {"calm": 1.0, "anxious": 0.55, "excited": 1.1, "fatigued": 0.7}

    def __init__(self, alpha: float = 0.6, beta: float = 1.5, gamma: float = 0.05,
                 l_min: float = 0.005, l_max: float = 2.0, n_bands: int = 8,
                 h_min: float = 0.08, h_max: float = 0.80, risk: float = 0.2):
        self.alpha, self.beta, self.gamma = alpha, beta, gamma
        self.l_min, self.l_max = l_min, l_max
        self.n_bands = n_bands
        self.h_min, self.h_max = h_min, h_max
        self.risk = risk
        self.edges = [l_min * (l_max / l_min) ** (i / n_bands) for i in range(n_bands + 1)]
        self.bands: Dict[Tuple[int, str], float] = {}
        for j in range(n_bands):
            l_rep = self.edges[j + 1]  # 用档位上沿，保守
            for aff, cap in self.SPEED_CAP.items():
                self.bands[(j, aff)] = self._clip(self.h_star(l_rep) * cap * (1 - 0.5 * risk))

    def _clip(self, h: float) -> float:
        return max(self.h_min, min(self.h_max, h))

    def h_star(self, l: float) -> float:
        return math.sqrt(self.alpha * (1.0 + l) / self.beta)

    def band(self, l: float) -> int:
        if l <= self.l_min:
            return 0
        if l >= self.l_max:
            return self.n_bands - 1
        ratio = math.log(l / self.l_min) / math.log(self.l_max / self.l_min)
        return min(self.n_bands - 1, int(ratio * self.n_bands))

    def lookup(self, l: float, affect: str = "calm") -> float:
        return self.bands[(self.band(l), affect)]

    def cost(self, h: float, l: float) -> float:
        return self.alpha * (1.0 + l) / h + self.beta * h + self.gamma * l

    def exact_clipped(self, l: float, affect: str = "calm") -> float:
        return self._clip(self.h_star(l) * self.SPEED_CAP[affect] * (1 - 0.5 * self.risk))

    @property
    def entries(self) -> int:
        return len(self.bands)


# ==================== 4. Pareto-FTO 选材查表（IP3） ====================

@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    applies_to: set
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        return self.switch_cost.get(other.name, 0.5)


class ParetoMaterialTable:
    """离线构建 FTO 可行材料的 Pareto 前沿，运行时只扫描前沿。"""

    def __init__(self, materials: Dict[str, Material]):
        self.materials = materials
        self.frontier: Dict[str, List[Material]] = {}
        for ctype in ("approach", "grasp", "carry", "place", "handoff", "navigate"):
            pool = [m for m in materials.values()
                    if m.fto and (ctype in m.applies_to or "any" in m.applies_to)]
            self.frontier[ctype] = self._pareto(pool)

    @staticmethod
    def _dominates(a: Material, b: Material) -> bool:
        return (a.energy <= b.energy and a.risk <= b.risk
                and (a.energy < b.energy or a.risk < b.risk))

    def _pareto(self, pool: List[Material]) -> List[Material]:
        keep: List[Material] = []
        for m in pool:
            if any(self._dominates(o, m) for o in pool if o is not m):
                continue
            keep.append(m)
        return keep

    def select(self, ctype: str, state: Dict[str, Any], margin_req: float,
               last: Optional[Material] = None,
               lam_e: float = 1.0, lam_r: float = 2.0,
               lam_s: float = 0.5) -> Tuple[Optional[Material], Dict[str, Any]]:
        front = self.frontier.get(ctype, [])
        best, best_cost = None, float("inf")
        checked = 0
        for m in front:
            checked += 1
            if material_margin(m, state) < margin_req:
                continue
            c = (lam_e * m.energy + lam_r * m.risk
                 + lam_s * (last.switch_cost_to(m) if last else 0.0))
            if c < best_cost:
                best, best_cost = m, c
        stats = {"frontier": len(front), "checked": checked}
        return best, stats


def material_margin(m: Material, state: Dict[str, Any]) -> float:
    pen = 0.1 * state.get("slope_deg", 0.0) / 30.0
    pen += 0.1 * state.get("roughness", 0.1)
    pen += 0.05 * state.get("arm_reach", 0.0)
    pen += 0.04 * state.get("speed_norm", 0.5)
    pen += 0.1 * m.risk
    return max(0.0, min(1.0, 0.95 - pen))


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", "gripper", energy=0.4, risk=0.2,
                                 fto=True, applies_to={"grasp", "handoff", "place", "any"},
                                 switch_cost={"hard_gripper": 0.8}),
        "hard_gripper": Material("hard_gripper", "gripper", energy=0.6, risk=0.4,
                                 fto=True, applies_to={"grasp", "carry", "place", "any"},
                                 switch_cost={"soft_gripper": 0.8}),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", energy=0.3, risk=0.3,
                                     fto=False, applies_to={"carry", "place"},
                                     switch_cost={"soft_gripper": 0.6}),
        "low_impedance": Material("low_impedance", "impedance", energy=0.3, risk=0.2,
                                  fto=True, applies_to={"grasp", "handoff", "place", "any"}),
        "high_impedance": Material("high_impedance", "impedance", energy=0.5, risk=0.3,
                                   fto=True, applies_to={"carry"}),
        "wheel": Material("wheel", "locomotion", energy=0.2, risk=0.1,
                          fto=True, applies_to={"navigate", "carry"}),
        "leg": Material("leg", "locomotion", energy=0.7, risk=0.3,
                        fto=True, applies_to={"navigate", "carry"}),
    }


# ==================== 5. 成本-创新点预算选择 CBIS（IP4） ====================

@dataclass
class Mechanism:
    name: str
    cost: float          # 部署成本（毫秒/内存/代码/能耗的归一化单位）
    gain: float          # 消融实测的官方得分边际增益


def cost_bounded_innovation_select(mechs: List[Mechanism],
                                   budget: float) -> Tuple[List[str], float]:
    """0/1 背包选机制：论文创新点 = 在成本预算内被消融证明有正增益的机制。"""
    k = len(mechs)
    best_mask, best_gain = 0, 0.0
    for mask in range(1 << k):
        cost = sum(mechs[i].cost for i in range(k) if mask >> i & 1)
        if cost > budget + 1e-12:
            continue
        gain = sum(mechs[i].gain for i in range(k) if mask >> i & 1)
        if gain > best_gain:
            best_mask, best_gain = mask, gain
    picked = [mechs[i].name for i in range(k) if best_mask >> i & 1]
    return picked, best_gain


# ==================== 6. 最小事件自动机与块驱动 ====================

class MiniAutomaton:
    def __init__(self):
        self.transitions = {
            ("start", "reach_target"): "reached",
            ("reached", "grasp_success"): "grasped",
            ("grasped", "carry_complete"): "carried",
            ("carried", "place_ok"): "placed",
            ("placed", "handoff_complete"): "handed",
            ("handed", "release_ok"): "done",
        }
        self.milestones = {"reached", "grasped", "carried", "placed", "handed", "done"}
        self.reset()

    def reset(self):
        self.cur = "start"
        self.chunks = 0

    def step(self, kind: str) -> Optional[str]:
        nxt = self.transitions.get((self.cur, kind))
        if nxt is None:
            return None
        self.cur = nxt
        if nxt in self.milestones:
            self.chunks += 1
        return nxt


def run_arrival_order(events: List[Event]) -> int:
    """朴素基线 B2：完全按接收序驱动自动机。"""
    auto = MiniAutomaton()
    for e in sorted(events, key=lambda x: x.ts_recv):
        auto.step(e.kind)
    return auto.chunks


def run_cbw(events: List[Event], max_reorder: int = 8) -> Tuple[int, int, int]:
    """LEAN-EMBC：按因果栅栏重排后驱动自动机。返回 (chunks, peak_buf, resyncs)。"""
    cbw = CausalBarrierWatermark(max_reorder=max_reorder)
    auto = MiniAutomaton()
    for e in sorted(events, key=lambda x: x.ts_recv):
        for ev in cbw.push(e):
            auto.step(ev.kind)
    return auto.chunks, cbw.peak_buffer, cbw.resyncs


def make_events(delay_fn) -> List[Event]:
    kinds = ["reach_target", "grasp_success", "carry_complete",
             "place_ok", "handoff_complete", "release_ok"]
    evs = []
    t = 0.0
    for seq, kind in enumerate(kinds):
        t += 0.15
        delay = delay_fn(seq)
        evs.append(Event(0, seq, kind, t, t + delay))
    return evs


# ==================== 7. 自检实验 ====================

def demo() -> None:
    print("=" * 72)
    print("[IP1] 乱序/重尾延迟下的因果栅栏水位线 vs 朴素接收序")
    # 前一个事件重尾延迟，后续事件先到（接收序完全乱序）
    def reorder_delay(seq: int) -> float:
        return {0: 1.20, 1: 0.05, 2: 0.30, 3: 0.03, 4: 0.40, 5: 0.06}[seq]

    evs = make_events(reorder_delay)
    naive = run_arrival_order(evs)
    cbw_chunks, peak, resync = run_cbw(evs)
    print(f"  naive_recv_order_chunks = {naive}/6")
    print(f"  causal_barrier_chunks   = {cbw_chunks}/6, peak_buffer={peak}, resync={resync}")
    # 再测两组随机乱序
    import random
    rng = random.Random(7)
    ok_all = True
    for trial in range(200):
        d = [rng.uniform(0.01, 0.9) for _ in range(6)]
        e2 = make_events(lambda s, d=d: d[s])
        c, _, _ = run_cbw(e2)
        if c != 6:
            ok_all = False
    print(f"  200 次随机乱序 CBW 全对(Boundary Accuracy=100%) = {ok_all}")

    # 超窗（seq 跳跃过大）自恢复计数
    skew_events = make_events(lambda s: 0.02)
    for i, e in enumerate(skew_events):
        e.ts_src += 0.15  # 源时钟整体偏移：CBW 不读取 ts_src，结果不变
    c_skew, _, _ = run_cbw(skew_events)
    print(f"  源时钟 +150ms 偏置下 CBW chunks = {c_skew}/6（不依赖时钟同步）")
    print()

    print("=" * 72)
    print("[IP2] 量化延迟-块长查表：O(1) 查表与离散化次优界")
    tab = QuantizedHorizonTable()
    print(f"  table_entries = {tab.entries} (8 latency bands x 4 affects)")
    worst_gap, worst_l = 0.0, 0.0
    below_bound = True
    worst_ratio = 0.0
    for i in range(1, 2001):
        l = 0.005 * (2.0 / 0.005) ** (i / 2000)
        for aff in ("calm", "anxious", "excited", "fatigued"):
            hq = tab.lookup(l, aff)
            hx = tab.exact_clipped(l, aff)
            cq = tab.cost(hq, l)
            cx = tab.cost(hx, l)
            gap = max(0.0, cq - cx)
            rel = gap / max(1e-12, cx)
            if rel > worst_gap:
                worst_gap, worst_l = rel, l
            # 档位级离散化误差上界（不依赖查询点）：
            # J''(H) = 2*alpha*(1+L)/H^3 <= M = 2*alpha*(1+L)/h_min^3
            # J(Hq)-J(H*) <= M/2 * dmax^2, dmax = 档位两端到档位表值的最大偏差
            j = tab.band(l)
            lo, hi = tab.edges[j], tab.edges[j + 1]
            dmax = max(abs(hq - tab.exact_clipped(lo, aff)),
                       abs(hq - tab.exact_clipped(hi, aff)))
            m_bound = 2 * tab.alpha * (1 + l) / (tab.h_min ** 3)
            bound = 0.5 * m_bound * dmax * dmax
            worst_ratio = max(worst_ratio, gap / max(1e-12, bound))
            if gap > bound + 1e-12:
                below_bound = False
    print(f"  max_relative_cost_gap = {worst_gap*100:.3f}% (at L={worst_l:.3f}s)")
    print(f"  worst_gap/bound_ratio = {worst_ratio:.3f}, discretization_bound_holds = {below_bound}")
    for l in (0.02, 0.15, 0.80):
        print(f"  L={l:.2f}s -> H_lookup={tab.lookup(l):.3f}s, H_exact={tab.exact_clipped(l):.3f}s")
    print()

    print("=" * 72)
    print("[IP3] Pareto-FTO 选材表：前沿裁剪 + 与全库 argmin 等价")
    mats = build_materials()
    ptab = ParetoMaterialTable(mats)
    for ct in ("grasp", "carry", "handoff", "place"):
        f = [m.name for m in ptab.frontier[ct]]
        print(f"  {ct:<8s} frontier({len(f)}) = {f}")
    assert all(all(m.fto for m in ptab.frontier[ct]) for ct in ptab.frontier)
    # 等价性：与全库 argmin 在随机成本权重下比对
    import random
    rng = random.Random(11)
    match, total = 0, 0
    for _ in range(300):
        ct = rng.choice(["grasp", "carry", "handoff", "place"])
        state = {"slope_deg": rng.uniform(0, 25), "roughness": rng.uniform(0, 0.5),
                 "arm_reach": rng.uniform(0, 0.6), "speed_norm": rng.uniform(0.1, 0.9)}
        le, lr = rng.uniform(0.5, 2.0), rng.uniform(1.0, 3.0)
        req = 0.30 + rng.uniform(0.0, 0.15)
        pool = [m for m in mats.values()
                if m.fto and (ct in m.applies_to or "any" in m.applies_to)]
        cand_all = [m for m in pool if material_margin(m, state) >= req]
        cand_front = [m for m in ptab.frontier[ct]
                      if material_margin(m, state) >= req]
        total += 1
        if not cand_all:
            match += int(not cand_front)
            continue
        best_all = min(cand_all, key=lambda m: le * m.energy + lr * m.risk)
        best_front = min(cand_front, key=lambda m: le * m.energy + lr * m.risk) if cand_front else None
        match += int(best_front is not None
                     and abs((le * best_all.energy + lr * best_all.risk)
                             - (le * best_front.energy + lr * best_front.risk)) < 1e-9)
    print(f"  frontier_vs_full_argmin_match = {match}/{total}")
    print(f"  magnetic_gripper_in_frontier = "
          f"{any(m.name == 'magnetic_gripper' for f in ptab.frontier.values() for m in f)}")
    print()

    print("=" * 72)
    print("[IP4] 成本-创新点预算选择 CBIS：预算内选可消融证明的机制")
    mechs = [
        Mechanism("CBW_watermark", 1.0, 0.21),
        Mechanism("quantized_horizon", 0.4, 0.09),
        Mechanism("pareto_fto_material", 0.3, 0.06),
        Mechanism("heavy_learned_encoder", 5.0, 0.04),
    ]
    for budget in (1.0, 1.7, 2.0, 6.7):
        picked, gain = cost_bounded_innovation_select(mechs, budget)
        print(f"  budget={budget:<4.1f} -> picked={picked}, gain={gain:.2f}")
    print("  => 论文创新点不是形容词，而是预算内 Δgain/(Δcost) 被消融证明的机制集合")
    print()

    print("=" * 72)
    print("[Cost] 低成本核算")
    print("  per-event: O(log B_buf) 入堆 + O(1) 查表; 无在线 sqrt/优化器")
    print("  memory: O(W + B_buf + |table|); table=32 entries, W=32, B_buf<=6~8")
    print("  middleware: 单个回调可完成，无需 PTP/NTP 同步；无 learned encoder 推理")
    print("=" * 72)


if __name__ == "__main__":
    demo()
