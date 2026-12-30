#!/usr/bin/env python3
"""CommonGround R1: illustrative calculations only.

- Sample-size / power analysis for episode-level success-rate A/B tests.
- A clearly-labelled toy Markov model of silent-failure cascade vs
  commonsense-predicate verification + recovery.
- Per-episode predicate-inference latency budget arithmetic.

No empirical parameters here should be read as measured UniBot numbers.
"""
import math
import random
from statistics import NormalDist

Z = NormalDist()
z_a2 = Z.inv_cdf(0.975)
z_b = Z.inv_cdf(0.80)

def n_per_arm(p0, p1):
    return (z_a2 + z_b) ** 2 * (p0 * (1 - p0) + p1 * (1 - p1)) / (p1 - p0) ** 2

def mde(p0, n, rho=0.0):
    # approximate minimum detectable absolute difference at 80% power, two-sided 5%
    eff_var = 2 * p0 * (1 - p0) * (1 - rho)
    return (z_a2 + z_b) * math.sqrt(eff_var / n)

print("=" * 72)
print("A. POWER / SAMPLE SIZE (normal approx, alpha=.05 two-sided, power=.80)")
print("p0 = 30% success; unpaired per-arm N; paired assumes corr rho and same p")
for d in (0.03, 0.05, 0.08, 0.10, 0.15):
    n = n_per_arm(0.30, 0.30 + d)
    n_pair = n * (1 - 0.5)  # rho=0.5 approximation
    print(f"  delta={d*100:>4.0f} pt: unpaired N/arm={math.ceil(n):>5d}; "
          f"paired(rho=.5) N/arm~{math.ceil(n_pair):>5d}")
print("\nMinimum detectable effect (absolute pt) for given N per arm:")
for n in (100, 160, 320, 1000):
    a = mde(0.30, n, 0.0) * 100
    b = mde(0.30, n, 0.5) * 100
    print(f"  N={n:>4d}/arm: unpaired MDE={a:5.1f} pt; paired(rho=.5) MDE={b:5.1f} pt")
print("  (Official 32 tasks x 10 = 320 episodes is the whole eval, not per arm;")
print("   small +3..5 pt gains need offline proxies / paired designs / larger N.)")

print("\n" + "=" * 72)
print("B. TOY SILENT-FAILURE / VERIFICATION MODEL (ILLUSTRATIVE ONLY)")
print("Parameters: K milestones, T=180s, exec=15s, verify=1s, recover=15s")
print("Per attempt: p success. Failure is silent without verifier.")
print("Verifier: se=P(detect fail|fail), fa=P(flag fail|success);")
print("false alarm triggers recovery with disruption prob gamma=0.10.")
print("Failed+detected triggers recovery/retry. Missed failure cascades to stop.")

def simulate(K=6, T=180.0, t_exec=15.0, t_ver=1.0, t_rec=15.0,
             p=0.85, se=0.0, fa=0.0, gamma=0.10, n_ep=120000, seed=0,
             use_verifier=True, max_loops=200):
    rng = random.Random(seed)
    succ = 0
    score_sum = 0.0
    time_sum = 0.0
    for _ in range(n_ep):
        j = 0
        t = 0.0
        terminal = False
        for _loop in range(max_loops):
            if j >= K:
                break
            # attempt
            if t + t_exec + (t_ver if use_verifier else 0.0) > T:
                terminal = True
                break
            t += t_exec
            ok = rng.random() < p
            if not use_verifier:
                if ok:
                    j += 1
                    continue
                else:
                    terminal = True  # silent failure: cascade, no more credited steps
                    break
            # verify
            t += t_ver
            if ok:
                if rng.random() < (1 - fa):
                    j += 1
                    continue
                # false alarm: spend recovery time; may disturb progress
                if t + t_rec > T:
                    terminal = True
                    break
                t += t_rec
                if rng.random() < gamma:
                    continue  # lost progress, redo milestone
                else:
                    j += 1
                    continue
            else:
                if rng.random() < se:
                    # detected failure -> recover/retry
                    if t + t_rec > T:
                        terminal = True
                        break
                    t += t_rec
                    continue
                else:
                    terminal = True  # missed failure: cascade
                    break
        if j >= K:
            succ += 1
        score_sum += j / K
        time_sum += t
    return succ / n_ep, score_sum / n_ep, time_sum / n_ep

configs = [
    ("no verifier (baseline)", dict(use_verifier=False)),
    ("verifier se=.60 fa=.15", dict(use_verifier=True, se=0.60, fa=0.15)),
    ("verifier se=.85 fa=.05", dict(use_verifier=True, se=0.85, fa=0.05)),
    ("verifier se=.95 fa=.02", dict(use_verifier=True, se=0.95, fa=0.02)),
]
for p in (0.75, 0.85, 0.95):
    print(f"\n  p_per_milestone_attempt = {p:.2f} (K=6)")
    print(f"  {'config':<28s} {'success':>8s} {'step_frac':>10s} {'mean_t(s)':>10s}")
    for name, kw in configs:
        s, sc, tm = simulate(p=p, **kw)
        print(f"  {name:<28s} {s*100:7.1f}% {sc*100:9.1f}% {tm:9.1f}")

print("\n  Sensitivity: se=.85, p=.85; vary fa (false alarm) and K")
for K in (6, 8):
    for fa in (0.02, 0.05, 0.15, 0.30):
        s, sc, tm = simulate(K=K, p=0.85, se=0.85, fa=fa)
        print(f"  K={K} fa={fa:4.2f}: success={s*100:5.1f}% step={sc*100:5.1f}% time={tm:5.1f}s")

print("\n  Time-budget stress: K=8, p=.85, se=.85, fa=.05, vary t_exec")
for te in (10.0, 15.0, 20.0, 25.0):
    s, sc, tm = simulate(K=8, t_exec=te, t_rec=te, p=0.85, se=0.85, fa=0.05)
    print(f"  t_exec={te:4.0f}s: success={s*100:5.1f}% step={sc*100:5.1f}% time={tm:5.1f}s")

print("\n" + "=" * 72)
print("C. PER-EPISODE LATENCY BUDGET (30 Hz, 180 s = 5400 ticks)")
ticks = 5400
for chunk in (8, 16):
    reqs = ticks / chunk
    print(f"  chunk={chunk:>2d}: {reqs:5.1f} policy requests/episode")
    for extra_ms in (5, 10, 50, 100):
        overhead = reqs * extra_ms / 1000.0
        print(f"    extra {extra_ms:>3d} ms/request -> {overhead:5.1f} s/episode "
              f"({overhead/180*100:4.1f}% of 180 s)")
print("  => predicate heads must ride the shared trunk/keyframes, not a separate VLM per chunk.")
