"""U58 SL-Curriculum synthetic mechanism check (NOT benchmark evidence).

Questions:
  Q1  Power: with 32 tasks x N episodes/arm, what success-rate delta is
      detectable (two-sided alpha=.05, power=.80)?
  Q2  Identifiability: for a 3-step rubric, can (P, S) identify per-stage
      conditional success probabilities?  Exhibit two distinct profiles with
      the same (P, S).
  Q3  Curriculum mechanism: under a toy stage-level learner with a
      success-dependent learning signal and forgetting, does success-band ZPD
      selection improve final macro success rate vs uniform / nominal order?
      Run two scenarios: official difficulty labels aligned vs misaligned with
      latent difficulty.

Data read: exp/r16_task_profile.json (32 tasks: rubric weights + difficulty
labels; source noted there as tasks_v2 info.json retrieved 2026-11-04).
We also flag that exp/r16_leaderboard_data.json per-task step_score is exactly
proportional to per-task success_rate per model (constant ratio, sd<1e-3),
hence it is reconstructed/synthetic and must NOT be used to infer stage success.
"""
import json, math, random, statistics as st

P = "/home/runner/work/xuen/xuen/workspace/exp/r16_task_profile.json"
OUT = "/home/runner/work/xuen/xuen/workspace/exp/u58_sl_curriculum_sim_results.json"


def power_table(probs=(0.25, 0.30), Ns=(5, 10, 20, 50, 100)):
    rows = []
    for p in probs:
        for N in Ns:
            M = 32 * N
            se_single = math.sqrt(p * (1 - p) / M)
            se_diff = math.sqrt(2 * p * (1 - p) / M)
            mde = 2.802 * se_diff  # z_{.975}+z_{.80}
            rows.append(dict(p=p, N=N, total_per_arm=M,
                             se_single_pp=round(se_single * 100, 2),
                             se_diff_pp=round(se_diff * 100, 2),
                             mde80_pp=round(mde * 100, 2)))
    return rows


def identifiability_example():
    # 3-step rubric [30,30,40]; find two distinct conditional profiles (c1,c2,c3)
    # with identical P=c1*c2*c3 and S=30*q1+30*q2+40*q3, q_k=prod_{j<=k} c_j.
    w = [30, 30, 40]
    Ptar, Star = 0.25, 35.0
    sols = []
    # fix c2 and solve c1 from S: q3=P; q2=P/c3? easier: q2=c1*c2=q2, q3=P
    # S = 30*c1 + 30*c1*c2 + 40*P  => c1 = (S-40*P)/(30*(1+c2))
    # c3 = P/(c1*c2)
    for c2 in [0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
        c1 = (Star - 40 * Ptar) / (30 * (1 + c2))
        if c1 <= 0 or c1 > 1:
            continue
        c3 = Ptar / (c1 * c2)
        if 0 < c3 <= 1:
            sols.append(dict(c1=round(c1, 4), c2=c2, c3=round(c3, 4),
                             P=round(c1 * c2 * c3, 4),
                             S=round(30 * c1 + 30 * c1 * c2 + 40 * Ptar, 4)))
    return sols


def make_tasks():
    prof = json.load(open(P))["tasks"]
    tasks = []
    for tid, v in sorted(prof.items()):
        tasks.append(dict(tid=tid, name=v["name"], K=len(v["w"]),
                          w=v["w"], diff=v["diff"]))
    return tasks


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


def logit(p):
    return math.log(p / (1.0 - p))


def run_scenario(aligned=True, seed=20261217, budget=2000, lr=0.30,
                 decay=0.001, replay=0.15, block=100):
    rng = random.Random(seed)
    tasks = make_tasks()
    # Latent stage difficulty offsets. If aligned, 'Hard' tasks get lower z.
    diff_off = {"Easy": 0.45, "Medium": 0.0, "Hard": -0.45}
    stages = []  # (task_idx, k)
    z = {}
    for ti, t in enumerate(tasks):
        off = diff_off[t["diff"]] if aligned else rng.gauss(0.0, 0.45)
        for k in range(t["K"]):
            # slight stage-position trend toward later stages harder
            z[(ti, k)] = logit(0.60) + off + rng.gauss(0.0, 0.20) - 0.05 * k
            stages.append((ti, k))

    def success_probs():
        c = {key: sigmoid(val) for key, val in z.items()}
        succ, scores = [], []
        for ti, t in enumerate(tasks):
            q = 1.0
            score = 0.0
            for k in range(t["K"]):
                q *= c[(ti, k)]
                score += t["w"][k] * q
            succ.append(q)
            scores.append(score)
        return c, succ, scores

    def eval_metrics():
        _, succ, scores = success_probs()
        return sum(succ) / len(succ), sum(scores) / len(scores)

    def update(key, mult=1.0):
        ti, k = key
        c = sigmoid(z[key])
        # success-dependent learning progress signal: peaks around c=0.5
        signal = 4.0 * c * (1.0 - c)
        z[key] += lr * mult * signal

    def run(mode):
        # reset latent state
        rng2 = random.Random(seed)
        for ti, t in enumerate(tasks):
            off = diff_off[t["diff"]] if aligned else rng2.gauss(0.0, 0.45)
            for k in range(t["K"]):
                z[(ti, k)] = logit(0.60) + off + rng2.gauss(0.0, 0.20) - 0.05 * k
        # nominal ordering: weight tasks by difficulty blocks (Easy first etc.)
        diff_rank = {"Easy": 0, "Medium": 1, "Hard": 2}
        # precompute blocks for nominal
        order = sorted(range(32), key=lambda i: (diff_rank[tasks[i]["diff"]], tasks[i]["K"]))
        init_s, init_sc = eval_metrics()
        stage_keys = list(z.keys())
        for step in range(budget):
            # forgetting
            if decay > 0:
                for key in stage_keys:
                    z[key] *= (1.0 - decay)
            if mode == "uniform":
                key = rng2.choice(stage_keys)
            elif mode == "nominal":
                # spend first 1/3 budget on Easy tasks, next 1/3 Medium, last Hard,
                # with 15% replay of uniform random
                prog = step / budget
                if prog < 1 / 3:
                    pool = [key for key in stage_keys if diff_rank[tasks[key[0]]["diff"]] == 0]
                elif prog < 2 / 3:
                    pool = [key for key in stage_keys if diff_rank[tasks[key[0]]["diff"]] == 1]
                else:
                    pool = [key for key in stage_keys if diff_rank[tasks[key[0]]["diff"]] == 2]
                key = rng2.choice(stage_keys) if rng2.random() < replay else rng2.choice(pool)
            elif mode in ("zpd", "zpd_replay"):
                # recompute sampling distribution every block steps
                if step % block == 0:
                    c = {key: sigmoid(val) for key, val in z.items()}
                    weights = []
                    for key in stage_keys:
                        pp = c[key]
                        # ZPD score; ProCuRL with p* = 1 reduces to p(1-p)
                        wgt = pp * (1.0 - pp) + 1e-3
                        weights.append(wgt)
                    tot = sum(weights)
                    cdf = []
                    acc = 0.0
                    for key, wgt in zip(stage_keys, weights):
                        acc += wgt / tot
                        cdf.append((acc, key))
                u = rng2.random()
                key = cdf[-1][1]
                for acc2, kk in cdf:
                    if u <= acc2:
                        key = kk
                        break
                if mode == "zpd_replay" and rng2.random() < replay:
                    key = rng2.choice(stage_keys)
            update(key)
        final_s, final_sc = eval_metrics()
        return dict(init_success=round(init_s, 4), final_success=round(final_s, 4),
                    final_step_score=round(final_sc, 2),
                    gain_pp=round((final_s - init_s) * 100, 2))

    res = {m: run(m) for m in ("uniform", "nominal", "zpd", "zpd_replay")}
    return res



def severity_band_check(budget=1000, lr=0.002, beta=4.0, seeds=5):
    """One-stage toy: latent z improves by lr*4*c*(1-c); severity s shifts
    logit by -beta*s. Compare fixed easy/hard/random severity vs adaptive
    band controller s=clip(z/beta,0,1) that targets predicted c=0.5.
    Evaluate on uniform severities s~U(0,1)."""
    def sig(x):
        return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))
    def run(mode, seed):
        rng = random.Random(seed)
        z = 0.9
        for _ in range(budget):
            if mode == "easy":
                sev = 0.0
            elif mode == "hard":
                sev = 1.0
            elif mode == "random":
                sev = rng.random()
            else:
                sev = max(0.0, min(1.0, z / beta))
            c = sig(z - beta * sev)
            z += lr * 4.0 * c * (1.0 - c)
        return sum(sig(z - beta * rng.random()) for _ in range(2000)) / 2000.0
    return {m: round(st.mean(run(m, 20261217 + i) for i in range(seeds)), 4)
            for m in ("easy", "hard", "random", "band")}


def main():
    rows = power_table()
    ident = identifiability_example()
    scen = {}
    for aligned in (True, False):
        # average over 5 seeds
        agg = {}
        for seed in range(5):
            r = run_scenario(aligned=aligned, seed=20261217 + seed)
            for m, d in r.items():
                agg.setdefault(m, []).append(d["final_success"])
        avg = {m: round(st.mean(v), 4) for m, v in agg.items()}
        scen["aligned" if aligned else "misaligned"] = avg
    out = dict(power=rows, identifiability_3step=ident, scenarios=scen,
               severity_band_check=severity_band_check(),
               note="synthetic mechanism check only; not benchmark evidence")
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
