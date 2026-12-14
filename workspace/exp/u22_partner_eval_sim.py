"""Toy: partner-type-aware interaction vs type-agnostic robustness, plus a
type-conditional real-machine certification check.

Pure stdlib. Illustrative parameters grounded in U21's design points
(pi_v=0.9, pi_r=0.7) and the 32-task metadata; NOT a benchmark result.
"""
import json, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
META = json.load(open(os.path.join(HERE, "uni_task_meta.json")))
random.seed(20261214)

# ---------- 1. Ground truth: human notes -> intervention type ----------
POS = ["向前", "向后", "向左", "向右", "向上", "向下", "移动", "挪动",
       "挪一下", "放回", "移到"]
REV = ["拔起", "拿走", "拧动回来", "翻开", "手动打开", "拉开", "拿下",
       "外壳盖移开", "把网线移开", "把插口移开", "把锁拿走"]

def cls(note):
    if not note:
        return "N"
    if any(k in note for k in REV):
        return "R"
    if any(k in note for k in POS):
        return "M"
    return "O"

tasks = {}
for slug, v in META.items():
    ws = [s["score"] for s in v["score_steps"]]
    tot = sum(ws)
    w = [x / tot for x in ws]
    g = v.get("generalization", {})
    tasks[slug] = {
        "w": w, "last_w": w[-1], "m": len(w),
        "h1": cls(g.get("human_1_note", "")),
        "h4": cls(g.get("human_4_note", "")),
    }

from collections import Counter
cnt_h1 = Counter(t["h1"] for t in tasks.values())
cnt_h4 = Counter(t["h4"] for t in tasks.values())

def prior(cnt):
    tot = cnt["M"] + cnt["R"]
    return {"M": cnt["M"] / tot, "R": cnt["R"] / tot} if tot else {"M": 1.0, "R": 0.0}

pri_h1, pri_h4 = prior(cnt_h1), prior(cnt_h4)
pri_pool = {k: (pri_h1[k] + pri_h4[k]) / 2 for k in ("M", "R")}

POST_CUES = ["之后", "完", "中途", "马上", "合上", "拉上", "叠", "拧开"]
def post_cue(note):
    return any(k in note for k in POST_CUES)
post_rate = {
    "h1": sum(post_cue(v.get("generalization", {}).get("human_1_note", ""))
              for v in META.values()) / len(META),
    "h4": sum(post_cue(v.get("generalization", {}).get("human_4_note", ""))
              for v in META.values()) / len(META),
}

# ---------- 2. Credit-retention model ----------
P_EVENT = 0.60      # probability a type-theta episode triggers its event
Q_LAST = 0.50       # reverser attacks the last (high-weight) step
SHIELD_S = 0.80     # shield removes 80% of reversal risk on shielded step
SHIELD_COST = 0.03  # fraction of episode score-time spent pre-emptive shield

def generic():
    return {"M": dict(d=0.90, pi_r=0.70, shield=0.0, shield_time=0.0),
            "R": dict(d=0.90, pi_r=0.70, shield=0.0, shield_time=0.0)}

def always_shield():
    return {"M": dict(d=0.90, pi_r=0.70, shield=SHIELD_S, shield_time=1.0),
            "R": dict(d=0.90, pi_r=0.70, shield=SHIELD_S, shield_time=1.0)}

def typed_oracle():
    return {"M": dict(d=0.97, pi_r=0.75, shield=0.0, shield_time=0.0),
            "R": dict(d=0.97, pi_r=0.75, shield=SHIELD_S, shield_time=1.0)}

def retention(pol, theta, last_w, mean_w):
    p = pol[theta]
    cost = SHIELD_COST * p["shield_time"]
    if theta == "M":
        # pre-emptive mover hits a random step; re-localisation rescues
        return 1.0 - P_EVENT * (1.0 - p["d"]) * mean_w - cost
    # R: post-completion reversal; shield only protects the last step
    rescue = 1.0 - p["d"] * p["pi_r"]
    target = (Q_LAST * last_w * (1.0 - p["shield"])
              + (1.0 - Q_LAST) * mean_w)
    return 1.0 - P_EVENT * rescue * target - cost

def score_policy(pol, theta, last_w, mean_w):
    return max(0.0, min(1.0, retention(pol, theta, last_w, mean_w)))

mean_last = sum(t["last_w"] for t in tasks.values()) / len(tasks)
mean_w = sum(sum(t["w"]) / t["m"] for t in tasks.values()) / len(tasks)

humans = {"H1": pri_h1, "H_pooled": pri_pool, "H4": pri_h4}
policies = {"generic": generic(), "always_shield": always_shield(),
            "typed_oracle": typed_oracle()}
policy_scores = {}
for pname, pol in policies.items():
    policy_scores[pname] = {}
    for hname, prior in humans.items():
        per_type = {th: score_policy(pol, th, mean_last, mean_w)
                    for th in ("M", "R")}
        mean = prior["M"] * per_type["M"] + prior["R"] * per_type["R"]
        policy_scores[pname][hname] = {
            "mean": round(mean, 4),
            "worst_type": round(min(per_type.values()), 4),
            "per_type": {k: round(v, 4) for k, v in per_type.items()},
        }

# typed with imperfect inference accuracy a: with prob a act typed, else generic
curve = []
for a in (0.50, 0.70, 0.85, 0.95, 1.00):
    per_type = {}
    for th in ("M", "R"):
        per_type[th] = a * score_policy(typed_oracle(), th, mean_last, mean_w) + \
                       (1 - a) * score_policy(generic(), th, mean_last, mean_w)
    for hname, prior in humans.items():
        mean = prior["M"] * per_type["M"] + prior["R"] * per_type["R"]
        curve.append({"accuracy": a, "human": hname,
                      "mean": round(mean, 4),
                      "worst_type": round(min(per_type.values()), 4)})

# ---------- 3. Shield vs re-entry crossover ----------
# shield net gain on last step: w*p_R*s*(1-d*pi_r)  vs cost c*(1-w)
def breakeven_shield(p_R, d, pi_r, s, c):
    K = p_R * s * (1.0 - d * pi_r)
    return c / (K + c) if (K + c) > 0 else 1.0

crossover = {f"cost_{c}": round(
    breakeven_shield(P_EVENT, 0.90, 0.70, SHIELD_S, c), 4)
    for c in (0.01, 0.03, 0.06)}

reentry_ret = 0.90 * 0.70
shield_ret = 1.0 - P_EVENT * (1.0 - SHIELD_S) * (1.0 - 0.90 * 0.70)
shield_vs_reentry = {
    "reentry_retention_at_last": round(reentry_ret, 4),
    "shield_retention_at_last": round(shield_ret, 4),
    "shield_wins": shield_ret > reentry_ret,
}

# ---------- 4. Certification: aggregate vs type-conditional ----------
def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * (p ** i) * ((1 - p) ** (n - i))
               for i in range(0, k + 1))

def cp_lower(k, n, alpha=0.05):
    if k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if 1.0 - binom_cdf(k - 1, n, mid) >= alpha:
            hi = mid
        else:
            lo = mid
    return lo

true_p = {"M": 0.28, "R": 0.10}
THRESH = 0.15
N_PER_TYPE = 30
TR = 20000
pass_agg = pass_type = pass_agg_fail_worst = 0
for _ in range(TR):
    kM = sum(1 for _ in range(N_PER_TYPE) if random.random() < true_p["M"])
    kR = sum(1 for _ in range(N_PER_TYPE) if random.random() < true_p["R"])
    lcb_agg = cp_lower(kM + kR, 2 * N_PER_TYPE)
    lcb_M = cp_lower(kM, N_PER_TYPE)
    lcb_R = cp_lower(kR, N_PER_TYPE)
    ok_agg = lcb_agg >= THRESH
    ok_type = (lcb_M >= THRESH) and (lcb_R >= THRESH)
    pass_agg += ok_agg
    pass_type += ok_type
    pass_agg_fail_worst += (ok_agg and not ok_type)

cert_n = {}
for eps in (0.10, 0.05):
    cert_n[f"eps{eps}"] = {}
    for delta in (0.10, 0.05):
        n_agg = math.ceil(2.0 / eps ** 2 * math.log(2.0 / delta))
        n_type = math.ceil(2.0 / eps ** 2 * math.log(2.0 * 2 / delta))
        cert_n[f"eps{eps}"][f"delta{delta}"] = {
            "n_agnostic": n_agg, "n_type_conditional": n_type}

out = {
    "note": "toy/illustrative only; NOT a benchmark result",
    "empirical": {
        "h1_type_counts": dict(cnt_h1),
        "h4_type_counts": dict(cnt_h4),
        "prior_h1": {k: round(v, 3) for k, v in pri_h1.items()},
        "prior_h4": {k: round(v, 3) for k, v in pri_h4.items()},
        "post_completion_cue_rate": {k: round(v, 3) for k, v in post_rate.items()},
        "mean_last_step_weight": round(mean_last, 4),
    },
    "params": {"p_event": P_EVENT, "q_last": Q_LAST,
               "shield_eff": SHIELD_S, "shield_cost": SHIELD_COST},
    "policy_scores": policy_scores,
    "personalization_curve": curve,
    "shield_breakeven_last_weight": crossover,
    "shield_vs_reentry": shield_vs_reentry,
    "certification_toy": {
        "true_p": true_p, "threshold": THRESH,
        "n_per_type": N_PER_TYPE, "trials": TR,
        "P_aggregate_passes": round(pass_agg / TR, 4),
        "P_type_conditional_passes": round(pass_type / TR, 4),
        "P_aggregate_passes_but_worst_type_fails":
            round(pass_agg_fail_worst / TR, 4),
        "union_bound_n": cert_n,
    },
}
print(json.dumps(out, indent=2, ensure_ascii=False))
open(os.path.join(HERE, "u22_partner_eval_results.json"), "w").write(
    json.dumps(out, indent=2, ensure_ascii=False))
