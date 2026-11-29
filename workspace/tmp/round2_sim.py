#!/usr/bin/env python3
"""Round-2 deterministic simulations for the UniBot intent/online-learning note.

Pure stdlib. All numbers reported in the artifact come from this file.
Run: python3 round2_sim.py
"""
import math
import random

random.seed(20261128)

# ---------------------------------------------------------------- task table
# (id, slug, difficulty, steps, h4_intent, h1_intent, undone_node_index_from_0)
TASKS = [
    ("T01", "hang_the_cup", "Easy", 2, "DISPLACE", None, None),
    ("T02", "fruit_basket_collection", "Easy", 2, "DISPLACE", None, None),
    ("T03", "pack_the_doll", "Easy", 2, "DISPLACE", None, None),
    ("T04", "sort_fruit", "Easy", 3, "DISPLACE", None, None),
    ("T05", "disconnect_ethernet", "Hard", 2, "OCCUPY", None, None),
    ("T06", "color_arrangement", "Easy", 3, "DISPLACE", None, None),
    ("T07", "place_photo_frames", "Medium", 3, "DISPLACE", None, None),
    ("T08", "organize_bookshelf", "Easy", 2, "DISPLACE", None, None),
    ("T09", "toolbox_storage", "Hard", 4, "DISPLACE", None, None),
    ("T10", "plug_charger", "Hard", 3, "UNDO", None, 2),
    ("T11", "pick_out_battery", "Medium", 3, "DISPLACE", None, None),
    ("T12", "unlock", "Hard", 3, "REMOVE", None, 2),
    ("T13", "organize_test_cube", "Easy", 3, "DISPLACE", None, None),
    ("T14", "open_pill_bottle", "Hard", 2, "DISPLACE", "UNDO", 0),
    ("T15", "organize_tools", "Medium", 4, "DISPLACE", None, None),
    ("T16", "fold_towel", "Hard", 5, "UNDO", None, 4),
    ("T17", "organize_stationery", "Easy", 5, "UNDO", None, 4),
    ("T18", "pack_bag", "Medium", 4, "DISPLACE", None, None),
    ("T19", "zip_up", "Medium", 2, "UNDO", None, 1),
    ("T20", "paper_cup_stacking", "Easy", 3, "DISPLACE", None, None),
    ("T21", "clear_plates", "Easy", 3, "DISPLACE", None, None),
    ("T22", "spell_robot", "Medium", 4, "DISPLACE", None, None),
    ("T23", "store_racket", "Medium", 2, "DISPLACE", None, None),
    ("T24", "sort_food_conveyor", "Medium", 2, "RESET", None, 1),
    ("T25", "stack_cups", "Easy", 3, "DISPLACE", None, None),
    ("T26", "plug_in_ethernet", "Medium", 3, "DISPLACE", None, None),
    ("T27", "stack_bowls_three", "Easy", 3, "UNDO", None, 2),
    ("T28", "store_earphones", "Hard", 4, "DISPLACE", None, None),
    ("T29", "pack_iphone", "Hard", 3, "REMOVE", None, 2),
    ("T30", "remove_pinned_note", "Medium", 2, "DISPLACE", None, None),
    ("T31", "pencil_case", "Medium", 3, None, None, None),
    ("T32", "syring_water", "Medium", 2, None, None, None),
]

WEIGHTS = {2: [50, 50], 3: [30, 30, 40], 4: [25, 25, 25, 25], 5: [20] * 5}


def static_stats():
    n_nodes = sum(t[3] for t in TASKS)
    total_w = 0.0
    first_w = 0.0
    last_w = 0.0
    mid_w = 0.0
    mid_n = 0
    for t in TASKS:
        w = WEIGHTS[t[3]]
        total_w += sum(w)
        first_w += w[0]
        last_w += w[-1]
        mid_w += sum(w[1:-1])
        mid_n += max(0, len(w) - 2)
    n = len(TASKS)
    prefix = []
    for k in range(1, 6):
        s = 0.0
        for t in TASKS:
            w = WEIGHTS[t[3]]
            s += sum(w[:k])
        prefix.append(s / n)
    return {
        "tasks": n,
        "nodes": n_nodes,
        "mean_node_w": total_w / n_nodes,
        "first_w": first_w / n,
        "last_w": last_w / n,
        "mid_w": mid_w / mid_n,
        "prefix": prefix,
    }


def intent_stats():
    from collections import Counter
    c = Counter()
    for t in TASKS:
        if t[4]:
            c[t[4]] += 1
        if t[5]:
            c[t[5]] += 1
    return c


def intent_gain(recall, fpr, c_false=4.0):
    """Expected per-task score gain of intent attribution vs. 'treat all as noise'.

    True non-DISPLACE intent: save w[affected] with prob recall[class].
    DISPLACE task: pay c_false with prob fpr.
    h1-only UNDO (T14) counted as a non-DISPLACE intent as well.
    """
    gain = 0.0
    n = len(TASKS)
    detail = []
    for t in TASKS:
        w = WEIGHTS[t[3]]
        cls = t[4] if (t[4] and t[4] != "DISPLACE") else t[5]
        if cls:
            idx = t[6] if t[6] is not None else len(w) - 1
            g = recall[cls] * w[idx]
            gain += g
            detail.append((t[0], cls, w[idx], g))
        else:
            gain -= fpr * c_false
    return gain / n, detail


# ------------------------------------------------------- ACI-style FPR control
def _quantile(xs, p):
    if not xs:
        return 0.5
    ys = sorted(xs)
    i = min(len(ys) - 1, max(0, int(math.floor(p * (len(ys) - 1)))))
    return ys[i]


def aci_fpr_control(T=300, alpha_star=0.10, gamma=0.02, delay=20, seed=7):
    """Online FPR control with delayed labels.

    The negative-score distribution shifts 0.20 -> 0.55 -> 0.30 (unseen objects
    start to look 'complete'), while the positive mean stays 0.85.  The fixed
    threshold is calibrated once on the first 50 negative scores.  ACI keeps a
    delayed buffer of verified negatives and adapts alpha_t online.
    """
    rnd = random.Random(seed)
    neg_mu = [0.20] * 100 + [0.55] * 100 + [0.30] * 100
    ys, ss = [], []
    for t in range(T):
        y = 1 if rnd.random() < 0.5 else 0
        mu = 0.85 if y else neg_mu[t]
        s = max(0.0, min(1.0, rnd.gauss(mu, 0.12)))
        ys.append(y)
        ss.append(s)
    # fixed threshold: 90% quantile of the first 50 negative scores
    cal_neg = [ss[t] for t in range(50) if ys[t] == 0]
    fixed_tau = _quantile(cal_neg, 1 - alpha_star)
    # ACI state
    alpha = alpha_star
    neg_buf = []            # delayed verified-negative scores
    err_flag = [0] * T      # whether ACI accepted a negative at time t
    pred_flag = [0] * T
    fixed_pred = [1 if ss[t] > fixed_tau else 0 for t in range(T)]
    aci_curve, fixed_curve = [], []
    for t in range(T):
        q = _quantile(neg_buf, 1 - alpha) if len(neg_buf) >= 10 else fixed_tau
        pred = 1 if ss[t] > q else 0
        pred_flag[t] = pred
        # delayed label arrival
        j = t - delay
        if j >= 0:
            if ys[j] == 0:
                neg_buf.append(ss[j])
                if len(neg_buf) > 200:
                    neg_buf.pop(0)
                err_flag[j] = 1 if pred_flag[j] else 0
            alpha = min(0.5, max(0.001, alpha + gamma * (alpha_star - err_flag[j])))
        if (t + 1) % 50 == 0:
            def fpr(flags, a, b):
                neg = [i for i in range(a, b) if ys[i] == 0]
                return (sum(flags[i] for i in neg) / len(neg)) if neg else 0.0
            fixed_curve.append(fpr(fixed_pred, 0, t + 1))
            aci_curve.append(fpr(pred_flag, 0, t + 1))

    def regime_fpr(flags, a, b):
        neg = [i for i in range(a, b) if ys[i] == 0]
        return (sum(flags[i] for i in neg) / len(neg)) if neg else 0.0

    return {
        "fixed_tau": fixed_tau,
        "fixed_fpr_regimes": [regime_fpr(fixed_pred, 0, 100),
                              regime_fpr(fixed_pred, 100, 200),
                              regime_fpr(fixed_pred, 200, 300)],
        "aci_fpr_regimes": [regime_fpr(pred_flag, 0, 100),
                            regime_fpr(pred_flag, 100, 200),
                            regime_fpr(pred_flag, 200, 300)],
        "fixed_fpr": sum(fixed_pred[i] for i in range(T) if ys[i] == 0) /
                     sum(1 for i in range(T) if ys[i] == 0),
        "aci_fpr": sum(pred_flag[i] for i in range(T) if ys[i] == 0) /
                   sum(1 for i in range(T) if ys[i] == 0),
        "fixed_curve": fixed_curve,
        "aci_curve": aci_curve,
    }


# ------------------------------------------------- Thompson sampling w/ prior
def thompson_regret(T=200, K=8, prior_strength=10.0, seed=11):
    rnd = random.Random(seed)
    p_true = [0.25 + 0.06 * k for k in range(K)]  # 0.25 .. 0.67
    best = max(p_true)
    # weak prior: Beta(1,1); strong prior: Beta centered near p_true
    a = [1.0 + prior_strength * p_true[k] for k in range(K)]
    b = [1.0 + prior_strength * (1 - p_true[k]) for k in range(K)]
    # weak prior is just Beta(1,1)
    aw = [1.0] * K
    bw = [1.0] * K
    regret_strong = 0.0
    regret_weak = 0.0
    for t in range(T):
        ks = max(range(K), key=lambda k: rnd.betavariate(a[k], b[k]))
        kw = max(range(K), key=lambda k: rnd.betavariate(aw[k], bw[k]))
        r_s = 1 if rnd.random() < p_true[ks] else 0
        r_w = 1 if rnd.random() < p_true[kw] else 0
        a[ks] += r_s
        b[ks] += 1 - r_s
        aw[kw] += r_w
        bw[kw] += 1 - r_w
        regret_strong += best - p_true[ks]
        regret_weak += best - p_true[kw]
    return {"regret_strong_prior": regret_strong,
            "regret_weak_prior": regret_weak,
            "p_true": p_true}


if __name__ == "__main__":
    st = static_stats()
    print("== static ==")
    print(st)
    print("== intent ==")
    ic = intent_stats()
    print(dict(ic))
    recall = {"UNDO": 0.80, "REMOVE": 0.70, "RESET": 0.60, "OCCUPY": 0.60}
    g, detail = intent_gain(recall, fpr=0.05)
    print("== intent gain (per task) ==")
    print("gain=%.2f" % g)
    for d in detail:
        print("  %s %-7s w=%d gain=%.2f" % d)
    # sensitivity: all-rollback detector vs intent-aware
    print("== sensitivity ==")
    for fpr in (0.02, 0.05, 0.10, 0.20):
        g, _ = intent_gain(recall, fpr=fpr)
        print("  fpr=%.2f gain=%.2f" % (fpr, g))
    print("== ACI ==")
    print(aci_fpr_control())
    print("== Thompson ==")
    print(thompson_regret())

# appended analysis helpers (kept separate from __main__ above)
def all_rollback_gain(recall=0.70, fpr=0.05, c_false=4.0):
    gain = 0.0
    n = len(TASKS)
    for t in TASKS:
        w = WEIGHTS[t[3]]
        cls = t[4] if (t[4] and t[4] != "DISPLACE") else t[5]
        if cls:
            idx = t[6] if t[6] is not None else len(w) - 1
            gain += recall * w[idx]
        else:
            gain -= fpr * c_false
    return gain / n


def oracle_intent_gain():
    gain = 0.0
    n = len(TASKS)
    for t in TASKS:
        w = WEIGHTS[t[3]]
        cls = t[4] if (t[4] and t[4] != "DISPLACE") else t[5]
        if cls:
            idx = t[6] if t[6] is not None else len(w) - 1
            gain += w[idx]
    return gain / n


def sweep(n_seeds=20):
    aci = []
    thom = []
    for s in range(n_seeds):
        aci.append(aci_fpr_control(seed=1000 + s))
        thom.append(thompson_regret(seed=2000 + s))
    def avg(xs):
        return sum(xs) / len(xs)
    return {
        "aci_fixed_fpr": avg([a["fixed_fpr"] for a in aci]),
        "aci_fixed_regimes": [avg([a["fixed_fpr_regimes"][r] for a in aci]) for r in range(3)],
        "aci_aci_fpr": avg([a["aci_fpr"] for a in aci]),
        "aci_aci_regimes": [avg([a["aci_fpr_regimes"][r] for a in aci]) for r in range(3)],
        "thom_strong": avg([t["regret_strong_prior"] for t in thom]),
        "thom_weak": avg([t["regret_weak_prior"] for t in thom]),
    }

def response_aware_gain(fpr=0.05, c_redo=10.0, recall=None):
    """Gain relative to a robot that ignores the intervention.

    All-rollback baseline: any detected intervention -> REDO.
      UNDO   : r*w        (redo correct)
      REMOVE : 0          (object gone; redo impossible)
      OCCUPY : 0          (hand still there; redo collides)
      RESET  : r*w        (redo correct)
      DISPLACE: -fpr*c_redo (unnecessary redo)
    Intent-aware: correct response per class.
      UNDO -> REDO, REMOVE -> REPAIR/fallback, OCCUPY -> WAIT, RESET -> REDO subchain.
    """
    if recall is None:
        recall = {"UNDO": 0.80, "REMOVE": 0.70, "RESET": 0.60, "OCCUPY": 0.60}
    n = len(TASKS)
    all_rb = 0.0
    intent = 0.0
    for t in TASKS:
        w = WEIGHTS[t[3]]
        cls = t[4] if (t[4] and t[4] != "DISPLACE") else t[5]
        if cls is None:  # DISPLACE
            all_rb -= fpr * c_redo
            intent -= fpr * c_redo
        else:
            idx = t[6] if t[6] is not None else len(w) - 1
            ww = w[idx]
            if cls == "UNDO" or cls == "RESET":
                all_rb += 0.70 * ww
            else:
                all_rb += 0.0
            intent += recall[cls] * ww
    return all_rb / n, intent / n
