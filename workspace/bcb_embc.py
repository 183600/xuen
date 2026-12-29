from __future__ import annotations

"""BCB-EMBC: Balance-Conditioned chunked Behavior Cloning (synthetic self-check).

Inspiration: balance control + behavior cloning.
The module implements:
  1. 1D capture-point balance dynamics with bounded support polygon.
  2. Margin-aware expert and balance-conditioned features (hinge on margin).
  3. Chunked behavior cloning by ridge regression on unsaturated actions.
  4. Hard one-step balance filter + adaptive chunk truncation by viability.
  5. DAgger-style on-policy relabeling loop.
  6. Affect/latency margin inflation and balance-aware FTO material selection.
"""

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

# ---------------------------------------------------------------------------
# Balance model: 1D capture point xi, support polygon [S_MIN, S_MAX]
# ---------------------------------------------------------------------------

S_MIN, S_MAX = -0.6, 0.6
DT = 0.05
OMEGA = 3.0
Z_C = 0.0
Z_LIM = 0.6
KP = 1.7
M0 = 0.35          # safety-margin threshold used by the expert
K_SAFE = 3.0       # expert balance-backup gain
H_DEFAULT = 12


def clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def margin(xi: float, s_min: float = S_MIN, s_max: float = S_MAX) -> float:
    """Signed distance of capture point to support-polygon boundary."""
    return min(xi - s_min, s_max - xi)


def expert_action(xi: float, target: float) -> float:
    """Balance-aware PD expert: nominal tracking + margin backup."""
    z = target + KP * (xi - target)
    m = margin(xi)
    if m < M0:
        z += K_SAFE * (M0 - m) * (1.0 if xi >= 0 else -1.0)
    z = clip(z, S_MIN, S_MAX)
    return clip((z - Z_C) / Z_LIM, -1.0, 1.0)


def zmp(a: float) -> float:
    return clip(Z_C + a * Z_LIM, S_MIN, S_MAX)


def step_sim(xi: float, a: float, noise: float = 0.0, rng=None) -> float:
    nxt = xi + DT * OMEGA * (xi - zmp(a))
    if noise > 0.0 and rng is not None:
        nxt += rng.normal(0.0, noise)
    return nxt


def features(xi: float, target: float, use_balance: bool = True) -> np.ndarray:
    """Observation features; balance conditioning adds a signed margin hinge."""
    half = (S_MAX - S_MIN) / 2.0
    x, t = xi / half, target / half
    f = [1.0, x, t]
    if use_balance:
        m = margin(xi)
        s = max(0.0, M0 - m) * (1.0 if xi >= 0 else -1.0) / half
        f.append(s)
    return np.array(f, dtype=float)


def expert_chunk(xi: float, target: float, H: int = H_DEFAULT) -> np.ndarray:
    acts, x = [], xi
    for _ in range(H):
        a = expert_action(x, target)
        acts.append(a)
        x = step_sim(x, a)
    return np.array(acts)


# ---------------------------------------------------------------------------
# Behavior cloning: data collection, chunked ridge fit, DAgger
# ---------------------------------------------------------------------------

def collect_demos(n_ep: int = 300, T: int = 40, H: int = H_DEFAULT,
                  seed: int = 0, use_balance: bool = True,
                  start_r: float = 0.45, target_r: float = 0.25
                  ) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    X, Y = [], []
    for _ in range(n_ep):
        xi = rng.uniform(-start_r, start_r)
        target = rng.uniform(-target_r, target_r)
        for _t in range(H, T, H):
            X.append(features(xi, target, use_balance))
            Y.append(expert_chunk(xi, target, H))
            xi = step_sim(xi, expert_action(xi, target))
    return np.array(X), np.array(Y)


def fit_ridge_chunk(X: np.ndarray, Y: np.ndarray, lam: float = 1e-6) -> np.ndarray:
    """Fit each chunk step on unsaturated targets to avoid clip bias."""
    d, H = X.shape[1], Y.shape[1]
    W = np.zeros((d, H))
    for j in range(H):
        mask = np.abs(Y[:, j]) < 0.98
        Xm = np.vstack([X[mask], np.zeros((1, d))])
        Ym = np.append(Y[mask, j], 0.0)
        W[:, j] = np.linalg.solve(Xm.T @ Xm + lam * np.eye(d), Xm.T @ Ym)
    return W


class ChunkPolicy:
    def __init__(self, W: np.ndarray, H: int = H_DEFAULT,
                 use_balance: bool = True):
        self.W = W
        self.H = H
        self.use_balance = use_balance

    def chunk(self, xi: float, target: float) -> np.ndarray:
        return np.clip(features(xi, target, self.use_balance) @ self.W, -1.0, 1.0)


def balance_filter(xi: float, a_bc: float, eps: float = 0.16,
                   s_min: float = S_MIN, s_max: float = S_MAX) -> float:
    """Project BC action so the nominal next capture point stays in S minus eps."""
    a = clip(a_bc, -1.0, 1.0)
    z_des = clip(Z_C + a * Z_LIM, s_min, s_max)
    lo, hi = s_min + eps, s_max - eps
    z_lo = xi - (hi - xi) / (DT * OMEGA)
    z_hi = xi - (lo - xi) / (DT * OMEGA)
    zl, zh = max(z_lo, s_min), min(z_hi, s_max)
    if zl <= zh:
        z = clip(z_des, zl, zh)
    else:
        z = s_max if xi > 0 else s_min
    return clip((z - Z_C) / Z_LIM, -1.0, 1.0)


def safe_prefix(xi: float, chunk: np.ndarray, eps_trunc: float = 0.26) -> int:
    """Number of leading actions whose nominal rollout keeps margin >= eps_trunc."""
    x = xi
    for i, a in enumerate(chunk):
        x = step_sim(x, a)
        if margin(x) < eps_trunc:
            return max(1, i)
    return len(chunk)


def rollout(policy: Optional[ChunkPolicy], xi0: float, target: float,
            steps: int = 60, H: int = H_DEFAULT, use_filter: bool = False,
            use_trunc: bool = False, noise: float = 0.012, eps_safe: float = 0.16,
            eps_trunc: float = 0.26, rng=None, expert: bool = False,
            push_prob: float = 0.8, push_mag: float = 0.28) -> Dict[str, float]:
    xi, t, min_m, fell, replans = xi0, 0, margin(xi0), False, 0
    push_step = -1
    if rng is not None and rng.random() < push_prob:
        push_step = int(rng.integers(3, max(4, steps - 5)))
    while t < steps:
        if expert:
            chunk = np.array([expert_action(xi, target)])
            k, replans = 1, replans + 1
        else:
            chunk = policy.chunk(xi, target)  # type: ignore[union-attr]
            replans += 1
            k = safe_prefix(xi, chunk, eps_trunc) if use_trunc else H
        for i in range(k):
            if use_trunc and i > 0 and margin(xi) < eps_trunc:
                break
            a = chunk[i]
            if use_filter:
                a = balance_filter(xi, a, eps_safe)
            xi = step_sim(xi, a, noise, rng)
            if t == push_step:
                xi += push_mag * (1 if rng.random() < 0.5 else -1)
            t += 1
            m = margin(xi)
            min_m = min(min_m, m)
            if m < 0:
                fell = True
                break
            if t >= steps:
                break
        if fell:
            break
    succ = (not fell) and abs(xi - target) <= 0.07
    return dict(fell=fell, success=succ, min_margin=min_m,
                final_err=abs(xi - target), replans=replans)


def evaluate(policy: Optional[ChunkPolicy], n: int = 400, seed: int = 123,
             start_r: float = 0.35, target_r: float = 0.25,
             steps: int = 60, **kw) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    fails = succ = 0
    mms, errs, reps = [], [], []
    for _ in range(n):
        xi0 = rng.uniform(-start_r, start_r)
        target = rng.uniform(-target_r, target_r)
        r = rollout(policy, xi0, target, steps=steps, rng=rng, **kw)
        fails += int(r["fell"])
        succ += int(r["success"])
        mms.append(r["min_margin"])
        errs.append(r["final_err"])
        reps.append(r["replans"])
    return dict(fall=round(fails / n, 3), succ=round(succ / n, 3),
                margin=round(float(np.mean(mms)), 3),
                err=round(float(np.mean(errs)), 3),
                replans=round(float(np.mean(reps)), 1))


def dagger_policy(use_balance: bool = True, n_base: int = 250,
                  rounds: int = 2, n_ep: int = 120, seed: int = 7,
                  H: int = H_DEFAULT, start_r: float = 0.45,
                  target_r: float = 0.25, eps_mix: float = 0.16) -> ChunkPolicy:
    X, Y = collect_demos(n_ep=n_base, use_balance=use_balance, seed=seed,
                         start_r=start_r, target_r=target_r, H=H)
    pol = ChunkPolicy(fit_ridge_chunk(X, Y), H, use_balance)
    for rd in range(rounds):
        rng = np.random.default_rng(seed + 50 * (rd + 1))
        Xn, Yn = [], []
        for _ in range(n_ep):
            xi = rng.uniform(-start_r, start_r)
            target = rng.uniform(-target_r, target_r)
            for _t in range(0, 40, H):
                Xn.append(features(xi, target, use_balance))
                Yn.append(expert_chunk(xi, target, H))
                chunk = pol.chunk(xi, target)
                for i in range(H):
                    a = balance_filter(xi, chunk[i], eps_mix)
                    xi = step_sim(xi, a, 0.012, rng)
                    if margin(xi) < 0:
                        xi = 0.0
        X = np.vstack([X, np.array(Xn)])
        Y = np.vstack([Y, np.array(Yn)])
        pol = ChunkPolicy(fit_ridge_chunk(X, Y), H, use_balance)
    return pol


# ---------------------------------------------------------------------------
# Affect, latency coupling, and balance-aware FTO material selection
# ---------------------------------------------------------------------------

@dataclass
class Affect:
    label: str = "calm"
    confidence: float = 0.8

    @property
    def margin_boost(self) -> float:
        return {"calm": 0.05, "anxious": 0.18, "excited": 0.08,
                "fatigued": 0.12}[self.label]

    @property
    def speed_cap(self) -> float:
        return {"calm": 1.0, "anxious": 0.55, "excited": 1.1,
                "fatigued": 0.7}[self.label]


def robust_margin(eps_base: float, affect: Affect, latency: float,
                  v_max: float = 0.5) -> float:
    """Inflate safety buffer with affect risk and delay prediction uncertainty."""
    return eps_base + 0.5 * affect.margin_boost + v_max * min(1.0, latency) * 0.25


def latency_adaptive_horizon(latency: float, alpha: float = 1.0,
                             beta: float = 0.2, h_min: int = 1,
                             h_max: int = H_DEFAULT) -> int:
    h_star = (alpha * (1.0 + latency) / beta) ** 0.5
    return int(clip(round(h_star), h_min, h_max))


@dataclass
class Material:
    name: str
    kind: str
    energy: float
    risk: float
    fto: bool
    support_bonus: float
    switch_cost: Dict[str, float] = field(default_factory=dict)

    def switch_to(self, other: Optional["Material"]) -> float:
        if other is None:
            return 0.0
        return self.switch_cost.get(other.name, 0.5) if hasattr(self, "name") \
            else other.switch_cost.get(self.name, 0.5)


@dataclass
class BalanceMaterialSelector:
    library: Dict[str, Material]
    lam_risk: float = 2.0
    lam_switch: float = 0.5
    last: Optional[Material] = None

    def select(self, xi: float, margin_req: float, target: float = 0.0
               ) -> Tuple[Optional[Material], float, List[str]]:
        candidates: List[Tuple[Material, float]] = []
        rejected: List[str] = []
        base_m = margin(xi)
        for m in self.library.values():
            if not m.fto:
                rejected.append(f"{m.name}:FTO")
                continue
            if base_m + m.support_bonus < margin_req:
                rejected.append(f"{m.name}:margin")
                continue
            sw = m.switch_to(self.last)
            cost = (m.energy + self.lam_risk * m.risk * (1.0 - (base_m + m.support_bonus))
                    + self.lam_switch * sw)
            candidates.append((m, cost))
        if not candidates:
            return None, float("inf"), rejected
        best, best_cost = min(candidates, key=lambda x: x[1])
        self.last = best
        return best, best_cost, rejected


# ---------------------------------------------------------------------------
# Synthetic self-check
# ---------------------------------------------------------------------------

def run_selfcheck() -> None:
    rng = np.random.default_rng(0)
    xs, tg, ys = [], [], []
    for _ in range(3000):
        xi = rng.uniform(-0.58, 0.58)
        t = rng.uniform(-0.3, 0.3)
        xs.append(xi)
        tg.append(t)
        ys.append(expert_action(xi, t))
    xs, tg, ys = np.array(xs), np.array(tg), np.array(ys)
    mask = np.abs(ys) < 0.98
    single = {}
    for ub in (True, False):
        X = np.array([features(a, b, ub) for a, b in zip(xs, tg)])
        W = np.linalg.solve(X[mask].T @ X[mask] + 1e-6 * np.eye(X.shape[1]),
                            X[mask].T @ ys[mask])
        pred = np.clip(X @ W, -1.0, 1.0)
        single["bal" if ub else "nobal"] = (round(float(np.mean((pred - ys) ** 2)), 5),
                                            round(float(np.max(np.abs(pred - ys))), 3))
    print("[A] single-step BC fit (mse,max_err):", single)

    H = H_DEFAULT
    X, Y = collect_demos(n_ep=300, use_balance=True, H=H, start_r=0.45)
    pol = ChunkPolicy(fit_ridge_chunk(X, Y), H, True)
    X0, Y0 = collect_demos(n_ep=300, use_balance=False, H=H, start_r=0.45)
    pol0 = ChunkPolicy(fit_ridge_chunk(X0, Y0), H, False)
    pol_d = dagger_policy(use_balance=True, n_base=250, H=H)

    base = dict(push_mag=0.28, eps_safe=0.16, noise=0.012)
    print(f"[B] chunked BC, H={H} (400 disturbed episodes)")
    rows = [
        ("BC nobal H", pol0, dict(H=H)),
        ("BC bal H", pol, dict(H=H)),
        ("BC H=1", pol, dict(H=1)),
        ("BC+filt H", pol, dict(H=H, use_filter=True)),
        ("full (filt+trunc)", pol, dict(H=H, use_filter=True, use_trunc=True,
                                        eps_trunc=0.26)),
        ("full nobal", pol0, dict(H=H, use_filter=True, use_trunc=True,
                                  eps_trunc=0.26)),
        ("dagger full", pol_d, dict(H=H, use_filter=True, use_trunc=True,
                                    eps_trunc=0.26)),
        ("expert", None, dict(expert=True)),
    ]
    for name, p, kw in rows:
        print(f"    {name:18s}", evaluate(p, **{**base, **kw}))

    print("[C] affect margin inflation (full, H=12)")
    calm = evaluate(pol, **{**base, "H": H, "use_filter": True,
                            "use_trunc": True, "eps_trunc": 0.26})
    anxious = evaluate(pol, **{**base, "H": H, "use_filter": True,
                               "use_trunc": True, "eps_trunc": 0.34,
                               "eps_safe": 0.24})
    print("    calm  (eps=0.16)", calm)
    print("    anxious (eps=0.24)", anxious)

    print("[D] latency coupling: H*(L) and robust margin")
    for L in (0.02, 0.80):
        ep = robust_margin(0.12, Affect("anxious", 0.8), L)
        print(f"    L={L:.2f}s -> H_lat={latency_adaptive_horizon(L)}, "
              f"eps_req={ep:.3f}")

    print("[E] balance-aware FTO material selection")
    lib = {
        "wheel": Material("wheel", "locomotion", 0.2, 0.10, True, 0.05),
        "leg": Material("leg", "locomotion", 0.5, 0.20, True, 0.20),
        "magnetic_gripper": Material("magnetic_gripper", "gripper", 0.1, 0.30,
                                     False, 0.30),
    }
    sel = BalanceMaterialSelector(lib)
    xi_state = 0.45                     # margin = 0.15
    for label, req in (("calm/LAN", 0.16), ("anxious/WiFi", 0.26)):
        sel.last = None
        mat, cost, rejected = sel.select(xi_state, req)
        print(f"    {label:14s} req={req:.2f} -> "
              f"selected={mat.name if mat else None} cost={cost:.3f}, "
              f"rejected={rejected}")


if __name__ == "__main__":
    run_selfcheck()
