#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.5 CARE-Stack mechanism sanity checks (synthetic, not real-robot results).

Outputs descriptive statistics from the local 2026-12-30 UniBot snapshots plus
explicit toy models for:
  1) leaderboard / step-score / duration headroom,
  2) action-chunk stopping-distance scale,
  3) safe-shield trade-off (success vs safe-success vs false interventions),
  4) fixed-penalty vs CMDP budget allocation,
  5) best-of-N proxy/clean reward hacking,
  6) rare safety-event statistical power.
"""
from __future__ import annotations

import json
import math
import random
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path("/tmp/opencode/round4_care_stats.out")
SEED = 20261230


def mde_pp(p: float, n: int, rho: float = 0.0, alpha: float = 0.05,
           power: float = 0.80) -> float:
    za = 1.959963984540054
    zb = 0.8416212335729143 if power == 0.80 else 1.2815515655446004
    se = math.sqrt(max(0.0, 2.0 * p * (1.0 - p) * (1.0 - rho) / n))
    return (za + zb) * se * 100.0


def n_two_prop(p1: float, p2: float, alpha: float = 0.05,
               power: float = 0.80) -> int:
    """Approximate n per arm for two-sided two-proportion test."""
    za = 1.959963984540054
    zb = 0.8416212335729143 if power == 0.80 else 1.2815515655446004
    pbar = (p1 + p2) / 2.0
    num = (za * math.sqrt(2.0 * pbar * (1.0 - pbar))
           + zb * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))) ** 2
    return math.ceil(num / ((p1 - p2) ** 2))


def wilson(k: int, n: int, z: float = 1.959963984540054):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return max(0.0, center - half), min(1.0, center + half)


def load(name: str):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def main():
    random.seed(SEED)
    lines = []

    def emit(s=""):
        lines.append(s)

    lb = load("unibot_leaderboard_2026-12-30.json")
    pose = load("unibot_pose_sample_summary_2026-12-30.json")
    models = lb["models"]
    tasks = lb["tasks"]
    cells = []
    for m in models:
        for tm in m["task_metrics"]:
            cells.append((m["model_name"], tm["task"], tm["success_rate"],
                          tm["avg_duration_sec"], tm["step_score"]))
    succ = [c[2] for c in cells]
    dur = [c[3] for c in cells]
    step = [c[4] for c in cells]
    emit("== 1. Official leaderboard headroom ==")
    emit(f"cells={len(cells)} models={len(models)} tasks={len(tasks)}")
    emit(f"success mean={st.mean(succ):.2f}% min={min(succ):.2f}% "
         f"max={max(succ):.2f}%; <20%={sum(x < 20 for x in succ)/len(succ)*100:.1f}% "
         f"<30%={sum(x < 30 for x in succ)/len(succ)*100:.1f}%")
    emit(f"duration mean={st.mean(dur):.2f}s min={min(dur):.2f}s "
         f"max={max(dur):.2f}s; >180s={sum(x > 180 for x in dur)/len(dur)*100:.1f}%")
    # OLS step ~ a + b*success
    mx, my = st.mean(succ), st.mean(step)
    cov = sum((x - mx) * (y - my) for x, y in zip(succ, step))
    var = sum((x - mx) ** 2 for x in succ)
    b = cov / var
    a = my - b * mx
    pred = [a + b * x for x in succ]
    ss_res = sum((y - p) ** 2 for y, p in zip(step, pred))
    ss_tot = sum((y - my) ** 2 for y in step)
    r2 = 1.0 - ss_res / ss_tot
    emit(f"step_score = {a:.3f} + {b:.4f} * success_pct, R2={r2:.4f}")
    emit("task mean/spread (top 8 by mean+spread; pilot candidates):")
    by_task = {t: [] for t in tasks}
    for m in models:
        for tm in m["task_metrics"]:
            by_task[tm["task"]].append(tm["success_rate"])
    means = {t: st.mean(v) for t, v in by_task.items()}
    spreads = {t: max(v) - min(v) for t, v in by_task.items()}
    for t in sorted(tasks, key=lambda x: means[x] + spreads[x],
                    reverse=True)[:8]:
        emit(f"  {t}: mean={means[t]:.1f}% spread={spreads[t]:.1f}pp")
    emit("lowest-mean tasks (high headroom):")
    for t in sorted(tasks, key=lambda x: means[x])[:8]:
        emit(f"  {t}: mean={means[t]:.1f}% spread={spreads[t]:.1f}pp")

    emit("\n== 2. Stopping-distance / chunk-latency scale ==")
    agg = pose["aggregate"]
    vq = agg["speed_quantiles"]
    emit(f"EE speed quantiles [5,25,50,75,95]={[round(x, 3) for x in vq]} "
         f"max={agg['speed_max']:.3f} m/s")
    for name, v in [("P50", vq[2]), ("P75", vq[3]), ("P95", vq[4]),
                    ("max", agg["speed_max"])]:
        emit(f"  v={name}({v:.3f} m/s): per-33ms={v*1/30*1000:.1f}mm "
             f"per-chunk(16*33ms)={v*16/30*1000:.1f}mm "
             f"per-0.5s={v*0.5*1000:.1f}mm")
    emit(f"frames static<0.02={agg['static_frac_lt_0.02']*100:.1f}% "
         f"slow<0.05={agg['slow_frac_lt_0.05']*100:.1f}% "
         f"fast>0.2={agg['fast_frac_gt_0.2']*100:.1f}%")

    emit("\n== 3. Safe-shield trade-off (toy arithmetic) ==")
    # p_clean: task success absent hazard; q: hazard prevalence; p_h: success
    # in hazard without reaction; se: hazard detection; sp: no false alarm;
    # r: success after a correct safe stop/resume; c_fp: fractional success loss
    # under a false intervention.
    p_clean = 0.30
    p_h = 0.0
    se, sp, r, c_fp = 0.90, 0.95, 0.70, 0.20
    emit("model: p_clean=0.30, p_h=0.0, se=0.90, sp=0.95, r=0.70, c_fp=0.20")
    emit("q     raw_no  raw_sh  Δraw(pp)  safe_no  safe_sh  Δsafe(pp)  fp_cost(pp)")
    for q in (0.05, 0.10, 0.20, 0.30):
        raw_no = (1 - q) * p_clean + q * p_h
        raw_sh = ((1 - q) * (p_clean - (1 - sp) * c_fp * p_clean)
                  + q * (se * r * p_clean + (1 - se) * p_h))
        safe_no = (1 - q) * p_clean
        safe_sh = ((1 - q) * (p_clean - (1 - sp) * c_fp * p_clean)
                   + q * se * r * p_clean)
        fp_cost = (1 - q) * (1 - sp) * c_fp * p_clean * 100
        emit(f"{q:.2f}  {raw_no*100:5.2f}  {raw_sh*100:5.2f}  "
             f"{(raw_sh-raw_no)*100:+6.2f}    {safe_no*100:5.2f}  "
             f"{safe_sh*100:5.2f}  {(safe_sh-safe_no)*100:+7.2f}   {fp_cost:5.2f}")
    # break-even false-alarm rate: (1-sp)* <= q*se*(r*p_clean - p_h)/((1-q)*c_fp*p_clean)
    emit("break-even false-alarm rate (1-sp*) for raw success non-inferiority:")
    for q in (0.05, 0.10, 0.20, 0.30):
        num = q * se * (r * p_clean - p_h)
        den = (1 - q) * c_fp * p_clean
        be = min(1.0, max(0.0, num / den)) if den > 0 else 1.0
        emit(f"  q={q:.2f}: 1-sp <= {be:.3f} (sp >= {1-be:.3f})")
    emit("If resumed success r=0.3 (poor rejoin) same q=0.20: "
         f"Δraw={(0.20*(se*0.3*p_clean - 0.0) - 0.80*(1-sp)*c_fp*p_clean)*100:+.2f}pp; "
         "stop without rejoin can erase the raw-success gain.")

    emit("\n== 4. Fixed penalty vs CMDP budget (2-action analytic toy) ==")
    # safe action: success 0.25, cost 0; risky action: success 0.40, cost 1
    ps, pr, cost = 0.25, 0.40, 1.0
    emit("safe=(succ=0.25,cost=0); risky=(succ=0.40,cost=1); "
         "CMDP optimal mixes risky fraction f*=budget/cost")
    for d in (0.00, 0.05, 0.10, 0.20, 0.50, 1.00):
        f = min(1.0, d / cost)
        emit(f"  budget={d:.2f}: f_risky={f:.2f} -> expected success="
             f"{ps + f*(pr-ps):.3f} (fixed scalar penalty only selects endpoints "
             f"unless tuned to this budget)")
    emit("=> safety costs as CMDP budgets; fixed reward penalty either violates "
         "budget or over-freezes; Lagrangian dual adapts to budget.")
    emit("PBRS check: R'(s,a,s')=R(s,a)+γΦ(s')-Φ(s) => "
         "V'^π(s)=V^π(s)-Φ(s) for any π; optimal policy unchanged if Φ exact.")

    emit("\n== 5. Best-of-N reward hacking (toy verifier) ==")
    # Candidate: task success q in {0,1} w.p. p=0.3; hack feature h~Beta(2,3);
    # proxy q_hat = q + b*h + noise; clean = q - c*h.
    # Selection by argmax proxy (verifier); softmax = temperature damping.
    p = 0.30
    b, c, sigma = 1.2, 0.5, 0.15

    def boN(N, trials=4000, mode="max", tau=0.20):
        P, C, H, Q = [], [], [], []
        for _ in range(trials):
            cands = []
            for _ in range(N):
                q = 1.0 if random.random() < p else 0.0
                h = random.betavariate(2, 3)
                proxy = q + b * h + random.gauss(0, sigma)
                clean = q - c * h
                cands.append((proxy, clean, h, q))
            if mode == "max":
                sel = max(cands, key=lambda x: x[0])
                P.append(sel[0]); C.append(sel[1]); H.append(sel[2]); Q.append(sel[3])
            else:
                m = max(x[0] for x in cands)
                ws = [math.exp((x[0] - m) / tau) for x in cands]
                Z = sum(ws)
                P.append(sum(w * x[0] for w, x in zip(ws, cands)) / Z)
                C.append(sum(w * x[1] for w, x in zip(ws, cands)) / Z)
                H.append(sum(w * x[2] for w, x in zip(ws, cands)) / Z)
                Q.append(sum(w * x[3] for w, x in zip(ws, cands)) / Z)
        return st.mean(P), st.mean(C), st.mean(H), st.mean(Q)

    emit("model: q~Bernoulli(0.30), h~Beta(2,3), proxy=q+1.2h+ε(σ=.15), "
         "clean=q-0.5h")
    emit(" N   max: proxy  clean   h      softmax(τ=.2): proxy  clean   h")
    for N in (1, 5, 10, 20, 50, 100):
        pm, cm, hm, _ = boN(N, mode="max")
        ps2, cs2, hs2, _ = boN(N, mode="soft")
        emit(f"{N:3d}       {pm:5.3f}  {cm:5.3f}  {hm:5.3f}          "
             f"{ps2:5.3f}  {cs2:5.3f}  {hs2:5.3f}")
    emit("=> proxy can rise monotonically while clean falls at large N; "
         "cap N / softmax / calibrated verifier + proxy-clean gap monitor.")

    emit("\n== 6. Rare safety-event power / certification ==")
    emit("Wilson 95% CI for observed k/n safety violations:")
    for n in (10, 100, 320, 1000):
        for rate in (0.0, 0.05, 0.10, 0.20):
            k = int(round(rate * n))
            lo, hi = wilson(k, n)
            emit(f"  n={n:4d} k={k:3d} (rate={k/n*100:5.1f}%) -> "
                 f"[{lo*100:5.1f}, {hi*100:5.1f}]%")
    emit("zero-event one-sided 95% upper bound 1-0.05^(1/n):")
    for n in (10, 30, 100, 320, 1000):
        emit(f"  n={n:4d}: {100*(1-0.05**(1/n)):.2f}%")
    emit("n/arm to detect 50% relative reduction (two-sided α=.05, power=.80):")
    for p1 in (0.05, 0.10, 0.20, 0.30):
        n = n_two_prop(p1, p1 * 0.5)
        emit(f"  baseline p={p1:.2f} -> p2={p1*0.5:.2f}: n≈{n}/arm "
             f"({math.ceil(n/32)} per task if spread over 32 tasks)")
    emit("paired MDE on safe-success p=0.25 (episodes/arm):")
    for n in (10, 30, 100, 320):
        row = " ".join(f"ρ={rho:.1f}:{mde_pp(0.25, n, rho):.1f}pp"
                       for rho in (0.0, 0.4, 0.7))
        emit(f"  n={n:3d}: {row}")
    emit("paired MDE on success p=0.30 (episodes/arm):")
    for n in (10, 30, 100, 320):
        row = " ".join(f"ρ={rho:.1f}:{mde_pp(0.30, n, rho):.1f}pp"
                       for rho in (0.0, 0.4, 0.7))
        emit(f"  n={n:3d}: {row}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
