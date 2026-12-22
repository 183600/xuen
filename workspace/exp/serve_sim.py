import numpy as np, json, itertools
rng = np.random.default_rng(0)

# Synthetic mechanistic simulation (NOT UniBot hardware):
# 2-D EE/object alignment; VLA provides coarse target with bias/noise;
# visual servo adds a bounded correction computed from image-space error with
# unknown depth (gain scaled by Zhat/Ztrue). One update per chunk; delay d chunks.
N = 2000
TOL = 0.003          # 3 mm tolerance
UMAX = 0.03          # 30 mm per chunk cap
VLA_SIGMA = 0.012    # 12 mm initial bias std (coarse VLA / grounding)
CATA_P = 0.10        # 10% catastrophic grounding error
CATA_SIG = 0.05      # 50 mm
DISTURB_T = 4        # human undo at chunk 4
DISTURB_AMP = 0.03   # 30 mm shift
T_CHUNKS = 40

def run(gain=0.4, delay=0, depth_factor=1.0, use_servo=True, use_disturb=True, seed=0):
    r = np.random.default_rng(seed)
    # initial truth: object at target; EE starts at target + VLA error
    n = len(gain) if hasattr(gain,'__len__') else None
    n = N if n is None else n
    bias = r.normal(0, VLA_SIGMA, size=(n,2))
    cat = r.random(n) < CATA_P
    bias[cat] += r.normal(0, CATA_SIG, size=(cat.sum(),2))
    # VLA opens loop to p_target + bias; let error e = p_target - p_ee = -bias
    pos = bias.copy()   # position error relative to current target (m)
    target_shift = np.zeros((n,2))
    if use_disturb:
        target_shift[:, :] = 0.0
        # target moves by DISTURB_AMP at chunk DISTURB_T
    hist_u = [np.zeros((n,2)) for _ in range(max(delay,0)+2)]
    traj_err = []
    success = np.zeros(n, dtype=bool)
    settle_time = np.full(n, np.nan)
    for k in range(T_CHUNKS):
        if use_disturb and k == DISTURB_T:
            # human moves object; relative to EE the target error jumps
            angle = r.uniform(0, 2*np.pi, n)
            pos += DISTURB_AMP*np.stack([np.cos(angle), np.sin(angle)],1)
        e = -pos  # target - ee
        err = np.linalg.norm(e, axis=1)
        traj_err.append(err.mean())
        before = err >= TOL
        if np.all(np.isnan(settle_time)):
            pass
        if use_servo:
            # image error estimated with wrong depth -> gain scaled by depth_factor = Zhat/Ztrue
            # (for a pure translation along image plane, e_est = depth_factor * e)
            u = gain * depth_factor * e
            # deadband (2 px equivalent ~0.8mm) and saturation
            mag = np.linalg.norm(u, axis=1, keepdims=True)
            u = np.where(mag < 0.0008, 0.0, u)
            u = u * np.minimum(1.0, UMAX/np.maximum(mag,1e-9))
        else:
            u = np.zeros_like(e)
        hist_u.append(u)
        # apply delayed command
        if delay == 0:
            applied = u
        else:
            applied = hist_u[-1-delay] if len(hist_u) > delay else hist_u[0]
        pos = pos + applied
        # settle time: first k with err < TOL
        now_err = np.linalg.norm(pos, axis=1)
        newly = (now_err < TOL) & np.isnan(settle_time)
        settle_time[newly] = k+1
    final_err = np.linalg.norm(pos, axis=1)
    success = final_err < TOL
    return dict(success=float(success.mean()), final_err_mean=float(final_err.mean()),
                final_err_p95=float(np.percentile(final_err,95)),
                settle_mean=float(np.nanmean(settle_time)) if np.any(~np.isnan(settle_time)) else None,
                traj_err=[float(x) for x in traj_err])

out = {}
# baseline open-loop VLA
out['open_loop'] = run(use_servo=False, seed=1)
out['open_loop_no_disturb'] = run(use_servo=False, use_disturb=False, seed=1)
# grid gain x delay (depth error 1.0)
grid = {}
for gain in [0.2,0.4,0.6,0.8]:
    for delay in [0,1,2,4]:
        res = run(gain=gain, delay=delay, depth_factor=1.0, seed=1)
        grid[f'g{gain}_d{delay}'] = {k:res[k] for k in ['success','final_err_mean','final_err_p95','settle_mean']}
# depth error at chosen gain/delay
depth_grid = {}
for df in [0.5,0.8,1.0,1.25,2.0,3.0,4.0]:
    res = run(gain=0.4, delay=1, depth_factor=df, seed=1)
    depth_grid[f'df{df}'] = {k:res[k] for k in ['success','final_err_mean','final_err_p95','settle_mean']}
# gain 0.4 delay 1 no disturbance
out['servo_g0.4_d1_no_disturb'] = run(gain=0.4, delay=1, depth_factor=1.0, use_disturb=False, seed=1)
out['servo_g0.4_d1'] = run(gain=0.4, delay=1, depth_factor=1.0, seed=1)
out['grid'] = grid
out['depth_grid'] = depth_grid
print(json.dumps(out, indent=2))
open('/tmp/opencode/serve_results.json','w').write(json.dumps(out, indent=2))
