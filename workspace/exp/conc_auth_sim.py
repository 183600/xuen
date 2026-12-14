import numpy as np, json
rng = np.random.default_rng(20261214)

# ================= A. anytime concurrent certificate race =================
N = 200000
r0, rfloor, rmax, tau, nmax = 0.55, 0.10, 0.42, 1.8, 4
t0 = 42.0

def race(k):
    d = rng.lognormal(0.0, 0.45, (N, k))
    t_iter = t0 * (1.0 + 0.11 * (k - 1))
    lat = np.full(N, np.nan)
    used = np.zeros(N, dtype=int)
    for n in range(1, nmax + 1):
        r = rfloor + (r0 - rfloor) * d * np.exp(-n / tau)
        newly = (r <= rmax).any(axis=1) & np.isnan(lat)
        lat[newly] = n * t_iter
        used[newly] = n
    miss = np.isnan(lat)
    lat = np.where(miss, (nmax + 1) * t_iter, lat)
    return lat, 100 * miss.mean(), used

A = {}
for k in (1, 2, 4, 8):
    A[f"k{k}"] = race(k)

def statsA(lat, miss, used):
    return {"p50_ms": round(float(np.percentile(lat, 50)), 2),
            "p99_ms": round(float(np.percentile(lat, 99)), 2),
            "mean_ms": round(float(lat.mean()), 2),
            "miss_%": round(float(miss), 2),
            "mean_iters": round(float(used.mean()), 2)}
resA = {k: statsA(*v) for k, v in A.items()}

# ================= B. shared control: hard switch vs CBF authority =================
T, dt, xmin, gamma = 1000, 0.05, 0.25, 2.0
steps = int(T / dt)
episodes = 200

def run(mode):
    violations = 0; coll_steps = 0; jerks = []; alphas = []; first_coll = 0
    for ep in range(episodes):
        x = rng.uniform(1.0, 1.7)
        prev_u = 0.0; alpha = 0.0; human_active = False; collided = False
        for t in range(steps):
            uA = 0.5 + 0.8 * max(x - xmin, 0.0)
            if human_active:
                if rng.random() < 0.05:
                    human_active = False
            else:
                if rng.random() < 0.003:
                    human_active = True
            uH = rng.normal(-0.9, 0.3) if human_active else uA
            if mode == "hard":
                a_des = 1.0 if human_active else 0.0
            else:
                denom = uH - uA
                if abs(denom) < 1e-9:
                    a_des = 1.0 if human_active else 0.0
                else:
                    bound = (-gamma * x - uA) / denom
                    a_des = min(1.0, max(0.0, bound))
                alpha = alpha + np.clip(a_des - alpha, -0.20, 0.20)
                a_des = alpha
            u = a_des * uH + (1 - a_des) * uA
            if mode != "hard":
                u = max(u, -gamma * x)
            x += u * dt
            jerks.append(abs(u - prev_u)); prev_u = u; alphas.append(a_des)
            if x <= 0.0:
                coll_steps += 1
                if not collided:
                    violations += 1; collided = True
                x = 0.0; prev_u = 0.0
            x = min(x, 3.0)
    return {"collision_episodes": int(violations),
            "collision_steps": int(coll_steps),
            "mean_alpha": round(float(np.mean(alphas)), 3),
            "p99_ctrl_jump": round(float(np.percentile(jerks, 99)), 3),
            "mean_ctrl_jump": round(float(np.mean(jerks)), 4)}

resB = {"hard_switch": run("hard"), "cbf_authority": run("auth")}
print(json.dumps({"A": resA, "B": resB}, indent=2, ensure_ascii=False))
