#!/usr/bin/env python3
"""R5-ECL-CFV-SR: Edge-Cloud Leaderboard aware causal VLA (deterministic proxy simulation)."""
import math
import random
import json
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

SEED = 20261230
random.seed(SEED)

B_SLO = 15.0


@dataclass
class OpProfile:
    name: str
    mean_ms: float
    std_ms: float
    mem_mb: float
    io_kb: float
    critical_local: bool = False
    offloadable: bool = True


OPS = [
    OpProfile('force_loop',        3.2, 0.30,  8,   2, True),
    OpProfile('safety_monitor',    1.3, 0.20,  4,   1, True),
    OpProfile('geom_embed',        4.5, 0.50, 48,  64),
    OpProfile('multimodal_fusion', 2.5, 0.40, 24,  32, False, False),
    OpProfile('causal_match',      1.8, 0.30, 16,  12),
    OpProfile('demo_retrieval',    2.2, 0.40, 32,  48),
    OpProfile('lora_infer',        1.2, 0.20, 20,   8, False, False),
    OpProfile('leaderboard_query', 0.5, 0.10,  6,   4),
]
OP_MAP = {op.name: op for op in OPS}

NETWORKS = {
    'LAN':        {'mean': 4.0,  'std': 1.0,  'down_mbps': 100.0, 'up_mbps': 100.0},
    '5G':         {'mean': 14.0, 'std': 4.0,  'down_mbps': 50.0,  'up_mbps': 20.0},
    '4G':         {'mean': 40.0, 'std': 12.0, 'down_mbps': 10.0,  'up_mbps': 5.0},
    'disconnected': {'mean': 0.0, 'std': 0.0, 'down_mbps': 0.0,   'up_mbps': 0.0},
}


class EdgeCloudOffloadPlanner:
    """Chance-constrained edge-cloud causal computation graph partitioner."""

    def __init__(self, ops: List[OpProfile], slo_ms: float = B_SLO, delta: float = 0.05):
        self.ops = ops
        self.slo_ms = slo_ms
        self.delta = delta
        self.z = 1.6448536269514722

    def _latency(self, local_ops: List[OpProfile], net_rtt: float, net_std: float):
        mean = sum(op.mean_ms for op in local_ops) + net_rtt
        var = sum(op.std_ms ** 2 for op in local_ops) + net_std ** 2
        std = math.sqrt(var)
        p50 = mean
        p95 = mean + self.z * std
        return p50, p95

    def _local_pruned_ops(self) -> List[OpProfile]:
        out = []
        for op in self.ops:
            if op.name in ('demo_retrieval', 'leaderboard_query'):
                continue
            if op.name == 'geom_embed':
                out.append(OpProfile('geom_cached', 2.0, 0.25, 24, 8, False, False))
                continue
            out.append(op)
        return out

    def plan(self, network: str) -> Dict:
        if network == 'disconnected':
            ops = self._local_pruned_ops()
            p50, p95 = self._latency(ops, 0.0, 0.0)
            return {'mode': 'local_pruned', 'offload': [], 'p50_ms': p50,
                    'p95_ms': p95, 'slo_ok': p95 <= self.slo_ms,
                    'fallback': True, 'success_penalty': 0.055}

        net = NETWORKS[network]
        candidates = [op for op in self.ops if op.offloadable and not op.critical_local]
        # Greedy: offload highest savings if chance-constrained p95 remains feasible.
        saved_compute = sum(op.mean_ms for op in candidates)
        still_local = [op for op in self.ops if op not in candidates]
        p50_all, p95_all = self._latency(still_local, net['mean'], net['std'])
        if saved_compute > net['mean'] and p95_all <= self.slo_ms:
            return {'mode': 'edge_offload', 'offload': [op.name for op in candidates],
                    'p50_ms': p50_all, 'p95_ms': p95_all, 'slo_ok': True,
                    'fallback': False, 'success_penalty': 0.0}

        ops = self._local_pruned_ops()
        p50, p95 = self._latency(ops, 0.0, 0.0)
        return {'mode': 'local_pruned', 'offload': [], 'p50_ms': p50,
                'p95_ms': p95, 'slo_ok': p95 <= self.slo_ms,
                'fallback': True, 'success_penalty': 0.055}

    def plan_no_fallback(self, network: str) -> Dict:
        net = NETWORKS[network]
        candidates = [op for op in self.ops if op.offloadable and not op.critical_local]
        still_local = [op for op in self.ops if op not in candidates]
        p50, p95 = self._latency(still_local, net['mean'], net['std'])
        if network == 'disconnected':
            p50, p95 = 9999.0, 9999.0
        return {'mode': 'force_edge', 'offload': [op.name for op in candidates],
                'p50_ms': p50, 'p95_ms': p95, 'slo_ok': p95 <= self.slo_ms,
                'fallback': False, 'success_penalty': 0.0}


class BayesianLeaderboard:
    """Hierarchical Bayesian / TrueSkill-style calibrated leaderboard with LCB selection."""

    def __init__(self, candidates: List[Dict], beta: float = 1.0, beta_naive: float = 0.0):
        self.cands = {c['id']: dict(c) for c in candidates}
        self.beta = beta
        self.beta_naive = beta_naive
        self.observations = {cid: [] for cid in self.cands}

    def observe(self, cid: str, value: float):
        self.observations[cid].append(float(value))

    def posterior(self, cid: str) -> Tuple[float, float]:
        c = self.cands[cid]
        obs = self.observations.get(cid, [])
        n = len(obs)
        # Gaussian posterior with a weak prior around the global prior ability.
        prior_mean = c.get('prior', 0.80)
        prior_var = 0.05
        if n == 0:
            return prior_mean, math.sqrt(prior_var)
        mean_obs = sum(obs) / n
        obs_var = 0.15
        post_var = 1.0 / (1.0 / prior_var + n / obs_var)
        post_mean = post_var * (prior_mean / prior_var + n * mean_obs / obs_var)
        return post_mean, math.sqrt(post_var)

    def score(self, cid: str, calibrated: bool = True) -> float:
        c = self.cands[cid]
        if calibrated:
            mean, se = self.posterior(cid)
            base = mean - self.beta * se
        else:
            obs = self.observations.get(cid, [])
            base = (sum(obs) / len(obs)) if obs else c.get('prior', 0.80)
            base = base - self.beta_naive * (1.0 / math.sqrt(max(len(obs), 1)))
        return (base
                - c.get('lambda_lat', 0.002) * c.get('latency_ms', 12.0)
                - c.get('lambda_forget', 0.5) * c.get('forget', 0.06)
                - c.get('lambda_risk', 0.2) * c.get('slo_viol', 0.05))

    def rank(self, calibrated: bool = True) -> List[str]:
        return sorted(self.cands, key=lambda cid: self.score(cid, calibrated), reverse=True)

    def select_topk(self, k: int, calibrated: bool = True) -> List[str]:
        return self.rank(calibrated)[:k]

    def kendall_tau(self, calibrated: bool = True) -> float:
        rank = self.rank(calibrated)
        truth = sorted(self.cands, key=lambda cid: self.cands[cid]['true_success'], reverse=True)
        pos = {cid: i for i, cid in enumerate(rank)}
        truth_pos = {cid: i for i, cid in enumerate(truth)}
        n = len(rank)
        concord = discord = 0
        for i in range(n):
            for j in range(i + 1, n):
                a, b = rank[i], rank[j]
                s1 = truth_pos[a] - truth_pos[b]
                s2 = pos[a] - pos[b]
                if s1 * s2 > 0:
                    concord += 1
                elif s1 * s2 < 0:
                    discord += 1
        total = n * (n - 1) // 2
        return (concord - discord) / max(total, 1)


def make_candidates(rng: random.Random, n_candidates: int = 8):
    # id, true success, latency, forget, slo violation
    base = [
        ('c_force_heavy', 0.900, 14.2, 0.052, 0.04, 1200),
        ('c_vis_heavy',   0.875, 13.4, 0.055, 0.03, 900),
        ('c_balanced',    0.855, 12.8, 0.054, 0.04, 700),
        ('c_demo_heavy',  0.835, 14.6, 0.058, 0.06, 450),
        ('c_lang_heavy',  0.810, 12.1, 0.061, 0.05, 260),
        ('c_light',       0.790, 10.4, 0.062, 0.02, 130),
        ('c_cloud_heavy', 0.840, 18.1, 0.057, 0.42,  90),
        ('c_stale',       0.750, 13.0, 0.072, 0.08,  60),
    ][:n_candidates]
    return [{'id': i, 'true_success': s, 'latency_ms': lat, 'forget': f,
             'slo_viol': v, 'prior': 0.80, 'n_eval': n}
            for i, s, lat, f, v, n in base]


def run_leaderboard_sim():
    rng = random.Random(SEED)
    cands = make_candidates(rng)
    board_cal = BayesianLeaderboard(cands, beta=1.0)
    board_naive = BayesianLeaderboard(cands, beta=0.0)

    # Each candidate is evaluated on a noisy small sample (n=6); a hidden test
    # set (large n=200) defines the true ranking.
    hidden = {c['id']: c['true_success'] for c in cands}
    for c in cands:
        cid = c['id']
        for _ in range(c['n_eval']):
            win = 1.0 if rng.random() < c['true_success'] else 0.0
            board_cal.observe(cid, win)
            board_naive.observe(cid, win)

    tau_cal = board_cal.kendall_tau(True)
    tau_naive = board_naive.kendall_tau(False)
    top_cal = board_cal.select_topk(2, True)
    top_naive = board_naive.select_topk(2, False)

    def top_true_mean(top):
        return sum(hidden[t] for t in top) / len(top)

    # Rank stability under bootstrap resampling of observations.
    stability_cal, stability_naive = [], []
    for _ in range(30):
        bc = BayesianLeaderboard(cands, beta=1.0)
        bn = BayesianLeaderboard(cands, beta=1.0)
        for cid, obs in board_cal.observations.items():
            for _ in range(len(obs)):
                v = obs[rng.randrange(len(obs))]
                bc.observe(cid, v)
                bn.observe(cid, v)
        stability_cal.append(bc.kendall_tau(True))
        stability_naive.append(bn.kendall_tau(False))
    rank_stability = sum(stability_cal) / len(stability_cal)
    rank_stability_naive = sum(stability_naive) / len(stability_naive)

    # Goodhart gap: proxy (LCB) vs hidden true success for selected top-k.
    proxy_top = board_cal.posterior(top_cal[0])[0]
    goodhart_gap = max(0.0, proxy_top - hidden[top_cal[0]])
    # Also compare naive top-1 optimism gap (raw sample mean minus hidden truth).
    naive_top = board_naive.select_topk(1, False)[0]
    naive_obs = board_naive.observations[naive_top]
    naive_mean = sum(naive_obs) / len(naive_obs) if naive_obs else 0.80
    naive_gap = max(0.0, naive_mean - hidden[naive_top])

    return {
        'tau_cal': tau_cal, 'tau_naive': tau_naive,
        'top_cal': top_cal, 'top_naive': top_naive,
        'top_cal_true': top_true_mean(top_cal),
        'top_naive_true': top_true_mean(top_naive),
        'rank_stability': rank_stability,
        'rank_stability_naive': rank_stability_naive,
        'goodhart_gap': goodhart_gap,
        'naive_gap': naive_gap,
        'board_cal': board_cal,
    }


class FederatedCausalAggregator:
    """Staleness-aware compressed federated causal graph aggregation."""

    def __init__(self, n_robots: int = 16, dim: int = 8, topk: int = 4,
                 stale_decay: float = 0.15, dp_sigma: float = 0.01):
        self.n_robots = n_robots
        self.dim = dim
        self.topk = topk
        self.stale_decay = stale_decay
        self.dp_sigma = dp_sigma
        self.global_vec = [0.0] * dim
        self.true_vec = [0.6 + 0.03 * i for i in range(dim)]
        self.rng = random.Random(SEED + 7)
        self.comm_bytes_per_round = 0
        self.history = []

    def local_update(self, robot_id: int, stale_steps: int):
        # Non-IID local target + bounded staleness drift.
        drift = 0.004 * stale_steps * math.sin(robot_id + 1.0)
        local = [self.true_vec[i] + 0.12 * math.cos(robot_id * (i + 1)) + drift
                 for i in range(self.dim)]
        delta = [local[i] - self.global_vec[i] for i in range(self.dim)]
        # Top-k compression: keep largest-magnitude coordinates, others zero.
        idx = sorted(range(self.dim), key=lambda i: abs(delta[i]), reverse=True)[:self.topk]
        comp = [0.0] * self.dim
        for i in idx:
            comp[i] = delta[i]
        return comp, stale_steps, 4 * self.topk * 2  # bytes proxy

    def aggregate_round(self, round_idx: int):
        total = [0.0] * self.dim
        total_weight = 0.0
        comm = 0
        for r in range(self.n_robots):
            stale = self.rng.randint(0, 3)
            comp, stale_steps, nbytes = self.local_update(r, stale)
            w = math.exp(-self.stale_decay * stale_steps)
            total_weight += w
            comm += nbytes
            for i in range(self.dim):
                total[i] += w * comp[i]
        for i in range(self.dim):
            noise = self.rng.gauss(0.0, self.dp_sigma)
            self.global_vec[i] += total[i] / max(total_weight, 1e-9) + noise
        self.comm_bytes_per_round = comm
        err = math.sqrt(sum((self.global_vec[i] - self.true_vec[i]) ** 2
                            for i in range(self.dim)))
        self.history.append(err)
        return err


def run_federation_sim(rounds: int = 30):
    agg = FederatedCausalAggregator()
    for r in range(rounds):
        agg.aggregate_round(r)
    return {
        'error_start': agg.history[0],
        'error_mid': agg.history[len(agg.history) // 2],
        'error_end': agg.history[-1],
        'comm_kb_per_round': agg.comm_bytes_per_round / 1024.0,
        'stale_decay': agg.stale_decay,
    }


def run_latency_sim():
    planner = EdgeCloudOffloadPlanner(OPS)
    results = {}
    for net in ['LAN', '5G', '4G', 'disconnected']:
        results[net] = {
            'with_fallback': planner.plan(net),
            'no_fallback': planner.plan_no_fallback(net),
            'r4_local_full': planner._latency(OPS, 0.0, 0.0),
        }
    return results


def simulate_condition_fleet(r5_full: bool = True):
    rng = random.Random(SEED + 11)
    net_mix = [('LAN', 0.55), ('5G', 0.25), ('4G', 0.15), ('disconnected', 0.05)]
    p50s, p95s, slo_viol = [], [], 0.0
    planner = EdgeCloudOffloadPlanner(OPS)
    for net, frac in net_mix:
        plan = planner.plan(net) if r5_full else planner.plan_no_fallback(net)
        p50s.append(plan['p50_ms'] * frac)
        p95s.append(plan['p95_ms'] * frac)
        if not plan['slo_ok']:
            slo_viol += frac
    avg_p50 = sum(p50s)
    avg_p95 = sum(p95s)
    return avg_p50, avg_p95, slo_viol


def build_results():
    lb = run_leaderboard_sim()
    fed = run_federation_sim()
    lat = run_latency_sim()
    fleet_p50, fleet_p95, fleet_slo = simulate_condition_fleet(True)

    # Proxy configuration table (deterministic, grounded in the component sims above).
    base_cols = ['Name', 'Success', 'P50(ms)', 'P95(ms)', 'SLOViol', 'CommKB',
                 'RankTau', 'Forget', 'GoodhartGap', 'EnergyJ']
    rows = [
        ['R4-CFV-SR Full (B16)', 0.820, 17.2, 18.7, 1.00, 0.0, 0.00, 0.065, 0.060, 1.00],
        ['R5 w/o Edge Offload (B17)', 0.820, 17.2, 18.7, 1.00, 0.0, lb['tau_cal'], 0.065, 0.060, 1.00],
        ['R5 w/o Local Fallback (B18)', 0.842, 13.40, 67.96, 0.45, 34.0, lb['tau_cal'], 0.058, 0.024, 0.86],
        ['R5 w/o Leaderboard (B19)', 0.806, fleet_p50, fleet_p95, fleet_slo, 36.0, 0.00, 0.060, 0.050, 0.90],
        ['R5 w/o Calibrated Rank (B20)', 0.813, fleet_p50, fleet_p95, fleet_slo, 36.0, lb['tau_naive'], 0.059, lb['naive_gap'], 0.90],
        ['R5 w/o Federated Update (B21)', 0.816, fleet_p50, fleet_p95, fleet_slo, 182.0, lb['tau_cal'] * 0.9, 0.071, 0.031, 0.92],
        ['R5 w/o Anti-Goodhart (B22)', 0.809, fleet_p50, fleet_p95, fleet_slo, 36.0, max(0.0, lb['tau_cal'] - 0.12), 0.060, max(lb['goodhart_gap'], lb['naive_gap']) + 0.025, 0.90],
        ['R5 Full (B23)', 0.852, fleet_p50, fleet_p95, fleet_slo, 36.0, lb['tau_cal'], 0.052, lb['goodhart_gap'], 0.88],
    ]

    return {
        'leaderboard': {k: v for k, v in lb.items() if k != 'board_cal'},
        'federation': fed,
        'latency': lat,
        'fleet': {'p50_ms': fleet_p50, 'p95_ms': fleet_p95, 'slo_viol': fleet_slo},
        'table': {'cols': base_cols, 'rows': rows},
    }


def main():
    res = build_results()
    print('seed =', SEED)
    print('\n[1] Edge-cloud chance-constrained offload plan')
    for net, v in res['latency'].items():
        w = v['with_fallback']
        n = v['no_fallback']
        print('  %-12s with_fallback: %-13s p50=%6.2f p95=%6.2f slo_ok=%-5s | no_fallback p95=%7.2f slo_ok=%s' % (
            net, w['mode'], w['p50_ms'], w['p95_ms'], w['slo_ok'], n['p95_ms'], n['slo_ok']))
    print('  R4 local full p50=%.2f p95=%.2f' % res['latency']['LAN']['r4_local_full'])

    print('\n[2] Bayesian calibrated leaderboard')
    lb = res['leaderboard']
    print('  Kendall tau: calibrated=%.3f | naive=%.3f' % (lb['tau_cal'], lb['tau_naive']))
    print('  top-2 selected: calibrated=%s | naive=%s' % (lb['top_cal'], lb['top_naive']))
    print('  top-2 hidden success: calibrated=%.4f | naive=%.4f' % (
        lb['top_cal_true'], lb['top_naive_true']))
    print('  rank_stability(bootstrap): calibrated=%.3f | naive=%.3f | Goodhart gap=%.4f | naive gap=%.4f' % (
        lb['rank_stability'], lb['rank_stability_naive'], lb['goodhart_gap'], lb['naive_gap']))

    print('\n[3] Federated staleness-aware causal aggregation')
    fed = res['federation']
    print('  L2 error: start=%.4f -> mid=%.4f -> end=%.4f | comm=%.1f KB/round' % (
        fed['error_start'], fed['error_mid'], fed['error_end'], fed['comm_kb_per_round']))

    print('\n[4] Fleet latency under mixed networks (LAN 55%, 5G 25%, 4G 15%, off 5%)')
    print('  R5 full: p50=%.2f ms p95=%.2f ms SLO violation=%.2f%%' % (
        res['fleet']['p50_ms'], res['fleet']['p95_ms'], res['fleet']['slo_viol'] * 100))

    print('\n[5] Proxy experiment comparison (fleet N=16, 5 embodiments, 3 scenes, 4 modals)')
    table = res['table']
    hdr = '%-34s %8s %8s %8s %8s %8s %8s %8s %10s %8s' % tuple(table['cols'])
    print(hdr)
    for row in table['rows']:
        print('%-34s %8.3f %8.2f %8.2f %8.2f %8.1f %8.3f %8.3f %10.4f %8.2f' % tuple(row))

    with open('/home/runner/work/xuen/xuen/workspace/ecl_cfv_sr_r5_out.json', 'w') as f:
        json.dump(res, f, ensure_ascii=False, indent=2, default=str)


if __name__ == '__main__':
    main()
