"""GAIT-LOOP-ROL-ETHOS-SRT / BP v3 synthetic validation harness.

Three declared, never-fitted stress tests for the round-2 inspiration words
(sim-to-real transfer, multimodal large model):
  A. Sim-to-real proprioceptive residual + adaptive conformal calibration.
  B. Multimodal human-intent grounding under modality corruption / visual shift.
  C. Slow-fast semantic-token staleness gating.

All parameters are declared synthetic choices; numbers are mechanism checks,
not benchmark evidence.
"""
import json
import math
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "srt_mm_results.json")


# ---------------------------------------------------------------------------
# Experiment A: sim-to-real residual + adaptive conformal calibration
# ---------------------------------------------------------------------------
def ref_traj(t):
    amp = [0.45, 0.40, 0.50, 0.35]
    phase = [0.0, 1.2, 2.4, 0.6]
    w = 2.0 * math.pi * 2.0
    feats = []
    for j in range(4):
        q = amp[j] * math.sin(w * t + phase[j])
        qd = amp[j] * w * math.cos(w * t + phase[j])
        qdd = -amp[j] * w * w * math.sin(w * t + phase[j])
        # normalized features [qdd/50, qd/5, q/0.5]
        feats.append((qdd / 50.0, qd / 5.0, q / 0.5))
    return feats


def percentile(xs, p):
    ys = sorted(xs)
    if not ys:
        return 0.0
    k = (len(ys) - 1) * p
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    if lo == hi:
        return ys[lo]
    return ys[lo] * (hi - k) + ys[hi] * (k - lo)


def run_condition(episodes, cond, sigma_scale=0.05, alpha=0.05,
                  gamma=0.10, tau_safe=0.60, q_init=2.0, scale=0.1):
    theta = [0.0, 0.0, 0.0]
    q = q_init
    n_steps = 0
    sq_all = 0.0
    sq_late = 0.0
    n_late = 0
    covered = 0
    covered_late = 0
    q_sum = 0.0
    unsafe = 0
    missed = 0
    flagged = 0
    for ep in episodes:
        theta = [0.0, 0.0, 0.0]
        P = [1.0, 1.0, 1.0]
        for t, gap, noise in ep:
            dI, db, dK = gap
            # true residual in normalized feature coordinates
            feats = ref_traj(t)
            y = 0.0
            phi_sum = [0.0, 0.0, 0.0]
            for f in feats:
                f1, f2, f3 = f
                y += (dI * 50.0) * f1 + (db * 5.0) * f2 + (dK * 0.5) * f3
                phi_sum[0] += f1
                phi_sum[1] += f2
                phi_sum[2] += f3
            # average feature per joint so residual is comparable to noise
            y = scale * (y / 4.0) + noise
            phi = [v / 4.0 for v in phi_sum]

            if cond in ("res_aci", "res_fixed"):
                pred = theta[0] * phi[0] + theta[1] * phi[1] + theta[2] * phi[2]
                err = y - pred
                norm = sum(v * v for v in phi) + 1e-6
                for k in range(3):
                    theta[k] += 0.05 * err * phi[k] / norm
            else:
                pred = 0.0
                err = y - pred

            s = abs(err) / sigma_scale
            if cond in ("aci", "res_aci"):
                q = max(0.2, q + gamma * ((1.0 if s > q else 0.0) - alpha))
            q_use = q if cond in ("aci", "res_aci") else q_init

            sq_all += err * err
            if t >= 280:
                sq_late += err * err
                n_late += 1
            cov = 1.0 if s <= q_use else 0.0
            covered += cov
            if t >= 100:
                covered_late += cov
            if abs(err) > tau_safe:
                unsafe += 1
                if cov == 0.0:
                    pass
                else:
                    missed += 1
            if cov == 0.0:
                flagged += 1
            q_sum += q_use
            n_steps += 1
    return {
        "rmse_all": math.sqrt(sq_all / max(1, n_steps)),
        "rmse_late": math.sqrt(sq_late / max(1, n_late)),
        "coverage_all": covered / max(1, n_steps),
        "coverage_late": covered_late / max(1, n_steps - 100 * len(episodes)),
        "mean_q": q_sum / max(1, n_steps),
        "unsafe_steps": unsafe,
        "missed_unsafe_rate": missed / max(1, unsafe),
        "flag_rate": flagged / max(1, n_steps),
    }


def exp_sim_to_real():
    rng = random.Random(101)
    # nominal sim calibration: zero gap
    nominal_scores = []
    for _ in range(3000):
        t = rng.uniform(0, 1.0)
        noise = rng.gauss(0.0, 0.05)
        s = abs(noise) / 0.05
        nominal_scores.append(s)
    q_fixed = percentile(nominal_scores, 0.95)

    # domain-randomized calibration
    dr_scores = []
    for _ in range(3000):
        t = rng.uniform(0, 1.0)
        gap = (rng.uniform(0, 0.25), rng.uniform(0, 0.4), rng.uniform(0, 0.3))
        noise = rng.gauss(0.0, 0.05)
        feats = ref_traj(t)
        y = 0.0
        for f in feats:
            y += (gap[0] * 50.0) * f[0] + (gap[1] * 5.0) * f[1] + (gap[2] * 0.5) * f[2]
        y = 0.1 * (y / 4.0) + noise
        dr_scores.append(abs(y) / 0.05)
    q_dr = percentile(dr_scores, 0.95)

    # test episodes: slightly OOD gap + random noise sequence
    test_rng = random.Random(202)
    episodes = []
    for _ in range(60):
        gap = (test_rng.uniform(0.10, 0.30),
               test_rng.uniform(0.20, 0.60),
               test_rng.uniform(0.10, 0.40))
        ep = []
        for t in range(400):
            ep.append((t, gap, test_rng.gauss(0.0, 0.05)))
        episodes.append(ep)

    out = {
        "q_fixed_sim": q_fixed,
        "q_domain_randomized": q_dr,
        "test_gap": "dI~U(0.10,0.30), db~U(0.20,0.60), dK~U(0.10,0.40)",
    }
    configs = [
        ("bp_v2_sim_fixed", "sim_fixed", q_fixed),
        ("domain_randomized_fixed", "dr_fixed", q_dr),
        ("aci_only", "aci", q_fixed),
        ("residual_plus_aci", "res_aci", q_fixed),
    ]
    for name, cond, q0 in configs:
        out[name] = run_condition(episodes, cond, q_init=q0)
    return out


# ---------------------------------------------------------------------------
# Experiment B: multimodal intent grounding
# ---------------------------------------------------------------------------
def fuse_posterior(obs_seq, rels, n_classes=3, exclude=None):
    logp = [0.0] * n_classes
    for m, obs in enumerate(obs_seq):
        if exclude is not None and m == exclude:
            continue
        p = rels[m]
        for o in obs:
            for h in range(n_classes):
                like = p if o == h else (1.0 - p) / (n_classes - 1)
                logp[h] += math.log(max(like, 1e-9))
    mx = max(logp)
    ex = [math.exp(v - mx) for v in logp]
    s = sum(ex)
    return [v / s for v in ex]


def argmax(xs):
    return max(range(len(xs)), key=lambda i: xs[i])


def ece_binary(confs, corrects, bins=10):
    n = len(confs)
    if n == 0:
        return 0.0
    total = 0.0
    for b in range(bins):
        lo = b / bins
        hi = (b + 1) / bins
        idx = [i for i, c in enumerate(confs) if lo <= c < hi or (b == bins - 1 and c <= hi)]
        if not idx:
            continue
        acc = sum(corrects[i] for i in idx) / len(idx)
        conf = sum(confs[i] for i in idx) / len(idx)
        total += len(idx) / n * abs(acc - conf)
    return total


def make_episodes(n_ep, scenario, seed=303):
    rng = random.Random(seed)
    eps = []
    for _ in range(n_ep):
        h = rng.randrange(3)
        base = [0.85, 0.80, 0.75] if scenario == "nominal" else [0.55, 0.80, 0.75]
        rels = list(base)
        corrupted = [False, False, False]
        if rng.random() < 0.30:
            rels[1] = 0.20
            corrupted[1] = True
        if rng.random() < 0.20:
            rels[2] = 0.20
            corrupted[2] = True
        if rng.random() < 0.15:
            rels[0] = min(rels[0], 0.25)
            corrupted[0] = True
        obs_seq = []
        for m in range(3):
            obs = []
            for _t in range(5):
                if rng.random() < rels[m]:
                    obs.append(h)
                else:
                    wrong = [c for c in range(3) if c != h]
                    obs.append(rng.choice(wrong))
            obs_seq.append(obs)
        eps.append((h, rels, obs_seq, any(corrupted)))
    return eps


def eval_mm(eps, method, gate=False, gate_conf=0.80, gate_incons=0.45):
    rels_hat = [0.85, 0.80, 0.75]
    n = len(eps)
    acc = 0
    accepted = 0
    correct_accepted = 0
    abstained = 0
    corr_detected = 0
    corr_total = 0
    confs = []
    corrects = []
    for h, rels, obs_seq, corrupted in eps:
        if method == "vision_only":
            post = fuse_posterior([obs_seq[0]], [rels_hat[0]])
        elif method == "fixed_fusion":
            post = fuse_posterior(obs_seq, [0.85, 0.80, 0.75])
        else:  # adaptive_fusion / adaptive_gated
            post = fuse_posterior(obs_seq, rels_hat)
            # leave-one-out agreement update of reliability estimates
            for m in range(3):
                loo = fuse_posterior(obs_seq, rels_hat, exclude=m)
                pred_loo = argmax(loo)
                agree = sum(1 for o in obs_seq[m] if o == pred_loo) / len(obs_seq[m])
                rels_hat[m] = (1 - 0.005) * rels_hat[m] + 0.005 * agree
                rels_hat[m] = min(0.95, max(0.34, rels_hat[m]))
        pred = argmax(post)
        maxp = max(post)
        # inconsistency: fraction of all modality observations disagreeing
        # with fused prediction
        incons = sum(1 for obs in obs_seq for o in obs if o != pred) / 15.0
        is_correct = (pred == h)
        acc += 1 if is_correct else 0
        confs.append(maxp)
        corrects.append(1 if is_correct else 0)
        abstain = False
        if gate:
            abstain = (maxp < gate_conf) or (incons > gate_incons)
        if abstain:
            abstained += 1
            if corrupted:
                corr_detected += 1
        else:
            accepted += 1
            if is_correct:
                correct_accepted += 1
        if corrupted:
            corr_total += 1
    return {
        "accuracy": acc / n,
        "coverage": accepted / n,
        "selective_risk": 1.0 - correct_accepted / max(1, accepted),
        "abstain_rate": abstained / n,
        "ece": ece_binary(confs, corrects),
        "corruption_detection": corr_detected / max(1, corr_total),
        "corrupted_episode_rate": corr_total / n,
    }


def exp_multimodal():
    out = {}
    for scenario in ("nominal", "visual_shift"):
        eps = make_episodes(2500, scenario, seed=303)
        out[scenario] = {
            "vision_only": eval_mm(eps, "vision_only"),
            "fixed_fusion": eval_mm(eps, "fixed_fusion"),
            "adaptive_fusion": eval_mm(eps, "adaptive_fusion"),
            "adaptive_gated": eval_mm(eps, "adaptive_fusion", gate=True),
        }
    return out


# ---------------------------------------------------------------------------
# Experiment C: slow-fast semantic token staleness gating
# ---------------------------------------------------------------------------
def sim_staleness(L, D, gated, H_stale=5, n_ep=300, seed=404):
    rng = random.Random(seed)
    unsafe_episodes = 0
    unsafe_decisions = 0
    total_steps = 0
    completed = 0
    times = []
    for _ in range(n_ep):
        x = 0.0
        token = "go"
        token_ts = 0
        windows = []
        tt = rng.uniform(0.2, 1.2)
        while tt < 8.0:
            dur = rng.uniform(0.3, 0.8)
            windows.append((tt, tt + dur))
            tt += dur + rng.uniform(0.5, 1.3)
        had_unsafe = False
        for t in range(500):
            now = t * 0.02
            person_here = any(a <= now <= b for a, b in windows)
            if t % L == 0:
                obs_time = now - D * 0.02
                obs_here = any(a <= obs_time <= b for a, b in windows) if obs_time >= 0 else False
                token = "yield" if obs_here else "go"
                token_ts = t - D
            age = t - token_ts
            if gated and age > H_stale:
                action = "yield"
            else:
                action = token
            if action == "go":
                if person_here:
                    unsafe_decisions += 1
                    had_unsafe = True
                x += 0.02
            total_steps += 1
            if x >= 1.0:
                completed += 1
                times.append(now)
                break
        if had_unsafe:
            unsafe_episodes += 1
    return {
        "unsafe_decision_rate": unsafe_decisions / max(1, total_steps),
        "unsafe_episode_rate": unsafe_episodes / n_ep,
        "completion_rate": completed / n_ep,
        "mean_time_s": st.mean(times) if times else None,
    }


def exp_staleness():
    out = {}
    for L in (1, 2, 5, 10, 25):
        out[f"L_{L}_steps_{int(L*20)}ms"] = {
            "no_gate": sim_staleness(L, D=0, gated=False),
            "gated": sim_staleness(L, D=0, gated=True, H_stale=5),
        }
    return out


def main():
    results = {
        "config": {
            "A_sim_to_real": "4-joint 2 Hz reference; gap dI/db/dK; residual scaled x0.1; noise sigma=0.05; ACI alpha=0.05, gamma=0.10",
            "B_multimodal": "3 classes, 3 modalities, T=5; corruption audio 30%, gesture 20%, vision 15%; visual_shift vision rel 0.85->0.55",
            "C_staleness": "50 Hz crossing task; slow-loop period L, delay D=2 steps (40ms), H_stale=5 steps (100ms); unsafe = move while person present",
            "note": "declared synthetic mechanism checks, not benchmark evidence",
        },
        "sim_to_real": exp_sim_to_real(),
        "multimodal": exp_multimodal(),
        "staleness": exp_staleness(),
    }
    with open(OUT, "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
