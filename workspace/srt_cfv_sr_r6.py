#!/usr/bin/env python3
"""SRT-CFV-SR (Round 6) proxy mechanism simulation.

Dependency-free mechanism check for sim-to-real gap decomposition,
phase-conditioned residual adaptation, teleoperation-gated shared autonomy,
and information-gain query scheduling. Deterministic proxy, not a robot benchmark.
"""
import json
import math
import random

SEED = 20261230
K = 10
EPISODES = 2000
EVAL_START = 600
CALIB_EPISODES = 400
TELEOP_BUDGET = 120


def sigmoid(x):
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0
            for t in range(i, j + 1):
                r[order[t]] = avg
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    if dx == 0 or dy == 0:
        return 0.0
    return num / (dx * dy)


def true_logit(mu, payload, a, c, r):
    return (1.1 * a + 0.9 * c + 2.0 * (mu - 0.5) * c
            - 0.7 * payload * c + 0.4 * (1.0 - r) * c - 1.6 * r)


def sim_logit(mu_sim, payload, a, c, r):
    # simulator omits the contact-phase transition penalty and adds an
    # optimistic residual on high-transition-risk candidates (systematic gap)
    return (1.1 * a + 0.9 * c + 2.0 * (mu_sim - 0.5) * c
            - 0.7 * payload * c + 0.4 * (1.0 - r) * c + 0.6 * r)


class Candidate:
    __slots__ = ('a', 'c', 'r', 'e', 'true_logit', 'sim_base')

    def __init__(self, a, c, r, e, true_logit, sim_base):
        self.a, self.c, self.r, self.e = a, c, r, e
        self.true_logit = true_logit
        self.sim_base = sim_base


class Agent:
    def __init__(self, cfg):
        self.cfg = cfg
        self.mu_hat = 0.55
        self.theta_global = [0.0]
        self.theta_phase = [0.0, 0.0]  # basis [1, r]
        self.teleop_used = 0

    def basis(self, cand):
        if self.cfg['phase_residual']:
            return [cand.r]
        return []

    def residual(self, cand):
        if self.cfg['phase_residual']:
            return self.theta_phase[0] + self.theta_phase[1] * cand.r
        return self.theta_global[0]

    def corrected_logit(self, cand, payload):
        mu = self.mu_hat if self.cfg['sys_id'] else 0.55
        return sim_logit(mu, payload, cand.a, cand.c, cand.r) + self.residual(cand)

    def update_from_teleop(self, batch):
        # ridge least squares on target z - sim_base(0.55):
        # columns = [1, r, r^2, 1.2*c] (subset per ablation)
        cols = []
        if self.cfg['phase_residual']:
            cols += [1, 2]
        else:
            cols += [1]
        if self.cfg['sys_id']:
            cols += [3]
        rows, ys = [], []
        for cand, payload, z in batch:
            base = sim_logit(0.55, payload, cand.a, cand.c, cand.r)
            feat = {1: 1.0, 2: cand.r, 3: 2.0 * cand.c}
            rows.append([feat[k] for k in cols])
            ys.append(z - base)
        m = len(cols)
        A = [[0.0] * (m + 1) for _ in range(m)]
        ridge = 0.05
        for i in range(m):
            for j in range(m):
                A[i][j] = sum(r[i] * r[j] for r in rows) + (ridge if i == j else 0.0)
            A[i][m] = sum(r[i] * y for r, y in zip(rows, ys))
        # gaussian elimination
        for c in range(m):
            piv = max(range(c, m), key=lambda q: abs(A[q][c]))
            A[c], A[piv] = A[piv], A[c]
            pv = A[c][c]
            if abs(pv) < 1e-9:
                continue
            for j in range(c, m + 1):
                A[c][j] /= pv
            for r_ in range(m):
                if r_ != c and abs(A[r_][c]) > 0:
                    f = A[r_][c]
                    for j in range(c, m + 1):
                        A[r_][j] -= f * A[c][j]
        sol = [A[i][m] for i in range(m)]
        idx = 0
        if self.cfg['phase_residual']:
            self.theta_phase = [clamp(sol[0], -4, 4),
                                clamp(sol[1], -4, 4)]
            idx = 2
        else:
            self.theta_global[0] = clamp(sol[0], -4, 4)
            idx = 1
        if self.cfg['sys_id']:
            self.mu_hat = clamp(0.55 + sol[idx], 0.1, 1.1)


def run_config(cfg, seed=SEED):
    rng = random.Random(seed)
    agent = Agent(cfg)
    buffer = []

    ep_success = []
    ep_spearman = []
    ep_transition_err = []
    ep_interventions = []
    ep_energy = []
    ep_auto = []

    for ep in range(EPISODES):
        mu_true = rng.uniform(0.15, 0.95)
        payload = rng.uniform(0.0, 1.0)
        cands = []
        for _ in range(K):
            a = rng.gauss(0.0, 1.0)
            c = rng.gauss(0.0, 1.0)
            r = rng.random()
            e = rng.uniform(0.5, 1.5)
            cands.append(Candidate(a, c, r, e,
                                   true_logit(mu_true, payload, a, c, r),
                                   sim_logit(0.55, payload, a, c, r)))

        if cfg['mode'] == 'sim_only':
            predicted = [c.sim_base for c in cands]
        else:
            predicted = [agent.corrected_logit(c, payload) for c in cands]
        best_idx = max(range(K), key=lambda i: predicted[i] - 0.03 * cands[i].e)
        chosen = cands[best_idx]

        intervene = False
        gate_prob = 0.0
        budget_left = agent.teleop_used < TELEOP_BUDGET
        if cfg['mode'] == 'always_teleop':
            gate_prob = 1.0
        elif cfg['mode'] == 'no_gate_offline':
            gate_prob = 0.3 if (ep < CALIB_EPISODES and budget_left) else 0.0
        elif cfg['mode'] in ('full', 'no_phase', 'no_sysid') and budget_left:
            if chosen.r > 0.55:
                gate_prob = 0.18
            elif chosen.r > 0.35:
                gate_prob = 0.06
            else:
                gate_prob = 0.01
        elif cfg['mode'] == 'random_query' and budget_left:
            gate_prob = 0.06
        if gate_prob > 0.0 and rng.random() < gate_prob:
            intervene = True

        # collect a real dynamics label whenever teleop is engaged, regardless
        # of whether the corrected action succeeds (separates model learning
        # from execution success)
        if cfg['mode'] == 'always_teleop':
            agent.teleop_used += 1
            chosen_true = max(cands, key=lambda c: c.true_logit)
            success = rng.random() < sigmoid(chosen_true.true_logit + 1.5)
            z_obs = chosen.true_logit + rng.gauss(0.0, 0.25)
            buffer.append((Candidate(chosen.a, chosen.c, chosen.r, chosen.e, 0.0, 0.0),
                           payload, z_obs))
        elif intervene:
            agent.teleop_used += 1
            success = rng.random() < sigmoid(chosen.true_logit + 1.3)
            z_obs = chosen.true_logit + rng.gauss(0.0, 0.25)
            buffer.append((Candidate(chosen.a, chosen.c, chosen.r, chosen.e, 0.0, 0.0),
                           payload, z_obs))
        else:
            success = rng.random() < sigmoid(chosen.true_logit)

        if cfg['mode'] != 'sim_only' and buffer and (
                cfg['mode'] != 'no_gate_offline' or ep < CALIB_EPISODES):
            agent.update_from_teleop(buffer)

        if ep >= EVAL_START:
            ep_success.append(1.0 if success else 0.0)
            ep_interventions.append(1.0 if intervene else 0.0)
            ep_energy.append(chosen.e)
            ep_auto.append(sigmoid(chosen.true_logit))
            true_vals = [c.true_logit for c in cands]
            pred_vals = [c.sim_base if cfg['mode'] == 'sim_only'
                         else agent.corrected_logit(c, payload) for c in cands]
            if ep % 5 == 0:
                ep_spearman.append(spearman(pred_vals, true_vals))
            trans = [c for c in cands if c.r > 0.55]
            if trans:
                errs = [abs(c.true_logit - (c.sim_base if cfg['mode'] == 'sim_only'
                                            else agent.corrected_logit(c, payload)))
                        for c in trans]
                ep_transition_err.append(sum(errs) / len(errs))

    n = max(1, len(ep_success))
    return {
        'real_success': round(sum(ep_success) / n, 4),
        'spearman_rho': round(sum(ep_spearman) / max(1, len(ep_spearman)), 4),
        'transition_logit_err': round(sum(ep_transition_err) / max(1, len(ep_transition_err)), 4),
        'teleop_burden': round(agent.teleop_used / EPISODES, 4),
        'auto_success_expected': round(sum(ep_auto) / n, 4),
        'energy_index': round(sum(ep_energy) / n, 4),
        'mu_hat_final': round(agent.mu_hat, 4),
    }


CONFIGS = {
    'B20 R5 Full (sim-only)': {'mode': 'sim_only', 'sys_id': False, 'phase_residual': False},
    'B22 R6 w/o Shared-Autonomy Gate (offline calib)': {'mode': 'no_gate_offline', 'sys_id': True, 'phase_residual': True},
    'B23 R6 w/o Phase-Conditioned Residual': {'mode': 'no_phase', 'sys_id': True, 'phase_residual': False},
    'B25 R6 w/o Real-to-Sim SysID': {'mode': 'no_sysid', 'sys_id': False, 'phase_residual': True},
    'B26 R6 w/o Info-Gain Query (random teleop)': {'mode': 'random_query', 'sys_id': True, 'phase_residual': True},
    'B28 R6-SRT-CFV-SR Full': {'mode': 'full', 'sys_id': True, 'phase_residual': True},
    'B27 Always-Teleop (reference)': {'mode': 'always_teleop', 'sys_id': False, 'phase_residual': False},
}

if __name__ == '__main__':
    seeds = [SEED, SEED + 1, SEED + 2]
    out = {}
    for name, cfg in CONFIGS.items():
        runs = [run_config(cfg, seed=s) for s in seeds]
        agg = {}
        for key in runs[0]:
            agg[key] = round(sum(r[key] for r in runs) / len(runs), 4)
        out[name] = agg
    print(json.dumps(out, indent=2, ensure_ascii=False))
    with open('/home/runner/work/xuen/xuen/workspace/srt_cfv_sr_r6_out.json', 'w') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
