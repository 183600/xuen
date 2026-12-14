"""U-C1 mechanism check: multi-port serving budget x segmentation-grounded contact.

NOT benchmark evidence. Declared generative models, not fit to the real board.

Part A (multi-port deployment):
  N evaluation robots each request a policy action every chunk period P
  (T_a * 33 ms). A shared backend must serve three classes on one compute
  resource:
      fast : per-chunk action decode        (every chunk)
      slow : dual-decoder progress query     (every K chunks)
      seg  : segmentation-grounded check     (every chunk)
  Compare FIFO, priority (non-preemptive), priority + preemption of slow/seg
  at a quantum Q.  Report per-class p50/p99/max latency and deadline misses.
  Question: does head-of-line blocking of a slow request blow the fast p99,
  and does port-aware priority/preemption restore a stable fast tail?

Part B (semantic segmentation):
  True contact c ~ Bernoulli. Proprioceptive tracking error
      e = g * c + noise,   g = unknown controller gain (R7)
  Visual segmentation score
      s = c + noise,  uninformative on a fraction of occluded frames.
  A single threshold on e drifts with g.  Compare AUC(e), AUC(s), and a
  rank-average fusion that is invariant to monotone rescaling.  Also show
  the operating-point (recall at fixed nominal FPR) drift of the e-only
  detector as g changes.

Evidence level B: reproduces mechanisms and their boundary, not the board.
"""
import json
import os
import sys
from collections import defaultdict

_HERE = os.path.dirname(os.path.abspath(__file__))
_PYLIBS = os.path.abspath(os.path.join(_HERE, '..', '.pylibs'))
if os.path.isdir(_PYLIBS) and _PYLIBS not in sys.path:
    sys.path.insert(0, _PYLIBS)

import numpy as np  # noqa: E402

SEED = 20261214


# --------------------------------------------------------------------------
# Part A: multi-port serving
# --------------------------------------------------------------------------
def _serve(N, policy, rng, horizon=60000, P=264.0, K=6, Q=10.0):
    # service-time generators (ms)
    def svc(cls):
        if cls == 'fast':
            return max(4.0, rng.normal(20.0, 4.0))
        if cls == 'slow':
            return max(20.0, rng.normal(80.0, 12.0))
        return max(1.0, rng.normal(5.0, 1.5))  # seg

    arrivals = defaultdict(list)  # int ms -> list of jobs
    jid = 0
    for p in range(N):
        t = float(rng.uniform(0.0, P))
        idx = 0
        while t < horizon:
            for cls in ('fast', 'seg'):
                arrivals[int(round(t))].append(
                    dict(id=jid, port=p, cls=cls, arr=t,
                         rem=svc(cls), prio={'fast': 0, 'slow': 1, 'seg': 2}[cls]))
                jid += 1
            if idx % K == 0:
                arrivals[int(round(t))].append(
                    dict(id=jid, port=p, cls='slow', arr=t,
                         rem=svc('slow'), prio=1))
                jid += 1
            idx += 1
            t += P

    prio_of = {'fast': 0, 'slow': 1, 'seg': 2}
    if policy == 'budget_preempt':
        prio_of = {'fast': 0, 'seg': 0, 'slow': 1}
    for job in arrivals.values():
        for j in job:
            j['prio'] = prio_of[j['cls']]
    queue = []            # waiting jobs
    cur = None
    cur_since = 0
    lat = defaultdict(list)
    busy_ms = 0.0
    deadline = {'fast': 100.0, 'slow': 400.0, 'seg': 100.0}
    miss = defaultdict(int)
    count = defaultdict(int)

    def pick():
        if policy == 'fifo':
            return 0  # earliest arrival, queue kept sorted by arrival
        best = min(range(len(queue)), key=lambda i: (queue[i]['prio'], queue[i]['arr']))
        return best

    for t in range(horizon):
        if t in arrivals:
            queue.extend(arrivals[t])
        if policy == 'fifo':
            queue.sort(key=lambda j: j['arr'])

        if cur is None:
            if queue:
                cur = queue.pop(pick())
                cur_since = t
        elif policy in ('prio_preempt', 'budget_preempt') and cur['cls'] != 'fast':
            has_fast = any(j['cls'] == 'fast' for j in queue)
            if has_fast and (t - cur_since) >= Q:
                queue.append(cur)
                cur = queue.pop(pick())
                cur_since = t

        if cur is not None:
            cur['rem'] -= 1.0
            busy_ms += 1.0
            if cur['rem'] <= 0.0:
                done = t + 1.0 - cur['arr']
                lat[cur['cls']].append(done)
                count[cur['cls']] += 1
                if done > deadline[cur['cls']]:
                    miss[cur['cls']] += 1
                cur = None

    out = {}
    for cls in ('fast', 'slow', 'seg'):
        a = np.asarray(lat[cls], dtype=float)
        out[cls] = dict(
            n=int(a.size),
            p50=float(np.percentile(a, 50)) if a.size else None,
            p99=float(np.percentile(a, 99)) if a.size else None,
            mx=float(a.max()) if a.size else None,
            miss=float(miss[cls] / max(1, count[cls])),
        )
    out['util'] = float(busy_ms / horizon)
    return out


def part_a():
    res = {}
    for N in (1, 3, 5):
        for pi, policy in enumerate(('fifo', 'prio', 'prio_preempt', 'budget_preempt')):
            rng = np.random.default_rng(SEED + 100 * N + 11 * pi)
            res[f'N{N}/{policy}'] = _serve(N, policy, rng)
    return res


# --------------------------------------------------------------------------
# Part B: segmentation-grounded contact fusion
# --------------------------------------------------------------------------
def _auc(y, s):
    y = np.asarray(y).astype(bool)
    s = np.asarray(s, dtype=float)
    order = np.argsort(s, kind='mergesort')
    ss = s[order]
    ranks = np.empty(s.size, dtype=float)
    i = 0
    while i < s.size:
        j = i
        while j + 1 < s.size and ss[j + 1] == ss[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    n1 = int(y.sum())
    n0 = int(y.size - n1)
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def _rank(x):
    order = np.argsort(x, kind='mergesort')
    ss = x[order]
    r = np.empty(x.size, dtype=float)
    i = 0
    while i < x.size:
        j = i
        while j + 1 < x.size and ss[j + 1] == ss[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2.0
        i = j + 1
    return r / max(1.0, x.size - 1.0)


def _detector(y, score, nominal, fpr=0.05):
    # threshold at the (1-fpr) quantile of the negative class; return recall
    y = np.asarray(y).astype(bool)
    neg = score[~y]
    thr = np.quantile(neg, 1.0 - fpr)
    return float((score[y] >= thr).mean())


def part_b():
    M = 400000
    rng = np.random.default_rng(SEED + 7)
    c = (rng.random(M) < 0.25).astype(float)
    sigma_e = 0.55
    sigma_v = 0.70
    occ = rng.random(M) < 0.20
    gains = (0.4, 0.7, 1.0, 1.5, 2.0)
    out = {'gains': list(gains), 'rows': []}
    nominal_gain = 1.0
    # calibrate the e-only threshold at the nominal gain on a separate draw
    cal_rng = np.random.default_rng(SEED + 8)
    c_cal = (cal_rng.random(200000) < 0.25).astype(float)
    e_cal = nominal_gain * c_cal + cal_rng.normal(0, sigma_e, c_cal.size)
    tau = float(np.quantile(e_cal[c_cal == 0], 0.95))

    for g in gains:
        e = g * c + rng.normal(0, sigma_e, M)
        s = c + rng.normal(0, sigma_v, M)
        s = np.where(occ, rng.normal(0.0, 1.2, M), s)
        # rank-average fusion (scale-invariant)
        fused = 0.5 * _rank(e) + 0.5 * _rank(s)
        # robust z-score logistic fusion (scale-invariant to monotone rescaling)
        ze = (e - np.median(e)) / (np.median(np.abs(e - np.median(e))) + 1e-9)
        zs = (s - np.median(s)) / (np.median(np.abs(s - np.median(s))) + 1e-9)
        logit = 1.0 / (1.0 + np.exp(-(0.8 * ze + 0.8 * zs)))
        out['rows'].append(dict(
            g=g,
            auc_e=_auc(c, e),
            auc_s=_auc(c, s),
            auc_fused=_auc(c, fused),
            auc_logit=_auc(c, logit),
            recall_e_at_nominal_fpr=_detector(c, e, nominal_gain),
            recall_fused_at_nominal_fpr=_detector(c, fused, nominal_gain),
            recall_logit_at_nominal_fpr=_detector(c, logit, nominal_gain),
        ))
    out['tau_nominal'] = tau
    out['fpr'] = 0.05
    return out


def main():
    res = {
        'meta': dict(
            seed=SEED,
            note='synthetic mechanism checks; not benchmark evidence',
            part_a='multi-port serving latency under shared backend',
            part_b='proprioceptive vs segmentation-grounded contact fusion',
        ),
        'A_multi_port': part_a(),
        'B_seg_contact': part_b(),
    }
    path = os.path.join(_HERE, 'ubc1_port_seg_results.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print('[saved] ' + path)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
