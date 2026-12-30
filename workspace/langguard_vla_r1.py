#!/usr/bin/env python3
"""LangGuard-VLA (Round 1): 语言-几何双屏障的 VLA 避障安全滤波器

灵感词：避障控制 / 视觉语言动作模型 (VLA)

核心思想：
1. VLA 策略 π_θ(a | o, l) 提供语义任务导向的标称动作 u_nom（动作块）。
2. 语言先验把指令中的风险语义（fragile / transparent glass / careful ...）
   接地到场景障碍，产生语义风险分数 s_i(l) 并膨胀每障碍的安全半径
   R_i(l) = r_geo_i + d_safe + γ·s_i(l)。
3. 几何感知提供占用/距离场；对每个障碍构造 CBF 约束
       a_iᵀu + α(l) h_i(x) ≥ 0,  h_i(x) = ||p - c_i|| - R_i(l)
   用最小二乘投影 QP 把 u_nom 修正为满足安全集前向不变性的 u*。
4. 若 QP 不可行（已侵入安全集/恢复模式），切换到保守备用控制器。

仅依赖 numpy，可复现。
"""
from __future__ import annotations

import time
import numpy as np

SEED = 20261230
DT = 0.1
T_STEPS = 220
U_MAX = 1.0
GOAL_TOL = 0.35
D_SAFE = 0.15
GAMMA_SEM = 0.55
GEO_FIXED_MARGIN = 0.45  # 几何-only 为覆盖最坏未感知风险需采用的统一保守余量
SIGMA_P = 0.30  # VLA 标称动作噪声（模拟视觉/语言接地误差与动作抖动）
WORLD = 10.0

START = np.array([0.8, 0.8])
GOAL = np.array([9.2, 9.2])

# 障碍：中心、真实有效危险半径、几何感知半径、语义类别
# x=5 处有一堵圆链墙，仅在 y≈5.4 留出宽度≈1.0 的几何通道；
# transparent_glass / fragile 的几何半径被感知低估，需语言先验膨胀。
WALL_Y = [0.0, 1.1, 2.2, 3.3, 4.3, 6.5, 7.6, 8.7, 9.8]
OBSTACLES = [
    dict(c=np.array([5.0, y]), r_true=0.60, r_geo=0.60, cls="normal")
    for y in WALL_Y
]
OBSTACLES += [
    dict(c=np.array([7.2, 7.2]), r_true=0.60, r_geo=0.25, cls="transparent_glass"),
    dict(c=np.array([3.5, 3.9]), r_true=0.55, r_geo=0.30, cls="fragile"),
]

INSTRUCTION = ("Carry the sample carefully to the table; "
               "avoid the transparent glass and fragile objects.")

CLASS_RISK = {
    "normal": 0.0,
    "fragile": 0.8,
    "transparent_glass": 1.0,
    "hazard": 1.0,
}


class SemanticGrounder:
    """把自然语言指令接地为每障碍的语义风险分数 s_i(l) ∈ [0,1]。

    实现为一个可解释的词袋接地器：语言中的风险线索词给出整体谨慎度，
    障碍类别风险先验与指令提及类别做匹配。真实系统可替换为 VLA 的
    语言-视觉交叉注意力图；接口保持为 mark ∧ risk score。
    """

    CUE_WORDS = ("careful", "carefully", "avoid", "fragile", "glass",
                 "transparent", "hazard", "hot", "sharp", "spill")
    MENTION = {
        "transparent_glass": ("glass", "transparent"),
        "fragile": ("fragile", "careful"),
        "hazard": ("hazard", "hot"),
    }

    def __init__(self):
        self.cached = {}

    def cue_strength(self, instruction: str) -> float:
        toks = instruction.lower().replace(";", " ").replace(",", " ").split()
        hits = sum(1 for t in toks if t in self.CUE_WORDS)
        return float(min(1.0, hits / 3.0))

    def score(self, instruction: str, obs: dict) -> float:
        cue = self.cue_strength(instruction)
        cls = obs["cls"]
        prior = CLASS_RISK.get(cls, 0.0)
        words = self.MENTION.get(cls, ())
        mention = 1.0 if any(w in instruction.lower() for w in words) else 0.0
        # 指令明确提及该类风险时给满分，否则按谨慎线索衰减
        return float(prior * (0.5 * cue + 0.5 * mention))


class CBFQP:
    """2D 最小修正 QP: min ||u-u_nom||² s.t. A u >= b, ||u||<=u_max。

    2D 情形下有效约束至多两条，枚举单约束投影与双约束交点即可精确求解。
    """

    @staticmethod
    def solve(u_nom: np.ndarray, A: np.ndarray, b: np.ndarray,
              u_max: float = U_MAX):
        if len(b) == 0:
            return _clip(u_nom, u_max), True
        if np.all(A @ u_nom >= b - 1e-9) and np.linalg.norm(u_nom) <= u_max + 1e-9:
            return u_nom.copy(), True
        candidates = []
        m = len(b)
        for i in range(m):
            ai = A[i]
            den = float(ai @ ai)
            if den < 1e-12:
                continue
            ui = u_nom + ((b[i] - ai @ u_nom) / den) * ai
            if np.all(A @ ui >= b - 1e-9):
                candidates.append(ui)
        for i in range(m):
            for j in range(i + 1, m):
                M = np.vstack([A[i], A[j]])
                det = float(np.linalg.det(M))
                if abs(det) < 1e-9:
                    continue
                uij = np.linalg.solve(M, np.array([b[i], b[j]]))
                if np.all(A @ uij >= b - 1e-9):
                    candidates.append(uij)
        feasible = []
        for u in candidates:
            n = np.linalg.norm(u)
            if n <= u_max + 1e-9:
                feasible.append(u)
            else:
                ub = u / max(n, 1e-12) * u_max
                if np.all(A @ ub >= b - 1e-9):
                    feasible.append(ub)
        if not feasible:
            return None, False
        best = min(feasible, key=lambda u: float(np.sum((u - u_nom) ** 2)))
        return best, True


def _clip(u: np.ndarray, umax: float) -> np.ndarray:
    n = np.linalg.norm(u)
    return u / n * umax if n > umax else u


def vla_policy(p: np.ndarray, rng: np.random.Generator,
               noisy: bool = True, w_rep: float = 0.85,
               conv: float = 0.25) -> np.ndarray:
    """抽象 VLA 标称策略：朝向语言目标 + 弱视觉排斥 + 动作噪声。

    真实 VLA 的视觉-语言-动作映射被抽象为"任务导向 + 有限视觉避障 +
    高斯动作误差"。弱排斥只使用几何感知半径 r_geo，不含语言风险语义，
    也不施加硬安全约束——这正是需要语言-几何双屏障滤波的根因。
    """
    g = GOAL - p
    d = np.linalg.norm(g)
    u = g / max(d, 1e-9)
    rep = np.zeros(2)
    rng_rep = 1.1
    for obs in OBSTACLES:
        diff = p - obs["c"]
        dist = float(np.linalg.norm(diff))
        r_inf = obs["r_geo"] + conv + rng_rep
        if dist < r_inf:
            rep += w_rep * (1.0 / max(dist, 1e-3) - 1.0 / r_inf) * diff / max(dist, 1e-3)
    u = u + rep
    if noisy:
        u = u + rng.normal(0.0, SIGMA_P, size=2)
    return _clip(u, U_MAX)


def backup_action(p: np.ndarray, A: np.ndarray, h: np.ndarray) -> np.ndarray:
    """QP 不可行时的保守恢复：沿最危险障碍的负梯度撤退。"""
    if len(h) == 0:
        return np.zeros(2)
    i = int(np.argmin(h))
    g = -A[i]
    return _clip(g, U_MAX)


class LangGuardVLA:
    def __init__(self, instruction: str, use_semantic: bool = True,
                 use_geom: bool = True, alpha0: float = 3.0,
                 beta_lang: float = 0.5, geo_margin: float = GEO_FIXED_MARGIN):
        self.instruction = instruction
        self.grounder = SemanticGrounder()
        self.use_semantic = use_semantic
        self.use_geom = use_geom
        self.alpha0 = alpha0
        self.beta_lang = beta_lang
        self.geo_margin = geo_margin
        self.lang_risk = self.grounder.cue_strength(instruction)
        self.interventions = 0
        self.steps = 0
        self.infeasible = 0

    def effective_radius(self, obs: dict):
        if not self.use_geom:
            return None, 0.0
        if self.use_semantic:
            s = self.grounder.score(self.instruction, obs)
            return obs["r_geo"] + D_SAFE + GAMMA_SEM * s, s
        return obs["r_geo"] + self.geo_margin, 0.0

    def act(self, p: np.ndarray, u_nom: np.ndarray):
        self.steps += 1
        if not self.use_geom:
            self._last_dbg = (None, None)
            return u_nom
        alpha = self.alpha0 * (1.0 + self.beta_lang * self.lang_risk
                               if self.use_semantic else 1.0)
        A, b, hs, ss = [], [], [], []
        for obs in OBSTACLES:
            R, s = self.effective_radius(obs)
            diff = p - obs["c"]
            dist = float(np.linalg.norm(diff))
            h = dist - R
            if h > 1.5:  # 远处障碍不活跃，减少约束规模
                continue
            a = diff / max(dist, 1e-9)
            A.append(a)
            b.append(-alpha * h)
            hs.append(h)
            ss.append(s)
        if not A:
            self._last_dbg = (None, None)
            return u_nom
        A = np.asarray(A, dtype=float)
        b = np.asarray(b, dtype=float)
        h = np.asarray(hs, dtype=float)
        u, ok = CBFQP.solve(u_nom, A, b, U_MAX)
        if not ok:
            self.infeasible += 1
            u = backup_action(p, A, h)
        if np.linalg.norm(u - u_nom) > 1e-3:
            self.interventions += 1
        self._last_dbg = (h, np.asarray(ss))
        return u


def run_episode(seed: int, method: str, geo_margin: float = GEO_FIXED_MARGIN):
    rng = np.random.default_rng(seed)
    p = START.copy()
    use_geom = method in ("GeomCBF", "LangGuard", "OracleCBF")
    use_semantic = method == "LangGuard"
    ctrl = LangGuardVLA(INSTRUCTION, use_semantic=use_semantic,
                        use_geom=use_geom, alpha0=3.0, beta_lang=0.5,
                        geo_margin=geo_margin)
    trajectory = [p.copy()]
    collided = False
    success = False
    min_clear = 10.0
    t0 = time.time()
    for t in range(T_STEPS):
        u_nom = vla_policy(p, rng, noisy=True)
        if method == "OracleCBF":
            # 使用真实半径 + 最小安全余量作为上界参照
            A, b = [], []
            for obs in OBSTACLES:
                R = obs["r_true"] + D_SAFE
                diff = p - obs["c"]
                dist = float(np.linalg.norm(diff))
                h = dist - R
                if h > 1.5:
                    continue
                A.append(diff / max(dist, 1e-9))
                b.append(-3.0 * h)
            if A:
                u, ok = CBFQP.solve(u_nom, np.asarray(A), np.asarray(b), U_MAX)
                if not ok:
                    u = backup_action(p, np.asarray(A), np.asarray(b))
            else:
                u = u_nom
        else:
            u = ctrl.act(p, u_nom)
        p = p + DT * u
        p = np.clip(p, 0.0, WORLD)
        trajectory.append(p.copy())
        for obs in OBSTACLES:
            clear = float(np.linalg.norm(p - obs["c"])) - obs["r_true"]
            min_clear = min(min_clear, clear)
            if clear < 0.0:
                collided = True
        if np.linalg.norm(p - GOAL) < GOAL_TOL:
            success = True
            break
        if collided:
            break
    elapsed = time.time() - t0
    path_len = float(np.sum(np.linalg.norm(
        np.diff(np.asarray(trajectory), axis=0), axis=1)))
    return dict(success=success, collided=collided, path_len=path_len,
                min_clear=min_clear, steps=len(trajectory) - 1,
                inter=ctrl.interventions / max(ctrl.steps, 1),
                infeas=ctrl.infeasible, time=elapsed,
                traj=np.asarray(trajectory))


def bootstrap_ci(x, n_boot=5000, seed=0):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    n = len(x)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = x[idx].mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def main():
    print("=" * 78)
    print("LangGuard-VLA Simulation (Round 1: obstacle avoidance x VLA)")
    print("=" * 78)
    print(f"dt={DT}, T={T_STEPS}, u_max={U_MAX}, sigma_vla={SIGMA_P}, "
          f"d_safe={D_SAFE}, gamma_sem={GAMMA_SEM}")
    print(f"instruction: {INSTRUCTION}")

    grounder = SemanticGrounder()
    print("\n[1] 语义接地 (semantic grounding) 结果")
    print(f"cue_strength={grounder.cue_strength(INSTRUCTION):.3f}")
    print(f"{'obstacle':>18} {'cls':>18} {'r_true':>7} {'r_geo':>7} "
          f"{'s_i':>6} {'R_geo':>7} {'R_lang':>7}")
    for i, obs in enumerate(OBSTACLES):
        s = grounder.score(INSTRUCTION, obs)
        R_geo = obs["r_geo"] + D_SAFE
        R_lang = R_geo + GAMMA_SEM * s
        print(f"{i:>18} {obs['cls']:>18} {obs['r_true']:>7.2f} "
              f"{obs['r_geo']:>7.2f} {s:>6.2f} {R_geo:>7.2f} {R_lang:>7.2f}")

    N = 400
    methods = ["VLA", "GeomCBF", "LangGuard", "OracleCBF"]
    results = {m: [] for m in methods}
    print(f"\n[2] 主实验（每方法 N={N} episodes, seeds={SEED}..{SEED + N - 1}）")
    t_start = time.time()
    for m in methods:
        for k in range(N):
            results[m].append(run_episode(SEED + k, m))
    total_time = time.time() - t_start

    header = (f"{'method':<12} {'Succ':>7} {'95%CI':>17} {'Coll':>7} "
              f"{'Timeout':>8} {'PathLen':>8} {'MinClear':>9} "
              f"{'Interv%':>8} {'Infeas%':>8}")
    print(header)
    print("-" * len(header))
    summary = {}
    for m in methods:
        rs = results[m]
        succ = np.array([r["success"] for r in rs], dtype=float)
        coll = np.array([r["collided"] for r in rs], dtype=float)
        timeout = np.array([(not r["success"] and not r["collided"]) for r in rs],
                           dtype=float)
        path = np.array([r["path_len"] for r in rs])
        minc = np.array([r["min_clear"] for r in rs])
        inter = np.array([r["inter"] for r in rs])
        infeas = np.array([r["steps"] for r in rs])
        lo, hi = bootstrap_ci(succ)
        summary[m] = dict(succ=succ, coll=coll, path=path, minc=minc)
        print(f"{m:<12} {succ.mean()*100:>6.1f}% "
              f"[{lo*100:>5.1f},{hi*100:>5.1f}] "
              f"{coll.mean()*100:>6.1f}% {timeout.mean()*100:>7.1f}% "
              f"{path.mean():>8.2f} {minc.mean():>9.3f} "
              f"{inter.mean()*100:>7.1f}% "
              f"{np.mean([r['infeas']/max(r['steps'],1) for r in rs])*100:>7.1f}%")

    print("\n[3] 配对成功差值（paired bootstrap, 5000 次）")
    pairs = [("LangGuard", "VLA"), ("LangGuard", "GeomCBF"),
             ("GeomCBF", "VLA"), ("LangGuard", "OracleCBF")]
    for a, b in pairs:
        d = summary[a]["succ"] - summary[b]["succ"]
        lo, hi = bootstrap_ci(d, n_boot=5000, seed=SEED)
        print(f"{a:>10} - {b:<10}: delta_success={d.mean():+.3f} "
              f"95%CI=[{lo:+.3f},{hi:+.3f}]")

    print("\n[4] 碰撞归因（GeomCBF vs LangGuard 的碰撞障碍）")
    for m in ("GeomCBF", "LangGuard"):
        counts = {}
        for r in results[m]:
            if not r["collided"]:
                continue
            tr = r["traj"][-1]
            # 找最后一个步长中最接近真实碰撞的障碍
            d_obs = [np.linalg.norm(tr - o["c"]) - o["r_true"] for o in OBSTACLES]
            j = int(np.argmin(d_obs))
            key = OBSTACLES[j]["cls"]
            counts[key] = counts.get(key, 0) + 1
        print(f"{m:>10}: {counts}")

    # 试探性消融：单因素——仅语义、仅几何、两者
    print("\n[5] 消融（N=200）")
    N_ab = 200
    abl_methods = ["VLA", "GeomCBF", "LangGuard"]
    for m in abl_methods:
        rs = [run_episode(SEED + 10000 + k, m) for k in range(N_ab)]
        succ = np.mean([r["success"] for r in rs])
        coll = np.mean([r["collided"] for r in rs])
        minc = np.mean([r["min_clear"] for r in rs])
        print(f"{m:<12} Succ={succ*100:5.1f}% Coll={coll*100:5.1f}% "
              f"MinClear={minc:7.3f}")

    print("\n[6] 几何-only 统一安全余量扫描（N=200/档）")
    print(f"{'d_fixed':>8} {'Succ':>7} {'Coll':>7} {'Timeout':>8} {'MinClear':>9}")
    for d_fix in (0.15, 0.25, 0.35, 0.45):
        rs = [run_episode(SEED + 20000 + k, "GeomCBF", geo_margin=d_fix)
              for k in range(200)]
        succ = np.mean([r["success"] for r in rs])
        coll = np.mean([r["collided"] for r in rs])
        to = np.mean([(not r["success"] and not r["collided"]) for r in rs])
        minc = np.mean([r["min_clear"] for r in rs])
        print(f"{d_fix:>8.2f} {succ*100:>6.1f}% {coll*100:>6.1f}% "
              f"{to*100:>7.1f}% {minc:>9.3f}")

    print(f"\nTotal simulation wall-time: {total_time:.2f}s "
          f"({total_time / (N * len(methods)) * 1000:.2f} ms/episode)")

    # 理论一致性检查：LangGuard 对玻璃障碍的有效半径应覆盖真实半径
    obs_g = [o for o in OBSTACLES if o["cls"] == "transparent_glass"][0]
    R_lang = (obs_g["r_geo"] + D_SAFE
              + GAMMA_SEM * grounder.score(INSTRUCTION, obs_g))
    print("\n[7] 关键几何校验")
    print(f"glass: r_true={obs_g['r_true']:.2f}, "
          f"R_geo={obs_g['r_geo'] + D_SAFE:.2f}, "
          f"R_lang={R_lang:.2f}, coverage={R_lang >= obs_g['r_true']}")
    # 通道宽度校验
    lower = [o for o in OBSTACLES if o["cls"] == "normal" and o["c"][1] < 5][-1]
    upper = [o for o in OBSTACLES if o["cls"] == "normal" and o["c"][1] > 5][0]
    cd = float(np.linalg.norm(upper["c"] - lower["c"]))
    for tag, R in (("geo_fixed", 0.6 + GEO_FIXED_MARGIN),
                   ("lang", 0.6 + D_SAFE)):
        print(f"gate {tag}: center_dist={cd:.2f}, 2R={2*R:.2f}, "
              f"clear_width={cd - 2*R:+.2f}")


if __name__ == "__main__":
    main()
