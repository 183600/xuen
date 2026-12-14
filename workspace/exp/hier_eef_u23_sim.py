#!/usr/bin/env python3
"""Synthetic mechanism checks for U23 hierarchical planning + EEF funnel.

No external deps. All numbers are illustrative simulations, not robot data.
"""
import json, math, random, statistics

rng = random.Random(20261214)

# ----------------------------------------------------------------------------
# 1) Insertion / EEF funnel mechanism check
# ----------------------------------------------------------------------------
def gauss(mu=0.0, sd=1.0):
    return rng.gauss(mu, sd)

def norm(v):
    return math.hypot(v[0], v[1])

def insertion_episode(policy, R=0.010, eps_f=0.0025, z0=0.05,
                      depth=0.030, dt=1.0/30.0, T=6.0,
                      vmax=0.025, k_lat=7.0, vis_sd=0.0018,
                      k_contact=1200.0, Fmax=8.0):
    # lateral error vector (x,y), axial z (negative = into socket)
    e = [gauss(0.0, 0.012), gauss(0.0, 0.012)]
    p_obs = [e[0], e[1], z0]
    p_cmd = [e[0], e[1], z0]
    phase = 'lat' if policy == 'funnel' else 'axial'
    peakF = 0.0
    t = 0.0
    backoff = 0.0
    while t < T:
        lat = norm(e)
        # nominal command velocity
        v = [0.0, 0.0, -vmax]
        if policy == 'direct':
            pass
        elif policy == 'guarded':
            if p_obs[2] < 0.008:
                v[2] = -0.008
        elif policy == 'funnel':
            # visual estimate of lateral error, noisy
            e_hat = [e[0] + gauss(0, vis_sd), e[1] + gauss(0, vis_sd)]
            if phase == 'lat':
                # contract lateral error; stop when inside funnel
                if norm(e_hat) < eps_f:
                    phase = 'axial'
                else:
                    ux, uy = e_hat[0] / max(norm(e_hat), 1e-9), e_hat[1] / max(norm(e_hat), 1e-9)
                    v[0] = -k_lat * max(-0.02, min(0.02, ux)) * max(0.4, norm(e_hat) / eps_f)
                    v[1] = -k_lat * max(-0.02, min(0.02, uy)) * max(0.4, norm(e_hat) / eps_f)
                    v[2] = 0.0
            else:
                v[2] = -vmax
                # residual contact observer: cmd below surface but obs blocked
                resid_z = p_cmd[2] - p_obs[2]
                if backoff > 0:
                    backoff -= dt
                    v = [0.0, 0.0, 0.03]   # retreat
                elif resid_z > 0.0015 and p_obs[2] <= 1e-4:
                    # contact: retreat a little, then re-align laterally
                    backoff = 0.18
                    phase = 'lat'
                    v = [0.0, 0.0, 0.03]
        # integrate command
        p_cmd[0] += v[0] * dt
        p_cmd[1] += v[1] * dt
        p_cmd[2] += v[2] * dt
        # actual tracks command with first-order lag, but surface blocks penetration
        alpha = 0.55
        p_obs[0] += alpha * (p_cmd[0] - p_obs[0])
        p_obs[1] += alpha * (p_cmd[1] - p_obs[1])
        z_try = p_obs[2] + alpha * (p_cmd[2] - p_obs[2])
        e[0], e[1] = p_obs[0], p_obs[1]  # target at origin
        lat = norm(e)
        force = 0.0
        if z_try <= 0.0:
            if lat < R:
                p_obs[2] = z_try
            else:
                # blocked by rim; penetration proxy grows with commanded depth
                p_obs[2] = 0.0
                force = k_contact * max(0.0, -p_cmd[2])
                # some lateral slip under friction
                p_obs[0] += 0.00015 * gauss(0, 1)
                p_obs[1] += 0.00015 * gauss(0, 1)
                e[0], e[1] = p_obs[0], p_obs[1]
        else:
            p_obs[2] = z_try
        peakF = max(peakF, force)
        if force > Fmax:
            return {'success': False, 'collision': True, 'time': t, 'peakF': peakF}
        if p_obs[2] <= -depth and norm(e) < R:
            return {'success': True, 'collision': False, 'time': t, 'peakF': peakF}
        t += dt
    return {'success': False, 'collision': peakF > Fmax, 'time': t, 'peakF': peakF}

def run_insertion(n=4000):
    out = {}
    for policy in ['direct', 'guarded', 'funnel']:
        rows = [insertion_episode(policy) for _ in range(n)]
        out[policy] = {
            'success': sum(r['success'] for r in rows) / n,
            'collision': sum(r['collision'] for r in rows) / n,
            'mean_time': statistics.mean(r['time'] for r in rows),
            'p95_peak_force': sorted(r['peakF'] for r in rows)[int(0.95 * n)],
        }
    return out

# ----------------------------------------------------------------------------
# 2) Hierarchical plan-lattice / budget-aware replanning check
# ----------------------------------------------------------------------------
# Representative real scoring structures (official task info.json, 2026-12-14).
PROFILES = {
    'plug_in_ethernet': {
        'w': [30, 30, 40], 'd': [10, 10, 14], 'p': [0.55, 0.38, 0.24],
        'prec': [(0, 1), (1, 2)],  # 0->1->2
        'rec': [7, 7, 10], 'q': [0.65, 0.65, 0.55],
    },
    'unlock': {
        'w': [30, 30, 40], 'd': [9, 12, 10], 'p': [0.50, 0.30, 0.26],
        'prec': [(0, 1), (1, 2)],
        'rec': [6, 9, 7], 'q': [0.60, 0.50, 0.50],
    },
    'open_pill_bottle': {
        'w': [50, 50], 'd': [13, 12], 'p': [0.36, 0.32],
        'prec': [(0, 1)],
        'rec': [9, 8], 'q': [0.55, 0.55],
    },
    'zip_up': {
        'w': [50, 50], 'd': [12, 16], 'p': [0.40, 0.22],
        'prec': [(0, 1)],
        'rec': [8, 10], 'q': [0.60, 0.50],
    },
    'fold_towel': {
        'w': [20, 20, 20, 20, 20], 'd': [8, 9, 9, 9, 9],
        'p': [0.50, 0.38, 0.35, 0.35, 0.30],
        'prec': [(0, 1), (1, 2), (1, 3), (2, 4), (3, 4)],
        'rec': [5, 6, 6, 6, 6], 'q': [0.65, 0.60, 0.58, 0.58, 0.55],
    },
    'remove_pinned_note': {
        'w': [50, 50], 'd': [15, 12], 'p': [0.32, 0.36],
        'prec': [(0, 1)],
        'rec': [9, 8], 'q': [0.50, 0.55],
    },
    'plug_charger': {
        'w': [30, 30, 40], 'd': [9, 9, 14], 'p': [0.55, 0.42, 0.26],
        'prec': [(0, 1), (1, 2)],
        'rec': [6, 6, 10], 'q': [0.65, 0.60, 0.55],
    },
}

def enabled(done, prec, n):
    out = []
    for i in range(n):
        if done >> i & 1:
            continue
        pre = [a for a, b in prec if b == i]
        if all(done >> a & 1 for a in pre):
            out.append(i)
    return out

def sample_duration(mu):
    return max(2.0, rng.gauss(mu, 0.20 * mu))

def sample_success(p):
    return rng.random() < p

def run_episode(profile, policy, T=65.0, beta_block=0.30, recover_cost_scale=1.0):
    w, d, p, prec, rec, q = (profile[k] for k in ('w', 'd', 'p', 'prec', 'rec', 'q'))
    n = len(w)
    done = 0
    blocked = 0
    t = 0.0
    score = 0.0
    blocked_fails = [0] * n
    while t < T:
        en = enabled(done, prec, n)
        if not en:
            break
        if policy == 'sequential':
            i = min(en)
        elif policy == 'greedy_index':
            i = max(en, key=lambda j: (w[j] * p[j] / d[j]) * (0.25 if blocked >> j & 1 else 1.0))
        else:
            i = dp_choice(done, blocked, T - t, profile)
            if i is None:
                break

        if blocked >> i & 1:
            if policy == 'hier_dp':
                act = dp_action(done, blocked, T - t, profile)
                if act is None:
                    break
                kind = act[0]
            else:
                # baselines: waste two attempts on the blocked step before recovering
                kind = 'rec' if blocked_fails[i] >= 1 else 'att'
            if kind == 'rec':
                t += rec[i] * recover_cost_scale
                if t > T:
                    break
                if sample_success(q[i]):
                    blocked &= ~(1 << i)
                    blocked_fails[i] = 0
                continue
            # else attempt while blocked with strongly reduced success
            dur = sample_duration(d[i])
            t += dur
            if t > T:
                break
            if sample_success(p[i] * 0.25):
                done |= 1 << i
                score += w[i]
                blocked &= ~(1 << i)
                blocked_fails[i] = 0
            else:
                blocked_fails[i] += 1
            continue

        # unblocked attempt
        dur = sample_duration(d[i])
        t += dur
        if t > T:
            break
        if sample_success(p[i]):
            done |= 1 << i
            score += w[i]
        else:
            # a failed attempt can displace/block the object
            if rng.random() < beta_block:
                blocked |= 1 << i
                blocked_fails[i] = 0
            others = [j for j in enabled(done, prec, n) if j != i]
            if others and rng.random() < 0.08:
                blocked |= 1 << rng.choice(others)
    return score, (t >= T and done != (1 << n) - 1)

# DP over (done, blocked, integer remaining seconds); expected durations.
def build_dp(profile, T=65):
    w, d, p, prec, rec, q = (profile[k] for k in ('w', 'd', 'p', 'prec', 'rec', 'q'))
    n = len(w)
    # integer-rounded expected durations; at least 1
    di = [max(1, int(round(x))) for x in d]
    ri = [max(1, int(round(x))) for x in rec]
    V = [[[0.0] * (T + 1) for _ in range(1 << n)] for _ in range(1 << n)]
    A = [[[None] * (T + 1) for _ in range(1 << n)] for _ in range(1 << n)]
    for tau in range(1, T + 1):
        for done in range(1 << n):
            for blocked in range(1 << n):
                if done & blocked:
                    continue
                en = enabled(done, prec, n)
                best, besta = 0.0, None  # concede/stop
                for i in en:
                    if blocked >> i & 1:
                        # recover
                        if tau >= ri[i]:
                            val = q[i] * V[done][blocked & ~(1 << i)][tau - ri[i]] + (1 - q[i]) * V[done][blocked][tau - ri[i]]
                            if val > best:
                                best, besta = val, ('rec', i)
                        # attempt while blocked (low p)
                        if tau >= di[i]:
                            pdone = done | (1 << i)
                            val = p[i] * 0.25 * (w[i] + V[pdone][blocked][tau - di[i]]) + (1 - p[i] * 0.25) * V[done][blocked][tau - di[i]]
                            if val > best:
                                best, besta = val, ('att', i)
                    else:
                        if tau >= di[i]:
                            pdone = done | (1 << i)
                            bdone = blocked | (1 << i)
                            # failure may block the step with prob beta=0.30
                            fail_unblocked = V[done][blocked][tau - di[i]]
                            fail_blocked = V[done][bdone][tau - di[i]]
                            val = p[i] * (w[i] + V[pdone][blocked][tau - di[i]]) \
                                  + (1 - p[i]) * (0.70 * fail_unblocked + 0.30 * fail_blocked)
                            if val > best:
                                best, besta = val, ('att', i)
                V[done][blocked][tau] = best
                A[done][blocked][tau] = besta
    return V, A, T

def dp_action(done, blocked, remaining, profile, T=65):
    key = id(profile)
    if key not in DP_CACHE:
        DP_CACHE[key] = build_dp(profile, T)
    V, A, _ = DP_CACHE[key]
    tau = max(0, min(T, int(round(remaining))))
    if tau == 0:
        return None
    return A[done][blocked][tau]

def dp_choice(done, blocked, remaining, profile, T=65):
    a = dp_action(done, blocked, remaining, profile, T)
    return None if a is None else a[1]

DP_CACHE = {}

def run_planning(n=6000):
    out = {}
    for name, prof in PROFILES.items():
        row = {}
        for policy in ['sequential', 'greedy_index', 'hier_dp']:
            rows = [run_episode(prof, policy) for _ in range(n)]
            scores = [r[0] for r in rows]
            row[policy] = {
                'mean': statistics.mean(scores),
                'std': statistics.pstdev(scores),
                'full_score_rate': sum(s >= sum(prof['w']) - 1e-9 for s in scores) / n,
                'budget_exhausted_rate': sum(r[1] for r in rows) / n,
            }
        out[name] = row
    return out

if __name__ == '__main__':
    res = {
        'insertion': run_insertion(),
        'planning': run_planning(),
        'notes': {
            'insertion': '2-D lateral + 1-D axial point-mass proxy; 4000 episodes/policy; no real robot data.',
            'planning': 'Monte Carlo over representative official step weights; durations/success are assumptions, 6000 episodes/policy.',
        },
    }
    print(json.dumps(res, indent=2, ensure_ascii=False))
