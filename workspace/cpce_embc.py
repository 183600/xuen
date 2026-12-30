"""CoPose-EMBC: user co-creation + pose-uncertainty-aware chunked controller.

Synthetic self-check / comparative experiment for the idea section of this round.
Only numpy is required.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

K = 4                 # discrete symmetry / affordance modes of an object pose
TAU = 0.25            # angular grasp tolerance (rad)
SIGMA_TRUE2 = 0.18 ** 2
SIGMA_VIEW2 = 0.10 ** 2
RHO_VIEW = 0.88
R_AGGR = 1.0
R_COMPLIANT = 0.80
P_SAFETY = 0.80
C_SAFETY = 4.0
CHUNKS_PER_EPISODE = 3


def softmax(x: np.ndarray) -> np.ndarray:
    z = x - np.max(x)
    e = np.exp(z)
    return e / np.sum(e)


def cont_prob(sigma2: float) -> float:
    return math.erf(TAU / math.sqrt(2.0 * sigma2))


def _view_pred() -> np.ndarray:
    pred = np.full((K, K), (1.0 - RHO_VIEW) / (K - 1))
    for m in range(K):
        pred[m, m] = RHO_VIEW
    return pred  # pred[y, m] = P(y | m)


VIEW_PRED = _view_pred()


@dataclass
class Belief:
    logits: np.ndarray
    sigma2: float

    def weights(self) -> np.ndarray:
        return softmax(self.logits)

    def copy(self) -> "Belief":
        return Belief(self.logits.copy(), self.sigma2)

    def map_mode(self) -> int:
        return int(np.argmax(self.logits))

    def entropy(self) -> float:
        w = self.weights()
        return float(-np.sum(w * np.log(w + 1e-12)))

    def update_mode(self, lik: np.ndarray) -> None:
        self.logits = self.logits + np.log(np.asarray(lik) + 1e-12)


@dataclass
class UserModel:
    """Bayesian posterior over (user reliability rho, systematic mode bias)."""
    mode: str = "bayes"            # "bayes" | "fixed"
    fixed_rho: float = 0.8
    fixed_bias: int = 0
    rho_grid: np.ndarray = field(default_factory=lambda: np.linspace(0.05, 0.95, 10))
    bias_grid: np.ndarray = field(default_factory=lambda: np.arange(K))
    post: Optional[np.ndarray] = None

    def __post_init__(self) -> None:
        if self.post is None:
            self.post = np.ones((len(self.rho_grid), len(self.bias_grid)))
            self.post /= self.post.sum()

    def _p(self, u: int, m: int, rho: float, bias: int) -> float:
        if (u - m) % K == bias:
            return rho
        return (1.0 - rho) / (K - 1)

    def predictive(self) -> np.ndarray:
        """pred[u, m] = P(user response u | true mode m)."""
        if self.mode == "fixed":
            pred = np.full((K, K), (1.0 - self.fixed_rho) / (K - 1))
            for m in range(K):
                pred[(m + self.fixed_bias) % K, m] = self.fixed_rho
            return pred
        pred = np.zeros((K, K))
        for ri, rho in enumerate(self.rho_grid):
            for bi, bias in enumerate(self.bias_grid):
                p = self.post[ri, bi]
                if p < 1e-15:
                    continue
                for m in range(K):
                    for u in range(K):
                        pred[u, m] += p * self._p(u, m, float(rho), int(bias))
        return pred

    def update_with_answer(self, prior_w: np.ndarray, u: int) -> None:
        if self.mode == "fixed":
            return
        for ri, rho in enumerate(self.rho_grid):
            for bi, bias in enumerate(self.bias_grid):
                lik = sum(prior_w[m] * self._p(u, m, float(rho), int(bias))
                          for m in range(K))
                self.post[ri, bi] *= lik
        s = self.post.sum()
        if s > 0:
            self.post /= s

    def update_with_truth(self, u: int, m_true: int) -> None:
        if self.mode == "fixed":
            return
        for ri, rho in enumerate(self.rho_grid):
            for bi, bias in enumerate(self.bias_grid):
                self.post[ri, bi] *= self._p(u, m_true, float(rho), int(bias))
        s = self.post.sum()
        if s > 0:
            self.post /= s

    def rho_hat(self) -> float:
        if self.mode == "fixed":
            return self.fixed_rho
        marg = self.post.sum(axis=1)
        return float(np.sum(marg * self.rho_grid))

    def bias_hat(self) -> int:
        if self.mode == "fixed":
            return self.fixed_bias
        marg = self.post.sum(axis=0)
        return int(self.bias_grid[int(np.argmax(marg))])


@dataclass
class TrueUser:
    rho: float
    bias: int

    def respond(self, m_true: int, rng: np.random.Generator) -> int:
        correct = (m_true + self.bias) % K
        if rng.random() < self.rho:
            return int(correct)
        choices = [u for u in range(K) if u != correct]
        return int(rng.choice(choices))


@dataclass
class Latency:
    name: str
    c_ask: float
    c_view: float
    ask_avail: float
    view_avail: float


LAN = Latency("LAN", c_ask=0.08, c_view=0.06, ask_avail=1.0, view_avail=1.0)
CONGESTED = Latency("Congested", c_ask=0.22, c_view=0.14,
                    ask_avail=0.60, view_avail=0.85)


def act_choice(b: Belief) -> Tuple[float, int, bool]:
    """Best non-information action: aggressive or compliant grasp material."""
    w = b.weights()
    pc = cont_prob(b.sigma2)
    best = (-1e9, 0, False)
    for m in range(K):
        aggr = w[m] * pc * R_AGGR - (1.0 - w[m]) * P_SAFETY * C_SAFETY
        comp = w[m] * pc * R_COMPLIANT
        if aggr > best[0]:
            best = (float(aggr), m, True)
        if comp > best[0]:
            best = (float(comp), m, False)
    return best


def expected_value_of_ask(b: Belief, um: UserModel) -> float:
    w = b.weights()
    pred = um.predictive()
    p_u = pred @ w
    ev = 0.0
    for u in range(K):
        if p_u[u] < 1e-12:
            continue
        b2 = b.copy()
        b2.update_mode(pred[u, :])
        ev += p_u[u] * act_choice(b2)[0]
    return float(ev)


def expected_value_of_view(b: Belief) -> float:
    w = b.weights()
    p_y = VIEW_PRED @ w
    sigma2_new = 1.0 / (1.0 / b.sigma2 + 1.0 / SIGMA_VIEW2)
    ev = 0.0
    for y in range(K):
        if p_y[y] < 1e-12:
            continue
        b2 = b.copy()
        b2.sigma2 = sigma2_new
        b2.update_mode(VIEW_PRED[y, :])
        ev += p_y[y] * act_choice(b2)[0]
    return float(ev)


class Policy:
    name = "base"

    def __init__(self, um: Optional[UserModel] = None):
        self.um = um

    def choose(self, b: Belief, lat: Latency, ask_ok: bool, view_ok: bool,
               rng: np.random.Generator):
        raise NotImplementedError

    def on_ask(self, b: Belief, u: int) -> None:
        if self.um is None:
            return
        prior_w = b.weights()
        pred = self.um.predictive()
        self.um.update_with_answer(prior_w, u)
        b.update_mode(pred[u, :])

    def on_view(self, b: Belief, y: int) -> None:
        b.sigma2 = 1.0 / (1.0 / b.sigma2 + 1.0 / SIGMA_VIEW2)
        b.update_mode(VIEW_PRED[y, :])

    def on_truth(self, u: int, m_true: int) -> None:
        if self.um is not None:
            self.um.update_with_truth(u, m_true)


class PointGreedy(Policy):
    name = "B1_point_greedy"

    def __init__(self):
        super().__init__(None)

    def choose(self, b, lat, ask_ok, view_ok, rng):
        return ("act", b.map_mode(), True)


class AlwaysAsk(Policy):
    name = "B2_always_ask"

    def __init__(self):
        super().__init__(UserModel(mode="fixed", fixed_rho=0.99, fixed_bias=0))

    def choose(self, b, lat, ask_ok, view_ok, rng):
        if ask_ok:
            return ("ask", None, None)
        return ("act", *act_choice(b)[1:])


class FixedThreshold(Policy):
    name = "B3_fixed_threshold"

    def __init__(self):
        super().__init__(UserModel(mode="fixed", fixed_rho=0.80, fixed_bias=0))

    def choose(self, b, lat, ask_ok, view_ok, rng):
        uncertain = (float(np.max(b.weights())) < 0.90
                     or cont_prob(b.sigma2) < 0.80)
        if uncertain and ask_ok:
            return ("ask", None, None)
        return ("act", *act_choice(b)[1:])


class ViewOnly(Policy):
    name = "B4_view_only"

    def __init__(self):
        super().__init__(None)

    def choose(self, b, lat, ask_ok, view_ok, rng):
        uncertain = (float(np.max(b.weights())) < 0.90
                     or cont_prob(b.sigma2) < 0.80)
        if uncertain and view_ok:
            return ("view", None, None)
        return ("act", *act_choice(b)[1:])


class CoPoseEMBC(Policy):
    name = "B5_CoPose_EMBC"

    def __init__(self):
        super().__init__(UserModel(mode="bayes"))

    def choose(self, b, lat, ask_ok, view_ok, rng):
        v_act, mode, aggr = act_choice(b)
        best_kind, best_score = "act", v_act
        if ask_ok and self.um is not None:
            s_ask = expected_value_of_ask(b, self.um) - lat.c_ask
            if s_ask > best_score + 1e-9:
                best_kind, best_score = "ask", s_ask
        if view_ok:
            s_view = expected_value_of_view(b) - lat.c_view
            if s_view > best_score + 1e-9:
                best_kind, best_score = "view", s_view
        if best_kind == "ask":
            return ("ask", None, None)
        if best_kind == "view":
            return ("view", None, None)
        return ("act", mode, aggr)


def make_policies() -> List[Policy]:
    return [PointGreedy(), AlwaysAsk(), FixedThreshold(), ViewOnly(), CoPoseEMBC()]


def run_episode(policy: Policy, user: TrueUser, lat: Latency,
                rng: np.random.Generator) -> Dict[str, float]:
    all_ok = True
    safety = 0
    asks = 0
    views = 0
    utility = 0.0
    for _ in range(CHUNKS_PER_EPISODE):
        m_true = int(rng.integers(K))
        clarity = rng.uniform(0.2, 2.5)
        logits = clarity * np.eye(K)[m_true] + rng.normal(0.0, 0.8, K)
        b = Belief(logits=logits, sigma2=SIGMA_TRUE2)
        ask_ok = bool(rng.random() < lat.ask_avail)
        view_ok = bool(rng.random() < lat.view_avail)
        pending_ask: Optional[int] = None
        chunk_ok = False
        for _step in range(4):
            kind, mode, aggr = policy.choose(b, lat, ask_ok, view_ok, rng)
            if kind == "ask":
                ask_ok = False
                u = user.respond(m_true, rng)
                policy.on_ask(b, u)
                pending_ask = u
                asks += 1
                utility -= lat.c_ask
                continue
            if kind == "view":
                view_ok = False
                p_y = VIEW_PRED @ b.weights()
                y = int(rng.choice(K, p=p_y))
                policy.on_view(b, y)
                views += 1
                utility -= lat.c_view
                continue
            # act
            pc = cont_prob(b.sigma2)
            if mode == m_true and rng.random() < pc:
                chunk_ok = True
                utility += R_AGGR if aggr else R_COMPLIANT
                if pending_ask is not None:
                    policy.on_truth(pending_ask, m_true)
            else:
                if mode != m_true and aggr and rng.random() < P_SAFETY:
                    safety += 1
                    utility -= C_SAFETY
            break
        if not chunk_ok:
            all_ok = False
    return {
        "task_success": float(all_ok and safety == 0),
        "safety": float(safety),
        "asks": float(asks),
        "views": float(views),
        "utility": float(utility),
    }


USER_TYPES: Dict[str, TrueUser] = {
    "reliable": TrueUser(rho=0.90, bias=0),
    "noisy": TrueUser(rho=0.55, bias=0),
    "biased": TrueUser(rho=0.85, bias=1),
    "adversarial": TrueUser(rho=0.25, bias=2),
}


def run_grid(n_episodes: int = 300, seeds: Tuple[int, ...] = (0, 1, 2, 3, 4)):
    out: Dict[str, Dict[str, Dict[str, List[float]]]] = {}
    for lat in (LAN, CONGESTED):
        for ut_name, ut in USER_TYPES.items():
            agg: Dict[str, Dict[str, List[float]]] = {}
            for seed in seeds:
                rng = np.random.default_rng(1000 + seed)
                for pol in make_policies():
                    metrics = []
                    for _ in range(n_episodes):
                        metrics.append(run_episode(pol, ut, lat, rng))
                    slot = agg.setdefault(pol.name, {k: [] for k in metrics[0]})
                    for k in slot:
                        slot[k].append(float(np.mean([m[k] for m in metrics])))
                    if isinstance(pol, CoPoseEMBC):
                        slot.setdefault("rho_hat", []).append(pol.um.rho_hat())
                        slot.setdefault("bias_hat", []).append(float(pol.um.bias_hat()))
            out.setdefault(lat.name, {})[ut_name] = agg
    return out


def run_self_check():
    print("=" * 78)
    print("[Self-check 1] Pose-uncertainty propagation to joint space")
    rng = np.random.default_rng(7)
    J = rng.normal(size=(6, 7))
    Sigma_x = np.diag([0.02, 0.02, 0.01, 0.03, 0.03, 0.04])
    J_pinv = np.linalg.pinv(J)
    Sigma_q = J_pinv @ Sigma_x @ J_pinv.T
    print(f"  tr(Sigma_x)={np.trace(Sigma_x):.4f}, tr(Sigma_q)={np.trace(Sigma_q):.4f}")
    print(f"  pose-aware margin: base=0.60, sigma_pose=0.18 -> "
          f"{0.60 - 1.0 * 0.18:.3f}")
    print("=" * 78)
    print("[Self-check 2] Co-creation trust/bias recovery (reliable vs biased)")
    for name, ut in USER_TYPES.items():
        um = UserModel(mode="bayes")
        rng2 = np.random.default_rng(11)
        for _ in range(80):
            m = int(rng2.integers(K))
            b = Belief(0.5 * np.eye(K)[m] + rng2.normal(0, 0.8, K), SIGMA_TRUE2)
            u = ut.respond(m, rng2)
            prior_w = b.weights()
            pred = um.predictive()
            um.update_with_answer(prior_w, u)
            b.update_mode(pred[u, :])
            b.update_mode(VIEW_PRED[u, :]) if False else None
            um.update_with_truth(u, m)
        print(f"  true=({ut.rho:.2f}, bias={ut.bias}) | "
              f"learned=({um.rho_hat():.2f}, bias={um.bias_hat()})")
    print("=" * 78)


def _mean_ci(vals: List[float]) -> Tuple[float, float]:
    a = np.asarray(vals, dtype=float)
    return float(a.mean()), float(1.96 * a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 1 else 0.0


def report(results):
    for lat_name in ("LAN", "Congested"):
        print("=" * 78)
        print(f"[Latency = {lat_name}]  (5 seeds x 300 episodes, mean)")
        hdr = (f"{'user':<12s}{'policy':<20s}{'task_succ':>10s}"
               f"{'safety':>8s}{'asks':>7s}{'views':>7s}{'utility':>9s}")
        print(hdr)
        print("-" * len(hdr))
        for ut_name in ("reliable", "noisy", "biased", "adversarial"):
            agg = results[lat_name][ut_name]
            for pol_name, slot in agg.items():
                ms, cs = _mean_ci(slot["task_success"])
                print(f"{ut_name:<12s}{pol_name:<20s}{ms:>10.3f}"
                      f"{np.mean(slot['safety']):>8.3f}"
                      f"{np.mean(slot['asks']):>7.2f}"
                      f"{np.mean(slot['views']):>7.2f}"
                      f"{np.mean(slot['utility']):>9.3f}")
            print()
    print("=" * 78)
    print("[CoPose-EMBC learned user models, LAN]")
    for ut_name, ut in USER_TYPES.items():
        agg = results["LAN"][ut_name]["B5_CoPose_EMBC"]
        if "rho_hat" in agg:
            print(f"  true=({ut.rho:.2f}, bias={ut.bias}) -> "
                  f"rho_hat={np.mean(agg['rho_hat']):.2f}, "
                  f"bias_hat={np.mean(agg['bias_hat']):.1f}")


if __name__ == "__main__":
    run_self_check()
    print("[Main] Running synthetic comparative grid ...")
    res = run_grid(n_episodes=300, seeds=(0, 1, 2, 3, 4))
    report(res)
