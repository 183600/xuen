"""U23/Grasp-Grammar pilot: partial-view grasp geometry & active re-observation.

Mechanism only, NOT a leaderboard number. Three falsifiable questions:

  Q1. How badly does a single RGB view bias object-frame (PCA) grasp-axis
      estimation, i.e. how large is the pose-generalization gap?
  Q2. Does merging a second/third active view (pivot/head tilt or wrist+head
      fusion) close that gap, and how does the gain depend on view count?
  Q3. Where does the remaining failure concentrate? Hypothesis: near-isotropic
      objects (aspect ratio a/c -> 1) have an ill-conditioned object frame, so
      axis ambiguity explodes even with good views -> must be treated as a
      risk/uncertainty signal (active scan or grasp-mode fallback), not learned
      away by a bigger model.

Simulation:
  Object = ellipsoid with semi-axes (a>=b>=c), random pose R~SO(3).
  Ground-truth parallel-jaw grasp closes along the shortest axis c,
  width = 2c (antipodal on the shortest diameter -> stable, reachable).
  Observation = noisy points on the camera-facing hemisphere (z>0); an
  additional active view selects a second hemisphere under an extra rotation
  R_k applied to the object and then maps points back to world frame.
  Estimator = PCA of the centered visible cloud:
      closing axis  = eigenvector of smallest eigenvalue (mod pi)
      width         = robust extent along that axis (1-99 percentile)
  Metrics = axis angle error (deg), relative width error, grasp success
  (angle<15deg AND width rel-err<25%).
"""
import json
import numpy as np

N_MAIN = 1400
N_POINTS = 256
NOISE = 0.02


def rand_rot(rng):
    A = rng.normal(size=(3, 3))
    Q, R = np.linalg.qr(A)
    Q = Q * np.sign(np.diag(R))
    if np.linalg.det(Q) < 0:
        Q[:, 0] *= -1
    return Q


def sample_object(rng, aspect=None):
    if aspect is None:
        # semi-axes log-uniform in [0.4, 2.0], sorted a>=b>=c
        semi = np.sort(np.exp(rng.uniform(np.log(0.4), np.log(2.0), size=3)))[::-1]
    else:
        semi = aspect
    R = rand_rot(rng)
    return semi, R


def surface_points(rng, semi, n):
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    # ellipsoid surface points (not exactly area-uniform, adequate for PCA bias)
    return d * semi


def view_points(rng, pts, R_extra=None, noise=NOISE, keep_frac=1.0):
    # camera at +z; visible hemisphere z>0.  R_extra simulates an active view
    # (object seen after an extra relative rotation), mapped back to world.
    if R_extra is not None:
        p = pts @ R_extra.T
    else:
        p = pts
    vis = p[p[:, 2] > 0.0]
    if keep_frac < 1.0 and len(vis) > 8:
        m = max(8, int(len(vis) * keep_frac))
        idx = rng.choice(len(vis), size=m, replace=False)
        vis = vis[idx]
    if R_extra is not None:
        vis = vis @ R_extra
    vis = vis + noise * rng.normal(size=vis.shape)
    return vis


def estimate_grasp(cloud):
    if len(cloud) < 6:
        return np.array([0.0, 0.0, 1.0]), 0.0, 0.0
    c = cloud.mean(axis=0)
    P = cloud - c
    cov = (P.T @ P) / len(P)
    w, V = np.linalg.eigh(cov)
    axis = V[:, 0]
    # sign convention: make deterministic (not needed for mod-pi error)
    if axis[np.argmax(np.abs(axis))] < 0:
        axis = -axis
    proj = P @ axis
    lo, hi = np.percentile(proj, [1, 99])
    width = float(hi - lo)
    # conditioning of the smallest vs middle eigenvalue: object-frame confidence
    cond = float(w[1] / max(w[0], 1e-12))
    return axis, width, cond


def angle_deg(u, v):
    c = min(1.0, abs(float(np.dot(u, v))))
    return float(np.degrees(np.arccos(c)))


def run_case(rng, n_views, aspect=None, keep_frac=1.0, noise=NOISE):
    semi, R = sample_object(rng, aspect)
    a, b, c_ax = semi
    # ground-truth closing axis = shortest semi-axis in world frame
    gt_axis = R[:, 2]
    gt_width = 2.0 * c_ax
    pts = surface_points(rng, semi, N_POINTS)
    pts_world = pts @ R.T  # R applied to each local point (row-vector convention)

    clouds = []
    # view 0: canonical camera
    clouds.append(view_points(rng, pts_world, noise=noise, keep_frac=keep_frac))
    for k in range(1, n_views):
        # each extra view = a distinct relative rotation of the object
        if k == 1:
            R2 = rand_rot(rng)
        else:
            R2 = rand_rot(rng)
        # map the second camera view back to world frame: p' = (p_world @ R2.T)
        # then keep z>0 and undo R2.T
        p2 = pts_world @ R2.T
        vis = p2[p2[:, 2] > 0.0]
        vis = vis @ R2
        vis = vis + noise * rng.normal(size=vis.shape)
        if keep_frac < 1.0 and len(vis) > 8:
            m = max(8, int(len(vis) * keep_frac))
            vis = vis[rng.choice(len(vis), size=m, replace=False)]
        clouds.append(vis)

    merged = np.vstack(clouds)
    axis, width, cond = estimate_grasp(merged)
    ang = angle_deg(axis, gt_axis)
    wrel = abs(width - gt_width) / max(gt_width, 1e-9)
    ok = bool(ang < 15.0 and wrel < 0.25)
    return {
        "angle_deg": ang,
        "width_rel_err": float(wrel),
        "success": ok,
        "cond": cond,
        "aspect_ac": float(a / max(c_ax, 1e-9)),
        "aspect_bc": float(b / max(c_ax, 1e-9)),
    }


def summarize(cases):
    ang = np.array([c["angle_deg"] for c in cases])
    wrel = np.array([c["width_rel_err"] for c in cases])
    ok = np.array([c["success"] for c in cases], dtype=float)
    return {
        "n": int(len(cases)),
        "angle_mean": float(ang.mean()),
        "angle_median": float(np.median(ang)),
        "angle_p90": float(np.percentile(ang, 90)),
        "width_rel_mean": float(wrel.mean()),
        "success_rate": float(ok.mean()),
    }


def main():
    rng = np.random.default_rng(2301)
    out = {}

    # --- Q1/Q2: view-count sweep on the full object distribution ---
    views = [1, 2, 3, 4]
    view_rows = []
    for nv in views:
        cases = [run_case(rng, nv) for _ in range(N_MAIN)]
        row = summarize(cases)
        row["n_views"] = nv
        view_rows.append(row)
    out["view_sweep"] = view_rows

    # --- Q3: stratify by aspect ratio a/c (near-isotropic = ill-conditioned) ---
    edges = [(1.0, 1.3), (1.3, 1.8), (1.8, 3.0), (3.0, 10.0)]
    strat = []
    for nv in [1, 2, 3]:
        for lo, hi in edges:
            cases = []
            for _ in range(500):
                semi = np.sort(np.exp(rng.uniform(np.log(0.4), np.log(2.0), size=3)))[::-1]
                # enforce aspect in [lo,hi] by rejection on a/c
                tries = 0
                while not (lo <= semi[0] / semi[2] <= hi) and tries < 50:
                    semi = np.sort(np.exp(rng.uniform(np.log(0.4), np.log(2.0), size=3)))[::-1]
                    tries += 1
                cases.append(run_case(rng, nv, aspect=semi))
            row = summarize(cases)
            row.update({"n_views": nv, "aspect_lo": lo, "aspect_hi": hi})
            strat.append(row)
    out["aspect_strata"] = strat

    # --- ablation: occlusion (keep_frac) with 1 view vs 2/3 views ---
    occ = []
    for kf in [1.0, 0.75, 0.5, 0.35]:
        for nv in [1, 2, 3]:
            cases = [run_case(rng, nv, keep_frac=kf) for _ in range(400)]
            row = summarize(cases)
            row.update({"keep_frac": kf, "n_views": nv})
            occ.append(row)
    out["occlusion_ablation"] = occ

    # --- noise ablation (1 view vs 2 views) ---
    noise_rows = []
    for sig in [0.0, 0.02, 0.05, 0.1]:
        for nv in [1, 2]:
            cases = [run_case(rng, nv, noise=sig) for _ in range(400)]
            row = summarize(cases)
            row.update({"noise": sig, "n_views": nv})
            noise_rows.append(row)
    out["noise_ablation"] = noise_rows

    path = "/home/runner/work/xuen/xuen/workspace/exp/u23_grasp_grammar_results.json"
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1)[:2000])
    print("saved", path)


if __name__ == "__main__":
    main()
