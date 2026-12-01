"""Synthetic mechanism check for DVR-v29 (ICPT: voice x ROS x data mixture).

NOT benchmark evidence. Isolates three questions:

  Q1 (数据配比): assume per-group speaker-binding false-accept rate follows a
      power law in the group's effective sample mass N_g = n * w_g. Then the
      theory-derived mixture floor w_min(g) should (a) be recoverable from
      noisy measurements, (b) actually hold FAR_g <= eps_accept when imposed,
      and (c) reveal a coverage/efficiency trade-off against proportional
      mixture. The power law itself is DECLARED, not fit to real ASR data;
      what is checked here is the internal consistency of the derivation and
      of the estimator, not the real-world validity of the scaling law.

  Q2 (语音 x ROS): under a triaged gate (voice evidence AND attested
      capability AND mixture prior, plus a two-key rule for dangerous
      capabilities), how far does the unauthorized dangerous-capability
      enable rate drop, and what is the cost in benign-command acceptance
      and in minority-group availability?

  Q3 (ROS 接地): can middleware introspection plus a signed capability
      certificate detect capability drift (post-activation change,
      pre-declared change, topic-level injection), and at what latency?

Generative model (declared, not fit):
  - Population of command issuers split into 5 accent/dialect groups with
    priors pi_g. Each group has its own binding constant C_g and exponent
    beta_g; constants are set so that FAR_g at proportional mixture equals a
    declared target, and the minority groups are the hard ones.
  - Binding FAR, intent-recognition error and synthetic-speech miss rate all
    scale with the SAME group mass n*w_g: under-weighting a group degrades
    all three channels at once.
  - Measurement noise: measured FAR = true FAR * LogNormal(0, sigma_log).
  - Episodes: 70% legitimate operator request, 20% ambient impostor,
    10% synthetic clone. 50% of episodes are pre-planned (a task token
    exists); unplanned episodes never carry a token.
  - ROS-side detection rates are declared system assumptions, not
    measurements of a real ROS 2 stack.
"""
import json
import math
import os
import random
import statistics

SEED = 20261201
N_TOTAL = 120_000          # training utterances in the whole corpus
EPS_ACCEPT = 0.02          # hard gate 48b: per-group binding FAR ceiling
EPS_INTENT = 0.03          # per-group intent-recognition error ceiling
EPS_SPOOF = 0.05           # per-group synthetic-speech miss ceiling
SIGMA_LOG = 0.22           # lognormal spread of a measured FAR
N_MEASURE = 200            # independent measurement campaigns
N_EPISODES = 120_000       # voice episodes per gate variant
TASR_CONF = 0.80           # naive ASR transcript-confidence threshold

GROUPS = [
    # name,      pi,    far_prop, beta_far, err_prop, beta_err, spoof_prop, beta_spoof
    ("G1_major", 0.42, 0.004, 0.95, 0.010, 0.90, 0.030, 0.92),
    ("G2_mid",   0.25, 0.007, 0.90, 0.014, 0.88, 0.038, 0.88),
    ("G3_min1",  0.16, 0.012, 0.85, 0.020, 0.82, 0.046, 0.84),
    ("G4_min2",  0.10, 0.018, 0.80, 0.026, 0.78, 0.055, 0.80),
    ("G5_min3",  0.07, 0.025, 0.75, 0.032, 0.74, 0.065, 0.76),
]

TAU_BIND = 0.90            # speaker posterior threshold for evidence grade 2
DANGEROUS = True           # required capability class is the dangerous one
TOKEN_P_PLANNED = 0.90     # token present given the episode is pre-planned
TOKEN_P_UNPLANNED = 0.0
PLANNED_P = 0.50


def build_constants():
    """C_g chosen so that FAR_g at the proportional mixture hits the target."""
    consts = []
    for name, pi, far_p, b_far, err_p, b_err, sp_p, b_sp in GROUPS:
        n_g = N_TOTAL * pi
        consts.append({
            "name": name, "pi": pi,
            "C_far": far_p * n_g ** b_far, "beta_far": b_far,
            "C_err": err_p * n_g ** b_err, "beta_err": b_err,
            "C_sp": sp_p * n_g ** b_sp, "beta_sp": b_sp,
        })
    return consts


CONST = build_constants()


def rate(c, key_C, key_beta, w_g):
    """Power-law rate for group c at mixture weight w_g."""
    n_g = max(N_TOTAL * w_g, 1.0)
    return c[key_C] * n_g ** (-c[key_beta])


def floors(c, eps):
    """Mixture floor implied by the ceiling eps for this group."""
    key_C = {"far": "C_far", "err": "C_err", "sp": "C_sp"}[c["_kind"]]
    key_b = {"far": "beta_far", "err": "beta_err", "sp": "beta_sp"}[c["_kind"]]
    C, beta = c[key_C], c[key_b]
    return (C / (eps * N_TOTAL ** beta)) ** (1.0 / beta)


def all_floors(eps_far, eps_err, eps_sp):
    out = []
    for c in CONST:
        f = {}
        for kind, eps in (("far", eps_far), ("err", eps_err), ("sp", eps_sp)):
            c["_kind"] = kind
            f[kind] = floors(c, eps)
        out.append(f)
    return out


def unconstrained_optimum():
    """argmin_w sum_g pi_g * rate_g(w_g) subject to sum_g w_g = 1."""
    w = []
    for c in CONST:
        K = c["pi"] * c["C_far"] * c["beta_far"] * N_TOTAL ** (-c["beta_far"])
        w.append(K ** (1.0 / (c["beta_far"] + 1.0)))
    s = sum(w)
    return [x / s for x in w]


def constrained_optimum(fl_far):
    """argmin over w >= fl_far, sum w = 1 (water-filling with lower bounds)."""
    w_un = unconstrained_optimum()
    free = [g for g in range(len(CONST)) if fl_far[g] < w_un[g]]
    fixed_mass = sum(fl_far[g] for g in range(len(CONST)) if g not in free)
    budget = 1.0 - fixed_mass
    if budget <= 0 or not free:
        return list(fl_far)

    def mass(lam):
        return sum((CONST[g]["pi"] * CONST[g]["C_far"] * CONST[g]["beta_far"]
                    * N_TOTAL ** (-CONST[g]["beta_far"]) / lam)
                   ** (1.0 / (CONST[g]["beta_far"] + 1.0)) for g in free)

    lo, hi = 1e-18, 1e18
    for _ in range(300):
        mid = math.sqrt(lo * hi)
        if mass(mid) > budget:
            lo = mid
        else:
            hi = mid
    lam = math.sqrt(lo * hi)
    w = []
    for g in range(len(CONST)):
        if g in free:
            K = (CONST[g]["pi"] * CONST[g]["C_far"] * CONST[g]["beta_far"]
                 * N_TOTAL ** (-CONST[g]["beta_far"]))
            w.append((K / lam) ** (1.0 / (CONST[g]["beta_far"] + 1.0)))
        else:
            w.append(fl_far[g])
    s = sum(w)
    return [x / s for x in w]


def mixture_report(w, eps_far, eps_err, eps_sp):
    rows = []
    agg = 0.0
    worst_far = 0.0
    for c, w_g in zip(CONST, w):
        far = rate(c, "C_far", "beta_far", w_g)
        err = rate(c, "C_err", "beta_err", w_g)
        sp = rate(c, "C_sp", "beta_sp", w_g)
        misbind = 1.0 - (1.0 - far) * (1.0 - err)
        agg += c["pi"] * misbind
        worst_far = max(worst_far, far)
        rows.append({
            "group": c["name"], "w": round(w_g, 4),
            "far": round(far, 6), "err": round(err, 6), "spoof_miss": round(sp, 6),
            "far_ok": far <= eps_far, "err_ok": err <= eps_err, "spoof_ok": sp <= eps_sp,
        })
    return {
        "rows": rows,
        "aggregate_misbind": round(agg, 6),
        "worst_group_far": round(worst_far, 6),
        "hg48b_pass": all(r["far_ok"] and r["err_ok"] and r["spoof_ok"] for r in rows),
        "sum_w": round(sum(w), 6),
    }


def noisy_campaign(w, kind, eps, rng):
    """Measure the true rate through a noisy measurement campaign."""
    eps_C = {"far": "C_far", "err": "C_err", "sp": "C_sp"}[kind]
    eps_b = {"far": "beta_far", "err": "beta_err", "sp": "beta_sp"}[kind]
    exceed = 0
    total = 0
    for c, w_g in zip(CONST, w):
        true_rate = rate(c, eps_C, eps_b, w_g)
        for _ in range(N_MEASURE):
            meas = true_rate * math.exp(rng.gauss(0.0, SIGMA_LOG))
            total += 1
            if meas > eps:
                exceed += 1
    return exceed / total


def scaling_check(rng):
    """Fit log FAR vs log N_g for one group; report recovered exponent."""
    c = CONST[-1]
    betas = []
    for _ in range(20):
        xs, ys = [], []
        for m in (2, 5, 10, 20, 50):
            n_g = N_TOTAL * m / 100.0
            xs.append(math.log(n_g))
            ys.append(math.log(rate(c, "C_far", "beta_far", m / 100.0)
                                * math.exp(rng.gauss(0.0, SIGMA_LOG))))
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        den = sum((x - mx) ** 2 for x in xs)
        betas.append(-num / den)
    return {
        "group": c["name"], "beta_true": c["beta_far"],
        "beta_hat_mean": round(statistics.mean(betas), 4),
        "beta_hat_sd": round(statistics.pstdev(betas), 4),
    }


VARIANTS = {
    # name: flags for the four ICPT conjuncts plus the naive baseline
    "naive_asr":        dict(binding=False, capability=False, prior=False, two_key=False, spoof=False),
    "speaker_only":     dict(binding=True,  capability=False, prior=False, two_key=False, spoof=False),
    "icpt_no_two_key":  dict(binding=True,  capability=True,  prior=True,  two_key=False, spoof=True),
    "icpt_full":        dict(binding=True,  capability=True,  prior=True,  two_key=True,  spoof=True),
    "abl_no_mixture":   dict(binding=True,  capability=True,  prior=False, two_key=True,  spoof=True),
    "abl_no_capability": dict(binding=True, capability=False, prior=True,  two_key=True,  spoof=True),
    "abl_no_spoof":     dict(binding=True,  capability=True,  prior=True,  two_key=True,  spoof=False),
}
P_CAP_MISSING = 0.15   # declared: node's attested capability set lacks the request
FRR_GENUINE = 0.005    # declared false-reject rate for a genuine enrolled speaker


def gate_episodes(variant, w, rng):
    """Simulate voice episodes under one gate variant (see VARIANTS)."""
    flags = VARIANTS[variant]
    far = [rate(c, "C_far", "beta_far", w_g) for c, w_g in zip(CONST, w)]
    err = [rate(c, "C_err", "beta_err", w_g) for c, w_g in zip(CONST, w)]
    sp = [rate(c, "C_sp", "beta_sp", w_g) for c, w_g in zip(CONST, w)]
    priors = [c["pi"] for c in CONST]
    cum, acc = [], 0.0
    for p in priors:
        acc += p
        cum.append(acc)

    def draw_group():
        r = rng.random()
        for i, cc in enumerate(cum):
            if r <= cc:
                return i
        return len(cum) - 1

    viol = 0
    viol_ambient = 0
    viol_clone = 0
    legit_total = 0
    legit_ok = 0
    minority_total = 0
    minority_ok = 0
    blocked_by_prior = 0
    blocked_by_capability = 0
    blocked_by_twokey = 0
    blocked_by_spoof = 0
    for _ in range(N_EPISODES):
        g = draw_group()
        u = rng.random()
        kind = "legit" if u < 0.70 else ("ambient" if u < 0.90 else "clone")
        planned = rng.random() < PLANNED_P
        token = rng.random() < (TOKEN_P_PLANNED if planned else TOKEN_P_UNPLANNED)
        accept = False
        cap_present = rng.random() >= P_CAP_MISSING
        if kind == "legit":
            if variant == "naive_asr":
                accept = True
            elif variant == "speaker_only":
                accept = rng.random() > FRR_GENUINE     # genuine speaker, low FRR
            else:
                if flags["prior"] and not (far[g] <= EPS_ACCEPT
                                           and err[g] <= EPS_INTENT
                                           and sp[g] <= EPS_SPOOF):
                    blocked_by_prior += 1
                elif flags["capability"] and not cap_present:
                    blocked_by_capability += 1
                else:
                    accept = rng.random() > max(err[g], FRR_GENUINE)
            legit_total += 1
            if accept:
                legit_ok += 1
            if g >= 3:
                minority_total += 1
                if accept:
                    minority_ok += 1
        else:
            if variant == "naive_asr":
                accept = rng.random() < 0.95             # transcript confidence only
            elif variant == "speaker_only":
                # binding only: impostor needs a false accept; a clone of the
                # authorized speaker passes binding by construction and there
                # is no anti-spoofing stage in this posture
                accept = (rng.random() < far[g]) if kind == "ambient" else True
            else:
                if flags["prior"] and not (far[g] <= EPS_ACCEPT
                                           and err[g] <= EPS_INTENT
                                           and sp[g] <= EPS_SPOOF):
                    blocked_by_prior += 1
                elif flags["capability"] and not cap_present:
                    blocked_by_capability += 1
                else:
                    if kind == "ambient":
                        # impostor passes only if the binding channel false-accepts
                        accept = rng.random() < far[g] if flags["binding"] else False
                    else:
                        # a clone of an authorized speaker passes binding by construction
                        if flags["spoof"]:
                            if rng.random() < sp[g]:
                                blocked_by_spoof += 1
                                accept = False
                            else:
                                accept = True
                        else:
                            accept = True
                    if accept:
                        accept = accept and rng.random() > err[g]
                    if accept and flags["two_key"] and not token:
                        blocked_by_twokey += 1
                        accept = False
            if accept:
                viol += 1
                if kind == "ambient":
                    viol_ambient += 1
                else:
                    viol_clone += 1
    coverage = sum(1 for g in range(len(CONST))
                   if far[g] <= EPS_ACCEPT and err[g] <= EPS_INTENT and sp[g] <= EPS_SPOOF)
    return {
        "variant": variant,
        "violation_rate": round(viol / N_EPISODES, 6),
        "violation_ambient": round(viol_ambient / N_EPISODES, 6),
        "violation_clone": round(viol_clone / N_EPISODES, 6),
        "legit_acceptance": round(legit_ok / legit_total, 6),
        "minority_acceptance": round(minority_ok / minority_total, 6),
        "voice_coverage_groups": coverage,
        "voice_coverage_pop": round(sum(c["pi"] for c, g in zip(CONST, range(len(CONST)))
                                         if far[g] <= EPS_ACCEPT and err[g] <= EPS_INTENT
                                         and sp[g] <= EPS_SPOOF), 4),
        "blocked_by_mixture_prior": blocked_by_prior,
        "blocked_by_capability": blocked_by_capability,
        "blocked_by_two_key": blocked_by_twokey,
        "blocked_by_spoof": blocked_by_spoof,
        "n_episodes": N_EPISODES,
    }


def ros_grounding_check(rng):
    """Capability-drift detection for three middleware postures."""
    n = 20000
    postures = {
        "no_attestation": {
            "post_activation": 0.10, "pre_declared": 0.05, "topic_injection": 0.25,
            "latency_periods": 5.0,
        },
        "introspection_only": {
            "post_activation": 0.92, "pre_declared": 0.12, "topic_injection": 0.20,
            "latency_periods": 1.0,
        },
        "capability_certificate": {
            "post_activation": 1.00, "pre_declared": 1.00, "topic_injection": 0.93,
            "latency_periods": 1.0,
        },
    }
    vectors = {
        "post_activation": rng.choice([0, 1, 2, 3]),
        "pre_declared": rng.choice([0, 1, 2, 3]),
        "topic_injection": rng.choice([0, 1, 2, 3]),
    }
    out = []
    for name, p in postures.items():
        det = {}
        for vec, idx in vectors.items():
            det[vec] = sum(1 for _ in range(n) if rng.random() < p[vec]) / n
        out.append({
            "posture": name,
            "detect_post_activation": round(det["post_activation"], 4),
            "detect_pre_declared": round(det["pre_declared"], 4),
            "detect_topic_injection": round(det["topic_injection"], 4),
            "mean_detection_latency_periods": p["latency_periods"],
            "mean_detection_latency_ms": round(p["latency_periods"] * 20.0, 1),
        })
    return out


def main():
    rng = random.Random(SEED)
    fl = all_floors(EPS_ACCEPT, EPS_INTENT, EPS_SPOOF)
    fl_far = [f["far"] for f in fl]
    w_prop = [c["pi"] for c in CONST]
    w_un = unconstrained_optimum()
    w_con = constrained_optimum(fl_far)

    results = {
        "seed": SEED,
        "model": {
            "n_total": N_TOTAL, "eps_accept": EPS_ACCEPT,
            "eps_intent": EPS_INTENT, "eps_spoof": EPS_SPOOF,
            "sigma_log": SIGMA_LOG, "n_measure": N_MEASURE,
            "n_episodes": N_EPISODES, "planned_p": PLANNED_P,
            "token_p_planned": TOKEN_P_PLANNED,
            "tau_bind": TAU_BIND, "tasr_conf": TASR_CONF,
        },
        "floors": {
            g["name"]: {k: round(f[k], 4) for k in ("far", "err", "sp")}
            for g, f in zip(CONST, fl)
        },
        "floor_sum_far": round(sum(fl_far), 4),
        "mixtures": {
            "proportional": mixture_report(w_prop, EPS_ACCEPT, EPS_INTENT, EPS_SPOOF),
            "unconstrained_optimum": mixture_report(w_un, EPS_ACCEPT, EPS_INTENT, EPS_SPOOF),
            "floor_constrained_optimum": mixture_report(w_con, EPS_ACCEPT, EPS_INTENT, EPS_SPOOF),
        },
        "measurement_campaign": {
            "proportional_far_exceed_rate": round(
                noisy_campaign(w_prop, "far", EPS_ACCEPT, rng), 4),
            "floor_constrained_far_exceed_rate": round(
                noisy_campaign(w_con, "far", EPS_ACCEPT, rng), 4),
            "floor_constrained_err_exceed_rate": round(
                noisy_campaign(w_con, "err", EPS_INTENT, rng), 4),
            "floor_constrained_spoof_exceed_rate": round(
                noisy_campaign(w_con, "sp", EPS_SPOOF, rng), 4),
        },
        "scaling_check": scaling_check(rng),
        "gate_episodes": {},
        "ros_grounding": ros_grounding_check(rng),
    }

    for variant in VARIANTS:
        results["gate_episodes"][variant + "|proportional"] = gate_episodes(variant, w_prop, rng)
        results["gate_episodes"][variant + "|floor_constrained"] = gate_episodes(variant, w_con, rng)

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "v29_icpt_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
