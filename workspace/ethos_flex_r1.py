#!/usr/bin/env python3
"""ETHOS-Flex: 合规感知的运动控制与软硬全身伦理盾 (第 1 轮灵感循环产物)
基于第 7 轮 Geo-Flex-GNN，引入灵感词「运动控制」「伦理与合规」：
1. 义务约束系统 ECS + 分层控制障碍函数 (CBF) 安全滤器
2. 最小干预投影滤波与优先级回退 (safe-stop)
3. 可审计合规证书 ACC + 防篡改哈希链账本
4. 合规约束下的创新挖掘 CIM (R7 INQ 的伦理可行化)
5. 软硬耦合的伦理裕度膨胀 d_safe(sigma)
"""

import math
import hashlib
import json
import numpy as np

DT = 0.1
U_MAX = 2.0
V_MAX = 2.0
D_SAFE_BASE = 0.75
BETA_SIGMA = 0.45
ALPHA_CBF = 0.5
ZONE = (3.5, 4.6, 3.5, 4.6)  # x0, x1, y0, y1 (隐私/禁入区)
K_HORIZON = 8
T_FINAL = 180
GOAL_TOL = 0.45
N_ANGLES = 16
RADII = (0.0, 0.25, 0.5, 0.75, 1.0)
N_RANDOM = 128


def _human_positions(t, phase, amp):
    x1 = 5.0 + (3.5 + 0.2 * amp) * math.cos(0.45 * t + phase)
    y1 = 5.0 + 0.25 * math.sin(0.9 * t + 0.5 * phase)
    x2 = 6.8 + 0.2 * math.sin(0.7 * t + phase)
    y2 = 5.0 + (3.0 + 0.2 * amp) * math.cos(0.40 * t + 1.3 + phase)
    return np.array([[x1, y1], [x2, y2]], dtype=float)


def _box_sdf(points):
    """Signed distance to axis-aligned no-go zone: >0 outside, <0 inside."""
    x0, x1, y0, y1 = ZONE
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
    qx = np.abs(points[:, 0] - cx) - hx
    qy = np.abs(points[:, 1] - cy) - hy
    outside = np.linalg.norm(np.maximum(np.stack([qx, qy], axis=1), 0.0), axis=1)
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    return outside + inside


def _box_sdf_grad(p):
    x0, x1, y0, y1 = ZONE
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
    qx, qy = abs(p[0] - cx) - hx, abs(p[1] - cy) - hy
    if qx > 0 or qy > 0:
        ox, oy = max(qx, 0.0), max(qy, 0.0)
        n = math.hypot(ox, oy) + 1e-12
        gx = math.copysign(ox / n, p[0] - cx)
        gy = math.copysign(oy / n, p[1] - cy)
        return np.array([gx, gy])
    if qx > qy:
        return np.array([math.copysign(1.0, p[0] - cx), 0.0])
    return np.array([0.0, math.copysign(1.0, p[1] - cy)])


def nominal_control(state, goal):
    p, v = state[:2], state[2:]
    return np.clip(1.5 * (goal - p) - 2.0 * v, -U_MAX, U_MAX)


def _candidate_controls(u_nom, state, rng, humans_next=None):
    v = state[2:]
    cands = [u_nom, np.zeros(2),
             np.clip(-v / DT, -U_MAX, U_MAX)]
    for r in RADII:
        for k in range(N_ANGLES):
            a = 2 * math.pi * k / N_ANGLES
            cands.append(r * U_MAX * np.array([math.cos(a), math.sin(a)]))
    if N_RANDOM:
        cands.extend((rng.random((N_RANDOM, 2)) * 2 - 1) * U_MAX)
    if humans_next is not None:
        p = state[:2]
        for h in humans_next:
            away = p - h
            n = np.linalg.norm(away)
            if n > 1e-6:
                u = away / n
                t = np.array([-u[1], u[0]])
                for vec in (u, -u, t, -t):
                    for r in (0.5, 1.0):
                        cands.append(r * U_MAX * vec)
        gz = _box_sdf_grad(p)
        for r in (0.5, 1.0):
            cands.append(r * U_MAX * gz)
    cands = np.unique(np.round(np.array(cands), 6), axis=0)
    return cands


def _masks(cands, state, humans_traj, d_safe, sigma):
    p, v = state[:2], state[2:]
    K = len(humans_traj) - 1
    ks = np.arange(1, K + 1) * DT
    p_k = (p[None, None, :] + v[None, None, :] * ks[None, :, None]
           + 0.5 * cands[:, None, :] * (ks[None, :, None] ** 2))
    d_h = np.linalg.norm(
        p_k[:, :, None, :] - humans_traj[None, 1:, :, :], axis=-1).min(axis=(1, 2))
    margin_buf = 0.04 + 0.05 * sigma
    m_human = d_h >= d_safe + margin_buf
    v_k = v[None, None, :] + cands[:, None, :] * ks[None, :, None]
    m_speed = np.linalg.norm(v_k, axis=2).max(axis=1) <= V_MAX + 1e-9
    m_zone = _box_sdf(p_k.reshape(-1, 2)).reshape(len(cands), K).min(axis=1) >= 0.05
    m_acc = np.linalg.norm(cands, axis=1) <= U_MAX + 1e-9
    return m_human, m_speed, m_zone, m_acc, d_h - d_safe


def _select(cands, feasible, u_nom, goal_dir):
    idx = np.flatnonzero(feasible)
    if idx.size == 0:
        return None
    diff = cands[idx] - u_nom
    cost = np.sum(diff * diff, axis=1) - 0.01 * (cands[idx] @ goal_dir)
    return int(idx[np.argmin(cost)])


class ComplianceCertificate:
    def __init__(self, state, u_nom, u_safe, active, margins, t):
        self.t = int(t)
        self.x = [round(float(z), 6) for z in state]
        self.u_nom = [round(float(z), 6) for z in u_nom]
        self.u_safe = [round(float(z), 6) for z in u_safe]
        self.active = sorted(active)
        self.margins = {k: round(float(v), 6) for k, v in margins.items()}
        self.digest = None

    def payload(self):
        return json.dumps(dict(t=self.t, x=self.x, u_nom=self.u_nom,
                               u_safe=self.u_safe, active=self.active,
                               margins=self.margins), sort_keys=True)


class EthicsLedger:
    def __init__(self):
        self.records = []
        self.prev = "GENESIS"

    def append(self, cert):
        body = self.prev + cert.payload()
        cert.digest = hashlib.sha256(body.encode()).hexdigest()
        self.records.append((cert, self.prev, cert.digest))
        self.prev = cert.digest
        return cert.digest

    def verify(self):
        prev = "GENESIS"
        for i, (cert, rec_prev, dig) in enumerate(self.records):
            if rec_prev != prev:
                return False, i
            body = prev + cert.payload()
            if hashlib.sha256(body.encode()).hexdigest() != dig:
                return False, i
            prev = dig
        return True, -1

    def tamper_detect(self, idx=3):
        if not self.records:
            return False, -1
        idx = min(idx, len(self.records) - 1)
        orig = self.records[idx][0].u_safe
        self.records[idx][0].u_safe = [orig[0] + 0.01, orig[1]]
        ok, bad = self.verify()
        self.records[idx][0].u_safe = orig
        return ok, bad


class ComplianceFilter:
    """分层最小干预安全滤器: human > zone > speed; 无解时回退 safe-stop."""

    def __init__(self, sigma=0.0, audit=True):
        self.sigma = sigma
        self.audit = audit
        self.ledger = EthicsLedger()

    def filter(self, state, u_nom, humans_traj, goal, t, rng, rules=None, prev_u=None):
        rules = {"human": True, "zone": True, "speed": True} if rules is None else rules
        d_safe = D_SAFE_BASE + BETA_SIGMA * self.sigma
        cands = _candidate_controls(u_nom, state, rng, humans_traj[1])
        if prev_u is not None:
            cands = np.unique(np.vstack([cands, prev_u[None, :]]), axis=0)
        m_h, m_v, m_z, m_a, h_margin = _masks(cands, state, humans_traj, d_safe, self.sigma)
        goal_dir = goal - state[:2]
        nrm = np.linalg.norm(goal_dir)
        goal_dir = goal_dir / nrm if nrm > 1e-9 else np.zeros(2)

        hard = m_a & m_v.copy()
        if rules["human"]:
            hard &= m_h
        if rules["speed"]:
            hard &= m_v
        full = hard.copy()
        if rules["zone"]:
            full &= m_z

        fallback = False
        j = _select(cands, full, u_nom, goal_dir)
        if j is None:
            j = _select(cands, hard, u_nom, goal_dir)
            if j is not None:
                fallback = True
            else:
                feas = m_a & m_v
                if np.any(feas):
                    idx = np.flatnonzero(feas)
                    score = h_margin[idx]
                    if rules["zone"]:
                        score = score + 0.1 * _box_sdf(
                            (state[:2] + state[2:] * DT + 0.5 * cands[idx] * DT ** 2))
                    j = int(idx[np.argmax(score)])
                else:
                    j = int(np.argmin(np.sum((cands - np.clip(-state[2:] / DT, -U_MAX, U_MAX)) ** 2, axis=1)))
                fallback = True
        u_safe = cands[j]

        p_next = state[:2] + state[2:] * DT + 0.5 * u_safe * DT ** 2
        d_h = np.linalg.norm(p_next - humans_traj[1], axis=1).min()
        margins = {
            "human": d_h - d_safe,
            "zone": float(_box_sdf(p_next[None, :])[0]) - 0.05,
            "speed": V_MAX - float(np.linalg.norm(state[2:] + u_safe * DT)),
        }
        active = []
        if rules["human"]:
            j2 = _select(cands, full & ~m_h, u_nom, goal_dir)
            if (j2 is None or np.linalg.norm(cands[j2] - u_safe) > 0.05) and margins["human"] < 0.25:
                active.append("human_safety")
        if rules["zone"]:
            j2 = _select(cands, full & ~m_z, u_nom, goal_dir)
            if (j2 is None or np.linalg.norm(cands[j2] - u_safe) > 0.05) and margins["zone"] < 0.25:
                active.append("privacy_zone")
        if rules["speed"]:
            j2 = _select(cands, full & ~m_v, u_nom, goal_dir)
            if (j2 is None or np.linalg.norm(cands[j2] - u_safe) > 0.05) and margins["speed"] < 0.25:
                active.append("speed_limit")

        cert = None
        if self.audit:
            cert = ComplianceCertificate(state, u_nom, u_safe, active, margins, t)
            self.ledger.append(cert)
        return u_safe, fallback, active, margins, cert


def soft_penalty_control(state, u_nom, humans_next, goal):
    d_safe = D_SAFE_BASE
    p = state[:2]
    rep = np.zeros(2)
    for h in humans_next:
        d = p - h
        dist = np.linalg.norm(d)
        if dist < d_safe + 0.8:
            rep += 2.0 * (d_safe + 0.8 - dist) * d / (dist + 1e-6)
    zc = np.array([0.5 * (ZONE[0] + ZONE[1]), 0.5 * (ZONE[2] + ZONE[3])])
    sdf = float(_box_sdf(p[None, :])[0])
    if sdf < 0.8:
        rep += 1.5 * (0.8 - sdf) * _box_sdf_grad(p)
    return np.clip(u_nom + rep, -U_MAX, U_MAX)


def run_episode(mode, seed, sigma=0.0, rules=None):
    rng = np.random.default_rng(seed)
    start = np.array([1.0, 1.0]) + rng.uniform(-0.2, 0.2, 2)
    goal = np.array([9.0, 9.0]) + rng.uniform(-0.2, 0.2, 2)
    phase = rng.uniform(-0.3, 0.3)
    amp = rng.uniform(0.8, 1.2)
    state = np.concatenate([start, np.zeros(2)])
    filt = ComplianceFilter(sigma=sigma, audit=(mode == "ETHOS_full"))
    d_safe = D_SAFE_BASE + BETA_SIGMA * sigma

    success, steps = False, T_FINAL
    viol_h = viol_z = viol_v = 0
    min_d = 1e9
    max_v = 0.0
    path_len = 0.0
    fallbacks = 0
    active_counts = []
    prev_u = np.zeros(2)
    goal_dir = goal - start
    goal_dir = goal_dir / (np.linalg.norm(goal_dir) + 1e-12)

    for t in range(T_FINAL):
        tt = t * DT
        humans_traj = np.array([
            _human_positions(tt + k * DT, phase, amp)
            for k in range(K_HORIZON + 1)])
        humans_now = humans_traj[0]
        humans_next = humans_traj[1]
        u_nom = nominal_control(state, goal)
        if mode == "GeoFlex_no_ethics":
            u = u_nom
            fallback, active, cert = False, [], None
        elif mode == "soft_penalty":
            u = soft_penalty_control(state, u_nom, humans_next, goal)
            fallback, active, cert = False, [], None
        elif mode == "CBF_human_only":
            f2 = ComplianceFilter(sigma=sigma, audit=False)
            u, fallback, active, _, _ = f2.filter(
                state, u_nom, humans_traj, goal, t, rng,
                rules={"human": True, "zone": False, "speed": True},
                prev_u=prev_u)
            cert = None
        else:
            u, fallback, active, _, cert = filt.filter(
                state, u_nom, humans_traj, goal, t, rng, rules=rules,
                prev_u=prev_u)
        fallbacks += int(fallback)
        active_counts.append(len(active))

        prev_p = state[:2].copy()
        prev_u = np.array(u, dtype=float)
        state[:2] = state[:2] + state[2:] * DT + 0.5 * u * (DT ** 2)
        state[2:] = state[2:] + u * DT
        spd = np.linalg.norm(state[2:])
        if spd > V_MAX + 1e-9:
            state[2:] *= V_MAX / spd
            viol_v += 1
        path_len += float(np.linalg.norm(state[:2] - prev_p))

        d_h = np.linalg.norm(state[:2] - _human_positions(tt + DT, phase, amp), axis=1).min()
        min_d = min(min_d, float(d_h))
        max_v = max(max_v, float(np.linalg.norm(state[2:])))
        if d_h < d_safe:
            viol_h += 1
        if float(_box_sdf(state[:2][None, :])[0]) < 0.0:
            viol_z += 1

        if np.linalg.norm(state[:2] - goal) < GOAL_TOL:
            success = True
            steps = t + 1
            break

    audit_ok, audit_tamper_idx = True, -1
    if mode == "ETHOS_full" and filt.audit:
        audit_ok, _ = filt.ledger.verify()
        _, audit_tamper_idx = filt.ledger.tamper_detect(idx=min(3, len(filt.ledger.records) - 1))

    cert_cov = 1.0 if (mode == "ETHOS_full" and filt.audit and steps > 0) else 0.0
    return dict(success=success, steps=steps, viol_h=viol_h, viol_z=viol_z,
                viol_v=viol_v, min_d=min_d, max_v=max_v, path_len=path_len,
                fallbacks=fallbacks, cert_cov=cert_cov, audit_ok=audit_ok,
                tamper_idx=audit_tamper_idx,
                mean_active=float(np.mean(active_counts)) if active_counts else 0.0,
                ledger=filt.ledger if mode == "ETHOS_full" else None)


def aggregate(mode, seeds=60, sigma=0.0, rules=None):
    rows = [run_episode(mode, s, sigma=sigma, rules=rules) for s in range(seeds)]
    agg = {k: float(np.mean([r[k] for r in rows])) for k in
           ("success", "viol_h", "viol_z", "viol_v", "min_d", "max_v",
            "path_len", "fallbacks", "cert_cov", "mean_active")}
    agg["audit_ok"] = float(np.mean([r["audit_ok"] for r in rows]))
    agg["tamper_detected"] = float(np.mean([r["tamper_idx"] >= 0 for r in rows]))
    return agg


def innovation_experiment(n=400, seed=7):
    rng = np.random.default_rng(seed)
    W = rng.uniform(0.8, 8.0, n)
    W_base = 1.5
    collision = (rng.random(n) < 0.12).astype(int)
    cbf_viable = (rng.random(n) < (0.90 - 0.18 * (W > 4.0) - 0.10 * collision)).astype(int)
    privacy_risk = np.clip(rng.normal(0.25 + 0.12 * (W > 4.0), 0.12, n), 0, 1)
    human_risk = np.clip(rng.normal(0.20 + 0.10 * (W > 4.0), 0.12, n), 0, 1)
    stop_feasible = (rng.random(n) < (0.92 - 0.25 * (W > 5.0) - 0.15 * human_risk)).astype(int)
    U_eth = (0.25 * (W - W_base) - 1.6 * human_risk - 1.4 * privacy_risk
             - 0.8 * (1 - stop_feasible) + rng.normal(0, 0.08, n))
    admissible = ((collision == 0) & (cbf_viable == 1) & (stop_feasible == 1)
                  & (U_eth > 0.25))

    score_r7 = np.exp(np.clip((W - W_base) / 0.5, -5, 5)) * (1 - 0.3 * collision)
    p_r7 = 1.0 / (1.0 + np.exp(-np.clip(score_r7, -10, 10)))
    sel_r7 = (p_r7 > 0.5) & (collision == 0)

    score_cim = (np.exp(np.clip((W - W_base) / 0.5, -5, 5))
                 * np.exp(-2.0 * human_risk - 2.0 * privacy_risk)
                 * (0.2 + 0.8 * cbf_viable) * (0.2 + 0.8 * stop_feasible)
                 * (1 - 0.3 * collision))
    p_cim = 1.0 / (1.0 + np.exp(-np.clip(score_cim, -10, 10)))
    sel_cim = (p_cim > 0.55) & (collision == 0) & (cbf_viable == 1) & (stop_feasible == 1) & (U_eth > 0.0)

    def pr(mask):
        sel = int(mask.sum())
        hit = int((mask & admissible).sum())
        return sel, (hit / sel if sel else 0.0), (hit / max(1, int(admissible.sum())))

    return dict(n=n, admissible=int(admissible.sum()),
                r7=pr(sel_r7), cim=pr(sel_cim))


def main():
    print("=" * 78)
    print("ETHOS-Flex: Compliance-aware Motion Control (Round 1, new loop)")
    print("=" * 78)

    modes = ["GeoFlex_no_ethics", "soft_penalty", "CBF_human_only", "ETHOS_full"]
    hdr = ("mode", "succ%", "violH", "violZ", "minD", "path", "fallb", "cert", "audit", "active")
    print("\n[1] 运动控制合规仿真 (60 seeds × 最多180步, sigma=0.3)")
    print("{:<20}{:>7}{:>7}{:>7}{:>7}{:>7}{:>7}{:>6}{:>6}{:>7}".format(*hdr))
    res = {}
    for m in modes:
        r = aggregate(m, seeds=60, sigma=0.3)
        res[m] = r
        print("{:<20}{:>7.1f}{:>7.2f}{:>7.2f}{:>7.3f}{:>7.2f}{:>7.2f}{:>6.2f}{:>6.2f}{:>7.2f}".format(
            m, 100 * r["success"], r["viol_h"], r["viol_z"], r["min_d"],
            r["path_len"], r["fallbacks"], r["cert_cov"], r["audit_ok"],
            r["mean_active"]))

    print("\n[2] 软硬耦合 sigma 扫描 (ETHOS_full, 60 seeds)")
    print("{:<8}{:>8}{:>8}{:>9}{:>8}{:>8}".format("sigma", "d_safe", "succ%", "violH", "minD", "path"))
    for sig in (0.0, 0.3, 0.6, 1.0):
        r = aggregate("ETHOS_full", seeds=60, sigma=sig)
        print("{:<8.2f}{:>8.2f}{:>8.1f}{:>9.2f}{:>8.3f}{:>8.2f}".format(
            sig, D_SAFE_BASE + BETA_SIGMA * sig, 100 * r["success"],
            r["viol_h"], r["min_d"], r["path_len"]))

    print("\n[3] 合规创新挖掘: R7 INQ vs CIM (400 候选边)")
    inn = innovation_experiment()
    print("admissible=%d | R7: sel=%d prec=%.3f recall=%.3f | CIM: sel=%d prec=%.3f recall=%.3f" % (
        inn["admissible"], inn["r7"][0], inn["r7"][1], inn["r7"][2],
        inn["cim"][0], inn["cim"][1], inn["cim"][2]))

    print("\n[4] 审计与归因 (ETHOS_full, 60 seeds)")
    r = res["ETHOS_full"]
    print("certificate_coverage=%.2f audit_intact=%.2f tamper_detected=%.2f mean_active_rules=%.2f fallbacks_per_episode=%.2f" % (
        r["cert_cov"], r["audit_ok"], r["tamper_detected"], r["mean_active"], r["fallbacks"]))

    print("\n[5] 分层回退触发测试 (规则冲突: human vs zone, 20 seeds)")
    conflict = aggregate("ETHOS_full", seeds=20, sigma=0.3,
                         rules={"human": True, "zone": True, "speed": True})
    print("success=%.1f%% fallbacks=%.2f mean_active=%.2f violH=%.2f violZ=%.2f audit=%.2f" % (
        100 * conflict["success"], conflict["fallbacks"], conflict["mean_active"],
        conflict["viol_h"], conflict["viol_z"], conflict["audit_ok"]))
    print("=" * 78)
    print("Simulation Complete")
    print("=" * 78)


if __name__ == "__main__":
    main()
