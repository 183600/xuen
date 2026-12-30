from math import sqrt

Z_ALPHA = 1.959963984540054
Z_BETA = 0.8416212335729143


def mde_paired(p, rho, n):
    return (Z_ALPHA + Z_BETA) * sqrt(2 * p * (1 - p) * (1 - rho) / n)


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return p, max(0.0, centre - half), min(1.0, centre + half)


print("= paired binary MDE (percentage points), power 80%, alpha .05 =")
print("p      n     rho=0.0 rho=0.3 rho=0.5 rho=0.7")
for p in (0.25, 0.30, 0.35):
    for n in (10, 20, 50, 100, 200):
        vals = [100 * mde_paired(p, rho, n) for rho in (0.0, 0.3, 0.5, 0.7)]
        print(f"{p:.2f}  {n:4d}  " + "  ".join(f"{v:6.2f}" for v in vals))

print("\n= mask-audit pass-rate Wilson 95% CIs =")
print("n=50:", [tuple(round(x, 3) for x in wilson(int(round(50 * p)), 50)) for p in (0.5, 0.7, 0.8)])
print("n=200:", [tuple(round(x, 3) for x in wilson(int(round(200 * p)), 200)) for p in (0.5, 0.7, 0.8)])

print("\n= LIBERO-RIG pooled success deltas 0.932 -> 0.767 -> 0.509 =")
for label, v in (("mid", 0.767), ("high", 0.509)):
    print(label, f"abs_drop_pp={100*(0.932-v):.1f}", f"relative_drop_pct={100*(0.932-v)/0.932:.1f}")

print("\n= NICO calibration deltas =")
print(f"overall: 16.7 -> 57.6 (+{57.6-16.7:.1f}pp, x{57.6/16.7:.2f})")
print(f"inside NN area: 10.0 -> 96.7 (+{96.7-10.0:.1f}pp, x{96.7/10.0:.2f})")
print(f"inside-vs-overall gap for M3: {96.7-57.6:.1f}pp")

print("\n= offline mask pilot resource math =")
seconds_per_image = (0.05, 0.1, 0.2)
for name, tasks in (("pilot_3_tasks", 3), ("all_32_tasks", 32)):
    for keyframes in (8, 16, 32):
        episodes = tasks * 1000
        views = 4
        images = episodes * keyframes * views
        hours = [images * s / 3600 for s in seconds_per_image]
        print(f"{name} keyframes/ep={keyframes:2d} images={images:9d} "
              f"gpu_h={[round(h, 1) for h in hours]}")

print("\n= tracking/frame math at 30fps =")
avg_dur = 44.38
for views in (1, 4):
    print(f"views={views}: frames_per_44s_episode={int(avg_dur*30)*views}")
print(f"169h total single-view frames={int(169*3600*30):,}; four-view={int(169*3600*30*4):,}")
