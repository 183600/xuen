"""EIR-EMBC: Event-camera Interference-Resilient Embodied Multi-modal Behavioral Controller.

Compact self-contained simulation for the anti-interference round.
Builds on LD-ROS-EMBC (event-time watermark + latency adaptive chunks) and
ACMS-IG-EMBC (chunk decomposition + FTO material selection).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional
import numpy as np


# ---------------------------------------------------------------- materials
@dataclass
class Material:
    name: str
    energy: float
    risk: float
    margin: float
    fto: bool = True
    applies_to: set = field(default_factory=lambda: {"grasp", "any"})


def build_materials() -> Dict[str, Material]:
    return {
        "soft_gripper": Material("soft_gripper", 0.45, 0.10, 0.90,
                                 applies_to={"grasp", "place", "any"}),
        "low_impedance": Material("low_impedance", 0.35, 0.18, 0.80,
                                  applies_to={"grasp", "place", "any"}),
        "hard_gripper": Material("hard_gripper", 0.25, 0.32, 0.65,
                                 applies_to={"grasp", "place", "any"}),
        "magnetic_gripper": Material("magnetic_gripper", 0.22, 0.25, 0.75,
                                     fto=False, applies_to={"grasp", "any"}),
    }


def select_material(I: float, affect_margin: float = 0.05,
                    kappa_I: float = 0.40, lambda_I: float = 1.0,
                    risk: float = 0.1) -> Tuple[Optional[str], float]:
    req = 0.30 + affect_margin + kappa_I * I
    best = None
    for m in build_materials().values():
        if not m.fto or m.margin < req:
            continue
        cost = (m.energy + 2.0 * m.risk * (1.0 - m.margin)
                + lambda_I * I * m.risk)
        if best is None or cost < best[1]:
            best = (m.name, cost)
    return (best[0], best[1]) if best else (None, float("inf"))


# ---------------------------------------------------------------- simulation
@dataclass
class EventSet:
    x: np.ndarray
    y: np.ndarray
    t: np.ndarray
    p: np.ndarray
    is_true: np.ndarray


def _append(parts, x, y, t, p, true_flag):
    n = len(x)
    parts.append((np.asarray(x, dtype=float), np.asarray(y, dtype=float),
                  np.asarray(t, dtype=float), np.asarray(p, dtype=float),
                  np.full(n, true_flag, dtype=bool)))


def generate_events(regime: str, rng: np.random.Generator,
                    grid: int = 64, duration: float = 0.30,
                    v_true: float = 40.0, x0: float = 8.0) -> EventSet:
    parts = []
    # true vertical edge moving with v_true; dense along y, same timestamp
    xs = np.arange(int(x0), int(x0 + v_true * duration) + 1)
    for x in xs:
        t_cross = (x - x0) / v_true
        ys = np.arange(grid, dtype=float)
        n = len(ys)
        _append(parts, np.full(n, float(x)), ys, np.full(n, t_cross),
                np.ones(n), True)

    if regime in ("noise", "flicker", "adversarial", "combined", "hot"):
        # background activity (Poisson)
        n_bg = int((regime in ("noise", "combined")) * 260
                   + (regime in ("flicker", "adversarial")) * 120)
        if n_bg:
            _append(parts, rng.uniform(0, grid - 1, n_bg),
                    rng.uniform(0, grid - 1, n_bg),
                    rng.uniform(0, duration, n_bg),
                    rng.choice([-1.0, 1.0], n_bg), False)
    if regime in ("hot", "combined"):
        n_hot_pix = 4
        hot_xy = rng.integers(0, grid, size=(n_hot_pix, 2))
        for hx, hy in hot_xy:
            n = int(300 * duration)
            _append(parts, np.full(n, float(hx)), np.full(n, float(hy)),
                    rng.uniform(0, duration, n), np.ones(n), False)
    if regime in ("flicker", "combined"):
        # 100 Hz global flicker bursts, random sparse polarity
        n_bursts = int(100 * duration)
        for k in range(n_bursts):
            t_b = k / 100.0
            n = 55
            _append(parts, rng.uniform(0, grid - 1, n),
                    rng.uniform(0, grid - 1, n),
                    t_b + rng.normal(0, 0.0003, n),
                    rng.choice([-1.0, 1.0], n), False)
    if regime in ("adversarial", "combined"):
        # coherent spoofed edge moving with opposite velocity, slightly more events
        v_fake = -60.0
        xs_f = np.arange(int(18), int(18 + abs(v_fake) * duration) + 1)
        for idx, x in enumerate(xs_f):
            t_cross = duration - idx * 0.012
            if 0 <= t_cross <= duration:
                ys = np.arange(grid, dtype=float)
                n = len(ys)
                _append(parts, np.full(n, float(x)), ys,
                        np.full(n, t_cross), -np.ones(n), False)

    x = np.concatenate([p[0] for p in parts])
    y = np.concatenate([p[1] for p in parts])
    t = np.concatenate([p[2] for p in parts])
    p = np.concatenate([p[3] for p in parts])
    tr = np.concatenate([p[4] for p in parts])
    order = np.argsort(t)
    return EventSet(x[order], y[order], t[order], p[order], tr[order])


# ---------------------------------------------------------------- denoiser
def denoise(ev: EventSet, grid: int = 64,
            dt_nb: float = 0.003, m_nb: int = 2) -> Tuple[np.ndarray, Dict[str, float]]:
    n = len(ev.t)
    # hot pixel mask: event count per pixel
    pix = ev.x.astype(int) * grid + ev.y.astype(int)
    uniq, cnt = np.unique(pix, return_counts=True)
    med = np.median(cnt)
    mad = np.median(np.abs(cnt - med)) + 1e-9
    hot_thr = max(5.0, med + 8.0 * mad)
    hot_pixels = set(uniq[cnt > hot_thr].tolist())
    keep = np.ones(n, dtype=bool)
    if hot_pixels:
        keep &= ~np.isin(pix, list(hot_pixels))
    hot_removed = int((~keep).sum())

    # spatiotemporal coincidence filter (sorted by time)
    x, y, t = ev.x, ev.y, ev.t
    for i in range(n):
        if not keep[i]:
            continue
        lo = np.searchsorted(t, t[i] - dt_nb, side="left")
        hi = np.searchsorted(t, t[i] + dt_nb, side="right")
        dx = np.abs(x[lo:hi] - x[i])
        dy = np.abs(y[lo:hi] - y[i])
        nbrs = int(np.sum((dx <= 1.0) & (dy <= 1.0))) - 1
        if nbrs < m_nb:
            keep[i] = False
    stats = {
        "hot_removed": hot_removed,
        "kept": int(keep.sum()),
        "keep_ratio": float(keep.mean()),
    }
    return keep, stats


# ---------------------------------------------------------------- velocity
def velocity_contrast(ev: EventSet, mask: np.ndarray, T: float, grid: int = 64,
                      v_grid: np.ndarray = None,
                      v_prior: Optional[float] = None,
                      lambda_prior: float = 0.0) -> Tuple[float, float, float]:
    x = ev.x[mask]
    t = ev.t[mask]
    if len(x) < 8:
        return 0.0, 0.0, 0.0
    if v_grid is None:
        v_grid = np.arange(-120.0, 121.0, 2.0)
    peaks = []
    best_v, best_score, best_peak, best_amb = 0.0, -1e9, 0.0, 0.0
    for v in v_grid:
        u = x + v * (T - t)
        b = np.clip(np.round(u).astype(int), 0, grid - 1)
        h = np.bincount(b, minlength=grid).astype(float)
        hs = np.convolve(h, [0.25, 0.5, 0.25], mode="same")
        peak_raw = float(h.max())
        # second peak separated by >= 4 px
        idx = int(np.argmax(hs))
        mask2 = np.ones(grid, dtype=bool)
        mask2[max(0, idx - 3):min(grid, idx + 4)] = False
        second = float(hs[mask2].max()) if mask2.any() else 0.0
        amb = second / (float(hs[idx]) + 1e-9)
        frac = peak_raw / len(x)
        score = frac - lambda_prior * abs(v - v_prior) / 100.0 \
            if lambda_prior > 0 and v_prior is not None else frac
        peaks.append(frac)
        if score > best_score:
            best_score, best_v, best_peak, best_amb = score, float(v), frac, amb
    return best_v, best_peak, best_amb


# ---------------------------------------------------------------- certificate
@dataclass
class Certificate:
    status: str          # PASS / DEGRADED / REJECT
    coherence: float
    ambiguity: float
    residual: float
    interference: float


def certify(v_est: float, v_imu: float, coherence: float, ambiguity: float,
            keep_ratio: float, grid: int = 64) -> Certificate:
    residual = abs(v_est - v_imu) / max(10.0, abs(v_imu))
    rejected = 1.0 - keep_ratio
    # interference score: anomalous rejection, cross-modal residual, ambiguity,
    # and low coherence all raise it
    I = float(np.clip(0.25 * rejected + 0.30 * min(1.0, residual / 0.5)
                      + 0.15 * ambiguity + 0.30 * (1.0 - min(1.0, coherence)),
                      0.0, 1.0))
    if coherence < 0.30 or residual > 0.45 or ambiguity > 0.70 or I > 0.82:
        status = "REJECT"
    elif coherence >= 0.70 and residual <= 0.18 and ambiguity <= 0.55 and I <= 0.45:
        status = "PASS"
    else:
        status = "DEGRADED"
    return Certificate(status, float(coherence), float(ambiguity),
                       float(residual), I)


# ---------------------------------------------------------------- horizon
def horizon(L: float, I: float, alpha: float = 0.05, beta: float = 0.5,
            delta: float = 0.02, gamma: float = 2.0,
            speed_cap: float = 1.0, risk: float = 0.1,
            H_min: float = 0.05, H_max: float = 0.6) -> float:
    base = np.sqrt((alpha * (1.0 + L) + delta * I) / (beta * (1.0 + gamma * I)))
    fresh_cap = 0.5 / (1.0 + 2.0 * I)
    cap = min(H_max * speed_cap * (1.0 - 0.5 * risk), fresh_cap)
    return float(np.clip(base, H_min, max(H_min, cap)))


# ---------------------------------------------------------------- one episode
def run_episode(seed: int, regime: str) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    grid, duration, v_true = 64, 0.30, 40.0
    ev = generate_events(regime, rng, grid, duration, v_true)
    T = duration
    # IMU / proprioceptive velocity prior (true + small Gaussian noise)
    v_imu = v_true + rng.normal(0.0, 2.0)

    # naive: raw events, no prior
    v_naive, coh_naive, amb_naive = velocity_contrast(
        ev, np.ones(len(ev.t), dtype=bool), T, grid)

    # EIR: hot-pixel + coincidence filter, then prior-regularized contrast
    keep, stats = denoise(ev, grid)
    v_eir, coh_eir, amb_eir = velocity_contrast(
        ev, keep, T, grid, v_prior=v_imu, lambda_prior=0.40)
    cert = certify(v_eir, v_imu, coh_eir, amb_eir, stats["keep_ratio"], grid)

    # commit gate: boundary committed only when certificate is PASS
    eir_commit = cert.status == "PASS"
    naive_commit = True  # naive always commits
    naive_err = abs(v_naive - v_true)
    eir_err = abs(v_eir - v_true)
    phantom_thr = 5.0
    naive_phantom = naive_commit and naive_err > phantom_thr
    eir_phantom = eir_commit and eir_err > phantom_thr

    true_mask = ev.is_true
    kept_mask = keep
    tp = int(np.sum(kept_mask & true_mask))
    fp = int(np.sum(kept_mask & ~true_mask))
    fn = int(np.sum(~kept_mask & true_mask))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)

    # horizon and material at two latency/interference levels
    H_lowI = horizon(0.05, 0.1)
    H_highI = horizon(0.05, 0.8)
    mat_lowI, _ = select_material(0.1)
    mat_highI, _ = select_material(0.8)

    return {
        "naive_err": naive_err,
        "eir_err": eir_err,
        "naive_phantom": naive_phantom,
        "eir_phantom": eir_phantom,
        "cert_PASS": cert.status == "PASS",
        "cert_DEGRADED": cert.status == "DEGRADED",
        "cert_REJECT": cert.status == "REJECT",
        "cert_coherence": coh_eir,
        "cert_ambiguity": amb_eir,
        "cert_residual": cert.residual,
        "I": cert.interference,
        "precision": prec,
        "recall": rec,
        "keep_ratio": stats["keep_ratio"],
        "H_lowI": H_lowI,
        "H_highI": H_highI,
        "mat_lowI": mat_lowI,
        "mat_highI": mat_highI,
    }


def summarize(regimes: List[str], seeds: int = 12) -> None:
    print("=" * 96)
    print("EIR-EMBC synthetic self-check (12 seeds per regime, grid=64, v_true=40 px/s)")
    print("=" * 96)
    hdr = (f"{'regime':<12}{'prec':>6}{'rec':>6}{'I':>6}{'coh':>6}"
           f"{'amb':>6}{'errN':>7}{'errE':>7}{'phN':>6}{'phE':>6}"
           f"{'PASS':>6}{'REJ':>6}")
    print(hdr)
    for reg in regimes:
        rows = [run_episode(1000 + i, reg) for i in range(seeds)]
        avg = lambda k: float(np.mean([r[k] for r in rows]))
        print(f"{reg:<12}{avg('precision'):>6.2f}{avg('recall'):>6.2f}"
              f"{avg('I'):>6.2f}{avg('cert_coherence'):>6.2f}"
              f"{avg('cert_ambiguity'):>6.2f}{avg('naive_err'):>7.1f}"
              f"{avg('eir_err'):>7.1f}{avg('naive_phantom'):>6.2f}"
              f"{avg('eir_phantom'):>6.2f}{avg('cert_PASS'):>6.2f}"
              f"{avg('cert_REJECT'):>6.2f}")
    r0 = run_episode(1000, "clean")
    print("-" * 96)
    print("Horizon H*(L=0.05, I=0.1/0.8) = "
          f"{r0['H_lowI']:.3f}s / {r0['H_highI']:.3f}s "
          "(interference shortens horizon; latency lengthens it)")
    print(f"Material selection: I=0.1 -> {r0['mat_lowI']}, "
          f"I=0.8 -> {r0['mat_highI']}")
    for L in (0.02, 0.30, 0.80):
        print(f"  L={L:.2f}s: H*(I=0.0)={horizon(L,0.0):.3f}s, "
              f"H*(I=0.5)={horizon(L,0.5):.3f}s, "
              f"H*(I=0.8)={horizon(L,0.8):.3f}s")
    print("=" * 96)


if __name__ == "__main__":
    summarize(["clean", "noise", "hot", "flicker", "adversarial", "combined"])
