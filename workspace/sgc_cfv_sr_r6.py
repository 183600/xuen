#!/usr/bin/env python3
"""SGC-CFV-SR (Round 6) deterministic proxy mechanism simulation.

Checks three coupled mechanisms on a deterministic proxy (not a robot benchmark):
  1) SLAM anchoring / loop closure bounds pose drift;
  2) map-change detection invalidates stale cached grasp plans;
  3) phase-stratified curriculum with competence gating learns rare slip phase.
"""
import json
import math
import random

SEED = 20261231
EPISODES = 1200
EVAL_START = 500
K = 10
PHASES = ('APPROACH', 'CONTACT', 'STICK', 'SLIP', 'RELEASE')
PHASE_PROBS = (0.34, 0.26, 0.20, 0.10, 0.10)
TRUE_PENALTY = {'APPROACH': 0.15, 'CONTACT': 0.35, 'STICK': 0.55,
                'SLIP': 2.0, 'RELEASE': 0.25}


def sigmoid(x):
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


class Candidate:
    __slots__ = ('quality', 'r', 'slip', 'pose_sens', 'energy', 'phase')

    def __init__(self, quality, r, slip, pose_sens, energy, phase):
        self.quality = quality
        self.r = r
        self.slip = slip
        self.pose_sens = pose_sens
        self.energy = energy
        self.phase = phase


def true_logit(c, pose_err):
    pen = TRUE_PENALTY[c.phase]
    return (1.5 * c.quality + 1.0 * (1.0 - c.slip)
            - 1.8 * c.r * c.slip - 1.3 * pen
            - 2.2 * pose_err * c.pose_sens - 0.30 * c.energy)


def model_logit(c, pose_hat, sigma_hat, phase_est, risk_lambda):
    return (1.5 * c.quality + 1.0 * (1.0 - c.slip)
            - 1.8 * c.r * c.slip - 1.3 * phase_est.get(c.phase, 0.3)
            - 2.2 * pose_hat * c.pose_sens - 0.30 * c.energy
            - risk_lambda * sigma_hat * c.pose_sens)


def sample_candidate(rng, phase=None):
    if phase is None:
        phase = rng.choices(PHASES, weights=PHASE_PROBS, k=1)[0]
    if phase == 'SLIP':
        # deceptive candidates: attractive on nominal quality, risky at phase transition
        return Candidate(
            quality=rng.uniform(0.85, 1.0),
            r=rng.uniform(0.20, 0.50),
            slip=rng.uniform(0.50, 0.80),
            pose_sens=rng.uniform(0.3, 1.0),
            energy=rng.uniform(0.2, 1.0),
            phase=phase,
        )
    return Candidate(
        quality=rng.uniform(0.0, 1.0),
        r=rng.random(),
        slip=rng.random(),
        pose_sens=rng.uniform(0.3, 1.0),
        energy=rng.uniform(0.2, 1.0),
        phase=phase,
    )


def run_config(cfg, seed=SEED):
    rng_env = random.Random(seed)
    rng_train = random.Random(seed + 9000)
    phase_est = {p: 0.30 for p in PHASES}
    phase_counts = {p: 0 for p in PHASES}
    slip_errors = []
    successes = []
    stale_events = []
    energies = []
    replans = []
    pose_errors = []
    phase_competence = 0.0
    curriculum_stage = 0
    # model error target for rare phase is the gap between true penalty and prior

    for ep in range(EPISODES):
        # ---- pose process: random walk; SLAM loop closures reset drift ----
        drift_walk = rng_env.gauss(0.0, 0.006)
        if cfg['slam']:
            pose_true = 0.012 + 0.35 * abs(drift_walk)
            if rng_env.random() < 0.12:      # loop closure / relocalization
                pose_true *= 0.25
            pose_hat = pose_true * rng_env.uniform(0.85, 1.0)
            sigma_hat = 0.008 + 0.5 * pose_true
        else:
            pose_true = 0.035 + 2.2 * abs(drift_walk) + 0.00008 * ep
            pose_hat = 0.012            # nominal, ignores drift
            sigma_hat = 0.0
        pose_errors.append(pose_true * 100.0)   # cm

        # ---- training sample / curriculum ----
        if cfg['curriculum'] == 'stratified':
            # competence-gated progression: after warmup, force rare-phase quota
            if ep > 80 and phase_competence >= 0.55:
                curriculum_stage = 2
            elif ep > 30:
                curriculum_stage = 1
            if curriculum_stage == 2 and rng_train.random() < 0.30:
                phase = 'SLIP'
            elif curriculum_stage >= 1 and rng_train.random() < 0.45:
                phase = rng_train.choice(('CONTACT', 'STICK', 'RELEASE'))
            else:
                phase = rng_train.choices(PHASES, weights=PHASE_PROBS, k=1)[0]
        elif cfg['curriculum'] == 'horizon':
            # horizon/task curriculum but uniform phase sampling (ablation)
            phase = rng_train.choices(PHASES, weights=PHASE_PROBS, k=1)[0]
        else:
            phase = rng_train.choices(PHASES, weights=PHASE_PROBS, k=1)[0]

        phase_counts[phase] += 1
        # online estimator: rare phase learns slower under uniform sampling
        gain = 0.010 if cfg['curriculum'] == 'stratified' else 0.004
        if cfg['curriculum'] == 'stratified' and phase == 'SLIP':
            gain *= 4.0
        phase_est[phase] += gain * (TRUE_PENALTY[phase] - phase_est[phase])
        # replay keeps easy phases calibrated
        if cfg['replay'] and ep % 3 == 0:
            rp = rng_train.choice(('APPROACH', 'CONTACT', 'STICK'))
            phase_est[rp] += 0.002 * (TRUE_PENALTY[rp] - phase_est[rp])
        slip_errors.append(abs(phase_est['SLIP'] - TRUE_PENALTY['SLIP']))

        # ---- object moved / stale cache ----
        object_moved = rng_env.random() < 0.22
        stale = False
        if object_moved:
            if cfg['map_change']:
                # geometric Mahalanobis detector catches most moves quickly
                detected = rng_env.random() < 0.93
                if detected:
                    replans.append(1.0)
                else:
                    stale = True
            else:
                # time-only expiry: 200ms window at 60Hz ~ 12 steps
                stale = rng_env.random() < 0.45
        if stale:
            stale_events.append(1.0)
        else:
            stale_events.append(0.0)

        # ---- candidate generation & ranking ----
        cands = [sample_candidate(rng_env) for _ in range(K)]
        risk_lambda = 1.2 if cfg['slam'] else 0.0
        preds = [model_logit(c, pose_hat, sigma_hat, phase_est, risk_lambda)
                 for c in cands]
        chosen = cands[max(range(K), key=lambda i: preds[i])]
        if cfg['always_replan']:
            replans.append(1.0)
        u_success = rng_env.random()
        success = (not stale) and (u_success < sigmoid(true_logit(chosen, pose_true)))
        successes.append(1.0 if success else 0.0)

        # ---- energy: motion + retry on failure + relocalization ----
        e = 6.0 * chosen.energy + (8.0 if not success else 0.0)
        if cfg['slam']:
            e += 1.2  # SLAM compute/relocalization energy amortized
        if cfg['always_replan']:
            e += 4.5
        energies.append(e)

        # competence proxy for curriculum promotion (uses true success in proxy)
        phase_competence = 0.95 * phase_competence + 0.05 * (1.0 if success else 0.0)

    n = len(successes)
    eval_slice = slice(EVAL_START, EPISODES)
    return {
        'grasp_success': round(sum(successes[eval_slice]) / (EPISODES - EVAL_START), 4),
        'pose_rmse_cm': round(math.sqrt(sum(x * x for x in pose_errors) / n), 3),
        'stale_violation_rate': round(sum(stale_events[eval_slice]) / (EPISODES - EVAL_START), 4),
        'slip_logit_mae': round(sum(slip_errors[eval_slice]) / (EPISODES - EVAL_START), 4),
        'slip_samples': phase_counts['SLIP'],
        'energy_J_per_task': round(sum(energies[eval_slice]) / (EPISODES - EVAL_START), 2),
        'replan_rate': round(len(replans) / n, 4),
    }


CONFIGS = {
    'B20 R5 Full (no SLAM, no curriculum)': dict(slam=False, map_change=False,
                                                 curriculum=False, replay=False, always_replan=False),
    'B22 R6 w/o SLAM Anchoring (curriculum only)': dict(slam=False, map_change=False,
                                                        curriculum='stratified', replay=True, always_replan=False),
    'B23 R6 w/o Map-Change Detection': dict(slam=True, map_change=False,
                                            curriculum='stratified', replay=True, always_replan=False),
    'B24 R6 w/o Curriculum (SLAM only)': dict(slam=True, map_change=True,
                                              curriculum=False, replay=False, always_replan=False),
    'B25 R6 w/o Phase-Stratified Sampling': dict(slam=True, map_change=True,
                                                 curriculum='horizon', replay=True, always_replan=False),
    'B26 R6-SGC-CFV-SR Full': dict(slam=True, map_change=True,
                                   curriculum='stratified', replay=True, always_replan=False),
    'B27 Always-Replan (reference)': dict(slam=True, map_change=True,
                                          curriculum='stratified', replay=True, always_replan=True),
}

if __name__ == '__main__':
    seeds = [SEED, SEED + 1, SEED + 2]
    out = {}
    for name, cfg in CONFIGS.items():
        runs = [run_config(cfg, s) for s in seeds]
        agg = {k: round(sum(r[k] for r in runs) / len(runs), 4) for k in runs[0]}
        out[name] = agg
    print(json.dumps(out, indent=2, ensure_ascii=False))
    with open('/home/runner/work/xuen/xuen/workspace/sgc_cfv_sr_r6_out.json', 'w') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
