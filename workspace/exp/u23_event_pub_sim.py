import json
import math
import random
import statistics


def gauss(x, mu, sigma):
    return math.exp(-0.5 * ((x - mu) / sigma) ** 2)


def render(t_ms, pos, illum, width, sigma, noise, rng):
    vals = []
    for p in range(width):
        v = illum * (0.5 + 0.8 * gauss(p, pos, sigma)) + rng.gauss(0.0, noise)
        vals.append(math.log(max(v, 1e-4)))
    return vals


def make_trial(seed, width=32, duration=6000, fast=False, null=False):
    rng = random.Random(seed)
    sigma = 1.6
    noise = 0.012
    base = width * 0.5
    t_slow = rng.randint(1200, duration - 1800)
    t_fast = rng.randint(1800, duration - 1200)
    if not null:
        amp_slow = rng.uniform(3.0, 5.0)
        amp_fast = rng.uniform(5.0, 8.0)
        fast_len = rng.uniform(12.0, 24.0)
    else:
        amp_slow = 0.0
        amp_fast = 0.0
        fast_len = 1.0
    illum_events = []
    for _ in range(rng.randint(0, 2)):
        ti = rng.randint(200, duration - 200)
        illum_events.append((ti, rng.uniform(0.08, 0.35)))

    def illum_at(t):
        v = 1.0
        for ti, a in illum_events:
            if t >= ti:
                v *= (1.0 + a)
        return v

    def pos_at(t):
        x = base + 0.8 * math.sin(2.0 * math.pi * t / 900.0)
        if not null:
            if t >= t_slow:
                frac = min(1.0, (t - t_slow) / 100.0)
                x += amp_slow * frac
            if t_fast <= t < t_fast + fast_len:
                x += amp_fast * math.sin(math.pi * (t - t_fast) / fast_len)
        return x

    return {
        'rng': rng, 'width': width, 'duration': duration, 'sigma': sigma,
        'noise': noise, 'pos_at': pos_at, 'illum_at': illum_at,
        't_slow': t_slow, 't_fast': t_fast, 'fast_len': fast_len,
        'fast': fast, 'null': null,
    }


def event_detector(trial, threshold):
    rng = trial['rng']
    prev = render(0, trial['pos_at'](0), trial['illum_at'](0), trial['width'], trial['sigma'], trial['noise'], rng)
    hits = []
    for t in range(1, trial['duration'] + 1):
        cur = render(t, trial['pos_at'](t), trial['illum_at'](t), trial['width'], trial['sigma'], trial['noise'], rng)
        diffs = [cur[p] - prev[p] for p in range(trial['width'])]
        med = statistics.median(diffs)
        stat = max(abs(d - med) for d in diffs)
        if stat > threshold:
            hits.append(t)
        prev = cur
    return hits


def sample_frames(trial, dt_ms):
    rng = trial['rng']
    times = []
    t = 0.0
    while t <= trial['duration']:
        times.append(int(round(t)))
        t += dt_ms
    frames = [render(t, trial['pos_at'](t), trial['illum_at'](t), trial['width'], trial['sigma'], trial['noise'], rng) for t in times]
    return times, frames


def frame_detector(trial, threshold, block=1, dt_ms=1000.0 / 30.0):
    times, frames = sample_frames(trial, dt_ms)
    hits = []
    for i in range(len(frames)):
        j = i - block
        if j < 0:
            continue
        diffs = [frames[i][p] - frames[j][p] for p in range(trial['width'])]
        med = statistics.median(diffs)
        stat = max(abs(d - med) for d in diffs)
        if stat > threshold:
            hits.append(times[i])
    return hits


def calibrate(threshold_fn, seeds, q=0.99):
    stats = []
    for s in seeds:
        trial = make_trial(s, null=True)
        stats.append(threshold_fn(trial))
    stats.sort()
    return stats[int(q * (len(stats) - 1))]


def max_event_stat(trial):
    rng = trial['rng']
    prev = render(0, trial['pos_at'](0), trial['illum_at'](0), trial['width'], trial['sigma'], trial['noise'], rng)
    best = 0.0
    for t in range(1, trial['duration'] + 1):
        cur = render(t, trial['pos_at'](t), trial['illum_at'](t), trial['width'], trial['sigma'], trial['noise'], rng)
        diffs = [cur[p] - prev[p] for p in range(trial['width'])]
        med = statistics.median(diffs)
        best = max(best, max(abs(d - med) for d in diffs))
        prev = cur
    return best


def max_frame_stat(trial, block=1, dt_ms=1000.0 / 30.0):
    times, frames = sample_frames(trial, dt_ms)
    best = 0.0
    for i in range(len(frames)):
        j = i - block
        if j < 0:
            continue
        diffs = [frames[i][p] - frames[j][p] for p in range(trial['width'])]
        med = statistics.median(diffs)
        best = max(best, max(abs(d - med) for d in diffs))
    return best


def first_after(hits, t0, horizon):
    for h in hits:
        if t0 <= h <= t0 + horizon:
            return h
    return None


def latency_summary(latencies):
    if not latencies:
        return {'n': 0}
    return {
        'n': len(latencies),
        'mean_ms': round(statistics.mean(latencies), 2),
        'median_ms': round(statistics.median(latencies), 2),
        'p95_ms': round(sorted(latencies)[int(0.95 * (len(latencies) - 1))], 2),
        'max_ms': round(max(latencies), 2),
    }


def run_event_experiment(n_cal=70, n_test=120):
    cal_seeds = list(range(1000, 1000 + n_cal))
    test_seeds = list(range(5000, 5000 + n_test))
    th_event = calibrate(max_event_stat, cal_seeds)
    th_frame = calibrate(lambda tr: max_frame_stat(tr, block=1), cal_seeds)
    th_block = calibrate(lambda tr: max_frame_stat(tr, block=8), cal_seeds)

    slow_event, slow_frame, slow_block = [], [], []
    fast_event, fast_frame, fast_block = [], [], []
    for s in test_seeds:
        tr = make_trial(s)
        he = event_detector(tr, th_event)
        hf = frame_detector(tr, th_frame, block=1)
        hb = frame_detector(tr, th_block, block=8)
        l = first_after(he, tr['t_slow'], 300)
        if l is not None:
            slow_event.append(l - tr['t_slow'])
        l = first_after(hf, tr['t_slow'], 300)
        if l is not None:
            slow_frame.append(l - tr['t_slow'])
        l = first_after(hb, tr['t_slow'], 600)
        if l is not None:
            slow_block.append(l - tr['t_slow'])
        l = first_after(he, tr['t_fast'], 120)
        if l is not None:
            fast_event.append(l - tr['t_fast'])
        l = first_after(hf, tr['t_fast'], 120)
        if l is not None:
            fast_frame.append(l - tr['t_fast'])
        l = first_after(hb, tr['t_fast'], 120)
        if l is not None:
            fast_block.append(l - tr['t_fast'])

    return {
        'settings': {'width': 32, 'duration_ms': 6000, 'calibration_trials': n_cal, 'test_trials': n_test,
                     'frame_rate_hz': 30, 'event_rate_hz': 1000, 'block_frames': 8},
        'thresholds': {'event_logdiff': round(th_event, 4), 'frame_logdiff': round(th_frame, 4),
                       'block8_logdiff': round(th_block, 4)},
        'slow_displacement': {
            'event_oracle': {'detect_rate': len(slow_event) / n_test, **latency_summary(slow_event)},
            'frame_30hz': {'detect_rate': len(slow_frame) / n_test, **latency_summary(slow_frame)},
            'block8_30hz': {'detect_rate': len(slow_block) / n_test, **latency_summary(slow_block)},
        },
        'fast_transient_12_24ms': {
            'event_oracle': {'detect_rate': len(fast_event) / n_test, **latency_summary(fast_event)},
            'frame_30hz': {'detect_rate': len(fast_frame) / n_test, **latency_summary(fast_frame)},
            'block8_30hz': {'detect_rate': len(fast_block) / n_test, **latency_summary(fast_block)},
        },
    }


def sign_test_gate(z, alpha=0.05):
    return z >= 1.6448536269514722


def run_publication_experiment(n_sims=20000, k=20, se=0.25):
    def one(null):
        rng = random.Random(42)
        vals = []
        for sim in range(n_sims):
            if null:
                mu = [0.0] * k
            else:
                mu = [rng.gauss(0.30, 0.50) for _ in range(k)]
            val = [mu[i] + rng.gauss(0.0, se) for i in range(k)]
            sel = max(range(k), key=lambda i: val[i])
            test1 = mu[sel] + rng.gauss(0.0, se)
            test2 = mu[sel] + rng.gauss(0.0, se)
            vals.append((max(val), mu[sel], test1, test2))
        z = [v[2] / se for v in vals]
        z2 = [v[3] / se for v in vals]
        accepted = [i for i in range(n_sims) if sign_test_gate(z[i])]
        rep = [i for i in range(n_sims) if sign_test_gate(z[i]) and sign_test_gate(z2[i])]
        out = {
            'validation_max_mean': round(statistics.mean(v[0] for v in vals), 3),
            'selected_true_mean': round(statistics.mean(v[1] for v in vals), 3),
            'holdout_unbiased_mean': round(statistics.mean(v[2] for v in vals), 3),
            'validation_inflation_mean': round(statistics.mean(v[0] - v[1] for v in vals), 3),
            'holdout_bias_mean': round(statistics.mean(v[2] - v[1] for v in vals), 3),
            'always_publish_rate': 1.0,
            'single_holdout_accept_rate': round(len(accepted) / n_sims, 4),
            'single_holdout_accepted_true_mean': round(statistics.mean(vals[i][1] for i in accepted), 3) if accepted else None,
            'single_holdout_false_share': round(sum(1 for i in accepted if vals[i][1] <= 0) / len(accepted), 4) if accepted else None,
            'replication_accept_rate': round(len(rep) / n_sims, 4),
            'replication_accepted_true_mean': round(statistics.mean(vals[i][1] for i in rep), 3) if rep else None,
            'replication_false_share': round(sum(1 for i in rep if vals[i][1] <= 0) / len(rep), 4) if rep else None,
        }
        return out

    return {
        'settings': {'n_sims': n_sims, 'candidates': k, 'eval_se': se, 'alpha': 0.05,
                     'gate_z': 1.6448536269514722},
        'null_all_zero': one(True),
        'mixed_mu_N_0.30_0.50': one(False),
    }


if __name__ == '__main__':
    result = {
        'event_resolution': run_event_experiment(),
        'publication_gate': run_publication_experiment(),
    }
    with open('exp/u23_event_pub_results.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
