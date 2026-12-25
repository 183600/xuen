import json, math
import numpy as np

rng = np.random.default_rng(7)

# ---------- Simulation 1: ego-motion-compensated change detection ----------
H, W = 96, 128
f = 80.0
K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.0]])
Kinv = np.linalg.inv(K)

# textured world plane z=0, coordinates in [-1.5,1.5]
tex_res = 512
tex = rng.normal(0.5, 0.18, (tex_res, tex_res, 3))
# smooth a bit
for _ in range(2):
    tex = (tex + np.roll(tex,1,0) + np.roll(tex,-1,0) + np.roll(tex,1,1) + np.roll(tex,-1,1))/5
tex = np.clip(tex, 0, 1)

def rot(yaw, pitch, roll):
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    Ry = np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
    Rx = np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]])
    Rz = np.array([[cr,-sr,0],[sr,cr,0],[0,0,1]])
    return Rz @ Rx @ Ry

def render(R, t, obj_xy):
    # camera pose: world -> cam: Xc = R Xw + t
    # for each pixel, ray in cam, transform to world, intersect z=0
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    rays_c = np.stack([(u - W/2)/f, (v - H/2)/f, np.ones_like(u)], axis=-1)
    rays_w = rays_c @ R  # R^T applied to row vectors
    C = -R.T @ t
    plane_z = 1.0
    s = (plane_z - C[2]) / (rays_w[...,2] + 1e-9)
    P = C[None,None,:] + s[...,None] * rays_w
    X, Y = P[...,0], P[...,1]
    # sample texture
    tx = np.clip(((X + 1.5)/3.0 * (tex_res-1)).astype(int), 0, tex_res-1)
    ty = np.clip(((Y + 1.5)/3.0 * (tex_res-1)).astype(int), 0, tex_res-1)
    img = tex[ty, tx].copy()
    # object: disk radius 0.13 at obj_xy, colored red-ish
    d2 = (X - obj_xy[0])**2 + (Y - obj_xy[1])**2
    mask = d2 < 0.13**2
    img[mask] = np.array([0.85, 0.15, 0.12])
    return img, mask

def homography(R, t):
    # world plane z=0 -> image
    plane_z = 1.0
    return K @ np.column_stack([R[:,0], R[:,1], R[:,2]*plane_z + t])

def warp_prev_to_curr(img_prev, Hprev, Hcurr):
    Hpc = Hcurr @ np.linalg.inv(Hprev)
    Hcp = np.linalg.inv(Hpc)
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    pts = np.stack([u, v, np.ones_like(u)], axis=-1).reshape(-1,3).T
    q = Hcp @ pts
    q = q[:2] / (q[2:3] + 1e-9)
    qx = np.clip(np.round(q[0]).astype(int), 0, W-1).reshape(H,W)
    qy = np.clip(np.round(q[1]).astype(int), 0, H-1).reshape(H,W)
    return img_prev[qy, qx]

def gray(img):
    return img.mean(axis=-1)

# calibration: ego-motion only, no object move
R0 = rot(0, 0, 0); t0 = np.array([0.0, 0.0, 0.0])
obj0 = np.array([0.15, -0.05])
img0, mask0 = render(R0, t0, obj0)
H0 = homography(R0, t0)

naive_cal, comp_cal = [], []
for i in range(40):
    R1 = rot(rng.normal(0, 0.035), rng.normal(0, 0.02), rng.normal(0, 0.02))
    t1 = t0 + rng.normal(0, 0.025, 3)
    img1, _ = render(R1, t1, obj0)
    H1 = homography(R1, t1)
    warped = warp_prev_to_curr(img0, H0, H1)
    naive_cal.append(np.abs(gray(img1) - gray(img0)))
    comp_cal.append(np.abs(gray(img1) - gray(warped)))
naive_cal = np.stack(naive_cal); comp_cal = np.stack(comp_cal)
thr_naive = np.quantile(naive_cal, 0.99)
thr_comp = np.quantile(comp_cal, 0.99)

# evaluation: ego-motion + object move
naive_det, comp_det, naive_fp, comp_fp = [], [], [], []
for i in range(40):
    R1 = rot(rng.normal(0, 0.035), rng.normal(0, 0.02), rng.normal(0, 0.02))
    t1 = t0 + rng.normal(0, 0.025, 3)
    obj1 = obj0 + rng.normal(0, 0.06, 2)
    img1, mask1 = render(R1, t1, obj1)
    H1 = homography(R1, t1)
    warped = warp_prev_to_curr(img0, H0, H1)
    rn = np.abs(gray(img1) - gray(img0))
    rc = np.abs(gray(img1) - gray(warped))
    # object moved: union of old/new object region is "change" region
    change = mask0 | mask1
    naive_det.append((rn[change] > thr_naive).mean())
    comp_det.append((rc[change] > thr_comp).mean())
    bg = ~change
    naive_fp.append((rn[bg] > thr_naive).mean())
    comp_fp.append((rc[bg] > thr_comp).mean())

sim1 = {
    "threshold_naive": float(thr_naive),
    "threshold_comp": float(thr_comp),
    "naive_detection_rate": float(np.mean(naive_det)),
    "comp_detection_rate": float(np.mean(comp_det)),
    "naive_bg_fpr": float(np.mean(naive_fp)),
    "comp_bg_fpr": float(np.mean(comp_fp)),
    "cal_fpr_naive": float((naive_cal > thr_naive).mean()),
    "cal_fpr_comp": float((comp_cal > thr_comp).mean()),
}

# ---------- Simulation 2: active view planning under occlusion ----------
# target theta in 2D; candidate viewpoints with (visibility quality, occlusion prob, cost)
# fixed nominal view v0; NBV picks argmax IG - lambda*cost
M = 6
# view 0: nominal, moderate occlusion, low cost
# views 1..5: varying quality/cost; some high occlusion
vis = np.array([0.55, 0.35, 0.80, 0.90, 0.65, 0.75])
p_occ = np.array([0.35, 0.55, 0.15, 0.05, 0.25, 0.10])
cost = np.array([0.0, 0.05, 0.15, 0.25, 0.10, 0.20])
sigma0 = 0.20
sigma_obs = 0.08
lam = 0.8
eps = 0.08

def ig(v):
    # expected information gain (nats) for one view
    prec0 = 1/sigma0**2
    prec_obs = (1-p_occ[v]) * vis[v] / sigma_obs**2
    post = 1/(prec0 + prec_obs)
    return 0.5*math.log(sigma0**2/post)

igs = np.array([ig(v) for v in range(M)])
score = igs - lam*cost
v_nbv = int(np.argmax(score))

def eval_policy(policy, n=4000):
    succ = 0; post_vars = []
    for _ in range(n):
        theta = rng.normal(0, sigma0, 2)
        # policy returns list of views to observe (sequential)
        views = policy()
        prec = 1/sigma0**2
        for v in views:
            if rng.random() > p_occ[v]:
                prec += vis[v]/sigma_obs**2
        post_var = 1/prec
        post_vars.append(post_var)
        # posterior mean error ~ N(0, post_var) per dim; success if both dims within eps
        err = rng.normal(0, math.sqrt(post_var), 2)
        if np.all(np.abs(err) < eps):
            succ += 1
    return succ/n, float(np.mean(post_vars))

# fixed nominal single view
s_fixed, v_fixed = eval_policy(lambda: [0])
# NBV single view
s_nbv, v_nbv_post = eval_policy(lambda: [v_nbv])
# two-stage: NBV then if needed a second best view (simulate by always taking top-2 distinct)
order = np.argsort(-score)
s_two, v_two = eval_policy(lambda: [int(order[0]), int(order[1])])

sim2 = {
    "info_gain": [float(x) for x in igs],
    "cost": [float(x) for x in cost],
    "score": [float(x) for x in score],
    "nbv_view": v_nbv,
    "fixed_success": s_fixed,
    "nbv_success": s_nbv,
    "two_view_success": s_two,
    "fixed_post_var": v_fixed,
    "nbv_post_var": v_nbv_post,
    "two_view_post_var": v_two,
}

out = {"sim1_ego_motion_change_detection": sim1, "sim2_active_view_planning": sim2}
print(json.dumps(out, indent=2, ensure_ascii=False))
with open('/home/runner/work/xuen/xuen/workspace/exp/embodied_perception_results.json','w') as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
