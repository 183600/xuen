#!/usr/bin/env python3
"""B10 JL-VLA 代理仿真：关节姿态传输(JPT) + 相位证书账本(CL) + 无场景仿真修复(SRO)。

对应本轮命题与风险：
  P-B1001 传输一致性：DLS 传输在姿态扰动下的任务空间误差（并检验 λ 依赖界）
  P-B1002 证书精度：单调进度估计器的误触发/漏检（raw / sticky-max / per-phase-reset）
  P-B1003 重锚定：估计漂移 √L·σ 与逐相位重锚定 σ 的对比
  R-B1001 仿真失配：修复标签偏移、失真保真度、sysid 门控止损与下游污染
"""
import json
import numpy as np

SEED = 20261204
rng = np.random.default_rng(SEED)

N_J = 7
AXES = np.array([[0, 0, 1], [0, 1, 0], [0, 0, 1], [0, 1, 0],
                 [0, 0, 1], [0, 1, 0], [0, 0, 1]], dtype=float)
LENS = np.array([0.30, 0.08, 0.28, 0.08, 0.24, 0.08, 0.10])
NOM = np.array([0.3, 0.4, -0.5, 0.6, -0.7, 0.8, -0.3])


def rot_axis(axis, ang):
    axis = axis / (np.linalg.norm(axis) + 1e-12)
    K = np.array([[0, -axis[2], axis[1]],
                  [axis[2], 0, -axis[0]],
                  [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * (K @ K)


def fk(q):
    R = np.eye(3)
    p = np.zeros(3)
    for j in range(N_J):
        p = p + R @ np.array([0.0, 0.0, LENS[j]])
        R = R @ rot_axis(AXES[j], q[j])
    return p, R


def rvec(R):
    tr = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
    ang = np.arccos(tr)
    if ang < 1e-7:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return w * (ang / (2.0 * np.sin(ang) + 1e-12))


def jac_num(q, eps=1e-6):
    p0, R0 = fk(q)
    J = np.zeros((6, N_J))
    for j in range(N_J):
        qp = q.copy(); qp[j] += eps
        qm = q.copy(); qm[j] -= eps
        pp, Rp = fk(qp)
        pm, Rm = fk(qm)
        J[0:3, j] = (pp - pm) / (2 * eps)
        J[3:6, j] = (rvec(R0.T @ Rp) - rvec(R0.T @ Rm)) / (2 * eps)
    return J


def pose_err(p, R, tp, tR):
    return np.concatenate([tp - p, rvec(R.T @ tR)])


def dls_step(q, tp, tR, lam=0.02, max_step=0.25, rows=6):
    p, R = fk(q)
    e = pose_err(p, R, tp, tR)
    J = jac_num(q)
    if rows == 3:
        e = e[:3]
        J = J[:3]
    A = J @ J.T + (lam ** 2) * np.eye(rows)
    dq = J.T @ np.linalg.solve(A, e)
    n = np.linalg.norm(dq)
    if n > max_step:
        dq = dq * (max_step / n)
    return dq, e


def ik(q0, tp, tR, iters=80, lam=0.01):
    q = q0.copy()
    for _ in range(iters):
        dq, e = dls_step(q, tp, tR, lam=lam, max_step=0.3)
        q = q + dq
        if np.linalg.norm(e[:3]) < 1e-4 and np.linalg.norm(e[3:]) < 1e-3:
            break
    return q


def make_skills(n_skill=6, chunk=8):
    pn, Rn = fk(NOM)
    skills = []
    for _ in range(n_skill):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d) + 1e-12
        p0 = pn + rng.normal(scale=0.02, size=3)
        p1 = p0 + d * rng.uniform(0.05, 0.12)
        perp = rng.normal(size=3)
        perp -= d * (perp @ d)
        perp /= np.linalg.norm(perp) + 1e-12
        arc = rng.uniform(0.005, 0.02)
        axis = rng.normal(size=3); axis /= np.linalg.norm(axis) + 1e-12
        ang = rng.uniform(0.10, 0.40)
        pts, rots = [], []
        for t in range(chunk):
            a = t / (chunk - 1)
            s = a * a * (3 - 2 * a)
            pts.append((1 - s) * p0 + s * p1 + arc * np.sin(np.pi * a) * perp)
            rots.append(Rn @ rot_axis(axis, ang * s))
        canon = [ik(NOM, pts[t], rots[t]) for t in range(chunk)]
        skills.append({"pts": np.array(pts), "rots": rots, "canon": np.array(canon)})
    return skills


def exec_chunk(q0, skill, mode, gain, lam=0.02, rows=6, residual=None, inner=3):
    q = q0.copy()
    G = np.eye(N_J) + np.diag(gain)
    pos_err, rot_err = [], []
    for t in range(len(skill["pts"])):
        if mode == "mem":
            cmd = skill["canon"][t] - q0
            q = q + G @ cmd
        else:
            for _ in range(inner):
                dq, _e = dls_step(q, skill["pts"][t], skill["rots"][t], lam=lam, rows=rows)
                if residual is not None:
                    J = jac_num(q)
                    Pr = J.T @ np.linalg.solve(J @ J.T + (lam ** 2) * np.eye(6), J)
                    dq = dq + Pr @ (residual[0] @ q + residual[1])
                q = q + G @ dq
        p, R = fk(q)
        pos_err.append(np.linalg.norm(p - skill["pts"][t]))
        rot_err.append(np.linalg.norm(rvec(R.T @ skill["rots"][t])))
    return float(np.mean(pos_err)), float(np.mean(rot_err)), float(np.max(pos_err))


def fit_residual(skills, gain, n_train=60, lam=0.02):
    X, Y = [], []
    G = np.eye(N_J) + np.diag(gain)
    for _ in range(n_train):
        sk = skills[rng.integers(len(skills))]
        q0 = NOM + rng.normal(scale=0.35, size=N_J)
        q = q0.copy()
        for t in range(len(sk["pts"])):
            dq, _ = dls_step(q, sk["pts"][t], sk["rots"][t], lam=lam)
            J = jac_num(q)
            Pr = J.T @ np.linalg.solve(J @ J.T + (lam ** 2) * np.eye(6), J)
            r_target = np.linalg.solve(G, sk["canon"][t] - q0) - dq
            X.append(np.concatenate([q, np.ones(1)]))
            Y.append(Pr @ r_target)
            q = q + G @ dq
    X = np.array(X); Y = np.array(Y)
    lam_r = 1e-3
    A = X.T @ X + lam_r * np.eye(X.shape[1])
    W = np.linalg.solve(A, X.T @ Y)
    return W[:N_J].T, W[N_J]


def exp_jpt(skills):
    rows = []
    for sig_g in [0.0, 0.15]:
        gain = rng.normal(scale=sig_g, size=N_J) if sig_g > 0 else np.zeros(N_J)
        residual = fit_residual(skills, gain) if sig_g > 0 else None
        for sig_q in [0.0, 0.25, 0.5, 0.8]:
            agg = {}
            for mode, lam, rowsn in [("mem", 0.0, 6), ("dls_p", 0.02, 3),
                                     ("dls6", 0.02, 6), ("dls6_lam", 0.002, 6)]:
                pe, re, succ = [], [], []
                for _ in range(25):
                    sk = skills[rng.integers(len(skills))]
                    q0 = NOM + rng.normal(scale=sig_q, size=N_J)
                    p, r, mx = exec_chunk(q0, sk, mode, gain, lam=lam, rows=rowsn)
                    pe.append(p); re.append(r)
                    succ.append(1.0 if (mx < 0.02 and r < 0.15) else 0.0)
                agg[mode] = (float(np.mean(pe)), float(np.mean(re)), float(np.mean(succ)))
            pe, re, succ = [], [], []
            for _ in range(25):
                sk = skills[rng.integers(len(skills))]
                q0 = NOM + rng.normal(scale=sig_q, size=N_J)
                p, r, mx = exec_chunk(q0, sk, "dls6_res", gain, lam=0.02, residual=residual)
                pe.append(p); re.append(r)
                succ.append(1.0 if (mx < 0.02 and r < 0.15) else 0.0)
            agg["dls6_res"] = (float(np.mean(pe)), float(np.mean(re)), float(np.mean(succ)))
            rows.append({"sig_g": sig_g, "sig_q": sig_q,
                         **{k: {"pos_err": v[0], "rot_err": v[1], "succ": v[2]}
                            for k, v in agg.items()}})
    lam_scan = []
    for lam in [0.05, 0.02, 0.01, 0.002, 0.0005]:
        pe, re = [], []
        for _ in range(60):
            sk = skills[rng.integers(len(skills))]
            q0 = NOM + rng.normal(scale=0.5, size=N_J)
            p, r, _ = exec_chunk(q0, sk, "dls6", np.zeros(N_J), lam=lam)
            pe.append(p); re.append(r)
        lam_scan.append({"lam": lam, "pos_err": float(np.mean(pe)),
                         "rot_err": float(np.mean(re))})
    cond = []
    for sig_q in [0.0, 0.25, 0.5, 0.8]:
        sm = []
        for _ in range(300):
            q0 = NOM + rng.normal(scale=sig_q, size=N_J)
            s = np.linalg.svd(jac_num(q0), compute_uv=False)
            sm.append(s[-1])
        cond.append({"sig_q": sig_q, "sigma_min_mean": float(np.mean(sm)),
                     "sigma_min_p05": float(np.percentile(sm, 5))})
    return rows, lam_scan, cond


def exp_certificate():
    L, T_ph = 6, 40
    out = []
    for tau in [0.5, 0.6, 0.7, 0.8, 0.9]:
        stat = {k: {"premature": 0, "detected": 0, "n": 0, "sticky_false": 0}
                for k in ["raw", "sticky", "reset"]}
        for _ in range(400):
            bounds = [int(T_ph * (j + 1)) for j in range(L)]
            sig = np.zeros(L * T_ph)
            for t in range(L * T_ph):
                j = min(L - 1, t // T_ph)
                local = (t % T_ph) / T_ph
                ramp = 0.0 if local < 0.35 else np.clip((local - 0.35) / 0.65, 0, 1)
                sig[t] = ramp + rng.normal(scale=0.16)
            sig = np.clip(sig, -1, 1.4)
            cal = np.clip((sig - 0.35) / 0.30, 0, 1)
            for mode in ["raw", "sticky", "reset"]:
                p = 0.0
                certs = []
                for t in range(L * T_ph):
                    raw = cal[t]
                    if mode == "raw":
                        p = raw
                    elif mode == "sticky":
                        p = max(p, raw)
                    else:
                        j = t // T_ph
                        base = cal[j * T_ph]
                        p = max(p, raw) if t % T_ph else 0.0
                        p = max(p, min(1.0, base + 0.5 * (raw - base)))
                    if p >= tau:
                        certs.append(t)
                        if mode == "reset":
                            p = 0.0
                stat[mode]["n"] += 1
                if certs:
                    first = certs[0]
                    jb = min(L - 1, first // T_ph)
                    if first < bounds[jb]:
                        stat[mode]["premature"] += 1
                    if mode == "sticky" and len(certs) > 1 and certs[1] - certs[0] < 3:
                        stat[mode]["sticky_false"] += 1
                hit = sum(1 for b in bounds if any(abs(c - b) <= 3 for c in certs))
                stat[mode]["detected"] += hit
        for mode in stat:
            n = max(stat[mode]["n"], 1)
            out.append({"tau": tau, "mode": mode,
                        "premature_rate": stat[mode]["premature"] / n,
                        "recall": stat[mode]["detected"] / (n * L),
                        "sticky_false_rate": stat[mode]["sticky_false"] / n})
    return out


def exp_drift():
    out = []
    for L in [4, 8, 16]:
        for sig_e in [0.01, 0.02]:
            raw, ra = [], []
            for _ in range(4000):
                e = rng.normal(scale=sig_e, size=L)
                raw.append(abs(np.sum(e)))
                acc, cur = 0.0, 0.0
                for j in range(L):
                    cur = cur + e[j]
                    if abs(cur) > 0.03:
                        cur = 0.0
                    acc = cur
                ra.append(abs(acc))
            out.append({"L": L, "sig_e": sig_e,
                        "no_reanchor_mean_abs": float(np.mean(raw)),
                        "reanchor_mean_abs": float(np.mean(ra)),
                        "ratio": float(np.mean(ra) / (np.mean(raw) + 1e-12))})
    return out


def exp_sro():
    W = 6
    a_t, b_t = 0.90, 0.60
    out = []
    for mism in [0.0, 0.05, 0.15, 0.30]:
        a_s, b_s = a_t, b_t * (1 + mism)
        shifts, fid, gated_shift, gated_fid = [], [], [], []
        for _ in range(400):
            u = rng.normal(scale=0.5, size=W)
            y = np.zeros(W)
            for t in range(W):
                y[t] = (a_t * y[t - 1] if t else 0.0) + b_t * u[t] + rng.normal(scale=0.02)
            A_s, c_s = np.zeros((W, W)), np.zeros(W)
            for t in range(W):
                for k in range(t + 1):
                    A_s[t, k] = b_s * (a_s ** (t - k))
                c_s[t] = (a_s ** (t + 1)) * y[0]
            obs = np.array([(a_t ** (t + 1)) * y[0] + b_t * np.dot(
                [a_t ** (t - k) for k in range(t + 1)], u[:t + 1]) for t in range(W)])
            mu = 1.0
            Areg = A_s.T @ A_s + mu * np.eye(W)
            bvec = A_s.T @ (obs - c_s) + mu * u
            ur = np.linalg.solve(Areg, bvec)
            shift = float(np.linalg.norm(ur - u))
            yp = np.zeros(W)
            for t in range(W):
                yp[t] = (a_t * yp[t - 1] if t else 0.0) + b_t * ur[t]
            fid = float(np.linalg.norm(yp - obs))
            shifts.append(shift); gated_fid.append(fid)
        # sysid: 用观测序列回归 b
        num = den = 0.0
        for _ in range(200):
            u = rng.normal(scale=0.5)
            y = a_t * 0.3 + b_t * u + rng.normal(scale=0.02)
            num += u * y; den += u * u
        b_hat = num / max(den, 1e-9)
        resid = abs(b_hat - b_t)
        gate_on = resid <= 0.05
        out.append({"mismatch": mism, "label_shift_mean": float(np.mean(shifts)),
                    "true_plant_residual_mean": float(np.mean(gated_fid)),
                    "sysid_b_hat": float(b_hat), "sysid_resid": float(resid),
                    "gate_pass": bool(gate_on),
                    "gate_applied_shift": float(np.mean(shifts)) if gate_on else 0.0})
    return out


def exp_sro_downstream():
    a_t, b_t = 0.90, 0.60
    W = 6
    rows = []
    for mism in [0.0, 0.15, 0.30]:
        b_s = b_t * (1 + mism)
        def make(n, model_b, repair):
            X, Y = [], []
            for _ in range(n):
                u = rng.normal(scale=0.5, size=W)
                y = np.zeros(W)
                for t in range(W):
                    y[t] = (a_t * y[t - 1] if t else 0.0) + model_b * u[t] + rng.normal(scale=0.02)
                A_s = np.zeros((W, W))
                c_s = np.zeros(W)
                for t in range(W):
                    for k in range(t + 1):
                        A_s[t, k] = model_b * (a_t ** (t - k))
                    c_s[t] = (a_t ** (t + 1)) * y[0]
                obs = np.array([(a_t ** (t + 1)) * y[0] + model_b * np.dot(
                    [a_t ** (t - k) for k in range(t + 1)], u[:t + 1]) for t in range(W)])
                if repair:
                    mu = 1.0
                    ur = np.linalg.solve(A_s.T @ A_s + mu * np.eye(W),
                                         A_s.T @ (obs - c_s) + mu * u)
                else:
                    ur = u
                for t in range(W):
                    X.append([y[t], u[t - 1] if t else 0.0, 1.0])
                    Y.append(ur[t])
            return np.array(X), np.array(Y)
        Xc, Yc = make(4000, b_t, False)
        Xr, Yr = make(4000, b_s, True)
        Xte, Yte = make(1500, b_t, False)
        def fit(X, Y):
            A = X.T @ X + 1e-6 * np.eye(3)
            return np.linalg.solve(A, X.T @ Y)
        w0 = fit(Xc, Yc); wr = fit(Xr, Yr)
        mse0 = float(np.mean((Xte @ w0 - Yte) ** 2))
        mser = float(np.mean((Xte @ wr - Yte) ** 2))
        rows.append({"mismatch": mism, "clean_mse_orig": mse0, "clean_mse_repaired": mser,
                     "delta_ratio": mser / (mse0 + 1e-12)})
    return rows


def main():
    skills = make_skills()
    jpt_rows, lam_scan, cond = exp_jpt(skills)
    cert = exp_certificate()
    drift = exp_drift()
    sro = exp_sro()
    sro_ds = exp_sro_downstream()
    res = {"jpt": jpt_rows, "lam_scan": lam_scan, "conditioning": cond,
           "certificate": cert, "drift": drift, "sro": sro, "sro_downstream": sro_ds,
           "meta": {"seed": SEED, "n_skills": len(skills)}}
    out = "/home/runner/work/xuen/xuen/workspace/exp/b10_jpt_results.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({"lam_scan": lam_scan, "conditioning": cond,
                      "certificate": cert, "drift": drift, "sro": sro,
                      "sro_downstream": sro_ds}, ensure_ascii=False, indent=1))
    for r in jpt_rows:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
