from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


def skew(v: np.ndarray) -> np.ndarray:
    x, y, z = v
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])


def rot_axis(axis: str, angle: float) -> np.ndarray:
    c, s = np.cos(angle), np.sin(angle)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def make_T(R: np.ndarray, t: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    return R.copy(), t.copy()


def apply_T(T: Tuple[np.ndarray, np.ndarray], P: np.ndarray) -> np.ndarray:
    R, t = T
    return P @ R.T + t


def compose_T(T2: Tuple[np.ndarray, np.ndarray],
              T1: Tuple[np.ndarray, np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
    R2, t2 = T2
    R1, t1 = T1
    return R2 @ R1, R2 @ t1 + t2


def invert_T(T: Tuple[np.ndarray, np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
    R, t = T
    Rt = R.T
    return Rt, -Rt @ t


def T_error(T_est: Tuple[np.ndarray, np.ndarray],
            T_gt: Tuple[np.ndarray, np.ndarray]) -> Tuple[float, float]:
    Re, te = T_est
    Rg, tg = T_gt
    dR = Rg.T @ Re
    ang = np.arccos(np.clip((np.trace(dR) - 1.0) / 2.0, -1.0, 1.0))
    dt = float(np.linalg.norm(te - tg))
    return float(np.degrees(ang)), dt


def rot_log(R: np.ndarray) -> np.ndarray:
    ang = np.arccos(np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0))
    if ang < 1e-9:
        return np.zeros(3)
    axis = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return axis * (ang / (2.0 * np.sin(ang)))


def se3_error(T_a: Tuple[np.ndarray, np.ndarray],
              T_b: Tuple[np.ndarray, np.ndarray]) -> Tuple[float, float]:
    Re, te = T_a
    Rg, tg = T_b
    dR = Rg.T @ Re
    r = np.linalg.norm(rot_log(dR))
    t = float(np.linalg.norm(te - tg))
    return float(r), t


@dataclass
class Scene:
    points_world: np.ndarray
    T_AB: Tuple[np.ndarray, np.ndarray]
    P_src: np.ndarray
    Q_dst: np.ndarray


def sample_workspace(rng: np.random.Generator) -> np.ndarray:
    n_table, n_left, n_back, n_side = 120, 70, 70, 50
    table = np.column_stack([rng.uniform(0, 1, n_table),
                             rng.uniform(0, 1, n_table),
                             np.zeros(n_table)])
    left = np.column_stack([np.zeros(n_left),
                            rng.uniform(0, 1, n_left),
                            rng.uniform(0, 1, n_left)])
    back = np.column_stack([rng.uniform(0, 1, n_back),
                            np.zeros(n_back),
                            rng.uniform(0, 1, n_back)])
    side = np.column_stack([rng.uniform(0.55, 1.0, n_side),
                            np.zeros(n_side),
                            rng.uniform(0.0, 0.25, n_side)])
    return np.vstack([table, left, back, side])


def build_scene(seed: int = 0, outlier_ratio: float = 0.45,
                overlap: float = 0.55) -> Scene:
    rng = np.random.default_rng(seed)
    W = sample_workspace(rng)
    W += rng.normal(0, 0.004, W.shape)
    R_gt = rot_axis("z", np.radians(70.0)) @ rot_axis("x", np.radians(14.0))
    t_gt = np.array([0.65, -0.45, 0.25])
    T_AB = make_T(R_gt, t_gt)

    idx = rng.permutation(len(W))
    n_src = int(overlap * len(W))
    P = W[idx[:n_src]].copy()
    P += rng.normal(0, 0.005, P.shape)
    n_out = int(outlier_ratio * len(P))
    outliers = rng.uniform([-0.8, -0.8, -0.3], [1.8, 1.8, 1.2], size=(n_out, 3))
    P = np.vstack([P, outliers])
    Q = apply_T(T_AB, W) + rng.normal(0, 0.004, W.shape)
    return Scene(W, T_AB, P, Q)


def nearest_neighbors(P: np.ndarray, Q: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    D = ((P[:, None, :] - Q[None, :, :]) ** 2).sum(-1)
    idx = D.argmin(1)
    d = np.sqrt(D[np.arange(len(P)), idx])
    return idx, d


def kabsch(P: np.ndarray, Q: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    cp, cq = P.mean(0), Q.mean(0)
    H = (P - cp).T @ (Q - cq)
    U, _, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1] *= -1
        R = Vt.T @ U.T
    t = cq - R @ cp
    return R, t


def icp(P: np.ndarray, Q: np.ndarray, T_init: Tuple[np.ndarray, np.ndarray],
        max_iter: int = 35, trim_ratio: float = 1.0,
        max_corr_dist: float = 0.35) -> Dict:
    T = T_init
    prev = np.inf
    hist = []
    N = len(P)
    for it in range(max_iter):
        P2 = apply_T(T, P)
        idx, d = nearest_neighbors(P2, Q)
        mask = d < max_corr_dist
        if mask.sum() < 12:
            break
        order = np.argsort(d)
        k = max(12, int(trim_ratio * N))
        keep = order[:k]
        keep = keep[d[keep] < max_corr_dist]
        if len(keep) < 12:
            keep = order[:k]
        T_new = kabsch(P[keep], Q[idx[keep]])
        R_new, t_new = T_new
        dR = np.linalg.norm(rot_log(R_new @ T[0].T))
        dt = np.linalg.norm(t_new - T[1])
        T = T_new
        mean_in = float(d[keep].mean())
        hist.append(mean_in)
        if dR + dt < 1e-5 and abs(prev - mean_in) < 1e-5:
            break
        prev = mean_in
    P2 = apply_T(T, P)
    idx, d = nearest_neighbors(P2, Q)
    inlier_ratio = float(np.mean(d < 0.04))
    trimmed_mean = float(np.mean(np.sort(d)[:max(12, int(trim_ratio * len(P)))]))
    return {"T": T, "inlier_ratio": inlier_ratio, "trimmed_mean": trimmed_mean,
            "mean_dist": float(d.mean()), "n_iter": it + 1, "idx": idx, "d": d}


def robust_register(P: np.ndarray, Q: np.ndarray, n_starts: int = 8,
                    seed: int = 0) -> Dict:
    rng = np.random.default_rng(seed)
    starts = [make_T(np.eye(3), np.zeros(3))]
    for _ in range(n_starts - 1):
        R = rot_axis("z", rng.uniform(-1.35, 1.35))
        R = R @ rot_axis("x", rng.uniform(-0.5, 0.5))
        R = R @ rot_axis("y", rng.uniform(-0.5, 0.5))
        t = rng.uniform(-0.75, 0.75, 3)
        starts.append(make_T(R, t))
    best = None
    for T0 in starts:
        res = icp(P, Q, T0, trim_ratio=0.75)
        score = res["trimmed_mean"] - 0.05 * res["inlier_ratio"]
        if best is None or score < best[0]:
            best = (score, res)
    return best[1]


def registration_covariance(P: np.ndarray, Q: np.ndarray, res: Dict,
                            sigma_floor: float = 0.004) -> Dict:
    idx = res["idx"]
    d = res["d"]
    keep = np.argsort(d)[:max(12, int(0.75 * len(P)))]
    keep = keep[d[keep] < 0.08]
    if len(keep) < 12:
        keep = np.argsort(d)[:12]
    Q2 = apply_T(res["T"], P)
    q = Q2[keep]
    target = Q[idx[keep]]
    r = target - q
    dof = max(1, 3 * len(keep) - 6)
    sigma2 = max(sigma_floor ** 2, float((r ** 2).sum() / dof))
    H = np.zeros((6, 6))
    for pt in q:
        B = np.hstack([-skew(pt), np.eye(3)])
        H += B.T @ B
    eigH = np.linalg.eigvalsh(H)
    Sigma_xi = sigma2 * np.linalg.pinv(H, rcond=1e-8)
    Sigma_xi = 0.5 * (Sigma_xi + Sigma_xi.T)
    return {"H": H, "eigH": eigH, "sigma2": sigma2, "Sigma_xi": Sigma_xi,
            "cond": float(eigH[-1] / max(eigH[0], 1e-12)),
            "trace_pos": float(np.trace(Sigma_xi[3:, 3:]))}


def point_uncertainty(Sigma_xi: np.ndarray, p: np.ndarray,
                      normal: Optional[np.ndarray] = None) -> Tuple[np.ndarray, float]:
    B = np.hstack([-skew(p), np.eye(3)])
    Sigma_x = B @ Sigma_xi @ B.T
    if normal is None:
        return Sigma_x, float(np.sqrt(np.trace(Sigma_x)))
    normal = normal / (np.linalg.norm(normal) + 1e-12)
    return Sigma_x, float(np.sqrt(max(normal @ Sigma_x @ normal, 0.0)))


def point_to_plane_hessian(points: np.ndarray, normals: np.ndarray,
                           sigma: float = 1.0) -> np.ndarray:
    H = np.zeros((6, 6))
    for pt, n in zip(points, normals):
        J = np.concatenate([np.cross(pt, n), n])[None, :]
        H += J.T @ J
    return H


def cycle_residual(T_AB, T_BC, T_AC) -> Dict[str, float]:
    T_AC_est = compose_T(T_BC, T_AB)
    rot, trans = se3_error(T_AC_est, T_AC)
    return {"rot_deg": float(np.degrees(rot)), "trans": float(trans)}


def active_view_demo(seed: int = 1) -> Dict:
    rng = np.random.default_rng(seed)
    plane = np.column_stack([rng.uniform(-0.5, 0.5, 150),
                             rng.uniform(-0.5, 0.5, 150),
                             np.zeros(150)])
    n_plane = np.tile(np.array([0.0, 0.0, 1.0]), (len(plane), 1))
    wall_x = np.column_stack([np.zeros(60),
                              rng.uniform(-0.5, 0.5, 60),
                              rng.uniform(0.05, 0.8, 60)])
    n_wall_x = np.tile(np.array([1.0, 0.0, 0.0]), (len(wall_x), 1))
    wall_y = np.column_stack([rng.uniform(-0.5, 0.5, 60),
                              np.zeros(60),
                              rng.uniform(0.05, 0.8, 60)])
    n_wall_y = np.tile(np.array([0.0, 1.0, 0.0]), (len(wall_y), 1))
    views = {
        "planar_repeat": (plane, n_plane),
        "add_left_wall": (np.vstack([plane, wall_x]),
                          np.vstack([n_plane, n_wall_x])),
        "add_corner": (np.vstack([plane, wall_x, wall_y]),
                       np.vstack([n_plane, n_wall_x, n_wall_y])),
    }
    q_task = np.array([0.0, 0.0, 0.45])
    prior_prec = np.eye(6)
    H0 = point_to_plane_hessian(plane, n_plane, sigma=0.005) / (0.005 ** 2)
    Sigma0 = np.linalg.inv(H0 + prior_prec)
    _, s0 = point_uncertainty(Sigma0, q_task, np.array([1.0, 0.0, 0.0]))
    out = {}
    prior_ld = np.linalg.slogdet(Sigma0 + 1e-12 * np.eye(6))[1]
    for name, (pts, nrm) in views.items():
        Hv = point_to_plane_hessian(pts, nrm, sigma=0.005) / (0.005 ** 2)
        Sigma = np.linalg.inv(H0 + Hv + prior_prec)
        _, sx = point_uncertainty(Sigma, q_task, np.array([1.0, 0.0, 0.0]))
        _, sy = point_uncertainty(Sigma, q_task, np.array([0.0, 1.0, 0.0]))
        post_ld = np.linalg.slogdet(Sigma + 1e-12 * np.eye(6))[1]
        out[name] = {"sigma_x": float(sx), "sigma_y": float(sy),
                     "trace_pos": float(np.trace(Sigma[3:, 3:])),
                     "info_gain": float(0.5 * (prior_ld - post_ld))}
    return {"prior_sigma_x": float(s0), "views": out}


def handover_guard_sim(n: int = 20000, seed: int = 2) -> Dict:
    rng = np.random.default_rng(seed)
    m0 = 0.04
    z = 1.645
    d_est = rng.uniform(m0, m0 + 0.12, n)
    regimes = {"well_conditioned": 0.006, "planar_degenerate": 0.045}
    out = {}
    for name, sigma_d in regimes.items():
        e = rng.normal(0.0, sigma_d, n)
        d_true = d_est - e
        base_commit = d_est >= m0 + 0.02
        base_viol = base_commit & (d_true < m0)
        prop_commit = d_est >= m0 + z * sigma_d
        prop_viol = prop_commit & (d_true < m0)
        active_sigma = 0.012
        e_act = rng.normal(0.0, active_sigma, n)
        d_true_act = d_est - e_act
        act_commit = d_est >= m0 + z * active_sigma
        act_viol = act_commit & (d_true_act < m0)
        out[name] = {
            "sigma_d": sigma_d,
            "baseline_commit_rate": round(float(base_commit.mean()), 3),
            "baseline_violation_rate": round(float(base_viol.mean()), 4),
            "proposed_commit_rate": round(float(prop_commit.mean()), 3),
            "proposed_violation_rate": round(float(prop_viol.mean()), 4),
            "active_view_sigma_d": active_sigma,
            "active_view_commit_rate": round(float(act_commit.mean()), 3),
            "active_view_violation_rate": round(float(act_viol.mean()), 4),
        }
    return out


@dataclass
class RegQuality:
    inlier_ratio: float
    overlap: float
    cond: float
    sigma_task: float
    cycle_rot_deg: float
    cycle_trans: float
    hypotheses: List[float] = field(default_factory=lambda: [1.0])


def collaboration_gate(q: RegQuality, human_ready: bool, clearance_est: float,
                       base_margin: float = 0.04, z: float = 1.645,
                       deadline_ok: bool = True, view_gain: float = 0.0) -> str:
    reg_valid = (q.inlier_ratio >= 0.50 and q.overlap >= 0.30
                 and q.cond <= 1e6 and q.cycle_rot_deg <= 5.0
                 and q.cycle_trans <= 0.05)
    ambiguous = max(q.hypotheses) < 0.90
    lcb = clearance_est - z * q.sigma_task
    safe = lcb >= base_margin
    if not reg_valid:
        return "RESYNC"
    if ambiguous or not safe:
        if view_gain >= 0.50 and deadline_ok:
            return "MOVE_TO_OBSERVE"
        return "ASK_OR_HOLD"
    if not human_ready:
        return "WAIT_HUMAN"
    return "COMMIT_HANDOVER"


def gate_demo() -> None:
    cases = [
        ("良好配准+人就绪", RegQuality(0.85, 0.70, 17.0, 0.006, 0.0, 0.0), True, 0.12, True, 1.0),
        ("平面退化+可移动视点", RegQuality(0.80, 0.60, 5e4, 0.045, 0.0, 0.0), True, 0.09, True, 2.0),
        ("对称物体双假设歧义", RegQuality(0.82, 0.65, 20.0, 0.010, 0.0, 0.0, [0.45, 0.55]), True, 0.15, True, 6.0),
        ("循环不一致坏边", RegQuality(0.75, 0.55, 30.0, 0.012, 25.0, 0.197), True, 0.15, True, 2.0),
        ("人未就绪", RegQuality(0.85, 0.70, 17.0, 0.008, 0.0, 0.0), False, 0.15, True, 1.0),
    ]
    for name, q, ready, clr, dl, vg in cases:
        print(f"  {name:<18s} -> {collaboration_gate(q, ready, clr, deadline_ok=dl, view_gain=vg)}")


def run_demo() -> None:
    print("=" * 72)
    print("[Demo 1] 多智能体点云配准：离群点+部分重叠，朴素 ICP vs 鲁棒多起点")
    scene = build_scene(seed=0)
    naive = icp(scene.P_src, scene.Q_dst, make_T(np.eye(3), np.zeros(3)),
                trim_ratio=1.0)
    robust = robust_register(scene.P_src, scene.Q_dst, n_starts=10, seed=0)
    n_ang, n_t = T_error(naive["T"], scene.T_AB)
    r_ang, r_t = T_error(robust["T"], scene.T_AB)
    print(f"  朴素 ICP      : rot_err={n_ang:6.2f} deg, trans_err={n_t:.3f} m, "
          f"inlier={naive['inlier_ratio']:.2f}, iter={naive['n_iter']}")
    print(f"  鲁棒多起点ICP : rot_err={r_ang:6.2f} deg, trans_err={r_t:.3f} m, "
          f"inlier={robust['inlier_ratio']:.2f}, iter={robust['n_iter']}")
    cov = registration_covariance(scene.P_src, scene.Q_dst, robust)
    _, sig_hand = point_uncertainty(cov["Sigma_xi"], np.array([0.4, 0.2, 0.6]),
                                    np.array([0, 0, 1.0]))
    print(f"  配准协方差    : sigma2={cov['sigma2']:.2e}, cond(H)={cov['cond']:.1e}, "
          f"trace_pos={cov['trace_pos']:.2e}, sigma_hand(z)={sig_hand:.4f} m")
    print()

    print("=" * 72)
    print("[Demo 2] 退化场景与主动视点规划：平面观测 -> 加墙/加角点")
    av = active_view_demo(seed=1)
    print(f"  先验平面 sigma_x(不可观方向) = {av['prior_sigma_x']:.4f} m")
    for name, d in av["views"].items():
        print(f"  view={name:<16s} sigma_x={d['sigma_x']:.4f} m, "
              f"sigma_y={d['sigma_y']:.4f} m, info_gain={d['info_gain']:.2f}, "
              f"trace_pos={d['trace_pos']:.2e}")
    print()

    print("=" * 72)
    print("[Demo 3] 跨智能体循环一致性：注入错误边后的残差与检测")
    Rz = lambda a: rot_axis("z", a)
    T_AB = make_T(Rz(np.radians(20)), np.array([0.2, 0.1, 0.0]))
    T_BC = make_T(Rz(np.radians(-35)), np.array([-0.1, 0.3, 0.05]))
    T_AC = compose_T(T_BC, T_AB)
    good = cycle_residual(T_AB, T_BC, T_AC)
    T_BC_bad = compose_T(T_BC, make_T(Rz(np.radians(25)),
                                      np.array([0.25, -0.10, 0.05])))
    bad = cycle_residual(T_AB, T_BC_bad, T_AC)
    eps_cycle = 5.0
    print(f"  全一致环路: rot={good['rot_deg']:.3e} deg, trans={good['trans']:.3e} m -> "
          f"valid={good['rot_deg'] <= eps_cycle and good['trans'] <= 0.05}")
    print(f"  注入错误边: rot={bad['rot_deg']:.2f} deg, trans={bad['trans']:.3f} m -> "
          f"valid={bad['rot_deg'] <= eps_cycle and bad['trans'] <= 0.05}（拒绝/重配准）")
    print()

    print("=" * 72)
    print("[Demo 4] 协作交接安全守卫：固定边际 vs 配准不确定性下界")
    guard = handover_guard_sim()
    for regime, d in guard.items():
        print(f"  [{regime}] sigma_d={d['sigma_d']:.3f} m")
        print(f"    B 固定边际0.02 : commit={d['baseline_commit_rate']:.2f}, "
              f"violation={d['baseline_violation_rate']:.4f}")
        print(f"    P 不确定性下界 : commit={d['proposed_commit_rate']:.2f}, "
              f"violation={d['proposed_violation_rate']:.4f}")
        print(f"    P+主动视点     : commit={d['active_view_commit_rate']:.2f}, "
              f"violation={d['active_view_violation_rate']:.4f}")
    print()
    print("=" * 72)
    print("[Demo 5] 集成协作门控：配准质量/歧义/循环一致性/人像就绪")
    gate_demo()
    print("=" * 72)


if __name__ == "__main__":
    run_demo()
