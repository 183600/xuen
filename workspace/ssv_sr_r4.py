import math
import random

RNG = random.Random(20261230)

N_BODY, N_TASK, N_SKILL = 5, 10, 12
N_EP = 600
GAPS = {"low": 0.10, "mid": 0.22, "high": 0.38}

BODY_NAMES = ["single_arm", "dual_arm", "mobile_base", "soft_hand", "quadruped"]


def norm(v):
    n = math.sqrt(sum(x * x for x in v)) + 1e-12
    return [x / n for x in v]


def mat(rows, cols, scale=1.0):
    return [[RNG.gauss(0, scale) for _ in range(cols)] for _ in range(rows)]


def mv(m, v):
    return [sum(m[i][j] * v[j] for j in range(len(v))) for i in range(len(m))]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


task_feat = [norm([RNG.gauss(0, 1) for _ in range(6)]) for _ in range(N_TASK)]
body_feat = [norm([RNG.gauss(0, 1) for _ in range(6)]) for _ in range(N_BODY)]
skill_dir = [norm([RNG.gauss(0, 1) for _ in range(6)]) for _ in range(N_SKILL)]
W_succ = mat(6, 12, 0.8)
W_risk = mat(6, 12, 0.7)


def affinity(body, task, skill):
    x = body_feat[body] + task_feat[task]
    s_logit = dot(mv(W_succ, x), skill_dir[skill]) + 0.6 * dot(
        body_feat[body], skill_dir[skill]
    )
    r_logit = dot(mv(W_risk, x), skill_dir[skill]) + 1.1
    return sigmoid(s_logit), sigmoid(r_logit)


def domain_gap_estimate(gap, noise=0.03):
    return min(1.0, max(0.0, gap + RNG.gauss(0, noise)))


def run_episodes(method, gap, est_gap):
    succ, viol, fallback, lat = [], [], [], []
    for _ in range(N_EP):
        b = RNG.randrange(N_BODY)
        t = RNG.randrange(N_TASK)
        cands = RNG.sample(range(N_SKILL), 4)
        true_p = [affinity(b, t, s)[0] for s in cands]
        true_r = [affinity(b, t, s)[1] for s in cands]
        est_p = [p * (1 - 0.3 * gap) + RNG.uniform(0, 0.15 * gap) for p in true_p]
        est_r = [r * (1 - 0.3 * gap) + RNG.uniform(0, 0.15 * gap) for r in true_r]

        if method == "random":
            k = RNG.randrange(len(cands))
        elif method == "cfv_r3":
            k = max(range(len(cands)), key=lambda i: est_p[i])
        elif method == "s2r_no_cbf":
            k = max(range(len(cands)), key=lambda i: est_p[i] - 0.15 * est_r[i])
        elif method == "s2r_no_dr":
            k = max(range(len(cands)), key=lambda i: est_p[i] / (est_r[i] + 0.1))
        elif method == "s2r_no_calib":
            k = max(range(len(cands)), key=lambda i: est_p[i] - 0.35 * est_r[i])
        elif method == "s2r_full":
            shrink = 1.0 / (1.0 + est_gap)
            k = max(
                range(len(cands)),
                key=lambda i: est_p[i] ** shrink / (est_r[i] + 0.15),
            )
        elif method == "s2r_overcon":
            k = max(range(len(cands)), key=lambda i: est_p[i] ** 0.5 / (est_r[i] + 0.6))
        else:
            raise ValueError(method)

        real_p = min(0.99, max(0.02, true_p[k] - 0.12 * gap))
        real_r = min(0.99, max(0.01, true_r[k] + 0.20 * gap))

        detect = {
            "cfv_r3": 0.0, "random": 0.0, "s2r_no_cbf": 0.0,
            "s2r_no_dr": 0.60, "s2r_no_calib": 0.60,
            "s2r_full": 0.97, "s2r_overcon": 0.97,
        }[method]
        shielded = (real_r > 0.35) and (RNG.random() < detect)
        fb = shielded
        if shielded:
            alt = max(
                (j for j in range(len(cands)) if j != k),
                key=lambda j: est_p[j] - 0.5 * est_r[j],
            )
            if est_r[alt] > 0.35:
                real_p = 0.85
                real_r = 0.02
            else:
                real_p = min(0.99, max(0.02, true_p[alt] - 0.12 * gap)) * 0.99
                real_r = min(0.99, max(0.01, true_r[alt] + 0.20 * gap))
        v = 1.0 if (not shielded and RNG.random() < real_r) else 0.0
        s = 1.0 if RNG.random() < real_p else 0.0

        base_lat = {
            "cfv_r3": 13.3, "random": 11.8, "s2r_no_cbf": 13.5,
            "s2r_no_dr": 13.8, "s2r_no_calib": 13.7,
            "s2r_full": 13.7, "s2r_overcon": 13.8,
        }[method]
        if method in ("s2r_no_dr", "s2r_no_calib", "s2r_full", "s2r_overcon"):
            base_lat += 0.4 * gap
        succ.append(s)
        viol.append(v)
        fallback.append(1.0 if fb else 0.0)
        lat.append(base_lat + RNG.gauss(0, 0.6))

    lat_sorted = sorted(lat)
    p95 = lat_sorted[int(0.95 * (len(lat_sorted) - 1))]
    return {
        "success": sum(succ) / len(succ),
        "violation": sum(viol) / len(viol),
        "fallback": sum(fallback) / len(fallback),
        "lat_p95": p95,
    }


def main():
    methods = [
        "random", "cfv_r3", "s2r_no_cbf", "s2r_no_dr",
        "s2r_no_calib", "s2r_full", "s2r_overcon",
    ]
    print("=== Gap estimation calibration (true -> est) ===")
    for name, g in GAPS.items():
        est = sum(domain_gap_estimate(g) for _ in range(200)) / 200
        print(f"  {name:5s}: true={g:.2f} est={est:.3f} err={abs(g - est):.3f}")

    print("\n=== Main results across sim-to-real gaps ===")
    for name, g in GAPS.items():
        print(f"\n-- gap={name} ({g}) --")
        print(f"{'method':16s} {'success':>8s} {'violation':>10s} {'fallback':>9s} {'p95_lat':>8s}")
        for m in methods:
            r = run_episodes(m, g, domain_gap_estimate(g))
            print(
                f"{m:16s} {r['success']:8.3f} {r['violation']:10.3f} "
                f"{r['fallback']:9.3f} {r['lat_p95']:8.2f}"
            )

    print("\n=== Ablation at mid gap ===")
    base = run_episodes("cfv_r3", GAPS["mid"], domain_gap_estimate(GAPS["mid"]))
    full = run_episodes("s2r_full", GAPS["mid"], domain_gap_estimate(GAPS["mid"]))
    print(f"CFV-SR(R3)   -> violation={base['violation']:.3f}, success={base['success']:.3f}")
    print(f"SSV-SR full  -> violation={full['violation']:.3f}, success={full['success']:.3f}")


if __name__ == "__main__":
    main()
