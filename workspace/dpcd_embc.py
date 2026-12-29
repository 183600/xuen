from __future__ import annotations

"""DP-CD-EMBC: Differentially Private Chunk-level Distillation for EMBC.

Inspiration: privacy protection + model distillation.
Implements:
  1. zCDP privacy accountant with user-level budget and (eps, delta) conversion.
  2. Sensitivity-tiered privacy router (public / DP-query / local-only).
  3. Privacy-aware chunk horizon optimization (queries vs open-loop drift).
  4. Chunk-level teacher-to-student distillation under DP soft labels.
  5. Randomised-response human affect channel with chunk aggregation.
  6. DP federated distillation across robots (clipped + noisy aggregation).
  7. Synthetic self-checks with real numbers.
"""

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# 1. zCDP accountant
# ---------------------------------------------------------------------------

class BudgetExceeded(Exception):
    pass


class zCDPAccountant:
    """Tracks rho-zCDP spend; converts to (eps, delta)-DP by standard bound."""

    def __init__(self, rho_budget: float, delta: float = 1e-5):
        self.rho_budget = float(rho_budget)
        self.rho_spent = 0.0
        self.delta = float(delta)
        self.n_queries = 0

    def remaining(self) -> float:
        return max(0.0, self.rho_budget - self.rho_spent)

    def can_spend(self, rho: float) -> bool:
        return rho <= self.remaining() + 1e-12

    def spend(self, rho: float) -> None:
        if not self.can_spend(rho):
            raise BudgetExceeded(f"rho={rho:.4f} > remaining={self.remaining():.4f}")
        self.rho_spent += float(rho)
        self.n_queries += 1

    def eps(self) -> float:
        rho = self.rho_spent
        if rho <= 0:
            return 0.0
        return rho + 2.0 * math.sqrt(rho * math.log(1.0 / self.delta))

    @staticmethod
    def sigma_for(rho: float, l2_sensitivity: float) -> float:
        """Gaussian mechanism calibration: rho = Delta^2 / (2 sigma^2)."""
        return l2_sensitivity / math.sqrt(2.0 * rho)

    @staticmethod
    def rho_for(sigma: float, l2_sensitivity: float) -> float:
        return (l2_sensitivity ** 2) / (2.0 * sigma ** 2)


# ---------------------------------------------------------------------------
# 2. Sensitivity-tiered privacy router
# ---------------------------------------------------------------------------

@dataclass
class ChunkPrivacyInfo:
    name: str
    sensitivity: float          # 0 = public robot state, 1 = raw human media
    contains_face: bool = False
    contains_voice: bool = False
    contains_affect: bool = False
    contains_instruction: bool = False


class PrivacyRouter:
    """Routes each chunk to CLOUD_KD / FED_DP / LOCAL_ONLY under budget."""

    def __init__(self, accountant: zCDPAccountant, rho_per_query: float = 0.05,
                 s2_threshold: float = 0.7, s1_threshold: float = 0.25):
        self.acc = accountant
        self.rho_per_query = rho_per_query
        self.s2_threshold = s2_threshold
        self.s1_threshold = s1_threshold
        self.trace: List[Dict[str, Any]] = []

    def route(self, info: ChunkPrivacyInfo) -> str:
        if info.sensitivity >= self.s2_threshold or info.contains_face or info.contains_voice:
            mode = "LOCAL_ONLY"
            cost = 0.0
        elif info.sensitivity >= self.s1_threshold:
            cost = self.rho_per_query * (0.5 + info.sensitivity)
            if self.acc.can_spend(cost):
                self.acc.spend(cost)
                mode = "CLOUD_KD"
            else:
                mode = "LOCAL_ONLY"
        else:
            cost = 0.0
            mode = "CLOUD_KD" if self.acc.can_spend(0.0) else "LOCAL_ONLY"
        self.trace.append({"chunk": info.name, "sens": info.sensitivity,
                           "mode": mode, "rho": cost})
        return mode


# ---------------------------------------------------------------------------
# 3. Privacy-aware chunk horizon
# ---------------------------------------------------------------------------

@dataclass
class HorizonDecision:
    H: float
    H_raw: float
    capped: bool
    alpha_eff: float


def privacy_aware_horizon(L: float, sens: float, *,
                          alpha: float = 0.06, beta: float = 0.50,
                          gamma: float = 0.05, lam_p: float = 0.25,
                          task_wait: float = 1.0,
                          affect_speed_cap: float = 1.0,
                          risk: float = 0.0,
                          H_min: float = 0.05, H_max_cap: float = 1.0) -> HorizonDecision:
    """Minimise J(H)=alpha(1+L)/H + beta*H + gamma*L + lam_p*T*sens^2/H.

    Closed-form H* = sqrt((alpha(1+L) + lam_p*T*sens^2)/beta), clamped by
    [H_min, H_max_cap * affect_speed_cap * (1 - 0.5*risk)].
    """
    alpha_eff = alpha * (1.0 + L) + lam_p * task_wait * (sens ** 2)
    H_raw = math.sqrt(alpha_eff / beta)
    H_max = H_max_cap * affect_speed_cap * (1.0 - 0.5 * risk)
    H_max = max(H_min, H_max)
    H = float(np.clip(H_raw, H_min, H_max))
    return HorizonDecision(H=H, H_raw=H_raw, capped=H != H_raw, alpha_eff=alpha_eff)


def privacy_min_horizon(T_ep: float, rho_q: float, rho_budget: float) -> float:
    """Linear zCDP composition requires ceil(T/H)*rho_q <= rho_budget."""
    return T_ep * rho_q / max(1e-12, rho_budget)


def horizon_cost(H: float, L: float, sens: float, *,
                 alpha: float = 0.06, beta: float = 0.50,
                 gamma: float = 0.05, lam_p: float = 0.25,
                 task_wait: float = 1.0) -> float:
    return (alpha * (1.0 + L) / H + beta * H + gamma * L
            + lam_p * task_wait * (sens ** 2) / H)


# ---------------------------------------------------------------------------
# 4. Chunk-level DP distillation teacher -> student
# ---------------------------------------------------------------------------

def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


class ChunkDistiller:
    """Synthetic linear teacher -> linear student with DP-noised soft labels.

    Teacher logits f(x)=W x. Each chunk query returns softmax(f(x)+N(0,sig^2 I)).
    Privacy composition is per human: rho_ahead of N_q chunks costs rho_budget.
    """

    def __init__(self, d: int = 5, k: int = 4, seed: int = 7):
        self.d, self.k = d, k
        self.rng = np.random.default_rng(seed)
        self.W_true = self.rng.normal(0.0, 0.55, size=(k, d))
        self.W_priv = self.rng.normal(0.0, 0.55, size=(k, d))

    def sample(self, n: int, W: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        W = self.W_true if W is None else W
        x = self.rng.normal(0.0, 1.0, size=(n, self.d))
        return x, _softmax(x @ W.T)

    def noisy_teacher_targets(self, x: np.ndarray, sigma: float,
                              W: Optional[np.ndarray] = None) -> np.ndarray:
        W = self.W_true if W is None else W
        logits = x @ W.T
        return _softmax(logits + self.rng.normal(0.0, sigma, size=logits.shape))

    def train_student(self, x: np.ndarray, q: np.ndarray,
                      steps: int = 220, lr: float = 0.6) -> np.ndarray:
        V = np.zeros((self.k, self.d))
        n = max(1, len(x))
        for _ in range(steps):
            p = _softmax(x @ V.T)
            grad = (p - q).T @ x / n
            V -= lr * grad
        return V

    def accuracy(self, V: np.ndarray, W: Optional[np.ndarray] = None,
                 n_test: int = 1200) -> float:
        W = self.W_true if W is None else W
        x, _ = self.sample(n_test, W)
        pred = (x @ V.T).argmax(axis=1)
        target = (x @ W.T).argmax(axis=1)
        return float((pred == target).mean())


def distill_curve(distiller: ChunkDistiller, H_grid: List[float],
                  T_ep: float = 2.0, n_humans: int = 400,
                  rho_budget: float = 0.35, l2_sens: float = 0.8,
                  beta_drift: float = 0.30) -> List[Dict[str, float]]:
    rows = []
    for H in H_grid:
        n_q = max(1, int(round(T_ep / H)))
        rho_q = rho_budget / n_q
        sigma = zCDPAccountant.sigma_for(rho_q, l2_sens)
        n_total = n_humans * n_q
        x, _ = distiller.sample(n_total)
        q_noisy = distiller.noisy_teacher_targets(x, sigma)
        V = distiller.train_student(x, q_noisy)
        acc = distiller.accuracy(V)
        rows.append({
            "H": H, "n_q": n_q, "sigma": sigma,
            "n_samples": n_total, "accuracy": acc,
            "net_score": acc - beta_drift * H,
        })
    return rows


# ---------------------------------------------------------------------------
# 5. Randomised-response affect channel + chunk aggregation
# ---------------------------------------------------------------------------

def randomized_response(labels: np.ndarray, p_true: float, n_classes: int,
                        rng: np.random.Generator) -> np.ndarray:
    """k-ary RR: P(y=x)=p_true, else uniform over other classes."""
    n = len(labels)
    keep = rng.random(n) < p_true
    out = labels.copy()
    wrong = ~keep
    if wrong.any():
        m = int(wrong.sum())
        draws = rng.integers(0, n_classes - 1, size=m)
        out[wrong] = (labels[wrong] + 1 + draws) % n_classes
    return out


def rr_epsilon(p_true: float, n_classes: int) -> float:
    return math.log(p_true * (n_classes - 1) / (1.0 - p_true))


def affect_aggregation_curve(p_true: float = 0.42, n_classes: int = 4,
                             H_grid: Optional[List[float]] = None,
                             n_episodes: int = 4000, seed: int = 11):
    if H_grid is None:
        H_grid = [0.1, 0.3, 0.5, 0.9, 1.5]
    rng = np.random.default_rng(seed)
    eps = rr_epsilon(p_true, n_classes)
    rows = []
    for H in H_grid:
        n = max(1, int(round(H / 0.1)))
        base = rng.integers(0, n_classes, size=n_episodes)
        labels = np.repeat(base[:, None], n, axis=1)
        noisy = randomized_response(labels.ravel(), p_true, n_classes, rng).reshape(labels.shape)
        pred = np.array([np.bincount(row, minlength=n_classes).argmax() for row in noisy])
        acc = float((pred == base).mean())
        rows.append({"H": H, "chunk_len": n, "accuracy": acc, "local_eps": eps})
    return rows


# ---------------------------------------------------------------------------
# 6. DP federated distillation across robots
# ---------------------------------------------------------------------------

def federated_dp_distillation(distiller: ChunkDistiller, *,
                              n_agents: int = 6, n_local: int = 120,
                              rounds: int = 20, rho_round: float = 0.05,
                              clip_norm: float = 0.25, lr: float = 0.5,
                              seed: int = 3):
    rng = np.random.default_rng(seed)
    # Non-IID local teachers: each agent sees a perturbed teacher W_i.
    Ws_local = [distiller.W_true + rng.normal(0.0, 0.35, size=distiller.W_true.shape)
                for _ in range(n_agents)]
    local_data = [distiller.sample(n_local, W) for W in Ws_local]
    V_global = np.zeros_like(distiller.W_true)
    traj = []
    for r in range(rounds):
        updates = []
        for i in range(n_agents):
            x, q = local_data[i]
            V_i = V_global.copy()
            p = _softmax(x @ V_i.T)
            g = (p - q).T @ x / len(x)
            V_i = V_i - lr * g
            delta = V_i - V_global
            nrm = np.linalg.norm(delta)
            if nrm > clip_norm:
                delta = delta * (clip_norm / nrm)
            updates.append(delta)
        mean_update = np.mean(updates, axis=0)
        # sensitivity of the mean to one client's clipped update is clip_norm/n_agents
        sigma = zCDPAccountant.sigma_for(rho_round, clip_norm / n_agents)
        noise = rng.normal(0.0, sigma, size=mean_update.shape)
        V_global = V_global + mean_update + noise
        acc = distiller.accuracy(V_global)
        # privacy accounting for one round: each agent spends rho_round
        traj.append({"round": r + 1, "accuracy": acc, "sigma": sigma})
    acc_priv = traj[-1]["accuracy"]
    eps_total = zCDPAccountant(0.0).eps()
    rho_total = rounds * rho_round
    eps = rho_total + 2.0 * math.sqrt(rho_total * math.log(1.0 / 1e-5))
    # non-private reference (sigma=0)
    V_ref = np.zeros_like(distiller.W_true)
    for _ in range(rounds):
        ups = []
        for i in range(n_agents):
            x, q = local_data[i]
            p = _softmax(x @ V_ref.T)
            g = (p - q).T @ x / len(x)
            d = -lr * g
            nrm = np.linalg.norm(d)
            if nrm > clip_norm:
                d = d * (clip_norm / nrm)
            ups.append(d)
        V_ref = V_ref + np.mean(ups, axis=0)
    acc_ref = distiller.accuracy(V_ref)
    return {"trajectory": traj, "acc_priv": acc_priv, "acc_ref": acc_ref,
            "rho_total": rho_total, "eps_total": eps,
            "final_sigma": traj[-1]["sigma"]}


# ---------------------------------------------------------------------------
# 7. Self-check / demo
# ---------------------------------------------------------------------------

def demo() -> None:
    print("=" * 76)
    print("[1] zCDP accountant: rho -> (eps, delta=1e-5) and per-query sigma")
    for rho in (0.05, 0.2, 0.5, 1.0):
        acc = zCDPAccountant(rho)
        acc.spend(rho)
        sig = zCDPAccountant.sigma_for(rho, l2_sensitivity=1.0)
        print(f"  rho={rho:>5.2f}  eps={acc.eps():>7.3f}  sigma(Delta=1)={sig:>6.3f}")
    acc = zCDPAccountant(0.20)
    for q in range(5):
        try:
            acc.spend(0.06)
        except BudgetExceeded as e:
            print(f"  budget stop at query {q}: {e}")
            break
    print(f"  spent={acc.rho_spent:.3f} remaining={acc.remaining():.3f} queries={acc.n_queries}")

    print("=" * 76)
    print("[2] Privacy-aware horizon: high latency/sensitivity lengthen chunk")
    for L in (0.02, 0.20, 0.80):
        for sens in (0.0, 0.5, 1.0):
            d = privacy_aware_horizon(L, sens)
            print(f"  L={L:>4.2f} sens={sens:>3.1f} -> H*={d.H:>5.3f} "
                  f"(raw={d.H_raw:>5.3f} capped={d.capped})")
    print("  privacy-induced minimum horizon (T=2.0s, rho_q=0.05, H_max_safe=0.50):")
    for rb in (0.50, 0.20, 0.10):
        hmin = privacy_min_horizon(2.0, 0.05, rb)
        print(f"    rho_budget={rb:>4.2f} -> H_min_priv={hmin:>5.3f} "
              f"feasible={hmin <= 0.50}")
    print("  compare fixed H=0.20 cost:")
    for L, sens in ((0.02, 0.0), (0.80, 0.0), (0.80, 0.9)):
        d = privacy_aware_horizon(L, sens)
        c_star = horizon_cost(d.H, L, sens)
        c_fix = horizon_cost(0.20, L, sens)
        print(f"    L={L:>4.2f} sens={sens:>3.1f}  J(H*)={c_star:>6.3f}  J(0.20)={c_fix:>6.3f}")

    print("=" * 76)
    print("[3] Sensitivity router: face/voice local-only, affect DP-query, budget-aware")
    acc = zCDPAccountant(0.12)
    router = PrivacyRouter(acc, rho_per_query=0.05)
    infos = [
        ChunkPrivacyInfo("approach_nav", 0.05),
        ChunkPrivacyInfo("grasp", 0.20),
        ChunkPrivacyInfo("affect_ask", 0.55, contains_affect=True),
        ChunkPrivacyInfo("face_capture", 0.95, contains_face=True),
        ChunkPrivacyInfo("voice_command", 0.90, contains_voice=True),
        ChunkPrivacyInfo("handoff", 0.60, contains_affect=True),
        ChunkPrivacyInfo("place", 0.30, contains_instruction=True),
        ChunkPrivacyInfo("carry", 0.10),
    ]
    for info in infos:
        mode = router.route(info)
        print(f"  {info.name:<16s} sens={info.sensitivity:.2f} -> {mode}")
    print(f"  rho_spent={acc.rho_spent:.3f}/{acc.rho_budget:.3f} eps={acc.eps():.3f}")

    print("=" * 76)
    print("[4] Chunk-level DP distillation vs chunk length (fixed human rho=0.35)")
    dist = ChunkDistiller(seed=7)
    rows = distill_curve(dist, [0.1, 0.2, 0.4, 0.8, 1.6])
    print(f"  {'H':>5}{'n_q':>5}{'sigma':>8}{'n':>6}{'acc':>7}{'net':>7}")
    for r in rows:
        print(f"  {r['H']:>5.2f}{r['n_q']:>5d}{r['sigma']:>8.3f}"
              f"{int(r['n_samples']):>6d}{r['accuracy']:>7.3f}{r['net_score']:>7.3f}")
    best = max(rows, key=lambda r: r["net_score"])
    print(f"  best net_score at H={best['H']:.2f} (acc={best['accuracy']:.3f})")

    print("=" * 76)
    print("[5] Affect randomized response + chunk aggregation")
    rows = affect_aggregation_curve()
    for r in rows:
        print(f"  H={r['H']:>4.2f} (n={r['chunk_len']:>2d})  "
              f"local_eps={r['local_eps']:.2f}  agg_acc={r['accuracy']:.3f}")

    print("=" * 76)
    print("[6] DP federated distillation across 6 non-IID robots")
    fed = federated_dp_distillation(ChunkDistiller(seed=5))
    print(f"  non-private acc={fed['acc_ref']:.3f}  DP acc={fed['acc_priv']:.3f}  "
          f"rho={fed['rho_total']:.2f} eps={fed['eps_total']:.2f} "
          f"sigma={fed['final_sigma']:.3f}")
    print("  trajectory:", [round(t["accuracy"], 3) for t in fed["trajectory"][::5]])
    print("=" * 76)


if __name__ == "__main__":
    demo()
