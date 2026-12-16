"""Round-40 mechanism probes: ServoLoop (closed-loop residual servo) x SlimStack.

NOT benchmark evidence. Three blocks:
  P1  Measured one-step tracking dynamics on the official state/action logs
      (12 tasks x 2 arms x 6 EE-pose coordinates): plant gain alpha, R^2,
      parameter-budget curve (scalar / axis / side-axis / per-task / full 6x6),
      first-half -> second-half held-out R^2.
  P2  Sampled-data closed-loop check: reference trajectories are the logged
      action sequences; plant is the P1 first-order model (per-sequence alpha)
      with optional constant actuator bias b and measurement noise.  Compares
      open-loop vs P vs PI at chunk lengths Ta=1,2,4,8 and reports normalized
      tracking error, correction smoothness, and stability boundary.
  P3  Latency budget: official JPEG q95 subsampling=0 encode+decode time and
      payload by image_resize; tiny structured servo CPU call latency.
"""
from __future__ import annotations

import glob
import io
import json
import math
import os
import statistics as st
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.path.join(HERE, "unibot_states")
OUT = os.path.join(HERE, "u40_servo_results.json")


def contiguous_runs(v):
    ep = v["episode_index"]
    fr = v["frame_index"]
    s = 0
    for i in range(1, len(fr)):
        if ep[i] != ep[i - 1] or fr[i] != fr[i - 1] + 1:
            yield slice(s, i)
            s = i
    yield slice(s, len(fr))


def load_sequences():
    seqs = []
    for p in sorted(glob.glob(os.path.join(STATE_DIR, "*.npz"))):
        task = os.path.basename(p)[len("G1_Dex1_"):-len(".npz")]
        z = np.load(p, allow_pickle=True)
        v = z["contig"].item()
        for side in ("left", "right"):
            for sl in contiguous_runs(v):
                idx = np.arange(sl.start, sl.stop)
                if len(idx) < 100:
                    continue
                a = np.asarray(v[f"action.{side}_ee_pose_gripper_base"][idx], float)
                s = np.asarray(v[f"observation.state.{side}_ee_pose_gripper_base"][idx], float)
                e = a[:-1] - s[:-1]
                d = s[1:] - s[:-1]
                # per-sequence diagonal gain; clip for stability of the mechanism model
                alpha = (e * d).sum(0) / ((e * e).sum(0) + 1e-12)
                alpha = np.clip(alpha, 0.05, 0.60)
                seqs.append(dict(task=task, side=side, a=a, s=s, e=e, d=d, alpha=alpha))
    return seqs


def fit_models(seqs):
    # Fit on first half of every sequence, evaluate on second half.
    train = []
    test = []
    for q in seqs:
        n = len(q["e"])
        h = n // 2
        train.append((q["task"], q["side"], q["e"][:h], q["d"][:h]))
        test.append((q["task"], q["side"], q["e"][h:], q["d"][h:]))
    tasks = sorted(set(q["task"] for q in seqs))
    sides = ("left", "right")

    results = {}

    def eval_diag(fit_fn, name, nparams):
        # fit_fn(list of (task, side, e, d)) -> predict(e, task, side)
        pred = fit_fn(train)
        se = 0.0
        stot = 0.0
        for task, side, e, d in test:
            dhat = pred(e, task, side)
            se += float(((d - dhat) ** 2).sum())
            stot += float(((d - d.mean(0)) ** 2).sum())
        results[name] = dict(params=int(nparams), heldout_r2=round(1.0 - se / (stot + 1e-12), 4))

    # 1 global scalar
    E = np.concatenate([x[2].ravel() for x in train])
    D = np.concatenate([x[3].ravel() for x in train])
    a_scalar = float((E * D).sum() / ((E * E).sum() + 1e-12))

    def fit_scalar(tr):
        return lambda e, t, s: e * a_scalar
    eval_diag(fit_scalar, "scalar_1", 1)

    # 2 global per-coordinate axis
    E6 = np.concatenate([x[2] for x in train])
    D6 = np.concatenate([x[3] for x in train])
    a_axis = (E6 * D6).sum(0) / ((E6 * E6).sum(0) + 1e-12)

    def fit_axis(tr):
        return lambda e, t, s: e * a_axis
    eval_diag(fit_axis, "axis_6", 6)

    # 3 per-side per-axis
    a_side = {}
    for sd in sides:
        E = np.concatenate([x[2] for x in train if x[1] == sd])
        D = np.concatenate([x[3] for x in train if x[1] == sd])
        a_side[sd] = (E * D).sum(0) / ((E * E).sum(0) + 1e-12)

    def fit_side(tr):
        return lambda e, t, s: e * a_side[s]
    eval_diag(fit_side, "side_axis_12", 12)

    # 4 per-task per-side per-axis (diagonal)
    a_ts = {}
    for task in tasks:
        for sd in sides:
            rows = [x for x in train if x[0] == task and x[1] == sd]
            if not rows:
                a_ts[(task, sd)] = a_side[sd]
                continue
            E = np.concatenate([x[2] for x in rows])
            D = np.concatenate([x[3] for x in rows])
            a_ts[(task, sd)] = (E * D).sum(0) / ((E * E).sum(0) + 1e-12)

    def fit_task(tr):
        return lambda e, t, s: e * a_ts[(t, s)]
    eval_diag(fit_task, "task_side_axis_144", len(tasks) * 2 * 6)

    # 5 full 6x6 per side (cross-coupling check)
    A_side = {}
    for sd in sides:
        E = np.concatenate([x[2] for x in train if x[1] == sd])
        D = np.concatenate([x[3] for x in train if x[1] == sd])
        A_side[sd] = np.linalg.lstsq(E, D, rcond=None)[0]

    def fit_full(tr):
        return lambda e, t, s: e @ A_side[s]
    eval_diag(fit_full, "full_6x6_side_72", 72)

    # 6 low-rank truncations of the per-side 6x6 map (parameter count = rank*(6+6)-rank^2 per side)
    for r in (1, 2, 3, 4, 5):
        Ar = {}
        for sd in sides:
            U, S, Vt = np.linalg.svd(A_side[sd])
            Ar[sd] = (U[:, :r] * S[:r]) @ Vt[:r, :]

        def fit_lr(tr, Ar=Ar):
            return lambda e, t, s: e @ Ar[s]
        eval_diag(fit_lr, f"lowrank_rank{r}_side", 2 * (6 * r + 6 * r - r * r))

    # in-sample per-sequence alpha R^2 and summary
    r2s = []
    for q in seqs:
        pred = q["e"] * q["alpha"]
        se = ((q["d"] - pred) ** 2).sum()
        stot = ((q["d"] - q["d"].mean(0)) ** 2).sum()
        r2s.append(1.0 - se / (stot + 1e-12))
    alpha_mat = np.array([q["alpha"] for q in seqs])
    results["fit_summary"] = dict(
        n_sequences=len(seqs),
        n_tasks=len(tasks),
        median_alpha_by_coord=[round(float(x), 4) for x in np.median(alpha_mat, 0)],
        p10_alpha_by_coord=[round(float(x), 4) for x in np.percentile(alpha_mat, 10, 0)],
        p90_alpha_by_coord=[round(float(x), 4) for x in np.percentile(alpha_mat, 90, 0)],
        in_sample_r2_mean=round(float(np.mean(r2s)), 4),
        in_sample_r2_median=round(float(np.median(r2s)), 4),
        left_vs_right_median_alpha=[
            [round(float(x), 4) for x in np.median(alpha_mat[[q["side"] == "left" for q in seqs]], 0)],
            [round(float(x), 4) for x in np.median(alpha_mat[[q["side"] == "right" for q in seqs]], 0)],
        ],
    )
    return results, seqs


def sim_controller(seq, Ta=1, Kp=0.0, Ki=0.0, bias=0.0, noise_sd=0.0, seed=0,
                   clip_frac=0.5, nsteps=250):
    """Sampled-data servo simulation on one logged reference trajectory.

    Plant: x_{t+1} = x_t + alpha * (u_t + bias - x_t) + noise.
    Controller observes x only at chunk boundaries k = 0, Ta, 2Ta, ...:
        c_k = Kp * (r_k - x_k) + Ki * I_k,  I_{k+1} = I_k + (r_k - x_k) * Ta
    applied to the whole chunk u_{k+j} = r_{k+j} + c_k.
    Tracking error is normalized per coordinate by RMS(reference) to mix m and rad.
    """
    a = seq["a"]
    alpha = seq["alpha"]
    n = min(len(a) - 1, nsteps)
    if n < 20:
        return None
    rng = np.random.default_rng(seed)
    # normalize each coordinate by RMS reference so 6 coords are comparable
    scale = np.sqrt((a[:n] ** 2).mean(0)) + 1e-9
    r = a[:n] / scale
    al = alpha
    b = bias  # bias is already dimensionless fraction of ref RMS * scale? handled caller
    x = seq["s"][0] / scale
    I = np.zeros(6)
    clip = clip_frac
    corr = np.zeros(6)
    errs = np.empty((n, 6))
    max_step = 0.0
    max_corr = 0.0
    diverged = False
    for k in range(0, n, Ta):
        # boundary observation
        e0 = r[k].copy() if k < n else r[-1]
        c = Kp * (r[k] - x) + Ki * I
        c = np.clip(c, -clip, clip)
        I = I + (r[k] - x) * Ta
        I = np.clip(I, -clip / max(Ki, 1e-9) if Ki > 0 else 0, clip / max(Ki, 1e-9) if Ki > 0 else 0)
        for j in range(Ta):
            t = k + j
            if t >= n:
                break
            u_prev = r[t] + corr
            u = r[t] + c
            if t > 0:
                max_step = max(max_step, float(np.max(np.abs(u - u_prev))))
            corr = c.copy()
            nz = rng.normal(0.0, noise_sd, 6) if noise_sd > 0 else 0.0
            x = x + al * (u + b - x) + nz
            errs[t] = x - r[t]
            max_corr = max(max_corr, float(np.max(np.abs(c))))
            if not np.all(np.isfinite(x)) or np.max(np.abs(x)) > 50.0:
                diverged = True
                break
        if diverged:
            break
    if diverged:
        return dict(rmse=float("inf"), diverged=True)
    rmse = float(np.sqrt((errs[:n] ** 2).mean()))
    return dict(rmse=rmse, diverged=False,
                max_step=max_step, max_corr=max_corr)


def closed_loop_check(seqs):
    # use first 250 steps of each contiguous run; two bias settings:
    # b=0 (model-fit only) and b=0.15*RMS (declared constant actuator offset).
    configs = []
    for Ta in (1, 2, 4, 8):
        for Kp in (0.0, 0.5, 1.0, 2.0):
            for Ki in (0.0, 0.2):
                configs.append((Ta, Kp, Ki))
    out = {}
    for bias_frac in (0.0, 0.15):
        rows = []
        for Ta, Kp, Ki in configs:
            rmses = []
            steps = []
            corrs = []
            ndiv = 0
            for i, q in enumerate(seqs):
                # bias vector proportional to per-coordinate RMS reference
                a = q["a"]
                n = min(len(a) - 1, 250)
                scale = np.sqrt((a[:n] ** 2).mean(0)) + 1e-9
                b = bias_frac * np.ones(6)  # in normalized coordinates
                r = sim_controller(q, Ta=Ta, Kp=Kp, Ki=Ki, bias=b, nsteps=250)
                if r is None:
                    continue
                if r["diverged"]:
                    ndiv += 1
                else:
                    rmses.append(r["rmse"])
                    steps.append(r["max_step"])
                    corrs.append(r["max_corr"])
            rows.append(dict(
                Ta=Ta, Kp=Kp, Ki=Ki,
                mean_nrmse=round(float(np.mean(rmses)), 4) if rmses else None,
                median_nrmse=round(float(np.median(rmses)), 4) if rmses else None,
                n_diverged=ndiv,
                mean_max_step=round(float(np.mean(steps)), 3) if steps else None,
                mean_max_corr=round(float(np.mean(corrs)), 3) if corrs else None,
            ))
        out[f"bias_frac_{bias_frac}"] = rows
    return out


def stability_bound(alpha=0.2, dmax=6):
    # P-only scalar loop with d extra delay steps:
    # lambda^(d+1) - (1-alpha) lambda^d + alpha*K = 0
    # scan K for all roots inside unit circle.
    res = {}
    for d in range(0, dmax + 1):
        lo, hi = 0.0, 10.0
        kmax = 0.0
        # fine scan for first instability (K >= 0)
        Ks = np.linspace(0.0, 12.0, 24001)
        for K in Ks:
            coeffs = np.zeros(d + 2)
            coeffs[0] = 1.0
            coeffs[1] = -(1.0 - alpha)
            coeffs[-1] += alpha * K
            roots = np.roots(coeffs)
            if np.max(np.abs(roots)) < 1.0:
                kmax = float(K)
            else:
                break
        res[str(d)] = round(kmax, 3)
    return res


def jpeg_benchmark():
    rng = np.random.default_rng(7)
    h, w = 480, 640
    yy, xx = np.mgrid[0:h, 0:w]
    base = np.stack([
        (xx / w * 255),
        (yy / h * 255),
        ((xx + yy) / (h + w) * 255),
    ], axis=-1).astype(np.float32)
    base += rng.normal(0, 12, base.shape)
    base = np.clip(base, 0, 255).astype(np.uint8)
    out = {}
    for hh, ww in ((480, 640), (240, 320), (160, 240), (120, 160)):
        im = Image.fromarray(base, mode="RGB")
        if (hh, ww) != (h, w):
            im = im.resize((ww, hh), Image.Resampling.BILINEAR)
        enc_ms = []
        dec_ms = []
        sizes = []
        for _ in range(25):
            t0 = time.perf_counter()
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=95, subsampling=0)
            blob = buf.getvalue()
            t1 = time.perf_counter()
            arr = np.asarray(Image.open(io.BytesIO(blob)).convert("RGB"))
            t2 = time.perf_counter()
            assert arr.shape == (hh, ww, 3)
            enc_ms.append((t1 - t0) * 1e3)
            dec_ms.append((t2 - t1) * 1e3)
            sizes.append(len(blob))
        out[f"{hh}x{ww}"] = dict(
            payload_kb=round(float(np.median(sizes)) / 1024.0, 1),
            encode_ms_p50=round(float(np.median(enc_ms)), 2),
            decode_ms_p50=round(float(np.median(dec_ms)), 2),
            encode_ms_p95=round(float(np.percentile(enc_ms, 95)), 2),
            decode_ms_p95=round(float(np.percentile(dec_ms, 95)), 2),
        )
    # per-call totals for 4 native/resized cameras
    for key, label, ncam in (
        ("480x640", "4cam_native", 4),
        ("240x320", "4cam_240x320", 4),
        ("160x240", "4cam_160x240", 4),
        ("480x640", "1cam_native", 1),
    ):
        r = out[key]
        per = r["encode_ms_p50"] + r["decode_ms_p50"]
        out[label] = dict(
            wire_payload_mb=round(r["payload_kb"] * ncam / 1024.0, 3),
            jpeg_roundtrip_ms_p50=round(per * ncam, 2),
            jpeg_roundtrip_ms_p95_est=round((r["encode_ms_p95"] + r["decode_ms_p95"]) * ncam, 2),
        )
    return out


def servo_latency_benchmark():
    # tiny structured servo: two 7-DoF arms + 2 grippers = 16D, diagonal gains
    d = 16
    Kp = np.ones(d) * 0.8
    Ki = np.ones(d) * 0.05
    e = np.zeros(d)
    I = np.zeros(d)
    last = np.zeros(d)
    r = np.ones(d) * 0.1
    lat = []
    for _ in range(100000):
        t0 = time.perf_counter()
        e = r - last
        I = np.clip(I + 0.0333 * e, -0.3, 0.3)
        u = np.clip(r + Kp * e + Ki * I, -0.5, 0.5)
        du = u - last
        u = last + np.clip(du, -0.05, 0.05)
        last = u
        t1 = time.perf_counter()
        lat.append((t1 - t0) * 1e6)
    return dict(
        dim=d,
        mean_us=round(float(np.mean(lat)), 2),
        p50_us=round(float(np.percentile(lat, 50)), 2),
        p99_us=round(float(np.percentile(lat, 99)), 2),
        n=len(lat),
    )


def main():
    seqs = load_sequences()
    fit, _ = fit_models(seqs)
    cl = closed_loop_check(seqs)
    res = dict(
        note="synthetic/sampled-data mechanism check on official UniBot-V1 state/action logs; not benchmark evidence",
        P1_dynamics=fit,
        P2_closed_loop=cl,
        P2_stability_Kmax_alpha02=stability_bound(0.2),
        P2_stability_Kmax_alpha03=stability_bound(0.3),
        P3_jpeg=jpeg_benchmark(),
        P3_servo_latency=servo_latency_benchmark(),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2)[:6000])


if __name__ == "__main__":
    main()
