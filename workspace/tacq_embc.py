"""TacQ-EMBC: 力觉事件 + 块级敏感度感知混合精度量化（可运行骨架与自检）"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import math
import random


# -------------------- 1. 力觉事件检测（迟滞 + 去抖） --------------------

@dataclass
class ForceEventDetector:
    contact_hi: float = 2.0
    contact_lo: float = 0.8
    slip_ratio: float = 0.55
    plateau_tol: float = 0.15
    release_thresh: float = 0.3
    _contact: bool = False
    _slip: bool = False
    _plateau: bool = False

    def step(self, f: Dict[str, float]) -> Optional[str]:
        fn = float(f.get("normal", 0.0))
        ft = float(f.get("tangential", 0.0))
        ev = None
        if not self._contact and fn >= self.contact_hi:
            self._contact = True
            ev = "contact_onset"
        elif self._contact and fn <= self.contact_lo:
            self._contact = False
            self._slip = False
            self._plateau = False
            ev = "release"
        elif self._contact:
            ratio = abs(ft) / max(fn, 1e-6)
            if not self._slip and ratio >= self.slip_ratio and abs(ft) > 0.5:
                self._slip = True
                ev = "slip_onset"
            elif self._slip and ratio < 0.4:
                self._slip = False
                ev = "slip_stop"
            elif not self._plateau and abs(fn - self.contact_hi) <= self.plateau_tol:
                self._plateau = True
                ev = "grip_plateau"
        return ev


def simulate_force_trace(seed: int = 0, slip_at: int = 22,
                         n: int = 48) -> List[Dict[str, float]]:
    rng = random.Random(seed)
    noise = lambda: rng.gauss(0.0, 1.0)
    trace = []
    for t in range(n):
        if t < 6:
            fn, ft = 0.0, 0.0
        elif t < 12:
            fn, ft = 2.3 + 0.05 * noise(), 0.1
        elif t < 18:
            fn, ft = 2.1 + 0.04 * noise(), 0.15
        elif t < slip_at:
            fn, ft = 2.0 + 0.05 * noise(), 0.35
        elif t < slip_at + 3:
            fn, ft = 1.9, 1.25 + 0.05 * noise()
        elif t < 34:
            fn, ft = 2.0 + 0.04 * noise(), 0.3
        elif t < 39:
            fn, ft = 0.1, 0.0
        else:
            fn, ft = 0.0, 0.0
        trace.append({"normal": float(fn), "tangential": float(ft)})
    return trace


def force_events(trace: List[Dict[str, float]]) -> List[Tuple[int, str]]:
    det = ForceEventDetector()
    out = []
    for t, f in enumerate(trace):
        ev = det.step(f)
        if ev is not None:
            out.append((t, ev))
    return out


# -------------------- 2. 块与量化误差模型 --------------------

@dataclass
class Chunk:
    name: str
    chunk_type: str
    sensitivity: float
    bit_width: int = 8
    force_margin: float = 0.1
    params: int = 1000
    passed: bool = False


def quant_mse(bits: int, bits_range: float = 4.0) -> float:
    if bits <= 0:
        return float("inf")
    return bits_range ** 2 / (12.0 * (2 ** bits - 1) ** 2)


def allocate_bits(chunks: List[Chunk], bit_budget: int,
                  bit_choices: Tuple[int, ...] = (2, 3, 4, 8, 16),
                  contact_floor: int = 8) -> List[Chunk]:
    """贪心边际误差下降：min Σ S_k*c(b_k) s.t. Σ params*b <= budget。
    接触/滑移敏感块强制不低于 contact_floor。"""
    for c in chunks:
        floor = contact_floor if c.chunk_type in ("contact", "grasp", "slip") else min(bit_choices)
        c.bit_width = max(floor, min(bit_choices))
        cand = [b for b in bit_choices if b >= floor]
        if not cand:
            c.bit_width = max(bit_choices)
        else:
            c.bit_width = min(cand)
    used = sum(c.bit_width * c.params for c in chunks)
    while True:
        best = None
        for c in chunks:
            nxt = [b for b in bit_choices if b > c.bit_width]
            if not nxt:
                continue
            nb = min(nxt)
            delta_bits = (nb - c.bit_width) * c.params
            if used + delta_bits > bit_budget:
                continue
            gain = c.sensitivity * (quant_mse(c.bit_width) - quant_mse(nb))
            if gain <= 0:
                continue
            score = gain / delta_bits
            if best is None or score > best[0]:
                best = (score, c, nb, delta_bits)
        if best is None:
            break
        _, c, nb, delta_bits = best
        c.bit_width = nb
        used += delta_bits
    return chunks


def total_quant_error(chunks: List[Chunk]) -> float:
    return float(sum(c.sensitivity * quant_mse(c.bit_width) for c in chunks))


# -------------------- 3. 力觉语义切块 + 选材耦合 --------------------

CHUNK_OF_EVENT = {
    "contact_onset": "contact",
    "grip_plateau": "grasp",
    "slip_onset": "slip",
    "slip_stop": "carry",
    "release": "release",
}


def build_chunks_from_events(ev: List[Tuple[int, str]]) -> List[Chunk]:
    sensitivity = {"contact": 0.9, "grasp": 1.0, "slip": 1.2,
                   "carry": 0.4, "release": 0.5}
    params = {"contact": 800, "grasp": 1200, "slip": 1000,
              "carry": 600, "release": 500}
    chunks = []
    for i, (t, e) in enumerate(ev):
        ctype = CHUNK_OF_EVENT.get(e, "carry")
        chunks.append(Chunk(name=f"chunk_{i}_{ctype}", chunk_type=ctype,
                            sensitivity=sensitivity[ctype],
                            params=params[ctype]))
    return chunks


@dataclass
class Material:
    name: str
    compliance: float
    fto: bool = True
    risk: float = 0.2


def select_material_from_force(chunks: List[Chunk], est_stiffness: float,
                               slip_risk: float) -> Optional[Material]:
    mats = [Material("soft_gripper", 0.9, True, 0.2),
            Material("hard_gripper", 0.2, True, 0.4),
            Material("magnetic_gripper", 0.1, False, 0.3)]
    cand = [m for m in mats if m.fto]
    if slip_risk > 0.5 or est_stiffness > 0.7:
        cand.sort(key=lambda m: (m.risk, -m.compliance))
    else:
        cand.sort(key=lambda m: (abs(m.compliance - 0.5), m.risk))
    return cand[0] if cand else None


# -------------------- 4. 仿真实例化 + 自检 --------------------

def fake_quant_list(xs: List[float], bits: int, clip: float = 4.0) -> List[float]:
    qmax = 2 ** (bits - 1) - 1
    scale = clip / qmax
    return [max(-qmax, min(qmax, round(x / scale))) * scale for x in xs]


def quantization_vs_slip(seed: int = 0) -> Dict[str, float]:
    trace = simulate_force_trace(seed=seed, slip_at=22)
    ft = [f["tangential"] for f in trace]
    fn = [f["normal"] for f in trace]
    out = {}
    for bits in (4, 8, 16):
        ftq = fake_quant_list(ft, bits, 4.0)
        fnq = fake_quant_list(fn, bits, 4.0)
        ratio = [abs(a) / max(b, 1e-6) for a, b in zip(ftq, fnq)]
        hit = [r >= 0.55 and abs(a) > 0.5 for r, a in zip(ratio, ftq)]
        det = any(hit)
        # 误触发：非滑移段的 ratio 超过阈值
        false_pos = any(h for i, h in enumerate(hit) if not (22 <= i < 25))
        mse = sum((a - b) ** 2 for a, b in zip(ftq, ft)) / len(ft)
        out[f"bits{bits}"] = {"detected": det, "false_pos": false_pos,
                              "mse": mse}
    return out


def demo() -> None:
    print("=" * 72)
    print("[Demo 1] 力觉事件（迟滞+去抖）替代视觉里程碑")
    trace = simulate_force_trace()
    ev = force_events(trace)
    print("  events:", ev)
    chunks = build_chunks_from_events(ev)
    print("  chunks:", [c.chunk_type for c in chunks])
    print()
    print("=" * 72)
    print("[Demo 2] 敏感度感知混合精度位分配（总预算 30k bit）")
    budget = 30000
    allocate_bits(chunks, budget)
    for c in chunks:
        print(f"  {c.name:<20s} type={c.chunk_type:<8s} "
              f"S={c.sensitivity:.2f} bits={c.bit_width:>2d} "
              f"err={c.sensitivity*quant_mse(c.bit_width):.3e}")
    print(f"  used_bits={sum(c.bit_width*c.params for c in chunks)}/{budget} "
          f"total_err={total_quant_error(chunks):.3e}")
    print()
    print("=" * 72)
    print("[Demo 3] 量化噪声对滑移检测的影响（低位宽诱发误报/漏报）")
    for k, v in quantization_vs_slip().items():
        print(f"  {k}: detected={v['detected']} false_pos={v['false_pos']} mse={v['mse']:.4f}")
    print()
    print("=" * 72)
    print("[Demo 4] 力觉→选材耦合（刚度高/滑移风险→软指/低风险）")
    m = select_material_from_force(chunks, est_stiffness=0.8, slip_risk=0.7)
    print("  selected material:", m.name if m else None)
    print("=" * 72)


if __name__ == "__main__":
    demo()
