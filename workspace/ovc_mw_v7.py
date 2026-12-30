#!/usr/bin/env python3
"""OVC-MW：开放词汇 + 传感器标定的意图中间件（第 7 轮，承接 DIM-MW）

承接第 6 轮 DIM-MW（演示先验 + 意图中间件 + 在线贝叶斯意图推断），
引入本轮灵感词「开放词汇」「传感器标定」：

1. OpenVocabIntentSpace —— 以语义嵌入空间中的开放词汇描述符为锚点，
   支持未见意图的零样本判别与在线原语注册（UNK 质量 + Dirichlet 先验）。
2. CalibrationTracker —— 每智能体的在线传感器标定 Kalman 估计
   （偏置均值 b̂ + 协方差 Σ），把标定不确定性注入观测似然方差。
3. CalibratedMiddleware —— 标定置信加权、协方差膨胀的信念融合
   （取代等权对数线性池），并随置信度调节 TTL。
4. OVC_SCT / OVC_GAM / OVC_CCG —— 标定感知协同三元组：
   阈值随标定不确定性保守化、姿态记忆先标定再检索、成本加入标定差异惩罚。

零第三方依赖，运行 `python ovc_mw_v7.py` 复现实验结论。
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

D = 6                 # 语义嵌入维度
N_KNOWN = 5           # 演示数据覆盖的闭集意图数（DIM-MW 的 K）
N_VOCAB = 7           # 开放词汇描述符覆盖的意图数（含 2 个未见意图 5,6）
N_TOTAL = 8           # 真实意图总数（7 为完全 OOV，无描述符，需在线注册）
T = 40                # 每 episode 步数
N_AGENTS = 3
N_REPS = 5            # 每个意图重复次数
SIGMA_OBS = 0.22      # 观测噪声
SIGMA_BIAS = 0.40     # 真实标定偏置幅值
SIGMA_CAL_PRIOR = 0.30
SIGMA_CAL_Z = 0.15    # 标定观测噪声
CAL_PROB = 0.35       # 每步获得标定观测的概率
EPS = 1e-12


def dot(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def norm(a: List[float]) -> float:
    return math.sqrt(dot(a, a) + EPS)


def normalize_vec(a: List[float]) -> List[float]:
    n = norm(a)
    return [x / n for x in a]


def normalize_prob(p: List[float]) -> List[float]:
    s = sum(p)
    if s <= EPS:
        return [1.0 / len(p)] * len(p)
    return [x / s for x in p]


def entropy(b: List[float]) -> float:
    return -sum(p * math.log(p + EPS) for p in b if p > 0)


def entropy_norm(b: List[float]) -> float:
    return entropy(b) / max(math.log(len(b)), EPS)


def kl(p: List[float], q: List[float]) -> float:
    return sum(a * math.log((a + EPS) / (b + EPS)) for a, b in zip(p, q) if a > 0)


def js_divergence(p: List[float], q: List[float]) -> float:
    m = [0.5 * (a + b) for a, b in zip(p, q)]
    return 0.5 * (kl(p, m) + kl(q, m))


def gauss(rng: random.Random, sigma: float, d: int = D) -> List[float]:
    return [rng.gauss(0.0, sigma) for _ in range(d)]


# ==================== 1. 开放词汇意图空间 ====================

class OpenVocabIntentSpace:
    """描述符锚点 + 未知质量 + 在线原语注册。"""

    def __init__(self, descriptors: List[List[float]], alpha0: float = 0.8,
                 use_unknown: bool = True):
        self.descriptors = [normalize_vec(v) for v in descriptors]
        self.alpha0 = alpha0
        self.use_unknown = use_unknown
        self.active = [d[:] for d in self.descriptors]   # 0..N_VOCAB-1
        self.registered: List[List[float]] = []          # 在线注册原语
        self.t = 0

    def num_labels(self) -> int:
        return len(self.active)

    def likelihood(self, obs_cal: List[float], sigma_eff: float,
                   sigma_unk: float) -> List[float]:
        """返回 [labels..., UNK] 的未归一化后验密度（保留维度相关的归一化因子）。"""
        likes = []
        norm_label = (sigma_eff + EPS) ** (-D)
        for mu in self.active:
            d2 = sum((a - b) ** 2 for a, b in zip(obs_cal, mu))
            likes.append(norm_label * math.exp(-0.5 * d2 / (sigma_eff ** 2 + EPS)))
        if not self.use_unknown:
            return likes
        d2_min = min(sum((a - b) ** 2 for a, b in zip(obs_cal, mu))
                     for mu in self.active)
        norm_unk = (sigma_unk + EPS) ** (-D)
        unk = norm_unk * math.exp(-0.5 * d2_min / (sigma_unk ** 2 + EPS))
        unk *= self.alpha0 / (self.alpha0 + self.t)
        return likes + [unk + EPS]

    def enroll(self, obs_list: List[List[float]]) -> int:
        mu = [sum(o[j] for o in obs_list) / len(obs_list) for j in range(D)]
        self.registered.append(mu)
        self.active.append(mu)
        return len(self.active) - 1


# ==================== 2. 在线传感器标定 ====================

class CalibrationTracker:
    """每智能体的偏置 Kalman 估计，初始 b̂=0, Σ=σ0² I。"""

    def __init__(self, n_agents: int, sigma0: float = SIGMA_CAL_PRIOR):
        self.mean = [[0.0] * D for _ in range(n_agents)]
        self.var = [[sigma0 ** 2] * D for _ in range(n_agents)]

    def calibrate(self, agent: int, obs: List[float]) -> List[float]:
        return [o - m for o, m in zip(obs, self.mean[agent])]

    def uncertainty(self, agent: int) -> float:
        return sum(self.var[agent]) / D

    def update(self, agent: int, z: List[float]) -> None:
        r = SIGMA_CAL_Z ** 2
        for j in range(D):
            k = self.var[agent][j] / (self.var[agent][j] + r + EPS)
            self.mean[agent][j] += k * (z[j] - self.mean[agent][j])
            self.var[agent][j] *= (1.0 - k)

    def rmse(self, agent: int, true_bias: List[float]) -> float:
        return math.sqrt(sum((m - b) ** 2 for m, b in zip(self.mean[agent], true_bias)) / D)


# ==================== 3. 标定感知中间件融合 ====================

class CalibratedMiddleware:
    def __init__(self, n_agents: int):
        self.n_agents = n_agents
        self.cache: Dict[int, Tuple[List[float], float]] = {}

    def publish(self, agent: int, belief: List[float], conf: float) -> None:
        self.cache[agent] = (belief[:], conf)

    def fuse(self, own_belief: List[float], own_conf: float,
             peer: Dict[int, Tuple[List[float], float]]) -> Tuple[List[float], float]:
        beliefs = [own_belief] + [b for b, _ in peer.values()]
        confs = [own_conf] + [c for _, c in peer.values()]
        w = [c + 1e-3 for c in confs]
        s = sum(w)
        w = [x / s for x in w]
        log_fused = [0.0] * len(own_belief)
        for wi, b in zip(w, beliefs):
            for k in range(len(b)):
                log_fused[k] += wi * math.log(b[k] + EPS)
        fused = normalize_prob([math.exp(x) for x in log_fused])
        return fused, max(confs)


# ==================== 4. 标定感知协同三模块 ====================

class OVC_SCT:
    """标定感知共享控制水平线：熵低放宽，标定不确定时保守化。"""

    def __init__(self, base_tau: float = 0.85, gamma: float = 0.3,
                 rho: float = 0.35):
        self.base_tau = base_tau
        self.gamma = gamma
        self.rho = rho

    def threshold(self, belief: List[float], cal_uncert: float,
                  sigma0_sq: float = SIGMA_CAL_PRIOR ** 2) -> float:
        h = entropy_norm(belief)
        u = min(cal_uncert / sigma0_sq, 2.0)
        return self.base_tau * (1.0 - self.gamma * h) * (1.0 + self.rho * u)


class OVC_GAM:
    """标定感知姿态记忆：先标定位姿，再按意图后验加权检索。"""

    def __init__(self, n_agents: int, memories: List[Tuple[List[float], int]]):
        self.memories = memories  # (path_pose in semantic space, intent label)
        self.n_agents = n_agents

    def query(self, pose_cal: List[float], belief: List[float],
              belief_label_space: int) -> Tuple[int, bool]:
        best_score, best_label = -1e18, -1
        for mem_pose, label in self.memories:
            if label >= belief_label_space:
                continue
            d2 = sum((a - b) ** 2 for a, b in zip(pose_cal, mem_pose))
            score = math.exp(-0.5 * d2) * (belief[label] + EPS)
            if score > best_score:
                best_score, best_label = score, label
        return best_label, best_label >= 0


class OVC_CCG:
    """标定感知协同成本：语义分歧 + 标定差异惩罚 + 拉格朗日乘子。"""

    def __init__(self, beta: float = 0.5, kappa: float = 1.2,
                 lr: float = 0.02):
        self.beta = beta
        self.kappa = kappa
        self.lr = lr
        self.lam = [0.0] * N_AGENTS

    def cost(self, i: int, base_cost: float, belief_i: List[float],
             belief_j: List[float], cal_uncert_i: float,
             cal_uncert_j: float) -> float:
        sem = js_divergence(belief_i, belief_j)
        cal = abs(cal_uncert_i - cal_uncert_j) + cal_uncert_i
        return base_cost * (1.0 + self.lam[i] + self.beta * sem + self.kappa * cal)

    def update_lam(self, results: Dict[int, float], tau: float) -> None:
        for i, rel in results.items():
            self.lam[i] = max(0.0, self.lam[i] + self.lr * (tau - rel))


# ==================== 5. 配置与仿真 ====================

def build_world(seed: int = 42):
    rng = random.Random(seed)
    descriptors = []
    for _ in range(N_VOCAB):
        descriptors.append(normalize_vec([rng.gauss(0, 1) for _ in range(D)]))
    oov_proto = normalize_vec([rng.gauss(0, 1) for _ in range(D)])
    true_intent_vecs = descriptors + [oov_proto]
    biases = [gauss(rng, SIGMA_BIAS) for _ in range(N_AGENTS)]
    # 演示数据学到的闭集原语 = 前 N_KNOWN 个意图均值 + 小噪声
    demo_protos = [normalize_vec([x + rng.gauss(0, 0.05) for x in descriptors[k]])
                   for k in range(N_KNOWN)]
    return rng, descriptors, true_intent_vecs, biases, demo_protos


class Config:
    def __init__(self, name: str, open_vocab: bool, calibrate: bool,
                 enroll_oov: bool, adaptive_weight: bool):
        self.name = name
        self.open_vocab = open_vocab
        self.calibrate = calibrate
        self.enroll_oov = enroll_oov
        self.adaptive_weight = adaptive_weight


def run_config(cfg: Config, seed: int = 42):
    rng, descriptors, true_vecs, biases, demo_protos = build_world(seed)
    # 配置间使用相同观测/标定随机流：重新播种
    rng = random.Random(seed + 1000)
    if cfg.open_vocab:
        space = OpenVocabIntentSpace(descriptors, use_unknown=True)
    else:
        space = OpenVocabIntentSpace([], use_unknown=False)
        space.active = [p[:] for p in demo_protos]
    has_unk = space.use_unknown

    cal = CalibrationTracker(N_AGENTS)
    mw = CalibratedMiddleware(N_AGENTS)
    sct = OVC_SCT()
    gam = OVC_GAM(N_AGENTS, [(true_vecs[k], k) for k in range(N_TOTAL)])
    ccg = OVC_CCG()

    # 统计
    correct_all = correct_known = correct_novel = 0
    n_known = n_novel = 0
    lead_times: List[int] = []
    ent_sum, ent_n = 0.0, 0
    cost_sum, cost_n = 0.0, 0
    gam_hit, gam_n = 0, 0
    oov_detect_steps: List[int] = []
    auroc_pos: List[float] = []
    auroc_neg: List[float] = []
    cal_rmse_at: Dict[int, float] = {}
    finalized = False
    oov_enrolled_at = None
    worker_bonus = 0.0
    oov_buf: List[List[float]] = []
    oov_buf_eps: List[int] = []

    # episode 顺序：rep × 意图 0..7
    episodes = [(rep, phi) for rep in range(N_REPS) for phi in range(N_TOTAL)]
    ep_idx = 0
    step_global = 0

    for rep, true_phi in episodes:
        n_vec = space.num_labels() + (1 if has_unk else 0)
        beliefs = [[1.0 / n_vec] * n_vec for _ in range(N_AGENTS)]
        lead = T
        for t in range(T):
            step_global += 1
            obs_raw = []
            for i in range(N_AGENTS):
                noise = gauss(rng, SIGMA_OBS)
                obs_raw.append([true_vecs[true_phi][j] + biases[i][j] + noise[j]
                                for j in range(D)])
                if rng.random() < CAL_PROB:
                    z = [biases[i][j] + rng.gauss(0, SIGMA_CAL_Z) for j in range(D)]
                    if cfg.calibrate:
                        cal.update(i, z)
            space.t = t
            new_beliefs = []
            confs = []
            for i in range(N_AGENTS):
                if cfg.calibrate:
                    obs_cal = cal.calibrate(i, obs_raw[i])
                    u = cal.uncertainty(i)
                    sigma_eff = math.sqrt(SIGMA_OBS ** 2 + u + EPS)
                    sigma_unk = 1.6 * sigma_eff
                else:
                    obs_cal = obs_raw[i]
                    u = SIGMA_CAL_PRIOR ** 2
                    sigma_eff = SIGMA_OBS
                    sigma_unk = 1.6 * SIGMA_OBS
                likes = space.likelihood(obs_cal, sigma_eff, sigma_unk)
                post = normalize_prob([beliefs[i][k] * likes[k]
                                       for k in range(len(likes))])
                new_beliefs.append(post)
                conf = 1.0 / (SIGMA_OBS ** 2 + u) if cfg.adaptive_weight else 1.0
                confs.append(conf)
            for i in range(N_AGENTS):
                mw.publish(i, new_beliefs[i], confs[i])
            fused_list = []
            for i in range(N_AGENTS):
                peers = {j: mw.cache[j] for j in range(N_AGENTS) if j != i}
                fused, _ = mw.fuse(new_beliefs[i], confs[i], peers)
                fused_list.append(fused)
            beliefs = fused_list
            b0 = beliefs[0]
            # 在线 OOV 原语注册（共享注册表，所有智能体同步）
            if cfg.enroll_oov and cfg.open_vocab and has_unk:
                unk_idx = len(b0) - 1
                cal_ok = cfg.calibrate and cal.uncertainty(0) < 0.02
                if b0[unk_idx] > 0.5:
                    oov_buf.append(obs_raw[0][:])
                    oov_buf_eps.append(ep_idx)
                    tight = False
                    if len(oov_buf) >= 6 and len(set(oov_buf_eps[-6:])) == 1:
                        buf = oov_buf[-6:]
                        mu = [sum(o[j] for o in buf) / 6 for j in range(D)]
                        spread = sum(sum((o[j] - mu[j]) ** 2 for j in range(D))
                                     for o in buf) / (6 * D)
                        far = min(sum((mu[j] - p[j]) ** 2 for j in range(D))
                                  for p in space.active)
                        tight = spread < 0.6 * SIGMA_OBS ** 2 + 0.02 and far > 0.35
                    if cal_ok and tight and oov_enrolled_at is None:
                        oov_enrolled_at = len(space.active)
                        space.enroll(oov_buf[-6:])
                        # 所有智能体 belief 扩展一维（新标签 + 保留 UNK 末尾）
                        for i in range(N_AGENTS):
                            vec = beliefs[i]
                            beliefs[i] = normalize_prob(
                                vec[:-1] + [vec[-1]] + [vec[-1] * 0.5])
                        b0 = beliefs[0]
                else:
                    oov_buf.clear()
                    oov_buf_eps.clear()
            # 预测标签（不含 UNK）
            active_n = space.num_labels()
            if has_unk:
                pred = max(range(active_n), key=lambda k: b0[k])
            else:
                pred = max(range(len(b0)), key=lambda k: b0[k])
            # OOV 检测 AUROC（首次注册前的 episode 内）
            if has_unk and space.num_labels() <= N_VOCAB:
                unk_p = b0[-1]
                if true_phi == N_VOCAB:
                    auroc_pos.append(unk_p)
                else:
                    auroc_neg.append(unk_p)
                if true_phi == N_VOCAB:
                    if t == 0:
                        oov_detect_steps.append(T)
                    if oov_detect_steps[-1] == T and unk_p > max(b0[:-1]):
                        oov_detect_steps[-1] = t
            # 指标
            ok = (pred == true_phi)
            if ok:
                correct_all += 1
            if true_phi < N_KNOWN:
                n_known += 1
                correct_known += ok
            else:
                n_novel += 1
                correct_novel += ok
            # 首次正确预测步数（置信 > 0.75）
            if lead == T and ok and b0[pred] > 0.75:
                lead = t
            # 熵 / 成本 / GAM
            ent_sum += entropy_norm(b0)
            ent_n += 1
            u0 = cal.uncertainty(0) if cfg.calibrate else SIGMA_CAL_PRIOR ** 2
            for i in range(N_AGENTS):
                c = ccg.cost(i, 1.0, beliefs[i],
                             beliefs[(i + 1) % N_AGENTS],
                             u0, u0)
                cost_sum += c
                cost_n += 1
            tau = sct.threshold(b0, u0)
            rel = {0: 1.0 if ok else 0.4, 1: 1.0 if ok else 0.4,
                   2: 1.0 if ok else 0.4}
            ccg.update_lam(rel, tau)
            # GAM：标定后姿态检索
            pose = obs_raw[0]
            if cfg.calibrate:
                pose = cal.calibrate(0, pose)
            qlabel, _ = gam.query(pose, b0, active_n)
            gam_hit += int(qlabel == true_phi)
            gam_n += 1
        lead_times.append(lead)
        if ep_idx in (0, 1, 4, 7, 16, 39):
            cal_rmse_at[ep_idx] = sum(cal.rmse(i, biases[i])
                                      for i in range(N_AGENTS)) / N_AGENTS
        ep_idx += 1

    n_steps = ep_idx * T
    # 校准 RMSE 全时段均值（第一阶段末/全程末统计）
    avg_cal_rmse = sum(cal.rmse(i, biases[i]) for i in range(N_AGENTS)) / N_AGENTS
    if not cfg.calibrate:
        avg_cal_rmse = math.sqrt(sum(dot(b, b) for b in biases) / (N_AGENTS * D))
    # AUROC
    auroc = None
    if has_unk and auroc_pos and auroc_neg:
        wins = 0.0
        for p in auroc_pos:
            for q in auroc_neg:
                wins += 1.0 if p > q else (0.5 if p == q else 0.0)
        auroc = wins / (len(auroc_pos) * len(auroc_neg))
    return {
        "name": cfg.name,
        "acc_all": correct_all / n_steps,
        "acc_known": correct_known / max(n_known, 1),
        "acc_novel": correct_novel / max(n_novel, 1),
        "lead_time": sum(lead_times) / len(lead_times),
        "cal_rmse_final": avg_cal_rmse,
        "cal_curve": cal_rmse_at,
        "entropy": ent_sum / max(ent_n, 1),
        "cost": cost_sum / max(cost_n, 1),
        "gam_hit": gam_hit / max(gam_n, 1),
        "oov_detect_step": (sum(oov_detect_steps) / len(oov_detect_steps)
                            if oov_detect_steps else None),
        "auroc": auroc,
        "oov_enrolled_at": oov_enrolled_at,
        "num_labels": space.num_labels(),
    }


def main() -> None:
    configs = [
        Config("B1 DIM-MW (closed set)", open_vocab=False, calibrate=False,
               enroll_oov=False, adaptive_weight=False),
        Config("B2 OVC-no-calib", open_vocab=True, calibrate=False,
               enroll_oov=True, adaptive_weight=False),
        Config("B3 OVC-closed-calib", open_vocab=False, calibrate=True,
               enroll_oov=False, adaptive_weight=True),
        Config("B4 OVC-MW (full)", open_vocab=True, calibrate=True,
               enroll_oov=True, adaptive_weight=True),
    ]
    results = [run_config(c) for c in configs]

    print("=" * 96)
    print("OVC-MW v7 结果（5 reps × 8 意图 × 40 步 × 3 智能体，固定随机种子 42）")
    print("=" * 96)
    hdr = (f"{'config':24s} {'acc_all':>8s} {'acc_known':>9s} {'acc_novel':>9s} "
           f"{'lead':>6s} {'calRMSE':>8s} {'entropy':>7s} {'cost':>6s} "
           f"{'GAMhit':>7s} {'OOVdt':>6s} {'AUROC':>6s}")
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        print(f"{r['name']:24s} {r['acc_all']:8.3f} {r['acc_known']:9.3f} "
              f"{r['acc_novel']:9.3f} {r['lead_time']:6.2f} "
              f"{r['cal_rmse_final']:8.3f} {r['entropy']:7.3f} "
              f"{r['cost']:6.3f} {r['gam_hit']:7.3f} "
              f"{(f"{r['oov_detect_step']:6.2f}" if r['oov_detect_step'] is not None else '   n/a')} "
              f"{(f"{r['auroc']:6.3f}" if r['auroc'] is not None else '   n/a')}")

    print("\n校准 RMSE 学习曲线（episode : RMSE）")
    for r in results:
        curve = "  ".join(f"ep{k+1}:{v:.3f}" for k, v in sorted(r["cal_curve"].items()))
        print(f"  {r['name']:24s} {curve}")
    print("\n关键消融增量：")
    b1, b2, b3, b4 = results
    print(f"  开放词汇带来 novel 准确率 {b1['acc_novel']:.3f} -> {b2['acc_novel']:.3f}"
          f"（+{b2['acc_novel']-b1['acc_novel']:.3f}）")
    print(f"  标定+加权融合带来 known 准确率 {b2['acc_known']:.3f} -> {b4['acc_known']:.3f}"
          f"（+{b4['acc_known']-b2['acc_known']:.3f}）")
    print(f"  完整方案 acc_all {b1['acc_all']:.3f} -> {b4['acc_all']:.3f}"
          f"（+{b4['acc_all']-b1['acc_all']:.3f}），"
          f"lead time {b1['lead_time']:.2f} -> {b4['lead_time']:.2f} 步")
    od = f"{b4['oov_detect_step']:.2f}" if b4['oov_detect_step'] is not None else 'n/a'
    au = f"{b4['auroc']:.3f}" if b4['auroc'] is not None else 'n/a'
    au2 = f"{b2['auroc']:.3f}" if b2['auroc'] is not None else 'n/a'
    print(f"  OOV 意图 7 在线注册：label index={b4['oov_enrolled_at']}，"
          f"最终标签空间={b4['num_labels']}；OOV 首次检出步={od}，"
          f"AUROC={au}；未标定时 AUROC={au2}（标定与开放词汇耦合）")
    print(f"  成本 J：{b1['cost']:.3f} -> {b4['cost']:.3f}；"
          f"GAM 命中率：{b1['gam_hit']:.3f} -> {b4['gam_hit']:.3f}")
    # 断言：核心收益方向明确
    assert b4["acc_all"] > b1["acc_all"], "open-vocab+calib 应提升总准确率"
    assert b4["acc_novel"] > b1["acc_novel"], "开放词汇应提升未见意图准确率"
    assert b4["cal_rmse_final"] < b1["cal_rmse_final"], "在线标定应降低标定误差"
    print("\n[OK] 所有断言通过。")


if __name__ == "__main__":
    main()
