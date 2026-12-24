#!/usr/bin/env python3
"""SRUA (SimRealUniBot-Arena) offline synthetic experiment.

Model-only simulation: NOT real Isaac Sim / Unitree robot data. It tests whether
paired sim-real fidelity calibration and a real-anchor requirement prevent
sim-exploiter promotion and reduce sim-to-real rank reversal compared with
sim-only and small-real-only promotion at equal real-evaluation budget.
"""
import json, math, random
from statistics import mean

random.seed(20261224)
M = 24                 # candidate LECs
TASKS = 32
AXES = 5               # UniBot-style generalization axes
HIDDEN_SEV = [0.0, -0.02, -0.04, -0.10, -0.12]  # logit offsets by axis
N_TOP = 5
N_REAL_PER_POLICY = 4  # equal real-eval budget for RealOnly and SRUA (balanced axes)
REAL_COST = 10.0
SIM_COST = 0.01

def sigmoid(x):
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)

def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0]*len(v)
        # average ties
        i = 0
        while i < len(v):
            j = i
            while j+1 < len(v) and v[order[j+1]] == v[order[i]]:
                j += 1
            avg = (i+j)/2.0 + 1.0
            for k in range(i, j+1):
                r[order[k]] = avg
            i = j+1
        return r
    rx, ry = rank(xs), rank(ys)
    mx, my = mean(rx), mean(ry)
    num = sum((a-mx)*(b-my) for a,b in zip(rx,ry))
    den = math.sqrt(sum((a-mx)**2 for a in rx)*sum((b-my)**2 for b in ry))
    return 0.0 if den == 0 else num/den

def theil_sen(xs, ys):
    """Robust slope/intercept; prevents sim-exploiters from tilting calibration."""
    slopes = []
    n = len(xs)
    for i in range(n):
        for j in range(i+1, n):
            dx = xs[j] - xs[i]
            if abs(dx) > 1e-6:
                slopes.append((ys[j]-ys[i])/dx)
    if not slopes:
        return mean(ys), 0.0
    slopes.sort()
    b = slopes[len(slopes)//2]
    a = sorted(y - b*x for x,y in zip(xs,ys))[len(xs)//2]
    return a, b

def real_only(real_pair):
    """Real-anchor-only ranking using the same real evaluations."""
    return sorted(range(M), key=lambda i: mean(real_pair[i]), reverse=True)[:N_TOP]

def sim_only(sim_score):
    return sorted(range(M), key=lambda i: sim_score[i], reverse=True)[:N_TOP]

def sruta(real_pair, sim_anchor, fidelity_metrics, threshold_rho=0.55, threshold_mae=0.08):
    """Fidelity-gated calibrated sim + real anchor; fail closed to real-only."""
    xs = [sim_anchor[i] for i in range(M)]
    ys = [mean(real_pair[i]) for i in range(M)]
    rho = spearman(xs, ys)
    a, b = theil_sen(xs, ys)
    mae = mean(abs(y - (a + b*x)) for x,y in zip(xs,ys))
    gate_ok = rho >= threshold_rho and mae <= threshold_mae
    if not gate_ok:
        ranking = real_only(real_pair)
        return ranking, {"gate": False, "rho": rho, "mae": mae}
    scores = []
    for i in range(M):
        cal = a + b*sim_anchor[i]
        anchor = mean(real_pair[i])
        resid = anchor - cal                    # negative = sim overclaim
        if -resid > 0.10:                       # suspect sim exploiter
            s = 0.5*cal + 0.5*anchor - 0.7*(-resid - 0.10)
        elif resid > 0.10:                      # suspect sim underclaim/sleeper
            s = cal + 0.3*(resid - 0.10)
        else:                                   # calibrated sim dominates (low variance)
            s = 0.75*cal + 0.25*anchor
        scores.append(s)
    ranking = sorted(range(M), key=lambda i: scores[i], reverse=True)[:N_TOP]
    return ranking, {"gate": True, "rho": rho, "mae": mae}

runs = 500
agg = {k: [] for k in ["sim_top_success", "real_top_success", "sruta_top_success",
                        "sim_false_promo", "real_false_promo", "sruta_false_promo",
                        "sim_regret", "real_regret", "sruta_regret",
                        "sim_gate_escape", "real_gate_escape", "sruta_gate_escape",
                        "rho", "mae", "sruta_gate_pass",
                        "sim_exploiter_rate", "real_exploiter_rate", "sruta_exploiter_rate",
                        "sruta_top_pass", "real_top_pass"]}
for run in range(runs):
    task_eff = [random.gauss(0, 0.03) for _ in range(TASKS)]
    mu_real = []
    sim_bias = []
    for i in range(M):
        kind = "normal"
        if i < 3:
            kind = "exploiter"
        elif i < 5:
            kind = "sleeper"
        if kind == "exploiter":
            mu = min(max(random.gauss(0.13, 0.03), 0.03), 0.30)
            bias = random.gauss(0.22, 0.03)
        elif kind == "sleeper":
            mu = min(max(random.gauss(0.40, 0.04), 0.22), 0.60)
            bias = random.gauss(-0.11, 0.03)
        else:
            mu = min(max(random.gauss(0.30, 0.12), 0.05), 0.65)
            bias = random.gauss(-0.01, 0.04)
        mu_real.append(mu)
        sim_bias.append(bias)

    # true hidden real performance across tasks x axes
    true_cell = [[0.0]*AXES for _ in range(M)]
    for i in range(M):
        logit_mu = math.log(mu_real[i]/(1-mu_real[i]))
        for t in range(TASKS):
            for ax in range(AXES):
                p = sigmoid(logit_mu + task_eff[t] + HIDDEN_SEV[ax] + random.gauss(0, 0.02))
                true_cell[i][ax] += p / TASKS
    true_hidden = [mean(true_cell[i]) for i in range(M)]

    # simulator mean over all cells: correlated + bias + noise
    sim_score = []
    for i in range(M):
        sim_mean = sum(true_cell[i])/AXES + sim_bias[i] + random.gauss(0, 0.010)
        sim_score.append(max(0.0, min(1.0, sim_mean)))

    # paired real anchor: 2 cells/policy, rotated axes so the portfolio covers
    # all five UniBot-style generalization axes; equal budget, same for both methods.
    real_pair = []
    for i in range(M):
        vals = []
        axes = [i % AXES, (i + 1) % AXES, (i + 2) % AXES, (i + 3) % AXES]
        for ax in axes:
            t = random.randrange(TASKS)
            vals.append(max(0.0, min(1.0, true_cell[i][ax] + random.gauss(0, 0.12))))
        real_pair.append(vals)

    true_order = sorted(range(M), key=lambda i: true_hidden[i], reverse=True)
    true_top = [true_hidden[i] for i in true_order[:N_TOP]]
    true_top_mean = mean(true_top)

    r_sim = sim_only(sim_score)
    r_real = real_only(real_pair)
    r_sru, fmet = sruta(real_pair, sim_score, None)
    agg["sruta_gate_pass"].append(1.0 if fmet["gate"] else 0.0)
    agg["rho"].append(fmet["rho"])
    agg["mae"].append(fmet["mae"])

    for tag, ranking in (("sim", r_sim), ("real", r_real), ("sruta", r_sru)):
        succ = mean(true_hidden[i] for i in ranking)
        agg[f"{tag}_top_success"].append(succ)
        agg[f"{tag}_regret"].append(true_top_mean - succ)
        agg[f"{tag}_false_promo"].append(mean(1.0 if true_hidden[i] < 0.18 else 0.0 for i in ranking))
        agg[f"{tag}_exploiter_rate"].append(1.0 if any(i < 3 for i in ranking) else 0.0)
        # gate escape: sim-only has no real anchor; real/sruta have anchor for promoted
        agg[f"{tag}_gate_escape"].append(1.0 if tag == "sim" else 0.0)
        if fmet["gate"] and tag in ("sruta", "real"):
            agg[f"{tag}_top_pass"].append(succ)

summary = {k: round(mean(v), 4) for k,v in agg.items()}
summary["runs"] = runs
summary["M"] = M
summary["real_evals_per_method"] = M*N_REAL_PER_POLICY
summary["sim_evals"] = M*TASKS*AXES
summary["cost_sim_only"] = round(M*TASKS*AXES*SIM_COST, 2)
summary["cost_with_real_anchor"] = round(M*TASKS*AXES*SIM_COST + M*N_REAL_PER_POLICY*REAL_COST, 2)

with open("/home/runner/work/xuen/xuen/workspace/exp/srua_results.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)
print(json.dumps(summary, indent=2, ensure_ascii=False))
