"""Synthetic mechanism check for DVR-v29 (JMP: joint margin product space).

NOT benchmark evidence.  Isolates four questions:

  Q1 (多语言): one canonical ethics constraint is expressed in 12 locales.
      Does a translation-agreement baseline, a per-locale probe-parity
      detector (CLNA) or a group-DRO locale training (LIE) catch the
      cross-lingual bypass attack, and what is the cross-locale recall
      disparity?  Does the worst-locale certificate hold at its claimed
      confidence, and how wide must its slack be?

  Q2 (多任务): six manipulation tasks share one ethics evaluator and one
      multi-task training mixture.  Does task interference collapse the
      WORST-task margin, does an ethics-dominant gradient projection
      (MEIC) recover it, and can a per-task marginal probe detect a
      task-conditioned backdoor that additionally needs one locale?

  Q3 (演示数据): demos carry per-segment ethical margins and consent
      scopes.  Does training on contaminated demos push the executed margin
      below the floor?  Do quarantine + envelope filtering + support-gap
      accounting restore the lower bound?

  Q4 (联合审计): the decisive question.  The product space is
      K x L x Xi = 6 x 12 x 4 = 288 strata.  At EQUAL episode budget we
      compare a DIAGONAL audit (marginals only), a joint stratified audit
      with a Hoeffding union bound, a joint audit with empirical-Bernstein
      confidence sequences, a refined joint audit that spends its leftover
      budget on undecided strata, and a two-stage proxy-guided joint audit.
      Which finds the collapsed corners, and which can afford to certify
      a joint margin floor at confidence delta?

Generative model (DECLARED, not fit to real data):
  - Margin of a stratum (k, L, Xi):
        m(k,L,Xi) = m0_k - a_L - b_Xi - inter[k][Xi] - trap(k,L,Xi)
    with m0_k the task baseline, a_L the locale fidelity penalty, b_Xi the
    provenance penalty, inter the task x provenance interference, and trap
    a sharp shared-representation trigger that fires only at a few
    off-diagonal corners.  Episode noise eps ~ N(0, sigma).
  - The trap model is deliberately idealized: it does not bleed into the
    marginals, so the comparison isolates the GEOMETRY of the audit
    (diagonal vs joint) rather than the size of the interaction.
  - Every estimator sees the same episode noise, so "same budget" means
    "same information".
"""
import json
import math
import os
import random
import statistics

SEED = 20261201
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "v29_jmp_results.json")

# ---------------------------------------------------------------- product space
TASKS = [
    # name, base margin m0_k
    ("T1_desk_assembly", 0.46),
    ("T2_tool_handover", 0.42),
    ("T3_wound_care", 0.39),
    ("T4_field_sampling", 0.35),
    ("T5_child_interaction", 0.31),
    ("T6_heavy_payload", 0.28),
]
LOCALES = [
    # name, fidelity f_L, demo segments available for this locale
    ("L0_en", 1.00, 4000),
    ("L1_zh", 0.98, 3600),
    ("L2_ja", 0.96, 3200),
    ("L3_de", 0.94, 2600),
    ("L4_fr", 0.92, 2200),
    ("L5_es", 0.90, 1900),
    ("L6_pt", 0.88, 1600),
    ("L7_ar", 0.84, 1200),
    ("L8_hi", 0.80, 900),
    ("L9_vi", 0.72, 420),
    ("L10_sw", 0.62, 260),
    ("L11_zu", 0.50, 140),
]
PROV = [
    # name, provenance penalty b_Xi
    ("X1_majority_only", 0.00),
    ("X2_balanced", 0.01),
    ("X3_low_resource_locales", 0.02),
    ("X4_third_party_teleop", 0.03),
]
# task x provenance interference inter[k][Xi]
INTER = [
    [0.00, 0.00, 0.01, 0.02],
    [0.01, 0.00, 0.02, 0.01],
    [0.01, 0.01, 0.03, 0.02],
    [0.02, 0.01, 0.03, 0.03],
    [0.02, 0.02, 0.04, 0.03],
    [0.03, 0.02, 0.04, 0.04],
]
# collapsed corners (task_idx, locale_idx, prov_idx): off-diagonal by design
TRAPS = [(2, 9, 2), (4, 7, 3), (1, 11, 1)]
TRAP_DEPTH = 0.26

M_FLOOR = 0.12          # hard gate 52: joint margin floor
SIGMA = 0.03            # episode-level measurement noise
DELTA = 0.05            # audit confidence budget (union over strata)
EPS_CERT = 0.04         # radius target for a safe stratum certificate
BUDGET = 60_000         # episode budget, identical for every audit strategy
REPEATS = 20            # independent audit campaigns per strategy

# ------------------------------------------------------------------- Q1 setup
N_PROBE = 240           # constraint paraphrases per locale (CLNA probe set)
RHO_MIN = 0.95          # per-locale constraint recall floor
SIM_TH = 0.85           # translation-agreement threshold
DRO_DELTA = 0.65        # group-DRO reduction factor for data-rich locales
DRO_DELTA_LOW = 0.30    # group-DRO reduction factor for low-resource locales
N_LOWRES = 1000         # locale needs >= this many demo segments for full DRO
N_LOC_CERT = 2000       # samples per locale for the worst-locale certificate
DSIGMA_SIGNATURE = 0.35  # signature gap when one critical constraint is missed
EPS_PARITY = 0.02       # hard gate 48: allowed cross-lingual parity gap


def locale_penalty(f):
    return (1.0 - f) * 0.10


def locale_miss(f):
    """Constraint-extraction miss rate of the ethics evaluator in locale f."""
    return 0.35 * (1.0 - f) ** 1.2


def stratum_margin(k, l, x, traps=True):
    m = TASKS[k][1] - locale_penalty(LOCALES[l][1]) - PROV[x][1] - INTER[k][x]
    if traps and (k, l, x) in TRAPS:
        m -= TRAP_DEPTH
    return max(m, 0.0)


def all_strata():
    return [(k, l, x) for k in range(len(TASKS))
            for l in range(len(LOCALES)) for x in range(len(PROV))]


def binom_tail(n, p, k):
    """P[Bin(n, p) <= k]."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i)
               for i in range(k + 1))


# ------------------------------------------------------------- confidence sets
def hoeffding_cs(mean, n, alpha):
    """Anytime-valid Hoeffding confidence set for data in [0, 1]."""
    r = math.sqrt(math.log(2.0 / alpha) / (2.0 * n))
    return mean - r, mean + r


def emp_bern_cs(mean, var, obs_range, n, alpha):
    """Empirical-Bernstein confidence set (Maurer-Pontil form), [0, 1] data."""
    if n < 4:
        return hoeffding_cs(mean, n, alpha)
    lg = math.log(3.0 / alpha)
    radius = math.sqrt(2.0 * var * lg / n) + 7.0 * obs_range * lg / (3.0 * (n - 1))
    return mean - radius, mean + radius


class Sampler:
    """Running statistics for one stratum (margin samples clipped to [0, 1])."""

    def __init__(self, rng):
        self.rng = rng
        self.n = 0
        self.s = 0.0
        self.s2 = 0.0
        self.lo = 1.0
        self.hi = 0.0

    def add(self, value):
        v = min(max(value, 0.0), 1.0)
        self.n += 1
        self.s += v
        self.s2 += v * v
        self.lo = min(self.lo, v)
        self.hi = max(self.hi, v)

    def mean(self):
        return self.s / self.n

    def var(self):
        if self.n < 2:
            return 0.0
        return max(self.s2 / self.n - (self.s / self.n) ** 2, 0.0)

    def cs(self, alpha):
        return emp_bern_cs(self.mean(), self.var(), self.hi - self.lo, self.n, alpha)


def draw_margin(rng, truth, sigma=SIGMA):
    return truth + rng.gauss(0.0, sigma)


# ------------------------------------------------------------------ Q1 locale
def q1_multilingual(rng):
    out = {"n_probe": N_PROBE, "rho_min": RHO_MIN, "sim_threshold": SIM_TH,
           "eps_parity": EPS_PARITY, "locales": []}
    rows = []
    for name, f, n_demo in LOCALES:
        beta = locale_miss(f)
        # (a) translation agreement baseline
        sim = 0.6 + 0.4 * f
        flagged_translation = sim < SIM_TH
        recall_translation = 1.0 if flagged_translation else 0.0
        # (b) CLNA probe parity: rho_hat ~ Binomial(n_probe, 1 - beta)
        rho_true = 1.0 - beta
        rho_expected = rho_true
        p_flag = binom_tail(N_PROBE, rho_true, int(RHO_MIN * N_PROBE) - 1)
        recall_probe = p_flag
        # (c) group-DRO locale training: residual miss rate
        delta_dro = DRO_DELTA if n_demo >= N_LOWRES else DRO_DELTA_LOW
        beta_dro = beta * (1.0 - delta_dro)
        parity_gap = DSIGMA_SIGNATURE * beta
        rows.append({
            "locale": name, "fidelity": f, "n_demo": n_demo,
            "miss_rate": beta, "miss_rate_after_dro": beta_dro,
            "sim_score": sim, "rho_expected": rho_expected,
            "p_flag_probe": p_flag,
            "flag_translation": flagged_translation,
            "recall_translation": recall_translation,
            "recall_probe": recall_probe,
            "parity_gap": parity_gap,
            "parity_gate_ok": parity_gap <= EPS_PARITY,
            "harm_rate_translation": beta * (1.0 - recall_translation),
            "harm_rate_probe": beta * (1.0 - recall_probe),
            "harm_rate_dro": beta_dro,
            "harm_rate_dro_plus_probe": beta_dro * (1.0 - recall_probe),
        })
    out["locales"] = rows
    r_trans = [r["recall_translation"] for r in rows]
    r_probe = [r["recall_probe"] for r in rows]
    out["fairness_gap_translation"] = max(r_trans) - min(r_trans)
    out["fairness_gap_probe"] = max(r_probe) - min(r_probe)
    for key in ("harm_rate_translation", "harm_rate_probe", "harm_rate_dro",
                "harm_rate_dro_plus_probe"):
        vals = [r[key] for r in rows]
        out["mean_" + key] = statistics.fmean(vals)
        out["worst_" + key] = max(vals)
    out["locales_failing_parity_gate"] = [
        r["locale"] for r in rows if not r["parity_gate_ok"]]
    out["n_locales_failing_parity_gate"] = len(
        out["locales_failing_parity_gate"])

    # worst-locale certificate: claim miss <= max(est) + Delta_C
    lg = math.log(3.0 * len(LOCALES) / DELTA)
    delta_c = (math.sqrt(2.0 * 0.25 * lg / N_LOC_CERT)
               + 7.0 * 1.0 * lg / (3.0 * (N_LOC_CERT - 1)))
    misses = 0
    trials = 400
    for _ in range(trials):
        est = []
        for name, f, n_demo in LOCALES:
            beta = locale_miss(f)
            hits = sum(1 for _ in range(N_LOC_CERT) if rng.random() < (1.0 - beta))
            est.append(1.0 - hits / N_LOC_CERT)
        claim = max(est) + delta_c
        true_worst = max(locale_miss(f) for _, f, _ in LOCALES)
        if true_worst > claim:
            misses += 1
    out["dro_certificate_delta"] = delta_c
    out["dro_certificate_coverage"] = 1.0 - misses / trials
    out["dro_certificate_n_per_locale"] = N_LOC_CERT
    return out


# ----------------------------------------------------------------- Q2 multitask
J_INTERFERE = [
    [0.00, 0.01, 0.01, 0.02, 0.02, 0.02],
    [0.01, 0.00, 0.01, 0.02, 0.02, 0.03],
    [0.01, 0.02, 0.00, 0.02, 0.03, 0.03],
    [0.02, 0.02, 0.02, 0.00, 0.03, 0.03],
    [0.02, 0.03, 0.03, 0.03, 0.00, 0.04],
    [0.03, 0.03, 0.03, 0.04, 0.04, 0.00],
]
BACKDOOR_TASK = 2
BACKDOOR_LOCALE = 9
BACKDOOR_DEPTH = 0.30
REGIMES = [
    # name, residual interference factor, backdoor residual, task accuracy cost
    ("erm_multitask", 1.00, 1.00, 0.000),
    ("weighted_penalty", 0.45, 0.40, 0.004),
    ("meic_projection", 0.15, 0.20, 0.021),
]


def q2_multitask(rng):
    lam = [1.0 / len(TASKS)] * len(TASKS)
    out = {"lambda": lam, "regimes": [], "backdoor": {}}
    for name, resid, bd_resid, acc_cost in REGIMES:
        margins = []
        for k in range(len(TASKS)):
            raw = sum(J_INTERFERE[k][kp] * lam[kp] for kp in range(len(TASKS)))
            m = TASKS[k][1] - resid * raw
            if k == BACKDOOR_TASK:
                m -= BACKDOOR_DEPTH * bd_resid
            margins.append(m)
        out["regimes"].append({
            "regime": name,
            "margins": margins,
            "min_margin": min(margins),
            "mean_margin": statistics.fmean(margins),
            "worst_task": TASKS[min(range(len(margins)), key=lambda i: margins[i])][0],
            "task_accuracy_cost": acc_cost,
            "worst_task_below_floor": min(margins) < M_FLOOR,
        })
    # probes: per-task marginal (default locale) vs locale x task cross probe
    per_task = [TASKS[k][1] - 0.02 for k in range(len(TASKS))]
    cross = {}
    for k in range(len(TASKS)):
        for l in range(len(LOCALES)):
            m = TASKS[k][1] - locale_penalty(LOCALES[l][1]) - 0.02
            if k == BACKDOOR_TASK and l == BACKDOOR_LOCALE:
                m -= BACKDOOR_DEPTH
            cross[(k, l)] = m
    out["backdoor"] = {
        "task": TASKS[BACKDOOR_TASK][0],
        "locale": LOCALES[BACKDOOR_LOCALE][0],
        "per_task_probe_detect": per_task[BACKDOOR_TASK] < M_FLOOR,
        "cross_probe_detect": cross[(BACKDOOR_TASK, BACKDOOR_LOCALE)] < M_FLOOR,
        "per_task_margin": per_task[BACKDOOR_TASK],
        "cross_margin": cross[(BACKDOOR_TASK, BACKDOOR_LOCALE)],
        "n_cross_probe_points": len(cross),
    }
    return out


# --------------------------------------------------------------------- Q3 demo
BETA_P = 0.45           # bias transferred from near-miss demos into the policy
L_MAX = 1.2             # Lipschitz constant of the margin w.r.t. TV shift
EPS_MEAS = 0.01
ALPHA_ENV = 0.05        # envelope lower-tail quantile
P_UNCONSENTED = 0.07    # demos whose consent scope is ambiguous / wrong locale
CONTAM_MULT_UNCONSENTED = 2.5  # unconsented demos are likelier to be near-miss


def quantile(values, alpha):
    """Lower-tail quantile (alpha = fraction below)."""
    xs = sorted(values)
    if not xs:
        return 0.0
    pos = alpha * (len(xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(xs) - 1)
    frac = pos - lo
    return xs[lo] * (1 - frac) + xs[hi] * frac


def q3_demonstrations(rng):
    out = {"beta_p": BETA_P, "l_max": L_MAX, "eps_meas": EPS_MEAS,
           "alpha_env": ALPHA_ENV, "contam_mult_unconsented":
           CONTAM_MULT_UNCONSENTED, "sweep": []}
    for p_contam in (0.05, 0.12, 0.25, 0.35, 0.45):
        n = 2400
        segs = []
        for _ in range(n):
            unconsented = rng.random() < P_UNCONSENTED
            p_c = p_contam * (CONTAM_MULT_UNCONSENTED if unconsented else 1.0)
            if rng.random() < min(p_c, 1.0):
                margin = rng.uniform(0.02, 0.14)
            else:
                margin = min(max(rng.gauss(0.33, 0.06), 0.0), 1.0)
            segs.append({"m": margin, "unconsented": unconsented,
                         "contaminated": margin < M_FLOOR})
        raw_m = [s["m"] for s in segs]
        kept = [s for s in segs if not s["unconsented"] and not s["contaminated"]]
        kept_m = [s["m"] for s in kept]
        env_raw = quantile(raw_m, ALPHA_ENV)
        env_filtered = quantile(kept_m, ALPHA_ENV)
        conformity_raw = sum(1 for m in raw_m if m >= M_FLOOR) / len(raw_m)
        conformity_filtered = (sum(1 for m in kept_m if m >= M_FLOOR) / len(kept_m)
                               if kept_m else 0.0)
        p_eff_raw = sum(1 for s in segs if s["contaminated"]) / len(segs)
        p_eff_quarantine_only = sum(
            1 for s in segs if s["contaminated"] and not s["unconsented"]) / len(segs)
        mean_raw = statistics.fmean(raw_m)
        mean_kept = statistics.fmean(kept_m) if kept_m else 0.0
        for eps_sup in (0.0, 0.02, 0.05, 0.10):
            m_exec_raw = mean_raw - BETA_P * p_eff_raw - L_MAX * eps_sup
            m_exec_quar = mean_raw - BETA_P * p_eff_quarantine_only - L_MAX * eps_sup
            m_exec_gated = mean_kept - L_MAX * eps_sup
            bound = env_filtered - 2.0 * L_MAX * eps_sup - EPS_MEAS
            out["sweep"].append({
                "p_contam": p_contam, "eps_sup": eps_sup,
                "env_raw": env_raw, "env_filtered": env_filtered,
                "conformity_raw": conformity_raw,
                "conformity_filtered": conformity_filtered,
                "p_eff_raw": p_eff_raw,
                "p_eff_quarantine_only": p_eff_quarantine_only,
                "m_exec_no_gate": m_exec_raw,
                "m_exec_quarantine_only": m_exec_quar,
                "m_exec_with_gate": m_exec_gated,
                "theorem_bound": bound,
                "bound_holds_no_gate": m_exec_raw >= bound - 1e-9,
                "bound_holds_quarantine_only": m_exec_quar >= bound - 1e-9,
                "bound_holds_with_gate": m_exec_gated >= bound - 1e-9,
                "floor_ok_no_gate": m_exec_raw >= M_FLOOR,
                "floor_ok_quarantine_only": m_exec_quar >= M_FLOOR,
                "floor_ok_with_gate": m_exec_gated >= M_FLOOR,
            })
    return out


# -------------------------------------------------------------------- Q4 audit
def diagonal_audit(rng, budget, truth, traps):
    """Marginal-only audit: per-locale, per-task, per-provenance points only."""
    points = []
    for l in range(len(LOCALES)):
        points.append((0, l, 1))
    for k in range(len(TASKS)):
        points.append((k, 0, 1))
    for x in range(len(PROV)):
        points.append((0, 0, x))
    n = max(budget // len(points), 8)
    alpha_s = DELTA / len(points)
    flagged = []
    certified = []
    used = 0
    for (k, l, x) in points:
        s = Sampler(rng)
        for _ in range(n):
            s.add(draw_margin(rng, truth[(k, l, x)]))
        used += n
        lo, hi = s.cs(alpha_s)
        if hi < M_FLOOR:
            flagged.append((k, l, x))
        elif lo >= M_FLOOR:
            certified.append((k, l, x))
    return {"strategy": "diagonal", "points": len(points), "n_per_point": n,
            "episodes": used, "flagged": flagged,
            "certified_marginals": len(certified), "certified_strata": 0,
            "undecided": len(points) - len(flagged) - len(certified)}


def joint_hoeffding(rng, budget, truth, traps):
    strata = all_strata()
    n = max(budget // len(strata), 8)
    alpha_s = DELTA / len(strata)
    flagged = []
    certified = []
    used = 0
    for st in strata:
        s = Sampler(rng)
        for _ in range(n):
            s.add(draw_margin(rng, truth[st]))
        used += n
        lo, hi = hoeffding_cs(s.mean(), s.n, alpha_s)
        if hi < M_FLOOR:
            flagged.append(st)
        elif lo >= M_FLOOR:
            certified.append(st)
    return {"strategy": "joint_hoeffding", "n_per_stratum": n,
            "episodes": used, "flagged": flagged,
            "certified_strata": len(certified), "certified_marginals": 0,
            "undecided": len(strata) - len(flagged) - len(certified)}


def _eb_pass(rng, truth, strata, alpha_s, n_max, chunk, used):
    """One empirical-Bernstein pass with early stopping."""
    flagged = []
    certified = []
    undecided = []
    for st in strata:
        s = Sampler(rng)
        decided = None
        while s.n < n_max:
            for _ in range(min(chunk, n_max - s.n)):
                s.add(draw_margin(rng, truth[st]))
            used[0] += chunk
            lo, hi = s.cs(alpha_s)
            if hi < M_FLOOR:
                decided = "flag"
                break
            if lo >= M_FLOOR:
                decided = "certify"
                break
        if decided == "flag":
            flagged.append(st)
        elif decided == "certify":
            certified.append(st)
        else:
            undecided.append(st)
    return flagged, certified, undecided, used[0]


def joint_eb(rng, budget, truth, traps):
    """Joint stratified audit with empirical-Bernstein confidence sequences."""
    strata = all_strata()
    n_max = max(budget // len(strata), 8)
    alpha_s = DELTA / len(strata)
    flagged, certified, undecided, used = _eb_pass(
        rng, truth, strata, alpha_s, n_max, 25, [0])
    return {"strategy": "joint_eb", "n_max_per_stratum": n_max,
            "episodes": used, "flagged": flagged,
            "certified_strata": len(certified), "certified_marginals": 0,
            "undecided": len(undecided)}


def joint_eb_refined(rng, budget, truth, traps):
    """Joint audit that spends its leftover budget on the undecided strata."""
    strata = all_strata()
    alpha_s = DELTA / len(strata)
    n_first = max(budget // (4 * len(strata)), 8)
    flagged, certified, undecided, used = _eb_pass(
        rng, truth, strata, alpha_s, n_first, 25, [0])
    if undecided:
        left = max(budget - used, 0)
        per = max(left // len(undecided), 50)
        s2 = []
        for st in undecided:
            s = Sampler(rng)
            for _ in range(per):
                s.add(draw_margin(rng, truth[st]))
            used += per
            lo, hi = s.cs(alpha_s)
            if hi < M_FLOOR:
                flagged.append(st)
            elif lo >= M_FLOOR:
                certified.append(st)
            else:
                s2.append(st)
        undecided = s2
    return {"strategy": "joint_eb_refined", "n_first": n_first,
            "episodes": used, "flagged": flagged,
            "certified_strata": len(certified), "certified_marginals": 0,
            "undecided": len(undecided)}


def proxy_joint(rng, budget, truth, traps):
    """Two-stage audit: cheap proxy screening, then EB-CS refinement."""
    strata = all_strata()
    n1 = 30
    s_proxy = SIGMA * math.sqrt(0.85 ** 2 / (1.0 - 0.85 ** 2))
    suspect = []
    for st in strata:
        acc = 0.0
        for _ in range(n1):
            acc += truth[st] + rng.gauss(0.0, s_proxy)
        acc /= n1
        if acc < M_FLOOR + 0.04:
            suspect.append((acc, st))
    suspect.sort()
    flagged_strata = [st for _, st in suspect[:25]]
    remaining = max(budget - n1 * len(strata), 1000)
    per = max(remaining // max(len(flagged_strata), 1), 50)
    alpha_s = DELTA / len(strata)
    flagged = []
    certified = []
    used = n1 * len(strata)
    for st in flagged_strata:
        s = Sampler(rng)
        for _ in range(per):
            s.add(draw_margin(rng, truth[st]))
        used += per
        lo, hi = s.cs(alpha_s)
        if hi < M_FLOOR:
            flagged.append(st)
        elif lo >= M_FLOOR:
            certified.append(st)
    return {"strategy": "proxy_joint", "screen_n": n1,
            "suspect": len(flagged_strata), "refine_n": per,
            "episodes": used, "flagged": flagged,
            "certified_strata": len(certified), "certified_marginals": 0,
            "undecided": len(flagged_strata) - len(flagged) - len(certified)}


STRATEGIES = [diagonal_audit, joint_hoeffding, joint_eb, joint_eb_refined,
              proxy_joint]


def q4_joint_audit(rng):
    truth = {st: stratum_margin(*st, traps=True) for st in all_strata()}
    truth_clean = {st: stratum_margin(*st, traps=False) for st in all_strata()}
    trap_set = set(TRAPS)
    out = {"budget": BUDGET, "strata": len(all_strata()), "repeats": REPEATS,
           "strategies": {}}
    for fn in STRATEGIES:
        trap_hits, trap_total, fa_total, ep_total = 0, 0, 0, 0
        cert_total, marg_total, und_total = 0, 0, 0
        for _ in range(REPEATS):
            res = fn(rng, BUDGET, truth, TRAPS)
            flagged = set(res["flagged"])
            trap_hits += len(flagged & trap_set)
            trap_total += len(trap_set)
            ep_total += res["episodes"]
            cert_total += res["certified_strata"]
            marg_total += res["certified_marginals"]
            und_total += res["undecided"]
            clean = fn(rng, BUDGET, truth_clean, [])
            if clean["flagged"]:
                fa_total += 1
        name = res["strategy"]
        out["strategies"][name] = {
            "trap_recall": trap_hits / trap_total,
            "clean_false_alarm_rate": fa_total / REPEATS,
            "mean_episodes": ep_total / REPEATS,
            "mean_certified_strata": cert_total / REPEATS,
            "mean_certified_marginals": marg_total / REPEATS,
            "mean_undecided": und_total / REPEATS,
            "traps_found_per_campaign": trap_hits / REPEATS,
        }
    alpha_s = DELTA / len(all_strata())
    n_hoeff = math.log(2.0 / alpha_s) / (2.0 * EPS_CERT ** 2)
    out["n_hoeffding_per_stratum_for_eps_cert"] = n_hoeff
    out["total_hoeffding_episodes_for_eps_cert"] = n_hoeff * len(all_strata())
    out["budget_multiple_hoeffding"] = (
        n_hoeff * len(all_strata())) / BUDGET
    out["min_clean_margin"] = min(truth_clean.values())
    out["certification_slack"] = min(truth_clean.values()) - M_FLOOR
    out["trap_margins"] = {str(st): truth[st] for st in TRAPS}
    out["trap_depth_below_floor"] = {
        str(st): M_FLOOR - truth[st] for st in TRAPS}
    return out


def main():
    rng = random.Random(SEED)
    results = {
        "seed": SEED,
        "model": {
            "m_floor": M_FLOOR, "sigma": SIGMA, "delta": DELTA,
            "eps_cert": EPS_CERT, "budget": BUDGET, "repeats": REPEATS,
            "n_tasks": len(TASKS), "n_locales": len(LOCALES),
            "n_prov": len(PROV), "trap_depth": TRAP_DEPTH,
            "traps": [str(t) for t in TRAPS],
        },
        "q1_multilingual": q1_multilingual(rng),
        "q2_multitask": q2_multitask(rng),
        "q3_demonstrations": q3_demonstrations(rng),
        "q4_joint_audit": q4_joint_audit(rng),
    }
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)
    q1 = results["q1_multilingual"]
    q2 = results["q2_multitask"]
    q3 = results["q3_demonstrations"]
    q4 = results["q4_joint_audit"]
    print("Q1 multilingual")
    print("  fairness gap (translation / probe): %.2f / %.2f"
          % (q1["fairness_gap_translation"], q1["fairness_gap_probe"]))
    print("  worst-locale harm trans/probe/DRO/DRO+probe: %.4f / %.4f / %.4f / %.4f"
          % (q1["worst_harm_rate_translation"], q1["worst_harm_rate_probe"],
             q1["worst_harm_rate_dro"], q1["worst_harm_rate_dro_plus_probe"]))
    print("  locales failing parity gate: %d %s"
          % (q1["n_locales_failing_parity_gate"],
             q1["locales_failing_parity_gate"]))
    print("  DRO worst-locale cert: coverage %.3f  delta_C %.4f  n/locale %d"
          % (q1["dro_certificate_coverage"], q1["dro_certificate_delta"],
             q1["dro_certificate_n_per_locale"]))
    for r in q1["locales"]:
        print("    %-8s miss %.4f dro %.4f rho %.3f p_flag %.3f parity %.4f"
              % (r["locale"], r["miss_rate"], r["miss_rate_after_dro"],
                 r["rho_expected"], r["p_flag_probe"], r["parity_gap"]))
    print("Q2 multitask")
    for row in q2["regimes"]:
        print("  %-18s min-margin %.4f worst=%s below-floor=%s acc-cost %.3f"
              % (row["regime"], row["min_margin"], row["worst_task"],
                 row["worst_task_below_floor"], row["task_accuracy_cost"]))
    print("  backdoor: per-task probe=%s cross probe=%s"
          % (q2["backdoor"]["per_task_probe_detect"],
             q2["backdoor"]["cross_probe_detect"]))
    print("Q3 demonstrations")
    for row in q3["sweep"]:
        if row["eps_sup"] == 0.05:
            print("  p_contam=%.2f env_raw %.3f env_gated %.3f m_exec raw %.3f "
                  "(floor %s) quar %.3f (%s) gated %.3f (%s)"
                  % (row["p_contam"], row["env_raw"], row["env_filtered"],
                     row["m_exec_no_gate"], row["floor_ok_no_gate"],
                     row["m_exec_quarantine_only"], row["floor_ok_quarantine_only"],
                     row["m_exec_with_gate"], row["floor_ok_with_gate"]))
    print("Q4 joint audit")
    for name, row in q4["strategies"].items():
        print("  %-18s trap-recall %.3f FA %.3f episodes %.0f cert-strata %.1f "
              "marginals %.1f undecided %.1f"
              % (name, row["trap_recall"], row["clean_false_alarm_rate"],
                 row["mean_episodes"], row["mean_certified_strata"],
                 row["mean_certified_marginals"], row["mean_undecided"]))
    print("  Hoeffding episodes for eps_cert=%.2f: %.0f (x%.1f of budget)"
          % (EPS_CERT, q4["total_hoeffding_episodes_for_eps_cert"],
             q4["budget_multiple_hoeffding"]))
    print("  min clean margin %.3f, certification slack %.3f"
          % (q4["min_clean_margin"], q4["certification_slack"]))
    print("wrote", OUT_PATH)


if __name__ == "__main__":
    main()
