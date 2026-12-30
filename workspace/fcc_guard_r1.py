#!/usr/bin/env python3
"""FCC-GUARD (Round 1, new loop)
Force-Collision Coupled Graph-Admittance Unified Reflexive Defense.
灵感词：力控 / 碰撞检测.
基于第 7 轮 Geo-Flex-GNN：在几何拓扑图上加入接触边与力-碰撞一致性门控，
用混合阻抗/导纳 + 预测安全滤器实现力受限的柔顺接触控制。
"""

import math
import numpy as np

DT = 0.1
VMAX = 1.8
UMAX = 2.0
R_ROBOT = 0.30
F_LIMIT = 8.0
KP, KD = 1.5, 1.8
K_CONTACT, B_CONTACT = 80.0, 10.0
D_MIN = 0.10
K_HORIZON = 6
N_ANGLES = 12
T_MAX = 160
GOAL_TOL = 0.40

START = np.array([0.9, 0.9])
GOAL = np.array([9.1, 9.1])


def box_sdf(p, center, half):
    qx = abs(p[0] - center[0]) - half[0]
    qy = abs(p[1] - center[1]) - half[1]
    ox, oy = max(qx, 0.0), max(qy, 0.0)
    d = math.hypot(ox, oy) + min(max(qx, qy), 0.0)
    if qx > 0 or qy > 0:
        gx = math.copysign(ox if ox > 0 else 0.0, p[0] - center[0])
        gy = math.copysign(oy if oy > 0 else 0.0, p[1] - center[1])
        n = math.hypot(gx, gy)
        if n < 1e-9:
            return d, np.array([1.0, 0.0])
        return d, np.array([gx / n, gy / n])
    if qx > qy:
        return d, np.array([math.copysign(1.0, p[0] - center[0]), 0.0])
    return d, np.array([0.0, math.copysign(1.0, p[1] - center[1])])


def circle_sdf(p, center, radius):
    delta = p - center
    dist = float(np.linalg.norm(delta))
    if dist < 1e-9:
        return -radius, np.array([1.0, 0.0])
    return dist - radius, delta / dist


def obstacles_at(t, scene):
    out = []
    for ob in scene['static']:
        out.append(('box', np.array(ob['center'], float), np.array(ob['half'], float), np.zeros(2)))
    for ob in scene['dynamic']:
        c0 = np.array(ob['center'], float)
        amp = np.array(ob['amp'], float)
        w = np.array(ob['omega'], float)
        ph = np.array(ob['phase'], float)
        c = c0 + amp * np.sin(w * t + ph)
        vel = amp * w * np.cos(w * t + ph)
        out.append(('circle', c, float(ob['radius']), vel))
    return out


def contact_observation(p, v, obs_list, noise_rng=None):
    best_d, best_n = 1e9, np.zeros(2)
    total_f = np.zeros(2)
    max_pen = 0.0
    for kind, center, param, _vel in obs_list:
        if kind == 'box':
            d, n = box_sdf(p, center, param)
        else:
            d, n = circle_sdf(p, center, param)
        if d < best_d:
            best_d, best_n = d, n
        pen = max(0.0, R_ROBOT - d)
        if pen > 0:
            max_pen = max(max_pen, pen)
            vn = float(np.dot(v, n))
            fn = max(0.0, K_CONTACT * pen - B_CONTACT * vn)
            tang = np.array([-n[1], n[0]])
            vt = float(np.dot(v, tang))
            ft = -0.5 * fn * math.tanh(vt / 0.2)
            total_f += fn * n + ft * tang
    f_meas = total_f.copy()
    if noise_rng is not None:
        f_meas += noise_rng.normal(0.0, 0.08, size=2)
    return best_d, best_n, f_meas, max_pen, total_f


def _clipv(v):
    n = np.linalg.norm(v)
    return v * (VMAX / n) if n > VMAX else v


def nominal_control(p, v, goal):
    return np.clip(KP * (goal - p) - KD * v, -UMAX, UMAX)


def repulsion_geoflex(p, v, obs_list, d_safe=0.55):
    u = nominal_control(p, v, GOAL)
    for kind, center, param, _vel in obs_list:
        d, n = (box_sdf(p, center, param) if kind == 'box'
                else circle_sdf(p, center, param))
        clear = d - R_ROBOT
        if clear < d_safe:
            u = u + 2.2 * (d_safe - clear) / d_safe * n
    return np.clip(u, -UMAX, UMAX)


def candidate_controls(u_nom, rng, force_bias=None):
    cands = [u_nom, np.zeros(2)]
    for k in range(N_ANGLES):
        a = 2 * math.pi * k / N_ANGLES
        cands.append(UMAX * np.array([math.cos(a), math.sin(a)]))
    for _ in range(N_ANGLES):
        cands.append(rng.uniform(-UMAX, UMAX, size=2))
    if force_bias is not None and np.linalg.norm(force_bias) > 1e-6:
        fd = force_bias / np.linalg.norm(force_bias)
        tang = np.array([-fd[1], fd[0]])
        for vec in (fd, -fd, tang, -tang):
            for r in (0.5, 1.0):
                cands.append(r * UMAX * vec)
    cands = np.array(cands)
    return np.unique(np.round(cands, 5), axis=0)


def batch_prediction(cands, p, v, obs_seq):
    """向量化评估每个候选控制在预测视界内的最小间隙与峰值接触力估计。"""
    U = len(cands)
    K = len(obs_seq)
    ks = np.arange(1, K + 1) * DT
    P = (p[None, None, :] + v[None, None, :] * ks[None, :, None]
         + 0.5 * cands[:, None, :] * (ks[None, :, None] ** 2))
    min_clear = np.full(U, 1e9)
    peak_f = np.zeros(U)
    for k in range(K):
        Pk = P[:, k, :]
        for kind, center, param, _vel in obs_seq[k]:
            if kind == 'box':
                qx = np.abs(Pk[:, 0] - center[0]) - param[0]
                qy = np.abs(Pk[:, 1] - center[1]) - param[1]
                d = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) \
                    + np.minimum(np.maximum(qx, qy), 0.0)
            else:
                d = np.linalg.norm(Pk - center[None, :], axis=1) - param
            clear = d - R_ROBOT
            min_clear = np.minimum(min_clear, clear)
            pen = np.maximum(0.0, -clear)
            speed = np.linalg.norm(v[None, :] + cands * ks[k], axis=1)
            f_est = np.where(pen > 0, K_CONTACT * pen + B_CONTACT * speed, 0.0)
            peak_f = np.maximum(peak_f, f_est)
    return min_clear, peak_f


def safety_filter(p, v, u_nom, t, scene, rng, sigma, mode='full',
                  d_min_extra=0.0, f_limit=F_LIMIT, force_bias=None):
    obs_now = obstacles_at(t, scene)
    obs_seq = []
    for k in range(1, K_HORIZON + 1):
        dtk = k * DT
        seq = []
        for kind, center, _param, vel in obs_now:
            seq.append((kind, center + vel * dtk, _param, vel))
        obs_seq.append(seq)

    cands = candidate_controls(u_nom, rng, force_bias=force_bias)
    margin = D_MIN * (1.0 + 0.35 * sigma) + d_min_extra
    min_clear, peak_f = batch_prediction(cands, p, v, obs_seq)

    if mode == 'collision_only':
        ok = min_clear >= margin
    elif mode == 'force_only':
        ok = np.ones(len(cands), dtype=bool)
    else:
        force_ok = peak_f <= f_limit * (1.0 - 0.15 * sigma)
        ok = (min_clear >= margin) | ((min_clear > -0.08) & force_ok)

    idxs = np.flatnonzero(ok)
    if idxs.size == 0:
        if mode == 'force_only':
            idxs = np.arange(len(cands))
        else:
            score = min_clear - 0.01 * peak_f
            idxs = np.argsort(-score)[:8]

    uc = cands[idxs]
    gd = GOAL - p
    gn = np.linalg.norm(gd)
    gd = gd / gn if gn > 1e-9 else np.zeros(2)
    cost = np.sum((uc - u_nom) ** 2, axis=1) - 0.05 * (uc @ gd)
    if force_bias is not None and np.linalg.norm(force_bias) > 1e-6:
        cost = cost + 0.03 * (uc @ force_bias)
    return uc[int(np.argmin(cost))]


def make_scene():
    static = [
        {'center': [3.3, 3.2], 'half': [0.75, 0.65]},
        {'center': [6.4, 4.6], 'half': [0.55, 1.45]},
        {'center': [4.3, 7.2], 'half': [1.35, 0.45]},
    ]
    dynamic = [
        {'center': [4.8, 5.2], 'amp': [1.7, 1.1], 'omega': [0.55, 0.42],
         'phase': [0.0, 0.7], 'radius': 0.48},
        {'center': [5.8, 2.8], 'amp': [1.2, 1.4], 'omega': [0.43, 0.51],
         'phase': [1.1, 2.0], 'radius': 0.42},
        {'center': [7.1, 7.2], 'amp': [1.0, 1.0], 'omega': [0.37, 0.47],
         'phase': [2.3, 0.4], 'radius': 0.45},
    ]
    return {'static': static, 'dynamic': dynamic}


def run_episode(seed, mode='full', sigma=0.3, fault=None):
    rng = np.random.default_rng(seed)
    sense_rng = np.random.default_rng(10000 + seed)
    scene = make_scene()
    p = START + rng.normal(0, 0.03, size=2)
    v = np.zeros(2)
    path = 0.0
    contact_steps = 0
    max_f = 0.0
    min_clear = 1e9
    success = False
    T = T_MAX
    for step in range(T):
        t = step * DT
        obs_now = obstacles_at(t, scene)
        d, n, f_meas, pen, true_f = contact_observation(p, v, obs_now, sense_rng)
        clear = d - R_ROBOT
        f_true_norm = float(np.linalg.norm(true_f))
        if f_true_norm > 1e-6 or pen > 0:
            contact_steps += 1
        max_f = max(max_f, f_true_norm)
        min_clear = min(min_clear, clear)
        if np.linalg.norm(GOAL - p) < GOAL_TOL:
            success = True
            break

        f_meas_eff = f_meas.copy()
        if fault == 'force_dropout':
            f_meas_eff = np.zeros(2)
        p_c = 1.0 if (clear <= 0.02 or pen > 0) else 0.0
        if fault == 'geom_dropout':
            p_c = 0.0
        e_f = min(1.0, float(np.linalg.norm(f_meas_eff)) / F_LIMIT)
        kappa = math.exp(-abs(p_c - e_f) / 0.4)

        if mode == 'geoflex':
            u = repulsion_geoflex(p, v, obs_now)
        elif mode == 'collision_only':
            u = safety_filter(p, v, nominal_control(p, v, GOAL), t, scene, rng,
                              sigma, mode='collision_only')
        elif mode == 'force_only':
            u_nom = nominal_control(p, v, GOAL)
            u = np.clip(u_nom - 0.35 * f_meas_eff, -UMAX, UMAX)
            fn = float(np.linalg.norm(f_meas_eff))
            if fn > F_LIMIT:
                u = np.clip(u - 0.6 * (fn - F_LIMIT) * f_meas_eff / fn, -UMAX, UMAX)
        else:
            u_nom = nominal_control(p, v, GOAL)
            A_adm = 0.35 * (1.0 - 0.35 * sigma)
            u_eff = u_nom - A_adm * f_meas_eff
            fn = float(np.linalg.norm(f_meas_eff))
            if fn > 0.8 * F_LIMIT:
                u_eff = u_eff - 0.6 * (fn - 0.8 * F_LIMIT) * f_meas_eff / fn
            if fault == 'geom_dropout':
                # 碰撞检测失效时退化为纯力反射 + 更大安全裕度
                u = np.clip(u_eff, -UMAX, UMAX)
            else:
                d_min_extra = 0.07 if (kappa < 0.6 and fault != 'force_dropout') else 0.0
                if fault == 'force_dropout' and p_c > 0.5:
                    d_min_extra = 0.08
                u = safety_filter(p, v, u_eff, t, scene, rng, sigma,
                                  mode='full', d_min_extra=d_min_extra,
                                  force_bias=f_meas_eff)

        # dynamics with true contact force at current state
        v = _clipv(v + (u + true_f) * DT)
        p_new = p + v * DT
        path += float(np.linalg.norm(p_new - p))
        p = p_new

    return dict(success=success, contact_steps=contact_steps,
                contact_any=contact_steps > 0, max_f=max_f,
                force_viol=max_f > F_LIMIT, min_clear=min_clear,
                path=path, steps=step + 1)


def summarize(rows):
    n = len(rows)
    return dict(success=100.0 * np.mean([r['success'] for r in rows]),
                contact=100.0 * np.mean([r['contact_any'] for r in rows]),
                fviol=100.0 * np.mean([r['force_viol'] for r in rows]),
                max_f=float(np.mean([r['max_f'] for r in rows])),
                p95_f=float(np.percentile([r['max_f'] for r in rows], 95)),
                min_clear=float(np.mean([r['min_clear'] for r in rows])),
                path=float(np.mean([r['path'] for r in rows])))


# ---------------- 接触丰富任务：弹簧板力跟踪 ----------------

def run_push_episode(seed, mode='fcc'):
    rng = np.random.default_rng(seed)
    sense = np.random.default_rng(20000 + seed)
    dt = 0.1
    x, vx = 1.0, 0.0
    x0, R = 3.0, 0.30
    k_p, b_p = 20.0, 4.0
    UMAX_C, KP_C, KD_C = 8.0, 6.0, 3.0
    F_LIMIT_C, F_DES = 4.0, 3.0
    goal_x = 4.8
    max_f, err_sum, cnt = 0.0, 0.0, 0
    reached = False
    contact_steps = 0
    for step in range(180):
        clear = (x0 + max(0.0, k_p * max(0.0, x + R - x0) / k_p)) - (x + R)
        pen = max(0.0, x + R - x0)
        # 板的位移由机器人几何推动 (无惯性准静态)
        f_true = max(0.0, k_p * pen + b_p * max(0.0, vx)) if pen > 0 else 0.0
        f_meas = max(0.0, f_true + sense.normal(0.0, 0.06))
        contact = (pen > 1e-6)
        if contact:
            contact_steps += 1
        max_f = max(max_f, f_true)
        if pen >= 0.15:
            reached = True
        if mode == 'position_only':
            u = np.clip(KP_C * (goal_x - x) - KD_C * vx, -UMAX_C, UMAX_C)
        else:
            # 碰撞检测：接近板或接触时切换到导纳力跟踪
            predicted_clear = (x0 - (x + R)) + vx * dt
            in_contact = contact or predicted_clear < 0.03
            if not in_contact:
                target = x0 - R - 0.02
                u = np.clip(3.0 * (target - x) - 3.0 * vx, -UMAX_C, UMAX_C)
            else:
                kf = 0.45 * (1.0 - 0.25 * 0.3)
                u = F_DES + kf * (F_DES - f_meas) - 3.0 * vx
                if f_meas > F_LIMIT_C - 0.5:
                    u -= 3.0 * (f_meas - (F_LIMIT_C - 0.5))
                u = float(np.clip(u, -UMAX_C, UMAX_C))
        vx = vx + (u - f_true) * dt
        vx = float(np.clip(vx, -1.5, 1.5))
        x = x + vx * dt
        if in_contact if mode != 'position_only' else contact:
            if contact:
                err_sum += abs(f_true - F_DES)
                cnt += 1
    return dict(reached=reached, max_f=max_f, fviol=max_f > F_LIMIT_C,
                contact_steps=contact_steps,
                mean_err=err_sum / max(1, cnt),
                final_pen=max(0.0, x + R - x0))


def push_summary(rows):
    return dict(reach=100.0 * np.mean([r['reached'] for r in rows]),
                fviol=100.0 * np.mean([r['fviol'] for r in rows]),
                max_f=float(np.mean([r['max_f'] for r in rows])),
                mean_err=float(np.mean([r['mean_err'] for r in rows])),
                contact=float(np.mean([r['contact_steps'] for r in rows])))


def main():
    import sys
    n_seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    print('=' * 78)
    print('FCC-GUARD: Force-Collision Coupled Graph-Admittance Control (R1)')
    print('=' * 78)

    modes = [('GeoFlex_no_shield', 'geoflex'), ('CollisionOnly_shield', 'collision_only'),
             ('ForceOnly_admittance', 'force_only'), ('FCC_GUARD_full', 'full')]
    print(f'\n[1] 动态障碍导航 ({n_seeds} seeds, sigma=0.3, F_limit={F_LIMIT})')
    print(f"{'method':24s} {'succ%':>6s} {'contact%':>9s} {'Fviol%':>7s} "
          f"{'maxF':>7s} {'p95F':>7s} {'minClr':>7s} {'path':>7s}")
    results = {}
    for name, mode in modes:
        rows = [run_episode(s, mode=mode, sigma=0.3) for s in range(n_seeds)]
        st = summarize(rows)
        results[mode] = st
        print(f"{name:24s} {st['success']:6.1f} {st['contact']:9.1f} {st['fviol']:7.1f} "
              f"{st['max_f']:7.2f} {st['p95_f']:7.2f} {st['min_clear']:7.3f} {st['path']:7.2f}")

    print(f'\n[2] 软硬比例 sigma 扫描 (FCC_GUARD_full, {n_seeds} seeds)')
    print(f"{'sigma':>6s} {'succ%':>6s} {'contact%':>9s} {'Fviol%':>7s} {'maxF':>7s} {'path':>7s}")
    for sigma in (0.0, 0.3, 0.6, 1.0):
        rows = [run_episode(s, mode='full', sigma=sigma) for s in range(n_seeds)]
        st = summarize(rows)
        print(f"{sigma:6.2f} {st['success']:6.1f} {st['contact']:9.1f} {st['fviol']:7.1f} "
              f"{st['max_f']:7.2f} {st['path']:7.2f}")

    print(f'\n[3] 传感器故障降级测试 (FCC_GUARD_full, {n_seeds} seeds)')
    print(f"{'fault':16s} {'succ%':>6s} {'contact%':>9s} {'Fviol%':>7s} {'maxF':>7s} {'path':>7s}")
    for fault in (None, 'force_dropout', 'geom_dropout'):
        rows = [run_episode(s, mode='full', sigma=0.3, fault=fault) for s in range(n_seeds)]
        st = summarize(rows)
        print(f"{str(fault):16s} {st['success']:6.1f} {st['contact']:9.1f} {st['fviol']:7.1f} "
              f"{st['max_f']:7.2f} {st['path']:7.2f}")

    print(f'\n[4] 接触丰富任务：弹簧板力跟踪 ({n_seeds} seeds, F_des=3.0, F_limit=4.0)')
    print(f"{'method':18s} {'reach%':>7s} {'Fviol%':>7s} {'maxF':>7s} {'mean|f-fd|':>10s} {'contactSteps':>12s}")
    for name, mode in (('Position_only', 'position_only'), ('FCC_GUARD_admittance', 'fcc')):
        rows = [run_push_episode(s, mode=mode) for s in range(n_seeds)]
        st = push_summary(rows)
        print(f"{name:18s} {st['reach']:7.1f} {st['fviol']:7.1f} {st['max_f']:7.2f} "
              f"{st['mean_err']:10.3f} {st['contact']:12.1f}")

    print('=' * 78)
    print('Simulation Complete')


if __name__ == '__main__':
    main()
