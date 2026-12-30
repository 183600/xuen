import math

CAMERAS = 4
BYTES_PER_PIXEL = 3

RESOLUTIONS = {
    "480x640": (480, 640),
    "240x320": (240, 320),
    "224x224": (224, 224),
    "128x128": (128, 128),
}

print("== observation payload (4 cameras, uint8, uncompressed) ==")
for name, (h, w) in RESOLUTIONS.items():
    one_cam = h * w * BYTES_PER_PIXEL
    obs = one_cam * CAMERAS
    mb = obs / 1e6
    mib = obs / (1024**2)
    t100 = obs * 8 / (100e6) * 1000
    t1000 = obs * 8 / (1000e6) * 1000
    print(f"{name:>8}: {obs:>9,d} B/obs  {mb:6.2f} MB  {mib:6.2f} MiB  "
          f"@30Hz={mb*30:7.2f} MB/s  @100Mbps={t100:6.1f} ms  "
          f"@1Gbps={t1000:5.1f} ms")

print("\n== chunk/latency feasibility (d = ceil(L/dt), need H >= d + 1 for no-stall) ==")
latencies = [
    ("pi0.5 60Hz P50 9.64ms", 9.64),
    ("pi0.5 RTC 76ms", 76.0),
    ("pi0.5 RTC 97ms", 97.0),
    ("REMAC total 122ms", 122.0),
    ("VLA-HIL RTX5090 177ms", 177.0),
    ("VLALagBench 240ms", 240.0),
    ("VLA-HIL Orin NX 858ms", 858.0),
    ("TabTabTab ~1000ms", 1000.0),
]
for dt_ms in [50.0, 33.333, 20.0, 16.667]:
    print(f"\n-- dt={dt_ms:.3f} ms ({1000/dt_ms:.1f} Hz) --")
    print(f"{'latency':<28} {'L(ms)':>8} {'d':>4} {'H=8':>6} {'H=16':>6} {'H=32':>6} {'H=50':>6}")
    for name, L in latencies:
        d = math.ceil(L / dt_ms)
        cells = []
        for H in (8, 16, 32, 50):
            cells.append(f"{'ok' if H >= d + 1 else 'STALL':>6}")
        print(f"{name:<28} {L:8.2f} {d:4d} " + " ".join(cells))

print("\n== validation: VLALagBench Isaac Sim setup ==")
dt = 40.0
H, K, L = 14, 20, 240.0
d = math.ceil(L / dt)
print(f"dt={dt}ms, H={H}, K={K}, L={L}ms -> d={d}, K=H+d={H+d}, feasible={K >= H + d}")

print("\n== validation: pi0.5 60Hz paper setup ==")
dt = 1000 / 60
L = 9.64
d = math.ceil(L / dt)
print(f"dt={dt:.3f}ms, L={L}ms -> d={d} tick; observed committed prefix 1-2 steps")

print("\n== render vs control observation age ==")
for step_hz in (30, 50, 100):
    for render_fps in (30, 60):
        max_age_ms = 1000.0 / render_fps
        mean_age_ms = max_age_ms / 2
        steps_per_frame = step_hz / render_fps
        print(f"step_hz={step_hz:>3}, render_fps={render_fps:>2}: "
              f"mean_age={mean_age_ms:5.1f}ms max_age={max_age_ms:5.1f}ms "
              f"steps_per_new_frame={steps_per_frame:.2f}")
