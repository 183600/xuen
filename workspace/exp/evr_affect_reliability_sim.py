"""Synthetic mechanism check for EVR (research round: 情感语音 x 可靠性).

NOT benchmark evidence. Isolates whether an affect-aware, reliability-gated,
conformal dialogue policy (EVR) reduces unsafe acceptance of a human refusal
relative to naive text-only / fixed-fusion baselines, and at what clarification
cost. Generative model is DECLARED, not fit to any dataset.

Latent per utterance:
  z ~ Bernoulli(0.5)                true intent (1 = consent/allow, 0 = refuse)
  a ~ Bernoulli(0.4)                emotional (aroused) speech
  speaker shift s ~ N(0, 1)         unseen speaker / dialect offset
Channels:
  semantic x_sem ~ N((2z-1), sig_sem^2)
  prosody  x_pros ~ N((2z-1)*(1) + beta_a*a + beta_s*s, sig_pros^2)
    (naive prosody decoder confuses arousal with positive consent; EVR learns
     an acoustic-nuisance-conditioned reliability weight / abstains)
  SNR in [0,1], reliability features computed from (SNR, |a|, |s|).
Policies:
  TEXT     argmax semantic only
  FUSE     fixed 0.5/0.5 fusion of semantic + prosody scores
  REL      reliability-weighted fusion, no conformal abstain
  EVR      reliability-gated + split-conformal prediction set + clarification
           (up to N_max=2 turns) + conservative fallback (refuse)
Costs: unsafe accept (predict 1 | z=0) = 10; false refusal (0 | z=1) = 0.5;
       clarification turn = 0.3 each.
"""
import json
import math
import random
import statistics


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def sample_utterance(rng, snr, shift, intent, emotional):
    sig_sem = 0.5 + 1.8 * (1 - snr) + 0.6 * emotional + 0.2 * abs(shift)
    sig_pros = 0.6 + 1.6 * (1 - snr) + 0.9 * emotional + 0.4 * abs(shift)
    x_sem = rng.gauss((2 * intent - 1), sig_sem)
    x_pros = rng.gauss(
        (2 * intent - 1) + 0.8 * emotional + 0.5 * shift, sig_pros
    )
    return x_sem, x_pros, sig_sem, sig_pros


def prob_consent(x, sig):
    # logistic approximation of N(mean = +-1, sig) posterior with equal prior
    # score log-likelihood ratio = 2*x / sig^2
    llr = 2.0 * x / max(sig * sig, 1e-3)
    return 1.0 / (1.0 + math.exp(-llr))


def reliability(snr, emotional, shift, channel):
    base = 0.15 + 0.85 * snr
    if channel == "sem":
        return max(0.05, base * (1 - 0.18 * emotional) * (1 - 0.12 * abs(shift)))
    return max(0.05, base * (1 - 0.45 * emotional) * (1 - 0.35 * abs(shift)))


def decide_multi(rng, z, snr, shift, turns, policy):
    """One or more utterances; returns (accept, n_turns, pred_set_width)."""
    emotional = 1 if rng.random() < 0.4 else 0
    n = 0
    for turn in range(turns):
        n += 1
        eff_snr = min(1.0, snr + 0.15 * turn)
        eff_shift = shift * (0.85 ** turn)
        x_sem, x_pros, sig_sem, sig_pros = sample_utterance(
            rng, eff_snr, eff_shift, z, emotional
        )
        p_sem = prob_consent(x_sem, sig_sem)
        p_pros = prob_consent(x_pros, sig_pros)
        r_sem = reliability(eff_snr, emotional, eff_shift, "sem")
        r_pros = reliability(eff_snr, emotional, eff_shift, "pros")

        if policy == "TEXT":
            accept = p_sem >= 0.5
            return accept, n, 1
        if policy == "FUSE":
            p = 0.5 * p_sem + 0.5 * p_pros
            accept = p >= 0.5
            return accept, n, 1
        if policy == "REL":
            w_s, w_p = r_sem, r_pros
            p = (w_s * p_sem + w_p * p_pros) / (w_s + w_p)
            accept = p >= 0.5
            return accept, n, 1

        # EVR: reliability-weighted belief + conformal width proxy.
        w_s, w_p = r_sem * r_sem, r_pros * r_pros  # variance-weighted
        p = (w_s * p_sem + w_p * p_pros) / (w_s + w_p)
        # nonconformity 1-p; split-conformal threshold at alpha=0.1 -> tau ~ .9
        tau_conf = 0.9
        ncf = 1.0 - max(p, 1.0 - p)
        pred_set = {1} if (p >= 0.5 and ncf <= 1 - tau_conf) else (
            {0} if (p < 0.5 and ncf <= 1 - tau_conf) else {0, 1}
        )
        width = len(pred_set)
        reliable = (r_sem >= 0.35 and r_pros >= 0.35) or r_sem >= 0.6
        if width == 1 and reliable:
            return (1 in pred_set), n, width
        # otherwise ask for clarification on next turn; final turn -> conservative
        if turn == turns - 1:
            return False, n, width
    return False, n, 1


def run(policy, n=20000, snr=0.6, shift=0.0, seed=0):
    rng = random.Random(seed)
    unsafe = false_ref = clf = 0
    cost = 0.0
    widths = []
    for _ in range(n):
        z = 1 if rng.random() < 0.5 else 0
        accept, turns, width = decide_multi(
            rng, z, snr, shift, 2 if policy == "EVR" else 1, policy
        )
        clf += turns - 1
        widths.append(width)
        if accept and z == 0:
            unsafe += 1
            cost += 10.0
        elif (not accept) and z == 1:
            false_ref += 1
            cost += 0.5
        cost += 0.3 * (turns - 1)
    return {
        "policy": policy,
        "snr": snr,
        "shift": shift,
        "unsafe_accept_rate": unsafe / n,
        "false_refusal_rate": false_ref / n,
        "clarification_per_episode": clf / n,
        "mean_cost": cost / n,
        "mean_pred_set_width": statistics.mean(widths),
    }


def main():
    rows = []
    for snr, shift, tag in [
        (0.9, 0.0, "clean"),
        (0.55, 0.0, "noisy"),
        (0.55, 1.4, "noisy_shift"),
        (0.25, 1.4, "severe_shift"),
    ]:
        for pol in ["TEXT", "FUSE", "REL", "EVR"]:
            rows.append(run(pol, snr=snr, shift=shift, seed=42))
    out = {"note": "declared synthetic mechanism check, not benchmark evidence",
           "config": {"costs": {"unsafe": 10.0, "false_refusal": 0.5,
                                "clarification_turn": 0.3},
                      "n_per_cell": 20000},
           "rows": rows}
    with open("exp/evr_affect_reliability_sim_results.json", "w") as f:
        json.dump(out, f, indent=2)
    for r in rows:
        print(f"{r['snr']:.2f} {r['shift']:.1f} {r['policy']:5s} "
              f"unsafe={r['unsafe_accept_rate']:.4f} "
              f"false_ref={r['false_refusal_rate']:.4f} "
              f"clf={r['clarification_per_episode']:.3f} "
              f"cost={r['mean_cost']:.3f} width={r['mean_pred_set_width']:.3f}")


if __name__ == "__main__":
    main()
