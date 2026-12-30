import json
import math
import random
import statistics
from collections import defaultdict

random.seed(20261230)

LEADERBOARD = '/home/runner/work/xuen/xuen/workspace/unibot_leaderboard_2026-12-30.json'
OUT = '/tmp/opencode/round4_vigil.out'


def gauss(mu=0.0, sigma=1.0):
    return random.gauss(mu, sigma)


def pos_abs(mu=0.0, sigma=1.0):
    return abs(gauss(mu, sigma))


def percentile(xs, q):
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = (len(xs) - 1) * q
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    if lo == hi:
        return xs[lo]
    return xs[lo] * (hi - k) + xs[hi] * (k - lo)


def auc(neg_scores, pos_scores):
    allv = [(s, 0) for s in neg_scores] + [(s, 1) for s in pos_scores]
    allv.sort(key=lambda x: x[0])
    rank_sum = 0.0
    n_pos = len(pos_scores)
    n_neg = len(neg_scores)
    i = 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            if allv[k][1] == 1:
                rank_sum += avg_rank
        i = j
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def average_precision(neg_scores, pos_scores):
    allv = [(s, 1) for s in pos_scores] + [(s, 0) for s in neg_scores]
    allv.sort(key=lambda x: -x[0])
    tp = fp = 0
    prev_recall = 0.0
    ap = 0.0
    n_pos = len(pos_scores)
    i = 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            if allv[j][1] == 1:
                tp += 1
            else:
                fp += 1
            j += 1
        recall = tp / n_pos
        precision = tp / max(1, tp + fp)
        ap += (recall - prev_recall) * precision
        prev_recall = recall
        i = j
    return ap


def leaderboard_stats():
    d = json.load(open(LEADERBOARD))
    models = d['models']
    task_rows = []
    for t in d['tasks']:
        succ = []
        durs = []
        for m in models:
            for tm in m['task_metrics']:
                if tm['task'] == t:
                    succ.append(tm['success_rate'])
                    durs.append(tm['avg_duration_sec'])
        task_rows.append((t, statistics.mean(succ), statistics.mean(durs),
                          statistics.pstdev(durs)))
    mean_succ = statistics.mean(statistics.mean([tm['success_rate'] for tm in m['task_metrics']]) for m in models)
    all_dur = [tm['avg_duration_sec'] for m in models for tm in m['task_metrics']]
    within_sd = statistics.mean(r[3] for r in task_rows)
    mean_dur = statistics.mean(all_dur)
    return {
        'n_models': len(models),
        'n_tasks': len(d['tasks']),
        'mean_success_pct': mean_succ,
        'mean_failure_pct': 100.0 - mean_succ,
        'mean_duration_sec': mean_dur,
        'within_task_duration_sd_sec': within_sd,
        'chunks_at_0_5s': mean_dur / 0.5,
        'max_task_mean_duration_sec': max(r[2] for r in task_rows),
    }


def make_fault_episode(kind, onset, T, amp=1.0):
    app = 0.0
    rel = prog = act = kin = serv = 0.0
    steps = []
    for t in range(T):
        e_app = pos_abs(0.0, 0.25) + app
        e_rel = pos_abs(0.0, 0.20)
        e_prog = pos_abs(0.0, 0.16)
        e_act = pos_abs(0.0, 0.22)
        e_kin = pos_abs(0.0, 0.25)
        e_serv = pos_abs(0.0, 0.05)
        if t >= onset:
            age = 1.0 - math.exp(-(t - onset + 1) / 2.0)
            if kind == 'stuck':
                e_prog += 1.25 * amp * age
                e_act += 0.15 * amp * age
            elif kind == 'slip':
                e_act += 1.05 * amp * age
                e_kin += 0.85 * amp * age
                e_prog += 0.35 * amp * age
            elif kind == 'wrong_object':
                e_rel += 1.15 * amp * age
                e_prog += 0.20 * amp * age
            elif kind == 'service':
                e_serv += 1.45 * amp * age
            elif kind == 'occlusion':
                e_act += 0.70 * amp * age
                e_prog += 0.55 * amp * age
                e_kin += 0.35 * amp * age
        steps.append((e_app, e_rel, e_prog, e_act, e_kin, e_serv))
    return steps


def make_normal_episode(nuisance, T):
    app_shift = 0.85 if nuisance else 0.0
    steps = []
    rel_shift = 0.08 if nuisance else 0.0
    for t in range(T):
        steps.append((pos_abs(0.0, 0.25) + app_shift,
                      pos_abs(0.0, 0.20) + rel_shift,
                      pos_abs(0.0, 0.16),
                      pos_abs(0.0, 0.22),
                      pos_abs(0.0, 0.25),
                      pos_abs(0.0, 0.05)))
    return steps


def det_scores(steps, name, persistence=2):
    out = []
    for (e_app, e_rel, e_prog, e_act, e_kin, e_serv) in steps:
        if name == 'naive_ood':
            s = e_app + 0.35 * e_rel + 0.2 * e_prog + 0.1 * e_act
        elif name == 'progress_only':
            s = e_prog
        elif name == 'action_only':
            s = max(e_act, 0.5 * e_kin)
        elif name == 'relation_only':
            s = e_rel
        elif name == 'combined_task':
            s = max(e_prog, 0.9 * e_rel, 0.85 * e_act, 0.75 * e_kin, 0.8 * e_serv)
        else:
            raise ValueError(name)
        out.append(s)
    if persistence and persistence > 1:
        smoothed = []
        for i, s in enumerate(out):
            lo = max(0, i - persistence + 1)
            smoothed.append(statistics.mean(out[lo:i + 1]))
        out = smoothed
    return out


def anomaly_sim(n_nominal=600, n_benign=600, n_fault=900, T=24):
    cal_nominal = [make_normal_episode(False, T) for _ in range(500)]
    cal_benign = [make_normal_episode(True, T) for _ in range(500)]
    test_nominal = [make_normal_episode(False, T) for _ in range(n_nominal)]
    test_benign = [make_normal_episode(True, T) for _ in range(n_benign)]
    kinds = ['stuck', 'slip', 'wrong_object', 'service', 'occlusion']
    probs = [0.28, 0.28, 0.16, 0.14, 0.14]
    faults = []
    for i in range(n_fault):
        u = random.random()
        c = 0.0
        kind = kinds[-1]
        for k, p in zip(kinds, probs):
            c += p
            if u <= c:
                kind = k
                break
        onset = random.randint(4, T - 4)
        amp = random.uniform(0.75, 1.35) if random.random() < 0.8 else random.uniform(0.25, 0.55)
        faults.append((kind, onset, make_fault_episode(kind, onset, T, amp=amp)))

    names = ['naive_ood', 'progress_only', 'action_only', 'relation_only', 'combined_task']
    results = {}
    for persist in [1, 2, 3]:
        for name in names:
            cal_scores = []
            for ep in cal_nominal:
                sc = det_scores(ep, name, persist)
                cal_scores.append(max(sc))
            if name != 'naive_ood':
                for ep in cal_benign:
                    sc = det_scores(ep, name, persist)
                    cal_scores.append(max(sc))
            q = percentile(cal_scores, 0.99)
            def ep_max(ep):
                return max(det_scores(ep, name, persist))
            nominal_max = [ep_max(ep) for ep in test_nominal]
            benign_max = [ep_max(ep) for ep in test_benign]
            fault_max = [ep_max(ep[2]) for ep in faults]
            nominal_far = sum(1 for x in nominal_max if x > q) / len(nominal_max)
            benign_far = sum(1 for x in benign_max if x > q) / len(benign_max)
            auroc = auc(nominal_max, fault_max)
            ap = average_precision(nominal_max, fault_max)
            delays = []
            detected = 0
            prealarm = 0
            for kind, onset, ep in faults:
                sc = det_scores(ep, name, persist)
                alarm_ts = [i for i, x in enumerate(sc) if x > q]
                if any(i < onset for i in alarm_ts):
                    prealarm += 1
                after = [i for i in alarm_ts if i >= onset]
                if after:
                    detected += 1
                    delays.append(after[0] - onset)
                else:
                    delays.append(T - onset)
            results[(persist, name)] = {
                'q': q,
                'nominal_far': nominal_far,
                'benign_far': benign_far,
                'auroc': auroc,
                'auprc': ap,
                'detected': detected / len(faults),
                'median_delay_steps': statistics.median(delays),
                'mean_delay_steps': statistics.mean(delays),
                'prealarm_rate': prealarm / len(faults),
            }
    return results


def intent_sim(n_ep=1500, T=18, K=4):
    p = 0.68
    switch = 0.035
    verify_taus = [0.55, 0.70, 0.85, 1.0]
    stats = defaultdict(lambda: {'wrong': 0, 'steps': 0, 'verify': 0, 'cost': 0.0})
    for _ in range(n_ep):
        true = random.randrange(K)
        belief = [1.0 / K] * K
        for t in range(T):
            if t > 0 and random.random() < switch:
                true = (true + random.randrange(1, K)) % K
            obs = true if random.random() < p else random.randrange(K)
            raw_pred = obs
            stats['raw']['steps'] += 1
            if raw_pred != true:
                stats['raw']['wrong'] += 1
            nb = [0.0] * K
            for j in range(K):
                trans_sum = 0.0
                for i in range(K):
                    if i == j:
                        trans_sum += belief[i] * (1 - switch)
                    else:
                        trans_sum += belief[i] * (switch / (K - 1))
                lik = p if j == obs else (1 - p) / (K - 1)
                nb[j] = trans_sum * lik
            z = sum(nb)
            belief = [x / z for x in nb]
            pred = max(range(K), key=lambda k: belief[k])
            stats['hmm']['steps'] += 1
            if pred != true:
                stats['hmm']['wrong'] += 1
            stats['hmm']['cost'] += 10.0 if pred != true else 0.0
            ent = -sum(b * math.log(max(b, 1e-12)) for b in belief)
            for tau in verify_taus:
                key = f'hmm_verify_{tau}'
                stats[key]['steps'] += 1
                if ent > tau:
                    extra = true if random.random() < p else random.randrange(K)
                    nb2 = [belief[j] * (1.0 if j == extra else 0.01) for j in range(K)]
                    z2 = sum(nb2)
                    belief2 = [x / z2 for x in nb2]
                    pred2 = max(range(K), key=lambda k: belief2[k])
                    stats[key]['verify'] += 1
                    stats[key]['cost'] += 1.0 + 0.2
                    if pred2 != true:
                        stats[key]['wrong'] += 1
                        stats[key]['cost'] += 10.0
                else:
                    if pred != true:
                        stats[key]['wrong'] += 1
                        stats[key]['cost'] += 10.0
        stats['raw']['cost'] += 0.0
    out = {}
    for k, v in stats.items():
        steps = v['steps'] or 1
        wrong_rate = v['wrong'] / steps
        cost = v['cost'] / steps
        if k == 'raw':
            cost = wrong_rate * 10.0
        out[k] = {
            'wrong_rate': wrong_rate,
            'verify_rate': v['verify'] / steps,
            'expected_cost_per_step': cost,
        }
    return out


def main():
    lines = []
    lb = leaderboard_stats()
    lines.append('== leaderboard timing/failure headroom ==')
    for k, v in lb.items():
        lines.append(f'{k}: {v}')

    res = anomaly_sim()
    lines.append('')
    lines.append('== synthetic anomaly detection (episode q at 1%; naive_ood calibrated nominal-only, task detectors nominal+benign) ==')
    lines.append('persist | detector | nominal FAR | benign FAR | AUROC | AUPRC | detected | median_delay_steps | mean_delay_steps | prealarm')
    for persist in [1, 2, 3]:
        for name in ['naive_ood', 'progress_only', 'action_only', 'relation_only', 'combined_task']:
            v = res[(persist, name)]
            if persist == 1 or name in ('naive_ood', 'combined_task'):
                lines.append(
                    f"{persist} | {name} | {v['nominal_far']:.3f} | {v['benign_far']:.3f} | "
                    f"{v['auroc']:.3f} | {v['auprc']:.3f} | {v['detected']:.3f} | "
                    f"{v['median_delay_steps']:.1f} | {v['mean_delay_steps']:.1f} | {v['prealarm_rate']:.3f}"
                )

    it = intent_sim()
    lines.append('')
    lines.append('== synthetic intent belief + verification ==')
    lines.append('method | wrong_rate | verify_rate | cost_per_step (wrong=10, verify=1.2)')
    for k in ['raw', 'hmm', 'hmm_verify_0.55', 'hmm_verify_0.7', 'hmm_verify_0.85', 'hmm_verify_1.0']:
        v = it[k]
        lines.append(f"{k} | {v['wrong_rate']:.3f} | {v['verify_rate']:.3f} | {v['expected_cost_per_step']:.3f}")

    text = '\n'.join(lines) + '\n'
    open(OUT, 'w').write(text)
    print(text)


if __name__ == '__main__':
    main()
