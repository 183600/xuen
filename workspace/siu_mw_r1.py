#!/usr/bin/env python3
"""SIU-MW: 社会影响与可用性感知的意图中间件仿真（零第三方依赖，纯标准库）。

对比方法:
  DIM_MW         : 第 6 轮基线（单层信念、固定广播、无可用性闭环）
  SIU_MW         : 双层信念 + 社会影响 + 羊群防护 + 可用性感知通信策略
  SIU_no_social  : 消融：无社会影响，仅保留可用性感知通信
  SIU_no_usab    : 消融：保留社会影响与防护，但通信固定
  SIU_no_guard   : 消融：保留社会影响与可用性，但去掉羊群防护

说明：所有数值为模型内代理指标，用于算法机制对比；人类可用性主实验方案见产物区。
"""
import math, random, statistics, time

K = 5
MEANS = [-2.0, -1.0, 0.0, 1.0, 2.0]
PRIOR = [1.0 / K] * K
EPS = 1e-12
U_MIN = 0.72


def norm(v):
    s = sum(v)
    return [x / s for x in v] if s > EPS else list(v)


def mul(a, b):
    return norm([x * y for x, y in zip(a, b)])


def entropy(p):
    return -sum(x * math.log(x + EPS) for x in p if x > EPS)


def js(p, q):
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return entropy(m) - 0.5 * entropy(p) - 0.5 * entropy(q)


def likelihood(y, sigma):
    l = [math.exp(-0.5 * ((y - mu) / sigma) ** 2) for mu in MEANS]
    return norm(l)


def log_linear_mix(beliefs, weights):
    logs = [0.0] * K
    wsum = sum(weights)
    if wsum <= EPS:
        return list(PRIOR)
    for b, w in zip(beliefs, weights):
        ww = w / wsum
        for k in range(K):
            logs[k] += ww * math.log(b[k] + EPS)
    return norm([math.exp(x) for x in logs])


class Middleware:
    def __init__(self, n, loss=0.20, ttl=2):
        self.n = n
        self.loss = loss
        self.ttl = ttl
        self.cache = {}
        self.bytes = 0.0

    def publish(self, src, msg, rng, redundant=False, rate_human=1.0,
                human_idx=0, force_human=False):
        eff_loss = self.loss * (0.55 if redundant else 1.0)
        for dst in range(self.n):
            if dst == src:
                continue
            if dst == human_idx and not force_human \
                    and rng.random() > rate_human:
                continue
            if rng.random() < eff_loss:
                continue
            payload = K * (0.4 + (0.3 * msg[4] if dst == human_idx else 0.0))
            self.cache[(src, dst)] = (msg, 0)
            self.bytes += payload

    def tick(self):
        dead = []
        for key, (msg, age) in self.cache.items():
            if age >= self.ttl:
                dead.append(key)
            else:
                self.cache[key] = (msg, age + 1)
        for key in dead:
            del self.cache[key]

    def received(self, dst):
        out = {}
        for (src, d), (msg, age) in self.cache.items():
            if d == dst and age <= self.ttl:
                out[src] = msg
        return out


class Sim:
    def __init__(self, method, seed, T=384, n=4):
        self.method = method
        self.rng = random.Random(seed)
        self.T = T
        self.n = n
        self.human = 0
        self.kappa = [0.05, 0.04, 0.05, 0.95]
        self.chi = [0.60, 0.60, 0.60, 0.60]
        self.sigma_base = [1.55, 1.45, 1.65, 1.95]
        self.imb = Middleware(n, loss=0.20, ttl=4 if method != "DIM_MW" else 3)
        self.mu_usab = 0.6
        self.nu_bw = 0.05
        self.budget = 0.95
        self.rate = 1.0
        self.verbosity = 1
        self.qos = 1
        self.metrics = {k: [] for k in [
            "reliability", "joint", "herding", "usability", "load",
            "trust_cal", "predictability", "override", "rate", "social_error"]}

    def comm_config(self, u_now, uncertainty):
        options = [(0.20, 0, 0), (0.20, 1, 0), (0.35, 0, 0),
                   (0.35, 1, 1), (0.55, 1, 1), (0.55, 2, 1),
                   (0.80, 1, 1), (0.80, 2, 2), (1.00, 1, 1),
                   (1.00, 2, 2)]
        best, best_obj = None, 1e18
        n_peers = self.n - 1
        u_need = max(0.0, (uncertainty - 0.30) / 0.70)
        for (r, v, q) in options:
            if uncertainty > 0.80 and r < 0.35:
                continue
            payload_w = 0.4 + 0.3 * v
            comm_h = n_peers * r * K * payload_w
            pred_load = min(1.0, 0.12 + 0.160 * n_peers * r * payload_w
                            + 0.04 * max(0, v - 1) + 0.03 * uncertainty)
            pred_total_bytes = 0.8 * (self.n * max(0, self.n - 2) * K * 0.4
                                      + self.n * r * K * payload_w)
            pred_effi = max(0.0, 1.0 - pred_total_bytes / 100.0)
            pred_pred = min(1.0, 0.62 + 0.25 * (1 - r) + 0.08 * v)
            pred_trust = min(1.0, max(0.0, 0.52 + 0.14 * v
                                      + 0.10 * (1 - uncertainty)))
            info_q = 1.0 - 0.45 * (1.0 - r) * u_need
            pred_eff = max(0.0, 0.20 + 0.45 * (1 - pred_load)
                           + 0.35 * info_q)
            u_pred = (0.24 * pred_eff + 0.14 * pred_effi + 0.14 * pred_pred
                      + 0.20 * (1 - pred_load) + 0.28 * pred_trust)
            penalty = self.mu_usab * max(0.0, U_MIN - u_pred)
            penalty += self.nu_bw * max(0.0, r * payload_w - self.budget)
            stale_penalty = 4.0 * max(0.0, uncertainty - 0.45) * (1.0 - r) \
                            + 0.15 * (1.0 - r)
            score = 0.30 * (comm_h / 10.0) + penalty + stale_penalty
            if score < best_obj:
                best_obj, best = score, (r, v, q, u_pred, comm_h)
        return best

    def run(self):
        n = self.n
        prior = list(PRIOR)
        p = [list(prior) for _ in range(n)]
        e = [list(prior) for _ in range(n)]
        d = [list(prior) for _ in range(n)]
        trust = [[0.0 if i == j else 0.5 for j in range(n)]
                 for i in range(n)]
        trust_h = 0.55
        recent_success = [0.60] * 20
        recent_agent_success = [0.60] * 20
        load = 0.22
        prev_display = list(prior)
        prev_u = 0.78
        prev_pred = 1.0
        prev_trust_cal = 0.75
        seg_len = 32
        true_phi = self.rng.randrange(K)
        total_bytes = 0.0
        last_step_bytes = 0.0

        for t in range(self.T):
            if t % seg_len == 0:
                true_phi = self.rng.randrange(K)
                p = [list(prior) for _ in range(n)]
                e = [list(prior) for _ in range(n)]
                d = [list(prior) for _ in range(n)]
                prev_display = list(prior)
            seg_t = t % seg_len
            sigma_human = self.sigma_base[self.human] + 1.30 * load \
                          + 0.18 * max(0, self.verbosity - 1)
            # 1. 稀疏部分观测：每步只有部分 agent 获得信息性观测，社会化共享因此必要
            for i in range(n):
                p_obs = 0.26 if i == self.human else 0.34
                if self.rng.random() > p_obs:
                    continue
                sigma = sigma_human if i == self.human else self.sigma_base[i]
                y = MEANS[true_phi] + self.rng.gauss(0.0, sigma)
                if i == 2 and (t // seg_len) % 3 == 1 and seg_t < 26:
                    y += 2.6  # 偶发偏置信队友：社会影响可能被误导
                p[i] = mul(p[i], likelihood(y, sigma))
            hs = [entropy(x) / math.log(K) for x in p]
            global_unc = 0.5 * statistics.mean(hs) + 0.5 * max(hs)
            h_human = entropy(p[self.human]) / math.log(K)
            # 2. 规范社会影响（表达信念）与带防护的本地决策信念
            received = [self.imb.received(i) for i in range(n)]
            for i in range(n):
                peers = [j for j in range(n) if j != i and j in received[i]]
                if self.method in ("DIM_MW", "SIU_no_social"):
                    e[i] = list(p[i])
                    d[i] = list(p[i])
                    continue
                kappa_eff = self.kappa[i]
                if self.method != "SIU_no_guard":
                    # 上一轮自洽间隙大 => 规范性顺从自我衰减，抑制羊群
                    own_gap = js(p[i], e[i])
                    kappa_eff *= math.exp(-2.5 * max(0.0, own_gap - 0.02))
                beliefs = [p[i]] + [received[i][j][0] for j in peers]
                e_weights = [1.0 - kappa_eff]
                for j in peers:
                    peer_gap = received[i][j][2] if self.method != "SIU_no_guard" else 0.0
                    guard_j = math.exp(-2.0 * max(0.0, peer_gap - 0.02))
                    e_weights.append(kappa_eff * trust[i][j] * guard_j)
                e[i] = log_linear_mix(beliefs, e_weights)
                if not peers:
                    d[i] = list(p[i])
                    continue
                beliefs = [p[i]]
                chi = self.chi[i]
                weights = [1.0 - chi]
                peer_w = [trust[i][j] for j in peers]
                sw = sum(peer_w)
                for j, pw in zip(peers, peer_w):
                    beliefs.append(received[i][j][0])
                    weights.append(chi * (pw / sw if sw > EPS
                                          else 1.0 / len(peers)))
                d[i] = log_linear_mix(beliefs, weights)
            if self.method == "DIM_MW":
                for i in range(n):
                    peers = [j for j in range(n) if j != i and j in received[i]]
                    if not peers:
                        d[i] = list(p[i])
                        continue
                    beliefs = [p[i]] + [received[i][j][0] for j in peers]
                    weights = [1.0] * len(beliefs)
                    d[i] = log_linear_mix(beliefs, weights)
                e = [list(p[i]) for i in range(n)]

            deltas = [js(p[i], e[i]) for i in range(n)]
            herding = sum(1 for i in range(n)
                          if p[i].index(max(p[i])) == true_phi
                          and e[i].index(max(e[i])) != true_phi) / n
            social_error = sum(1 for i in range(n)
                               if p[i].index(max(p[i])) == true_phi
                               and d[i].index(max(d[i])) != true_phi) / n
            # 3. 可用性闭环：基于上一轮状态的当前可用性
            actual_recent = statistics.mean(recent_agent_success[-20:])
            trust_cal = max(0.0, 1.0 - abs(trust_h - actual_recent))
            predictability = max(0.0, min(1.0, prev_pred))
            effect = max(0.0, min(1.0, 0.30 + 0.45 * (1 - load)
                                 + 0.25 * (1 - h_human)))
            effi = max(0.0, 1.0 - last_step_bytes / 100.0)  # 通信效率代理
            u_now = (0.24 * effect + 0.14 * effi + 0.14 * predictability
                     + 0.20 * (1 - load) + 0.28 * trust_cal)
            # 4. 中间件通信策略
            if self.method in ("DIM_MW", "SIU_no_usab"):
                rate, verb, qos = 1.0, 1, 1
                u_pred, comm_pred = u_now, (n - 1) * rate * K * 0.7
            else:
                rate, verb, qos, u_pred, comm_pred = self.comm_config(
                    u_now, global_unc)
                self.mu_usab = max(0.0, self.mu_usab + 0.08 * (U_MIN - u_now))
                payload_w = 0.4 + 0.3 * verb
                self.nu_bw = max(0.0, self.nu_bw
                                 + 0.05 * (rate * payload_w - self.budget))
            self.rate, self.verbosity, self.qos = rate, verb, qos
            if max(deltas) > 0.20 or (self.method != "DIM_MW" and trust_cal < 0.45):
                qos = max(qos, 1)
            # 5. 发布与缓存推进
            self.imb.tick()
            forced = (t % seg_len == 0) or (h_human > 0.62)
            for i in range(n):
                wire = p[i] if self.method not in ("DIM_MW", "SIU_no_social") else e[i]
                msg = (wire, 1.0 - entropy(wire) / math.log(K),
                       deltas[i], u_now, verb, qos, t)
                self.imb.publish(i, msg, self.rng, redundant=(rate >= 0.99),
                                 rate_human=rate, human_idx=self.human,
                                 force_human=forced)
            step_bytes = self.imb.bytes
            total_bytes += step_bytes
            last_step_bytes = step_bytes
            self.imb.bytes = 0.0
            # 6. 共享控制池：不确定者进入共享池借用队友信念；可用性低时收缩
            tau = 0.42 + 0.52 * global_unc
            if self.method not in ("DIM_MW", "SIU_no_usab"):
                tau -= 0.26 * max(0.0, U_MIN - u_now)
            tau = max(0.08, min(0.95, tau))
            pool = [i for i in range(n)
                    if (1.0 - entropy(p[i]) / math.log(K)) < tau]
            # 7. 各 agent 执行：池内用社会融合信念，池外用私有信念
            actions = []
            override = 0
            for i in range(n):
                conf_p = 1.0 - entropy(p[i]) / math.log(K)
                if i in pool and conf_p < tau:
                    belief_used = d[i]
                    if i == self.human and \
                            max(range(K), key=lambda k: p[i][k]) != \
                            max(range(K), key=lambda k: d[i][k]) and \
                            self.rng.random() < (0.16 + 0.45 * load
                                                 + 0.40 * max(0.0, 0.45 - trust_h)):
                        belief_used = p[i]
                        override = 1
                else:
                    belief_used = p[i]
                actions.append(max(range(K), key=lambda k: belief_used[k]))
            succ_i = [1.0 if a == true_phi else 0.0 for a in actions]
            success = statistics.mean(succ_i)
            joint = 1.0 if all(x > 0.5 for x in succ_i) else 0.0
            recent_agent_success.append(success)
            recent_success.append(success)
            # 8. 更新负载、信任校准、可预测性与交互信任
            vol = js(prev_display, e[self.human]) / math.log(2)
            n_in = (n - 1) * rate
            payload_w = 0.4 + 0.3 * verb
            load = 0.13 + 0.160 * n_in * payload_w + 0.14 * vol \
                   + 0.04 * max(0, verb - 1) - 0.03 * override
            load = max(0.05, min(1.0, load))
            lr = 0.050 + 0.028 * verb
            trust_h = max(0.0, min(1.0, trust_h + lr * (actual_recent - trust_h)
                                    + 0.010 * verb * (1 - abs(trust_h - actual_recent))))
            prev_display = list(e[self.human])
            prev_pred = max(0.0, min(1.0, 1.0 - vol))
            prev_trust_cal = trust_cal
            for i in range(n):
                own_ok = 1.0 if actions[i] == true_phi else -1.0
                for j in range(n):
                    if i == j:
                        continue
                    agree = 1.0 if max(range(K), key=lambda k: p[j][k]) == \
                        max(range(K), key=lambda k: p[i][k]) else -1.0
                    trust[i][j] = max(0.05, min(0.95,
                        trust[i][j] + 0.010 * own_ok * agree))
            # 指标
            self.metrics["reliability"].append(success)
            self.metrics["joint"].append(joint)
            self.metrics["herding"].append(herding)
            self.metrics["load"].append(load)
            self.metrics["trust_cal"].append(trust_cal)
            self.metrics["predictability"].append(predictability)
            self.metrics["override"].append(override)
            self.metrics["rate"].append(rate)
            self.metrics["social_error"].append(social_error)
            self.metrics["usability"].append(u_now)
        self.metrics["bytes"] = total_bytes / self.T
        return self.metrics


def summarize(method, seeds=40, T=384):
    keys = ["reliability", "joint", "herding", "usability", "load",
            "trust_cal", "predictability", "override", "rate", "social_error", "bytes"]
    agg = {k: [] for k in keys}
    for s in range(seeds):
        m = Sim(method, seed=1000 + s, T=T).run()
        for k in keys:
            agg[k].append(m[k] if k == "bytes" else statistics.mean(m[k]))
    out = {k: statistics.mean(v) for k, v in agg.items()}
    out["se"] = {k: (statistics.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else 0.0)
                 for k, v in agg.items()}
    return out


if __name__ == "__main__":
    t0 = time.time()
    methods = ["DIM_MW", "SIU_MW", "SIU_no_social", "SIU_no_usab", "SIU_no_guard"]
    results = {m: summarize(m) for m in methods}
    print("=" * 70)
    print("SIU-MW simulation | seeds=40 T=384 K=5 n=4(1 human) loss=20%")
    print("=" * 70)
    header = ("method           rel    joint  herd   usab   load   tcal"
              "   pred   ovr    KB/step")
    print(header)
    print("-" * len(header))
    for m in methods:
        r = results[m]
        print("{:<16} {:.3f}  {:.3f}  {:.3f}  {:.3f}  {:.3f}  {:.3f}"
              "  {:.3f}  {:.3f}  {:6.1f}".format(
                  m, r["reliability"], r["joint"], r["herding"], r["usability"],
                  r["load"], r["trust_cal"], r["predictability"],
                  r["override"], r["bytes"]))
    print("\nsocial_error (private correct but fused decision wrong):")
    for m in methods:
        print("  {:<14} {:.4f}".format(m, results[m]["social_error"]))
    print("\nSIU_MW vs DIM_MW (mean ± SE):")
    for k in ["reliability", "joint", "usability", "trust_cal",
              "override", "herding", "bytes"]:
        print("  {:<13} SIU={:.4f}±{:.4f}  DIM={:.4f}±{:.4f}".format(
            k, results["SIU_MW"][k], results["SIU_MW"]["se"][k],
            results["DIM_MW"][k], results["DIM_MW"]["se"][k]))
    print("\nablations (reliability / usability / herding):")
    for m in ["SIU_no_social", "SIU_no_usab", "SIU_no_guard"]:
        r = results[m]
        print("  {:<14} {:.3f} / {:.3f} / {:.3f}".format(
            m, r["reliability"], r["usability"], r["herding"]))
    print("\nelapsed {:.2f}s".format(time.time() - t0))
