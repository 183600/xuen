#!/usr/bin/env python3
"""TA-ROS-Flex: 地形适应的 ROS 原生柔性图控制 (第 1 轮灵感循环产物)
基于第 7 轮 Geo-Flex-GNN，引入：
1. 地形自适应图 TAG: 顶点携带地形物理描述 (slope/rough/mu/kappa/uncertainty)
2. 地形条件阻抗-步态策略 TAIG: 用 belief 驱动逐接触点柔度 sigma 与步态
3. 事件触发分布式更新 ETDT: ROS QoS 语义 + 有界时延 + 心跳
4. 地形感知创新挖掘 TAIN: 几何收益 x 地形可通过性 x 安全门
5. 安全盾: 过时/高不确定时退化为保守柔顺阻抗
"""

import math
import numpy as np
from collections import deque

# ---------------------------------------------------------------- terrain
TERRAINS = [
    ("hard_flat",      dict(slope=0.05, rough=0.10, mu=0.90, kappa=0.05)),
    ("loose_sand",     dict(slope=0.10, rough=0.50, mu=0.55, kappa=0.75)),
    ("rocky_slope",    dict(slope=0.28, rough=0.85, mu=0.65, kappa=0.15)),
    ("ice_slope",      dict(slope=0.18, rough=0.10, mu=0.18, kappa=0.05)),
    ("deformable_soil", dict(slope=0.12, rough=0.55, mu=0.45, kappa=0.90)),
]
KEYS = ["slope", "rough", "mu", "kappa"]


def opt_sigma(p):
    """地形最优柔度（近似解析 oracle，用于物理代价函数）。"""
    s = (0.12 + 0.60 * p["kappa"] + 0.16 * p["rough"]
         + 0.12 * p["slope"] + 2.50 * max(0.0, 0.5 - p["mu"]))
    return float(np.clip(s, 0.05, 0.92))


def instantaneous_cost(p, sigma):
    """地形-阻抗匹配的瞬时物理代价（滑动 + 跟踪 + 能耗）。"""
    demand = (0.45 * (1.0 - 0.90 * sigma) * (1.0 + 1.5 * p["slope"])
              + 0.35 * p["kappa"] * (1.0 - sigma))
    capacity = p["mu"]
    z = (demand - capacity) / 0.10
    p_slip = 1.0 / (1.0 + math.exp(-z))
    s_opt = opt_sigma(p)
    track = abs(sigma - s_opt) * (0.15 + 0.25 * p["rough"] + 0.10 * p["slope"])
    energy = 0.04 + 0.12 * (1.0 - 0.55 * sigma) * (1.0 + 0.5 * p["slope"])
    return p_slip, track, energy, p_slip * 1.0 + 0.6 * track + 0.4 * energy


class TerrainField:
    def __init__(self, steps_per_terrain=80, change_at=None):
        self.fields = [p for _, p in TERRAINS]
        self.sp = steps_per_terrain
        self.total = steps_per_terrain * len(TERRAINS)
        self.change_at = change_at  # optional jump terrain index at step

    def at(self, t):
        # 末段之后循环 μ 突变以测试在线地形切换
        if self.change_at is not None and t >= self.change_at:
            return self.fields[(len(self.fields) - 1) % len(self.fields)]
        idx = min(t // self.sp, len(self.fields) - 1)
        return self.fields[idx]

    def terrain_id(self, t):
        if self.change_at is not None and t >= self.change_at:
            return (len(self.fields) - 1) % len(self.fields)
        return min(t // self.sp, len(self.fields) - 1)


class TerrainEstimator:
    """对角卡尔曼/贝叶斯滤波：对 slope/rough/mu/kappa 做在线估计。"""
    def __init__(self, obs_std=0.07, proc_std=0.045):
        self.mean = np.array([0.10, 0.30, 0.60, 0.40])
        self.var = np.ones(4) * 0.40
        self.obs_std2 = obs_std ** 2
        self.proc_std2 = proc_std ** 2

    def predict(self):
        self.var = np.minimum(self.var + self.proc_std2, 1.0)

    def update(self, y):
        K = self.var / (self.var + self.obs_std2)
        self.mean = self.mean + K * (y - self.mean)
        self.var = (1.0 - K) * self.var
        self.mean[0] = np.clip(self.mean[0], 0.0, 0.6)
        self.mean[1] = np.clip(self.mean[1], 0.0, 1.0)
        self.mean[2] = np.clip(self.mean[2], 0.05, 1.0)
        self.mean[3] = np.clip(self.mean[3], 0.0, 1.0)

    def belief(self):
        return {k: float(self.mean[i]) for i, k in enumerate(KEYS)}

    def uncertainty(self):
        return float(np.mean(self.var))


def kl_trigger(mean_new, mean_pub, var):
    d = mean_new - mean_pub
    return float(0.5 * np.sum(d * d / (var + 1e-6)))


# ------------------------------------------------------------ ROS emulator
class Message:
    __slots__ = ("topic", "pub_t", "deliver_t", "payload_bytes", "mean", "var",
                 "gen", "reliable")

    def __init__(self, topic, pub_t, deliver_t, payload_bytes, mean, reliable=True,
                 var=None, gen=0):
        self.topic = topic
        self.pub_t = pub_t
        self.deliver_t = deliver_t
        self.payload_bytes = payload_bytes
        self.mean = mean
        self.var = var
        self.gen = gen
        self.reliable = reliable


class RosBus:
    """最小离散事件 ROS 2/DDS 传输模拟：延迟、丢包、QoS、字节统计。"""
    def __init__(self, dt, drop_rate=0.0, latency_ms=20.0, seed=0):
        self.dt = dt
        self.drop_rate = drop_rate
        self.latency_ms = latency_ms
        self.rng = np.random.default_rng(seed)
        self.queue = []  # list[Message]
        self.sent = 0
        self.dropped = 0
        self.bytes = 0
        self.delivered = 0

    def publish(self, msg, t):
        self.sent += 1
        self.bytes += msg.payload_bytes
        if msg.reliable:
            if self.rng.random() < self.drop_rate:
                self.dropped += 1
                return False
            lat = self.latency_ms * (0.5 + self.rng.random())
            delay_ticks = max(1, int(round(lat / (self.dt * 1000.0))))
            msg.deliver_t = t + delay_ticks
            self.queue.append(msg)
            return True
        else:
            if self.rng.random() < self.drop_rate:
                self.dropped += 1
                return False
            lat = self.latency_ms * (0.5 + self.rng.random())
            msg.deliver_t = t + max(1, int(round(lat / (self.dt * 1000.0))))
            self.queue.append(msg)
            return True

    def deliver(self, t):
        out = []
        keep = []
        for m in self.queue:
            if m.deliver_t <= t:
                out.append(m)
                self.delivered += 1
            else:
                keep.append(m)
        self.queue = keep
        return out


# ------------------------------------------------------- policy / shield
def adaptive_sigma_control(belief, stale_ticks, uncertainty, use_shield,
                           delta_max_ticks=5, unc_thresh=0.12):
    sig = opt_sigma(belief)
    fallback = False
    if use_shield and (stale_ticks > delta_max_ticks or uncertainty > unc_thresh):
        # 保守退化：未知/过时地形上增大柔度、降低刚度峰值
        sig = max(sig, 0.72)
        fallback = True
    return float(np.clip(sig, 0.05, 0.95)), fallback


def fixed_sigma_control(sigma=0.30):
    return float(np.clip(sigma, 0.05, 0.95))


# ------------------------------------------------------ main simulation
def run_episode(mode, seed, drop_rate=0.0, latency_ms=20.0,
                steps_per_terrain=80, change_at=None, blackout=None):
    rng = np.random.default_rng(seed)
    dt = 0.01
    field = TerrainField(steps_per_terrain, change_at=change_at)
    T = field.total
    est = TerrainEstimator()
    bus = RosBus(dt, drop_rate=drop_rate, latency_ms=latency_ms, seed=seed)

    last_pub_mean = est.mean.copy()
    last_pub_t = 0
    delivered_mean = est.mean.copy()
    delivered_var = est.var.copy()
    delivered_t = 0
    last_obs_t = 0
    pub_gen = 0
    delivered_gen = 0
    last_attempt_t = 0
    burst_until = -1

    slip_hist = deque(maxlen=20)
    costs = []
    slips = []
    stale_counts = 0
    fallback_ticks = 0
    belief_pubs = 0
    graph_pubs = 0
    deadline_miss = 0
    recovery_tick = None
    prev_terrain_id = field.terrain_id(0)

    for t in range(T):
        true_p = field.at(t)
        # --- perception node at 20 Hz (every 5 control ticks)
        if t % 5 == 0:
            y = np.array([true_p[k] for k in KEYS]) + rng.normal(0, 0.07, 4)
            est.predict()
            est.update(y)
            last_obs_t = t
            unc = est.uncertainty()
            trig_res = kl_trigger(est.mean, last_pub_mean, est.var)

            if mode in ("B1_static_geo", "B1_static_geo_ros"):
                pass  # 静态几何基线不发布地形 belief
            elif mode == "B5_no_update":
                pass  # 消融：无在线地形更新（初始先验一路用到底）
            elif mode == "B2_periodic":
                # 周期全量发布 -> 自适应
                if blackout is not None and blackout[0] <= t < blackout[1]:
                    bus.drop_rate = 1.0
                else:
                    bus.drop_rate = drop_rate
                pub_gen += 1
                last_attempt_t = t
                bus.publish(Message("/terrain/belief", t, 0, 192,
                                    est.mean.copy(), True, est.var.copy(),
                                    gen=pub_gen), t)
                bus.drop_rate = drop_rate
                belief_pubs += 1
                graph_pubs += 1  # periodic graph delta piggybacked
                last_pub_mean = est.mean.copy()
                last_pub_t = t
            else:  # ET modes: B3_full / B4_no_shield
                heartbeat = (t - last_pub_t) >= 150
                event = trig_res > 8.0 or t == 0
                in_burst = t <= burst_until
                if event:
                    burst_until = t + 15  # 事件后连续 3 个感知周期收敛
                if event or in_burst or heartbeat:
                    if blackout is not None and blackout[0] <= t < blackout[1]:
                        bus.drop_rate = 1.0
                    else:
                        bus.drop_rate = drop_rate
                    pub_gen += 1
                    last_attempt_t = t
                    ok = bus.publish(Message("/terrain/belief", t, 0, 192,
                                             est.mean.copy(), True, est.var.copy(),
                                             gen=pub_gen), t)
                    if ok:
                        last_pub_mean = est.mean.copy()
                        last_pub_t = t
                    belief_pubs += 1
                    graph_pubs += 1
                bus.drop_rate = drop_rate

        # --- deliver network messages
        for m in bus.deliver(t):
            delivered_mean = m.mean
            delivered_var = m.var if m.var is not None else est.var.copy()
            delivered_t = m.pub_t
            delivered_gen = max(delivered_gen, m.gen)

        # --- compute staleness: only pending undelivered updates count as stale
        pending = pub_gen > delivered_gen
        stale_ticks = (t - last_attempt_t) if pending else 0
        unc = float(np.mean(delivered_var))
        if stale_ticks > 5:
            stale_counts += 1
        if stale_ticks > 10:
            deadline_miss += 1

        # --- policy
        if mode in ("B1_static_geo", "B1_static_geo_ros"):
            sigma_applied = fixed_sigma_control(0.30)
            fallback = False
        else:
            use_shield = mode not in ("B4_no_shield",)
            b = {k: float(delivered_mean[i]) for i, k in enumerate(KEYS)}
            sigma_applied, fallback = adaptive_sigma_control(
                b, stale_ticks, unc, use_shield)
            if fallback:
                fallback_ticks += 1

        # --- physics
        p_slip, track, energy, cost = instantaneous_cost(true_p, sigma_applied)
        slips.append(p_slip)
        costs.append(cost)
        slip_hist.append(p_slip)

        # --- recovery measurement after hard->ice/soil change
        tid = field.terrain_id(t)
        if change_at is not None and t >= change_at and recovery_tick is None:
            if p_slip < 0.35:
                recovery_tick = t - change_at
        prev_terrain_id = tid

    mean_cost = float(np.mean(costs))
    mean_slip = float(np.mean(slips))
    mean_track = 0.0
    # recompute mean tracking from stored? cheap second pass not needed; use cost proxy
    max_slip_window = 0.0
    # sliding max mean
    sl = np.array(slips)
    win = 20
    if len(sl) >= win:
        conv = np.convolve(sl, np.ones(win) / win, mode="valid")
        max_slip_window = float(conv.max())
    failed = bool(mean_cost > 0.45 or max_slip_window > 0.85)
    # 任务失败判据：平均代价过高 或 出现长时高滑移窗口
    success = not failed

    # adaptation-plane traffic (belief + graph delta) normalized per second
    duration_s = T * dt
    adap_msgs_per_s = (belief_pubs + graph_pubs) / duration_s
    total_bytes = bus.bytes if mode != "B1_static_geo" else 0
    adap_kBps = total_bytes / duration_s / 1024.0
    return dict(
        success=int(success), mean_cost=mean_cost, mean_slip=mean_slip,
        max_slip_window=max_slip_window, stale_frac=stale_counts / T,
        deadline_miss=deadline_miss / T, fallback_frac=fallback_ticks / T,
        adap_msgs_per_s=adap_msgs_per_s, adap_kBps=adap_kBps,
        sent=bus.sent, dropped=bus.dropped,
        recovery=recovery_tick if recovery_tick is not None else -1,
    )


def aggregate(name, seeds=20, **kwargs):
    rows = [run_episode(name, seed=s, **kwargs) for s in range(seeds)]
    out = {"name": name}
    for k in ("success", "mean_cost", "mean_slip", "max_slip_window",
              "stale_frac", "deadline_miss", "fallback_frac",
              "adap_msgs_per_s", "adap_kBps", "recovery"):
        vals = [r[k] for r in rows]
        if k == "recovery":
            vals = [v for v in vals if v >= 0]
            out[k] = float(np.mean(vals)) if vals else -1.0
        else:
            out[k] = float(np.mean(vals))
    out["success"] = 100.0 * out["success"]
    return out


# --------------------------------------------------- TAIN innovation test
def innovation_experiment(seeds=20, n_candidates=400):
    rng = np.random.default_rng(123)
    N = n_candidates
    # 几何属性 (R7 风格)
    W_local = rng.uniform(0.8, 8.0, N)
    W_base = 1.5
    collision = (rng.random(N) < 0.10).astype(int)
    # 地形属性（真实 + 带噪估计）
    trav_true = rng.uniform(0, 1, N)
    slip_true = rng.uniform(0, 1, N)
    unc = rng.uniform(0, 0.3, N)
    # R7 几何先验与地形负相关（窄通道往往更滑）
    slip_true = np.clip(slip_true + 0.25 * (W_local > 4.0), 0, 1)
    trav_true = np.clip(trav_true - 0.20 * (W_local > 4.0), 0, 1)
    # 可观测估计
    trav_hat = np.clip(trav_true + rng.normal(0, 0.10, N), 0, 1)
    slip_hat = np.clip(slip_true + rng.normal(0, 0.10, N), 0, 1)

    safe_beneficial = ((collision == 0) & (trav_true > 0.60)
                       & (slip_true < 0.35))

    # R7 INQ score
    with np.errstate(over="ignore"):
        score_r7 = np.exp(np.clip((W_local - W_base) / 0.5, -5, 5)) \
            * (1.0 - 0.3 * collision)
    p_r7 = 1.0 / (1.0 + np.exp(-np.clip(score_r7, -10, 10)))
    sel_r7 = (p_r7 > 0.5) & (collision == 0)

    # TAIN: 几何 x 地形收益 x 安全门
    score_tain = (np.exp(np.clip((W_local - W_base) / 0.5, -5, 5))
                  * np.exp(2.0 * (trav_hat - 0.5))
                  * (1.0 - 0.3 * collision))
    safety_gate = (slip_hat + 0.5 * unc < 0.25) & (trav_hat > 0.55)
    p_tain = 1.0 / (1.0 + np.exp(-np.clip(score_tain, -10, 10)))
    sel_tain = (p_tain > 0.30) & (collision == 0) & safety_gate

    def prec(mask):
        n = int(mask.sum())
        if n == 0:
            return 0.0, 0, 0.0
        hit = int((mask & safe_beneficial).sum())
        return hit / n, hit, hit / max(1, int(safe_beneficial.sum()))

    p7, h7, rec7 = prec(sel_r7)
    pt, ht, rect = prec(sel_tain)
    return dict(n=int(N), n_safe_true=int(safe_beneficial.sum()),
                r7_selected=int(sel_r7.sum()), r7_precision=p7, r7_recall=rec7,
                tain_selected=int(sel_tain.sum()), tain_precision=pt,
                tain_recall=rect, n_safe_beneficial=int((sel_tain & safe_beneficial).sum()))


def main():
    seeds = 50
    modes = [
        ("B1_static_geo",      dict()),
        ("B2_periodic",        dict()),
        ("B3_full",            dict()),
        ("B4_no_shield",       dict()),
        ("B5_no_update",       dict()),
    ]
    print("== 地形自适应与 ROS 通信（50 seeds × 400 steps，latency=20ms, drop=5%）==")
    hdr = ("controller", "succ%", "cost", "slip", "maxSlipW", "stale%",
           "miss%", "fall%", "msgs/s", "KB/s")
    print("{:<18}{:>7}{:>7}{:>7}{:>10}{:>8}{:>7}{:>7}{:>8}{:>7}".format(*hdr))
    results = []
    for name, kw in modes:
        r = aggregate(name, seeds=seeds, drop_rate=0.05, latency_ms=20.0, **kw)
        results.append(r)
        print("{:<18}{:>7.1f}{:>7.3f}{:>7.3f}{:>10.3f}{:>8.2f}{:>7.2f}{:>7.2f}{:>8.2f}{:>7.2f}".format(
            name, r["success"], r["mean_cost"], r["mean_slip"],
            r["max_slip_window"], 100 * r["stale_frac"],
            100 * r["deadline_miss"], 100 * r["fallback_frac"],
            r["adap_msgs_per_s"], r["adap_kBps"]))

    print("\n== 网络压力扫描：TA-ROS-Flex B3 vs B2 vs B4 (drop%) ==")
    print("{:<10}{:<18}{:>7}{:>7}{:>8}{:>9}".format(
        "drop%", "controller", "succ%", "slip", "stale%", "KB/s"))
    for drop in (0.0, 0.20, 0.35, 0.60):
        for name in ("B2_periodic", "B3_full", "B4_no_shield"):
            r = aggregate(name, seeds=seeds, drop_rate=drop, latency_ms=20.0)
            print("{:<10.0f}{:<18}{:>7.1f}{:>7.3f}{:>8.2f}{:>9.2f}".format(
                100 * drop, name, r["success"], r["mean_slip"],
                100 * r["stale_frac"], r["adap_kBps"]))

    print("\n== 在线地形突变恢复（hard->冰面，t=150 突变；50 seeds）==")
    print("{:<18}{:>7}{:>7}{:>10}".format("controller", "succ%", "cost", "recovery"))
    for name in ("B1_static_geo", "B2_periodic", "B3_full", "B4_no_shield"):
        r = aggregate(name, seeds=seeds, drop_rate=0.05, latency_ms=20.0,
                      steps_per_terrain=150, change_at=150)
        print("{:<18}{:>7.1f}{:>7.3f}{:>10.1f}".format(
            name, r["success"], r["mean_cost"], r["recovery"]))

    print("\n== 创新挖掘：R7 INQ vs TAIN (400 候选边) ==")
    inn = innovation_experiment()
    print("safe_beneficial=%d  R7: sel=%d prec=%.3f recall=%.3f | TAIN: sel=%d prec=%.3f recall=%.3f" % (
        inn["n_safe_true"], inn["r7_selected"], inn["r7_precision"], inn["r7_recall"],
        inn["tain_selected"], inn["tain_precision"], inn["tain_recall"]))


if __name__ == "__main__":
    main()
