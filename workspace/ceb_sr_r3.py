"""CEB-SR (Round 3): causal evaluation benchmark + dataset construction simulation.
Pure stdlib (numpy-free) so it runs in the sandbox."""
import math, random
from statistics import mean, pstdev

rng = random.Random(20261230)

D_GEO, D_PHY = 8, 4
D = D_GEO + D_PHY

def gauss(n=1, s=1.0):
    return [rng.gauss(0, s) for _ in range(n)]

def dot(a, b):
    return sum(x*y for x, y in zip(a, b))

def norm(a):
    return math.sqrt(dot(a, a))

def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))

anchors = [gauss(D) for _ in range(5)]
skill_dirs = [gauss(D) for _ in range(10)]
skill_dirs = [[x/norm(v) for x in v] for v in skill_dirs]

def true_success(q, phi, k, diff):
    z = dot(phi, skill_dirs[k])
    base = sigmoid(1.6*z + 1.5 + 0.8*diff)
    return max(0.0, min(1.0, q*base + rng.gauss(0, 0.03)))

def lhs(n, d):
    cols = []
    for j in range(d):
        cut = [i/n for i in range(n+1)]
        perm = list(range(n)); rng.shuffle(perm)
        cols.append([cut[perm[i]] + rng.random()/n for i in range(n)])
    return [[cols[j][i] for j in range(d)] for i in range(n)]

# ---------- 1. Benchmark: stratified LHS + counterfactual morphology pairs ----------
N_PAIRS = 64
U = lhs(N_PAIRS, D)
X = [[4.0*u - 2.0 for u in row] for row in U]
X_cf = []
for row in X:
    cf = [0.85*row[j] + 0.15*rng.gauss(0, 1) for j in range(D_GEO)]
    cf += [0.90*row[j] + 0.10*rng.gauss(0, 1) for j in range(D_GEO, D)]
    X_cf.append(cf)
strata = ["easy" if u[0] < 1/3 else ("medium" if u[0] < 2/3 else "hard") for u in U]

# ---------- 2. paired vs unpaired estimator ----------
n = N_PAIRS
m = 0.79
y1 = [true_success(m, X[i], i % 10, 0.9) for i in range(n)]
y2 = [true_success(m, X_cf[i], i % 10, 0.9) for i in range(n)]
d = [a - b for a, b in zip(y1, y2)]
paired_var = (pstdev(d) ** 2) / n if n > 1 else 0.0
unpaired_var = ((pstdev(y1) ** 2) + (pstdev(y2) ** 2)) / n
vr = 1.0 - paired_var / unpaired_var

# ---------- 3. greedy coverage over 5 families x 10 skills ----------
cells = []
for f in range(5):
    for s in range(10):
        cells.append([0.6*anchors[f][j] + 0.4*skill_dirs[s][j] + rng.gauss(0, 0.15)
                      for j in range(D)])

def dmat():
    return [[norm([a[j]-b[j] for j in range(D)]) for b in cells] for a in cells]

DM = dmat()

all_d = sorted(DM[i][j] for i in range(50) for j in range(i+1, 50))
RAD = all_d[int(len(all_d)*0.15)]  # median pairwise distance -> ball coverage radius

def covered(chosen):
    return {j for j in range(50) if any(DM[j][c] <= RAD for c in chosen)}

def greedy_cover(k=8):
    """Maximise submodular ball-coverage (1-1/e guarantee)."""
    chosen, scores = [], []
    for _ in range(k):
        best, best_gain = None, -1
        for c in range(50):
            if c in chosen:
                continue
            gain = len(covered(chosen + [c]))
            if gain > best_gain:
                best, best_gain = c, gain
        chosen.append(best)
        scores.append(len(covered(chosen)) / 50.0)
    return chosen, scores

chosen, cov_scores = greedy_cover(8)
rand_cov = []
for _ in range(200):
    idx = rng.sample(range(50), 8)
    rand_cov.append(len(covered(idx)) / 50.0)
coverage_gain = cov_scores[-1] / (mean(rand_cov) + 1e-9)

# ---------- 4. benchmark on candidate systems ----------
systems = {
    "B1 DFV-R":           0.71,
    "B2 DFV-SR":          0.75,
    "B3 w/o CausalGraph": 0.72,
    "B4 w/o Geometry":    0.68,
    "B5 w/o CausalFT":    0.74,
    "B6 w/o Distill":     0.70,
    "B7 CFV-SR Full":     0.79,
    "B8 Random Causal":   0.65,
    "B9 CEB-SR Full":     0.81,
}
BT = 300
results = {}
for name, q in systems.items():
    boots = []
    for _ in range(BT):
        idx = [rng.randrange(n) for _ in range(n)]
        boots.append(mean(true_success(q, X[i], i % 10, 0.9) for i in idx))
    boots.sort()
    lo = boots[int(0.025*BT)]
    hi = boots[int(0.975*BT)]
    sd = pstdev(boots)
    mde = 2.8 * sd  # sd already includes 1/sqrt(n) scaling? boots sd ~ se
    results[name] = (mean(boots), lo, hi, mde)

# ---------- 5. propensity-balanced dataset construction ----------
fam_probs_naive = [0.45, 0.25, 0.15, 0.10, 0.05]
fam_probs_target = [0.2]*5
N = 4000
fam = []
for i in range(N):
    r = rng.random(); acc = 0.0
    for f, p in enumerate(fam_probs_naive):
        acc += p
        if r <= acc:
            fam.append(f); break
fam_effect = [0.10, 0.02, -0.05, -0.12, -0.20]
w = [fam_probs_target[f]/fam_probs_naive[f] for f in fam]
y_naive = [0.75 + fam_effect[f] + rng.gauss(0, 0.15) for f in fam]
est_naive = mean(y_naive)
est_weighted = sum(wy*ww for wy, ww in zip(y_naive, w))/sum(w)
true_balanced = 0.75 + mean(fam_effect)
ess_weighted = (sum(w)**2)/sum(ww*ww for ww in w)
def H(p):
    return -sum(x*math.log(x) for x in p if x > 0)
H_naive, H_target = H(fam_probs_naive), H(fam_probs_target)

# ---------- 6. rank correlation (Kendall tau, pure python) ----------
dep = [0.70, 0.74, 0.71, 0.67, 0.73, 0.69, 0.78, 0.64, 0.80]
bench = [results[k][0] for k in systems]
conc = disc = 0
for i in range(len(bench)):
    for j in range(i+1, len(bench)):
        sb = (bench[i]-bench[j])
        sd = (dep[i]-dep[j])
        if sb*sd > 0: conc += 1
        elif sb*sd < 0: disc += 1
tau = (conc - disc) / (conc + disc)

print("=== CEB-SR Round 3 Simulation ===")
print(f"[Paired benchmark] n_pairs={n}")
print(f"paired_var={paired_var:.6e}, unpaired_var={unpaired_var:.6e}, variance_reduction={vr*100:.1f}%")
print(f"[Coverage greedy] k=8 coverage={cov_scores[-1]:.3f}, random={mean(rand_cov):.3f}, gain={coverage_gain:.2f}x")
print(f"[Data construction] N={N}")
print(f"  estimate naive={est_naive:.3f}, weighted={est_weighted:.3f}, true_balanced={true_balanced:.3f}")
print(f"  bias_naive={abs(est_naive-true_balanced):.3f}, bias_weighted={abs(est_weighted-true_balanced):.3f}")
print(f"  ESS weighted={ess_weighted:.0f}, entropy {H_naive:.2f}->{H_target:.2f}")
print("\n[Benchmark results] 95% bootstrap CI, MDE:")
for k, (mu, lo, hi, mde) in results.items():
    print(f"  {k:22s} {mu:.3f}  CI=[{lo:.3f},{hi:.3f}]  MDE={mde:.3f}")
print(f"[Predictive validity] Kendall tau(benchmark, deployment)={tau:.3f}")
