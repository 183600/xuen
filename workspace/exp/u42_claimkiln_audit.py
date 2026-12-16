#!/usr/bin/env python3
"""U42 ClaimKiln audit: baseline headroom, scoring collinearity, measurement
floor, and a transparent pruning table for the accumulated innovation list.

All numbers are derived from frozen local artifacts whose provenance is recorded
in the JSON.  Ordinal claim decisions are judgments, not empirical measurements.
"""
import json
import math
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "u42_claimkiln_audit_results.json")

LB = json.load(open(os.path.join(HERE, "r16_leaderboard_data.json"), encoding="utf-8"))
TASKS = json.load(open(os.path.join(HERE, "tasks_v2_all.json"), encoding="utf-8"))
FW = json.load(open(os.path.join(HERE, "u42_fleetweave_sim_results.json"), encoding="utf-8"))

MODELS = LB["models"]
TASK_NAMES = LB["tasks"]
S = {m["model_name"]: {x["task"]: x["success_rate"] for x in m["task_metrics"]} for m in MODELS}
P = {m["model_name"]: {x["task"]: x["step_score"] for x in m["task_metrics"]} for m in MODELS}
BEST = max(MODELS, key=lambda m: m["avg_success_rate"])["model_name"]
BEST_STEP = max(MODELS, key=lambda m: m["avg_step_score"])["model_name"]

# cell regression step ~ success
xs, ys = [], []
for m in MODELS:
    for x in m["task_metrics"]:
        xs.append(x["success_rate"])
        ys.append(x["step_score"])
mx, my = statistics.mean(xs), statistics.mean(ys)
slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
inter = my - slope * mx
ss_res = sum((y - (inter + slope * x)) ** 2 for x, y in zip(xs, ys))
ss_tot = sum((y - my) ** 2 for y in ys)
r2 = 1 - ss_res / ss_tot
rmse = math.sqrt(ss_res / len(xs))

fail_credit = []
for m in MODELS:
    for x in m["task_metrics"]:
        s = x["success_rate"] / 100.0
        st = x["step_score"] / 100.0
        if s < 1.0:
            fail_credit.append((st - s) / (1.0 - s))
fail_credit.sort()

oracle_succ = statistics.mean(max(S[m][t] for m in S) for t in TASK_NAMES)
oracle_step = statistics.mean(max(P[m][t] for m in P) for t in TASK_NAMES)
mean_succ = statistics.mean(S[m][t] for m in S for t in TASK_NAMES)
mean_step = statistics.mean(P[m][t] for m in P for t in TASK_NAMES)
best_succ = max(m["avg_success_rate"] for m in MODELS)
best_step = max(m["avg_step_score"] for m in MODELS)

winners = {m: 0 for m in S}
per_task_best = []
for t in TASK_NAMES:
    vals = {m: S[m][t] for m in S}
    mxv = max(vals.values())
    for m, v in vals.items():
        if abs(v - mxv) < 1e-9:
            winners[m] += 1
    per_task_best.append({"task": t, "best_model": max(vals, key=vals.get),
                          "best_success": round(mxv, 2),
                          "spread": round(mxv - min(vals.values()), 2)})

# score pattern stats from task JSON
from collections import Counter
patterns = Counter(tuple(s["score"] for s in v["score_steps"]) for v in TASKS.values())
gen_fields = Counter()
for v in TASKS.values():
    g = v.get("generalization") or {}
    for k in ("human_1_note", "human_4_note", "unseen_object_3"):
        if g.get(k):
            gen_fields[k] += 1

# aggregate binomial 95% half-width assuming 32 tasks x E episodes per task, p=0.25
def ci_half_width(e, p=0.25, n_tasks=32):
    return 1.96 * math.sqrt(p * (1 - p) / (n_tasks * e)) * 100.0

noise = {f"E{e}": round(ci_half_width(e), 3) for e in (5, 10, 20, 50)}

# fleet summary highlights (staggered)
fw_rows = [r for r in FW["rows"] if r["pattern"] == "staggered"]
def pick(n, topo, deg=None):
    for r in fw_rows:
        if r["n_ports"] == n and r["topology"] == topo and (deg is None or r["degrade"] == deg):
            return r
    return None

fleet_highlights = {}
for n in (4, 8):
    fleet_highlights[f"N={n}"] = {
        "independent": pick(n, "independent"),
        "single_shared": pick(n, "shared_fifo"),
        "fleet_edf_deg": pick(n, "fleet_edf_deg"),
    }

# ordinal claim selection (transparent judgment; not measured evidence)
CLAIMS = [
    # id, name, role, evidence_level, expected_headline_effect, cost, risk, decision
    ("C18", "FleetWeave", "flagship", "E1_synthetic+E2_public_contract", "prevent N-port tail collapse", "medium", "medium", "KEEP_FLAGSHIP"),
    ("C13", "ProtoChain P0", "flagship", "E0_contract", "clears deployment risk", "low", "low", "KEEP_FLAGSHIP"),
    ("C15", "RewardForge progress head", "enabler", "E1_local_fit", "progress signal; not orthogonal score", "medium", "medium", "KEEP_ENABLER"),
    ("C16", "KinemoGuard", "flagship", "E1_metadata+geometry", "veto infeasible actions; mis-kill risk", "medium", "medium", "KEEP_FLAGSHIP"),
    ("C14", "IntentFace", "conditional", "E2_script_library", "guard/recover under human scripts", "medium", "high", "CONDITIONAL"),
    ("C17", "PostureReach", "conditional", "E1_metadata_only", "pivot semantics unresolved", "medium", "high", "CONDITIONAL"),
    ("C18", "FleetCalm", "enabler", "E0_design", "fleet health consensus; SLO visibility", "low", "medium", "KEEP_ENABLER"),
    ("C19", "ClaimKiln", "governance", "E2_audit", "prevents portfolio bloat; MDE gate", "low", "low", "KEEP_GOVERNANCE"),
    ("C15-T2", "step-score farming", "retired", "E2_leaderboard_fit", "near-collinear with success", "low", "high", "RETIRE"),
    ("C10-script", "unnumbered script assumptions", "retired", "E2_metadata", "human_k is not stage-ordered", "low", "medium", "RETIRE"),
]

payload = {
    "probe": "U42 ClaimKiln audit",
    "date": "2026-12-16",
    "provenance": {
        "leaderboard": "unibot.unitree.com/leaderboard_data.json verified 2026-12-16 via webfetch; identical model-level numbers to workspace r16_leaderboard_data.json",
        "html_ui": "leaderboard.html/runs.html still Coming Soon on 2026-12-16",
        "tasks": "workspace/exp/tasks_v2_all.json (32 task freeze)",
        "fleet": "workspace/exp/u42_fleetweave_sim_results.json (synthetic)",
        "note": "All stats arithmetic on frozen artifacts; claim decisions are ordinal judgments.",
    },
    "baseline": {
        "best_single_model": BEST,
        "best_single_success_pct": best_succ,
        "best_single_step_score": best_step,
        "best_step_model": BEST_STEP,
        "matrix_mean_success_pct": round(mean_succ, 3),
        "matrix_mean_step_score": round(mean_step, 3),
        "oracle_task_routing_success_pct": round(oracle_succ, 3),
        "oracle_task_routing_step_score": round(oracle_step, 3),
        "oracle_gain_vs_best_single_success_pp": round(oracle_succ - best_succ, 3),
        "oracle_gain_vs_best_single_step_pts": round(oracle_step - best_step, 3),
    },
    "scoring_fit": {
        "formula": "step_pct = inter + slope * success_pct",
        "intercept": round(inter, 4),
        "slope": round(slope, 4),
        "r2": round(r2, 5),
        "rmse_pts": round(rmse, 3),
        "implied_failure_credit_pct": {
            "mean": round(100 * statistics.mean(fail_credit), 2),
            "median": round(100 * statistics.median(fail_credit), 2),
            "p10": round(100 * fail_credit[int(0.10 * len(fail_credit))], 2),
            "p90": round(100 * fail_credit[int(0.90 * len(fail_credit))], 2),
        },
    },
    "task_metadata": {
        "n_tasks": len(TASKS),
        "score_patterns": {"/".join(map(str, k)): v for k, v in patterns.items()},
        "generalization_present": dict(gen_fields),
    },
    "multi_model_headroom": {
        "task_winner_counts": winners,
        "n_tasks_best_is_best_single_model": sum(1 for x in per_task_best if x["best_model"] == BEST),
        "task_spread_mean_pp": round(statistics.mean(x["spread"] for x in per_task_best), 3),
        "task_spread_p90_pp": round(sorted(x["spread"] for x in per_task_best)[int(0.9 * len(per_task_best))], 3),
        "note": "Oracle routing is a ceiling over other teams' public profiles, not an available submission asset.",
    },
    "measurement_floor": {
        "assumption": "32 tasks x E episodes/task; binomial p=0.25; 95% normal half-width in pp",
        "half_width_pp": noise,
    },
    "fleet_sim_highlights": fleet_highlights,
    "claim_portfolio_ordinal": [
        {"id": c[0], "name": c[1], "role": c[2], "evidence": c[3],
         "expected_effect": c[4], "cost": c[5], "risk": c[6], "decision": c[7]}
        for c in CLAIMS
    ],
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)
print(json.dumps(payload, ensure_ascii=False, indent=2))
