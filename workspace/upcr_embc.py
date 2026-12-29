from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import math
import numpy as np
from scipy.spatial import cKDTree


# ==================== 0. Geometry ====================

def rotz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def kabsch(A: np.ndarray, B: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    ca, cb = A.mean(0), B.mean(0)
    H = (A - ca).T @ (B - cb)
    U, _, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1.0
        R = Vt.T @ U.T
    t = cb - R @ ca
    return R, t


def clamp_rot(R_init: np.ndarray, R: np.ndarray, max_ang: float) -> np.ndarray:
    dR = R_init.T @ R
    ang = math.acos(float(np.clip((np.trace(dR) - 1.0) / 2.0, -1.0, 1.0)))
    if ang <= max_ang or ang < 1e-9:
        return R
    axis = np.array([dR[2, 1] - dR[1, 2],
                     dR[0, 2] - dR[2, 0],
                     dR[1, 0] - dR[0, 1]]) / (2.0 * math.sin(ang))
    a = max_ang
    K = np.array([[0.0, -axis[2], axis[1]],
                  [axis[2], 0.0, -axis[0]],
                  [-axis[1], axis[0], 0.0]])
    dRc = np.eye(3) + math.sin(a) * K + (1.0 - math.cos(a)) * (K @ K)
    return R_init @ dRc


def symmetric_body(rng: np.random.Generator, n: int) -> np.ndarray:
    th = rng.uniform(0.0, 2.0 * math.pi, n)
    z = rng.uniform(-0.055, 0.055, n)
    return np.c_[0.05 * np.cos(th), 0.05 * np.sin(th), z]


def handle_points(rng: np.random.Generator, n: int) -> np.ndarray:
    phi = rng.uniform(-0.9, 0.9, n)
    return np.c_[
        0.052 + 0.022 * np.cos(phi),
        0.004 * rng.normal(size=n),
        0.035 * np.sin(phi),
    ]


def make_clouds(seed: int, yaw_true: float, visibility: float,
                n_body: int = 260, n_handle: int = 52) -> Tuple[np.ndarray, np.ndarray]:
    rng_src = np.random.default_rng(seed)
    src = np.vstack([symmetric_body(rng_src, n_body), handle_points(rng_src, n_handle)])
    rng_obs = np.random.default_rng(seed + 10_000)
    body = symmetric_body(rng_obs, n_body)
    n_vis = int(round(n_handle * visibility))
    h = handle_points(rng_obs, n_vis) if n_vis > 0 else np.zeros((0, 3))
    pts = np.vstack([body, h])
    R_true = rotz(yaw_true)
    t_true = np.array([0.010, -0.020, 0.005])
    dst = (R_true @ pts.T).T + t_true + 0.002 * rng_obs.normal(size=pts.shape)
    return src, dst


@dataclass
class RegistrationResult:
    R: np.ndarray
    t: np.ndarray
    residual: float
    u_pos: float
    u_yaw: float
    yaw_init: float


def register_hypothesis(src: np.ndarray, dst: np.ndarray, yaw_init: float,
                        max_rot: float = 0.50, iters: int = 10,
                        trim: float = 0.90) -> RegistrationResult:
    R = rotz(yaw_init)
    t = np.zeros(3)
    R_init = R.copy()
    for _ in range(iters):
        X = (R @ src.T).T + t
        d, idx = cKDTree(X).query(dst)
        thr = np.quantile(d, trim)
        keep = d <= thr
        if int(keep.sum()) < 10:
            break
        R_new, _ = kabsch(src[idx[keep]], dst[keep])
        R_new = clamp_rot(R_init, R_new, max_rot)
        t_new = dst[keep].mean(0) - R_new @ src[idx[keep]].mean(0)
        R, t = R_new, t_new
    X = (R @ src.T).T + t
    d = cKDTree(X).query(dst)[0]
    thr = np.quantile(d, trim)
    robust = np.minimum(d, thr)
    residual = float(np.mean(robust ** 2))
    n_eff = max(1, int((d <= thr).sum()))
    sigma2 = max(residual, 1e-12)
    cov_t_trace = 3.0 * sigma2 / n_eff
    center = src.mean(0)
    radius2 = float(np.sum(np.sum((src - center) ** 2, axis=1)))
    var_yaw = sigma2 / max(radius2, 1e-9)
    return RegistrationResult(R=R, t=t, residual=residual,
                              u_pos=math.sqrt(cov_t_trace),
                              u_yaw=math.sqrt(var_yaw),
                              yaw_init=yaw_init)


# ==================== 1. User profile posterior ====================

@dataclass
class UserPersona:
    side_pref: int
    risk: float
    response_delay: float


@dataclass
class ProfilePosterior:
    p_side_plus: float = 0.5
    risk_alpha: float = 2.0
    risk_beta: float = 2.0
    response_ema: float = 1.2
    n_updates: int = 0

    @property
    def p_side(self) -> Dict[int, float]:
        p = float(np.clip(self.p_side_plus, 1e-6, 1.0 - 1e-6))
        return {1: p, -1: 1.0 - p}

    @property
    def side_entropy(self) -> float:
        p = self.p_side_plus
        if p <= 0.0 or p >= 1.0:
            return 0.0
        return float(-(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p)))

    @property
    def risk_mean(self) -> float:
        return self.risk_alpha / (self.risk_alpha + self.risk_beta)

    @property
    def risk_std(self) -> float:
        a, b = self.risk_alpha, self.risk_beta
        return math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1.0)))

    def update_side(self, observed_side: int, reliability: float = 0.85) -> None:
        q = reliability if observed_side > 0 else 1.0 - reliability
        prior = float(np.clip(self.p_side_plus, 1e-6, 1.0 - 1e-6))
        num = q * prior
        den = num + (1.0 - q) * (1.0 - prior)
        self.p_side_plus = float(np.clip(num / max(den, 1e-12), 1e-6, 1.0 - 1e-6))
        self.n_updates += 1

    def update_risk(self, evidence_one: float) -> None:
        self.risk_alpha += float(evidence_one)
        self.risk_beta += 1.0 - float(evidence_one)

    def embed(self, u_reg: float) -> np.ndarray:
        p = self.p_side_plus
        logit = math.log(p / (1.0 - p))
        return np.array([
            self.risk_mean,
            self.risk_std,
            math.tanh(logit),
            self.response_ema / 3.0,
            1.0 - self.side_entropy,
            u_reg,
        ])

    def sample_observation(self, observed_side: int) -> int:
        return observed_side if observed_side > 0 else -1


def make_persona(rng: np.random.Generator) -> UserPersona:
    return UserPersona(
        side_pref=int(rng.choice([-1, 1])),
        risk=float(rng.uniform(0.15, 0.90)),
        response_delay=float(rng.uniform(0.4, 1.8)),
    )


# ==================== 2. Coupled registration-profile inference ====================

@dataclass
class RegistrationObservation:
    true_side: int
    visibility: float
    res_plus: float
    res_minus: float
    loglik_plus: float
    loglik_minus: float
    u_geom: float
    entropy_geo: float


LIKELIHOOD_TEMP = 1.5e-5


def observe_registration(seed: int, true_side: int, visibility: float) -> RegistrationObservation:
    yaw_true = 0.0 if true_side > 0 else math.pi
    src, dst = make_clouds(seed=seed, yaw_true=yaw_true, visibility=visibility)
    rp = register_hypothesis(src, dst, 0.0)
    rm = register_hypothesis(src, dst, math.pi)
    logits = np.array([-rp.residual, -rm.residual]) / LIKELIHOOD_TEMP
    logits -= logits.max()
    lik = np.exp(logits)
    lik /= lik.sum()
    lp, lm = float(lik[0]), float(lik[1])
    ent = 0.0
    for q in (lp, lm):
        if 1e-12 < q < 1.0 - 1e-12:
            ent -= q * math.log2(q)
    best = rp if rp.residual <= rm.residual else rm
    u_pose = 0.5 * min(1.0, best.u_pos / 0.005) + 0.5 * min(1.0, best.u_yaw / 0.050)
    u_geom = float(np.clip(0.6 * u_pose + 0.4 * (ent / math.log2(2.0)), 0.0, 1.0))
    return RegistrationObservation(
        true_side=true_side,
        visibility=visibility,
        res_plus=rp.residual,
        res_minus=rm.residual,
        loglik_plus=math.log(max(lp, 1e-12)),
        loglik_minus=math.log(max(lm, 1e-12)),
        u_geom=u_geom,
        entropy_geo=ent,
    )


def fused_posterior(obs: RegistrationObservation, profile: ProfilePosterior | None) -> Tuple[float, float]:
    lp = obs.loglik_plus
    lm = obs.loglik_minus
    if profile is not None:
        pp = profile.p_side[1]
        pm = profile.p_side[-1]
        lp += math.log(max(pp, 1e-9))
        lm += math.log(max(pm, 1e-9))
    m = max(lp, lm)
    a, b = math.exp(lp - m), math.exp(lm - m)
    p_plus = a / (a + b)
    return float(p_plus), float(1.0 - p_plus)


# ==================== 3. Active perception / ask decision ====================

@dataclass
class ActionDecision:
    kind: str
    utility: float
    p_plus: float
    expected_time: float


def decide_action(p_plus: float, profile: ProfilePosterior, u_reg: float,
                  response_delay_est: float, deadline: float = 2.6,
                  cost_time: float = 0.50) -> ActionDecision:
    p_max = max(p_plus, 1.0 - p_plus)
    risk = profile.risk_mean
    fail_penalty = 1.2 + 1.5 * risk
    exec_u = p_max - (1.0 - p_max) * fail_penalty - 0.05

    time_view = 0.35
    view_u = 0.90 - 0.10 * fail_penalty - cost_time * time_view - 0.05

    ask_time = response_delay_est + 0.15
    burden = 0.12 + 0.08 * (1.0 - risk)
    ask_feasible = ask_time <= deadline
    ask_u = (0.95 - 0.05 * fail_penalty - cost_time * ask_time - burden) if ask_feasible else -1e9

    opts = [
        ActionDecision("EXECUTE", exec_u, p_plus, 0.10),
        ActionDecision("INSPECT", view_u, p_plus, time_view),
        ActionDecision("ASK", ask_u, p_plus, ask_time),
    ]
    best = max(opts, key=lambda a: a.utility)
    if u_reg < 0.15 and p_max > 0.8:
        best = opts[0]
    return best


# ==================== 4. Material selection under registration uncertainty ====================

@dataclass
class Material:
    name: str
    energy: float
    risk: float
    margin: float
    fto: bool


DEFAULT_MATERIALS = [
    Material("soft_gripper", energy=0.500, risk=0.15, margin=0.85, fto=True),
    Material("hard_gripper", energy=0.350, risk=0.35, margin=0.68, fto=True),
    Material("magnetic_gripper", energy=0.250, risk=0.30, margin=0.95, fto=False),
]


def select_material(profile: ProfilePosterior, u_reg: float,
                    materials: List[Material] | None = None) -> Tuple[str, float, float]:
    materials = materials or DEFAULT_MATERIALS
    req = 0.30 + 0.25 * profile.risk_mean + 0.10 * profile.risk_std
    feasible = []
    for m in materials:
        if not m.fto:
            continue
        eff_margin = m.margin - 0.35 * u_reg
        if eff_margin >= req:
            cost = m.energy + 0.5 * m.risk
            feasible.append((cost, m.name, eff_margin))
    if not feasible:
        return "HOLD", float("inf"), req
    feasible.sort()
    return feasible[0][1], float(feasible[0][0]), req


# ==================== 5. Episode simulation ====================

@dataclass
class PolicyConfig:
    name: str
    use_profile_prior: bool = False
    update_profile: bool = False
    active: bool = False
    initial_prior_plus: float = 0.5
    static_prior_plus: float | None = None
    update_risk: bool = False


POLICIES = [
    PolicyConfig("B1_geometry_only"),
    PolicyConfig("B2_population_prior", use_profile_prior=True, initial_prior_plus=0.65),
    PolicyConfig("B3_static_profile", use_profile_prior=True, static_prior_plus=0.70),
    PolicyConfig("B4_online_no_active", use_profile_prior=True, update_profile=True, update_risk=True),
    PolicyConfig("B5_full_active", use_profile_prior=True, update_profile=True, active=True, update_risk=True),
]


def run_benchmark(n_users: int = 12, n_episodes: int = 8, seeds: Tuple[int, ...] = (0, 1, 2)) -> Dict[str, dict]:
    all_metrics: Dict[str, dict] = {}
    for policy in POLICIES:
        succ_all, succ_amb, wrong_side, query_count = [], [], [], []
        times, briers, final_posts = [], [], []
        for seed_base in seeds:
            rng = np.random.default_rng(seed_base)
            for ui in range(n_users):
                persona = make_persona(rng)
                post = ProfilePosterior(p_side_plus=policy.initial_prior_plus)
                if policy.static_prior_plus is not None:
                    stated = persona.side_pref if rng.random() < 0.75 else -persona.side_pref
                    post.p_side_plus = policy.static_prior_plus if stated > 0 else 1.0 - policy.static_prior_plus
                if not policy.update_risk:
                    post.risk_alpha = post.risk_beta = 2.0
                for ep in range(n_episodes):
                    true_obj_side = persona.side_pref if rng.random() < 0.85 else -persona.side_pref
                    vis = float(rng.uniform(0.0, 0.12)) if rng.random() < 0.60 else float(rng.uniform(0.85, 1.0))
                    obs_seed = seed_base * 1_000_000 + ui * 1000 + ep
                    obs = observe_registration(obs_seed, true_obj_side, vis)
                    if policy.use_profile_prior:
                        p_plus, p_minus = fused_posterior(obs, post)
                    else:
                        p_plus, p_minus = fused_posterior(obs, None)
                    p_max = max(p_plus, p_minus)
                    prof_for_gate = post if policy.use_profile_prior else ProfilePosterior()
                    if policy.active:
                        dec = decide_action(p_plus, prof_for_gate, obs.u_geom,
                                           response_delay_est=post.response_ema)
                        kind = dec.kind
                    else:
                        kind = "EXECUTE"
                        dec = ActionDecision(kind, 0.0, p_plus, 0.1)
                    if kind in ("INSPECT", "ASK"):
                        query_count.append(1)
                        acc = 0.90 if kind == "INSPECT" else 0.95
                        success = rng.random() < acc
                        chosen_side = true_obj_side if success else -true_obj_side
                        if kind == "ASK":
                            post.response_ema = 0.7 * post.response_ema + 0.3 * persona.response_delay
                    else:
                        query_count.append(0)
                        chosen_side = 1 if p_plus >= p_minus else -1
                        success = chosen_side == true_obj_side
                    if not success:
                        wrong_side.append(1)
                        observed_side = true_obj_side
                    else:
                        wrong_side.append(0)
                        observed_side = chosen_side
                    succ_all.append(1.0 if success else 0.0)
                    if vis < 0.15:
                        succ_amb.append(1.0 if success else 0.0)
                    times.append(0.10 + (0.35 if kind == "INSPECT" else
                                        (post.response_ema + 0.15 if kind == "ASK" else 0.0)))
                    if policy.update_profile:
                        post.update_side(observed_side, reliability=0.85)
                    if policy.update_risk:
                        ev = 1.0 if rng.random() < persona.risk else 0.0
                        post.update_risk(ev)
                    if ep == n_episodes - 1:
                        target = 1.0 if persona.side_pref > 0 else 0.0
                        briers.append((post.p_side_plus - target) ** 2)
                        final_posts.append(post.p_side_plus)
        all_metrics[policy.name] = {
            "success_all": float(np.mean(succ_all)),
            "success_ambiguous": float(np.mean(succ_amb)) if succ_amb else 0.0,
            "wrong_side_rate": float(np.mean(wrong_side)),
            "query_rate": float(np.mean(query_count)),
            "avg_time_s": float(np.mean(times)),
            "profile_brier": float(np.mean(briers)),
            "profile_final_acc": float(np.mean([
                (p > 0.5) == True for p in final_posts
            ])),
        }
    return all_metrics


def profile_learning_demo() -> List[dict]:
    rng = np.random.default_rng(7)
    persona = UserPersona(side_pref=1, risk=0.75, response_delay=0.9)
    post = ProfilePosterior()
    rows = []
    for ep in range(8):
        true_side = persona.side_pref if rng.random() < 0.85 else -persona.side_pref
        vis = 0.05 if ep < 6 else 1.0
        obs = observe_registration(1000 + ep, true_side, vis)
        p_plus, _ = fused_posterior(obs, post)
        dec = decide_action(p_plus, post, obs.u_geom, post.response_ema)
        rows.append({
            "episode": ep,
            "visibility": round(vis, 2),
            "p_profile_plus": round(post.p_side_plus, 3),
            "p_fused_plus": round(p_plus, 3),
            "u_reg": round(obs.u_geom, 3),
            "action": dec.kind,
            "utility": round(dec.utility, 3),
        })
        post.update_side(true_side, 0.85)
        post.update_risk(1.0 if rng.random() < persona.risk else 0.0)
    return rows


def material_gating_demo() -> List[dict]:
    rows = []
    for risk, u in [(0.20, 0.10), (0.50, 0.10), (0.80, 0.55), (0.88, 0.85), (0.88, 1.00)]:
        p = ProfilePosterior(risk_alpha=2.0 + 8.0 * risk, risk_beta=2.0 + 8.0 * (1.0 - risk))
        name, cost, req = select_material(p, u)
        rows.append({
            "risk_mean": round(p.risk_mean, 2),
            "u_reg": u,
            "req_margin": round(req, 3),
            "material": name,
            "cost": None if not math.isfinite(cost) else round(cost, 3),
        })
    return rows


def demo() -> None:
    print("=" * 78)
    print("[Demo 1] Profile posterior learning and active decision (same asked episode)")
    for r in profile_learning_demo():
        print(r)
    print("\n" + "=" * 78)
    print("[Demo 2] Registration uncertainty and material gating")
    for r in material_gating_demo():
        print(r)
    print("\n" + "=" * 78)
    print("[Demo 3] Benchmark across 12 users x 8 episodes x 3 seeds")
    res = run_benchmark()
    for name, m in res.items():
        print(name,
              "succ=%.3f" % m["success_all"],
              "amb=%.3f" % m["success_ambiguous"],
              "wrong=%.3f" % m["wrong_side_rate"],
              "query=%.3f" % m["query_rate"],
              "time=%.2fs" % m["avg_time_s"],
              "brier=%.3f" % m["profile_brier"])
    print("=" * 78)


if __name__ == "__main__":
    demo()
