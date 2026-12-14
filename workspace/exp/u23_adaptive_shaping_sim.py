#!/usr/bin/env python3
"""Toy block-level simulation for the U23 idea (Model-Reference Adaptive
Action-Shaping, MRAAS). Not a robot benchmark.

It isolates three mechanisms:
  A. indirect adaptive gain (certainty equivalence) vs a fixed feedforward+
     feedback controller under unknown / slowly time-varying plant gain b(t);
  B. a tracking-error event trigger that clears a "stuck on stale sub-goal"
     trap left by a human interference, with a false-trigger cost;
  C. rapid-prototype calibration of the reference curve and trigger threshold
     from a few clean demonstrations.

Run: python exp/u23_adaptive_shaping_sim.py
Writes: exp/u23_adaptive_shaping_sim_results.json
"""
import json, math, os, random, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'u23_adaptive_shaping_sim_results.json')

DT = 0.2
T_END = 30.0
N = int(round(T_END / DT))
THRESH = [0.30, 0.60, 0.98]
WEIGHTS = [30.0, 30.0, 40.0]
T_REF = 24.0
U_MIN, U_MAX = 0.25, 4.0
LAMBDA = 6.0
DEADZONE = 0.012
REENTRY_COST_S = 1.5
STUCK_FAIL_S = 10.0
MAX_REENTRY = 1
V_CAP = 1.8
V_SAFE = 2.0
KNOCK_P = 0.05
KNOCK_PAUSE_S = 0.5
B0_LO, B0_HI = 0.50, 1.60
AMP_LO, AMP_HI = 0.0, 0.22

def score_of(p):
    return sum(w for thr, w in zip(THRESH, WEIGHTS) if p >= thr - 1e-9)

def lower_boundary(p):
    b = 0.0
    for thr in THRESH:
        if p >= thr - 1e-9:
            b = thr
    return b

def make_plant(rng):
    b0 = rng.uniform(B0_LO, B0_HI)
    amp = rng.uniform(AMP_LO, AMP_HI)
    phi = rng.uniform(0.0, 2.0*math.pi)
    per = rng.uniform(13.0, 21.0)
    def bt(t):
        return max(0.20, b0 + amp*math.sin(2.0*math.pi*t/per + phi))
    return b0, bt

def run_episode(seed, method, interference, gain0=1.0, theta=None, W=3,
                t_ref=T_REF, b_assumed=1.0):
    rng = random.Random(seed)
    b0, bt = make_plant(rng)
    p = 0.0
    b_hat = gain0
    pause = 0.0
    stuck = 0.0
    dist_done = not interference
    dist_t = rng.uniform(8.0, 20.0) if interference else 1e9
    reentry = 0
    knock = 0
    err_streak = 0
    sq_err = 0.0
    sat_blocks = 0
    u_sum = 0.0
    finish_t = None
    for k in range(N):
        t = k * DT
        pref = min(1.0, t / t_ref)
        r_ref = (1.0 / t_ref) if t < t_ref else 0.0
        e = pref - p
        sq_err += e*e
        if (not dist_done) and t >= dist_t:
            dist_done = True
            p = lower_boundary(p)          # human reverses the current step
            stuck = STUCK_FAIL_S           # stale sub-goal trap
        # ---- control ----
        if method == 'fixed':
            b_use = b_assumed
        elif method == 'adaptive':
            b_use = b_hat
        elif method == 'oracle':
            b_use = bt(t)
        else:
            raise ValueError(method)
        u_raw = (1.0 + LAMBDA*e) / max(0.20, b_use)
        u = max(U_MIN, min(U_MAX, u_raw))
        if method in ('adaptive','oracle'):
            u = min(u, V_CAP / max(0.20, b_use))
        u_sum += u
        if u >= U_MAX - 1e-9:
            sat_blocks += 1
        # ---- event trigger (tracking-error based) ----
        triggered = False
        if theta is not None:
            if e > theta:
                err_streak += 1
            else:
                err_streak = 0
            if err_streak >= W and reentry < MAX_REENTRY and pause <= 0.0:
                triggered = True
                reentry += 1
                err_streak = 0
                pause = REENTRY_COST_S
                stuck = 0.0
        # ---- plant ----
        if pause > 0.0:
            dp = 0.0
            pause = max(0.0, pause - DT)
        elif stuck > 0.0:
            dp = 0.0
            stuck = max(0.0, stuck - DT)
        else:
            speed = bt(t) * u
            if p > 0.6 and speed > V_SAFE and rng.random() < KNOCK_P*(speed - V_SAFE)*DT:
                knock += 1
                p = lower_boundary(p)
                pause = KNOCK_PAUSE_S
                dp = 0.0
            else:
                dp = DT * bt(t) * u / t_ref
                p = max(0.0, min(1.0, p + dp))
        if finish_t is None and score_of(p) == sum(WEIGHTS):
            finish_t = t
        # ---- adaptive estimator (normalised gradient with dead-zone) ----
        if method == 'adaptive':
            dp_obs = dp + rng.gauss(0.0, 0.0025)
            pred = b_hat * u * DT / t_ref
            err = dp_obs - pred
            if abs(err) > DEADZONE*DT and pause <= 0.0 and not triggered:
                denom = (u*DT)**2 + 0.05
                b_hat = b_hat + 0.35 * err * (u*DT) / denom
                b_hat = max(0.20, min(3.0, b_hat))
    return {
        'seed': seed, 'b0': b0, 'score': score_of(p), 'p_final': p,
        'rmse': math.sqrt(sq_err/N), 'reentry': reentry,
        'sat_frac': sat_blocks/N, 'u_mean': u_sum/N,
        'finish_t': finish_t if finish_t is not None else T_END + 1.0,
        'knocks': knock,
    }

def agg(rows):
    keys = ['score','rmse','reentry','sat_frac','u_mean','finish_t','p_final','knocks']
    return {k: {'mean': statistics.mean(r[k] for r in rows),
                'sd': statistics.pstdev(r[k] for r in rows)} for k in keys} | {'n': len(rows)}

def grid_fixed_gain(seeds, interference, b_grid):
    best = None
    for b_assumed in b_grid:
        rows = [run_episode(s, 'fixed', interference, b_assumed=b_assumed) for s in seeds]
        m = agg(rows)
        key = (m['score']['mean'], -m['rmse']['mean'])
        if best is None or key > best[0]:
            best = (key, b_assumed, m)
    return best[1], best[2]

def main():
    rng = random.Random(20261214)
    # held-out evaluation seeds; tuning uses disjoint seeds
    seeds_A = list(range(2000, 2600))
    seeds_A_tune = list(range(2600, 2800))
    seeds_B = list(range(3000, 3800))
    seeds_B_tune = list(range(3800, 4000))

    res = {
        'config': {
            'dt': DT, 'T_end': T_END, 'thresholds': THRESH, 'weights': WEIGHTS,
            'T_ref': T_REF, 'u_bounds': [U_MIN, U_MAX], 'lambda': LAMBDA,
            'deadzone': DEADZONE, 'reentry_cost_s': REENTRY_COST_S,
            'v_cap': V_CAP, 'v_safe': V_SAFE, 'knock_p': KNOCK_P,
            'stuck_fail_s': STUCK_FAIL_S, 'b0_range': [B0_LO, B0_HI],
            'amp_range': [AMP_LO, AMP_HI],
            'note': 'toy 1D block-level progress sim; not robot/dataset/leaderboard',
        },
    }

    # ---------- A: no interference, unknown / time-varying gain ----------
    b_grid = [0.55, 0.70, 0.85, 1.00, 1.15, 1.30, 1.45]
    b_star_A, fixedA = grid_fixed_gain(seeds_A_tune, False, b_grid)
    rowsA = {
        'fixed_avg': [run_episode(s, 'fixed', False, b_assumed=b_star_A) for s in seeds_A],
        'adaptive': [run_episode(s, 'adaptive', False) for s in seeds_A],
        'oracle': [run_episode(s, 'oracle', False) for s in seeds_A],
    }
    res['A_no_interference'] = {'fixed_gain_star': b_star_A, 'methods': {k: agg(v) for k, v in rowsA.items()}}

    # ---------- B: interference with stale-sub-goal trap ----------
    b_star_B, fixedB = grid_fixed_gain(seeds_B_tune, True, b_grid)
    theta_star = None
    best = None
    for th in [0.05, 0.07, 0.09, 0.11, 0.14, 0.18, 0.24]:
        rows = [run_episode(s, 'adaptive', True, theta=th) for s in seeds_B_tune]
        m = agg(rows)
        key = (m['score']['mean'], -m['rmse']['mean'], -m['reentry']['mean'])
        if best is None or key > best[0]:
            best = (key, th, m)
    theta_star = best[1]
    rowsB = {
        'fixed_avg_no_trigger': [run_episode(s, 'fixed', True, b_assumed=b_star_B) for s in seeds_B],
        'fixed_avg_trigger': [run_episode(s, 'fixed', True, b_assumed=b_star_B, theta=theta_star) for s in seeds_B],
        'adaptive_no_trigger': [run_episode(s, 'adaptive', True) for s in seeds_B],
        'adaptive_trigger': [run_episode(s, 'adaptive', True, theta=theta_star) for s in seeds_B],
        'oracle_no_trigger': [run_episode(s, 'oracle', True) for s in seeds_B],
        'oracle_trigger': [run_episode(s, 'oracle', True, theta=theta_star) for s in seeds_B],
    }
    res['B_interference'] = {'fixed_gain_star': b_star_B, 'theta_star': theta_star,
                             'methods': {k: agg(v) for k, v in rowsB.items()}}

    # false-trigger check on no-interference episodes with the same theta
    false_rows = [run_episode(s, 'adaptive', False, theta=theta_star) for s in seeds_A]
    res['B_false_trigger_no_interference'] = agg(false_rows)

    # ---------- C: rapid-prototype calibration from K clean demos ----------
    # demos: nominal plant b0~N(1,0.12), t_ref varies 22-26s, no interference
    def make_demo(rng, k):
        t_ref = rng.uniform(T_REF-2.0, T_REF+2.0)
        b0 = rng.gauss(1.0, 0.12)
        # emulate a clean expert rollout: p(t)=min(1,t/t_ref), sampled with noise
        ts, ps = [], []
        for j in range(0, int(t_ref/DT)+1, 5):
            t = j*DT
            ps.append(min(1.0, t/t_ref) + rng.gauss(0.0, 0.006))
            ts.append(t)
        return ts, ps
    calib = {}
    for K in [1, 3, 5, 10]:
        t_ests, th_ests, scores, fps = [], [], [], []
        for rep in range(60):
            rng2 = random.Random(7000 + 100*K + rep)
            demos = [make_demo(rng2, k) for k in range(K)]
            # fit T_ref: earliest time p crosses 0.985, median over demos
            ests = []
            for ts, ps in demos:
                tfit = None
                for t, pv in zip(ts, ps):
                    if pv >= 0.985:
                        tfit = t; break
                if tfit is not None:
                    ests.append(tfit)
            t_est = statistics.median(ests) if ests else T_REF
            t_ests.append(t_est)
            # threshold: 99th percentile of |e| on the fitted reference
            aes = []
            for ts, ps in demos:
                for t, pv in zip(ts, ps):
                    aes.append(abs(min(1.0, t/t_est) - pv))
            aes.sort()
            th_est = aes[min(len(aes)-1, int(0.99*len(aes)))]
            th_est = max(0.04, min(0.20, th_est + 0.02))  # small safety margin
            th_ests.append(th_est)
            # evaluate on held-out interference episodes
            rows = [run_episode(5000 + 17*rep + j, 'adaptive', True,
                                theta=th_est, t_ref=t_est) for j in range(20)]
            scores.append(statistics.mean(r['score'] for r in rows))
            frows = [run_episode(6000 + 17*rep + j, 'adaptive', False,
                                 theta=th_est, t_ref=t_est) for j in range(20)]
            fps.append(statistics.mean(1.0 if r['reentry'] > 0 else 0.0 for r in frows))
        calib[f'K={K}'] = {
            't_ref_mean': statistics.mean(t_ests), 't_ref_sd': statistics.pstdev(t_ests),
            'theta_mean': statistics.mean(th_ests), 'theta_sd': statistics.pstdev(th_ests),
            'score_mean': statistics.mean(scores),
            'false_trigger_ep_frac': statistics.mean(fps),
        }
    # C2: two-stage rapid prototype: fit T_ref from K clean demos, then
    # calibrate theta on a few I64-style scripted disturbance episodes.
    calib2 = {}
    theta_grid = [0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.24]
    for K in [1, 3, 5, 10]:
        t_ests, scores, fps, thetas = [], [], [], []
        for rep in range(30):
            rng2 = random.Random(9000 + 100*K + rep)
            demos = [make_demo(rng2, k) for k in range(K)]
            ests = []
            for ts, ps in demos:
                tfit = None
                for t, pv in zip(ts, ps):
                    if pv >= 0.985:
                        tfit = t; break
                if tfit is not None:
                    ests.append(tfit)
            t_est = statistics.median(ests) if ests else T_REF
            t_ests.append(t_est)
            # calibrate theta on a small scripted validation set (10 disturbed + 5 clean)
            best_th, best_key = theta_grid[0], None
            for th in theta_grid:
                dr = [run_episode(10000 + 13*rep + j, 'adaptive', True,
                                  theta=th, t_ref=t_est) for j in range(10)]
                cr = [run_episode(11000 + 13*rep + j, 'adaptive', False,
                                  theta=th, t_ref=t_est) for j in range(5)]
                sc = statistics.mean(r['score'] for r in dr)
                fp = statistics.mean(1.0 if r['reentry'] > 0 else 0.0 for r in cr)
                key = (sc - 20.0*fp, sc, -fp)
                if best_key is None or key > best_key:
                    best_key, best_th = key, th
            thetas.append(best_th)
            rows = [run_episode(12000 + 17*rep + j, 'adaptive', True,
                                theta=best_th, t_ref=t_est) for j in range(20)]
            scores.append(statistics.mean(r['score'] for r in rows))
            frows = [run_episode(13000 + 17*rep + j, 'adaptive', False,
                                 theta=best_th, t_ref=t_est) for j in range(10)]
            fps.append(statistics.mean(1.0 if r['reentry'] > 0 else 0.0 for r in frows))
        calib2[f'K={K}'] = {
            't_ref_mean': statistics.mean(t_ests), 't_ref_sd': statistics.pstdev(t_ests),
            'theta_mean': statistics.mean(thetas), 'theta_sd': statistics.pstdev(thetas),
            'score_mean': statistics.mean(scores),
            'false_trigger_ep_frac': statistics.mean(fps),
        }
    res['C_rapid_prototype'] = {'demo_only': calib, 'demo_plus_script': calib2,
                                'oracle_theta': theta_star}

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
