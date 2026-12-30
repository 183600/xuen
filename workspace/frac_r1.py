import glob
import os

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot

BASE = "/home/runner/work/xuen/xuen/workspace"
FILES = sorted(glob.glob(f"{BASE}/exp/unibot_states/*.npz"))
FX = FY = 550.0
CX, CY = 320.0, 240.0
SIGMA_PX = 2.0


def proj(pts, Rm, t):
    pc = (pts - t) @ Rm
    x = pc[:, 0]
    safe = np.where(np.abs(x) > 1e-6, x, 1e-6)
    u = FX * pc[:, 1] / safe + CX
    v = FY * pc[:, 2] / safe + CY
    return np.c_[u, v]


def jac(pts, Rm, t):
    eps = 1e-6
    base = proj(pts, Rm, t).ravel()
    J = np.zeros((base.size, 6))
    for i in range(3):
        dv = np.zeros(3)
        dv[i] = eps
        R2 = Rot.from_rotvec(dv).as_matrix() @ Rm
        J[:, i] = (proj(pts, R2, t).ravel() - base) / eps
    for i in range(3):
        dt = np.zeros(3)
        dt[i] = eps
        J[:, 3 + i] = (proj(pts, Rm, t + dt).ravel() - base) / eps
    return J


def crlb(pts, R0, t0, sigma=SIGMA_PX):
    J = jac(pts, R0, t0)
    F = J.T @ J
    C = np.linalg.pinv(F + 1e-12 * np.eye(6)) * sigma ** 2
    rot = np.rad2deg(np.sqrt(np.trace(C[:3, :3])))
    trans = np.sqrt(np.trace(C[3:, 3:])) * 1000.0
    return rot, trans


def d_optimal(cand, R0, t0, K):
    sel = []
    F = np.zeros((6, 6))
    Js = [jac(cand[i:i + 1], R0, t0) for i in range(len(cand))]
    for _ in range(K):
        best = (-1e99, None)
        for i in range(len(cand)):
            if i in sel:
                continue
            Fi = F + Js[i].T @ Js[i]
            score = np.linalg.slogdet(Fi + 1e-6 * np.eye(6))[1]
            if score > best[0]:
                best = (score, i)
        sel.append(best[1])
        F = F + Js[best[1]].T @ Js[best[1]]
    return cand[sel]


def load_task(path):
    d = np.load(path, allow_pickle=True)["contig"].item()
    name = os.path.basename(path).replace("G1_Dex1_", "").replace(".npz", "")
    cam = d["observation.state.state_d435"][400]
    t0 = cam[:3]
    R0 = Rot.from_euler("xyz", cam[3:]).as_matrix()
    L = d["observation.state.left_ee_pose_gripper_base"][:, :3]
    Rpts = d["observation.state.right_ee_pose_gripper_base"][:, :3]
    pts = np.empty((len(L) * 2, 3))
    pts[0::2] = L
    pts[1::2] = Rpts
    return name, d, R0, t0, pts


def audit():
    print("== A. API observability and gripper audit on 12 local 800-frame slices ==")
    print("lower_body decomposition check")
    d0 = np.load(FILES[0], allow_pickle=True)["contig"].item()
    lb = d0["observation.state.lower_body"]
    ll = d0["observation.state.left_leg"]
    wj = d0["observation.state.waist_state_joint"]
    print(f"  max|lower_body[:,0:6]-left_leg|={np.abs(lb[:, :6] - ll).max():.6f}")
    print(f"  max|lower_body[:,12:15]-waist|={np.abs(lb[:, 12:15] - wj).max():.6f}")
    print(f"  lower_body shape={lb.shape}; no base IMU/pose/torque key in API or slice")
    print(f"  {'task':18s} {'gL_close%':>9s} {'gR_close%':>9s} {'gL_act_mae':>10s} {'gR_act_mae':>10s} {'torso_rp_std':>12s} {'cam_rp_std':>11s} {'ws_cond':>7s}")
    rows = []
    for path in FILES:
        name, d, R0, t0, pts = load_task(path)
        gl = d["observation.state.left_gripper"]
        gr = d["observation.state.right_gripper"]
        al = d["action.left_gripper"]
        ar = d["action.right_gripper"]
        torso = d["observation.state.state_torso"][:, 3:5]
        cam = d["observation.state.state_d435"][:, 3:5]
        c = pts - pts.mean(0)
        sv = np.linalg.svd(c, compute_uv=False) / np.sqrt(len(c))
        cond = sv[0] / max(sv[-1], 1e-9)
        rows.append([
            float((gl < 1.0).mean() * 100),
            float((gr < 1.0).mean() * 100),
            float(np.abs(al - gl).mean()),
            float(np.abs(ar - gr).mean()),
            float(torso.std(0).mean()),
            float(cam.std(0).mean()),
            float(cond),
        ])
        print(f"  {name:18s} {rows[-1][0]:9.1f} {rows[-1][1]:9.1f} {rows[-1][2]:10.3f} {rows[-1][3]:10.3f} {rows[-1][4]:12.4f} {rows[-1][5]:11.4f} {cond:7.1f}")
    rows = np.array(rows)
    print(f"  median closed% L/R = {np.median(rows[:,0]):.1f}/{np.median(rows[:,1]):.1f}; median |action-state| L/R = {np.median(rows[:,2]):.3f}/{np.median(rows[:,3]):.3f}")
    print(f"  median workspace 3D condition number = {np.median(rows[:,6]):.1f}; max = {rows[:,6].max():.1f}")
    print(f"  torso roll/pitch std median = {np.median(rows[:,4]):.4f} rad; camera pose std median = {np.median(rows[:,5]):.4f} rad (not in API)")


def calibration_experiment():
    print("\n== B. Active probe calibration CRLB (pixel noise sigma=2px, K=16 obs frames) ==")
    print(f"  {'task':18s} {'passive_rot':>11s} {'passive_mm':>10s} {'best1s_rot':>10s} {'best1s_mm':>9s} {'dopt_rot':>9s} {'dopt_mm':>8s} {'full_rot':>8s} {'full_mm':>7s}")
    rows = []
    for path in FILES:
        name, d, R0, t0, pts = load_task(path)
        K = 16
        passive_vals = []
        step = max(1, (len(pts) - K) // 150)
        for s in range(0, len(pts) - K, step):
            passive_vals.append(crlb(pts[s:s + K], R0, t0))
        passive = np.median(np.array(passive_vals), axis=0)
        cand = pts[::max(1, len(pts) // 160)]
        dopt = crlb(d_optimal(cand, R0, t0, K), R0, t0)
        best = (-1e9, 0)
        for s in range(0, len(pts) - 30, 5):
            w = pts[s:s + 30]
            det = np.linalg.det(np.cov(w.T) + 1e-9 * np.eye(3))
            if det > best[0]:
                best = (det, s)
        w = pts[best[1]:best[1] + 30]
        best1s = crlb(d_optimal(w, R0, t0, K), R0, t0)
        full = crlb(pts[::4], R0, t0)
        rows.append([passive[0], passive[1], best1s[0], best1s[1], dopt[0], dopt[1], full[0], full[1]])
        print(f"  {name:18s} {passive[0]:11.1f} {passive[1]:10.1f} {best1s[0]:10.2f} {best1s[1]:9.2f} {dopt[0]:9.2f} {dopt[1]:8.2f} {full[0]:8.2f} {full[1]:7.2f}")
    rows = np.array(rows)
    med = np.median(rows, axis=0)
    print(f"  MEDIAN             {med[0]:11.1f} {med[1]:10.1f} {med[2]:10.2f} {med[3]:9.2f} {med[4]:9.2f} {med[5]:8.2f} {med[6]:8.2f} {med[7]:7.2f}")

    print("\n== C. Monte Carlo pose recovery with active D-optimal K=16 (20 trials/task, init error 5deg/30mm) ==")
    rng = np.random.default_rng(0)
    for path in FILES[:3]:
        name, d, R0, t0, pts = load_task(path)
        cand = pts[::max(1, len(pts) // 160)]
        pts_sel = d_optimal(cand, R0, t0, 16)
        uv0 = proj(pts_sel, R0, t0)
        rot_errs, trans_errs = [], []
        for _ in range(20):
            dR = Rot.from_rotvec(rng.normal(0, np.deg2rad(5.0), 3)).as_matrix()
            Ri = dR @ R0
            ti = t0 + rng.normal(0, 0.03, 3)
            uv = uv0 + rng.normal(0, SIGMA_PX, uv0.shape)
            def res(x):
                Rr = Rot.from_rotvec(x[:3]).as_matrix() @ Ri
                return (proj(pts_sel, Rr, ti + x[3:]) - uv).ravel()
            sol = least_squares(res, np.zeros(6), method="lm", max_nfev=100)
            Rf = Rot.from_rotvec(sol.x[:3]).as_matrix() @ Ri
            tf = ti + sol.x[3:]
            rot_errs.append(np.rad2deg(Rot.from_matrix(Rf.T @ R0).magnitude()))
            trans_errs.append(np.linalg.norm(tf - t0) * 1000.0)
        print(f"  {name:18s} median rot={np.median(rot_errs):.2f}deg p90={np.percentile(rot_errs,90):.2f}deg; median trans={np.median(trans_errs):.2f}mm p90={np.percentile(trans_errs,90):.2f}mm")

    print("\n== D. Step calibration-drift residual (one task; 5deg + 20mm camera bump at frame 400) ==")
    name, d, R0, t0, pts = load_task(FILES[0])
    uv_true = proj(pts, R0, t0)
    bump = Rot.from_rotvec(np.deg2rad([3.0, 4.0, 0.0])).as_matrix()
    Rb = bump @ R0
    tb = t0 + np.array([0.015, -0.012, 0.008])
    uv_bumped = proj(pts, Rb, tb)
    noise = np.random.default_rng(1).normal(0, SIGMA_PX, uv_true.shape)
    obs = np.empty_like(uv_true)
    obs[:400] = uv_true[:400] + noise[:400]
    obs[400:] = uv_bumped[400:] + noise[400:]
    res_fixed = np.linalg.norm(uv_true - obs, axis=1)
    early = res_fixed[:400]
    late = res_fixed[400:]
    print(f"  pre-bump residual median={np.median(early):.2f}px p95={np.percentile(early,95):.2f}px; >10px={(early > 10).mean()*100:.2f}%")
    print(f"  post-bump residual median={np.median(late):.2f}px p95={np.percentile(late,95):.2f}px; >10px={(late > 10).mean()*100:.1f}%; >20px={(late > 20).mean()*100:.1f}%")


if __name__ == "__main__":
    audit()
    calibration_experiment()
