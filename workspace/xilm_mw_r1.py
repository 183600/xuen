import math
import random
import statistics

K = 5
O = 4
N_AGENTS = 4
STEPS = 12
TRIALS = 400
SEED = 20261230

PRIOR = [0.22, 0.18, 0.25, 0.20, 0.15]
EMISSION = [
    [0.55, 0.25, 0.12, 0.08],
    [0.15, 0.55, 0.20, 0.10],
    [0.10, 0.15, 0.55, 0.20],
    [0.08, 0.12, 0.20, 0.60],
    [0.25, 0.08, 0.10, 0.57],
]

T_LOCAL = 0.05
T_EXPL = 0.02
T_SERIAL = 0.03
T_NET = 0.30
T_FUSE = 0.04
T_SUB = 0.01
MSG_HEADER = 16
MSG_FLOAT = 4

TRIGGER_KL = 0.15
HEARTBEAT = 3
EARLY_H = 0.65
EARLY_MAXP = 0.75
EARLY_MIN_STEP = 1
EARLY_AGREE_MIN = 2
USE_TRUST = True
DROP_P = 0.20


def normalize(log_scores):
    m = max(log_scores)
    ex = [math.exp(s - m) for s in log_scores]
    z = sum(ex)
    return [v / z for v in ex]


def entropy(p):
    return -sum(v * math.log(v + 1e-12) for v in p if v > 0)


def kl(p, q):
    return sum(v * math.log((v + 1e-12) / (q[i] + 1e-12)) for i, v in enumerate(p) if v > 0)


def js(p, q):
    m = [0.5 * (p[i] + q[i]) for i in range(len(p))]
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def log_belief(b):
    return [math.log(v + 1e-12) for v in b]


def explain_metrics(contrib, margin):
    if abs(margin) < 1e-9:
        return None
    total_abs = sum(abs(v) for _, v in contrib) + 1e-12
    ordered = sorted(contrib, key=lambda x: -abs(x[1]))
    top1_flip = 1.0 if (margin + ordered[0][1]) * margin <= 0 else 0.0
    top2_suff = 1.0 if sum(v for _, v in ordered[:2]) * margin > 0 else 0.0
    bottom_flip = 1.0 if (margin + ordered[-1][1]) * margin <= 0 else 0.0
    return {
        "complete_err": abs(sum(v for _, v in contrib) - margin),
        "top1_share": abs(ordered[0][1]) / total_abs,
        "top2_suff": top2_suff,
        "top1_flip": top1_flip,
        "bottom_flip": bottom_flip,
    }


def choose_obs(true_phi, rng):
    r = rng.random()
    c = 0.0
    for o, p in enumerate(EMISSION[true_phi]):
        c += p
        if r <= c:
            return o
    return O - 1


def run_episode(rng, mode, drop_prob=0.0, adversary=False):
    true_phi = rng.choices(range(K), weights=PRIOR)[0]
    log_obs = [[0.0] * K for _ in range(N_AGENTS)]
    last_pub = [None] * N_AGENTS
    cache = [None] * N_AGENTS
    trust = [[1.0] * N_AGENTS for _ in range(N_AGENTS)]
    lat = []
    lat_total = []
    bytes_sent = 0
    correct = []
    final_correct = []
    counts = {"pub": 0, "early": 0, "fuse": 0, "agent_steps": 0}
    explain = {"top1_share": [], "top2_suff": [], "top1_flip": [], "bottom_flip": [], "complete_err": []}
    malicious_phi = (true_phi + 2) % K

    for step in range(STEPS):
        local_beliefs = []
        for i in range(N_AGENTS):
            obs = choose_obs(true_phi, rng)
            for phi in range(K):
                log_obs[i][phi] += math.log(EMISSION[phi][obs] + 1e-12)
            score = [math.log(PRIOR[phi]) + log_obs[i][phi] for phi in range(K)]
            local_beliefs.append(normalize(score))

        new_msgs = {}
        pub_flags = [False] * N_AGENTS
        for i in range(N_AGENTS):
            if mode == "baseline":
                do_pub = True
            else:
                lp = last_pub[i]
                do_pub = (step == 0 or lp is None or step % HEARTBEAT == 0 or kl(local_beliefs[i], lp) > TRIGGER_KL)
            if do_pub:
                pub_flags[i] = True
                counts["pub"] += 1
                if adversary and i == 0:
                    payload = [0.02 / (K - 1)] * K
                    payload[malicious_phi] = 0.98
                else:
                    payload = local_beliefs[i]
                if rng.random() >= drop_prob:
                    new_msgs[i] = payload
                last_pub[i] = payload
                bytes_sent += MSG_HEADER + K * MSG_FLOAT

        for i, payload in new_msgs.items():
            cache[i] = payload

        for i in range(N_AGENTS):
            counts["agent_steps"] += 1
            lb = local_beliefs[i]
            own_pub_lat = (T_SERIAL * K + T_NET) if pub_flags[i] else 0.0
            t = T_LOCAL * K + own_pub_lat
            sources = [("prior", 1.0, [math.log(p) for p in PRIOR]),
                       ("obs", 1.0, log_obs[i])]
            peer_weights = {}
            early = False

            if mode == "baseline":
                peer_weights = {j: 1.0 for j in range(N_AGENTS) if j != i}
                t += T_SUB * K * (N_AGENTS - 1) + T_FUSE * K * (N_AGENTS - 1)
            else:
                t += T_EXPL * K
                lb_top = max(range(K), key=lambda k: lb[k])
                agree = 0
                for j in range(N_AGENTS):
                    if j == i:
                        continue
                    pj = cache[j] if cache[j] is not None else PRIOR
                    if max(range(K), key=lambda k: pj[k]) == lb_top:
                        agree += 1
                early = (step >= EARLY_MIN_STEP and entropy(lb) < EARLY_H
                         and max(lb) > EARLY_MAXP and agree >= EARLY_AGREE_MIN)
                if early:
                    counts["early"] += 1
                else:
                    counts["fuse"] += 1
                    t += T_SUB * K * (N_AGENTS - 1) + T_FUSE * K * (N_AGENTS - 1)
                    peer_weights = {
                        j: (max(0.05, trust[i][j]) if USE_TRUST else 1.0)
                        for j in range(N_AGENTS) if j != i
                    }

            fused_log = [math.log(PRIOR[k]) + log_obs[i][k] for k in range(K)]
            for j, wj in peer_weights.items():
                peer = cache[j] if cache[j] is not None else PRIOR
                for k in range(K):
                    fused_log[k] += wj * math.log(peer[k] + 1e-12)
                sources.append((f"peer{j}", wj, log_belief(peer)))
            fused = normalize(fused_log)

            pred = max(range(K), key=lambda k: fused[k])
            correct.append(1.0 if pred == true_phi else 0.0)
            if step == STEPS - 1:
                final_correct.append(1.0 if pred == true_phi else 0.0)

            if mode == "xilm":
                order = sorted(range(K), key=lambda k: -fused[k])
                top, second = order[0], order[1]
                contrib = [(name, w * (lb_log[top] - lb_log[second])) for name, w, lb_log in sources]
                margin = sum(v for _, v in contrib)
                em = explain_metrics(contrib, margin)
                if em is not None:
                    for key, val in em.items():
                        explain[key].append(val)
                if USE_TRUST and not early:
                    for j in peer_weights:
                        peer = cache[j] if cache[j] is not None else PRIOR
                        agreement = 1.0 - js(lb, peer) / math.log(2)
                        if max(lb) > 0.60:
                            trust[i][j] = max(0.05, min(1.0, 0.75 * trust[i][j] + 0.25 * agreement))

            t_dec = t - (T_EXPL * K if mode == "xilm" else 0.0)
            lat.append(t_dec)
            lat_total.append(t)

    return {
        "acc": sum(correct) / len(correct),
        "final_acc": sum(final_correct) / len(final_correct),
        "lat": sum(lat) / len(lat),
        "lat_total": sum(lat_total) / len(lat_total),
        "p95": sorted(lat)[int(0.95 * (len(lat) - 1))],
        "p95_total": sorted(lat_total)[int(0.95 * (len(lat_total) - 1))],
        "bytes": bytes_sent / N_AGENTS,
        "pub_rate": counts["pub"] / counts["agent_steps"],
        "early_rate": counts["early"] / counts["agent_steps"],
        "explain": explain,
    }


def aggregate(episodes):
    keys = ["acc", "final_acc", "lat", "lat_total", "p95", "p95_total", "bytes", "pub_rate", "early_rate"]
    out = {k: statistics.mean(e[k] for e in episodes) for k in keys}
    ex = {}
    for k in ["top1_share", "top2_suff", "top1_flip", "bottom_flip", "complete_err"]:
        vals = []
        for e in episodes:
            vals.extend(e["explain"][k])
        ex[k] = statistics.mean(vals) if vals else 0.0
    out["explain"] = ex
    return out


def make_run(mode, n_trials=TRIALS, drop_prob=0.0, adversary=False):
    rng = random.Random(SEED + (0 if mode == "baseline" else 17) + (31 if adversary else 0))
    eps = [run_episode(rng, mode, drop_prob=drop_prob, adversary=adversary) for _ in range(n_trials)]
    return aggregate(eps)


if __name__ == "__main__":
    results = {}
    results["B1_baseline"] = make_run("baseline")
    results["B2_xilm"] = make_run("xilm")
    results["B1_drop20"] = make_run("baseline", drop_prob=DROP_P)
    results["B2_drop20"] = make_run("xilm", drop_prob=DROP_P)
    results["B1_adversary"] = make_run("baseline", adversary=True)
    results["B2_adversary"] = make_run("xilm", adversary=True)

    for name, r in results.items():
        print(f"{name}: acc={r['acc']:.4f} final_acc={r['final_acc']:.4f} lat={r['lat']:.3f}ms lat_total={r['lat_total']:.3f}ms p95={r['p95']:.3f}ms p95_total={r['p95_total']:.3f}ms bytes/agent={r['bytes']:.1f} pub_rate={r.get('pub_rate',1):.2f} early_rate={r.get('early_rate',0):.2f}")
        if name.startswith("B2"):
            ex = r["explain"]
            print(f"   explain: complete_err={ex['complete_err']:.2e} top1_share={ex['top1_share']:.3f} top2_suff={ex['top2_suff']:.3f} top1_flip={ex['top1_flip']:.3f} bottom_flip={ex['bottom_flip']:.3f}")
    b = results["B1_baseline"]
    x = results["B2_xilm"]
    print(f"decision_latency_reduction={(1 - x['lat']/b['lat'])*100:.1f}% total_latency_reduction={(1 - x['lat_total']/b['lat_total'])*100:.1f}% comm_reduction={(1 - x['bytes']/b['bytes'])*100:.1f}%")
