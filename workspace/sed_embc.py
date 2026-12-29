#!/usr/bin/env python3
"""SED-EMBC synthetic self-check.

Structure-Embedded-Deadline co-design for the chunked embodied controller.
The models are deliberately compact but internally coupled:
  structural optimization (SIMP topology + tube link sizing)
    -> effective stiffness / inertia / strength / delay margin
  embedded deployment (task mapping + fixed-priority RTA + quantization)
    -> compute latency / power / schedulability / quantization error
  latency-aware chunk controller (inherits LD-ROS-EMBC horizon law)
    -> horizon H*, achievable bandwidth, normalized score.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import math
import numpy as np


# ---------------------------------------------------------------------------
# 1. SIMP topology optimization (2D cantilever) -> specific-stiffness gain
# ---------------------------------------------------------------------------

def _element_stiffness() -> np.ndarray:
    E, nu = 1.0, 0.3
    k = np.array([0.5 - nu / 6.0, 0.125 + nu / 8.0, -0.25 - nu / 12.0,
                  -0.125 + nu / 8.0, -0.25 + nu / 12.0, -0.125 - nu / 8.0,
                  0.125 - nu / 8.0, 0.125 - nu / 8.0]) / (1.0 - nu ** 2)
    KE = np.array([
        [k[0], k[1], k[2], k[3], k[4], k[5], k[6], k[7]],
        [k[1], k[0], k[7], k[6], k[5], k[4], k[3], k[2]],
        [k[2], k[7], k[0], k[1], k[6], k[3], k[4], k[5]],
        [k[3], k[6], k[1], k[0], k[7], k[2], k[5], k[4]],
        [k[4], k[5], k[6], k[7], k[0], k[1], k[2], k[3]],
        [k[5], k[4], k[3], k[2], k[1], k[0], k[7], k[6]],
        [k[6], k[3], k[4], k[5], k[2], k[7], k[0], k[1]],
        [k[7], k[2], k[5], k[4], k[3], k[6], k[1], k[0]],
    ])
    return KE


def simp_cantilever(nelx: int = 20, nely: int = 6, volfrac: float = 0.4,
                    penal: float = 3.0, rmin: float = 1.5,
                    max_iter: int = 20) -> Dict[str, float]:
    """Classic density-filtered SIMP on a tip-loaded cantilever."""
    KE = _element_stiffness()
    n_el = nelx * nely

    def node_id(i: int, j: int) -> int:
        return i * (nely + 1) + j

    def edof(el: int) -> np.ndarray:
        i, j = el // nely, el % nely
        n1 = node_id(i, j)
        n2 = node_id(i + 1, j)
        return np.array([2 * n1, 2 * n1 + 1, 2 * n2, 2 * n2 + 1,
                         2 * n2 + 2, 2 * n2 + 3, 2 * n1 + 2, 2 * n1 + 3])

    # filter weights
    edofs = [edof(e) for e in range(n_el)]
    centers = np.array([(e // nely + 0.5, e % nely + 0.5) for e in range(n_el)])
    dist = np.sqrt(((centers[:, None, :] - centers[None, :, :]) ** 2).sum(-1))
    W = np.maximum(0.0, rmin - dist)
    W /= W.sum(axis=1, keepdims=True)
    wsum = W.sum(axis=0)

    x = np.full(n_el, volfrac)
    history = []

    def compliance(xv: np.ndarray) -> Tuple[float, np.ndarray]:
        # element strain energies via solve
        n_dof = 2 * (nelx + 1) * (nely + 1)
        K = np.zeros((n_dof, n_dof))
        for e in range(n_el):
            Ke = KE * (1e-3 + xv[e] ** penal * (1.0 - 1e-3))
            ix = edofs[e]
            K[np.ix_(ix, ix)] += Ke
        # cantilever: clamp left edge (i=0), load downward at right-middle node
        fixed = set()
        for j in range(nely + 1):
            n = node_id(0, j)
            fixed.update([2 * n, 2 * n + 1])
        free = np.array([d for d in range(n_dof) if d not in fixed])
        F = np.zeros(n_dof)
        tip_j = nely // 2
        F[2 * node_id(nelx, tip_j) + 1] = -1.0
        u = np.zeros(n_dof)
        u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
        c = float(F @ u)
        ce = np.array([float(u[edofs[e]] @ KE @ u[edofs[e]]) for e in range(n_el)])
        return c, ce

    for it in range(max_iter):
        c, ce = compliance(x)
        history.append(c)
        # sensitivity of compliance wrt filtered density, then chain rule
        dc = -penal * (x ** (penal - 1.0)) * ce
        dc = (W @ dc) / wsum
        # OC update (bisection on Lagrange multiplier)
        l1, l2 = 1e-9, 1e9
        x_new = x.copy()
        move = 0.2
        while l2 - l1 > 1e-12:
            lmid = 0.5 * (l1 + l2)
            cand = np.clip(x * np.sqrt(np.maximum(0.0, -dc) / lmid), 0.0, 1.0)
            cand = np.clip(cand, x - move, x + move)
            if cand.mean() > volfrac:
                l1 = lmid
            else:
                l2 = lmid
        x = (W @ cand) / wsum
    c_opt, _ = compliance(x)
    c_uniform, _ = compliance(np.full(n_el, volfrac))
    ratio = c_uniform / max(c_opt, 1e-12)
    # map compliance gain to a conservative specific-stiffness multiplier
    eta_top = float(np.clip(ratio ** 0.25, 1.0, 1.35))
    return {
        "compliance_opt": c_opt,
        "compliance_uniform": c_uniform,
        "compliance_ratio": float(ratio),
        "eta_top": eta_top,
        "density_mean": float(x.mean()),
        "density_max": float(x.max()),
        "history_last": history[-1],
    }


# ---------------------------------------------------------------------------
# 2. Structural model (two-link arm, hollow tubes)
# ---------------------------------------------------------------------------

@dataclass
class LinkArm:
    r1: float = 0.030
    r2: float = 0.030
    l1: float = 0.35
    l2: float = 0.35
    E: float = 70e9
    rho: float = 2700.0
    yield_stress: float = 120e6
    payload: float = 2.0
    g: float = 9.81
    compliance_scale: float = 0.100   # joint/transmission compliance calibration
    defl_limit: float = 2.0e-3
    dynamic_factor: float = 5.0

    def evaluate(self, eta_top: float = 1.0) -> Dict[str, float]:
        def geo(r: float, l: float) -> Tuple[float, float, float]:
            ro, ri = r, 0.85 * r
            area = math.pi * (ro ** 2 - ri ** 2)
            inertia = math.pi / 4.0 * (ro ** 4 - ri ** 4)
            return area, inertia, self.rho * area * l

        a1, i1, m1 = geo(self.r1, self.l1)
        a2, i2, m2 = geo(self.r2, self.l2)
        L = self.l1 + self.l2
        i_avg = 0.5 * (i1 + i2)
        k_link = 3.0 * self.E * i_avg / (L ** 3) * eta_top
        I_eff = (m1 * self.l1 ** 2 / 3.0
                 + m2 * (self.l1 ** 2 + self.l2 ** 2 / 3.0)
                 + self.payload * L ** 2)
        omega_link = math.sqrt(k_link / max(I_eff, 1e-9))
        omega_struct = self.compliance_scale * omega_link
        # shoulder torque from gravity + acceleration factor
        M1 = self.g * (m1 * self.l1 / 2.0
                       + m2 * (self.l1 + self.l2 / 2.0)
                       + self.payload * L) * self.dynamic_factor
        M2 = self.g * (m2 * self.l2 / 2.0
                       + self.payload * self.l2) * self.dynamic_factor
        stress1 = M1 * self.r1 / max(eta_top * i1, 1e-12)
        stress2 = M2 * self.r2 / max(eta_top * i2, 1e-12)
        stress = max(stress1, stress2)
        torque = M1
        deflection = (self.payload * self.g * L ** 3) / (3.0 * self.E * i_avg * eta_top)
        sf_stress = self.yield_stress / max(stress, 1e-9)
        sf_defl = self.defl_limit / max(deflection, 1e-12)
        sf_min = min(sf_stress, sf_defl)
        mass = m1 + m2
        return {
            "mass_arm_kg": float(mass),
            "k_link_Nm": float(k_link),
            "I_eff_kgm2": float(I_eff),
            "omega_struct_rads": float(omega_struct),
            "torque_Nm": float(torque),
            "stress_MPa": float(stress / 1e6),
            "sf_stress": float(sf_stress),
            "sf_defl": float(sf_defl),
            "sf_min": float(sf_min),
            "structural_ok": bool(sf_stress >= 2.0 and sf_defl >= 1.5),
        }


# ---------------------------------------------------------------------------
# 3. Embedded platform model: fixed-priority RTA + quantization
# ---------------------------------------------------------------------------

@dataclass
class Platform:
    name: str
    speed_mops: float          # effective Mops/s on critical core
    blocking_ms: float         # worst-case callback / non-preemptive blocking
    power_w: float
    mem_kb: float
    max_bits: int
    ipc_ms: float = 0.0
    thermal_factor: float = 1.0


PLATFORMS = {
    "mcu": Platform("mcu", 400.0, 0.10, 0.6, 256.0, 8, 0.0, 1.0),
    "pi5": Platform("pi5", 2000.0, 2.00, 5.0, 4096.0, 16, 0.0, 1.0),
    "jetson": Platform("jetson", 4000.0, 0.80, 12.0, 8192.0, 16, 0.0, 1.3),
    "hetero": Platform("hetero", 400.0, 0.30, 4.5, 4096.0, 16, 1.0, 1.0),
}

# name, priority (1=highest), base_ops, period_ms, deadline_ms, chain_flag
TASKS = [
    ("safety_guard", 1, 1.5e5, 10.0, 5.0, False),
    ("event_monitor", 2, 3.0e5, 10.0, 8.0, True),
    ("control", 3, 4.0e5, 10.0, 8.0, True),
    ("scheduler", 4, 5.0e5, 20.0, 15.0, True),
    ("encoder", 5, 1.2e6, 100.0, 25.0, False),
    ("logging", 6, 1.0e5, 50.0, 40.0, False),
]


def quant_error(bits: int) -> float:
    return 0.5 * (2.0 ** (-(bits - 1)))


def _rta_core(task_defs, speed_mops: float, bits: int,
              blocking_ms: float) -> Tuple[bool, Dict[str, float], float]:
    cost_scale = {4: 0.45, 6: 0.60, 8: 0.75, 16: 1.0}[bits]
    tasks = []
    for name, prio, ops, period, deadline, chain in task_defs:
        factor = cost_scale if name in ("control", "encoder") else 1.0
        C = (ops * factor) / (speed_mops * 1e3)
        tasks.append({"name": name, "prio": prio, "C": C, "T": period,
                      "D": deadline, "chain": chain})
    tasks.sort(key=lambda t: t["prio"])
    response: Dict[str, float] = {}
    ok = True
    for i, task in enumerate(tasks):
        R = task["C"]
        for _ in range(10000):
            inter = sum(math.ceil(R / hp["T"]) * hp["C"] for hp in tasks[:i])
            R_new = task["C"] + inter
            if abs(R_new - R) < 1e-9:
                break
            R = R_new
            if R > task["D"] + 1e-9:
                break
        response[task["name"]] = float(R)
        if R > task["D"] + 1e-9:
            ok = False
    util = sum(t["C"] / t["T"] for t in tasks)
    if util > 1.0:
        ok = False
    return ok, response, util


def rta_analyze(platform: Platform, bits: int = 8) -> Dict[str, float]:
    if bits > platform.max_bits:
        return {"schedulable": False, "L_comp_ms": float("inf"),
                "power_w": platform.power_w, "util": float("inf"),
                "response": {}, "reason": "bits_exceed_platform"}
    if platform.name == "hetero":
        mcu_tasks = [t for t in TASKS if t[0] in ("safety_guard", "event_monitor")]
        soc_tasks = [t for t in TASKS if t[0] not in ("safety_guard", "event_monitor")]
        ok1, r1, u1 = _rta_core(mcu_tasks, 400.0, bits, 0.10)
        ok2, r2, u2 = _rta_core(soc_tasks, 4000.0, bits, 0.80)
        response = {**r1, **r2}
        L_comp = (r1["event_monitor"] + platform.ipc_ms
                  + r2["scheduler"] + r2["control"] + 0.10 + 0.80)
        return {
            "schedulable": bool(ok1 and ok2),
            "L_comp_ms": float(L_comp * platform.thermal_factor),
            "power_w": float(platform.power_w),
            "util": float(max(u1, u2)),
            "response": response,
            "reason": "ok" if (ok1 and ok2) else "deadline_miss",
        }
    ok, response, util = _rta_core(TASKS, platform.speed_mops, bits,
                                   platform.blocking_ms)
    chain_R = sum(response[t[0]] for t in TASKS if t[5])
    L_comp = (chain_R + platform.blocking_ms) * platform.thermal_factor
    return {
        "schedulable": bool(ok),
        "L_comp_ms": float(L_comp),
        "power_w": float(platform.power_w),
        "util": float(util),
        "response": response,
        "reason": "ok" if ok else "deadline_miss",
    }


# ---------------------------------------------------------------------------
# 4. Latency-aware horizon + coupled score
# ---------------------------------------------------------------------------

LATENCY_PROFILES = {
    "LAN": {"q95": 0.020, "skew": 0.0},
    "WiFi": {"q95": 0.120, "skew": 0.0},
    "Congested": {"q95": 0.800, "skew": 0.0},
    "Skew": {"q95": 0.800, "skew": 0.020},
}

AFFECTS = {
    "calm": {"speed_cap": 1.00, "margin_req": 0.30},
    "anxious": {"speed_cap": 0.55, "margin_req": 0.48},
    "excited": {"speed_cap": 1.10, "margin_req": 0.38},
    "fatigued": {"speed_cap": 0.70, "margin_req": 0.42},
}

PHASE_MARGIN_RAD = 0.60
OMEGA_REF = 45.0


def horizon_law(alpha: float, beta: float, L: float) -> float:
    return math.sqrt(alpha * (1.0 + L) / max(beta, 1e-9))


def evaluate(design: LinkArm, eta_top: float, platform: Platform,
             bits: int, affect: str, latency: str,
             topology_gain: bool = True) -> Dict[str, float]:
    s = design.evaluate(eta_top if topology_gain else 1.0)
    emb = rta_analyze(platform, bits)
    if not s["structural_ok"] or not emb["schedulable"]:
        return {"feasible": False, "score": -1.0}
    L_comm = LATENCY_PROFILES[latency]["q95"] + LATENCY_PROFILES[latency]["skew"]
    L = L_comm + emb["L_comp_ms"] / 1000.0
    omega_lat = PHASE_MARGIN_RAD / L
    omega_ach = min(s["omega_struct_rads"], omega_lat)
    speed_score = min(1.0, omega_ach / OMEGA_REF) * AFFECTS[affect]["speed_cap"]
    # horizon optimum from round-3 law; alpha rises with compute, beta with inertia
    alpha = 0.08 * (1.0 + emb["L_comp_ms"] / 10.0)
    beta = 0.05 * (1.0 + s["I_eff_kgm2"] / 1.5)
    H = horizon_law(alpha, beta, L)
    # normalized tracking cost J(H;L)
    J = alpha * (1.0 + L) / H + beta * H + 0.01 * L
    horizon_pen = 0.15 * min(1.0, J / 0.5)
    # structural safety margin must cover affect + latency uncertainty
    sf_margin = min(1.0, (s["sf_min"] - 1.0) / 4.0)
    margin_ok = sf_margin >= 0.0 and s["sf_min"] >= 2.0
    affect_pen = 0.12 * max(0.0, AFFECTS[affect]["margin_req"] - sf_margin)
    energy_pen = 0.006 * emb["power_w"] + 0.008 * s["mass_arm_kg"]
    quant_pen = 0.60 * quant_error(bits)
    base_success = 1.0 if margin_ok else 0.0
    score = (0.25 * base_success
             + 0.68 * speed_score
             - energy_pen - quant_pen - horizon_pen - affect_pen)
    score = float(np.clip(score, 0.0, 1.0))
    return {
        "feasible": True,
        "score": score,
        "L_ms": L * 1000.0,
        "L_comp_ms": emb["L_comp_ms"],
        "power_w": emb["power_w"],
        "omega_struct": s["omega_struct_rads"],
        "omega_ach": omega_ach,
        "H_ms": H * 1000.0,
        "sf_min": s["sf_min"],
        "mass_kg": s["mass_arm_kg"],
        "util": emb["util"],
        "quant_err": quant_error(bits),
    }


# ---------------------------------------------------------------------------
# 5. Co-design search and baselines
# ---------------------------------------------------------------------------

def mean_score(design: LinkArm, eta_top: float, platform: Platform,
               bits: int, topo: bool = True) -> float:
    vals = []
    for lat in LATENCY_PROFILES:
        for aff in AFFECTS:
            r = evaluate(design, eta_top, platform, bits, aff, lat, topo)
            if not r["feasible"]:
                return -1.0
            vals.append(r["score"])
    return float(np.mean(vals))


def grid_search(eta_top: float, platforms: List[str], bits_list: List[int],
                topo: bool, rs: np.ndarray | None = None,
                fixed_r: Tuple[float, float] | None = None):
    if rs is None:
        rs = np.linspace(0.010, 0.030, 9)
    best = None
    for r1 in (rs if fixed_r is None else [fixed_r[0]]):
        for r2 in (rs if fixed_r is None else [fixed_r[1]]):
            design = LinkArm(r1=float(r1), r2=float(r2))
            s = design.evaluate(eta_top if topo else 1.0)
            if not s["structural_ok"]:
                continue
            for pname in platforms:
                for bits in bits_list:
                    ms = mean_score(design, eta_top, PLATFORMS[pname], bits, topo)
                    if ms < 0:
                        continue
                    cand = (ms, float(r1), float(r2), pname, bits, s)
                    if best is None or cand[0] > best[0]:
                        best = cand
    return best


def main() -> None:
    print("=" * 78)
    print("[1] SIMP 拓扑优化（2D 悬臂梁，20x6，体积分数 0.40）")
    simp = simp_cantilever()
    print(f"  compliance_opt={simp['compliance_opt']:.3e} "
          f"compliance_uniform={simp['compliance_uniform']:.3e} "
          f"ratio={simp['compliance_ratio']:.2f} eta_top={simp['eta_top']:.3f}")

    print("=" * 78)
    print("[2] 嵌入式平台 RTA（8-bit 量化）")
    for name, p in PLATFORMS.items():
        res = rta_analyze(p, bits=8 if p.max_bits >= 8 else p.max_bits)
        print(f"  {name:7s} sched={str(res['schedulable']):5s} "
              f"util={res['util']:.3f} L_comp={res['L_comp_ms']:6.2f}ms "
              f"power={res['power_w']:4.1f}W  R={ {k: round(v,2) for k,v in res['response'].items()} }")

    print("=" * 78)
    print("[3] 结构设计评估（无拓扑增益 vs 有拓扑增益）")
    for r in [0.010, 0.015, 0.020, 0.025, 0.030]:
        d = LinkArm(r1=r, r2=r)
        s0 = d.evaluate(1.0)
        s1 = d.evaluate(simp["eta_top"])
        print(f"  r={r*1000:4.1f}mm mass={s0['mass_arm_kg']:.3f}kg "
              f"omega={s0['omega_struct_rads']:.1f}->{s1['omega_struct_rads']:.1f} "
              f"stress={s0['stress_MPa']:.1f}MPa SF={s0['sf_min']:.2f} "
              f"ok={s1['structural_ok']}")

    print("=" * 78)
    print("[4] 单工况最优结构/嵌入式配置（协同设计）")
    for lat in LATENCY_PROFILES:
        best = None
        for r in np.linspace(0.010, 0.030, 21):
            d = LinkArm(r1=float(r), r2=float(r))
            for pname, p in PLATFORMS.items():
                for bits in [4, 6, 8, 16]:
                    if bits > p.max_bits:
                        continue
                    # evaluate on this latency across all affects
                    sc = []
                    ok = True
                    for aff in AFFECTS:
                        res = evaluate(d, simp["eta_top"], p, bits, aff, lat, True)
                        if not res["feasible"]:
                            ok = False
                            break
                        sc.append(res["score"])
                    if ok:
                        m = float(np.mean(sc))
                        if best is None or m > best[0]:
                            best = (m, float(r), pname, bits)
        print(f"  {lat:10s} best_score={best[0]:.4f} r={best[1]*1000:.1f}mm "
              f"platform={best[2]} bits={best[3]}")

    print("=" * 78)
    print("[5] 全局协同设计 vs 基线（全延迟×全人像平均）")
    eta = simp["eta_top"]
    all_plats = list(PLATFORMS)
    bits_all = [4, 6, 8, 16]
    rs = np.linspace(0.010, 0.030, 17)
    co = grid_search(eta, all_plats, bits_all, topo=True, rs=rs)
    print(f"  B5 co-design : score={co[0]:.4f} r1={co[1]*1000:.1f}mm "
          f"r2={co[2]*1000:.1f}mm plat={co[3]} bits={co[4]}")
    # B1: baseline structure r=0.02, Pi5, 16-bit, no topology gain
    b1_scores = [mean_score(LinkArm(0.020, 0.020), 1.0, PLATFORMS["pi5"], 16, False)]
    # B2: sequential - structure chosen for min mass / max omega ignoring power, then Pi 16
    seq = None
    for r in rs:
        d = LinkArm(float(r), float(r))
        s = d.evaluate(eta)
        if s["structural_ok"]:
            val = s["omega_struct_rads"] / max(1e-9, s["mass_arm_kg"]) ** 0.5
            if seq is None or val > seq[0]:
                seq = (val, float(r))
    b2 = mean_score(LinkArm(seq[1], seq[1]), eta, PLATFORMS["pi5"], 16, True)
    b3 = grid_search(eta, all_plats, bits_all, topo=True, rs=rs, fixed_r=(0.020, 0.020))
    b4 = grid_search(eta, ["pi5"], [16], topo=False, rs=rs)
    print(f"  B1 baseline  : score={b1_scores[0]:.4f} (r=20mm, pi5, 16-bit, no topo)")
    print(f"  B2 sequential: score={b2:.4f} (struct r={seq[1]*1000:.1f}mm -> pi5 16-bit)")
    if b3:
        print(f"  B3 struct-opt: score={b3[0]:.4f} r1={b3[1]*1000:.1f} r2={b3[2]*1000:.1f} "
              f"plat={b3[3]} bits={b3[4]}")
    if b4:
        print(f"  B4 embed-opt : score={b4[0]:.4f} r1={b4[1]*1000:.1f} r2={b4[2]*1000:.1f} "
              f"plat={b4[3]} bits={b4[4]}")
    print(f"  gain(B5 over B1) = {co[0]-b1_scores[0]:+.4f} "
          f"({100*(co[0]/max(1e-9,b1_scores[0])-1):+.1f}%)")

    print("=" * 78)
    print("[6] 量化位宽消融（co-design 结构，LAN / Congested）")
    dco = LinkArm(co[1], co[2])
    for bits in [4, 6, 8, 16]:
        row = []
        for lat in ["LAN", "Congested"]:
            best_p = None
            for pn, p in PLATFORMS.items():
                if bits > p.max_bits:
                    continue
                vals = [evaluate(dco, eta, p, bits, a, lat, True) for a in AFFECTS]
                if any(not v["feasible"] for v in vals):
                    continue
                sc = float(np.mean([v["score"] for v in vals]))
                if best_p is None or sc > best_p[0]:
                    best_p = (sc, pn)
            row.append(best_p)
        print(f"  bits={bits:2d}: LAN={row[0]} Congested={row[1]}")

    print("=" * 78)
    print("[7] 内存/水位线可行性（承袭第 3 轮）")
    for lat, prof in LATENCY_PROFILES.items():
        Le = prof["q95"] + prof["skew"]
        for lam in [100.0, 500.0]:
            B = lam * (Le + 0.05)
            print(f"  {lat:10s} lambda={lam:5.0f}msgs/s -> buffer={B:6.1f} msgs, "
                  f"mcu_cap(<=256KB, 64B/msg)={256*1024/64:.0f}")

    print("=" * 78)
    print("[8] 协同设计最优方案在四档延迟×四类人像的分数")
    for lat in LATENCY_PROFILES:
        vals = []
        for aff in AFFECTS:
            r = evaluate(dco, eta, PLATFORMS[co[3]], co[4], aff, lat, True)
            vals.append(r["score"] if r["feasible"] else -1)
        print(f"  {lat:10s}: " + " ".join(f"{a}={v:.3f}" for a, v in zip(AFFECTS, vals)))


if __name__ == "__main__":
    main()
