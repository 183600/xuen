#!/usr/bin/env python3
"""ANCHOR-HCAA 机制检验（合成生成模型；非基准证据）。

回答的问题：
  在「场景实例状态漂移 + 组合×状态交互（排名随状态翻转）+ 离线先验被注入偏差」
  下，三种排行榜后验的纠偏速度与稳态表现如何排序？

  flat_episode : 回合级 Beta 后验（= UniBot-V1 的 E-Front 扁平版）
  phase_flat   : 相位级 Beta 后验，SR_hat = prod_tau mean(q_hat_tau)，无状态条件化
  hcaa_cond    : 相位级 + 状态分层后验（向任务级收缩）+ 条件化锦标赛（= ANCHOR）

生成模型（声明式，非拟合）：
  相位成功率   q_{k,i,tau}(c) = sigmoid(alpha_{k,i,tau} + delta_{k,i,tau} * z_c)
  状态层 c ∈ {easy, nom, hard}，z = (-1, 0, +1)，层先验随时间漂移
  回合观测：episode 级 y ∈ {0,1}（系统唯一可见）
            相位级代理 z_{e,tau} ∈ {0,1}（仅已执行相位可见，检测噪声 eps）
  相位失败即回合失败（首次失败停机），后续相位不可观测（截断）
  官方分  0.5*SR - 0.2*Lat_n - 0.2*Eng_n - 0.1*Viol
  Lat/Eng 用该组合的完整轨迹标称值（与成败无关），SR/Viol 用回合实测率
"""
import json
import math
import random
import statistics
from collections import defaultdict

TASKS = 12
COMBOS = 8
PHASES = 6
STRATA = 3
Z = (-1.0, 0.0, 1.0)
PHASE_NAMES = ["approach", "align", "engage", "transfer", "place", "retreat"]
LAT_NORM = PHASES * 1.15


def sigmoid(x):
    if x < -30:
        return 1e-13
    if x > 30:
        return 1.0 - 1e-13
    return 1.0 / (1.0 + math.exp(-x))


class Task:
    def __init__(self, rng):
        self.alpha = [[rng.gauss(1.10, 0.40) for _ in range(PHASES)] for _ in range(COMBOS)]
        self.delta = [[rng.gauss(0.0, 0.60) for _ in range(PHASES)] for _ in range(COMBOS)]
        self.vprob = [[rng.uniform(0.0, 0.025) for _ in range(PHASES)] for _ in range(COMBOS)]
        self.lat = [[rng.gauss(1.0, 0.12) for _ in range(PHASES)] for _ in range(COMBOS)]
        self.eng = [[rng.gauss(1.0, 0.12) for _ in range(PHASES)] for _ in range(COMBOS)]

    def q(self, i, tau, c):
        return sigmoid(self.alpha[i][tau] + self.delta[i][tau] * Z[c])

    def true_sr(self, i, c):
        p = 1.0
        for tau in range(PHASES):
            p *= self.q(i, tau, c)
        return p

    def true_viol(self, i, c):
        p = 1.0
        for tau in range(PHASES):
            p *= (1.0 - self.vprob[i][tau] * (1.0 + 0.5 * max(0.0, Z[c])))
        return 1.0 - p

    def true_lat(self, i, c):
        return sum(self.lat[i]) * (1.0 + 0.12 * Z[c])

    def true_eng(self, i, c):
        return sum(self.eng[i]) * (1.0 + 0.12 * Z[c])


def build_tasks(seed):
    rng = random.Random(seed)
    return [Task(rng) for _ in range(TASKS)]


def offline_prior(tasks, rng, bias_tasks):
    prior = {(k, i): tasks[k].true_sr(i, 1) for k in range(TASKS) for i in range(COMBOS)}
    for k in bias_tasks:
        i1, i2 = rng.sample(range(COMBOS), 2)
        prior[(k, i1)], prior[(k, i2)] = prior[(k, i2)], prior[(k, i1)]
    return {key: min(0.98, max(0.02, v + rng.gauss(0.0, 0.02)))
            for key, v in prior.items()}


class Ledger:
    def __init__(self, kappa=30.0, gamma=0.98, n_max=200.0):
        self.kappa, self.gamma, self.n_max = kappa, gamma, n_max
        self.a, self.b = defaultdict(float), defaultdict(float)

    def init(self, key, m):
        self.a[key] = self.kappa * m
        self.b[key] = self.kappa * (1.0 - m)

    def update(self, key, y, w=1.0):
        self.a[key] = self.gamma * self.a[key] + w * y
        self.b[key] = self.gamma * self.b[key] + w * (1.0 - y)
        tot = self.a[key] + self.b[key]
        if tot > self.n_max:
            s = self.n_max / tot
            self.a[key] *= s
            self.b[key] *= s

    def mean(self, key):
        s = self.a[key] + self.b[key]
        return self.a[key] / s if s > 0 else 0.5

    def sd(self, key):
        a, b = self.a[key], self.b[key]
        n = a + b
        return math.sqrt(max(0.0, a * b / (n * n * (n + 1.0)))) if n > 0 else 0.0

    def n(self, key):
        return self.a[key] + self.b[key]


class Policy:
    name = "base"

    def __init__(self, tasks, prior, cfg):
        self.tasks, self.prior, self.cfg = tasks, prior, cfg

    def choose(self, k, c, c_est):
        raise NotImplementedError

    def observe(self, k, i, c, c_est, obs):
        raise NotImplementedError

    def sr_hat(self, k, i, c):
        raise NotImplementedError


class FlatEpisode(Policy):
    """E-Front 扁平版：只用回合级 y 更新每组合一个 Beta。"""

    name = "flat_episode"

    def __init__(self, tasks, prior, cfg):
        super().__init__(tasks, prior, cfg)
        self.led = Ledger()
        for (k, i), m in prior.items():
            self.led.init((k, i), m)
            self.led.init(("v", k, i), 0.05)

    def sr_hat(self, k, i, c):
        return self.led.mean((k, i))

    def choose(self, k, c, c_est):
        best, best_u = 0, -1e9
        for i in range(COMBOS):
            u = (self.led.mean((k, i)) + self.cfg["c_opt"] * self.led.sd((k, i))
                 - 0.5 * self.led.mean(("v", k, i)))
            if u > best_u:
                best, best_u = i, u
        return best

    def observe(self, k, i, c, c_est, obs):
        self.led.update((k, i), obs["y"])
        self.led.update(("v", k, i), obs["viol"])


class PhaseFlat(Policy):
    """相位级后验（不条件化）：SR_hat = prod_tau mean(q_hat_tau)。"""

    name = "phase_flat"

    def __init__(self, tasks, prior, cfg):
        super().__init__(tasks, prior, cfg)
        self.led = Ledger()
        for (k, i), m in prior.items():
            per = max(0.05, m ** (1.0 / PHASES))
            for tau in range(PHASES):
                self.led.init((k, i, tau), per)

    def sr_hat(self, k, i, c):
        p = 1.0
        for tau in range(PHASES):
            p *= self.led.mean((k, i, tau))
        return p

    def choose(self, k, c, c_est):
        best, best_u = 0, -1e9
        for i in range(COMBOS):
            u = self.sr_hat(k, i, c) + self.cfg["c_opt"] * 0.03
            if u > best_u:
                best, best_u = i, u
        return best

    def observe(self, k, i, c, c_est, obs):
        for tau, z in obs["phase_obs"].items():
            self.led.update((k, i, tau), z)


class HcaaCond(Policy):
    """ANCHOR：相位级 + 状态分层后验（向任务级收缩）+ 条件化锦标赛。"""

    name = "hcaa_cond"

    def __init__(self, tasks, prior, cfg):
        super().__init__(tasks, prior, cfg)
        self.led = Ledger()
        self.cell = Ledger()
        for (k, i), m in prior.items():
            per = max(0.05, m ** (1.0 / PHASES))
            for tau in range(PHASES):
                self.led.init((k, i, tau), per)
                for c in range(STRATA):
                    self.cell.init((k, i, tau, c), per)

    def _shrink(self, k, i, tau, c):
        m_task = self.led.mean((k, i, tau))
        m_cell = self.cell.mean((k, i, tau, c))
        n_cell = self.cell.n((k, i, tau, c))
        n0 = self.cfg["n0"]
        return (n_cell * m_cell + n0 * m_task) / (n_cell + n0)

    def sr_hat(self, k, i, c):
        p = 1.0
        for tau in range(PHASES):
            p *= self._shrink(k, i, tau, c)
        return p

    def choose(self, k, c, c_est):
        best, best_u = 0, -1e9
        for i in range(COMBOS):
            u = self.sr_hat(k, i, c_est) + self.cfg["c_opt"] * 0.03
            if u > best_u:
                best, best_u = i, u
        return best

    def observe(self, k, i, c, c_est, obs):
        for tau, z in obs["phase_obs"].items():
            self.led.update((k, i, tau), z)
            self.cell.update((k, i, tau, c_est), z)


def stratum_probs(t, drift_start):
    if t < drift_start:
        return [0.45, 0.40, 0.15]
    w = min(1.0, (t - drift_start) / 100.0)
    return [(1 - w) * 0.45 + w * 0.10,
            (1 - w) * 0.40 + w * 0.25,
            (1 - w) * 0.15 + w * 0.65]


def run_episode(task, combo, c, rng, proxy_noise):
    y = 1
    phase_obs = {}
    fail_phase = None
    viol = 0
    for tau in range(PHASES):
        ok = 1 if rng.random() < task.q(combo, tau, c) else 0
        z = ok
        if rng.random() < proxy_noise:
            z = 1 - z
        phase_obs[tau] = z
        if rng.random() < task.vprob[combo][tau] * (1.0 + 0.5 * max(0.0, Z[c])):
            viol = 1
        if ok == 0:
            y = 0
            fail_phase = tau
            break
    return {"y": y, "phase_obs": phase_obs, "fail_phase": fail_phase, "viol": viol}


def combo_value(task, i, c):
    """真值官方分（用真实 SR 期望）。"""
    return (0.5 * task.true_sr(i, c)
            - 0.2 * min(1.0, task.true_lat(i, c) / LAT_NORM)
            - 0.2 * min(1.0, task.true_eng(i, c) / LAT_NORM)
            - 0.1 * task.true_viol(i, c))


def scenario_run(tasks, prior, bias_tasks, policy_name, n_episodes, drift_start,
                 proxy_noise, p_state_correct, seed):
    rng = random.Random(seed)
    cfg = {"c_opt": 0.5, "n0": 10.0}
    pol = {"flat_episode": FlatEpisode, "phase_flat": PhaseFlat,
           "hcaa_cond": HcaaCond}[policy_name](tasks, prior, cfg)

    per_task = defaultdict(lambda: {"succ": 0, "n": 0, "viol": 0, "lat": 0.0, "eng": 0.0})
    static_acc = defaultdict(lambda: {"succ": 0.0, "viol": 0.0, "lat": 0.0, "eng": 0.0, "n": 0})
    oracle_acc = defaultdict(lambda: {"succ": 0.0, "viol": 0.0, "lat": 0.0, "eng": 0.0, "n": 0})
    rmse_curve = defaultdict(list)
    attr_hits = attr_n = 0
    flip_tasks = 0
    for k, t in enumerate(tasks):
        if max(range(COMBOS), key=lambda j: t.true_sr(j, 0)) != \
           max(range(COMBOS), key=lambda j: t.true_sr(j, 2)):
            flip_tasks += 1
    for ep in range(n_episodes):
        k = ep % TASKS
        task = tasks[k]
        probs = stratum_probs(ep, drift_start)
        c = rng.choices(range(STRATA), weights=probs)[0]
        c_est = c if rng.random() < p_state_correct else rng.choice(
            [x for x in range(STRATA) if x != c])
        i = pol.choose(k, c, c_est)
        obs = run_episode(task, i, c, rng, proxy_noise)
        pol.observe(k, i, c, c_est, obs)

        rec = per_task[k]
        rec["succ"] += obs["y"]
        rec["n"] += 1
        rec["viol"] += obs["viol"]
        rec["lat"] += task.true_lat(i, c)
        rec["eng"] += task.true_eng(i, c)

        j_static = max(range(COMBOS), key=lambda j: prior[(k, j)])
        sa = static_acc[k]
        sa["succ"] += task.true_sr(j_static, c)
        sa["viol"] += task.true_viol(j_static, c)
        sa["lat"] += task.true_lat(j_static, c)
        sa["eng"] += task.true_eng(j_static, c)
        sa["n"] += 1

        j_or = max(range(COMBOS), key=lambda j: combo_value(task, j, c))
        oa = oracle_acc[k]
        oa["succ"] += task.true_sr(j_or, c)
        oa["viol"] += task.true_viol(j_or, c)
        oa["lat"] += task.true_lat(j_or, c)
        oa["eng"] += task.true_eng(j_or, c)
        oa["n"] += 1

        if obs["fail_phase"] is not None:
            attr_n += 1
            if obs["phase_obs"].get(obs["fail_phase"]) == 0:
                attr_hits += 1

        per_task_k = (ep + 1) // TASKS
        if per_task_k in (25, 50, 100, 200, 400):
            errs = []
            for j in range(COMBOS):
                truth = task.true_sr(j, 1)
                errs.append((pol.sr_hat(k, j, 1) - truth) ** 2)
            rmse_curve[per_task_k].append(math.sqrt(statistics.mean(errs)))

    def score_of(acc):
        n = acc["n"]
        if n == 0:
            return 0.0, 0.0
        sr = acc["succ"] / n
        viol = acc["viol"] / n
        lat = min(1.0, (acc["lat"] / n) / LAT_NORM)
        eng = min(1.0, (acc["eng"] / n) / LAT_NORM)
        return 0.5 * sr - 0.2 * lat - 0.2 * eng - 0.1 * viol, sr

    overall, srs = [], []
    recov = []
    for k in range(TASKS):
        s, sr = score_of(per_task[k])
        overall.append(s)
        srs.append(sr)
        s_static, _ = score_of(static_acc[k])
        s_oracle, _ = score_of(oracle_acc[k])
        denom = s_oracle - s_static
        recov.append((s - s_static) / denom if abs(denom) > 1e-9 else 0.0)
    return {
        "policy": policy_name,
        "score_mean": statistics.mean(overall),
        "sr_mean": statistics.mean(srs),
        "oracle_score": statistics.mean(score_of(oracle_acc[k])[0] for k in range(TASKS)),
        "static_prior_score": statistics.mean(score_of(static_acc[k])[0] for k in range(TASKS)),
        "bias_recovery": statistics.mean(recov[k] for k in bias_tasks) if bias_tasks else 0.0,
        "all_recovery": statistics.mean(recov),
        "sr_post_rmse": {str(m): round(statistics.mean(v), 4) for m, v in sorted(rmse_curve.items())},
        "attr_acc": attr_hits / attr_n if attr_n else None,
        "flip_tasks": flip_tasks,
    }


def main():
    out = {"scenarios": {}}
    specs = [
        ("S1_static_no_bias", 4800, 10 ** 9, 0.05, 1.0),
        ("S2_drift_bias", 4800, 1200, 0.05, 0.8),
        ("S3_drift_bias_noisy_proxy", 4800, 1200, 0.20, 0.8),
    ]
    for name, n_ep, drift, noise, psc in specs:
        rows = []
        for seed in (11, 22, 33):
            tasks = build_tasks(seed)
            rng = random.Random(seed + 777)
            bias_tasks = list(range(0, TASKS, 2))
            prior = offline_prior(tasks, rng, bias_tasks)
            for pname in ("flat_episode", "phase_flat", "hcaa_cond"):
                rows.append(scenario_run(tasks, prior, bias_tasks, pname, n_ep,
                                         drift, noise, psc, seed * 31 + 7))
        agg = {}
        for pname in ("flat_episode", "phase_flat", "hcaa_cond"):
            sel = [r for r in rows if r["policy"] == pname]
            agg[pname] = {
                "score_mean": round(statistics.mean(r["score_mean"] for r in sel), 4),
                "sr_mean": round(statistics.mean(r["sr_mean"] for r in sel), 4),
                "oracle_score": round(statistics.mean(r["oracle_score"] for r in sel), 4),
                "static_prior_score": round(statistics.mean(r["static_prior_score"] for r in sel), 4),
                "bias_recovery": round(statistics.mean(r["bias_recovery"] for r in sel), 4),
                "all_recovery": round(statistics.mean(r["all_recovery"] for r in sel), 4),
                "sr_post_rmse": {m: round(statistics.mean(r["sr_post_rmse"][m] for r in sel), 4)
                                 for m in sel[0]["sr_post_rmse"]},
                "attr_acc": (round(statistics.mean(r["attr_acc"] for r in sel
                                                  if r["attr_acc"] is not None), 4)
                             if any(r["attr_acc"] is not None for r in sel) else None),
                "flip_tasks_mean": round(statistics.mean(r["flip_tasks"] for r in sel), 2),
            }
        out["scenarios"][name] = {
            "rows": rows, "agg": agg,
            "config": {"n_episodes": n_ep, "drift_start": drift, "proxy_noise": noise,
                       "p_state_correct": psc, "tasks": TASKS, "combos": COMBOS,
                       "phases": PHASES, "strata": STRATA, "bias_tasks": "even indices"}}
    print(json.dumps(out["scenarios"], indent=2, ensure_ascii=False))
    with open("/home/runner/work/xuen/xuen/workspace/exp/anchor_sim_results.json", "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
