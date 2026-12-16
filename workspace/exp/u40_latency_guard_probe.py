#!/usr/bin/env python3
"""U40 probe: (1) micro-benchmark of 30Hz compliant guard; (2) synthetic
shared-backend queueing sensitivity for action-chunk amortization.
Synthetic mechanism check only; not benchmark evidence."""
import heapq, json, math, random, time
import numpy as np

rng = np.random.default_rng(20261216)

# ---------- (1) fast compliant guard micro-benchmark ----------
DIM = 18  # 2*7 arm + 2 gripper + pivot(2 of 7) is not used; keep 18-dof proxy
q_min = np.full(DIM, -2.8)
q_max = np.full(DIM, 2.8)
eps_smooth = 0.10  # rad / 33ms, from arm-only p99 of 42.7k nominal steps
v_max = eps_smooth
alpha = 0.35  # virtual compliance gain on tracking residual
last = np.zeros(DIM)

def guard_step(raw_cmd, q_obs):
    global last
    # finite + envelope gate
    raw = np.nan_to_num(raw_cmd, nan=0.0, posinf=0.0, neginf=0.0)
    raw = np.clip(raw, q_min, q_max)
    # virtual compliance: pull target toward measured state when tracking error is large
    resid = raw - q_obs
    norm = float(np.max(np.abs(resid)))
    if norm > 0.15:
        raw = raw - alpha * resid * min(1.0, (norm - 0.15) / norm)
    # rate limiter toward previous safe target (smoothness / interaction regularity)
    delta = raw - last
    peak = float(np.max(np.abs(delta)))
    if peak > v_max:
        raw = last + delta * (v_max / peak)
    if not np.all(np.isfinite(raw)):
        raw = last.copy()
    last = raw
    return raw

warm, N = 2000, 50000
q_obs = np.zeros(DIM)
raw = rng.normal(0, 0.2, DIM)
for _ in range(warm):
    guard_step(raw, q_obs)
ts = []
for _ in range(N):
    raw = last + rng.normal(0, 0.05, DIM)
    q_obs = last + rng.normal(0, 0.02, DIM)
    t0 = time.perf_counter_ns()
    guard_step(raw, q_obs)
    ts.append(time.perf_counter_ns() - t0)
ts = np.array(ts, dtype=float) / 1e6  # ms
guard_stats = {
    'n': int(N), 'mean_ms': float(ts.mean()), 'p50_ms': float(np.percentile(ts, 50)),
    'p99_ms': float(np.percentile(ts, 99)), 'p999_ms': float(np.percentile(ts, 99.9)),
    'max_ms': float(ts.max()), 'deadline_ms': 33.333,
    'share_of_deadline_p99': float(np.percentile(ts, 99) / 33.333),
}

# ---------- (2) synthetic shared-backend queue sensitivity ----------
# lognormal service time: median 8 ms, log-sigma 0.5 -> mean ~9.1 ms, p99 ~25.6 ms
MED = 8.0
SIG = 0.5
def draw_service():
    return MED * math.exp(SIG * float(rng.standard_normal()))

def simulate(N, T_a, n_requests=8000, deadline_ms=33.333):
    # each port requests every T_a*33.333 ms; simulate both FIFO shared backend.
    period = T_a * 33.333
    # arrivals for each port with small phase jitter (uniform over period)
    arr = []
    for p in range(N):
        t = float(rng.uniform(0, period))
        for _ in range(n_requests):
            arr.append((t, p))
            t += max(0.0, period + float(rng.normal(0, 0.5)))
    arr.sort()
    # FIFO single server
    busy_until = 0.0
    wait_lat = []
    miss = 0
    for t, p in arr[:n_requests * N]:
        start = max(t, busy_until)
        s = draw_service()
        finish = start + s
        busy_until = finish
        lat = finish - t
        wait_lat.append(lat)
        if lat > deadline_ms:
            miss += 1
    lat = np.array(wait_lat)
    return {
        'N': N, 'T_a': T_a, 'offered_load': float(N * (1.0 / period) * MED * math.exp(SIG * SIG / 2)),
        'lat_p50_ms': float(np.percentile(lat, 50)),
        'lat_p99_ms': float(np.percentile(lat, 99)),
        'lat_p999_ms': float(np.percentile(lat, 99.9)),
        'miss_rate_33.3ms': float(miss / len(lat)),
    }

configs = []
for T_a in [1, 2, 4, 8]:
    for N in [1, 3, 8, 16]:
        configs.append(simulate(N, T_a, n_requests=4000))

out = {
    'note': 'U40 synthetic mechanism check; not benchmark evidence. Queue model: shared FIFO server, lognormal service median 8ms sigma 0.5; per-port period T_a*33.333ms.',
    'guard_microbenchmark': guard_stats,
    'queue_sensitivity': configs,
}
json.dump(out, open('exp/u40_latency_guard_probe_results.json', 'w'), indent=2)
print(json.dumps(out, indent=2)[:4000])
