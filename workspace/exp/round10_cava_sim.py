"""Round-10 toy mechanism check: Contact-Anchored Value Alignment (CAVA).

NOT benchmark evidence. Isolates ONE question about the round-10 proposal:

  A frozen VLA's *visual* value/progress estimate is biased optimistic on
  "silent failures" (lost grasp, missed placement, jammed insertion): the scene
  still looks success-like, so a pure visual success predictor commits to a
  wrong "done". This is exactly the confirmation-bias / hallucinated-progress
  failure documented by ValueFormer / D&A / SAFECAST.

  The proposed fix is NOT a better visual value model. It is a SECOND, physically
  independent channel: a contact/collision event detector (CEC) built from the
  allowed observation channels (vision + proprioception; CoPRE-style torque
  residual on Unitree G1). The contact event acts as an *anchor* that a
  calibrated value gate cannot be talked out of.

Generative model (declared, not fit):
  latent outcome y ~ Bern(p_success)
  failure split: fraction phi_c are "contact-observable" (slip / collision /
      misplacement / jam); the rest are semantic (wrong object, plausible pose)
      and invisible to contact -> honest ceiling.
  visual value v ~ N(0.90, .07)                  if success
                 ~ N(0.84 + ood, .09)             if failure   (optimistic bias)
  contact alarm ~ Bern(f_c)  on success / semantic failure
                ~ Bern(r_c)  on contact-observable failure
  ood >= 0 makes failures look even more success-like (five-axis shift).

Policies at the would-declare-done point:
  visual(tau)   : commit if v>tau else continue (one retry, cost c_t, fix p_retry)
  contact_veto  : same, but an alarm blocks commit and forces a continue
  CAVA(tau)     : an alarm triggers budgeted recovery (cost c_r, fix p_rec, but a
                  false alarm can break a true success with prob p_break);
                  otherwise commit if v>tau else continue
  oracle        : commit iff y==1

Reported: true success rate, silent-failure leak (committed-but-wrong), mean
steps, and score = success - lambda_step * steps. The Goodhart curve (success vs
commit threshold) shows why optimizing the visual proxy alone turns negative and
why the contact anchor bounds the damage, especially under OOD shift.

Run:  PYTHONPATH=<workspace>/.pylibs python3 exp/round10_cava_sim.py
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "round10_cava_results.json")

N_EP = 40000
P_SUCCESS = 0.78
PHI_C = 0.60            # fraction of failures visible to contact
S0 = 40                 # nominal chunks to reach the would-declare-done point
C_T = 12                # cost of one continue/retry
C_R = 18                # cost of contact-triggered recovery
P_RETRY = 0.35          # continue rescues a failure
P_REC = 0.65            # contact-guided recovery rescues a contact-observable fail
P_BREAK = 0.05          # recovery attempt on a (false-alarm) success breaks it
LAMBDA_STEP = 0.002
R_C = 0.82              # CoPRE-reported G1 recall (5.5 N push)
F_C = 0.06              # contact false-alarm rate
TAUS = [round(x, 2) for x in np.arange(0.50, 0.961, 0.02)]


def sample(rng, ood=0.0, r_c=R_C, f_c=F_C, phi_c=PHI_C):
    y = rng.random(N_EP) < P_SUCCESS
    # among failures: contact-observable with prob phi_c
    contact_fail = (~y) & (rng.random(N_EP) < phi_c)
    v = np.where(
        y,
        rng.normal(0.90, 0.07, N_EP),
        rng.normal(0.84 + ood, 0.09, N_EP),
    )
    alarm = np.where(
        contact_fail,
        rng.random(N_EP) < r_c,
        rng.random(N_EP) < f_c,
    )
    return y, contact_fail, v, alarm


def run_policy(y, contact_fail, v, alarm, tau, policy, rng):
    """Return (success, steps, committed, committed_wrong)."""
    success = y.copy()
    steps = np.full(N_EP, S0, dtype=float)

    if policy == "oracle":
        # commit successes; on failures spend the cheapest primitive that can work:
        # contact-guided recovery for contact-observable fails, else a plain retry.
        fail = ~y
        rec = fail & contact_fail
        ret = fail & (~contact_fail)
        steps[rec] += C_R
        steps[ret] += C_T
        success[rec & (rng.random(N_EP) < P_REC)] = True
        success[ret & (rng.random(N_EP) < P_RETRY)] = True
        return success, steps, y, np.zeros(N_EP, dtype=bool)

    high = v > tau

    if policy == "visual":
        cont = ~high
        steps[cont] += C_T
        fixed = cont & (~y) & (rng.random(N_EP) < P_RETRY)
        success[fixed] = True
        committed_wrong = high & (~y)
        return success, steps, high, committed_wrong

    if policy == "contact_veto":
        cont = (~high) | alarm
        steps[cont] += C_T
        # a retry after a contact alarm can still fix a contact failure
        fixed = cont & (~y) & (rng.random(N_EP) < P_RETRY)
        success[fixed] = True
        committed = high & (~alarm)
        committed_wrong = committed & (~y)
        return success, steps, committed, committed_wrong

    if policy == "cava":
        rec = alarm
        cont = (~high) & (~rec)
        steps[cont] += C_T
        fixed = cont & (~y) & (rng.random(N_EP) < P_RETRY)
        success[fixed] = True
        # recovery: fixes contact-observable fails, breaks a fraction of successes
        steps[rec] += C_R
        rec_fix = rec & contact_fail & (rng.random(N_EP) < P_REC)
        success[rec_fix] = True
        rec_break = rec & y & (rng.random(N_EP) < P_BREAK)
        success[rec_break] = False
        committed = high & (~alarm)
        committed_wrong = committed & (~y)
        return success, steps, committed, committed_wrong

    raise ValueError(policy)


def summarize(success, steps, committed, committed_wrong):
    n_commit = max(int(committed.sum()), 1)
    return {
        "success_rate": float(success.mean()),
        "mean_steps": float(steps.mean()),
        "score": float(success.mean() - LAMBDA_STEP * steps.mean()),
        "silent_leak": float(committed_wrong.sum() / n_commit),
        "commit_rate": float(committed.mean()),
    }


def sweep(ood=0.0, r_c=R_C, f_c=F_C, phi_c=PHI_C, seed=1000):
    rng = np.random.default_rng(seed)
    y, contact_fail, v, alarm = sample(rng, ood, r_c, f_c, phi_c)
    rows = {"visual": [], "contact_veto": [], "cava": []}
    for tau in TAUS:
        for pol in rows:
            prng = np.random.default_rng(seed + 7)
            success, steps, committed, wrong = run_policy(
                y, contact_fail, v, alarm, tau, pol, prng)
            rows[pol].append(dict(tau=tau, **summarize(success, steps, committed, wrong)))
    prng = np.random.default_rng(seed + 11)
    o_succ, o_steps, o_comm, o_wrong = run_policy(y, contact_fail, v, alarm, 0.5, "oracle", prng)
    oracle = summarize(o_succ, o_steps, o_comm, o_wrong)
    return rows, oracle, {"p_success": P_SUCCESS, "phi_c": phi_c,
                          "r_c": r_c, "f_c": f_c, "ood": ood}


def best(rows):
    out = {}
    for pol, rs in rows.items():
        b = max(rs, key=lambda r: r["score"])
        out[pol] = dict(b)
    return out


def main():
    result = {}

    base_rows, oracle, meta = sweep()
    result["base"] = {"meta": meta, "best": best(base_rows),
                      "oracle": oracle, "curve": base_rows}

    # Same-threshold comparison (tau = 0.80) to isolate the anchor effect.
    rng = np.random.default_rng(1000)
    y, cf, v, alarm = sample(rng)
    same_tau = {}
    for pol in ("visual", "contact_veto", "cava"):
        prng = np.random.default_rng(1007)
        s, st, c, w = run_policy(y, cf, v, alarm, 0.80, pol, prng)
        same_tau[pol] = dict(tau=0.80, **summarize(s, st, c, w))
    result["same_tau_0.80"] = same_tau

    # OOD shift: failures look more success-like; contact stays physical.
    ood_scan = []
    for ood in (0.0, 0.03, 0.06, 0.10):
        rows, ora, m = sweep(ood=ood, seed=1000 + int(ood * 1000))
        b = best(rows)
        ood_scan.append({"ood": ood, "meta": m, "best": b, "oracle": ora})
    result["ood_scan"] = ood_scan

    # Contact fidelity sweep (recall / false alarm) at best-threshold policy.
    fid = []
    for r_c in (0.5, 0.65, 0.82, 0.95):
        for f_c in (0.02, 0.06, 0.15):
            rows, ora, m = sweep(r_c=r_c, f_c=f_c, seed=2000)
            b = best(rows)
            cava = b["cava"]
            vis = b["visual"]
            fid.append({
                "r_c": r_c, "f_c": f_c,
                "cava_score": cava["score"], "visual_score": vis["score"],
                "gain_pt": 100.0 * (cava["score"] - vis["score"]),
                "cava_success": cava["success_rate"],
                "cava_silent_leak": cava["silent_leak"],
            })
    result["fidelity_scan"] = fid

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "best": result["base"]["best"],
        "oracle": oracle,
        "same_tau": result["same_tau_0.80"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
