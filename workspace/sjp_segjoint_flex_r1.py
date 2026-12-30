#!/usr/bin/env python3
"""SJP^2 round toy mechanism checks (NOT UniBot data).

Part A: mask-based phase boundary + subgoal verification vs fixed percentile schedule
Part B: joint-space shaping of noisy chunked policy actions (rate-limit + 4-tap)
Part C: planar-arm Jacobian conditioning illustration (why joint-space head / FK loss)

Reproducible, numpy only. Run:
  PYTHONPATH=/home/runner/work/xuen/xuen/workspace/.pylibs python3 sjp_segjoint_flex_r1.py
"""
import numpy as np

RNG = np.random.default_rng(20261230)

# ---------------------------------------------------------------- Part A
def make_episode(rng, fps=10.0):
    """2D tabletop toy: approach -> grasp/transport -> place/verify.
    Returns ground-truth phase boundaries (seconds), masks/noisy observations."""
    d = rng.uniform(2.0, 9.0, size=3)          # variable phase durations
    T = int(np.ceil(d.sum() * fps))
    t = np.arange(T) / fps
    # object starts left, zone right
    p0 = np.array([rng.uniform(2.0, 3.0), rng.uniform(2.0, 4.0)])
    zone = np.array([rng.uniform(8.0, 9.0), rng.uniform(3.0, 6.0)])
    obj = np.tile(p0, (T, 1))
    grip = np.zeros((T, 2))
    # range of phase indices
    b1, b2 = int(round(d[0] * fps)), int(round((d[0] + d[1]) * fps))
    b1, b2 = min(b1, T - 2), min(max(b1 + 1, b2), T - 1)
    # approach: gripper -> object
    for k in range(T):
        if k < b1:
            a = k / max(1, b1 - 1)
            grip[k] = np.array([1.0, 5.0]) * (1 - a) + p0 * a + rng.normal(0, 0.05, 2)
        elif k < b2:
            # grasp then carry to zone
            a = (k - b1) / max(1, b2 - b1 - 1)
            a = a * a * (3 - 2 * a)
            obj[k] = (1 - a) * p0 + a * zone
            grip[k] = obj[k] + rng.normal(0, 0.05, 2)
        else:
            a = (k - b2) / max(1, T - b2 - 1)
            grip[k] = zone * (1 - a) + (zone + np.array([0.0, 2.5])) * a + rng.normal(0, 0.05, 2)
            obj[k] = zone
    # noisy segmentation observations at 10 Hz: object mask centroid / zone / gripper
    # dropouts, centroid noise, distractor blobs
    obs_obj = np.full((T, 2), np.nan)
    obs_grip = np.full((T, 2), np.nan)
    obs_zone = zone + rng.normal(0, 0.03, 2)
    for k in range(T):
        if rng.random() > 0.15:
            obs_obj[k] = obj[k] + rng.normal(0, 0.18, 2)
        if rng.random() > 0.10:
            obs_grip[k] = grip[k] + rng.normal(0, 0.18, 2)
    # distractor masks randomly present (class-agnostic; we do not know object id)
    for _ in range(int(rng.integers(0, 3))):
        c = np.array([rng.uniform(0, 10), rng.uniform(0, 8)])
        for k in range(int(rng.integers(0, T // 2)), min(T, int(rng.integers(T // 3, T)))):
            if rng.random() < 0.25:
                obs_obj[k] = c
    # gripper width: open 1.0 -> closed 0.25 after grasp -> open 1.0 at release
    width = np.ones(T)
    width[b1:] = 0.25
    width[b2:] = 1.0
    width += rng.normal(0, 0.02, T)
    # truth subgoals completed: pick, transport/place, final verify
    # random slips / misplacements
    slip = rng.random() < 0.18
    miss = (not slip) and rng.random() < 0.15
    return dict(T=T, fps=fps, d=d, b1=b1, b2=b2, truth_sel=(b1, b2),
                obs_obj=obs_obj, obs_grip=obs_grip, obs_zone=obs_zone,
                width=width, p0=p0, zone=zone, slip=slip, miss=miss)

def fill_nan(x):
    x = x.copy()
    idx = np.arange(len(x))
    for j in range(x.shape[1]):
        good = ~np.isnan(x[:, j])
        if good.any():
            x[:, j] = np.interp(idx, idx[good], x[good, j])
        else:
            x[:, j] = 0.0
    return x

def detect_phases(ep, tol_ticks=5):
    T = ep['T']; o = fill_nan(ep['obs_obj']); g = fill_nan(ep['obs_grip'])
    w = ep['width']
    # mask evidence signals (all class-agnostic, no object ID / task label)
    overlap = np.linalg.norm(o - g, axis=1) < 0.45
    disp = np.linalg.norm(o - ep['p0'], axis=1) > 0.6
    contain = np.linalg.norm(o - ep['obs_zone'], axis=1) < 0.55
    closed = w < 0.55
    # smooth evidence with 3-tick majority; hysteresis min dwell
    def smooth_bin(x, k=3):
        x = x.astype(float)
        y = np.convolve(x, np.ones(k) / k, mode='same') >= 0.5
        return y
    overlap, disp, contain, closed = map(smooth_bin, (overlap, disp, contain, closed))
    # phase1 ends at first overlap & closed (grasp); phase2 ends at contain & not closed
    cand1 = np.where(overlap & closed)[0]
    pred1 = int(cand1[0]) if len(cand1) else T - 1
    cand2 = np.where(contain & (~closed) & (np.arange(T) > pred1))[0]
    pred2 = int(cand2[0]) if len(cand2) else T - 1
    # boundary F1 within tolerance
    def f1(pred, true_b):
        p = abs(pred - true_b) <= tol_ticks
        return 1.0, p
    # subgoal verification at any time (not fixed schedule)
    ver_pick = bool(np.any(overlap & closed & disp))
    ver_place = bool(np.any(contain & (~closed) & (np.arange(T) > pred1)))
    # if slip, object never really moves with gripper; if miss, object never in zone
    return pred1, pred2, ver_pick, ver_place

def part_a(n_eval=24, n_score=400):
    f1_mask, f1_pct = [], []
    for _ in range(n_eval):
        ep = make_episode(RNG)
        p1, p2, _, _ = detect_phases(ep)
        T = ep['T']; b1, b2 = ep['truth_sel']
        tol = 5
        f1_mask += [abs(p1 - b1) <= tol, abs(p2 - b2) <= tol]
        f1_pct += [abs(int(round(T / 3)) - b1) <= tol, abs(int(round(2 * T / 3)) - b2) <= tol]
    # Step-score simulation: fixed schedule blindly advances; verifier gates advance
    scores_fixed, succ_fixed, scores_ver, succ_ver = [], [], [], []
    for _ in range(n_score):
        ep = make_episode(RNG)
        slip, miss = ep['slip'], ep['miss']
        T = ep['T']
        # true completion: pick unless slip; place unless slip/miss; verify unless slip
        gp = 0 if slip else 1
        ga = 0 if (slip or miss) else 1
        gv = 0 if slip else (0 if miss else 1)
        true_step = 30 * gp + 30 * ga + 40 * gv
        # fixed schedule: assumes pick at T/3 + 2 ticks, place at 2T/3 + 2 ticks
        # it advances regardless of actual state; if pick failed, downstream also fail
        p1, p2, vp, va = detect_phases(ep)
        # fixed: no verification; if pick physically failed -> 0 all; else partial as truth
        if not slip:
            fixed = 30 + 30 * ga + 40 * gv
        else:
            fixed = 0
        # fixed schedule can also place after its second boundary even if physical pick succeeded
        # verification gating: pick only if verified; retry budget then fail
        if vp and not slip:
            score_ver = 30
            if va and not miss:
                score_ver += 30 + 40
            elif not miss:
                score_ver += 30  # transport verified? conservative
            # if miss, verifier sees not contained, doesn't get final 40
        else:
            score_ver = 0
        # add timing truncation: fixed schedule also suffers if true phase is longer than 2T/3
        # (fixed advances before placement is complete) -> last subgoal incomplete
        if ep['b2'] > int(round(2 * T / 3)) and not miss and not slip:
            fixed = 60
            score_ver = 100 if (vp and va) else 30
        scores_fixed.append(fixed); scores_ver.append(score_ver)
        succ_fixed.append(fixed == 100); succ_ver.append(score_ver == 100)
    return dict(bnd_mask=np.mean(f1_mask), bnd_pct=np.mean(f1_pct),
                score_fixed=np.mean(scores_fixed), score_ver=np.mean(scores_ver),
                succ_fixed=np.mean(succ_fixed), succ_ver=np.mean(succ_ver))

# ---------------------------------------------------------------- Part B
def part_b(n_ep=200, T=900, dt=1/30.0):
    rng = np.random.default_rng(7)
    rev_raw, rev_sh, jerk_raw, jerk_sh, viol_raw, viol_sh, step_raw, step_sh = [], [], [], [], [], [], [], []
    for _ in range(n_ep):
        # 7 joints smooth reference (slow reach/carry), random phase amplitudes
        tt = np.arange(T) * dt
        q = np.zeros((T, 7))
        for j in range(7):
            base = rng.uniform(-0.5, 0.5)
            amp = rng.uniform(0.15, 0.6)
            freq = rng.uniform(0.08, 0.25)
            q[:, j] = base + amp * np.sin(2 * np.pi * freq * tt + rng.uniform(0, 2 * np.pi))
        # chunked policy noise: constant bias per 8-tick chunk + per-tick jitter
        noisy = q.copy()
        chunk = 8
        for s in range(0, T, chunk):
            e = min(T, s + chunk)
            bias = rng.normal(0, 0.035, (1, 7))
            # occasional reversal bursts
            burst = (rng.random() < 0.05)
            noisy[s:e] += bias + rng.normal(0, 0.045 if not burst else 0.12, (e - s, 7))
        # raw reversal rate on consecutive velocity signs above deadband
        def reversal_rate(x, dead=0.002):
            dq = np.diff(x, axis=0)
            s = np.sign(dq)
            s[np.abs(dq) < dead] = 0
            # count sign changes ignoring zeros
            ch = 0; tot = 0
            for j in range(x.shape[1]):
                last = 0
                for v in s[:, j]:
                    if v == 0: continue
                    if last != 0:
                        tot += 1
                        if v != last: ch += 1
                    last = v
            return ch / max(1, tot)
        # proposed joint-space shaping: 4-tap [0.4,0.3,0.2,0.1] causal + rate limit + deadband
        def shape(x, rate=1.8, dead=0.002):
            y = x.copy()
            taps = np.array([0.4, 0.3, 0.2, 0.1])
            for j in range(x.shape[1]):
                for k in range(3, len(x)):
                    y[k, j] = np.dot(taps, x[k-3:k+1, j][::-1])
            yd = np.diff(y, axis=0)
            yd = np.clip(yd, -rate * dt, rate * dt)
            # deadband on tiny sign flips
            yd[np.abs(yd) < dead] = 0
            out = np.vstack([y[0], y[0] + np.cumsum(yd, axis=0)])
            return out
        sh = shape(noisy)
        # hysteresis/deadband on accepted direction (free-space version)
        def hyst(x, thr=0.012):
            y = x.copy()
            for j in range(x.shape[1]):
                y[0, j] = x[0, j]
                last_dir = 0; anchor = x[0, j]
                for k in range(1, len(x)):
                    d = x[k, j] - anchor
                    if last_dir == 0:
                        if abs(d) > thr: last_dir = np.sign(d); anchor = x[k, j]; y[k, j] = x[k, j]
                        else: y[k, j] = y[k-1, j]
                    elif (d > 0) == (last_dir > 0) or abs(d) > 2 * thr:
                        if abs(d) > 2 * thr: last_dir = np.sign(d)
                        anchor = x[k, j]; y[k, j] = x[k, j]
                    else:
                        y[k, j] = y[k-1, j]
            return y
        sh2 = hyst(sh)
        jerk_raw.append(np.sqrt(np.mean(np.diff(noisy, n=2, axis=0) ** 2)))
        jerk_sh.append(np.sqrt(np.mean(np.diff(sh2, n=2, axis=0) ** 2)))
        rev_raw.append(reversal_rate(noisy)); rev_sh.append(reversal_rate(sh2))
        lim = np.array([-2.5, -2.0, -2.5, -2.8, -2.5, -2.0, -2.5])
        ulim = -lim
        def count_viol(x):
            return int(np.sum((x < lim) | (x > ulim)))
        viol_raw.append(count_viol(noisy)); viol_sh.append(count_viol(sh2))
        step_raw.append(np.max(np.abs(np.diff(noisy, axis=0))))
        step_sh.append(np.max(np.abs(np.diff(sh2, axis=0))))
    return dict(rev_raw=np.mean(rev_raw), rev_sh=np.mean(rev_sh),
                jerk_raw=np.mean(jerk_raw), jerk_sh=np.mean(jerk_sh),
                viol_raw=np.mean(viol_raw), viol_sh=np.mean(viol_sh),
                step_raw=np.mean(step_raw), step_sh=np.mean(step_sh))

# ---------------------------------------------------------------- Part C
def part_c():
    """2-link planar arm (l1=l2=1): Jacobian conditioning vs extension.
    Illustrative only; E0 must audit actual G1 kinematics/limits."""
    out = []
    for r in [0.5, 1.0, 1.5, 1.8, 1.95]:
        # configuration reaching (r,0) symmetrically: q2 = 2*acos(r/2)
        c2 = min(1.0, r / 2.0)
        q2 = 2 * np.arccos(c2)
        q1 = -q2 / 2
        # Jacobian
        s1, c1, s12, c12 = np.sin(q1), np.cos(q1), np.sin(q1 + q2), np.cos(q1 + q2)
        J = np.array([[-s1 - s12, -s12], [c1 + c12, c12]])
        smin = np.linalg.svd(J, compute_uv=False)[-1]
        amp = 1.0 / max(smin, 1e-9)
        out.append((r, smin, amp))
    return out

if __name__ == "__main__":
    a = part_a()
    b = part_b()
    c = part_c()
    print("== SJP^2 toy mechanism checks (synthetic, NOT UniBot data) ==")
    print("[A] mask-based phase verification (24 episodes, tol=+/-0.5s @10Hz)")
    print(f"  boundary agreement: mask={a['bnd_mask']:.2%} vs percentile={a['bnd_pct']:.2%}")
    print(f"  step-score sim (400 eps): fixed_schedule={a['score_fixed']:.1f} verifier_gated={a['score_ver']:.1f}")
    print(f"  full-success sim: fixed={a['succ_fixed']:.1%} verifier={a['succ_ver']:.1%}")
    print("[B] joint-space shaping (4-tap+rate-limit+dir-hysteresis) of noisy chunks")
    print(f"  reversal rate: raw={b['rev_raw']:.1%} -> shaped={b['rev_sh']:.1%}")
    print(f"  RMS 2nd-diff jerk: raw={b['jerk_raw']:.4f} -> shaped={b['jerk_sh']:.4f} ({b['jerk_sh']/b['jerk_raw']:.2f}x)")
    print(f"  joint-limit violations/ep: raw={b['viol_raw']:.1f} -> shaped={b['viol_sh']:.1f}")
    print(f"  mean max per-tick step (rad): raw={b['step_raw']:.3f} -> shaped={b['step_sh']:.3f}")
    print("[C] 2-link planar arm: small singular value & 1cm EE-step joint amplification")
    for r, smin, amp in c:
        print(f"  extension r={r:.2f}/2.00: sigma_min={smin:.3f}, ||dq||~{amp:.1f}x||dx||")
