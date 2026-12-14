"""Toy validation for round U22 (inspiration: 动力学 / 因果推理).

NOT a robot benchmark. Two controlled sub-experiments isolate mechanisms.

Exp A -- Causal intervention attribution from object *dynamics*.
  A robot carries an object (object position is dragged by the commanded EE
  velocity). A human occasionally drags the object. The slow-layer tracker
  only reports object position once per action block (SAM2 cadence in v22),
  i.e. per-block displacement, not per-tick velocity.
    * action-blind : threshold on raw per-block object displacement.
      Cannot separate robot-caused motion from human-caused motion.
    * do(A)-cond.  : threshold on residual between observed displacement and
      displacement predicted from the issued action (commanded EE velocity);
      the robot's own motion is explained away.
  Claim A: at equal false-alarm budget do(A) has strictly higher detection
  (ROC dominates).  Honest limit: unmodeled slip raises the residual floor.

Exp B -- Causal step-DAG belief for credit / verification.
  m steps with prerequisite edges (credit requires ancestors valid).  Each
  block a noisy, dropout-prone observation of validity is available.
    * independent per-step filter (hazard decay, no structure)
    * DAG-constrained belief (child=>parent, parent-invalid=>child-invalid)
  Claim B: DAG belief has lower Brier score and needs fewer verifications;
  the gap grows with observation dropout.
"""
import json
import numpy as np

DT = 1.0 / 30.0
K = 8
RNG_SEED = 20261214


# ==========================================================================
# Exp A
# ==========================================================================
def ee_velocity(t):
    return np.array([0.30 * np.cos(0.9 * t) + 0.10 * np.cos(2.3 * t),
                     0.30 * np.sin(1.1 * t) + 0.10 * np.sin(1.7 * t)])


def run_episode_A(rng, T=8.0, lam_h=0.45, speed_h=0.55, slip=0.0,
                  obs_sigma=0.004, p_drop=0.05):
    nt = int(T / DT)
    events = []
    t = 0.5
    while True:
        t += rng.exponential(1.0 / lam_h)
        if t >= T - 0.7:
            break
        dur = 0.15
        ang = rng.uniform(0, 2 * np.pi)
        vh = speed_h * np.array([np.cos(ang), np.sin(ang)])
        events.append((t, t + dur, vh))
    p = np.zeros(2)
    ps = []
    slip_v = np.zeros(2)
    for k in range(nt):
        tt = k * DT
        dv = ee_velocity(tt) * DT
        slip_v = 0.85 * slip_v + slip * rng.normal(size=2) * np.sqrt(DT)
        dv = dv + slip_v * DT
        for (a, b, vh) in events:
            if a <= tt < b:
                dv = dv + vh * DT
        p = p + dv
        ps.append(p.copy())
    ps = np.array(ps)
    idx = np.arange(K - 1, nt, K)
    obs = []
    for i in idx:
        if rng.random() < p_drop:
            obs.append((int(i), None))
        else:
            obs.append((int(i), ps[i] + rng.normal(scale=obs_sigma, size=2)))
    return dict(ps=ps, obs=obs, events=events, T=T)


def prep_A(ep, alpha=1.0, rot=0.0):
    """Return aligned (score_blind, score_doA, label) arrays for valid blocks."""
    obs = ep['obs']
    sb, sd, lab = [], [], []
    prev_i, prev_p = None, None
    for (i, o) in obs:
        if o is None:
            continue
        if prev_p is not None:
            d = o - prev_p
            sb.append(np.linalg.norm(d))
            pred = np.zeros(2)
            for k in range(prev_i, i):
                pred += ee_velocity(k * DT) * DT
            R = np.array([[np.cos(rot), -np.sin(rot)],
                          [np.sin(rot), np.cos(rot)]])
            pred = alpha * (R @ pred)
            sd.append(np.linalg.norm(d - pred))
            # label: any human window overlaps (prev_i*DT, i*DT]
            hit = any(not (b <= prev_i * DT or a > i * DT)
                      for (a, b, vh) in ep['events'])
            lab.append(hit)
        prev_i, prev_p = i, o
    return np.array(sb), np.array(sd), np.array(lab, dtype=bool)


def roc(scores, lab, grid):
    out = []
    npos = max(lab.sum(), 1)
    nneg = max((~lab).sum(), 1)
    for th in grid:
        al = scores > th
        tp = int((al & lab).sum())
        fa = int((al & ~lab).sum())
        out.append(dict(th=float(th), recall=tp / npos,
                        false_alarm_rate=fa / nneg,
                        tp=tp, npos=int(lab.sum()), fa=fa,
                        nneg=int((~lab).sum())))
    return out


def at_far(pts, target=0.05):
    cand = [p for p in pts if p['false_alarm_rate'] <= target]
    if not cand:
        return dict(min(pts, key=lambda p: p['false_alarm_rate']),
                    infeasible=True)
    return max(cand, key=lambda p: p['recall'])


def pauc(pts, cap=0.20):
    pts = sorted([p for p in pts if p['false_alarm_rate'] <= cap],
                 key=lambda p: p['false_alarm_rate'])
    if len(pts) < 2:
        return 0.0
    xs = np.array([p['false_alarm_rate'] for p in pts])
    ys = np.array([p['recall'] for p in pts])
    return float(np.trapezoid(ys, xs) / cap)


def exp_A():
    rng = np.random.default_rng(RNG_SEED)
    eps = [run_episode_A(rng) for _ in range(500)]
    SB = np.concatenate([prep_A(e)[0] for e in eps])
    SD = np.concatenate([prep_A(e)[1] for e in eps])
    LB = np.concatenate([prep_A(e)[2] for e in eps])
    grid = np.linspace(0.001, 0.20, 200)
    pts_b, pts_d = roc(SB, LB, grid), roc(SD, LB, grid)
    table = {'blind': at_far(pts_b), 'doA': at_far(pts_d)}
    table['blind']['pauc'] = pauc(pts_b)
    table['doA']['pauc'] = pauc(pts_d)
    # sensitivity to *dynamics model mismatch* (Lagrange factor alpha and
    # a rotation error on the predicted self-motion).  alpha=1, rot=0 is the
    # nominal model.  blind does not use the model at all.
    sens = {}
    for alpha, rot in ((1.0, 0.0), (1.10, 0.0), (1.25, 0.0),
                       (1.50, 0.0), (1.25, 0.30)):
        rng2 = np.random.default_rng(RNG_SEED + 7)
        e2 = [run_episode_A(rng2) for _ in range(300)]
        SB2 = np.concatenate([prep_A(e)[0] for e in e2])
        SD2 = np.concatenate([prep_A(e, alpha=alpha, rot=rot)[1] for e in e2])
        LB2 = np.concatenate([prep_A(e)[2] for e in e2])
        row = {}
        for nm, S in (('blind', SB2), ('doA', SD2)):
            q = at_far(roc(S, LB2, grid))
            row[nm] = {k: q[k] for k in ('recall', 'false_alarm_rate')}
            if q.get('infeasible'):
                row[nm]['infeasible'] = True
        sens['%0.2f/%0.2f' % (alpha, rot)] = row
    return dict(table=table, sensitivity=sens,
                n_blocks=int(LB.size), n_pos=int(LB.sum()))


# ==========================================================================
# Exp B
# ==========================================================================
M = 4
PARENTS = {0: [], 1: [0], 2: [0], 3: [1, 2]}


def run_episode_B(rng, T=8.0, lam_h=0.4, p_obs=0.6, flip=0.05, p_drop=0.3):
    nt = int(T / DT)
    nb = nt // K
    events = []
    t = 0.5
    while True:
        t += rng.exponential(1.0 / lam_h)
        if t >= T - 0.5:
            break
        events.append((int(t / DT), int(rng.integers(0, M))))
    a = np.zeros(M)
    obs, truth = [], []
    for b in range(nb):
        tick = (b + 1) * K - 1
        for (et, si) in events:
            if b * K <= et <= tick:
                a[si] = 0.0
        for i in range(M):
            if a[i] < 1.0 and all(a[p] >= 1.0 for p in PARENTS[i]):
                a[i] = min(1.0, a[i] + 0.6)
        valid = np.ones(M)
        for i in range(M):
            ok = a[i] >= 0.99
            for p in PARENTS[i]:
                ok = ok and valid[p]
            valid[i] = 1.0 if ok else 0.0
        truth.append(valid.copy())
        ob = {}
        for i in range(M):
            if rng.random() < p_obs and rng.random() >= p_drop:
                v = valid[i]
                if rng.random() < flip:
                    v = 1 - v
                ob[i] = v
            else:
                ob[i] = None
        obs.append(ob)
    return dict(truth=np.array(truth), obs=obs, nb=nb)


def filter_B(ep, hazard, structural, e=0.05):
    b = np.ones(M) * 0.9
    out = []
    for ob in ep['obs']:
        b = b * (1 - hazard) + 0.5 * hazard
        for i in range(M):
            v = ob[i]
            if v is None:
                continue
            lik1 = (1 - e) if v == 1 else e
            lik0 = e if v == 1 else (1 - e)
            b[i] = lik1 * b[i] / (lik1 * b[i] + lik0 * (1 - b[i]) + 1e-12)
        if structural:
            for _ in range(M + 1):
                for i in range(M):
                    for p in PARENTS[i]:
                        b[p] = max(b[p], b[i])
                for i in range(M):
                    for p in PARENTS[i]:
                        b[i] = min(b[i], b[p])
        b = np.clip(b, 1e-6, 1 - 1e-6)
        out.append(b.copy())
    return np.array(out)


def evaluate_B(eps, hazard, structural):
    brier = 0.0
    ver = 0
    brackets = 0
    for ep in eps:
        b = filter_B(ep, hazard, structural)
        tr = ep['truth']
        brier += np.mean((b - tr) ** 2)
        amb = (b > 0.30) & (b < 0.70)
        ver += int(amb.sum())
        brackets += int(b.size)
    return dict(brier=brier / len(eps), verifications=ver / len(eps),
                brackets=brackets / len(eps))


def exp_B():
    rng = np.random.default_rng(RNG_SEED + 3)
    res = {}
    for p_drop in (0.1, 0.3, 0.5):
        eps = [run_episode_B(rng, p_drop=p_drop) for _ in range(400)]
        row = {}
        for structural in (False, True):
            best = min((dict(evaluate_B(eps, h, structural), hazard=float(h))
                        for h in np.linspace(0.01, 0.30, 30)),
                       key=lambda d: d['brier'])
            row['DAG' if structural else 'indep'] = best
        res[str(p_drop)] = row
    return res


if __name__ == '__main__':
    out = dict(exp_A=exp_A(), exp_B=exp_B())
    with open('/home/runner/work/xuen/xuen/workspace/exp/u22_causal_dyn_results.json',
              'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
