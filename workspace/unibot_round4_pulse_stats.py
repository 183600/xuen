#!/usr/bin/env python3
"""Round 4 (v1.5) PULSE sanity calculations: conformal calibration budget + net-success trade-off."""
import math


def n_min(alpha: float) -> int:
    # split-conformal one-sided: need ceil((n+1)(1-alpha)) <= n  <=> n >= (1-alpha)/alpha
    return math.ceil((1.0 - alpha) / alpha)


print("== conformal calibration minimum nominal episodes per stratum (one-sided) ==")
for a in (0.1, 0.05, 0.025, 0.01):
    print(f"alpha={a:.3f} -> n_min={n_min(a)}")

print("\n== nominal rollouts if per-task calibration only ==")
for tasks in (3, 32):
    for a in (0.1, 0.05):
        print(f"tasks={tasks}, alpha={a:.3f}: {tasks * n_min(a)} nominal rollouts")

print("\n== expected net success gain: (1-p)*q*r - p*f*l ==")
# p baseline success, q failure-detection recall, r recovery success after correct alarm,
# f false-intervention rate on successful episodes, l success lost per false intervention.
p = 0.30
print("p=%.2f, l=0.50 (conservative: half of false interventions still succeed)" % p)
print("q,r / f=0.05 f=0.10 f=0.20")
for q, r in ((0.5, 0.2), (0.5, 0.3), (0.7, 0.3), (0.7, 0.4), (0.8, 0.4)):
    row = []
    for f in (0.05, 0.10, 0.20):
        gain = (1 - p) * q * r - p * f * 0.5
        row.append(f"{100 * gain:+.2f}pp")
    print(f"q={q:.1f}, r={r:.1f}: " + "  ".join(row))

print("\n== what q*r must be to beat existing MDE (paired ~5.4pp) ==")
mde = 0.054
for f in (0.0, 0.05, 0.10):
    need_qr = (mde + p * f * 0.5) / (1 - p)
    print(f"f={f:.2f}: need q*r >= {need_qr:.3f} ({100 * need_qr:.1f}%)")

print("\n== detection lead time / chunk budget ==")
# TabTabTab baseline: policy serves 16 steps, ~0.5s per scheduling cycle at 30Hz
chunk_steps = 16
fps = 30.0
print(f"chunk={chunk_steps} steps @ {fps:.0f}Hz = {1000 * chunk_steps / fps:.1f} ms; "
      "monitor must fit inside the ~0.5 s scheduling cycle or run at chunk boundary.")
