"""ST-METRIC round-1 pilot: spatiotemporal event metrics, event anticipation,
and evaluation-protocol power on 12 real UniBot state slices."""
import glob, os, json
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

BASE = "/home/runner/work/xuen/xuen/workspace"
FILES = sorted(glob.glob(f"{BASE}/exp/unibot_states/*.npz"))
DT = 1.0 / 30.0

def smooth(x, k=5):
    if k <= 1:
        return x.copy()
    ker = np.ones(k) / k
    if x.ndim == 1:
        return np.convolve(np.pad(x, (k // 2, k - 1 - k // 2), mode="edge"), ker, mode="valid")
    return np.stack([smooth(x[:, j], k) for j in range(x.shape[1])], axis=1)

def load(path):
    d = np.load(path, allow_pickle=True)["contig"].item()
    name = os.path.basename(path).replace("G1_Dex1_", "").replace(".npz", "")
    return name, d

def arm_features(d, side):
    ee = d[f"observation.state.{side}_ee_pose_gripper_base"]
    w = d[f"observation.state.{side}_gripper"]
    pos = ee[:, :3]
    rpy = ee[:, 3:]
    vel = np.gradient(smooth(pos, 5), DT, axis=0)
    speed = np.linalg.norm(vel, axis=1)
    acc = np.gradient(smooth(speed, 5), DT)
    reg = 1e-6
    wd = np.gradient(smooth(w, 3), DT)
    return dict(pos=pos, rpy=rpy, w=w, vel=vel, speed=speed, acc=acc, wd=wd)

def hysteresis_state(w, hi=3.5, lo=1.5):
    s = np.zeros(len(w), dtype=int)  # 0 open, 1 closed
    st = 0 if w[0] > (hi + lo) / 2 else 1
    for i, v in enumerate(w):
        if st == 0 and v < lo:
            st = 1
        elif st == 1 and v > hi:
            st = 0
        s[i] = st
    return s

def detect_events(w):
    """close onset / release onset frame indices using hysteresis width state."""
    st = hysteresis_state(w)
    close = np.where((st[1:] == 1) & (st[:-1] == 0))[0] + 1
    release = np.where((st[1:] == 0) & (st[:-1] == 1))[0] + 1
    return close, release, st

# ---------------- A. spatiotemporal structure + metric quality ----------------
def audit():
    print("== A. Spatiotemporal event structure on 12 real 800-frame slices ==")
    print(f"{'task':18s} {'L_cls':>5s} {'L_rel':>5s} {'R_cls':>5s} {'R_rel':>5s} "
          f"{'L_mov%':>6s} {'pct_maxbin':>10s} {'event_maxseg':>12s} {'n_phases':>8s}")
    rows = []
    per_task = {}
    for f in FILES:
        name, d = load(f)
        rec = {}
        for side in ("left", "right"):
            ft = arm_features(d, side)
            cl, rel, st = detect_events(ft["w"])
            # found34-style percentile degeneracy: 4 quantile bins of width values
            qs = np.unique(np.quantile(ft["w"], [0.25, 0.5, 0.75]))
            bins = np.digitize(ft["w"], qs)
            maxbin = max(np.mean(bins == b) for b in np.unique(bins))
            # event-anchored canonical phases (width hysteresis + EE motion):
            # GRASP_CLOSE / RELEASE windows, HOLD_MOVE / HOLD_STOP / APPROACH / IDLE
            moving = hysteresis_state(ft["speed"], hi=0.07, lo=0.025).astype(bool)
            label = np.where(st == 1, np.where(moving, "HOLD_MOVE", "HOLD_STOP"),
                             np.where(moving, "APPROACH", "IDLE")).astype(object)
            for c in cl:
                label[c:c + 5] = "GRASP_CLOSE"
            for r in rel:
                label[r:r + 5] = "RELEASE"
            # merge consecutive equal labels into segments
            seg_id = np.zeros(len(label), dtype=int)
            seg_id[1:] = np.cumsum(label[1:] != label[:-1])
            counts = np.bincount(seg_id)
            maxseg = counts.max() / len(label)
            cover = len(np.unique(label))
            rec[side] = dict(close=cl.tolist(), release=rel.tolist(), maxbin=maxbin,
                             maxseg=maxseg, cover=cover, nstage=len(counts),
                             moving=float(moving.mean()))
            rows.append([len(cl), len(rel), maxbin, maxseg, cover, float(moving.mean())])
        # aggregate both sides for print
        l, r = rec["left"], rec["right"]
        print(f"{name:18s} {len(l['close']):5d} {len(l['release']):5d} {len(r['close']):5d} {len(r['release']):5d} "
              f"{l['moving']*100:5.1f}% {max(l['maxbin'], r['maxbin']):10.3f} "
              f"{max(l['maxseg'], r['maxseg']):12.3f} {max(l['nstage'], r['nstage']):8d}")
        per_task[name] = rec
    rows = np.array(rows)
    print(f"  median close/release events per arm-slice = {np.median(rows[:,0]):.0f}/{np.median(rows[:,1]):.0f}")
    print(f"  percentile-4bin max-bin median = {np.median(rows[:,2]):.3f}; fraction arm-slices >0.90 = {np.mean(rows[:,2] > 0.90)*100:.1f}%")
    print(f"  event-phase max-segment median = {np.median(rows[:,3]):.3f}; fraction >0.90 = {np.mean(rows[:,3] > 0.90)*100:.1f}%")
    print(f"  median distinct canonical phase types per arm-slice = {np.median(rows[:,4]):.0f}")

    # boundary stability under observation noise (20 trials): perturb width+pos with realistic noise
    rng = np.random.default_rng(0)
    shifts, count_jitter = [], []
    for f in FILES[:8]:
        name, d = load(f)
        for side in ("left", "right"):
            ft = arm_features(d, side)
            cl0, rel0, _ = detect_events(ft["w"])
            for _ in range(20):
                wn = smooth(ft["w"] + rng.normal(0, 0.05, len(ft["w"])), 3)
                cl, rel, _ = detect_events(wn)
                # match nearest baseline boundary
                for a in cl0:
                    if len(cl):
                        shifts.append(float(np.min(np.abs(cl - a))))
                count_jitter.append(abs(len(cl) - len(cl0)))
    print(f"  boundary stability: median |shift|={np.median(shifts):.1f} frames, p90={np.percentile(shifts,90):.1f}; "
          f"event-count jitter mean={np.mean(count_jitter):.2f}")

    # smoothness / reversal on actions & states (deployment anomaly indicator baseline)
    print("\n== B. Spatiotemporal consistency indicators on demos (baseline for runtime monitor) ==")
    revs, lags = [], []
    for f in FILES:
        name, d = load(f)
        for side in ("left", "right"):
            for key in ("action", "observation.state"):
                p = d[f"{key}.{side}_ee_pose_gripper_base"][:, :3]
                v = np.diff(p, axis=0)
                sp = np.linalg.norm(v, axis=1)
                m = sp > np.quantile(sp, 0.25)
                vv = v[m]
                dots = np.sum(vv[1:] * vv[:-1], axis=1)
                rev = float(np.mean(dots < 0))
                if key == "action":
                    revs.append(rev)
            a = smooth(d[f"action.{side}_gripper"], 1)
            o = smooth(d[f"observation.state.{side}_gripper"], 1)
            a = (a - a.mean()) / (a.std() + 1e-9)
            o = (o - o.mean()) / (o.std() + 1e-9)
            def cc(k):
                with np.errstate(invalid='ignore', divide='ignore'):
                    c = np.corrcoef(a[max(0, -k):len(a) - max(0, k)],
                                    o[max(0, k):len(o) - max(0, -k)])[0, 1]
                return 0.0 if not np.isfinite(c) else c
            best = max(range(-15, 16), key=cc)
            lags.append(best)
    print(f"  demo action EE direction-reversal median={np.median(revs)*100:.1f}% (TabTabTab policy 61-69%, teleop <1%)")
    print(f"  action->observed-gripper lag: median={np.median(lags):+.0f} frames, distribution={np.unique(lags, return_counts=True)}")
    return per_task

# ---------------- C. spatiotemporal event anticipation ----------------
def build_xy(d, side, H):
    ft = arm_features(d, side)
    w, pos, rpy = ft["w"], ft["pos"], ft["rpy"]
    speed, acc, wd = ft["speed"], ft["acc"], ft["wd"]
    st = hysteresis_state(w)
    onsets = np.where((st[1:] == 1) & (st[:-1] == 0))[0] + 1
    y = np.zeros(len(w), dtype=int)
    for o in onsets:
        lo, hi = max(0, o - H), o
        y[lo:hi] = 1
    # ignore frames already closed for onset prediction
    valid = st == 0
    # static frame features
    n = len(w)
    static = np.c_[w, pos, rpy]
    # instantaneous kinematics
    kin = np.c_[static, speed, acc, wd, np.r_[0, np.diff(w)] * 30.0]
    # spatiotemporal window (1 s): trends, variability, path, stage context
    W = 30
    win = []
    for t in range(n):
        lo = max(0, t - W + 1)
        sl = slice(lo, t + 1)
        ww = w[sl]
        pp = pos[sl]
        ss = speed[sl]
        dd = wd[sl]
        dw_trend = (ww[-1] - ww[0]) / max(1, len(ww) - 1)
        w_std = ww.std()
        s_mean, s_std = ss.mean(), ss.std()
        s_trend = (ss[-1] - ss[0]) / max(1, len(ss) - 1)
        dw_mean, dw_std = dd.mean(), dd.std()
        dpos = pp[-1] - pp[0]
        path = np.sum(np.linalg.norm(np.diff(pp, axis=0), axis=1)) if len(pp) > 1 else 0.0
        straight = np.linalg.norm(dpos) / (path + 1e-6)
        # temporal distance to last state change
        sid = st[sl]
        changes = np.where(np.diff(sid) != 0)[0]
        since_change = (t - (lo + changes[-1] + 1)) * DT if len(changes) else 2.0
        stage_hist = np.array([(st[sl] == 1).mean(), (ss > np.median(speed)).mean()])
        win.append([dw_trend, w_std, s_mean, s_std, s_trend, dw_mean, dw_std,
                    dpos[0], dpos[1], dpos[2], path, straight, since_change,
                    stage_hist[0], stage_hist[1]])
    win = np.array(win)
    temporal = np.c_[kin, win]
    return dict(static=static, kin=kin, temporal=temporal), y, valid, onsets

def fit_logreg(X, y, w=None, l2=1e-2):
    if w is None:
        w = np.ones(len(y))
    w = w / w.mean()
    def obj(theta):
        z = X @ theta
        p = 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))
        # weighted log loss
        loss = -np.sum(w * (y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))) / len(y)
        grad = X.T @ (w * (p - y)) / len(y) + l2 * theta
        return loss, grad
    res = minimize(obj, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B",
                   options=dict(maxiter=300))
    return res.x

def predict(X, theta):
    return 1.0 / (1.0 + np.exp(-np.clip(X @ theta, -30, 30)))

def pr_auc(y, p):
    order = np.argsort(-p)
    ys = y[order]
    tp = np.cumsum(ys)
    prec = tp / np.arange(1, len(ys) + 1)
    rec = tp / max(1, ys.sum())
    return float(np.sum(np.diff(np.r_[0, rec]) * prec))

def anticipation():
    print("\n== C. Spatiotemporal event anticipation (leave-one-task-out, observation-only) ==")
    print("   target = gripper-close onset occurs within next H frames; features are per-slice z-scored")
    data = {}
    for H in (5, 10, 15, 30):
        folds = []
        for f in FILES:
            name, d = load(f)
            for side in ("left", "right"):
                feats, y, valid, onsets = build_xy(d, side, H)
                folds.append((name, side, feats, y, valid, onsets))
        res = {k: [] for k in ("static", "kin", "temporal")}
        npos = 0
        for i, (name, side, feats, y, valid, onsets) in enumerate(folds):
            tr = [j for j in range(len(folds)) if j != i]
            # per-slice z-score, fit stats on training task slices? use per-slice stats
            # (offline metric study; transductive normalization gives temporal model fair scale)
            def norm_arr(a):
                mu = a.mean(0); sd = a.std(0); sd[sd < 1e-6] = 1.0
                return (a - mu) / sd
            ytr = np.concatenate([folds[j][3][folds[j][4]] for j in tr])
            npos += int(y[valid].sum())
            for k in ("static", "kin", "temporal"):
                Xtr = np.vstack([norm_arr(folds[j][2][k])[folds[j][4]] for j in tr])
                Xte = norm_arr(feats[k])[valid]
                yte = y[valid]
                # balance classes via inverse class frequency
                pos_rate = ytr.mean()
                w = np.where(ytr == 1, 0.5 / max(pos_rate, 1e-6), 0.5 / max(1 - pos_rate, 1e-6))
                theta = fit_logreg(Xtr, ytr, w)
                p = predict(Xte, theta)
                res[k].append((pr_auc(yte, p), len(yte)))
        print(f"  H={H:2d} frames ({H*DT:.2f}s) positives={npos}: ", end="")
        for k in ("static", "kin", "temporal"):
            ap = np.mean([a for a, _ in res[k]])
            print(f"{k}={ap:.3f} ", end="")
        print()
    # lead-time check with temporal features for one representative horizon
    print("  note: static=single-frame pose+width; kin=+velocity/accel/width-rate; temporal=+1s window trends/path/stage context")

    # D. causal lag/consistency check already in audit B

def protocol_power():
    print("\n== D. Evaluation-protocol power: why metric design matters (32 tasks x 10 trials) ==")
    N = 320
    p = 0.30
    print("  Binary success, two-sided alpha=0.05, power=0.80, unpaired MDE = (z.975+z.80)*sqrt(2p(1-p)(1-rho)/N)")
    for rho in (0.0, 0.3, 0.5, 0.7, 0.8):
        mde = (norm.ppf(0.975) + norm.ppf(0.80)) * np.sqrt(2 * p * (1 - p) * (1 - rho) / N)
        print(f"  paired-correlation rho={rho:.1f}: MDE={mde*100:5.2f} percentage points")
    # continuous dense progress / step score SD ~25
    for sd in (25.0, 15.0):
        mde = (norm.ppf(0.975) + norm.ppf(0.80)) * np.sqrt(2 * sd ** 2 / N)
        print(f"  continuous step/progress score SD={sd:.0f}: unpaired MDE={mde:.2f} points (same N=320)")
    # per-task 10 trials: binomial resolution
    se10 = np.sqrt(p * (1 - p) / 10)
    print(f"  per-task 10-trial SE at p=0.3 = {se10*100:.1f}pt; 95% CI half-width = {1.96*se10*100:.1f}pt (cannot rank individual tasks)")
    # probability of seeing 0 successes in 10 trials at p=0.3
    print(f"  P(0/10 | p=0.3) = {(0.7**10)*100:.1f}%; even a 30% task looks 'never solved' in ~1 in 35 tasks")
    # scenario random-effect: 17% flip within scene; show unpaired scenario comparison needs many scenes
    rng = np.random.default_rng(0)
    for rho in (0.0, 0.5, 0.7):
        est = []
        cov = 0
        for _ in range(5000):
            # simulate paired 320 trials baseline vs +0.05 with correlated Bernoulli via Gaussian copula
            z1 = rng.normal(size=N)
            z2 = rho * z1 + np.sqrt(max(0, 1 - rho ** 2)) * rng.normal(size=N)
            b1 = (norm.ppf(p) < z1)
            b2 = (norm.ppf(min(0.99, p + 0.05)) < z2)
            d = b2.mean() - b1.mean()
            est.append(d)
        est = np.array(est)
        print(f"  simulation rho={rho:.1f}: SD(diff)={est.std()*100:.2f}pt, 95% CI half-width~{1.96*est.std()*100:.2f}pt")

if __name__ == "__main__":
    audit()
    anticipation()
    protocol_power()
